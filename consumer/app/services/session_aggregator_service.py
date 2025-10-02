"""
Session Aggregator Service - Business Logic Layer
Follows Single Responsibility and Open/Closed Principles
Orchestrates data aggregation from multiple sources
"""
from typing import Optional, Tuple
import logging
from datetime import datetime

from app.core.config import Settings
from app.models.schemas import (
    KinesisRecord,
    SessionData,
    SessionDataEntry,
    SessionStatus,
    AggregatedSessionResponse
)
from app.services.redis_service import RedisService


logger = logging.getLogger(__name__)


class SessionAggregatorService:
    """
    Service for aggregating session data from multiple sources
    Implements business logic for data collection and completion detection
    """
    
    def __init__(self, settings: Settings, redis_service: RedisService):
        """
        Initialize aggregator service
        
        Args:
            settings: Application settings
            redis_service: Redis service instance
        """
        self.settings = settings
        self.redis_service = redis_service
    
    async def process_kinesis_record(
        self,
        record: KinesisRecord
    ) -> Tuple[bool, Optional[AggregatedSessionResponse]]:
        """
        Process incoming Kinesis record and determine if session is complete
        
        Args:
            record: Validated Kinesis record
            
        Returns:
            Tuple of (is_complete, aggregated_response)
            - is_complete: True if all sources received
            - aggregated_response: Complete data if session is complete, None otherwise
        """
        try:
            logger.info(
                f"Processing record for session '{record.session_id}' "
                f"from source '{record.source}'"
            )
            
            # Get existing session data or create new
            session_data = await self._get_or_create_session(record.session_id)
            
            # Check if this source was already received (idempotency)
            if record.source in session_data.sources_data:
                logger.warning(
                    f"Duplicate data for session '{record.session_id}' "
                    f"from source '{record.source}' - updating"
                )
            
            # Add new source data
            source_entry = SessionDataEntry(
                source=record.source,
                payload=record.payload,
                received_at=record.timestamp
            )
            session_data.add_source_data(source_entry)
            
            # Save updated session data
            await self.redis_service.save_session_data(session_data)
            
            logger.info(
                f"Session '{record.session_id}': received {len(session_data.sources_data)}/"
                f"{len(self.settings.REQUIRED_SOURCES)} sources"
            )
            
            # Check if session is complete
            if session_data.is_complete():
                logger.info(f"Session '{record.session_id}' is COMPLETE - aggregating data")
                aggregated_response = await self._aggregate_session_data(session_data)
                return True, aggregated_response
            else:
                logger.info(
                    f"Session '{record.session_id}' is INCOMPLETE. "
                    f"Missing sources: {session_data.get_missing_sources()}"
                )
                return False, None
                
        except Exception as e:
            logger.error(
                f"Error processing record for session '{record.session_id}': {str(e)}",
                exc_info=True
            )
            raise
    
    async def _get_or_create_session(self, session_id: str) -> SessionData:
        """
        Get existing session data or create new session
        
        Args:
            session_id: Session identifier
            
        Returns:
            SessionData object
        """
        session_data = await self.redis_service.get_session_data(session_id)
        
        if session_data is None:
            logger.info(f"Creating new session: '{session_id}'")
            session_data = SessionData(
                session_id=session_id,
                required_sources=self.settings.REQUIRED_SOURCES,
                status=SessionStatus.INCOMPLETE
            )
        else:
            logger.info(f"Found existing session: '{session_id}'")
        
        return session_data
    
    async def _aggregate_session_data(
        self,
        session_data: SessionData
    ) -> AggregatedSessionResponse:
        """
        Aggregate data from all sources into final response
        
        Args:
            session_data: Complete session data
            
        Returns:
            Aggregated response ready for WebSocket transmission
        """
        logger.info(f"Aggregating data for session '{session_data.session_id}'")
        
        # Create aggregated response
        aggregated_response = AggregatedSessionResponse.from_session_data(session_data)
        
        # Log aggregation details
        logger.info(
            f"Aggregated session '{session_data.session_id}': "
            f"{aggregated_response.sources_count} sources, "
            f"status: {aggregated_response.status}"
        )
        
        return aggregated_response
    
    async def get_session_status(self, session_id: str) -> Optional[SessionData]:
        """
        Get current status of a session
        
        Args:
            session_id: Session identifier
            
        Returns:
            SessionData or None if not found
        """
        try:
            return await self.redis_service.get_session_data(session_id)
        except Exception as e:
            logger.error(f"Error getting session status for '{session_id}': {str(e)}")
            raise
    
    async def cleanup_session(self, session_id: str) -> bool:
        """
        Clean up session data after successful transmission
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if deleted successfully
        """
        try:
            logger.info(f"Cleaning up session '{session_id}'")
            return await self.redis_service.delete_session_data(session_id)
        except Exception as e:
            logger.error(f"Error cleaning up session '{session_id}': {str(e)}")
            return False