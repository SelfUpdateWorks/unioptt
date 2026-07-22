# Preparation Engine — Architecture Design

## 1. Position in the Stack

```
Student Profile (DB)
        │
        ▼
  Matching Engine          ← already implemented
  (matching.py)
        │  produces ProgramMatchResult per program
        ▼
  Preparation Engine       ← this document
  (preparation.py)
        │  produces PrepPlan per shortlisted program
        ▼
  Frontend: /results/prepare
```

The Preparation Engine is a **pure function**. It has no database access, no side effects, and no stochastic output. Given the same inputs, it always returns the same plan. It runs on-demand — called once per shortlisted program when the student opens the Prepare workspace.

**Critical design constraint:** The matching engine is the single source of truth for academic eligibility gaps (`remediation_steps`), financial gaps (`total_annual_cost_usd`, `net_tuition_usd`, `scholarships_awarded`), language gaps (`requires_portfolio`, stage scores), and confidence signals. The Preparation Engine must consume these outputs, not recompute them.

---

## 2. Inputs

```python
class PrepEngineInput:
    student:        StudentVectorInput      # full profile from DB
    match_result:   ProgramMatchResult      # from matching engine
    program:        dict                    # raw entry from programs.json
    shortlist_entry: ShortlistEntry         # status, addedAt, lastViewedAt
```

### Why each input is needed

`student` — the engine is profile-driven. Language levels, budget, curriculum type, talents, prior applications, and psychometric scores all feed into requirement assessment.

`match_result` — carries the matching engine's already-computed outputs: `remediation_steps` (academic gaps), `requires_portfolio`, `scholarships_awarded`, `total_annual_cost_usd`, `confidence_label`, and `stage_scores`. These are authoritative and must not be recalculated.

`program` — the raw JSON record for fields the matching engine doesn't surface in `ProgramMatchResult`: `career_tags`, `program_type`, `is_research_university`, `has_arts_community`, `ranking_tier`, `esports_*`. Also needed for country-level inference.

`shortlist_entry` — provides status context (`"exploring"`, `"evaluating"`, `"first-choice"`) and timing (`addedAt`), which can personalise urgency framing.

---

## 3. Processing Layers

The engine has six sequential layers. Each layer takes the output of the previous.

```
Layer 1: RequirementExtractor
         │ reads: program + match_result
         │ emits: NormalizedRequirementSet
         ▼
Layer 2: StudentAssessor
         │ reads: student + match_result + NormalizedRequirementSet
         │ emits: AssessmentSet (status per requirement)
         ▼
Layer 3: GapClassifier
         │ reads: AssessmentSet
         │ emits: GapSet (grouped, blocking vs. non-blocking)
         ▼
Layer 4: TaskGenerator
         │ reads: GapSet + student + program
         │ emits: TaskList (parameterised task objects)
         ▼
Layer 5: ReadinessCalculator
         │ reads: AssessmentSet + TaskList
         │ emits: ReadinessResult (score, label, months)
         ▼
Layer 6: PrepPlanBuilder
         │ reads: all of the above
         │ emits: PrepPlan (final JSON)
```

---

## 4. Layer Specifications

### Layer 1 — RequirementExtractor

Reads the program record and match result. Produces a flat, normalised list of requirements with declared source and confidence for each.

**Source taxonomy:**
- `"program_data"` — field exists directly in programs.json
- `"match_output"` — value comes from ProgramMatchResult (computed by matching engine)
- `"country_inference"` — no program-level data; value derived from country-level rules hardcoded in preparation.py
- `"not_in_data"` — field is structurally absent from the schema; cannot be determined

**Requirements extracted per program:**

| Requirement ID | Category | Source | Confidence |
|---|---|---|---|
| `lang_{code}` | language | program_data | high |
| `gpa_floor` | academic | country_inference | medium |
| `curriculum_compatibility` | academic | match_output (remediation_steps) | high |
| `remediation_{n}` | academic | match_output | high |
| `portfolio` | portfolio | program_data (tag-derived) | medium |
| `budget_sufficiency` | financial | match_output | high |
| `scholarship_{name}` | financial | program_data | high |
| `doc_{type}` | documents | country_inference | medium |
| `application_platform` | application | country_inference | low |
| `application_deadline` | application | not_in_data | none |

**Country inference tables (hardcoded in preparation.py):**

```python
COUNTRY_DOCUMENTS = {
    "Germany":     ["official_transcript_apostille", "motivation_letter",
                    "cv", "language_certificate", "studienkolleg_cert_if_applicable"],
    "UK":          ["ucas_personal_statement", "reference_letters_x2",
                    "official_transcript", "language_certificate"],
    "Netherlands": ["motivation_letter", "official_transcript", "cv", "language_certificate"],
    "France":      ["dossier_campus_france", "motivation_letter", "official_transcript"],
    "Canada":      ["official_transcript", "reference_letters_x2",
                    "statement_of_purpose", "cv"],
    "Ireland":     ["cao_application", "official_transcript", "language_certificate"],
    "Australia":   ["official_transcript", "reference_letters_x2",
                    "personal_statement", "language_certificate"],
    "Denmark":     ["official_transcript", "motivation_letter", "language_certificate"],
    "Japan":       ["official_transcript", "language_certificate",
                    "recommendation_letter", "study_plan"],
    "Singapore":   ["official_transcript", "recommendation_letters_x2",
                    "personal_statement", "sat_score_if_applicable"],
    "Hong Kong":   ["official_transcript", "recommendation_letters_x2",
                    "personal_statement"],
    "USA":         ["common_app_or_direct", "official_transcript",
                    "recommendation_letters_x2", "personal_essay", "sat_or_act_optional"],
    "_default":    ["official_transcript", "motivation_letter", "cv"],
}

COUNTRY_PLATFORMS = {
    "Germany":     ("uni-assist",   "low"),   # or direct — varies by university
    "UK":          ("ucas",         "high"),  # UCAS is universal for UG
    "Netherlands": ("studielink",   "high"),
    "France":      ("campus-france","high"),
    "Canada":      ("direct",       "medium"),
    "Ireland":     ("cao",          "high"),
    "Australia":   ("direct",       "medium"),
    "USA":         ("common-app",   "medium"),# or direct
    "_default":    ("direct",       "low"),
}
```

The confidence tuple in `COUNTRY_PLATFORMS` is the `source_confidence` for that platform requirement.

---

### Layer 2 — StudentAssessor

For each requirement, compares it against student data. Returns a structured `RequirementAssessment`.

**Assessment result shape:**
```python
class RequirementAssessment:
    req_id:         str
    status:         Literal["met", "partial", "missing", "unknown", "not_required"]
    required_value: Any           # what the program needs
    student_value:  Any | None    # what the student has
    gap_magnitude:  int | float | None  # quantified shortfall (CEFR steps, USD, etc.)
    gap_description: str | None   # human-readable gap summary
    is_blocking:    bool          # can student apply without resolving this?
    notes:          str | None
```

**Status semantics:**
- `met` — student fully satisfies this requirement right now.
- `partial` — student has a foothold (e.g., B2 when C1 required) but needs improvement. Degree of partiality expressed in `gap_magnitude`.
- `missing` — student has nothing in this category at all.
- `unknown` — insufficient data to determine (either program data missing, or student has not entered the relevant profile field).
- `not_required` — this requirement does not apply to this student's situation (e.g., portfolio for a non-portfolio program; Studienkolleg for an Abitur student).

**Assessment logic per requirement type:**

**Language (`lang_{code}`):**
```
student_lang = lookup student.languages by language_code
if student_lang absent:
    → status="missing", is_blocking=True
else:
    gap = CEFR_RANK[required_cefr] - CEFR_RANK[student_lang.cefr_level]
    if gap <= 0:    → status="met"
    elif gap == 1:  → status="partial", gap_magnitude=1
    else:           → status="missing", gap_magnitude=gap
    is_blocking = True (language gate is always hard)
```

**Academic — remediation steps:**
The matching engine already computed `match_result.remediation_steps`. The Preparation Engine does not recompute academic gaps. Instead:
```
for i, step in enumerate(match_result.remediation_steps):
    → RequirementAssessment(
        req_id=f"remediation_{i}",
        status="missing",
        required_value=step,       # the step text IS the requirement
        student_value=None,
        is_blocking=(i == 0),      # first remediation step is primary blocker
      )
```
If `remediation_steps` is empty:
```
    → RequirementAssessment(req_id="academic_clear", status="met")
```

**Portfolio:**
```
if not match_result.requires_portfolio:
    → status="not_required"
else:
    has_art = any(t.category == "ART" for t in student.talents)
    if has_art:    → status="met", note="Mevcut sanat porföyünü düzenle"
    else:          → status="missing", is_blocking=True
```

**Budget sufficiency:**
```
total_cost = match_result.total_annual_cost_usd
budget     = student.max_annual_budget_usd
if budget == 0:
    → status="unknown"
elif total_cost <= budget:
    → status="met", surplus = budget - total_cost
else:
    deficit = total_cost - budget
    net_after_auto_scholarships = match_result.net_tuition_usd + (monthly_living * 12)
    if net_after_auto_scholarships <= budget:
        → status="partial", gap_magnitude=deficit,
          note="Otomatik burslar uygulandı — bütçe sınırı içinde"
    else:
        → status="missing", gap_magnitude=deficit, is_blocking=False
          # financial gap is not hard-blocking but is urgent
```

**Scholarship (apply-required type):**
```
apply_scholarships = [s for s in match_result.scholarships_awarded if s.startswith("🏅")]
for s in apply_scholarships:
    → status="unknown"  # student must apply — we can't know if they will
      is_blocking=False, note="Başvuru gerekli — otomatik değil"
```

**Document requirements:**
```
all documents → status="unknown"
# We don't track document readiness in the student profile.
# Status stays unknown; tasks are generated to prompt action.
# This is the correct graceful degradation path.
```

**Application platform:**
```
→ status="unknown" (we cannot verify the student has started/completed application)
```

**Application deadline:**
```
if field not in program data:
    → status="unknown", source="not_in_data"
    # Warning generated; task generated to verify with university
```

---

### Layer 3 — GapClassifier

Groups assessments by category. Computes per-group readiness. Identifies blocking chains.

**Group readiness formula (per group):**
```
met_count     = count(status == "met")
total_known   = count(status in ["met", "partial", "missing"])
unknown_count = count(status == "unknown")

if total_known == 0:
    group_readiness = 50.0   # no data → neutral, not penalised
else:
    partial_credit = sum(1 - (gap_magnitude / MAX_GAP_FOR_TYPE) for partials)
    group_readiness = ((met_count + partial_credit) / total_known) * 100
```

Where `MAX_GAP_FOR_TYPE`:
- Language: 5 (A1 to C2 = 5 steps)
- Academic: number of total possible remediation steps (capped at 3)
- Financial: student budget (gap as % of budget)

**Blocking chain detection:**
A requirement is `is_blocking = True` if resolving it is a precondition for submitting an application. The TaskGenerator uses this to set `depends_on` chains in the task list.

**Standard blocking status per category:**
- Language: always blocking
- Curriculum gate (Studienkolleg, etc.): always blocking
- Portfolio (when required): blocking
- Budget deficit: non-blocking (can apply and hope for aid)
- Documents: conditionally blocking (transcript required; motivation letter required but can be written late)
- Deadline: blocking in the sense of urgency, but status is unknown

---

### Layer 4 — TaskGenerator

For each gap in the GapSet, generates one or more Task objects. Tasks are **parameterised from gap data** — no hardcoded task lists.

**Task shape:**
```python
class PrepTask:
    task_id:                str
    category:               str       # language | academic | portfolio |
                                      # financial | documents | application
    priority:               Literal["critical", "high", "medium", "low"]
    is_blocking:            bool
    title:                  str       # concise, actionable
    body:                   str       # detail with personalised values
    cta_label:              str | None   # button label for external resource
    cta_url:                str | None   # deeplink to resource
    estimated_duration_months: int    # 0 = can be done within a week
    effort_level:           Literal["low", "medium", "high"]
    completion_signal:      str       # what "done" looks like (concrete)
    depends_on:             list[str] # task_ids that must complete first
    derived_from:           str       # requirement id that generated this task
```

**Priority assignment rules:**
```
critical  = is_blocking AND estimated_duration_months >= 6
high      = is_blocking AND estimated_duration_months < 6
            OR non-blocking AND estimated_duration_months >= 6
medium    = non-blocking AND estimated_duration_months 1-5
low       = non-blocking AND estimated_duration_months == 0 (a few hours/days)
```

**Task generation per gap type:**

**Language gap (1 CEFR step, e.g., B2 → C1):**
```
Task(
  task_id         = f"t_lang_{lang_code.lower()}_to_{target_cefr.lower()}",
  priority        = "critical" if gap >= 2 else "high",
  title           = f"{LANG_NAMES[lang]} {target_cefr} seviyesine ulaş",
  body            = f"Mevcut {student_cefr} seviyenle {target_cefr} arasında "
                    f"{gap} CEFR basamağı var — yaklaşık {gap * 250}-{gap * 350} saat çalışma.",
  estimated_duration_months = gap * 6,
  completion_signal = EXAM_FOR[lang][target_cefr],
  # e.g. "TestDaF TDN 4+ veya Goethe-Institut C1 sertifikası"
  effort_level    = "high",
  is_blocking     = True
)
```

**Studienkolleg requirement:**
```
Task(
  task_id         = "t_studienkolleg",
  priority        = "critical",
  title           = "Studienkolleg'e başvur ve Feststellungsprüfung'u geç",
  body            = "Anadolu Lisesi mezunları olarak Almanya'daki üniversitelere "
                    "doğrudan kayıt yapılamaz. Studienkolleg, üniversite öncesi 1 yıllık "
                    "denklik programıdır. Başvurular genellikle 1 yıl öncesinden başlar.",
  estimated_duration_months = 12,
  completion_signal = "Feststellungsprüfung geçildi — Hochschulzugangsberechtigung alındı",
  depends_on      = [lang_task_id]  # Studienkolleg after C1, not before
  effort_level    = "high",
  is_blocking     = True
)
```

**Portfolio missing:**
```
Task(
  task_id         = f"t_portfolio_{program_type.lower()}",
  priority        = "critical",
  title           = f"{program_type} portfolyosu oluştur",
  body            = f"{match_result.university_name} programı portfolyo gerektiriyor. "
                    f"Mevcut çalışmalarını dijital formatta derle — proje açıklamaları, "
                    f"süreç fotoğrafları ve tamamlanmış işler.",
  estimated_duration_months = 3,
  completion_signal = "10-20 çalışmadan oluşan, açıklamalı dijital portfolyo",
  effort_level    = "high",
  is_blocking     = True
)
```

**Budget deficit (non-blocking):**
```
deficit_monthly = deficit / 12
Task(
  task_id         = "t_budget_gap",
  priority        = "high",
  title           = f"Yıllık ${deficit:,.0f} finansman açığını kapat",
  body            = f"Tahmini yıllık maliyet ${total_cost:,.0f}, bütçen ${budget:,.0f}. "
                    f"Açık: ${deficit:,.0f}/yıl. Aşağıdaki burs fırsatlarını değerlendir.",
  estimated_duration_months = 6,
  completion_signal = "Burs başvurusu onaylandı veya alternatif finansman planı hazırlandı",
  effort_level    = "medium"
)
```

**Apply-required scholarship:**
```
for scholarship in apply_scholarships:
  Task(
    task_id         = f"t_schol_{slugify(scholarship)}",
    priority        = "high",
    title           = f"{scholarship_name} için başvur",
    body            = notes_from_program_data if available else generic_desc,
    estimated_duration_months = 2,
    completion_signal = "Başvuru tamamlandı ve gönderildi",
    effort_level    = "medium"
  )
```

**Document — apostille + transcript:**
```
Task(
  task_id         = "t_doc_transcript_apostille",
  priority        = "high",
  title           = "Resmi transkript apostil'le",
  body            = "Türkiye'den yurtdışına gönderilecek belgeler Dışişleri Bakanlığı "
                    "veya noter apostili gerektirir. İşlem 2-4 hafta sürebilir.",
  estimated_duration_months = 0,
  effort_level    = "low",
  completion_signal = "Apostil'li transkript elde edildi"
)
```

**Motivation letter:**
```
Task(
  task_id         = "t_doc_motivation",
  priority        = "medium",
  title           = "Motivasyon mektubu yaz",
  body            = f"{match_result.university_name} için kişiselleştirilmiş bir motivasyon "
                    f"mektubu hazırla. Kariyer hedeflerini ve bu programı neden seçtiğini "
                    f"500-800 kelimeyle anlat.",
  estimated_duration_months = 0,
  effort_level    = "medium",
  completion_signal = "500-800 kelimelik, programa özgü, gözden geçirilmiş taslak"
)
```

**Deadline verification (data gap task):**
```
Task(
  task_id         = "t_deadline_verify",
  priority        = "critical",
  title           = "Başvuru tarihini doğrula",
  body            = f"{match_result.university_name} için başvuru tarihi sistemimizde "
                    f"kayıtlı değil. Geç kalma riskini ortadan kaldırmak için "
                    f"resmi web sitesini kontrol et.",
  estimated_duration_months = 0,
  effort_level    = "low",
  completion_signal = "Başvuru tarihi not edildi, takvime eklendi",
  cta_label       = f"{match_result.university_name} web sitesi",
  cta_url         = None   # not in data — cannot auto-generate
)
```

---

### Layer 5 — ReadinessCalculator

**Group weights (default):**
```python
GROUP_WEIGHTS = {
    "language":    0.30,
    "academic":    0.30,
    "portfolio":   0.15,  # redistributed if not_required
    "financial":   0.15,
    "documents":   0.05,
    "application": 0.05,
}
```

**Weight redistribution when portfolio not required:**
The portfolio weight (0.15) is split equally between language (0.075 added) and academic (0.075 added).

**Overall readiness formula:**
```
overall_readiness = sum(
    effective_weight[group] * group_readiness[group]
    for group in active_groups
)
# Result: 0.0 – 100.0, rounded to nearest integer
```

**Readiness label mapping:**
```
90–100  → "Başvuruya Hazır"       (green)
70–89   → "Neredeyse Hazır"       (teal)
50–69   → "Hazırlık Sürecinde"    (amber)
30–49   → "Önemli Adımlar Gerekli"(orange)
0–29    → "Erken Aşama"           (red)
```

**Critical path — `estimated_ready_in_months`:**
Build a directed acyclic graph from `task.depends_on` chains. The critical path is the longest chain by sum of `estimated_duration_months` in the path. Parallel tasks do not add to the critical path.

```python
def critical_path_months(tasks: list[PrepTask]) -> int:
    # Build adjacency: task_id → duration
    # DFS from all leaf tasks (no dependents)
    # Return max path length
    ...
    return max_months + 1  # +1 month buffer for application processing
```

---

### Layer 6 — PrepPlanBuilder

Assembles all layer outputs into the final `PrepPlan` object.

---

## 5. Complete Output Schema

Every field in the JSON output is documented below.

```json
{
  // ── Identity ──────────────────────────────────────────────────────────────
  "program_id": "prog_002",
  // Source: program["id"]. Stable identifier for cache keying.

  "university_name": "Technical University of Munich (TUM)",
  // Source: match_result.university_name

  "program_name": "Computer Science (Informatik)",
  // Source: match_result.program_name

  "country": "Germany",
  // Source: match_result.country. Drives country-inference rules.

  "generated_at": "2025-01-15T10:00:00Z",
  // ISO timestamp of plan generation. Used by frontend to show staleness.

  // ── Shortlist context ─────────────────────────────────────────────────────
  "shortlist_status": "evaluating",
  // Source: shortlist_entry.status. One of: exploring | evaluating | first-choice.
  // Used by frontend to frame urgency ("Birinci tercihin için hazırlan").

  "match_score": 83,
  // Source: match_result.match_score. Displayed as context, not used in plan logic.

  "confidence_label": "Çok Yüksek",
  // Source: match_result.confidence_label. Displayed as context.

  // ── Overall readiness ─────────────────────────────────────────────────────
  "overall_readiness": 45,
  // Integer 0–100. Computed by ReadinessCalculator (weighted group average).
  // This is NOT the match score. It measures how ready the student is to apply,
  // not how well the program fits them.

  "readiness_label": "Hazırlık Sürecinde",
  // Derived from overall_readiness band (see Layer 5 spec).

  "readiness_color": "amber",
  // One of: green | teal | amber | orange | red. For React badge coloring.

  "estimated_ready_in_months": 14,
  // Critical path calculation (longest blocking task chain).
  // Null if all blocking tasks have estimated_duration_months == 0.

  // ── Plan-level confidence ─────────────────────────────────────────────────
  "plan_confidence": "medium",
  // Overall confidence in the accuracy of this plan.
  // high   = all requirements sourced from program_data or match_output
  // medium = some requirements use country_inference
  // low    = one or more requirements are "not_in_data"
  // Logic: min(confidence of all requirement sources used)

  "plan_confidence_reasons": [
    "Başvuru tarihi veritabanında yok — üniversiteden doğrulama gerekli",
    "Belge listesi program verisi değil, ülke genellemesine dayanıyor"
  ],
  // Human-readable explanations for why plan_confidence is not "high".
  // Empty list when plan_confidence == "high".

  // ── Requirement groups ────────────────────────────────────────────────────
  "requirement_groups": [
    {
      "group_id": "language",
      // Fixed: language | academic | portfolio | financial | documents | application

      "group_label": "Dil Yeterliliği",
      // Display label. Turkish.

      "icon": "🌐",
      // Emoji for the group card header.

      "group_status": "gap",
      // Aggregate status across requirements in this group.
      // met          = all requirements are "met"
      // partial      = at least one is "partial", none are "missing"
      // gap          = at least one is "missing" or "partial"
      // unknown      = all requirements are "unknown" (no data)
      // not_required = group does not apply (portfolio when not required)

      "effective_weight": 0.375,
      // Final weight after redistribution (original 0.30 + 0.075 from portfolio).
      // Used by frontend to show relative importance.

      "group_readiness": 60,
      // 0–100 readiness within this group (see Layer 3 formula).

      "requirements": [
        {
          "req_id": "lang_DE",
          // Unique within the plan. Format: {category}_{qualifier}.

          "label": "Almanca C1 Yeterliliği",
          // Human-readable requirement name. Turkish.

          "status": "partial",
          // One of: met | partial | missing | unknown | not_required

          "required_value": "C1",
          // What the program requires. Type varies by requirement (string, number, bool).

          "student_value": "B2",
          // What the student currently has. Null if unknown.

          "gap_magnitude": 1,
          // Quantified shortfall. Units depend on type:
          //   language:  CEFR steps (int)
          //   financial: USD deficit (float)
          //   academic:  count of unmet remediation steps (int)
          //   other:     null
          // Null when status is "met", "unknown", or "not_required".

          "gap_description": "1 CEFR seviyesi eksik (B2 → C1)",
          // Human-readable gap summary. Null when no gap.

          "source": "program_data",
          // Where this requirement came from: program_data | match_output |
          // country_inference | not_in_data

          "source_confidence": "high",
          // high   = from verified program data or matching engine output
          // medium = country-level inference
          // low    = platform inference (varies by university)
          // none   = structurally absent from data

          "last_verified": null,
          // ISO date string if program data has a last_verified field.
          // Null for all current records (field not yet in schema).

          "is_blocking": true,
          // True if this requirement must be met before the student can apply.
          // Blocking requirements are surfaced first in the UI.

          "blocking_reason": "Dil gerekliliği karşılanmadan başvuru kabul edilmez"
          // Present only when is_blocking == true.
        }
      ]
    },

    {
      "group_id": "academic",
      "group_label": "Akademik Hazırlık",
      "icon": "📚",
      "group_status": "gap",
      "effective_weight": 0.375,
      "group_readiness": 50,
      "requirements": [
        {
          "req_id": "academic_clear",
          // Special: emitted INSTEAD of individual remediations when list is empty.
          "label": "Tüm akademik gereklilikler karşılanıyor",
          "status": "met",
          "source": "match_output",
          "source_confidence": "high",
          "is_blocking": false
        },
        {
          "req_id": "remediation_0",
          // Derived from match_result.remediation_steps[0].
          // Ordinal suffix indicates priority order.
          "label": "Dil sınavı hazırlığı (IELTS / TOEFL)",
          // Directly the text from remediation_steps.
          "status": "missing",
          "required_value": "Remediasyon adımı tamamlandı",
          "student_value": null,
          "source": "match_output",
          "source_confidence": "high",
          "is_blocking": true
        }
      ]
    },

    {
      "group_id": "portfolio",
      "group_label": "Portfolyo",
      "icon": "🎨",
      "group_status": "not_required",
      "effective_weight": 0.0,
      // Zero when not_required. Redistributed to other groups.
      "group_readiness": 100,
      "requirements": []
      // Empty when not required.
    },

    {
      "group_id": "financial",
      "group_label": "Finansal Hazırlık",
      "icon": "💰",
      "group_status": "partial",
      "effective_weight": 0.15,
      "group_readiness": 70,
      "requirements": [
        {
          "req_id": "budget_sufficiency",
          "label": "Yıllık maliyet bütçe içinde",
          "status": "met",
          "required_value": 11400,
          // total_annual_cost_usd (USD)
          "student_value": 25000,
          // student.max_annual_budget_usd
          "gap_magnitude": 0,
          "source": "match_output",
          "source_confidence": "high",
          "is_blocking": false
        },
        {
          "req_id": "scholarship_tev_daad",
          "label": "TEV-DAAD Almanya Bursu — başvuru gerekli",
          "status": "unknown",
          // unknown = student hasn't applied yet; we can't track completion
          "required_value": "Başvuru tamamlandı",
          "student_value": null,
          "source": "program_data",
          "source_confidence": "high",
          "is_blocking": false,
          "scholarship_amount_usd": 28000,
          // Surfaced for display. Source: program.scholarships[].amount_usd
          "scholarship_notes": "Postgraduate only; GPA ≥ 3.0 required"
          // Source: program.scholarships[].notes
        }
      ]
    },

    {
      "group_id": "documents",
      "group_label": "Belgeler",
      "icon": "📋",
      "group_status": "unknown",
      "effective_weight": 0.05,
      "group_readiness": 50,
      // All documents are unknown → neutral 50 (not 0)
      "requirements": [
        {
          "req_id": "doc_official_transcript_apostille",
          "label": "Resmi transkript (apostil'li)",
          "status": "unknown",
          "source": "country_inference",
          "source_confidence": "medium",
          "is_blocking": true,
          "blocking_reason": "Çoğu üniversite apostil'li transkript olmadan başvuruyu işleme almaz"
        },
        {
          "req_id": "doc_motivation_letter",
          "label": "Motivasyon mektubu",
          "status": "unknown",
          "source": "country_inference",
          "source_confidence": "medium",
          "is_blocking": false
        },
        {
          "req_id": "doc_cv",
          "label": "CV / Özgeçmiş",
          "status": "unknown",
          "source": "country_inference",
          "source_confidence": "medium",
          "is_blocking": false
        }
      ]
    },

    {
      "group_id": "application",
      "group_label": "Başvuru Süreci",
      "icon": "📨",
      "group_status": "unknown",
      "effective_weight": 0.05,
      "group_readiness": 50,
      "requirements": [
        {
          "req_id": "application_platform",
          "label": "uni-assist üzerinden başvur",
          "status": "unknown",
          "required_value": "uni-assist",
          "source": "country_inference",
          "source_confidence": "low",
          "is_blocking": false,
          "platform_note": "Bazı Alman üniversiteleri doğrudan başvuru alır — üniversiteden doğrula"
        },
        {
          "req_id": "application_deadline",
          "label": "Başvuru tarihi",
          "status": "unknown",
          "required_value": null,
          // Null because field is not in program data
          "source": "not_in_data",
          "source_confidence": "none",
          "is_blocking": true,
          "blocking_reason": "Tarihi bilmeden plan yapılamaz"
        }
      ]
    }
  ],

  // ── Prioritized task list ──────────────────────────────────────────────────
  "tasks": [
    // Tasks are ordered: critical → high → medium → low.
    // Within same priority: blocking before non-blocking.
    // Within same priority + blocking status: shorter duration first.
    {
      "task_id": "t_deadline_verify",
      // Unique within the plan. Used for depends_on references.

      "category": "application",
      // Matches group_id of the requirement that generated this task.

      "priority": "critical",
      // critical | high | medium | low (see Layer 4 priority rules)

      "is_blocking": true,
      // Mirrors the is_blocking of the source requirement.

      "title": "Başvuru tarihini doğrula",
      // Concise imperative. Max ~60 characters.

      "body": "TUM için başvuru tarihi sistemimizde kayıtlı değil. Geç kalma riskini önlemek için resmi web sitesini şimdi kontrol et.",
      // 1-3 sentence explanation with personalised values where possible.

      "cta_label": "TUM web sitesi",
      // Label for the call-to-action button. Null if no URL available.

      "cta_url": null,
      // Direct URL to the relevant resource. Null when not deterministically known.

      "estimated_duration_months": 0,
      // How long this task takes to complete.
      // 0 = can be done in hours/days
      // Values are estimates, not guarantees.

      "effort_level": "low",
      // low    = a few hours of focused work
      // medium = weeks of sustained effort
      // high   = months of intensive preparation

      "completion_signal": "Başvuru tarihi not edildi ve takvime eklendi",
      // Concrete description of what "done" looks like.
      // Never vague (not "finished" or "completed").

      "depends_on": [],
      // List of task_ids that must be completed before this task starts.
      // Empty = can start immediately.

      "derived_from": "application_deadline"
      // req_id that caused this task to be generated.
      // Used for debugging and audit trail.
    },
    {
      "task_id": "t_lang_DE_to_c1",
      "category": "language",
      "priority": "critical",
      "is_blocking": true,
      "title": "Almanca C1 seviyesine ulaş",
      "body": "Mevcut B2 seviyenden C1'e geçmek için yaklaşık 250–350 saat ek çalışma gerekiyor. En yaygın sertifika: TestDaF (TDN 4+) veya Goethe-Institut C1.",
      "cta_label": "Goethe-Institut C1 Hazırlık",
      "cta_url": "https://www.goethe.de/ins/tr/tr/kur/ort/ist.html",
      "estimated_duration_months": 6,
      "effort_level": "high",
      "completion_signal": "TestDaF TDN 4+ (her bölümde) veya Goethe C1 sertifikası elde edildi",
      "depends_on": [],
      "derived_from": "lang_DE"
    }
  ],

  // ── Flat lists for quick access ────────────────────────────────────────────
  "completed_requirements": [
    {
      "req_id": "budget_sufficiency",
      "label": "Yıllık maliyet bütçe içinde",
      "group": "financial"
    }
  ],
  // All requirements where status == "met".
  // Used by frontend for the "✓ Tamamlanan Gereklilikler" section.

  "missing_requirements": [
    {
      "req_id": "lang_DE",
      "label": "Almanca C1 Yeterliliği",
      "group": "language",
      "is_blocking": true
    }
  ],
  // All requirements where status in ["missing", "partial"].
  // Ordered: blocking first.

  "unknown_requirements": [
    {
      "req_id": "application_deadline",
      "label": "Başvuru tarihi",
      "group": "application",
      "reason": "not_in_data"
      // Reason categories: not_in_data | student_data_missing | country_inference_only
    }
  ],
  // All requirements where status == "unknown".
  // Frontend shows these with "?" icon and "Doğrulama gerekli" label.

  // ── Timeline ───────────────────────────────────────────────────────────────
  "timeline": {
    "estimated_ready_in_months": 14,
    // Critical path calculation. Null if no blocking tasks remain.

    "critical_path_labels": [
      "Almanca C1 (6 ay)",
      "Studienkolleg başvurusu + Feststellungsprüfung (12 ay, paralel başlar)"
    ],
    // Human-readable description of the longest blocking chain.
    // Empty list if all blocking requirements are met.

    "parallel_task_labels": [
      "Transkript apostil",
      "Motivasyon mektubu",
      "Burs başvurusu"
    ]
    // Tasks that can be done in parallel to the critical path.
  },

  // ── Warnings ───────────────────────────────────────────────────────────────
  "warnings": [
    {
      "warning_id": "w_deadline_unknown",
      "severity": "high",
      // high | medium | low
      "title": "Başvuru tarihi bilinmiyor",
      "body": "Başvuru tarihini bilmeden kritik yol hesabı yapılamıyor. Şimdi doğrula.",
      "action_label": "Tarihi Öğren",
      "action_task_id": "t_deadline_verify"
      // Links to the task that resolves this warning. Null if no specific task.
    },
    {
      "warning_id": "w_multiple_blockers",
      "severity": "high",
      "title": "2 kritik engel tespit edildi",
      "body": "Dil sertifikası ve Studienkolleg olmadan başvuru yapılamaz. Bu iki adım paralel yürütülebilir.",
      "action_label": null,
      "action_task_id": null
    }
  ],
  // Surfaced for prominent display. A warning is generated when:
  // - Any requirement has source_confidence == "none" (not_in_data)
  // - 2+ blocking requirements are missing
  // - estimated_ready_in_months > 18 (very long horizon)
  // - portfolio required but student has no art talent profile

  // ── Data transparency ──────────────────────────────────────────────────────
  "data_gaps": [
    {
      "field": "application_deadline",
      "impact": "Başvuru tarihine göre görev önceliklendirilemiyor",
      "workaround": "Doğrulama görevi oluşturuldu — öğrencinin manuel girmesi gerekiyor"
    },
    {
      "field": "required_documents",
      "impact": "Program bazlı belge listesi yok — ülke genellemesi kullanıldı",
      "workaround": "Almanya standart belge seti uygulandı (kaynak güveni: orta)"
    },
    {
      "field": "application_platform",
      "impact": "Başvuru platformu doğrulanamadı",
      "workaround": "Almanya için uni-assist varsayıldı (kaynak güveni: düşük)"
    }
  ]
  // Every data gap is surfaced here so the frontend can show a
  // "Bu plan %X programa özgü veri içeriyor" disclaimer.
}
```

---

## 6. Graceful Degradation Rules

The engine must never crash or return an empty plan due to missing data.

| Scenario | Behaviour |
|---|---|
| `student.max_annual_budget_usd == 0` | `budget_sufficiency` → `status="unknown"` |
| `student.languages` is empty | All language requirements → `status="missing"` |
| `match_result.remediation_steps` is empty | Single `academic_clear` requirement with `status="met"` |
| Program not in programs.json (lookup fails) | All country-inference requirements generated; all program-data requirements → `status="unknown"` |
| `program.scholarships` is empty | No scholarship tasks generated |
| `student.max_annual_budget_usd > 0` but no cost data | Financial requirements → `status="unknown"` |
| All requirements in a group are `unknown` | `group_readiness = 50` (neutral, not penalised) |
| Critical path calculation has circular deps | Log error, set `estimated_ready_in_months = null` |

---

## 7. What the Engine Must Not Do

These constraints are inviolable:

1. **Must not re-run matching logic.** Eligibility gates (`curriculum_gate`, language hard gate) belong to the matching engine. The preparation engine only acts on already-eligible programs.

2. **Must not modify match scores.** `overall_readiness` is a separate metric. A program with match_score=90 can have overall_readiness=20 (excellent fit, student is just not ready yet). These are orthogonal.

3. **Must not generate tasks from hardcoded lists.** Every task must trace back to a specific gap in `requirement_groups`. `derived_from` must always be populated.

4. **Must not invent deadlines.** If `application_deadline` is absent, the engine generates a "verify deadline" task. It never substitutes a guess.

5. **Must not use LLM calls.** All text is deterministic template interpolation. The output must be reproducible.

6. **Must not access the database.** The engine is a pure function. DB access belongs to the router that calls it.

---

## 8. Integration Points

**Called from:** a new FastAPI endpoint, e.g. `POST /api/match/prepare`

**Request body:**
```json
{
  "student_id": "...",
  "program_ids": ["prog_002", "prog_045", "prog_071"]
}
```
The router loads `StudentVectorInput` from DB, runs a cached match (or uses `kdde_match_results` from cache), then calls the Preparation Engine for each requested program.

**Response:** A list of `PrepPlan` objects, one per requested program. The frontend passes each to the `PrepCard` component on the Prepare workspace.

**Caching:** PrepPlans should be re-generated whenever the student updates their profile (cache invalidation key: `student_id + profile_updated_at`). Staleness is shown using `plan.generated_at`.

**Frontend consumption contract:**
- `requirement_groups` → rendered as expandable accordions per group
- `tasks` → rendered as a prioritized checklist
- `completed_requirements` → rendered as green chips
- `missing_requirements` → rendered as the primary action list
- `unknown_requirements` → rendered with `?` badges + "verify" links
- `warnings` → rendered as alert banners above the task list
- `data_gaps` → rendered as a collapsible "Plan güveni" section
- `overall_readiness` → rendered as a circular progress indicator
- `timeline.estimated_ready_in_months` → rendered as "~N ay sonra hazır"
