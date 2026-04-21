#!/bin/bash
# Setup environment for MP Material Search using uv

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$PROJECT_DIR/.venv"

# Change to project directory for uv sync
cd "$PROJECT_DIR"

# Create virtual environment with uv if it doesn't exist
if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment with uv..."
    uv venv "$VENV_DIR"
fi

# Activate virtual environment
source "$VENV_DIR/bin/activate"

# Sync dependencies using uv
echo "Installing dependencies with uv..."
uv sync

# Check for MP_API_KEY
if [ -z "$MP_API_KEY" ]; then
    echo ""
    echo "MP_API_KEY not set. Please either:"
    echo "  1. Set environment variable: export MP_API_KEY=your_key"
    echo "  2. Or create a .env file in resources/ with: MP_API_KEY=your_key"
    echo ""
fi

echo ""
echo "Environment ready! To run the search script:"
echo "  source \"$VENV_DIR/bin/activate\""
echo "  python \"$SCRIPT_DIR/filter_materials.py\" [options]"
echo ""
