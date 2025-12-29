"""
Database models for the Primavera P6 Environment Provisioner
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class User(db.Model):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    role = db.Column(db.String(50), default='viewer')  # admin, operator, viewer
    two_factor_enabled = db.Column(db.Boolean, default=False)
    two_factor_secret = db.Column(db.String(255))  # Encrypted TOTP secret
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'is_admin': self.is_admin,
            'role': self.role,
            'two_factor_enabled': self.two_factor_enabled,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }
    
    def has_permission(self, permission):
        """Check if user has a specific permission"""
        if self.role == 'admin':
            return True
        if self.role == 'operator':
            # Operators can do most things except user management
            return permission not in ['manage_users', 'view_audit_logs']
        # Viewers have read-only access
        return permission in ['view_environments', 'view_tasks', 'view_snapshots']

class Environment(db.Model):
    """Environment model"""
    __tablename__ = 'environments'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(50), default='pending')  # pending, provisioning, active, error, deleted
    vm_id = db.Column(db.Integer)  # Proxmox VM ID
    vm_ip = db.Column(db.String(50))
    vm_hostname = db.Column(db.String(100))
    proxmox_snapshot = db.Column(db.String(100))  # Proxmox snapshot name
    virtualmin_domain = db.Column(db.String(100))
    config = db.Column(db.Text)  # JSON config
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = db.Column(db.String(100))
    
    snapshots = db.relationship('Snapshot', backref='environment', lazy=True, cascade='all, delete-orphan')
    tasks = db.relationship('ProvisioningTask', backref='environment', lazy=True)
    
    def to_dict(self):
        config_data = {}
        if self.config:
            try:
                config_data = json.loads(self.config)
            except:
                pass
        
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'status': self.status,
            'vm_id': self.vm_id,
            'vm_ip': self.vm_ip,
            'vm_hostname': self.vm_hostname,
            'virtualmin_domain': self.virtualmin_domain,
            'config': config_data,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'created_by': self.created_by,
            'snapshot_count': len(self.snapshots)
        }

class Snapshot(db.Model):
    """Snapshot model"""
    __tablename__ = 'snapshots'
    
    id = db.Column(db.Integer, primary_key=True)
    environment_id = db.Column(db.Integer, db.ForeignKey('environments.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    proxmox_snapshot = db.Column(db.String(100))  # Proxmox snapshot name
    status = db.Column(db.String(50), default='pending')  # pending, creating, ready, error
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    size_mb = db.Column(db.Integer)  # Snapshot size in MB
    
    def to_dict(self):
        return {
            'id': self.id,
            'environment_id': self.environment_id,
            'name': self.name,
            'description': self.description,
            'proxmox_snapshot': self.proxmox_snapshot,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'size_mb': self.size_mb
        }

class ProvisioningTask(db.Model):
    """Provisioning task model"""
    __tablename__ = 'provisioning_tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    environment_id = db.Column(db.Integer, db.ForeignKey('environments.id'), nullable=True)
    task_type = db.Column(db.String(50), nullable=False)  # create, delete, clone, rebuild, snapshot, rollback
    status = db.Column(db.String(50), default='queued')  # queued, running, completed, failed
    progress = db.Column(db.Integer, default=0)  # 0-100
    message = db.Column(db.Text)
    error = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    result = db.Column(db.Text)  # JSON result
    
    def to_dict(self):
        result_data = {}
        if self.result:
            try:
                result_data = json.loads(self.result)
            except:
                pass
        
        return {
            'id': self.id,
            'environment_id': self.environment_id,
            'task_type': self.task_type,
            'status': self.status,
            'progress': self.progress,
            'message': self.message,
            'error': self.error,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'result': result_data
        }

class AuditLog(db.Model):
    """Audit log model for tracking all user actions"""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    username = db.Column(db.String(100))  # Store username for historical records
    action = db.Column(db.String(100), nullable=False)  # login, create_env, delete_env, etc.
    resource_type = db.Column(db.String(50))  # environment, task, user, etc.
    resource_id = db.Column(db.Integer)  # ID of the resource
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(500))
    details = db.Column(db.Text)  # JSON details of the action
    status = db.Column(db.String(50))  # success, failure
    error_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def to_dict(self):
        details_data = {}
        if self.details:
            try:
                details_data = json.loads(self.details)
            except:
                pass
        
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.username,
            'action': self.action,
            'resource_type': self.resource_type,
            'resource_id': self.resource_id,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'details': details_data,
            'status': self.status,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

