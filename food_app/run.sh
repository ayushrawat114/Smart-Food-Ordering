#!/bin/bash

# Food Ordering App Startup Script

echo "====================================="
echo "Food Ordering Web Application"
echo "====================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "====================================="
echo "Starting the application..."
echo "====================================="
echo ""
echo "Access the app at: http://127.0.0.1:5000"
echo ""
echo "Demo Accounts:"
echo "  Admin - Username: admin, Password: admin123"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run the application
python app.py
