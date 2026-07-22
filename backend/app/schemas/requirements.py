"""
requirements.py — Canonical schema for program admission requirements.

Purpose
───────
Every student-facing requirement displayed by the Prepare page must be traceable
to a VerificationRecord. That record is the ONLY mechanism for expressing data
provenance. No code downstream of this schema may invent a verification status
from other signals (booleans, string flags, field presence/absence).

VerificationStatus semantics
────────────────────────────
  Verified     — data sourced from the official program page; last_verified is
                 within STALENESS_DAYS (365 days). Safe to present as fact.
  Inferred     — derived algorithmically from country defaults, matching engine
                 signals, or curriculum rules. Must be flagged to the student.
  Needs Review — was Verified at some point but last_verified is > STALENESS_DAYS
                 ago, OR source_url exists but last_verified is missing. The data
                 may still be correct but should be re-confirmed.
  Unknown      — no information at all; requirement existence is unconfirmed.
                 The student must check the university's official page.

Granularity decision
────────────────────
Verification is per SECTION (language, portfolio, etc.), not per individual field.
This matches curator workflow: a human verifying a section checks the whole
admissions page at once, not each field in isolation.

Population path
───────────────
  1. Manual curation: ops team populates requirements.json per program.
  2. Future: structured data feeds from verified third-party sources.
  3. Fallback: task_generator.py uses country defaults → always Inferred.

Usage
─────
  from app.schemas.requirements import ProgramRequirements, VerificationRecord
  from app.services.verification import classify

  req = ProgramRequirements(
      program_slug="tu-berlin-cs",
      language=LanguageRequirement(
          min_cefr="C1",
          accepted_exams=["TestDaF", "DSH", "Goethe C1"],
          verification=classify(
              source="official",
              source_url="https://www.tu.berlin/...",
              last_verified="2024-09-15",
          ),
      ),
      ...
  )
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

# ── Type aliases ───────────────────────────────────────────────────────────────

VerificationStatus = Literal["Verified", "Inferred", "Needs Review", "Unknown"]
"""
The four legal values for requirement verification status.
Backend pre-computes this; frontend reads it directly — no derivation.

Rendering contract (enforced by UI, not the model):
  Verified     → no badge (data is confirmed)
  Inferred     → amber ⚠  ("Tahmini — üniversiteden doğrulayın")
  Needs Review → orange 🕐 ("Güncel olmayabilir")
  Unknown      → slate  ❓ ("Bilinmiyor — üniversiteden öğrenin")
"""

VerificationSource = Literal["official", "inferred", "country_default", "unknown"]
"""
Where the data came from. Determines status via classify().
  official       → data copied from the university's official admissions page.
  inferred       → derived from matching engine signals or profile data.
  country_default→ from the hardcoded country-level fallback tables.
  unknown        → no source at all.
"""

ConfidenceLevel = Literal["high", "medium", "low", "none"]
"""
How likely the data is correct, independent of whether it was verified:
  high   → strong basis (official + recent, or strong structural inference).
  medium → moderate basis (inferred from multiple signals, or official but stale).
  low    → weak basis (single signal, or country default with exceptions known).
  none   → no basis at all (status=Unknown).
"""


# ══════════════════════════════════════════════════════════════════════════════
# Core provenance type
# ══════════════════════════════════════════════════════════════════════════════

class VerificationRecord(BaseModel):
    """
    Provenance record for one requirement section.

    Construction rules (enforced by convention — use services/verification.py):
      • Never set status="Verified" unless source="official" AND last_verified is
        within 365 days. Use make_verified() to guarantee this.
      • Never set status="Inferred" with source="official". Use make_inferred().
      • Use make_unknown() when there is truly no data.

    Fields
    ──────
    status          The four-state signal the frontend renders directly.
    source          Where the raw data came from (audit trail).
    source_url      URL where official data was sourced. Null for non-official.
    last_verified   ISO date (YYYY-MM-DD) when a human last confirmed the data.
                    Null for inferred or unknown records.
    confidence      How likely the data is accurate, independent of status.
    notes           Internal curation notes — NEVER displayed to students.
    """

    status:        VerificationStatus
    source:        VerificationSource
    source_url:    Optional[str] = None
    last_verified: Optional[str] = None   # ISO date YYYY-MM-DD
    confidence:    ConfidenceLevel
    notes:         Optional[str]  = None  # Internal only — not serialized to API

    model_config = {"frozen": True}       # Records are immutable once created


# Reusable sentinel values — avoids constructing fresh objects for common cases.
UNKNOWN_VERIFICATION = VerificationRecord(
    status     = "Unknown",
    source     = "unknown",
    confidence = "none",
)
INFERRED_COUNTRY_DEFAULT = VerificationRecord(
    status     = "Inferred",
    source     = "country_default",
    confidence = "low",
)
INFERRED_ENGINE_SIGNAL = VerificationRecord(
    status     = "Inferred",
    source     = "inferred",
    confidence = "medium",
)


# ══════════════════════════════════════════════════════════════════════════════
# Requirement section models
# Each section carries exactly one VerificationRecord covering all its fields.
# ══════════════════════════════════════════════════════════════════════════════

class LanguageRequirement(BaseModel):
    """
    Language proficiency requirements for program admission.

    min_cefr        Minimum CEFR level required (A1–C2). Null when not
                    specified by the program — generator falls back to
                    _DEFAULT_MIN_CEFR country table (→ Inferred).
    accepted_exams  Exam names the program officially accepts.
                    Empty when unknown (generator uses _EXAM_TARGETS defaults).
    min_score       Per-exam minimum scores. Empty when not specified.
                    Example: {"IELTS": 6.5, "TOEFL": 90, "TestDaF": 4}
    waiver_available
                    True if native speakers or those from English-medium schools
                    can be exempted. Null when unknown.
    verification    Provenance for the entire language section.
    """
    min_cefr:         Optional[str]              = None  # "B2" | "C1" | "C2" | null
    accepted_exams:   list[str]                  = Field(default_factory=list)
    min_score:        dict[str, float]            = Field(default_factory=dict)
    waiver_available: Optional[bool]             = None
    notes:            Optional[str]              = None
    verification:     VerificationRecord          = Field(
        default=UNKNOWN_VERIFICATION,
    )


class PortfolioRequirement(BaseModel):
    """
    Portfolio submission requirements.

    required        True = program requires a portfolio for admission.
                    False = explicitly not required.
                    Null = unknown (generator falls back to match_result signal).
    accepted_formats
                    e.g. ["digital", "physical", "url", "pdf"]
    max_pages       Portfolio page/slide limit if specified.
    verification    Provenance for the entire portfolio section.
    """
    required:         Optional[bool]             = None
    accepted_formats: list[str]                  = Field(default_factory=list)
    max_pages:        Optional[int]              = None
    notes:            Optional[str]              = None
    verification:     VerificationRecord          = Field(
        default=UNKNOWN_VERIFICATION,
    )


class InterviewRequirement(BaseModel):
    """
    Admission interview requirements.

    required        True = program requires an interview.
                    False = explicitly not required.
                    Null = unknown.
    format          "online" | "in-person" | "either" | null
    notes           Scope: portfolio defence, motivational interview, aptitude test.
    """
    required:     Optional[bool]                 = None
    format:       Optional[str]                  = None  # online|in-person|either
    notes:        Optional[str]                  = None
    verification: VerificationRecord             = Field(
        default=UNKNOWN_VERIFICATION,
    )


class AcademicRequirement(BaseModel):
    """
    Academic and curriculum eligibility requirements.

    min_gpa                  GPA threshold on a 4.0 scale. Null when none.
    accepted_curricula       List of accepted high-school types.
                             Example: ["IB", "A-Level", "Abitur", "Studienkolleg"]
    requires_entrance_exam   True if program requires SAT/ACT/Gaokao/etc.
    entrance_exam_names      Names of accepted entrance exams.

    NOTE: Academic gap tasks come from match_result.remediation_steps (the
    matching engine is authoritative for academic eligibility). This section
    captures what's in the official admissions requirements text.
    """
    min_gpa:               Optional[float]       = None
    accepted_curricula:    list[str]              = Field(default_factory=list)
    requires_entrance_exam:Optional[bool]         = None
    entrance_exam_names:   list[str]              = Field(default_factory=list)
    notes:                 Optional[str]          = None
    verification:          VerificationRecord     = Field(
        default=UNKNOWN_VERIFICATION,
    )


class ApplicationPlatformRequirement(BaseModel):
    """
    Application submission platform details.

    primary         Platform key: "ucas"|"uni-assist"|"studielink"|"common-app"|
                    "campus-france"|"cao"|"direct"|null
    primary_url     Homepage of the platform.
    direct_url      Direct URL for this specific program's application, if known.

    NOTE: Matches the key used in task_generator._req_safe(req, "application_platform").
    """
    primary:     Optional[str]                   = None
    primary_url: Optional[str]                   = None
    direct_url:  Optional[str]                   = None
    notes:       Optional[str]                   = None
    verification: VerificationRecord             = Field(
        default=UNKNOWN_VERIFICATION,
    )


class DeadlineItem(BaseModel):
    """A single intake deadline entry."""
    round:  str                                   # main|early|clearing|rolling
    intake: str                                   # fall|winter|spring|summer
    date:   Optional[str]  = None                 # ISO date YYYY-MM-DD or null


class ApplicationDeadlineRequirement(BaseModel):
    """
    Application deadline information.

    items           Known intake deadline entries. Empty when all unknown.
    rolling_admissions
                    True = no fixed cutoff; earliest = best.
                    False = has fixed deadlines.
                    Null = unknown.

    NOTE: Matches key "application_deadlines" used in task_generator.
    """
    items:              list[DeadlineItem]        = Field(default_factory=list)
    rolling_admissions: Optional[bool]            = None
    notes:              Optional[str]             = None
    verification:       VerificationRecord        = Field(
        default=UNKNOWN_VERIFICATION,
    )


class DocumentItem(BaseModel):
    """A single required document entry."""
    doc_id:                          str          # transcript|motivation_letter|cv|…
    label:                           str          # Turkish display name
    apostille_required:              Optional[bool] = None
    certified_translation_required:  Optional[bool] = None


class DocumentRequirement(BaseModel):
    """
    Required documents for application submission.

    items           List of specific required documents. Empty = use country defaults.
    notes           Special instructions (e.g. "Documents must be certified by NTA").

    NOTE: Matches key "required_documents" used in task_generator.
    """
    items:        list[DocumentItem]              = Field(default_factory=list)
    notes:        Optional[str]                  = None
    verification: VerificationRecord             = Field(
        default=INFERRED_COUNTRY_DEFAULT,        # Defaults come from _COUNTRY_DOCS
    )


class FinancialRequirement(BaseModel):
    """
    Scholarship and financial aid availability.

    scholarship_available   True if any scholarship exists for this program.
    scholarship_types       "merit" | "need" | "sports" | etc.
    scholarship_urls        Where to find scholarship info.
    funding_deadline        ISO date for separate scholarship application, if any.

    NOTE: The matching engine's scholarships_awarded list is the primary
    scholarship source. This section adds official verification metadata.
    """
    scholarship_available: bool                  = False
    scholarship_types:     list[str]             = Field(default_factory=list)
    scholarship_urls:      list[str]             = Field(default_factory=list)
    funding_deadline:      Optional[str]         = None
    notes:                 Optional[str]         = None
    verification:          VerificationRecord    = Field(
        default=UNKNOWN_VERIFICATION,
    )


# ══════════════════════════════════════════════════════════════════════════════
# Root schema
# ══════════════════════════════════════════════════════════════════════════════

class ProgramRequirements(BaseModel):
    """
    Full requirements object for one program.

    This is the typed replacement for the raw `dict` currently passed to
    generate_tasks(). Section keys match the strings used in _req_safe():
      language, portfolio, interview, academic,
      application_platform, application_deadlines, required_documents, financial

    Population
    ──────────
    Empty / default-only object = no requirements curated yet.
    The task generator degrades gracefully: country defaults are used,
    and every task generated from defaults carries Inferred verification.

    Factory
    ───────
    ProgramRequirements.empty(program_slug) returns a zero-data object
    (all sections default to UNKNOWN_VERIFICATION or INFERRED_COUNTRY_DEFAULT).

    Serialization
    ─────────────
    .model_dump() → dict compatible with existing _req_safe() callers when
    converted to a dict (for backward compat during migration).
    """
    program_slug:          str

    language:              LanguageRequirement            = Field(
        default_factory=LanguageRequirement,
    )
    portfolio:             PortfolioRequirement           = Field(
        default_factory=PortfolioRequirement,
    )
    interview:             InterviewRequirement           = Field(
        default_factory=InterviewRequirement,
    )
    academic:              AcademicRequirement            = Field(
        default_factory=AcademicRequirement,
    )
    application_platform:  ApplicationPlatformRequirement = Field(
        default_factory=ApplicationPlatformRequirement,
    )
    application_deadlines: ApplicationDeadlineRequirement = Field(
        default_factory=ApplicationDeadlineRequirement,
    )
    required_documents:    DocumentRequirement            = Field(
        default_factory=DocumentRequirement,
    )
    financial:             FinancialRequirement           = Field(
        default_factory=FinancialRequirement,
    )

    @classmethod
    def empty(cls, program_slug: str) -> "ProgramRequirements":
        """
        Return a zero-data ProgramRequirements object.
        Every section has default values and UNKNOWN or INFERRED_COUNTRY_DEFAULT
        verification. Use this when no requirements have been curated yet.
        """
        return cls(program_slug=program_slug)

    def to_legacy_dict(self) -> dict:
        """
        Convert to the flat dict structure expected by task_generator._req_safe().
        Used during migration before generate_tasks() is updated to accept
        ProgramRequirements directly.
        """
        lang = self.language
        return {
            "language": {
                "min_cefr":   lang.min_cefr,
                "accepted_exams": lang.accepted_exams,
                "min_score":  lang.min_score,
            },
            "portfolio": {
                "required": self.portfolio.required,
            },
            "required_documents": {
                "items": [d.model_dump() for d in self.required_documents.items],
            },
            "application_platform": {
                "primary":     self.application_platform.primary,
                "primary_url": self.application_platform.primary_url,
                # confidence derived from verification record
                "confidence":  _status_to_confidence(
                    self.application_platform.verification.status
                ),
            },
            "application_deadlines": {
                "items": [d.model_dump() for d in self.application_deadlines.items],
                "rolling_admissions": self.application_deadlines.rolling_admissions,
            },
        }


def _status_to_confidence(status: VerificationStatus) -> str:
    """Map verification status → legacy confidence string for platform tasks."""
    return {
        "Verified":     "high",
        "Needs Review": "medium",
        "Inferred":     "low",
        "Unknown":      "none",
    }.get(status, "none")
