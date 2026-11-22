import argparse
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Subset
from sklearn.model_selection import train_test_split

from ml_model.models.hybrid_model import HybridModel
from ml_model.training.yellow_rust_dataset import YellowRustDataset


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--max-samples", type=int, default=20)
    args = parser.parse_args()

    torch.set_num_threads(2)
    torch.manual_seed(42)
    np.random.seed(42)

    root = Path(__file__).resolve().parents[2]
    archive_path = (
        root / "data" / "raw" / "yellow_rust"
        / "beyond-visible-spectrum-ai-for-agriculture-2025.zip"
    )

    dataset = YellowRustDataset(archive_path, split="train")

    indices = np.arange(len(dataset))
    train_indices, val_indices = train_test_split(
        indices, test_size=0.2, random_state=42
    )

    if args.max_samples > 0:
        selected = min(args.max_samples, len(indices))
        train_count = max(1, int(selected * 0.8))
        val_count = max(1, selected - train_count)
        train_indices = train_indices[:train_count]
        val_indices = val_indices[:val_count]

    train_loader = DataLoader(
        Subset(dataset, train_indices),
        batch_size=1,
        shuffle=True,
        num_workers=0
    )

    val_loader = DataLoader(
        Subset(dataset, val_indices),
        batch_size=1,
        shuffle=False,
        num_workers=0
    )

    model = HybridModel()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0001)
    criterion = torch.nn.MSELoss()

    best_mae = float("inf")
    artifact_dir = root / "ml_model" / "artifacts" / "yellow_rust"
    artifact_dir.mkdir(parents=True, exist_ok=True)

    print("Device: CPU")
    print("Training samples:", len(train_indices))
    print("Validation samples:", len(val_indices))

    try:
        for epoch in range(args.epochs):
            model.train()
            total_loss = 0.0

            for batch_x, batch_y in train_loader:
                optimizer.zero_grad()
                predictions = model(batch_x)
                loss = criterion(predictions, batch_y)
                loss.backward()
                optimizer.step()
                total_loss += loss.item()

            model.eval()
            actual = []
            predicted = []

            with torch.no_grad():
                for batch_x, batch_y in val_loader:
                    output = model(batch_x)
                    actual.append(batch_y.item())
                    predicted.append(output.item())

            errors = np.array(predicted) - np.array(actual)
            mae = float(np.mean(np.abs(errors)))
            rmse = float(np.sqrt(np.mean(errors ** 2)))
            average_loss = total_loss / len(train_loader)

            print(f"Epoch {epoch + 1}/{args.epochs}")
            print(f"Training MSE: {average_loss:.4f}")
            print(f"Validation MAE: {mae:.4f}")
            print(f"Validation RMSE: {rmse:.4f}")

            if mae < best_mae:
                best_mae = mae
                torch.save(
                    {
                        "model_state_dict": model.state_dict(),
                        "model_name": "HybridModel",
                        "target": "yellow_rust_severity",
                        "epochs": epoch + 1,
                        "validation_mae": mae,
                        "validation_rmse": rmse,
                        "training_samples": len(train_indices),
                        "validation_samples": len(val_indices),
                    },
                    artifact_dir / "hybrid_yellow_rust.pth"
                )
                print("Best model checkpoint saved.")
        dataset.print_quality_summary()

    finally:
        dataset.close()

    print("Training run completed.")
    print("Best validation MAE:", best_mae)


if __name__ == "__main__":
    main()
