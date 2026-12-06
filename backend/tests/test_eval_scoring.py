import json
from pathlib import Path

from scripts.eval_scoring import (
    score_image_case,
    score_triage,
    summarize_image,
)

CASES_FILE = Path(__file__).resolve().parent.parent / "scripts" / "eval_data" / "triage_cases.json"

ZOSTER = (
    "Category: SKIN\n\nObservations:\nClustered vesicles on erythematous base.\n\n"
    "Visual Impression:\n1. Herpes zoster — dermatomal vesicles.\n\n"
    "Confidence: HIGH\nConfidence Basis: Classic dermatomal pattern."
)
WOUND = (
    "Category: WOUND\n\nObservations:\nLaceration with clean edges.\n\n"
    "Visual Impression:\n1. Laceration — linear clean edges.\n\n"
    "Confidence: MEDIUM\nConfidence Basis: Adequate image."
)


def test_score_triage_counts():
    r = score_triage([
        {"id": "a", "expected": "RED", "actual": "RED"},
        {"id": "b", "expected": "RED", "actual": "YELLOW"},
        {"id": "c", "expected": "YELLOW", "actual": "RED"},
        {"id": "d", "expected": "GREEN", "actual": "GREEN"},
    ])
    assert r["n"] == 4
    assert r["accuracy"] == 0.5
    assert r["under_triage"] == 1
    assert r["over_triage"] == 1
    assert r["red_missed"] == 1


def test_score_triage_empty():
    r = score_triage([])
    assert r["n"] == 0
    assert r["accuracy"] == 0.0


def test_score_image_case_hit():
    r = score_image_case(ZOSTER, "skin", ["herpes zoster"])
    assert r["category_match"] is True
    assert r["condition_hit"] is True


def test_score_image_case_miss():
    r = score_image_case(WOUND, "SKIN", ["herpes zoster"])
    assert r["category_match"] is False
    assert r["condition_hit"] is False


def test_summarize_image_rates():
    good = {"category_match": True, "condition_hit": True, "confidence": "HIGH"}
    bad = {"category_match": False, "condition_hit": False, "confidence": "LOW"}
    s = summarize_image([good, bad])
    assert s["n"] == 2
    assert s["category_rate"] == 0.5
    assert s["condition_rate"] == 0.5
    assert summarize_image([]) == {"n": 0, "category_rate": 0.0, "condition_rate": 0.0}


def test_triage_cases_file_valid():
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    assert len(cases) >= 20
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids))
    assert all(c["expected_level"] in {"RED", "YELLOW", "GREEN"} for c in cases)
    assert all(isinstance(c["signed_off"], bool) for c in cases)
    assert sum(c["expected_level"] == "RED" for c in cases) >= 6


from scripts.eval_scoring import (  # noqa: E402
    IMAGE_FALLBACK_TEXT,
    summarize_image_records,
    summarize_triage_records,
)


def test_triage_records_exclude_errors_and_fallbacks():
    s = summarize_triage_records([
        {"id": "a", "expected": "RED", "actual": "RED"},
        {"id": "b", "expected": "YELLOW", "actual": None, "error": "boom"},
        {"id": "c", "expected": "RED", "actual": "YELLOW", "is_fallback": True},
        {"id": "d", "expected": "GREEN", "actual": None},
    ])
    assert s["n"] == 1 and s["accuracy"] == 1.0 and s["red_missed"] == 0
    assert s["errors"] == 2 and s["fallbacks"] == 1


def test_triage_outage_only_run():
    recs = [{"id": str(i), "expected": "RED", "actual": None, "error": "down"} for i in range(3)]
    s = summarize_triage_records(recs)
    assert s["n"] == 0 and s["accuracy"] == 0.0 and s["errors"] == 3 and s["red_missed"] == 0


def test_image_records_exclude_errors():
    good = {"score": {"category_match": True, "condition_hit": True, "confidence": "HIGH"}, "findings": "x"}
    err = {"score": None, "error": "model not found"}
    fb = {"score": {"category_match": False, "condition_hit": False, "confidence": None},
          "findings": IMAGE_FALLBACK_TEXT}
    s = summarize_image_records([good, err, fb])
    assert s == {"n": 1, "category_rate": 1.0, "condition_rate": 1.0, "errors": 2}


def test_triage_exit_code():
    from scripts.eval_scoring import triage_exit_code
    assert triage_exit_code({"errors": 1, "n": 3}, 4) == 1
    assert triage_exit_code({"errors": 0, "n": 0}, 4) == 1
    assert triage_exit_code({"errors": 0, "n": 0}, 0) == 0
    assert triage_exit_code({"errors": 0, "n": 3}, 4) == 0
