#!/bin/bash

# GoofyVidCreator Frontend Launch Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "========================================="
echo "  GoofyVidCreator - Clip Review Tool"
echo "========================================="

# Try to find a suitable Python (prefer 3.10+)
PYTHON=""

# Check common locations for Python 3.10+
PYTHON_PATHS=(
    "/opt/homebrew/bin/python3.12"
    "/opt/homebrew/bin/python3.11"
    "/opt/homebrew/bin/python3.10"
    "/usr/local/bin/python3.12"
    "/usr/local/bin/python3.11"
    "/usr/local/bin/python3.10"
    "python3.12"
    "python3.11"
    "python3.10"
)

for py in "${PYTHON_PATHS[@]}"; do
    if command -v "$py" &> /dev/null || [ -x "$py" ]; then
        version=$("$py" -c 'import sys; print(sys.version_info.minor)' 2>/dev/null)
        if [ -n "$version" ] && [ "$version" -ge 10 ]; then
            PYTHON="$py"
            echo "Using $py (Python 3.$version)"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo ""
    echo "ERROR: Python 3.10+ is required but not found."
    echo ""
    echo "The vo2viz codebase uses Python 3.10+ syntax (Type | None)."
    echo ""
    echo "To install Python 3.10+ on macOS:"
    echo "  brew install python@3.11"
    echo ""
    echo "Or create a virtual environment manually:"
    echo "  /opt/homebrew/bin/python3.11 -m venv venv"
    echo "  source venv/bin/activate"
    echo "  pip install -r requirements.txt"
    echo "  pip install -e .."
    echo "  python -m uvicorn server:app --reload"
    echo ""
    exit 1
fi

# Load .env file if it exists
if [ -f "../.env" ]; then
    echo "Loading environment from ../.env"
    set -a
    source ../.env
    set +a
fi

# Check for required environment variables
if [ -z "$OPENAI_API_KEY" ]; then
    echo ""
    echo "Warning: OPENAI_API_KEY not set. AI processing won't work."
    echo "Set it in .env file or: export OPENAI_API_KEY=your_key_here"
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo ""
    echo "Creating virtual environment..."
    "$PYTHON" -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies if needed
if ! python -c "import fastapi" 2>/dev/null; then
    echo "Installing frontend dependencies..."
    pip install --upgrade pip
    pip install -r requirements.txt
fi

# Install vo2viz if needed
if ! python -c "import vo2viz" 2>/dev/null; then
    echo "Installing vo2viz package..."
    pip install -e ..
fi

echo ""
echo "Starting server at http://localhost:8000"
echo "Press Ctrl+C to stop"
echo ""

# Run the server
python -m uvicorn server:app --host 0.0.0.0 --port 8000 --reload
