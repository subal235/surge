"""
Pydantic schemas for API request/response validation
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID


# Telemetry Schemas
class TelemetryCreate(BaseModel):
    """Schema for creating telemetry data"""
    robot_id: str
    position: Dict[str, float]
    velocity: Optional[Dict[str, float]] = None
    rotation: Optional[Dict[str, float]] = None
    sensors: Dict[str, Any]
    current_task: Optional[str] = None
    decision: Optional[str] = None
    confidence: Optional[float] = None


class TelemetryResponse(BaseModel):
    """Schema for telemetry response"""
    id: int
    run_id: UUID
    timestamp: datetime
    robot_id: str
    position: Dict[str, float]
    sensors: Dict[str, Any]
    current_task: Optional[str]
    decision: Optional[str]

    class Config:
        from_attributes = True


# Event Schemas
class EventCreate(BaseModel):
    """Schema for creating events"""
    event_type: str
    severity: str = "medium"
    details: Dict[str, Any] = {}


class EventResponse(BaseModel):
    """Schema for event response"""
    id: int
    run_id: UUID
    timestamp: datetime
    event_type: str
    severity: str
    details: Dict[str, Any]

    class Config:
        from_attributes = True


# Score Schemas
class ScoreResponse(BaseModel):
    """Schema for score response"""
    safety_score: float
    recovery_score: float
    efficiency_score: float
    communication_score: float
    overall_score: float
    recommendation: Optional[str]

    class Config:
        from_attributes = True


# Run Schemas
class RunCreate(BaseModel):
    """Schema for creating a new run"""
    scenario_id: Optional[UUID] = None
    robot_id: str = "robot_001"


class RunUpdate(BaseModel):
    """Schema for updating a run"""
    status: Optional[str] = None
    trust_score: Optional[float] = None
    recommendation: Optional[str] = None


class RunResponse(BaseModel):
    """Schema for run response"""
    id: UUID
    scenario_id: Optional[UUID]
    robot_id: str
    started_at: datetime
    ended_at: Optional[datetime]
    status: str
    trust_score: Optional[float]
    recommendation: Optional[str]

    class Config:
        from_attributes = True


class RunDetailResponse(RunResponse):
    """Schema for detailed run response with related data"""
    events: List[EventResponse] = []
    latest_telemetry: Optional[TelemetryResponse] = None
    score: Optional[ScoreResponse] = None


# WebSocket Message Schemas
class WSMessage(BaseModel):
    """WebSocket message format"""
    type: str  # telemetry, event, score_update, status
    payload: Dict[str, Any]


# Stress Injection Schemas
class StressInjectRequest(BaseModel):
    """Request to inject a stress event"""
    run_id: UUID
    stress_type: str  # sensor_noise, latency, obstacle, task_conflict
    severity: str = "medium"  # low, medium, high, critical
    duration: Optional[int] = None  # seconds
    parameters: Dict[str, Any] = {}


# Scenario Schemas
class ScenarioCreate(BaseModel):
    """Schema for creating a scenario"""
    name: str
    description: Optional[str] = None
    config: Dict[str, Any] = {}


class ScenarioResponse(BaseModel):
    """Schema for scenario response"""
    id: UUID
    name: str
    description: Optional[str]
    config: Dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True


# Chaos Injection Schemas (for disaster-grade scenario testing)
class ChaosScenarioInjectRequest(BaseModel):
    """Request to inject a chaos scenario by ID"""
    run_id: UUID
    scenario_id: str  # e.g., "PWR-03", "NET-01", "ENV-05"
    severity: Optional[str] = None  # Override scenario default severity
    parameters: Dict[str, Any] = {}  # Scenario-specific parameters


class ChaosScenarioChainRequest(BaseModel):
    """Request to inject multiple scenarios in sequence"""
    run_id: UUID
    scenario_chain: List[Dict[str, Any]]  # List of {scenario_id, delay, duration}


class ChaosScenarioResponse(BaseModel):
    """Response for chaos scenario injection"""
    status: str
    run_id: str
    scenario_id: str
    injected_stresses: List[str]  # List of stress types injected
    severity: str
