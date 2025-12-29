# PowerShell setup script for Primavera P6 Environment Provisioner

Write-Host "Setting up Primavera P6 Environment Provisioner..." -ForegroundColor Green

# Create necessary directories
Write-Host "Creating directories..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "logs" | Out-Null
New-Item -ItemType Directory -Force -Path "ansible\inventory" | Out-Null
New-Item -ItemType Directory -Force -Path "config" | Out-Null

# Copy example config if config.yaml doesn't exist
if (-not (Test-Path "config\config.yaml")) {
    Write-Host "Creating config\config.yaml from example..." -ForegroundColor Yellow
    Copy-Item "config\config.example.yaml" "config\config.yaml"
    Write-Host "Please edit config\config.yaml with your settings" -ForegroundColor Yellow
}

# Setup Python virtual environment
Write-Host "Setting up Python virtual environment..." -ForegroundColor Yellow
Set-Location backend
if (-not (Test-Path "venv")) {
    python -m venv venv
}
.\venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
Set-Location ..

# Setup Node.js dependencies
Write-Host "Setting up Node.js dependencies..." -ForegroundColor Yellow
Set-Location frontend
if (-not (Test-Path "node_modules")) {
    npm install
}
Set-Location ..

Write-Host "Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Edit config\config.yaml with your Proxmox and Virtualmin credentials"
Write-Host "2. Start the backend: cd backend && .\venv\Scripts\Activate.ps1 && python app.py"
Write-Host "3. Start the frontend: cd frontend && npm start"

