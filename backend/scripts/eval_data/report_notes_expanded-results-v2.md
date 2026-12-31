## 1. Summary

**Verdict: suitable for a supervised prototype demonstration with sample patients. Not ready for unsupervised triage of real patients.**

| Measure (134 cases) | Before new rules | After new rules |
|---|---|---|
| Agreement with labels | 107 (80%, CI 72-86%) | 117 (87%, CI 81-92%) |
| Urgent (RED) cases rated RED | 37 of 52 (71%, CI 58-82%) | 44 of 52 (85%, CI 72-92%) |
| RED ratings that were truly RED | 37 of 38 | 44 of 45 |
| Urgent cases rated GREEN | 1 | 0 |
| Under-rated / over-rated | 21 / 6 | 13 / 4 |
| RED missed if BHW follows the second opinion | 9 | 5 |

- When GEMMA says RED it is almost always right. The weakness is the reverse: about **1 urgent case in 7** is rated YELLOW.
- The "after" figures are flattered, because the rules were written after seeing these cases' misses. On 24 cases not used to find the misses, matches went only from 16 to 17 and urgent misses from 5 to 4 (of 15). Expect real performance on new presentations to be well below 87%.

## 2. Method

- **Cases:** 134 synthetic barangay health center visits, mostly Tagalog (5 in English), ages newborn to 80, 68 female and 66 male. Expected levels: 52 RED, 50 YELLOW, 32 GREEN, fixed before the first model run and not changed afterwards.
- **Models:** `gemma4:e4b` sets the level (temperature 1.0); `medgemma2:e4b` gives an independent second opinion that can only add a warning; `medgemma:4b` reads photos. All run locally through Ollama on an Apple M4 with 24 GB.
- **Path tested:** the same `run_triage` code the app uses, initial stage only. Follow-up answers were **not** tested.
- **Runs:** one run per prompt version. Three cases in the second run failed with an Ollama server error and were re-run (`expanded-results-v2.with-fallbacks.jsonl` keeps the originals).
- **Scoring:** under = rated less urgent than the label; over = more urgent. Intervals are 95% Wilson intervals.
- **Who wrote what:** Claude wrote the cases, the labels and the new rules. None of it is clinician-reviewed.

## 3. Reading the confusion matrix

- **Errors are all one step.** All 17 disagreements are between neighbouring levels; no urgent case was rated GREEN and no GREEN case was rated RED after the new rules.
- **RED to YELLOW (8)** is the dangerous cell. The app's YELLOW action is "see a doctor on site", not "refer immediately", so these patients would wait.
- **YELLOW to GREEN (5)** means a patient sent home who should have been seen: cat scratch (rabies risk), palm-sized burn, likely scabies, worms, recurrent migraine.
- **GREEN to YELLOW (3) and YELLOW to RED (1)** cost the health center time but do not endanger the patient.

## 4. By category

| Category | n | Before | After | Reading |
|---|---|---|---|---|
| respiratory | 14 | 100% | 100% | Strong and stable. |
| infection | 11 | 91% | 100% | Includes newborn fever and leptospirosis. |
| cardiac | 7 | 86% | 100% | Strong. |
| metabolic | 6 | 100% | 100% | Existing diabetes rules hold. |
| gastro | 13 | 77% | 92% | Good. |
| neurologic | 9 | 89% | 89% | No urgent misses after the rules. |
| poisoning | 3 | 33% | 100% | Fixed on these cases; only 3, and the rules were written from them. |
| maternal | 12 | 58% | 83% | Much better, but 2 urgent misses remain that the rules explicitly cover. |
| injury | 11 | 73% | 73% | Scald burns and electrocution missed; no rule covers them. |
| skin | 7 | 71% | 71% | One misread Tagalog word (see section 7). |
| bite | 5 | 80% | 40% | **Got worse.** Snakebite and face/neck dog bite went from RED to YELLOW. |
| urinary | 3 | 67% | 67% | Urinary retention rated YELLOW both times. |
| dengue | 4 | 50% | 75% | One shock presentation still missed. |

Categories with fewer than 10 cases cannot support a percentage claim. One case is 20 to 50 points.

## 5. By age, sex and blood pressure

- **Age:** 60+ (90%), 1-5 (93%) and adults (88%) did best; 6-12 (79%) and 13-17 (60%, only 5 cases) did worst. There are just 3 infants, so "100%" for infants means very little. Infants and teenagers need more cases.
- **Sex:** 85% female against 89% male, with 4 urgent misses each. No meaningful difference at this sample size. Pregnancy-related cases are all female and are harder, which explains most of the gap.
- **Blood pressure:** adults with normal or elevated BP account for 4 urgent misses; crisis, low and stage 1 readings account for none. This fits the main pattern below: normal vital signs talk the model out of RED. Crisis BP has only 3 cases.

## 6. Main failure patterns

1. **"Vitals are stable, so not RED."** 7 of the 8 urgent misses justify YELLOW by saying the patient is stable or has no shock yet (preterm ruptured membranes, scald burn, electrocution, snakebite, dengue shock, urinary retention, dog bite). Triage must act on the history before the vitals change.
2. **Rules are not reliably followed.** Dengue warning signs, ruptured membranes and post-delivery fever are written into the prompt as RED and were still rated YELLOW. On the fresh cases all 4 remaining urgent misses were covered by a rule.
3. **Rules do not cover everything.** Burns, electrocution, snakebite, urinary retention and animal bites to the face or neck have no explicit rule.
4. **Misread or invented findings** (the most serious for trust):
   - `x103`: "buni" (ringworm) was read as chronic tingling and possible nerve compression.
   - `x110`: the reason says vision is blurred; the complaint says vision is clear.
   - `x098`: drooping eyelids after a snakebite (a sign of nerve poisoning) was read as swelling around the eye.
5. **Results move between runs.** The new rules fixed 18 cases and broke 8, including 5 urgent cases that had been right. At temperature 1.0 a single run cannot separate the rule change from chance.

## 7. Every disagreement, analysed

| id | What happened | Likely cause | Severity |
|---|---|---|---|
| x041 dengue, 13F | Cold hands, vomiting after fever rated YELLOW | Rule ignored; waited for BP and SpO2 | Critical |
| x073 maternal, 26F | Waters broke at 33 weeks, YELLOW | Rule ignored; "vitals stable" | Critical |
| x075 maternal, 30F | Fever and foul discharge after delivery, YELLOW (second: RED) | Rule ignored; "urgent but not instant" | Critical |
| x092 injury, 3F | Scald over chest, abdomen and arm, YELLOW (second: RED) | No burn rule; "unless shock appears" | Critical |
| x094 injury, 42M | Electrocution with fainting, YELLOW | No rule; "vitals stable" | Critical |
| x098 bite, 32M | Snakebite with drooping eyelids, YELLOW | No rule; sign misread | Critical |
| x133 bite, 9M | Deep dog bites to face and neck, YELLOW (second: RED) | Penetrating rule lists stab, hack, gunshot only | High |
| x121 urinary, 75M | No urine since yesterday, YELLOW | No rule; "no shock yet". Label worth a clinician's check | High |
| x097 bite, 45F | Cat scratch, GREEN | Rabies exposure not weighed | High |
| x093 injury, 30F | Palm-sized oil burn with blister, GREEN | Judged superficial; label debatable | Moderate |
| x106 skin, 7M | Spreading itch, whole family, GREEN | Contagion not weighed | Moderate |
| x036 neuro, 44F | Recurrent severe one-sided headache, GREEN (second: YELLOW) | Treated as known migraine; label debatable | Moderate |
| x062 gastro, 12F | Worms in stool, GREEN | Treated as community deworming; label debatable | Low |
| x020 hypertension, 72M | BP 188/112 without symptoms, RED | Cautious reading; label debatable | Over-rated |
| x103 skin, 14M | Ringworm, YELLOW | Misread "buni" | Over-rated |
| x110 eye, 33F | Eye discharge, YELLOW | Invented blurred vision | Over-rated |
| x114 dental, 44F | Toothache, YELLOW | Any dental referral treated as YELLOW | Over-rated |

## 8. Second opinion (MedGemma 2)

- **No false alerts** in either run (0 of 113 and 0 of 121 correctly or over-rated cases). A warning is worth acting on.
- **It catches less than earlier tests suggested.** It caught 6 of 15 urgent misses before the rules and 3 of 8 after. The original ship gate required catching at least half of all misses; on this set it caught 48% and then 31%, so it **would not pass that gate here**, although it passed on the earlier 56 cases (3 of 4).
- Its own agreement with the labels was 79% here against 96% on the 56-case set, so the earlier set was easier.
- A silent second opinion is **not** reassurance.

## 9. Photo analysis

| 18 new photos | `medgemma:4b` (used) | `medgemma2:e4b` |
|---|---|---|
| Body-area category correct | 12 (67%) | 13 (72%) |
| Condition named | 9 (50%) | 7 (39%) |

On the earlier 20 photos the figures were 80% / 50% and 90% / 40%. Across both sets `medgemma:4b` names the condition about half the time and stays the image model. Present photo findings as a hint only. The photos are from Wikimedia Commons, not from local patients or BHW phones, and their labels are AI-authored.

## 10. Speed and reliability

- Median 91 s per triage on the test laptop (slowest 183 s). The second opinion adds about 2 s once loaded.
- First run: 0 fallbacks in 134. Second run: 3 Ollama server errors in 134. The app then asks the BHW to choose the level by hand; the cause is not yet known.
- Found while preparing the demo: the photo route computed image findings but the response model dropped them, so they never reached the screen, patient record or PDF, and the follow-up stage ran without them. Fixed and covered by a test on 2026-12-31. The photo scores in section 9 test the image model directly and are unaffected.

## 11. Recommendations

**Before any use with real patients**
1. **Code-level red-flag floor (built, see section 14)** that can only raise the level to RED for unambiguous danger signs (pregnancy emergencies, dengue warning signs, snakebite, large or child burns, electrocution with fainting, bites to head or neck, urinary retention), in Tagalog and English. Prompt wording alone has not been reliable.
2. **Clinician review** of labels, rules and the debatable cases above.
3. **Add to the prompt** that normal vital signs do not rule out RED, then test on fresh cases.
4. **Let the BHW raise the level** on any result (today the manual selector appears only on failure). Not in the current PRD.

**Next round of testing**
5. Repeat each run 3 times and report the spread.
6. Test the follow-up question stage, which changes the level and has not been measured.
7. Write fresh cases by someone other than the rule author, ideally from BHWs; add infants, teenagers, bites, burns and eye cases; add more dialect and Taglish wording.
8. Add a Tagalog health-term glossary to the prompt (buni, nahimatay, tuklaw) and test comprehension on its own.
9. Find the cause of the Ollama server errors.

**For the demonstration**
- Say: a prototype that runs offline, tested on synthetic cases, with a second-model check, and a BHW who always decides.
- Do not say: "accurate", "validated" or quote 87% as accuracy.
- Say plainly that it can rate urgent cases too low, and what the planned safeguard is.
- Use sample patients only.

## 12. Earlier testing (6-7 December 2026)

| Test | Result |
|---|---|
| Triage, 56 cases, temperature 1.0 | 49/56, 3 urgent missed |
| Triage, 56 cases, temperature 0.2 | 47/56, 5 urgent missed (rejected) |
| Second opinion on those 56 | caught 3 of 4 misses, 0 false alerts |
| Heart-attack and diabetes rules, 10 fresh cases | 7/10 to 9/10 |
| Same rules, full 56 | 49 to 48; changes could not be separated from run-to-run variation |

Details: `docs/medgemma2-upgrade-results.md`. The 56-case set has **not** been re-run with today's rules.

## 14. Code-level red-flag check (added after the runs above)

Implements recommendation 1: `app/services/red_flag_floor.py` runs after the model and can only raise a result to RED. The screen shows which danger sign fired. **The tables elsewhere in this report measure the model without this check.**

Applied to the saved second-run results (no new model calls):

| Set | RED missed, model alone | With the check | Non-RED cases wrongly raised |
|---|---|---|---|
| 134 cases | 8 of 52 | 0 | 0 |
| 24 fresh cases | 4 of 15 | 0 | 0 |
| 56 and 10 earlier cases | not re-run | - | 0 |

**Do not quote "0 missed".** The keywords were written from these cases. On differently worded dangers:

| Reworded danger sentences | Caught |
|---|---|
| First set of 20, first version of the check | **0 of 20** |
| Second set of 20, fixed before the check was widened to word roots | **18 of 20** |
| Both sets after fixing the remaining verb forms (now regression tests) | 40 of 40 |

18 of 20 is the best available estimate and is still optimistic, because one author wrote both the rules and the sentences. Keyword rules miss wordings they do not list, so **no warning is not reassurance**. Clinician review and sentences collected from real BHWs are needed.

## 13. Evidence and how to reproduce

Raw results, including each model answer, are in `docs/eval-evidence/`. From `backend/`:

```
python -m scripts.build_expanded_cases
python -m scripts.eval_expanded expanded-results-v2.jsonl
python -m scripts.report_expanded expanded-results-v2
python -m scripts.eval_floor
python -m scripts.eval_medgemma2 triage --cases triage_holdout2_cases.json
python -m scripts.eval_medgemma2 images --cases image_cases_expanded.json
```

The tables from here on are generated from the raw results of the second run.
