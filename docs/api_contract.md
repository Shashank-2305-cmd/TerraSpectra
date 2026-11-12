
# TerraSpectra – API Contract

## 1. Overview

This document defines the REST API communication
between the TerraSpectra backend and frontend.

Backend Framework: FastAPI
Programming Language: Python
Data Format: JSON
API Documentation: Swagger / OpenAPI

Base URL (Development):
http://localhost:8000

API Prefix:
/api/v1

## 2. API Endpoints

### 2.1 Health Check

Endpoint:
GET /health

Purpose:
Check whether the backend application is running.

Success Response:

{
    "status": "healthy",
    "project": "TerraSpectra",
    "version": "1.0.0"
}

### 2.2 Upload Hyperspectral Image

Endpoint:
POST /api/v1/upload

Content-Type:
multipart/form-data

Purpose:
Upload a hyperspectral image for processing.

Supported formats:
- GeoTIFF (.tif, .tiff)
- HDF5 (.h5, .hdf5)

Request:
- file: Hyperspectral image file.

Success Response:

{
    "success": true,
    "message": "Image uploaded successfully",
    "file_id": "sample_001",
    "filename": "farm_image.tif",
    "status": "uploaded"
}

### 2.3 Process Hyperspectral Image

Endpoint:
POST /api/v1/process/{file_id}

Purpose:
Process the uploaded hyperspectral image.

Processing operations:
- Image validation.
- Spectral band inspection.
- Normalization.
- Dimensionality reduction.
- Image preparation.

Success Response:

{
    "success": true,
    "file_id": "sample_001",
    "status": "processed",
    "message": "Image processing completed"
}

### 2.4 Crop Disease Prediction

Endpoint:
POST /api/v1/predict/{file_id}

Purpose:
Run the trained hybrid AI model on the processed
hyperspectral image.

Processing:
- Image tiling.
- Model inference.
- Crop health classification.
- Prediction aggregation.
- Geospatial result generation.

Success Response:

{
    "success": true,
    "file_id": "sample_001",
    "model_name": "TerraSpectra_Hybrid",
    "status": "completed",
    "summary": {
        "total_pixels": 10000,
        "healthy_pixels": 7500,
        "stressed_pixels": 2500,
        "risk_percentage": 25.0
    },
    "predictions": [
        {
            "tile_id": "tile_001",
            "class": "stressed",
            "confidence": 0.94,
            "latitude": 12.9716,
            "longitude": 77.5946,
            "risk_level": "high"
        }
    ]
}

Note:
The above values are illustrative examples, not
actual model results. The final response schema will
be refined after the ML model and geospatial pipeline
interfaces are finalized.

### 2.5 Retrieve Prediction Results

Endpoint:
GET /api/v1/results/{file_id}

Purpose:
Retrieve previously generated prediction results.

Success Response:

{
    "success": true,
    "file_id": "sample_001",
    "status": "completed",
    "results_available": true
}

### 2.6 Retrieve Crop Health Summary

Endpoint:
GET /api/v1/analytics/{file_id}

Purpose:
Retrieve crop health analytics for dashboard display.

Expected information:
- Total analysed area.
- Healthy crop area.
- Stressed crop area.
- Percentage of affected area.
- Disease-risk distribution.

## 3. Standard Response Structure

Successful responses should contain:

{
    "success": true,
    "message": "Operation completed successfully",
    "data": {}
}

Error responses should contain:

{
    "success": false,
    "message": "Error description",
    "error_code": "INVALID_INPUT"
}

## 4. HTTP Status Codes

200 - Successful request.
201 - Resource created successfully.
400 - Invalid request.
404 - Resource not found.
413 - Uploaded file too large.
422 - Validation error.
500 - Internal server error.

## 5. Frontend Integration

The React frontend will communicate with the
FastAPI backend through HTTP requests.

Required frontend operations:

1. Upload hyperspectral image.
2. Trigger image processing.
3. Request crop disease predictions.
4. Retrieve prediction results.
5. Display geospatial heatmaps.
6. Display crop health analytics.

## 6. Backend Integration Requirements

- Validate uploaded file formats.
- Preserve image geographical metadata.
- Return consistent JSON responses.
- Handle large raster files efficiently.
- Return meaningful error messages.
- Maintain consistent coordinate reference systems.
- Ensure prediction coordinates match map locations.

## 7. API Testing

Testing tools:
- FastAPI Swagger UI.
- Postman.
- Pytest.

Swagger Documentation:
http://localhost:8000/docs

## 8. Future API Extensions

- Historical crop health comparison.
- Time-series forecasting.
- Multiple disease classification.
- Model performance monitoring.
- Prediction export functionality.

## 9. Contract Status

Version: 1.0
Status: Initial Proposed Contract

The contract may be updated during implementation
after the preprocessing and ML interfaces are finalized.
