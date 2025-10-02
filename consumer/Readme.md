# Session Aggregator Service

A production-ready FastAPI microservice that aggregates data from multiple Kinesis streams, stores it in Redis, and delivers real-time updates via WebSocket when all required data sources are received.

## 🎯 Features

- **Multi-Source Data Aggregation**: Collects data from 3 different Kinesis sources
- **Session-based Processing**: Groups data by session ID
- **Real-time WebSocket Delivery**: Pushes aggregated data to connected clients
- **Redis-backed Storage**: Fast, scalable session data storage
- **AWS Lambda Compatible**: Deployed as Lambda function with ECR container
- **SOLID Design Principles**: Clean, maintainable, testable code
- **Type-Safe**: Full Pydantic validation and type hints
- **Production-Ready**: Docker, structured logging, health checks

## 🏗️ Architecture

```
┌──────────────┐
│ Kinesis      │
│ Source A     │──┐
└──────────────┘  │
                  │
┌──────────────┐  │    ┌──────────────┐    ┌──────────────┐
│ Kinesis      │──┼───→│   Lambda +   │───→│    Redis     │
│ Source B     │  │    │   FastAPI    │    │ & ECR Image  │
└──────────────┘  │    └──────────────┘    └──────────────┘
                  │            │
┌──────────────┐  │            │
│ Kinesis      │──┘            │
│ Source C     │               ↓
└──────────────┘      ┌──────────────┐
                      │  WebSocket   │
                      │  Frontend    │
                      └──────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- AWS Account (for deployment)
- Redis (included in docker-compose)

### Local Development

1. **Create environment file**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start services with Docker Compose**
```bash
docker-compose up -d
```

4. **Verify services are running**
```bash
# Check API health
curl http://localhost:8000/health

# Access Redis Commander UI
open http://localhost:8081
```

### Running without Docker

1. **Install dependencies**
```bash
pip install -r requirements.txt
```

2. **Start Redis** (if not using Docker)
```bash
redis-server
```

3. **Run the application**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 📡 API Endpoints

### Health Check
```bash
GET /health
```

### Kinesis Webhook (Main Entry Point)
```bash
POST /api/v1/kinesis-webhook
Content-Type: application/json

{
  "Records": [
    {
      "kinesis": {
        "data": "base64_encoded_payload"
      }
    }
  ]
}
```

### Session Status
```bash
GET /api/v1/session/{session_id}/status
```

### WebSocket Connection
```bash
WS /ws/{session_id}
```

### WebSocket Statistics
```bash
GET /api/v1/websocket-stats
```

## 📦 Data Format

### Kinesis Record Payload (Base64 decoded)
```json
{
  "session_id": "unique-session-id",
  "source": "source_a",
  "payload": {
    "key1": "value1",
    "key2": "value2"
  },
  "metadata": {
    "timestamp": "2025-09-30T12:00:00Z"
  }
}
```

### WebSocket Response (When Complete)
```json
{
  "session_id": "unique-session-id",
  "status": "complete",
  "data": {
    "source_a": {
      "key1": "value1"
    },
    "source_b": {
      "key2": "value2"
    },
    "source_c": {
      "key3": "value3"
    }
  },
  "completed_at": "2025-09-30T12:00:00Z",
  "sources_count": 3,
  "metadata": {
    "created_at": "2025-09-30T11:59:50Z",
    "updated_at": "2025-09-30T12:00:00Z",
    "missing_sources": []
  }
}
```

## 🧪 Testing

### Run tests
```bash
pytest
```

### With coverage
```bash
pytest --cov=app --cov-report=html
```

### Test webhook locally
```bash
python scripts/test_webhook.py
```

## 🐳 Docker Build & Push

### Build image
```bash
docker build -t session-aggregator:latest .
```

### Push to ECR
```bash
# Authenticate
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

# Tag
docker tag session-aggregator:latest \
  <account-id>.dkr.ecr.us-east-1.amazonaws.com/session-aggregator:latest

# Push
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/session-aggregator:latest
```

### Or use the build script
```bash
chmod +x scripts/build_and_push.sh
./scripts/build_and_push.sh
```

## ☁️ AWS Deployment

### Infrastructure Setup

1. **Create ECR Repository**
```bash
aws ecr create-repository --repository-name session-aggregator
```

2. **Create ElastiCache (Redis)**
```bash
# Use Terraform or CloudFormation in infrastructure/ directory
cd infrastructure/terraform
terraform init
terraform apply
```

3. **Deploy Lambda Function**
```bash
aws lambda create-function \
  --function-name session-aggregator \
  --package-type Image \
  --code ImageUri=<ecr-image-uri> \
  --role <lambda-execution-role-arn> \
  --timeout 60 \
  --memory-size 512 \
  --environment Variables="{REDIS_HOST=<elasticache-endpoint>}"
```

4. **Configure Kinesis Trigger**
```bash
aws lambda create-event-source-mapping \
  --function-name session-aggregator \
  --event-source-arn <kinesis-stream-arn> \
  --starting-position LATEST \
  --batch-size 100
```

## 🔧 Configuration

All configuration is managed through environment variables. See `.env.example` for all available options.

### Key Configuration Options

| Variable | Description | Default |
|----------|-------------|---------|
| `REDIS_HOST` | Redis server hostname | `localhost` |
| `REDIS_PORT` | Redis server port | `6379` |
| `SESSION_TTL_SECONDS` | Session data TTL | `3600` |
| `REQUIRED_SOURCES` | JSON array of required sources | `["source_a", "source_b", "source_c"]` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `ENVIRONMENT` | Environment (development/production) | `development` |

## 📊 Monitoring

### Logs
- Structured JSON logging in production
- Colored console logging in development
- CloudWatch Logs integration for Lambda

### Metrics
- Health check endpoint for load balancer
- WebSocket connection statistics
- Redis health monitoring

### Alerts
Set up CloudWatch alarms for:
- Lambda errors
- High memory usage
- Redis connection failures
- WebSocket connection drops

### Patterns Used
- Repository Pattern (Redis access)
- Dependency Injection (FastAPI Depends)
- Singleton (Settings, WebSocket Manager)
- Factory (Settings per environment)

## 🔒 Security

- Non-root Docker user
- Environment variable validation
- Redis password authentication
- SSL/TLS support for Redis
- Input validation with Pydantic
- Rate limiting (configurable)

## 📈 Performance

- Connection pooling for Redis
- Async/await throughout
- Efficient WebSocket management
- Configurable timeouts
- Memory limits in Docker
