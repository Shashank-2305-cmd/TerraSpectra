"""
TerraSpectra Geospatial Data Pipeline - Hyperspectral Ingestion Module
Member 1: Geospatial Data Pipeline Engineer

Provides robust, multi-format hyperspectral image cube ingestion supporting:
- GeoTIFF (.tif, .tiff) via rasterio (with fallback to PIL/scipy)
- HDF5 / NetCDF (.h5, .hdf5) via h5py
- MATLAB format (.mat) via scipy.io
- NumPy format (.npy)
"""

import os
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
import numpy as np


class HyperspectralIngestion:
    """Handles ingestion and validation of hyperspectral image cubes."""

    SUPPORTED_EXTENSIONS = {".npy", ".mat", ".h5", ".hdf5", ".tif", ".tiff"}

    @classmethod
    def load_cube(cls, file_path: str | Path) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Load a hyperspectral cube from any supported file format.

        Returns:
            cube: NumPy ndarray of shape (Height, Width, Spectral_Bands) with dtype float32.
            metadata: Dictionary containing dimensions, data types, and format-specific attributes.
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Hyperspectral file not found at: {path}")

        ext = path.suffix.lower()
        if ext not in cls.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format '{ext}'. Supported formats: {cls.SUPPORTED_EXTENSIONS}"
            )

        if ext == ".npy":
            cube, metadata = cls._load_npy(path)
        elif ext == ".mat":
            cube, metadata = cls._load_mat(path)
        elif ext in {".h5", ".hdf5"}:
            cube, metadata = cls._load_hdf5(path)
        elif ext in {".tif", ".tiff"}:
            cube, metadata = cls._load_geotiff(path)
        else:
            raise NotImplementedError(f"Loader for {ext} not implemented.")

        # Ensure (H, W, B) 3D float32 shape
        cube = cls._standardize_cube(cube)
        metadata.update(cls.compute_statistics(cube))
        metadata["filepath"] = str(path.resolve())
        metadata["filename"] = path.name

        return cube, metadata

    @staticmethod
    def _load_npy(path: Path) -> Tuple[np.ndarray, Dict[str, Any]]:
        cube = np.load(path, mmap_mode="r")
        metadata = {
            "source_format": "NumPy (.npy)",
            "raw_shape": list(cube.shape),
            "raw_dtype": str(cube.dtype),
        }
        return np.array(cube, dtype=np.float32, copy=True), metadata

    @staticmethod
    def _load_mat(path: Path) -> Tuple[np.ndarray, Dict[str, Any]]:
        import scipy.io as sio

        data = sio.loadmat(str(path))
        # Find 3D array in mat variables
        candidate_keys = [k for k in data.keys() if not k.startswith("__")]
        cube_key = None
        for k in candidate_keys:
            if isinstance(data[k], np.ndarray) and data[k].ndim == 3:
                cube_key = k
                break
        if cube_key is None:
            # Check 2D if single slice
            for k in candidate_keys:
                if isinstance(data[k], np.ndarray):
                    cube_key = k
                    break

        if cube_key is None:
            raise ValueError(f"No array data found in MATLAB file {path}")

        cube = data[cube_key]
        metadata = {
            "source_format": "MATLAB (.mat)",
            "variable_name": cube_key,
            "raw_shape": list(cube.shape),
            "raw_dtype": str(cube.dtype),
        }
        return np.array(cube, dtype=np.float32, copy=True), metadata

    @staticmethod
    def _load_hdf5(path: Path) -> Tuple[np.ndarray, Dict[str, Any]]:
        import h5py

        with h5py.File(str(path), "r") as f:
            dataset_key = None
            for key in f.keys():
                if isinstance(f[key], h5py.Dataset):
                    dataset_key = key
                    break
                elif isinstance(f[key], h5py.Group):
                    for subkey in f[key].keys():
                        if isinstance(f[key][subkey], h5py.Dataset):
                            dataset_key = f"{key}/{subkey}"
                            break

            if dataset_key is None:
                raise ValueError(f"No suitable dataset found in HDF5 file {path}")

            dataset = f[dataset_key]
            cube = dataset[()]
            attrs = {k: str(v) for k, v in dataset.attrs.items()}

        metadata = {
            "source_format": "HDF5 (.h5)",
            "dataset_key": dataset_key,
            "raw_shape": list(cube.shape),
            "raw_dtype": str(cube.dtype),
            "hdf5_attributes": attrs,
        }
        return np.array(cube, dtype=np.float32, copy=True), metadata

    @staticmethod
    def _load_geotiff(path: Path) -> Tuple[np.ndarray, Dict[str, Any]]:
        try:
            import rasterio

            with rasterio.open(str(path)) as src:
                # rasterio returns shape (bands, height, width)
                bands = src.read()
                # Transpose to (height, width, bands)
                cube = np.transpose(bands, (1, 2, 0))
                metadata = {
                    "source_format": "GeoTIFF (.tif)",
                    "crs": str(src.crs),
                    "transform": list(src.transform),
                    "bounds": list(src.bounds),
                    "raw_shape": list(cube.shape),
                    "raw_dtype": str(cube.dtype),
                }
                return np.array(cube, dtype=np.float32, copy=True), metadata
        except ImportError:
            # Fallback for TIFF reading without rasterio
            from PIL import Image

            img = Image.open(str(path))
            frames = []
            try:
                while True:
                    frames.append(np.array(img))
                    img.seek(img.tell() + 1)
            except EOFError:
                pass

            if len(frames) > 1:
                cube = np.stack(frames, axis=-1)
            else:
                cube = frames[0]
                if cube.ndim == 2:
                    cube = np.expand_dims(cube, axis=-1)

            metadata = {
                "source_format": "TIFF (Fallback Loader)",
                "raw_shape": list(cube.shape),
                "raw_dtype": str(cube.dtype),
            }
            return np.array(cube, dtype=np.float32, copy=True), metadata

    @staticmethod
    def _standardize_cube(cube: np.ndarray) -> np.ndarray:
        """Standardizes hyperspectral cube into (Height, Width, Spectral_Bands)."""
        if cube.ndim == 2:
            cube = np.expand_dims(cube, axis=-1)
        elif cube.ndim == 3:
            # Common case: if shape is (Bands, H, W) where Bands > H and Bands > W, transpose
            if cube.shape[0] > cube.shape[1] and cube.shape[0] > cube.shape[2]:
                cube = np.transpose(cube, (1, 2, 0))
        elif cube.ndim == 4:
            # Squeeze extra leading or batch dimension e.g. (1, H, W, B)
            cube = np.squeeze(cube)
            if cube.ndim != 3:
                raise ValueError(f"Cannot standardize 4D tensor with shape {cube.shape}")
        else:
            raise ValueError(f"Unsupported hyperspectral cube dimension: {cube.ndim}")

        return cube.astype(np.float32)

    @staticmethod
    def compute_statistics(cube: np.ndarray) -> Dict[str, Any]:
        """Calculates descriptive quality and validation statistics for the cube."""
        h, w, b = cube.shape
        nan_count = int(np.isnan(cube).sum())
        inf_count = int(np.isinf(cube).sum())
        zero_count = int((cube == 0).sum())
        total_voxels = h * w * b

        return {
            "height": int(h),
            "width": int(w),
            "spectral_bands": int(b),
            "total_pixels": int(h * w),
            "min_value": float(np.nanmin(cube)) if nan_count < total_voxels else 0.0,
            "max_value": float(np.nanmax(cube)) if nan_count < total_voxels else 0.0,
            "mean_value": float(np.nanmean(cube)) if nan_count < total_voxels else 0.0,
            "std_value": float(np.nanstd(cube)) if nan_count < total_voxels else 0.0,
            "nan_voxels": nan_count,
            "inf_voxels": inf_count,
            "zero_voxels": zero_count,
            "is_valid": (nan_count == 0 and inf_count == 0),
        }

    @staticmethod
    def extract_rgb_composite(
        cube: np.ndarray,
        red_band: int = 50,
        green_band: int = 30,
        blue_band: int = 15
    ) -> np.ndarray:
        """Extracts and normalizes a 3-channel RGB visual representation from selected bands."""
        h, w, b = cube.shape
        r = min(red_band, b - 1)
        g = min(green_band, b - 1)
        bl = min(blue_band, b - 1)

        rgb = np.stack([cube[:, :, r], cube[:, :, g], cube[:, :, bl]], axis=-1)
        # Min-max normalization for display
        rgb_min = rgb.min(axis=(0, 1), keepdims=True)
        rgb_max = rgb.max(axis=(0, 1), keepdims=True)
        spread = rgb_max - rgb_min
        spread[spread == 0] = 1.0
        normalized = (rgb - rgb_min) / spread
        return (normalized * 255.0).clip(0, 255).astype(np.uint8)


def load_hyperspectral_cube(file_path: str | Path) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Convenience function for loading hyperspectral cubes."""
    return HyperspectralIngestion.load_cube(file_path)
