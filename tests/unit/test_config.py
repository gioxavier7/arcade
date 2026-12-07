import pytest
from werkzeug.middleware.proxy_fix import ProxyFix

from app import create_app
from app.config import normalize_database_url


@pytest.mark.parametrize("url, expected", [
    # Formatos entregues por provedores como o Render
    ("postgres://u:p@host:5432/db", "postgresql+psycopg://u:p@host:5432/db"),
    ("postgresql://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
    # Já com driver, ou outros bancos: inalterados
    ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
    ("sqlite:///arcadia.db", "sqlite:///arcadia.db"),
    ("sqlite://", "sqlite://"),
])
def test_normalize_database_url(url, expected):
    assert normalize_database_url(url) == expected


def make_app(**config):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        **config,
    })


def test_proxy_fix_disabled_by_default():
    assert not isinstance(make_app().wsgi_app, ProxyFix)


def test_proxy_fix_enabled_by_config():
    assert isinstance(make_app(TRUST_PROXY=True).wsgi_app, ProxyFix)


def test_https_scheme_from_proxy_is_trusted_when_enabled():
    app = make_app(TRUST_PROXY=True)

    @app.route("/_scheme")
    def scheme():
        from flask import request
        return request.scheme

    response = app.test_client().get(
        "/_scheme",
        headers={"X-Forwarded-Proto": "https"},
    )

    assert response.get_data(as_text=True) == "https"
