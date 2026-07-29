#!/bin/bash
# AutoTranscriber Setup Script for macOS/Linux

echo "================================"
echo "AutoTranscriber Setup"
echo "================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.8+ from python.org or using your package manager"
    exit 1
fi

echo "[1/4] Python found: $(python3 --version)"
echo ""

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "[2/4] Creating virtual environment..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to create virtual environment"
        exit 1
    fi
else
    echo "[2/4] Virtual environment already exists"
fi
echo ""

# Activate venv
echo "[3/4] Activating virtual environment..."
source venv/bin/activate
echo ""

# Install requirements
echo "[4/4] Installing Python packages..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install packages"
    exit 1
fi
echo ""

# Check for .env file
if [ ! -f ".env" ]; then
    echo "================================"
    echo "IMPORTANT: API Key Configuration"
    echo "================================"
    echo ""
    echo "Copy .env.example to .env and add your Gemini API key:"
    echo ""
    echo "1. Go to: https://aistudio.google.com/apikey"
    echo "2. Click 'Create API Key'"
    echo "3. Copy your key"
    echo "4. Create .env file and add: GEMINI_API_KEY=your_key_here"
    echo ""
    cp .env.example .env
    echo ".env file created. Edit it with your API key."
    echo ""
fi

echo "================================"
echo "Setup Complete!"
echo "================================"
echo ""
echo "To run the application:"
echo "  python main.py"
echo ""
echo "Or use: ./run.sh"
echo ""
