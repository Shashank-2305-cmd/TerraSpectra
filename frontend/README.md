# TerraSpectra Frontend — Agricultural Intelligence & GIS Dashboard

Member 4 module for **TerraSpectra** (`feature/gis-dashboard` branch): a React + TypeScript + Tailwind CSS + Mapbox GL JS + Deck.gl + Recharts agricultural intelligence platform for hyperspectral crop disease forecasting.

## Features

- **Executive Dashboard**: 8 animated KPI cards (Total Analysed Area, Healthy Crop Area, Disease-Affected Area, Acreage at Risk, Average Crop Health Index, Active Farms, Disease Detection Confidence, Hyperspectral Images Analysed) with mini sparklines and live telemetry controls.
- **Interactive GIS Monitoring Map**: Built with `react-map-gl` (`mapbox-gl`) and `@deck.gl/react` featuring `GeoJsonLayer`, `PolygonLayer`, `ScatterplotLayer`, `ArcLayer`, and an animated `HeatmapLayer` with Satellite / Dark GIS / Terrain basemaps, 3D tilt & extrusion, layer visibility toggles, hover tooltips, and click popups.
- **Animated Disease-Risk Heatmap**: Green-to-red gradient heatmap with Play/Pause, speed (`0.5x`, `1x`, `2x`), Reset, simulation timestamp, and live status indicator.
- **Disease Prediction Panel**: Farm-level disease category, probability, severity, confidence score, affected acreage, spectral reflectance curve (`450–1020 nm`), risk distribution donut chart, and horizontal farm risk bar chart.
- **Crop Health Analytics**: 6 interactive Recharts visualizations covering health distribution, disease-risk tiers, farm-wise risk, seasonal trend lines, acreage breakdown, and severity comparisons.
- **Hyperspectral Image Upload**: Drag-and-drop ingestion for `.tif`, `.tiff`, `.h5`, and `.hdf5` cubes (up to 100 MB) integrated with FastAPI `POST /api/v1/upload` and `GET /api/v1/files/{file_id}`, with demo simulation fallback.
- **Historical Crop Health Timeline**: Interactive slider, date selector, and play/pause timeline synced to KPI cards, charts, and GIS heatmap intensity.
- **Model Performance**: Representative demo benchmarks (Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix, Architecture Comparison).

> **Note on Demo Data**: All sample farm coordinates, GeoJSON boundaries, disease predictions, and model evaluation metrics displayed in Demo Mode are synthetic placeholder datasets labeled clearly in the UI.

## Setup & Running Locally

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

### Environment Variables (`.env`)

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | FastAPI backend URL |
| `VITE_MAPBOX_TOKEN` | _(empty)_ | Optional Mapbox public token; when empty, open-source Esri/CARTO/OpenTopoMap basemaps are used automatically |
| `VITE_DEMO_MODE` | `true` | Starts in Demo Mode (`false` attempts live FastAPI calls with graceful fallback) |

## Build & Typecheck

```bash
npm run typecheck
npm run build
```
