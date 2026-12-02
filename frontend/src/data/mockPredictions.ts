import { DiseasePredictionRecord } from '../types/prediction';
import { DEMO_FARMS } from './mockFarms';

export const DEMO_PREDICTIONS: DiseasePredictionRecord[] = DEMO_FARMS.map((farm) => {
  const severity: DiseasePredictionRecord['severity'] =
    farm.severityScore >= 65
      ? 'Critical'
      : farm.severityScore >= 50
        ? 'Severe'
        : farm.severityScore >= 25
          ? 'Moderate'
          : 'Minimal';

  const recommendedAction =
    farm.riskLevel === 'critical'
      ? 'Deploy ground agronomy team to Southeast zone; verify fungicide containment perimeter.'
      : farm.riskLevel === 'high'
        ? 'Schedule targeted UAV hyperspectral pass within 48h and isolate stressed irrigation blocks.'
        : farm.riskLevel === 'moderate'
          ? 'Continue automated 72h spectral cadence; monitor moisture and red-edge shift.'
          : 'Maintain nominal weekly satellite monitoring; use as healthy spectral baseline.';

  return {
    id: `pred-${farm.id}`,
    farmId: farm.id,
    farmName: farm.name,
    cropType: farm.cropType,
    predictedDisease: farm.predictedDisease,
    diseaseProbability: farm.diseaseProbability,
    severity,
    severityScore: farm.severityScore,
    confidenceScore: farm.confidenceScore,
    affectedAcreage: farm.diseasedAcreage + farm.stressedAcreage,
    riskClassification: farm.riskLevel,
    recommendedMonitoringStatus: farm.monitoringStatus,
    recommendedAction,
    updatedAt: farm.lastScanAt,
    isDemoData: true,
  };
});
