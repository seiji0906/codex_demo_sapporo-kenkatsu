"""Bootstrap script for setting up the demo database with sample data."""

from __future__ import annotations

import json
import logging
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
BOOTSTRAP_DATA_DIR = PROJECT_ROOT / "data" / "bootstrap"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
_UTC = timezone.utc

from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.security import get_password_hash
from backend.app.db import SessionLocal, sync_engine
from backend.app.db.base import Base
from backend.app.models import (
    Event,
    EventAttendance,
    Notification,
    Organizer,
    PointExchangeRequest,
    PointLedger,
    SurveyDefinition,
    User,
    UserProfile,
)

LOGGER = logging.getLogger("bootstrap")


POINT_BALANCES_VIEW = """
CREATE VIEW IF NOT EXISTS point_balances AS
SELECT
    u.id AS user_id,
    COALESCE(SUM(pl.delta), 0) AS balance,
    MAX(pl.created_at) AS updated_at
FROM users AS u
LEFT JOIN point_ledger AS pl ON pl.user_id = u.id
GROUP BY u.id
"""


NOTIFICATION_STATS_VIEW = """
CREATE VIEW IF NOT EXISTS notification_stats AS
SELECT
    n.id AS notification_id,
    n.title AS title,
    n.status AS status,
    n.scheduled_at AS scheduled_at,
    COALESCE(COUNT(nr.id), 0) AS delivered_count,
    COALESCE(SUM(CASE WHEN nr.opened_at IS NOT NULL THEN 1 ELSE 0 END), 0) AS opened_count,
    MIN(nr.delivered_at) AS first_delivered_at,
    MAX(nr.delivered_at) AS last_delivered_at
FROM notifications AS n
LEFT JOIN notification_receipts AS nr ON nr.notification_id = n.id
GROUP BY n.id
"""


def run_migrations() -> None:
    """Apply Alembic migrations up to head."""
    LOGGER.info("Running database migrations...")
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    Base.metadata.create_all(bind=sync_engine)
    with sync_engine.begin() as connection:
        connection.exec_driver_sql(POINT_BALANCES_VIEW)
        connection.exec_driver_sql(NOTIFICATION_STATS_VIEW)


def get_or_create_user(
    session: Session,
    *,
    kkp_id: str,
    full_name: str,
    password: str,
    role: str = "user",
    name_kana: str | None = None,
    birth_date: date | None = None,
    gender: str | None = None,
    address: str | None = None,
    care_level: str | None = None,
    status: str = "ACTIVE",
) -> User:
    """Return an existing user by KKP-ID or create a new one."""
    user = session.execute(select(User).where(User.kkp_id == kkp_id)).scalar_one_or_none()
    if user:
        LOGGER.debug("User %s already exists", kkp_id)
        return user

    user = User(
        kkp_id=kkp_id,
        full_name=full_name,
        role=role,
        password_hash=get_password_hash(password),
        name_kana=name_kana,
        birth_date=birth_date,
        gender=gender,
        address=address,
        care_level=care_level,
        status=status,
    )
    session.add(user)
    session.flush()
    LOGGER.info("Created user %s (%s)", kkp_id, full_name)
    return user


def ensure_profiles(session: Session, users: Iterable[User]) -> None:
    """Create user profiles if they do not exist."""
    for user in users:
        if session.get(UserProfile, user.id):
            continue
        profile = UserProfile(
            user_id=user.id,
            display_name=user.full_name,
            phone="090-0000-0000",
            email=f"{user.kkp_id.lower()}@example.com",
            consent_flags={"email": True, "sms": False},
            segment_tags=["デモ", "一括取込"],
        )
        session.add(profile)
        LOGGER.debug("Created profile for %s", user.kkp_id)


def seed_organizers(session: Session) -> list[Organizer]:
    """Insert demo organizers."""
    existing = session.execute(select(Organizer)).scalars().all()
    if existing:
        LOGGER.debug("Organizers already present, skipping creation.")
        return existing

    organizers = [
        Organizer(name="札幌市 健康福祉課", contact_name="健康担当", contact_email="wellness@example.com"),
        Organizer(name="大通り公園イベント実行委員会", contact_name="イベント担当", contact_email="events@example.com"),
    ]
    session.add_all(organizers)
    session.flush()
    LOGGER.info("Inserted %d organizers", len(organizers))
    return organizers


def seed_events(session: Session, organizers: list[Organizer]) -> list[Event]:
    """Insert sample events for the demo."""
    if session.execute(select(Event)).first():
        LOGGER.debug("Events already present, skipping creation.")
        return session.execute(select(Event)).scalars().all()

    now = datetime.now(_UTC)
    events = [
        Event(
            organizer_id=organizers[0].id,
            title="春のウォーキング講座",
            description="専門トレーナーによる姿勢チェックとウォーキングイベント。",
            category="walking",
            location="札幌市中央体育館",
            start_at=now + timedelta(days=7),
            end_at=now + timedelta(days=7, hours=2),
            capacity=100,
            status="published",
            is_published=True,
        ),
        Event(
            organizer_id=organizers[1].id,
            title="公園リフレッシュ体操",
            description="朝の公園で行うストレッチと体操で1日のスタートを健康に。",
            category="exercise",
            location="大通り公園3丁目 特設ステージ",
            start_at=now + timedelta(days=10, hours=9),
            end_at=now + timedelta(days=10, hours=11),
            capacity=80,
            status="published",
            is_published=True,
        ),
    ]
    session.add_all(events)
    session.flush()
    LOGGER.info("Inserted %d events", len(events))
    return events


def seed_notifications(session: Session, creator: User) -> None:
    """Insert sample notifications."""
    if session.execute(select(Notification)).first():
        LOGGER.debug("Notifications already present, skipping creation.")
        return

    notifications = [
        Notification(
            title="歩数連携スタートのお知らせ",
            body="アプリから歩数データ連携を有効化してください。1日5000歩でポイントが付与されます。",
            status="sent",
            created_by=creator.id,
            scheduled_at=datetime.now(_UTC),
        ),
        Notification(
            title="イベント参加受付中",
            body="来週開催のウォーキング講座の参加受付を開始しました。マイページからお申し込みください。",
            status="scheduled",
            created_by=creator.id,
            scheduled_at=datetime.now(_UTC) + timedelta(days=2),
        ),
    ]
    session.add_all(notifications)
    LOGGER.info("Inserted %d notifications", len(notifications))


def seed_points(session: Session, user: User, organizer: Organizer) -> None:
    """Insert point ledger entries demonstrating categories."""
    if session.execute(select(PointLedger).where(PointLedger.user_id == user.id)).first():
        LOGGER.debug("Points already exist for %s, skipping.", user.kkp_id)
        return

    entries = [
        PointLedger(user_id=user.id, delta=100, reason="steps", source="steps", organizer=organizer),
        PointLedger(user_id=user.id, delta=200, reason="event participation", source="event", organizer=organizer),
        PointLedger(user_id=user.id, delta=50, reason="survey reward", source="survey", organizer=organizer),
    ]
    session.add_all(entries)
    LOGGER.info("Added %d point ledger entries for %s", len(entries), user.kkp_id)


def seed_events_attendance(session: Session, event: Event, user: User) -> None:
    """Record demo attendance."""
    exists = session.execute(
        select(EventAttendance).where(
            EventAttendance.event_id == event.id,
            EventAttendance.user_id == user.id,
        )
    ).first()
    if exists:
        return
    session.add(
        EventAttendance(
            event_id=event.id,
            user_id=user.id,
            attendance_source="qrcode",
            points_granted=200,
        )
    )


def seed_point_exchange(session: Session, user: User) -> None:
    """Insert a sample point exchange request."""
    if session.execute(select(PointExchangeRequest).where(PointExchangeRequest.user_id == user.id)).first():
        return
    session.add(
        PointExchangeRequest(
            user_id=user.id,
            request_points=150,
            reward_type="gift-card",
            status="pending",
        )
    )


def seed_survey(session: Session) -> None:
    """Insert a simple survey template."""
    if session.execute(select(SurveyDefinition)).first():
        LOGGER.debug("Survey definitions already present.")
        return
    survey = SurveyDefinition(
        title="生活習慣アンケート",
        description="普段の生活習慣についてお伺いします。",
        questions={
            "items": [
                {"id": "q1", "type": "single_choice", "text": "1日の平均歩数は？", "choices": ["~3000歩", "3000~6000歩", "6000~9000歩", "9000歩以上"]},
                {"id": "q2", "type": "boolean", "text": "週に3回以上運動していますか？"},
                {"id": "q3", "type": "text", "text": "健康のために意識していることは？"},
            ]
        },
        reward_points=50,
        status="published",
    )
    session.add(survey)
    LOGGER.info("Inserted survey definition '%s'", survey.title)


def populate_sample_data() -> list[User]:
    """Populate the database with demo data sets."""
    LOGGER.info("Populating sample data...")
    with SessionLocal() as session:
        users = [
            get_or_create_user(
                session,
                kkp_id="KKP-0001",
                full_name="山田 太郎",
                password="yamada123",
                name_kana="ヤマダ タロウ",
                birth_date=date(1955, 4, 12),
                gender="M",
                address="北海道札幌市中央区1-1-1",
                care_level="自立",
            ),
            get_or_create_user(
                session,
                kkp_id="KKP-0002",
                full_name="佐藤 花子",
                password="sato123",
                name_kana="サトウ ハナコ",
                birth_date=date(1958, 9, 30),
                gender="F",
                address="北海道札幌市北区2-2-2",
                care_level="要支援1",
            ),
            get_or_create_user(
                session,
                kkp_id="KKP-0003",
                full_name="田中 一郎",
                password="tanaka123",
                role="admin",
                name_kana="タナカ イチロウ",
                birth_date=date(1960, 1, 5),
                gender="M",
                address="北海道札幌市南区3-3-3",
                care_level="スタッフ",
                status="ACTIVE",
            ),
        ]
        ensure_profiles(session, users)

        organizers = seed_organizers(session)
        events = seed_events(session, organizers)
        seed_notifications(session, creator=users[-1])
        seed_points(session, user=users[0], organizer=organizers[0])
        seed_events_attendance(session, events[0], users[0])
        seed_point_exchange(session, users[0])
        seed_survey(session)

        session.commit()
        LOGGER.info("Sample data committed successfully.")
        return users


def write_bootstrap_json(users: list[User]) -> None:
    """Persist sample user info for template placeholders."""
    BOOTSTRAP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    payload = [
        {
            "kkp_id": user.kkp_id,
            "full_name": user.full_name,
            "address": "北海道札幌市中央区1-1-1",
            "initial_token": f"TOKEN-{user.kkp_id}",
        }
        for user in users
    ]
    target = BOOTSTRAP_DATA_DIR / "sample_users.json"
    with target.open("w", encoding="utf-8") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)
    LOGGER.info("Wrote sample user JSON to %s", target)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run_migrations()
    users = populate_sample_data()
    write_bootstrap_json(users)
    LOGGER.info("Bootstrap completed.")


if __name__ == "__main__":
    main()
