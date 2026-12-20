
from pathlib import Path
from functools import lru_cache
import sys

import numpy as np
import tifffile
from fastapi import APIRouter, HTTPException
from schemas.prediction_schema import PredictionResponse

from services.file_registry import get_file_metadata

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
CHECKPOINT_PATH = (
    PROJECT_ROOT
    / "ml_model"
    / "artifacts"
    / "yellow_rust"
    / "hybrid_yellow_rust_full.pth"
)

# Make the project ML package available to the backend.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml_model.inference.predict_severity import load_model, predict_severity

router = APIRouter()


@lru_cache(maxsize=1)
def get_cached_model():
    return load_model(CHECKPOINT_PATH)


def read_tiff(file_path):
    try:
        data = np.asarray(tifffile.imread(file_path))
    except Exception as exc:
        raise ValueError("Could not read the TIFF file.") from exc

    if data.shape == (128, 128, 125):
        return data

    if data.shape == (125, 128, 128):
        return np.transpose(data, (1, 2, 0))

    raise ValueError(
        f"Expected TIFF dimensions (128, 128, 125) "
        f"or (125, 128, 128), received {data.shape}."
    )


@router.post("/predict/{file_id}", response_model=PredictionResponse)
def predict_file(file_id: str):
    metadata = get_file_metadata(file_id)

    if metadata is None:
        raise HTTPException(status_code=404, detail="Uploaded file not found.")

    file_path = UPLOAD_DIR / metadata["stored_filename"]

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Uploaded file is missing from storage.",
        )

    if metadata["file_type"].lower() not in (".tif", ".tiff"):
        raise HTTPException(
            status_code=415,
            detail="Currently, prediction supports TIFF files only.",
        )

    if not CHECKPOINT_PATH.is_file():
        raise HTTPException(
            status_code=503,
            detail={"status": "model_unavailable", "message": "Yellow Rust model checkpoint is unavailable."},
        )

    try:
        sample = read_tiff(file_path)
        model = get_cached_model()
        result = predict_severity(sample, model=model)

        return {
            "file_id": file_id,
            "disease_name": "Yellow Rust",
            "prediction": f"{result['predicted_severity']}% severity",
            "predicted_severity": result["predicted_severity"],
            "severity_range": "0-100",
            "confidence": None,
            "message": "Yellow Rust severity prediction completed.",
        }

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Prediction failed due to an internal server error.",
        )
