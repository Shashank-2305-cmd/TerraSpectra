import argparse
import ast
from collections import Counter
import csv
import json
from pathlib import Path
import sys
import zipfile
import zlib

from data_pipeline.yellow_rust.ingestion.inspect_dataset import (
    PIPELINE_ROOT,
    analyze_labels,
    new_report_path,
    read_manifest,
    sha256_file,
    write_json_report,
)
from data_pipeline.yellow_rust.ingestion.inspect_metadata import inspect_metadata


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def validate_audit(source, audit_dir):
    source = Path(source).resolve(strict=True)
    audit_dir = Path(audit_dir).resolve(strict=True)
    with (audit_dir / "inspection.json").open(encoding="utf-8") as stream:
        audit = json.load(stream)
    samples = read_csv(audit_dir / "arrays.csv")
    bands = read_csv(audit_dir / "bands.csv")
    digest = sha256_file(source)
    if not (
        digest == audit["source"]["sha256_before"]
        == audit["source"]["sha256_after"]
        and source.stat().st_size == audit["source"]["bytes"]
    ):
        raise ValueError("Audit does not match this source archive; rerun it")
    metadata = inspect_metadata(source)
    with zipfile.ZipFile(source, "r") as archive:
        train = read_manifest(archive, "train.csv", ["id", "label"])
        test = read_manifest(archive, "test.csv", ["id"])
        member_names = [info.filename for info in archive.infolist()
                        if not info.is_dir()]
        image_members = {name for name in member_names
                         if name.endswith(".npy")}
    labels = {row["id"]: row["label"] for row in train}
    test_ids = {row["id"] for row in test}
    shapes = [ast.literal_eval(row["shape"]) for row in samples
              if row.get("shape")]
    good = [row for row in samples if row["status"] == "ok"]
    bad = [row for row in samples if row["status"] == "error"]
    blank = [row for row in good if row["all_zero_array"] == "True"]
    current_labels = analyze_labels(train)
    quality = audit["quality"]
    array_summary = audit["arrays"]
    valid_shapes = all(
        isinstance(shape, (tuple, list)) and len(shape) == 3
        and all(isinstance(size, int) and not isinstance(size, bool)
                and size > 0 for size in shape)
        for shape in shapes
    )
    if not valid_shapes:
        raise ValueError("Audit contains an invalid array shape")
    expected_bands = {
        (int(channels), band)
        for channels in array_summary["last_axis_counts"]
        for band in range(int(channels))
        if any(int(ast.literal_eval(row["shape"])[-1]) == int(channels)
               for row in good)
    }
    pixels_by_channels = Counter()
    for row in good:
        height, width, channels = ast.literal_eval(row["shape"])
        pixels_by_channels[channels] += height * width
    checks = {
        "source_sha256_matches_full_audit": True,
        "archive_member_paths_unique": len(member_names) == len(set(member_names)),
        "sample_ids_unique": len(samples) == len({r["id"] for r in samples}),
        "every_array_reported_once": (
            len(samples) == len(image_members)
            and {row["member"] for row in samples} == image_members
        ),
        "sample_ids_match_member_names": all(
            Path(row["member"]).name == row["id"] for row in samples
        ),
        "original_labels_preserved": all(
            row["label_raw"] == labels.get(row["id"], "") for row in samples
        ),
        "all_manifest_ids_present": (
            {row["id"] for row in samples} == set(labels) | test_ids
        ),
        "unlabeled_ids_remain_unlabeled": all(
            row["label_raw"] == "" for row in samples
            if row["id"] in test_ids
        ),
        "official_ids_disjoint": not set(labels) & test_ids,
        "reported_counts_match": (
            len(samples) == array_summary["total"]
            and len(good) == array_summary["readable"]
            and len(bad) == array_summary["errors"]
            and len(good) + len(bad) == len(samples)
            and len(blank) == quality["all_zero_arrays"]
        ),
        "readable_array_shapes_complete": all(row.get("shape") for row in good),
        "readable_payload_sizes_match": all(
            int(row["expected_payload_bytes"])
            == int(row["actual_payload_bytes"]) for row in good
        ),
        "band_rows_complete_and_unique": (
            len(bands) == len(expected_bands)
            and {(int(b["channel_count"]), int(b["band_index"]))
                 for b in bands} == expected_bands
        ),
        "band_pixel_counts_match": all(
            int(band["finite"]) + int(band["nan"]) + int(band["inf"])
            == pixels_by_channels[int(band["channel_count"])]
            for band in bands
        ),
        "invalid_measurement_counts_match": (
            sum(int(row["nan_count"]) for row in good)
            == quality["nan_count"] == sum(int(b["nan"]) for b in bands)
            and sum(int(row["inf_count"]) for row in good)
            == quality["inf_count"] == sum(int(b["inf"]) for b in bands)
        ),
        "label_statistics_match_original_csv": all(
            audit["labels"].get(key) == value
            for key, value in current_labels.items()
        ),
        "no_unreported_preprocessing": (
            audit["decisions"]["preprocessing_applied"] is False
            and audit["decisions"]["splits_created"] is False
        ),
    }
    label_errors = (
        current_labels["invalid_numeric_labels"]
        + current_labels["outside_percentage_range"]
    )
    return {
        "source": {"name": source.name, "sha256": digest},
        "audit_consistency_checks": checks,
        "audit_consistent": all(checks.values()),
        "real_data_checks": {
            "array_loading": {
                "status": "failed" if bad else "passed",
                "readable": len(good), "unreadable": len(bad),
                "error_ids": [row["id"] for row in bad],
                "evidence": "Full array reads in the source-matched audit.",
            },
            "readable_array_finiteness": {
                "status": "passed" if not (
                    quality["nan_count"] or quality["inf_count"]
                ) else "failed",
                "nan_count": quality["nan_count"],
                "inf_count": quality["inf_count"],
                "scope": "Readable original arrays, not processed data.",
            },
            "channel_count_consistency": {
                "status": "passed" if len(
                    array_summary["last_axis_counts"]
                ) == 1 else "failed",
                "observed_counts": array_summary["last_axis_counts"],
            },
            "regression_labels": {
                "status": "failed" if label_errors else "passed",
                "issues": label_errors,
                "zero_labels_preserved": current_labels["zero_label_count"],
            },
            "all_zero_arrays": {
                "status": "requires_review" if blank else "passed",
                "count": len(blank),
            },
            "duplicate_content_across_official_lists": {
                "status": "failed" if audit["duplicates"][
                    "cross_official_split_groups"
                ] else "passed",
                "group_count": audit["duplicates"][
                    "cross_official_split_groups"
                ],
            },
        },
        "not_run": {
            "verified_group_overlap": "No verified grouping metadata.",
            "train_validation_test_counts": "No valid group split exists.",
            "normalized_output_finiteness": "No fitted normalization or output.",
            "pca_output_validation": "No justified training-only PCA exists.",
            "temporal_matching": "No per-sample dates or longitudinal plot IDs.",
        },
        "split_status": metadata["split_status"],
        "preprocessing_applied": False,
        "model_ready": False,
        "member_1_fully_complete": False,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Cross-check a full audit against its original archive."
    )
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--audit-dir", type=Path, required=True)
    parser.add_argument(
        "--output", type=Path,
        default=PIPELINE_ROOT / "reports" / "pipeline_validation.json",
    )
    args = parser.parse_args()
    try:
        output = new_report_path(args.output)
        print("Checking archive SHA-256 and audit consistency", file=sys.stderr)
        report = validate_audit(args.source, args.audit_dir)
        write_json_report(output, report)
    except (
        OSError, ValueError, RuntimeError, KeyError, SyntaxError,
        zipfile.BadZipFile, zlib.error,
    ) as error:
        parser.exit(1, f"Validation failed: {error}\n")
    if not report["audit_consistent"]:
        print(f"Audit consistency failed; see {output}", file=sys.stderr)
        return 1
    print(f"Audit consistency passed; model-ready preparation blocked. {output}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
