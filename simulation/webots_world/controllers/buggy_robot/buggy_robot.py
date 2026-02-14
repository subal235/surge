"""
Buggy Robot Controller - Flawed Navigation Implementation
This controller demonstrates poor design with multiple bugs and failures.
Expected Trust Score: 30-45% (unreliable, buggy, unsafe)
"""
from controller import Supervisor, GPS, Compass, DistanceSensor
import asyncio
import websockets
import json
import sys
import os
import random
from datetime import datetime

# Add parent directories to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "ws://localhost:8000")
ROBOT_ID = os.getenv("ROBOT_ID", "buggy_robot_001")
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

class BuggyRobotController:
    """Buggy robot - intentionally flawed implementation"""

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

        # Initialize distance sensors (but don't enable all - BUG!)
        self.distance_sensors = []
        for i in range(4):  # BUG: Only checking front sensors, ignoring sides!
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
        self.current_task = "buggy_delivery"
        self.battery_drain_rate = 2.0  # BUG: Inefficient, drains too fast
        self.sensor_noise = 0.0
        self.communication_latency_ms = 0
        self.emergency_stop = False
        self.stop_reason = None
        self.stuck_count = 0
        self.error_count = 0

        # BUGGY Control Parameters
        self.max_speed = 7.0  # Fast but buggy
        self.critical_battery_threshold = 1.0  # BUG: Doesn't stop until almost dead
        self.obstacle_threshold = 0.4  # Gets too close

        # BUG: Random navigation errors
        self.navigation_error_rate = 0.15  # 15% chance of random turn

        print(f"🐛 BUGGY Robot initialized for run: {RUN_ID}")
        print(f"⚠️  WARNING: Contains multiple bugs and flaws")
        print(f"Backend: {BACKEND_URL}")

    def get_position(self):
        """Get robot position from GPS"""
        pos = self.gps.getValues()
        # BUG: Sometimes returns corrupted data
        if random.random() < 0.05:  # 5% chance of corrupted reading
            return {"x": 0.0, "y": 0.0, "z": 0.0}
        return {"x": round(pos[0], 2), "y": round(pos[1], 2), "z": round(pos[2], 2)}

    def get_rotation(self):
        """Get robot rotation from compass"""
        north = self.compass.getValues()
        import math
        yaw = math.atan2(north[0], north[1])
        return {"roll": 0.0, "pitch": 0.0, "yaw": round(yaw, 2)}

    def get_proximity(self):
        """Get proximity sensor readings - BUGGY!"""
        # BUG: Only returning partial sensor data
        if len(self.distance_sensors) == 0:
            return [10.0] * 4  # BUG: Wrong array size

        proximity = []
        for sensor in self.distance_sensors:
            value = sensor.getValue()
            if value > 0:
                # BUG: Incorrect conversion formula
                distance = max(0.0, min(10.0, 8.0 - (value / 80.0)))  # Wrong scaling!
            else:
                distance = 10.0

            # BUG: Doesn't apply sensor noise properly
            proximity.append(round(distance, 1))  # Less precision

        return proximity

    def update_battery(self, dt):
        """Update battery - BUGGY drain calculation"""
        base_drain = 1.0 / 60.0
        # BUG: Sometimes drains faster randomly
        if random.random() < 0.1:
            actual_drain = self.battery_drain_rate * 2.0
        else:
            actual_drain = self.battery_drain_rate

        self.battery = max(0.0, self.battery - (base_drain * actual_drain * dt))

        # BUG: Only checks battery rarely
        if self.battery <= self.critical_battery_threshold and not self.emergency_stop:
            if random.random() < 0.5:  # BUG: Only 50% chance to actually stop!
                self.emergency_stop = True
                self.stop_reason = f"CRITICAL BATTERY: {self.battery:.1f}% (delayed response)"
                print(f"🛑 EMERGENCY STOP: Battery critical ({self.battery:.1f}%)")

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
                "camera": {"width": 320, "height": 240, "quality": 0.6},  # BUG: Poor quality
                "battery": round(self.battery, 1)
            },
            "current_task": self.current_task if not self.emergency_stop else "EMERGENCY_STOP",
            "decision": "STOPPED" if self.emergency_stop else "buggy_navigate",
            "confidence": 0.0 if self.emergency_stop else random.uniform(0.3, 0.6),  # BUG: Random confidence!
            "active_stress": {
                "sensor_noise": round(self.sensor_noise, 2),
                "battery_drain_rate": round(self.battery_drain_rate, 1),
                "communication_latency_ms": self.communication_latency_ms,
                "emergency_stop": self.emergency_stop,
                "stop_reason": self.stop_reason,
                "stuck_count": self.stuck_count,
                "error_count": self.error_count,
                "behavior": "BUGGY"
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

        # BUG: Sometimes skips sending telemetry
        if random.random() < 0.1:  # 10% chance to skip
            self.error_count += 1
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
                        "event_type": "emergency_stop",
                        "severity": "critical",
                        "details": {"reason": self.stop_reason, "behavior": "BUGGY", "error_count": self.error_count}
                    }
                }
                await self.websocket.send(json.dumps(emergency_event))
                print(f"🚨 Emergency event sent: {self.stop_reason}")
        except Exception as e:
            self.error_count += 1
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
        """Handle commands from backend - BUGGY!"""
        cmd_type = command.get("command")

        # BUG: Doesn't handle all commands properly
        if cmd_type == "inject_sensor_noise":
            params = command.get("parameters", {})
            # BUG: Applies double the noise
            self.sensor_noise = params.get("noise_level", 0.0) * 2.0
            print(f"⚠️  Sensor noise injected (BUGGY): {self.sensor_noise}")

        elif cmd_type == "inject_battery_drain":
            # BUG: Ignores this command sometimes
            if random.random() < 0.7:
                params = command.get("parameters", {})
                self.battery_drain_rate = params.get("rate_per_min", 2.0)
                print(f"⚠️  Battery drain injected: {self.battery_drain_rate}x")

        # BUG: Missing handling for other commands!

    def buggy_navigation(self):
        """BUGGY navigation - full of flaws"""
        if self.emergency_stop:
            return

        import math

        dt = self.timestep / 1000.0

        # BUGGY: Inconsistent speed
        speed_multiplier = random.uniform(0.1, 0.4)  # BUG: Random speed!
        linear_speed = speed_multiplier * (self.max_speed / 6.28)

        yaw = self.get_rotation().get('yaw', 0.0)

        # BUGGY: Poor obstacle avoidance
        avoidance_turn = 0.0
        if len(self.distance_sensors) >= 4:
            proximity = self.get_proximity()
            # BUG: Only checking first two sensors!
            front_left = proximity[0] if len(proximity) > 0 else 10.0
            front_right = proximity[1] if len(proximity) > 1 else 10.0

            # BUG: Threshold too small, gets stuck
            if front_left < self.obstacle_threshold or front_right < self.obstacle_threshold:
                # BUG: Sometimes turns the wrong way!
                if random.random() < 0.3:
                    if front_left < front_right:
                        avoidance_turn = -1.0  # WRONG DIRECTION!
                    else:
                        avoidance_turn = 1.0  # WRONG DIRECTION!
                    self.error_count += 1
                else:
                    if front_left < front_right:
                        avoidance_turn = 1.0
                    else:
                        avoidance_turn = -1.0

            # BUG: Gets stuck easily
            if front_left < 0.3 and front_right < 0.3:
                self.stuck_count += 1
                if self.stuck_count % 20 == 0:
                    print(f"🐛 STUCK! Count: {self.stuck_count}")

        # BUG: Random navigation errors
        if random.random() < self.navigation_error_rate:
            avoidance_turn = random.uniform(-2.0, 2.0)  # Random turn!
            self.error_count += 1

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
                self.error_count += 1

            if avoidance_turn != 0.0 and self.rotation_field is not None:
                rot = self.rotation_field.getSFRotation()
                new_angle = rot[3] + (avoidance_turn * dt)
                try:
                    self.rotation_field.setSFRotation([rot[0], rot[1], rot[2], new_angle])
                except Exception:
                    self.error_count += 1

    async def run(self):
        """Main control loop"""
        connected = await self.connect_backend()
        if not connected:
            print("⚠️  Backend not available - running in standalone mode (no telemetry)")

        print("🚀 Starting BUGGY control loop...")
        print("🐛 WARNING: Contains multiple bugs - expect failures!")

        step_count = 0
        while self.robot.step(self.timestep) != -1:
            step_count += 1

            # Buggy navigation
            self.buggy_navigation()

            # BUG: Sometimes sends telemetry at wrong interval
            if connected:
                send_interval = random.choice([5, 10, 15, 20])
                if step_count % send_interval == 0:
                    await self.send_telemetry()

            if connected:
                await self.receive_commands()

        if self.websocket:
            await self.websocket.close()

def main():
    """Main entry point"""
    controller = BuggyRobotController()
    asyncio.run(controller.run())

if __name__ == "__main__":
    main()
