@echo off
REM AutoTranscriber Setup Script for Windows

echo ================================
echo AutoTranscriber Setup
echo ================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from python.org
    pause
    exit /b 1
)

echo [1/4] Python found
echo.

REM Check if venv exists
if not exist venv (
    echo [2/4] Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
) else (
    echo [2/4] Virtual environment already exists
)
echo.

REM Activate venv
echo [3/4] Activating virtual environment...
call venv\Scripts\activate.bat
echo.

REM Install requirements
echo [4/4] Installing Python packages...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: Failed to install packages
    pause
    exit /b 1
)
echo.

REM Check for .env file
if not exist .env (
    echo ================================
    echo IMPORTANT: API Key Configuration
    echo ================================
    echo.
    echo Copy .env.example to .env and add your Gemini API key:
    echo.
    echo 1. Go to: https://aistudio.google.com/apikey
    echo 2. Click "Create API Key"
    echo 3. Copy your key
    echo 4. Create .env file and add: GEMINI_API_KEY=your_key_here
    echo.
    copy .env.example .env
    echo .env file created. Edit it with your API key.
    echo.
)

echo ================================
echo Setup Complete!
echo ================================
echo.
echo To run the application:
echo   python main.py
echo.
echo Or use: run.bat
echo.
pause
