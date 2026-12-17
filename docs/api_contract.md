# TerraSpectra – API Contract

## 1. Overview

This document defines the proposed REST API communication between the TerraSpectra backend and frontend.

The API supports hyperspectral agricultural data processing and Yellow Rust severity prediction.

Backend Framework: FastAPI  
Programming Language: Python  
ML Framework: PyTorch  
Data Format: JSON  
API Documentation: Swagger / OpenAPI

Base URL (Development):

`http://localhost:8000`

API Prefix:

`/api/v1`

## 2. Dataset and Prediction Objective

Dataset: Beyond Visible Spectrum AI for Agriculture 2025.

Disease Focus: Yellow Rust.

Prediction Task: Regression.

The hybrid deep learning model predicts a continuous Yellow Rust severity score ranging from 0 to 100.

The prediction is a numerical severity estimate, not a healthy/stressed classification.

## 3. API Endpoints

### 3.1 Health Check

Endpoint:

`GET /health`

Purpose:

Check whether the backend application is running.

Success Response:

```json
{
    "status": "healthy",
    "project": "TerraSpectra",
    "version": "1.0.0"
}
```

### 3.2 Upload Hyperspectral Data

Endpoint:

`POST /api/v1/upload`

Content-Type:

`multipart/form-data`

Purpose:

Upload hyperspectral data for processing and prediction.

Supported input formats must be finalized based on the backend preprocessing interface.

Current ML dataset representation:
- NumPy arrays (`.npy`).
- Sample dimensions: `(128, 128, 125)`.
- 125 spectral bands.

Request:
- `file`: Hyperspectral data file.

Illustrative Success Response:

```json
{
    "success": true,
    "message": "Hyperspectral data uploaded successfully",
    "file_id": "sample_001",
    "filename": "sample_001.npy",
    "status": "uploaded"
}
```

### 3.3 Process Hyperspectral Data

Endpoint:

`POST /api/v1/process/{file_id}`

Purpose:

Validate and prepare uploaded hyperspectral data for model inference.

Proposed processing operations:
- Input validation.
- Sample dimension verification.
- Numerical value validation.
- Detection of unusable samples.
- Data normalization.
- Model-compatible input preparation.

Illustrative Success Response:

```json
{
    "success": true,
    "file_id": "sample_001",
    "status": "processed",
    "message": "Hyperspectral data processing completed"
}
```

### 3.4 Yellow Rust Severity Prediction

Endpoint:

`POST /api/v1/predict/{file_id}`

Purpose:

Run the trained hybrid 3D-CNN and Vision Transformer model on the processed hyperspectral data.

Proposed processing:
- Input preparation.
- Model loading.
- Hybrid model inference.
- Severity score generation.
- Prediction result formatting.
- Geospatial association where metadata is available.

Illustrative Success Response:

```json
{
    "success": true,
    "file_id": "sample_001",
    "model_name": "TerraSpectra_Hybrid_3D_CNN_ViT",
    "disease": "Yellow Rust",
    "prediction_type": "regression",
    "status": "completed",
    "prediction": {
        "predicted_severity": 47.23,
        "severity_range": "0-100",
        "uncertainty": null
    }
}
```

Note:
The response values are illustrative and do not represent verified model performance. The current inference implementation does not provide uncertainty estimation. A null uncertainty value means it is unavailable, not zero.

### 3.5 Retrieve Prediction Results

Endpoint:

`GET /api/v1/results/{file_id}`

Purpose:

Retrieve previously generated severity prediction results.

Illustrative Success Response:

```json
{
    "success": true,
    "file_id": "sample_001",
    "status": "completed",
    "results_available": true,
    "predicted_severity": 47.23
}
```

### 3.6 Retrieve Disease Severity Analytics

Endpoint:

`GET /api/v1/analytics/{file_id}`

Purpose:

Retrieve severity-related analytics for dashboard display.

Expected information:
- Total number of analysed samples.
- Predicted severity scores.
- Average predicted severity.
- Minimum and maximum predicted severity.
- Distribution of severity scores.
- Geographical distribution where metadata is available.

These analytics are proposed features and must be finalized during backend and frontend integration.

## 4. Standard Response Structure

Successful responses should contain:

```json
{
    "success": true,
    "message": "Operation completed successfully",
    "data": {}
}
```

Error responses should contain:

```json
{
    "success": false,
    "message": "Error description",
    "error_code": "INVALID_INPUT"
}
```

## 5. Input Validation and Error Handling

The backend should handle:
- Unsupported file formats.
- Invalid sample dimensions.
- Corrupted or unreadable files.
- Empty or all-zero samples.
- Invalid numerical values.
- Missing input files.
- Model loading failures.
- Prediction failures.

Possible error codes:
- `INVALID_INPUT`
- `UNSUPPORTED_FORMAT`
- `INVALID_SAMPLE_SHAPE`
- `UNUSABLE_SAMPLE`
- `FILE_NOT_FOUND`
- `MODEL_LOAD_ERROR`
- `PREDICTION_ERROR`
- `INTERNAL_SERVER_ERROR`

## 6. Frontend Integration

The React frontend will communicate with the FastAPI backend through HTTP requests.

Required frontend operations:

1. Upload hyperspectral data.
2. Trigger data processing.
3. Request Yellow Rust severity predictions.
4. Retrieve prediction results.
5. Display severity visualizations.
6. Display geographical information where available.
7. Display severity-related analytics.

## 7. Backend Integration Requirements

- Validate uploaded file formats.
- Maintain consistent preprocessing between training and inference.
- Ensure compatibility with the hybrid model input format.
- Return consistent JSON responses.
- Handle large hyperspectral inputs efficiently.
- Return meaningful error messages.
- Preserve geographical metadata wherever available.
- Avoid presenting unavailable uncertainty estimates as actual values.
- Record model version and prediction metadata.

## 8. API Testing

Testing tools:
- FastAPI Swagger UI.
- Postman.
- Pytest.

Swagger Documentation:

`http://localhost:8000/docs`

## 9. Future API Extensions

- Batch severity prediction.
- Large hyperspectral image tiling.
- Geospatial severity mapping.
- Historical crop health comparison.
- Multiple crop disease support.
- Model performance monitoring.
- Prediction export functionality.

## 10. Contract Status

Version: 2.0  
Status: Proposed – Pending Backend and ML Integration

This API contract reflects the updated Yellow Rust severity regression objective. Endpoint paths, accepted upload formats, request schemas and response fields must be finalized jointly by Members 2 and 3 during integration.

Development Note:The current hybrid ML model is experimental and requires further performance improvement before production deployment.