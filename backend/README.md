# Surge Backend

FastAPI backend for the Surge Autonomy Platform.

## Features

- **REST API** - CRUD operations for runs, scenarios
- **WebSocket Streaming** - Real-time telemetry and updates
- **Stress Testing Engine** - Controlled fault injection
- **Autonomy Scoring** - Evaluates robot decision quality
- **PostgreSQL** - Persistent data storage
- **Redis** - Optional caching and pub/sub

## Quick Start

### Using Docker (Recommended)

```bash
# Copy environment variables
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down
```

Backend will be available at `http://localhost:8000`

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your config

# Run database (requires PostgreSQL installed)
# Or use: docker-compose up -d postgres

# Run application
uvicorn app.main:app --reload --port 8000
```

## API Endpoints

### REST API

**Runs**
- `POST /api/runs` - Create new simulation run
- `GET /api/runs` - List all runs
- `GET /api/runs/{id}` - Get run details
- `PATCH /api/runs/{id}` - Update run
- `POST /api/runs/{id}/complete` - Complete run and calculate score
- `GET /api/runs/{id}/telemetry` - Get run telemetry
- `GET /api/runs/{id}/events` - Get run events
- `GET /api/runs/{id}/score` - Get autonomy score

**Stress Testing**
- `POST /api/stress/inject` - Inject stress event
- `POST /api/stress/{run_id}/random` - Inject random stress
- `GET /api/stress/types` - List stress types

**Health**
- `GET /health` - Health check
- `GET /` - API information

### WebSocket Endpoints

**Robot Connection**
```
ws://localhost:8000/ws/robot/{run_id}
ws://localhost:8000/ws/telemetry/{run_id}  (with DB persistence)
```

**Dashboard Connection**
```
ws://localhost:8000/ws/dashboard
```

## Interactive Documentation

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Project Structure

```
backend/
├── app/
│   ├── core/              # Core functionality
│   │   ├── config.py      # Configuration
│   │   ├── database.py    # Database setup
│   │   └── websocket.py   # WebSocket manager
│   ├── models/            # SQLAlchemy models
│   │   └── run.py
│   ├── schemas/           # Pydantic schemas
│   │   └── run.py
│   ├── routers/           # API routes
│   │   ├── runs.py
│   │   ├── stress.py
│   │   └── websocket.py
│   ├── services/          # Business logic
│   │   ├── stress_engine.py
│   │   └── scoring_engine.py
│   └── main.py            # FastAPI app
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Environment Variables

```env
# Application
APP_NAME=Surge Autonomy Platform
DEBUG=true

# Server
HOST=0.0.0.0
PORT=8000

# Database
DATABASE_URL=postgresql://surge:surge_password@postgres:5432/surge_db

# OpenAI
OPENAI_API_KEY=sk-your-key-here

# CORS
ALLOWED_ORIGINS=http://localhost:3000,https://your-frontend.vercel.app
```

## Database Schema

**Tables:**
- `runs` - Simulation runs
- `telemetry` - Robot telemetry data
- `events` - Stress events and failures
- `scores` - Autonomy scores
- `scenarios` - Test scenarios

## Stress Testing

Available stress types:
- `sensor_noise` - Inject sensor degradation
- `communication_latency` - Add delays
- `dynamic_obstacle` - Spawn obstacles
- `task_conflict` - Send conflicting tasks
- `battery_drain` - Simulate battery drain
- `random` - Random stress event

Severity levels: `low`, `medium`, `high`, `critical`

## Autonomy Scoring

Scoring dimensions:
- **Safety** (40%) - Collision avoidance, speed control
- **Recovery** (30%) - Failure detection and recovery
- **Efficiency** (20%) - Task completion, optimization
- **Communication** (10%) - Status reporting

Trust Score: 0-100
- 90+: READY for deployment
- 70-89: CAUTION - monitor closely
- 50-69: NOT READY - more testing needed
- <50: UNSAFE - major issues

## Development

Run tests:
```bash
pytest
```

Format code:
```bash
black app/
```

Type checking:
```bash
mypy app/
```

## Deployment (Vultr)

1. SSH into Vultr VM
2. Clone repository
3. Copy `.env` and set production values
4. Run `docker-compose up -d`
5. Configure reverse proxy (Nginx) if needed

## Troubleshooting

**Database connection errors:**
```bash
# Check PostgreSQL is running
docker-compose ps

# View database logs
docker-compose logs postgres
```

**WebSocket connection issues:**
```bash
# Check CORS settings in .env
# Verify firewall allows WebSocket connections
```

## License

MIT
