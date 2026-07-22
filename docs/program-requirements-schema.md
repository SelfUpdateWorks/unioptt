# Program Requirements Schema Design

## Purpose

The `requirements` object is a new, self-contained section added to every entry in `programs.json`.
It exists solely to support the Prepare page. The matching engine does not read it.

All existing program fields (`language_of_instruction`, `requires_portfolio`, `scholarships_*`,
`quality_score`, etc.) remain exactly as-is. The matching engine continues to use them
unchanged. This section is additive only.

---

## Core Design Principles

**1. Null means unknown — not false, not zero, not empty.**
`null` is a first-class value. It signals "we don't have this data yet."
The Prepare page must treat `null` differently from `false` or `[]`.

**2. Every sub-section carries its own provenance.**
Source, confidence, and last_verified are declared per section — not once for the whole
requirements block. Language data may be official while document data is still unknown.

**3. Source describes origin. Confidence describes trust.**
These are independent axes. An official source that was verified 3 years ago is
`source: "official", confidence: "medium"`. A strong inference is
`source: "inferred", confidence: "medium"`. They can meet at the same confidence
level through different paths.

**4. Do not duplicate existing fields.**
`language_of_instruction` (instruction medium) already exists — don't repeat it here.
`requires_portfolio` (boolean, inferred from career_tags) already exists — don't repeat it here.
The requirements section adds *admission requirements* (what the student must present),
not program characteristics (what the program teaches or how it's structured).

**5. Item arrays are ordered by importance.**
First item in `required_documents.items` is the most critical. First item in
`standardized_tests.items` is the primary/preferred test. Consumers should render in order.

**6. Schema version is mandatory.**
`_schema_version: 1` must appear on every entry. When the schema evolves, migration scripts
target specific version numbers. A record without a version is invalid.

---

## The Complete Schema (Empty / Not Yet Populated)

```json
{
  "requirements": {

    "_schema_version": 1,
    "_generated_by": null,
    "_last_updated": null,

    "language": {
      "min_cefr": null,
      "accepted_tests": [],
      "native_speaker_exempt": null,
      "notes": null,
      "source": "unknown",
      "source_url": null,
      "confidence": "none",
      "last_verified": null
    },

    "academic": {
      "min_gpa_4_0": null,
      "min_gpa_local_note": null,
      "prerequisite_courses": [],
      "notes": null,
      "source": "unknown",
      "source_url": null,
      "confidence": "none",
      "last_verified": null
    },

    "portfolio": {
      "required": null,
      "format": null,
      "max_pieces": null,
      "accepted_media": [],
      "notes": null,
      "source": "unknown",
      "source_url": null,
      "confidence": "none",
      "last_verified": null
    },

    "interview": {
      "required": null,
      "format": null,
      "duration_minutes": null,
      "notes": null,
      "source": "unknown",
      "source_url": null,
      "confidence": "none",
      "last_verified": null
    },

    "standardized_tests": {
      "required": null,
      "items": [],
      "notes": null,
      "source": "unknown",
      "source_url": null,
      "confidence": "none",
      "last_verified": null
    },

    "required_documents": {
      "items": [],
      "notes": null,
      "source": "unknown",
      "source_url": null,
      "confidence": "none",
      "last_verified": null
    },

    "application_platform": {
      "primary": null,
      "primary_url": null,
      "direct_application_url": null,
      "notes": null,
      "source": "unknown",
      "source_url": null,
      "confidence": "none",
      "last_verified": null
    },

    "application_deadlines": {
      "rolling_admissions": null,
      "items": [],
      "notes": null,
      "source": "unknown",
      "source_url": null,
      "confidence": "none",
      "last_verified": null
    },

    "notes": null
  }
}
```

---

## Example: Fully Populated Entry (TU Munich Computer Science)

This is what the object looks like when all sections have data. No program
in the current dataset will look like this yet — this is the target state.

```json
{
  "requirements": {

    "_schema_version": 1,
    "_generated_by": "manual",
    "_last_updated": "2025-01-15",

    "language": {
      "min_cefr": "C1",
      "accepted_tests": [
        {
          "test_id": "testdaf",
          "test_name": "TestDaF",
          "min_score": "TDN 4 in each section",
          "cefr_equivalent": "C1",
          "notes": null
        },
        {
          "test_id": "goethe_c1",
          "test_name": "Goethe-Institut C1",
          "min_score": null,
          "cefr_equivalent": "C1",
          "notes": null
        },
        {
          "test_id": "dsh",
          "test_name": "DSH",
          "min_score": "DSH-2",
          "cefr_equivalent": "C1",
          "notes": null
        }
      ],
      "native_speaker_exempt": true,
      "notes": "Native German speakers or Abitur graduates are exempt.",
      "source": "official",
      "source_url": "https://www.tum.de/en/studies/applying/application-requirements",
      "confidence": "high",
      "last_verified": "2025-01-10"
    },

    "academic": {
      "min_gpa_4_0": 3.0,
      "min_gpa_local_note": "German equivalent: ≤ 2.5 (Bavarian formula applies)",
      "prerequisite_courses": [
        "Linear Algebra",
        "Calculus I & II",
        "Introduction to Programming"
      ],
      "notes": "GPA cutoff varies by applicant pool each cycle.",
      "source": "official",
      "source_url": "https://www.tum.de/en/studies/applying/application-requirements",
      "confidence": "medium",
      "last_verified": "2025-01-10"
    },

    "portfolio": {
      "required": false,
      "format": null,
      "max_pieces": null,
      "accepted_media": [],
      "notes": null,
      "source": "inferred",
      "source_url": null,
      "confidence": "medium",
      "last_verified": null
    },

    "interview": {
      "required": false,
      "format": null,
      "duration_minutes": null,
      "notes": "No interview for standard Bachelor applications.",
      "source": "official",
      "source_url": "https://www.tum.de/en/studies/applying",
      "confidence": "high",
      "last_verified": "2025-01-10"
    },

    "standardized_tests": {
      "required": false,
      "items": [],
      "notes": "No SAT, GRE, or similar tests required.",
      "source": "official",
      "source_url": "https://www.tum.de/en/studies/applying",
      "confidence": "high",
      "last_verified": "2025-01-10"
    },

    "required_documents": {
      "items": [
        {
          "doc_id": "transcript_apostille",
          "label": "Official Transcript (Apostilled)",
          "is_mandatory": true,
          "apostille_required": true,
          "certified_translation_required": true,
          "notes": "Must be translated to German or English by a sworn translator."
        },
        {
          "doc_id": "language_certificate",
          "label": "Language Certificate (TestDaF / Goethe C1 / DSH)",
          "is_mandatory": true,
          "apostille_required": false,
          "certified_translation_required": false,
          "notes": null
        },
        {
          "doc_id": "motivation_letter",
          "label": "Motivation Letter",
          "is_mandatory": true,
          "apostille_required": false,
          "certified_translation_required": false,
          "notes": "Max 1 page. Must explain academic background and career goals."
        },
        {
          "doc_id": "cv",
          "label": "CV / Résumé",
          "is_mandatory": true,
          "apostille_required": false,
          "certified_translation_required": false,
          "notes": null
        },
        {
          "doc_id": "passport_copy",
          "label": "Passport Copy",
          "is_mandatory": true,
          "apostille_required": false,
          "certified_translation_required": false,
          "notes": "Identity page only."
        }
      ],
      "notes": "All documents must be submitted via uni-assist. Physical originals required after admission.",
      "source": "official",
      "source_url": "https://www.tum.de/en/studies/applying/application-documents",
      "confidence": "high",
      "last_verified": "2025-01-10"
    },

    "application_platform": {
      "primary": "uni-assist",
      "primary_url": "https://my.uni-assist.de",
      "direct_application_url": null,
      "notes": "TUM uses uni-assist for all international applicants.",
      "source": "official",
      "source_url": "https://www.tum.de/en/studies/applying",
      "confidence": "high",
      "last_verified": "2025-01-10"
    },

    "application_deadlines": {
      "rolling_admissions": false,
      "items": [
        {
          "round": "main",
          "intake": "winter",
          "date": null,
          "year_note": "Typically mid-May for the following winter semester",
          "notes": "Exact date varies each year — verify on TUM website."
        }
      ],
      "notes": null,
      "source": "inferred",
      "source_url": null,
      "confidence": "low",
      "last_verified": null
    },

    "notes": "Anadolu Lisesi graduates require Studienkolleg or equivalent before applying to TUM Bachelor programs. This is handled by the matching engine's remediation_steps; it is not repeated here."
  }
}
```

---

## Field Reference

### Top-Level Meta Fields

#### `_schema_version` · `integer` · required
Schema version number. Start at `1`. Increment when breaking changes are made to the
shape of the object. Migration scripts use this field to know which transformation
to apply. A record without this field is invalid and should be rejected at ingest time.

#### `_generated_by` · `string | null`
How the data in this record was populated. Possible values:
- `"manual"` — a human reviewed the official source and typed the data
- `"scraper"` — an automated scraper extracted the data from the university website
- `"llm_extraction"` — a language model was used to extract data from a document
- `"migration_script"` — auto-populated by a schema migration (e.g., inferring from existing fields)
- `null` — not yet populated; the object is an empty shell

This field is for internal auditing. It is not shown to students.

#### `_last_updated` · `string (ISO date) | null`
Date when any field in this requirements object was last written. Format: `"YYYY-MM-DD"`.
Not the same as `last_verified` (which tracks when the requirement itself was confirmed
against the source). `_last_updated` tracks when this database record was last touched.

#### `notes` · `string | null`
Free-text notes that apply to the requirements block as a whole — things that do not fit
neatly into any specific section. Use sparingly. Prefer putting notes inside the
relevant sub-section.

---

### Shared Fields (Present in Every Sub-Section)

Every sub-section — `language`, `academic`, `portfolio`, `interview`, `standardized_tests`,
`required_documents`, `application_platform`, `application_deadlines` — has these four fields.

#### `source` · `enum` · required
Where the value in this section came from.

| Value | Meaning |
|---|---|
| `"official"` | Directly from the university's official admissions page, prospectus, or official communication |
| `"inferred"` | Derived from other fields already in programs.json (e.g., portfolio requirement inferred from `career_tags`) |
| `"country_default"` | No program-level data exists; a country-wide default was applied |
| `"unknown"` | No data available; cannot be determined from any source |

**Rule:** If `source == "unknown"`, all substantive fields in that section must be `null` or `[]`.
It is invalid to have data alongside `source: "unknown"`.

#### `source_url` · `string (URL) | null`
The exact URL of the official page where this data was found. Only populated when
`source == "official"`. Null for inferred, country_default, and unknown.

This URL is the "verify it yourself" link. The Preparation Engine may surface it
as a CTA so students can confirm current requirements directly with the university.

#### `confidence` · `enum` · required
How much trust to place in the data in this section.

| Value | When to use |
|---|---|
| `"high"` | Official source, verified within the current or previous academic cycle |
| `"medium"` | Official but stale (> 1 year), or strong inference from unambiguous program data |
| `"low"` | Country-level default, or weak inference from indirect signals |
| `"none"` | Source is `"unknown"` — no data to assess |

**Rule:** `source: "official"` can have `confidence: "high"` or `"medium"` (based on age).
`source: "unknown"` must have `confidence: "none"`.
`source: "inferred"` can have `confidence: "medium"` or `"low"` (based on inference strength).
`source: "country_default"` must have `confidence: "low"`.

#### `last_verified` · `string (ISO date) | null`
The date when a human or trusted automated process last confirmed this specific
requirement against the source. Format: `"YYYY-MM-DD"`.

Null means it has never been verified. The age of `last_verified` is the primary
input for downgrading confidence from `"high"` to `"medium"` over time.

**Staleness policy (suggested, not enforced in schema):**
- `last_verified` within 12 months → eligible for `confidence: "high"`
- `last_verified` 12–36 months ago → maximum `confidence: "medium"`
- `last_verified` > 36 months ago → maximum `confidence: "low"`
- `last_verified: null` → `confidence` stays at whatever was declared (often `"none"`)

---

### `language` Sub-Section

Describes the minimum language proficiency a student must demonstrate for admission.
This is distinct from `language_of_instruction` (existing field), which says what
language the program is *taught* in. This section says what the student must *prove*.

#### `min_cefr` · `string | null`
Minimum CEFR level required for admission. One of: `"A1"`, `"A2"`, `"B1"`, `"B2"`,
`"C1"`, `"C2"`. Null if unknown.

Most programs taught in German require C1. Most programs taught in English require B2.
But this is not universal — always verify.

#### `accepted_tests` · `array of AcceptedTest`
The language certificates the program explicitly accepts as proof of proficiency.
Empty array means none recorded (different from "no tests accepted").

**`AcceptedTest` item shape:**
```json
{
  "test_id":        "testdaf",
  "test_name":      "TestDaF",
  "min_score":      "TDN 4 in each section",
  "cefr_equivalent": "C1",
  "notes":          null
}
```

| Field | Type | Description |
|---|---|---|
| `test_id` | `string` | Stable lowercase identifier. Use: `"ielts"`, `"toefl"`, `"testdaf"`, `"dsh"`, `"goethe_b2"`, `"goethe_c1"`, `"delf"`, `"dalf"`, `"cae"`, `"cpe"`, `"pte"`, `"duolingo"` |
| `test_name` | `string` | Display name |
| `min_score` | `string \| null` | Required score as a string to accommodate formats like `"TDN 4"`, `"6.5"`, `"90"`, `"Band 7"` |
| `cefr_equivalent` | `string \| null` | The CEFR level this score corresponds to |
| `notes` | `string \| null` | Any qualification (e.g., `"minimum 6.0 in Writing"`) |

#### `native_speaker_exempt` · `boolean | null`
`true` if native speakers of the instruction language are exempt from submitting a
language certificate. `null` if unknown. This is common for German programs when the
applicant holds a German Abitur.

---

### `academic` Sub-Section

GPA floor and prerequisite courses for admission. This data is structurally absent
from all 94 current programs — this section will be `source: "unknown"` for all
existing records until populated.

#### `min_gpa_4_0` · `float | null`
Minimum GPA on the 4.0 scale. Null if the university does not publish a GPA cutoff
or if the data is unknown. Where universities publish a cutoff on a different scale
(e.g., German 1.5, Turkish YÖK 4.0), convert and store the 4.0 equivalent here
and put the original in `min_gpa_local_note`.

#### `min_gpa_local_note` · `string | null`
Free-text note explaining the GPA requirement in the local grading system.
Example: `"Minimum 2.5 on German 1.0–5.0 scale (Bavarian formula applied)"`.

#### `prerequisite_courses` · `array of string`
List of specific courses or subjects required before admission. Empty array means
none recorded. Example: `["Linear Algebra", "Calculus I & II", "Physics I"]`.

---

### `portfolio` Sub-Section

Whether a creative portfolio is required for admission and how it must be submitted.

**Important:** The existing field `requires_portfolio` (boolean, derived from `career_tags`)
is the matching engine's signal. This section is the human-verified version.
When `source == "official"` and `confidence == "high"`, prefer this section over the
inferred boolean for display. The matching engine always uses the existing field.

#### `required` · `boolean | null`
`true` — portfolio is required. `false` — explicitly not required. `null` — unknown.

#### `format` · `string | null`
How the portfolio must be submitted. One of: `"digital"`, `"physical"`, `"both"`, `null`.

#### `max_pieces` · `integer | null`
Maximum number of works to include. Null if not specified.

#### `accepted_media` · `array of string`
Types of work the portfolio may include. Example: `["drawings", "3d_models", "photography", "digital_art"]`.
Empty array means no restrictions recorded.

---

### `interview` Sub-Section

Whether an interview or entrance examination is required as part of the admission process.

#### `required` · `boolean | null`
`true`, `false`, or `null` (unknown).

#### `format` · `string | null`
One of: `"in_person"`, `"online"`, `"phone"`, `"asynchronous_video"`, `null`.

#### `duration_minutes` · `integer | null`
Expected interview length. Null if not specified.

---

### `standardized_tests` Sub-Section

Whether standardized admissions tests (SAT, ACT, GRE, GMAT, etc.) are required.
Note: language proficiency tests belong in `language.accepted_tests`, not here.
This section is for subject-matter and aptitude tests.

#### `required` · `boolean | null`
`true`, `false`, or `null` (unknown). For most European programs, this will eventually
be `false` — standardized tests are largely a US/UK/Canadian convention.

#### `items` · `array of StandardizedTest`
List of accepted or required tests.

**`StandardizedTest` item shape:**
```json
{
  "test_id":               "sat",
  "test_name":             "SAT",
  "min_score":             "1400",
  "min_score_per_section": null,
  "is_mandatory":          false,
  "notes":                 "Optional but recommended for US-format programs"
}
```

| Field | Type | Description |
|---|---|---|
| `test_id` | `string` | Stable identifier: `"sat"`, `"act"`, `"gre_general"`, `"gre_subject"`, `"gmat"`, `"lsat"`, `"mcat"` |
| `test_name` | `string` | Display name |
| `min_score` | `string \| null` | Required score as string (scales differ: SAT is 400–1600, GRE is 130–170 per section) |
| `min_score_per_section` | `string \| null` | Section-level minimums if applicable |
| `is_mandatory` | `boolean \| null` | `true` = required, `false` = optional/recommended, `null` = unknown |
| `notes` | `string \| null` | Any qualification |

---

### `required_documents` Sub-Section

The list of documents a student must submit with their application.

#### `items` · `array of RequiredDocument`
Ordered list of documents. Most critical first.

**`RequiredDocument` item shape:**
```json
{
  "doc_id":                       "transcript_apostille",
  "label":                        "Official Transcript (Apostilled)",
  "is_mandatory":                 true,
  "apostille_required":           true,
  "certified_translation_required": true,
  "notes":                        "Must be translated to German by a sworn translator."
}
```

| Field | Type | Description |
|---|---|---|
| `doc_id` | `string` | Stable identifier. Use a small controlled vocabulary: `"transcript"`, `"transcript_apostille"`, `"diploma"`, `"diploma_apostille"`, `"language_certificate"`, `"motivation_letter"`, `"personal_statement"`, `"cv"`, `"reference_letter"`, `"portfolio"`, `"passport_copy"`, `"photo"`, `"application_form"`, `"studienkolleg_cert"`, `"birth_certificate"` |
| `label` | `string` | Human-readable name (Turkish or English, consistent across the dataset) |
| `is_mandatory` | `boolean \| null` | `true` = required, `false` = optional/recommended, `null` = unknown |
| `apostille_required` | `boolean \| null` | Whether the document must carry a Hague Apostille stamp |
| `certified_translation_required` | `boolean \| null` | Whether a sworn/certified translation must accompany the original |
| `notes` | `string \| null` | Any qualification or clarification |

**Recommended `doc_id` vocabulary** (extend as needed, never rename existing values):

| doc_id | Description |
|---|---|
| `transcript` | Official academic transcript (no apostille) |
| `transcript_apostille` | Official transcript with Apostille |
| `diploma` | Diploma or graduation certificate |
| `diploma_apostille` | Diploma with Apostille |
| `language_certificate` | Language proficiency certificate (links to `language.accepted_tests`) |
| `motivation_letter` | Motivation letter / letter of intent |
| `personal_statement` | Personal statement (common for UK/US programs) |
| `cv` | Curriculum vitae / résumé |
| `reference_letter` | Academic or professional reference letter |
| `portfolio` | Creative portfolio (physical or digital) |
| `passport_copy` | Copy of identity page of passport |
| `photo` | Passport-format photograph |
| `application_form` | University's own application form (for direct applicants) |
| `studienkolleg_cert` | Feststellungsprüfung certificate from Studienkolleg |
| `birth_certificate` | Birth certificate (required by some countries for visa) |

---

### `application_platform` Sub-Section

How and where the student submits their application.

#### `primary` · `string | null`
The main platform. Use a controlled vocabulary:

| Value | Platform |
|---|---|
| `"uni-assist"` | uni-assist (Germany — many but not all universities) |
| `"studielink"` | Studielink (Netherlands — all Dutch bachelor programs) |
| `"ucas"` | UCAS (UK — all undergraduate programs) |
| `"cao"` | CAO (Ireland — all undergraduate programs) |
| `"campus-france"` | Campus France (France — required for many nationalities) |
| `"common-app"` | Common App (USA) |
| `"direct"` | University's own application portal |
| `"hochschulstart"` | Hochschulstart / Stiftung (Germany — medicine, pharmacy, dentistry only) |

#### `primary_url` · `string (URL) | null`
URL of the primary platform (e.g., `"https://my.uni-assist.de"`).
This is the platform homepage, not the university-specific page within the platform.

#### `direct_application_url` · `string (URL) | null`
If the university also accepts direct applications (or requires them), the URL
of the university's own application portal. Null if not applicable.

---

### `application_deadlines` Sub-Section

When applications must be submitted.

#### `rolling_admissions` · `boolean | null`
`true` if the university reviews applications as they arrive and closes once filled.
`false` if there are fixed rounds. `null` if unknown.

#### `items` · `array of ApplicationDeadline`
One entry per intake/round combination.

**`ApplicationDeadline` item shape:**
```json
{
  "round":     "main",
  "intake":    "winter",
  "date":      null,
  "year_note": "Typically mid-May for the following winter semester",
  "notes":     "Exact date varies each year."
}
```

| Field | Type | Description |
|---|---|---|
| `round` | `string` | One of: `"early"`, `"main"`, `"late"`, `"rolling"` |
| `intake` | `string` | One of: `"fall"`, `"winter"`, `"spring"`, `"summer"`, `"rolling"` |
| `date` | `string (ISO date) \| null` | Exact deadline as `"YYYY-MM-DD"`. Null if not yet known. |
| `year_note` | `string \| null` | A non-date hint when the exact date is not available. Example: `"Typically mid-May"`. Null if date is exact. |
| `notes` | `string \| null` | Any qualification — submission system timezone, document deadlines vs. application deadline, etc. |

---

## Source × Confidence Compatibility Matrix

| source | confidence: "high" | confidence: "medium" | confidence: "low" | confidence: "none" |
|---|---|---|---|---|
| `"official"` | ✅ Verified ≤ 1 year ago | ✅ Verified > 1 year ago | ❌ Not valid | ❌ Not valid |
| `"inferred"` | ❌ Not valid | ✅ Strong inference | ✅ Weak inference | ❌ Not valid |
| `"country_default"` | ❌ Not valid | ❌ Not valid | ✅ Always low | ❌ Not valid |
| `"unknown"` | ❌ Not valid | ❌ Not valid | ❌ Not valid | ✅ Always none |

Any combination marked ❌ is a schema violation. Validation tooling should enforce this.

---

## What the Preparation Engine Does With This Schema

The Preparation Engine (Layer 1: RequirementExtractor) reads these fields and builds
`RequirementAssessment` objects. Its fallback behavior when sections are missing data:

| Section state | Engine behavior |
|---|---|
| `source: "official", confidence: "high"` | Uses data directly as the authoritative requirement |
| `source: "official", confidence: "medium"` | Uses data, adds `"low"` confidence warning in `data_gaps[]` |
| `source: "inferred", confidence: "medium"` | Uses data, marks `source_confidence: "medium"` on the assessment |
| `source: "country_default", confidence: "low"` | Uses data, marks `source_confidence: "low"` on the assessment |
| `source: "unknown"` or `null` | Falls back to country inference tables in `preparation.py`; marks requirement as `status: "unknown"` |

The `requirements` section is the authoritative source. Country inference tables in
`preparation.py` are the fallback. Once a field in `requirements` is populated with
`source: "official"`, the country inference table should not override it.

---

## Compatibility Rules

### What Must Never Change
- All existing top-level program fields
- `language_of_instruction` — used by matching engine Stage 4 (language gate)
- `requires_portfolio` — used by matching engine score weighting
- `scholarships`, `quality_score`, `ranking_tier`, `career_tags`, etc.

### Relationship Between Existing Fields and Requirements

| Existing field | Requirements equivalent | Relationship |
|---|---|---|
| `language_of_instruction` | *(no equivalent)* | Existing = instruction medium; requirements.language = admission threshold. Different concepts. |
| `requires_portfolio` | `requirements.portfolio.required` | Existing = inferred boolean for matching. requirements = human-verified truth. Both can coexist. |
| *(absent)* | `requirements.interview.required` | Net new field. No existing equivalent. |
| *(absent)* | `requirements.standardized_tests` | Net new field. No existing equivalent. |
| *(absent)* | `requirements.required_documents` | Net new field. No existing equivalent. |
| *(absent)* | `requirements.application_platform` | Net new field. No existing equivalent. |
| *(absent)* | `requirements.application_deadlines` | Net new field. No existing equivalent. |
| *(absent)* | `requirements.academic.min_gpa_4_0` | Net new field. No existing equivalent. |

---

## Population Order (When Implementation Begins)

When it is time to populate `requirements` for the 94 current programs:

1. **Run a migration script** to add an empty `requirements` shell (all nulls, `_schema_version: 1`,
   `_generated_by: "migration_script"`) to every program entry that does not already have one.

2. **Infer what can be inferred** from existing fields:
   - `requirements.portfolio.required` ← `requires_portfolio` (existing field)
     → `source: "inferred", confidence: "medium"`
   - `requirements.language.min_cefr` ← derive from `language_of_instruction` + typical country standard
     → `source: "country_default", confidence: "low"`

3. **Apply country defaults** from the Preparation Engine's inference tables
   for `required_documents` and `application_platform`.
   → `source: "country_default", confidence: "low"`

4. **Manual or scraper verification** to upgrade fields to
   `source: "official", confidence: "high"` with real `source_url` and `last_verified` dates.

Do not skip to step 4 without step 1. Every program must have a valid schema shell
before any field is populated, so the Prepare page can render gracefully for all programs.

---

## Validation Rules (For Future Implementation)

```
REQUIRE: requirements._schema_version is integer
REQUIRE: source in ["official", "inferred", "country_default", "unknown"]
REQUIRE: confidence in ["high", "medium", "low", "none"]
REQUIRE: source == "unknown" → confidence == "none"
REQUIRE: source == "unknown" → all substantive fields in section are null or []
REQUIRE: source == "country_default" → confidence == "low"
REQUIRE: source == "inferred" → confidence in ["medium", "low"]
REQUIRE: source == "official" → confidence in ["high", "medium"]
REQUIRE: source_url is not null → source == "official"
REQUIRE: last_verified is ISO date or null
REQUIRE: portfolio.required is boolean or null (not string)
REQUIRE: interview.required is boolean or null (not string)
REQUIRE: standardized_tests.required is boolean or null (not string)
REQUIRE: rolling_admissions is boolean or null (not string)
REQUIRE: doc_id values are from the controlled vocabulary (warn on unknown values)
REQUIRE: test_id values are from the controlled vocabulary (warn on unknown values)
REQUIRE: application_platform.primary is from controlled vocabulary or null
```

---

## File Location

`/backend/app/data/programs.json` — each program object gains a `requirements` key.

No other files change. The matching engine in `matching.py` does not import or read
any `requirements` field.
