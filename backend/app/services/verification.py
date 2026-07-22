"""
verification.py — Requirement Verification Layer
─────────────────────────────────────────────────────────────────────────────
The single module responsible for creating VerificationRecord objects.

No other module constructs VerificationRecord directly. All business logic
that needs to express data provenance calls one of the four factory functions
in this module or classify() for the general case.

Enforcement contract
────────────────────
  make_verified()  → always returns status="Verified"
  make_inferred()  → always returns status="Inferred"
  make_unknown()   → always returns status="Unknown"
  make_needs_review() → always returns status="Needs Review"
  classify()       → derives status deterministically from source + last_verified

This structural guarantee makes it impossible for business logic to
accidentally label inferred data as Verified or vice versa.

Post-processor
──────────────
attach_verification(tasks, requirements) is the integration point between the
task generator and the verification layer. It resolves each task's
related_requirement dot-path to the appropriate VerificationRecord from the
ProgramRequirements object, then stamps it onto task.req_verification.

The preparation engine orchestrator (preparation.py) calls:
  tasks = generate_tasks(student, match_result, req.to_legacy_dict())
  tasks = attach_verification(tasks, req)

No verification logic is duplicated in task_generator.py — it generates tasks
purely based on gaps. Verification is a post-processing concern.
"""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Optional

from app.schemas.requirements import (
    ConfidenceLevel,
    INFERRED_COUNTRY_DEFAULT,
    INFERRED_ENGINE_SIGNAL,
    ProgramRequirements,
    UNKNOWN_VERIFICATION,
    VerificationRecord,
    VerificationSource,
    VerificationStatus,
)

if TYPE_CHECKING:
    from app.services.task_generator import PrepTask


# ══════════════════════════════════════════════════════════════════════════════
# Configuration
# ══════════════════════════════════════════════════════════════════════════════

STALENESS_DAYS: int = 365
"""
Number of days after which a Verified record becomes Needs Review.
Re-verified after this window → back to Verified.
"""


# ══════════════════════════════════════════════════════════════════════════════
# Internal helpers
# ══════════════════════════════════════════════════════════════════════════════

def _is_stale(last_verified: Optional[str]) -> bool:
    """
    True if last_verified is None or older than STALENESS_DAYS.

    Args:
        last_verified: ISO date string "YYYY-MM-DD" or None.

    Returns:
        True  → data is stale or has never been verified.
        False → data is recent enough to be trusted as Verified.
    """
    if not last_verified:
        return True
    try:
        verified_date = date.fromisoformat(last_verified)
        delta = (date.today() - verified_date).days
        return delta > STALENESS_DAYS
    except ValueError:
        return True  # Malformed date → treat as stale


def _source_to_confidence(source: VerificationSource) -> ConfidenceLevel:
    """
    Default confidence level for a given source.
    Can be overridden by callers that have stronger or weaker signals.
    """
    return {
        "official":        "high",
        "inferred":        "medium",
        "country_default": "low",
        "unknown":         "none",
    }.get(source, "none")  # type: ignore[return-value]


# ══════════════════════════════════════════════════════════════════════════════
# Status classification
# ══════════════════════════════════════════════════════════════════════════════

def _classify_status(source: VerificationSource, last_verified: Optional[str]) -> VerificationStatus:
    """
    Deterministic mapping from (source, last_verified) → VerificationStatus.

    Decision table:
    ┌───────────────────┬────────────────────┬─────────────────┐
    │ source            │ last_verified       │ → status        │
    ├───────────────────┼────────────────────┼─────────────────┤
    │ official          │ recent (≤365d)      │ Verified        │
    │ official          │ stale / null        │ Needs Review    │
    │ inferred          │ any                 │ Inferred        │
    │ country_default   │ any                 │ Inferred        │
    │ unknown           │ any                 │ Unknown         │
    └───────────────────┴────────────────────┴─────────────────┘
    """
    if source == "official":
        return "Needs Review" if _is_stale(last_verified) else "Verified"
    if source in ("inferred", "country_default"):
        return "Inferred"
    return "Unknown"


# ══════════════════════════════════════════════════════════════════════════════
# Factory functions — the ONLY way to create VerificationRecord objects
# ══════════════════════════════════════════════════════════════════════════════

def make_verified(
    source_url:    str,
    last_verified: str,
    confidence:    ConfidenceLevel = "high",
    notes:         Optional[str]   = None,
) -> VerificationRecord:
    """
    Create a Verified VerificationRecord.

    Pre-conditions:
      - source_url must be a non-empty URL to the official source.
      - last_verified must be an ISO date within the last STALENESS_DAYS days.
        If the date is stale, classify() returns Needs Review instead.

    Use this when a human curator has read the official admissions page
    and copied requirement data from it.
    """
    if _is_stale(last_verified):
        # Automatically downgrade to Needs Review — enforces the invariant.
        return VerificationRecord(
            status        = "Needs Review",
            source        = "official",
            source_url    = source_url,
            last_verified = last_verified,
            confidence    = "medium",
            notes         = notes,
        )
    return VerificationRecord(
        status        = "Verified",
        source        = "official",
        source_url    = source_url,
        last_verified = last_verified,
        confidence    = confidence,
        notes         = notes,
    )


def make_needs_review(
    source_url:    Optional[str]   = None,
    last_verified: Optional[str]   = None,
    notes:         Optional[str]   = None,
) -> VerificationRecord:
    """
    Create a Needs Review VerificationRecord.

    Use when official data exists but is stale, or a source URL is known
    but verification has not been performed recently.
    """
    return VerificationRecord(
        status        = "Needs Review",
        source        = "official",
        source_url    = source_url,
        last_verified = last_verified,
        confidence    = "medium",
        notes         = notes,
    )


def make_inferred(
    source:     VerificationSource = "inferred",
    confidence: ConfidenceLevel    = "medium",
    notes:      Optional[str]      = None,
) -> VerificationRecord:
    """
    Create an Inferred VerificationRecord.

    Args:
        source:     "inferred" (engine/profile signals) or "country_default"
                    (from hardcoded country-level fallback tables).
        confidence: Override the default confidence if signal strength is known.
        notes:      Internal explanation of what was inferred and why.

    This is returned when:
      - Language requirement comes from _DEFAULT_MIN_CEFR country table.
      - Documents come from _COUNTRY_DOCS country table.
      - Platform comes from _COUNTRY_PLATFORM country table.
      - Portfolio requirement from match_result.requires_portfolio signal.
    """
    if source not in ("inferred", "country_default"):
        raise ValueError(
            f"make_inferred() requires source to be 'inferred' or 'country_default', "
            f"got {source!r}. Use make_verified() or make_unknown() instead."
        )
    return VerificationRecord(
        status     = "Inferred",
        source     = source,
        confidence = confidence,
        notes      = notes,
    )


def make_unknown(notes: Optional[str] = None) -> VerificationRecord:
    """
    Create an Unknown VerificationRecord.

    Use when the requirement's very existence is unconfirmed and no inference
    is available. The student must check the official page directly.
    """
    return VerificationRecord(
        status     = "Unknown",
        source     = "unknown",
        confidence = "none",
        notes      = notes,
    )


def classify(
    source:        VerificationSource,
    source_url:    Optional[str] = None,
    last_verified: Optional[str] = None,
    confidence:    Optional[ConfidenceLevel] = None,
    notes:         Optional[str] = None,
) -> VerificationRecord:
    """
    General-purpose factory. Derives status deterministically from inputs.

    This is the main entry point when populating requirements from a data
    source where all three values (source, source_url, last_verified) are
    already known.

    Args:
        source:        Where the data came from.
        source_url:    Official URL (only meaningful when source="official").
        last_verified: ISO date string "YYYY-MM-DD" or None.
        confidence:    Override auto-derived confidence if needed.
        notes:         Internal curation notes.
    """
    status = _classify_status(source, last_verified)
    auto_confidence = _source_to_confidence(source)

    # If status degraded to Needs Review from official, drop confidence to medium.
    if status == "Needs Review" and auto_confidence == "high":
        auto_confidence = "medium"

    return VerificationRecord(
        status        = status,
        source        = source,
        source_url    = source_url if source == "official" else None,
        last_verified = last_verified if source == "official" else None,
        confidence    = confidence or auto_confidence,
        notes         = notes,
    )


# ══════════════════════════════════════════════════════════════════════════════
# Aggregation
# ══════════════════════════════════════════════════════════════════════════════

_STATUS_SEVERITY: dict[VerificationStatus, int] = {
    "Unknown":      3,
    "Inferred":     2,
    "Needs Review": 1,
    "Verified":     0,
}
_CONFIDENCE_SEVERITY: dict[ConfidenceLevel, int] = {
    "none":   3,
    "low":    2,
    "medium": 1,
    "high":   0,
}


def aggregate_confidence(records: list[VerificationRecord]) -> ConfidenceLevel:
    """
    Return the lowest confidence level among a collection of records.
    Used by the preparation engine to compute overall data_quality.confidence.

    Empty list → "none".
    """
    if not records:
        return "none"
    worst_idx = max(_CONFIDENCE_SEVERITY.get(r.confidence, 3) for r in records)
    reverse_map = {v: k for k, v in _CONFIDENCE_SEVERITY.items()}
    return reverse_map.get(worst_idx, "none")


def worst_status(records: list[VerificationRecord]) -> VerificationStatus:
    """
    Return the "worst" (lowest quality) status among a collection of records.
    Severity order: Unknown > Inferred > Needs Review > Verified.

    Used to compute overall section quality warnings.
    Empty list → "Unknown".
    """
    if not records:
        return "Unknown"
    worst_idx = max(_STATUS_SEVERITY.get(r.status, 3) for r in records)
    reverse_map = {v: k for k, v in _STATUS_SEVERITY.items()}
    return reverse_map.get(worst_idx, "Unknown")


# ══════════════════════════════════════════════════════════════════════════════
# related_requirement → section resolver
# ══════════════════════════════════════════════════════════════════════════════

# Maps the `related_requirement` dot-path used in PrepTask to the section name
# in ProgramRequirements. Used by attach_verification() to find the right record.
_REL_REQ_TO_SECTION: dict[str, str] = {
    # Language
    "requirements.language.min_cefr":   "language",
    "requirements.language":            "language",

    # Portfolio
    "requirements.portfolio.required":  "portfolio",
    "requirements.portfolio":           "portfolio",

    # Documents
    "requirements.required_documents":  "required_documents",

    # Application platform
    "requirements.application_platform.primary": "application_platform",
    "requirements.application_platform":         "application_platform",

    # Application deadlines
    "requirements.application_deadlines":                     "application_deadlines",
    "requirements.application_deadlines.rolling_admissions":  "application_deadlines",

    # Academic — comes from matching engine, always Inferred
    "match_result.remediation_steps":   "_engine",

    # Financial — computed from student profile data, always Inferred
    "match_result.scholarships_awarded":                     "_financial",
    "student.max_annual_budget_usd":                         "_financial",
    "student.max_annual_budget_usd / match_result.total_annual_cost_usd": "_financial",
}


def _section_record(
    section:      str,
    requirements: ProgramRequirements,
) -> VerificationRecord:
    """
    Resolve a section name to its VerificationRecord.

    Special cases:
      _engine    → matching engine signal → always Inferred (medium confidence)
      _financial → budget/cost computation → Inferred (values are known, but
                   cost estimates may change)
    """
    if section == "_engine":
        return INFERRED_ENGINE_SIGNAL
    if section == "_financial":
        # Budget is from the student's own profile (known fact), cost is from
        # programs.json (should be verified). Use engine signal as proxy.
        return INFERRED_ENGINE_SIGNAL
    return getattr(requirements, section, UNKNOWN_VERIFICATION).verification


def resolve_task_verification(
    related_requirement: str,
    requirements:        ProgramRequirements,
) -> VerificationRecord:
    """
    Given a task's related_requirement dot-path, return the appropriate
    VerificationRecord from the ProgramRequirements object.

    If the path is not in _REL_REQ_TO_SECTION, returns UNKNOWN_VERIFICATION
    as a safe fallback.

    Args:
        related_requirement: The dot-path string from PrepTask.related_requirement.
        requirements:        The ProgramRequirements object for this program.

    Returns:
        VerificationRecord appropriate for this task's source requirement.
    """
    section = _REL_REQ_TO_SECTION.get(related_requirement)
    if section is None:
        # Unknown path → safe default
        return UNKNOWN_VERIFICATION
    return _section_record(section, requirements)


# ══════════════════════════════════════════════════════════════════════════════
# Post-processor: attach_verification
# ══════════════════════════════════════════════════════════════════════════════

def attach_verification(
    tasks:        "list[PrepTask]",
    requirements: ProgramRequirements,
) -> "list[PrepTask]":
    """
    Stamp each PrepTask with the VerificationRecord that corresponds to the
    requirement that triggered it.

    This is a pure post-processor — it does not modify task content or
    reorder the list. It only sets task.req_verification.

    Called by the preparation engine orchestrator (preparation.py):
        tasks = generate_tasks(student, match_result, req.to_legacy_dict())
        tasks = attach_verification(tasks, req)

    Args:
        tasks:        Output of generate_tasks(); mutable dataclass instances.
        requirements: The ProgramRequirements for this program.

    Returns:
        The same list with req_verification populated on every task.
    """
    for task in tasks:
        task.req_verification = resolve_task_verification(
            task.related_requirement, requirements
        )
    return tasks


# ══════════════════════════════════════════════════════════════════════════════
# Adapter: SectionDataQuality → VerificationRecord
# ══════════════════════════════════════════════════════════════════════════════

def from_section_data_quality(sdq: object) -> VerificationRecord:
    """
    Adapt an existing SectionDataQuality object (from schemas/prepare.py)
    to a VerificationRecord.

    Used during the migration phase while both types coexist.
    Once the preparation engine is built, SectionDataQuality will carry
    a VerificationRecord directly.

    Args:
        sdq: A SectionDataQuality instance with .source, .source_url,
             .last_verified, .confidence fields.

    Returns:
        VerificationRecord with status derived via classify().
    """
    source     = getattr(sdq, "source", "unknown")
    source_url = getattr(sdq, "source_url", None)
    last_v     = getattr(sdq, "last_verified", None)
    confidence = getattr(sdq, "confidence", None)

    # Map SectionDataQuality.confidence → ConfidenceLevel
    # SectionDataQuality uses "none" for unknown
    conf_map: dict[str, ConfidenceLevel] = {
        "high": "high", "medium": "medium", "low": "low", "none": "none",
    }
    typed_conf = conf_map.get(confidence or "none", "none")

    return classify(
        source        = source,
        source_url    = source_url,
        last_verified = last_v,
        confidence    = typed_conf,
    )
