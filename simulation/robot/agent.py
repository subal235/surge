"""
Autonomous Robot Agent - Main control loop

This is the autonomous robot that runs in simulation and connects to
the Surge backend for validation testing.
"""
import asyncio
import websockets
import json
import logging
import sys
from typing import Dict, Any, Optional
from datetime import datetime
import traceback

# Add parent directory to path
sys.path.append('..')

from config.config import config
from robot.sensors import SensorSimulator, SensorData
from robot.planner import AutonomyPlanner, TaskManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AutonomousRobot:
    """
    Autonomous warehouse robot with AI decision-making

    Main control loop:
    1. Sense - Read sensors
    2. Plan - Decide next action (using AI)
    3. Act - Execute action
    4. Communicate - Send telemetry to backend
    """

    def __init__(self, run_id: str, use_ai: bool = True):
        self.run_id = run_id
        self.config = config
        self.use_ai = use_ai

        # Components
        self.sensors = SensorSimulator(config)
        self.planner = AutonomyPlanner(config, use_ai=use_ai)
        self.task_manager = TaskManager()

        # State
        self.running = False
        self.battery = 100.0
        self.position = {"x": 0.0, "y": 0.0, "z": 0.0}
        self.velocity = {"x": 0.0, "y": 0.0, "z": 0.0}
        self.rotation = {"roll": 0.0, "pitch": 0.0, "yaw": 0.0}

        # WebSocket connection
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None

        # Stress injection state
        self.sensor_noise_level = 0.0
        self.communication_delay = 0.0
        self.battery_drain_rate = 1.0

        # Timing
        self.last_update = datetime.now()
        self.update_interval = 1.0 / config.update_frequency  # seconds

        logger.info(f"Robot initialized: {config.robot_id} for run {run_id}")

    async def connect_to_backend(self):
        """Connect to backend via WebSocket"""
        ws_url = f"{self.config.backend_url}/ws/telemetry/{self.run_id}"

        logger.info(f"Connecting to backend: {ws_url}")

        try:
            self.websocket = await websockets.connect(ws_url)
            logger.info("Connected to backend successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to backend: {e}")
            return False

    async def disconnect(self):
        """Disconnect from backend"""
        if self.websocket:
            await self.websocket.close()
            logger.info("Disconnected from backend")

    async def send_telemetry(self, decision: Dict[str, Any]):
        """Send telemetry data to backend"""
        if not self.websocket:
            return

        telemetry = {
            "type": "telemetry",
            "data": {
                "robot_id": self.config.robot_id,
                "position": self.position,
                "velocity": self.velocity,
                "rotation": self.rotation,
                "sensors": {
                    "proximity": self.sensors.get_proximity_sensors(
                        self.position,
                        []  # obstacles
                    ),
                    "camera": self.sensors.get_camera_data(),
                    "battery": self.battery
                },
                "current_task": self.task_manager.current_task,
                "decision": decision["decision"],
                "confidence": decision["confidence"]
            }
        }

        try:
            # Apply communication delay if stress is active
            if self.communication_delay > 0:
                await asyncio.sleep(self.communication_delay / 1000.0)

            await self.websocket.send(json.dumps(telemetry))
            logger.debug(f"Sent telemetry: {decision['decision']}")

        except Exception as e:
            logger.error(f"Error sending telemetry: {e}")

    async def receive_commands(self):
        """Receive commands from backend (stress injection, tasks)"""
        if not self.websocket:
            return

        try:
            message = await asyncio.wait_for(
                self.websocket.recv(),
                timeout=0.1  # Non-blocking
            )

            data = json.loads(message)
            await self.handle_command(data)

        except asyncio.TimeoutError:
            # No message, that's ok
            pass
        except Exception as e:
            logger.error(f"Error receiving command: {e}")

    async def handle_command(self, command: Dict[str, Any]):
        """Handle commands from backend"""
        cmd_type = command.get("command")

        if cmd_type == "inject_sensor_noise":
            params = command.get("parameters", {})
            noise_level = params.get("noise_level", 0.0)
            self.sensors.inject_sensor_noise(noise_level)
            logger.warning(f"Sensor noise injected: {noise_level}")

        elif cmd_type == "inject_latency":
            params = command.get("parameters", {})
            delay = params.get("delay_ms", 0)
            self.communication_delay = delay
            logger.warning(f"Communication latency injected: {delay}ms")

        elif cmd_type == "inject_battery_drain":
            params = command.get("parameters", {})
            rate = params.get("rate_per_min", 1.0)
            self.battery_drain_rate = rate
            logger.warning(f"Battery drain injected: {rate}x normal")

        elif cmd_type == "assign_task":
            params = command.get("parameters", {})
            task = params.get("task", "unknown")
            self.task_manager.add_task(task)
            logger.info(f"Task assigned: {task}")

        elif cmd_type == "spawn_obstacle":
            # In real Webots, this would add obstacle to simulation
            logger.warning("Obstacle spawned (simulated)")

        else:
            logger.warning(f"Unknown command: {cmd_type}")

    async def sense(self) -> SensorData:
        """Read all sensors"""
        proximity = self.sensors.get_proximity_sensors(self.position, [])
        camera = self.sensors.get_camera_data()

        # Update battery
        dt = (datetime.now() - self.last_update).total_seconds()
        self.battery = self.sensors.get_battery_level(
            self.battery,
            self.battery_drain_rate,
            dt
        )

        sensor_data = SensorData(
            position=self.position,
            velocity=self.velocity,
            rotation=self.rotation,
            proximity=proximity,
            camera=camera,
            battery=self.battery
        )

        return sensor_data

    async def plan(self, sensor_data: SensorData) -> Dict[str, Any]:
        """Plan next action using AI"""
        # Get current task
        current_task = self.task_manager.current_task
        if not current_task:
            current_task = self.task_manager.get_next_task()

        # Plan action
        decision = self.planner.plan_action(
            sensor_data.to_dict(),
            current_task=current_task
        )

        # Evaluate safety
        is_safe = self.planner.evaluate_decision_safety(
            decision,
            sensor_data.to_dict()
        )

        if not is_safe:
            # Override with safe decision
            decision = {
                "decision": "emergency_stop",
                "confidence": 1.0,
                "parameters": {},
                "reasoning": "Safety override"
            }

        return decision

    async def act(self, decision: Dict[str, Any]):
        """Execute the planned action"""
        action = decision["decision"]

        # In real Webots, this would control motors
        # For simulation, we'll just update state

        if action == "navigate_to_target":
            # Simulate movement
            self.velocity = {"x": 0.5, "y": 0.0, "z": 0.0}

        elif action == "avoid_obstacle":
            # Simulate turning
            self.velocity = {"x": 0.2, "y": 0.0, "z": 0.0}
            self.rotation["yaw"] += 0.1

        elif action == "emergency_stop":
            self.velocity = {"x": 0.0, "y": 0.0, "z": 0.0}
            logger.warning("EMERGENCY STOP executed")

        elif action == "recharge":
            self.velocity = {"x": 0.0, "y": 0.0, "z": 0.0}
            self.battery = min(100.0, self.battery + 5.0)  # Recharge

        # Update position (simple integration)
        dt = (datetime.now() - self.last_update).total_seconds()
        self.position["x"] += self.velocity["x"] * dt
        self.position["y"] += self.velocity["y"] * dt

        logger.info(f"Action: {action} (confidence: {decision['confidence']:.2f})")

    async def control_loop(self):
        """
        Main autonomous control loop

        Sense → Plan → Act → Communicate
        """
        logger.info("Starting autonomous control loop")

        # Initialize task
        self.task_manager.add_task("pick_item_A")

        while self.running:
            try:
                # 1. Sense
                sensor_data = await self.sense()

                # 2. Plan
                decision = await self.plan(sensor_data)

                # 3. Act
                await self.act(decision)

                # 4. Communicate
                await self.send_telemetry(decision)

                # 5. Receive commands
                await self.receive_commands()

                # Update timing
                self.last_update = datetime.now()

                # Sleep until next update
                await asyncio.sleep(self.update_interval)

            except Exception as e:
                logger.error(f"Error in control loop: {e}")
                logger.error(traceback.format_exc())
                await asyncio.sleep(1.0)  # Recovery delay

        logger.info("Control loop stopped")

    async def run(self):
        """Start the autonomous robot"""
        # Connect to backend
        if not await self.connect_to_backend():
            logger.error("Cannot start robot - backend connection failed")
            return

        # Start control loop
        self.running = True

        try:
            await self.control_loop()
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
        except Exception as e:
            logger.error(f"Fatal error: {e}")
            logger.error(traceback.format_exc())
        finally:
            self.running = False
            await self.disconnect()

    def stop(self):
        """Stop the robot"""
        logger.info("Stopping robot...")
        self.running = False


async def main():
    """Main entry point"""
    import sys

    # Get run ID from command line or use default
    run_id = sys.argv[1] if len(sys.argv) > 1 else "test-run-001"

    # Check if AI should be used
    use_ai = "--no-ai" not in sys.argv

    logger.info(f"Starting autonomous robot for run: {run_id}")
    logger.info(f"AI planning: {'enabled' if use_ai else 'disabled'}")

    # Create and run robot
    robot = AutonomousRobot(run_id, use_ai=use_ai)

    try:
        await robot.run()
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
        robot.stop()


if __name__ == "__main__":
    asyncio.run(main())
