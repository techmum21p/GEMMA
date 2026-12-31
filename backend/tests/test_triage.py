import json
import pytest
from unittest.mock import AsyncMock, patch

from app.services.triage_service import _parse_triage_json, _DEFAULT_FOLLOWUP, run_triage
from app.prompts.triage_prompt import TRIAGE_FALLBACK


VALID_RESPONSE = json.dumps({
    "triage_level": "YELLOW",
    "triage_reason": "Malamang na ordinaryong sakit na kailangan ng konsultasyon.",
    "top_conditions": [
        {"rank": 1, "condition": "Flu", "plain_explanation": "Karaniwang lagnat at sipon."},
        {"rank": 2, "condition": "Dengue", "plain_explanation": "Maaaring may dengue kung may pantal."},
        {"rank": 3, "condition": "COVID-19", "plain_explanation": "Posibleng COVID kung may ubo."},
        {"rank": 4, "condition": "Tonsilitis", "plain_explanation": "Masakit na lalamunan."},
        {"rank": 5, "condition": "UTI", "plain_explanation": "Masakit sa pag-ihi."},
    ],
    "followup_questions": [
        "Gaano katagal na ang lagnat?",
        "Mayroon bang pantal sa katawan?",
        "May close contact ka ba sa COVID positive?",
    ],
    "soap_summary": {
        "S": "Lagnat at sipon mula kahapon.",
        "O": "Walang larawan.",
        "A": "Posibleng flu o viral infection.",
        "P": "Konsultahin ang doktor. Magpahinga at uminom ng tubig.",
    },
    "disclaimer": "Para sa kaalaman ng BHW lamang. Hindi ito pagsusuri ng doktor.",
})

SAMPLE_PATIENT = {
    "chief_complaint": "Masakit ang ulo at may lagnat.",
    "age": 35,
    "sex": "F",
    "bp": "120/80",
    "temperature": "38.5",
    "heart_rate": None,
    "spo2": None,
    "image_findings": None,
    "followup_answers": None,
    "initial_assessment": None,
}

CLINICAL_TEXT = """TRIAGE LEVEL: YELLOW
TRIAGE REASON: Kailangan ng konsultasyon ng doktor.

TOP CONDITIONS:
1. Flu | Karaniwang lagnat at sipon.
2. Dengue | Maaaring may dengue kung may pantal.
3. COVID-19 | Posibleng COVID kung may ubo.
4. Tonsilitis | Masakit na lalamunan.
5. UTI | Masakit sa pag-ihi.

FOLLOW-UP QUESTIONS:
1. Gaano katagal na ang lagnat?
2. Mayroon bang pantal sa katawan?
3. May close contact ka ba sa COVID positive?

SOAP NOTE:
S: Lagnat at sipon mula kahapon.
O: BP: 120/80. Temp: 38.5°C.
A: Flu most likely. Consider Dengue and COVID-19.
P: Triage level YELLOW. Refer to clinic for consultation."""


def test_parse_valid_response():
    result = _parse_triage_json(VALID_RESPONSE)
    assert result["triage_level"] == "YELLOW"
    assert len(result["top_conditions"]) == 5
    assert "soap_summary" in result


def test_parse_invalid_triage_level():
    bad = json.loads(VALID_RESPONSE)
    bad["triage_level"] = "PURPLE"
    with pytest.raises(ValueError, match="Invalid triage level"):
        _parse_triage_json(json.dumps(bad))


def test_parse_missing_keys():
    # New parser fills missing fields with safe defaults rather than raising.
    result = _parse_triage_json('{"triage_level": "RED"}')
    assert result["triage_level"] == "RED"
    assert result["top_conditions"] == []
    assert result["followup_questions"] == list(_DEFAULT_FOLLOWUP)


def test_parse_markdown_wrapped():
    wrapped = f"```json\n{VALID_RESPONSE}\n```"
    result = _parse_triage_json(wrapped)
    assert result["triage_level"] == "YELLOW"


@pytest.mark.asyncio
async def test_run_triage_success():
    with patch("app.services.triage_service._call_gemma", new=AsyncMock(return_value=VALID_RESPONSE)):
        result = await run_triage(SAMPLE_PATIENT)
        assert result["triage_level"] in {"RED", "YELLOW", "GREEN"}
        assert len(result["top_conditions"]) == 5


@pytest.mark.asyncio
async def test_run_triage_fallback_on_error():
    with patch(
        "app.services.triage_service._call_gemma",
        new=AsyncMock(side_effect=Exception("Ollama unreachable")),
    ):
        result = await run_triage(SAMPLE_PATIENT)
        assert result["triage_level"] == "YELLOW"
        assert result.get("is_fallback") is True


# ── New tests for _build_fallback_with_patient_data ──
from app.services.triage_service import _build_fallback_with_patient_data

SAMPLE_PATIENT_DATA = {
    "chief_complaint": "Masakit ang ulo at may lagnat.",
    "age": 35,
    "sex": "F",
    "bp": "130/85",
    "temperature": "38.5",
    "heart_rate": "92",
    "spo2": None,
    "followup_answers": None,
    "initial_assessment": None,
    "image_findings": None,
}


def test_build_fallback_includes_is_fallback_flag():
    result = _build_fallback_with_patient_data(SAMPLE_PATIENT_DATA)
    assert result["is_fallback"] is True


def test_build_fallback_triage_level_is_yellow():
    result = _build_fallback_with_patient_data(SAMPLE_PATIENT_DATA)
    assert result["triage_level"] == "YELLOW"


def test_build_fallback_soap_contains_chief_complaint():
    result = _build_fallback_with_patient_data(SAMPLE_PATIENT_DATA)
    assert "Masakit ang ulo at may lagnat." in result["soap_summary"]["S"]


def test_build_fallback_soap_o_contains_vitals():
    result = _build_fallback_with_patient_data(SAMPLE_PATIENT_DATA)
    assert "130/85" in result["soap_summary"]["O"]
    assert "38.5" in result["soap_summary"]["O"]


def test_build_fallback_soap_a_mentions_manual():
    result = _build_fallback_with_patient_data(SAMPLE_PATIENT_DATA)
    assert "manually" in result["soap_summary"]["A"].lower()


def test_build_fallback_with_no_vitals():
    sparse = {
        "chief_complaint": "Nahihilo.",
        "age": None,
        "sex": None,
        "bp": None,
        "temperature": None,
        "heart_rate": None,
        "spo2": None,
        "followup_answers": None,
        "initial_assessment": None,
        "image_findings": None,
    }
    result = _build_fallback_with_patient_data(sparse)
    assert result["is_fallback"] is True
    assert "Nahihilo." in result["soap_summary"]["S"]


# ── New tests for run_fallback_stress_test ──
from app.services.triage_service import run_fallback_stress_test


@pytest.mark.asyncio
async def test_stress_test_returns_fallback_shape():
    result = await run_fallback_stress_test(SAMPLE_PATIENT_DATA)
    assert result["is_fallback"] is True
    assert result["triage_level"] == "YELLOW"
    assert "soap_summary" in result
    assert "Masakit ang ulo at may lagnat." in result["soap_summary"]["S"]


@pytest.mark.asyncio
async def test_stress_test_parser_chain_fires():
    """Verify the broken string actually exercises _parse_triage_json before fallback."""
    from app.services import triage_service
    import unittest.mock as mock

    original = triage_service._parse_triage_json
    called_with = []

    def spy(raw):
        called_with.append(raw)
        return original(raw)

    with mock.patch.object(triage_service, '_parse_triage_json', side_effect=spy):
        result = await run_fallback_stress_test(SAMPLE_PATIENT_DATA)

    assert len(called_with) == 1
    assert "BANANA" in called_with[0]
    assert result["is_fallback"] is True


# ── New tests for POST /api/triage/test-fallback endpoint ──
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_test_fallback_endpoint_returns_is_fallback():
    res = client.post("/api/triage/test-fallback", json={
        "chief_complaint": "Nahihilo.",
        "age": 40,
        "sex": "M",
        "bp": "140/90",
        "temperature": "37.2",
        "heart_rate": None,
        "spo2": None,
    })
    assert res.status_code == 200
    data = res.json()
    assert data["is_fallback"] is True
    assert data["triage_level"] == "YELLOW"
    assert "Nahihilo." in data["soap_summary"]["S"]


def test_test_fallback_endpoint_empty_body():
    res = client.post("/api/triage/test-fallback", json={
        "chief_complaint": "Walang nabanggit."
    })
    assert res.status_code == 200
    assert res.json()["is_fallback"] is True


@pytest.mark.asyncio
async def test_triage_stages_use_configured_temperature(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "GEMMA_TEMPERATURE", 0.2, raising=False)
    mock = AsyncMock(return_value=VALID_RESPONSE)
    with patch("app.services.triage_service._call_gemma", new=mock), \
         patch("app.services.enrichment_cache.prefetch"):
        await run_triage(dict(SAMPLE_PATIENT))
        await run_triage({**SAMPLE_PATIENT, "followup_answers": {"q": "a"}})
    assert mock.await_count == 2
    for call in mock.await_args_list:
        assert call.kwargs["temperature"] == 0.2


# ── Infant age 0 must reach the model and the fallback note ─────────────────

def test_patient_context_keeps_age_zero_for_infants():
    from app.prompts.triage_prompt import build_patient_context
    ctx = build_patient_context({"chief_complaint": "lagnat at ayaw dumede", "age": 0, "sex": "M"})
    assert "Age: 0 years old" in ctx
    assert "infant" in ctx.lower()


def test_patient_context_omits_age_when_missing():
    from app.prompts.triage_prompt import build_patient_context
    assert "Age:" not in build_patient_context({"chief_complaint": "ubo", "age": None})


def test_fallback_soap_keeps_age_zero():
    from app.services.triage_service import _build_fallback_with_patient_data
    result = _build_fallback_with_patient_data({"chief_complaint": "lagnat", "age": 0, "sex": "F"})
    assert "Age: 0" in result["soap_summary"]["O"]
    assert result["is_fallback"] is True


def test_fallback_soap_omits_age_when_missing():
    from app.services.triage_service import _build_fallback_with_patient_data
    result = _build_fallback_with_patient_data({"chief_complaint": "lagnat", "age": None})
    assert "Age" not in result["soap_summary"]["O"]


def test_build_patient_data_keeps_age_zero_from_form():
    from app.api.routes.triage import _build_patient_data
    assert _build_patient_data("lagnat", age="0")["age"] == 0
    assert _build_patient_data("lagnat", age="")["age"] is None
