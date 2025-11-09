#!/bin/bash

# Setup script for Methane Emissions Monitoring Pipeline
# This script automates the initial setup process

set -e  # Exit on error

echo "=================================================="
echo "Methane Emissions Monitoring Pipeline - Setup"
echo "=================================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Error: Python 3.8 or higher required. Found: $python_version"
    exit 1
fi
echo "✓ Python $python_version found"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ -d "venv" ]; then
    echo "Virtual environment already exists. Skipping..."
else
    python3 -m venv venv
    echo "✓ Virtual environment created"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1
echo "✓ pip upgraded"
echo ""

# Install dependencies
echo "Installing dependencies..."
echo "(This may take a few minutes)"
pip install -r requirements.txt > /dev/null 2>&1
echo "✓ Dependencies installed"
echo ""

# Create directory structure
echo "Creating directory structure..."
mkdir -p data/raw/methane
mkdir -p data/raw/weather
mkdir -p data/processed
mkdir -p data/results/plots
mkdir -p logs
echo "✓ Directories created"
echo ""

# Check for credentials
echo "Checking credentials..."
echo ""

credentials_ok=true

# Check Copernicus credentials in config.yaml
if grep -q "YOUR_USERNAME" config.yaml; then
    echo "⚠️  Copernicus credentials not configured in config.yaml"
    credentials_ok=false
fi

# Check CDS API credentials
if [ ! -f "$HOME/.cdsapirc" ]; then
    echo "⚠️  CDS API credentials not found at ~/.cdsapirc"
    credentials_ok=false
fi

if [ "$credentials_ok" = true ]; then
    echo "✓ Credentials configured"
else
    echo ""
    echo "❌ Credentials need to be configured:"
    echo ""
    echo "1. Copernicus Data Space (for satellite data):"
    echo "   - Register at: https://dataspace.copernicus.eu/"
    echo "   - Update 'credentials' section in config.yaml"
    echo ""
    echo "2. Climate Data Store (for weather data):"
    echo "   - Register at: https://cds.climate.copernicus.eu/"
    echo "   - Get API key from: https://cds.climate.copernicus.eu/api-how-to"
    echo "   - Create ~/.cdsapirc with:"
    echo "       url: https://cds.climate.copernicus.eu/api/v2"
    echo "       key: YOUR_UID:YOUR_API_KEY"
    echo ""
fi

echo ""
echo "=================================================="
echo "Setup Complete!"
echo "=================================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Configure credentials (if not already done)"
echo "2. Edit config.yaml to set your region and time period"
echo "3. Run the pipeline:"
echo "   python run_pipeline.py"
echo ""
echo "4. Launch the dashboard:"
echo "   streamlit run dashboard/app.py"
echo ""
echo "See QUICKSTART.md for detailed instructions."
echo ""
echo "=================================================="
