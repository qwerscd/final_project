import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

LOCAL_FRONTEND_ORIGINS = (
    "http://localhost:5173",
    "http://localhost:5174",
)


def get_frontend_origins():
    configured = os.getenv("FRONTEND_ORIGINS") or os.getenv("FRONTEND_ORIGIN")
    if not configured:
        return list(LOCAL_FRONTEND_ORIGINS)

    origins = [origin.strip() for origin in configured.split(",") if origin.strip()]
    if any(origin in LOCAL_FRONTEND_ORIGINS for origin in origins):
        origins.extend(LOCAL_FRONTEND_ORIGINS)
    return list(dict.fromkeys(origins))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-secret-change-me")
    DEBUG = os.getenv("FLASK_ENV", "development") == "development"
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_NAME = os.getenv("DB_NAME", "study_system")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "12345678")
    TOKEN_EXPIRES_HOURS = int(os.getenv("TOKEN_EXPIRES_HOURS", "12"))
    TOKEN_LIFETIME = timedelta(hours=TOKEN_EXPIRES_HOURS)
    FRONTEND_ORIGINS = get_frontend_origins()
    PORT = int(os.getenv("PORT", "5001"))
    AVATAR_UPLOAD_FOLDER = str(
        Path(__file__).resolve().parents[1] / "uploads" / "avatars"
    )
    AVATAR_MAX_FILE_SIZE = 5 * 1024 * 1024
    MAX_CONTENT_LENGTH = AVATAR_MAX_FILE_SIZE + 64 * 1024
