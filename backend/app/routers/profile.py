"""
Student profile router — fully wired to PostgreSQL.
"""
from __future__ import annotations
import uuid
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.student import StudentProfile, StudentLanguage, StudentTalent
from app.models.psychometrics import PsychometricResult, AdaptabilityResult
from app.schemas.student import StudentVectorInput

router = APIRouter()


@router.get("/{student_id}/match-vector")
async def get_match_vector(student_id: str, db: AsyncSession = Depends(get_db)):
    """
    Assembles the complete StudentVectorInput from all three tables:
    StudentProfile + PsychometricResult + AdaptabilityResult.
    Used by the results page to run matching with real data.
    """
    result = await db.execute(
        select(StudentProfile)
        .where(StudentProfile.id == student_id)
        .options(
            selectinload(StudentProfile.languages),
            selectinload(StudentProfile.talents),
            selectinload(StudentProfile.psychometrics),
            selectinload(StudentProfile.adaptability),
        )
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profil bulunamadi.")

    # ── Minimum viable profile ────────────────────────────────────────────────
    # Matching needs something to match on. Without these three fields the
    # engine has no eligibility gate, no budget and no language test to apply,
    # so every programme passes and the ranking is sorted noise — which is what
    # an empty account produced: 394 programmes "analysed", every card marked
    # Çok Düşük confidence, and a report that looked authoritative and meant
    # nothing.
    #
    # Worse, curriculum_type used to default to "ANADOLU_LISESI" here. That is
    # not a safe fallback: it invents a fact about the student, and that fact
    # drives the diploma recognition rules. A product whose claim is that every
    # statement carries its source cannot start by assuming which school
    # someone attended.
    #
    # The assessment is deliberately NOT required. The engine scores a missing
    # battery as neutral by design and that path is tested; a missing profile
    # has no such fallback because there is nothing to fall back to.
    missing: list[str] = []
    if not profile.curriculum_type:
        missing.append("curriculum_type")
    if not profile.max_annual_budget_usd:
        missing.append("max_annual_budget_usd")
    if not profile.languages:
        missing.append("languages")

    if missing:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "profile_incomplete",
                "missing": missing,
                "message": "Eşleştirme için önce profilini tamamlamalısın.",
            },
        )

    ps = profile.psychometrics
    ad = profile.adaptability

    return {
        "student_id": profile.id,
        "city_of_residence": profile.city_of_residence or "",
        "birth_year": profile.birth_year,
        "primary_citizenship": profile.primary_citizenship or "TR",
        "dual_citizenship": profile.dual_citizenship,
        "has_blue_card": profile.has_blue_card,
        "high_school_name": getattr(profile, "high_school_name", None),
        # Guaranteed non-empty by the completeness check above. No fallback
        # here on purpose: an invented curriculum would feed the recognition
        # rules as though it were a known fact.
        "curriculum_type": profile.curriculum_type,
        "gpa_unweighted": profile.gpa_unweighted or 0.0,
        "diploma_score": profile.diploma_score,
        "yks_numerical_score": profile.yks_numerical_score,
        "yks_equal_weight": profile.yks_equal_weight,
        "max_annual_budget_usd": profile.max_annual_budget_usd or 0.0,
        "scholarship_need_level": getattr(profile, "scholarship_need_level", "NOT_NECESSARY"),
        "prior_applications": getattr(profile, "prior_applications", []) or [],
        "secondary_interests": getattr(profile, "secondary_interests", []) or [],
        "motivations": getattr(profile, "motivations", None),
        "lifestyle": getattr(profile, "lifestyle", None),
        "future_vision": getattr(profile, "future_vision", None),
        "subject_grades": getattr(profile, "subject_grades", None),
        "high_school_track": getattr(profile, "high_school_track", None),
        "standardized_tests": getattr(profile, "standardized_tests", None),
        "academic_rigor_tolerance": getattr(profile, "academic_rigor_tolerance", "MEDIUM"),
        "languages": [
            {
                "language_code": l.language_code,
                "cefr_level": l.cefr_level,
                "test_name": l.test_name,
                "test_score": l.test_score,
            }
            for l in profile.languages
        ],
        "talents": [
            {
                "category": t.category,
                "title": t.title,
                "branch": t.branch_or_modality,
                "level": t.competency_level,
                "description": t.description,
                "in_game_rank": t.in_game_rank,
                "primary_role": t.primary_role,
                "portfolio_url": t.portfolio_url,
            }
            for t in profile.talents
        ],
        # ── Battery 1: RIASEC (defaults to 50.0 if assessment not yet done) ────
        "realistic":     ps.realistic     if ps else 50.0,
        "investigative": ps.investigative if ps else 50.0,
        "artistic":      ps.artistic      if ps else 50.0,
        "social":        ps.social        if ps else 50.0,
        "enterprising":  ps.enterprising  if ps else 50.0,
        "conventional":  ps.conventional  if ps else 50.0,
        # ── Battery 2: OFFPP-37 (all five dimensions) ────────────────────────
        "openness":              ps.openness              if ps else 50.0,
        "conscientiousness":     ps.conscientiousness     if ps else 50.0,
        "extraversion":          ps.extraversion          if ps else 50.0,
        "agreeableness":         ps.agreeableness         if ps else 50.0,
        "emotional_stability":   ps.emotional_stability   if ps else 50.0,
        "flexibility":           ad.flexibility           if ad else 50.0,
        # ── Battery 3: MPQ-40 ─────────────────────────────────────────────────
        "cultural_empathy":       ad.cultural_empathy       if ad else 50.0,
        "social_initiative":      ad.social_initiative      if ad else 50.0,
        "open_mindedness":        ad.open_mindedness        if ad else 50.0,
        "emotional_stability_mpq": ad.emotional_stability_mpq if ad else 50.0,
        "transition_safety":      ad.transition_safety      if ad else 50.0,
        # ── Battery 4: UCAF (placeholder — 50.0 until battery is authored) ────
        "verbal_logic_score":              ps.verbal_logic_score              if ps else 50.0,
        "quantitative_reasoning_score":    ps.quantitative_reasoning_score    if ps else 50.0,
        # ── High school tier (UK approved-schools) ─────────────────────────────
        "high_school_tier": getattr(profile, "high_school_tier", "STANDARD"),
        # ── Assessment completion flags ──────────────────────────────────────
        # Heuristic: battery row exists AND at least one score deviates from the 50.0 sentinel.
        # This prevents all-50 placeholder rows from being treated as real assessments.
        # A true DB-backed status field is deferred to Sprint 2+.
        "riasec_completed": bool(
            ps and any(v != 50.0 for v in [
                ps.realistic, ps.investigative, ps.artistic,
                ps.social, ps.enterprising, ps.conventional,
            ])
        ),
        "offpp_completed": bool(
            ps and any(v != 50.0 for v in [
                ps.openness, ps.conscientiousness, ps.extraversion,
                ps.agreeableness, ps.emotional_stability,
            ])
        ),
        "mpq_completed": bool(
            ad and any(v != 50.0 for v in [
                ad.cultural_empathy, ad.social_initiative, ad.open_mindedness,
                ad.emotional_stability_mpq, ad.flexibility, ad.transition_safety,
            ])
        ),
        "ucaf_completed": False,  # UCAF battery not yet authored — always False
    }


@router.get("/{student_id}")
async def get_profile(student_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(StudentProfile)
        .where(StudentProfile.id == student_id)
        .options(selectinload(StudentProfile.languages), selectinload(StudentProfile.talents))
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profil bulunamadi.")
    return profile


@router.put("/{student_id}")
async def update_profile(student_id: str, body: StudentVectorInput, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(StudentProfile).where(StudentProfile.id == student_id))
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profil bulunamadi.")

    # Update scalar fields
    profile.city_of_residence = body.city_of_residence
    profile.birth_year = body.birth_year
    profile.primary_citizenship = body.primary_citizenship
    profile.dual_citizenship = body.dual_citizenship
    profile.has_blue_card = body.has_blue_card
    profile.curriculum_type = body.curriculum_type
    profile.gpa_unweighted = body.gpa_unweighted
    profile.diploma_score = body.diploma_score
    profile.yks_numerical_score = body.yks_numerical_score
    profile.yks_equal_weight = body.yks_equal_weight
    profile.max_annual_budget_usd = body.max_annual_budget_usd
    profile.scholarship_need_level = body.scholarship_need_level
    if hasattr(profile, "prior_applications"):
        profile.prior_applications = body.prior_applications or []
    if hasattr(profile, "secondary_interests"):
        profile.secondary_interests = body.secondary_interests or []
    if hasattr(profile, "motivations"):
        profile.motivations = body.motivations
    if hasattr(profile, "lifestyle"):
        profile.lifestyle = body.lifestyle
    if hasattr(profile, "future_vision"):
        profile.future_vision = body.future_vision
    if hasattr(profile, "subject_grades"):
        profile.subject_grades = body.subject_grades
    if hasattr(profile, "high_school_track"):
        profile.high_school_track = body.high_school_track or None
    if hasattr(profile, "standardized_tests"):
        profile.standardized_tests = body.standardized_tests
    if hasattr(profile, "academic_rigor_tolerance"):
        profile.academic_rigor_tolerance = body.academic_rigor_tolerance or "MEDIUM"
    if hasattr(profile, "high_school_name"):
        profile.high_school_name = body.high_school_name
    if hasattr(profile, "high_school_tier"):
        profile.high_school_tier = body.high_school_tier or "STANDARD"

    # Replace languages
    await db.execute(
        StudentLanguage.__table__.delete().where(StudentLanguage.student_profile_id == student_id)
    )
    for lang in body.languages:
        db.add(StudentLanguage(
            id=str(uuid.uuid4()),
            student_profile_id=student_id,
            language_code=lang.language_code,
            cefr_level=lang.cefr_level,
            test_name=lang.test_name,
            test_score=lang.test_score,
        ))

    # Replace talents
    await db.execute(
        StudentTalent.__table__.delete().where(StudentTalent.student_profile_id == student_id)
    )
    for talent in body.talents:
        db.add(StudentTalent(
            id=str(uuid.uuid4()),
            student_profile_id=student_id,
            category=talent.category,
            title=talent.title,
            description=talent.description,
            branch_or_modality=talent.branch,
            competency_level=talent.level,
            portfolio_url=talent.portfolio_url,
            in_game_rank=talent.in_game_rank,
            primary_role=talent.primary_role,
        ))

    await db.commit()
    return {"status": "updated", "student_id": student_id}
