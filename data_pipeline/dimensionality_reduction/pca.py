"""
TerraSpectra Geospatial Data Pipeline - Dimensionality Reduction Module
Member 1: Geospatial Data Pipeline Engineer

Provides reusable PCA dimensionality reduction for high-dimensional hyperspectral cubes.
Supports:
- Incremental PCA for memory-efficient handling of large image cubes
- Fitting on masked regions (e.g. training set only to prevent data leakage)
- Transforming full spatial cubes (H, W, B) -> (H, W, n_components)
- Model serialization & deserialization with metadata (explained variance ratio)
"""

import os
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
import numpy as np
from sklearn.decomposition import IncrementalPCA
from sklearn.preprocessing import StandardScaler


class HyperspectralPCA:
    """Manages PCA dimensionality reduction for hyperspectral image cubes."""

    def __init__(
        self,
        n_components: int = 30,
        batch_size: int = 4096,
        transform_batch_size: int = 10000
    ):
        self.n_components = n_components
        self.batch_size = batch_size
        self.transform_batch_size = transform_batch_size
        self.scaler: Optional[StandardScaler] = None
        self.pca: Optional[IncrementalPCA] = None
        self.is_fitted: bool = False
        self.metadata: Dict[str, Any] = {}

    def fit(
        self,
        cube: np.ndarray,
        mask: Optional[np.ndarray] = None
    ) -> "HyperspectralPCA":
        """
        Fit the scaler and PCA model on the hyperspectral cube.
        If a boolean mask is provided, fits only on masked pixels (e.g. training set).
        """
        h, w, b = cube.shape
        if b < self.n_components:
            raise ValueError(
                f"Spectral bands ({b}) is less than PCA components ({self.n_components})"
            )

        flat_cube = cube.reshape(-1, b)

        if mask is not None:
            flat_mask = mask.ravel()
            pixels = np.asarray(flat_cube[flat_mask], dtype=np.float32)
        else:
            pixels = np.asarray(flat_cube, dtype=np.float32)

        n_samples = len(pixels)
        if n_samples == 0:
            raise ValueError("No pixels available for PCA fitting.")

        # 1. Fit StandardScaler
        self.scaler = StandardScaler()
        self.scaler.fit(pixels)

        # 2. Fit IncrementalPCA in batches
        self.pca = IncrementalPCA(
            n_components=self.n_components,
            batch_size=min(self.batch_size, n_samples)
        )

        for i in range(0, n_samples, self.batch_size):
            batch = pixels[i : i + self.batch_size]
            batch_norm = self.scaler.transform(batch)
            self.pca.partial_fit(batch_norm)

        self.is_fitted = True
        cum_var = float(np.sum(self.pca.explained_variance_ratio_))
        self.metadata = {
            "n_components": int(self.n_components),
            "original_bands": int(b),
            "explained_variance_ratio": [float(x) for x in self.pca.explained_variance_ratio_],
            "total_explained_variance": cum_var,
            "fitted_samples": int(n_samples),
        }
        return self

    def transform(self, cube: np.ndarray) -> np.ndarray:
        """
        Transform a full hyperspectral cube (H, W, B) into reduced shape (H, W, n_components).
        """
        if not self.is_fitted or self.pca is None or self.scaler is None:
            raise RuntimeError("HyperspectralPCA is not fitted yet.")

        h, w, b = cube.shape
        flat_cube = cube.reshape(-1, b)
        n_pixels = flat_cube.shape[0]

        reduced_flat = np.empty(
            (n_pixels, self.n_components),
            dtype=np.float32
        )

        for i in range(0, n_pixels, self.transform_batch_size):
            batch = flat_cube[i : i + self.transform_batch_size]
            batch_norm = self.scaler.transform(batch)
            reduced_flat[i : i + self.transform_batch_size] = self.pca.transform(batch_norm)

        reduced_cube = reduced_flat.reshape(h, w, self.n_components)
        return reduced_cube

    def fit_transform(
        self,
        cube: np.ndarray,
        mask: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """Fit on the cube (or masked pixels) and transform the entire cube."""
        self.fit(cube, mask=mask)
        return self.transform(cube)

    def save(self, filepath: str | Path) -> None:
        """Save fitted PCA and scaler parameters to a .npz file."""
        if not self.is_fitted or self.pca is None or self.scaler is None:
            raise RuntimeError("Cannot save unfitted PCA model.")

        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        np.savez(
            path,
            mean=self.scaler.mean_,
            scale=self.scaler.scale_,
            components=self.pca.components_,
            explained_variance=self.pca.explained_variance_,
            explained_variance_ratio=self.pca.explained_variance_ratio_,
            singular_values=self.pca.singular_values_,
            pca_mean=self.pca.mean_,
            n_components=self.n_components,
        )

    @classmethod
    def load(cls, filepath: str | Path) -> "HyperspectralPCA":
        """Load a fitted PCA model and scaler from a .npz file."""
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"PCA artifact not found: {path}")

        data = np.load(path)
        n_comp = int(data["n_components"])
        inst = cls(n_components=n_comp)

        scaler = StandardScaler()
        scaler.mean_ = data["mean"]
        scaler.scale_ = data["scale"]
        scaler.var_ = data["scale"] ** 2
        scaler.n_features_in_ = len(data["mean"])

        pca = IncrementalPCA(n_components=n_comp)
        pca.components_ = data["components"]
        pca.explained_variance_ = data["explained_variance"]
        pca.explained_variance_ratio_ = data["explained_variance_ratio"]
        pca.singular_values_ = data["singular_values"]
        pca.mean_ = data["pca_mean"]
        pca.n_components_ = n_comp

        inst.scaler = scaler
        inst.pca = pca
        inst.is_fitted = True
        inst.metadata = {
            "n_components": n_comp,
            "total_explained_variance": float(np.sum(data["explained_variance_ratio"])),
        }
        return inst
