"""
Integration tests for API endpoints
"""
import pytest
import json
from backend.database import User, Environment


class TestAuthAPI:
    """Test authentication endpoints"""
    
    def test_login_success(self, client):
        """Test successful login"""
        response = client.post('/api/auth/login', json={
            'username': 'testuser',
            'password': 'testpass'
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'access_token' in data
        assert 'user' in data
    
    def test_login_failure(self, client):
        """Test failed login"""
        response = client.post('/api/auth/login', json={
            'username': 'testuser',
            'password': 'wrongpass'
        })
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data
    
    def test_login_rate_limiting(self, client):
        """Test login rate limiting"""
        # Try 6 times (limit is 5)
        for i in range(6):
            response = client.post('/api/auth/login', json={
                'username': 'testuser',
                'password': 'wrongpass'
            })
        
        # Last request should be rate limited
        assert response.status_code == 429


class TestEnvironmentsAPI:
    """Test environment endpoints"""
    
    def test_list_environments_requires_auth(self, client):
        """Test that listing environments requires authentication"""
        response = client.get('/api/environments')
        assert response.status_code == 401
    
    def test_list_environments(self, authenticated_client, app):
        """Test listing environments"""
        with app.app_context():
            # Create test environment
            env = Environment(name='Test Env', status='active')
            from backend.database import db
            db.session.add(env)
            db.session.commit()
        
        response = authenticated_client.get('/api/environments')
        assert response.status_code == 200
        data = response.get_json()
        assert isinstance(data, list)
        assert len(data) > 0
    
    def test_create_environment(self, authenticated_client, app):
        """Test creating an environment"""
        response = authenticated_client.post('/api/environments', json={
            'name': 'New Environment',
            'description': 'Test description'
        })
        
        assert response.status_code == 202
        data = response.get_json()
        assert 'task_id' in data
        assert 'environment_id' in data
    
    def test_create_environment_validation(self, authenticated_client):
        """Test environment creation validation"""
        # Missing name
        response = authenticated_client.post('/api/environments', json={
            'description': 'Test'
        })
        assert response.status_code == 400
        
        # Invalid name format
        response = authenticated_client.post('/api/environments', json={
            'name': 'Invalid@Name!',
            'description': 'Test'
        })
        assert response.status_code == 400


class TestRBAC:
    """Test role-based access control"""
    
    def test_admin_can_create_user(self, app, admin_user):
        """Test that admin can create users"""
        with app.test_client() as client:
            # Login as admin
            login_resp = client.post('/api/auth/login', json={
                'username': 'admin',
                'password': 'adminpass'
            })
            token = login_resp.json['access_token']
            
            # Create user
            response = client.post('/api/users', 
                headers={'Authorization': f'Bearer {token}'},
                json={
                    'username': 'newuser',
                    'password': 'newpass',
                    'role': 'viewer'
                }
            )
            assert response.status_code == 201
    
    def test_viewer_cannot_create_user(self, app, viewer_user):
        """Test that viewer cannot create users"""
        with app.test_client() as client:
            login_resp = client.post('/api/auth/login', json={
                'username': 'viewer',
                'password': 'viewerpass'
            })
            token = login_resp.json['access_token']
            
            response = client.post('/api/users',
                headers={'Authorization': f'Bearer {token}'},
                json={
                    'username': 'newuser',
                    'password': 'newpass'
                }
            )
            assert response.status_code == 403

