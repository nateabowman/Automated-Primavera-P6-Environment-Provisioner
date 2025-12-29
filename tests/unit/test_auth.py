"""
Unit tests for authentication utilities
"""
import pytest
import pyotp
from backend.auth import (
    generate_2fa_secret, verify_2fa_code, get_2fa_qr_code,
    encrypt_secret, decrypt_secret, require_permission, require_role
)


class Test2FA:
    """Test 2FA functionality"""
    
    def test_generate_2fa_secret(self):
        """Test generating 2FA secret"""
        secret = generate_2fa_secret('testuser')
        assert len(secret) == 32  # Base32 secret is 32 chars
        assert isinstance(secret, str)
    
    def test_verify_2fa_code(self):
        """Test verifying 2FA code"""
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        code = totp.now()
        
        assert verify_2fa_code(secret, code) == True
        assert verify_2fa_code(secret, '000000') == False
    
    def test_get_2fa_qr_code(self):
        """Test generating QR code"""
        secret = pyotp.random_base32()
        qr_code, totp_uri = get_2fa_qr_code(secret, 'testuser')
        
        assert qr_code.startswith('data:image/png;base64,')
        assert 'testuser' in totp_uri
        assert secret in totp_uri
    
    def test_encrypt_decrypt_secret(self):
        """Test encryption/decryption of secrets"""
        original = pyotp.random_base32()
        encrypted = encrypt_secret(original)
        
        assert encrypted != original
        assert len(encrypted) > len(original)
        
        decrypted = decrypt_secret(encrypted)
        assert decrypted == original

