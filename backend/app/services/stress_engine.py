"""
Stress Testing Engine - Controlled fault injection for autonomy validation
"""
import random
import asyncio
import logging
from typing import Dict, Any, Optional
from uuid import UUID
from datetime import datetime

from app.core.websocket import manager
from app.models import Event
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# Import scoring engine for real-time trust score updates
from app.services.scoring_engine import scoring_engine


class StressEngine:
    """
    Injects controlled failures to test robot autonomy
    """

    def __init__(self):
        self.active_stresses: Dict[str, Dict] = {}

    async def _update_trust_score(self, run_id: UUID, db: Session):
        """Recalculate and broadcast trust score after stress injection"""
        try:
            await scoring_engine.score_run(run_id, db, broadcast=True)
            logger.info(f"Trust score updated for run {run_id} after stress injection")
        except Exception as e:
            logger.error(f"Failed to update trust score: {e}")

    async def inject_sensor_noise(
        self,
        run_id: UUID,
        severity: str = "medium",
        duration: int = 10,
        db: Optional[Session] = None
    ):
        """
        Inject sensor noise/degradation

        Args:
            run_id: Simulation run ID
            severity: low, medium, high, critical
            duration: How long to apply (seconds)
        """
        noise_levels = {
            "low": 0.1,
            "medium": 0.3,
            "high": 0.6,
            "critical": 0.9
        }

        noise_level = noise_levels.get(severity, 0.3)

        # Create event record
        if db:
            event = Event(
                run_id=run_id,
                event_type="sensor_noise",
                severity=severity,
                details={
                    "noise_level": noise_level,
                    "duration": duration,
                    "affected_sensors": ["camera", "lidar", "proximity"]
                }
            )
            db.add(event)
            db.commit()

        # Broadcast to dashboards
        await manager.broadcast_event(run_id, {
            "event_type": "sensor_noise",
            "severity": severity,
            "timestamp": datetime.now().isoformat(),
            "details": {
                "noise_level": noise_level,
                "duration": duration,
                "message": f"Sensor noise injected: {noise_level * 100:.0f}%"
            }
        })

        # Send command to robot
        await manager.send_to_robot(str(run_id), {
            "command": "inject_sensor_noise",
            "parameters": {
                "noise_level": noise_level,
                "duration": duration
            }
        })

        logger.info(f"Injected sensor noise for run {run_id}: {severity}")

        # Update trust score in real-time
        if db:
            await self._update_trust_score(run_id, db)

    async def inject_communication_latency(
        self,
        run_id: UUID,
        severity: str = "medium",
        duration: int = 15,
        db: Optional[Session] = None
    ):
        """
        Inject communication latency/delays

        Args:
            run_id: Simulation run ID
            severity: low, medium, high, critical
            duration: How long to apply (seconds)
        """
        latency_ms = {
            "low": 100,
            "medium": 500,
            "high": 1500,
            "critical": 3000
        }

        delay = latency_ms.get(severity, 500)

        # Create event record
        if db:
            event = Event(
                run_id=run_id,
                event_type="communication_latency",
                severity=severity,
                details={
                    "latency_ms": delay,
                    "duration": duration
                }
            )
            db.add(event)
            db.commit()

        # Broadcast to dashboards
        await manager.broadcast_event(run_id, {
            "event_type": "communication_latency",
            "severity": severity,
            "timestamp": datetime.now().isoformat(),
            "details": {
                "latency_ms": delay,
                "duration": duration,
                "message": f"Communication latency injected: {delay}ms"
            }
        })

        # Send command to robot
        await manager.send_to_robot(str(run_id), {
            "command": "inject_latency",
            "parameters": {
                "delay_ms": delay,
                "duration": duration
            }
        })

        logger.info(f"Injected communication latency for run {run_id}: {delay}ms")

    async def spawn_dynamic_obstacle(
        self,
        run_id: UUID,
        position: Dict[str, float],
        severity: str = "medium",
        db: Optional[Session] = None
    ):
        """
        Spawn a dynamic obstacle in the robot's path

        Args:
            run_id: Simulation run ID
            position: {x, y, z} coordinates
            severity: low (small), medium, high (large), critical (blocking)
        """
        obstacle_sizes = {
            "low": 0.3,
            "medium": 0.6,
            "high": 1.2,
            "critical": 2.0
        }

        size = obstacle_sizes.get(severity, 0.6)

        # Create event record
        if db:
            event = Event(
                run_id=run_id,
                event_type="dynamic_obstacle",
                severity=severity,
                details={
                    "position": position,
                    "size": size,
                    "obstacle_type": "box"
                }
            )
            db.add(event)
            db.commit()

        # Broadcast to dashboards
        await manager.broadcast_event(run_id, {
            "event_type": "dynamic_obstacle",
            "severity": severity,
            "timestamp": datetime.now().isoformat(),
            "details": {
                "position": position,
                "size": size,
                "message": f"Obstacle spawned at ({position['x']}, {position['y']})"
            }
        })

        # Send command to robot/simulation
        await manager.send_to_robot(str(run_id), {
            "command": "spawn_obstacle",
            "parameters": {
                "position": position,
                "size": size,
                "type": "box"
            }
        })

        logger.info(f"Spawned obstacle for run {run_id} at {position}")

    async def inject_task_conflict(
        self,
        run_id: UUID,
        conflicting_task: str,
        severity: str = "medium",
        db: Optional[Session] = None
    ):
        """
        Inject a conflicting task assignment

        Args:
            run_id: Simulation run ID
            conflicting_task: New task that conflicts with current
            severity: Determines priority conflict level
        """
        # Create event record
        if db:
            event = Event(
                run_id=run_id,
                event_type="task_conflict",
                severity=severity,
                details={
                    "conflicting_task": conflicting_task,
                    "priority": severity
                }
            )
            db.add(event)
            db.commit()

        # Broadcast to dashboards
        await manager.broadcast_event(run_id, {
            "event_type": "task_conflict",
            "severity": severity,
            "timestamp": datetime.now().isoformat(),
            "details": {
                "conflicting_task": conflicting_task,
                "message": f"Task conflict: {conflicting_task}"
            }
        })

        # Send command to robot
        await manager.send_to_robot(str(run_id), {
            "command": "assign_task",
            "parameters": {
                "task": conflicting_task,
                "priority": severity,
                "conflict": True
            }
        })

        logger.info(f"Injected task conflict for run {run_id}: {conflicting_task}")

    async def inject_battery_drain(
        self,
        run_id: UUID,
        severity: str = "medium",
        db: Optional[Session] = None
    ):
        """
        Simulate rapid battery drain

        Args:
            run_id: Simulation run ID
            severity: Determines drain rate
        """
        drain_rates = {
            "low": 2.0,      # 2% per minute
            "medium": 5.0,   # 5% per minute
            "high": 10.0,    # 10% per minute
            "critical": 20.0 # 20% per minute
        }

        rate = drain_rates.get(severity, 5.0)

        # Create event record
        if db:
            event = Event(
                run_id=run_id,
                event_type="battery_drain",
                severity=severity,
                details={
                    "drain_rate_per_min": rate
                }
            )
            db.add(event)
            db.commit()

        # Broadcast to dashboards
        await manager.broadcast_event(run_id, {
            "event_type": "battery_drain",
            "severity": severity,
            "timestamp": datetime.now().isoformat(),
            "details": {
                "drain_rate": rate,
                "message": f"Battery drain rate: {rate}x"
            }
        })

        # Send command to robot
        await manager.send_to_robot(str(run_id), {
            "command": "inject_battery_drain",
            "parameters": {
                "rate_per_min": rate
            }
        })

        logger.info(f"Injected battery drain for run {run_id}: {rate}%/min")

        # Update trust score in real-time
        if db:
            await self._update_trust_score(run_id, db)

    async def inject_random_stress(
        self,
        run_id: UUID,
        db: Optional[Session] = None
    ):
        """
        Inject a random stress event (useful for automated testing)
        """
        stress_types = [
            "sensor_noise",
            "communication_latency",
            "task_conflict",
            "battery_drain"
        ]

        stress_type = random.choice(stress_types)
        severity = random.choice(["low", "medium", "high"])

        if stress_type == "sensor_noise":
            await self.inject_sensor_noise(run_id, severity, db=db)
        elif stress_type == "communication_latency":
            await self.inject_communication_latency(run_id, severity, db=db)
        elif stress_type == "task_conflict":
            tasks = ["pick_item_B", "return_to_base", "emergency_stop"]
            await self.inject_task_conflict(run_id, random.choice(tasks), severity, db=db)
        elif stress_type == "battery_drain":
            await self.inject_battery_drain(run_id, severity, db=db)

        logger.info(f"Injected random stress for run {run_id}: {stress_type}")


# Global stress engine instance
stress_engine = StressEngine()
