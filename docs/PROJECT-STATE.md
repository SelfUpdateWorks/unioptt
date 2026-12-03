# Project state — Unioptt

**Last updated:** 3 December 2026
**Purpose:** one page that says where everything stands. Read this first after
a break, or paste it into a new chat so an assistant can pick up cold.

Keep it current. When something changes, change it here.

---

## 1. Where the deadline is

Round 2 presentation, late Week 9. Slides submitted before the slot on Week 9,
Day 5. Format: 10 minutes speaking + 2–5 minutes Q&A, individual.

**Outstanding before submission**

| | Item | Status |
|---|---|---|
| 1 | Record the MVP demo (2–5 min, **new profile** — the old one has a stale AdaptabilityResult row) | **not started** |
| 2 | Review the deck, then regenerate `presentation.pdf` | pptx done, PDF deliberately not yet made |
| 3 | Rewrite the capstone documents in your own words (bootcamp rule) | not started — prioritise `use_case_definition`, `roi_risk_assessment`, `strategic_plan` |
| 4 | Fix the stale "94 programmes" figure in `use_case_definition.md` §2 | not done |
| 5 | Commit and push everything | 4 files uncommitted, see §4 |

---

## 2. What the thing actually is — the three sentences that matter

These are the ones that are easy to get wrong. They have each been wrong at
least once in writing and were corrected against the code.

**On AI.** Never say "the product has no AI." Say: *"the AI runs in the
pipeline that builds the catalogue, not in the path a student's request
takes."* The first is false at system level and contradicts the EU AI Act
document, which classifies Unioptt as an AI system under Art. 3(1).

**On the catalogue.** Three paths got data in, and only one is AI:
`harvest_daad.py` (plain Python, no AI, 300 records, all marked Inferred),
the agent (AI, Verified with quotes — **0 records in the catalogue so far**,
2 sample reports exist), and 94 hand-written originals with no provenance
fields. The agent did **not** build the catalogue.

**On the agent running for students.** It does not, yet. A student
shortlisting five programmes and the agent verifying them on demand is
Scenario A of the revenue model at €99. `GET /match/prepare/{programme}` is
live and degrades honestly to country-level inference. The socket is wired;
the agent is not plugged in. Wiring it is task #16, **deferred by decision on
3 December** until the demo, document rewrites, PDF and DNA-strip decision
are done.

---

## 2b. Verified working, 3 December

- **Parental consent email.** Plain SMTP via `smtplib` — *not* Resend. The
  flow works end to end: code delivered, entered, account activated.
  Supabase `parent_consent_otps` holds `code_hash` as bcrypt (`$2b$12$…`)
  with `expires_at` and `consumed_at`. This is the evidence behind the GDPR
  slide's claim that consent is persisted and hashed rather than held in
  memory. **Do not show that table on a projector — it contains a real third
  party's email address.**
- **The n8n POC flow runs green**, all six nodes: form trigger → agent over a
  reserved ngrok domain → branch → Telegram + Airtable, with the failure
  branch wired.

---

## 3. The documents, and what each is for

**Study / internal**

| File | What it holds |
|---|---|
| `docs/PROJECT-STATE.md` | this page |
| `docs/technical-walkthrough.md` | the technical training document: what each `.py` does, LLM call counts, agent architecture, APIs, Q&A drills, and why a rule-based engine fits an AI Manager certificate |
| `docs/psychometric-findings-log.md` | **the spine of the project.** F1–F22 across nine parts. What was tested, what failed, what was removed, what the product is not entitled to claim |

**Capstone deliverables** — all in `capstone/`

`use_case_definition.md` · `poc/poc_documentation.md` · `roi_risk_assessment.md` ·
`compliance/eu_ai_act_compliance.md` · `compliance/gdpr_documentation.md` ·
`strategic_plan.md` · `mvp_documentation.md` · `presentation.pptx`
Plus Round 1 material kept in place: `research/`, `dashboard/`, `monitoring/`,
`cost_timeline.md`, `feedback/round1_decision.md`.

**The deck** — 16 slides: 11 content + title, then 5 backup slides for Q&A.
Built to the pf-05 guide: 24pt body floor, ~10 minutes, the guide's own
10-point structure. Generator lives at `outputs/build.js`; the previous
22-slide version is archived as `outputs/build_v1_archive.js`.

---

## 4. Git

Last commit: `6c4f898` — *fix: number and score the academic shortlist by the
academic ranking*

Uncommitted right now:

```
 M capstone/README.md
 M docs/psychometric-findings-log.md     (Parts 8 and 9 — F11 to F22)
 ?? capstone/presentation.pptx
 ?? docs/technical-walkthrough.md
 ?? docs/PROJECT-STATE.md
```

Habit: `git status` before every commit, never `git add .` without looking,
then commit → pull → push. Both Netlify **and** Render must deploy, or the
frontend will not see new API fields.

---

## 5. Open work, in priority order

Everything below is also in the task list.

**Blocking the pilot, not the presentation**

- Privacy notice published; retention periods implemented
- DPAs signed with Render and Supabase (Art. 28)
- Analytics consent mechanism, or analytics switched off
- API moved to Frankfurt (ends the transfer of minors' data to the US)
- A legal entity formed
- Next.js 14.2.3 vulnerability — 9 npm advisories, 8 high and 1 critical (R9)

**Product defects, measured and documented, not fixed**

- **F17** — apply the score-band test to the academic list too. With 300
  German programmes carrying no quality signal the 10th and 60th results
  differ by 2.0 points, so "5th" and "40th" are not distinguishable claims
- **F18–F22** — the engine has no concept of field of study. A humanities
  profile returns ten STEM programmes, for five separate measured reasons.
  **The largest known weakness.** Needs the catalogue tagged by discipline
  plus a new weighted term
- **F23 — FIXED 3 December.** The DNA strip's "Uluslararası Hazırlık x/100"
  was computed from the retired MPQ fields and reduced to
  `42.5 + 5 × (languages at B2+)` — four reachable values, two unreachable
  bands. Deleted and replaced with the languages actually recorded. The
  archetype now appears only when the lookup table holds that letter pair,
  and the tags come from RIASEC alone. See findings log Part 11

- **F24** — `MESLEK_LISESI → Canada: block research universities` is a hard
  eligibility gate with no source. It removes 8 of the catalogue's 11
  Canadian programmes. `country_rules.json` covers DE, NL and FR only, so
  there is no Canada row and no MESLEK row anywhere in the sourced table;
  the rule exists only as a Python condition attributed to an internal
  design document. `check_country_rules.py` cannot see it because Canada is
  absent from the table. **The most serious provenance defect found.**
  Task #15

**Smaller, logged**

- High school list is Istanbul-weighted; İzmir, Ankara and Alanya missing
- OFFPP not yet connected to programme attributes (task #3)
- Dead `cultural_fit` term still in Stage 3 (task #7)
- MPQ cleanup pass — dead code, schema, data file (task #8)
- Ipsative interpretation of the inventories (task #5)
- Pilot norm-collection plan (task #6)

---

## 6. Constraints that do not change

- Never ask for, print or paste API keys. Keys live only in `.env`
  (git-ignored) or n8n Credentials. `.env.example` is committed with empty
  values
- Public or synthetic data only. Recognition and visa information is not
  legal advice
- Bootcamp rule: write-ups and code must be my own. Drafts are fine when
  asked for, but flag what needs rewriting in my own words
- The catalogue harvest is capped at 300 records in code (DAAD/HRK database
  right, UrhG §87a–87e). Do not raise the cap without a permission reply

---

## 7. How to restart a conversation about this project

Paste this file. Then say which of these you are doing:

1. **Presentation / documents** — add `capstone/` and the pf-05 guide
2. **Technical questions** — add `docs/technical-walkthrough.md`
3. **Product defects** — add `docs/psychometric-findings-log.md`
4. **Code changes** — name the file; the assistant should read it before
   proposing anything

**Ask for the code to be checked, not recalled.** Every factual error in this
project so far came from describing the code from memory instead of reading
it. If an answer contains a number, a file name or a claim about behaviour,
it should have been verified in the same turn.
