"""
TerraSpectra AI/ML Models Package
Exports:
- Hyperspectral3DCNN
- HyperspectralViT
- Hybrid3DCNNViT
- get_model() factory
"""

from typing import Any
import torch.nn as nn

from ml_model.models.cnn3d import Hyperspectral3DCNN
from ml_model.models.vit import HyperspectralViT
from ml_model.models.hybrid_model import Hybrid3DCNNViT


def get_model(
    model_name: str,
    in_bands: int = 30,
    patch_size: int = 11,
    num_classes: int = 16,
    **kwargs: Any
) -> nn.Module:
    """
    Factory function to instantiate models by name.
    Supported names: '3dcnn', 'vit', 'hybrid'
    """
    name = model_name.lower().replace("-", "").replace("_", "")

    if name in {"3dcnn", "cnn3d", "cnn"}:
        return Hyperspectral3DCNN(
            in_bands=in_bands,
            patch_size=patch_size,
            num_classes=num_classes,
            dropout=kwargs.get("dropout", 0.3)
        )
    elif name in {"vit", "transformer"}:
        return HyperspectralViT(
            in_bands=in_bands,
            patch_size=patch_size,
            num_classes=num_classes,
            embed_dim=kwargs.get("embed_dim", 64),
            depth=kwargs.get("depth", 3),
            num_heads=kwargs.get("num_heads", 4),
            dropout=kwargs.get("dropout", 0.1)
        )
    elif name in {"hybrid", "hybridmodel", "hybrid3dcnnvit"}:
        return Hybrid3DCNNViT(
            in_bands=in_bands,
            patch_size=patch_size,
            num_classes=num_classes,
            cnn_channels=kwargs.get("cnn_channels", 16),
            embed_dim=kwargs.get("embed_dim", 64),
            transformer_depth=kwargs.get("transformer_depth", 3),
            num_heads=kwargs.get("num_heads", 4),
            dropout=kwargs.get("dropout", 0.2)
        )
    else:
        raise ValueError(
            f"Unknown model name '{model_name}'. Choose from: '3dcnn', 'vit', 'hybrid'."
        )


__all__ = [
    "Hyperspectral3DCNN",
    "HyperspectralViT",
    "Hybrid3DCNNViT",
    "get_model",
]
