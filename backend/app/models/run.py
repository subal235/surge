"""
Database models for simulation runs
"""
from sqlalchemy import Column, String, Float, DateTime, Text, Integer, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base


class Run(Base):
    """Simulation run"""
    __tablename__ = "runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scenario_id = Column(UUID(as_uuid=True), nullable=True)
    robot_id = Column(String(100), nullable=False, default="robot_001")

    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)

    status = Column(String(50), default="running")  # running, completed, failed
    trust_score = Column(Float, nullable=True)
    recommendation = Column(String(100), nullable=True)

    # Relationships
    telemetry = relationship("Telemetry", back_populates="run", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="run", cascade="all, delete-orphan")
    scores = relationship("Score", back_populates="run", cascade="all, delete-orphan")


class Telemetry(Base):
    """Real-time robot telemetry"""
    __tablename__ = "telemetry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id", ondelete="CASCADE"))

    timestamp = Column(DateTime, default=datetime.utcnow)
    robot_id = Column(String(100), nullable=False)

    # Robot state
    position = Column(JSON)  # {x, y, z}
    velocity = Column(JSON)  # {x, y, z}
    rotation = Column(JSON)  # {roll, pitch, yaw}

    # Sensors
    sensors = Column(JSON)  # {camera, proximity, lidar, battery, etc.}

    # Decision making
    current_task = Column(String(255), nullable=True)
    decision = Column(String(255), nullable=True)
    confidence = Column(Float, nullable=True)

    # Active stress tracking (real-time stress impact)
    active_stress = Column(JSON, nullable=True)  # {sensor_noise, battery_drain_rate, etc.}

    # Relationship
    run = relationship("Run", back_populates="telemetry")


class Event(Base):
    """Failure events and stress injections"""
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id", ondelete="CASCADE"))

    timestamp = Column(DateTime, default=datetime.utcnow)
    event_type = Column(String(100), nullable=False)  # sensor_noise, latency, obstacle, etc.
    severity = Column(String(20), default="medium")  # low, medium, high, critical

    details = Column(JSON)  # Additional event-specific data

    # Relationship
    run = relationship("Run", back_populates="events")


class Score(Base):
    """Autonomy scoring results"""
    __tablename__ = "scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(UUID(as_uuid=True), ForeignKey("runs.id", ondelete="CASCADE"))

    # Score dimensions
    safety_score = Column(Float, default=0.0)
    recovery_score = Column(Float, default=0.0)
    efficiency_score = Column(Float, default=0.0)
    communication_score = Column(Float, default=0.0)

    # Overall
    overall_score = Column(Float, default=0.0)
    recommendation = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    run = relationship("Run", back_populates="scores")


class Scenario(Base):
    """Test scenarios"""
    __tablename__ = "scenarios"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    # Scenario configuration
    config = Column(JSON)  # {duration, stress_events, environment_settings, etc.}

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
