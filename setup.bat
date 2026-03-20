@echo off
REM Windows setup script

echo Skylanders .sky File Editor Setup
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found
    echo Please install Python 3.7 or higher from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo.
python --version
echo.

REM Install requirements
echo Installing dependencies...
pip install -r requirements.txt

if %errorlevel% equ 0 (
    echo.
    echo Setup complete!
    echo.
    echo To run the GUI, double-click run_gui.bat or use:
    echo   python skylanders-edit-tool.py
    echo.
) else (
    echo.
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

pause
