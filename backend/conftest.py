"""
Pytest configuration and fixtures
"""
import pytest
import tempfile
import os
from flask import Flask
from backend.database import db, User
from backend.app import app as flask_app
from werkzeug.security import generate_password_hash


@pytest.fixture
def app():
    """Create a Flask app for testing"""
    # Create temporary database
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    
    flask_app.config['TESTING'] = True
    flask_app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    flask_app.config['SECRET_KEY'] = 'test-secret-key'
    flask_app.config['JWT_SECRET_KEY'] = 'test-jwt-secret'
    flask_app.config['WTF_CSRF_ENABLED'] = False
    
    with flask_app.app_context():
        db.create_all()
        # Create test user
        test_user = User(
            username='testuser',
            password_hash=generate_password_hash('testpass'),
            role='admin',
            is_admin=True
        )
        db.session.add(test_user)
        db.session.commit()
        yield flask_app
        db.session.remove()
        db.drop_all()
    
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """Create a test client"""
    return app.test_client()


@pytest.fixture
def authenticated_client(client):
    """Create an authenticated test client"""
    # Login to get token
    response = client.post('/api/auth/login', json={
        'username': 'testuser',
        'password': 'testpass'
    })
    token = response.json.get('access_token')
    
    # Set token in headers for subsequent requests
    client.environ_base['HTTP_AUTHORIZATION'] = f'Bearer {token}'
    return client


@pytest.fixture
def admin_user(app):
    """Create an admin user"""
    with app.app_context():
        user = User(
            username='admin',
            password_hash=generate_password_hash('adminpass'),
            role='admin',
            is_admin=True
        )
        db.session.add(user)
        db.session.commit()
        yield user
        db.session.delete(user)
        db.session.commit()


@pytest.fixture
def operator_user(app):
    """Create an operator user"""
    with app.app_context():
        user = User(
            username='operator',
            password_hash=generate_password_hash('operatorpass'),
            role='operator',
            is_admin=False
        )
        db.session.add(user)
        db.session.commit()
        yield user
        db.session.delete(user)
        db.session.commit()


@pytest.fixture
def viewer_user(app):
    """Create a viewer user"""
    with app.app_context():
        user = User(
            username='viewer',
            password_hash=generate_password_hash('viewerpass'),
            role='viewer',
            is_admin=False
        )
        db.session.add(user)
        db.session.commit()
        yield user
        db.session.delete(user)
        db.session.commit()


@pytest.fixture
def mock_proxmox_client(monkeypatch):
    """Mock Proxmox client"""
    class MockProxmoxClient:
        def test_connection(self):
            return True
        
        def create_vm(self, *args, **kwargs):
            return True
        
        def start_vm(self, vm_id):
            return True
        
        def get_vm_ip(self, vm_id):
            return '192.168.1.100'
        
        def delete_vm(self, vm_id):
            return True
        
        def clone_vm(self, source_id, new_id, name):
            return True
        
        def create_snapshot(self, vm_id, name, description):
            return f"snapshot_{name}"
        
        def rollback_snapshot(self, vm_id, snapshot_name):
            return True
    
    return MockProxmoxClient()


@pytest.fixture
def mock_virtualmin_client(monkeypatch):
    """Mock Virtualmin client"""
    class MockVirtualminClient:
        def test_connection(self):
            return True
        
        def create_domain(self, domain, ip):
            return True
        
        def delete_domain(self, domain):
            return True
    
    return MockVirtualminClient()

