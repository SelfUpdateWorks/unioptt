"""
Prepare builder — assembles the PrepareResponse the Prepare page renders.

Why this exists
---------------
task_generator.py and readiness.py were written, tested (1,152 lines of tests)
and then never connected to anything: no router referenced them, and no code
assembled their output into the response schema. The frontend consequently fell
back to a hardcoded fixture, so every student — whatever they had shortlisted —
was shown a TU Berlin Computer Science preparation plan.

This module is the missing glue. It composes:

    student vector + matched programme
        → generate_tasks()      (real gaps, from the student's own profile)
        → calculate_readiness() (score, blockers, next action)
        → PrepareResponse       (the page contract)

Honesty contract
----------------
Programme-level requirements data does not exist yet. Both engines accept
`requirements=None` and degrade to country-level inference plus signals the
matching engine already produced, which is genuinely student-specific — but it
is *inferred*, not confirmed. Every section therefore carries a
VerificationRecord saying so, and anything with no basis at all is marked
Unknown rather than guessed. A visible gap is the correct output when the
underlying fact is unknown.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone

from app.schemas.matching import ProgramMatchResult
from app.schemas.student import StudentVectorInput
from app.schemas.prepare import (
    PrepareResponse, PrepareMeta, ProgramSummary, ReadinessSummary,
    NextActionSummary, CompletedRequirement, MissingRequirement, PrepareTask,
    PrepareWarning, ScholarshipSummary, AutoScholarship, ApplyScholarship,
    ApplicationInfo, ApplicationPlatform, ApplicationDeadline, RequiredDocument,
    PreparationTimeline, TimelinePhase, DataQuality, SectionDataQuality,
)
from app.services.task_generator import generate_tasks, PrepTask
from app.services.readiness import calculate_readiness
from app.services.verification import (
    make_inferred, make_unknown, aggregate_confidence, worst_status,
)

SCHEMA_VERSION = 1

# ─── Slug — must match the frontend's toSlug() exactly ───────────────────────
# The client routes and shortlists by this key, so any divergence silently
# breaks the lookup.

def to_slug(university: str, programme: str) -> str:
    raw = f"{university}--{programme}".lower()
    raw = unicodedata.normalize("NFD", raw)
    raw = "".join(c for c in raw if unicodedata.category(c) != "Mn")  # strip diacritics
    raw = re.sub(r"[^a-z0-9-]+", "-", raw)
    raw = re.sub(r"-{2,}", "--", raw)
    return raw.strip("-")


_FLAGS = {
    "Germany": "🇩🇪", "Netherlands": "🇳🇱", "UK": "🇬🇧", "USA": "🇺🇸",
    "Canada": "🇨🇦", "Italy": "🇮🇹", "France": "🇫🇷", "Australia": "🇦🇺",
    "Ireland": "🇮🇪", "Denmark": "🇩🇰", "Sweden": "🇸🇪", "Finland": "🇫🇮",
    "Spain": "🇪🇸", "Austria": "🇦🇹", "Belgium": "🇧🇪", "Switzerland": "🇨🇭",
    "Japan": "🇯🇵", "Singapore": "🇸🇬", "Hong Kong": "🇭🇰", "Turkey": "🇹🇷",
}

_EFFORT_LABELS = {
    "low":    "Düşük çaba",
    "medium": "Orta çaba",
    "high":   "Yüksek çaba",
}

_CATEGORY_ICONS = {
    "language":    "🗣️",
    "academic":    "🎓",
    "portfolio":   "🎨",
    "financial":   "💰",
    "documents":   "📄",
    "application": "📮",
}

_CATEGORY_LABELS = {
    "language":    "Dil yeterliliği",
    "academic":    "Akademik gereksinim",
    "portfolio":   "Portfolyo",
    "financial":   "Finansal yeterlilik",
    "documents":   "Başvuru belgeleri",
    "application": "Başvuru süreci",
}

_SEVERITY_BY_PRIORITY = {
    "critical": "critical",
    "high":     "high",
    "medium":   "medium",
    "low":      "low",
}


# ─── Timeline ────────────────────────────────────────────────────────────────

def _lay_out_timeline(tasks: list[PrepTask]) -> dict[str, tuple[int, int]]:
    """
    Assign each task a start and end month.

    Tasks with no unmet dependency start immediately and run in parallel;
    a dependent task starts when the last of its prerequisites finishes.
    This mirrors how the work is actually done — language study and document
    gathering proceed at the same time — rather than stacking everything
    end to end, which would badly overstate the total.
    """
    spans: dict[str, tuple[int, int]] = {}
    by_id = {t.task_id: t for t in tasks}

    def resolve(task_id: str, guard: set[str]) -> tuple[int, int]:
        if task_id in spans:
            return spans[task_id]
        task = by_id.get(task_id)
        if task is None or task_id in guard:      # missing or circular
            return (0, 0)

        guard.add(task_id)
        start = 0
        for dep in task.depends_on:
            if dep in by_id:
                _, dep_end = resolve(dep, guard)
                start = max(start, dep_end)
        guard.discard(task_id)

        span = (start, start + max(1, task.estimated_duration_months))
        spans[task_id] = span
        return span

    for t in tasks:
        resolve(t.task_id, set())
    return spans


def _phases(tasks: list[PrepTask], spans: dict[str, tuple[int, int]]) -> list[TimelinePhase]:
    """Bucket tasks into three readable phases by when they start."""
    total = max((e for _, e in spans.values()), default=0)
    if total == 0:
        return []

    cut1, cut2 = total / 3.0, (total * 2) / 3.0
    buckets: dict[str, list[str]] = {"Hemen başla": [], "Orta vade": [], "Başvuru dönemi": []}

    for t in tasks:
        start = spans.get(t.task_id, (0, 0))[0]
        if start < cut1:
            buckets["Hemen başla"].append(t.task_id)
        elif start < cut2:
            buckets["Orta vade"].append(t.task_id)
        else:
            buckets["Başvuru dönemi"].append(t.task_id)

    ranges = {
        "Hemen başla":     (0, max(1, int(cut1))),
        "Orta vade":       (int(cut1), max(int(cut1) + 1, int(cut2))),
        "Başvuru dönemi":  (int(cut2), total),
    }
    return [
        TimelinePhase(label=label, month_range=ranges[label], task_ids=ids)
        for label, ids in buckets.items() if ids
    ]


def _critical_path(tasks: list[PrepTask], spans: dict[str, tuple[int, int]]) -> list[str]:
    """Blocking tasks that finish at the overall end date determine the date."""
    total = max((e for _, e in spans.values()), default=0)
    if total == 0:
        return []
    return [t.task_id for t in tasks if t.is_blocking and spans.get(t.task_id, (0, 0))[1] >= total]


# ─── Requirement summaries ───────────────────────────────────────────────────

def _completed(student: StudentVectorInput, m: ProgramMatchResult) -> list[CompletedRequirement]:
    """
    Requirements the student already satisfies.

    Deliberately conservative: only states what can be checked against real
    profile data. Absence of a task is not by itself proof of satisfaction.
    """
    done: list[CompletedRequirement] = []
    langs = {l.language_code: l for l in student.languages}
    rank  = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}

    lang = langs.get(m.language_of_instruction)
    if lang and rank.get(lang.cefr_level, 0) >= rank["B2"]:
        done.append(CompletedRequirement(
            category="language",
            label=f"{m.language_of_instruction} dil yeterliliği",
            detail=f"{lang.cefr_level} seviyesi — çoğu programın eşiğini karşılıyor",
            icon=_CATEGORY_ICONS["language"],
            req_verification=make_inferred(
                "country_default",
                notes="Threshold from country default, not the programme's stated minimum.",
            ),
        ))

    budget = student.max_annual_budget_usd or 0.0
    if budget > 0 and m.total_annual_cost_usd <= budget:
        done.append(CompletedRequirement(
            category="financial",
            label="Bütçe yeterliliği",
            detail=f"Yıllık ${m.total_annual_cost_usd:,.0f} — belirttiğin bütçe içinde",
            icon=_CATEGORY_ICONS["financial"],
            req_verification=make_inferred(
                "inferred",
                notes="Computed from declared budget and estimated cost of attendance.",
            ),
        ))

    if (student.gpa_unweighted or 0.0) >= 3.0:
        done.append(CompletedRequirement(
            category="academic",
            label="Akademik eşik",
            detail=f"GPA {student.gpa_unweighted:.1f}/4.0 — genel kabul aralığında",
            icon=_CATEGORY_ICONS["academic"],
            req_verification=make_inferred(
                "inferred",
                notes="General threshold; the programme's own minimum is not published here.",
            ),
        ))

    if not m.requires_portfolio:
        done.append(CompletedRequirement(
            category="portfolio",
            label="Portfolyo gerekmiyor",
            detail=None,
            icon=_CATEGORY_ICONS["portfolio"],
            req_verification=make_inferred(
                "inferred", notes="From the matching engine's requires_portfolio signal."
            ),
        ))

    return done


def _missing(tasks: list[PrepTask]) -> list[MissingRequirement]:
    """One entry per category that still has open tasks."""
    grouped: dict[str, list[PrepTask]] = {}
    for t in tasks:
        grouped.setdefault(t.category, []).append(t)

    out: list[MissingRequirement] = []
    for category, items in grouped.items():
        top = min(items, key=lambda t: ["critical", "high", "medium", "low"].index(t.priority))
        out.append(MissingRequirement(
            category=category,
            label=_CATEGORY_LABELS.get(category, category),
            severity=_SEVERITY_BY_PRIORITY.get(top.priority, "medium"),
            is_blocking=any(t.is_blocking for t in items),
            detail=top.reason,
            task_ids=[t.task_id for t in items],
            icon=_CATEGORY_ICONS.get(category, "•"),
            req_verification=top.req_verification,
        ))

    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    out.sort(key=lambda r: order.get(r.severity, 4))
    return out


def _scholarships(m: ProgramMatchResult) -> ScholarshipSummary:
    """The engine marks application-required awards with a 🏅 prefix."""
    auto:  list[AutoScholarship]  = []
    apply: list[ApplyScholarship] = []
    for s in m.scholarships_awarded:
        if s.startswith("🏅"):
            apply.append(ApplyScholarship(
                name=s.replace("🏅", "").strip(), amount_label=None, notes=None, task_id=None
            ))
        else:
            auto.append(AutoScholarship(name=s, amount_label=None, notes=None))
    return ScholarshipSummary(auto_awarded=auto, apply_required=apply)


def _application() -> ApplicationInfo:
    """
    Application logistics are not held per programme yet.

    Rather than invent a platform or a deadline, every field is marked Unknown.
    The page renders this as "check with the university", which is the truthful
    instruction and more useful than a plausible-looking wrong date.
    """
    unknown = make_unknown(
        notes="Programme-level application data not yet collected."
    )
    return ApplicationInfo(
        platform=ApplicationPlatform(
            name=None, primary_url=None, direct_application_url=None,
            is_inferred=True, verification=unknown,
        ),
        deadlines=[],
        rolling_admissions=None,
        required_documents=[
            RequiredDocument(
                doc_id="transcript", label="Resmî transkript",
                is_inferred=True,
                verification=make_inferred(
                    "country_default", notes="Universally required; not programme-confirmed."
                ),
            ),
            RequiredDocument(
                doc_id="passport", label="Pasaport kopyası",
                is_inferred=True,
                verification=make_inferred(
                    "country_default", notes="Universally required for international applicants."
                ),
            ),
        ],
    )


def _warnings(tasks: list[PrepTask], m: ProgramMatchResult) -> list[PrepareWarning]:
    out: list[PrepareWarning] = []

    out.append(PrepareWarning(
        code="requirements_not_verified",
        message=(
            "Bu plan, profilin ve programın genel ülke kurallarından türetildi. "
            "Programın kendi resmî gereksinimleri henüz doğrulanmadı — "
            "başvurmadan önce üniversitenin sayfasından teyit et."
        ),
        severity="info",
        category=None,
        action_label=None,
        action_url=None,
    ))

    blocking = [t for t in tasks if t.is_blocking]
    if blocking:
        out.append(PrepareWarning(
            code="blocking_tasks",
            message=(
                f"{len(blocking)} adet engelleyici gereksinim var — "
                "bunlar tamamlanmadan başvuru geçerli olmaz."
            ),
            severity="warning",
            category=blocking[0].category,
            action_label=None,
            action_url=None,
        ))

    return out


# ─── Entry point ─────────────────────────────────────────────────────────────

def build_prepare_response(
    student: StudentVectorInput,
    match_result: ProgramMatchResult,
    program_slug: str,
    requirements: dict | None = None,
) -> PrepareResponse:
    """Compose the full Prepare payload for one student × programme pair."""
    tasks = generate_tasks(student, match_result, requirements)
    readiness = calculate_readiness(tasks, requirements)

    spans = _lay_out_timeline(tasks)
    critical = set(_critical_path(tasks, spans))
    total_months = max((e for _, e in spans.values()), default=0)

    prepare_tasks = [
        PrepareTask(
            task_id=t.task_id,
            category=t.category,
            priority=t.priority,
            is_blocking=t.is_blocking,
            title=t.title,
            reason=t.reason,
            estimated_impact=t.estimated_impact,
            completion_rule=t.completion_rule,
            estimated_duration_months=t.estimated_duration_months,
            effort_level=t.effort_level,
            effort_label=_EFFORT_LABELS.get(t.effort_level, t.effort_level),
            depends_on=t.depends_on,
            cta_label=t.cta_label,
            cta_url=t.cta_url,
            timeline_start_month=spans.get(t.task_id, (0, 0))[0],
            timeline_end_month=spans.get(t.task_id, (0, 0))[1],
            is_on_critical_path=t.task_id in critical,
            req_verification=t.req_verification,
        )
        for t in tasks
    ]

    next_action = None
    if readiness.recommended_next_action:
        na = readiness.recommended_next_action
        next_action = NextActionSummary(
            task_id=na.get("task_id", ""),
            title=na.get("title", ""),
            category=na.get("category", ""),
            priority=na.get("priority", "medium"),
            estimated_duration_months=int(na.get("estimated_duration_months", 0) or 0),
            cta_label=na.get("cta_label"),
            cta_url=na.get("cta_url"),
        )

    records = [t.req_verification for t in tasks]
    section = SectionDataQuality(
        source="inferred",
        source_url=None,
        last_verified=None,
        confidence=aggregate_confidence(records) if records else "low",
        verification_status=worst_status(records) if records else "Inferred",
    )

    return PrepareResponse(
        meta=PrepareMeta(
            schema_version=SCHEMA_VERSION,
            generated_at=datetime.now(timezone.utc).isoformat(),
            student_id=student.student_id or "",
            program_slug=program_slug,
        ),
        program=ProgramSummary(
            university_name=match_result.university_name,
            program_name=match_result.program_name,
            country=match_result.country,
            city=match_result.city,
            flag_emoji=_FLAGS.get(match_result.country, "🎓"),
            degree_level="Lisans",
            duration_years=None,
            language_of_instruction=match_result.language_of_instruction,
            match_score=int(round(match_result.match_score)),
            pathway_type=match_result.pathway_type,
            is_dual_degree=match_result.is_dual_degree,
            gross_tuition_usd=match_result.gross_tuition_usd,
            net_tuition_usd=match_result.net_tuition_usd,
            total_annual_cost_usd=match_result.total_annual_cost_usd,
            monthly_living_cost_usd=match_result.monthly_living_cost_usd,
        ),
        readiness=ReadinessSummary(
            overall_readiness=readiness.overall_readiness,
            label=readiness.readiness_label,
            color=readiness.readiness_color,
            completed_percentage=readiness.completed_percentage,
            estimated_ready_in_months=readiness.estimated_ready_in_months,
            recommended_next_action=next_action,
        ),
        completed_requirements=_completed(student, match_result),
        missing_requirements=_missing(tasks),
        tasks=prepare_tasks,
        warnings=_warnings(tasks, match_result),
        scholarships=_scholarships(match_result),
        application=_application(),
        timeline=PreparationTimeline(
            total_months=total_months or None,
            phases=_phases(tasks, spans),
            critical_path_task_ids=sorted(critical),
        ),
        data_quality=DataQuality(
            confidence=readiness.confidence,
            confidence_reasons=readiness.confidence_reasons,
            sections={
                "tasks":       section,
                "readiness":   section,
                "application": SectionDataQuality(
                    source="unknown", source_url=None, last_verified=None,
                    confidence="none", verification_status="Unknown",
                ),
            },
            generated_by="prepare_builder",
        ),
    )
