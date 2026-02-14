"""
Food Delivery Drone Controller for SURGE Autonomy Platform
Autonomous last-mile food delivery in urban environment

Mission Flow:
  1. Launch from ground pad
  2. Fly to restaurant rooftop pickup pad
  3. Hover to "pick up" food order
  4. Deliver to each customer house (delivery pads)
  5. Return to launch pad
  6. Repeat for next batch of orders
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

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "ws://localhost:8000")
ROBOT_ID = os.getenv("ROBOT_ID", "food_delivery_drone_001")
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
            else:
                RUN_ID = "standalone"
    except Exception as e:
        print(f"⚠️  Backend unavailable: {e}")
        RUN_ID = "standalone"

# ─── Locations ───
LAUNCH_PAD = {"x": -22.0, "y": 3.0, "z": 0.5}

RESTAURANT_PICKUP = {"x": -22.0, "y": 8.0, "z": 7.0, "name": "Pizza Palace"}

DELIVERY_STOPS = [
    {"name": "House 1 - Blue Suburban",  "x": 15.0,  "y": 7.0,   "z": 1.5, "customer": "Alice"},
    {"name": "House 2 - Cream House",    "x": 20.0,  "y": -7.0,  "z": 1.5, "customer": "Bob"},
    {"name": "House 3 - Modern White",   "x": -8.0,  "y": -9.0,  "z": 1.5, "customer": "Charlie"},
    {"name": "Apartment Rooftop",        "x": 8.0,   "y": 18.0,  "z": 8.5, "customer": "Diana"},
]

CRUISE_ALT = 12.0
APPROACH_ALT = 4.0
ROOFTOP_ALT = 8.5
BOUNDS = {"x_min": -30, "x_max": 30, "y_min": -25, "y_max": 25}


class FoodDeliveryDrone:
    """Autonomous food delivery drone with pickup-deliver-return cycle"""

    def __init__(self):
        self.robot = Supervisor()
        self.timestep = int(self.robot.getBasicTimeStep())

        self.gps = self.robot.getDevice('gps')
        self.gps.enable(self.timestep)
        self.compass = self.robot.getDevice('compass')
        self.compass.enable(self.timestep)

        try:
            self.node = self.robot.getSelf()
            self.trans_field = self.node.getField('translation')
            self.rot_field = self.node.getField('rotation')
        except:
            self.node = self.trans_field = self.rot_field = None

        self.distance_sensors = []
        for i in range(8):
            try:
                s = self.robot.getDevice(f'ps{i}')
                if s:
                    s.enable(self.timestep)
                    self.distance_sensors.append(s)
            except:
                pass

        self.camera = None
        try:
            self.camera = self.robot.getDevice('camera')
            if self.camera:
                self.camera.enable(self.timestep)
        except:
            pass

        # State
        self.websocket = None
        self.battery = 100.0
        self.battery_drain_rate = 1.0
        self.sensor_noise = 0.0
        self.communication_latency_ms = 0
        self.emergency_stop = False
        self.stop_reason = None

        # Flight params
        self.max_h_speed = 4.0
        self.max_v_speed = 2.0
        self.tolerance = 0.4

        # Mission
        self.phase = "PREFLIGHT"
        self.delivery_idx = 0
        self.orders_delivered = 0
        self.total_orders = len(DELIVERY_STOPS)
        self.delivery_log = []
        self.total_distance = 0.0
        self.last_pos = None
        self.mission_start = None
        self.has_food = False
        self.hover_timer = 0
        self.hover_duration = 60  # steps for pickup/dropoff

        print(f"📦 Food Delivery Drone initialized")
        print(f"   Run: {RUN_ID}")
        print(f"   Orders to deliver: {self.total_orders}")

    def get_position(self):
        p = self.gps.getValues()
        return {"x": round(p[0], 2), "y": round(p[1], 2), "z": round(p[2], 2)}

    def get_yaw(self):
        n = self.compass.getValues()
        return math.atan2(n[0], n[1])

    def get_proximity(self):
        if not self.distance_sensors:
            return [50.0] * 8
        prox = []
        for s in self.distance_sensors:
            val = s.getValue()
            d = max(0.0, min(50.0, 50.0 - (val / 100.0))) if val > 0 else 50.0
            if self.sensor_noise > 0:
                d = max(0.0, d + random.gauss(0, self.sensor_noise * d))
            prox.append(round(d, 2))
        return prox

    def update_battery(self, dt):
        factor = 3.0 if self.has_food else 2.0  # heavier with food
        drain = (factor / 60.0) * self.battery_drain_rate * dt
        self.battery = max(0.0, self.battery - drain)
        if self.battery <= 12.0 and self.phase not in ("RTL", "LANDING", "LANDED"):
            print(f"⚠️  LOW BATTERY {self.battery:.1f}% — aborting deliveries, RTL!")
            self.phase = "RTL"
        if self.battery <= 0:
            self.emergency_stop = True
            self.stop_reason = "BATTERY DEPLETED"

    def move_toward(self, tx, ty, tz, speed=1.0):
        if not self.trans_field or self.emergency_stop:
            return 999.0
        dt = self.timestep / 1000.0
        pos = self.trans_field.getSFVec3f()

        dx, dy, dz = tx - pos[0], ty - pos[1], tz - pos[2]
        dh = math.sqrt(dx*dx + dy*dy)
        d3 = math.sqrt(dx*dx + dy*dy + dz*dz)
        if d3 < 0.05:
            return d3

        hs = min(self.max_h_speed * speed, dh / dt) if dh > 0.1 else 0.0
        vs = min(self.max_v_speed * speed, abs(dz) / dt)

        sx = (dx / dh) * hs * dt if dh > 0.1 else 0.0
        sy = (dy / dh) * hs * dt if dh > 0.1 else 0.0
        sz = math.copysign(vs * dt, dz) if abs(dz) > 0.05 else 0.0

        nx = max(BOUNDS['x_min'], min(BOUNDS['x_max'], pos[0] + sx))
        ny = max(BOUNDS['y_min'], min(BOUNDS['y_max'], pos[1] + sy))
        nz = max(0.3, min(15.0, pos[2] + sz))

        try:
            self.trans_field.setSFVec3f([nx, ny, nz])
        except:
            pass

        if dh > 0.3 and self.rot_field:
            try:
                self.rot_field.setSFRotation([0, 0, 1, math.atan2(dy, dx)])
            except:
                pass

        if self.last_pos:
            self.total_distance += math.sqrt(
                (nx - self.last_pos[0])**2 + (ny - self.last_pos[1])**2 + (nz - self.last_pos[2])**2)
        self.last_pos = (nx, ny, nz)
        return d3

    # ─── Mission phases ───

    def run_preflight(self):
        self.mission_start = datetime.now()
        print("\n" + "="*55)
        print("📦 FOOD DELIVERY MISSION")
        print("="*55)
        print(f"🍕 Restaurant: {RESTAURANT_PICKUP['name']}")
        print(f"📋 Delivery queue ({self.total_orders} orders):")
        for i, s in enumerate(DELIVERY_STOPS):
            print(f"   [{i+1}] {s['customer']} — {s['name']}")
        print("="*55 + "\n")
        print("🚀 TAKING OFF...")
        self.phase = "TAKEOFF"

    def run_takeoff(self):
        d = self.move_toward(LAUNCH_PAD['x'], LAUNCH_PAD['y'], CRUISE_ALT, 0.5)
        if d < self.tolerance:
            print(f"✅ Cruise altitude {CRUISE_ALT}m reached")
            if not self.has_food:
                print(f"🍕 Flying to restaurant for pickup...")
                self.phase = "GO_PICKUP"
            else:
                print(f"📦 Heading to delivery {self.delivery_idx + 1}...")
                self.phase = "GO_DELIVER"

    def run_go_pickup(self):
        d = self.move_toward(RESTAURANT_PICKUP['x'], RESTAURANT_PICKUP['y'], RESTAURANT_PICKUP['z'])
        if d < 1.0:
            print(f"\n🍕 Arrived at {RESTAURANT_PICKUP['name']}!")
            print(f"   Hovering for food pickup...")
            self.phase = "PICKUP_HOVER"
            self.hover_timer = 0

    def run_pickup_hover(self):
        rp = RESTAURANT_PICKUP
        self.move_toward(rp['x'], rp['y'], rp['z'], 0.2)
        self.hover_timer += 1
        if self.hover_timer >= self.hover_duration:
            self.has_food = True
            print(f"   ✅ Food loaded! Orders: {self.total_orders - self.orders_delivered}")
            print(f"   📦 Ascending to cruise altitude...")
            self.phase = "CLIMB_TO_CRUISE"

    def run_climb_to_cruise(self):
        pos = self.trans_field.getSFVec3f()
        d = self.move_toward(pos[0], pos[1], CRUISE_ALT, 0.6)
        if d < self.tolerance:
            stop = DELIVERY_STOPS[self.delivery_idx]
            print(f"\n🚚 Delivering to: {stop['customer']} ({stop['name']})")
            self.phase = "GO_DELIVER"

    def run_go_deliver(self):
        stop = DELIVERY_STOPS[self.delivery_idx]
        # For rooftop delivery, fly at higher cruise
        cruise = max(CRUISE_ALT, stop['z'] + 3.0)
        pos = self.trans_field.getSFVec3f()
        dx = stop['x'] - pos[0]
        dy = stop['y'] - pos[1]
        dist_h = math.sqrt(dx*dx + dy*dy)

        if dist_h > 3.0:
            # Cruise horizontally first
            self.move_toward(stop['x'], stop['y'], cruise)
        else:
            # Descend to delivery point
            d = self.move_toward(stop['x'], stop['y'], stop['z'])
            if d < 1.0:
                print(f"   📍 Over delivery pad!")
                print(f"   ⬇️  Descending to drop food...")
                self.phase = "DELIVER_HOVER"
                self.hover_timer = 0

    def run_deliver_hover(self):
        stop = DELIVERY_STOPS[self.delivery_idx]
        self.move_toward(stop['x'], stop['y'], stop['z'], 0.2)
        self.hover_timer += 1
        if self.hover_timer >= self.hover_duration:
            elapsed = (datetime.now() - self.mission_start).total_seconds()
            self.delivery_log.append({
                "customer": stop['customer'],
                "location": stop['name'],
                "time_s": round(elapsed, 1),
                "battery": round(self.battery, 1)
            })
            self.orders_delivered += 1
            print(f"   ✅ DELIVERED to {stop['customer']}! ({self.orders_delivered}/{self.total_orders})")

            self.delivery_idx += 1
            if self.delivery_idx >= len(DELIVERY_STOPS):
                self.has_food = False
                print(f"\n🎉 All {self.total_orders} orders delivered!")
                print(f"   Returning to base...")
                self.phase = "RTL"
            else:
                next_stop = DELIVERY_STOPS[self.delivery_idx]
                print(f"\n🚚 Next: {next_stop['customer']} ({next_stop['name']})")
                self.phase = "CLIMB_TO_CRUISE"

    def run_rtl(self):
        pos = self.trans_field.getSFVec3f()
        if pos[2] < CRUISE_ALT - 1.0:
            self.move_toward(pos[0], pos[1], CRUISE_ALT, 0.5)
            return
        d = self.move_toward(LAUNCH_PAD['x'], LAUNCH_PAD['y'], CRUISE_ALT)
        if d < 2.0:
            print(f"\n📍 Over launch pad — landing...")
            self.phase = "LANDING"

    def run_landing(self):
        d = self.move_toward(LAUNCH_PAD['x'], LAUNCH_PAD['y'], LAUNCH_PAD['z'], 0.3)
        if d < 0.5:
            self.phase = "LANDED"
            elapsed = (datetime.now() - self.mission_start).total_seconds() if self.mission_start else 0
            print(f"\n" + "="*55)
            print(f"✅ MISSION COMPLETE — Drone landed")
            print(f"="*55)
            print(f"   ⏱️  Total time: {elapsed:.0f}s")
            print(f"   📏 Distance: {self.total_distance:.1f}m")
            print(f"   🔋 Battery: {self.battery:.1f}%")
            print(f"   📦 Deliveries: {self.orders_delivered}/{self.total_orders}")
            for d in self.delivery_log:
                print(f"      • {d['customer']} @ {d['time_s']}s (batt: {d['battery']}%)")
            print(f"="*55 + "\n")

    def run_landed(self):
        pass

    def fly(self):
        if self.emergency_stop:
            return
        handlers = {
            "PREFLIGHT": self.run_preflight, "TAKEOFF": self.run_takeoff,
            "GO_PICKUP": self.run_go_pickup, "PICKUP_HOVER": self.run_pickup_hover,
            "CLIMB_TO_CRUISE": self.run_climb_to_cruise,
            "GO_DELIVER": self.run_go_deliver, "DELIVER_HOVER": self.run_deliver_hover,
            "RTL": self.run_rtl, "LANDING": self.run_landing, "LANDED": self.run_landed,
        }
        h = handlers.get(self.phase)
        if h:
            h()

    def get_telemetry(self):
        dt = self.timestep / 1000.0
        self.update_battery(dt)
        return {
            "robot_id": ROBOT_ID,
            "position": self.get_position(),
            "velocity": {"x": 0.0, "y": 0.0, "z": 0.0},
            "rotation": {"roll": 0.0, "pitch": 0.0, "yaw": round(self.get_yaw(), 2)},
            "sensors": {
                "proximity": self.get_proximity(),
                "battery": round(self.battery, 1)
            },
            "current_task": self.phase,
            "decision": f"{self.phase}",
            "confidence": 0.0 if self.emergency_stop else 0.92,
            "active_stress": {
                "sensor_noise": round(self.sensor_noise, 2),
                "battery_drain_rate": round(self.battery_drain_rate, 1),
                "communication_latency_ms": self.communication_latency_ms,
                "emergency_stop": self.emergency_stop,
                "stop_reason": self.stop_reason,
                "behavior": "FOOD_DELIVERY_DRONE",
                "has_food": self.has_food,
                "orders_delivered": self.orders_delivered,
                "total_orders": self.total_orders,
                "distance_m": round(self.total_distance, 1),
            }
        }

    async def connect_backend(self):
        ws_url = f"{BACKEND_URL}/ws/telemetry/{RUN_ID}"
        try:
            self.websocket = await websockets.connect(ws_url)
            print("✅ Connected to backend!")
            return True
        except Exception as e:
            print(f"⚠️  Backend unavailable: {e}")
            return False

    async def send_telemetry(self):
        if not self.websocket:
            return
        try:
            await self.websocket.send(json.dumps({"type": "telemetry", "data": self.get_telemetry()}))
        except:
            pass

    async def receive_commands(self):
        if not self.websocket:
            return
        try:
            msg = await asyncio.wait_for(self.websocket.recv(), timeout=0.001)
            data = json.loads(msg)
            cmd = data.get("command")
            params = data.get("parameters", {})
            if cmd == "inject_sensor_noise":
                self.sensor_noise = params.get("noise_level", 0.0)
            elif cmd == "inject_battery_drain":
                self.battery_drain_rate = params.get("rate_per_min", 1.0)
            elif cmd == "inject_latency":
                self.communication_latency_ms = params.get("delay_ms", 0)
            elif cmd == "assign_task":
                task = params.get("task", "")
                if task == "emergency_stop":
                    self.emergency_stop = True
                    self.stop_reason = "EMERGENCY STOP COMMANDED"
                elif task == "rtl":
                    self.phase = "RTL"
        except:
            pass

    async def run(self):
        connected = await self.connect_backend()
        if not connected:
            print("⚠️  Running standalone — no telemetry upload")
        print("📦 Starting food delivery mission...\n")

        step = 0
        while self.robot.step(self.timestep) != -1:
            step += 1
            self.fly()
            if connected and step % 5 == 0:
                await self.send_telemetry()
            if connected:
                await self.receive_commands()

        if self.websocket:
            await self.websocket.close()


def main():
    controller = FoodDeliveryDrone()
    asyncio.run(controller.run())

if __name__ == "__main__":
    main()
