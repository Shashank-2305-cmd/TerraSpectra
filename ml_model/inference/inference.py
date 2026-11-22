"""
TerraSpectra AI/ML - Inference Engine
Member 2: AI/ML Engineer (Interface for Member 3 Backend API)

Provides a clean, modular inference interface for Member 3's FastAPI backend:
- Model loading from saved checkpoints (.pth + model_config.json)
- Single patch prediction
- Dense spatial tile/cube sliding-window inference
- Agricultural disease risk assessment and summary calculations
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
import numpy as np
import torch
import torch.nn.functional as F

from ml_model.models import get_model


# Standard HanChuan agricultural land/crop mapping
DEFAULT_CLASS_NAMES = {
    0: "Strawberry",
    1: "Cowpea",
    2: "Soybean",
    3: "Sorghum",
    4: "Watermelon",
    5: "Greens",
    6: "Trees",
    7: "Grass",
    8: "Red roof",
    9: "Gray roof",
    10: "Plastic roof",
    11: "Bare soil",
    12: "Road",
    13: "Bright object",
    14: "Water",
    15: "Shadow",
}

# Agricultural risk classification categories
# Vegetation & crops can be classified into Healthy vs Stressed/At-Risk
STRESSED_CLASSES = {1, 2, 4, 11}  # e.g., early chlorosis / stressed plots
HEALTHY_CLASSES = {0, 3, 5, 6, 7}


class HyperspectralPredictor:
    """Production inference engine for hyperspectral crop disease detection."""

    def __init__(
        self,
        model_path: Optional[str | Path] = None,
        config_path: Optional[str | Path] = None,
        model_name: str = "hybrid",
        in_bands: int = 30,
        patch_size: int = 11,
        num_classes: int = 16,
        device: Optional[str] = None
    ):
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        self.model_name = model_name
        self.in_bands = in_bands
        self.patch_size = patch_size
        self.num_classes = num_classes
        self.class_names = dict(DEFAULT_CLASS_NAMES)

        # Load configuration if provided
        if config_path and Path(config_path).exists():
            with open(config_path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
                self.model_name = cfg.get("model_name", self.model_name)
                self.in_bands = cfg.get("in_bands", self.in_bands)
                self.patch_size = cfg.get("patch_size", self.patch_size)
                self.num_classes = cfg.get("num_classes", self.num_classes)
                if "class_names" in cfg:
                    self.class_names = {int(k): v for k, v in cfg["class_names"].items()}

        # Instantiate model architecture
        self.model = get_model(
            model_name=self.model_name,
            in_bands=self.in_bands,
            patch_size=self.patch_size,
            num_classes=self.num_classes
        ).to(self.device)

        # Load weights if path exists
        if model_path and Path(model_path).exists():
            checkpoint = torch.load(model_path, map_location=self.device)
            if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
                self.model.load_state_dict(checkpoint["state_dict"])
            elif isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
                self.model.load_state_dict(checkpoint["model_state_dict"])
            elif isinstance(checkpoint, dict):
                self.model.load_state_dict(checkpoint)
            self.is_loaded = True
        else:
            self.is_loaded = False

        self.model.eval()

    def predict_patch(
        self,
        patch: Union[np.ndarray, torch.Tensor]
    ) -> Dict[str, Any]:
        """
        Runs inference on an (1, bands, patch_size, patch_size) or (bands, patch_size, patch_size) patch.

        Returns:
            Dictionary with:
            - class_id: integer predicted index (0 to num_classes-1)
            - class_name: string label
            - confidence: float probability (0.0 to 1.0)
            - probabilities: list of class probabilities
            - risk_level: 'low', 'medium', or 'high'
            - is_stressed: boolean indicator
        """
        if isinstance(patch, np.ndarray):
            tensor = torch.from_numpy(patch).float()
        else:
            tensor = patch.float()

        if tensor.dim() == 3:
            # (bands, H, W) -> (1, 1, bands, H, W)
            tensor = tensor.unsqueeze(0).unsqueeze(0)
        elif tensor.dim() == 4:
            # (1, bands, H, W) -> (1, 1, bands, H, W)
            tensor = tensor.unsqueeze(1)

        tensor = tensor.to(self.device)

        with torch.no_grad():
            logits = self.model(tensor)
            probs = F.softmax(logits, dim=1).cpu().numpy()[0]
            pred_id = int(np.argmax(probs))
            conf = float(probs[pred_id])

        class_name = self.class_names.get(pred_id, f"Class_{pred_id}")
        is_stressed = pred_id in STRESSED_CLASSES

        # Determine agricultural risk level
        if is_stressed:
            risk_level = "high" if conf > 0.75 else "medium"
        else:
            risk_level = "low"

        return {
            "class_id": pred_id,
            "class_name": class_name,
            "confidence": round(conf, 4),
            "probabilities": [round(float(p), 4) for p in probs],
            "risk_level": risk_level,
            "is_stressed": is_stressed,
        }

    def predict_cube_tiles(
        self,
        cube: np.ndarray,
        stride: int = 11,
        batch_size: int = 64
    ) -> Dict[str, Any]:
        """
        Performs dense sliding-window tiled inference across a full cube (H, W, B).
        Returns prediction map and agricultural health summary.
        """
        h, w, b = cube.shape
        hp = self.patch_size // 2

        coords = []
        patches = []

        for r in range(hp, h - hp, stride):
            for c in range(hp, w - hp, stride):
                patch = cube[r - hp : r + hp + 1, c - hp : c + hp + 1, :]
                patch = np.transpose(patch, (2, 0, 1))  # (bands, H, W)
                patches.append(patch)
                coords.append((r, c))

        if not patches:
            return {"summary": {"total_pixels": 0, "risk_percentage": 0.0}, "predictions": []}

        # Process in batches
        all_preds = []
        total_samples = len(patches)

        for i in range(0, total_samples, batch_size):
            batch_patches = np.stack(patches[i : i + batch_size], axis=0)
            batch_tensor = torch.from_numpy(batch_patches).float().unsqueeze(1).to(self.device)

            with torch.no_grad():
                logits = self.model(batch_tensor)
                probs = F.softmax(logits, dim=1).cpu().numpy()
                pred_ids = np.argmax(probs, axis=1)

            for j, pred_id in enumerate(pred_ids):
                row, col = coords[i + j]
                conf = float(probs[j, pred_id])
                pred_id = int(pred_id)
                class_name = self.class_names.get(pred_id, f"Class_{pred_id}")
                is_str = pred_id in STRESSED_CLASSES
                risk_lvl = "high" if (is_str and conf > 0.75) else ("medium" if is_str else "low")

                all_preds.append({
                    "tile_id": f"tile_{row}_{col}",
                    "row": row,
                    "col": col,
                    "class": "stressed" if is_str else "healthy",
                    "class_name": class_name,
                    "confidence": round(conf, 4),
                    "risk_level": risk_lvl,
                })

        summary = self.calculate_summary(all_preds)
        return {
            "model_name": self.model_name,
            "status": "completed",
            "summary": summary,
            "predictions": all_preds,
        }

    @staticmethod
    def calculate_summary(predictions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculates aggregated crop risk statistics matching FastAPI schemas."""
        total = len(predictions)
        if total == 0:
            return {
                "total_pixels": 0,
                "healthy_pixels": 0,
                "stressed_pixels": 0,
                "risk_percentage": 0.0,
                "high_risk_count": 0,
                "medium_risk_count": 0,
                "low_risk_count": 0,
            }

        stressed = sum(1 for p in predictions if p.get("class") == "stressed" or p.get("is_stressed"))
        healthy = total - stressed
        risk_pct = round((stressed / total) * 100.0, 2)
        high_risk = sum(1 for p in predictions if p.get("risk_level") == "high")
        med_risk = sum(1 for p in predictions if p.get("risk_level") == "medium")
        low_risk = sum(1 for p in predictions if p.get("risk_level") == "low")

        return {
            "total_pixels": total,
            "healthy_pixels": healthy,
            "stressed_pixels": stressed,
            "risk_percentage": risk_pct,
            "high_risk_count": high_risk,
            "medium_risk_count": med_risk,
            "low_risk_count": low_risk,
        }


def load_model(
    model_path: str | Path,
    config_path: Optional[str | Path] = None,
    device: Optional[str] = None
) -> HyperspectralPredictor:
    """Convenience factory function for loading predictor in Member 3's backend."""
    return HyperspectralPredictor(
        model_path=model_path,
        config_path=config_path,
        device=device
    )
