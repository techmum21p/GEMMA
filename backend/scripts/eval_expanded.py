"""Resumable Gemma 4 triage + MedGemma 2 second opinion over the expanded set.

Run from backend/: python -m scripts.eval_expanded
Optional argument: output file name. One JSON line is appended per case; re-running skips cases already scored.
"""
import asyncio
import json
import sys
import time
from pathlib import Path

from app.services.second_opinion_service import get_second_opinion
from app.services.triage_service import run_triage

HERE = Path(__file__).parent
CASES = HERE / "eval_data" / "triage_expanded_cases.json"
OUT = HERE / "eval_out" / (sys.argv[1] if len(sys.argv) > 1 else "expanded-results.jsonl")


async def main() -> None:
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    OUT.parent.mkdir(exist_ok=True)
    done = set()
    if OUT.exists():
        done = {json.loads(line)["id"] for line in OUT.read_text(encoding="utf-8").splitlines()}
    for i, case in enumerate(cases, 1):
        if case["id"] in done:
            continue
        patient = {k: case[k] for k in (
            "chief_complaint", "age", "sex", "bp", "temperature", "heart_rate", "spo2")}
        patient |= {"followup_answers": None, "initial_assessment": None, "image_findings": None}
        start = time.perf_counter()
        out = await run_triage(dict(patient))
        primary_s = time.perf_counter() - start
        opinion = None if out.get("is_fallback") else await get_second_opinion(patient)
        rec = {
            "id": case["id"], "expected": case["expected_level"],
            "actual": out.get("triage_level"), "is_fallback": bool(out.get("is_fallback")),
            "second": opinion["level"] if opinion else None,
            "seconds": round(primary_s, 1), "output": out,
        }
        with OUT.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"[{i}/{len(cases)}] {case['id']} expected={rec['expected']} "
              f"actual={rec['actual']} second={rec['second']} {rec['seconds']}s", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
