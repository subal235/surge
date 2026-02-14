"""
SURGE Pesticide Spray Drone Controller
Precision agriculture — lawn-mower spray pattern over crop rows.

Phases:
  PREFLIGHT → TAKEOFF → FLY_TO_FIELD → SPRAY_ROW → TURN_AROUND →
  SPRAY_ROW → ... → RTL → LANDING → LANDED
"""

import math
import time
import json
import asyncio

try:
    from controller import Supervisor
except ImportError:
    print("[PesticideDrone] Running outside Webots — exiting gracefully.")
    raise SystemExit(0)


# ─── Flight parameters ───────────────────────────────
LAUNCH_PAD  = [-25.0, 8.0, 0.5]
CRUISE_ALT  = 8.0            # metres — spray altitude
SPRAY_ALT   = 4.5            # metres — low pass for spraying
MAX_H_SPEED = 3.5            # m/step horizontal (slower for precision)
MAX_V_SPEED = 1.5            # m/step vertical
SPRAY_SPEED = 1.8            # m/step while spraying (slow pass)
POSITION_TOLERANCE   = 0.6
ALTITUDE_TOLERANCE   = 0.3

# Wheat field bounds (rows run N-S centred at y=5, x from -12 to 12)
FIELD_X_MIN = -13.0
FIELD_X_MAX = 13.0
FIELD_Y_MIN = -3.0
FIELD_Y_MAX = 13.0
ROW_SPACING = 4.0   # metres between spray passes

TIMESTEP = 32


class PesticideDrone:
    def __init__(self):
        self.robot = Supervisor()
        self.timestep = int(self.robot.getBasicTimeStep()) or TIMESTEP

        # ── Sensors ──
        self.gps = self.robot.getDevice("gps")
        self.gps.enable(self.timestep)
        self.compass = self.robot.getDevice("compass")
        self.compass.enable(self.timestep)
        self.camera = self.robot.getDevice("camera")
        self.camera.enable(self.timestep * 4)
        self.distance_sensors = []
        for i in range(8):
            ds = self.robot.getDevice(f"ps{i}")
            ds.enable(self.timestep)
            self.distance_sensors.append(ds)

        # ── Supervisor fields ──
        drone_node = self.robot.getSelf()
        self.translation_field = drone_node.getField("translation")
        self.rotation_field = drone_node.getField("rotation")

        # ── State ──
        self.phase = "PREFLIGHT"
        self.battery = 100.0
        self.tank_level = 100.0       # chemical tank %
        self.coverage = 0.0           # sprayed area %
        self.spray_active = False
        self.step_count = 0
        self.preflight_steps = 0

        # ── Spray plan (lawn-mower rows) ──
        self.spray_rows = self._build_spray_plan()
        self.current_row_idx = 0
        self.row_target = None        # [x, y]
        self.heading_to_start = True  # flying to row start vs spraying to row end

        # ── Telemetry ──
        self.spray_log = []
        self.ws = None
        self.backend_available = False

        # ── Stress injection ──
        self.stress_mode = None
        self.gps_drift = [0.0, 0.0, 0.0]
        self.wind_drift = [0.0, 0.0]

    # ──────────────────────────────────────────────────
    #  Spray plan builder (lawn-mower pattern)
    # ──────────────────────────────────────────────────
    def _build_spray_plan(self):
        """Create ordered list of (start, end) for each spray pass."""
        rows = []
        x = FIELD_X_MIN
        going_north = True
        while x <= FIELD_X_MAX:
            if going_north:
                rows.append(([x, FIELD_Y_MIN], [x, FIELD_Y_MAX]))
            else:
                rows.append(([x, FIELD_Y_MAX], [x, FIELD_Y_MIN]))
            going_north = not going_north
            x += ROW_SPACING
        return rows

    # ──────────────────────────────────────────────────
    #  Movement helpers
    # ──────────────────────────────────────────────────
    def _get_position(self):
        return list(self.gps.getValues())

    def _set_position(self, x, y, z):
        self.translation_field.setSFVec3f([x, y, z])

    def _set_yaw(self, yaw_rad):
        self.rotation_field.setSFRotation([0, 0, 1, yaw_rad])

    def _distance_2d(self, a, b):
        return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)

    def _move_toward(self, target_x, target_y, target_z, speed):
        pos = self._get_position()
        dx = target_x - pos[0]
        dy = target_y - pos[1]
        dz = target_z - pos[2]
        dist_h = math.sqrt(dx * dx + dy * dy)
        # Horizontal
        if dist_h > 0.05:
            ratio = min(speed / dist_h, 1.0)
            nx = pos[0] + dx * ratio + self.wind_drift[0]
            ny = pos[1] + dy * ratio + self.wind_drift[1]
            yaw = math.atan2(dy, dx)
            self._set_yaw(yaw)
        else:
            nx, ny = pos[0], pos[1]
        # Vertical
        if abs(dz) > 0.05:
            vz = min(MAX_V_SPEED, abs(dz)) * (1 if dz > 0 else -1)
            nz = pos[2] + vz
        else:
            nz = target_z
        self._set_position(nx, ny, nz)

    def _reached(self, target_x, target_y, target_z):
        pos = self._get_position()
        return (self._distance_2d(pos, [target_x, target_y]) < POSITION_TOLERANCE
                and abs(pos[2] - target_z) < ALTITUDE_TOLERANCE)

    # ──────────────────────────────────────────────────
    #  Phase logic
    # ──────────────────────────────────────────────────
    def _run_phase(self):
        pos = self._get_position()

        if self.phase == "PREFLIGHT":
            self.preflight_steps += 1
            if self.preflight_steps > 60:
                print("[PesticideDrone] Systems check OK — launching")
                self.phase = "TAKEOFF"

        elif self.phase == "TAKEOFF":
            self._move_toward(LAUNCH_PAD[0], LAUNCH_PAD[1], CRUISE_ALT, MAX_V_SPEED)
            if abs(pos[2] - CRUISE_ALT) < ALTITUDE_TOLERANCE:
                self.phase = "FLY_TO_FIELD"
                self._prep_next_row()
                print("[PesticideDrone] Cruise alt reached — flying to field")

        elif self.phase == "FLY_TO_FIELD":
            if self.row_target is None:
                self.phase = "RTL"
                return
            tx, ty = self.row_target
            self._move_toward(tx, ty, CRUISE_ALT, MAX_H_SPEED)
            if self._reached(tx, ty, CRUISE_ALT):
                self.phase = "DESCEND_TO_SPRAY"
                print(f"[PesticideDrone] Over row start — descending to spray alt")

        elif self.phase == "DESCEND_TO_SPRAY":
            tx, ty = self.row_target
            self._move_toward(tx, ty, SPRAY_ALT, MAX_V_SPEED)
            if abs(pos[2] - SPRAY_ALT) < ALTITUDE_TOLERANCE:
                self.spray_active = True
                # Now target the row END
                start, end = self.spray_rows[self.current_row_idx]
                self.row_target = end
                self.phase = "SPRAY_ROW"
                print(f"[PesticideDrone] Spraying row {self.current_row_idx + 1}/{len(self.spray_rows)}")

        elif self.phase == "SPRAY_ROW":
            tx, ty = self.row_target
            self._move_toward(tx, ty, SPRAY_ALT, SPRAY_SPEED)
            # Consume tank
            self.tank_level = max(0.0, self.tank_level - 0.12)
            # Track coverage
            total_rows = len(self.spray_rows)
            row_progress = 1.0 - (self._distance_2d(pos, [tx, ty]) /
                                  max(1.0, abs(FIELD_Y_MAX - FIELD_Y_MIN)))
            self.coverage = ((self.current_row_idx + row_progress) / total_rows) * 100.0

            if self._reached(tx, ty, SPRAY_ALT):
                self.spray_active = False
                self._log_spray_row()
                self.current_row_idx += 1
                if self.current_row_idx >= total_rows or self.tank_level <= 2.0:
                    self.phase = "CLIMB_RTL"
                    reason = "tank empty" if self.tank_level <= 2.0 else "complete"
                    print(f"[PesticideDrone] Spray mission {reason} — RTL")
                else:
                    self._prep_next_row()
                    self.phase = "TRANSITION_ROW"

        elif self.phase == "TRANSITION_ROW":
            # Climb to cruise, fly to next row start
            tx, ty = self.row_target
            self._move_toward(tx, ty, CRUISE_ALT, MAX_H_SPEED)
            if self._reached(tx, ty, CRUISE_ALT):
                self.phase = "DESCEND_TO_SPRAY"

        elif self.phase == "CLIMB_RTL":
            self._move_toward(pos[0], pos[1], CRUISE_ALT, MAX_V_SPEED)
            if abs(pos[2] - CRUISE_ALT) < ALTITUDE_TOLERANCE:
                self.phase = "RTL"
                print("[PesticideDrone] At cruise — returning to launch pad")

        elif self.phase == "RTL":
            self._move_toward(LAUNCH_PAD[0], LAUNCH_PAD[1], CRUISE_ALT, MAX_H_SPEED)
            if self._reached(LAUNCH_PAD[0], LAUNCH_PAD[1], CRUISE_ALT):
                self.phase = "LANDING"
                print("[PesticideDrone] Over pad — landing")

        elif self.phase == "LANDING":
            self._move_toward(LAUNCH_PAD[0], LAUNCH_PAD[1], LAUNCH_PAD[2], MAX_V_SPEED * 0.6)
            if abs(pos[2] - LAUNCH_PAD[2]) < ALTITUDE_TOLERANCE:
                self._set_position(LAUNCH_PAD[0], LAUNCH_PAD[1], LAUNCH_PAD[2])
                self.phase = "LANDED"
                print(f"[PesticideDrone] LANDED — coverage {self.coverage:.1f}% | tank {self.tank_level:.1f}%")

        elif self.phase == "LANDED":
            pass  # mission done

    def _prep_next_row(self):
        """Set row_target to the START of the next spray row."""
        if self.current_row_idx < len(self.spray_rows):
            start, end = self.spray_rows[self.current_row_idx]
            self.row_target = list(start)
        else:
            self.row_target = None

    def _log_spray_row(self):
        entry = {
            "row": self.current_row_idx + 1,
            "tank": round(self.tank_level, 1),
            "coverage": round(self.coverage, 1),
            "timestamp": round(self.robot.getTime(), 2),
        }
        self.spray_log.append(entry)
        print(f"  Row {entry['row']} done | tank {entry['tank']}% | coverage {entry['coverage']}%")

    # ──────────────────────────────────────────────────
    #  Battery & stress
    # ──────────────────────────────────────────────────
    def _update_battery(self):
        drain = 0.015
        if self.spray_active:
            drain = 0.035    # heavier drain while spraying
        if self.stress_mode == "low_battery":
            drain *= 3.0
        self.battery = max(0.0, self.battery - drain)

    def _apply_stress(self):
        if self.stress_mode == "gps_drift":
            import random
            self.gps_drift = [random.uniform(-0.5, 0.5),
                              random.uniform(-0.5, 0.5), 0]
        elif self.stress_mode == "wind":
            self.wind_drift = [0.15, 0.08]
        elif self.stress_mode == "nozzle_clog":
            # simulate reduced spray — tank drains but coverage slower
            self.tank_level = max(0.0, self.tank_level - 0.05)

    # ──────────────────────────────────────────────────
    #  Telemetry
    # ──────────────────────────────────────────────────
    def _build_telemetry(self):
        pos = self._get_position()
        return {
            "robot_id": "pesticide_drone",
            "x": round(pos[0], 3),
            "y": round(pos[1], 3),
            "z": round(pos[2], 3),
            "battery": round(self.battery, 1),
            "tank_level": round(self.tank_level, 1),
            "spray_active": self.spray_active,
            "coverage": round(self.coverage, 1),
            "phase": self.phase,
            "current_row": self.current_row_idx + 1,
            "total_rows": len(self.spray_rows),
            "timestamp": round(self.robot.getTime(), 2),
            "sensor_readings": [round(ds.getValue(), 2) for ds in self.distance_sensors],
        }

    async def _send_telemetry(self, data):
        if not self.backend_available:
            return
        try:
            import websockets
            if self.ws is None:
                self.ws = await websockets.connect("ws://localhost:8000/ws/pesticide_drone")
                self.backend_available = True
            await self.ws.send(json.dumps(data))
        except Exception:
            self.backend_available = False
            self.ws = None

    # ──────────────────────────────────────────────────
    #  Main loop
    # ──────────────────────────────────────────────────
    async def run(self):
        print("=" * 50)
        print("  SURGE PESTICIDE SPRAY DRONE")
        print("  Precision Agriculture Controller")
        print("=" * 50)

        # Try backend
        try:
            import websockets
            self.ws = await asyncio.wait_for(
                websockets.connect("ws://localhost:8000/ws/pesticide_drone"), timeout=2.0)
            self.backend_available = True
            print("[PesticideDrone] Backend connected")
        except Exception:
            self.backend_available = False
            print("[PesticideDrone] Standalone mode — no backend")

        while self.robot.step(self.timestep) != -1:
            self.step_count += 1
            self._apply_stress()
            self._run_phase()
            self._update_battery()

            if self.step_count % 10 == 0:
                telemetry = self._build_telemetry()
                await self._send_telemetry(telemetry)

                if self.step_count % 50 == 0:
                    print(f"  [{self.phase}] alt={telemetry['z']:.1f}m  "
                          f"tank={self.tank_level:.1f}%  coverage={self.coverage:.1f}%  "
                          f"batt={self.battery:.1f}%  row {self.current_row_idx+1}/{len(self.spray_rows)}")

            if self.battery <= 0:
                print("[PesticideDrone] BATTERY DEAD — emergency landing")
                self.phase = "LANDING"

            if self.phase == "LANDED" and self.step_count % 200 == 0:
                break

        print("\n  ── SPRAY MISSION SUMMARY ──")
        print(f"  Rows sprayed : {len(self.spray_log)}/{len(self.spray_rows)}")
        print(f"  Coverage     : {self.coverage:.1f}%")
        print(f"  Tank remain  : {self.tank_level:.1f}%")
        print(f"  Battery      : {self.battery:.1f}%")
        print(f"  Total time   : {self.robot.getTime():.1f}s")

        if self.ws:
            await self.ws.close()


def main():
    drone = PesticideDrone()
    asyncio.run(drone.run())


if __name__ == "__main__":
    main()
