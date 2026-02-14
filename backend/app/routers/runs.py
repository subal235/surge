"""
API routes for simulation runs
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from datetime import datetime
import subprocess
import threading
import time
import os
import logging
import re

from app.core.database import get_db
from app.models import Run, Telemetry, Event
from app.schemas.run import (
    RunCreate,
    RunResponse,
    RunDetailResponse,
    RunUpdate,
    TelemetryResponse,
    EventResponse,
    ScoreResponse
)
from app.services.scoring_engine import scoring_engine
from app.services.report_generator import ReportGenerator

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.post("", response_model=RunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    run_data: RunCreate,
    db: Session = Depends(get_db)
):
    """Create a new simulation run"""
    run = Run(
        scenario_id=run_data.scenario_id,
        robot_id=run_data.robot_id,
        status="running"
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


@router.get("", response_model=List[RunResponse])
async def list_runs(
    skip: int = 0,
    limit: int = 100,
    status: str = None,
    db: Session = Depends(get_db)
):
    """List all simulation runs"""
    query = db.query(Run)

    if status:
        query = query.filter(Run.status == status)

    runs = query.order_by(Run.started_at.desc()).offset(skip).limit(limit).all()
    return runs


@router.get("/{run_id}", response_model=RunDetailResponse)
async def get_run(
    run_id: UUID,
    db: Session = Depends(get_db)
):
    """Get detailed information about a run"""
    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )

    # Get latest telemetry
    latest_telemetry = db.query(Telemetry).filter(
        Telemetry.run_id == run_id
    ).order_by(Telemetry.timestamp.desc()).first()

    # Get events
    events = db.query(Event).filter(
        Event.run_id == run_id
    ).order_by(Event.timestamp.desc()).limit(20).all()

    # Get score
    from app.models import Score
    score = db.query(Score).filter(
        Score.run_id == run_id
    ).order_by(Score.created_at.desc()).first()

    return {
        **run.__dict__,
        "latest_telemetry": latest_telemetry,
        "events": events,
        "score": score
    }


@router.patch("/{run_id}", response_model=RunResponse)
async def update_run(
    run_id: UUID,
    update_data: RunUpdate,
    db: Session = Depends(get_db)
):
    """Update a run"""
    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )

    # Update fields
    if update_data.status is not None:
        run.status = update_data.status
        if update_data.status in ["completed", "failed"]:
            run.ended_at = datetime.utcnow()

    if update_data.trust_score is not None:
        run.trust_score = update_data.trust_score

    if update_data.recommendation is not None:
        run.recommendation = update_data.recommendation

    db.commit()
    db.refresh(run)
    return run


@router.post("/{run_id}/complete", response_model=RunResponse)
async def complete_run(
    run_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Mark run as complete and calculate final score
    """
    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )

    # Calculate final score
    await scoring_engine.score_run(run_id, db)

    # Update status
    run.status = "completed"
    run.ended_at = datetime.utcnow()
    db.commit()
    db.refresh(run)

    return run


@router.delete("/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_run(
    run_id: UUID,
    db: Session = Depends(get_db)
):
    """Delete a run and all associated data"""
    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )

    db.delete(run)
    db.commit()


@router.get("/{run_id}/telemetry", response_model=List[TelemetryResponse])
async def get_run_telemetry(
    run_id: UUID,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get telemetry data for a run"""
    telemetry = db.query(Telemetry).filter(
        Telemetry.run_id == run_id
    ).order_by(Telemetry.timestamp.desc()).offset(skip).limit(limit).all()

    return telemetry


@router.get("/{run_id}/events", response_model=List[EventResponse])
async def get_run_events(
    run_id: UUID,
    db: Session = Depends(get_db)
):
    """Get events for a run"""
    events = db.query(Event).filter(
        Event.run_id == run_id
    ).order_by(Event.timestamp.desc()).all()

    return events


@router.get("/{run_id}/score", response_model=ScoreResponse)
async def get_run_score(
    run_id: UUID,
    recalculate: bool = False,
    db: Session = Depends(get_db)
):
    """
    Get autonomy score for a run

    Args:
        run_id: Run ID
        recalculate: Force recalculation of score
    """
    if recalculate:
        # Force recalculation
        score = await scoring_engine.score_run(run_id, db)
        return score

    # Get latest score
    from app.models import Score
    score = db.query(Score).filter(
        Score.run_id == run_id
    ).order_by(Score.created_at.desc()).first()

    if not score:
        # No score yet, calculate it
        score = await scoring_engine.score_run(run_id, db)

    return score


@router.post("/{run_id}/report")
async def generate_report(
    run_id: UUID,
    provider: str = "openai",
    db: Session = Depends(get_db)
):
    """
    Generate comprehensive validation report with AI analysis

    Args:
        run_id: Run ID
        provider: LLM provider ("openai" or "gemini")

    Returns:
        Detailed report with trust score, analysis, improvements, and failure analysis
    """
    # Validate provider
    if provider not in ["openai", "gemini"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid provider: {provider}. Must be 'openai' or 'gemini'"
        )

    # Get run
    run = db.query(Run).filter(Run.id == run_id).first()
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )

    # Get telemetry
    telemetry = db.query(Telemetry).filter(
        Telemetry.run_id == run_id
    ).order_by(Telemetry.timestamp.asc()).all()

    # Get events
    events = db.query(Event).filter(
        Event.run_id == run_id
    ).order_by(Event.timestamp.asc()).all()

    # Get score
    from app.models import Score
    score = db.query(Score).filter(
        Score.run_id == run_id
    ).order_by(Score.created_at.desc()).first()

    if not score:
        # Calculate score if not exists
        score = await scoring_engine.score_run(run_id, db)

    # Convert to dicts
    run_data = {
        "id": str(run.id),
        "robot_id": run.robot_id,
        "status": run.status,
        "started_at": run.started_at.isoformat(),
        "completed_at": run.ended_at.isoformat() if run.ended_at else None
    }

    telemetry_data = [
        {
            "battery": t.sensors.get("battery", 100) if t.sensors else 100,
            "position": t.position if t.position else {},
            "current_task": t.current_task,
            "timestamp": t.timestamp.isoformat()
        }
        for t in telemetry
    ]

    events_data = [
        {
            "event_type": e.event_type,
            "severity": e.severity,
            "timestamp": e.timestamp.isoformat()
        }
        for e in events
    ]

    score_data = {
        "overall_score": score.overall_score,
        "safety_score": score.safety_score,
        "recovery_score": score.recovery_score,
        "efficiency_score": score.efficiency_score,
        "communication_score": score.communication_score,
        "recommendation": score.recommendation
    }

    # Generate report
    try:
        generator = ReportGenerator(provider=provider)
        report = await generator.generate_report(
            run_data=run_data,
            telemetry_data=telemetry_data,
            events=events_data,
            score=score_data
        )
        return report
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate report: {str(e)}"
        )


# Webots configuration
WEBOTS_DOCKER_IMAGE = "surge-webots-vnc:latest"  # Optimized image with pre-installed VNC dependencies
WEBOTS_CONTAINER_NAME = "surge_webots_stream"

# Simulation directory (mounted in Docker at /simulation)
SIMULATION_DIR = "/simulation/webots_world/worlds"

# Host simulation path (for mounting into Webots container)
HOST_SIMULATION_PATH = os.getenv("HOST_SIMULATION_PATH", "/simulation")

# World file mapping for different robots
WORLD_MAP = {
    "flood_drone": "flood_rescue.wbt",
    "food_delivery_drone": "food_delivery.wbt",
    "pesticide_drone": "pesticide_spray.wbt",
    "llm_robot": "llm_realistic_warehouse.wbt",
    "surge_robot": "hospital.wbt",
    "aggressive_robot": "warehouse.wbt",
    "cautious_robot": "warehouse.wbt",
    "buggy_robot": "warehouse.wbt",
}


def update_world_file_controller(world_path: str, robot_id: str) -> bool:
    """Update the world file to use the specified robot controller"""
    try:
        # Read the world file
        with open(world_path, 'r') as f:
            content = f.read()

        # Replace controller line: controller "any_robot" -> controller "robot_id"
        pattern = r'controller "(\w+)"'
        new_content = re.sub(pattern, f'controller "{robot_id}"', content)

        # Write back
        with open(world_path, 'w') as f:
            f.write(new_content)

        logger.info(f"Updated world file controller to: {robot_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to update world file: {e}")
        return False


@router.post("/{run_id}/start-webots")
async def start_webots_stream(
    run_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Start Webots streaming simulation for a run

    This endpoint:
    1. Kills any existing Webots processes
    2. Starts a new Webots simulation in streaming mode
    3. Auto-kills the simulation after 10 minutes
    4. Returns the streaming URL
    """
    # Get run details
    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )

    # Stop any existing Webots container
    try:
        subprocess.run(["docker", "stop", WEBOTS_CONTAINER_NAME], capture_output=True, check=False)
        subprocess.run(["docker", "rm", WEBOTS_CONTAINER_NAME], capture_output=True, check=False)
        logger.info("Stopped existing Webots container")
    except Exception as e:
        logger.warning(f"Failed to stop existing Webots container: {e}")

    # Get world file based on robot_id
    world_file = WORLD_MAP.get(run.robot_id, "hospital.wbt")
    world_path = os.path.join(SIMULATION_DIR, world_file)

    # Check if world file exists
    if not os.path.exists(world_path):
        logger.warning(f"World file not found: {world_path}, using default")
        world_path = os.path.join(SIMULATION_DIR, "hospital.wbt")

    logger.info(f"Using world file: {world_path}")

    # Update world file to use correct robot controller
    if not update_world_file_controller(world_path, run.robot_id):
        logger.warning(f"Failed to update world file controller, continuing anyway...")

    # Start Webots Docker container
    try:
        docker_cmd = [
            "docker", "run",
            "-d",  # Run in detached mode
            "--platform", "linux/amd64",  # Specify platform for compatibility
            "--name", WEBOTS_CONTAINER_NAME,
            "--network", "surge_surge_network",  # Same network as backend
            "-p", "1234:1234",  # Streaming port (exposed to host)
            "-p", "6080:6080",  # noVNC web interface (3D viewer)
            "-v", f"{HOST_SIMULATION_PATH}:/simulation",  # Mount simulation files from host
            "-e", f"RUN_ID={run_id}",
            "-e", f"ROBOT_ID={run.robot_id}",
            WEBOTS_DOCKER_IMAGE,
            "bash", "/simulation/start_webots_fast.sh", world_path
        ]

        # Start container
        result = subprocess.run(docker_cmd, capture_output=True, text=True, check=True)
        container_id = result.stdout.strip()

        logger.info(f"Started Webots Docker container {container_id[:12]} for run {run_id} with world {world_file}")

        # Check container status immediately
        status_check = subprocess.run(
            ["docker", "inspect", "--format={{.State.Status}}", WEBOTS_CONTAINER_NAME],
            capture_output=True,
            text=True
        )
        container_status = status_check.stdout.strip() if status_check.returncode == 0 else "unknown"
        logger.info(f"Container status after start: {container_status}")

        # Auto-kill after 30 minutes (extended from 10 for better UX)
        def kill_after_timeout(target_container_id):
            time.sleep(1800)  # 30 minutes
            try:
                # Check if container still exists and matches our ID
                check_result = subprocess.run(
                    ["docker", "inspect", "--format={{.Id}}", WEBOTS_CONTAINER_NAME],
                    capture_output=True,
                    text=True
                )
                if check_result.returncode == 0 and target_container_id in check_result.stdout:
                    subprocess.run(["docker", "stop", WEBOTS_CONTAINER_NAME], capture_output=True)
                    subprocess.run(["docker", "rm", WEBOTS_CONTAINER_NAME], capture_output=True)
                    logger.info(f"Auto-stopped Webots container for run {run_id} after timeout")
                else:
                    logger.info(f"Skipping auto-stop - container {target_container_id[:12]} no longer running")
            except Exception as e:
                logger.error(f"Failed to auto-stop Webots: {e}")

        # Start timeout thread with container ID
        threading.Thread(target=kill_after_timeout, args=(container_id,), daemon=True).start()

        return {
            "stream_url": "http://localhost:1234",
            "run_id": str(run_id),
            "world_file": world_file,
            "status": container_status,
            "container_id": container_id[:12],
            "container": WEBOTS_CONTAINER_NAME
        }

    except subprocess.CalledProcessError as e:
        logger.error(f"Docker command failed: {e}")
        logger.error(f"Docker stderr: {e.stderr}")
        logger.error(f"Docker stdout: {e.stdout}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start Webots: {e.stderr or str(e)}"
        )
    except Exception as e:
        logger.error(f"Failed to start Webots Docker container: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start Webots: {str(e)}"
        )


@router.post("/{run_id}/stop-webots")
async def stop_webots_stream(
    run_id: UUID,
    db: Session = Depends(get_db)
):
    """Stop the Webots streaming simulation"""
    # Verify run exists
    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )

    # Stop Webots Docker container
    try:
        # Check if container exists and get its status
        inspect_result = subprocess.run(
            ["docker", "inspect", "--format={{.State.Status}}", WEBOTS_CONTAINER_NAME],
            capture_output=True,
            text=True
        )

        if inspect_result.returncode != 0:
            logger.warning(f"Container {WEBOTS_CONTAINER_NAME} not found")
            return {
                "status": "not_found",
                "run_id": str(run_id),
                "container": WEBOTS_CONTAINER_NAME,
                "message": "Container already stopped or removed"
            }

        container_status = inspect_result.stdout.strip()
        logger.info(f"Container status before stop: {container_status}")

        # Stop the container if it's running
        if container_status in ["running", "restarting"]:
            subprocess.run(["docker", "stop", WEBOTS_CONTAINER_NAME], capture_output=True, check=True)
            logger.info(f"Stopped Webots container for run {run_id}")

        # Remove the container
        subprocess.run(["docker", "rm", WEBOTS_CONTAINER_NAME], capture_output=True, check=False)
        logger.info(f"Removed Webots container {WEBOTS_CONTAINER_NAME}")

        return {
            "status": "stopped",
            "run_id": str(run_id),
            "container": WEBOTS_CONTAINER_NAME,
            "previous_status": container_status
        }
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to stop Webots container: {e}")
        logger.error(f"stderr: {e.stderr}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to stop Webots container: {e.stderr or str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error stopping Webots: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to stop Webots: {str(e)}"
        )
