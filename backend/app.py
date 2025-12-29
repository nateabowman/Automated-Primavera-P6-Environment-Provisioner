"""
Primavera P6 Environment Provisioner - Main API Server
"""
import os
import yaml
import logging
import re
import hashlib
import secrets
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
import threading
from werkzeug.security import check_password_hash, generate_password_hash

from database import db, Environment, Snapshot, ProvisioningTask, User
from proxmox_client import ProxmoxClient
from virtualmin_client import VirtualminClient
from environment_manager import EnvironmentManager
from task_runner import TaskRunner

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/provisioner.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load configuration
config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.yaml')
if not os.path.exists(config_path):
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.example.yaml')
    logger.warning(f"Using example config. Please create config/config.yaml")

with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Initialize Flask app
app = Flask(__name__)

# Security: Generate secrets if not provided (warn in production)
secret_key = config.get('dashboard', {}).get('secret_key')
jwt_secret = config.get('dashboard', {}).get('jwt_secret')

if not secret_key or secret_key == 'dev-secret-key':
    if os.getenv('FLASK_ENV') == 'production':
        raise ValueError("SECRET_KEY must be set in production! Use a strong random secret.")
    secret_key = secrets.token_hex(32)
    logger.warning("Using generated SECRET_KEY. Set a strong secret in production!")

if not jwt_secret or jwt_secret == 'dev-jwt-secret':
    if os.getenv('FLASK_ENV') == 'production':
        raise ValueError("JWT_SECRET must be set in production! Use a strong random secret.")
    jwt_secret = secrets.token_hex(32)
    logger.warning("Using generated JWT_SECRET. Set a strong secret in production!")

app.config['SECRET_KEY'] = secret_key
app.config['JWT_SECRET_KEY'] = jwt_secret
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
app.config['SQLALCHEMY_DATABASE_URI'] = config.get('database', {}).get('connection_string', 'sqlite:///environments.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# CORS: Restrict to specific origins in production
cors_origins = config.get('dashboard', {}).get('cors_origins', ['http://localhost:3000'])
if os.getenv('FLASK_ENV') == 'production':
    CORS(app, origins=cors_origins, supports_credentials=True)
else:
    CORS(app, origins=['http://localhost:3000', 'http://127.0.0.1:3000'], supports_credentials=True)

jwt = JWTManager(app)

# Rate limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

# Initialize database
db.init_app(app)
with app.app_context():
    db.create_all()
    # Create default admin user if it doesn't exist
    admin_user = User.query.filter_by(username='admin').first()
    if not admin_user:
        default_password = config.get('dashboard', {}).get('default_admin_password', 'admin')
        if default_password == 'admin' and os.getenv('FLASK_ENV') == 'production':
            raise ValueError("default_admin_password must be changed in production!")
        admin_user = User(
            username='admin',
            password_hash=generate_password_hash(default_password),
            is_admin=True
        )
        db.session.add(admin_user)
        db.session.commit()
        logger.warning(f"Created default admin user. Change password immediately!")

# Initialize clients
proxmox_client = ProxmoxClient(config['proxmox'])
virtualmin_client = VirtualminClient(config['virtualmin'])
env_manager = EnvironmentManager(proxmox_client, virtualmin_client, config)
task_runner = TaskRunner(env_manager, db)

# Initialize scheduler
scheduler = BackgroundScheduler()
if config.get('scheduler', {}).get('enabled', True):
    scheduler.start()
    logger.info("Scheduler started")

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'proxmox_connected': proxmox_client.test_connection(),
        'virtualmin_connected': virtualmin_client.test_connection()
    })

@app.route('/api/auth/login', methods=['POST'])
@limiter.limit("5 per minute")
def login():
    """Authentication endpoint with rate limiting"""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request'}), 400
    
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    # Input validation
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    if len(username) > 100 or len(password) > 200:
        return jsonify({'error': 'Invalid input length'}), 400
    
    # Check for SQL injection patterns (basic)
    if re.search(r'[;\'"\\]', username):
        return jsonify({'error': 'Invalid characters in username'}), 400
    
    # Authenticate user
    user = User.query.filter_by(username=username).first()
    if user and check_password_hash(user.password_hash, password):
        access_token = create_access_token(identity=username)
        return jsonify({'access_token': access_token}), 200
    
    # Log failed login attempt
    logger.warning(f"Failed login attempt for username: {username}")
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/environments', methods=['GET'])
@jwt_required()
def list_environments():
    """List all environments"""
    environments = Environment.query.all()
    return jsonify([env.to_dict() for env in environments])

@app.route('/api/environments', methods=['POST'])
@jwt_required()
@limiter.limit("10 per hour")
def create_environment():
    """Create a new P6 environment"""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request'}), 400
    
    # Input validation and sanitization
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    
    if not name:
        return jsonify({'error': 'Environment name is required'}), 400
    
    # Validate name format (alphanumeric, dash, underscore, space)
    if not re.match(r'^[a-zA-Z0-9\s_-]{1,100}$', name):
        return jsonify({'error': 'Invalid environment name format'}), 400
    
    if len(description) > 1000:
        return jsonify({'error': 'Description too long'}), 400
    
    # Sanitize VM and P6 configs
    vm_config = data.get('vm_config', {})
    p6_config = data.get('p6_config', {})
    
    # Validate VM config values
    if vm_config:
        if 'memory' in vm_config and (not isinstance(vm_config['memory'], int) or vm_config['memory'] < 1024 or vm_config['memory'] > 65536):
            return jsonify({'error': 'Invalid memory value'}), 400
        if 'cores' in vm_config and (not isinstance(vm_config['cores'], int) or vm_config['cores'] < 1 or vm_config['cores'] > 32):
            return jsonify({'error': 'Invalid cores value'}), 400
    
    try:
        task = task_runner.create_environment(
            name=name,
            description=description,
            vm_config=vm_config if isinstance(vm_config, dict) else {},
            p6_config=p6_config if isinstance(p6_config, dict) else {}
        )
        return jsonify({
            'task_id': task.id,
            'environment_id': task.environment_id,
            'status': 'queued',
            'message': 'Environment creation queued'
        }), 202
    except ValueError as e:
        logger.error(f"Validation error creating environment: {str(e)}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error creating environment: {str(e)}")
        # Don't expose internal error details
        return jsonify({'error': 'Failed to create environment. Please check logs.'}), 500

@app.route('/api/environments/<int:env_id>', methods=['GET'])
@jwt_required()
def get_environment(env_id):
    """Get environment details"""
    env = Environment.query.get_or_404(env_id)
    return jsonify(env.to_dict())

@app.route('/api/environments/<int:env_id>', methods=['DELETE'])
@jwt_required()
@limiter.limit("5 per hour")
def delete_environment(env_id):
    """Delete an environment"""
    try:
        task = task_runner.delete_environment(env_id)
        return jsonify({
            'task_id': task.id,
            'status': 'queued',
            'message': 'Environment deletion queued'
        }), 202
    except ValueError as e:
        logger.error(f"Validation error deleting environment: {str(e)}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error deleting environment: {str(e)}")
        return jsonify({'error': 'Failed to delete environment. Please check logs.'}), 500

@app.route('/api/environments/<int:env_id>/clone', methods=['POST'])
@jwt_required()
@limiter.limit("5 per hour")
def clone_environment(env_id):
    """Clone an existing environment"""
    data = request.get_json() or {}
    source_env = Environment.query.get_or_404(env_id)
    
    # Validate and sanitize input
    new_name = data.get('name', '').strip() or f"{source_env.name}_clone"
    description = data.get('description', '').strip() or f"Cloned from {source_env.name}"
    
    if not re.match(r'^[a-zA-Z0-9\s_-]{1,100}$', new_name):
        return jsonify({'error': 'Invalid environment name format'}), 400
    
    if len(description) > 1000:
        return jsonify({'error': 'Description too long'}), 400
    
    try:
        task = task_runner.clone_environment(
            source_env_id=env_id,
            new_name=new_name,
            description=description
        )
        return jsonify({
            'task_id': task.id,
            'environment_id': task.environment_id,
            'status': 'queued',
            'message': 'Environment clone queued'
        }), 202
    except ValueError as e:
        logger.error(f"Validation error cloning environment: {str(e)}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error cloning environment: {str(e)}")
        return jsonify({'error': 'Failed to clone environment. Please check logs.'}), 500

@app.route('/api/environments/<int:env_id>/rebuild', methods=['POST'])
@jwt_required()
@limiter.limit("5 per hour")
def rebuild_environment(env_id):
    """Rebuild an environment"""
    env = Environment.query.get_or_404(env_id)
    
    try:
        task = task_runner.rebuild_environment(env_id)
        return jsonify({
            'task_id': task.id,
            'status': 'queued',
            'message': 'Environment rebuild queued'
        }), 202
    except ValueError as e:
        logger.error(f"Validation error rebuilding environment: {str(e)}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error rebuilding environment: {str(e)}")
        return jsonify({'error': 'Failed to rebuild environment. Please check logs.'}), 500

@app.route('/api/environments/<int:env_id>/snapshot', methods=['POST'])
@jwt_required()
@limiter.limit("10 per hour")
def create_snapshot(env_id):
    """Create a snapshot of an environment"""
    data = request.get_json() or {}
    env = Environment.query.get_or_404(env_id)
    
    # Validate and sanitize snapshot name
    snapshot_name = data.get('name', '').strip() or f"snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    description = data.get('description', '').strip()
    
    if not re.match(r'^[a-zA-Z0-9\s_-]{1,100}$', snapshot_name):
        return jsonify({'error': 'Invalid snapshot name format'}), 400
    
    if len(description) > 500:
        return jsonify({'error': 'Description too long'}), 400
    
    try:
        snapshot = task_runner.create_snapshot(
            env_id=env_id,
            name=snapshot_name,
            description=description
        )
        return jsonify({
            'snapshot_id': snapshot.id,
            'status': 'queued',
            'message': 'Snapshot creation queued'
        }), 202
    except ValueError as e:
        logger.error(f"Validation error creating snapshot: {str(e)}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error creating snapshot: {str(e)}")
        return jsonify({'error': 'Failed to create snapshot. Please check logs.'}), 500

@app.route('/api/environments/<int:env_id>/rollback', methods=['POST'])
@jwt_required()
@limiter.limit("5 per hour")
def rollback_environment(env_id):
    """Rollback environment to a snapshot"""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request'}), 400
    
    snapshot_id = data.get('snapshot_id')
    if not snapshot_id or not isinstance(snapshot_id, int):
        return jsonify({'error': 'Invalid snapshot_id'}), 400
    
    env = Environment.query.get_or_404(env_id)
    snapshot = Snapshot.query.get_or_404(snapshot_id)
    
    if snapshot.environment_id != env_id:
        return jsonify({'error': 'Snapshot does not belong to this environment'}), 400
    
    try:
        task = task_runner.rollback_environment(env_id, snapshot_id)
        return jsonify({
            'task_id': task.id,
            'status': 'queued',
            'message': 'Rollback queued'
        }), 202
    except ValueError as e:
        logger.error(f"Validation error rolling back environment: {str(e)}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error rolling back environment: {str(e)}")
        return jsonify({'error': 'Failed to rollback environment. Please check logs.'}), 500

@app.route('/api/environments/<int:env_id>/snapshots', methods=['GET'])
@jwt_required()
def list_snapshots(env_id):
    """List snapshots for an environment"""
    snapshots = Snapshot.query.filter_by(environment_id=env_id).all()
    return jsonify([snap.to_dict() for snap in snapshots])

@app.route('/api/tasks/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task_status(task_id):
    """Get task status"""
    task = ProvisioningTask.query.get_or_404(task_id)
    return jsonify(task.to_dict())

@app.route('/api/tasks', methods=['GET'])
@jwt_required()
def list_tasks():
    """List all tasks"""
    limit = request.args.get('limit', 50, type=int)
    tasks = ProvisioningTask.query.order_by(ProvisioningTask.created_at.desc()).limit(limit).all()
    return jsonify([task.to_dict() for task in tasks])

def scheduled_rebuild():
    """Scheduled task to rebuild environments"""
    logger.info("Running scheduled rebuild")
    environments = Environment.query.filter_by(status='active').all()
    for env in environments:
        try:
            task_runner.rebuild_environment(env.id)
            logger.info(f"Scheduled rebuild queued for environment {env.id}")
        except Exception as e:
            logger.error(f"Error in scheduled rebuild for {env.id}: {str(e)}")

# Schedule rebuilds if enabled
if config.get('scheduler', {}).get('enabled', True):
    rebuild_schedule = config.get('scheduler', {}).get('rebuild_schedule', '0 2 * * 0')
    scheduler.add_job(
        func=scheduled_rebuild,
        trigger='cron',
        **parse_cron(rebuild_schedule)
    )
    logger.info(f"Scheduled rebuilds configured: {rebuild_schedule}")

def parse_cron(cron_str):
    """Parse cron string to APScheduler format"""
    parts = cron_str.split()
    if len(parts) != 5:
        return {'minute': '0', 'hour': '2', 'day_of_week': '0'}  # Default: Sunday 2 AM
    
    # APScheduler uses different parameter names
    return {
        'minute': parts[0],
        'hour': parts[1],
        'day': parts[2] if parts[2] != '*' else None,
        'month': parts[3] if parts[3] != '*' else None,
        'day_of_week': parts[4] if parts[4] != '*' else None
    }

if __name__ == '__main__':
    # Create logs directory
    os.makedirs('logs', exist_ok=True)
    
    port = config.get('dashboard', {}).get('port', 5000)
    debug_mode = os.getenv('FLASK_ENV') != 'production'
    
    if not debug_mode:
        logger.warning("Running in production mode. Ensure proper security measures are in place!")
    
    app.run(host='0.0.0.0', port=port, debug=debug_mode)

