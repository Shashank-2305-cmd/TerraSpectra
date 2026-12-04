import React from 'react';
import { Activity, Database, RefreshCw, Satellite, Server } from 'lucide-react';
import { BackendHealthStatus } from '../../services/api';

interface MonitoringStatusProps {
  demoMode: boolean;
  autoRefresh: boolean;
  onToggleAutoRefresh: () => void;
  lastUpdated: string;
  onManualRefresh: () => void;
  backendHealth: BackendHealthStatus;
  filteredCount: number;
  totalCount: number;
}

export const MonitoringStatus: React.FC<MonitoringStatusProps> = ({
  demoMode,
  autoRefresh,
  onToggleAutoRefresh,
  lastUpdated,
  onManualRefresh,
  backendHealth,
  filteredCount,
  totalCount,
}) => {
  return (
    <div className="terra-card flex flex-wrap items-center justify-between gap-4 px-4 py-3">
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <span className="relative flex h-2.5 w-2.5">
            {autoRefresh && (
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
            )}
            <span
              className={`relative inline-flex h-2.5 w-2.5 rounded-full ${
                autoRefresh ? 'bg-emerald-400' : 'bg-slate-500'
              }`}
            />
          </span>
          <span className="text-xs font-semibold text-white">
            {autoRefresh ? 'Automated Spectral Telemetry Active' : 'Telemetry Paused'}
          </span>
        </div>

        <span className="hidden h-4 w-px bg-[#1d344e] sm:inline-block" />

        <span className="inline-flex items-center gap-1.5 text-xs text-slate-300">
          <Satellite className="h-3.5 w-3.5 text-cyan-400" />
          Showing <strong className="text-white">{filteredCount}</strong> of{' '}
          {totalCount} demo farm plots
        </span>

        <span className="hidden h-4 w-px bg-[#1d344e] md:inline-block" />

        <span className="inline-flex items-center gap-1.5 text-xs text-slate-300">
          <Database className="h-3.5 w-3.5 text-amber-400" />
          {demoMode ? 'Synthetic Demo Dataset' : 'Live API Mode'}
        </span>

        <span className="inline-flex items-center gap-1.5 text-xs text-slate-400">
          <Server className="h-3.5 w-3.5 text-slate-400" />
          FastAPI:{' '}
          <strong
            className={
              backendHealth.reachable ? 'text-emerald-400' : 'text-amber-300'
            }
          >
            {backendHealth.reachable ? 'Online' : 'Offline (Demo Fallback)'}
          </strong>
        </span>
      </div>

      <div className="flex items-center gap-2">
        <span className="font-mono text-[11px] text-slate-400">
          Sync: {lastUpdated}
        </span>
        <button
          type="button"
          onClick={onToggleAutoRefresh}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#1d344e] bg-[#0b1726] px-2.5 py-1 text-xs font-medium text-slate-200 transition hover:border-emerald-500/40"
        >
          <Activity className="h-3.5 w-3.5 text-emerald-400" />
          {autoRefresh ? 'Pause Feed' : 'Resume Feed'}
        </button>
        <button
          type="button"
          onClick={onManualRefresh}
          className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-1 text-xs font-medium text-cyan-300 transition hover:bg-cyan-500/20"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>
    </div>
  );
};
