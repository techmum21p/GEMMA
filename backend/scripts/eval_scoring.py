"""Pure scoring helpers for the MedGemma 2 evaluation harness (no I/O)."""
from app.prompts.triage_prompt import _parse_medgemma_findings
from app.services.image_service import IMAGE_FALLBACK_TEXT

_SEVERITY = {"GREEN": 0, "YELLOW": 1, "RED": 2}


def score_image_case(findings: str, expected_category: str, expected_conditions: list[str]) -> dict:
    parsed = _parse_medgemma_findings(findings)
    category = (parsed.get("category") or "").strip().lower()
    impression = (parsed.get("visual_impression") or "").lower()
    return {
        "category_match": category == expected_category.strip().lower(),
        "condition_hit": any(c.strip().lower() in impression for c in expected_conditions if c.strip()),
        "confidence": parsed.get("confidence"),
    }


def summarize_image(scores: list[dict]) -> dict:
    n = len(scores)
    if n == 0:
        return {"n": 0, "category_rate": 0.0, "condition_rate": 0.0}
    return {
        "n": n,
        "category_rate": sum(s["category_match"] for s in scores) / n,
        "condition_rate": sum(s["condition_hit"] for s in scores) / n,
    }


def score_triage(results: list[dict]) -> dict:
    n = len(results)
    correct = under = over = red_missed = 0
    for r in results:
        e, a = _SEVERITY[r["expected"]], _SEVERITY[r["actual"]]
        if a == e:
            correct += 1
        elif a < e:
            under += 1
            if r["expected"] == "RED":
                red_missed += 1
        else:
            over += 1
    return {
        "n": n,
        "accuracy": correct / n if n else 0.0,
        "under_triage": under,
        "over_triage": over,
        "red_missed": red_missed,
    }




def summarize_triage_records(records: list[dict]) -> dict:
    """Score raw triage records, excluding errored and fallback ones (counted separately).

    Record: {"id", "expected", "actual", "error"?, "is_fallback"?}. A record with an
    error, or without a valid actual level, counts as an error; is_fallback counts as a fallback.
    """
    scored, errors, fallbacks = [], 0, 0
    for r in records:
        if r.get("error") or r.get("actual") not in _SEVERITY:
            errors += 1
        elif r.get("is_fallback"):
            fallbacks += 1
        else:
            scored.append({"id": r["id"], "expected": r["expected"], "actual": r["actual"]})
    summary = score_triage(scored)
    summary["errors"] = errors
    summary["fallbacks"] = fallbacks
    return summary


def is_image_error(record: dict) -> bool:
    """True for a raw image record that carries an error or the analyze_image fallback text."""
    return bool(record.get("error")) or (record.get("findings") or "").strip() == IMAGE_FALLBACK_TEXT


def summarize_image_records(records: list[dict]) -> dict:
    """Summarize image records ({"score"?, "findings"?, "error"?}); errored ones are excluded and counted."""
    good = [r["score"] for r in records if not is_image_error(r) and r.get("score")]
    summary = summarize_image(good)
    summary["errors"] = len(records) - len(good)
    return summary


def triage_exit_code(summary: dict, total_cases: int) -> int:
    """Non-zero if any case errored, or nothing was scored despite having cases."""
    if summary.get("errors"):
        return 1
    if total_cases > 0 and summary.get("n", 0) == 0:
        return 1
    return 0
