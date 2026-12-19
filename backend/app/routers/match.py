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
from app.services.matching import (
    run_matching, neutralise, has_assessment, score_band, FIT_LIST_MIN_EFFECT,
)
from app.services.culture_map import generate_culture_clash_report
from app.services.prediction_log import log_prediction
from app.services.prepare_builder import build_prepare_response, to_slug
from app.services import requirements_store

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
    # Defence in depth. /profile/{id}/match-vector already refuses to assemble
    # a vector from an incomplete profile, but this endpoint accepts a vector
    # from any caller, so it checks the same three things for itself. An empty
    # profile produced a full ranked report before this existed.
    missing = [
        name for name, empty in (
            ("curriculum_type", not student.curriculum_type),
            ("max_annual_budget_usd", not student.max_annual_budget_usd),
            ("languages", not student.languages),
        ) if empty
    ]
    if missing:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "profile_incomplete",
                "missing": missing,
                "message": "Eşleştirme için önce profilini tamamlamalısın.",
            },
        )

    response = await run_matching(student)
    await _attach_assessment_effect(student, response)
    await log_prediction(db, student, response)
    return response


async def _attach_assessment_effect(
    student: StudentVectorInput,
    response: MatchResponse,
) -> None:
    """Measure what the assessment did, by scoring the same student without it.

    The engine returns one blended score, so the assessment's share cannot be
    read out of a single run. Running twice gives it exactly: the second run
    is the ranking the student would see having taken no battery, which is a
    real state of the product rather than a hypothetical.

    The second run costs nothing worth counting — the engine is deterministic
    and makes no model call — and it buys the one thing the interface needs to
    separate "programmes you can get into and afford" from "programmes that
    suit you".
    """
    response.score_band = score_band([r.match_score for r in response.results])

    if not has_assessment(student):
        response.fit_list_available = False
        return

    baseline = await run_matching(neutralise(student))
    base_rank = {(r.university_name, r.program_name): i
                 for i, r in enumerate(baseline.results, 1)}
    base_score = {(r.university_name, r.program_name): r.match_score
                  for r in baseline.results}

    # The band is measured on the baseline: how much room the ranking has
    # before the assessment touches it.
    response.score_band = score_band([r.match_score for r in baseline.results])

    for i, r in enumerate(response.results, 1):
        key = (r.university_name, r.program_name)
        if key in base_rank:
            r.assessment_climb = base_rank[key] - i
            r.assessment_delta = round(r.match_score - base_score[key], 2)

    # Gate on what the assessment did, not on how flat the baseline was.
    # The spread between the programme it helped most and the one it helped
    # least is the thing that decides whether a second list says anything.
    deltas = [r.assessment_delta for r in response.results
              if r.assessment_delta is not None]
    effect = (max(deltas) - min(deltas)) if deltas else 0.0

    if effect < FIT_LIST_MIN_EFFECT:
        response.fit_list_available = False
        response.fit_list_suppressed_reason = (
            "Envanterin bu listedeki programları birbirinden ayırmadı — "
            "hepsini neredeyse aynı ölçüde etkiledi, bu yüzden ayrı bir "
            "uyum sıralaması göstermiyoruz."
        )
    else:
        response.fit_list_available = True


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

    # Serve checked facts when the research agent has been run on this
    # programme, and country-level inference when it has not. `load` returns
    # None for anything unverified, which is what build_prepare_response has
    # always expected — so an unverified programme behaves exactly as before.
    stored = await requirements_store.load(db, program_slug)

    return build_prepare_response(student, target, program_slug, requirements=stored)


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
