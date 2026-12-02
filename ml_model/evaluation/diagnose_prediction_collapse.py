import glob
import os
import torch
from torch.utils.data import DataLoader

from ml_model.models.hybrid_model import HybridModel
from ml_model.training.yellow_rust_dataset import YellowRustDataset


def main():
    folder = "ml_model/artifacts/yellow_rust"
    archive = (
        "data/raw/yellow_rust/"
        "beyond-visible-spectrum-ai-for-agriculture-2025.zip"
    )

    print("=== CHECKPOINT COMPARISON ===")

    for path in sorted(glob.glob(os.path.join(folder, "*.pth"))):
        checkpoint = torch.load(
            path, map_location="cpu", weights_only=False
        )

        print("\n", os.path.basename(path))
        for key in [
            "training_samples",
            "validation_samples",
            "validation_mae",
            "validation_rmse",
            "validation_r2",
        ]:
            if key in checkpoint:
                print(f"{key}: {checkpoint[key]}")

    print("\n=== PREDICTION DISTRIBUTION ===")

    torch.manual_seed(42)

    dataset = YellowRustDataset(archive, split="train")
    loader = DataLoader(dataset, batch_size=100, shuffle=True)

    images, labels = next(iter(loader))

    checkpoint_path = os.path.join(
        folder, "hybrid_yellow_rust_full.pth"
    )

    checkpoint = torch.load(
        checkpoint_path, map_location="cpu", weights_only=False
    )

    model = HybridModel()
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    with torch.no_grad():
        predictions = model(images).view(-1)

    print("Samples:", len(labels))
    print("Prediction min:", round(predictions.min().item(), 4))
    print("Prediction max:", round(predictions.max().item(), 4))
    print("Prediction mean:", round(predictions.mean().item(), 4))
    print("Prediction std:", round(predictions.std().item(), 4))
    print("Actual label std:", round(labels.std().item(), 4))

    correlation = torch.corrcoef(
        torch.stack([predictions, labels.view(-1)])
    )[0, 1]

    print("Prediction-label correlation:", round(correlation.item(), 4))


if __name__ == "__main__":
    main()
