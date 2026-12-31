"""
Time handling.  The database stores naive UTC; BHWs read local time.

Convert only where a time leaves the backend: API responses are marked as UTC
(the browser converts them), and reports are converted to APP_TIMEZONE.
"""
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from app.core.config import settings


def utc_now() -> datetime:
    """Current time as naive UTC, the storage format."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_local(value: datetime) -> datetime:
    """Convert a stored (naive UTC) time to naive APP_TIMEZONE time for reports."""
    aware = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return aware.astimezone(ZoneInfo(settings.APP_TIMEZONE)).replace(tzinfo=None)


def local_now() -> datetime:
    return to_local(utc_now())


def local_today() -> date:
    return local_now().date()
