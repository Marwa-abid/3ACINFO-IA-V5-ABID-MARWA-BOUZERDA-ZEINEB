from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = f"sqlite:///{(ROOT / 'marzeitrip.db').as_posix()}"
    jwt_secret: str = ""
    jwt_hours: int = 12
    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    embeddings_provider: str = "gemini"
    embedding_model: str = "models/gemini-embedding-001"
    frontend_origins: str = "http://localhost:5173"
    storage_dir: Path = ROOT / "storage"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    unsplash_access_key: str = ""
    app_timezone: str = "Africa/Casablanca"
    travel_reminders_enabled: bool = True


settings = Settings()
