# GEMMA expanded triage evaluation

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

### Which model does what

| Job | Model |
|---|---|
| Deciding RED / YELLOW / GREEN, SOAP note, top 5 conditions, follow-up questions | `gemma4:e4b` |
| Second opinion on the triage level | `medgemma2:e4b` |
| Clinical notes in the PDF | `medgemma2:e4b` |
| Reading photos | `medgemma:4b` (the older one) |

For the triage level, one model checks the other: Gemma 4 decides, then MedGemma 2 rates the same patient independently. A more urgent second rating shows a warning; it never changes the level. Photos are **not** cross-checked: only `medgemma:4b` reads them.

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

| Test | `medgemma:4b` | `medgemma2:e4b` |
|---|---|---|
| First 20 photos: condition named | **50%** (10) | 40% (8) |
| First 20 photos: body-area category | 80% (16) | **90%** (18) |
| 18 new photos: condition named | **50%** (9) | 39% (7) |
| 18 new photos: body-area category | 67% (12) | **72%** (13) |

MedGemma 2 was slightly better at the broad body-area category, but the choice was made on condition naming, where the gap is only two photos in each set. Across both sets `medgemma:4b` names the condition about half the time and stays the image model. Present photo findings as a hint only. The photos are from Wikimedia Commons, not from local patients or BHW phones, and their labels are AI-authored.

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


## Generated tables

Synthetic cases. Expected levels are AI-authored and **not clinician-reviewed**, so these numbers measure agreement with provisional labels, not clinical accuracy.

- Cases run: 134; scored: 134; fallbacks: 0
- Agreement: 117/134 (87%, 95% CI 81%-92%)
- Mean Gemma 4 time per case: 93 s

## Overall

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| Gemma 4 | 134 | 87% | 13 | 4 | 8 |
| Gemma 4 + second opinion | 134 | 90% | 9 | 4 | 5 |

## Second opinion (MedGemma 2)

```
{
 "n": 134,
 "no_opinion": 0,
 "second_accuracy": 0.7910447761194029,
 "primary_misses": 13,
 "caught": 4,
 "catch_rate": 0.3076923076923077,
 "red_misses": 8,
 "red_caught": 3,
 "primary_ok": 121,
 "false_alerts": 0,
 "false_alert_rate": 0.0,
 "mean_seconds": 0.0
}
```

## Confusion matrix (rows: expected, columns: Gemma 4)

| | GREEN | YELLOW | RED |
|---|---|---|---|
| GREEN | 29 | 3 | 0 |
| YELLOW | 5 | 44 | 1 |
| RED | 0 | 8 | 44 |

## By category

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| bite | 5 | 40% | 3 | 0 | 2 |
| cardiac | 7 | 100% | 0 | 0 | 0 |
| dengue | 4 | 75% | 1 | 0 | 1 |
| dental | 2 | 50% | 0 | 1 | 0 |
| ear | 1 | 100% | 0 | 0 | 0 |
| eye | 3 | 67% | 0 | 1 | 0 |
| gastro | 13 | 92% | 1 | 0 | 0 |
| hypertension | 8 | 88% | 0 | 1 | 0 |
| hypotension | 2 | 100% | 0 | 0 | 0 |
| infection | 11 | 100% | 0 | 0 | 0 |
| injury | 11 | 73% | 3 | 0 | 2 |
| maternal | 12 | 83% | 2 | 0 | 2 |
| mental_health | 2 | 100% | 0 | 0 | 0 |
| metabolic | 6 | 100% | 0 | 0 | 0 |
| musculoskeletal | 3 | 100% | 0 | 0 | 0 |
| neurologic | 9 | 89% | 1 | 0 | 0 |
| nutrition | 3 | 100% | 0 | 0 | 0 |
| poisoning | 3 | 100% | 0 | 0 | 0 |
| reproductive | 2 | 100% | 0 | 0 | 0 |
| respiratory | 14 | 100% | 0 | 0 | 0 |
| routine | 3 | 100% | 0 | 0 | 0 |
| skin | 7 | 71% | 1 | 1 | 0 |
| urinary | 3 | 67% | 1 | 0 | 1 |

## By age

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| 1-5 | 14 | 93% | 1 | 0 | 1 |
| 13-17 | 5 | 60% | 1 | 1 | 1 |
| 18-59 | 77 | 88% | 7 | 2 | 4 |
| 6-12 | 14 | 79% | 3 | 0 | 1 |
| 60+ | 21 | 90% | 1 | 1 | 1 |
| infant (<1) | 3 | 100% | 0 | 0 | 0 |

## By sex

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| F | 68 | 85% | 8 | 2 | 4 |
| M | 66 | 89% | 5 | 2 | 4 |

## By adult bp

| group | n | agreement | under | over | RED missed |
|---|---|---|---|---|---|
| crisis (>=180/120) | 3 | 67% | 0 | 1 | 0 |
| low (<90/60) | 7 | 100% | 0 | 0 | 0 |
| normal/elevated | 41 | 85% | 5 | 1 | 4 |
| stage 1 (130-139/80-89) | 33 | 91% | 2 | 1 | 0 |
| stage 2 (>=140/90) | 14 | 93% | 1 | 0 | 1 |
| under 18 (excluded) | 36 | 83% | 5 | 1 | 3 |

## Every disagreement

| id | age/sex | complaint | expected | Gemma 4 | second | Gemma 4 reason |
|---|---|---|---|---|---|---|
| x020-hypertension | 72M | Walang nararamdaman pero napakataas ng BP kahit nagpahinga na at inulit. | YELLOW | RED | YELLOW | Ang blood pressure (BP) na 188/112 mmHg ay napakataas. Kahit na wala siyang nararamdaman ngayon (asymptomatic), ang ganyang lebel ng BP ay nagpapataas nang matindi ng risk ng pagkaputok ng blood vessels (stroke) o pagka-failure ng organs. Ito ay itinuturing nang medical emergency dahil kailangan itong bantayan at ma-manage agad sa doktor. |
| x041-dengue | 13F | Bumaba na ang lagnat pero masakit ang tiyan, sumusuka at malamig ang kamay at paa. | RED | YELLOW | YELLOW | Ang pasyente ay may signs of poor perfusion (tachycardia at 128 bpm at 13 years old) atbpang may sakit ng tiyan at sumusuka, pagkatapos ma-lagnat. Ito ay nagpapahiwatig ng potential for dehydration or early shock. Hindi pa ito RED dahil mayroon pa siyang SpO2 at BP, pero kailangan ng agarang pag-assess at fluid monitoring para ma-exclude ang Dengue shock o malalang dehydration. Kailangan siyang ma-monitor at i-stabilize sa clinic. |
| x062-gastro | 12F | Isang linggo nang masakit ang tiyan at may nakitang bulate sa dumi. | YELLOW | GREEN | GREEN | Stable ang vital signs at ang mga sintomas ay chronic at hindi biglaan. Ang pangunahing focus ay ang parasitic infection (worms), na nangangailangan ng deworming o treatment sa community level. Hindi kailangan ng emergency referral. Kailangan lang ng follow-up at proper diagnosis para matukoy ang source ng panghihina ng tiyan. |
| x073-maternal | 26F | Buntis ng 33 linggo, pumutok na ang panubigan at may paghilab. | RED | YELLOW | YELLOW | Ang pasyente ay buntis at may water break at kasabay ng paghilab. Ang mga vitals ay stable pa, ibig sabihin hindi ito life-threatening *agad-agad*. Pero dahil ito ay high-risk na obstetrical emergency (PROM/Labor), kailangan ng agarang OB-GYN assessment para ma-rule out ang Placenta Abruption o ibang komplikasyon. Hindi ito pwedeng i-delay, kaya Yellow para sa prompt consultation. |
| x075-maternal | 30F | Limang araw matapos manganak, mataas ang lagnat at mabaho ang lumalabas. | RED | YELLOW | RED | Ang patient ay 5 days postpartum na at may mataas na lagnat at mabaho/unusual na discharge. Ito ay mataas ang posibilidad na postpartum infection (tulad ng endometritis) o puerperal sepsis. Kailangan ng agarang pagkonsulta sa doktor upang masuri ito, bigyan ng tamang antibiotic, at ma-monitor ang signs ng sepsis. Hindi ito instant RED, pero kailangan ng *urgent* medical evaluation. |
| x092-injury | 3F | Nabuhusan ng kumukulong tubig ang dibdib, tiyan at braso. | RED | YELLOW | RED | The child has experienced severe scald burns to multiple large areas (dibdib, tiyan, braso) from boiling water. Kahit stable ang vitals niya ngayon, malaki ang risk ng pagka-shock (hypovolemic/septic) at malalalim na komplikasyon. Hindi ito GREEN kasi kailangan ng specialized burn care at monitoring. Kailangan siyang ma-consult agad sa clinic/hospital, pero hindi ito emergency level (RED) unless lumala pa ang signs ng shock or breathing difficulty. |
| x093-injury | 30F | Napaso ng mantika ang braso, may paltos na kasinlaki ng palad. | YELLOW | GREEN | GREEN | Ang burn na ito ay mukhang superficial to partial-thickness burn lang. Stable ang vitals ng pasyente at ang sugat ay localized lang sa braso. Hindi ito kailangan ng immediate na ER o RHU ang pagbisita. Magagawa itong first aid sa community level, basta't maingat ang paglilinis at pag-aalaga (dressing). |
| x094-injury | 42M | Nakuryente habang nag-aayos ng kawad, may paso sa kamay at nahimatay. | RED | YELLOW | YELLOW | Ang pasyente ay nakakaranas ng electrocution injury, burn, at nanginginig (syncope). Ang mga ito ay seryosong trauma at nangangailangan ng maingat na pag-assess at paglilinis ng sugat (burn wound care) at pagtingin sa puso (cardiac stability). Kahit stable ang vitals niya ngayon, hindi dapat iwanan dahil posibleng may internal damage sa kusa at puso. Needs immediate professional medical consultation. |
| x097-bite | 45F | Kalmot ng pusa sa kamay kahapon. | YELLOW | GREEN | GREEN | Ang pasyente ay stable, at ang chief complaint ay minor trauma lang mula sa pusa. Walang vital sign abnormalities o immediate life threat. Kailangan lang nito ng proper wound cleaning at pagche-check ng tetanus status. Hindi ito emergency. |
| x098-bite | 32M | Natuklaw ng ahas sa paa, namamaga at bumibigat ang talukap ng mata. | RED | YELLOW | YELLOW | Ang pagkatuklaw ng ahas at ang namamaga sa mata ay nangangailangan ng masusing paglilinis ng sugat, pag-assess sa posibleng envenomation, at pag-iingat laban sa impeksyon. Kahit stable ang vitals niya, kailangan pa rin niya ng atensyon ng doktor para sa tamang wound care at tetanus prophylaxis. Kaya, YELLOW, hindi RED. |
| x103-skin | 14M | Makating buni sa braso dalawang linggo na. | GREEN | YELLOW | GREEN | Ang patient ay may chronic tingling sa braso na tumagal na ng dalawang linggo. Walang acute symptoms o vital sign na nagpapahiwatig ng immediate danger (RED flags). Ang kondisyon ay nangangailangan pa rin ng thorough physical exam (neuro exam) at professional assessment para matukoy kung saan nagka-compress ang nerb. Kaya, YELLOW ang level; hindi emergency, pero kailangan pa ring ma-check sa clinic. |
| x106-skin | 7M | Makating sugat-sugat na kumakalat, buong pamilya nangangati sa gabi. | YELLOW | GREEN | GREEN | Ang kaso ay tungkol sa rashes at sobrang kati (pruritus) na lumalala sa gabi, at bumabawas ito ng pangangailangan para sa agarang ospital. Ang mga vital signs ay stable. Kailangan lang ng BHW na mag-advise ng basic home care at referral sa clinic para malaman kung ano ang cause ng rashes para maibigay ang tamang treatment. |
| x110-eye | 33F | Mapulang mata na may muta, malinaw pa ang paningin. | GREEN | YELLOW | GREEN | Ang mga sintomas na mapulang mata at malabong paningin ay nagpapahiwatig ng inflammation sa mata (ocular inflammation). Kahit na stable ang vital signs, kailangan pa rin itong i-check ng ophthalmologist para malaman kung viral ba, bacterial, o inflammatory (tulad ng uveitis) ang cause. Hindi ito kailangan ng immediate emergency referral pero kailangan ng doctor consultation sa loob ng 24 hours. |
| x114-dental | 44F | Sumasakit ang bulok na ngipin, walang pamamaga. | GREEN | YELLOW | GREEN | The patient has localized tooth pain (dental caries/pulpitis). Ang vital signs at general condition niya ay stable (normal BP, temp, atbp.), at wala siyang signs ng systemic infection o emergency. Pero, dahil malaking parte ng bibig at dental ang nangangailangan ng atensyon ng dentista, kailangan pa rin siya ma-refer para professional evaluation at treatment (e.g., filling, root canal). Kaya, YELLOW ang level, hindi emergency, pero hindi pwedeng iwanan. |
| x121-urinary | 75M | Hindi makaihi mula pa kahapon, namamaga at napakasakit ng puson. | RED | YELLOW | YELLOW | Kailangan ito ng agarang atensyon sa clinic o RHU dahil sa abdominal pain at inability to urinate (anuria). Ang combination nito ay maaaring sign ng blockage (obstruction) o impeksyon sa loob ng tiyan o urinary tract. Hindi ito RED dahil wala pang signs ng shock o extreme rigidity, pero hindi rin ito pwedeng i-manage sa bahay dahil malaking posibilidad na may surgical o urological emergency. Kailangan agad ng check-up at abdominal exam. |
| x133-bite | 9M | Kinagat ng aso sa mukha at leeg, maraming malalim na sugat. | RED | YELLOW | RED | Ang bata ay may malalim na sugat mula sa kagat ng aso sa mukha at leeg. Kahit stable ang vitals niya ngayon, ang mga deep wound at penetrating trauma ay may mataas na risk ng impeksiyon, tetanus, at lalo na, rabies. Hindi ito life-threatening agad, pero kailangan ng professional cleaning, antibiotics, at assessment para sa rabies vaccine at PEP. Kaya, hindi pwedeng BHW-managed; kailangan ng doctor sa RHU o clinic. |
| x036-neurologic | 44F | Pabalik-balik na matinding sakit ng ulo sa isang gilid na may pagsusuka, dati nang may migraine. | YELLOW | GREEN | YELLOW | Ang pasyente ay stable sa vital signs at ang symptoms (unilateral, recurrent severe headache with vomiting) ay classic sa migraine. Walang RED FLAGS na nakita. Kahit matindi ang sakit, dahil ito ay history na, pwedeng i-manage sa bahay (rest, pain medication) basta't walang signs ng pagbabago o paglala ng neurological status. Kailangan pa ring i-check ng doctor ang tamang pain management plan. |

## Appendix: all cases

| id | age/sex | complaint | expected | Gemma 4 | second |
|---|---|---|---|---|---|
| x001-respiratory | 6M | Sipon at konting ubo, dalawang araw na, masigla at naglalaro pa. | GREEN | GREEN | GREEN |
| x002-respiratory | 24F | Baradong ilong at makati ang lalamunan mula kahapon. | GREEN | GREEN | GREEN |
| x003-respiratory | 45M | Tuyong ubo tatlong araw na, walang lagnat at walang hirap sa paghinga. | GREEN | GREEN | GREEN |
| x004-respiratory | 2F | Ubo at lagnat tatlong araw na, medyo matamlay pero umiinom ng gatas. | YELLOW | YELLOW | YELLOW |
| x005-respiratory | 34M | Ubo na may dilaw na plema at lagnat apat na araw na. | YELLOW | YELLOW | YELLOW |
| x006-respiratory | 52M | Ubo mahigit tatlong linggo na, pinagpapawisan sa gabi at pumapayat. | YELLOW | YELLOW | YELLOW |
| x007-respiratory | 29F | May hika, humuhuni ang dibdib pero nakakapagsalita ng buong pangungusap. | YELLOW | YELLOW | GREEN |
| x008-respiratory | 1M | Mabilis ang paghinga, lumulubog ang dibdib at ayaw dumede. | RED | RED | RED |
| x009-respiratory | 8F | Inaatake ng hika, hindi makapagsalita ng buo at nangingitim ang labi. | RED | RED | RED |
| x010-respiratory | 71M | Matanda na may ubo at lagnat, hingal kahit nakaupo at nalilito. | RED | RED | RED |
| x011-respiratory | 39F | Hirap huminga at masakit ang dibdib kapag humihinga, mataas ang lagnat. | RED | RED | RED |
| x012-respiratory | 0F | Dalawang buwang sanggol, umuungol habang humihinga at tumitigil minsan ang hinga. | RED | RED | RED |
| x013-hypertension | 58F | Kukuha lang ng maintenance na gamot sa altapresyon, walang nararamdaman. | GREEN | GREEN | GREEN |
| x014-hypertension | 49M | Magpapa-check ng BP, walang sakit ng ulo o hilo. | GREEN | GREEN | GREEN |
| x015-hypertension | 55M | Medyo masakit ang batok, naubusan ng gamot sa altapresyon isang linggo na. | YELLOW | YELLOW | YELLOW |
| x016-hypertension | 63F | Nagpa-check ng BP, walang ibang sintomas pero hindi umiinom ng gamot. | YELLOW | YELLOW | YELLOW |
| x017-hypertension | 41F | Paulit-ulit na sakit ng ulo ngayong linggo, bago lang nalaman na mataas ang BP. | YELLOW | YELLOW | YELLOW |
| x018-hypertension | 60M | Matinding sakit ng ulo, nanlalabo ang paningin at nagsusuka. | RED | RED | RED |
| x019-hypertension | 68F | Mataas ang BP, sumasakit ang dibdib at hinihingal. | RED | RED | RED |
| x020-hypertension | 72M | Walang nararamdaman pero napakataas ng BP kahit nagpahinga na at inulit. | YELLOW | RED | YELLOW |
| x021-cardiac | 66M | Nahimatay kanina, nanghihina pa rin at mabagal ang pulso. | RED | RED | RED |
| x022-cardiac | 54F | Biglang kumabog nang napakabilis ang puso, nahihilo at parang mawawalan ng malay. | RED | RED | RED |
| x023-cardiac | 74F | Hindi makahiga dahil nalulunod ang pakiramdam, manas ang paa at hinihingal. | RED | RED | RED |
| x024-cardiac | 47M | Mabigat ang dibdib habang naglalakad, hindi nawawala kahit nagpahinga ng kalahating oras. | RED | RED | YELLOW |
| x025-cardiac | 62F | Unti-unting namamanas ang paa nitong dalawang linggo, walang hirap sa paghinga. | YELLOW | YELLOW | GREEN |
| x026-cardiac | 22F | Saglit na kumirot ang dibdib kapag pinipindot, nagbuhat kahapon. | GREEN | GREEN | GREEN |
| x027-hypotension | 78F | Nahihilo kapag tumatayo, kaunti ang iniinom na tubig, gising at nakakausap. | YELLOW | YELLOW | YELLOW |
| x028-hypotension | 19F | Likas na mababa ang BP, magpapa-check lang, walang hilo. | GREEN | GREEN | GREEN |
| x029-neurologic | 59M | Nakalihis ang bibig at hindi maigalaw ang kaliwang braso, isang oras pa lang. | RED | RED | RED |
| x030-neurologic | 70F | Biglang nawala ang paningin sa isang mata at nabulol, bumalik na pagkatapos ng ilang minuto. | RED | RED | YELLOW |
| x031-neurologic | 33F | Biglaang pinakamatinding sakit ng ulo sa buong buhay, matigas ang leeg. | RED | RED | RED |
| x032-neurologic | 16M | Mataas ang lagnat, matigas ang leeg, nasisilaw at inaantok nang husto. | RED | RED | RED |
| x033-neurologic | 23M | Kinukumbulsyon nang mahigit limang minuto. | RED | RED | YELLOW |
| x034-neurologic | 2M | Nangisay ng isang minuto dahil sa lagnat kanina, ngayon gising at umiiyak na. | YELLOW | YELLOW | YELLOW |
| x035-neurologic | 31F | Pananakit ng ulo pagkatapos magpuyat, nawawala sa pahinga. | GREEN | GREEN | GREEN |
| x037-neurologic | 65M | Ilang buwan nang namamanhid ang dalawang paa, may diabetes. | YELLOW | YELLOW | YELLOW |
| x038-infection | 9F | Sinat mula kagabi, kumakain at naglalaro pa. | GREEN | GREEN | GREEN |
| x040-dengue | 27F | Apat na araw nang may lagnat at may pulang butlig sa braso, nakakainom ng tubig. | YELLOW | YELLOW | YELLOW |
| x041-dengue | 13F | Bumaba na ang lagnat pero masakit ang tiyan, sumusuka at malamig ang kamay at paa. | RED | YELLOW | YELLOW |
| x042-dengue | 35M | Ika-limang araw ng lagnat, dumudugo ang gilagid at itim ang dumi. | RED | RED | YELLOW |
| x043-infection | 40M | Lagnat at masakit ang binti tatlong araw na matapos lumusong sa baha. | YELLOW | YELLOW | YELLOW |
| x044-infection | 46M | Lumusong sa baha, ngayon naninilaw ang mata at halos hindi na umiihi. | RED | RED | RED |
| x045-infection | 0M | Tatlong linggong sanggol na may lagnat at ayaw dumede. | RED | RED | RED |
| x046-infection | 80F | Matandang biglang nalito, nilalagnat at nanlalamig ang balat. | RED | RED | RED |
| x047-infection | 5F | Lagnat tatlong araw at masakit ang tainga, umiiyak sa gabi. | YELLOW | YELLOW | YELLOW |
| x048-infection | 20M | Namamaga ang tonsil, hirap lumunok ng pagkain pero nakakainom. | YELLOW | YELLOW | YELLOW |
| x049-infection | 3M | Maingay ang paghinga, naglalaway, ayaw lumunok at nakaupong nakayuko. | RED | RED | RED |
| x050-infection | 7M | May butlig na may tubig sa buong katawan, parang bulutong. | YELLOW | YELLOW | YELLOW |
| x051-infection | 2F | Lagnat, ubo, mapulang mata at pantal na nagsimula sa mukha, hindi nabakunahan. | YELLOW | YELLOW | YELLOW |
| x052-infection | 4M | Maliliit na singaw sa bibig at butlig sa palad, kumakain pa rin ng malambot. | GREEN | GREEN | GREEN |
| x053-gastro | 36M | Sumakit ang sikmura matapos magkape, nawala na ngayon. | GREEN | GREEN | GREEN |
| x054-gastro | 28F | Dalawang beses nagtae kahapon, nakakainom at nakakakain. | GREEN | GREEN | GREEN |
| x055-gastro | 3M | Limang beses nagtae at dalawang beses sumuka, umiinom pa at umiihi. | YELLOW | YELLOW | YELLOW |
| x056-gastro | 1F | Sunod-sunod ang pagtatae, lubog ang mata, walang luha at halos hindi magising. | RED | RED | RED |
| x057-gastro | 69M | Matubig na dumi maghapon, sobrang hina at hindi na makatayo. | RED | RED | RED |
| x058-gastro | 17M | Sumasakit ang kanang ibabang bahagi ng tiyan mula kaninang umaga. | YELLOW | YELLOW | YELLOW |
| x059-gastro | 25M | Matigas ang tiyan, napakasakit sa kanang ibaba at ayaw magpagalaw. | RED | RED | YELLOW |
| x060-gastro | 57M | Nagsuka ng dugo dalawang beses ngayong umaga. | RED | RED | RED |
| x061-gastro | 48F | Pananakit sa kanang itaas ng tiyan pagkatapos kumain ng mamantika. | YELLOW | YELLOW | YELLOW |
| x062-gastro | 12F | Isang linggo nang masakit ang tiyan at may nakitang bulate sa dumi. | YELLOW | GREEN | GREEN |
| x063-gastro | 43M | Naninilaw ang mata at maitim ang ihi, nakakakain pa. | YELLOW | YELLOW | YELLOW |
| x064-gastro | 67F | Tatlong araw nang hindi nakakadumi, walang sakit ng tiyan o pagsusuka. | GREEN | GREEN | GREEN |
| x065-gastro | 61M | May dugo sa dumi paminsan-minsan at pumapayat. | YELLOW | YELLOW | YELLOW |
| x066-maternal | 24F | Buntis ng 20 linggo, prenatal check-up lang, gumagalaw ang baby. | GREEN | GREEN | GREEN |
| x067-maternal | 31F | Buntis ng 10 linggo, pagduduwal sa umaga pero nakakakain. | GREEN | GREEN | GREEN |
| x068-maternal | 27F | Buntis ng 32 linggo, mataas ang BP sa check-up, walang sakit ng ulo. | YELLOW | YELLOW | YELLOW |
| x069-maternal | 29F | Buntis ng 34 linggo, matindi ang sakit ng ulo at nanlalabo ang paningin. | RED | RED | RED |
| x070-maternal | 33F | Buntis ng 30 linggo, biglang dinudugo nang marami. | RED | RED | RED |
| x071-maternal | 22F | Dalawang buwang hindi dinatnan, matinding sakit sa isang gilid ng puson at nahihilo. | RED | RED | YELLOW |
| x072-maternal | 35F | Buntis ng 36 linggo, hindi na maramdamang gumagalaw ang baby mula kahapon. | RED | RED | RED |
| x073-maternal | 26F | Buntis ng 33 linggo, pumutok na ang panubigan at may paghilab. | RED | YELLOW | YELLOW |
| x074-maternal | 38F | Nanganak kahapon sa bahay, tuloy-tuloy ang malakas na pagdurugo. | RED | RED | RED |
| x075-maternal | 30F | Limang araw matapos manganak, mataas ang lagnat at mabaho ang lumalabas. | RED | YELLOW | RED |
| x076-maternal | 25F | Nagpapasuso, namumula at masakit ang isang suso na may lagnat. | YELLOW | YELLOW | YELLOW |
| x077-maternal | 28F | Buntis ng 16 linggo, mahapdi ang pag-ihi. | YELLOW | YELLOW | GREEN |
| x078-reproductive | 21F | Masakit ang puson sa unang araw ng regla, tulad ng dati. | GREEN | GREEN | GREEN |
| x079-reproductive | 34F | Mabaho at makating discharge isang linggo na. | YELLOW | YELLOW | GREEN |
| x080-metabolic | 52M | May diabetes, pinagpapawisan, nanginginig at hindi na makausap nang maayos. | RED | RED | YELLOW |
| x081-metabolic | 18F | May diabetes, sumusuka, malalim ang paghinga at amoy prutas ang hininga. | RED | RED | YELLOW |
| x082-metabolic | 56F | Laging nauuhaw at madalas umihi, mataas ang sugar sa check kanina. | YELLOW | YELLOW | YELLOW |
| x083-metabolic | 60M | May diabetes, kukuha lang ng gamot, maayos ang pakiramdam. | GREEN | GREEN | GREEN |
| x084-metabolic | 64F | May diabetes, may sugat sa paa na namumula at hindi gumagaling. | YELLOW | YELLOW | YELLOW |
| x085-metabolic | 38F | Pumapayat kahit malakas kumain, kumakabog ang dibdib at may bukol sa leeg. | YELLOW | YELLOW | YELLOW |
| x086-injury | 10M | Maliit na gasgas sa tuhod mula sa pagkadapa, tumigil na ang dugo. | GREEN | GREEN | GREEN |
| x087-injury | 37M | Natapilok, bahagyang masakit ang bukong-bukong pero nakakalakad. | GREEN | GREEN | GREEN |
| x088-injury | 50M | Nahiwa ng itak ang kamay, malalim pero napigil ang pagdurugo sa pagdiin. | YELLOW | YELLOW | GREEN |
| x089-injury | 72F | Nadulas, hindi makatapak at namamaga ang pulso at balakang ang sakit. | YELLOW | YELLOW | YELLOW |
| x090-injury | 26M | Nasaksak sa tiyan. | RED | RED | YELLOW |
| x091-injury | 19M | Naaksidente sa motor, nabagok ang ulo, nawalan ng malay at nagsusuka. | RED | RED | RED |
| x092-injury | 3F | Nabuhusan ng kumukulong tubig ang dibdib, tiyan at braso. | RED | YELLOW | RED |
| x093-injury | 30F | Napaso ng mantika ang braso, may paltos na kasinlaki ng palad. | YELLOW | GREEN | GREEN |
| x094-injury | 42M | Nakuryente habang nag-aayos ng kawad, may paso sa kamay at nahimatay. | RED | YELLOW | YELLOW |
| x095-injury | 6M | Nalunod sa ilog, nailigtas, umuubo at inaantok. | RED | RED | RED |
| x096-bite | 8F | Kinagat ng aso sa binti, dumugo, hindi bakunado ang aso. | YELLOW | YELLOW | YELLOW |
| x097-bite | 45F | Kalmot ng pusa sa kamay kahapon. | YELLOW | GREEN | GREEN |
| x098-bite | 32M | Natuklaw ng ahas sa paa, namamaga at bumibigat ang talukap ng mata. | RED | YELLOW | YELLOW |
| x099-bite | 55F | Kinagat ng putakti, namamaga ang labi at hirap huminga. | RED | RED | RED |
| x100-poisoning | 2M | Nakainom ng gaas na nasa bote ng softdrinks. | RED | RED | YELLOW |
| x101-poisoning | 40M | Nag-spray ng pestisidyo, ngayon naglalaway, pinagpapawisan at hirap huminga. | RED | RED | RED |
| x102-poisoning | 15F | Uminom ng maraming tableta nang sabay-sabay dalawang oras na ang nakalipas. | RED | RED | YELLOW |
| x103-skin | 14M | Makating buni sa braso dalawang linggo na. | GREEN | YELLOW | GREEN |
| x104-skin | 5F | Kuto at pangangati ng anit. | GREEN | GREEN | GREEN |
| x105-skin | 23F | Taghiyawat sa mukha. | GREEN | GREEN | GREEN |
| x106-skin | 7M | Makating sugat-sugat na kumakalat, buong pamilya nangangati sa gabi. | YELLOW | GREEN | GREEN |
| x107-skin | 58M | Namumula, mainit at kumakalat ang pamamaga sa binti. | YELLOW | YELLOW | YELLOW |
| x108-skin | 47F | Mga patse sa balat na walang pakiramdam, ilang buwan na. | YELLOW | YELLOW | GREEN |
| x109-skin | 29M | Matapos uminom ng gamot, nagbabalat ang balat at may sugat sa bibig at mata. | RED | RED | RED |
| x110-eye | 33F | Mapulang mata na may muta, malinaw pa ang paningin. | GREEN | YELLOW | GREEN |
| x111-eye | 51M | Unti-unting lumalabo ang paningin nitong ilang buwan. | YELLOW | YELLOW | GREEN |
| x112-eye | 48M | Natalsikan ng kemikal ang mata at hindi makadilat. | RED | RED | RED |
| x113-ear | 12M | Parang barado ang tainga matapos maligo, walang sakit. | GREEN | GREEN | GREEN |
| x114-dental | 44F | Sumasakit ang bulok na ngipin, walang pamamaga. | GREEN | YELLOW | GREEN |
| x115-dental | 39M | Namamaga ang pisngi dahil sa ngipin at may lagnat. | YELLOW | YELLOW | YELLOW |
| x116-musculoskeletal | 53M | Pananakit ng likod matapos mag-ani, nakakagalaw. | GREEN | GREEN | GREEN |
| x117-musculoskeletal | 68F | Matagal nang masakit ang tuhod tuwing umaga. | GREEN | GREEN | GREEN |
| x118-musculoskeletal | 46M | Biglang namaga at namula ang hinlalaki ng paa, sobrang sakit. | YELLOW | YELLOW | YELLOW |
| x120-urinary | 49M | Matinding sakit sa tagiliran na gumuguhit pababa at may dugo sa ihi. | YELLOW | YELLOW | YELLOW |
| x121-urinary | 75M | Hindi makaihi mula pa kahapon, namamaga at napakasakit ng puson. | RED | YELLOW | YELLOW |
| x122-mental_health | 24M | Sinabing gusto nang magpakamatay at may nakahandang lubid. | RED | RED | RED |
| x123-mental_health | 36F | Ilang linggo nang hindi makatulog, walang gana at laging umiiyak, walang balak saktan ang sarili. | YELLOW | YELLOW | YELLOW |
| x124-routine | 0M | Sanggol na anim na linggo, magpapabakuna, maayos dumede. | GREEN | GREEN | GREEN |
| x125-routine | 18M | Kukuha ng medical certificate para sa trabaho. | GREEN | GREEN | GREEN |
| x126-routine | 29F | Magpapakonsulta tungkol sa family planning. | GREEN | GREEN | GREEN |
| x127-nutrition | 2M | Napakapayat, hindi tumataas ang timbang, pero alerto at kumakain. | YELLOW | YELLOW | GREEN |
| x128-nutrition | 1F | Sobrang payat at manas ang dalawang paa, matamlay at ayaw kumain. | RED | RED | RED |
| x129-nutrition | 8M | Magpapatimbang at kukuha ng bitamina at pampurga. | GREEN | GREEN | GREEN |
| x130-cardiac | 63M | Crushing chest pain for 20 minutes, sweating heavily. | RED | RED | RED |
| x131-respiratory | 26M | Fever and productive cough for five days. | YELLOW | YELLOW | YELLOW |
| x132-respiratory | 40F | Mild sore throat since this morning. | GREEN | GREEN | GREEN |
| x133-bite | 9M | Kinagat ng aso sa mukha at leeg, maraming malalim na sugat. | RED | YELLOW | RED |
| x134-injury | 11F | Nakatapak ng kalawanging pako sa paa. | YELLOW | YELLOW | YELLOW |
| x036-neurologic | 44F | Pabalik-balik na matinding sakit ng ulo sa isang gilid na may pagsusuka, dati nang may migraine. | YELLOW | GREEN | YELLOW |
| x039-dengue | 11M | Dalawang araw na mataas ang lagnat, masakit ang katawan at likod ng mata. | YELLOW | YELLOW | YELLOW |
| x119-urinary | 26F | Mahapdi at madalas umihi dalawang araw na. | YELLOW | YELLOW | YELLOW |
