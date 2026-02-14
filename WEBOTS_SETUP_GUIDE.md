# Running SURGE Realistic Worlds Guide

## Overview

The SURGE platform includes three advanced realistic simulation environments for robotic autonomy validation:

1. **Warehouse Aisles** - Complex indoor navigation with narrow aisles, shelves, and obstacles
2. **Agriculture Field** - Outdoor navigation with crops, terrain variation, and farming equipment
3. **Hospital Corridors** - Hospital environment with medical equipment and patient-safe navigation

## Prerequisites

### Required Software
- **Webots 2025a** (Simulator) - [Download](https://cyberbotics.com/#download)
- **Docker & Docker Compose** - For running the backend
- **Python 3.9+** (if running without Docker)

### System Requirements
- **RAM**: Minimum 4GB (8GB recommended)
- **GPU**: Recommended for smooth simulation
- **Disk Space**: 2GB free

## Installation & Setup

### Step 1: Install Webots

**macOS:**
```bash
brew install webots
```

**Ubuntu/Linux:**
```bash
sudo apt-get install webots
```

**Windows:**
Download from https://cyberbotics.com/#download

### Step 2: Start the SURGE Backend

Navigate to the backend directory and start the services:

```bash
cd backend
docker-compose up -d
```

This starts:
- PostgreSQL Database (port 5433)
- Redis Cache (port 6379)
- FastAPI Backend (port 8000)

Verify the backend is running:
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2026-02-12T...",
  "database": "connected"
}
```

### Step 3: Create a Simulation Run

Create a new run session:

```bash
RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')

echo "Created run: $RUN_ID"
```

Save this `RUN_ID` for the next step.

## Running Different Worlds

### Option A: Warehouse Aisles (Recommended for First Run)

This world features:
- ✅ Multiple shelving units
- ✅ Narrow aisle navigation
- ✅ Pallets and boxes as obstacles
- ✅ Industrial equipment (forklift, workstation)
- ✅ Complex pathfinding challenges

**Launch:**
```bash
export RUN_ID="your-run-id-here"
export BACKEND_URL="ws://localhost:8000"
export ROBOT_ID="robot_001"

# Option 1: Using the helper script
./run-webots.sh $RUN_ID

# Option 2: Direct launch
open -a Webots simulation/webots_world/worlds/warehouse_realistic_enhanced.wbt
```

### Option B: Agriculture Field

This world features:
- ✅ 6 crop rows (narrow passages)
- ✅ Hay bales (circular obstacles)
- ✅ Farming equipment (tractor, water tank)
- ✅ Wooden crate storage areas
- ✅ Fence posts and boundary markers
- ✅ Rock obstacles (uneven terrain)

**Launch:**
```bash
export RUN_ID="your-run-id-here"
open -a Webots simulation/webots_world/worlds/agriculture_field_enhanced.wbt
```

### Option C: Hospital Corridors

This world features:
- ✅ Narrow hospital corridors
- ✅ Room dividers (complex pathways)
- ✅ Medical equipment (carts, IV stands, stretchers)
- ✅ Hospital beds
- ✅ Wheelchairs
- ✅ Patient-safe navigation requirements

**Launch:**
```bash
export RUN_ID="your-run-id-here"
open -a Webots simulation/webots_world/worlds/hospital_corridors_enhanced.wbt
```

## Using Webots Simulator

### First Launch Checklist

After Webots opens with a world:

1. **Check World Loaded**
   - Robot (TurtleBot3Burger) should appear
   - Environment obstacles should be visible
   - Terrain should render with textures

2. **Verify Robot Sensors**
   - GPS device ✓
   - Compass ✓
   - LiDAR (range sensor) ✓
   - Camera ✓
   - LED status indicator ✓

3. **Start Simulation**
   - Click the ▶️ **Play Button** in the toolbar
   - Simulation starts with timestep of 32ms
   - Robot should begin autonomous movement

### Monitor Robot Behavior

**Watch for:**
- ✅ GPS coordinates updating in console
- ✅ LiDAR detecting nearby obstacles
- ✅ Camera feed processing
- ✅ Robot avoiding obstacles intelligently
- ✅ Real-time telemetry sent to backend

### Debug Console (Optional)

To view detailed console output:
```
Webots → View → Console
```

You'll see:
- Sensor readings
- Navigation planning
- Collision detection events
- Connection status to SURGE backend

## Dashboard Monitoring

While the simulation runs, monitor in real-time:

```bash
# Open dashboard (requires Node.js)
cd frontend
npm install
npm run dev

# Visit: http://localhost:3000
```

**Dashboard shows:**
- Live robot position (GPS data)
- Sensor readings
- Navigation decisions
- Battery level
- Obstacle detection
- Real-time video feed (if camera enabled)

## Environment Variables

Set these before launching Webots:

```bash
# Connection
export BACKEND_URL="ws://localhost:8000"
export ROBOT_ID="robot_001"
export RUN_ID="generated-uuid-here"

# Optional
export SIMULATION_SPEED="1.0"  # 1.0 = real-time, 2.0 = 2x speed
export STRESS_TEST_MODE="false"  # true to inject sensor noise/delays
```

## Troubleshooting

### Problem: Webots Won't Start
```bash
# Clear Webots cache
rm -rf ~/.webots

# Try launching from terminal with debug output
webots --version
webots --help
```

### Problem: Robot Not Connecting to Backend
```bash
# Check backend is running
curl http://localhost:8000/health

# Check environment variables
echo $BACKEND_URL
echo $RUN_ID

# Check logs
docker logs backend (if using Docker)
```

### Problem: Slow Simulation
- Reduce world complexity
- Disable camera for faster performance
- Use `SIMULATION_SPEED=0.5` for debugging

### Problem: Physics Issues
- Check robot starting position (should be on ground level)
- Verify floor material friction (0.5-0.8 typical)
- Ensure obstacles have proper boundingObject nodes

## Advanced Usage

### Record Simulation Data

Data is automatically recorded to:
- **Database**: PostgreSQL (port 5433)
- **Files**: `backend/runs/` directory
- **Format**: JSON telemetry + sensor data

Query recorded data:
```bash
curl http://localhost:8000/api/runs/$RUN_ID/telemetry | jq
```

### Export Results

```bash
# Export run as CSV
curl http://localhost:8000/api/runs/$RUN_ID/export?format=csv > run_data.csv

# Export video recording
ls backend/recordings/
```

### Stress Testing Mode

Inject realistic stressors:

```bash
export STRESS_TEST_MODE="true"
export SENSOR_NOISE_LEVEL="0.2"       # 20% noise
export COMMUNICATION_DELAY="100"      # 100ms delay in ms
export BATTERY_DRAIN_RATE="1.5"       # 1.5x normal drain

./run-webots.sh $RUN_ID
```

## Keyboard Controls (in Webots)

- **SPACE** - Pause/Resume simulation
- **R** - Reset robot to start position
- **Scroll** - Zoom in/out
- **Click + Drag** - Rotate view
- **Right Click** - Pan view
- **F** - Fit view to scene

## World Specifications

### Warehouse Aisles
- **Floor Size**: 25m × 18m
- **Obstacles**: 16+ (shelves, pallets, equipment)
- **Navigation Difficulty**: ⭐⭐⭐⭐
- **Typical Duration**: 10-15 minutes autonomous run

### Agriculture Field
- **Floor Size**: 35m × 28m
- **Obstacles**: 14+ (crop rows, hay, equipment, posts)
- **Navigation Difficulty**: ⭐⭐⭐⭐⭐
- **Typical Duration**: 15-20 minutes autonomous run

### Hospital Corridors
- **Floor Size**: 28m × 22m
- **Obstacles**: 16+ (walls, dividers, medical equipment)
- **Navigation Difficulty**: ⭐⭐⭐⭐⭐
- **Typical Duration**: 12-18 minutes autonomous run

## Performance Metrics

After running a world, query performance:

```bash
# Get run statistics
curl http://localhost:8000/api/runs/$RUN_ID | jq

# Get sample output
{
  "id": "run-uuid",
  "status": "running",
  "start_time": "2026-02-12T10:30:00Z",
  "robot_id": "robot_001",
  "metrics": {
    "distance_traveled": 42.5,
    "obstacles_avoided": 12,
    "battery_remaining": 75.2,
    "navigation_accuracy": 0.94
  }
}
```

## Next Steps

1. ✅ Run all three worlds to test different environments
2. ✅ Monitor telemetry data in the backend
3. ✅ Adjust robot parameters (speed, turning radius) via backend
4. ✅ Run stress tests to validate robustness
5. ✅ Export results and generate performance reports

## Support

For issues or questions:
- Check logs: `docker logs backend`
- Review backend API: http://localhost:8000/docs
- Check simulation output: Webots → View → Console

