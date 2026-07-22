"""
Unit tests for task_generator.py

Run with:
    cd backend && python -m pytest tests/test_task_generator.py -v

Tests confirm the two primary examples from the spec, plus edge cases.
No mocking needed — the generator is a pure function.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.task_generator import generate_tasks, PrepTask
from app.schemas.student import StudentVectorInput, LanguageProficiency, TalentProfile
from app.schemas.matching import ProgramMatchResult


# ── Shared fixtures ────────────────────────────────────────────────────────────

def _base_student(**overrides) -> StudentVectorInput:
    defaults = dict(
        student_id             = "test-student-001",
        city_of_residence      = "Istanbul",
        birth_year             = 2005,
        primary_citizenship    = "TR",
        high_school_tier       = "STANDARD",
        curriculum_type        = "ANADOLU_LISESI",
        gpa_unweighted         = 3.2,
        max_annual_budget_usd  = 25000,
        languages              = [LanguageProficiency(language_code="EN", cefr_level="B1")],
        talents                = [],
    )
    defaults.update(overrides)
    return StudentVectorInput(**defaults)


def _base_match(**overrides) -> ProgramMatchResult:
    defaults = dict(
        university_name        = "Test University",
        program_name           = "Computer Science",
        country                = "UK",
        city                   = "London",
        match_score            = 75.0,
        language_of_instruction= "English",
        gross_tuition_usd      = 20000,
        net_tuition_usd        = 20000,
        monthly_living_cost_usd= 1200,
        total_annual_cost_usd  = 34400,
        is_dual_degree         = False,
        pathway_type           = "Direct Entry",
        scholarships_awarded   = [],
        match_rationale        = "Good fit.",
        remediation_steps      = [],
        requires_portfolio     = False,
        confidence             = 0.8,
    )
    defaults.update(overrides)
    return ProgramMatchResult(**defaults)


# ══════════════════════════════════════════════════════════════════════════════
# Spec example 1: B1 English → program requires IELTS 6.5 (B2)
# Expected: language upgrade task is generated
# ══════════════════════════════════════════════════════════════════════════════

def test_language_gap_b1_to_b2_generates_task():
    """Student has B1, program needs B2 — a language task must be generated."""
    student = _base_student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="B1")],
    )
    match   = _base_match(
        language_of_instruction="English",
        country="UK",
    )
    # requirements.language.min_cefr = "B2" (explicitly set)
    requirements = {
        "_schema_version": 1,
        "language": {
            "min_cefr": "B2",
            "accepted_tests": [
                {"test_id": "ielts", "test_name": "IELTS Academic",
                 "min_score": "6.5", "cefr_equivalent": "B2"}
            ],
            "native_speaker_exempt": None,
            "source": "official",
            "confidence": "high",
            "last_verified": "2025-01-10",
        },
    }

    tasks = generate_tasks(student, match, requirements)
    lang_tasks = [t for t in tasks if t.category == "language"]

    assert len(lang_tasks) == 1, "Expected exactly one language task"
    t = lang_tasks[0]
    assert t.task_id  == "t_lang_en_to_b2"
    assert t.priority == "critical"   # blocking AND ≥ 6 months → "critical"
    assert t.is_blocking is True
    assert "B1" in t.reason
    assert "B2" in t.reason
    assert t.estimated_duration_months == 6
    assert t.effort_level == "medium"
    assert t.related_requirement == "requirements.language.min_cefr"
    print(f"  ✓  Language task generated: '{t.title}'")
    print(f"     reason: {t.reason}")
    print(f"     completion_rule: {t.completion_rule}")


# ══════════════════════════════════════════════════════════════════════════════
# Spec example 2: Student already satisfies the language requirement
# Expected: no language task generated
# ══════════════════════════════════════════════════════════════════════════════

def test_language_satisfied_no_task():
    """Student has C1, program needs B2 — no language task should be generated."""
    student = _base_student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="C1")],
    )
    match   = _base_match(language_of_instruction="English")
    requirements = {
        "_schema_version": 1,
        "language": {
            "min_cefr": "B2",
            "source": "official",
            "confidence": "high",
            "last_verified": "2025-01-10",
        },
    }

    tasks     = generate_tasks(student, match, requirements)
    lang_tasks = [t for t in tasks if t.category == "language"]

    assert len(lang_tasks) == 0, (
        f"Expected no language tasks, got: {[t.task_id for t in lang_tasks]}"
    )
    print("  ✓  No language task generated (C1 ≥ B2)")


def test_language_exact_match_no_task():
    """Student has exactly B2, program needs B2 — no task."""
    student = _base_student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="B2")],
    )
    match   = _base_match(language_of_instruction="English")
    requirements = {
        "_schema_version": 1,
        "language": {"min_cefr": "B2", "source": "official", "confidence": "high"},
    }

    tasks     = generate_tasks(student, match, requirements)
    lang_tasks = [t for t in tasks if t.category == "language"]

    assert len(lang_tasks) == 0
    print("  ✓  No language task generated (B2 = B2)")


# ══════════════════════════════════════════════════════════════════════════════
# German C1 requirement
# ══════════════════════════════════════════════════════════════════════════════

def test_german_gap_generates_critical_task():
    """B2 German student applying to German-language program (needs C1) → critical task."""
    student = _base_student(
        languages=[LanguageProficiency(language_code="DE", cefr_level="B2")],
    )
    match   = _base_match(
        language_of_instruction="German",
        country="Germany",
    )
    requirements = {
        "_schema_version": 1,
        "language": {"min_cefr": "C1", "source": "official", "confidence": "high"},
    }

    tasks     = generate_tasks(student, match, requirements)
    lang_tasks = [t for t in tasks if t.category == "language"]

    assert len(lang_tasks) == 1
    t = lang_tasks[0]
    assert t.task_id        == "t_lang_de_to_c1"
    assert t.priority       == "critical"   # blocking AND ≥ 6 months → critical
    assert t.is_blocking    is True
    assert t.cta_url is not None
    print(f"  ✓  German C1 task: '{t.title}'")
    print(f"     cta: {t.cta_label} → {t.cta_url}")


def test_german_no_language_in_profile():
    """Student has no German at all — treated as worse than A1, large gap."""
    student = _base_student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="C1")],
    )
    match   = _base_match(
        language_of_instruction="German",
        country="Germany",
    )
    requirements = {
        "_schema_version": 1,
        "language": {"min_cefr": "C1", "source": "official", "confidence": "high"},
    }

    tasks     = generate_tasks(student, match, requirements)
    lang_tasks = [t for t in tasks if t.category == "language"]

    assert len(lang_tasks) == 1
    t = lang_tasks[0]
    assert t.priority == "critical"   # gap of 5 steps = critical
    assert t.estimated_duration_months >= 18
    assert "profilde" in t.reason.lower() or "kaydı" in t.reason.lower()
    print(f"  ✓  No-German task (critical, {t.estimated_duration_months} months)")


# ══════════════════════════════════════════════════════════════════════════════
# Fallback: requirements is None
# ══════════════════════════════════════════════════════════════════════════════

def test_null_requirements_falls_back_gracefully():
    """
    When requirements is None (not yet populated), the generator must not crash.
    It should still produce tasks via country-level fallbacks.
    """
    student = _base_student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="B1")],
    )
    match   = _base_match(
        language_of_instruction="English",
        country="UK",
        remediation_steps=["Dil sınavı sertifikası gerekiyor"],
    )

    tasks = generate_tasks(student, match, None)

    assert len(tasks) > 0, "Expected tasks even with null requirements"
    categories = {t.category for t in tasks}
    # Must generate at least a language task (B1 vs B2 default) and a deadline task
    assert "language" in categories
    assert "application" in categories
    print(f"  ✓  Null requirements: {len(tasks)} tasks generated")
    print(f"     categories: {sorted(categories)}")


# ══════════════════════════════════════════════════════════════════════════════
# Academic tasks from remediation_steps
# ══════════════════════════════════════════════════════════════════════════════

def test_remediation_steps_become_academic_tasks():
    """Matching engine remediation steps → academic prep tasks."""
    student = _base_student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="C1")],
    )
    match   = _base_match(
        language_of_instruction="English",
        remediation_steps=[
            "Studienkolleg tamamla",
            "Matematik ön şartı doğrula",
        ],
    )

    tasks     = generate_tasks(student, match, {})
    acad      = [t for t in tasks if t.category == "academic"]

    assert len(acad) == 2
    studienkolleg = next(t for t in acad if t.task_id == "t_studienkolleg")
    assert studienkolleg.priority == "critical"
    assert studienkolleg.estimated_duration_months == 12
    print(f"  ✓  {len(acad)} academic tasks from remediation_steps")
    print(f"     studienkolleg priority: {studienkolleg.priority}")


def test_language_remediation_step_not_duplicated():
    """A language-related remediation step must NOT become an academic task."""
    student = _base_student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="B1")],
    )
    match   = _base_match(
        language_of_instruction="English",
        remediation_steps=["IELTS B2+ sertifikası gerekiyor"],
    )

    tasks     = generate_tasks(student, match, {})
    acad      = [t for t in tasks if t.category == "academic"]
    lang      = [t for t in tasks if t.category == "language"]

    assert len(acad) == 0, "Language remediation step should not become academic task"
    assert len(lang) >= 1, "Language task should still be generated from profile gap"
    print("  ✓  Language remediation step filtered from academic tasks")


# ══════════════════════════════════════════════════════════════════════════════
# Portfolio
# ══════════════════════════════════════════════════════════════════════════════

def test_portfolio_not_required_no_task():
    student = _base_student()
    match   = _base_match(requires_portfolio=False)
    reqs    = {"portfolio": {"required": False}}
    tasks   = [t for t in generate_tasks(student, match, reqs) if t.category == "portfolio"]
    assert len(tasks) == 0
    print("  ✓  No portfolio task when not required")


def test_portfolio_required_no_art_background_critical():
    student = _base_student(talents=[])
    match   = _base_match(requires_portfolio=True)
    reqs    = {"portfolio": {"required": True}}
    tasks   = [t for t in generate_tasks(student, match, reqs) if t.category == "portfolio"]
    assert len(tasks) == 1
    assert tasks[0].priority == "critical"
    assert tasks[0].task_id  == "t_portfolio_create"
    print(f"  ✓  Critical portfolio task: '{tasks[0].title}'")


def test_portfolio_required_with_art_background_high():
    student = _base_student(
        talents=[TalentProfile(
            category="ART", title="Painter", branch="Oil Painting", level="HOBBYIST"
        )]
    )
    match   = _base_match(requires_portfolio=True)
    reqs    = {"portfolio": {"required": True}}
    tasks   = [t for t in generate_tasks(student, match, reqs) if t.category == "portfolio"]
    assert len(tasks) == 1
    assert tasks[0].priority == "high"
    assert tasks[0].task_id  == "t_portfolio_strengthen"
    print(f"  ✓  High priority portfolio task (has art background): '{tasks[0].title}'")


def test_portfolio_fallback_to_match_result():
    """When requirements.portfolio is empty, use match_result.requires_portfolio."""
    student = _base_student(talents=[])
    match   = _base_match(requires_portfolio=True)
    reqs    = {}   # no portfolio section
    tasks   = [t for t in generate_tasks(student, match, reqs) if t.category == "portfolio"]
    assert len(tasks) == 1
    assert tasks[0].priority == "critical"
    print("  ✓  Portfolio fallback to match_result.requires_portfolio")


# ══════════════════════════════════════════════════════════════════════════════
# Financial
# ══════════════════════════════════════════════════════════════════════════════

def test_budget_covers_cost_no_gap_task():
    student = _base_student(max_annual_budget_usd=40000)
    match   = _base_match(total_annual_cost_usd=30000)
    tasks   = [t for t in generate_tasks(student, match, {}) if t.task_id == "t_financial_gap"]
    assert len(tasks) == 0
    print("  ✓  No financial gap task when budget covers cost")


def test_budget_deficit_generates_task():
    student = _base_student(max_annual_budget_usd=15000)
    match   = _base_match(total_annual_cost_usd=30000)
    tasks   = [t for t in generate_tasks(student, match, {}) if t.task_id == "t_financial_gap"]
    assert len(tasks) == 1
    t = tasks[0]
    assert t.priority == "high"
    assert "$15,000" in t.reason or "15,000" in t.reason
    print(f"  ✓  Financial gap task: '{t.title}'")


def test_apply_scholarship_always_surfaces():
    """🏅 scholarships (apply-required) must always generate a task."""
    student = _base_student(max_annual_budget_usd=40000)
    match   = _base_match(
        total_annual_cost_usd=30000,
        scholarships_awarded=["🏅 TEV-DAAD"],
    )
    tasks = [t for t in generate_tasks(student, match, {}) if t.category == "financial"]
    schol_tasks = [t for t in tasks if "tev" in t.task_id or "schol" in t.task_id]
    assert len(schol_tasks) >= 1
    print(f"  ✓  Apply-required scholarship task generated: '{schol_tasks[0].title}'")


# ══════════════════════════════════════════════════════════════════════════════
# Deadline
# ══════════════════════════════════════════════════════════════════════════════

def test_unknown_deadline_generates_critical_task():
    student = _base_student()
    match   = _base_match()
    tasks   = [t for t in generate_tasks(student, match, {}) if t.task_id == "t_deadline_verify"]
    assert len(tasks) == 1
    assert tasks[0].priority    == "critical"
    assert tasks[0].is_blocking is True
    print(f"  ✓  Deadline verification task (critical): '{tasks[0].title}'")


def test_known_deadline_no_verify_task():
    student = _base_student()
    match   = _base_match()
    reqs    = {
        "application_deadlines": {
            "rolling_admissions": False,
            "items": [{"round": "main", "intake": "fall", "date": "2026-01-15"}],
        }
    }
    tasks = [t for t in generate_tasks(student, match, reqs) if t.task_id == "t_deadline_verify"]
    assert len(tasks) == 0
    print("  ✓  No deadline verify task when date is known")


# ══════════════════════════════════════════════════════════════════════════════
# Sort order
# ══════════════════════════════════════════════════════════════════════════════

def test_tasks_sorted_critical_first():
    """Critical tasks must appear before high/medium/low tasks."""
    student = _base_student(
        languages=[LanguageProficiency(language_code="DE", cefr_level="A2")],
        max_annual_budget_usd=5000,
    )
    match   = _base_match(
        language_of_instruction="German",
        country="Germany",
        total_annual_cost_usd=20000,
        requires_portfolio=False,
        remediation_steps=["Studienkolleg tamamla"],
    )

    tasks = generate_tasks(student, match, None)
    priorities = [t.priority for t in tasks]
    _order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    for i in range(len(priorities) - 1):
        assert _order[priorities[i]] <= _order[priorities[i + 1]], (
            f"Sort violation at index {i}: {priorities[i]} before {priorities[i + 1]}"
        )
    print(f"  ✓  Tasks sorted correctly: {priorities}")


def test_no_duplicate_task_ids():
    """task_id must be unique within a task list."""
    student = _base_student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="A2")],
        talents=[TalentProfile(
            category="ART", title="Designer", branch="Graphic", level="HOBBYIST"
        )],
        max_annual_budget_usd=5000,
    )
    match   = _base_match(
        language_of_instruction="English",
        country="UK",
        requires_portfolio=True,
        total_annual_cost_usd=30000,
        scholarships_awarded=["🏅 Chevening"],
        remediation_steps=["Matematik ön şartını tamamla"],
    )

    tasks = generate_tasks(student, match, None)
    ids   = [t.task_id for t in tasks]
    assert len(ids) == len(set(ids)), f"Duplicate task_ids found: {ids}"
    print(f"  ✓  No duplicate task_ids across {len(tasks)} tasks")


# ══════════════════════════════════════════════════════════════════════════════
# Runner
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    tests = [
        test_language_gap_b1_to_b2_generates_task,
        test_language_satisfied_no_task,
        test_language_exact_match_no_task,
        test_german_gap_generates_critical_task,
        test_german_no_language_in_profile,
        test_null_requirements_falls_back_gracefully,
        test_remediation_steps_become_academic_tasks,
        test_language_remediation_step_not_duplicated,
        test_portfolio_not_required_no_task,
        test_portfolio_required_no_art_background_critical,
        test_portfolio_required_with_art_background_high,
        test_portfolio_fallback_to_match_result,
        test_budget_covers_cost_no_gap_task,
        test_budget_deficit_generates_task,
        test_apply_scholarship_always_surfaces,
        test_unknown_deadline_generates_critical_task,
        test_known_deadline_no_verify_task,
        test_tasks_sorted_critical_first,
        test_no_duplicate_task_ids,
    ]

    passed = failed = 0
    for fn in tests:
        try:
            print(f"\n{fn.__name__}")
            fn()
            passed += 1
        except AssertionError as e:
            print(f"  ✗  FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"  ✗  ERROR: {type(e).__name__}: {e}")
            failed += 1

    print(f"\n{'─' * 50}")
    print(f"Results: {passed} passed, {failed} failed / {len(tests)} total")
    if failed:
        sys.exit(1)
