import json
from pathlib import Path

import pytest

from app.services.red_flag_floor import apply_red_flag_floor, find_red_flags


def patient(complaint, **extra):
    return {"chief_complaint": complaint, "age": 30, "followup_answers": None, **extra}


@pytest.mark.parametrize("complaint", [
    "Buntis ng 33 linggo, pumutok na ang panubigan at may paghilab.",
    "Buntis ng 28 linggo, halos hindi na sumisipa ang baby buong araw.",
    "Limang araw matapos manganak, mataas ang lagnat at mabaho ang lumalabas.",
    "Bumaba na ang lagnat pero sumusuka at malamig ang kamay at paa.",
    "Ika-limang araw ng lagnat, dumudugo ang gilagid.",
    "Natuklaw ng ahas sa paa, namamaga.",
    "Kinagat ng aso sa mukha at leeg.",
    "Nakuryente habang nag-aayos ng kawad at nahimatay.",
    "Nabuhusan ng kumukulong tubig ang dibdib at braso.",
    "Hindi makaihi mula pa kahapon.",
    "Nakainom ng gaas na nasa bote ng softdrinks.",
    "Natalsikan ng muriatic acid ang mata.",
    "Nasaksak sa tiyan.",
    "Pregnant, heavy bleeding since this morning.",
    "Snake bite on the ankle.",
])
def test_danger_signs_are_found(complaint):
    assert find_red_flags(patient(complaint))


@pytest.mark.parametrize("complaint", [
    "Buntis ng 20 linggo, prenatal check-up lang, gumagalaw ang baby.",
    "Buntis ng 12 linggo, walang pagdurugo, hihingi ng ferrous.",
    "Lagnat at sakit ng katawan, walang pagdurugo, nakakakain.",
    "Napaso ng mantika ang braso, may paltos.",
    "Sumakit ang sikmura, heartburn, nagpa-check ang dibdib.",
    "Kinagat ng aso sa binti, dumugo.",
    "Maliit na hiwa sa daliri, tumigil na ang dugo.",
    "Mapulang mata na may muta, malinaw ang paningin.",
    "Uminom ng gamot sa lagnat kaninang umaga.",
    "Hindi natuklaw ng ahas, nakakita lang.",
])
def test_routine_complaints_are_left_alone(complaint):
    assert find_red_flags(patient(complaint)) == []


def test_low_spo2_and_young_infant_fever():
    assert find_red_flags(patient("Ubo", spo2="89%"))
    assert find_red_flags(patient("Isang buwang sanggol, mainit at matamlay dumede.", age=0))
    assert not find_red_flags(patient("Sanggol na dalawang buwan, malakas dumede.", age=0))


def test_followup_answers_count_but_questions_do_not():
    asked = {"Dumudugo ba ang gilagid?": "Wala po."}
    assert not find_red_flags(patient("Lagnat tatlong araw.", followup_answers=asked))
    said = {"May iba pa?": "Itim po ang dumi niya."}
    assert find_red_flags(patient("Lagnat tatlong araw.", followup_answers=said))


def test_floor_only_raises_and_explains():
    result = {"triage_level": "GREEN", "triage_reason": "stable", "soap_summary": {"P": "home"}}
    out = apply_red_flag_floor(patient("Nasaksak sa tiyan."), result)
    assert out["triage_level"] == "RED"
    assert out["safety_flags"]
    assert out["soap_summary"]["P"].startswith("RED")
    calm = apply_red_flag_floor(patient("Sipon."), {"triage_level": "RED", "soap_summary": {}})
    assert calm["triage_level"] == "RED" and not calm.get("safety_flags")


@pytest.mark.parametrize("name", ["floor_paraphrases", "floor_paraphrases_b"])
def test_reworded_dangers_stay_caught(name):
    path = Path(__file__).parents[1] / "scripts" / "eval_data" / f"{name}.json"
    missed = [r for r in json.loads(path.read_text(encoding="utf-8")) if not find_red_flags(patient(r))]
    assert missed == []
