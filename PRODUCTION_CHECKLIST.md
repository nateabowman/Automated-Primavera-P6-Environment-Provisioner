# Production Deployment Checklist

## Pre-Deployment

- [ ] All secrets moved to secrets management system
- [ ] Default passwords changed
- [ ] Strong SECRET_KEY and JWT_SECRET configured
- [ ] CORS origins configured for production domain
- [ ] Database migration tested
- [ ] Backup system tested and verified
- [ ] Monitoring and alerting configured
- [ ] SSL certificates installed
- [ ] Security audit completed

## Deployment

- [ ] Database migrations run: `flask db upgrade`
- [ ] Application deployed with proper resource limits
- [ ] Health checks passing
- [ ] Metrics endpoint accessible
- [ ] Log aggregation working

## Post-Deployment

- [ ] Smoke tests passed
- [ ] Load testing completed
- [ ] Team trained on incident response
- [ ] Documentation updated
- [ ] Rollback procedure tested

