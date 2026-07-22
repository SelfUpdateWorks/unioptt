# Sprint A — Infrastructure Consistency Change Log

**Sprint goal:** Make the platform technically consistent without changing matching behavior.  
**Scope:** Database consistency · Type consistency · Migration consistency  
**Date:** 2026-07-10  

---

## Files Changed

### 1. `prisma/schema.prisma` — Complete rewrite

**Root cause fixed:** Prisma field names were camelCase, which causes Prisma to generate quoted camelCase column names in PostgreSQL (e.g., `"gpaUnweighted"`). SQLAlchemy creates snake_case columns (e.g., `gpa_unweighted`). These are different columns — the dual-ORM setup was silently incoherent.

**Fix applied:** Added `@map("snake_case_name")` to every camelCase field across all 8 models. SQLAlchemy remains the authoritative ORM for database creation. Prisma schema now accurately describes the actual column names SQLAlchemy creates.

#### Renames (semantic corrections)

| Model | Old Prisma field | New Prisma field | Column | Reason |
|---|---|---|---|---|
| `PsychometricResult` | `stressSensitivity Float` | `emotionalStability Float` | `emotional_stability` | Was wrong name AND wrong semantics. Column is the C-scale (4 items C1–C4) measuring emotional calm, not stress. `emotional_stability` is consistent with SQLAlchemy model and OFFPP-37 spec. |
| `StudentProfile` | `gpa Float` | `gpaUnweighted Float` | `gpa_unweighted` | Column was renamed in SQLAlchemy in a prior sprint when GPA was normalized to 4.0 scale. Prisma retained the old name, pointing at a non-existent column. |

#### New fields added to Prisma (already exist in SQLAlchemy / DB)

**`PsychometricResult`** — UCAF battery pre-staging:
- `verbalLogicScore Float @default(50) @map("verbal_logic_score")`
- `quantitativeReasoningScore Float @default(50) @map("quantitative_reasoning_score")`

**`StudentProfile`** — 11 fields that existed in SQLAlchemy but were invisible to Prisma Client:
- `highSchoolName String? @map("high_school_name")`
- `highSchoolTier String @default("STANDARD") @map("high_school_tier")`
- `subjectGrades Json? @map("subject_grades")`
- `standardizedTests Json? @map("standardized_tests")`
- `academicRigorTolerance String @default("MEDIUM") @map("academic_rigor_tolerance")`
- `motivations Json?`
- `lifestyle Json?`
- `futureVision Json? @map("future_vision")`
- `maxAnnualBudgetUsd` — already existed; added `@map("max_annual_budget_usd")`
- `scholarshipNeedLevel String @default("NOT_NECESSARY") @map("scholarship_need_level")`
- `priorApplications Json? @map("prior_applications")`
- `secondaryInterests Json? @map("secondary_interests")`

**`AdaptabilityResult`** — Column name correction:
- `emotionalStability Float` — added `@map("emotional_stability_mpq")`. This field is the MPQ-40 Emotional Stability dimension, stored as `emotional_stability_mpq` in the DB to distinguish it from OFFPP's `emotional_stability`. Without `@map()`, Prisma was pointing at a column named `emotionalstability` (non-existent).

#### `@map()` annotations added to all camelCase fields (full list)

All models now have explicit `@map()` for every camelCase field. Count: 58 annotations verified.

---

### 2. `frontend/src/lib/types.ts`

**Change:** Added `"ucaf"` to `BatteryType` union.

```typescript
// Before
export type BatteryType = "offpp" | "riasec" | "mpq40";

// After
export type BatteryType = "offpp" | "riasec" | "mpq40" | "ucaf";
```

**Reason:** The UCAF battery is a declared assessment battery in the platform spec. The assessment router already accepts `battery=ucaf` at the API level. The TypeScript type was missing this variant, causing a compile-time type error whenever `"ucaf"` was passed to a function expecting `BatteryType`.

---

### 3. `frontend/src/lib/evidence.ts`

**Change:** Added `"portfolio"` to `SignalCategory` union.

```typescript
// Before — "portfolio" missing, causing TypeScript error in evidence signal construction
export type SignalCategory = "assessment" | "language" | "academic" | "financial"
  | "cultural" | "career" | "program" | "profile";

// After
export type SignalCategory = "assessment" | "language" | "academic" | "financial"
  | "cultural" | "career" | "portfolio" | "program" | "profile";
```

**Reason:** `RecommendedAction.action_type` was being assigned `"portfolio"` in evidence construction, but `SignalCategory` didn't include `"portfolio"`. This was a compile-time TypeScript error flagged in validation V5.

---

## V2-04 Non-Issue Confirmation

Validation report V2-04 stated: "Prisma AdaptabilityResult missing `flexibility`."  
**Confirmed false alarm.** The actual Prisma schema file has `flexibility Float` on line 167. This was a context drift error in the validation session. No change needed. The `flexibility` column name is the same in both Prisma (`flexibility`) and SQLAlchemy (`flexibility`), so no `@map()` is required for this field.

---

## Migration Instructions

### Why `prisma migrate dev` is not used

SQLAlchemy's `Base.metadata.create_all()` runs on FastAPI startup (in `main.py`) and is the authoritative schema creator. Prisma migrations would conflict with SQLAlchemy's table ownership. **Prisma is used for TypeScript client generation only.**

### Required manual steps (run once after pulling this change)

```bash
# 1. Install Prisma in the project (if not yet installed)
cd kdde-platform
npm init -y
npm install prisma @prisma/client --save-dev

# 2. Regenerate the TypeScript Prisma Client from the updated schema
npx prisma generate --schema prisma/schema.prisma

# 3. For the database:
#    If starting fresh (no existing DB): FastAPI's create_all() handles everything on startup.
#    If DB exists but is missing Sprint A columns, run this SQL:

psql $DATABASE_URL << 'SQL'
-- psychometric_results: add UCAF fields (if missing)
ALTER TABLE psychometric_results
  ADD COLUMN IF NOT EXISTS verbal_logic_score FLOAT DEFAULT 50.0 NOT NULL,
  ADD COLUMN IF NOT EXISTS quantitative_reasoning_score FLOAT DEFAULT 50.0 NOT NULL;

-- student_profiles: add missing fields (if missing)
ALTER TABLE student_profiles
  ADD COLUMN IF NOT EXISTS high_school_name VARCHAR,
  ADD COLUMN IF NOT EXISTS high_school_tier VARCHAR NOT NULL DEFAULT 'STANDARD',
  ADD COLUMN IF NOT EXISTS subject_grades JSONB,
  ADD COLUMN IF NOT EXISTS standardized_tests JSONB,
  ADD COLUMN IF NOT EXISTS academic_rigor_tolerance VARCHAR NOT NULL DEFAULT 'MEDIUM',
  ADD COLUMN IF NOT EXISTS motivations JSONB,
  ADD COLUMN IF NOT EXISTS lifestyle JSONB,
  ADD COLUMN IF NOT EXISTS future_vision JSONB,
  ADD COLUMN IF NOT EXISTS prior_applications JSONB,
  ADD COLUMN IF NOT EXISTS secondary_interests JSONB,
  ADD COLUMN IF NOT EXISTS scholarship_need_level VARCHAR NOT NULL DEFAULT 'NOT_NECESSARY';

-- Note: gpa_unweighted was renamed from gpa in a prior sprint.
-- If your DB still has a column named 'gpa', run:
-- ALTER TABLE student_profiles RENAME COLUMN gpa TO gpa_unweighted;
SQL
```

---

## Sprint A Validation Checklist

| # | Check | Status |
|---|---|---|
| 1 | Prisma `gpa Float` → `gpaUnweighted Float @map("gpa_unweighted")` | ✅ Done |
| 2 | Prisma `stressSensitivity` → `emotionalStability @map("emotional_stability")` | ✅ Done |
| 3 | UCAF fields added to Prisma PsychometricResult | ✅ Done |
| 4 | AdaptabilityResult `emotionalStability` gets `@map("emotional_stability_mpq")` | ✅ Done |
| 5 | 11 missing StudentProfile fields added to Prisma | ✅ Done |
| 6 | All camelCase Prisma fields have `@map()` (58 total) | ✅ Verified |
| 7 | `BatteryType` includes `"ucaf"` | ✅ Done |
| 8 | `SignalCategory` includes `"portfolio"` | ✅ Done |
| 9 | No scoring formulas modified | ✅ Confirmed |
| 10 | No matching weights modified | ✅ Confirmed |
| 11 | No UI changed | ✅ Confirmed |
| 12 | V2-04 (missing `flexibility`) confirmed non-issue | ✅ Documented |

---

## Out-of-Scope Items (Sprint B+)

The following were identified during Sprint A review but are explicitly out of scope:

| Issue | Sprint | Priority |
|---|---|---|
| `ps.stress_sensitivity` AttributeError in `report.py` line 243 | Sprint B | P0 |
| Semantic inversion `if stress > 65` in `report.py` line 57 | Sprint B | P0 |
| Lifestyle fit inflation in `matching.py` | Sprint B | P0 |
| Alembic not initialized (no migration history) | Sprint B | P1 |
| OTP in-memory store breaks multi-process deployment | Sprint B | P1 |
| Dead inputs: `standardized_tests`, `future_vision` not wired to engine | Sprint 2 | P2 |
| O-DNA v2.0 implementation (69 attributes, 10 families) | Sprint 2+ | P2 |
| M1–M7 adaptive assessment DB columns | Sprint 2+ | P2 |
