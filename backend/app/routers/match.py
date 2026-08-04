"""
University matching router.
POST /match        — runs the full matching algorithm against the program database.
POST /match/culture-map — returns a personalised cultural clash report for one country.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.student import StudentVectorInput
from app.schemas.matching import MatchResponse
from app.services.matching import run_matching
from app.services.culture_map import generate_culture_clash_report
from app.services.prediction_log import log_prediction

router = APIRouter()


@router.post("/", response_model=MatchResponse)
async def calculate_matches(
    student: StudentVectorInput,
    db: AsyncSession = Depends(get_db),
) -> MatchResponse:
    """
    Accepts a fully-scored student vector and returns ranked university matches.

    The response always includes `hitl_review_available: true` per GDPR Art. 22 —
    the student/family may request human review of any automated recommendation.

    Every run is written to the prediction log so that later outcomes (applied,
    admitted, enrolled) can be joined back to what was actually recommended.
    Logging is best-effort and never blocks the response.
    """
    response = await run_matching(student)
    await log_prediction(db, student, response)
    return response


class CultureMapRequest(BaseModel):
    country: str
    emotional_stability_mpq: float = 50.0   # MPQ-40 ES (cross-cultural adaptability)
    social_initiative: float = 50.0
    conscientiousness: float = 50.0
    cultural_empathy: float = 50.0


@router.post("/culture-map")
def get_culture_map(body: CultureMapRequest) -> dict:
    """
    Returns a personalised CultureClashReport for a student × destination pair.
    Called by the report page for each unique matched country.
    All text is in Turkish.
    emotional_stability_mpq = MPQ-40 cross-cultural ES dimension (not OFFPP Big Five).
    """
    report = generate_culture_clash_report(
        country=body.country,
        emotional_stability=body.emotional_stability_mpq,
        social_initiative=body.social_initiative,
        conscientiousness=body.conscientiousness,
        cultural_empathy=body.cultural_empathy,
    )
    return {
        "country": report.country,
        "communication_title": report.communication_title,
        "communication_reality": report.communication_reality,
        "communication_risk": report.communication_risk,
        "communication_prescription": report.communication_prescription,
        "persuasion_reality": report.persuasion_reality,
        "persuasion_prescription": report.persuasion_prescription,
        "disagreeing_title": report.disagreeing_title,
        "disagreeing_reality": report.disagreeing_reality,
        "disagreeing_risk": report.disagreeing_risk,
        "disagreeing_prescription": report.disagreeing_prescription,
        "scheduling_title": report.scheduling_title,
        "scheduling_reality": report.scheduling_reality,
        "scheduling_prescription": report.scheduling_prescription,
        "overall_risk_level": report.overall_risk_level,
        "overall_risk_tr": report.overall_risk_tr,
    }
