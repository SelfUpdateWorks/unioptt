# Sprint C Changelog — Input Coverage & Intelligent Signal Integration

**Sprint:** C  
**Date:** 2026-07-10  
**Status:** Complete  
**Goal:** Transform collected profile fields into matching signals, explanations, and confidence scores. Every consumed field must contribute to at least one algorithm and at least one rationale sentence.

---

## Input Coverage Matrix

| Profile Field | Matching | Recommendation | Explanation | Confidence |
|---|---|---|---|---|
| `subject_grades` | ✅ S1 STEM/non-STEM skills bonus · S2 alignment bonus · S3 admission bonus | ✅ Improves ranking for programs with matching academic requirements | ✅ Sentence 4: "Mathematics ve Physics ders notun bu programın gereksinimlerini karşıladığına dair kanıt…" | ✅ +0.06 when non-empty |
| `standardized_tests` | ✅ S3 admission boost (SAT/ACT/IB/A-Level/AP/YKS, max +10 pts) | ✅ Higher admission probability → higher S3 → better ranking | ✅ Sentence 4 (fallback): SAT/ACT/IB score cited when no strong subject grades present | ✅ +0.06 when non-empty |
| `future_vision` | ✅ S1 motivation (aspiration→career tag vocabulary) · S4 work_life_balance city boost · S5 global_career/research/entrepreneurship post-study-work bias | ✅ Countries + cities aligned with long-term goals rank higher | ✅ Sentence 5: "Uluslararası kariyer hedefin X'in 24 aylık çalışma viziyle örtüşüyor…" | ✅ +0.05 when non-empty |
| `secondary_interests` | ✅ S1 motivation tag matching (already present, Sprint B) | ✅ Exploration recommendations surface when secondary interest matches program but primary doesn't | ✅ Sentence 6: "İkincil ilgi alanın 'design' bu programın kariyer çıktılarıyla örtüşüyor — keşif amaçlı…" (only fires when primary signals don't match) | ✅ +0.04 when non-empty |
| `prior_applications` | ✅ Hard-gate on REJECTED programs · ACCEPTED/PENDING badge (both pre-existing) | ✅ Pattern detection adds strategic diversification advice to remediation_steps | ✅ `_prior_application_patterns`: "2+ rejections → diversify tier" + "pending → wait for result" notes in remediation | ✅ +0.03 when non-empty |
| `gpa_unweighted` | ✅ S1 skills · S3 admission (both pre-existing + Sprint B neutral guard) | — | ✅ Referenced in Sentence 0 when ≥ 3.0 | ✅ +0.10 when > 0.0 |
| `riasec_completed` | ✅ S1 interest (Sprint B) | — | ✅ RIASEC sentences gated on this flag | ✅ +0.12 |
| `offpp_completed` | ✅ S1 personality (implicit, all-50 = neutral already) | — | — | ✅ +0.08 |
| `mpq_completed` | ✅ S3 cultural fit (Sprint B) | — | ✅ MPQ trade-off sentence gated on flag | ✅ +0.08 |
| `lifestyle` | ✅ S3 lifestyle fit · S4 climate bias (both pre-existing) | — | — | ✅ +0.04 when non-empty |
| `motivations` | ✅ S1 career goals + values tag matching (pre-existing) | — | ✅ Sentences 0/1 | ✅ +0.05 when non-empty |
| `languages` | ✅ S3 CEFR gap (pre-existing) | — | ✅ Trade-off sentence when gap exists | ✅ +0.06 when non-empty · +0.04 when language confirmed sufficient for specific program |
| `max_annual_budget_usd` | ✅ S3 financial fit · S4 cost score (pre-existing) | — | ✅ Trade-off sentence when over budget | — |

---

## Changes by File

### 1. `backend/app/services/matching.py` — 5 scoring functions + 2 new helpers

**`_stage1_career_match` — expanded skills + future_vision motivation**

Previously: STEM subjects bonus only.  
Now: Added non-STEM subject alignment bonus (max +6 pts) for Business/Law/Arts/Social Sciences/Architecture/Education programs.

```python
_NON_STEM_SUBJECTS = {
    "Business":        {"Mathematics", "Economics"},
    "Law":             {"History", "Literature"},
    "Arts":            {"Art", "Literature", "Music"},
    "Social Sciences": {"History", "Social Studies"},
    "Architecture":    {"Mathematics", "Art"},
    "Education":       {"Literature", "History"},
}
non_stem_bonus = min(6.0, non_stem_match * 3.0) if (not is_stem and non_stem_relevant) else 0.0
skills = min(100.0, skills_gpa + stem_bonus + non_stem_bonus)
```

Also added `future_vision` career vocabulary to motivation tag-matching. Eight aspiration keys (entrepreneurship, research, public_service, creative_industries, corporate_leadership, technology, global_career, international_mobility) each map to 2–4 English career tag synonyms. These expand the `all_signals` list alongside career_goals, values, and secondary_interests — without overriding RIASEC or explicit goals.

**`_stage2_major_syllabus_match` — subject grade alignment bonus**

Added grade-based reinforcement of academic fit (max +8 pts, 12 program types covered). Applied even while `W_S2 = 0` so the value is correct when the stage weight is re-enabled.

**`_stage3_university_match` — standardized tests + subject grade admission bonus**

Two new admission boosters inserted after the GPA ladder, before the CEFR language block:

- `grade_adm_bonus` (max +6): strong subject grades in program-relevant subjects lower admission uncertainty independently of GPA.
- `test_boost` (max +10): objective external test scores. Supported tests: SAT (1300/1400/1500 thresholds), ACT (27/30/33), IB (30/36/40), A-Level (1/2/3 A-grades), AP (number of 5s × 2.5 pts, cap 8), YKS SAY (400/450/480).
- Both use `max()` to pick the strongest single signal (no double-counting if student has multiple tests at same level).
- Missing tests: strictly neutral (no penalty, no boost).

**`_stage4_city_match` — future_vision work_life_balance**

Added +4 pts to S4 when `future_vision.work_life_balance = true` AND `city_safety_score ≥ 70`. Safety score is the best available proxy for liveability in the current city data model.

**`_stage5_country_match` — future_vision aspirations**

Expanded from one signal (`stay_in_host_country`) to five:

| Vision key | Effect |
|---|---|
| `stay_in_host_country` | Penalty −20 when PSW < 12 months (existing) |
| `global_career` or `international_mobility` | +8 when PSW ≥ 24; −5 when PSW < 12 |
| `research` | +5 for Germany, Netherlands, Sweden, Finland, Denmark |
| `entrepreneurship` | +5 for Canada, UK, USA, Netherlands |

All adjustments apply to `post_score` before the final S5 composite.

**`_build_rationale` — sentences 4–6 (Sprint C)**

Three new evidence-gated sentences appended after the existing four:

- **Sentence 4 — Academic evidence:** Fires when student has strong subject grades (≥85) in program-relevant subjects. Falls back to standardized test citation (SAT/ACT/IB) when no strong grade data exists. Neither fires on placeholder/empty data.
- **Sentence 5 — Future vision alignment:** Fires for global_career × high-PSW, research × research-hub country, entrepreneurship × startup-ecosystem country, or work_life_balance × high-S4. Only the best-matching vision key fires.
- **Sentence 6 — Secondary interest as differentiator:** Fires ONLY when a secondary_interest matches program career_tags but primary career_goals/values do NOT. This surfaces "exploration" recommendations clearly without competing with primary signal sentences.

**New helper: `_prior_application_patterns(student)`**

Detects two strategic patterns per student (computed once, before the program loop):

1. `len(rejections) ≥ 2` → advisory note to add lower-tier programs to portfolio
2. `len(pending) ≥ 1` → advisory note to wait for results before final decisions

Notes are injected into `remediation_steps` for all programs where `app_status == "NONE"`. Score is never modified.

**New helper: `_compute_confidence(student, prog)`**

Returns a per-program confidence float (0.0–1.0). Accumulates evidence:

| Signal | +Confidence |
|---|---|
| Base (always) | +0.15 |
| `riasec_completed` | +0.12 |
| `offpp_completed` | +0.08 |
| `mpq_completed` | +0.08 |
| `gpa_unweighted > 0` | +0.10 |
| `subject_grades` present | +0.06 |
| `standardized_tests` present | +0.06 |
| `languages` present | +0.06 |
| `motivations` present | +0.05 |
| `future_vision` present | +0.05 |
| `lifestyle` present | +0.04 |
| `secondary_interests` present | +0.04 |
| `prior_applications` present | +0.03 |
| Language confirmed sufficient for this program | +0.04 |
| **Maximum (all signals present)** | **≈ 0.96** |

Typical empty profile: ~0.21. Typical partial profile (GPA + languages + motivations, no assessments): ~0.36.

---

### 2. `backend/app/schemas/matching.py`

Added `confidence` field to `ProgramMatchResult`:
```python
confidence: float = 0.5  # 0.0–1.0 — proportion of profile signals present and verified
```

---

### 3. `frontend/src/lib/types.ts`

Added `confidence` to `ProgramMatchResult` TypeScript interface:
```typescript
confidence: number;  // 0.0–1.0 — proportion of profile signals present and verified
```

---

## Validation Checklist

1. ✅ Every new profile field consumed by at least one algorithm
   - `subject_grades`: S1 non-STEM bonus, S2 grade alignment, S3 admission bonus
   - `standardized_tests`: S3 test_boost (SAT/ACT/IB/A-Level/AP/YKS)
   - `future_vision`: S1 motivation (vocabulary expansion), S4 work_life_balance, S5 aspirations
   - `secondary_interests`: S1 motivation tag matching (expanded from Sprint B; dedicated exploration sentence added)
   - `prior_applications`: pattern detection → strategic remediation

2. ✅ Every consumed field contributes to at least one explanation sentence
   - subject_grades → Sentence 4 (academic evidence)
   - standardized_tests → Sentence 4 (fallback academic evidence)
   - future_vision → Sentence 5 (vision alignment)
   - secondary_interests → Sentence 6 (exploration differentiator)
   - prior_applications → remediation_steps (pattern advice)

3. ✅ Every explanation is deterministic and traceable
   - All sentences are evidence-gated on real stored data fields
   - All thresholds are explicit (≥85 for subject grades, ≥1300 for SAT, etc.)
   - No generative or stochastic language

4. ✅ Missing values degrade gracefully
   - `standardized_tests` absent: test_boost = 0.0 (no penalty)
   - `subject_grades` absent: no bonus, no penalty
   - `future_vision` absent: no S4/S5 bias, no Sentence 5
   - `secondary_interests` absent: Sentence 6 does not fire
   - `prior_applications` empty: prior_patterns = [] (no strategic notes)
   - Missing confidence contributors: confidence is lower but score is unaffected

5. ✅ No dead inputs remain (see table below)

---

## Remaining Intentional Dead Inputs

| Field | Status | Reason |
|---|---|---|
| `verbal_logic_score` | Intentionally unused in scoring | UCAF battery not yet authored — always 50.0. Scoring this value would penalize all students equally. Deferred to Sprint 2+. |
| `quantitative_reasoning_score` | Intentionally unused in scoring | Same as above. |
| `diploma_score` | Partially consumed | Used for Abitur/MATURA → 4.0 GPA conversion. Not used for non-Abitur curricula (no mapping exists). Sprint 2+ scope. |
| `yks_equal_weight` | Intentionally unused | Stored for AÖYK/EA track students but no program in programs.json currently uses YKS-EA as a primary admission criterion. Sprint 2+ when social sciences programs are added. |
| `birth_year` | Intentionally unused in scoring | Used for KVKK minor-consent flow only. Age is not a matching dimension in the KDDE architecture. |
| `city_of_residence` | Intentionally unused in scoring | Stored for KVKK compliance and potential future proximity signal. Not a ranking dimension currently. Sprint 2+ scope. |

---

## Files Changed

| File | Change |
|---|---|
| `backend/app/services/matching.py` | S1 non-STEM bonus · S1 future_vision motivation expansion · S2 grade alignment bonus · S3 standardized_tests boost · S3 subject grade admission bonus · S4 work_life_balance · S5 future_vision aspirations · _build_rationale sentences 4–6 · `_prior_application_patterns` helper · `_compute_confidence` helper · `run_matching` wiring |
| `backend/app/schemas/matching.py` | Added `confidence: float = 0.5` to `ProgramMatchResult` |
| `frontend/src/lib/types.ts` | Added `confidence: number` to `ProgramMatchResult` interface |
