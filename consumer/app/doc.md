session-aggregator-service/
│
├── app/
│   ├── __init__.py
│   │
│   ├── core/                          # Core configuration and utilities
│   │   ├── __init__.py
│   │   ├── config.py                  # Pydantic settings with validation
│   │   └── logging_config.py          # Structured logging setup
│   │
│   ├── models/                        # Data models and schemas
│   │   ├── __init__.py
│   │   └── schemas.py                 # Pydantic models for validation
│   │
│   ├── services/                      # Business logic layer
│   │   ├── __init__.py
│   │   ├── redis_service.py           # Redis operations (Repository pattern)
│   │   └── session_aggregator_service.py  # Session aggregation logic
│   │
│   ├── api/                           # API layer
│   │   ├── __init__.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── endpoints/
│   │       │   ├── __init__.py
│   │       │   └── kinesis_webhook.py # Kinesis webhook endpoints
│   │       └── websocket.py           # WebSocket connection manager
│   │
│   └── tests/                         # Test suite
│       ├── __init__.py
│       ├── conftest.py                # Pytest fixtures
│       ├── test_config.py
│       ├── test_schemas.pyi
│       ├── test_redis_service.py
│       ├── test_session_aggregator.py
│       └── test_endpoints.py
│
├── main.py                            # FastAPI application entry point
├── requirements.txt                   # Python dependencies
├── requirements-dev.txt               # Development dependencies
│
├── Dockerfile                         # Multi-stage Docker build
├── docker-compose.yml                 # Local development setup
├── .dockerignore                      # Docker ignore file
│
├── .env.example                       # Environment variables template
├── .env                               # Environment variables (not in git)
├── .gitignore                         # Git ignore file
│
├── pytest.ini                         # Pytest configuration
├── mypy.ini                           # Type checking configuration
├── .flake8                            # Code style configuration
│
├── infrastructure/                    # Infrastructure as Code
│   ├── terraform/                     # Terraform configurations
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   ├── lambda.tf                  # Lambda configuration
│   │   ├── ecr.tf                     # ECR repository
│   │   ├── kinesis.tf                 # Kinesis stream
│   │   └── elasticache.tf             # Redis (ElastiCache)
│   │
│   └── cloudformation/                # CloudFormation templates (alternative)
│       └── stack.yaml
│
├── scripts/                           # Utility scripts
│   ├── build_and_push.sh              # Build and push Docker image to ECR
│   ├── deploy_lambda.sh               # Deploy Lambda function
│   ├── test_webhook.py                # Test webhook locally
│   └── seed_kinesis.py                # Send test data to Kinesis
│
├── docs/                              # Documentation
│   ├── API.md                         # API documentation
│   ├── ARCHITECTURE.md                # Architecture overview
│   ├── DEPLOYMENT.md                  # Deployment guide
│   └── DEVELOPMENT.md                 # Development guide
│
├── README.md                          # Project readme
├── CHANGELOG.md                       # Version history
└── LICENSE                            # License file


Key Design Principles Applied
1. SOLID Principles
Single Responsibility Principle (SRP)

RedisService: Only handles Redis operations
SessionAggregatorService: Only handles session aggregation logic
WebSocketConnectionManager: Only manages WebSocket connections
Each endpoint file handles specific API routes

Open/Closed Principle (OCP)

Services are open for extension but closed for modification
Use of abstract interfaces (e.g., IRedisRepository)
Dependency injection allows easy extension

Liskov Substitution Principle (LSP)

Interface implementations can be substituted without breaking functionality
RedisService implements IRedisRepository interface

Interface Segregation Principle (ISP)

Small, focused interfaces rather than large ones
Clients don't depend on interfaces they don't use

Dependency Inversion Principle (DIP)

High-level modules depend on abstractions (Settings, Interfaces)
Dependency injection used throughout
Services depend on Settings abstraction, not concrete implementations

2. Clean Architecture
┌─────────────────────────────────────────────────┐
│  Presentation Layer (FastAPI Endpoints)         │
│  - main.py                                      │
│  - app/api/v1/endpoints/                        │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│  Business Logic Layer (Services)                │
│  - SessionAggregatorService                     │
│  - WebSocketConnectionManager                   │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│  Data Access Layer (Repository Pattern)         │
│  - RedisService                                 │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│  Infrastructure Layer                           │
│  - Redis, AWS Lambda, Kinesis                   │
└─────────────────────────────────────────────────┘
3. Design Patterns Used

Repository Pattern: RedisService abstracts data access
Dependency Injection: Services injected via FastAPI Depends()
Singleton Pattern: websocket_manager instance, get_settings() cached
Factory Pattern: Settings factory for different environments
Observer Pattern: WebSocket connections observe session completion

4. Code Quality Features

Type Hints: Full type annotations throughout
Pydantic Validation: Strict data validation at boundaries
Error Handling: Custom exceptions and proper error propagation
Logging: Structured logging with context
Documentation: Comprehensive docstrings
Testing: Unit and integration tests

Module Responsibilities
app/core/
Configuration and cross-cutting concerns
app/models/
Data models with Pydantic validation
app/services/
Business logic and orchestration
app/api/
HTTP endpoints and WebSocket handlers
Data Flow
Kinesis Stream (Source A, B, C)
          ↓
    Lambda Trigger
          ↓
    FastAPI Webhook Endpoint
          ↓
    SessionAggregatorService
          ↓
    RedisService (Check & Store)
          ↓
    [If Complete] → Aggregate Data
          ↓
    WebSocketConnectionManager
          ↓
    Frontend Client (via WebSocket)
Configuration Management

Environment-based configuration using Pydantic Settings
Validation at startup
Type-safe access to configuration
Support for .env files and environment variables

Error Handling Strategy

Input Validation: Pydantic models at API boundaries
Service Layer: Custom exceptions with context
Logging: Structured logs with error details
HTTP Responses: Proper status codes and error messages
Graceful Degradation: Continue processing on non-critical failures
