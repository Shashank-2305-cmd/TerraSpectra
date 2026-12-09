# Yellow Rust Dataset – Quality Summary

## 1. Dataset Overview

**Dataset:** Beyond Visible Spectrum AI for Agriculture 2025  
**Purpose:** Yellow Rust disease severity analysis  
**Source:** Kaggle competition dataset

The dataset contains hyperspectral sample arrays and corresponding disease severity labels.

| Attribute | Details |
|---|---|
| Training samples | 2,177 |
| Testing samples | 545 |
| Total samples | 2,722 |
| Training CSV columns | `id`, `label` |
| Testing CSV columns | `id` |
| Expected array shape | `(128, 128, 125)` |
| Data type | `uint16` |
| Number of spectral bands | 125 |
| Spatial dimensions | 128 × 128 |

The original dataset ZIP is approximately 6.47 GB. The inspection was performed directly from the ZIP without extracting all arrays.

## 2. Sample ID Validation

The training and testing CSV IDs were compared with the `.npy` files inside the ZIP archive.

| Validation check | Result |
|---|---:|
| Array files found | 2,722 |
| Unique CSV IDs | 2,722 |
| Duplicate CSV IDs | 0 |
| Missing array files | 0 |
| Unlisted array files | 0 |
| Train-test ID overlap | 0 |

All sample IDs were successfully matched with their corresponding array files.

## 3. Training Label Analysis

The training dataset contains numerical disease severity labels.

| Statistic | Value |
|---|---:|
| Minimum severity | 0 |
| Maximum severity | 100 |
| Mean severity | 49.32 |
| Median severity | 48 |
| Missing labels | 0 |
| Labels outside 0–100 | 0 |

The labels represent numerical severity values ranging from 0 to 100.

## 4. Spectral Array Quality Analysis

All 2,722 arrays were scanned to examine their dimensions, data types, value ranges and zero-valued pixels.

### Quality scan results

| Array status | Training | Testing | Total |
|---|---:|---:|---:|
| Valid | 1,813 | 444 | 2,257 |
| Partially zero | 177 | 56 | 233 |
| Completely zero – expected shape | 155 | 36 | 191 |
| Completely zero – unexpected shape | 31 | 9 | 40 |
| Unreadable | 1 | 0 | 1 |
| **Total** | **2,177** | **545** | **2,722** |

### Status descriptions

- **Valid:** Expected dimensions and no zero-valued pixels.
- **Partially zero:** Contains some zero-valued pixels.
- **Completely zero – expected shape:** Correct dimensions, but all values are zero.
- **Completely zero – unexpected shape:** All values are zero and dimensions differ from the expected shape.
- **Unreadable:** The array could not be loaded successfully.

### Unexpected dimensions

The 40 completely zero arrays with unexpected dimensions have shape:

`(128, 57, 125)`

The expected shape is:

`(128, 128, 125)`

No nonzero arrays with unexpected dimensions were found.

### Unreadable sample

One training sample, `sample2451.npy`, could not be read because its array data is truncated.

Its training label is 47.

The original file has been preserved. Missing spectral values will not be fabricated.

## 5. Data Quality Observations

1. All 2,722 sample IDs are accounted for.
2. No duplicate IDs or train-test overlap were detected.
3. All training labels are present and within the 0–100 range.
4. A total of 233 arrays contain partially zero-valued pixels.
5. A total of 231 arrays are completely zero.
6. One training array is unreadable.
7. Completely zero arrays have different severity labels, so zero-valued arrays cannot automatically be treated as healthy samples.

## 6. Preprocessing Decisions

The following decisions are proposed for the next preprocessing stage:

- Preserve the original dataset ZIP and CSV files.
- Maintain a quality-control record for every sample.
- Do not automatically discard partially zero arrays.
- Flag completely zero arrays for special handling.
- Flag the unreadable sample rather than attempting to reconstruct missing values.
- Retain all test sample IDs in the final prediction index.
- Coordinate with the model development team before deciding how unusable samples will be handled during training and inference.

## 7. Project Limitations

The available training CSV contains sample IDs and severity labels, but no explicit acquisition dates or plot identifiers.

Therefore, the available metadata does not establish a time-based forecasting relationship. The dataset supports numerical disease severity analysis, but a genuine future disease forecasting task would require additional temporal information or another suitable data source.

## 8. Output Files

The following quality inspection files have been generated:

- `data_pipeline/yellow_rust/inspect_yellow_rust.py` – dataset inspection script.
- `reports/yellow_rust/array_quality_report.csv` – sample-level quality inspection results.
- `reports/yellow_rust/quality_summary.md` – dataset quality summary.

---

Status:Dataset inspection and initial quality assessment completed. Further preprocessing and model integration remain pending.