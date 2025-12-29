# PowerShell script to configure Windows VM for P6 EPPM deployment
param(
    [Parameter(Mandatory=$true)]
    [string]$VMIP,
    
    [Parameter(Mandatory=$true)]
    [string]$Hostname,
    
    [Parameter(Mandatory=$false)]
    [string]$AdminUser = "Administrator",
    
    [Parameter(Mandatory=$false)]
    [string]$AdminPass = ""
)

$ErrorActionPreference = "Stop"

Write-Host "Configuring Windows VM: $Hostname ($VMIP)" -ForegroundColor Green

# Function to execute remote command via WinRM
function Invoke-RemoteCommand {
    param(
        [string]$ComputerName,
        [string]$ScriptBlock,
        [PSCredential]$Credential
    )
    
    try {
        $session = New-PSSession -ComputerName $ComputerName -Credential $Credential -ErrorAction Stop
        $result = Invoke-Command -Session $session -ScriptBlock ([scriptblock]::Create($ScriptBlock))
        Remove-PSSession $session
        return $result
    } catch {
        Write-Error "Failed to execute remote command: $_"
        throw
    }
}

# Create credential
$securePassword = ConvertTo-SecureString $AdminPass -AsPlainText -Force
$credential = New-Object System.Management.Automation.PSCredential($AdminUser, $securePassword)

# Configure WinRM if needed
Write-Host "Configuring WinRM..." -ForegroundColor Yellow
$winrmScript = @"
Enable-PSRemoting -Force
Set-Item WSMan:\localhost\Client\TrustedHosts -Value "*" -Force
Set-Service WinRM -StartupType Automatic
Start-Service WinRM
"@

try {
    Invoke-RemoteCommand -ComputerName $VMIP -ScriptBlock $winrmScript -Credential $credential
} catch {
    Write-Warning "WinRM configuration may have failed. Continuing..."
}

# Set hostname
Write-Host "Setting hostname to $Hostname..." -ForegroundColor Yellow
$hostnameScript = "Rename-Computer -NewName '$Hostname' -Force -Restart"
# Note: This will restart the VM, so we'll do it last

# Configure Windows Firewall
Write-Host "Configuring Windows Firewall..." -ForegroundColor Yellow
$firewallScript = @"
# Allow WinRM
Enable-NetFirewallRule -DisplayGroup "Windows Remote Management"
Enable-NetFirewallRule -DisplayGroup "Remote Desktop"

# Allow WebLogic ports
New-NetFirewallRule -DisplayName "WebLogic Admin" -Direction Inbound -LocalPort 7001 -Protocol TCP -Action Allow -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName "WebLogic Managed" -Direction Inbound -LocalPort 7002-7010 -Protocol TCP -Action Allow -ErrorAction SilentlyContinue

# Allow P6 ports
New-NetFirewallRule -DisplayName "P6 EPPM" -Direction Inbound -LocalPort 8080,8443 -Protocol TCP -Action Allow -ErrorAction SilentlyContinue
"@

Invoke-RemoteCommand -ComputerName $VMIP -ScriptBlock $firewallScript -Credential $credential

# Install required Windows features
Write-Host "Installing Windows features..." -ForegroundColor Yellow
$featuresScript = @"
Install-WindowsFeature -Name Web-Server, Web-Mgmt-Console, NET-Framework-45-ASPNET -IncludeManagementTools
"@

Invoke-RemoteCommand -ComputerName $VMIP -ScriptBlock $featuresScript -Credential $credential

# Create directories
Write-Host "Creating installation directories..." -ForegroundColor Yellow
$dirScript = @"
New-Item -ItemType Directory -Force -Path "C:\Oracle\Middleware"
New-Item -ItemType Directory -Force -Path "C:\Oracle\Primavera"
New-Item -ItemType Directory -Force -Path "C:\installers"
New-Item -ItemType Directory -Force -Path "C:\temp"
"@

Invoke-RemoteCommand -ComputerName $VMIP -ScriptBlock $dirScript -Credential $credential

# Configure environment variables
Write-Host "Configuring environment variables..." -ForegroundColor Yellow
$envScript = @"
[System.Environment]::SetEnvironmentVariable("JAVA_HOME", "C:\Program Files\Java\jdk1.8.0_291", "Machine")
[System.Environment]::SetEnvironmentVariable("ORACLE_HOME", "C:\Oracle\Middleware", "Machine")
[System.Environment]::SetEnvironmentVariable("P6_HOME", "C:\Oracle\Primavera", "Machine")
"@

Invoke-RemoteCommand -ComputerName $VMIP -ScriptBlock $envScript -Credential $credential

# Set hostname and restart (do this last)
Write-Host "Setting hostname and scheduling restart..." -ForegroundColor Yellow
try {
    Invoke-RemoteCommand -ComputerName $VMIP -ScriptBlock $hostnameScript -Credential $credential
} catch {
    Write-Warning "Hostname change scheduled. VM will restart."
}

Write-Host "Windows configuration completed!" -ForegroundColor Green
Write-Host "Note: VM will restart to apply hostname change." -ForegroundColor Yellow

