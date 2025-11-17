#!/bin/bash

# Pump.fun Sniper Bot - Launch Script

echo "🎯 Pump.fun Sniper Bot"
echo "======================"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found"
    echo ""
    echo "Please create a .env file with:"
    echo "  PUBLIC_KEY=your_wallet_public_key"
    echo "  PRIVATE_KEY=your_base58_private_key"
    echo ""
    exit 1
fi

# Check if required packages are installed
echo "📦 Checking dependencies..."
python3 -c "import streamlit" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ Streamlit not installed"
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

python3 -c "import websockets" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ websockets not installed"
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

echo "✅ Dependencies OK"
echo ""

# Launch dashboard
echo "🚀 Launching Sniper Dashboard..."
echo ""
echo "Dashboard will open at: http://localhost:8501"
echo ""
echo "Press CTRL+C to stop"
echo ""

streamlit run sniper_dashboard.py
