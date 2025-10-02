from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
import logging

from app.core.config import get_settings
from app.core.logging_config import setup_logging
from app.api.v1.endpoints import kinesis_webhook
from app.api.v1.websocket import websocket_manager
from app.services.redis_service import RedisService
# from app.services.session_aggregator_service import SessionAggregatorService


# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Session Aggregator Service",
    description="Aggregates data from multiple Kinesis sources and pushes to WebSocket",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize settings
settings = get_settings()


# Health check endpoint
@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint for ALB/ECS"""
    try:
        redis_service = RedisService(settings)
        is_redis_healthy = await redis_service.health_check()

        return {
            "status": "healthy" if is_redis_healthy else "degraded",
            "redis": "connected" if is_redis_healthy else "disconnected",
            "version": "1.0.0"
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=503, detail="Service unhealthy")

app.include_router(
    kinesis_webhook.router,
    prefix="/api/v1",
    tags=["kinesis"]
)


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time session data updates
    """
    await websocket_manager.connect(session_id, websocket)

    try:
        while True:
            # Keep connection alive and handle incoming messages if needed
            data = await websocket.receive_text()
            logger.info(f"Received message from session {session_id}: {data}")

    except WebSocketDisconnect:
        websocket_manager.disconnect(session_id)
        logger.info(f"WebSocket disconnected for session: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {str(e)}")
        websocket_manager.disconnect(session_id)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting Session Aggregator Service")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Redis Host: {settings.REDIS_HOST}")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Session Aggregator Service")
    # Close all WebSocket connections
    await websocket_manager.disconnect_all()

# AWS Lambda handler
handler = Mangum(app, lifespan="off")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
