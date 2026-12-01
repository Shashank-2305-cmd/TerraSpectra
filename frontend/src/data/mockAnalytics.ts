import {
  CropHealthDistributionItem,
  ModelPerformanceData,
  RiskDistributionItem,
} from '../types/analytics';
import { DashboardKPIs, FarmRecord, RiskLevel } from '../types/farm';

export function computeDashboardKPIs(farms: FarmRecord[]): DashboardKPIs {
  if (farms.length === 0) {
    return {
      totalAnalysedArea: 0,
      healthyCropArea: 0,
      diseaseAffectedArea: 0,
      acreageAtRisk: 0,
      averageCropHealthIndex: 0,
      activeFarms: 0,
      diseaseDetectionConfidence: 0,
      totalHyperspectralImages: 0,
    };
  }

  const totalAnalysedArea = farms.reduce((sum, f) => sum + f.totalAcreage, 0);
  const healthyCropArea = farms.reduce((sum, f) => sum + f.healthyAcreage, 0);
  const stressedCropArea = farms.reduce((sum, f) => sum + f.stressedAcreage, 0);
  const diseaseAffectedArea = farms.reduce((sum, f) => sum + f.diseasedAcreage, 0);
  const acreageAtRisk = stressedCropArea + diseaseAffectedArea;

  const weightedHealth =
    totalAnalysedArea > 0
      ? farms.reduce((sum, f) => sum + f.healthIndex * f.totalAcreage, 0) /
        totalAnalysedArea
      : 0;

  const avgConfidence =
    farms.reduce((sum, f) => sum + f.confidenceScore, 0) / farms.length;

  const totalHyperspectralImages = farms.reduce(
    (sum, f) => sum + f.hyperspectralImagesAnalysed,
    0
  );

  return {
    totalAnalysedArea,
    healthyCropArea,
    diseaseAffectedArea,
    acreageAtRisk,
    averageCropHealthIndex: +weightedHealth.toFixed(1),
    activeFarms: farms.length,
    diseaseDetectionConfidence: +avgConfidence.toFixed(1),
    totalHyperspectralImages,
  };
}

export function computeCropHealthDistribution(
  farms: FarmRecord[]
): CropHealthDistributionItem[] {
  const total = farms.reduce((s, f) => s + f.totalAcreage, 0) || 1;
  const healthy = farms.reduce((s, f) => s + f.healthyAcreage, 0);
  const stressed = farms.reduce((s, f) => s + f.stressedAcreage, 0);
  const diseased = farms.reduce((s, f) => s + f.diseasedAcreage, 0);

  return [
    {
      name: 'Healthy Vegetation',
      status: 'healthy',
      acreage: healthy,
      percentage: +((healthy / total) * 100).toFixed(1),
      color: '#10b981',
    },
    {
      name: 'Stressed Vegetation',
      status: 'stressed',
      acreage: stressed,
      percentage: +((stressed / total) * 100).toFixed(1),
      color: '#f59e0b',
    },
    {
      name: 'Diseased Vegetation',
      status: 'diseased',
      acreage: diseased,
      percentage: +((diseased / total) * 100).toFixed(1),
      color: '#ef4444',
    },
  ];
}

export function computeRiskDistribution(farms: FarmRecord[]): RiskDistributionItem[] {
  const levels: { level: RiskLevel; label: string; color: string }[] = [
    { level: 'low', label: 'Low Risk', color: '#10b981' },
    { level: 'moderate', label: 'Moderate Risk', color: '#facc15' },
    { level: 'high', label: 'High Risk', color: '#f97316' },
    { level: 'critical', label: 'Critical Risk', color: '#ef4444' },
  ];

  const allZones = farms.flatMap((f) => f.zones);
  const totalAcreage = allZones.reduce((s, z) => s + z.acreage, 0) || 1;

  return levels.map(({ level, label, color }) => {
    const matching = allZones.filter((z) => z.riskLevel === level);
    const acreage = matching.reduce((s, z) => s + z.acreage, 0);
    return {
      level,
      label,
      count: matching.length,
      acreage,
      percentage: +((acreage / totalAcreage) * 100).toFixed(1),
      color,
    };
  });
}

export const DEMO_MODEL_PERFORMANCE: ModelPerformanceData = {
  isDemoData: true,
  datasetReference: 'WHU-Hi-HanChuan + Yellow Rust Hyperspectral Benchmark (Demo Validation Set)',
  primaryModelName: 'TerraSpectra Hybrid (3D-CNN + ViT)',
  accuracy: 94.8,
  precision: 93.6,
  recall: 94.2,
  f1Score: 93.9,
  predictionConfidence: 92.4,
  rocAuc: 0.974,
  confusionMatrix: {
    labels: ['Healthy', 'Early Stress', 'Moderate Rust', 'Severe Disease'],
    matrix: [
      [412, 14, 3, 1],
      [11, 278, 12, 2],
      [2, 9, 219, 8],
      [0, 2, 7, 184],
    ],
  },
  comparisons: [
    {
      modelName: 'Baseline Random Forest (PCA-30)',
      shortName: 'RF (PCA)',
      accuracy: 83.4,
      precision: 81.9,
      recall: 82.5,
      f1Score: 82.2,
      inferenceTimeMs: 42,
    },
    {
      modelName: '3D-CNN Spectral-Spatial',
      shortName: '3D-CNN',
      accuracy: 90.6,
      precision: 89.8,
      recall: 90.1,
      f1Score: 89.9,
      inferenceTimeMs: 96,
    },
    {
      modelName: 'Vision Transformer (ViT-Base)',
      shortName: 'ViT',
      accuracy: 91.8,
      precision: 91.0,
      recall: 91.4,
      f1Score: 91.2,
      inferenceTimeMs: 118,
    },
    {
      modelName: 'TerraSpectra Hybrid (3D-CNN + ViT)',
      shortName: 'Hybrid 3D-CNN+ViT',
      accuracy: 94.8,
      precision: 93.6,
      recall: 94.2,
      f1Score: 93.9,
      inferenceTimeMs: 134,
      isPrimary: true,
    },
  ],
  notes:
    'DEMO DATA ONLY: Metrics shown are representative placeholder benchmarks for UI verification until Member 2 finalizes trained PyTorch evaluation artifacts.',
};
