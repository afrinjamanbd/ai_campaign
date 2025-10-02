"""
WebSocket Connection Manager
Manages WebSocket connections and message broadcasting
Follows Single Responsibility Principle
"""
from typing import Dict, Set
import logging
from fastapi import WebSocket
import json

from app.models.schemas import AggregatedSessionResponse


logger = logging.getLogger(__name__)


class WebSocketConnectionManager:
    """
    Manages WebSocket connections for real-time updates
    Implements connection pooling per session
    """
    
    def __init__(self):
        """Initialize connection manager"""
        # Dictionary: session_id -> set of WebSocket connections
        self._active_connections: Dict[str, Set[WebSocket]] = {}
        self._max_connections_per_session = 5
    
    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        """
        Accept and register a new WebSocket connection
        
        Args:
            session_id: Session identifier
            websocket: WebSocket connection
        """
        await websocket.accept()
        
        if session_id not in self._active_connections:
            self._active_connections[session_id] = set()
        
        # Limit connections per session
        if len(self._active_connections[session_id]) >= self._max_connections_per_session:
            logger.warning(
                f"Max connections reached for session '{session_id}'. "
                f"Closing oldest connection."
            )
            # Close the oldest connection
            old_connection = self._active_connections[session_id].pop()
            try:
                await old_connection.close()
            except Exception as e:
                logger.error(f"Error closing old connection: {str(e)}")
        
        self._active_connections[session_id].add(websocket)
        logger.info(
            f"WebSocket connected for session '{session_id}'. "
            f"Total connections: {len(self._active_connections[session_id])}"
        )
    
    def disconnect(self, session_id: str, websocket: WebSocket = None) -> None:
        """
        Remove a WebSocket connection
        
        Args:
            session_id: Session identifier
            websocket: Specific WebSocket to disconnect (optional)
        """
        if session_id in self._active_connections:
            if websocket:
                self._active_connections[session_id].discard(websocket)
            
            # Clean up empty session entries
            if not self._active_connections[session_id]:
                del self._active_connections[session_id]
                logger.info(f"All WebSocket connections closed for session '{session_id}'")
            else:
                logger.info(
                    f"WebSocket disconnected for session '{session_id}'. "
                    f"Remaining connections: {len(self._active_connections[session_id])}"
                )
    
    async def send_to_session(
        self,
        session_id: str,
        message: AggregatedSessionResponse
    ) -> int:
        """
        Send message to all connections for a specific session
        
        Args:
            session_id: Session identifier
            message: Aggregated response to send
            
        Returns:
            Number of successful transmissions
        """
        if session_id not in self._active_connections:
            logger.warning(f"No active connections for session '{session_id}'")
            return 0
        
        connections = self._active_connections[session_id].copy()
        successful_sends = 0
        failed_connections = []
        
        message_json = message.to_json()
        
        for connection in connections:
            try:
                await connection.send_text(message_json)
                successful_sends += 1
                logger.debug(f"Message sent to connection for session '{session_id}'")
                
            except Exception as e:
                logger.error(
                    f"Error sending message to session '{session_id}': {str(e)}"
                )
                failed_connections.append(connection)
        
        # Remove failed connections
        for failed_conn in failed_connections:
            self.disconnect(session_id, failed_conn)
        
        logger.info(
            f"Message sent to {successful_sends}/{len(connections)} "
            f"connections for session '{session_id}'"
        )
        
        return successful_sends
    
    async def broadcast_to_all(self, message: dict) -> int:
        """
        Broadcast message to all active connections
        
        Args:
            message: Message to broadcast
            
        Returns:
            Total number of successful transmissions
        """
        total_sent = 0
        message_json = json.dumps(message)
        
        for session_id in list(self._active_connections.keys()):
            connections = self._active_connections[session_id].copy()
            
            for connection in connections:
                try:
                    await connection.send_text(message_json)
                    total_sent += 1
                except Exception as e:
                    logger.error(f"Error broadcasting to session '{session_id}': {str(e)}")
                    self.disconnect(session_id, connection)
        
        logger.info(f"Broadcast sent to {total_sent} connections")
        return total_sent
    
    def get_active_sessions(self) -> list:
        """Get list of all active session IDs"""
        return list(self._active_connections.keys())
    
    def get_connection_count(self, session_id: str = None) -> int:
        """
        Get number of active connections
        
        Args:
            session_id: Specific session (optional)
            
        Returns:
            Connection count
        """
        if session_id:
            return len(self._active_connections.get(session_id, set()))
        return sum(len(conns) for conns in self._active_connections.values())
    
    async def disconnect_all(self) -> None:
        """Disconnect all active WebSocket connections"""
        logger.info("Disconnecting all WebSocket connections")
        
        for session_id in list(self._active_connections.keys()):
            connections = self._active_connections[session_id].copy()
            
            for connection in connections:
                try:
                    await connection.close()
                except Exception as e:
                    logger.error(f"Error closing connection for session '{session_id}': {str(e)}")
        
        self._active_connections.clear()
        logger.info("All WebSocket connections closed")


# Singleton instance
websocket_manager = WebSocketConnectionManager()
