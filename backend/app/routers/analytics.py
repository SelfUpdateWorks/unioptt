"""
Analytics ingest router — POST /analytics/ingest

Receives batches of anonymised product events flushed from the
frontend localStorage buffer.  No authentication required: events
carry no PII and must be receivable even when auth is broken.

Rate limiting: capped at 500 events per batch on the server side.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.analytics import AnalyticsEvent

import json

router = APIRouter()

_MAX_EVENTS_PER_BATCH = 500
_MAX_EVENT_NAME_LEN   = 64
_MAX_SESSION_ID_LEN   = 128


class AnalyticsBatch(BaseModel):
    events: list[dict[str, Any]]


@router.post("/ingest", status_code=202)
async def ingest_events(
    batch: AnalyticsBatch,
    db: AsyncSession = Depends(get_db),
):
    """
    Accept a batch of analytics events from the frontend.

    Each dict must have at minimum an ``event`` key (the event name).
    Extra keys are stored as a JSON properties blob.
    Malformed or oversized events are silently skipped.
    """
    inserted = 0

    for raw in batch.events[:_MAX_EVENTS_PER_BATCH]:
        event_name = raw.get("event", "")
        if not isinstance(event_name, str) or not event_name:
            continue
        event_name = event_name[:_MAX_EVENT_NAME_LEN]

        session_id = raw.get("session_id")
        session_id = str(session_id)[:_MAX_SESSION_ID_LEN] if session_id else None

        # Parse client-side timestamp if provided
        client_ts: datetime | None = None
        ts_str = raw.get("timestamp")
        if isinstance(ts_str, str):
            try:
                client_ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            except ValueError:
                pass

        # Store all extra fields as the properties blob
        props = {
            k: v for k, v in raw.items()
            if k not in ("event", "session_id", "timestamp")
        }

        db.add(AnalyticsEvent(
            id=str(uuid4()),
            session_id=session_id,
            event_name=event_name,
            properties=json.dumps(props, ensure_ascii=False) if props else None,
            client_ts=client_ts,
        ))
        inserted += 1

    await db.flush()
    return {"accepted": inserted}
