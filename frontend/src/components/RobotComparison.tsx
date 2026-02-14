'use client';

import { Shield, TrendingUp, TrendingDown } from 'lucide-react';

interface RobotComparisonData {
  name: string;
  displayName: string;
  trustScore: number;
  behavior: string;
  status: 'excellent' | 'good' | 'risky' | 'dangerous';
  characteristics: string[];
  color: string;
  icon: string;
}

const ROBOT_DATA: RobotComparisonData[] = [
  {
    name: 'surge_robot',
    displayName: 'RAKSHAK (Baseline)',
    trustScore: 88,
    behavior: 'BALANCED',
    status: 'good',
    characteristics: ['Standard navigation', 'Balanced safety', '0.2 m/s speed', 'Moderate efficiency'],
    color: 'blue',
    icon: '\u{1F916}'
  },
  {
    name: 'aggressive_robot',
    displayName: 'AGGRESSIVE',
    trustScore: 65,
    behavior: 'FAST & RISKY',
    status: 'risky',
    characteristics: ['2.5x faster speed', 'Minimal safety margins', 'Collision-prone', 'High battery drain'],
    color: 'orange',
    icon: '\u{1F3CE}'
  },
  {
    name: 'cautious_robot',
    displayName: 'CAUTIOUS',
    trustScore: 93,
    behavior: 'ULTRA SAFE',
    status: 'excellent',
    characteristics: ['Max obstacle avoidance', 'Low speed', 'Very safe', 'Slow delivery'],
    color: 'green',
    icon: '\u{1F40C}'
  },
  {
    name: 'buggy_robot',
    displayName: 'BUGGY',
    trustScore: 35,
    behavior: 'UNPREDICTABLE',
    status: 'dangerous',
    characteristics: ['Random malfunctions', 'Sensor failures', 'Battery anomalies', 'Path deviations'],
    color: 'red',
    icon: '\u{1F41B}'
  },
  {
    name: 'flood_drone',
    displayName: 'FLOOD RESCUE',
    trustScore: 84,
    behavior: 'SAR SPECIALIST',
    status: 'good',
    characteristics: ['Aerial operations', 'Victim detection', 'Water navigation', 'Emergency response'],
    color: 'cyan',
    icon: '\u{1F681}'
  },
  {
    name: 'food_delivery_drone',
    displayName: 'FOOD DELIVERY',
    trustScore: 80,
    behavior: 'URBAN FLYER',
    status: 'good',
    characteristics: ['Urban navigation', 'Precise landing', 'Package handling', 'Route optimization'],
    color: 'pink',
    icon: '\u{1F355}'
  },
  {
    name: 'pesticide_drone',
    displayName: 'PESTICIDE',
    trustScore: 82,
    behavior: 'PRECISION AG',
    status: 'good',
    characteristics: ['Field mapping', 'Spray coverage', 'Wind compensation', 'Chemical safety'],
    color: 'lime',
    icon: '\u{1F33E}'
  },
  {
    name: 'llm_robot',
    displayName: 'LLM AI',
    trustScore: 78,
    behavior: 'AI-DRIVEN',
    status: 'good',
    characteristics: ['LLM decisions', 'Adaptive planning', 'Context aware', 'Dynamic behavior'],
    color: 'purple',
    icon: '\u2728'
  },
];

const getScoreColor = (score: number) =>
  score >= 80 ? '#22c55e' : score >= 60 ? '#f59e0b' : '#ef4444';

const getStatusBadge = (status: string) => {
  switch (status) {
    case 'excellent': return 'badge-success';
    case 'good': return 'badge-info';
    case 'risky': return 'badge-warning';
    case 'dangerous': return 'badge-danger';
    default: return 'badge-info';
  }
};

export function RobotComparison() {
  const baseline = ROBOT_DATA.find(r => r.name === 'surge_robot')!;
  const highest = Math.max(...ROBOT_DATA.map(r => r.trustScore));
  const lowest = Math.min(...ROBOT_DATA.map(r => r.trustScore));

  return (
    <div className="space-y-4">
      {/* Summary Row */}
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-white/[0.02] rounded-xl px-4 py-3 border border-white/[0.06]">
          <p className="text-[10px] text-slate-500 font-bold tracking-widest uppercase mb-1">Highest</p>
          <p className="text-lg font-bold text-green-400">{highest}</p>
        </div>
        <div className="bg-white/[0.02] rounded-xl px-4 py-3 border border-white/[0.06]">
          <p className="text-[10px] text-slate-500 font-bold tracking-widest uppercase mb-1">Lowest</p>
          <p className="text-lg font-bold text-red-400">{lowest}</p>
        </div>
        <div className="bg-white/[0.02] rounded-xl px-4 py-3 border border-white/[0.06]">
          <p className="text-[10px] text-slate-500 font-bold tracking-widest uppercase mb-1">Range</p>
          <p className="text-lg font-bold text-slate-300">{highest - lowest}</p>
        </div>
      </div>

      {/* Robot Cards Grid */}
      <div className="grid grid-cols-4 gap-4">
        {ROBOT_DATA.map((robot) => {
          const diff = robot.trustScore - baseline.trustScore;
          const color = getScoreColor(robot.trustScore);
          return (
            <div key={robot.name}
              className="glass rounded-[20px] p-5 border-white/[0.02] hover:border-primary/20 transition-all group relative overflow-hidden">
              <div className="absolute top-0 right-0 w-24 h-24 bg-primary/5 blur-[40px] rounded-full -mr-8 -mt-8 pointer-events-none group-hover:bg-primary/10 transition-all" />

              {/* Header */}
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-white/[0.03] border border-white/[0.05] flex items-center justify-center text-xl shadow-inner group-hover:scale-110 transition-transform duration-300">
                    {robot.icon}
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-black text-white uppercase tracking-wider font-display truncate">{robot.displayName}</p>
                    <p className="text-[9px] text-slate-500 font-bold uppercase tracking-widest">{robot.behavior}</p>
                  </div>
                </div>
              </div>

              {/* Score Indicator */}
              <div className="mb-5">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-baseline gap-1">
                    <span className="text-3xl font-black font-display tracking-tighter" style={{ color }}>{robot.trustScore}</span>
                    <span className="text-[9px] text-slate-600 font-bold uppercase">Points</span>
                  </div>
                  <span className={`${getStatusBadge(robot.status)} text-[8px] font-black px-2 py-0.5 rounded tracking-widest uppercase`}>{robot.status}</span>
                </div>
                <div className="score-bar-track h-1.5 bg-white/[0.03] overflow-visible relative">
                  <div className="absolute inset-0 blur-[4px] opacity-20 rounded-full" style={{ width: `${robot.trustScore}%`, background: color }} />
                  <div className="score-bar-fill relative z-10" style={{ width: `${robot.trustScore}%`, background: `linear-gradient(90deg, ${color}, ${color}dd)` }} />
                </div>
              </div>

              {/* Stats / Characteristics */}
              <div className="space-y-2 mb-4">
                {robot.characteristics.slice(0, 3).map((c, i) => (
                  <div key={i} className="flex items-center gap-2">
                    <div className="w-1 h-1 rounded-full bg-slate-700" />
                    <p className="text-[10px] text-slate-500 font-medium group-hover:text-slate-400 transition-colors">{c}</p>
                  </div>
                ))}
              </div>

              {/* Comparison Footer */}
              <div className="pt-4 border-t border-white/[0.03] flex items-center justify-between">
                {robot.name !== 'surge_robot' && (
                  <div className={`flex items-center gap-1.5 text-[10px] font-black tracking-tight ${diff >= 0 ? 'text-green-400' : 'text-red-400'
                    }`}>
                    <div className={`p-1 rounded-md ${diff >= 0 ? 'bg-green-500/10' : 'bg-red-500/10'}`}>
                      {diff >= 0 ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                    </div>
                    <span>{diff >= 0 ? '+' : ''}{diff} BASELINE DELTA</span>
                  </div>
                )}
                {robot.name === 'surge_robot' && (
                  <div className="flex items-center gap-1.5 text-[10px] font-black text-primary tracking-tight">
                    <div className="p-1 rounded-md bg-primary/10">
                      <Shield className="w-3 h-3" />
                    </div>
                    <span>BASELINE UNIT</span>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
