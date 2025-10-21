from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient

from backend.app.core.security import get_password_hash
from backend.app.db import SessionLocal
from backend.app.models import User, UserProfile


def create_user(
    *,
    kkp_id: str,
    password: str,
    role: str = "user",
    status: str = "ACTIVE",
    name: str = "テストユーザ",
    name_kana: str = "テスト ユーザ",
) -> None:
    with SessionLocal() as session:
        user = User(
            kkp_id=kkp_id,
            full_name=name,
            name_kana=name_kana,
            birth_date=date(1960, 1, 1),
            gender="M",
            address="北海道札幌市",
            care_level="自立",
            password_hash=get_password_hash(password),
            role=role,
            status=status,
            is_active=status == "ACTIVE",
        )
        session.add(user)
        session.flush()
        profile = UserProfile(
            user_id=user.id,
            display_name=name,
            phone="011-000-0000",
            email=f"{kkp_id.lower()}@example.com",
            segment_tags=["デモ"],
        )
        session.add(profile)
        session.commit()


def login(client: TestClient, *, kkp_id: str, password: str) -> str:
    response = client.post(
        "/api/auth/token",
        json={"kkp_id": kkp_id, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_and_user_workflow(client: TestClient) -> None:
    create_user(kkp_id="ADMIN100", password="adminpass", role="admin", name="管理者 太郎")
    create_user(kkp_id="USER100", password="userpass", role="user", name="利用者 花子")

    admin_token = login(client, kkp_id="ADMIN100", password="adminpass")

    # Organizer creation
    response = client.post(
        "/api/admin/organizers",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "札幌市 健康支援課", "contact_name": "担当", "contact_email": "contact@example.com"},
    )
    assert response.status_code == 201
    organizer = response.json()

    # Event creation and publish
    start_at = (datetime.now() + timedelta(days=5)).isoformat()
    response = client.post(
        "/api/admin/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "organizer_id": organizer["id"],
            "title": "健康ウォーキング",
            "description": "近隣を歩くイベント",
            "category": "walking",
            "location": "大通公園",
            "start_at": start_at,
        },
    )
    assert response.status_code == 201
    event = response.json()

    response = client.post(
        f"/api/admin/events/{event['id']}/publish",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"publish": True},
    )
    assert response.status_code == 200

    # Notification creation
    response = client.post(
        "/api/admin/notifications",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"title": "お知らせ", "body": "イベントに参加しましょう", "segment_tags": ["デモ"]},
    )
    assert response.status_code == 201

    # Survey creation
    response = client.post(
        "/api/admin/surveys",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "title": "生活習慣アンケート",
            "questions": {"items": []},
            "reward_points": 20,
            "status": "published",
        },
    )
    assert response.status_code == 201
    survey_id = response.json()["id"]

    user_token = login(client, kkp_id="USER100", password="userpass")

    # Event listing & registration
    response = client.get("/api/events")
    assert response.status_code == 200
    assert response.json()["items"]

    response = client.post(
        f"/api/events/{event['id']}/register",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 200

    # Step sync awards points
    response = client.post(
        "/api/steps/sync",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"measurement_date": date.today().isoformat(), "steps": 10000},
    )
    assert response.status_code == 200

    # Point balance
    response = client.get(
        "/api/users/me/points/balance",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 200
    balance = response.json()["balance"]
    assert balance > 0

    # Point exchange request and approval
    response = client.post(
        "/api/users/me/points/exchange",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"points": 50, "reward_type": "gift-card"},
    )
    assert response.status_code == 201
    exchange_id = response.json()["id"]

    response = client.post(
        f"/api/admin/points/exchange/{exchange_id}/approve",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200

    # Notifications for user
    response = client.get(
        "/api/notifications",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 200
    assert response.json()["items"]

    # Dashboard summary
    response = client.get(
        "/api/dashboard/summary",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 200, response.text
    summary = response.json()
    assert "stepsToday" in summary
    assert "upcomingEvents" in summary

    # Point summary
    response = client.get(
        "/api/points/summary",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 200, response.text
    point_summary = response.json()
    assert "balance" in point_summary
    assert "history" in point_summary

    admin_list_response = client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_list_response.status_code == 200
    admin_list = admin_list_response.json()
    assert admin_list["items"], admin_list
    assert "points_balance" in admin_list["items"][0]
    assert "recent_steps" in admin_list["items"][0]

    # Survey response
    response = client.get("/api/surveys")
    assert response.status_code == 200
    assert response.json()["items"]

    response = client.post(
        f"/api/surveys/{survey_id}/responses",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"answers": {}},
    )
    assert response.status_code == 201

    # Inquiry submission and admin handling
    response = client.post(
        "/api/inquiries",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"channel": "web", "subject": "質問", "message": "ポイントについて"},
    )
    assert response.status_code == 201
    inquiry_id = response.json()["id"]

    response = client.patch(
        f"/api/admin/inquiries/{inquiry_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "closed"},
    )
    assert response.status_code == 200

    # Generate report
    response = client.post(
        "/api/admin/reports/summary",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "日次サマリ"},
    )
    assert response.status_code == 200
    assert response.json()["file_path"].endswith(".txt")
