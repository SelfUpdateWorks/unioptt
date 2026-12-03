# Strategic Deployment and Commercialisation Plan — Unioptt

**Round 2 · Capstone, Ironhack AI Consulting**
**Author:** Elif Yurdakul · **Date:** 3 December 2026

---

## 1. Where the product stands

| | |
|---|---|
| Status | Live. Frontend on Netlify, API on Render, database on Supabase |
| Catalogue | **394 programmes**, 18 countries. 300 harvested from DAAD/HRK on 3 Dec with source, date and status on every field |
| Recognition rules | 11 diploma types × Germany and the Netherlands. 25 rows: 11 Verified, 13 Inferred, 1 Unknown |
| Assessment | RIASEC interests (30 items) and IPIP personality (46). Optional since 1 December |
| Users | **None.** Partner testing only. A fifty-student pilot is pending |
| Revenue | None. No commission relationship with any institution |

The product works. What it has never had is a user who is not the founder or
a friend of the founder, and every number in this plan is a projection until
that changes.

---

## 2. Phases

### Phase 0 · POC — complete

A LangGraph agent reads official university pages and extracts programme
requirements, returning each fact with the sentence it came from and a status:
Verified, Inferred, Needs Review or Unknown. Python, not the model, decides
whether a fact is complete and whether its evidence holds. An n8n workflow
triggers it and delivers the result to Telegram, logging each run to Airtable.

Documented in `poc/poc_documentation.md`. The architecture principle it
established — **the model proposes, the code decides** — governs everything
downstream.

### Phase 1 · Pilot — 4 weeks, January 2027

**Purpose: find out whether anyone outside this room wants it.** Not to grow,
not to earn, not to add features.

| | |
|---|---|
| Who | 50 Turkish students in their final two school years, plus their parents |
| Channel | Elif's professional network, school counsellors, one Turkish education community already identified |
| Scope | Germany and the Netherlands only. The 394-programme catalogue as it stands |

**Entry conditions — the pilot does not open until these are done**

1. Privacy notice published; retention periods implemented; DPAs signed with Render and Supabase.
2. Analytics consent mechanism in place, or analytics switched off.
3. A legal entity formed. Fifty minors is the point at which personal liability stops being theoretical.
4. API moved to Frankfurt, removing the transfer of minors' data to the United States.

Conditions 1 to 3 are not negotiable against a deadline. They are the
difference between a pilot and an incident.

**What is measured**

| Metric | Target | Why this number |
|---|---|---|
| Completion rate, profile started → results seen | **≥ 60%** | Time to first result was 20–25 minutes before the December change. Competitors show results after nine questions |
| Assessment opt-in, having seen results | **≥ 40%** | First real evidence of whether the instrument is wanted. Impossible to measure while it was mandatory |
| Evidence coverage, claims with a source | **≥ 90% non-Unknown** | The product's core promise, measured rather than asserted |
| Willingness to pay, measured without charging | **≥ 8% click** | Show the €99 verification offer after the free report. Count clicks. Charge nobody |
| Parent engagement, summary opened | **≥ 50%** | The parent is the payer and the consent holder |

**What the pilot also produces, which no amount of planning can:** the first
psychometric norms. Every run is already logged with its inputs
(`prediction_log.py`), so fifty students yield means and standard deviations
for each scale on the actual population. That converts the largest
methodological gap in the product — no norms for any instrument — from a
published limitation into a work item.

**Gate to Phase 2 — all four must hold**

- Completion ≥ 60%
- Willingness-to-pay click-through ≥ 8%
- No recognition rule shown to a student found to be wrong
- At least one family states that the product changed a decision

**If the gate fails:** the pilot has done its job. The honest responses are to
narrow the product to recognition alone, to change the buyer from the family
to the school, or to stop. A pilot that cannot fail is not a pilot.

### Phase 2 · Build out — 3 months, Q2 2027

Conditional on the gate. Three workstreams, in priority order.

**Catalogue depth before breadth.** The agent moves from the POC to scheduled
operation: it verifies catalogue entries against each university's own pages
and promotes them from Inferred to Verified with a quote and a date. Running
nightly through n8n, 300 programmes verify in about ten hours of unattended
time. **This is the single highest-value piece of engineering left**, because
it converts the product's central claim from a design principle into a fact
about the data.

**The permission route runs in parallel.** The catalogue currently rests on a
limited, attributed sample from DAAD/HRK, which is defensible for a student
project and not a basis for a commercial catalogue. A data agreement with HRK
removes the ceiling. The request costs an email and should have been sent
already.

**Then the matching gaps.** In order of what the pilot will have shown to
matter: the Academic / Fit split with its band-width rule; programme quality
signals, whose absence currently makes 300 German programmes nearly
interchangeable; interests matched to the full programme, not only its
three-letter code.

**Netherlands second, not first.** Studiekeuze123 publishes open data, so the
licensing problem that governs Germany does not arise. Germany is finished
end to end before a second country is opened.

### Phase 3 · Full deployment — H2 2027

Opens only if Phase 2 reaches: 1,000 students reached, 8% paying, a signed
data agreement or an independent catalogue pipeline, and a second maintainer.

That last condition is not administrative. One person holding all the domain
and system knowledge is scored 16 out of 25 in the risk matrix, and it is the
most likely way this project ends.

---

## 3. Go to market

### The buyer

The **parent pays and consents**; the **student uses and decides**. Material
written for one does not work for the other, which is why the product
generates two documents from one analysis. The parent summary is reachable
from the student's own page, so the student sees exactly what their parent
will see before it is sent.

### The proposition, stated as it should be said aloud

> A family pays its counsellor for a recommendation. The counsellor is also
> paid by the university it recommends. **The family is paying for advice that
> someone else has already bought.**

That sentence does the work, and it survives scrutiny because the Turkish
market genuinely charges families €150–400 for academic planning while also
earning placement commission.

### Why the obvious differentiator is not available

Craydel, the closest analogue in another market, already markets on "outcomes
data, not commission rates" — while holding ICEF agency accreditation. The
claim is therefore worth nothing; a competitor already makes it while doing
the opposite.

What cannot be copied by rewriting a landing page:

1. **Per-claim provenance.** Every statement carries Verified, Inferred or Unknown, with its source and date. Checkable in thirty seconds.
2. **Recognition answered rather than filtered.** "Will my Anadolu Lisesi diploma be accepted, and on whose authority?" Unioku filters by German language level; nobody answers the diploma question with a citable source.
3. **Published method limits.** `docs/psychometric-findings-log.md` records what was tested, what failed and what was removed. No competitor publishes what did not work, and for a product selling transparency that document *is* the proof.

### Channels, in the order they will be tried

| Channel | Why | Cost |
|---|---|---|
| School counsellors in private Turkish high schools | They meet the exact buyer and are not paid by universities | Time |
| DSD and PASCH school networks | These students hold the diploma that unlocks 288 of the 300 German programmes. The product's structural advantage is largest here | Time |
| Turkish parent communities online | The parent is the payer | Time |
| Search, on recognition questions | "Anadolu Lisesi Almanya denklik" is a question with no good answer online. The recognition table is already the content | Time |

No paid acquisition before the Phase 2 gate. Paying to acquire users for an
unvalidated conversion rate is how a project with €15 of costs acquires
€5,000 of them.

### Pricing

| Tier | Price | What it is |
|---|---|---|
| Matching and report | **Free** | Proves the product works; every competitor gives it away; the pilot needs the data |
| **Verified shortlist** | **€99** | The top five checked against each university's own pages: deadline, fee, diploma rule, what is missing from the file — each with a quote and a source |
| Single programme | €29 | For a family who wants one answer |
| School licence | €1,500 / year | A cohort. **See the regulatory note below** |

Anchored to the €150–400 that Turkish families already pay for the same
analysis delivered by a person. Unioptt supplies the analysis without the
meetings, so it does not price at parity.

> **Regulatory note on the school licence.** A school using the system to
> allocate or stream students moves much closer to "determining access to
> education", which is where the EU AI Act's Annex III begins — and the
> Art. 6(3) derogation is closed to systems that profile individuals, which
> this one does. The school channel is therefore not simply a larger contract;
> it may convert the product to high-risk. See
> `compliance/eu_ai_act_compliance.md` §2.6. **That decision should be taken
> deliberately and priced accordingly, not drifted into because a school asks.**

---

## 4. Stakeholder communication

| Stakeholder | What they need | How | When |
|---|---|---|---|
| Pilot students | To know what the system can and cannot tell them | In-product: per-claim status, stated confidence, obstacles beside every recommendation | Continuous |
| Parents | Whether this is trustworthy and what it costs | Parent summary, reachable from the student's page first | On completion |
| School counsellors | That it does not compete with them | It gives no advice they would give; it checks rules they have no time to check | Phase 1 |
| Universities | Nothing yet | No relationship by design, and this stays true | — |
| HRK / DAAD | A data use agreement | Written request, stating the non-commercial pilot and the attribution already displayed | Immediate |
| Supervisory authority | Nothing unless asked | Register, DPIA and notice kept current | On request |
| A future co-founder | An honest picture, including the gaps | `docs/psychometric-findings-log.md` and this plan | During recruitment |

---

## 5. Commercialisation model

**Direct to family, free at the point of advice, paid for verification.**

The structure matters more than the price. Three models were available and two
were rejected on principle rather than on economics:

| Model | Used by | Rejected because |
|---|---|---|
| University commission | Unioku, Craydel | It is the problem the product exists to remove |
| Affiliate links | UniPilot | The same conflict, disclosed in a footer |
| **Family pays for verification** | **Unioptt** | The only party paying is the party being advised |

The constraint this accepts: a market that is used to advice appearing free
because someone else paid for it. The answer is not to argue, but to let the
free report demonstrate the method and sell only the work that is visibly
work — someone reading five university pages and writing down what they say,
with the quotes.

---

## 6. What would change this plan

- **A reply from HRK** removes the catalogue ceiling and brings Phase 2 forward.
- **A pilot conversion below 4%** means the family is not the buyer; the school channel becomes primary, with the regulatory cost above.
- **A second maintainer** moves Phase 3 from unlikely to plausible.
- **A recognition rule found wrong in the pilot** stops everything until the verification pipeline is built. That is the one failure the product cannot absorb, because it is the one claim families will act on.

---

> **Before submitting:** rewrite in your own words. The figures come from this
> repository, from the market review of 1–2 December and from the compliance
> analysis; the sentences should be yours — particularly §3, which is the part
> you will be asked to defend.
