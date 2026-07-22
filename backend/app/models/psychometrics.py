"""
Psychometric result models — separated from student.py per blueprint Section 9.1.

Three assessment batteries:
  1. RIASEC Holland (30 items)        → interest profile + three_letter_code
  2. OFFPP-37 / OFFPP (37 items)     → Big Five personality dimensions
  3. MPQ-40 (40 items)                → cross-cultural adaptability (AdaptabilityResult)

Planned 4th battery:
  4. UCAF — Unified Cognitive Aptitude Framework
     → verbal_logic_score, quantitative_reasoning_score
     Fields are pre-added here so the DB schema is ready when the assessment
     questions are authored. Both default to 50.0 (neutral / not yet taken).

Total assessed: 107 items (current) + UCAF items (planned).
"""
from __future__ import annotations
from datetime import datetime
from sqlalchemy import String, Float, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class PsychometricResult(Base):
    """
    Stores scored output of the RIASEC + OFFPP-37 (OFFPP) batteries.
    One row per student (UNIQUE constraint on student_profile_id).
    """
    __tablename__ = "psychometric_results"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    student_profile_id: Mapped[str] = mapped_column(
        String, ForeignKey("student_profiles.id", ondelete="CASCADE"), unique=True
    )

    # ── RIASEC Holland Model (0–100 each) ─────────────────────────────────────
    realistic: Mapped[float] = mapped_column(Float, default=50.0)
    investigative: Mapped[float] = mapped_column(Float, default=50.0)
    artistic: Mapped[float] = mapped_column(Float, default=50.0)
    social: Mapped[float] = mapped_column(Float, default=50.0)
    enterprising: Mapped[float] = mapped_column(Float, default=50.0)
    conventional: Mapped[float] = mapped_column(Float, default=50.0)
    three_letter_code: Mapped[str] = mapped_column(String, default="ISA")

    # ── Big Five / OFFPP-37 equivalents — "OFFPP" in blueprint (0–100 each) ──
    openness: Mapped[float] = mapped_column(Float, default=50.0)          # Deneyime Açıklık
    conscientiousness: Mapped[float] = mapped_column(Float, default=50.0) # Öz-disiplin / Sorumluluk
    extraversion: Mapped[float] = mapped_column(Float, default=50.0)      # Dışadönüklük
    agreeableness: Mapped[float] = mapped_column(Float, default=50.0)     # Uyumluluk
    emotional_stability: Mapped[float] = mapped_column(Float, default=50.0) # Duygusal Denge (N inverse)

    # ── UCAF — Unified Cognitive Aptitude Framework (0–100 each) ─────────────
    # NOTE: These are NEW fields (blueprint Section 10, Template A §1.1).
    # No assessment questions exist yet — values stay at 50.0 (neutral) until
    # the UCAF battery is authored and the assessment router handles battery="ucaf".
    verbal_logic_score: Mapped[float] = mapped_column(Float, default=50.0)
    quantitative_reasoning_score: Mapped[float] = mapped_column(Float, default=50.0)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationship back to StudentProfile (defined there via back_populates)
    student = relationship("StudentProfile", back_populates="psychometrics")


class AdaptabilityResult(Base):
    """
    Stores scored output of the MPQ-40 battery — cross-cultural adaptability.
    One row per student (UNIQUE constraint on student_profile_id).

    Used in matching engine P score (40% weight) and Culture Map engine (Section 7).
    """
    __tablename__ = "adaptability_results"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    student_profile_id: Mapped[str] = mapped_column(
        String, ForeignKey("student_profiles.id", ondelete="CASCADE"), unique=True
    )

    # ── MPQ-40 dimensions (0–100 each) ───────────────────────────────────────
    cultural_empathy: Mapped[float] = mapped_column(Float, default=50.0)       # CE
    social_initiative: Mapped[float] = mapped_column(Float, default=50.0)    # SI
    open_mindedness: Mapped[float] = mapped_column(Float, default=50.0)      # OM
    emotional_stability_mpq: Mapped[float] = mapped_column(Float, default=50.0) # ES (MPQ-40 — distinct from OFFPP emotional_stability)
    flexibility: Mapped[float] = mapped_column(Float, default=50.0)          # FL
    transition_safety: Mapped[float] = mapped_column(Float, default=50.0)    # TS (confidence in transition)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    student = relationship("StudentProfile", back_populates="adaptability")
