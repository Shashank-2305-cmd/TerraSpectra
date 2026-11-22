"""
TerraSpectra Geospatial Data Pipeline - Unified Preprocessing Pipeline
Member 1: Geospatial Data Pipeline Engineer

Provides an automated pipeline combining:
1. Cube ingestion and dimensional validation
2. Missing / NaN / Inf sanitization
3. Spectral normalization
4. PCA reduction
5. Patch and tile extraction for downstream AI/ML and inference
"""

from pathlib import Path
from typing import Dict, Any, Tuple, Optional
import numpy as np

from data_pipeline.ingestion.ingestion import HyperspectralIngestion
from data_pipeline.dimensionality_reduction.pca import HyperspectralPCA


class PreprocessingPipeline:
    """End-to-end preprocessing pipeline for hyperspectral cubes."""

    def __init__(
        self,
        pca_components: int = 30,
        patch_size: int = 11,
        pca_model_path: Optional[str | Path] = None
    ):
        self.pca_components = pca_components
        self.patch_size = patch_size
        self.half_patch = patch_size // 2
        self.pca_model_path = pca_model_path
        self.pca_model: Optional[HyperspectralPCA] = None

        if pca_model_path and Path(pca_model_path).exists():
            self.pca_model = HyperspectralPCA.load(pca_model_path)

    def clean_cube(self, cube: np.ndarray) -> np.ndarray:
        """Sanitizes hyperspectral data by removing NaNs and Infs."""
        cleaned = np.array(cube, dtype=np.float32, copy=True)
        nan_mask = np.isnan(cleaned)
        inf_mask = np.isinf(cleaned)

        if np.any(nan_mask):
            cleaned[nan_mask] = 0.0
        if np.any(inf_mask):
            cleaned[inf_mask] = 0.0

        return cleaned

    def process_cube(
        self,
        cube: np.ndarray,
        fit_pca: bool = False,
        mask: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Executes cleaning, normalization, and PCA dimensionality reduction on an image cube.

        Returns:
            reduced_cube: Array of shape (Height, Width, pca_components)
            pipeline_info: Dictionary detailing dimensions and PCA stats.
        """
        cleaned = self.clean_cube(cube)
        h, w, b = cleaned.shape

        if self.pca_model is None or fit_pca:
            self.pca_model = HyperspectralPCA(n_components=self.pca_components)
            self.pca_model.fit(cleaned, mask=mask)

        reduced_cube = self.pca_model.transform(cleaned)

        info = {
            "original_shape": [int(h), int(w), int(b)],
            "processed_shape": list(reduced_cube.shape),
            "pca_components": int(self.pca_components),
            "patch_size": int(self.patch_size),
            "explained_variance": self.pca_model.metadata.get("total_explained_variance", 0.0),
        }
        return reduced_cube, info

    def extract_patch(
        self,
        cube: np.ndarray,
        row: int,
        col: int
    ) -> np.ndarray:
        """
        Extract an (patch_size, patch_size, bands) spatial patch centered at (row, col)
        with mirror padding if near borders.
        """
        h, w, b = cube.shape
        hp = self.half_patch

        # Check if padding is required
        pad_top = max(0, hp - row)
        pad_bottom = max(0, (row + hp + 1) - h)
        pad_left = max(0, hp - col)
        pad_right = max(0, (col + hp + 1) - w)

        if pad_top > 0 or pad_bottom > 0 or pad_left > 0 or pad_right > 0:
            padded = np.pad(
                cube,
                ((pad_top, pad_bottom), (pad_left, pad_right), (0, 0)),
                mode="reflect"
            )
            r = row + pad_top
            c = col + pad_left
            patch = padded[r - hp : r + hp + 1, c - hp : c + hp + 1, :]
        else:
            patch = cube[row - hp : row + hp + 1, col - hp : col + hp + 1, :]

        # Return (bands, patch_size, patch_size) format
        return np.transpose(patch, (2, 0, 1)).astype(np.float32)

    def extract_tile_patches(
        self,
        cube: np.ndarray,
        stride: int = 1
    ) -> Tuple[np.ndarray, list[Tuple[int, int]]]:
        """
        Extracts overlapping patches across the whole cube for dense inference.
        Returns tensor batch (N, 1, bands, patch_size, patch_size) and coordinate list.
        """
        h, w, b = cube.shape
        coords = []
        patches = []

        for r in range(0, h, stride):
            for c in range(0, w, stride):
                patch = self.extract_patch(cube, r, c)
                patches.append(patch)
                coords.append((r, c))

        batch = np.stack(patches, axis=0)  # (N, bands, patch_size, patch_size)
        batch = np.expand_dims(batch, axis=1)  # (N, 1, bands, patch_size, patch_size)
        return batch, coords
