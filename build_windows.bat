@echo off
REM Build script for Windows executable using PyInstaller

echo ========================================
echo Building NSWGame Downloader for Windows
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    exit /b 1
)

REM Check if virtual environment exists
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/upgrade dependencies
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

REM Clean previous builds
echo Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

REM Build the executable
echo.
echo Building executable...
pyinstaller build_spec.spec

REM Check if build was successful
if exist "dist\NSWGameDownloader.exe" (
    echo.
    echo ========================================
    echo Build successful!
    echo Executable location: dist\NSWGameDownloader.exe
    echo ========================================
    
    REM Create release directory
    if not exist "release" mkdir release
    
    REM Copy executable and required files
    echo Creating release package...
    xcopy /Y "dist\NSWGameDownloader.exe" "release\"
    if exist "app\resources\app_icon.ico" xcopy /Y "app\resources\app_icon.ico" "release\"
    if exist "README.md" xcopy /Y "README.md" "release\"
    if exist "LICENSE" xcopy /Y "LICENSE" "release\"
    
    REM Create a zip file (requires PowerShell)
    echo Creating zip archive...
    powershell -Command "Compress-Archive -Path 'release\*' -DestinationPath 'NSWGameDownloader-Windows.zip' -Force"
    
    echo.
    echo Release package created: NSWGameDownloader-Windows.zip
) else (
    echo.
    echo ========================================
    echo Build failed! Check errors above.
    echo ========================================
    exit /b 1
)

REM Deactivate virtual environment
deactivate

echo.
echo Done!
pause
