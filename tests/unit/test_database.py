"""
Unit tests for database models
"""
import pytest
from backend.database import db, User, Environment, Snapshot, ProvisioningTask, AuditLog
from werkzeug.security import generate_password_hash
from datetime import datetime


class TestUser:
    """Test User model"""
    
    def test_user_creation(self, app):
        """Test creating a user"""
        with app.app_context():
            user = User(
                username='testuser',
                password_hash=generate_password_hash('testpass'),
                role='viewer'
            )
            db.session.add(user)
            db.session.commit()
            
            assert user.id is not None
            assert user.username == 'testuser'
            assert user.role == 'viewer'
            assert user.is_admin == False
            assert user.two_factor_enabled == False
    
    def test_user_permissions(self, app):
        """Test user permission checks"""
        with app.app_context():
            admin = User(username='admin', password_hash='hash', role='admin', is_admin=True)
            operator = User(username='operator', password_hash='hash', role='operator')
            viewer = User(username='viewer', password_hash='hash', role='viewer')
            
            # Admin has all permissions
            assert admin.has_permission('manage_users') == True
            assert admin.has_permission('view_audit_logs') == True
            
            # Operator can manage environments but not users
            assert operator.has_permission('manage_environments') == True
            assert operator.has_permission('manage_users') == False
            
            # Viewer has read-only access
            assert viewer.has_permission('view_environments') == True
            assert viewer.has_permission('manage_environments') == False
    
    def test_user_to_dict(self, app):
        """Test user serialization"""
        with app.app_context():
            user = User(
                username='testuser',
                password_hash='hash',
                role='admin',
                is_admin=True
            )
            db.session.add(user)
            db.session.commit()
            
            user_dict = user.to_dict()
            assert user_dict['username'] == 'testuser'
            assert user_dict['role'] == 'admin'
            assert user_dict['is_admin'] == True
            assert 'password_hash' not in user_dict


class TestEnvironment:
    """Test Environment model"""
    
    def test_environment_creation(self, app):
        """Test creating an environment"""
        with app.app_context():
            env = Environment(
                name='Test Environment',
                description='Test description',
                status='pending',
                vm_id=100
            )
            db.session.add(env)
            db.session.commit()
            
            assert env.id is not None
            assert env.name == 'Test Environment'
            assert env.status == 'pending'
            assert env.vm_id == 100
    
    def test_environment_to_dict(self, app):
        """Test environment serialization"""
        with app.app_context():
            env = Environment(
                name='Test Env',
                description='Test',
                status='active',
                vm_id=100,
                vm_ip='192.168.1.100'
            )
            db.session.add(env)
            db.session.commit()
            
            env_dict = env.to_dict()
            assert env_dict['name'] == 'Test Env'
            assert env_dict['status'] == 'active'
            assert env_dict['vm_ip'] == '192.168.1.100'
            assert 'snapshot_count' in env_dict


class TestAuditLog:
    """Test AuditLog model"""
    
    def test_audit_log_creation(self, app):
        """Test creating an audit log entry"""
        with app.app_context():
            log = AuditLog(
                username='testuser',
                action='login',
                resource_type='user',
                ip_address='192.168.1.1',
                status='success'
            )
            db.session.add(log)
            db.session.commit()
            
            assert log.id is not None
            assert log.action == 'login'
            assert log.status == 'success'
    
    def test_audit_log_to_dict(self, app):
        """Test audit log serialization"""
        with app.app_context():
            log = AuditLog(
                username='testuser',
                action='create_environment',
                resource_type='environment',
                resource_id=1,
                status='success'
            )
            db.session.add(log)
            db.session.commit()
            
            log_dict = log.to_dict()
            assert log_dict['action'] == 'create_environment'
            assert log_dict['resource_id'] == 1
            assert log_dict['status'] == 'success'

