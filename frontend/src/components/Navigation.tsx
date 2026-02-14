'use client';

import { useState } from 'react';
import {
  Rocket,
  Shield,
  Activity,
  Eye,
  Flame,
  AlertTriangle,
  BarChart3,
  Settings
} from 'lucide-react';

interface NavItem {
  id: string;
  label: string;
  icon: React.ReactNode;
  description: string;
}

const NAV_ITEMS: NavItem[] = [
  {
    id: 'overview',
    label: 'Mission Control',
    icon: <Rocket className="w-5 h-5" />,
    description: 'Command center'
  },
  {
    id: 'trust',
    label: 'Trust Analysis',
    icon: <Shield className="w-5 h-5" />,
    description: 'Multi-robot scoring'
  },
  {
    id: 'telemetry',
    label: 'Live Telemetry',
    icon: <Activity className="w-5 h-5" />,
    description: 'Real-time data'
  },
  {
    id: 'monitoring',
    label: 'Monitoring',
    icon: <Eye className="w-5 h-5" />,
    description: 'System health'
  },
  {
    id: 'chaos',
    label: 'Chaos Engineering',
    icon: <Flame className="w-5 h-5" />,
    description: 'Stress testing'
  },
  {
    id: 'events',
    label: 'Events & Alerts',
    icon: <AlertTriangle className="w-5 h-5" />,
    description: 'Critical logs'
  },
  {
    id: 'analytics',
    label: 'Analytics',
    icon: <BarChart3 className="w-5 h-5" />,
    description: 'Performance insights'
  }
];

interface NavigationProps {
  activeSection?: string;
  onSectionChange?: (section: string) => void;
}

export function Navigation({ activeSection = 'overview', onSectionChange }: NavigationProps) {
  const [hoveredItem, setHoveredItem] = useState<string | null>(null);

  return (
    <nav className="fixed left-0 top-0 h-screen w-20 glass-sidebar flex flex-col items-center py-6 z-50">
      {/* Logo */}
      <div className="mb-8 relative group">
        <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-primary to-indigo-600 flex items-center justify-center shadow-lg shadow-primary/30 group-hover:shadow-primary/50 transition-all duration-300 group-hover:scale-110">
          <Rocket className="w-6 h-6 text-white" />
        </div>
        <div className="absolute inset-0 bg-primary/20 blur-xl rounded-full opacity-0 group-hover:opacity-100 transition-opacity" />
      </div>

      {/* Navigation Items */}
      <div className="flex-1 flex flex-col gap-2 w-full px-3">
        {NAV_ITEMS.map((item) => {
          const isActive = activeSection === item.id;
          const isHovered = hoveredItem === item.id;

          return (
            <div key={item.id} className="relative">
              <button
                onClick={() => onSectionChange?.(item.id)}
                onMouseEnter={() => setHoveredItem(item.id)}
                onMouseLeave={() => setHoveredItem(null)}
                className={`
                  w-14 h-14 rounded-2xl flex items-center justify-center relative
                  transition-all duration-300 group
                  ${isActive
                    ? 'bg-primary/20 text-primary-bright border border-primary/40 shadow-lg shadow-primary/20'
                    : 'bg-white/[0.03] text-slate-400 border border-white/[0.05] hover:bg-white/[0.08] hover:text-primary-bright hover:border-primary/30'
                  }
                `}
              >
                {/* Active indicator */}
                {isActive && (
                  <div className="absolute -left-3 top-1/2 -translate-y-1/2 w-1 h-8 bg-gradient-to-b from-primary-bright to-primary rounded-r-full shadow-lg shadow-primary/50" />
                )}

                {/* Icon with glow effect */}
                <div className={`relative z-10 ${isActive ? 'scale-110' : 'group-hover:scale-110'} transition-transform duration-300`}>
                  {item.icon}
                </div>

                {/* Hover glow */}
                {(isActive || isHovered) && (
                  <div className="absolute inset-0 bg-primary/10 blur-xl rounded-full" />
                )}
              </button>

              {/* Tooltip on hover */}
              {isHovered && (
                <div className="absolute left-20 top-1/2 -translate-y-1/2 ml-2 pointer-events-none animate-fade-in z-50">
                  <div className="glass rounded-xl px-4 py-3 border-primary/20 shadow-2xl shadow-black/40 min-w-[180px]">
                    <p className="text-xs font-black text-white uppercase tracking-wider font-display mb-0.5">
                      {item.label}
                    </p>
                    <p className="text-[10px] text-slate-500 font-medium">
                      {item.description}
                    </p>
                  </div>
                  {/* Arrow */}
                  <div className="absolute left-0 top-1/2 -translate-y-1/2 -translate-x-1 w-2 h-2 bg-[rgba(13,19,33,0.45)] border-l border-t border-primary/20 rotate-45" />
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Settings at bottom */}
      <div className="mt-auto">
        <button
          onMouseEnter={() => setHoveredItem('settings')}
          onMouseLeave={() => setHoveredItem(null)}
          className="w-14 h-14 rounded-2xl bg-white/[0.03] border border-white/[0.05] flex items-center justify-center text-slate-500 hover:bg-white/[0.08] hover:text-slate-300 hover:border-white/10 transition-all duration-300 hover:scale-105 relative group"
        >
          <Settings className="w-5 h-5 group-hover:rotate-90 transition-transform duration-500" />

          {/* Tooltip */}
          {hoveredItem === 'settings' && (
            <div className="absolute left-20 top-1/2 -translate-y-1/2 ml-2 pointer-events-none animate-fade-in z-50">
              <div className="glass rounded-xl px-4 py-3 border-primary/20 shadow-2xl shadow-black/40">
                <p className="text-xs font-black text-white uppercase tracking-wider font-display">
                  Settings
                </p>
              </div>
              <div className="absolute left-0 top-1/2 -translate-y-1/2 -translate-x-1 w-2 h-2 bg-[rgba(13,19,33,0.45)] border-l border-t border-primary/20 rotate-45" />
            </div>
          )}
        </button>
      </div>
    </nav>
  );
}
