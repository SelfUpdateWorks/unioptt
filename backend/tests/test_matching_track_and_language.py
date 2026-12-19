"""Regressions from the 18 December 2026 manual test round (Tevfik Fikret and
Hisar profiles). See docs/psychometric-findings-log.md F42."""
import asyncio

from app.schemas.student import StudentVectorInput
from app.services import matching as m


def _student(**over) -> StudentVectorInput:
    base = dict(
        city_of_residence="Ankara", birth_year=2007, primary_citizenship="TR",
        high_school_name="Hisar School", curriculum_type="AP5_TRACK",
        gpa_unweighted=3.5, max_annual_budget_usd=80000,
        languages=[{"language_code": "AR", "cefr_level": "C2"}],
    )
    base.update(over)
    return StudentVectorInput(**base)


def test_ap_track_does_not_imply_german():
    # H+ (direct entry) is about the diploma, not the language.
    assert "AP5_TRACK" in m.GERMAN_H_PLUS_CURRICULA
    assert "AP5_TRACK" not in m.GERMAN_TAUGHT_CURRICULA
    res = asyncio.run(m.run_matching(_student())).results
    assert not [r for r in res if r.language_of_instruction == "DE"]


def test_german_taught_curriculum_still_opens_german_programmes():
    s = _student(high_school_name="Özel Sankt Georg Avusturya Lisesi",
                 curriculum_type="MATURA")
    res = asyncio.run(m.run_matching(s)).results
    assert any(r.language_of_instruction == "DE" for r in res)


def test_track_speaks_when_no_grade_does():
    grades, _ = m._expected_disciplines(_student(high_school_track="dil"), {})
    assert "Humanities" in grades and "Engineering & Technology" not in grades
    grades, _ = m._expected_disciplines(_student(), {})
    assert grades == set()


def test_grades_win_over_track():
    s = _student(high_school_track="dil", subject_grades={"Math": 95, "Physics": 90})
    grades, _ = m._expected_disciplines(s, {})
    assert "Engineering & Technology" in grades


def test_no_school_is_credited_a_language_it_does_not_teach():
    """Whole-list audit. For every school in high_schools_turkey.json, the
    languages the engine lets a student through on without listing them
    (school exemption, or a German-taught curriculum) must be languages the
    school actually teaches. Under the old H+ rule this failed for 59
    schools (2 AP, 57 IB)."""
    seen, bad = set(), []
    for school in m._load_high_schools().values():
        if id(school) in seen:
            continue
        seen.add(id(school))
        taught = {m._LANGUAGE_NAME_TO_CODE.get(p.strip().lower())
                  for p in str(school.get("language", "")).split(",")} - {None}
        s = _student(high_school_name=school["name"],
                     curriculum_type=school["curriculum_type"])
        implied = set(m._exempt_language_codes(s))
        if school["curriculum_type"] in m.GERMAN_TAUGHT_CURRICULA:
            implied.add("DE")
        if implied - taught:
            bad.append((school["name"], sorted(implied - taught)))
    assert not bad, bad
