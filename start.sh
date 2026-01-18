#!/bin/bash
# Startup script for NSWGame Downloader on Ubuntu/Linux

set -e

echo "================================================"
echo "NSWGame Downloader - Linux Startup Script"
echo "================================================"
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version || { echo "Python 3 is not installed. Please install Python 3.10 or higher."; exit 1; }

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing/updating dependencies..."
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "Please edit .env file with your configuration"
    fi
fi

# Create necessary directories
mkdir -p logs data

echo ""
echo "================================================"
echo "Starting FlareSolverr container..."
echo "================================================"
echo ""

# Check if docker is installed
if ! command -v docker &> /dev/null; then
    echo "Warning: Docker is not installed. FlareSolverr will not start."
    echo "Please install Docker to use FlareSolverr for Captcha bypass."
    echo "Visit: https://docs.docker.com/get-docker/"
else
    # Start FlareSolverr container
    cd docker
    docker-compose up -d
    cd ..
    
    echo "Waiting for FlareSolverr to be ready..."
    sleep 5
fi

echo ""
echo "================================================"
echo "Starting NSWGame Downloader..."
echo "================================================"
echo ""

python -m app.main

deactivate
