"""Apply the red-flag floor to saved Gemma 4 results (no model calls).

Run from backend/: python -m scripts.eval_floor
"""
import json
from pathlib import Path

from app.services.red_flag_floor import find_red_flags

HERE = Path(__file__).parent


def load(name: str) -> list[dict]:
    return json.loads((HERE / "eval_data" / name).read_text(encoding="utf-8"))


def main() -> None:
    raw = (HERE / "eval_out" / "expanded-results-v2.jsonl").read_text(encoding="utf-8")
    saved = {r["id"]: r["actual"] for r in map(json.loads, raw.splitlines())}
    for line in (HERE / "eval_out" / "holdout2-after.log").read_text().splitlines():
        parts = line.split()
        if parts and parts[0].startswith("h2-"):
            saved[parts[0]] = parts[2].removeprefix("actual=")
    for name in ("triage_expanded_cases.json", "triage_holdout2_cases.json",
                 "triage_cases.json", "triage_holdout_cases.json"):
        cases = load(name)
        flagged = [c for c in cases if find_red_flags(c)]
        wrong = [c["id"] for c in flagged if c["expected_level"] != "RED"]
        red = [c for c in cases if c["expected_level"] == "RED"]
        print(f"{name}: {len(cases)} cases, {len(flagged)} flagged, false alarms {wrong}")
        if all(c["id"] in saved for c in cases):
            before = [c["id"] for c in red if saved[c["id"]] != "RED"]
            after = [c["id"] for c in red if saved[c["id"]] != "RED" and not find_red_flags(c)]
            print(f"  RED missed {len(before)} -> {len(after)} of {len(red)}; still missed {after}")


if __name__ == "__main__":
    main()
