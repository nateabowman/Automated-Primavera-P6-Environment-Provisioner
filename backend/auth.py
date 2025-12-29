"""
Authentication and Authorization utilities
"""
import pyotp
import qrcode
import io
import base64
from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity
from database import User, db
from cryptography.fernet import Fernet
import os
import logging

logger = logging.getLogger(__name__)

# For encrypting 2FA secrets
_secret_key = os.getenv('ENCRYPTION_KEY', Fernet.generate_key().decode())
_fernet = Fernet(_secret_key.encode() if isinstance(_secret_key, str) else _secret_key)


def encrypt_secret(secret):
    """Encrypt a secret for storage"""
    return _fernet.encrypt(secret.encode()).decode()


def decrypt_secret(encrypted_secret):
    """Decrypt a stored secret"""
    return _fernet.decrypt(encrypted_secret.encode()).decode()


def generate_2fa_secret(username):
    """Generate a 2FA secret for a user"""
    secret = pyotp.random_base32()
    return secret


def get_2fa_qr_code(secret, username, issuer_name="P6 Provisioner"):
    """Generate QR code for 2FA setup"""
    totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
        name=username,
        issuer_name=issuer_name
    )
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(totp_uri)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.read()).decode()
    
    return f"data:image/png;base64,{image_base64}", totp_uri


def verify_2fa_code(secret, code):
    """Verify a 2FA code"""
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)


def require_permission(permission):
    """
    Decorator to require a specific permission
    
    Args:
        permission: Permission name (e.g., 'manage_environments', 'view_audit_logs')
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            identity = get_jwt_identity()
            if not identity:
                return jsonify({'error': 'Authentication required'}), 401
            
            user = User.query.filter_by(username=identity).first()
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            if not user.has_permission(permission):
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def require_role(*roles):
    """
    Decorator to require one of the specified roles
    
    Args:
        *roles: One or more role names (e.g., 'admin', 'operator')
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            identity = get_jwt_identity()
            if not identity:
                return jsonify({'error': 'Authentication required'}), 401
            
            user = User.query.filter_by(username=identity).first()
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            if user.role not in roles:
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def get_current_user():
    """Get the current authenticated user"""
    identity = get_jwt_identity()
    if not identity:
        return None
    return User.query.filter_by(username=identity).first()

