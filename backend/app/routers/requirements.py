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

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from app.config import get_settings
from app.services import requirements_store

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
async def ingest(body: IngestRequest, x_admin_key: str = Header(default="")) -> dict:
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

    result = requirements_store.save(body.program_slug, body.report)
    return {
        "program_slug": body.program_slug,
        "sections":     result["sections"],
        "stored_as":    result["stored"],
    }


@router.get("/verified")
async def verified(x_admin_key: str = Header(default="")) -> dict:
    """Which programmes have a stored record. The catalogue's own progress bar."""
    _require_admin(x_admin_key)
    slugs = requirements_store.list_verified()
    return {"count": len(slugs), "program_slugs": slugs}


@router.get("/{program_slug}")
async def get_requirements(program_slug: str, x_admin_key: str = Header(default="")) -> dict:
    """Read back one adapted record, for checking what the engine will see."""
    _require_admin(x_admin_key)
    data = requirements_store.load(program_slug)
    if data is None:
        raise HTTPException(
            status_code=404,
            detail="No verified requirements for this programme yet.",
        )
    return {"program_slug": program_slug, "requirements": data}
