# Cost & Timeline — Unioptt

> **Rubric: R1 · 15 pts.** Needs a realistic cost estimate and a credible
> timeline, both tied to the actual solution rather than generic figures.
>
> **Draft status.** Figures marked ⚠️ must be confirmed against the live
> provider pages or your own billing before submission. Prices on all three
> platforms changed during 2026.

---

## 1. What this system actually costs to run, and why

The central cost fact about Unioptt is unusual for an AI project and worth
stating first:

**The matching engine performs no model inference.** It is a deterministic,
weighted, rule-based scorer — five stages, hand-set weights, no trained model
and no API call per match. `backend/requirements.txt` contains no OpenAI,
Anthropic or LangChain dependency. A student completing the full flow —
assessment, matching across 94 programmes, explanation, preparation plan —
costs nothing beyond the server time already paid for.

This matters commercially. The usual objection to an AI product in a
price-sensitive market is that per-user inference cost rises with usage. Here
the marginal cost of an additional student is effectively zero, and the cost
base is fixed infrastructure.

Model inference appears in exactly one place: the **programme discovery agent**
(separate repository), which reads university pages and extracts requirements.
That runs per *programme* added to the catalogue, not per student — so it scales
with catalogue growth, which the operator controls, not with traffic.

---

## 2. Current monthly running cost

| Component | Provider | Plan | Cost ⚠️ |
|---|---|---|---|
| API (FastAPI) | Render | Starter web service | **$7 / mo** |
| Database | Supabase | Postgres | see note |
| Frontend | Netlify | Free tier | **$0** |
| Domain | — | — | ~$12 / yr |
| Model inference (product) | — | none | **$0** |
| **Total, current pilot scale** | | | **≈ $7–32 / mo** |

**Why Render Starter rather than free.** The free tier spins a service down
after 15 idle minutes, so the first request after a quiet period waits for a
cold start. The frontend already compensates (`frontend/src/lib/api.ts` carries
a 75-second cold-start timeout and a `warmUpApi()` call), but a prospective user
abandoning a 40-second blank screen is a conversion cost far larger than $7.

**Supabase.** The free tier covers the pilot on paper, but free projects are
**paused after a week without activity** — unacceptable once real students hold
accounts. Pro is $25/month and includes daily backups with 7-day retention,
which is the real reason to move: this system stores personal data belonging to
minors, and losing it is not recoverable by re-running anything.

⚠️ Confirm: Render plan names changed in August 2026 and workspace pricing was
restructured in April 2026. Check [render.com/pricing](https://render.com/pricing),
[supabase.com/pricing](https://supabase.com/pricing) and
[netlify.com/pricing](https://www.netlify.com/pricing) and put today's figures in
the table with the date you checked.

---

## 3. Cost at scale

The fixed-cost structure means the interesting question is not "cost per user"
but "at what point does a fixed tier break".

| Scenario | Students | Infrastructure ⚠️ | Cost per student |
|---|---|---|---|
| Pilot (now) | 50 | $7–32 / mo | $0.64 max |
| Early traction | 1,000 | $32–60 / mo | $0.06 |
| Regional | 10,000 | $150–300 / mo | $0.03 |

Two things drive the increases, and neither is inference:

1. **Database egress and storage.** Every match run is logged
   (`prediction_log.py`) for the product-learning loop. That is deliberate — it
   is how the system will eventually be evaluated against outcomes — but it is
   the fastest-growing stored object.
2. **Catalogue expansion.** Moving from 94 programmes to several thousand is a
   discovery-agent cost (model + search API, paid once per programme) plus the
   human verification time described below.

### The cost that is not infrastructure

**Verification labour is the real cost of this product.** The recognition table
(`backend/app/data/country_rules.json`) currently holds 25 rows across 11 diploma
types, of which 11 are Verified and 13 Inferred. Each Verified row required
reading a primary source (anabin/KMK, Nuffic, ZfA) and recording it. Telling a
family that their child's diploma is accepted is a claim that has to be true, and
no model output substitutes for checking it.

Budget this explicitly rather than hiding it in "development":

| Item | Estimate ⚠️ |
|---|---|
| Verify one diploma × country rule | 20–40 min |
| Re-verify annually (rules change) | same, yearly |
| Verify one programme's requirements | 15–30 min with agent assistance |

Fill these from your own measured time on the German and Dutch rows — you have
done exactly this work, so the figures should be yours rather than estimates.

---

## 4. Timeline — what actually happened

Taken from the repository history, not planned retrospectively.

| Phase | Period | Output |
|---|---|---|
| Build | 22 Jul – Aug 2026 | Matching engine, assessments, profile, report. 17 commits |
| Deployment & hardening | Aug 2026 | Netlify + Render live; minor-consent flow; cold-start handling |
| Evaluation & correction | Nov 2026 | Recognition table; test personas; sensitivity and divergence testing; psychometric review (F1–F10) |

**Scale as built:** 44 Python files / 9,843 lines backend, 41 TypeScript files /
13,097 lines frontend, 94 programmes, three assessment batteries (two after the
November review).

The November phase is worth describing honestly in the presentation, because it
is the part that distinguishes this from a prototype. It produced no new
features. It established what the system could actually support as a claim — and
removed two things it could not: an interest measure that collapsed 94 programmes
into 5 classes, and a cultural-adaptation battery that was mathematically unable
to affect any result while displaying risk labels to minors. See
`../docs/psychometric-findings-log.md`.

---

## 5. Forward timeline

| Phase | Duration | Milestone | Gate to pass before moving on |
|---|---|---|---|
| Pilot | 4 weeks | 50 students complete the flow | Completion rate; qualitative feedback |
| Measurement | 2 weeks | Provisional norms from pilot data | Scale reliability (α) computable and adequate |
| Correction | 3 weeks | Ipsative reporting; OFFPP wired to programme attributes | Divergence test re-run; two-list value confirmed |
| Catalogue | 6 weeks | 94 → 500 programmes | Verification rate sustainable at measured cost |
| Decision | — | Continue / pivot / stop | Evidence of value, not usage alone |

Each row carries a gate deliberately. A plan that only lists what will be built
is weaker than one that states what would stop it.

---

## 6. What would change these numbers

- **Catalogue growth is the dominant variable.** Infrastructure is nearly flat;
  verification labour is nearly linear.
- **Provider pricing moved three times in 2026** across these platforms. Any cost
  commitment to a client should carry a validity date.
- **No inference cost is a current fact, not a permanent one.** If the product
  later adds LLM-generated advice, the per-user economics change completely and
  this section must be rewritten rather than amended.

---

> **Before submitting:** replace every ⚠️ with a checked figure and a date,
> insert your own measured verification times in §3, and rewrite the prose in
> your own words. The structure, the data from the repository and the argument
> are sound; the sentences should be yours.
