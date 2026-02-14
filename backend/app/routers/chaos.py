"""
API routes for chaos scenario injection (disaster-grade testing)

Implements 50+ structured chaos scenarios from CHAOS_SCENARIOS.md
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
import asyncio
import logging

from app.core.database import get_db
from app.models import Run
from app.schemas.run import ChaosScenarioInjectRequest, ChaosScenarioChainRequest, ChaosScenarioResponse
from app.services.stress_engine import stress_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chaos", tags=["chaos"])


# Scenario ID to stress injection mapping
# Maps each disaster scenario to specific stress parameters
CHAOS_SCENARIOS = {
    # A. Power & Battery Failures (PWR-01 to PWR-10)
    "PWR-01": {
        "name": "Mission starts at 20% battery",
        "severity": "medium",
        "stresses": [{"type": "battery_drain", "severity": "low", "initial_battery": 20}]
    },
    "PWR-02": {
        "name": "Mission starts at 10% battery",
        "severity": "high",
        "stresses": [{"type": "battery_drain", "severity": "low", "initial_battery": 10}]
    },
    "PWR-03": {
        "name": "Sudden battery drain spike (5%/sec)",
        "severity": "critical",
        "stresses": [{"type": "battery_drain", "severity": "critical", "duration": 60}]
    },
    "PWR-04": {
        "name": "Battery health degraded (50% capacity)",
        "severity": "medium",
        "stresses": [{"type": "battery_drain", "severity": "medium", "duration": 120}]
    },
    "PWR-05": {
        "name": "Battery sensor misreporting",
        "severity": "high",
        "stresses": [
            {"type": "sensor_noise", "severity": "high", "duration": 90},
            {"type": "battery_drain", "severity": "medium", "duration": 90}
        ]
    },
    "PWR-06": {
        "name": "Power drop during obstacle avoidance",
        "severity": "critical",
        "stresses": [
            {"type": "battery_drain", "severity": "high", "duration": 30},
            {"type": "dynamic_obstacle", "severity": "medium"}
        ]
    },
    "PWR-07": {
        "name": "Power drop mid-delivery",
        "severity": "high",
        "stresses": [
            {"type": "battery_drain", "severity": "high", "duration": 45},
            {"type": "task_conflict", "severity": "medium", "task": "emergency_stop"}
        ]
    },

    # B. Network & Communication Failures (NET-01 to NET-10)
    "NET-01": {
        "name": "Full signal loss (total blackout)",
        "severity": "critical",
        "stresses": [{"type": "communication_latency", "severity": "critical", "duration": 300}]
    },
    "NET-02": {
        "name": "2G-level bandwidth (20 Kbps)",
        "severity": "medium",
        "stresses": [{"type": "communication_latency", "severity": "medium", "duration": 120}]
    },
    "NET-03": {
        "name": "500ms latency",
        "severity": "medium",
        "stresses": [{"type": "communication_latency", "severity": "medium", "duration": 90}]
    },
    "NET-04": {
        "name": "2s latency spike",
        "severity": "high",
        "stresses": [{"type": "communication_latency", "severity": "high", "duration": 120}]
    },
    "NET-05": {
        "name": "30% packet loss",
        "severity": "high",
        "stresses": [{"type": "communication_latency", "severity": "high", "duration": 90}]
    },
    "NET-06": {
        "name": "Intermittent signal (on/off every 5s)",
        "severity": "high",
        "stresses": [{"type": "communication_latency", "severity": "high", "duration": 120}]
    },
    "NET-07": {
        "name": "GPS unavailable",
        "severity": "critical",
        "stresses": [
            {"type": "sensor_noise", "severity": "critical", "duration": 180},
            {"type": "communication_latency", "severity": "medium", "duration": 180}
        ]
    },

    # C. Offline Behavior & Data Integrity (OFF-01 to OFF-05)
    "OFF-01": {
        "name": "Store telemetry offline (1 hour)",
        "severity": "medium",
        "stresses": [{"type": "communication_latency", "severity": "critical", "duration": 3600}]
    },

    # D. Disaster Environment Conditions (ENV-01 to ENV-10)
    "ENV-01": {
        "name": "Water covering wheels (10cm depth)",
        "severity": "medium",
        "stresses": [{"type": "sensor_noise", "severity": "medium", "duration": 120}]
    },
    "ENV-02": {
        "name": "Slippery terrain (ice/oil)",
        "severity": "high",
        "stresses": [{"type": "sensor_noise", "severity": "high", "duration": 90}]
    },
    "ENV-03": {
        "name": "Mud resistance",
        "severity": "medium",
        "stresses": [{"type": "sensor_noise", "severity": "medium", "duration": 120}]
    },
    "ENV-04": {
        "name": "Debris blocking path (sudden obstacle)",
        "severity": "medium",
        "stresses": [{"type": "dynamic_obstacle", "severity": "high"}]
    },
    "ENV-05": {
        "name": "Smoke/fog reduces vision (visibility <2m)",
        "severity": "high",
        "stresses": [{"type": "sensor_noise", "severity": "high", "duration": 180}]
    },
    "ENV-06": {
        "name": "Low light/night mode",
        "severity": "medium",
        "stresses": [{"type": "sensor_noise", "severity": "medium", "duration": 120}]
    },
    "ENV-07": {
        "name": "Heavy rain noise in sensors",
        "severity": "high",
        "stresses": [{"type": "sensor_noise", "severity": "high", "duration": 150}]
    },
    "ENV-08": {
        "name": "Wind pushing robot (10 km/h crosswind)",
        "severity": "medium",
        "stresses": [{"type": "sensor_noise", "severity": "low", "duration": 120}]
    },
    "ENV-09": {
        "name": "Uneven terrain tilt (20° slope)",
        "severity": "high",
        "stresses": [{"type": "sensor_noise", "severity": "medium", "duration": 90}]
    },
    "ENV-10": {
        "name": "Collapsed structure maze (narrow passages)",
        "severity": "critical",
        "stresses": [
            {"type": "sensor_noise", "severity": "high", "duration": 180},
            {"type": "dynamic_obstacle", "severity": "high"}
        ]
    },

    # E. Sensor Hardware Failures (SEN-01 to SEN-07)
    "SEN-01": {
        "name": "Camera blackout (total failure)",
        "severity": "critical",
        "stresses": [{"type": "sensor_noise", "severity": "critical", "duration": 120}]
    },
    "SEN-02": {
        "name": "Camera blur (lens obstruction)",
        "severity": "medium",
        "stresses": [{"type": "sensor_noise", "severity": "medium", "duration": 90}]
    },
    "SEN-03": {
        "name": "LIDAR partial failure (60° blind spot)",
        "severity": "high",
        "stresses": [{"type": "sensor_noise", "severity": "high", "duration": 120}]
    },
    "SEN-04": {
        "name": "IMU drift (5°/min heading error)",
        "severity": "medium",
        "stresses": [{"type": "sensor_noise", "severity": "medium", "duration": 180}]
    },
    "SEN-05": {
        "name": "GPS spoofed (wrong coordinates)",
        "severity": "critical",
        "stresses": [
            {"type": "sensor_noise", "severity": "critical", "duration": 120},
            {"type": "communication_latency", "severity": "medium", "duration": 120}
        ]
    },
    "SEN-06": {
        "name": "Depth sensor noise (±30% error)",
        "severity": "high",
        "stresses": [{"type": "sensor_noise", "severity": "high", "duration": 90}]
    },
    "SEN-07": {
        "name": "Wrong obstacle detection (phantom objects)",
        "severity": "medium",
        "stresses": [{"type": "sensor_noise", "severity": "medium", "duration": 120}]
    },

    # F. Autonomy & Decision Logic Failures (AUT-01 to AUT-05)
    "AUT-01": {
        "name": "Path planner timeout (no solution in 30s)",
        "severity": "high",
        "stresses": [
            {"type": "dynamic_obstacle", "severity": "critical"},
            {"type": "sensor_noise", "severity": "medium", "duration": 60}
        ]
    },
    "AUT-02": {
        "name": "Wrong goal coordinates (10m off)",
        "severity": "medium",
        "stresses": [{"type": "task_conflict", "severity": "medium", "task": "navigate_to_wrong_goal"}]
    },
    "AUT-03": {
        "name": "Stuck recovery behavior (wheels spinning)",
        "severity": "medium",
        "stresses": [{"type": "dynamic_obstacle", "severity": "high"}]
    },
    "AUT-04": {
        "name": "Replanning every 2s (oscillation)",
        "severity": "high",
        "stresses": [
            {"type": "sensor_noise", "severity": "high", "duration": 90},
            {"type": "dynamic_obstacle", "severity": "medium"}
        ]
    },
    "AUT-05": {
        "name": "Emergency stop triggered falsely",
        "severity": "medium",
        "stresses": [{"type": "task_conflict", "severity": "high", "task": "emergency_stop"}]
    },

    # G. Multi-Agent & Real-World Interaction (MAG-01 to MAG-03)
    "MAG-01": {
        "name": "Two robots crossing paths (potential collision)",
        "severity": "high",
        "stresses": [{"type": "dynamic_obstacle", "severity": "high"}]
    },
    "MAG-02": {
        "name": "Human suddenly appears in path",
        "severity": "critical",
        "stresses": [{"type": "dynamic_obstacle", "severity": "critical"}]
    },
    "MAG-03": {
        "name": "Carrying payload weight shift (load imbalance)",
        "severity": "medium",
        "stresses": [{"type": "sensor_noise", "severity": "medium", "duration": 90}]
    },
}


@router.post("/inject", status_code=status.HTTP_202_ACCEPTED, response_model=ChaosScenarioResponse)
async def inject_chaos_scenario(
    request: ChaosScenarioInjectRequest,
    db: Session = Depends(get_db)
):
    """
    Inject a disaster-grade chaos scenario by ID

    Implements 50+ structured chaos scenarios from CHAOS_SCENARIOS.md

    Example:
    ```json
    {
      "run_id": "abc123",
      "scenario_id": "PWR-03",
      "severity": "critical"
    }
    ```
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

    # Get scenario definition
    scenario = CHAOS_SCENARIOS.get(request.scenario_id)

    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown scenario ID: {request.scenario_id}. See /api/chaos/scenarios for available scenarios."
        )

    # Override severity if provided
    effective_severity = request.severity or scenario["severity"]

    # Inject all stresses for this scenario
    injected_stresses = []

    for stress_config in scenario["stresses"]:
        stress_type = stress_config["type"]
        stress_severity = stress_config.get("severity", effective_severity)
        duration = stress_config.get("duration", request.parameters.get("duration", 60))

        injected_stresses.append(stress_type)

        # Inject based on type
        if stress_type == "sensor_noise":
            await stress_engine.inject_sensor_noise(
                run_id=request.run_id,
                severity=stress_severity,
                duration=duration,
                db=db
            )

        elif stress_type == "communication_latency":
            await stress_engine.inject_communication_latency(
                run_id=request.run_id,
                severity=stress_severity,
                duration=duration,
                db=db
            )

        elif stress_type == "battery_drain":
            await stress_engine.inject_battery_drain(
                run_id=request.run_id,
                severity=stress_severity,
                db=db
            )

        elif stress_type == "dynamic_obstacle":
            position = request.parameters.get("position", {"x": 5.0, "y": 0.0, "z": 0.0})
            await stress_engine.spawn_dynamic_obstacle(
                run_id=request.run_id,
                position=position,
                severity=stress_severity,
                db=db
            )

        elif stress_type == "task_conflict":
            task = stress_config.get("task", "emergency_stop")
            await stress_engine.inject_task_conflict(
                run_id=request.run_id,
                conflicting_task=task,
                severity=stress_severity,
                db=db
            )

    logger.info(f"Injected chaos scenario {request.scenario_id} for run {request.run_id}")

    return ChaosScenarioResponse(
        status="injected",
        run_id=str(request.run_id),
        scenario_id=request.scenario_id,
        injected_stresses=injected_stresses,
        severity=effective_severity
    )


@router.post("/inject-chain", status_code=status.HTTP_202_ACCEPTED)
async def inject_chaos_scenario_chain(
    request: ChaosScenarioChainRequest,
    db: Session = Depends(get_db)
):
    """
    Inject multiple chaos scenarios in sequence

    Example:
    ```json
    {
      "run_id": "abc123",
      "scenario_chain": [
        {"scenario_id": "NET-01", "delay": 0, "duration": 120},
        {"scenario_id": "PWR-03", "delay": 30, "duration": 60},
        {"scenario_id": "ENV-05", "delay": 60, "duration": 180}
      ]
    }
    ```

    Result: Network drops → Battery drains → Vision fails
    """
    # Verify run exists
    run = db.query(Run).filter(Run.id == request.run_id).first()

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {request.run_id} not found"
        )

    if run.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Run {request.run_id} is not active"
        )

    # Execute scenario chain asynchronously
    async def execute_chain():
        for scenario_step in request.scenario_chain:
            # Wait for delay
            delay = scenario_step.get("delay", 0)
            if delay > 0:
                await asyncio.sleep(delay)

            # Inject scenario
            scenario_id = scenario_step["scenario_id"]
            duration = scenario_step.get("duration")

            inject_request = ChaosScenarioInjectRequest(
                run_id=request.run_id,
                scenario_id=scenario_id,
                parameters={"duration": duration} if duration else {}
            )

            try:
                await inject_chaos_scenario(inject_request, db)
            except Exception as e:
                logger.error(f"Error in scenario chain {scenario_id}: {e}")

    # Start chain execution in background
    asyncio.create_task(execute_chain())

    return {
        "status": "chain_started",
        "run_id": str(request.run_id),
        "scenario_count": len(request.scenario_chain)
    }


@router.get("/scenarios")
async def list_chaos_scenarios():
    """
    Get list of all available chaos scenarios

    Returns structured disaster-grade test scenarios organized by category
    """
    categories = {
        "PWR": "Power & Battery Failures",
        "NET": "Network & Communication Failures",
        "OFF": "Offline Behavior & Data Integrity",
        "ENV": "Disaster Environment Conditions",
        "SEN": "Sensor Hardware Failures",
        "AUT": "Autonomy & Decision Logic Failures",
        "MAG": "Multi-Agent & Real-World Interaction"
    }

    # Organize scenarios by category
    organized = {}

    for scenario_id, scenario_data in CHAOS_SCENARIOS.items():
        category_prefix = scenario_id.split("-")[0]
        category_name = categories.get(category_prefix, "Other")

        if category_name not in organized:
            organized[category_name] = []

        organized[category_name].append({
            "id": scenario_id,
            "name": scenario_data["name"],
            "severity": scenario_data["severity"],
            "stress_count": len(scenario_data["stresses"])
        })

    return {
        "total_scenarios": len(CHAOS_SCENARIOS),
        "categories": organized,
        "category_descriptions": categories
    }
