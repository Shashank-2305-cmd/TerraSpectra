
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TerraSpectra API"
    app_version: str = "1.0.0"
    debug: bool = True
    max_upload_size_mb: int = 100
    allowed_extensions: list[str] = [".tif", ".tiff", ".h5", ".hdf5"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
