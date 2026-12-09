import {
  computeCropHealthDistribution,
  computeDashboardKPIs,
  computeRiskDistribution,
  DEMO_MODEL_PERFORMANCE,
} from '../data/mockAnalytics';
import { DEMO_FARMS } from '../data/mockFarms';
import { DEMO_HISTORICAL_TIMELINE } from '../data/mockHistoricalData';
import {
  CropHealthDistributionItem,
  HistoricalSnapshot,
  ModelPerformanceData,
  RiskDistributionItem,
} from '../types/analytics';
import { DashboardKPIs, FarmRecord } from '../types/farm';
import { apiClient, isDemoModeEnabled, ServiceResult } from './api';

export interface CropHealthAnalyticsBundle {
  kpis: DashboardKPIs;
  healthDistribution: CropHealthDistributionItem[];
  riskDistribution: RiskDistributionItem[];
}

export async function fetchCropHealthAnalytics(
  farms: FarmRecord[] = DEMO_FARMS
): Promise<ServiceResult<CropHealthAnalyticsBundle>> {
  const localBundle: CropHealthAnalyticsBundle = {
    kpis: computeDashboardKPIs(farms),
    healthDistribution: computeCropHealthDistribution(farms),
    riskDistribution: computeRiskDistribution(farms),
  };

  if (isDemoModeEnabled()) {
    return { data: localBundle, source: 'demo-data' };
  }

  try {
    const response = await apiClient.get('/api/v1/analytics/summary');
    if (response.data?.kpis) {
      return { data: response.data, source: 'live-api' };
    }
    return { data: localBundle, source: 'demo-data' };
  } catch {
    return {
      data: localBundle,
      source: 'demo-data',
      warning:
        'Analytics summary endpoint pending backend ML integration; computed from demo dataset.',
    };
  }
}

export async function fetchHistoricalCropHealth(): Promise<
  ServiceResult<HistoricalSnapshot[]>
> {
  if (isDemoModeEnabled()) {
    return { data: DEMO_HISTORICAL_TIMELINE, source: 'demo-data' };
  }

  try {
    const response = await apiClient.get<HistoricalSnapshot[]>(
      '/api/v1/analytics/historical'
    );
    if (Array.isArray(response.data)) {
      return { data: response.data, source: 'live-api' };
    }
    return { data: DEMO_HISTORICAL_TIMELINE, source: 'demo-data' };
  } catch {
    return {
      data: DEMO_HISTORICAL_TIMELINE,
      source: 'demo-data',
      warning: 'Historical endpoint not yet available; using demo timeline.',
    };
  }
}

export async function fetchModelPerformance(): Promise<
  ServiceResult<ModelPerformanceData>
> {
  if (isDemoModeEnabled()) {
    return { data: DEMO_MODEL_PERFORMANCE, source: 'demo-data' };
  }

  try {
    const response = await apiClient.get<ModelPerformanceData>(
      '/api/v1/model/performance'
    );
    if (response.data?.accuracy) {
      return { data: response.data, source: 'live-api' };
    }
    return { data: DEMO_MODEL_PERFORMANCE, source: 'demo-data' };
  } catch {
    return {
      data: DEMO_MODEL_PERFORMANCE,
      source: 'demo-data',
      warning:
        'Model performance endpoint pending ML artifact integration; showing demo benchmark metrics.',
    };
  }
}
