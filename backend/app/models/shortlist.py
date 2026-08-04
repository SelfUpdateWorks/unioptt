"""
Shortlist — the student's own selection, stored server-side.

Why this moved out of the browser
---------------------------------
The shortlist was held in localStorage. That made it invisible to the backend
and lost whenever the student changed device or cleared their browser.

It is also the single most informative signal the product collects. A match
score is what the engine believes; a shortlist is what the student actually
wants. The gap between the two is the most useful thing we can learn from —
and it was being discarded.

Kept deliberately small: one row per (student, programme). Status mirrors the
existing frontend lifecycle so no client-side semantics change.
"""
from __future__ import annotations
from datetime import datetime

from sqlalchemy import String, Float, DateTime, ForeignKey, UniqueConstraint, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ShortlistItem(Base):
    __tablename__ = "shortlist_items"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    student_profile_id: Mapped[str] = mapped_column(
        String, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False
    )

    # Slug derived from (university, programme) — the stable key the frontend
    # already uses for routing, so client and server agree on identity.
    program_slug:    Mapped[str] = mapped_column(String, nullable=False)
    university_name: Mapped[str] = mapped_column(String, nullable=False)
    program_name:    Mapped[str] = mapped_column(String, nullable=False)
    country:         Mapped[str | None] = mapped_column(String, nullable=True)

    # "exploring" | "evaluating" | "first-choice"
    status: Mapped[str] = mapped_column(String, nullable=False, default="exploring")

    # Score at the time of adding. Retained even if the engine later changes,
    # so we can see what the student was looking at when they chose.
    match_score_at_add: Mapped[float | None] = mapped_column(Float, nullable=True)

    added_at:   Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        # A programme may appear on a student's shortlist only once.
        UniqueConstraint("student_profile_id", "program_slug", name="uq_shortlist_student_program"),
        Index("ix_shortlist_student", "student_profile_id"),
    )
