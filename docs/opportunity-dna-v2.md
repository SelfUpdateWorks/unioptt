# Opportunity DNA v2.0 — Architecture Specification
**KDDE Platform | Intelligence Layer**
**Status:** Frozen MVP Architecture
**Rebuilt On:** Improved Student DNA Model (Adaptive Assessment Architecture v1.0)
**Supersedes:** opportunity-dna-architecture.md (v1, retired)

---

## Design Principles

1. **Every attribute must be measurable.** If a value cannot be scored with confidence ≥ 0.40 from any available source, the attribute does not exist in isolation — it is absorbed into a proxy or held as UNKNOWN with a fallback default.
2. **Every attribute must improve at least one matching decision.** Decorative attributes are excluded. If removal does not degrade any recommendation, the attribute is removed.
3. **Prefer evidence over inference.** AI-inferred values are accepted but carry lower confidence weights in matching and are flagged in explanations.
4. **Explainability is first-class.** Every attribute has a student-facing explanation template. A recommendation untraceable to an O-DNA attribute is inadmissible.
5. **Global universality.** Attributes must describe a community college in Ohio and a research university in Singapore with equal fidelity.
6. **Single source of truth.** Every platform component reads from Opportunity DNA. No component re-derives what O-DNA already provides.
7. **Confidence-aware matching.** Attributes with confidence < 0.40 contribute zero weight to matching scores until verified. They are shown to the student as "data pending."

---

## Part 1 — Hierarchical Framework

### 10 DNA Families, 3 Tiers

**Tier 1 — Academic Character** (what the program *is*)
- Family A: Academic DNA
- Family L: Learning Experience DNA

**Tier 2 — Development Opportunities** (what the program *provides*)
- Family C: Career & Industry DNA
- Family R: Research & Innovation DNA
- Family I: International DNA

**Tier 3 — Context & Conditions** (where and how the program *operates*)
- Family S: Campus & Lifestyle DNA
- Family F: Financial DNA
- Family D: Admissions DNA
- Family P: Student Support DNA
- Family O: Future Outcomes DNA

### Attribute Summary

| Family | Code | Count | Tier |
|---|---|---|---|
| Academic DNA | A | 10 | 1 |
| Learning Experience DNA | L | 7 | 1 |
| Career & Industry DNA | C | 6 | 2 |
| Research & Innovation DNA | R | 6 | 2 |
| International DNA | I | 7 | 2 |
| Campus & Lifestyle DNA | S | 7 | 3 |
| Financial DNA | F | 5 | 3 |
| Admissions DNA | D | 8 | 3 |
| Student Support DNA | P | 6 | 3 |
| Future Outcomes DNA | O | 7 | 3 |
| **Total** | | **69** | |

### Match Type Taxonomy
Every attribute belongs to exactly one match type:
- **PREFERENCE** — student states a preference; O-DNA provides the corresponding property (directional alignment, no threshold)
- **DEMAND↔CAPABILITY** — the program demands a capability level; the student must meet it (mismatch penalizes score; extreme mismatch is a hard gate)
- **ASPIRATION** — the student aspires to something; O-DNA provides (or fails to provide) the opportunity (score rewards opportunity availability)
- **HARD_GATE** — binary pass/fail; a failing program is excluded before scoring begins

---

## Part 2 — Complete Attribute Catalog

### Family A: Academic DNA

---
**A1 — Teaching Style**

| Field | Value |
|---|---|
| Description | Primary pedagogy used in the majority of courses |
| Values | `LECTURE_DOMINANT` (>60% lecture) \| `PROJECT_BASED` (>40% projects/studios) \| `SEMINAR_BASED` (>40% small-group) \| `EXPERIENTIAL` (simulations, labs, fieldwork) \| `HYBRID` (no single mode >40%) |
| Measurement | Curriculum analysis + faculty documentation + student review aggregation + AI syllabus analysis |
| Primary Source | Program catalog; student reviews (QS, Niche, university official) |
| Reliability | MEDIUM — often implicit; AI analysis of syllabi required for unranked institutions |
| Match Type | PREFERENCE |
| Student DNA Link | Teaching Style Pref (M1-1, M1-2) |
| Matching Stage | S_DNA |

---
**A2 — Assessment Methods**

| Field | Value |
|---|---|
| Description | How student knowledge is evaluated throughout the program |
| Values | `EXAM_HEAVY` (>50% exams) \| `CONTINUOUS` (>50% coursework) \| `PORTFOLIO` (>30% portfolio) \| `PRESENTATION` (>25% oral) \| `PROJECT` (>40% projects) \| `MIXED` |
| Measurement | Grading structure from syllabi; AI analysis; student review validation |
| Primary Source | Syllabi, program handbook, student reviews |
| Reliability | MEDIUM-LOW — use modal value across core courses |
| Match Type | PREFERENCE |
| Student DNA Link | Assessment Style Pref (M1-5, M1-6) |
| Matching Stage | S_DNA |

---
**A3 — Workload Intensity**

| Field | Value |
|---|---|
| Description | Total expected weekly student time: contact hours + self-study |
| Values | Float 0–100 (normalized). Raw = hours/week. Bands: LOW (<25h), MODERATE (25–35h), HIGH (35–45h), VERY_HIGH (>45h) |
| Measurement | ECTS/credit-hour conversion ratios × standard self-study multipliers; validated against student reviews |
| Primary Source | ECTS declarations, credit load from official pages |
| Reliability | HIGH for credit count; MEDIUM for actual time demand |
| Match Type | DEMAND↔CAPABILITY |
| Student DNA Link | Conscientiousness (OFFPP G-scale), MPQ Flexibility, M6 Application Timeline (urgency proxy) |
| Matching Stage | S_DNA, S3 (university fit) |

---
**A4 — Mathematics Intensity**

| Field | Value |
|---|---|
| Description | Quantitative rigor required by the program |
| Values | Float 0–100. Bands: NONE (0–15), BASIC (16–35), MODERATE (36–60), HIGH (61–80), VERY_HIGH (81–100) |
| Measurement | Keyword analysis of course titles, syllabi prerequisites; subject classification (STEM vs non-STEM); field defaults with AI override |
| Primary Source | Curriculum, prerequisites, course descriptions |
| Reliability | HIGH for STEM; MEDIUM for business/social science; LOW for humanities |
| Match Type | DEMAND↔CAPABILITY |
| Student DNA Link | RIASEC Investigative + Conventional; math background (GPA proxy); M3 V8 (analytical vs creative) |
| Matching Stage | S_DNA, S1 (career fit for quantitative careers) |

---
**A5 — Writing Intensity**

| Field | Value |
|---|---|
| Description | Volume and type of academic writing required (essays, reports, literature reviews, theses) |
| Values | Float 0–100. Bands: LOW (0–25), MODERATE (26–50), HIGH (51–75), VERY_HIGH (76–100) |
| Measurement | AI analysis of syllabi for essay/report requirements; program type templates with field defaults |
| Primary Source | Syllabi, program descriptions |
| Reliability | MEDIUM — reasonably inferrable from field of study |
| Match Type | DEMAND↔CAPABILITY + ASPIRATION |
| Student DNA Link | RIASEC Artistic (written expression); Writing Intensity (M5-2 academic experiences); M3 V8 |
| Matching Stage | S_DNA |

---
**A6 — Analytical Intensity**

| Field | Value |
|---|---|
| Description | Depth of critical thinking, case analysis, and structured problem-solving required |
| Values | Float 0–100 |
| Measurement | Case method prevalence; problem set frequency; analytical vs applied course split; accreditation reports (AACSB, EQUIS for business) |
| Primary Source | Program descriptions, faculty research areas, accreditation reports |
| Reliability | MEDIUM |
| Match Type | DEMAND↔CAPABILITY |
| Student DNA Link | RIASEC Investigative + Conventional; M3 V8; OFFPP OpennessToChange (complexity tolerance); M5-2 Academic Experiences |
| Matching Stage | S_DNA, S1 |

---
**A7 — Creativity Demand**

| Field | Value |
|---|---|
| Description | Degree to which original creative output (design, art, performance, engineering innovation) is required |
| Values | Float 0–100 |
| Measurement | Studio course count; design brief frequency; performance requirements; portfolio requirement rate; program type templates |
| Primary Source | Program descriptions, portfolio requirements, student work examples |
| Reliability | HIGH for art/design/architecture; MEDIUM for engineering; LOW for most sciences |
| Match Type | DEMAND↔CAPABILITY + PREFERENCE |
| Student DNA Link | RIASEC Artistic; OFFPP OpennessToChange; M3 V8; M5-1 Creative Experiences |
| Matching Stage | S_DNA, S1 |

---
**A8 — Curriculum Flexibility**

| Field | Value |
|---|---|
| Description | Degree to which students can customize their program (electives, minors, concentrations, cross-department) |
| Values | Float 0–100. Bands: RIGID (0–20), LOW (21–40), MODERATE (41–60), HIGH (61–80), VERY_HIGH (81–100) |
| Measurement | Free-elective credit ratio ÷ total credits; number of available minors/concentrations |
| Primary Source | Curriculum structure, university catalog |
| Reliability | MEDIUM-HIGH for accredited programs |
| Match Type | PREFERENCE |
| Student DNA Link | OFFPP OpennessToChange; multi-code RIASEC profiles; career direction uncertainty level |
| Matching Stage | S_DNA, S3 |

---
**A9 — Interdisciplinarity**

| Field | Value |
|---|---|
| Description | Degree to which the program actively integrates content and methods from multiple disciplines |
| Values | Float 0–100. Qualitative: `SINGLE_DISCIPLINE` \| `CROSS_DISCIPLINARY` (2–3 fields) \| `INTERDISCIPLINARY` (structured integration) \| `TRANSDISCIPLINARY` (dissolves field boundaries) |
| Measurement | Department structure; joint courses; collaborative faculty appointments; program name/description signals |
| Primary Source | Program descriptions, faculty profiles |
| Reliability | LOW — requires AI analysis or manual review |
| Match Type | ASPIRATION |
| Student DNA Link | OFFPP OpennessToChange (Q1c "different areas"); M3 V8; multi-field career signals |
| Matching Stage | S_DNA |

---
**A10 — Language of Instruction**

| Field | Value |
|---|---|
| Description | Primary language(s) used in teaching |
| Values | `ENGLISH_ONLY` \| `NATIVE_ONLY` \| `BILINGUAL` (English + native) \| `MULTILINGUAL` |
| Measurement | Directly stated on program page |
| Primary Source | University official pages, QS data |
| Reliability | VERY HIGH |
| Match Type | HARD_GATE + PREFERENCE |
| Student DNA Link | Language proficiency (IELTS/TOEFL scores); I7 Program Language Flexibility |
| Matching Stage | HARD_GATE (pre-scoring), S3, S5 |

---

### Family L: Learning Experience DNA

---
**L1 — Class Size & Faculty Ratio**

| Field | Value |
|---|---|
| Description | Average students per class (program-level) and student-faculty ratio (university-level) |
| Values | `VERY_SMALL` (<15) \| `SMALL` (15–30) \| `MEDIUM` (31–60) \| `LARGE` (61–150) \| `VERY_LARGE` (>150); SFR integer |
| Measurement | University-reported SFR; program cohort size ÷ teaching faculty headcount |
| Primary Source | QS rankings, Times Higher, official university stats |
| Reliability | HIGH for SFR; MEDIUM for class-level split |
| Match Type | PREFERENCE |
| Student DNA Link | M1-2 (small group vs lecture); RIASEC Social; Extraversion (OFFPP) |
| Matching Stage | S_DNA, S3 |

---
**L2 — Learning Environment Type**

| Field | Value |
|---|---|
| Description | Physical and temporal delivery structure |
| Values | `ON_CAMPUS` \| `HYBRID` (>20% online) \| `FULLY_ONLINE` \| `BLENDED_CAMPUS` (multi-campus) |
| Measurement | Program delivery statement; accreditation type |
| Primary Source | Official pages, national accreditation databases |
| Reliability | VERY HIGH |
| Match Type | PREFERENCE + HARD_GATE |
| Student DNA Link | M1 Learning Environment preference; Deal Breakers (M7) |
| Matching Stage | HARD_GATE, S3 |

---
**L3 — Independent Learning Demand**

| Field | Value |
|---|---|
| Description | Expected proportion of learning done autonomously outside contact hours |
| Values | Float 0–100. Bands: LOW (highly structured), HIGH (self-directed, research-led) |
| Measurement | Self-study hours in ECTS framework; contact hours vs total credit ratio |
| Primary Source | ECTS declarations, program handbooks |
| Reliability | MEDIUM — consistent for European programs; variable elsewhere |
| Match Type | DEMAND↔CAPABILITY |
| Student DNA Link | M2 Independent Learning Score; OFFPP Conscientiousness; OFFPP OpennessToChange |
| Matching Stage | S_DNA, S3 |

---
**L4 — Collaboration Demand**

| Field | Value |
|---|---|
| Description | Frequency and depth of required group work, team projects, or peer-dependent activities |
| Values | Float 0–100 |
| Measurement | Group project frequency from syllabi; peer assessment prevalence; student review validation |
| Primary Source | Curriculum documentation, student reviews |
| Reliability | MEDIUM — AI inference from syllabi |
| Match Type | PREFERENCE + DEMAND↔CAPABILITY |
| Student DNA Link | M1-4 (solo vs team); RIASEC Social; Extraversion (OFFPP); M3 V3 (team vs individual) |
| Matching Stage | S_DNA |

---
**L5 — Presentation Demand**

| Field | Value |
|---|---|
| Description | Frequency and weight of oral presentations, pitches, or public speaking |
| Values | Float 0–100 |
| Measurement | Oral assessment proportion; seminar participation requirements; capstone presentation data |
| Primary Source | Syllabi, assessment breakdown |
| Reliability | MEDIUM |
| Match Type | DEMAND↔CAPABILITY + PREFERENCE |
| Student DNA Link | RIASEC Enterprising + Social; Extraversion; M5-1 Creative Experiences (performance); M6 Interview Readiness |
| Matching Stage | S_DNA, S1 |

---
**L6 — Digital & Technology Integration**

| Field | Value |
|---|---|
| Description | Extent to which digital tools, software, or technology platforms are embedded in learning |
| Values | Float 0–100. Bands: TRADITIONAL (0–25), MODERATE (26–50), TECH_INTEGRATED (51–75), TECH_NATIVE (76–100) |
| Measurement | Software requirements; LMS sophistication; coding/data tools embedded in curriculum |
| Primary Source | Program pages, course technology requirements |
| Reliability | MEDIUM-LOW — requires manual or AI review |
| Match Type | ASPIRATION + PREFERENCE |
| Student DNA Link | RIASEC Realistic + Conventional (tools); M5-2 (coding/data experiences); M3 career signals |
| Matching Stage | S_DNA, S1 |

---
**L7 — Academic Calendar Structure**

| Field | Value |
|---|---|
| Description | The structure of the academic year affecting learning rhythm |
| Values | `SEMESTER_2` \| `TRIMESTER_3` \| `QUARTER_4` \| `BLOCK` (intensive) \| `ACCELERATED` |
| Measurement | Academic calendar from official pages |
| Primary Source | University website |
| Reliability | VERY HIGH |
| Match Type | PREFERENCE |
| Student DNA Link | Conscientiousness; lifestyle preferences; application timeline (M6) |
| Matching Stage | S3 |

---

### Family C: Career & Industry DNA

---
**C1 — Industry Collaboration Intensity**

| Field | Value |
|---|---|
| Description | Depth of structural relationships between program and industry (co-curriculum, company mentors, sponsored projects, hiring pipelines) |
| Values | Float 0–100. Bands: NONE (0–15), LIGHT (16–35), MODERATE (36–60), DEEP (61–80), EMBEDDED (81–100) |
| Measurement | Named industry partners; co-op/sandwich programs; % courses with industry input; company sponsorships |
| Primary Source | Accreditation reports (AACSB, EQUIS), program pages, LinkedIn alumni data |
| Reliability | MEDIUM |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V5 (industry vs academia); M4-2 (industry collab priority); Career Values |
| Matching Stage | S1, S3 |

---
**C2 — Internship Integration**

| Field | Value |
|---|---|
| Description | Whether and how internships are structurally embedded |
| Values | `NONE` \| `OPTIONAL` \| `ENCOURAGED` (support exists) \| `MANDATORY` (graduation requirement) \| `EMBEDDED` (paid co-op, 6–12 months) |
| Measurement | Program structure documentation; graduation requirements |
| Primary Source | Official program pages, accreditation reports |
| Reliability | HIGH |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V5; M4-2; Career Outcomes values; M6 Application Timeline (readiness) |
| Matching Stage | S1, S3 |

---
**C3 — Graduate Employability Rate**

| Field | Value |
|---|---|
| Description | Percentage of graduates employed in a relevant field within 12 months of graduation |
| Values | Float 0–100 (percentage). UNKNOWN if unavailable |
| Measurement | University graduate outcome surveys; QS Graduate Employability Rankings; GTE Survey |
| Primary Source | QS Employability, Times Employability, official university graduate destination stats |
| Reliability | MEDIUM — self-reported; methodology varies |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V1 (career outcomes priority); Career Goals; M3 V6 (urgency) |
| Matching Stage | S1, S3 |

---
**C4 — Career Services Quality**

| Field | Value |
|---|---|
| Description | Strength and accessibility of career support infrastructure |
| Values | Float 0–100. Proxy: employer events/year, career advisor ratio, on-campus recruiting count |
| Measurement | QS/Times employer relationship scores; career center documentation |
| Primary Source | QS Employability Rankings, university career center pages |
| Reliability | MEDIUM-LOW |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V6 (career readiness urgency); Career Outcomes values |
| Matching Stage | S3 |

---
**C5 — Alumni Network Strength**

| Field | Value |
|---|---|
| Description | Size, quality, and activity of the alumni network in relevant fields |
| Values | Float 0–100. Proxy: LinkedIn alumni volume, notable alumni in target field, regional density |
| Measurement | LinkedIn data; QS Employer Reputation; university alumni association reports |
| Primary Source | QS Employer Reputation, LinkedIn, Times Influence Rankings |
| Reliability | MEDIUM |
| Match Type | ASPIRATION |
| Student DNA Link | Long-term career vision; M3 V6; Internationality (if targeting global markets) |
| Matching Stage | S1, S3 |

---
**C6 — Leadership Development Infrastructure**

| Field | Value |
|---|---|
| Description | Availability of structured leadership programs, student government, mentoring, and community leadership |
| Values | Float 0–100 |
| Measurement | Named programs; fellowships; student government complexity; mentoring program data |
| Primary Source | Program pages, campus life documentation |
| Reliability | MEDIUM-LOW |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V3 (leadership aspiration); M4-5 (leadership priority); RIASEC Enterprising |
| Matching Stage | S3 |

---

### Family R: Research & Innovation DNA

---
**R1 — Research Intensity**

| Field | Value |
|---|---|
| Description | University's research output and investment relevant to the program's field |
| Values | Float 0–100. Proxy: publications per faculty, research income per faculty, citation impact — field-normalized |
| Measurement | Times Research Rankings, QS H-Index, CWTS Leiden; field-specific normalization required |
| Primary Source | QS research indicators, Times Research, Scimago, Leiden |
| Reliability | HIGH for ranked research universities; MEDIUM for teaching-focused; UNKNOWN for many non-ranked |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V4 (research vs industry); M4-3 (research priority); phd_planned; RIASEC Investigative |
| Matching Stage | S1, S3 |

---
**R2 — Undergraduate Research Access**

| Field | Value |
|---|---|
| Description | Whether undergraduates can participate in active research (RA positions, co-authorship, research labs) |
| Values | `NONE` \| `RARE` \| `AVAILABLE` (structured program) \| `COMMON` (standard in curriculum) \| `INTEGRATED` (required) |
| Measurement | University research office undergraduate programs; department-level evidence |
| Primary Source | University research office pages, program descriptions |
| Reliability | MEDIUM-LOW |
| Match Type | ASPIRATION |
| Student DNA Link | M4-3; phd_planned; RIASEC Investigative; Research Intensity aspiration (M3 V4) |
| Matching Stage | S1, S3 |

---
**R3 — Innovation Ecosystem**

| Field | Value |
|---|---|
| Description | Presence and quality of innovation infrastructure (makerspaces, labs, technology transfer, patents) |
| Values | Float 0–100. Indicators: named facilities, patent count, tech transfer income, faculty/alumni startup count |
| Measurement | Times Innovation Rankings, Reuters Innovation, university infrastructure pages |
| Primary Source | Times Innovation, Reuters, university pages |
| Reliability | MEDIUM |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V2 (innovation aspiration); M4-1; M4-3; RIASEC Investigative + Artistic |
| Matching Stage | S3 |

---
**R4 — Entrepreneurship Infrastructure**

| Field | Value |
|---|---|
| Description | Structural support for student entrepreneurship (incubators, seed funding, entrepreneur-in-residence) |
| Values | Float 0–100. Indicators: named incubator/accelerator, seed funding availability, campus competition programs |
| Measurement | Named program inventory; Entrepreneurship World Cup rankings; Seed-DB |
| Primary Source | Official pages, Princeton Review, Crunchbase, Seed-DB |
| Reliability | MEDIUM-LOW |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V2 (risk tolerance, startup); M4-1 (entrepreneurship priority); Career Values |
| Matching Stage | S3 |

---
**R5 — Faculty Research Profile**

| Field | Value |
|---|---|
| Description | Research specialization and citation reputation of program-level faculty |
| Values | Structured tags from controlled field taxonomy + citation percentile score per field |
| Measurement | Faculty profiles; citation metrics per department (Semantic Scholar, Scopus) |
| Primary Source | Google Scholar, Semantic Scholar, Scopus, faculty pages |
| Reliability | MEDIUM — requires program-level extraction |
| Match Type | ASPIRATION |
| Student DNA Link | RIASEC Investigative; phd_planned; specific research interests (career_narrative AI signals) |
| Matching Stage | S1, S3 |

---
**R6 — PhD / Graduate Pipeline**

| Field | Value |
|---|---|
| Description | Proportion of graduates continuing to graduate study and their destinations |
| Values | Float 0–100 (continuation rate); structured list of top destination programs |
| Measurement | University graduate outcome surveys; published destination statistics |
| Primary Source | University career outcome reports, HESA (UK), US News (US) |
| Reliability | MEDIUM — available for some countries, missing for others |
| Match Type | ASPIRATION |
| Student DNA Link | phd_planned; M3 V4 (research aspiration); Research Intensity aspiration |
| Matching Stage | S1, S3 |

---

### Family I: International DNA

---
**I1 — International Student Ratio**

| Field | Value |
|---|---|
| Description | Percentage of student body from outside the home country |
| Values | Float 0–100 (percentage) |
| Measurement | University-reported enrollment statistics |
| Primary Source | QS World University Rankings, institutional reports |
| Reliability | HIGH — included in major ranking methodologies |
| Match Type | ASPIRATION + PREFERENCE |
| Student DNA Link | M4-4 (international campus preference); MPQ Cultural Empathy; Internationality aspiration |
| Matching Stage | S3, S5 |

---
**I2 — English Language Requirement**

| Field | Value |
|---|---|
| Description | Minimum English proficiency required for admission |
| Values | IELTS minimum (float), TOEFL minimum (int), Duolingo minimum (int), `NONE` (native country), `FLEXIBLE` (case-by-case) |
| Measurement | Official admissions pages |
| Primary Source | University admissions pages |
| Reliability | VERY HIGH |
| Match Type | HARD_GATE |
| Student DNA Link | Language proficiency score (student profile) |
| Matching Stage | HARD_GATE (pre-scoring) |

---
**I3 — Exchange & Mobility Programs**

| Field | Value |
|---|---|
| Description | Availability and quality of semester/year exchange programs |
| Values | Float 0–100. Indicators: partner university count, exchange volume, Erasmus+ participation, mobility scholarship availability |
| Measurement | University international office; Erasmus+ data; bilateral agreement count |
| Primary Source | University international pages, Erasmus+ database |
| Reliability | MEDIUM-HIGH for European; MEDIUM elsewhere |
| Match Type | ASPIRATION |
| Student DNA Link | Internationality aspiration (M3 V7, M4-4); MPQ Cultural Empathy; MPQ Flexibility |
| Matching Stage | S3, S5 |

---
**I4 — Global Employer Recognition**

| Field | Value |
|---|---|
| Description | Degree to which the degree is recognized and valued by employers in target career markets internationally |
| Values | Float 0–100. Proxy: QS Employer Reputation (global + regional); international accreditations (AACSB, EQUIS, AMBA, ABET) |
| Measurement | QS Employer Reputation; Times Global Reputation; accreditation databases |
| Primary Source | QS Employer Reputation, Times Reputation, accreditation databases |
| Reliability | MEDIUM — strong for top-ranked; poor for unranked |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V7 (international career); Internationality aspiration; Career Goals |
| Matching Stage | S1, S3, S5 |

---
**I5 — Post-Study Work Eligibility**

| Field | Value |
|---|---|
| Description | Whether the host country provides a post-graduation work permit and its duration |
| Values | `NONE` \| `LIMITED` (<1 year) \| `STANDARD` (1–2 years) \| `GENEROUS` (>2 years) \| `PATHWAY` (residency pathway possible) |
| Measurement | Country immigration policy databases; annual refresh required |
| Primary Source | OECD immigration data, government immigration websites |
| Reliability | HIGH — policy-level; requires annual update |
| Match Type | HARD_GATE + ASPIRATION |
| Student DNA Link | M3 V7 (international career); M7 Deal Breakers (visa/work permit requirement) |
| Matching Stage | HARD_GATE, S5 |

---
**I6 — Multicultural Campus Environment**

| Field | Value |
|---|---|
| Description | Diversity of nationalities, cultural events, international communities, and multilingual spaces on campus |
| Values | Float 0–100. Proxy: nationality count, international clubs, cultural event frequency, language support beyond English |
| Measurement | Student diversity data; campus club inventory; student review platforms |
| Primary Source | University diversity reports, Niche, UniGuide |
| Reliability | MEDIUM-LOW |
| Match Type | PREFERENCE |
| Student DNA Link | MPQ Cultural Empathy; MPQ Social Initiative; M4-4; RIASEC Social |
| Matching Stage | S3, S4 |

---
**I7 — Program Language Flexibility**

| Field | Value |
|---|---|
| Description | Whether international students can complete the full program without local language proficiency |
| Values | `ENGLISH_COMPLETE` \| `PARTIAL` (some local language required) \| `LOCAL_REQUIRED` \| `DUAL_TRACK` |
| Measurement | Official program language statements |
| Primary Source | Official program pages |
| Reliability | HIGH |
| Match Type | HARD_GATE + PREFERENCE |
| Student DNA Link | Language proficiency; Internationality aspiration; A10 Language of Instruction |
| Matching Stage | HARD_GATE, S5 |

---

### Family S: Campus & Lifestyle DNA

---
**S1 — Campus Setting**

| Field | Value |
|---|---|
| Description | Geographic and urban context of the campus |
| Values | `URBAN_CITY_CENTER` \| `URBAN_ADJACENT` \| `SUBURBAN` \| `CAMPUS_TOWN` \| `RURAL` |
| Measurement | Geographic classification via maps |
| Primary Source | Google Maps, university descriptions |
| Reliability | VERY HIGH |
| Match Type | PREFERENCE |
| Student DNA Link | Lifestyle preferences (M4); Deal Breakers (M7) |
| Matching Stage | S3, S4 |

---
**S2 — Accommodation Availability**

| Field | Value |
|---|---|
| Description | Whether university-managed accommodation is available to international students, and its quality |
| Values | `GUARANTEED` \| `PRIORITY` (first-year international) \| `AVAILABLE` (not guaranteed) \| `LIMITED` \| `NONE`; Quality score float 0–100 |
| Measurement | University accommodation pages; student review scores |
| Primary Source | University accommodation pages, student reviews |
| Reliability | HIGH for tier; MEDIUM for quality |
| Match Type | PREFERENCE + HARD_GATE |
| Student DNA Link | M7 Deal Breakers (accommodation requirement) |
| Matching Stage | HARD_GATE, S3, S4 |

---
**S3 — Religious & Cultural Facilities**

| Field | Value |
|---|---|
| Description | Availability of dedicated spaces for prayer, cultural practice, and religiously appropriate food |
| Values | Boolean flags: `halal_food`, `prayer_room`, `kosher_food`, `chapel`, `interfaith_center` |
| Measurement | Campus facility directories |
| Primary Source | University campus life pages, student union pages |
| Reliability | MEDIUM — often underdocumented; manual verification required |
| Match Type | HARD_GATE |
| Student DNA Link | M7 Deal Breakers (halal, prayer room, etc.) |
| Matching Stage | HARD_GATE |

---
**S4 — Sports & Wellbeing Infrastructure**

| Field | Value |
|---|---|
| Description | Quality and accessibility of sports, gym, and wellbeing programs |
| Values | Float 0–100. Proxy: named facilities, free student access, professional teams, wellbeing program accreditation |
| Measurement | Campus facility inventory; student review scores (Niche Wellbeing) |
| Primary Source | University sports/wellbeing pages, student reviews |
| Reliability | MEDIUM |
| Match Type | PREFERENCE |
| Student DNA Link | Lifestyle preferences; M7 Deal Breakers |
| Matching Stage | S3, S4 |

---
**S5 — Safety Score**

| Field | Value |
|---|---|
| Description | Composite campus and city safety: statistical and perceived |
| Values | Float 0–100. Components: Numbeo city crime index, campus safety reports, student review safety scores |
| Measurement | Numbeo crime index for city; campus safety statistics (Clery Act for US); student review safety ratings |
| Primary Source | Numbeo, campus safety statistics, student reviews |
| Reliability | MEDIUM — Numbeo available for major cities; campus-level less consistent |
| Match Type | PREFERENCE + HARD_GATE |
| Student DNA Link | Lifestyle preferences; M7 Deal Breakers |
| Matching Stage | S3, S4 |

---
**S6 — Social Environment**

| Field | Value |
|---|---|
| Description | Vibrancy of student social life, clubs, and extracurricular activities |
| Values | Float 0–100. Proxy: number of student societies, events per semester, Niche social rating, QS student experience |
| Measurement | Student activity counts; review platform scores |
| Primary Source | Student union, Niche, UniGuide, Times Student Experience |
| Reliability | MEDIUM-LOW |
| Match Type | PREFERENCE |
| Student DNA Link | RIASEC Social; Extraversion; MPQ Social Initiative; lifestyle preferences |
| Matching Stage | S3, S4 |

---
**S7 — Food & Dietary Options**

| Field | Value |
|---|---|
| Description | Availability and diversity of dietary options on campus and nearby |
| Values | Boolean flags: `halal_certified`, `vegetarian_vegan`, `kosher`, `international_options`; diversity_score float 0–100 |
| Measurement | Campus dining documentation; student reviews |
| Primary Source | University dining pages, student reviews |
| Reliability | MEDIUM |
| Match Type | HARD_GATE + PREFERENCE |
| Student DNA Link | M7 Deal Breakers (dietary requirements) |
| Matching Stage | HARD_GATE, S3 |

---

### Family F: Financial DNA

---
**F1 — Total Annual Cost**

| Field | Value |
|---|---|
| Description | Full cost of attendance: tuition + estimated annual living costs (international student) |
| Values | Float USD-equivalent; Bands: VERY_LOW (<$10K), LOW ($10–20K), MODERATE ($20–35K), HIGH ($35–55K), VERY_HIGH (>$55K) |
| Measurement | Official tuition + Numbeo city cost of living + institutional fees |
| Primary Source | University fee pages, Numbeo |
| Reliability | HIGH for tuition; MEDIUM for living costs |
| Match Type | HARD_GATE |
| Student DNA Link | Budget ceiling (student-declared); M7 Deal Breakers (cost threshold) |
| Matching Stage | HARD_GATE, S3 |

---
**F2 — Scholarship Availability**

| Field | Value |
|---|---|
| Description | Availability and competitiveness of scholarships for international students |
| Values | `NONE` \| `RARE` (<5% receive aid) \| `MODERATE` (5–20%) \| `COMMON` (>20%) \| `GENEROUS` (full scholarships available); average award value USD |
| Measurement | University scholarship pages; government scholarship schemes (Chevening, DAAD, etc.) |
| Primary Source | University financial aid pages, government scholarship databases |
| Reliability | MEDIUM — often underdocumented |
| Match Type | ASPIRATION |
| Student DNA Link | Financial constraints; scholarship interest flag |
| Matching Stage | S3 |

---
**F3 — Return on Investment**

| Field | Value |
|---|---|
| Description | Expected financial return relative to total program cost |
| Values | Float 0–100 (normalized ROI). Raw formula: (median_10yr_salary × 5) ÷ total_program_cost, normalized |
| Measurement | Graduate salary data ÷ total program cost; field-adjusted |
| Primary Source | PayScale ROI Rankings, Economist ROI (US), QS Graduate Employability |
| Reliability | MEDIUM-LOW — available for some countries/programs only |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V1 (salary priority); Financial constraints |
| Matching Stage | S1, S3 |

---
**F4 — Part-time Work Opportunities**

| Field | Value |
|---|---|
| Description | Whether the country permits international students to work part-time and the practical market for it |
| Values | `PROHIBITED` \| `LIMITED` (<10h/week) \| `STANDARD` (20h/week) \| `FLEXIBLE` (>20h); city labor market score float |
| Measurement | Country immigration policy + local employment market research |
| Primary Source | Government work permit regulations, Numbeo labor market data |
| Reliability | HIGH for policy; MEDIUM for market availability |
| Match Type | ASPIRATION + PREFERENCE |
| Student DNA Link | Financial constraints; budget ceiling |
| Matching Stage | S3, S4, S5 |

---
**F5 — Financial Aid Accessibility**

| Field | Value |
|---|---|
| Description | Ease and transparency of the scholarship/aid application process for international students |
| Values | Float 0–100. Proxy: process transparency, English documentation, deadline clarity |
| Measurement | Process review of financial aid pages; student review scores on financial transparency |
| Primary Source | University financial aid pages, student reviews |
| Reliability | LOW |
| Match Type | PREFERENCE |
| Student DNA Link | M6 Application Readiness; M6 Application Timeline |
| Matching Stage | S3 |

---

### Family D: Admissions DNA

---
**D1 — Selectivity**

| Field | Value |
|---|---|
| Description | Competitiveness of the admissions process |
| Values | Float 0–100 (derived from acceptance rate). Bands: OPEN (>80%), ACCESSIBLE (60–80%), SELECTIVE (40–60%), COMPETITIVE (20–40%), HIGHLY_SELECTIVE (<20%), ELITE (<5%) |
| Measurement | Official acceptance rate; ranking tier proxy when unavailable |
| Primary Source | University admissions pages, US News, UCAS, Common Data Sets |
| Reliability | MEDIUM — many institutions do not publish rates |
| Match Type | HARD_GATE (admission probability gate) |
| Student DNA Link | Academic Profile (GPA, test scores); Admission Probability calculation |
| Matching Stage | HARD_GATE, S3 |

---
**D2 — Academic Requirements**

| Field | Value |
|---|---|
| Description | Minimum and typical academic performance expected for admission |
| Values | GPA float on 4.0 scale (MINIMUM, TYPICAL_ADMITTED, IDEAL); Turkish LGS/YKS equivalent conversion included |
| Measurement | Published requirements + admitted student profiles |
| Primary Source | University admissions pages, Common Data Set (US), UCAS (UK) |
| Reliability | HIGH for published minimums; MEDIUM for typical profiles |
| Match Type | HARD_GATE |
| Student DNA Link | Academic Performance (GPA, converted) |
| Matching Stage | HARD_GATE, S3 |

---
**D3 — Standardized Test Requirements**

| Field | Value |
|---|---|
| Description | Whether SAT/ACT/AP or equivalent standardized tests are required |
| Values | `REQUIRED` \| `RECOMMENDED` \| `TEST_OPTIONAL` \| `NOT_REQUIRED`; minimum scores if required |
| Measurement | Official admissions requirements |
| Primary Source | Official admissions pages |
| Reliability | VERY HIGH |
| Match Type | HARD_GATE |
| Student DNA Link | Test scores (student profile, if available) |
| Matching Stage | HARD_GATE |

---
**D4 — Required Application Documents**

| Field | Value |
|---|---|
| Description | Documents required for a complete application |
| Values | Boolean array: `transcript`, `personal_statement`, `letters_of_recommendation`, `cv_resume`, `writing_sample`, `research_proposal`, `portfolio`, `language_test` |
| Measurement | Official application requirements |
| Primary Source | University admissions pages |
| Reliability | VERY HIGH |
| Match Type | HARD_GATE |
| Student DNA Link | M6 (portfolio status, recommendation letters, readiness) |
| Matching Stage | HARD_GATE |

---
**D5 — Portfolio Requirement**

| Field | Value |
|---|---|
| Description | Whether the program requires a portfolio for admission |
| Values | `NONE` \| `OPTIONAL` \| `REQUIRED`; type: `CREATIVE_WORK` \| `RESEARCH` \| `CODE` \| `ACADEMIC_WRITING` \| `MIXED` |
| Measurement | Official admissions requirements |
| Primary Source | University admissions pages |
| Reliability | VERY HIGH |
| Match Type | HARD_GATE |
| Student DNA Link | M6 Portfolio Status |
| Matching Stage | HARD_GATE |

---
**D6 — Interview Requirement**

| Field | Value |
|---|---|
| Description | Whether an interview is required or offered in the admissions process |
| Values | `NONE` \| `OPTIONAL` \| `BY_INVITATION` \| `REQUIRED` |
| Measurement | Official admissions pages, student forum reports |
| Primary Source | Admissions pages, The Student Room, College Confidential |
| Reliability | HIGH |
| Match Type | HARD_GATE |
| Student DNA Link | M6 Interview Readiness |
| Matching Stage | HARD_GATE |

---
**D7 — Application Timeline**

| Field | Value |
|---|---|
| Description | Key admissions deadlines for the upcoming application cycle |
| Values | Structured: `early_decision_deadline`, `regular_deadline`, `rolling_admissions` (boolean), `notification_date` |
| Measurement | Official university admissions calendar |
| Primary Source | University admissions pages |
| Reliability | HIGH — annual refresh required |
| Match Type | HARD_GATE |
| Student DNA Link | M6 Application Timeline |
| Matching Stage | HARD_GATE |

---
**D8 — Conditional Admission**

| Field | Value |
|---|---|
| Description | Whether the university offers conditional admission with pathway programs |
| Values | `AVAILABLE` \| `PARTNER_ONLY` (INTO, Kaplan, Study Group) \| `NOT_OFFERED`; partner programs listed |
| Measurement | Official pages; pathway program databases |
| Primary Source | Admissions pages, INTO/Kaplan/Study Group databases |
| Reliability | HIGH |
| Match Type | ASPIRATION |
| Student DNA Link | Language proficiency (borderline); Academic Profile (borderline) |
| Matching Stage | S3 |

---

### Family P: Student Support DNA

---
**P1 — International Student Services**

| Field | Value |
|---|---|
| Description | Quality and comprehensiveness of dedicated support for international students |
| Values | Float 0–100 |
| Measurement | Named services inventory; student review scores on international experience; QS student experience |
| Primary Source | International office pages, student reviews, QS |
| Reliability | MEDIUM-LOW |
| Match Type | ASPIRATION |
| Student DNA Link | MPQ Transition Safety; Internationality aspiration; first international experience flag |
| Matching Stage | S3 |

---
**P2 — Mental Health & Wellbeing Services**

| Field | Value |
|---|---|
| Description | Availability and accessibility of mental health support |
| Values | Float 0–100. Proxy: counselor-to-student ratio, named programs, 24/7 crisis availability |
| Measurement | University health center pages; student review wellbeing scores |
| Primary Source | University health services, Niche, Times Student Experience |
| Reliability | MEDIUM-LOW |
| Match Type | PREFERENCE |
| Student DNA Link | MPQ Emotional Stability (lower scores → higher benefit from strong support); Transition Safety |
| Matching Stage | S3 |

---
**P3 — Academic Support Services**

| Field | Value |
|---|---|
| Description | Availability of tutoring, writing centers, study skills support, and academic advising |
| Values | Float 0–100 |
| Measurement | Named services; student-to-advisor ratio; writing center availability |
| Primary Source | Academic support center pages, student reviews |
| Reliability | MEDIUM-LOW |
| Match Type | PREFERENCE |
| Student DNA Link | M2 (lower independent learning score → higher benefit); OFFPP Conscientiousness |
| Matching Stage | S3 |

---
**P4 — Career Counseling Quality**

| Field | Value |
|---|---|
| Description | Quality of individual career advising and coaching available to students |
| Values | Float 0–100. Proxy: career advisor ratio, employer event count, interview coaching |
| Measurement | Career center pages, QS Employability Rankings |
| Primary Source | Career center pages, QS Employability |
| Reliability | MEDIUM |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V6 (career urgency); Career Goals specificity |
| Matching Stage | S3 |

---
**P5 — Disability & Accessibility**

| Field | Value |
|---|---|
| Description | Support services for students with disabilities or special learning needs |
| Values | Float 0–100; boolean flags: `learning_differences`, `physical_accessibility`, `assistive_technology` |
| Measurement | Disability services office inventory |
| Primary Source | University disability services pages |
| Reliability | MEDIUM |
| Match Type | HARD_GATE (if declared in student profile) |
| Student DNA Link | Accessibility need (M7 Deal Breakers) |
| Matching Stage | HARD_GATE |

---
**P6 — Turkish Student Community**

| Field | Value |
|---|---|
| Description | (KDDE-specific) Presence of an active Turkish student community or student society |
| Values | `CONFIRMED` (active registered society) \| `REPORTED` (student forum mentions) \| `UNKNOWN` \| `NONE` |
| Measurement | Turkish student union social media; international student forum research |
| Primary Source | Social media, The Student Room, university student union listings |
| Reliability | LOW — requires manual research; KDDE community-sourced data preferred |
| Match Type | PREFERENCE |
| Student DNA Link | M7 Deal Breakers (Turkish community requirement) |
| Matching Stage | S3, S4 |

---

### Family O: Future Outcomes DNA

---
**O1 — Graduate Starting Salary**

| Field | Value |
|---|---|
| Description | Median starting salary of graduates in the relevant field, 12 months post-graduation |
| Values | Float USD/year. Bands: BELOW_MARKET (<$30K), MARKET ($30–55K), ABOVE_MARKET ($55–85K), PREMIUM (>$85K) |
| Measurement | Graduate outcome surveys; QS Graduate Employability; field-adjusted |
| Primary Source | QS Salary Report, PayScale, US BLS (US), HESA (UK), official university stats |
| Reliability | MEDIUM — available for some programs/countries only |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V1 (salary priority); Career Goals; Financial constraints |
| Matching Stage | S1, S3 |

---
**O2 — Employment Rate**

| Field | Value |
|---|---|
| Description | Percentage of graduates in relevant employment within 12 months of graduation |
| Values | Float 0–100 |
| Measurement | Graduate outcomes surveys (institutional or national) |
| Primary Source | QS Employability, Times Employability, HESA, official stats |
| Reliability | MEDIUM |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V1; M3 V6; Career Goals |
| Matching Stage | S1, S3 |

---
**O3 — Further Study Rate**

| Field | Value |
|---|---|
| Description | Percentage of graduates continuing to postgraduate study within 2 years |
| Values | Float 0–100 |
| Measurement | Graduate outcome surveys |
| Primary Source | HESA (UK), institutional surveys, national statistics |
| Reliability | MEDIUM-LOW — consistent in UK; inconsistent elsewhere |
| Match Type | ASPIRATION |
| Student DNA Link | phd_planned; M3 V4 (research aspiration); Research Intensity aspiration |
| Matching Stage | S1, S3 |

---
**O4 — Leadership Outcomes**

| Field | Value |
|---|---|
| Description | Proportion of alumni in leadership positions within 10 years of graduation |
| Values | Float 0–100. Proxy: LinkedIn alumni seniority distribution; Fortune/Forbes alumni count |
| Measurement | LinkedIn alumni data; published alumni achievement databases |
| Primary Source | QS Employer Reputation (partial proxy), LinkedIn |
| Reliability | LOW |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V3 (leadership aspiration); M4-5; RIASEC Enterprising |
| Matching Stage | S1, S3 |

---
**O5 — Career Flexibility**

| Field | Value |
|---|---|
| Description | Diversity of industries and roles graduates enter (vs. single career track) |
| Values | Float 0–100. `NARROW` (single field) \| `BROAD` (multiple sectors) |
| Measurement | Distribution of graduate employment sectors; LinkedIn alumni industry diversity |
| Primary Source | Graduate outcome surveys, LinkedIn |
| Reliability | LOW |
| Match Type | ASPIRATION |
| Student DNA Link | Career flexibility preference (open RIASEC profile); Curriculum Flexibility interest; M3 V3/V4 |
| Matching Stage | S1, S3 |

---
**O6 — Long-term Growth Potential**

| Field | Value |
|---|---|
| Description | 10-year salary trajectory and advancement potential for graduates in the relevant field |
| Values | Float (projected 10yr salary USD); growth multiplier (10yr ÷ starting) |
| Measurement | PayScale 10-year salary data; BLS occupational outlook; field projections |
| Primary Source | PayScale, US BLS, OECD Skills Outlook, LinkedIn Salary Insights |
| Reliability | MEDIUM for US; LOW for most other countries |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V1 (long-term vs starting salary); Career Goals |
| Matching Stage | S1, S3 |

---
**O7 — Employer Prestige Destinations**

| Field | Value |
|---|---|
| Description | Caliber and name recognition of employers who actively recruit from this program |
| Values | Structured list of top employer partners (max 20); prestige tier: `TOP_GLOBAL` \| `REGIONAL_LEADER` \| `NICHE_SPECIALIST` |
| Measurement | University career center employer partner lists; LinkedIn "where alumni work" data |
| Primary Source | Career center pages, LinkedIn |
| Reliability | MEDIUM for large programs; LOW for smaller |
| Match Type | ASPIRATION |
| Student DNA Link | M3 V1 (prestige priority); Career Goals; Internationality (if targeting global firms) |
| Matching Stage | S1, S3 |

---

## Part 3 — Traceability Matrix

Legend: ✅ Yes | ⚠️ Partial / Inferred | ❌ No | 🤖 AI Analysis Required

| ID | Attribute | Direct Measure | Univ. Metadata | Rankings | Curriculum AI | Manual Verify |
|---|---|---|---|---|---|---|
| A1 | Teaching Style | ❌ | ⚠️ | ❌ | ✅ | ⚠️ |
| A2 | Assessment Methods | ❌ | ⚠️ | ❌ | ✅ | ⚠️ |
| A3 | Workload Intensity | ✅ (ECTS) | ✅ | ❌ | ⚠️ | ⚠️ |
| A4 | Mathematics Intensity | ❌ | ⚠️ | ❌ | ✅ | ⚠️ |
| A5 | Writing Intensity | ❌ | ⚠️ | ❌ | ✅ | ⚠️ |
| A6 | Analytical Intensity | ❌ | ⚠️ | ⚠️ (accred.) | ✅ | ⚠️ |
| A7 | Creativity Demand | ❌ | ⚠️ | ❌ | ✅ | ⚠️ |
| A8 | Curriculum Flexibility | ✅ (credit ratio) | ✅ | ❌ | ⚠️ | ⚠️ |
| A9 | Interdisciplinarity | ❌ | ⚠️ | ❌ | 🤖 | ✅ |
| A10 | Language of Instruction | ✅ | ✅ | ✅ | ❌ | ❌ |
| L1 | Class Size / SFR | ✅ (SFR) | ✅ | ✅ | ❌ | ⚠️ |
| L2 | Learning Environment Type | ✅ | ✅ | ❌ | ❌ | ❌ |
| L3 | Independent Learning Demand | ✅ (ECTS) | ✅ | ❌ | ⚠️ | ⚠️ |
| L4 | Collaboration Demand | ❌ | ❌ | ❌ | ✅ | ⚠️ |
| L5 | Presentation Demand | ❌ | ❌ | ❌ | ✅ | ⚠️ |
| L6 | Digital Integration | ❌ | ⚠️ | ❌ | ✅ | ⚠️ |
| L7 | Academic Calendar | ✅ | ✅ | ❌ | ❌ | ❌ |
| C1 | Industry Collaboration | ❌ | ⚠️ | ⚠️ (accred.) | ❌ | ✅ |
| C2 | Internship Integration | ✅ | ✅ | ❌ | ❌ | ⚠️ |
| C3 | Graduate Employability Rate | ✅ | ✅ | ✅ | ❌ | ⚠️ |
| C4 | Career Services Quality | ❌ | ⚠️ | ✅ | ❌ | ⚠️ |
| C5 | Alumni Network Strength | ❌ | ❌ | ✅ | ❌ | ⚠️ (LinkedIn) |
| C6 | Leadership Development | ❌ | ⚠️ | ❌ | ❌ | ✅ |
| R1 | Research Intensity | ❌ | ❌ | ✅ | ❌ | ❌ |
| R2 | Undergraduate Research Access | ❌ | ⚠️ | ❌ | ❌ | ✅ |
| R3 | Innovation Ecosystem | ❌ | ⚠️ | ✅ | ❌ | ⚠️ |
| R4 | Entrepreneurship Infrastructure | ❌ | ⚠️ | ⚠️ | ❌ | ✅ |
| R5 | Faculty Research Profile | ❌ | ⚠️ | ✅ | 🤖 | ⚠️ |
| R6 | PhD Pipeline | ✅ | ✅ | ❌ | ❌ | ⚠️ |
| I1 | International Student Ratio | ✅ | ✅ | ✅ | ❌ | ❌ |
| I2 | English Language Requirement | ✅ | ✅ | ❌ | ❌ | ❌ |
| I3 | Exchange Programs | ⚠️ | ✅ | ⚠️ | ❌ | ⚠️ |
| I4 | Global Employer Recognition | ❌ | ❌ | ✅ | ❌ | ❌ |
| I5 | Post-Study Work Eligibility | ✅ (policy) | ❌ | ❌ | ❌ | ✅ (annual) |
| I6 | Multicultural Environment | ❌ | ⚠️ | ⚠️ | ❌ | ✅ |
| I7 | Program Language Flexibility | ✅ | ✅ | ❌ | ❌ | ❌ |
| S1 | Campus Setting | ✅ (geo) | ✅ | ❌ | ❌ | ❌ |
| S2 | Accommodation Availability | ✅ | ✅ | ❌ | ❌ | ⚠️ |
| S3 | Religious & Cultural Facilities | ❌ | ⚠️ | ❌ | ❌ | ✅ |
| S4 | Sports & Wellbeing | ❌ | ⚠️ | ❌ | ❌ | ⚠️ |
| S5 | Safety Score | ✅ (Numbeo) | ❌ | ❌ | ❌ | ⚠️ |
| S6 | Social Environment | ❌ | ❌ | ⚠️ | ❌ | ⚠️ (reviews) |
| S7 | Food & Dietary Options | ❌ | ⚠️ | ❌ | ❌ | ✅ |
| F1 | Total Annual Cost | ✅ | ✅ | ❌ | ❌ | ⚠️ (living) |
| F2 | Scholarship Availability | ⚠️ | ✅ | ❌ | ❌ | ⚠️ |
| F3 | Return on Investment | ❌ | ❌ | ✅ | ❌ | ❌ |
| F4 | Part-time Work | ✅ (policy) | ❌ | ❌ | ❌ | ✅ (market) |
| F5 | Financial Aid Accessibility | ❌ | ⚠️ | ❌ | ❌ | ✅ |
| D1 | Selectivity | ✅ | ✅ | ✅ | ❌ | ❌ |
| D2 | Academic Requirements | ✅ | ✅ | ❌ | ❌ | ❌ |
| D3 | Standardized Tests | ✅ | ✅ | ❌ | ❌ | ❌ |
| D4 | Required Documents | ✅ | ✅ | ❌ | ❌ | ❌ |
| D5 | Portfolio Requirement | ✅ | ✅ | ❌ | ❌ | ❌ |
| D6 | Interview Requirement | ✅ | ✅ | ❌ | ❌ | ❌ |
| D7 | Application Timeline | ✅ | ✅ | ❌ | ❌ | ⚠️ (annual) |
| D8 | Conditional Admission | ✅ | ✅ | ❌ | ❌ | ❌ |
| P1 | International Student Services | ❌ | ⚠️ | ⚠️ | ❌ | ✅ |
| P2 | Mental Health Services | ❌ | ⚠️ | ⚠️ | ❌ | ✅ |
| P3 | Academic Support | ❌ | ⚠️ | ❌ | ❌ | ✅ |
| P4 | Career Counseling | ❌ | ⚠️ | ✅ | ❌ | ⚠️ |
| P5 | Disability & Accessibility | ❌ | ⚠️ | ❌ | ❌ | ✅ |
| P6 | Turkish Community | ❌ | ❌ | ❌ | ❌ | ✅ (KDDE) |
| O1 | Graduate Starting Salary | ⚠️ | ⚠️ | ✅ | ❌ | ❌ |
| O2 | Employment Rate | ✅ | ✅ | ✅ | ❌ | ❌ |
| O3 | Further Study Rate | ✅ | ✅ | ❌ | ❌ | ❌ |
| O4 | Leadership Outcomes | ❌ | ❌ | ⚠️ | ❌ | ⚠️ (LinkedIn) |
| O5 | Career Flexibility | ❌ | ⚠️ | ❌ | ❌ | ⚠️ (LinkedIn) |
| O6 | Long-term Growth | ❌ | ❌ | ⚠️ | ❌ | ⚠️ |
| O7 | Employer Prestige | ❌ | ⚠️ | ✅ | ❌ | ⚠️ |

---

## Part 4 — Student DNA Mapping

For every O-DNA attribute, the Student DNA dimension that drives the comparison is listed with the direction and why.

| O-DNA Attribute | Student DNA Dimension | Direction | Why |
|---|---|---|---|
| A1 Teaching Style | Teaching Style Pref (M1-1, M1-2) | ALIGN | Direct mirror: student prefers project-based → reward project-based programs |
| A2 Assessment Methods | Assessment Style Pref (M1-5, M1-6) | ALIGN | Direct mirror: student prefers portfolio → reward portfolio programs |
| A3 Workload Intensity | Conscientiousness (OFFPP G); MPQ Flexibility | CAPABILITY | High-C student handles high workload; low-C + low-Flex = risk |
| A4 Mathematics Intensity | RIASEC I+C; GPA (math proxy); M3 V8 | CAPABILITY | Analytical students thrive in high-math; analytical score from M3 confirms |
| A5 Writing Intensity | RIASEC A; Writing experience (M5-2); M3 V8 | CAPABILITY + ASPIRATION | Creative/writing-aspiring students match high writing demand |
| A6 Analytical Intensity | RIASEC I+C; OFFPP Openness (complexity); M5-2 | CAPABILITY | Investigative + Openness → comfort with abstract problem-solving |
| A7 Creativity Demand | RIASEC A; OFFPP Openness; M5-1 Creative | CAPABILITY + PREFERENCE | Creative experiences (M5-1) are direct evidence of capability |
| A8 Curriculum Flexibility | OFFPP Openness; multi-code RIASEC | PREFERENCE | High-Openness students value optionality; undecided students need flexibility |
| A9 Interdisciplinarity | OFFPP Openness (Q1c); AI career signals | ASPIRATION | "Farklı alanlardan fikirleri bir araya getirmeyi severim" maps directly |
| A10 Language of Instruction | Language proficiency scores | HARD_GATE | Student must meet or exceed program language requirement |
| L1 Class Size | M1-2; RIASEC S; Extraversion (OFFPP) | PREFERENCE | Social/extraverted students align with seminar; introverted with large lecture |
| L2 Learning Environment | M1 structure/collaboration; M7 Deal Breakers | PREFERENCE + GATE | Explicit student preference from M1 + hard filter from M7 |
| L3 Independent Learning | M2 Independent Learning Score; Conscientiousness | CAPABILITY | Low M2 → student struggles with autonomous programs; penalize mismatch |
| L4 Collaboration Demand | M1-4; RIASEC S; Extraversion | PREFERENCE + CAPABILITY | Students with low collaboration preference are penalized by forced groupwork |
| L5 Presentation Demand | Extraversion; RIASEC E+S; M5-1 (performance) | CAPABILITY | Low SocialBoldness + high presentation demand = risk flag |
| L6 Digital Integration | RIASEC R+C; M5-2 (coding); career signals | ASPIRATION | Students with coding/data experience or tech career goals prefer tech-native |
| L7 Academic Calendar | Lifestyle preferences; M6 timeline | PREFERENCE | Application urgency and lifestyle fit inform calendar preference |
| C1 Industry Collaboration | M3 V5; M4-2; Career Values | ASPIRATION | Student explicitly values industry experience → reward embedded industry programs |
| C2 Internship Integration | M3 V5; M4-2; M6 Timeline | ASPIRATION | Embedded co-ops add 1–2 years; students with urgency may deprioritize |
| C3 Graduate Employability | M3 V1 (career priority); Career Goals | ASPIRATION | Students with high career-outcomes priority → reward high employment rate |
| C4 Career Services | M3 V6 (urgency); Career Goals clarity | ASPIRATION | Career-urgent students benefit from strong services |
| C5 Alumni Network | Long-term career vision; Internationality | ASPIRATION | Students with international career goals need global alumni density |
| C6 Leadership Development | M3 V3; M4-5; RIASEC E | ASPIRATION | Leadership-aspiring students need structured development pathways |
| R1 Research Intensity | M3 V4; M4-3; phd_planned; RIASEC I | ASPIRATION | PhD-planning students must be in high-research environments |
| R2 Undergraduate Research | M4-3; phd_planned; RIASEC I | ASPIRATION | Direct match: research-aspiring students need accessible research |
| R3 Innovation Ecosystem | M3 V2; M4-1; M4-3; RIASEC I+A | ASPIRATION | Students combining innovation + research aspiration benefit most |
| R4 Entrepreneurship Infra. | M3 V2; M4-1; Career Values | ASPIRATION | Startup-aspiring student (M3 V2 = risk/startup) must have incubator |
| R5 Faculty Research Profile | phd_planned; specific career signals (AI) | ASPIRATION | PhD students need faculty in their target research domain |
| R6 PhD Pipeline | phd_planned; M3 V4 | ASPIRATION | PhD-planning students should see strong postgrad continuation rates |
| I1 International Ratio | M4-4; MPQ CE; Internationality aspiration | PREFERENCE | International campus priority from M4-4 maps directly |
| I2 English Requirement | Language proficiency scores | HARD_GATE | Binary: student's IELTS/TOEFL must meet minimum |
| I3 Exchange Programs | M3 V7; M4-4; MPQ CE; MPQ Flexibility | ASPIRATION | International career aspiration → reward Erasmus/bilateral access |
| I4 Global Employer Recognition | M3 V7; Internationality; Career Goals | ASPIRATION | International career students need globally recognized degrees |
| I5 Post-Study Work | M3 V7; M7 Deal Breakers (visa) | HARD_GATE + ASPIRATION | If international career is required, weak work permit = penalty |
| I6 Multicultural Environment | MPQ CE; MPQ SI; M4-4 | PREFERENCE | High Cultural Empathy → thrives in diverse environments |
| I7 Program Language Flex | Language proficiency; Internationality | HARD_GATE | Student who cannot speak local language needs English-complete program |
| S1 Campus Setting | M4 Lifestyle; M7 Deal Breakers | PREFERENCE | Urban preference or lifestyle needs drive city vs campus-town split |
| S2 Accommodation | M7 Deal Breakers (accommodation) | GATE + PREFERENCE | Students requiring guaranteed accommodation: hard filter |
| S3 Religious & Cultural | M7 Deal Breakers (halal, prayer, etc.) | HARD_GATE | Explicit hard filters from M7 |
| S4 Sports & Wellbeing | Lifestyle preferences; M7 | PREFERENCE | Low MPQ Emotional Stability → wellbeing infrastructure is more important |
| S5 Safety Score | Lifestyle preferences; M7 | PREFERENCE + GATE | Safety-sensitive students or families; explicit M7 hard filter |
| S6 Social Environment | RIASEC S; Extraversion; MPQ SI | PREFERENCE | High-social students in low-social environments have reduced wellbeing |
| S7 Food & Dietary | M7 Deal Breakers (dietary) | HARD_GATE | Halal/kosher/vegan requirements from M7 |
| F1 Total Annual Cost | Budget ceiling (student-declared); M7 | HARD_GATE | Exceeding budget ceiling → program excluded |
| F2 Scholarship Availability | Financial constraints; scholarship interest | ASPIRATION | Scholarship-needed students benefit from high availability |
| F3 ROI | M3 V1 (salary priority); Financial constraints | ASPIRATION | Salary-prioritizing students weight ROI heavily |
| F4 Part-time Work | Financial constraints; budget ceiling | ASPIRATION | Students who need to supplement income need permissive work rights |
| F5 Financial Aid Accessibility | M6 Application Readiness | PREFERENCE | Ready students benefit from transparent, streamlined processes |
| D1 Selectivity | Academic Profile; GPA | HARD_GATE | Admission probability gate: if predicted acceptance < 5%, flag as reach |
| D2 Academic Requirements | GPA (converted) | HARD_GATE | Student must meet or approach minimum GPA |
| D3 Standardized Tests | Test scores (if available) | HARD_GATE | Student must meet test requirements |
| D4 Required Documents | M6 Readiness (recommendation letters, etc.) | HARD_GATE | Student must have required documents |
| D5 Portfolio Requirement | M6 Portfolio Status | HARD_GATE | If required and student has none → flag as barrier |
| D6 Interview Requirement | M6 Interview Readiness | HARD_GATE | Interview-required program + unprepared student = risk flag |
| D7 Application Timeline | M6 Application Timeline | HARD_GATE | Program deadline must fall within student's planning horizon |
| D8 Conditional Admission | Language proficiency; Academic Profile | ASPIRATION | Borderline students benefit from conditional pathways |
| P1 International Services | MPQ Transition Safety; first intl. experience | ASPIRATION | Low Transition Safety → weight international support more heavily |
| P2 Mental Health Services | MPQ Emotional Stability (inverse) | PREFERENCE | Lower Emotional Stability → wellbeing infrastructure matters more |
| P3 Academic Support | M2 (inverse); Conscientiousness | PREFERENCE | Low independent learning → strong support services are compensatory |
| P4 Career Counseling | M3 V6; Career Goals specificity | ASPIRATION | Undecided students benefit more from active career counseling |
| P5 Disability & Access | Accessibility need (M7) | HARD_GATE | If declared, non-accessible programs are excluded |
| P6 Turkish Community | M7 Deal Breakers (Turkish community) | PREFERENCE | Explicitly requested by student in M7 |
| O1 Graduate Salary | M3 V1; Career Goals; Financial constraints | ASPIRATION | Students prioritizing salary match salary-optimized programs |
| O2 Employment Rate | M3 V1; M3 V6; Career Goals | ASPIRATION | Career-urgent students prioritize fast employment |
| O3 Further Study Rate | phd_planned; M3 V4 | ASPIRATION | PhD-planning students check that undergrads go on to good programs |
| O4 Leadership Outcomes | M3 V3; M4-5; RIASEC E | ASPIRATION | Leadership-aspiring students value programs that produce leaders |
| O5 Career Flexibility | Open RIASEC; M3 V3/V4 | ASPIRATION | Undecided students benefit from programs with flexible career outputs |
| O6 Long-term Growth | M3 V1 (10yr priority) | ASPIRATION | Some students explicitly prioritize growth over starting salary |
| O7 Employer Prestige | M3 V1; Career Goals; Internationality | ASPIRATION | Prestige-oriented students match programs with top employer pipelines |

---

## Part 5 — Matching Engine Contribution

### Stage Architecture

```
HARD_GATES (pre-scoring, binary):
  A10, I2, I5, I7, L2, F1, D1, D2, D3, D4, D5, D6, D7,
  S2 (if required), S3, S5 (if explicit), S7 (if required), P5 (if declared)
  → Failing any hard gate removes the program from the candidate set entirely

S_DNA STAGE (Academic + Learning Experience match):
  Attributes: A1, A2, A3, A4, A5, A6, A7, A8, A9, L1, L3, L4, L5
  Weight: 0.18 of total composite score

S1 CAREER MATCH:
  Attributes: C1, C2, C3, C5, O1, O2, O7, R1, R5, A4 (math for quant careers)
  Weight: 0.18 (reduced from 0.25 to accommodate S_DNA)
  Sub-weights: Personality 0.25 | Interests 0.30 | Skills 0.20 | Motivation 0.15 | Industry 0.10

S2 MAJOR SYLLABUS (disabled, reserved):
  Attributes: A1-A9, L3-L5 when re-enabled
  Weight: 0.00 (MVP)

S3 UNIVERSITY MATCH:
  Attributes: D1, D2, F1, F2, F3, F5, I1, I3, I4, C3, C4, C6, R3, R4, P1, P2, P3, P4, S2, S6
  Weight: 0.38 (reduced from 0.42)
  Sub-weights: Admission Probability 0.25 | Program Quality 0.25 | Financial Fit 0.20 | Cultural Fit 0.15 | Lifestyle Fit 0.15

S4 CITY MATCH:
  Attributes: S1, S5, S6, F4, I6, P6
  Weight: 0.13

S5 COUNTRY MATCH:
  Attributes: I5, I7, A10, F4 (policy-level), O1 (country salary norms)
  Weight: 0.11 (reduced from 0.20)

COMPOSITE:
  M = 0.18·S_DNA + 0.18·S1 + 0.00·S2 + 0.38·S3 + 0.13·S4 + 0.11·S5 + ε(confidence_penalty)
```

### Confidence Penalty Rule
When a program has average attribute confidence < 0.50, apply a penalty: multiply the program's composite score by (0.80 + 0.20 × avg_confidence). This prevents poorly-documented programs from ranking above well-documented ones of similar quality.

### Hard Gate vs. Soft Preference Decision Rules

| Condition | Rule | Effect |
|---|---|---|
| Student budget < F1 total cost | HARD_GATE | Exclude |
| Student IELTS < I2 minimum | HARD_GATE | Exclude |
| D1 Selectivity tier = ELITE and student GPA < 3.7 | Soft (reach flag) | Show with "REACH" label |
| M7 Deal Breaker violated | HARD_GATE | Exclude |
| O-DNA attribute UNKNOWN | No penalty | Weight set to 0 for that attribute only |

---

## Part 6 — Evidence & Explainability Architecture

### Explanation Template Structure

Every attribute that contributes to a recommendation generates a structured evidence block:

```json
{
  "attribute_id": "A1",
  "attribute_name": "Teaching Style",
  "program_value": "PROJECT_BASED",
  "student_value": "PROJECT_BASED",
  "match_direction": "ALIGN",
  "match_score": 1.00,
  "confidence": 0.72,
  "explanation_template": "{program} primarily uses {program_value} learning. Based on your assessment, you prefer {student_value}. This is a strong match.",
  "student_explanation": "Bu program ağırlıklı olarak proje tabanlı öğrenme kullanıyor. Sen M1 değerlendirmesinde proje odaklı çalışmayı tercih ettiğini belirttirdin. Bu, güçlü bir uyum.",
  "report_label": "Teaching Style: ✅ Strong Match (Project-Based)",
  "confidence_label": "Based on curriculum analysis"
}
```

### Explainability Tiers

| Tier | Condition | Student-Facing Language |
|---|---|---|
| VERIFIED | Confidence ≥ 0.85, official source | "Confirmed by the university." |
| INFERRED | Confidence 0.60–0.84, AI or ranking | "Based on our analysis of the curriculum." |
| ESTIMATED | Confidence 0.40–0.59, proxy | "Estimated based on similar programs in this field." |
| UNAVAILABLE | Confidence < 0.40 | "We don't have enough data on this. [Flag for manual review]" |

### Report Section: Match Rationale

Each recommendation report includes a "Why This Program" section with:
1. **Top 3 match drivers** — the 3 attributes with highest individual match contribution
2. **Watch out flags** — attributes with demand > capability or DEMAND_MISMATCH
3. **Evidence quality** — overall confidence badge (HIGH / MEDIUM / LOW)
4. **Explainability chain** — ordered from most to least confident

### Narrative Generation Rules

Narratives are generated from templates, not from free-form language models, to ensure reproducibility:

- Match driver narrative: `"[Program_name]'in [attribute_name]i, [student_value]e göre seninle güçlü bir uyum gösteriyor. [Evidence]."`
- Mismatch narrative: `"[Program_name] [high_demand] düzeyinde [attribute] gerektiriyor. Değerlendirmene göre, bunu destekleyecek [low_capability] düzeyinde bir temel var. Bu bir risk faktörü."`
- Missing data narrative: `"Bu program hakkında [attribute_name] verisine ulaşamadık. Karar vermeden önce doğrudan üniversiteyle iletişime geçmeni öneririz."`

---

## Part 7 — Global Scalability Strategy

### Institution Type Coverage

Opportunity DNA is designed to be universal. The following table shows how each DNA family applies across institution types:

| DNA Family | Research Univ | Liberal Arts | Tech Univ | Community College | Online | Bootcamp | Dual Education | Vocational |
|---|---|---|---|---|---|---|---|---|
| Academic (A) | Full | Full | Full | Partial | Partial | Partial | Full | Partial |
| Learning Exp (L) | Full | Full | Full | Full | Full | Partial | Full | Full |
| Career/Industry (C) | Full | Full | Full | Full | Full | Full | Full | Full |
| Research (R) | Full | Partial | Full | None | None | None | Partial | None |
| International (I) | Full | Partial | Full | Limited | Limited | None | Limited | Limited |
| Campus/Lifestyle (S) | Full | Full | Full | Partial | None | None | Partial | Partial |
| Financial (F) | Full | Full | Full | Full | Full | Full | Full | Full |
| Admissions (D) | Full | Full | Full | Partial | Partial | Partial | Full | Full |
| Student Support (P) | Full | Full | Full | Partial | Limited | None | Partial | Partial |
| Future Outcomes (O) | Full | Full | Full | Full | Full | Full | Full | Full |

### Null Handling Rules

For institution types where a family is "None" or "Limited":
- Store `null` for the attribute value
- Set confidence = 0.00
- Weight = 0 in matching (attribute excluded)
- Explanation: "Not applicable for this institution type."

### Scalability Design Rules

1. **No field requires subjective labeling.** All values are either objective measurements, structured categories, or float scores derived from defined formulas.
2. **No field is country-specific** except where country is the explicit unit (I5 Post-Study Work). All financial data is converted to USD equivalent. All GPA data is converted to 4.0 scale using KDDE's published conversion table.
3. **AI inference provides a floor, not a ceiling.** A program with only AI-inferred attributes receives a low-confidence score. As real data is ingested, confidence rises and scores improve automatically.
4. **Field defaults by institution type.** When a new institution is added, its DNA is pre-populated with field defaults for its type. All defaults carry confidence = 0.30 (LOW) until overridden by real data.
5. **Schema is additive, not version-locked.** New attributes can be added to any family by adding a new key. Existing attributes are never removed; they are deprecated with `deprecated: true` and weight set to 0.

---

## Part 8 — Metadata Architecture

### Storage Schema (per program)

```json
{
  "opportunity_id": "UUID",
  "institution_id": "UUID",
  "program_id": "UUID",
  "program_name": "string",
  "institution_name": "string",
  "country_code": "ISO 3166-1 alpha-2",
  "city": "string",
  "field_of_study": "string (ISCED-F taxonomy)",
  "degree_level": "BACHELOR | MASTER | ASSOCIATE | DIPLOMA | CERTIFICATE | BOOTCAMP",
  "duration_years": "float",
  "institution_type": "RESEARCH_UNIVERSITY | LIBERAL_ARTS | TECHNICAL | COMMUNITY_COLLEGE | ONLINE | BOOTCAMP | DUAL | VOCATIONAL",
  "dna_version": "2.0",
  "last_updated": "ISO 8601",
  "confidence_overall": "float 0–1",
  "dna": {
    "academic": {
      "teaching_style":             { "value": "PROJECT_BASED", "confidence": 0.72, "source": "AI_INFERRED", "source_url": "...", "last_verified": "2026-01-15", "notes": "" },
      "assessment_methods":         { "value": "CONTINUOUS",    "confidence": 0.68, "source": "AI_INFERRED", ... },
      "workload_intensity":         { "value": 72.5,            "confidence": 0.85, "source": "OFFICIAL",    ... },
      "mathematics_intensity":      { "value": 85.0,            "confidence": 0.90, "source": "COMPUTED",    ... },
      "writing_intensity":          { "value": 45.0,            "confidence": 0.65, "source": "AI_INFERRED", ... },
      "analytical_intensity":       { "value": 78.0,            "confidence": 0.70, "source": "RANKING",     ... },
      "creativity_demand":          { "value": 30.0,            "confidence": 0.55, "source": "AI_INFERRED", ... },
      "curriculum_flexibility":     { "value": 60.0,            "confidence": 0.80, "source": "OFFICIAL",    ... },
      "interdisciplinarity":        { "value": 55.0,            "confidence": 0.45, "source": "AI_INFERRED", ... },
      "language_of_instruction":    { "value": "ENGLISH_ONLY",  "confidence": 1.00, "source": "OFFICIAL",    ... }
    },
    "learning_experience": { ... },
    "career_industry": { ... },
    "research_innovation": { ... },
    "international": { ... },
    "campus_lifestyle": { ... },
    "financial": { ... },
    "admissions": { ... },
    "student_support": { ... },
    "future_outcomes": { ... }
  },
  "inference_log": [
    {
      "attribute": "A1",
      "inference_run": "2026-01-15T10:00:00Z",
      "model": "claude-haiku-4-5",
      "input_sources": ["syllabus_url_1", "program_description_url"],
      "output_value": "PROJECT_BASED",
      "output_confidence": 0.72,
      "human_override": false
    }
  ],
  "data_quality_flags": [
    { "attribute": "C4", "flag": "LOW_CONFIDENCE", "action": "MANUAL_REVIEW_NEEDED" }
  ]
}
```

### Metadata Categories

**Static Metadata** (changes ≤ once per year, verified annually)
`institution_type`, `country_code`, `city`, `field_of_study`, `degree_level`, `duration_years`, `A10`, `I5`, `I7`, `S1`, `L2`, `D3`, `D4`, `D5`, `D6`, `A1`, `A2`, `A8`

**Dynamic Metadata** (changes each cycle, verified each application season)
`D1` (acceptance rate), `D2` (GPA requirements), `D7` (deadlines), `F1` (tuition), `F2` (scholarship), `I2` (language minimums)

**AI-Generated Metadata** (produced by KDDE inference pipeline, regenerated when source material updates)
`A4`, `A5`, `A6`, `A7`, `A9`, `L3`, `L4`, `L5`, `L6`, `R5`, `I6`, `C1`, `S6`

**Student-Generated Metadata** (contributed by KDDE students and alumni after enrollment)
`P6` (Turkish community), `S3` (religious facilities), `S7` (food options), `S5` (safety perception), `P1`–`P3` (support service reviews)

**Verified Metadata** (manually confirmed by KDDE team)
Any attribute with source = `MANUAL`; updated on rolling basis; takes precedence over all other sources for the same attribute

### Field Specification (All 69 Attributes)

| ID | JSON Key | Data Type | Required | Refresh Freq | Confidence Tier |
|---|---|---|---|---|---|
| A1 | `teaching_style` | enum | Optional | Annual | MEDIUM |
| A2 | `assessment_methods` | enum | Optional | Annual | MEDIUM |
| A3 | `workload_intensity` | float | Optional | Annual | HIGH |
| A4 | `mathematics_intensity` | float | Optional | Annual | MEDIUM |
| A5 | `writing_intensity` | float | Optional | Annual | MEDIUM |
| A6 | `analytical_intensity` | float | Optional | Annual | MEDIUM |
| A7 | `creativity_demand` | float | Optional | Annual | MEDIUM |
| A8 | `curriculum_flexibility` | float | Optional | Annual | MEDIUM |
| A9 | `interdisciplinarity` | float | Optional | Annual | LOW |
| A10 | `language_of_instruction` | enum | Required | Static | VERY_HIGH |
| L1 | `class_size_band` | enum + int | Optional | Annual | HIGH |
| L2 | `learning_environment_type` | enum | Required | Static | VERY_HIGH |
| L3 | `independent_learning_demand` | float | Optional | Annual | MEDIUM |
| L4 | `collaboration_demand` | float | Optional | Annual | MEDIUM |
| L5 | `presentation_demand` | float | Optional | Annual | MEDIUM |
| L6 | `digital_integration` | float | Optional | Annual | MEDIUM |
| L7 | `academic_calendar` | enum | Required | Static | VERY_HIGH |
| C1 | `industry_collaboration_intensity` | float | Optional | Annual | MEDIUM |
| C2 | `internship_integration` | enum | Optional | Annual | HIGH |
| C3 | `graduate_employability_rate` | float | Optional | Annual | MEDIUM |
| C4 | `career_services_quality` | float | Optional | Annual | MEDIUM |
| C5 | `alumni_network_strength` | float | Optional | Annual | MEDIUM |
| C6 | `leadership_development` | float | Optional | Annual | LOW |
| R1 | `research_intensity` | float | Optional | Annual | HIGH |
| R2 | `undergraduate_research_access` | enum | Optional | Annual | MEDIUM |
| R3 | `innovation_ecosystem` | float | Optional | Annual | MEDIUM |
| R4 | `entrepreneurship_infrastructure` | float | Optional | Annual | MEDIUM |
| R5 | `faculty_research_profile` | object (tags + score) | Optional | Annual | MEDIUM |
| R6 | `phd_pipeline_rate` | float + list | Optional | Annual | MEDIUM |
| I1 | `international_student_ratio` | float | Optional | Annual | HIGH |
| I2 | `english_language_requirement` | object (IELTS, TOEFL, DET) | Required | Annual | VERY_HIGH |
| I3 | `exchange_program_availability` | float | Optional | Annual | MEDIUM |
| I4 | `global_employer_recognition` | float | Optional | Annual | MEDIUM |
| I5 | `post_study_work_eligibility` | enum | Required | Annual | HIGH |
| I6 | `multicultural_environment` | float | Optional | Annual | LOW |
| I7 | `program_language_flexibility` | enum | Required | Static | HIGH |
| S1 | `campus_setting` | enum | Required | Static | VERY_HIGH |
| S2 | `accommodation_availability` | enum + float | Optional | Annual | HIGH |
| S3 | `religious_cultural_facilities` | object (booleans) | Optional | Manual | MEDIUM |
| S4 | `sports_wellbeing_score` | float | Optional | Annual | MEDIUM |
| S5 | `safety_score` | float | Optional | Annual | MEDIUM |
| S6 | `social_environment_score` | float | Optional | Annual | LOW |
| S7 | `food_dietary_options` | object (booleans) + float | Optional | Manual | MEDIUM |
| F1 | `total_annual_cost_usd` | float | Required | Annual | HIGH |
| F2 | `scholarship_availability` | enum + float | Optional | Annual | MEDIUM |
| F3 | `return_on_investment_score` | float | Optional | Annual | LOW |
| F4 | `part_time_work_eligibility` | enum + float | Optional | Annual | HIGH |
| F5 | `financial_aid_accessibility` | float | Optional | Manual | LOW |
| D1 | `selectivity_score` | float + enum | Optional | Annual | MEDIUM |
| D2 | `gpa_requirement_min` | float (4.0 scale) | Optional | Annual | HIGH |
| D3 | `standardized_test_requirement` | enum + object | Optional | Annual | VERY_HIGH |
| D4 | `required_documents` | object (booleans) | Required | Annual | VERY_HIGH |
| D5 | `portfolio_requirement` | enum + string | Required | Annual | VERY_HIGH |
| D6 | `interview_requirement` | enum | Required | Annual | HIGH |
| D7 | `application_timeline` | object (dates) | Required | Annual | HIGH |
| D8 | `conditional_admission` | enum + list | Optional | Annual | HIGH |
| P1 | `international_student_services` | float | Optional | Manual | LOW |
| P2 | `mental_health_services` | float | Optional | Manual | LOW |
| P3 | `academic_support_services` | float | Optional | Manual | LOW |
| P4 | `career_counseling_quality` | float | Optional | Annual | MEDIUM |
| P5 | `disability_accessibility` | object (booleans) + float | Optional | Manual | MEDIUM |
| P6 | `turkish_student_community` | enum | Optional | Student | LOW |
| O1 | `graduate_starting_salary_usd` | float | Optional | Annual | MEDIUM |
| O2 | `employment_rate_12mo` | float | Optional | Annual | MEDIUM |
| O3 | `further_study_rate` | float | Optional | Annual | MEDIUM |
| O4 | `leadership_outcomes_score` | float | Optional | Annual | LOW |
| O5 | `career_flexibility_score` | float | Optional | Annual | LOW |
| O6 | `long_term_growth_multiplier` | float | Optional | Annual | LOW |
| O7 | `employer_prestige_destinations` | list + enum | Optional | Annual | MEDIUM |

---

## Part 9 — Confidence Architecture

### Confidence Model

Every attribute has a `confidence` float in [0.00, 1.00] computed as:

```
confidence = source_base × freshness_factor × completeness_multiplier × verification_bonus
```

**Source Base Values:**

| Source Type | Base Confidence |
|---|---|
| OFFICIAL (university website, accreditation body) | 0.90 |
| RANKING (QS, Times, ARWU, CWTS) | 0.80 |
| MANUAL (KDDE team verification) | 0.88 |
| COMPUTED (derived from verified attributes via defined formula) | 0.75 |
| STUDENT_REPORT (KDDE student/alumni review, aggregate >5 responses) | 0.70 |
| AI_INFERRED (AI analysis of syllabi, program pages) | 0.55 |
| STUDENT_REPORT_SINGLE (1–4 responses) | 0.45 |
| AI_INFERRED_WEAK (indirect inference) | 0.40 |
| PROXY (field-level default for institution type) | 0.30 |
| UNKNOWN | 0.00 |

**Freshness Factor:**

| Data Age | Factor |
|---|---|
| < 6 months | 1.00 |
| 6–12 months | 0.97 |
| 1–2 years | 0.90 |
| 2–3 years | 0.80 |
| 3–5 years | 0.65 |
| > 5 years | 0.40 |

**Completeness Multiplier (multiple sources for same attribute):**

| Sources | Multiplier |
|---|---|
| 1 source | 1.00 |
| 2 sources agree | 1.12 |
| 3+ sources agree | 1.20 |
| 2+ sources disagree | 0.75 (flag for review) |

**Verification Bonus:** +0.05 if a KDDE team member has manually confirmed the value within 12 months (capped at 1.00)

### Confidence Impact on Matching

| Program Avg Confidence | Effect on Score |
|---|---|
| ≥ 0.80 | Full score |
| 0.65–0.79 | Score × 0.97 |
| 0.50–0.64 | Score × 0.93 |
| 0.35–0.49 | Score × 0.87 |
| < 0.35 | Score × 0.75; shown with "Limited Data" badge |

### Minimum Confidence Rules per Matching Stage

| Stage | Minimum Attribute Confidence to Count | If Below |
|---|---|---|
| HARD_GATE | 0.70 | Gate not triggered (treat as UNKNOWN → exclude gate) |
| S_DNA | 0.50 | Attribute weight = 0 for this program |
| S1, S3, S4, S5 | 0.40 | Attribute weight = 0; replaced by stage-level default |

### Confidence Dashboard (Counselor View)

Each program's O-DNA profile includes a completeness summary:

```
Completeness Score = (Σ confidence_i for all 69 attributes) / 69

Coverage Bands:
  HIGH_QUALITY:  Completeness ≥ 0.70 — shown with full match detail
  MEDIUM:        Completeness 0.50–0.69 — shown with "Some data estimated" badge
  SPARSE:        Completeness 0.30–0.49 — shown with "Limited data" badge
  INSUFFICIENT:  Completeness < 0.30 — excluded from recommendations; queued for data collection
```

---

## Part 10 — Future AI Layer

### Opportunity DNA as Shared Knowledge Layer

Every platform component reads from the canonical O-DNA object. No component re-derives values that O-DNA already provides.

```
┌────────────────────────────────────────────────────────────────┐
│                    OPPORTUNITY DNA (Canonical Store)            │
│    69 attributes × confidence × source × inference_log         │
└──────────────────────────┬─────────────────────────────────────┘
                           │ Read (never write)
          ┌────────────────┼──────────────────────────┐
          │                │                          │
    ┌─────▼──────┐  ┌──────▼─────┐  ┌────────────────▼──────────┐
    │  Matching  │  │  Recommend.│  │   Decision Dashboard       │
    │  Engine    │  │  Engine    │  │   Opportunity Simulator    │
    │  (scores)  │  │  (narrativ)│  │   University Comparison    │
    └────────────┘  └────────────┘  └───────────────────────────┘
          │                │
    ┌─────▼──────┐  ┌──────▼──────┐
    │  PDF Report│  │  AI Advisor │
    │  Generator │  │  (future)   │
    └────────────┘  └─────────────┘
                          │
                    ┌─────▼──────────┐
                    │  Counselor     │
                    │  Dashboard     │
                    └────────────────┘
```

### Component Interface Contracts

**Matching Engine** reads: all 69 attributes, confidence values, program-level completeness score
**Recommendation Engine** reads: top match drivers, evidence blocks, explanation templates, confidence labels
**Decision Dashboard** reads: all 69 attributes, student DNA mirror values, match scores per attribute
**Opportunity Simulator** reads: all 69 attributes + change simulation (what if this attribute were different?)
**University Comparison** reads: side-by-side O-DNA values for 2–4 programs, delta calculations
**PDF Report** reads: top 5 match drivers, deal breaker flags, evidence quality tier, student-facing narratives
**AI Education Advisor** reads: full O-DNA object as context; student DNA object as context; writes only to student_narrative (personal response), never to O-DNA
**Counselor Dashboard** reads: full O-DNA object + data quality flags + confidence dashboard + inference log

### AI Education Advisor Integration

The AI Advisor (future component) uses O-DNA as a grounding knowledge base — not as a question-answering system. The advisor:
- Receives a student query (e.g., "Why does this university appear in my top 5?")
- Reads the O-DNA object for the relevant program
- Reads the Student DNA object
- Reads the match evidence blocks
- Generates a response grounded in those objects
- Never invents attributes or data not present in O-DNA

This ensures that advisor responses are factually grounded, traceable, and auditable.

### Opportunity Simulator Design

The Opportunity Simulator lets students ask "what-if" questions about their own profile:
- "What if I had a higher GPA?" → re-run D1 gate with new academic profile
- "What if my budget was $5,000 higher?" → re-run F1 hard gate + S3 financial fit
- "What if I wanted to do research?" → increase research aspiration weight in S_DNA + S1

The simulator reads directly from O-DNA and re-scores without modifying any stored values. It is purely a projection tool.

### No Business Logic Duplication Rule

Every business rule lives in exactly one place:
- **Hard gate logic** → Matching Engine (reads O-DNA)
- **Scoring formulas** → Matching Engine (reads O-DNA)
- **Narrative templates** → Recommendation Engine (reads O-DNA evidence blocks)
- **Attribute definitions** → O-DNA Schema (this document)
- **Confidence calculations** → O-DNA Confidence Module
- **Student-facing labels** → O-DNA Explainability Templates

The AI Advisor, PDF Report, Counselor Dashboard, and all future components consume these outputs — they never re-implement the logic.

---

## Appendix A: Attribute Index

| Code | Attribute Name | Family | Match Type | Stage |
|---|---|---|---|---|
| A1 | Teaching Style | Academic | PREFERENCE | S_DNA |
| A2 | Assessment Methods | Academic | PREFERENCE | S_DNA |
| A3 | Workload Intensity | Academic | DEMAND↔CAPABILITY | S_DNA, S3 |
| A4 | Mathematics Intensity | Academic | DEMAND↔CAPABILITY | S_DNA, S1 |
| A5 | Writing Intensity | Academic | DEMAND↔CAPABILITY + ASPIRATION | S_DNA |
| A6 | Analytical Intensity | Academic | DEMAND↔CAPABILITY | S_DNA, S1 |
| A7 | Creativity Demand | Academic | DEMAND↔CAPABILITY + PREFERENCE | S_DNA, S1 |
| A8 | Curriculum Flexibility | Academic | PREFERENCE | S_DNA, S3 |
| A9 | Interdisciplinarity | Academic | ASPIRATION | S_DNA |
| A10 | Language of Instruction | Academic | HARD_GATE + PREFERENCE | GATE, S3, S5 |
| L1 | Class Size & Faculty Ratio | Learning Exp. | PREFERENCE | S_DNA, S3 |
| L2 | Learning Environment Type | Learning Exp. | PREFERENCE + HARD_GATE | GATE, S3 |
| L3 | Independent Learning Demand | Learning Exp. | DEMAND↔CAPABILITY | S_DNA, S3 |
| L4 | Collaboration Demand | Learning Exp. | PREFERENCE + DEMAND | S_DNA |
| L5 | Presentation Demand | Learning Exp. | DEMAND↔CAPABILITY + PREFERENCE | S_DNA |
| L6 | Digital & Tech Integration | Learning Exp. | ASPIRATION + PREFERENCE | S_DNA |
| L7 | Academic Calendar Structure | Learning Exp. | PREFERENCE | S3 |
| C1 | Industry Collaboration Intensity | Career | ASPIRATION | S1, S3 |
| C2 | Internship Integration | Career | ASPIRATION | S1, S3 |
| C3 | Graduate Employability Rate | Career | ASPIRATION | S1, S3 |
| C4 | Career Services Quality | Career | ASPIRATION | S3 |
| C5 | Alumni Network Strength | Career | ASPIRATION | S1, S3 |
| C6 | Leadership Development Infra. | Career | ASPIRATION | S3 |
| R1 | Research Intensity | Research | ASPIRATION | S1, S3 |
| R2 | Undergraduate Research Access | Research | ASPIRATION | S1, S3 |
| R3 | Innovation Ecosystem | Research | ASPIRATION | S3 |
| R4 | Entrepreneurship Infrastructure | Research | ASPIRATION | S3 |
| R5 | Faculty Research Profile | Research | ASPIRATION | S1, S3 |
| R6 | PhD / Graduate Pipeline | Research | ASPIRATION | S1, S3 |
| I1 | International Student Ratio | International | ASPIRATION + PREFERENCE | S3, S5 |
| I2 | English Language Requirement | International | HARD_GATE | GATE |
| I3 | Exchange & Mobility Programs | International | ASPIRATION | S3, S5 |
| I4 | Global Employer Recognition | International | ASPIRATION | S1, S3, S5 |
| I5 | Post-Study Work Eligibility | International | HARD_GATE + ASPIRATION | GATE, S5 |
| I6 | Multicultural Campus Environment | International | PREFERENCE | S3, S4 |
| I7 | Program Language Flexibility | International | HARD_GATE + PREFERENCE | GATE, S5 |
| S1 | Campus Setting | Campus & Life | PREFERENCE | S3, S4 |
| S2 | Accommodation Availability | Campus & Life | PREFERENCE + HARD_GATE | GATE, S3, S4 |
| S3 | Religious & Cultural Facilities | Campus & Life | HARD_GATE | GATE |
| S4 | Sports & Wellbeing Infrastructure | Campus & Life | PREFERENCE | S3, S4 |
| S5 | Safety Score | Campus & Life | PREFERENCE + HARD_GATE | GATE, S3, S4 |
| S6 | Social Environment | Campus & Life | PREFERENCE | S3, S4 |
| S7 | Food & Dietary Options | Campus & Life | HARD_GATE + PREFERENCE | GATE, S3 |
| F1 | Total Annual Cost | Financial | HARD_GATE | GATE, S3 |
| F2 | Scholarship Availability | Financial | ASPIRATION | S3 |
| F3 | Return on Investment | Financial | ASPIRATION | S1, S3 |
| F4 | Part-time Work Opportunities | Financial | ASPIRATION + PREFERENCE | S3, S4, S5 |
| F5 | Financial Aid Accessibility | Financial | PREFERENCE | S3 |
| D1 | Selectivity | Admissions | HARD_GATE | GATE, S3 |
| D2 | Academic Requirements | Admissions | HARD_GATE | GATE, S3 |
| D3 | Standardized Test Requirements | Admissions | HARD_GATE | GATE |
| D4 | Required Application Documents | Admissions | HARD_GATE | GATE |
| D5 | Portfolio Requirement | Admissions | HARD_GATE | GATE |
| D6 | Interview Requirement | Admissions | HARD_GATE | GATE |
| D7 | Application Timeline | Admissions | HARD_GATE | GATE |
| D8 | Conditional Admission | Admissions | ASPIRATION | S3 |
| P1 | International Student Services | Support | ASPIRATION | S3 |
| P2 | Mental Health & Wellbeing | Support | PREFERENCE | S3 |
| P3 | Academic Support Services | Support | PREFERENCE | S3 |
| P4 | Career Counseling Quality | Support | ASPIRATION | S3 |
| P5 | Disability & Accessibility | Support | HARD_GATE | GATE |
| P6 | Turkish Student Community | Support | PREFERENCE | S3, S4 |
| O1 | Graduate Starting Salary | Outcomes | ASPIRATION | S1, S3 |
| O2 | Employment Rate | Outcomes | ASPIRATION | S1, S3 |
| O3 | Further Study Rate | Outcomes | ASPIRATION | S1, S3 |
| O4 | Leadership Outcomes | Outcomes | ASPIRATION | S1, S3 |
| O5 | Career Flexibility | Outcomes | ASPIRATION | S1, S3 |
| O6 | Long-term Growth Potential | Outcomes | ASPIRATION | S1, S3 |
| O7 | Employer Prestige Destinations | Outcomes | ASPIRATION | S1, S3 |

---

## Appendix B: Revised Matching Engine Weights

```
Previous composite: M = 0.25·S1 + 0.00·S2 + 0.42·S3 + 0.13·S4 + 0.20·S5

New composite (with S_DNA):
  M = 0.18·S_DNA + 0.18·S1 + 0.00·S2 + 0.38·S3 + 0.13·S4 + 0.11·S5 + ε(confidence)
  Total = 0.98 + ε (confidence penalty, negative)
  
Changes from v1:
  S1: 0.25 → 0.18  (redistributed to S_DNA)
  S3: 0.42 → 0.38  (redistributed to S_DNA)
  S5: 0.20 → 0.11  (country-level signal is coarser; city captures more)
  S_DNA: 0.00 → 0.18  (new Academic + Learning Experience stage)
  S4: 0.13 → 0.13  (unchanged)
```

---

*Opportunity DNA v2.0 — Frozen MVP Architecture. Do not modify without a documented change request and re-approval of the matching weight recalibration.*
