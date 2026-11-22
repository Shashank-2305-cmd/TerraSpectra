"""
TerraSpectra Automated Tests - AI/ML Deep Learning Models (Member 2)
"""

import sys
import numpy as np
import torch
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml_model.models import Hyperspectral3DCNN, HyperspectralViT, Hybrid3DCNNViT, get_model
from ml_model.inference.inference import HyperspectralPredictor, DEFAULT_CLASS_NAMES


class TestModelArchitectures:

    @pytest.mark.parametrize("model_name", ["3dcnn", "vit", "hybrid"])
    def test_forward_pass_shape(self, model_name):
        batch_size = 2
        bands = 30
        patch_size = 11
        num_classes = 16

        x = torch.randn(batch_size, 1, bands, patch_size, patch_size)
        model = get_model(model_name, in_bands=bands, patch_size=patch_size, num_classes=num_classes)
        out = model(x)

        assert out.shape == (batch_size, num_classes)
        assert not torch.isnan(out).any()


class TestInferenceEngine:

    def test_single_patch_inference(self):
        predictor = HyperspectralPredictor(
            model_name="hybrid",
            in_bands=30,
            patch_size=11,
            num_classes=16
        )

        dummy_patch = np.random.randn(30, 11, 11).astype(np.float32)
        res = predictor.predict_patch(dummy_patch)

        assert "class_id" in res
        assert "class_name" in res
        assert "confidence" in res
        assert "risk_level" in res
        assert 0.0 <= res["confidence"] <= 1.0
        assert res["risk_level"] in {"low", "medium", "high"}

    def test_tiled_inference_and_summary(self):
        predictor = HyperspectralPredictor(
            model_name="3dcnn",
            in_bands=30,
            patch_size=11,
            num_classes=16
        )

        dummy_cube = np.random.randn(25, 25, 30).astype(np.float32)
        result = predictor.predict_cube_tiles(dummy_cube, stride=11, batch_size=8)

        assert "summary" in result
        assert "predictions" in result
        assert result["summary"]["total_pixels"] > 0
        assert 0.0 <= result["summary"]["risk_percentage"] <= 100.0
