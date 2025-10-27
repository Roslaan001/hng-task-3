# Blue/Green Deployment with Nginx

This project implements a Blue/Green deployment setup using Docker Compose with Nginx as a load balancer and automatic failover.

## Architecture

- **Nginx**: Acts as reverse proxy with automatic failover
- **Blue Service**: Primary application instance (port 8081)
- **Green Service**: Backup application instance (port 8082)
- **Public Endpoint**: http://localhost:8080

## Quick Start

1. Copy the environment template:
```bash
cp .env.example .env
```

2. Update `.env` with your image references:
```bash
BLUE_IMAGE=your-blue-image:latest
GREEN_IMAGE=your-green-image:latest
ACTIVE_POOL=blue
RELEASE_ID_BLUE=blue-v1.0.0
RELEASE_ID_GREEN=green-v1.0.0
PORT=3000
```

3. Start the services:
```bash
docker-compose up -d or docker compose up -d
```

## Testing Failover

1. **Check normal operation**:
```bash
curl http://localhost:8080/version
# Should return 200 with X-App-Pool: blue
```

2. **Trigger chaos on Blue**:
```bash
curl -X POST http://localhost:8081/chaos/start?mode=error
```

3. **Verify automatic failover**:
```bash
curl http://localhost:8080/version
# Should return 200 with X-App-Pool: green
```

4. **Stop chaos**:
```bash
curl -X POST http://localhost:8081/chaos/stop
```

## Configuration

### Nginx Failover Settings
- `max_fails=2`: Mark server as down after 2 failures
- `fail_timeout=5s`: Keep server marked down for 5 seconds
- `proxy_*_timeout=2s`: Quick timeout detection
- `proxy_next_upstream`: Retry on errors, timeouts, and 5xx responses

### Environment Variables
- `BLUE_IMAGE`: Docker image for blue service
- `GREEN_IMAGE`: Docker image for green service  
- `ACTIVE_POOL`: Primary pool (blue/green)
- `RELEASE_ID_BLUE/GREEN`: Release identifiers
- `PORT`: Application port (default: 3000)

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
