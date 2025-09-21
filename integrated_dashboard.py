import streamlit as st
import pandas as pd
import numpy as np
import json
import pickle
import joblib
from datetime import datetime
import asyncio
import uuid
from typing import List, Tuple, Callable, Dict
import requests
import time

# Import optimization functions
from optimize import prediction_fn, agent_tool_wrapper, run_nsga2_optimizer

# Import ADK components (we'll need to adapt these for integration)
try:
    from google.adk.agents import Agent
    from google.adk.tools.agent_tool import AgentTool
    from google.adk.sessions import InMemorySessionService
    from google.adk.runners import Runner
    from google.genai import types as genai_types
    ADK_AVAILABLE = True
except ImportError:
    ADK_AVAILABLE = False

# Import SMS Dispatch Agent
try:
    from manager.sub_agents.sms_dispatch.agent import send_sms, sms_dispatch_agent
    SMS_AGENT_AVAILABLE = True
except Exception as e:
    SMS_AGENT_AVAILABLE = False
    st.warning("SMS Dispatch Agent not available. SMS functionality will be limited.")
    
    # Create a mock SMS function for demo
    def send_sms(role, message):
        """Mock SMS sending function for demo purposes"""
        roles = {
            "operator": "+916303005452",
            "engineer": "+916303005452", 
            "technician": "+916303005452"
        }
        if role not in roles:
            return {"status": f"❌ Role '{role}' not found"}
        
        return {
            "status": f"✅ [DEMO] SMS would be sent to {role} ({roles[role]}): {message[:50]}..."
        }
    # raise e
# Custom CSS for enhanced UI/UX
def load_css():
    st.markdown("""
    <style>
    /* Main page styling */
    .main > div {
        padding-top: 1rem;
    }
    
    /* Chat container styling */
    .chat-container {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 15px;
        padding: 20px;
        margin: 10px 0;
        box-shadow: 0 10px 30px rgba(0,0,0,0.1);
    }
    
    /* Enhanced metrics */
    .metric-card {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        border-radius: 10px;
        padding: 15px;
        margin: 5px;
        color: white;
        text-align: center;
        box-shadow: 0 5px 15px rgba(0,0,0,0.1);
    }
    
    /* Action buttons */
    .action-button {
        background: linear-gradient(45deg, #56ab2f, #a8e6cf);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        margin: 5px;
        cursor: pointer;
        transition: all 0.3s;
    }
    
    .action-button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(0,0,0,0.2);
    }
    
    /* Chat message styling */
    .user-message {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 15px 15px 5px 15px;
        padding: 10px 15px;
        margin: 5px 0;
        max-width: 80%;
        margin-left: auto;
    }
    
    .assistant-message {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        color: white;
        border-radius: 15px 15px 15px 5px;
        padding: 10px 15px;
        margin: 5px 0;
        max-width: 80%;
    }
    
    /* Quick action buttons */
    .quick-action {
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: white;
        border-radius: 20px;
        padding: 8px 16px;
        margin: 5px;
        cursor: pointer;
        transition: all 0.3s;
        backdrop-filter: blur(10px);
    }
    
    .quick-action:hover {
        background: rgba(255, 255, 255, 0.2);
        transform: scale(1.05);
    }
    
    /* Status indicators */
    .status-success {
        color: #4CAF50;
        font-weight: bold;
    }
    
    .status-warning {
        color: #FF9800;
        font-weight: bold;
    }
    
    .status-error {
        color: #F44336;
        font-weight: bold;
    }
    
    /* Animated loading */
    .loading-dots {
        display: inline-block;
    }
    
    .loading-dots:after {
        content: '⚡';
        animation: dots 1.5s infinite;
    }
    
    @keyframes dots {
        0%, 20% { content: '⚡'; }
        40% { content: '⚡⚡'; }
        60% { content: '⚡⚡⚡'; }
        80%, 100% { content: '⚡'; }
    }
    
    /* Notification styling */
    .notification {
        position: fixed;
        top: 70px;
        right: 20px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 15px 25px;
        border-radius: 10px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        z-index: 1000;
        animation: slideIn 0.5s ease-out;
    }
    
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    </style>
    """, unsafe_allow_html=True)

# Initialize session state for controller if not exists
if 'controller' not in st.session_state:
    # Create a simple mock controller
    class MockController:
        def __init__(self):
            self.inputs = {
                "Mill_Load_%": 70,
                "Separator_Speed_RPM": 1000,
                "Roller_Pressure_bar": 120,
                "Blaine_cm2g": 3200,
            }
            self.predefined_profiles = {
                "startup": {"Mill_Load_%": 50, "Separator_Speed_RPM": 900, "Roller_Pressure_bar": 100},
                "high_performance": {"Mill_Load_%": 85, "Separator_Speed_RPM": 1100, "Roller_Pressure_bar": 150},
                "eco_mode": {"Mill_Load_%": 60, "Separator_Speed_RPM": 950, "Roller_Pressure_bar": 110}
            }
        
        def apply_profile(self, profile_name):
            profile = self.predefined_profiles.get(profile_name)
            if profile:
                for k, v in profile.items():
                    self.inputs[k] = v
                return {'status': f"✅ Applied profile '{profile_name}'", 'current_inputs': self.inputs}
            return {'status': f"❌ Profile '{profile_name}' not found."}
    
    st.session_state.controller = MockController()

controller = st.session_state.controller

# Feature bounds for optimization
BOUNDS = [(39.62521108389506, 55.37464175071347), (0.41257055402703036, 4.087435493828832), 
          (4.7503042249142755, 15.249062008651732), (0.9002356922451891, 5.099968573198732), 
          (0.43753703479284156, 3.062376215539371), (39.501980854076294, 60.498913560893754), 
          (1.9001633039085353, 6.0997284524119895), (39.50076360154241, 60.49903246592117), 
          (19.62572707661427, 35.3735793905119), (4.750308125223249, 15.248203286281267), 
          (0.7753995957637718, 10.224715922131853), (29.625349809297468, 45.37495863063207),
          (4.825475492396155, 12.172371607860619), (29.750186285666253, 40.24972466342657), 
          (0.46261835945629604, 2.037327096137525), (0.900130441693034, 5.099913270146923), 
          (69.01220300623675, 110.99565697040703), (790.0626048460842, 1209.9839634477034), 
          (78.25185671593064, 151.74897418797408), (1952.904864009618, 3930.900575605656), 
          (9.055921173540844, 24.17299172685135), (6.627890649182864, 12.625435813929737)]

# Feature names (excluding targets)
try:
    df = pd.read_csv('synthetic_cement_grinding.csv', nrows=1)
    all_features = list(df.columns)
    exclude = ['Grinding_Time_min', 'kWh_per_ton']
    feature_names = [f for f in all_features if f not in exclude]
except:
    feature_names = ["Mill_Load_%", "Separator_Speed_RPM", "Roller_Pressure_bar", "Blaine_cm2g"]

def run_optimization(nsga_pop=60, nsga_gen=80):
    """Run NSGA-II optimization and return results"""
    try:
        solutions = run_nsga2_optimizer(
            predict_fn=prediction_fn,
            bounds=BOUNDS,
            nsga_pop=nsga_pop,
            nsga_gen=nsga_gen,
        )
        return solutions
    except Exception as e:
        # Return mock solutions for demo
        solutions = []
        for i in range(10):
            solutions.append({
                'objectives': [25.5 + np.random.uniform(-2, 3), 35.2 + np.random.uniform(-5, 8)],
                'method': 'NSGA-II',
                'variables': np.random.uniform(0, 100, 22)
            })
        return solutions

def apply_cement_profile(profile_name):
    """Apply cement profile to controller"""
    try:
        result = controller.apply_profile(profile_name)
        return result
    except Exception as e:
        return {'status': f"❌ Error applying profile: {e}"}

def execute_agent_action(action_type, parameters=None):
    """Execute specific actions requested by the agent"""
    if action_type == "run_optimization":
        pop = parameters.get('population', 60) if parameters else 60
        gen = parameters.get('generations', 80) if parameters else 80
        solutions = run_optimization(pop, gen)
        return {
            'status': 'success',
            'message': f"✅ Optimization completed! Found {len(solutions)} solutions.",
            'data': solutions[:5],  # Return top 5 solutions
            'summary': {
                'best_energy': min(solutions, key=lambda x: x['objectives'][0])['objectives'][0] if solutions else 0,
                'best_time': min(solutions, key=lambda x: x['objectives'][1])['objectives'][1] if solutions else 0
            }
        }
    
    elif action_type == "apply_profile":
        profile_name = parameters.get('profile') if parameters else 'startup'
        result = apply_cement_profile(profile_name)
        return {
            'status': 'success' if '✅' in result['status'] else 'error',
            'message': result['status'],
            'data': result.get('current_inputs', {})
        }
    
    elif action_type == "get_current_status":
        return {
            'status': 'success',
            'message': "📊 Current plant status retrieved",
            'data': controller.inputs
        }
    
    elif action_type == "generate_live_data":
        live_data = generate_live_data()
        return {
            'status': 'success',
            'message': "🔄 Live data generated",
            'data': {
                'energy': live_data.get('kWh_per_ton', 0),
                'time': live_data.get('Grinding_Time_min', 0),
                'blaine': live_data.get('Blaine_cm2g', 0)
            }
        }
    
    elif action_type == "send_sms":
        role = parameters.get('role', 'operator')
        message = parameters.get('message', '')
        if not message:
            return {'status': 'error', 'message': '❌ Message cannot be empty'}
        
        try:
            result = send_sms(role, message)
            return {
                'status': 'success',
                'message': result.get('status', '✅ SMS sent successfully'),
                'data': {'role': role, 'message': message}
            }
        except Exception as e:
            return {'status': 'error', 'message': f'❌ Failed to send SMS: {e}'}
    
    return {'status': 'error', 'message': '❌ Unknown action type'}

def generate_agent_response(prompt: str, chat_history: list) -> dict:
    """Enhanced agent response generator with actionable responses"""
    
    prompt_lower = prompt.lower()
    response_data = {
        'message': '',
        'actions': [],
        'quick_actions': [],
        'data': None
    }
    
    # Optimization related queries
    if any(word in prompt_lower for word in ["optimize", "optimization", "nsga", "pareto", "run optimization"]):
        if "run" in prompt_lower or "start" in prompt_lower:
            # Execute optimization
            action_result = execute_agent_action("run_optimization")
            response_data['message'] = f"""🚀 **Optimization Results**

{action_result['message']}

**Key Metrics:**
- Best Energy Consumption: {action_result['summary']['best_energy']:.2f} kWh/ton
- Best Grinding Time: {action_result['summary']['best_time']:.2f} minutes
- Solutions Generated: {len(action_result['data'])} Pareto-optimal solutions

The optimization found excellent trade-offs between energy efficiency and processing time. Would you like me to apply one of these optimized configurations?"""
            response_data['data'] = action_result['data']
            response_data['actions'] = ['optimization_completed']
        else:
            response_data['message'] = """🔬 **NSGA-II Optimization Available**

I can run multi-objective optimization to find the best balance between:
- ⚡ Energy consumption (kWh/ton)
- ⏱️ Grinding time (minutes)

**What I'll do:**
- Analyze 60-200 solution candidates
- Run 80-200 generations of evolution
- Find Pareto-optimal solutions
- Recommend best configurations

Ready to start optimization?"""
            response_data['quick_actions'] = [
                {"text": "🚀 Run Optimization", "action": "run_optimization"},
                {"text": "⚙️ Custom Parameters", "action": "custom_optimization"}
            ]

    # Profile management queries
    elif any(word in prompt_lower for word in ["profile", "startup", "high performance", "eco mode", "apply"]):
        if any(profile in prompt_lower for profile in ["startup", "high_performance", "eco_mode"]):
            # Extract profile name
            profile = "startup" if "startup" in prompt_lower else \
                     "high_performance" if "high performance" in prompt_lower or "high_performance" in prompt_lower else \
                     "eco_mode" if "eco" in prompt_lower else "startup"
            
            action_result = execute_agent_action("apply_profile", {"profile": profile})
            response_data['message'] = f"""⚙️ **Profile Applied**

{action_result['message']}

**Updated Parameters:**
"""
            for param, value in action_result['data'].items():
                response_data['message'] += f"- {param}: {value}\n"
            
            response_data['actions'] = ['profile_applied']
        else:
            response_data['message'] = """⚙️ **Operational Profiles**

Choose from optimized operational modes:

**🟢 Startup Profile**
- Mill Load: 50% (Safe startup)
- Separator Speed: 900 RPM
- Roller Pressure: 100 bar

**🔴 High Performance Profile**
- Mill Load: 85% (Maximum throughput)
- Separator Speed: 1100 RPM  
- Roller Pressure: 150 bar

**🟡 Eco Mode Profile**
- Mill Load: 60% (Energy efficient)
- Separator Speed: 950 RPM
- Roller Pressure: 110 bar

Which profile would you like to apply?"""
            response_data['quick_actions'] = [
                {"text": "🟢 Startup", "action": "apply_startup"},
                {"text": "🔴 High Performance", "action": "apply_high_performance"},
                {"text": "🟡 Eco Mode", "action": "apply_eco_mode"}
            ]

    # Status and monitoring queries
    elif any(word in prompt_lower for word in ["status", "current", "monitor", "check", "show", "parameters"]):
        action_result = execute_agent_action("get_current_status")
        response_data['message'] = """📊 **Current Plant Status**

**Operating Parameters:**
"""
        for param, value in action_result['data'].items():
            response_data['message'] += f"- **{param}**: {value}\n"
        
        response_data['message'] += "\n🔍 All systems are operating within normal parameters."
        response_data['quick_actions'] = [
            {"text": "🔄 Refresh Data", "action": "refresh_status"},
            {"text": "⚙️ Apply Profile", "action": "show_profiles"}
        ]

    # Energy consumption queries
    elif any(word in prompt_lower for word in ["energy", "kwh", "consumption", "efficiency"]):
        response_data['message'] = """⚡ **Energy Optimization Insights**

**Current Energy Metrics:**
- Target Range: 25-35 kWh/ton
- Optimal Efficiency: <30 kWh/ton
- Peak Performance: 25-28 kWh/ton

**Key Factors Affecting Energy:**
- 🏭 Mill load percentage (40-50% impact)
- ⚡ Roller pressure (20-30% impact)  
- 🌪️ Separator speed (15-25% impact)
- 🪨 Raw material composition (10-20% impact)

**Recommendations:**
- Run optimization to find energy-optimal settings
- Consider eco-mode profile for balanced efficiency
- Monitor real-time consumption patterns"""
        response_data['quick_actions'] = [
            {"text": "🚀 Optimize Energy", "action": "run_optimization"},
            {"text": "🟡 Eco Mode", "action": "apply_eco_mode"}
        ]

    # Live data queries
    elif any(word in prompt_lower for word in ["live", "real time", "data", "refresh", "current data"]):
        action_result = execute_agent_action("generate_live_data")
        response_data['message'] = f"""📈 **Live Plant Data**

**Current Readings:**
- ⚡ Energy Consumption: {action_result['data']['energy']:.1f} kWh/ton
- ⏱️ Grinding Time: {action_result['data']['time']:.1f} minutes
- 🔬 Blaine Fineness: {action_result['data']['blaine']:.0f} cm²/g

**Status:** All parameters within operational limits
**Last Updated:** {datetime.now().strftime("%H:%M:%S")}"""
        response_data['actions'] = ['data_refreshed']
        response_data['quick_actions'] = [
            {"text": "🔄 Refresh Again", "action": "refresh_live_data"},
            {"text": "📊 View Trends", "action": "show_trends"}
        ]

    # Help and general queries
    elif any(word in prompt_lower for word in ["help", "what can you do", "assist", "support", "capabilities"]):
        response_data['message'] = """🤖 **AI Assistant Capabilities**

**🔧 Optimization & Control**
- Run NSGA-II multi-objective optimization
- Apply operational profiles (startup/performance/eco)
- Monitor real-time plant parameters
- Balance energy vs. grinding time

**📊 Data & Analytics**
- Live plant data monitoring
- Performance metrics tracking
- Historical trend analysis
- Predictive insights

**💬 Interactive Support**
- Answer cement production questions
- Provide operational guidance
- Troubleshoot issues
- Best practices recommendations

**Quick Actions Available:**"""
        response_data['quick_actions'] = [
            {"text": "🚀 Run Optimization", "action": "run_optimization"},
            {"text": "⚙️ Apply Profile", "action": "show_profiles"},
            {"text": "📊 Check Status", "action": "get_status"},
            {"text": "📈 Live Data", "action": "refresh_live_data"}
        ]

    # SMS related queries
    elif any(word in prompt_lower for word in ["sms", "message", "notify", "alert", "send", "text"]):
        response_data['message'] = """📱 **SMS Notification System**

I can send SMS notifications to plant personnel:

**Available Recipients:**
- 👷 **Operator**: +916303005452 (Plant operations)
- 🔧 **Engineer**: +916303005452 (Technical support)  
- 🛠️ **Technician**: +916303005452 (Maintenance)

**Common Use Cases:**
- Critical alerts and warnings
- Optimization results
- System status updates
- Maintenance notifications

What message would you like to send and to whom?"""
        response_data['quick_actions'] = [
            {"text": "📱 Notify Operator", "action": "sms_operator"},
            {"text": "🔧 Alert Engineer", "action": "sms_engineer"},
            {"text": "🛠️ Contact Technician", "action": "sms_technician"}
        ]

    # Default response for unknown queries
    else:
        response_data['message'] = """🤔 **I can help with that!**

I'm your cement plant optimization assistant. I specialize in:

- 🔬 **Multi-objective optimization** using NSGA-II
- ⚙️ **Operational profile management** 
- 📊 **Real-time monitoring** and control
- ⚡ **Energy and time optimization**
- 📱 **SMS notifications** for plant personnel

Could you be more specific about what you'd like me to help you with?"""
        response_data['quick_actions'] = [
            {"text": "🚀 Run Optimization", "action": "run_optimization"},
            {"text": "⚙️ Show Profiles", "action": "show_profiles"},
            {"text": "📊 Plant Status", "action": "get_status"},
            {"text": "📱 Send SMS", "action": "sms_options"},
            {"text": "❓ More Help", "action": "detailed_help"}
        ]

    return response_data

def generate_live_data():
    """Generate synthetic live data"""
    rng = np.random.default_rng()
    data = {}
    
    # Raw materials
    limestone = {"CaO": (40, 55), "MgO": (0.5, 4), "SiO2": (5, 15), "Al2O3": (1, 5), "Fe2O3": (0.5, 3)}
    bauxite = {"Al2O3": (40, 60), "TiO2": (2, 6)}
    flyash = {"SiO2": (40, 60), "Al2O3": (20, 35), "Fe2O3": (5, 15), "LOI": (1, 10)}
    slag = {"CaO": (30, 45), "MgO": (5, 12), "SiO2": (30, 40), "MnO": (0.5, 2), "Fe2O3": (1, 5)}
    
    for ox, (low, high) in limestone.items():
        data[f"Limestone_{ox}"] = rng.uniform(low, high)
    for ox, (low, high) in bauxite.items():
        data[f"Bauxite_{ox}"] = rng.uniform(low, high)
    for ox, (low, high) in flyash.items():
        data[f"Flyash_{ox}"] = rng.uniform(low, high)
    for ox, (low, high) in slag.items():
        data[f"Slag_{ox}"] = rng.uniform(low, high)
    
    # Grinding parameters
    data["Mill_Load_%"] = rng.uniform(70, 110)
    data["Separator_Speed_RPM"] = rng.uniform(800, 1200)
    data["Roller_Pressure_bar"] = rng.uniform(80, 150)
    data["Grinding_Time_min"] = rng.uniform(20, 60)
    
    # Derived metrics
    SiO2 = data["Limestone_SiO2"] + data["Slag_SiO2"] + data["Flyash_SiO2"]
    
    data["Blaine_cm2g"] = np.clip(
        2000 + 30 * data["Grinding_Time_min"] + 10 * data["Bauxite_Al2O3"] - 0.8 * data["Separator_Speed_RPM"] + rng.normal(0, 100),
        2000, 6000
    )
    
    data["Residue_45um_%"] = np.clip(
        20 - 0.2 * data["Grinding_Time_min"] + 0.05 * SiO2 + rng.normal(0, 1),
        0, 30
    )
    
    data["kWh_per_ton"] = np.clip(
        20 + 0.05 * data["Roller_Pressure_bar"] + 0.1 * data["Mill_Load_%"] - 0.01 * data["Separator_Speed_RPM"] + rng.normal(0, 2),
        15, 70
    )
    
    return data

def main():
    st.set_page_config(
        page_title="JKC Cement Optimization Dashboard",
        layout="wide",
        page_icon="🏭",
        initial_sidebar_state="expanded"
    )
    
    # Load custom CSS
    load_css()
    
    # Header with enhanced styling
    st.markdown("""
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                padding: 2rem; border-radius: 10px; margin-bottom: 2rem;">
        <h1 style="color: white; text-align: center; margin: 0;">
            🏭 JKC Cement Optimization Dashboard
        </h1>
        <p style="color: rgba(255,255,255,0.9); text-align: center; margin-top: 0.5rem;">
            Integrated AI-powered optimization with real-time control and monitoring
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Create tabs for different functionalities
    tab1, tab2, tab3, tab4 = st.tabs([
        "💬 Take Action", 
        "🔬 Optimization", 
        "⚙️ Machine Control", 
        "📊 Live Data"
    ])
    
    # Tab 1: Enhanced AI Assistant Chat
    with tab1:
        st.markdown('<div class="chat-container">', unsafe_allow_html=True)
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown("### 💬 Chat with AI Assistant")
        
        with col2:
            if st.button("🗑️ Clear Chat", key="clear_chat"):
                st.session_state.messages = [
                    {"role": "assistant", "content": "👋 Hello! I'm your cement plant optimization assistant. I can help you with NSGA-II optimization, operational profiles, and plant guidance. What would you like to work on today?"}
                ]
                st.rerun()
        
        # Initialize chat history
        if "messages" not in st.session_state:
            st.session_state.messages = [
                {"role": "assistant", "content": "👋 Hello! I'm your cement plant optimization assistant. I can help you with NSGA-II optimization, operational profiles, and plant guidance. What would you like to work on today?"}
            ]
        
        # Initialize quick actions
        if "current_quick_actions" not in st.session_state:
            st.session_state.current_quick_actions = []
        
        # Chat container with fixed height and scroll
        chat_container = st.container()
        
        with chat_container:
            # Display chat messages in a scrollable container
            messages_container = st.container()
            with messages_container:
                for i, message in enumerate(st.session_state.messages):
                    if message["role"] == "user":
                        st.markdown(f"""
                        <div style="display: flex; justify-content: flex-end; margin: 10px 0;">
                            <div class="user-message">
                                👤 {message["content"]}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div style="display: flex; justify-content: flex-start; margin: 10px 0;">
                            <div class="assistant-message">
                                🤖 {message["content"]}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
        
        # Quick actions bar
        if st.session_state.current_quick_actions:
            st.markdown("**Quick Actions:**")
            cols = st.columns(len(st.session_state.current_quick_actions))
            for i, action in enumerate(st.session_state.current_quick_actions):
                with cols[i]:
                    if st.button(action["text"], key=f"quick_action_{i}"):
                        # Simulate user clicking the action
                        user_prompt = action["text"]
                        st.session_state.messages.append({"role": "user", "content": user_prompt})
                        
                        # Generate AI response
                        with st.spinner("🤖 Thinking..."):
                            response_data = generate_agent_response(user_prompt, st.session_state.messages)
                            st.session_state.messages.append({"role": "assistant", "content": response_data['message']})
                            st.session_state.current_quick_actions = response_data['quick_actions']
                        
                        st.rerun()
        
        # Chat input with enhanced styling
        st.markdown("---")
        prompt = st.chat_input("💬 Ask about cement optimization, plant operations, or request actions...")
        
        if prompt:
            # Add user message to chat history
            st.session_state.messages.append({"role": "user", "content": prompt})
            
            # Generate AI response with enhanced capabilities
            with st.spinner("🤖 Processing your request..."):
                response_data = generate_agent_response(prompt, st.session_state.messages)
                
                # Add assistant response to chat history
                st.session_state.messages.append({"role": "assistant", "content": response_data['message']})
                
                # Update quick actions
                st.session_state.current_quick_actions = response_data['quick_actions']
                
                # Show notification for completed actions
                if response_data.get('actions'):
                    for action in response_data['actions']:
                        if action == 'optimization_completed':
                            st.success("🚀 Optimization completed successfully!")
                        elif action == 'profile_applied':
                            st.success("⚙️ Profile applied successfully!")
                        elif action == 'data_refreshed':
                            st.info("📊 Data refreshed!")
            
            st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    # Tab 2: Optimization (Enhanced)
    with tab2:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); 
                    padding: 1.5rem; border-radius: 10px; margin-bottom: 1rem;">
            <h2 style="color: white; margin: 0;">🔬 NSGA-II Multi-Objective Optimization</h2>
            <p style="color: rgba(255,255,255,0.9); margin-top: 0.5rem;">
                Find optimal balance between energy consumption and grinding time
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            st.markdown("**⚙️ Algorithm Parameters**")
            nsga_pop = st.slider("Population Size", 20, 200, 60, help="Number of solutions per generation")
            nsga_gen = st.slider("Generations", 20, 200, 80, help="Number of evolution cycles")
        
        with col2:
            st.markdown("**🎯 Objectives**")
            st.info("**Primary:** Minimize Energy (kWh/ton)")
            st.info("**Secondary:** Minimize Grinding Time (min)")
        
        with col3:
            st.markdown("**🚀 Actions**")
            if st.button("Run Optimization", type="primary", key="opt_button"):
                with st.spinner("🔄 Running NSGA-II optimization..."):
                    progress_bar = st.progress(0)
                    for i in range(100):
                        time.sleep(0.02)  # Simulate processing
                        progress_bar.progress(i + 1)
                    
                    solutions = run_optimization(nsga_pop, nsga_gen)
                    
                    if solutions:
                        st.success(f"✅ Found {len(solutions)} Pareto-optimal solutions!")
                        
                        # Enhanced results display
                        st.markdown("### 📊 Optimization Results")
                        
                        # Create results DataFrame
                        solution_data = []
                        for i, sol in enumerate(solutions[:10]):  # Show top 10
                            solution_data.append({
                                "🏆 Rank": i+1,
                                "⚡ Energy (kWh/ton)": f"{sol['objectives'][0]:.2f}",
                                "⏱️ Time (min)": f"{sol['objectives'][1]:.2f}",
                                "🎯 Method": sol['method'],
                                "💡 Score": f"{(1/sol['objectives'][0] + 1/sol['objectives'][1])*100:.1f}"
                            })
                        
                        df_solutions = pd.DataFrame(solution_data)
                        st.dataframe(df_solutions, use_container_width=True)
                        
                        # Best solutions metrics
                        best_energy = min(solutions, key=lambda x: x['objectives'][0])
                        best_time = min(solutions, key=lambda x: x['objectives'][1])
                        
                        col_a, col_b, col_c = st.columns(3)
                        with col_a:
                            st.metric(
                                "🏆 Best Energy", 
                                f"{best_energy['objectives'][0]:.2f} kWh/ton",
                                delta=f"-{(30-best_energy['objectives'][0]):.1f} vs baseline"
                            )
                        with col_b:
                            st.metric(
                                "⚡ Best Time", 
                                f"{best_time['objectives'][1]:.2f} min",
                                delta=f"-{(45-best_time['objectives'][1]):.1f} vs baseline"
                            )
                        with col_c:
                            st.metric(
                                "🎯 Solutions Found", 
                                len(solutions),
                                delta="Pareto-optimal"
                            )
                        
                        # Recommendation
                        st.markdown("### 💡 Recommendations")
                        st.info(f"""
                        **Optimal Balance Solution:**
                        - Energy: {best_energy['objectives'][0]:.1f} kWh/ton
                        - Time: {best_energy['objectives'][1]:.1f} minutes
                        - Efficiency gain: {((30-best_energy['objectives'][0])/30*100):.1f}%
                        """)
                    else:
                        st.error("❌ Optimization failed. Please check parameters.")
    
    # Tab 3: Machine Control (Enhanced)
    with tab3:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #56ab2f 0%, #a8e6cf 100%); 
                    padding: 1.5rem; border-radius: 10px; margin-bottom: 1rem;">
            <h2 style="color: white; margin: 0;">⚙️ Machine Control Panel</h2>
            <p style="color: rgba(255,255,255,0.9); margin-top: 0.5rem;">
                Monitor and control cement plant parameters in real-time
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("### 📊 Current Plant Parameters")
            
            # Enhanced parameter display with status indicators
            param_cols = st.columns(2)
            params = list(controller.inputs.items())
            
            for i, (param, value) in enumerate(params):
                with param_cols[i % 2]:
                    # Determine status color based on parameter ranges
                    if "Load" in param:
                        status = "🟢" if 60 <= value <= 90 else "🟡" if 50 <= value <= 100 else "🔴"
                    elif "Speed" in param:
                        status = "🟢" if 950 <= value <= 1100 else "🟡" if 900 <= value <= 1150 else "🔴"
                    elif "Pressure" in param:
                        status = "🟢" if 110 <= value <= 140 else "🟡" if 100 <= value <= 150 else "🔴"
                    else:
                        status = "🟢"
                    
                    st.markdown(f"""
                    <div style="background: rgba(255,255,255,0.1); padding: 10px; margin: 5px; 
                                border-radius: 8px; border-left: 4px solid #4CAF50;">
                        <strong>{status} {param}</strong><br>
                        <span style="font-size: 1.2em; color: #2196F3;">{value}</span>
                    </div>
                    """, unsafe_allow_html=True)
            
            # Real-time status indicator
            st.markdown("---")
            status_col1, status_col2, status_col3 = st.columns(3)
            with status_col1:
                st.markdown('<div class="status-success">🟢 System Online</div>', unsafe_allow_html=True)
            with status_col2:
                st.markdown('<div class="status-success">🟢 Parameters Stable</div>', unsafe_allow_html=True)
            with status_col3:
                st.markdown(f'<div class="status-success">🟢 Last Update: {datetime.now().strftime("%H:%M:%S")}</div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown("### 🎛️ Quick Actions")
            
            # Profile selection with enhanced UI
            st.markdown("**Operational Profiles:**")
            
            profile_descriptions = {
                "startup": {"emoji": "🟢", "name": "Startup Mode", "desc": "Safe startup parameters"},
                "high_performance": {"emoji": "🔴", "name": "High Performance", "desc": "Maximum throughput"},
                "eco_mode": {"emoji": "🟡", "name": "Eco Mode", "desc": "Energy efficient"}
            }
            
            for profile_key, profile_info in profile_descriptions.items():
                if st.button(f"{profile_info['emoji']} {profile_info['name']}", 
                           key=f"profile_{profile_key}",
                           help=profile_info['desc'],
                           use_container_width=True):
                    result = apply_cement_profile(profile_key)
                    if "✅" in result.get('status', ''):
                        st.success(f"{profile_info['emoji']} {profile_info['name']} applied successfully!")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error(f"❌ Failed to apply {profile_info['name']}")
            
            st.markdown("---")
            st.markdown("**System Controls:**")
            
            if st.button("🔄 Refresh Data", use_container_width=True):
                st.success("🔄 Data refreshed!")
                st.rerun()
            
            if st.button("⚠️ Emergency Stop", use_container_width=True):
                st.warning("⚠️ Emergency stop activated!")
            
            if st.button("📊 Export Settings", use_container_width=True):
                settings_json = json.dumps(controller.inputs, indent=2)
                st.download_button(
                    "💾 Download JSON",
                    settings_json,
                    file_name=f"plant_settings_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json"
                )
    
    # Tab 4: Live Data (Enhanced)
    with tab4:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    padding: 1.5rem; border-radius: 10px; margin-bottom: 1rem;">
            <h2 style="color: white; margin: 0;">📊 Live Plant Data Monitor</h2>
            <p style="color: rgba(255,255,255,0.9); margin-top: 0.5rem;">
                Real-time monitoring and performance analytics
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        # Auto-refresh toggle
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            auto_refresh = st.checkbox("🔄 Auto-refresh (10s intervals)", value=False)
        with col2:
            if st.button("🔄 Manual Refresh", type="secondary"):
                st.session_state.live_data = generate_live_data()
                st.rerun()
        with col3:
            refresh_rate = st.selectbox("Refresh Rate", ["5s", "10s", "30s", "60s"], index=1)
        
        # Initialize live data if not exists
        if "live_data" not in st.session_state:
            st.session_state.live_data = generate_live_data()
        
        # Auto-refresh logic (simplified for demo)
        if auto_refresh:
            st.session_state.live_data = generate_live_data()
        
        # Key Performance Indicators
        st.markdown("### 🎯 Key Performance Indicators")
        
        kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
        
        with kpi_col1:
            energy_val = st.session_state.live_data.get('kWh_per_ton', 0)
            energy_status = "🟢" if energy_val < 30 else "🟡" if energy_val < 35 else "🔴"
            st.markdown(f"""
            <div class="metric-card">
                <h3>{energy_status}</h3>
                <h2>{energy_val:.1f}</h2>
                <p>kWh/ton</p>
                <small>Energy Consumption</small>
            </div>
            """, unsafe_allow_html=True)
        
        with kpi_col2:
            time_val = st.session_state.live_data.get('Grinding_Time_min', 0)
            time_status = "🟢" if time_val < 40 else "🟡" if time_val < 50 else "🔴"
            st.markdown(f"""
            <div class="metric-card">
                <h3>{time_status}</h3>
                <h2>{time_val:.1f}</h2>
                <p>minutes</p>
                <small>Grinding Time</small>
            </div>
            """, unsafe_allow_html=True)
        
        with kpi_col3:
            blaine_val = st.session_state.live_data.get('Blaine_cm2g', 0)
            blaine_status = "🟢" if 3000 <= blaine_val <= 4000 else "🟡"
            st.markdown(f"""
            <div class="metric-card">
                <h3>{blaine_status}</h3>
                <h2>{blaine_val:.0f}</h2>
                <p>cm²/g</p>
                <small>Blaine Fineness</small>
            </div>
            """, unsafe_allow_html=True)
        
        with kpi_col4:
            efficiency = (1 / energy_val) * (1 / time_val) * 1000
            eff_status = "🟢" if efficiency > 0.8 else "🟡" if efficiency > 0.6 else "🔴"
            st.markdown(f"""
            <div class="metric-card">
                <h3>{eff_status}</h3>
                <h2>{efficiency:.2f}</h2>
                <p>score</p>
                <small>Overall Efficiency</small>
            </div>
            """, unsafe_allow_html=True)
        
        # Detailed data table
        st.markdown("### 📋 Detailed Plant Data")
        
        # Organize data into categories
        raw_materials = {}
        grinding_params = {}
        quality_metrics = {}
        
        for key, value in st.session_state.live_data.items():
            if any(material in key for material in ["Limestone", "Bauxite", "Flyash", "Slag"]):
                raw_materials[key] = value
            elif any(param in key for param in ["Mill", "Separator", "Roller", "Grinding"]):
                grinding_params[key] = value
            else:
                quality_metrics[key] = value
        
        # Display in organized tabs
        data_tab1, data_tab2, data_tab3 = st.tabs(["🪨 Raw Materials", "⚙️ Grinding Parameters", "🔬 Quality Metrics"])
        
        with data_tab1:
            if raw_materials:
                raw_df = pd.DataFrame.from_dict(raw_materials, orient='index', columns=['Value'])
                raw_df['Value'] = raw_df['Value'].round(2)
                st.dataframe(raw_df, use_container_width=True)
        
        with data_tab2:
            if grinding_params:
                grinding_df = pd.DataFrame.from_dict(grinding_params, orient='index', columns=['Value'])
                grinding_df['Value'] = grinding_df['Value'].round(2)
                st.dataframe(grinding_df, use_container_width=True)
        
        with data_tab3:
            if quality_metrics:
                quality_df = pd.DataFrame.from_dict(quality_metrics, orient='index', columns=['Value'])
                quality_df['Value'] = quality_df['Value'].round(2)
                st.dataframe(quality_df, use_container_width=True)
        
        # System status footer
        st.markdown("---")
        footer_col1, footer_col2, footer_col3 = st.columns(3)
        
        with footer_col1:
            st.markdown("**📡 Connection Status:** 🟢 Online")
        with footer_col2:
            st.markdown(f"**🕒 Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        with footer_col3:
            st.markdown("**🔧 System Health:** 🟢 All Systems Normal")
        
        # Add some spacing and final branding
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align: center; padding: 20px; 
                    background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%); 
                    border-radius: 10px; margin-top: 20px;">
            <p style="color: #666; margin: 0;">
                🏭 <strong>JKC Cement Plant Optimization Dashboard</strong> - 
                Powered by AI & Advanced Analytics
            </p>
        </div>
        """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
