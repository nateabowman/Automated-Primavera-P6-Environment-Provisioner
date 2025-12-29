"""
Structured Logging Middleware - JSON formatted logs with correlation IDs
"""
import logging
import json
import uuid
import time
from functools import wraps
from flask import request, g, jsonify
from datetime import datetime

logger = logging.getLogger(__name__)


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging"""
    
    def format(self, record):
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }
        
        # Add correlation ID if available
        if hasattr(record, 'correlation_id'):
            log_data['correlation_id'] = record.correlation_id
        
        # Add request info if available
        if hasattr(record, 'request_path'):
            log_data['request_path'] = record.request_path
            log_data['request_method'] = getattr(record, 'request_method', None)
            log_data['user'] = getattr(record, 'user', None)
        
        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields
        if hasattr(record, 'extra_fields'):
            log_data.update(record.extra_fields)
        
        return json.dumps(log_data)


def init_logging_middleware(app):
    """Initialize structured logging middleware"""
    
    # Set up JSON formatter for file handler
    json_formatter = JSONFormatter()
    
    # Update existing handlers or create new ones
    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler):
            handler.setFormatter(json_formatter)
    
    @app.before_request
    def before_request():
        """Generate correlation ID and log request"""
        correlation_id = str(uuid.uuid4())
        g.correlation_id = correlation_id
        g.request_start_time = time.time()
        
        # Log request
        extra = {
            'correlation_id': correlation_id,
            'request_path': request.path,
            'request_method': request.method,
            'remote_addr': request.remote_addr,
        }
        logger.info(f"Request started: {request.method} {request.path}", extra=extra)
    
    @app.after_request
    def after_request(response):
        """Log response"""
        if hasattr(g, 'correlation_id'):
            duration = time.time() - g.request_start_time if hasattr(g, 'request_start_time') else 0
            
            extra = {
                'correlation_id': g.correlation_id,
                'request_path': request.path,
                'request_method': request.method,
                'status_code': response.status_code,
                'duration_ms': round(duration * 1000, 2),
            }
            
            # Add user info if authenticated
            try:
                from flask_jwt_extended import get_jwt_identity
                identity = get_jwt_identity()
                if identity:
                    extra['user'] = identity
            except:
                pass
            
            log_level = logging.INFO
            if response.status_code >= 500:
                log_level = logging.ERROR
            elif response.status_code >= 400:
                log_level = logging.WARNING
            
            logger.log(log_level, 
                      f"Request completed: {request.method} {request.path} - {response.status_code}",
                      extra=extra)
        
        return response


def log_with_context(level=logging.INFO, **kwargs):
    """Helper function to log with correlation ID and extra context"""
    correlation_id = getattr(g, 'correlation_id', None)
    extra = {'correlation_id': correlation_id}
    extra.update(kwargs)
    logger.log(level, kwargs.get('message', ''), extra=extra)

