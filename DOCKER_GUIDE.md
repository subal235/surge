# Docker Setup Guide - Surge Platform

Run everything with Docker (no Python/Node.js installation needed!)

## Architecture

- **Backend** - Separate docker-compose in `backend/`
- **Simulation** - Separate Dockerfile in `simulation/`
- **Frontend** - Runs on Vercel (or locally with Node.js)

---

## 1. Start Backend (Already Running ✅)

```bash
cd backend
docker-compose up -d
```

**Services:**
- PostgreSQL (port 5433)
- Redis (port 6379)
- FastAPI Backend (port 8000)

**Check status:**
```bash
docker-compose ps
docker-compose logs -f backend
```

**Backend URL:** http://localhost:8000

---

## 2. Run Robot Simulation (Docker)

### Create a simulation run first:

```bash
# Create run and save the ID
RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')

echo "Run ID: $RUN_ID"
```

### Start robot in Docker:

**With AI (requires OpenAI API key):**
```bash
docker run --rm \
  --network surge_network \
  -e BACKEND_URL=ws://surge_backend:8000 \
  -e BACKEND_API_URL=http://surge_backend:8000 \
  -e OPENAI_API_KEY=your-key-here \
  -v $(pwd)/simulation:/app \
  python:3.11-slim \
  bash -c "cd /app && pip install -r requirements.txt && python robot/agent.py $RUN_ID"
```

**Without AI (rule-based, no API key needed):**
```bash
docker run --rm \
  --network surge_network \
  -e BACKEND_URL=ws://surge_backend:8000 \
  -e BACKEND_API_URL=http://surge_backend:8000 \
  -v $(pwd)/simulation:/app \
  python:3.11-slim \
  bash -c "cd /app && pip install -r requirements.txt && python robot/agent.py $RUN_ID --no-ai"
```

---

## 3. Frontend Dashboard

### Option A: Local (requires Node.js)
```bash
cd frontend
npm install
npm run dev
```
Open: http://localhost:3000

### Option B: Deploy to Vercel
```bash
cd frontend
vercel
```

---

## Quick Start (All in One)

```bash
# Terminal 1: Backend (already running)
cd backend && docker-compose up -d

# Terminal 2: Create run
RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')

# Terminal 3: Start robot (without AI)
docker run --rm \
  --network surge_network \
  -e BACKEND_URL=ws://surge_backend:8000 \
  -e BACKEND_API_URL=http://surge_backend:8000 \
  -v $(pwd)/simulation:/app \
  python:3.11-slim \
  bash -c "cd /app && pip install -r requirements.txt && python robot/agent.py $RUN_ID --no-ai"

# Terminal 4: Frontend
cd frontend && npm run dev
```

---

## Easier Method: Helper Script

Make the script executable:
```bash
chmod +x run-robot.sh
```

Then use it:
```bash
# Get a run ID first
RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')

# Run robot (rule-based, no AI needed)
./run-robot.sh $RUN_ID --no-ai

# Or with AI
./run-robot.sh $RUN_ID
```

---

## Current Status

✅ **Backend:** Running on http://localhost:8000
✅ **Database:** PostgreSQL on port 5433
✅ **Redis:** Running on port 6379
✅ **Run Created:** `d18a8aa7-66e6-4d8e-bb9a-bcf6811c8edd`

**Next:** Start the robot simulation using the commands above!

---

## Troubleshooting

**Robot can't connect to backend:**
```bash
# Make sure robot is on the same network
docker run --network surge_network ...
```

**OpenAI API errors:**
- Use `--no-ai` flag to run without OpenAI
- Or set valid `OPENAI_API_KEY` environment variable

**View logs:**
```bash
# Backend logs
cd backend && docker-compose logs -f backend

# Robot logs
# Shown directly in terminal when you run the docker command
```

---

## Stop Everything

```bash
# Stop backend
cd backend && docker-compose down

# Robot stops automatically when you Ctrl+C
```

---

## Architecture Diagram

```
┌─────────────────────┐
│   Frontend (Web)    │  ← localhost:3000 or Vercel
└──────────┬──────────┘
           │ HTTP/WS
           ↓
┌─────────────────────┐
│  Backend Container  │  ← localhost:8000
│  (surge_backend)    │
└──────────┬──────────┘
           │
    ┌──────┴──────┐
    ↓             ↓
┌──────────┐  ┌──────────┐
│PostgreSQL│  │  Redis   │
│Container │  │Container │
└──────────┘  └──────────┘
    ↑
    │ WebSocket
    │
┌──────────────────────┐
│  Robot Container     │  ← Run with docker run
│  (python:3.11-slim)  │
└──────────────────────┘
```

All containers communicate via `surge_network`.
