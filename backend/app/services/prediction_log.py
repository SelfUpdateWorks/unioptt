"""
Prediction log — persists every recommendation set the engine produces.

Why this exists
---------------
Until now the matching engine computed a full ranked recommendation set,
returned it over HTTP, and forgot it. That made product learning impossible:
when a student later applies, enrols, or drops out, there is nothing to join
that outcome back to — no record of what was recommended, what the scores
were, or which version of the engine produced them.

This module closes that loop. Every match run is written to CounselingSession,
which already existed in the schema but was never populated.

Design notes
------------
* Everything is stored inside the existing `match_report` JSON column, so no
  database migration is required. New keys can be added over time without
  schema changes.
* `engine_version` is stamped on every record. Scores from different engine
  versions must never be compared as if they were equivalent, and without a
  version stamp that mistake is invisible.
* An input snapshot is stored alongside the results. Reconstructing "what did
  the engine know at the time" from the student's *current* profile is
  impossible once they edit it — the snapshot is the only faithful record.
* Persistence failures must never break a match request. A student getting
  recommendations matters more than a log write succeeding, so all errors are
  swallowed and logged rather than raised.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.student import CounselingSession, StudentProfile
from app.schemas.matching import MatchResponse
from app.schemas.student import StudentVectorInput

logger = logging.getLogger(__name__)

# Bump whenever scoring logic, weights, or stage definitions change.
# Any comparison of scores across differing versions is invalid.
ENGINE_VERSION = "2026.08.1"

# Storing all 94 results per run is wasteful; the tail is never acted on.
# The top slice covers everything a student realistically engages with.
MAX_LOGGED_RESULTS = 25


def _input_snapshot(student: StudentVectorInput) -> dict:
    """
    Capture the inputs that materially drove this match.

    Deliberately excludes free-text and contact details — this is a record of
    decision inputs, not a copy of the student's profile.
    """
    return {
        "curriculum_type":        student.curriculum_type,
        "gpa_unweighted":         student.gpa_unweighted,
        "diploma_score":          student.diploma_score,
        "max_annual_budget_usd":  student.max_annual_budget_usd,
        "scholarship_need_level": student.scholarship_need_level,
        "primary_citizenship":    student.primary_citizenship,
        "dual_citizenship":       student.dual_citizenship,
        "high_school_tier":       student.high_school_tier,
        "academic_rigor_tolerance": student.academic_rigor_tolerance,
        "languages": [
            {"code": l.language_code, "cefr": l.cefr_level} for l in student.languages
        ],
        "riasec": {
            "R": student.realistic,    "I": student.investigative,
            "A": student.artistic,     "S": student.social,
            "E": student.enterprising, "C": student.conventional,
        },
        "offpp": {
            "openness":            student.openness,
            "conscientiousness":   student.conscientiousness,
            "extraversion":        student.extraversion,
            "agreeableness":       student.agreeableness,
            "emotional_stability": student.emotional_stability,
        },
        "mpq": {
            "cultural_empathy":        student.cultural_empathy,
            "social_initiative":       student.social_initiative,
            "open_mindedness":         student.open_mindedness,
            "emotional_stability_mpq": student.emotional_stability_mpq,
            "flexibility":             student.flexibility,
            "transition_safety":       student.transition_safety,
        },
        "assessments_completed": {
            "riasec": bool(getattr(student, "riasec_completed", False)),
            "offpp":  bool(getattr(student, "offpp_completed",  False)),
            "mpq":    bool(getattr(student, "mpq_completed",    False)),
        },
        "has_subject_grades":     bool(student.subject_grades),
        "has_standardized_tests": bool(student.standardized_tests),
        "has_motivations":        bool(student.motivations),
        "has_future_vision":      bool(student.future_vision),
        "has_lifestyle":          bool(student.lifestyle),
    }


def _result_snapshot(response: MatchResponse) -> list[dict]:
    """Rank-ordered record of what was recommended, with the scores behind it."""
    return [
        {
            "rank":            idx,
            "university":      r.university_name,
            "program":         r.program_name,
            "country":         r.country,
            "match_score":     r.match_score,
            "stage_scores":    r.stage_scores,
            "confidence":      r.confidence,
            "total_annual_cost_usd": r.total_annual_cost_usd,
            "net_tuition_usd":       r.net_tuition_usd,
            "application_status":    r.application_status,
        }
        for idx, r in enumerate(response.results[:MAX_LOGGED_RESULTS], start=1)
    ]


async def log_prediction(
    db: AsyncSession,
    student: StudentVectorInput,
    response: MatchResponse,
) -> str | None:
    """
    Persist one recommendation set.

    Returns the CounselingSession id, or None when the run was not logged
    (anonymous request, unknown student, or a write failure). Never raises —
    a logging problem must not cost a student their results.
    """
    student_id = student.student_id
    if not student_id:
        return None  # anonymous / preview run — nothing to attach it to

    try:
        exists = await db.execute(
            select(StudentProfile.id).where(StudentProfile.id == student_id)
        )
        if exists.scalar_one_or_none() is None:
            return None  # FK would fail; skip quietly

        session_id = str(uuid.uuid4())
        db.add(
            CounselingSession(
                id=session_id,
                student_profile_id=student_id,
                match_report={
                    "engine_version": ENGINE_VERSION,
                    "generated_at":   datetime.now(timezone.utc).isoformat(),
                    "inputs":         _input_snapshot(student),
                    "results":        _result_snapshot(response),
                    "totals": {
                        "evaluated":  response.total_programs_evaluated,
                        "eligible":   response.eligible_count,
                        "ineligible": response.ineligible_count,
                        "returned":   len(response.results),
                    },
                },
                hitl_requested=False,
            )
        )
        await db.commit()
        return session_id

    except Exception:
        logger.exception("Prediction log failed for student %s", student_id)
        try:
            await db.rollback()
        except Exception:
            pass
        return None
