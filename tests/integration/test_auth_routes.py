import pytest
from app import create_app
from app.persistence.database import db

@pytest.fixture
def client():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret",
    })

    with app.app_context():
        db.drop_all()
        db.create_all()

        yield app.test_client()

        db.session.remove()
        db.drop_all()

def register_user(client):
    return client.post(
        "/api/auth/register",
        json={
            "name": "Gi",
            "email": "gi@email.com",
            "password": "senha12345",
        },
    )

def test_register(client):
    response = register_user(client)

    assert response.status_code == 201
    assert response.json["email"] == "gi@email.com"

def test_register_duplicate_email(client):
    register_user(client)

    response = register_user(client)

    assert response.status_code == 409

def test_register_short_password(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Gi",
            "email": "gi@email.com",
            "password": "123",
        },
    )

    assert response.status_code == 400

def test_login(client):
    register_user(client)

    response = client.post(
        "/api/auth/login",
        json={
            "email": "gi@email.com",
            "password": "senha12345",
        },
    )

    assert response.status_code == 200
    assert response.json["user"]["email"] == "gi@email.com"

def test_login_wrong_password(client):
    register_user(client)

    response = client.post(
        "/api/auth/login",
        json={
            "email": "gi@email.com",
            "password": "senhaerrada",
        },
    )

    assert response.status_code == 401

def test_login_nonexistent_user(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "inexistente@email.com",
            "password": "senha12345",
        },
    )

    assert response.status_code == 401

def test_current_user_authenticated(client):
    register_user(client)

    client.post(
        "/api/auth/login",
        json={
            "email": "gi@email.com",
            "password": "senha12345",
        },
    )

    response = client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json["name"] == "Gi"

def test_current_user_unauthenticated(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401

def test_logout(client):
    register_user(client)

    client.post(
        "/api/auth/login",
        json={
            "email": "gi@email.com",
            "password": "senha12345",
        },
    )

    response = client.post("/api/auth/logout")

    assert response.status_code == 200

    response = client.get("/api/auth/me")

    assert response.status_code == 401