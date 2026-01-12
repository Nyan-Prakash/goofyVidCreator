#!/bin/bash

# Set the PYTHONPATH to include the src directory
export PYTHONPATH="/Users/nyanprakash/Desktop/ihate/GoofyVidCreator/src:$PYTHONPATH"

# Load environment variables from .env file
if [ -f "../.env" ]; then
    export $(grep -v '^#' ../.env | xargs)
    echo "✅ Loaded API keys from .env file"
fi

# Change to frontend directory
cd "$(dirname "$0")"

# Run the Flask server with Python 3.10
echo "🚀 Starting GoofyVidCreator Web App..."
echo "📂 Working directory: $(pwd)"
echo "🌐 Open http://localhost:5000 in your browser"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Use Python 3.10 (required for type hint syntax)
/opt/homebrew/bin/python3.10 app.py
