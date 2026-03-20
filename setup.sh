#!/bin/bash
# macOS/Linux setup script

echo "🔧 Setting up Skylanders .sky File Editor..."
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.7 or higher from https://www.python.org/downloads/"
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"
echo ""

# Install requirements
echo "📦 Installing dependencies..."
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Setup complete!"
    echo ""
    echo "To run the GUI, use:"
    echo "  python3 skylanders-edit-tool.py"
    echo ""
else
    echo "❌ Failed to install dependencies"
    exit 1
fi
