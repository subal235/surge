'use client';

import { useEffect, useRef } from 'react';
import { Terminal, ChevronDown } from 'lucide-react';

interface LogEntry {
  message: string;
  level: string;
  timestamp: string;
}

interface MissionLogsProps {
  logs: LogEntry[];
}

export function MissionLogs({ logs }: MissionLogsProps) {
  const logContainerRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new logs arrive
  useEffect(() => {
    if (logContainerRef.current) {
      logContainerRef.current.scrollTop = logContainerRef.current.scrollHeight;
    }
  }, [logs]);

  const getLogColor = (level: string) => {
    switch (level) {
      case 'success':
        return 'text-green-400';
      case 'warning':
        return 'text-yellow-400';
      case 'error':
        return 'text-red-400';
      default:
        return 'text-slate-300';
    }
  };

  return (
    <div className="glass rounded-[24px] p-6 border-white/[0.02]">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Terminal className="w-5 h-5 text-primary" />
          <h3 className="text-lg font-black text-white tracking-widest font-display uppercase">Mission Console</h3>
        </div>
        {logs.length > 0 && (
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
            <span className="text-[10px] text-slate-600 font-black uppercase">Live</span>
          </div>
        )}
      </div>

      <div
        ref={logContainerRef}
        className="bg-black/50 rounded-xl p-4 font-mono text-xs max-h-[500px] overflow-y-auto custom-scrollbar border border-white/[0.05]"
      >
        {logs.length === 0 ? (
          <div className="text-center py-8 text-slate-600">
            <Terminal className="w-12 h-12 mx-auto mb-3 opacity-30" />
            <p className="text-sm font-bold">No mission logs yet</p>
            <p className="text-xs mt-1">Start a simulation to see console output</p>
          </div>
        ) : (
          <div className="space-y-1">
            {logs.map((log, idx) => (
              <div key={idx} className="hover:bg-white/[0.02] px-2 py-1 rounded transition-colors">
                <span className="text-slate-600 mr-2">
                  {new Date(log.timestamp).toLocaleTimeString('en-US', {
                    hour12: false,
                    hour: '2-digit',
                    minute: '2-digit',
                    second: '2-digit'
                  })}
                </span>
                <span className={getLogColor(log.level)}>
                  {log.message}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {logs.length > 0 && (
        <div className="mt-3 text-[10px] text-slate-600 text-center font-mono">
          {logs.length} log{logs.length !== 1 ? 's' : ''} • Auto-scrolling enabled
        </div>
      )}
    </div>
  );
}
