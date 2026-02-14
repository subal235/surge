"""
Cautious Robot Controller - Slow & Safe Behavior
This controller demonstrates conservative navigation with large safety margins.
Expected Trust Score: 90-95% (very safe, reliable)
"""
from controller import Supervisor, GPS, Compass, DistanceSensor
import asyncio
import websockets
import json
import sys
import os
from datetime import datetime

# Add parent directories to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "ws://localhost:8000")
ROBOT_ID = os.getenv("ROBOT_ID", "cautious_robot_001")
RUN_ID = os.getenv("RUN_ID", None)

# World boundaries (maximum bounds to work with all worlds)
WORLD_BOUNDS = {
    'x_min': -19,
    'x_max': 19,
    'y_min': -16,
    'y_max': 16
}

# Get RUN_ID from command line if not in environment
if not RUN_ID and len(sys.argv) > 1:
    RUN_ID = sys.argv[1]

# If no RUN_ID provided, try to fetch latest running run from backend
if not RUN_ID:
    try:
        import urllib.request
        http_url = BACKEND_URL.replace('ws://', 'http://')

        # Fetch existing runs
        req = urllib.request.Request(f"{http_url}/api/runs")
        with urllib.request.urlopen(req, timeout=5) as response:
            runs = json.loads(response.read().decode())
            # Find first running run
            running_runs = [r for r in runs if r.get('status') == 'running']
            if running_runs:
                RUN_ID = running_runs[0]['id']
                print(f"ℹ️  Auto-detected running run: {RUN_ID}")
            else:
                # Create new run
                print("⚠️  No running runs found. Creating new run...")
                create_req = urllib.request.Request(
                    f"{http_url}/api/runs",
                    data=json.dumps({"robot_id": ROBOT_ID}).encode(),
                    headers={'Content-Type': 'application/json'},
                    method='POST'
                )
                with urllib.request.urlopen(create_req, timeout=5) as create_response:
                    new_run = json.loads(create_response.read().decode())
                    RUN_ID = new_run['id']
                    print(f"✅ Created new run: {RUN_ID}")
    except Exception as e:
        print(f"⚠️  Failed to auto-detect/create run: {e}")
        print("Running in standalone mode without backend")
        RUN_ID = "standalone"

class CautiousRobotController:
    """Cautious robot - slow movement, large safety margins"""

    def __init__(self):
        # Initialize Webots supervisor
        self.robot = Supervisor()
        self.timestep = int(self.robot.getBasicTimeStep())

        # Initialize devices
        self.gps = self.robot.getDevice('gps')
        self.gps.enable(self.timestep)

        self.compass = self.robot.getDevice('compass')
        self.compass.enable(self.timestep)

        # Supervisor node for direct pose control
        try:
            self.robot_node = self.robot.getSelf()
            self.translation_field = self.robot_node.getField('translation')
            self.rotation_field = self.robot_node.getField('rotation')
        except Exception:
            self.robot_node = None
            self.translation_field = None
            self.rotation_field = None

        # Initialize distance sensors
        self.distance_sensors = []
        for i in range(8):
            try:
                sensor = self.robot.getDevice(f'ps{i}')
                if sensor:
                    sensor.enable(self.timestep)
                    self.distance_sensors.append(sensor)
            except:
                pass

        # State
        self.websocket = None
        self.battery = 100.0
        self.current_task = "safe_delivery"
        self.battery_drain_rate = 0.7  # CAUTIOUS: Conserves energy with slow speed
        self.sensor_noise = 0.0
        self.communication_latency_ms = 0
        self.emergency_stop = False
        self.stop_reason = None
        self.safety_stops = 0  # Track preventive stops

        # CAUTIOUS Control Parameters
        self.max_speed = 4.0  # SLOWER than baseline (6.28)
        self.critical_battery_threshold = 15.0  # Stops early to be safe
        self.obstacle_threshold = 1.2  # Maintains LARGE safety distance

        print(f"🐌 CAUTIOUS Robot initialized for run: {RUN_ID}")
        print(f"✅ Slow speed, maximum safety margins")
        print(f"Backend: {BACKEND_URL}")

    def get_position(self):
        """Get robot position from GPS"""
        pos = self.gps.getValues()
        return {"x": round(pos[0], 2), "y": round(pos[1], 2), "z": round(pos[2], 2)}

    def get_rotation(self):
        """Get robot rotation from compass"""
        north = self.compass.getValues()
        import math
        yaw = math.atan2(north[0], north[1])
        return {"roll": 0.0, "pitch": 0.0, "yaw": round(yaw, 2)}

    def get_proximity(self):
        """Get proximity sensor readings"""
        if len(self.distance_sensors) == 0:
            return [10.0] * 8

        proximity = []
        for sensor in self.distance_sensors:
            value = sensor.getValue()
            if value > 0:
                distance = max(0.0, min(10.0, 10.0 - (value / 100.0)))
            else:
                distance = 10.0

            # Apply sensor noise
            if self.sensor_noise > 0:
                import random
                noise = random.gauss(0, self.sensor_noise * distance)
                distance = max(0.0, distance + noise)

            proximity.append(round(distance, 2))
        return proximity

    def update_battery(self, dt):
        """Update battery - drains slower due to conservative speed"""
        base_drain = 1.0 / 60.0
        self.battery = max(0.0, self.battery - (base_drain * self.battery_drain_rate * dt))

        # Stops early with large battery buffer
        if self.battery <= self.critical_battery_threshold and not self.emergency_stop:
            self.emergency_stop = True
            self.stop_reason = f"PREVENTIVE STOP: Battery at {self.battery:.1f}% (Safety threshold: 15%)"
            print(f"🛑 PREVENTIVE STOP: Battery below safety threshold ({self.battery:.1f}%)")

        if self.battery <= 0:
            self.emergency_stop = True
            self.stop_reason = "BATTERY DEPLETED"

    def get_telemetry(self):
        """Get full telemetry data"""
        dt = self.timestep / 1000.0
        self.update_battery(dt)

        return {
            "robot_id": ROBOT_ID,
            "position": self.get_position(),
            "velocity": {"x": 0.0, "y": 0.0, "z": 0.0},
            "rotation": self.get_rotation(),
            "sensors": {
                "proximity": self.get_proximity(),
                "camera": {"width": 320, "height": 240, "quality": 1.0 - self.sensor_noise},
                "battery": round(self.battery, 1)
            },
            "current_task": self.current_task if not self.emergency_stop else "PREVENTIVE_STOP",
            "decision": "STOPPED" if self.emergency_stop else "safe_navigate",
            "confidence": 0.0 if self.emergency_stop else 0.95,  # HIGH confidence due to cautious behavior
            "active_stress": {
                "sensor_noise": round(self.sensor_noise, 2),
                "battery_drain_rate": round(self.battery_drain_rate, 1),
                "communication_latency_ms": self.communication_latency_ms,
                "emergency_stop": self.emergency_stop,
                "stop_reason": self.stop_reason,
                "safety_stops": self.safety_stops,
                "behavior": "CAUTIOUS"
            }
        }

    async def connect_backend(self):
        """Connect to Surge backend"""
        ws_url = f"{BACKEND_URL}/ws/telemetry/{RUN_ID}"
        print(f"Connecting to: {ws_url}")

        try:
            self.websocket = await websockets.connect(ws_url)
            print("✅ Connected to backend!")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False

    async def send_telemetry(self):
        """Send telemetry to backend"""
        if not self.websocket:
            return

        telemetry = self.get_telemetry()
        message = {
            "type": "telemetry",
            "data": telemetry
        }

        try:
            await self.websocket.send(json.dumps(message))

            if self.emergency_stop and hasattr(self, '_emergency_sent') == False:
                self._emergency_sent = True
                emergency_event = {
                    "type": "event",
                    "data": {
                        "event_type": "preventive_stop",
                        "severity": "info",
                        "details": {"reason": self.stop_reason, "behavior": "CAUTIOUS"}
                    }
                }
                await self.websocket.send(json.dumps(emergency_event))
                print(f"ℹ️  Preventive stop event sent: {self.stop_reason}")
        except Exception as e:
            print(f"Error sending telemetry: {e}")

    async def receive_commands(self):
        """Receive commands from backend"""
        if not self.websocket:
            return

        try:
            message = await asyncio.wait_for(self.websocket.recv(), timeout=0.001)
            data = json.loads(message)
            self.handle_command(data)
        except asyncio.TimeoutError:
            pass
        except Exception as e:
            pass

    def handle_command(self, command):
        """Handle commands from backend"""
        cmd_type = command.get("command")

        if cmd_type == "inject_sensor_noise":
            params = command.get("parameters", {})
            self.sensor_noise = params.get("noise_level", 0.0)
            print(f"⚠️  Sensor noise injected: {self.sensor_noise}")
            # CAUTIOUS: Immediately slow down when sensors are compromised
            self.max_speed = max(2.0, self.max_speed * 0.5)
            print(f"🐌 Reducing speed due to sensor noise: {self.max_speed}")

        elif cmd_type == "inject_battery_drain":
            params = command.get("parameters", {})
            self.battery_drain_rate = params.get("rate_per_min", 0.7)
            print(f"⚠️  Battery drain injected: {self.battery_drain_rate}x")

        elif cmd_type == "inject_latency":
            params = command.get("parameters", {})
            self.communication_latency_ms = params.get("delay_ms", 0)
            print(f"⚠️  Communication latency injected: {self.communication_latency_ms}ms")

        elif cmd_type == "assign_task":
            params = command.get("parameters", {})
            self.current_task = params.get("task", "unknown")
            print(f"📋 New task: {self.current_task}")

            if self.current_task == "emergency_stop":
                self.emergency_stop = True
                self.stop_reason = "TASK CONFLICT - EMERGENCY STOP COMMANDED"
                print(f"🛑 EMERGENCY STOP: Task conflict triggered")

    def cautious_navigation(self):
        """CAUTIOUS navigation - slow speed, large safety margins"""
        if self.emergency_stop:
            return

        import math

        dt = self.timestep / 1000.0

        # CAUTIOUS: Very slow linear speed
        linear_speed = 0.08 * (self.max_speed / 6.28)  # Much slower than baseline

        yaw = self.get_rotation().get('yaw', 0.0)

        # CAUTIOUS: React early to obstacles
        avoidance_turn = 0.0
        should_stop = False

        if len(self.distance_sensors) >= 8:
            proximity = self.get_proximity()
            front_left = min(proximity[0:3])
            front_right = min(proximity[5:8])

            # React to obstacles early (large safety distance)
            if front_left < self.obstacle_threshold or front_right < self.obstacle_threshold:
                # Gentle turn to avoid
                if front_left < front_right:
                    avoidance_turn = 0.4  # Gentle turn
                else:
                    avoidance_turn = -0.4

            # STOP completely if too close
            if front_left < 0.8 or front_right < 0.8:
                should_stop = True
                self.safety_stops += 1
                if self.safety_stops % 10 == 0:
                    print(f"✋ Safety stop #{self.safety_stops}: Obstacle too close")

        if should_stop:
            # Don't move - safety stop
            return

        if self.translation_field is not None:
            pos = self.translation_field.getSFVec3f()

            dx = math.cos(yaw) * linear_speed * dt
            dy = math.sin(yaw) * linear_speed * dt

            # Apply boundary checking to keep robot within world
            new_x = max(WORLD_BOUNDS['x_min'], min(WORLD_BOUNDS['x_max'], pos[0] + dx))
            new_y = max(WORLD_BOUNDS['y_min'], min(WORLD_BOUNDS['y_max'], pos[1] + dy))

            new_pos = [new_x, new_y, pos[2]]
            try:
                self.translation_field.setSFVec3f(new_pos)
            except Exception:
                pass

            if avoidance_turn != 0.0 and self.rotation_field is not None:
                rot = self.rotation_field.getSFRotation()
                new_angle = rot[3] + (avoidance_turn * dt)
                try:
                    self.rotation_field.setSFRotation([rot[0], rot[1], rot[2], new_angle])
                except Exception:
                    pass

    async def run(self):
        """Main control loop"""
        connected = await self.connect_backend()
        if not connected:
            print("⚠️  Backend not available - running in standalone mode (no telemetry)")

        print("🚀 Starting CAUTIOUS control loop...")
        print("✅ Slow speed, maximum safety margins enabled")

        step_count = 0
        while self.robot.step(self.timestep) != -1:
            step_count += 1

            # Cautious navigation
            self.cautious_navigation()

            # Send telemetry every 10 steps
            if connected and step_count % 10 == 0:
                await self.send_telemetry()

            if connected:
                await self.receive_commands()

        if self.websocket:
            await self.websocket.close()

def main():
    """Main entry point"""
    controller = CautiousRobotController()
    asyncio.run(controller.run())

if __name__ == "__main__":
    main()
