from scripts.build_expanded_cases import build
from scripts.report_expanded import bp_group, build_report, final_level, wilson


def test_cases_are_unique_and_valid():
    cases = build()
    assert len({c["id"] for c in cases}) == len(cases)
    assert len({c["chief_complaint"] for c in cases}) == len(cases)
    assert {c["expected_level"] for c in cases} == {"RED", "YELLOW", "GREEN"}


def test_bp_group_and_interval():
    assert bp_group("180/90") == "crisis (>=180/120)"
    assert bp_group("88/70") == "low (<90/60)"
    assert bp_group(None) == "not measured"
    low, high = wilson(9, 10)
    assert 0.55 < low < 0.9 < high <= 1.0


def test_second_opinion_only_raises_level():
    assert final_level({"actual": "RED", "second": "GREEN"}) == "RED"
    assert final_level({"actual": "GREEN", "second": "YELLOW"}) == "YELLOW"
    assert final_level({"actual": "GREEN", "second": None}) == "GREEN"


def test_report_lists_disagreements():
    cases = build()[:1]
    record = {"id": cases[0]["id"], "expected": "GREEN", "actual": "RED", "second": None,
              "is_fallback": False, "seconds": 1.0, "output": {"triage_reason": "why"}}
    assert "| why |" in build_report(cases, [record])
