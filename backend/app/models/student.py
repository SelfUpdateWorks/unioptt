"""
Student profile models.

Curriculum types (curriculum_type) — canonical names per VL-KDDE Technical Scaffold:
  ANADOLU_LISESI   — Devlet/Anadolu Lisesi      → Germany: force Studienkolleg (B1 German required)
                                                  → UK: force INTO Manchester unless elite school list
  MESLEK_LISESI    — Meslek/Teknik Anadolu       → Germany: BLOCKED (needs YKS Yerleştirme Belgesi)
                                                  → Canada: block research universities, force applied diplomas
  ABITUR_GERMAN    — German Abitur (Auslandsschule) → Germany H+ direct
  AP_AMERICAN      — 5 AP ≥3 + GPA ≥3.0 (Robert/UAA) → Germany H+ direct
  GIB_MIXED_IB     — Gemischtsprachiges IB (IELEV)    → Germany H+ direct
  FRENCH_AEFE      — AEFE French Bac                   → France Parcoursup direct
  FRENCH_BAC_BILATERAL — LabelFrancÉducation school (Saint Benoît, Notre Dame de Sion…):
                     Turkish Anadolu Lisesi diploma, routed like ANADOLU_LISESI;
                     French enters via the school's language exemption
  IB_DIPLOMA       — International Baccalaureate        → broad global recognition

Legacy names (deprecated — map to canonical on read):
  STANDARD_YKS → ANADOLU_LISESI  |  VOCATIONAL_YKS → MESLEK_LISESI
  ABITUR → ABITUR_GERMAN  |  AP5_TRACK → AP_AMERICAN  |  GIB → GIB_MIXED_IB
  FRENCH_BAC_AEFE → FRENCH_AEFE  |  IB → IB_DIPLOMA

UK approved-school tier (high_school_tier):
  ELITE    — Robert College, Koç School, Hisar School (+10 pts on A score for UK programs)
  STANDARD — All other Turkish high schools
"""
from __future__ import annotations
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import String, Boolean, Float, Integer, DateTime, ForeignKey, Text, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

# Import psychometric models so SQLAlchemy registers their tables before
# create_all() runs. The classes are re-exported for convenience.
from app.models.psychometrics import PsychometricResult, AdaptabilityResult  # noqa: F401

if TYPE_CHECKING:
    from app.models.user import User


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True)

    # ── Demographics ──────────────────────────────────────────────────────────
    birth_year: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str | None] = mapped_column(String, nullable=True)
    city_of_residence: Mapped[str] = mapped_column(String, nullable=False, default="")

    # ── Citizenship ───────────────────────────────────────────────────────────
    primary_citizenship: Mapped[str] = mapped_column(String, nullable=False, default="TR")
    dual_citizenship: Mapped[str | None] = mapped_column(String, nullable=True)
    has_blue_card: Mapped[bool] = mapped_column(Boolean, default=False)

    # ── High school (UK approved-schools tier + name for Culture Map) ─────────
    high_school_name: Mapped[str | None] = mapped_column(String, nullable=True)
    high_school_tier: Mapped[str] = mapped_column(String, nullable=False, default="STANDARD")

    # ── Academic credentials ───────────────────────────────────────────────────
    curriculum_type: Mapped[str] = mapped_column(String, nullable=False, default="ANADOLU_LISESI")
    gpa_unweighted: Mapped[float] = mapped_column(Float, default=0.0)   # Normalized to 4.0 scale (was: gpa)
    diploma_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    yks_numerical_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    yks_equal_weight: Mapped[float | None] = mapped_column(Float, nullable=True)

    # ── Extended academic data (VL-KDDE Scaffold §3.2) ────────────────────────
    subject_grades: Mapped[dict | None] = mapped_column(JSON, nullable=True)   # {"Math": 92, "Physics": 88, ...}
    # sayisal | ea | sozel | dil — added 19 Dec 2026. Existing databases get
    # the column from the ALTER in main.py, since create_all adds no columns.
    high_school_track: Mapped[str | None] = mapped_column(String, nullable=True)
    standardized_tests: Mapped[dict | None] = mapped_column(JSON, nullable=True) # {"SAT": 1400, "ACT": 31}
    academic_rigor_tolerance: Mapped[str] = mapped_column(String, nullable=False, default="MEDIUM")
    # LOW | MEDIUM | HIGH — affects Stage 2 major workload filter

    # ── Motivations & lifestyle (VL-KDDE Scaffold §3.3) ──────────────────────
    motivations: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # {"career_goals": ["researcher", "engineer"], "values": ["impact", "autonomy"]}
    lifestyle: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # {"urban": true, "warm_climate": false, "prefers_small_city": false}
    future_vision: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # {"stay_in_host_country": true, "return_to_turkey": false, "entrepreneurship": true}

    # ── Financial ceiling ─────────────────────────────────────────────────────
    max_annual_budget_usd: Mapped[float] = mapped_column(Float, default=0.0)
    scholarship_need_level: Mapped[str] = mapped_column(String, nullable=False, default="NOT_NECESSARY")

    # ── Prior applications (drives exclusions + badges in results) ────────────
    prior_applications: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # [{"university_name": "TUM", "program_name": "CS", "status": "REJECTED"|"ACCEPTED"|"PENDING"}]
    # ESSENTIAL = hard gate (blocks programs with no scholarship), PREFERRED = score penalty, NOT_NECESSARY = no effect

    # ── Secondary interests (intellectual curiosity beyond declared major) ─────
    secondary_interests: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # ["design", "psychology", "sustainability", ...] — up to 3 picks
    # Used to enrich rationale text; not yet a scoring dimension (MVP)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped[User] = relationship(back_populates="student_profile")
    languages: Mapped[list[StudentLanguage]] = relationship(back_populates="student", cascade="all, delete-orphan")
    talents: Mapped[list[StudentTalent]] = relationship(back_populates="student", cascade="all, delete-orphan")
    psychometrics: Mapped[PsychometricResult | None] = relationship(back_populates="student", uselist=False, cascade="all, delete-orphan")
    adaptability: Mapped[AdaptabilityResult | None] = relationship(back_populates="student", uselist=False, cascade="all, delete-orphan")
    sessions: Mapped[list[CounselingSession]] = relationship(back_populates="student", cascade="all, delete-orphan")


class StudentLanguage(Base):
    __tablename__ = "student_languages"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    student_profile_id: Mapped[str] = mapped_column(String, ForeignKey("student_profiles.id", ondelete="CASCADE"))
    language_code: Mapped[str] = mapped_column(String, nullable=False)
    cefr_level: Mapped[str] = mapped_column(String, nullable=False)
    test_name: Mapped[str | None] = mapped_column(String, nullable=True)
    test_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    student: Mapped[StudentProfile] = relationship(back_populates="languages")


class StudentTalent(Base):
    __tablename__ = "student_talents"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    student_profile_id: Mapped[str] = mapped_column(String, ForeignKey("student_profiles.id", ondelete="CASCADE"))
    category: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    branch_or_modality: Mapped[str] = mapped_column(String, nullable=False)
    competency_level: Mapped[str] = mapped_column(String, nullable=False)
    portfolio_url: Mapped[str | None] = mapped_column(String, nullable=True)
    in_game_rank: Mapped[str | None] = mapped_column(String, nullable=True)
    primary_role: Mapped[str | None] = mapped_column(String, nullable=True)

    student: Mapped[StudentProfile] = relationship(back_populates="talents")


# PsychometricResult and AdaptabilityResult are defined in models/psychometrics.py
# and imported at the top of this file. They are intentionally not redefined here.


class CounselingSession(Base):
    __tablename__ = "counseling_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    student_profile_id: Mapped[str] = mapped_column(String, ForeignKey("student_profiles.id", ondelete="CASCADE"))
    match_report: Mapped[dict] = mapped_column(JSON, nullable=False)
    hitl_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    hitl_resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    counselor_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    student: Mapped[StudentProfile] = relationship(back_populates="sessions")
