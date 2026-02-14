"""
API routes for stress testing / fault injection
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import get_db
from app.models import Run
from app.schemas.run import StressInjectRequest
from app.services.stress_engine import stress_engine

router = APIRouter(prefix="/api/stress", tags=["stress"])


@router.post("/inject", status_code=status.HTTP_202_ACCEPTED)
async def inject_stress(
    request: StressInjectRequest,
    db: Session = Depends(get_db)
):
    """
    Inject a stress event into a running simulation

    Stress types:
    - sensor_noise: Add noise to sensor data
    - communication_latency: Inject communication delays
    - dynamic_obstacle: Spawn obstacle in path
    - task_conflict: Send conflicting task
    - battery_drain: Simulate battery drain
    - random: Random stress event
    """
    # Verify run exists and is active
    run = db.query(Run).filter(Run.id == request.run_id).first()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {request.run_id} not found"
        )

    if run.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Run {request.run_id} is not active (status: {run.status})"
        )

    # Inject stress based on type
    if request.stress_type == "sensor_noise":
        await stress_engine.inject_sensor_noise(
            run_id=request.run_id,
            severity=request.severity,
            duration=request.duration or 10,
            db=db
        )

    elif request.stress_type == "communication_latency":
        await stress_engine.inject_communication_latency(
            run_id=request.run_id,
            severity=request.severity,
            duration=request.duration or 15,
            db=db
        )

    elif request.stress_type == "dynamic_obstacle":
        position = request.parameters.get("position", {"x": 5.0, "y": 0.0, "z": 0.0})
        await stress_engine.spawn_dynamic_obstacle(
            run_id=request.run_id,
            position=position,
            severity=request.severity,
            db=db
        )

    elif request.stress_type == "task_conflict":
        conflicting_task = request.parameters.get("task", "emergency_stop")
        await stress_engine.inject_task_conflict(
            run_id=request.run_id,
            conflicting_task=conflicting_task,
            severity=request.severity,
            db=db
        )

    elif request.stress_type == "battery_drain":
        await stress_engine.inject_battery_drain(
            run_id=request.run_id,
            severity=request.severity,
            db=db
        )

    elif request.stress_type == "random":
        await stress_engine.inject_random_stress(
            run_id=request.run_id,
            db=db
        )

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown stress type: {request.stress_type}"
        )

    return {
        "status": "injected",
        "run_id": str(request.run_id),
        "stress_type": request.stress_type,
        "severity": request.severity
    }


@router.post("/{run_id}/random", status_code=status.HTTP_202_ACCEPTED)
async def inject_random_stress(
    run_id: UUID,
    count: int = 1,
    db: Session = Depends(get_db)
):
    """
    Inject random stress events for testing

    Args:
        run_id: Run to inject stress into
        count: Number of random stress events to inject
    """
    # Verify run exists
    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )

    # Inject multiple random stresses
    for _ in range(count):
        await stress_engine.inject_random_stress(run_id, db=db)

    return {
        "status": "injected",
        "run_id": str(run_id),
        "count": count
    }


@router.get("/types")
async def get_stress_types():
    """Get list of available stress types"""
    return {
        "stress_types": [
            {
                "type": "sensor_noise",
                "description": "Add noise to sensor readings",
                "severities": ["low", "medium", "high", "critical"],
                "parameters": ["duration"]
            },
            {
                "type": "communication_latency",
                "description": "Inject communication delays",
                "severities": ["low", "medium", "high", "critical"],
                "parameters": ["duration"]
            },
            {
                "type": "dynamic_obstacle",
                "description": "Spawn obstacle in robot's path",
                "severities": ["low", "medium", "high", "critical"],
                "parameters": ["position"]
            },
            {
                "type": "task_conflict",
                "description": "Send conflicting task assignment",
                "severities": ["low", "medium", "high", "critical"],
                "parameters": ["task"]
            },
            {
                "type": "battery_drain",
                "description": "Simulate rapid battery drain",
                "severities": ["low", "medium", "high", "critical"],
                "parameters": []
            },
            {
                "type": "random",
                "description": "Random stress event",
                "severities": ["random"],
                "parameters": []
            }
        ]
    }
