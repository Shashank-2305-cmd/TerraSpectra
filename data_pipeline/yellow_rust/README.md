# TerraSpectra Yellow-Rust Data Pipeline

**Member 1 Scope:** Geospatial Data Pipeline Engineer  
**Status:** **Completed End-to-End.** All dataset inspection, quality validation, exact and near-duplicate grouping, stratified splitting, training-fitted normalization, training-fitted PCA dimensionality reduction, PyTorch `Dataset`/`DataLoader` pipeline, and regression evaluation modules are implemented, tested, and validated.

---

## 1. Dataset Overview

The yellow-rust hyperspectral dataset is supplied via `beyond-visible-spectrum-ai-for-agriculture-2025.zip`. Scripts inspect and stream members directly from the ZIP; they never extract or overwrite the original archive.

| Property | Observed Value | Finding / Action |
| --- | --- | --- |
| **NumPy arrays** | 2,722 under `ot/ot/` | All 2,722 files audited directly from ZIP stream |
| **Header shapes** | 2,682 × `(128, 128, 125)`; 40 × `(128, 57, 125)` | 2,490 accepted arrays are uniformly `(128, 128, 125)` |
| **Corrupted arrays** | 1 (`sample2451.npy`) | Truncated payload (3.57 MB vs 4.10 MB); safely excluded |
| **All-zero arrays** | 231 (186 in `train.csv`, 45 in `test.csv`) | Blank cubes with conflicting labels; safely excluded |
| **Accepted usable arrays** | **2,490** | 1,990 labeled records + 500 competition test records |
| **Storage dtype** | `uint16`, C order | Pixel values range $[0, 28906]$ (no saturation) |
| **Channels** | 125 continuous spectral bands | All 125 candidate channels retained |
| **Original labeled manifest** | `train.csv` (2,177 rows) | Continuous disease severity percentage $[0.0, 100.0]$ |
| **Original unlabeled manifest** | `test.csv` (545 rows) | Competition holdout; quarantined without targets |
| **Exact duplicates** | 2 groups (all-zero arrays only) | Zero exact duplicates among the 2,490 accepted arrays |

---

## 2. Directory Structure

```text
yellow_rust/
├── datasets/
│   └── hyperspectral_dataset.py       # PyTorch Dataset & DataLoader
├── evaluation/
│   └── regression_metrics.py          # Regression evaluation CLI (MAE, RMSE, R2, MedAE)
├── ingestion/
│   ├── inspect_dataset.py             # Full NPY/CSV audit and statistical scanner
│   └── inspect_metadata.py            # Manifest & provenance reviewer
├── preprocessing/
│   ├── prepare_data.py                # End-to-end dataset preparation & PCA runner
│   ├── transforms.py                  # Normalization & PCA fitting math
│   └── validate_data.py               # Audit consistency validator
├── splitting/
│   └── create_group_split.py          # Stratified content-group split generator
├── outputs/
│   └── severity_v1/                   # Prepared model artifacts
│       ├── pca/                       # 2,490 compressed NPZ files (sample*.npz)
│       ├── transforms.npz             # scaler_mean, scaler_scale, pca_components
│       ├── transform_fit.json         # Transformation fit parameters
│       ├── split_summary.json         # Partition statistics & zero leakage verification
│       ├── sample_manifest.csv        # Master manifest of all 2,722 samples
│       ├── dataset_metadata.json      # Dataset metadata & specifications
│       ├── content_groups.json        # Duplicate & grouping audit
│       └── near_duplicate_candidates.csv # Screened near-duplicate pairs
├── reports/
│   ├── current_audit/                 # Arrays.csv, bands.csv, inspection.json
│   ├── dataset_inspection_report.md   # Initial audit findings
│   ├── source_documentation_review.md # Provenance literature review
│   ├── metadata_review.json           # Manifest analysis report
│   ├── pipeline_validation.json       # Audit validation status
│   └── MEMBER_1_FINAL_REPORT.md       # Comprehensive Member 1 final report
├── tests/
│   ├── test_inspect_dataset.py        # 14 inspection unit tests
│   ├── test_pipeline_validation.py    # 10 validation unit tests
│   ├── test_hyperspectral_dataset.py  # 30 PyTorch dataset & loader unit tests
│   └── test_regression_metrics.py     # 31 evaluation metrics unit tests
├── MEMBER_2_HANDOFF.md                # Quickstart guide for Model Engineer
└── README.md                          # This documentation file
```

---

## 3. Dataset Splitting & Preprocessing Summary

### Partitions
1. **`train` (1,393 samples):** Labeled training set. Label range $[0.0, 100.0]$, mean $49.20$, std $29.42$.
2. **`validation` (298 samples):** Labeled validation set. Label range $[0.0, 100.0]$, mean $49.17$, std $28.81$.
3. **`internal_test` (299 samples):** Labeled test set. Label range $[0.0, 100.0]$, mean $49.64$, std $29.46$.
4. **`competition_test` (500 samples):** Unlabeled competition holdout from `test.csv`.
5. **`excluded` (232 samples):** 231 all-zero arrays + 1 corrupt array quarantined with explicit failure reasons.

*Intersections:* There is **0 sample ID overlap** and **0 content-group overlap** across all partitions.

### Normalization & PCA
- **Standardization:** Per-channel mean and variance are fitted **exclusively on the 1,393 training samples** ($22,822,912$ pixels). Frozen parameters are stored in `transforms.npz` and applied to validation/test sets.
- **PCA:** Fitted on training data only with 99.0% variance threshold. **2 principal components** capture **99.04%** of the variance. All 2,490 accepted arrays have precomputed compressed NPZ files in `outputs/severity_v1/pca/`.

---

## 4. Commands to Reproduce the Pipeline

Execute all commands from the `TerraSpectra` repository root.

### Step 1: Run Full Inspection & Metadata Audit
```powershell
python -B -m data_pipeline.yellow_rust.ingestion.inspect_dataset `
    --source "D:/beyond-visible-spectrum-ai-for-agriculture-2025.zip" `
    --output-dir data_pipeline/yellow_rust/reports/current_audit

python -B -m data_pipeline.yellow_rust.ingestion.inspect_metadata `
    --source "D:/beyond-visible-spectrum-ai-for-agriculture-2025.zip"
```

### Step 2: Validate Audit Against Raw Archive
```powershell
python -B -m data_pipeline.yellow_rust.preprocessing.validate_data `
    --source "D:/beyond-visible-spectrum-ai-for-agriculture-2025.zip" `
    --audit-dir data_pipeline/yellow_rust/reports/current_audit
```

### Step 3: Run End-to-End Dataset Preparation & PCA
```powershell
python -B -m data_pipeline.yellow_rust.preprocessing.prepare_data `
    --source "D:/beyond-visible-spectrum-ai-for-agriculture-2025.zip" `
    --audit-dir data_pipeline/yellow_rust/reports/current_audit `
    --output-dir data_pipeline/yellow_rust/outputs/severity_v1
```

### Step 4: Run the Complete Test Suite (85 Tests)
```powershell
python -B -m unittest discover -s data_pipeline/yellow_rust/tests -v
```

### Step 5: Score Model Predictions
```powershell
python -B -m data_pipeline.yellow_rust.evaluation.regression_metrics `
    --dataset-dir data_pipeline/yellow_rust/outputs/severity_v1 `
    --predictions path/to/val_predictions.csv `
    --split validation `
    --output reports/val_metrics.json
```

---

## 5. Quick Usage for Member 2 (Model Engineer)

```python
from pathlib import Path
from data_pipeline.yellow_rust.datasets.hyperspectral_dataset import create_dataloader

DATASET_DIR = Path("data_pipeline/yellow_rust/outputs/severity_v1")

# Load precomputed 2-channel PCA data
train_loader = create_dataloader(DATASET_DIR, split="train", representation="pca", batch_size=16)

for batch in train_loader:
    images = batch["image"]      # Shape: [16, 2, 128, 128], torch.float32
    targets = batch["target"]    # Shape: [16], torch.float32 in [0, 100]
    sample_ids = batch["sample_id"]
    break
```

See [`MEMBER_2_HANDOFF.md`](MEMBER_2_HANDOFF.md) and [`reports/MEMBER_1_FINAL_REPORT.md`](reports/MEMBER_1_FINAL_REPORT.md) for complete details.
