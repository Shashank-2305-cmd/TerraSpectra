
from pydantic import BaseModel


class UploadResponse(BaseModel):
    file_id: str
    filename: str
    file_type: str
    message: str
    status: str
