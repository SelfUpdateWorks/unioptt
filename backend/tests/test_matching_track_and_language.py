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
