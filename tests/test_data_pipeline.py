"""
TerraSpectra Automated Tests - Geospatial Data Pipeline (Member 1)
"""

import os
import sys
import numpy as np
import pytest
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from data_pipeline.ingestion.ingestion import HyperspectralIngestion, load_hyperspectral_cube
from data_pipeline.dimensionality_reduction.pca import HyperspectralPCA
from data_pipeline.preprocessing.pipeline import PreprocessingPipeline
from data_pipeline.datasets.memory_utils import (
    estimate_array_ram_mb,
    format_bytes,
)


class TestHyperspectralIngestion:

    def test_load_npy_and_statistics(self, tmp_path):
        dummy_cube = np.random.randn(20, 20, 30).astype(np.float32)
        test_file = tmp_path / "test_cube.npy"
        np.save(test_file, dummy_cube)

        cube, meta = HyperspectralIngestion.load_cube(test_file)
        assert cube.shape == (20, 20, 30)
        assert meta["spectral_bands"] == 30
        assert meta["height"] == 20
        assert meta["width"] == 20
        assert meta["is_valid"] is True

    def test_extract_rgb_composite(self):
        cube = np.random.rand(25, 25, 30).astype(np.float32)
        rgb = HyperspectralIngestion.extract_rgb_composite(cube, 10, 5, 0)
        assert rgb.shape == (25, 25, 3)
        assert rgb.dtype == np.uint8


class TestHyperspectralPCA:

    def test_fit_transform_and_serialization(self, tmp_path):
        cube = np.random.randn(30, 30, 40).astype(np.float32)
        pca = HyperspectralPCA(n_components=10, batch_size=200)

        pca.fit(cube)
        assert pca.is_fitted is True
        assert len(pca.metadata["explained_variance_ratio"]) == 10

        reduced = pca.transform(cube)
        assert reduced.shape == (30, 30, 10)

        # Save and reload test
        save_path = tmp_path / "test_pca.npz"
        pca.save(save_path)
        assert save_path.exists()

        loaded_pca = HyperspectralPCA.load(save_path)
        assert loaded_pca.is_fitted is True
        reduced_loaded = loaded_pca.transform(cube)
        assert np.allclose(reduced, reduced_loaded, atol=1e-5)


class TestPreprocessingPipeline:

    def test_clean_and_patch_extraction(self):
        pipeline = PreprocessingPipeline(pca_components=10, patch_size=7)

        # Create cube with NaN to test cleaning
        dirty_cube = np.random.randn(20, 20, 15).astype(np.float32)
        dirty_cube[0, 0, 0] = np.nan
        dirty_cube[1, 1, 1] = np.inf

        cleaned = pipeline.clean_cube(dirty_cube)
        assert not np.isnan(cleaned).any()
        assert not np.isinf(cleaned).any()

        # Extract patch with reflection padding
        patch = pipeline.extract_patch(cleaned, row=0, col=0)
        assert patch.shape == (15, 7, 7)


def test_memory_utils_are_independent_of_dataset():
    cube = np.zeros((10, 10, 10), dtype=np.float32)

    assert estimate_array_ram_mb(cube) == pytest.approx(4000 / (1024 * 1024))
    assert format_bytes(1024) == "1.00 KB"
