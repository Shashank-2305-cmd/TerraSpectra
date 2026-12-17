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

<<<<<<< HEAD
# Allow requests from the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(
    upload_router,
    prefix="/api/v1",
    tags=["File Upload"],
)

app.include_router(
    files_router,
    prefix="/api/v1/files",
    tags=["File Management"],
=======
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
    allow_credentials=False,
>>>>>>> origin/main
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
