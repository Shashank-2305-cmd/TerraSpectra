
import argparse
import json
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Subset

from ml_model.models.hybrid_model import HybridModel
from ml_model.training.yellow_rust_dataset import YellowRustDataset


def calculate_metrics(actual, predicted):
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted))
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--max-samples",
        type=int,
        default=0
    )

    parser.add_argument(
        "--checkpoint",
        default="hybrid_yellow_rust_full.pth"
    )

    args = parser.parse_args()

    if args.max_samples < 0:
        raise ValueError("--max-samples cannot be negative")

    torch.set_num_threads(2)

    root = Path(__file__).resolve().parents[2]

    archive = (
        root / "data" / "raw" / "yellow_rust"
        / "beyond-visible-spectrum-ai-for-agriculture-2025.zip"
    )

    checkpoint_path = (
        root / "ml_model" / "artifacts" / "yellow_rust"
        / args.checkpoint
    )

    if not checkpoint_path.exists():
        raise FileNotFoundError(
            f"Checkpoint not found: {checkpoint_path}"
        )

    dataset = YellowRustDataset(archive, split="train")

    try:
        indices = np.arange(len(dataset))

        train_indices, val_indices = train_test_split(
            indices,
            test_size=0.2,
            random_state=42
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
            checkpoint_path,
            map_location="cpu",
            weights_only=True
        )

        model.load_state_dict(checkpoint["model_state_dict"])
        model.eval()

        actual = []
        predicted = []

        with torch.no_grad():
            for inputs, labels in loader:
                outputs = model(inputs)

                actual.append(labels.item())
                predicted.append(
                    float(np.clip(outputs.item(), 0, 100))
                )

        actual = np.array(actual)
        predicted = np.array(predicted)

        if len(actual) == 0:
            raise ValueError("No validation predictions were generated")

        model_metrics = calculate_metrics(actual, predicted)

        training_labels = (
            dataset.samples.iloc[train_indices]["label"].to_numpy(
                dtype=float
            )
        )

        baseline_prediction = float(np.mean(training_labels))

        baseline_predictions = np.full(
            len(actual),
            baseline_prediction
        )

        baseline_metrics = calculate_metrics(
            actual,
            baseline_predictions
        )

        results = {
            "dataset": "Yellow Rust severity prediction",
            "checkpoint": checkpoint_path.name,
            "validation_samples": len(actual),
            "baseline_training_mean": baseline_prediction,
            "hybrid_model": model_metrics,
            "mean_baseline": baseline_metrics,
            "comparison_with_baseline": {
                "mae_better": (
                    model_metrics["mae"] < baseline_metrics["mae"]
                ),
                "rmse_better": (
                    model_metrics["rmse"] < baseline_metrics["rmse"]
                ),
                "r2_better": (
                    model_metrics["r2"] > baseline_metrics["r2"]
                )
            }
        }

        output_path = (
            root / "ml_model" / "evaluation"
            / "yellow_rust_full_evaluation.json"
        )

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(results, file, indent=4)

        print("\nEvaluation completed")
        print("Checkpoint:", checkpoint_path.name)
        print("Validation samples:", len(actual))

        print("\nHybrid model:")
        print(f"MAE:  {model_metrics['mae']:.4f}")
        print(f"RMSE: {model_metrics['rmse']:.4f}")
        print(f"R2:   {model_metrics['r2']:.4f}")

        print("\nTraining-mean baseline:")
        print(f"MAE:  {baseline_metrics['mae']:.4f}")
        print(f"RMSE: {baseline_metrics['rmse']:.4f}")
        print(f"R2:   {baseline_metrics['r2']:.4f}")

        print("\nComparison with baseline:")
        print(
            "MAE better:",
            results["comparison_with_baseline"]["mae_better"]
        )
        print(
            "RMSE better:",
            results["comparison_with_baseline"]["rmse_better"]
        )
        print(
            "R2 better:",
            results["comparison_with_baseline"]["r2_better"]
        )

        print("\nReport saved:", output_path)

    finally:
        dataset.close()


if __name__ == "__main__":
    main()
