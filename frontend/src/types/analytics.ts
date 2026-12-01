import { RiskLevel } from './farm';

export interface RiskDistributionItem {
  level: RiskLevel;
  label: string;
  count: number;
  acreage: number;
  percentage: number;
  color: string;
}

export interface CropHealthDistributionItem {
  name: string;
  status: 'healthy' | 'stressed' | 'diseased';
  acreage: number;
  percentage: number;
  color: string;
}

export interface HistoricalSnapshot {
  stepIndex: number;
  date: string;
  label: string;
  averageHealthIndex: number;
  healthyPercentage: number;
  stressedPercentage: number;
  diseasedPercentage: number;
  diseaseRiskScore: number;
  totalAnalysedArea: number;
  healthyArea: number;
  stressedArea: number;
  diseasedArea: number;
  farmSnapshots: {
    farmId: string;
    farmName: string;
    healthIndex: number;
    diseaseProbability: number;
    severityScore: number;
    riskLevel: RiskLevel;
  }[];
  heatmapMultiplier: number;
}

export interface ModelMetricComparison {
  modelName: string;
  shortName: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1Score: number;
  inferenceTimeMs: number;
  isPrimary?: boolean;
}

export interface ConfusionMatrixData {
  labels: string[];
  matrix: number[][];
}

export interface ModelPerformanceData {
  isDemoData: boolean;
  datasetReference: string;
  primaryModelName: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1Score: number;
  predictionConfidence: number;
  rocAuc: number;
  confusionMatrix: ConfusionMatrixData;
  comparisons: ModelMetricComparison[];
  notes: string;
}
