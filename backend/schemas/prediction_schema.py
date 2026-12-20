from pydantic import BaseModel, Field
from typing import Optional


class PredictionResponse(BaseModel):
    file_id: str
    prediction: str
    confidence: Optional[float] = Field(default=None, ge=0, le=1)
    disease_name: Optional[str] = None
    severity: Optional[str] = None
    predicted_severity: Optional[float] = None
    severity_range: Optional[str] = None
    message: str
