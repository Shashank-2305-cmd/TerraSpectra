import React from 'react';
import { Activity, AlertTriangle, ShieldAlert, Sprout } from 'lucide-react';
import {
  computeCropHealthDistribution,
  computeDashboardKPIs,
  computeRiskDistribution,
} from '../../data/mockAnalytics';
import { DEMO_HISTORICAL_TIMELINE } from '../../data/mockHistoricalData';
import { FarmRecord } from '../../types/farm';
import { CropHealthChart } from '../charts/CropHealthChart';
import { DiseaseRiskChart } from '../charts/DiseaseRiskChart';
import { FarmRiskBarChart } from '../charts/FarmRiskBarChart';
import { HistoricalTrendChart } from '../charts/HistoricalTrendChart';

interface CropHealthAnalyticsProps {
  farms: FarmRecord[];
  dateRange?: string;
}

export const CropHealthAnalytics: React.FC<CropHealthAnalyticsProps> = ({
  farms,
  dateRange = '30d',
}) => {
  const kpis = computeDashboardKPIs(farms);
  const healthDist = computeCropHealthDistribution(farms);
  const riskDist = computeRiskDistribution(farms);
  const trendSlice =
    dateRange === '7d'
      ? DEMO_HISTORICAL_TIMELINE.slice(-2)
      : dateRange === '30d'
        ? DEMO_HISTORICAL_TIMELINE.slice(-4)
        : DEMO_HISTORICAL_TIMELINE;

  const healthyPct = healthDist.find((d) => d.status === 'healthy')?.percentage ?? 0;
  const stressedPct = healthDist.find((d) => d.status === 'stressed')?.percentage ?? 0;
  const diseasedPct = healthDist.find((d) => d.status === 'diseased')?.percentage ?? 0;

  return (
    <div className="space-y-6">
      {/* Crop Health Index Summary Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="terra-card p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">
              Healthy Vegetation
            </span>
            <Sprout className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-emerald-400">
            {healthyPct}%
          </div>
          <p className="mt-1 text-xs text-slate-400">
            {kpis.healthyCropArea} acres optimal canopy
          </p>
        </div>

        <div className="terra-card p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">
              Stressed Vegetation
            </span>
            <AlertTriangle className="h-4 w-4 text-amber-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-amber-400">
            {stressedPct}%
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Early red-edge spectral stress
          </p>
        </div>

        <div className="terra-card p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">
              Diseased Vegetation
            </span>
            <ShieldAlert className="h-4 w-4 text-rose-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-rose-400">
            {diseasedPct}%
          </div>
          <p className="mt-1 text-xs text-slate-400">
            {kpis.diseaseAffectedArea} acres pathogen-affected
          </p>
        </div>

        <div className="terra-card p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">
              Avg Vegetation Health Score
            </span>
            <Activity className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-cyan-300">
            {kpis.averageCropHealthIndex} / 100
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Across {kpis.totalAnalysedArea} demo acres
          </p>
        </div>
      </div>

      {/* 6 Required Interactive Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* 1. Crop health distribution pie chart */}
        <CropHealthChart data={healthDist} />

        {/* 2. Disease-risk distribution donut chart */}
        <DiseaseRiskChart data={riskDist} />

        {/* 3. Farm-wise disease-risk bar chart */}
        <FarmRiskBarChart
          farms={farms}
          mode="probability-horizontal"
          title="Farm-wise Disease Risk Probability"
        />

        {/* 4. Crop health trend line chart */}
        <HistoricalTrendChart snapshots={trendSlice} />

        {/* 5. Analysed acreage comparison chart */}
        <FarmRiskBarChart farms={farms} mode="acreage-comparison" />

        {/* 6. Disease severity comparison chart */}
        <FarmRiskBarChart farms={farms} mode="severity-comparison" />
      </div>
    </div>
  );
};
