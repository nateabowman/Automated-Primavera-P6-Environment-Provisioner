"""
Prometheus Metrics - Custom business metrics
"""
from prometheus_client import Counter, Histogram, Gauge, generate_latest
from flask import Response

# API Metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

# Business Metrics
environments_total = Gauge(
    'environments_total',
    'Total number of environments',
    ['status']
)

tasks_total = Counter(
    'tasks_total',
    'Total number of tasks',
    ['task_type', 'status']
)

task_duration_seconds = Histogram(
    'task_duration_seconds',
    'Task execution duration',
    ['task_type']
)

vm_creation_duration_seconds = Histogram(
    'vm_creation_duration_seconds',
    'VM creation duration in seconds'
)

provisioning_duration_seconds = Histogram(
    'provisioning_duration_seconds',
    'Full environment provisioning duration'
)

active_users = Gauge(
    'active_users',
    'Number of active users'
)


def init_metrics(app):
    """Initialize Prometheus metrics"""
    import time
    
    @app.route('/metrics')
    def metrics():
        """Prometheus metrics endpoint"""
        return Response(generate_latest(), mimetype='text/plain')
    
    @app.before_request
    def before_request():
        """Track request metrics"""
        from flask import g
        g.start_time = time.time()
    
    @app.after_request
    def after_request(response):
        """Record request metrics"""
        from flask import g, request
        import time
        
        duration = time.time() - g.start_time if hasattr(g, 'start_time') else 0
        
        http_requests_total.labels(
            method=request.method,
            endpoint=request.endpoint or request.path,
            status=response.status_code
        ).inc()
        
        http_request_duration_seconds.labels(
            method=request.method,
            endpoint=request.endpoint or request.path
        ).observe(duration)
        
        return response


def record_task_metric(task_type, status, duration=None):
    """Record task-related metrics"""
    tasks_total.labels(task_type=task_type, status=status).inc()
    if duration is not None:
        task_duration_seconds.labels(task_type=task_type).observe(duration)


def update_environment_metrics():
    """Update environment count metrics"""
    from database import Environment, db
    from flask import current_app
    
    with current_app.app_context():
        statuses = ['pending', 'provisioning', 'active', 'error', 'deleted']
        for status in statuses:
            count = Environment.query.filter_by(status=status).count()
            environments_total.labels(status=status).set(count)


import time

