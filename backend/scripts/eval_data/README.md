# Evaluation data

All triage cases are PROVISIONAL (`"signed_off": false`) until reviewed by a clinician.

## triage_cases.json
`{"id","chief_complaint","age","sex","bp","temperature","expected_level","signed_off","note"}`
`note` is the rationale for the expected level, for the clinician validating it. Cases marked "Clinician to confirm" are borderline.
`expected_level` is RED, YELLOW or GREEN.

## image_cases.json
20 photos in `images/` (git-ignored; see `source`, `license` and `author` in each entry). Labels are provisional (`signed_off: false`) until validated. `path` is relative to `backend/`. Entry format:

```json
{"id": "zoster-01", "path": "scripts/eval_data/images/zoster-01.jpg", "chief_complaint": "Masakit at may paltos sa tagiliran",
 "expected_category": "SKIN", "expected_conditions": ["herpes zoster"]}
```

`expected_category` is one of: WOUND, SKIN, EYE, ORAL, MUSCULOSKELETAL, RESPIRATORY, ABDOMINAL, OTHER.
`expected_conditions` are matched case-insensitively as substrings of the model's Visual Impression.

## Running (from `backend/`)
```
python -m scripts.eval_medgemma2 images --models medgemma:4b medgemma2:e4b
python -m scripts.eval_medgemma2 triage [--limit N]
python -m scripts.eval_medgemma2 second-opinion [--baseline scripts/eval_out/triage-<ts>.json]
```

`second-opinion` replays each signed-off case through MedGemma 2 (`get_second_opinion`) and compares it with the Gemma 4 levels in a baseline triage file (default: newest `triage-*.json` with `results`). Baseline records with an error, fallback or no level are skipped. It prints a per-case table, the summary, and `GATE: PASS|FAIL`, and writes `eval_out/second-opinion-<ts>.json`. Exit code is 0 on PASS, 1 on FAIL or if nothing was scored.
Gate: at least one Gemma 4 miss (level below expected), catch rate >= 0.5 (misses where MedGemma 2 rated higher), false-alert rate <= 0.15 (among cases Gemma 4 got right or over-triaged, MedGemma 2 rated higher), and no-opinion results <= 10% of cases.
Results are written to `backend/scripts/eval_out/` (git-ignored).
