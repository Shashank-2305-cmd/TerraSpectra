
from fastapi import APIRouter, HTTPException

from services.file_registry import get_file_metadata

router = APIRouter()


@router.get("/{file_id}")
def get_uploaded_file(file_id: str):
    metadata = get_file_metadata(file_id)

    if metadata is None:
        raise HTTPException(
            status_code=404,
            detail="File not found.",
        )

    return {
        "message": "File metadata retrieved successfully.",
        "file": metadata,
    }
