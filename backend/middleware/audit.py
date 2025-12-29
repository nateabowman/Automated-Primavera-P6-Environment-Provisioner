"""
Audit Logging Middleware - Tracks all API operations
"""
import logging
import json
from datetime import datetime
from functools import wraps
from flask import request, g, jsonify

logger = logging.getLogger(__name__)


def init_audit_middleware(app):
    """Initialize audit logging middleware"""
    from database import db, AuditLog
    
    @app.before_request
    def before_request():
        """Store request info for audit logging"""
        g.audit_info = {
            'ip_address': request.remote_addr,
            'user_agent': request.headers.get('User-Agent', '')[:500],
            'path': request.path,
            'method': request.method
        }
    
    @app.after_request
    def after_request(response):
        """Log response if needed"""
        # Audit logging is handled by decorators on specific endpoints
        return response


def audit_log(action, resource_type=None, resource_id=None, details=None, log_response=False):
    """
    Decorator to audit log API operations
    
    Args:
        action: Action name (e.g., 'create_environment', 'delete_task')
        resource_type: Type of resource (e.g., 'environment', 'task')
        resource_id: ID of the resource (can be extracted from request)
        details: Additional details dict to log
        log_response: Whether to log response data
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from database import db, AuditLog
            from flask_jwt_extended import get_jwt_identity
            
            # Get user info
            username = None
            user_id = None
            try:
                identity = get_jwt_identity()
                if identity:
                    from database import User
                    user = User.query.filter_by(username=identity).first()
                    if user:
                        username = user.username
                        user_id = user.id
                        user.last_login = datetime.utcnow()
                        db.session.commit()
            except:
                pass
            
            # Get audit info from request context
            audit_info = getattr(g, 'audit_info', {})
            
            # Extract resource_id from kwargs if not provided
            resource_id_value = resource_id
            if resource_id_value is None:
                # Try common parameter names
                for key in ['env_id', 'id', 'task_id', 'snapshot_id', 'user_id']:
                    if key in kwargs:
                        resource_id_value = kwargs[key]
                        break
            elif isinstance(resource_id, str) and resource_id in kwargs:
                # If resource_id is a string like 'env_id', extract from kwargs
                resource_id_value = kwargs[resource_id]
            
            # Prepare details
            details_dict = details or {}
            details_dict['path'] = audit_info.get('path')
            details_dict['method'] = audit_info.get('method')
            
            # Add request data if available
            if request.is_json and request.json:
                # Don't log passwords or secrets
                request_data = {k: v for k, v in request.json.items() 
                              if 'password' not in k.lower() and 'secret' not in k.lower()}
                details_dict['request_data'] = request_data
            
            # Execute the function
            status = 'success'
            error_message = None
            response_data = None
            
            try:
                result = f(*args, **kwargs)
                
                # Extract response data if log_response is True
                if log_response and isinstance(result, tuple):
                    response_data = result[0].get_json() if hasattr(result[0], 'get_json') else None
                    if response_data:
                        details_dict['response_data'] = response_data
                
                return result
            except Exception as e:
                status = 'failure'
                error_message = str(e)
                details_dict['error'] = error_message
                raise
            finally:
                # Create audit log entry
                try:
                    audit_entry = AuditLog(
                        user_id=user_id,
                        username=username,
                        action=action,
                        resource_type=resource_type,
                        resource_id=resource_id_value,
                        ip_address=audit_info.get('ip_address'),
                        user_agent=audit_info.get('user_agent'),
                        details=json.dumps(details_dict),
                        status=status,
                        error_message=error_message
                    )
                    db.session.add(audit_entry)
                    db.session.commit()
                except Exception as e:
                    logger.error(f"Failed to create audit log entry: {str(e)}")
                    db.session.rollback()
        
        return decorated_function
    return decorator

