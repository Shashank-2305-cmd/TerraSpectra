
import { DEMO_PREDICTIONS } from '../data/mockPredictions';
import { DiseasePredictionRecord } from '../types/prediction';
import {
  apiClient,
  isDemoModeEnabled,
  ServiceResult,
} from './api';

// Fetch farm-level prediction records.
// Demo data is used only when Demo Mode is enabled.
export async function fetchPredictions(): Promise<
  ServiceResult<DiseasePredictionRecord[]>
> {
  if (isDemoModeEnabled()) {
    return {
      data: DEMO_PREDICTIONS,
      source: 'demo-data',
    };
  }

  try {
    const response = await apiClient.get<DiseasePredictionRecord[]>(
      '/api/v1/predictions'
    );

    if (Array.isArray(response.data)) {
      return {
        data: response.data,
        source: 'live-api',
      };
    }

    return {
      data: DEMO_PREDICTIONS,
      source: 'demo-data',
      warning: 'The live predictions API returned an unexpected response.',
    };
  } catch {
    return {
      data: DEMO_PREDICTIONS,
      source: 'demo-data',
      warning:
        'Live farm-level predictions are unavailable. Showing clearly identified demo predictions.',
    };
  }
}

// Request ML analysis for an uploaded file.
// Live API errors are reported instead of silently switching to demo mode.
export async function requestPredictionForFile(
  fileId: string
): Promise<{
  source: 'live-api';
  payload: unknown;
}> {
  if (isDemoModeEnabled()) {
    throw new Error(
      'Disable Demo Mode and upload a real file before requesting ML analysis.'
    );
  }

  try {
    const response = await apiClient.post(
      `/api/v1/predict/${encodeURIComponent(fileId)}`
    );

    return {
      source: 'live-api',
      payload: response.data,
    };
  } catch (error: unknown) {
    const apiError = error as {
      response?: {
        status?: number;
        data?: {
          detail?: string | { message?: string; status?: string };
        };
      };
      message?: string;
    };

    const status = apiError.response?.status;
    const detail = apiError.response?.data?.detail;

    let message = 'Prediction request failed.';

    if (typeof detail === 'string') {
      message = detail;
    } else if (detail && typeof detail === 'object') {
      message = detail.message ?? message;
    } else if (!status && apiError.message) {
      message =
        'Cannot connect to the prediction API. Check that FastAPI is running.';
    }

    throw new Error(
      status ? `${message} (HTTP ${status})` : message
    );
  }
}

// Fetch prediction results for a particular uploaded file.
export async function fetchPredictionResultsByFile(
  fileId: string
): Promise<{
  available: boolean;
  payload: unknown;
}> {
  if (isDemoModeEnabled()) {
    return {
      available: false,
      payload: null,
    };
  }

  try {
    const response = await apiClient.get(
      `/api/v1/results/${encodeURIComponent(fileId)}`
    );

    return {
      available: true,
      payload: response.data,
    };
  } catch {
    return {
      available: false,
      payload: null,
    };
  }
}
