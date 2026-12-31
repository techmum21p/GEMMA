"""Evaluation CLI. Run from backend/: python -m scripts.eval_medgemma2 <images|triage|second-opinion> ..."""
import argparse
import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from scripts.eval_scoring import (
    IMAGE_FALLBACK_TEXT,
    score_image_case,
    score_second_opinion,
    second_opinion_gate,
    summarize_image_records,
    triage_exit_code,
    summarize_triage_records,
)

DATA_DIR = Path(__file__).resolve().parent / "eval_data"
OUT_DIR = Path(__file__).resolve().parent / "eval_out"


def _write_output(prefix: str, payload: dict) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{prefix}-{datetime.now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def _load(name: str) -> list[dict]:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


async def _run_images(models: list[str], cases_file: str = "image_cases.json") -> int:
    cases = _load(cases_file)
    if not cases:
        print("No image cases found in scripts/eval_data/image_cases.json. "
              "Add entries (see scripts/eval_data/README.md) and re-run.")
        return 0
    from app.services.image_service import analyze_image

    report: dict = {}
    for model in models:
        details = []
        for case in cases:
            rec: dict = {"id": case["id"]}
            try:
                findings = await analyze_image(case["path"], case["chief_complaint"], model=model)
                if findings.strip() == IMAGE_FALLBACK_TEXT:
                    rec["error"] = "analyze_image returned its failure fallback"
                else:
                    rec["findings"] = findings
                    rec["score"] = score_image_case(findings, case["expected_category"], case["expected_conditions"])
            except Exception as exc:
                rec["error"] = str(exc)
            details.append(rec)
        report[model] = {"summary": summarize_image_records(details), "cases": details}

    print(f"{'model':<20}{'n':>4}{'category':>10}{'condition':>11}{'errors':>8}")
    total_errors = 0
    for model, r in report.items():
        s = r["summary"]
        total_errors += s["errors"]
        print(f"{model:<20}{s['n']:>4}{s['category_rate']:>10.2f}{s['condition_rate']:>11.2f}{s['errors']:>8}")
    print(f"Wrote {_write_output('images', report)}")
    if total_errors:
        print(f"ERROR: {total_errors} image case(s) failed and were excluded from rates.", file=sys.stderr)
    return 1 if total_errors else 0


async def _run_triage(limit: int | None, cases_file: str = "triage_cases.json") -> int:
    from app.services.triage_service import run_triage

    cases = _load(cases_file)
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
        rec = {"id": case["id"], "expected": case["expected_level"], "actual": None}
        try:
            out = await run_triage(patient)
            level = out.get("triage_level")
            if level:
                rec["actual"] = level
                rec["is_fallback"] = bool(out.get("is_fallback"))
            else:
                rec["error"] = "missing triage_level in result"
        except Exception as exc:
            rec["error"] = str(exc)
        results.append(rec)
        status = f"ERROR {rec['error']}" if rec.get("error") else f"actual={rec['actual']}" + (" (fallback)" if rec.get("is_fallback") else "")
        print(f"  {case['id']:<26} expected={case['expected_level']:<7} {status}")

    summary = summarize_triage_records(results)
    print(json.dumps(summary, indent=2))
    print(f"Wrote {_write_output('triage', {'summary': summary, 'results': results})}")
    if summary['errors'] or summary['fallbacks']:
        print(f"WARNING: {summary['errors']} error(s) and {summary['fallbacks']} fallback(s) excluded from accuracy (scored {summary['n']} of {len(results)}).", file=sys.stderr)
    code = triage_exit_code(summary, len(results))
    if code and not summary['errors']:
        print("ERROR: no cases were scored (all fell back); is Ollama reachable?", file=sys.stderr)
    return code


def _newest_baseline() -> Path | None:
    for path in sorted(OUT_DIR.glob("triage-*.json"), reverse=True):
        try:
            if "results" in json.loads(path.read_text(encoding="utf-8")):
                return path
        except (OSError, ValueError):
            continue
    return None


async def _run_second_opinion(baseline_arg: str | None) -> int:
    from app.services.second_opinion_service import LEVEL_ORDER, get_second_opinion

    baseline_path = Path(baseline_arg) if baseline_arg else _newest_baseline()
    if baseline_path is None or not baseline_path.exists():
        print("ERROR: no baseline triage file found (run the triage subcommand first or pass --baseline).", file=sys.stderr)
        return 1
    baseline = {r["id"]: r for r in json.loads(baseline_path.read_text(encoding="utf-8"))["results"]}
    cases = [c for c in _load("triage_cases.json") if c.get("signed_off")]
    print(f"Baseline: {baseline_path}")

    records, skipped = [], 0
    print(f"  {'id':<26}{'expected':<9}{'gemma4':<8}{'medgemma2':<10}")
    for case in cases:
        base = baseline.get(case["id"])
        if not base or base.get("error") or base.get("is_fallback") or base.get("actual") not in LEVEL_ORDER:
            skipped += 1
            print(f"  {case['id']:<26}skipped (no scored baseline record)")
            continue
        patient = {
            "chief_complaint": case["chief_complaint"], "age": case["age"], "sex": case["sex"],
            "bp": case["bp"], "temperature": case["temperature"], "heart_rate": None, "spo2": None,
            "followup_answers": None, "initial_assessment": None, "image_findings": None,
        }
        start = time.perf_counter()
        opinion = await get_second_opinion(patient)
        seconds = time.perf_counter() - start
        second = opinion["level"] if opinion else None
        rec = {"id": case["id"], "expected": case["expected_level"], "primary": base["actual"],
               "second": second, "seconds": round(seconds, 2)}
        records.append(rec)
        if second is not None and LEVEL_ORDER[second] > LEVEL_ORDER[rec["primary"]]:
            flag = "ALERT" if LEVEL_ORDER[rec["primary"]] < LEVEL_ORDER[rec["expected"]] else "false alert"
        else:
            flag = "-"
        print(f"  {case['id']:<26}{rec['expected']:<9}{rec['primary']:<8}{str(second):<10}{flag}")

    if skipped:
        print(f"Skipped {skipped} case(s) without a scored baseline record.")
    summary = score_second_opinion(records)
    summary["skipped"] = skipped
    passed = second_opinion_gate(summary)
    print(json.dumps(summary, indent=2))
    print(f"GATE: {'PASS' if passed else 'FAIL'}")
    print(f"Wrote {_write_output('second-opinion', {'baseline': str(baseline_path), 'summary': summary, 'gate_pass': passed, 'results': records})}")
    if not records:
        print("ERROR: nothing was scored.", file=sys.stderr)
        return 1
    return 0 if passed else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="eval_medgemma2")
    sub = p.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("images", help="compare image models")
    pi.add_argument("--models", nargs="+", default=["medgemma:4b", "medgemma2:e4b"])
    pi.add_argument("--cases", default="image_cases.json", help="case file in eval_data/")
    pt = sub.add_parser("triage", help="run Gemma 4 triage over cases")
    pt.add_argument("--limit", type=int, default=None, help="only run the first N cases")
    pt.add_argument("--cases", default="triage_cases.json", help="case file in eval_data/ (e.g. triage_holdout_cases.json)")
    ps = sub.add_parser("second-opinion", help="evaluate the MedGemma 2 second opinion against a triage baseline")
    ps.add_argument("--baseline", default=None, help="triage-*.json baseline (default: newest with results)")
    args = p.parse_args(argv)
    if args.cmd == "images":
        return asyncio.run(_run_images(args.models, args.cases))
    if args.cmd == "second-opinion":
        return asyncio.run(_run_second_opinion(args.baseline))
    return asyncio.run(_run_triage(args.limit, args.cases))


if __name__ == "__main__":
    sys.exit(main())
