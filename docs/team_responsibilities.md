
# TerraSpectra – Team Responsibilities

## Team Structure

The project is divided among four members.
Each member is responsible for one major development module.

---

# Member 1 – Geospatial Data Pipeline Engineer

### Assigned Folder
data_pipeline/

### Technologies
- Python
- Rasterio
- GDAL
- NumPy
- Pandas
- Scikit-learn

### Tasks

1. Research suitable hyperspectral datasets.
2. Understand HDF5 and GeoTIFF formats.
3. Develop hyperspectral data ingestion scripts.
4. Load and inspect hyperspectral image cubes.
5. Perform spectral data normalization.
6. Handle missing and noisy spectral bands.
7. Implement PCA dimensionality reduction.
8. Prepare training-ready datasets.
9. Document the preprocessing workflow.
10. Provide processed datasets to Member 2.

### Deliverables
- Data ingestion module.
- Preprocessing scripts.
- PCA implementation.
- Processed sample dataset.
- Data documentation.

---

# Member 2 – AI/ML Engineer

### Assigned Folder
ml_model/

### Technologies
- Python
- PyTorch
- NumPy
- Scikit-learn
- 3D-CNN
- Vision Transformer

### Tasks

1. Study hyperspectral crop disease classification.
2. Receive processed data from Member 1.
3. Prepare training and testing datasets.
4. Develop the 3D-CNN architecture.
5. Train the model for healthy and stressed crop classification.
6. Integrate Vision Transformer architecture.
7. Develop the hybrid 3D-CNN + ViT model.
8. Evaluate model performance.
9. Generate classification reports.
10. Save trained model artifacts.
11. Provide model inference functions to Member 3.

### Deliverables
- 3D-CNN model.
- Vision Transformer implementation.
- Hybrid model.
- Training scripts.
- Evaluation reports.
- Saved model artifacts.

---

# Member 3 – Backend API Engineer

### Assigned Folder
backend/

### Technologies
- Python
- FastAPI
- Pydantic
- PyTorch
- Rasterio
- Uvicorn

### Tasks

1. Establish backend architecture.
2. Configure the Python environment.
3. Initialize FastAPI application.
4. Develop health-check endpoints.
5. Develop hyperspectral image upload APIs.
6. Integrate Member 1's preprocessing pipeline.
7. Integrate Member 2's trained AI model.
8. Implement large image tiling.
9. Develop disease prediction endpoints.
10. Generate geospatial prediction responses.
11. Implement input validation and error handling.
12. Test APIs using Swagger.
13. Write automated backend tests.
14. Document API contracts.
15. Support frontend integration.

### Deliverables
- FastAPI backend.
- Image upload API.
- Prediction API.
- Model integration.
- Geospatial JSON responses.
- API documentation.
- Automated test cases.

---

# Member 4 – Frontend & GIS Dashboard Engineer

### Assigned Folder
frontend/

### Technologies
- React
- JavaScript / TypeScript
- Deck.gl
- Mapbox
- CSS

### Tasks

1. Initialize React application.
2. Design the TerraSpectra dashboard.
3. Integrate Mapbox.
4. Integrate Deck.gl.
5. Display farm geographical boundaries.
6. Develop image upload interface.
7. Render disease prediction heatmaps.
8. Highlight affected crop regions.
9. Develop crop analytics panels.
10. Display total acreage at risk.
11. Implement historical crop health timeline.
12. Integrate FastAPI endpoints.
13. Finalize responsive dashboard.

### Deliverables
- React frontend.
- GIS dashboard.
- Interactive geographical maps.
- Disease heatmap visualization.
- Analytics panels.
- Backend integration.

---

## Collaboration and Integration

### Member 1 → Member 2
Provides processed hyperspectral datasets.

### Member 1 → Member 3
Provides reusable preprocessing functionality.

### Member 2 → Member 3
Provides trained models and inference functions.

### Member 3 → Member 4
Provides documented REST APIs and JSON responses.

### Member 4 → Entire Team
Provides the integrated dashboard.

---

## GitHub Branch Allocation

| Member | Branch |
|--------|--------|
| Member 1 | feature/data-pipeline |
| Member 2 | feature/hybrid-ml-model |
| Member 3 | feature/backend-api |
| Member 4 | feature/gis-dashboard |

## Git Collaboration Rules

1. Each member works on their assigned branch.
2. Do not directly push unfinished code to main.
3. Commit changes regularly.
4. Use meaningful commit messages.
5. Push completed changes to GitHub.
6. Create Pull Requests for integration.
7. Review and test code before merging.

## Final Goal

Build a complete hyperspectral crop disease
forecasting platform integrating geospatial data
engineering, deep learning, backend APIs and
interactive GIS visualization.
