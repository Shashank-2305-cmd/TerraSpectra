import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile
import zlib

import numpy as np


PIPELINE_ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_manifest(archive, name, expected_columns):
    text = archive.read(name).decode("utf-8-sig")
    reader = csv.DictReader(StringIO(text, newline=None))
    if reader.fieldnames != expected_columns:
        raise ValueError(
            f"{name}: expected columns {expected_columns}, "
            f"got {reader.fieldnames}"
        )
    rows = list(reader)
    identifiers = []
    for row_number, row in enumerate(rows, 2):
        if None in row or any(value is None or not value.strip()
                              for value in row.values()):
            raise ValueError(f"{name}:{row_number}: missing or extra fields")
        identifier = row["id"]
        if PurePosixPath(identifier).name != identifier or "\\" in identifier:
            raise ValueError(f"{name}:{row_number}: expected a bare file name")
        identifiers.append(identifier)
    if len(identifiers) != len(set(identifiers)):
        raise ValueError(f"{name}: duplicate sample IDs")
    if not rows:
        raise ValueError(f"{name}: empty manifest")
    return rows


def analyze_labels(rows):
    values = []
    invalid = []
    outside_range = []
    for row in rows:
        raw = row["label"]
        try:
            value = float(raw)
        except ValueError:
            invalid.append({"id": row["id"], "label_raw": raw})
            continue
        if not np.isfinite(value):
            invalid.append({"id": row["id"], "label_raw": raw})
            continue
        values.append(value)
        if not 0 <= value <= 100:
            outside_range.append({"id": row["id"], "label_raw": raw})
    numeric = np.asarray(values, dtype=np.float64)
    return {
        "raw_value_distribution": dict(sorted(Counter(
            row["label"] for row in rows
        ).items())),
        "all_numeric_finite": not invalid,
        "finite_numeric_count": len(values),
        "invalid_numeric_labels": invalid,
        "outside_percentage_range": outside_range,
        "numeric_min": float(numeric.min()) if values else None,
        "numeric_max": float(numeric.max()) if values else None,
        "numeric_mean": float(numeric.mean()) if values else None,
        "numeric_std": float(numeric.std()) if values else None,
        "std_ddof": 0,
        "zero_label_count": int(np.count_nonzero(numeric == 0)),
        "statistics_scope": (
            "All finite original labels, including labels of unreadable or "
            "blank arrays. Out-of-range values are flagged, not removed."
        ),
        "meaning": "Disease-percentage regression, per the competition task.",
        "annotation_procedure": None,
        "percentage_denominator": None,
        "mapping": "Identity: original numeric values, including zero.",
        "derived_target_representation": None,
    }


def new_report_path(path):
    path = Path(path).resolve()
    if not path.is_relative_to(PIPELINE_ROOT):
        raise ValueError("Reports must stay inside data_pipeline/yellow_rust")
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite an existing report: {path}")
    return path


def write_json_report(path, report):
    path = new_report_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, allow_nan=False)
        output.write("\n")


def array_header(payload):
    stream = BytesIO(payload)
    version = np.lib.format.read_magic(stream)
    if version == (1, 0):
        shape, fortran_order, dtype = (
            np.lib.format.read_array_header_1_0(stream)
        )
    elif version == (2, 0):
        shape, fortran_order, dtype = (
            np.lib.format.read_array_header_2_0(stream)
        )
    else:
        raise ValueError(f"Unsupported NPY format version: {version}")
    if len(shape) != 3 or any(
        not isinstance(size, int) or isinstance(size, bool) or size <= 0
        for size in shape
    ):
        raise ValueError(f"Expected a nonempty rank-3 array, got {shape}")
    if dtype.kind not in "uif":
        raise ValueError(f"Unsupported measurement dtype: {dtype}")
    expected_bytes = int(np.prod(shape, dtype=object)) * dtype.itemsize
    actual_bytes = len(payload) - stream.tell()
    return {
        "shape": shape,
        "dtype": str(dtype),
        "fortran_order": fortran_order,
        "expected_payload_bytes": expected_bytes,
        "actual_payload_bytes": actual_bytes,
    }


def new_band_totals(count):
    return {
        "min": np.full(count, np.inf),
        "max": np.full(count, -np.inf),
        "mean": np.zeros(count, dtype=np.float64),
        "m2": np.zeros(count, dtype=np.float64),
        **{key: np.zeros(count, dtype=np.int64) for key in (
            "finite", "nan", "inf", "zero", "negative", "dtype_max",
            "constant_arrays", "all_zero_arrays",
        )},
    }


def measure_array(array, totals):
    flat = array.reshape(-1, array.shape[-1])
    values = flat.astype(np.float64)
    finite = np.isfinite(values)
    finite_count = finite.sum(axis=0)
    safe = np.where(finite, values, 0.0)
    minimum = np.min(values, axis=0, where=finite, initial=np.inf)
    maximum = np.max(values, axis=0, where=finite, initial=-np.inf)
    zeros = (values == 0).sum(axis=0)
    negatives = (values < 0).sum(axis=0)
    nan_count = np.isnan(values).sum(axis=0)
    inf_count = np.isinf(values).sum(axis=0)
    dtype_max = np.zeros(array.shape[-1], dtype=np.int64)
    if array.dtype.kind in "ui":
        dtype_max = (flat == np.iinfo(array.dtype).max).sum(axis=0)
    constant = (finite_count == len(flat)) & (minimum == maximum)
    totals["min"] = np.minimum(totals["min"], minimum)
    totals["max"] = np.maximum(totals["max"], maximum)
    batch_mean = np.divide(
        safe.sum(axis=0), finite_count,
        out=np.zeros(array.shape[-1]), where=finite_count > 0,
    )
    centered = np.where(finite, safe - batch_mean, 0.0)
    batch_m2 = np.einsum("ij,ij->j", centered, centered)
    old_count = totals["finite"]
    combined_count = old_count + finite_count
    weight = np.divide(
        finite_count, combined_count,
        out=np.zeros(array.shape[-1]), where=combined_count > 0,
    )
    delta = batch_mean - totals["mean"]
    # Merge centered moments to avoid cancellation in nearly constant bands.
    totals["mean"] += delta * weight
    totals["m2"] += batch_m2 + delta * delta * old_count * weight
    for key, value in {
        "finite": finite_count, "nan": nan_count, "inf": inf_count,
        "zero": zeros, "negative": negatives, "dtype_max": dtype_max,
        "constant_arrays": constant,
        "all_zero_arrays": zeros == len(flat),
    }.items():
        totals[key] += value
    measured = values[finite]
    return {
        "minimum": float(measured.min()) if measured.size else None,
        "maximum": float(measured.max()) if measured.size else None,
        "mean": float(measured.mean()) if measured.size else None,
        "std": float(measured.std()) if measured.size else None,
        "nan_count": int(nan_count.sum()),
        "inf_count": int(inf_count.sum()),
        "negative_count": int(negatives.sum()),
        "zero_count": int(zeros.sum()),
        "dtype_max_count": int(dtype_max.sum()),
        "all_zero_pixels": int(np.all(flat == 0, axis=1).sum()),
        "all_zero_array": bool(np.all(flat == 0)),
        "constant_band_count": int(constant.sum()),
    }


def band_records(totals_by_count):
    records = []
    for count, totals in sorted(totals_by_count.items()):
        for band in range(count):
            finite = int(totals["finite"][band])
            mean = totals["mean"][band] if finite else None
            variance = totals["m2"][band] / finite if finite else None
            records.append({
                "channel_count": count,
                "band_index": band,
                "minimum": float(totals["min"][band]) if finite else None,
                "maximum": float(totals["max"][band]) if finite else None,
                "mean": float(mean) if finite else None,
                "std": float(np.sqrt(variance)) if finite else None,
                "globally_constant": bool(
                    finite and not totals["nan"][band]
                    and not totals["inf"][band]
                    and totals["min"][band] == totals["max"][band]
                ),
                **{key: int(value[band]) for key, value in totals.items()
                   if key not in {"min", "max", "mean", "m2"}},
            })
    return records


def inspect_archive(source, progress=False):
    source = Path(source).resolve(strict=True)
    if progress:
        print("Hashing original ZIP before inspection", file=sys.stderr)
    original_hash = sha256_file(source)
    records = []
    totals = {}
    duplicate_members = defaultdict(list)
    header_shapes = Counter()
    header_dtypes = Counter()
    header_channels = Counter()
    with zipfile.ZipFile(source, "r") as archive:
        members = [entry for entry in archive.infolist() if not entry.is_dir()]
        member_names = [entry.filename for entry in members]
        if len(member_names) != len(set(member_names)):
            raise ValueError("Archive contains duplicate member paths")
        train = read_manifest(archive, "train.csv", ["id", "label"])
        test = read_manifest(archive, "test.csv", ["id"])
        labels = {row["id"]: row["label"] for row in train}
        test_ids = {row["id"] for row in test}
        overlap = sorted(set(labels) & test_ids)
        images = [entry for entry in members if entry.filename.endswith(".npy")]
        image_ids = [PurePosixPath(entry.filename).name for entry in images]
        if len(image_ids) != len(set(image_ids)):
            raise ValueError(
                "Array basenames are not unique; label join is ambiguous"
            )
        if not images:
            raise ValueError("Archive contains no .npy arrays")
        for index, entry in enumerate(images, 1):
            identifier = PurePosixPath(entry.filename).name
            membership = (
                "both" if identifier in labels and identifier in test_ids
                else "train.csv" if identifier in labels
                else "test.csv" if identifier in test_ids else "unlisted"
            )
            record = {
                "id": identifier, "member": entry.filename,
                "manifest": membership, "label_raw": labels.get(identifier),
                "archive_member_bytes": entry.file_size, "status": "error",
            }
            try:
                payload = archive.read(entry)
                record["npy_sha256"] = hashlib.sha256(payload).hexdigest()
                header = array_header(payload)
                record.update(header)
                shape = header["shape"]
                header_shapes[str(shape)] += 1
                header_dtypes[header["dtype"]] += 1
                header_channels[shape[-1]] += 1
                if (
                    header["expected_payload_bytes"]
                    != header["actual_payload_bytes"]
                ):
                    raise ValueError(
                        "NPY payload size mismatch: expected "
                        f"{header['expected_payload_bytes']} bytes, found "
                        f"{header['actual_payload_bytes']} bytes"
                    )
                array = np.load(BytesIO(payload), allow_pickle=False)
                aggregate = totals.setdefault(
                    shape[-1], new_band_totals(shape[-1])
                )
                record.update(measure_array(array, aggregate))
                record["status"] = "ok"
                duplicate_members[record["npy_sha256"]].append(identifier)
            except (
                ValueError, OSError, EOFError, zipfile.BadZipFile, zlib.error,
            ) as error:
                record["error"] = str(error)
            records.append(record)
            if progress and index % 500 == 0:
                print(
                    f"Inspected {index}/{len(images)} arrays", file=sys.stderr
                )
        archive_inventory = {
            "member_count": len(members),
            "uncompressed_bytes": sum(entry.file_size for entry in members),
            "extensions": dict(Counter(
                PurePosixPath(name).suffix for name in member_names
            )),
            "folders": dict(Counter(
                str(PurePosixPath(name).parent) for name in member_names
            )),
            "non_array_members": [
                name for name in member_names if not name.endswith(".npy")
            ],
        }
    if progress:
        print("Checking original ZIP hash after inspection", file=sys.stderr)
    final_hash = sha256_file(source)
    if final_hash != original_hash:
        raise RuntimeError(
            "Source archive changed during inspection; results are invalid"
        )
    good = [row for row in records if row["status"] == "ok"]
    bad = [row for row in records if row["status"] != "ok"]
    blank = [row for row in good if row["all_zero_array"]]
    duplicate_groups = []
    for digest, identifiers in duplicate_members.items():
        if len(identifiers) < 2:
            continue
        group_labels = sorted({
            labels[name] for name in identifiers if name in labels
        })
        duplicate_groups.append({
            "npy_sha256": digest, "ids": identifiers,
            "distinct_raw_labels": group_labels,
            "conflicting_labels": len(group_labels) > 1,
            "crosses_official_split": (
                any(name in labels for name in identifiers)
                and any(name in test_ids for name in identifiers)
            ),
        })
    duplicate_groups.sort(key=lambda group: len(group["ids"]), reverse=True)
    bands = band_records(totals)
    label_analysis = analyze_labels(train)
    quality_counts = {
        key: sum(row[key] for row in good) for key in (
            "nan_count", "inf_count", "negative_count", "zero_count",
            "dtype_max_count", "all_zero_pixels",
        )
    }
    summary = {
        "source": {
            "name": source.name, "bytes": source.stat().st_size,
            "sha256_before": original_hash, "sha256_after": final_hash,
            "unchanged": True,
        },
        "software": {"python": sys.version.split()[0], "numpy": np.__version__},
        "archive": archive_inventory,
        "arrays": {
            "total": len(records), "readable": len(good), "errors": len(bad),
            "header_shape_counts": dict(header_shapes),
            "header_dtype_counts": dict(header_dtypes),
            "last_axis_counts": {
                str(count): total for count, total in header_channels.items()
            },
            "channel_count_consistent": len(header_channels) == 1,
            "axis_interpretation": (
                "Array-axis order is preserved. The last axis is treated as a "
                "candidate channel axis; physical spectral semantics are "
                "unverified."
            ),
            "error_details": [
                {key: row.get(key) for key in (
                    "id", "member", "manifest", "label_raw", "error",
                    "shape", "expected_payload_bytes", "actual_payload_bytes",
                )} for row in bad
            ],
        },
        "labels": {
            "train_columns": ["id", "label"], "test_columns": ["id"],
            "labeled_count": len(labels), "unlabeled_count": len(test_ids),
            "unique_raw_values": len(label_analysis["raw_value_distribution"]),
            **label_analysis,
            "official_id_overlap": overlap,
            "missing_arrays": sorted((set(labels) | test_ids) - set(image_ids)),
            "unlisted_arrays": sorted(set(image_ids) - (set(labels) | test_ids)),
            "duplicate_ids_in_each_manifest": 0,
        },
        "quality": {
            "statistics_scope": (
                "Readable arrays only; corrupted arrays excluded from "
                "statistics, not deleted."
            ),
            "readable_pixels": sum(int(np.prod(row["shape"][:2])) for row in good),
            "readable_measurements": sum(int(np.prod(row["shape"])) for row in good),
            "all_zero_arrays": len(blank),
            "all_zero_by_manifest": dict(Counter(row["manifest"] for row in blank)),
            "blank_raw_label_distribution": dict(Counter(
                row["label_raw"] for row in blank if row["label_raw"] is not None
            )),
            "readable_by_manifest": dict(Counter(row["manifest"] for row in good)),
            "global_min": min((row["minimum"] for row in good
                               if row["minimum"] is not None), default=None),
            "global_max": max((row["maximum"] for row in good
                               if row["maximum"] is not None), default=None),
            "constant_global_bands": [
                [row["channel_count"], row["band_index"]]
                for row in bands if row["globally_constant"]
            ],
            "dtype_max_interpretation": (
                "Diagnostic count, not proof of sensor saturation."
            ),
            **quality_counts,
        },
        "duplicates": {
            "method": (
                "SHA-256 of complete readable NPY member bytes; "
                "near-duplicates not tested."
            ),
            "group_count": len(duplicate_groups),
            "cross_official_split_groups": sum(
                group["crosses_official_split"] for group in duplicate_groups
            ),
            "conflicting_label_groups": sum(
                group["conflicting_labels"] for group in duplicate_groups
            ),
            "groups": duplicate_groups,
        },
        "metadata": {
            "wavelengths": None, "units": None, "nodata_definition": None,
            "coordinates": None, "crs": None, "plot_ids": None,
            "parent_image_ids": None, "observation_dates": None,
            "same_plot_across_dates_verified": False,
            "forecasting_supported_by_provided_evidence": False,
            "zip_timestamps_used_as_observation_dates": False,
        },
        "decisions": {
            "preprocessing_applied": False, "bands_removed": [],
            "samples_removed": [], "pca_applied": False,
            "splits_created": False, "model_ready": False,
            "reasons": [
                "Resolve payload errors and blank-array meaning first.",
                "Preserve regression targets; annotation procedure is unknown.",
                "Verify spectral axis, wavelengths, units and nodata values.",
                "Sample IDs do not establish source-scene or plot groups.",
                "The provided test.csv is unlabeled, not an evaluation set.",
                "Forecasting requires dates and verified temporal matching.",
                "Normalization and PCA require a defensible training split.",
                "Variable spatial shapes need a target-aware patch policy.",
            ],
        },
    }
    return summary, records, bands


def write_csv(path, records):
    columns = list(dict.fromkeys(key for row in records for key in row))
    with path.open("x", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)


def run_inspection(source, output_dir, progress=False):
    source = Path(source).resolve(strict=True)
    output_dir = Path(output_dir).resolve()
    if not output_dir.is_relative_to(PIPELINE_ROOT):
        raise ValueError(
            "Inspection outputs must stay inside data_pipeline/yellow_rust"
        )
    if output_dir.exists():
        raise FileExistsError(
            f"Refusing to overwrite existing output directory: {output_dir}"
        )
    if output_dir == source or output_dir in source.parents:
        raise ValueError("Output directory must not contain the source archive")
    summary, records, bands = inspect_archive(source, progress=progress)
    output_dir.mkdir(parents=True, exist_ok=False)
    write_json_report(output_dir / "inspection.json", summary)
    write_csv(output_dir / "arrays.csv", records)
    write_csv(output_dir / "bands.csv", bands)
    return summary


def main():
    parser = argparse.ArgumentParser(
        description="Audit an NPY/CSV ZIP without extracting or altering it."
    )
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument(
        "--output-dir", type=Path,
        default=PIPELINE_ROOT / "reports" / "inspection",
    )
    args = parser.parse_args()
    try:
        summary = run_inspection(args.source, args.output_dir, progress=True)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, KeyError) as error:
        parser.exit(1, f"Inspection failed: {error}\n")
    arrays = summary["arrays"]
    print(
        f"Inspected {arrays['total']} arrays: {arrays['readable']} readable, "
        f"{arrays['errors']} errors, {summary['quality']['all_zero_arrays']} all-zero. "
        f"Reports: {args.output_dir}"
    )
    return 2 if arrays["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
