"""
Dynamic Configuration Management using Pydantic Settings
Supports environment-based configuration with validation
"""
from functools import lru_cache
from typing import List, Optional
from pydantic import Field, field_validator, ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings with Pydantic validation
    Follows Single Responsibility Principle - only handles configuration
    """
    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="allow"
    )
    
    # Application Settings
    APP_NAME: str = Field(default="Session Aggregator Service", description="Application name")
    ENVIRONMENT: str = Field(default="development", description="Environment (development/staging/production)")
    DEBUG: bool = Field(default=False, description="Debug mode")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    
    # Redis Configuration
    REDIS_HOST: str = Field(..., description="Redis host address")
    REDIS_PORT: int = Field(default=6379, description="Redis port", ge=1, le=65535)
    REDIS_DB: int = Field(default=0, description="Redis database number", ge=0, le=15)
    REDIS_PASSWORD: Optional[str] = Field(default=None, description="Redis password")
    REDIS_SSL: bool = Field(default=False, description="Use SSL for Redis connection")
    REDIS_SOCKET_TIMEOUT: int = Field(default=5, description="Redis socket timeout in seconds", ge=1)
    REDIS_SOCKET_CONNECT_TIMEOUT: int = Field(default=5, description="Redis connection timeout", ge=1)
    REDIS_MAX_CONNECTIONS: int = Field(default=50, description="Redis connection pool size", ge=1)
    REDIS_RETRY_ON_TIMEOUT: bool = Field(default=True, description="Retry on Redis timeout")
    
    # Session Configuration
    SESSION_TTL_SECONDS: int = Field(
        default=3600,
        description="Session data TTL in Redis (seconds)",
        ge=60,
        le=86400
    )
    SESSION_DATA_PREFIX: str = Field(
        default="session:",
        description="Redis key prefix for session data"
    )
    
    # Data Source Configuration
    REQUIRED_SOURCES: List[str] = Field(
        default=["source_a", "source_b", "source_c"],
        description="List of required data sources for session completion"
    )
    
    # AWS Configuration
    AWS_REGION: str = Field(default="us-east-1", description="AWS Region")
    KINESIS_STREAM_NAME: Optional[str] = Field(default=None, description="Kinesis stream name")
    
    # WebSocket Configuration
    WEBSOCKET_HEARTBEAT_INTERVAL: int = Field(
        default=30,
        description="WebSocket heartbeat interval in seconds",
        ge=10
    )
    WEBSOCKET_MAX_CONNECTIONS_PER_SESSION: int = Field(
        default=5,
        description="Maximum WebSocket connections per session",
        ge=1
    )
    
    # API Configuration
    API_V1_PREFIX: str = Field(default="/api/v1", description="API v1 route prefix")
    CORS_ORIGINS: List[str] = Field(
        default=["*"],
        description="CORS allowed origins"
    )
    
    # Performance Configuration
    MAX_PAYLOAD_SIZE_MB: int = Field(
        default=10,
        description="Maximum payload size in MB",
        ge=1,
        le=100
    )
    REQUEST_TIMEOUT_SECONDS: int = Field(
        default=30,
        description="Request timeout in seconds",
        ge=5
    )
    
    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment value"""
        allowed = ["development", "staging", "production"]
        if v.lower() not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of: {', '.join(allowed)}")
        return v.lower()
    
    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level"""
        allowed = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of: {', '.join(allowed)}")
        return v.upper()
    
    @field_validator("REQUIRED_SOURCES")
    @classmethod
    def validate_sources(cls, v: List[str]) -> List[str]:
        """Validate that sources list is not empty and contains unique values"""
        if not v:
            raise ValueError("REQUIRED_SOURCES cannot be empty")
        if len(v) != len(set(v)):
            raise ValueError("REQUIRED_SOURCES must contain unique values")
        return v
    
    def get_redis_url(self) -> str:
        """Generate Redis connection URL"""
        protocol = "rediss" if self.REDIS_SSL else "redis"
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"{protocol}://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
    
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.ENVIRONMENT == "production"
    
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.ENVIRONMENT == "development"


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance
    Uses LRU cache to ensure singleton pattern
    """
    return Settings()


# Configuration for different environments
class DevelopmentSettings(Settings):
    """Development-specific settings"""
    model_config = ConfigDict(env_prefix="DEV_")
    DEBUG: bool = True
    LOG_LEVEL: str = "DEBUG"


class ProductionSettings(Settings):
    """Production-specific settings"""
    model_config = ConfigDict(env_prefix="PROD_")
    DEBUG: bool = False
    LOG_LEVEL: str = "WARNING"
    REDIS_SSL: bool = True