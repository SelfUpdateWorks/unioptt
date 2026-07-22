# Adaptive Micro-Assessment Architecture
**KDDE Platform — Student DNA Input Layer**

---

## Design Principles

**Maximize signal, minimize fatigue.** Every question must improve at least one matching decision. If a question's answer cannot change a recommendation, the question is not shown.

**Adaptive sequencing over fixed sequence.** The platform determines which modules to present based on the student's current confidence gaps and journey stage. A student with extremely clear career signals skips M3. A student with A-score below 35 skips M5.

**Structured + free text, not either/or.** Structured questions produce the scoring signal. Free-text fields produce narrative enrichment — processed by an AI pipeline to surface dimensions and nuance that checkboxes cannot capture.

**Never ask about something that can be directly observed.** If the student has a high RIASEC Investigative score and has listed "research" in career goals and phd_planned = true, do not ask M3 questions about research vs industry orientation. The answer is already known.

---

## Journey Stage Architecture

The assessment unfolds across five stages that map to the student's natural platform journey. No stage presents modules from a later stage.

```
STAGE 1: ONBOARDING
  Core batteries (RIASEC + OFFPP + MPQ-40)
  Duration: ~18 min
  Trigger: account creation
  Required: always

STAGE 2: PROFILE COMPLETION
  M1 (Learning Style) — always
  M3 (Career Values) — conditional
  M2 (Study Habits) — conditional
  Duration: ~3–5 min depending on triggers
  Trigger: core batteries complete
  Required: M1 always; others conditional

STAGE 3: PROGRAM EXPLORATION
  M4 (University Experience) — conditional
  M7 (Deal Breakers) — always, as filter gate
  Duration: ~2.5 min
  Trigger: student opens recommendation view for the first time
  Required: M7 always; M4 conditional

STAGE 4: SHORTLISTING
  M5 (Creative Experience) — conditional
  M6 (Application Readiness) — always
  Duration: ~2 min
  Trigger: student saves ≥ 3 programs or requests detailed comparison
  Required: M6 always; M5 conditional

STAGE 5: APPLICATION PREP (future)
  UCAF battery — when authored
  Program-specific supplementary questions
  Duration: TBD
```

---

## Module Trigger Decision Tree

For each module, the trigger condition is evaluated at the relevant stage boundary. If the condition is true, the module is presented. If false, it is skipped silently. Students can always access any skipped module from their profile settings.

---

### M1 — Learning Style & Environment
**Stage:** 2 (Profile Completion)
**Trigger:** `ALWAYS`

Rationale: Teaching Style and Assessment Style are D-rated (not measured) for every student until M1 is completed. There is no student whose profile makes this module redundant. Always present.

```
IF stage == PROFILE_COMPLETION:
    present M1
```

---

### M2 — Study Habits & Self-Direction
**Stage:** 2 (Profile Completion)
**Trigger:** Conditional on ambiguity in independent learning signal

```
IF stage == PROFILE_COMPLETION AND M1 complete:
    independentLearningSignal = (
        student.conscientiousness > 75 AND
        student.academic_rigor_tolerance == "HIGH" AND
        student.gpa_unweighted >= 3.5
    )
    IF independentLearningSignal == TRUE:
        SKIP (sufficient evidence already)
    ELSE:
        present M2
```

In practice this skips M2 for ~15% of students (very high-performing, self-declared high rigor). For the remaining 85%, M2 is presented.

---

### M3 — Career Values Sorter
**Stage:** 2 (Profile Completion)
**Trigger:** Conditional on career signal clarity

```
IF stage == PROFILE_COMPLETION AND M1 complete:
    careerSignalStrength = (
        len(motivations.values) >= 3 AND
        len(motivations.career_goals) >= 2 AND
        any specific ambition field set:
            phd_planned OR international_career OR
            explicit entrepreneurship or leadership signal
    )
    riasecAmbiguity = (
        top two RIASEC scores within 8 points of each other AND
        those two types are not adjacent on hexagon
    )

    IF careerSignalStrength == TRUE AND riasecAmbiguity == FALSE:
        SKIP (career direction is already clear)
    ELSE:
        present M3
```

Skips for students who have clear single-dominant career signal (e.g., RIASEC I dominant by >15 points + phd_planned = true + "research" in career_goals). Shows to ~80% of students.

---

### M4 — University Experience Preferences
**Stage:** 3 (Program Exploration)
**Trigger:** Conditional on aspiration confidence gaps

```
IF stage == PROGRAM_EXPLORATION:
    aspirationGaps = count of dimensions where confidence < 0.55:
        entrepreneurship_confidence
        leadership_confidence
        industry_collaboration_confidence
        internationality_confidence (only if international_career == true)

    IF aspirationGaps >= 2:
        present M4
    ELSE IF aspirationGaps == 1:
        present only the relevant M4 item(s), not full module
    ELSE:
        SKIP
```

---

### M7 — Deal Breakers
**Stage:** 3 (Program Exploration)
**Trigger:** `ALWAYS`, presented as the entry gate to the recommendation view

```
IF stage == PROGRAM_EXPLORATION AND first_recommendation_view:
    present M7 as modal before results load
    ("Before we show your matches, are there any absolute deal breakers?")
    student may select up to 3 or click "No deal breakers"
    completion required to proceed (but "skip" is always available)
```

M7 is the one module that blocks progression (softly — student can skip). It is positioned as a filter, not an assessment.

---

### M5 — Creative & Academic Experience
**Stage:** 4 (Shortlisting)
**Trigger:** Conditional on creative relevance

```
IF stage == SHORTLISTING:
    creativeRelevant = (
        student.artistic > 55 OR
        any(prog.creativity_intensity > 60 for prog in shortlist) OR
        "design_thinking" OR "product_development" in desired_competencies OR
        M3.V8 result == "creative_and_expressive"
    )

    IF creativeRelevant:
        present M5
    ELSE IF student.artistic < 35 AND no creative signals anywhere:
        SKIP
    ELSE:
        present M5 (default: show when uncertain)
```

---

### M6 — Application Readiness
**Stage:** 4 (Shortlisting)
**Trigger:** `ALWAYS` when shortlisting begins

```
IF stage == SHORTLISTING:
    present M6
```

Rationale: Application readiness is contextual — only meaningful once the student is actively considering programs. Asking it at Stage 1 produces low-quality answers ("I don't know yet"). At Stage 4 the student has context.

---

## Module Specifications (Final Turkish Text)

All items reviewed for:
- Readability in ≤5 seconds
- No academic jargon
- Natural everyday Turkish for ages 16–22
- No compound sentences over 18 words
- No abstract concepts unless unavoidable

---

### M1 — Learning Style & Environment
**6 forced-choice items. ~2 minutes.**
Format: Two options side by side. Student selects which they prefer. No neutral option.

```
M1-1
A: Profesörün anlattığı, senin not aldığın bir ders
B: Bir takımla birlikte proje geliştirdiğin bir ders
→ Dimension: Teaching Style (lecture vs project-based)

M1-2
A: 10–15 kişilik bir grup, her hafta okuma üzerine tartışma yapıyor
B: Büyük bir amfide, konuyu bağımsız olarak takip ediyorsun
→ Dimension: Teaching Style (seminar vs lecture), Social Interaction

M1-3
A: Her hafta ne yapacağın net, görevler ve teslim tarihleri belirli
B: Kendi öğrenme planını kendin oluşturuyorsun, esneklik yüksek
→ Dimension: Learning Environment (structure axis)

M1-4
A: 4–5 kişilik bir grupla ortak ödevler yapıyorsun
B: Her ödevi kendi başına yapıyorsun, tek başına değerlendiriliyorsun
→ Dimension: Learning Environment (collaboration axis)

M1-5
A: Dönem sonunda tek bir büyük sınav, notunun %70'ini belirliyor
B: Dönem boyunca küçük ödevler, sunum ve projeler birikimli değerlendirme
→ Dimension: Assessment Style (exam-heavy vs continuous)

M1-6
A: Yıl boyunca bir portfolyo oluşturuyorsun, çalışmaların birikip değerlendiriliyor
B: Belirli sorulara zamanlı olarak yazılı yanıtlar yazıyorsun
→ Dimension: Assessment Style (portfolio vs analytical writing)
```

**Scoring:** Each selection maps to a preference score (0–100) on the relevant DNA dimension axis. M1-3 and M1-4 together produce the 2D Learning Environment position (structure × collaboration).

---

### M2 — Study Habits & Self-Direction
**4 Likert items (1–5). ~1.5 minutes.**
Scale: 1 = Hiç katılmıyorum, 5 = Tamamen katılıyorum

```
M2-1 (+)
"Bir derste yönlendirme az olsa bile kendi çalışma planımı oluştururum."
→ Independent Learning (capability)

M2-2 (−)
"Nasıl çalışacağıma kendim karar verdiğimde erteleme eğilimim artar."
→ Independent Learning (reversed: low score = self-directed)

M2-3 (+)
"Birden fazla kaynaktan bilgi toplayıp kendi görüşümü oluşturmayı severim."
→ Independent Learning, Writing Intensity (aspiration)

M2-4 (−)
"Net talimatlar olmadan çalışmak beni bunaltır."
→ Independent Learning, Structure preference (reversed)
```

---

### M3 — Career Values Sorter
**8 forced-choice pairs. ~2 minutes.**
Format: "İkisinden hangisi senin için daha önemli?" — student picks one.

```
V1: Yüksek başlangıç maaşı   vs   Topluma katkısı olan bir iş
→ Career Outcomes (salary priority vs impact)

V2: İş güvencesi, istikrar   vs   Risk alıp kendi işini kurma
→ Entrepreneurship (risk tolerance)

V3: Teknik uzmanlık geliştirmek   vs   Ekip yönetmek, liderlik etmek
→ Leadership vs Technical Competency

V4: Milyonlara ulaşan ürünler geliştirmek   vs   Bilgiyi ileriye taşıyan araştırma yapmak
→ Research Intensity vs Innovation/Product (aspiration)

V5: Sektörde çalışmak   vs   Akademiye devam etmek (yüksek lisans / doktora)
→ Research vs Industry Collaboration

V6: Mezun olur olmaz işe girmek   vs   Doğru pozisyonu bulmak için zaman ayırmak
→ Career Outcomes (speed vs fit)

V7: Türkiye'de kariyer yapmak   vs   Yurt dışında kariyer inşa etmek
→ Internationality (career aspiration)

V8: Yaratıcı ve özgün işler üretmek   vs   Analitik ve sistemli düşünmek
→ Creativity vs Analytical Intensity (preference)
```

**Scoring:** Each pair produces a directional signal on two DNA dimensions simultaneously. Stored as structured `career_values` object. Replaces keyword-matching on free-text career_goals for all value-type signals.

---

### M4 — University Experience Preferences
**5 Likert items (1–5 importance). ~1.5 minutes.**
Framing: "Üniversite seçiminde bu özellik senin için ne kadar önemli?"
Scale: 1 = Hiç önemli değil, 5 = Çok önemli

```
M4-1
"Kampüste aktif bir girişimcilik ortamı olması
(startup yarışmaları, kuluçka merkezi, yatırımcı ağı)"
→ Entrepreneurship Culture (aspiration intensity)

M4-2
"Üniversite eğitimi sırasında staj ve sektörle ortak projelerin yer alması"
→ Industry Collaboration (aspiration intensity)

M4-3
"Öğrencilerin araştırma projelerine katılımının teşvik edildiği bir program"
→ Research Intensity (aspiration)

M4-4
"Uluslararası öğrencilerin yoğun olduğu bir kampüs"
→ Internationality (environment preference)

M4-5
"Liderlik gelişim programları veya öğrenci topluluk yönetimi fırsatları"
→ Leadership Development (aspiration)
```

**Adaptive logic:** Only the items corresponding to low-confidence dimensions are shown. If entrepreneurship_confidence is already high (student has clear signals), M4-1 is skipped. The module can present as few as 1 item if only one gap exists.

---

### M5 — Creative & Academic Experience
**2 structured multi-select items. ~1 minute.**
Framing: "Şimdiye kadar hangilerini yaptın?" (Tümünü işaretle)

```
M5-1: Yaratıcı Deneyimler
□ Tasarım veya grafik çalışmaları (dijital / baskı)
□ Video veya film çekimi ve kurgu
□ Müzik aleti çalma veya şarkı söyleme
□ Yazarlık (blog, roman, hikaye, şiir, senaryo)
□ Dijital illüstrasyon veya UI/UX tasarımı
□ Fotoğrafçılık
□ Yaratıcı kodlama (oyun geliştirme, animasyon, generatif sanat)
□ Hiçbirini yapmadım
→ Dimensions: Creativity, Artistic experience, Presentation Intensity (performance)

M5-2: Akademik ve Analitik Deneyimler
□ Uzun araştırma ödevi veya makale yazdım (≥ 5 sayfa)
□ Bilim olimpiyatı veya proje yarışmasına katıldım
□ Bağımsız bir araştırma projesi yürüttüm
□ Veri analizi veya istatistik projesi yaptım
□ Yazılım / uygulama / program geliştirdim (≥ 1 haftalık proje)
□ Kodlama yarışması veya hackathon'a katıldım
□ Hiçbirini yapmadım
→ Dimensions: Analytical Intensity (evidence), Research Intensity (experience), Writing Intensity (evidence)
```

**Scoring:** Each selected option contributes a structured signal to the relevant DNA dimension with evidence type DIRECT (0.80 confidence). Multiple selections stack additively up to a cap.

---

### M6 — Application Readiness
**4 structured items. ~1 minute.**

```
M6-1: "Portfolyon var mı?"
○ Evet, hazır ve paylaşmaya uygun
○ Evet, ama hâlâ geliştiriyorum
○ Hayır, henüz yok
→ Used for: portfolio gate on design/art/architecture programs

M6-2: "Kaç tavsiye mektubu alabilirsin?"
○ 0  ○ 1  ○ 2 veya daha fazla
→ Used for: UK/US competitive program eligibility flag

M6-3: "Üniversite başvurusu yapmayı ne zaman planlıyorsun?"
○ 6 ay içinde
○ 6–12 ay içinde
○ 1–2 yıl içinde
○ 2 yıldan sonra
→ Used for: urgency scoring, remediation prioritization

M6-4: "Başvuru sürecinde video veya canlı mülakat yapabilir misin?"
○ Evet, hazırım
○ Evet, ama pratik yapmam gerekiyor
○ Hayır, tercih etmiyorum
→ Used for: interview-required program flagging
```

---

### M7 — Deal Breakers
**1 multi-select item. ~1 minute.**
Positioned as pre-recommendation filter, not as an assessment.
Framing: "Sonuçlarını göstermeden önce: bunlardan herhangi biri senin için kesinlikle olmaz mı?" (En fazla 3 seçim)

```
□ Yurt (yemekhane/kafeterya dahil) imkânı olması şart
□ Türk öğrenci topluluğu veya Türk derneği olması şart
□ Kampüste aktif bir esports takımı olması şart
□ Mezun sonrası o ülkede çalışma vizesi zorunlu
□ 4 yıldan uzun yurt dışında kalmak istemiyorum
□ Helal yemek seçeneği olması şart
□ Dini ibadet için alan (mescit / kilise vb.) olması şart
□ Tek kişilik oda garantisi olması şart
□ Yıllık toplam maliyet [dinamik eşik: öğrencinin bütçe üst sınırı] üzerinde olmamalı
□ Engelli bireyler için erişilebilirlik altyapısı olması şart
□ Hiçbir kısıtımız yok, tümünü göster
```

**Engine behavior:** Selected deal breakers are stored as `hard_constraints[]`. Programs failing any hard constraint are filtered out of the recommendation list entirely, regardless of match score. A filtered program appears in a separate "Filtered by your preferences" section at the bottom if the student wants to review.

---

## Free-Text + AI Enrichment Pipeline

### Fields

Three free-text fields exist at different journey stages:

| Field | Stage | Prompt | Max Length |
|---|---|---|---|
| `career_narrative` | Onboarding | "Hedeflediğin kariyer veya çalışma alanını birkaç cümleyle anlat." | 400 chars |
| `learning_context` | Profile Completion | "Şimdiye kadar en çok nasıl öğrendiğini anlat — ders dışında da olabilir." | 300 chars |
| `program_context` | Program Exploration | "Bu alanda seni en çok heyecanlandıran konu veya problem nedir?" | 300 chars |

All fields are optional. Students who skip them do not lose match quality — they lose only the enrichment layer.

### AI Processing Pipeline

When a free-text field is submitted (or updated), an enrichment job runs asynchronously using Claude Haiku:

**Input to AI:**
```
Student profile summary (RIASEC top codes, structured career values from M3,
desired competencies if set, language profile, nationality)
+ Free-text content

Task: Extract structured signals from the free text. For each signal:
- domain (from controlled vocabulary)
- signal_type: DOMAIN | VALUE | COMPETENCY | WORK_MODE | CONTEXT
- confidence: 0.0–1.0
- source_quote: the exact phrase that produced this signal
```

**Example — "I want to work on sustainable AI products that improve healthcare access":**

```json
[
  { "signal": "artificial_intelligence",  "type": "DOMAIN",      "confidence": 0.92, "source": "sustainable AI products" },
  { "signal": "sustainability",           "type": "VALUE",       "confidence": 0.85, "source": "sustainable" },
  { "signal": "healthcare",              "type": "DOMAIN",       "confidence": 0.90, "source": "improve healthcare access" },
  { "signal": "social_impact",           "type": "VALUE",       "confidence": 0.78, "source": "improve healthcare access" },
  { "signal": "product_development",     "type": "COMPETENCY",   "confidence": 0.80, "source": "AI products" },
  { "signal": "innovation",             "type": "VALUE",        "confidence": 0.70, "source": "sustainable AI" }
]
```

**Confidence rules for AI-extracted signals:**

- AI signal confirms existing structured signal → confidence = `min(structured_conf + 0.15, 1.0)` (reinforcement)
- AI signal contradicts existing structured signal → flag for review, do not override
- AI signal is new (not captured by any structured field) → confidence = `0.45` (INFERRED_WEAK)
- Signal appears in multiple free-text fields → confidence = `0.60`
- Signal explicitly stated in direct language → confidence = `0.70`

**Storage:**
```
student.career_narrative_signals: [
  { signal: string, type: string, confidence: float, source: string, field: string }
]
```

**Integration with DNA inference:** When computing DNA dimensions, AI-extracted signals are consulted after structured signals. They supplement but never replace structured evidence. A structured V2 = "Risk alıp kendi işini kurma" has priority over an AI-extracted entrepreneurship signal from free text.

**Narrative use:** AI-extracted signals are used verbatim in the match rationale. Instead of "Your career goals align with this program's outcomes," the narrative can say: "You described wanting to work on 'sustainable AI products' — this program's joint industry AI lab and 3 published alumni startups in digital health directly match that direction."

---

## OFFPP Battery — Reading Level Review

All existing OFFPP items reviewed against the 5-second / no-jargon standard:

| Item | Issue | Status |
|---|---|---|
| B1: "Büyük miktarda bilgiyle başa çıkabilirim" | "büyük miktarda" slightly formal; B1 is also deprecated | Deprecated — no action needed |
| B3: "Soyut fikirleri anlamakta zorlanırım" | "soyut" may be unfamiliar to some 16-year-olds; deprecated | Deprecated — no action needed |
| L1: "Başkalarının gizli niyetleri olabileceğini düşünürüm" | Slightly paranoid-sounding; deprecated | Deprecated — no action needed |
| C3: "Olaylar beni pek etkilemez" | "pek" is slightly archaic in this construction | Minor — acceptable as is |
| All A-scale items | Clear, natural Turkish, age-appropriate | ✅ Pass |
| All C-scale items | Clear, appropriate | ✅ Pass |
| All G-scale items | Clear, appropriate | ✅ Pass |
| H1, H2 (existing) | Clear, appropriate | ✅ Pass |
| H3–H5 (new) | Reviewed, corrected | ✅ Pass |
| G4, G5 (new) | Reviewed, corrected | ✅ Pass |
| Q1–Q1e (new) | Reviewed, corrected | ✅ Pass |
| Q4: "Her zaman meşgulüm ve aktifim" | Fine — though note Q4 is Tension scale (deprecated in matching, data preserved) | ✅ Pass |

Active OFFPP items all pass the reading level standard.

## RIASEC Battery — Reading Level Review

All 30 items reviewed:

| Range | Issue | Status |
|---|---|---|
| R1–R5 | All action-based, concrete, clear | ✅ Pass |
| I1–I5 | I4: "Karmaşık teorileri araştırmak ve incelemek" — "karmaşık teoriler" is slightly academic | Minor — acceptable |
| A1–A5 | All clear and concrete | ✅ Pass |
| S1–S5 | All clear, relatable | ✅ Pass |
| E1–E5 | All clear, business-oriented language appropriate | ✅ Pass |
| C1–C5 | All clear | ✅ Pass |

No changes needed to RIASEC items.

## MPQ-40 Battery — Reading Level Review

| Scale | Items Reviewed | Issues |
|---|---|---|
| CE (Cultural Empathy) | CE1–CE8 | All clear. CE7: "değerlerine saygı duyarım" — natural. ✅ |
| SI (Social Initiative) | SI1–SI8 | All clear. Natural conversational Turkish. ✅ |
| OM (Open-Mindedness) | OM1–OM8 | OM1: "Hayatın anlamı üzerine düşünmekten zevk alırım" — slightly philosophical but OK for 17+. OM8: "anlaşmak benim için güçtür" — fine. ✅ |
| ES (Emotional Stability) | ES1–ES8 | ES6: "Kültürel şok benim için yıkıcı olabilir" — "yıkıcı" is vivid but appropriate. ✅ |
| FL (Flexibility) | FL1–FL8 | FL8: "Kendi kültürümden farklı bir ortamda kendimi kaybolmuş hissederim" — natural, clear. ✅ |

No changes needed to MPQ-40 items.

---

## Confidence Impact Summary

After all modules are complete, per-dimension confidence scores:

| Dimension | Before (baseline) | After M1 | After M2 | After M3 | After M4 | After M5 | After M6+M7 | After AI enrichment |
|---|---|---|---|---|---|---|---|---|
| Teaching Style | 0.15 | **1.00** | — | — | — | — | — | 1.00 |
| Assessment Style | 0.15 | **1.00** | — | — | — | — | — | 1.00 |
| Learning Environment | 0.30 | **0.85** | 0.90 | — | — | — | — | 0.90 |
| Independent Learning | 0.40 | 0.50 | **0.80** | — | — | — | — | 0.80 |
| Social Interaction | 0.45 | 0.55 | 0.60 | — | — | — | — | 0.65 |
| Analytical Intensity | 0.20 | — | — | 0.30 | — | **0.65** | — | 0.70 |
| Creativity | 0.35 | 0.40 | — | 0.50 | — | **0.75** | — | 0.80 |
| Research Intensity | 0.65 | — | 0.70 | **0.85** | 0.90 | 0.92 | — | 0.95 |
| Writing Intensity | 0.15 | 0.25 | 0.35 | — | — | **0.55** | — | 0.65 |
| Presentation Intensity | 0.35 | 0.45 | — | — | — | 0.60 | — | 0.65 |
| Competencies | 0.30 | — | — | **0.75** | — | — | — | 0.85 |
| Career Outcomes | 0.60 | — | — | **0.90** | — | — | — | 0.92 |
| Entrepreneurship | 0.40 | — | — | **0.80** | **0.90** | — | — | 0.90 |
| Leadership | 0.35 | — | — | 0.60 | **0.85** | — | — | 0.88 |
| Innovation | 0.25 | — | — | 0.45 | — | 0.55 | — | 0.70 |
| Industry Collaboration | 0.30 | — | — | 0.50 | **0.90** | — | — | 0.90 |
| Internationality | 0.70 | — | — | 0.80 | 0.85 | — | — | 0.88 |
| **Average** | **0.35** | **0.50** | **0.54** | **0.67** | **0.73** | **0.76** | **0.78** | **0.83** |

A student who completes core batteries + all applicable micro-assessments + provides career_narrative reaches average confidence 0.83 — more than double the current baseline.

---

## Implementation Notes

### Data Schema Additions Required

```python
# New fields in StudentVectorInput / StudentProfile:

# From M1
teaching_style_pref:     str    # LECTURE | PROJECT | SEMINAR | MIXED
assessment_style_pref:   str    # EXAM | CONTINUOUS | PORTFOLIO | MIXED
collaboration_pref:      float  # 0–100
structure_pref:          float  # 0–100

# From M2
independent_learning_score: float  # 0–100, computed from M2 items

# From M3
career_values: dict  # {salary_priority: HIGH|MED|LOW, risk_tolerance: ..., etc.}

# From M4
experience_priorities: dict  # {entrepreneurship: 1-5, industry: 1-5, ...}

# From M5
creative_experiences:  list[str]  # controlled vocabulary
academic_experiences:  list[str]  # controlled vocabulary

# From M6
portfolio_status:      str    # READY | IN_PROGRESS | NONE
recommendation_letters: int   # 0, 1, 2+
application_timeline:  str    # 6MO | 12MO | 24MO | LATER
interview_ready:       str    # READY | NEEDS_PREP | NO

# From M7
hard_constraints: list[str]  # from controlled vocabulary

# Free-text
career_narrative:         str  # max 400 chars
learning_context:         str  # max 300 chars
program_context:          str  # max 300 chars
career_narrative_signals: list[dict]  # AI-extracted, async
```

### Adaptive Module State Tracking

```python
class AssessmentProgress:
    core_batteries_complete: bool
    m1_complete: bool
    m2_complete: bool | None  # None = not triggered
    m3_complete: bool | None
    m4_complete: bool | None
    m5_complete: bool | None
    m6_complete: bool
    m7_complete: bool
    stage: Literal["ONBOARDING", "PROFILE", "EXPLORATION", "SHORTLISTING", "PREP"]
    overall_dna_confidence: float  # 0–1, updated after each module completion
```

### Trigger Evaluation Timing

Module triggers are evaluated at stage transitions, not at item-completion time. This prevents mid-flow branching that disrupts the student experience. The transition points are:

- ONBOARDING → PROFILE: when final MPQ-40 item is submitted
- PROFILE → EXPLORATION: when student clicks "View Recommendations" for the first time
- EXPLORATION → SHORTLISTING: when student saves ≥3 programs or clicks "Compare"
- SHORTLISTING → PREP: when student clicks "Start Application" or requests report generation
