@echo off
REM Startup script for NSWGame Downloader on Windows

echo.
echo ================================================
echo NSWGame Downloader - Windows Startup Script
echo ================================================
echo.

REM Check Python version
echo Checking Python version...
python --version >nul 2>&1 || (
    echo Python is not installed or not in PATH.
    echo Please install Python 3.10 or higher.
    echo Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
)

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Installing/updating dependencies...
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

REM Check if .env exists
if not exist ".env" (
    echo Creating .env file from template...
    if exist ".env.example" (
        copy .env.example .env
        echo Please edit .env file with your configuration
    )
)

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "data" mkdir data

echo.
echo ================================================
echo Starting FlareSolverr container...
echo ================================================
echo.

REM Check if docker is installed
where docker >nul 2>&1
if %errorlevel% neq 0 (
    echo Warning: Docker is not installed. FlareSolverr will not start.
    echo Please install Docker Desktop to use FlareSolverr for Captcha bypass.
    echo Download from: https://www.docker.com/products/docker-desktop
) else (
    REM Start FlareSolverr container
    cd docker
    docker-compose up -d
    cd ..
    
    echo Waiting for FlareSolverr to be ready...
    timeout /t 5
)

echo.
echo ================================================
echo Starting NSWGame Downloader...
echo ================================================
echo.

python -m app.main

call venv\Scripts\deactivate.bat
pause
