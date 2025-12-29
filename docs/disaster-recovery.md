# Disaster Recovery Plan

## Backup Strategy

1. **Database Backups**: Daily automated backups with 30-day retention
2. **Configuration Backups**: Weekly configuration snapshots
3. **Off-site Storage**: Encrypted backups stored off-site

## Recovery Procedures

### Database Recovery

1. Identify latest backup: `ls -lt backups/`
2. Restore using backup service:
   ```bash
   python -c "from backup_service import BackupService; BackupService().restore_backup('backup_file', 'database_url')"
   ```

### Full System Recovery

1. Provision new infrastructure
2. Restore database from backup
3. Deploy application code
4. Verify connectivity to Proxmox/Virtualmin
5. Test critical workflows

## RTO/RPO Targets

- **RTO (Recovery Time Objective)**: 4 hours
- **RPO (Recovery Point Objective)**: 24 hours

