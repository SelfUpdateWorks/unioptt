"""
Pydantic schemas for the Prepare page API response.

Endpoint:  GET /api/match/prepare/{program_slug}
Contract:  docs/prepare-api-contract.md

Design rules enforced here:
  • All user-facing strings are Turkish and pre-computed by the backend.
  • React renders fields — it never maps enum codes to display text.
  • Null semantics: null=unknown, false=explicitly not required, []=no items.
  • match_score and overall_readiness are frozen — never recomputed downstream.
  • Cross-references (task_ids, critical_path_task_ids) point into tasks[].

Public type:  PrepareResponse
Builder:      app/services/preparation.py → PrepareResponseBuilder.build()
"""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field

from app.schemas.requirements import (
    INFERRED_COUNTRY_DEFAULT,
    UNKNOWN_VERIFICATION,
    VerificationRecord,
    VerificationStatus,
)


# ══════════════════════════════════════════════════════════════════════════════
# Section 1 — Meta
# ══════════════════════════════════════════════════════════════════════════════

class PrepareMeta(BaseModel):
    """Routing and cache-busting metadata."""
    schema_version: int = 1
    generated_at:   str                 # ISO-8601 UTC
    student_id:     str                 # UUID — echoed from JWT
    program_slug:   str                 # Echoed from path param


# ══════════════════════════════════════════════════════════════════════════════
# Section 2 — Program Summary
# ══════════════════════════════════════════════════════════════════════════════

class ProgramSummary(BaseModel):
    """
    Identity card for the program being prepared for.
    All display fields are pre-computed (flag_emoji, degree_level, match_score).
    """
    university_name:          str
    program_name:             str
    country:                  str
    city:                     str
    flag_emoji:               str                   # e.g. "🇩🇪" — pre-computed from ISO-3166
    degree_level:             str                   # "Bachelor's" | "Master's" | "Integrated Master's"
    duration_years:           Optional[int] = None  # null when not in programs.json
    language_of_instruction:  str
    match_score:              int                   # Rounded from matching engine — FROZEN
    pathway_type:             str                   # "Direct Entry" | "Studienkolleg" | "Foundation Year"
    is_dual_degree:           bool
    gross_tuition_usd:        float
    net_tuition_usd:          float
    total_annual_cost_usd:    float
    monthly_living_cost_usd:  float


# ══════════════════════════════════════════════════════════════════════════════
# Section 3 — Preparation Readiness
# ══════════════════════════════════════════════════════════════════════════════

class NextActionSummary(BaseModel):
    """
    Compact task summary for recommended_next_action.
    Not a full PrepareTask — only the fields needed for the readiness widget CTA.
    """
    task_id:                    str
    title:                      str
    category:                   str
    priority:                   str                 # critical|high|medium|low
    estimated_duration_months:  int
    cta_label:                  Optional[str] = None
    cta_url:                    Optional[str] = None


class ReadinessSummary(BaseModel):
    """
    Two orthogonal readiness metrics.

    overall_readiness   — severity-weighted (0–100). Reflects how bad the gaps are.
    completed_percentage — binary count (0–100). Reflects how many categories are done.

    These serve different UI elements and must never be conflated.
    """
    overall_readiness:          int                         # 0–100. FROZEN from readiness.py.
    label:                      str                         # Turkish band label
    color:                      str                         # green|teal|amber|orange|red
    completed_percentage:       int                         # 0–100, binary per category
    estimated_ready_in_months:  Optional[int] = None        # null when deadline unknown
    recommended_next_action:    Optional[NextActionSummary] = None  # null when task list empty


# ══════════════════════════════════════════════════════════════════════════════
# Section 4 — Completed Requirements
# ══════════════════════════════════════════════════════════════════════════════

class CompletedRequirement(BaseModel):
    """
    One entry per requirement category where the student has zero pending tasks.
    React renders these as green checkmarks.

    req_verification    Provenance of the underlying requirement. Even for completed
                        requirements, the student should know if the requirement was
                        Verified (confirmed needed and met) vs Inferred (may not even
                        have been required — or may require confirmation).
    """
    category:         str                 # language|academic|portfolio|financial|documents|application
    label:            str                 # Turkish display label
    detail:           Optional[str] = None  # What exactly is satisfied; null when unknown but complete
    icon:             str                 # Lucide component name: "Globe"|"GraduationCap"|etc.
    req_verification: VerificationRecord  = Field(
        default=UNKNOWN_VERIFICATION,
        description=(
            "Provenance of the underlying requirement. "
            "Inferred → student should confirm before assuming they are clear."
        ),
    )


# ══════════════════════════════════════════════════════════════════════════════
# Section 5 — Missing Requirements
# ══════════════════════════════════════════════════════════════════════════════

class MissingRequirement(BaseModel):
    """
    One entry per requirement category where gaps exist.
    Represents WHAT is missing (the gap), not HOW to fix it (that's in tasks[]).
    task_ids cross-references the tasks that address this gap.

    req_verification    Provenance of this requirement. Frontend uses this to decide
                        whether to show an "estimated" badge next to the gap.
                        If Inferred: "Bu gereksinim tahminidir — üniversiteden teyit edin."
                        If Unknown: "Bu gereksinim bilinmiyor — üniversiteden öğrenin."
                        If Verified: no caveat badge shown.
    """
    category:         str                 # language|academic|portfolio|financial|documents|application
    label:            str                 # Turkish display label
    severity:         str                 # critical|high|medium|low — worst task in this category
    is_blocking:      bool                # True if any task in this category is blocking
    detail:           str                 # Pre-composed Turkish explanation — React renders as-is
    task_ids:         list[str]           # Cross-references into tasks[]
    icon:             str                 # Lucide component name
    req_verification: VerificationRecord  = Field(
        default=UNKNOWN_VERIFICATION,
        description=(
            "Provenance of the underlying requirement. "
            "Frontend renders a caveat badge when status != 'Verified'."
        ),
    )


# ══════════════════════════════════════════════════════════════════════════════
# Section 6 — Personalized Tasks
# ══════════════════════════════════════════════════════════════════════════════

class PrepareTask(BaseModel):
    """
    Full task record. This is the authoritative record for all task data.
    missing_requirements[] and timeline[] reference task_ids from this list.

    Timeline fields are pre-computed via DAG forward pass:
      timeline_start_month = earliest possible start given depends_on chains
      timeline_end_month   = timeline_start_month + estimated_duration_months
      is_on_critical_path  = True when this task's end_month equals estimated_ready_in_months
    """
    task_id:                    str
    category:                   str             # language|academic|portfolio|financial|documents|application
    priority:                   str             # critical|high|medium|low
    is_blocking:                bool
    title:                      str
    reason:                     str             # Why this task was generated
    estimated_impact:           str             # What resolving it achieves
    completion_rule:            str             # Observable "done" signal
    estimated_duration_months:  int
    effort_level:               str             # low|medium|high
    effort_label:               str             # Turkish: "Düşük Efor"|"Orta Efor"|"Yüksek Efor"
    depends_on:                 list[str]       # task_ids that must complete before this
    cta_label:                  Optional[str] = None
    cta_url:                    Optional[str] = None

    # Pre-computed timeline positions
    timeline_start_month:       int             # Earliest start given dependency chain
    timeline_end_month:         int             # timeline_start_month + estimated_duration_months
    is_on_critical_path:        bool            # In the chain determining estimated_ready_in_months

    # Requirement provenance — set by verification.attach_verification()
    req_verification: VerificationRecord = Field(
        default=UNKNOWN_VERIFICATION,
        description=(
            "Provenance of the requirement that generated this task. "
            "Frontend uses this to show an Inferred/Unknown caveat on the task card, "
            "signalling that the student should confirm before investing effort. "
            "Rule: status=Inferred → show amber '⚠ Tahmini Gereksinim' badge. "
            "status=Unknown → show slate '❓ Gereksinim bilinmiyor' badge. "
            "status=Verified → no badge (task is definitively required)."
        ),
    )


# ══════════════════════════════════════════════════════════════════════════════
# Section 7 — Warnings
# ══════════════════════════════════════════════════════════════════════════════

class PrepareWarning(BaseModel):
    """
    Data-quality and situational alert.
    code is machine-readable — never displayed. message is displayed.
    React maps severity → alert variant (error|warning|info).
    """
    code:         str                   # DEADLINE_UNKNOWN | REQUIREMENTS_INFERRED | DATA_STALE | …
    message:      str                   # Turkish human-readable. Displayed as-is.
    severity:     str                   # error|warning|info
    category:     Optional[str] = None  # Affected section; null = global
    action_label: Optional[str] = None
    action_url:   Optional[str] = None


# Warning code registry (for backend use — documents all defined codes)
WARNING_CODES: frozenset[str] = frozenset({
    "DEADLINE_UNKNOWN",          # t_deadline_verify present
    "REQUIREMENTS_INFERRED",     # any section.source != "official"
    "DATA_STALE",                # any section.last_verified > 12 months ago
    "BUDGET_TIGHT",              # financial deficit < 10% of total_annual_cost
    "PORTFOLIO_UNCONFIRMED",     # requirements.portfolio.required is null
    "LANGUAGE_REQ_UNCONFIRMED",  # requirements.language.min_cefr is null
    "PLATFORM_UNKNOWN",          # requirements.application_platform.primary is null
})


# ══════════════════════════════════════════════════════════════════════════════
# Section 8 — Scholarships
# ══════════════════════════════════════════════════════════════════════════════

class AutoScholarship(BaseModel):
    """Scholarship awarded automatically — no student action required."""
    name:         str
    amount_label: Optional[str] = None   # Pre-formatted: "Full tuition" | "€5,000/year"
    notes:        Optional[str] = None


class ApplyScholarship(BaseModel):
    """Scholarship requiring a student application. task_id links to the financial task."""
    name:         str
    amount_label: Optional[str] = None
    notes:        Optional[str] = None
    task_id:      Optional[str] = None   # Cross-reference into tasks[]


class ScholarshipSummary(BaseModel):
    """
    Split from match_result.scholarships_awarded.
    Entries with 🏅 prefix → apply_required; others → auto_awarded.
    Backend strips the 🏅 prefix before populating name.
    """
    auto_awarded:   list[AutoScholarship]   = Field(default_factory=list)
    apply_required: list[ApplyScholarship]  = Field(default_factory=list)


# ══════════════════════════════════════════════════════════════════════════════
# Section 9 — Application Information
# ══════════════════════════════════════════════════════════════════════════════

class ApplicationPlatform(BaseModel):
    name:                   Optional[str] = None   # "UCAS" | "Uni-Assist" | "Common App" | null
    primary_url:            Optional[str] = None
    direct_application_url: Optional[str] = None
    is_inferred:            bool = False            # Deprecated: use verification.status instead
    verification:           VerificationRecord = Field(
        default=UNKNOWN_VERIFICATION,
        description=(
            "Provenance of the platform information. "
            "Replaces is_inferred with a richer four-state model. "
            "Frontend must not present Inferred platform data as confirmed."
        ),
    )


class ApplicationDeadline(BaseModel):
    round:      str                      # "main" | "early" | "clearing" | "rolling"
    intake:     str                      # "fall" | "winter" | "spring" | "summer"
    date:       Optional[str] = None     # ISO date or null
    label:      str                      # Pre-formatted Turkish label: "Güz 2026 — 15 Ocak 2026"
    is_past:    bool                     # Pre-computed against generated_at
    days_until: Optional[int] = None     # null when date=null or is_past=true


class RequiredDocument(BaseModel):
    doc_id:       str    # apostille_diploma | transcript | language_cert | cv | reference_letter | …
    label:        str    # Turkish display name
    is_inferred:  bool = False   # Deprecated: use verification.status instead
    verification: VerificationRecord = Field(
        default=INFERRED_COUNTRY_DEFAULT,
        description=(
            "Provenance of this document requirement. "
            "Country-default documents are Inferred — student should confirm "
            "whether this specific document is really required."
        ),
    )


class ApplicationInfo(BaseModel):
    platform:           ApplicationPlatform
    deadlines:          list[ApplicationDeadline]   = Field(default_factory=list)
    rolling_admissions: Optional[bool] = None        # null=unknown, false=no, true=yes
    required_documents: list[RequiredDocument]       = Field(default_factory=list)


# ══════════════════════════════════════════════════════════════════════════════
# Section 10 — Preparation Timeline
# ══════════════════════════════════════════════════════════════════════════════

class TimelinePhase(BaseModel):
    """
    One of four fixed phases. Always present, even when task_ids is empty.
    React renders empty phases as inactive milestones — never hides them.
    """
    label:       str            # "Hemen Başla" | "Bu Dönem" | "Orta Vadeli" | "Uzun Vadeli"
    month_range: tuple[int, int]  # Inclusive [start_month, end_month]
    task_ids:    list[str]      # Cross-references into tasks[] by timeline_start_month


class PreparationTimeline(BaseModel):
    """
    Pre-computed timeline structure. React reads tasks[] for task content,
    reads this object for structure — it never recomputes phases or critical path.
    """
    total_months:            Optional[int]   # = readiness.estimated_ready_in_months
    phases:                  list[TimelinePhase]
    critical_path_task_ids:  list[str]       # Ordered blocking tasks on critical path


# ══════════════════════════════════════════════════════════════════════════════
# Section 11 — Data Quality
# ══════════════════════════════════════════════════════════════════════════════

class SectionDataQuality(BaseModel):
    """
    Provenance record for one requirement section (used in DataQuality.sections).

    verification_status is the pre-computed four-state signal. Frontend reads
    this directly — it never derives status from source + last_verified values.
    The backend (verification.classify()) is the single place that runs this logic.
    """
    source:              str                     # official|inferred|country_default|unknown
    source_url:          Optional[str] = None    # URL where official data was sourced
    last_verified:       Optional[str] = None    # ISO date; null when source=unknown
    confidence:          str                     # high|medium|low|none
    verification_status: VerificationStatus = "Unknown"
    # ↑ Pre-computed by verification.classify(). Frontend must render based on
    #   this field, never by re-interpreting source/confidence values.


class DataQuality(BaseModel):
    """
    Global + per-section data provenance.
    confidence / confidence_reasons mirror ReadinessResult but are included here
    so the data quality section of the UI can be rendered independently.
    """
    confidence:         str                              # high|medium|low
    confidence_reasons: list[str]                        # Turkish strings; empty when high
    sections:           dict[str, SectionDataQuality]    # keyed by section name
    generated_by:       Optional[str] = None             # Process/script that populated requirements


# ══════════════════════════════════════════════════════════════════════════════
# Root response type
# ══════════════════════════════════════════════════════════════════════════════

class PrepareResponse(BaseModel):
    """
    Single JSON object returned by GET /api/match/prepare/{program_slug}.
    React renders the entire Prepare page from this one response.

    Do not add presentation logic here:
      ✗ No CSS class names
      ✗ No conditional display flags (expanded/collapsed)
      ✗ No pixel dimensions
      ✓ Pre-computed labels, colors, icon names, phase buckets, day counters
    """
    meta:                    PrepareMeta
    program:                 ProgramSummary
    readiness:               ReadinessSummary
    completed_requirements:  list[CompletedRequirement]
    missing_requirements:    list[MissingRequirement]
    tasks:                   list[PrepareTask]
    warnings:                list[PrepareWarning]
    scholarships:            ScholarshipSummary
    application:             ApplicationInfo
    timeline:                PreparationTimeline
    data_quality:            DataQuality
