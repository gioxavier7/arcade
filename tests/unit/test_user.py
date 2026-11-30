import pytest

from app.domain.entities.user import User
from app.domain.entities.regular_user import RegularUser
from app.domain.entities.admin_user import AdminUser


def create_regular_user():
    return RegularUser(
        name="Gi",
        email="gi@email.com",
        password_hash="hash123"
    )

def create_admin_user():
    return AdminUser(
        name="Admin",
        email="admin@arcadia.com",
        password_hash="hash456"
    )

def test_user_is_abstract():
    with pytest.raises(TypeError):
        User("Gi", "gi@email.com", "hash123")

def test_create_regular_user():
    user = create_regular_user()

    assert user.name == "Gi"
    assert user.email == "gi@email.com"
    assert user.is_active is True

def test_create_admin_user():
    admin = create_admin_user()

    assert admin.name == "Admin"
    assert admin.is_active is True

def test_regular_user_permissions():
    user = create_regular_user()

    assert user.access_resource("catalog") is True
    assert user.access_resource("library") is True
    assert user.access_resource("reviews") is True
    assert user.access_resource("admin") is False

def test_admin_user_permissions():
    admin = create_admin_user()

    assert admin.access_resource("catalog") is True
    assert admin.access_resource("library") is True
    assert admin.access_resource("reviews") is True
    assert admin.access_resource("admin") is True

def test_inactive_user_cannot_access_resources():
    user = create_regular_user()

    user.deactivate()

    assert user.access_resource("library") is False