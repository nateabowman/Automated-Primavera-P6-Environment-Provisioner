#!/bin/bash
# Setup script for Primavera P6 Environment Provisioner

echo "Setting up Primavera P6 Environment Provisioner..."

# Create necessary directories
echo "Creating directories..."
mkdir -p logs
mkdir -p ansible/inventory
mkdir -p config

# Copy example config if config.yaml doesn't exist
if [ ! -f "config/config.yaml" ]; then
    echo "Creating config/config.yaml from example..."
    cp config/config.example.yaml config/config.yaml
    echo "Please edit config/config.yaml with your settings"
fi

# Setup Python virtual environment
echo "Setting up Python virtual environment..."
cd backend
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cd ..

# Setup Node.js dependencies
echo "Setting up Node.js dependencies..."
cd frontend
if [ ! -d "node_modules" ]; then
    npm install
fi
cd ..

echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit config/config.yaml with your Proxmox and Virtualmin credentials"
echo "2. Start the backend: cd backend && source venv/bin/activate && python app.py"
echo "3. Start the frontend: cd frontend && npm start"

