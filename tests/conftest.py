import os
import pytest
from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from app import create_app
from app.persistence.database import db

load_dotenv()

@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False
    })

    with application.app_context():
        db.create_all()

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def app_context(app):
    with app.app_context():
        yield

@pytest.fixture
def game_repository(app_context):
    from app.repositories.game_repository import GameRepository
    return GameRepository()

@pytest.fixture
def library_repository(app_context):
    from app.repositories.library_repository import LibraryRepository
    return LibraryRepository()

@pytest.fixture
def review_repository(app_context):
    from app.repositories.review_repository import ReviewRepository
    return ReviewRepository()

@pytest.fixture
def postgres_app():
    database_url = os.getenv("TEST_DATABASE_URL")

    if not database_url:
        pytest.skip("TEST_DATABASE_URL não configurada.")

    database_name = make_url(database_url).database

    if database_name != "arcadia_test_db":
        pytest.fail(
            "Os testes PostgreSQL só podem utilizar "
            "o banco arcadia_test_db."
        )

    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": database_url,
        "SQLALCHEMY_TRACK_MODIFICATIONS": False
    })

    with application.app_context():
        db.drop_all()
        db.create_all()

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()

@pytest.fixture
def postgres_app_context(postgres_app):
    with postgres_app.app_context():
        yield