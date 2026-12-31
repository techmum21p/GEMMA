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


# ---- image_service (Stage 0) ----
import base64

from app.services import image_service

IMG_GEN = "app.services.image_service.medgemma_client.generate"
IMG_FALLBACK = "Hindi ma-analyze ang larawan. Mangyaring ilarawan ng BHW ang nakita."


@pytest.fixture
def fake_jpg(tmp_path):
    p = tmp_path / "photo.jpg"
    p.write_bytes(b"\xff\xd8\xff\xe0fakejpgbytes")
    return p


@pytest.mark.asyncio
async def test_image_returns_findings(fake_jpg):
    mock = AsyncMock(return_value="Category: SKIN\nObservations: red")
    with patch(IMG_GEN, new=mock):
        out = await image_service.analyze_image(str(fake_jpg), "sugat")
    assert out == "Category: SKIN\nObservations: red"
    kw = mock.await_args.kwargs
    assert kw["images"] == [base64.b64encode(fake_jpg.read_bytes()).decode()]
    assert kw["think"] is False
    assert kw["options"] == {"temperature": 0.1}


@pytest.mark.asyncio
async def test_image_model_precedence(fake_jpg, monkeypatch):
    mock = AsyncMock(return_value="ok")
    with patch(IMG_GEN, new=mock):
        monkeypatch.setattr(settings, "MEDGEMMA_IMAGE_MODEL", "img-m")
        await image_service.analyze_image(str(fake_jpg), "c")
        assert mock.await_args.kwargs["model"] == "img-m"
        monkeypatch.setattr(settings, "MEDGEMMA_IMAGE_MODEL", "")
        await image_service.analyze_image(str(fake_jpg), "c")
        assert mock.await_args.kwargs["model"] == settings.MEDGEMMA_MODEL
        monkeypatch.setattr(settings, "MEDGEMMA_IMAGE_MODEL", "img-m")
        await image_service.analyze_image(str(fake_jpg), "c", model="x")
        assert mock.await_args.kwargs["model"] == "x"


@pytest.mark.asyncio
async def test_image_missing_file_returns_fallback(tmp_path):
    mock = AsyncMock(return_value="ok")
    with patch(IMG_GEN, new=mock):
        out = await image_service.analyze_image(str(tmp_path / "nope.jpg"), "c")
    assert out == IMG_FALLBACK
    mock.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("exc", [httpx.ConnectError("x"), ValueError("x")])
async def test_image_generate_error_returns_fallback(fake_jpg, exc):
    with patch(IMG_GEN, new=AsyncMock(side_effect=exc)):
        assert await image_service.analyze_image(str(fake_jpg), "c") == IMG_FALLBACK
