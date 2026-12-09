import type { FeatureCollection, Polygon } from 'geojson';
import { CropFieldZone, FarmRecord, RiskLevel } from '../types/farm';

export const MONITORING_HUB_COORDS: [number, number] = [-119.772, 36.742];

export function farmsToGeoJSON(farms: FarmRecord[]): FeatureCollection<Polygon> {
  return {
    type: 'FeatureCollection',
    features: farms.map((farm) => ({
      type: 'Feature',
      id: farm.id,
      properties: {
        id: farm.id,
        name: farm.name,
        region: farm.region,
        cropType: farm.cropType,
        totalAcreage: farm.totalAcreage,
        healthIndex: farm.healthIndex,
        riskLevel: farm.riskLevel,
        predictedDisease: farm.predictedDisease,
        diseaseProbability: farm.diseaseProbability,
        isDemoData: farm.isDemoData,
      },
      geometry: {
        type: 'Polygon',
        coordinates: farm.boundary,
      },
    })),
  };
}

export function zonesToGeoJSON(zones: CropFieldZone[]): FeatureCollection<Polygon> {
  return {
    type: 'FeatureCollection',
    features: zones.map((zone) => ({
      type: 'Feature',
      id: zone.id,
      properties: {
        id: zone.id,
        farmId: zone.farmId,
        name: zone.name,
        cropType: zone.cropType,
        status: zone.status,
        riskLevel: zone.riskLevel,
        acreage: zone.acreage,
        healthIndex: zone.healthIndex,
        diseaseProbability: zone.diseaseProbability,
      },
      geometry: {
        type: 'Polygon',
        coordinates: zone.coordinates,
      },
    })),
  };
}

export function riskToElevation(risk: RiskLevel): number {
  switch (risk) {
    case 'low':
      return 30;
    case 'moderate':
      return 85;
    case 'high':
      return 150;
    case 'critical':
      return 230;
  }
}

export function calculatePolygonCentroid(ring: [number, number][]): [number, number] {
  if (!ring.length) return MONITORING_HUB_COORDS;
  const sum = ring.reduce(
    (acc, [lon, lat]) => [acc[0] + lon, acc[1] + lat],
    [0, 0]
  );
  return [sum[0] / ring.length, sum[1] / ring.length];
}
