import React from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Activity,
  AlertOctagon,
  CheckCircle2,
  Radar,
  ShieldAlert,
  Sprout,
} from 'lucide-react';
import { computeRiskDistribution } from '../../data/mockAnalytics';
import { DEMO_PREDICTIONS } from '../../data/mockPredictions';
import { FarmRecord } from '../../types/farm';
import { getRiskBadgeClasses, getRiskLabel } from '../../utils/formatters';
import { DiseaseRiskChart } from '../charts/DiseaseRiskChart';
import { FarmRiskBarChart } from '../charts/FarmRiskBarChart';

interface DiseasePredictionPanelProps {
  farms: FarmRecord[];
  selectedFarmId: string;
  onSelectFarm: (farmId: string) => void;
}

export const DiseasePredictionPanel: React.FC<DiseasePredictionPanelProps> = ({
  farms,
  selectedFarmId,
  onSelectFarm,
}) => {
  const activeFarm =
    farms.find((f) => f.id === selectedFarmId) ?? farms[0];

  const activePrediction =
    DEMO_PREDICTIONS.find((p) => p.farmId === activeFarm?.id) ??
    DEMO_PREDICTIONS[0];

  const riskDistribution = computeRiskDistribution(farms);

  if (!activeFarm || !activePrediction) {
    return (
      <div className="terra-card p-8 text-center text-sm text-slate-400">
        No matching farm plots match your current filter. Clear the search or region filter to inspect predictions.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Farm Selector Strip */}
      <div className="terra-card p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-bold text-white">
              Select Monitored Farm Plot
            </h2>
            <p className="text-xs text-slate-400">
              Click a plot to inspect predicted disease category, severity, and spectral curve (Demo Data)
            </p>
          </div>
          <span className="terra-pill border-amber-500/35 bg-amber-500/10 text-amber-300">
            Demo Prediction Dataset
          </span>
        </div>

        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {farms.map((farm) => {
            const selected = farm.id === activeFarm.id;
            return (
              <button
                key={farm.id}
                type="button"
                onClick={() => onSelectFarm(farm.id)}
                className={`rounded-xl border p-3 text-left transition ${
                  selected
                    ? 'border-emerald-500/60 bg-emerald-500/15 shadow-glow'
                    : 'border-[#1d344e] bg-[#08121f] hover:border-cyan-500/40'
                }`}
              >
                <div className="truncate text-xs font-bold text-white">
                  {farm.name}
                </div>
                <div className="mt-0.5 text-[11px] text-slate-400">
                  {farm.cropType}
                </div>
                <div className="mt-2 flex items-center justify-between">
                  <span className="font-mono text-xs font-semibold text-cyan-300">
                    {farm.diseaseProbability}%
                  </span>
                  <span
                    className={`terra-pill text-[10px] ${getRiskBadgeClasses(
                      farm.riskLevel
                    )}`}
                  >
                    {farm.riskLevel}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Selected Farm Prediction Breakdown + Spectral Signature */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="terra-card p-5 space-y-4 xl:col-span-7">
          <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#1a3048] pb-3">
            <div>
              <div className="flex items-center gap-2">
                <Radar className="h-5 w-5 text-emerald-400" />
                <h3 className="text-base font-bold text-white">
                  {activeFarm.name}
                </h3>
              </div>
              <p className="mt-0.5 text-xs text-slate-400">
                Crop Type: <strong className="text-slate-200">{activeFarm.cropType}</strong> • Region: {activeFarm.region}
              </p>
            </div>

            <span
              className={`terra-pill ${getRiskBadgeClasses(
                activePrediction.riskClassification
              )}`}
            >
              <AlertOctagon className="h-3.5 w-3.5" />
              {getRiskLabel(activePrediction.riskClassification)}
            </span>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
              <div className="text-[11px] text-slate-400">
                Predicted Disease Category
              </div>
              <div className="mt-1 text-xs font-bold text-white">
                {activePrediction.predictedDisease}
              </div>
            </div>

            <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
              <div className="text-[11px] text-slate-400">
                Disease Probability
              </div>
              <div className="mt-1 font-mono text-xl font-bold text-amber-300">
                {activePrediction.diseaseProbability}%
              </div>
            </div>

            <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
              <div className="text-[11px] text-slate-400">
                Disease Severity
              </div>
              <div className="mt-1 flex items-baseline gap-2">
                <span className="font-mono text-xl font-bold text-orange-300">
                  {activePrediction.severity}
                </span>
                <span className="text-xs text-slate-400">
                  ({activePrediction.severityScore}/100)
                </span>
              </div>
            </div>

            <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
              <div className="text-[11px] text-slate-400">
                Confidence Score
              </div>
              <div className="mt-1 flex items-center gap-1.5 font-mono text-xl font-bold text-cyan-300">
                <CheckCircle2 className="h-4 w-4 text-cyan-400" />
                {activePrediction.confidenceScore}%
              </div>
            </div>

            <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
              <div className="text-[11px] text-slate-400">
                Affected & Stressed Acreage
              </div>
              <div className="mt-1 font-mono text-xl font-bold text-rose-300">
                {activePrediction.affectedAcreage}{' '}
                <span className="text-xs font-normal text-slate-400">
                  / {activeFarm.totalAcreage} ac
                </span>
              </div>
            </div>

            <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
              <div className="text-[11px] text-slate-400">
                Recommended Monitoring Status
              </div>
              <div className="mt-1 text-xs font-semibold text-emerald-300">
                {activePrediction.recommendedMonitoringStatus}
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/20 p-3.5">
            <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
              <ShieldAlert className="h-4 w-4" />
              <span>Recommended Agronomy Action</span>
            </div>
            <p className="mt-1 text-xs leading-relaxed text-slate-300">
              {activePrediction.recommendedAction}
            </p>
          </div>
        </div>

        {/* Hyperspectral Reflectance Curve */}
        <div className="terra-card p-5 xl:col-span-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-white">
                Spectral Reflectance Signature
              </h3>
              <p className="text-xs text-slate-400">
                Healthy baseline vs observed plot reflectance (450–1020 nm)
              </p>
            </div>
            <Sprout className="h-4 w-4 text-emerald-400" />
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={activeFarm.spectralSignature}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1a3048" />
                <XAxis
                  dataKey="bandNm"
                  tick={{ fill: '#94a3b8', fontSize: 11 }}
                  unit="nm"
                />
                <YAxis
                  domain={[0, 0.8]}
                  tick={{ fill: '#94a3b8', fontSize: 11 }}
                />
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
                <Line
                  type="monotone"
                  dataKey="healthyReflectance"
                  name="Healthy Baseline"
                  stroke="#10b981"
                  strokeWidth={2}
                  dot={false}
                />
                <Line
                  type="monotone"
                  dataKey="observedReflectance"
                  name="Observed Canopy"
                  stroke="#f59e0b"
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Required Charts: Risk Distribution Donut + Horizontal Probability Bar Chart */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <DiseaseRiskChart data={riskDistribution} />
        </div>
        <div className="lg:col-span-7">
          <FarmRiskBarChart farms={farms} mode="probability-horizontal" />
        </div>
      </div>

      {/* Farm Zone Activity Table */}
      <div className="terra-card overflow-hidden p-4">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-cyan-400" />
            <h3 className="text-sm font-bold text-white">
              Sub-Field Zone Risk Matrix — {activeFarm.name}
            </h3>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#1d344e] text-slate-400">
              <tr>
                <th className="py-2 pr-4">Zone Name</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Acreage</th>
                <th className="py-2 pr-4">Health Index</th>
                <th className="py-2 pr-4">NDVI Est.</th>
                <th className="py-2 pr-4">Disease Prob.</th>
                <th className="py-2">Risk Tier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132438]">
              {activeFarm.zones.map((z) => (
                <tr key={z.id} className="hover:bg-[#0d1c2e]/70">
                  <td className="py-2.5 pr-4 font-medium text-white">
                    {z.name}
                  </td>
                  <td className="py-2.5 pr-4 capitalize text-slate-300">
                    {z.status}
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-slate-200">
                    {z.acreage} ac
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-emerald-300">
                    {z.healthIndex}/100
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-cyan-300">
                    {z.ndviEstimate}
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-amber-300">
                    {z.diseaseProbability}%
                  </td>
                  <td className="py-2.5">
                    <span
                      className={`terra-pill text-[10px] ${getRiskBadgeClasses(
                        z.riskLevel
                      )}`}
                    >
                      {getRiskLabel(z.riskLevel)}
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
