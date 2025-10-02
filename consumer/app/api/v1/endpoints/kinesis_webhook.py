"""
Kinesis Webhook API Endpoints
Handles incoming Kinesis stream data
"""
from fastapi import APIRouter, HTTPException, Depends, status
from typing import Dict, Any, List
import logging
import base64
import json

from app.core.config import get_settings, Settings
from app.models.schemas import (
    KinesisRecord,
    KinesisWebhookRequest,
    ErrorResponse
)
from app.services.redis_service import RedisService
from app.services.session_aggregator_service import SessionAggregatorService
from app.api.v1.websocket import websocket_manager


logger = logging.getLogger(__name__)
router = APIRouter()


def get_redis_service(settings: Settings = Depends(get_settings)) -> RedisService:
    """Dependency injection for Redis service"""
    return RedisService(settings)


def get_aggregator_service(
    settings: Settings = Depends(get_settings),
    redis_service: RedisService = Depends(get_redis_service)
) -> SessionAggregatorService:
    """Dependency injection for Session Aggregator service"""
    return SessionAggregatorService(settings, redis_service)


@router.post(
    "/kinesis-webhook",
    status_code=status.HTTP_200_OK,
    response_model=Dict[str, Any],
    responses={
        400: {"model": ErrorResponse, "description": "Bad Request"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"}
    }
)
async def kinesis_webhook(
    request: KinesisWebhookRequest,
    aggregator_service: SessionAggregatorService = Depends(get_aggregator_service)
) -> Dict[str, Any]:
    """
    Webhook endpoint for Kinesis stream data
    
    Processes incoming records, stores them in Redis, and triggers
    WebSocket notifications when all sources are received
    
    Args:
        request: Kinesis webhook request with records
        aggregator_service: Session aggregator service instance
        
    Returns:
        Processing status response
    """
    logger.info(f"Received Kinesis webhook with {len(request.Records)} records")
    
    processed_count = 0
    completed_sessions = []
    errors = []
    
    try:
        for idx, record_data in enumerate(request.Records):
            try:
                # Parse Kinesis record
                kinesis_record = await _parse_kinesis_record(record_data)
                
                # Process the record
                is_complete, aggregated_data = await aggregator_service.process_kinesis_record(
                    kinesis_record
                )
                
                processed_count += 1
                
                # If session is complete, send to WebSocket
                if is_complete and aggregated_data:
                    await _send_to_websocket(
                        kinesis_record.session_id,
                        aggregated_data
                    )
                    completed_sessions.append(kinesis_record.session_id)
                    
                    # Optional: Cleanup session data after successful transmission
                    # await aggregator_service.cleanup_session(kinesis_record.session_id)
                
            except Exception as e:
                error_msg = f"Error processing record {idx}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                errors.append(error_msg)
        
        # Prepare response
        response = {
            "status": "success" if not errors else "partial_success",
            "processed_records": processed_count,
            "total_records": len(request.Records),
            "completed_sessions": completed_sessions,
            "errors": errors if errors else None
        }
        
        logger.info(
            f"Webhook processing complete: {processed_count}/{len(request.Records)} records, "
            f"{len(completed_sessions)} sessions completed"
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Fatal error processing webhook: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing webhook: {str(e)}"
        )


async def _parse_kinesis_record(record_data: Dict[str, Any]) -> KinesisRecord:
    """
    Parse and validate Kinesis record data
    
    Args:
        record_data: Raw Kinesis record
        
    Returns:
        Validated KinesisRecord object
        
    Raises:
        ValueError: If record format is invalid
    """
    try:
        # Extract Kinesis data
        kinesis = record_data.get("kinesis", {})
        data_b64 = kinesis.get("data", "")
        
        if not data_b64:
            raise ValueError("Missing 'data' field in Kinesis record")
        
        # Decode base64 data
        data_json = base64.b64decode(data_b64).decode("utf-8")
        data = json.loads(data_json)
        
        # Validate required fields
        if "session_id" not in data:
            raise ValueError("Missing 'session_id' in record data")
        if "source" not in data:
            raise ValueError("Missing 'source' in record data")
        if "payload" not in data:
            raise ValueError("Missing 'payload' in record data")
        
        # Create and validate KinesisRecord
        kinesis_record = KinesisRecord(
            session_id=data["session_id"],
            source=data["source"],
            payload=data["payload"],
            metadata=data.get("metadata")
        )
        
        return kinesis_record
        
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in Kinesis record: {str(e)}")
    except Exception as e:
        raise ValueError(f"Failed to parse Kinesis record: {str(e)}")


async def _send_to_websocket(session_id: str, aggregated_data: Any) -> None:
    """
    Send aggregated data to WebSocket connections
    
    Args:
        session_id: Session identifier
        aggregated_data: Aggregated session response
    """
    try:
        sent_count = await websocket_manager.send_to_session(
            session_id,
            aggregated_data
        )
        
        if sent_count == 0:
            logger.warning(
                f"No active WebSocket connections for session '{session_id}'. "
                "Data aggregated but not delivered."
            )
        else:
            logger.info(
                f"Successfully sent aggregated data to {sent_count} "
                f"WebSocket connection(s) for session '{session_id}'"
            )
            
    except Exception as e:
        logger.error(
            f"Error sending data to WebSocket for session '{session_id}': {str(e)}",
            exc_info=True
        )
        # Don't raise - WebSocket delivery failure shouldn't fail the webhook


@router.get(
    "/session/{session_id}/status",
    status_code=status.HTTP_200_OK,
    response_model=Dict[str, Any]
)
async def get_session_status(
    session_id: str,
    aggregator_service: SessionAggregatorService = Depends(get_aggregator_service)
) -> Dict[str, Any]:
    """
    Get current status of a session
    
    Args:
        session_id: Session identifier
        aggregator_service: Session aggregator service
        
    Returns:
        Session status information
    """
    try:
        session_data = await aggregator_service.get_session_status(session_id)
        
        if not session_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session '{session_id}' not found"
            )
        
        return {
            "session_id": session_data.session_id,
            "status": session_data.status,
            "sources_received": list(session_data.sources_data.keys()),
            "missing_sources": session_data.get_missing_sources(),
            "created_at": session_data.created_at.isoformat(),
            "updated_at": session_data.updated_at.isoformat(),
            "is_complete": session_data.is_complete()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving session status: {str(e)}"
        )


@router.get(
    "/websocket-stats",
    status_code=status.HTTP_200_OK,
    response_model=Dict[str, Any]
)
async def websocket_statistics() -> Dict[str, Any]:
    """
    Get WebSocket connection statistics
    
    Returns:
        WebSocket connection stats
    """
    return {
        "active_sessions": websocket_manager.get_active_sessions(),
        "total_connections": websocket_manager.get_connection_count(),
        "sessions_count": len(websocket_manager.get_active_sessions())
    }
