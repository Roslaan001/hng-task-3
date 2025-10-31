# Blue/Green Deployment Operations Runbook

## Alert Types and Response Actions

### 1. Failover Detected Alert

**Alert Message**: `Failover Detected: blue → green` or `Failover Detected: green → blue`

**What it means**: 
- Nginx has automatically switched traffic from the primary pool to the backup pool
- This indicates the primary pool is experiencing issues (timeouts, 5xx errors, or complete failure)

**Immediate Actions**:
1. **Check primary container health**:
   ```bash
   # If failover was blue → green, check blue container
   docker logs hng-task-3-app_blue-1
   curl http://localhost:8081/healthz
   
   # If failover was green → blue, check green container  
   docker logs hng-task-3-app_green-1
   curl http://localhost:8082/healthz
   ```

2. **Verify current traffic routing**:
   ```bash
   curl -v http://localhost:8080/version
   # Check X-App-Pool header to confirm active pool
   ```

3. **Investigate root cause**:
   - Check container resource usage: `docker stats`
   - Review application logs for errors
   - Check if chaos testing is active: `curl http://localhost:808X/chaos/status`

4. **Recovery actions**:
   - If chaos testing: `curl -X POST http://localhost:808X/chaos/stop`
   - If container issue: `docker compose restart app_blue` or `app_green`
   - Monitor for automatic recovery within 5 seconds (fail_timeout)

### 2. High Error Rate Alert

**Alert Message**: `High Error Rate: X.X% (threshold: 2%)`

**What it means**:
- The upstream services are returning 5xx errors above the configured threshold
- This may indicate application issues, resource exhaustion, or cascading failures

**Immediate Actions**:
1. **Check current error rate**:
   ```bash
   # View recent Nginx logs
   docker compose logs nginx | tail -20
   ```

2. **Inspect upstream application logs**:
   ```bash
   docker compose logs app_blue app_green | tail -50
   ```

3. **Check system resources**:
   ```bash
   docker stats
   # Look for high CPU/memory usage
   ```

4. **Verify service health**:
   ```bash
   curl http://localhost:8081/healthz  # Blue
   curl http://localhost:8082/healthz  # Green
   ```

5. **Recovery actions**:
   - If one pool is healthy, manually switch traffic:
     ```bash
     # Update ACTIVE_POOL in .env and restart
     docker compose down && docker compose up -d
     ```
   - If both pools affected, check for external dependencies
   - Scale resources if needed
   - Consider rolling back recent deployments

### 3. Recovery Notification

**Alert Message**: `Recovery: primary pool serving traffic again`

**What it means**:
- The previously failed pool has recovered and is serving traffic
- Normal operations have resumed

**Actions**:
1. **Verify stability**:
   - Monitor for 10-15 minutes to ensure no immediate re-failover
   - Check error rates remain below threshold

2. **Post-incident review**:
   - Document the incident timeline
   - Review logs to identify root cause
   - Update monitoring thresholds if needed

## Maintenance Mode

### Suppressing Alerts During Planned Operations

When performing planned maintenance or testing:

1. **Temporarily disable alerts**:
   ```bash
   # Stop the alert watcher
   docker compose stop alert_watcher
   ```

2. **Perform maintenance operations**:
   ```bash
   # Example: planned failover testing
   curl -X POST http://localhost:8081/chaos/start?mode=error
   # ... perform tests ...
   curl -X POST http://localhost:8081/chaos/stop
   ```

3. **Re-enable alerts**:
   ```bash
   docker compose start alert_watcher
   ```

## Configuration Reference

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SLACK_WEBHOOK_URL` | - | Slack incoming webhook URL for alerts |
| `ERROR_RATE_THRESHOLD` | 2 | Error rate percentage threshold (%) |
| `WINDOW_SIZE` | 200 | Number of requests in sliding window |
| `ALERT_COOLDOWN_SEC` | 300 | Minimum seconds between duplicate alerts |

### Nginx Failover Settings

- `max_fails=2`: Mark server down after 2 consecutive failures
- `fail_timeout=5s`: Keep server marked down for 5 seconds
- `proxy_*_timeout=2s`: Quick timeout detection (2 seconds)

## Troubleshooting

### Alert Watcher Not Working

1. **Check watcher logs**:
   ```bash
   docker compose logs alert_watcher
   ```

2. **Verify log file access**:
   ```bash
   docker compose exec alert_watcher ls -la /var/log/nginx/
   ```

3. **Test Slack webhook**:
   ```bash
   curl -X POST -H 'Content-type: application/json' \
     --data '{"text":"Test message"}' \
     $SLACK_WEBHOOK_URL
   ```

### No Alerts Received

1. **Check Nginx log format**:
   ```bash
   docker compose exec nginx cat /etc/nginx/nginx.conf | grep log_format
   ```

2. **Verify log parsing**:
   ```bash
   docker compose exec nginx tail -f /var/log/nginx/access.log
   # Make a request and verify log format includes pool/release fields
   ```

### False Positive Alerts

- Adjust `ERROR_RATE_THRESHOLD` if too sensitive
- Increase `WINDOW_SIZE` for more stable error rate calculation
- Increase `ALERT_COOLDOWN_SEC` to reduce alert frequency

## Emergency Contacts

- **On-call Engineer**: [Your contact info]
- **Platform Team**: [Team contact info]
- **Escalation**: [Manager/Senior engineer contact]
