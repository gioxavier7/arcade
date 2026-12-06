import pytest

from app import create_app
from app.persistence.database import db

@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False
    })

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