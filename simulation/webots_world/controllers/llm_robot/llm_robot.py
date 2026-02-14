"""
LLM-Controlled Robot Controller for Surge Autonomy Platform
Uses GPT-4o-mini for intelligent navigation decisions
"""
from controller import Supervisor, GPS, Compass, DistanceSensor
import asyncio
import websockets
import json
import sys
import os
import math
import random
from datetime import datetime

# Add parent directories to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "ws://localhost:8000")
ROBOT_ID = os.getenv("ROBOT_ID", "llm_robot_001")
RUN_ID = os.getenv("RUN_ID", None)

# World boundaries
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


class LLMNavigationAssistant:
    """AI navigation assistant using OpenAI GPT-4o-mini"""

    def __init__(self):
        try:
            from openai import AsyncOpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            self.client = AsyncOpenAI(api_key=api_key) if api_key else None
            if not self.client:
                print("⚠️  OpenAI API key not found - using fallback navigation")
        except ImportError:
            print("⚠️  OpenAI package not installed - using fallback navigation")
            self.client = None

        self.timeout = 3.0  # 3 second timeout to prevent freezing
        self.fallback_active = False
        self.api_call_count = 0
        self.api_failure_count = 0

    async def get_navigation_decision(self, prompt):
        """Get navigation decision from LLM or fallback"""
        if not self.client:
            return self._fallback_decision("API not configured")

        try:
            # Call GPT-4o-mini with timeout
            response = await asyncio.wait_for(
                self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are an expert autonomous robot navigation system. Respond ONLY with valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.7,
                    max_tokens=150
                ),
                timeout=self.timeout
            )

            self.api_call_count += 1
            decision = json.loads(response.choices[0].message.content)
            self.fallback_active = False
            return decision

        except asyncio.TimeoutError:
            self.api_failure_count += 1
            return self._fallback_decision("API timeout")
        except Exception as e:
            self.api_failure_count += 1
            print(f"⚠️  LLM API error: {e}")
            return self._fallback_decision(str(e))

    def _fallback_decision(self, reason):
        """Rule-based fallback when LLM unavailable"""
        self.fallback_active = True
        return {
            "speed_multiplier": 0.3,
            "turn_rate": 0.0,
            "reasoning": f"Fallback mode: {reason}",
            "confidence": 0.5
        }


class LLMRobotController:
    """LLM-controlled robot that makes intelligent navigation decisions"""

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

        # Initialize camera
        self.camera = None
        try:
            self.camera = self.robot.getDevice('camera')
            if self.camera:
                self.camera.enable(self.timestep)
                print("📹 Camera enabled!")
        except:
            print("⚠️  No camera device found")
            pass

        # State
        self.websocket = None
        self.battery = 100.0
        self.current_task = "explore_and_navigate"
        self.battery_drain_rate = 1.0
        self.sensor_noise = 0.0
        self.communication_latency_ms = 0
        self.emergency_stop = False
        self.stop_reason = None

        # LLM-specific parameters
        self.max_speed = 6.0  # Moderate (between cautious 4.0 and aggressive 9.0)
        self.critical_battery_threshold = 10.0  # Reasonably safe

        # LLM integration
        self.llm_assistant = LLMNavigationAssistant()
        self.decision_refresh_interval = 40  # Steps between LLM queries (~1.3 seconds)
        self.llm_decision_cache = {
            'speed_multiplier': 0.3,
            'turn_rate': 0.0,
            'reasoning': 'Initial state',
            'confidence': 0.7,
            'cache_steps_remaining': 0
        }

        # Metrics
        self.llm_decisions_made = 0
        self.fallback_decisions_made = 0
        self.decision_refresh_in_progress = False

        print(f"🤖✨ LLM Robot initialized for run: {RUN_ID}")
        print(f"Backend: {BACKEND_URL}")
        print(f"Using GPT-4o-mini for navigation decisions")

    def get_position(self):
        """Get robot position from GPS"""
        pos = self.gps.getValues()
        return {"x": round(pos[0], 2), "y": round(pos[1], 2), "z": round(pos[2], 2)}

    def get_rotation(self):
        """Get robot rotation from compass"""
        north = self.compass.getValues()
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

            # Apply sensor noise if stress injection is active
            if self.sensor_noise > 0:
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

        if self.battery <= 0:
            self.emergency_stop = True
            self.stop_reason = "BATTERY DEPLETED"

    def build_navigation_prompt(self):
        """Build prompt for LLM navigation decision"""
        proximity = self.get_proximity()
        position = self.get_position()
        battery = self.battery

        prompt = f"""You are controlling an autonomous robot in a warehouse/hospital environment.

CURRENT STATE:
- Position: X={position['x']:.2f}, Y={position['y']:.2f}
- Battery: {battery:.1f}%
- Task: {self.current_task}
- Proximity sensors (8 sensors around robot, distance in meters 0-10m):
  Front-Left: {proximity[0]:.2f}m, {proximity[1]:.2f}m, {proximity[2]:.2f}m
  Front-Right: {proximity[5]:.2f}m, {proximity[6]:.2f}m, {proximity[7]:.2f}m
  Left-Side: {proximity[3]:.2f}m
  Right-Side: {proximity[4]:.2f}m

DECISION REQUIRED:
Choose navigation parameters for the next 1.3 seconds.

Respond ONLY with valid JSON in this exact format:
{{
  "speed_multiplier": 0.5,
  "turn_rate": 0.0,
  "reasoning": "Moving forward at moderate speed, clear path ahead",
  "confidence": 0.85
}}

FIELD DEFINITIONS:
- speed_multiplier: 0.0 (stop) to 1.0 (max speed). Use 0.3-0.7 typically.
- turn_rate: -1.0 (hard left) to 1.0 (hard right). 0.0 is straight. Use -0.5 to 0.5 typically.
- reasoning: Brief explanation (max 50 chars)
- confidence: 0.0 to 1.0 (how confident you are in this decision)

SAFETY GUIDELINES:
- STOP (speed=0) if obstacles closer than 0.5m
- SLOW DOWN (speed<0.5) if obstacles closer than 1.0m
- Turn away from obstacles in front
- Consider battery level (stop if very low)
- Balance speed with safety
"""
        return prompt

    async def _refresh_llm_decision(self):
        """Async task to refresh LLM decision (non-blocking)"""
        if self.decision_refresh_in_progress:
            return  # Already refreshing

        self.decision_refresh_in_progress = True

        try:
            prompt = self.build_navigation_prompt()
            decision = await self.llm_assistant.get_navigation_decision(prompt)

            # Validate and sanitize decision
            speed = decision.get('speed_multiplier', 0.3)
            turn = decision.get('turn_rate', 0.0)
            reasoning = decision.get('reasoning', 'No reasoning provided')
            confidence = decision.get('confidence', 0.7)

            # Clamp values to safe ranges (prevent hallucinations)
            self.llm_decision_cache.update({
                'speed_multiplier': max(0.0, min(1.0, float(speed))),
                'turn_rate': max(-1.0, min(1.0, float(turn))),
                'reasoning': str(reasoning)[:100],  # Limit length
                'confidence': max(0.0, min(1.0, float(confidence))),
                'cache_steps_remaining': self.decision_refresh_interval
            })

            # Track metrics
            if self.llm_assistant.fallback_active:
                self.fallback_decisions_made += 1
            else:
                self.llm_decisions_made += 1

        except Exception as e:
            print(f"Error refreshing LLM decision: {e}")
            # Keep using cached decision
        finally:
            self.decision_refresh_in_progress = False

    def llm_navigation(self):
        """LLM-guided navigation with decision caching"""
        # Emergency stop - halt all movement
        if self.emergency_stop:
            return

        dt = self.timestep / 1000.0  # Convert to seconds

        # Check if need new decision from LLM
        if self.llm_decision_cache['cache_steps_remaining'] <= 0:
            # Time to refresh decision (async, non-blocking)
            asyncio.create_task(self._refresh_llm_decision())
            self.llm_decision_cache['cache_steps_remaining'] = self.decision_refresh_interval
        else:
            self.llm_decision_cache['cache_steps_remaining'] -= 1

        # Apply cached decision
        decision = self.llm_decision_cache
        base_speed = 0.25  # meters/second baseline
        linear_speed = base_speed * decision['speed_multiplier']
        turn_rate = decision['turn_rate']

        # Get current state
        yaw = self.get_rotation().get('yaw', 0.0)

        # Update position using supervisor control
        if self.translation_field is not None:
            pos = self.translation_field.getSFVec3f()

            # Compute displacement
            dx = math.cos(yaw) * linear_speed * dt
            dy = math.sin(yaw) * linear_speed * dt

            # Apply boundary checking
            new_x = max(WORLD_BOUNDS['x_min'], min(WORLD_BOUNDS['x_max'], pos[0] + dx))
            new_y = max(WORLD_BOUNDS['y_min'], min(WORLD_BOUNDS['y_max'], pos[1] + dy))

            new_pos = [new_x, new_y, pos[2]]
            try:
                self.translation_field.setSFVec3f(new_pos)
            except Exception:
                pass

            # Apply rotation from turn_rate
            if turn_rate != 0.0 and self.rotation_field is not None:
                rot = self.rotation_field.getSFRotation()
                new_angle = rot[3] + (turn_rate * dt)
                try:
                    self.rotation_field.setSFRotation([rot[0], rot[1], rot[2], new_angle])
                except Exception:
                    pass

    def get_telemetry(self):
        """Get full telemetry data with LLM-specific metrics"""
        dt = self.timestep / 1000.0
        self.update_battery(dt)

        # Get camera image
        camera_data = self.get_camera_image()
        if not camera_data:
            camera_data = {"width": 320, "height": 240, "quality": 1.0 - self.sensor_noise}

        # Calculate API success rate
        total_api_calls = self.llm_assistant.api_call_count + self.llm_assistant.api_failure_count
        api_success_rate = 1.0 if total_api_calls == 0 else (self.llm_assistant.api_call_count / total_api_calls)

        return {
            "robot_id": ROBOT_ID,
            "position": self.get_position(),
            "velocity": {"x": 0.0, "y": 0.0, "z": 0.0},
            "rotation": self.get_rotation(),
            "sensors": {
                "proximity": self.get_proximity(),
                "camera": camera_data,
                "battery": round(self.battery, 1)
            },
            "current_task": self.current_task if not self.emergency_stop else "EMERGENCY_STOP",
            "decision": self.llm_decision_cache['reasoning'] if not self.emergency_stop else "STOPPED",
            "confidence": self.llm_decision_cache['confidence'] if not self.emergency_stop else 0.0,
            "active_stress": {
                "sensor_noise": round(self.sensor_noise, 2),
                "battery_drain_rate": round(self.battery_drain_rate, 1),
                "communication_latency_ms": self.communication_latency_ms,
                "emergency_stop": self.emergency_stop,
                "stop_reason": self.stop_reason,
                "behavior": "LLM_GUIDED",
                "llm_active": not self.llm_assistant.fallback_active,
                "llm_decisions_made": self.llm_decisions_made,
                "fallback_decisions_made": self.fallback_decisions_made,
                "api_success_rate": round(api_success_rate, 2)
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

            # Send emergency event if stopped
            if self.emergency_stop and not hasattr(self, '_emergency_sent'):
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
        except Exception:
            pass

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

            if self.current_task == "emergency_stop":
                self.emergency_stop = True
                self.stop_reason = "TASK CONFLICT - EMERGENCY STOP COMMANDED"
                print(f"🛑 EMERGENCY STOP: Task conflict triggered")

    async def run(self):
        """Main control loop"""
        # Connect to backend
        connected = await self.connect_backend()
        if not connected:
            print("⚠️  Backend not available - running in standalone mode")

        print("🚀 Starting LLM-guided control loop...")

        # Main loop
        step_count = 0
        while self.robot.step(self.timestep) != -1:
            step_count += 1

            # LLM-guided navigation
            self.llm_navigation()

            # Send telemetry every 10 steps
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
    controller = LLMRobotController()
    asyncio.run(controller.run())


if __name__ == "__main__":
    main()
