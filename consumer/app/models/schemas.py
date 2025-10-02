"""
Pydantic Models and Schemas
Provides strict type validation and JSON schema generation
Follows Interface Segregation Principle
"""
from datetime import datetime
from typing import Dict, Any, Optional, List
from enum import Enum
from pydantic import BaseModel, Field, field_validator, ConfigDict
import json


class DataSourceType(str, Enum):
    """Enum for data source types"""
    SOURCE_A = "source_a"
    SOURCE_B = "source_b"
    SOURCE_C = "source_c"


class SessionStatus(str, Enum):
    """Enum for session status"""
    INCOMPLETE = "incomplete"
    COMPLETE = "complete"
    EXPIRED = "expired"


class BaseSchema(BaseModel):
    """
    Base schema with common configuration
    """
    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
        json_encoders={datetime: lambda v: v.isoformat()},
        str_strip_whitespace=True,
        validate_assignment=True
    )


class KinesisRecord(BaseSchema):
    """
    Kinesis stream record schema
    Validates incoming data from Kinesis
    """
    session_id: str = Field(
        ...,
        description="Unique session identifier",
        min_length=1,
        max_length=255
    )
    source: DataSourceType = Field(
        ...,
        description="Data source identifier"
    )
    payload: Dict[str, Any] = Field(
        ...,
        description="Data payload from source"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Record timestamp"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional metadata"
    )
    
    @field_validator("payload")
    @classmethod
    def validate_payload(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure payload is valid JSON-serializable dict"""
        if not v:
            raise ValueError("Payload cannot be empty")
        try:
            json.dumps(v)
        except (TypeError, ValueError) as e:
            raise ValueError(f"Payload must be JSON-serializable: {str(e)}")
        return v
    
    @field_validator("session_id")
    @classmethod
    def validate_session_id(cls, v: str) -> str:
        """Validate session ID format"""
        if not v or not v.strip():
            raise ValueError("Session ID cannot be empty or whitespace")
        return v.strip()


class KinesisWebhookRequest(BaseSchema):
    """
    Request schema for Kinesis webhook endpoint
    """
    Records: List[Dict[str, Any]] = Field(
        ...,
        description="List of Kinesis records",
        min_length=1
    )
    
    @field_validator("Records")
    @classmethod
    def validate_records(cls, v: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate that Records list is not empty"""
        if not v:
            raise ValueError("Records list cannot be empty")
        return v


class SessionDataEntry(BaseSchema):
    """
    Individual source data entry stored in Redis
    """
    source: DataSourceType = Field(..., description="Data source")
    payload: Dict[str, Any] = Field(..., description="Source data payload")
    received_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when data was received"
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Redis storage"""
        return self.model_dump(mode="json")


class SessionData(BaseSchema):
    """
    Complete session data structure stored in Redis
    """
    session_id: str = Field(..., description="Session identifier")
    sources_data: Dict[str, SessionDataEntry] = Field(
        default_factory=dict,
        description="Data from each source"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Session creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Last update timestamp"
    )
    status: SessionStatus = Field(
        default=SessionStatus.INCOMPLETE,
        description="Session completion status"
    )
    required_sources: List[str] = Field(
        ...,
        description="List of required sources for completion"
    )
    
    def add_source_data(self, entry: SessionDataEntry) -> None:
        """Add or update data from a source"""
        self.sources_data[entry.source] = entry
        self.updated_at = datetime.utcnow()
        self._update_status()
    
    def _update_status(self) -> None:
        """Update session status based on received sources"""
        received_sources = set(self.sources_data.keys())
        required_sources = set(self.required_sources)
        
        if received_sources >= required_sources:
            self.status = SessionStatus.COMPLETE
        else:
            self.status = SessionStatus.INCOMPLETE
    
    def is_complete(self) -> bool:
        """Check if all required sources have been received"""
        return self.status == SessionStatus.COMPLETE
    
    def get_missing_sources(self) -> List[str]:
        """Get list of missing sources"""
        received = set(self.sources_data.keys())
        required = set(self.required_sources)
        return list(required - received)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Redis storage"""
        return self.model_dump(mode="json")


class AggregatedSessionResponse(BaseSchema):
    """
    Final aggregated response sent to WebSocket
    """
    session_id: str = Field(..., description="Session identifier")
    status: SessionStatus = Field(..., description="Session status")
    data: Dict[str, Dict[str, Any]] = Field(
        ...,
        description="Aggregated data from all sources"
    )
    completed_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Completion timestamp"
    )
    sources_count: int = Field(..., description="Number of sources received", ge=0)
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )
    
    @classmethod
    def from_session_data(cls, session_data: SessionData) -> "AggregatedSessionResponse":
        """Create aggregated response from session data"""
        aggregated_data = {
            source: entry.payload
            for source, entry in session_data.sources_data.items()
        }
        
        return cls(
            session_id=session_data.session_id,
            status=session_data.status,
            data=aggregated_data,
            completed_at=datetime.utcnow(),
            sources_count=len(session_data.sources_data),
            metadata={
                "created_at": session_data.created_at.isoformat(),
                "updated_at": session_data.updated_at.isoformat(),
                "missing_sources": session_data.get_missing_sources()
            }
        )
    
    def to_json(self) -> str:
        """Convert to JSON string for WebSocket transmission"""
        return self.model_dump_json(indent=2)


class WebSocketMessage(BaseSchema):
    """
    WebSocket message schema
    """
    type: str = Field(..., description="Message type")
    session_id: str = Field(..., description="Session identifier")
    data: Dict[str, Any] = Field(..., description="Message data")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Message timestamp"
    )


class HealthCheckResponse(BaseSchema):
    """Health check response schema"""
    status: str = Field(..., description="Service status")
    redis: str = Field(..., description="Redis connection status")
    version: str = Field(..., description="Service version")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Health check timestamp"
    )


class ErrorResponse(BaseSchema):
    """Error response schema"""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    session_id: Optional[str] = Field(None, description="Related session ID")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Error timestamp"
    )