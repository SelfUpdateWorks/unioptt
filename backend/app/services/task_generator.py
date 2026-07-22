"""
task_generator.py
─────────────────────────────────────────────────────────────────────────────
Pure function: compares a student profile against program requirements and
returns a prioritized list of preparation tasks.

Design rules:
  • No I/O, no DB access, no random output — pure deterministic function.
  • Every task must trace to a specific gap (related_requirement is always set).
  • Never generate a task for a requirement that is already satisfied.
  • Gracefully degrade when requirements dict is missing or null — fall back to
    country-level inference and matching-engine signals.
  • Academic gaps come exclusively from match_result.remediation_steps (the
    matching engine is the single source of truth; do not recompute them here).

Public API:
  generate_tasks(student, match_result, requirements) -> list[PrepTask]
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from app.schemas.student import StudentVectorInput
from app.schemas.matching import ProgramMatchResult
from app.schemas.requirements import UNKNOWN_VERIFICATION, VerificationRecord


# ══════════════════════════════════════════════════════════════════════════════
# Constants
# ══════════════════════════════════════════════════════════════════════════════

# CEFR ordinal ranking — do not change; matches the matching engine's CEFR_RANK.
CEFR_RANK: dict[str, int] = {
    "A1": 0, "A2": 1, "B1": 2, "B2": 3, "C1": 4, "C2": 5,
}

# Approximate months of full-time study needed per CEFR step.
# Non-linear: early gains are faster, upper levels are harder.
_MONTHS_PER_GAP: dict[int, int] = {1: 6, 2: 10, 3: 15, 4: 18, 5: 24}

# language_of_instruction string → ISO 639-1 code used in student.languages
_INSTRUCTION_TO_CODE: dict[str, str] = {
    "English": "EN", "German": "DE", "French": "FR",
    "Italian": "IT", "Dutch": "NL", "Spanish": "ES",
}

# Turkish display names for language codes
_LANG_DISPLAY: dict[str, str] = {
    "EN": "İngilizce", "DE": "Almanca", "FR": "Fransızca",
    "IT": "İtalyanca", "NL": "Hollandaca", "ES": "İspanyolca",
}

# Fallback min CEFR when requirements.language.min_cefr is null.
# Based on typical country-wide admission standards.
_DEFAULT_MIN_CEFR: dict[str, str] = {
    "EN": "B2", "DE": "C1", "FR": "B2", "IT": "B2", "NL": "B2",
}

# Recommended exam + resource per language code × target CEFR level
_EXAM_TARGETS: dict[str, dict[str, dict]] = {
    "EN": {
        "B2": {
            "exam":      "IELTS Academic 6.0 veya TOEFL iBT 72+",
            "cta_label": "IELTS Hazırlık (British Council)",
            "cta_url":   "https://www.britishcouncil.org.tr/exam/ielts",
        },
        "C1": {
            "exam":      "IELTS Academic 7.0 veya TOEFL iBT 94+",
            "cta_label": "IELTS Hazırlık (British Council)",
            "cta_url":   "https://www.britishcouncil.org.tr/exam/ielts",
        },
        "C2": {
            "exam":      "IELTS Academic 8.0+ veya Cambridge CPE",
            "cta_label": "Cambridge CPE",
            "cta_url":   "https://www.cambridgeenglish.org/exams-and-tests/proficiency/",
        },
    },
    "DE": {
        "B2": {
            "exam":      "Goethe-Institut B2 veya TestDaF TDN 3",
            "cta_label": "Goethe-Institut Kursları (İstanbul)",
            "cta_url":   "https://www.goethe.de/ins/tr/tr/kur.html",
        },
        "C1": {
            "exam":      "TestDaF TDN 4 (her bölümde) veya Goethe-Institut C1",
            "cta_label": "TestDaF Başvurusu",
            "cta_url":   "https://www.testdaf.de/teilnehmende/anmeldung/",
        },
        "C2": {
            "exam":      "Goethe-Institut C2 (GDS)",
            "cta_label": "Goethe C2 (GDS)",
            "cta_url":   "https://www.goethe.de/ins/tr/tr/prf/prf/gds.html",
        },
    },
    "FR": {
        "B2": {
            "exam":      "DELF B2",
            "cta_label": "DELF/DALF Türkiye",
            "cta_url":   "https://www.diplome.com.tr/",
        },
        "C1": {
            "exam":      "DALF C1",
            "cta_label": "DELF/DALF Türkiye",
            "cta_url":   "https://www.diplome.com.tr/",
        },
    },
    "IT": {
        "B2": {
            "exam":      "CILS B2 veya CELI 3",
            "cta_label": "İtalyanca Sınavları",
            "cta_url":   "https://cils.unistrasi.it/",
        },
    },
    "NL": {
        "B2": {
            "exam":      "NT2 Staatsexamen II",
            "cta_label": "NT2 Hazırlık",
            "cta_url":   "https://www.nt2.nl/",
        },
    },
}

# Country-level document defaults — used when requirements.required_documents is null/empty.
# Source confidence for these entries is always "country_inference".
_COUNTRY_DOCS: dict[str, list[dict]] = {
    "Germany": [
        {"doc_id": "transcript_apostille", "label": "Resmi Transkript (Apostil'li)",    "apostille_required": True,  "certified_translation_required": True},
        {"doc_id": "motivation_letter",    "label": "Motivasyon Mektubu",               "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "cv",                   "label": "CV / Özgeçmiş",                    "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "language_certificate", "label": "Dil Sertifikası",                  "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "passport_copy",        "label": "Pasaport Fotokopisi",              "apostille_required": False, "certified_translation_required": False},
    ],
    "UK": [
        {"doc_id": "personal_statement",   "label": "Kişisel Beyan (UCAS)",             "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "transcript",           "label": "Resmi Transkript",                 "apostille_required": False, "certified_translation_required": True},
        {"doc_id": "reference_letter",     "label": "Referans Mektubu (x2)",            "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "language_certificate", "label": "Dil Sertifikası",                  "apostille_required": False, "certified_translation_required": False},
    ],
    "Netherlands": [
        {"doc_id": "transcript_apostille", "label": "Resmi Transkript (Apostil'li)",    "apostille_required": True,  "certified_translation_required": True},
        {"doc_id": "motivation_letter",    "label": "Motivasyon Mektubu",               "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "cv",                   "label": "CV / Özgeçmiş",                    "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "language_certificate", "label": "Dil Sertifikası",                  "apostille_required": False, "certified_translation_required": False},
    ],
    "France": [
        {"doc_id": "transcript_apostille", "label": "Resmi Transkript (Apostil'li)",    "apostille_required": True,  "certified_translation_required": True},
        {"doc_id": "motivation_letter",    "label": "Motivasyon Mektubu",               "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "language_certificate", "label": "Dil Sertifikası (DELF/DALF)",      "apostille_required": False, "certified_translation_required": False},
    ],
    "Italy": [
        {"doc_id": "transcript_apostille", "label": "Resmi Transkript (Apostil'li)",    "apostille_required": True,  "certified_translation_required": True},
        {"doc_id": "motivation_letter",    "label": "Motivasyon Mektubu",               "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "language_certificate", "label": "Dil Sertifikası",                  "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "cv",                   "label": "CV / Özgeçmiş",                    "apostille_required": False, "certified_translation_required": False},
    ],
    "Canada": [
        {"doc_id": "transcript",           "label": "Resmi Transkript",                 "apostille_required": False, "certified_translation_required": True},
        {"doc_id": "reference_letter",     "label": "Referans Mektubu (x2)",            "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "personal_statement",   "label": "Kişisel Beyan / SOP",              "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "cv",                   "label": "CV / Özgeçmiş",                    "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "language_certificate", "label": "Dil Sertifikası",                  "apostille_required": False, "certified_translation_required": False},
    ],
    "USA": [
        {"doc_id": "transcript",           "label": "Resmi Transkript",                 "apostille_required": False, "certified_translation_required": True},
        {"doc_id": "personal_statement",   "label": "Kişisel Beyan / Essay",            "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "reference_letter",     "label": "Referans Mektubu (x2)",            "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "cv",                   "label": "CV / Özgeçmiş",                    "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "language_certificate", "label": "Dil Sertifikası",                  "apostille_required": False, "certified_translation_required": False},
    ],
    "Australia": [
        {"doc_id": "transcript",           "label": "Resmi Transkript",                 "apostille_required": False, "certified_translation_required": True},
        {"doc_id": "personal_statement",   "label": "Kişisel Beyan",                    "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "reference_letter",     "label": "Referans Mektubu (x2)",            "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "language_certificate", "label": "Dil Sertifikası",                  "apostille_required": False, "certified_translation_required": False},
    ],
    "Ireland": [
        {"doc_id": "transcript",           "label": "Resmi Transkript",                 "apostille_required": False, "certified_translation_required": True},
        {"doc_id": "personal_statement",   "label": "Kişisel Beyan",                    "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "language_certificate", "label": "Dil Sertifikası",                  "apostille_required": False, "certified_translation_required": False},
    ],
    "_default": [
        {"doc_id": "transcript",           "label": "Resmi Transkript",                 "apostille_required": None,  "certified_translation_required": None},
        {"doc_id": "motivation_letter",    "label": "Motivasyon Mektubu",               "apostille_required": False, "certified_translation_required": False},
        {"doc_id": "cv",                   "label": "CV / Özgeçmiş",                    "apostille_required": False, "certified_translation_required": False},
    ],
}

# Country-level application platform inference
# Maps country → (platform_key, confidence_label)
_COUNTRY_PLATFORM: dict[str, tuple[str, str]] = {
    "Germany":     ("uni-assist",    "low"),   # varies; some unis are direct
    "UK":          ("ucas",          "high"),  # UCAS is universal for UG
    "Netherlands": ("studielink",    "high"),  # Studielink is universal
    "France":      ("campus-france", "high"),  # required for Turkish applicants
    "Ireland":     ("cao",           "high"),  # CAO is universal for UG
    "USA":         ("common-app",    "medium"),# common but not universal
    "Canada":      ("direct",        "low"),
    "Australia":   ("direct",        "low"),
}

_PLATFORM_DISPLAY: dict[str, tuple[str, Optional[str]]] = {
    # platform_key → (display_name, platform_url)
    "uni-assist":    ("uni-assist",     "https://my.uni-assist.de"),
    "ucas":          ("UCAS",           "https://www.ucas.com/"),
    "studielink":    ("Studielink",     "https://www.studielink.nl/"),
    "campus-france": ("Campus France",  "https://www.campusfrance.org/"),
    "cao":           ("CAO",            "https://www.cao.ie/"),
    "common-app":    ("Common App",     "https://www.commonapp.org/"),
    "direct":        ("Doğrudan Başvuru", None),
}

# Remediation step keywords that signal a language gap (not an academic gap).
# Steps matching these are skipped in _academic_tasks — language section handles them.
_LANG_STEP_KEYWORDS: frozenset[str] = frozenset([
    "dil", "language", "ielts", "toefl", "testdaf", "dsh", "goethe", "delf", "dalf",
    "b2", "c1", "c2", "ingilizce", "almanca", "fransızca", "hollandaca",
    "english", "german", "french", "italian", "dutch", "proficiency",
])


# ══════════════════════════════════════════════════════════════════════════════
# Output type
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class PrepTask:
    """
    A single actionable preparation task returned by the generator.

    Fields
    ──────
    task_id
        Unique stable identifier within the task list. Used for depends_on
        references and frontend checkbox tracking. Format: t_{category}_{qualifier}.

    category
        The requirement domain this task addresses.
        One of: language | academic | portfolio | financial | documents | application.

    priority
        Urgency ordering: critical > high > medium > low.
        Derived from (is_blocking × estimated_duration_months) — see _priority().

    is_blocking
        True = the student cannot submit a valid application until this task is done.
        False = important but not a hard gate on submission.

    title
        Concise imperative headline (~60 characters). Rendered as the task card header.

    reason
        Why this task was generated — the specific gap between student profile and
        program requirement. Shown as secondary text under the title.

    estimated_impact
        What completing this task achieves for the student. Forward-looking framing.

    completion_rule
        A concrete, observable signal that proves the task is done. Never vague
        ("done" / "completed"). Always specific ("IELTS Academic 6.5+ score report
        received and uploaded").

    related_requirement
        Dot-path pointing to the requirement field that triggered this task.
        Examples: "requirements.language.min_cefr", "match_result.remediation_steps",
        "requirements.portfolio.required". Used for audit and filtering.

    estimated_duration_months
        Best estimate of how long the task takes if started today.
        0 = completable in hours or a few days.

    effort_level
        low    = a few focused hours.
        medium = weeks of sustained effort.
        high   = months of intensive preparation.

    depends_on
        List of task_ids that must be completed before this task starts.
        Empty = can start immediately.

    cta_label / cta_url
        Optional action button linking to an external resource (exam registration,
        platform portal, etc.). Both are None when no URL is deterministically known.
    """
    task_id:                   str
    category:                  str
    priority:                  str
    is_blocking:               bool
    title:                     str
    reason:                    str
    estimated_impact:          str
    completion_rule:           str
    related_requirement:       str
    estimated_duration_months: int
    effort_level:              str
    depends_on:                list[str] = field(default_factory=list)
    cta_label:                 Optional[str] = None
    cta_url:                   Optional[str] = None

    # Set by verification.attach_verification() — not populated by the generator.
    # Default: UNKNOWN_VERIFICATION (safe: means "provenance not yet resolved").
    # After attach_verification() runs, this reflects the requirement's actual
    # VerificationRecord from ProgramRequirements.
    req_verification: VerificationRecord = field(
        default_factory=lambda: UNKNOWN_VERIFICATION,
    )

    def to_dict(self) -> dict:
        return {
            "task_id":                   self.task_id,
            "category":                  self.category,
            "priority":                  self.priority,
            "is_blocking":               self.is_blocking,
            "title":                     self.title,
            "reason":                    self.reason,
            "estimated_impact":          self.estimated_impact,
            "completion_rule":           self.completion_rule,
            "related_requirement":       self.related_requirement,
            "estimated_duration_months": self.estimated_duration_months,
            "effort_level":              self.effort_level,
            "depends_on":                self.depends_on,
            "cta_label":                 self.cta_label,
            "cta_url":                   self.cta_url,
            "req_verification":          self.req_verification.model_dump(),
        }


# ══════════════════════════════════════════════════════════════════════════════
# Internal helpers
# ══════════════════════════════════════════════════════════════════════════════

def _req_safe(requirements: dict, section: str) -> dict:
    """Return requirements[section] as a dict, never None."""
    val = (requirements or {}).get(section)
    return val if isinstance(val, dict) else {}


def _months_for_gap(gap: int) -> int:
    """Estimated months to close a CEFR gap of `gap` steps."""
    return _MONTHS_PER_GAP.get(max(1, min(gap, 5)), 24)


def _effort_for_gap(gap: int) -> str:
    if gap <= 1:
        return "medium"
    return "high"


def _priority(is_blocking: bool, months: int) -> str:
    """
    Assign task priority from blocking status + estimated duration.

    critical — blocking AND long (≥ 6 months): student must start now.
    high     — blocking but short, OR non-blocking but long.
    medium   — non-blocking, 1–5 months.
    low      — non-blocking, completable in days/hours.
    """
    if is_blocking and months >= 6:
        return "critical"
    if is_blocking:
        return "high"
    if months >= 6:
        return "high"
    if months >= 1:
        return "medium"
    return "low"


def _is_language_step(step: str) -> bool:
    """True if a remediation step is about language — handled by _language_tasks."""
    lowered = step.lower()
    return any(kw in lowered for kw in _LANG_STEP_KEYWORDS)


# ══════════════════════════════════════════════════════════════════════════════
# Per-category task generators
# ══════════════════════════════════════════════════════════════════════════════

def _language_tasks(
    student: StudentVectorInput,
    match_result: ProgramMatchResult,
    requirements: dict,
) -> list[PrepTask]:
    """
    Compare student language proficiency against the program admission threshold.

    Decision tree:
      • requirements.language.min_cefr set → use it (authoritative)
      • requirements.language.min_cefr null → fall back to _DEFAULT_MIN_CEFR[lang_code]
      • language code unknown → generate a "verify language requirement" task
      • gap ≤ 0 → student already meets threshold → return []
      • gap > 0 → generate upgrade task with exam recommendation
    """
    lang_req  = _req_safe(requirements, "language")
    min_cefr  = lang_req.get("min_cefr")
    lang_code = _INSTRUCTION_TO_CODE.get(match_result.language_of_instruction, "")

    # Fallback when official requirement not yet populated
    if not min_cefr:
        min_cefr = _DEFAULT_MIN_CEFR.get(lang_code)

    # Cannot determine requirement — surface a verification task
    if not min_cefr or not lang_code:
        return [PrepTask(
            task_id                   = "t_lang_verify",
            category                  = "language",
            priority                  = "medium",
            is_blocking               = False,
            title                     = "Dil şartını doğrula",
            reason                    = (
                "Bu program için gereken minimum dil seviyesi sisteme henüz girilmedi. "
                "Üniversitenin resmi sayfasından teyit et."
            ),
            estimated_impact          = "Dil hazırlığını doğru planlayabilmek için şartı bilmek gerekir.",
            completion_rule           = "Resmi kaynak incelendi; minimum CEFR seviyesi not edildi.",
            related_requirement       = "requirements.language.min_cefr",
            estimated_duration_months = 0,
            effort_level              = "low",
        )]

    required_rank = CEFR_RANK[min_cefr.upper()]

    # Find student's proficiency for the instruction language
    student_entry = next(
        (lp for lp in student.languages
         if lp.language_code.upper() == lang_code),
        None,
    )
    student_cefr  = student_entry.cefr_level.upper() if student_entry else None
    student_rank  = CEFR_RANK.get(student_cefr, -1) if student_cefr else -1

    gap = required_rank - student_rank  # ≤ 0 → satisfied

    if gap <= 0:
        return []   # Requirement already met — generate nothing

    lang_display = _LANG_DISPLAY.get(lang_code, lang_code)
    months       = _months_for_gap(gap)
    exam_info    = (_EXAM_TARGETS.get(lang_code) or {}).get(min_cefr, {})

    if student_cefr:
        reason = (
            f"Programın dil şartı {min_cefr} ({lang_display}), "
            f"mevcut seviyenin {student_cefr}. "
            f"{gap} CEFR basamağı kapatılması gerekiyor (~{months} ay)."
        )
    else:
        reason = (
            f"Programın dil şartı {min_cefr} ({lang_display}) "
            f"ama profilinde {lang_display} kaydı bulunmuyor. "
            "Hazırlığa başlamadan önce mevcut seviyeni ölç."
        )

    return [PrepTask(
        task_id                   = f"t_lang_{lang_code.lower()}_to_{min_cefr.lower()}",
        category                  = "language",
        priority                  = _priority(is_blocking=True, months=months),
        is_blocking               = True,
        title                     = f"{lang_display} {min_cefr} seviyesine ulaş",
        reason                    = reason,
        estimated_impact          = (
            "Dil şartı karşılandığında başvurunun önündeki en büyük engel kalkar. "
            "Eşleşme motorunun güven puanı yükselir."
        ),
        completion_rule           = (
            exam_info.get("exam")
            or f"{lang_display} {min_cefr} düzeyinde geçerli sertifika alındı"
        ),
        related_requirement       = "requirements.language.min_cefr",
        estimated_duration_months = months,
        effort_level              = _effort_for_gap(gap),
        cta_label                 = exam_info.get("cta_label"),
        cta_url                   = exam_info.get("cta_url"),
    )]


def _academic_tasks(
    match_result: ProgramMatchResult,
    lang_task_id: Optional[str],
) -> list[PrepTask]:
    """
    Convert match_result.remediation_steps into academic prep tasks.

    The matching engine is the single source of truth for academic gaps.
    Steps that describe language gaps are filtered out (handled by _language_tasks).
    Studienkolleg steps receive special treatment: 12-month duration, depends on
    the language task (if one exists) because German C1 is required to enter.
    """
    tasks: list[PrepTask] = []

    for i, step in enumerate(match_result.remediation_steps):
        if _is_language_step(step):
            continue

        is_studienkolleg = any(
            kw in step.lower()
            for kw in ("studienkolleg", "feststellungsprüfung", "feststellungsprufung")
        )

        if is_studienkolleg:
            tasks.append(PrepTask(
                task_id                   = "t_studienkolleg",
                category                  = "academic",
                priority                  = "critical",
                is_blocking               = True,
                title                     = "Studienkolleg tamamla ve Feststellungsprüfung'u geç",
                reason                    = (
                    "Anadolu Lisesi diplomasıyla Almanya'daki üniversitelere doğrudan başvurulamaz. "
                    "Studienkolleg, 1 yıllık denklik programıdır ve Feststellungsprüfung'u geçmek "
                    "tam üniversite yeterliliği sağlar."
                ),
                estimated_impact          = (
                    "Feststellungsprüfung belgesi Almanya'daki tüm devlet üniversitelerine "
                    "doğrudan başvuru hakkı açar."
                ),
                completion_rule           = (
                    "Feststellungsprüfung başarıyla geçildi ve "
                    "Hochschulzugangsberechtigung belgesi alındı."
                ),
                related_requirement       = "match_result.remediation_steps",
                estimated_duration_months = 12,
                effort_level              = "high",
                depends_on                = [lang_task_id] if lang_task_id else [],
                cta_label                 = "Studienkolleg Rehberi",
                cta_url                   = "https://www.studienkollegs.de/",
            ))
        else:
            tasks.append(PrepTask(
                task_id                   = f"t_academic_{i}",
                category                  = "academic",
                priority                  = "critical" if i == 0 else "high",
                is_blocking               = True,
                title                     = step,
                reason                    = (
                    f"Eşleşme motoru bu gereklilik karşılanmadan başvuruyu ilerletemiyor: "
                    f"«{step}»"
                ),
                estimated_impact          = (
                    "Bu adım tamamlandığında başvuru profili güçlenir ve "
                    "eşleşme puanı yükselir."
                ),
                completion_rule           = f"Gereklilik tamamlandı: {step}",
                related_requirement       = "match_result.remediation_steps",
                estimated_duration_months = 3,
                effort_level              = "medium",
            ))

    return tasks


def _portfolio_tasks(
    student: StudentVectorInput,
    match_result: ProgramMatchResult,
    requirements: dict,
    program_name: str,
) -> list[PrepTask]:
    """
    Generate a portfolio task when the program requires one.

    Source priority:
      1. requirements.portfolio.required (human-verified)
      2. match_result.requires_portfolio (matching engine signal, inferred from career_tags)

    If required=False/None → no task.
    If required=True and student has ART/DESIGN talent → "strengthen existing work".
    If required=True and no art talent → "create portfolio from scratch" (critical).
    """
    portfolio_req = _req_safe(requirements, "portfolio")
    required      = portfolio_req.get("required")

    # Fall back to matching engine when requirements not yet populated
    if required is None:
        required = match_result.requires_portfolio

    if not required:
        return []

    has_art_background = any(
        t.category.upper() in ("ART", "DESIGN", "ARCHITECTURE")
        for t in (student.talents or [])
    )

    if has_art_background:
        return [PrepTask(
            task_id                   = "t_portfolio_strengthen",
            category                  = "portfolio",
            priority                  = "high",
            is_blocking               = True,
            title                     = "Portfolyonu düzenle ve programa özgü hale getir",
            reason                    = (
                f"{program_name} portfolyo gerektiriyor. "
                "Profilinde sanat/tasarım geçmişin var — mevcut çalışmaları derle ve öne çıkar."
            ),
            estimated_impact          = (
                "Programa özgü, güçlü bir portfolyo kabul komitesinde ayırt edici etki yaratır."
            ),
            completion_rule           = (
                "10–20 seçilmiş çalışma, her biri için kısa açıklama ve "
                "PDF + web formatında yayına hazır portfolyo tamamlandı."
            ),
            related_requirement       = "requirements.portfolio.required",
            estimated_duration_months = 2,
            effort_level              = "medium",
            cta_label                 = "Portfolyo İpuçları (Dezeen)",
            cta_url                   = "https://www.dezeen.com/architecture-portfolio-tips/",
        )]
    else:
        return [PrepTask(
            task_id                   = "t_portfolio_create",
            category                  = "portfolio",
            priority                  = "critical",
            is_blocking               = True,
            title                     = "Portfolyo oluştur (başvuru için zorunlu)",
            reason                    = (
                f"{program_name} portfolyo gerektiriyor ama profilinde kayıtlı "
                "sanat/tasarım çalışması yok. Bu en acil görevlerinden biri."
            ),
            estimated_impact          = (
                "Portfolyo olmadan başvuru tamamlanamaz. "
                "En erken başlanması gereken görev."
            ),
            completion_rule           = (
                "En az 8–12 orijinal çalışmadan oluşan, "
                "açıklamalı dijital portfolyo hazır ve gözden geçirildi."
            ),
            related_requirement       = "requirements.portfolio.required",
            estimated_duration_months = 4,
            effort_level              = "high",
        )]


def _financial_tasks(
    student: StudentVectorInput,
    match_result: ProgramMatchResult,
) -> list[PrepTask]:
    """
    Surface financial gaps and apply-required scholarships.

    Logic:
      1. Always surface 🏅-prefixed scholarships (apply-required, not auto-awarded).
      2. If budget is 0 → student hasn't entered budget; ask them to do so.
      3. If total_cost > budget → compute deficit; generate a gap-closing task.
      4. If total_cost ≤ budget → budget is sufficient; no financial gap task.
    """
    tasks:         list[PrepTask] = []
    budget:        float          = student.max_annual_budget_usd or 0.0
    total_cost:    float          = match_result.total_annual_cost_usd or 0.0

    # ── 1. Apply-required scholarships ────────────────────────────────────────
    apply_scholarships = [
        s for s in (match_result.scholarships_awarded or [])
        if s.startswith("🏅")
    ]
    for schol in apply_scholarships:
        schol_name = schol.lstrip("🏅").strip()
        safe_id    = schol_name.lower().replace(" ", "_").replace("-", "_")[:30]
        tasks.append(PrepTask(
            task_id                   = f"t_schol_{safe_id}",
            category                  = "financial",
            priority                  = "high",
            is_blocking               = False,
            title                     = f"{schol_name} bursu için başvur",
            reason                    = (
                f"{schol_name} bu programa başvuranlara açık — "
                "ancak otomatik verilmiyor, ayrı başvuru gerekiyor."
            ),
            estimated_impact          = (
                "Burs onaylandığında yıllık net maliyet önemli ölçüde düşer."
            ),
            completion_rule           = (
                f"{schol_name} başvurusu eksiksiz dolduruldu ve gönderildi."
            ),
            related_requirement       = "match_result.scholarships_awarded",
            estimated_duration_months = 2,
            effort_level              = "medium",
        ))

    # ── 2. Budget not entered ─────────────────────────────────────────────────
    if budget <= 0:
        tasks.append(PrepTask(
            task_id                   = "t_financial_plan",
            category                  = "financial",
            priority                  = "high",
            is_blocking               = False,
            title                     = "Yıllık bütçeni belirle ve finansman planı yap",
            reason                    = (
                f"Bu programın tahmini yıllık maliyeti ${total_cost:,.0f}. "
                "Profilde bütçe girilmediği için karşılama analizi yapılamıyor."
            ),
            estimated_impact          = (
                "Bütçeni netleştirmek tüm finansal hazırlık adımlarına temel oluşturur."
            ),
            completion_rule           = (
                "Yıllık bütçe profil sayfasına girildi; "
                "burs ve finansman senaryoları incelendi."
            ),
            related_requirement       = "student.max_annual_budget_usd",
            estimated_duration_months = 0,
            effort_level              = "low",
        ))
        return tasks

    # ── 3. Budget deficit ─────────────────────────────────────────────────────
    deficit = total_cost - budget
    if deficit > 0:
        tasks.append(PrepTask(
            task_id                   = "t_financial_gap",
            category                  = "financial",
            priority                  = "high",
            is_blocking               = False,
            title                     = f"Yıllık ${deficit:,.0f} finansman açığını kapat",
            reason                    = (
                f"Tahmini yıllık maliyet ${total_cost:,.0f}, "
                f"bütçen ${budget:,.0f}. "
                f"${deficit:,.0f} açık var."
            ),
            estimated_impact          = (
                "Finansman güvence altına alınmadan yurt dışı okumak "
                "sürdürülemez hale gelebilir."
            ),
            completion_rule           = (
                "Açığı kapatacak burs onaylandı veya aile katkısı / "
                "banka kredisi gibi alternatif finansman planı yazılı hale getirildi."
            ),
            related_requirement       = (
                "student.max_annual_budget_usd / match_result.total_annual_cost_usd"
            ),
            estimated_duration_months = 6,
            effort_level              = "medium",
        ))

    return tasks


def _document_tasks(
    requirements: dict,
    country: str,
    university_name: str,
) -> list[PrepTask]:
    """
    Generate grouped document preparation tasks.

    Grouping strategy (one task per document type, not one per document):
      Group A — Apostille / certified translation (all docs with apostille_required=True)
      Group B — Written statement (motivation letter, personal statement, SOP)
      Group C — CV / résumé
      Group D — Reference letters

    Source priority:
      1. requirements.required_documents.items (program-specific, if populated)
      2. _COUNTRY_DOCS[country]  (country-level default)
      3. _COUNTRY_DOCS["_default"]
    """
    req_docs  = _req_safe(requirements, "required_documents")
    items     = req_docs.get("items") or []

    if not items:
        items = _COUNTRY_DOCS.get(country) or _COUNTRY_DOCS["_default"]

    tasks: list[PrepTask] = []

    # ── Group A: Apostille ────────────────────────────────────────────────────
    apostille_docs = [d for d in items if d.get("apostille_required") is True]
    if apostille_docs:
        doc_labels = " · ".join(d["label"] for d in apostille_docs)
        tasks.append(PrepTask(
            task_id                   = "t_doc_apostille",
            category                  = "documents",
            priority                  = "high",
            is_blocking               = True,
            title                     = "Resmi belgeleri apostil'le",
            reason                    = (
                f"{university_name} için belgelerin Apostil taşıması gerekiyor: "
                f"{doc_labels}."
            ),
            estimated_impact          = (
                "Apostil olmadan belgeler uluslararası alanda resmi olarak "
                "kabul görmez; başvuru reddedilir."
            ),
            completion_rule           = (
                "Tüm gerekli belgeler Türkiye Dışişleri Bakanlığı veya "
                "yetkili notere Apostil onaylatıldı ve güvenli saklandı."
            ),
            related_requirement       = "requirements.required_documents",
            estimated_duration_months = 0,
            effort_level              = "low",
            cta_label                 = "Apostil Nedir? (Dışişleri Bakanlığı)",
            cta_url                   = "https://www.mfa.gov.tr/apostil-hakkinda.tr.mfa",
        ))

    # ── Group B: Written statement ────────────────────────────────────────────
    writing_ids = {
        "motivation_letter", "personal_statement",
        "ucas_personal_statement", "statement_of_purpose",
    }
    writing_docs = [d for d in items if d.get("doc_id") in writing_ids]
    if writing_docs:
        doc_label = writing_docs[0]["label"]
        tasks.append(PrepTask(
            task_id                   = "t_doc_statement",
            category                  = "documents",
            priority                  = "medium",
            is_blocking               = False,
            title                     = f"{doc_label} yaz",
            reason                    = (
                f"{university_name} başvurusu {doc_label} gerektiriyor. "
                "Programa ve hedeflerine özgü, kişisel bir metin olmalı."
            ),
            estimated_impact          = (
                "Güçlü bir motivasyon metni kabul kararında belirleyici etki yapabilir."
            ),
            completion_rule           = (
                "500–800 kelimelik, programa özgü, en az bir kez gözden "
                "geçirilmiş ve bir okuyucu tarafından okunmuş taslak hazır."
            ),
            related_requirement       = "requirements.required_documents",
            estimated_duration_months = 0,
            effort_level              = "medium",
        ))

    # ── Group C: CV ───────────────────────────────────────────────────────────
    if any(d.get("doc_id") == "cv" for d in items):
        tasks.append(PrepTask(
            task_id                   = "t_doc_cv",
            category                  = "documents",
            priority                  = "low",
            is_blocking               = False,
            title                     = "Akademik CV hazırla",
            reason                    = f"{university_name} başvurusu CV gerektiriyor.",
            estimated_impact          = (
                "Deneyimlerini ve başarılarını net aktaran bir CV "
                "başvuruyu güçlendirir."
            ),
            completion_rule           = (
                "1–2 sayfalık, akademik standartlara uygun ve güncel "
                "CV hazır; bir kez gözden geçirildi."
            ),
            related_requirement       = "requirements.required_documents",
            estimated_duration_months = 0,
            effort_level              = "low",
        ))

    # ── Group D: Reference letters ────────────────────────────────────────────
    if any(d.get("doc_id") == "reference_letter" for d in items):
        tasks.append(PrepTask(
            task_id                   = "t_doc_references",
            category                  = "documents",
            priority                  = "medium",
            is_blocking               = False,
            title                     = "Referans mektuplarını ayarla",
            reason                    = (
                f"{university_name} başvurusu en az bir referans mektubu gerektiriyor. "
                "Akademik ya da profesyonel referans kabul edilir."
            ),
            estimated_impact          = (
                "Güçlü referanslar başvuru dosyasını önemli ölçüde güçlendirir "
                "ve değerlendirme sürecinde pozitif sinyal olur."
            ),
            completion_rule           = (
                "Referans verenlerle iletişime geçildi, "
                "tarih ve format konusunda mutabık kalındı."
            ),
            related_requirement       = "requirements.required_documents",
            estimated_duration_months = 1,
            effort_level              = "low",
        ))

    return tasks


def _platform_tasks(
    requirements: dict,
    country: str,
    university_name: str,
) -> list[PrepTask]:
    """
    Generate a task to create an account and start the application on the
    correct platform.

    Source priority:
      1. requirements.application_platform.primary (program-specific)
      2. _COUNTRY_PLATFORM[country]  (country-level default)
      3. Generate a "verify platform" task if still unknown
    """
    platform_req = _req_safe(requirements, "application_platform")
    primary      = platform_req.get("primary")
    primary_url  = platform_req.get("primary_url")
    confidence   = platform_req.get("confidence", "none")

    if not primary:
        entry = _COUNTRY_PLATFORM.get(country)
        if entry:
            primary, confidence = entry

    if not primary:
        return [PrepTask(
            task_id                   = "t_platform_verify",
            category                  = "application",
            priority                  = "high",
            is_blocking               = False,
            title                     = "Başvuru platformunu doğrula",
            reason                    = (
                f"{university_name} için başvuru platformu bilinmiyor. "
                "Üniversitenin resmi sayfasından öğren."
            ),
            estimated_impact          = (
                "Platformu erkenden öğrenmek son dakika teknik sorunlarını önler."
            ),
            completion_rule           = (
                "Başvuru platformu tespit edildi ve hesap oluşturuldu."
            ),
            related_requirement       = "requirements.application_platform.primary",
            estimated_duration_months = 0,
            effort_level              = "low",
        )]

    platform_info = _PLATFORM_DISPLAY.get(primary, (primary, None))
    platform_name = platform_info[0]
    platform_url  = primary_url or platform_info[1]
    conf_note     = " (üniversiteden doğrula)" if confidence == "low" else ""

    return [PrepTask(
        task_id                   = f"t_platform_{primary.replace('-', '_')}",
        category                  = "application",
        priority                  = "high" if confidence in ("high", "medium") else "medium",
        is_blocking               = False,
        title                     = f"{platform_name} hesabı oluştur ve başvuruyu başlat{conf_note}",
        reason                    = (
            f"{university_name} başvuruları {platform_name} üzerinden yapılıyor{conf_note}. "
            "Hesabı erkenden açmak sistemi tanımana yardımcı olur."
        ),
        estimated_impact          = (
            "Platformu öğrenmek ve hesabı erkenden açmak "
            "son dakika hatalarını ve teknik gecikmeleri önler."
        ),
        completion_rule           = (
            f"{platform_name} hesabı oluşturuldu; "
            f"{university_name} için başvuru formu açıldı."
        ),
        related_requirement       = "requirements.application_platform.primary",
        estimated_duration_months = 0,
        effort_level              = "low",
        cta_label                 = f"{platform_name} Platformu" if platform_url else None,
        cta_url                   = platform_url,
    )]


def _deadline_tasks(
    requirements: dict,
    university_name: str,
) -> list[PrepTask]:
    """
    Generate a deadline-verification task when the application deadline is unknown.

    If at least one item in requirements.application_deadlines.items has a date,
    no task is generated — the timeline layer handles urgency from known dates.
    If rolling_admissions is explicitly True, generate a different advisory.
    """
    deadline_req    = _req_safe(requirements, "application_deadlines")
    items           = deadline_req.get("items") or []
    rolling         = deadline_req.get("rolling_admissions")

    if rolling is True:
        return [PrepTask(
            task_id                   = "t_deadline_rolling",
            category                  = "application",
            priority                  = "high",
            is_blocking               = True,
            title                     = "Erken başvur — sürekli kabul uygulanıyor",
            reason                    = (
                f"{university_name} sürekli kabul (rolling admissions) ile çalışıyor: "
                "kontenjanlar dolunca başvurular kapanır."
            ),
            estimated_impact          = (
                "Erken başvurmak hem kabul şansını artırır hem de "
                "finansal yardım paketlerinden yararlanmayı sağlar."
            ),
            completion_rule           = (
                "Başvuru eksiksiz hazırlandı ve uygun olan "
                "en erken tarihte gönderildi."
            ),
            related_requirement       = "requirements.application_deadlines.rolling_admissions",
            estimated_duration_months = 0,
            effort_level              = "low",
        )]

    known_dates = [d for d in items if d.get("date")]
    if known_dates:
        return []   # Dates are known — timeline layer handles urgency display

    return [PrepTask(
        task_id                   = "t_deadline_verify",
        category                  = "application",
        priority                  = "critical",
        is_blocking               = True,
        title                     = "Başvuru tarihini öğren ve takvime ekle",
        reason                    = (
            f"{university_name} için başvuru tarihi sisteme henüz girilmedi. "
            "Tarihi bilmeden hazırlık planı oluşturulamaz."
        ),
        estimated_impact          = (
            "Tarihi erkenden öğrenmek tüm görevlerin önceliğini "
            "doğru şekilde belirlemeyi sağlar."
        ),
        completion_rule           = (
            "Başvuru tarihi üniversitenin resmi sayfasından teyit edildi "
            "ve dijital takvime eklendi."
        ),
        related_requirement       = "requirements.application_deadlines",
        estimated_duration_months = 0,
        effort_level              = "low",
    )]


# ══════════════════════════════════════════════════════════════════════════════
# Sorting and dependency wiring
# ══════════════════════════════════════════════════════════════════════════════

_PRIORITY_ORDER: dict[str, int] = {
    "critical": 0, "high": 1, "medium": 2, "low": 3,
}


def _sort_tasks(tasks: list[PrepTask]) -> list[PrepTask]:
    """
    Sort tasks by: priority → blocking status → estimated duration (shortest first).

    This ordering ensures:
      • Critical blocking tasks (longest runway) surface at the top.
      • Quick wins within a priority band appear before long efforts.
    """
    return sorted(
        tasks,
        key=lambda t: (
            _PRIORITY_ORDER.get(t.priority, 9),
            0 if t.is_blocking else 1,
            t.estimated_duration_months,
        ),
    )


def _wire_dependencies(tasks: list[PrepTask]) -> list[PrepTask]:
    """
    Add depends_on links that were not set during generation.

    Rules:
      • t_doc_apostille depends on nothing (can be started immediately).
      • t_doc_statement depends on t_platform_* (knowing the platform
        helps personalise the statement format).
      • Any task with category="documents" or category="application" and
        is_blocking=False: no additional dependencies added here.

    Currently the only non-trivial dependency (Studienkolleg → language) is
    already wired at generation time in _academic_tasks. This function is a
    hook for future dependency rules without touching per-generator logic.
    """
    # Index task_ids for quick lookup
    by_id = {t.task_id: t for t in tasks}

    # Rule: if t_doc_statement exists and any t_platform_* exists,
    # the statement task benefits from knowing the platform format.
    # This is advisory, not blocking — we leave depends_on empty for now
    # so the student can write in parallel.

    return tasks  # Currently a pass-through; extend as rules are identified.


# ══════════════════════════════════════════════════════════════════════════════
# Public API
# ══════════════════════════════════════════════════════════════════════════════

def generate_tasks(
    student: StudentVectorInput,
    match_result: ProgramMatchResult,
    requirements: Optional[dict],
) -> list[PrepTask]:
    """
    Generate a prioritized preparation task list for one shortlisted program.

    Parameters
    ──────────
    student
        Full student profile. The generator reads: languages, talents,
        max_annual_budget_usd. No other fields are used.

    match_result
        Output from the matching engine for this specific program.
        Used for: language_of_instruction, country, university_name, program_name,
        remediation_steps, requires_portfolio, total_annual_cost_usd,
        net_tuition_usd, scholarships_awarded.

    requirements
        The program's requirements object from programs.json (the schema defined
        in docs/program-requirements-schema.md). May be None or all-null for
        programs not yet populated — the generator falls back gracefully to
        country-level inference and matching-engine signals in that case.

    Returns
    ───────
    list[PrepTask]
        Sorted: critical → high → medium → low.
        Within the same priority: blocking before non-blocking.
        Within the same priority + blocking status: shortest duration first.

        Only tasks for unmet requirements are included.
        If a requirement is already satisfied, no task is generated for it.
        Every task has related_requirement set, pointing back to the source field.

    Examples
    ────────
    Student has B1 English, program requires B2 → generates language upgrade task.
    Student has C1 German, program requires C1 → no language task.
    Student has no portfolio, program requires one → generates critical portfolio task.
    requirements is None (not yet populated) → falls back gracefully to country defaults.
    """
    req = requirements or {}

    # ── Language ───────────────────────────────────────────────────────────────
    lang_tasks   = _language_tasks(student, match_result, req)
    lang_task_id = lang_tasks[0].task_id if lang_tasks else None

    # ── Academic (matching engine is authoritative — do not recompute) ─────────
    academic_tasks = _academic_tasks(match_result, lang_task_id)

    # ── Portfolio ─────────────────────────────────────────────────────────────
    portfolio_tasks = _portfolio_tasks(
        student, match_result, req, match_result.program_name,
    )

    # ── Financial ─────────────────────────────────────────────────────────────
    financial_tasks = _financial_tasks(student, match_result)

    # ── Documents ─────────────────────────────────────────────────────────────
    document_tasks = _document_tasks(req, match_result.country, match_result.university_name)

    # ── Application platform ──────────────────────────────────────────────────
    platform_tasks = _platform_tasks(req, match_result.country, match_result.university_name)

    # ── Deadline ──────────────────────────────────────────────────────────────
    deadline_tasks = _deadline_tasks(req, match_result.university_name)

    all_tasks = (
        deadline_tasks    # Always first: gates everything else
        + lang_tasks
        + academic_tasks
        + portfolio_tasks
        + financial_tasks
        + document_tasks
        + platform_tasks
    )

    all_tasks = _wire_dependencies(all_tasks)
    return _sort_tasks(all_tasks)
