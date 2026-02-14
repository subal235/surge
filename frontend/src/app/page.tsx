'use client';

import { useState, useEffect, useCallback } from 'react';
import {
  Activity, AlertTriangle, CheckCircle, FileText,
  Play, Square, Wifi, WifiOff, Shield, Zap,
  Battery, Eye, MapPin, Cpu, ArrowRight, Rocket,
  EyeOff, Settings, Bell, Download, RefreshCw, Calendar, Monitor, Flame
} from 'lucide-react';
import { AreaChart, Area, ResponsiveContainer } from 'recharts';
import { useWebSocket, WSMessage } from '@/lib/useWebSocket';
import { fetchRuns, createRun, completeRun, generateReport, startWebotsStream, stopWebotsStream } from '@/lib/api';
import { RobotVisualization } from '@/components/RobotVisualization';
import { RobotComparison } from '@/components/RobotComparison';
import { ChaosScenarios } from '@/components/ChaosScenarios';
import { Navigation } from '@/components/Navigation';
import { CameraStream } from '@/components/CameraStream';
import { MissionLogs } from '@/components/MissionLogs';
import type { Run, Event, Score } from '@/types';

/* --- DATA --- */

const WORLDS = [
  { id: 'hospital', name: 'Hospital Delivery', size: { width: 28, height: 22 }, icon: '🏥' },
  { id: 'warehouse', name: 'Warehouse Logistics', size: { width: 28, height: 24 }, icon: '📦' },
  { id: 'agriculture', name: 'Agriculture Field', size: { width: 38, height: 32 }, icon: '🌾' },
  { id: 'flood_rescue', name: 'Flood Rescue SAR', size: { width: 50, height: 40 }, icon: '🌊' },
  { id: 'food_delivery', name: 'Food Delivery Urban', size: { width: 50, height: 40 }, icon: '🍕' },
  { id: 'pesticide_spray', name: 'Pesticide Spray Farm', size: { width: 80, height: 70 }, icon: '🚁' },
  { id: 'llm_realistic_warehouse', name: 'LLM Warehouse', size: { width: 30, height: 25 }, icon: '🤖' },
];

const ROBOTS = [
  { id: 'surge_robot', name: 'RAKSHAK (Baseline)', icon: '🤖' },
  { id: 'aggressive_robot', name: 'Aggressive', icon: '🏎' },
  { id: 'cautious_robot', name: 'Cautious', icon: '🐌' },
  { id: 'buggy_robot', name: 'Buggy', icon: '🐛' },
  { id: 'flood_drone', name: 'Flood Rescue Drone', icon: '🚁' },
  { id: 'food_delivery_drone', name: 'Food Delivery Drone', icon: '🍕' },
  { id: 'pesticide_drone', name: 'Pesticide Drone', icon: '🌾' },
  { id: 'llm_robot', name: 'LLM AI Robot', icon: '✨' },
];

const WORLD_OBSTACLES: Record<string, { type: string; position: { x: number; y: number }; size: { width: number; height: number }; color: string }[]> = {
  hospital: [
    { type: 'wall', position: { x: -5, y: 0 }, size: { width: 0.5, height: 8 }, color: '#64748b' },
    { type: 'wall', position: { x: 5, y: 0 }, size: { width: 0.5, height: 8 }, color: '#64748b' },
    { type: 'room', position: { x: -8, y: -5 }, size: { width: 4, height: 3 }, color: '#475569' },
    { type: 'room', position: { x: 8, y: -5 }, size: { width: 4, height: 3 }, color: '#475569' },
    { type: 'room', position: { x: -8, y: 5 }, size: { width: 4, height: 3 }, color: '#475569' },
    { type: 'desk', position: { x: 0, y: -8 }, size: { width: 3, height: 1.5 }, color: '#92400e' },
  ],
  warehouse: [],
  agriculture: [],
  flood_rescue: [],
  food_delivery: [],
  pesticide_spray: [],
  llm_realistic_warehouse: [],
};

export default function Home() {
  // State
  const [runs, setRuns] = useState<Run[]>([]);
  const [selectedRun, setSelectedRun] = useState<string | null>(null);
  const [selectedWorld, setSelectedWorld] = useState<string>('hospital');
  const [selectedRobot, setSelectedRobot] = useState<string>('surge_robot');
  const [trustHistory, setTrustHistory] = useState<{ time: number; score: number }[]>([]);
  const [telemetry, setTelemetry] = useState<any>(null);
  const [events, setEvents] = useState<Event[]>([]);
  const [score, setScore] = useState<Score | null>(null);
  const [logs, setLogs] = useState<Array<{message: string, level: string, timestamp: string}>>([]);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null);
  const [report, setReport] = useState<any | null>(null);
  const [llmProvider, setLlmProvider] = useState<'openai' | 'gemini'>('gemini');
  const [generatingReport, setGeneratingReport] = useState(false);
  const [activeChaosScenarios, setActiveChaosScenarios] = useState<string[]>([]);
  const [creating, setCreating] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [activeSection, setActiveSection] = useState<string>('overview');
  const [webotsStreaming, setWebotsStreaming] = useState(false);
  const [startingWebots, setStartingWebots] = useState(false);

  /* WebSocket */
  const handleWebSocketMessage = useCallback((message: WSMessage) => {
    if (selectedRun && message.run_id === selectedRun) {
      switch (message.type) {
        case 'telemetry':
          setTelemetry(message.payload);
          break;
        case 'event':
          setEvents(prev => [message.payload, ...prev].slice(0, 20));
          break;
        case 'log':
          setLogs(prev => [...prev, message.payload].slice(-200)); // Keep last 200 logs
          break;
        case 'score':
          setScore(message.payload);
          setTrustHistory(prev => [...prev, {
            time: Date.now(),
            score: message.payload.overall_score
          }].slice(-60));
          break;
      }
    }
  }, [selectedRun]);

  const { connected } = useWebSocket(handleWebSocketMessage);

  /* Data loaders */
  useEffect(() => { loadRuns(); }, []);

  async function loadRuns() {
    try {
      const data = await fetchRuns();
      setRuns(data);
      if (data.length > 0 && !selectedRun) setSelectedRun(data[0].id);
    } catch (e) { console.error('Failed to load runs:', e); }
    finally { setLoading(false); }
  }

  async function handleCreateRun() {
    setCreating(true);
    try {
      const newRun = await createRun(selectedRobot);
      setRuns([newRun, ...runs]);
      setSelectedRun(newRun.id);
      setTrustHistory([]);
      setEvents([]);
      setTelemetry(null);
      setScore(null);
      setLogs([]);
      showToast('New run created successfully!', 'success');
    } catch (e) {
      console.error('Failed to create run:', e);
      showToast('Failed to create run', 'error');
    } finally { setCreating(false); }
  }

  async function handleCompleteRun() {
    if (!selectedRun) return;
    setCompleting(true);
    try {
      await completeRun(selectedRun);
      const updatedRuns = await fetchRuns();
      setRuns(updatedRuns);
      showToast('Run completed successfully!', 'success');
    } catch (e) {
      console.error('Failed to complete run:', e);
      showToast('Failed to complete run', 'error');
    } finally { setCompleting(false); }
  }

  async function handleStartWebots() {
    if (!selectedRun) return;
    setStartingWebots(true);
    try {
      const response = await startWebotsStream(selectedRun);
      setWebotsStreaming(true);
      showToast('Webots 3D viewer starting (~10 sec)...', 'success');

      // Open VNC 3D viewer in new tab - wait for container to initialize
      setTimeout(() => {
        window.open('http://localhost:6080/vnc.html', '_blank', 'width=1400,height=900');
        showToast('3D viewer opened - click Connect in VNC window', 'info');
      }, 3000);
    } catch (e) {
      console.error('Failed to start Webots:', e);
      showToast('Failed to start Webots stream', 'error');
    } finally {
      setStartingWebots(false);
    }
  }

  async function handleStopWebots() {
    if (!selectedRun) return;
    try {
      await stopWebotsStream(selectedRun);
      setWebotsStreaming(false);
      showToast('Webots stream stopped', 'success');
    } catch (e) {
      console.error('Failed to stop Webots:', e);
      showToast('Failed to stop Webots stream', 'error');
    }
  }

  async function handleGenerateReport() {
    if (!selectedRun) return;
    setGeneratingReport(true);
    try {
      const reportData = await generateReport(selectedRun, llmProvider);
      setReport(reportData);
      showToast('Report generated successfully!', 'success');
    } catch (e) {
      console.error('Failed to generate report:', e);
      showToast('Failed to generate report', 'error');
    } finally { setGeneratingReport(false); }
  }

  function handleChaosScenarioInjected(scenarioId: string, scenarioName: string) {
    setActiveChaosScenarios(prev => [...prev, scenarioId]);
    showToast(`${scenarioName} chaos injected!`, 'success');
    setTimeout(() => setActiveChaosScenarios(prev => prev.filter(s => s !== scenarioId)), 60000);
  }

  function showToast(message: string, type: 'success' | 'error' | 'info') {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3000);
  }

  const currentRun = runs.find(r => r.id === selectedRun);
  const trustScore = score?.overall_score ?? 0;
  const worldData = WORLDS.find(w => w.id === selectedWorld);
  const robotData = ROBOTS.find(r => r.id === selectedRobot);

  // Transform trust history for chart
  const chartData = trustHistory.map((item, idx) => ({
    time: `${idx}s`,
    value: item.score
  }));

  return (
    <div className="min-h-screen bg-[#070b14] text-slate-200">
      {/* Toast Overlay */}
      {toast && (
        <div className={`fixed top-8 right-8 z-[100] px-6 py-4 rounded-2xl shadow-2xl animate-in fade-in slide-in-from-top-4 border backdrop-blur-xl ${
          toast.type === 'success'
            ? 'bg-green-500/10 border-green-500/20 text-green-400'
            : toast.type === 'info'
            ? 'bg-blue-500/10 border-blue-500/20 text-blue-400'
            : 'bg-red-500/10 border-red-500/20 text-red-400'
          }`}>
          <div className="flex items-center gap-3 text-xs font-black tracking-widest uppercase font-display">
            {toast.type === 'success' ? <CheckCircle className="w-5 h-5" /> : toast.type === 'info' ? <Activity className="w-5 h-5" /> : <AlertTriangle className="w-5 h-5" />}
            {toast.message}
          </div>
        </div>
      )}

      {/* Premium Navigation */}
      <Navigation activeSection={activeSection} onSectionChange={setActiveSection} />

      {/* Main Container */}
      <div className="pl-20 min-h-screen flex flex-col">
        {/* Header */}
        <header className="h-16 flex items-center justify-between px-10 border-b border-white/[0.03] bg-[rgba(7,11,20,0.8)] backdrop-blur-md sticky top-0 z-40">
          <div className="flex items-center gap-8">
            <span className="text-[11px] font-black tracking-[0.4em] text-white/90 font-display">MISSION CONTROL</span>
            <div className="h-5 w-px bg-white/5" />
            <div className="flex items-center gap-3">
              <div className={`w-2.5 h-2.5 rounded-full animate-pulse ${connected ? 'bg-green-500 shadow-[0_0_12px_rgba(34,197,94,0.6)]' : 'bg-red-500 shadow-[0_0_12px_rgba(239,68,68,0.6)]'}`} />
              <span className={`text-[11px] font-black tracking-widest uppercase ${connected ? 'text-green-500/80' : 'text-red-500/80'}`}>
                {connected ? 'WebSocket: Connected' : 'WebSocket: Disconnected'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <button
              onClick={() => loadRuns()}
              className="p-2 hover:bg-white/5 rounded-lg transition-colors"
              title="Refresh runs">
              <RefreshCw className="w-4 h-4 text-slate-400" />
            </button>
            <div className="flex items-center gap-2 bg-white/[0.03] px-3 py-1.5 rounded-xl border border-white/5">
              <Bell className="w-3.5 h-3.5 text-slate-500" />
              <span className="text-[11px] font-black text-slate-300">{events.length}</span>
            </div>
          </div>
        </header>

        {/* Dashboard Content */}
        <main className="flex-1 overflow-y-auto custom-scrollbar p-8 space-y-8">
          {/* Section Title */}
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-black text-white tracking-widest font-display uppercase">
                {activeSection === 'overview' && 'Mission Control'}
                {activeSection === 'trust' && 'Trust Analysis'}
                {activeSection === 'telemetry' && 'Live Telemetry'}
                {activeSection === 'monitoring' && 'System Monitoring'}
                {activeSection === 'chaos' && 'Chaos Engineering'}
                {activeSection === 'events' && 'Events & Alerts'}
                {activeSection === 'analytics' && 'Analytics Dashboard'}
              </h1>
              <p className="text-[10px] text-slate-600 font-bold uppercase tracking-[0.2em] mt-1">
                {activeSection === 'overview' && 'Real-time robot operations command center'}
                {activeSection === 'trust' && 'Multi-robot trust scoring and reliability metrics'}
                {activeSection === 'telemetry' && 'Live sensor data and position tracking'}
                {activeSection === 'monitoring' && 'System health and performance monitoring'}
                {activeSection === 'chaos' && 'Stress testing and fault injection'}
                {activeSection === 'events' && 'Critical event logs and notifications'}
                {activeSection === 'analytics' && 'Performance insights and fleet comparison'}
              </p>
            </div>
          </div>
          {/* Run Controls */}
          <div className="grid grid-cols-12 gap-6">
            {/* Robot Selection */}
            <div className="col-span-3 glass rounded-[20px] p-5 border-white/[0.02]">
              <p className="text-[10px] text-slate-600 font-black tracking-[0.2em] uppercase mb-3 font-display">Select Robot</p>
              <select
                value={selectedRobot}
                onChange={(e) => setSelectedRobot(e.target.value)}
                className="glass-input w-full px-3 py-2 text-sm font-bold">
                {ROBOTS.map(robot => (
                  <option key={robot.id} value={robot.id}>{robot.icon} {robot.name}</option>
                ))}
              </select>
            </div>

            {/* World Selection */}
            <div className="col-span-3 glass rounded-[20px] p-5 border-white/[0.02]">
              <p className="text-[10px] text-slate-600 font-black tracking-[0.2em] uppercase mb-3 font-display">Select World</p>
              <select
                value={selectedWorld}
                onChange={(e) => setSelectedWorld(e.target.value)}
                className="glass-input w-full px-3 py-2 text-sm font-bold">
                {WORLDS.map(world => (
                  <option key={world.id} value={world.id}>{world.icon} {world.name}</option>
                ))}
              </select>
            </div>

            {/* Run Selection */}
            <div className="col-span-3 glass rounded-[20px] p-5 border-white/[0.02]">
              <p className="text-[10px] text-slate-600 font-black tracking-[0.2em] uppercase mb-3 font-display">Active Run</p>
              <select
                value={selectedRun || ''}
                onChange={(e) => setSelectedRun(e.target.value || null)}
                className="glass-input w-full px-3 py-2 text-sm font-bold">
                <option value="">No run selected</option>
                {runs.map(run => (
                  <option key={run.id} value={run.id}>
                    Run #{run.id.slice(0, 8)} - {run.status}
                  </option>
                ))}
              </select>
            </div>

            {/* Actions */}
            <div className="col-span-3 glass rounded-[20px] p-5 border-white/[0.02] space-y-2">
              <div className="flex items-center gap-2">
                <button
                  onClick={handleCreateRun}
                  disabled={creating}
                  className="btn-primary flex-1 flex items-center justify-center gap-2">
                  <Play className="w-4 h-4" />
                  {creating ? 'Creating...' : 'New Run'}
                </button>
                <button
                  onClick={handleCompleteRun}
                  disabled={!selectedRun || completing}
                  className="btn-danger flex-1 flex items-center justify-center gap-2">
                  <Square className="w-4 h-4" />
                  {completing ? 'Stopping...' : 'Complete'}
                </button>
              </div>
              <button
                onClick={webotsStreaming ? handleStopWebots : handleStartWebots}
                disabled={!selectedRun || startingWebots}
                className={`w-full flex items-center justify-center gap-2 px-4 py-2 rounded-lg font-bold text-sm transition-all ${
                  webotsStreaming
                    ? 'bg-orange-500/10 text-orange-400 border border-orange-500/20 hover:bg-orange-500/20'
                    : 'bg-blue-500/10 text-blue-400 border border-blue-500/20 hover:bg-blue-500/20'
                } disabled:opacity-50 disabled:cursor-not-allowed`}>
                <Monitor className="w-4 h-4" />
                {startingWebots ? 'Starting...' : webotsStreaming ? '⏹ Stop Webots Stream' : '▶ Start Webots Stream'}
              </button>
            </div>
          </div>

          {/* OVERVIEW SECTION */}
          {activeSection === 'overview' && (
            <>
              {/* Main Dashboard Grid */}
              <div className="grid grid-cols-12 gap-8">
            {/* Left Column - Robot Visualization & Telemetry */}
            <div className="col-span-8 space-y-6">
              {/* Trust Score + Robot Viz */}
              <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                <div className="flex items-center justify-between mb-6">
                  <div>
                    <h2 className="text-2xl font-black text-white tracking-widest font-display uppercase">Live Mission Status</h2>
                    <p className="text-[10px] text-slate-600 font-bold uppercase tracking-[0.2em] mt-1">Real-time telemetry feed</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="flex flex-col items-end">
                      <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Trust Score</span>
                      <span className="text-4xl font-black font-display" style={{ color: trustScore >= 80 ? '#22c55e' : trustScore >= 60 ? '#f59e0b' : trustScore > 0 ? '#ef4444' : '#64748b' }}>
                        {score?.overall_score ? `${trustScore.toFixed(0)}%` : 'N/A'}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Robot Visualization */}
                {telemetry && worldData ? (
                  <RobotVisualization
                    telemetry={telemetry}
                    worldSize={worldData.size}
                    obstacles={WORLD_OBSTACLES[selectedWorld] || []}
                  />
                ) : (
                  <div className="h-[400px] flex items-center justify-center bg-white/[0.01] rounded-xl border border-white/[0.05]">
                    <div className="text-center">
                      <MapPin className="w-12 h-12 text-slate-700 mx-auto mb-3" />
                      <p className="text-slate-600 font-bold">No telemetry data</p>
                      <p className="text-sm text-slate-700 mt-1">Create a run and start simulation</p>
                    </div>
                  </div>
                )}
              </div>

              {/* Telemetry Stats */}
              <div className="grid grid-cols-4 gap-4">
                <div className="glass rounded-xl p-4 border-white/[0.02]">
                  <div className="flex items-center gap-2 mb-2">
                    <Battery className="w-4 h-4 text-green-500" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Battery</span>
                  </div>
                  <span className="text-2xl font-black text-white">{Number(telemetry?.sensors?.battery || 0).toFixed(1)}%</span>
                </div>
                <div className="glass rounded-xl p-4 border-white/[0.02]">
                  <div className="flex items-center gap-2 mb-2">
                    <Zap className="w-4 h-4 text-primary" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Speed</span>
                  </div>
                  <span className="text-2xl font-black text-white">{(() => {
                    const vel = telemetry?.velocity;
                    if (!vel) return '0.00';
                    const speed = Math.sqrt((vel.x || 0) ** 2 + (vel.y || 0) ** 2 + (vel.z || 0) ** 2);
                    return speed.toFixed(2);
                  })()} m/s</span>
                </div>
                <div className="glass rounded-xl p-4 border-white/[0.02]">
                  <div className="flex items-center gap-2 mb-2">
                    <MapPin className="w-4 h-4 text-cyan-500" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Position</span>
                  </div>
                  <span className="text-sm font-black text-white font-mono">
                    {Number(telemetry?.position?.x || 0).toFixed(1)}, {Number(telemetry?.position?.y || 0).toFixed(1)}
                  </span>
                </div>
                <div className="glass rounded-xl p-4 border-white/[0.02]">
                  <div className="flex items-center gap-2 mb-2">
                    <Activity className="w-4 h-4 text-yellow-500" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Status</span>
                  </div>
                  <span className="text-sm font-black text-white uppercase">{telemetry?.current_task || telemetry?.behavior || 'IDLE'}</span>
                </div>
              </div>

              {/* Camera Stream */}
              {telemetry && <CameraStream camera={telemetry?.sensors?.camera} />}

              {/* Mission Console Logs */}
              {selectedRun && <MissionLogs logs={logs} />}

              {/* Trust History Chart */}
              {chartData.length > 0 && (
                <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                  <h3 className="text-lg font-black text-white tracking-widest font-display uppercase mb-4">Trust Score History</h3>
                  <div className="h-[200px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={chartData}>
                        <defs>
                          <linearGradient id="trustGrad" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.4} />
                            <stop offset="100%" stopColor="#3b82f6" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <Area type="monotone" dataKey="value" stroke="#3b82f6" strokeWidth={3} fill="url(#trustGrad)" dot={false} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}

              {/* Events Feed */}
              <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-black text-white tracking-widest font-display uppercase">Event Log</h3>
                  <span className="px-3 py-1 rounded-lg bg-primary/10 text-primary text-[10px] font-black">{events.length} events</span>
                </div>
                <div className="space-y-2 max-h-[300px] overflow-y-auto custom-scrollbar">
                  {events.length > 0 ? events.map((event, idx) => (
                    <div key={idx} className="flex items-start gap-3 p-3 rounded-lg bg-white/[0.02] border border-white/[0.03] hover:bg-white/[0.04] transition-colors">
                      <div className={`w-2 h-2 rounded-full mt-1.5 ${event.severity === 'critical' ? 'bg-red-500' : event.severity === 'high' ? 'bg-orange-500' : event.severity === 'medium' ? 'bg-yellow-500' : 'bg-blue-500'}`} />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-bold text-white">{(event.event_type || 'UNKNOWN').replace(/_/g, ' ').toUpperCase()}</p>
                        <p className="text-xs text-slate-500 mt-0.5">{event.details?.message || JSON.stringify(event.details || {})}</p>
                        <span className="text-[10px] text-slate-700 font-mono">{new Date(event.timestamp).toLocaleString()}</span>
                      </div>
                    </div>
                  )) : (
                    <div className="text-center py-8 text-slate-600">
                      <Activity className="w-8 h-8 mx-auto mb-2 opacity-50" />
                      <p className="text-sm font-bold">No events yet</p>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Right Column - Chaos Scenarios */}
            <div className="col-span-4">
              <div className="glass rounded-[24px] p-6 border-white/[0.02] sticky top-24">
                <div className="flex items-center justify-between mb-6">
                  <h3 className="text-lg font-black text-white tracking-widest font-display uppercase">Chaos Engineering</h3>
                  <Zap className="w-5 h-5 text-orange-500" />
                </div>
                <ChaosScenarios runId={selectedRun} onScenarioInjected={handleChaosScenarioInjected} />
              </div>
            </div>
          </div>

              {/* AI Report Generation */}
          <div className="glass rounded-[24px] p-6 border-white/[0.02]">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h3 className="text-lg font-black text-white tracking-widest font-display uppercase">AI Report Generation</h3>
                <p className="text-[10px] text-slate-600 font-bold uppercase tracking-[0.2em] mt-1">Powered by Google Gemini</p>
              </div>
              <div className="flex items-center gap-3">
                <div className="glass-input px-4 py-2 text-sm font-bold text-primary">
                  🤖 Google Gemini
                </div>
                <button
                  onClick={handleGenerateReport}
                  disabled={!selectedRun || generatingReport}
                  className="btn-primary flex items-center gap-2">
                  <FileText className="w-4 h-4" />
                  {generatingReport ? 'Generating...' : 'Generate Report'}
                </button>
              </div>
            </div>
            {report && (
              <div className="bg-white/[0.02] rounded-xl p-6 border border-white/[0.05] space-y-4">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="text-sm font-black text-white uppercase tracking-widest">Executive Summary</h4>
                  <button
                    onClick={() => {
                      const printWindow = window.open('', '', 'width=800,height=600');
                      if (printWindow) {
                        printWindow.document.write(`
<!DOCTYPE html>
<html>
<head>
  <title>SURGE Report - ${selectedRun?.slice(0, 8)}</title>
  <style>
    @media print { @page { margin: 2cm; } }
    body { font-family: 'Arial', sans-serif; padding: 20px; line-height: 1.6; }
    h1 { color: #3b82f6; border-bottom: 3px solid #3b82f6; padding-bottom: 10px; }
    h2 { color: #1e40af; margin-top: 30px; border-bottom: 2px solid #ddd; padding-bottom: 5px; }
    .header { text-align: center; margin-bottom: 40px; }
    .score { font-size: 24px; font-weight: bold; color: #3b82f6; }
    .status { padding: 10px; background: #f0f9ff; border-left: 4px solid #3b82f6; margin: 10px 0; }
    ul { padding-left: 20px; }
    .footer { margin-top: 50px; padding-top: 20px; border-top: 2px solid #ddd; font-size: 12px; color: #666; }
    .recommendation { background: #f9fafb; padding: 15px; border-radius: 8px; margin: 10px 0; }
  </style>
</head>
<body>
  <div class="header">
    <h1>SURGE AUTONOMY PLATFORM</h1>
    <p><strong>Validation Report</strong></p>
    <p>Generated by Google Gemini AI | ${new Date().toLocaleString()}</p>
  </div>

  <h2>Executive Summary</h2>
  <p>${report.analysis?.executive_summary || `Mission completed with ${report.summary?.total_events || 0} events recorded.`}</p>

  <h2>Trust Score Breakdown</h2>
  <div class="score">Overall: ${report.summary?.trust_score?.toFixed(1) || 'N/A'}%</div>
  <ul>
    <li>Safety: ${report.trust_score_breakdown?.safety?.toFixed(1) || 'N/A'}%</li>
    <li>Recovery: ${report.trust_score_breakdown?.recovery?.toFixed(1) || 'N/A'}%</li>
    <li>Efficiency: ${report.trust_score_breakdown?.efficiency?.toFixed(1) || 'N/A'}%</li>
    <li>Communication: ${report.trust_score_breakdown?.communication?.toFixed(1) || 'N/A'}%</li>
  </ul>

  <h2>Deployment Readiness</h2>
  <div class="status">
    <strong>Status:</strong> ${report.analysis?.deployment_readiness?.replace('_', ' ').toUpperCase() || 'N/A'}
    <p><strong>Recommendation:</strong> ${report.analysis?.deployment_recommendation || report.trust_score_breakdown?.recommendation || 'No recommendation'}</p>
  </div>

  ${report.analysis?.strengths?.length ? `
  <h2>Strengths</h2>
  <ul>${report.analysis.strengths.map((s: string) => `<li>${s}</li>`).join('')}</ul>
  ` : ''}

  ${report.analysis?.weaknesses?.length ? `
  <h2>Weaknesses</h2>
  <ul>${report.analysis.weaknesses.map((w: string) => `<li>${w}</li>`).join('')}</ul>
  ` : ''}

  ${report.analysis?.critical_failures?.length ? `
  <h2>Critical Failures</h2>
  <ul>${report.analysis.critical_failures.map((f: string) => `<li>${f}</li>`).join('')}</ul>
  ` : ''}

  ${report.analysis?.improvement_recommendations?.length ? `
  <h2>Improvement Recommendations</h2>
  ${report.analysis.improvement_recommendations.map((r: any) => `
    <div class="recommendation">
      <strong>${r.area}</strong> [Priority: ${r.priority?.toUpperCase() || 'MEDIUM'}]
      <p>${r.recommendation}</p>
    </div>
  `).join('')}
  ` : ''}

  <h2>Mission Statistics</h2>
  <ul>
    <li>Duration: ${report.summary?.duration_seconds?.toFixed(0) || 'N/A'} seconds</li>
    <li>Total Events: ${report.summary?.total_events || 0}</li>
    <li>Critical Events: ${report.summary?.critical_events || 0}</li>
    <li>Status: ${report.summary?.status?.toUpperCase() || 'UNKNOWN'}</li>
  </ul>

  <div class="footer">
    <p><strong>Report ID:</strong> ${selectedRun?.slice(0, 8)}</p>
    <p><strong>Generated:</strong> ${new Date().toISOString()}</p>
    <p><strong>Platform:</strong> SURGE Autonomy Validation Platform</p>
  </div>

  <script>
    window.onload = () => { window.print(); }
  </script>
</body>
</html>
                        `);
                        printWindow.document.close();
                      }
                    }}
                    className="flex items-center gap-2 text-xs font-bold text-primary hover:text-primary-bright transition-colors">
                    <Download className="w-4 h-4" />
                    Download
                  </button>
                </div>
                <p className="text-sm text-slate-300 leading-relaxed">
                  {report.analysis?.executive_summary ||
                   `Mission completed with ${report.summary?.total_events || 0} events recorded. Trust Score: ${report.summary?.trust_score?.toFixed(1) || 'N/A'}%`}
                </p>

                {report.analysis?.deployment_readiness && (
                  <div className="pt-3 border-t border-white/[0.05]">
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Deployment Status</span>
                    <div className="mt-1 text-sm font-bold" style={{ color:
                      report.analysis.deployment_readiness === 'ready' ? '#22c55e' :
                      report.analysis.deployment_readiness === 'needs_improvement' ? '#f59e0b' : '#ef4444'
                    }}>
                      {report.analysis.deployment_readiness.replace('_', ' ').toUpperCase()}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
            </>
          )}

          {/* TRUST ANALYSIS SECTION */}
          {activeSection === 'trust' && (
            <div className="space-y-6">
              {/* Trust Score Display */}
              <div className="glass rounded-[24px] p-8 border-white/[0.02]">
                <div className="text-center mb-8">
                  <span className="text-[12px] text-slate-600 font-black uppercase tracking-[0.3em]">Overall Trust Score</span>
                  <div className="text-8xl font-black font-display mt-4" style={{ color: trustScore >= 80 ? '#22c55e' : trustScore >= 60 ? '#f59e0b' : trustScore > 0 ? '#ef4444' : '#64748b' }}>
                    {score?.overall_score ? `${trustScore.toFixed(1)}%` : 'N/A'}
                  </div>
                  <div className="mt-6 grid grid-cols-4 gap-4 max-w-3xl mx-auto">
                    <div className="bg-white/[0.02] rounded-xl p-4">
                      <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest block mb-2">Safety</span>
                      <span className="text-2xl font-black text-green-400">{score?.component_scores?.safety ? score.component_scores.safety.toFixed(0) + '%' : 'N/A'}</span>
                    </div>
                    <div className="bg-white/[0.02] rounded-xl p-4">
                      <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest block mb-2">Efficiency</span>
                      <span className="text-2xl font-black text-blue-400">{score?.component_scores?.efficiency ? score.component_scores.efficiency.toFixed(0) + '%' : 'N/A'}</span>
                    </div>
                    <div className="bg-white/[0.02] rounded-xl p-4">
                      <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest block mb-2">Reliability</span>
                      <span className="text-2xl font-black text-cyan-400">{score?.component_scores?.reliability ? score.component_scores.reliability.toFixed(0) + '%' : 'N/A'}</span>
                    </div>
                    <div className="bg-white/[0.02] rounded-xl p-4">
                      <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest block mb-2">Adaptability</span>
                      <span className="text-2xl font-black text-purple-400">{score?.component_scores?.adaptability ? score.component_scores.adaptability.toFixed(0) + '%' : 'N/A'}</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Trust History Chart */}
              {chartData.length > 0 && (
                <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                  <h3 className="text-lg font-black text-white tracking-widest font-display uppercase mb-4">Trust Score History</h3>
                  <div className="h-[300px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={chartData}>
                        <defs>
                          <linearGradient id="trustGrad" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.4} />
                            <stop offset="100%" stopColor="#3b82f6" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <Area type="monotone" dataKey="value" stroke="#3b82f6" strokeWidth={3} fill="url(#trustGrad)" dot={false} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TELEMETRY SECTION */}
          {activeSection === 'telemetry' && (
            <div className="space-y-6">
              {/* Robot Visualization */}
              <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                <h3 className="text-lg font-black text-white tracking-widest font-display uppercase mb-4">Robot Position & Sensors</h3>
                {telemetry && worldData ? (
                  <RobotVisualization
                    telemetry={telemetry}
                    worldSize={worldData.size}
                    obstacles={WORLD_OBSTACLES[selectedWorld] || []}
                  />
                ) : (
                  <div className="h-[400px] flex items-center justify-center bg-white/[0.01] rounded-xl border border-white/[0.05]">
                    <div className="text-center">
                      <MapPin className="w-12 h-12 text-slate-700 mx-auto mb-3" />
                      <p className="text-slate-600 font-bold">No telemetry data</p>
                      <p className="text-sm text-slate-700 mt-1">Create a run and start simulation</p>
                    </div>
                  </div>
                )}
              </div>

              {/* Detailed Telemetry Stats */}
              <div className="grid grid-cols-4 gap-4">
                <div className="glass rounded-xl p-4 border-white/[0.02]">
                  <div className="flex items-center gap-2 mb-2">
                    <Battery className="w-4 h-4 text-green-500" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Battery</span>
                  </div>
                  <span className="text-2xl font-black text-white">{Number(telemetry?.battery || 0).toFixed(1)}%</span>
                </div>
                <div className="glass rounded-xl p-4 border-white/[0.02]">
                  <div className="flex items-center gap-2 mb-2">
                    <Zap className="w-4 h-4 text-primary" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Speed</span>
                  </div>
                  <span className="text-2xl font-black text-white">{Number(telemetry?.velocity || 0).toFixed(2)} m/s</span>
                </div>
                <div className="glass rounded-xl p-4 border-white/[0.02]">
                  <div className="flex items-center gap-2 mb-2">
                    <MapPin className="w-4 h-4 text-cyan-500" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Position</span>
                  </div>
                  <span className="text-sm font-black text-white font-mono">
                    {Number(telemetry?.position_x || 0).toFixed(1)}, {Number(telemetry?.position_y || 0).toFixed(1)}
                  </span>
                </div>
                <div className="glass rounded-xl p-4 border-white/[0.02]">
                  <div className="flex items-center gap-2 mb-2">
                    <Activity className="w-4 h-4 text-yellow-500" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Status</span>
                  </div>
                  <span className="text-sm font-black text-white uppercase">{telemetry?.behavior || 'IDLE'}</span>
                </div>
              </div>
            </div>
          )}

          {/* CHAOS ENGINEERING SECTION */}
          {activeSection === 'chaos' && (
            <div className="grid grid-cols-12 gap-6">
              <div className="col-span-8">
                <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                  <h3 className="text-lg font-black text-white tracking-widest font-display uppercase mb-6">Chaos Scenario Repository</h3>
                  <ChaosScenarios runId={selectedRun} onScenarioInjected={handleChaosScenarioInjected} />
                </div>
              </div>
              <div className="col-span-4">
                <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                  <h3 className="text-lg font-black text-white tracking-widest font-display uppercase mb-6">Active Scenarios</h3>
                  {activeChaosScenarios.length > 0 ? (
                    <div className="space-y-2">
                      {activeChaosScenarios.map((scenarioId, idx) => (
                        <div key={idx} className="flex items-center gap-2 p-3 rounded-lg bg-orange-500/10 border border-orange-500/20">
                          <Flame className="w-4 h-4 text-orange-500" />
                          <span className="text-sm font-bold text-white">{scenarioId}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-center py-8 text-slate-600">
                      <Zap className="w-8 h-8 mx-auto mb-2 opacity-50" />
                      <p className="text-sm font-bold">No active scenarios</p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* EVENTS SECTION */}
          {activeSection === 'events' && (
            <div className="glass rounded-[24px] p-6 border-white/[0.02]">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-black text-white tracking-widest font-display uppercase">Event Log</h3>
                <span className="px-3 py-1 rounded-lg bg-primary/10 text-primary text-[10px] font-black">{events.length} events</span>
              </div>
              <div className="space-y-2 max-h-[600px] overflow-y-auto custom-scrollbar">
                {events.length > 0 ? events.map((event, idx) => (
                  <div key={idx} className="flex items-start gap-3 p-4 rounded-lg bg-white/[0.02] border border-white/[0.03] hover:bg-white/[0.04] transition-colors">
                    <div className={`w-3 h-3 rounded-full mt-1.5 ${event.severity === 'critical' ? 'bg-red-500 shadow-[0_0_12px_rgba(239,68,68,0.6)]' : event.severity === 'high' ? 'bg-orange-500 shadow-[0_0_12px_rgba(249,115,22,0.6)]' : event.severity === 'medium' ? 'bg-yellow-500 shadow-[0_0_12px_rgba(245,158,11,0.6)]' : 'bg-blue-500 shadow-[0_0_12px_rgba(59,130,246,0.6)]'}`} />
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <p className="text-sm font-black text-white uppercase">{(event.event_type || 'UNKNOWN').replace(/_/g, ' ')}</p>
                        <span className={`px-2 py-0.5 rounded text-[9px] font-black uppercase ${event.severity === 'critical' ? 'bg-red-500/10 text-red-400 border border-red-500/20' : event.severity === 'high' ? 'bg-orange-500/10 text-orange-400 border border-orange-500/20' : event.severity === 'medium' ? 'bg-yellow-500/10 text-yellow-400 border border-yellow-500/20' : 'bg-blue-500/10 text-blue-400 border border-blue-500/20'}`}>{event.severity}</span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">{event.details?.message || JSON.stringify(event.details || {})}</p>
                      <span className="text-[10px] text-slate-700 font-mono">{new Date(event.timestamp).toLocaleString()}</span>
                    </div>
                  </div>
                )) : (
                  <div className="text-center py-8 text-slate-600">
                    <Activity className="w-8 h-8 mx-auto mb-2 opacity-50" />
                    <p className="text-sm font-bold">No events yet</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ANALYTICS SECTION */}
          {activeSection === 'analytics' && (
            <div className="space-y-6">
              {/* Robot Comparison */}
              <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                <div className="flex items-center justify-between mb-6">
                  <div>
                    <h3 className="text-2xl font-black text-white tracking-widest font-display uppercase">Fleet Comparison</h3>
                    <p className="text-[10px] text-slate-600 font-bold uppercase tracking-[0.2em] mt-1">Multi-robot trust analysis</p>
                  </div>
                </div>
                <RobotComparison />
              </div>

              {/* AI Report Generation */}
              <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                <div className="flex items-center justify-between mb-6">
                  <div>
                    <h3 className="text-lg font-black text-white tracking-widest font-display uppercase">AI Report Generation</h3>
                    <p className="text-[10px] text-slate-600 font-bold uppercase tracking-[0.2em] mt-1">Powered by Google Gemini</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="glass-input px-4 py-2 text-sm font-bold text-primary">
                      🤖 Google Gemini
                    </div>
                    <button
                      onClick={handleGenerateReport}
                      disabled={!selectedRun || generatingReport}
                      className="btn-primary flex items-center gap-2">
                      <FileText className="w-4 h-4" />
                      {generatingReport ? 'Generating...' : 'Generate Report'}
                    </button>
                  </div>
                </div>
                {report && (
                  <div className="bg-white/[0.02] rounded-xl p-6 border border-white/[0.05] space-y-4">
                    <div className="flex items-center justify-between mb-3">
                      <h4 className="text-sm font-black text-white uppercase tracking-widest">Executive Summary</h4>
                      <button
                        onClick={() => {
                          const printWindow = window.open('', '', 'width=800,height=600');
                          if (printWindow) {
                            printWindow.document.write(`
<!DOCTYPE html>
<html>
<head>
  <title>SURGE Report - ${selectedRun?.slice(0, 8)}</title>
  <style>
    @media print { @page { margin: 2cm; } }
    body { font-family: 'Arial', sans-serif; padding: 20px; line-height: 1.6; }
    h1 { color: #3b82f6; border-bottom: 3px solid #3b82f6; padding-bottom: 10px; }
    h2 { color: #1e40af; margin-top: 30px; border-bottom: 2px solid #ddd; padding-bottom: 5px; }
    .header { text-align: center; margin-bottom: 40px; }
    .score { font-size: 24px; font-weight: bold; color: #3b82f6; }
    .status { padding: 10px; background: #f0f9ff; border-left: 4px solid #3b82f6; margin: 10px 0; }
    ul { padding-left: 20px; }
    .footer { margin-top: 50px; padding-top: 20px; border-top: 2px solid #ddd; font-size: 12px; color: #666; }
    .recommendation { background: #f9fafb; padding: 15px; border-radius: 8px; margin: 10px 0; }
  </style>
</head>
<body>
  <div class="header">
    <h1>SURGE AUTONOMY PLATFORM</h1>
    <p><strong>Validation Report</strong></p>
    <p>Generated by Google Gemini AI | ${new Date().toLocaleString()}</p>
  </div>

  <h2>Executive Summary</h2>
  <p>${report.analysis?.executive_summary || `Mission completed with ${report.summary?.total_events || 0} events recorded.`}</p>

  <h2>Trust Score Breakdown</h2>
  <div class="score">Overall: ${report.summary?.trust_score?.toFixed(1) || 'N/A'}%</div>
  <ul>
    <li>Safety: ${report.trust_score_breakdown?.safety?.toFixed(1) || 'N/A'}%</li>
    <li>Recovery: ${report.trust_score_breakdown?.recovery?.toFixed(1) || 'N/A'}%</li>
    <li>Efficiency: ${report.trust_score_breakdown?.efficiency?.toFixed(1) || 'N/A'}%</li>
    <li>Communication: ${report.trust_score_breakdown?.communication?.toFixed(1) || 'N/A'}%</li>
  </ul>

  <h2>Deployment Readiness</h2>
  <div class="status">
    <strong>Status:</strong> ${report.analysis?.deployment_readiness?.replace('_', ' ').toUpperCase() || 'N/A'}
    <p><strong>Recommendation:</strong> ${report.analysis?.deployment_recommendation || report.trust_score_breakdown?.recommendation || 'No recommendation'}</p>
  </div>

  ${report.analysis?.strengths?.length ? `
  <h2>Strengths</h2>
  <ul>${report.analysis.strengths.map((s: string) => `<li>${s}</li>`).join('')}</ul>
  ` : ''}

  ${report.analysis?.weaknesses?.length ? `
  <h2>Weaknesses</h2>
  <ul>${report.analysis.weaknesses.map((w: string) => `<li>${w}</li>`).join('')}</ul>
  ` : ''}

  ${report.analysis?.critical_failures?.length ? `
  <h2>Critical Failures</h2>
  <ul>${report.analysis.critical_failures.map((f: string) => `<li>${f}</li>`).join('')}</ul>
  ` : ''}

  ${report.analysis?.improvement_recommendations?.length ? `
  <h2>Improvement Recommendations</h2>
  ${report.analysis.improvement_recommendations.map((r: any) => `
    <div class="recommendation">
      <strong>${r.area}</strong> [Priority: ${r.priority?.toUpperCase() || 'MEDIUM'}]
      <p>${r.recommendation}</p>
    </div>
  `).join('')}
  ` : ''}

  <h2>Mission Statistics</h2>
  <ul>
    <li>Duration: ${report.summary?.duration_seconds?.toFixed(0) || 'N/A'} seconds</li>
    <li>Total Events: ${report.summary?.total_events || 0}</li>
    <li>Critical Events: ${report.summary?.critical_events || 0}</li>
    <li>Status: ${report.summary?.status?.toUpperCase() || 'UNKNOWN'}</li>
  </ul>

  <div class="footer">
    <p><strong>Report ID:</strong> ${selectedRun?.slice(0, 8)}</p>
    <p><strong>Generated:</strong> ${new Date().toISOString()}</p>
    <p><strong>Platform:</strong> SURGE Autonomy Validation Platform</p>
  </div>

  <script>
    window.onload = () => { window.print(); }
  </script>
</body>
</html>
                            `);
                            printWindow.document.close();
                          }
                        }}
                        className="flex items-center gap-2 text-xs font-bold text-primary hover:text-primary-bright transition-colors">
                        <Download className="w-4 h-4" />
                        Download
                      </button>
                    </div>
                    <p className="text-sm text-slate-300 leading-relaxed">
                      {report.analysis?.executive_summary ||
                       `Mission completed with ${report.summary?.total_events || 0} events recorded. Trust Score: ${report.summary?.trust_score?.toFixed(1) || 'N/A'}%`}
                    </p>

                    {report.analysis?.deployment_readiness && (
                      <div className="pt-3 border-t border-white/[0.05]">
                        <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Deployment Status</span>
                        <div className="mt-1 text-sm font-bold" style={{ color:
                          report.analysis.deployment_readiness === 'ready' ? '#22c55e' :
                          report.analysis.deployment_readiness === 'needs_improvement' ? '#f59e0b' : '#ef4444'
                        }}>
                          {report.analysis.deployment_readiness.replace('_', ' ').toUpperCase()}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* MONITORING SECTION */}
          {activeSection === 'monitoring' && (
            <div className="space-y-6">
              <div className="grid grid-cols-3 gap-4">
                <div className="glass rounded-xl p-6 border-white/[0.02]">
                  <div className="flex items-center gap-3 mb-3">
                    <div className={`w-3 h-3 rounded-full ${connected ? 'bg-green-500 shadow-[0_0_12px_rgba(34,197,94,0.6)]' : 'bg-red-500 shadow-[0_0_12px_rgba(239,68,68,0.6)]'}`} />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">WebSocket</span>
                  </div>
                  <span className="text-2xl font-black text-white">{connected ? 'Connected' : 'Disconnected'}</span>
                </div>
                <div className="glass rounded-xl p-6 border-white/[0.02]">
                  <div className="flex items-center gap-3 mb-3">
                    <Activity className="w-4 h-4 text-primary" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Active Runs</span>
                  </div>
                  <span className="text-2xl font-black text-white">{runs.filter(r => r.status === 'running').length}</span>
                </div>
                <div className="glass rounded-xl p-6 border-white/[0.02]">
                  <div className="flex items-center gap-3 mb-3">
                    <AlertTriangle className="w-4 h-4 text-yellow-500" />
                    <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest">Critical Events</span>
                  </div>
                  <span className="text-2xl font-black text-white">{events.filter(e => e.severity === 'critical').length}</span>
                </div>
              </div>

              {/* System Health */}
              <div className="glass rounded-[24px] p-6 border-white/[0.02]">
                <h3 className="text-lg font-black text-white tracking-widest font-display uppercase mb-6">System Health</h3>
                <div className="space-y-4">
                  <div>
                    <div className="flex justify-between mb-2">
                      <span className="text-sm font-bold text-slate-400">Backend Connectivity</span>
                      <span className="text-sm font-black text-green-400">100%</span>
                    </div>
                    <div className="h-2 bg-white/[0.03] rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-green-500 to-green-400 w-full" />
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between mb-2">
                      <span className="text-sm font-bold text-slate-400">Database Performance</span>
                      <span className="text-sm font-black text-green-400">98%</span>
                    </div>
                    <div className="h-2 bg-white/[0.03] rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-green-500 to-green-400 w-[98%]" />
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between mb-2">
                      <span className="text-sm font-bold text-slate-400">Simulation Engine</span>
                      <span className="text-sm font-black text-blue-400">95%</span>
                    </div>
                    <div className="h-2 bg-white/[0.03] rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-blue-500 to-blue-400 w-[95%]" />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
