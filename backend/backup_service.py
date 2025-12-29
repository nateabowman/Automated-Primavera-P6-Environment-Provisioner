"""
Automated Backup Service - Database backups with encryption and retention
"""
import os
import subprocess
import shutil
import logging
import gzip
from datetime import datetime, timedelta
from pathlib import Path
from cryptography.fernet import Fernet
import json

logger = logging.getLogger(__name__)


class BackupService:
    """Manages automated database backups"""
    
    def __init__(self, config=None):
        self.config = config or {}
        backup_config = self.config.get('backup', {})
        
        self.backup_dir = Path(backup_config.get('directory', 'backups'))
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        self.retention_days = {
            'daily': backup_config.get('retention_days', {}).get('daily', 30),
            'weekly': backup_config.get('retention_days', {}).get('weekly', 90),
            'monthly': backup_config.get('retention_days', {}).get('monthly', 365)
        }
        
        # Encryption key
        encryption_key = backup_config.get('encryption_key') or os.getenv('BACKUP_ENCRYPTION_KEY')
        if encryption_key:
            self.cipher = Fernet(encryption_key.encode() if isinstance(encryption_key, str) else encryption_key)
        else:
            logger.warning("No encryption key configured for backups")
            self.cipher = None
    
    def backup_database(self, db_uri: str, backup_type: str = 'daily'):
        """
        Create a database backup
        
        Args:
            db_uri: Database connection URI
            backup_type: Type of backup (daily, weekly, monthly)
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"backup_{backup_type}_{timestamp}"
        
        try:
            # Determine database type and backup method
            if db_uri.startswith('sqlite'):
                backup_path = self._backup_sqlite(db_uri, backup_filename)
            elif 'postgresql' in db_uri or 'postgres' in db_uri:
                backup_path = self._backup_postgresql(db_uri, backup_filename)
            elif 'mysql' in db_uri:
                backup_path = self._backup_mysql(db_uri, backup_filename)
            else:
                raise ValueError(f"Unsupported database type: {db_uri}")
            
            # Compress backup
            compressed_path = self._compress_backup(backup_path)
            
            # Encrypt if configured
            if self.cipher:
                final_path = self._encrypt_backup(compressed_path)
                os.remove(compressed_path)  # Remove unencrypted version
            else:
                final_path = compressed_path
            
            # Create metadata
            metadata = {
                'timestamp': timestamp,
                'backup_type': backup_type,
                'database_uri': db_uri.split('@')[0] + '@***',  # Hide credentials
                'size_bytes': os.path.getsize(final_path),
                'encrypted': self.cipher is not None
            }
            
            metadata_path = final_path.with_suffix('.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Backup created: {final_path}")
            return final_path
            
        except Exception as e:
            logger.error(f"Backup failed: {str(e)}")
            raise
    
    def _backup_sqlite(self, db_uri: str, backup_filename: str) -> Path:
        """Backup SQLite database"""
        # Extract database path from URI
        db_path = db_uri.replace('sqlite:///', '')
        if not os.path.isabs(db_path):
            db_path = os.path.join(os.getcwd(), db_path)
        
        backup_path = self.backup_dir / f"{backup_filename}.db"
        shutil.copy2(db_path, backup_path)
        return backup_path
    
    def _backup_postgresql(self, db_uri: str, backup_filename: str) -> Path:
        """Backup PostgreSQL database"""
        backup_path = self.backup_dir / f"{backup_filename}.sql"
        
        # Use pg_dump
        cmd = ['pg_dump', db_uri]
        with open(backup_path, 'w') as f:
            result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, timeout=3600)
            if result.returncode != 0:
                raise Exception(f"pg_dump failed: {result.stderr.decode()}")
        
        return backup_path
    
    def _backup_mysql(self, db_uri: str, backup_filename: str) -> Path:
        """Backup MySQL database"""
        backup_path = self.backup_dir / f"{backup_filename}.sql"
        
        # Use mysqldump
        cmd = ['mysqldump', db_uri]
        with open(backup_path, 'w') as f:
            result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, timeout=3600)
            if result.returncode != 0:
                raise Exception(f"mysqldump failed: {result.stderr.decode()}")
        
        return backup_path
    
    def _compress_backup(self, backup_path: Path) -> Path:
        """Compress backup file"""
        compressed_path = backup_path.with_suffix(backup_path.suffix + '.gz')
        
        with open(backup_path, 'rb') as f_in:
            with gzip.open(compressed_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        os.remove(backup_path)  # Remove uncompressed file
        return compressed_path
    
    def _encrypt_backup(self, backup_path: Path) -> Path:
        """Encrypt backup file"""
        encrypted_path = backup_path.with_suffix(backup_path.suffix + '.enc')
        
        with open(backup_path, 'rb') as f:
            data = f.read()
        
        encrypted_data = self.cipher.encrypt(data)
        
        with open(encrypted_path, 'wb') as f:
            f.write(encrypted_data)
        
        return encrypted_path
    
    def cleanup_old_backups(self):
        """Remove backups older than retention policy"""
        now = datetime.now()
        deleted_count = 0
        
        for backup_file in self.backup_dir.glob('backup_*'):
            if backup_file.suffix == '.json':
                continue
            
            # Determine backup type from filename
            backup_type = 'daily'  # default
            if 'weekly' in backup_file.name:
                backup_type = 'weekly'
            elif 'monthly' in backup_file.name:
                backup_type = 'monthly'
            
            # Get file age
            file_time = datetime.fromtimestamp(backup_file.stat().st_mtime)
            age_days = (now - file_time).days
            
            retention_days = self.retention_days.get(backup_type, 30)
            
            if age_days > retention_days:
                # Delete backup and metadata
                backup_file.unlink()
                metadata_file = backup_file.with_suffix('.json')
                if metadata_file.exists():
                    metadata_file.unlink()
                deleted_count += 1
                logger.info(f"Deleted old backup: {backup_file.name}")
        
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old backups")
        
        return deleted_count
    
    def restore_backup(self, backup_path: Path, db_uri: str):
        """Restore database from backup"""
        try:
            # Decrypt if needed
            if backup_path.suffix == '.enc':
                decrypted_path = self._decrypt_backup(backup_path)
                backup_path = decrypted_path
            
            # Decompress if needed
            if backup_path.suffix == '.gz':
                decompressed_path = self._decompress_backup(backup_path)
                backup_path = decompressed_path
            
            # Restore based on database type
            if db_uri.startswith('sqlite'):
                self._restore_sqlite(db_uri, backup_path)
            elif 'postgresql' in db_uri or 'postgres' in db_uri:
                self._restore_postgresql(db_uri, backup_path)
            elif 'mysql' in db_uri:
                self._restore_mysql(db_uri, backup_path)
            else:
                raise ValueError(f"Unsupported database type: {db_uri}")
            
            logger.info(f"Database restored from {backup_path}")
            
        except Exception as e:
            logger.error(f"Restore failed: {str(e)}")
            raise
    
    def _decrypt_backup(self, encrypted_path: Path) -> Path:
        """Decrypt backup file"""
        decrypted_path = encrypted_path.with_suffix('')
        
        with open(encrypted_path, 'rb') as f:
            encrypted_data = f.read()
        
        decrypted_data = self.cipher.decrypt(encrypted_data)
        
        with open(decrypted_path, 'wb') as f:
            f.write(decrypted_data)
        
        return decrypted_path
    
    def _decompress_backup(self, compressed_path: Path) -> Path:
        """Decompress backup file"""
        decompressed_path = compressed_path.with_suffix('')
        
        with gzip.open(compressed_path, 'rb') as f_in:
            with open(decompressed_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        return decompressed_path
    
    def _restore_sqlite(self, db_uri: str, backup_path: Path):
        """Restore SQLite database"""
        db_path = db_uri.replace('sqlite:///', '')
        if not os.path.isabs(db_path):
            db_path = os.path.join(os.getcwd(), db_path)
        
        shutil.copy2(backup_path, db_path)
    
    def _restore_postgresql(self, db_uri: str, backup_path: Path):
        """Restore PostgreSQL database"""
        with open(backup_path, 'r') as f:
            cmd = ['psql', db_uri]
            result = subprocess.run(cmd, stdin=f, stderr=subprocess.PIPE, timeout=3600)
            if result.returncode != 0:
                raise Exception(f"psql restore failed: {result.stderr.decode()}")
    
    def _restore_mysql(self, db_uri: str, backup_path: Path):
        """Restore MySQL database"""
        with open(backup_path, 'r') as f:
            cmd = ['mysql', db_uri]
            result = subprocess.run(cmd, stdin=f, stderr=subprocess.PIPE, timeout=3600)
            if result.returncode != 0:
                raise Exception(f"mysql restore failed: {result.stderr.decode()}")

