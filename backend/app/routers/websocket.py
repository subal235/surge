"""
WebSocket routes for real-time communication
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
from uuid import UUID
import logging
import json
from datetime import datetime

from app.core.websocket import manager
from app.core.database import get_db
from app.models import Run, Telemetry
from app.schemas.run import TelemetryCreate

router = APIRouter(tags=["websocket"])
logger = logging.getLogger(__name__)


@router.websocket("/ws/robot/{run_id}")
async def robot_websocket(websocket: WebSocket, run_id: str):
    """
    WebSocket endpoint for robot telemetry streaming

    Robot sends:
    {
        "type": "telemetry",
        "data": {
            "robot_id": "robot_001",
            "position": {"x": 10.5, "y": 3.2, "z": 0},
            "sensors": {...},
            "decision": "navigate_to_shelf",
            "confidence": 0.92
        }
    }

    Server sends:
    {
        "command": "inject_sensor_noise",
        "parameters": {...}
    }
    """
    await manager.connect_robot(websocket, run_id)

    try:
        while True:
            # Receive data from robot
            data = await websocket.receive_json()

            # Handle different message types
            if data.get("type") == "telemetry":
                # Store telemetry in database
                # Note: In production, you'd use a proper DB session here
                # For now, we'll just broadcast it
                await manager.broadcast_telemetry(
                    UUID(run_id),
                    data.get("data", {})
                )

            elif data.get("type") == "status":
                # Robot status update
                await manager.broadcast_status_change(
                    UUID(run_id),
                    data.get("status"),
                    data.get("details")
                )

            elif data.get("type") == "log":
                # Robot mission log
                await manager.broadcast_to_dashboards({
                    "type": "log",
                    "run_id": run_id,
                    "payload": data.get("data", {})
                })

            elif data.get("type") == "decision":
                # Robot made a decision
                logger.info(f"Robot {run_id} decision: {data.get('decision')}")

    except WebSocketDisconnect:
        manager.disconnect_robot(run_id)
        logger.info(f"Robot {run_id} disconnected")
    except Exception as e:
        logger.error(f"Error in robot websocket {run_id}: {e}")
        manager.disconnect_robot(run_id)


@router.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for dashboard real-time updates

    Dashboard receives:
    {
        "type": "telemetry" | "event" | "score_update" | "status",
        "run_id": "uuid",
        "payload": {...}
    }
    """
    await manager.connect_dashboard(websocket)

    try:
        while True:
            # Keep connection alive
            # Dashboard mostly receives, but could send commands
            data = await websocket.receive_json()

            # Handle dashboard commands if needed
            if data.get("type") == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        manager.disconnect_dashboard(websocket)
        logger.info("Dashboard disconnected")
    except Exception as e:
        logger.error(f"Error in dashboard websocket: {e}")
        manager.disconnect_dashboard(websocket)


@router.websocket("/ws/telemetry/{run_id}")
async def telemetry_websocket(
    websocket: WebSocket,
    run_id: str
):
    """
    WebSocket endpoint for streaming telemetry with database persistence

    This endpoint:
    1. Receives telemetry from robot
    2. Stores in database
    3. Broadcasts to dashboards
    """
    await manager.connect_robot(websocket, run_id)

    # We need a database session for this endpoint
    from app.core.database import SessionLocal
    db = SessionLocal()

    try:
        while True:
            # Receive telemetry data
            data = await websocket.receive_json()

            if data.get("type") == "telemetry":
                telemetry_data = data.get("data", {})

                # Store in database
                try:
                    telemetry = Telemetry(
                        run_id=UUID(run_id),
                        robot_id=telemetry_data.get("robot_id", "robot_001"),
                        position=telemetry_data.get("position"),
                        velocity=telemetry_data.get("velocity"),
                        rotation=telemetry_data.get("rotation"),
                        sensors=telemetry_data.get("sensors"),
                        current_task=telemetry_data.get("current_task"),
                        decision=telemetry_data.get("decision"),
                        confidence=telemetry_data.get("confidence")
                    )
                    db.add(telemetry)
                    db.commit()

                    # Broadcast to dashboards
                    await manager.broadcast_telemetry(UUID(run_id), telemetry_data)

                except Exception as e:
                    logger.error(f"Error storing telemetry: {e}")
                    db.rollback()

            elif data.get("type") == "log":
                # Robot mission log
                await manager.broadcast_to_dashboards({
                    "type": "log",
                    "run_id": run_id,
                    "payload": data.get("data", {})
                })

    except WebSocketDisconnect:
        manager.disconnect_robot(run_id)
        logger.info(f"Telemetry connection {run_id} disconnected")
    except Exception as e:
        logger.error(f"Error in telemetry websocket {run_id}: {e}")
        manager.disconnect_robot(run_id)
    finally:
        db.close()
