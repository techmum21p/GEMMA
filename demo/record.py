"""Record real GEMMA responses for the static demo.

Start the app on a fresh demo database first, then run this from the repo root:
    cd backend && DATABASE_URL=sqlite+aiosqlite:///./demo.db uvicorn main:app --port 8001
    python demo/record.py
"""
import json
import logging
import shutil
import sys
import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8001"
DEMO = Path(__file__).resolve().parent
IMAGES = DEMO.parent / "backend" / "scripts" / "eval_data"
OUT = DEMO / "recordings"
log = logging.getLogger("record")


def form(case: dict) -> dict:
    return {
        "chief_complaint": case["complaint"], "bp": case["bp"], "temperature": case["temp"],
        "heart_rate": case["hr"], "spo2": case["spo2"], "age": str(case["age"]),
        "sex": case["sex"], "image_findings": "",
    }


def photo_path(case: dict) -> Path:
    return IMAGES / "images" / f"{case['photo']}.jpg"


def first_pass(client: httpx.Client, case: dict) -> dict:
    data = form(case) | {"followup_answers": "{}"}
    if case.get("photo"):
        with photo_path(case).open("rb") as fh:
            res = client.post("/api/triage/image", data=data, files={"image": ("photo.jpg", fh)})
    else:
        res = client.post("/api/triage", data=data)
    initial = res.raise_for_status().json()
    if initial.get("is_fallback"):
        raise RuntimeError(f"{case['key']}: model returned a fallback, re-run")
    return initial


def record_case(client: httpx.Client, shift_id: str, case: dict, initial: dict | None) -> dict:
    """Record one patient. A given `initial` is reused so its questions stay the same."""
    initial = initial or first_pass(client, case)
    answers = dict(zip(initial.get("followup_questions", []), case["answers"]))
    refined = client.post("/api/triage", data=form(case) | {
        "followup_answers": json.dumps(answers),
        "image_findings": initial.get("image_findings") or "",
        "initial_assessment": json.dumps({k: initial.get(k) for k in (
            "triage_level", "triage_reason", "top_conditions", "soap_summary")}),
    }).raise_for_status().json()
    patient = client.post("/api/patients", json={
        "shift_id": shift_id, "name": case["name"], "age": case["age"], "sex": case["sex"],
        "address": "Sample only", "bp": case["bp"] or None, "temperature": case["temp"],
        "heart_rate": case["hr"], "spo2": case["spo2"], "chief_complaint": case["complaint"],
        "image_path": initial.get("image_path"), "image_findings": initial.get("image_findings"),
        "followup_qa": answers, "triage_level": refined["triage_level"],
        "triage_reason": refined.get("triage_reason"), "top_conditions": refined["top_conditions"],
        "followup_questions": [], "soap_notes": json.dumps(refined["soap_summary"]),
    }).raise_for_status().json()
    for _ in range(100):
        if client.get(f"/api/export/enrichment-status/{patient['id']}").json().get("ready"):
            break
        time.sleep(3)
    pdf = client.get(f"/api/export/pdf/{patient['id']}").raise_for_status()
    (OUT / "pdf" / f"{patient['id']}.pdf").write_bytes(pdf.content)
    return {"case": case, "initial": initial, "refined": refined, "patient": patient}


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    cases = json.loads((DEMO / "cases.json").read_text(encoding="utf-8"))
    (OUT / "pdf").mkdir(parents=True, exist_ok=True)
    (OUT / "photos").mkdir(exist_ok=True)
    # --reuse-initial keeps earlier first answers (and their follow-up questions).
    saved = {}
    if "--reuse-initial" in sys.argv:
        old = json.loads((OUT / "recordings.json").read_text(encoding="utf-8"))["samples"]
        saved = {s["case"]["key"]: s["initial"] for s in old if not s["case"].get("photo")}
    with httpx.Client(base_url=BASE, timeout=600) as client:
        shift = client.post("/api/shifts/start", json={
            "bhw_name": "Demo BHW", "coordinator_email": ""}).raise_for_status().json()
        recorded = []
        for case in cases:
            log.info("recording %s", case["key"])
            recorded.append(record_case(client, shift["id"], case, saved.get(case["key"])))
            if case.get("photo"):
                shutil.copy(photo_path(case), OUT / "photos" / f"{case['photo']}.jpg")
        excel = client.get(f"/api/export/excel/{shift['id']}").raise_for_status()
        (OUT / "shift.xlsx").write_bytes(excel.content)
    photos = json.loads((IMAGES / "image_cases.json").read_text(encoding="utf-8"))
    credits = [f"{p['id']}: {p.get('author', '')} ({p.get('license', '')}) {p.get('source', '')}"
               for p in photos if any(c.get("photo") == p["id"] for c in cases)]
    (OUT / "recordings.json").write_text(
        json.dumps({"samples": recorded, "credits": credits}, indent=1, ensure_ascii=False),
        encoding="utf-8")


if __name__ == "__main__":
    main()
