"""
Psychometric assessment router — wired to PostgreSQL.
"""
from __future__ import annotations
import json
import uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.student import StudentProfile, PsychometricResult, AdaptabilityResult
from app.services.scoring import score_offpp, score_riasec, score_mpq40

router = APIRouter()
DATA_DIR = Path(__file__).parent.parent / "data"


class AssessmentSubmission(BaseModel):
    student_id: str
    battery: str          # "offpp" | "riasec" | "mpq40"
    responses: dict[str, int]


@router.get("/questions/{battery}")
async def get_questions(battery: str):
    file_map = {
        "offpp":  "offpp_items.json",
        "riasec": "riasec_items.json",
        "mpq40":  "mpq40_items.json",
    }
    filename = file_map.get(battery)
    if not filename:
        raise HTTPException(status_code=404, detail=f"Bilinmeyen envanter: {battery}")
    path = DATA_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=503, detail="Envanter verisi henuz yuklenmedi.")
    with open(path) as f:
        return json.load(f)


@router.post("/submit")
async def submit_assessment(body: AssessmentSubmission, db: AsyncSession = Depends(get_db)):
    # Score the responses
    if body.battery == "offpp":
        scores = score_offpp(body.responses)
    elif body.battery == "riasec":
        scores = score_riasec(body.responses)
    elif body.battery == "mpq40":
        scores = score_mpq40(body.responses)
    else:
        raise HTTPException(status_code=400, detail=f"Bilinmeyen envanter: {body.battery}")

    # Verify student profile exists
    result = await db.execute(select(StudentProfile).where(StudentProfile.id == body.student_id))
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Ogrenci profili bulunamadi.")

    # Persist RIASEC + OFFPP scores
    if body.battery in ("offpp", "riasec"):
        ps_result = await db.execute(
            select(PsychometricResult).where(PsychometricResult.student_profile_id == body.student_id)
        )
        ps = ps_result.scalar_one_or_none()
        if not ps:
            ps = PsychometricResult(id=str(uuid.uuid4()), student_profile_id=body.student_id)
            db.add(ps)

        if body.battery == "riasec":
            ps.realistic = scores.get("R", 50.0)
            ps.investigative = scores.get("I", 50.0)
            ps.artistic = scores.get("A", 50.0)
            ps.social = scores.get("S", 50.0)
            ps.enterprising = scores.get("E", 50.0)
            ps.conventional = scores.get("C", 50.0)
            ps.three_letter_code = scores.get("three_letter_code", "ISA")
        elif body.battery == "offpp":
            ps.openness          = scores.get("OpennessToChange",   50.0)
            ps.conscientiousness = scores.get("RuleConsciousness",  50.0)
            ps.extraversion      = scores.get("SocialBoldness",     50.0)
            ps.agreeableness     = scores.get("Warmth",             50.0)
            # BUG FIX (2026-07-09): previously sourced from "Tension" (Q4, 1 item —
            # measures drivenness/busyness, not emotional stability).
            # Correct source: "EmotionalStability" (C scale, 4 items: C1–C4).
            # Migration note: existing student records scored before this fix will have
            # emotional_stability = Q4 Tension. A one-time re-score is required for
            # any student who completed the OFFPP battery prior to this date.
            ps.emotional_stability = scores.get("EmotionalStability", 50.0)

    # Persist MPQ-40 adaptability scores
    elif body.battery == "mpq40":
        ad_result = await db.execute(
            select(AdaptabilityResult).where(AdaptabilityResult.student_profile_id == body.student_id)
        )
        ad = ad_result.scalar_one_or_none()
        if not ad:
            ad = AdaptabilityResult(id=str(uuid.uuid4()), student_profile_id=body.student_id)
            db.add(ad)
        ad.cultural_empathy = scores.get("cultural_empathy", 50.0)
        ad.social_initiative = scores.get("social_initiative", 50.0)
        ad.open_mindedness = scores.get("open_mindedness", 50.0)
        ad.emotional_stability_mpq = scores.get("emotional_stability", 50.0)
        ad.flexibility = scores.get("flexibility", 50.0)
        ad.transition_safety = scores.get("transition_safety", 50.0)

    await db.commit()
    return {"student_id": body.student_id, "battery": body.battery, "scores": scores}
