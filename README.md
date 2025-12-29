# Automated Primavera P6 Environment Provisioner

A fully automated system for provisioning, managing, and maintaining Primavera P6 EPPM sandbox environments. This solution integrates with Proxmox for VM management, Virtualmin for web hosting, and provides a comprehensive React-based admin dashboard.

## Features

- **Automated Environment Provisioning**: Deploy complete P6 EPPM environments with Windows VMs, WebLogic, and database configuration
- **Environment Cloning**: Clone existing environments for quick sandbox creation
- **Scheduled Rebuilds**: Automatically rebuild environments on a schedule
- **Snapshot & Rollback**: Create snapshots and rollback to previous states
- **Dashboard Management**: React-based admin panel for environment management
- **Multi-API Integration**: Proxmox API for VM management, Virtualmin API for web hosting

## Architecture

```
├── backend/              # Python Flask API server
├── ansible/              # Ansible playbooks for P6 deployment
├── scripts/              # PowerShell scripts for Windows configuration
├── frontend/             # React admin dashboard
├── config/               # Configuration files
└── database/             # Database schema and migrations
```

## Prerequisites

- Python 3.8+
- Node.js 16+
- Ansible 2.9+
- PowerShell 5.1+ (for Windows automation)
- Proxmox VE server with API access
- Virtualmin server with API access
- Windows Server templates in Proxmox

## Installation

### Quick Setup

**Linux/macOS:**
```bash
chmod +x setup.sh
./setup.sh
```

**Windows:**
```powershell
.\setup.ps1
```

### Manual Setup

1. **Backend Setup**:
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

2. **Frontend Setup**:
```bash
cd frontend
npm install
npm start
```

3. **Configuration**:
   - Copy `config/config.example.yaml` to `config/config.yaml`
   - Update with your Proxmox and Virtualmin credentials
   - Configure database connection
   - Set VM template ID and other VM configuration options

## Usage

1. **Start the Services**:
   - Backend API: `cd backend && python app.py` (runs on port 5000)
   - Frontend Dashboard: `cd frontend && npm start` (runs on port 3000)

2. **Access the Dashboard**:
   - Open `http://localhost:3000` in your browser
   - Default login: `admin` / `admin` (change in production!)

3. **Create Environments**:
   - Click "Create Environment" button
   - Enter name and description
   - Monitor provisioning progress in real-time

4. **Manage Environments**:
   - View all environments in the Environments page
   - Clone existing environments
   - Rebuild environments on demand
   - Create snapshots for rollback points
   - Rollback to previous snapshots

5. **Scheduled Rebuilds**:
   - Configure in `config/config.yaml` under `scheduler`
   - Uses cron format: `minute hour day month day_of_week`
   - Example: `0 2 * * 0` = Every Sunday at 2 AM

## API Endpoints

### Authentication
- `POST /api/auth/login` - Login and get JWT token

### Environments
- `GET /api/environments` - List all environments
- `POST /api/environments` - Create new environment
- `GET /api/environments/{id}` - Get environment details
- `DELETE /api/environments/{id}` - Delete environment
- `POST /api/environments/{id}/clone` - Clone environment
- `POST /api/environments/{id}/rebuild` - Rebuild environment
- `GET /api/environments/{id}/snapshots` - List snapshots
- `POST /api/environments/{id}/snapshot` - Create snapshot
- `POST /api/environments/{id}/rollback` - Rollback to snapshot

### Tasks
- `GET /api/tasks` - List all tasks
- `GET /api/tasks/{id}` - Get task status

### Health
- `GET /api/health` - Health check endpoint

## License

MIT

