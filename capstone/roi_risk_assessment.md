# ROI and Risk Assessment — Unioptt

**Round 2 · Capstone, Ironhack AI Consulting**
**Author:** Elif Yurdakul · **Date:** 2 December 2026
**Currency:** EUR unless stated. USD figures converted at 1 USD = 0.92 EUR.

> **Read this first.** Unioptt has no revenue and has not yet run its pilot.
> Any ROI figure here is therefore a *model*, not a measurement. The
> assumptions are listed in §4 so that each number can be challenged on its
> inputs rather than taken on trust — which is the same standard the product
> applies to its own recommendations.

---

## 1. Costs

### 1.1 Upfront

| Item | Cash | Notional | Basis |
|---|---|---|---|
| Development, 22 Jul – 2 Dec 2026 | €0 | **€16,000** | ~400 h founder time at €40/h. Sweat equity; no cash left the business |
| Recognition research (anabin/KMK, Nuffic) | €0 | €1,200 | ~30 h. 25 rows across 11 diploma types × 2 countries |
| Domain and setup | €15 | €15 | |
| **Total** | **€15** | **€17,215** | |

Two columns because the two answer different questions. Cash out-of-pocket is
what the project has actually consumed: **fifteen euros**. The notional column
is what it would cost a company to commission the same work, and it is the
honest denominator for an ROI a client would recognise.

### 1.2 Ongoing (monthly)

| Component | Provider | Cost | Note |
|---|---|---|---|
| API | Render Starter | €6.44 | $7. Free tier spins down after 15 idle minutes |
| Database | Supabase Pro | €23.00 | $25. Free tier **pauses after a week of inactivity** — unacceptable once real students hold accounts |
| Frontend | Netlify free | €0 | |
| Model inference, product | — | **€0** | The matching engine makes no model call |
| **Total** | | **€29.44** | ≈ €353 / year |

**The structural fact worth stating to a client:** the marginal cost of one
more student is effectively zero. The matching engine is deterministic and
rule-based; `backend/requirements.txt` contains no OpenAI, Anthropic or
LangChain dependency. Cost does not scale with traffic.

### 1.3 Variable cost — the catalogue

Model spend occurs in one place: the research agent that reads university
pages and extracts requirements. It runs **per programme added**, not per
student, so it scales with catalogue growth, which the operator controls.

| Item | Unit cost | Note |
|---|---|---|
| Agent verification of one programme | €0.10 – 0.30 | Search + fetch + extraction |
| Human verification of one recognition rule | 20 – 40 min | The real bottleneck, not compute |

Catalogue at 2 December: 94 original records plus 300 harvested from DAAD/HRK,
every harvested field carrying its source, date and a status of Inferred.

---

## 2. Quantified business value

### 2.1 What Turkish families already pay

A correction to an earlier draft of this document, and an important one. It
assumed families pay nothing for advice because agencies are funded by
university commission. That is wrong: **Turkish counsellors charge the family
*and* take commission from the universities they place into.**

| Service | Price | Note |
|---|---|---|
| End-to-end placement package (university, visa file, accommodation) | **€900 – 1,750** | Agency, per country package |
| **Comprehensive academic planning and school selection** | **€150 – 400** | GPA, language scores, scholarship odds, admission chances as reach/match/safety, several meetings |
| Single-session roadmap consultation (45–60 min) | 1,000 – 5,000 TL | Independent counsellor, not tied to partner institutions |
| Marketplace quotes, individual consultants | 500 – 50,000 TL | Range too wide to be informative; listed for completeness |
| Comparable platform, other market | ≈ €160 | planmyadmission "Advantage" ₹14,999, observed 2 Dec 2026 |

**The second row is the direct comparison class.** Its description — GPA,
language, scholarship odds, reach/match/safety classification, a shortlist —
is what Unioptt produces. The market price for that analysis, delivered by a
person, is €150–400.

This reframes the commercial argument. The objection is not "families will not
pay for advice." They already do. The objection is "why you rather than the
counsellor they know" — and the answer is the conflict the counsellor cannot
resolve:

> A family pays its counsellor for a recommendation. The counsellor is also
> paid by the university it recommends. **The family is paying for advice that
> someone else has already bought.**

### 2.2 The loss the product prevents

| | Amount | Basis |
|---|---|---|
| A wasted application cycle | **€6,000 – 12,000** | One year of living costs plus deferred earnings |
| A wrong-country application round | €75 – 345 | uni-assist fees across 1–10 applications ⚠️ verify current rate |

The largest avoidable loss is not the fee; it is **a wasted year**. Screening
on recognition rules before a family applies is worth more than any plausible
price in a single avoided mistake.

### 2.2 Value to the business

There is none yet, and the honest statement is that the revenue model is
**undecided**. Every route taken by the competitors is closed by design:
commission from universities (Unioku, Craydel), affiliate links (UniPilot) and
agency accreditation all reintroduce the conflict of interest the product
exists to remove.

Three routes remain open. They are modelled below as scenarios, not forecasts.

| Scenario | Mechanism | Price | Anchored to |
|---|---|---|---|
| **A · Verified shortlist** | Matching and report free; paid verification of the student's top five against each university's own pages — deadline, fee, diploma rule, what is missing from their file, each with its quote and source | **€99** one-off | Half the €150–400 paid for the same analysis delivered by a person. Unioptt supplies the analysis without the meetings, so it should not price at parity |
| **B · School licence** | Private schools and counsellors licence it for a cohort | €1,500 / school / year | Roughly one end-to-end package (€900–1,750), spread across a year group |
| **C · Single programme** | €29 to verify one chosen programme | €29 | For families who want one answer, not a shortlist |

**Why the report itself stays free.** It is what proves the product works, it
is what every competitor gives away, and it is the only way the pilot produces
data. Charging for it would suppress adoption at the exact moment evidence is
needed. What is sellable is not the list but the **verification** — visible
labour, with a sourced document at the end of it.

**Why not €150–400.** The boutique service includes a person: several
conversations, judgement, and someone accountable for the answer. Unioptt
supplies the analysis and the sources, not the relationship. Pricing at parity
would claim something the product does not deliver.

---

## 3. ROI

**ROI = (Net Benefit / Total Cost) × 100**

### Scenario A — verified shortlist at €99, 8% conversion

| | 12 months | 36 months |
|---|---|---|
| Students reached | 1,500 | 12,000 |
| Paying (8%) | 120 | 960 |
| Revenue | **€11,880** | **€95,040** |
| Infrastructure | €353 | €1,400 |
| Catalogue build (agent + verification) | €2,000 | €5,000 |
| Verification labour on paid orders | €1,200 | €9,600 |
| Founder time, notional | €16,000 | €32,000 |
| **Total cost** | **€19,553** | **€48,000** |
| Net benefit | –€7,673 | **+€47,040** |
| **ROI (fully loaded)** | **–39%** | **+98%** |
| **ROI (cash only: €3,553 / €16,000)** | **+234%** | **+494%** |

### Scenario B — school licence, 3 schools year 1, 15 by year 3

| | 12 months | 36 months |
|---|---|---|
| Revenue | €4,500 | €40,500 |
| Total cost, fully loaded | €18,353 | €38,400 |
| **ROI (fully loaded)** | **–75%** | **+5%** |
| **ROI (cash only)** | **+90%** | **+531%** |

**Reading these honestly.** On cash the project is already strongly positive,
because it has consumed €15 — a figure that flatters and should not be quoted
alone. On fully-loaded cost, Scenario A repays founder time inside three years
and Scenario B does not. The difference is not effort but price: charging €99
against a market that already pays €150–400 for the same analysis changes the
model more than any assumption about growth.

The honest caveat sits underneath all of it: **the conversion rate is a guess.**
Nobody has yet been asked to pay anything.

### Break-even

| Scenario | Break-even point | Reached |
|---|---|---|
| Cash only | 1 paying student | Month 1 of the pilot |
| Fully loaded, Scenario A | ~200 paying students ≈ 2,500 reached | Month 18–24 |
| Fully loaded, Scenario B | ~12 school licences | Year 3 |

---

## 4. Assumptions

Every figure above rests on these. Each is challengeable, and several are weak.

| # | Assumption | Value | Confidence | If wrong |
|---|---|---|---|---|
| 1 | Founder time valued at €40/h | €16,000 yr 1 | Medium | Linear effect on fully-loaded ROI only |
| 2 | Conversion to paid verification | 8% | **Low — untested** | Craydel reports 25k matched → 1k enrolled (4%). At 4%, Scenario A break-even doubles to month 36–48 |
| 3 | Students reached, year 1 | 1,500 | **Low** | The pilot is 50. 1,500 assumes channel growth not yet demonstrated |
| 4 | Willingness to pay €99 | — | **Medium** | Revised. Families already pay €150–400 for the same analysis from a counsellor, so the price sits below an established anchor rather than creating a new one. What remains untested is whether they will pay it to software instead of a person |
| 5 | Infrastructure cost stable | €29/mo | Medium | Render, Supabase and Netlify all changed pricing during 2026 ⚠️ |
| 6 | Catalogue build €2,000 yr 1 | — | Medium | Dominated by human verification time, not compute |
| 7 | No commission revenue, ever | — | High | This is a product definition, not a forecast |

**Assumption 2 is now the one that decides the business.** Assumption 4 used to
be, and the correction in §2.1 settled it: the market already pays for this
analysis. What remains open is the conversion rate, and the pilot can measure
it without taking a single euro — show the offer after the free report, count
who clicks, charge nobody. Fifty students would narrow the widest input in
this model more than any further modelling could.

---

## 5. Risk matrix

Likelihood and impact on 1–5. Risks marked ● were encountered during
development, not imagined for this document.

| # | Risk | Category | L | I | Score | Mitigation |
|---|---|---|---|---|---|---|
| **R1** ● | **Data licensing.** The programme catalogue draws on DAAD/HRK, whose imprint asserts copyright; an EU sui generis database right (UrhG §87a–e) restricts extraction of a substantial part | Regulatory | 3 | 4 | 12 | Sample limited to 300 records and capped in code at 500; full attribution displayed; permission request to HRK/DAAD opened; parallel route via GERiT and each university's own pages removes the dependency |
| **R2** ● | **Unvalidated psychometrics applied to minors.** No norms exist for any battery; scores are raw Likert sums. A risk rating of minors derived from them was found in production and removed | Ethical | 4 | 5 | **20** | Cross-cultural battery withdrawn; risk rating removed; interpretation moving to within-person ranking; provisional norms to be derived from pilot data; limits published in `docs/psychometric-findings-log.md` |
| **R3** | **Wrong recognition advice.** A family applies on the strength of a diploma rule that turns out not to hold | Operational / legal | 2 | 5 | 10 | Four-state provenance per rule; Verified requires a source URL and date; `check_country_rules.py` fails the build on an unearned "Verified"; the product states it is not legal advice and links the primary source |
| **R4** ● | **Catalogue staleness.** Fees, deadlines and admission rules change annually; 300 records carry status Inferred and no re-verification cycle exists | Technical | 5 | 3 | 15 | Every record carries `last_verified`; agent re-verification scheduled twice yearly against the German semester cycle; stale records surfaced to the user rather than hidden |
| **R5** ● | **Availability.** The API runs on a single Render instance. On the free tier it sleeps after 15 idle minutes; the frontend already carries a 75-second cold-start timeout | Technical | 3 | 3 | 9 | Paid tier removes spin-down; no model provider in the request path, so there is no third-party AI service to fail — two competitors tested on 2 Dec 2026 failed at exactly that point |
| **R6** | **Single maintainer.** One person holds all domain and system knowledge | Operational | 4 | 4 | 16 | Decisions and findings documented as they are made rather than afterwards; co-founder search opened; scripts written to be run by someone else |
| **R7** | **GDPR exposure — minors' data.** Psychometric and academic data on under-18s, with parental consent by email OTP | Regulatory | 2 | 5 | 10 | See `compliance/gdpr_documentation.md`. Data minimisation applied on retiring the cross-cultural battery; consent is DB-persisted and hashed, not in-memory |
| **R9** ● | **Known vulnerable dependencies.** `npm install` on 3 December reported 9 vulnerabilities, 8 high and 1 critical, and npm flags the pinned Next.js 14.2.3 as carrying a security vulnerability with a patched version available | Technical | 3 | 4 | 12 | Not patched before submission: `npm audit fix --force` would move Next across a major version with no time to test, and a broken frontend is a worse outcome than a recorded one. Scheduled as the first task after submission and before the pilot, since the application handles minors' personal data |
| **R8** ● | **Positioning already occupied.** Craydel markets on "outcomes data, not commission rates" while holding ICEF agency accreditation | Commercial | 4 | 3 | 12 | Differentiate on what is demonstrable rather than claimed: per-claim provenance a user can check in thirty seconds, and a published record of the method's own limits. No competitor publishes what failed |

### Highest-scoring risks

**R2 (20) — unvalidated psychometrics on minors.** The only risk scoring 5 on
impact *and* 4 on likelihood, and the only one where harm reaches the user
directly. It was also the one actually found in production, which is why it
carries the highest score rather than the most cautious language.

**R6 (16) — single maintainer.** Unglamorous and the most likely to end the
project.

**R4 (15) — staleness.** Near-certain over time. A recommendation that was
right in December and wrong in March is worse than no recommendation, because
the family has already acted on it.

---

## 6. What would change this assessment

- **A reply from HRK/DAAD** would retire R1 and remove the ceiling on catalogue growth.
- **Pilot conversion data** would replace assumption 2, the weakest input in the model.
- **Any paying customer** would convert assumption 4 from hope into evidence.
- **A second maintainer** would halve R6.

---

> **Before submitting:** replace the ⚠️ figures with checked values and dates,
> and rewrite in your own words. The costs, the competitor price points and the
> risks are all taken from this repository or from sites reviewed on 1–2
> December 2026; the sentences should be yours.
