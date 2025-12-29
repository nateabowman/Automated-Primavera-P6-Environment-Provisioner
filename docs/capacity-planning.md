# Capacity Planning

## Current Architecture

- Backend: Flask application with Gunicorn (4 workers)
- Database: PostgreSQL
- Task Queue: Celery with Redis
- Frontend: Nginx serving static files

## Resource Requirements

### Backend Pod
- **CPU**: 250m request, 500m limit
- **Memory**: 256Mi request, 512Mi limit
- **Replicas**: 3 (can scale to 10)

### Database
- **Storage**: 20GB initial, scales with data
- **CPU**: 500m request, 1 CPU limit
- **Memory**: 1Gi request, 2Gi limit

### Redis
- **Memory**: 512Mi
- **CPU**: 100m

## Scaling Guidelines

### Horizontal Scaling
- Scale backend pods when CPU > 70% for 5 minutes
- Add workers when task queue backlog > 100

### Capacity Limits
- **Environments per user**: 10
- **Concurrent provisioning tasks**: 5 per worker
- **API requests per second**: 100 (can handle 500 with scaling)

## Load Testing Results

See `load_tests/` directory for Locust scenarios.

### Baseline Performance
- 50 concurrent users: < 200ms p95 latency
- 100 concurrent users: < 500ms p95 latency
- 200 concurrent users: < 1s p95 latency (approaching limits)

## Recommendations

1. **Monitor**: Set up alerts for CPU > 70%, memory > 80%
2. **Scale**: Auto-scale backend pods based on CPU/memory
3. **Cache**: Implement Redis caching for frequently accessed data
4. **CDN**: Use CDN for frontend static assets
5. **Database**: Consider read replicas for heavy read workloads

