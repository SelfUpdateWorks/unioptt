"""
Pydantic schemas for the university matching output.

Sprint D additions (Explanation Layer & Decision Transparency):
  ProgramMatchResult:
    stage_scores        — S1/S3/S4/S5 raw values; single source for comparison tables,
                          Decision Lab, and Opportunity Simulation.
    comparison_vs_top   — Deterministic sentence explaining why this result isn't #1.
                          Empty string on the top-ranked result.
    portfolio_action    — One strategic primary action (language/academic/financial/…).
    confidence_label    — Human-readable tier derived from confidence score.
    confidence_reasons  — Missing-evidence bullets; single source of truth for all UX
                          components (cards, Decision Lab, PDF, comparison view).
  MatchResponse:
    no_matches_rationale — Populated when zero eligible programmes exist; never empty
                           when the student needs guidance.
"""
from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field


class ProgramMatchResult(BaseModel):
    university_name: str
    program_name: str
    country: str
    city: str
    match_score: float                      # 0–100 composite score
    language_of_instruction: str
    # True when the student's school diploma waives the instruction-language
    # test (e.g. a LabelFrancÉducation school for French), whatever level they typed.
    language_exempt_by_school: bool = False
    gross_tuition_usd: float
    net_tuition_usd: float                  # After scholarships / waivers
    monthly_living_cost_usd: float          # From Numbeo API
    total_annual_cost_usd: float            # net_tuition + (living * 12)
    is_dual_degree: bool
    pathway_type: str                       # "Direct Entry" | "Dual Diploma" | "Foundation Year"
    scholarships_awarded: list[str]
    match_rationale: str                    # Human-readable explanation
    remediation_steps: list[str]            # Actionable gaps for the student
    application_status: str = "NONE"        # "NONE" | "ACCEPTED" | "PENDING" | "REJECTED"
    requires_portfolio: bool = False         # True for architecture / design / fine arts
    confidence: float = 0.5                 # 0.0–1.0 — Sprint C; proportion of profile signals present

    # ── Sprint D: Explanation Layer ───────────────────────────────────────────
    stage_scores: dict[str, float] = Field(default_factory=dict)
    # Keys: "S1", "S3", "S4", "S5" — raw values used by comparison engine,
    # Decision Lab, and Opportunity Simulation.  Never recalculated downstream.

    comparison_vs_top: str = ""
    # Deterministic sentence explaining the dominant scoring gap vs #1.
    # Empty string when this IS the top-ranked result or gap ≤ 0.05.

    portfolio_action: dict[str, Any] = Field(default_factory=dict)
    # Strategic primary action for this programme.
    # Keys: action, category, priority, difficulty, estimated_duration,
    #       expected_impact, affected_dimensions.

    confidence_label: str = ""
    # Human-readable tier: "Çok Yüksek" | "Yüksek" | "Orta" | "Düşük" | "Çok Düşük"

    confidence_reasons: list[str] = Field(default_factory=list)
    # Missing-evidence bullets that explain why confidence is at its current level.
    # Single source of truth — consumed by recommendation cards, Decision Lab,
    # comparison tables, and premium PDF without independent recalculation.

    # ── What the assessment did to this programme ────────────────────────────
    # Measured by scoring the student twice, once with the batteries
    # neutralised. Both are zero when no battery has been completed.
    assessment_delta: float = 0.0        # points the assessment added
    assessment_climb: int = 0            # places it moved up the ranking


class NoMatchesRationale(BaseModel):
    """
    Produced when zero programmes pass the eligibility gates.
    Every field is deterministic and traced to profile data or curriculum rules.
    Never contains generic motivational text.
    """
    message: str                                        # One-sentence summary
    primary_factors: list[str]                          # What's blocking matches
    top_improvements: list[dict[str, Any]]              # Up to 3 actionable steps
    # Each improvement: {action, expected_score_increase, expected_new_matches,
    #                    difficulty, duration, affected_programmes}


class MatchResponse(BaseModel):
    student_id: str
    results: list[ProgramMatchResult]
    total_programs_evaluated: int
    eligible_count: int
    ineligible_count: int
    hitl_review_available: bool = True       # GDPR Art. 22 — always true

    # ── Sprint D ──────────────────────────────────────────────────────────────
    no_matches_rationale: NoMatchesRationale | None = None
    # Populated only when eligible_count == 0.
    # Frontend must render this instead of an empty results list.

    # ── Academic list vs fit list ────────────────────────────────────────────
    # The academic ranking is the one a student sees without any assessment:
    # eligibility, cost and visa. The fit list is what the assessment adds —
    # the programmes it lifts out of the middle of that ranking.
    score_band: float = 0.0
    # Spread between the 10th and 60th programme. How much room the ranking has.

    fit_list_available: bool = False
    # False when no battery is complete, and also when the band is too narrow
    # for the assessment's effect to mean anything. In the second case the
    # honest answer is that these options are too alike to separate, not a
    # ranked five that looks like a finding.

    fit_list_suppressed_reason: str = ""
    # Shown to the student when fit_list_available is false despite a
    # completed assessment. Empty otherwise.
