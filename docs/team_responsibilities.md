# TerraSpectra – Team Responsibilities

## Team Structure

The project is divided among four members. Each member is responsible for one major development module.

---

# Member 1 – Hyperspectral Data Pipeline Engineer

### Assigned Folder
`data_pipeline/`

### Technologies
- Python
- NumPy
- Pandas
- Scikit-learn
- Hyperspectral Image Processing

### Dataset
Beyond Visible Spectrum AI for Agriculture 2025

### Tasks

1. Study the selected hyperspectral agricultural dataset.
2. Understand the dataset structure, sample IDs and severity labels.
3. Inspect hyperspectral samples stored as NumPy (`.npy`) arrays.
4. Analyse sample dimensions, spectral bands and data types.
5. Validate sample integrity and identify corrupted or unreadable files.
6. Detect all-zero, partially zero and unexpected-shape samples.
7. Analyse missing or invalid spectral information.
8. Develop suitable preprocessing and normalization procedures.
9. Prepare and document the processed dataset for model development.
10. Coordinate with Member 2 to ensure compatibility with the hybrid deep learning model.

### Deliverables
- Dataset inspection scripts.
- Data validation and quality-checking module.
- Preprocessing scripts.
- Processed hyperspectral samples.
- Dataset documentation and quality reports.

---

# Member 2 – AI/ML Engineer

### Assigned Folder
`ml_model/`

### Technologies
- Python
- PyTorch
- NumPy
- Scikit-learn
- 3D-CNN
- Vision Transformer

### Dataset
Beyond Visible Spectrum AI for Agriculture 2025

### Prediction Task
Yellow Rust severity regression (0–100).

### Tasks

1. Study hyperspectral Yellow Rust severity prediction.
2. Coordinate with Member 1 to obtain compatible hyperspectral data.
3. Prepare training, validation and testing datasets.
4. Develop the 3D-CNN architecture.
5. Implement the Vision Transformer architecture.
6. Develop the hybrid 3D-CNN + ViT model.
7. Train the hybrid model to predict continuous Yellow Rust severity scores.
8. Evaluate model performance using MAE, RMSE and R².
9. Analyse prediction errors and model limitations.
10. Save trained model checkpoints and evaluation reports.
11. Develop reusable inference functions.
12. Provide model artifacts and inference functionality to Member 3.

### Deliverables
- 3D-CNN model.
- Vision Transformer implementation.
- Hybrid deep learning model.
- Training scripts.
- Evaluation reports.
- Saved model checkpoints.
- Reusable inference functions.

---

# Member 3 – Backend API Engineer

### Assigned Folder
`backend/`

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
8. Implement large image tiling where required.
9. Develop disease severity prediction endpoints.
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
`frontend/`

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
7. Render disease severity visualizations.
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
- Disease severity visualization.
- Analytics panels.
- Backend integration.

---

## Collaboration and Integration

### Member 1 → Member 2
Provides validated and preprocessed hyperspectral samples and dataset documentation.

### Member 1 → Member 3
Provides reusable data preprocessing functionality.

### Member 2 → Member 3
Provides trained model checkpoints and inference functions.

### Member 3 → Member 4
Provides documented REST APIs and JSON responses.

### Member 4 → Entire Team
Provides the integrated GIS dashboard.

---

## GitHub Branch Allocation

| Member | Branch |
|--------|--------|
| Member 1 | `feature/data-pipeline` |
| Member 2 | `feature/hybrid-ml-model` |
| Member 3 | `feature/backend-api` |
| Member 4 | `feature/gis-dashboard` |

## Git Collaboration Rules

1. Each member works on their assigned branch.
2. Do not directly push unfinished code to main.
3. Commit changes regularly.
4. Use meaningful commit messages.
5. Push completed changes to GitHub.
6. Create Pull Requests for integration.
7. Review and test code before merging.

---

## Final Goal

Build an AI-powered agricultural intelligence platform for Yellow Rust severity prediction using hyperspectral data, deep learning, backend APIs and interactive GIS visualization.

Development Note:The current hybrid ML model is experimental. Its prediction performance requires further improvement before production deployment.