import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()

senha = quote_plus(os.getenv("DB_PASSWORD", ""))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{os.getenv('DB_USER')}:{senha}"
        f"@{os.getenv('DB_HOST')}/{os.getenv('DB_NAME')}?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"isolation_level": "READ COMMITTED"}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SEGURO", "0") == "1"
    BARBEARIA_WHATSAPP = os.getenv("BARBEARIA_WHATSAPP", "49999387556")