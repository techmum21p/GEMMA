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


def score_second_opinion(records: list[dict]) -> dict:
    """Score second-opinion records {"id","expected","primary","second","seconds"}.

    second None = no opinion (counted in no_opinion, excluded from other rates).
    A primary miss is primary below expected; caught = miss where second > primary.
    False alerts are counted only among cases where primary >= expected.
    """
    with_opinion = [r for r in records if r.get("second") is not None]
    no_opinion = len(records) - len(with_opinion)
    sev = _SEVERITY
    second_ok = sum(r["second"] == r["expected"] for r in with_opinion)
    misses = [r for r in with_opinion if sev[r["primary"]] < sev[r["expected"]]]
    caught = sum(sev[r["second"]] > sev[r["primary"]] for r in misses)
    red_misses = [r for r in misses if r["expected"] == "RED"]
    red_caught = sum(r["second"] == "RED" for r in red_misses)
    ok = [r for r in with_opinion if sev[r["primary"]] >= sev[r["expected"]]]
    false_alerts = sum(sev[r["second"]] > sev[r["primary"]] for r in ok)
    times = [r["seconds"] for r in records if r.get("seconds") is not None]
    n = len(with_opinion)
    return {
        "n": n,
        "no_opinion": no_opinion,
        "second_accuracy": second_ok / n if n else 0.0,
        "primary_misses": len(misses),
        "caught": caught,
        "catch_rate": caught / len(misses) if misses else 0.0,
        "red_misses": len(red_misses),
        "red_caught": red_caught,
        "primary_ok": len(ok),
        "false_alerts": false_alerts,
        "false_alert_rate": false_alerts / len(ok) if ok else 0.0,
        "mean_seconds": sum(times) / len(times) if times else 0.0,
    }


def second_opinion_gate(summary: dict, min_catch_rate: float = 0.5, max_false_alert_rate: float = 0.15) -> bool:
    """Ship gate: something to catch, enough caught, few false alerts, few no-opinions (<=10%)."""
    total = summary.get("n", 0) + summary.get("no_opinion", 0)
    no_opinion_ok = summary.get("no_opinion", 0) <= 0.10 * total
    return (
        summary.get("primary_misses", 0) > 0
        and summary.get("catch_rate", 0.0) >= min_catch_rate
        and summary.get("false_alert_rate", 0.0) <= max_false_alert_rate
        and no_opinion_ok
    )
