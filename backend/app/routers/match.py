"""
University matching router.
POST /match        — runs the full matching algorithm against the program database.
POST /match/culture-map — returns a personalised cultural clash report for one country.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.routers.profile import get_match_vector
from app.schemas.student import StudentVectorInput
from app.schemas.matching import MatchResponse
from app.schemas.prepare import PrepareResponse
from app.services.matching import run_matching
from app.services.culture_map import generate_culture_clash_report
from app.services.prediction_log import log_prediction
from app.services.prepare_builder import build_prepare_response, to_slug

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


@router.get("/prepare/{program_slug}", response_model=PrepareResponse)
async def get_prepare_plan(
    program_slug: str,
    student_id: str,
    db: AsyncSession = Depends(get_db),
) -> PrepareResponse:
    """
    Preparation plan for one shortlisted programme.

    The plan is derived from the student's own profile and the matched
    programme — language gaps, budget shortfall, portfolio needs and so on —
    rather than from a fixture. Programme-level requirements are not yet
    collected, so the generators fall back to country-level inference and
    every section is marked Inferred or Unknown accordingly.

    Matching is re-run rather than cached: the student may have edited their
    profile since the recommendation was produced, and a preparation plan built
    on stale inputs would quietly mislead.
    """
    vector_data = await get_match_vector(student_id, db)
    student = StudentVectorInput(**vector_data)

    response = await run_matching(student)

    target = next(
        (r for r in response.results
         if to_slug(r.university_name, r.program_name) == program_slug),
        None,
    )
    if target is None:
        raise HTTPException(
            status_code=404,
            detail="Bu program mevcut eşleşme sonuçlarında bulunamadı.",
        )

    return build_prepare_response(student, target, program_slug)


class CultureMapRequest(BaseModel):
    country: str
    # Deprecated — the culture map no longer varies by student (see
    # culture_map.generate_culture_clash_report). These fields are retained only
    # so that requests from the current frontend still validate; they are ignored.
    # Remove them together with the frontend fields in the cleanup pass.
    emotional_stability_mpq: float = 50.0
    social_initiative: float = 50.0
    conscientiousness: float = 50.0
    cultural_empathy: float = 50.0


@router.post("/culture-map")
def get_culture_map(body: CultureMapRequest) -> dict:
    """
    Returns a CultureClashReport for one destination country.
    Called by the report page for each unique matched country. All text is Turkish.

    Note: the report describes the destination, not the student. It is identical
    for every student viewing the same country.
    """
    report = generate_culture_clash_report(country=body.country)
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
