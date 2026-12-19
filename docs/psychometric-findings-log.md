# Psychometric & Methodological Findings Log

**Project:** Unioptt — university/programme matching for Turkish students going abroad
**Purpose:** a running record of what we tested in the matching engine and the assessment
layer, what we found, what we changed, and what we are not yet entitled to claim.
**Audience:** IHK certification defence, Ironhack capstone, and future contributors.
**Scope note:** this file is deliberately *outside* the Capstone Round 1 deliverables. Those
documents answer a rubric; this one is the engineering and measurement record they draw on.

**Maintained by:** Elif Yurdakul
**Opened:** 30 November 2026

---

## How to use this file

Each finding is numbered (`F1`, `F2`, …) and carries a **status**, using the same four-state
convention as `backend/app/data/country_rules.json`:

| Status | Meaning |
|---|---|
| **Verified** | Established by a reproducible test in this repository, or by a cited source |
| **Inferred** | Follows logically from code or data we have read, but not directly measured |
| **Needs review** | Suspected; a specific check is named and not yet done |
| **Unknown** | We do not know and have not yet decided how to find out |

A finding is only promoted to **Verified** when the script that proves it is named and runs.

---

## Part 1 — What the system actually is

Stated plainly, because an accurate description is the foundation of a defensible one.

Unioptt's matching engine is a **deterministic, weighted, rule-based scoring system**. It is
not machine learning: there is no trained model, no learned weights, and no inference from
historical outcomes. Every weight in it was set by hand.

Five stages produce a 0–100 score per programme:

| Stage | What it scores | Weight |
|---|---|---|
| S1 | Career/interest and personality fit to the programme | 0.25 |
| S2 | Curriculum syllabus match | 0.00 (inactive) |
| S3 | University match — admission probability, quality, finance, culture, lifestyle | 0.42 |
| S4 | City match — cost, climate, safety, transit | 0.13 |
| S5 | Country match — visa feasibility, blocked account, post-study work | 0.20 |

Three psychometric batteries feed Stage 1 and Stage 3:

| Battery | Items | Scales | Provenance | Status |
|---|---|---|---|---|
| RIASEC interests | 30 | 6 | Written for this project, Holland's model | Verified |
| "OFFPP" personality | 46 | 16 | **IPIP items, 16PF primary factor names** | Verified (F7) |
| "MPQ-40" adaptability | 40 | 5 | **Open question** — see F7 | Needs review |

Being able to say this clearly — including the parts that are weak — is the single most
valuable thing in a defence. An examiner who finds an overstatement will discount everything
else; one who finds the limitations already documented will trust the rest.

---

## Part 2 — Findings log

### F1 · Interest matching discarded most of the data on both sides
**Status: Verified → fixed 30 Nov 2026**

The interest term in Stage 1 read only:

- the **order** of the student's six RIASEC scores, not their magnitudes, and
- the **first letter** of the programme's three-letter Holland code.

Consequences, measured on the 94-programme catalogue:

| | Distinct interest values | Largest tied group | Range |
|---|---|---|---|
| Before | 5 | **39 programmes** | 16.7 – 83.3 |
| After | 15 | 34 programmes | 11.0 – 98.8 |

A student scoring `I=95, R=50` was treated identically to one scoring `I=52, R=50`. Thirty-nine
programmes received an identical interest score, so their relative order was decided purely by
academic and financial factors.

**Fix applied.** Both sides are now compared as full six-element profiles. The programme's
three-letter code is expanded with decaying weights (1.00 / 0.60 / 0.30) so that `IRC`, `ISC`
and `IRS` are three different vectors rather than one "I" bucket. Both vectors are centred on
their own mean before comparison, and congruence is the cosine between them.

Two design properties worth defending:

1. **Centring removes profile elevation.** A respondent who marks everything high is showing
   response style, not six strong interests. Centring leaves only differentiation — the part
   that carries interest information. This also neutralises the acquiescence inflation that F8
   identifies in the RIASEC items.
2. **Low differentiation is attenuated toward neutral.** Cosine ignores how pronounced a
   profile is, so a nearly flat profile of the right shape would otherwise score as high as a
   strongly differentiated one. A flat test profile (SD 1.3) now returns 48.8–53.0 across every
   programme code — the engine declines to assert a match it cannot support.

**Caveat (see F6):** the attenuation constant `DIFFERENTIATION_REF = 15.0` was chosen by
judgement, not from data. It is an assumption awaiting empirical calibration.

**Remaining ceiling.** Thirty-four programmes share the code `IRC`. No congruence formula can
separate them, because the programme-side information ends there. Breaking that tie requires
either richer programme attributes (Programme DNA) or the other two batteries doing their
proper jobs (F2).

---

### F2 · The MPQ battery cannot change any ranking
**Status: Verified → not yet fixed**

In Stage 3, `cultural_fit` is computed as the mean of the five MPQ scales. The expression does
not reference the programme at all. A constant added to every programme's score shifts all
scores together and changes no ordering whatsoever.

`W_CULTURAL_FIT = 0.15` within Stage 3, and `W_S3 = 0.42`, so the MPQ nominally controls
**6.3 % of the total score and actually controls none of it.** Students answer 40 items that
cannot affect which programmes they are shown.

**Diagnosis.** This is a category error rather than a coding slip. Cultural adaptability does
not describe a programme; it describes a *destination*. Asking it to match "Aerospace
Engineering" has no referent. Asking it to match "living in Milan, studying in Italian" does.

**Planned fix.** Move the MPQ to Stage 4 (city) and Stage 5 (country), where the programme
record already carries real anchors: `country` (12 distinct), `city_urban`, `city_small`,
`city_warm_climate`, `city_safety_score`, `language`, `min_language_cefr`.

**Calibration discipline agreed:** the fix should keep the MPQ's *total* influence comparable
to the 6.3 % it nominally had (roughly 0.13 × 0.25 + 0.20 × 0.20 ≈ 7.3 %). Fixing a broken
mechanism and recalibrating the weights are two different decisions and must not be made in one
undocumented step.

---

### F3 · More than half the items answered cannot move a ranking
**Status: Verified**

| Battery | Items | Scales | Fields reaching the engine | Moves a ranking? |
|---|---|---|---|---|
| RIASEC | 30 | 6 | 6 | Yes (since F1) |
| OFFPP | 46 | 16 | **5** | Partly — 3 carry real weight |
| MPQ-40 | 40 | 5 | 5 | **No** (F2) |

Eleven of the sixteen OFFPP scales have no corresponding field in `StudentVectorInput`:
Reasoning, Dominance, Liveliness, Sensitivity, Vigilance, Abstractedness, Privateness,
Apprehension, SelfReliance, Perfectionism, Tension. `scoring.py` computes them and the database
stores them; the engine never sees them. That is 22 items.

**22 orphaned OFFPP items + 40 MPQ items = 62 of 116 items with no effect on any ranking.**

To the project's credit, `scoring.py`'s docstring already documents these as deprecated and
explains that the data is preserved deliberately for future use. The problem is not concealment;
it is that students are asked to complete them now.

**Implication for respondent burden.** A 116-item battery taking 20–25 minutes, of which more
than half cannot influence the output, is difficult to justify to a 17-year-old. Either the
items are wired up or the battery is shortened. Both are defensible; the current state is not.

---

### F4 · The explanation layer never mentions personality
**Status: Verified**

The rationale builder in `matching.py` (roughly lines 850–1250) contains no reference to
`conscientiousness`, `openness`, `extraversion` or `agreeableness`. Its only personality
reference recomputes the same inert `cultural_fit` average from F2.

This is independent of F1–F3. Even with the scoring entirely correct, the text the student reads
would not change. **Scoring and explanation fail separately and must be fixed separately.**

---

### F5 · The parent report fires only on low scores, so healthy profiles get one generic paragraph
**Status: Verified**

`report.py::_dialogue_guide` emits a suggestion only when a score falls **below** a threshold:
`flexibility < 45`, `social_initiative < 45`, `cultural_empathy < 50`,
`emotional_stability < 45`, `transition_safety < 50`. If none fires, the function falls through
to a single fixed paragraph beginning *"…profili yurt dışı eğitime güçlü bir hazırlık potansiyeli
göstermektedir."*

So every student without a low score receives identical text. There is no branch for a high
score: a student with cultural empathy at the top of the range is told nothing about it. The
function's docstring describes a "strengths-based" framework; the triggering logic is purely
deficit-based.

**This is the directly observed symptom** that prompted the investigation — the reason feedback
looked the same for everyone.

**Important reframe:** F5 is not an independent design flaw. It is a *symptom of F6*. The
thresholds are not poorly reasoned; they are un-normed. `flexibility < 45` means "averaged below
2.8 on a 1–5 scale", and we have no idea how unusual that is. If real responses cluster above it,
the branches almost never fire — which is exactly what is observed.

**A checked suspicion that proved wrong:** the dict is keyed `emotional_stability` and sourced
from `ps.emotional_stability` (the OFFPP Big Five scale), while the MPQ has its own
`emotional_stability_mpq`. This looked like a key mismatch. It is not — the dict is built
correctly and the code comments explain the choice. Recorded here because a defence should show
which suspicions were tested and dropped, not only those that were confirmed.

---

### F6 · There are no norms. Scores are raw, not norm-referenced
**Status: Verified**

This is the most consequential finding in this file.

`scoring.py::normalize()` rescales a raw Likert sum to the scale's own possible range:

```python
min_possible = n_items * likert_min
max_possible = n_items * likert_max
return ((raw_sum - min_possible) / (max_possible - min_possible)) * 100
```

So `50` means "answered 3 on average" — the Likert midpoint. `100` means "answered 5 to
everything". There is **no reference group anywhere**: no percentiles, no standard scores, no
comparison sample. We computed scores and never established how to interpret them.

Four consequences, all following directly:

1. **"50 = average" is unfounded.** 50 is the midpoint of the response scale, not a population
   mean. On positively worded personality items respondents typically score above the midpoint,
   so a genuinely average student may appear above average.
2. **Graceful degradation is not neutral.** Missing data defaults to 50, and the code describes
   this as "never penalised". If the typical respondent actually scores near 70, then 50 is
   *materially below typical*, and the stated principle is violated — not by intent, but by the
   absence of norms. (F1's centring protects the RIASEC term specifically, because elevation
   cancels; the OFFPP personality term uses absolute levels and remains exposed.)
3. **The thresholds in F5 are arbitrary**, and probably rarely crossed. See F5.
4. **Some scales cannot be assessed for reliability at all.** SelfReliance, Perfectionism and
   Tension have **one item each**; Sensitivity, Vigilance, Abstractedness, Privateness and
   Apprehension have two. Internal consistency is not estimable for a one-item scale. These are
   marked deprecated, but they are still scored and stored as though they were measurements.

**No reliability or validity evidence exists for any of the three batteries as used here:** no
alpha, no test–retest, no factor analysis, no criterion study.

**Why this matters beyond methodology.** The system gives consequential guidance to **minors**
on the basis of unvalidated instruments with no norms. For the EU AI Act documentation and the
GDPR assessment this is the largest single exposure, and it should be stated in those documents
rather than discovered by a reader.

**What can be done without a norming study** — in order of cost:

| Level | Action | Cost |
|---|---|---|
| **Now** | **Ipsative interpretation only.** Rank the student's scales against each other. "Your three most pronounced orientations are X, Y, Z" is defensible with no norms. "Your cultural empathy is high" is not — high relative to whom? | Zero |
| **From the pilot** | Provisional within-sample norms: compute means and SDs from pilot responses, express scores as percentiles *within that sample*, and label them explicitly as provisional and sample-specific. Thresholds become empirical rather than invented. | Already happening |
| **Later** | A norming sample with demographics; α/ω per scale; then a criterion study — does predicted fit relate to satisfaction or persistence? | Separate study |

**The instrument for level two is already in place.** `prediction_log.py` records the
`riasec` / `offpp` / `mpq` dictionaries on every match run. The norming dataset begins
accumulating the moment the pilot starts. This needs to be owned as a deliberate measurement
activity rather than left as a by-product.

**A convergence worth noting:** moving to ipsative interpretation is simultaneously the honest
response to F6 *and* the fix for F5. Threshold logic produces a generic paragraph when no
threshold is crossed; within-person ranking always yields a specific result, because every
student has a most-pronounced scale. One change addresses both, and it requires no new data.

---

### F7 · Item provenance — one battery resolved, one open
**Status: OFFPP Verified · MPQ Needs review**

**OFFPP = IPIP.** `offpp_items.json` and `ipip_items.json` contain the same items (identical
id, scale, keying and text). The sixteen scale names are the complete list of 16PF primary
factors. Items such as *"Kolayca arkadaş edinirim"* and *"Tanınması zor biriyim"* are Turkish
renderings of known IPIP items.

This is good news on two counts: the **IPIP is in the public domain**, so there is no licensing
exposure, and IPIP scale documentation provides published reliability figures we may cite as
benchmarks. Note one inconsistency to tidy: the schema docstring says "OFFPP-37 (37 items)"
while `offpp_items.json` holds 46 and `ipip_items.json` holds 37.

**MPQ — unresolved and needs an answer.** The structure matches the published MPQ Short Form
exactly: five scales (Cultural Empathy, Social Initiative, Open-mindedness, Emotional Stability,
Flexibility) × 8 items = 40. The content is clearly in the MPQ tradition.

The Multicultural Personality Questionnaire is **copyrighted and commercially distributed**. Two
questions follow, and only Elif can answer them:

1. Were these items translated or adapted from the published MPQ/MPQ-SF, or written from
   scratch?
2. If derived from the published instrument, is there a licence covering this use?

The answer determines both the legal position for a commercial product and which published
evidence may legitimately be cited. **Do not cite MPQ validation literature as support until
this is settled.**

---

### F8 · Item keying is unbalanced, and differently so per battery
**Status: Verified**

| Battery | Reverse-keyed | Note |
|---|---|---|
| RIASEC | **0 %** — 0 of 30 | Every item positively worded |
| OFFPP | 30 %, uneven | `OpennessToChange` is 5/0; `EmotionalStability` is 2/2 |
| MPQ-40 | **40 %, balanced** | e.g. CE 5/3, ES 4/4 — the best constructed of the three |

Three implications:

1. **RIASEC's lack of reverse items is conventional, not a defect.** Established interest
   inventories use unidirectional like/dislike formats, and the standard remedy for the
   resulting elevation is to ipsatise the profile — which is what F1 now does. The absolute
   RIASEC scores displayed anywhere in the product, however, remain inflated and must never be
   interpreted as "high" or "low".
2. **The best-constructed battery is the inert one.** The MPQ is the most carefully balanced of
   the three and currently has zero effect (F2). Fixing F2 is therefore where the most
   measurement quality is recovered.
3. **Stage 1's personality weights do not mean what they appear to.**
   `personality = conscientiousness × 0.50 + emotional_stability × 0.30 + openness × 0.20`
   sums three scales with different keying balance (4/1, 2/2, 5/0). A single-direction scale is
   inflated relative to a balanced one, so openness contributes more than its nominal 0.20.
   **Nominal weights ≠ effective weights.** Any recalibration must account for this.

---

### F9 · Candidate replacement for the MPQ: the Intercultural Sensitivity Scale
**Status: Verified (evidence reviewed) · decision pending**

Proposed in response to F7's licensing problem: replace the MPQ with the **Intercultural
Sensitivity Scale** (Chen & Starosta, 2000) — 24 items, 5-point Likert, freely usable in
academic work with citation.

**Evidence in favour**

- Total-scale reliability α = **.86 to .88** (Chen & Starosta, 2000; N = 414 college students)
- Five factors from exploratory analysis, explaining 37.3 % of variance
- German cross-cultural confirmation (Fritz et al., 2002): χ²/df = 1.96, GFI = .92, AGFI = .90,
  RMSEA = .05
- No licensing barrier — resolves F7 cleanly

**Evidence against using the five subscales**

The five-factor structure does **not** replicate dependably:

| Study | Outcome |
|---|---|
| Fritz et al. (2002), Germany | Basic structure confirmed, **but** Attentiveness reliability low and discriminant validity of Enjoyment vs Attentiveness questioned |
| Fritz et al. (2005) | Structure reportedly not replicated |
| Taiwan | Five-factor model did not fit; a **four-factor, 13-item** revision proposed, with Engagement and Attentiveness merging (α = .80) |
| Taman (2010), Malaysia · Tsereteli (2011), Georgia | Inadequate model fit |

The two weakest subscales — Attentiveness (3 items) and Enjoyment (3 items) — are precisely the
ones a mapping onto MPQ Cultural Empathy and Social Initiative would depend on.

**Recommendation: adopt the ISS, use the total score only.** The reliability evidence lives in
the total; the subscale structure does not travel across cultures. One well-measured score is
worth more than five poorly measured dimensions, and it is sufficient for the destination-fit
design in F2 — a single adaptation-capacity score matched against a destination's adjustment
demand.

**Do not claim equivalence with MPQ dimensions.** Conceptual correspondence is not empirical
equivalence; establishing it would require a correlation study. Note also that the ISS has no
counterpart for MPQ Flexibility, and none for our `transition_safety` field. Both should be
retired rather than retained without validation.

#### A correction worth recording: EİKDÖ is not a Turkish ISS

The Turkish adolescent instrument (Kılınç, E., 2024, *Bayburt Eğitim Fakültesi Dergisi*, 19(41),
1508–1526, DOI 10.35675/befdergi.1320503) was initially taken to be a Turkish validation of the
ISS. It is not — it is a **separately developed scale**.

| | ISS (Chen & Starosta) | EİKDÖ (Kılınç, 2024) |
|---|---|---|
| Items | 24 | **14** |
| Subscales | 5 (contested) | **2** — Kültüre Açıklık (9 items, 9–45), Saygı (5 items, 5–25) |
| Sample | 414 college students | 1094 **middle-school** students (675 EFA / 445 CFA / 73 retest) |
| α | .86–.88 total | .77 total · .78 and .75 subscales |
| Test–retest | — | **.84** total over 28 days (.90 / .87 subscales) |
| CFA fit | χ²/df 1.96, RMSEA .05 | χ²/df 2.17, RMSEA .05, GFI .95, AGFI .93, CFI .96, SRMR .04 |
| Means (SD) | — | Açıklık **32.13 (7.20)** · Saygı **16.84 (5.26)** |
| Reverse-keyed | 10 of 24 | items 2, 4, 6, 8, 9 |

Two consequences:

1. **EİKDÖ cannot serve as the Turkish validation of the ISS**, and its norms are from
   middle-school students (roughly ages 10–14). Unioptt's users are 16–18. Intercultural
   sensitivity is a developing construct, so these means do not transfer.
2. **It independently confirms F6.** The author — after a 1094-participant validation — states
   explicitly that the scale has **no cut score**: *"Ölçek puanları için bir kesme puan olmayıp,
   ölçekte alınan puanlar arttıkça bireyin kültürlerarası duyarlılık düzeyinin arttığı… kabul
   edilmektedir"* (p. 472). If a properly validated Turkish instrument declines to publish
   thresholds, the invented thresholds in `report.py` cannot be defended. This is strong external
   support for moving to ipsative interpretation (D6).

**Costs to weigh before deciding**

- The ISS items are in English. A Turkish translation requires its own validation. The pilot can
  deliver a preliminary step: with roughly 50–100 respondents, **Cronbach's α is computable on our
  own sample.** Not a full validation, but it answers "is our translation internally consistent?"
  and is a defensible thing to show.
- Switching mid-pilot orphans the MPQ-40 responses already collected. A decision is needed on
  whether to migrate, discard, or run both briefly in parallel.
- Item burden falls from 40 to 24, which helps F3.

#### F9a · Decision: proceed with EİKDÖ, not the ISS

**Status: decided 30 Nov 2026 · one risk to test in the pilot**

Rationale — and note that it is *not* "because it gives us norms", which it does not for our age
group:

- Developed in Turkish, so no translation-validity problem to solve
- 14 items rather than 40, which materially reduces the burden identified in F3
- Published test–retest reliability (.84 over 28 days); the ISS has none
- A validated structure against which our own data can be tested
- Freely usable with citation

The published means (Açıklık 32.13, Saygı 16.84) are from middle-school students and **must not
be used as our reference point**. The pilot can produce norms for our own age group, which is
preferable to borrowing anyone's.

**Item review for a 16–18 outbound population.** Of the fourteen items, only **item 24**
("Farklı kültüre özgü *çocuk oyunlarını* öğrenmek isterim") reads as written for a younger
respondent. Decision: retain it unchanged and note the limitation. Altering an item means the
instrument is no longer the validated one; removing it must be reported as a deviation.

**The material risk: a floor effect on the Saygı subscale.**

All five Saygı items are negatively worded and blunt — e.g. *"Farklı kültürden insanların
varlığından rahatsız olurum."* Our respondents have **already chosen to study abroad**. A
self-selected outbound sample is close to the worst possible population for these items:
near-universal strong disagreement is expected, which means little or no variance.

A scale with no variance cannot differentiate anyone. This would reproduce F2's failure mode
(a constant that cannot change any ranking) by a different route.

**Test:** compute the SD per subscale on the first ~50 pilot responses, alongside α. If Saygı's
SD is small, remove it from the matching computation.

**But do not discard it — change its role.** A zero-variance scale is useless for *ranking* and
valuable as an *exception detector*. If one student in two hundred endorses these items, that is
something worth raising with that student and their parent directly. It belongs in a safeguarding
or advisory channel, not in a score.

#### F9b · The broader question this raises
**Status: Open — requires Elif's judgement**

The floor-effect problem is not specific to EİKDÖ. The ISS contains comparable items (*"I don't
like to be with people from different cultures"*) and would suffer the same truncation.

This suggests that **intercultural sensitivity may be the wrong construct for a self-selected
outbound population.** The variance we need is not in *willingness to encounter other cultures* —
near-universal among students who have already decided to go — but in *degree of preparedness*
and in *specific adjustment capacities*: managing bureaucracy and money alone, tolerating
homesickness, functioning in a second language, building a network from nothing.

Self-selection is arguably the central measurement problem for the whole assessment layer, and it
has not yet been addressed anywhere in the design. It deserves its own analysis before further
instruments are adopted.

**Sources for F9**

- [Chen & Starosta (2000) / Fritz, Möllenberg & Chen — full scale in Appendix A (ERIC)](https://files.eric.ed.gov/fulltext/ED456491.pdf)
- [The Development and Validation of the Intercultural Sensitivity Scale (URI DigitalCommons)](https://digitalcommons.uri.edu/cgi/viewcontent.cgi?article=1019&context=com_facpubs)
- [Examining Chen and Starosta's Model of Intercultural Sensitivity in the Taiwanese Cultural Context](https://www.mecs-press.org/ijmecs/ijmecs-v7-n6/IJMECS-V7-N6-1.pdf)
- [Kılınç, E. (2024). Ergenler için kültürlerarası duyarlılık ölçeği geliştirme (DergiPark)](https://dergipark.org.tr/tr/download/article-file/3235053)

---

### F10 · The Culture Map engine classified minors as adaptation risks on un-normed scores
**Status: Verified → fixed 30 Nov 2026**

Found while scoping the MPQ removal. `culture_map.py` is a user-visible feature: an Erin
Meyer–based card shown in the report for each destination country. It took four psychometric
scores and did two things with them.

**1 · It printed raw scores back to the student with normative labels.**

```python
f"Duygusal Denge skorunuz {emotional_stability:.0f}/100 ile düşük seviyededir. "
"Bu tür doğrudan eleştiriler altında kaygı ve içe kapanma yaşama riskiniz "
"orta–yüksek seviyededir."
```

Given F6, "düşük" meant only *below the midpoint of the response scale* — not below any
population. A 17-year-old was shown a number out of 100, told it was low, and told their risk of
anxiety and withdrawal was medium-to-high. The same text appeared in the parent report.

**2 · It produced an overall risk classification.** Three scores were summed into a
`risk_score` and the student was placed in `"Yüksek Uyum Riski"`, `"Orta"` or `"Düşük"`, rendered
as a colour-coded badge.

This is the most serious single finding in this log. A **risk classification of a minor**,
derived from **unvalidated instruments with no norms**, displayed to the minor and their parent.
It should be named explicitly in the EU AI Act and GDPR documentation.

**Fix applied.** The scores were removed from the function entirely. What remains describes the
*destination*: how far a country's academic conventions sit from the Turkish norms students
arrive with. It is identical for every student viewing the same country and makes no claim about
anyone's ability to cope.

Two points worth keeping for the defence:

- **The feature did not need the personalisation.** Two of the three advice branches never used
  a score and were already good. The country content was always the valuable part; the scores
  only gated which paragraph appeared. Removing them made the feature more honest without making
  it less useful.
- **The same pattern exists elsewhere, with a battery we are keeping.** `conscientiousness`
  (OFFPP) gated the scheduling advice by the same `< 50` rule. The problem is the pattern —
  display a raw score, attach a normative label — not the MPQ specifically. It must be removed
  everywhere, which is the work in D6.

**A self-caught overclaim, recorded as a worked example.** The replacement label initially read
`"Türkiye'ye görece yakın"` for the lowest band. Testing showed Japan and Singapore landing
there: correct on the three dimensions measured (both share Turkey's indirect communication and
hierarchical relations) but badly misleading as a statement about overall cultural distance, which
these three dimensions do not measure. The label now names the dimensions explicitly:
*"İletişim ve zaman kültürü Türkiye'ye görece yakın"*. The heuristic's reference point — that
Turkish academic culture tends toward indirect communication, hierarchical relations and flexible
scheduling — is marked **Inferred** in the code, not Verified.

---

## Part 3 — What the literature does and does not license us to claim

Published research can be used here, but only for specific purposes. The distinction matters
because it is easy to imply more support than exists.

### What published work can legitimately provide

- **Construct definitions** — what "cultural empathy" or "openness to change" means
- **Expected factor structure** — a target for confirmatory analysis of our own data
- **Reliability benchmarks** — what α counts as adequate; and the fact that one- and two-item
  scales cannot be assessed at all
- **Effect-size expectations** — how strongly these constructs relate to outcomes *at best*,
  which sets an honest ceiling on what the product may promise
- **Sanity checks** — if our sample's mean diverges sharply from published means, that tells us
  something about our items or our sample

### What it cannot provide

**Norms for our instruments.** Norms belong to a specific instrument with specific items and a
specific scoring procedure, obtained from a specific population. Our RIASEC inventory is our
own; our OFFPP is IPIP items in Turkish translation; our MPQ's provenance is unresolved (F7).
Borrowing another instrument's norms would be a measurement error, not a shortcut. A Turkish
translation additionally requires its own validation before any cross-language comparison.

### The effect-size ceiling, and why it validates the two-list design

Meta-analyses of Holland interest congruence and academic satisfaction report mean correlations
of roughly **r = .10 to .21**, and an updated replication across 27 studies found the
relationship **not statistically significant**. Congruence with grades and persistence may be
somewhat stronger, but we do not yet have a dependable figure from a dedicated meta-analysis.

Two conclusions follow, and both should appear in the defence:

1. **The product must not promise satisfaction.** At r ≈ .15, "you will be happier here" is not
   supportable. "This matches the interests you reported" is a descriptive claim and is
   supportable. The copy must stay on the descriptive side.
2. **The evidence justifies the architecture.** With an effect this small, allowing the
   assessment to move a programme dozens of places up the primary ranking would be
   disproportionate. Presenting it as a separate, clearly labelled secondary list is
   proportionate to the strength of the evidence. The "Academic / Fit" split is therefore not
   merely a UX preference — it is the design the evidence supports.

### Sources consulted

- [Person–Environment Congruence and Holland's Theory: A Review and Reconsideration](https://www.researchgate.net/publication/247335094_Person-Environment_Congruence_and_Holland%27s_Theory_A_Review_and_Reconsideration)
- [Updated Meta-Analysis on the Relationship Between Congruence and Satisfaction](https://www.researchgate.net/publication/247728938_Updated_Meta-Analysis_on_the_Relationship_Between_Congruence_and_Satisfaction)
- [Impact of Interest Congruence on Study Outcomes](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8931396/)
- [Influence of Person-Vocation Fit on Satisfaction and Persistence in Vocational Training Programs](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8882963/)
- [The Development, Evolution, and Status of Holland's Theory of Vocational Personalities (Nauta, 2010)](https://openbooks.library.baylor.edu/app/uploads/sites/23/2020/09/Nauta-2010.pdf)
- [Multicultural Personality Questionnaire: development of a short form](https://research.vu.nl/en/publications/multicultural-personality-questionnaire-development-of-a-short-fo/)
- [Validation of the Multicultural Personality Questionnaire](https://research.vu.nl/en/publications/validation-of-the-multicultural-personality-questionnaire-in-the-/)
- [Cross-cultural generalizability and validity of the MPQ](https://research.vu.nl/en/publications/the-cross-cultural-generalizability-and-validity-of-the-multicult/)

**Caution on the figures above:** these were obtained through search summaries, not from the
primary articles. Before quoting any number in the defence, verify it against the original
paper. An examiner may well ask for the source, and a second-hand figure is a weak position.

---

## Part 4 — Decision log

| # | Decision | Reasoning | Date |
|---|---|---|---|
| D1 | Build the two-section report (10 academic + 5 fit) | Divergence test showed the lists genuinely differ (mean top-10 overlap 6.0/10) | 30 Nov |
| D2 | Fix the mechanism rather than rename the section | Renaming to match a weak mechanism settles a measurement problem with vocabulary | 30 Nov |
| D3 | Treat "Fit" as three matches against three objects, not one score | RIASEC → field, OFFPP → study environment, MPQ → destination. Only RIASEC can legitimately match a programme | 30 Nov |
| D4 | Defer naming the fit section until the mechanism works | A name fixes a claim; the claim should not precede the evidence | 30 Nov |
| D5 | Keep total weight influence constant when fixing F2 | Repairing a mechanism and recalibrating weights are separate decisions | 30 Nov |
| D6 | Prioritise ipsative interpretation over further scoring work | It fixes F5 and F6 together, costs nothing, and is what test users can actually see | 30 Nov |

---

## Part 5 — Open questions

Questions only Elif can answer, or that require a decision before work can proceed.

1. **MPQ provenance (F7).** Translated from the published MPQ-SF, or written from scratch? Is
   there a licence? Blocks any citation of MPQ validation literature.
2. **Respondent burden (F3).** Wire up the orphaned items, or shorten the battery? A 25-minute
   instrument of which half is inert is hard to defend to a 17-year-old.
3. **`DIFFERENTIATION_REF = 15.0` (F1).** Calibrate from pilot data once n is sufficient. What n
   is sufficient?
4. **Does `city_of_residence` earn its place?** Raised as possibly redundant given that the
   school is already asked. Not yet tested — `sensitivity.py` can answer it.
5. **Talent data (SPORT / ART / SCIENCE).** Collected for scholarship matching. Is that path
   built, and does it affect anything today?

---

## Part 6 — Verification scripts

Each script answers one question. A finding above should name the script that proves it.

| Script | Question it answers |
|---|---|
| `backend/scripts/personas.py` | Six synthetic students with item-level answers, for manual and automated testing |
| `backend/scripts/sensitivity.py` | Does each collected input change the output? Varies one input at a time and reports score delta, ranking change, rationale change, eligibility change |
| `backend/scripts/two_lists.py` | Do the academic and fit lists diverge? Runs each persona twice — once with assessments neutralised — and measures top-10 overlap, score band and climb |
| `backend/scripts/check_country_rules.py` | Is `country_rules.json` complete, free of unearned "Verified" claims, and consistent with the engine's hardcoded rules? |

**Methodological note on `two_lists.py`.** The first reading of its output appeared to show a
constant score gain per persona, which would have suggested the assessment was still categorical.
That inference was wrong: the script reports the *top five climbers*, which are by construction
clustered at the maximum possible gain. Ceiling clustering and categorical scoring look identical
in that output. Distinguishing them required a separate measurement — counting distinct interest
values across the whole catalogue (F1). Worth recording as a reminder that a diagnostic can be
misread, and that the fix is usually a second, differently shaped measurement.

---

## Part 7 — Before this is used in the defence

- **Rewrite this document in your own words.** It was drafted collaboratively and the bootcamp
  requires your own writing. The findings, numbers and scripts are yours — the prose is a draft.
- **Verify every literature figure** against the primary source (see the caution in Part 3).
- **Resolve F7** before citing any MPQ research.
- **Carry F6 into the EU AI Act and GDPR documents.** It belongs there explicitly, not only here.
- **Keep the order of the narrative.** It is stronger than the findings alone: a feature was
  proposed → a test was designed to see whether it was worth building → divergence was confirmed
  → the mechanism was examined and found weaker than the claim → the mechanism was fixed first,
  and the naming deferred. The expected story from a bootcamp project is "I built it and it
  works". This is a different and better one.

---

## Part 8 — Defects found in live testing, 3 December 2026

Found by running the product as a student would, on a new account. Every one of these was
invisible from the engine tests: they live in the seams between the inventory, the cache and
the results page, and no persona script crosses those seams.

**F11 — the results cache served a ranking older than the student's answers.**
`results-context.tsx` cached the match response in `localStorage` for thirty minutes so that
moving between Keşfet / Seç / Hazırlan would not re-run matching. The cache assumed the inputs
could not change while the student was inside the workspace. They can: finishing a battery
rewrites the vector. The student completed both inventories, returned to the results page, and
was served the ranking computed before their answers existed — for up to half an hour, with no
indication anything was stale. Submitting an assessment now clears the cache. *The general
lesson: a cache keyed only on time is a claim that the inputs are immutable. State that claim
explicitly and it is obviously false.*

**F12 — the interface inferred "has taken the inventory" from the ranking.**
The explore page decided whether to show the "Envanteri Yap" card by asking whether any
programme had moved (`assessment_climb !== 0`). Two distinct real states produce zero movement:
an assessment that genuinely changes nothing, and a server that has not yet deployed the climb
fields. Both were read as "no assessment", so a student who had just completed both batteries
was told to go and complete them. Whether a student has taken an inventory is a recorded fact
about the student; it is now read from the vector's completion flags. *An interface should not
reconstruct a fact it can look up.*

**F13 — postgraduate scholarships were advertised on undergraduate programmes.**
Forty-one scholarship entries — Chevening-TEV, Jean Monnet, Eiffel Excellence, TEV-DAAD, the
TEV co-funded Cambridge and Imperial awards — are Master's-level only. The catalogue contains
no postgraduate programmes at all, so none of them could ever apply, yet they were printed on
Bachelor's cards: *"Başvuru gerekli: TEV-DAAD Germany Postgraduate Scholarship (up to $28,000)"*
shown to a seventeen-year-old applying to a Bachelor's in Informatik. Scholarship records now
carry `degree_level` and the undergraduate catalogue skips the postgraduate ones. *This is the
most damaging class of error the product can make: not a weak recommendation, but a specific
and false financial promise, which is exactly what the commission-free positioning claims to
protect families from.*

**F14 — effort estimates were invented rather than measured.**
The interface told students the inventories would take 45–60 minutes (gap panel) and 135–180
minutes (opportunity simulator). They take five to seven: RIASEC is 30 items and the OFFPP-37
is 46. Both figures came from multiplying a flat per-battery guess by the number of batteries.
Estimates are now derived from the item counts. *An overstated cost suppresses exactly the
behaviour the product needs most — the inventory is the only thing distinguishing it from the
free competitors.*

**F15 — the retired MPQ-40 was still being recommended.**
The battery was removed from the engine and the inventory flow, but two frontend advisory
components kept their own hardcoded list of three batteries and went on telling students to
complete the "Kültürlerarası Uyum Profili (MPQ-40)" — an inventory the product no longer
offers. Both now derive from the two live batteries. *Removing a feature from the system that
computes is not the same as removing it from the systems that talk about it.*

### Deferred, logged here so it is not lost

- **The high school list is Istanbul-weighted.** `high_schools_turkey.json` covers Istanbul and
  Ankara almost exclusively. The foreign-language and international schools in İzmir, Ankara
  and Alanya are missing, and a student from one of them has to select "Diğer Özel Lise",
  which discards the curriculum signal the recognition rules depend on. Not a correctness bug
  — the fallback is honest — but it silently downgrades a whole segment of the target user.

**F16 — the academic section was numbered and scored by the blended ranking.**
The section is built correctly: its ten members are the top ten of the neutralised run, and
that reconstruction is exact (verified on all five personas, in both call orders, ranks and
scores identical to three decimals — the engine is deterministic and order-independent). But
each card was handed the *blended* rank and the *blended* score to display. The result was a
panel headed "Akademik İlk 10" whose cards read #4, #1, #5, #10, #102, #2, #3, #86, #139, #99:
ten programmes in academic order wearing their post-inventory numbers. To a student who had
just taken the inventory it read as proof that the inventory had rearranged the academic
ranking — the one thing that section promises never happens. Cards in the academic section now
show the academic position and the pre-inventory score. *A section that isolates one
calculation has to display that calculation's numbers; mixing them is not a cosmetic slip, it
is a false claim about what the system did.*

**F17 (open) — the academic ranking is not stable enough to be numbered at all.**
F16 explains the numbering, not the whole observation. Positions 5–10 of the academic list
also changed membership between the two runs, and that is a symptom of the open `quality_score`
problem rather than a defect in the split: with 300 German programmes carrying no quality or
ranking tier, the spread between the 10th and 60th programme is 2.0 points. At that density any
small change to any input reorders dozens of places, so "5th academically" and "40th
academically" are not distinguishable claims. The product already says this out loud when it
suppresses the fit list; it does not yet say it about the academic list, which it still
presents as a confident 1-to-10 ordering. **The honest fix is to apply the band test to both
lists** — above the threshold, number them; below it, present the academic ten as an unordered
set of eligible options and say why. Not attempted before the defence; recorded here as the
most important known weakness, and the one that follows directly from the unsolved
`quality_score` gap.

---

## Part 9 — The engine has no concept of field of study (3 December)

**How it was found.** A profile was entered describing a humanities student as unambiguously as
the form allows: Sözel track, Turkish Literature 90, stated goal "Yazar", secondary interests
Psychology / Art & Culture / Philosophy, values creativity and independent work, Abitur, German
C1, Germany preferred. The resulting Academic Top 10 was: Molecular Biosciences, Computer
Science, Architecture ×3, Mechanical Engineering, Electrical Engineering, Biology, Product
Design. Ten of ten STEM. The catalogue contains Philosophy, Linguistics, Cultural History,
Musicology, Ethnology, Religious Studies, English Studies and German Studies. None appeared.

This is not one bug. It is five independent defects that happen to point the same way, which is
why no single test caught it.

**F18 — the declared field of study is never read.** `yks_field` appears zero times in
`matching.py`. The student picks Sayısal / Eşit Ağırlık / Sözel / Dil on step 2 of the profile,
the choice determines which grade fields are shown, and it is then discarded. There is no
field-of-study filter, weight or penalty anywhere in the five stages. *The most explicit
statement a student can make about what they want to study is collected and thrown away.*

**F19 — three of the four Sözel subject keys are dead.** The frontend maps Turkish labels to
English keys under a comment reading "must match matching.py stem_subjects" — and they do, for
all five STEM subjects. The non-STEM table was written separately and never reconciled: it
looks for `Literature`, `History`, `Social Studies`, `Art`, `Music`, `Mathematics`, while the
form sends `Turkish Literature`, `Social Sciences`, `Philosophy`, `Economics`. Only `Economics`
matches. A 90 in Turkish Literature contributes exactly nothing. *The contract was verified on
one side of the fork and assumed on the other.*

**F20 — the non-STEM bonus is keyed on programme types the catalogue does not use.** It expects
`Business`, `Law`, `Arts`, `Social Sciences`, `Education`, `Architecture`. The humanities
records carry types like `Philosophy`, `Linguistics`, `Cultural History`, `English Studies
American Studies`, `Pedagogy, Educational Science`. Thirteen of 394 records could ever match.

**F21 — stated goals can only lift the 94 seeded records.** Career goals, values and secondary
interests are matched by substring against each programme's `career_tags`. All 94 seeded records
carry tags; **all 300 harvested records have none.** So "Yazar", "Felsefe" and "Psikoloji" are
structurally incapable of raising a harvested programme — and the harvested 300 are where almost
every humanities option lives. The motivation term can only ever promote the seed set.

**F22 — prestige is the strongest surviving signal, and it is recorded only for a STEM-heavy
seed.** Programme quality is weighted `0.42 × 0.25 = 0.105` of the final score. A seeded TOP_50
record scores 95; a harvested record with no tier falls to the default 65. That is a flat **+3.15
points for being one of the 94**, before anything about the student is considered. Of those 94,
41% are I-coded and 10% R-coded; only 14% A and 11% S. The interest term, by contrast, is
weighted `0.25 × 0.30 = 0.075` and — after the differentiation attenuation, on a profile the
engine itself reports as undifferentiated (band 1.2 points) — contributes almost nothing.

### What this adds up to

With eligibility satisfied (Abitur, German C1) and cost removed (German public universities are
free), the only dimensions left with real variance are admission probability and programme
quality. Quality exists for 94 records. Those 94 are mostly STEM. So the ranking reduces to
*"eligible, affordable, and one of the ninety-four we happen to have prestige data for."*
Subject relevance never enters it.

**This is the same failure as F1 and F17, at a larger scale:** a dimension the product claims to
match on is either absent or too weak to move anything, and the ranking is therefore driven by
whichever field happens to carry data. It is also the clearest possible demonstration of why
the open `quality_score` gap is not a cosmetic issue.

### Not fixed before submission

A field-of-study relevance term needs the catalogue tagged by discipline and a new weighted
stage; it cannot be done responsibly in a day. The four dead subject keys and the programme-type
table are one-line fixes, but they move the final score by under half a point, so fixing them
would create the appearance of a resolution without the substance. **Recorded, measured, and
carried into the presentation as the product's principal known limitation.**

---

## Part 10 — A hard eligibility gate with no source (3 December)

**F24 — the Canada rule for vocational diplomas is unsourced, and the
provenance checker cannot see it.**

`matching.py` carries, in its opening comment and then in code:

> `MESLEK_LISESI → Canada: block research universities, force applied programs`

It is a **hard gate**: `_curriculum_gate()` returns `False`, so the programme
is removed from the catalogue for that student entirely — not down-ranked,
not flagged. The catalogue holds 11 Canadian programmes, 8 of them marked
`is_research_university`. A Meslek Lisesi student therefore loses eight
options outright.

**Where the rule came from.** The header attributes it to "VL-KDDE Scaffold
§5" — an internal design document of my own, not a Canadian authority. The
sourced recognition table, `country_rules.json`, covers **DE (11 rows), NL
(11), FR (3)** and nothing else. There is **no Canada row, and no
MESLEK_LISESI row anywhere in it.** The rule exists only as a Python
condition with no `source_url`, no `last_verified` and no
`verification_status`.

**Why it is probably also wrong.** The German rule it sits beside — a Meslek
Lisesi graduate needs a YKS placement certificate — is a real anabin/KMK
requirement. Canadian admission offices do not use anabin, assess Turkish
diplomas under their own provincial frameworks, and make no general
research-versus-applied distinction of this kind. The Canadian rule appears
to be the German rule generalised by analogy.

**Why the build check did not catch it.** `check_country_rules.py` compares
the engine's hardcoded rules against the table and fails on disagreement. But
Canada is absent from the table, so there is nothing to disagree with. *A
consistency checker can only police the rows that exist; a rule invented for
a country outside the table's scope is invisible to it.*

**This is the most serious provenance defect found so far**, because it is
not a weak explanation or a misleading score — it is an unsourced rule that
silently removes real options from a real student, inside the one subsystem
whose entire claim is that every statement carries its source.

### Action

Either delete the Canada branch, or add a sourced row to
`country_rules.json` and let the gate read from the table rather than from a
constant. Until one of those is done the rule should not be in the engine.
Extend `check_country_rules.py` so that **any country named in engine code
but absent from the table is itself a failure**, which is the check that
would have caught this.

---

## Part 11 — F23: a readiness index with no instrument behind it (3 December)

**What was on screen.** Every results page carried a dark strip reading
*"Uluslararası Hazırlık: 53/100 · Orta Hazırlık"*, under a career archetype
name, beside four "strength" tags.

**What the number was.** `deriveReadiness()` averaged the five MPQ-40 scales
and added a language bonus. The MPQ-40 was retired in November (F2), so those
five fields are permanently 50 and the formula collapsed to:

```
score = 42.5 + 5 × (number of non-Turkish languages at B2 or above, capped at 3)
```

Four values were reachable in the entire system — **43, 48, 53, 58** — and of
the four interpretive bands, *"Yüksek Hazırlık"* (≥80) and *"İyi Hazırlık"*
(≥65) **could never be reached by any student under any circumstances.**

The product's own screenshots prove it: an empty profile showed 43/100
"Geliştirilmeli"; after two languages were added, 53/100 "Orta Hazırlık";
after both inventories were completed, still 53/100. The assessment never
touched it.

**Two further defects in the same strip.**

*The archetype was a fallback presented as a finding.* The lookup table holds
16 of the 30 ordered RIASEC letter pairs. The other 12 fell through to a
hardcoded `"Keşif Odaklı"`, which students read as their profile type rather
than as "no entry". Worse, with no inventory taken all six scores are 50, the
sort is a tie, the array order survives — R, I, A, S, E, C — and the first
pair "RI" *is* in the table, so **a student who had answered nothing was
given the confident archetype "Teknik Yapıcı".**

*The strength tags ranked incommensurable scales against each other.* The
pool mixed RIASEC interests, Big Five traits and one MPQ scale on a single
0–100 axis and took the top four. Different instruments, different meanings,
no shared norm. One member (`cultural_empathy`) belonged to the retired
battery and sat permanently at 50. `realistic` was also mislabelled "Problem
Çözme"; Realistic is the hands-on orientation, and problem solving is closer
to Investigative.

### Fixed by deletion, not repair

- The readiness score and its bands are **gone**. In their place the strip
  shows the languages the student actually recorded: *"Almanca C1 · İngilizce
  C1"*. An input, not an index.
- The archetype appears **only when the table holds that pair**. Otherwise the
  letters themselves are shown (*"İlgi profili: R – S – E"*). With no
  inventory taken the strip says so plainly.
- Tags come from **RIASEC's own six scores only**, top three, and `realistic`
  is now "Uygulamalı / El Becerisi".
- `PROFILE_NARRATIVES` — 2,600 characters of un-normed interpretive prose
  about personality types, referenced by nothing — deleted.

**Why deletion rather than a better formula.** There is no instrument behind
an international-readiness construct in this product. Inventing a second
formula would repeat the original error with better arithmetic. *When the
measurement does not exist, the honest output is the input.*

---

## Part 12 — Three more claims the report could not support (3 December)

Found by reading the generated report against the engine, after the DNA strip
fix. All three are the same shape: **a weight stated in the interface that the
engine does not apply.**

**F25 — "MPQ-40 puanları eşleşme skorunun %40'ını oluşturur."** The report
carried a full Kültürlerarası Uyum Profili panel — five scales, all showing
50/100 because the battery was retired in November — closing with that
sentence. The MPQ contributes **nothing**: the battery is gone from the
inventory flow, the fields are never written, and the Stage 3 `cultural_fit`
term is a dead constant. The panel and the claim are deleted. A sixth bar in
the same panel, "Stres Yönetimi (OFFPP)", duplicated `emotional_stability`
already shown in the OFFPP section under its own name.

**F26 — "UCAF skorları bölüm ağırlıklı eşleşmede %10 paya sahiptir."**
`verbal_logic_score` and `quantitative_reasoning_score` appear **zero times**
in `matching.py`. The share is 0%. The section is otherwise honest — it says
the test is not ready and labels both bars as neutral placeholders — so the
sentence was corrected rather than the panel removed. *Two independent
weight claims in one report, neither true, is not a slip; it is what happens
when interface copy is written from a design document instead of from the
code.*

**F27 — the report silently showed the blended ranking.** Section 6 listed
`results.results` under "En İyi N Eşleşme". That is the ranking *with* the
inventory applied. The results page, since the Academic 10 / Fit 5 split,
shows the academic ranking separately — so a student who had just taken the
inventory saw one order on screen and a different order in their report, with
nothing explaining why. The heading now states which ranking it is, and says
whether the inventory was included.

*Observed by the user before it was found in code: "in the report it shows
the results and the top of the list is different than academic list."*

### The pattern across F23, F25, F26 and F27

Four defects in two days, all interface copy asserting a relationship to the
engine that the engine does not have — a readiness index with no instrument,
a 40% weight that is 0%, a 10% weight that is 0%, and an unlabelled ranking.
The engine itself was correct in every case. **The product's transparency
claim is only as good as its least-checked sentence**, and interface strings
were the part never checked against the code.

Worth a standing rule: *any sentence in the interface that names a weight, a
share or a score must cite the constant it comes from, or not be written.*

---

## Part 13 — The suppression rule applied to one surface only (3 December)

**F28 — the results page withheld the fit ranking; the report and the parent
summary led with it.**

On screen the student was told, in an amber panel:

> *"Uyum sıralaması bu profil için gösterilmiyor. Uygun programların puanları
> birbirine çok yakın (ilk 60 arasında yalnızca 1.5 puan fark var). Envanterin
> bu listede anlamlı bir ayrım üretmiyor."*

The same student's report then opened with a list headed "En İyi 382 Eşleşme"
whose top five were **Politecnico di Milano BSc Design, Freie Universität
Berlin International Relations, TUM Architecture, University of Education
Music, University of Cologne Art** — against an Akademik İlk 10 of TUM
Computer Science, TUM Architecture, LMU Biology, RWTH Mechanical, RWTH
Electrical, KIT Computer Science.

Almost entirely different, and in a legible direction: the student's dominant
RIASEC code is **A**, and the report's leaders are the Artistic-coded
programmes. **The reordering the product had just declared untrustworthy was
being used as the primary ranking everywhere else** — including the parent
summary's financial plan, which costed those five, and the email sent to the
parent.

**Why it happened.** `report/page.tsx` rendered `results.results`, which is
the blended ranking. The results page, since the Academic 10 / Fit 5 split,
leads with the reconstructed academic ranking. Nobody reconciled the two
surfaces when the split was built.

**Why it matters more than an inconsistency.** The suppression rule exists
because a 1.5-point band means rank changes carry no information. Acting on
that judgement in one place and ignoring it in two others is worse than not
having the rule: the student is told the inventory cannot separate these
programmes, and the parent — the payer, the consent holder — is handed a
shortlist produced by exactly that separation.

**Fixed.** `academicOrder()` reconstructs the academic ranking from
`assessment_climb` and is now used by the report list, the parent summary's
top three and the email to the parent. One ordering across every surface, and
it is the one the suppression rule says to trust.

*Observed by the user: "Sonuçlar sayfasında uyum gösterilmiyor diyor ama
raporda ve aile özetinde uyum sonuçları üst sırada çıkıyor."*

**F29 — a report section for a test that does not exist.** "Kariyer Süper
Gücü (UCAF)" rendered two progress bars at 50/100 for an aptitude battery
that has never been written, under a claim that the scores carry 10% of the
match weight — they carry none (F26). The panel labelled itself "Yakında:
Test Hazırlanıyor", which made it honest about the test and dishonest about
the weight. Removed entirely: a placeholder for an unbuilt instrument does
not belong in a student's report, however carefully it is captioned.

---

## Part 14 — Two defects introduced by yesterday's own fixes (3 December)

Both were caused by changes made earlier the same day. Recording them matters
more than the fixes: a correctness fix with no thought for the state it leaves
the interface in produces a worse experience than the bug it closed.

**F30 — clearing the cache sent the student back to the start.**

F11 was fixed by calling `invalidateMatchCache()` after an inventory, so a
stale ranking could not outlive the answers that changed it. Correct, and it
left `results` null on the next page load. The results page renders its
pre-match gate whenever `results` is null — so finishing the inventory looked
like losing everything: the academic list the student already had was gone and
an "Üniversiteleri Eşleştir" button sat where their results had been.

Nothing was lost and nothing was re-fetched, because the only thing that ran
matching was a button the student had already pressed once. *The cache was
treated as the source of truth for whether a student had asked for results.
It is not; the profile is.*

Fixed: the provider now re-runs matching automatically when the cache is empty
but the profile is complete, guarded by a ref so a genuine failure surfaces as
an error instead of a retry loop. **Invalidating a cache is our bookkeeping,
not a reason to ask the student again.**

*Diagnosed by the user before it was found in code: "Envanteri tamamlayıp
sonuçlara tıkladığında süreç başa dönüyor."*

**F31 — the completion message promised a section that no longer existed
anywhere.**

The assessment page said, on finishing both batteries: *"Raporundaki **Sana
Uygun 5 Program** bölümü açıldı."* Three things were wrong with it by this
point in the day:

1. That section lives on the **results page**, not in the report.
2. It opens only when the score band is wide enough — on a broad-eligibility
   profile it is withheld with a stated reason (F17), so "açıldı" was not
   something the page could know.
3. After F28 the report follows the academic ordering, so there is no
   inventory-ordered content in the report at all.

A student who completed both batteries was therefore told to look in the
report for a section that was on another page, might not exist, and had just
been removed from the place named. Wording on all three strings now describes
what the inventory does — surface programmes the academic ranking buries —
without naming a location or promising the section will appear.

### The lesson worth keeping

F30 came from fixing F11; F31 came from F17 and F28 landing on copy written
before either existed. **Interface text is state**, and it went stale the
moment the behaviour behind it changed. Every fix in Parts 8–13 touched
behaviour; only this one went looking for the sentences that described it.

---

## Part 15 — F32: the suppression rule asked the wrong question (4 December)

**The rule.** When the Academic 10 / Fit 5 split was built, the fit list was
gated on `score_band(baseline) >= 4.0` — the spread between the 10th and 60th
programme in the ranking a student would get with no inventory. The reasoning:
*a narrow band means a small nudge reorders dozens of places, so the climb is
score compression rather than signal.*

**Why it was wrong.** That reasoning only holds if the nudge is small
**relative to** the band. It never checked. Measured against the live profile
that raised the question — RIASEC A75 S75 E50 C35 I15 R0, an Abitur holder
with a €20k budget and German C1:

| | |
|---|---|
| Baseline band, 10th–60th | **3.50 points** |
| Assessment effect, best-helped minus least-helped | **7.00 points** |
| **Effect ÷ band** | **2.0×** |

The inventory moves scores twice as far as the entire academic spread. It is
the dominant signal in that ranking, not noise within it — and it was lifting
**Social and Cultural Anthropology (320→39), Communication Science (331→52),
Arabic Studies (295→23), International Liberal Studies (324→63), Religious
Studies (298→60)** out of the bottom third. Every one of those is right for an
Artistic-Social profile. All were withheld.

**The logical error, stated plainly.** Two claims were treated as one:

1. *The academic ranking carries little information.* True — that is the open
   `quality_score` gap, recorded as F17.
2. *Therefore the fit ranking carries little information.* **Does not follow.**

When academic criteria cannot separate the eligible options, interest is the
correct tiebreaker, not a discredited one. **A flat band is a reason to show
the fit list, not to hide it.**

**How widespread.** Re-running all six personas plus the live profile:

| Profile | Band | Effect | Old rule | New rule |
|---|---|---|---|---|
| P1 Zeynep | 7.10 | 6.70 | open | open |
| P2 Can | 7.60 | 6.60 | open | open |
| P3 Elif D. | 1.60 | 6.90 | **suppressed** | open |
| P4 Mert | 2.60 | 6.80 | **suppressed** | open |
| P5 Deniz | 3.50 | 6.50 | **suppressed** | open |
| Live ASE profile | 3.50 | 7.00 | **suppressed** | open |

**Four of five students who completed the inventory were shown nothing for
it.** The product's single differentiator against every competitor was
invisible to eighty per cent of the people who paid twelve minutes for it. The
effect is 6.5–7.0 points in every case tested; it never once failed to
separate.

**The fix.** The gate now measures the effect itself —
`FIT_LIST_MIN_EFFECT = 1.0` point of spread between the programme the
assessment helps most and the one it helps least. That still excludes the
genuinely inert case the original rule was reaching for, where every programme
moves by the same constant and nothing reorders. It no longer withholds a real
signal because the baseline happened to be flat.

The narrow band now appears in the interface as the *reason* for the section
rather than an excuse for its absence: *"Uygun programların akademik puanları
birbirine çok yakın — bu yüzden ilgi profilin belirleyici oluyor."*

**On how this was found.** The user filled in an inventory deliberately
opposed to her academic profile, got nothing, and said so: *"akademik profile
zıt bir envanter doldurdum ama yine uyum sonuçlarını getirmedi… bu kuralı
silelim."* The instinct was right and the measurement above is why. *A
threshold set from five personas and never re-examined became the thing that
silenced the feature it was meant to protect.*

---

## Part 16 — Why Arabic Studies (4 December)

Asked after the fit list opened: *"Arabic studies? Why? How? … it feels like
we have no algorithm and the results are random."*

They are not random. The chain is short enough to write out in full.

**Step 1 — the programme's Holland code came from two words.**
`build_catalogue.py` scores each programme's title and subject tags against
`riasec_keywords.json`, a hand-written table of about 120 keyword → letter
weightings. For *"Intercultural Studies Arabic Studies Islamic Studies"*:

| keyword matched | weights |
|---|---|
| `cultural` (inside "Inter**cultural**") | A 2, S 2 |
| `studies` | A 1, I 1 |
| **total** | **A 3, S 2, I 1 → code `ASI`** |

*"Social and Cultural Anthropology"* matched `social` and `cultural` the same
way and became `SAR`.

**Step 2 — the student's profile was A 75, S 75.** Centred cosine between an
A/S student and an A/S/I programme is near its maximum, so the interest term
pushed both programmes up by about 5 points — against an academic band of
3.5. They climbed from rank 275 and 300 into the twenties.

**The engine did exactly what it was built to do.** The output is correct; the
input is thin. Two keyword hits on a title is a weak basis for a claim about
what a programme is like, and the record says so — `riasec_source:
"mapped_from_subject (2 keyword hits)"`, `verification_status: "Inferred"`.

### What this actually exposes

**RIASEC describes a style of work, not a subject.** Holland codes were built
for vocational guidance: hands-on, analytical, creative, helping, persuading,
organising. They were never meant to choose between Arabic Studies and
Anthropology. So the engine was right that this student belongs in
humanities and social fields rather than mechanical engineering — a real and
useful finding, and the opposite of random — and it had no way to choose
*which* humanities field.

**The information to choose was collected and could not be used.** The same
student entered career goal *"Yazar"* and interests *Psychology, Art &
Culture, Philosophy*. Those are matched against each programme's
`career_tags`, and every one of the 300 harvested records has
`career_tags: null` (F21). The system knew enough to say "not engineering"
and held the data to say "writing and philosophy, not Arabic" — and could
not connect the two. **This is F18–F22, seen from the user's side.**

**F33 — a programme matching no keyword silently becomes `RIA`.** When the
keyword table scores nothing, every letter sits at zero and the tie-break
returns the fixed RIASEC order's first three. One catalogue record has
`mapped_from_subject (0 keyword hits)` and therefore carries the most
Realistic-Investigative code available, derived from alphabetical order. The
same failure as the empty-profile archetype in F23: *no signal rendered as a
confident value instead of as absence.* Zero hits should yield no code and a
neutral interest score.

---

## Part 17 — F34: "visa" is claimed, not provided (8 December)

Raised by the user reading a draft that said the product shows programmes a
student can "enter, afford and obtain a visa for": *"do we provide any visa
information? the visa promise is huge."*

She is right, and the code is worse than the draft implied.

**What the engine actually has.** Stage 5 — weight 0.20 of the final score —
contains three things:

| | What it is | Provenance |
|---|---|---|
| `VISA_DIFFICULTY` | A hardcoded dictionary: Germany 85, Netherlands 80, UK 65, USA 55 | **None.** No source, no date, no verification record. Twelve numbers typed into the file |
| `financial_proof` | The sum a student must show for a residence permit — €11,208 for Germany (§20 AufenthG), €13,500 for the Netherlands (IND) | **Inferred**, confidence medium and low, `last_verified: null` |
| `post_study_work_months` | 18 for Germany, 12 for the Netherlands | No verification record |

**The problem.** `VISA_DIFFICULTY` is an unsourced judgement that carries
one fifth of the ranking weight — the same class of defect as F24, and
larger, because it applies to every programme rather than eleven. It is not
visa information; it is a country-level opinion about how hard a visa is.

**What may honestly be claimed.** Diploma recognition, with sources
(anabin/KMK, Nuffic; 11 Verified, 13 Inferred, 1 Unknown). And the financial
proof amount, labelled Inferred. Nothing else. The product does not advise on
visas, does not estimate approval odds, and must not say it does — for a
Turkish student applying to Germany, a visa promise is the single most
damaging thing it could get wrong.

**Action.** Remove "visa" from every outward-facing description. Either
source `VISA_DIFFICULTY` or remove it and redistribute Stage 5's weight. Until
then the product's own wording should read *"can enter and afford"*, and the
financial-proof figure should be presented as the amount to prove, not as
advice on obtaining the permit.

---

## Part 18 — The weight audit: six unsourced signals removed (16 December)

A day spent asking one question of every input in the scoring engine: *where
does this number come from, and how many records actually have it?* The answer
was worse than expected, and two of the problems were introduced by fixes made
earlier the same day.

### What was removed, and why

| Signal | Weight it held | Why it went |
|---|---|---|
| **F34 · `VISA_DIFFICULTY`** | 9.0% | Twelve numbers typed into the file (Germany 85, UK 65, USA 55). No source, no date, no published index they correspond to. It was never visa information — it was an opinion about how hard a visa is, to two significant figures |
| **Motivation** | 3.75% | Matched the student's career goals against `career_tags`, present on **94 of 994** records. The other 900 returned a flat 65. A student's answers could only ever lift the ninety-four programmes we wrote ourselves — F21, made worse by the UK import (94-in-394 became 94-in-994) |
| **Academic rigour penalty** | up to −25 points | Compared the student's tolerance for intensity against `high_workload`. That field is set in build_catalogue.py as `inst == "UNIVERSITAET"` — it is institution type renamed. Absent entirely on the 600 UK records |
| **`prefers_small_city`** | part of 6.3% | `city_small` exists on **156 of 994**, and the question duplicated `urban`, which asks the same thing from the other side |
| **Cultural fit** | 6.3% | Averaged five MPQ-40 scales. The MPQ-40 was withdrawn on 3 December (F2, F10), so `mpq_completed` has been permanently False and the term returned a constant 50 for every record |
| **F22 · `quality_score` / `ranking_tier`** | 12.7% | Six numbers (52, 55, 62, 72, 82, 92) assigned by hand from a tier the same hand chose. **94 of 994**, no source — no ranking named, no year, no link. A seeded TOP_50 programme collected **3.82 points** before anything about the student was considered |

### Two defects found in the same day's own fixes

**Sperrkonto ran backwards.** `SPERRKONTO_LIMITS` holds three countries, and a
country missing from it scored **100**. So 664 of 994 programmes were handed
full marks on financial proof while the 330 that *are* in the table could fall
to 30. A budget-constrained student saw tuition-free German programmes pushed
below £21,500 British ones, on a measure of affordability. An absent country
is now scored neutral, as an unsourced tuition is.

Worse: removing `VISA_DIFFICULTY` that morning redistributed its weight and
raised this broken term from 5% to 9% before anyone checked it worked.

**Admission probability does not vary by programme.** The GPA ladder returns
the same number for all 994 records; only a small subject bonus and the
language check differed. A term named "admission probability" that cannot tell
one programme from another is restating the student's GPA — and the
redistribution that morning had just raised it to **21.6%**, the largest single
term in the engine.

Two sourced signals were sitting unused in the catalogue: `admission_mode`
(DAAD/HRK, whether a German programme is capped — 300 records) and the UCAS
tariff distribution in Discover Uni's TARIFF table, from which a mean entrant
tariff can be computed (598 records; national median 116, quartiles 99/149).
Both are now read, each only inside its own system, because a German *numerus
clausus* and a UCAS tariff of 144 are not on a common scale.

Note that `ucas_tariff_population` had been stored as if it meant difficulty.
It is TARPOP — a headcount. The field was removed and replaced with the
computed mean.

### Two coverage gaps closed

`discipline_broad` existed on the 600 UK records (from CAH codes) and on none
of the other 394. Build the field-of-study term on that and it would have
worked for the UK and nowhere else. Now 994 of 994, each recording its method
in `discipline_source`.

`primary_riasec` existed on 393 records and on **none** of the 600 UK imports —
so the interest term, 9.8% of the score, returned a flat 50 for 60% of the
catalogue. Now 994 of 994, by the same keyword table and the same provenance
string the German records use. UK codes rest on a median of 3 keyword hits
against the German median of 6; the asymmetry is structural (a short course
title against a full subject description) and is recorded per record rather
than papered over.

Both gaps were introduced by the UK import itself, four days earlier.

### Final weights

Stage weights: S1 0.28 · S2 0.00 · S3 0.49 · S4 0.13 · S5 0.10.
Stage 5 fell from 0.20 because what remains in it — financial proof and the
post-study work window — is country-constant, and 95% of the catalogue sits in
three countries.

| Dimension | % of final score | Records with data |
|---|---|---|
| Admission probability | 21.6% | 994 (programme-side signal on 898) |
| Financial fit (tuition) | 20.6% | 994 |
| Interest (RIASEC) | 9.8% | 994 |
| Personality | 8.1% | 994 |
| Lifestyle (city) | 6.9% | 156 |
| Skills | 6.7% | 994 |
| Post-study work | 5.5% | country constant |
| Cost of living | 5.2% | 994 |
| Financial proof | 4.5% | 3 countries + neutral |
| Industry demand | 3.4% | 94 |
| Climate / safety / transit | 7.7% | 156 |

Weight resting on fields present in all 994 records: **46% → 72%.**

### The measure that was wrong

72% is coverage, not discriminative power, and celebrating it was a mistake.
A term can have data on every record and still return the same value for all
of them — which is exactly what admission probability did before today, and
what post-study work still does. The question worth asking is not "how many
records have this field" but **"can this weight separate one programme from
another"**. On that measure roughly 36% of the score currently discriminates
on complete data.

### What this cost, honestly

Removing the prestige term changed the rankings visibly. A high-budget student
now sees Fulda University of Applied Sciences and UCL at the same score,
because with cost and admission both non-binding there is nothing left to
separate them. The engine is no longer asserting a judgement it could not
source — and it also can no longer answer "is this a well-regarded
university", which students will ask.

The catalogue holds **no ranking position anywhere**. The only sourced
quality-adjacent data is the UK outcome set — LEO and Graduate Outcomes
earnings on 584 records — and earnings are not quality: mapping them would
push medicine and economics above music and education at every institution,
which is a statement about labour markets.

A sourced ranking signal is now the largest open gap. QS and THE are
commercial products, so licensing comes before engineering; U-Multirank,
CWTS Leiden and ARWU are the candidates to check, one at a time, the way the
Netherlands and the UK were checked.

### Still open after this pass

- 96 seed records have no admission-difficulty signal — and they include TUM
  and Politecnico di Milano, which are genuinely hard to enter. An open-access
  German Fachhochschule currently gets a −6 bonus where TUM gets nothing
- Industry demand: 3.4% on 94 records
- City data: 14.6% across lifestyle, climate, safety and transit, on 156
- `POST_STUDY_WORK` is checkable published policy but carries no source record
  in the code

---

## Part 19 — F35, F36: the language gate, found by a real profile (16 December)

A verbal/creative profile entered by hand: Cağaloğlu Anadolu Lisesi, DSD II,
GPA 3.6, Turkish C2 / English B2 / **German B1**, YKS Sözel, Turkish Literature
90, History 90, career goal "Yazar", RIASEC **ASE** (A 75, S 75, E 75, I 35,
C 35, R 25), budget $20,000.

### F35 — The diploma that the engine never read

`app/data/high_schools_turkey.json` records, per school, the languages it
teaches in and whether its diploma exempts the holder from a language test:

```
Cağaloğlu Anadolu Lisesi · DSD_TRACK · language "German, Turkish"
language_test_exempt: true
german_entry_status: "Conditional H+ (DSD II + YKS placement or Studienkolleg)"
```

**The engine never opened that file.** `language_test_exempt` and
`studienkolleg_exempt` return zero matches across `app/services` and
`app/routers`.

So the student was scored on her self-reported "German B1": a 15-point
penalty on every German-taught programme and a warning icon in the interface,
while holding the exact certificate that German universities accept in place
of a language test. The strongest document in her file was in our own data,
unread.

The form compounds it. It accepts DSD_TRACK and "German B1" together without
a word, although DSD II certifies German at the level required for university
entry. Either the student misread the self-assessment or she does not hold the
diploma, and the form should ask which.

Fixed: `_exempt_language_codes()` reads the school record and the Stage 3
language block honours it. Verified per school — DSD and Abitur schools return
DE, the French lycées return FR, and the AP5_TRACK schools return nothing,
because the data says their graduates still sit IELTS. An unknown school
returns nothing, so no school can gain an advantage by not being in the list.

### F36 — The language gate existed for German only

The README describes a hard gate on "missing required language". The code had
one, and it read:

```python
if target_lang == "DE" and target_lang not in lang_map:
```

German only. Every other language passed through to scoring, where the
penalty is at most 20 points on `adm_base` — roughly four points of the final
score, never enough to remove a programme from a list of ten.

The consequence, in this student's own results: **Sciences Po Paris —
International Affairs & European Studies**, taught in French, appeared among
her five recommended programmes. She lists no French at all.

A three-year degree taught in a language the student does not speak is not a
weaker recommendation. It is not a recommendation.

The gate now applies to every language, with two ways through: a diploma
exemption, or the German H+ curriculum carve-out that already existed.
Knowing the language at any level still passes — a CEFR gap is something a
student can close before entry, and the penalty reflects the work.

English was deliberately not carved out. It is the route most students take,
so an exemption would have been tempting, and it would have meant
recommending English-taught degrees to someone who never listed English.

Blocked counts across the six personas: 313, 321, 4, 4, 18, 313. The two large
figures are the students with no German, and the German-taught share of the
catalogue is 309 — which is what persona P1's own test description says should
happen: *"Almanca yok → DE dilli programlar hard gate ile elenmeli."* The
expectation had been written down and never held.

### Still open from the same session

Found in this profile, not yet fixed:

- **Field of study is still not scored.** Top 10 for a student who wants to be
  a writer: four Computer Science programmes, Sustainable Engineering,
  Molecular Biosciences, two Business. The inventory list returns exactly the
  right programmes — KCL Culture & Media, Goldsmiths Anthropology & Media,
  Schwäbisch Gmünd Music — at academic ranks **665, 649 and 265**. The engine
  knows; the ranking buries it. `discipline_broad` is on all 994 records and
  still not read. Task #14
- **The report states something false.** "Baskın kodunuz ASE — bu profile en
  uygun programlar eşleştirme listesinde yukarıda yer alır." They are at rank
  380 and below. `report/page.tsx:499`
- **Removed signals survive in the interface.** "vize açısından uygun" in two
  places; "+3 puan katkı" and "+2 puan katkı" as fixed strings in
  `report/page.tsx:243,253`; `PRESTIGE_KEYWORDS`, a list of 30 university
  names hardcoded in `match-utils.ts`, driving both the "QS Prestij" badge and
  `categorize()`; and `RANKING_LABELS` in matching.py still producing "QS
  top-100" in card rationales
- **Budget is absent from the fit list.** Against a $20,000 budget it returned
  Albright $57.8k, KCL $44.7k, Goldsmiths $44.4k — three of five above budget,
  labelled "Güvenli Seçenekler", with "Güven: Çok Yüksek"

---

## Part 20 — F37: the removed signals were still speaking (16 December)

Parts 18 and 19 took six unsourced signals out of the scoring path. They did
not take them out of what the product *says*. A student reading the report
this morning was still told why a programme ranked where it did by terms that
no longer rank anything, and in two places by numbers that never existed.

### What was still being claimed

**Three false quantities.** `report/page.tsx` told the student that high
self-discipline was worth "**+3 puan**" and high openness "**+2 puan**" on the
match score. No such constants were ever in the engine — not before the audit,
not after. They were written as encouragement and read as fact. The same block
claimed that a low self-discipline score caused "proje bazlı ve fleksible
müfredatlar **önceliklendirildi**", a prioritisation that was never implemented
and whose nearest relative — the academic-rigour penalty — was deleted this
morning for comparing against `high_workload`, a field that only records
whether an institution calls itself a Universität.

**The visa claim, twice.** `report/page.tsx` and `explore/page.tsx` both
described the academic list as "girebileceğin, bütçene uyan ve **vize açısından
uygun** programlar". `VISA_DIFFICULTY` went this morning (F34) and the IHK PDF
had every visa claim removed on 10 December, but these two sentences survived
both passes. A third string still advertised "**394 program**", a count the
catalogue left behind when the UK import took it to 994.

**A prestige list in four files.** `quality_score` was removed from the engine
this morning as unsourced. The frontend had its own, independent copy of the
same idea: a hardcoded list of ~30 university names — TU Munich, ETH, UCL,
LSE, Bocconi, Sciences Po, Heidelberg, EPFL and the rest — duplicated across
`lib/match-utils.ts`, `lib/evidence.ts`, `results/DecisionDashboard.tsx` and
`results/ComparePanel.tsx`, each with its own slightly different spelling of
the list. It drove:

- the **"QS Prestij"** chip on programme cards, with no QS data anywhere in the
  system and no ranking position, year or source behind the word
- the **"dream"** category (a named university qualified on its own; the gem
  category explicitly excluded one)
- **+8 points** added to the match score in `scoreDream`, and −8 in
  `scoreSafest` — a re-ranking performed in the browser, after the engine had
  finished, on top of a score the engine documents
- **+12 / +10 / −12** adjustments to the employability, international-exposure
  and admission dimensions in `evidence.ts` and `ComparePanel.tsx`
- a signal card reading "**Prestijli üniversite** — güçlü mezun ağı ve işveren
  tanınırlığı", strength 65, whose stated evidence was
  `university_name = "..."` — the name itself, offered as proof
- career-outcome claims: "global işverenler tarafından tanınan prestijli
  derece", "kurumun mezun ağı ve sektör bağlantıları kariyer avantajı
  sağlıyor"

And in the backend, `RANKING_LABELS` was still turning `ranking_tier` into
"QS top-50" and "QS top-100", gating three rationale sentences on it, one of
which told a student that their "3.6/4.0 GPA **QS top-100 kabul eşiğini
karşılıyor**".

### What was done

Every false quantity removed; the self-discipline and openness blocks now
describe a tendency without pricing it. The visa phrase is gone from both
pages, and the stale count corrected. `isPrestige` and all four copies of the
keyword list deleted, with every badge, category condition, score adjustment,
signal card and career claim that depended on them. `RANKING_LABELS` removed
and the three rationale sentences rewritten to keep the evidence that is real —
interest-code distance, GPA, career-tag overlap — and assert nothing about a
ranking table. `ranking_tier` is no longer read anywhere in the engine; it
stays in the data, unused, until a sourced ranking exists.

`npx tsc --noEmit` clean. All six personas pass.

### What this cost, and the lesson

The same one as `quality_score`: the product now says less about institutional
standing than it did this morning, and for a student with the budget for UCL
the five fit cards no longer distinguish it from Fulda. That gap is real and
it is item #19 — a licensed ranking signal with `ranking_name`,
`ranking_position` and `ranking_url`.

The lesson is narrower and worth stating plainly, because it is the second
time in one day the same shape of mistake appeared: **removing a signal from
the scoring path is half the job.** A deleted term leaves behind every
sentence, badge, category and browser-side adjustment that was built on it,
and those keep running. Worse, the frontend had reimplemented the engine's own
discarded idea independently — four times — so deleting it once in Python
changed nothing a student could see. After any signal is removed, grep the
whole repository for its name, its concept, and anything that reads the field
it used.

### Still open from the 16 December profile test

- **Budget is absent from the fit list** (Albright $57.8k against a $20,000
  budget, labelled "Güven: Çok Yüksek"). The confidence label is computed from
  match distance alone and takes no account of budget or language.
- The language warning icon is inconsistent between a known-but-insufficient
  level and an unknown one.

---

## Part 21 — The Netherlands, from a register (18 December)

Access to the **Studiekeuzedatabase** was approved on 17 December and the
first export, API v1 release 26.7, was imported on the 18th. It is run by
Landelijk Centrum Studiekeuze for the Ministry of OCW, and the programme list
comes from DUO's RIO register, so it covers every NVAO-accredited programme in
Dutch higher education. Use is governed by the leveringsvoorwaarden v. 25.1;
LCSK must be credited wherever the data is shown.

**Catalogue: 994 → 1,344.** The Netherlands went from 9 records to 358 —
0.9% of the catalogue to 27%. Half the January pilot is no longer a data gap.

### Why this source is better than the two before it

| | UK (Discover Uni) | Germany (DAAD/HRK) | Netherlands (LCSK) |
|---|---|---|---|
| Non-EEA tuition | nothing — 134 institutions filled by hand | n/a, free | **284/358, programme-level, with the year** |
| Language requirement | nothing | nothing | **256/358, as an IELTS score** |
| Admission restriction | UCAS tariff distribution | admission_mode | **numerus fixus, 45 records, with capacity and deadline** |
| Quality signal | LEO/GO earnings | nothing | NSE satisfaction, 337/358 |
| Licence | CC BY, no agreement | unresolved | free, by signed agreement |

### Three decisions taken, and the reasoning

**The NSE satisfaction average is stored and not scored.** It is a real,
official, sourced quality signal — exactly what was missing when
`quality_score` was removed on 16 December. It is also present on Dutch
records only. Wiring it into the engine would rebuild F22 in a new costume: a
signal on a quarter of the catalogue ranks records by whether data exists
rather than by fit. It sits in the record with its source, its survey year and
its respondent count, to be shown to the student and scored when a comparable
signal exists for the other countries. The UK earnings data is waiting in the
same drawer.

**Three kinds of tuition, and only one of them is ours.** The
`nietwettelijkecollegegelden` table publishes `Non-EU/EAA`, `EU/EAA` and a
generic `Instellingscollegegeld` tariff, and they differ by a factor of five.
The first draft of the importer took the highest of all three — which usually
landed on the right one by luck, and on programmes publishing only an EU/EEA
figure would have shown a Turkish applicant €2,700 for a €15,000 programme.
Non-EU/EAA is now taken where it exists, the generic institutional tariff only
as a fallback and with a note saying so, and EU/EAA never. The fee range moved
from €2,143–€27,435 to €5,200–€27,435, median €14,400.

**`primary_riasec` is not derived from this data yet.** The application asked
LCSK whether computing derived fields from programme descriptions needs
anything further from them. The approval came back as a standard template and
did not answer. `discipline_broad` is still mapped, because that is a
translation of `lcskSector`/`lcskCluster` — a field they supply — into the
twelve-value vocabulary the rest of the catalogue uses, and the mapping is
recorded in `discipline_source`. `primary_riasec` is inferred from programme
text, which is the thing actually asked about, so it is held. The cost is real
and known: the interest term returns a flat 50 for every Dutch record, the
same coverage gap that was closed for the UK 600 two days ago.

### F38 — A Dutch diploma rule the product did not have

The first 358 records went in with `required_curriculum: []`, meaning no
recognition gate at all. Dutch higher education splits in two and the entry
level differs: a hogeschool (HBO) asks for HAVO, a research university (WO)
for VWO. Nuffic, the Dutch credential evaluator, places the Turkish diplomas:

> *"We compare a Lise Diploması to at least a HAVO diploma."* … *"the diploma
> has a higher level than a HAVO diploma, but a lower level than a VWO
> diploma."*
> *"We compare a Teknik Lisesi Diploması to a HAVO diploma for the general
> education component."*
> *"We compare a Meslek Lisesi Diploması to an MBO diploma at level 2 or 3."*
>
> https://www.nuffic.nl/en/education-systems/turkiye/primary-and-secondary-education — read 18 December 2026

So a standard Turkish diploma opens the 156 HBO programmes and not the 202 WO
ones, and a meslek lisesi diploma opens neither directly. Without the gate the
product would have put Leiden, Utrecht and Delft in front of a student who
cannot be admitted to them on that diploma — the problem solved months ago for
Germany, reappearing in a country where nobody had looked.

The gate adds a remediation note rather than refusing, which is how the German
Studienkolleg case is already handled, and the note count already lowers the
admission score. It refuses nothing, because Nuffic states a level of
comparison, not an impossibility, and because two days ago F24 was logged
against exactly this habit of hard-blocking on thin ground. The routes around
the diploma — a foundation year, a completed first year at a Turkish
university, subject exams such as OMPT — are real but are not on the Nuffic
page, so the notes say only what the source says.

### F39 — The register caught a factual error in our own data

Two of the nine hand-written Dutch records were the same programmes LCSK
carries, and five more besides; seven were dropped as superseded, since the
register's version has the fee, the year, the exam score and the fixus status
while the June version had a hand-assigned prestige tier and no source.

One was not a duplicate but a mistake. `nl-tudelft-architecture` described TU
Delft's *Architecture, Urbanism & Building Sciences* bachelor as
**English-taught**, with a B2 requirement and an €18,750 fee. The register
says `taalOnderwijs = nl, 100%`: the programme is taught in Dutch. The product
has been offering a Turkish student, for months, a degree she could not follow
in a language nobody checked. The record now carries `language: "NL"`, the
correction with its source and date, and a note that the fee was never
verified. The language gate excludes it for a student without Dutch, which is
the right answer.

This is the clearest argument for registers over hand-entry that the project
has produced. The error was not a missing field or a stale number. It was a
confident, specific, wrong fact that nothing in the system could have caught,
because nothing in the system knew where the fact came from.

### Still open

- **Dutch-taught programmes are not imported.** 1,035 full-time Dutch-taught
  bachelors exist in the export. The language gate is per-student, so taking
  them would not flood anyone — but a student who declares Dutch currently
  sees nothing, which is the French gate's error in reverse.
- **No foundation-year pathway.** Dutch preparatory programmes are not
  NVAO-accredited degrees, so they are absent from RIO and from this export
  entirely. Germany has `accepts_studienkolleg`; the Netherlands has no
  equivalent field and the concept is not modelled.
- **18 programmes have no discipline.** Liberal Arts and Sciences, PPE,
  International Studies, Security Studies. They are genuinely
  interdisciplinary and `Interdisciplinair` is deliberately absent from the
  sector fallback: an empty field is truer than a guess.

---

## Part 22 — France, and a fee that cannot be stated (18 December)

450 degree-level French programmes imported from the **Cartographie des
formations Parcoursup**, published by the MESR on data.gouv.fr under Licence
Ouverte v2.0 — commercial reuse permitted, attribution required, no agreement
and no key, updated daily. Catalogue 1,344 → 1,794.

Country balance, which had been the UK and Germany and little else, is now
UK 34%, France 25%, Netherlands 20%, Germany 18%. No single country dominates
for the first time since the UK import.

### Why France, for whom

Four entries in `high_schools_turkey.json` give French-taught schooling —
Lycée Français Pierre Loti, Lycée Français Charles de Gaulle, Lycée
Galatasaray, and the Notre Dame de Sion / Saint Benoît / Saint Joseph group.
All four carry `language_test_exempt: True`. (Corrected 18 December, F41:
only Pierre Loti and Charles de Gaulle award the French baccalauréat; the
LabelFrancÉducation schools award the Turkish diploma.)

On 17 December this source was assessed and set aside, on the reasoning that
Parcoursup serves applicants resident in France while a Turkish student would
go through Campus France. **That was wrong for exactly the students who
matter here.** A French bac holder applies through Parcoursup wherever they
live; it is the standard route, not an exception. For this cohort the entire
French catalogue is directly open, and they already hold the language. For
every other student the language gate closes these records, which is the right
answer — they are taught in French.

### F40 — A fee that cannot be stated

The working hypothesis before this import was that a French bac exempts its
holder from the *droits différenciés*, which would have made France the
cheapest strong option in the catalogue for these four schools. Checked
against the source, it is false. The ministry's own FAQ says holding a French
baccalauréat creates no exemption in itself. Exemption is a dérogation granted
case by case on the student's circumstances, and **décret n° 2026-385 of
19 May 2026** capped what each university may grant.

The reality sits between the two stories: at the 2024 intake, 100,400 of the
111,400 non-EU students in scope received a full or partial exemption. So most
students do pay the national rate — but "most" is not a figure to attach to a
named programme, and the 2026 décret has already moved it.

So every French record carries `tuition_unknown`, a note naming the décret,
and the Parcoursup page to check. The dataset's silence on fees stopped being
a gap and became the honest answer. This is the same instinct as the UK
`tuition_unknown` convention and the Netherlands' three tariff kinds, arrived
at from the opposite direction: there, a number existed and had to be chosen
correctly; here, no number exists that would be true.

The hypothesis was mine, stated to Elif as a probable finding before it was
checked. It took one search to disprove. Worth recording because the error was
not in the data — it was in asserting a plausible rule before reading the
source, which is the habit this log exists to break.

### Scope and sampling

Degree-level only: Licence and its sélective/santé variants, BUT, écoles
d'ingénieurs, écoles de commerce, CMI, DEUST. **BTS and CPGE excluded.** A BTS
is a two-year diploma and a CPGE is not a degree at all; placed beside a
three-year licence they invite a comparison that means nothing, and the engine
would score them identically. Both are real routes for a Galatasaray graduate
and belong with the foundation-year work, not here.

Sampled 450 of 6,732 the way the UK 600 were: round-robin across the twelve
discipline groups, capped per institution. The cap counts the *parent*
university, not the campus — the first run let Aix-Marseille take four slots
four times over through "Site d'Aix", "Site de Marseille" and two antennes.
Result: 305 institutions across 166 cities, no parent above four.

416 of 450 carry a discipline. The mapping reads the mention first, then the
institution name where the mention is a level rather than a subject
("Formation Bac + 3" at EFREI, whose name says what it teaches), then the
formation type as a last resort — an école d'ingénieurs teaches engineering
whatever its mention field says. The 34 left empty are genuinely generic:
"Formation valant grade de licence" at Polytechnique and PSL, multi-parcours
BUT strings. An empty field is truer than a guess.

Every record has its Parcoursup course page as `source_url`.

### Still open

- **No language data in the source.** Every record is written `language: "FR"`.
  Some French programmes are taught in English; this source does not say which,
  so the catalogue understates what is open to a non-French-speaker.
- **BTS, CPGE and the foundation-year question** remain one piece of work
  across France, Germany and the Netherlands.
- **1,035 Dutch-taught bachelors** still not imported; the language gate is
  per-student and would handle them, but the cohort is small and the decision
  was to defer past the MVP.

## Part 23 — A French-taught student shown Germany (18 December)

### F41 — Four misses on one profile

A Saint Benoît test profile (LabelFrancÉducation, Sözel: Literature 90,
History 95, Philosophy 85; Turkish C2, English B2) was shown Munich
Electrical Engineering and three Computer Science programmes, all taught in
German, and nothing in France. Four separate faults:

1. **A stale list.** The results page caches its ranking for thirty minutes
   and saving the profile never cleared it, so the header showed the new
   profile above a list computed from the old one. The 1,334 on screen is
   only reproducible with German in the languages or a German-eligible
   curriculum. Profile save now calls `invalidateMatchCache()`.
2. **The school was never found.** The form sent "Saint Benoît Fransız
   Lisesi"; the data held one record named "Notre Dame de Sion / Saint Benoît
   / …", and the lookup was exact. No French exemption, so all 453 French
   programmes were blocked. "Özel Alman Lisesi (İstanbul)" missed its Abitur
   record the same way. Each school now has its own record with `aliases`,
   compared after normalising case and accents.
3. **The grades were never read.** The form saves English subject keys; the
   field-of-study term looked up Turkish labels, and the grade bonuses looked
   for "Mathematics", "History", "Literature". Nothing matched, so every
   programme got a neutral field score. All names now pass through one alias
   table at the start of `run_matching`.
4. **No routing for LabelFrancÉducation.** `FRENCH_BAC_BILATERAL` sat in no
   curriculum set. These schools award the Turkish Anadolu Lisesi diploma
   (labelfranceducation.fr; Saint Benoît brochure 2026), so the curriculum is
   now routed with `ANADOLU_CURRICULA` — Studienkolleg in Germany, HAVO-plus
   in the Netherlands — and French comes in through the school exemption.
   Four labelled schools new to the list (Saint-Joseph İzmir, Tevfik Fikret
   Ankara and İzmir, Küçük Prens) carry no exemption until it is verified.

Same profile after the fix: 1,482 programmes, top ten English Studies,
Creative Business, Social Work, Music and Dance; Sorbonne Humanities at #13;
German-taught programmes closed because no German is listed.

### F42 — The shortlist and the page behind it disagreed

Manual test round, 18 December 2026 (Tevfik Fikret and Hisar profiles, the
same profile edited several times). Five faults:

1. **Two scores for one programme.** The Seç list showed the score frozen
   when the programme was saved; "Değerlendir" opened the live result. Every
   profile edit made them differ. The row now shows the live score, with
   "eklerken N" beside it when the saved number differs.
2. **"Program bulunamadı" for a saved programme.** A programme the edited
   profile no longer qualifies for (French removed, say) is not an invalid
   URL. The detail page now says the profile changed, names the likely cause,
   and offers Profili Düzenle / Shortlist'ten Çıkar. It also waits while
   matching re-runs after a save instead of flashing an error.
3. **The YKS track was never saved.** The form forgot Sayısal/Sözel/Dil/EA on
   every visit and reopened all grade boxes. Worse, switching track hid the
   old boxes but still sent their values, so a student who moved from Sayısal
   to Dil kept being ranked on Mathematics and Physics. The track is now a
   column (`high_school_track`, added by an idempotent ALTER at startup),
   only the visible boxes are sent, and the engine uses the track as the
   field signal when no grade is strong enough to speak.
4. **H+ was read as German.** The language gate let any German H+ curriculum
   into German-taught degrees. H+ is about the diploma; an AP track is H+ and
   teaches in English. A Hisar graduate listing only Arabic got a list of
   German-taught programmes. The gate now uses `GERMAN_TAUGHT_CURRICULA`
   (Abitur, GIB, DSD, Matura).
5. **No English prompt for AP/IB schools.** The form suggested French or
   German for those schools but nothing for English-medium ones. It now
   suggests English for AP and IB curricula.

Still open, product decisions: a language-only profile still sees INSA Lyon
(engineering) in its French top three, because only three French records
carry rich data and field-of-study is 7% of the score; and a profile whose
only language is Arabic gets an empty list rather than programmes with a
language plan.
