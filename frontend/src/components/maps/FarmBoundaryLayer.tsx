import { ArcLayer, GeoJsonLayer, PolygonLayer, ScatterplotLayer } from '@deck.gl/layers';
import type { Layer, PickingInfo } from '@deck.gl/core';
import {
  CropFieldZone,
  FarmRecord,
  TileMarker,
} from '../../types/farm';
import {
  getRiskColorRGBA,
  getZoneStatusColor,
} from '../../utils/formatters';
import {
  farmsToGeoJSON,
  MONITORING_HUB_COORDS,
  riskToElevation,
} from '../../utils/geoUtils';

export interface LayerVisibilityState {
  boundaries: boolean;
  cropZones: boolean;
  heatmap: boolean;
  markers: boolean;
  arcs: boolean;
  extrude3D: boolean;
}

interface BuildFarmLayersParams {
  farms: FarmRecord[];
  tileMarkers: TileMarker[];
  selectedFarmId: string;
  hoveredId: string | null;
  visibility: LayerVisibilityState;
  onSelectFarm: (farmId: string) => void;
  onHoverObject: (info: PickingInfo) => void;
}

export function buildFarmGISLayers({
  farms,
  tileMarkers,
  selectedFarmId,
  hoveredId,
  visibility,
  onSelectFarm,
  onHoverObject,
}: BuildFarmLayersParams): Layer[] {
  const layers: Layer[] = [];
  const visibleFarmIds = new Set(farms.map((f) => f.id));

  // 1. GeoJsonLayer: Outer Farm Geographical Boundaries
  if (visibility.boundaries) {
    layers.push(
      new GeoJsonLayer({
        id: 'farm-boundaries-geojson',
        data: farmsToGeoJSON(farms),
        pickable: true,
        stroked: true,
        filled: true,
        lineWidthMinPixels: 2,
        getFillColor: (feature) => {
          const id = feature.properties?.id as string;
          const isSelected = id === selectedFarmId;
          const isHovered = id === hoveredId;
          if (isSelected) return [16, 185, 129, 45];
          if (isHovered) return [6, 182, 212, 35];
          return [15, 30, 48, 25];
        },
        getLineColor: (feature) => {
          const id = feature.properties?.id as string;
          if (id === selectedFarmId) return [34, 211, 238, 255];
          if (id === hoveredId) return [16, 185, 129, 240];
          return [148, 163, 184, 175];
        },
        getLineWidth: (feature) =>
          feature.properties?.id === selectedFarmId ? 4 : 2,
        updateTriggers: {
          getFillColor: [selectedFarmId, hoveredId],
          getLineColor: [selectedFarmId, hoveredId],
          getLineWidth: [selectedFarmId],
        },
        onHover: onHoverObject,
        onClick: (info) => {
          const id = info.object?.properties?.id as string | undefined;
          if (id) onSelectFarm(id);
        },
      })
    );
  }

  // 2. PolygonLayer: Crop Field Zones (Healthy / Stressed / Diseased)
  if (visibility.cropZones) {
    const zones: CropFieldZone[] = farms.flatMap((f) => f.zones);
    layers.push(
      new PolygonLayer<CropFieldZone>({
        id: 'crop-health-zones-polygon',
        data: zones,
        pickable: true,
        stroked: true,
        filled: true,
        extruded: visibility.extrude3D,
        wireframe: visibility.extrude3D,
        lineWidthMinPixels: 1,
        getPolygon: (d) => d.coordinates,
        getElevation: (d) => riskToElevation(d.riskLevel),
        getFillColor: (d) => {
          const base = getZoneStatusColor(d.status);
          if (selectedFarmId !== 'all' && d.farmId !== selectedFarmId) {
            return [base[0], base[1], base[2], 55];
          }
          if (d.id === hoveredId) {
            return [base[0], base[1], base[2], 230];
          }
          return base;
        },
        getLineColor: [15, 23, 42, 210],
        updateTriggers: {
          getFillColor: [selectedFarmId, hoveredId],
          extruded: [visibility.extrude3D],
        },
        onHover: onHoverObject,
        onClick: (info) => {
          const zone = info.object as CropFieldZone | undefined;
          if (zone?.farmId) onSelectFarm(zone.farmId);
        },
      })
    );
  }

  // 3. ScatterplotLayer: Interactive Hyperspectral Tile & Sensor Markers
  if (visibility.markers) {
    const filteredMarkers = tileMarkers.filter((m) =>
      visibleFarmIds.has(m.farmId)
    );
    layers.push(
      new ScatterplotLayer<TileMarker>({
        id: 'hyperspectral-markers-scatter',
        data: filteredMarkers,
        pickable: true,
        opacity: 0.9,
        stroked: true,
        filled: true,
        radiusScale: 1,
        radiusMinPixels: 5,
        radiusMaxPixels: 14,
        lineWidthMinPixels: 1.5,
        getPosition: (d) => d.coordinates,
        getRadius: (d) =>
          d.riskLevel === 'critical' ? 95 : d.riskLevel === 'high' ? 78 : 62,
        getFillColor: (d) => getRiskColorRGBA(d.riskLevel),
        getLineColor: [248, 250, 252, 220],
        onHover: onHoverObject,
        onClick: (info) => {
          const marker = info.object as TileMarker | undefined;
          if (marker?.farmId) onSelectFarm(marker.farmId);
        },
      })
    );
  }

  // 4. ArcLayer: Telemetry Alert Links from Monitoring Hub to High/Critical Risk Plots
  if (visibility.arcs) {
    const riskFarms = farms.filter(
      (f) =>
        f.riskLevel === 'critical' ||
        f.riskLevel === 'high' ||
        f.id === selectedFarmId
    );
    layers.push(
      new ArcLayer<FarmRecord>({
        id: 'telemetry-risk-arcs',
        data: riskFarms,
        pickable: true,
        getWidth: (d) => (d.riskLevel === 'critical' ? 3.5 : 2),
        getSourcePosition: () => MONITORING_HUB_COORDS,
        getTargetPosition: (d) => d.centroid,
        getSourceColor: [6, 182, 212, 200],
        getTargetColor: (d) =>
          d.riskLevel === 'critical'
            ? [239, 68, 68, 235]
            : d.riskLevel === 'high'
              ? [249, 115, 22, 220]
              : [16, 185, 129, 200],
        onHover: onHoverObject,
      })
    );
  }

  return layers;
}
