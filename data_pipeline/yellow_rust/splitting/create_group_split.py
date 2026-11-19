from collections import defaultdict
from itertools import combinations

import numpy as np


PARTITIONS = ("train", "validation", "internal_test")


def assign_content_groups(records, seed=42, trials=64):
    competition_groups = {
        row["exact_group"] for row in records
        if row["official_manifest"] == "test.csv"
        and row["quality_status"] == "accepted"
    }
    groups = defaultdict(list)
    for row in records:
        if row["official_manifest"] == "test.csv":
            row["partition"] = "competition_test"
            continue
        row["partition"] = "excluded"
        if row["quality_status"] != "accepted":
            continue
        if row["exact_group"] in competition_groups:
            row["quality_status"] = "excluded"
            row["quality_reason"] = "exact_duplicate_of_competition_holdout"
            continue
        target = float(row["label_raw"])
        if not np.isfinite(target) or not 0 <= target <= 100:
            raise ValueError(f"Invalid severity target for {row['id']}")
        groups[row["exact_group"]].append(row)
    group_ids = sorted(groups)
    if len(group_ids) < 3:
        raise ValueError("At least three eligible content groups are required")
    if trials < 1:
        raise ValueError("At least one split candidate is required")
    group_histograms = np.array([
        np.histogram([float(row["label_raw"]) for row in groups[group]],
                     bins=np.linspace(0, 100, 11))[0]
        for group in group_ids
    ], dtype=np.float64)
    n_train = min(max(1, int(len(group_ids) * 0.7)), len(group_ids) - 2)
    n_validation = min(max(1, int(len(group_ids) * 0.15)),
                       len(group_ids) - n_train - 1)
    boundaries = (n_train, n_train + n_validation)
    ratios = np.array([0.7, 0.15, 0.15])
    expected = ratios[:, None] * group_histograms.sum(axis=0)
    rng = np.random.default_rng(seed)
    best_score = np.inf
    best_parts = None
    for _ in range(trials):
        parts = np.split(rng.permutation(len(group_ids)), boundaries)
        observed = np.array([group_histograms[part].sum(axis=0)
                             for part in parts])
        score = float(np.sum((observed - expected) ** 2 / (expected + 1)))
        if score < best_score:
            best_score, best_parts = score, parts
    for partition, indices in zip(PARTITIONS, best_parts):
        for index in indices:
            for row in groups[group_ids[index]]:
                row["partition"] = partition
    return summarize_split(records, seed, trials, best_score)


def summarize_split(records, seed, trials, balance_score):
    eligible = [row for row in records if row["quality_status"] == "accepted"]
    sample_sets = {}
    group_sets = {}
    summary = {}
    for partition in (*PARTITIONS, "competition_test"):
        rows = [row for row in eligible if row["partition"] == partition]
        sample_sets[partition] = {row["id"] for row in rows}
        group_sets[partition] = {row["exact_group"] for row in rows}
        values = np.array([float(row["label_raw"]) for row in rows
                           if row["label_raw"] != ""])
        summary[partition] = {
            "samples": len(rows), "groups": len(group_sets[partition]),
            "label_min": float(values.min()) if values.size else None,
            "label_max": float(values.max()) if values.size else None,
            "label_mean": float(values.mean()) if values.size else None,
            "label_std": float(values.std()) if values.size else None,
            "zero_labels": int(np.count_nonzero(values == 0)),
        }
    intersections = {}
    for first, second in combinations(sample_sets, 2):
        pair = f"{first}__{second}"
        intersections[pair] = {
            "sample_ids": len(sample_sets[first] & sample_sets[second]),
            "exact_content_groups": len(group_sets[first] & group_sets[second]),
        }
    if any(value for pair in intersections.values() for value in pair.values()):
        raise ValueError("Sample or exact-content group leakage detected")
    if sum(len(ids) for ids in sample_sets.values()) != len(eligible):
        raise ValueError("Eligible records are missing or have duplicate IDs")
    return {
        "strategy": "exploratory_exact_content_groups",
        "group_identity": "SHA-256 of shape, canonical dtype and C-order array values",
        "seed": seed, "candidate_trials": trials,
        "requested_group_ratios": [0.7, 0.15, 0.15],
        "severity_balance_bins": list(range(0, 101, 10)),
        "severity_bins_are_targets": False,
        "balance_score": balance_score,
        "partitions": summary, "intersections": intersections,
        "spatial_independence_verified": False,
        "temporal_independence_verified": False,
        "limitations": [
            "Content hashes are engineering proxies, not plot identities.",
            "Singleton content groups reduce this to an exploratory sample split.",
            "Near-duplicate screening does not establish spatial independence.",
            "Public acquisition dates are not per-sample temporal metadata.",
        ],
    }
