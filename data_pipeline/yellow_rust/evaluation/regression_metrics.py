"""Regression metrics for supplied predictions; no model fitting or inference."""

import argparse
import csv
import math
from pathlib import Path
import sys

import numpy as np

from data_pipeline.yellow_rust.ingestion.inspect_dataset import (
    new_report_path,
    write_json_report,
)


MANIFEST_COLUMNS = (
    "id", "member", "label_raw", "official_manifest", "quality_status",
    "quality_reason", "exact_group", "partition", "npy_sha256", "pca_file",
)
SCORABLE_SPLITS = ("validation", "internal_test")


def _numeric_vector(values, name):
    if np.ma.isMaskedArray(values):
        raise ValueError(f"{name} must not be a masked array")
    try:
        array = np.asarray(values)
        if array.ndim != 1 or not array.size:
            raise ValueError(f"{name} must be a nonempty 1D numeric array")
        if array.dtype.kind not in "uif":
            raise ValueError(f"{name} must contain real numeric values")
        with np.errstate(over="raise", invalid="raise"):
            array = array.astype(np.float64)
    except (TypeError, OverflowError, FloatingPointError) as error:
        raise ValueError(f"{name} must contain finite numeric values") from error
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must contain only finite values")
    return array


def regression_metrics(targets, predictions):
    """Return regression errors; R2 is None for single or constant targets."""
    targets = _numeric_vector(targets, "targets")
    predictions = _numeric_vector(predictions, "predictions")
    if targets.size != predictions.size:
        raise ValueError("targets and predictions must be equally sized")

    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            errors = np.abs(targets - predictions)
            error_scale = errors.max()
            # Scale before squaring/summing to avoid needless overflow.
            scaled_errors = errors / error_scale if error_scale else errors
            mae = error_scale * np.mean(scaled_errors)
            rmse = error_scale * np.sqrt(np.mean(scaled_errors ** 2))
            median = error_scale * np.median(scaled_errors)
            r2 = None
            if targets.size >= 2 and not np.all(targets == targets[0]):
                target_scale = np.max(np.abs(targets))
                scaled_targets = targets / target_scale
                centered = scaled_targets - np.mean(scaled_targets)
                target_rms = np.sqrt(np.mean(centered ** 2))
                ratio = (rmse / target_scale) / target_rms
                r2 = float(1.0 - ratio ** 2)
    except FloatingPointError as error:
        raise ValueError("Metrics exceed the finite float64 range") from error

    result = {
        "mae": float(mae),
        "rmse": float(rmse),
        "r2": r2,
        "median_absolute_error": float(median),
        "sample_count": int(targets.size),
    }
    if any(value is not None and not math.isfinite(value)
           for value in result.values()):
        raise ValueError("Metrics exceed the finite float64 range")
    return result


def _read_indexed_csv(path, columns, allow_extra_columns=False):
    rows = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if (reader.fieldnames is None
                or len(reader.fieldnames) != len(set(reader.fieldnames))
                or not set(columns).issubset(reader.fieldnames)
                or (not allow_extra_columns and set(reader.fieldnames) != set(columns))):
            raise ValueError(f"{path}: expected columns {list(columns)}")
        for line, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path}:{line}: missing or extra fields")
            identifier = row["id"]
            if not identifier.strip():
                raise ValueError(f"{path}:{line}: missing sample ID")
            if identifier in rows:
                raise ValueError(f"{path}:{line}: duplicate sample ID {identifier!r}")
            rows[identifier] = row
    return rows


def _finite_csv_number(raw, description):
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{description} must be a finite numeric value") from error
    if not math.isfinite(value):
        raise ValueError(f"{description} must be a finite numeric value")
    return value


def evaluate_prediction_file(dataset_dir, predictions_path, split="internal_test"):
    """Score supplied predictions joined by ID, never the unlabeled competition set."""
    if split not in SCORABLE_SPLITS:
        raise ValueError(
            "Only validation and internal_test may be scored; "
            "competition_test is unlabeled and must not be evaluated"
        )
    manifest = _read_indexed_csv(
        Path(dataset_dir) / "sample_manifest.csv", MANIFEST_COLUMNS,
        allow_extra_columns=True,
    )
    selected = {
        identifier: row for identifier, row in manifest.items()
        if row["quality_status"] == "accepted" and row["partition"] == split
    }
    if not selected:
        raise ValueError(f"No accepted samples in partition {split!r}")

    targets = []
    for identifier, row in selected.items():
        if row["official_manifest"] != "train.csv":
            raise ValueError(f"{identifier!r} is not an officially labeled training sample")
        if not row["label_raw"].strip():
            raise ValueError(f"{identifier!r} is unlabeled")
        label = _finite_csv_number(row["label_raw"], f"Label for {identifier!r}")
        if not 0 <= label <= 100:
            raise ValueError(f"Label for {identifier!r} must be in [0, 100]")
        targets.append(label)

    supplied = _read_indexed_csv(predictions_path, ("id", "prediction"))
    missing = sorted(selected.keys() - supplied.keys())
    extra = sorted(supplied.keys() - selected.keys())
    if missing or extra:
        raise ValueError(f"Prediction ID coverage mismatch: missing={missing}, extra={extra}")
    predictions = [
        _finite_csv_number(supplied[identifier]["prediction"],
                           f"Prediction for {identifier!r}")
        for identifier in selected
    ]
    return {"split": split, "metrics": regression_metrics(targets, predictions)}


def main():
    parser = argparse.ArgumentParser(
        description="Compute regression metrics from an existing prediction CSV."
    )
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--split", choices=SCORABLE_SPLITS, default="internal_test")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        output = new_report_path(args.output)
        report = evaluate_prediction_file(args.dataset_dir, args.predictions, args.split)
        write_json_report(output, report)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Regression evaluation failed: {error}\n")
    print(f"Regression metrics written to {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
