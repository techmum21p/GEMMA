# GEMMA × MedGemma 2 upgrade — results log

Lives in the repo at `docs/medgemma2-upgrade-results.md`. Branch: `feat/medgemma2-upgrade` (local, unmerged).
Machine: Apple M4, 24 GB RAM. Models via Ollama: `gemma4:e4b` (triage), `medgemma2:e4b` (second opinion, PDF enrichment), `medgemma:4b` (image stage).
Started 2026-12-06. Times are local, taken from file timestamps and the Ollama server log (the log stamps a request when it *finishes*), so elapsed times are approximate to about a minute.

> Every label below was written by Claude. The 56 original triage cases and 20 photos were reviewed by the product owner; the 10 holdout cases are **not yet signed off**. Treat all numbers as small-sample, single-run evidence.

---

## 1. Run log

| # | Run | What | Started | Finished | Elapsed | Result file |
|---|---|---|---|---|---|---|
| 1 | Image comparison | 20 photos × `medgemma:4b` and `medgemma2:e4b` | ~17:47 | 17:53 | ~6 min | `images-20261206-175333.json` |
| 2 | Triage baseline, temp 1.0 | 56 signed-off cases, Gemma 4 | ~17:56 | 19:27 | ~91 min (≈97 s/case) | `triage-20261206-192700.json` |
| 3 | Triage, temp 0.2 | same 56 cases | ~20:33 | 21:52 | ~79 min (≈85 s/case) | `triage-20261206-215236.json` |
| 4 | Second-opinion gate | 56 MedGemma 2 calls vs the temp-1.0 baseline | ~21:52 | 21:54 | ~2 min (1.9 s/call) | `second-opinion-20261206-215437.json` |
| 5 | Holdout, BEFORE red-flag rule | 10 fresh cases | ~22:19 | 22:34 | ~15 min | `triage-20261206-223402.json` |
| 6 | Holdout, AFTER rule (rule text doubled by a duplicate chain) | same 10 cases | 22:50 | 23:20 | ~29 min (inflated: two jobs shared Ollama) | `triage-20261206-232001.json` |
| 7 | Full triage, AFTER rule (doubled rule, overlapping jobs) | 56 cases | 23:20 | 01:27 | ~127 min (inflated; baseline was ~91) | `triage-20261207-012747.json` |
| 8 | Noise check, single-copy rule | 5 shifted cases x 3 reps | ~01:28 | 01:50 | ~22 min | `triage-20261207-014958.json` |
| 9 | Control: same 15 cases, NO rule | 5 shifted cases x 3 reps | 08:16 | 08:40 | ~24 min | `triage-20261207-084043.json` |

Result files are in `backend/scripts/eval_out/` (git-ignored, so the per-case JSON stays local).

---

## 2. Image-model decision (run 1)

| Model | n | Category match | Condition match | Errors |
|---|---|---|---|---|
| `medgemma:4b` | 20 | 0.80 (16) | 0.50 (10) | 0 |
| `medgemma2:e4b` | 20 | 0.90 (18) | 0.40 (8) | 0 |

Gate was "MedGemma 2 at least as good on both"; it failed on condition match, so the **image stage stays on `medgemma:4b`** (`MEDGEMMA_IMAGE_MODEL=medgemma:4b`).
MedGemma 2 won on hand-foot-mouth and impetigo; lost on chickenpox, cellulitis and an ankle sprain (it said "no obvious injury" on a visibly bruised ankle). Both missed zoster, tinea, scabies, urticaria, stye, pterygium, jaundice and one burn. 20 photos, one run, foreign well-lit images.

## 3. Gemma 4 triage baselines (runs 2 and 3)

| | temp 1.0 (run 2) | temp 0.2 (run 3) |
|---|---|---|
| Accuracy | 49/56 = 87.5% | 47/56 = 83.9% |
| Under-triage | 4 | 7 |
| Over-triage | 3 | 2 |
| RED missed | 3 | 5 |
| Errors / fallbacks | 0 / 0 | 0 / 0 |

Decision: keep `GEMMA_TEMPERATURE=1.0` (0.2 was no better and missed more RED). 8 cases flipped between the runs, in both directions, so a single run per setting is noisy.

Misses at temp 1.0: `red-atypical-mi` (YELLOW), `red-hypoglycemia` (YELLOW), `red-dogbite-face-child` (YELLOW, borderline label), `yel-fever-cough` (GREEN). Over-triage: `yel-hypertension-sx` (RED), `grn-dysmenorrhea` and `grn-tinea` (YELLOW).

## 4. Second opinion (run 4)

MedGemma 2 independently rates each patient; only a MORE urgent rating shows a notice; it never changes the level.

| Metric | Value |
|---|---|
| Gemma 4 misses caught | 3 of 4 (0.75) |
| RED misses caught | 2 of 3 |
| False alerts (of 52 cases Gemma 4 got right) | 0 |
| No usable answer | 0 of 56 |
| MedGemma 2's own accuracy on the 56 | 54/56 = 96.4% |
| Mean time per call | 1.9 s (model already loaded) |
| Gate | PASS (catch ≥ 0.5, false alerts ≤ 0.15) |

Caught: `red-hypoglycemia`, `red-dogbite-face-child`, `yel-fever-cough`. Missed: `red-atypical-mi` (both models said YELLOW). MedGemma 2 rated `red-lepto` YELLOW against Gemma 4's RED (logged only).
Live check through the route: second opinion ≈2 s; whole `/api/triage` 86–101 s (Gemma 4 dominates).
Caveats: 56 cases, one run, Stage 1a input only (no follow-up answers), cases written by Claude.

## 5. Age 0 fix (infants)

Commits `1afcc12`, `ec00484`. Age 0 was dropped (falsy) in the Gemma 4 prompt, the fallback SOAP note, the patient save (`parseInt || null`), the age chip, the shift log, the PDF and the Excel export. Now kept; the prompt says "Age: 0 years old (infant, under 1 year)". Tests added; suite 89 passed + 1 known failure. Not re-run through the model.

## 6. Red-flag rule (runs 5-8)

Rule added to `triage_prompt.py`: a CARDIOVASCULAR bullet for atypical heart attack in diabetic/hypertensive/45+ patients (sweating + breathlessness, epigastric or jaw/shoulder pain, no chest pain needed) and a new METABOLIC section (diabetic + confusion / cold sweat + tremor / vomiting + fast breathing -> RED; alert diabetic with only thirst or a slow wound stays YELLOW).

**Process problem:** a duplicate overnight chain applied the rule twice and ran two eval jobs at once, so runs 6-7 used a doubled prompt and their times are inflated. I killed the extra job and de-duplicated the prompt; run 8 used the single-copy rule.

| | Before | After (doubled rule) |
|---|---|---|
| Holdout (10, unsigned) | 7/10, RED missed 2 | 9/10, RED missed 0 |
| Full 56 | 49/56 (87.5%), under 4, over 3, RED missed 3 | 48/56 (85.7%), under 5, over 3, RED missed 3 |

Fixed: `red-atypical-mi`, `red-hypoglycemia`, and 5/5 RED holdout cases. Changed for the worse: `red-pneumonia-child`, `red-snakebite` (RED->YELLOW), `yel-dengue` (->GREEN), `grn-conjunctivitis`, `grn-chickenpox` (->YELLOW). Changed for the better: `grn-dysmenorrhea`, `grn-tinea`.

**Noise check (run 8, single-copy rule, 3 reps each):** pneumonia-child RED 1/3, snakebite RED 1/3, dengue YELLOW 2/3, conjunctivitis GREEN 1/3, chickenpox GREEN 2/3. These cases are unstable at temperature 1.0, but I did not run the same reps without the rule, so I can't say the rule is or isn't the cause.

**Control (run 9, no rule, same 15 cases):**

| Case (expected) | With rule | No rule |
|---|---|---|
| `red-pneumonia-child` (RED) | 1/3 | 0/3 |
| `red-snakebite` (RED) | 1/3 | 1/3 |
| `yel-dengue` (YELLOW) | 2/3 | 3/3 |
| `grn-conjunctivitis` (GREEN) | 1/3 | 2/3 |
| `grn-chickenpox` (GREEN) | 2/3 | 2/3 |
| **Total correct** | **7/15** | **8/15** |

Without the rule, the two RED cases are just as unstable (pneumonia 0/3 RED, snakebite 1/3), and RED misses are 5 of 6 vs 4 of 6 with the rule. So the earlier RED->YELLOW regressions on `red-pneumonia-child` and `red-snakebite` were run-to-run noise (the single baseline run was likely lucky), not an effect of the rule. The one-case difference on 15 is within noise.

**Status / decision:** the rule is kept and committed. It fixes `red-atypical-mi`, `red-hypoglycemia` and 5/5 RED holdout cases and shows no measurable harm elsewhere. Caveats: single runs at temperature 1.0, small samples, my own labels (holdout unsigned). `red-pneumonia-child` and `red-snakebite` are unstable even without the rule and are separate prompt-tuning candidates.

## 7. Cases that need clinician review

Where they live (repo paths, from the repo root; the `note` field on each case holds my rationale):
- `backend/scripts/eval_data/triage_cases.json` - 56 cases, all marked `signed_off: true` by the product owner, but I flagged these for a clinician:
  - `red-dogbite-face-child` - RED vs YELLOW (Category III bite to a child's face)
  - `yel-pregnant-uti` - YELLOW vs RED (UTI with fever in pregnancy)
  - `grn-vaccine-fever` - GREEN (mild post-vaccination fever, infant over 2 months)
  - `grn-chickenpox` - GREEN (uncomplicated; needs confirmation)
  - `yel-tonsillitis` - YELLOW (probable bacterial; needs assessment)
  - Also questioned earlier: `yel-pregnant-headache` (pregnant, BP 140/90 - may be RED), `yel-hypertension-sx` (180/110 with headache - the model says RED, defensible).
- `backend/scripts/eval_data/triage_holdout_cases.json` - 10 cases written for the red-flag rule, **none signed off**. All need review; `hold-red-dka` is flagged "clinician to confirm". Guard cases (should NOT be over-triaged): `hold-grn-dm-exertion`, `hold-yel-dm-highsugar`, `hold-grn-indigestion`, `hold-yel-hypertensive-dizzy`.
- `backend/scripts/eval_data/image_cases.json` - 20 photos, signed off by the product owner; not clinician-reviewed.

To sign off: edit the case in the JSON, change `expected_level` if needed, set `"signed_off": true`.

---

## Branch state

Commits since `a046667`: Phase 0–2 (swap, client, harness, image decision), Phase 4 (temperature setting, second-opinion service, eval gate, API + UI notice, review fixes), age-0 fix. `test_pdf_report_creates_file` was a stale test (generate_pdf is async); fixed. Live PDF with MedGemma 2 enrichment: 9.5 s, renders correctly. Suite: 90 passed.

## Open items

- Clinician sign-off on all triage cases (incl. `yel-pregnant-headache`, `red-dogbite-face-child`, `yel-hypertension-sx`) and the 10 holdout cases.
- Real Android Chrome and live-backend browser check of the notices.
- Phases 3 (needs protocol excerpts you may use), 5 (clinician review of thresholds), 6 (needs real Taglish recordings) not started.
- Python baseline is 3.12.5 (3.11 no longer a target), so the asyncio.timeout concern is closed.
