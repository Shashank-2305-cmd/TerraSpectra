
import type {
  FileDetailsResponse,
  UploadMetadataResponse,
} from '../types/prediction';

import { apiClient, isDemoModeEnabled } from './api';

export const ALLOWED_HYPERSPECTRAL_EXTENSIONS = [
  '.tif',
  '.tiff',
  '.h5',
  '.hdf5',
];

export const MAX_UPLOAD_SIZE_BYTES = 100 * 1024 * 1024;

export function validateHyperspectralFile(file: File): string | null {
  const lower = file.name.toLowerCase();

  const hasValidExt = ALLOWED_HYPERSPECTRAL_EXTENSIONS.some((ext) =>
    lower.endsWith(ext)
  );

  if (!hasValidExt) {
    return `Unsupported file format. Accepted formats: ${ALLOWED_HYPERSPECTRAL_EXTENSIONS.join(', ')}`;
  }

  if (file.size === 0) {
    return 'The selected file is empty. Please choose a valid file.';
  }

  if (file.size > MAX_UPLOAD_SIZE_BYTES) {
    return 'File exceeds the 100 MB upload limit.';
  }

  return null;
}

export async function uploadHyperspectralImage(
  file: File,
  onProgress?: (percent: number) => void
): Promise<{
  metadata: UploadMetadataResponse;
  source: 'live-api' | 'demo-simulation';
}> {
  // Demo mode is explicitly simulated.
  if (isDemoModeEnabled()) {
    for (const pct of [18, 42, 68, 89, 100]) {
      await new Promise((resolve) => setTimeout(resolve, 140));
      onProgress?.(pct);
    }

    const extension = `.${file.name.split('.').pop()?.toLowerCase() ?? 'tiff'}`;

    return {
      source: 'demo-simulation',
      metadata: {
        file_id: `demo-${Date.now().toString(36)}`,
        filename: file.name,
        file_type: extension,
        message: 'Simulated upload completed. No file was sent to the backend.',
        status: 'uploaded',
      },
    };
  }

  // Live mode: upload to the actual FastAPI backend.
  try {
    const formData = new FormData();
    formData.append('file', file);

    const response = await apiClient.post<UploadMetadataResponse>(
      '/api/v1/upload',
      formData,
      {
        onUploadProgress: (event) => {
          if (event.total && onProgress) {
            onProgress(Math.round((event.loaded / event.total) * 100));
          }
        },
      }
    );

    onProgress?.(100);

    return {
      metadata: response.data,
      source: 'live-api',
    };
  } catch (error: unknown) {
    if (
      typeof error === 'object' &&
      error !== null &&
      'response' in error
    ) {
      const response = (
        error as {
          response?: {
            status?: number;
            data?: { detail?: string };
          };
        }
      ).response;

      if (response?.status) {
        throw new Error(
          response.data?.detail ??
            `Backend rejected the upload (HTTP ${response.status}).`
        );
      }
    }

    throw new Error(
      'Could not reach the TerraSpectra backend. Check that FastAPI is running and CORS is configured.'
    );
  }
}

export async function fetchUploadedFileDetails(
  fileId: string
): Promise<FileDetailsResponse | null> {
  if (isDemoModeEnabled()) {
    return null;
  }

  try {
    const response = await apiClient.get<FileDetailsResponse>(
      `/api/v1/files/${fileId}`
    );

    return response.data;
  } catch (error: unknown) {
    if (
      typeof error === 'object' &&
      error !== null &&
      'response' in error
    ) {
      const response = (
        error as {
          response?: {
            status?: number;
            data?: { detail?: string };
          };
        }
      ).response;

      throw new Error(
        response?.data?.detail ??
          `Could not retrieve file metadata (HTTP ${response?.status ?? 'unknown'}).`
      );
    }

    throw new Error(
      'File was uploaded, but its metadata could not be retrieved. Check the backend connection.'
    );
  }
}
