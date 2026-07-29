#!/bin/bash
# AutoTranscriber Run Script for macOS/Linux

# Activate virtual environment
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
else
    echo "Virtual environment not found. Running setup first..."
    chmod +x setup.sh
    ./setup.sh
    source venv/bin/activate
fi

# Run the application
python main.py
