import React from 'react';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Database,
  Layers,
  MapPin,
  ShieldAlert,
  Sprout,
} from 'lucide-react';
import { computeDashboardKPIs } from '../../data/mockAnalytics';
import { FarmRecord } from '../../types/farm';
import { KPICard } from './KPICard';

interface ExecutiveDashboardProps {
  farms: FarmRecord[];
  dateRange?: string;
}

export const ExecutiveDashboard: React.FC<ExecutiveDashboardProps> = ({
  farms,
  dateRange = '30d',
}) => {
  const kpis = computeDashboardKPIs(farms);

  const healthyPct =
    kpis.totalAnalysedArea > 0
      ? ((kpis.healthyCropArea / kpis.totalAnalysedArea) * 100).toFixed(1)
      : '0.0';
  const diseasedPct =
    kpis.totalAnalysedArea > 0
      ? ((kpis.diseaseAffectedArea / kpis.totalAnalysedArea) * 100).toFixed(1)
      : '0.0';
  const riskPct =
    kpis.totalAnalysedArea > 0
      ? ((kpis.acreageAtRisk / kpis.totalAnalysedArea) * 100).toFixed(1)
      : '0.0';

  return (
    <section aria-label="Executive KPI Overview" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-800">
            Executive Agricultural Telemetry
          </h2>
          <p className="text-xs text-slate-500">
            All metrics derived consistently from active demo hyperspectral plot records
          </p>
        </div>
        <span className="terra-pill border-cyan-200 bg-cyan-50 text-cyan-800">
          Window: {dateRange === '7d' ? '7 Days' : dateRange === '30d' ? '30 Days' : 'Full Season'} • Demo Metrics
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KPICard
          title="Total Analysed Area"
          value={kpis.totalAnalysedArea}
          unit="acres"
          percentageIndicator="100% Coverage"
          trendDirection="up"
          trendLabel="Multi-band scanned footprint"
          sparklineData={[1680, 1740, 1810, 1890, 1950, kpis.totalAnalysedArea]}
          accent="cyan"
          icon={<Layers className="h-4 w-4" />}
        />

        <KPICard
          title="Healthy Crop Area"
          value={kpis.healthyCropArea}
          unit="acres"
          percentageIndicator={`${healthyPct}% of total`}
          trendDirection="up"
          trendLabel="Optimal chlorophyll reflectance"
          sparklineData={[1480, 1455, 1430, 1412, 1400, kpis.healthyCropArea]}
          accent="green"
          icon={<Sprout className="h-4 w-4" />}
        />

        <KPICard
          title="Disease-Affected Area"
          value={kpis.diseaseAffectedArea}
          unit="acres"
          percentageIndicator={`${diseasedPct}% of total`}
          trendDirection="down"
          trendLabel="Illustrative demo dataset"
          sparklineData={[115, 132, 158, 179, 196, kpis.diseaseAffectedArea]}
          accent="red"
          icon={<ShieldAlert className="h-4 w-4" />}
        />

        <KPICard
          title="Acreage at Risk"
          value={kpis.acreageAtRisk}
          unit="acres"
          percentageIndicator={`${riskPct}% (Stressed + Affected)`}
          trendDirection="up"
          trendLabel="Requires targeted monitoring"
          sparklineData={[380, 425, 470, 520, 565, kpis.acreageAtRisk]}
          accent="amber"
          icon={<AlertTriangle className="h-4 w-4" />}
        />

        <KPICard
          title="Average Crop Health Index"
          value={kpis.averageCropHealthIndex}
          decimals={1}
          unit="/ 100"
          percentageIndicator={
            kpis.averageCropHealthIndex >= 75 ? 'Healthy Band' : 'Watch Band'
          }
          trendDirection="neutral"
          trendLabel="Acreage-weighted spectral index"
          sparklineData={[86.4, 84.1, 82.0, 80.2, 78.8, kpis.averageCropHealthIndex]}
          accent="green"
          icon={<Activity className="h-4 w-4" />}
        />

        <KPICard
          title="Active Farms"
          value={kpis.activeFarms}
          unit="plots"
          percentageIndicator={`${farms.filter((f) => f.status === 'alert').length} alerts`}
          trendDirection="neutral"
          trendLabel="Demo GIS polygons monitored"
          sparklineData={[4, 4, 5, 5, 6, kpis.activeFarms]}
          accent="cyan"
          icon={<MapPin className="h-4 w-4" />}
        />

        <KPICard
          title="Disease Detection Confidence"
          value={kpis.diseaseDetectionConfidence}
          decimals={1}
          unit="%"
          percentageIndicator="Demo placeholder"
          trendDirection="up"
          trendLabel="Not a validated live model result"
          sparklineData={[89.2, 90.4, 91.1, 91.8, 92.1, kpis.diseaseDetectionConfidence]}
          accent="cyan"
          icon={<CheckCircle2 className="h-4 w-4" />}
        />

        <KPICard
          title="Total Hyperspectral Images Analysed"
          value={kpis.totalHyperspectralImages}
          unit="cubes"
          percentageIndicator="138–274 bands"
          trendDirection="up"
          trendLabel="Illustrative demo records; not live scans"
          sparklineData={[142, 165, 181, 198, 211, kpis.totalHyperspectralImages]}
          accent="amber"
          icon={<Database className="h-4 w-4" />}
        />
      </div>
    </section>
  );
};
