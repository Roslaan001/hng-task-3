# Implementation Decisions

## Nginx Configuration Strategy

### Primary/Backup Upstream Design
- Used Nginx's built-in `backup` directive for Green service
- Blue is always primary, Green is backup regardless of ACTIVE_POOL setting
- This ensures automatic failover when Blue fails health checks

### Timeout Configuration
- `proxy_connect_timeout=2s`: Quick connection failure detection
- `proxy_send_timeout=2s`: Fast request timeout
- `proxy_read_timeout=2s`: Rapid response timeout
- `max_fails=2` with `fail_timeout=5s`: Mark server down after 2 failures for 5 seconds

### Retry Policy
- `proxy_next_upstream error timeout http_500 http_502 http_503 http_504`
- `proxy_next_upstream_tries 2`: Limit retries to prevent cascading failures
- Covers all failure scenarios: network errors, timeouts, and 5xx responses

## Header Forwarding
- `proxy_pass_request_headers on`: Ensures all upstream headers pass through
- Standard proxy headers set for proper request context
- No header filtering to preserve X-App-Pool and X-Release-Id

## Docker Compose Design
- Used `envsubst` to template the PORT variable in nginx.conf
- Direct port exposure (8081, 8082) for chaos testing access
- Environment variables passed to containers for proper header generation

## Simplifications Made
- Single upstream block with backup server (simpler than conditional templating)
- Fixed Blue-primary, Green-backup relationship for reliability
- Minimal nginx configuration focused on core failover requirements
