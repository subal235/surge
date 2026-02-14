# Surge Webots Integration

Run the Surge autonomous robot in Webots 3D simulation.

## Quick Start

### 1. Install Webots

Download from: https://cyberbotics.com/#download

**macOS:**
```bash
# After installing, remove quarantine
sudo xattr -rd com.apple.quarantine /Applications/Webots.app
```

### 2. Open the World

```bash
# Open Webots
open -a Webots

# Then: File → Open World
# Navigate to: surge/simulation/webots_world/worlds/warehouse.wbt
```

### 3. Set Run ID

Before starting the simulation, set the RUN_ID:

```bash
# In terminal, export the RUN_ID
export RUN_ID=your-run-id-here

# OR edit the controller file to hardcode it
```

### 4. Start Backend

Make sure the Surge backend is running:

```bash
cd ../../backend
docker-compose up -d
```

### 5. Create a Run

```bash
RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')

echo "Run ID: $RUN_ID"
export RUN_ID
```

### 6. Run Simulation

In Webots:
1. Click the ▶️ (Play) button
2. Robot will start moving autonomously
3. Telemetry streams to backend
4. Watch dashboard at http://localhost:3000

---

## What You'll See

**Webots Window:**
- 3D warehouse environment
- E-puck robot navigating
- Cardboard boxes (obstacles)
- Robot avoiding obstacles autonomously

**Dashboard:**
- Live telemetry from Webots
- Real position from GPS
- Proximity sensor data
- Battery level

---

## Stress Testing in Webots

### Inject Sensor Noise

```bash
curl -X POST http://localhost:8000/api/stress/inject \
  -H "Content-Type: application/json" \
  -d "{\"run_id\": \"$RUN_ID\", \"stress_type\": \"sensor_noise\", \"severity\": \"high\"}"
```

**Effect:** Robot's sensors become noisy, navigation less precise

### Inject Battery Drain

```bash
curl -X POST http://localhost:8000/api/stress/inject \
  -H "Content-Type: application/json" \
  -d "{\"run_id\": \"$RUN_ID\", \"stress_type\": \"battery_drain\", \"severity\": \"critical\"}"
```

**Effect:** Battery drains rapidly in dashboard

---

## Architecture

```
┌──────────────────┐
│ Webots Simulator │ ← 3D physics simulation
│   (warehouse.wbt)│
└────────┬─────────┘
         │ Sensors/Motors
         ↓
┌──────────────────┐
│ surge_robot.py   │ ← Controller
│   (Python)       │
└────────┬─────────┘
         │ WebSocket
         ↓
┌──────────────────┐
│ Surge Backend    │ ← Validation platform
│   (FastAPI)      │
└────────┬─────────┘
         │ WebSocket
         ↓
┌──────────────────┐
│ Web Dashboard    │ ← Visualization
└──────────────────┘
```

---

## World Details

**Environment:**
- 10m x 10m warehouse floor
- Wall boundaries (0.5m high)
- 4 cardboard boxes (obstacles)
- Textured ground

**Robot:**
- E-puck mobile robot
- 8 distance sensors (360° coverage)
- GPS for position
- Compass for orientation
- Differential drive (2 wheels)

---

## Customization

### Add More Obstacles

Edit `worlds/warehouse.wbt`:

```wbt
CardboardBox {
  translation X Y 0.3
  size 0.6 0.6 0.6
}
```

### Change Robot

Replace E-puck with other robots:
- TurtleBot
- Pioneer 3-DX
- Custom robot

### Modify Controller

Edit `controllers/surge_robot/surge_robot.py`:
- Change navigation logic
- Add more sensors
- Implement advanced planning

---

## Troubleshooting

**Controller not found:**
```bash
# Make sure controller name matches directory
# Directory: controllers/surge_robot/
# File: surge_robot.py
```

**Connection errors:**
```bash
# Check backend is running
curl http://localhost:8000/health

# Check RUN_ID is set
echo $RUN_ID
```

**Robot not moving:**
- Check motors are initialized
- Check for errors in Webots console (bottom panel)
- Verify proximity sensors are enabled

---

## Demo Tips

**Split Screen View:**
1. Webots on left (3D view)
2. Dashboard on right (http://localhost:3000)
3. Inject stress
4. Watch robot react in both views simultaneously

**Recording:**
- Webots: Tools → Movie → Record Animation
- Records simulation as video
- Perfect for demo videos!

---

**Ready for the hackathon!** 🚀
