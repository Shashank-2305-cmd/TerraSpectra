# TerraSpectra – Member 2 Handoff Guide
**Recipient:** Member 2 – AI/ML Model Engineer  
**From:** Member 1 – Geospatial Data Pipeline Engineer  
**Subject:** Yellow-Rust Disease Severity Dataset, DataLoaders, and Evaluation Pipeline  
**Status:** Ready for Model Training and Experimentation

---

## 1. Quick Start

All preprocessed data, metadata, and PyTorch dataset utilities are ready inside `data_pipeline/yellow_rust/`.

You can immediately start training with precomputed 2-channel PCA tensors (fast, disk-backed) or stream the full 125-channel normalized cubes on-demand.

### Minimal PyTorch Training Example

```python
import torch
from pathlib import Path
from data_pipeline.yellow_rust.datasets.hyperspectral_dataset import create_dataloader

DATASET_DIR = Path("data_pipeline/yellow_rust/outputs/severity_v1")

# Fast 2-channel PCA DataLoader (Recommended for rapid prototyping)
train_loader = create_dataloader(
    dataset_dir=DATASET_DIR,
    split="train",
    representation="pca",
    batch_size=16,
    num_workers=0,  # Or >0 for multi-processing
    seed=42,
)
val_loader = create_dataloader(
    dataset_dir=DATASET_DIR,
    split="validation",
    representation="pca",
    batch_size=16,
    num_workers=0,
)

for batch in train_loader:
    images = batch["image"]        # Tensor: [16, 2, 128, 128], torch.float32
    targets = batch["target"]      # Tensor: [16], torch.float32, range [0, 100]
    sample_ids = batch["sample_id"]# Tuple of strings: ('sample100.npy', ...)
    
    # Forward pass:
    # predictions = model(images)  # Expected output shape: [16] or [16, 1]
    break
```

---

## 2. Dataset Representations & Shapes

We provide two data representations:

### Option A: Precomputed PCA Representation (`representation="pca"`)
- **Channel count:** 2 principal components (captures **99.04%** of spectral variance).
- **Loaded Tensor Shape:** `[Batch_Size, 2, 128, 128]` (PyTorch `CHW` ordering).
- **Data Type:** `torch.float32`.
- **Value Range:** $[-22.67, 308.13]$.
- **Storage:** Precomputed and stored as individual compressed NPZ archives in `outputs/severity_v1/pca/`. Fast loading, zero decompression bottleneck.
- **Recommended For:** Initial model benchmarking, 2D CNNs, ResNets, Vision Transformers, baseline iteration.

### Option B: Full Normalized Representation (`representation="normalized"`)
- **Channel count:** All 125 original spectral channels.
- **Loaded Tensor Shape:** `[Batch_Size, 125, 128, 128]` (PyTorch `CHW` ordering).
  *For 3D-CNNs, add a channel dimension:* `images.unsqueeze(1)` $\rightarrow$ `[Batch_Size, 1, 125, 128, 128]` ($B \times C \times D \times H \times W$).
- **Data Type:** `torch.float32`.
- **Value Range:** $[-2.49, 32.81]$ (z-score normalized per channel: mean $\approx 0$, std $= 1.0$).
- **Storage:** Read on-demand directly from the original ZIP (`source_zip=Path("...")`).
- **Recommended For:** 3D-CNNs, Spectral-Spatial Hybrid Networks, final high-accuracy models.

---

## 3. Partitions and Sample Counts

The dataset consists of **2,490 accepted usable samples** (232 problematic samples were excluded for data quality: 231 all-zero arrays and 1 corrupt array):

| Partition Name | Sample Count | Labels Available | Label Format | Purpose |
|---|---|---|---|---|
| `"train"` | **1,393** | Yes ($[0.0, 100.0]$) | `float32` scalar | Model training & gradient updates |
| `"validation"` | **298** | Yes ($[0.0, 100.0]$) | `float32` scalar | Hyperparameter tuning, model checkpointing |
| `"internal_test"` | **299** | Yes ($[0.0, 100.0]$) | `float32` scalar | Final unbiased offline evaluation |
| `"competition_test"` | **500** | No (unlabeled) | *Omitted* | Official competition test inference |

### Important Partitioning Rules:
- There is **zero overlap** between partitions (no shared sample IDs and no shared exact-content hashes).
- `"competition_test"` samples **do not have a `"target"` key** in their dictionary batch. Do not attempt to calculate validation loss on this split.

---

## 4. Target Variable Semantics

- **Target:** Yellow-rust disease severity percentage.
- **Form:** Continuous regression variable spanning $[0.0, 100.0]$.
- **Image-level Target:** The label is a **single scalar value per image cube**, representing the estimated disease severity percentage across the observed wheat plot.
- **Caution:** Do NOT treat this as a pixel-level segmentation mask. The label is image-level continuous severity, not a dense segmentation map.
- **Label Statistics (Training Set):**
  - Minimum: `0.0%`
  - Maximum: `100.0%`
  - Mean: `49.20%`
  - Standard Deviation: `29.42%`
  - Samples with `0.0%` severity: 13 samples (clean healthy wheat).

---

## 5. Loss Functions & Model Heads

### Recommended Architecture Heads:
For a model predicting continuous disease severity, end with a single linear output:
```python
import torch.nn as nn

class SeverityRegressor(nn.Module):
    def __init__(self, backbone):
        super().__init__()
        self.backbone = backbone
        self.regressor = nn.Sequential(
            nn.AdaptiveAvgPool2d((1, 1)),
            nn.Flatten(),
            nn.Linear(backbone.output_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 1),
            # Optional: nn.Sigmoid() * 100.0 to strictly bound output to [0, 100]
        )

    def forward(self, x):
        features = self.backbone(x)
        return self.regressor(features).squeeze(-1)
```

### Recommended Loss Functions:
1. `nn.SmoothL1Loss(beta=1.0)` / Huber Loss: Robust against potential outlier annotations.
2. `nn.MSELoss()`: Directly optimizes RMSE.
3. `nn.L1Loss()`: Directly optimizes MAE.

---

## 6. Offline Evaluation with `regression_metrics.py`

Once you have trained your model, generate a predictions CSV containing two columns:
```csv
id,prediction
sample100.npy,42.5
sample101.npy,78.2
```

Run the official evaluation tool from the `TerraSpectra` project root:

```powershell
python -B -m data_pipeline.yellow_rust.evaluation.regression_metrics `
    --dataset-dir data_pipeline/yellow_rust/outputs/severity_v1 `
    --predictions path/to/val_predictions.csv `
    --split validation `
    --output reports/val_metrics.json
```

The output JSON will provide:
- `mae`: Mean Absolute Error
- `rmse`: Root Mean Squared Error
- `r2`: $R^2$ coefficient of determination
- `median_absolute_error`: Median error
- `sample_count`: Verified number of evaluated samples (must equal 298 for validation, 299 for internal test)

---

## 7. What Is NOT in This Dataset (Important Constraints)

1. **No Temporal Forecasting:**
   The dataset does not contain persistent plot identifiers or sample-level timestamps. Consequently, this pipeline is for **hyperspectral disease severity estimation**, not longitudinal forecasting. Do not attempt to build recurrent/time-series models across sample IDs.
2. **No Known Wavelengths:**
   Channels are indexed $0 \dots 124$. Exact center wavelengths are not provided, so spectral indices like NDVI cannot be computed with calibrated wavelength formulas unless empirical band indices are chosen.
3. **Excluded Samples:**
   232 samples were excluded (231 blank arrays + 1 corrupt). The master manifest `outputs/severity_v1/sample_manifest.csv` records all 2,722 samples with their status and reasons.

---

## 8. File Locations & Summary

- Dataset Manifest: `data_pipeline/yellow_rust/outputs/severity_v1/sample_manifest.csv`
- Normalization Transforms: `data_pipeline/yellow_rust/outputs/severity_v1/transforms.npz`
- Split Summary: `data_pipeline/yellow_rust/outputs/severity_v1/split_summary.json`
- Precomputed PCA Files: `data_pipeline/yellow_rust/outputs/severity_v1/pca/`
- Full Technical Report: `data_pipeline/yellow_rust/reports/MEMBER_1_FINAL_REPORT.md`
