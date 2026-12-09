import React from 'react';
import { HeatmapLayer } from '@deck.gl/aggregation-layers';
import { Pause, Play, Radio, RotateCcw } from 'lucide-react';
import { HeatmapPoint } from '../../types/farm';

export const SIMULATION_TIME_LABELS = [
  'T+00h (Baseline Scan)',
  'T+12h (Early Moisture Shift)',
  'T+24h (Red-Edge Divergence)',
  'T+36h (Pre-Symptomatic Spread)',
  'T+48h (Chlorophyll Decline)',
  'T+60h (Canopy Stress Peak)',
  'T+72h (Outbreak Expansion)',
  'Live Now (Current Window)',
];

// Green -> Yellow -> Orange -> Red
const HEATMAP_COLOR_RANGE: [number, number, number, number][] = [
  [16, 185, 129, 165],
  [132, 204, 22, 190],
  [250, 204, 21, 210],
  [249, 115, 22, 225],
  [239, 68, 68, 245],
];

export function buildAnimatedDiseaseHeatmapLayer(
  points: HeatmapPoint[],
  frameIndex: number,
  blendProgress: number,
  intensityMultiplier = 1
) {
  const safeFrame = frameIndex % 8;
  const nextFrame = (safeFrame + 1) % 8;

  return new HeatmapLayer<HeatmapPoint>({
    id: 'animated-disease-risk-heatmap',
    data: points,
    pickable: false,
    radiusPixels: 54,
    intensity: 1.45,
    threshold: 0.06,
    colorRange: HEATMAP_COLOR_RANGE,
    getPosition: (d) => d.coordinates,
    getWeight: (d) => {
      const curr = d.frameIntensities[safeFrame] ?? d.baseIntensity;
      const next = d.frameIntensities[nextFrame] ?? d.baseIntensity;
      const interpolated = curr + (next - curr) * blendProgress;
      return Math.max(0.05, interpolated * intensityMultiplier);
    },
    updateTriggers: {
      getWeight: [safeFrame, Math.round(blendProgress * 10), intensityMultiplier],
    },
  });
}

interface HeatmapControlBarProps {
  isPlaying: boolean;
  onTogglePlay: () => void;
  speed: number;
  onChangeSpeed: (speed: number) => void;
  onReset: () => void;
  frameIndex: number;
  simulationLabel?: string;
}

export const DiseaseHeatmapControls: React.FC<HeatmapControlBarProps> = ({
  isPlaying,
  onTogglePlay,
  speed,
  onChangeSpeed,
  onReset,
  frameIndex,
  simulationLabel,
}) => {
  const label =
    simulationLabel ||
    SIMULATION_TIME_LABELS[frameIndex % SIMULATION_TIME_LABELS.length];

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#1d344e] bg-[#08121f]/95 px-3.5 py-2.5 backdrop-blur-md">
      <div className="flex items-center gap-2.5">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/35 bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-300">
          <Radio
            className={`h-3 w-3 ${isPlaying ? 'animate-pulse text-emerald-400' : ''}`}
          />
          {isPlaying ? 'Live Simulation' : 'Simulation Paused'}
        </span>

        <div className="text-xs text-slate-300">
          <span className="text-slate-500">Sim Time: </span>
          <span className="font-mono font-medium text-cyan-300">{label}</span>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={onTogglePlay}
          className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3 py-1 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-500/25"
        >
          {isPlaying ? (
            <>
              <Pause className="h-3.5 w-3.5" />
              Pause
            </>
          ) : (
            <>
              <Play className="h-3.5 w-3.5" />
              Play
            </>
          )}
        </button>

        <div className="flex items-center rounded-lg border border-[#1d344e] bg-[#0b1726] p-0.5">
          {[0.5, 1, 2].map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => onChangeSpeed(s)}
              className={`rounded-md px-2 py-0.5 font-mono text-[11px] font-medium transition ${
                speed === s
                  ? 'bg-cyan-500/25 text-cyan-300'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              {s}x
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={onReset}
          className="inline-flex items-center gap-1 rounded-lg border border-[#1d344e] bg-[#0b1726] px-2.5 py-1 text-xs font-medium text-slate-300 transition hover:border-cyan-500/40 hover:text-white"
          title="Reset simulation to baseline"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Reset
        </button>
      </div>
    </div>
  );
};
