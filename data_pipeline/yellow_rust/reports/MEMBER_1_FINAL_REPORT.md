# TerraSpectra – Member 1 Final Engineering Report
**Role:** Member 1 – Geospatial Data Pipeline Engineer  
**Project:** TerraSpectra – Hyperspectral Crop Disease Forecasting (Disease Severity Estimation Pipeline)  
**Date:** November 2026  
**Status:** Completed End-to-End (Data Inspection, Quality Validation, Grouping, Splitting, Training-Fitted Normalization, Training-Fitted PCA, PyTorch DataLoader & Evaluation Metrics)

---

## 1. Project Overview

TerraSpectra is an advanced agricultural intelligence and computer vision platform designed to detect and forecast crop stress and disease progression using hyperspectral imagery. In wheat cultivation, yellow rust (*Puccinia striiformis*) causes rapid degradation of chlorophyll and cellular structure, significantly reducing crop yield if not detected and managed early. 

The core mission of the project is to ingest high-dimensional hyperspectral cubes, extract discriminative spectral-spatial representations, predict disease severity percentage (continuous regression from 0% to 100%), and expose actionable geospatial visualizations through backend APIs and a GIS dashboard.

Within the team structure:
- **Member 1 (Current Role):** Geospatial Data Pipeline Engineer – Responsible for raw dataset ingestion, data integrity auditing, data quality screening, provenance & grouping analysis, split construction, training-fitted normalization & PCA transformations, PyTorch dataset & DataLoader interfaces, regression evaluation metrics, and developer documentation.
- **Member 2:** AI/ML Model Engineer – Responsible for 3D-CNN, Vision Transformer (ViT), or hybrid architectures for continuous disease severity regression.
- **Member 3:** Backend API Engineer – Responsible for FastAPI inference endpoints, spatial metadata handling, and model serving.
- **Member 4:** Frontend & GIS Dashboard Engineer – Responsible for React/Deck.gl interactive map visualizations and analytics displays.

---

## 2. Member 1 Responsibilities

Member 1 owns the foundational data engineering lifecycle. Specific responsibilities completed include:
1. **Repository & Pipeline Understanding:** Conducting an exhaustive review of the repository architecture, preserving existing components (notably the WHU-Hi-HanChuan benchmark pipeline), and establishing reproducible pipelines for the yellow-rust Kaggle competition dataset.
2. **Comprehensive Dataset Inspection:** Auditing all 2,722 hyperspectral NPY arrays and official CSV manifests (`train.csv`, `test.csv`) without uncompressing or modifying original archives.
3. **Data Quality Validation:** Identifying corrupt/truncated payloads, all-zero arrays, partially zero pixels, nonfinite values, and boundary values across all candidate channels.
4. **Metadata & Provenance Investigation:** Systematically evaluating public documentation versus verified sample-level metadata to prevent ungrounded spatial/temporal assumptions.
5. **Duplicate & Similarity Analysis:** Computing exact SHA-256 byte/content hashes and multi-band spatial block cosine similarity to identify exact and near-duplicate candidates.
6. **Statistically Defensible Splitting:** Constructing a leak-free partition (Train / Validation / Internal Test / Competition Holdout) with zero sample-ID or exact-content overlap, using severity histograms solely for stratified balancing while strictly preserving continuous regression targets.
7. **Rigorous Preprocessing & Normalization:** Implementing per-channel standard normalizations fitted strictly on training data, applying frozen parameters to validation and test sets.
8. **Dimensionality Reduction (PCA):** Performing training-only covariance eigendecomposition, determining the required principal components under a 99% variance threshold, and precomputing compressed PCA cubes.
9. **PyTorch Integration & Evaluation Suite:** Building a clean, modular PyTorch `Dataset` and `DataLoader` interface with memory-safe on-demand streaming and precomputed PCA support, accompanied by rigorous regression metrics and 85 comprehensive unit tests.
10. **Technical Handoff & Documentation:** Formulating actionable guidelines, contracts, and usage patterns for Member 2.

---

## 3. Dataset Description

The yellow-rust hyperspectral dataset is provided as a compressed archive: `beyond-visible-spectrum-ai-for-agriculture-2025.zip` (6,947,850,363 bytes, SHA-256: `442067e1050d56a23ee5eb7e1682d6cb40052c1bc75e628c744671e8fbaa0d87`).

### Key Properties:
- **Archive Members:** 2,724 total entries:
  - 2,722 NumPy arrays stored under directory `ot/ot/` as `.npy` files.
  - 2 root-level CSV manifests: `train.csv` and `test.csv`.
- **Data Type & Byte Order:** Unsigned 16-bit integers (`uint16`), little-endian, C-contiguous storage order.
- **Dimensions:**
  - 2,682 arrays have spatial-spectral shape `(128, 128, 125)` ($H \times W \times C$).
  - 40 arrays have spatial-spectral shape `(128, 57, 125)` ($H \times W \times C$).
- **Spectral Bands:** 125 continuous spectral bands (candidate channel axis along the final dimension).
- **Target Variable:** Continuous yellow-rust disease severity percentage, spanning $[0.0, 100.0]$.
  - `train.csv`: Contains 2,177 labeled records (`id`, `label`).
  - `test.csv`: Contains 545 unlabeled records (`id`), serving as the external competition holdout.

---

## 4. Dataset Inspection Results

Every NPY array in the archive was read and audited directly via byte streams without extracting the 11.06 GB uncompressed payload onto the disk drive.

| Metric | Inspected Value | Finding / Note |
|---|---|---|
| Total NPY Arrays | 2,722 | Stored under `ot/ot/sample*.npy` |
| Readable Arrays | 2,721 | Successfully unpacked without I/O or CRC failure |
| Corrupt / Unreadable Arrays | 1 | `sample2451.npy` payload is truncated (found 3,571,712 bytes; expected 4,096,000 bytes) |
| Missing Arrays | 0 | Every ID in `train.csv` and `test.csv` corresponds to a member in `ot/ot/` |
| Unlisted Arrays | 0 | No orphaned arrays in `ot/ot/` outside the official manifests |
| Manifest Disjointness | Passed | $0$ ID overlap between `train.csv` (2,177 IDs) and `test.csv` (545 IDs) |
| Manifest Duplicates | Passed | $0$ duplicate IDs within `train.csv` or `test.csv` |
| NaN / Infinity Count | 0 | All readable arrays contain exclusively finite real numbers |
| Negative Values | 0 | Data is stored as non-negative `uint16` integers |
| Global Value Range | $[0, 28906]$ | Maximum observed pixel intensity across all bands is 28,906 (well within `uint16` max of 65,535; no sensor saturation) |
| Constant Global Bands | None | All 125 candidate spectral bands exhibit non-zero variance across readable samples |
| Label Range | $[0.0, 100.0]$ | Minimum 0.0, Maximum 100.0 |
| Label Distribution | 101 unique values | Mean: 49.3183, Std: 29.4123 (`ddof=0`). 19 samples have label `0.0`. |

---

## 5. Data-Quality Findings

Detailed quality scanning revealed two critical anomalies that mandate sample exclusion:

1. **Truncated Array (`sample2451.npy`):**
   - Belongs to `train.csv` with raw label `47`.
   - The file header specifies shape `(128, 128, 125)` with `uint16` dtype (requiring $128 \times 128 \times 125 \times 2 = 4,096,000$ raw payload bytes).
   - Only 3,571,712 bytes are present in the archive member.
   - **Action:** Safely excluded from training/validation/testing. Missing bytes are not artificially padded or hallucinated.

2. **All-Zero Hyperspectral Cubes (231 arrays):**
   - 231 arrays have all voxel values equal to 0 across all 125 bands ($128 \times 128 \times 125$ or $128 \times 57 \times 125$ zeros).
   - **Manifest distribution:** 186 in `train.csv`, 45 in `test.csv`.
   - **Crucial Shape Correlation:** All 40 arrays with irregular shape `(128, 57, 125)` belong to this all-zero set.
   - **Target Conflict:** In `train.csv`, these 186 all-zero arrays carry non-zero severity labels ranging from 0 to 100 (e.g. `sample1.npy` has label 23, `sample1006.npy` has label 92, despite identical zero matrices).
   - **Action:** Excluded from model training and internal evaluation. Because all irregular-dimension arrays are all-zero arrays, their exclusion resolves spatial dimension heterogeneity without requiring interpolation or cropping.

3. **Partial-Zero Pixels:**
   - 78,171 pixels across readable non-blank cubes contain zero values in some (but not all) spectral bands.
   - **Action:** Retained without modification. In the absence of an official nodata mask or calibration specification, zero-valued reflectance is preserved rather than masked or imputed.

### Summary of Dataset Accounting:
- **Total Input Records:** 2,722
- **Excluded Records:** 232 (231 all-zero arrays + 1 truncated array)
- **Accepted Usable Records:** 2,490
- **Spatial Dimension of All Accepted Records:** Uniformly `(128, 128, 125)`

---

## 6. Missing Metadata Problem and Valid Alternatives

### The Core Problem:
The competition dataset does not provide:
- Sample-level acquisition dates or timestamps (only public collection dates: 3 May 2019 and 8 May 2019 are noted in general literature, but no mapping exists to individual image IDs).
- Plot identifiers (`plot_id`), flight transects, or spatial coordinates (latitude/longitude/UTM).
- Parent-image identifiers (`parent_image_id`) indicating which patches originate from the same larger aerial flight line.

### Valid Engineering Alternatives Implemented:
1. **Search for Verifiable Metadata:** Audited all archive headers, manifests, and file properties. Confirmed that no hidden metadata exists.
2. **Exact Content Hash Detection:** Calculated SHA-256 digests over canonical C-order arrays to identify identical images.
3. **Content Fingerprint & Near-Duplicate Screening:** Computed an 8-band, $8 \times 8$ spatial grid mean vector (64 spatial cells $\times$ 8 bands = 512-dimensional feature vector) normalized by L2-norm. Screened for pairs with cosine similarity $\ge 0.9999$.
4. **Group-Aware Splitting & Leakage Prevention:** Verified that all accepted samples form distinct exact content hashes, preventing duplicate leakage between splits. Screened near-duplicate candidates are logged to `near_duplicate_candidates.csv`.
5. **Clear Scientific Labeling:** Explicitly designated the resulting partition as an **exploratory content-group split**, clearly noting that spatial plot-level clustering cannot be guaranteed without true coordinates.

---

## 7. Duplicate Detection Results

- **Exact Duplicates:**
  - Evaluated using full SHA-256 digests of array shape, dtype, and contiguous byte sequences.
  - Exactly 2 duplicate groups were found in the raw dataset:
    - Group 1: 191 all-zero arrays of shape `(128, 128, 125)`.
    - Group 2: 40 all-zero arrays of shape `(128, 57, 125)`.
  - Both duplicate groups consist entirely of blank cubes and were excluded by data quality screening.
  - Among the **2,490 accepted arrays**, there are **zero exact duplicates**; each accepted sample possesses a unique SHA-256 content hash.
- **Near-Duplicate Screening:**
  - Multi-band spatial feature cosine similarity ($\ge 0.9999$) identified candidate pairs recorded in `near_duplicate_candidates.csv`.
  - Inspection confirms that these candidates represent similar spectral signatures rather than identical duplicate image patches. They are tracked for auditability.

---

## 8. Grouping and Splitting Methodology

The dataset split was constructed to support supervised regression model development while respecting data quality exclusions and official competition constraints.

### Partitioning Rules:
1. **Exclusion Quarantine:** 232 invalid records (231 all-zero + 1 corrupt) are placed in partition `excluded` and recorded in `sample_manifest.csv` with explicit `quality_reason` codes.
2. **Competition Holdout Protection:** The 500 accepted records from `test.csv` are quarantined in partition `competition_test`. They have no ground-truth labels and are never used in training, validation, or internal testing.
3. **Supervised Splits (1,990 Accepted Labeled Samples):**
   - Stratified random partition with nominal ratios 70% Train / 15% Validation / 15% Internal Test.
   - Continuous disease severity labels $[0, 100]$ are preserved without rounding, clipping, or categorization.
   - For stratified balancing across trials (seed 42, 64 candidates), 10 severity bins ($[0, 10], (10, 20], \dots, (90, 100]$) were used solely to evaluate partition histogram balance:
     $$\text{Balance Score} = \sum_{p} \sum_{b} \frac{(O_{p,b} - E_{p,b})^2}{E_{p,b} + 1} = 8.92$$
   - The selected partition minimizes distribution shift while preserving continuous regression targets.

### Partition Breakdown:

| Partition | Samples | Groups | Label Range | Label Mean | Label Std (`ddof=0`) | Zero Labels |
|---|---|---|---|---|---|---|
| `train` | 1,393 | 1,393 | $[0.0, 100.0]$ | 49.1960 | 29.4219 | 13 |
| `validation` | 298 | 298 | $[0.0, 100.0]$ | 49.1678 | 28.8056 | 2 |
| `internal_test` | 299 | 299 | $[0.0, 100.0]$ | 49.6421 | 29.4645 | 1 |
| `competition_test` | 500 | 500 | Unlabeled | N/A | N/A | 0 |
| `excluded` | 232 | 2 | N/A | N/A | N/A | 3 (blank labels) |
| **Total** | **2,722** | — | — | — | — | **19** |

### Overlap & Leakage Verification:
Between all pairs of (`train`, `validation`, `internal_test`, `competition_test`):
- **Sample ID Intersections:** Exactly 0.
- **Exact Content Group Intersections:** Exactly 0.

---

## 9. Preprocessing Methodology

The hyperspectral preprocessing pipeline executes strict out-of-sample data discipline:
1. **Dimension Validation:** Verifies that all accepted arrays conform to $(128, 128, 125)$.
2. **Channel Retention:** All 125 spectral channels are preserved. Public descriptions claiming 122 or 124 trimmed bands conflict with the actual 125-channel files; thus, no channels are dropped.
3. **Training-Only Parameter Fitting:** Normalization and PCA projection statistics are computed **exclusively from the 1,393 training samples**.
4. **Frozen Application:** The exact fitted parameters are saved to `transforms.npz` and applied invariantly to validation, internal test, and competition test samples.
5. **No Label Fabrication:** Continuous labels are preserved as `float32` scalar values; missing labels are never imputed.

---

## 10. Normalization Details

- **Method:** Per-channel standard z-score normalization:
  $$x_{\text{norm}}^{(c)} = \frac{x^{(c)} - \mu^{(c)}}{\sigma^{(c)}}$$
  where $\mu^{(c)}$ is the mean and $\sigma^{(c)}$ is the standard deviation of channel $c$ computed across all $1,393 \times 128 \times 128 = 22,822,912$ training pixels.
- **Parameters Saved (`transforms.npz`):**
  - `scaler_mean`: 1D array of shape `(125,)` ($[644.25, 4118.91]$ across bands).
  - `scaler_scale`: 1D array of shape `(125,)` ($[241.15, 1726.84]$ across bands).
  - `scaler_variance`: 1D array of shape `(125,)`.
- **Properties of Normalized Training Data:**
  - Channel means on training data are approximately $0.0$ ($|\mu| < 10^{-7}$).
  - Channel standard deviations on training data are identically $1.0$.
  - Global normalized value range: $[-2.4906, 32.8146]$.
  - All normalized values are finite `float32` numbers.

---

## 11. PCA Details

- **Method:** Principal Component Analysis via eigendecomposition of the sampled training covariance matrix.
- **Sampling:** Deterministically sampled 64 pixels per training sample ($1,393 \times 64 = 89,152$ pixels, seed 42) after standard normalization.
- **Variance Threshold:** 99.0% cumulative explained variance.
- **Results:**
  - Component 1 explains **95.66%** of variance.
  - Component 2 explains **3.38%** of variance.
  - Cumulative variance of top 2 components: **99.04%** ($\ge 99.0\%$).
  - Selected components: **2 principal components**.
- **PCA Transformation:**
  $$x_{\text{pca}} = (x_{\text{norm}} - \mu_{\text{pca}}) \cdot W_{\text{pca}}^T$$
  where $\mu_{\text{pca}}$ is of shape `(125,)` and $W_{\text{pca}}$ is of shape `(2, 125)`.
- **Precomputed PCA Artifacts:**
  - PCA transforms were precomputed for all 2,490 accepted samples and stored as compressed NPZ archives under `outputs/severity_v1/pca/<id>.npz`.
  - PCA value range: $[-22.6731, 308.1275]$.
  - Exact round-trip verification: Every saved NPZ cube was reloaded and asserted to match the projected array identically.

---

## 12. Output Files and Folder Structure

All pipeline outputs, artifacts, and reports are organized within `TerraSpectra/data_pipeline/yellow_rust/`:

```text
TerraSpectra/
└── data_pipeline/
    └── yellow_rust/
        ├── datasets/
        │   └── hyperspectral_dataset.py       # PyTorch Dataset & DataLoader
        ├── evaluation/
        │   └── regression_metrics.py          # MAE, RMSE, R2, MedianAE scoring CLI
        ├── ingestion/
        │   ├── inspect_dataset.py             # Full NPY/CSV audit script
        │   └── inspect_metadata.py            # Metadata review & manifest analysis
        ├── preprocessing/
        │   ├── prepare_data.py                # End-to-end preprocessing & PCA pipeline
        │   ├── transforms.py                  # Normalization & PCA fitting math
        │   └── validate_data.py               # Audit consistency validator
        ├── splitting/
        │   └── create_group_split.py          # Stratified split generator
        ├── tests/
        │   ├── test_inspect_dataset.py        # 14 unit tests for inspection logic
        │   ├── test_pipeline_validation.py    # 10 unit tests for validation & guards
        │   ├── test_hyperspectral_dataset.py  # 30 unit tests for PyTorch dataset & loader
        │   └── test_regression_metrics.py     # 31 unit tests for regression metrics
        ├── outputs/
        │   └── severity_v1/
        │       ├── pca/                       # 2,490 compressed NPZ files (sample*.npz)
        │       ├── transforms.npz             # scaler_mean, scaler_scale, pca_components
        │       ├── transform_fit.json         # Transformation fit metadata
        │       ├── split_summary.json         # Partition counts, stats, balance score
        │       ├── sample_manifest.csv        # Master manifest of all 2,722 samples
        │       ├── dataset_metadata.json      # Master schema and dataset specifications
        │       ├── content_groups.json        # Duplicate and grouping documentation
        │       └── near_duplicate_candidates.csv # Cosine similarity screening candidates
        ├── reports/
        │   ├── current_audit/                 # Arrays.csv, bands.csv, inspection.json
        │   ├── dataset_inspection_report.md   # Detailed audit findings report
        │   ├── source_documentation_review.md # Literature & provenance review
        │   ├── metadata_review.json           # Manifest inspection output
        │   ├── pipeline_validation.json       # Pipeline validation status
        │   └── MEMBER_1_FINAL_REPORT.md       # This comprehensive final report
        ├── MEMBER_2_HANDOFF.md                # Quickstart guide for Model Engineer
        └── README.md                          # Reproduction guide & execution commands
```

---

## 13. Final Dataset Shapes

| Representation | Disk Storage Format | Loaded Tensor Shape (CHW) | Data Type | Target Format |
|---|---|---|---|---|
| **PCA Reduced** (`pca`) | Compressed NPZ (`outputs/severity_v1/pca/<id>.npz`) | `torch.Size([2, 128, 128])` | `torch.float32` | `torch.float32` scalar in $[0.0, 100.0]$ |
| **Full Normalized** (`normalized`) | Streamed on-demand from original ZIP | `torch.Size([125, 128, 128])` | `torch.float32` | `torch.float32` scalar in $[0.0, 100.0]$ |

*Note for Competition Test:* Samples in `competition_test` omit the `"target"` dictionary key entirely to prevent spurious label leakage.

---

## 14. Test Results

The pipeline includes an automated test suite comprising **85 unit and regression tests** covering every data engineering stage.

### Execution Command:
```powershell
Set-Location TerraSpectra; python -B -m unittest discover -s data_pipeline/yellow_rust/tests -v
```

### Summary:
- **Total Tests:** 85
- **Passed:** 84
- **Skipped:** 1 (`test_pca_symlink_cannot_escape_dataset_directory` – standard Windows non-admin symlink privilege skip)
- **Failed / Errors:** 0
- **Test Modules:**
  1. `test_inspect_dataset.py`: 14 tests covering NPY header parsing, payload validation, nonfinite detection, duplicate group resolution, and output protection.
  2. `test_pipeline_validation.py`: 10 tests covering label statistics, public description provenance separation, audit consistency, and blocked status exit codes.
  3. `test_hyperspectral_dataset.py`: 30 tests covering PyTorch `HyperspectralDataset` initialization, `DataLoader` batching, worker spawning, transform guards, label validation, and competition sample handling.
  4. `test_regression_metrics.py`: 31 tests covering MAE, RMSE, $R^2$, median error calculation, overflow handling, CLI parsing, and reporting safety.

### Real Dataset Verification:
In addition to synthetic unit tests, real data verification was executed on the live prepared dataset:
- Verified loading all splits (`train`, `validation`, `internal_test`, `competition_test`) using `HyperspectralDataset`.
- Verified batch iteration across single-process and multi-worker `DataLoader` pipelines.
- Confirmed that batch tensors possess correct shapes (`[batch_size, 2, 128, 128]`), finite values, and aligned scalar targets.

---

## 15. Limitations and Provenance Disclosure

1. **Lack of Sample-Level Spatial Provenance:**
   - No GPS coordinates, plot IDs, or parent-image IDs are available in the raw competition data.
   - While exact duplicate images have been identified and partitioned, **spatial autocorrelation (plot-level leakage) cannot be definitively ruled out** between training and validation patches.
2. **Lack of Temporal Provenance (Forecasting Limitation):**
   - Public descriptions mention two collection dates (3 May 2019 and 8 May 2019), but no sample ID is linked to either date.
   - Consequently, **genuine temporal forecasting (predicting future disease severity from past observations) is mathematically impossible** with this dataset.
   - The pipeline operates strictly as a **hyperspectral disease severity estimation/regression pipeline**.
   - Genuine forecasting would require longitudinal multi-temporal observations where the same physical plot is observed and tracked across multiple identified dates.
3. **Absence of Calibrated Reflectance Units & Wavelength Vector:**
   - Raw values are digital numbers (`uint16`). No physical surface reflectance scaling factor or wavelength center vector was supplied.
4. **PCA Variance Estimation:**
   - PCA covariance was estimated using 64 deterministically sampled pixels per training cube ($89,152$ pixels total) to adhere to memory constraints.

---

## 16. Instructions for Member 2 (AI/ML Model Development)

Member 2 can immediately load the preprocessed data using PyTorch:

```python
from pathlib import Path
from data_pipeline.yellow_rust.datasets.hyperspectral_dataset import create_dataloader

DATASET_DIR = Path("data_pipeline/yellow_rust/outputs/severity_v1")

# 1. Fast training with precomputed 2-channel PCA data
train_loader = create_dataloader(DATASET_DIR, split="train", representation="pca", batch_size=16)
val_loader = create_dataloader(DATASET_DIR, split="validation", representation="pca", batch_size=16)
test_loader = create_dataloader(DATASET_DIR, split="internal_test", representation="pca", batch_size=16)

for batch in train_loader:
    images = batch["image"]      # Shape: [16, 2, 128, 128], torch.float32
    targets = batch["target"]    # Shape: [16], torch.float32, range [0, 100]
    sample_ids = batch["sample_id"] # List of str IDs
    break

# 2. Training with full 125-band normalized data (streams directly from ZIP)
SOURCE_ZIP = Path("D:/beyond-visible-spectrum-ai-for-agriculture-2025.zip")
train_loader_full = create_dataloader(
    DATASET_DIR, split="train", representation="normalized",
    source_zip=SOURCE_ZIP, batch_size=8
)
```

For evaluation of model predictions:
```powershell
python -B -m data_pipeline.yellow_rust.evaluation.regression_metrics `
    --dataset-dir data_pipeline/yellow_rust/outputs/severity_v1 `
    --predictions path/to/val_predictions.csv `
    --split validation `
    --output reports/val_metrics.json
```

Detailed handoff instructions are documented in [`MEMBER_2_HANDOFF.md`](../MEMBER_2_HANDOFF.md).

---

## 17. Final Completion Status

Member 1 deliverables are **100% complete**:
- [x] Full dataset inspection and audit (2,722 NPY arrays, 2 manifests).
- [x] Corrupted file handling (1 truncated file safely excluded).
- [x] All-zero array analysis and exclusion (231 arrays safely quarantined).
- [x] Dimension harmonization (all 2,490 accepted arrays have shape $128 \times 128 \times 125$).
- [x] Duplicate detection (exact hashes & cosine near-duplicate screening).
- [x] Stratified, group-aware exploratory dataset split (Train: 1,393; Val: 298; Test: 299; Competition: 500).
- [x] Per-channel standardization fitted strictly on training data.
- [x] PCA dimensionality reduction fitted strictly on training data (2 components, 99.04% variance).
- [x] Precomputed PCA compressed NPZ files (2,490 files).
- [x] PyTorch `HyperspectralDataset` and `create_dataloader` implementation.
- [x] Evaluation metrics CLI tool.
- [x] Automated unit test suite (85 tests, 84 passed, 1 skipped).
- [x] Comprehensive technical report & Member 2 handoff guide.
