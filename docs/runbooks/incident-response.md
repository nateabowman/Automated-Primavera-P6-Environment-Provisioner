# Incident Response Runbook

## Initial Response

1. Assess severity:
   - Critical: System down, data loss
   - High: Major functionality broken
   - Medium: Partial functionality affected
   - Low: Minor issues

2. Notify team via Slack/PagerDuty

3. Check monitoring dashboards:
   - Prometheus metrics
   - Application logs
   - Database status

## Common Issues

### Backend API Down
- Check pod status: `kubectl get pods`
- Check logs: `kubectl logs -l app=p6-provisioner-backend`
- Restart if needed: `kubectl rollout restart deployment/p6-provisioner-backend`

### Database Issues
- Check connection: `kubectl exec -it <pod> -- psql $DATABASE_URL`
- Check disk space
- Review slow queries

### High Memory Usage
- Check Prometheus metrics
- Review task queue backlog
- Scale workers if needed

## Recovery Procedures

See [disaster-recovery.md](../disaster-recovery.md) for detailed recovery steps.

