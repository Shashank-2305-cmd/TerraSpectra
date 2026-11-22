
import zipfile
import io
import csv
import numpy as np
from pathlib import Path

# --------------------------------------------------
# 1. PROJECT AND DATASET PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ZIP_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "yellow_rust"
    / "beyond-visible-spectrum-ai-for-agriculture-2025.zip"
)

print("Project root:", PROJECT_ROOT)
print("Dataset ZIP exists:", ZIP_PATH.exists())

if not ZIP_PATH.exists():
    raise FileNotFoundError(f"Dataset ZIP not found: {ZIP_PATH}")

print(
    "Dataset ZIP size (GB):",
    round(ZIP_PATH.stat().st_size / (1024 ** 3), 2)
)


# --------------------------------------------------
# 2. READ CSV FILES DIRECTLY FROM ZIP
# --------------------------------------------------

def read_csv_from_zip(zip_file, filename):
    with zip_file.open(filename) as file:
        return list(
            csv.DictReader(
                io.TextIOWrapper(file, encoding="utf-8")
            )
        )


with zipfile.ZipFile(ZIP_PATH, "r") as archive:
    train_data = read_csv_from_zip(archive, "train.csv")
    test_data = read_csv_from_zip(archive, "test.csv")

print("\nDataset metadata:")
print("Training samples:", len(train_data))
print("Testing samples:", len(test_data))
print("Training columns:", list(train_data[0].keys()))
print("Testing columns:", list(test_data[0].keys()))


# --------------------------------------------------
# 3. VALIDATE SAMPLE IDS
# --------------------------------------------------

with zipfile.ZipFile(ZIP_PATH, "r") as archive:
    array_files = [
        name
        for name in archive.namelist()
        if name.startswith("ot/ot/") and name.endswith(".npy")
    ]

train_ids = [row["id"] for row in train_data]
test_ids = [row["id"] for row in test_data]
all_ids = train_ids + test_ids

array_ids = {
    Path(name).name for name in array_files
}

print("\nSample ID validation:")
print("Array files:", len(array_ids))
print("Unique CSV IDs:", len(set(all_ids)))
print("Duplicate CSV IDs:", len(all_ids) - len(set(all_ids)))
print("Missing array files:", len(set(all_ids) - array_ids))
print("Unlisted array files:", len(array_ids - set(all_ids)))
print("Train-test overlap:", len(set(train_ids) & set(test_ids)))

if set(all_ids) != array_ids:
    raise ValueError("CSV IDs and array filenames do not match!")


# --------------------------------------------------
# 4. TRAINING LABEL ANALYSIS
# --------------------------------------------------

train_labels = np.array(
    [float(row["label"]) for row in train_data]
)

print("\nTraining label analysis:")
print("Minimum severity:", train_labels.min())
print("Maximum severity:", train_labels.max())
print("Mean severity:", round(float(train_labels.mean()), 2))
print("Median severity:", round(float(np.median(train_labels)), 2))
print("Missing labels:", np.isnan(train_labels).sum())
print(
    "Labels outside 0-100:",
    np.sum((train_labels < 0) | (train_labels > 100))
)


# --------------------------------------------------
# 5. INSPECT ONE SAMPLE ARRAY
# --------------------------------------------------

with zipfile.ZipFile(ZIP_PATH, "r") as archive:

    sample_path = "ot/ot/sample100.npy"

    sample_bytes = archive.read(sample_path)

    sample = np.load(
        io.BytesIO(sample_bytes),
        allow_pickle=False
    )

print("\nSpectral array inspection:")
print("Sample:", sample_path)
print("Shape:", sample.shape)
print("Data type:", sample.dtype)
print("Minimum value:", sample.min())
print("Maximum value:", sample.max())
print("Mean value:", round(float(sample.mean()), 2))
print(
    "Zero percentage:",
    round(np.count_nonzero(sample == 0) / sample.size * 100, 2)
)


# --------------------------------------------------
# 6. FULL DATASET QUALITY SCAN
# --------------------------------------------------

print("\nStarting full dataset quality scan...")

label_map = {
    row["id"]: float(row["label"])
    for row in train_data
}

quality_records = []

expected_shape = (128, 128, 125)

with zipfile.ZipFile(ZIP_PATH, "r") as archive:

    for index, sample_id in enumerate(all_ids, start=1):

        array_path = f"ot/ot/{sample_id}"

        record = {
            "sample_id": sample_id,
            "split": "train" if sample_id in label_map else "test",
            "label": label_map.get(sample_id, ""),
            "status": "",
            "shape": "",
            "dtype": "",
            "min_value": "",
            "max_value": "",
            "mean_value": "",
            "zero_percentage": ""
        }

        try:
            sample_bytes = archive.read(array_path)

            sample = np.load(
                io.BytesIO(sample_bytes),
                allow_pickle=False
            )

            record["shape"] = str(sample.shape)
            record["dtype"] = str(sample.dtype)

            zero_percentage = (
                np.count_nonzero(sample == 0) / sample.size
            ) * 100

            record["min_value"] = int(sample.min())
            record["max_value"] = int(sample.max())
            record["mean_value"] = round(
                float(sample.mean()), 2
            )
            record["zero_percentage"] = round(
                float(zero_percentage), 2
            )

            # Check zero values before checking shape
            if np.all(sample == 0):

                if sample.shape == expected_shape:
                    record["status"] = "all_zero"
                else:
                    record["status"] = "all_zero_unexpected_shape"

            elif sample.shape != expected_shape:
                record["status"] = "unexpected_shape"

            elif zero_percentage > 0:
                record["status"] = "partial_zero"

            else:
                record["status"] = "valid"

        except Exception as error:

            record["status"] = "unreadable"

            print(
                f"Warning: Could not read {sample_id}: {error}"
            )

        quality_records.append(record)

        if index % 250 == 0:
            print(f"Scanned {index}/{len(all_ids)} samples")


# --------------------------------------------------
# 7. SAVE QUALITY REPORT
# --------------------------------------------------

report_dir = PROJECT_ROOT / "reports" / "yellow_rust"

report_dir.mkdir(
    parents=True,
    exist_ok=True
)

report_path = report_dir / "array_quality_report.csv"

with open(
    report_path,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=quality_records[0].keys()
    )

    writer.writeheader()
    writer.writerows(quality_records)


# --------------------------------------------------
# 8. PRINT QUALITY SUMMARY
# --------------------------------------------------

print("\nQuality scan completed!")

status_types = [
    "valid",
    "partial_zero",
    "all_zero",
    "all_zero_unexpected_shape",
    "unreadable",
    "unexpected_shape"
]

for status in status_types:

    count = sum(
        record["status"] == status
        for record in quality_records
    )

    print(f"{status}: {count}")


print("\nTotal samples scanned:", len(quality_records))

print("\nQuality report saved to:")
print(report_path)
