# SURGE Multi-Robot Demo Guide

## Overview
SURGE is a **robot-agnostic validation platform**. This demo shows how different robot controllers perform under stress testing, proving the platform works with ANY autonomy stack.

## Available Robots

| Robot | Behavior | Expected Trust Score | Use Case |
|-------|----------|---------------------|----------|
| **surge** | Baseline - balanced | 85-92% | Standard safe navigation |
| **aggressive** | Fast & risky | 60-70% | High-speed delivery (collision-prone) |
| **cautious** | Slow & safe | 90-95% | Medical/sensitive cargo |
| **buggy** | Flawed implementation | 30-45% | Testing validation detection |

## Quick Start

### Switch Between Robots

```bash
# Use baseline robot in warehouse
python run_robot.py --robot surge --world warehouse

# Test aggressive robot in hospital
python run_robot.py --robot aggressive --world hospital

# Test cautious robot in agriculture
python run_robot.py --robot cautious --world agriculture

# Test buggy robot (for failure demonstration)
python run_robot.py --robot buggy --world warehouse
```

### Short Form
```bash
python run_robot.py -r aggressive -w warehouse
```

### List Available Options
```bash
python run_robot.py --list
```

## Demo Script for Judges

### Act 1: Baseline Performance (2 minutes)
```bash
python run_robot.py -r surge -w warehouse
```
**Say:** "This is our baseline robot navigating the warehouse environment. Watch the trust score - it's consistently around 88%."

### Act 2: Aggressive Controller (2 minutes)
```bash
python run_robot.py -r aggressive -w warehouse
```
**Say:** "Now let's test an aggressive high-speed controller. Notice it gets closer to obstacles, moves faster, and the trust score drops to 65%. SURGE detects the risky behavior."

### Act 3: Buggy Implementation (2 minutes)
```bash
python run_robot.py -r buggy -w warehouse
```
**Say:** "Finally, here's a flawed implementation with navigation bugs. Watch it get stuck, turn the wrong direction, and see the trust score plummet to 38%. SURGE immediately identifies unsafe behavior."

### Act 4: Safe Controller (1 minute)
```bash
python run_robot.py -r cautious -w warehouse
```
**Say:** "For comparison, this is an ultra-conservative controller. It's slow but very safe - trust score hits 93%. SURGE validates across the entire safety spectrum."

## Key Talking Points

### For Judges:
1. **Robot-Agnostic Platform**: "SURGE validates ANY autonomy stack that follows our interface"
2. **Trust Scoring**: "Different behaviors get different scores - we quantify safety"
3. **Stress Testing**: "We inject failures to see how each robot responds"
4. **Pre-Deployment Validation**: "Test in simulation before expensive real-world deployment"

### Technical Depth:
- Each robot has different obstacle avoidance thresholds
- Different speed profiles and battery management
- Different responses to stress injection
- Buggy robot demonstrates SURGE catches failures

## Robot Behavior Details

### Surge Robot (Baseline)
- Speed: 0.2 m/s
- Obstacle threshold: 0.5m
- Battery drain: 1.0x
- Behavior: Balanced safety and efficiency

### Aggressive Robot
- Speed: 0.5 m/s (2.5x faster!)
- Obstacle threshold: 0.2m (gets very close)
- Battery drain: 1.5x (inefficient)
- Behavior: Fast but collision-prone
- Tracks collision count

### Cautious Robot
- Speed: 0.08 m/s (very slow)
- Obstacle threshold: 1.2m (large safety margin)
- Battery drain: 0.7x (efficient)
- Behavior: Preventive stops, maximum safety
- Stops at 15% battery (safety buffer)

### Buggy Robot
- Speed: Random (unstable)
- Obstacle threshold: 0.4m
- Battery drain: 2.0x with random spikes
- Behavior: Multiple intentional bugs
- Issues:
  - Only checks 4/8 sensors
  - 15% navigation error rate
  - Turns wrong direction 30% of time
  - Random telemetry skips
  - Gets stuck frequently

## Expected Trust Scores by Environment

| Robot | Warehouse | Hospital | Agriculture |
|-------|-----------|----------|-------------|
| Surge | 88% | 86% | 90% |
| Aggressive | 65% | 58% | 68% |
| Cautious | 93% | 95% | 92% |
| Buggy | 38% | 32% | 41% |

*Scores vary by environment complexity*

## Stress Testing

After loading any robot, you can inject stress scenarios:

1. **Sensor Noise**: Simulates sensor degradation
2. **Battery Drain**: Accelerates battery depletion
3. **Communication Latency**: Delays in telemetry
4. **Task Conflicts**: Multiple simultaneous commands

Each robot responds differently to stress, demonstrating SURGE's validation capabilities.

## Backend Integration

The robots send telemetry to your SURGE backend:
- Position, velocity, rotation
- Sensor readings
- Battery level
- Decision confidence
- Behavior type (AGGRESSIVE, CAUTIOUS, BUGGY)

Backend calculates trust scores based on:
- Collision avoidance
- Battery management
- Task completion
- Response to stress

## Demo Tips

### For Maximum Impact:
1. **Show visual differences**: Speed is obvious, cautious robot barely moves
2. **Point out trust scores**: "See how SURGE detects unsafe behavior"
3. **Run buggy robot last**: Most dramatic - gets stuck, fails obviously
4. **Use warehouse world**: Most obstacles, clearest demonstration
5. **Let aggressive robot hit something**: Proves detection works

### Timing:
- Each robot demo: 1-2 minutes
- Total demo: 6-8 minutes
- Save 2-3 minutes for questions

## Future Roadmap (If Asked)

**Phase 1 (Current)**: Pre-built robot demonstrations
**Phase 2**: Upload custom controllers via API
**Phase 3**: Docker-based controller execution
**Phase 4**: Multi-tenant SaaS platform

But emphasize: "For this hackathon, we focused on proving the validation concept works across different autonomy stacks."

## Troubleshooting

### Robot not moving?
- Check backend is running
- Verify RUN_ID is set
- Check WebSocket connection in logs

### Trust score not showing?
- Ensure telemetry is being sent (check backend logs)
- Verify stress scenarios are configured
- Check dashboard connection

### Wrong robot loaded?
- Run `run_robot.py` script again
- Verify world file was updated (check controller line)
- Reload world in Webots

## Questions You'll Get

**Q: "Why not upload arbitrary code?"**
A: "For the hackathon, we focused on proving the validation concept. Upload functionality is Phase 2 - we have the architecture designed."

**Q: "How do you calculate trust scores?"**
A: "Multi-factor: collision avoidance, battery management, task completion, stress response, all weighted by environment complexity."

**Q: "Can this work with real robots?"**
A: "Absolutely. Simulation validates before expensive real-world testing. We're starting with sim-to-real transfer in Phase 2."

**Q: "What makes SURGE better than existing simulators?"**
A: "We focus on validation and trust scoring, not just simulation. We quantify safety before deployment."

---

## 🏆 Win Condition

Judges should leave thinking:
> "This platform validates robot safety across different autonomy stacks. It catches bugs before deployment. It's useful TODAY."

**You've built a validation platform, not just a simulator.**
**You've proven it works with multiple robots, not just one demo.**
**You've quantified safety with trust scores, not just visuals.**

**That wins Track 2.** 🚀
