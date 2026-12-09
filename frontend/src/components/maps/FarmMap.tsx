import React, { useEffect, useMemo, useState } from 'react';
import DeckGL from '@deck.gl/react';
import type { PickingInfo } from '@deck.gl/core';
import Map, { NavigationControl, Popup } from 'react-map-gl';
import type { StyleSpecification } from 'mapbox-gl';
import 'mapbox-gl/dist/mapbox-gl.css';
import { ExternalLink, MapPin, ShieldAlert, X } from 'lucide-react';
import {
  CropFieldZone,
  FarmRecord,
  HeatmapPoint,
  MapStyleMode,
  TileMarker,
} from '../../types/farm';
import { getRiskBadgeClasses, getRiskLabel } from '../../utils/formatters';
import {
  buildAnimatedDiseaseHeatmapLayer,
  DiseaseHeatmapControls,
} from './DiseaseHeatmap';
import {
  buildFarmGISLayers,
  LayerVisibilityState,
} from './FarmBoundaryLayer';
import { MapControls } from './MapControls';
import { MapLegend } from './MapLegend';

interface FarmMapProps {
  farms: FarmRecord[];
  heatmapPoints: HeatmapPoint[];
  tileMarkers: TileMarker[];
  selectedFarmId: string;
  onSelectFarm: (farmId: string) => void;
  onOpenPredictionPage?: (farmId: string) => void;
  heightClass?: string;
  heatmapMultiplier?: number;
  simulationLabel?: string;
}

interface HoverDetails {
  x: number;
  y: number;
  title: string;
  subtitle: string;
  metricA: string;
  metricB: string;
}

const INITIAL_VIEW_STATE = {
  longitude: -119.774,
  latitude: 36.752,
  zoom: 12.15,
  pitch: 32,
  bearing: -10,
};

function getOpenRasterStyle(mode: MapStyleMode): StyleSpecification {
  if (mode === 'satellite') {
    return {
      version: 8,
      sources: {
        'esri-satellite': {
          type: 'raster',
          tiles: [
            'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
          ],
          tileSize: 256,
          attribution: 'Esri World Imagery',
        },
      },
      layers: [
        {
          id: 'esri-satellite-layer',
          type: 'raster',
          source: 'esri-satellite',
          minzoom: 0,
          maxzoom: 19,
        },
      ],
    };
  }

  if (mode === 'hybrid') {
    return {
      version: 8,
      sources: {
        opentopo: {
          type: 'raster',
          tiles: ['https://tile.opentopomap.org/{z}/{x}/{y}.png'],
          tileSize: 256,
          attribution: 'OpenTopoMap',
        },
      },
      layers: [
        {
          id: 'opentopo-layer',
          type: 'raster',
          source: 'opentopo',
          minzoom: 0,
          maxzoom: 17,
        },
      ],
    };
  }

  return {
    version: 8,
    sources: {
      'carto-dark': {
        type: 'raster',
        tiles: [
          'https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png',
        ],
        tileSize: 256,
        attribution: 'CARTO Dark Matter',
      },
    },
    layers: [
      {
        id: 'carto-dark-layer',
        type: 'raster',
        source: 'carto-dark',
        minzoom: 0,
        maxzoom: 19,
      },
    ],
  };
}

export const FarmMap: React.FC<FarmMapProps> = ({
  farms,
  heatmapPoints,
  tileMarkers,
  selectedFarmId,
  onSelectFarm,
  onOpenPredictionPage,
  heightClass = 'h-[540px]',
  heatmapMultiplier = 1,
  simulationLabel,
}) => {
  const mapboxToken = (import.meta.env.VITE_MAPBOX_TOKEN as string | undefined) || '';

  const [viewState, setViewState] = useState(INITIAL_VIEW_STATE);
  const [mapStyleMode, setMapStyleMode] = useState<MapStyleMode>('satellite');
  const [visibility, setVisibility] = useState<LayerVisibilityState>({
    boundaries: true,
    cropZones: true,
    heatmap: true,
    markers: true,
    arcs: true,
    extrude3D: false,
  });

  const [hoverDetails, setHoverDetails] = useState<HoverDetails | null>(null);
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const [popupFarm, setPopupFarm] = useState<FarmRecord | null>(null);

  // Animated heatmap simulation state
  const [simPlaying, setSimPlaying] = useState(true);
  const [simSpeed, setSimSpeed] = useState(1);
  const [frameIndex, setFrameIndex] = useState(0);
  const [blendProgress, setBlendProgress] = useState(0);

  // Smooth controlled animation timer (120ms steps -> ~8 FPS weight interpolation, CPU friendly)
  useEffect(() => {
    if (!simPlaying || !visibility.heatmap) return;
    const stepMs = Math.max(60, Math.round(160 / simSpeed));
    const timer = window.setInterval(() => {
      setBlendProgress((prev) => {
        const next = prev + 0.125;
        if (next >= 1) {
          setFrameIndex((f) => (f + 1) % 8);
          return 0;
        }
        return next;
      });
    }, stepMs);

    return () => window.clearInterval(timer);
  }, [simPlaying, simSpeed, visibility.heatmap]);

  // Center camera on selected farm when changed via dropdown or table
  useEffect(() => {
    if (selectedFarmId === 'all') return;
    const target = farms.find((f) => f.id === selectedFarmId);
    if (target) {
      setViewState((prev) => ({
        ...prev,
        longitude: target.centroid[0],
        latitude: target.centroid[1],
        zoom: Math.max(prev.zoom, 13.2),
      }));
      setPopupFarm(target);
    }
  }, [selectedFarmId, farms]);

  const mapStyleProp = useMemo(() => {
    if (mapboxToken) {
      if (mapStyleMode === 'satellite') return 'mapbox://styles/mapbox/satellite-v9';
      if (mapStyleMode === 'hybrid')
        return 'mapbox://styles/mapbox/satellite-streets-v12';
      return 'mapbox://styles/mapbox/dark-v11';
    }
    return getOpenRasterStyle(mapStyleMode);
  }, [mapboxToken, mapStyleMode]);

  const handleHoverObject = (info: PickingInfo) => {
    if (!info.object) {
      setHoverDetails(null);
      setHoveredId(null);
      return;
    }

    const obj = info.object as Record<string, unknown>;
    // GeoJSON Feature
    if ('properties' in obj && obj.properties) {
      const props = obj.properties as Record<string, unknown>;
      setHoveredId(String(props.id ?? ''));
      setHoverDetails({
        x: info.x,
        y: info.y,
        title: `${String(props.name)} [Demo]`,
        subtitle: `${String(props.cropType)} • ${String(props.region)}`,
        metricA: `Health Index: ${String(props.healthIndex)}/100`,
        metricB: `Disease Risk: ${String(props.diseaseProbability)}% (${String(props.riskLevel)})`,
      });
      return;
    }

    // CropFieldZone
    if ('status' in obj && 'acreage' in obj) {
      const zone = info.object as CropFieldZone;
      setHoveredId(zone.id);
      setHoverDetails({
        x: info.x,
        y: info.y,
        title: zone.name,
        subtitle: `${zone.cropType} • ${zone.acreage} acres (${zone.status})`,
        metricA: `Health: ${zone.healthIndex}/100 | NDVI ~${zone.ndviEstimate}`,
        metricB: `Disease Prob: ${zone.diseaseProbability}%`,
      });
      return;
    }

    // TileMarker
    if ('classification' in obj && 'confidence' in obj) {
      const marker = info.object as TileMarker;
      setHoveredId(marker.id);
      setHoverDetails({
        x: info.x,
        y: info.y,
        title: `${marker.farmName} (${marker.id})`,
        subtitle: marker.predictedDisease,
        metricA: `Class: ${marker.classification.toUpperCase()}`,
        metricB: `Confidence: ${Math.round(marker.confidence * 100)}% • Severity: ${marker.severity}%`,
      });
      return;
    }

    // ArcLayer target farm
    if ('predictedDisease' in obj && 'totalAcreage' in obj) {
      const farm = info.object as FarmRecord;
      setHoverDetails({
        x: info.x,
        y: info.y,
        title: `Telemetry Link → ${farm.name}`,
        subtitle: farm.predictedDisease,
        metricA: `Risk: ${getRiskLabel(farm.riskLevel)}`,
        metricB: `Confidence: ${farm.confidenceScore}%`,
      });
    }
  };

  const visibleFarmIds = useMemo(
    () => new Set(farms.map((f) => f.id)),
    [farms]
  );

  const activeHeatmapPoints = useMemo(
    () => heatmapPoints.filter((p) => visibleFarmIds.has(p.farmId)),
    [heatmapPoints, visibleFarmIds]
  );

  const layers = useMemo(() => {
    const baseLayers = buildFarmGISLayers({
      farms,
      tileMarkers,
      selectedFarmId,
      hoveredId,
      visibility,
      onSelectFarm: (id) => {
        onSelectFarm(id);
        const found = farms.find((f) => f.id === id);
        if (found) setPopupFarm(found);
      },
      onHoverObject: handleHoverObject,
    });

    if (visibility.heatmap) {
      baseLayers.push(
        buildAnimatedDiseaseHeatmapLayer(
          activeHeatmapPoints,
          frameIndex,
          blendProgress,
          heatmapMultiplier
        )
      );
    }

    return baseLayers;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    farms,
    tileMarkers,
    selectedFarmId,
    hoveredId,
    visibility,
    activeHeatmapPoints,
    frameIndex,
    blendProgress,
    heatmapMultiplier,
  ]);

  const toggleLayer = (key: keyof LayerVisibilityState) => {
    setVisibility((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div className="terra-card overflow-hidden p-4 space-y-3">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-emerald-500/35 bg-emerald-500/15 text-emerald-400">
            <MapPin className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white">
              Interactive Hyperspectral GIS & Disease Heatmap
            </h3>
            <p className="text-[11px] text-slate-400">
              Mapbox GL + Deck.gl (GeoJson, Polygon, Scatterplot, Arc & Animated Heatmap Layers) •{' '}
              <span className="text-amber-300">Demo Coordinates</span>
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {selectedFarmId !== 'all' && (
            <button
              type="button"
              onClick={() => {
                onSelectFarm('all');
                setPopupFarm(null);
                setViewState(INITIAL_VIEW_STATE);
              }}
              className="rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-1 text-xs font-medium text-cyan-300 hover:bg-cyan-500/20"
            >
              Show All Plots
            </button>
          )}
          <span className="terra-pill border-slate-700 bg-slate-900/80 text-slate-300">
            {mapboxToken ? 'Mapbox Token Active' : 'Open GIS Basemap (No Token Needed)'}
          </span>
        </div>
      </div>

      {/* Heatmap Animation Controls */}
      <DiseaseHeatmapControls
        isPlaying={simPlaying}
        onTogglePlay={() => setSimPlaying((p) => !p)}
        speed={simSpeed}
        onChangeSpeed={setSimSpeed}
        onReset={() => {
          setSimPlaying(false);
          setFrameIndex(0);
          setBlendProgress(0);
        }}
        frameIndex={frameIndex}
        simulationLabel={simulationLabel}
      />

      {/* Map Viewport */}
      <div
        className={`relative w-full overflow-hidden rounded-2xl border border-[#1d344e] bg-[#040a12] ${heightClass}`}
      >
        <DeckGL
          viewState={viewState}
          controller={true}
          layers={layers}
          onViewStateChange={(evt) => {
            if (evt.viewState && 'longitude' in evt.viewState) {
              setViewState(evt.viewState as typeof INITIAL_VIEW_STATE);
            }
          }}
          getCursor={({ isHovering }) => (isHovering ? 'pointer' : 'grab')}
        >
          <Map
            mapboxAccessToken={mapboxToken || 'pk.terraspectra.openstyle.fallback'}
            mapStyle={mapStyleProp as unknown as string}
            reuseMaps
          >
            <NavigationControl position="top-left" showCompass showZoom />

            {popupFarm && (
              <Popup
                longitude={popupFarm.centroid[0]}
                latitude={popupFarm.centroid[1]}
                anchor="bottom"
                closeButton={false}
                closeOnClick={false}
                offset={14}
              >
                <div className="w-64 rounded-xl border border-[#1d344e] bg-[#07111e] p-3 text-slate-100 shadow-2xl">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="text-xs font-bold text-white">
                        {popupFarm.name}
                      </div>
                      <div className="text-[10px] text-slate-400">
                        {popupFarm.cropType} • {popupFarm.totalAcreage} acres (Demo)
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => setPopupFarm(null)}
                      className="rounded p-0.5 text-slate-400 hover:bg-slate-800 hover:text-white"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>

                  <div className="mt-2 grid grid-cols-2 gap-1.5 text-[11px]">
                    <div className="rounded-lg bg-[#0d1c2e] px-2 py-1">
                      <span className="text-slate-400">Health: </span>
                      <strong className="text-emerald-300">
                        {popupFarm.healthIndex}
                      </strong>
                    </div>
                    <div className="rounded-lg bg-[#0d1c2e] px-2 py-1">
                      <span className="text-slate-400">Risk: </span>
                      <strong className="text-amber-300">
                        {popupFarm.diseaseProbability}%
                      </strong>
                    </div>
                  </div>

                  <div className="mt-2 flex items-center justify-between gap-2">
                    <span
                      className={`terra-pill text-[10px] ${getRiskBadgeClasses(
                        popupFarm.riskLevel
                      )}`}
                    >
                      <ShieldAlert className="h-3 w-3" />
                      {getRiskLabel(popupFarm.riskLevel)}
                    </span>

                    {onOpenPredictionPage && (
                      <button
                        type="button"
                        onClick={() => onOpenPredictionPage(popupFarm.id)}
                        className="inline-flex items-center gap-1 text-[11px] font-semibold text-cyan-300 hover:text-cyan-200"
                      >
                        Inspect <ExternalLink className="h-3 w-3" />
                      </button>
                    )}
                  </div>
                </div>
              </Popup>
            )}
          </Map>
        </DeckGL>

        <MapControls
          mapStyle={mapStyleMode}
          onChangeMapStyle={setMapStyleMode}
          visibility={visibility}
          onToggleLayer={toggleLayer}
          onZoomIn={() =>
            setViewState((v) => ({ ...v, zoom: Math.min(18, v.zoom + 0.7) }))
          }
          onZoomOut={() =>
            setViewState((v) => ({ ...v, zoom: Math.max(4, v.zoom - 0.7) }))
          }
          onTiltToggle={() =>
            setViewState((v) => ({
              ...v,
              pitch: v.pitch > 10 ? 0 : 45,
              bearing: v.pitch > 10 ? 0 : -18,
            }))
          }
          is3DTilt={viewState.pitch > 10}
          onResetView={() => setViewState(INITIAL_VIEW_STATE)}
        />

        <MapLegend />

        {/* Hover Tooltip */}
        {hoverDetails && (
          <div
            className="pointer-events-none absolute z-30 w-64 rounded-xl border border-cyan-500/40 bg-[#07111e]/95 p-2.5 text-xs shadow-2xl backdrop-blur-md"
            style={{
              left: Math.min(hoverDetails.x + 14, 480),
              top: Math.max(12, hoverDetails.y - 12),
            }}
          >
            <div className="font-semibold text-white">{hoverDetails.title}</div>
            <div className="text-[11px] text-slate-400">
              {hoverDetails.subtitle}
            </div>
            <div className="mt-1.5 border-t border-[#1d344e] pt-1.5 text-[11px] text-emerald-300">
              {hoverDetails.metricA}
            </div>
            <div className="text-[11px] text-amber-300">
              {hoverDetails.metricB}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
