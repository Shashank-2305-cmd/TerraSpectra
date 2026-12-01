import { DEMO_PREDICTIONS } from '../data/mockPredictions';
import { DiseasePredictionRecord } from '../types/prediction';
import { apiClient, isDemoModeEnabled, ServiceResult } from './api';

export async function fetchPredictions(): Promise<
  ServiceResult<DiseasePredictionRecord[]>
> {
  if (isDemoModeEnabled()) {
    return { data: DEMO_PREDICTIONS, source: 'demo-data' };
  }

  try {
    const response = await apiClient.get<DiseasePredictionRecord[]>(
      '/api/v1/predictions'
    );
    if (Array.isArray(response.data)) {
      return { data: response.data, source: 'live-api' };
    }
    return { data: DEMO_PREDICTIONS, source: 'demo-data' };
  } catch {
    return {
      data: DEMO_PREDICTIONS,
      source: 'demo-data',
      warning:
        'Live farm-level predictions endpoint is pending backend integration; showing demo predictions.',
    };
  }
}

export async function requestPredictionForFile(fileId: string): Promise<{
  source: 'live-api' | 'demo-simulation';
  payload: unknown;
}> {
  if (!isDemoModeEnabled()) {
    try {
      const response = await apiClient.post(`/api/v1/predict/${fileId}`);
      return { source: 'live-api', payload: response.data };
    } catch {
      // Fallback below if /predict/{file_id} is not yet mounted in FastAPI
    }
  }

  return {
    source: 'demo-simulation',
    payload: null,
  };
}

export async function fetchPredictionResultsByFile(fileId: string): Promise<{
  available: boolean;
  payload: unknown;
}> {
  try {
    const response = await apiClient.get(`/api/v1/results/${fileId}`);
    return { available: true, payload: response.data };
  } catch {
    return { available: false, payload: null };
  }
}
