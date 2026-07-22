# University Metadata Schema Design
**KDDE Platform — Program Metadata Audit & Enrichment Specification**

---

## Part 1: Current Schema Audit

### Complete field inventory

| Field | Type | Used in engine | Problem |
|---|---|---|---|
| `id` | string | No | Identity only |
| `university` | string | Narrative | Fine |
| `program` | string | Narrative | Fine |
| `country` | string | S3, S5 | Fine |
| `city` | string | S4 | Fine |
| `language` | string | S3, S5 | Fine |
| `min_language_cefr` | string | S3 | Fine |
| `required_curriculum` | list | Hard gate | Fine |
| `accepts_studienkolleg` | bool | Hard gate | Fine |
| `base_tuition_international` | float | S3, S4 | Correct but annual only — no duration |
| `base_tuition_domestic` | float | S3 | Fine |
| `scholarships` | list | Pre-compute | Missing eligibility checks — shown to everyone regardless of qualifications |
| `primary_riasec` | string | S1 | Only 3-code string, no field-level weights |
| `program_type` | string | S1, S2 | 12 types, too coarse — "Computer Science" covers MIT and Harrisburg |
| `ranking_tier` | string | S3 | Hides field-level prestige. TOP_200 globally ≠ TOP_200 in acoustics |
| `quality_score` | float | S3 | Single opaque number — admission quality, teaching quality, and employer recognition collapsed together |
| `high_workload` | bool | S2 | Binary is insufficient. Cannot distinguish 6-exam semesters from studio-heavy architecture |
| `is_research_university` | bool | Hard gate (CA) | Institution-level, not program-level. TUM is research; TUM Architecture Studio is also TUM but operates differently |
| `career_tags` | list | S1 | Flat tag list — no weight or primacy. Mixes content tags with meta-flags like `portfolio_required` and `dual_diploma` |
| `industry_demand_score` | float | S1 | Sector demand, not this program's graduate success rate |
| `city_climate_score` | float | S4 | Fine |
| `city_safety_score` | float | S4 | Fine |
| `city_transit_score` | float | S4 | Fine |
| `city_urban` | bool | S3, S4 | Fine |
| `city_warm_climate` | bool | S3, S4 | Fine |
| `city_small` | bool | S3, S4 | Fine |
| `is_dual_degree` | bool | Narrative, pathway | Fine |
| `esports_active` | bool | Scholarship | Fine |
| `dual_career_support` | bool | Narrative | Undefined — not used in any scoring |

### Critical gaps identified

**1. No pedagogy data.**
The engine cannot distinguish a problem-based learning program (Aalborg University model) from a pure lecture-and-exam program (TUM model). Students who prefer hands-on work are matched identically to both.

**2. No cognitive intensity dimensions.**
All CS programs look the same to the skills component. TUM CS requires calculus, linear algebra, and probability theory. Harrisburg CS Game Simulation does not. A student with Math grade 60 gets the same admission probability for both.

**3. No graduate outcomes.**
`industry_demand_score` measures sector demand globally, not what happens to this program's graduates specifically. A high-demand field (cybersecurity) does not guarantee that a specific regional program produces employed graduates.

**4. No admission calibration.**
The engine uses a global GPA tier table that is program-agnostic. The actual stated minimum GPA, typical accepted GPA, and acceptance rate for each program are absent. Two TOP_100 programs with 8% and 60% acceptance rates receive identical admission probability scores for the same student.

**5. `portfolio_required` is a tag, not a field.**
It is detected via `"portfolio_required" in career_tags`. This is a hard admission gate — it belongs as a typed boolean with structured details, not hidden in a free-text list.

**6. No international exposure data.**
The platform serves Turkish students relocating abroad. There is no data on international student percentage, Erasmus partnerships, buddy programs, housing guarantees, or Turkish student associations at any university.

**7. No application timeline data.**
The next-step narrative cannot generate urgency without application deadlines. "Apply soon" is generic. "This program's application closes in 4 months" is actionable.

**8. No cost over program lifetime.**
Financial fit compares annual cost to annual budget. A 3-year Dutch bachelor and a 4-year US bachelor at the same annual tuition have very different total investments. Duration is never stored.

**9. Scholarship eligibility is never checked.**
A TEV-DAAD scholarship requiring GPA ≥ 3.0 is shown identically in the rationale for a student with GPA 2.4 and a student with GPA 3.7. No eligibility filtering exists.

**10. No campus or social environment data.**
Student body size, faculty ratio, campus culture, and social environment are entirely absent. Two programs can be indistinguishable on every current dimension while having fundamentally different student life.

---

## Part 2: New Metadata Schema

Fields are organized by category. Each entry covers: definition, why it matters, which matching stage uses it, and how it improves recommendations.

---

### A. Pedagogy and Learning Style

#### `teaching_style`
**Type:** enum — `LECTURE` | `PROJECT_BASED` | `SEMINAR` | `STUDIO` | `HYBRID`

**Why it matters:** A student who scores high on Openness (OFFPP) and Artistic (RIASEC) and prefers hands-on output will perform and thrive very differently in a lecture-exam cycle versus a studio critique environment. This is one of the strongest predictors of student satisfaction, yet completely absent from the current schema.

**Matching stage:** Stage 1 (skills and personality sub-components). Cross-referenced against a new student preference field `learning_style_preference` ("LECTURE" | "PROJECT_BASED" | "SEMINAR" | "MIXED") collected during profiling.

**Recommendation improvement:** Enables a specific narrative: "This is a project-based program — you spend 70% of your time building, not memorizing. Your RIASEC profile and self-reported learning preference align with this structure."

---

#### `project_based_pct`
**Type:** integer 0–100 (percentage of curriculum that is project/studio-based rather than exam-based)

**Why it matters:** The granular companion to `teaching_style`. The difference between 20% project-based and 80% project-based is enormous in terms of student experience, portfolio-building opportunity, and assessment style.

**Matching stage:** Stage 1 (skills — complements academic_rigor_tolerance). A student with `academic_rigor_tolerance: LOW` may actually thrive in a 90% project-based curriculum even though the raw workload is high, because exams are not the stressor. This nuance is invisible under the current binary `high_workload` field.

**Recommendation improvement:** Breaks the false assumption that high workload always penalizes LOW rigor students. "Despite high workload, 85% of your assessment is project-based — this aligns with your self-reported preference for practical work over examination."

---

#### `research_focus_level`
**Type:** enum — `APPLIED` | `BALANCED` | `RESEARCH_INTENSIVE` | `DOCTORAL_TRACK`

**Why it matters:** `is_research_university` is an institution-level boolean. It says nothing about the specific program. TUM is a research university — but TUM's Computer Science MSc program and TUM's Executive MBA have very different research demands. A student motivated by investigation and discovery (high Investigative RIASEC, "research" in career_goals) should be matched to `RESEARCH_INTENSIVE` programs. A student wanting practical skills should be matched to `APPLIED` programs.

**Matching stage:** Stage 1 (interest sub-component). Investigative-dominant students get a proportional boost from `RESEARCH_INTENSIVE`. `DOCTORAL_TRACK` programs get an additional flag for students who marked PhD as a future_vision goal.

**Recommendation improvement:** "Your Investigative score (78/100) is the highest in your RIASEC profile. This RESEARCH_INTENSIVE program publishes 12 student papers annually and has active faculty labs — it matches your stated goal of academic research."

---

#### `industry_collaboration_level`
**Type:** enum — `NONE` | `OCCASIONAL` | `STRUCTURED` | `INTEGRATED`

**Definition:** `NONE` = purely academic; `OCCASIONAL` = guest lectures; `STRUCTURED` = semester projects with company partners; `INTEGRATED` = co-ops, mandatory internships, or employer co-designed curriculum.

**Why it matters:** Enterprising and Conventional RIASEC types, and students who list "practical experience" or "career readiness" in their values, gain significantly more from `INTEGRATED` programs. The current engine has no way to distinguish Harrisburg University's employer-embedded curriculum from TUM's traditionally academic structure.

**Matching stage:** Stage 1 (motivation sub-component). `industry_collaboration_level` is cross-referenced against `student.motivations.values` for career-readiness signals.

**Recommendation improvement:** "You listed 'career readiness' as a top value. This INTEGRATED program runs a mandatory 6-month co-op in your second year — 89% of graduates receive job offers before finishing their degree."

---

### B. Academic Intensity Dimensions

These five dimensions break the current opaque `high_workload` boolean into specific cognitive demands. Each is scored 0–100.

#### `math_intensity`
**Type:** integer 0–100

**Why it matters:** TUM Computer Science requires four mathematics courses in the first year (Analysis I/II, Linear Algebra, Discrete Math). Harrisburg Computer Game Science requires college-level algebra. Both are currently `program_type: Computer Science` with `high_workload: true`. A student with Math grade 62 should receive very different scores for these two programs.

**Matching stage:** Stage 1 (skills sub-component). The formula gains a new term: `if math_intensity > 70 and subject_grades["Math"] < 75: skills_penalty = (math_intensity - 70) * 0.3`. Generates a targeted remediation when the gap is large.

**Recommendation improvement:** Transforms "this program has high workload" into "this program's mathematics demand (85/100) exceeds your current Math grade (62). Specific preparation: calculus and linear algebra before enrollment."

---

#### `writing_intensity`
**Type:** integer 0–100

**Why it matters:** Architecture thesis programs, political science programs, and humanities require extensive academic writing. A student with B2 English proficiency matched to a writing_intensity: 85 program will struggle with weekly essay submissions even if their overall language level clears the admission gate.

**Matching stage:** Stage 1 (skills), Stage 3 (admission remediation). `if writing_intensity > 65 and student_language_cefr < "C1": remediation.append("This program's written assessment load requires academic writing beyond B2 level.")`.

**Recommendation improvement:** "This program's writing demand is high (78/100) — essays, dissertations, and case analyses constitute 60% of your grade. Your language proficiency (B2) clears the admission minimum, but strengthening academic writing before enrollment is recommended."

---

#### `programming_intensity`
**Type:** integer 0–100

**Why it matters:** Data Science programs range from statistical modeling with minimal code (programming_intensity: 30) to deep learning engineering with daily Python/C++ (programming_intensity: 90). Students who have not previously coded — detectable via `subject_grades["Computer Science"]` absent — should not be matched to high programming_intensity programs without a remediation flag.

**Matching stage:** Stage 1 (skills sub-component), Stage 2 (major syllabus — this field is precisely what S2 needs to become useful again, specifically for Computer Science and Engineering program types). A student with no `subject_grades["Computer Science"]` entry and no secondary_interest in "programming" matched to `programming_intensity: 85` generates a remediation.

**Recommendation improvement:** Powers the re-enablement of Stage 2 for CS/Engineering. Enables the narrative: "This program starts with advanced algorithms in week one. Students without prior coding experience typically require a 3-month bootcamp before the first semester."

---

#### `creativity_intensity`
**Type:** integer 0–100

**Why it matters:** Architecture, design, and fine arts programs require sustained creative output — portfolio projects, studio crits, ideation workshops. A student with a low Artistic RIASEC score matched to a creativity_intensity: 90 program will find the core work fundamentally misaligned with their natural orientation, regardless of GPA.

**Matching stage:** Stage 1 (interest sub-component). Artistic-dominant students receive a proportional interest bonus from high `creativity_intensity` programs. Conversely, Investigative-dominant students with low Artistic scores receive a mild penalty from very high creativity_intensity, generating a nuanced narrative rather than a hard block.

**Recommendation improvement:** "Your RIASEC Artistic score (82/100) aligns with this program's high creativity demand (88/100). Expect weekly studio critiques, iterative design projects, and public presentations of your work."

---

#### `presentation_intensity`
**Type:** integer 0–100

**Why it matters:** Business schools with case competitions, design studios with jury critiques, and public policy programs with debate formats all require high verbal confidence in front of audiences. Students with low OFFPP extraversion and low MPQ social initiative will be systemically disadvantaged in these environments — not blocked from admission, but likely to underperform and experience high stress.

**Matching stage:** Stage 1 (personality sub-component). The formula gains: `if presentation_intensity > 65 and student.extraversion < 35 and student.social_initiative < 35: personality_penalty = (presentation_intensity - 65) * 0.2`. This is a soft signal, not a hard block — it generates a preparation note, not a rejection.

**Recommendation improvement:** "This program's case presentation model (72/100 intensity) involves weekly team presentations and a final jury. Your profile suggests you may find this high-stakes format demanding — debate club or public speaking practice before enrollment would help."

---

### C. Admission Criteria

#### `min_gpa_required`
**Type:** float 0–4.0

**Why it matters:** The engine currently applies a single global GPA tier table to all programs. TUM Computer Science's de-facto minimum is approximately 3.5 equivalent. Harrisburg University's stated minimum is 2.5. These two programs currently receive identical admission probability scores for the same student GPA. This is the most significant accuracy failure in Stage 3.

**Matching stage:** Stage 3 (admission_probability). The `adm_base` calculation becomes program-specific: `if gpa < min_gpa_required: adm_base = 10.0; remediation.append("This program's stated minimum GPA is X.")`. The global tier table becomes a fallback when `min_gpa_required` is absent.

**Recommendation improvement:** Eliminates the most common false-positive recommendation: high-GPA programs shown to students who clearly don't meet the threshold.

---

#### `typical_accepted_gpa`
**Type:** float 0–4.0

**Why it matters:** Even when a student clears `min_gpa_required`, competitive positioning depends on the typical accepted applicant's GPA. A student with 3.2 GPA applying to a program where the typical accepted GPA is 3.8 has low real-world odds even if they clear the stated floor. This data powers the DREAM / SAFE / BEST categorization with real evidence instead of score-based proxies.

**Matching stage:** Stage 3 (admission_probability calibration). `stretch_factor = gpa / typical_accepted_gpa`. When `stretch_factor < 0.90`, the program is a stretch; when `> 1.05`, it is a safety. This directly feeds the category logic.

**Recommendation improvement:** The Dream / Safe / Best categorization becomes evidence-based. "Your GPA (3.3) is 0.4 points below the typical accepted GPA for this program (3.7) — this is a stretch application that benefits from a strong personal statement."

---

#### `acceptance_rate_pct`
**Type:** float 0–100

**Why it matters:** A TOP_50 program with 8% acceptance rate and a TOP_100 program with 65% acceptance rate are completely different propositions for the same student. Currently both receive similar admission probability scores for the same GPA. Acceptance rate is a direct multiplier on real-world odds.

**Matching stage:** Stage 3 (admission_probability). Applied as a calibration factor: highly selective programs receive a downward adjustment to admission_probability proportional to acceptance rate, independent of GPA. This is how the student's realistic odds are represented.

**Recommendation improvement:** "This program's acceptance rate is 11%. Even with your strong GPA (3.6), the competition pool is global and highly selective. This belongs in your aspirational tier — apply, but build a safety alongside it."

---

#### `requires_portfolio` (promoted from `career_tags`)
**Type:** boolean

**Current problem:** `"portfolio_required"` is embedded in `career_tags` and detected via string search. This is a meta-flag masquerading as a content tag.

**Why it matters:** Portfolio is a hard admission gate. A student who has not begun portfolio preparation 6–12 months before the deadline cannot apply. The earlier this is surfaced, the more actionable the recommendation.

**Matching stage:** Stage 3 (admission_probability). If `requires_portfolio: true` and the student has no `talent.portfolio_url` in their profile: `adm_base -= 20; remediation.append("Portfolio required. Begin assembling your work now — most programs expect 10–15 pieces.")`. The `-20` is recoverable: the student can fix this.

**Recommendation improvement:** Replaces a silent tag with a prominent, timed remediation step.

---

#### `portfolio_details`
**Type:** object — `{ format: "PDF" | "ONLINE" | "PHYSICAL", min_pieces: int, prompt: string }`

**Why it matters:** A portfolio requirement is not generic. TU Berlin Architecture asks for a specific creative statement. Politecnico di Milano Music Engineering asks for acoustic experiment documentation. This field tells the student exactly what to build.

**Matching stage:** Feeds the next-step narrative generator with a concrete, program-specific action.

**Recommendation improvement:** "Portfolio required: 10–15 pieces in PDF format. TU Berlin specifically asks for a creative concept drawing and one self-initiated project. Begin 8 months before your target application date."

---

#### `requires_entrance_exam`
**Type:** boolean

#### `entrance_exam_details`
**Type:** object — `{ exam_name: string, format: string, registration_deadline_month: int, preparation_months: int }`

**Why it matters:** Medicine, Law (in Germany), Architecture studios, some grandes écoles, and competitive design programs require entrance examinations beyond credentials. A student not warned about this will miss the program entirely. Currently absent from all program records.

**Matching stage:** Stage 3 (admission_probability gate). `if requires_entrance_exam: remediation.append(f"Entrance exam: {exam_name}. Registration typically closes {N} months before enrollment.")`.

**Recommendation improvement:** "This program requires the TU Berlin Architecture entrance exam (Eignungstest). The exam tests spatial reasoning and freehand drawing. Registration opens in February. You have 6 months to prepare."

---

#### `standardized_test_requirements`
**Type:** list of objects — `[{ test: "SAT" | "GRE" | "GMAT" | "LSAT" | "TestDaF", min_score: int }]`

**Why it matters:** The student profile has a `standardized_tests` field (`{"SAT": 1400}`), but no program-side requirements exist to match against. The engine cannot detect that a student hasn't taken a required SAT, or that their GMAT score falls below the MBA program's floor.

**Matching stage:** Stage 3 (admission_probability). Cross-reference student's `standardized_tests` against program requirements. Missing test → remediation. Score below minimum → admission_probability penalty.

**Recommendation improvement:** "This program requires a GMAT score of 600+. You haven't indicated a GMAT result in your profile — this application cannot proceed without it. GMAT preparation typically takes 3–6 months."

---

### D. Graduate Outcomes

#### `graduate_employment_rate_pct`
**Type:** float 0–100 (percentage of graduates employed or in further education within 6 months)

**Why it matters:** `industry_demand_score` reflects global sector demand. It says nothing about whether this specific program produces employed graduates. Two programs in the same field at the same ranking tier can have 95% and 55% employment rates. This is the most direct measure of program return-on-investment.

**Matching stage:** Stage 3 (program_quality sub-component). Replaces or supplements `quality_score` with a factual outcome metric. Programs with high employment rate receive a quality bonus; low employment rate generates a narrative note.

**Recommendation improvement:** Separates sector demand from program execution. "This cybersecurity program (REGIONAL tier) places 94% of graduates within 3 months — outperforming some TOP_200 programs in the same field."

---

#### `median_starting_salary_usd`
**Type:** float

**Why it matters:** Combined with `total_annual_cost_usd` and `program_duration_years`, this enables a payback period calculation. A student taking on $120K of total education cost at a $45K starting salary has a very different financial trajectory than one achieving $95K. This metric directly serves the financial fit decision.

**Matching stage:** Stage 3 (financial_fit extension). A new optional sub-score: `salary_roi = median_starting_salary_usd / total_program_cost`. High ROI programs receive a financial_fit bonus; low ROI generates a cautionary narrative note.

**Recommendation improvement:** "Median starting salary for this program's graduates: $87,000. At your projected total program cost of $140,000, estimated payback period is 1.6 years. Among the programs in this list, this ranks 2nd in ROI."

---

#### `time_to_employment_months`
**Type:** integer

**Why it matters:** A high median salary that takes 18 months to secure is meaningfully different from the same salary achieved in 2 months. Combined with post-study work visa allowances, this creates a complete employment trajectory picture.

**Matching stage:** Stage 5 extension (post-study work scoring). `if post_study_work_months < time_to_employment_months: flag as mismatch — student may not have legal work status long enough to land a job`. This is currently invisible.

**Recommendation improvement:** "Germany's 18-month job-search visa aligns with this program's typical 6-month time to employment — you have comfortable margin to find a position before your visa period ends."

---

#### `top_employer_sectors`
**Type:** list of strings — e.g., `["automotive", "consulting", "banking", "big_tech", "public_sector"]`

**Why it matters:** Career goal matching currently operates on abstract tags. If a student lists "automotive" in career_goals and a program has BMW and Siemens as active recruiters in the automotive sector, that's a highly specific, traceable match that the current engine cannot make.

**Matching stage:** Stage 1 (motivation sub-component). Cross-reference `student.motivations.career_goals` against `top_employer_sectors`. Overlap generates a proportional interest boost and a specific narrative sentence.

**Recommendation improvement:** "You listed automotive as a career sector. This program's top employer sectors include automotive — RWTH Aachen graduates enter BMW, Daimler, and Siemens at above-average rates."

---

#### `alumni_network_strength`
**Type:** enum — `LOCAL` | `NATIONAL` | `INTERNATIONAL` | `GLOBAL`

**Why it matters:** For a Turkish student relocating abroad, the alumni network is the primary career launch platform. They have no existing local network. An INTERNATIONAL or GLOBAL alumni network in the target country provides the peer access that domestic graduates take for granted. A LOCAL network serves graduates who intend to stay in that city — less useful for someone building an international career.

**Matching stage:** Stage 3 (program_quality contribution). Students who list "international career" or "global exposure" in future_vision receive a quality bonus from INTERNATIONAL/GLOBAL network programs.

**Recommendation improvement:** "TUM has an active global alumni network including 3,200+ members in Turkey — one of the highest concentrations of Turkish alumni at any German university. This network is your first career contact in Germany."

---

### E. International Exposure

#### `international_student_pct`
**Type:** float 0–100

**Why it matters:** A high international student percentage means a more English-functional social environment (even in non-English programs), a culturally diverse peer cohort, and institutional competence in handling international student needs. For a student moving abroad for the first time, these factors directly affect adjustment success.

**Matching stage:** Stage 3 (cultural_fit sub-component). Currently cultural_fit is driven entirely by the student's MPQ-40 scores. This is one-sided — the program also has a cultural environment. `cultural_fit` gains a program-side input: `international_pct_bonus = (international_student_pct - 10) * 0.3` for students with high cultural_empathy scores.

**Recommendation improvement:** "48% of this program's students are international — one of the highest on this list. This environment reduces the initial isolation effect and accelerates your integration into a global peer network."

---

#### `erasmus_partnerships_count`
**Type:** integer (number of active Erasmus+ partner universities, 0 if not applicable)

**Why it matters:** Erasmus participation enables a semester or year at a partner institution in another country at no additional tuition. For students who listed "international exposure" or "travel" in lifestyle or values, this is a concrete mobility opportunity. Currently absent from all program records.

**Matching stage:** Stage 3 (lifestyle_fit). Students with `lifestyle.values` containing "international" or "travel" receive a bonus from programs with `erasmus_partnerships_count > 20`.

**Recommendation improvement:** "This program has 140 Erasmus partner universities across 30 countries. You can spend your third year at a partner institution in Scandinavia, Spain, or the Netherlands without paying additional tuition."

---

#### `exchange_year_available`
**Type:** boolean

**Why it matters:** Structural exchange years (built into the curriculum, not elective) differ from Erasmus in a critical way: they are guaranteed, planned, and supported by the program rather than competitive. For students who listed structured international experience as a goal, this is a stronger signal.

**Matching stage:** Stage 3 (lifestyle_fit).

**Recommendation improvement:** "Year 3 is a structured exchange year at one of 8 partner institutions. This is not optional or competitive — it is built into your degree."

---

#### `intl_student_support_services`
**Type:** list of strings — drawn from: `buddy_program`, `visa_assistance`, `housing_guarantee`, `language_prep_course`, `mental_health_support`, `airport_pickup`, `pre_arrival_orientation`, `turkish_student_association`

**Why it matters:** A student relocating internationally for the first time faces administrative, logistical, and psychological challenges that domestic students do not. The presence or absence of structured support services directly affects transition success. Students with low MPQ transition_safety scores (< 50) are particularly at risk and should be matched to programs with strong support infrastructure.

**Matching stage:** Stage 3 (cultural_fit) and Stage 5 (country_match, for countries with complex bureaucracy). `if student.transition_safety < 50 and len(intl_student_support_services) < 3: cultural_fit_penalty = (50 - transition_safety) * 0.2`.

**Recommendation improvement:** "Your transition safety score suggests you may find the first months of relocation demanding. This university offers airport pickup, a 2-week pre-arrival orientation, dedicated visa guidance, and a Turkish student association with 200+ members."

---

### F. Campus and Social Environment

#### `student_body_size`
**Type:** integer (approximate total enrollment)

**Why it matters:** A student who marked `lifestyle.prefers_small_city: true` likely also prefers a more intimate campus environment. TUM has 50,000 students; Carroll University has 3,500. This shapes class sizes, social density, faculty accessibility, and the experience of belonging. Currently the engine has no campus-level social signal.

**Matching stage:** Stage 4 (lifestyle_fit extension). `if student.lifestyle.prefers_small_city and student_body_size > 20000: lifestyle_penalty = 8`. `if student_body_size < 5000: lifestyle_bonus = 6` for students who marked preference for small communities.

**Recommendation improvement:** "With 4,200 students, this is one of the smallest universities on your list. Average class size: 22. You will likely know your professors by name and have access to individual mentorship — consistent with your lifestyle preferences."

---

#### `student_faculty_ratio`
**Type:** float (students per faculty member)

**Why it matters:** Ratio is an indirect quality and mentorship signal. A 30:1 ratio means professors are largely inaccessible outside class. An 8:1 ratio means research collaboration, office hours, and letter-of-recommendation quality are all substantially better. For students planning graduate school or research careers, this matters enormously.

**Matching stage:** Stage 3 (program_quality sub-component). High `research_focus_level` + low `student_faculty_ratio` is a compounding quality signal. For I-dominant students, `quality_bonus = max(0, (20 - student_faculty_ratio) * 1.5)`.

**Recommendation improvement:** "Student-faculty ratio: 9:1. With your research career goals, this access to faculty is significant — individual research supervision is available from your first year."

---

#### `campus_culture_tags`
**Type:** list of strings — drawn from: `entrepreneurial`, `research_driven`, `arts_community`, `sports_active`, `competitive`, `collaborative`, `religious_values`, `politically_engaged`, `sustainability_focused`, `innovation_hub`, `diverse_international`

**Why it matters:** Culture fit is the least-scored and most influential factor in long-term student success. A student who lists "entrepreneurship" in secondary_interests and thrives in competitive environments will have a fundamentally different experience at a collaborative liberal arts college than at a startup-ecosystem university. Currently this entire dimension is absent.

**Matching stage:** Stage 3 (cultural_fit). Cross-reference student's `motivations.values` and `secondary_interests` against `campus_culture_tags`. Each overlap contributes a small bonus; sharp mismatches (e.g., student marks "collaborative" as a value and campus culture is "competitive") contribute a small penalty.

**Recommendation improvement:** "This university is rated highly for its entrepreneurial culture — campus hosts 3 active incubators and a weekly startup pitch event. You listed entrepreneurship as a secondary interest — this environment is designed to support that."

---

#### `turkish_student_association`
**Type:** boolean

**Why it matters:** For Turkish students specifically, the presence of an active Turkish student association is a meaningful integration resource. It provides peer support, cultural continuity, and a social anchor during the first, most difficult months. Students with low `transition_safety` or low `cultural_empathy` scores benefit most.

**Matching stage:** Stage 3 (cultural_fit) — specifically applied when `student.primary_citizenship == "TR"` and `student.transition_safety < 55`.

**Recommendation improvement:** "There is an active Turkish student association at this university with 180+ members. For students relocating from Turkey, this community provides cultural continuity and practical advice during the adjustment period."

---

### G. Industry Integration

#### `mandatory_internship`
**Type:** boolean

#### `internship_duration_months`
**Type:** integer (0 if not mandatory)

**Why it matters:** This is one of the highest-impact student questions and currently completely absent from the schema. A mandatory 6-month co-op (Northeastern University, RWTH Aachen partnership programs) fundamentally changes career preparation and time-to-employment outcomes. Students who list "practical experience" or "career readiness" as values should be matched to programs where this is guaranteed, not hoped for.

**Matching stage:** Stage 1 (motivation sub-component). `if mandatory_internship and "practical_experience" in student.motivations.values: motivation_bonus = 12`. Generates a specific narrative sentence.

**Recommendation improvement:** "A mandatory 6-month industry internship is built into your third year. You will enter the job market with professional experience already on your CV — which your 'career readiness' priority directly benefits from."

---

#### `industry_partners`
**Type:** list of strings — company names

**Why it matters:** Industry partner lists provide the most specific, traceable career-goal match available. If a student lists "automotive" or "McKinsey" in their career goals and a program has BMW and McKinsey as active recruiting partners, the engine can make a highly specific, evidence-based statement. No other field enables this.

**Matching stage:** Stage 1 (motivation sub-component). String overlap between `industry_partners` and `student.motivations.career_goals`. Each matched partner contributes a small motivation bonus. The overlap list is passed directly to the narrative generator.

**Recommendation improvement:** "McKinsey actively recruits from this program — consistent with your career goal of management consulting. 22% of the graduating class joins consulting firms."

---

#### `startup_ecosystem_access`
**Type:** boolean

#### `accelerator_name`
**Type:** string (name of on-campus or affiliated accelerator, if applicable)

**Why it matters:** Students with high Enterprising RIASEC scores and "entrepreneurship" in secondary_interests need to know whether the campus infrastructure supports startup creation. Being co-located with a top accelerator (e.g., TU Berlin's EXIST program, TU/e Innovation Space) is a differentiating factor that no other field captures.

**Matching stage:** Stage 1 (motivation sub-component, E-type). `if startup_ecosystem_access and student.enterprising > 65 and "entrepreneurship" in secondary_interests: motivation_bonus = 10`.

**Recommendation improvement:** "This university hosts the EXIST accelerator — one of Germany's top student startup programs. Your Enterprising score (72/100) and interest in entrepreneurship make this ecosystem a significant asset."

---

### H. Financial (Enriched)

#### `program_duration_years`
**Type:** float (e.g., 3.0, 3.5, 4.0, 5.0 for integrated masters)

**Why it matters:** Annual cost comparison is misleading without duration. A 3-year Dutch bachelor at €12,000/year costs €36,000 total. A 4-year US program at $28,000/year costs $112,000 total. The current financial_fit score compares annual costs without accounting for total investment. This is the most significant financial modeling gap.

**Matching stage:** Stage 3 (financial_fit). Total program cost = `(net_tuition + monthly_living * 12) * program_duration_years`. This total cost becomes the primary financial comparison metric, replacing annual cost.

**Recommendation improvement:** "Over 4 years, your total investment in this program is estimated at $148,000. The 3-year alternative at Leiden costs €39,000 total. The ranking difference between them is one tier."

---

#### `degree_level`
**Type:** enum — `BACHELOR` | `MASTER` | `INTEGRATED_MASTER` | `PHD_TRACK`

**Why it matters:** Bachelor and Master programs have different visa pathways, different scholarship landscapes, and different post-study work implications. Some student visa categories are restricted by degree level. Currently this must be inferred from the program name string.

**Matching stage:** Stage 5 (country_match — visa category) and Stage 3 (scholarship eligibility). The TEV-DAAD scholarship has `"Postgrad only"` in its notes — a field that should be a structured boolean on the scholarship object, not a freetext note.

**Recommendation improvement:** Accurate visa pathway identification. Correct scholarship eligibility filtering.

---

#### Enriched scholarship object

The existing scholarship object `{ type, name, amount_usd, notes }` should be extended to:

```
{
  type: "DDP_AUTO" | "BILATERAL" | "ESPORTS_MERIT" | "MERIT_GENERAL" | "NEED_BASED",
  name: string,
  amount_usd: float,
  notes: string,
  min_gpa_required: float,        // Currently "GPA >= 3.0 required" is buried in notes text
  degree_level_restriction: "BACHELOR" | "MASTER" | "ANY",
  nationality_restrictions: ["TR"] or null,
  language_test_required: string, // e.g. "IELTS 6.5" — currently absent
  application_deadline_month: int,
  renewable: boolean,
  renewal_gpa_requirement: float,
  annual_awards_count: int        // Scarcity signal
}
```

**Why it matters:** The TEV-DAAD scholarship requires GPA ≥ 3.0 and is postgraduate-only. Both conditions are currently buried in unstructured text. A student with GPA 2.8 applying for a bachelor's degree sees this scholarship in their rationale as if it applies to them. Structured eligibility allows the engine to filter: only show scholarships the student actually qualifies for.

**Matching stage:** `_apply_scholarships()` function. Eligibility check before awarding. `if student.gpa < scholarship.min_gpa_required: skip`. `if scholarship.degree_level_restriction == "MASTER" and student is applying to bachelor: skip`.

**Recommendation improvement:** Scholarships in the narrative become factual entitlements, not aspirational possibilities. "You qualify for this scholarship (GPA 3.4 ≥ required 3.0, postgraduate program, Turkish citizenship). Application opens in November. 12 awards available annually."

---

### I. Application Timeline

#### `application_deadline_month`
**Type:** integer 1–12 (month of the primary application deadline)

#### `application_deadline_day`
**Type:** integer 1–31 (optional — day of the deadline)

#### `intake_periods`
**Type:** list of enum — `FALL` | `SPRING` | `ROLLING`

**Why it matters:** Without deadline data, the next-step narrative can never generate urgency. "Apply soon" is generic and unactionable. "This program's application closes in 4 months — you need a language certificate by then" is a concrete task. ROLLING intake is also a meaningful advantage: a student who misses the fall deadline for a fall-only program must wait 12 months.

**Matching stage:** Not a scoring dimension — feeds the next-step generator in the rationale. `months_until_deadline = deadline_month - current_month`. `if months_until_deadline < 3: urgency = "CRITICAL"`. `if months_until_deadline < 6: urgency = "HIGH"`.

**Recommendation improvement:** Transforms vague encouragement into a timed action plan. "Application closes January 15 — 5 months from now. To apply, you need an IELTS certificate (8 weeks minimum) and a portfolio (plan for 12 weeks). Starting now gives you a 3-week buffer."

---

### J. Metadata Quality

#### `metadata_completeness_score`
**Type:** integer 0–100 (auto-computed from the count of populated non-null fields in this schema)

**Why it matters:** When a program has sparse metadata, the narrative generator cannot make specific claims. Without this field, the generator either makes up unsupported assertions or produces boilerplate. With it, the generator can self-regulate: when completeness is below 60, suppress specific evidence sentences and fall back to data-available claims only.

**Matching stage:** Narrative builder. `if metadata_completeness < 60: disable S0 specificity; use fallback sentences only`.

**Recommendation improvement:** Prevents the most damaging failure mode: fabricating specific claims from absent data. "Detailed program information is not yet available for this program. Recommendation is based on tier, country, and RIASEC alignment." This is honest and legally safer under GDPR Art. 22.

---

#### `data_last_verified_date`
**Type:** ISO date string (e.g., "2025-09-01")

**Why it matters:** Tuition rates change annually. Scholarship amounts expire. Acceptance rates shift. Stale data that generates confident recommendations is worse than absent data — it creates false expectations that reach students at critical decision points. Programs with data older than 18 months should surface a freshness warning in the UI.

**Matching stage:** Not a scoring dimension. Surfaced in the UI as a data freshness badge. Aged data triggers a disclaimer in the exported report.

---

#### `data_source`
**Type:** enum — `UNIVERSITY_OFFICIAL` | `QS_RANKINGS` | `DAAD_DATABASE` | `STUDY_PORTAL` | `STUDENT_REVIEWS` | `MANUAL_ESTIMATE`

**Why it matters:** Tuition figures from the official university admissions page are materially more reliable than crowdsourced student forum estimates. Source-tagging allows the engine to weight specific fields by reliability — and to display appropriate confidence levels to users.

**Matching stage:** Narrative confidence modifier. `if quality_score.source == "MANUAL_ESTIMATE": suppress quality-specific narrative sentences`. `if tuition.source == "UNIVERSITY_OFFICIAL": display with high confidence`.

---

## Part 3: Impact Summary by Matching Stage

### Stage 1 — Career Match
The addition of `math_intensity`, `programming_intensity`, `writing_intensity`, `creativity_intensity`, and `presentation_intensity` transforms the skills sub-component from GPA-only to skill-profile matching. Two programs in the same field at the same ranking now receive different S1 scores based on whether the student's cognitive strengths match the program's actual demands.

`research_focus_level`, `industry_collaboration_level`, `top_employer_sectors`, `industry_partners`, `mandatory_internship`, and `startup_ecosystem_access` deepen the motivation sub-component from tag-overlap counting to structured sector and pedagogy matching.

### Stage 2 — Major Syllabus Match (currently disabled)
The intensity dimensions (`math_intensity`, `programming_intensity`, `writing_intensity`, `creativity_intensity`) and `teaching_style` provide exactly the data structure Stage 2 was designed to use. With these fields populated, Stage 2 can be re-enabled with meaningful signal and its weight restored to 0.10, redistributed from S3.

### Stage 3 — University Match
`min_gpa_required`, `typical_accepted_gpa`, and `acceptance_rate_pct` replace the global tier table in `admission_probability` with program-specific calibration — the single largest accuracy improvement available.

`graduate_employment_rate_pct`, `alumni_network_strength`, `student_faculty_ratio`, and `median_starting_salary_usd` decompose the opaque `quality_score` into components that can each be explained in the narrative.

`international_student_pct`, `intl_student_support_services`, `turkish_student_association`, `campus_culture_tags`, and `erasmus_partnerships_count` provide the program-side cultural_fit signal that currently operates entirely from the student side only.

### Stage 4 — City Match
`student_body_size` and `campus_culture_tags` extend lifestyle_fit beyond urban/climate/transit into social environment — the dimension students consistently report as most influential on wellbeing.

### Stage 5 — Country Match
`degree_level` enables accurate visa pathway identification. `time_to_employment_months` cross-referenced against post-study work allowances creates a new risk flag for programs where the employment timeline exceeds visa duration.

### Narrative Generator
Timeline fields (`application_deadline_month`, `intake_periods`) convert next-step sentences from vague encouragement to timed action plans. Enriched scholarship eligibility converts scholarship mentions from aspirational to factual. `metadata_completeness_score` prevents the system from asserting evidence it does not have.

---

## Part 4: Priority for Implementation

The fields below yield the highest recommendation quality improvement per data point collected, ordered by impact:

1. `min_gpa_required` — fixes the largest accuracy failure in Stage 3
2. `math_intensity` and `programming_intensity` — enables differentiation within program_type
3. `graduate_employment_rate_pct` — replaces sector demand with program-specific outcomes
4. `requires_portfolio` promotion — removes a silent admission blocker from a tag string
5. `application_deadline_month` — enables the only actionable urgency signal
6. `intl_student_support_services` — highest-impact field for the platform's core user (Turkish students relocating internationally)
7. `mandatory_internship` — highest-asked student question, currently absent
8. `program_duration_years` — corrects total cost calculations
9. `typical_accepted_gpa` — makes DREAM / SAFE / BEST categorization evidence-based
10. `acceptance_rate_pct` — calibrates competitive positioning
