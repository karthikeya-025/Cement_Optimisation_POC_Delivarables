# JKC Cement Optimization POC

A comprehensive proof-of-concept for cement plant optimization integrating multi-objective optimization, AI agents, and real-time control in a unified dashboard.

## 🏭 Overview

This project demonstrates an integrated approach to cement plant optimization using NSGA-II multi-objective optimization combined with AI-powered agent management. The system optimizes the trade-off between energy consumption and grinding time while providing real-time operational control.

## ✨ Key Features

### 🔬 Multi-Objective Optimization
- **NSGA-II Algorithm**: Finds Pareto-optimal solutions balancing energy consumption (kWh/ton) and grinding time (min)
- **22 Input Parameters**: Comprehensive feature set including raw material chemistry and grinding parameters
- **Customizable Settings**: Adjustable population size and generation count

### 🤖 AI Agent Integration
- **Chat Assistant**: Context-aware AI assistant for operational guidance
- **SMS Dispatch**: Notification system for plant personnel (operators, engineers, technicians)
- **Profile Management**: Predefined operational modes (startup, high_performance, eco_mode)

### ⚙️ Real-Time Control
- **Live Monitoring**: Real-time plant parameter visualization
- **Profile Application**: One-click application of optimized operational profiles
- **Parameter Adjustment**: Manual control of grinding parameters

### 📊 Data Analytics
- **Live Data Simulation**: Synthetic plant data generation
- **Performance Metrics**: Key performance indicators with status indicators
- **Historical Tracking**: Data persistence and trend analysis

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Docker (optional, for containerized deployment)

### Local Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd JKC_POC
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the dashboard**
   ```bash
   streamlit run integrated_dashboard.py
   ```

4. **Access the dashboard**
   Open your browser and navigate to `http://localhost:8080`

### Docker Deployment

1. **Build and run using the convenience script**
   ```bash
   ./build-and-run.sh
   ```

2. **Or use Docker Compose directly**
   ```bash
   docker-compose up -d
   ```

3. **Access the dashboard**
   Open your browser and navigate to `http://localhost:8080`

## 📁 Project Structure

```
JKC_POC/
├── integrated_dashboard.py    # Main Streamlit dashboard application
├── test_dashboard.py         # Comprehensive test suite
├── requirements.txt          # Python dependencies
├── Dockerfile               # Container configuration
├── docker-compose.yml       # Docker Compose setup
├── build-and-run.sh         # Convenience build script
├── .dockerignore           # Docker ignore patterns
│
├── optimize.py              # NSGA-II optimization core
├── bound_builder.py         # Feature bounds management
├── get_live_data.py         # Live data generation
│
├── synthetic_cement_grinding.csv  # Training dataset
├── final_regressor.sav      # Trained ML model
├── scaler.pkl              # Feature scaler
│
├── main.ipynb              # Original optimization notebook
├── agent.ipynb             # Agent implementation notebook
│
└── manager/                # Agent management system
    └── sub_agents/
        ├── sms_dispatch/   # SMS notification agent
        │   └── agent.py
        └── cement_profile_controller/  # Plant control agent
            └── mixer_dcs.py
```

## 🎯 Usage Guide

### Dashboard Tabs

1. **💬 Take Action** - AI Chat Assistant
   - Interactive chat with context-aware responses
   - Quick actions for common operations
   - SMS notification capabilities

2. **🔬 Optimization** - NSGA-II Optimization
   - Run multi-objective optimization
   - View Pareto-optimal solutions
   - Analyze energy vs. time trade-offs

3. **⚙️ Machine Control** - Plant Parameter Management
   - Real-time parameter monitoring
   - Operational profile application
   - System status indicators

4. **📊 Live Data** - Performance Monitoring
   - Live plant data visualization
   - Key performance indicators
   - Detailed parameter breakdowns

### Operational Profiles

- **🟢 Startup Profile**: Safe startup parameters (50% load, 900 RPM, 100 bar)
- **🔴 High Performance**: Maximum throughput (85% load, 1100 RPM, 150 bar)
- **🟡 Eco Mode**: Energy efficient operation (60% load, 950 RPM, 110 bar)

### SMS Notifications

Send notifications to:
- **👷 Operator**: +916303005452 (Plant operations)
- **🔧 Engineer**: +916303005452 (Technical support)
- **🛠️ Technician**: +916303005452 (Maintenance)

## 🔧 Technical Architecture

### Optimization Engine
- **Algorithm**: NSGA-II (Non-dominated Sorting Genetic Algorithm II)
- **Objectives**: Minimize energy consumption and grinding time
- **Model**: Scikit-learn regression model with StandardScaler
- **Features**: 22 input parameters covering raw materials and grinding settings

### AI Agent System
- **Chat Agent**: Rule-based with context awareness
- **SMS Agent**: Twilio integration for notifications
- **Profile Agent**: Operational profile management

### Data Pipeline
- **Synthetic Data**: Realistic plant data generation
- **Live Monitoring**: Continuous parameter tracking
- **Performance Analytics**: Efficiency scoring and trend analysis

## 🐳 Docker Configuration

The project includes complete Docker support:

- **Multi-stage build** for optimized image size
- **Health checks** for container monitoring
- **Resource limits** for stable operation
- **Volume support** for data persistence
- **Compose setup** for easy deployment

### Docker Commands

```bash
# Build the image
docker build -t jkc-cement-dashboard .

# Run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the container
docker-compose down
```



This verifies:
- ✅ All imports and dependencies
- ✅ Optimization functionality
- ✅ Prediction model accuracy
- ✅ Integration components

## 🔧 Customization

### Adding New Features

1. **New Optimization Objectives**: Modify `optimize.py` and update the dashboard
2. **Additional Profiles**: Extend the `CementPlantController` class
3. **New Data Sources**: Replace synthetic data with real API endpoints
4. **Custom Agents**: Add new agent implementations in the `manager/sub_agents/` directory

### Configuration Options

- Adjust optimization bounds in `BOUNDS` list
- Modify operational profile parameters
- Configure SMS recipient numbers
- Customize UI themes and styling

## 🚨 Troubleshooting

### Common Issues

1. **Dependency Errors**
   ```bash
   pip install -r requirements.txt
   ```

2. **Port Conflicts**
   ```bash
   # Use a different port
   streamlit run integrated_dashboard.py --server.port=8080
   ```

3. **Model File Issues**
   - Ensure `final_regressor.sav` and `scaler.pkl` are present
   - Verify file paths in the code

4. **SMS Configuration**
   - Set Twilio credentials as environment variables
   - Or use demo mode for testing

### Performance Tips

- Use smaller population sizes for faster optimization
- Enable auto-refresh only when needed
- Monitor memory usage for large optimizations

## 📞 Support

For technical support or questions about this POC, please contact the development team or refer to the inline documentation in the code.

## 📄 License

This project is developed as a proof-of-concept for cement plant optimization and is intended for demonstration purposes.

## 🙏 Acknowledgments

- **JKC Cement** for the optimization challenge and domain expertise
- **Google Vertex AI** for machine learning capabilities
- **Streamlit** for the powerful dashboard framework
- **Pymoo** for the NSGA-II implementation
- **Twilio** for SMS notification services

---

**🏭 JKC Cement Optimization POC** - Transforming cement production through AI-powered optimization and real-time control.
