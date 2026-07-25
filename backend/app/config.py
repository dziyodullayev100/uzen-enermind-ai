import os
from pydantic_settings import BaseSettings


def _read_db_url_from_dotenv() -> str:
    """
    .env faylidan DATABASE_URL ni to'g'ridan-to'g'ri o'qiydi.
    OS environment o'zgaruvchilarini INKOR qiladi.
    Bu funksiya faqat production Alembic migratsiyasida ishlatiladi —
    produksiyada tasodifiy OS env injeksiyasining oldini olish uchun.
    """
    # .env fayli backend/ papkasidan bir daraja yuqorida (loyiha ildizi)
    dotenv_path = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
    dotenv_path = os.path.normpath(dotenv_path)
    if os.path.exists(dotenv_path):
        with open(dotenv_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("#") or "=" not in line:
                    continue
                key, _, val = line.partition("=")
                if key.strip() == "DATABASE_URL":
                    return val.strip().strip('"').strip("'")
    # .env yo'q bo'lsa SQLite default
    return "sqlite:///./uzen.db"


class Settings(BaseSettings):
    PROJECT_NAME: str = "EnerMind AI (UzEn) Backend"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    # Security & JWT
    SECRET_KEY: str
    REFRESH_SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15       # Short-lived access token
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30         # Long-lived refresh token

    DATABASE_URL: str = "sqlite:///./uzen.db"
    ENVIRONMENT: str = "development"
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://uzen.uz",
        "https://www.uzen.uz"
    ]

    class Config:
        case_sensitive = True
        env_file = "../.env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()

