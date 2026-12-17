from pathlib import Path

from fastapi import APIRouter, HTTPException

from services.file_registry import get_file_metadata

router = APIRouter()

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHECKPOINT_PATH = (
    PROJECT_ROOT
    / "ml_model"
    / "artifacts"
    / "yellow_rust"
    / "hybrid_yellow_rust_full.pth"
)


@router.post("/predict/{file_id}")
def predict_file(file_id: str):
    metadata = get_file_metadata(file_id)

    if metadata is None:
        raise HTTPException(
            status_code=404,
            detail="Uploaded file not found.",
        )

    file_path = UPLOAD_DIR / metadata["stored_filename"]

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Uploaded file is missing from storage.",
        )

    if not CHECKPOINT_PATH.is_file():
        raise HTTPException(
            status_code=503,
            detail={
                "status": "model_unavailable",
                "message": "Yellow Rust model checkpoint is not available.",
            },
        )

    raise HTTPException(
        status_code=501,
        detail="Model inference integration is not yet enabled.",
    )
