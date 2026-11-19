# Public source documentation and remaining requirements

## Scope

This supplements the archive-only dataset inspection report. Public descriptions
are not substituted for missing per-sample metadata. No dataset was downloaded,
modified or processed during this review.

The user selected verified plot or parent-image grouping rather than exploratory
sample-level splits. Preparing spatially separated model-development data remains
blocked until a provenance mapping is supplied.

## Findings from the exact 2025 competition

### Target definition

In the competition discussion, the host states:

> The task is to predict the percentage of crop disease in patched image from 1 to 100(int)

Source: https://www.kaggle.com/competitions/beyond-visible-spectrum-ai-for-agriculture-2025/discussion/574461

The competition overview lists Mean Squared Error as the metric:

https://www.kaggle.com/competitions/beyond-visible-spectrum-ai-for-agriculture-2025/overview

This supports an image-level disease-percentage regression target, rather than
101 disease categories. However, the actual CSV includes 0, which the quoted
1–100 description does not explain. Preserve all original numeric labels; do not
remove zero labels, assign disease class names or invent a denominator for the
percentage. The annotation procedure also remains undocumented in the inspected
sources.

### Spectral and acquisition descriptions

The official data page names an S185 sensor, a 450–950 nm range, 4 nm spectral
resolution and 125 bands. It lists acquisition on 3 May and 8 May 2019:

https://www.kaggle.com/competitions/beyond-visible-spectrum-ai-for-agriculture-2025/data

These are global acquisition statements, not a mapping from sample IDs to dates,
plots, locations or parent scenes. They do not establish repeated observations of
the same plot, future targets, or forecasting support.

The same description says the first 10 and last 14 bands were excluded, leaving
100 bands. This contradicts both the supplied 125-channel arrays and the arithmetic
125 − 10 − 14 = 101. Retain all supplied channels pending clarification; do not
reconstruct wavelength centres from a range or treat spectral resolution as a
verified band-spacing vector.

An explicit NPY axis specification, wavelength ordering, radiometric units,
calibration and nodata convention remain unconfirmed. The last dimension being
125 is an observation about the supplied arrays, not independent calibration
metadata. The data description also says downy mildew while the overview refers
to wheat stripe rust; disease identity needs source clarification.

### Zero values

The host's reply states:

> Hi, it's normal that part of the patch 0.

Source: https://www.kaggle.com/competitions/beyond-visible-spectrum-ai-for-agriculture-2025/discussion/574621

This does not define zero as nodata or explain wholly zero images. The actual
archive audit identified 231 entirely zero arrays, including identical inputs with
conflicting targets. Partial zero pixels must not be automatically masked using
this reply as evidence.

## Required next input

Provide the location of an existing mapping or original acquisition metadata with:

- A sample identifier matching the original CSV `id` values.
- A verified plot or parent-scene identifier for each sample being considered.
- The meaning of that group: whether samples share a plot, source image, flight or
  acquisition, and whether images can overlap spatially.
- Observation dates when available, plus persistent plot identity across dates if
  temporal preparation is required.

Do not manufacture this table from filename numbering, ZIP timestamps or array
similarity. If multiple source images cover the same plot, separate parent-image
IDs alone may not prevent spatial leakage; group assignments must reflect that
relationship. A schema-only example would not count as provenance evidence.

## Implementation plan after provenance is supplied

1. Validate the mapping against real archive IDs, including missing or duplicate
   assignments and plots appearing in multiple source scenes or dates.
2. Record the damaged array and signal-free images in a quality-exclusion manifest;
   preserve all originals and distinguish exclusions from physically deleted data.
3. Retain the supplied 125 candidate channels and raw numeric targets. Confirm an
   appropriate finite-value and partial-zero policy without claiming reflectance
   calibration.
4. Assign complete verified spatial groups to train, validation and test using a
   reproducible seed; check that there are enough independent labeled groups and
   that no plot or overlapping parent scene crosses partitions. Keep official
   unlabeled test IDs separate from local supervised evaluation partitions.
5. Fit normalization only on accepted training data. Assess PCA's training-only
   explained variance before choosing whether to produce a reduced representation;
   preserve a full-channel version independently.
6. Prepare consistent arrays and a regression-target loader. Add patch extraction
   only if the patch policy is compatible with the image-level percentage target.
7. Save provenance, exclusion decisions, splits, transformations and metadata;
   validate output shapes, finite values, raw target preservation, group separation
   and unchanged sources. Supply executable Member 2 handoff instructions.

All new code and generated outputs remain inside `data_pipeline/yellow_rust/`.
A genuine spatial or temporal guarantee is not replaced by a random sample split,
and no model development, training or model evaluation is included.
