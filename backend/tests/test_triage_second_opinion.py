from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

BASE_RESULT = {
    "triage_level": "YELLOW",
    "triage_reason": "Kailangan ng konsultasyon.",
    "top_conditions": [
        {"rank": i, "condition": f"C{i}", "plain_explanation": "x"} for i in range(1, 6)
    ],
    "followup_questions": ["q1", "q2", "q3"],
    "soap_summary": {"S": "s", "O": "o", "A": "a", "P": "p"},
    "disclaimer": "Para sa kaalaman ng BHW lamang. Hindi ito pagsusuri ng doktor.",
    "is_fallback": False,
}

FORM = {"chief_complaint": "Chest pain"}


def _result(**extra):
    return {**BASE_RESULT, **extra}


def test_triage_response_includes_second_opinion():
    opinion = {"level": "RED", "reason": "Possible ACS.", "relation": "second_higher", "flag": True}

    async def fake_attach(patient_data, result, timeout=60.0):
        result["second_opinion"] = opinion
        return result

    with patch("app.api.routes.triage.run_triage", AsyncMock(return_value=_result())), \
         patch("app.api.routes.triage.attach_second_opinion", side_effect=fake_attach):
        r = client.post("/api/triage", data=FORM)
    assert r.status_code == 200
    body = r.json()
    assert body["second_opinion"]["flag"] is True
    assert body["second_opinion"]["level"] == "RED"
    assert body["triage_level"] == "YELLOW"


def test_triage_response_without_second_opinion():
    async def fake_attach(patient_data, result, timeout=60.0):
        result["second_opinion"] = None
        return result

    with patch("app.api.routes.triage.run_triage", AsyncMock(return_value=_result())), \
         patch("app.api.routes.triage.attach_second_opinion", side_effect=fake_attach):
        r = client.post("/api/triage", data=FORM)
    assert r.status_code == 200
    assert r.json()["second_opinion"] is None


def test_attach_called_after_run_triage_with_patient_data():
    run = AsyncMock(return_value=_result())
    attach = AsyncMock(side_effect=lambda pd, res, timeout=60.0: res)
    with patch("app.api.routes.triage.run_triage", run), \
         patch("app.api.routes.triage.attach_second_opinion", attach):
        r = client.post("/api/triage", data=FORM)
    assert r.status_code == 200
    assert attach.await_count == 1
    assert attach.await_args.args[0] is run.await_args.args[0]


def test_image_route_calls_attach():
    attach = AsyncMock(side_effect=lambda pd, res, timeout=60.0: res)
    with patch("app.api.routes.triage.analyze_image", AsyncMock(return_value="rash")), \
         patch("app.api.routes.triage.run_triage", AsyncMock(return_value=_result())), \
         patch("app.api.routes.triage.attach_second_opinion", attach):
        r = client.post("/api/triage/image", data=FORM, files={"image": ("a.jpg", b"x", "image/jpeg")})
    assert r.status_code == 200
    assert attach.await_count == 1


def test_second_opinion_failure_does_not_break_route():
    with patch("app.api.routes.triage.run_triage", AsyncMock(return_value=_result())), \
         patch("app.services.second_opinion_service.generate", AsyncMock(side_effect=RuntimeError("boom"))):
        r = client.post("/api/triage", data=FORM)
    assert r.status_code == 200
    body = r.json()
    assert body["triage_level"] == "YELLOW"
    assert body["second_opinion"] is None


def test_refined_call_still_returns_second_opinion():
    import json as _json
    opinion = {"level": "RED", "reason": "r", "relation": "second_higher", "flag": True}

    async def fake_attach(patient_data, result, timeout=60.0):
        result["second_opinion"] = opinion
        return result

    run = AsyncMock(return_value=_result(followup_questions=[]))
    initial = {"triage_level": "YELLOW", "triage_reason": "x", "top_conditions": [], "soap_summary": {}}
    with patch("app.api.routes.triage.run_triage", run), \
         patch("app.api.routes.triage.attach_second_opinion", side_effect=fake_attach):
        r = client.post("/api/triage", data={
            "chief_complaint": "Chest pain",
            "followup_answers": _json.dumps({"q": "a"}),
            "initial_assessment": _json.dumps(initial),
        })
    assert r.status_code == 200
    assert run.await_args.args[0]["initial_assessment"] == initial
    assert r.json()["second_opinion"]["flag"] is True
    assert r.json()["triage_level"] == "YELLOW"


def test_second_opinion_render_js_logic():
    import re, shutil, subprocess
    from pathlib import Path
    if not shutil.which("node"):
        pytest.skip("node not available")
    src = (Path(__file__).resolve().parents[2] / "frontend/static/js/app.js").read_text()
    fn = re.search(r"function renderSecondOpinion.*?\n}\n", src, re.S).group(0)
    script = """
const els={};
for(const id of ['second-opinion','summary-second-opinion']){
  for(const k of ['-notice','-level','-reason']){
    const e={cls:new Set(['hidden']),textContent:''};
    e.classList={toggle(c,f){f?e.cls.add(c):e.cls.delete(c)}};
    els[id+k]=e;
  }
}
const document={getElementById:id=>els[id]};
""" + fn + """
const out=[];
for(const p of ['','summary-']){
  const n=els[p+'second-opinion-notice'], l=els[p+'second-opinion-level'], r=els[p+'second-opinion-reason'];
  renderSecondOpinion({second_opinion:{flag:true,level:'RED',reason:'x'.repeat(500)}},p);
  out.push(!n.cls.has('hidden') && l.textContent==='RED' && r.textContent.length===300);
  renderSecondOpinion({second_opinion:{flag:true,level:'RED',reason:'r'},is_fallback:true},p);
  out.push(n.cls.has('hidden') && l.textContent==='' && r.textContent==='');
  renderSecondOpinion({second_opinion:{flag:true,level:'RED',reason:'r'}},p);
  renderSecondOpinion({second_opinion:{flag:false,level:'YELLOW',reason:'r'}},p);
  out.push(n.cls.has('hidden') && l.textContent==='');
  renderSecondOpinion({second_opinion:{flag:true,level:'RED',reason:'r'}},p);
  renderSecondOpinion(null,p);
  out.push(n.cls.has('hidden') && r.textContent==='');
}
console.log(JSON.stringify(out));
"""
    res = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    assert res.stdout.strip() == "[true,true,true,true,true,true,true,true]"


def test_slow_second_opinion_route_keeps_level():
    import asyncio

    async def slow(_patient):
        await asyncio.sleep(1)
        return {"level": "RED", "reason": "r"}

    real = __import__("app.services.second_opinion_service", fromlist=["x"]).attach_second_opinion

    async def short_attach(patient_data, result, timeout=60.0):
        return await real(patient_data, result, timeout=0.05)

    with patch("app.api.routes.triage.run_triage", AsyncMock(return_value=_result())), \
         patch("app.services.second_opinion_service.get_second_opinion", new=slow), \
         patch("app.api.routes.triage.attach_second_opinion", side_effect=short_attach):
        r = client.post("/api/triage", data=FORM)
    assert r.status_code == 200
    assert r.json()["triage_level"] == "YELLOW"
    assert r.json()["second_opinion"] is None
