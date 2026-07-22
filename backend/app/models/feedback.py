from __future__ import annotations
from datetime import datetime
from sqlalchemy import String, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Feedback(Base):
    """
    Alpha feedback store.

    feedback_type:
        "confusing"          — something is unclear
        "bug"                — something is broken
        "suggestion"         — feature request / improvement idea
        "general"            — open-ended comment
        "assessment_insight" — post-assessment discovery question

    screenshot_data: base64-encoded image (Alpha only; use object storage in production).
    session_id: anonymous UUID from the analytics module — never linked to a user.
    """

    __tablename__ = "feedback"

    id: Mapped[str] = mapped_column(String, primary_key=True)

    feedback_type: Mapped[str] = mapped_column(String(32), nullable=False)

    # Free-text message (nullable for assessment_insight type)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Captured automatically from the browser
    current_page: Mapped[str | None] = mapped_column(String(512), nullable=True)
    browser_info: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # Assessment insight: "definitely" | "maybe" | "not_really"
    insight_response: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # Optional base64 screenshot — use object storage for production
    screenshot_data: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Anonymous session UUID from analytics (no PII)
    session_id: Mapped[str | None] = mapped_column(String(128), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<Feedback id={self.id} type={self.feedback_type}>"
