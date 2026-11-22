"""
TerraSpectra AI/ML - Model Evaluation Engine
Member 2: AI/ML Engineer

Performs rigorous statistical evaluation on independent hyperspectral test data.
Computes:
- Overall Accuracy (OA)
- Average Accuracy (AA)
- Cohen's Kappa Coefficient (kappa)
- Per-class Precision, Recall, and F1-score
- Confusion Matrix
- Structured evaluation reports saved to JSON and Markdown
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, Any, Optional
import numpy as np
import torch
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report, confusion_matrix, cohen_kappa_score, accuracy_score

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml_model.inference.inference import HyperspectralPredictor, DEFAULT_CLASS_NAMES
from data_pipeline.datasets.hyperspectral_dataset import HyperspectralDataset


class Evaluator:
    """Evaluates hyperspectral models on test partitions."""

    def __init__(
        self,
        model_path: str | Path,
        config_path: Optional[str | Path] = None,
        model_name: str = "hybrid",
        in_bands: int = 30,
        patch_size: int = 11,
        num_classes: int = 16,
        reports_dir: str = "reports/model_evaluation"
    ):
        self.predictor = HyperspectralPredictor(
            model_path=model_path,
            config_path=config_path,
            model_name=model_name,
            in_bands=in_bands,
            patch_size=patch_size,
            num_classes=num_classes
        )
        self.reports_dir = Path(reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.class_names = self.predictor.class_names

    def evaluate(
        self,
        test_loader: DataLoader,
        max_batches: Optional[int] = None
    ) -> Dict[str, Any]:
        """Runs test evaluation and generates performance metrics."""
        y_true = []
        y_pred = []

        self.predictor.model.eval()
        device = self.predictor.device

        with torch.no_grad():
            for idx, (data, targets) in enumerate(test_loader):
                if max_batches and idx >= max_batches:
                    break
                data = data.to(device)
                outputs = self.predictor.model(data)
                preds = outputs.argmax(dim=1).cpu().numpy()
                y_true.extend(targets.numpy().tolist())
                y_pred.extend(preds.tolist())

        y_true = np.array(y_true)
        y_pred = np.array(y_pred)

        # 1. Overall Accuracy
        oa = float(accuracy_score(y_true, y_pred) * 100.0)

        # 2. Confusion Matrix & Average Accuracy (AA)
        cm = confusion_matrix(y_true, y_pred, labels=list(range(self.predictor.num_classes)))
        per_class_acc = []
        for i in range(self.predictor.num_classes):
            row_sum = cm[i].sum()
            if row_sum > 0:
                acc = cm[i, i] / row_sum
                per_class_acc.append(float(acc))
            else:
                per_class_acc.append(0.0)

        aa = float(np.mean(per_class_acc) * 100.0)

        # 3. Cohen's Kappa Coefficient
        kappa = float(cohen_kappa_score(y_true, y_pred))

        # 4. Classification report
        target_names = [self.class_names.get(i, f"Class_{i}") for i in range(self.predictor.num_classes)]
        cls_rep = classification_report(
            y_true,
            y_pred,
            labels=list(range(self.predictor.num_classes)),
            target_names=target_names,
            output_dict=True,
            zero_division=0
        )

        results = {
            "model_name": self.predictor.model_name,
            "overall_accuracy_percent": round(oa, 2),
            "average_accuracy_percent": round(aa, 2),
            "cohen_kappa": round(kappa, 4),
            "total_test_samples": len(y_true),
            "per_class_accuracy": {target_names[i]: round(acc * 100.0, 2) for i, acc in enumerate(per_class_acc)},
            "detailed_classification_report": cls_rep,
            "confusion_matrix": cm.tolist(),
        }

        self.save_reports(results)
        return results

    def save_reports(self, results: Dict[str, Any]) -> None:
        """Saves JSON and Markdown formatted evaluation reports."""
        # 1. Save JSON
        json_path = self.reports_dir / "evaluation_metrics.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=4)

        # 2. Save Markdown
        md_path = self.reports_dir / "evaluation_report.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write("# TerraSpectra AI/ML – Model Evaluation Report\n\n")
            f.write(f"**Model Architecture:** {results['model_name'].upper()}\n")
            f.write(f"**Total Test Samples Evaluated:** {results['total_test_samples']:,}\n\n")
            f.write("## 1. Summary Metrics\n\n")
            f.write("| Metric | Value |\n")
            f.write("|---|---:|\n")
            f.write(f"| **Overall Accuracy (OA)** | **{results['overall_accuracy_percent']}%** |\n")
            f.write(f"| **Average Accuracy (AA)** | **{results['average_accuracy_percent']}%** |\n")
            f.write(f"| **Cohen's Kappa (κ)** | **{results['cohen_kappa']}** |\n\n")
            f.write("## 2. Per-Class Accuracy\n\n")
            f.write("| Class ID | Class Name | Accuracy (%) |\n")
            f.write("|:---:|:---|---:|\n")
            for idx, (name, acc) in enumerate(results["per_class_accuracy"].items()):
                f.write(f"| {idx} | {name} | {acc}% |\n")

        print(f"Reports saved to:\n  - {json_path}\n  - {md_path}")


def run_evaluation(
    model_path: str = "artifacts/models/best_model.pth",
    config_path: str = "artifacts/models/model_config.json",
    cube_path: str = "data/processed/pca/pca_30.npy",
    indices_path: str = "data/processed/patches/patch_indices.npz",
    batch_size: int = 64,
    max_batches: Optional[int] = None
):
    print("Loading test dataset...")
    test_dataset = HyperspectralDataset(cube_path, indices_path, split="test")
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)

    evaluator = Evaluator(
        model_path=model_path,
        config_path=config_path,
        in_bands=30,
        patch_size=11,
        num_classes=16
    )

    print("\nRunning test evaluation...")
    metrics = evaluator.evaluate(test_loader, max_batches=max_batches)
    print("\n" + "=" * 50)
    print(f"Overall Accuracy (OA): {metrics['overall_accuracy_percent']}%")
    print(f"Average Accuracy (AA): {metrics['average_accuracy_percent']}%")
    print(f"Cohen's Kappa (κ):     {metrics['cohen_kappa']}")
    print("=" * 50)


if __name__ == "__main__":
    run_evaluation()
