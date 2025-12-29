# Architecture Documentation

## System Overview

The Primavera P6 Environment Provisioner is a full-stack application that automates the creation and management of P6 EPPM sandbox environments. It integrates with Proxmox for VM management and Virtualmin for web hosting.

## Components

### Backend (Python/Flask)

**Core Modules:**
- `app.py`: Main Flask application with REST API endpoints
- `database.py`: SQLAlchemy models for environments, snapshots, and tasks
- `proxmox_client.py`: Proxmox API integration for VM operations
- `virtualmin_client.py`: Virtualmin API integration for domain management
- `environment_manager.py`: Orchestrates the provisioning workflow
- `task_runner.py`: Executes provisioning tasks asynchronously

**Key Features:**
- RESTful API with JWT authentication
- Background task execution using threading
- Scheduled rebuilds using APScheduler
- SQLite/PostgreSQL/MySQL database support

### Frontend (React)

**Components:**
- `Dashboard.js`: Overview with statistics and recent tasks
- `Environments.js`: List and manage environments
- `EnvironmentDetail.js`: Detailed view with snapshots
- `Tasks.js`: Task monitoring and history
- `Login.js`: Authentication
- `Layout.js`: Main application layout with navigation

**Features:**
- Material-UI for modern interface
- Real-time updates via polling
- Responsive design

### Automation Layer

**Ansible Playbooks:**
- `install-weblogic.yml`: Installs and configures Oracle WebLogic Server
- `deploy-p6-eppm.yml`: Deploys Primavera P6 EPPM application

**PowerShell Scripts:**
- `configure-windows.ps1`: Configures Windows VMs for P6 deployment

## Data Flow

### Environment Creation Flow

1. **User Request**: User creates environment via React UI
2. **API Endpoint**: POST `/api/environments` receives request
3. **Task Creation**: TaskRunner creates ProvisioningTask and Environment records
4. **Background Thread**: TaskRunner spawns thread to execute provisioning
5. **VM Creation**: ProxmoxClient creates VM from template
6. **VM Configuration**: PowerShell script configures Windows
7. **WebLogic Installation**: Ansible playbook installs WebLogic
8. **P6 Deployment**: Ansible playbook deploys P6 EPPM
9. **Domain Registration**: VirtualminClient creates domain
10. **Status Update**: Environment status updated to 'active'

### Snapshot Flow

1. **User Request**: User creates snapshot via UI
2. **API Endpoint**: POST `/api/environments/{id}/snapshot`
3. **Snapshot Creation**: ProxmoxClient creates VM snapshot
4. **Database Record**: Snapshot record created in database
5. **Status Update**: Snapshot status updated to 'ready'

### Rollback Flow

1. **User Request**: User selects snapshot to rollback
2. **API Endpoint**: POST `/api/environments/{id}/rollback`
3. **VM Stop**: ProxmoxClient stops VM
4. **Snapshot Restore**: ProxmoxClient restores from snapshot
5. **VM Start**: ProxmoxClient starts VM
6. **Status Update**: Environment status updated

## Integration Points

### Proxmox Integration

- **API**: Proxmox REST API (via proxmoxer library)
- **Operations**: VM create, clone, delete, snapshot, rollback
- **Authentication**: Username/password or API tokens

### Virtualmin Integration

- **API**: Virtualmin Remote API (HTTP POST)
- **Operations**: Domain create, delete, subdomain management
- **Authentication**: HTTP Basic Auth

### Ansible Integration

- **Connection**: WinRM for Windows hosts
- **Execution**: Subprocess calls from Python
- **Inventory**: Dynamically generated per environment

## Database Schema

### Environments Table
- `id`: Primary key
- `name`: Environment name (unique)
- `status`: Current status (pending, provisioning, active, error, deleted)
- `vm_id`: Proxmox VM ID
- `vm_ip`: VM IP address
- `vm_hostname`: VM hostname
- `virtualmin_domain`: Virtualmin domain name
- `config`: JSON configuration
- `created_at`, `updated_at`: Timestamps

### Snapshots Table
- `id`: Primary key
- `environment_id`: Foreign key to environments
- `name`: Snapshot name
- `proxmox_snapshot`: Proxmox snapshot identifier
- `status`: Snapshot status (pending, creating, ready, error)
- `created_at`: Timestamp

### ProvisioningTasks Table
- `id`: Primary key
- `environment_id`: Foreign key to environments
- `task_type`: Type of task (create, delete, clone, rebuild, snapshot, rollback)
- `status`: Task status (queued, running, completed, failed)
- `progress`: Progress percentage (0-100)
- `message`: Status message
- `error`: Error message if failed
- `created_at`, `started_at`, `completed_at`: Timestamps

## Security Considerations

1. **Authentication**: JWT tokens for API access
2. **Credentials**: Store in config file (use secrets management in production)
3. **Network**: Use HTTPS for API communication
4. **Database**: Use strong passwords and encryption at rest
5. **VM Access**: Secure WinRM and SSH access

## Scalability

- **Horizontal Scaling**: Multiple backend instances with shared database
- **Task Queue**: Consider using Celery/RQ for distributed task execution
- **Caching**: Add Redis for session/token caching
- **Load Balancing**: Use nginx/HAProxy for frontend

## Monitoring

- **Logging**: Structured logging to files
- **Health Checks**: `/api/health` endpoint
- **Task Status**: Real-time task progress tracking
- **Metrics**: Consider adding Prometheus metrics

## Error Handling

- **Retry Logic**: Implement retries for transient failures
- **Error Recovery**: Automatic cleanup on failed provisioning
- **Notifications**: Email/Slack notifications for failures
- **Logging**: Comprehensive error logging

