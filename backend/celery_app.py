"""
Celery Application Configuration
"""
from celery import Celery
import os

def make_celery(app):
    """Create Celery app and configure it"""
    celery = Celery(
        app.import_name,
        backend=os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0'),
        broker=os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    )
    
    celery.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
        task_track_started=True,
        task_time_limit=7200,  # 2 hours max
        task_soft_time_limit=3600,  # 1 hour soft limit
        worker_prefetch_multiplier=1,
        task_acks_late=True,
        worker_max_tasks_per_child=50,
        task_routes={
            'workers.tasks.create_environment': {'queue': 'provisioning'},
            'workers.tasks.delete_environment': {'queue': 'provisioning'},
            'workers.tasks.clone_environment': {'queue': 'provisioning'},
            'workers.tasks.rebuild_environment': {'queue': 'provisioning'},
            'workers.tasks.create_snapshot': {'queue': 'snapshots'},
            'workers.tasks.rollback_environment': {'queue': 'snapshots'},
        }
    )
    
    class ContextTask(celery.Task):
        """Make celery tasks work with Flask app context"""
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    return celery

