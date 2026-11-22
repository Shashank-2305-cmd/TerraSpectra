
from pydantic import BaseModel, Field
from typing import Optional


class PredictionResponse(BaseModel):
    file_id: str
    prediction: str
    confidence: float = Field(ge=0, le=1)
    disease_name: Optional[str] = None
    severity: Optional[str] = None
    message: str
