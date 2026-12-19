"""
requirements.py — the ingest endpoint for verified programme requirements.

This is the socket the research agent plugs into. The n8n operator flow calls
the agent, and on success posts the resulting Programme Due Diligence Report
here. The Prepare page then serves that programme from checked facts with a
source URL and a date, instead of from country-level inference.

WHO MAY CALL IT
Operators only, with the X-Admin-Key header. This writes the data every
student's preparation plan is then built from, so it is not a public endpoint
and never will be. It is the same guard the founder dashboard uses.

WHAT IT DOES NOT DO
It does not judge the report. Whether a fact is Verified or Needs Review was
decided by four deterministic checks inside the agent, against the page the
quote came from. Re-deciding that here — on a record stripped of the page it
was read from — would be guessing with extra steps.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.services import requirements_store, research_queue

router = APIRouter()


def _require_admin(x_admin_key: str = Header(default="")) -> None:
    secret = get_settings().admin_secret
    if not secret or x_admin_key != secret:
        raise HTTPException(status_code=403, detail="Forbidden")


class IngestRequest(BaseModel):
    """One Programme Due Diligence Report, exactly as the agent wrote it."""

    program_slug: str = Field(
        ...,
        description="The slug the Prepare page uses, e.g. "
                    "'technical-university-of-munich-tum-computer-science-informatik'.",
    )
    report: dict[str, Any] = Field(
        ...,
        description="The agent's .json report, whole. Its `requirements` block "
                    "is adapted for the preparation engine; the rest is stored "
                    "as evidence.",
    )


@router.post("/ingest")
async def ingest(
    body: IngestRequest,
    x_admin_key: str = Header(default=""),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Store a verified report against a programme slug.

    Returns a per-status count rather than a bare OK, so the operator sees at a
    glance how much of the programme actually got verified. A report where
    every section reads Needs Review is accepted and stored — that is a real
    result about a university's pages, not a failure — but the count makes it
    visible instead of letting it pass as success.
    """
    _require_admin(x_admin_key)

    if not body.report.get("requirements"):
        raise HTTPException(
            status_code=422,
            detail="The report carries no `requirements` block — nothing to store.",
        )

    result = await requirements_store.save(db, body.program_slug, body.report)
    await research_queue.mark_done(db, body.program_slug)
    await db.commit()
    return {
        "program_slug": body.program_slug,
        "sections":     result["sections"],
        "stored_as":    result["stored"],
    }


# ── the queue the n8n flow works through ─────────────────────────────────────

@router.get("/queue/next")
async def queue_next(x_admin_key: str = Header(default=""), db: AsyncSession = Depends(get_db)) -> dict:
    """Claim the next programme to research.

    Returns `{"empty": true}` when nothing is waiting, so the flow can stop
    with an IF node instead of treating an empty queue as an error. Otherwise
    `programme` is exactly what the agent's POST /research takes.
    """
    _require_admin(x_admin_key)
    row = await research_queue.claim_next(db)
    await db.commit()
    if row is None:
        return {"empty": True}
    return {
        "empty":         False,
        "program_slug":  row.program_slug,
        "programme":     row.agent_programme,
        "attempt":       row.attempts,
        "request_count": row.request_count,
    }


class FailRequest(BaseModel):
    error: str = Field("", description="What went wrong, for the operator.")


@router.post("/queue/{program_slug}/fail")
async def queue_fail(
    program_slug: str,
    body: FailRequest,
    x_admin_key: str = Header(default=""),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Report a failed run. Retried after 30 minutes, at most 3 attempts in all."""
    _require_admin(x_admin_key)
    row = await research_queue.mark_failed(db, program_slug, body.error)
    if row is None:
        raise HTTPException(status_code=404, detail="No research request for this programme.")
    await db.commit()
    return {"program_slug": program_slug, "status": row.status, "attempts": row.attempts}


@router.get("/queue")
async def queue_list(x_admin_key: str = Header(default=""), db: AsyncSession = Depends(get_db)) -> dict:
    """Everything in the queue, for the operator."""
    _require_admin(x_admin_key)
    from sqlalchemy import select
    from app.models.research import ResearchRequest
    rows = (await db.execute(
        select(ResearchRequest).order_by(ResearchRequest.requested_at.desc())
    )).scalars().all()
    return {"items": [{
        "program_slug": r.program_slug, "university": r.university_name,
        "programme": r.program_name, "country": r.country, "status": r.status,
        "error": r.error, "attempts": r.attempts, "request_count": r.request_count,
        "requested_at": r.requested_at.isoformat() if r.requested_at else None,
    } for r in rows]}


@router.get("/status")
async def status(
    slugs: str = Query("", description="Comma-separated programme slugs, at most 20."),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Verification status per programme, for the badge on shortlist cards.

    Public: it says only whether a university's programme has been checked,
    nothing about any student.
    """
    return await research_queue.statuses(db, slugs.split(","))


@router.get("/verified")
async def verified(x_admin_key: str = Header(default=""), db: AsyncSession = Depends(get_db)) -> dict:
    """Which programmes have a stored record. The catalogue's own progress bar."""
    _require_admin(x_admin_key)
    slugs = await requirements_store.list_verified(db)
    return {"count": len(slugs), "program_slugs": slugs}


@router.get("/{program_slug}")
async def get_requirements(
    program_slug: str, x_admin_key: str = Header(default=""), db: AsyncSession = Depends(get_db)
) -> dict:
    """Read back one adapted record, for checking what the engine will see."""
    _require_admin(x_admin_key)
    data = await requirements_store.load(db, program_slug)
    if data is None:
        raise HTTPException(
            status_code=404,
            detail="No verified requirements for this programme yet.",
        )
    return {"program_slug": program_slug, "requirements": data}
