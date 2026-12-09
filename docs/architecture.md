# TerraSpectra – System Architecture

## 1. Architecture Overview

TerraSpectra follows a modular architecture consisting of four major components:

1. Hyperspectral Data Pipeline
2. Hybrid AI/ML Model
3. Backend Inference API
4. Frontend GIS Dashboard

Each component is developed independently and integrated through defined data interfaces.

The current ML workflow focuses on predicting Yellow Rust severity using the Beyond Visible Spectrum AI for Agriculture 2025 dataset.

## 2. High-Level Architecture

```text
Beyond Visible Spectrum AI for Agriculture 2025
                    |
                    v
       Hyperspectral Data Pipeline
       (NumPy + Python + Pandas)
                    |
                    v
       Validated Hyperspectral Samples
             (.npy arrays)
                    |
                    v
          Hybrid AI/ML Model
          (3D-CNN + Vision Transformer)
                    |
                    v
       Yellow Rust Severity Prediction
                (0–100)
                    |
                    v
             FastAPI Backend
                    |
                    v
       Structured Prediction JSON
                    |
                    v
        React + Deck.gl + Mapbox
                    |
                    v
         TerraSpectra GIS Dashboard
```

## 3. Component Architecture

### 3.1 Hyperspectral Data Pipeline

Location: `data_pipeline/`

Dataset:
Beyond Visible Spectrum AI for Agriculture 2025.

Responsibilities:
- Dataset inspection and understanding.
- Hyperspectral `.npy` sample loading.
- Sample shape and data-type validation.
- Detection of corrupted or unreadable samples.
- Identification of all-zero and partially zero samples.
- Spectral data inspection and preprocessing.
- Preparation of model-compatible samples.
- Dataset quality documentation.

Input:
Raw hyperspectral NumPy arrays and dataset metadata.

Output:
Validated and prepared hyperspectral samples with associated severity labels.

Note: The exact preprocessing and handoff format should be coordinated between Member 1 and Member 2.

### 3.2 Hybrid AI/ML Model

Location: `ml_model/`

Responsibilities:
- Training and validation dataset preparation.
- 3D-CNN development.
- Vision Transformer implementation.
- Hybrid feature extraction and integration.
- Yellow Rust severity regression.
- Model training and evaluation.
- Model checkpoint generation.
- Reusable inference functions.

Model Architecture:
- 3D-CNN for spatial and spectral feature extraction.
- Vision Transformer for feature learning.
- Hybrid architecture combining both feature representations.
- Regression head for continuous severity prediction.

Input:
Hyperspectral samples represented as NumPy arrays.

Output:
Predicted Yellow Rust severity score ranging from 0 to 100.

Evaluation Metrics:
- Mean Absolute Error (MAE).
- Root Mean Squared Error (RMSE).
- R-squared (R²).

### 3.3 Backend API

Location: `backend/`

Responsibilities:
- REST API development.
- Hyperspectral data upload management.
- Data preprocessing integration.
- ML model loading and inference.
- Image tiling where required.
- Prediction result processing.
- Geospatial response generation.
- Input validation and error handling.

Input:
Hyperspectral image uploads and prediction requests.

Output:
Structured JSON containing predicted severity scores and associated metadata or geospatial information where available.

### 3.4 Frontend GIS Dashboard

Location: `frontend/`

Responsibilities:
- User interface development.
- Hyperspectral data upload interface.
- Farm map visualization.
- Disease severity visualization.
- Crop health analytics.
- Historical progression visualization.
- Backend API