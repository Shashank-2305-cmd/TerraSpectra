
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd


def main():
    root = Path(__file__).resolve().parents[2]

    archive_path = (
        root / "data" / "raw" / "yellow_rust"
        / "beyond-visible-spectrum-ai-for-agriculture-2025.zip"
    )

    output_path = (
        root / "ml_model" / "evaluation"
        / "yellow_rust_quality_manifest.json"
    )

    records = []

    print("Starting Yellow Rust dataset quality audit...")
    print("This may take some time because the archive is large.")

    with zipfile.ZipFile(archive_path) as archive:
        sample_files = {
            Path(name).name: name
            for name in archive.namelist()
            if name.lower().endswith(".npy")
        }

        for split in ("train", "test"):
            csv = pd.read_csv(archive.open(f"{split}.csv"))

            for _, row in csv.iterrows():
                sample_id = row["id"]
                record = {
                    "id": sample_id,
                    "split": split,
                    "label": (
                        float(row["label"])
                        if split == "train"
                        else None
                    ),
                    "shape": None,
                    "all_zero": None,
                    "partial_zero": None,
                    "error": None,
                }

                try:
                    filename = sample_files.get(sample_id)

                    if filename is None:
                        raise FileNotFoundError(
                            f"{sample_id} not found in archive"
                        )

                    raw = archive.read(filename)
                    array = np.load(io.BytesIO(raw), allow_pickle=False)

                    record["shape"] = list(array.shape)
                    record["all_zero"] = bool(np.all(array == 0))
                    record["partial_zero"] = bool(
                        np.any(array == 0) and not np.all(array == 0)
                    )

                    if not np.isfinite(array).all():
                        record["error"] = "Non-finite numerical values"

                except Exception as exc:
                    record["error"] = str(exc)

                records.append(record)

            print(f"Completed {split} split: {len(csv)} samples")

    summary = {
        "dataset": "Beyond Visible Spectrum AI for Agriculture 2025",
        "expected_shape": [128, 128, 125],
        "total_samples": len(records),
        "train_samples": sum(r["split"] == "train" for r in records),
        "test_samples": sum(r["split"] == "test" for r in records),
        "all_zero_samples": sum(r["all_zero"] is True for r in records),
        "partial_zero_samples": sum(
            r["partial_zero"] is True for r in records
        ),
        "unreadable_or_invalid_samples": sum(
            r["error"] is not None for r in records
        ),
        "unexpected_shape_samples": sum(
            r["shape"] is not None
            and r["shape"] != [128, 128, 125]
            for r in records
        ),
    }

    manifest = {
        "summary": summary,
        "samples": records,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=2)

    print("\nAUDIT SUMMARY")
    for key, value in summary.items():
        print(f"{key}: {value}")

    print(f"\nManifest saved to: {output_path}")


if __name__ == "__main__":
    main()
