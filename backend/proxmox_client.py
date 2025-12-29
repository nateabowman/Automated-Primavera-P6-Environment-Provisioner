"""
Proxmox API Client for VM management
"""
import logging
from proxmoxer import ProxmoxAPI
import time

logger = logging.getLogger(__name__)

class ProxmoxClient:
    """Client for interacting with Proxmox API"""
    
    def __init__(self, config):
        self.config = config
        self.api = ProxmoxAPI(
            config['host'],
            user=config['username'],
            password=config['password'],
            verify_ssl=config.get('verify_ssl', False)
        )
        self.node = config.get('node', 'pve')
    
    def test_connection(self):
        """Test connection to Proxmox"""
        try:
            nodes = self.api.nodes.get()
            return len(nodes) > 0
        except Exception as e:
            logger.error(f"Proxmox connection test failed: {str(e)}")
            return False
    
    def create_vm(self, vm_id, name, template_id, memory=4096, cores=2, disk_size='50G', storage='local-lvm', network_bridge='vmbr0'):
        """Create a new VM from template"""
        try:
            # Clone from template
            logger.info(f"Cloning VM {vm_id} from template {template_id}")
            clone_task = self.api.nodes(self.node).qemu(template_id).clone.post(
                newid=vm_id,
                name=name,
                full=1
            )
            
            # Wait for clone to complete
            task_id = clone_task.split('/')[-1]
            self.wait_for_task(task_id)
            
            # Configure VM
            logger.info(f"Configuring VM {vm_id}")
            self.api.nodes(self.node).qemu(vm_id).config.post(
                memory=memory,
                cores=cores,
                net0=f"virtio,bridge={network_bridge}"
            )
            
            # Resize disk if needed
            if disk_size:
                self.resize_disk(vm_id, disk_size, storage)
            
            return vm_id
        except Exception as e:
            logger.error(f"Error creating VM: {str(e)}")
            raise
    
    def resize_disk(self, vm_id, size, storage='local-lvm'):
        """Resize VM disk"""
        try:
            # Get current disk info
            config = self.api.nodes(self.node).qemu(vm_id).config.get()
            disk = config.get('virtio0', '')
            
            if not disk:
                # Create new disk
                self.api.nodes(self.node).qemu(vm_id).config.post(
                    virtio0=f"{storage}:{size}"
                )
            else:
                # Resize existing disk
                disk_id = disk.split(',')[0]
                self.api.nodes(self.node).qemu(vm_id).resize.put(
                    disk=disk_id,
                    size=size
                )
        except Exception as e:
            logger.error(f"Error resizing disk: {str(e)}")
            raise
    
    def start_vm(self, vm_id):
        """Start a VM"""
        try:
            task = self.api.nodes(self.node).qemu(vm_id).status.start.post()
            task_id = task.split('/')[-1]
            self.wait_for_task(task_id)
            logger.info(f"VM {vm_id} started")
        except Exception as e:
            logger.error(f"Error starting VM: {str(e)}")
            raise
    
    def stop_vm(self, vm_id):
        """Stop a VM"""
        try:
            task = self.api.nodes(self.node).qemu(vm_id).status.shutdown.post()
            task_id = task.split('/')[-1]
            self.wait_for_task(task_id, timeout=300)
            logger.info(f"VM {vm_id} stopped")
        except Exception as e:
            logger.error(f"Error stopping VM: {str(e)}")
            raise
    
    def delete_vm(self, vm_id):
        """Delete a VM"""
        try:
            # Stop VM first if running
            try:
                self.stop_vm(vm_id)
            except:
                pass
            
            task = self.api.nodes(self.node).qemu(vm_id).delete()
            task_id = task.split('/')[-1]
            self.wait_for_task(task_id)
            logger.info(f"VM {vm_id} deleted")
        except Exception as e:
            logger.error(f"Error deleting VM: {str(e)}")
            raise
    
    def get_vm_status(self, vm_id):
        """Get VM status"""
        try:
            status = self.api.nodes(self.node).qemu(vm_id).status.current.get()
            return {
                'status': status.get('status', 'unknown'),
                'vmid': status.get('vmid'),
                'name': status.get('name'),
                'uptime': status.get('uptime', 0),
                'cpu': status.get('cpu', 0),
                'mem': status.get('mem', 0),
                'maxmem': status.get('maxmem', 0)
            }
        except Exception as e:
            logger.error(f"Error getting VM status: {str(e)}")
            return None
    
    def get_vm_ip(self, vm_id):
        """Get VM IP address from QEMU agent"""
        try:
            # Try to get IP from agent
            network = self.api.nodes(self.node).qemu(vm_id).agent('network-get-interfaces').get()
            for interface in network.get('result', []):
                for ip in interface.get('ip-addresses', []):
                    if ip.get('ip-address-type') == 'ipv4' and not ip.get('ip-address', '').startswith('127.'):
                        return ip.get('ip-address')
        except:
            pass
        return None
    
    def create_snapshot(self, vm_id, snapshot_name, description=''):
        """Create a snapshot of a VM"""
        try:
            task = self.api.nodes(self.node).qemu(vm_id).snapshot.post(
                snapname=snapshot_name,
                description=description
            )
            task_id = task.split('/')[-1]
            self.wait_for_task(task_id)
            logger.info(f"Snapshot {snapshot_name} created for VM {vm_id}")
            return snapshot_name
        except Exception as e:
            logger.error(f"Error creating snapshot: {str(e)}")
            raise
    
    def delete_snapshot(self, vm_id, snapshot_name):
        """Delete a snapshot"""
        try:
            task = self.api.nodes(self.node).qemu(vm_id).snapshot(snapshot_name).delete()
            task_id = task.split('/')[-1]
            self.wait_for_task(task_id)
            logger.info(f"Snapshot {snapshot_name} deleted from VM {vm_id}")
        except Exception as e:
            logger.error(f"Error deleting snapshot: {str(e)}")
            raise
    
    def rollback_snapshot(self, vm_id, snapshot_name):
        """Rollback VM to a snapshot"""
        try:
            # Stop VM first
            self.stop_vm(vm_id)
            
            task = self.api.nodes(self.node).qemu(vm_id).snapshot(snapshot_name).rollback.post()
            task_id = task.split('/')[-1]
            self.wait_for_task(task_id)
            
            # Start VM
            self.start_vm(vm_id)
            logger.info(f"VM {vm_id} rolled back to snapshot {snapshot_name}")
        except Exception as e:
            logger.error(f"Error rolling back snapshot: {str(e)}")
            raise
    
    def clone_vm(self, source_vm_id, new_vm_id, name):
        """Clone a VM"""
        try:
            task = self.api.nodes(self.node).qemu(source_vm_id).clone.post(
                newid=new_vm_id,
                name=name,
                full=1
            )
            task_id = task.split('/')[-1]
            self.wait_for_task(task_id)
            logger.info(f"VM {source_vm_id} cloned to {new_vm_id}")
            return new_vm_id
        except Exception as e:
            logger.error(f"Error cloning VM: {str(e)}")
            raise
    
    def wait_for_task(self, task_id, timeout=600):
        """Wait for a Proxmox task to complete"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                status = self.api.nodes(self.node).tasks(task_id).status.get()
                if status.get('status') == 'stopped':
                    if status.get('exitstatus') == 'OK':
                        return True
                    else:
                        raise Exception(f"Task failed: {status.get('exitstatus')}")
                time.sleep(2)
            except Exception as e:
                if 'not found' in str(e).lower():
                    return True  # Task completed and was removed
                raise
        
        raise Exception(f"Task {task_id} timed out after {timeout} seconds")

