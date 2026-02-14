'use client';

import { useState, useEffect } from 'react';
import { Skull, Flame, AlertTriangle, ChevronDown, Zap } from 'lucide-react';
import { fetchChaosScenarios, injectChaosScenario } from '@/lib/api';

interface ChaosScenario {
  id: string;
  name: string;
  severity: string;
  stress_count: number;
}

interface ChaosScenariosProps {
  runId: string | null;
  onScenarioInjected: (scenarioId: string, scenarioName: string) => void;
}

export function ChaosScenarios({ runId, onScenarioInjected }: ChaosScenariosProps) {
  const [scenarios, setScenarios] = useState<Record<string, ChaosScenario[]>>({});
  const [expandedCategory, setExpandedCategory] = useState<string | null>('Power & Battery Failures');
  const [loading, setLoading] = useState(true);
  const [injecting, setInjecting] = useState(false);

  useEffect(() => { loadScenarios(); }, []);

  async function loadScenarios() {
    try {
      const data = await fetchChaosScenarios();
      setScenarios(data.categories);
    } catch (e) { console.error('Failed to load chaos scenarios:', e); }
    finally { setLoading(false); }
  }

  async function handleInjectScenario(scenarioId: string, scenarioName: string) {
    if (!runId || injecting) return;
    setInjecting(true);
    try {
      await injectChaosScenario({ run_id: runId, scenario_id: scenarioId });
      onScenarioInjected(scenarioId, scenarioName);
    } catch (e) { console.error('Failed to inject chaos scenario:', e); }
    finally { setInjecting(false); }
  }

  const getCategoryIcon = (category: string) => {
    if (category.includes('Power')) return '\u{1F50B}';
    if (category.includes('Network')) return '\u{1F4E1}';
    if (category.includes('Environment')) return '\u{1F30A}';
    if (category.includes('Sensor')) return '\u{1F4F7}';
    if (category.includes('Autonomy')) return '\u{1F9E0}';
    if (category.includes('Multi-Agent')) return '\u{1F916}';
    return '\u26A1';
  };

  const getSeverityBadge = (severity: string) => {
    switch (severity.toLowerCase()) {
      case 'critical': return 'badge-danger';
      case 'high': return 'badge-warning';
      case 'medium': return 'badge-info';
      default: return 'badge-info';
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <div className="w-5 h-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {/* Quick Chaos Buttons */}
      <div className="mb-6">
        <p className="section-label mb-3 text-[10px] tracking-[0.2em] font-display">Priority Interference</p>
        <div className="grid grid-cols-2 gap-3">
          {[
            { id: 'PWR-03', name: 'Battery Drain Spike', icon: <Zap className="w-4 h-4" />, label: 'POWER CRITICAL' },
            { id: 'NET-01', name: 'Signal Loss', icon: <AlertTriangle className="w-4 h-4" />, label: 'SIGNAL DROP' },
            { id: 'ENV-05', name: 'Smoke/Fog', icon: <Skull className="w-4 h-4" />, label: 'VISIBILITY LOW' },
            { id: 'SEN-01', name: 'Camera Failure', icon: <Flame className="w-4 h-4" />, label: 'SIGHT LOSS' },
          ].map(btn => (
            <button key={btn.id}
              onClick={() => handleInjectScenario(btn.id, btn.name)}
              disabled={!runId || injecting}
              className="flex flex-col gap-2 p-4 rounded-2xl bg-red-500/[0.03] border border-red-500/10 hover:border-red-500/30 hover:bg-red-500/10 transition-all text-left disabled:opacity-30 disabled:cursor-not-allowed group relative overflow-hidden">
              <div className="absolute top-0 right-0 p-1 opacity-20 group-hover:opacity-40 transition-opacity">
                {btn.icon}
              </div>
              <span className="text-[9px] font-black text-red-500 tracking-[0.1em] font-display">{btn.label}</span>
              <span className="text-[10px] font-bold text-slate-300 group-hover:text-white transition-colors">{btn.id}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Warning */}
      {!runId && (
        <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-yellow-500/5 border border-yellow-500/20">
          <AlertTriangle className="w-3.5 h-3.5 text-yellow-500" />
          <span className="text-[11px] text-yellow-400">Create a run to inject scenarios</span>
        </div>
      )}

      {/* Category Browser */}
      <div className="space-y-2 max-h-[450px] overflow-y-auto custom-scrollbar pr-1">
        <p className="section-label mb-3 sticky top-0 bg-[#070b14]/90 backdrop-blur-md py-2 z-10 text-[10px] tracking-[0.2em] font-display">Scenario Repository</p>
        {Object.entries(scenarios).map(([category, categoryScenarios]) => (
          <div key={category} className="rounded-2xl border border-white/[0.04] overflow-hidden bg-white/[0.02]">
            <button
              onClick={() => setExpandedCategory(expandedCategory === category ? null : category)}
              className={`w-full px-4 py-3.5 flex items-center justify-between text-left transition-all ${expandedCategory === category ? 'bg-primary/5 border-b border-white/[0.04]' : 'hover:bg-white/[0.03]'
                }`}>
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-white/[0.03] flex items-center justify-center text-sm border border-white/[0.05]">
                  {getCategoryIcon(category)}
                </div>
                <div>
                  <span className="text-[11px] font-black text-white uppercase tracking-wider font-display">{category}</span>
                  <span className="text-[9px] text-slate-500 font-bold uppercase tracking-widest">{categoryScenarios.length} Units Avail</span>
                </div>
              </div>
              <ChevronDown className={`w-4 h-4 text-slate-600 transition-transform duration-300 ${expandedCategory === category ? 'rotate-180 text-primary' : ''}`} />
            </button>

            {expandedCategory === category && (
              <div className="p-2 space-y-1 bg-black/20">
                {categoryScenarios.map((scenario) => (
                  <button key={scenario.id}
                    onClick={() => handleInjectScenario(scenario.id, scenario.name)}
                    disabled={!runId || injecting}
                    className="w-full px-3 py-3 rounded-xl text-left hover:bg-white/[0.04] transition-all disabled:opacity-30 disabled:cursor-not-allowed group border border-transparent hover:border-white/[0.05]">
                    <div className="flex items-center justify-between gap-3">
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-[9px] font-mono text-primary-bright font-black">{scenario.id}</span>
                          <span className={`${getSeverityBadge(scenario.severity)} text-[8px] font-black tracking-widest px-2 py-0.5 rounded uppercase`}>{scenario.severity}</span>
                        </div>
                        <p className="text-[11px] text-slate-400 group-hover:text-white font-medium transition-colors">{scenario.name}</p>
                      </div>
                      <div className="w-6 h-6 rounded flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                        <Flame className="w-3.5 h-3.5 text-orange-500" />
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Injecting indicator */}
      {injecting && (
        <div className="flex items-center justify-center gap-2 py-2 px-3 rounded-lg bg-orange-500/5 border border-orange-500/20">
          <div className="w-3.5 h-3.5 border-2 border-orange-400/30 border-t-orange-400 rounded-full animate-spin" />
          <span className="text-[11px] text-orange-400 font-medium">Injecting...</span>
        </div>
      )}
    </div>
  );
}
