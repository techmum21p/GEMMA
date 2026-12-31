"""Turn eval_out/expanded-results.jsonl into a markdown report.

Run from backend/: python -m scripts.report_expanded
"""
import json
import math
import re
import sys
from pathlib import Path

from scripts.eval_scoring import score_second_opinion, score_triage

HERE = Path(__file__).parent
LEVELS = ("GREEN", "YELLOW", "RED")


def age_band(age: int) -> str:
    for limit, name in ((1, "infant (<1)"), (6, "1-5"), (13, "6-12"), (18, "13-17"), (60, "18-59")):
        if age < limit:
            return name
    return "60+"


def bp_group(bp: str | None) -> str:
    """Adult BP bands; None means not measured."""
    match = re.match(r"(\d+)/(\d+)", bp or "")
    if not match:
        return "not measured"
    sys_, dia = int(match[1]), int(match[2])
    if sys_ >= 180 or dia >= 120:
        return "crisis (>=180/120)"
    if sys_ >= 140 or dia >= 90:
        return "stage 2 (>=140/90)"
    if sys_ >= 130 or dia >= 80:
        return "stage 1 (130-139/80-89)"
    if sys_ < 90 or dia < 60:
        return "low (<90/60)"
    return "normal/elevated"


def wilson(correct: int, n: int) -> tuple[float, float]:
    """95% Wilson score interval for a proportion."""
    if n == 0:
        return 0.0, 0.0
    z, p = 1.96, correct / n
    denom = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return mid - half, mid + half


def final_level(record: dict) -> str:
    """Level the BHW would act on if they follow a more urgent second opinion."""
    seen = [record["actual"], record.get("second")]
    return max((lv for lv in seen if lv), key=LEVELS.index)


def _row(name: str, rows: list[dict]) -> str:
    s = score_triage(rows)
    return (f"| {name} | {s['n']} | {s['accuracy']:.0%} | {s['under_triage']} "
            f"| {s['over_triage']} | {s['red_missed']} |")


def build_report(cases: list[dict], records: list[dict], notes: str = "") -> str:
    by_id = {c["id"]: c for c in cases}
    scored = [r for r in records if not r["is_fallback"] and r["actual"] in LEVELS]
    n = len(scored)
    correct = sum(r["actual"] == r["expected"] for r in scored)
    low, high = wilson(correct, n)
    head = "| group | n | agreement | under | over | RED missed |\n|---|---|---|---|---|---|"
    lines = [
        "# GEMMA expanded triage evaluation",
        "",
        *([notes, ""] if notes else []),
        "## Generated tables",
        "",
        "Synthetic cases. Expected levels are AI-authored and **not clinician-reviewed**, "
        "so these numbers measure agreement with provisional labels, not clinical accuracy.",
        "",
        f"- Cases run: {len(records)}; scored: {n}; fallbacks: {len(records) - n}",
        f"- Agreement: {correct}/{n} ({correct / n:.0%}, 95% CI {low:.0%}-{high:.0%})",
        f"- Mean Gemma 4 time per case: {sum(r['seconds'] for r in records) / len(records):.0f} s",
        "",
        "## Overall", "", head, _row("Gemma 4", scored),
        _row("Gemma 4 + second opinion", [{**r, "actual": final_level(r)} for r in scored]),
        "",
        "## Second opinion (MedGemma 2)", "",
        "```", json.dumps(score_second_opinion(
            [{**r, "primary": r["actual"], "seconds": None} for r in scored]), indent=1), "```",
        "",
        "## Confusion matrix (rows: expected, columns: Gemma 4)", "",
        "| | GREEN | YELLOW | RED |", "|---|---|---|---|",
    ]
    for exp in LEVELS:
        counts = [sum(r["expected"] == exp and r["actual"] == act for r in scored) for act in LEVELS]
        lines.append(f"| {exp} | {counts[0]} | {counts[1]} | {counts[2]} |")
    groups = {
        "Category": lambda c: c["category"],
        "Age": lambda c: age_band(c["age"]),
        "Sex": lambda c: c["sex"],
        "Adult BP": lambda c: bp_group(c["bp"]) if c["age"] >= 18 else "under 18 (excluded)",
    }
    for title, key in groups.items():
        lines += ["", f"## By {title.lower()}", "", head]
        buckets: dict[str, list] = {}
        for r in scored:
            buckets.setdefault(key(by_id[r["id"]]), []).append(r)
        lines += [_row(name, rows) for name, rows in sorted(buckets.items())]
    lines += ["", "## Every disagreement", "",
              "| id | age/sex | complaint | expected | Gemma 4 | second | Gemma 4 reason |",
              "|---|---|---|---|---|---|---|"]
    for r in scored:
        if r["actual"] != r["expected"]:
            c = by_id[r["id"]]
            reason = str(r["output"].get("triage_reason", "")).replace("|", "/").replace("\n", " ")
            lines.append(f"| {r['id']} | {c['age']}{c['sex']} | {c['chief_complaint']} "
                         f"| {r['expected']} | {r['actual']} | {r['second']} | {reason} |")
    lines += ["", "## Appendix: all cases", "",
              "| id | age/sex | complaint | expected | Gemma 4 | second |",
              "|---|---|---|---|---|---|"]
    for r in records:
        c = by_id[r["id"]]
        lines.append(f"| {r['id']} | {c['age']}{c['sex']} | {c['chief_complaint']} "
                     f"| {r['expected']} | {r['actual']} | {r['second']} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "expanded-results"
    cases = json.loads((HERE / "eval_data" / "triage_expanded_cases.json").read_text(encoding="utf-8"))
    raw = (HERE / "eval_out" / f"{name}.jsonl").read_text(encoding="utf-8")
    records = [json.loads(line) for line in raw.splitlines()]
    out = HERE.parent.parent / "docs" / f"{name.replace('results', 'eval-report')}.md"
    notes_file = HERE / "eval_data" / f"report_notes_{name}.md"
    notes = notes_file.read_text(encoding="utf-8") if notes_file.exists() else ""
    out.write_text(build_report(cases, records, notes), encoding="utf-8")


if __name__ == "__main__":
    main()
