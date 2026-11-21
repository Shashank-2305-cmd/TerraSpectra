from pathlib import Path

import numpy as np
import torch

from ml_model.models.hybrid_model import HybridModel


def predict_severity(sample, checkpoint_path=None):
    root = Path(__file__).resolve().parents[2]

    if checkpoint_path is None:
        checkpoint_path = (
            root / "ml_model" / "artifacts" / "yellow_rust"
            / "hybrid_yellow_rust.pth"
        )

    if isinstance(sample, (str, Path)):
        array = np.load(sample)
    else:
        array = np.asarray(sample)

    if array.shape != (128, 128, 125):
        raise ValueError(
            f"Expected sample shape (128, 128, 125), got {array.shape}"
        )

    array = array.astype(np.float32) / 10000.0
    array = np.transpose(array, (2, 0, 1))

    tensor = torch.from_numpy(array).unsqueeze(0).unsqueeze(0)

    model = HybridModel()
    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    with torch.no_grad():
        prediction = model(tensor).item()

    return {
        "predicted_severity": round(prediction, 2),
        "severity_range": "0-100"
    }
