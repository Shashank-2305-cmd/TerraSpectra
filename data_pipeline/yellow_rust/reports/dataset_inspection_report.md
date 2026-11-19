# Yellow-rust dataset inspection and handoff

## Scope and current status

This is Member 1's read-only data audit, not a completed preprocessing pipeline.
The supplied archive does not define its label meaning, physical spectral axes,
plot relationships, or observation dates. Model-ready preprocessing and splitting
are intentionally blocked rather than based on invented metadata.

All additions and generated reports stay within `data_pipeline/yellow_rust/`.
The original ZIP is opened read-only and never extracted. Existing project files,
the WHU-Hi-HanChuan pipeline, and Member 2's model files are not imported or edited.
No model training is implemented.

## Files and purpose

Paths are relative to `data_pipeline/yellow_rust/`.

| File | Purpose |
| --- | --- |
| `ingestion/inspect_dataset.py` | Validate ZIP manifests and NPY payloads; inspect every readable array, per-band statistics, blank data and exact duplicates. |
| `tests/test_inspect_dataset.py` | Focused unit and regression tests using explicitly synthetic, temporary fixtures inside this folder. These are not proof of real-dataset quality. |
| `reports/repository_baseline.json` | SHA-256 and size of the 42 pre-existing project files, recorded before adding code. Git internals are excluded. |
| `reports/validation.json` | Executed unit-test results and comparison against the pre-existing project-file hashes. |
| `reports/inspection/inspection.json` | Executed audit summary, label-value distribution, file errors, duplicate groups, metadata gaps, decisions and original-ZIP hash verification. |
| `reports/inspection/arrays.csv` | One record per original NPY member, with manifest membership, raw label, header, size validation, readability and statistics. |
| `reports/inspection/bands.csv` | Per-channel pooled statistics over readable arrays, with invalid/zero/dtype-maximum counts and constant-array diagnostics. |
| `reports/dataset_inspection_report.md` | Human-readable findings, decisions, commands and Member 2 handoff. |

## Dataset inventory

Source: `beyond-visible-spectrum-ai-for-agriculture-2025.zip`.

```text
archive
  ot/ot/sample1.npy ... sample2722.npy
  train.csv
  test.csv
```

- 2,722 image-array members and two CSV files; no other metadata files.
- 2,682 NPY headers declare `(128, 128, 125)`.
- 40 NPY headers declare `(128, 57, 125)`.
- All headers declare `uint16`, in C order.
- The invariant last dimension is a candidate 125-channel axis, not independently
  verified wavelengths. No wavelength vector, sensor description, radiometric
  units, calibration, or nodata convention is included.
- `train.csv`: 2,177 unique `id,label` rows. Labels contain every integer value
  from 0 through 100, with 9 to 34 occurrences per value. These are **101 distinct
  numeric values**, not evidence of 101 disease classes or a severity percentage.
- `test.csv`: 545 unique IDs and **no labels**.
- The two manifests have no overlapping IDs, no missing image IDs, and no unlisted
  images. This does not establish spatial independence or distinct image content.
- Uncompressed archive contents total 11,058,304,935 bytes. Approximately 7.6 GB
  was free on the project drive at initial inspection, so extraction was avoided.

## Full execution results

The complete real-archive audit finished with exit code **2**: reports were saved,
but one array failed payload validation. This is a detected dataset defect, not a
successful preprocessing run. Every one of the 2,722 NPY members has a report row.

| Check | Executed result |
| --- | --- |
| Readable arrays | 2,721: 2,176 labeled and 545 unlabeled |
| Unreadable arrays | 1: `ot/ot/sample2451.npy`, listed in `train.csv`, raw label `47` |
| Damaged member's declared shape | `(128, 128, 125)`, `uint16` |
| Expected payload bytes | 4,096,000 |
| Actual payload bytes | 3,571,712: 524,288 bytes short |
| Entirely zero arrays | 231: 186 labeled and 45 unlabeled |
| Blank arrays by shape | 191 of shape `(128, 128, 125)`; all 40 narrow arrays of shape `(128, 57, 125)` |
| Exact duplicate groups | 2, with 191 and 40 members; both are blank-image groups |
| Duplicate groups crossing supplied train/test lists | Both groups |
| Duplicate groups with conflicting labeled targets | Both groups |
| Readable pixels audited | 44,217,344 |
| Readable scalar measurements audited | 5,527,168,000 |
| Pixels zero in every channel | 4,617,565 |
| Zero scalar measurements | 577,291,124 |
| NaN / infinity / negative measurements | 0 / 0 / 0 in readable arrays |
| Measurements equal to uint16 maximum, 65,535 | 0 |
| Observed value range | 0 to 28,906 |
| Globally constant candidate channels | None across readable arrays |
| Per-band means, minimum to maximum | 467.386113 to 2,214.479791 |
| Per-band population standard deviations, minimum to maximum | 483.968099 to 1,170.408603 |
| Bands reported | All 125 candidate channels |

No nonblank byte-identical duplicate group was detected. This does not rule out
near-duplicates or crops from the same source scene. No noise model or sensor
specification is supplied, so these diagnostics cannot certify that every channel
is free of sensor noise or physically calibrated.

### Preservation and verification

- Original ZIP size: **6,947,850,363 bytes**.
- SHA-256 before and after the complete scan both equal
  `442067e1050d56a23ee5eb7e1682d6cb40052c1bc75e628c744671e8fbaa0d87`.
- All **42** pre-existing project files match their pre-change SHA-256 hashes;
  no new project files exist outside the approved folder.
- **14 unit/regression tests passed**, with no failures, errors or skips. These
  exercise synthetic edge cases; the counts above come from the actual ZIP.
- Full label distributions, affected IDs and duplicate memberships are saved in
  `inspection/inspection.json` and `inspection/arrays.csv`. Band-level evidence
  is saved in `inspection/bands.csv`.

## Audit methodology and interpretation

The auditor validates unique member paths and sample IDs, required CSV fields,
header rank/type, declared versus actual payload size, and ZIP CRC while reading.
Arrays load with `allow_pickle=False`. Malformed members receive an error record;
inspection continues with other arrays. Header counts include structurally readable
headers even when their payload is invalid. Pixel statistics exclude unreadable
arrays, with that exclusion explicitly recorded; no source data is deleted.

Each readable array is checked for NaN, infinity, negative values, zeros, integer
maximum values, blank pixels, and constant candidate channels. Minimum, maximum,
mean and population standard deviation are recorded. Per-band moments are merged
using a numerically stable centered-variance calculation and weighted by the actual
number of finite pixels, so narrow images are not given disproportionate weight.

Exact duplicate detection uses SHA-256 of complete readable NPY member bytes.
Duplicate groups record IDs, distinct raw labels, conflicting labels and whether
identical bytes cross the supplied manifests. Different serializations, near-
duplicates, overlapping crops and shared parent scenes are not detected by this
check. ZIP entry modification timestamps are not used as observation dates.

A zero measurement is not automatically nodata; an integer maximum is not proof
of sensor saturation. Constant or zero-rich bands are flagged, not removed.
Finite numeric data alone is not evidence of a valid agricultural measurement.

## Preprocessing and split decisions

No cleaning, imputation, clipping, band removal, normalization, PCA, resizing,
patch extraction, label remapping, or train/validation/test splitting is applied.
No processed image outputs are created, so there is no final processed tensor
shape, fitted preprocessing configuration, or model-ready loader yet.

Reasons:

1. Truncated payloads must be replaced from a verified source or explicitly
   excluded under a documented policy. Do not pad or reconstruct missing bytes.
2. All-zero imagery needs a documented interpretation before any exclusion or
   invalid-value policy is chosen. Zero-filled inputs must not be treated as
   automatically valid just because they are finite.
3. Numeric labels could represent regression targets, ordinal scores, class IDs,
   or something else. Preserve their original values; do not bin them or assign
   healthy/diseased meanings to 0 and 100 without source documentation.
4. No coordinates, coordinate reference system, parent-image IDs, plot IDs, or
   observation dates are provided. `sample<number>` is a filename identifier,
   not a plot, location, acquisition date, or independent group.
5. Observations cannot be matched across dates. This archive alone does not
   establish support for temporal disease forecasting.
6. Random sample or pixel splits would not prevent shared-plot/scene leakage.
   Existing train/test membership is recorded, not certified as leakage-free.
   The supplied unlabeled test set cannot provide local supervised test metrics.
7. Normalize using training-only finite measurements after groups and the
   training partition are established. Assess PCA on training-only data and
   retain the original channels separately; do not select an arbitrary component
   count before that analysis.
8. Variable image widths need a target-aware shape policy. Cropping image-level
   targets or silently padding zeros could alter their meaning; no patch labels
   are inferred from an undefined image-level label.

## Reproduce the audit

Run from the existing `TerraSpectra` project root. The inspector requires only
NumPy plus Python's standard library. It was tested with Python 3.11.5 and NumPy
2.4.3; no libraries were installed and no dependency files were modified.

Initial run:

```bash
python -B data_pipeline/yellow_rust/ingestion/inspect_dataset.py --source "D:/beyond-visible-spectrum-ai-for-agriculture-2025.zip"
```

The default report directory is `data_pipeline/yellow_rust/reports/inspection`.
An existing output directory is rejected **before scanning**. For another run,
choose a fresh directory inside the approved folder:

```bash
python -B data_pipeline/yellow_rust/ingestion/inspect_dataset.py --source "D:/beyond-visible-spectrum-ai-for-agriculture-2025.zip" --output-dir data_pipeline/yellow_rust/reports/inspection_rerun
python -B -m unittest discover -s data_pipeline/yellow_rust/tests -v
```

`--source` is configurable; the dataset path is not hardcoded in the script.
`-B` prevents bytecode cache files. Reports are never overwritten, and output
locations outside `data_pipeline/yellow_rust/` are rejected. Full execution reads
the archive twice for source-hash verification in addition to scanning its
members, so execution time depends on the source drive.

Exit codes:

- `0`: inspection completed without unreadable arrays; this is **not** a
  declaration that data is model-ready. Read the quality and decision fields.
- `2`: inspection completed and reports were saved, but arrays had read or
  payload errors.
- `1`: fatal input, manifest, output, or source-integrity error.

## Member 2 handoff

Do not train from these audit artifacts or assume the existing WHU loader applies.
Use the report to review quality and request the missing source documentation.
The reports can be loaded without importing any preprocessing or model code:

```python
import csv
import json
from pathlib import Path

reports = Path("data_pipeline/yellow_rust/reports/inspection")
with (reports / "inspection.json").open(encoding="utf-8") as stream:
    inspection = json.load(stream)
with (reports / "arrays.csv").open(encoding="utf-8", newline="") as stream:
    samples = list(csv.DictReader(stream))

model_ready = inspection["decisions"]["model_ready"]
```

`model_ready` is intentionally false. `label_raw` preserves the original CSV
value; unlabeled IDs remain unlabeled. There is no classification mapping,
normalizer, PCA transform or supervised split to consume yet.

To continue, provide the dataset documentation defining `label` and the image
axes, calibration/nodata conventions, and any sample-to-parent-scene/plot/date
mapping. Explicitly confirm when such mappings do not exist. Resolve damaged
payloads and blank imagery with the dataset provider before preprocessing.
Keep future processed outputs inside this approved folder unless a different
location, such as `data/processed/yellow_rust/`, is explicitly approved.
