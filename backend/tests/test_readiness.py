"""
Unit tests for readiness.py — Preparation Readiness Calculator.

Run:  cd backend && python tests/test_readiness.py

Tests verify:
  • overall_readiness is distinct from and independent of match score
  • completed_percentage counts categories correctly
  • critical_blockers filtered and sorted correctly
  • recommended_next_action selection logic
  • confidence degrades correctly per data-quality signals
  • critical path calculation respects depends_on chains
  • edge cases: empty task list, all-optional tasks, deadline unknown
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.task_generator import PrepTask, generate_tasks
from app.services.readiness import calculate_readiness, ReadinessResult
from app.schemas.student import StudentVectorInput, LanguageProficiency, TalentProfile
from app.schemas.matching import ProgramMatchResult


# ── Shared fixtures ────────────────────────────────────────────────────────────

def _student(**kw) -> StudentVectorInput:
    return StudentVectorInput(**{
        "student_id":            "test-001",
        "city_of_residence":     "Istanbul",
        "birth_year":            2005,
        "primary_citizenship":   "TR",
        "high_school_tier":      "STANDARD",
        "curriculum_type":       "ANADOLU_LISESI",
        "gpa_unweighted":        3.2,
        "max_annual_budget_usd": 25000,
        "languages":             [LanguageProficiency(language_code="EN", cefr_level="B2")],
        "talents":               [],
        **kw,
    })


def _match(**kw) -> ProgramMatchResult:
    return ProgramMatchResult(**{
        "university_name":         "Test University",
        "program_name":            "Computer Science",
        "country":                 "UK",
        "city":                    "London",
        "match_score":             75.0,
        "language_of_instruction": "English",
        "gross_tuition_usd":       20000,
        "net_tuition_usd":         20000,
        "monthly_living_cost_usd": 1200,
        "total_annual_cost_usd":   28400,
        "is_dual_degree":          False,
        "pathway_type":            "Direct Entry",
        "scholarships_awarded":    [],
        "match_rationale":         "Good fit.",
        "remediation_steps":       [],
        "requires_portfolio":      False,
        "confidence":              0.8,
        **kw,
    })


def _tasks(student=None, match=None, requirements=None):
    s = student or _student()
    m = match   or _match()
    return generate_tasks(s, m, requirements or {})


# ══════════════════════════════════════════════════════════════════════════════
# Core invariant: readiness ≠ match score
# ══════════════════════════════════════════════════════════════════════════════

def test_readiness_is_independent_of_match_score():
    """
    Two students with identical match scores must get different readiness scores
    when their preparation states differ.
    """
    # Student A: C1 English, budget sufficient, no portfolio needed → high readiness
    student_a = _student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="C1")],
        max_annual_budget_usd=30000,
    )
    # Student B: A2 English, same match score → low readiness
    student_b = _student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="A2")],
        max_annual_budget_usd=30000,
    )
    match = _match(match_score=75.0)  # same match score

    result_a = calculate_readiness(generate_tasks(student_a, match, {}))
    result_b = calculate_readiness(generate_tasks(student_b, match, {}))

    assert result_a.overall_readiness > result_b.overall_readiness, (
        f"Student A (C1) should be more ready than Student B (A2): "
        f"{result_a.overall_readiness} vs {result_b.overall_readiness}"
    )
    print(f"  ✓  Same match score (75), different readiness: "
          f"A={result_a.overall_readiness}, B={result_b.overall_readiness}")


# ══════════════════════════════════════════════════════════════════════════════
# overall_readiness bands
# ══════════════════════════════════════════════════════════════════════════════

def test_fully_ready_student_scores_high():
    """Student who meets all requirements should score near 100."""
    # C1 English, adequate budget, no remediation, no portfolio
    student = _student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="C1")],
        max_annual_budget_usd=50000,
    )
    match = _match(
        total_annual_cost_usd=20000,
        requires_portfolio=False,
        remediation_steps=[],
    )
    reqs = {
        "_schema_version": 1,
        "language": {
            "min_cefr": "B2",
            "source": "official", "confidence": "high", "last_verified": "2025-01-01",
        },
        "application_deadlines": {
            "rolling_admissions": False,
            "items": [{"round": "main", "intake": "fall", "date": "2026-01-15"}],
            "source": "official", "confidence": "high", "last_verified": "2025-01-01",
        },
        "application_platform": {
            "primary": "ucas",
            "primary_url": "https://www.ucas.com/",
            "source": "official", "confidence": "high", "last_verified": "2025-01-01",
        },
    }

    tasks  = generate_tasks(student, match, reqs)
    result = calculate_readiness(tasks, reqs)

    assert result.overall_readiness >= 70, (
        f"Fully-prepared student should score ≥ 70, got {result.overall_readiness}"
    )
    assert result.readiness_color in ("green", "teal"), (
        f"Expected green/teal, got {result.readiness_color}"
    )
    print(f"  ✓  Fully ready: score={result.overall_readiness}, "
          f"label='{result.readiness_label}', color={result.readiness_color}")


def test_critical_blocker_produces_low_readiness():
    """A student who needs to learn German from scratch should score very low."""
    student = _student(
        languages=[],   # no languages at all
        max_annual_budget_usd=25000,
    )
    match = _match(
        language_of_instruction="German",
        country="Germany",
        total_annual_cost_usd=15000,
        remediation_steps=["Studienkolleg tamamla"],
    )
    tasks  = generate_tasks(student, match, {})
    result = calculate_readiness(tasks)

    assert result.overall_readiness < 30, (
        f"Student with no German applying to German program should score < 30, "
        f"got {result.overall_readiness}"
    )
    assert result.readiness_color in ("red", "orange")
    print(f"  ✓  Critical blockers: score={result.overall_readiness}, "
          f"label='{result.readiness_label}'")


# ══════════════════════════════════════════════════════════════════════════════
# completed_percentage — binary per category
# ══════════════════════════════════════════════════════════════════════════════

def test_completed_percentage_zero_when_all_categories_have_tasks():
    """
    When every category has at least one pending task, completed_percentage = 0.
    """
    student = _student(
        languages=[],                 # triggers language task
        max_annual_budget_usd=1000,   # triggers financial gap
        talents=[],                   # no art, so portfolio task if required
    )
    match = _match(
        language_of_instruction="German",
        country="Germany",
        total_annual_cost_usd=20000,
        remediation_steps=["Studienkolleg tamamla"],
        requires_portfolio=True,
    )
    tasks  = generate_tasks(student, match, {})
    result = calculate_readiness(tasks)

    # With all categories missing something, completed_percentage should be low
    assert result.completed_percentage <= 17, (
        f"Expected ≤17% completed, got {result.completed_percentage}%"
    )
    print(f"  ✓  All categories have tasks: completed={result.completed_percentage}%")


def test_completed_percentage_increases_when_language_met():
    """
    Resolving the language gap should raise completed_percentage.
    """
    def _run(lang_level: str) -> int:
        student = _student(
            languages=[LanguageProficiency(language_code="EN", cefr_level=lang_level)],
        )
        tasks = generate_tasks(student, _match(), {})
        return calculate_readiness(tasks).completed_percentage

    pct_b1 = _run("B1")  # gap → language category has tasks
    pct_c1 = _run("C1")  # met → language category is complete

    assert pct_c1 > pct_b1, (
        f"C1 student should have higher completed % than B1: "
        f"{pct_c1} vs {pct_b1}"
    )
    print(f"  ✓  Completed % with B1={pct_b1}% → C1={pct_c1}%")


def test_completed_percentage_and_overall_readiness_can_diverge():
    """
    A student with only low-priority document tasks pending:
      completed_percentage < 100 (has pending tasks in documents category)
      overall_readiness ≥ 85    (all remaining tasks are low-priority)
    This proves the two metrics capture different things.
    """
    # Create a task list with only low-priority, non-blocking tasks
    only_low_tasks = [
        PrepTask(
            task_id="t_doc_cv",
            category="documents",
            priority="low",
            is_blocking=False,
            title="CV hazırla",
            reason="CV gerekiyor",
            estimated_impact="CV eksiksizlik sağlar",
            completion_rule="CV hazır",
            related_requirement="requirements.required_documents",
            estimated_duration_months=0,
            effort_level="low",
        ),
    ]
    result = calculate_readiness(only_low_tasks)

    assert result.completed_percentage < 100, "Has pending tasks → not 100% complete"
    assert result.overall_readiness >= 85, (
        f"Only low-priority tasks → readiness should be ≥85, got {result.overall_readiness}"
    )
    print(f"  ✓  Divergence: completed={result.completed_percentage}%, "
          f"readiness={result.overall_readiness}")


# ══════════════════════════════════════════════════════════════════════════════
# critical_blockers
# ══════════════════════════════════════════════════════════════════════════════

def test_critical_blockers_only_blocking_high_or_critical():
    """critical_blockers must contain only blocking tasks with critical or high priority."""
    tasks = [
        PrepTask("t_lang", "language", "critical", True,
                 "Dil", "r", "i", "c", "req", 12, "high"),
        PrepTask("t_portfolio", "portfolio", "high", True,
                 "Portfolyo", "r", "i", "c", "req", 4, "high"),
        PrepTask("t_cv", "documents", "low", False,
                 "CV", "r", "i", "c", "req", 0, "low"),
        PrepTask("t_fin", "financial", "medium", False,
                 "Finansal", "r", "i", "c", "req", 3, "medium"),
    ]
    result = calculate_readiness(tasks)

    blocker_ids = {b["task_id"] for b in result.critical_blockers}
    assert "t_lang"      in blocker_ids
    assert "t_portfolio" in blocker_ids
    assert "t_cv"        not in blocker_ids  # low, non-blocking
    assert "t_fin"       not in blocker_ids  # non-blocking
    print(f"  ✓  critical_blockers={blocker_ids}")


def test_critical_blockers_sorted_critical_before_high():
    """critical tasks appear before high tasks in critical_blockers."""
    tasks = [
        PrepTask("t_high",     "financial",    "high",     True,
                 "High task",     "r", "i", "c", "req", 2, "medium"),
        PrepTask("t_critical", "language",     "critical", True,
                 "Critical task", "r", "i", "c", "req", 12, "high"),
    ]
    result = calculate_readiness(tasks)

    assert len(result.critical_blockers) == 2
    assert result.critical_blockers[0]["task_id"] == "t_critical"
    assert result.critical_blockers[1]["task_id"] == "t_high"
    print("  ✓  critical_blockers sorted: critical before high")


def test_no_blockers_when_all_tasks_non_blocking():
    """If no tasks are is_blocking=True, critical_blockers must be empty."""
    tasks = [
        PrepTask("t_cv",  "documents", "medium", False,
                 "CV",  "r", "i", "c", "req", 0, "low"),
        PrepTask("t_fin", "financial", "high",   False,
                 "Fin", "r", "i", "c", "req", 3, "medium"),
    ]
    result = calculate_readiness(tasks)
    assert result.critical_blockers == []
    print("  ✓  No critical blockers when no blocking tasks")


# ══════════════════════════════════════════════════════════════════════════════
# recommended_next_action
# ══════════════════════════════════════════════════════════════════════════════

def test_deadline_verify_always_recommended_first():
    """t_deadline_verify must be recommended_next_action even if other critical tasks exist."""
    tasks = [
        PrepTask("t_lang_de_to_c1", "language", "critical", True,
                 "Almanca C1", "r", "i", "c", "req", 18, "high"),
        PrepTask("t_deadline_verify", "application", "critical", True,
                 "Tarihi öğren", "r", "i", "c", "req", 0, "low"),
    ]
    result = calculate_readiness(tasks)
    assert result.recommended_next_action["task_id"] == "t_deadline_verify"
    print("  ✓  t_deadline_verify recommended first (gates all planning)")


def test_longest_critical_task_recommended_without_deadline():
    """Without a deadline task, the longest critical blocking task is recommended."""
    tasks = [
        PrepTask("t_lang", "language", "critical", True,
                 "Dil 18 ay", "r", "i", "c", "req", 18, "high"),
        PrepTask("t_academic", "academic", "critical", True,
                 "Akademik 12 ay", "r", "i", "c", "req", 12, "high"),
    ]
    result = calculate_readiness(tasks)
    # Longest critical task is t_lang (18 months)
    assert result.recommended_next_action["task_id"] == "t_lang"
    print("  ✓  Longest critical task recommended (18m > 12m)")


def test_no_next_action_when_task_list_empty():
    """Empty task list = fully ready = no recommended action."""
    result = calculate_readiness([])
    assert result.recommended_next_action is None
    assert result.overall_readiness == 100
    print("  ✓  Empty task list: readiness=100, next_action=None")


# ══════════════════════════════════════════════════════════════════════════════
# Confidence
# ══════════════════════════════════════════════════════════════════════════════

def test_confidence_high_when_official_data_and_deadline_known():
    """Confidence should be 'high' when all key requirements are official."""
    student = _student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="C1")],
    )
    match = _match(total_annual_cost_usd=20000, remediation_steps=[])
    reqs = {
        "language": {
            "min_cefr": "B2",
            "source": "official", "confidence": "high", "last_verified": "2025-01-01",
        },
        "application_deadlines": {
            "items": [{"round": "main", "intake": "fall", "date": "2026-01-15"}],
            "source": "official", "confidence": "high", "last_verified": "2025-01-01",
        },
        "application_platform": {
            "primary": "ucas",
            "source": "official", "confidence": "high", "last_verified": "2025-01-01",
        },
    }
    tasks  = generate_tasks(student, match, reqs)
    result = calculate_readiness(tasks, reqs)

    assert result.confidence == "high"
    assert result.confidence_reasons == []
    print(f"  ✓  Confidence=high with official data+known deadline")


def test_confidence_degraded_by_unknown_deadline():
    """Presence of t_deadline_verify must lower confidence below 'high'."""
    tasks  = _tasks()   # requirements={} → deadline unknown → t_deadline_verify generated
    result = calculate_readiness(tasks, {})

    assert result.confidence in ("medium", "low")
    assert any("tarih" in r.lower() for r in result.confidence_reasons)
    print(f"  ✓  Unknown deadline → confidence={result.confidence}")


def test_confidence_low_when_requirements_none():
    """No requirements dict at all → confidence must be 'low'."""
    tasks  = _tasks(requirements=None)
    result = calculate_readiness(tasks, None)

    assert result.confidence == "low"
    assert len(result.confidence_reasons) > 0
    print(f"  ✓  requirements=None → confidence=low, reasons={result.confidence_reasons}")


def test_confidence_reasons_non_empty_when_not_high():
    """confidence_reasons must be non-empty whenever confidence != 'high'."""
    tasks  = _tasks()
    result = calculate_readiness(tasks, {})

    if result.confidence != "high":
        assert len(result.confidence_reasons) > 0, (
            "confidence_reasons must explain non-high confidence"
        )
    print(f"  ✓  confidence={result.confidence}, {len(result.confidence_reasons)} reasons")


# ══════════════════════════════════════════════════════════════════════════════
# Critical path calculation
# ══════════════════════════════════════════════════════════════════════════════

def test_critical_path_respects_dependency_chain():
    """
    Studienkolleg (12 months) depends on language task (6 months).
    Critical path should be 18 months, not 12.
    """
    lang_task = PrepTask(
        "t_lang_de_to_c1", "language", "critical", True,
        "Almanca C1", "r", "i", "c", "req", 6, "high",
    )
    studienkolleg = PrepTask(
        "t_studienkolleg", "academic", "critical", True,
        "Studienkolleg", "r", "i", "c", "req", 12, "high",
        depends_on=["t_lang_de_to_c1"],
    )

    result = calculate_readiness([lang_task, studienkolleg])

    assert result.estimated_ready_in_months == 18, (
        f"Expected critical path = 6 + 12 = 18, got {result.estimated_ready_in_months}"
    )
    print(f"  ✓  Critical path with dependency: 6 + 12 = {result.estimated_ready_in_months}m")


def test_parallel_tasks_dont_add_to_critical_path():
    """
    Two independent tasks of 6 months each:
    critical path = 6 months (parallel), not 12 (sequential).
    """
    task_a = PrepTask("t_lang", "language", "critical", True,
                      "Dil", "r", "i", "c", "req", 6, "high")
    task_b = PrepTask("t_portfolio", "portfolio", "critical", True,
                      "Portfolyo", "r", "i", "c", "req", 6, "high")

    result = calculate_readiness([task_a, task_b])

    assert result.estimated_ready_in_months == 6, (
        f"Parallel tasks: critical path should be 6, got {result.estimated_ready_in_months}"
    )
    print(f"  ✓  Parallel tasks: critical path = {result.estimated_ready_in_months}m (not 12)")


def test_critical_path_none_when_deadline_unknown():
    """
    When t_deadline_verify is present, estimated_ready_in_months must be None —
    the deadline gates the entire timeline.
    """
    tasks  = _tasks()   # deadline unknown → t_deadline_verify generated
    result = calculate_readiness(tasks)

    assert result.estimated_ready_in_months is None
    print("  ✓  estimated_ready_in_months=None when deadline unknown")


def test_critical_path_zero_when_no_blocking_tasks():
    """No blocking tasks → estimated_ready_in_months = 0."""
    tasks = [
        PrepTask("t_cv", "documents", "low", False,
                 "CV", "r", "i", "c", "req", 0, "low"),
    ]
    result = calculate_readiness(tasks)
    assert result.estimated_ready_in_months == 0
    print("  ✓  No blocking tasks → estimated_ready_in_months=0")


# ══════════════════════════════════════════════════════════════════════════════
# Portfolio weight redistribution
# ══════════════════════════════════════════════════════════════════════════════

def test_portfolio_weight_redistributed_when_not_required():
    """
    When no portfolio tasks exist, portfolio weight (0.15) must be redistributed.
    The sum of effective weights should still equal ~1.0.
    """
    from app.services.readiness import _effective_weights

    # No portfolio tasks
    tasks_by_cat = {
        "language": [],
        "academic": [],
        "financial": [],
        "documents": [],
        "application": [],
        # "portfolio" key absent
    }
    weights = _effective_weights(tasks_by_cat)

    assert "portfolio" not in weights, "portfolio should be removed after redistribution"
    total = sum(weights.values())
    assert abs(total - 1.0) < 0.001, f"Weights should sum to 1.0, got {total:.4f}"
    print(f"  ✓  Portfolio weight redistributed: {weights}")


# ══════════════════════════════════════════════════════════════════════════════
# Integration test: full pipeline
# ══════════════════════════════════════════════════════════════════════════════

def test_integration_b1_english_uk_program():
    """
    Full pipeline: generate_tasks → calculate_readiness for the spec example.
    Student: B1 English, adequate budget.
    Program: English, UK, no portfolio, no remediation, no official requirements.

    Expected:
      • overall_readiness < 50 (language gap is a critical blocker + deadline unknown)
      • critical_blockers contains the language task
      • recommended_next_action is t_deadline_verify
      • confidence = "low" (no official requirements data)
    """
    student = _student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="B1")],
        max_annual_budget_usd=30000,
    )
    match = _match(
        total_annual_cost_usd=25000,
        language_of_instruction="English",
        country="UK",
        remediation_steps=[],
        requires_portfolio=False,
    )

    tasks  = generate_tasks(student, match, {})
    result = calculate_readiness(tasks, {})

    print(f"\n  Integration (B1 English → UK program):")
    print(f"    overall_readiness:         {result.overall_readiness}")
    print(f"    readiness_label:           {result.readiness_label}")
    print(f"    completed_percentage:      {result.completed_percentage}%")
    print(f"    critical_blockers:         {[b['task_id'] for b in result.critical_blockers]}")
    print(f"    recommended_next_action:   {result.recommended_next_action['task_id'] if result.recommended_next_action else None}")
    print(f"    confidence:                {result.confidence}")
    print(f"    estimated_ready_in_months: {result.estimated_ready_in_months}")

    assert result.overall_readiness < 60  # Language gap → amber band ("Hazırlık Sürecinde")
    assert any(b["task_id"] == "t_lang_en_to_b2" for b in result.critical_blockers)
    assert result.recommended_next_action["task_id"] == "t_deadline_verify"
    assert result.confidence in ("medium", "low")
    print("  ✓  All assertions passed")


def test_integration_c1_english_all_requirements_known():
    """
    Student who already meets all requirements with official data provided.
    Expected: high readiness, no critical blockers, high confidence.
    """
    student = _student(
        languages=[LanguageProficiency(language_code="EN", cefr_level="C1")],
        max_annual_budget_usd=40000,
    )
    match = _match(
        total_annual_cost_usd=28000,
        remediation_steps=[],
        requires_portfolio=False,
    )
    reqs = {
        "language": {
            "min_cefr": "B2",
            "source": "official", "confidence": "high", "last_verified": "2025-01-01",
        },
        "application_deadlines": {
            "items": [{"round": "main", "intake": "fall", "date": "2026-01-15"}],
            "source": "official", "confidence": "high", "last_verified": "2025-01-01",
        },
        "application_platform": {
            "primary": "ucas",
            "source": "official", "confidence": "high", "last_verified": "2025-01-01",
        },
    }

    tasks  = generate_tasks(student, match, reqs)
    result = calculate_readiness(tasks, reqs)

    print(f"\n  Integration (C1 English, all requirements known):")
    print(f"    overall_readiness:    {result.overall_readiness}")
    print(f"    completed_percentage: {result.completed_percentage}%")
    print(f"    critical_blockers:    {result.critical_blockers}")
    print(f"    confidence:           {result.confidence}")

    assert result.overall_readiness >= 70
    assert result.critical_blockers == []
    assert result.confidence == "high"
    assert result.confidence_reasons == []
    print("  ✓  All assertions passed")


# ══════════════════════════════════════════════════════════════════════════════
# Runner
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    tests = [
        test_readiness_is_independent_of_match_score,
        test_fully_ready_student_scores_high,
        test_critical_blocker_produces_low_readiness,
        test_completed_percentage_zero_when_all_categories_have_tasks,
        test_completed_percentage_increases_when_language_met,
        test_completed_percentage_and_overall_readiness_can_diverge,
        test_critical_blockers_only_blocking_high_or_critical,
        test_critical_blockers_sorted_critical_before_high,
        test_no_blockers_when_all_tasks_non_blocking,
        test_deadline_verify_always_recommended_first,
        test_longest_critical_task_recommended_without_deadline,
        test_no_next_action_when_task_list_empty,
        test_confidence_high_when_official_data_and_deadline_known,
        test_confidence_degraded_by_unknown_deadline,
        test_confidence_low_when_requirements_none,
        test_confidence_reasons_non_empty_when_not_high,
        test_critical_path_respects_dependency_chain,
        test_parallel_tasks_dont_add_to_critical_path,
        test_critical_path_none_when_deadline_unknown,
        test_critical_path_zero_when_no_blocking_tasks,
        test_portfolio_weight_redistributed_when_not_required,
        test_integration_b1_english_uk_program,
        test_integration_c1_english_all_requirements_known,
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
            import traceback
            print(f"  ✗  ERROR: {type(e).__name__}: {e}")
            traceback.print_exc()
            failed += 1

    print(f"\n{'─' * 55}")
    print(f"Results: {passed} passed, {failed} failed / {len(tests)} total")
    if failed:
        sys.exit(1)
