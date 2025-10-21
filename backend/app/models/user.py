from __future__ import annotations

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base

if TYPE_CHECKING:
    from backend.app.models.audit import AuditLog
    from backend.app.models.event import EventAttendance
    from backend.app.models.inquiry import Inquiry
    from backend.app.models.notification import Notification, NotificationReceipt
    from backend.app.models.profile import UserProfile
    from backend.app.models.point import PointExchangeRequest, PointLedger
    from backend.app.models.steps import StepSummary
    from backend.app.models.report import Report
    from backend.app.models.survey import SurveyResponse


class User(Base):
    """Application user entity."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kkp_id: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    full_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    name_kana: Mapped[str | None] = mapped_column(String(120))
    birth_date: Mapped[date | None] = mapped_column(Date())
    gender: Mapped[str | None] = mapped_column(String(16))
    address: Mapped[str | None] = mapped_column(String(255))
    care_level: Mapped[str | None] = mapped_column(String(64))
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    profile: Mapped["UserProfile"] = relationship(
        "UserProfile",
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    attendance: Mapped[list["EventAttendance"]] = relationship(
        "EventAttendance",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    points: Mapped[list["PointLedger"]] = relationship(
        "PointLedger",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    exchange_requests: Mapped[list["PointExchangeRequest"]] = relationship(
        "PointExchangeRequest",
        back_populates="user",
        foreign_keys="PointExchangeRequest.user_id",
        cascade="all, delete-orphan",
    )
    step_summaries: Mapped[list["StepSummary"]] = relationship(
        "StepSummary",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    notifications_created: Mapped[list["Notification"]] = relationship(
        "Notification",
        back_populates="creator",
    )
    notification_receipts: Mapped[list["NotificationReceipt"]] = relationship(
        "NotificationReceipt",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    inquiries: Mapped[list["Inquiry"]] = relationship(
        "Inquiry",
        back_populates="author",
        foreign_keys="Inquiry.user_id",
    )
    assigned_inquiries: Mapped[list["Inquiry"]] = relationship(
        "Inquiry",
        back_populates="handler",
        foreign_keys="Inquiry.handled_by",
    )
    survey_responses: Mapped[list["SurveyResponse"]] = relationship(
        "SurveyResponse",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog",
        back_populates="actor",
    )
    reports_generated: Mapped[list["Report"]] = relationship(
        "Report",
        back_populates="author",
    )
    tokens: Mapped[list["TokenBlacklist"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class TokenBlacklist(Base):
    """Issued token registry used for revocation and auditing."""

    __tablename__ = "token_blacklist"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reason: Mapped[str | None] = mapped_column(String(255))

    user: Mapped[User] = relationship(back_populates="tokens")
