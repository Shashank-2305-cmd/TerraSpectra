import React from 'react';
import {
  Compass,
  Eye,
  Layers,
  Minus,
  Plus,
  RotateCw,
  Satellite,
} from 'lucide-react';
import { MapStyleMode } from '../../types/farm';
import { LayerVisibilityState } from './FarmBoundaryLayer';

interface MapControlsProps {
  mapStyle: MapStyleMode;
  onChangeMapStyle: (style: MapStyleMode) => void;
  visibility: LayerVisibilityState;
  onToggleLayer: (key: keyof LayerVisibilityState) => void;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onResetView: () => void;
  onTiltToggle: () => void;
  is3DTilt: boolean;
}

const LAYER_LABELS: { key: keyof LayerVisibilityState; label: string }[] = [
  { key: 'boundaries', label: 'Farm Boundaries' },
  { key: 'cropZones', label: 'Crop Health Zones' },
  { key: 'heatmap', label: 'Disease Heatmap' },
  { key: 'markers', label: 'Tile Markers' },
  { key: 'arcs', label: 'Telemetry Arcs' },
  { key: 'extrude3D', label: '3D Risk Extrusion' },
];

export const MapControls: React.FC<MapControlsProps> = ({
  mapStyle,
  onChangeMapStyle,
  visibility,
  onToggleLayer,
  onZoomIn,
  onZoomOut,
  onResetView,
  onTiltToggle,
  is3DTilt,
}) => {
  return (
    <div className="pointer-events-none absolute right-3 top-3 z-20 flex flex-col items-end gap-2.5">
      {/* Basemap Style Selector */}
      <div className="pointer-events-auto flex items-center gap-1 rounded-xl border border-slate-200 bg-white/95 p-1 shadow-xl backdrop-blur-md">
        <Satellite className="ml-1.5 mr-1 h-3.5 w-3.5 text-cyan-700" />
        {(
          [
            { id: 'satellite', label: 'Satellite' },
            { id: 'dark-terrain', label: 'Dark GIS' },
            { id: 'hybrid', label: 'Terrain' },
          ] as { id: MapStyleMode; label: string }[]
        ).map((mode) => (
          <button
            key={mode.id}
            type="button"
            onClick={() => onChangeMapStyle(mode.id)}
            className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
              mapStyle === mode.id
                ? 'bg-emerald-500/25 text-emerald-800 ring-1 ring-emerald-500/40'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            {mode.label}
          </button>
        ))}
      </div>

      {/* Navigation Buttons */}
      <div className="pointer-events-auto flex flex-col gap-1 rounded-xl border border-slate-200 bg-white/95 p-1 shadow-xl backdrop-blur-md">
        <button
          type="button"
          onClick={onZoomIn}
          title="Zoom In"
          className="rounded-lg p-1.5 text-slate-700 transition hover:bg-slate-100 hover:text-slate-900"
        >
          <Plus className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={onZoomOut}
          title="Zoom Out"
          className="rounded-lg p-1.5 text-slate-700 transition hover:bg-slate-100 hover:text-slate-900"
        >
          <Minus className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={onTiltToggle}
          title="Toggle 3D Pitch & Rotation"
          className={`rounded-lg p-1.5 transition ${
            is3DTilt
              ? 'bg-cyan-500/20 text-cyan-800'
              : 'text-slate-700 hover:bg-slate-100 hover:text-slate-900'
          }`}
        >
          <RotateCw className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={onResetView}
          title="Reset Camera & Bearing"
          className="rounded-lg p-1.5 text-slate-700 transition hover:bg-slate-100 hover:text-slate-900"
        >
          <Compass className="h-4 w-4" />
        </button>
      </div>

      {/* Layer Visibility Panel */}
      <div className="pointer-events-auto w-48 rounded-xl border border-slate-200 bg-white/95 p-3 shadow-xl backdrop-blur-md">
        <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-700">
          <Layers className="h-3.5 w-3.5 text-emerald-700" />
          <span>GIS Layers</span>
        </div>
        <div className="space-y-1.5">
          {LAYER_LABELS.map(({ key, label }) => (
            <label
              key={key}
              className="flex cursor-pointer items-center justify-between rounded-lg px-1.5 py-1 text-xs text-slate-700 transition hover:bg-slate-100"
            >
              <span className="flex items-center gap-1.5">
                <Eye
                  className={`h-3 w-3 ${
                    visibility[key] ? 'text-emerald-700' : 'text-slate-600'
                  }`}
                />
                {label}
              </span>
              <input
                type="checkbox"
                checked={visibility[key]}
                onChange={() => onToggleLayer(key)}
                className="h-3.5 w-3.5 accent-emerald-500"
              />
            </label>
          ))}
        </div>
      </div>
    </div>
  );
};
