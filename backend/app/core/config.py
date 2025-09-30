from pydantic import BaseModel
from dotenv import load_dotenv
import os
from urllib.parse import quote_plus

load_dotenv()

class Settings(BaseModel):
    APP_NAME: str = os.getenv("APP_NAME", "FastAPI App")
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", 3000))
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:5173")

    # JWT secret: ưu tiên SECRET_KEY rồi ACCESS_TOKEN_SECRET rồi JWT_SECRET
    SECRET_KEY: str = (
        os.getenv("SECRET_KEY")
        or os.getenv("ACCESS_TOKEN_SECRET")
        or os.getenv("JWT_SECRET")
        or "your-secret-key"
    )
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60*24))

    # DB parts (sẽ tạo dsn asyncpg)
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: int = int(os.getenv("DB_PORT", 5432))
    DB_NAME: str = os.getenv("DB_NAME", "postgres")
    DB_USER: str = os.getenv("DB_USER", "postgres")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")

    @property
    def POSTGRES_DSN(self) -> str:
        pwd = quote_plus(self.DB_PASSWORD or "")
        return f"postgresql://{self.DB_USER}:{pwd}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    # Static uploads (dùng lại uploads của Node)
    UPLOADS_DIR: str = os.getenv("UPLOADS_DIR", "../backend/uploads")

    # MoMo (đã map từ .env Node)
    MOMO_PARTNER_CODE: str = os.getenv("MOMO_PARTNER_CODE", "")
    MOMO_ACCESS_KEY: str = os.getenv("MOMO_ACCESS_KEY", "")
    MOMO_SECRET_KEY: str = os.getenv("MOMO_SECRET_KEY", "")
    MOMO_ENDPOINT: str = os.getenv("MOMO_ENDPOINT", os.getenv("MOMO_CREATE_URL", ""))
    MOMO_REDIRECT_URL: str = os.getenv("MOMO_REDIRECT_URL", "")
    MOMO_IPN_URL: str = os.getenv("MOMO_IPN_URL", "")

settings = Settings()
