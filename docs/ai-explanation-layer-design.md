# KDDE AI Explanation Layer — Design Specification
**Version:** 1.0 | **Status:** Architecture Draft | **Scope:** Results Page — Explainability Panel

---

## Philosophy

The goal of this layer is not to generate text. The goal is to **surface the reasoning that already exists inside the matching engine** and present it in a way that makes a student and their family trust the recommendation enough to act on it.

Every displayed statement must be traceable to one of:
- A student's own assessment score (RIASEC, Big Five, MPQ)
- A student's profile field (GPA, language level, budget, etc.)
- A matching engine output (match_score, remediation_steps, stage weights)
- A program's metadata (tuition, teaching language, portfolio requirement)

If none of these can support a statement, the statement does not appear.

---

## 1. Complete Explanation Architecture

### 1.1 Design Approach: Deterministic Signal Engine

The explanation layer is a **rule-based signal extraction and template rendering pipeline** — not a free-form LLM call. This is a deliberate architectural choice:

| Approach | Hallucination Risk | Latency | Traceability | Cost |
|----------|-------------------|---------|--------------|------|
| Free-form LLM | High | 2–5s | None | High |
| LLM with grounded prompt | Low–Medium | 2–5s | Partial | Medium |
| Rule-based templates | Zero | <1ms | Full | Zero |
| **KDDE MVP choice: Rule-based** | **Zero** | **<1ms** | **Full** | **Zero** |

In Phase 2, an LLM can be introduced to polish narrative phrasing — but even then, the underlying facts are always extracted deterministically first. The LLM may only rephrase; it may not add new claims.

### 1.2 Three-Layer Pipeline

```
┌─────────────────────────────────────────────────────────────────────┐
│  LAYER 1 — SIGNAL EXTRACTION                                        │
│  Input: StudentVectorInput + ProgramMatchResult[] + Profile fields  │
│  Output: Typed signal bundles (psychometric / match / gap /         │
│          financial / completeness)                                  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│  LAYER 2 — EVIDENCE ASSEMBLY                                        │
│  For each of the 5 display sections, select which signals are       │
│  relevant, compute their display priority, and build the evidence   │
│  bundle that the renderer will consume.                             │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│  LAYER 3 — TEMPLATE RENDERING                                       │
│  Each signal maps to a display template. Templates use the          │
│  extracted values directly (no paraphrasing). Sections with         │
│  zero signals are silently omitted.                                 │
└─────────────────────────────────────────────────────────────────────┘
```

### 1.3 Signal Taxonomy

**Type A — Psychometric Signals** (from StudentVectorInput)
Conditions: score ≥ 75 → "strong"; 55–74 → "moderate"; <40 → "area for growth"

| Signal Key | Source Field | Positive Label | Threshold |
|------------|-------------|----------------|-----------|
| HIGH_CREATIVITY | artistic | "Yaratıcılık" | ≥ 75 |
| HIGH_LEADERSHIP | enterprising | "Liderlik Eğilimi" | ≥ 75 |
| HIGH_ANALYTICAL | investigative | "Analitik Düşünme" | ≥ 75 |
| HIGH_SOCIAL | social | "İletişim Odaklılık" | ≥ 75 |
| HIGH_OPENNESS | openness | "Açık Fikirlilik" | ≥ 75 |
| HIGH_CULTURAL_EMP | cultural_empathy | "Kültürel Empati" | ≥ 70 |
| HIGH_ADAPTABILITY | flexibility | "Adaptasyon Kapasitesi" | ≥ 70 |
| HIGH_DISCIPLINE | conscientiousness | "Akademik Disiplin" | ≥ 70 |
| LOW_LANG_LEVEL | languages[].cefr_level | (gap signal) | all < B2 |
| NO_INTL_LANG | languages | (gap signal) | no non-TR lang |
| BELOW_ENG_THRESHOLD | languages | (gap signal) | EN < B2 |

**Type B — Match Pattern Signals** (derived from top-N ProgramMatchResult[])
Computed by analyzing the shared characteristics of programs scoring ≥ 65.

| Signal Key | How Computed | Display |
|------------|-------------|---------|
| PATTERN_PROJECT_BASED | count programs where name/metadata includes project cues | "Proje tabanlı öğrenme" |
| PATTERN_ENGLISH_TAUGHT | count programs where teaching_language = EN | "İngilizce eğitim" |
| PATTERN_INTL_CAMPUS | count programs where country ≠ TR | "Uluslararası kampüs ortamı" |
| PATTERN_LOW_TUITION | count programs where net_tuition_usd < 5000 | "Erişilebilir finansal koşullar" |
| PATTERN_HIGH_PRESTIGE | count programs in prestige list | "Köklü araştırma altyapısı" |

Minimum threshold: a pattern is only displayed if ≥ 30% of top-10 results share it.

**Type C — Gap Signals** (from remediation_steps across all results)
The most powerful trust-building signals because they come directly from the matching engine.

| Signal Key | Source | Display |
|------------|--------|---------|
| GAP_ENGLISH | any remediation_steps contains language gap | "İngilizce seviyesi bazı programların giriş şartının altında" |
| GAP_PORTFOLIO | any result.requires_portfolio = true | "Portfolyo gerektiren programlar ek hazırlık istiyor" |
| GAP_MATH | remediation_steps contains math/quantitative | "Sayısal profil mühendislik ağırlıklı müfredatlarla uyumu düşürdü" |
| GAP_GPA | remediation_steps contains GPA gap | "Akademik ortalama bazı programların beklentisinin altında" |
| GAP_BUDGET | budget_usd < gross_tuition_usd (for N programs) | "Bütçe kısıtı N program için finansal uyumu azalttı" |

**Type D — Profile Completeness Signals** (determine which assessments contributed)
Used exclusively in Section 5 (Data Confidence).

| Signal Key | Detected By |
|------------|-------------|
| ASSESSED_RIASEC | any RIASEC score ≠ 50 (non-default) |
| ASSESSED_BIG5 | any Big Five score ≠ 50 |
| ASSESSED_MPQ | cultural_empathy ≠ 50 |
| PROFILE_HAS_GPA | gpa field is not null/0 |
| PROFILE_HAS_BUDGET | budget_usd > 0 |
| PROFILE_HAS_LANGUAGE | languages.length > 0 |

### 1.4 Aggregate Statistics (for Section 5)

Computed from the live results response:
```typescript
const totalUniversities = new Set(results.map(r => r.university_name)).size
const totalPrograms     = results.length
const totalCountries    = new Set(results.map(r => r.country_code)).size
```
These numbers are never hardcoded. They reflect the actual response, so they scale automatically.

---

## 2. UI Wireframe

### 2.1 Panel Placement

```
┌──────────────────────────────────────────────────────────┐
│  DNA CARD (Academic & Career DNA — already built)        │
└──────────────────────────────────────────────────────────┘
                           ↓
┌──────────────────────────────────────────────────────────┐
│  🔍 EXPLANATION PANEL  (new — collapsible, open default) │
│  "Bu Öneriler Nasıl Oluşturuldu?"                        │
└──────────────────────────────────────────────────────────┘
                           ↓
┌──────────────────────────────────────────────────────────┐
│  🏆 EN İYİ UYUM  — categorized results (already built)  │
│  ⭐ HEDEF ÜNİVERSİTELER                                  │
│  🛡  GÜVENLİ SEÇENEKLER                                  │
│  💎 GİZLİ FIRSATLAR                                      │
└──────────────────────────────────────────────────────────┘
```

### 2.2 Panel Structure (Expanded)

```
╔══════════════════════════════════════════════════════════════╗
║  🔍  Bu Öneriler Nasıl Oluşturuldu?            [Gizle ↑]   ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  ┌──────────────────────────────────────────────────────┐   ║
║  │  BÖLÜM 1 — Neden Bu Öneriler?                       │   ║
║  │  [2–3 sentence framing paragraph]                   │   ║
║  │                                                      │   ║
║  │  Bu öneriler şu özelliklere öncelik veriyor:         │   ║
║  │    ✔ [Pattern signal 1]                              │   ║
║  │    ✔ [Pattern signal 2]                              │   ║
║  │    ✔ [Pattern signal 3]  (max 5)                    │   ║
║  └──────────────────────────────────────────────────────┘   ║
║                                                              ║
║  ┌──────────────────────────────────────────────────────┐   ║
║  │  BÖLÜM 2 — Profilin Sonuçları Nasıl Şekillendirdi? │   ║
║  │                                                      │   ║
║  │  Güçlü sinyallerin:              Bunların etkisi:   │   ║
║  │  • [Psychometric signal 1]  →    [Pattern boosted]  │   ║
║  │  • [Psychometric signal 2]  →    [Pattern boosted]  │   ║
║  │  • [Psychometric signal 3]  →    [Pattern boosted]  │   ║
║  └──────────────────────────────────────────────────────┘   ║
║                                                              ║
║  ┌──────────────────────────────────────────────────────┐   ║
║  │  ⚠ BÖLÜM 3 — Skorları Düşüren Faktörler            │   ║
║  │  [amber/orange left border]                          │   ║
║  │  • [Gap signal 1 — specific, traceable]              │   ║
║  │  • [Gap signal 2]                                    │   ║
║  │  (Only shown if ≥1 gap signal exists)               │   ║
║  └──────────────────────────────────────────────────────┘   ║
║                                                              ║
║  ┌──────────────────────────────────────────────────────┐   ║
║  │  → BÖLÜM 4 — Eşleşmelerini Nasıl Güçlendirebilirsin│   ║
║  │  [emerald left border]                               │   ║
║  │  • [Actionable item 1]                               │   ║
║  │  • [Actionable item 2]                               │   ║
║  │  (Only shown if ≥1 gap signal exists)               │   ║
║  └──────────────────────────────────────────────────────┘   ║
║                                                              ║
║  ┌──────────────────────────────────────────────────────┐   ║
║  │  ✓ BÖLÜM 5 — Veri Güveni                           │   ║
║  │                                                      │   ║
║  │  Kullanılan değerlendirmeler:   Veritabanı kapsamı:  │   ║
║  │  ✓ Kişilik Değerlendirmesi      XX üniversite        │   ║
║  │  ✓ Kariyer İlgi Testi           XX program           │   ║
║  │  ✓ Kültürlerarası Profil        XX ülke              │   ║
║  │  ✓ Akademik Profil                                   │   ║
║  │  ○ Yaşam Tarzı (eksik)                               │   ║
║  │                                                      │   ║
║  │  [Disclaimer text about database scope]              │   ║
║  └──────────────────────────────────────────────────────┘   ║
╚══════════════════════════════════════════════════════════════╝
```

### 2.3 Visual Design Tokens

| Element | Tailwind Classes |
|---------|-----------------|
| Panel wrapper | `bg-slate-50 border border-slate-200 rounded-2xl` |
| Panel header | `bg-white border-b border-slate-100 px-5 py-4 flex items-center justify-between` |
| Section 1 (strategy) | `bg-white rounded-xl border border-slate-100 p-4` |
| Section 2 (profile) | `bg-white rounded-xl border border-slate-100 p-4` |
| Section 3 (gaps) | `bg-amber-50 rounded-xl border border-amber-200 p-4` — left border `border-l-4 border-l-amber-400` |
| Section 4 (actions) | `bg-emerald-50 rounded-xl border border-emerald-200 p-4` — left border `border-l-4 border-l-emerald-500` |
| Section 5 (confidence) | `bg-slate-50 rounded-xl border border-slate-200 p-4` |
| Checkmark badges (✔) | `text-emerald-600 font-semibold` |
| Gap warnings (⚠) | `text-amber-700` |
| Missing data badges (○) | `text-slate-400` |

---

## 3. Data Dependencies

### 3.1 Section-by-Section Field Map

**Section 1 — Why These Recommendations?**
```
REQUIRED:
  results[]                          // all ProgramMatchResult from API
  results[].match_score              // to identify top-N
  results[].teaching_language        // for PATTERN_ENGLISH_TAUGHT
  results[].country_code             // for PATTERN_INTL_CAMPUS
  results[].net_tuition_usd          // for PATTERN_LOW_TUITION
  results[].university_name          // for PATTERN_HIGH_PRESTIGE

COMPUTED FROM:
  vector.artistic + .enterprising + .investigative + .social
  (top-2 RIASEC codes → explains why these characteristics were prioritized)
```

**Section 2 — How Your Profile Influenced Results**
```
REQUIRED:
  vector.artistic, .enterprising, .investigative, .social, .realistic, .conventional
  vector.openness, .conscientiousness, .extraversion, .emotional_stability
  vector.cultural_empathy, .flexibility, .open_mindedness
  (threshold: ≥75 = "strong signal", 55–74 = "moderate signal")

MAPPING:
  high artistic + investigative  → promoted: creative + research universities
  high social + enterprising     → promoted: business / communication programs
  high cultural_empathy          → promoted: international / multicultural campuses
  high flexibility               → promoted: dual-degree / interdisciplinary programs
```

**Section 3 — What Reduced Scores**
```
REQUIRED (all already in API response):
  results[].remediation_steps[]      // THE primary source — backend already computed this
  results[].requires_portfolio       // portfolio gap
  results[].gross_tuition_usd        // vs. vector.budget_usd
  vector.budget_usd                  // to compute budget gap count
  vector.languages[].cefr_level      // EN level detection
  vector.languages[].language_code

DERIVED:
  budgetExcludedCount = results.filter(r => r.gross_tuition_usd > vector.budget_usd).length
  portfolioCount      = results.filter(r => r.requires_portfolio).length
  allGaps             = flatten(results.map(r => r.remediation_steps))
  uniqueGapTypes      = deduplicate(allGaps) // group by gap category
```

**Section 4 — How to Improve**
```
SOURCE: Same remediation_steps as Section 3.
Each unique gap type maps to one actionable item.
No new data required.

Gap → Action mapping (rule table):
  "english_level_gap"   → "İngilizce düzeyini B2'ye yükselt (Cambridge B2 First veya IELTS 5.5)"
  "portfolio_required"  → "Tasarım/proje portfolyosu oluştur (en az 3–5 örnek çalışma)"
  "gpa_gap"             → "Akademik ortalamanı yükselt veya öğretmen tavsiye mektubu güçlendir"
  "math_gap"            → "İleri matematik kursu al (üniversite hazırlık düzeyi)"
  "budget_gap"          → "Burs olanaklarını araştır — KDDE'deki programların %XX'i burs sunuyor"
```

**Section 5 — Data Confidence**
```
ASSESSMENT FLAGS (derived from non-default detection):
  RIASEC assessed:   any(vector.realistic, .investigative, .artistic, .social, .enterprising, .conventional) ≠ 50
  Big Five assessed: any(vector.openness, .conscientiousness, ...) ≠ 50
  MPQ assessed:      vector.cultural_empathy ≠ 50
  Profile complete:  vector.budget_usd > 0 && vector.gpa !== null && vector.languages.length > 0

DATABASE STATS (live from results):
  totalUniversities = Set(results.map(r => r.university_name)).size
  totalPrograms     = results.length
  totalCountries    = Set(results.map(r => r.country_code)).size
```

---

## 4. Required Backend Fields

### 4.1 Currently Available — No Changes Needed

| Field | Source | Used In |
|-------|--------|---------|
| match_score | ProgramMatchResult | All sections |
| remediation_steps[] | ProgramMatchResult | Sections 3, 4 |
| requires_portfolio | ProgramMatchResult | Section 3 |
| net_tuition_usd | ProgramMatchResult | Sections 1, 3, 4 |
| gross_tuition_usd | ProgramMatchResult | Section 3 |
| university_name | ProgramMatchResult | Section 1 |
| All StudentVectorInput fields | Frontend state | Sections 1, 2, 5 |

### 4.2 Currently Missing or Ambiguous

| Field | Currently | Needed For | Recommendation |
|-------|-----------|------------|----------------|
| `teaching_language` | Not confirmed exposed in ProgramMatchResult | Section 1 pattern detection | Expose from backend or detect via program name heuristic |
| `country_code` | May be embedded in city/country name strings | Sections 1, 5 | Expose as ISO 3166-1 alpha-2 field |
| Stage-level scores (s1_score, s3_score, etc.) | Not returned — only aggregate match_score | Could power a richer Section 2 | Add to ProgramMatchResult as optional fields |
| `gap_category` enum on each remediation step | Steps are free-text strings | Section 3 clustering | Add a `type` field to each remediation step |
| `assessed_at` timestamp per assessment | Not available | Section 5 freshness warning | Add to student profile endpoint |

### 4.3 Recommended ProgramMatchResult Extension

```typescript
// Current
interface ProgramMatchResult {
  match_score: number;
  remediation_steps: string[];
  // ...
}

// Recommended additions (non-breaking, all optional)
interface ProgramMatchResult {
  match_score: number;
  stage_scores?: {         // optional — enables richer Section 2
    s1_career?: number;
    s3_university?: number;
    s4_city?: number;
    s5_country?: number;
  };
  teaching_language?: "EN" | "DE" | "FR" | "TR" | "NL" | "OTHER";
  country_code?: string;   // ISO 3166-1 alpha-2
  remediation_steps: Array<{
    message: string;
    type?: "language" | "academic" | "portfolio" | "financial" | "other"; // new
    severity?: "blocking" | "advisory"; // new
  }>;
}
```

---

## 5. Prompt Template (Phase 2 — LLM Narrative Polish)

> **When to use:** Only after the rule-based signal extraction in Phase 1 has assembled all facts. The LLM receives only the extracted signals — it never sees raw profile data. This eliminates hallucination of non-existent traits.

### 5.1 System Prompt

```
You are the explanation engine for KDDE, a university matching platform.
Your role is to write clear, honest explanations for why specific university
programs were recommended to a student.

ABSOLUTE RULES:
1. Every claim you make must appear verbatim in the FACTS section below.
2. Do not add any claim not present in FACTS.
3. Do not use phrases like "you would definitely succeed" or "perfect match."
4. Use "mevcut profiline göre" (based on your current profile) when making claims.
5. If a fact is missing, omit the related sentence entirely.
6. Write in second person, past tense assessment framing (Turkish).
7. Maximum 3 sentences per section.
8. Tone: professional, honest, encouraging but not over-promising.
```

### 5.2 User Prompt Template

```
FACTS (these are the only facts you may use):

--- PSYCHOMETRIC SIGNALS ---
{{#each psychometricSignals}}
- {{this.label}}: {{this.level}} (score: {{this.score}}/100)
{{/each}}

--- MATCH PATTERNS (characteristics shared by top-scoring programs) ---
{{#each matchPatterns}}
- {{this.label}} ({{this.matchCount}} of top 10 programs share this)
{{/each}}

--- GAP SIGNALS ---
{{#each gapSignals}}
- {{this.type}}: {{this.description}} (affects {{this.affectedCount}} programs)
{{/each}}

--- TASK ---
Write the explanation for Section {{sectionNumber}}: {{sectionTitle}}.
Use only the facts above. Do not invent anything.
```

### 5.3 Output Validation (post-generation check)

Before displaying LLM output, run a fact-check:
- Tokenize the generated text into atomic claims
- Each claim must match at least one item in the FACTS bundle
- Claims that cannot be matched are stripped before display
- If >30% of claims are stripped, fall back to rule-based template

---

## 6. Rendering Rules

### 6.1 Section Visibility Rules

| Section | Show When | Hide When |
|---------|-----------|-----------|
| Section 1 | Always (≥1 pattern signal exists) | No results returned |
| Section 2 | vector is not null | vector is null (profile incomplete) |
| Section 3 | ≥1 gap signal detected | No remediation steps across all results |
| Section 4 | ≥1 gap signal detected | Same as Section 3 |
| Section 5 | Always | — |

### 6.2 Signal Count Limits

| Section | Max Items Displayed |
|---------|-------------------|
| Section 1 (patterns) | 5 |
| Section 2 (strengths) | 4 (to match top RIASEC/Big Five signals) |
| Section 2 (influence → pattern links) | 4 |
| Section 3 (gaps) | All detected (no cap — transparency is the point) |
| Section 4 (actions) | One per unique gap type |
| Section 5 (assessments) | All 5 assessment types listed, marked ✓ or ○ |

### 6.3 Signal Display Priority

Within each section, signals are ordered by:
1. **Impact magnitude** — how many programs were affected
2. **Specificity** — concrete numbers > general statements
3. **Actionability** — gap signals with clear actions ranked higher

### 6.4 Empty State Rules

- If Section 3 has zero gap signals: section is hidden entirely (no "No limiting factors found" placeholder)
- If Section 2 has no signals above threshold: show a fallback: "Psikometrik profilin daha detaylı analiz edilmesi için değerlendirme adımlarını tamamla."
- If results.length = 0: entire explanation panel is hidden

### 6.5 Number Display Rules

When displaying counts ("N program etkilendi"):
- Use exact counts computed from the live results array
- Round to nearest 5 only if count > 50 (to avoid false precision)
- Never display "most" or "many" — always a number

---

## 7. Hallucination Prevention Rules

### Rule H1 — No Trait Invention

A trait label (e.g. "Liderlik Eğilimi") appears ONLY if the corresponding score exceeds the defined threshold. There is no default trait set. A student who scores 35 on enterprising gets no leadership label anywhere.

### Rule H2 — No University Characteristic Invention

University characteristics displayed in Section 1 (e.g. "proje tabanlı öğrenme") must be matched against a controlled vocabulary list. The system never derives characteristics from university names alone.

**Controlled vocabulary (expand as program data grows):**
```typescript
const PROGRAM_CHARACTERISTICS = [
  { key: "project_based",     label: "Proje Tabanlı Öğrenme",      detectionFn: (r) => /* field check */ },
  { key: "english_taught",    label: "İngilizce Eğitim",           detectionFn: (r) => r.teaching_language === "EN" },
  { key: "international",     label: "Uluslararası Ortam",         detectionFn: (r) => r.country_code !== "TR" },
  { key: "low_cost",          label: "Erişilebilir Ücret Yapısı",  detectionFn: (r) => r.net_tuition_usd < 5000 },
  { key: "research_focus",    label: "Araştırma Odaklı Müfredat",  detectionFn: (r) => /* field check */ },
  { key: "industry_collab",   label: "Sektör İş Birlikleri",       detectionFn: (r) => /* field check */ },
] as const;
```

### Rule H3 — No Success Promises

Banned phrases (hardcoded block list, applied before render):
- "kesinlikle başarılı olacaksın"
- "mükemmel uyum"
- "ideal program"
- "garantili"
- "en iyi seçim"
- "hata yapamazsın"

Permitted framing:
- "mevcut profiline göre" (based on your current profile)
- "değerlendirme sonuçların gösteriyor ki" (your assessment results show that)
- "eşleşme motorumuz tespit etti ki" (our matching engine found that)
- "şu anda analiz ettiğimiz kurumlar arasında" (among the institutions we currently analyze)

### Rule H4 — No Database Scope Exaggeration

The system must never imply it has analyzed all universities in the world, or that unlisted universities are inferior.

**Required disclaimer (always present in Section 5):**
> "Bu öneriler, KDDE'nin şu anda analiz ettiği kurumlar arasından üretilmiştir. Veritabanımıza yeni üniversiteler ve programlar eklendikçe, önerilerin kapsamı otomatik olarak genişleyecektir."

### Rule H5 — No Inferred Motivations

The system does not say "Sen X'i seviyorsun" (You love X) unless the student explicitly selected that motivation in a profile question. Psychometric scores indicate tendencies, not certainties.

Permitted: "Girişimcilik puanın yüksek (78/100), bu da rekabetçi iş ortamlarına yatkınlık gösteriyor."
Banned: "Girişimci ruhun seni X'e yönlendiriyor."

### Rule H6 — Confidence Qualification

All claims about match quality use qualified language proportional to data completeness:
- All 5 assessments complete + budget + GPA + languages → "Profilin yeterince detaylı, bu öneriler güçlü bir analize dayanıyor."
- 2–4 assessments complete → "Mevcut verilere göre üretilmiştir. Profili tamamlamak önerilerin doğruluğunu artıracak."
- <2 assessments → "Sınırlı profil verisiyle üretilmiştir. Güvenilirliği artırmak için değerlendirmeleri tamamla."

---

## 8. Future Scalability Recommendations

### 8.1 Database Growth (90 → 10,000+ programs)

**Signal thresholds remain valid at any scale.**
The `PATTERN_` signals are computed as percentages of top-N results, not absolute counts. At 10,000 programs, top-10 analysis still works. At 100,000, shift to top-20.

**The controlled vocabulary must expand, not the architecture.**
Adding a new program characteristic means adding one entry to `PROGRAM_CHARACTERISTICS`. No architectural change.

**Prestige detection must move to a data field.**
Currently, prestige is detected via hardcoded keyword matching. At scale, replace this with a `prestige_tier` field in the program record (e.g., `1`, `2`, `3`). The display logic stays the same.

### 8.2 Assessment Depth (5 → 10+ assessments)

New assessments add new Signal Type A entries to the signal library. The rendering pipeline doesn't change. New signals appear automatically in Section 2 and Section 5.

### 8.3 Introducing LLM Polish (Phase 2)

When introducing LLM-based narrative generation:
1. The rule-based pipeline runs first (always)
2. LLM receives only the signal bundle output — not raw profile data
3. LLM output is validated against the signal bundle before display
4. If validation fails or latency exceeds 2s, fall back to rule-based output
5. LLM is used for Turkish language fluency, not for fact generation

### 8.4 Personalization Depth

Future capability additions (no architectural changes needed):

| Capability | Requires | Enables |
|-----------|---------|---------|
| Cohort comparison | Anonymized aggregate data | "Benzer profillerden X öğrenci bu programı seçti" |
| Outcome tracking | Alumni data | "Bu programdan mezun olanların %XX'i [karriyer outcome]" |
| Dynamic disclaimers | Per-university completion status | Show which universities have partial data |
| Multi-language | i18n layer | Same logic, localized templates |

### 8.5 Trust Score

As data accumulates, expose a per-recommendation **trust score** — a confidence estimate based on:
- How many students with similar vectors have been matched to this program
- Outcome quality if tracked
- Data completeness for this specific program

This is additive to the existing confidence level (Low/Medium/High) that was built in the previous session.

---

## Appendix A — Section-to-Data Field Traceability Matrix

| Display Claim Example | Source Field(s) | Section |
|----------------------|----------------|---------|
| "✔ Proje tabanlı öğrenme" | teaching_methodology (or heuristic) + ≥3 top programs | 1 |
| "✔ İngilizce eğitim" | teaching_language = "EN" in ≥30% of top-10 | 1 |
| "• Yüksek Yaratıcılık" | vector.artistic ≥ 75 | 2 |
| "• Kültürel Empati" | vector.cultural_empathy ≥ 70 | 2 |
| "İngilizce seviyeniz bazı programların giriş şartının altında" | vector.languages[EN].cefr_level < B2 AND any remediation_steps contains language gap | 3 |
| "Bütçe kısıtı 12 program için finansal uyumu düşürdü" | count(r.gross_tuition_usd > vector.budget_usd) | 3 |
| "İngilizce düzeyini B2'ye yükselt" | Same as language gap in Section 3 | 4 |
| "✓ Kişilik Değerlendirmesi" | any Big Five score ≠ 50 | 5 |
| "47 üniversite analiz edildi" | Set(results.map(r => r.university_name)).size | 5 |

---

## Appendix B — What This Layer Does NOT Do

- It does not call an LLM in MVP (Phase 1)
- It does not fetch any additional API endpoints
- It does not access external university data
- It does not remember previous sessions
- It does not compare the student to other students
- It does not make predictions about future performance
- It does not guarantee admission outcomes
- It does not rank countries or universities as "better" or "worse" in absolute terms
