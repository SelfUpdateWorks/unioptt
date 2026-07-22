from __future__ import annotations
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Parental consent fields
    is_minor: Mapped[bool] = mapped_column(Boolean, default=True)
    parent_email: Mapped[str | None] = mapped_column(String, nullable=True)
    parent_phone: Mapped[str | None] = mapped_column(String, nullable=True)
    consent_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relations
    parent_consent_log: Mapped[ParentConsentLog | None] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    student_profile: Mapped["StudentProfile | None"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email}>"


class ParentConsentLog(Base):
    __tablename__ = "parent_consent_logs"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    verified_ip: Mapped[str] = mapped_column(String, nullable=False)
    verification_method: Mapped[str] = mapped_column(String, nullable=False)  # SMS_OTP | EMAIL_LINK
    consent_blob: Mapped[str] = mapped_column(String, nullable=False)  # Encrypted disclosure snapshot
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped[User] = relationship(back_populates="parent_consent_log")


# Avoid circular import
from app.models.student import StudentProfile  # noqa: E402
