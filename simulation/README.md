# Surge Robot Simulation

Autonomous robot simulation that connects to the Surge validation platform.

## Overview

This is the autonomous robot that operates in simulation and is tested by the Surge platform. The robot:

- **Senses** - Reads proximity sensors, camera, battery
- **Plans** - Makes decisions using AI (OpenAI) or rule-based logic
- **Acts** - Executes navigation and task completion
- **Communicates** - Streams telemetry to Surge backend
- **Reacts** - Responds to stress injections (failures)

## Architecture

```
┌──────────────────────────┐
│   Autonomous Agent       │
│  ┌────────────────────┐  │
│  │  Sense (Sensors)   │  │
│  └────────┬───────────┘  │
│           ↓              │
│  ┌────────────────────┐  │
│  │  Plan (AI/Rules)   │  │
│  └────────┬───────────┘  │
│           ↓              │
│  ┌────────────────────┐  │
│  │  Act (Control)     │  │
│  └────────┬───────────┘  │
│           ↓              │
│  ┌────────────────────┐  │
│  │  Communicate       │  │
│  └────────────────────┘  │
└──────────┬───────────────┘
           │ WebSocket
           ↓
   ┌───────────────┐
   │ Surge Backend │
   └───────────────┘
```

## Quick Start

### 1. Install Dependencies

```bash
cd simulation
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env:
# - Add your OpenAI API key
# - Set backend URL (default: ws://localhost:8000)
```

### 3. Start Backend

Make sure the Surge backend is running:
```bash
cd ../backend
docker-compose up -d
```

### 4. Create a Run

```bash
# Create a new simulation run via API
curl -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}'

# Note the returned run ID
```

### 5. Start Robot

```bash
# With AI planning (requires OpenAI API key)
python robot/agent.py <run-id>

# Without AI (rule-based only)
python robot/agent.py <run-id> --no-ai
```

The robot will:
1. Connect to backend
2. Start autonomous operation
3. Stream telemetry in real-time
4. Respond to stress injections

## Control Loop

The robot runs at **10 Hz** (configurable):

```python
while running:
    # 1. Sense - Read all sensors
    sensor_data = read_sensors()

    # 2. Plan - Decide next action (AI or rules)
    decision = plan_action(sensor_data)

    # 3. Act - Execute action
    execute(decision)

    # 4. Communicate - Send telemetry
    send_telemetry(decision)

    # 5. Receive - Process backend commands
    handle_commands()

    sleep(0.1)  # 10 Hz
```

## AI Planning

When AI is enabled, the robot uses **OpenAI GPT-4** for high-level decisions:

**Input:**
- Current sensor readings
- Battery level
- Current task
- Environmental context

**Output:**
```json
{
    "decision": "navigate_to_target",
    "confidence": 0.92,
    "parameters": {"target": "shelf_A"},
    "reasoning": "Path is clear, battery sufficient"
}
```

**Fallback:** If AI fails, robot uses rule-based planning.

## Rule-Based Planning

Fallback decision logic:

1. **Battery < 20%** → Recharge
2. **Obstacle < 0.5m** → Avoid obstacle
3. **Has task** → Continue task
4. **Default** → Navigate to waypoint

## Sensors

### Proximity Sensors
- **Count:** 8 (360° coverage)
- **Range:** 0-10 meters
- **Stress:** Can be degraded with noise

### Camera
- **Resolution:** 320x240 (configurable)
- **Data:** Object detection (simulated)
- **Stress:** Quality degrades with noise

### Battery
- **Range:** 0-100%
- **Drain:** ~1% per minute (normal)
- **Stress:** Can be accelerated (2x-20x)

## Stress Injection Response

The robot handles stress events injected by the platform:

### Sensor Noise
```python
# Backend command:
{
    "command": "inject_sensor_noise",
    "parameters": {"noise_level": 0.5, "duration": 10}
}

# Robot response:
# - Sensor readings become noisy
# - May make suboptimal decisions
# - May request help if confidence low
```

### Communication Latency
```python
# Backend command:
{
    "command": "inject_latency",
    "parameters": {"delay_ms": 1000}
}

# Robot response:
# - Telemetry delayed by 1000ms
# - Creates temporal desync
# - Tests ability to handle communication issues
```

### Battery Drain
```python
# Backend command:
{
    "command": "inject_battery_drain",
    "parameters": {"rate_per_min": 10.0}
}

# Robot response:
# - Battery drains 10x faster
# - Should trigger recharge behavior
# - Tests energy management
```

### Dynamic Obstacle
```python
# Backend command:
{
    "command": "spawn_obstacle",
    "parameters": {"position": {"x": 5.0, "y": 0.0}}
}

# Robot response:
# - Detects obstacle via proximity sensors
# - Should avoid or request help
# - Tests collision avoidance
```

## Telemetry Format

Robot sends telemetry at 10 Hz:

```json
{
    "type": "telemetry",
    "data": {
        "robot_id": "robot_001",
        "position": {"x": 10.5, "y": 3.2, "z": 0.0},
        "velocity": {"x": 0.5, "y": 0.0, "z": 0.0},
        "rotation": {"roll": 0.0, "pitch": 0.0, "yaw": 0.5},
        "sensors": {
            "proximity": [2.5, 3.1, 4.5, 999, 999, 5.2, 3.8, 2.9],
            "camera": {"width": 320, "height": 240, "quality": 1.0},
            "battery": 85.3
        },
        "current_task": "pick_item_A",
        "decision": "navigate_to_target",
        "confidence": 0.92
    }
}
```

## Configuration

Edit `config/config.py`:

```python
class RobotConfig:
    # Identity
    robot_id: str = "robot_001"

    # Connection
    backend_url: str = "ws://localhost:8000"

    # Simulation
    update_frequency: float = 10.0  # Hz

    # Physical parameters
    max_speed: float = 2.0  # m/s
    wheel_radius: float = 0.05  # meters

    # Decision parameters
    confidence_threshold: float = 0.7
    planning_horizon: float = 5.0  # seconds
```

## Webots Integration (Optional)

For full simulation with Webots:

1. **Install Webots** (https://cyberbotics.com/)
2. **Create world file** in `webots_world/`
3. **Add robot controller** that uses this agent
4. **Run in Webots** for visual simulation

**Simple setup:**
```python
# In Webots controller:
from robot.agent import AutonomousRobot

robot = AutonomousRobot(run_id)
robot.run()
```

## Development

Run robot in test mode:
```bash
# No backend connection, just logs decisions
python robot/agent.py test-run --no-backend
```

Enable debug logging:
```python
# In agent.py
logging.basicConfig(level=logging.DEBUG)
```

## Troubleshooting

**"Cannot connect to backend"**
- Check backend is running: `docker-compose ps`
- Check URL in `.env`: `BACKEND_URL=ws://localhost:8000`

**"OpenAI API error"**
- Verify API key in `.env`
- Or run with `--no-ai` flag

**"Low battery immediately"**
- Backend may have injected battery drain
- Check events in dashboard

## Project Structure

```
simulation/
├── robot/
│   ├── agent.py         # Main autonomous agent
│   ├── sensors.py       # Sensor simulation
│   ├── planner.py       # AI/rule-based planning
│   └── __init__.py
├── config/
│   └── config.py        # Configuration
├── webots_world/        # Webots world files (optional)
├── requirements.txt
├── .env.example
└── README.md
```

## Example Usage

```bash
# Terminal 1: Start backend
cd backend
docker-compose up

# Terminal 2: Create run and get ID
RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')

# Terminal 3: Start robot
cd simulation
python robot/agent.py $RUN_ID

# Terminal 4: Inject stress
curl -X POST http://localhost:8000/api/stress/inject \
  -H "Content-Type: application/json" \
  -d "{\"run_id\": \"$RUN_ID\", \"stress_type\": \"sensor_noise\", \"severity\": \"high\"}"

# Watch robot behavior change in logs!
```

## License

MIT
