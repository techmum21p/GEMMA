"""Pure scoring helpers for the MedGemma 2 evaluation harness (no I/O)."""
from app.prompts.triage_prompt import _parse_medgemma_findings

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
