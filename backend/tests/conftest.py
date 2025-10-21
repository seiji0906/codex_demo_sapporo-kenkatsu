from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app.db import sync_engine
from backend.app.db.base import Base
from backend.app.main import create_app


POINT_BALANCES_VIEW = """
CREATE VIEW point_balances AS
SELECT
    u.id AS user_id,
    COALESCE(SUM(pl.delta), 0) AS balance,
    MAX(pl.created_at) AS updated_at
FROM users AS u
LEFT JOIN point_ledger AS pl ON pl.user_id = u.id
GROUP BY u.id
"""

NOTIFICATION_STATS_VIEW = """
CREATE VIEW notification_stats AS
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


def _drop_views() -> None:
    with sync_engine.begin() as connection:
        connection.exec_driver_sql("DROP VIEW IF EXISTS notification_stats")
        connection.exec_driver_sql("DROP VIEW IF EXISTS point_balances")


def _create_views() -> None:
    with sync_engine.begin() as connection:
        connection.exec_driver_sql(POINT_BALANCES_VIEW)
        connection.exec_driver_sql(NOTIFICATION_STATS_VIEW)


@pytest.fixture(autouse=True)
def reset_database():
    """Reset database schema before each test."""
    _drop_views()
    Base.metadata.drop_all(bind=sync_engine)
    Base.metadata.create_all(bind=sync_engine)
    _create_views()
    yield
    _drop_views()
    Base.metadata.drop_all(bind=sync_engine)


@pytest.fixture
def client() -> TestClient:
    """Provide a FastAPI test client."""
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
