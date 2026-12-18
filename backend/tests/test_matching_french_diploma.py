"""Regression: a LabelFrancÉducation profile (Saint Benoît) was shown German
programmes and no French ones, because the school lookup, the subject names
and the curriculum routing all missed. Diagnosed 18 December 2026."""
import asyncio

from app.schemas.student import StudentVectorInput
from app.services import matching as m


def _student(**over) -> StudentVectorInput:
    base = dict(
        city_of_residence="İstanbul", birth_year=2007, primary_citizenship="TR",
        high_school_name="Saint Benoît Fransız Lisesi", curriculum_type="FRENCH_BAC_BILATERAL",
        gpa_unweighted=3.5, max_annual_budget_usd=20000,
        subject_grades={"Turkish Literature": 90, "Social Sciences": 95, "Philosophy": 85},
        languages=[{"language_code": "TR", "cefr_level": "C2"},
                   {"language_code": "EN", "cefr_level": "B2"}],
    )
    base.update(over)
    return StudentVectorInput(**base)


def test_school_found_by_form_name_and_alias():
    assert m._exempt_language_codes(_student()) == {"FR"}
    assert m._exempt_language_codes(_student(high_school_name="lycee saint benoit")) == {"FR"}
    assert m._exempt_language_codes(
        _student(high_school_name="Özel Alman Lisesi (İstanbul)")) == {"DE"}


def test_unknown_school_gains_nothing():
    assert m._exempt_language_codes(_student(high_school_name="Some Other Lise")) == set()


def test_subject_names_share_one_vocabulary():
    assert m.canonical_subject_grades({"Türk Dili ve Edebiyatı": 90, "History": 80}) == {
        "Turkish Literature": 90, "Social Sciences": 80}
    grades, _ = m._expected_disciplines(_student(), {})
    assert "Humanities" in grades


def test_label_franc_education_is_a_turkish_diploma():
    assert "FRENCH_BAC_BILATERAL" in m.ANADOLU_CURRICULA
    remediation: list[str] = []
    assert m._curriculum_gate(_student(), {"country": "Germany"}, remediation)
    assert any("Studienkolleg" in r for r in remediation)


def test_french_programmes_open_and_german_taught_closed_without_german():
    res = asyncio.run(m.run_matching(_student())).results
    langs = {(r.university_name, r.program_name) for r in res}
    progs = {(p["university"], p["program"]): p for p in m._load_programs()}
    taught = {progs[k].get("language") for k in langs if k in progs}
    assert "FR" in taught
    assert "DE" not in taught


def test_result_flags_school_exemption():
    res = asyncio.run(m.run_matching(_student(high_school_name="Saint Michel Fransız Lisesi"))).results
    fr = [r for r in res if r.language_of_instruction == "FR"]
    en = [r for r in res if r.language_of_instruction == "EN"]
    assert fr and all(r.language_exempt_by_school for r in fr)
    assert en and not any(r.language_exempt_by_school for r in en)


def test_studienkolleg_note_asks_for_german_only_on_german_programmes():
    en: list[str] = []
    de: list[str] = []
    m._curriculum_gate(_student(), {"country": "Germany", "language": "EN"}, en)
    m._curriculum_gate(_student(), {"country": "Germany", "language": "DE"}, de)
    assert en and not any("B1 Almanca" in r for r in en)
    assert any("B1 Almanca" in r for r in de)
