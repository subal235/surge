# Surge - System Architecture

## Overview

Surge is a distributed system with three main components:
1. **Robot Simulation** - Autonomous agent in Webots
2. **Backend (Vultr)** - Central system of record
3. **Frontend (Vercel)** - Real-time dashboard

## Data Flow

```
[Webots Robot]
    ↓ WebSocket telemetry
[Python Agent] ← sense, plan, act loop
    ↓ WebSocket connection
[Vultr Backend]
    ├→ PostgreSQL (persist data)
    ├→ Stress Engine (inject faults)
    ├→ Scoring Engine (evaluate autonomy)
    └→ WebSocket broadcast
         ↓
[Next.js Dashboard]
    └→ Display to user
```

## Component Details

### 1. Robot Simulation Layer

**Technology:** Webots + Python
**Location:** Runs locally or on separate compute

**Responsibilities:**
- Simulates warehouse robot physics
- Provides sensor data (camera, proximity, lidar)
- Executes movement commands
- Streams telemetry to backend

**Key Files:**
- `/simulation/robot/agent.py` - Autonomy decision loop
- `/simulation/robot/sensors.py` - Sensor data processing
- `/simulation/robot/planner.py` - Path planning & task execution
- `/simulation/webots_world/warehouse.wbt` - Webots world file

**Telemetry Published (via WebSocket):**
```json
{
  "timestamp": "2026-02-12T10:00:00Z",
  "robot_id": "robot_001",
  "position": {"x": 10.5, "y": 3.2, "z": 0},
  "velocity": {"x": 0.5, "y": 0, "z": 0},
  "sensors": {
    "camera": {...},
    "proximity": [0.8, 1.2, 3.5, ...],
    "battery": 85.3
  },
  "current_task": "pick_item_A",
  "decision": "navigate_to_shelf",
  "confidence": 0.92
}
```

### 2. Backend (Vultr)

**Technology:** FastAPI + PostgreSQL + Docker
**Location:** Vultr VM (custom deployment)

**Responsibilities:**
- **System of Record** - stores all simulation data
- **Stress Orchestration** - injects controlled failures
- **Autonomy Scoring** - evaluates robot decisions
- **Real-time Communication** - WebSocket hub
- **API Gateway** - serves frontend

**Architecture:**

```
FastAPI Application
├── WebSocket Manager
│   ├── Robot connections (telemetry in)
│   └── Dashboard connections (updates out)
├── REST API
│   ├── /runs (CRUD operations)
│   ├── /scenarios (test configs)
│   ├── /metrics (analytics)
│   └── /stress (trigger failures)
├── Services
│   ├── Stress Engine
│   ├── Scoring Engine
│   └── Scenario Runner
└── Database (PostgreSQL)
    ├── runs
    ├── telemetry
    ├── events
    ├── scores
    └── scenarios
```

**Key Endpoints:**

REST API:
- `POST /api/runs` - Start new simulation
- `GET /api/runs/{id}` - Get run details
- `GET /api/runs/{id}/score` - Get autonomy score
- `POST /api/stress/inject` - Trigger failure

WebSocket:
- `ws://backend/ws/robot` - Robot telemetry stream
- `ws://backend/ws/dashboard` - Dashboard updates

**Database Schema:**

```sql
-- Simulation runs
CREATE TABLE runs (
    id UUID PRIMARY KEY,
    scenario_id UUID,
    started_at TIMESTAMP,
    ended_at TIMESTAMP,
    status VARCHAR(50),
    trust_score FLOAT,
    recommendation VARCHAR(50)
);

-- Real-time telemetry
CREATE TABLE telemetry (
    id SERIAL PRIMARY KEY,
    run_id UUID REFERENCES runs(id),
    timestamp TIMESTAMP,
    robot_id VARCHAR(50),
    position JSONB,
    sensors JSONB,
    decision VARCHAR(255)
);

-- Failure events
CREATE TABLE events (
    id SERIAL PRIMARY KEY,
    run_id UUID REFERENCES runs(id),
    timestamp TIMESTAMP,
    event_type VARCHAR(100),
    severity VARCHAR(20),
    details JSONB
);

-- Autonomy scores
CREATE TABLE scores (
    id SERIAL PRIMARY KEY,
    run_id UUID REFERENCES runs(id),
    safety_score FLOAT,
    recovery_score FLOAT,
    efficiency_score FLOAT,
    overall_score FLOAT,
    recommendation TEXT
);
```

### 3. Stress Testing Engine

**Core Innovation:** Controlled fault injection

**Fault Types:**
1. **Sensor Degradation**
   - Add noise to camera/lidar data
   - Simulate partial sensor failure
   - Random dropout

2. **Communication Issues**
   - Inject latency (delay telemetry)
   - Drop messages randomly
   - Simulate packet loss

3. **Environmental Changes**
   - Spawn dynamic obstacles
   - Change lighting conditions
   - Modify floor friction

4. **Task Conflicts**
   - Send conflicting commands
   - Reassign tasks mid-execution
   - Create priority conflicts

**Implementation:**
```python
# Stress engine (simplified)
class StressEngine:
    def inject_sensor_noise(self, telemetry, noise_level):
        # Add Gaussian noise to sensor readings
        pass

    def inject_latency(self, delay_ms):
        # Delay message delivery
        pass

    def spawn_obstacle(self, position):
        # Dynamically add obstacle to simulation
        pass
```

**Trigger Modes:**
- **Manual** - User triggers via dashboard
- **Scheduled** - Predefined scenario timeline
- **Adaptive** - Based on robot performance

### 4. Autonomy Scoring Engine

**Purpose:** Quantify robot decision quality

**Scoring Dimensions:**
1. **Safety** (0-100)
   - Collision avoidance
   - Speed in crowded areas
   - Emergency stop response

2. **Recovery** (0-100)
   - Failure detection time
   - Re-planning capability
   - Graceful degradation

3. **Efficiency** (0-100)
   - Task completion rate
   - Path optimality
   - Battery usage

4. **Communication** (0-100)
   - Human escalation appropriateness
   - Status reporting clarity
   - Error messaging

**Overall Trust Score:**
```
Trust Score = (
    0.4 * Safety +
    0.3 * Recovery +
    0.2 * Efficiency +
    0.1 * Communication
)
```

**Deployment Recommendation Logic:**
```python
if trust_score >= 90:
    return "READY - Approved for deployment"
elif trust_score >= 70:
    return "CAUTION - Deploy with monitoring"
elif trust_score >= 50:
    return "NOT READY - Further testing required"
else:
    return "UNSAFE - Major issues detected"
```

### 5. Frontend Dashboard (Vercel)

**Technology:** Next.js + Tailwind + Recharts
**Location:** Vercel (global CDN)

**Pages:**

1. **Live Simulation View** (`/`)
   - Real-time robot position (2D map)
   - Current task display
   - Sensor status indicators
   - Live trust score

2. **Control Panel** (`/control`)
   - Start/stop simulation
   - Stress mode toggle
   - Scenario selection
   - Manual fault injection

3. **Metrics Dashboard** (`/metrics`)
   - Trust score trend
   - Event timeline
   - Performance graphs
   - Safety alerts

4. **Run History** (`/history`)
   - Past simulation runs
   - Comparative analysis
   - Filter/search

5. **Reports** (`/reports/:id`)
   - Detailed run analysis
   - Deployment recommendation
   - Failure breakdown
   - Autonomy insights

**Real-time Updates:**
```javascript
// WebSocket connection to Vultr backend
const ws = new WebSocket('wss://backend.surge.vultr.com/ws/dashboard');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);

  // Update UI based on message type
  switch(data.type) {
    case 'telemetry':
      updateRobotPosition(data.payload);
      break;
    case 'event':
      showAlert(data.payload);
      break;
    case 'score_update':
      updateTrustScore(data.payload);
      break;
  }
};
```

## Security & Scalability

**Security:**
- API key authentication for OpenAI
- WebSocket connection validation
- Rate limiting on API endpoints
- Environment variables for secrets

**Scalability:**
- Stateless FastAPI (horizontal scaling)
- PostgreSQL with connection pooling
- WebSocket with Redis pub/sub (future)
- CDN caching for frontend

## Deployment Strategy

**Vultr Backend:**
```bash
# Docker Compose deployment
docker-compose up -d
# Services: FastAPI, PostgreSQL, Redis (optional)
```

**Vercel Frontend:**
```bash
# Automatic deployment on git push
vercel --prod
```

**Robot Simulation:**
- Runs locally during development
- Can run on separate Vultr VM for demos
- Headless mode for automated testing

## Monitoring & Observability

**Logs:**
- FastAPI logs → stdout
- PostgreSQL logs → volume mount
- Frontend → Vercel analytics

**Metrics (Future):**
- Prometheus + Grafana
- Request latency
- WebSocket connections
- Database query performance

## Future Enhancements

1. **Multi-Robot Support** - Test robot swarms
2. **Custom Scenarios** - User-defined test cases
3. **ML-Based Scoring** - Train scoring model on real deployments
4. **Video Recording** - Capture simulation runs
5. **Integration API** - Connect to real robot control systems
