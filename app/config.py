import os


def normalize_database_url(url: str) -> str:
    # Provedores como o Render entregam "postgres://" ou "postgresql://" sem
    # driver; o SQLAlchemy usaria o psycopg2, que não está instalado
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]

    return url


def env_flag(name: str) -> bool:
    return os.getenv(name, "False").lower() == "true"


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.getenv(
        "DATABASE_URL",
        "sqlite:///arcadia.db"
    ))

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # seguranca das sessões
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = env_flag("SESSION_COOKIE_SECURE")

    # atrás de um proxy HTTPS (ex.: Render), confia em X-Forwarded-Proto/For
    TRUST_PROXY = env_flag("TRUST_PROXY")

    PERMANENT_SESSION_LIFETIME = 3600

    # seguranca adicional
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024

    # proteção CSRF
    WTF_CSRF_ENABLED = True
    WTF_CSRF_HEADERS = ["X-CSRFToken"]