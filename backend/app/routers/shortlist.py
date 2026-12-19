"""
Shortlist router — server-side persistence of the student's own selection.

Endpoints are intentionally simple and idempotent so the client can treat the
server as the source of truth and sync without conflict resolution:

  GET    /shortlist/{student_id}              → current shortlist
  PUT    /shortlist/{student_id}/{slug}       → add or update (upsert)
  DELETE /shortlist/{student_id}/{slug}       → remove
  POST   /shortlist/{student_id}/sync         → migrate a local list in one call
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.shortlist import ShortlistItem
from app.models.student import StudentProfile
from app.services import research_queue

router = APIRouter()

MAX_ENTRIES = 5  # mirrors the frontend cap


class ShortlistItemIn(BaseModel):
    program_slug:    str
    university_name: str
    program_name:    str
    country:         str | None = None
    status:          str        = Field(default="exploring")
    match_score_at_add: float | None = None


class ShortlistItemOut(ShortlistItemIn):
    added_at: str | None = None


async def _assert_student(db: AsyncSession, student_id: str) -> None:
    found = await db.execute(
        select(StudentProfile.id).where(StudentProfile.id == student_id)
    )
    if found.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Profil bulunamadı.")


async def _queue_research(db: AsyncSession, slug: str, item: ShortlistItemIn) -> None:
    """Ask for the research agent to check a newly shortlisted programme.

    A queue problem must never stop a student from saving their list, so any
    error here is swallowed inside a savepoint.
    """
    try:
        async with db.begin_nested():
            await research_queue.enqueue(
                db, slug, item.university_name, item.program_name, item.country
            )
    except Exception:  # noqa: BLE001
        pass


def _to_out(row: ShortlistItem) -> ShortlistItemOut:
    return ShortlistItemOut(
        program_slug=row.program_slug,
        university_name=row.university_name,
        program_name=row.program_name,
        country=row.country,
        status=row.status,
        match_score_at_add=row.match_score_at_add,
        added_at=row.added_at.isoformat() if row.added_at else None,
    )


@router.get("/{student_id}", response_model=list[ShortlistItemOut])
async def get_shortlist(student_id: str, db: AsyncSession = Depends(get_db)):
    rows = await db.execute(
        select(ShortlistItem)
        .where(ShortlistItem.student_profile_id == student_id)
        .order_by(ShortlistItem.added_at)
    )
    return [_to_out(r) for r in rows.scalars().all()]


@router.put("/{student_id}/{program_slug}", response_model=ShortlistItemOut)
async def upsert_item(
    student_id: str,
    program_slug: str,
    body: ShortlistItemIn,
    db: AsyncSession = Depends(get_db),
):
    """Add a programme, or update its status if already present."""
    await _assert_student(db, student_id)

    existing = await db.execute(
        select(ShortlistItem).where(
            ShortlistItem.student_profile_id == student_id,
            ShortlistItem.program_slug == program_slug,
        )
    )
    row = existing.scalar_one_or_none()

    if row is None:
        count = await db.execute(
            select(ShortlistItem).where(ShortlistItem.student_profile_id == student_id)
        )
        if len(count.scalars().all()) >= MAX_ENTRIES:
            raise HTTPException(
                status_code=409,
                detail=f"Kısa liste en fazla {MAX_ENTRIES} program içerebilir.",
            )
        row = ShortlistItem(
            id=str(uuid.uuid4()),
            student_profile_id=student_id,
            program_slug=program_slug,
            university_name=body.university_name,
            program_name=body.program_name,
            country=body.country,
            status=body.status,
            match_score_at_add=body.match_score_at_add,
        )
        db.add(row)
        await _queue_research(db, program_slug, body)
    else:
        # Only status is mutable; identity and the score-at-add are historical.
        row.status = body.status

    await db.commit()
    await db.refresh(row)
    return _to_out(row)


@router.delete("/{student_id}/{program_slug}")
async def remove_item(
    student_id: str, program_slug: str, db: AsyncSession = Depends(get_db)
):
    await db.execute(
        delete(ShortlistItem).where(
            ShortlistItem.student_profile_id == student_id,
            ShortlistItem.program_slug == program_slug,
        )
    )
    await db.commit()
    return {"status": "removed", "program_slug": program_slug}


@router.post("/{student_id}/sync", response_model=list[ShortlistItemOut])
async def sync_shortlist(
    student_id: str,
    items: list[ShortlistItemIn],
    db: AsyncSession = Depends(get_db),
):
    """
    One-shot migration of a browser-held shortlist.

    Used once per device when a student who built a list before this feature
    existed returns. Server entries win on conflict — the server is the source
    of truth, and a stale local copy must never overwrite it.
    """
    await _assert_student(db, student_id)

    existing = await db.execute(
        select(ShortlistItem).where(ShortlistItem.student_profile_id == student_id)
    )
    known = {r.program_slug for r in existing.scalars().all()}

    room = MAX_ENTRIES - len(known)
    for item in items:
        if room <= 0:
            break
        if item.program_slug in known:
            continue
        db.add(
            ShortlistItem(
                id=str(uuid.uuid4()),
                student_profile_id=student_id,
                program_slug=item.program_slug,
                university_name=item.university_name,
                program_name=item.program_name,
                country=item.country,
                status=item.status,
                match_score_at_add=item.match_score_at_add,
            )
        )
        await _queue_research(db, item.program_slug, item)
        known.add(item.program_slug)
        room -= 1

    await db.commit()

    rows = await db.execute(
        select(ShortlistItem)
        .where(ShortlistItem.student_profile_id == student_id)
        .order_by(ShortlistItem.added_at)
    )
    return [_to_out(r) for r in rows.scalars().all()]
