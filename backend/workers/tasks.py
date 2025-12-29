"""
Celery Tasks for Background Job Processing
"""
from celery import Task
from datetime import datetime
import logging
from database import db, Environment, Snapshot, ProvisioningTask
from task_runner import TaskRunner
from environment_manager import EnvironmentManager
from proxmox_client import ProxmoxClient
from virtualmin_client import VirtualminClient
import yaml
import os

logger = logging.getLogger(__name__)

# This will be set when Flask app initializes
_task_runner = None
_env_manager = None


def init_workers(app, task_runner, env_manager):
    """Initialize worker context with Flask app"""
    global _task_runner, _env_manager
    _task_runner = task_runner
    _env_manager = env_manager


# Note: This file is a template. Celery app needs to be imported from celery_app
# from celery_app import celery_app

# @celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def create_environment_task(self, env_id, name, vm_id, vm_config, p6_config):
    """Create environment task"""
    try:
        with app.app_context():
            task = ProvisioningTask.query.get(self.request.id)
            env = Environment.query.get(env_id)
            
            if not task or not env:
                raise ValueError("Task or environment not found")
            
            task.status = 'running'
            task.started_at = datetime.utcnow()
            env.status = 'provisioning'
            db.session.commit()
            
            result = _env_manager.provision_environment(
                name=name,
                vm_id=vm_id,
                vm_config_override=vm_config,
                p6_config_override=p6_config
            )
            
            env.vm_id = result['vm_id']
            env.vm_ip = result['vm_ip']
            env.virtualmin_domain = result['domain']
            env.status = 'active'
            env.updated_at = datetime.utcnow()
            
            task.status = 'completed'
            task.completed_at = datetime.utcnow()
            task.progress = 100
            task.result = json.dumps(result)
            task.message = 'Environment created successfully'
            
            db.session.commit()
            return result
            
    except Exception as exc:
        logger.error(f"Task failed: {str(exc)}")
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


# Note: This is a simplified version. Full implementation would include all task types
# For now, keeping the existing TaskRunner for backward compatibility

