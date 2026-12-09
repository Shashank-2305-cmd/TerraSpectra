import { RiskLevel, ZoneStatus } from './farm';

export interface TilePredictionItem {
  tile_id: string;
  class: ZoneStatus | string;
  confidence: number;
  latitude: number;
  longitude: number;
  risk_level: RiskLevel;
}

export interface PredictionSummary {
  total_pixels: number;
  healthy_pixels: number;
  stressed_pixels: number;
  risk_percentage: number;
}

export interface DiseasePredictionRecord {
  id: string;
  farmId: string;
  farmName: string;
  cropType: string;
  predictedDisease: string;
  diseaseProbability: number;
  severity: 'Minimal' | 'Moderate' | 'Severe' | 'Critical';
  severityScore: number;
  confidenceScore: number;
  affectedAcreage: number;
  riskClassification: RiskLevel;
  recommendedMonitoringStatus: string;
  recommendedAction: string;
  updatedAt: string;
  isDemoData: boolean;
}

export interface UploadMetadataResponse {
  file_id: string;
  filename: string;
  file_type: string;
  message: string;
  status: string;
}

export interface FileDetailsResponse {
  message: string;
  file: {
    file_id: string;
    original_filename: string;
    stored_filename: string;
    file_type: string;
    size_bytes: number;
    uploaded_at: string;
    status: string;
  };
}

export interface PipelineAnalysisResult {
  fileId: string;
  filename: string;
  fileType: string;
  sizeBytes: number;
  sourceMode: 'live-api' | 'demo-simulation';
  modelName: string;
  status: 'completed';
  summary: PredictionSummary;
  predictedDisease: string;
  severityLabel: string;
  confidence: number;
  spectralBandsDetected: number;
  pcaComponentsUsed: number;
  predictions: TilePredictionItem[];
  notes: string;
}
