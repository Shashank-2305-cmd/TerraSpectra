import React from 'react';
import { FarmMap } from '../components/maps/FarmMap';
import { FarmRecord, HeatmapPoint, NavPage, TileMarker } from '../types/farm';
import { getRiskBadgeClasses, getRiskLabel } from '../utils/formatters';

interface GISMonitoringPageProps {
  farms: FarmRecord[];
  heatmapPoints: HeatmapPoint[];
  tileMarkers: TileMarker[];
  selectedFarmId: string;
  onSelectFarm: (farmId: string) => void;
  onNavigate: (page: NavPage) => void;
}

export const GISMonitoringPage: React.FC<GISMonitoringPageProps> = ({
  farms,
  heatmapPoints,
  tileMarkers,
  selectedFarmId,
  onSelectFarm,
  onNavigate,
}) => {
  return (
    <div className="space-y-6">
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
        heightClass="h-[640px]"
      />

      {/* Interactive Farm Boundary Directory */}
      <div className="terra-card p-4">
        <div className="mb-3 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white">
              Registered GeoJSON Farm Polygons (Demo Coordinates)
            </h3>
            <p className="text-xs text-slate-400">
              Click any plot to fly the map camera and inspect spectral sub-zones
            </p>
          </div>
          <span className="terra-pill border-amber-500/35 bg-amber-500/10 text-amber-300">
            {farms.length} Active Polygons
          </span>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {farms.map((farm) => (
            <button
              key={farm.id}
              type="button"
              onClick={() => onSelectFarm(farm.id)}
              className={`rounded-xl border p-3.5 text-left transition ${
                selectedFarmId === farm.id
                  ? 'border-emerald-500/60 bg-emerald-500/10 shadow-glow'
                  : 'border-[#1d344e] bg-[#08121f] hover:border-cyan-500/40'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="truncate text-xs font-bold text-white">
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
              <div className="mt-1.5 text-[11px] text-slate-400">
                {farm.cropType} • {farm.totalAcreage} ac • Centroid:{' '}
                <span className="font-mono text-slate-300">
                  {farm.centroid[1].toFixed(3)}, {farm.centroid[0].toFixed(3)}
                </span>
              </div>
              <div className="mt-2 flex items-center justify-between text-xs">
                <span className="text-emerald-300">
                  Health: <strong>{farm.healthIndex}</strong>
                </span>
                <span className="text-amber-300">
                  Risk: <strong>{farm.diseaseProbability}%</strong>
                </span>
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
