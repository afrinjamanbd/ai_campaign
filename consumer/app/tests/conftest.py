"""
Pytest Configuration and Fixtures
Provides reusable test fixtures following DRY principle
"""
import pytest
import asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock
import redis.asyncio as redis

from fastapi.testclient import TestClient
from httpx import AsyncClient

from main import app
from app.core.config import Settings
from app.services.redis_service import RedisService
from app.services.session_aggregator_service import SessionAggregatorService
from app.models.schemas import KinesisRecord, SessionData, DataSourceType


# ============================================================================
# Event Loop Fixtures
# ============================================================================

@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================================
# Configuration Fixtures
# ============================================================================

@pytest.fixture
def test_settings() -> Settings:
    """Create test settings"""
    return Settings(
        ENVIRONMENT="testing",
        DEBUG=True,
        LOG_LEVEL="DEBUG",
        REDIS_HOST="localhost",
        REDIS_PORT=6379,
        REDIS_DB=1,  # Use different DB for testing
        REDIS_PASSWORD=None,
        REDIS_SSL=False,
        SESSION_TTL_SECONDS=300,
        SESSION_DATA_PREFIX="test:session:",
        REQUIRED_SOURCES=["source_a", "source_b", "source_c"],
        AWS_REGION="us-east-1"
    )


# ============================================================================
# Mock Redis Fixtures
# ============================================================================

@pytest.fixture
def mock_redis_client() -> AsyncMock:
    """Create mock Redis client"""
    mock = AsyncMock(spec=redis.Redis)
    mock.ping = AsyncMock(return_value=True)
    mock.get = AsyncMock(return_value=None)
    mock.set = AsyncMock(return_value=True)
    mock.setex = AsyncMock(return_value=True)
    mock.delete = AsyncMock(return_value=1)
    mock.exists = AsyncMock(return_value=0)
    mock.ttl = AsyncMock(return_value=-1)
    mock.close = AsyncMock()
    return mock


@pytest.fixture
def mock_redis_service(test_settings: Settings, mock_redis_client: AsyncMock) -> RedisService:
    """Create mock Redis service"""
    service = RedisService(test_settings)
    service._client = mock_redis_client
    return service


# ============================================================================
# Service Fixtures
# ============================================================================

@pytest.fixture
def session_aggregator_service(
    test_settings: Settings,
    mock_redis_service: RedisService
) -> SessionAggregatorService:
    """Create session aggregator service with mocked Redis"""
    return SessionAggregatorService(test_settings, mock_redis_service)


# ============================================================================
# HTTP Client Fixtures
# ============================================================================

@pytest.fixture
def test_client() -> TestClient:
    """Create FastAPI test client"""
    return TestClient(app)


@pytest.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Create async HTTP client"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


# ============================================================================
# Sample Data Fixtures
# ============================================================================

@pytest.fixture
def sample_session_id() -> str:
    """Sample session ID"""
    return "test-session-123"


@pytest.fixture
def sample_kinesis_record_a(sample_session_id: str) -> KinesisRecord:
    """Sample Kinesis record from source A"""
    return KinesisRecord(
        session_id=sample_session_id,
        source=DataSourceType.SOURCE_A,
        payload={"temperature": 25.5, "humidity": 60}
    )


@pytest.fixture
def sample_kinesis_record_b(sample_session_id: str) -> KinesisRecord:
    """Sample Kinesis record from source B"""
    return KinesisRecord(
        session_id=sample_session_id,
        source=DataSourceType.SOURCE_B,
        payload={"pressure": 1013.25, "altitude": 100}
    )


@pytest.fixture
def sample_kinesis_record_c(sample_session_id: str) -> KinesisRecord:
    """Sample Kinesis record from source C"""
    return KinesisRecord(
        session_id=sample_session_id,
        source=DataSourceType.SOURCE_C,
        payload={"wind_speed": 15.5, "direction": "NW"}
    )


@pytest.fixture
def sample_session_data(
    sample_session_id: str,
    test_settings: Settings
) -> SessionData:
    """Sample session data"""
    return SessionData(
        session_id=sample_session_id,
        required_sources=test_settings.REQUIRED_SOURCES
    )


# ============================================================================
# WebSocket Mock Fixtures
# ============================================================================

@pytest.fixture
def mock_websocket() -> AsyncMock:
    """Create mock WebSocket connection"""
    mock = AsyncMock()
    mock.accept = AsyncMock()
    mock.send_text = AsyncMock()
    mock.send_json = AsyncMock()
    mock.receive_text = AsyncMock()
    mock.close = AsyncMock()
    return mock


# ============================================================================
# Integration Test Fixtures (Requires Real Redis)
# ============================================================================

@pytest.fixture
@pytest.mark.redis
async def real_redis_service(test_settings: Settings) -> AsyncGenerator[RedisService, None]:
    """
    Create real Redis service for integration tests
    Requires Redis to be running
    """
    service = RedisService(test_settings)
    
    # Check if Redis is available
    try:
        is_healthy = await service.health_check()
        if not is_healthy:
            pytest.skip("Redis is not available for integration tests")
    except Exception:
        pytest.skip("Redis is not available for integration tests")
    
    yield service
    
    # Cleanup - delete all test keys
    try:
        keys_pattern = f"{test_settings.SESSION_DATA_PREFIX}*"
        # Note: This is a simplified cleanup
        await service.close()
    except Exception:
        pass


@pytest.fixture
@pytest.mark.redis
async def real_aggregator_service(
    test_settings: Settings,
    real_redis_service: RedisService
) -> SessionAggregatorService:
    """Create session aggregator with real Redis for integration tests"""
    return SessionAggregatorService(test_settings, real_redis_service)


# ============================================================================
# Cleanup Fixtures
# ============================================================================

@pytest.fixture(autouse=True)
async def cleanup_after_test():
    """Cleanup after each test"""
    yield
    # Add any cleanup logic here
    pass


# ============================================================================
# Parametrize Helpers
# ============================================================================

# Sample payload variations for parametrized tests
SAMPLE_PAYLOADS = [
    {"type": "sensor", "value": 123},
    {"type": "event", "data": {"key": "value"}},
    {"type": "metric", "count": 42, "tags": ["test"]},
]


# Sample invalid payloads for negative testing
INVALID_PAYLOADS = [
    None,
    "",
    [],
    123,
    "not a dict",
]