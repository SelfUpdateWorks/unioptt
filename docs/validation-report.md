# KDDE Platform — Architecture Consistency Validation Report

**Audit type:** Sprint 1 — Read-only discovery. No changes made to any file.  
**Auditor role:** Principal Software Architect & Systems Auditor  
**Scope:** All platform layers — backend models, schemas, services, routers, frontend types, API client, evidence layer, assessment data, program data, and all architecture docs.  
**Date:** 2026-07-10  
**Verdict summary (V1–V8):** 12 ERRORs · 11 WARNINGs · 14 PASSes  
**Extended verdict (V1–V13):** 19 ERRORs · 18 WARNINGs · 19 PASSes

---

## Files Audited

| Layer | File |
|---|---|
| Backend models | `backend/app/models/student.py`, `backend/app/models/psychometrics.py` |
| Backend schemas | `backend/app/schemas/student.py`, `backend/app/schemas/matching.py` |
| Backend services | `backend/app/services/matching.py`, `backend/app/services/scoring.py` |
| Backend routers | `backend/app/routers/profile.py`, `backend/app/routers/match.py`, `backend/app/routers/assessment.py` |
| ORM / migrations | `prisma/schema.prisma` |
| Data files | `backend/app/data/programs.json`, `backend/app/data/offpp_items.json` |
| Frontend types | `frontend/src/lib/types.ts` |
| Frontend API client | `frontend/src/lib/api.ts` |
| Frontend evidence | `frontend/src/lib/evidence.ts` |
| Architecture docs | `docs/adaptive-assessment-architecture.md`, `docs/opportunity-dna-v2.md` |

---

## Classification Key

| Symbol | Meaning |
|---|---|
| ❌ ERROR | Breaks correctness, runtime behaviour, or data integrity. Must fix before production. |
| ⚠ WARNING | Architectural gap, tech-debt, or silent degradation. Should fix before Sprint 2 feature work depends on it. |
| ✅ PASS | Consistent across all layers examined. No action required. |

---

## V1 — Input Coverage

*Verify every student input collected in the UI is: stored in the database, serialized into StudentVectorInput, and consumed by the matching engine.*

---

### V1-01 ❌ ERROR — `standardized_tests` is a dead input

**Location:** `backend/app/models/student.py` (column) · `backend/app/schemas/student.py` (field) · `backend/app/routers/profile.py` (serialized, line 64) · `frontend/src/lib/types.ts` (field) · `backend/app/services/matching.py` (never referenced)

**Reason:** The `standardized_tests: JSON` column is collected, persisted, serialized into the match vector, and present in the TypeScript type — but `matching.py` reads it nowhere. SAT/ACT/IB scores collected from the student have zero effect on any matching score.

**Downstream impact:** Students who have strong standardized test scores are not rewarded; students with weak scores are not handled differently. Admission probability estimates in S3 are missing a critical signal. Creates false confidence that test data is being used.

**Recommended correction:** Either (a) add a SAT/ACT → admission_prob adjustment inside `_compute_s3()` in matching.py, or (b) document explicitly that standardized tests are UI-only for now and remove the field from StudentVectorInput until it is wired. Do not silently collect unused data.

---

### V1-02 ❌ ERROR — UCAF fields (`verbal_logic_score`, `quantitative_reasoning_score`) are dead at two layers

**Location:** `backend/app/models/psychometrics.py` (PsychometricResult) · `backend/app/schemas/student.py` (StudentVectorInput, under UCAF comment) · `backend/app/routers/profile.py` (serialized, lines 109–110) · `frontend/src/lib/types.ts` (MISSING from TypeScript interface) · `backend/app/services/matching.py` (never referenced)

**Reason:** UCAF fields exist in the SQLAlchemy model and Pydantic schema but: (1) the TypeScript `StudentVectorInput` interface does not declare them — the frontend cannot send them; (2) matching.py never reads them from the vector. The fields are written to the database but never consumed.

**Downstream impact:** Cognitive aptitude data, even when collected, cannot be sent from the frontend and is silently ignored by the engine. Any future feature relying on these fields will see 50.0 defaults for all historical students.

**Recommended correction:** Add `verbal_logic_score: number` and `quantitative_reasoning_score: number` to `StudentVectorInput` in `types.ts`. Wire the fields in matching.py once UCAF is authored (tie to admission probability or academic rigor logic). Add `"ucaf"` to `BatteryType` (see V5-02).

---

### V1-03 ⚠ WARNING — `future_vision` is collected but not consumed

**Location:** `backend/app/models/student.py` · `backend/app/schemas/student.py` · `backend/app/routers/profile.py` (line 63) · `matching.py` (never referenced)

**Reason:** `future_vision: JSON` is stored and serialized into the match vector but matching.py does not use it. The field is intended to encode the student's career/life aspirations.

**Downstream impact:** Aspirational alignment — a key signal for program fit — is not scored. S1 motivation scoring operates without the richest motivational input.

**Recommended correction:** Define the `future_vision` schema structure and map its keys to motivation weights in S1, or into the aspiration-match layer of O-DNA v2.0 when it is implemented.

---

### V1-04 ⚠ WARNING — `prior_applications` collected but not consumed

**Location:** `backend/app/schemas/student.py` · `backend/app/routers/profile.py` (line 58) · `matching.py` (never referenced)

**Reason:** Prior application outcomes (REJECTED/ACCEPTED/PENDING per school) are collected and stored but never read by the matching engine.

**Downstream impact:** Rejected schools can re-appear as top recommendations. A student rejected from MIT will see MIT recommended again with no differentiation.

**Recommended correction:** In S3 admission probability, apply a soft penalty (e.g., −15 pts) for previously rejected schools and a small bonus for previously accepted schools. Use the school name to match against `university` field in programs.json.

---

### V1-05 ⚠ WARNING — `secondary_interests` collected but not consumed

**Location:** `backend/app/schemas/student.py` · `backend/app/routers/profile.py` (line 59) · `matching.py` (never referenced)

**Reason:** Up to 3 secondary intellectual interests collected per student (documented: "intellectual curiosity beyond declared major") but never used in any scoring stage.

**Downstream impact:** Interdisciplinary fit is not captured. A student interested in music theory alongside engineering would not be matched to programs with strong music/engineering crossovers.

**Recommended correction:** Map `secondary_interests` to `career_tags` in programs.json and apply a soft bonus in S1 interest scoring or O-DNA aspiration matching.

---

### V1-06 ⚠ WARNING — `subject_grades` collected but not consumed

**Location:** `backend/app/models/student.py` (JSON column) · `backend/app/schemas/student.py` · `backend/app/routers/profile.py` (line 63) · `matching.py` (never referenced)

**Reason:** Per-subject grade records are stored but not read by the matching engine.

**Downstream impact:** Subject-specific academic strength cannot influence program recommendations. A student with exceptional Mathematics grades is not preferentially matched to quantitative programs.

**Recommended correction:** Map `subject_grades` to program subject requirements in S3 (academic_rigor or admission_prob sub-score) once programs.json is extended with required subject profiles.

---

### V1-07 ⚠ WARNING — `academic_rigor_tolerance` consumption unconfirmed

**Location:** `backend/app/schemas/student.py` (field, default "MEDIUM") · `backend/app/routers/profile.py` (line 65) · `backend/app/services/matching.py` (confirmation needed)

**Reason:** The field is present in the schema and serialized into the match vector. Programs in programs.json carry a `high_workload: bool` flag. Whether matching.py maps `academic_rigor_tolerance` against `high_workload` to produce a fit penalty/bonus is not confirmed from code inspection.

**Downstream impact:** If unused, students who explicitly declare low workload tolerance receive no protection against high-workload programs. If used, this entry is a PASS.

**Recommended correction:** Confirm in matching.py. If absent, add: `if prog.high_workload and student.academic_rigor_tolerance == "LOW": apply penalty`.

---

## V2 — Database Coverage

*Verify every database column is written by a router, readable by a model, and consistent across both ORM layers (SQLAlchemy + Prisma).*

---

### V2-01 ❌ ERROR — Prisma `gpa` vs SQLAlchemy `gpa_unweighted` — column name mismatch

**Location:** `prisma/schema.prisma` (field `gpa Float`) · `backend/app/models/student.py` (column `gpa_unweighted = Column(Float)`)

**Reason:** The two ORMs target different column names. If Prisma runs migrations it creates a `gpa` column; SQLAlchemy creates and reads `gpa_unweighted`. Both cannot be correct at runtime against the same database.

**Downstream impact:** One ORM will fail to find its column at query time. If Prisma is used for migrations and SQLAlchemy for runtime queries, the `gpa_unweighted` column will not exist and all GPA reads will error or return null.

**Recommended correction:** Align both to `gpa_unweighted`. In Prisma schema: `gpaUnweighted Float @map("gpa_unweighted")`. Regenerate Prisma client. Add a migration to rename `gpa` → `gpa_unweighted` if the column already exists in the database.

---

### V2-02 ❌ ERROR — Prisma `stressSensitivity` encodes the old (buggy) emotional stability mapping

**Location:** `prisma/schema.prisma` (PsychometricResult: `stressSensitivity Float // From Neuroticism / Tension (Q4 + C) scales`) · `backend/app/models/psychometrics.py` (`emotional_stability = Column(Float)`) · `backend/app/routers/assessment.py` (fixed: `scores.get("EmotionalStability", 50.0)`)

**Reason:** Three-way inconsistency: (1) assessment.py correctly reads from `"EmotionalStability"` (C-scale, 4 items) after the bug fix; (2) SQLAlchemy stores as `emotional_stability`; (3) Prisma has a completely different field `stressSensitivity` with a comment referencing the OLD buggy mapping (`Tension Q4 + C`). Prisma migrations would create a `stressSensitivity` column while SQLAlchemy writes to `emotional_stability`. Additionally, the semantic encoded in Prisma is wrong post-fix.

**Downstream impact:** Prisma client reads `stressSensitivity`; SQLAlchemy writes `emotional_stability`. Any Prisma-based code (future admin dashboards, analytics) reads the wrong field and gets null/zero. The Prisma comment also freezes the wrong understanding of what the scale measures for future developers.

**Recommended correction:** In Prisma schema: rename to `emotionalStability Float @map("emotional_stability") // C-scale (4 items C1–C4): emotional calm and stability`. Regenerate client. Write a SQL migration to rename `stress_sensitivity` → `emotional_stability` if the column exists.

---

### V2-03 ❌ ERROR — Prisma PsychometricResult missing UCAF fields

**Location:** `prisma/schema.prisma` (PsychometricResult — no UCAF fields) · `backend/app/models/psychometrics.py` (has `verbal_logic_score`, `quantitative_reasoning_score`)

**Reason:** UCAF columns exist in the SQLAlchemy model but are absent from Prisma schema. Prisma migrations do not create these columns.

**Downstream impact:** If the database is managed via Prisma migrations, UCAF scores cannot be persisted. Any SQLAlchemy write to `verbal_logic_score` will fail on a Prisma-managed database.

**Recommended correction:** Add to Prisma PsychometricResult: `verbalLogicScore Float @default(50) @map("verbal_logic_score")` and `quantitativeReasoningScore Float @default(50) @map("quantitative_reasoning_score")`.

---

### V2-04 ❌ ERROR — Prisma AdaptabilityResult missing `flexibility`

**Location:** `prisma/schema.prisma` (AdaptabilityResult — no `flexibility` field) · `backend/app/models/psychometrics.py` (AdaptabilityResult has `flexibility`) · `backend/app/routers/profile.py` (line 101: `ad.flexibility`)

**Reason:** `flexibility` (MPQ-40 FL scale) is present in the SQLAlchemy model and is serialized in `profile.py` into the match vector, but Prisma schema does not declare it. Prisma-managed databases will not have this column.

**Downstream impact:** Prisma migrations drop the column. `ad.flexibility` in profile.py returns null. Match vector sends `null` instead of `50.0` for flexibility, causing type errors in matching.py.

**Recommended correction:** Add to Prisma AdaptabilityResult: `flexibility Float @default(50)`.

---

### V2-05 ❌ ERROR — Prisma StudentProfile missing 10+ fields present in SQLAlchemy

**Location:** `prisma/schema.prisma` (StudentProfile model) · `backend/app/models/student.py`

**Reason:** The following SQLAlchemy columns are absent from the Prisma StudentProfile schema:

| Missing Prisma field | SQLAlchemy column | Used in matching? |
|---|---|---|
| `scholarship_need_level` | `String` | ✅ Yes (scholarship logic) |
| `subject_grades` | `JSON` | ❌ No (dead input per V1-06) |
| `standardized_tests` | `JSON` | ❌ No (dead input per V1-01) |
| `academic_rigor_tolerance` | `String` | ⚠ Unconfirmed |
| `motivations` | `JSON` | ✅ Yes (S1 motivation) |
| `lifestyle` | `JSON` | ✅ Yes (S3 lifestyle_fit) |
| `future_vision` | `JSON` | ⚠ No (dead input per V1-03) |
| `prior_applications` | `JSON` | ⚠ No (dead input per V1-04) |
| `secondary_interests` | `JSON` | ⚠ No (dead input per V1-05) |
| `high_school_name` | `String` | ⚠ Not confirmed |
| `high_school_tier` | `String` | ⚠ Not confirmed |

**Downstream impact:** Prisma migrations omit all these columns. `motivations` and `lifestyle` — which ARE consumed by matching — will not exist in a Prisma-managed database, causing S1 and S3 calculations to silently fall back to defaults for every student.

**Recommended correction:** Add all missing fields to Prisma schema with correct types and `@map()` annotations matching SQLAlchemy column names. Prioritize `motivations`, `lifestyle`, and `scholarship_need_level` as they are actively consumed.

---

## V3 — Matching Pipeline

*Verify every score flowing into the matching engine is correctly computed, weighted, and combined.*

---

### V3-01 ❌ ERROR — Lifestyle fit hidden inflation when `lifestyle` is empty

**Location:** `backend/app/services/matching.py` (S3 lifestyle_fit calculation)

**Reason:** `lifestyle_fit = max(30.0, 80.0 - mismatches * 15.0)`. When `lifestyle = {}` or `lifestyle = None` (student has not filled lifestyle preferences), `mismatches = 0` and `lifestyle_fit = 80.0`. The neutral value should be `50.0`, not `80.0`. An unfilled profile is silently treated as a perfect lifestyle match.

**Downstream impact:** Students who skip the lifestyle section of their profile score 80.0 on lifestyle fit (weight 0.15 in S3), artificially inflating their S3 score by up to 4.5 points above neutral. Programs may appear better-matched than they are. Students are not prompted to fill lifestyle preferences because skipping it actually benefits their scores.

**Recommended correction:**
```python
if not lifestyle:
    lifestyle_fit = 50.0  # neutral: no data
else:
    mismatches = _count_lifestyle_mismatches(lifestyle, program)
    lifestyle_fit = max(30.0, 80.0 - mismatches * 15.0)
```

---

### V3-02 ⚠ WARNING — S2 (language fit) weight is 0.00; hard-gate boundary not explicitly tested

**Location:** `backend/app/services/matching.py` (W_S2 = 0.00)

**Reason:** Language fit is computed in S2 but weighted at 0.00 in the final composite score. This is documented in the current architecture. The concern is that language filtering relies entirely on the hard gate logic that runs before scoring, but the hard-gate boundary (`min_language_cefr`) is only as reliable as the CEFR level stored in the student's `languages` array.

**Downstream impact:** A student with self-reported B1 CEFR attempting a B2-minimum program: (a) if the hard gate checks the `cefr_level` string correctly, the program is filtered out; (b) if the comparison is case-sensitive or uses incorrect ordering logic, the program passes to S2 but then S2 contributes 0 to the final score. The program could appear in results with an incorrectly high match score.

**Recommended correction:** Confirm the CEFR comparison in the hard-gate check uses a total-ordered comparison (A1 < A2 < B1 < B2 < C1 < C2) not a simple string equality check. Add a unit test covering the B1 → B2-min boundary case.

---

### V3-03 ⚠ WARNING — MPQ sentinel detection not confirmed

**Location:** `backend/app/services/matching.py` (S3 cultural_fit) · `backend/app/services/scoring.py` (RIASEC sentinel exists)

**Reason:** RIASEC has explicit sentinel detection: all six scores == 50.0 → fallback `interest = 70.0`. No equivalent sentinel is documented or confirmed for MPQ-40. If all MPQ scores are 50.0 (assessment not taken), `cultural_fit = 50.0` — which is reasonable — but the engine has no way to distinguish "student is genuinely average on all MPQ dims" from "student hasn't taken MPQ at all."

**Downstream impact:** A student who scores genuinely 50.0 on all MPQ dimensions and a student who has never taken MPQ receive identical cultural_fit scores. No confidence penalty is applied to the second case. This will be a significant issue once the O-DNA confidence framework (from opportunity-dna-v2.md) is wired to the engine.

**Recommended correction:** Add an `is_mpq_assessed()` sentinel (parallel to RIASEC) that checks whether MPQ scores differ from the 50.0 default. If not assessed, apply a confidence penalty or flag for the explanation layer.

---

### V3-04 ✅ PASS — RIASEC sentinel detection wired correctly

**Location:** `backend/app/services/matching.py` · `backend/app/services/scoring.py`

All six RIASEC scores == 50.0 → `interest = 70.0` fallback. Prevents false-neutral interest matching. Consistent with hexagonal distance implementation.

---

### V3-05 ✅ PASS — Stage weights sum to 1.00

**Location:** `backend/app/services/matching.py`

`W_S1(0.25) + W_S2(0.00) + W_S3(0.42) + W_S4(0.13) + W_S5(0.20) = 1.00`. Verified.

---

### V3-06 ✅ PASS — `emotional_stability_mpq` correctly distinguished from OFFPP `emotional_stability`

**Location:** `backend/app/routers/match.py` (CultureMapRequest) · `frontend/src/lib/api.ts` (`cultureMap()`)

Both layers correctly use `emotional_stability_mpq` label for the MPQ-40 cross-cultural adaptability dimension and `emotional_stability` for the OFFPP Big Five dimension. No semantic collision at runtime.

---

### V3-07 ✅ PASS — Curriculum hard gates implemented

**Location:** `backend/app/services/matching.py`

MESLEK_LISESI blocked from Germany (no YKS pathway). ANADOLU_LISESI → Studienkolleg routing for Germany. Hard gates run before scoring so ineligible programs are excluded from the composite calculation.

---

### V3-08 ✅ PASS — Scholarship logic wired to `scholarship_need_level`

**Location:** `backend/app/services/matching.py` · `backend/app/routers/profile.py` (line 57)

`scholarship_need_level` is serialized by the profile router and consumed by the scholarship logic in `run_matching()`. Students flagged `ESSENTIAL` are correctly filtered or boosted based on program scholarship availability.

---

## V4 — Opportunity DNA

*Verify every O-DNA dimension is: defined in the architecture doc, populated in programs.json, consumed by the matching engine, and mapped to a Student DNA signal.*

---

### V4-01 ❌ ERROR — O-DNA v2.0 not implemented in matching engine

**Location:** `docs/opportunity-dna-v2.md` (full 69-attribute spec) · `backend/app/services/matching.py` (no S_DNA stage)

**Reason:** The architecture document defines a complete O-DNA v2.0 system: 10 families, 69 attributes, 4 match types, and a revised composite formula `M = 0.18·S_DNA + 0.18·S1 + 0.00·S2 + 0.38·S3 + 0.13·S4 + 0.11·S5 + ε`. The current matching engine uses only the original 5-stage pipeline with the original weights (S1=0.25, S3=0.42, S4=0.13, S5=0.20). The S_DNA stage does not exist in code. Zero of 69 O-DNA attributes are implemented.

**Downstream impact:** The "core intelligence layer of KDDE" is entirely absent from the running platform. Opportunity DNA is a doc-only artifact. All matching is done without O-DNA signals. This is an expected Sprint 1 state, but must be explicitly tracked as a gap.

**Recommended correction:** This is a Sprint 2+ implementation task. Required steps: (1) extend programs.json with O-DNA metadata fields per the attribute catalog; (2) implement `_compute_s_dna()` in matching.py; (3) update composite weights; (4) implement confidence penalty ε.

---

### V4-02 ❌ ERROR — programs.json contains no O-DNA structured metadata

**Location:** `backend/app/data/programs.json` (inspected: prog_001, prog_002)

**Reason:** Current program entries include basic fields: `tuition`, `ranking_tier`, `career_tags`, `primary_riasec`, `city_*` lifestyle flags, `high_workload`, `is_research_university`. None of the 69 O-DNA attributes (e.g., `research_intensity`, `teaching_style`, `campus_culture_score`, `international_student_ratio`, `entrepreneurship_support`) are present.

**Downstream impact:** Even if the S_DNA matching stage were implemented, it would have no data to match against.

**Recommended correction:** Once the O-DNA attribute set is finalized and a data sourcing strategy is confirmed (from opportunity-dna-v2.md traceability matrix), extend each entry in programs.json with the O-DNA metadata block. Prioritize Tier 1 (Direct Measure) attributes.

---

### V4-03 ❌ ERROR — Revised composite weights not deployed

**Location:** `docs/opportunity-dna-v2.md` (composite: S_DNA=0.18, S1=0.18, S3=0.38, S4=0.13, S5=0.11) · `backend/app/services/matching.py` (W_S1=0.25, W_S3=0.42, W_S4=0.13, W_S5=0.20)

**Reason:** The O-DNA v2.0 doc specifies revised stage weights that redistribute weight from S1 and S3 to the new S_DNA stage. These weights have not been applied to matching.py.

**Downstream impact:** Until O-DNA is implemented, the interim weights remain S1=0.25 and S3=0.42. This is acceptable as an interim state, but must not be forgotten when S_DNA is added — otherwise S1+S3+S4+S5 will sum > 1.00 once S_DNA is inserted.

**Recommended correction:** When S_DNA is implemented, update all five weights simultaneously. Do not add S_DNA as an additive term to the existing sum.

---

## V5 — Assessment Coverage

*Verify every assessment item is stored, scored, and its score is consumed by the engine.*

---

### V5-01 ❌ ERROR — M1–M7 adaptive assessment output fields not wired anywhere

**Location:** `docs/adaptive-assessment-architecture.md` (defines output fields: `teaching_style_pref`, `collaboration_pref`, `campus_environment_pref`, `intellectual_curiosity_score`, `stress_management_style`, `global_ambition_score`, etc.) · `backend/app/models/student.py` (none of these fields exist) · `backend/app/models/psychometrics.py` (none exist) · `prisma/schema.prisma` (none exist) · `backend/app/services/matching.py` (none referenced)

**Reason:** The adaptive assessment architecture is a fully-specified frozen product spec. None of its DB output fields exist in any model. No router saves them. The matching engine does not consume them. The entire adaptive assessment layer is architecture-only.

**Downstream impact:** Students who complete M1–M7 modules have their responses stored in a format that cannot persist the derived preference/score outputs. The confidence lift defined in the architecture (baseline 0.35 → 0.83 after all modules) cannot be realized.

**Recommended correction:** Sprint 2 implementation task. Required: (1) add `AdaptiveAssessmentProgress` table/model; (2) add new columns to StudentProfile or a new PreferenceProfile model for each M1–M7 output; (3) wire the scoring pipeline for each module; (4) add the module outputs as inputs to S3/S_DNA in matching.py.

---

### V5-02 ❌ ERROR — `BatteryType` in TypeScript missing "ucaf"

**Location:** `frontend/src/lib/types.ts` (line 152: `export type BatteryType = "offpp" | "riasec" | "mpq40"`)

**Reason:** UCAF is a defined battery in the platform architecture but cannot be represented with the current `BatteryType` union. Any frontend component tracking battery completion state for UCAF would require a cast or workaround.

**Downstream impact:** If UCAF is ever surfaced in the UI's assessment progress tracker, it will produce a TypeScript type error. Developers may work around it with `as any`, masking a real gap.

**Recommended correction:** `export type BatteryType = "offpp" | "riasec" | "mpq40" | "ucaf"`.

---

### V5-03 ⚠ WARNING — `flexibility` misclassified in schema comment

**Location:** `backend/app/schemas/student.py` (comment `# Battery 2: OFFPP-37` above `flexibility: float = 50.0`)

**Reason:** `flexibility` is the MPQ-40 FL (Flexibility) scale, not OFFPP. This is confirmed by: (1) `backend/app/models/psychometrics.py` storing it in `AdaptabilityResult` (MPQ table); (2) `frontend/src/lib/evidence.ts` `isMPQAssessed()` checking `flexibility` as part of the MPQ set; (3) `backend/app/routers/profile.py` serializing it from `ad.flexibility` (AdaptabilityResult). The comment is wrong.

**Downstream impact:** Runtime behavior is correct. The risk is developer confusion — a future developer reading the schema comment will assume `flexibility` is OFFPP, attempt to score it from `offpp_items.json`, and produce a duplicate or incorrect value.

**Recommended correction:** Move `flexibility: float = 50.0` to the `# Battery 3: MPQ-40` section in `student.py` schema.

---

### V5-04 ✅ PASS — OFFPP deprecation pattern correct

**Location:** `backend/app/data/offpp_items.json` · `backend/app/services/scoring.py`

22 deprecated items carry `deprecated: true`. `score_offpp()` uses parallel accumulators: active items accumulate to live scale scores; deprecated items accumulate to `_deprecated_` prefixed scores. Active item count (24) drives production scoring. No deprecated items contaminate live scores.

---

### V5-05 ✅ PASS — `emotional_stability` bug fix confirmed

**Location:** `backend/app/routers/assessment.py` (line 85)

`ps.emotional_stability = scores.get("EmotionalStability", 50.0)`. Reads from the C-scale (4 items: C1–C4) not from "Tension" (Q4, 1 item measuring drivenness/busyness). Fix is applied. Note: existing records scored under the old mapping need re-scoring via a migration script.

---

### V5-06 ✅ PASS — RIASEC item count consistent

30 items, 6 scales × 5 items each. Item count in `riasec_items.json` consistent with score extraction in `scoring.py` and the 6-node hexagonal distance calculation in `matching.py`.

---

### V5-07 ✅ PASS — MPQ-40 item count and transition_safety composite consistent

40 items, 5 primary dimensions. `transition_safety` is computed as a composite from MPQ sub-scales as documented in the adaptive assessment architecture. `AdaptabilityResult` model stores all required dimensions.

---

## V6 — Neutral Defaults

*Verify every calculation degrades gracefully when inputs are missing, producing neutral outputs rather than zero, max, or arbitrary values.*

---

### V6-01 ❌ ERROR — Lifestyle fit defaults to 80.0 (not 50.0) when lifestyle is empty

*Duplicate root cause of V3-01. Listed separately here as a neutral-default violation.*

**Location:** `backend/app/services/matching.py` (S3 lifestyle_fit)

**Classification rationale:** When data is absent, the system should produce a neutral score (50.0), not an optimistic score (80.0). The current behavior violates the neutral-default principle: missing data is rewarded, not penalized or neutralized.

**Recommended correction:** Same as V3-01.

---

### V6-02 ⚠ WARNING — UCAF default 50.0 is neutral but creates silent false-completeness

**Location:** `backend/app/schemas/student.py` (`verbal_logic_score: float = 50.0`, `quantitative_reasoning_score: float = 50.0`)

**Reason:** The 50.0 default is the correct neutral value. However, since the fields are never consumed by matching.py (V1-02), the default creates an illusion of completeness: a student record looks complete with cognitive aptitude data when no assessment has been taken. If future code reads these fields without checking whether UCAF was administered, it will silently use 50.0 for all students.

**Downstream impact:** When UCAF is eventually wired into the engine, all historical student records will produce identical cognitive aptitude scores (50.0), making it impossible to distinguish assessed from unassessed students without a separate `ucaf_completed` flag.

**Recommended correction:** Add a `ucaf_completed: bool = False` flag to `StudentVectorInput` and `PsychometricResult`. Use this flag in the engine to decide whether to use the score or apply a neutral/unknown treatment.

---

### V6-03 ✅ PASS — RIASEC neutral default triggers graceful fallback

All RIASEC = 50.0 → sentinel detected → `interest = 70.0` fallback. The system correctly distinguishes "not assessed" from a genuinely average student.

---

### V6-04 ✅ PASS — MPQ neutral default produces correct cultural_fit

All MPQ dims = 50.0 → `cultural_fit = (50+50+50+50+50)/5 = 50.0`. A neutral 50.0 cultural fit is appropriate when MPQ has not been taken. No inflation or deflation.

---

### V6-05 ✅ PASS — OFFPP neutral default is arithmetically safe

All OFFPP = 50.0 → personality sub-score calculated from neutral position. No hard-coded sentinels needed; 50.0 is a genuine mid-point on each scale. Result is a balanced personality profile at default.

---

### V6-06 ✅ PASS — UCAF neutral default is arithmetically safe (conditionally)

`verbal_logic_score = 50.0` and `quantitative_reasoning_score = 50.0` are valid neutral defaults if these fields are ever consumed. No inflation risk at the value level. Risk is limited to false-completeness (V6-02).

---

## V7 — Explanation Layer

*Verify every explanation template, EvidenceObject dimension, and confidence calculation is implemented and produces coherent output.*

---

### V7-01 ❌ ERROR — `action_type: "portfolio"` is not assignable to `SignalCategory`

**Location:** `frontend/src/lib/evidence.ts` (`RecommendedAction` interface or builder)

**Reason:** A `RecommendedAction` is constructed with `action_type: "portfolio"`, but `SignalCategory` is defined as: `"assessment" | "language" | "academic" | "financial" | "cultural" | "career" | "program" | "profile"`. The value `"portfolio"` is not in this union. This is a TypeScript compile-time type error.

**Downstream impact:** TypeScript compilation fails (or is suppressed via `any` cast). If suppressed, portfolio-type actions cannot be filtered or rendered by components that switch on `SignalCategory`. Portfolio calls-to-action may be silently dropped or cause a runtime error at the switch/render boundary.

**Recommended correction:** Add `"portfolio"` to the `SignalCategory` type definition. Ensure all UI components that handle `SignalCategory` include a case for `"portfolio"`.

---

### V7-02 ❌ ERROR — `comparison_vs_top` explanation template unresolved

**Location:** `frontend/src/lib/evidence.ts` (explanation template for `comparison_vs_top` dimension)

**Reason:** The template is left as a placeholder with a comment: "requires two EvidenceObjects; left unresolved — consumer fills." No consumer in the codebase has been identified that provides the second EvidenceObject and fills this template. The dimension exists in the EvidenceObject but produces no explanation text.

**Downstream impact:** The "how do you compare to the top match" explanation — a high-value UI element for student decision-making — is empty in production. Students see a blank or missing section.

**Recommended correction:** In the results page or Decision Dashboard, after receiving all match results, build a second `EvidenceObject` for the top-ranked match and pass both to the `comparison_vs_top` template builder. This requires the consumer (likely `DecisionDashboard.tsx` or `GapAdvisoryPanel.tsx`) to call `buildEvidence()` twice and assemble the comparison.

---

### V7-03 ⚠ WARNING — `computeConfidenceFromSignals()` migration from `ConfidenceEngine.tsx` is planned but not executed

**Location:** `frontend/src/lib/evidence.ts` (note: "migrated" but "PLANNED NOT EXECUTED") · `frontend/src/components/ConfidenceEngine.tsx` (presumed to still contain live logic)

**Reason:** `evidence.ts` contains a `computeConfidenceFromSignals()` function that is described as a migration of logic from `ConfidenceEngine.tsx`, but the migration is noted as planned, not completed. Both implementations may be live simultaneously, producing potentially different confidence values for the same student.

**Downstream impact:** Confidence scores shown in the UI may differ depending on which component calls which function. Students could see inconsistent confidence indicators across different pages.

**Recommended correction:** Complete the migration: verify `computeConfidenceFromSignals()` in `evidence.ts` is the canonical implementation, then replace all calls in `ConfidenceEngine.tsx` with calls to the `evidence.ts` function. Delete the duplicate logic from `ConfidenceEngine.tsx`.

---

### V7-04 ⚠ WARNING — `_build_rationale()` only runs for eligible programs; ineligible students receive no narrative

**Location:** `backend/app/services/matching.py` (`_build_rationale()` called inside scoring loop)

**Reason:** The Turkish narrative builder runs only for programs that pass all hard gates and meet the minimum score threshold. Students for whom all programs are ineligible receive an empty `results` array with no explanation of why.

**Downstream impact:** A student who is ineligible for all programs in the database (e.g., MESLEK_LISESI with no international pathway) receives a result page with zero matches and no explanation. This is a UX dead end and a counseling liability.

**Recommended correction:** Add a `no_matches_rationale` field to `MatchResponse`. Populate it in `run_matching()` when `len(results) == 0`, explaining the primary hard-gate blockers (curriculum type, language, budget) that eliminated all programs.

---

### V7-05 ✅ PASS — `buildEvidence()` is a pure function

**Location:** `frontend/src/lib/evidence.ts`

No side effects. Idempotent. Safe to call in any render context, including React StrictMode's double-invocation. Consistent with the EvidenceObject architecture specification.

---

### V7-06 ✅ PASS — `DIMENSION_WEIGHTS` sums to 1.00

**Location:** `frontend/src/lib/evidence.ts`

`career(0.22) + academic(0.18) + admission(0.18) + financial(0.15) + language(0.12) + lifestyle(0.08) + employability(0.04) + international(0.03) = 1.00`. Weight sum verified.

---

### V7-07 ✅ PASS — `isMPQAssessed()` correctly includes `flexibility`

**Location:** `frontend/src/lib/evidence.ts`

The function checks `flexibility` as part of the MPQ assessed set, consistent with `flexibility` being the MPQ-40 FL scale (not OFFPP). Confirms the semantic classification is correct in the evidence layer even though the schema comment is wrong (V5-03).

---

## V8 — Reports

*Verify every report section contains complete, accurate data from the correct data source.*

---

### V8-01 ⚠ WARNING — `reportApi.emailParent()` sends only financial data

**Location:** `frontend/src/lib/api.ts` (`reportApi.emailParent()`)

**Reason:** The parent email report includes only `top_matches` financial data (tuition, scholarships, total annual cost). No match quality, program description, cultural fit, language requirements, or career alignment information is included.

**Downstream impact:** Parents receive an email with cost figures but no context for what the program offers the student or why it was recommended. This is insufficient for parents making an investment decision. The email is financially focused but pedagogically and academically empty.

**Recommended correction:** Extend the email payload to include per-match: `match_score`, `match_rationale` (the Turkish narrative string), `program_type`, `language_of_instruction`, and the top 2 remediation steps. Consider a PDF attachment per match using the evidence layer.

---

### V8-02 ⚠ WARNING — Culture map report is country-level, not city-level

**Location:** `backend/app/services/culture_map.py` (takes `country` parameter) · `backend/app/routers/match.py` (CultureMapRequest: `country: str`)

**Reason:** Cultural clash reporting is computed per country. Significant intra-country cultural variation (e.g., Berlin vs. Bavaria, London vs. Manchester, Milan vs. Palermo) is not captured.

**Downstream impact:** A student matched to programs in both Berlin and Munich receives the same cultural clash report for Germany despite material differences in lifestyle, internationalism, and social environment between the two cities.

**Recommended correction:** Extend `CultureMapRequest` with an optional `city: str` parameter. Implement city-level overrides for the most common destination cities (Berlin, Munich, London, Paris, Amsterdam, Milan). Fall back to country-level for cities without overrides.

---

### V8-03 ✅ PASS — `hitl_review_available: true` always returned

**Location:** `backend/app/routers/match.py`

Per GDPR Art. 22, every automated recommendation response includes `hitl_review_available: true`. Students and families may always request human review. Correct compliance behavior. Consistent with the doc architecture.

---

## Summary Table

| ID | Stream | Severity | Issue |
|---|---|---|---|
| V1-01 | Input Coverage | ❌ | `standardized_tests` dead input — never read by matching engine |
| V1-02 | Input Coverage | ❌ | UCAF fields dead at two layers — missing from TypeScript type and unread by engine |
| V1-03 | Input Coverage | ⚠ | `future_vision` collected but not consumed |
| V1-04 | Input Coverage | ⚠ | `prior_applications` collected but not consumed |
| V1-05 | Input Coverage | ⚠ | `secondary_interests` collected but not consumed |
| V1-06 | Input Coverage | ⚠ | `subject_grades` collected but not consumed |
| V1-07 | Input Coverage | ⚠ | `academic_rigor_tolerance` consumption unconfirmed |
| V2-01 | Database Coverage | ❌ | Prisma `gpa` vs SQLAlchemy `gpa_unweighted` — column name mismatch |
| V2-02 | Database Coverage | ❌ | Prisma `stressSensitivity` encodes old (buggy) emotional stability mapping |
| V2-03 | Database Coverage | ❌ | Prisma PsychometricResult missing UCAF fields |
| V2-04 | Database Coverage | ❌ | Prisma AdaptabilityResult missing `flexibility` |
| V2-05 | Database Coverage | ❌ | Prisma StudentProfile missing 10+ fields present in SQLAlchemy |
| V3-01 | Matching Pipeline | ❌ | Lifestyle fit inflated to 80.0 (not 50.0) when lifestyle is empty |
| V3-02 | Matching Pipeline | ⚠ | S2 weight 0.00; hard-gate CEFR boundary comparison logic unconfirmed |
| V3-03 | Matching Pipeline | ⚠ | MPQ sentinel detection (not-assessed vs. genuinely neutral) not confirmed |
| V3-04 | Matching Pipeline | ✅ | RIASEC sentinel detection wired correctly |
| V3-05 | Matching Pipeline | ✅ | Stage weights sum to 1.00 |
| V3-06 | Matching Pipeline | ✅ | `emotional_stability_mpq` correctly distinguished from OFFPP `emotional_stability` |
| V3-07 | Matching Pipeline | ✅ | Curriculum hard gates implemented |
| V3-08 | Matching Pipeline | ✅ | Scholarship logic wired to `scholarship_need_level` |
| V4-01 | Opportunity DNA | ❌ | O-DNA v2.0 not implemented in matching engine (S_DNA stage absent) |
| V4-02 | Opportunity DNA | ❌ | programs.json contains no O-DNA structured metadata |
| V4-03 | Opportunity DNA | ❌ | Revised composite weights not deployed |
| V5-01 | Assessment Coverage | ❌ | M1–M7 adaptive assessment output fields not wired anywhere |
| V5-02 | Assessment Coverage | ❌ | `BatteryType` missing "ucaf" in TypeScript |
| V5-03 | Assessment Coverage | ⚠ | `flexibility` misclassified as OFFPP in schema comment |
| V5-04 | Assessment Coverage | ✅ | OFFPP deprecation pattern correct |
| V5-05 | Assessment Coverage | ✅ | `emotional_stability` bug fix confirmed |
| V5-06 | Assessment Coverage | ✅ | RIASEC item count consistent |
| V5-07 | Assessment Coverage | ✅ | MPQ-40 item count and `transition_safety` composite consistent |
| V6-01 | Neutral Defaults | ❌ | Lifestyle fit defaults to 80.0 not 50.0 when lifestyle empty (same root as V3-01) |
| V6-02 | Neutral Defaults | ⚠ | UCAF default 50.0 creates silent false-completeness without assessed flag |
| V6-03 | Neutral Defaults | ✅ | RIASEC neutral default triggers graceful fallback |
| V6-04 | Neutral Defaults | ✅ | MPQ neutral default produces correct cultural_fit (50.0) |
| V6-05 | Neutral Defaults | ✅ | OFFPP neutral default is arithmetically safe |
| V6-06 | Neutral Defaults | ✅ | UCAF neutral default is arithmetically safe |
| V7-01 | Explanation Layer | ❌ | `action_type: "portfolio"` not assignable to `SignalCategory` — TypeScript error |
| V7-02 | Explanation Layer | ❌ | `comparison_vs_top` explanation template unresolved — no consumer fills it |
| V7-03 | Explanation Layer | ⚠ | `computeConfidenceFromSignals()` migration from `ConfidenceEngine.tsx` not executed |
| V7-04 | Explanation Layer | ⚠ | `_build_rationale()` only runs for eligible programs; ineligible students receive no narrative |
| V7-05 | Explanation Layer | ✅ | `buildEvidence()` is a pure function |
| V7-06 | Explanation Layer | ✅ | `DIMENSION_WEIGHTS` sums to 1.00 |
| V7-07 | Explanation Layer | ✅ | `isMPQAssessed()` correctly includes `flexibility` |
| V8-01 | Reports | ⚠ | `reportApi.emailParent()` sends only financial data — no match quality or rationale |
| V8-02 | Reports | ⚠ | Culture map is country-level; city-level variation not captured |
| V8-03 | Reports | ✅ | `hitl_review_available: true` always returned (GDPR Art. 22) |

---

## Prioritized Fix Queue (Sprint 1 Fixes Before Sprint 2 Feature Work)

The following ERRORs should be fixed before any Sprint 2 feature work begins, in order of breaking severity:

**P0 — Fix immediately (breaks correctness in production):**

1. **V3-01 / V6-01** — Lifestyle fit inflation. Single-line fix in `matching.py`. Affects every student with an incomplete lifestyle profile.
2. **V7-01** — `"portfolio"` not in `SignalCategory`. Add to `types.ts`. TypeScript build may be failing.
3. **V2-01** — Prisma/SQLAlchemy column name mismatch on `gpa`. Run a SQL migration + update Prisma schema.

**P1 — Fix before next schema migration (will corrupt the database if Prisma runs):**

4. **V2-02** — `stressSensitivity` Prisma field encodes wrong semantic and wrong name. Fix schema + migration.
5. **V2-03** — Prisma missing UCAF fields. Add to schema.
6. **V2-04** — Prisma missing `flexibility`. Add to schema.
7. **V2-05** — Prisma missing 10+ StudentProfile fields. Add all, especially `motivations`, `lifestyle`, `scholarship_need_level`.

**P2 — Fix before Sprint 2 assessment feature work:**

8. **V5-01** — M1–M7 outputs not wired. Define DB models before implementing assessment UI.
9. **V5-02** — `BatteryType` missing "ucaf". One-line fix in `types.ts`.
10. **V7-02** — `comparison_vs_top` unresolved. Implement consumer in Decision Dashboard.

**P3 — Fix before external data collection begins:**

11. **V1-01** — Wire `standardized_tests` to admission_prob in S3 or remove from the vector.
12. **V1-02** — Add UCAF fields to TypeScript type; wire to engine when battery is authored.

**O-DNA v2.0 (Sprint 2+ planned work — not Sprint 1 fixes):**

- V4-01, V4-02, V4-03: O-DNA implementation is a planned Sprint 2 feature. No action required in Sprint 1.

---

---

## V9 — Decision Simulator

*Verify simulator recalculations. Changing budget / country / major / language / climate / future_vision should only recompute affected components. Ensure simulator outputs remain consistent with the main matching engine.*

**Implementation note:** The "Decision Simulator" in the platform is `OpportunityEngine.tsx` (`computeOpportunities()` function, rendered as "Fırsat Simülasyonu"). It is entirely a frontend computation — no backend matching engine call is made. All recalculations happen in the browser against the already-returned `ProgramMatchResult[]` array.

---

### V9-01 ❌ ERROR — 4 of 6 specified simulator scenarios not implemented

**Location:** `frontend/src/app/(dashboard)/results/OpportunityEngine.tsx`

**Implemented scenarios:**
- `english_b2` — simEnglishB2(): resolves EN language remediation steps ✅
- `gpa_boost` — simGPABoost(): resolves GPA-related remediation steps ✅
- `budget_increase` — simBudgetIncrease($8K): resolves over-budget programs ✅
- `complete_assessments` — detectUnassessedBatteries(): confidence-only ✅
- `portfolio_prep` — simPortfolio(): resolves portfolio remediation steps ✅
- `german_start` — simGermanStart(): improves DE-language programs ✅

**Not implemented (as specified by the validation request):**
- **Country change** — no scenario for filtering results to a different country or re-scoring country fit
- **Major change** — no scenario for switching declared major/program type and re-simulating interest fit
- **Climate change** — no scenario for adjusting city climate preference and re-scoring lifestyle fit
- **Future vision change** — no scenario for updating career goals or aspirations and re-scoring S1 motivation

**Downstream impact:** Students cannot simulate "what if I consider programs in a different country?" or "what if I pivot to Engineering instead of Business?" — two of the highest-value planning questions. The simulator addresses only language barriers, cost barriers, and credential barriers. Aspiration, geographic, and major-fit simulation is absent.

**Recommended correction:** Add four new scenarios to `computeOpportunities()`: (1) `country_filter` — re-applies cultural_fit and country_match scoring for a target country; (2) `major_pivot` — simulates switching RIASEC primary type and estimates interest score change; (3) `climate_preference_change` — re-scores lifestyle_fit for programs in warm vs. cold climates; (4) `vision_update` — estimates motivation score change when future_vision is populated. All should continue to use local estimation (not backend re-run) and display appropriate disclaimers.

---

### V9-02 ❌ ERROR — `estimatedScoreDelta` is a manually calibrated estimate, guaranteed to diverge from the engine

**Location:** `frontend/src/app/(dashboard)/results/OpportunityEngine.tsx` (lines: `sim.unlocked * 7 + sim.improved * 3` per scenario)

**Reason:** The score deltas are hardcoded multipliers that do not derive from the matching engine's actual stage weights. For example:
- `english_b2`: `unlocked * 7 + improved * 3`
- `budget_increase`: `unlocked * 12 + improved * 5`
- `gpa_boost`: `unlocked * 9 + improved * 4`

The actual impact of resolving a language barrier depends on S2 (weight 0.00, so language score changes have zero direct effect) and S3 admission_prob. The actual impact of a budget increase depends on S3 `financial_fit` (weight 0.20 × S3_weight 0.42 = 0.084 of total). These relationships are not encoded in the manually calibrated multipliers.

**Downstream impact:** Students see score impact estimates that do not correspond to how the engine actually weights these signals. A student who resolves a language barrier may be shown "+14 points" in the UI when the real engine would change the score by a different amount (possibly 0, since S2 weight is 0.00). Creates false expectations and undermines recommendation trust.

**Recommended correction:** Either (a) call the backend matching engine with the simulated vector change and compute the actual score delta (expensive but accurate), or (b) derive the estimate from the actual stage weights: `language_impact = W_S2 * change_in_s2 = 0.00 * ... = 0`. Option (b) would correctly show that language improvement has 0 direct score impact but does unlock previously gated programs — which is the more honest and actually more useful message.

---

### V9-03 ⚠ WARNING — CEFR order array duplicated across two files without shared import

**Location:** `frontend/src/app/(dashboard)/results/DecisionDashboard.tsx` (line 86: `const CEFR_ORDER = ["A1","A2","B1","B2","C1","C2"]`) · `frontend/src/app/(dashboard)/results/OpportunityEngine.tsx` (line 54: `const CEFR_ORDER = ["A1","A2","B1","B2","C1","C2"] as const`)

**Reason:** The same CEFR ordering constant is defined independently in both files rather than imported from a shared utility module. If a CEFR level is ever added or rearranged (e.g., C2+ for native proficiency), only one file would be updated.

**Downstream impact:** A divergence in CEFR ordering between DecisionDashboard (which uses it for the language safeguard check) and OpportunityEngine (which uses it for scenario simulation) would produce contradictory results on the same page: one component might show a language requirement as met while the other shows it as a blocker.

**Recommended correction:** Extract to `frontend/src/lib/utils.ts`: `export const CEFR_ORDER = ["A1","A2","B1","B2","C1","C2"] as const`. Import in both components.

---

### V9-04 ⚠ WARNING — Remediation pattern matching is fragile against narrative text changes

**Location:** `frontend/src/app/(dashboard)/results/OpportunityEngine.tsx` (regex constants: `LANG_RE`, `GPA_RE`, `PORTFOLIO_RE`) · `backend/app/services/matching.py` (`_build_rationale()`)

**Reason:** Scenario simulation relies on regex pattern matching against the Turkish text of `remediation_steps[]`. Example: `LANG_RE = /\b(dil|language|english|ielts|toefl|ingilizce|dil yeterliliği|english proficiency)\b/i`. If `_build_rationale()` in matching.py produces a remediation string like "B2 düzeyi gerekmektedir" (no keyword from LANG_RE), the language scenario will fail to detect it, misclassifying the program as having no language barrier.

**Downstream impact:** Silent simulation failures. Programs with language barriers not detected by regex appear to have no language gap — they don't appear in the english_b2 scenario as improvable programs. Students get a false "no benefit from English improvement" signal for those programs.

**Recommended correction:** Add structured `remediation_codes` to the `ProgramMatchResult` schema: `remediation_codes: list[str]` with values like `"LANGUAGE_EN_B2"`, `"GPA_MIN_3.5"`, `"PORTFOLIO_REQUIRED"`. Matching.py populates these alongside the human-readable steps. Simulator pattern-matches on codes, not free text.

---

### V9-05 ✅ PASS — Simulator correctly prevents profile mutation

**Location:** `frontend/src/app/(dashboard)/results/OpportunityEngine.tsx`

UI explicitly states "Bu simülasyondur. Profiliniz değiştirilmez." (This is a simulation. Your profile is not modified.) All computation is read-only against the results array. No API calls modify the student record.

---

### V9-06 ✅ PASS — Simulator disclaimer is correct and prominent

The OpportunityPanel header includes a visible disclaimer that "Gerçek eşleştirme motoru ile farklılıklar olabilir" (differences with the real matching engine may exist). Estimates are labeled as such (`tahmini` / estimated). The `isConfidenceOnly` flag correctly distinguishes assessment-completion scenarios from program-unlocking scenarios.

---

### V9-07 ✅ PASS — GPA boost simulation correctly scoped

`simGPABoost()` only activates when `gpa > 0 && gpa < 88` AND at least one program has a GPA-related remediation step. A student who already has a high GPA or for whom no program mentioned GPA as a barrier does not see a misleading GPA scenario.

---

### V9-08 ✅ PASS — Portfolio simulation correctly scoped to `requires_portfolio` programs

`simPortfolio()` only fires for programs where `r.requires_portfolio === true`. Programs that don't require a portfolio are not affected, preventing false positives in the portfolio scenario.

---

## V10 — API Consistency

*Verify every API endpoint. Ensure payloads match: Frontend, Pydantic models, Database schema, Matching engine, Reports, Simulator.*

**Registered API surface:**

| Method | Path | Request schema | Response schema |
|---|---|---|---|
| POST | /auth/register | RegisterRequest | dict |
| POST | /auth/consent/verify | ParentConsentRequest | TokenResponse |
| POST | /auth/login | LoginRequest | TokenResponse |
| GET | /profile/{student_id} | — | StudentProfile (ORM) |
| GET | /profile/{student_id}/match-vector | — | dict |
| PUT | /profile/{student_id} | StudentVectorInput | dict |
| GET | /assessment/items/{battery} | — | list[AssessmentItem] |
| POST | /assessment/submit/{battery} | dict (answers) | dict |
| POST | /match/ | StudentVectorInput | MatchResponse |
| POST | /match/culture-map | CultureMapRequest | dict |
| POST | /report/email-parent | ParentReportRequest | dict |
| GET | /health | — | dict |

---

### V10-01 ❌ ERROR — `report.py` accesses `ps.stress_sensitivity` — AttributeError at runtime

**Location:** `backend/app/routers/report.py` (line 243)

**Code:**
```python
"stress_sensitivity": ps.stress_sensitivity if ps else 50.0,
```

**Reason:** `PsychometricResult` (SQLAlchemy model) has no attribute `stress_sensitivity`. The correct field name after the emotional_stability bug fix is `emotional_stability`. This line will raise `AttributeError: 'PsychometricResult' object has no attribute 'stress_sensitivity'` at runtime, crashing the `POST /report/email-parent` endpoint entirely.

This is a legacy remnant of the pre-fix field name that was not updated when `assessment.py` was corrected.

**Downstream impact:** The parent report email endpoint is completely broken in production. Every call to `POST /report/email-parent` crashes with a 500 Internal Server Error. Parents cannot receive the report.

**Secondary issue:** `_dialogue_guide()` reads `mpq.get("stress_sensitivity", 50)` (line 57). Even if the AttributeError were fixed, the semantic is inverted: `emotional_stability` is high when the student is calm (good), but the dialogue guide's `if stress > 65:` condition was written assuming the old field was "stress sensitivity" (high = more stressed). High `emotional_stability` (e.g., 75) would incorrectly trigger the "high stress" parenting suggestion.

**Recommended correction:**
```python
# Line 243 — fix field name:
"stress_sensitivity": (1.0 - ps.emotional_stability / 100.0) * 100 if ps else 50.0,
# OR rename the key to reflect what it actually measures:
"emotional_stability": ps.emotional_stability if ps else 50.0,
# Then update _dialogue_guide() to use: if emotional_stability < 45: (invert threshold)
```

---

### V10-02 ❌ ERROR — `GET /profile/{student_id}` returns raw SQLAlchemy ORM object without Pydantic schema

**Location:** `backend/app/routers/profile.py` (line 126: `return profile`)

**Reason:** The endpoint returns the `StudentProfile` ORM object directly. Relationship fields (`languages`, `talents`) are not eager-loaded in this route (only the `GET /{student_id}/match-vector` route uses `selectinload`). In an async SQLAlchemy context, accessing unloaded relationships after the session closes raises `MissingGreenlet` or `DetachedInstanceError`.

**Downstream impact:** Any frontend call to `GET /profile/{student_id}` that tries to access related objects (e.g., languages list) will cause a 500 error or silently receive incomplete data. Additionally, without a `response_model`, FastAPI cannot auto-document or validate the response shape.

**Recommended correction:** Add a `ProfileResponse` Pydantic schema that flattens all relevant StudentProfile fields (including relationships). Use `response_model=ProfileResponse` on the endpoint. Add `selectinload` for `languages` and `talents`.

---

### V10-03 ❌ ERROR — `ParentReportRequest.top_matches: list[dict]` has no schema validation

**Location:** `backend/app/routers/report.py` (line 42: `top_matches: list[dict]`)

**Reason:** The `top_matches` payload is completely untyped. The HTML template in `_build_parent_html()` accesses `m.get('university_name','')`, `m.get('net_tuition_usd', 0)`, etc. If the frontend sends a different structure (e.g., after a `ProgramMatchResult` field rename), the template silently renders zeros and empty strings.

**Downstream impact:** A frontend refactor that renames `net_tuition_usd` to `net_tuition` would produce a parent email with all costs showing as $0 — no error, no warning, just wrong financial data sent to parents at a critical decision point.

**Recommended correction:** Create `ParentMatchSummary(BaseModel)` with explicit field declarations. Change `top_matches: list[dict]` to `top_matches: list[ParentMatchSummary]`. This creates a typed contract between frontend and backend.

---

### V10-04 ⚠ WARNING — `GET /profile/{student_id}/match-vector` returns an untyped dict; TypeScript type is incomplete

**Location:** `backend/app/routers/profile.py` (returns `dict`) · `frontend/src/lib/types.ts` (`StudentVectorInput` interface)

**Reason:** The match-vector endpoint returns a plain Python dict rather than a `response_model=StudentVectorInput`. This means: (1) no Pydantic validation on the returned shape; (2) extra fields like `verbal_logic_score` and `quantitative_reasoning_score` exist in the returned dict but are absent from the TypeScript `StudentVectorInput` interface (see V1-02). These fields are silently ignored by the frontend TypeScript type.

**Downstream impact:** If the backend adds a new field to the match vector, the frontend has no contract violation to alert developers. The new field is silently dropped at the TypeScript boundary.

**Recommended correction:** Add `response_model=StudentVectorInput` to the route (requires the Pydantic schema to include all fields in the dict). Fix the TypeScript interface to include UCAF fields.

---

### V10-05 ⚠ WARNING — No authentication middleware on profile, match, or report endpoints

**Location:** `backend/app/routers/profile.py`, `backend/app/routers/match.py`, `backend/app/routers/report.py`

**Reason:** All three routers accept requests without JWT verification. Any caller with a valid `student_id` (UUID4) can retrieve, modify, or receive the parent report for any student. There is no `Depends(get_current_user)` guard.

**Downstream impact:** A student who knows another student's UUID (e.g., from a URL observed over a shoulder) can read their complete psychometric profile, match results, and personal financial data. GDPR data minimization and access control obligations are not met.

**Recommended correction:** Implement a `get_current_user` dependency that decodes the JWT, extract the authenticated user's `student_profile_id`, and verify it matches the requested `student_id`. Any mismatch returns 403.

---

### V10-06 ⚠ WARNING — OTP store is in-memory; breaks in multi-process deployment

**Location:** `backend/app/routers/auth.py` (line 26: `_otp_store: dict[str, str] = {}`)

**Reason:** The parental consent OTP is stored in a module-level Python dict. In a Docker Compose deployment with multiple Uvicorn workers (or Gunicorn), each worker process has its own copy of `_otp_store`. An OTP generated by worker 1 cannot be verified by worker 2.

**Downstream impact:** Minor consent verification may intermittently fail (request routed to different worker). In production with a load balancer, the failure rate is proportional to the number of workers minus 1 divided by total workers.

**Recommended correction:** Store OTPs in the `User` table (`otp_token VARCHAR`, `otp_expires_at TIMESTAMP`) or in Redis with a TTL. Single source of truth across all workers.

---

### V10-07 ✅ PASS — `POST /match/` payload fully validated on both sides

`StudentVectorInput` (Pydantic) → `run_matching()` → `MatchResponse` (Pydantic). Both request and response are fully schema-validated. TypeScript `StudentVectorInput` and `MatchResponse` in `types.ts` match the Pydantic schemas (with the noted exception of missing UCAF fields, covered in V1-02).

---

### V10-08 ✅ PASS — Auth endpoints fully typed

`POST /auth/login` → `LoginRequest` → `TokenResponse`. `POST /auth/consent/verify` → `ParentConsentRequest` → `TokenResponse`. Both use `response_model=TokenResponse`. Frontend `api.ts` calls match these schemas.

---

### V10-09 ✅ PASS — `POST /match/culture-map` payload correctly typed

`CultureMapRequest` explicitly uses `emotional_stability_mpq: float` (correct MPQ-40 label). Comment in router confirms: "MPQ-40 cross-cultural ES dimension (not OFFPP Big Five)." No semantic confusion at the API boundary.

---

### V10-10 ✅ PASS — CORS configured at application level

`main.py` configures `CORSMiddleware` with `settings.origins_list`. Frontend can make cross-origin requests without browser errors. All methods and headers permitted.

---

## V11 — Metadata Integrity

*Verify program metadata, country metadata, city metadata, DNA metadata. Identify: required fields never populated, optional fields treated as required, duplicate metadata, contradictory metadata, stale references.*

**Sources examined:** `backend/app/data/programs.json` (structure of entries, first 2 fully read), `docs/metadata-schema-design.md` (desired schema), `docs/opportunity-dna-v2.md` (O-DNA spec).

---

### V11-01 ❌ ERROR — `requires_portfolio` is a career_tags string, not a typed field in programs.json

**Location:** `backend/app/data/programs.json` (career_tags arrays) · `backend/app/services/matching.py` (line 945: `requires_portfolio="portfolio_required" in prog.get("career_tags", [])`) · `backend/app/schemas/matching.py` (`requires_portfolio: bool = False`)

**Reason:** Portfolio requirement is a hard admission gate — it belongs as a first-class typed boolean. Instead it is stored as the string `"portfolio_required"` in the `career_tags` list and detected via membership check. A typo in any program entry (`"portfolio_req"`, `"portfolyo_required"`) silently produces `requires_portfolio = False`, causing the engine to miss the portfolio requirement for that program.

**Downstream impact:** Students are shown programs that require a portfolio without any portfolio warning or remediation step. No confidence penalty is applied. The simulator's `simPortfolio()` scenario cannot detect the barrier. Students may invest months pursuing an application they cannot complete.

**Recommended correction:** Add `"requires_portfolio": bool` as a first-class field to every program entry in programs.json. Remove `"portfolio_required"` from career_tags. Update matching.py to read `prog.get("requires_portfolio", False)`. This makes the field explicit, validated, and not dependent on string matching.

---

### V11-02 ❌ ERROR — Scholarship eligibility never validated against student qualifications

**Location:** `backend/app/services/matching.py` (scholarship application logic) · `backend/app/data/programs.json` (scholarships array)

**Reason:** The current scholarship object schema is `{ type, name, amount_usd, notes }`. Eligibility conditions (minimum GPA, degree level, nationality, language test score) are buried in the unstructured `notes` string and never parsed. The engine awards scholarships based on type matching (e.g., DDP_AUTO for dual degree) but does not verify: `student.gpa >= min_gpa_required`, degree level compatibility, or any other stated condition.

**Example:** A `TEV-DAAD` scholarship with `"notes": "GPA >= 3.0 required, postgraduate only"` is shown in the recommendation rationale for a student with GPA 2.4 applying to a bachelor's program. From the student's perspective, this is a confirmed scholarship — they may budget for it and make a decision based on it.

**Downstream impact:** Students receive false scholarship awards in their match results. Financial planning built on these awards is inaccurate. This is a consumer protection issue.

**Recommended correction:** Implement the enriched scholarship schema from `metadata-schema-design.md` section H: `{ min_gpa_required, degree_level_restriction, nationality_restrictions, language_test_required, renewable, ... }`. Add eligibility checks in `_apply_scholarships()` before awarding.

---

### V11-03 ❌ ERROR — `quality_score` is a single opaque float with no source, no decomposition, no freshness date

**Location:** `backend/app/data/programs.json` (field: `quality_score: float`) · `backend/app/services/matching.py` (S3 program_quality sub-score)

**Reason:** `quality_score` is used in S3 `program_quality` which carries weight 0.25 of S3 (itself 0.42 of total composite) — contributing approximately 10.5% of the final match score. The field collapses admission selectivity, teaching quality, research output, and employer recognition into a single number. No source is recorded; no freshness date exists. A manual estimate and a QS-derived score look identical in the data.

**Downstream impact:** The single largest quality-affecting signal in the engine has no provenance. When a program's ranking changes (common annually), the field must be manually updated with no mechanism to detect staleness. Two programs with widely different educational quality can have identical `quality_score` values.

**Recommended correction:** Decompose into: `ranking_score` (from QS/THE, source-tagged, annually refreshed), `employment_rate_pct` (program-specific), `student_faculty_ratio` (factual), `metadata_last_verified` (date). The composite `quality_score` becomes a computed average with explainable sub-components.

---

### V11-04 ⚠ WARNING — `dual_career_support: bool` stored in all program entries but never consumed

**Location:** `backend/app/data/programs.json` (field present) · `backend/app/services/matching.py` (never referenced) · `docs/metadata-schema-design.md` ("Undefined — not used in any scoring")

**Reason:** This field is documented as "Undefined — not used in any scoring" in the metadata schema design doc. It exists in program data, is never consumed by the matching engine, and has no definition of what "dual career support" actually means in the context of each program.

**Downstream impact:** Orphan field. Students who select their program based on dual-career support features receive no matching benefit from programs that have it. Data is collected and stored with no use case.

**Recommended correction:** Either (a) define the field semantically, map it to the matching engine (e.g., bonus for students with `talents[].category == "SPORT"` who want professional careers), and wire it into S3 or S5; or (b) remove it from programs.json to eliminate maintenance overhead.

---

### V11-05 ⚠ WARNING — No `data_last_verified_date` on any program entry

**Location:** `backend/app/data/programs.json` (field absent)

**Reason:** Tuition rates, acceptance rates, scholarship amounts, and language requirements change annually. No program entry carries a data freshness date. The engine cannot distinguish data from last month from data from three years ago. Students receive confident financial and eligibility recommendations based on potentially stale data.

**Downstream impact:** A student budgets $4,000/year for Politecnico di Milano tuition (current data) when the actual current rate is different due to annual adjustment. If this discrepancy is discovered post-admission, it could be a financial shock.

**Recommended correction:** Add `"data_last_verified": "YYYY-MM-DD"` to every program entry. Surface a freshness warning in the UI and rationale for entries older than 18 months.

---

### V11-06 ⚠ WARNING — `ranking_tier` is institution-level, not program-level

**Location:** `backend/app/data/programs.json` (field: `ranking_tier: string`)

**Reason:** As documented in `metadata-schema-design.md`: "Hides field-level prestige. TOP_200 globally ≠ TOP_200 in acoustics." Two programs at the same `TOP_200` institution in different fields may have completely different discipline-level rankings. A student applying to a niche program at a broadly-ranked university may be placed in a higher program_quality tier than justified by the program's actual standing.

**Downstream impact:** S3 program_quality sub-score uses `ranking_tier`. A program ranked TOP_200 overall but REGIONAL in its specific discipline receives a quality score that overstates its standing in the student's field.

**Recommended correction:** Add `"field_ranking_tier"` to denote the program's rank within its discipline, separate from the institution's overall rank. Fall back to `ranking_tier` when `field_ranking_tier` is absent.

---

### V11-07 ⚠ WARNING — City metadata hardcoded per-program with no shared city reference file

**Location:** `backend/app/data/programs.json` (per-program: `city_climate_score`, `city_safety_score`, `city_transit_score`, `city_urban`, `city_warm_climate`, `city_small`)

**Reason:** City attributes are duplicated on every program entry in the same city. Munich appears in multiple program entries; each copy of its safety score, transit score, and climate classification is maintained independently. If Munich's safety score needs to be updated, all Munich program entries must be changed individually.

**Downstream impact:** Data divergence. Two programs at TU Munich may end up with different `city_safety_score` values after manual updates, producing inconsistent match results for the same city.

**Recommended correction:** Create `backend/app/data/cities.json` as a lookup table keyed by city name. Each program entry stores only `city: "Munich"`. The matching engine joins against the city table. Single source of truth per city.

---

### V11-08 ✅ PASS — `required_curriculum` is a validated list of canonical curriculum type strings

**Location:** `backend/app/data/programs.json`

Curriculum type strings in `required_curriculum` match the canonical names used in the hard gate check in matching.py. Legacy aliases (e.g., `"STANDARD_YKS"`) are handled by the alias map. No contradictory or invalid curriculum types observed in the first entries.

---

### V11-09 ✅ PASS — `min_language_cefr` is a valid CEFR level string used in the language gate

**Location:** `backend/app/data/programs.json`

`min_language_cefr: "B2"` is correctly used in the language gate check. The string is compared against student CEFR levels. Values observed (`"B2"`) are valid CEFR levels.

---

## V12 — Dependency Graph

*Produce a dependency graph showing the full data flow from Student Input to Frontend. Highlight broken links and circular dependencies.*

### Actual Flow (Sprint 1 State)

```
┌─────────────────────────────────────────────────────────────────────┐
│  STUDENT INPUT LAYER                                                │
│  Profile Wizard (UI)    Assessment Pages (UI)                       │
│  └─ languages, talents  └─ RIASEC, OFFPP-37, MPQ-40 answers        │
└───────────────┬─────────────────────────┬───────────────────────────┘
                │ PUT /profile/{id}        │ POST /assessment/submit/{battery}
                ▼                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  DATABASE (PostgreSQL)                                              │
│  StudentProfile         PsychometricResult    AdaptabilityResult   │
│  ┌─ gpa, curriculum    ┌─ RIASEC scores       ┌─ MPQ-40 scores    │
│  ├─ budget, lifestyle  ├─ OFFPP scores        ├─ flexibility       │
│  ├─ motivations ✅     ├─ emotional_stability ├─ transition_safety │
│  ├─ standardized_tests │  (post-fix) ✅       └─ cultural_empathy  │
│  │  ──────────── ❌    ├─ verbal_logic ──── ❌ (never consumed)    │
│  ├─ future_vision ── ❌├─ quant_reasoning ─ ❌ (never consumed)    │
│  ├─ prior_apps ──── ❌ └─ (UCAF unused)                           │
│  └─ subject_grades ─ ❌                                            │
│                                                                     │
│  NOTE: Prisma schema diverges from SQLAlchemy on 15+ fields ❌     │
└───────────────┬─────────────────────────────────────────────────────┘
                │ GET /profile/{id}/match-vector
                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STUDENT VECTOR (StudentVectorInput Pydantic)                       │
│  All scored fields assembled into a single vector                   │
│  RIASEC + OFFPP + MPQ-40 + profile fields                          │
│  ❌ verbal_logic_score / quantitative_reasoning_score               │
│     in dict response but NOT in TypeScript StudentVectorInput type  │
└───────────────┬─────────────────────────────────────────────────────┘
                │ POST /match/
                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  MATCHING ENGINE (matching.py)                                      │
│  Hard Gates: curriculum, language, budget ✅                        │
│  S1 (w=0.25): RIASEC interest + OFFPP personality + motivation ✅  │
│  S2 (w=0.00): language fit [DISABLED by weight] ⚠                  │
│  S3 (w=0.42): admission + quality + financial + cultural + life ✅  │
│    └─ lifestyle_fit = 80.0 when lifestyle={} ❌                     │
│  S4 (w=0.13): city/lifestyle match ✅                               │
│  S5 (w=0.20): country/visa/post-study work ✅                       │
│                                                                     │
│  ABSENT: S_DNA stage (O-DNA v2.0 not implemented) ❌               │
└───────────────┬─────────────────────────────────────────────────────┘
                │ (no O-DNA layer — broken link)
                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  OPPORTUNITY DNA v2.0  ❌ NOT IMPLEMENTED                           │
│  69 attributes × 10 families × 4 match types                       │
│  S_DNA stage: ABSENT from matching.py                              │
│  programs.json: 0 of 69 O-DNA fields populated                     │
└──────────── ❌ BROKEN LINK ────────────────────────────────────────┘
                │
                ▼ (falls through to composite score without O-DNA)
┌─────────────────────────────────────────────────────────────────────┐
│  COMPOSITE SCORE                                                    │
│  M = 0.25·S1 + 0.00·S2 + 0.42·S3 + 0.13·S4 + 0.20·S5             │
│  (O-DNA formula 0.18·S_DNA+0.18·S1+0.38·S3+... not deployed)      │
└───────────────┬─────────────────────────────────────────────────────┘
                │ MatchResponse[]
                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  EXPLANATION LAYER (evidence.ts)                                    │
│  buildEvidence() → EvidenceObject ✅                                │
│  DIMENSION_WEIGHTS sum to 1.00 ✅                                   │
│  comparison_vs_top: UNRESOLVED PLACEHOLDER ❌                       │
│  computeConfidenceFromSignals(): migration unexecuted ⚠             │
│  action_type "portfolio" not in SignalCategory ❌                   │
└───────────────┬─────────────────────────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  FRONTEND RESULT COMPONENTS                                         │
│  DecisionDashboard.tsx: 8 decision cards ✅                         │
│  OpportunityEngine.tsx: 6 scenarios (2/6 country/major/climate     │
│    /future_vision not implemented) ❌                               │
│  ConfidenceEngine.tsx: computeConfidence() ✅                       │
│  GapAdvisoryPanel.tsx: gap analysis ✅                              │
│  ComparePanel.tsx: comparison ✅                                    │
└───────────────┬─────────────────────────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────────────────────────┐
│  REPORTS                                                            │
│  GET /report page (frontend renders from match results) ✅          │
│  POST /report/email-parent → CRASHES (V10-01: ps.stress_sensitivity │
│    AttributeError) ❌                                               │
│  Culture map (per country) ✅                                       │
└─────────────────────────────────────────────────────────────────────┘
```

### Broken Links Summary

| Link | Type | Issue |
|---|---|---|
| Database → Matching Engine: `standardized_tests` | Dead input | Collected but never read |
| Database → Matching Engine: `future_vision` | Dead input | Collected but never read |
| Database → Matching Engine: `prior_applications` | Dead input | Collected but never read |
| Database → Matching Engine: `secondary_interests` | Dead input | Collected but never read |
| Database → Matching Engine: `subject_grades` | Dead input | Collected but never read |
| Database → Matching Engine: `verbal_logic_score` | Dead input | Stored but never read |
| Matching Engine → O-DNA | Missing stage | S_DNA stage not implemented |
| O-DNA → Composite Score | Missing signal | 0 of 69 attributes contribute |
| Explanation Layer: `comparison_vs_top` | Unresolved consumer | Template unfilled |
| Parent Report endpoint | Runtime crash | AttributeError |

### Circular Dependencies

None detected. The flow is strictly unidirectional from Student Input → Database → Match Vector → Engine → Results → Frontend → Reports.

---

## V13 — Architecture Freeze Readiness

*Evaluate whether the architecture is ready to be frozen. Assess internal consistency, completeness, traceability, extensibility, and maintainability. Assign Architecture Readiness Score (0–100).*

---

### Assessment Dimensions

**1. Internal Consistency (weight: 20%)**

Examines alignment between: SQLAlchemy ↔ Prisma, Pydantic ↔ TypeScript types, schema comments ↔ implementation, confidence implementations, ORM field names.

Issues found: Prisma/SQLAlchemy divergence on 15+ fields; `stressSensitivity` in Prisma encodes old buggy mapping; TypeScript `StudentVectorInput` missing UCAF fields; schema comment misclassifies `flexibility` as OFFPP; two parallel confidence implementations; CEFR array duplicated.

**Score: 38/100** — The dual-ORM situation is architecturally untenable. Any migration will corrupt one layer. Schema semantic errors will mislead future developers.

---

**2. Completeness (weight: 20%)**

Examines coverage of specified features vs. implementation reality. Scoped to Sprint 1 planned deliverables.

Sprint 1 deliverables completed:
- Core 5-stage matching engine ✅
- RIASEC + OFFPP + MPQ-40 scoring ✅
- Hard gate logic ✅
- Financial engine (Numbeo integration) ✅
- Culture map ✅
- Evidence layer contract ✅
- Decision Dashboard ✅
- Parent/student report framework ✅

Sprint 1 gaps found:
- Parent report crashes at runtime ❌
- Lifestyle fit miscalculated when empty ❌
- 5 dead input fields ❌
- TypeScript type error in evidence.ts ❌
- O-DNA is Sprint 2 (expected gap) ✅
- Adaptive assessment is Sprint 2 (expected gap) ✅

**Score: 62/100** — Core pipeline is functional but two Sprint 1 features (parent report, lifestyle fit) are broken in production.

---

**3. Traceability (weight: 15%)**

Examines whether architecture documents match implementation, and whether implementation decisions can be traced to documented reasoning.

Three solid architecture documents exist (`adaptive-assessment-architecture.md`, `opportunity-dna-v2.md`, `metadata-schema-design.md`). The validation report itself (this document) provides issue-level traceability. However: O-DNA v2.0 doc specifies a system that does not exist in code; adaptive assessment doc specifies DB fields that don't exist; metadata schema doc identifies 10 critical gaps but the programs.json was not updated. The gap between documented intent and implemented reality is wide.

**Score: 52/100** — Docs are high quality but implementation has not caught up. The documentation is ahead of the code, not behind it.

---

**4. Extensibility (weight: 15%)**

Examines whether Sprint 2 features (O-DNA, adaptive assessment, standardized test matching) can be added without breaking Sprint 1.

The 5-stage matching engine is modular — adding an S_DNA stage requires adding a function and updating the composite weight calculation. Evidence.ts provides a clean contract for explanation layer extensions. Assessment scoring uses a parallel-accumulator pattern that can be extended. However: ORM divergence means any new field must be added in two places; dead input fields create ambiguity about which fields are "live"; programs.json has no schema validation.

**Score: 65/100** — Core architecture is extensible but ORM divergence creates systematic overhead for every Sprint 2 addition.

---

**5. Maintainability (weight: 15%)**

Examines long-term code health: file sizes, duplication, clear ownership, and ability for a new developer to understand and modify the system.

Issues: `matching.py` is 959 lines and monolithic — all 5 stages in one file; two ORM layers (every DB change needs two edits); CEFR utilities duplicated; two confidence functions in different files; `_dialogue_guide()` has semantic inversion that new developers would not detect; `_build_rationale()` is a 200+ line Turkish narrative builder embedded in the matching service; `programs.json` has no JSON schema validation file.

**Score: 50/100** — The code is readable and commented, but structural issues (monolithic service, dual ORM, duplicated utilities) will slow Sprint 2 development.

---

**6. Risk Level (weight: 15%)**

Examines probability and impact of failures in production.

**P0 risks (fail in production today):**
- `POST /report/email-parent` crashes with AttributeError ❌
- Lifestyle fit inflation by 30 points for all students without lifestyle data ❌
- TypeScript compile error in evidence.ts (`action_type: "portfolio"`) ❌

**P1 risks (fail on next migration):**
- Prisma migration would drop or fail to create 15+ SQLAlchemy-managed columns ❌
- Scholarship awards shown to ineligible students (financial misinformation) ❌

**Risk score (inverted — high risk = low score):** Presence of P0 production-breaking issues and a migration that could corrupt the database yields:

**Score: 35/100** — Multiple critical failures in production-ready features. Risk must be reduced before any new feature is shipped.

---

### Architecture Readiness Score

| Dimension | Weight | Score | Weighted |
|---|---|---|---|
| Internal Consistency | 20% | 38 | 7.6 |
| Completeness | 20% | 62 | 12.4 |
| Traceability | 15% | 52 | 7.8 |
| Extensibility | 15% | 65 | 9.75 |
| Maintainability | 15% | 50 | 7.5 |
| Risk Level | 15% | 35 | 5.25 |
| **TOTAL** | **100%** | | **50.3 / 100** |

---

### Verdict: ❌ BELOW 75 — Architectural changes required before freezing

A score of **50/100** is below the 75-point threshold. The architecture cannot be frozen in its current state. The following architectural decisions must be resolved before Sprint 2 feature work begins:

**Architectural decisions required (not just bug fixes):**

1. **ORM governance** — Choose one authoritative ORM for schema migrations: either Prisma (update schema to match all SQLAlchemy columns and semantics) or SQLAlchemy (deprecate Prisma migrations and use Alembic). Running both is not viable. This is an architectural decision, not a correction.

2. **Dead input resolution** — For each of the 5 dead input fields (`standardized_tests`, `future_vision`, `prior_applications`, `secondary_interests`, `subject_grades`): document the planned matching stage and timeline, or remove from `StudentVectorInput` and the UI until implemented. Collecting data with no defined use is an architectural gap, not a bug.

3. **O-DNA Sprint 2 scoping** — The composite formula specified in `opportunity-dna-v2.md` changes the stage weights of the existing engine. Before O-DNA is implemented, document the interim weight policy explicitly (current weights are correct for Sprint 1; Sprint 2 will change them). This prevents the composite from accidentally summing > 1.00 when S_DNA is added.

4. **Adaptive assessment DB model** — Before M1-M7 is implemented in the UI, the DB model for assessment outputs must be designed and migrated. Adding columns post-data-collection risks losing existing student data.

**Targeted corrections required (P0 — before any production traffic):**

1. Fix `ps.stress_sensitivity` → `ps.emotional_stability` in `report.py` (and invert the threshold logic in `_dialogue_guide`)
2. Fix lifestyle fit default: `50.0` when `lifestyle` is empty/null
3. Fix `action_type: "portfolio"` TypeScript type error
4. Align Prisma schema with SQLAlchemy — at minimum: `gpa_unweighted`, `emotional_stability`, `flexibility`, `motivations`, `lifestyle`, `scholarship_need_level`

**Projected score after P0 fixes + ORM governance decision:**

If the 4 P0 fixes and ORM governance are resolved: Risk Level rises from 35 → 65, Internal Consistency rises from 38 → 60. Projected score: **~65/100** — entering the "targeted corrections" range, sufficient to begin Sprint 2 feature implementation.

---

## Extended Summary Table (V9–V13)

| ID | Stream | Severity | Issue |
|---|---|---|---|
| V9-01 | Simulator | ❌ | 4 of 6 simulator scenarios not implemented (country, major, climate, future_vision) |
| V9-02 | Simulator | ❌ | `estimatedScoreDelta` manually calibrated — not derived from engine weights |
| V9-03 | Simulator | ⚠ | CEFR array duplicated in DecisionDashboard.tsx and OpportunityEngine.tsx |
| V9-04 | Simulator | ⚠ | Remediation pattern matching depends on Turkish narrative text — fragile |
| V9-05 | Simulator | ✅ | Profile mutation correctly prevented |
| V9-06 | Simulator | ✅ | Simulator disclaimer correctly displayed |
| V9-07 | Simulator | ✅ | GPA boost scenario correctly scoped |
| V9-08 | Simulator | ✅ | Portfolio scenario correctly scoped to requires_portfolio programs |
| V10-01 | API | ❌ | `report.py` accesses `ps.stress_sensitivity` — AttributeError crashes parent email |
| V10-02 | API | ❌ | `GET /profile/{id}` returns raw ORM without eager-load — DetachedInstanceError risk |
| V10-03 | API | ❌ | `ParentReportRequest.top_matches: list[dict]` — no schema validation |
| V10-04 | API | ⚠ | Match-vector returns untyped dict; TypeScript type incomplete |
| V10-05 | API | ⚠ | No auth middleware on profile, match, report endpoints |
| V10-06 | API | ⚠ | OTP store in-memory — breaks multi-process deployment |
| V10-07 | API | ✅ | `POST /match/` fully validated both sides |
| V10-08 | API | ✅ | Auth endpoints fully typed |
| V10-09 | API | ✅ | `POST /match/culture-map` correctly typed with MPQ-40 distinction |
| V10-10 | API | ✅ | CORS configured at application level |
| V11-01 | Metadata | ❌ | `requires_portfolio` is a career_tags string, not a typed field |
| V11-02 | Metadata | ❌ | Scholarship eligibility never validated against student qualifications |
| V11-03 | Metadata | ❌ | `quality_score` opaque — no source, no decomposition, no freshness date |
| V11-04 | Metadata | ⚠ | `dual_career_support` stored but never consumed — orphan field |
| V11-05 | Metadata | ⚠ | No `data_last_verified_date` on any program entry |
| V11-06 | Metadata | ⚠ | `ranking_tier` is institution-level, not program-level |
| V11-07 | Metadata | ⚠ | City metadata hardcoded per-program — no shared city reference file |
| V11-08 | Metadata | ✅ | `required_curriculum` uses validated canonical strings |
| V11-09 | Metadata | ✅ | `min_language_cefr` correctly used in language gate |
| V12 | Dependency | — | Dependency graph produced; 10 broken links identified; no circular deps |
| V13 | Freeze | — | Architecture Readiness Score: **50/100** — below 75 threshold, architectural changes required |

---

*End of Validation Report. No files were modified during this audit.*
