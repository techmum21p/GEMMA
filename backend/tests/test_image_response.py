from models.schemas import TriageResponse


def test_photo_fields_survive_the_response_model():
    body = {"triage_level": "YELLOW", "triage_reason": "r", "top_conditions": [],
            "followup_questions": [], "disclaimer": "d",
            "soap_summary": {"S": "s", "O": "o", "A": "a", "P": "p"},
            "image_path": "exports/images/a.jpg", "image_findings": "crusted lesions"}
    out = TriageResponse(**body).model_dump()
    assert out["image_findings"] == "crusted lesions"
    assert out["image_path"] == "exports/images/a.jpg"
