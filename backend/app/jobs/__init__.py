"""Background job scheduler setup."""

from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.schedulers.base import STATE_RUNNING

from backend.app.jobs.points import expire_points_job

scheduler = AsyncIOScheduler()


def start_scheduler() -> None:
    if scheduler.state == STATE_RUNNING:
        return
    scheduler.add_job(
        expire_points_job,
        trigger="interval",
        hours=24,
        id="expire_points",
        replace_existing=True,
    )
    try:
        scheduler.start()
    except RuntimeError:
        # Typically occurs in test environments with closed event loops.
        scheduler.remove_job("expire_points")


def shutdown_scheduler() -> None:
    if scheduler.state == STATE_RUNNING:
        try:
            scheduler.shutdown(wait=False)
        except RuntimeError:
            pass
