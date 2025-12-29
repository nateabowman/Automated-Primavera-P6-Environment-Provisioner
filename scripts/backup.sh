#!/bin/bash
# Database backup script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_DIR/backend"

cd "$BACKEND_DIR"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run backup
python -c "
from backup_service import BackupService
from app import app
import yaml
import os

# Load config
config_path = os.path.join('..', 'config', 'config.yaml')
if os.path.exists(config_path):
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
else:
    config = {}

# Initialize backup service
backup_service = BackupService(config)

# Get database URI
db_uri = os.getenv('DATABASE_URL') or config.get('database', {}).get('connection_string', 'sqlite:///environments.db')

# Create backup
backup_path = backup_service.backup_database(db_uri, 'daily')
print(f'Backup created: {backup_path}')

# Cleanup old backups
backup_service.cleanup_old_backups()
"

