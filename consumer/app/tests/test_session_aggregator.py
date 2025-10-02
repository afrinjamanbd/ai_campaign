"""
Unit Tests for Session Aggregator Service
Tests business logic in isolation using mocks
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
import json

from app.services.session_aggregator_service import SessionAggregatorService
from app.models.schemas import (
    KinesisRecord,
    SessionData,
    SessionStatus,
    DataSourceType
)


class TestSessionAggregatorService:
    """Test suite for SessionAggregatorService"""
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_process_first_source(
        self,
        session_aggregator_service: SessionAggregatorService,
        sample_kinesis_record_a: KinesisRecord,
        mock_redis_service: AsyncMock
    ):
        """Test processing first source for a session"""
        # Arrange
        mock_redis_service.get_session_data = AsyncMock(return_value=None)
        mock_redis_service.save_session_data = AsyncMock(return_value=True)
        
        # Act
        is_complete, aggregated_data = await session_aggregator_service.process_kinesis_record(
            sample_kinesis_record_a
        )
        
        # Assert
        assert is_complete is False
        assert aggregated_data is None
        assert mock_redis_service.save_session_data.called
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_process_complete_session(
        self,
        session_aggregator_service: SessionAggregatorService,
        sample_kinesis_record_c: KinesisRecord,
        sample_session_data: SessionData,
        sample_kinesis_record_a: KinesisRecord,
        sample_kinesis_record_b: KinesisRecord,
        mock_redis_service: AsyncMock
    ):
        """Test processing final source that completes session"""
        # Arrange - session already has 2 sources
        sample_session_data.sources_data = {
            DataSourceType.SOURCE_A: sample_kinesis_record_a,
            DataSourceType.SOURCE_B: sample_kinesis_record_b
        }
        
        mock_redis_service.get_session_data = AsyncMock(return_value=sample_session_data)
        mock_redis_service.save_session_data = AsyncMock(return_value=True)
        
        # Act
        is_complete, aggregated_data = await session_aggregator_service.process_kinesis_record(
            sample_kinesis_record_c
        )
        
        # Assert
        assert is_complete is True
        assert aggregated_data is not None
        assert aggregated_data.status == SessionStatus.COMPLETE
        assert len(aggregated_data.data) == 3
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_duplicate_source_updates_data(
        self,
        session_aggregator_service: SessionAggregatorService,
        sample_kinesis_record_a: KinesisRecord,
        sample_session_data: SessionData,
        mock_redis_service: AsyncMock
    ):
        """Test that duplicate source updates existing data"""
        # Arrange - session already has source A
        from app.models.schemas import SessionDataEntry
        old_entry = SessionDataEntry(
            source=DataSourceType.SOURCE_A,
            payload={"old": "data"}
        )
        sample_session_data.sources_data = {DataSourceType.SOURCE_A: old_entry}
        
        mock_redis_service.get_session_data = AsyncMock(return_value=sample_session_data)
        mock_redis_service.save_session_data = AsyncMock(return_value=True)
        
        # Act
        await session_aggregator_service.process_kinesis_record(sample_kinesis_record_a)
        
        # Assert
        save_call_args = mock_redis_service.save_session_data.call_args[0][0]
        assert save_call_args.sources_data[DataSourceType.SOURCE_A].payload == sample_kinesis_record_a.payload
        assert mock_redis_service.save_session_data.called
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_session_status(
        self,
        session_aggregator_service: SessionAggregatorService,
        sample_session_data: SessionData,
        sample_session_id: str,
        mock_redis_service: AsyncMock
    ):
        """Test retrieving session status"""
        # Arrange
        mock_redis_service.get_session_data = AsyncMock(return_value=sample_session_data)
        
        # Act
        result = await session_aggregator_service.get_session_status(sample_session_id)
        
        # Assert
        assert result is not None
        assert result.session_id == sample_session_id
        mock_redis_service.get_session_data.assert_called_once_with(sample_session_id)
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_cleanup_session(
        self,
        session_aggregator_service: SessionAggregatorService,
        sample_session_id: str,
        mock_redis_service: AsyncMock
    ):
        """Test cleaning up session data"""
        # Arrange
        mock_redis_service.delete_session_data = AsyncMock(return_value=True)
        
        # Act
        result = await session_aggregator_service.cleanup_session(sample_session_id)
        
        # Assert
        assert result is True
        mock_redis_service.delete_session_data.assert_called_once_with(sample_session_id)


class TestSessionData:
    """Test suite for SessionData model"""
    
    @pytest.mark.unit
    def test_session_data_creation(self, sample_session_id: str, test_settings):
        """Test creating new session data"""
        session = SessionData(
            session_id=sample_session_id,
            required_sources=test_settings.REQUIRED_SOURCES
        )
        
        assert session.session_id == sample_session_id
        assert session.status == SessionStatus.INCOMPLETE
        assert len(session.sources_data) == 0
        assert session.is_complete() is False
    
    @pytest.mark.unit
    def test_session_completion_detection(
        self,
        sample_session_data: SessionData,
        sample_kinesis_record_a: KinesisRecord,
        sample_kinesis_record_b: KinesisRecord,
        sample_kinesis_record_c: KinesisRecord
    ):
        """Test session completion is detected correctly"""
        from app.models.schemas import SessionDataEntry
        
        # Add all three sources
        for record in [sample_kinesis_record_a, sample_kinesis_record_b, sample_kinesis_record_c]:
            entry = SessionDataEntry(
                source=record.source,
                payload=record.payload
            )
            sample_session_data.add_source_data(entry)
        
        assert sample_session_data.is_complete()
        assert sample_session_data.status == SessionStatus.COMPLETE
        assert len(sample_session_data.get_missing_sources()) == 0
    
    @pytest.mark.unit
    def test_get_missing_sources(self, sample_session_data: SessionData):
        """Test getting list of missing sources"""
        missing = sample_session_data.get_missing_sources()
        
        assert len(missing) == 3
        assert "source_a" in missing
        assert "source_b" in missing
        assert "source_c" in missing
    
    @pytest.mark.unit
    def test_to_dict_serialization(self, sample_session_data: SessionData):
        """Test session data can be serialized to dict"""
        data_dict = sample_session_data.to_dict()
        
        assert isinstance(data_dict, dict)
        assert "session_id" in data_dict
        assert "status" in data_dict
        assert "sources_data" in data_dict
        
        # Should be JSON serializable
        json_str = json.dumps(data_dict)
        assert json_str is not None


class TestKinesisRecord:
    """Test suite for KinesisRecord validation"""
    
    @pytest.mark.unit
    def test_valid_kinesis_record(self, sample_kinesis_record_a: KinesisRecord):
        """Test creating valid Kinesis record"""
        assert sample_kinesis_record_a.session_id is not None
        assert sample_kinesis_record_a.source == DataSourceType.SOURCE_A
        assert isinstance(sample_kinesis_record_a.payload, dict)
    
    @pytest.mark.unit
    def test_invalid_session_id(self):
        """Test that empty session ID is rejected"""
        with pytest.raises(ValueError):
            KinesisRecord(
                session_id="",
                source=DataSourceType.SOURCE_A,
                payload={"test": "data"}
            )
    
    @pytest.mark.unit
    def test_invalid_source(self):
        """Test that invalid source is rejected"""
        with pytest.raises(ValueError):
            KinesisRecord(
                session_id="test-123",
                source="invalid_source",
                payload={"test": "data"}
            )
    
    @pytest.mark.unit
    def test_empty_payload(self):
        """Test that empty payload is rejected"""
        with pytest.raises(ValueError):
            KinesisRecord(
                session_id="test-123",
                source=DataSourceType.SOURCE_A,
                payload={}
            )
    
    @pytest.mark.unit
    def test_non_serializable_payload(self):
        """Test that non-JSON-serializable payload is rejected"""
        with pytest.raises(ValueError):
            KinesisRecord(
                session_id="test-123",
                source=DataSourceType.SOURCE_A,
                payload={"func": lambda x: x}  # Functions are not JSON serializable
            )