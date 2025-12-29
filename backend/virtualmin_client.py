"""
Virtualmin API Client for web hosting management
"""
import logging
import requests
from requests.auth import HTTPBasicAuth

logger = logging.getLogger(__name__)

class VirtualminClient:
    """Client for interacting with Virtualmin API"""
    
    def __init__(self, config):
        self.config = config
        self.base_url = config['host']
        self.auth = HTTPBasicAuth(config['username'], config['password'])
        self.verify_ssl = config.get('verify_ssl', False)
    
    def test_connection(self):
        """Test connection to Virtualmin"""
        try:
            response = self._make_request('list-domains')
            return response is not None
        except Exception as e:
            logger.error(f"Virtualmin connection test failed: {str(e)}")
            return False
    
    def create_domain(self, domain, ip_address, admin_email='admin@example.com'):
        """Create a new virtual server domain"""
        try:
            params = {
                'domain': domain,
                'ip': ip_address,
                'template': 'Standard',
                'plan': 'Default',
                'email': admin_email,
                'pass': 'ChangeMe123!',
                'web': 'yes',
                'dns': 'yes',
                'mail': 'yes'
            }
            response = self._make_request('create-domain', params)
            logger.info(f"Domain {domain} created")
            return response
        except Exception as e:
            logger.error(f"Error creating domain: {str(e)}")
            raise
    
    def delete_domain(self, domain):
        """Delete a virtual server domain"""
        try:
            params = {'domain': domain}
            response = self._make_request('delete-domain', params)
            logger.info(f"Domain {domain} deleted")
            return response
        except Exception as e:
            logger.error(f"Error deleting domain: {str(e)}")
            raise
    
    def get_domain_info(self, domain):
        """Get domain information"""
        try:
            params = {'domain': domain}
            response = self._make_request('list-domains', params)
            return response
        except Exception as e:
            logger.error(f"Error getting domain info: {str(e)}")
            return None
    
    def create_subdomain(self, parent_domain, subdomain):
        """Create a subdomain"""
        try:
            params = {
                'domain': f"{subdomain}.{parent_domain}",
                'parent': parent_domain
            }
            response = self._make_request('create-domain', params)
            logger.info(f"Subdomain {subdomain}.{parent_domain} created")
            return response
        except Exception as e:
            logger.error(f"Error creating subdomain: {str(e)}")
            raise
    
    def _make_request(self, command, params=None):
        """Make a request to Virtualmin API"""
        url = f"{self.base_url}/virtual-server/remote.cgi"
        data = {
            'program': command,
            'multiline': ''
        }
        if params:
            data.update(params)
        
        try:
            response = requests.post(
                url,
                data=data,
                auth=self.auth,
                verify=self.verify_ssl,
                timeout=30
            )
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            logger.error(f"Virtualmin API request failed: {str(e)}")
            raise

