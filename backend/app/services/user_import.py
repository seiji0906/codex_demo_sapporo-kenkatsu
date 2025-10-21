"""Service logic for CSV-based user import."""

from __future__ import annotations

import csv
import io
import random
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Iterable

from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.security import get_password_hash
from backend.app.models import User, UserProfile
from backend.app.repositories import UserRepository

REQUIRED_COLUMNS = {"KKP_ID", "NAME", "NAME_KANA", "BIRTH_DATE"}
OPTIONAL_COLUMNS = {
    "GENDER",
    "ADDRESS",
    "CARE_LEVEL",
    "PHONE",
    "EMAIL",
    "SEGMENT_TAGS",
    "INITIAL_PASSCODE",
    "STATUS",
}
ALL_COLUMNS = REQUIRED_COLUMNS | OPTIONAL_COLUMNS


class UserImportRow(BaseModel):
    kkp_id: str
    name: str
    name_kana: str
    birth_date: str
    gender: str | None = None
    address: str | None = None
    care_level: str | None = None
    phone: str | None = None
    email: str | None = None
    segment_tags: str | None = None
    initial_passcode: str | None = None
    status: str | None = None


@dataclass(slots=True)
class ImportResult:
    kkp_id: str
    status: str
    message: str = ""


@dataclass(slots=True)
class ImportSummary:
    total: int = 0
    created: int = 0
    updated: int = 0
    failed: int = 0
    results: list[ImportResult] = field(default_factory=list)

    def register(self, result: ImportResult) -> None:
        self.total += 1
        if result.status == "SUCCESS":
            self.created += 1
        elif result.status == "UPDATED":
            self.updated += 1
        else:
            self.failed += 1
        self.results.append(result)

    def as_csv(self) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["KKP_ID", "STATUS", "MESSAGE"])
        for row in self.results:
            writer.writerow([row.kkp_id, row.status, row.message])
        return buffer.getvalue()


class UserImportService:
    """Handle CSV parsing and persistence for user data."""

    def __init__(self, *, user_repo: UserRepository | None = None) -> None:
        self._user_repo = user_repo or UserRepository()

    async def import_csv(self, session: AsyncSession, file_bytes: bytes) -> ImportSummary:
        reader, summary = self._prepare_reader(file_bytes)
        seen_ids: set[str] = set()

        try:
            for row_number, row in enumerate(reader, start=2):
                kkp_id = (row.get("KKP_ID") or "").strip()
                if not kkp_id:
                    summary.register(ImportResult(kkp_id="", status="ERROR", message=f"Row {row_number}: missing KKP_ID"))
                    continue

                if kkp_id in seen_ids:
                    summary.register(ImportResult(kkp_id=kkp_id, status="ERROR", message=f"Row {row_number}: duplicate KKP_ID in file"))
                    continue
                seen_ids.add(kkp_id)

                try:
                    model = UserImportRow(
                        kkp_id=kkp_id,
                        name=row.get("NAME", "").strip(),
                        name_kana=row.get("NAME_KANA", "").strip(),
                        birth_date=row.get("BIRTH_DATE", "").strip(),
                        gender=(row.get("GENDER") or "").strip() or None,
                        address=(row.get("ADDRESS") or "").strip() or None,
                        care_level=(row.get("CARE_LEVEL") or "").strip() or None,
                        phone=(row.get("PHONE") or "").strip() or None,
                        email=(row.get("EMAIL") or "").strip() or None,
                        segment_tags=(row.get("SEGMENT_TAGS") or "").strip() or None,
                        initial_passcode=(row.get("INITIAL_PASSCODE") or "").strip() or None,
                        status=(row.get("STATUS") or "").strip() or None,
                    )
                    result = await self._upsert_user(session, model)
                except (ValidationError, ValueError) as exc:
                    summary.register(ImportResult(kkp_id=kkp_id, status="ERROR", message=f"Row {row_number}: {exc}"))
                    continue

                summary.register(result)
            await session.commit()
        except Exception:
            await session.rollback()
            raise

        return summary

    def _prepare_reader(self, file_bytes: bytes) -> tuple[csv.DictReader, ImportSummary]:
        text = file_bytes.decode("utf-8-sig")
        buffer = io.StringIO(text)
        reader = csv.DictReader(buffer)
        unknown = set(reader.fieldnames or []) - ALL_COLUMNS
        if unknown:
            raise ValueError(f"Unknown columns: {', '.join(sorted(unknown))}")
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
        return reader, ImportSummary()

    async def _upsert_user(self, session: AsyncSession, model: UserImportRow) -> ImportResult:
        user = await self._user_repo.get_by_kkp_id(session, model.kkp_id)
        created = False
        if user is None:
            user = User(kkp_id=model.kkp_id)
            session.add(user)
            created = True

        user.full_name = model.name or user.full_name
        user.name_kana = model.name_kana or user.name_kana
        birth_date = self._parse_birth_date(model.birth_date)
        if birth_date is not None or created:
            user.birth_date = birth_date
        user.gender = model.gender or user.gender
        user.address = model.address or user.address
        user.care_level = model.care_level or user.care_level
        new_status = model.status.upper() if model.status else None
        if new_status:
            user.status = new_status
        elif created:
            user.status = "ACTIVE"
        user.is_active = user.status == "ACTIVE"

        if created or model.initial_passcode:
            passcode = model.initial_passcode or self._generate_passcode()
            user.password_hash = get_password_hash(passcode)

        if created:
            await session.flush()
        profile = await session.get(UserProfile, user.id)
        if profile is None:
            profile = UserProfile(user_id=user.id)
            session.add(profile)

        profile.display_name = model.name or profile.display_name
        profile.phone = model.phone or profile.phone
        profile.email = model.email or profile.email
        tags = self._parse_segment_tags(model.segment_tags)
        if tags is not None:
            profile.segment_tags = tags

        await session.flush()
        status = "SUCCESS" if created else "UPDATED"
        message = "" if created else "Updated existing user"
        return ImportResult(kkp_id=user.kkp_id, status=status, message=message)

    def _generate_passcode(self) -> str:
        return f"{random.randint(0, 999999):06d}"

    def _parse_birth_date(self, value: str) -> date | None:
        if not value:
            return None
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Invalid birth date format (expected YYYY-MM-DD)")

    def _parse_segment_tags(self, value: str | None) -> list[str] | None:
        if not value:
            return None
        tags = [tag.strip() for tag in value.split(",") if tag.strip()]
        return tags or None
