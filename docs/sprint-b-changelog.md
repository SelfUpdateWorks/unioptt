# Sprint B Changelog — Neutral Defaults & Graceful Degradation

**Sprint:** B  
**Date:** 2026-07-10  
**Status:** Complete  
**Scope:** Incomplete profiles must never inflate, suppress, or distort matching scores, confidence values, rationale sentences, or parent-report dialogue.

---

## Goal

Ensure that every scoring component of the 5-Stage matching engine emits exactly 50.0 (neutral) when the underlying data is missing or unverified. Prior to Sprint B, several components either inflated scores for empty profiles or crashed at runtime when a renamed field was accessed.

**Constraints (unchanged throughout):**  
No matching weights modified · No Opportunity DNA changes · No M1–M7 adaptive assessments · No new assessment dimensions · No UI/report redesigns · No recommendation narrative rewrites.

---

## Changes by File

### 1. `backend/app/routers/report.py` — P0 crash fixes

**Bug 1 — AttributeError crash (P0)**  
`ps.stress_sensitivity` was accessed in the parent-report MPQ dict. This field was renamed to `emotional_stability` in Sprint A. Any call to `POST /reports/email-parent` on a profile with a `PsychometricResult` row crashed with `AttributeError: 'PsychometricResult' object has no attribute 'stress_sensitivity'`.

*Fix:*
```python
# Before (crash):
"emotional_stability": ps.stress_sensitivity if ps else 50.0,

# After:
"emotional_stability": ps.emotional_stability if ps else 50.0,
```

**Bug 2 — Semantic inversion in dialogue guide (P0)**  
The `_dialogue_guide` function checked `if stress > 65:` to detect stress-prone students. The field is `emotional_stability` (Big Five N-inverse): high value = emotionally calm; low value = stress-prone. The old condition fired for calm students and was silent for stressed ones — the exact opposite of intended behavior.

*Fix:*
```python
# Before (inverted):
stress = mpq.get("stress_sensitivity", 50)
if stress > 65:
    suggestions.append(...)  # triggered for calm students

# After (correct):
emotional_stability = mpq.get("emotional_stability", 50)
if emotional_stability < 45:  # low ES = stress-prone → suggest parental support
    suggestions.append(...)
```

---

### 2. `backend/app/schemas/student.py` — Assessment completion flags

Added four boolean fields at the end of `StudentVectorInput`. These distinguish real assessment scores from the `50.0` sentinel defaults that are returned when a battery has not been taken.

```python
riasec_completed: bool = False   # True when RIASEC battery (30 items) has been scored
offpp_completed: bool = False    # True when OFFPP-37 battery has been scored
mpq_completed: bool = False      # True when MPQ-40 battery has been scored
ucaf_completed: bool = False     # Always False — UCAF questions not yet authored
```

**Design note:** A proper implementation requires a DB-backed status column. Current detection uses `battery_row_exists AND any_score != 50.0` heuristic (set by the profile router). A true DB column is deferred to Sprint 2+.

---

### 3. `backend/app/routers/profile.py` — Compute and expose completion flags

Added four keys to the `GET /{student_id}/match-vector` response. Each flag detects whether the battery row exists in the DB AND at least one score deviates from the 50.0 sentinel.

```python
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
```

---

### 4. `backend/app/services/matching.py` — Neutral defaults throughout scoring

**4a. RIASEC interest score — placeholder inflation fix (`_stage1_career_match`)**

All-50 RIASEC scores produce `top3 = [R, I, A]` via stable sort. Hexagonal distance from this pseudo-top3 to a real program code produces non-neutral interest scores (range 23–77 depending on program type). An R-type program received ~77; an E-type program received ~23 — with no assessment data.

*Fix:*
```python
riasec_sentinel = all(v == 50.0 for v in riasec_scores.values())
riasec_done = getattr(student, "riasec_completed", False) and not riasec_sentinel

if not riasec_done:
    interest = 50.0  # No completed RIASEC → strictly neutral
elif program_code:
    # ... hexagonal distance calculation (unchanged) ...
else:
    interest = 50.0
```

**4b. GPA = 0.0 false penalty — graceful degradation (`_stage1_career_match`, `_stage3_university_match`)**

`gpa_unweighted = 0.0` is the default when a student has not entered their GPA. Old code treated this as "GPA below 2.5" → `skills_gpa = 25.0` and `adm_base = 15.0`. This unfairly suppressed recommendations for any student who had not yet filled in their GPA.

*Fix (applied in both S1 and S3):*
```python
if gpa == 0.0:
    skills_gpa = 50.0  # Missing GPA → neutral, not minimum
    # and separately in S3:
    adm_base = 50.0
```
The Abitur/MATURA diploma-score conversion still runs before this guard, so students with diploma_score can still get a real GPA equivalent even when `gpa_unweighted` is zero.

**4c. MPQ-40 cultural fit — explicit neutral guard (`_stage3_university_match`)**

When `mpq_completed` is False, all MPQ scores default to 50.0, which would average to 50.0 anyway. The guard makes the engine's intent explicit and enables the rationale builder to suppress MPQ-based sentences.

```python
mpq_done = getattr(student, "mpq_completed", False)
if not mpq_done:
    cultural_fit = 50.0  # Explicit neutral; not inferred from averaging placeholders
else:
    cultural_fit = (
        student.cultural_empathy + student.social_initiative
        + student.open_mindedness + student.emotional_stability_mpq
        + student.transition_safety
    ) / 5.0
```

**4d. Lifestyle inflation fix (`_stage3_university_match`)**

Empty `lifestyle` dict → 0 mismatches → `lifestyle_fit = max(30.0, 80.0 - 0 * 15.0) = 80.0`. This inflated Stage 3 for every student who had not stated lifestyle preferences (the majority of new profiles).

*Fix:*
```python
lifestyle = student.lifestyle or {}
if not lifestyle:
    lifestyle_fit = 50.0  # No preferences → neutral, never elevated
else:
    mismatches = sum([...])
    lifestyle_fit = max(30.0, 80.0 - mismatches * 15.0)
```

**4e. Rationale builder — suppress RIASEC sentences for incomplete battery (`_build_rationale`)**

Rationale sentences referencing RIASEC interest codes are evidence-gated by `riasec_not_done`. The hexagon-distance variable is set to 99 (no match) when assessment is not complete, so RIASEC-based sentences never fire for placeholder data.

```python
riasec_sentinel = all(v == 50.0 for v in riasec_scores.values())
riasec_not_done = riasec_sentinel or not getattr(student, "riasec_completed", False)
riasec_gap = _hex(top1, prog_riasec[0]) if (prog_riasec and not riasec_not_done) else 99
```

**4f. Rationale builder — MPQ sentences use explicit neutral (`_build_rationale`)**

```python
mpq_done_rationale = getattr(student, "mpq_completed", False)
mpq_avg = (
    (student.cultural_empathy + student.social_initiative
     + student.open_mindedness + student.emotional_stability_mpq
     + student.transition_safety) / 5.0
    if mpq_done_rationale else 50.0
)
```

---

### 5. `frontend/src/lib/types.ts` — Completion flags in TypeScript interface

```typescript
// In StudentVectorInput:
riasec_completed?: boolean;
offpp_completed?: boolean;
mpq_completed?: boolean;
ucaf_completed?: boolean;  // Always false — UCAF battery not yet authored
```

---

## CEFR Language Audit (Task #84)

Reviewed all language comparisons in `matching.py`. No code changes required.

**Findings:**

`CEFR_RANK = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}`

All 6 levels have unique integer ranks. The gap formula `gap = student_rank - min_rank` is deterministic and monotonically consistent across all 36 (student × program) level pairs. Verified pairs:

| Student | Min Required | Result |
|---------|-------------|--------|
| B1 | B2 | Penalty (gap = −1) ✅ |
| B2 | B2 | Meets (gap = 0, no change) ✅ |
| C1 | B2 | Bonus +8 pts (gap = +1) ✅ |
| A1 | B2 | Penalty (gap = −3) ✅ |
| Unknown | any | Always penalty via `CEFR_RANK.get('', 0)` ✅ |

Language not in student profile: fixed 20-pt penalty (more conservative than known-wrong, which is 15 pts). This ordering is intentional — an unlisted language is treated as higher risk than a listed-but-insufficient one.

**Documented limitation (Sprint 2+):** Test scores (IELTS, TOEFL, TestDaF) are stored in `standardized_tests` but not auto-converted to CEFR levels by the matching engine. Students must self-report their CEFR level. Inconsistent self-mapping is a data-quality risk. Standard reference mappings:

- IELTS 6.0–6.9 → B2, 7.0–8.0 → C1, 8.5–9.0 → C2
- TOEFL iBT 60–93 → B2, 94–109 → C1, 110–120 → C2
- TestDaF TDN 3 → B2, TDN 4 → C1, TDN 5 → C2

No code fix in Sprint B; auto-conversion deferred to Sprint 2+.

---

## Validation Matrix

Behaviour for each scoring component across profile completeness states.

| Component | Complete Profile | Partial Profile | Empty Profile | Before Sprint B |
|-----------|-----------------|-----------------|---------------|-----------------|
| **RIASEC interest** (S1 × 0.30) | Hexagonal distance to program code | `riasec_completed=False` → **50.0** | All-50 sentinel → **50.0** | All-50 → 23–77 depending on program type ⚠️ |
| **OFFPP personality** (S1 × 0.25) | Real conscientiousness/ES/openness scores | `offpp_completed=False` — scores still used (all fields = 50.0 → neutral average) | 50.0 average → neutral naturally | Same — no change needed |
| **GPA skills** (S1 via skills) | Full ladder 25–100 based on 4.0 scale | GPA > 0 → real ladder | `gpa=0.0` → **50.0** | `gpa=0.0` → 25.0 (false penalty) ⚠️ |
| **GPA admission** (S3 × 0.25) | Full ladder 15–90 | GPA > 0 → real ladder | `gpa=0.0` → **50.0** | `gpa=0.0` → 15.0 (false deflation) ⚠️ |
| **MPQ cultural fit** (S3 × 0.15) | Average of 5 MPQ-40 dimensions | `mpq_completed=False` → **50.0** | No row → **50.0** | Average of all-50 defaults = 50.0 (coincidentally correct, but not explicit) |
| **Lifestyle fit** (S3 × 0.15) | 30–80 based on urban/climate/city-size mismatches | Only stated preferences checked | No preferences → **50.0** | No preferences → 80.0 (inflation) ⚠️ |
| **Language admission** | Bonus +8 / meets / penalty −15 | Listed with lower CEFR → penalty | Not listed → −20 pts | Unchanged |
| **Financial fit** (S3 × 0.20) | 10–100 based on budget vs total cost | `max_budget=0` → 50.0 | `max_budget=0` → 50.0 | Unchanged |
| **City/Country** (S4 × 0.13, S5 × 0.20) | Full computation | Partial lifestyle/future_vision → neutral defaults | Neutral defaults | Unchanged |
| **Rationale — RIASEC sentences** | Fire when `riasec_gap ≤ 1` | `riasec_not_done=True` → suppressed | Suppressed | All-50 could produce spurious rationale sentences ⚠️ |
| **Rationale — MPQ sentences** | Fire when `mpq_avg < 45` | `mpq_done_rationale=False` → `mpq_avg=50.0` → suppressed | Suppressed | Suppressed (accidentally, via same mechanism) |
| **Parent report — dialogue guide** | Correct sentiment per field values | Fires for any score below threshold | All-50 → no suggestions (fallback praise fires) | Crashed with `AttributeError` on `stress_sensitivity` ⚠️ |

**Key:** ⚠️ = broken before Sprint B; **bold** = value enforced by Sprint B fix.

---

## Out of Scope (Sprint 2+)

- DB column for true assessment completion status (current: heuristic in profile router)
- Auto-conversion of IELTS/TOEFL/TestDaF scores to CEFR levels
- UCAF battery (verbal logic + quantitative reasoning) — questions not yet authored
- OFFPP graceful degradation via explicit flag (currently passive-neutral: average of all-50 is 50.0 already)

---

## Files Changed

| File | Change type |
|------|-------------|
| `backend/app/routers/report.py` | P0 bug fixes (AttributeError, semantic inversion) |
| `backend/app/schemas/student.py` | Added 4 completion flag fields to `StudentVectorInput` |
| `backend/app/routers/profile.py` | Compute + expose 4 completion flags in match-vector endpoint |
| `backend/app/services/matching.py` | RIASEC neutral, GPA neutral (×2), MPQ neutral, lifestyle inflation, rationale gates |
| `frontend/src/lib/types.ts` | Added 4 completion flag fields to `StudentVectorInput` TypeScript interface |
