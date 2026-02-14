# Surge - Deployment Guide

Complete deployment guide for the Surge Autonomy Validation Platform.

## Architecture Overview

```
┌─────────────────┐
│ Vercel (Global) │  ← Frontend (Next.js)
└────────┬────────┘
         │ HTTPS/WSS
         ↓
┌─────────────────┐
│ Vultr VM        │  ← Backend (FastAPI + PostgreSQL)
│ (Docker)        │
└────────┬────────┘
         │ WebSocket
         ↓
┌─────────────────┐
│ Local/Separate  │  ← Robot Simulation
│ Machine         │
└─────────────────┘
```

## Prerequisites

- **Vultr Account** - For backend hosting
- **Vercel Account** - For frontend hosting
- **OpenAI API Key** - For AI-driven robot decisions
- **Docker** - For backend deployment
- **Node.js 18+** - For frontend development

## Part 1: Backend Deployment (Vultr)

### 1.1 Create Vultr VM

1. **Log into Vultr**
2. **Deploy New Instance**
   - Choose: Cloud Compute - Shared CPU
   - Location: Choose closest to you
   - Image: Ubuntu 22.04 LTS
   - Plan: $12/month (2 vCPU, 4GB RAM)
   - Additional Features: Enable IPv4
   - Server Hostname: `surge-backend`

3. **Note your server IP**

### 1.2 SSH into Server

```bash
ssh root@YOUR_VULTR_IP
```

### 1.3 Install Docker

```bash
# Update system
apt update && apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Install Docker Compose
apt install docker-compose -y

# Verify installation
docker --version
docker-compose --version
```

### 1.4 Clone Repository

```bash
# Install git
apt install git -y

# Clone your repository
git clone https://github.com/YOUR_USERNAME/surge.git
cd surge/backend
```

### 1.5 Configure Environment

```bash
# Create .env file
cp .env.example .env

# Edit configuration
nano .env
```

Set these values:
```env
DATABASE_URL=postgresql://surge:CHANGE_THIS_PASSWORD@postgres:5432/surge_db
OPENAI_API_KEY=sk-your-openai-api-key-here
ALLOWED_ORIGINS=https://your-frontend.vercel.app
DEBUG=false
SECRET_KEY=generate-a-random-secret-key-here
```

Generate secret key:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 1.6 Deploy Backend

```bash
# Start services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend

# Verify API is running
curl http://localhost:8000/health
```

### 1.7 Configure Firewall

```bash
# Allow HTTP/HTTPS and WebSocket
ufw allow 22/tcp   # SSH
ufw allow 80/tcp   # HTTP
ufw allow 443/tcp  # HTTPS
ufw allow 8000/tcp # Backend API
ufw enable
```

### 1.8 Setup Reverse Proxy (Nginx) - Optional

For production, use Nginx:

```bash
# Install Nginx
apt install nginx -y

# Create config
nano /etc/nginx/sites-available/surge
```

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```bash
# Enable site
ln -s /etc/nginx/sites-available/surge /etc/nginx/sites-enabled/
systemctl restart nginx
```

### 1.9 SSL Certificate (Optional but Recommended)

```bash
# Install Certbot
apt install certbot python3-certbot-nginx -y

# Get certificate
certbot --nginx -d your-domain.com

# Auto-renewal is configured automatically
```

**Backend URL:** `https://your-domain.com` or `http://YOUR_VULTR_IP:8000`

---

## Part 2: Frontend Deployment (Vercel)

### 2.1 Push to GitHub

```bash
cd surge
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/surge.git
git push -u origin main
```

### 2.2 Deploy to Vercel

**Option A: Vercel Dashboard**

1. Go to [vercel.com](https://vercel.com)
2. Click "New Project"
3. Import your GitHub repository
4. Select `frontend` as root directory
5. Configure:
   - Framework Preset: Next.js
   - Root Directory: `frontend`
6. Add Environment Variables:
   ```
   NEXT_PUBLIC_BACKEND_URL=https://your-vultr-backend.com
   NEXT_PUBLIC_WS_URL=wss://your-vultr-backend.com
   ```
7. Click "Deploy"

**Option B: Vercel CLI**

```bash
cd frontend

# Install Vercel CLI
npm install -g vercel

# Login
vercel login

# Deploy
vercel

# Set environment variables
vercel env add NEXT_PUBLIC_BACKEND_URL
vercel env add NEXT_PUBLIC_WS_URL

# Deploy to production
vercel --prod
```

### 2.3 Configure Custom Domain (Optional)

1. Go to Vercel project settings
2. Navigate to "Domains"
3. Add your custom domain
4. Update DNS records as instructed

**Frontend URL:** `https://your-project.vercel.app`

---

## Part 3: Robot Simulation

### 3.1 Local Setup

```bash
cd simulation

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure
cp .env.example .env
nano .env
```

Set:
```env
BACKEND_URL=wss://your-vultr-backend.com
BACKEND_API_URL=https://your-vultr-backend.com
OPENAI_API_KEY=sk-your-openai-key
```

### 3.2 Create Simulation Run

```bash
# Create run via API
RUN_ID=$(curl -s -X POST https://your-backend.com/api/runs \
  -H "Content-Type: application/json" \
  -d '{"robot_id": "robot_001"}' | jq -r '.id')

echo $RUN_ID
```

### 3.3 Start Robot

```bash
# With AI
python robot/agent.py $RUN_ID

# Without AI (rule-based)
python robot/agent.py $RUN_ID --no-ai
```

---

## Part 4: Testing the Complete System

### 4.1 Verify Backend

```bash
# Health check
curl https://your-backend.com/health

# Check API docs
open https://your-backend.com/docs
```

### 4.2 Verify Frontend

1. Open `https://your-frontend.vercel.app`
2. Check connection status (green dot)
3. Click "New Run" button
4. Verify run appears in dashboard

### 4.3 Test Robot Connection

1. Start robot simulation
2. Watch logs for "Connected to backend"
3. Dashboard should show telemetry updates
4. Click stress injection buttons
5. Observe robot behavior changes

### 4.4 Test Stress Injection

```bash
# Via API
curl -X POST https://your-backend.com/api/stress/inject \
  -H "Content-Type: application/json" \
  -d '{
    "run_id": "YOUR_RUN_ID",
    "stress_type": "sensor_noise",
    "severity": "high"
  }'

# Via Dashboard
# Click "Sensor Noise" button
```

---

## Part 5: Monitoring & Maintenance

### 5.1 Monitor Backend

```bash
# SSH into Vultr
ssh root@YOUR_VULTR_IP

# Check containers
docker-compose ps

# View logs
docker-compose logs -f backend
docker-compose logs -f postgres

# Check database
docker-compose exec postgres psql -U surge -d surge_db
```

### 5.2 Monitor Frontend

- Vercel Dashboard: Auto-monitoring
- Analytics: Built-in Vercel Analytics
- Logs: Available in Vercel dashboard

### 5.3 Update Deployment

**Backend:**
```bash
# SSH into server
cd surge/backend
git pull
docker-compose down
docker-compose up -d --build
```

**Frontend:**
```bash
git push origin main
# Vercel auto-deploys
```

### 5.4 Backup Database

```bash
# Create backup
docker-compose exec postgres pg_dump -U surge surge_db > backup.sql

# Restore backup
docker-compose exec -T postgres psql -U surge surge_db < backup.sql
```

---

## Part 6: Troubleshooting

### Backend Issues

**Container won't start:**
```bash
docker-compose logs backend
# Check for port conflicts or missing env vars
```

**Database connection errors:**
```bash
docker-compose exec postgres psql -U surge -d surge_db
# Verify database is accessible
```

**WebSocket not working:**
```bash
# Check CORS settings in .env
# Verify firewall allows port 8000
ufw status
```

### Frontend Issues

**"Disconnected" status:**
- Check backend is running
- Verify WebSocket URL is correct (wss:// for HTTPS)
- Check CORS configuration

**API errors:**
- Open browser console
- Check Network tab
- Verify API URL matches backend

### Robot Issues

**Cannot connect:**
- Check backend URL in `.env`
- Verify run ID exists
- Check WebSocket is accessible

**No telemetry:**
- Check robot logs
- Verify run is active
- Check WebSocket connection

---

## Quick Commands Cheat Sheet

```bash
# Backend
docker-compose up -d              # Start backend
docker-compose down               # Stop backend
docker-compose logs -f backend    # View logs
docker-compose restart backend    # Restart

# Frontend
vercel                           # Deploy to preview
vercel --prod                    # Deploy to production
vercel logs                      # View logs

# Robot
python robot/agent.py RUN_ID     # Start robot
```

---

## Security Checklist

- [ ] Change default database password
- [ ] Generate strong SECRET_KEY
- [ ] Enable firewall on Vultr
- [ ] Setup SSL certificate
- [ ] Restrict CORS to your frontend domain
- [ ] Keep OpenAI API key secure
- [ ] Regular security updates
- [ ] Backup database regularly

---

## Cost Estimate

- **Vultr VM:** $12-24/month
- **Vercel:** Free (Hobby plan)
- **OpenAI API:** ~$1-5/month (depending on usage)

**Total:** ~$13-30/month

---

## Support

- Backend Logs: `docker-compose logs -f`
- Frontend Logs: Vercel dashboard
- Robot Logs: Console output
- API Docs: `https://your-backend.com/docs`
