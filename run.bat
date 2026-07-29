@echo off
REM AutoTranscriber Run Script for Windows

REM Activate virtual environment
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
) else (
    echo Virtual environment not found. Running setup first...
    call setup.bat
    call venv\Scripts\activate.bat
)

REM Run the application
python main.py

pause
