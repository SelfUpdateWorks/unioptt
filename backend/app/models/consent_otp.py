"""
Parental consent OTP — persisted, expiring, single-purpose.

Why this exists
---------------
Consent codes were previously held in a module-level dictionary. That had two
consequences, both fatal for real users:

  1. The API is hosted on a tier that suspends after inactivity. Every restart
     wiped the dictionary, so a parent who took a few minutes to respond found
     their code rejected — with no way to request another.
  2. Verification scanned the dictionary for any matching code, so two students
     holding the same six digits could verify each other's accounts.

Storing codes in the database fixes the first; looking them up by user rather
than by value fixes the second.

Codes are stored hashed. A six-digit code is low-entropy, but the row also
carries the parent's contact details and a plaintext code in the database
would be a needless liability.
"""
from __future__ import annotations
from datetime import datetime

from sqlalchemy import String, Integer, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ParentConsentOTP(Base):
    __tablename__ = "parent_consent_otps"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    code_hash: Mapped[str] = mapped_column(String, nullable=False)

    # Where the code was sent, so a resend can reuse it and the consent log
    # can record who actually received it.
    parent_email: Mapped[str | None] = mapped_column(String, nullable=True)

    expires_at:  Mapped[datetime]        = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Brute-force guard: six digits is only a million combinations.
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        Index("ix_consent_otp_user", "user_id"),
    )
