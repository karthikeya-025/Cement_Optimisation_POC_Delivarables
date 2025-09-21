#!/bin/bash

# JKC Cement Optimization Dashboard - Docker Build & Run Script
echo "🏭 JKC Cement Optimization Dashboard - Docker Setup"
echo "=================================================="

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is available
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not available. Please install Docker Compose."
    exit 1
fi

# Function to check if port is available
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null ; then
        echo "❌ Port $1 is already in use. Please free the port or choose a different one."
        exit 1
    fi
}

# Check if port 8501 is available
check_port 8501

echo "✅ Docker and Docker Compose are available"
echo "🔧 Building Docker image..."

# Build the Docker image
if docker build -t jkc-cement-dashboard .; then
    echo "✅ Docker image built successfully"
else
    echo "❌ Docker build failed"
    exit 1
fi

echo "🚀 Starting the dashboard container..."
echo "📊 Dashboard will be available at: http://localhost:8501"
echo "⏳ Please wait while the container starts..."

# Run using Docker Compose
if command -v docker-compose &> /dev/null; then
    docker-compose up -d
else
    docker compose up -d
fi

# Wait for the container to start
echo "🔄 Waiting for the dashboard to start..."
sleep 5

# Check if the container is running
if docker ps | grep -q "jkc-cement-dashboard"; then
    echo "✅ Dashboard container is running successfully!"
    echo ""
    echo "📋 Quick Commands:"
    echo "   View logs: docker-compose logs -f"
    echo "   Stop dashboard: docker-compose down"
    echo "   Restart: docker-compose restart"
    echo "   View containers: docker ps"
    echo ""
    echo "🌐 Open your browser and go to: http://localhost:8501"
    echo ""
    echo "🏭 Enjoy your JKC Cement Optimization Dashboard!"
else
    echo "❌ Container failed to start. Check logs with: docker-compose logs"
    exit 1
fi
