from __future__ import annotations

import csv
import io

from fastapi.testclient import TestClient

from backend.app.core.security import get_password_hash
from backend.app.db import SessionLocal
from backend.app.models import User


def create_admin_user(password: str = "adminpass") -> None:
    with SessionLocal() as session:
        user = User(
            kkp_id="ADMIN001",
            full_name="管理者 太郎",
            name_kana="カンリシャ タロウ",
            password_hash=get_password_hash(password),
            role="admin",
            status="ACTIVE",
            is_active=True,
        )
        session.add(user)
        session.commit()


def login(client: TestClient, password: str = "adminpass") -> str:
    response = client.post(
        "/api/auth/token",
        json={"kkp_id": "ADMIN001", "password": password},
    )
    assert response.status_code == 200
    payload = response.json()
    return payload["access_token"]


def test_import_users_creates_records(client: TestClient) -> None:
    create_admin_user()
    token = login(client)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "KKP_ID",
        "NAME",
        "NAME_KANA",
        "BIRTH_DATE",
        "GENDER",
        "ADDRESS",
        "CARE_LEVEL",
        "PHONE",
        "EMAIL",
        "SEGMENT_TAGS",
        "INITIAL_PASSCODE",
        "STATUS",
    ])
    writer.writerow([
        "KKP-9001",
        "テスト 太郎",
        "テスト タロウ",
        "1960-01-01",
        "M",
        "北海道札幌市",
        "自立",
        "011-000-0000",
        "test@example.com",
        "高齢,モニター",
        "123456",
        "ACTIVE",
    ])
    writer.writerow([
        "KKP-9002",
        "テスト 花子",
        "テスト ハナコ",
        "1955-03-15",
        "F",
        "北海道旭川市",
        "要支援1",
        "0166-000-0000",
        "hanako@example.com",
        "",
        "",
        "PENDING",
    ])
    csv_bytes = buffer.getvalue().encode("utf-8")

    response = client.post(
        "/api/admin/users/import",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("import.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["created"] == 2
    assert payload["failed"] == 0
    assert "KKP-9001" in payload["results_csv"]

    with SessionLocal() as session:
        user = session.query(User).filter_by(kkp_id="KKP-9001").one()
        assert user.full_name == "テスト 太郎"
        assert user.status == "ACTIVE"
        profile = user.profile
        assert profile is not None
        assert profile.email == "test@example.com"


def test_import_users_rejects_non_admin(client: TestClient) -> None:
    with SessionLocal() as session:
        user = User(
            kkp_id="USER001",
            full_name="一般 太郎",
            password_hash=get_password_hash("userpass"),
            role="user",
            status="ACTIVE",
            is_active=True,
        )
        session.add(user)
        session.commit()

    response = client.post(
        "/api/auth/token",
        json={"kkp_id": "USER001", "password": "userpass"},
    )
    token = response.json()["access_token"]

    response = client.post(
        "/api/admin/users/import",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("empty.csv", b"KKP_ID,NAME,NAME_KANA,BIRTH_DATE\n", "text/csv")},
    )
    assert response.status_code == 403
