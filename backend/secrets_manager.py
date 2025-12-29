"""
Secrets Management - Abstraction layer for secrets storage
Supports environment variables and HashiCorp Vault (optional)
"""
import os
import logging
import hvac  # Optional: for Vault support

logger = logging.getLogger(__name__)


class SecretsManager:
    """Manages secrets from various sources"""
    
    def __init__(self, config=None):
        """
        Initialize secrets manager
        
        Args:
            config: Configuration dict with secrets settings
        """
        self.config = config or {}
        self.vault_enabled = self.config.get('secrets', {}).get('vault_enabled', False)
        self.vault_client = None
        
        if self.vault_enabled:
            self._init_vault()
    
    def _init_vault(self):
        """Initialize HashiCorp Vault client"""
        try:
            vault_config = self.config.get('secrets', {}).get('vault', {})
            vault_addr = vault_config.get('address') or os.getenv('VAULT_ADDR')
            vault_token = vault_config.get('token') or os.getenv('VAULT_TOKEN')
            
            if not vault_addr:
                logger.warning("Vault enabled but no address configured, falling back to environment variables")
                self.vault_enabled = False
                return
            
            self.vault_client = hvac.Client(url=vault_addr)
            
            if vault_token:
                self.vault_client.token = vault_token
            elif vault_config.get('role_id') and vault_config.get('secret_id'):
                # AppRole authentication
                self.vault_client.auth.approle.login(
                    role_id=vault_config['role_id'],
                    secret_id=vault_config['secret_id']
                )
            else:
                logger.warning("No Vault authentication configured, falling back to environment variables")
                self.vault_enabled = False
                
        except ImportError:
            logger.warning("hvac library not installed, falling back to environment variables")
            self.vault_enabled = False
        except Exception as e:
            logger.error(f"Failed to initialize Vault: {str(e)}, falling back to environment variables")
            self.vault_enabled = False
    
    def get_secret(self, key, default=None, env_var=None):
        """
        Get a secret value
        
        Priority:
        1. Vault (if enabled)
        2. Environment variable
        3. Config file (fallback)
        
        Args:
            key: Secret key (path in vault or env var name)
            default: Default value if not found
            env_var: Environment variable name (if different from key)
        
        Returns:
            Secret value or default
        """
        # Try Vault first
        if self.vault_enabled and self.vault_client:
            try:
                vault_path = self.config.get('secrets', {}).get('vault', {}).get('path', 'secret/data/p6')
                vault_key = key.replace('.', '_')
                
                response = self.vault_client.secrets.kv.v2.read_secret_version(path=vault_path)
                if response and 'data' in response and 'data' in response['data']:
                    secrets = response['data']['data']
                    if vault_key in secrets:
                        return secrets[vault_key]
            except Exception as e:
                logger.debug(f"Failed to read from Vault: {str(e)}")
        
        # Try environment variable
        env_name = env_var or key.upper().replace('.', '_').replace('-', '_')
        value = os.getenv(env_name)
        if value:
            return value
        
        # Fallback to config file
        if self.config:
            keys = key.split('.')
            value = self.config
            try:
                for k in keys:
                    value = value[k]
                if value and value != 'your-password' and not value.startswith('change-'):
                    return value
            except (KeyError, TypeError):
                pass
        
        return default
    
    def get_proxmox_credentials(self):
        """Get Proxmox credentials"""
        return {
            'host': self.get_secret('proxmox.host', env_var='PROXMOX_HOST'),
            'username': self.get_secret('proxmox.username', env_var='PROXMOX_USERNAME'),
            'password': self.get_secret('proxmox.password', env_var='PROXMOX_PASSWORD'),
            'verify_ssl': self.get_secret('proxmox.verify_ssl', default=True) not in ('false', False, 'False'),
            'node': self.get_secret('proxmox.node', env_var='PROXMOX_NODE', default='pve')
        }
    
    def get_virtualmin_credentials(self):
        """Get Virtualmin credentials"""
        return {
            'host': self.get_secret('virtualmin.host', env_var='VIRTUALMIN_HOST'),
            'username': self.get_secret('virtualmin.username', env_var='VIRTUALMIN_USERNAME'),
            'password': self.get_secret('virtualmin.password', env_var='VIRTUALMIN_PASSWORD'),
            'verify_ssl': self.get_secret('virtualmin.verify_ssl', default=True) not in ('false', False, 'False')
        }
    
    def get_database_credentials(self):
        """Get database connection string"""
        return self.get_secret('database.connection_string', env_var='DATABASE_URL')
    
    def get_dashboard_secrets(self):
        """Get dashboard secrets"""
        return {
            'secret_key': self.get_secret('dashboard.secret_key', env_var='SECRET_KEY'),
            'jwt_secret': self.get_secret('dashboard.jwt_secret', env_var='JWT_SECRET'),
            'default_admin_password': self.get_secret('dashboard.default_admin_password', env_var='ADMIN_PASSWORD', default='admin')
        }
    
    def get_windows_credentials(self):
        """Get Windows VM credentials"""
        return {
            'admin_username': self.get_secret('windows.admin_username', env_var='WINDOWS_ADMIN_USERNAME', default='Administrator'),
            'admin_password': self.get_secret('windows.admin_password', env_var='WINDOWS_ADMIN_PASSWORD')
        }
    
    def get_weblogic_credentials(self):
        """Get WebLogic credentials"""
        return {
            'admin_username': self.get_secret('weblogic.admin_username', env_var='WEBLOGIC_ADMIN_USERNAME', default='weblogic'),
            'admin_password': self.get_secret('weblogic.admin_password', env_var='WEBLOGIC_ADMIN_PASSWORD')
        }
    
    def get_p6_credentials(self):
        """Get P6 database credentials"""
        return {
            'database_username': self.get_secret('p6_eppm.database_username', env_var='P6_DB_USERNAME'),
            'database_password': self.get_secret('p6_eppm.database_password', env_var='P6_DB_PASSWORD')
        }

