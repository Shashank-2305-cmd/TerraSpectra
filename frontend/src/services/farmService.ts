import type { FeatureCollection, Polygon } from 'geojson';
import {
  DEMO_FARMS,
  DEMO_HEATMAP_POINTS,
  DEMO_TILE_MARKERS,
} from '../data/mockFarms';
import { FarmRecord, HeatmapPoint, TileMarker } from '../types/farm';
import { farmsToGeoJSON } from '../utils/geoUtils';
import { apiClient, isDemoModeEnabled, ServiceResult } from './api';

export async function fetchFarms(): Promise<ServiceResult<FarmRecord[]>> {
  if (isDemoModeEnabled()) {
    return { data: DEMO_FARMS, source: 'demo-data' };
  }

  try {
    // Future endpoint when Member 3 exposes farm GIS collection
    const response = await apiClient.get<FarmRecord[]>('/api/v1/farms');
    if (Array.isArray(response.data) && response.data.length > 0) {
      return { data: response.data, source: 'live-api' };
    }
    return {
      data: DEMO_FARMS,
      source: 'demo-data',
      warning: 'Backend returned empty farm list; showing demo plots.',
    };
  } catch {
    return {
      data: DEMO_FARMS,
      source: 'demo-data',
      warning:
        'Farm GIS endpoint (/api/v1/farms) is not yet available on FastAPI; displaying synthetic demo data.',
    };
  }
}

export async function fetchFarmBoundaries(): Promise<
  ServiceResult<FeatureCollection<Polygon>>
> {
  const farmsResult = await fetchFarms();
  return {
    data: farmsToGeoJSON(farmsResult.data),
    source: farmsResult.source,
    warning: farmsResult.warning,
  };
}

export async function fetchHeatmapPoints(): Promise<ServiceResult<HeatmapPoint[]>> {
  if (isDemoModeEnabled()) {
    return { data: DEMO_HEATMAP_POINTS, source: 'demo-data' };
  }

  try {
    const response = await apiClient.get<HeatmapPoint[]>('/api/v1/heatmap');
    if (Array.isArray(response.data)) {
      return { data: response.data, source: 'live-api' };
    }
    return { data: DEMO_HEATMAP_POINTS, source: 'demo-data' };
  } catch {
    return {
      data: DEMO_HEATMAP_POINTS,
      source: 'demo-data',
      warning: 'Using simulated demo disease heatmap grid.',
    };
  }
}

export async function fetchTileMarkers(): Promise<ServiceResult<TileMarker[]>> {
  return { data: DEMO_TILE_MARKERS, source: 'demo-data' };
}
