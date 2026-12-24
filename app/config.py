import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Укажите DATABASE_URL в .env по образцу .env.example.")
    return url
def jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET", "")
    if len(secret.encode("utf-8")) < 32 or secret == "REPLACE_WITH_RANDOM_SECRET":
        raise RuntimeError("Укажите сгенерированный JWT_SECRET в .env по образцу .env.example.")
    return secret


def cors_origins() -> list[str]:
    value = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return [origin.strip() for origin in value.split(",") if origin.strip() and origin.strip() != "*"]
