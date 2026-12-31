"""Stored times are naive UTC; everything a BHW sees must be Philippine time."""
from datetime import date, datetime

import openpyxl

from app.services.email_service import _build_body
from app.services.export_service import generate_excel_report
from models.schemas import ShiftOut

# 23:30 UTC on 30 Dec is 07:30 on 31 Dec in Manila.
STORED = datetime(2026, 12, 30, 23, 30)


def _shift() -> dict:
    return {
        "bhw_name": "Test", "date": date(2026, 12, 31),
        "start_time": STORED, "end_time": STORED,
    }


def test_api_times_are_marked_utc() -> None:
    out = ShiftOut(
        id="s1", bhw_name="Test", date=date(2026, 12, 31), start_time=STORED,
        end_time=None, coordinator_email="a@b.co",
    )
    assert out.model_dump(mode="json")["start_time"] == "2026-12-30T23:30:00Z"


def test_excel_shows_manila_time() -> None:
    path = generate_excel_report(
        _shift(),
        [{"timestamp": STORED, "chief_complaint": "ubo", "triage_level": "GREEN",
          "top_conditions": "[]", "status": "Pending"}],
    )
    book = openpyxl.load_workbook(path)
    cells = [str(c.value) for ws in book for row in ws.iter_rows() for c in row]
    assert cells.count("2026-12-31 07:30") == 3  # patient, shift start, shift end
    assert not any("2026-12-30" in c for c in cells)


def test_email_shows_manila_time() -> None:
    body = _build_body(_shift(), [{"triage_level": "GREEN", "top_conditions": "[]"}])
    assert body.count("2026-12-31 07:30") == 2
    assert "2026-12-30" not in body
