"""
readiness.py
─────────────────────────────────────────────────────────────────────────────
Preparation Readiness Calculator.

Answers one question: "How prepared is this student to submit an application
today?" This is completely separate from the match score, which answers
"How well does this program fit this student?"

A student can have a 90/100 match score and a 10/100 readiness score (e.g.,
they need to learn German C1 from scratch). A student can have a 60/100 match
score and a 95/100 readiness (they are eligible and all their documents are in
order — they just need to choose between programs).

Design rules:
  • Pure function. Takes the task list from generate_tasks(). No I/O.
  • Two separate metrics — overall_readiness (severity-weighted) vs
    completed_percentage (binary per category) — capture different things.
  • Confidence is honest about what it doesn't know.
  • critical_blockers is a filtered, prioritized subset of the task list.
  • recommended_next_action is one task — never a list.

Public API:
  calculate_readiness(tasks, requirements) -> ReadinessResult
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from app.services.task_generator import PrepTask


# ══════════════════════════════════════════════════════════════════════════════
# Constants
# ══════════════════════════════════════════════════════════════════════════════

# Contribution of each category to overall_readiness.
# Weights sum to 1.0.
# Portfolio weight is redistributed when the program does not require a portfolio.
_GROUP_WEIGHTS: dict[str, float] = {
    "language":    0.35,
    "academic":    0.30,
    "portfolio":   0.15,
    "financial":   0.10,
    "documents":   0.05,
    "application": 0.05,
}

# All categories the generator can produce tasks for — defines the denominator
# for completed_percentage.
_ALL_CATEGORIES: tuple[str, ...] = (
    "language", "academic", "portfolio", "financial", "documents", "application",
)

# Per-task readiness contribution within its category.
# Lower value = the task's existence drags the category score down more severely.
# A category's score = its worst (lowest-scoring) task.
_TASK_SCORES: dict[tuple[str, bool], int] = {
    # (priority, is_blocking) → category_score_contribution
    ("critical", True):  0,    # Cannot apply — hard gate
    ("critical", False): 15,   # Severe gap but technically submittable
    ("high",     True):  20,   # Major blocking effort still needed
    ("high",     False): 50,   # Important but application is submittable
    ("medium",   True):  65,   # Moderate blocking issue
    ("medium",   False): 75,   # Nice-to-have gap
    ("low",      True):  85,   # Minor required item
    ("low",      False): 92,   # Minor optional item
}

# Human-readable bands for overall_readiness.
_READINESS_BANDS: tuple[tuple[int, str, str], ...] = (
    # (min_score, label_tr, color)
    (90, "Başvuruya Hazır",          "green"),
    (70, "Neredeyse Hazır",          "teal"),
    (50, "Hazırlık Sürecinde",       "amber"),
    (30, "Önemli Adımlar Gerekli",   "orange"),
    (0,  "Erken Aşama",              "red"),
)

# Tasks whose presence signals incomplete requirements data → confidence penalty.
_LOW_CONFIDENCE_TASK_IDS: frozenset[str] = frozenset({
    "t_deadline_verify",    # deadline unknown
    "t_lang_verify",        # language requirement unknown
    "t_platform_verify",    # platform unknown
})

# related_requirement patterns that indicate country-inference (not official data)
_INFERENCE_PATTERNS: tuple[str, ...] = (
    "country_inference",
    "country_default",
)


# ══════════════════════════════════════════════════════════════════════════════
# Output type
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class ReadinessResult:
    """
    Preparation readiness assessment for one shortlisted program.

    Fields
    ──────
    overall_readiness
        Integer 0–100. Severity-weighted composite across all requirement
        categories. Reflects how bad the remaining gaps are, not just how
        many categories have gaps.

        0–29  → Erken Aşama         (major blocking work, months/years away)
        30–49 → Önemli Adımlar       (critical gaps present, substantial effort)
        50–69 → Hazırlık Sürecinde   (meaningful gaps, on track if started now)
        70–89 → Neredeyse Hazır      (minor gaps, submittable with some effort)
        90+   → Başvuruya Hazır      (all or nearly all requirements met)

    readiness_label
        Human-readable Turkish label corresponding to the overall_readiness band.

    readiness_color
        UI color token: green | teal | amber | orange | red.

    completed_percentage
        Integer 0–100. Proportion of requirement categories that have zero
        pending tasks. Binary per category (a category with one low-priority
        task counts the same as one with a critical blocker).

        Use this for a "categories complete" progress bar.
        It is separate from overall_readiness on purpose:
          completed_percentage answers "how many areas are done?"
          overall_readiness   answers "how serious are the remaining gaps?"

    critical_blockers
        List of task summaries (dicts) for every task where is_blocking=True
        and priority in {"critical", "high"}. Ordered: critical first, then high;
        within same priority: longest duration first (start the hardest thing now).

        Each entry has: task_id, title, category, priority,
        estimated_duration_months, reason.

    recommended_next_action
        Single dict for the one task the student should start TODAY.

        Selection order:
          1. t_deadline_verify — knowing the deadline gates all other planning.
          2. Any critical blocking task (longest duration wins — start soonest).
          3. Any high blocking task.
          4. Any high non-blocking task.
          5. First task by sort order.

        None if the task list is empty (student is fully ready).

    confidence
        How much to trust this readiness assessment.
          "high"   — key requirements sourced from official data; deadline known.
          "medium" — some requirements inferred from country defaults.
          "low"    — majority of requirements are unknown or inferred; deadline
                     and/or language requirement not officially confirmed.

    confidence_reasons
        List of Turkish strings explaining why confidence is not "high".
        Empty when confidence == "high".

    estimated_ready_in_months
        Critical path length in months: the shortest possible time for the
        student to clear all blocking tasks, given dependency chains.
        0 if no blocking tasks remain. None if the task list contains a
        deadline-verification task (cannot compute without knowing the deadline).
    """
    overall_readiness:          int
    readiness_label:            str
    readiness_color:            str
    completed_percentage:       int
    critical_blockers:          list[dict]
    recommended_next_action:    Optional[dict]
    confidence:                 str
    confidence_reasons:         list[str]
    estimated_ready_in_months:  Optional[int]

    def to_dict(self) -> dict:
        return {
            "overall_readiness":         self.overall_readiness,
            "readiness_label":           self.readiness_label,
            "readiness_color":           self.readiness_color,
            "completed_percentage":      self.completed_percentage,
            "critical_blockers":         self.critical_blockers,
            "recommended_next_action":   self.recommended_next_action,
            "confidence":                self.confidence,
            "confidence_reasons":        self.confidence_reasons,
            "estimated_ready_in_months": self.estimated_ready_in_months,
        }


# ══════════════════════════════════════════════════════════════════════════════
# Internal helpers
# ══════════════════════════════════════════════════════════════════════════════

def _task_score(t: PrepTask) -> int:
    """
    Numeric readiness contribution of one task's existence.

    Lower = worse. The score represents how ready the category is given
    that this particular task is still pending.
    """
    return _TASK_SCORES.get((t.priority, t.is_blocking), 75)


def _group_score(tasks_in_group: list[PrepTask]) -> float:
    """
    Readiness score for one category, 0–100.

    The score equals the worst (lowest) individual task score in the group.
    Rationale: one critical blocker makes the whole category unready, regardless
    of how many low-priority tasks in the same category are also pending.
    """
    if not tasks_in_group:
        return 100.0
    return float(min(_task_score(t) for t in tasks_in_group))


def _effective_weights(
    tasks_by_category: dict[str, list[PrepTask]],
) -> dict[str, float]:
    """
    Compute effective group weights, redistributing portfolio weight when
    the program does not require a portfolio (no portfolio tasks generated).

    If portfolio tasks exist → use standard _GROUP_WEIGHTS.
    If no portfolio tasks → portfolio weight (0.15) is split proportionally
    among the remaining categories so weights still sum to 1.0.
    """
    weights = dict(_GROUP_WEIGHTS)

    has_portfolio_tasks = bool(tasks_by_category.get("portfolio"))
    if not has_portfolio_tasks:
        portfolio_w = weights.pop("portfolio")
        # Split proportionally among remaining categories
        remaining_total = sum(weights.values())
        for cat in weights:
            weights[cat] += portfolio_w * (weights[cat] / remaining_total)

    return weights


def _critical_path_months(tasks: list[PrepTask]) -> Optional[int]:
    """
    Estimate the minimum months needed to clear all blocking tasks,
    respecting depends_on chains.

    Algorithm: for each task, compute "completion_month" =
      own_duration + max(completion_month of all dependencies).
    Return the maximum completion_month across all blocking tasks.

    Returns None if t_deadline_verify is present — we cannot compute a
    meaningful critical path without knowing when the deadline is.
    """
    if any(t.task_id == "t_deadline_verify" for t in tasks):
        return None

    by_id: dict[str, PrepTask] = {t.task_id: t for t in tasks}

    def _completion_month(task_id: str, seen: set[str]) -> int:
        if task_id not in by_id:
            return 0
        if task_id in seen:
            return 0  # Guard against cycles (should never happen)
        seen.add(task_id)
        t = by_id[task_id]
        dep_max = max(
            (_completion_month(dep, seen) for dep in t.depends_on),
            default=0,
        )
        return t.estimated_duration_months + dep_max

    blocking_tasks = [t for t in tasks if t.is_blocking]
    if not blocking_tasks:
        return 0

    return max(_completion_month(t.task_id, set()) for t in blocking_tasks)


def _select_next_action(tasks: list[PrepTask]) -> Optional[PrepTask]:
    """
    Choose the single most important task to start today.

    Priority order:
      1. t_deadline_verify — unknown deadline gates all planning.
      2. Critical + blocking, longest duration first (start the hardest now).
      3. High + blocking, longest duration first.
      4. High + non-blocking.
      5. First remaining task by sort order (tasks arrive pre-sorted).
    """
    if not tasks:
        return None

    # Rule 1: deadline verification always gates planning
    for t in tasks:
        if t.task_id == "t_deadline_verify":
            return t

    # Rule 2: critical blockers — start the longest one first
    critical_blockers = [
        t for t in tasks if t.priority == "critical" and t.is_blocking
    ]
    if critical_blockers:
        return max(critical_blockers, key=lambda t: t.estimated_duration_months)

    # Rule 3: high blockers — start the longest one first
    high_blockers = [
        t for t in tasks if t.priority == "high" and t.is_blocking
    ]
    if high_blockers:
        return max(high_blockers, key=lambda t: t.estimated_duration_months)

    # Rule 4: high non-blocking
    high_non_blocking = [t for t in tasks if t.priority == "high"]
    if high_non_blocking:
        return high_non_blocking[0]

    # Rule 5: first task in sorted order
    return tasks[0]


def _compute_confidence(
    tasks: list[PrepTask],
    requirements: Optional[dict],
) -> tuple[str, list[str]]:
    """
    Estimate how much to trust this readiness assessment.

    Confidence degrades when:
      • The deadline is unknown (t_deadline_verify present).
      • The language requirement was not officially confirmed (t_lang_verify present).
      • The application platform is unknown (t_platform_verify present).
      • requirements is None or entirely empty (all data from fallbacks).

    Returns (confidence_level, list_of_reasons_tr).
    """
    reasons: list[str] = []
    penalty = 0

    task_ids = {t.task_id for t in tasks}

    if "t_deadline_verify" in task_ids:
        reasons.append(
            "Başvuru tarihi bilinmiyor — hazırlık takvimi doğru hesaplanamıyor."
        )
        penalty += 2

    if "t_lang_verify" in task_ids:
        reasons.append(
            "Dil şartı resmi kaynaktan onaylanmadı — dil hazırlığı tahmini."
        )
        penalty += 1

    if "t_platform_verify" in task_ids:
        reasons.append(
            "Başvuru platformu bilinmiyor — platform görevi tahmini."
        )
        penalty += 1

    # Check if all requirements data came from fallbacks
    has_official_data = False
    if requirements:
        for section_key in (
            "language", "academic", "portfolio",
            "standardized_tests", "required_documents",
            "application_platform", "application_deadlines",
        ):
            section = requirements.get(section_key) or {}
            if section.get("source") == "official":
                has_official_data = True
                break

    if not requirements or not has_official_data:
        reasons.append(
            "Program gereksinimleri resmi kaynaktan girilmemiş — "
            "ülke genellemesi ve çıkarım kullanılıyor."
        )
        penalty += 1

    if penalty == 0:
        return "high", []
    elif penalty <= 2:
        return "medium", reasons
    else:
        return "low", reasons


def _blocker_summary(t: PrepTask) -> dict:
    """Compact dict for the critical_blockers list."""
    return {
        "task_id":                   t.task_id,
        "title":                     t.title,
        "category":                  t.category,
        "priority":                  t.priority,
        "is_blocking":               t.is_blocking,
        "estimated_duration_months": t.estimated_duration_months,
        "reason":                    t.reason,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Public API
# ══════════════════════════════════════════════════════════════════════════════

def calculate_readiness(
    tasks: list[PrepTask],
    requirements: Optional[dict] = None,
) -> ReadinessResult:
    """
    Calculate preparation readiness from a task list.

    Parameters
    ──────────
    tasks
        Output of task_generator.generate_tasks(). The full list of pending
        preparation tasks for one shortlisted program. Tasks are assumed to be
        pre-sorted (critical → high → medium → low).

    requirements
        The program's requirements object from programs.json (optional).
        Used only for confidence estimation — not for re-deriving tasks.
        Pass None when requirements are not yet populated; the calculator
        will note this in confidence_reasons.

    Returns
    ───────
    ReadinessResult with all fields populated.

    Design invariant
    ─────────────────
    This function never re-reads student data or re-derives gaps. It treats
    the task list as the single source of truth for what is missing.
    The absence of a task for a category means that category is fully ready.
    """
    # ── 1. Group tasks by category ─────────────────────────────────────────
    tasks_by_category: dict[str, list[PrepTask]] = {}
    for t in tasks:
        tasks_by_category.setdefault(t.category, []).append(t)

    # ── 2. Overall readiness (severity-weighted) ───────────────────────────
    effective_weights = _effective_weights(tasks_by_category)

    overall_readiness_raw = sum(
        effective_weights.get(cat, 0.0) * _group_score(tasks_by_category.get(cat, []))
        for cat in effective_weights
    )
    overall_readiness = max(0, min(100, round(overall_readiness_raw)))

    # ── 3. Readiness label + color ─────────────────────────────────────────
    readiness_label = "Erken Aşama"
    readiness_color = "red"
    for threshold, label, color in _READINESS_BANDS:
        if overall_readiness >= threshold:
            readiness_label = label
            readiness_color = color
            break

    # ── 4. Completed percentage (binary per category) ─────────────────────
    # A category is "complete" when it has zero pending tasks.
    # Portfolio counts as complete when the program doesn't require it
    # (generate_tasks never produces portfolio tasks for non-portfolio programs).
    categories_complete = sum(
        1 for cat in _ALL_CATEGORIES
        if not tasks_by_category.get(cat)
    )
    completed_percentage = round(categories_complete / len(_ALL_CATEGORIES) * 100)

    # ── 5. Critical blockers ───────────────────────────────────────────────
    # All blocking tasks with priority critical or high, ordered by severity.
    blocker_tasks = [
        t for t in tasks
        if t.is_blocking and t.priority in ("critical", "high")
    ]
    # Sort: critical first, then by duration descending (longest to resolve first)
    _p_order = {"critical": 0, "high": 1}
    blocker_tasks.sort(
        key=lambda t: (_p_order.get(t.priority, 9), -t.estimated_duration_months)
    )
    critical_blockers = [_blocker_summary(t) for t in blocker_tasks]

    # ── 6. Recommended next action ─────────────────────────────────────────
    next_task = _select_next_action(tasks)
    recommended_next_action = next_task.to_dict() if next_task else None

    # ── 7. Confidence ──────────────────────────────────────────────────────
    confidence, confidence_reasons = _compute_confidence(tasks, requirements)

    # ── 8. Critical path ───────────────────────────────────────────────────
    estimated_ready_in_months = _critical_path_months(tasks)

    return ReadinessResult(
        overall_readiness          = overall_readiness,
        readiness_label            = readiness_label,
        readiness_color            = readiness_color,
        completed_percentage       = completed_percentage,
        critical_blockers          = critical_blockers,
        recommended_next_action    = recommended_next_action,
        confidence                 = confidence,
        confidence_reasons         = confidence_reasons,
        estimated_ready_in_months  = estimated_ready_in_months,
    )
