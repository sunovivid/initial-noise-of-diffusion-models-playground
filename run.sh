#!/bin/bash

echo "==================================="
echo "Interactive Noise Manipulation GUI"
echo "==================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies if needed
if ! python -c "import gradio" 2>/dev/null; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
else
    echo "Dependencies already installed"
fi

# Check device
echo ""
echo "Checking CUDA availability..."
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}'); print(f'Device: {\"cuda\" if torch.cuda.is_available() else \"cpu\"}')"

# Run the application
echo ""
echo "Starting application..."
echo "Access at: http://localhost:7860"
echo "Press Ctrl+C to stop"
echo ""
python app.py
