# Surge - Autonomous Robotics Validation Platform

**Stress-test autonomous robots in simulation to determine if they're safe to deploy in the real world.**

## 🚀 What We Built

Surge is a simulation-based autonomy validation platform that evaluates autonomous robots before real-world deployment. Instead of building just another robot demo, we built the system that determines whether autonomous robots are **safe, reliable, and deployment-ready**.

### Product Components

1. **Autonomous Robot (Under Test)**
   - Simulated autonomous robot in a digital warehouse
   - AI-driven decision loop (sense → plan → act → evaluate)
   - Responds to sensor data, navigates autonomously, handles failures

2. **Autonomy Stress-Testing Platform**
   - Runs controlled simulation scenarios
   - Injects edge cases (sensor noise, latency, obstacles, conflicts)
   - Scores autonomy reliability
   - Generates deployment recommendations

## 🎯 The Problem

Companies deploying autonomous robots lack reliable ways to answer:
**"How do we know this robot's AI will behave safely in rare, unexpected situations?"**

Physical-world testing is expensive, dangerous, slow, and incomplete.
**Surge provides simulation-first autonomy validation.**

## 🧪 How It Works

1. Robot begins autonomous warehouse mission
2. Platform runs robot through test scenarios
3. **Stress Mode** activated - controlled disruptions injected:
   - Sensor degradation
   - Communication delays
   - Unexpected obstacles
   - Task conflicts
4. Robot reacts autonomously
5. System evaluates safety, recovery, and decision quality
6. Platform outputs:
   - **Autonomy Trust Score** (0-100)
   - **Failure Boundary Analysis**
   - **Go/No-Go Deployment Recommendation**

## 🏗️ Architecture

```
┌─────────────────────┐
│  Webots Simulation  │  ← Autonomous robot
└──────────┬──────────┘
           │ telemetry
           ↓
┌─────────────────────┐
│   Robot AI Agent    │  ← Decision loop
└──────────┬──────────┘
           │ WebSocket
           ↓
╔═══════════════════════╗
║  Vultr Backend        ║  ← System of record
║  (FastAPI + Postgres) ║
╚═══════════════════════╝
           │ API
           ↓
┌─────────────────────┐
│  Next.js Dashboard  │  ← Hosted on Vercel
└─────────────────────┘
```

## 🛠 Tech Stack

### Backend (Vultr)
- **FastAPI** - High-performance async API
- **PostgreSQL** - Simulation runs, telemetry, metrics
- **WebSockets** - Real-time telemetry streaming
- **Docker** - Containerized deployment

### Frontend (Vercel)
- **Next.js** - React framework
- **Tailwind CSS** - Styling
- **Recharts** - Data visualization

### Simulation
- **Webots** - Robot simulation
- **Python** - Autonomous agent control

### AI
- **OpenAI API** (GPT-4) - Mission planning, failure analysis, recommendations

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 18+
- Python 3.10+
- Webots (for simulation)

### 1. Backend (Vultr)

```bash
cd backend
cp .env.example .env
# Edit .env with your config
docker-compose up -d
```

Backend runs on `http://localhost:8000`

### 2. Frontend (Vercel)

```bash
cd frontend
npm install
npm run dev
```

Dashboard runs on `http://localhost:3000`

### 3. Robot Simulation

```bash
cd simulation
pip install -r requirements.txt
python robot/agent.py
```

## 📊 What Judges Will See

1. **Live autonomous robot** operating in warehouse simulation
2. **Real-time dashboard** showing robot state, metrics, trust score
3. **Stress Mode activated** - failure injected
4. **Robot makes unsafe decision**
5. **Dashboard updates**:
   - Trust score drops
   - Safety alert triggered
   - Deployment recommendation: "Not Ready"

## 🎯 Business Model

**B2B SaaS for robotics companies**

Target customers:
- Warehouse automation providers
- Manufacturing robotics companies
- Healthcare robotics firms
- Retail automation vendors

Value proposition:
- Validate autonomy before deployment
- Reduce real-world testing costs
- Generate compliance documentation
- Improve safety and reliability

## 🏢 One-Sentence Pitch

**"We stress-test autonomous robots in simulation to determine whether they are safe to deploy in the real world."**

## 📝 Project Structure

```
surge/
├── backend/              # Vultr-hosted FastAPI backend
│   ├── app/             # Application code
│   ├── Dockerfile       # Container config
│   └── docker-compose.yml
├── frontend/            # Vercel-hosted Next.js dashboard
│   ├── src/            # React components
│   └── public/         # Static assets
├── simulation/          # Robot autonomy agent
│   ├── robot/          # Control code
│   └── webots_world/   # Simulation environment
└── docs/               # Documentation
```

## 🔑 Key Features

- ✅ Real autonomous decision-making (not scripted)
- ✅ Controlled fault injection engine
- ✅ Real-time telemetry streaming
- ✅ Autonomy trust scoring algorithm
- ✅ Deployment safety recommendations
- ✅ Production-grade architecture

## 📄 License

MIT

## 👥 Team

Built for the AI Robotics Hackathon 2026

---

**Built with:**
🤖 Autonomous Robotics • 🧪 Simulation-First • 🧠 AI-Driven • ☁️ Vultr Backend • 🚀 Production-Ready
