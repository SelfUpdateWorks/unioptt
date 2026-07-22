"""
AnalyticsEvent — persistent store for anonymised product analytics.

Events are flushed from the frontend localStorage buffer via
POST /analytics/ingest.  Each row is a single product event with
no PII: only behavioural signals (event name, anonymous session ID,
public programme names, timestamps).

Privacy contract:
  - session_id  → random UUID per browser tab, never tied to user identity
  - properties  → JSON blob; never contains email, user_id, or personal data
  - No FK to users table — events are intentionally unlinked from identity
"""
from __future__ import annotations
from datetime import datetime
from sqlalchemy import String, Text, DateTime, Index, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"

    id:          Mapped[str]           = mapped_column(String,          primary_key=True)
    session_id:  Mapped[str | None]    = mapped_column(String(128),     nullable=True)
    event_name:  Mapped[str]           = mapped_column(String(64),      nullable=False)
    properties:  Mapped[str | None]    = mapped_column(Text,            nullable=True)   # JSON
    client_ts:   Mapped[datetime|None] = mapped_column(DateTime(timezone=True), nullable=True)
    server_ts:   Mapped[datetime]      = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        # Fast aggregation queries by event type
        Index("ix_analytics_event_name", "event_name"),
        # Fast per-session queries
        Index("ix_analytics_session_id", "session_id"),
    )
