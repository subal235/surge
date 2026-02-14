"""
Webots Controller for Surge Autonomy Platform
Integrates Webots simulation with Surge backend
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
ROBOT_ID = os.getenv("ROBOT_ID", "robot_001")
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

class SurgeWebotsController:
    """Webots controller that connects to Surge backend"""

    def __init__(self):
        # Initialize Webots supervisor (inherits Robot functionality)
        self.robot = Supervisor()
        self.timestep = int(self.robot.getBasicTimeStep())

        # Initialize devices
        self.gps = self.robot.getDevice('gps')
        self.gps.enable(self.timestep)

        self.compass = self.robot.getDevice('compass')
        self.compass.enable(self.timestep)

        # Supervisor node for direct pose control (works if motors/joints are not defined)
        try:
            self.robot_node = self.robot.getSelf()
            self.translation_field = self.robot_node.getField('translation')
            self.rotation_field = self.robot_node.getField('rotation')
        except Exception:
            self.robot_node = None
            self.translation_field = None
            self.rotation_field = None

        # Initialize distance sensors (if available)
        self.distance_sensors = []
        for i in range(8):
            try:
                sensor = self.robot.getDevice(f'ps{i}')
                if sensor:
                    sensor.enable(self.timestep)
                    self.distance_sensors.append(sensor)
            except:
                pass

        # Initialize camera (for first-person view)
        self.camera = None
        try:
            self.camera = self.robot.getDevice('camera')
            if self.camera:
                self.camera.enable(self.timestep)
                print("📹 Camera enabled!")
        except:
            print("⚠️  No camera device found")
            pass  # Sensor not available on this robot

        # State
        self.websocket = None
        self.battery = 100.0
        self.current_task = "pick_item_A"
        self.battery_drain_rate = 1.0
        self.sensor_noise = 0.0
        self.communication_latency_ms = 0
        self.emergency_stop = False
        self.stop_reason = None

        # Control
        self.max_speed = 6.28
        self.critical_battery_threshold = 5.0  # Stop robot at 5% battery

        print(f"🤖 Surge Robot initialized for run: {RUN_ID}")
        print(f"Backend: {BACKEND_URL}")

    def get_position(self):
        """Get robot position from GPS"""
        pos = self.gps.getValues()
        return {"x": round(pos[0], 2), "y": round(pos[1], 2), "z": round(pos[2], 2)}

    def get_rotation(self):
        """Get robot rotation from compass"""
        north = self.compass.getValues()
        # Calculate yaw from compass
        import math
        yaw = math.atan2(north[0], north[1])
        return {"roll": 0.0, "pitch": 0.0, "yaw": round(yaw, 2)}

    def get_proximity(self):
        """Get proximity sensor readings"""
        if len(self.distance_sensors) == 0:
            # No sensors available - return placeholder values
            return [10.0] * 8

        # Convert Webots sensor values to distances (0-10m range)
        proximity = []
        for sensor in self.distance_sensors:
            value = sensor.getValue()
            # Webots distance sensors return higher values for closer objects
            # Convert to distance in meters (0-10 range)
            if value > 0:
                distance = max(0.0, min(10.0, 10.0 - (value / 100.0)))
            else:
                distance = 10.0

            # Apply sensor noise if stress injection is active
            if self.sensor_noise > 0:
                import random
                noise = random.gauss(0, self.sensor_noise * distance)
                distance = max(0.0, distance + noise)

            proximity.append(round(distance, 2))
        return proximity

    def get_camera_image(self):
        """Get camera image as base64 encoded string"""
        if not self.camera:
            return None

        try:
            import base64
            import io
            # Get image from camera
            image_data = self.camera.getImage()
            if image_data:
                width = self.camera.getWidth()
                height = self.camera.getHeight()
                image_bytes = bytes(image_data)
                # Compress to JPEG for smaller size with valid image
                try:
                    from PIL import Image
                    img = Image.frombytes('RGBA', (width, height), image_bytes)
                    img = img.convert('RGB')
                    buf = io.BytesIO()
                    img.save(buf, format='JPEG', quality=50)
                    encoded = base64.b64encode(buf.getvalue()).decode('utf-8')
                    fmt = 'JPEG'
                except ImportError:
                    # Fallback: send full raw BGRA if PIL not available
                    encoded = base64.b64encode(image_bytes).decode('utf-8')
                    fmt = 'BGRA'
                return {
                    "width": width,
                    "height": height,
                    "format": fmt,
                    "data": encoded
                }
        except Exception as e:
            print(f"Camera error: {e}")
            return None

    def update_battery(self, dt):
        """Update battery based on drain rate"""
        base_drain = 1.0 / 60.0  # 1% per minute
        self.battery = max(0.0, self.battery - (base_drain * self.battery_drain_rate * dt))

        # Check for critical battery
        if self.battery <= self.critical_battery_threshold and not self.emergency_stop:
            self.emergency_stop = True
            self.stop_reason = f"CRITICAL BATTERY: {self.battery:.1f}%"
            print(f"🛑 EMERGENCY STOP: Battery critical ({self.battery:.1f}%)")

        # Stop robot if battery is completely depleted
        if self.battery <= 0:
            self.emergency_stop = True
            self.stop_reason = "BATTERY DEPLETED"

    def get_telemetry(self):
        """Get full telemetry data"""
        dt = self.timestep / 1000.0  # Convert to seconds
        self.update_battery(dt)

        # Get camera image (if available)
        camera_data = self.get_camera_image()
        if not camera_data:
            camera_data = {"width": 320, "height": 240, "quality": 1.0 - self.sensor_noise}

        return {
            "robot_id": ROBOT_ID,
            "position": self.get_position(),
            "velocity": {"x": 0.0, "y": 0.0, "z": 0.0},  # TODO: calculate from position delta
            "rotation": self.get_rotation(),
            "sensors": {
                "proximity": self.get_proximity(),
                "camera": camera_data,
                "battery": round(self.battery, 1)
            },
            "current_task": self.current_task if not self.emergency_stop else "EMERGENCY_STOP",
            "decision": "STOPPED" if self.emergency_stop else "navigate",
            "confidence": 0.0 if self.emergency_stop else max(0.0, 1.0 - self.sensor_noise),
            "active_stress": {
                "sensor_noise": round(self.sensor_noise, 2),
                "battery_drain_rate": round(self.battery_drain_rate, 1),
                "communication_latency_ms": self.communication_latency_ms,
                "emergency_stop": self.emergency_stop,
                "stop_reason": self.stop_reason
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

            # Send emergency event if stopped (only once)
            if self.emergency_stop and hasattr(self, '_emergency_sent') == False:
                self._emergency_sent = True
                emergency_event = {
                    "type": "event",
                    "data": {
                        "event_type": "emergency_stop",
                        "severity": "critical",
                        "details": {"reason": self.stop_reason}
                    }
                }
                await self.websocket.send(json.dumps(emergency_event))
                print(f"🚨 Emergency event sent: {self.stop_reason}")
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
            pass  # Ignore other errors

    def handle_command(self, command):
        """Handle commands from backend"""
        cmd_type = command.get("command")

        if cmd_type == "inject_sensor_noise":
            params = command.get("parameters", {})
            self.sensor_noise = params.get("noise_level", 0.0)
            print(f"⚠️  Sensor noise injected: {self.sensor_noise}")

        elif cmd_type == "inject_battery_drain":
            params = command.get("parameters", {})
            self.battery_drain_rate = params.get("rate_per_min", 1.0)
            print(f"⚠️  Battery drain injected: {self.battery_drain_rate}x")

        elif cmd_type == "inject_latency":
            params = command.get("parameters", {})
            self.communication_latency_ms = params.get("delay_ms", 0)
            print(f"⚠️  Communication latency injected: {self.communication_latency_ms}ms")

        elif cmd_type == "assign_task":
            params = command.get("parameters", {})
            self.current_task = params.get("task", "unknown")
            print(f"📋 New task: {self.current_task}")

            # Handle emergency_stop task
            if self.current_task == "emergency_stop":
                self.emergency_stop = True
                self.stop_reason = "TASK CONFLICT - EMERGENCY STOP COMMANDED"
                print(f"🛑 EMERGENCY STOP: Task conflict triggered")

    def simple_navigation(self):
        """Simple forward/avoid navigation"""
        # Emergency stop - halt all movement
        if self.emergency_stop:
            return

        import math

        # Get time delta
        dt = self.timestep / 1000.0

        # Desired linear speed (m/s)
        linear_speed = 0.2 * (self.max_speed / 6.28)

        # Determine heading from compass
        yaw = self.get_rotation().get('yaw', 0.0)

        # Obstacle avoidance if sensors available
        avoidance_turn = 0.0
        if len(self.distance_sensors) >= 8:
            proximity = self.get_proximity()
            front_left = min(proximity[0:3])
            front_right = min(proximity[5:8])
            if front_left < 0.5 or front_right < 0.5:
                # Turn away from nearest obstacle
                if front_left < front_right:
                    avoidance_turn = 0.8
                else:
                    avoidance_turn = -0.8

        # If we have supervisor control over the node, update its translation/rotation
        if self.translation_field is not None:
            pos = self.translation_field.getSFVec3f()

            # Compute forward displacement in world frame using yaw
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

            # Apply a small rotation when avoiding
            if avoidance_turn != 0.0 and self.rotation_field is not None:
                rot = self.rotation_field.getSFRotation()
                # rot is [x,y,z,angle]; modify angle slightly
                new_angle = rot[3] + (avoidance_turn * dt)
                try:
                    self.rotation_field.setSFRotation([rot[0], rot[1], rot[2], new_angle])
                except Exception:
                    pass
        else:
            # No supervisor node — nothing to move
            pass

    async def run(self):
        """Main control loop"""
        # Connect to backend
        connected = await self.connect_backend()
        if not connected:
            print("⚠️  Backend not available - running in standalone mode (no telemetry)")

        print("🚀 Starting control loop...")

        # Main loop
        step_count = 0
        while self.robot.step(self.timestep) != -1:
            step_count += 1

            # Simple navigation
            self.simple_navigation()

            # Send telemetry every 10 steps (~0.3 seconds), only if connected
            if connected and step_count % 10 == 0:
                await self.send_telemetry()

            # Check for commands
            if connected:
                await self.receive_commands()

        # Cleanup
        if self.websocket:
            await self.websocket.close()

def main():
    """Main entry point"""
    controller = SurgeWebotsController()
    asyncio.run(controller.run())

if __name__ == "__main__":
    main()
