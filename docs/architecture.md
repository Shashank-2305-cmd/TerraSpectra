
# TerraSpectra – System Architecture

## 1. Architecture Overview

TerraSpectra follows a modular architecture consisting
of four major components:

1. Geospatial Data Pipeline
2. Hybrid AI/ML Model
3. Backend Inference API
4. Frontend GIS Dashboard

Each component is developed independently and integrated
through defined data interfaces.

## 2. High-Level Architecture

Hyperspectral Satellite Data
        |
        v
Geospatial Data Pipeline
(Rasterio + GDAL + PCA)
        |
        v
Processed Hyperspectral Data
        |
        v
Hybrid AI/ML Model
(3D-CNN + Vision Transformer)
        |
        v
Trained Model and Inference Function
        |
        v
FastAPI Backend
        |
        v
Geospatial Prediction JSON
        |
        v
React + Deck.gl + Mapbox
        |
        v
TerraSpectra GIS Dashboard

## 3. Component Architecture

### 3.1 Geospatial Data Pipeline

Location: data_pipeline/

Responsibilities:
- Hyperspectral data ingestion.
- GeoTIFF and HDF5 file processing.
- Spectral band normalization.
- Missing and noisy data handling.
- PCA dimensionality reduction.
- Processed dataset generation.

Input:
Raw hyperspectral image cubes.

Output:
Normalized and processed hyperspectral data.

### 3.2 Hybrid AI/ML Model

Location: ml_model/

Responsibilities:
- Training dataset preparation.
- 3D-CNN development.
- Vision Transformer integration.
- Spatial and spectral feature extraction.
- Crop health classification.
- Model evaluation.
- Model artifact generation.

Input:
Processed hyperspectral data.

Output:
Trained model and prediction results.

### 3.3 Backend API

Location: backend/

Responsibilities:
- REST API development.
- Image upload management.
- Data preprocessing integration.
- Model loading and inference.
- Large image tiling.
- Prediction result processing.
- Geospatial response generation.

Input:
Hyperspectral image upload and prediction requests.

Output:
Structured JSON containing prediction labels,
confidence scores and geospatial information.

### 3.4 Frontend GIS Dashboard

Location: frontend/

Responsibilities:
- User interface development.
- Satellite image upload.
- Farm map visualization.
- Disease heatmap rendering.
- Crop health analytics.
- Historical progression visualization.

Input:
Backend API responses.

Output:
Interactive agricultural intelligence dashboard.

## 4. Data Flow

Step 1:
Hyperspectral image data is collected from suitable
satellite or research datasets.

Step 2:
Member 1 processes the raw data using Rasterio,
GDAL and PCA.

Step 3:
Member 2 uses processed data to train the hybrid
3D-CNN and Vision Transformer model.

Step 4:
Member 3 integrates the preprocessing pipeline
and trained model into FastAPI.

Step 5:
The backend divides large raster images into
manageable tiles for inference.

Step 6:
Model predictions are associated with their
corresponding geographical coordinates.

Step 7:
Member 4 receives prediction results through
REST API endpoints.

Step 8:
The dashboard displays crop health information,
disease-risk heatmaps and analytics.

## 5. Communication Between Modules

Member 1 → Member 2:
Processed dataset and preprocessing specifications.

Member 1 → Member 3:
Reusable preprocessing functions and metadata.

Member 2 → Member 3:
Trained model, model-loading function and
inference interface.

Member 3 → Member 4:
REST API endpoints and JSON response specifications.

Member 4 → Entire Team:
Integrated dashboard and visualization.

## 6. Proposed Backend Architecture

backend/
|
├── main.py
├── requirements.txt
|
├── routes/
|   ├── health_routes.py
|   ├── upload_routes.py
|   └── prediction_routes.py
|
├── controllers/
|   ├── upload_controller.py
|   └── prediction_controller.py
|
├── services/
|   ├── preprocessing_service.py
|   ├── model_service.py
|   ├── tiling_service.py
|   └── geospatial_service.py
|
└── schemas/
    ├── upload_schema.py
    └── prediction_schema.py

## 7. Proposed Deployment Architecture

Frontend:
React application.

Backend:
FastAPI application hosted on a Python-compatible server.

ML Model:
PyTorch model loaded by the backend.

Data:
Hyperspectral image files stored separately from
the application source code.

GIS:
Mapbox and Deck.gl for geographical visualization.

## 8. Important Design Considerations

- Process large satellite images in smaller tiles.
- Preserve geographical metadata during processing.
- Maintain consistent spectral band ordering.
- Ensure preprocessing during inference matches training.
- Avoid uploading large datasets to GitHub.
- Use modular code for easier team integration.
- Validate API requests and prediction responses.
- Record model version and prediction metadata.

## 9. Future Improvements

- Time-series crop health forecasting.
- Multiple crop disease classification.
- Historical satellite image comparison.
- Model explainability.
- Cloud-based geospatial processing.

## 10. Conclusion

The modular architecture allows four team members
to independently develop their components while
maintaining a consistent integration workflow.
