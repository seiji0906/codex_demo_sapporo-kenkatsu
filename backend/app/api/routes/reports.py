"""Report generation endpoints."""

from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api import get_current_user, get_db_session
from backend.app.models import Notification, PointLedger, Report, User
from backend.app.schemas import ReportRead, ReportRequest
from backend.app.services import record_audit_log

router = APIRouter()


def ensure_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")


@router.post("/reports/summary", response_model=ReportRead, summary="帳票生成（通知・ポイントサマリ）")
async def generate_summary_report(
    payload: ReportRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> ReportRead:
    ensure_admin(current_user)
    notifications = await session.execute(select(Notification))
    notification_count = len(notifications.scalars().all())
    points = await session.execute(select(PointLedger))
    point_entries = len(points.scalars().all())

    report_dir = Path("data") / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    filename = f"report_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.txt"
    file_path = report_dir / filename
    content = (
        f"Report: {payload.name}\n"
        f"Description: {payload.description or ''}\n"
        f"Generated At: {datetime.now(timezone.utc).isoformat()}\n"
        f"Total Notifications: {notification_count}\n"
        f"Point Ledger Entries: {point_entries}\n"
    )
    file_path.write_text(content, encoding="utf-8")

    report = Report(
        name=payload.name,
        description=payload.description,
        file_path=str(file_path),
    )
    session.add(report)
    await session.flush()
    await record_audit_log(
        session,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="generate_report",
        resource="reports",
        resource_id=report.id,
        payload={"file_path": str(file_path)},
    )
    await session.commit()
    return ReportRead.model_validate(report)
