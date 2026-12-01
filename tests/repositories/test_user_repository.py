import pytest

@pytest.fixture
def user_repository(app_context):
    from app.repositories.user_repository import UserRepository
    return UserRepository()