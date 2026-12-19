import React, { useState } from 'react';
import { CheckCircle2, RefreshCw, Server, Settings2, ShieldCheck } from 'lucide-react';
import {
  BackendHealthStatus,
  getApiBaseUrl,
  setApiBaseUrl,
} from '../services/api';

interface SettingsPageProps {
  demoMode: boolean;
  onChangeDemoMode: (enabled: boolean) => void;
  autoRefresh: boolean;
  onChangeAutoRefresh: (enabled: boolean) => void;
  refreshIntervalSec: number;
  onChangeRefreshIntervalSec: (seconds: number) => void;
  backendHealth: BackendHealthStatus;
  onTestBackend: () => Promise<void>;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({
  demoMode,
  onChangeDemoMode,
  autoRefresh,
  onChangeAutoRefresh,
  refreshIntervalSec,
  onChangeRefreshIntervalSec,
  backendHealth,
  onTestBackend,
}) => {
  const [apiInput, setApiInput] = useState(getApiBaseUrl());
  const [savedNotice, setSavedNotice] = useState(false);
  const [testing, setTesting] = useState(false);

  const mapboxConfigured = Boolean(import.meta.env.VITE_MAPBOX_TOKEN);

  const handleSaveApi = async (e: React.FormEvent) => {
    e.preventDefault();
    setApiBaseUrl(apiInput);
    setSavedNotice(true);
    setTesting(true);
    await onTestBackend();
    setTesting(false);
    window.setTimeout(() => setSavedNotice(false), 2500);
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <div className="terra-card p-5 space-y-5 lg:col-span-7">
        <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
          <Server className="h-5 w-5 text-cyan-700" />
          <div>
            <h2 className="text-base font-bold text-slate-900">
              FastAPI Backend Integration
            </h2>
            <p className="text-xs text-slate-600">
              Configure API endpoint (`VITE_API_BASE_URL`) and Demo vs Live mode
            </p>
          </div>
        </div>

        <form onSubmit={handleSaveApi} className="space-y-4">
          <div>
            <label
              htmlFor="api-base-url"
              className="block text-xs font-semibold text-slate-700"
            >
              Backend API Base URL
            </label>
            <div className="mt-1.5 flex flex-wrap gap-2">
              <input
                id="api-base-url"
                type="url"
                value={apiInput}
                onChange={(e) => setApiInput(e.target.value)}
                placeholder="http://127.0.0.1:8000"
                className="flex-1 rounded-xl border border-slate-200 bg-white px-3 py-2 font-mono text-xs text-slate-900 focus:border-emerald-500/60 focus:outline-none"
              />
              <button
                type="submit"
                disabled={testing}
                className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-4 py-2 text-xs font-bold text-[#041019] transition hover:brightness-110 disabled:opacity-50"
              >
                <RefreshCw
                  className={`h-3.5 w-3.5 ${testing ? 'animate-spin' : ''}`}
                />
                Save & Test /health
              </button>
            </div>
            {savedNotice && (
              <p className="mt-1.5 inline-flex items-center gap-1 text-xs text-emerald-800">
                <CheckCircle2 className="h-3.5 w-3.5" />
                API base URL updated and health check triggered.
              </p>
            )}
          </div>
        </form>

        {/* Backend Health Card */}
        <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-2 text-xs">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-slate-800">
              FastAPI Health Status (`GET /health`)
            </span>
            <span
              className={`terra-pill ${
                backendHealth.reachable
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                  : 'border-amber-200 bg-amber-50 text-amber-800'
              }`}
            >
              {backendHealth.reachable ? 'Reachable' : 'Offline / Unreachable'}
            </span>
          </div>
          <div className="text-slate-600">
            Service: <strong className="text-slate-800">{backendHealth.service || 'TerraSpectra API'}</strong> • Version:{' '}
            <strong className="text-slate-800">{backendHealth.version || 'N/A'}</strong>
          </div>
          <div className="text-[11px] text-slate-500">
            Confirmed FastAPI endpoints in repository: <code>GET /health</code>,{' '}
            <code>POST /api/v1/upload</code>, <code>GET /api/v1/files/{'{file_id}'}</code>.
          </div>
        </div>

        {/* Mode Toggles */}
        <div className="space-y-3 pt-1">
          <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 bg-white p-3.5">
            <div>
              <div className="text-xs font-bold text-slate-900">
                Demo Data Mode
              </div>
              <div className="text-[11px] text-slate-600">
                Uses local mock GeoJSON farms, predictions, and analytics when backend endpoints are pending
              </div>
            </div>
            <input
              type="checkbox"
              checked={demoMode}
              onChange={(e) => onChangeDemoMode(e.target.checked)}
              className="h-4 w-4 accent-emerald-500"
            />
          </label>

          <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 bg-white p-3.5">
            <div>
              <div className="text-xs font-bold text-slate-900">
                Automatic API Refresh
              </div>
              <div className="text-[11px] text-slate-600">
                Periodically checks backend health and requests farm data. It does not create new sensor readings.
              </div>
            </div>
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => onChangeAutoRefresh(e.target.checked)}
              className="h-4 w-4 accent-emerald-500"
            />
          </label>

          <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-3.5">
            <div>
              <div className="text-xs font-bold text-slate-900">
                Refresh Interval
              </div>
              <div className="text-[11px] text-slate-600">
                Interval between backend health and farm-data checks
              </div>
            </div>
            <select
              value={refreshIntervalSec}
              onChange={(e) => onChangeRefreshIntervalSec(Number(e.target.value))}
              className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-900 focus:outline-none"
            >
              <option value={5}>5 seconds</option>
              <option value={10}>10 seconds</option>
              <option value={30}>30 seconds</option>
              <option value={60}>60 seconds</option>
            </select>
          </div>
        </div>
      </div>

      {/* Environment & GIS Configuration Summary */}
      <div className="terra-card p-5 space-y-4 lg:col-span-5">
        <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
          <Settings2 className="h-5 w-5 text-emerald-700" />
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              Environment & Security Checklist
            </h3>
            <p className="text-xs text-slate-600">
              Runtime configuration verified without hardcoded secrets
            </p>
          </div>
        </div>

        <div className="space-y-3 text-xs">
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-slate-600">Mapbox Access Token (`VITE_MAPBOX_TOKEN`)</div>
            <div className="mt-1 font-semibold text-slate-900">
              {mapboxConfigured
                ? 'Configured via environment variable'
                : 'Not set — using built-in open Satellite & Dark GIS basemaps'}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-slate-600">Active Branch</div>
            <div className="mt-1 font-mono font-semibold text-emerald-800">
              feature/pavani-gis-dashboard
            </div>
          </div>

          <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5">
            <div className="flex items-center gap-2 font-semibold text-emerald-800">
              <ShieldCheck className="h-4 w-4" />
              <span>Data Transparency Policy</span>
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-700">
              Farm coordinates, GeoJSON boundaries, disease probabilities, heatmaps, and model metrics currently shown by this dashboard are synthetic demonstration data. The backend health check and uploaded-file metadata are real API responses. Validated ML inference and live farm monitoring are not yet available.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
