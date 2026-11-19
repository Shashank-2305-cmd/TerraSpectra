"""PyTorch loading of prepared yellow-rust artifacts, without fitting or augmentation."""

import csv
import hashlib
from io import BytesIO
import json
from numbers import Integral
from pathlib import Path, PureWindowsPath
import zipfile

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset


_SPLITS = frozenset({"train", "validation", "internal_test", "competition_test"})
_REPRESENTATIONS = frozenset({"pca", "normalized"})
_MANIFEST_COLUMNS = frozenset({
    "id", "member", "label_raw", "official_manifest", "quality_status",
    "quality_reason", "exact_group", "partition", "npy_sha256", "pca_file",
})


def _metadata_shape(metadata, key):
    shape = metadata.get(key)
    if (not isinstance(shape, list) or len(shape) != 3
            or any(type(size) is not int or size <= 0 for size in shape)):
        raise ValueError(f"{key} must contain three positive integer CHW dimensions")
    return tuple(shape)


def _validate_array(array, shape, name):
    if not isinstance(array, np.ndarray) or array.shape != shape:
        raise ValueError(f"{name} must have shape {shape}")
    if array.dtype.kind not in "iuf":
        raise ValueError(f"{name} must contain real numeric values")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must contain only finite values")


def _load_npz_arrays(path, names):
    archive = np.load(path, allow_pickle=False)
    if not isinstance(archive, np.lib.npyio.NpzFile):
        raise ValueError(f"{path.name} must be an NPZ archive")
    with archive:
        missing = set(names).difference(archive.files)
        if missing:
            raise ValueError(f"{path.name} is missing arrays: {', '.join(sorted(missing))}")
        return {name: archive[name] for name in names}


class HyperspectralDataset(Dataset):
    """Load CHW images; competition samples intentionally have no target key."""

    def __init__(self, dataset_dir, split, representation="pca", source_zip=None):
        if not isinstance(split, str) or split not in _SPLITS:
            raise ValueError(f"Invalid split {split!r}; expected one of {sorted(_SPLITS)}")
        if not isinstance(representation, str) or representation not in _REPRESENTATIONS:
            raise ValueError("representation must be 'pca' or 'normalized'")
        if representation == "normalized" and source_zip is None:
            raise ValueError("source_zip is required for normalized representation")

        self.dataset_dir = Path(dataset_dir).resolve()
        self.split = split
        self.representation = representation
        self.source_zip = Path(source_zip).resolve() if source_zip is not None else None
        if representation == "normalized" and not self.source_zip.is_file():
            raise FileNotFoundError(f"Source ZIP does not exist: {self.source_zip}")

        with (self.dataset_dir / "dataset_metadata.json").open(encoding="utf-8") as stream:
            self.metadata = json.load(stream)
        if not isinstance(self.metadata, dict):
            raise ValueError("dataset_metadata.json must contain a JSON object")
        self.normalized_shape_chw = _metadata_shape(self.metadata, "normalized_shape_chw")
        self.pca_shape_chw = _metadata_shape(self.metadata, "pca_shape_chw")
        if self.normalized_shape_chw[1:] != self.pca_shape_chw[1:]:
            raise ValueError("Normalized and PCA metadata spatial shapes must match")
        if self.metadata.get("normalization_storage") != "on_demand_from_original_zip":
            raise ValueError("Unsupported normalization_storage in dataset metadata")
        if self.metadata.get("pca_storage") != "npz":
            raise ValueError("Unsupported pca_storage in dataset metadata")

        bands = self.normalized_shape_chw[0]
        components = self.pca_shape_chw[0]
        transform_shapes = {
            "scaler_mean": (bands,),
            "scaler_scale": (bands,),
            "pca_mean": (bands,),
            "pca_components": (components, bands),
        }
        transforms = _load_npz_arrays(self.dataset_dir / "transforms.npz", transform_shapes)
        for name, shape in transform_shapes.items():
            _validate_array(transforms[name], shape, name)
        if (transforms["scaler_scale"] <= 0).any():
            raise ValueError("scaler_scale must be strictly positive")
        with np.errstate(over="ignore", under="ignore", invalid="ignore"):
            self.scaler_mean = transforms["scaler_mean"].astype(np.float32)
            self.scaler_scale = transforms["scaler_scale"].astype(np.float32)
        _validate_array(self.scaler_mean, (bands,), "float32 scaler_mean")
        _validate_array(self.scaler_scale, (bands,), "float32 scaler_scale")
        if (self.scaler_scale <= 0).any():
            raise ValueError("scaler_scale must remain strictly positive in float32")

        self.samples = []
        self._targets = []
        manifest_path = self.dataset_dir / "sample_manifest.csv"
        with manifest_path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            missing = _MANIFEST_COLUMNS.difference(reader.fieldnames or [])
            if missing:
                raise ValueError(f"sample_manifest.csv is missing columns: {', '.join(sorted(missing))}")
            seen_ids = set()
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError("Manifest row contains missing or extra fields")
                sample_id = row["id"]
                if not isinstance(sample_id, str) or not sample_id.strip():
                    raise ValueError("Manifest samples must have a nonempty id")
                if sample_id in seen_ids:
                    raise ValueError(f"Duplicate manifest sample ID: {sample_id}")
                seen_ids.add(sample_id)
                if row["quality_status"] != "accepted" or row["partition"] != split:
                    continue
                expected_manifest = "test.csv" if split == "competition_test" else "train.csv"
                if row["official_manifest"] != expected_manifest:
                    raise ValueError("Official manifest does not match the requested partition")
                if split != "competition_test":
                    try:
                        target = float(row["label_raw"])
                    except (TypeError, ValueError) as error:
                        raise ValueError(f"Missing or malformed label for {sample_id!r}") from error
                    if not np.isfinite(target) or not 0 <= target <= 100:
                        raise ValueError(f"Label for {sample_id!r} must be a finite percentage in [0, 100]")
                    self._targets.append(target)
                if representation == "pca":
                    self._pca_path(row["pca_file"])
                else:
                    if not isinstance(row["member"], str) or not row["member"]:
                        raise ValueError(f"Missing ZIP member for {sample_id!r}")
                    digest = row["npy_sha256"]
                    if (not isinstance(digest, str) or len(digest) != 64
                            or any(char not in "0123456789abcdefABCDEF" for char in digest)):
                        raise ValueError(f"Invalid npy_sha256 for {sample_id!r}")
                self.samples.append(row)

    def _pca_path(self, relative):
        if not isinstance(relative, str) or not relative.strip():
            raise ValueError("pca_file must be a nonempty relative artifact path")
        windows_path = PureWindowsPath(relative)
        path = Path(relative.replace("\\", "/"))
        if windows_path.drive or windows_path.root or path.is_absolute() or ".." in path.parts:
            raise ValueError("pca_file must be a relative path confined to dataset_dir")
        resolved = (self.dataset_dir / path).resolve()
        if not resolved.is_relative_to(self.dataset_dir):
            raise ValueError("pca_file must stay inside dataset_dir")
        return resolved

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        row = self.samples[index]
        if self.representation == "pca":
            path = self._pca_path(row["pca_file"])
            cube = _load_npz_arrays(path, ("cube",))["cube"]
            channels, height, width = self.pca_shape_chw
            _validate_array(cube, (height, width, channels), "PCA cube")
        else:
            # Keep no open ZIP handle on the dataset: workers can safely spawn on Windows.
            with zipfile.ZipFile(self.source_zip, "r") as archive:
                raw = archive.read(row["member"])
            if hashlib.sha256(raw).hexdigest() != row["npy_sha256"].lower():
                raise ValueError(f"NPY SHA256 mismatch for {row['id']!r}")
            with BytesIO(raw) as stream:
                cube = np.load(stream, allow_pickle=False)
                if isinstance(cube, np.lib.npyio.NpzFile):
                    cube.close()
                    raise ValueError("ZIP member must contain a single NPY array")
            channels, height, width = self.normalized_shape_chw
            _validate_array(cube, (height, width, channels), "Source cube")
            with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
                cube = (cube.astype(np.float32) - self.scaler_mean) / self.scaler_scale

        # A fresh C-order copy is writable even when a stored array is read-only or Fortran-order.
        with np.errstate(over="ignore", invalid="ignore"):
            image = np.array(cube.transpose(2, 0, 1), dtype=np.float32, order="C", copy=True)
        _validate_array(image, (channels, height, width), "float32 image")
        sample = {"image": torch.from_numpy(image), "sample_id": row["id"]}
        if self.split != "competition_test":
            sample["target"] = torch.tensor(self._targets[index], dtype=torch.float32)
        return sample


def create_dataloader(dataset_dir, split, representation="pca", source_zip=None,
                      batch_size=8, num_workers=0, seed=42, shuffle=None):
    """Create a reproducible loader, shuffling only training by default."""
    if isinstance(batch_size, bool) or not isinstance(batch_size, Integral) or batch_size <= 0:
        raise ValueError("batch_size must be a positive integer")
    if isinstance(num_workers, bool) or not isinstance(num_workers, Integral) or num_workers < 0:
        raise ValueError("num_workers must be a nonnegative integer")
    if (isinstance(seed, bool) or not isinstance(seed, Integral)
            or not -(2 ** 63) <= seed <= 2 ** 64 - 1):
        raise ValueError("seed must be an integer in the torch.Generator seed range")
    if shuffle is not None and not isinstance(shuffle, bool):
        raise ValueError("shuffle must be a bool or None")
    dataset = HyperspectralDataset(dataset_dir, split, representation, source_zip)
    generator = torch.Generator().manual_seed(int(seed))
    return DataLoader(
        dataset,
        batch_size=int(batch_size),
        num_workers=int(num_workers),
        shuffle=(split == "train") if shuffle is None else shuffle,
        generator=generator,
    )
