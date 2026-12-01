import { HistoricalSnapshot } from '../types/analytics';
import { RiskLevel } from '../types/farm';
import { DEMO_FARMS } from './mockFarms';

const SNAPSHOT_META = [
  { date: '2026-10-12', label: 'Oct 12 (Wk 1)', shift: 14.5, heatMult: 0.42 },
  { date: '2026-10-19', label: 'Oct 19 (Wk 2)', shift: 11.8, heatMult: 0.54 },
  { date: '2026-10-26', label: 'Oct 26 (Wk 3)', shift: 9.0, heatMult: 0.65 },
  { date: '2026-11-02', label: 'Nov 02 (Wk 4)', shift: 6.2, heatMult: 0.76 },
  { date: '2026-11-09', label: 'Nov 09 (Wk 5)', shift: 3.9, heatMult: 0.85 },
  { date: '2026-11-16', label: 'Nov 16 (Wk 6)', shift: 1.8, heatMult: 0.93 },
  { date: '2026-11-23', label: 'Nov 23 (Wk 7)', shift: 0.7, heatMult: 0.98 },
  { date: '2026-12-01', label: 'Dec 01 (Current)', shift: 0.0, heatMult: 1.0 },
];

const totalArea = DEMO_FARMS.reduce((s, f) => s + f.totalAcreage, 0);

function classifyRisk(prob: number): RiskLevel {
  if (prob >= 75) return 'critical';
  if (prob >= 55) return 'high';
  if (prob >= 30) return 'moderate';
  return 'low';
}

export const DEMO_HISTORICAL_TIMELINE: HistoricalSnapshot[] = SNAPSHOT_META.map(
  (meta, stepIndex) => {
    let healthyArea = 0;
    let stressedArea = 0;
    let diseasedArea = 0;

    const farmSnapshots = DEMO_FARMS.map((farm) => {
      const healthIndex = +Math.min(97.5, farm.healthIndex + meta.shift).toFixed(1);
      const diseaseProbability = +Math.max(
        6.0,
        farm.diseaseProbability - meta.shift * 1.9
      ).toFixed(1);
      const severityScore = +Math.max(
        4.0,
        farm.severityScore - meta.shift * 1.7
      ).toFixed(1);

      const recoveryRatio = meta.shift / 16;
      const farmDiseased = Math.max(
        1,
        Math.round(farm.diseasedAcreage * (1 - recoveryRatio * 0.72))
      );
      const farmStressed = Math.max(
        4,
        Math.round(farm.stressedAcreage * (1 - recoveryRatio * 0.45))
      );
      const farmHealthy = farm.totalAcreage - farmDiseased - farmStressed;

      healthyArea += farmHealthy;
      stressedArea += farmStressed;
      diseasedArea += farmDiseased;

      return {
        farmId: farm.id,
        farmName: farm.name,
        healthIndex,
        diseaseProbability,
        severityScore,
        riskLevel: classifyRisk(diseaseProbability),
      };
    });

    const weightedHealth =
      farmSnapshots.reduce((sum, snap, idx) => {
        return sum + snap.healthIndex * DEMO_FARMS[idx].totalAcreage;
      }, 0) / totalArea;

    const avgRisk =
      farmSnapshots.reduce((sum, snap) => sum + snap.diseaseProbability, 0) /
      farmSnapshots.length;

    return {
      stepIndex,
      date: meta.date,
      label: meta.label,
      averageHealthIndex: +weightedHealth.toFixed(1),
      healthyPercentage: +((healthyArea / totalArea) * 100).toFixed(1),
      stressedPercentage: +((stressedArea / totalArea) * 100).toFixed(1),
      diseasedPercentage: +((diseasedArea / totalArea) * 100).toFixed(1),
      diseaseRiskScore: +avgRisk.toFixed(1),
      totalAnalysedArea: totalArea,
      healthyArea,
      stressedArea,
      diseasedArea,
      farmSnapshots,
      heatmapMultiplier: meta.heatMult,
    };
  }
);
