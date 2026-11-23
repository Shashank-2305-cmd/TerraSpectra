
from pathlib import Path

import numpy as np
import torch

from ml_model.models.hybrid_model import HybridModel
from ml_model.training.yellow_rust_dataset import YellowRustDataset


def get_default_checkpoint():
    root = Path(__file__).resolve().parents[2]
    return (
        root / "ml_model" / "artifacts" / "yellow_rust"
        / "hybrid_yellow_rust_full.pth"
    )


def load_model(checkpoint_path=None):
    if checkpoint_path is None:
        checkpoint_path = get_default_checkpoint()

    model = HybridModel()

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True
    )

    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    return model


def predict_severity(sample, checkpoint_path=None, model=None):
    if isinstance(sample, (str, Path)):
        array = np.load(sample, allow_pickle=False)
    else:
        array = np.asarray(sample)

    if array.shape != (128, 128, 125):
        raise ValueError(
            f"Expected sample shape (128, 128, 125), got {array.shape}"
        )

    if not np.isfinite(array).all():
        raise ValueError("Sample contains invalid numerical values")

    if np.all(array == 0):
        raise ValueError("Cannot predict an all-zero sample")

    array = array.astype(np.float32) / 10000.0
    array = np.transpose(array, (2, 0, 1))

    tensor = torch.from_numpy(array).unsqueeze(0).unsqueeze(0)

    if model is None:
        model = load_model(checkpoint_path)

    model.eval()

    with torch.no_grad():
        prediction = model(tensor).item()

    prediction = float(np.clip(prediction, 0, 100))

    return {
        "status": "success",
        "predicted_severity": round(prediction, 2),
        "severity_range": "0-100",
        "uncertainty": None
    }


def predict_test_dataset(
    archive_path,
    checkpoint_path=None,
    max_samples=None,
    model=None
):
    dataset = YellowRustDataset(
        archive_path=archive_path,
        split="test"
    )

    try:
        if max_samples is not None and max_samples < 0:
            raise ValueError("max_samples cannot be negative")

        if model is None:
            model = load_model(checkpoint_path)

        model.eval()

        results = []

        sample_limit = (
            len(dataset)
            if max_samples is None
            else min(max_samples, len(dataset))
        )

        for index in range(sample_limit):
            sample_id = dataset.samples.iloc[index]["id"]
            quality = dataset.quality[sample_id]

            if quality["all_zero"]:
                results.append({
                    "sample_id": sample_id,
                    "status": "unusable",
                    "reason": "All-zero sample",
                    "predicted_severity": None,
                    "uncertainty": None
                })
                continue

            if quality["error"] is not None:
                results.append({
                    "sample_id": sample_id,
                    "status": "unusable",
                    "reason": quality["error"],
                    "predicted_severity": None,
                    "uncertainty": None
                })
                continue

            if quality["shape"] != [128, 128, 125]:
                results.append({
                    "sample_id": sample_id,
                    "status": "unusable",
                    "reason": "Unexpected sample shape",
                    "predicted_severity": None,
                    "uncertainty": None
                })
                continue

            try:
                tensor, returned_id = dataset[index]

                with torch.no_grad():
                    prediction = model(tensor.unsqueeze(0)).item()

                prediction = float(np.clip(prediction, 0, 100))

                results.append({
                    "sample_id": returned_id,
                    "status": "success",
                    "reason": None,
                    "predicted_severity": round(prediction, 2),
                    "uncertainty": None
                })

            except Exception as error:
                results.append({
                    "sample_id": sample_id,
                    "status": "unusable",
                    "reason": str(error),
                    "predicted_severity": None,
                    "uncertainty": None
                })

    finally:
        dataset.close()

    predicted_count = sum(
        item["status"] == "success"
        for item in results
    )

    unusable_count = sum(
        item["status"] == "unusable"
        for item in results
    )

    print("Test inference completed")
    print("Samples processed:", len(results))
    print("Successful predictions:", predicted_count)
    print("Unusable samples:", unusable_count)

    return results
