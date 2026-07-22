"""
Psychometric Scoring Engine — CTT module.

Accepts raw Likert responses (1–5) for the OFFPP-37, RIASEC, and MPQ-40
batteries and returns normalized scores (0–100) per dimension.

IRT / CAT adaptive module is stubbed here and will be completed in Sprint 5.
"""
from __future__ import annotations
import json
import math
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"


def reverse_score(raw: int, max_val: int = 5) -> int:
    """Reverse-scores a Likert item (e.g. 1→5, 2→4, 3→3 on a 5-point scale)."""
    return max_val + 1 - raw


def normalize(raw_sum: float, n_items: int, likert_min: int = 1, likert_max: int = 5) -> float:
    """Normalizes a raw scale sum to a 0–100 range."""
    min_possible = n_items * likert_min
    max_possible = n_items * likert_max
    return round(((raw_sum - min_possible) / (max_possible - min_possible)) * 100, 2)


def score_offpp(responses: dict[str, int]) -> dict[str, float]:
    """
    Scores the KDDE OFFPP personality battery (Big Five / OFFPP model).

    Args:
        responses: { item_id: likert_value (1–5) }

    Returns:
        Dictionary of personality factor scores normalized to 0–100.

    Scale status notes:
        ACTIVE scales (wired to matching engine):
            EmotionalStability → student.emotional_stability
            RuleConsciousness  → student.conscientiousness
            SocialBoldness     → student.extraversion
            Warmth             → student.agreeableness
            OpennessToChange   → student.openness

        DEPRECATED scales (data collected, not used in matching — reserved for
        future Career DNA, Leadership DNA, Entrepreneurial Fit, AI Advisor):
            Reasoning, Dominance, Liveliness, Sensitivity, Vigilance,
            Abstractedness, Privateness, Apprehension, SelfReliance,
            Perfectionism, Tension

        Deprecated scale scores ARE computed and returned so the data is
        preserved for future use. The assessment router only maps active scales
        to the database. Do not remove deprecated items until the architecture
        is finalized.
    """
    with open(DATA_DIR / "offpp_items.json") as f:
        items = json.load(f)

    # Two parallel accumulators: active scales (used in matching) and
    # deprecated scales (data preserved, not surfaced to matching engine).
    active_sums:      dict[str, float] = {}
    active_counts:    dict[str, int]   = {}
    deprecated_sums:  dict[str, float] = {}
    deprecated_counts: dict[str, int]  = {}

    for item in items:
        item_id    = item["id"]
        scale      = item["scale"]
        keyed      = item["keyed"]   # "+" or "-"
        is_deprecated = item.get("deprecated", False)

        raw = responses.get(item_id)
        if raw is None:
            continue

        value = raw if keyed == "+" else reverse_score(raw)

        if is_deprecated:
            deprecated_sums[scale]   = deprecated_sums.get(scale, 0) + value
            deprecated_counts[scale] = deprecated_counts.get(scale, 0) + 1
        else:
            active_sums[scale]   = active_sums.get(scale, 0) + value
            active_counts[scale] = active_counts.get(scale, 0) + 1

    # Active scale scores — used by assessment router and matching engine.
    scores: dict[str, float] = {
        scale: normalize(active_sums[scale], active_counts[scale])
        for scale in active_sums
    }

    # Deprecated scale scores — prefixed so matching engine ignores them,
    # but the data is preserved in the returned dict for logging / future use.
    for scale in deprecated_sums:
        scores[f"_deprecated_{scale}"] = normalize(
            deprecated_sums[scale], deprecated_counts[scale]
        )

    return scores


def score_riasec(responses: dict[str, int]) -> dict[str, float]:
    """
    Scores Holland's RIASEC interest inventory.

    Returns raw scores (0–100) for each of the 6 interest types.
    """
    with open(DATA_DIR / "riasec_items.json") as f:
        items = json.load(f)

    scale_sums: dict[str, float] = {}
    scale_counts: dict[str, int] = {}

    for item in items:
        item_id = item["id"]
        scale = item["scale"]   # "R", "I", "A", "S", "E", "C"
        raw = responses.get(item_id)
        if raw is None:
            continue
        scale_sums[scale] = scale_sums.get(scale, 0) + raw
        scale_counts[scale] = scale_counts.get(scale, 0) + 1

    scores = {
        scale: normalize(scale_sums[scale], scale_counts[scale])
        for scale in scale_sums
    }

    # Generate three-letter Holland code (descending order)
    sorted_scales = sorted(scores, key=lambda k: scores[k], reverse=True)
    scores["three_letter_code"] = "".join(sorted_scales[:3])
    return scores


def score_mpq40(responses: dict[str, int]) -> dict[str, float]:
    """
    Scores the MPQ-40 (Multicultural Personality Questionnaire, short form).
    Five dimensions: Cultural Empathy, Social Initiative, Open-Mindedness,
    Emotional Stability, Flexibility.
    """
    SCALE_MAP = {
        "CE": "cultural_empathy",
        "SI": "social_initiative",
        "OM": "open_mindedness",
        "ES": "emotional_stability",
        "FL": "flexibility",
    }

    with open(DATA_DIR / "mpq40_items.json") as f:
        items = json.load(f)

    scale_sums: dict[str, float] = {}
    scale_counts: dict[str, int] = {}

    for item in items:
        item_id = item["id"]
        scale = item["scale"]
        keyed = item.get("keyed", "+")
        raw = responses.get(item_id)
        if raw is None:
            continue
        value = raw if keyed == "+" else reverse_score(raw)
        scale_sums[scale] = scale_sums.get(scale, 0) + value
        scale_counts[scale] = scale_counts.get(scale, 0) + 1

    scores = {
        SCALE_MAP[s]: normalize(scale_sums[s], scale_counts[s])
        for s in scale_sums
    }

    # Compute Transition Safety composite score
    scores["transition_safety"] = round(
        0.3 * scores.get("emotional_stability", 50)
        + 0.25 * scores.get("flexibility", 50)
        + 0.2 * scores.get("open_mindedness", 50)
        + 0.15 * scores.get("social_initiative", 50)
        + 0.1 * scores.get("cultural_empathy", 50),
        2,
    )
    return scores


# ── IRT / CAT stub (Sprint 5) ─────────────────────────────────────────────────

def irt_3pl_probability(theta: float, a: float, b: float, c: float) -> float:
    """3-Parameter Logistic IRT model — probability of correct/positive response."""
    return c + (1 - c) / (1 + math.exp(-a * (theta - b)))


def fisher_information(theta: float, a: float, b: float, c: float) -> float:
    """Fisher Information for a single item — used by CAT item selection."""
    p = irt_3pl_probability(theta, a, b, c)
    p_prime = a * (p - c) * (1 - p) / (1 - c)
    return (p_prime ** 2) / (p * (1 - p))
