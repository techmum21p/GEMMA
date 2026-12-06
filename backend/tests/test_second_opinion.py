"""Tests for the MedGemma 2 second-opinion service (notice only, never changes triage_level)."""
import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from app.core.config import settings
from app.prompts.second_opinion_prompt import build_second_opinion_prompt
from app.services import second_opinion_service as svc

GEN = "app.services.second_opinion_service.generate"


def test_prompt_includes_age_zero_and_omits_missing_fields():
    p = build_second_opinion_prompt(
        {"chief_complaint": "x", "age": 0, "sex": "F", "bp": None, "temperature": "38.6"}
    )
    assert "Age: 0" in p
    assert "BP" not in p


def test_prompt_never_contains_primary_output():
    p = build_second_opinion_prompt(
        {"chief_complaint": "ubo", "age": 30, "triage_level": "RED", "triage_reason": "zzz"}
    )
    assert "triage_level" not in p
    assert "zzz" not in p


@pytest.mark.parametrize(
    "primary,second,expected",
    [("RED", "RED", "agree"), ("YELLOW", "RED", "second_higher"), ("RED", "GREEN", "second_lower")],
)
def test_compare_levels(primary, second, expected):
    assert svc.compare_levels(primary, second) == expected


@pytest.mark.asyncio
async def test_get_second_opinion_parses_and_normalizes():
    raw = '{"level": " red ", "reason": "Chest pain with sweating"}'
    with patch(GEN, new=AsyncMock(return_value=raw)):
        out = await svc.get_second_opinion({"chief_complaint": "x"})
    assert out == {"level": "RED", "reason": "Chest pain with sweating"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "raw",
    ['not json', '{"level": "URGENT", "reason": "x"}', '{"reason": "x"}', RuntimeError("boom")],
)
async def test_get_second_opinion_invalid_returns_none(raw):
    mock = AsyncMock(side_effect=raw) if isinstance(raw, Exception) else AsyncMock(return_value=raw)
    with patch(GEN, new=mock):
        assert await svc.get_second_opinion({"chief_complaint": "x"}) is None


@pytest.mark.asyncio
async def test_get_second_opinion_missing_reason_allowed():
    with patch(GEN, new=AsyncMock(return_value='{"level": "RED"}')):
        out = await svc.get_second_opinion({"chief_complaint": "x"})
    assert out == {"level": "RED", "reason": ""}


@pytest.mark.asyncio
async def test_get_second_opinion_calls_client_with_think_false_and_json_mode():
    mock = AsyncMock(return_value='{"level": "GREEN", "reason": "ok"}')
    with patch(GEN, new=mock):
        await svc.get_second_opinion({"chief_complaint": "x"})
    kw = mock.await_args.kwargs
    assert kw["think"] is False
    assert kw["json_mode"] is True
    assert kw["model"] == settings.MEDGEMMA_MODEL


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "primary,second,relation,flag",
    [
        ("YELLOW", "RED", "second_higher", True),
        ("RED", "GREEN", "second_lower", False),
        ("YELLOW", "YELLOW", "agree", False),
    ],
)
async def test_attach_flags_only_when_second_higher(primary, second, relation, flag):
    raw = '{"level": "%s", "reason": "r"}' % second
    result = {"triage_level": primary}
    with patch(GEN, new=AsyncMock(return_value=raw)):
        out = await svc.attach_second_opinion({"chief_complaint": "x"}, result)
    assert out["second_opinion"] == {
        "level": second, "reason": "r", "relation": relation, "flag": flag,
    }
    assert out["triage_level"] == primary


@pytest.mark.asyncio
async def test_attach_skips_fallback_and_does_not_call_model():
    mock = AsyncMock(return_value='{"level": "RED", "reason": "r"}')
    with patch(GEN, new=mock):
        out = await svc.attach_second_opinion(
            {"chief_complaint": "x"}, {"triage_level": "YELLOW", "is_fallback": True}
        )
    assert out["second_opinion"] is None
    mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_attach_swallows_failure_and_timeout():
    with patch(GEN, new=AsyncMock(side_effect=RuntimeError("boom"))):
        out = await svc.attach_second_opinion({"chief_complaint": "x"}, {"triage_level": "GREEN"})
    assert out["second_opinion"] is None
    assert out["triage_level"] == "GREEN"

    async def slow(**kwargs):
        await asyncio.sleep(1)
        return '{"level": "RED", "reason": "r"}'

    with patch(GEN, new=slow):
        out = await svc.attach_second_opinion(
            {"chief_complaint": "x"}, {"triage_level": "GREEN"}, timeout=0.01
        )
    assert out["second_opinion"] is None
    assert out["triage_level"] == "GREEN"


@pytest.mark.asyncio
@pytest.mark.parametrize("second", ["RED", "YELLOW", "GREEN"])
async def test_attach_never_changes_triage_level(second):
    raw = '{"level": "%s", "reason": "r"}' % second
    result = {"triage_level": "YELLOW"}
    with patch(GEN, new=AsyncMock(return_value=raw)):
        out = await svc.attach_second_opinion({"chief_complaint": "x"}, result)
    assert out["triage_level"] == "YELLOW"


@pytest.mark.asyncio
async def test_slow_second_opinion_times_out_inline():
    async def slow(_patient):
        await asyncio.sleep(1)
        return {"level": "RED", "reason": "r"}

    with patch.object(svc, "get_second_opinion", new=slow):
        loop = asyncio.get_running_loop()
        t = loop.time()
        out = await svc.attach_second_opinion(
            {"chief_complaint": "x"}, {"triage_level": "YELLOW"}, timeout=0.05
        )
    assert loop.time() - t < 0.5
    assert out["second_opinion"] is None
    assert out["triage_level"] == "YELLOW"
