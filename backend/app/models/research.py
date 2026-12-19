"""
Research agent tables: the queue of programmes waiting to be checked, and the
checked records themselves.

WHY TWO TABLES
A student shortlisting a programme is a *request*; the agent's report is a
*result*. They have different lifetimes. A request is created the moment a
student shows interest and is finished within minutes or days; a result lives
for a whole application cycle and is read by every student who opens that
programme's Prepare page. Keeping them apart means a failed run never touches
a good record, and a re-check can be queued without hiding the old one.

WHY NOT FILES ANY MORE
Until 19 Dec 2026 results were written as JSON files under app/data/. Render's
disk is wiped on every deploy, so every record the n8n flow wrote was lost the
next time main was pushed. Postgres (Supabase) is the only storage here that
survives a deploy.

NO PERSONAL DATA
Neither table links to a student. The queue records *which programme* was
asked for and how many times, never *who* asked. A verified record is about a
university's pages, and is the same for everyone.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class VerifiedRequirement(Base):
    """One Programme Due Diligence Report, stored against a programme slug."""

    __tablename__ = "verified_requirements"

    program_slug: Mapped[str] = mapped_column(String, primary_key=True)
    programme:    Mapped[str | None] = mapped_column(String, nullable=True)
    intake:       Mapped[str | None] = mapped_column(String, nullable=True)
    report_date:  Mapped[str | None] = mapped_column(String, nullable=True)

    # Adapted form the preparation engine reads.
    requirements: Mapped[dict] = mapped_column(JSON, nullable=False)
    # Per-status section counts, e.g. {"Verified": 4, "Needs Review": 2}.
    sections:     Mapped[dict] = mapped_column(JSON, nullable=False)
    # The agent's report, whole: the evidence everything above is rebuilt from.
    raw_report:   Mapped[dict] = mapped_column(JSON, nullable=False)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ResearchRequest(Base):
    """A programme waiting for (or having had) a research agent run.

    status:
      queued       waiting for the operator flow to pick it up
      running      claimed by the flow; the agent is working
      done         a record was ingested
      failed       the agent or the write failed; `error` says why
      unsupported  the agent cannot research it (no official domain, or a
                   country the agent has no rules for); `error` says why
    """

    __tablename__ = "research_requests"

    program_slug:    Mapped[str] = mapped_column(String, primary_key=True)
    university_name: Mapped[str] = mapped_column(String, nullable=False)
    program_name:    Mapped[str] = mapped_column(String, nullable=False)
    country:         Mapped[str | None] = mapped_column(String, nullable=True)

    # What the agent's POST /research takes as `programme`.
    agent_programme: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    status:   Mapped[str] = mapped_column(String, nullable=False, default="queued")
    error:    Mapped[str | None] = mapped_column(Text, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # How many times students shortlisted it. Lets the operator see demand.
    request_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    started_at:  Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_research_status_requested", "status", "requested_at"),
    )
