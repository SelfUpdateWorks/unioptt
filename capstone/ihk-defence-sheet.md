# IHK viva — defence sheet

One page to read on the way in. Everything below was checked against the code
on 10 December 2026.

---

## The market, verified — and the one number to drop

Checked 10 December 2026. **The source is OECD *Education at a Glance 2026*,
not UNESCO.** If you cite UNESCO and an examiner knows the file, that is an
avoidable wobble.

| | |
|---|---|
| Turkish students abroad | **44,000 (2015) → 77,000 (2024)** |
| Germany's share of them | **12% (2015) → 26% (2024)** |
| Germany's rank | **#1**, having passed the US (which held 23% in 2015) |

This is now on **slide 2**, as three figures with the source line under them.

**Why it matters to your argument, in one sentence:** the market moved toward
exactly the corridor whose paperwork is hardest, which is why 300 of the 394
records are German and why diploma recognition is the thing worth verifying.

### ⚠️ Drop the "1.5–2% of a 3.5M pool" line

I could not verify it and the denominator is contested. Türkiye's official
figures (CoHE, Nov 2025) give **2,571,297** in formal undergraduate programmes
and **3,714,449** formal-education students overall — so the ratio lands
anywhere between 2.1% and 3.0% depending on which you pick, and open-education
enrolment makes it moveable again. The absolute numbers already do the work.
**An unsourced ratio is the one thing on your slides an examiner could falsify
in thirty seconds.**

### ⚠️ One word in the suggested elevator pitch

It says the architecture *"ensures full EU AI Act compliance outside Annex
III."* Your own position is weaker and better: **assessed as** falling outside
Annex III, **held with stated conditions**. "Ensures full compliance" is a
guarantee you have not got, from a classification no authority has confirmed.
Say *"assessed as outside Annex III, and the reasoning is documented."*

### Türkiye as testbed — the framing for slide 9

Now on the slide: *"Türkiye is the hardest corridor I know — and the same
architecture serves any non-EU one."*

If asked to expand: the recognition side is genuinely complex — YKS tracks,
Anadolu Lisesi vs. düz lise vs. Meslek Lisesi vs. IB vs. Abitur, anabin
classification. If the engine gets *that* right into Germany and the
Netherlands, India, Vietnam or Brazil are the same architecture with a
different catalogue and rules table. **The code does not change; the data
does.** That is the expansion story, and it is also why the engine is
deterministic.

---

## ⚠️ Then: the claims to correct before you speak

These would be wrong if an examiner pushed on them.

### 1. Do not claim "EU data residency"

The cheat sheet lists it under Data Safety. **It is not done.** The API runs
on Render and minors' data still leaves the EU. Moving to Frankfurt is one of
four conditions that must close before a real student uses the system.

**Say instead:** *"Parental consent under Art. 8 is collected, verified and
stored hashed; the DPIA is complete; Art. 22 human review is offered. EU data
residency and the Art. 28 processor agreements are open items that close
before the pilot — they are on my list, not behind me."*

Volunteering an open item you have scoped reads as control. Claiming a
finished control you do not have is the one answer that can end badly.

### 2. "7 families" → "7 users"

Already corrected in the PDF and deck. The buyer may be an individual.

### 3. "14 countries", never 18

Counted from `programs.json` on 10 December: **Germany 321 · UK 14 · USA 12 ·
Canada 11 · Netherlands 9 · Italy 8 · France 4 · Australia 4 · Ireland 4 ·
Hong Kong 2 · Singapore 2 · Denmark 1 · Japan 1 · Türkiye 1.**

The submitted PDF says 18 — see the section above on defending it. Everything
you say aloud, and the deck, now says **14**. If you have rehearsed "18",
rehearse it again.

### 4. The agent: say "built and proven on two", never "the catalogue is AI-verified"

The honest state, in one breath: **the agent is built, it has run end to end on
two programmes, and nothing in the catalogue carries its output.** Both places
it is designed to run — filling the catalogue, and verifying a student's
shortlist live at €99 — are still ahead.

If a slide or a sentence of yours ever implies the catalogue was built by the
agent, that is the one claim an examiner can disprove by opening
`programs.json`: 300 records labelled `Inferred` from a plain Python harvest,
94 with no provenance fields at all, zero `Verified`.

**Say:** *"The AI pipeline is built and proven on two programmes. The catalogue
it will feed was assembled without it — which is exactly why every record still
reads Inferred, and why running the agent across it is the next piece of work,
not a finished one."*

That answer is stronger than the alternative, because it is checkable.

### 5. Do not say the 94 were "verified"

Gemini's suggested wording calls them "hand-verified and asserted." They were
**asserted, not verified** — the 94 carry no provenance fields at all: no
source URL, no verification date, no record of who entered a value. That is
precisely why the research agent exists. Say **"hand-authored"** or
**"asserted from design work"**.

### 6. OECD, not "OECD/UNESCO"

The checklist pairs them. UNESCO's own figures for 2023 run between roughly
51k and 67k depending on definition; **77,000 (2024) and the 44,000 (2015)
baseline are OECD *Education at a Glance 2026*.** Cite one source, the right
one.

### 7. The humanities→STEM defect is **five** defects, not one unmapped field

Gemini says "`yks_field` never read" and calls it a field-mapping bug. That is
F18 only — one of five, and if you present it as a single wiring mistake an
examiner who reads your own findings log will catch the understatement. The
honest version is stronger anyway, because five independent causes pointing
the same way is exactly why no single unit test caught it.

| | What |
|---|---|
| **F18** | `yks_field` appears **zero times** in `matching.py`. The most explicit statement a student makes about what they want to study is collected and discarded. |
| **F19** | Three of four Sözel subject keys are dead. The form sends `Turkish Literature`, `Social Sciences`, `Philosophy`, `Economics`; the engine looks for `Literature`, `History`, `Social Studies`, `Art`, `Music`, `Mathematics`. Only `Economics` matches. A 90 in Turkish Literature contributes nothing. **The contract was verified on one side of the fork and assumed on the other.** |
| **F20** | The non-STEM bonus is keyed on programme types the catalogue does not use. **13 of 394** records could ever match. |
| **F21** | Career goals match by substring against `career_tags`. All 94 seed records have tags; **all 300 harvested records have none** — and that is where the humanities programmes live. Stated goals are structurally incapable of lifting them. |
| **F22** | Quality is weighted 0.42 × 0.25 = **0.105**. A seeded TOP_50 record scores 95, a harvested record defaults to 65 — a flat **+3.15 points for being one of the 94**, before anything about the student. Of those 94: 41% I-coded, 10% R; only 14% A, 11% S. |

**The one sentence:** *"With eligibility satisfied and cost removed, the only
dimensions left with real variance were admission probability and programme
quality — and quality exists for 94 records, which are mostly STEM. The
ranking reduced to 'eligible, affordable, and one of the ninety-four we happen
to have prestige data for.' Subject relevance never entered it."*

**Why it was not fixed:** the two one-line fixes (dead keys, type table) move
the final score by under half a point. Shipping them would create the
appearance of a resolution without the substance. A real field-of-study term
needs the catalogue tagged by discipline plus a new weighted stage.

---

## ⚠️ Defending the submitted PDF — two sentences in it overstate

**The file is uploaded and cannot be changed. You are defending that version.**
Two lines in it say more than the code supports. You know about both, which is
the whole difference between a correction and a catch.

### What the submitted file says vs. what `programs.json` holds

| In the PDF | What the code shows |
|---|---|
| *"An LLM research agent extracts admission data from each university's own pages and cites the sentence behind every fact, with deterministic checks confirming each one before it is labelled verified."* | The agent is **built and has run on two programmes.** Zero catalogue records carry its output. `verification_status` across all 300 harvested records reads **`Inferred`**, never `Verified`. |
| *"394 programmes across 18 countries — 300 German… and 94 across the other seventeen countries"* | **14 countries.** And the 94 span all 14, 21 of them German. Germany is **321 of 394**. |
| Layer 1 labelled *"offline, scheduled"* | Nothing is scheduled. The run is designed, not automated. |

**Page 3 of the same PDF already contradicts the first line**, in the *Current
maturity* box: *"It has not yet been executed across the full catalogue, so
present records carry the label Inferred."* So the document corrects itself —
badly placed, but it is there, and that matters if anyone questions intent.

### Do not wait to be caught. Say it first.

Raise it yourself at the natural moment — when you reach the architecture, or
in the first breath of Q&A. Thirty seconds, no apology tour:

> *"One correction to the written document before we go further, because I
> found it in my own review afterwards. On page one I describe the research
> agent in the present tense, as though the catalogue were already built from
> it. It is not. The agent is built and proven end to end on two programmes;
> the catalogue was assembled without it. That is why every one of the 300
> register records carries the status 'Inferred' and not one reads 'Verified'.
> Page three of the document says this correctly — page one got ahead of
> itself. And the catalogue spans 14 countries, not 18; Germany alone is 321
> of the 394."*

Then move straight on. **Do not keep returning to it.**

### Why this costs you nothing — and may be worth marks

An AI Manager certificate is not a test of whether your system is finished. It
is a test of whether you can tell the difference between what a system does
and what you hoped it would do, and whether you audit your own claims. You just
demonstrated both — on your own document, without being prompted, with the
evidence to back it.

**If pressed on how it happened, answer honestly and briefly:** *"I rewrote
that section for a reviewer who said the document under-sold the AI. In
rewriting it for emphasis I moved from describing what the agent does to
implying what the catalogue had been through. That is exactly the failure mode
my findings log exists to catch — I had applied that discipline to the engine
and the data, and not to a sentence that was answering a reviewer."*

That answer is better than the mistake is bad. It names the mechanism, not
just the error.

### The evidence, if anyone wants to check

Open `backend/app/data/programs.json`:

- **394** records · **14** distinct countries · Germany **321**
- **300** harvested: `verification_status: "Inferred"` · `data_source: "HRK
  Hochschulkompass via DAAD"` · `source_url` present · `last_verified:
  2026-12-02` · `riasec_source: "mapped_from_subject (n keyword hits)"` ·
  **no** `quality_score`
- **94** hand-authored: **no** `verification_status`, **no** `source_url`,
  **no** `last_verified` — but they do carry `quality_score`, `ranking_tier`
  and `career_tags`
- **`Verified`: 0**

The two agent runs are in `Project-3---Unioptt/reports/` — TU Munich
Informatics and Groningen BSc AI, `.md` and `.json` each.

**One line that turns the whole thing around if you want it:** *"The status
field in that file is the honest answer to your question, and I'd rather you
checked it than took my page one for it."*

---

## The AI lifecycle arc — design → build → audit → retire

This is the strongest thing you have for an **AI Manager** examiner, because
it is the one story a polished demo cannot fake. It has a date at both ends
and a document behind each.

**June 2026 — design.** The product was specified from a structured research
brief: a weighted match coefficient *M = w₁·Academic + w₂·Psychometric +
w₃·Financial*, a three-instrument battery (IPIP-16PF, RIASEC, MPQ-40), a
dual-diploma catalogue, dynamic cost of attendance, and an explainable
rejection protocol. Credible on paper, and it included a cross-cultural
transition-risk score.

**Build.** The coefficient became the five weighted stages. The battery
became the inventories. The 94 seed records were authored by hand from that
brief — which is why six of them are dual-degree records and why Hochschule
Bielefeld, SUNY Cortland and SUNY Albany appear in both documents.

**December 2026 — audit.** The product was used as a student would use it,
not as its builder. Measurement showed the MPQ-40 **could not change any
ranking at all** (F2), and the Culture Map built on it was classifying minors
as adaptation risks on **un-normed** scores (F10). The readiness index reduced
to `42.5 + 5 × (languages at B2+)` — four reachable values (F23).

**Retire.** The battery was withdrawn, the rating removed, the dependent
panels deleted, the limitation published rather than quietly dropped. Three
features gone this cycle for the same reason.

**The sentence:** *"The design that produced this product also specified a
cross-cultural risk score for minors. I built it, measured it, found the
instrument could not carry the claim, and removed it. That cycle —
design, build, audit, retire — is the part of AI management you cannot
outsource to a model."*

⚠️ **Do not show the June rejection text as a feature.** It reads: *"MPQ
Emotional Stability and Personal Autonomy in the lower quartile … high
probability of severe transition stress, homesickness and social isolation."*
That is F10. It belongs in your story only as the thing testing retired.

---

## Two epistemic standards — the real answer on the +3.15 prestige bonus

Better than "data density imbalance", and it is what the code actually shows.

The **94** were authored by hand from the June design, so `quality_score`,
`ranking_tier` and `career_tags` could simply be **asserted**. The **300**
were harvested from the national register by `build_catalogue.py`, which
deliberately leaves those three fields empty. Its own docstring says why:

> *"There is no honest source for them in this pipeline… An invented 70 would
> look like knowledge; an empty field is the truth."*

So a seeded TOP_50 record scores 95 on quality and a harvested record falls to
the default 65 — **+3.15 points on the final score for being one of the 94**,
before anything about the student is considered. The same split explains F21:
all 94 carry `career_tags`, all 300 carry none, so a stated goal is
structurally incapable of lifting a harvested programme.

**The sentence:** *"That was not a density imbalance — it was two epistemic
standards colliding inside one ranking. In one half of the catalogue quality
was asserted; in the other it was withheld because nothing honest could fill
it. Once eligibility and zero tuition removed the other variance, the ranking
fell back to the only records that had prestige data to assert. The fix is not
to invent the missing number — it is to let the verification agent earn it."*

**Why this lands:** the withheld field is the ethically correct choice that
caused the visible defect. Showing that you would rather have a known gap than
a plausible fabrication *is* the governance argument.

---

## The technical question the instructor warned about

*"Which tools and technologies, and how does input become output?"*

→ **Backup slide 12, "The technical workflow."** Put it up and walk the two
bands left to right. Thirty seconds each.

**Layer 1 — AI, runs ahead of time, €0.10–0.30 per programme:** programme name in →
Tavily finds the page → Jina reads it → OpenAI + LangGraph (10 nodes, one
conditional retry loop, `MAX_ATTEMPTS = 4`) extracts each fact with the
sentence it came from → Pinecone RAG over an 18-document corpus adds country
rules → `verify.py` runs four deterministic checks.

**The catalogue** is the only thing the two layers share. 394 programmes, 14
countries, held as a versioned JSON file in the repository — *not* in the
database. Every field: value + status + source quote + date. Supabase Postgres
holds the student side: accounts, profiles, inventory answers, shortlists,
parental consent, analytics.

**Layer 2 — deterministic, every request, under a second:** Next.js form →
FastAPI + Pydantic v2, JWT → hard gates (recognition, language, budget,
exclusions) → `matching.py`, five weighted stages → `prediction_log`,
versioned and replayable → report, parent summary, prep plan, email.

**Stack:** Next.js 14 / TypeScript / Tailwind on Netlify · FastAPI /
SQLAlchemy 2.0 async / asyncpg on Render · Supabase Postgres · LangGraph /
OpenAI / Tavily / Jina / Pinecone · n8n · bcrypt · SMTP.

**Close with:** *"The model proposes, the code decides."*

---

## A live demonstration of the two-layer split — 10 December

**What happened.** The bootcamp's OpenAI service-account key
(`sk-svcacct-…`) was revoked. Running the research agent now fails with a
401 at the first model call.

**What that did to the product: nothing.** unioptt.netlify.app kept serving
ranked, sourced results throughout, because **no model sits in the request
path.** The deterministic engine does not know or care that a key died.

**What it did to the pipeline: stopped it completely.** One revoked credential
from a single provider, and the entire data-verification layer is offline.

**This is the architecture argument, demonstrated rather than asserted:**

> *"Yesterday my LLM provider credential was revoked. The research pipeline
> stopped dead. The product did not notice — every student request kept
> returning the same ranked, sourced result, because nothing in that path
> calls a model. That is precisely the trade I made: the slow, costly,
> variable work sits offline on top of a data file, and the fast,
> deterministic work serves the user. I did not plan to demonstrate it this
> way."*

**And the honest risk it exposes — offer it before you are asked.** The
pipeline has a **single-provider dependency with no fallback**: one vendor for
both chat and embeddings, and until today, a borrowed credential. Mitigations,
in order of cost: own billing account rather than a loaned key (immediate);
a second provider behind the extraction interface (a weekend of work, and the
embeddings path has to move too); and the structural one that already holds —
**failure degrades freshness, never availability**, because a stale catalogue
still serves students while an offline pipeline cannot corrupt it.

Add it to the register as a tenth risk: *vendor credential dependency,
likelihood 4 × impact 2 = 8.* Low score precisely because the blast radius is
contained by the layer split.

---

## The pipeline, node by node — what to say if asked

Six nodes. The shape to lead with: **a human decides what to verify, AI reads
and extracts, code checks, a human reviews whatever failed, and every run is
logged.** Then walk left to right.

**1 · Request a report** — a form the operator fills in, choosing one
programme. It is the entry point, and it is deliberately manual: nothing is
verified automatically, because a person decides what the catalogue spends
money and attention on.

**2 · Run research agent (API)** — posts that choice to the agent's own API.
This is where the AI work happens: a ten-node LangGraph agent finds the
university's official page, reads it, extracts each requirement with the
sentence it came from, and runs four deterministic checks. Two to three
minutes, €0.10–0.30 per programme. It returns a summary and the structured
record.

**3 · Report OK?** — a branch on the response: did the agent return 200, and
is there actually a programme in the result? This is the node that stops a
failed run being written to the catalogue as though it had succeeded. Most
demo pipelines only have a happy path; the branch is the point.

**4 · Write record to Unioptt catalogue** — posts the verified record into the
product, guarded by an admin key. Unioptt translates the agent's
evidence-shaped record into the shape its preparation engine reads, stores
both, and from that moment the Prepare page for that programme shows checked
facts with a source URL and a date instead of country-level inference.

**5 · Notify operator** — tells me the result: how many facts came back
Verified, Needs Review, Inferred, Unknown, and the annual cost. This is a
notification channel for the operator, not a student-facing feature; in
production it becomes the verification status inside the product.

**6 · Run log** — one row per run: programme, the four counts, the cost, the
date, and whether the catalogue write succeeded. The audit trail — what was
checked, when, and what it cost.

**Lower branch · Alert: verification failed** — the failure path. If the agent
or the tunnel is down, this fires instead, and the message names the cause. A
failed run produces an alert, never a silently bad record.

**If asked what happens to Needs Review:** it is queued for a person. Those
facts are stored and labelled, shown to the student as unconfirmed, and never
presented as established. On the last real run, 2 of 8 facts came back Needs
Review after four search rounds — that is the honest yield of automated
verification against a live university site, and it is why the human step
exists rather than being decoration.

---

## If asked about n8n and Telegram

**Do not change the flow tonight.** It runs green, it is screenshotted, the
instructor approved it, and an untested rebuild the night before is the one
risk with no upside. The flow is already defensible as it stands — it just
needs naming correctly.

**What it is:** an **operator run harness**, not a product feature. Six nodes:

> form (operator requests a report for one programme) → agent API → *report
> OK?* → operator summary **(Telegram)** → run log **(Airtable)**, with the
> failure branch wired to its own alert.

**Telegram is the notification channel. Airtable is the audit log.** Neither
is a student-facing feature and neither was ever meant to be.

**The sentence:** *"That flow is the operator harness, not the product. It
proves the agent can be triggered, monitored and logged, with the failure path
handled — Telegram is where the operator gets told, Airtable is where the run
is recorded. In production the notification becomes the verification status
inside the product, and the Airtable log becomes the catalogue's own
verification record. The POC's job was to show the agent can run under
supervision; choosing a chat app was not the point."*

**Why the failure branch matters — mention it:** most POC demos show the happy
path only. Yours routes a failed run to an alert instead of silently writing a
bad record. That is the same discipline as `Needs Review`.

**If you want it to look tidier, the only safe change** is renaming the nodes —
"Notify operator" instead of "Send report summary (Telegram)", "Run log"
instead of "Log run (Airtable)". That means re-exporting the JSON and
re-taking the screenshot. Worth it only if you have spare time and will
re-test; otherwise the words above do the same job with none of the risk.

---

## The traps, with the answer

### 1. "How do you guarantee the agent doesn't extract false criteria?"

I do not guarantee it with the model. I guarantee it with code around the
model. Four deterministic checks run on every extracted fact:

1. the quoted sentence appears **verbatim** on the fetched page
2. the extracted **numbers match the numbers in that quote**
3. the page is on the institution's **official domain**
4. the **intake year** is current

All four are plain Python, not a second model — *the hallucination guard
cannot itself hallucinate.* Pass all four → `Verified`. Fail any → `Needs
Review`, queued for a person, never published as established. Up to four
retries before escalation. And the status is shown to the student on the
result, with the quote and the date.

**If pressed on coverage:** the agent has completed two programmes end to end;
394 records read `Inferred` today, meaning *listed by a national register, not
yet confirmed at source.* I would rather carry an honest low label than an
unearned high one. Promoting `Inferred` → `Verified` is exactly this
pipeline's function and the field is already in the data model.

### 2. "Does B2B school licensing push you into Annex III?"

Clean scope boundary first: Unioptt **determines no one's access to
education, holds no relationship with any institution, and evaluates no
learning.** It reports published admission rules, with sources, to a family.

The school licence is **guidance to students, not allocation or admission by
the institution.** The moment a school used it to stream or allocate a cohort,
that would be a different system under Annex III point 3, and it would need
the full high-risk regime. That is a product decision I have already written
down, not something I would discover later.

**Do not reach for the Art. 6(3) derogation** — it is closed to profiling
systems, so it is not available here and the argument does not need it.

**Anchor:** the pilot is B2C, 50 students, Germany and the Netherlands.

### 3. "Why did you put an unvalidated psychometric battery in front of minors?"

Because I did not know it was unsupportable until I tested it — and the point
is what happened next.

The MPQ-40 was measured and found to be **incapable of changing any ranking**
(F2), and the Culture Map built on it **classified minors as adaptation risks
on un-normed scores** (F10). The battery was withdrawn, the rating removed,
the dependent panels deleted, and the limitation published rather than
quietly dropped.

What survives is **within-person relative ranking** — ipsative congruence, not
population norms — precisely to avoid the false precision of rescaled Likert
sums with no norming behind them. Collecting pilot norms is a scheduled item.

Three features were removed this cycle for the same reason: a readiness index
reducible to `42.5 + 5 × (languages at B2+)`, an archetype fallback, and a
panel reporting on a test that does not exist.

### 4. "What if nobody pays?"

Then I find out in January, for the cost of a pilot, not after building a
company on it.

The report stays **free** — it is what proves the product works and produces
the evidence. What is sold is **verification**: visible labour ending in a
sourced document. Monetisation is not switched on; the pilot measures
willingness to pay without charging — display the offer, count the intent.

**Anchor:** agency placement runs €900–1,750; the academic planning service —
the direct comparison — is €150–400. Unioptt is €99 with the sources attached.

**Break-even:** 7 users or 1 school covers platform costs. 189 users or 12
schools pays me a market rate. The school channel is why the second number is
reachable: one agreement covers a cohort.

**And say this:** *a pilot that cannot fail is not a pilot.* Four conditions
must hold. If they do not, the honest responses are to narrow the product to
diploma recognition alone, change the buyer from family to school, or stop.

### 5. "A human reviews flagged facts — so how does this scale?"

**Concede the real limit first.** 100 orders in the *same hour* is 25 hours of
review. One person cannot do that, and I would not pretend otherwise.

**Then the numbers at the scale that matters:**

| | |
|---|---|
| Review per order | ~10 flagged facts ≈ **15 min** (€10 at €40/h) |
| Break-even volume | **189 users/year ≈ 16/month ≈ 4 hours of review a month** |
| 100 orders in a month | 25 hours ≈ 1.2 h per working day — manageable |
| 100 orders in a day | not possible for one person — needs a queue or reviewers |
| One full-time reviewer | ~**640 orders/month** with a completely cold catalogue |

Review capacity is not the binding constraint for the next eighteen months.
Demand is.

**The structural answer — this is the one to give.** Verification attaches to
the **programme, not the customer**: records are stored by programme slug.
When one student pays to verify TU Munich Informatics, that record enters the
catalogue, and the next student who shortlists it gets it already verified
with zero review. Demand concentrates on a few hundred popular programmes, so
**the marginal review cost per order falls as volume rises.** The €10 is the
price of a cache miss, not a permanent per-order cost.

**What breaks first, and the fixes in order of cost:**

1. **A seasonal spike** at application deadlines, not steady volume.
2. Sell a **48-hour SLA** rather than an instant report, so a queue absorbs
   the peak. The buyer is deciding over months; same-minute delivery is not
   what they are paying for.
3. **Pre-verify the top programmes** before the season — the catalogue is
   shared, so this is work done once for everyone.
4. **Hire reviewers.** The task is deliberately low-skill: open the cited URL,
   confirm the sentence, mark it. Trainable in an hour, precisely because the
   agent already did the finding and the quoting.
5. **Raise the automated pass rate.** Today roughly a quarter of facts come
   back Needs Review. Every point of improvement is a direct reduction in
   human cost, and it is measurable.

**The sentence:** *"It does not scale as a single-person manual step, and it
is not designed to. Verification is cached against the programme, not the
customer, so the cost per order falls with volume. What a spike needs is a
queue and a stated turnaround, not a person working faster."*

**Be ready to add:** the honest reason this is an estimate at all is that
nobody has paid yet. The pilot measures the flagged-fact rate on real
shortlists, which is what turns €10 from an assumption into a number.

### 6. "One maintainer, 14 countries, rules that change yearly — realistic?"

Scored it **16** and did not hide it. Mitigation: every architectural
decision, data model and verification step is documented as it is made —
there is a full handover document — and a co-founder search is open.

On staleness, scored **15**: every record carries the date it was last
checked, so a stale record is *visible* rather than silently wrong, and
re-verification is scheduled twice a year at €158 for the whole catalogue.
That is affordable precisely because the AI is in the pipeline and not in the
request path.

**If pressed on web-structure drift:** that is what `Needs Review` is for. A
layout change makes the quote check fail, which downgrades the record instead
of publishing a wrong number.

### 7. "Isn't a rule-based ranker just… not AI?"

The system is an AI system under Art. 3(1) and the architecture is two layers.
Keeping a model out of the scoring path is a **governance decision with a
price and a payoff**: I give up adaptive ranking, and I get reproducibility,
full traceability of every score to a published rule, zero per-student
inference cost, and an audit story that satisfies the transparency
obligations. For a system advising minors on a decision worth three years of
their life, that trade is the right way round.

---

## Numbers to have cold

| | |
|---|---|
| Catalogue | **394** programmes, **14** countries — 300 German register + 94 hand-authored (Germany is 321 of 394) |
| Agent cost | **€0.10–0.30** per programme · 10–30 chat calls + 6 embeddings |
| Agent architecture | **10 nodes**, one conditional retry loop, `MAX_ATTEMPTS = 4` |
| Verification | **4** deterministic checks |
| Stage weights | S1 **0.25** · S2 **0.00** (disabled) · S3 **0.42** · S4 **0.13** · S5 **0.20** |
| Inside S3 | admission 0.25 · quality 0.25 · financial 0.20 · cultural 0.15 · lifestyle 0.15 |
| Annual cost | **€16,604** = €446 hosting + €158 AI + €16,000 founder time |
| Price | **€99** per user (€88 net) · **€1,500** per school |
| Break-even | **7 users or 1 school** · 189 users or 12 schools at market wage |
| Pilot | **50** students · DE + NL · **4 weeks**, January 2027 |
| Risks | 9 assessed; top three score **20 / 16 / 15**; five were met in development |
| Proven agent runs | **2** — TU Munich Informatics, Groningen BSc AI |
| Market | **44k → 77k** Turkish students abroad, 2015 → 2024 · Germany **#1**, share **12% → 26%** · *OECD Education at a Glance 2026* |

---

## If you only remember five things

1. **"The model proposes, the code decides."**
2. Four deterministic checks, then a human — the guard cannot hallucinate.
3. Outside Annex III because it evaluates no learning and allocates no one —
   and B2B guidance is not allocation.
4. **Design → build → audit → retire.** I removed my own feature when the
   measurement did not support it.
5. Seven users, or one school.

And the number: **394 programmes, 14 countries.**

**And the posture:** every limitation on these slides was found by using the
product, measured, written down, and in several cases fixed by deleting the
feature. That is the work of an AI manager. A flawless-looking system with no
findings log behind it is the thing to be suspicious of.
