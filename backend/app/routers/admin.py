"""
Founder Mode admin router — GET /admin/overview

Protected by the X-Admin-Key request header matched against the
ADMIN_SECRET environment variable.  An empty ADMIN_SECRET disables
all endpoints.

Aggregates:
  - User count
  - Assessment completions + completion rate
  - Onboarding funnel + most abandoned step
  - Most viewed universities
  - Most shortlisted universities
  - Feedback submissions by type
  - Recent bug reports (errors)
  - Assessment insight responses
  - Average result count per match run

No personal information is returned:
  - No email, name, birth year, GPA, or budget
  - University names are public catalogue data
  - Session IDs are anonymous UUIDs
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any

import json

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models.analytics import AnalyticsEvent
from app.models.feedback import Feedback
from app.models.user import User

router = APIRouter()

# ─── Onboarding funnel (ordered) ──────────────────────────────────────────────

_FUNNEL = [
    "onboarding_started",
    "profile_completed",
    "assessment_started",
    "assessment_completed",
    "recommendations_viewed",
]

# ─── Auth guard ───────────────────────────────────────────────────────────────

def _require_admin(x_admin_key: str = Header(default="")) -> None:
    secret = get_settings().admin_secret
    if not secret or x_admin_key != secret:
        raise HTTPException(status_code=403, detail="Forbidden")


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _most_abandoned(funnel: dict[str, int]) -> str | None:
    """Return the funnel step with the largest absolute drop to the next step."""
    steps = list(funnel.items())
    max_drop, worst = 0, None
    for i in range(len(steps) - 1):
        curr_name, curr_cnt = steps[i]
        _, next_cnt = steps[i + 1]
        drop = curr_cnt - next_cnt
        if curr_cnt > 0 and drop > max_drop:
            max_drop, worst = drop, curr_name
    return worst


async def _top_property(
    db: AsyncSession,
    event_name: str,
    prop_key: str,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """
    Extract and rank a string property from the analytics events JSON blob.
    Uses PostgreSQL's ``::json`` cast and ``->>`` operator for extraction.
    """
    rows = (await db.execute(
        text(f"""
            SELECT
                properties::json->>:key   AS name,
                COUNT(*)                  AS cnt
            FROM analytics_events
            WHERE event_name = :event
              AND properties IS NOT NULL
              AND properties::json->>:key IS NOT NULL
              AND properties::json->>:key <> ''
            GROUP BY 1
            ORDER BY cnt DESC
            LIMIT {int(limit)}
        """),
        {"event": event_name, "key": prop_key},
    )).all()
    return [{"name": r[0], "count": r[1]} for r in rows]


# ─── Main overview endpoint ───────────────────────────────────────────────────

@router.get("/overview")
async def admin_overview(
    _: None = Depends(_require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:

    # 1 — Total user count
    user_total: int = (
        await db.execute(select(func.count()).select_from(User))
    ).scalar_one()

    # 2 — Event counts per event name
    event_rows = (await db.execute(
        select(AnalyticsEvent.event_name, func.count().label("cnt"))
        .group_by(AnalyticsEvent.event_name)
    )).all()
    event_counts: dict[str, int] = {r.event_name: r.cnt for r in event_rows}

    # 3 — Completion rate (completed assessments / started assessments)
    started   = event_counts.get("assessment_started",   0)
    completed = event_counts.get("assessment_completed", 0)
    completion_rate = round((completed / started * 100), 1) if started else None

    # 4 — Onboarding funnel
    funnel = {step: event_counts.get(step, 0) for step in _FUNNEL}
    most_abandoned = _most_abandoned(funnel)

    # 5 — Most viewed universities
    most_viewed = await _top_property(db, "university_opened", "university_name")

    # 6 — Most shortlisted universities
    most_shortlisted = await _top_property(db, "shortlist_added", "university_name")

    # 7 — Feedback totals by type
    fb_total: int = (
        await db.execute(select(func.count()).select_from(Feedback))
    ).scalar_one()
    fb_type_rows = (await db.execute(
        select(Feedback.feedback_type, func.count().label("cnt"))
        .group_by(Feedback.feedback_type)
    )).all()
    fb_by_type = {r.feedback_type: r.cnt for r in fb_type_rows}

    # 8 — Recent errors (bug-type feedback, no message content if blank)
    bug_rows = (await db.execute(
        select(Feedback.id, Feedback.message, Feedback.current_page, Feedback.created_at)
        .where(Feedback.feedback_type == "bug")
        .order_by(Feedback.created_at.desc())
        .limit(10)
    )).all()
    recent_errors = [
        {
            "id":      r.id,
            "message": (r.message or "")[:200],   # truncate for display
            "page":    r.current_page or "",
            "at":      r.created_at.isoformat(),
        }
        for r in bug_rows
    ]

    # 9 — Assessment insight responses
    insight_rows = (await db.execute(
        select(Feedback.insight_response, func.count().label("cnt"))
        .where(Feedback.feedback_type == "assessment_insight")
        .where(Feedback.insight_response.isnot(None))
        .group_by(Feedback.insight_response)
    )).all()
    insight_responses = {r.insight_response: r.cnt for r in insight_rows}

    # 10 — Average result count per recommendations_viewed event (quality proxy)
    prop_rows = (await db.execute(
        select(AnalyticsEvent.properties)
        .where(AnalyticsEvent.event_name == "recommendations_viewed")
        .where(AnalyticsEvent.properties.isnot(None))
    )).scalars().all()
    result_counts: list[int] = []
    for p in prop_rows:
        try:
            rc = json.loads(p).get("result_count")
            if isinstance(rc, (int, float)):
                result_counts.append(int(rc))
        except Exception:
            pass
    avg_result_count = round(sum(result_counts) / len(result_counts), 1) if result_counts else None

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "users": {
            "total": user_total,
        },
        "assessments": {
            "started":         started,
            "completed":       completed,
            "completion_rate": completion_rate,   # percentage, or null if no data
        },
        "funnel": funnel,
        "most_abandoned_step": most_abandoned,
        "universities": {
            "most_viewed":      most_viewed,
            "most_shortlisted": most_shortlisted,
        },
        "avg_result_count": avg_result_count,
        "feedback": {
            "total":   fb_total,
            "by_type": fb_by_type,
        },
        "recent_errors": recent_errors,
        "insight_responses": insight_responses,
        "event_totals": event_counts,
    }
