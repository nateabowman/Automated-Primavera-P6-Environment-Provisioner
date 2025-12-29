# Deployment Guide

## Prerequisites

### Infrastructure Requirements

1. **Proxmox VE Server**
   - Version 6.0+ recommended
   - At least one Windows Server template
   - Sufficient storage and compute resources
   - API access enabled

2. **Virtualmin Server**
   - Virtualmin 6.0+ installed
   - Remote API access configured
   - DNS management capabilities

3. **Control Server** (where provisioner runs)
   - Python 3.8+
   - Node.js 16+
   - Ansible 2.9+
   - PowerShell 5.1+ (for Windows automation)
   - Network access to Proxmox and Virtualmin
   - WinRM access to provisioned VMs

### Software Requirements

- **Backend**:
  - Python 3.8+
  - pip and virtualenv
  - All packages from `backend/requirements.txt`

- **Frontend**:
  - Node.js 16+
  - npm or yarn
  - All packages from `frontend/package.json`

- **Automation**:
  - Ansible 2.9+ with Windows support
  - `ansible[windows]` collection
  - PowerShell 5.1+ or PowerShell Core

## Installation Steps

### 1. Clone Repository

```bash
git clone <repository-url>
cd "Automated Primavera P6 Environment Provisioner"
```

### 2. Configure System

Edit `config/config.yaml`:

```yaml
proxmox:
  host: "https://your-proxmox-server:8006"
  username: "root@pam"
  password: "your-secure-password"
  node: "pve"
  verify_ssl: true  # Set to false only for testing

virtualmin:
  host: "https://your-virtualmin-server:10000"
  username: "admin"
  password: "your-secure-password"
  verify_ssl: true

vm_config:
  template_vm_id: 100  # Your Windows template VM ID
  default_memory: 4096
  default_cores: 2
  default_disk_size: "50G"
```

### 3. Setup Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4. Setup Frontend

```bash
cd frontend
npm install
```

### 5. Initialize Database

The database will be created automatically on first run. For production, configure PostgreSQL or MySQL in `config/config.yaml`.

### 6. Prepare Proxmox Template

1. Create a Windows Server VM in Proxmox
2. Install Windows Server (2016/2019/2022)
3. Install Java JDK 8+
4. Enable WinRM:
   ```powershell
   Enable-PSRemoting -Force
   Set-Item WSMan:\localhost\Client\TrustedHosts -Value "*" -Force
   ```
5. Create Proxmox template from this VM
6. Note the template VM ID

### 7. Prepare Installers

Place the following installers on the template VM or in a shared location:
- Oracle WebLogic Server installer (JAR file)
- Primavera P6 EPPM installer (EXE file)
- Java JDK installer (if not pre-installed)

Update paths in Ansible playbooks or config if needed.

## Running the Application

### Development Mode

**Backend:**
```bash
cd backend
source venv/bin/activate
python app.py
```

**Frontend:**
```bash
cd frontend
npm start
```

Access dashboard at `http://localhost:3000`

### Production Deployment

#### Backend (using Gunicorn)

```bash
cd backend
source venv/bin/activate
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

#### Frontend (build static files)

```bash
cd frontend
npm run build
```

Serve with nginx:

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        root /path/to/frontend/build;
        try_files $uri $uri/ /index.html;
    }
    
    location /api {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

#### Using Systemd (Linux)

Create `/etc/systemd/system/p6-provisioner.service`:

```ini
[Unit]
Description=P6 Environment Provisioner
After=network.target

[Service]
User=your-user
WorkingDirectory=/path/to/project/backend
Environment="PATH=/path/to/project/backend/venv/bin"
ExecStart=/path/to/project/backend/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 app:app

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable p6-provisioner
sudo systemctl start p6-provisioner
```

## Security Hardening

1. **Change Default Credentials**
   - Update admin username/password in backend
   - Use environment variables for sensitive config

2. **Use HTTPS**
   - Configure SSL certificates
   - Enable HTTPS in nginx/reverse proxy

3. **Database Security**
   - Use strong database passwords
   - Restrict database network access
   - Enable encryption at rest

4. **API Security**
   - Implement rate limiting
   - Use strong JWT secrets
   - Enable CORS only for trusted domains

5. **VM Security**
   - Use strong Windows passwords
   - Enable Windows Firewall
   - Keep systems updated

## Monitoring

### Logs

- Backend logs: `logs/provisioner.log`
- Application logs: Check system logs
- Task monitoring: Use the Tasks page in dashboard

### Health Checks

```bash
curl http://localhost:5000/api/health
```

### Database Backup

For SQLite:
```bash
cp environments.db environments.db.backup
```

For PostgreSQL:
```bash
pg_dump -U user -d database > backup.sql
```

## Troubleshooting

### Common Issues

1. **VM Creation Fails**
   - Check Proxmox connectivity
   - Verify template VM ID
   - Check Proxmox node resources

2. **Ansible Playbook Fails**
   - Verify WinRM connectivity
   - Check Windows credentials
   - Review Ansible logs

3. **Database Errors**
   - Check database connection string
   - Verify database permissions
   - Check disk space

4. **Frontend Can't Connect**
   - Verify backend is running
   - Check CORS settings
   - Verify API URL in frontend config

## Maintenance

### Regular Tasks

1. **Database Cleanup**: Remove old tasks and deleted environments
2. **Snapshot Cleanup**: Remove old snapshots (configured in scheduler)
3. **Log Rotation**: Rotate log files regularly
4. **Updates**: Keep dependencies updated
5. **Backups**: Regular database and config backups

### Scheduled Rebuilds

Configure in `config/config.yaml`:
```yaml
scheduler:
  enabled: true
  rebuild_schedule: "0 2 * * 0"  # Every Sunday at 2 AM
  cleanup_old_snapshots_days: 30
```

