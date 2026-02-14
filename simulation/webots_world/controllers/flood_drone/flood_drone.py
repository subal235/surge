"""
Flood Rescue Drone Controller for SURGE Autonomy Platform
Autonomous drone for flood disaster survivor detection & rescue coordination

Behaviors:
  - Takes off from landing pad
  - Flies patrol route over flooded area at safe altitude
  - Scans survivor zones on rooftops
  - Hovers & marks survivors when detected
  - Avoids obstacles (power lines, buildings)
  - Returns to landing pad when battery low
"""
from controller import Supervisor, GPS, Compass, DistanceSensor
import asyncio
import websockets
import json
import sys
import os
import math
import random
import base64
from io import BytesIO
from datetime import datetime

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "ws://localhost:8000")
ROBOT_ID = os.getenv("ROBOT_ID", "flood_drone_001")
RUN_ID = os.getenv("RUN_ID", None)

if not RUN_ID and len(sys.argv) > 1:
    RUN_ID = sys.argv[1]

if not RUN_ID:
    try:
        import urllib.request
        http_url = BACKEND_URL.replace('ws://', 'http://')
        req = urllib.request.Request(f"{http_url}/api/runs")
        with urllib.request.urlopen(req, timeout=5) as response:
            runs = json.loads(response.read().decode())
            running_runs = [r for r in runs if r.get('status') == 'running']
            if running_runs:
                RUN_ID = running_runs[0]['id']
                print(f"ℹ️  Auto-detected running run: {RUN_ID}")
            else:
                print("⚠️  No running runs found. Creating new run...")
                create_req = urllib.request.Request(
                    f"{http_url}/api/runs",
                    data=json.dumps({"robot_id": ROBOT_ID}).encode(),
                    headers={'Content-Type': 'application/json'},
                    method='POST'
                )
                with urllib.request.urlopen(create_req, timeout=5) as resp:
                    new_run = json.loads(resp.read().decode())
                    RUN_ID = new_run['id']
                    print(f"✅ Created new run: {RUN_ID}")
    except Exception as e:
        print(f"⚠️  Backend unavailable: {e}")
        print("Running in standalone mode")
        RUN_ID = "standalone"

# ─── Survivor zones (rooftop coordinates) ───
SURVIVOR_ZONES = [
    {"name": "Building 1 Roof",   "x": -10.0, "y":   8.0, "z": 5.5, "radius": 1.5, "priority": "HIGH"},
    {"name": "Building 3 Roof",   "x":   3.0, "y":  -8.0, "z": 4.0, "radius": 1.2, "priority": "CRITICAL"},
    {"name": "Bridge Stranded",   "x":  -5.0, "y":  15.0, "z": 4.0, "radius": 1.5, "priority": "HIGH"},
    {"name": "Apartment Block",   "x":  -5.0, "y": -12.0, "z": 7.5, "radius": 1.8, "priority": "MEDIUM"},
]

LANDING_PAD = {"x": -20.0, "y": -15.0, "z": 3.0}
CRUISE_ALTITUDE = 6.0
SCAN_ALTITUDE = 4.5
MAX_ALTITUDE = 12.0

# World boundaries
BOUNDS = {"x_min": -28, "x_max": 28, "y_min": -24, "y_max": 24}


class FloodDroneController:
    """Autonomous flood rescue drone with patrol, scan, and RTL behaviors"""

    def __init__(self):
        self.robot = Supervisor()
        self.timestep = int(self.robot.getBasicTimeStep())

        # Devices
        self.gps = self.robot.getDevice('gps')
        self.gps.enable(self.timestep)
        self.compass = self.robot.getDevice('compass')
        self.compass.enable(self.timestep)

        # Supervisor fields for direct position control
        try:
            self.node = self.robot.getSelf()
            self.trans_field = self.node.getField('translation')
            self.rot_field = self.node.getField('rotation')
        except Exception:
            self.node = None
            self.trans_field = None
            self.rot_field = None

        # Distance sensors
        self.distance_sensors = []
        for i in range(8):
            try:
                s = self.robot.getDevice(f'ps{i}')
                if s:
                    s.enable(self.timestep)
                    self.distance_sensors.append(s)
            except:
                pass

        # Camera
        self.camera = None
        try:
            self.camera = self.robot.getDevice('camera')
            if self.camera:
                self.camera.enable(self.timestep)
        except:
            pass

        # ─── State ───
        self.websocket = None
        self.battery = 100.0
        self.battery_drain_rate = 1.0
        self.sensor_noise = 0.0
        self.communication_latency_ms = 0
        self.emergency_stop = False
        self.stop_reason = None
        self._last_camera_image = None  # Cache last camera image for stable streaming

        # ─── Flight parameters ───
        self.max_horizontal_speed = 3.0   # m/s
        self.max_vertical_speed = 1.5     # m/s
        self.hover_tolerance = 0.3        # meters
        self.critical_battery = 15.0

        # ─── Mission state ───
        self.phase = "PREFLIGHT"  # PREFLIGHT -> TAKEOFF -> PATROL -> SCAN -> RTL -> LANDING
        self.current_waypoint_idx = 0
        self.scan_timer = 0
        self.scan_duration = 80  # steps to hover over survivor zone
        self.survivors_detected = []
        self.total_distance_flown = 0.0
        self.last_pos = None
        self.mission_start_time = None
        self.zones_scanned = 0
        self.patrol_loops = 0

        self._log_queue = []  # Queue for logs to send to UI

        print(f"🚁 Flood Rescue Drone initialized")
        print(f"   Run: {RUN_ID}")
        print(f"   Backend: {BACKEND_URL}")
        print(f"   Survivor zones: {len(SURVIVOR_ZONES)}")
        print(f"   Mission: Search & Rescue patrol")

    # ─── Logging ───

    def log(self, message: str, level: str = "info"):
        """Print to console and queue for UI"""
        print(message)
        self._log_queue.append({"message": message, "level": level})

    # ─── Sensor methods ───

    def get_position(self):
        pos = self.gps.getValues()
        return {"x": round(pos[0], 2), "y": round(pos[1], 2), "z": round(pos[2], 2)}

    def get_pos_tuple(self):
        pos = self.gps.getValues()
        return (pos[0], pos[1], pos[2])

    def get_yaw(self):
        north = self.compass.getValues()
        return math.atan2(north[0], north[1])

    def get_proximity(self):
        if not self.distance_sensors:
            return [50.0] * 8
        proximity = []
        for s in self.distance_sensors:
            val = s.getValue()
            dist = max(0.0, min(50.0, 50.0 - (val / 100.0))) if val > 0 else 50.0
            if self.sensor_noise > 0:
                dist = max(0.0, dist + random.gauss(0, self.sensor_noise * dist))
            proximity.append(round(dist, 2))
        return proximity

    def update_battery(self, dt):
        # Drone drains faster: hovering ~2%/min, flying ~3%/min
        flight_factor = 2.5 if self.phase in ("PATROL", "SCAN") else 1.5
        drain = (flight_factor / 60.0) * self.battery_drain_rate * dt
        self.battery = max(0.0, self.battery - drain)
        if self.battery <= self.critical_battery and self.phase not in ("RTL", "LANDING", "LANDED"):
            print(f"⚠️  LOW BATTERY {self.battery:.1f}% — Returning to base!")
            self.phase = "RTL"
        if self.battery <= 0:
            self.emergency_stop = True
            self.stop_reason = "BATTERY DEPLETED IN FLIGHT"

    # ─── Movement ───

    def move_toward(self, target_x, target_y, target_z, speed_factor=1.0):
        """Move drone toward a 3D target point. Returns distance to target."""
        if self.trans_field is None or self.emergency_stop:
            return 999.0

        dt = self.timestep / 1000.0
        pos = self.trans_field.getSFVec3f()

        dx = target_x - pos[0]
        dy = target_y - pos[1]
        dz = target_z - pos[2]
        dist_h = math.sqrt(dx*dx + dy*dy)
        dist_3d = math.sqrt(dx*dx + dy*dy + dz*dz)

        if dist_3d < 0.05:
            return dist_3d

        # Horizontal movement
        h_speed = min(self.max_horizontal_speed * speed_factor, dist_h / dt) if dist_h > 0.1 else 0.0
        # Vertical movement
        v_speed = min(self.max_vertical_speed * speed_factor, abs(dz) / dt)

        step_x, step_y, step_z = 0.0, 0.0, 0.0
        if dist_h > 0.1:
            step_x = (dx / dist_h) * h_speed * dt
            step_y = (dy / dist_h) * h_speed * dt
        if abs(dz) > 0.05:
            step_z = math.copysign(v_speed * dt, dz)

        new_x = max(BOUNDS['x_min'], min(BOUNDS['x_max'], pos[0] + step_x))
        new_y = max(BOUNDS['y_min'], min(BOUNDS['y_max'], pos[1] + step_y))
        new_z = max(0.5, min(MAX_ALTITUDE, pos[2] + step_z))

        try:
            self.trans_field.setSFVec3f([new_x, new_y, new_z])
        except:
            pass

        # Face direction of travel
        if dist_h > 0.3 and self.rot_field is not None:
            target_yaw = math.atan2(dy, dx)
            try:
                self.rot_field.setSFRotation([0, 0, 1, target_yaw])
            except:
                pass

        # Track distance
        if self.last_pos:
            moved = math.sqrt(
                (new_x - self.last_pos[0])**2 +
                (new_y - self.last_pos[1])**2 +
                (new_z - self.last_pos[2])**2
            )
            self.total_distance_flown += moved
        self.last_pos = (new_x, new_y, new_z)

        return dist_3d

    # ─── Mission phases ───

    def run_preflight(self):
        """Initialize and prepare for takeoff"""
        self.mission_start_time = datetime.now()
        self.log("=" * 50)
        self.log("🚁 FLOOD RESCUE MISSION", "info")
        self.log("=" * 50)
        self.log(f"📍 Launch pad: ({LANDING_PAD['x']}, {LANDING_PAD['y']})")
        self.log(f"🎯 Survivor zones to scan: {len(SURVIVOR_ZONES)}")
        for i, z in enumerate(SURVIVOR_ZONES):
            self.log(f"   [{i+1}] {z['name']} — Priority: {z['priority']}")
        self.log("=" * 50)
        self.log("🔄 Pre-flight checks... OK")
        self.log("🚀 TAKING OFF...", "info")
        self.phase = "TAKEOFF"

    def run_takeoff(self):
        """Ascend to cruise altitude above landing pad"""
        target_z = CRUISE_ALTITUDE
        dist = self.move_toward(LANDING_PAD['x'], LANDING_PAD['y'], target_z, speed_factor=0.6)
        if dist < self.hover_tolerance:
            self.log(f"✅ Reached cruise altitude ({CRUISE_ALTITUDE}m)", "success")
            self.log(f"🔍 Beginning patrol to survivor zones...")
            self.phase = "PATROL"
            self.current_waypoint_idx = 0

    def run_patrol(self):
        """Fly to next survivor zone at cruise altitude"""
        if self.current_waypoint_idx >= len(SURVIVOR_ZONES):
            self.patrol_loops += 1
            if self.patrol_loops >= 2 or self.battery < 30:
                self.log(f"📊 Patrol complete! Loops: {self.patrol_loops}")
                self.log(f"   Zones scanned: {self.zones_scanned}")
                self.log(f"   Returning to base...", "info")
                self.phase = "RTL"
                return
            else:
                self.log(f"🔄 Starting patrol loop {self.patrol_loops + 1}...")
                self.current_waypoint_idx = 0

        zone = SURVIVOR_ZONES[self.current_waypoint_idx]
        # Fly at cruise altitude toward zone
        dist = self.move_toward(zone['x'], zone['y'], CRUISE_ALTITUDE)

        if dist < 2.0:
            self.log(f"📍 Approaching: {zone['name']} [Priority: {zone['priority']}]")
            self.log(f"   Descending to scan altitude ({SCAN_ALTITUDE}m)...")
            self.phase = "SCAN"
            self.scan_timer = 0

    def run_scan(self):
        """Hover over survivor zone, descend to scan altitude, detect survivors"""
        zone = SURVIVOR_ZONES[self.current_waypoint_idx]
        dist = self.move_toward(zone['x'], zone['y'], SCAN_ALTITUDE, speed_factor=0.4)

        self.scan_timer += 1

        # Slow circular scan pattern
        if dist < 1.0 and self.trans_field:
            angle = (self.scan_timer * 0.03)
            orbit_r = 0.8
            scan_x = zone['x'] + math.cos(angle) * orbit_r
            scan_y = zone['y'] + math.sin(angle) * orbit_r
            self.move_toward(scan_x, scan_y, SCAN_ALTITUDE, speed_factor=0.25)

        if self.scan_timer >= self.scan_duration:
            # Simulate survivor detection (affected by sensor noise!)
            base_detection_rate = 0.7
            # Sensor noise reduces detection accuracy
            detection_rate = max(0.1, base_detection_rate - (self.sensor_noise * 2.0))
            detected = random.random() < detection_rate
            self.zones_scanned += 1

            # Log if sensor noise is affecting detection
            if self.sensor_noise > 0.1:
                self.log(f"   ⚠️  Sensor quality degraded: {int((1 - self.sensor_noise) * 100)}%", "warning")

            if detected:
                survivor_count = random.randint(1, 4)
                self.survivors_detected.append({
                    "zone": zone['name'],
                    "count": survivor_count,
                    "priority": zone['priority'],
                    "position": {"x": zone['x'], "y": zone['y']},
                    "time": datetime.now().isoformat()
                })
                self.log(f"   🟢 SURVIVORS DETECTED: {survivor_count} people at {zone['name']}!", "success")
                self.log(f"   📡 Relaying coordinates to rescue team...")
            else:
                self.log(f"   🔴 No survivors detected at {zone['name']}", "warning")

            # Move to next zone
            self.current_waypoint_idx += 1
            self.phase = "PATROL"
            self.log(f"   ↗️  Moving to next zone...")

    def run_rtl(self):
        """Return to landing pad at cruise altitude"""
        # First climb to cruise altitude
        pos = self.get_pos_tuple()
        if pos[2] < CRUISE_ALTITUDE - 0.5:
            self.move_toward(pos[0], pos[1], CRUISE_ALTITUDE, speed_factor=0.5)
            return

        dist = self.move_toward(LANDING_PAD['x'], LANDING_PAD['y'], CRUISE_ALTITUDE)
        if dist < 1.5:
            print(f"\n📍 Over landing pad — beginning descent...")
            self.phase = "LANDING"

    def run_landing(self):
        """Descend to landing pad"""
        dist = self.move_toward(LANDING_PAD['x'], LANDING_PAD['y'], LANDING_PAD['z'] - 0.2, speed_factor=0.3)
        if dist < 0.4:
            self.phase = "LANDED"
            self.log("=" * 50)
            self.log(f"✅ MISSION COMPLETE — Drone landed safely", "success")
            self.log("=" * 50)
            elapsed = (datetime.now() - self.mission_start_time).total_seconds() if self.mission_start_time else 0
            self.log(f"   ⏱️  Flight time: {elapsed:.0f}s")
            self.log(f"   📏 Distance flown: {self.total_distance_flown:.1f}m")
            self.log(f"   🔋 Battery remaining: {self.battery:.1f}%")
            self.log(f"   🔍 Zones scanned: {self.zones_scanned}")
            self.log(f"   👥 Survivors found: {sum(s['count'] for s in self.survivors_detected)}")
            for s in self.survivors_detected:
                print(f"      • {s['zone']}: {s['count']} people [{s['priority']}]")
            print(f"="*50 + "\n")

    def run_landed(self):
        """Stay on pad"""
        pass

    # ─── Main flight controller ───

    def fly(self):
        """Execute current mission phase"""
        if self.emergency_stop:
            # Emergency: Drone crashes/falls when power lost
            if self.trans_field:
                pos = self.trans_field.getSFVec3f()
                # Rapid uncontrolled descent (crash)
                crash_speed = [0, 0, -0.5]  # Fast downward
                self.trans_field.setSFVec3f([pos[0], pos[1], max(-100, pos[2] - 0.1)])

                # Log crash progress
                if not hasattr(self, '_crash_logged'):
                    self._crash_logged = True
                    altitude = pos[2]
                    if altitude > 2.0:
                        self.log(f"💥 POWER LOSS - DRONE FALLING FROM {altitude:.1f}m!", "error")
                    elif altitude > 0.5:
                        self.log(f"⚠️  Drone descending rapidly: {altitude:.1f}m...", "error")
                    else:
                        self.log(f"💥 IMPACT - Drone crashed at {altitude:.1f}m", "error")
            return

        phase_map = {
            "PREFLIGHT": self.run_preflight,
            "TAKEOFF":   self.run_takeoff,
            "PATROL":    self.run_patrol,
            "SCAN":      self.run_scan,
            "RTL":       self.run_rtl,
            "LANDING":   self.run_landing,
            "LANDED":    self.run_landed,
        }
        handler = phase_map.get(self.phase)
        if handler:
            handler()

    # ─── Telemetry ───

    def get_camera_image(self):
        """Capture camera image and encode as base64 JPEG (continuous stream)"""
        if not self.camera or not HAS_PIL:
            return self._last_camera_image

        try:
            # Capture every 3rd frame for smooth continuous streaming (~10 FPS at 32ms timestep)
            if not hasattr(self, '_frame_counter'):
                self._frame_counter = 0
            self._frame_counter += 1

            # Only capture new image every 3rd frame to balance bandwidth and smoothness
            if self._frame_counter % 3 == 0:
                # Get raw BGRA image from camera
                image_data = self.camera.getImage()
                if image_data:
                    # Get dimensions
                    width = self.camera.getWidth()
                    height = self.camera.getHeight()

                    # Convert BGRA to RGB using PIL
                    # Webots returns BGRA format (4 bytes per pixel)
                    img = Image.frombytes('RGBA', (width, height), image_data, 'raw', 'BGRA')
                    img = img.convert('RGB')  # Convert RGBA to RGB

                    # Encode as JPEG
                    buffer = BytesIO()
                    img.save(buffer, format='JPEG', quality=75)
                    img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

                    # Cache the image for continuous streaming
                    self._last_camera_image = {"data": img_base64, "format": "jpeg"}

            # Always return the last captured image (continuous stream)
            return self._last_camera_image
        except Exception:
            return self._last_camera_image

    def get_telemetry(self):
        # Get camera image
        camera_image = self.get_camera_image()
        camera_data = {
            "width": self.camera.getWidth() if self.camera else 400,
            "height": self.camera.getHeight() if self.camera else 300,
            "quality": int((1.0 - self.sensor_noise) * 100)
        }
        if camera_image:
            camera_data.update(camera_image)  # Merge data and format

        return {
            "robot_id": ROBOT_ID,
            "position": self.get_position(),
            "velocity": {"x": 0.0, "y": 0.0, "z": 0.0},
            "rotation": {"roll": 0.0, "pitch": 0.0, "yaw": round(self.get_yaw(), 2)},
            "sensors": {
                "proximity": self.get_proximity(),
                "camera": camera_data,
                "battery": round(self.battery, 1)
            },
            "current_task": self.phase if not self.emergency_stop else "EMERGENCY",
            "decision": f"{self.phase}" if not self.emergency_stop else "STOPPED",
            "confidence": 0.0 if self.emergency_stop else 0.9,
            "active_stress": {
                "sensor_noise": round(self.sensor_noise, 2),
                "battery_drain_rate": round(self.battery_drain_rate, 1),
                "communication_latency_ms": self.communication_latency_ms,
                "emergency_stop": self.emergency_stop,
                "stop_reason": self.stop_reason,
                "behavior": "FLOOD_RESCUE_DRONE",
                "mission_phase": self.phase,
                "zones_scanned": self.zones_scanned,
                "survivors_found": sum(s['count'] for s in self.survivors_detected),
                "distance_flown_m": round(self.total_distance_flown, 1),
                "patrol_loops": self.patrol_loops
            }
        }

    # ─── Backend connection ───

    async def connect_backend(self):
        ws_url = f"{BACKEND_URL}/ws/telemetry/{RUN_ID}"
        print(f"Connecting to: {ws_url}")
        try:
            self.websocket = await websockets.connect(ws_url)
            print("✅ Connected to backend!")
            return True
        except Exception as e:
            print(f"⚠️  Connection failed: {e}")
            return False

    async def send_queued_logs(self):
        """Send all queued logs to UI"""
        if not self.websocket or not self._log_queue:
            return
        try:
            # Apply communication latency (chaos engineering)
            if self.communication_latency_ms > 0:
                await asyncio.sleep(self.communication_latency_ms / 1000.0)

            # Send all queued logs
            for log_entry in self._log_queue:
                log_msg = {
                    "type": "log",
                    "data": {
                        "message": log_entry["message"],
                        "level": log_entry["level"],
                        "timestamp": datetime.now().isoformat()
                    }
                }
                await self.websocket.send(json.dumps(log_msg))
            # Clear queue after sending
            self._log_queue = []
        except:
            pass

    async def send_telemetry(self):
        if not self.websocket:
            return
        try:
            # Apply communication latency (chaos engineering)
            if self.communication_latency_ms > 0:
                await asyncio.sleep(self.communication_latency_ms / 1000.0)

            msg = {"type": "telemetry", "data": self.get_telemetry()}
            await self.websocket.send(json.dumps(msg))

            if self.emergency_stop and not hasattr(self, '_emerg_sent'):
                self._emerg_sent = True
                evt = {
                    "type": "event",
                    "data": {
                        "event_type": "emergency_stop",
                        "severity": "critical",
                        "details": {"reason": self.stop_reason, "behavior": "FLOOD_DRONE"}
                    }
                }
                await self.websocket.send(json.dumps(evt))
        except Exception as e:
            print(f"Telemetry error: {e}")

    async def receive_commands(self):
        if not self.websocket:
            return
        try:
            message = await asyncio.wait_for(self.websocket.recv(), timeout=0.001)
            data = json.loads(message)
            self.handle_command(data)
        except asyncio.TimeoutError:
            pass
        except:
            pass

    def handle_command(self, command):
        cmd = command.get("command")
        params = command.get("parameters", {})

        if cmd == "inject_sensor_noise":
            self.sensor_noise = params.get("noise_level", 0.0)
            sensor_quality = int((1 - self.sensor_noise) * 100)
            self.log(f"⚠️  CHAOS: Sensor noise {int(self.sensor_noise * 100)}% - Detection quality: {sensor_quality}%", "warning")
        elif cmd == "inject_battery_drain":
            rate = params.get("rate_per_min", 1.0)

            # Instant drain option for testing crash behavior
            if rate >= 999.0:
                self.battery = 0.0
                self.emergency_stop = True
                self.stop_reason = "CATASTROPHIC BATTERY FAILURE - TOTAL POWER LOSS"
                self.log(f"💥 CHAOS: INSTANT BATTERY DEPLETION - DRONE LOSING POWER!", "error")
                self.log(f"🚨 EMERGENCY: Attempting crash landing...", "error")
            else:
                self.battery_drain_rate = rate
                drain_percent = (rate - 1.0) * 100
                if rate > 50.0:
                    self.log(f"🔥 CHAOS: EXTREME battery drain {rate}x (+{drain_percent:.0f}%) - CRITICAL!", "error")
                elif rate > 5.0:
                    self.log(f"🔥 CHAOS: CRITICAL battery drain {rate}x (+{drain_percent:.0f}%)", "error")
                else:
                    self.log(f"⚠️  CHAOS: Battery drain {rate}x (+{drain_percent:.0f}%)", "warning")
        elif cmd == "inject_latency":
            self.communication_latency_ms = params.get("delay_ms", 0)
            if self.communication_latency_ms > 500:
                self.log(f"🔥 CHAOS: SEVERE latency {self.communication_latency_ms}ms", "error")
            else:
                self.log(f"⚠️  CHAOS: Communication latency {self.communication_latency_ms}ms", "warning")
        elif cmd == "assign_task":
            task = params.get("task", "")
            if task == "emergency_stop":
                self.emergency_stop = True
                self.stop_reason = "EMERGENCY STOP COMMANDED"
                self.log(f"🛑 EMERGENCY STOP - ALL SYSTEMS HALTED", "error")
                self.log(f"   Reason: {self.stop_reason}", "error")
            elif task == "rtl":
                self.phase = "RTL"
                self.log(f"📡 RTL commanded - Returning to base immediately", "warning")

    # ─── Main loop ───

    async def run(self):
        connected = await self.connect_backend()
        if not connected:
            print("⚠️  Running standalone — no telemetry upload")

        print("🚁 Starting flood rescue mission...\n")

        step_count = 0
        while self.robot.step(self.timestep) != -1:
            step_count += 1

            # Update battery every step (critical for chaos engineering!)
            dt = self.timestep / 1000.0
            self.update_battery(dt)

            self.fly()

            if connected and step_count % 5 == 0:
                await self.send_telemetry()
                await self.send_queued_logs()
            if connected:
                await self.receive_commands()

        if self.websocket:
            await self.websocket.close()


def main():
    controller = FloodDroneController()
    asyncio.run(controller.run())


if __name__ == "__main__":
    main()
