# EU AI Act Compliance — Unioptt

**Round 2 · Capstone, Ironhack AI Consulting**
**Author:** Elif Yurdakul · **Date:** 3 December 2026
**Instrument:** Regulation (EU) 2024/1689 (Artificial Intelligence Act)

> **Verification note.** Article and Annex references below were checked
> against secondary commentary, not against the published text of the
> Regulation. Before this document is relied on, each citation should be
> confirmed in the Official Journal version. The reasoning does not depend on
> the numbering, but a defence does.

---

## 1. What the system is, stated for classification purposes

Classification turns on function, not on technology, so the description has to
be exact.

| | |
|---|---|
| **Purpose** | Helps a Turkish school-leaver and their family identify university programmes abroad that they are eligible for, can afford, and whose subject matches their stated interests |
| **Core mechanism** | Deterministic, weighted, rule-based scoring over a programme catalogue. No trained model, no learned weights, no model call in the user's request path |
| **AI component** | An LLM-based retrieval agent that reads official university pages and extracts programme requirements, each with its source and a status. Operator-triggered, runs when the catalogue is built, never during a student's request |
| **Output** | A ranked list of programmes with per-claim provenance, an estimated admission probability, costs, and the obstacles the student would face |
| **Authority over outcomes** | **None.** No agreement with any institution, no role in any admission decision, no data shared with any university |
| **Does it profile?** | **Yes.** Psychometric (RIASEC interests, IPIP personality) and academic profiling of individuals, most of whom are minors |

That last row is decisive, as §2.4 shows.

---

## 2. Classification — step by step

### Step 1 · Is it an AI system within the meaning of Art. 3(1)?

**Partly, and the distinction matters.**

The matching engine is a deterministic rule-based scorer with hand-set weights.
Under a narrow reading it may fall outside the Art. 3(1) definition, which
turns on inference and autonomy. The retrieval agent plainly is an AI system.

We do **not** rely on that argument. Claiming the core engine is not AI in
order to escape a regulation would be exactly the kind of formalism this
product exists to oppose, and the product is marketed to families as
AI-assisted. The whole system is treated as in scope.

### Step 2 · Is it a prohibited practice under Art. 5?

**No.** It performs no social scoring, no emotion recognition, no biometric
categorisation, no subliminal manipulation, and no exploitation of
vulnerability to distort behaviour in a harmful way.

One Art. 5 concern deserves to be named rather than waved past: the
prohibition on exploiting vulnerabilities of a specific group, including by
reason of age. The users are minors making a consequential decision. What
makes this a safeguarding question rather than a prohibition is that the
system is not designed to distort behaviour toward any outcome in which the
operator has an interest — there is no commission, no partner institution and
no placement revenue. The absence of a commercial incentive to steer is not
merely a selling point; it is load-bearing for this part of the analysis.

### Step 3 · Does it fall under Annex III, point 3 (education and vocational training)?

**This is the whole question.** Annex III point 3 covers AI systems intended
to be used:

| | Provision | Does Unioptt do this? |
|---|---|---|
| (a) | to determine access or admission, or assign persons to education institutions | **No.** It has no relationship with any institution and no part in any admission process. A student can ignore it entirely |
| (b) | to evaluate learning outcomes, including to steer the learning process | **No.** It evaluates no learning |
| (c) | to assess the appropriate level of education an individual will receive or be able to access | **Arguably — and this is the live risk** |
| (d) | to monitor prohibited behaviour during tests | **No** |

**On (c), honestly.** The product estimates admission probability and tells a
student which programmes they are eligible for. Read broadly, that is
"assessing the level of education an individual will be able to access."

The argument that (c) does not apply rests on *who is using the system and in
what capacity*. Annex III point 3 is addressed to systems deployed within the
education pathway — by institutions, authorities or others positioned to
affect a person's access. Unioptt is a consumer information tool bought by no
institution, integrated into no admission process, and binding on nobody. It
reports what published rules say — anabin/KMK, Nuffic, each university's own
pages — with the source attached, so the family can check it. A reference work
that states an admission rule is not assessing anyone's appropriate level of
education.

**This argument is defensible, not free.** A reader could take the broad view.
The conclusion below is therefore held with stated conditions rather than
asserted.

### Step 4 · The Art. 6(3) derogation is closed to us

Art. 6(3) allows an Annex III system to be treated as not high-risk where it
poses no significant risk of harm and performs only a narrow procedural task,
improves a completed human activity, detects patterns without replacing human
judgement, or performs a preparatory task.

**That route is unavailable here.** The derogation does not apply to any
system that performs **profiling of natural persons**, and Unioptt profiles
individuals on psychometric and academic dimensions.

The consequence is stark and should be stated plainly in any presentation:

> **If Unioptt falls within Annex III point 3, it is high-risk, with no
> derogation available.** There is no middle position. The classification rests
> entirely on Step 3.

### Step 5 · Conclusion

**Classification: outside Annex III; subject to transparency obligations and
voluntary high-risk-equivalent controls.**

Reasoning, in one line each:

1. Not prohibited under Art. 5 — no manipulation, no social scoring, and no commercial incentive to steer.
2. Not Annex III 3(a) — determines no access, holds no institutional relationship.
3. Not Annex III 3(b) or (d) — evaluates no learning, monitors no test.
4. Not Annex III 3(c) — reports published admission rules with their sources to the family, rather than assessing a person's appropriate educational level within an education pathway.
5. Art. 6(3) therefore never arises; had it arisen, profiling would have closed it.
6. Transparency obligations under Art. 50 apply only in part, since the system is not a chatbot, an emotion recogniser, or a generator of published content. The product's transparency goes beyond what Art. 50 requires, by choice rather than obligation.
7. The AI literacy obligation (Art. 4) applies to providers irrespective of risk class.

### Step 6 · What would change this classification

Written as a watch-list, because two of these are in the commercial plan.

| Change | Effect |
|---|---|
| **A school or authority licences it to allocate or stream students** | Likely Annex III 3(a) or 3(c) → **high-risk**. This is Scenario B in `roi_risk_assessment.md`: the school-licence revenue model is also the route into high-risk classification |
| Integration into any institution's admission workflow | Likely Annex III 3(a) → high-risk |
| Output framed as a determination rather than information ("you will not be admitted") | Strengthens the 3(c) reading |
| Any commission, affiliate or placement revenue | Reopens Art. 5 concerns about steering minors, independently of Annex III |

**The strategic finding:** the second revenue scenario carries a regulatory
cost the first does not. That belongs in the commercialisation decision, not
only in this document.

---

## 3. Obligations that apply

### 3.1 Required

| Obligation | Basis | Status |
|---|---|---|
| AI literacy among staff and operators | Art. 4 | Single operator; documented decision log maintained in `docs/psychometric-findings-log.md` |
| Clear information that the output is AI-assisted advice | Art. 50, general transparency | On the results page: *"Öneriler profilinizle hesaplanmaktadır… kara kutu değil, açıklamalı bir sistem"* |
| GDPR compliance, including Art. 22 on automated decisions | GDPR | See `gdpr_documentation.md` |

### 3.2 Adopted voluntarily, at high-risk level

Adopted because the Step 3 conclusion is arguable and because the school
licence in Scenario B would make them mandatory. Retrofitting them later costs
more than building them now.

| High-risk requirement | Art. | How it is met today | Gap |
|---|---|---|---|
| Risk management system | 9 | Risk matrix maintained with likelihood, impact and mitigation; five of eight risks were found in development rather than imagined | Not reviewed on a fixed cycle |
| Data governance | 10 | Four-state provenance per claim (Verified / Inferred / Needs Review / Unknown) with source and date; `check_country_rules.py` fails the build on an unearned "Verified" | 238 of 394 programmes carry an inferred cost; psychometric scales have no norms |
| Technical documentation | 11 | Outline in §5 | Incomplete |
| Record-keeping / logging | 12 | `prediction_log.py` records every match run with its inputs and outputs, versioned by engine release | Retention period not yet set |
| Transparency to deployers and users | 13 | Per-claim sources; confidence score with stated reasons; published method limitations | — |
| Human oversight | 14 | Advisory only; the family decides; no automated action follows a recommendation | No formal review of outputs before they reach the user |
| Accuracy, robustness, cybersecurity | 15 | Deterministic engine, reproducible outputs, graceful degradation on missing data, no model in the request path | Single instance, no failover |

**The honest reading of that table:** data governance and technical
documentation are the two columns where the gaps are real. Both are recorded
rather than hidden, which is the point of writing it this way.

---

## 4. Conformity Assessment Summary

Prepared as though the high-risk route applied, so that the position is ready
if it does.

**Scope.** The Unioptt matching engine, its retrieval agent, and the report
generated for student and parent.

**Route.** Were the system classified as high-risk under Annex III, it would
fall to internal control (Annex VI) rather than third-party assessment, as it
is not a safety component of a regulated product.

**Findings.**

| Area | Assessment |
|---|---|
| Intended purpose clearly defined | **Met.** See `use_case_definition.md`, including explicit out-of-scope boundaries |
| Risk management proportionate | **Partly.** Risks identified and mitigated; no scheduled review |
| Training and input data governance | **Partly.** No training data exists — the engine is rule-based. Input data carries provenance. Psychometric instruments have no norms and this is published |
| Technical documentation | **Not met.** Outline only; see §5 |
| Logging | **Met in substance.** Every run recorded with inputs, outputs and engine version. Retention undefined |
| Transparency and user information | **Met, and exceeded.** Per-claim sources, stated confidence, and a published record of the method's own limits |
| Human oversight | **Met by design.** The system recommends; a family decides; nothing follows automatically |
| Accuracy and robustness | **Partly.** Deterministic and reproducible. No redundancy; a single instance |
| Post-market monitoring | **Not met.** The pilot is the first planned data collection |

**Declaration that could honestly be made today:** the system is advisory, does
not determine access to education, operates without commercial incentive to
steer, logs every decision with its inputs, and publishes the limits of its own
method. **Declaration that could not:** that its technical documentation is
complete, that its psychometric instruments are validated, or that post-market
monitoring is in place.

---

## 5. Technical Documentation Outline (Annex IV skeleton)

To be completed before any deployment that would bring Annex III into play.

1. **General description** — purpose · users · deployment · versions · what the system does not do
2. **Detailed description of elements and development**
   2.1 Architecture: five-stage scorer, weights and their provenance
   2.2 Retrieval agent: model, prompt, extraction schema, the "model proposes, code decides" rule
   2.3 Data sources: DAAD/HRK, anabin/KMK, Nuffic, Numbeo, catalogue — with licence status for each
   2.4 Psychometric instruments: items, scoring, **absence of norms**, published limitations
   2.5 Derived values: subject-to-RIASEC keyword mapping, country cost defaults — marked Inferred
3. **Monitoring, functioning and control** — confidence scoring · four-state provenance · graceful degradation · band-width suppression of the fit list
4. **Risk management system** — the matrix, review cadence, who owns each risk
5. **Lifecycle changes** — change log, engine versioning, re-verification cycle for catalogue data
6. **Standards applied** — none claimed to date
7. **EU declaration of conformity** — not issued; the system is not currently classified as high-risk
8. **Post-market monitoring plan** — pilot design, metrics, what would trigger withdrawal of a feature

---

## 6. Open questions

1. **Verify every citation** against the Official Journal text before this document is used outside the capstone.
2. **Confirm the application date** for Annex III high-risk obligations; secondary sources give 2 December 2027, unverified here.
3. **Decide the school-licence question before selling it.** Scenario B may convert the system to high-risk. That is a business decision with a compliance price attached, and it should be taken deliberately.

---

**Sources consulted** (secondary; the Regulation text itself was not read for this draft)

- [EU AI Act Article 6(3): When Annex III AI Systems Escape High-Risk Status](https://mmoww.net/ai/laws/eu-ai-act-article-6-3-derogation-exemptions/)
- [The High-Risk AI Systems under the AI Act (Part III): Education, Employment, and Access to Essential Services](https://theaiactguy.substack.com/p/the-high-risk-ai-systems-under-the-21d)
- [EU AI Act High-Risk Classification 2026: Article 6 Guide](https://secureprivacy.ai/blog/eu-ai-act-high-risk-classification-2026-applying-the-draft-article-6-guidelines)
- [Is Your AI System High-Risk? The EU AI Act Classification Guide](https://www.euaiact.com/blog/eu-ai-act-high-risk-classification)

> **Before submitting:** rewrite in your own words, and verify the citations.
> The reasoning is yours to defend — particularly Step 3, which is where the
> conclusion is won or lost.
