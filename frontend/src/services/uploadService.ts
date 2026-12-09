import {
  FileDetailsResponse,
  PipelineAnalysisResult,
  UploadMetadataResponse,
} from '../types/prediction';
import { apiClient, isDemoModeEnabled } from './api';

export const ALLOWED_HYPERSPECTRAL_EXTENSIONS = ['.tif', '.tiff', '.h5', '.hdf5'];
export const MAX_UPLOAD_SIZE_BYTES = 100 * 1024 * 1024; // 100 MB (matches backend/config.py)

export function validateHyperspectralFile(file: File): string | null {
  const lower = file.name.toLowerCase();
  const hasValidExt = ALLOWED_HYPERSPECTRAL_EXTENSIONS.some((ext) =>
    lower.endsWith(ext)
  );
  if (!hasValidExt) {
    return `Unsupported file format. Accepted hyperspectral formats: ${ALLOWED_HYPERSPECTRAL_EXTENSIONS.join(', ')}`;
  }
  if (file.size === 0) {
    return 'The selected file is empty (0 bytes). Please choose a valid raster or HDF5 cube.';
  }
  if (file.size > MAX_UPLOAD_SIZE_BYTES) {
    return 'File exceeds the 100 MB upload limit configured on the FastAPI backend.';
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
  if (!isDemoModeEnabled()) {
    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await apiClient.post<UploadMetadataResponse>(
        '/api/v1/upload',
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (evt) => {
            if (evt.total && onProgress) {
              onProgress(Math.round((evt.loaded / evt.total) * 100));
            }
          },
        }
      );
      onProgress?.(100);
      return { metadata: response.data, source: 'live-api' };
    } catch (err: unknown) {
      // Surface HTTP validation errors (400 / 413) directly if backend responded
      if (
        typeof err === 'object' &&
        err !== null &&
        'response' in err &&
        (err as { response?: { status?: number; data?: { detail?: string } } })
          .response?.status
      ) {
        const resp = (
          err as { response: { status: number; data?: { detail?: string } } }
        ).response;
        throw new Error(
          resp.data?.detail || `Backend rejected upload (HTTP ${resp.status}).`
        );
      }
      // Network unreachable: fallback cleanly to demo simulation
    }
  }

  // Simulated upload progress for demo mode / offline preview
  for (const pct of [18, 42, 68, 89, 100]) {
    await new Promise((r) => setTimeout(r, 140));
    onProgress?.(pct);
  }

  const ext = `.${file.name.split('.').pop()?.toLowerCase() ?? 'tiff'}`;
  return {
    source: 'demo-simulation',
    metadata: {
      file_id: `demo-${Date.now().toString(36)}`,
      filename: file.name,
      file_type: ext,
      message: 'Simulated upload completed (Demo Mode).',
      status: 'uploaded',
    },
  };
}

export async function fetchUploadedFileDetails(
  fileId: string
): Promise<FileDetailsResponse | null> {
  if (isDemoModeEnabled()) return null;
  try {
    const response = await apiClient.get<FileDetailsResponse>(
      `/api/v1/files/${fileId}`
    );
    return response.data;
  } catch {
    return null;
  }
}

export async function runHyperspectralAnalysis(
  file: File,
  uploaded: UploadMetadataResponse,
  uploadSource: 'live-api' | 'demo-simulation'
): Promise<PipelineAnalysisResult> {
  const fileId = uploaded.file_id;

  if (uploadSource === 'live-api' && !isDemoModeEnabled()) {
    try {
      await apiClient.post(`/api/v1/process/${fileId}`);
      const predictRes = await apiClient.post(`/api/v1/predict/${fileId}`);
      const data = predictRes.data;
      if (data?.summary && Array.isArray(data?.predictions)) {
        return {
          fileId,
          filename: uploaded.filename,
          fileType: uploaded.file_type,
          sizeBytes: file.size,
          sourceMode: 'live-api',
          modelName: data.model_name ?? 'TerraSpectra_Hybrid',
          status: 'completed',
          summary: data.summary,
          predictedDisease:
            data.summary.risk_percentage > 35
              ? 'Early Spectral Stress Detected'
              : 'Nominal Canopy Health',
          severityLabel:
            data.summary.risk_percentage > 50
              ? 'High'
              : data.summary.risk_percentage > 20
                ? 'Moderate'
                : 'Low',
          confidence:
            data.predictions[0]?.confidence ?? 0.91,
          spectralBandsDetected: uploaded.file_type.includes('h5') ? 274 : 138,
          pcaComponentsUsed: 50,
          predictions: data.predictions,
          notes: 'Live response received from FastAPI inference pipeline.',
        };
      }
    } catch {
      // Backend /process and /predict endpoints are still Phase 2 pending in Member 3
    }
  }

  // Deterministic demo inference preview based on file properties
  await new Promise((r) => setTimeout(r, 650));
  const seed = file.name.length + (file.size % 97);
  const totalPixels = 10000;
  const riskPct = +(14 + (seed % 38) + 0.4).toFixed(1);
  const stressedPixels = Math.round((totalPixels * riskPct) / 100);
  const healthyPixels = totalPixels - stressedPixels;
  const isRust = file.name.toLowerCase().includes('rust') || seed % 2 === 0;

  return {
    fileId,
    filename: uploaded.filename,
    fileType: uploaded.file_type,
    sizeBytes: file.size,
    sourceMode: 'demo-simulation',
    modelName: 'TerraSpectra_Hybrid (Demo Inference Preview)',
    status: 'completed',
    summary: {
      total_pixels: totalPixels,
      healthy_pixels: healthyPixels,
      stressed_pixels: stressedPixels,
      risk_percentage: riskPct,
    },
    predictedDisease: isRust
      ? 'Yellow Rust — Early Pre-Symptomatic Stress (Demo)'
      : 'Cercospora / Canopy Chlorosis (Demo)',
    severityLabel: riskPct >= 35 ? 'High' : riskPct >= 20 ? 'Moderate' : 'Low',
    confidence: +(0.89 + (seed % 7) * 0.01).toFixed(2),
    spectralBandsDetected: uploaded.file_type.includes('h5') ? 274 : 138,
    pcaComponentsUsed: 50,
    predictions: [
      {
        tile_id: 'tile_001',
        class: 'stressed',
        confidence: 0.94,
        latitude: 36.762,
        longitude: -119.798,
        risk_level: riskPct >= 35 ? 'critical' : 'high',
      },
      {
        tile_id: 'tile_002',
        class: 'stressed',
        confidence: 0.88,
        latitude: 36.766,
        longitude: -119.801,
        risk_level: 'moderate',
      },
      {
        tile_id: 'tile_003',
        class: 'healthy',
        confidence: 0.96,
        latitude: 36.768,
        longitude: -119.810,
        risk_level: 'low',
      },
    ],
    notes:
      uploadSource === 'live-api'
        ? 'File was uploaded to FastAPI (/api/v1/upload), while /process and /predict returned simulated preview results pending ML endpoint integration.'
        : 'Simulated analysis generated in Demo Mode. Start FastAPI and disable Demo Mode in Settings to upload directly to /api/v1/upload.',
  };
}
