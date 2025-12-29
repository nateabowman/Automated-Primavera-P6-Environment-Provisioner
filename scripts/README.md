# PowerShell Scripts

This directory contains PowerShell scripts for Windows VM configuration.

## configure-windows.ps1

Configures a Windows VM for P6 EPPM deployment. This script:
- Configures WinRM for remote management
- Sets up Windows Firewall rules
- Installs required Windows features
- Creates installation directories
- Configures environment variables
- Sets the hostname

### Usage

```powershell
.\configure-windows.ps1 -VMIP "192.168.1.100" -Hostname "p6-env-01" -AdminUser "Administrator" -AdminPass "Password123"
```

### Prerequisites

- WinRM must be enabled on the target VM
- Administrator credentials
- Network connectivity to the VM

