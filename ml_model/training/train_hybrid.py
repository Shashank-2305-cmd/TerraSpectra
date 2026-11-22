
import argparse
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Subset
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score

from ml_model.models.hybrid_model import HybridModel
from ml_model.training.yellow_rust_dataset import YellowRustDataset


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--max-samples", type=int, default=100)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="hybrid_yellow_rust_cleaned.pth"
    )
    args = parser.parse_args()

    if args.epochs < 1 or args.batch_size < 1:
        raise ValueError("Epochs and batch size must be at least 1")

    torch.set_num_threads(2)
    torch.manual_seed(42)
    np.random.seed(42)

    root = Path(__file__).resolve().parents[2]
    archive_path = (
        root / "data" / "raw" / "yellow_rust"
        / "beyond-visible-spectrum-ai-for-agriculture-2025.zip"
    )

    dataset = YellowRustDataset(archive_path, split="train")

    if len(dataset) < 2:
        raise ValueError("Not enough usable samples for training")

    indices = np.arange(len(dataset))
    train_indices, val_indices = train_test_split(
        indices,
        test_size=0.2,
        random_state=42
    )

    if args.max_samples > 0:
        selected = min(args.max_samples, len(indices))
        train_count = max(1, int(selected * 0.8))
        val_count = selected - train_count

        if val_count < 1:
            raise ValueError("Choose at least 2 samples")

        train_indices = train_indices[:train_count]
        val_indices = val_indices[:val_count]

    train_loader = DataLoader(
        Subset(dataset, train_indices),
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=0
    )

    val_loader = DataLoader(
        Subset(dataset, val_indices),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0
    )

    model = HybridModel()
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=0.0001,
        weight_decay=0.01
    )
    criterion = torch.nn.MSELoss()

    best_mae = float("inf")
    artifact_dir = root / "ml_model" / "artifacts" / "yellow_rust"
    artifact_dir.mkdir(parents=True, exist_ok=True)

    checkpoint_path = artifact_dir / args.checkpoint

    print("Device: CPU")
    print("Usable dataset samples:", len(dataset))
    print("Training samples:", len(train_indices))
    print("Validation samples:", len(val_indices))
    print("Epochs:", args.epochs)
    print("Batch size:", args.batch_size)
    print("Checkpoint:", checkpoint_path)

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
                    actual.extend(batch_y.cpu().numpy().tolist())
                    predicted.extend(output.cpu().numpy().tolist())

            actual = np.array(actual)
            predicted = np.array(predicted)
            errors = predicted - actual

            mae = float(np.mean(np.abs(errors)))
            rmse = float(np.sqrt(np.mean(errors ** 2)))
            r2 = (
                float(r2_score(actual, predicted))
                if len(actual) > 1
                else float("nan")
            )
            average_loss = total_loss / len(train_loader)

            print(f"\nEpoch {epoch + 1}/{args.epochs}")
            print(f"Training MSE: {average_loss:.4f}")
            print(f"Validation MAE: {mae:.4f}")
            print(f"Validation RMSE: {rmse:.4f}")
            print(f"Validation R2: {r2:.4f}")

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
                        "validation_r2": r2,
                        "training_samples": len(train_indices),
                        "validation_samples": len(val_indices),
                        "seed": 42,
                    },
                    checkpoint_path
                )

                print("Best model checkpoint saved.")

        dataset.print_quality_summary()

    finally:
        dataset.close()

    print("\nTraining run completed.")
    print("Best validation MAE:", best_mae)
    print("Checkpoint saved at:", checkpoint_path)


if __name__ == "__main__":
    main()
