# 🧪 RAKSHAK Testing Checklist

Complete this checklist before your demo to ensure everything works perfectly.

---

## ✅ **PRE-DEMO TESTING CHECKLIST**

### **1. Backend Health Check** ⚙️

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 app/main.py
```

**Expected Output:**
```
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

**Verify:**
- [ ] Backend starts without errors
- [ ] Port 8000 is accessible
- [ ] No missing dependency errors

---

### **2. Frontend Health Check** 🎨

```bash
cd frontend
npm install
npm run dev
```

**Expected Output:**
```
  ▲ Next.js 14.x.x
  - Local:        http://localhost:3000

✓ Ready in Xms
```

**Verify:**
- [ ] Frontend starts without errors
- [ ] Port 3000 is accessible
- [ ] No compilation errors
- [ ] Dashboard loads in browser

---

### **3. Webots World Verification** 🌍

**Test Warehouse World:**
```bash
cd simulation
python3 run_robot.py -r surge -w warehouse
```

**Expected Output:**
```
===================================
🤖 Selected Robot: SURGE_ROBOT
===================================
Description: Baseline robot - balanced performance
Expected Trust Score: 85-92%
===================================

📝 Updating warehouse.wbt to use surge_robot...
✅ World file updated successfully!

🚀 Ready to launch Webots with warehouse.wbt
```

**Verify:**
- [ ] Script runs without errors
- [ ] World file is updated (check `simulation/webots_world/worlds/warehouse.wbt`)
- [ ] Controller line says: `controller "surge_robot"`

**Repeat for other worlds:**
- [ ] Hospital world: `python3 run_robot.py -r surge -w hospital`
- [ ] Agriculture world: `python3 run_robot.py -r surge -w agriculture`

---

### **4. Multi-Robot Controller Test** 🤖

**Test each robot controller:**

```bash
# Test Baseline
python3 run_robot.py -r surge -w warehouse

# Test Aggressive
python3 run_robot.py -r aggressive -w warehouse

# Test Cautious
python3 run_robot.py -r cautious -w warehouse

# Test Buggy
python3 run_robot.py -r buggy -w warehouse
```

**Verify for each robot:**
- [ ] Script runs without errors
- [ ] World file is updated with correct controller name
- [ ] Expected trust score is displayed

**List available robots:**
```bash
python3 run_robot.py --list
```

**Expected Output:**
```
🤖 Available Robots:
  surge       - Baseline robot - balanced performance (Trust: 85-92%)
  aggressive  - Fast & risky - minimal safety margins (Trust: 60-70%)
  cautious    - Slow & safe - maximum safety margins (Trust: 90-95%)
  buggy       - Flawed implementation - multiple bugs (Trust: 30-45%)

🌍 Available Worlds:
  warehouse
  hospital
  agriculture
```

---

### **5. Full Integration Test** 🚀

**Step 1: Start Backend**
```bash
cd backend
source venv/bin/activate
python3 app/main.py
```

**Step 2: Start Frontend (new terminal)**
```bash
cd frontend
npm run dev
```

**Step 3: Open Dashboard**
- Navigate to: http://localhost:3000
- Click "NEW RUN" button
- Verify you see a new run created

**Step 4: Configure Robot**
```bash
cd simulation
python3 run_robot.py -r surge -w warehouse
```

**Step 5: Launch Webots**
1. Open Webots application
2. File → Open World
3. Navigate to: `simulation/webots_world/worlds/warehouse.wbt`
4. Click "Play" button in Webots

**Step 6: Verify Integration**
- [ ] Robot appears in Webots simulation
- [ ] Robot moves in warehouse
- [ ] Dashboard shows "ONLINE" status (green dot)
- [ ] Telemetry updates in real-time:
  - [ ] Position updates
  - [ ] Battery decreases
  - [ ] Trust Score appears
  - [ ] Robot visualization shows movement

**Step 7: Test Stress Injection**
- [ ] Click "SENSOR NOISE" button
- [ ] Verify active stress indicator appears
- [ ] Verify trust score decreases
- [ ] Check event log for stress events

---

### **6. Multi-Robot Comparison Test** 🏎️

**Verify the comparison dashboard appears:**
- [ ] Navigate to dashboard
- [ ] See "MULTI-ROBOT TRUST COMPARISON" section
- [ ] See all 4 robot cards (SURGE, AGGRESSIVE, CAUTIOUS, BUGGY)
- [ ] Each card shows:
  - [ ] Icon (🤖🏎️🐌🐛)
  - [ ] Trust score
  - [ ] Behavior label
  - [ ] Characteristics list
- [ ] Summary statistics at bottom (highest/lowest/range)

**Test active robot highlighting:**
1. Run baseline robot in Webots
2. Verify SURGE card has pulsing border and "ACTIVE NOW" label
3. Switch to aggressive robot: `python3 run_robot.py -r aggressive -w warehouse`
4. Reload Webots world
5. Verify AGGRESSIVE card is now highlighted

---

### **7. Stress Testing Verification** ⚡

**Test each stress type:**

1. **Sensor Noise:**
   - [ ] Click "SENSOR NOISE" button
   - [ ] Verify "SENSOR NOISE" badge appears in sidebar
   - [ ] Verify "LIVE STRESS IMPACT" panel appears
   - [ ] Check robot behavior becomes erratic

2. **Battery Drain:**
   - [ ] Click "BATTERY DRAIN" button
   - [ ] Verify battery decreases faster
   - [ ] Check battery drain multiplier shows in live stress panel

3. **Communication Latency:**
   - [ ] Click "COMM DELAY" button
   - [ ] Verify latency value shows in live stress panel

4. **Task Conflict:**
   - [ ] Click "TASK CONFLICT" button
   - [ ] Verify robot stops or shows emergency behavior

---

### **8. Report Generation Test** 📊

1. Complete a simulation run (let robot run for 2-3 minutes)
2. Click "COMPLETE RUN" button
3. Select AI provider (OpenAI or Gemini)
4. Click "GENERATE REPORT"
5. Verify report appears with:
   - [ ] Executive Summary
   - [ ] Deployment Status (ready/needs_improvement/not_ready)
   - [ ] Strengths list
   - [ ] Weaknesses list
   - [ ] Improvement recommendations
   - [ ] Edge cases tested

**Note:** Report generation requires API keys:
- OpenAI: `OPENAI_API_KEY` in `.env`
- Gemini: `GEMINI_API_KEY` in `.env`

---

### **9. Browser Compatibility Test** 🌐

Test dashboard in multiple browsers:
- [ ] Chrome/Chromium
- [ ] Firefox
- [ ] Safari (if on Mac)

Verify:
- [ ] Dashboard loads
- [ ] WebSocket connects (green "ONLINE" indicator)
- [ ] Real-time updates work
- [ ] Animations work smoothly

---

### **10. Performance Test** ⚡

**Monitor system resources:**
- [ ] Backend CPU usage < 50%
- [ ] Frontend responsive (no lag)
- [ ] Webots simulation runs smoothly (30+ FPS)
- [ ] WebSocket latency < 100ms

**Test with rapid actions:**
1. Click multiple stress buttons quickly
2. Switch between robots rapidly
3. Generate multiple reports
4. Verify no crashes or freezes

---

## 🐛 **COMMON ISSUES & FIXES**

### **Issue: Backend won't start**
```bash
# Check if port 8000 is already in use
lsof -i :8000
# Kill the process if needed
kill -9 <PID>
```

### **Issue: Frontend shows "OFFLINE"**
- Check backend is running on port 8000
- Check WebSocket URL in frontend code
- Open browser console for errors

### **Issue: Robot doesn't move in Webots**
- Check controller is assigned in world file
- Verify RUN_ID is passed to controller
- Check Webots console for errors

### **Issue: Trust Score not updating**
- Check backend scoring algorithm is running
- Verify telemetry is being sent (check backend logs)
- Check WebSocket connection

### **Issue: Multi-robot comparison not showing**
- Clear browser cache
- Check React component is imported in page.tsx
- Open browser console for errors

---

## ✅ **FINAL PRE-DEMO CHECKLIST**

Before your demo, verify:
- [ ] All 4 robots tested and working
- [ ] All 3 worlds load in Webots
- [ ] Dashboard loads and connects
- [ ] Trust Score updates in real-time
- [ ] Multi-robot comparison displays correctly
- [ ] Stress injection works
- [ ] Report generation works
- [ ] No console errors in browser
- [ ] No errors in backend logs
- [ ] Demo script practiced 3+ times

---

## 🎬 **DEMO DAY CHECKLIST**

**30 minutes before demo:**
- [ ] Start backend server
- [ ] Start frontend server
- [ ] Test WebSocket connection
- [ ] Load warehouse world in Webots
- [ ] Test one complete run (baseline robot)
- [ ] Verify dashboard shows data
- [ ] Close all unnecessary applications
- [ ] Disable notifications/distractions

**During demo:**
- [ ] Have backup video recording ready (if live demo fails)
- [ ] Have screenshots ready
- [ ] Have pitch script visible
- [ ] Have run_robot.py commands ready to copy-paste

---

## 📹 **BACKUP PLAN**

**Record a backup demo video:**
```bash
# Record each robot in action
# 1. Baseline robot (2 min)
# 2. Aggressive robot (2 min)
# 3. Buggy robot (2 min)
# 4. Cautious robot (2 min)
# 5. Full dashboard walkthrough (3 min)
```

**Take screenshots:**
- [ ] Multi-robot comparison dashboard
- [ ] Trust score display
- [ ] Live stress impact panel
- [ ] Event log with critical failures
- [ ] AI-generated report
- [ ] All 3 simulation worlds

---

## 🚀 **YOU'RE READY WHEN:**

✅ Backend starts reliably
✅ Frontend displays correctly
✅ All 4 robots switch correctly
✅ Webots simulation runs smoothly
✅ Trust Score updates in real-time
✅ Multi-robot comparison works
✅ Stress injection changes scores
✅ Reports generate successfully
✅ Demo script practiced 5+ times
✅ Backup video recorded
✅ Screenshots taken

**NOW GO WIN TRACK 2! 🏆**
