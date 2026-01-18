#!/bin/bash
# Build script for Linux executable using PyInstaller

set -e  # Exit on error

echo "========================================"
echo "Building NSWGame Downloader for Linux"
echo "========================================"
echo

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install/upgrade dependencies
echo "Installing dependencies..."
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

# Clean previous builds
echo "Cleaning previous builds..."
rm -rf build dist

# Build the executable
echo
echo "Building executable..."
pyinstaller build_spec.spec

# Check if build was successful
if [ -f "dist/NSWGameDownloader" ]; then
    echo
    echo "========================================"
    echo "Build successful!"
    echo "Executable location: dist/NSWGameDownloader"
    echo "========================================"
    
    # Create release directory
    mkdir -p release
    
    # Copy executable and required files
    echo "Creating release package..."
    cp dist/NSWGameDownloader release/
    [ -f "app/resources/app_icon.png" ] && cp app/resources/app_icon.png release/
    [ -f "README.md" ] && cp README.md release/
    [ -f "LICENSE" ] && cp LICENSE release/
    
    # Make executable
    chmod +x release/NSWGameDownloader
    
    # Create a tar.gz archive
    echo "Creating tar.gz archive..."
    tar -czf NSWGameDownloader-Linux.tar.gz -C release .
    
    echo
    echo "Release package created: NSWGameDownloader-Linux.tar.gz"
else
    echo
    echo "========================================"
    echo "Build failed! Check errors above."
    echo "========================================"
    exit 1
fi

# Deactivate virtual environment
deactivate

echo
echo "Done!"
