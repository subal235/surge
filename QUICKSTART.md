# Surge - Quick Start Guide

Get the entire Surge platform running locally in 5 minutes - **No Python installation required!**

## Prerequisites

- **Docker & Docker Compose** (required)
- **Node.js 18+** (optional - only for frontend)
- **OpenAI API Key** (optional - for AI-powered robot)

## 3-Step Quick Start

### Step 1: Start Backend

```bash
cd backend
docker-compose up -d
```

**Services started:**
- ✅ PostgreSQL (port 5433)
- ✅ Redis (port 6379)
- ✅ FastAPI Backend (port 8000)

**Test it:**
```bash
curl http://localhost:8000/health
# Should return: {"status":"healthy",...}
```

Backend API docs: http://localhost:8000/docs

---

### Step 2: Create Simulation Run

```bash
# Create a new run and save the ID
RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')

echo "Run ID: $RUN_ID"
```

---

### Step 3: Start Robot Simulation (Docker)

**Option A: Using Helper Script (Easiest)**

```bash
# Make script executable (first time only)
chmod +x run-robot.sh

# Run robot (no AI, no OpenAI key needed)
./run-robot.sh 6e3c1242-d23a-4a1e-8305-c62781124d08 --no-ai
```

**Option B: Direct Docker Command**

```bash
docker run --rm \
  --network surge_network \
  -e BACKEND_URL=ws://surge_backend:8000 \
  -e BACKEND_API_URL=http://surge_backend:8000 \
  -v $(pwd)/simulation:/app \
  python:3.11-slim \
  bash -c "cd /app && pip install -q -r requirements.txt && PYTHONPATH=/app python robot/agent.py $RUN_ID --no-ai"
```

---

## ✅ **You're Done!**

You should see:
```
🤖 Starting robot simulation for run: abc-123...
Mode: Rule-based (no AI)
INFO - Robot initialized: robot_001
INFO - Connected to backend successfully
INFO - Starting autonomous control loop
INFO - Action: continue_task (confidence: 0.80)
```

---

## 🎮 Test Stress Injection

Inject failures to see how the robot reacts:

```bash
# Inject sensor noise
curl -X POST http://localhost:8000/api/stress/inject \
  -H "Content-Type: application/json" \
  -d "{\"run_id\": \"$RUN_ID\", \"stress_type\": \"sensor_noise\", \"severity\": \"high\"}"

# Inject battery drain
curl -X POST http://localhost:8000/api/stress/inject \
  -H "Content-Type: application/json" \
  -d "{\"run_id\": \"$RUN_ID\", \"stress_type\": \"battery_drain\", \"severity\": \"critical\"}"

# Inject communication delay
curl -X POST http://localhost:8000/api/stress/inject \
  -H "Content-Type: application/json" \
  -d "{\"run_id\": \"$RUN_ID\", \"stress_type\": \"communication_latency\", \"severity\": \"high\"}"
```

Watch the robot logs - you'll see it change behavior in response to failures!

---

## 📊 Optional: Frontend Dashboard

If you have Node.js installed:

```bash
cd frontend

# Install dependencies (first time only)
npm install

# Start dev server
npm run dev
```

Open: **http://localhost:3000**

You'll see:
- Live robot telemetry
- Real-time trust score
- One-click stress injection buttons
- Event timeline

---

## 📝 Complete Example (Copy-Paste)

```bash
# Terminal 1: Start backend
cd backend && docker-compose up -d

# Terminal 2: Create run & start robot
cd /path/to/surge
RUN_ID=$(curl -s -X POST http://localhost:8000/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')

echo "Run ID: $RUN_ID"

./run-robot.sh $RUN_ID --no-ai

# Terminal 3 (optional): Start dashboard
cd frontend && npm run dev

# Terminal 4: Inject stress
curl -X POST http://localhost:8000/api/stress/inject \
  -H "Content-Type: application/json" \
  -d "{\"run_id\": \"$RUN_ID\", \"stress_type\": \"sensor_noise\", \"severity\": \"high\"}"
```

---

## 🔧 Troubleshooting

### Backend won't start

```bash
# Check if port 8000 is in use
lsof -i :8000

# View logs
cd backend && docker-compose logs backend

# Restart
docker-compose restart backend
```

### Robot can't connect

Make sure:
1. Backend is running: `curl http://localhost:8000/health`
2. Run ID is correct
3. You're using `--network surge_network` in docker run

### View robot logs

```bash
# Logs are shown in terminal where robot is running
# Or check backend logs:
cd backend && docker-compose logs backend | grep -i "telemetry\|robot"
```

---

## 🚀 Advanced: With AI Planning

To use OpenAI for robot decisions:

```bash
# Set your OpenAI API key
export OPENAI_API_KEY=sk-your-key-here

# Run robot with AI
./run-robot.sh $RUN_ID
```

---

## 🛑 Stop Everything

```bash
# Stop robot: Ctrl+C in robot terminal

# Stop backend
cd backend && docker-compose down

# Stop frontend: Ctrl+C in frontend terminal
```

---

## 📖 Next Steps

- **Explore API:** http://localhost:8000/docs
- **Try different stress types:** See `/api/stress/types`
- **View run details:** `curl http://localhost:8000/api/runs/$RUN_ID`
- **Check trust score:** `curl http://localhost:8000/api/runs/$RUN_ID/score`

---

## 🎯 What You Built

✅ **Backend:** FastAPI + PostgreSQL + Redis
✅ **Robot:** Autonomous decision-making agent
✅ **Stress Engine:** Controlled fault injection
✅ **Scoring Engine:** Autonomy trust evaluation
✅ **Real-time:** WebSocket telemetry streaming

**No Python installation needed** - everything runs in Docker!

---

## 📚 More Documentation

- [DOCKER_GUIDE.md](DOCKER_GUIDE.md) - Detailed Docker instructions
- [DEPLOYMENT.md](DEPLOYMENT.md) - Deploy to Vultr + Vercel
- [README.md](README.md) - Full project overview
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - System architecture

---

**Ready to impress the judges!** 🚀
