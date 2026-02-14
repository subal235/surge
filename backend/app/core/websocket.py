"""
WebSocket connection manager for real-time communication
"""
from typing import List, Dict
from fastapi import WebSocket
from uuid import UUID
import json
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections"""

    def __init__(self):
        # Active robot connections (run_id -> WebSocket)
        self.robot_connections: Dict[str, WebSocket] = {}

        # Active dashboard connections
        self.dashboard_connections: List[WebSocket] = []

    async def connect_robot(self, websocket: WebSocket, run_id: str):
        """Connect a robot"""
        await websocket.accept()
        self.robot_connections[run_id] = websocket
        logger.info(f"Robot connected for run {run_id}")

    async def connect_dashboard(self, websocket: WebSocket):
        """Connect a dashboard client"""
        await websocket.accept()
        self.dashboard_connections.append(websocket)
        logger.info(f"Dashboard connected. Total: {len(self.dashboard_connections)}")

    def disconnect_robot(self, run_id: str):
        """Disconnect a robot"""
        if run_id in self.robot_connections:
            del self.robot_connections[run_id]
            logger.info(f"Robot disconnected for run {run_id}")

    def disconnect_dashboard(self, websocket: WebSocket):
        """Disconnect a dashboard client"""
        if websocket in self.dashboard_connections:
            self.dashboard_connections.remove(websocket)
            logger.info(f"Dashboard disconnected. Total: {len(self.dashboard_connections)}")

    async def send_to_robot(self, run_id: str, message: dict):
        """Send message to a specific robot"""
        if run_id in self.robot_connections:
            try:
                await self.robot_connections[run_id].send_json(message)
            except Exception as e:
                logger.error(f"Error sending to robot {run_id}: {e}")
                self.disconnect_robot(run_id)

    async def broadcast_to_dashboards(self, message: dict):
        """Broadcast message to all connected dashboards"""
        disconnected = []

        for connection in self.dashboard_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to dashboard: {e}")
                disconnected.append(connection)

        # Clean up disconnected clients
        for connection in disconnected:
            self.disconnect_dashboard(connection)

    async def broadcast_telemetry(self, run_id: UUID, telemetry: dict):
        """Broadcast telemetry update to all dashboards"""
        message = {
            "type": "telemetry",
            "run_id": str(run_id),
            "payload": telemetry
        }
        await self.broadcast_to_dashboards(message)

    async def broadcast_event(self, run_id: UUID, event: dict):
        """Broadcast event to all dashboards"""
        message = {
            "type": "event",
            "run_id": str(run_id),
            "payload": event
        }
        await self.broadcast_to_dashboards(message)

    async def broadcast_score_update(self, run_id: UUID, score: dict):
        """Broadcast score update to all dashboards"""
        message = {
            "type": "score_update",
            "run_id": str(run_id),
            "payload": score
        }
        await self.broadcast_to_dashboards(message)

    async def broadcast_status_change(self, run_id: UUID, status: str, details: dict = None):
        """Broadcast status change to all dashboards"""
        message = {
            "type": "status",
            "run_id": str(run_id),
            "payload": {
                "status": status,
                **(details or {})
            }
        }
        await self.broadcast_to_dashboards(message)


# Global connection manager instance
manager = ConnectionManager()
