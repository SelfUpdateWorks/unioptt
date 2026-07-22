# Opportunity DNA Architecture
**KDDE Platform — Educational Environment Matching Layer**

---

## 1. Concept

Rankings tell a student where a program sits in a prestige hierarchy. Opportunity DNA tells a student what it actually feels like to study there, and whether that experience matches who they are.

The current matching engine evaluates *what field* a student should study (Stage 1 — career match) and *whether they can access a program* (Stage 3 — logistics). What it does not evaluate is whether the educational *environment* of a specific program suits the student's psychological architecture, cognitive strengths, and developmental goals.

Two programs can share a program type, a ranking tier, a country, and a career tag list — and feel completely different to attend. One CS program runs three exams per semester and teaches by lecture; another runs no exams and is 80% group projects. A student's match to these two programs depends not on the field but on who they are as a learner.

Opportunity DNA is the structured answer to: *what kind of learning environment does this program create, and who thrives inside it?*

---

## 2. The 15 Dimensions

Dimensions are organized into three families. Within each family, dimensions are typed as one of:

- **Preference** — student has a style; program has a style; match when they align
- **Demand↔Capability** — program demands a level of capability; student has or lacks it; mismatch means academic risk
- **Aspiration** — student wants to develop something; program either builds it or does not; mismatch means wasted opportunity

This classification governs both the matching formula and the remediation language.

---

### Family 1 — Learning Character
*How the program teaches and what the day-to-day experience is like.*

---

#### 1.1 Teaching Style
**Type:** Preference
**Format:** Structured object — not a single value

```
teaching_style: {
  primary:     LECTURE | PROJECT_BASED | SEMINAR | STUDIO | CASE_METHOD | WORKSHOP
  lecture_pct:      0–100
  project_pct:      0–100
  seminar_pct:      0–100
  self_directed_pct: 0–100
}
```

A student does not have a binary teaching style preference. They have a profile: someone who thrives in structured lectures may also enjoy occasional seminars. The object captures the full pedagogical mix rather than forcing a single label.

**Student mirror:**
Preference is inferred, not declared. High `conscientiousness` + low `openness` → preference for structured lecture. High `openness` + high `artistic` + low `conventional` → preference for studio and project. High `social` + high `extraversion` → preference for seminar and case method.

**Matching:** Weighted distance between student's inferred preference distribution and the program's actual teaching mix.

---

#### 1.2 Assessment Style
**Type:** Preference
**Format:** Structured object

```
assessment_style: {
  primary:              EXAM_HEAVY | CONTINUOUS | PROJECT_BASED | PORTFOLIO | MIXED
  final_exam_weight:    0–100
  project_weight:       0–100
  participation_weight: 0–100
  thesis_required:      boolean
  oral_exam:            boolean
}
```

A student who performs poorly under high-stakes single exams (detectable via low `emotional_stability` + low `conscientiousness`) will systematically underperform in exam-heavy programs regardless of their actual knowledge level. The assessment style match prevents placing students in environments where the evaluation format — not the content — is the obstacle.

**Student mirror:** High `emotional_stability` + high `conscientiousness` → tolerates exam-heavy formats. Low `emotional_stability` + high `openness` + high `conscientiousness` → thrives in portfolio and project-based assessment. `academic_rigor_tolerance: LOW` with `EXAM_HEAVY` program → mismatch.

**Matching:** Primary style compatibility (categorical) plus weighted sub-scores.

---

#### 1.3 Learning Environment
**Type:** Preference
**Format:** Scalar 0–100 on two independent axes

```
learning_environment: {
  collaboration_intensity:  0–100   (0 = solo work dominates, 100 = all group work)
  structure_intensity:      0–100   (0 = entirely self-directed, 100 = highly prescribed)
}
```

These are orthogonal: a program can be collaborative AND structured (case-method MBA) or solo AND self-directed (research PhD). Encoding them as a single label loses this independence.

**Student mirror:**
- `collaboration_intensity` ← `social` × 0.4 + `extraversion` × 0.3 + `agreeableness` × 0.3
- `structure_intensity` ← `conscientiousness` × 0.5 + (1 − `flexibility`) × 0.3 + (1 − `openness`) × 0.2

**Matching:** Euclidean distance on the 2D preference vs. program environment space.

---

#### 1.4 Social Interaction Intensity
**Type:** Preference
**Format:** Scalar 0–100

How much of the program involves presenting to peers, working in groups, networking with industry, debating in class, or performing in front of audiences.

**Student mirror:** `social` × 0.35 + `extraversion` × 0.35 + `social_initiative` (MPQ) × 0.30

**Matching:** Linear distance. A student with Social Interaction Preference 30 matched to a program with Social Interaction Intensity 80 receives a mismatch signal and a preparation note, not a hard block.

---

#### 1.5 Independent Learning Intensity
**Type:** Demand↔Capability
**Format:** Scalar 0–100

How much the program requires self-direction: reading materials not covered in class, forming independent research questions, setting your own study schedule, managing unstructured time.

This is distinct from `structure_intensity`: a program can have low structure (self-directed) but high independence demand — exactly what PhD programs look like.

**Student mirror:** `conscientiousness` × 0.50 + `openness` × 0.25 + (`academic_rigor_tolerance == "HIGH"` ? 25 : `academic_rigor_tolerance == "MEDIUM"` ? 12 : 0) × 0.25

**Matching:** Demand↔Capability type — if `student_capability < program_demand − 20`, this is an academic risk flag. The remediation note targets time management and self-directed study habits.

---

### Family 2 — Cognitive Demand Profile
*What cognitive capacities the program exercises at high intensity.*

Each dimension is Demand↔Capability. The student has existing capabilities (from grades and assessment batteries); the program demands a level. Gaps are academic risks; surpluses are underchallenge risks.

---

#### 2.1 Analytical Intensity
**Type:** Demand↔Capability
**Format:** Scalar 0–100

How heavily the program draws on quantitative reasoning, formal logic, mathematical proof, statistical analysis, or computational thinking.

TUM Computer Science: 88. Harrisburg Game Simulation: 42. Both are currently `program_type: Computer Science`.

**Student mirror:** `quantitative_reasoning_score` (UCAF) × 0.40 + `investigative` × 0.25 + `conventional` × 0.15 + `subject_grades["Math"]` (if available) × 0.20

**Matching:** Gap between student capability and program demand. If `gap > 25`: academic risk remediation. If `gap < −20` (student is far above demand): underchallenge note.

---

#### 2.2 Creativity Intensity
**Type:** Demand↔Capability + Preference
**Format:** Scalar 0–100

How much the program expects original ideation, aesthetic judgment, novel design, or creative problem-solving — beyond correct execution of known methods.

Architecture at TU Berlin: 90. Mechanical Engineering at RWTH: 25.

**Student mirror:** `artistic` × 0.45 + `openness` × 0.30 + (`"design"` or `"art"` in `secondary_interests` ? 20 : 0) × 0.25

**Matching:** Dual-type. First applies as Demand↔Capability: a student with Creativity capability 35 in a Creativity Intensity 85 program will struggle. Then applies as Preference: a student with high capability who *also* wants to express creativity is better matched than one with equal capability who does not.

---

#### 2.3 Research Intensity
**Type:** Aspiration + Demand↔Capability
**Format:** Scalar 0–100

How much the program involves formulating research questions, reviewing literature, conducting original investigation, and producing scholarly output — as opposed to applying established methods.

**Student mirror:**
- Aspiration component: `investigative` × 0.40 + (`"research"` in `career_goals` ? 30 : 0) + (`future_vision.phd_planned` ? 20 : 0)
- Capability component: `conscientiousness` × 0.40 + `openness` × 0.30 + `gpa_unweighted` / 4.0 × 30

**Matching:** The aspiration component is matched as preference (wants research → should get it). The capability component is matched as demand (can sustain a research load → will perform). Both are computed and compared separately.

---

#### 2.4 Writing Intensity
**Type:** Demand↔Capability
**Format:** Scalar 0–100

How much the program requires written output: essays, reports, thesis chapters, literature reviews, case analyses, policy briefs.

**Student mirror:** `verbal_logic_score` (UCAF) × 0.40 + `student_language_cefr_rank` / 6 × 40 + (`"writing"` in `secondary_interests` ? 20 : 0)

Note: This dimension cross-references directly with the language requirement. A program with `writing_intensity: 80` and `min_language_cefr: C1` stacks two demands that reinforce each other — a B2 student faces both a formal language gap and a writing-load gap.

**Matching:** Demand↔Capability with compounding check against language proficiency.

---

#### 2.5 Presentation Intensity
**Type:** Demand↔Capability + Preference
**Format:** Scalar 0–100

How often students are expected to present to audiences — formal oral exams, jury critiques, class presentations, project defenses, case competition pitches.

**Student mirror:** `extraversion` × 0.35 + `social` × 0.25 + `social_initiative` (MPQ) × 0.25 + (`"public_speaking"` in `secondary_interests` ? 15 : 0)

**Matching:** A student with Presentation capability 25 in a Presentation Intensity 80 program receives a preparation note — not a block. Presentation skills are trainable; this is not a hard gate.

---

### Family 3 — Development Output Profile
*What the program builds in students over the degree.*

These dimensions answer: if a student goes through this program, what capacities, networks, mindsets, and opportunities will they have on the other side? Family 3 dimensions are primarily Aspiration type.

---

#### 3.1 Competencies Developed
**Type:** Aspiration
**Format:** Structured list with proficiency level

```
competencies_developed: [
  { name: "systems_thinking",     level: "FOUNDATIONAL" | "PROFICIENT" | "EXPERT" },
  { name: "data_analysis",        level: "PROFICIENT" },
  { name: "cross_cultural_comm",  level: "EXPERT" },
  ...
]
```

A controlled vocabulary of competencies is required. A competency name like "teamwork" is too vague; "cross_cultural_communication" is specific and matchable against student goals.

The controlled vocabulary spans: `systems_thinking`, `algorithm_design`, `data_analysis`, `design_thinking`, `financial_modeling`, `policy_analysis`, `cross_cultural_communication`, `stakeholder_management`, `research_methodology`, `product_development`, `user_research`, `entrepreneurial_execution`, `organizational_leadership`, `scientific_writing`, `computational_modeling`.

**Student mirror:** Overlap between this list and `student.motivations.values` + `student.motivations.career_goals` + `student.secondary_interests`. Each matched competency contributes a weighted aspiration score.

**Matching:** Precision (matched competencies / student's desired competencies) × recall (matched / program's competencies). F1-style score to balance both.

---

#### 3.2 Career Outcomes Quality
**Type:** Aspiration
**Format:** Structured object

```
career_outcomes: {
  employment_rate_pct:          0–100
  median_starting_salary_usd:   float
  time_to_employment_months:    int
  top_employer_sectors:         list[string]
  graduate_school_rate_pct:     0–100
  alumni_network_strength:      LOCAL | NATIONAL | INTERNATIONAL | GLOBAL
}
```

This is a consolidation of the graduate outcomes fields from the metadata schema design into a single DNA family member. Placing it inside the DNA makes it part of the experiential profile rather than a logistical fact.

**Student mirror:** `student.motivations.career_goals` crossed against `top_employer_sectors`. `student.future_vision.phd_planned` crossed against `graduate_school_rate_pct`. Students who listed salary as a value receive weight on `median_starting_salary_usd`.

---

#### 3.3 Entrepreneurship Culture
**Type:** Aspiration
**Format:** Scalar 0–100

Whether the program actively builds entrepreneurial mindset, provides startup infrastructure, runs venture competitions, connects students with investors, and produces a disproportionate number of founders.

**Student mirror:** `enterprising` × 0.45 + `openness` × 0.20 + (`"startup"` or `"entrepreneurship"` in `secondary_interests` ? 25 : 0) + (`"startup"` in `career_goals` ? 10 : 0)

**Matching:** Aspiration — only penalizes when the student explicitly signals entrepreneurial goals but the program score is low. A student who did not signal this goal is not penalized by low entrepreneurship culture.

---

#### 3.4 Leadership Development
**Type:** Aspiration
**Format:** Scalar 0–100

Whether the program explicitly develops leadership — through role-based team leadership in projects, student government integration, management courses, mentorship structures, or named leadership programs.

**Student mirror:** `enterprising` × 0.35 + `social` × 0.25 + `extraversion` × 0.20 + (`"leadership"` in `motivations.values` ? 20 : 0)

**Matching:** Aspiration. Students who explicitly list "leadership" in their values receive high weight on this dimension.

---

#### 3.5 Innovation Exposure
**Type:** Aspiration
**Format:** Scalar 0–100

Whether the program exposes students to emerging technologies, novel methodologies, frontier research, hackathons, innovation labs, or design sprints — as opposed to established practice and proven methods.

This is distinct from `research_intensity`. A design school can have high `innovation_exposure` with low `research_intensity`. An applied engineering program can integrate industry innovation without formal research output.

**Student mirror:** `openness` × 0.40 + `artistic` × 0.20 + `investigative` × 0.20 + (`"innovation"` or `"technology"` in `secondary_interests` ? 20 : 0)

---

#### 3.6 Industry Collaboration
**Type:** Aspiration
**Format:** Scalar 0–100 + structured details

```
industry_collaboration: {
  intensity_score:       0–100
  type:                  NONE | GUEST_LECTURES | PROJECT_PARTNERS | MANDATORY_COOP | INTEGRATED
  mandatory_internship:  boolean
  internship_months:     int
  named_partners:        list[string]
}
```

**Student mirror:** `enterprising` × 0.35 + `conventional` × 0.20 + (`"career_readiness"` or `"practical_experience"` in `motivations.values` ? 35 : 0) + (`"industry"` in `career_goals` ? 10 : 0)

---

#### 3.7 Internationality
**Type:** Aspiration + Preference
**Format:** Structured object

```
internationality: {
  intensity_score:           0–100
  international_student_pct: 0–100
  erasmus_partners_count:    int
  exchange_year_available:   boolean
  instruction_languages:     list[string]
  support_services:          list[string]
}
```

**Student mirror:** `cultural_empathy` × 0.25 + `open_mindedness` × 0.25 + `social_initiative` (MPQ) × 0.20 + (`student.future_vision.international_career` ? 30 : 0)

**Matching:** For students with high transition_safety concern (< 50), the `support_services` sub-field is weighted more heavily than the `intensity_score` — they need scaffolding more than they need diversity.

---

## 3. The Student Preference DNA Vector

The student's DNA preference vector is **computed automatically** from existing assessment data. No new questionnaire is required.

Each of the 15 program-side DNA dimensions has a defined computation from student profile fields. These computations are deterministic, documented, and auditable — a student can see exactly which of their assessment scores drove each preference value.

### Computation Format

Every student preference dimension follows this schema:

```
StudentDNADimension {
  value:          0–100 (computed)
  confidence:     HIGH | MEDIUM | LOW | SENTINEL
  source_fields:  list[string]  (which student fields contributed)
  formula_version: string
}
```

`confidence` is:
- `HIGH` — all contributing source fields were filled from completed assessment batteries
- `MEDIUM` — some source fields used (partial battery completion)
- `LOW` — primary source field is missing; fallback to correlated fields used
- `SENTINEL` — all contributing fields are at default 50.0 (no assessment taken); preference is undefined and dimension is excluded from matching

The `SENTINEL` case is critical: if a student has not taken an assessment battery, the derived dimensions that depended on it are excluded from the DNA match entirely rather than contributing neutral-50 noise to the score.

### Full Computation Table

| DNA Dimension | Primary Formula | Confidence Condition |
|---|---|---|
| Analytical Intensity | `quantitative_reasoning × 0.40 + investigative × 0.25 + conventional × 0.15 + math_grade × 0.20` | HIGH if UCAF taken and math grade present |
| Creativity Intensity | `artistic × 0.45 + openness × 0.30 + creativity_signal × 0.25` | HIGH if RIASEC + OFFPP taken |
| Research Intensity | `investigative × 0.40 + research_aspiration × 0.30 + conscientiousness × 0.30` | HIGH if RIASEC + OFFPP + motivations filled |
| Writing Intensity | `verbal_logic × 0.40 + cefr_rank/6 × 40 + writing_signal × 0.20` | HIGH if UCAF + language profile present |
| Presentation Intensity | `extraversion × 0.35 + social × 0.25 + social_initiative × 0.25 + speaking_signal × 0.15` | HIGH if RIASEC + OFFPP + MPQ taken |
| Social Interaction | `social × 0.35 + extraversion × 0.35 + social_initiative × 0.30` | HIGH if RIASEC + OFFPP + MPQ taken |
| Independent Learning | `conscientiousness × 0.50 + openness × 0.25 + rigor_tolerance × 0.25` | HIGH if OFFPP + profile filled |
| Teaching Style Pref. | Derived from extraversion + openness + social (see §4.1) | HIGH if RIASEC + OFFPP taken |
| Assessment Style Pref. | Derived from emotional_stability + conscientiousness (see §4.2) | HIGH if OFFPP taken |
| Learning Environment | collaboration: `social+extraversion+agreeableness/3`; structure: `conscientiousness+(1-flexibility)/2` | HIGH if OFFPP taken |
| Entrepreneurship | `enterprising × 0.45 + openness × 0.20 + entrepreneurship_signal × 0.35` | HIGH if RIASEC + motivations filled |
| Leadership Development | `enterprising × 0.35 + social × 0.25 + extraversion × 0.20 + leadership_signal × 0.20` | HIGH if RIASEC + OFFPP + motivations filled |
| Innovation Exposure | `openness × 0.40 + artistic × 0.20 + investigative × 0.20 + innovation_signal × 0.20` | HIGH if RIASEC + OFFPP taken |
| Industry Collaboration | `enterprising × 0.35 + conventional × 0.20 + career_readiness_signal × 0.45` | HIGH if RIASEC + motivations filled |
| Internationality | `cultural_empathy × 0.25 + open_mindedness × 0.25 + social_initiative × 0.20 + intl_vision × 0.30` | HIGH if MPQ + future_vision filled |

Where:
- `creativity_signal` = 20 if `"design"` or `"art"` in `secondary_interests`, else 0
- `research_aspiration` = 30 if `"research"` in `career_goals`, else 12; plus 20 if `future_vision.phd_planned`, else 0
- `rigor_tolerance` = 80 if `academic_rigor_tolerance == "HIGH"`, 50 if MEDIUM, 20 if LOW
- `entrepreneurship_signal` = 25 if `"startup"` in `secondary_interests`, plus 10 if `"startup"` in `career_goals`
- `leadership_signal` = 20 if `"leadership"` in `motivations.values`, else 0
- `innovation_signal` = 20 if `"innovation"` or `"technology"` in `secondary_interests`, else 0
- `career_readiness_signal` = 35 if `"career_readiness"` or `"practical_experience"` in `motivations.values`, else 12
- `intl_vision` = 30 if `future_vision.international_career`, else 10

---

### 4.1 Teaching Style Preference Inference

The student's inferred teaching style preference distribution is computed from personality and interest scores. The result is a percentage mix across styles, mirroring the program's `teaching_style` object.

```
inferred_preference = {
  lecture_pct:       (50 − openness × 0.3 − artistic × 0.2) clamped 10–80
  project_pct:       (openness × 0.3 + artistic × 0.2 + social × 0.15) clamped 10–80
  seminar_pct:       (social × 0.3 + extraversion × 0.2) clamped 5–50
  self_directed_pct: (conscientiousness × 0.3 + openness × 0.2) clamped 5–40
}
— normalized so components sum to 100
```

---

### 4.2 Assessment Style Preference Inference

```
inferred_preference = {
  exam_tolerance:         emotional_stability × 0.50 + conscientiousness × 0.30 + flexibility × 0.20
  continuous_preference:  openness × 0.40 + conscientiousness × 0.30 + (1 − anxiety_proxy) × 0.30
  portfolio_preference:   artistic × 0.40 + openness × 0.35 + conscientiousness × 0.25
}
— where anxiety_proxy = (100 − emotional_stability) × 0.5 + (100 − emotional_stability_mpq) × 0.5
```

---

## 4. DNA Score Computation

### 4.1 Dimension Compatibility Function

For each dimension `k`, the compatibility between student preference `p_k` and program DNA `d_k` is computed differently by match type.

**Preference dimensions** — symmetric distance, mutual penalty:
```
compat(k) = 1 − |p_k − d_k| / 100
```
A student who prefers 30 in social interaction matching a program with 80 scores `1 − 50/100 = 0.50`. The penalty is symmetric: overshot preference is as bad as undershot.

**Demand↔Capability dimensions** — asymmetric distance, penalizes only deficit:
```
gap = d_k − p_k
if gap > 0:   compat(k) = 1 − (gap / 100)^0.8    # capability below demand → academic risk
if gap ≤ 0:   compat(k) = 1.0 − max(0, −gap/200)  # slight bonus for surplus, diminishing above +50
```
The `0.8` exponent makes the penalty sub-linear — a small gap is not catastrophic.

**Aspiration dimensions** — one-directional: penalizes when student wants it and program lacks it; does not penalize the reverse:
```
if p_k > 50:   compat(k) = 1 − max(0, (p_k − d_k)) / 100    # student wants X, program lacks X
if p_k ≤ 50:   compat(k) = 1.0                                # student doesn't signal this goal → neutral
```

### 4.2 Dimension Weight Personalization

Weights are not global fixed constants. They are personalized per student based on three signals:

**Signal 1 — Explicit priority** (from `student.motivations.values`):
If the student listed "research" as a value, `research_intensity` weight is multiplied by 1.5.
If they listed "career readiness", `industry_collaboration` weight is multiplied by 1.5.

**Signal 2 — Program type relevance** (from `prog.program_type`):
Engineering programs: `analytical_intensity` weight × 1.3, `social_interaction` weight × 0.8.
Arts programs: `creativity_intensity` weight × 1.4, `research_intensity` weight × 0.7.

**Signal 3 — SENTINEL suppression**:
Any dimension with `confidence: SENTINEL` has its weight set to 0 and is excluded from the denominator.

After applying these signals, weights are re-normalized so they sum to 1.0.

### 4.3 DNA Compatibility Score

```
DNA_score = Σ(w_k × compat_k) / Σ(w_k)   for all k where confidence ≠ SENTINEL

— scaled to 0–100
```

### 4.4 DNA Match Quality Flag

Beyond the scalar score, a quality flag is computed:

- `STRONG` — DNA_score ≥ 75 with ≥ 8 non-SENTINEL dimensions
- `GOOD` — DNA_score ≥ 60 with ≥ 6 non-SENTINEL dimensions
- `PARTIAL` — fewer than 6 non-SENTINEL dimensions (assessment data incomplete — score is indicative only)
- `CONFLICT` — DNA_score < 50 but final M score is high due to logistical factors (financial, country) — surfaces a specific narrative warning

The `CONFLICT` flag is important: it catches cases where a student is a strong logistical match (free tuition, right country, right visa) but an experiential mismatch. Without the DNA layer, these programs rank high and receive confident recommendations. The conflict flag triggers a specific narrative: "This program scores well on cost and access, but its educational environment differs significantly from your profile."

---

## 5. Integration into the Matching Engine

### 5.1 Engine Architecture Change

DNA becomes a new term `S_DNA` in the composite formula. It runs in parallel with the existing 5 stages, not inside any of them.

**Proposed weight redistribution:**

| Stage | Current Weight | Proposed Weight | Rationale |
|---|---|---|---|
| S_DNA (new) | — | 0.18 | New educational environment fit |
| S1 Career Match | 0.25 | 0.18 | DNA absorbs the personality sub-component |
| S2 Syllabus | 0.00 | 0.06 | Re-enabled; uses DNA intensity fields |
| S3 University | 0.42 | 0.38 | Slight reduction — DNA absorbs cultural_fit |
| S4 City | 0.13 | 0.11 | Minor reduction |
| S5 Country | 0.20 | 0.09 | Slight reduction |

**Composite:**
```
M = 0.18×S_DNA + 0.18×S1 + 0.06×S2 + 0.38×S3 + 0.11×S4 + 0.09×S5
```

The S3 cultural_fit sub-component is partially replaced by the DNA's `internationality` and `learning_environment` dimensions. The S1 personality sub-component is replaced by the DNA's inferred preference vector. Stage 2 becomes viable for the first time because DNA provides the intensity dimensions it was designed to use.

### 5.2 Interaction with Stage 3 Cultural Fit

The current S3 cultural_fit sub-component:
```python
cultural_fit = (
    cultural_empathy + social_initiative + open_mindedness
    + emotional_stability_mpq + transition_safety
) / 5.0
```

This uses MPQ-40 scores as a proxy for cultural fit. With DNA, this is replaced by the `Internationality` DNA dimension match, which incorporates the same MPQ signals but also crosses them against the program's actual international environment data. The S3 cultural_fit sub-weight is reduced from 0.15 to 0.08, with the difference absorbed into the DNA weight.

### 5.3 Stage 2 Re-enablement

Stage 2 was disabled because `program_type → major_code` mapping produced constant outputs (55 or 80). With the DNA intensity profile, Stage 2 has real signal:

```
S2 = (analytical_match × 0.30 + creativity_match × 0.25
     + writing_match × 0.20 + independent_learning_match × 0.25)
```

Where each `_match` is the Demand↔Capability compatibility score for that dimension. This makes S2 what it was always intended to be: a direct match between the student's cognitive profile and the program's cognitive demands.

### 5.4 Hard Gate Extension

A DNA-based soft gate should be added: if the `CONFLICT` flag fires (DNA_score < 45 but M > 65), the program is not filtered — but the result is tagged `conflict: true` and the narrative is rewritten to lead with the experiential warning rather than the positive fit signals.

---

## 6. Program-Side DNA Storage

DNA is stored as a nested object within each program record.

### 6.1 Schema

```json
"opportunity_dna": {
  "schema_version": "1.0",
  "data_last_verified": "2026-01-15",
  "completeness_score": 0–100,

  "learning_character": {
    "teaching_style": {
      "primary": "PROJECT_BASED",
      "lecture_pct": 20,
      "project_pct": 60,
      "seminar_pct": 10,
      "self_directed_pct": 10
    },
    "assessment_style": {
      "primary": "CONTINUOUS",
      "final_exam_weight": 20,
      "project_weight": 70,
      "participation_weight": 10,
      "thesis_required": false,
      "oral_exam": false
    },
    "learning_environment": {
      "collaboration_intensity": 75,
      "structure_intensity": 40
    },
    "social_interaction_intensity": 68,
    "independent_learning_intensity": 45
  },

  "cognitive_profile": {
    "analytical_intensity": 85,
    "creativity_intensity": 30,
    "research_intensity": 70,
    "writing_intensity": 40,
    "presentation_intensity": 55
  },

  "development_profile": {
    "competencies_developed": [
      { "name": "systems_thinking",   "level": "EXPERT" },
      { "name": "algorithm_design",   "level": "EXPERT" },
      { "name": "data_analysis",      "level": "PROFICIENT" },
      { "name": "teamwork",           "level": "PROFICIENT" }
    ],
    "career_outcomes": {
      "employment_rate_pct": 94,
      "median_starting_salary_usd": 78000,
      "time_to_employment_months": 4,
      "top_employer_sectors": ["big_tech", "consulting", "finance"],
      "graduate_school_rate_pct": 22,
      "alumni_network_strength": "GLOBAL"
    },
    "entrepreneurship_culture": 62,
    "leadership_development": 48,
    "innovation_exposure": 74,
    "industry_collaboration": {
      "intensity_score": 58,
      "type": "PROJECT_PARTNERS",
      "mandatory_internship": false,
      "internship_months": 0,
      "named_partners": ["Siemens", "Google", "BMW"]
    },
    "internationality": {
      "intensity_score": 65,
      "international_student_pct": 38,
      "erasmus_partners_count": 120,
      "exchange_year_available": false,
      "instruction_languages": ["EN"],
      "support_services": ["buddy_program", "visa_assistance", "housing_guidance"]
    }
  },

  "inference_log": {
    "analytical_intensity":     { "source": "COMPUTED", "formula": "math_intensity×0.6 + prog_type_default×0.4" },
    "creativity_intensity":     { "source": "COMPUTED", "formula": "riasec_A_weight × 1.5, clamped" },
    "entrepreneurship_culture": { "source": "EXPLICIT", "entered_by": "data_team", "date": "2026-01-10" },
    "teaching_style":           { "source": "EXPLICIT", "entered_by": "data_team", "date": "2026-01-10" }
  }
}
```

### 6.2 Inference Sources

Each DNA dimension can be populated from one of three sources, tracked in `inference_log`:

**EXPLICIT** — entered directly by the data team from primary sources (university course catalogues, accreditation reports, alumni surveys). Highest quality. Required for: `teaching_style`, `assessment_style`, `competencies_developed`, `career_outcomes`, `named_partners`.

**COMPUTED** — auto-derived from existing metadata fields using documented formulas. Used when the source fields are already present and reliable:

| DNA Dimension | Computed From |
|---|---|
| `analytical_intensity` | `math_intensity × 0.7 + programming_intensity × 0.3` (from metadata schema) |
| `creativity_intensity` | RIASEC `primary_riasec` A-component weight × 100 |
| `research_intensity` | `research_focus_level` enum mapped to 0/30/65/90 |
| `social_interaction_intensity` | `project_based_pct × 0.6 + teaching_style.seminar_pct × 0.4` |
| `independent_learning_intensity` | 100 − `structure_intensity` if EXPLICIT, else `research_intensity × 0.5 + (100-project_based_pct) × 0.5` |
| `innovation_exposure` | `startup_ecosystem_access × 40 + research_intensity × 0.4 + industry_collab_type_score × 0.2` |
| `internationality.intensity_score` | `international_student_pct × 0.5 + erasmus_partners_count/200 × 30 + exchange_year × 20` |

**INFERRED** — derived from program type defaults when no metadata field is available. Lowest quality; triggers `PARTIAL` confidence. Used only as a last resort and flagged in the inference_log.

---

## 7. Narrative Integration

The DNA layer produces three types of output for the narrative generator:

### 7.1 Lead Justification (replaces generic RIASEC sentence when DNA has HIGH confidence)

The top-matching DNA dimension becomes the opening justification sentence. This is more specific than "your Investigative score aligns with this field" — it names the specific learning environment characteristic.

Example outputs by top dimension:
- Analytical: "This program's mathematical demand (85/100) matches your quantitative reasoning profile — your UCAF score of 78 suggests you will find the pace challenging but within reach."
- Creativity: "85% of your assessment is studio work and portfolio output — your Artistic profile (72/100) means this is where your natural strength is evaluated."
- Independent Learning: "This program is self-directed: minimal lecture time, independent research from year one. Your high conscientiousness score (81) predicts you will thrive in this structure."

### 7.2 Conflict Warning (fires when CONFLICT flag is active)

When a program scores well logistically but poorly on DNA, the narrative must lead with the warning rather than bury it:

"This program is financially accessible and geographically well-positioned. However, its educational environment (high exam pressure, lecture-only teaching, low social interaction) differs significantly from your learning profile. This mismatch does not disqualify the program, but you should evaluate whether you can adapt to this format."

### 7.3 DNA Summary Card (new UI element, passed as structured data)

The narrative generator also produces a structured DNA comparison object for display in the expanded card UI:

```json
"dna_match_summary": {
  "overall_score":  72,
  "match_quality":  "GOOD",
  "conflict_flag":  false,
  "top_alignment": [
    { "dimension": "Analytical Intensity",    "student": 78, "program": 85, "delta": -7,  "type": "demand_capability" },
    { "dimension": "Independent Learning",    "student": 72, "program": 68, "delta": +4,  "type": "preference" },
    { "dimension": "Research Intensity",      "student": 65, "program": 70, "delta": -5,  "type": "aspiration" }
  ],
  "top_gaps": [
    { "dimension": "Social Interaction",      "student": 35, "program": 75, "delta": -40, "type": "preference", "severity": "MODERATE" },
    { "dimension": "Presentation Intensity",  "student": 28, "program": 65, "delta": -37, "type": "demand_capability", "severity": "MODERATE" }
  ]
}
```

This structured object is what populates the DNA radar chart in the UI (separate specification).

---

## 8. Data Architecture Summary

### What lives where

| Component | Location | Owner |
|---|---|---|
| DNA dimension definitions + formulas | `docs/opportunity-dna-architecture.md` (this file) | Architecture |
| Per-program DNA profile (EXPLICIT fields) | `programs.json → opportunity_dna` | Data team |
| Computed DNA fields (auto-derived) | Computed at match time from metadata, not stored | Engine |
| Student preference vector | Computed at match time from student profile, not stored | Engine |
| DNA score + match summary | Returned in `ProgramMatchResult` as new fields | Engine output |
| DNA narrative sentences | Generated by `_build_rationale()` from the DNA match summary | Narrative generator |

### New fields required in `ProgramMatchResult` (schema change)

```
dna_score:             float        # 0–100 DNA compatibility score
dna_match_quality:     string       # "STRONG" | "GOOD" | "PARTIAL" | "CONFLICT"
dna_match_summary:     object       # structured top_alignment + top_gaps (see §7.3)
dna_confidence:        string       # overall confidence level across dimensions
```

---

## 9. Open Design Questions (to resolve before implementation)

**Q1: Dimension count.** 15 dimensions with personalized weights may produce unstable rankings when few dimensions have HIGH confidence. Consider a minimum of 8 HIGH-confidence dimensions to activate DNA matching; below 8, fall back to the current S1 formula.

**Q2: Preference elicitation.** The current design computes all student preferences from existing assessment data. An alternative is a short 5-question learning style instrument appended to the profile wizard. This would produce EXPLICIT student preferences for the categorical dimensions (teaching style, assessment style) rather than inferring them. The risk is survey fatigue; the benefit is much higher accuracy for the preference-type dimensions.

**Q3: Weight redistribution validation.** The proposed weight redistribution (S_DNA: 0.18, S1: 0.18, S2: 0.06, S3: 0.38, S4: 0.11, S5: 0.09) changes ranking order for some programs. This should be validated against a set of known-good matches before deployment. A shadow-scoring run (compute new weights without changing displayed scores) would reveal the magnitude of change.

**Q4: Competency vocabulary governance.** The controlled competency vocabulary must be locked before any program data is entered. Adding competencies mid-population creates inconsistency. The initial 15-item vocabulary in §3.1 is the proposed lock list.

**Q5: DNA population strategy.** With ~30 programs currently, fully explicit DNA entry for all 15 dimensions × 30 programs = 450 data points. The computed/inference approach reduces the manual entry requirement to the 8 dimensions that cannot be auto-derived. Recommended population priority: teaching_style, assessment_style, competencies_developed, career_outcomes, named_partners — in that order.

---

## 10. Implementation Phases

**Phase 1 — Schema only**
Add `opportunity_dna` object to `programs.json` with explicit fields only for programs where data is available. Run both the old and new scoring in parallel. Do not change displayed scores.

**Phase 2 — Computed dimensions**
Implement the COMPUTED inference formulas. Auto-populate computed fields for all programs that have the required source metadata. Begin validating computed vs. explicit values where both exist.

**Phase 3 — Student preference vector**
Implement `compute_student_dna_preference()`. Validate the inferred preferences against student-reported preferences (where available) using the shadow-scoring dataset.

**Phase 4 — Engine integration**
Add S_DNA to the composite formula with weight 0.01 initially. Gradually increase as population coverage and validation improve. The existing S1–S5 weights do not change until S_DNA weight reaches at least 0.10.

**Phase 5 — Narrative and UI**
Wire `dna_match_summary` into `_build_rationale()` for the conflict warning and lead justification. Build the DNA radar chart UI component using the structured match summary object.
