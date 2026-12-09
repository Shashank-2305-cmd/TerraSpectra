import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Bell,
  Calendar,
  Clock,
  Filter,
  Menu,
  Pause,
  Play,
  Radio,
  Search,
  UserCircle2,
} from 'lucide-react';
import { FarmRecord, NavPage } from '../../types/farm';
import { formatLiveTimestamp, getRiskBadgeClasses } from '../../utils/formatters';

interface TopbarProps {
  activePage: NavPage;
  searchQuery: string;
  onSearchChange: (value: string) => void;
  selectedRegion: string;
  onRegionChange: (region: string) => void;
  regions: string[];
  selectedFarmId: string;
  onFarmSelect: (farmId: string) => void;
  farms: FarmRecord[];
  dateRange: string;
  onDateRangeChange: (range: string) => void;
  autoRefresh: boolean;
  onToggleAutoRefresh: () => void;
  demoMode: boolean;
  backendReachable: boolean;
  onOpenMobileMenu: () => void;
  onNavigate: (page: NavPage) => void;
}

const PAGE_TITLES: Record<NavPage, { title: string; subtitle: string }> = {
  dashboard: {
    title: 'Executive Dashboard',
    subtitle: 'Hyperspectral crop intelligence & regional risk overview',
  },
  gis: {
    title: 'GIS Monitoring',
    subtitle: 'Interactive Mapbox + Deck.gl farm boundaries & disease heatmap',
  },
  prediction: {
    title: 'Disease Prediction',
    subtitle: 'Farm-level pathogen forecasting & confidence breakdown',
  },
  analytics: {
    title: 'Crop Health Analytics',
    subtitle: 'Vegetation health indices, severity & acreage comparisons',
  },
  upload: {
    title: 'Hyperspectral Upload',
    subtitle: 'Ingest GeoTIFF / HDF5 cubes into the FastAPI analysis pipeline',
  },
  historical: {
    title: 'Historical Analysis',
    subtitle: 'Multi-week crop health progression & temporal risk playback',
  },
  model: {
    title: 'Model Performance',
    subtitle: 'Hybrid 3D-CNN + Vision Transformer evaluation benchmarks',
  },
  settings: {
    title: 'Platform Settings',
    subtitle: 'Backend API integration, demo mode & telemetry preferences',
  },
};

export const Topbar: React.FC<TopbarProps> = ({
  activePage,
  searchQuery,
  onSearchChange,
  selectedRegion,
  onRegionChange,
  regions,
  selectedFarmId,
  onFarmSelect,
  farms,
  dateRange,
  onDateRangeChange,
  autoRefresh,
  onToggleAutoRefresh,
  demoMode,
  backendReachable,
  onOpenMobileMenu,
  onNavigate,
}) => {
  const [now, setNow] = useState<Date>(() => new Date());
  const [showNotifications, setShowNotifications] = useState(false);

  useEffect(() => {
    const id = window.setInterval(() => {
      setNow(new Date());
    }, 1000);
    return () => window.clearInterval(id);
  }, []);

  const pageMeta = PAGE_TITLES[activePage];
  const alertFarms = farms.filter(
    (f) => f.riskLevel === 'critical' || f.riskLevel === 'high'
  );

  return (
    <header className="sticky top-0 z-30 border-b border-[#1a3048] bg-[#07111e]/90 px-4 py-3 backdrop-blur-xl lg:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        {/* Left: Mobile toggle + Page Title */}
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onOpenMobileMenu}
            className="rounded-xl border border-[#1d344e] bg-[#0d1c2e] p-2 text-slate-300 hover:border-emerald-500/40 hover:text-white lg:hidden"
            aria-label="Open navigation menu"
          >
            <Menu className="h-5 w-5" />
          </button>

          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-white sm:text-xl">
                {pageMeta.title}
              </h1>
              <span
                className={`terra-pill ${
                  demoMode
                    ? 'border-amber-500/35 bg-amber-500/10 text-amber-300'
                    : backendReachable
                      ? 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300'
                      : 'border-cyan-500/35 bg-cyan-500/10 text-cyan-300'
                }`}
              >
                {demoMode
                  ? 'Demo Data Mode'
                  : backendReachable
                    ? 'FastAPI Connected'
                    : 'Fallback Demo Mode'}
              </span>
            </div>
            <p className="hidden text-xs text-slate-400 sm:block">
              {pageMeta.subtitle}
            </p>
          </div>
        </div>

        {/* Right: Search, Filters, Live Clock, Notifications, Profile */}
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Global Search */}
          <div className="relative hidden md:block">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder="Search farm, crop, disease..."
              className="w-52 rounded-xl border border-[#1d344e] bg-[#0b1726] py-1.5 pl-9 pr-3 text-xs text-slate-100 placeholder-slate-500 transition focus:border-emerald-500/60 focus:outline-none focus:ring-1 focus:ring-emerald-500/40 xl:w-60"
            />
          </div>

          {/* Region / Farm Selector */}
          <div className="flex items-center gap-1.5 rounded-xl border border-[#1d344e] bg-[#0b1726] px-2.5 py-1.5">
            <Filter className="h-3.5 w-3.5 text-emerald-400" />
            <select
              aria-label="Filter by region"
              value={selectedRegion}
              onChange={(e) => onRegionChange(e.target.value)}
              className="bg-transparent text-xs font-medium text-slate-200 focus:outline-none"
            >
              <option value="all" className="bg-[#0b1726]">
                All Regions
              </option>
              {regions.map((region) => (
                <option key={region} value={region} className="bg-[#0b1726]">
                  {region}
                </option>
              ))}
            </select>
          </div>

          <div className="hidden items-center gap-1.5 rounded-xl border border-[#1d344e] bg-[#0b1726] px-2.5 py-1.5 sm:flex">
            <select
              aria-label="Select farm"
              value={selectedFarmId}
              onChange={(e) => onFarmSelect(e.target.value)}
              className="max-w-[165px] truncate bg-transparent text-xs font-medium text-slate-200 focus:outline-none"
            >
              <option value="all" className="bg-[#0b1726]">
                All Demo Plots ({farms.length})
              </option>
              {farms.map((farm) => (
                <option key={farm.id} value={farm.id} className="bg-[#0b1726]">
                  {farm.name}
                </option>
              ))}
            </select>
          </div>

          {/* Date Range */}
          <div className="hidden items-center gap-1.5 rounded-xl border border-[#1d344e] bg-[#0b1726] px-2.5 py-1.5 xl:flex">
            <Calendar className="h-3.5 w-3.5 text-cyan-400" />
            <select
              aria-label="Select date range"
              value={dateRange}
              onChange={(e) => onDateRangeChange(e.target.value)}
              className="bg-transparent text-xs font-medium text-slate-200 focus:outline-none"
            >
              <option value="7d" className="bg-[#0b1726]">
                Last 7 Days
              </option>
              <option value="30d" className="bg-[#0b1726]">
                Last 30 Days
              </option>
              <option value="season" className="bg-[#0b1726]">
                Full Season (8 Wks)
              </option>
            </select>
          </div>

          {/* Live Monitoring & Auto-refresh */}
          <button
            type="button"
            onClick={onToggleAutoRefresh}
            title="Toggle automatic telemetry refresh"
            className={`hidden items-center gap-1.5 rounded-xl border px-2.5 py-1.5 text-xs font-medium transition sm:flex ${
              autoRefresh
                ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                : 'border-[#1d344e] bg-[#0b1726] text-slate-400 hover:text-slate-200'
            }`}
          >
            <Radio
              className={`h-3.5 w-3.5 ${
                autoRefresh ? 'animate-pulse text-emerald-400' : 'text-slate-500'
              }`}
            />
            <span>{autoRefresh ? 'Live' : 'Paused'}</span>
            {autoRefresh ? (
              <Pause className="h-3 w-3 opacity-75" />
            ) : (
              <Play className="h-3 w-3 opacity-75" />
            )}
          </button>

          {/* Live Clock */}
          <div className="hidden items-center gap-1.5 rounded-xl border border-[#1d344e] bg-[#0b1726] px-2.5 py-1.5 font-mono text-[11px] text-cyan-300 2xl:flex">
            <Clock className="h-3.5 w-3.5 text-cyan-400" />
            <span>{formatLiveTimestamp(now)}</span>
          </div>

          {/* Notifications */}
          <div className="relative">
            <button
              type="button"
              onClick={() => setShowNotifications((p) => !p)}
              className="relative rounded-xl border border-[#1d344e] bg-[#0b1726] p-2 text-slate-300 transition hover:border-emerald-500/40 hover:text-white"
              aria-label="View alerts"
            >
              <Bell className="h-4 w-4" />
              {alertFarms.length > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-amber-500 text-[10px] font-bold text-slate-950">
                  {alertFarms.length}
                </span>
              )}
            </button>

            {showNotifications && (
              <div className="absolute right-0 mt-2 w-80 rounded-2xl border border-[#1d344e] bg-[#0b1726] p-3 shadow-2xl shadow-black/60">
                <div className="mb-2 flex items-center justify-between border-b border-[#1a3048] pb-2">
                  <span className="text-xs font-semibold text-white">
                    Spectral Risk Alerts (Demo)
                  </span>
                  <button
                    type="button"
                    onClick={() => setShowNotifications(false)}
                    className="text-[11px] text-slate-400 hover:text-white"
                  >
                    Close
                  </button>
                </div>
                <div className="max-h-64 space-y-2 overflow-y-auto">
                  {alertFarms.map((farm) => (
                    <button
                      key={farm.id}
                      type="button"
                      onClick={() => {
                        onFarmSelect(farm.id);
                        onNavigate('prediction');
                        setShowNotifications(false);
                      }}
                      className="w-full rounded-xl border border-[#1a3048] bg-[#0f1e30] p-2.5 text-left transition hover:border-amber-500/40"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="flex items-center gap-1.5 text-xs font-semibold text-white">
                          <AlertTriangle className="h-3.5 w-3.5 text-amber-400" />
                          {farm.name}
                        </span>
                        <span
                          className={`terra-pill text-[10px] ${getRiskBadgeClasses(
                            farm.riskLevel
                          )}`}
                        >
                          {farm.riskLevel.toUpperCase()}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-400">
                        {farm.predictedDisease} • {farm.diseaseProbability}% risk
                      </p>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* User Profile */}
          <button
            type="button"
            onClick={() => onNavigate('settings')}
            className="flex items-center gap-2 rounded-xl border border-[#1d344e] bg-[#0b1726] px-2.5 py-1.5 text-left transition hover:border-cyan-500/40"
          >
            <UserCircle2 className="h-5 w-5 text-emerald-400" />
            <div className="hidden text-xs lg:block">
              <div className="font-semibold leading-none text-slate-100">
                GIS Engineer
              </div>
              <div className="mt-0.5 text-[10px] leading-none text-slate-400">
                Member 4
              </div>
            </div>
          </button>
        </div>
      </div>

      {/* Mobile Search Row */}
      <div className="mt-2.5 flex items-center gap-2 md:hidden">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search farm, crop, disease..."
            className="w-full rounded-xl border border-[#1d344e] bg-[#0b1726] py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder-slate-500 focus:border-emerald-500/60 focus:outline-none"
          />
        </div>
        <div className="flex items-center gap-1 rounded-xl border border-[#1d344e] bg-[#0b1726] px-2 py-1.5 font-mono text-[10px] text-cyan-300">
          <Clock className="h-3 w-3" />
          <span>{now.toLocaleTimeString([], { hour12: false })}</span>
        </div>
      </div>
    </header>
  );
};
