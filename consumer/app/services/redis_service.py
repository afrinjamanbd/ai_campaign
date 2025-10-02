"""
Redis Service - Handles all Redis operations
Follows Single Responsibility Principle
Implements Repository Pattern for data access
"""
from typing import Optional, Dict, Any
import json
import logging
from datetime import timedelta

import redis.asyncio as redis
from redis.asyncio.connection import ConnectionPool
from redis.exceptions import RedisError, ConnectionError, TimeoutError

from app.core.config import Settings
from app.models.schemas import SessionData, SessionDataEntry


logger = logging.getLogger(__name__)


class RedisConnectionError(Exception):
    """Custom exception for Redis connection errors"""
    pass


class RedisOperationError(Exception):
    """Custom exception for Redis operation errors"""
    pass


class IRedisRepository:
    """
    Interface for Redis operations (Interface Segregation Principle)
    """
    async def get(self, key: str) -> Optional[str]:
        raise NotImplementedError
    
    async def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        raise NotImplementedError
    
    async def delete(self, key: str) -> bool:
        raise NotImplementedError
    
    async def exists(self, key: str) -> bool:
        raise NotImplementedError
    
    async def health_check(self) -> bool:
        raise NotImplementedError


class RedisService(IRedisRepository):
    """
    Redis service implementation with connection pooling and error handling
    Follows Dependency Inversion Principle - depends on Settings abstraction
    """
    
    def __init__(self, settings: Settings):
        """
        Initialize Redis service with settings
        
        Args:
            settings: Application settings instance
        """
        self.settings = settings
        self._pool: Optional[ConnectionPool] = None
        self._client: Optional[redis.Redis] = None
        self._initialize_connection()
    
    def _initialize_connection(self) -> None:
        """Initialize Redis connection pool"""
        try:
            self._pool = ConnectionPool(
                host=self.settings.REDIS_HOST,
                port=self.settings.REDIS_PORT,
                db=self.settings.REDIS_DB,
                password=self.settings.REDIS_PASSWORD,
                max_connections=self.settings.REDIS_MAX_CONNECTIONS,
                socket_timeout=self.settings.REDIS_SOCKET_TIMEOUT,
                socket_connect_timeout=self.settings.REDIS_SOCKET_CONNECT_TIMEOUT,
                retry_on_timeout=self.settings.REDIS_RETRY_ON_TIMEOUT,
                decode_responses=True,
                ssl=self.settings.REDIS_SSL
            )
            
            self._client = redis.Redis(connection_pool=self._pool)
            logger.info(f"Redis connection pool initialized: {self.settings.REDIS_HOST}:{self.settings.REDIS_PORT}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Redis connection: {str(e)}")
            raise RedisConnectionError(f"Redis initialization failed: {str(e)}")
    
    async def get(self, key: str) -> Optional[str]:
        """
        Get value from Redis
        
        Args:
            key: Redis key
            
        Returns:
            Value as string or None if not found
            
        Raises:
            RedisOperationError: If operation fails
        """
        try:
            value = await self._client.get(key)
            return value
        except (RedisError, ConnectionError, TimeoutError) as e:
            logger.error(f"Redis GET operation failed for key '{key}': {str(e)}")
            raise RedisOperationError(f"Failed to get key '{key}': {str(e)}")
    
    async def set(
        self,
        key: str,
        value: str,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Set value in Redis with optional TTL
        
        Args:
            key: Redis key
            value: Value to store
            ttl: Time to live in seconds
            
        Returns:
            True if successful
            
        Raises:
            RedisOperationError: If operation fails
        """
        try:
            if ttl:
                result = await self._client.setex(
                    key,
                    timedelta(seconds=ttl),
                    value
                )
            else:
                result = await self._client.set(key, value)
            
            return bool(result)
            
        except (RedisError, ConnectionError, TimeoutError) as e:
            logger.error(f"Redis SET operation failed for key '{key}': {str(e)}")
            raise RedisOperationError(f"Failed to set key '{key}': {str(e)}")
    
    async def delete(self, key: str) -> bool:
        """
        Delete key from Redis
        
        Args:
            key: Redis key to delete
            
        Returns:
            True if key was deleted
            
        Raises:
            RedisOperationError: If operation fails
        """
        try:
            result = await self._client.delete(key)
            return bool(result)
        except (RedisError, ConnectionError, TimeoutError) as e:
            logger.error(f"Redis DELETE operation failed for key '{key}': {str(e)}")
            raise RedisOperationError(f"Failed to delete key '{key}': {str(e)}")
    
    async def exists(self, key: str) -> bool:
        """
        Check if key exists in Redis
        
        Args:
            key: Redis key
            
        Returns:
            True if key exists
            
        Raises:
            RedisOperationError: If operation fails
        """
        try:
            result = await self._client.exists(key)
            return bool(result)
        except (RedisError, ConnectionError, TimeoutError) as e:
            logger.error(f"Redis EXISTS operation failed for key '{key}': {str(e)}")
            raise RedisOperationError(f"Failed to check existence of key '{key}': {str(e)}")
    
    async def get_ttl(self, key: str) -> int:
        """
        Get TTL for a key
        
        Args:
            key: Redis key
            
        Returns:
            TTL in seconds, -1 if no TTL, -2 if key doesn't exist
        """
        try:
            return await self._client.ttl(key)
        except (RedisError, ConnectionError, TimeoutError) as e:
            logger.error(f"Redis TTL operation failed for key '{key}': {str(e)}")
            raise RedisOperationError(f"Failed to get TTL for key '{key}': {str(e)}")
    
    async def health_check(self) -> bool:
        """
        Perform health check on Redis connection
        
        Returns:
            True if Redis is accessible
        """
        try:
            await self._client.ping()
            return True
        except Exception as e:
            logger.error(f"Redis health check failed: {str(e)}")
            return False
    
    def _build_session_key(self, session_id: str) -> str:
        """
        Build Redis key for session data
        
        Args:
            session_id: Session identifier
            
        Returns:
            Formatted Redis key
        """
        return f"{self.settings.SESSION_DATA_PREFIX}{session_id}"
    
    async def get_session_data(self, session_id: str) -> Optional[SessionData]:
        """
        Get session data from Redis
        
        Args:
            session_id: Session identifier
            
        Returns:
            SessionData object or None if not found
        """
        try:
            key = self._build_session_key(session_id)
            data_str = await self.get(key)
            
            if not data_str:
                return None
            
            data_dict = json.loads(data_str)
            return SessionData(**data_dict)
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse session data for '{session_id}': {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Failed to get session data for '{session_id}': {str(e)}")
            raise
    
    async def save_session_data(self, session_data: SessionData) -> bool:
        """
        Save session data to Redis
        
        Args:
            session_data: SessionData object to save
            
        Returns:
            True if successful
        """
        try:
            key = self._build_session_key(session_data.session_id)
            data_str = json.dumps(session_data.to_dict())
            
            return await self.set(
                key,
                data_str,
                ttl=self.settings.SESSION_TTL_SECONDS
            )
  
        except Exception as e:
            logger.error(f"Failed to save session data for '{session_data.session_id}': {str(e)}")
            raise RedisOperationError(f"Failed to save session data: {str(e)}")

    async def delete_session_data(self, session_id: str) -> bool:
        """
        Delete session data from Redis

        Args:
            session_id: Session identifier

        Returns:
            True if deleted
        """
        try:
            key = self._build_session_key(session_id)
            return await self.delete(key)
        except Exception as e:
            logger.error(f"Failed to delete session data for '{session_id}': {str(e)}")
            raise RedisOperationError(f"Failed to delete session data: {str(e)}")

    async def close(self) -> None:
        """Close Redis connection pool"""
        try:
            if self._client:
                await self._client.close()
            if self._pool:
                await self._pool.disconnect()
            logger.info("Redis connection closed")
        except Exception as e:
            logger.error(f"Error closing Redis connection: {str(e)}")

    def __del__(self):
        """Cleanup on garbage collection"""
        # Note: Async cleanup in __del__ is not recommended
        # Use explicit close() or context manager instead
        pass
