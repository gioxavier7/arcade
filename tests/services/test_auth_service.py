import pytest

from app.services.auth_service import AuthService
from app.repositories.user_repository import UserRepository

from app.domain.exceptions.domain_exceptions import (
    ValidationError,
    DuplicateError,
    NotFoundError,
    AuthenticationError,
)


@pytest.fixture
def auth_service(app_context):
    return AuthService(UserRepository())


def test_register_user(auth_service):
    user = auth_service.register(
        "Gi",
        "gi@email.com",
        "senha12345",
    )

    assert user.name == "Gi"
    assert user.email == "gi@email.com"
    assert user.is_active is True
    assert user.password_hash != "senha12345"


def test_register_duplicate_email(auth_service):
    auth_service.register("Gi", "gi@email.com", "senha12345")

    with pytest.raises(DuplicateError):
        auth_service.register("Outra", "gi@email.com", "senha12345")


def test_register_short_password(auth_service):
    with pytest.raises(ValidationError):
        auth_service.register("Gi", "gi@email.com", "123")


def test_authenticate_user(auth_service):
    registered = auth_service.register(
        "Gi", "gi@email.com", "senha12345"
    )

    user = auth_service.authenticate("gi@email.com", "senha12345")

    assert user.id == registered.id


def test_authenticate_wrong_password(auth_service):
    auth_service.register("Gi", "gi@email.com", "senha12345")

    with pytest.raises(AuthenticationError):
        auth_service.authenticate("gi@email.com", "senhaerrada")


def test_authenticate_nonexistent_email(auth_service):
    with pytest.raises(AuthenticationError):
        auth_service.authenticate("naoexiste@email.com", "senha12345")


def test_authenticate_deactivated_user(auth_service):
    user = auth_service.register("Gi", "gi@email.com", "senha12345")
    auth_service.deactivate_account(user.id)

    with pytest.raises(AuthenticationError):
        auth_service.authenticate("gi@email.com", "senha12345")


def test_get_user(auth_service):
    registered = auth_service.register(
        "Gi", "gi@email.com", "senha12345"
    )

    user = auth_service.get_user(registered.id)

    assert user.id == registered.id


def test_get_nonexistent_user(auth_service):
    with pytest.raises(NotFoundError):
        auth_service.get_user(999)


def test_change_password(auth_service):
    user = auth_service.register(
        "Gi", "gi@email.com", "senha12345"
    )

    auth_service.change_password(
        user.id,
        "senha12345",
        "novasenha123",
    )

    authenticated = auth_service.authenticate(
        "gi@email.com",
        "novasenha123",
    )

    assert authenticated.id == user.id


def test_change_password_with_wrong_current_password(auth_service):
    user = auth_service.register(
        "Gi", "gi@email.com", "senha12345"
    )

    with pytest.raises(AuthenticationError):
        auth_service.change_password(
            user.id,
            "senhaerrada",
            "novasenha123",
        )


def test_change_password_with_short_new_password(auth_service):
    user = auth_service.register(
        "Gi", "gi@email.com", "senha12345"
    )

    with pytest.raises(ValidationError):
        auth_service.change_password(
            user.id,
            "senha12345",
            "123",
        )


def test_deactivate_account(auth_service):
    user = auth_service.register(
        "Gi", "gi@email.com", "senha12345"
    )

    auth_service.deactivate_account(user.id)

    deactivated = auth_service.get_user(user.id)

    assert deactivated.is_active is False
