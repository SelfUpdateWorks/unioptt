# Prepare Page — API Contract

**Endpoint:** `GET /api/match/prepare/{program_slug}`  
**Auth:** JWT session — student identified from token, no student_id in URL.  
**Response:** Single `PrepareResponse` JSON object.  
**Pydantic schema:** `app/schemas/prepare.py`  

---

## Design Principles

**1. One round trip.** React renders the entire Prepare page from this single response. No secondary fetches, no client-side derivations, no enrichment calls.

**2. Presentation logic stays in the backend.** The backend pre-computes labels, colors, icon names, phase buckets, timeline positions, day counters, and `is_past` flags. React maps field → DOM — it never maps code → human text.

**3. Three layers of task information serve three UI zones.**  

| Layer | Field | UI Zone |
|---|---|---|
| Requirement state | `completed_requirements` / `missing_requirements` | Summary cards at top |
| Action items | `tasks[]` | "Ne yapmalıyım?" task list |
| Timeline view | `timeline` + `tasks[].timeline_*` | Gantt / milestone strip |

**4. Cross-referencing over duplication.** `missing_requirements[].task_ids` points into `tasks[]` by `task_id`. `timeline.phases[].task_ids` points into `tasks[]`. The task list is the single source of record — everything else references it.

**5. Null semantics are explicit.**  
- `null` = unknown / not yet populated  
- `false` = explicitly not required  
- `[]` = zero items recorded  

**6. Scores never recomputed downstream.** `program.match_score` is the value from the matching engine, frozen. `readiness.overall_readiness` is from `readiness.py`, frozen. Nothing in the frontend recomputes either.

---

## Endpoint Spec

```
GET /api/match/prepare/{program_slug}
Authorization: Bearer <jwt>

200 OK — PrepareResponse
404 Not Found — program_slug not in shortlist or not found
422 Unprocessable Entity — validation error
503 Service Unavailable — matching engine data not yet generated (redirect to /api/match)
```

The orchestrator (`preparation.py`) runs the pipeline:

```
1. Load StudentVectorInput from session
2. Look up ProgramMatchResult for this slug from cached match run
3. Look up program.requirements from programs.json
4. task_generator.generate_tasks(student, match_result, requirements) → tasks
5. readiness.calculate_readiness(tasks, requirements)              → ReadinessResult
6. PrepareResponseBuilder.build(student, match_result, requirements, tasks, readiness)
7. Return PrepareResponse
```

---

## Top-Level Shape

```json
{
  "meta":                    { ... },
  "program":                 { ... },
  "readiness":               { ... },
  "completed_requirements":  [ ... ],
  "missing_requirements":    [ ... ],
  "tasks":                   [ ... ],
  "warnings":                [ ... ],
  "scholarships":            { ... },
  "application":             { ... },
  "timeline":                { ... },
  "data_quality":            { ... }
}
```

---

## Section 1 — `meta`

Routing and cache-busting metadata. React uses `schema_version` to detect contract changes before rendering.

```json
{
  "meta": {
    "schema_version": 1,
    "generated_at": "2026-07-20T14:32:00Z",
    "student_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
    "program_slug": "tu-berlin-computer-science"
  }
}
```

| Field | Type | Notes |
|---|---|---|
| `schema_version` | `int` | Bump when shape changes. Frontend can warn user to refresh. |
| `generated_at` | `str` (ISO-8601) | When this response was computed. |
| `student_id` | `str` (UUID) | Echoed from JWT; for client-side cache keying. |
| `program_slug` | `str` | Echoed from path param. |

---

## Section 2 — `program`

Top-of-page program identity card. All display fields pre-computed.

```json
{
  "program": {
    "university_name": "Technische Universität Berlin",
    "program_name": "Computer Science (B.Sc.)",
    "country": "Germany",
    "city": "Berlin",
    "flag_emoji": "🇩🇪",
    "degree_level": "Bachelor's",
    "duration_years": 3,
    "language_of_instruction": "German",
    "match_score": 78,
    "pathway_type": "Studienkolleg",
    "is_dual_degree": false,
    "gross_tuition_usd": 3000,
    "net_tuition_usd": 0,
    "total_annual_cost_usd": 17400,
    "monthly_living_cost_usd": 1450
  }
}
```

| Field | Type | Notes |
|---|---|---|
| `flag_emoji` | `str` | Pre-computed from ISO-3166 country code. Never derived client-side. |
| `degree_level` | `str` | `"Bachelor's"` \| `"Master's"` \| `"Integrated Master's"` \| `"Doctorate"` |
| `duration_years` | `int \| null` | Null when not in programs.json. |
| `match_score` | `int` | Rounded from `ProgramMatchResult.match_score`. Frozen — never recomputed. |
| `pathway_type` | `str` | `"Direct Entry"` \| `"Studienkolleg"` \| `"Foundation Year"` \| `"Dual Diploma"` |
| `net_tuition_usd` | `float` | After scholarships; from matching engine. |

---

## Section 3 — `readiness`

The core readiness widget. Two metrics exposed separately because they answer different questions.

```json
{
  "readiness": {
    "overall_readiness": 34,
    "label": "Önemli Adımlar Gerekli",
    "color": "orange",
    "completed_percentage": 33,
    "estimated_ready_in_months": 18,
    "recommended_next_action": {
      "task_id": "t_lang_de_to_c1",
      "title": "Almanca C1 seviyesine ulaş",
      "category": "language",
      "priority": "critical",
      "estimated_duration_months": 18,
      "cta_label": "Almanca kurslarını keşfet",
      "cta_url": null
    }
  }
}
```

| Field | Type | Notes |
|---|---|---|
| `overall_readiness` | `int` (0–100) | Severity-weighted. Low score = serious gaps remain. |
| `label` | `str` | Turkish band label. One of five fixed strings. |
| `color` | `str` | Semantic token: `green` \| `teal` \| `amber` \| `orange` \| `red`. Never a hex code. |
| `completed_percentage` | `int` (0–100) | Binary count: how many of 6 categories have zero pending tasks. Use for progress bar. |
| `estimated_ready_in_months` | `int \| null` | DAG critical path. `null` when deadline is unknown. `0` when no blocking tasks. |
| `recommended_next_action` | `object \| null` | One task dict — null when task list is empty. |

**`recommended_next_action` is a task summary, not a full task object.** Fields: `task_id`, `title`, `category`, `priority`, `estimated_duration_months`, `cta_label`, `cta_url`.

---

## Section 4 — `completed_requirements`

One entry per requirement category where the student has zero pending tasks. React renders these as green checkmarks in the summary row.

```json
{
  "completed_requirements": [
    {
      "category": "financial",
      "label": "Finansal Durum",
      "detail": "Yıllık $17,400 maliyeti bütçen karşılıyor ($25,000 bütçe).",
      "icon": "Wallet"
    },
    {
      "category": "documents",
      "label": "Belgeler",
      "detail": null,
      "icon": "FileText"
    }
  ]
}
```

| Field | Type | Notes |
|---|---|---|
| `category` | `str` | One of: `language` `academic` `portfolio` `financial` `documents` `application` |
| `label` | `str` | Turkish display label for the category. |
| `detail` | `str \| null` | What exactly is satisfied. Null when requirements are unknown (category is complete because no tasks were generated, not because we know it's satisfied). |
| `icon` | `str` | Lucide icon component name. React renders `<Icon name={icon} />`. |

**Category → icon mapping (fixed by backend):**

| Category | Icon |
|---|---|
| `language` | `Globe` |
| `academic` | `GraduationCap` |
| `portfolio` | `Palette` |
| `financial` | `Wallet` |
| `documents` | `FileText` |
| `application` | `ClipboardCheck` |

---

## Section 5 — `missing_requirements`

One entry per requirement gap. Each gap maps to one or more tasks in `tasks[]` via `task_ids`. React renders these as the "Eksik Gereksinimler" summary panel — a compact read of what's wrong, not what to do about it.

```json
{
  "missing_requirements": [
    {
      "category": "language",
      "label": "Dil Şartı",
      "severity": "critical",
      "is_blocking": true,
      "detail": "Almanca C1 gerekiyor — şu an B1 seviyesindesin. 2 CEFR seviyesi açık.",
      "task_ids": ["t_lang_de_to_c1"],
      "icon": "Globe"
    },
    {
      "category": "academic",
      "label": "Akademik Hazırlık",
      "severity": "critical",
      "is_blocking": true,
      "detail": "Studienkolleg hazırlık yılı gerekiyor (Almanya direkt giriş şartı).",
      "task_ids": ["t_studienkolleg"],
      "icon": "GraduationCap"
    }
  ]
}
```

| Field | Type | Notes |
|---|---|---|
| `severity` | `str` | `critical` \| `high` \| `medium` \| `low` — worst task severity in this category. |
| `is_blocking` | `bool` | True if any task in this category is blocking. |
| `detail` | `str` | Pre-composed Turkish explanation. Never requires client-side string building. |
| `task_ids` | `list[str]` | Cross-references into `tasks[]`. May be empty if gap was detected but no task generated. |

**Ordering:** critical first, then high, then medium, then low. Within same severity: blocking before non-blocking.

---

## Section 6 — `tasks`

The full task list. Pre-sorted, pre-enriched with timeline positions. React renders this as the actionable "Ne yapmalıyım?" section.

```json
{
  "tasks": [
    {
      "task_id": "t_deadline_verify",
      "category": "application",
      "priority": "critical",
      "is_blocking": true,
      "title": "Başvuru tarihini öğren",
      "reason": "Bu programın başvuru tarihi henüz doğrulanmamış. Tüm hazırlık planı buna bağlı.",
      "estimated_impact": "Bitiş tarihini bilmek hazırlık takviminizi netleştirir.",
      "completion_rule": "Üniversitenin web sitesinde resmi tarihi bul ve not et.",
      "estimated_duration_months": 0,
      "effort_level": "low",
      "effort_label": "Düşük Efor",
      "depends_on": [],
      "cta_label": "Üniversite web sitesi",
      "cta_url": "https://www.tu-berlin.de/admissions",
      "timeline_start_month": 0,
      "timeline_end_month": 0,
      "is_on_critical_path": true
    },
    {
      "task_id": "t_lang_de_to_c1",
      "category": "language",
      "priority": "critical",
      "is_blocking": true,
      "title": "Almanca C1 seviyesine ulaş",
      "reason": "TU Berlin Bilgisayar Mühendisliği için Almanca C1 gerekiyor. Şu an B1 seviyesindesin.",
      "estimated_impact": "Dil şartını karşılamak başvuru için zorunlu bir ön koşul.",
      "completion_rule": "TestDaF TDN-4 veya DSH-2 başarısıyla tamamlanmış olmalı.",
      "estimated_duration_months": 18,
      "effort_level": "high",
      "effort_label": "Yüksek Efor",
      "depends_on": [],
      "cta_label": null,
      "cta_url": null,
      "timeline_start_month": 0,
      "timeline_end_month": 18,
      "is_on_critical_path": true
    },
    {
      "task_id": "t_studienkolleg",
      "category": "academic",
      "priority": "critical",
      "is_blocking": true,
      "title": "Studienkolleg hazırlık programını tamamla",
      "reason": "Almanya'da lisans başvurusu için Türk diplomasıyla Studienkolleg şart.",
      "estimated_impact": "Studienkolleg mezuniyeti Almanya'daki tüm devlet üniversitelerine başvuru hakkı tanır.",
      "completion_rule": "Feststellungsprüfung sınavını geçmiş olmalısın.",
      "estimated_duration_months": 12,
      "effort_level": "high",
      "effort_label": "Yüksek Efor",
      "depends_on": ["t_lang_de_to_c1"],
      "cta_label": null,
      "cta_url": null,
      "timeline_start_month": 18,
      "timeline_end_month": 30,
      "is_on_critical_path": true
    }
  ]
}
```

| Field | Type | Notes |
|---|---|---|
| `effort_label` | `str` | Turkish: `"Düşük Efor"` \| `"Orta Efor"` \| `"Yüksek Efor"` — backend owns locale strings. |
| `timeline_start_month` | `int` | Earliest possible start month given `depends_on` chains (DAG forward pass). |
| `timeline_end_month` | `int` | `timeline_start_month + estimated_duration_months`. |
| `is_on_critical_path` | `bool` | True when this task is in the chain that determines `readiness.estimated_ready_in_months`. |

**Timeline position algorithm (DAG forward pass):**

```
earliest_start(task):
  if task.depends_on is empty: return 0
  return max(earliest_start(dep) + dep.duration for dep in task.depends_on)

task.timeline_start_month = earliest_start(task)
task.timeline_end_month   = task.timeline_start_month + task.estimated_duration_months
```

**Critical path membership:** A blocking task is `is_on_critical_path=true` when its `timeline_end_month` equals `readiness.estimated_ready_in_months`.

**Sort order (pre-applied, React never re-sorts):**
1. `t_deadline_verify` always first
2. By priority (critical → high → medium → low)
3. Within same priority: `is_blocking=true` before `false`
4. Within same priority + blocking: longest `estimated_duration_months` first

---

## Section 7 — `warnings`

Surfaced data-quality issues and situational alerts that don't generate tasks but require user attention. React renders these as a dismissible banner or inline alert group.

```json
{
  "warnings": [
    {
      "code": "DEADLINE_UNKNOWN",
      "message": "Bu programın başvuru tarihi henüz girilmemiş. Hazırlık takvimini netleştirmek için önce tarihi öğren.",
      "severity": "error",
      "category": "application",
      "action_label": "Tarihi doğrula",
      "action_url": null
    },
    {
      "code": "REQUIREMENTS_INFERRED",
      "message": "Dil şartı bu üniversitenin resmi sayfasından değil, Almanya geneli ortalamasından tahmin edildi.",
      "severity": "warning",
      "category": "language",
      "action_label": null,
      "action_url": null
    },
    {
      "code": "DATA_STALE",
      "message": "Gereksinim bilgileri 14 ay önce güncellendi. Kritik kararlar vermeden önce doğrulaman önerilir.",
      "severity": "warning",
      "category": null,
      "action_label": null,
      "action_url": null
    }
  ]
}
```

| Field | Type | Notes |
|---|---|---|
| `code` | `str` | Machine-readable. See warning code registry below. |
| `severity` | `str` | `"error"` \| `"warning"` \| `"info"` — maps directly to alert variant in UI. |
| `category` | `str \| null` | Which section this warning belongs to. Null = global. |
| `action_label` \| `action_url` | `str \| null` | Optional single CTA for the warning. |

**Warning code registry:**

| Code | Trigger condition |
|---|---|
| `DEADLINE_UNKNOWN` | `t_deadline_verify` is in the task list |
| `REQUIREMENTS_INFERRED` | Any section has `source != "official"` |
| `DATA_STALE` | Any section has `last_verified` > 12 months ago |
| `BUDGET_TIGHT` | Financial deficit < 10% of total cost |
| `PORTFOLIO_UNCONFIRMED` | `requirements.portfolio.required` is `null` |
| `LANGUAGE_REQ_UNCONFIRMED` | `requirements.language.min_cefr` is `null` |
| `PLATFORM_UNKNOWN` | `requirements.application_platform.primary` is `null` |

---

## Section 8 — `scholarships`

Split into auto-awarded (no action needed) and apply-required (student must act). The `🏅` prefix in `match_result.scholarships_awarded` is the source of this split — backend strips it before populating the response.

```json
{
  "scholarships": {
    "auto_awarded": [
      {
        "name": "TU Berlin International Merit Reduction",
        "amount_label": "%25 öğrenim ücreti indirimi",
        "notes": null
      }
    ],
    "apply_required": [
      {
        "name": "DAAD Scholarship",
        "amount_label": null,
        "notes": "Başvuru sürecini takip etmek için görev listesine eklendi.",
        "task_id": "t_fin_scholarship_daad"
      }
    ]
  }
}
```

| Field | Type | Notes |
|---|---|---|
| `auto_awarded` | `list` | Awarded without student action. Shown as a positive signal. |
| `apply_required` | `list` | Student must apply. `task_id` cross-references the corresponding financial task. |
| `amount_label` | `str \| null` | Pre-formatted amount string. `null` when amount is unknown. |
| `task_id` | `str \| null` | Links to `tasks[]`. Null when no dedicated task was generated. |

---

## Section 9 — `application`

Platform, deadlines, and required documents. React renders this as the "Başvuru Bilgileri" card.

```json
{
  "application": {
    "platform": {
      "name": "Uni-Assist",
      "primary_url": "https://www.uni-assist.de/",
      "direct_application_url": null,
      "is_inferred": false
    },
    "deadlines": [
      {
        "round": "main",
        "intake": "winter",
        "date": "2026-07-15",
        "label": "Kış 2026 — 15 Temmuz 2026",
        "is_past": false,
        "days_until": 180
      }
    ],
    "rolling_admissions": false,
    "required_documents": [
      {
        "doc_id": "apostille_diploma",
        "label": "Diploma Apostili",
        "is_inferred": true
      },
      {
        "doc_id": "transcript",
        "label": "Transkript",
        "is_inferred": true
      },
      {
        "doc_id": "language_cert",
        "label": "Dil Sertifikası (TestDaF / DSH)",
        "is_inferred": false
      }
    ]
  }
}
```

| Field | Type | Notes |
|---|---|---|
| `platform.name` | `str \| null` | Human name of the platform: `"UCAS"` `"Uni-Assist"` `"Common App"` etc. |
| `platform.is_inferred` | `bool` | True when platform was derived from country default, not official data. |
| `deadline.label` | `str` | Pre-formatted Turkish date label. React renders as-is — never reformats. |
| `deadline.is_past` | `bool` | Pre-computed against `meta.generated_at`. |
| `deadline.days_until` | `int \| null` | Null when `date` is null or `is_past` is true. |
| `rolling_admissions` | `bool \| null` | Null = unknown. |
| `required_documents[].is_inferred` | `bool` | True when document was added from country fallback table, not official source. |

---

## Section 10 — `timeline`

Pre-computed timeline data for the visual milestone strip. React reads `tasks[]` for content and `timeline` for structure — it never recomputes phases or critical path.

```json
{
  "timeline": {
    "total_months": 30,
    "phases": [
      {
        "label": "Hemen Başla",
        "month_range": [0, 1],
        "task_ids": ["t_deadline_verify", "t_lang_de_to_c1"]
      },
      {
        "label": "Bu Dönem",
        "month_range": [2, 5],
        "task_ids": ["t_doc_apostille"]
      },
      {
        "label": "Orta Vadeli",
        "month_range": [6, 11],
        "task_ids": []
      },
      {
        "label": "Uzun Vadeli",
        "month_range": [12, 30],
        "task_ids": ["t_studienkolleg"]
      }
    ],
    "critical_path_task_ids": [
      "t_lang_de_to_c1",
      "t_studienkolleg"
    ]
  }
}
```

| Field | Type | Notes |
|---|---|---|
| `total_months` | `int \| null` | Equals `readiness.estimated_ready_in_months`. Null when deadline unknown. |
| `phases[].label` | `str` | Turkish phase label — see phase definitions below. |
| `phases[].month_range` | `[int, int]` | Inclusive `[start, end]` in months. |
| `phases[].task_ids` | `list[str]` | Tasks whose `timeline_start_month` falls within this phase's range. |
| `critical_path_task_ids` | `list[str]` | Ordered list of blocking tasks on the critical path. React can highlight these. |

**Phase definitions (fixed by backend):**

| Label | Month range | Condition |
|---|---|---|
| `Hemen Başla` | 0–1 | Tasks starting in months 0–1 |
| `Bu Dönem` | 2–5 | Tasks starting in months 2–5 |
| `Orta Vadeli` | 6–11 | Tasks starting in months 6–11 |
| `Uzun Vadeli` | 12+ | Tasks starting in month 12 or later |

All four phases are always present in the response, even if `task_ids` is empty. React renders empty phases as inactive milestones, not hidden.

---

## Section 11 — `data_quality`

Provenance and confidence for the entire Prepare page. Exposes per-section source taxonomy so React can show source badges inline with each requirement section.

```json
{
  "data_quality": {
    "confidence": "low",
    "confidence_reasons": [
      "Başvuru tarihi bilinmiyor — hazırlık takvimi doğru hesaplanamıyor.",
      "Program gereksinimleri resmi kaynaktan girilmemiş — ülke genellemesi kullanılıyor."
    ],
    "sections": {
      "language": {
        "source": "country_default",
        "source_url": null,
        "last_verified": null,
        "confidence": "low"
      },
      "academic": {
        "source": "inferred",
        "source_url": null,
        "last_verified": "2025-03-01",
        "confidence": "medium"
      },
      "portfolio": {
        "source": "unknown",
        "source_url": null,
        "last_verified": null,
        "confidence": "none"
      },
      "financial": {
        "source": "official",
        "source_url": "https://www.tu-berlin.de/tuition",
        "last_verified": "2025-11-01",
        "confidence": "high"
      },
      "required_documents": {
        "source": "country_default",
        "source_url": null,
        "last_verified": null,
        "confidence": "low"
      },
      "application_platform": {
        "source": "official",
        "source_url": "https://www.uni-assist.de/",
        "last_verified": "2025-11-01",
        "confidence": "high"
      },
      "application_deadlines": {
        "source": "unknown",
        "source_url": null,
        "last_verified": null,
        "confidence": "none"
      }
    },
    "generated_by": null
  }
}
```

| Field | Type | Notes |
|---|---|---|
| `confidence` | `str` | Global: `"high"` \| `"medium"` \| `"low"` — from `readiness.py`. |
| `confidence_reasons` | `list[str]` | Turkish strings. Empty when `confidence == "high"`. |
| `sections` | `dict[str, SectionDataQuality]` | One entry per requirement section. |
| `sections[].source` | `str` | `"official"` \| `"inferred"` \| `"country_default"` \| `"unknown"` |
| `sections[].source_url` | `str \| null` | The exact URL where official data was sourced. |
| `sections[].last_verified` | `str \| null` | ISO date. Null when source is unknown. |
| `sections[].confidence` | `str` | `"high"` \| `"medium"` \| `"low"` \| `"none"` |
| `generated_by` | `str \| null` | Process or script that populated requirements. Null = manual or unknown. |

**Source taxonomy:**

| Source | Meaning |
|---|---|
| `"official"` | Sourced directly from university website or official portal |
| `"inferred"` | Derived from other program fields (e.g., country implies Uni-Assist) |
| `"country_default"` | Fallback table for country (e.g., all German programs → apostille) |
| `"unknown"` | No data; generator used hard-coded safe defaults |

---

## Full Annotated Example

<details>
<summary>Show full PrepareResponse JSON</summary>

```json
{
  "meta": {
    "schema_version": 1,
    "generated_at": "2026-07-20T14:32:00Z",
    "student_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
    "program_slug": "tu-berlin-computer-science"
  },
  "program": {
    "university_name": "Technische Universität Berlin",
    "program_name": "Computer Science (B.Sc.)",
    "country": "Germany",
    "city": "Berlin",
    "flag_emoji": "🇩🇪",
    "degree_level": "Bachelor's",
    "duration_years": 3,
    "language_of_instruction": "German",
    "match_score": 78,
    "pathway_type": "Studienkolleg",
    "is_dual_degree": false,
    "gross_tuition_usd": 3000,
    "net_tuition_usd": 0,
    "total_annual_cost_usd": 17400,
    "monthly_living_cost_usd": 1450
  },
  "readiness": {
    "overall_readiness": 13,
    "label": "Erken Aşama",
    "color": "red",
    "completed_percentage": 33,
    "estimated_ready_in_months": 30,
    "recommended_next_action": {
      "task_id": "t_lang_de_to_c1",
      "title": "Almanca C1 seviyesine ulaş",
      "category": "language",
      "priority": "critical",
      "estimated_duration_months": 18,
      "cta_label": null,
      "cta_url": null
    }
  },
  "completed_requirements": [
    {
      "category": "financial",
      "label": "Finansal Durum",
      "detail": "Yıllık $17,400 maliyeti bütçen karşılıyor ($25,000 bütçe).",
      "icon": "Wallet"
    },
    {
      "category": "portfolio",
      "label": "Portfolyo",
      "detail": "Bu program portfolyo gerektirmiyor.",
      "icon": "Palette"
    }
  ],
  "missing_requirements": [
    {
      "category": "language",
      "label": "Dil Şartı",
      "severity": "critical",
      "is_blocking": true,
      "detail": "Almanca C1 gerekiyor — şu an B1 seviyesindesin. 2 CEFR seviyesi açık.",
      "task_ids": ["t_lang_de_to_c1"],
      "icon": "Globe"
    },
    {
      "category": "academic",
      "label": "Akademik Hazırlık",
      "severity": "critical",
      "is_blocking": true,
      "detail": "Studienkolleg hazırlık yılı gerekiyor (Almanya direkt giriş şartı).",
      "task_ids": ["t_studienkolleg"],
      "icon": "GraduationCap"
    },
    {
      "category": "documents",
      "label": "Belgeler",
      "severity": "medium",
      "is_blocking": false,
      "detail": "Diploma apostili ve transkript hazırlanmalı.",
      "task_ids": ["t_doc_apostille"],
      "icon": "FileText"
    },
    {
      "category": "application",
      "label": "Başvuru",
      "severity": "critical",
      "is_blocking": true,
      "detail": "Başvuru tarihi bilinmiyor. Tüm planlama bu bilgiye bağlı.",
      "task_ids": ["t_deadline_verify", "t_platform_uni_assist"],
      "icon": "ClipboardCheck"
    }
  ],
  "tasks": [
    {
      "task_id": "t_deadline_verify",
      "category": "application",
      "priority": "critical",
      "is_blocking": true,
      "title": "Başvuru tarihini öğren",
      "reason": "Bu programın başvuru tarihi henüz doğrulanmamış.",
      "estimated_impact": "Bitiş tarihini bilmek tüm hazırlık planını netleştirir.",
      "completion_rule": "Üniversitenin web sitesinde resmi tarihi bul ve not et.",
      "estimated_duration_months": 0,
      "effort_level": "low",
      "effort_label": "Düşük Efor",
      "depends_on": [],
      "cta_label": "TU Berlin Başvuru Sayfası",
      "cta_url": "https://www.tu-berlin.de/admissions",
      "timeline_start_month": 0,
      "timeline_end_month": 0,
      "is_on_critical_path": true
    },
    {
      "task_id": "t_lang_de_to_c1",
      "category": "language",
      "priority": "critical",
      "is_blocking": true,
      "title": "Almanca C1 seviyesine ulaş",
      "reason": "TU Berlin Bilgisayar Mühendisliği için Almanca C1 gerekiyor. Şu an B1 seviyesindesin.",
      "estimated_impact": "Dil şartını karşılamak başvuru için zorunlu bir ön koşul.",
      "completion_rule": "TestDaF TDN-4 veya DSH-2 başarısıyla tamamlanmış olmalı.",
      "estimated_duration_months": 18,
      "effort_level": "high",
      "effort_label": "Yüksek Efor",
      "depends_on": [],
      "cta_label": null,
      "cta_url": null,
      "timeline_start_month": 0,
      "timeline_end_month": 18,
      "is_on_critical_path": true
    },
    {
      "task_id": "t_studienkolleg",
      "category": "academic",
      "priority": "critical",
      "is_blocking": true,
      "title": "Studienkolleg hazırlık programını tamamla",
      "reason": "Almanya'da lisans başvurusu için Türk diplomasıyla Studienkolleg şart.",
      "estimated_impact": "Feststellungsprüfung mezuniyeti tüm Alman devlet üniversitelerine başvuru hakkı verir.",
      "completion_rule": "Feststellungsprüfung sınavını geçmiş olmalısın.",
      "estimated_duration_months": 12,
      "effort_level": "high",
      "effort_label": "Yüksek Efor",
      "depends_on": ["t_lang_de_to_c1"],
      "cta_label": null,
      "cta_url": null,
      "timeline_start_month": 18,
      "timeline_end_month": 30,
      "is_on_critical_path": true
    },
    {
      "task_id": "t_doc_apostille",
      "category": "documents",
      "priority": "medium",
      "is_blocking": false,
      "title": "Belgeleri hazırla (apostil + transkript)",
      "reason": "Uni-Assist başvurusu apostilli diploma ve transkript gerektirir.",
      "estimated_impact": "Belgelerin hazır olması başvuru sürecini hızlandırır.",
      "completion_rule": "Apostilli diploma ve onaylı transkript elden hazır olmalı.",
      "estimated_duration_months": 2,
      "effort_level": "medium",
      "effort_label": "Orta Efor",
      "depends_on": [],
      "cta_label": null,
      "cta_url": null,
      "timeline_start_month": 0,
      "timeline_end_month": 2,
      "is_on_critical_path": false
    }
  ],
  "warnings": [
    {
      "code": "DEADLINE_UNKNOWN",
      "message": "Bu programın başvuru tarihi henüz doğrulanmamış. Önce tarihi öğrenmeden kesin plan kurmak zor.",
      "severity": "error",
      "category": "application",
      "action_label": "Tarihi doğrula",
      "action_url": "https://www.tu-berlin.de/admissions"
    },
    {
      "code": "REQUIREMENTS_INFERRED",
      "message": "Dil şartı TU Berlin'in resmi sayfasından değil, Almanya genelinden tahmin edildi. Doğrulaman önerilir.",
      "severity": "warning",
      "category": "language",
      "action_label": null,
      "action_url": null
    }
  ],
  "scholarships": {
    "auto_awarded": [],
    "apply_required": []
  },
  "application": {
    "platform": {
      "name": "Uni-Assist",
      "primary_url": "https://www.uni-assist.de/",
      "direct_application_url": null,
      "is_inferred": true
    },
    "deadlines": [],
    "rolling_admissions": false,
    "required_documents": [
      { "doc_id": "apostille_diploma", "label": "Diploma Apostili", "is_inferred": true },
      { "doc_id": "transcript",        "label": "Transkript",        "is_inferred": true },
      { "doc_id": "language_cert",     "label": "Dil Sertifikası (TestDaF / DSH)", "is_inferred": false }
    ]
  },
  "timeline": {
    "total_months": 30,
    "phases": [
      {
        "label": "Hemen Başla",
        "month_range": [0, 1],
        "task_ids": ["t_deadline_verify", "t_lang_de_to_c1", "t_doc_apostille"]
      },
      {
        "label": "Bu Dönem",
        "month_range": [2, 5],
        "task_ids": []
      },
      {
        "label": "Orta Vadeli",
        "month_range": [6, 11],
        "task_ids": []
      },
      {
        "label": "Uzun Vadeli",
        "month_range": [12, 30],
        "task_ids": ["t_studienkolleg"]
      }
    ],
    "critical_path_task_ids": ["t_lang_de_to_c1", "t_studienkolleg"]
  },
  "data_quality": {
    "confidence": "low",
    "confidence_reasons": [
      "Başvuru tarihi bilinmiyor — hazırlık takvimi doğru hesaplanamıyor.",
      "Program gereksinimleri resmi kaynaktan girilmemiş — ülke genellemesi ve çıkarım kullanılıyor."
    ],
    "sections": {
      "language":             { "source": "country_default", "source_url": null, "last_verified": null, "confidence": "low" },
      "academic":             { "source": "inferred",        "source_url": null, "last_verified": "2025-03-01", "confidence": "medium" },
      "portfolio":            { "source": "unknown",         "source_url": null, "last_verified": null, "confidence": "none" },
      "financial":            { "source": "official",        "source_url": "https://www.tu-berlin.de/tuition", "last_verified": "2025-11-01", "confidence": "high" },
      "required_documents":   { "source": "country_default", "source_url": null, "last_verified": null, "confidence": "low" },
      "application_platform": { "source": "inferred",        "source_url": null, "last_verified": null, "confidence": "low" },
      "application_deadlines":{ "source": "unknown",         "source_url": null, "last_verified": null, "confidence": "none" }
    },
    "generated_by": null
  }
}
```

</details>

---

## Inviolable Rules

1. `program.match_score` is read-only — sourced from matching engine, never recomputed.
2. `readiness.overall_readiness` is read-only — sourced from `readiness.py`, never recomputed.
3. All labels and human-readable strings are Turkish and backend-owned. React never constructs user-facing strings from raw enum values.
4. The task list in `tasks[]` is the canonical record. `missing_requirements` and `timeline` only reference task IDs.
5. Four timeline phases are always present — even when empty. React never conditionally renders phases.
6. `null` means unknown. `false` means explicitly not required. `[]` means zero items recorded.
7. `is_past` and `days_until` are always pre-computed. React never calls `Date.now()` for deadline display logic.
8. Warning codes are machine-readable constants — never displayed directly to the user. The `message` field is displayed.
