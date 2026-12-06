"""Prompt for the MedGemma 2 independent second-opinion triage rating."""

LEVEL_DEFINITIONS = (
    "RED = life-threatening or needs emergency referral now.\n"
    "YELLOW = needs clinician evaluation today, not immediately life-threatening.\n"
    "GREEN = can be managed with home care and routine follow-up."
)

_FIELDS = [
    ("age", "Age"),
    ("sex", "Sex"),
    ("bp", "BP"),
    ("temperature", "Temperature"),
    ("heart_rate", "Heart rate"),
    ("spo2", "SpO2"),
]


def _present(value) -> bool:
    return value is not None and str(value).strip() != ""


def build_second_opinion_prompt(patient_data: dict) -> str:
    lines = []
    if _present(patient_data.get("chief_complaint")):
        lines.append(f"Chief complaint: {str(patient_data['chief_complaint']).strip()}")
    for key, label in _FIELDS:
        value = patient_data.get(key)
        if _present(value):
            lines.append(f"{label}: {str(value).strip()}")
    answers = patient_data.get("followup_answers")
    if isinstance(answers, dict):
        qa = [(q, a) for q, a in answers.items() if _present(a)]
        if qa:
            lines.append("Follow-up answers:")
            lines.extend(f"- {q}: {str(a).strip()}" for q, a in qa)
    if _present(patient_data.get("image_findings")):
        lines.append(f"Image findings: {str(patient_data['image_findings']).strip()}")

    return (
        "You are a clinical triage assistant giving an independent rating for a "
        "barangay health worker.\n\n"
        f"Triage levels:\n{LEVEL_DEFINITIONS}\n\n"
        "Rate the patient independently, using only the data below. "
        "If you are torn between two levels, choose the more urgent one.\n"
        'Answer ONLY with JSON: {"level": "RED|YELLOW|GREEN", "reason": "<one sentence>"}\n\n'
        "Patient:\n" + "\n".join(lines)
    )
