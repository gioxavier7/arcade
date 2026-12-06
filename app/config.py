import os

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///arcadia.db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # seguranca das sessões
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv(
        "SESSION_COOKIE_SECURE", "False"
    ).lower() == "true"

    PERMANENT_SESSION_LIFETIME = 3600

    # seguranca adicional
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024

    # proteção CSRF
    WTF_CSRF_ENABLED = True
    WTF_CSRF_HEADERS = ["X-CSRFToken"]