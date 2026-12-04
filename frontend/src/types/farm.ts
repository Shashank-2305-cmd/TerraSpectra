export type RiskLevel = 'low' | 'moderate' | 'high' | 'critical';

export type ZoneStatus = 'healthy' | 'stressed' | 'diseased';

export type NavPage =
  | 'dashboard'
  | 'gis'
  | 'prediction'
  | 'analytics'
  | 'upload'
  | 'historical'
  | 'model'
  | 'settings';

export type MapStyleMode = 'satellite' | 'dark-terrain' | 'hybrid';

export interface CropFieldZone {
  id: string;
  farmId: string;
  name: string;
  cropType: string;
  status: ZoneStatus;
  riskLevel: RiskLevel;
  acreage: number;
  healthIndex: number; // 0 - 100
  diseaseProbability: number; // 0 - 100
  ndviEstimate: number; // 0 - 1
  coordinates: [number, number][][];
  centroid: [number, number];
}

export interface FarmRecord {
  id: string;
  name: string;
  region: string;
  cropType: string;
  isDemoData: boolean;
  status: 'active' | 'monitoring' | 'alert';
  totalAcreage: number;
  healthyAcreage: number;
  stressedAcreage: number;
  diseasedAcreage: number;
  healthIndex: number; // 0 - 100
  predictedDisease: string;
  diseaseProbability: number; // 0 - 100
  severityScore: number; // 0 - 100
  confidenceScore: number; // 0 - 100
  riskLevel: RiskLevel;
  monitoringStatus: string;
  hyperspectralImagesAnalysed: number;
  lastScanAt: string;
  centroid: [number, number];
  boundary: [number, number][][];
  zones: CropFieldZone[];
  spectralSignature: {
    bandNm: number;
    healthyReflectance: number;
    observedReflectance: number;
  }[];
}

export interface HeatmapPoint {
  id: string;
  farmId: string;
  farmName: string;
  coordinates: [number, number];
  baseIntensity: number; // 0 - 1
  riskLevel: RiskLevel;
  frameIntensities: number[]; // length 8 for animated simulation
}

export interface TileMarker {
  id: string;
  farmId: string;
  farmName: string;
  coordinates: [number, number];
  classification: ZoneStatus;
  riskLevel: RiskLevel;
  confidence: number; // 0 - 1
  severity: number; // 0 - 100
  predictedDisease: string;
}

export interface DashboardKPIs {
  totalAnalysedArea: number;
  healthyCropArea: number;
  diseaseAffectedArea: number;
  acreageAtRisk: number;
  averageCropHealthIndex: number;
  activeFarms: number;
  diseaseDetectionConfidence: number;
  totalHyperspectralImages: number;
}
