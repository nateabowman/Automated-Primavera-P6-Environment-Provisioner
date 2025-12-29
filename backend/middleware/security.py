"""
Security Middleware - HTTPS enforcement and security headers
"""
import logging
from flask import request, redirect, url_for
from functools import wraps

logger = logging.getLogger(__name__)


def init_security_middleware(app):
    """Initialize security middleware"""
    from flask_talisman import Talisman
    
    # Security headers configuration
    security_policy = {
        'default-src': "'self'",
        'script-src': "'self' 'unsafe-inline' 'unsafe-eval'",  # Needed for React dev
        'style-src': "'self' 'unsafe-inline'",
        'img-src': "'self' data: https:",
        'font-src': "'self' data:",
        'connect-src': "'self'",
        'frame-ancestors': "'none'",
        'base-uri': "'self'",
        'form-action': "'self'"
    }
    
    # Use strict CSP in production only
    is_production = app.config.get('ENV') == 'production'
    
    talisman = Talisman(
        app,
        force_https=is_production,  # Only force HTTPS in production
        strict_transport_security=is_production,
        strict_transport_security_max_age=31536000,  # 1 year
        content_security_policy=security_policy if is_production else None,
        content_security_policy_nonce_in=['script-src', 'style-src'],
        referrer_policy='strict-origin-when-cross-origin',
        feature_policy={
            'geolocation': "'none'",
            'microphone': "'none'",
            'camera': "'none'"
        }
    )
    
    return talisman


def require_https(f):
    """Decorator to require HTTPS"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if request.is_secure or request.headers.get('X-Forwarded-Proto') == 'https':
            return f(*args, **kwargs)
        else:
            # Redirect to HTTPS version
            return redirect(request.url.replace('http://', 'https://'), code=301)
    return decorated_function

