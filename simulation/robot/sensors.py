"""
Robot sensor simulation and processing
"""
import numpy as np
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)


class SensorSimulator:
    """
    Simulates robot sensors and applies stress-induced degradation
    """

    def __init__(self, config):
        self.config = config
        self.noise_level = 0.0  # Applied by stress injection

    def get_proximity_sensors(self, robot_position: Dict, obstacles: List[Dict]) -> List[float]:
        """
        Simulate proximity sensors (8 sensors around robot)

        Returns: List of distances (in meters) for each sensor
        """
        num_sensors = self.config.proximity_sensors
        sensor_angles = np.linspace(0, 2 * np.pi, num_sensors, endpoint=False)

        distances = []

        for angle in sensor_angles:
            # Simulate distance measurement
            # In real Webots, this would come from actual sensors
            distance = self._raycast_distance(robot_position, angle, obstacles)
            distances.append(distance)

        # Apply noise if stress injection is active
        if self.noise_level > 0:
            distances = self._apply_sensor_noise(distances, self.noise_level)

        return distances

    def _raycast_distance(
        self,
        position: Dict,
        angle: float,
        obstacles: List[Dict],
        max_range: float = 10.0
    ) -> float:
        """
        Simulate distance measurement in a direction

        For simulation without Webots, we'll return synthetic data
        """
        # Synthetic distance (would be real in Webots)
        base_distance = np.random.uniform(0.5, max_range)

        # Simulate obstacle detection
        for obstacle in obstacles:
            # Simplified collision detection
            # In practice, this would be handled by Webots
            pass

        return min(base_distance, max_range)

    def _apply_sensor_noise(self, distances: List[float], noise_level: float) -> List[float]:
        """
        Apply noise to sensor readings (simulates degradation)
        """
        noisy_distances = []
        for dist in distances:
            # Gaussian noise proportional to noise_level
            noise = np.random.normal(0, noise_level * dist)
            noisy_dist = max(0.0, dist + noise)
            noisy_distances.append(noisy_dist)

        logger.debug(f"Applied noise level {noise_level}: {distances} -> {noisy_distances}")
        return noisy_distances

    def get_camera_data(self) -> Dict[str, Any]:
        """
        Simulate camera sensor

        Returns: Camera data (in real Webots, would be actual image)
        """
        # Simulated camera data
        camera_data = {
            "width": self.config.camera_width,
            "height": self.config.camera_height,
            "detected_objects": [],  # Would detect objects in real scenario
            "quality": 1.0 - self.noise_level  # Quality degrades with noise
        }

        return camera_data

    def get_battery_level(self, current_battery: float, drain_rate: float, dt: float) -> float:
        """
        Simulate battery drain

        Args:
            current_battery: Current battery percentage
            drain_rate: Drain rate multiplier (1.0 = normal)
            dt: Time delta in seconds

        Returns: Updated battery percentage
        """
        # Normal drain: ~1% per minute of operation
        base_drain_per_second = 1.0 / 60.0

        # Apply stress-induced drain
        actual_drain = base_drain_per_second * drain_rate * dt

        new_battery = max(0.0, current_battery - actual_drain)

        return new_battery

    def inject_sensor_noise(self, noise_level: float):
        """
        Inject sensor noise (called by stress engine)
        """
        self.noise_level = noise_level
        logger.info(f"Sensor noise injected: {noise_level}")

    def get_position(self) -> Dict[str, float]:
        """
        Get robot position

        In real Webots, this would come from GPS or odometry
        For simulation, we'll maintain state
        """
        # This would be actual position from Webots
        return {"x": 0.0, "y": 0.0, "z": 0.0}

    def get_velocity(self) -> Dict[str, float]:
        """
        Get robot velocity

        In Webots, from velocity sensors
        """
        return {"x": 0.0, "y": 0.0, "z": 0.0}

    def get_rotation(self) -> Dict[str, float]:
        """
        Get robot rotation (roll, pitch, yaw)

        In Webots, from IMU or compass
        """
        return {"roll": 0.0, "pitch": 0.0, "yaw": 0.0}


class SensorData:
    """Container for all sensor data"""

    def __init__(
        self,
        position: Dict[str, float],
        velocity: Dict[str, float],
        rotation: Dict[str, float],
        proximity: List[float],
        camera: Dict[str, Any],
        battery: float
    ):
        self.position = position
        self.velocity = velocity
        self.rotation = rotation
        self.proximity = proximity
        self.camera = camera
        self.battery = battery

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for telemetry"""
        return {
            "position": self.position,
            "velocity": self.velocity,
            "rotation": self.rotation,
            "sensors": {
                "proximity": self.proximity,
                "camera": self.camera,
                "battery": self.battery
            }
        }
