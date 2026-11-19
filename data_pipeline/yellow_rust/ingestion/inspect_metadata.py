import argparse
import csv
import hashlib
from io import StringIO
from pathlib import Path
import sys
import zipfile
import zlib

from data_pipeline.yellow_rust.ingestion.inspect_dataset import (
    PIPELINE_ROOT,
    analyze_labels,
    new_report_path,
    read_manifest,
    write_json_report,
)


REQUIRED_PROVENANCE = {
    "sample_id": "Exact id value from train.csv or test.csv.",
    "plot_or_parent_scene_id": (
        "Verified acquisition or annotation records linking samples to plots "
        "or parent images, not groups inferred from sample numbering."
    ),
    "group_definition": (
        "Explain shared plots and spatial overlap between parent scenes; "
        "different scene IDs alone do not prove independent locations."
    ),
    "observation_date": (
        "Per-sample date, if available. Required for temporal preparation, "
        "not for a non-temporal grouped split."
    ),
    "persistent_plot_id": (
        "Stable plot identity across dates, required for longitudinal matching."
    ),
    "evidence_source": "Original metadata file or documented annotation source.",
}


def inspect_metadata(source):
    source = Path(source).resolve(strict=True)
    before = source.stat()
    with zipfile.ZipFile(source, "r") as archive:
        members = [info.filename for info in archive.infolist()
                   if not info.is_dir()]
        if len(members) != len(set(members)):
            raise ValueError("Archive contains duplicate member paths")
        train = read_manifest(archive, "train.csv", ["id", "label"])
        test = read_manifest(archive, "test.csv", ["id"])
        manifests = {}
        for name, rows in (("train.csv", train), ("test.csv", test)):
            payload = archive.read(name)
            reader = csv.reader(StringIO(payload.decode("utf-8-sig")))
            manifests[name] = {
                "columns": next(reader), "rows": len(rows),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
        extra_members = [name for name in members
                         if not name.endswith(".npy")
                         and name not in manifests]
    after = source.stat()
    if (before.st_size, before.st_mtime_ns) != (
        after.st_size, after.st_mtime_ns
    ):
        raise RuntimeError("Source changed during metadata inspection")
    return {
        "source": {
            "name": source.name, "bytes": before.st_size,
            "size_and_mtime_unchanged": True,
            "integrity_scope": (
                "CSV payload hashes and archive size/mtime only. "
                "Use the full audit for whole-archive SHA-256 verification."
            ),
        },
        "archive_file_count": len(members),
        "manifests": manifests,
        "label_analysis": analyze_labels(train),
        "additional_non_array_members": extra_members,
        "provenance": {
            "status": "unreviewed_metadata" if extra_members else "missing",
            "verified_mapping_available": False,
            "missing_from_provided_manifests": [
                "parent_image_id", "plot_id", "observation_date",
                "spatial_coordinates", "coordinate_reference_system",
            ],
            "additional_members_require_review": bool(extra_members),
            "required_mapping": REQUIRED_PROVENANCE,
            "sample_numbering_used_as_groups": False,
            "zip_timestamps_used_as_observation_dates": False,
        },
        "public_description_not_sample_metadata": {
            "source": (
                "https://www.kaggle.com/competitions/"
                "beyond-visible-spectrum-ai-for-agriculture-2025/data"
            ),
            "acquisition_dates": ["2019-05-03", "2019-05-08"],
            "spectral_range_nm": [450, 950],
            "original_band_count": 125,
            "individual_sample_assignments_verified": False,
            "limitations": [
                "No supplied wavelength vector, radiometric units or nodata.",
                "Published band-removal counts conflict with supplied arrays.",
                "Published disease naming and zero-label meaning need review.",
            ],
        },
        "split_status": {
            "status": "blocked", "splits_created": False,
            "reason": "No verified sample-to-plot or parent-scene mapping.",
            "group_overlap_check": "not_run",
            "train_validation_test_counts": None,
            "spatial_independence_verified": False,
            "temporal_independence_verified": False,
        },
        "preprocessing_status": {
            "normalization": "blocked_without_verified_training_split",
            "pca": "deferred_without_verified_training_split",
            "labels_changed": False, "bands_removed": [],
            "processed_arrays_created": False,
        },
        "forecasting_supported_by_available_evidence": False,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Inspect manifest metadata without inventing provenance."
    )
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument(
        "--output", type=Path,
        default=PIPELINE_ROOT / "reports" / "metadata_review.json",
    )
    args = parser.parse_args()
    try:
        output = new_report_path(args.output)
        report = inspect_metadata(args.source)
        write_json_report(output, report)
    except (
        OSError, ValueError, RuntimeError, KeyError, zipfile.BadZipFile,
        zlib.error,
    ) as error:
        parser.exit(1, f"Metadata inspection failed: {error}\n")
    print(f"Metadata report: {output}. Verified group splitting is blocked.")
    return 2


if __name__ == "__main__":
    sys.exit(main())
