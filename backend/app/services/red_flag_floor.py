"""Code-level safety floor: unambiguous danger signs always become RED.

Runs after the model. It can only raise the level, never lower it. The patterns are
keyword rules in Tagalog and English and are NOT clinician-reviewed; they will miss
wordings they do not list, so a result without a flag is not reassurance.
"""
import re

# Word roots are used where Tagalog adds prefixes and infixes (tuklaw -> tinuklaw).
_PREGNANT = r"buntis|nagdadalantao|kabuwanan|pregnan"
_BLOOD = r"dugo|dudugo|agas|spotting|\bblood\b|bleeding"
_AFTER_BIRTH = r"[nm]anganak|[nm]anganganak|kapapanganak|kakapanganak|bagong panganak|panganganak|" \
    r"after (delivery|giving birth)|postpartum"
_FEVER = r"lagnat|inaapoy|fever"
_SWALLOWED = r"inom|lunok|lumunok|lagok|drank|swallow|\btook\b"
_EYE = r"\bmata\b|\beyes?\b"
_YOUNG = r"(araw|linggo|isang buwan|dalawang buwan)\w*( pa lang)?,? (na )?(gulang na )?(na )?(sanggol|baby)|" \
    r"(sanggol|baby( ko)?) (na )?(\w+ )?(araw|linggo|isang buwan|dalawang buwan)"

# Each rule: (label shown to the BHW, patterns that must ALL be present).
_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("Bleeding in pregnancy", (_PREGNANT, _BLOOD)),
    ("Waters broken in pregnancy",
     (_PREGNANT, r"panubigan|tubig (ko|niya)|tumatagas na tubig|water (broke|breaking)")),
    ("Baby moving less",
     (_PREGNANT, r"hindi (na )?(maramdamang )?(gumagalaw|sumisipa)|walang (sipa|galaw)|"
                 r"tumigil (na )?ang (galaw|sipa)|not (moving|kicking)")),
    ("Severe headache or vision change in pregnancy",
     (_PREGNANT, r"(matinding?|grabeng?) (ang )?sakit ng ulo|(lalabo|labo ng paningin)|kumikislap|"
                 r"blurred vision|severe headache")),
    ("Fever or bleeding after delivery", (_AFTER_BIRTH, f"{_FEVER}|mabaho|nangangamoy|{_BLOOD}")),
    ("Possible ectopic pregnancy",
     (r"hindi dinatnan|missed period", r"(matinding?|napakasakit|severe).*(puson|gilid|pelvic)")),
    ("Dengue warning sign",
     (f"{_FEVER}|dengue",
      r"dugo (ang |sa )?(gilagid|ilong)|dumudugo ang (gilagid|ilong)|suka\w* (ng )?dugo|"
      r"(itim|nangingitim) (po )?ang dumi|black stool|malamig ang (mga )?kamay at paa|nanlalamig")),
    ("Snake bite", (r"tuklaw|tinuklaw|ahas|snake",
                    r"tuklaw|tinuklaw|kagat|kinagat|sinakmal|\bbit(e|ten)?\b")),
    ("Animal bite to head or neck",
     (r"kagat|kinagat|sinakmal|\bbit(e|ten)\b", r"mukha|pisngi|leeg|\bulo\b|face|neck")),
    ("Electric shock with injury or fainting",
     (r"kuryente|live wire|electrocut",
      r"himatay|hinimatay|nawalan ng (malay|ulirat)|paso|sunog|faint|burn")),
    ("Burn on face or trunk",
     (r"paso\b|napaso|nabuhusan|natapunan|nasunog|sunog|nasabugan|scald|\bburn(ed|t|s)?\b",
      r"kumukulo|mainit|paputok|apoy|sunog|paso|scald|burn", r"dibdib|tiyan|mukha|leeg|chest|face|abdomen")),
    ("Unable to urinate",
     (r"hindi (na )?(maka|uma|umi|um)ihi|ayaw lumabas ng ihi|cannot urinate|unable to urinate",)),
    ("Swallowed poison or chemical",
     (_SWALLOWED, r"\bgaas\b|kerosene|pestisid|pesticide|insecticide|lason|poison|panlinis|"
                  r"bleach|zonrox|muriatic|asido")),
    ("Possible overdose",
     (_SWALLOWED, r"maraming (tableta|gamot)|isang banig|(sampu|dalawampu)\w* (na )?tableta|"
                  r"hindi alam kung ilan|overdose|many (pills|tablets)")),
    ("Chemical in the eye",
     (r"talsik|tumalsik|puwing|splash", r"kemikal|muriatic|asido|zonrox|bleach|chemical|acid", _EYE)),
    ("Self-harm risk",
     (r"magpakamatay|magpapakamatay|bigti|gusto ko na(ng| pong)? (mamatay|mawala)|suicid|"
      r"sinadyang uminom|kill (myself|himself|herself)",)),
    ("Penetrating wound",
     (r"saksak|sinaksak|tinusok|tinaga|baril|binaril|\bstab|gunshot",
      r"tiyan|tagiliran|dibdib|leeg|\bulo\b|likod|chest|abdomen|neck|head")),
    ("Severe drug reaction",
     (r"gamot|antibiotic|medicine", r"balat|paltos|maltos|peeling|blister", r"paltos|maltos|balat|sugat|peel",
      f"bibig|{_EYE}|buong katawan|mouth")),
    ("Young infant unwell",
     (_YOUNG, f"{_FEVER}|mainit|ayaw (dumede|sumuso)|matamlay|hirap gisingin|naninilaw")),
]
_NEGATION = re.compile(r"\b(wala|walang|hindi|no|not|without|never)\b(\s+\w+){0,2}\s*$")
_CLAUSE_BREAK = re.compile(r"[,.;!?]|\bpero\b|\bbut\b")


def _present(pattern: str, text: str) -> bool:
    """True if the pattern occurs and is not negated earlier in the same clause."""
    for match in re.finditer(pattern, text):
        clause = _CLAUSE_BREAK.split(text[: match.start()])[-1]
        if not _NEGATION.search(clause):
            return True
    return False


def find_red_flags(patient_data: dict) -> list[str]:
    """Return labels of the danger signs in the complaint, follow-up answers and SpO2."""
    answers = patient_data.get("followup_answers") or {}
    said = [patient_data.get("chief_complaint") or ""]
    said += [str(a) for a in answers.values()] if isinstance(answers, dict) else []
    text = ". ".join(said).lower()
    flags = [label for label, patterns in _RULES if all(_present(p, text) for p in patterns)]
    spo2 = re.match(r"\s*(\d+)", str(patient_data.get("spo2") or ""))
    if spo2 and 0 < int(spo2[1]) < 92:
        flags.append("Oxygen saturation below 92%")
    return flags


def apply_red_flag_floor(patient_data: dict, result: dict) -> dict:
    """Raise the result to RED when a danger sign is present; record why."""
    flags = find_red_flags(patient_data)
    if not flags:
        return result
    result["safety_flags"] = flags
    if result.get("triage_level") != "RED":
        result["triage_level"] = "RED"
        soap = dict(result.get("soap_summary") or {})
        soap["P"] = (f"RED (safety rule: {', '.join(flags)}). Refer to RHU/hospital immediately. "
                     f"{soap.get('P', '')}").strip()
        result["soap_summary"] = soap
    return result
