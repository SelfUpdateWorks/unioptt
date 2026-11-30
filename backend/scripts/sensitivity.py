"""
Input sensitivity test — does each piece of data we collect actually change the output?

Method: take one baseline student, change exactly one input, re-run matching, and
compare. If nothing moves, that input is collected but unused.

Three things are compared:
  • score delta  — the largest change in any programme's match score
  • ranking      — whether the top 10 come back in a different order
  • narrative    — whether the explanation text for the top result changes

An input can legitimately move the narrative without moving the score (the
explanation layer uses evidence the ranking does not), so the two are reported
separately rather than collapsed into one verdict.

    cd backend && python scripts/sensitivity.py
"""
from __future__ import annotations

import asyncio
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.schemas.student import StudentVectorInput      # noqa: E402
from app.services.matching import run_matching          # noqa: E402

# A deliberately middle-of-the-road student, so a change in any direction can show.
BASE = dict(
    student_id="sens", city_of_residence="İstanbul", birth_year=2008,
    primary_citizenship="TR", has_blue_card=False, curriculum_type="ANADOLU_LISESI",
    gpa_unweighted=3.2, max_annual_budget_usd=30000,
    scholarship_need_level="PREFERRED",
    languages=[{"language_code": "EN", "cefr_level": "B2"}], talents=[],
    realistic=50, investigative=60, artistic=50, social=50, enterprising=50, conventional=50,
    openness=55, conscientiousness=55, extraversion=55, agreeableness=55, emotional_stability=55,
    flexibility=50, cultural_empathy=50, social_initiative=50, open_mindedness=50,
    emotional_stability_mpq=50, transition_safety=50,
    riasec_completed=True, offpp_completed=True, mpq_completed=True,
    academic_rigor_tolerance="MEDIUM",
)

# (label, field, new value) — one change per row.
VARIATIONS: list[tuple[str, str, object]] = [
    # ── RIASEC ───────────────────────────────────────────────────────────────
    ("RIASEC · investigative 60→95",  "investigative", 95),
    ("RIASEC · artistic 50→95",       "artistic", 95),
    ("RIASEC · enterprising 50→95",   "enterprising", 95),
    # ── OFFPP ────────────────────────────────────────────────────────────────
    ("OFFPP · openness 55→95",            "openness", 95),
    ("OFFPP · conscientiousness 55→95",   "conscientiousness", 95),
    ("OFFPP · extraversion 55→95",        "extraversion", 95),
    ("OFFPP · agreeableness 55→95",       "agreeableness", 95),
    ("OFFPP · emotional_stability 55→95", "emotional_stability", 95),
    # ── MPQ-40 ───────────────────────────────────────────────────────────────
    ("MPQ · cultural_empathy 50→95",  "cultural_empathy", 95),
    ("MPQ · social_initiative 50→95", "social_initiative", 95),
    ("MPQ · open_mindedness 50→95",   "open_mindedness", 95),
    ("MPQ · flexibility 50→95",       "flexibility", 95),
    ("MPQ · transition_safety 50→95", "transition_safety", 95),
    # ── UCAF placeholders ────────────────────────────────────────────────────
    ("UCAF · verbal_logic 50→95",     "verbal_logic_score", 95),
    ("UCAF · quantitative 50→95",     "quantitative_reasoning_score", 95),
    # ── Academic ─────────────────────────────────────────────────────────────
    ("Academic · GPA 3.2→3.9",        "gpa_unweighted", 3.9),
    ("Academic · subject grades",     "subject_grades", {"Mathematics": 95, "Physics": 92}),
    ("Academic · SAT 1500",           "standardized_tests", {"SAT": 1500}),
    ("Academic · rigor MEDIUM→HIGH",  "academic_rigor_tolerance", "HIGH"),
    # ── Financial ────────────────────────────────────────────────────────────
    ("Financial · budget 30k→80k",    "max_annual_budget_usd", 80000.0),
    ("Financial · scholarship ESSENTIAL", "scholarship_need_level", "ESSENTIAL"),
    # ── Profile / declared ───────────────────────────────────────────────────
    ("Profile · motivations",      "motivations", {"career_goals": ["research"], "values": ["impact"]}),
    ("Profile · future_vision",    "future_vision", {"research": True, "global_career": True}),
    ("Profile · lifestyle",        "lifestyle", {"urban": True, "warm_climate": True}),
    ("Profile · secondary_interests", "secondary_interests", ["design", "psychology"]),
    ("Profile · prior application REJECTED", "prior_applications",
     [{"university_name": "Heidelberg University", "program_name": "", "status": "REJECTED"}]),
    # ── Identity / demographics ──────────────────────────────────────────────
    ("Identity · curriculum → ABITUR",   "curriculum_type", "ABITUR_GERMAN"),
    ("Identity · dual citizenship DE",   "dual_citizenship", "DE"),
    ("Identity · has_blue_card True",    "has_blue_card", True),
    ("Identity · high_school_tier ELITE", "high_school_tier", "ELITE"),
    ("Identity · city İstanbul→Van",     "city_of_residence", "Van"),
    ("Identity · birth_year 2008→2005",  "birth_year", 2005),
    # ── Language / talents ───────────────────────────────────────────────────
    ("Language · add German C1", "languages",
     [{"language_code": "EN", "cefr_level": "B2"}, {"language_code": "DE", "cefr_level": "C1"}]),
    ("Talent · SPORT national team", "talents",
     [{"category": "SPORT", "title": "Yüzme", "branch": "Serbest", "level": "NATIONAL_TEAM"}]),
    ("Talent · ESPORTS Radiant", "talents",
     [{"category": "ESPORTS", "title": "Valorant", "branch": "Valorant",
       "level": "LICENSED_CLUB", "in_game_rank": "Radiant"}]),
]


def snapshot(resp) -> dict:
    return {
        "scores": {f"{r.university_name}|{r.program_name}": r.match_score for r in resp.results},
        "top10": [f"{r.university_name}|{r.program_name}" for r in resp.results[:10]],
        "rationale": resp.results[0].match_rationale if resp.results else "",
        "eligible": resp.eligible_count,
        "confidence": resp.results[0].confidence if resp.results else 0.0,
    }


async def main() -> None:
    base = snapshot(await run_matching(StudentVectorInput(**BASE)))
    print(f"Baseline: {base['eligible']} eligible · confidence {base['confidence']:.2f}\n")
    print(f"{'INPUT':42} {'Δscore':>7} {'rank':>6} {'why':>6} {'elig':>6}  VERDICT")
    print("─" * 95)

    unused: list[str] = []
    for label, field, value in VARIATIONS:
        data = copy.deepcopy(BASE)
        data[field] = value
        var = snapshot(await run_matching(StudentVectorInput(**data)))

        delta = max((abs(var["scores"].get(k, 0) - v) for k, v in base["scores"].items()), default=0.0)
        rank_changed = var["top10"] != base["top10"]
        why_changed = var["rationale"] != base["rationale"]
        elig_changed = var["eligible"] != base["eligible"]

        if delta > 0.05 or rank_changed or elig_changed:
            verdict = "USED — affects ranking"
        elif why_changed:
            verdict = "explanation only"
        else:
            verdict = "NOT USED"
            unused.append(label)

        print(f"{label:42} {delta:7.1f} {str(rank_changed):>6} {str(why_changed):>6} "
              f"{str(elig_changed):>6}  {verdict}")

    print("\n" + "═" * 95)
    if unused:
        print(f"COLLECTED BUT UNUSED — {len(unused)} input(s) changed nothing at all:")
        for u in unused:
            print(f"   • {u}")
    else:
        print("Every input tested changed something.")


if __name__ == "__main__":
    asyncio.run(main())
