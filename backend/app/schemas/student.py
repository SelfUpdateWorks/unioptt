"""
Pydantic schemas for student profile data — the anonymized core of the KDDE platform.

Assessment batteries and their output fields in StudentVectorInput:
  1. RIASEC Holland (30 items)  → realistic … conventional
  2. OFFPP-37 (37 items)        → openness, conscientiousness, extraversion,
                                   agreeableness, emotional_stability (Big Five N-inverse)
  3. MPQ-40 (40 items)          → cultural_empathy … emotional_stability_mpq … transition_safety
  4. UCAF [PLANNED]             → verbal_logic_score, quantitative_reasoning_score

Field naming convention:
  emotional_stability     = OFFPP Big Five dimension (PsychometricResult)
  emotional_stability_mpq = MPQ-40 adaptability dimension (AdaptabilityResult)
"""
from __future__ import annotations
import uuid
from typing import Optional
from pydantic import BaseModel, Field


class LanguageProficiency(BaseModel):
    language_code: str          # e.g. "EN", "DE", "IT", "FR"
    cefr_level: str             # "A1" … "C2"
    test_name: Optional[str] = None    # "IELTS", "TOEFL", "TestDaF", "DSD_II"
    test_score: Optional[float] = None


class TalentProfile(BaseModel):
    category: str               # "SPORT" | "ART" | "SCIENCE_RESEARCH" | "ESPORTS" | "REWARD"
    title: str                  # e.g. "Valorant Team Captain"
    branch: str                 # e.g. "Valorant", "Swimming", "Violin"
    level: str                  # "NATIONAL_TEAM" | "VARSITY_RECRUIT" | "LICENSED_CLUB"
                                # | "HIGH_SCHOOL_VARSITY" | "HOBBYIST"
    description: Optional[str] = None
    in_game_rank: Optional[str] = None   # "Radiant", "Grandmaster", "Grand Champion" (Esports only)
    primary_role: Optional[str] = None   # "IGL", "Duelist", "Solo Violinist", "Forward"
    portfolio_url: Optional[str] = None


class StudentVectorInput(BaseModel):
    """
    The anonymized input vector fed to the matching engine.
    PII is never stored here — only the UUID links back to the User table.
    """
    student_id: str = Field(default_factory=lambda: str(uuid.uuid4()))

    # ── Demographics ──────────────────────────────────────────────────────────
    city_of_residence: str
    birth_year: int

    # ── Citizenship (drives tuition eligibility) ──────────────────────────────
    primary_citizenship: str            # ISO-3166-1 alpha-2 (e.g. "TR")
    dual_citizenship: Optional[str] = None
    has_blue_card: bool = False         # TR Blue Card → domestic tuition backdoor

    # ── High school ────────────────────────────────────────────────────────────
    high_school_name: Optional[str] = None
    # "ELITE"    → Robert College, Koç School, Hisar (+10 pts A score for UK programs)
    # "STANDARD" → all other Turkish schools
    high_school_tier: str = "STANDARD"

    # ── Academic credentials ───────────────────────────────────────────────────
    curriculum_type: str                     # See models/student.py for canonical names
    gpa_unweighted: float                    # Normalized to 4.0 scale (was: gpa)
    diploma_score: Optional[float] = None   # Abitur (1.0 best–4.0 worst), Matura pts, etc.
    yks_numerical_score: Optional[float] = None
    yks_equal_weight: Optional[float] = None

    # ── Extended academic data ────────────────────────────────────────────────
    subject_grades: Optional[dict] = None        # {"Math": 92, "Physics": 88}
    # YKS track chosen on the form: sayisal | ea | sozel | dil. Until 19 Dec
    # 2026 this never left the browser, so the form forgot it on every visit.
    high_school_track: Optional[str] = None
    standardized_tests: Optional[dict] = None    # {"SAT": 1400, "ACT": 31}
    academic_rigor_tolerance: str = "MEDIUM"     # LOW | MEDIUM | HIGH

    # ── Motivations & lifestyle ───────────────────────────────────────────────
    motivations: Optional[dict] = None
    lifestyle: Optional[dict] = None
    future_vision: Optional[dict] = None

    # ── Financial ceiling ─────────────────────────────────────────────────────
    max_annual_budget_usd: float
    scholarship_need_level: str = "NOT_NECESSARY"

    # ── Prior applications ────────────────────────────────────────────────────
    prior_applications: Optional[list] = []
    # [{"university_name": str, "program_name": str, "status": "REJECTED"|"ACCEPTED"|"PENDING"}]
    # ESSENTIAL = blocks programs with no scholarship opportunity
    # PREFERRED  = 15-pt score penalty per qualifying program without scholarship
    # NOT_NECESSARY = no effect on score

    # ── Secondary interests (intellectual curiosity beyond declared major) ─────
    secondary_interests: Optional[list] = []
    # e.g. ["design", "psychology", "sustainability"] — up to 3
    # Not a scoring dimension yet; enriches match rationale text (MVP)

    # ── Languages ─────────────────────────────────────────────────────────────
    languages: list[LanguageProficiency]

    # ── Talents / TADC ────────────────────────────────────────────────────────
    talents: list[TalentProfile] = []

    # ── Battery 1: RIASEC Holland Model (0–100) ───────────────────────────────
    realistic: float = 50.0
    investigative: float = 50.0
    artistic: float = 50.0
    social: float = 50.0
    enterprising: float = 50.0
    conventional: float = 50.0

    # ── Battery 2: OFFPP-37 — Big Five equivalents (0–100) ──────────────────
    openness: float = 50.0              # Deneyime Açıklık
    conscientiousness: float = 50.0     # Öz-disiplin / Sorumluluk
    extraversion: float = 50.0          # Dışadönüklük
    agreeableness: float = 50.0         # Uyumluluk
    emotional_stability: float = 50.0   # Duygusal Denge (Big Five N-inverse)
    flexibility: float = 50.0           # Esneklik

    # ── Battery 3: MPQ-40 — Cross-Cultural Adaptability (0–100) ──────────────
    cultural_empathy: float = 50.0          # CE
    social_initiative: float = 50.0         # SI — Culture Map Scale 3 trigger
    open_mindedness: float = 50.0           # OM
    emotional_stability_mpq: float = 50.0   # ES (MPQ-40) — Culture Map Scale 1 trigger
    transition_safety: float = 50.0         # TS

    # ── Battery 4: UCAF — Cognitive Aptitude [PLANNED] (0–100) ───────────────
    # Defaults 50.0 (neutral) until UCAF questions are authored.
    # Referenced by report Template A §1.1 (blueprint Section 10).
    verbal_logic_score: float = 50.0
    quantitative_reasoning_score: float = 50.0

    # ── Assessment completion flags ──────────────────────────────────────────
    # Distinguish completed assessments from placeholder defaults (all scores = 50.0).
    # The matching engine enforces strictly neutral scores when a battery is not completed,
    # preventing placeholder values from inflating or deflating recommendations.
    # Set by profile.py match-vector endpoint based on DB row presence + non-sentinel check.
    # NOTE: A proper implementation requires a DB column (deferred to Sprint 2+).
    #       Current detection: battery_row_exists AND any_score != 50.0.
    riasec_completed: bool = False   # True when RIASEC battery (30 items) has been scored
    offpp_completed: bool = False    # True when OFFPP-37 battery has been scored
    mpq_completed: bool = False      # True when MPQ-40 battery has been scored
    ucaf_completed: bool = False     # Always False — UCAF questions not yet authored
