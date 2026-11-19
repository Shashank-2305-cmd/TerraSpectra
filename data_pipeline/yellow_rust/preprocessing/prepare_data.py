import argparse
import ast
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

import numpy as np

from data_pipeline.yellow_rust.ingestion.inspect_dataset import (
    PIPELINE_ROOT, new_report_path, sha256_file, write_csv, write_json_report,
)
from data_pipeline.yellow_rust.preprocessing.transforms import (
    fit_transforms, load_cube, normalize_cube, project_cube,
)
from data_pipeline.yellow_rust.preprocessing.validate_data import validate_audit
from data_pipeline.yellow_rust.splitting.create_group_split import assign_content_groups


def quality_records(audit_rows):
    records = []
    for original in audit_rows:
        row = dict(original)
        row["official_manifest"] = row.pop("manifest")
        row["quality_status"] = "accepted"
        row["quality_reason"] = ""
        row["quality_notes"] = ""
        row["exact_group"] = row.get("npy_sha256", "")
        row["pca_file"] = ""
        row["partition"] = "excluded"
        row["partial_zero_pixels"] = ""
        row["fingerprint_sha256"] = ""
        reasons = []
        if row["official_manifest"] not in ("train.csv", "test.csv"):
            reasons.append("ambiguous_or_unlisted_manifest")
        if row["status"] != "ok":
            reasons.append("unreadable_array")
        else:
            if str(row["all_zero_array"]).lower() == "true":
                reasons.append("all_zero_measurement")
            if int(row["nan_count"]) or int(row["inf_count"]):
                reasons.append("nonfinite_measurements")
            if int(row["negative_count"]):
                reasons.append("negative_measurements_unverified_units")
            if int(row["zero_count"]):
                row["quality_notes"] = "zero_values_preserved_nodata_unverified"
        if row["official_manifest"] == "train.csv":
            try:
                label = float(row["label_raw"])
                valid = np.isfinite(label) and 0 <= label <= 100
            except (ValueError, TypeError):
                valid = False
            if not valid:
                reasons.append("invalid_severity_target")
        if reasons:
            row["quality_status"] = "excluded"
            row["quality_reason"] = ";".join(reasons)
        records.append(row)
    return records


def content_hash(cube):
    dtype = cube.dtype.newbyteorder("<")
    canonical = np.ascontiguousarray(cube, dtype=dtype)
    digest = hashlib.sha256()
    digest.update(json.dumps([list(cube.shape), dtype.str]).encode("ascii"))
    digest.update(canonical.tobytes())
    return digest.hexdigest()


def content_fingerprint(cube):
    bands = np.unique(np.linspace(0, cube.shape[-1] - 1, 8, dtype=int))
    height_bins = np.array_split(np.arange(cube.shape[0]), min(8, cube.shape[0]))
    width_bins = np.array_split(np.arange(cube.shape[1]), min(8, cube.shape[1]))
    selected = cube[:, :, bands].astype(np.float64)
    feature = np.concatenate([
        selected[np.ix_(ys, xs, np.arange(len(bands)))].mean(axis=(0, 1))
        for ys in height_bins for xs in width_bins
    ])
    norm = np.linalg.norm(feature)
    return (feature / norm if norm else feature).astype(np.float32)


def screen_similarity(features, records, threshold=0.9999):
    if not features:
        return []
    matrix = np.stack(features)
    similarities = matrix @ matrix.T
    candidates = []
    for first in range(len(records)):
        for second in np.flatnonzero(similarities[first, first + 1:] >= threshold) + first + 1:
            candidates.append({
                "first_id": records[first]["id"], "second_id": records[second]["id"],
                "cosine_similarity": float(min(1, similarities[first, second])),
                "same_exact_group": records[first]["exact_group"] == records[second]["exact_group"],
                "first_partition": records[first]["partition"],
                "second_partition": records[second]["partition"],
                "cross_partition": records[first]["partition"] != records[second]["partition"],
            })
    return candidates


def prepare_data(source, audit_dir, output_dir, seed=42, variance_threshold=0.99,
                 pixels_per_sample=64, progress=False):
    source = Path(source).resolve(strict=True)
    output_dir = new_report_path(output_dir)
    if output_dir == source or output_dir in source.parents:
        raise ValueError("Output cannot contain the source archive")
    if progress:
        print("Verifying archive against the complete audit", flush=True)
    validation = validate_audit(source, audit_dir)
    if not validation["audit_consistent"]:
        raise ValueError("Source audit is inconsistent")
    with (Path(audit_dir) / "arrays.csv").open(newline="", encoding="utf-8") as stream:
        records = quality_records(list(csv.DictReader(stream)))
    with (Path(audit_dir) / "inspection.json").open(encoding="utf-8") as stream:
        audit = json.load(stream)
    eligible = [row for row in records if row["quality_status"] == "accepted"]
    shapes = {tuple(ast.literal_eval(row["shape"])) for row in eligible}
    if len(shapes) != 1:
        raise ValueError("Accepted spatial/channel shapes differ; no resizing policy is inferred")
    shape = shapes.pop()
    fingerprints = []
    canonical_groups = defaultdict(list)
    with zipfile.ZipFile(source) as archive:
        extra_members = [entry for entry in archive.infolist()
                         if not entry.is_dir() and not entry.filename.endswith(".npy")]
        for entry in extra_members:
            archive.read(entry)
        for index, row in enumerate(records, 1):
            if row["status"] != "ok":
                continue
            if int(row["nan_count"]) or int(row["inf_count"]):
                continue
            cube = load_cube(archive, row)
            row["exact_group"] = content_hash(cube)
            canonical_groups[row["exact_group"]].append(row)
            zeros = cube == 0
            row["partial_zero_pixels"] = int((zeros.any(axis=-1) & ~zeros.all(axis=-1)).sum())
            if row["quality_status"] == "accepted":
                feature = content_fingerprint(cube)
                row["fingerprint_sha256"] = hashlib.sha256(feature.tobytes()).hexdigest()
                fingerprints.append(feature)
            if progress and index % 500 == 0:
                print(f"Verified content and partial-zero pixels for {index}/{len(records)} cubes", flush=True)
        split = assign_content_groups(records, seed=seed)
        candidates = screen_similarity(fingerprints, eligible)
        training = [row for row in records if row["partition"] == "train"]
        parameters, fit = fit_transforms(
            archive, training, seed, pixels_per_sample, variance_threshold, progress,
        )
        accepted = [row for row in records if row["quality_status"] == "accepted"]
        components = fit["selected_components"]
        required = len(accepted) * shape[0] * shape[1] * components * 4
        disk_parent = output_dir.parent
        while not disk_parent.exists():
            disk_parent = disk_parent.parent
        free = shutil.disk_usage(disk_parent).free
        if required + 512 * 1024 ** 2 > free:
            raise OSError(f"PCA needs up to {required} bytes plus reserve; only {free} free")
        output_dir.mkdir(parents=True, exist_ok=False)
        pca_dir = output_dir / "pca"
        pca_dir.mkdir()
        np.savez(output_dir / "transforms.npz", **parameters)
        write_json_report(output_dir / "split_summary.json", split)
        write_json_report(output_dir / "transform_fit.json", fit)
        duplicates = []
        for digest, members in canonical_groups.items():
            if len(members) < 2:
                continue
            labels = sorted({row["label_raw"] for row in members if row["label_raw"] != ""})
            duplicates.append({
                "exact_group": digest, "ids": [row["id"] for row in members],
                "distinct_labels": labels,
                "conflicting_numeric_labels": len({float(value) for value in labels}) > 1,
                "official_manifests": sorted({row["official_manifest"] for row in members}),
            })
        write_json_report(output_dir / "content_groups.json", {
            "method": split["group_identity"], "duplicate_groups": duplicates,
            "near_duplicate_method": "cosine of L2-normalized 8x8 spatial block means at 8 evenly spaced channels",
            "near_duplicate_threshold": 0.9999, "candidate_pairs": len(candidates),
            "candidate_cross_partition_pairs": sum(row["cross_partition"] for row in candidates),
            "candidates_used_as_groups": False,
            "limitation": "Coarse similarity candidates are unverified and are not plot or parent-image IDs.",
        })
        with (output_dir / "near_duplicate_candidates.csv").open("x", newline="", encoding="utf-8") as stream:
            fields = ["first_id", "second_id", "cosine_similarity", "same_exact_group",
                      "first_partition", "second_partition", "cross_partition"]
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(candidates)
        normalized_min, normalized_max = np.inf, -np.inf
        normalized_sum = np.zeros(shape[-1])
        normalized_squares = np.zeros(shape[-1])
        train_pixels = 0
        pca_min, pca_max = np.inf, -np.inf
        transformed_counts = Counter()
        stored_bytes = 0
        for index, row in enumerate(accepted, 1):
            cube = load_cube(archive, row)
            normalized = normalize_cube(cube, parameters)
            projected = project_cube(normalized, parameters)
            normalized_min = min(normalized_min, float(normalized.min()))
            normalized_max = max(normalized_max, float(normalized.max()))
            pca_min = min(pca_min, float(projected.min()))
            pca_max = max(pca_max, float(projected.max()))
            if row["partition"] == "train":
                flat = normalized.reshape(-1, shape[-1]).astype(np.float64)
                normalized_sum += flat.sum(axis=0)
                normalized_squares += np.einsum("ij,ij->j", flat, flat)
                train_pixels += len(flat)
            relative = Path("pca") / (Path(row["id"]).stem + ".npz")
            path = output_dir / relative
            with path.open("xb") as stream:
                np.savez_compressed(stream, cube=projected)
            with np.load(path, allow_pickle=False) as saved:
                if not np.array_equal(saved["cube"], projected):
                    raise ValueError(f"PCA roundtrip mismatch: {row['id']}")
            row["pca_file"] = relative.as_posix()
            stored_bytes += path.stat().st_size
            transformed_counts[row["partition"]] += 1
            if progress and index % 250 == 0:
                print(f"Saved and verified PCA {index}/{len(accepted)} cubes ({components} channels)", flush=True)
    if progress:
        print("Verifying unchanged source after preparation", flush=True)
    final_hash = sha256_file(source)
    if final_hash != validation["source"]["sha256"]:
        raise RuntimeError("Source ZIP changed during preparation")
    write_csv(output_dir / "sample_manifest.csv", records)
    train_mean = normalized_sum / train_pixels
    train_std = np.sqrt(np.maximum(0, normalized_squares / train_pixels - train_mean ** 2))
    metadata = {
        "source": {"name": source.name, "bytes": source.stat().st_size, "sha256": final_hash},
        "source_unchanged": True,
        "software": {"python": sys.version.split()[0], "numpy": np.__version__},
        "normalized_shape_chw": [shape[2], shape[0], shape[1]],
        "pca_shape_chw": [components, shape[0], shape[1]],
        "normalization_storage": "on_demand_from_original_zip", "pca_storage": "npz",
        "full_normalized_cubes_materialized": False,
        "normalized_float32_bytes_if_materialized": len(accepted) * int(np.prod(shape)) * 4,
        "pca_uncompressed_bytes": required, "pca_stored_bytes": stored_bytes,
        "free_bytes_before_materialization": free,
        "split_strategy": split["strategy"], "spatial_independence_verified": False,
        "temporal_independence_verified": False, "forecasting_supported": False,
        "ready_for_exploratory_regression": True,
        "original_records": len(records), "accepted_records": len(accepted),
        "excluded_records": len(records) - len(accepted),
        "exclusion_reasons": dict(Counter(row["quality_reason"] for row in records
                                         if row["quality_status"] == "excluded")),
        "official_manifest_counts": dict(Counter(row["official_manifest"] for row in records)),
        "partial_zero_pixels": sum(int(row["partial_zero_pixels"] or 0) for row in records),
        "transformed_counts": dict(transformed_counts),
        "normalization_finite_cubes": len(accepted), "pca_finite_roundtripped_cubes": len(accepted),
        "normalized_value_range": [normalized_min, normalized_max],
        "pca_value_range": [pca_min, pca_max],
        "training_normalized_band_mean": train_mean.tolist(),
        "training_normalized_band_std": train_std.tolist(),
        "pca_selected_components": components,
        "pca_variance_threshold": variance_threshold,
        "pca_retained_sampled_training_variance": fit["retained_sampled_training_variance"],
        "raw_audit_array_errors": audit["arrays"]["errors"],
        "zip_integrity": "Every NPY member read during source-matched full audit; all non-NPY members read again with CRC. NPY truncation remains excluded.",
        "limitations": split["limitations"] + [
            "No wavelength vector, calibrated measurement units or verified nodata rule is available.",
            "Partially zero pixels are preserved; full blank cubes are excluded, not repaired.",
            "PCA variance is estimated on deterministic training-pixel samples, not all dataset pixels.",
        ],
    }
    write_json_report(output_dir / "dataset_metadata.json", metadata)
    return metadata


def main():
    parser = argparse.ArgumentParser(description="Prepare exploratory content-group severity data without model training.")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--audit-dir", type=Path, default=PIPELINE_ROOT / "reports" / "current_audit")
    parser.add_argument("--output-dir", type=Path, default=PIPELINE_ROOT / "outputs" / "severity_v1")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--variance-threshold", type=float, default=0.99)
    parser.add_argument("--pca-pixels-per-image", type=int, default=64)
    args = parser.parse_args()
    try:
        metadata = prepare_data(args.source, args.audit_dir, args.output_dir, args.seed,
                                args.variance_threshold, args.pca_pixels_per_image, True)
    except (OSError, ValueError, RuntimeError, KeyError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Preparation failed: {error}\n")
    print(f"Prepared {metadata['accepted_records']} usable cubes; {metadata['excluded_records']} exclusions retained in manifest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
