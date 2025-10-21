from __future__ import annotations

from sqlalchemy import ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


class UserProfile(Base):
    """Extended profile information for a user."""

    __tablename__ = "user_profiles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    display_name: Mapped[str | None] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(32))
    email: Mapped[str | None] = mapped_column(String(255))
    device_info: Mapped[dict | None] = mapped_column(JSON)
    consent_flags: Mapped[dict | None] = mapped_column(JSON)
    segment_tags: Mapped[list[str] | None] = mapped_column(JSON)
    emergency_contact: Mapped[str | None] = mapped_column(String(255))

    user = relationship("User", back_populates="profile")
