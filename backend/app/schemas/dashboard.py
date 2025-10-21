from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel


def to_camel(string: str) -> str:
    parts = string.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


class WeeklyStep(BaseModel):
    date: date
    steps: int

    model_config = {
        "alias_generator": to_camel,
        "populate_by_name": True,
    }


class UpcomingEvent(BaseModel):
    id: int
    name: str
    scheduled_at: datetime
    location: str | None = None

    model_config = {
        "alias_generator": to_camel,
        "populate_by_name": True,
    }


class DashboardSummary(BaseModel):
    steps_today: int
    weekly_steps: list[WeeklyStep]
    points_balance: int
    pending_exchange_requests: int
    unread_notifications: int
    upcoming_events: list[UpcomingEvent]

    model_config = {
        "alias_generator": to_camel,
        "populate_by_name": True,
    }
