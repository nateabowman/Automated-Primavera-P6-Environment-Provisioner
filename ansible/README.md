# Ansible Playbooks

This directory contains Ansible playbooks for automating P6 EPPM deployment.

## Playbooks

### install-weblogic.yml

Installs and configures Oracle WebLogic Server on Windows hosts.

**Requirements:**
- Java JDK 8+ installed
- WebLogic installer (JAR file)
- Windows host with WinRM enabled

**Variables:**
- `weblogic_version`: WebLogic version (default: 12.2.1.4.0)
- `install_path`: Installation directory (default: C:\Oracle\Middleware)
- `domain_name`: WebLogic domain name (default: p6_domain)
- `admin_port`: Admin server port (default: 7001)
- `admin_username`: Admin username (default: weblogic)
- `admin_password`: Admin password

### deploy-p6-eppm.yml

Deploys Primavera P6 EPPM to a WebLogic server.

**Requirements:**
- WebLogic Server installed and running
- P6 EPPM installer
- Database configured and accessible

**Variables:**
- `p6_version`: P6 version (default: 21.12)
- `install_path`: Installation directory (default: C:\Oracle\Primavera)
- `database_type`: Database type (Oracle, SQL Server, MySQL)
- `database_host`: Database hostname
- `database_port`: Database port
- `database_sid`: Database SID/name
- `database_username`: Database username
- `database_password`: Database password

## Usage

```bash
# Install WebLogic
ansible-playbook -i inventory/inventory_env.ini install-weblogic.yml

# Deploy P6 EPPM
ansible-playbook -i inventory/inventory_env.ini deploy-p6-eppm.yml
```

## Inventory

Inventory files are generated automatically by the backend for each environment. They follow the format:

```ini
[windows]
<vm_ip> ansible_user=Administrator ansible_password=<password> ansible_connection=winrm ansible_winrm_transport=ntlm
```

