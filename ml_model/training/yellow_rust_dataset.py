
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset


class YellowRustDataset(Dataset):
    def __init__(self, archive_path, split="train"):
        if split not in ("train", "test"):
            raise ValueError("split must be 'train' or 'test'")

        self.archive_path = str(archive_path)
        self.split = split

        root = Path(__file__).resolve().parents[2]
        manifest_path = (
            root / "ml_model" / "evaluation"
            / "yellow_rust_quality_manifest.json"
        )

        if not manifest_path.exists():
            raise FileNotFoundError(
                f"Quality manifest not found: {manifest_path}"
            )

        with open(manifest_path, "r", encoding="utf-8") as file:
            manifest = json.load(file)

        self.quality = {
            item["id"]: item
            for item in manifest["samples"]
            if item["split"] == split
        }

        self.csv_name = f"{split}.csv"

        with zipfile.ZipFile(self.archive_path) as archive:
            self.samples = pd.read_csv(archive.open(self.csv_name))
            self.sample_files = {
                Path(name).name: name
                for name in archive.namelist()
                if name.lower().endswith(".npy")
            }

        self.excluded_samples = []
        self.unusable_samples = []

        if split == "train":
            valid_ids = []

            for sample_id in self.samples["id"]:
                quality = self.quality[sample_id]

                if (
                    quality["all_zero"] is True
                    or quality["error"] is not None
                    or quality["shape"] != [128, 128, 125]
                ):
                    self.excluded_samples.append(sample_id)
                else:
                    valid_ids.append(sample_id)

            self.samples = self.samples[
                self.samples["id"].isin(valid_ids)
            ].reset_index(drop=True)

        else:
            self.unusable_samples = [
                sample_id
                for sample_id in self.samples["id"]
                if (
                    self.quality[sample_id]["all_zero"] is True
                    or self.quality[sample_id]["error"] is not None
                    or self.quality[sample_id]["shape"] != [128, 128, 125]
                )
            ]

        missing = [
            name for name in self.samples["id"]
            if name not in self.sample_files
        ]

        if missing:
            raise FileNotFoundError(
                f"{len(missing)} samples are missing. First: {missing[:5]}"
            )

        self.zero_samples = set()
        self.partial_zero_samples = set()
        self.archive = None

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        if self.archive is None:
            self.archive = zipfile.ZipFile(self.archive_path)

        row = self.samples.iloc[index]
        sample_id = row["id"]

        if sample_id in self.unusable_samples:
            return None

        filename = self.sample_files[sample_id]
        raw = self.archive.read(filename)
        array = np.load(io.BytesIO(raw), allow_pickle=False)

        if array.shape != (128, 128, 125):
            raise ValueError(
                f"Unexpected shape for {sample_id}: {array.shape}"
            )

        if not np.isfinite(array).all():
            raise ValueError(
                f"Invalid numerical values found in {sample_id}"
            )

        if np.all(array == 0):
            self.zero_samples.add(sample_id)
        elif np.any(array == 0):
            self.partial_zero_samples.add(sample_id)

        array = array.astype(np.float32) / 10000.0
        array = np.transpose(array, (2, 0, 1))
        tensor = torch.from_numpy(array).unsqueeze(0)

        if self.split == "train":
            label = torch.tensor(
                float(row["label"]),
                dtype=torch.float32
            )
            return tensor, label

        return tensor, sample_id

    def print_quality_summary(self):
        print("\nDataset quality summary")
        print("Split:", self.split)
        print("Usable samples:", len(self.samples))
        print("Excluded training samples:", len(self.excluded_samples))
        print("Unusable test samples:", len(self.unusable_samples))
        print("Partially zero samples encountered:", len(self.partial_zero_samples))

    def close(self):
        if self.archive is not None:
            self.archive.close()
            self.archive = None
