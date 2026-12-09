import React from 'react';
import { ArrowRight, ShieldAlert } from 'lucide-react';
import { computeCropHealthDistribution, computeRiskDistribution } from '../data/mockAnalytics';
import { DEMO_HISTORICAL_TIMELINE } from '../data/mockHistoricalData';
import { BackendHealthStatus } from '../services/api';
import { FarmRecord, HeatmapPoint, NavPage, TileMarker } from '../types/farm';
import { getRiskBadgeClasses, getRiskLabel } from '../utils/formatters';
import { CropHealthChart } from '../components/charts/CropHealthChart';
import { DiseaseRiskChart } from '../components/charts/DiseaseRiskChart';
import { FarmRiskBarChart } from '../components/charts/FarmRiskBarChart';
import { HistoricalTrendChart } from '../components/charts/HistoricalTrendChart';
import { ExecutiveDashboard } from '../components/dashboard/ExecutiveDashboard';
import { MonitoringStatus } from '../components/dashboard/MonitoringStatus';
import { FarmMap } from '../components/maps/FarmMap';

interface DashboardPageProps {
  farms: FarmRecord[];
  totalFarmCount: number;
  heatmapPoints: HeatmapPoint[];
  tileMarkers: TileMarker[];
  selectedFarmId: string;
  onSelectFarm: (farmId: string) => void;
  onNavigate: (page: NavPage) => void;
  demoMode: boolean;
  autoRefresh: boolean;
  onToggleAutoRefresh: () => void;
  lastUpdated: string;
  onManualRefresh: () => void;
  backendHealth: BackendHealthStatus;
  telemetryTick: number;
  dateRange: string;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  farms,
  totalFarmCount,
  heatmapPoints,
  tileMarkers,
  selectedFarmId,
  onSelectFarm,
  onNavigate,
  demoMode,
  autoRefresh,
  onToggleAutoRefresh,
  lastUpdated,
  onManualRefresh,
  backendHealth,
  telemetryTick,
  dateRange,
}) => {
  const healthDist = computeCropHealthDistribution(farms);
  const riskDist = computeRiskDistribution(farms);
  const trendSlice =
    dateRange === '7d'
      ? DEMO_HISTORICAL_TIMELINE.slice(-2)
      : dateRange === '30d'
        ? DEMO_HISTORICAL_TIMELINE.slice(-4)
        : DEMO_HISTORICAL_TIMELINE;

  return (
    <div className="space-y-6">
      <MonitoringStatus
        demoMode={demoMode}
        autoRefresh={autoRefresh}
        onToggleAutoRefresh={onToggleAutoRefresh}
        lastUpdated={lastUpdated}
        onManualRefresh={onManualRefresh}
        backendHealth={backendHealth}
        filteredCount={farms.length}
        totalCount={totalFarmCount}
      />

      <ExecutiveDashboard
        farms={farms}
        telemetryTick={telemetryTick}
        dateRange={dateRange}
      />

      {/* Central GIS Map + Priority Risk Watchlist */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="xl:col-span-8">
          <FarmMap
            farms={farms}
            heatmapPoints={heatmapPoints}
            tileMarkers={tileMarkers}
            selectedFarmId={selectedFarmId}
            onSelectFarm={onSelectFarm}
            onOpenPredictionPage={(id) => {
              onSelectFarm(id);
              onNavigate('prediction');
            }}
            heightClass="h-[520px]"
          />
        </div>

        <div className="space-y-6 xl:col-span-4">
          <DiseaseRiskChart data={riskDist} />

          <div className="terra-card p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-amber-400" />
                <h3 className="text-sm font-bold text-white">
                  Plot Risk Watchlist (Demo)
                </h3>
              </div>
              <button
                type="button"
                onClick={() => onNavigate('prediction')}
                className="inline-flex items-center gap-1 text-xs font-semibold text-cyan-300 hover:text-cyan-200"
              >
                Full Report <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
              {farms.map((farm) => (
                <button
                  key={farm.id}
                  type="button"
                  onClick={() => onSelectFarm(farm.id)}
                  className={`w-full rounded-xl border p-2.5 text-left transition ${
                    selectedFarmId === farm.id
                      ? 'border-emerald-500/50 bg-emerald-500/10'
                      : 'border-[#1d344e] bg-[#08121f] hover:border-cyan-500/40'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate text-xs font-semibold text-white">
                      {farm.name}
                    </span>
                    <span
                      className={`terra-pill text-[10px] ${getRiskBadgeClasses(
                        farm.riskLevel
                      )}`}
                    >
                      {getRiskLabel(farm.riskLevel)}
                    </span>
                  </div>
                  <div className="mt-1 flex items-center justify-between text-[11px] text-slate-400">
                    <span>{farm.cropType}</span>
                    <span className="font-mono text-amber-300">
                      {farm.diseaseProbability}% risk • {farm.totalAcreage} ac
                    </span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Analytics Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <CropHealthChart data={healthDist} />
        <FarmRiskBarChart farms={farms} mode="probability-horizontal" />
        <HistoricalTrendChart snapshots={trendSlice} />
      </div>
    </div>
  );
};
