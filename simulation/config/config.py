"""
Configuration for robot simulation
"""
import os
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()


class RobotConfig(BaseModel):
    """Robot configuration"""

    # Robot identity
    robot_id: str = "robot_001"

    # Backend connection
    backend_url: str = os.getenv("BACKEND_URL", "ws://localhost:8000")
    backend_api_url: str = os.getenv("BACKEND_API_URL", "http://localhost:8000")

    # OpenAI
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    # Simulation parameters
    timestep: int = 32  # milliseconds
    update_frequency: float = 10.0  # Hz (telemetry updates per second)

    # Robot physical parameters
    max_speed: float = 2.0  # m/s
    wheel_radius: float = 0.05  # meters
    axle_length: float = 0.3  # meters

    # Sensor parameters
    proximity_sensors: int = 8
    camera_width: int = 320
    camera_height: int = 240

    # Decision parameters
    planning_horizon: float = 5.0  # seconds
    replan_interval: float = 1.0  # seconds
    confidence_threshold: float = 0.7

    # Stress injection (applied by backend)
    sensor_noise_level: float = 0.0  # 0.0-1.0
    communication_delay: float = 0.0  # seconds
    battery_drain_rate: float = 1.0  # normal = 1.0


config = RobotConfig()
