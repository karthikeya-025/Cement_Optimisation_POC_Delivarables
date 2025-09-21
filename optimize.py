# cement_opt_tool.py

import time
import pickle
import joblib
import json
import numpy as np
from typing import Callable, List, Dict, Tuple, Optional
from datetime import datetime

# Pymoo (NSGA-II)
try:
    from pymoo.core.problem import ElementwiseProblem
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.optimize import minimize
    PYMOO_AVAILABLE = True
except Exception:
    PYMOO_AVAILABLE = False


# Helpers
def _now_iso():
    return datetime.now().isoformat()


def pareto_filter(solutions: List[Dict]) -> List[Dict]:
    """
    Keep only non-dominated solutions (Pareto front).
    """
    arr = np.array([s["objectives"] for s in solutions])
    n = arr.shape[0]
    is_efficient = np.ones(n, dtype=bool)
    for i in range(n):
        if not is_efficient[i]:
            continue
        dominates = np.all(arr <= arr[i], axis=1) & np.any(arr < arr[i], axis=1)
        is_efficient[dominates] = False
    return [solutions[i] for i in range(n) if is_efficient[i]]


# ---------------------------
# Main Optimizer (Only NSGA-II)
# ---------------------------
def run_nsga2_optimizer(
    predict_fn: Callable[[np.ndarray], np.ndarray],
    bounds: List[Tuple[float, float]],
    nsga_pop: int = 60,
    nsga_gen: int = 80,
    seed: int = 42
) -> List[Dict]:
    """
    Run NSGA-II (pymoo) for multi-objective optimization.
    """
    if not PYMOO_AVAILABLE:
        raise ImportError("pymoo not installed. Please `pip install pymoo`.")

    dim = len(bounds)
    lower = np.array([b[0] for b in bounds])
    upper = np.array([b[1] for b in bounds])

    # Problem definition
    class SurrogateProblem(ElementwiseProblem):
        def __init__(self):
            super().__init__(n_var=dim, n_obj=2, xl=lower, xu=upper)

        def _evaluate(self, x, out, *args, **kwargs):
            preds = np.array(predict_fn(np.array(x).reshape(1, -1))).reshape(-1)
            out["F"] = preds.tolist()

    problem = SurrogateProblem()
    algorithm = NSGA2(pop_size=nsga_pop)
    res = minimize(problem, algorithm, ('n_gen', nsga_gen), seed=seed, verbose=False)

    solutions = []
    for i in range(len(res.X)):
        solutions.append({
            "id": f"nsga2_{i}",
            "method": "nsga2",
            "decision_vars": res.X[i].tolist(),
            "objectives": res.F[i].tolist(),
            "metadata": {"timestamp": _now_iso(), "provenance": "pymoo_nsga2"}
        })

    # Pareto filtering
    pareto = pareto_filter(solutions)
    return sorted(pareto, key=lambda x: x["objectives"][0])


# ---------------------------
# Example prediction function (replace with your model)
# ---------------------------
def prediction_fn(X_Real):
    scaler = joblib.load('scaler.pkl')
    model = pickle.load(open('final_regressor.sav', 'rb'))
    X_scaled = scaler.transform(X_Real)
    preds = model.predict(X_scaled)
    return preds


# ---------------------------
# Agent wrapper
# ---------------------------
def agent_tool_wrapper(payload_json: str, predict_fn: Callable, bounds: List[Tuple[float, float]]):
    """
    Agent-facing wrapper: takes JSON, runs NSGA-II, returns JSON.
    """
    payload = json.loads(payload_json)
    nsga_pop = payload.get("nsga_pop", 60)
    nsga_gen = payload.get("nsga_gen", 80)

    solutions = run_nsga2_optimizer(
        predict_fn=predict_fn,
        bounds=bounds,
        nsga_pop=nsga_pop,
        nsga_gen=nsga_gen,
    )

    return json.dumps({
        "timestamp": _now_iso(),
        "n_solutions": len(solutions),
        "solutions": solutions
    })
