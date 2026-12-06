"""Tests for MedGemma service modules built on medgemma_client."""
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.core.config import settings
from app.services import medgemma_enrichment_service as enrich_mod

GEN = "app.services.medgemma_enrichment_service.medgemma_client.generate"
TRIAGE = {"top_conditions": [{"condition": "Flu"}], "triage_level": "GREEN"}


@pytest.mark.asyncio
async def test_enrich_accepts_wrapped_list():
    with patch(GEN, new=AsyncMock(return_value='{"enrichments":[{"condition":"Flu"}]}')):
        assert await enrich_mod.enrich_triage(TRIAGE) == [{"condition": "Flu"}]


@pytest.mark.asyncio
async def test_enrich_accepts_bare_list():
    with patch(GEN, new=AsyncMock(return_value='[{"condition":"Flu"}]')):
        assert await enrich_mod.enrich_triage(TRIAGE) == [{"condition": "Flu"}]


@pytest.mark.asyncio
async def test_enrich_wrong_type_returns_empty():
    with patch(GEN, new=AsyncMock(return_value='"nope"')):
        assert await enrich_mod.enrich_triage(TRIAGE) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("exc", [httpx.ConnectError("x"), ValueError("x")])
async def test_enrich_error_returns_empty(exc):
    with patch(GEN, new=AsyncMock(side_effect=exc)):
        assert await enrich_mod.enrich_triage(TRIAGE) == []


@pytest.mark.asyncio
async def test_enrich_skips_call_without_valid_conditions():
    triage = {"top_conditions": [{"condition": "Condition 1"}, {"condition": "Unable to assess"}]}
    mock = AsyncMock(return_value="[]")
    with patch(GEN, new=mock):
        assert await enrich_mod.enrich_triage(triage) == []
    mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_enrich_call_arguments():
    mock = AsyncMock(return_value='[{"condition":"Flu"}]')
    with patch(GEN, new=mock):
        await enrich_mod.enrich_triage(TRIAGE)
    mock.assert_awaited_once()
    kw = mock.await_args.kwargs
    assert kw["model"] == settings.MEDGEMMA_MODEL
    assert kw["json_mode"] is True
    assert kw["think"] is False
    assert kw["options"] == {"temperature": 0.1, "num_ctx": 4096, "num_predict": 2048}


@pytest.mark.asyncio
@pytest.mark.parametrize("text", ["", "  "])
async def test_enrich_empty_text_returns_empty(text):
    with patch(GEN, new=AsyncMock(return_value=text)):
        assert await enrich_mod.enrich_triage(TRIAGE) == []
