"""Evaluation CLI. Run from backend/: python -m scripts.eval_medgemma2 <images|triage> ..."""
import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

from scripts.eval_scoring import score_image_case, score_triage, summarize_image

DATA_DIR = Path(__file__).resolve().parent / "eval_data"
OUT_DIR = Path(__file__).resolve().parent / "eval_out"


def _write_output(prefix: str, payload: dict) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{prefix}-{datetime.now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def _load(name: str) -> list[dict]:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


async def _run_images(models: list[str]) -> int:
    cases = _load("image_cases.json")
    if not cases:
        print("No image cases found in scripts/eval_data/image_cases.json. "
              "Add entries (see scripts/eval_data/README.md) and re-run.")
        return 0
    from app.services.image_service import analyze_image

    report: dict = {}
    for model in models:
        scores, details = [], []
        for case in cases:
            try:
                findings = await analyze_image(case["path"], case["chief_complaint"], model=model)
                score = score_image_case(findings, case["expected_category"], case["expected_conditions"])
            except Exception as exc:  # keep going; record the failure
                findings, score = f"ERROR: {exc}", {"category_match": False, "condition_hit": False, "confidence": None}
            scores.append(score)
            details.append({"id": case["id"], "score": score, "findings": findings})
        report[model] = {"summary": summarize_image(scores), "cases": details}

    print(f"{'model':<20}{'n':>4}{'category':>10}{'condition':>11}")
    for model, r in report.items():
        s = r["summary"]
        print(f"{model:<20}{s['n']:>4}{s['category_rate']:>10.2f}{s['condition_rate']:>11.2f}")
    print(f"Wrote {_write_output('images', report)}")
    return 0


async def _run_triage(limit: int | None) -> int:
    from app.services.triage_service import run_triage

    cases = _load("triage_cases.json")
    if limit is not None:
        cases = cases[:limit]
    unsigned = sum(not c.get("signed_off") for c in cases)
    if unsigned:
        print(f"WARNING: {unsigned} of {len(cases)} cases are not signed off by a clinician (provisional).")

    results = []
    for case in cases:
        patient = {
            "chief_complaint": case["chief_complaint"], "age": case["age"], "sex": case["sex"],
            "bp": case["bp"], "temperature": case["temperature"], "heart_rate": None, "spo2": None,
            "followup_answers": None, "initial_assessment": None, "image_findings": None,
        }
        try:
            actual = (await run_triage(patient)).get("triage_level", "YELLOW")
        except Exception as exc:
            print(f"  {case['id']}: ERROR {exc}", file=sys.stderr)
            actual = "YELLOW"
        results.append({"id": case["id"], "expected": case["expected_level"], "actual": actual})
        print(f"  {case['id']:<26} expected={case['expected_level']:<7} actual={actual}")

    summary = score_triage(results)
    print(json.dumps(summary, indent=2))
    print(f"Wrote {_write_output('triage', {'summary': summary, 'results': results})}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="eval_medgemma2")
    sub = p.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("images", help="compare image models")
    pi.add_argument("--models", nargs="+", default=["medgemma:4b", "medgemma2:e4b"])
    pt = sub.add_parser("triage", help="run Gemma 4 triage over cases")
    pt.add_argument("--limit", type=int, default=None, help="only run the first N cases")
    args = p.parse_args(argv)
    if args.cmd == "images":
        return asyncio.run(_run_images(args.models))
    return asyncio.run(_run_triage(args.limit))


if __name__ == "__main__":
    sys.exit(main())
