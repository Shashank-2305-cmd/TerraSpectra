import axios from 'axios';

const DEFAULT_API_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

let runtimeApiBaseUrl = DEFAULT_API_URL;
let runtimeDemoMode =
  (import.meta.env.VITE_DEMO_MODE ?? 'true').toLowerCase() !== 'false';

export const apiClient = axios.create({
  baseURL: runtimeApiBaseUrl,
  timeout: 15000,
  headers: {
    Accept: 'application/json',
  },
});

export function getApiBaseUrl(): string {
  return runtimeApiBaseUrl;
}

export function setApiBaseUrl(url: string): void {
  const normalized = url.trim().replace(/\/+$/, '') || DEFAULT_API_URL;
  runtimeApiBaseUrl = normalized;
  apiClient.defaults.baseURL = normalized;
}

export function isDemoModeEnabled(): boolean {
  return runtimeDemoMode;
}

export function setDemoModeEnabled(enabled: boolean): void {
  runtimeDemoMode = enabled;
}

export interface ServiceResult<T> {
  data: T;
  source: 'live-api' | 'demo-data';
  warning?: string;
}

export interface BackendHealthStatus {
  reachable: boolean;
  status: string;
  service?: string;
  version?: string;
  checkedAt: string;
}

export async function checkBackendHealth(): Promise<BackendHealthStatus> {
  try {
    const response = await apiClient.get('/health', { timeout: 3500 });
    return {
      reachable: true,
      status: response.data?.status ?? 'healthy',
      service: response.data?.service ?? response.data?.project ?? 'TerraSpectra API',
      version: response.data?.version ?? '1.0.0',
      checkedAt: new Date().toISOString(),
    };
  } catch {
    return {
      reachable: false,
      status: 'offline',
      checkedAt: new Date().toISOString(),
    };
  }
}
