
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from config import settings
from schemas.upload_schema import UploadResponse
from services.file_registry import save_file_metadata

router = APIRouter()

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_hyperspectral_file(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in settings.allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {settings.allowed_extensions}",
        )

    file_id = str(uuid4())
    safe_filename = f"{file_id}{extension}"
    file_path = UPLOAD_DIR / safe_filename

    max_size = settings.max_upload_size_mb * 1024 * 1024
    total_size = 0

    try:
        with file_path.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)

                if total_size > max_size:
                    raise HTTPException(
                        status_code=413,
                        detail="File exceeds the maximum upload size.",
                    )

                output.write(chunk)

        # Save file metadata to SQLite database
        save_file_metadata(
            file_id=file_id,
            original_filename=file.filename,
            stored_filename=safe_filename,
            file_type=extension,
            size_bytes=total_size,
        )

    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise

    except Exception:
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Could not save uploaded file or metadata.",
        )

    finally:
        await file.close()

    return UploadResponse(
        file_id=file_id,
        filename=file.filename,
        file_type=extension,
        message="Hyperspectral file uploaded successfully.",
        status="uploaded",
    )
