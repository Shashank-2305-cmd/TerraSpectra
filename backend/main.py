from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from routes.upload import router as upload_router
from routes.files import router as files_router
from routes.predictions import router as predictions_router

app = FastAPI(
    title=settings.app_name,
    description="Hyperspectral Crop Disease Forecasting API",
    version=settings.app_version,
    debug=settings.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
    allow_credentials=False,
)

app.include_router(upload_router, prefix="/api/v1", tags=["File Upload"])
app.include_router(files_router, prefix="/api/v1/files", tags=["File Management"])
app.include_router(predictions_router, prefix="/api/v1", tags=["ML Predictions"])


@app.get("/")
def root():
    return {
        "message": "Welcome to TerraSpectra API",
        "project": "Hyperspectral Crop Disease Forecasting",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
    }
