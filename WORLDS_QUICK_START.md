# SURGE Realistic Worlds - Quick Start

## 🚀 30-Second Launch

```bash
# Terminal 1: Start Backend
cd backend && docker-compose up -d

# Terminal 2: Create Run ID
RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')
echo $RUN_ID

# Terminal 3: Launch Webots with Warehouse World
export RUN_ID=$RUN_ID
export BACKEND_URL="ws://localhost:8000"
open -a Webots simulation/webots_world/worlds/warehouse_realistic_enhanced.wbt

# In Webots: Click ▶️ (Play) to start simulation
```

## 🌍 Three Worlds Available

### 1. **Warehouse Aisles** (Best for Beginners)
File: `warehouse_realistic_enhanced.wbt`
- Shelves + aisles
- Obstacle avoidance
- 10-15 min runs

```bash
open -a Webots simulation/webots_world/worlds/warehouse_realistic_enhanced.wbt
```

### 2. **Agriculture Field** (Most Challenging)
File: `agriculture_field_enhanced.wbt`
- Crop rows, hay bales, tractors
- Outdoor terrain
- 15-20 min runs

```bash
open -a Webots simulation/webots_world/worlds/agriculture_field_enhanced.wbt
```

### 3. **Hospital Corridors** (Patient-Safe)
File: `hospital_corridors_enhanced.wbt`
- Narrow corridors, medical equipment
- Complex pathfinding
- 12-18 min runs

```bash
open -a Webots simulation/webots_world/worlds/hospital_corridors_enhanced.wbt
```

## 📊 Monitor Results

While simulation runs:

```bash
# Terminal 4: Watch telemetry
watch -n 1 'curl -s http://localhost:8000/api/runs/$RUN_ID | jq .metrics'
```

## 🛠️ Key Features

✅ **Realistic Physics** - Proper friction, gravity, collisions
✅ **Advanced Sensors** - GPS, Compass, LiDAR, Camera
✅ **Complex Obstacles** - 14-16 per world
✅ **Real-time Telemetry** - Connected to backend
✅ **Multiple Environments** - Test different scenarios
✅ **Path Planning** - Autonomous navigation

## 📝 Robot Specs

- **Model**: TurtleBot3 Burger
- **Sensors**: GPS, Compass, LiDAR (360°), HD Camera
- **Speed**: 0.22 m/s max
- **Battery**: 100% → continuous operation during test
- **Processing**: Autonomous decision-making via AI

## 🎮 Webots Controls

- **▶️ Play** - Start simulation
- **⏸️ Pause** - Pause/resume
- **🔂 Reset** - Return robot to start
- **Scroll** - Zoom
- **Drag** - Rotate view

## ✨ Features by World

### Warehouse
- 6 tall shelves (2.4m high)
- 3 pallet stacks
- Industrial equipment
- Multiple crossing points
- **Challenge**: Narrow aisle navigation

### Agriculture
- 6 crop rows (dense vegetation)
- 4 hay bales (round obstacles)
- Tractor + water tank
- 3 wooden crate clusters
- **Challenge**: Uneven terrain + row navigation

### Hospital
- 4 room dividers (maze-like)
- 4 medical carts
- 2 hospital beds
- 2 wheelchairs
- 3 IV stands
- **Challenge**: Tight space, patient safety

## 🐛 Common Issues

| Issue | Solution |
|-------|----------|
| Webots won't start | `rm -rf ~/.webots` then restart |
| Robot not moving | Click ▶️ Play button |
| No backend connection | Check `curl http://localhost:8000/health` |
| Slow simulation | Disable camera: Comment out `Camera` in world file |
| World won't load | Update Webots to 2025a version |

## 📚 Full Documentation

See `WEBOTS_SETUP_GUIDE.md` for:
- Complete installation steps
- Environment variables
- Advanced troubleshooting
- Data export & analysis
- Performance metrics

## 🎯 Next Steps

1. Run warehouse world (easiest)
2. Monitor dashboard at http://localhost:3000
3. Try agriculture field (outdoor)
4. Test hospital corridors (tightest)
5. Export results via backend API

---

**Happy Simulating! 🤖**

