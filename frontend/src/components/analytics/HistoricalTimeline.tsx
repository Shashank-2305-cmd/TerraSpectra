import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Calendar,
  ChevronLeft,
  ChevronRight,
  Pause,
  Play,
  RotateCcw,
} from 'lucide-react';
import { DEMO_HEATMAP_POINTS, DEMO_TILE_MARKERS } from '../../data/mockFarms';
import { DEMO_HISTORICAL_TIMELINE } from '../../data/mockHistoricalData';
import { useHistoricalPlayback } from '../../hooks/useHistoricalPlayback';
import { FarmRecord } from '../../types/farm';
import { getRiskBadgeClasses } from '../../utils/formatters';
import { HistoricalTrendChart } from '../charts/HistoricalTrendChart';
import { FarmMap } from '../maps/FarmMap';

interface HistoricalTimelineProps {
  farms: FarmRecord[];
  selectedFarmId: string;
  onSelectFarm: (farmId: string) => void;
}

export const HistoricalTimeline: React.FC<HistoricalTimelineProps> = ({
  farms,
  selectedFarmId,
  onSelectFarm,
}) => {
  const snapshots = DEMO_HISTORICAL_TIMELINE;
  const {
    currentStep,
    setCurrentStep,
    isPlaying,
    speedMs,
    setSpeedMs,
    togglePlay,
    nextStep,
    prevStep,
    resetToLatest,
  } = useHistoricalPlayback(snapshots.length, snapshots.length - 1);

  const activeSnap = snapshots[currentStep] ?? snapshots[snapshots.length - 1];

  // Produce farms adjusted to the active historical snapshot so the Map and comparison react in sync
  const adjustedFarms: FarmRecord[] = farms.map((farm) => {
    const fSnap = activeSnap.farmSnapshots.find((s) => s.farmId === farm.id);
    if (!fSnap) return farm;
    return {
      ...farm,
      healthIndex: fSnap.healthIndex,
      diseaseProbability: fSnap.diseaseProbability,
      severityScore: fSnap.severityScore,
      riskLevel: fSnap.riskLevel,
    };
  });

  const comparisonChartData = adjustedFarms.map((f) => ({
    name: f.name.replace('Demo Plot ', 'Plot '),
    healthIndex: f.healthIndex,
    diseaseRisk: f.diseaseProbability,
  }));

  return (
    <div className="space-y-6">
      {/* Timeline Control Deck */}
      <div className="terra-card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Historical Crop Health Progression
            </h2>
            <p className="text-xs text-slate-600">
              Scrub or animate across 8 weekly demo snapshots to update KPIs, heatmap intensity, and farm comparison
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5">
              <Calendar className="h-3.5 w-3.5 text-cyan-700" />
              <select
                aria-label="Select historical date"
                value={currentStep}
                onChange={(e) => setCurrentStep(Number(e.target.value))}
                className="bg-transparent text-xs font-medium text-slate-900 focus:outline-none"
              >
                {snapshots.map((s) => (
                  <option
                    key={s.stepIndex}
                    value={s.stepIndex}
                    className="bg-white"
                  >
                    {s.date} — {s.label}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={prevStep}
              disabled={currentStep === 0}
              className="rounded-lg border border-slate-200 bg-white p-2 text-slate-700 hover:border-cyan-300 hover:text-slate-900 disabled:opacity-40"
              title="Previous Snapshot"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>

            <button
              type="button"
              onClick={togglePlay}
              className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100"
            >
              {isPlaying ? (
                <>
                  <Pause className="h-3.5 w-3.5" />
                  Pause
                </>
              ) : (
                <>
                  <Play className="h-3.5 w-3.5" />
                  Play Timeline
                </>
              )}
            </button>

            <button
              type="button"
              onClick={nextStep}
              disabled={currentStep === snapshots.length - 1}
              className="rounded-lg border border-slate-200 bg-white p-2 text-slate-700 hover:border-cyan-300 hover:text-slate-900 disabled:opacity-40"
              title="Next Snapshot"
            >
              <ChevronRight className="h-4 w-4" />
            </button>

            <select
              aria-label="Playback speed"
              value={speedMs}
              onChange={(e) => setSpeedMs(Number(e.target.value))}
              className="rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-700 focus:outline-none"
            >
              <option value={2000}>0.5x</option>
              <option value={1400}>1x</option>
              <option value={750}>2x</option>
            </select>

            <button
              type="button"
              onClick={resetToLatest}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 hover:text-slate-900"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Latest
            </button>
          </div>
        </div>

        {/* Interactive Slider */}
        <div className="space-y-2">
          <input
            type="range"
            min={0}
            max={snapshots.length - 1}
            step={1}
            value={currentStep}
            onChange={(e) => setCurrentStep(Number(e.target.value))}
            aria-label="Historical crop health timeline slider"
            className="w-full cursor-pointer accent-emerald-400"
          />
          <div className="flex justify-between text-[10px] font-mono text-slate-600">
            {snapshots.map((s) => (
              <button
                key={s.stepIndex}
                type="button"
                onClick={() => setCurrentStep(s.stepIndex)}
                className={`hidden sm:inline transition ${
                  s.stepIndex === currentStep
                    ? 'font-bold text-cyan-300'
                    : 'hover:text-slate-200'
                }`}
              >
                {s.date.slice(5)}
              </button>
            ))}
          </div>
        </div>

        {/* Synchronized Snapshot KPI Strip */}
        <div className="grid grid-cols-2 gap-3 pt-1 md:grid-cols-5">
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-[11px] text-slate-600">Snapshot Date</div>
            <div className="mt-1 font-mono text-base font-bold text-cyan-300">
              {activeSnap.date}
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-[11px] text-slate-600">Avg Crop Health</div>
            <div className="mt-1 font-mono text-base font-bold text-emerald-800">
              {activeSnap.averageHealthIndex} / 100
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-[11px] text-slate-600">Healthy Area</div>
            <div className="mt-1 font-mono text-base font-bold text-emerald-700">
              {activeSnap.healthyArea} ac ({activeSnap.healthyPercentage}%)
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-[11px] text-slate-600">Stressed Area</div>
            <div className="mt-1 font-mono text-base font-bold text-amber-800">
              {activeSnap.stressedArea} ac ({activeSnap.stressedPercentage}%)
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-[11px] text-slate-600">Affected Area</div>
            <div className="mt-1 font-mono text-base font-bold text-rose-300">
              {activeSnap.diseasedArea} ac ({activeSnap.diseasedPercentage}%)
            </div>
          </div>
        </div>
      </div>

      {/* Synchronized Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <HistoricalTrendChart
          snapshots={snapshots}
          activeStepIndex={currentStep}
        />

        <div className="terra-card flex flex-col p-4">
          <div className="mb-3">
            <h3 className="text-sm font-bold text-slate-900">
              Farm Health vs Disease Risk ({activeSnap.label})
            </h3>
            <p className="text-xs text-slate-600">
              Snapshot-synchronized comparison across monitored plots (Demo)
            </p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={comparisonChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1a3048" />
                <XAxis
                  dataKey="name"
                  tick={{ fill: '#94a3b8', fontSize: 10 }}
                  interval={0}
                  angle={-12}
                  textAnchor="end"
                  height={46}
                />
                <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#07111e',
                    borderColor: '#1d344e',
                    borderRadius: '0.75rem',
                    fontSize: '12px',
                    color: '#f1f5f9',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar
                  dataKey="healthIndex"
                  name="Health Index"
                  fill="#10b981"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="diseaseRisk"
                  name="Disease Risk (%)"
                  fill="#f59e0b"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Synchronized GIS Map with Historical Heatmap Intensity */}
      <FarmMap
        farms={adjustedFarms}
        heatmapPoints={DEMO_HEATMAP_POINTS}
        tileMarkers={DEMO_TILE_MARKERS}
        selectedFarmId={selectedFarmId}
        onSelectFarm={onSelectFarm}
        heightClass="h-[460px]"
        heatmapMultiplier={activeSnap.heatmapMultiplier}
        simulationLabel={`Historical Frame: ${activeSnap.date}`}
      />

      {/* Farm Snapshot Table */}
      <div className="terra-card overflow-hidden p-4">
        <h3 className="mb-3 text-sm font-bold text-slate-900">
          Plot Risk Breakdown — {activeSnap.date}
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 text-slate-600">
              <tr>
                <th className="py-2 pr-4">Farm Plot</th>
                <th className="py-2 pr-4">Health Index</th>
                <th className="py-2 pr-4">Disease Probability</th>
                <th className="py-2 pr-4">Severity Score</th>
                <th className="py-2">Risk Tier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {activeSnap.farmSnapshots.map((fs) => (
                <tr key={fs.farmId} className="hover:bg-slate-50">
                  <td className="py-2.5 pr-4 font-medium text-slate-900">
                    {fs.farmName}
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-emerald-800">
                    {fs.healthIndex}
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-amber-800">
                    {fs.diseaseProbability}%
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-orange-300">
                    {fs.severityScore}
                  </td>
                  <td className="py-2.5">
                    <span
                      className={`terra-pill text-[10px] ${getRiskBadgeClasses(
                        fs.riskLevel
                      )}`}
                    >
                      {fs.riskLevel.toUpperCase()}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
