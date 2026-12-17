
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Add backend directory to Python import path
BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

import main
from routes import upload as upload_route
from routes import predictions as prediction_route
from services import file_registry


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Use temporary folders and database for isolated tests
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()

    db_path = tmp_path / "test_metadata.db"

    monkeypatch.setattr(upload_route, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(file_registry, "DB_PATH", db_path)

    file_registry.initialize_database()

    with TestClient(main.app) as test_client:
        yield test_client


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_successful_tiff_upload(client):
    response = client.post(
        "/api/v1/upload",
        files={
            "file": (
                "sample.tiff",
                b"test hyperspectral image",
                "image/tiff",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["filename"] == "sample.tiff"
    assert data["file_type"] == ".tiff"
    assert data["status"] == "uploaded"
    assert "file_id" in data

    # Confirm metadata was stored
    metadata = client.get(
        f"/api/v1/files/{data['file_id']}"
    )

    assert metadata.status_code == 200
    assert metadata.json()["file"]["original_filename"] == "sample.tiff"


def test_unsupported_file_format(client):
    response = client.post(
        "/api/v1/upload",
        files={
            "file": (
                "sample.txt",
                b"invalid file",
                "text/plain",
            )
        },
    )

    assert response.status_code == 400


def test_nonexistent_file_metadata(client):
    response = client.get(
        "/api/v1/files/nonexistent-file-id"
    )

    assert response.status_code == 404


def test_upload_size_limit(client, monkeypatch):
    monkeypatch.setattr(
        upload_route.settings,
        "max_upload_size_mb",
        0,
    )

    response = client.post(
        "/api/v1/upload",
        files={
            "file": (
                "large.tiff",
                b"test data",
                "image/tiff",
            )
        },
    )

    assert response.status_code == 413
def test_oversized_upload_leaves_no_partial_file(client, monkeypatch):
    monkeypatch.setattr(
        upload_route.settings,
        "max_upload_size_mb",
        0,
    )

    response = client.post(
        "/api/v1/upload",
        files={
            "file": (
                "large.tiff",
                b"test data",
                "image/tiff",
            )
        },
    )

    assert response.status_code == 413
    assert list(upload_route.UPLOAD_DIR.iterdir()) == []

from routes import predictions as prediction_route


def test_prediction_nonexistent_file_returns_404(client):
    response = client.post(
        "/api/v1/predict/nonexistent-file-id"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Uploaded file not found."


def test_prediction_returns_503_when_checkpoint_missing(
    client, tmp_path, monkeypatch
):
    monkeypatch.setattr(
        prediction_route,
        "UPLOAD_DIR",
        upload_route.UPLOAD_DIR,
    )
    monkeypatch.setattr(
        prediction_route,
        "CHECKPOINT_PATH",
        tmp_path / "missing_model.pth",
    )

    upload_response = client.post(
        "/api/v1/upload",
        files={
            "file": (
                "sample.tiff",
                b"test hyperspectral image",
                "image/tiff",
            )
        },
    )

    assert upload_response.status_code == 201
    file_id = upload_response.json()["file_id"]

    response = client.post(
        f"/api/v1/predict/{file_id}"
    )

    assert response.status_code == 503
    assert response.json()["detail"]["status"] == "model_unavailable"

