import React from 'react';
import { Info } from 'lucide-react';

export const MapLegend: React.FC = () => {
  return (
    <div className="pointer-events-auto absolute bottom-3 left-3 z-20 max-w-xs rounded-xl border border-[#1d344e] bg-[#07111e]/92 p-3 shadow-xl backdrop-blur-md">
      <div className="mb-2 flex items-center justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-200">
          Spectral Health & Risk Legend
        </span>
        <span className="inline-flex items-center gap-1 rounded-md border border-amber-500/35 bg-amber-500/10 px-1.5 py-0.5 text-[9px] font-semibold text-amber-300">
          <Info className="h-2.5 w-2.5" />
          DEMO GEOJSON
        </span>
      </div>

      {/* Zone classes */}
      <div className="grid grid-cols-3 gap-2 text-[11px] text-slate-300">
        <div className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500" />
          <span>Healthy</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-amber-500" />
          <span>Stressed</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-rose-500" />
          <span>Affected</span>
        </div>
      </div>

      {/* Heatmap continuous gradient */}
      <div className="mt-2.5 space-y-1">
        <div className="flex items-center justify-between text-[10px] text-slate-400">
          <span>Disease Intensity</span>
          <span>Low → Critical</span>
        </div>
        <div className="h-2 w-full rounded-full bg-gradient-to-r from-emerald-500 via-yellow-400 via-orange-500 to-rose-500" />
        <div className="flex justify-between text-[9px] font-medium text-slate-400">
          <span>Low</span>
          <span>Moderate</span>
          <span>High</span>
          <span>Critical</span>
        </div>
      </div>
    </div>
  );
};
