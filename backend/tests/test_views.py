from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import text

from backend.app.core.security import get_password_hash
from backend.app.db import SessionLocal
from backend.app.models import (
    Notification,
    NotificationReceipt,
    PointLedger,
    User,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def test_point_balances_view(client) -> None:
    with SessionLocal() as session:
        user = User(
            kkp_id="KKP-0100",
            full_name="ビュー 太郎",
            password_hash=get_password_hash("secret"),
        )
        session.add(user)
        session.flush()

        session.add_all(
            [
                PointLedger(user_id=user.id, delta=100, reason="grant"),
                PointLedger(user_id=user.id, delta=-20, reason="exchange"),
            ]
        )
        session.commit()

        row = session.execute(
            text("SELECT balance FROM point_balances WHERE user_id = :uid"),
            {"uid": user.id},
        ).fetchone()

        assert row is not None
        assert row.balance == 80


def test_notification_stats_view(client) -> None:
    with SessionLocal() as session:
        user = User(
            kkp_id="KKP-0200",
            full_name="通知 次郎",
            password_hash=get_password_hash("secret"),
        )
        session.add(user)
        session.flush()

        notification = Notification(
            title="お知らせ",
            body="本文",
            status="sent",
            created_by=user.id,
            scheduled_at=_utcnow(),
        )
        session.add(notification)
        session.flush()

        session.add_all(
            [
                NotificationReceipt(
                    notification_id=notification.id,
                    user_id=user.id,
                    delivered_at=_utcnow(),
                    opened_at=None,
                ),
                NotificationReceipt(
                    notification_id=notification.id,
                    user_id=user.id,
                    delivered_at=_utcnow(),
                    opened_at=_utcnow(),
                ),
            ]
        )
        session.commit()

        row = session.execute(
            text(
                """
                SELECT delivered_count, opened_count
                FROM notification_stats
                WHERE notification_id = :nid
                """
            ),
            {"nid": notification.id},
        ).fetchone()

        assert row is not None
        assert row.delivered_count == 2
        assert row.opened_count == 1
