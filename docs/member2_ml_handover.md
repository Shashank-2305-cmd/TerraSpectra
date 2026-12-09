\# TerraSpectra â€“ Member 2 AI/ML Handover



\*\*Role:\*\* Member 2 â€“ AI/ML Engineer

\*\*Branch:\*\* `feature/hybrid-ml-model`

\*\*Module:\*\* `ml\_model/`

\*\*Task:\*\* Yellow Rust severity regression using hyperspectral data



\## 1. Work completed



The following ML components have been implemented:



\- 3D-CNN feature extraction model.

\- Vision Transformer feature extraction model.

\- Hybrid 3D-CNN + Vision Transformer regression model.

\- Yellow Rust dataset loading and preprocessing.

\- Dataset quality validation and quality manifest.

\- Model training pipeline.

\- Evaluation scripts and reports.

\- Prediction-collapse diagnostic script and report.

\- Reusable inference functions.



\## 2. Model architecture



The hybrid model combines:



\- 3D-CNN: 32 extracted features.

\- Vision Transformer: 64 extracted features.

\- Concatenated feature vector: 96 features.

\- Regression head: 96 â†’ 64 â†’ 1.

\- Sigmoid output scaled to a severity range of 0â€“100.



The model predicts a continuous Yellow Rust severity score, not a healthy/diseased classification.



\## 3. Dataset and preprocessing



\*\*Dataset:\*\* Beyond Visible Spectrum AI for Agriculture 2025.



\- Input sample shape: `(128, 128, 125)`

\- Spectral bands: 125

\- Expected input format for current ML inference: NumPy array or `.npy` file.

\- Normalization: convert to `float32` and divide by `10000.0`.

\- Dimension transformation: `(128, 128, 125)` â†’ `(125, 128, 128)`.

\- Model input shape after batching: `(batch, 1, 125, 128, 128)`.



Training excludes all-zero, invalid and unexpected-shape samples. Partially zero samples are retained. The dataset quality manifest is available at:



`ml\_model/evaluation/yellow\_rust\_quality\_manifest.json`



\## 4. Important model files



| File | Purpose |

|---|---|

| `ml\_model/models/cnn\_3d.py` | 3D-CNN |

| `ml\_model/models/vision\_transformer.py` | Vision Transformer |

| `ml\_model/models/hybrid\_model.py` | Hybrid regression model |

| `ml\_model/training/yellow\_rust\_dataset.py` | Dataset loader |

| `ml\_model/training/train\_hybrid.py` | Training pipeline |

| `ml\_model/inference/predict\_severity.py` | Inference functions |

| `ml\_model/evaluation/evaluate\_model.py` | Evaluation |

| `ml\_model/evaluation/diagnose\_prediction\_collapse.py` | Prediction-collapse diagnostics |



\## 5. Model checkpoint



The locally trained checkpoint is:



`ml\_model/artifacts/yellow\_rust/hybrid\_yellow\_rust\_full.pth`



\*\*Important:\*\* Checkpoints with the `.pth` extension are excluded from Git by the `.gitignore` rule `\*.pth`. The checkpoint is not automatically transferred when Member 3 pulls the branch.



The checkpoint must be shared separately through a team-approved storage location and placed at the path above in the project repository.



Do not assume the checkpoint is available on GitHub.



\## 6. Inference integration instructions



Member 3 can load the model once when the FastAPI application starts and reuse it for prediction requests.



Example:



```python

from ml\_model.inference.predict\_severity import (

&#x20;   load\_model,

&#x20;   predict\_severity

)



\# Load once during application startup

model = load\_model()



\# For each valid NumPy hyperspectral sample

result = predict\_severity(sample\_array, model=model)

```



The inference function accepts either a NumPy array or a `.npy` file path.



Expected input shape:



`(128, 128, 125)`



Example successful response:



```json

{

&#x20; "status": "success",

&#x20; "predicted\_severity": 47.23,

&#x20; "severity\_range": "0-100",

&#x20; "uncertainty": null

}

```



The `uncertainty` field is currently `null`; no uncertainty estimation is implemented.



The function raises `ValueError` for invalid shape, non-finite values and all-zero samples. The backend should validate inputs and map these errors to appropriate HTTP responses.



\## 7. Verification performed



The final checkpoint was tested locally.



\- Checkpoint loading: successful.

\- Test dataset access: 545 samples.

\- Valid test sample: `sample1957.npy`.

\- Inference status: successful.

\- Example predicted severity: 47.23.



This confirms that checkpoint loading and the inference software pipeline work. It does not establish prediction accuracy.



\## 8. Model evaluation and known limitation



The current model remains experimental.



Recorded full-dataset validation metrics:



\- MAE: 23.7094

\- RMSE: 27.7728

\- RÂ²: -0.0064



The model exhibits prediction collapse: predictions remain clustered around approximately 47 rather than varying appropriately with actual severity labels.



Its validation performance is approximately the same as, and slightly worse than, a mean-prediction baseline.



The test dataset does not provide labels for independent test-set accuracy evaluation.



\*\*Production warning:\*\* Do not present the current model as production-ready or claim reliable severity forecasting until the prediction-collapse issue is resolved and the model is re-evaluated.



Diagnostic details are documented in:



\- `ml\_model/evaluation/yellow\_rust\_full\_evaluation.json`

\- `ml\_model/evaluation/yellow\_rust\_prediction\_collapse\_report.md`

\- `ml\_model/evaluation/yellow\_rust\_initial\_report.md`



\## 9. Member 3 â€“ Backend integration responsibilities



Member 3 should:



1\. Obtain the checkpoint through the agreed team-sharing method.

2\. Install the required Python dependencies, including PyTorch, NumPy and pandas.

3\. Confirm that the checkpoint loads in the backend environment.

4\. Load the model once during FastAPI startup rather than reloading it for every request.

5\. Connect the preprocessing pipeline to the inference function.

6\. Validate the expected dimensions and numerical values.

7\. Handle unusable samples and inference exceptions.

8\. Return the predicted severity in the API response.

9\. Keep uncertainty as `null` unless a valid uncertainty method is implemented.

10\. Coordinate with Member 1 and Member 4 on supported upload formats and geospatial outputs.



\## 10. Integration limitations and coordination points



\- Current ML inference accepts NumPy arrays or `.npy` file paths.

\- Direct GeoTIFF/HDF5 reading is not implemented in this inference function.

\- GeoTIFF/HDF5 conversion, image tiling and geospatial processing must be coordinated with the data-pipeline and backend members.

\- The actual upload formats and API request/response schema must be finalized jointly.

\- The model's prediction quality requires further improvement.



\## 11. Handover status



\*\*Implemented and locally verified:\*\* ML architecture, dataset pipeline, training/evaluation scripts, diagnostic reports and inference interface.



\*\*To be coordinated with Member 3:\*\* Checkpoint transfer, backend environment setup, API integration, upload-format decisions and end-to-end testing.



\*\*Outstanding ML limitation:\*\* Prediction collapse and inadequate validation performance remain unresolved.



\---



\*\*Handover from:\*\* Member 2 â€“ AI/ML Engineer

\*\*Receiving member:\*\* Member 3 â€“ Backend API Engineer

\*\*Project:\*\* TerraSpectra
