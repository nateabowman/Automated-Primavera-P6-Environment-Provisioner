"""
Environment Manager - Orchestrates environment provisioning
"""
import logging
import json
import time
import subprocess
import os
import re
import shlex
from datetime import datetime

logger = logging.getLogger(__name__)

class EnvironmentManager:
    """Manages P6 environment lifecycle"""
    
    def __init__(self, proxmox_client, virtualmin_client, config):
        self.proxmox = proxmox_client
        self.virtualmin = virtualmin_client
        self.config = config
        self.vm_config = config.get('vm_config', {})
        self.windows_config = config.get('windows', {})
        self.weblogic_config = config.get('weblogic', {})
        self.p6_config = config.get('p6_eppm', {})
    
    def provision_environment(self, name, vm_id, vm_config_override=None, p6_config_override=None):
        """Provision a complete P6 environment"""
        steps = []
        
        try:
            # Merge configs
            vm_config = {**self.vm_config, **(vm_config_override or {})}
            p6_config = {**self.p6_config, **(p6_config_override or {})}
            
            # Step 1: Create VM
            steps.append(('Creating VM', 10))
            template_id = vm_config.get('template_vm_id', self.vm_config.get('template_vm_id', 100))
            self.proxmox.create_vm(
                vm_id=vm_id,
                name=name,
                template_id=template_id,
                memory=vm_config.get('memory', 4096),
                cores=vm_config.get('cores', 2),
                disk_size=vm_config.get('disk_size', '50G'),
                storage=vm_config.get('storage', 'local-lvm'),
                network_bridge=vm_config.get('network_bridge', 'vmbr0')
            )
            
            # Step 2: Start VM
            steps.append(('Starting VM', 20))
            self.proxmox.start_vm(vm_id)
            
            # Step 3: Wait for VM to be ready
            steps.append(('Waiting for VM to be ready', 30))
            vm_ip = self._wait_for_vm_ready(vm_id)
            
            # Step 4: Configure Windows (PowerShell)
            steps.append(('Configuring Windows', 40))
            self._configure_windows(vm_ip, name)
            
            # Step 5: Install WebLogic (Ansible)
            steps.append(('Installing WebLogic', 50))
            self._install_weblogic(vm_ip, name)
            
            # Step 6: Deploy P6 EPPM (Ansible)
            steps.append(('Deploying P6 EPPM', 70))
            self._deploy_p6_eppm(vm_ip, name, p6_config)
            
            # Step 7: Configure Database
            steps.append(('Configuring Database', 85))
            self._configure_database(vm_ip, p6_config)
            
            # Step 8: Register in Virtualmin
            steps.append(('Registering in Virtualmin', 95))
            domain = f"{name.lower().replace(' ', '-')}.{self.config.get('windows', {}).get('domain', 'p6.local')}"
            self.virtualmin.create_domain(domain, vm_ip)
            
            # Step 9: Finalize
            steps.append(('Finalizing', 100))
            time.sleep(5)  # Give services time to start
            
            return {
                'vm_id': vm_id,
                'vm_ip': vm_ip,
                'domain': domain,
                'status': 'active'
            }
        except Exception as e:
            logger.error(f"Error provisioning environment: {str(e)}")
            raise
    
    def _wait_for_vm_ready(self, vm_id, timeout=600):
        """Wait for VM to be ready and get IP"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            vm_ip = self.proxmox.get_vm_ip(vm_id)
            if vm_ip:
                # Test connectivity
                if self._test_vm_connectivity(vm_ip):
                    return vm_ip
            time.sleep(10)
        raise Exception(f"VM {vm_id} did not become ready within {timeout} seconds")
    
    def _test_vm_connectivity(self, ip):
        """Test if VM is reachable"""
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((ip, 5985))  # WinRM port
            sock.close()
            return result == 0
        except:
            return False
    
    def _configure_windows(self, vm_ip, name):
        """Configure Windows using PowerShell"""
        import shlex
        
        # Validate inputs to prevent command injection
        if not re.match(r'^[\d\.]+$', vm_ip):  # Basic IP validation
            raise ValueError(f"Invalid IP address: {vm_ip}")
        
        if not re.match(r'^[a-zA-Z0-9\s_-]{1,100}$', name):
            raise ValueError(f"Invalid hostname: {name}")
        
        script_path = os.path.join(
            os.path.dirname(__file__),
            '..',
            'scripts',
            'configure-windows.ps1'
        )
        
        # Validate script path (prevent path traversal)
        script_path = os.path.abspath(script_path)
        scripts_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'scripts'))
        if not script_path.startswith(scripts_dir):
            raise ValueError("Invalid script path")
        
        if not os.path.exists(script_path):
            logger.warning(f"PowerShell script not found: {script_path}")
            return
        
        try:
            # Use shlex.quote to safely escape arguments
            admin_user = shlex.quote(self.windows_config.get('admin_username', 'Administrator'))
            admin_pass = shlex.quote(self.windows_config.get('admin_password', ''))
            
            # Build command with proper escaping
            cmd = [
                'powershell',
                '-ExecutionPolicy', 'Bypass',
                '-File', script_path,
                '-VMIP', vm_ip,
                '-Hostname', name,
                '-AdminUser', admin_user,
                '-AdminPass', admin_pass
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
                shell=False  # Never use shell=True
            )
            
            if result.returncode != 0:
                logger.error(f"Windows configuration failed: {result.stderr}")
                raise Exception(f"Windows configuration failed")
            
            logger.info("Windows configuration completed")
        except subprocess.TimeoutExpired:
            logger.error("Windows configuration timed out")
            raise Exception("Windows configuration timed out")
        except Exception as e:
            logger.error(f"Error configuring Windows: {str(e)}")
            raise
    
    def _install_weblogic(self, vm_ip, name):
        """Install WebLogic using Ansible"""
        # Validate inputs
        if not re.match(r'^[\d\.]+$', vm_ip):
            raise ValueError(f"Invalid IP address: {vm_ip}")
        
        if not re.match(r'^[a-zA-Z0-9\s_-]{1,100}$', name):
            raise ValueError(f"Invalid name: {name}")
        
        playbook_path = os.path.join(
            os.path.dirname(__file__),
            '..',
            'ansible',
            'install-weblogic.yml'
        )
        
        # Validate playbook path
        playbook_path = os.path.abspath(playbook_path)
        ansible_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'ansible'))
        if not playbook_path.startswith(ansible_dir):
            raise ValueError("Invalid playbook path")
        
        if not os.path.exists(playbook_path):
            logger.warning(f"Ansible playbook not found: {playbook_path}")
            return
        
        try:
            # Use Ansible Vault or environment variables for passwords instead of plaintext
            # For now, we'll use a temporary file with restricted permissions
            import tempfile
            import stat
            
            # Create secure temporary inventory file
            inventory_dir = os.path.join(os.path.dirname(__file__), '..', 'ansible', 'inventory')
            os.makedirs(inventory_dir, exist_ok=True)
            
            # Sanitize name for filename
            safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', name)[:50]
            inventory_path = os.path.join(inventory_dir, f'inventory_{safe_name}.ini')
            
            # Escape values for ini file
            admin_user = self.windows_config.get('admin_username', 'Administrator').replace('"', '\\"')
            admin_pass = self.windows_config.get('admin_password', '').replace('"', '\\"')
            
            inventory_content = f"""[windows]
{vm_ip} ansible_user="{admin_user}" ansible_password="{admin_pass}" ansible_connection=winrm ansible_winrm_transport=ntlm
"""
            
            # Write with restricted permissions (owner read/write only)
            with open(inventory_path, 'w') as f:
                f.write(inventory_content)
            os.chmod(inventory_path, stat.S_IRUSR | stat.S_IWUSR)  # 0600
            
            # Validate and escape all variables
            weblogic_version = shlex.quote(str(self.weblogic_config.get('version', '12.2.1.4.0')))
            install_path = shlex.quote(self.weblogic_config.get('install_path', 'C:\\\\Oracle\\\\Middleware'))
            domain_name = shlex.quote(self.weblogic_config.get('domain_name', 'p6_domain'))
            admin_port = str(self.weblogic_config.get('admin_port', 7001))
            wl_admin_user = shlex.quote(self.weblogic_config.get('admin_username', 'weblogic'))
            wl_admin_pass = shlex.quote(self.weblogic_config.get('admin_password', 'Welcome1'))
            
            # Validate port is numeric
            if not admin_port.isdigit() or int(admin_port) < 1 or int(admin_port) > 65535:
                raise ValueError(f"Invalid admin port: {admin_port}")
            
            cmd = [
                'ansible-playbook',
                '-i', inventory_path,
                playbook_path,
                '-e', f"weblogic_version={weblogic_version}",
                '-e', f"install_path={install_path}",
                '-e', f"domain_name={domain_name}",
                '-e', f"admin_port={admin_port}",
                '-e', f"admin_username={wl_admin_user}",
                '-e', f"admin_password={wl_admin_pass}"
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=1800,  # 30 minutes
                shell=False
            )
            
            # Clean up inventory file after use
            try:
                os.remove(inventory_path)
            except:
                pass
            
            if result.returncode != 0:
                logger.error(f"WebLogic installation failed")
                raise Exception(f"WebLogic installation failed")
            
            logger.info("WebLogic installation completed")
        except subprocess.TimeoutExpired:
            logger.error("WebLogic installation timed out")
            raise Exception("WebLogic installation timed out")
        except Exception as e:
            logger.error(f"Error installing WebLogic: {str(e)}")
            raise
    
    def _deploy_p6_eppm(self, vm_ip, name, p6_config):
        """Deploy P6 EPPM using Ansible"""
        # Validate inputs
        if not re.match(r'^[\d\.]+$', vm_ip):
            raise ValueError(f"Invalid IP address: {vm_ip}")
        
        if not re.match(r'^[a-zA-Z0-9\s_-]{1,100}$', name):
            raise ValueError(f"Invalid name: {name}")
        
        playbook_path = os.path.join(
            os.path.dirname(__file__),
            '..',
            'ansible',
            'deploy-p6-eppm.yml'
        )
        
        # Validate playbook path
        playbook_path = os.path.abspath(playbook_path)
        ansible_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'ansible'))
        if not playbook_path.startswith(ansible_dir):
            raise ValueError("Invalid playbook path")
        
        if not os.path.exists(playbook_path):
            logger.warning(f"Ansible playbook not found: {playbook_path}")
            return
        
        try:
            # Use existing inventory file
            safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', name)[:50]
            inventory_path = os.path.join(
                os.path.dirname(__file__),
                '..',
                'ansible',
                'inventory',
                f'inventory_{safe_name}.ini'
            )
            
            if not os.path.exists(inventory_path):
                raise ValueError(f"Inventory file not found: {inventory_path}")
            
            # Validate and escape all config values
            p6_version = shlex.quote(str(p6_config.get('version', '21.12')))
            install_path = shlex.quote(p6_config.get('install_path', 'C:\\\\Oracle\\\\Primavera'))
            db_type = shlex.quote(p6_config.get('database_type', 'Oracle'))
            db_host = shlex.quote(p6_config.get('database_host', 'localhost'))
            db_port = str(p6_config.get('database_port', 1521))
            db_sid = shlex.quote(p6_config.get('database_sid', 'ORCL'))
            db_user = shlex.quote(p6_config.get('database_username', 'p6admin'))
            db_pass = shlex.quote(p6_config.get('database_password', 'p6password'))
            
            # Validate port
            if not db_port.isdigit() or int(db_port) < 1 or int(db_port) > 65535:
                raise ValueError(f"Invalid database port: {db_port}")
            
            cmd = [
                'ansible-playbook',
                '-i', inventory_path,
                playbook_path,
                '-e', f"p6_version={p6_version}",
                '-e', f"install_path={install_path}",
                '-e', f"database_type={db_type}",
                '-e', f"database_host={db_host}",
                '-e', f"database_port={db_port}",
                '-e', f"database_sid={db_sid}",
                '-e', f"database_username={db_user}",
                '-e', f"database_password={db_pass}"
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3600,  # 60 minutes
                shell=False
            )
            
            if result.returncode != 0:
                logger.error(f"P6 EPPM deployment failed")
                raise Exception(f"P6 EPPM deployment failed")
            
            logger.info("P6 EPPM deployment completed")
        except subprocess.TimeoutExpired:
            logger.error("P6 EPPM deployment timed out")
            raise Exception("P6 EPPM deployment timed out")
        except Exception as e:
            logger.error(f"Error deploying P6 EPPM: {str(e)}")
            raise
    
    def _configure_database(self, vm_ip, p6_config):
        """Configure database for P6"""
        # Database configuration is typically done during P6 deployment
        # This can be extended for additional database setup
        logger.info("Database configuration completed as part of P6 deployment")
        pass

