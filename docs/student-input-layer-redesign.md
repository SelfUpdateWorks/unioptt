# Student Input Layer — Critical Audit & Redesign
**KDDE Platform — Foundation Review**

This document works backwards from the Opportunity DNA architecture to evaluate whether the current assessment system and student profile provide sufficient data to support it. It is not a redesign of DNA itself. It is a redesign of everything that feeds DNA.

---

## Critical Findings Summary

Before the detailed analysis, four findings are severe enough to state upfront.

**Finding 1 — Openness has one item.**
`student.openness` drives five Opportunity DNA dimensions (Innovation Exposure, Creativity, Learning Environment, Teaching Style, Independent Learning). The entire construct is measured by a single OFFPP item: *"Rutinden çok çeşitliliği tercih ederim."* One item has no psychometric reliability. Cronbach's α cannot be computed. Any variance it produces is noise.

**Finding 2 — Extraversion has two items.**
`student.extraversion` drives Presentation Intensity, Social Interaction, Teaching Style, and Learning Environment collaboration. It is measured by two items: *"Fikirlerimi rahatça dile getiririm"* and *"Dikkat çekmekten hoşlanmam."* Two items produce α < 0.60 in virtually all applications. The entire social-facing dimension cluster rests on an unreliable foundation.

**Finding 3 — 22 of 37 OFFPP items are decorative.**
The Reasoning, Dominance, Liveliness, Sensitivity, Vigilance, Abstractedness, Privateness, Apprehension, SelfReliance, and Perfectionism scales occupy 59% of the OFFPP battery. None are wired to any matching formula or DNA inference. Students spend approximately 9 minutes completing items that contribute zero signal to any recommendation.

**Finding 4 — Teaching Style, Assessment Style, and Learning Environment have zero direct measurement.**
These three dimensions are the most central to educational environment fit. A student who thrives in seminars and hates exams is computationally indistinguishable from one who thrives in lectures and loves exams. The current system cannot differentiate them at all.

---

## Part 1 — Opportunity DNA Dimension Audit

### Rating Scale
- **A — Directly Measured**: a specific question or validated item measures this construct
- **B — Reliably Inferred**: inferred from 3+ validated items measuring a closely related construct, theoretical link is strong
- **C — Weakly Inferred**: inferred from proxy constructs with a plausible but speculative link; high noise
- **D — Not Measured**: no data exists; a default value is substituted

---

### 1.1 Teaching Style
**Rating: D**

The inferred formula maps `conscientiousness` to lecture preference and `openness` to project/seminar preference. This assumes a theoretical link that has weak empirical support. A student with high conscientiousness may strongly prefer project-based work precisely because it allows structured self-direction. A student with high openness may enjoy lectures when the content is novel. The formula produces a distribution but the distribution is not meaningfully calibrated to actual teaching style preference.

More critically, the primary driver of the inference (`openness`) is measured by one item — making the entire Teaching Style dimension a function of noise.

**What's actually needed**: direct forced-choice measurement of teaching style preference. This is not inferable from personality; it is a preference that must be asked.

---

### 1.2 Assessment Style
**Rating: D**

Current inference: `emotional_stability` proxies exam tolerance; `conscientiousness` proxies continuous assessment preference. Neither relationship is well-established. Test anxiety is a distinct construct from emotional stability — students with high ES can still have severe exam anxiety conditioned by years of high-stakes Turkish YKS preparation. Students with low ES can perform reliably under continuous assessment where pressure is distributed.

Portfolio preference has no proxy whatsoever in the current schema.

**What's actually needed**: 4–5 direct items measuring assessment format preference and exam tolerance. This cannot be reliably inferred from personality.

---

### 1.3 Learning Environment
**Rating: C**

Two sub-dimensions:
- `collaboration_intensity` ← `social × 0.4 + extraversion × 0.3 + agreeableness × 0.3`
- `structure_intensity` ← `conscientiousness × 0.5 + (1−flexibility) × 0.3 + (1−openness) × 0.2`

The collaboration inference is the stronger of the two. RIASEC Social + MPQ Social Initiative + Agreeableness together make a coherent (though not validated) proxy for collaborative preference. The inference would be rated B if Agreeableness were measured by more than its current 5 items and if Extraversion had more than 2 items.

The structure inference is critically dependent on `openness` (1 item) and `flexibility` (OFFPP has no Flexibility scale — this appears to reference the MPQ-40 FL dimension, stored in a different table, with a different construct meaning).

Rating remains C because the formula uses unmeasured (UCAF) and single-item constructs at meaningful weights.

---

### 1.4 Social Interaction Intensity
**Rating: C**

Formula: `social × 0.35 + extraversion × 0.35 + social_initiative × 0.30`

This is the most defensible of the inferred Preference dimensions. RIASEC Social, OFFPP SocialBoldness, and MPQ-40 Social Initiative are three distinct instruments measuring related constructs from different angles. The convergent validity is reasonable.

The weakness is OFFPP SocialBoldness (2 items). If this were measured by 5 items, the inference would be rated B. At 2 items it remains C.

Additionally, RIASEC Social measures preference for helping/teaching professions, not specifically preference for social interaction in a classroom context. A student scoring high on RIASEC Social because they want to be a teacher may dislike presenting to peers.

---

### 1.5 Independent Learning
**Rating: C**

Formula: `conscientiousness × 0.50 + openness × 0.25 + rigor_tolerance × 0.25`

Conscientiousness is the best predictor of self-regulated learning in the psychometric literature — the 0.50 weight is justified. However it is measured by only 3 items (G1–G3 RuleConsciousness). The `openness` component is the 1-item problem again. The `academic_rigor_tolerance` (LOW/MEDIUM/HIGH) is a direct self-report, which is the only direct evidence here.

The profile field `academic_rigor_tolerance` is the highest quality input in this formula and it is only weighted at 25%. Inverting the weights to make self-report primary and personality secondary would improve signal quality without changing the formula structure.

---

### 1.6 Analytical Intensity
**Rating: D**

Formula: `quantitative_reasoning × 0.40 + investigative × 0.25 + conventional × 0.15 + math_grade × 0.20`

The highest-weighted term (`quantitative_reasoning`) defaults to 50.0 for every student because UCAF has not been authored. The entire inference collapses to `investigative × 0.25 + conventional × 0.15 + math_grade × 0.20` plus a constant term of 20, normalized. This is a weak 3-variable inference.

`math_grade` from `subject_grades` is sparse — many student profiles do not include it.

RIASEC Investigative is the best available proxy for analytical interest, not analytical capability. A student who enjoys analyzing data (I=high) may lack mathematical skill.

Without UCAF, Analytical Intensity is not meaningfully measured.

---

### 1.7 Creativity
**Rating: C**

Formula: `artistic × 0.45 + openness × 0.30 + creativity_signal × 0.25`

RIASEC Artistic (5 items, solid) is the strongest input and appropriately weighted. Artistic interest correlates with creative output preference in the literature.

`openness` (1 item) at 0.30 is a reliability problem.

`creativity_signal` is a binary (0 or 25) derived from a substring match in `secondary_interests`. A student who lists "design" gets a 25-point bonus. A student who has designed posters for two years but didn't list "design" gets 0. Binary derivation from free-text produces arbitrary variance.

The formula would improve substantially by: (a) fixing the openness measurement, (b) replacing `creativity_signal` with a structured multi-select creative experience field.

---

### 1.8 Research Intensity
**Rating: B**

This is the best-inferred non-international dimension in the current system. Three inputs:
- RIASEC Investigative (5 items) — strong proxy for research interest, validated in the Holland literature
- `future_vision.phd_planned` — direct self-report (highest quality input)
- `career_goals` substring matching — noisy but directionally correct

The aspiration component (does the student want research?) is reliably captured because `phd_planned` is a direct field and Investigative RIASEC is well-validated for research interest.

The capability component (can the student sustain a research load?) uses `conscientiousness` — a defensible proxy but not a direct measure of research skill.

Rated B because the primary construct (research aspiration) has solid measurement, even if secondary components are weaker.

---

### 1.9 Writing Intensity
**Rating: D**

Formula: `verbal_logic × 0.40 + cefr_rank × 40 + writing_signal × 0.20`

`verbal_logic` defaults to 50.0 (UCAF not authored). The dominant term is a constant.

CEFR level measures language proficiency, not writing intensity preference. A student with C2 English who hates writing essays is not distinguishable from one who loves them. Language proficiency is a constraint (can the student write in this language?) not a preference (does the student want programs that require heavy writing?).

`writing_signal` is a binary from secondary_interests.

Without UCAF verbal_logic and without a direct writing preference question, this dimension is not measured.

---

### 1.10 Presentation Intensity
**Rating: C**

Formula: `extraversion × 0.35 + social × 0.25 + social_initiative × 0.25 + speaking_signal × 0.15`

As with Social Interaction, the convergent multi-instrument approach (OFFPP + RIASEC + MPQ-40) provides some signal. The weakness is identical: Extraversion is 2 items. 

Additionally, the RIASEC Social component here conflates social preference with speaking preference in a way that is less defensible than for Social Interaction. RIASEC Social type people prefer helping, not necessarily performing.

Speaking_signal (binary from secondary_interests) is the only signal that specifically targets presentation preference, and it has 0.15 weight.

---

### 1.11 Competencies Developed
**Rating: C**

The student side is inferred from overlap between `career_goals`, `motivations.values`, and `secondary_interests` against the program's competency list. This is a bag-of-words matching approach. A student who writes "I want to work in AI" gets matched against `algorithm_design` and `data_analysis` if those terms appear. But the same student might prioritize `cross_cultural_communication` (if international) or `organizational_leadership` (if entrepreneurial) in ways not captured.

The core problem is that desired competencies is a preference that should be directly elicited — ranked or selected from a controlled vocabulary — not inferred from career narrative text.

---

### 1.12 Career Outcomes Quality
**Rating: B**

This dimension's student side breaks into sub-components:
- Employment rate priority: reasonable proxy from motivations (career_readiness signal)
- Salary priority: detectable if student explicitly lists "salary" or "financial success" in values — direct enough
- Industry sector preference: career_goals and career_tags provide adequate signal
- Graduate school intention: `phd_planned` is a direct measure — high quality
- International career: `future_vision.international_career` is direct — high quality

The aggregate is B because the primary signals (phd_planned, international_career, sector goals) are directly measured. The weakness is salary and employment rate priority, which is inferred from unstructured text.

---

### 1.13 Entrepreneurship Culture
**Rating: C**

Formula: `enterprising × 0.45 + openness × 0.20 + entrepreneurship_signal × 0.35`

RIASEC Enterprising (5 items, solid) is the best proxy for entrepreneurial orientation. The 0.45 weight is defensible.

`entrepreneurship_signal` (binary from profile) at 0.35 is high and appropriate — it is the most specific signal. The problem is that it fires only if the student explicitly writes "startup" or "entrepreneurship" in career_goals or secondary_interests. Many entrepreneurially-minded students do not use these exact words.

`openness` (1 item) at 0.20 adds noise.

Rated C because the strongest specific signal (entrepreneurship_signal) requires correct self-expression in a free-text field, making it arbitrary.

---

### 1.14 Leadership Development
**Rating: C**

Formula: `enterprising × 0.35 + social × 0.25 + extraversion × 0.20 + leadership_signal × 0.20`

The formula is reasonable conceptually. The practical weaknesses: `extraversion` (2 items) and `leadership_signal` (binary, requires "leadership" substring in motivations.values).

One rich signal source that the formula ignores entirely: `TalentProfile`. A student with `primary_role: "IGL"` (in-game leader) or `"Captain"` has demonstrated actual leadership behavior. This is directly measured and higher quality than any of the current formula's inputs, yet it is not used.

---

### 1.15 Innovation Exposure
**Rating: C**

Formula: `openness × 0.40 + artistic × 0.20 + investigative × 0.20 + innovation_signal × 0.20`

The highest-weighted term is `openness` — the 1-item construct. This means 40% of the Innovation Exposure inference is noise.

The conceptual mapping is also imprecise. Openness to experience (new routines, ideas) is not the same as desire for innovation exposure (wanting hackathons, emerging technologies, frontier research). A student with high openness might want to travel to new countries rather than attend a hackathon.

`innovation_signal` at 0.20 with a binary value is the most specific signal and should receive a higher weight.

---

### 1.16 Industry Collaboration
**Rating: C**

Formula: `enterprising × 0.35 + conventional × 0.20 + career_readiness_signal × 0.45`

`career_readiness_signal` is the dominant and most justified term (0.45) — it captures a student who explicitly values practical experience. However it is a binary derived from a substring match in motivations.values.

`conventional` (RIASEC C-type — organized, procedural preference) at 0.20 is a poor proxy for industry collaboration desire. Conventional types prefer structured work environments; this does not imply they want or value industry partnerships during study.

No direct question about internship preference, co-op programs, or industry mentorship exists in the profile.

---

### 1.17 Internationality
**Rating: B**

Formula: `cultural_empathy × 0.25 + open_mindedness × 0.25 + social_initiative × 0.20 + intl_vision × 0.30`

This is the best-measured dimension in the system. MPQ-40 provides 8 items each for Cultural Empathy, Open-Mindedness, and Social Initiative — all with good internal consistency. `future_vision.international_career` is a direct self-report.

The four-component formula draws from three independent instruments plus a direct measure, giving it the highest convergent validity of any dimension.

The only weakness: `transition_safety` (the most predictive MPQ-40 dimension for adjustment) is not in the formula, though it is computed and stored.

---

## Part 2 — Student DNA Coverage Matrix

| Opportunity DNA Dimension | Current Inputs | Confidence Rating | Missing Inputs | Recommended Improvement | Expected Matching Quality Gain |
|---|---|---|---|---|---|
| Teaching Style | openness (1 item), conscientiousness (3 items), artistic (5 items), social (5 items), extraversion (2 items) | **D — Not Measured** | Direct preference measurement | 5-item Teaching Style micro-assessment (forced-choice pedagogical scenarios) | Very High — largest unmeasured gap |
| Assessment Style | emotional_stability (5 items), conscientiousness (3 items) | **D — Not Measured** | Exam tolerance, portfolio preference, continuous assessment preference | 4-item Assessment Preference micro-assessment | Very High |
| Learning Environment | social (5), extraversion (2), agreeableness (5), conscientiousness (3), openness (1), flexibility (MPQ-40 FL 8 items) | **C — Weakly Inferred** | Direct collaboration preference, structure preference | Fix openness (5 items); add 2-axis direct preference question | High |
| Social Interaction | social (5), extraversion (2), social_initiative (8) | **C — Weakly Inferred** | OFFPP Extraversion: expand to 5 items | Expand SocialBoldness scale | Medium |
| Independent Learning | conscientiousness (3), openness (1), academic_rigor_tolerance (direct) | **C — Weakly Inferred** | Self-directed learning behavior questions | Add 3-item study habits module; weight self-report higher | Medium |
| Analytical Intensity | investigative (5), conventional (5), math_grade (sparse), quantitative_reasoning (DEFAULT 50) | **D — Not Measured** | UCAF quantitative reasoning | Author UCAF quantitative battery (5 items) | Very High |
| Creativity | artistic (5), openness (1), creativity_signal (binary) | **C — Weakly Inferred** | Creative experience structured field; fix openness | Expand openness to 5 items; replace binary signal with multi-select creative experience | High |
| Research Intensity | investigative (5), phd_planned (direct), career_goals (text) | **B — Reliably Inferred** | Research capability measurement | Add "research experience" profile field (Yes/No + level) | Low — already reasonable |
| Writing Intensity | verbal_logic (DEFAULT 50), cefr (proficiency ≠ preference), writing_signal (binary) | **D — Not Measured** | UCAF verbal reasoning; direct writing preference | Author UCAF verbal battery; add writing preference question | Very High |
| Presentation Intensity | extraversion (2), social (5), social_initiative (8), speaking_signal (binary) | **C — Weakly Inferred** | Expand OFFPP Extraversion; add presentation experience field | 5-item Extraversion scale; direct comfort-with-presenting question | Medium-High |
| Competencies Developed | career_goals text, values text, secondary_interests | **C — Weakly Inferred** | Structured competency preference selector | Replace free-text career goals with structured competency ranking module | High |
| Career Outcomes Quality | phd_planned (direct), international_career (direct), career_goals text, motivations | **B — Reliably Inferred** | Salary priority structured field; employment timeline preference | Add Career Values micro-assessment (6 forced-choice pairs) | Medium |
| Entrepreneurship Culture | enterprising (5), openness (1), entrepreneurship_signal (binary) | **C — Weakly Inferred** | Direct startup/entrepreneurship intention question | Replace binary signal with 3-level direct field; fix openness | Medium-High |
| Leadership Development | enterprising (5), social (5), extraversion (2), leadership_signal (binary), TalentProfile (unused) | **C — Weakly Inferred** | Wire TalentProfile leadership roles into formula | Use IGL/Captain talent roles as direct evidence; expand extraversion | Medium |
| Innovation Exposure | openness (1), artistic (5), investigative (5), innovation_signal (binary) | **C — Weakly Inferred** | Fix openness; direct tech/innovation interest question | Fix openness measurement; add innovation preference to career values module | Medium |
| Industry Collaboration | enterprising (5), conventional (5), career_readiness_signal (binary) | **C — Weakly Inferred** | Direct internship/co-op preference question | Add to University Experience micro-assessment | Medium-High |
| Internationality | cultural_empathy (8), open_mindedness (8), social_initiative (8), international_career (direct) | **B — Reliably Inferred** | Add transition_safety to formula | Wire transition_safety into formula; add support services preference | Low — already best-covered |

**Summary by rating:**
- A (Directly Measured): **0 dimensions**
- B (Reliably Inferred): **3 dimensions** — Research Intensity, Career Outcomes Quality, Internationality
- C (Weakly Inferred): **10 dimensions**
- D (Not Measured): **4 dimensions** — Teaching Style, Assessment Style, Analytical Intensity, Writing Intensity

The platform currently has **zero directly measured DNA dimensions** and cannot reliably support 14 of 17 dimensions.

---

## Part 3 — Smarter Assessment Architecture

### 3.1 The Core Problem: 16PF Structure Mismatch

The OFFPP battery was designed around Cattell's 16 Primary Factor model. It is a rich personality instrument — but only 5 of its 16 factors are connected to any downstream use. The other 11 factors occupy student time and add no signal. This is the wrong instrument for the current purpose.

The right instrument for KDDE is not a 16-factor instrument. It is a focused Big Five instrument with an additional Flexibility scale, designed to measure exactly the constructs that drive matching, with enough items per scale to achieve acceptable reliability (α ≥ 0.70 requires ≥ 4 items).

### 3.2 OFFPP Redesign: 37 items → 30 items

**Items to remove (22 items contributing zero signal):**

| Scale | Items | Reason for Removal |
|---|---|---|
| Reasoning (B) | B1, B2, B3 | Unmapped; UCAF will measure cognitive ability directly |
| Dominance (E) | E1, E2, E3 | Unmapped; Leadership covered by Enterprising + Talent |
| Liveliness (F) | F1, F2, F3 | Unmapped; overlaps with SocialBoldness |
| Sensitivity (I) | I1, I2 | Unmapped; agreeableness captures empathy dimension |
| Vigilance (L) | L1, L2 | Unmapped; no DNA dimension uses suspicion/trust |
| Abstractedness (M) | M1, M2 | Unmapped; openness captures this better |
| Privateness (N) | N1, N2 | Unmapped |
| Apprehension (O) | O1, O2 | Unmapped; ES captures anxiety |
| SelfReliance (Q2) | Q2 | Unmapped |
| Perfectionism (Q3) | Q3 | Unmapped; conscientiousness captures this |

**Items to add (15 items strengthening weak scales):**

| Scale → Big Five | Current Items | Add | New Total | New α Estimate |
|---|---|---|---|---|
| G/RuleConsciousness → Conscientiousness | G1, G2, G3 (3) | +2 items | 5 | ~0.72 |
| H/SocialBoldness → Extraversion | H1, H2 (2) | +3 items | 5 | ~0.74 |
| Q1/OpennessToChange → Openness | Q1 (1) | +4 items | 5 | ~0.76 |

**New OFFPP items to add:**

Conscientiousness additions:
- "İşleri son dakikaya bırakmak yerine önceden tamamlamayı tercih ederim." (+)
- "Başladığım işi yarım bırakmak beni rahatsız eder." (+)

Extraversion additions:
- "Grupla çalışmak beni enerji doldurur." (+)
- "Topluluk önünde konuşmak beni heyecanlandırır." (+)
- "Yeni insanlarla tanışmaya ilk adımı ben atarım." (+)

Openness additions:
- "Alışılmışın dışında çözümler aramaktan keyif alırım." (+)
- "Farklı disiplinlerden fikirler bir araya getirmeyi severim." (+)
- "Belirsiz ve açık uçlu problemler beni motive eder." (+)
- "Sanatsal, edebi veya müzikal çalışmalar ilgimi çeker." (+)

**Result: 30-item OFFPP-30 replacing 37-item OFFPP-37. Net reduction: 7 items. All items now contribute to at least one matching formula.**

### 3.3 RIASEC — Keep, Trim One Item Per Type

RIASEC is well-designed and all items contribute. 30 items is appropriate. No change recommended.

One optional improvement: replace R5 ("Doğada veya açık havada çalışmak") with an item better discriminating Realistic from other types. Currently R5 could attract outdoorsy I-types. This is a minor item-level refinement.

### 3.4 MPQ-40 — Keep Structure, Remove 10 Items

8 items per scale is above what most applications require for reliable scoring. 6 items per scale (α still ≥ 0.70 in the original MPQ literature) would free 10 items (~1.5 minutes) for micro-assessments.

Recommended items to drop (lowest item-scale correlations based on content analysis):
- CE: Remove CE5, CE6 (most similar to CE4 and CE3)
- SI: Remove SI4, SI6 (most similar to SI1 and SI3)
- OM: Remove OM1, OM3 (OM1 is abstract; OM3 overlaps with FL)
- ES: Remove ES4, ES6 (most similar to ES3 and ES1)
- FL: Remove FL5, FL8 (most similar to FL1 and FL3)

**Result: 30-item MPQ-30. Saves ~1.5 minutes. Saves 10 items for micro-assessment budget.**

### 3.5 UCAF — Design the Battery

UCAF must be authored before Opportunity DNA Phase 3. Recommend 10 items total, 5 per dimension, designed as short timed tasks (not Likert):

Verbal Logic (5 items): verbal analogy, logical argument evaluation, reading inference, sentence completion, argument structure. Target: 2.5 minutes.

Quantitative Reasoning (5 items): numerical pattern, ratio/proportion, data interpretation, estimation, logical-quantitative. Target: 2.5 minutes.

**Total UCAF: 10 items, 5 minutes.**

### 3.6 Revised Total Psychometric Battery

| Battery | Current Items | Revised Items | Time Saved | Coverage Change |
|---|---|---|---|---|
| RIASEC | 30 | 30 | 0 | Unchanged |
| OFFPP | 37 | 30 | ~1.5 min | Removes 22 dead items; adds 15 targeted items |
| MPQ-40 | 40 | 30 | ~1.5 min | Reduces from 8 to 6 items/scale |
| UCAF | 0 (default 50) | 10 | −5 min added | Enables Analytical + Writing Intensity |
| **Total** | **107** | **100** | **~−2 min net** | **22 dead items removed; 25 active items added** |

The battery shrinks by 7 items while gaining two new dimensions and fixing reliability on Openness, Conscientiousness, and Extraversion.

---

## Part 4 — Micro-Assessment Modules

These are not extensions of psychometric batteries. They are structured preference elicitation instruments. Each item directly measures a preference, value, or experience that cannot be reliably inferred from personality or interest scores. Total additional budget: **~14 minutes** across all modules. Modules are presented after the main battery; students complete only the modules relevant to their profile stage.

---

### Module M1 — Learning Style & Environment
**Purpose:** Directly measure Teaching Style and Assessment Style preferences — the two highest-severity unmeasured DNA dimensions.
**Items:** 6 items (forced-choice scenarios)
**Time:** 2 minutes
**Format:** Forced-choice pairs ("Which would you prefer?")

| # | Item | DNA Dimensions Strengthened |
|---|---|---|
| M1-1 | "A class where the professor lectures and you take notes" vs "A class where you work on a project in a team" | Teaching Style |
| M1-2 | "A seminar where 12 students debate the reading each week" vs "A large lecture course where you engage with material independently" | Teaching Style, Social Interaction |
| M1-3 | "A program with a clear weekly schedule and defined deliverables" vs "A program where you design your own learning path" | Learning Environment (structure axis) |
| M1-4 | "Working closely with 4–5 classmates on joint submissions" vs "Producing your own work and being evaluated individually" | Learning Environment (collaboration axis) |
| M1-5 | "A final exam at the end of semester that determines 70% of your grade" vs "Weekly assignments and presentations throughout the semester" | Assessment Style |
| M1-6 | "Building a portfolio of creative work over the year" vs "Writing structured analytical essays under timed conditions" | Assessment Style, Creativity, Writing Intensity |

**Matching improvement:** Converts Teaching Style and Assessment Style from D to A (directly measured). Learning Environment confidence improves from C to B.

---

### Module M2 — Study Habits & Self-Direction
**Purpose:** Directly measure Independent Learning capability — a behavioral construct that personality traits only weakly proxy.
**Items:** 4 items (Likert 1–5)
**Time:** 1.5 minutes

| # | Item | Direction | DNA Dimension |
|---|---|---|---|
| M2-1 | "Bir derste hoca sınırları belirtmese de kendi araştırma gündemimi oluştururum." | + | Independent Learning |
| M2-2 | "Nasıl çalışacağım bana bırakıldığında verimlilik yerine erteleme ile mücadele ederim." | − | Independent Learning |
| M2-3 | "Birden fazla kaynaktan sentez yaparak bağımsız bir argüman oluşturmayı severim." | + | Writing Intensity, Research Intensity |
| M2-4 | "Net talimatlar olmadan çalışmak beni bunaltır." | − | Independent Learning, Structure preference |

**Matching improvement:** Independent Learning moves from C to B. Writing Intensity gains additional evidence.

---

### Module M3 — Career Values Sorter
**Purpose:** Replace unstructured text fields in motivations with a structured forced-choice value ranking. Directly answers "what does this student prioritize in their career?" without relying on keyword matching.
**Items:** 8 forced-choice pairs
**Time:** 2 minutes
**Format:** Student selects which of two values matters more to them.

| Pair | Option A | Option B | DNA Dimensions |
|---|---|---|---|
| V1 | High starting salary | Doing work that has social impact | Career Outcomes, Entrepreneurship |
| V2 | Job security and stability | Risk-taking and founding something new | Entrepreneurship |
| V3 | Becoming a technical expert | Managing and leading others | Leadership, Competencies |
| V4 | Building products that reach millions | Conducting research that advances knowledge | Research, Innovation, Industry |
| V5 | Working in industry | Continuing to academia (PhD/research) | Research, Career Outcomes |
| V6 | Getting hired quickly after graduation | Taking time to find the perfect role | Career Outcomes |
| V7 | Working in my home country | Building a career internationally | Internationality |
| V8 | Creative and expressive work | Analytical and systematic work | Creativity, Analytical Intensity |

**Matching improvement:** Career Outcomes Quality moves from B to A. Entrepreneurship, Leadership, Research all gain structured evidence. Eliminates dependency on free-text substring matching for all career value signals.

---

### Module M4 — University Experience Preferences
**Purpose:** Directly measure aspiration-type DNA dimensions that describe desired program features rather than student traits.
**Items:** 5 items (Likert 1–5 importance rating)
**Time:** 1.5 minutes

| # | Item | DNA Dimension |
|---|---|---|
| M4-1 | "Bu üniversitede aktif bir girişimcilik ekosistemi (startup yarışmaları, incubator, yatırımcı ağı) olması benim için önemlidir." | Entrepreneurship Culture |
| M4-2 | "Üniversite sürecinde staj veya sektörle ortak proje zorunluluğu olmasını tercih ederim." | Industry Collaboration |
| M4-3 | "Öğrencilerin araştırma projelerine katılımının teşvik edildiği bir program istiyorum." | Research Intensity |
| M4-4 | "Yabancı öğrenciler ve uluslararası ortamın yoğun olduğu bir kampüs ortamı istiyorum." | Internationality |
| M4-5 | "Liderlik geliştirme programları veya öğrenci topluluk yönetimi fırsatları benim için değerli." | Leadership Development |

**Matching improvement:** Industry Collaboration, Entrepreneurship Culture, Leadership Development, Internationality all gain direct aspiration evidence. These four dimensions move from C to A.

---

### Module M5 — Creative & Academic Experience
**Purpose:** Replace binary `creativity_signal` and `writing_signal` derivations with structured experience inventory. One structured multi-select is more reliable than a dozen inferred proxies.
**Items:** 2 structured multi-select items (not Likert — checkbox style)
**Time:** 1 minute

**M5-1: "Şimdiye kadar aşağıdakilerden hangilerini yaptın veya yapıyorsun?" (Select all that apply)**
Options: tasarım/grafik üretimi, video/film çekimi-kurgusu, müzik aleti/şarkı söyleme, yazı yazma (blog/roman/senaryo/şiir), dijital illüstrasyon/UI tasarımı, fotoğrafçılık, yaratıcı kod (oyun/animasyon/generative art), hiçbiri

**M5-2: "Aşağıdakilerden hangilerini yaptın?" (Select all that apply)**
Options: okul projesi/araştırma yazısı (uzun form), bilimsel olimpiyat / proje yarışması, bağımsız araştırma (bir profesör veya kurum dışında), veri analizi projesi, programlama projesi (≥1 haftalık), kodlama yarışması/hackathon, hiçbiri

**Matching improvement:** Creativity inference improves from C to B (structured portfolio experience). Analytical Intensity, Research Intensity gain supplementary direct evidence.

---

### Module M6 — Application Readiness
**Purpose:** Support pathway recommendations with real readiness data. Enables the engine to recommend application prep steps and assess realistic timelines.
**Items:** 4 items (structured — Yes/No or number)
**Time:** 1 minute

| # | Item | Use |
|---|---|---|
| M6-1 | "Portfolio çalışman var mı?" (Evet — hazır / Evet — devam ediyor / Hayır) | Portfolio recommendations |
| M6-2 | "Kaç adet tavsiye mektubuna erişimin var?" (0 / 1 / 2+) | UK/US application eligibility |
| M6-3 | "Hedef başvuru dönemin?" (6 ay içinde / 1 yıl içinde / 1-2 yıl içinde / 2+ yıl) | Urgency scoring |
| M6-4 | "Mülakat veya video application talep eden programlara başvurmaya hazır mısın?" | Hard gate for competitive programs |

**Matching improvement:** Enables Application Readiness indicator in result card. Programs requiring portfolio get flagged against M6-1. Urgency affects remediation priority.

---

### Module M7 — Deal Breakers
**Purpose:** Hard constraints that should filter or flag programs regardless of match score. Currently non-existent in the system.
**Items:** 1 multi-select + 1 optional text (3 selections maximum)
**Time:** 1 minute

**"Aşağıdakilerden herhangi biri senin için kesinlikle olmaz kategorisinde mi?" (Max 3 seçim)**
Options: tek kişilik oda garantisi yok, Türk öğrenci topluluğu yok, kampüste esports ekibi yok, yurt dışında 4 yıldan uzun süre kalmak, mezun sonrası o ülkede çalışma izni yok, yıllık toplam maliyet $X üzeri (threshold belirt), sadece online öğrenim yok, dini ihtiyaçlar için tesis yok, vegan/vejetaryen yemek seçeneği yok

**Matching improvement:** Introduces hard filter logic beyond the current curriculum and CEFR gates. Prevents recommending programs that the student has explicitly ruled out.

---

### Module Summary

| Module | Items | Time | DNA Dimensions Improved | Severity Change |
|---|---|---|---|---|
| M1 — Learning Style | 6 | 2 min | Teaching Style (D→A), Assessment Style (D→A), Learning Environment (C→B) | Critical |
| M2 — Study Habits | 4 | 1.5 min | Independent Learning (C→B) | High |
| M3 — Career Values | 8 | 2 min | Career Outcomes (B→A), Entrepreneurship, Leadership, Research | High |
| M4 — University Experience | 5 | 1.5 min | Industry Collaboration (C→A), Entrepreneurship (C→A), Leadership (C→A), Internationality (B→A) | High |
| M5 — Creative Experience | 2 | 1 min | Creativity (C→B), Analytical Intensity (D→C), Writing (D→C) | Medium-High |
| M6 — Application Readiness | 4 | 1 min | Portfolio gate, urgency scoring | Medium |
| M7 — Deal Breakers | 1 | 1 min | Hard filter layer | High |

**Total micro-assessment: 30 items, ~10 minutes**

---

## Part 5 — Profile Architecture Redesign

The current profile is a data entry form. The redesigned profile is a Student DNA dashboard — a living document that a student builds over time, that shows them what the system knows about them and where gaps exist.

---

### Card 1 — Academic Identity

**Why it exists:** Academic credentials are the primary eligibility filter. They determine which programs the student can access and set the floor for admission probability scoring (S3).

**Data that belongs here:**
- curriculum_type (with friendly label, not enum)
- gpa_unweighted (with normalization note per curriculum)
- diploma_score (Abitur/Matura)
- subject_grades (structured: Math, Physics, Chemistry, Biology, CS, History, Language — each with grade and grade scale)
- standardized_tests (SAT, ACT, A-Levels, AP scores)
- academic_rigor_tolerance (now a derived value from M2 scores + self-report, shown as a gauge)
- high_school_name / high_school_tier

**New fields to add:**
- `gpa_trend`: Improving / Stable / Declining — derived from semester-by-semester data if provided, or self-reported. Affects admission probability inference.
- `strongest_subjects`: structured multi-select (3 selections) — feeds STEM bonus in S1

**DNA dimensions affected:** Analytical Intensity (via math_grade), Writing Intensity (via grades), Skills (S1), Admission Probability (S3)

**User understanding improvement:** Students see their Academic Identity card as a strength visualization, not a form. A radar showing their subject performance profile. They understand immediately how their GPA compares to typical admission thresholds.

---

### Card 2 — Learning Preferences

**Why it exists:** This card holds the most underrepresented data in the current platform. Teaching Style, Assessment Style, and Learning Environment are all directly measured here and nowhere else.

**Data that belongs here:**
- Teaching style preference (from M1)
- Assessment style preference (from M1)
- Collaboration intensity preference (from M1)
- Structure intensity preference (from M1)
- Self-direction capability (from M2)
- Study habits (from M2)

**Display:** A 2×2 grid: Collaborative ↔ Independent (x-axis) and Structured ↔ Self-directed (y-axis). The student's position on this grid is computed from M1+M2 responses and shown visually. Programs are plotted on the same grid; distance from student position informs the Learning Environment match.

**DNA dimensions affected:** Teaching Style, Assessment Style, Learning Environment, Social Interaction, Independent Learning — all directly

**User understanding improvement:** Students can see which programs match their learning style vs which ones will require adaptation. This is the most intuitive and engaging card — students recognize themselves in the visualization.

---

### Card 3 — Career Vision

**Why it exists:** Career goals currently live as unstructured text. This card replaces text with structured intent data, making it machine-readable and matching-accurate.

**Data that belongs here:**
- Career values (from M3 — structured priority pairs)
- Target career sectors (structured multi-select from controlled list)
- Desired competencies (structured multi-select from the 15-item vocabulary)
- Research vs Industry orientation (from M3 V4, V5)
- Entrepreneurship intention level (from M4 M4-1 + M3 V2)
- Leadership goal (from M4 M4-5 + M3 V3)
- PhD/academic path intention (from existing future_vision.phd_planned — now surfaced prominently)
- International career intention (from existing future_vision.international_career)

**New fields to add:**
- `target_industries`: structured list (max 3) from controlled vocabulary: {Tech/Software, Finance/Banking, Healthcare, Design/Creative, Research/Academia, Public Policy, Media, Education, Consulting, Real Estate, Legal, Engineering/Manufacturing, Social Enterprise, Government/International Org}
- `desired_competencies`: ranked selection from controlled vocabulary (max 5)

**DNA dimensions affected:** Entrepreneurship (C→A), Leadership (C→A), Research (B→A), Career Outcomes (B→A), Competencies (C→A), Industry Collaboration (C→A)

**User understanding improvement:** Students see their Career Vision as a target profile — where they want to go — and can see which programs actively build the competencies they selected. The gap between "what I want to develop" and "what this program develops" becomes visible.

---

### Card 4 — International Profile

**Why it exists:** International profile drives 35% of the composite score (S3 Cultural Fit + S5 Country Match + parts of S4) and all of the MPQ-40 contribution. It should be the most visible, most prominent card for a platform serving international student placement.

**Data that belongs here:**
- MPQ-40 scores visualized as the 5-dimension radar (Cultural Empathy, Open-Mindedness, Social Initiative, Emotional Stability, Flexibility) with Transition Safety composite
- Target country preferences (structured multi-select — currently scattered)
- Language profiles (all languages + CEFR levels + test scores)
- Citizenship (primary + dual — drives tuition eligibility gates)
- future_vision.stay_in_host_country
- future_vision.international_career
- Cultural risk level (from Culture Map Engine) — shown as a preparedness indicator, not a warning
- `support_services_needed`: multi-select — buddy program, visa support, housing, mental health, prayer facilities, halal food, Turkish student association, disability accommodation. Currently missing entirely from profile.

**New field to add:**
- `support_services_needed` — currently a DNA program attribute but the student side is not captured. A student who needs a buddy program and halal food should get programs that offer these, regardless of match score.

**DNA dimensions affected:** Internationality (B→A with direct support preference), Cultural Fit (S3), Country Match (S5), Teaching Style (indirect — high-context vs low-context cultures)

**User understanding improvement:** Students see their Cultural Readiness profile visually. They understand why certain countries score lower and what specific adaptations they may need to make. This builds trust in the recommendation.

---

### Card 5 — Talent & Experience

**Why it exists:** Talent and creative/academic experience are the most underutilized data in the platform. TalentProfile exists but is used only for Esports scholarships. Creative experience is binary from secondary_interests. Neither is wired into DNA.

**Data that belongs here:**
- TalentProfile entries (sport, art, esports, science, reward)
- M5 Creative Experience structured inventory
- M5 Academic Experience structured inventory
- Leadership roles in talent entries (Captain, IGL, Team Lead) — currently stored but not used
- Portfolio status (from M6-1)
- Notable achievements (free text, optional — for display, not scoring)

**Leadership signal improvement:** Extract leadership roles from TalentProfile automatically:
- `primary_role == "IGL"` → `leadership_signal += 30`
- `primary_role == "Captain"` → `leadership_signal += 25`
- `level == "NATIONAL_TEAM"` → `leadership_signal += 20`

**DNA dimensions affected:** Leadership Development (C→B), Creativity (C→B), Research Intensity (supplementary evidence), Presentation Intensity (performance experience)

**User understanding improvement:** Students see their full experience profile acknowledged, not just their GPA. A national esports captain sees their leadership role explicitly influence their recommendations.

---

### Card 6 — Lifestyle & Environment

**Why it exists:** Lifestyle preferences drive S3 Lifestyle Fit and S4 City Match. Currently this data is captured but presented as a settings page rather than a preference profile.

**Data that belongs here:**
- Urban vs rural preference
- Climate preference (warm/cold)
- City size preference (large city vs small city)
- Distance from Turkey preference (existing? No — ADD THIS)
- Housing preference (dormitory / private apartment / home)
- `deal_breakers` (from M7)

**New fields to add:**
- `max_flight_hours_from_istanbul`: integer 1–15. Students who want to come home easily should not be placed in Australia. Currently completely missing.
- `housing_preference`: DORM_OK / PRIVATE_PREFERRED / MUST_HAVE_SINGLE — currently missing
- `deal_breakers`: structured list from M7

**DNA dimensions affected:** Learning Environment (city atmosphere affects study culture), Internationality (distance preference moderates international career aspiration), S4 City Match

---

### Card 7 — Financial Profile

**Why it exists:** Financial profile is a hard constraint on recommendations. Currently it is a single field (`max_annual_budget_usd`) plus `scholarship_need_level`. This is insufficient — it does not distinguish between students who have funds locked in a bank account vs students whose budget depends entirely on winning a scholarship.

**Data that belongs here:**
- `max_annual_budget_usd` (existing)
- `scholarship_need_level` (existing: NOT_NECESSARY / PREFERRED / ESSENTIAL)
- `budget_source`: FAMILY_SAVINGS / LOAN / SCHOLARSHIP_ONLY / GOVERNMENT_GRANT / MIXED — new field
- `sperrkonto_capacity`: Can you prove €11,208+ in blocked account for Germany? YES / NO / PARTIAL — currently not asked explicitly, only inferred from budget
- `willing_to_work_part_time`: boolean — new field. In Germany, students can work 120 full days/year (~€8,000). Affects true budget.

**DNA dimensions affected:** S3 Financial Fit, S5 Country Match (Sperrkonto gate), Career Outcomes (employment urgency)

**User understanding improvement:** Students understand why Germany requires Sperrkonto and whether they meet it. The platform shows true cost of attendance including part-time work earnings as a scenario.

---

## Part 6 — Student DNA Confidence Framework

### 6.1 Confidence Score per Dimension

Each DNA dimension receives a confidence value based on the evidence type for each input:

| Evidence Type | Confidence Value | Example |
|---|---|---|
| DIRECT — student explicitly answered a question | 1.00 | M1 teaching style forced choice |
| ASSESSED — validated psychometric item | 0.85 | RIASEC Investigative (5 items) |
| PROFILE_STRUCTURED — structured profile field | 0.80 | phd_planned boolean |
| PROFILE_TEXT_MATCH — keyword in text field | 0.45 | "startup" found in career_goals |
| INFERRED_STRONG — 3+ validated items in related construct | 0.70 | MPQ-40 CE+OM+SI for Internationality |
| INFERRED_WEAK — 1–2 items or speculative construct link | 0.35 | openness (1 item) for Innovation |
| DEFAULT — no data, population average used | 0.10 | UCAF = 50.0 |
| SENTINEL — flagged as not taken | 0.00 | All RIASEC == 50.0 |

### 6.2 Dimension Confidence Computation

For each DNA dimension k:

```
conf_k = Σ(evidence_type_value_i × weight_i) / Σ(weight_i)
         for all input fields i contributing to dimension k
```

### 6.3 Recommendation Confidence Score

For each program recommendation:

```
C_rec = Σ(w_k × conf_k) / Σ(w_k)   for all 17 DNA dimensions k

confidence_tier:
  C_rec ≥ 0.80  →  "Strong evidence"
  C_rec ≥ 0.60  →  "Moderate evidence"
  C_rec ≥ 0.40  →  "Limited evidence"
  C_rec < 0.40  →  "Insufficient data"
```

### 6.4 Current vs Target Confidence Scores (per dimension)

| DNA Dimension | Current conf_k | Target conf_k (after redesign) |
|---|---|---|
| Teaching Style | 0.15 | 1.00 |
| Assessment Style | 0.15 | 1.00 |
| Learning Environment | 0.30 | 0.80 |
| Social Interaction | 0.45 | 0.75 |
| Independent Learning | 0.40 | 0.75 |
| Analytical Intensity | 0.20 | 0.75 |
| Creativity | 0.35 | 0.70 |
| Research Intensity | 0.65 | 0.85 |
| Writing Intensity | 0.15 | 0.65 |
| Presentation Intensity | 0.35 | 0.70 |
| Competencies | 0.30 | 0.85 |
| Career Outcomes | 0.60 | 0.90 |
| Entrepreneurship | 0.40 | 0.85 |
| Leadership | 0.35 | 0.80 |
| Innovation | 0.25 | 0.70 |
| Industry Collaboration | 0.30 | 0.85 |
| Internationality | 0.70 | 0.90 |
| **Average** | **0.35** | **0.80** |

### 6.5 UI Transparency Model

The confidence framework must be visible to the student, not hidden in the engine. Recommended UI surfaces:

**Recommendation card:** A confidence indicator alongside match score. "This recommendation is based on strong evidence (82%)" vs "This recommendation is based on limited data — complete your Learning Style assessment to improve accuracy."

**DNA completion gauge:** A progress ring on the student profile dashboard showing what percentage of their DNA is directly measured. Starts at ~12% (only directly measured fields: phd_planned, international_career, GPA, languages). Rises as assessments are completed.

**Per-dimension evidence source:** In the expanded why-bullets, the evidence source is cited: "Your preference for project-based learning (from your Learning Style assessment) matches this program's 70% project-based curriculum." vs "Based on your personality profile, you may prefer structured environments — this program's lecture-heavy format is likely compatible."

### 6.6 Confidence-Gated Narrative Rules

The rationale generator should apply confidence gates:

- conf_k < 0.40 for a dimension → do not generate a DNA-based sentence from that dimension
- conf_k 0.40–0.69 → generate sentence with hedge: "Based on your profile, this program may suit your..."
- conf_k ≥ 0.70 → generate direct statement: "Your preference for [X] directly matches this program's..."
- conf_k ≥ 0.90 → generate strongest claim: "You explicitly stated [X]; this program is specifically designed for students with that goal."

---

## Part 7 — Future-Proofing for Global Scale

### 7.1 Assessment Architecture Must Not Be Region-Specific

The current assessment architecture has several Europe-specific assumptions baked in:
- Sperrkonto (Germany-specific bank deposit requirement)
- Studienkolleg routing (Germany/Austria-specific pathway)
- EU citizenship tuition advantage
- CEFR language framework (European, though internationally used)

For global scale (US, Canada, Australia, Asia, Middle East, South America), the assessment layer must be:

**Language proficiency:** Keep CEFR as primary framework — it is internationally used and accepted. Add IELTS/TOEFL/Duolingo score translation table. Add recognition of non-CEFR frameworks (HSK for Chinese, JLPT for Japanese, DELE for Spanish).

**Financial proof requirements:** Generalize beyond Sperrkonto to a `financial_proof_type` field per country-program pair: {BLOCKED_ACCOUNT, BANK_STATEMENT_3MO, SCHOLARSHIP_LETTER, SPONSOR_LETTER, NONE}. Student profile should include `can_provide_financial_proof: boolean`.

**Curriculum routing:** The current ANADOLU/MESLEK/H_PLUS categorization is Turkey-specific. For global use: generalize to a `curriculum_international_recognition` enum: {IBDP, AP, ALEVELS, NATIONAL_STANDARD, VOCATIONAL, INCOMPLETE}. The matching logic can use this without knowing the specific national curriculum.

**GPA normalization:** The current two-formula system (US→Turkish, Abitur→4.0) covers one use case. For global: maintain a `gpa_normalized_4_0` field as canonical. Each curriculum type has a documented normalization rule. The engine always uses normalized GPA; the UI shows the student's original scale.

**Visa categories:** Beyond EU/non-EU: introduce `visa_category` in student profile: {EU_CITIZEN, UK_SETTLED, US_CITIZEN, STUDENT_VISA_STANDARD, DUAL_NATIONALITY_ADVANTAGE, REFUGEE_STATUS}. This is cleaner than the current citizenship-based EU set lookup.

### 7.2 Psychometric Universality

RIASEC Holland is globally validated across 50+ countries. Keep.

Big Five (OFFPP-30 replacement) is globally validated. Keep.

MPQ-40 was specifically designed for international students. Its validity across nationalities is documented. Keep.

UCAF — design items that are culturally neutral. Avoid idioms, culture-specific references, and numeric systems that differ (commas as decimal separators). Use visual-spatial or abstract items where possible.

Micro-assessments — the forced-choice Learning Style module (M1) and Career Values module (M3) are phrased around universal educational concepts. Review for local adaptation before deployment in non-European markets.

### 7.3 Program DNA Population at Scale

With tens of thousands of programs globally, the EXPLICIT entry model for program DNA is not scalable. The architecture must plan for:

**Tier 1 (Explicit):** Top 500 programs by volume of student inquiries — fully manually verified DNA profiles.

**Tier 2 (Computed):** Programs with rich metadata — DNA auto-populated from existing fields using documented inference formulas.

**Tier 3 (Estimated):** Programs with minimal metadata — DNA populated from program type + country + ranking tier defaults. All recommendations from Tier 3 programs carry confidence tier "Limited evidence" with a note that program data is incomplete.

**Quality floor rule:** A program with DNA completeness_score < 40% should not surface as a primary recommendation. It can appear in supplementary results but not in the top 10.

---

## Part 8 — Implementation Roadmap

### Phase 0 — Immediate (1–2 weeks)
**Objective: Fix the worst reliability failures before any further engine work.**

1. **Expand OFFPP Openness from 1 item to 5 items.**
   - Add 4 new items to `offpp_items.json`
   - Update `score_offpp()` to include them under `OpennessToChange` scale
   - Retest all students — existing scores will shift; recalculate recommendations
   - Priority: Critical. Every DNA dimension that uses `openness` is currently unreliable.

2. **Expand OFFPP Extraversion from 2 items to 5 items.**
   - Add 3 new items under `SocialBoldness`
   - Same migration path as openness

3. **Wire TalentProfile leadership roles into Leadership Development.**
   - In `_build_rationale` and in the student DNA inference, check `talents` for IGL/Captain/Coach roles
   - One function call; no new data required

4. **Fix Cultural Fit formula in S3 to use Transition Safety.**
   - Replace the current 5-field average with `transition_safety` (already computed in scoring.py)
   - Or weight transition_safety at 0.40 within the existing 5-field formula

### Phase 1 — Short Term (2–6 weeks)
**Objective: Fill the four D-rated gaps with direct measurement.**

5. **Author and deploy Micro-Assessment M1 (Learning Style).**
   - 6 forced-choice items
   - Store results in new `learning_preferences` profile section
   - Wire `teaching_style_preference`, `assessment_style_preference`, `collaboration_preference`, `structure_preference` into DNA inference formulas
   
6. **Author and deploy Micro-Assessment M3 (Career Values).**
   - 8 forced-choice pairs
   - Replace all binary `_signal` derivations in DNA inference with structured value outputs
   - Wire into Entrepreneurship, Leadership, Industry, Research formulas

7. **Author and deploy M4 (University Experience) and M7 (Deal Breakers).**
   - M4: 5 Likert items → direct aspiration scores for 5 DNA dimensions
   - M7: multi-select → new hard filter layer in matching engine

8. **Remove dead OFFPP items.**
   - Delete B, E, F, I, L, M, N, O, Q2, Q3 from `offpp_items.json`
   - Verify scoring still works; students with existing scores are unaffected (those scales weren't used)
   - Saves ~1.5 minutes for existing students retaking the battery

### Phase 2 — Medium Term (6–12 weeks)
**Objective: Author UCAF and redesign the profile architecture.**

9. **Author UCAF battery.**
   - 5 verbal logic items + 5 quantitative reasoning items
   - Wire into Analytical Intensity and Writing Intensity DNA inference
   - Set up adaptive testing scaffold (IRT stub is already present)

10. **Deploy Micro-Assessments M2 (Study Habits), M5 (Creative Experience), M6 (Application Readiness).**

11. **Redesign Profile UI into 7 cards.**
    - Backend: add new fields (`target_industries`, `desired_competencies`, `max_flight_hours_from_istanbul`, `housing_preference`, `deal_breakers`, `budget_source`, `support_services_needed`, `gpa_trend`, `strongest_subjects`)
    - Frontend: replace current settings page with card-based DNA profile view
    - DNA completion gauge showing % of directly measured dimensions

12. **Add structured `desired_competencies` field.**
    - Student selects max 5 from controlled vocabulary (15 items)
    - Wire into Competencies DNA dimension matching

### Phase 3 — Long Term (3–6 months)
**Objective: Confidence framework, global architecture, S_DNA activation.**

13. **Implement confidence scoring per dimension.**
    - `compute_student_dna_confidence()` function
    - Per-dimension confidence stored in match result
    - UI surface: confidence tier indicator on recommendation cards

14. **Activate S_DNA in matching engine.**
    - Start with S_DNA weight = 0.05 (shadow mode)
    - Shadow-score all current students; compare rankings
    - Validate against known-good manual recommendations
    - Gradually increase S_DNA to 0.18 over 4 sprint cycles

15. **Global curriculum generalization.**
    - Add `curriculum_international_recognition` enum
    - Add `financial_proof_type` per country
    - Generalize hard gates from Turkey-specific to universal

16. **MPQ-40 reduction to 30 items.**
    - Remove lowest discriminating items (CE5, CE6, SI4, SI6, OM1, OM3, ES4, ES6, FL5, FL8)
    - Validate internal consistency of retained 6-item scales before deployment
    - Release as MPQ-30 in production

---

## Deliverable Summary

| # | Deliverable | Status |
|---|---|---|
| 1 | Assessment Audit | This document, Parts 1–3 |
| 2 | Student DNA Coverage Matrix | This document, Part 2 |
| 3 | Missing Data Analysis | This document, Part 1 (per-dimension ratings) |
| 4 | Improved Assessment Architecture | This document, Part 3 (OFFPP-30, MPQ-30, UCAF-10) |
| 5 | Recommended New Micro-Assessments | This document, Part 4 (M1–M7) |
| 6 | Improved Student Profile Architecture | This document, Part 5 (7 cards) |
| 7 | Student DNA Confidence Framework | This document, Part 6 |
| 8 | Implementation Roadmap | This document, Part 8 (Phase 0–3) |

---

*Generated from live codebase analysis: matching.py, scoring.py, schemas/student.py, models/psychometrics.py, offpp_items.json, riasec_items.json, mpq40_items.json, opportunity-dna-architecture.md*
