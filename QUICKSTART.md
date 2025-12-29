# Quick Start Guide

Get up and running with the Primavera P6 Environment Provisioner in 5 minutes.

## Prerequisites Check

- [ ] Python 3.8+ installed
- [ ] Node.js 16+ installed
- [ ] Ansible 2.9+ installed
- [ ] Proxmox server accessible
- [ ] Virtualmin server accessible
- [ ] Windows Server template in Proxmox

## Step 1: Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd "Automated Primavera P6 Environment Provisioner"

# Run setup script
# Linux/macOS:
chmod +x setup.sh && ./setup.sh

# Windows:
.\setup.ps1
```

## Step 2: Configure

Edit `config/config.yaml`:

```yaml
proxmox:
  host: "https://your-proxmox:8006"
  username: "root@pam"
  password: "your-password"
  node: "pve"

virtualmin:
  host: "https://your-virtualmin:10000"
  username: "admin"
  password: "your-password"

vm_config:
  template_vm_id: 100  # Your Windows template ID
```

## Step 3: Start Services

**Terminal 1 - Backend:**
```bash
cd backend
source venv/bin/activate  # Windows: venv\Scripts\Activate.ps1
python app.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm start
```

## Step 4: Access Dashboard

1. Open browser: `http://localhost:3000`
2. Login: `admin` / `admin`
3. Click "Create Environment"
4. Enter name and description
5. Monitor progress in real-time!

## First Environment Creation

When you create your first environment:

1. **VM Creation** (5-10 minutes)
   - Clones from template
   - Configures resources
   - Starts VM

2. **Windows Configuration** (2-5 minutes)
   - Configures WinRM
   - Sets up firewall
   - Creates directories

3. **WebLogic Installation** (15-30 minutes)
   - Downloads/installs WebLogic
   - Creates domain
   - Starts services

4. **P6 EPPM Deployment** (30-60 minutes)
   - Installs P6 EPPM
   - Configures database
   - Deploys to WebLogic

**Total Time: ~1-2 hours** (depending on network and resources)

## Next Steps

- [ ] Create your first environment
- [ ] Test cloning functionality
- [ ] Create a snapshot
- [ ] Test rollback
- [ ] Configure scheduled rebuilds
- [ ] Review logs in `logs/provisioner.log`

## Troubleshooting

**Backend won't start:**
- Check Python version: `python --version`
- Verify dependencies: `pip list`
- Check config file exists: `ls config/config.yaml`

**Frontend won't start:**
- Check Node version: `node --version`
- Reinstall dependencies: `rm -rf node_modules && npm install`

**VM creation fails:**
- Verify Proxmox connectivity
- Check template VM ID is correct
- Review Proxmox logs

**Ansible playbook fails:**
- Verify WinRM is enabled on template
- Check Windows credentials
- Review Ansible output

## Getting Help

- Check `ARCHITECTURE.md` for system design
- Review `DEPLOYMENT.md` for production setup
- Check logs in `logs/provisioner.log`
- Review API health: `curl http://localhost:5000/api/health`

## Common Commands

```bash
# Check backend health
curl http://localhost:5000/api/health

# View logs
tail -f logs/provisioner.log

# List environments (with auth token)
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:5000/api/environments

# Database location
# SQLite: backend/environments.db
# PostgreSQL/MySQL: As configured in config.yaml
```

Happy provisioning! 🚀

