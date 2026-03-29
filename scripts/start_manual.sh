#!/bin/bash

echo "========================================"
echo "  AI News Publisher - Manual Input Mode"
echo "========================================"
echo ""

cd "$(dirname "$0")/.."

echo "[1/3] Activating virtual environment..."
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "     Virtual environment activated"
else
    echo "Error: Virtual environment not found"
    exit 1
fi
echo ""

echo "[2/3] Checking config files..."
if [ ! -f "config.yaml" ]; then
    echo "Warning: config.yaml not found"
fi
if [ ! -f ".env" ]; then
    echo "Warning: .env not found, please create and configure"
fi
echo ""

echo "[3/3] Starting manual input mode..."
echo "You will be prompted to enter topic/URL/article content"
echo ""
python main.py --fetcher user_shell_input

if [ $? -ne 0 ]; then
    echo ""
    echo "Program exited with error code: $?"
    read -p "Press Enter to continue..."
fi
