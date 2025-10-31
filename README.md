# Blue/Green Deployment with Nginx and Slack Monitoring

This project implements a Blue/Green deployment setup using Docker Compose with Nginx as a load balancer, automatic failover, and operational monitoring with Slack alerts.

## Architecture

- **Nginx**: Acts as reverse proxy with automatic failover and detailed logging
- **Blue Service**: Primary application instance (port 8081)
- **Green Service**: Backup application instance (port 8082)
- **Alert Watcher**: Python service monitoring logs and sending Slack alerts
- **Public Endpoint**: http://localhost:8080

## Quick Start

1. Copy the environment template:
```bash
cp .env.example .env
```

2. Update `.env` with your configuration:
```bash
BLUE_IMAGE=your-blue-image:latest
GREEN_IMAGE=your-green-image:latest
ACTIVE_POOL=blue
RELEASE_ID_BLUE=blue-v1.0.0
RELEASE_ID_GREEN=green-v1.0.0
PORT=3000

# Add your Slack webhook URL for alerts
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
ERROR_RATE_THRESHOLD=2
WINDOW_SIZE=200
ALERT_COOLDOWN_SEC=300
```

3. Start the services:
```bash
docker compose up -d
```

## Testing Failover and Alerts

### 1. Normal Operation Check
```bash
curl http://localhost:8080/version
# Should return 200 with X-App-Pool: blue
```

### 2. Trigger Failover and Alert
```bash
# Start chaos on Blue to trigger failover
curl -X POST http://localhost:8081/chaos/start?mode=error

# Verify automatic failover
curl http://localhost:8080/version
# Should return 200 with X-App-Pool: green

# Check Slack for failover alert
```

### 3. Test Error Rate Alert
```bash
# Generate multiple 5xx errors to breach threshold
for i in {1..50}; do curl http://localhost:8080/version; done

# Check Slack for error rate alert
```

### 4. Recovery
```bash
# Stop chaos to restore normal operation
curl -X POST http://localhost:8081/chaos/stop

# Verify recovery
curl http://localhost:8080/version
# Should return 200 with X-App-Pool: blue
```

## Monitoring and Logs

### View Nginx Logs
```bash
# View structured logs with pool and upstream information
docker compose logs nginx | tail -20

# Real-time log monitoring
docker compose logs -f nginx
```

### View Alert Watcher Logs
```bash
# Check alert watcher status and activity
docker compose logs alert_watcher

# Real-time alert monitoring
docker compose logs -f alert_watcher
```

### Access Raw Log Files
```bash
# Access the shared log volume
docker compose exec nginx tail -f /var/log/nginx/access.log
```

## Configuration

### Nginx Failover Settings
- `max_fails=2`: Mark server as down after 2 failures
- `fail_timeout=5s`: Keep server marked down for 5 seconds
- `proxy_*_timeout=2s`: Quick timeout detection
- `proxy_next_upstream`: Retry on errors, timeouts, and 5xx responses

### Alert Configuration
- `ERROR_RATE_THRESHOLD`: Percentage of 5xx errors to trigger alert (default: 2%)
- `WINDOW_SIZE`: Number of requests in sliding window (default: 200)
- `ALERT_COOLDOWN_SEC`: Minimum seconds between duplicate alerts (default: 300)

### Custom Log Format
Nginx logs include:
- `pool`: Current serving pool (blue/green)
- `release`: Release identifier
- `upstream_status`: Backend response status
- `upstream`: Backend server address
- `request_time`: Total request processing time
- `upstream_response_time`: Backend response time

## Slack Alerts

The system sends alerts for:

1. **Failover Events**: When traffic switches between blue/green pools
2. **High Error Rates**: When 5xx error rate exceeds threshold
3. **Recovery**: When primary pool resumes serving traffic

### Alert Format
```json
{
  "text": "🚨 Blue/Green Deployment Alert",
  "attachments": [{
    "color": "danger",
    "fields": [{
      "title": "Alert Details",
      "value": "Failover Detected: blue → green",
      "short": false
    }],
    "footer": "Nginx Monitoring"
  }]
}
```

## Endpoints

- `GET /version`: Returns app version and pool info
- `POST /chaos/start`: Simulate downtime
- `POST /chaos/stop`: End simulated downtime
- `GET /healthz`: Health check endpoint

## Expected Headers

All responses include:
- `X-App-Pool`: blue|green (current serving pool)
- `X-Release-Id`: Release identifier from environment

## Ports

- `8080`: Nginx public endpoint
- `8081`: Blue service direct access
- `8082`: Green service direct access

## Operational Runbook

See [runbook.md](runbook.md) for detailed operational procedures and alert response actions.

## Troubleshooting

### No Slack Alerts
1. Verify `SLACK_WEBHOOK_URL` is set correctly in `.env`
2. Check alert watcher logs: `docker compose logs alert_watcher`
3. Test webhook manually with curl

### Logs Not Showing Pool Information
1. Verify Nginx configuration: `docker compose exec nginx cat /etc/nginx/nginx.conf`
2. Check if applications are returning required headers
3. Restart services: `docker compose restart`

### Failover Not Working
1. Check upstream configuration in Nginx
2. Verify application health endpoints
3. Review Nginx error logs: `docker compose logs nginx`
