# Evaluation data

All triage cases are PROVISIONAL (`"signed_off": false`) until reviewed by a clinician.

## triage_cases.json
`{"id","chief_complaint","age","sex","bp","temperature","expected_level","signed_off"}`
`expected_level` is RED, YELLOW or GREEN.

## image_cases.json
Ships empty (`[]`). Entry format:

```json
{"id": "zoster-01", "path": "/abs/path/photo.jpg", "chief_complaint": "Masakit at may paltos sa tagiliran",
 "expected_category": "SKIN", "expected_conditions": ["herpes zoster"]}
```

`expected_category` is one of: WOUND, SKIN, EYE, ORAL, MUSCULOSKELETAL, RESPIRATORY, ABDOMINAL, OTHER.
`expected_conditions` are matched case-insensitively as substrings of the model's Visual Impression.

## Running (from `backend/`)
```
python -m scripts.eval_medgemma2 images --models medgemma:4b medgemma2:e4b
python -m scripts.eval_medgemma2 triage [--limit N]
```
Results are written to `backend/scripts/eval_out/` (git-ignored).
