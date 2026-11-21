import argparse
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Subset

from ml_model.models.hybrid_model import HybridModel
from ml_model.training.yellow_rust_dataset import YellowRustDataset


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-samples", type=int, default=20)
    args = parser.parse_args()

    torch.set_num_threads(2)

    root = Path(__file__).resolve().parents[2]
    archive = (
        root / "data" / "raw" / "yellow_rust"
        / "beyond-visible-spectrum-ai-for-agriculture-2025.zip"
    )
    checkpoint_path = (
        root / "ml_model" / "artifacts" / "yellow_rust"
        / "hybrid_yellow_rust.pth"
    )

    dataset = YellowRustDataset(archive, split="train")

    indices = np.arange(len(dataset))
    _, val_indices = train_test_split(
        indices, test_size=0.2, random_state=42
    )

    if args.max_samples > 0:
        selected = min(args.max_samples, len(indices))
        val_count = max(1, selected - int(selected * 0.8))
        val_indices = val_indices[:val_count]

    loader = DataLoader(
        Subset(dataset, val_indices),
        batch_size=1,
        shuffle=False,
        num_workers=0
    )

    model = HybridModel()
    checkpoint = torch.load(
        checkpoint_path, map_location="cpu", weights_only=True
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    actual = []
    predicted = []

    try:
        with torch.no_grad():
            for inputs, labels in loader:
                outputs = model(inputs)
                actual.append(labels.item())
                predicted.append(outputs.item())
    finally:
        dataset.close()

    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    r2 = r2_score(actual, predicted) if len(actual) > 1 else float("nan")

    print("Evaluation samples:", len(actual))
    print(f"MAE: {mae:.4f}")
    print(f"RMSE: {rmse:.4f}")
    print(f"R2: {r2:.4f}")


if __name__ == "__main__":
    main()
