import numpy as np
import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import HTTPException
import routes.predictions as predictions


def test_missing_file(monkeypatch):
    monkeypatch.setattr(predictions, "get_file_metadata", lambda file_id: None)

    with pytest.raises(HTTPException) as error:
        predictions.predict_file("unknown")

    assert error.value.status_code == 404


def test_unsupported_file(tmp_path, monkeypatch):
    sample = tmp_path / "sample.h5"
    sample.touch()

    monkeypatch.setattr(
        predictions, "get_file_metadata",
        lambda file_id: {
            "stored_filename": "sample.h5",
            "file_type": ".h5"
        }
    )
    monkeypatch.setattr(predictions, "UPLOAD_DIR", tmp_path)

    with pytest.raises(HTTPException) as error:
        predictions.predict_file("test123")

    assert error.value.status_code == 415


def test_invalid_tiff(tmp_path, monkeypatch):
    sample = tmp_path / "sample.tif"
    sample.touch()
    checkpoint = tmp_path / "model.pth"
    checkpoint.touch()

    monkeypatch.setattr(
        predictions, "get_file_metadata",
        lambda file_id: {
            "stored_filename": "sample.tif",
            "file_type": ".tif"
        }
    )
    monkeypatch.setattr(predictions, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(predictions, "CHECKPOINT_PATH", checkpoint)
    monkeypatch.setattr(
        predictions, "read_tiff",
        lambda path: (_ for _ in ()).throw(ValueError("Invalid TIFF dimensions"))
    )

    with pytest.raises(HTTPException) as error:
        predictions.predict_file("test123")

    assert error.value.status_code == 422


def test_successful_prediction(tmp_path, monkeypatch):
    sample = tmp_path / "sample.tif"
    sample.touch()
    checkpoint = tmp_path / "model.pth"
    checkpoint.touch()

    monkeypatch.setattr(
        predictions, "get_file_metadata",
        lambda file_id: {
            "stored_filename": "sample.tif",
            "file_type": ".tif"
        }
    )
    monkeypatch.setattr(predictions, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(predictions, "CHECKPOINT_PATH", checkpoint)
    monkeypatch.setattr(
        predictions, "read_tiff",
        lambda path: np.ones((128, 128, 125), dtype=np.float32)
    )
    monkeypatch.setattr(predictions, "get_cached_model", lambda: object())
    monkeypatch.setattr(
        predictions, "predict_severity",
        lambda sample, model: {"predicted_severity": 47.2}
    )

    result = predictions.predict_file("test123")

    assert result["file_id"] == "test123"
    assert result["disease_name"] == "Yellow Rust"
    assert result["predicted_severity"] == 47.2
