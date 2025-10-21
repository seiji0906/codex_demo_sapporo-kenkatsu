from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.security import get_password_hash
from backend.app.db import SessionLocal
from backend.app.models import User


def _create_user(*, kkp_id: str = "KKP-0001", password: str = "secret", role: str = "user") -> User:
    with SessionLocal() as session:  # type: Session
        user = User(
            kkp_id=kkp_id,
            full_name="テストユーザ",
            password_hash=get_password_hash(password),
            role=role,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def test_issue_token_and_access_profile(client: TestClient) -> None:
    _create_user()

    response = client.post(
        "/api/auth/token",
        json={"kkp_id": "KKP-0001", "password": "secret"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "access_token" in payload

    headers = {"Authorization": f"Bearer {payload['access_token']}"}
    me_response = client.get("/api/auth/me", headers=headers)
    assert me_response.status_code == 200
    me = me_response.json()
    assert me["kkp_id"] == "KKP-0001"
    assert me["role"] == "user"


def test_logout_revokes_token(client: TestClient) -> None:
    _create_user()
    token = client.post(
        "/api/auth/token",
        json={"kkp_id": "KKP-0001", "password": "secret"},
    ).json()["access_token"]

    headers = {"Authorization": f"Bearer {token}"}

    logout_response = client.post("/api/auth/logout", headers=headers)
    assert logout_response.status_code == 204

    me_response = client.get("/api/auth/me", headers=headers)
    assert me_response.status_code == 401


def test_reissuing_token_revokes_previous(client: TestClient) -> None:
    _create_user()

    first_token = client.post(
        "/api/auth/token",
        json={"kkp_id": "KKP-0001", "password": "secret"},
    ).json()["access_token"]

    second_token = client.post(
        "/api/auth/token",
        json={"kkp_id": "KKP-0001", "password": "secret"},
    ).json()["access_token"]

    # First token should now be invalid
    first_headers = {"Authorization": f"Bearer {first_token}"}
    first_response = client.get("/api/auth/me", headers=first_headers)
    assert first_response.status_code == 401

    second_headers = {"Authorization": f"Bearer {second_token}"}
    second_response = client.get("/api/auth/me", headers=second_headers)
    assert second_response.status_code == 200
