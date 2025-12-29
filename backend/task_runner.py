"""
Task Runner - Executes provisioning tasks asynchronously
"""
import logging
import json
import threading
from datetime import datetime
from database import db, Environment, Snapshot, ProvisioningTask

logger = logging.getLogger(__name__)

class TaskRunner:
    """Runs provisioning tasks in background threads"""
    
    def __init__(self, env_manager, database):
        self.env_manager = env_manager
        self.db = database
        self.running_tasks = {}
    
    def create_environment(self, name, description='', vm_config=None, p6_config=None):
        """Queue environment creation task"""
        # Get next available VM ID
        vm_id = self._get_next_vm_id()
        
        # Create environment record
        env = Environment(
            name=name,
            description=description,
            status='pending',
            vm_id=vm_id,
            config=json.dumps({
                'vm_config': vm_config or {},
                'p6_config': p6_config or {}
            })
        )
        self.db.session.add(env)
        self.db.session.commit()
        
        # Create task
        task = ProvisioningTask(
            environment_id=env.id,
            task_type='create',
            status='queued'
        )
        self.db.session.add(task)
        self.db.session.commit()
        
        # Start task in background
        thread = threading.Thread(
            target=self._run_create_task,
            args=(task.id, env.id, name, vm_id, vm_config, p6_config)
        )
        thread.daemon = True
        thread.start()
        
        return task
    
    def delete_environment(self, env_id):
        """Queue environment deletion task"""
        env = Environment.query.get(env_id)
        if not env:
            raise Exception(f"Environment {env_id} not found")
        
        task = ProvisioningTask(
            environment_id=env_id,
            task_type='delete',
            status='queued'
        )
        self.db.session.add(task)
        self.db.session.commit()
        
        thread = threading.Thread(
            target=self._run_delete_task,
            args=(task.id, env_id)
        )
        thread.daemon = True
        thread.start()
        
        return task
    
    def clone_environment(self, source_env_id, new_name, description=''):
        """Queue environment clone task"""
        source_env = Environment.query.get(source_env_id)
        if not source_env:
            raise Exception(f"Source environment {source_env_id} not found")
        
        vm_id = self._get_next_vm_id()
        
        # Create new environment record
        new_env = Environment(
            name=new_name,
            description=description,
            status='pending',
            vm_id=vm_id,
            config=source_env.config
        )
        self.db.session.add(new_env)
        self.db.session.commit()
        
        task = ProvisioningTask(
            environment_id=new_env.id,
            task_type='clone',
            status='queued',
            result=json.dumps({'source_env_id': source_env_id})
        )
        self.db.session.add(task)
        self.db.session.commit()
        
        thread = threading.Thread(
            target=self._run_clone_task,
            args=(task.id, source_env_id, new_env.id, vm_id)
        )
        thread.daemon = True
        thread.start()
        
        return task
    
    def rebuild_environment(self, env_id):
        """Queue environment rebuild task"""
        env = Environment.query.get(env_id)
        if not env:
            raise Exception(f"Environment {env_id} not found")
        
        task = ProvisioningTask(
            environment_id=env_id,
            task_type='rebuild',
            status='queued'
        )
        self.db.session.add(task)
        self.db.session.commit()
        
        thread = threading.Thread(
            target=self._run_rebuild_task,
            args=(task.id, env_id)
        )
        thread.daemon = True
        thread.start()
        
        return task
    
    def create_snapshot(self, env_id, name, description=''):
        """Queue snapshot creation task"""
        env = Environment.query.get(env_id)
        if not env:
            raise Exception(f"Environment {env_id} not found")
        
        snapshot = Snapshot(
            environment_id=env_id,
            name=name,
            description=description,
            status='pending'
        )
        self.db.session.add(snapshot)
        self.db.session.commit()
        
        task = ProvisioningTask(
            environment_id=env_id,
            task_type='snapshot',
            status='queued',
            result=json.dumps({'snapshot_id': snapshot.id})
        )
        self.db.session.add(task)
        self.db.session.commit()
        
        thread = threading.Thread(
            target=self._run_snapshot_task,
            args=(task.id, env_id, snapshot.id, name)
        )
        thread.daemon = True
        thread.start()
        
        return snapshot
    
    def rollback_environment(self, env_id, snapshot_id):
        """Queue rollback task"""
        env = Environment.query.get(env_id)
        snapshot = Snapshot.query.get(snapshot_id)
        
        if not env or not snapshot:
            raise Exception("Environment or snapshot not found")
        
        if snapshot.environment_id != env_id:
            raise Exception("Snapshot does not belong to environment")
        
        task = ProvisioningTask(
            environment_id=env_id,
            task_type='rollback',
            status='queued',
            result=json.dumps({'snapshot_id': snapshot_id})
        )
        self.db.session.add(task)
        self.db.session.commit()
        
        thread = threading.Thread(
            target=self._run_rollback_task,
            args=(task.id, env_id, snapshot_id)
        )
        thread.daemon = True
        thread.start()
        
        return task
    
    def _run_create_task(self, task_id, env_id, name, vm_id, vm_config, p6_config):
        """Run environment creation task"""
        task = ProvisioningTask.query.get(task_id)
        env = Environment.query.get(env_id)
        
        try:
            task.status = 'running'
            task.started_at = datetime.utcnow()
            env.status = 'provisioning'
            self.db.session.commit()
            
            # Parse configs
            vm_cfg = vm_config or {}
            p6_cfg = p6_config or {}
            
            # Provision environment
            result = self.env_manager.provision_environment(
                name=name,
                vm_id=vm_id,
                vm_config_override=vm_cfg,
                p6_config_override=p6_cfg
            )
            
            # Update environment
            env.vm_id = result['vm_id']
            env.vm_ip = result['vm_ip']
            env.virtualmin_domain = result['domain']
            env.status = 'active'
            env.updated_at = datetime.utcnow()
            
            # Update task
            task.status = 'completed'
            task.completed_at = datetime.utcnow()
            task.progress = 100
            task.result = json.dumps(result)
            task.message = 'Environment created successfully'
            
            self.db.session.commit()
            logger.info(f"Environment {env_id} created successfully")
            
        except Exception as e:
            logger.error(f"Error in create task {task_id}: {str(e)}")
            task.status = 'failed'
            task.completed_at = datetime.utcnow()
            task.error = str(e)
            env.status = 'error'
            self.db.session.commit()
    
    def _run_delete_task(self, task_id, env_id):
        """Run environment deletion task"""
        task = ProvisioningTask.query.get(task_id)
        env = Environment.query.get(env_id)
        
        try:
            task.status = 'running'
            task.started_at = datetime.utcnow()
            self.db.session.commit()
            
            # Delete VM
            if env.vm_id:
                self.env_manager.proxmox.delete_vm(env.vm_id)
            
            # Delete Virtualmin domain
            if env.virtualmin_domain:
                self.env_manager.virtualmin.delete_domain(env.virtualmin_domain)
            
            # Update environment
            env.status = 'deleted'
            env.updated_at = datetime.utcnow()
            
            # Update task
            task.status = 'completed'
            task.completed_at = datetime.utcnow()
            task.progress = 100
            task.message = 'Environment deleted successfully'
            
            self.db.session.commit()
            logger.info(f"Environment {env_id} deleted successfully")
            
        except Exception as e:
            logger.error(f"Error in delete task {task_id}: {str(e)}")
            task.status = 'failed'
            task.completed_at = datetime.utcnow()
            task.error = str(e)
            self.db.session.commit()
    
    def _run_clone_task(self, task_id, source_env_id, new_env_id, new_vm_id):
        """Run environment clone task"""
        task = ProvisioningTask.query.get(task_id)
        source_env = Environment.query.get(source_env_id)
        new_env = Environment.query.get(new_env_id)
        
        try:
            task.status = 'running'
            task.started_at = datetime.utcnow()
            new_env.status = 'provisioning'
            self.db.session.commit()
            
            # Clone VM
            if source_env.vm_id:
                self.env_manager.proxmox.clone_vm(
                    source_env.vm_id,
                    new_vm_id,
                    new_env.name
                )
                
                # Start cloned VM
                self.env_manager.proxmox.start_vm(new_vm_id)
                
                # Wait for VM to be ready
                vm_ip = self.env_manager._wait_for_vm_ready(new_vm_id)
                
                # Update new environment
                new_env.vm_id = new_vm_id
                new_env.vm_ip = vm_ip
                new_env.status = 'active'
                new_env.updated_at = datetime.utcnow()
                
                # Create Virtualmin domain
                domain = f"{new_env.name.lower().replace(' ', '-')}.{self.env_manager.config.get('windows', {}).get('domain', 'p6.local')}"
                self.env_manager.virtualmin.create_domain(domain, vm_ip)
                new_env.virtualmin_domain = domain
            
            # Update task
            task.status = 'completed'
            task.completed_at = datetime.utcnow()
            task.progress = 100
            task.message = 'Environment cloned successfully'
            
            self.db.session.commit()
            logger.info(f"Environment {source_env_id} cloned to {new_env_id}")
            
        except Exception as e:
            logger.error(f"Error in clone task {task_id}: {str(e)}")
            task.status = 'failed'
            task.completed_at = datetime.utcnow()
            task.error = str(e)
            new_env.status = 'error'
            self.db.session.commit()
    
    def _run_rebuild_task(self, task_id, env_id):
        """Run environment rebuild task"""
        task = ProvisioningTask.query.get(task_id)
        env = Environment.query.get(env_id)
        
        try:
            task.status = 'running'
            task.started_at = datetime.utcnow()
            env.status = 'provisioning'
            self.db.session.commit()
            
            # Delete existing VM
            if env.vm_id:
                self.env_manager.proxmox.delete_vm(env.vm_id)
            
            # Parse config
            config_data = json.loads(env.config) if env.config else {}
            vm_config = config_data.get('vm_config', {})
            p6_config = config_data.get('p6_config', {})
            
            # Re-provision
            result = self.env_manager.provision_environment(
                name=env.name,
                vm_id=env.vm_id or self._get_next_vm_id(),
                vm_config_override=vm_config,
                p6_config_override=p6_config
            )
            
            # Update environment
            env.vm_id = result['vm_id']
            env.vm_ip = result['vm_ip']
            env.virtualmin_domain = result['domain']
            env.status = 'active'
            env.updated_at = datetime.utcnow()
            
            # Update task
            task.status = 'completed'
            task.completed_at = datetime.utcnow()
            task.progress = 100
            task.message = 'Environment rebuilt successfully'
            
            self.db.session.commit()
            logger.info(f"Environment {env_id} rebuilt successfully")
            
        except Exception as e:
            logger.error(f"Error in rebuild task {task_id}: {str(e)}")
            task.status = 'failed'
            task.completed_at = datetime.utcnow()
            task.error = str(e)
            env.status = 'error'
            self.db.session.commit()
    
    def _run_snapshot_task(self, task_id, env_id, snapshot_id, snapshot_name):
        """Run snapshot creation task"""
        task = ProvisioningTask.query.get(task_id)
        env = Environment.query.get(env_id)
        snapshot = Snapshot.query.get(snapshot_id)
        
        try:
            task.status = 'running'
            task.started_at = datetime.utcnow()
            snapshot.status = 'creating'
            self.db.session.commit()
            
            # Create Proxmox snapshot
            if env.vm_id:
                proxmox_snapshot = self.env_manager.proxmox.create_snapshot(
                    env.vm_id,
                    snapshot_name,
                    snapshot.description or ''
                )
                
                snapshot.proxmox_snapshot = proxmox_snapshot
                snapshot.status = 'ready'
            
            # Update task
            task.status = 'completed'
            task.completed_at = datetime.utcnow()
            task.progress = 100
            task.message = 'Snapshot created successfully'
            
            self.db.session.commit()
            logger.info(f"Snapshot {snapshot_id} created for environment {env_id}")
            
        except Exception as e:
            logger.error(f"Error in snapshot task {task_id}: {str(e)}")
            task.status = 'failed'
            task.completed_at = datetime.utcnow()
            task.error = str(e)
            snapshot.status = 'error'
            self.db.session.commit()
    
    def _run_rollback_task(self, task_id, env_id, snapshot_id):
        """Run rollback task"""
        task = ProvisioningTask.query.get(task_id)
        env = Environment.query.get(env_id)
        snapshot = Snapshot.query.get(snapshot_id)
        
        try:
            task.status = 'running'
            task.started_at = datetime.utcnow()
            env.status = 'provisioning'
            self.db.session.commit()
            
            # Rollback to snapshot
            if env.vm_id and snapshot.proxmox_snapshot:
                self.env_manager.proxmox.rollback_snapshot(
                    env.vm_id,
                    snapshot.proxmox_snapshot
                )
                
                env.status = 'active'
                env.updated_at = datetime.utcnow()
            
            # Update task
            task.status = 'completed'
            task.completed_at = datetime.utcnow()
            task.progress = 100
            task.message = 'Rollback completed successfully'
            
            self.db.session.commit()
            logger.info(f"Environment {env_id} rolled back to snapshot {snapshot_id}")
            
        except Exception as e:
            logger.error(f"Error in rollback task {task_id}: {str(e)}")
            task.status = 'failed'
            task.completed_at = datetime.utcnow()
            task.error = str(e)
            env.status = 'error'
            self.db.session.commit()
    
    def _get_next_vm_id(self):
        """Get next available VM ID"""
        # Find highest VM ID in use
        max_id = 100
        envs = Environment.query.filter(Environment.vm_id.isnot(None)).all()
        if envs:
            max_id = max([e.vm_id for e in envs])
        return max_id + 1

