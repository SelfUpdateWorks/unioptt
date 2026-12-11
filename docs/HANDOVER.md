# Unioptt — full handover

**Written:** 8 December 2026
**For:** carrying this project into a new working session, a new machine, or a
new collaborator — with nothing assumed and nothing left in someone's head.

This document replaces having to remember. If you are starting cold, read
§0 then §1, and work down. If you are returning after a break, read §0, §15
and §20.

Everything here was read out of the repository on 8 December 2026, not
recalled. Where a figure could not be verified in the same pass, it says so.

---

## 0. The first fifteen minutes

1. Read **§1 — the three sentences that matter.** They are the three things
   that have been stated wrongly before, in writing, and had to be corrected
   against the code. Getting them right is more important than anything else
   in this file.
2. Skim **§2** so you know which of the three folders you are in.
3. Run the stack (**§5**) and confirm `GET /health` answers.
4. Read **§15 — open defects.** Nothing in §15 is a surprise; all of it is
   measured and written down. Do not re-discover it.
5. Check **§18 — git state.** There are uncommitted files right now.

**The one working rule for this project:** *ask for the code to be checked,
not recalled.* Every factual error made about Unioptt so far — in a slide, a
document or a chat answer — came from describing the code from memory instead
of opening it. If a statement contains a number, a filename, or a claim about
behaviour, it must have been verified in the same sitting.

---

## 1. What Unioptt is — the three sentences that matter

### 1.1 On AI

> **Say:** "The AI runs in the pipeline that builds the catalogue, not in the
> path a student's request takes."
>
> **Never say:** "The product has no AI."

The second is false at system level and contradicts the project's own EU AI
Act analysis, which classifies Unioptt as an AI system under Art. 3(1). The
architecture is two layers (§7). The absence of a model in the *request* path
is a deliberate governance decision that buys explainability, reproducibility
and auditability — it is a design choice to defend, not an absence to confess.

### 1.2 On the catalogue

Three separate paths put data into the catalogue, and only one of them is AI:

| Path | Mechanism | Records | Provenance label |
|---|---|---|---|
| `backend/scripts/harvest_daad.py` | plain Python — `argparse`, `csv`, `re`, `urlparse`. **No AI.** | 300 | `Inferred` |
| Hand research, earlier in the project | manual entry | 94 | no provenance fields at all |
| The research agent (`Project-3---Unioptt`) | LLM + deterministic checks | **0 in the catalogue** | would be `Verified`, with quotes |

Total catalogue: **394 programmes across 14 countries** (Germany alone is 321 of them). The agent did **not**
build the catalogue. It has produced two complete sample reports (TU Munich
Informatics; University of Groningen BSc AI) and has never been run at scale.

### 1.3 On the agent running for students

It does not run for students yet. The product's socket is live —
`GET /match/prepare/{programme}` exists and degrades honestly to
country-level inference when it has nothing better. The agent is a separate
repository that has never been plugged into it. Wiring the two is task #16,
**deferred by decision on 3 December 2026**.

A student shortlisting five programmes and the agent verifying each on demand
is **Scenario A of the revenue model, at €99**. That is the plan, not the
present tense.

---

## 2. Where everything lives

Three separate folders, all under `~/Documents`. They are **not** one
repository.

```
~/Documents/
├── kdde-platform/               ← THE PRODUCT. Git repo. Deployed.
│                                  (the folder name predates the "Unioptt" name)
├── Project-3---Unioptt/         ← THE AI AGENT. Separate git repo. Not deployed.
└── Unioptt-GermanUniRequirements/   ← source PDFs (anabin, DAAD). Reference only.
```

### 2.1 `kdde-platform` — the product

```
kdde-platform/
├── README.md                 setup + the five-stage weight table
├── .env                      real values — GIT-IGNORED, never commit
├── .env.example              same keys, empty values — committed
├── docker-compose.yml
├── netlify.toml
├── backend/                  FastAPI service
│   ├── requirements.txt      ← contains NO AI library. This is checkable proof of §1.1
│   ├── Dockerfile
│   ├── app/
│   │   ├── main.py           app factory, router registration, /health
│   │   ├── config.py         pydantic-settings; holds openai_api_key, which nothing reads
│   │   ├── database.py       async SQLAlchemy engine + Base
│   │   ├── models/           user, student, psychometrics, shortlist,
│   │   │                     feedback, analytics, consent_otp
│   │   ├── routers/          auth, profile, assessment, match, report,
│   │   │                     shortlist, feedback, analytics, admin
│   │   ├── schemas/          auth, student, matching, prepare, requirements, feedback
│   │   ├── services/         matching.py (2,081 lines — THE ENGINE),
│   │   │                     scoring, culture_map, prepare_builder,
│   │   │                     task_generator, readiness, verification,
│   │   │                     numbeo, consent_otp, prediction_log
│   │   └── data/             programs.json, country_rules.json,
│   │                         high_schools.json, high_schools_turkey.json,
│   │                         riasec_items.json, riasec_keywords.json,
│   │                         ipip_items.json, offpp_items.json,
│   │                         mpq40_items.json  ← retired, see §15
│   ├── scripts/              harvest_daad.py, build_catalogue.py, personas.py,
│   │                         two_lists.py, sensitivity.py, check_country_rules.py
│   └── tests/                test_readiness.py, test_task_generator.py
├── frontend/                 Next.js 14.2.3, App Router, Tailwind
│   └── src/  (full map in §13)
├── docs/                     18 markdown documents (§3)
├── capstone/                 bootcamp + IHK deliverables (§4)
└── prisma/                   schema mirror — not the live migration path
```

### 2.2 `Project-3---Unioptt` — the agent

```
Project-3---Unioptt/
├── README.md                 full project write-up, instructor-approved
├── run.py                    CLI entry point
├── api.py                    small FastAPI wrapper so n8n can call the agent
├── requirements.txt          langgraph, langchain-openai, openai, tavily,
│                             pinecone, pydantic, fastapi
├── src/
│   ├── graph.py              the ten-node LangGraph state machine
│   ├── extract.py            LLM fact extraction with source sentences
│   ├── verify.py             the four deterministic checks
│   ├── rag.py                retrieval over the curated corpus
│   ├── country_rules.py      DE / NL / FR rules
│   ├── costs.py              EUR → TRY conversion
│   ├── readiness.py          profile vs. requirements gap analysis
│   ├── report.py             Markdown + JSON report writer
│   ├── schemas.py            mirrors the product's ProgramRequirements
│   ├── tools.py              search / fetch tooling
│   └── build_corpus.py       builds the RAG corpus from corpus/*.md
├── corpus/                   18 curated source documents (DE, NL, TR) + sources.json
├── data/                     programmes.json, sample_profile.json
├── reports/                  the two proven outputs, .md and .json each:
│                             technical-university-of-munich_informatics
│                             university-of-groningen_artificial-intelligence
├── n8n/unioptt_research_wrapper.json   the six-node POC flow
└── presentation/             project3_slides.pdf, slides.html, screenshots/
```

### 2.3 What is deployed where

| Layer | Host | Address |
|---|---|---|
| Frontend | Netlify | `unioptt.netlify.app` |
| API | Render | `unioptt-api.onrender.com` |
| Database | Supabase (Postgres) | free tier as of December 2026 |
| Agent | nothing — local + an n8n flow over a reserved ngrok domain | — |

**Both Netlify and Render must deploy** after a change that adds an API
field. If only one does, the frontend will not see the new field and will
fail silently.

---

## 3. The documentation set, and what each file is for

All in `kdde-platform/docs/`.

**The three that matter most**

| File | What it is |
|---|---|
| `psychometric-findings-log.md` | **The spine of the project.** 1,242 lines, Parts 1–17, findings F1–F34. What was tested, what failed, what was removed, and what the product is therefore not entitled to claim. If you need to justify a deletion, it is in here. |
| `technical-walkthrough.md` | The technical training document. What each `.py` does, LLM call counts, agent architecture, API surface, Q&A drills, and why a rule-based ranking engine is defensible on an AI Manager certificate. |
| `PROJECT-STATE.md` | The one-page status snapshot. Shorter than this file; last updated 3 December, so **this handover supersedes it where they disagree.** |

**Architecture and design** — written during build, still accurate as
intent, not always as implementation:
`adaptive-assessment-architecture.md` · `ai-explanation-layer-design.md` ·
`evidence-architecture.md` · `metadata-schema-design.md` ·
`opportunity-dna-architecture.md` · `opportunity-dna-v2.md` ·
`preparation-engine-architecture.md` · `prepare-api-contract.md` ·
`program-requirements-schema.md` · `student-input-layer-redesign.md`

**History:** `sprint-a-changelog.md` … `sprint-d-changelog.md`,
`validation-report.md`

---

## 4. Deliverables and deadlines

### 4.1 IHK Akademie — AI Manager certificate

| Item | State | Where |
|---|---|---|
| Project PDF | **done, revised 8 December** | `capstone/yurdakul_elif_unioptt.pdf` (generator: `outputs/build_doc.py`) |
| Presentation | 16 slides, ~10.2 min of notes | `capstone/presentation.pptx` + `.pdf` (generator: `outputs/build.js`) |
| Format | ~10 min talk + ~10 min Q&A, two examiners: Ironhack (technical) + IHK (business) | — |

The project PDF was revised twice on 8 December. The second revision reframed
the AI positively for an AI Manager examiner — two-layer architecture, a
three-stage AI pipeline (ingestion & extraction → automated verification →
human-in-the-loop governance), and AI Act transparency stated as a mechanism
(`Verified` / `Needs Review` / `Inferred` labels shown on the result). The
*Current maturity* box on page 3 still states plainly that the agent has not
run across the catalogue. **If an examiner presses on whether the catalogue
is AI-verified today, that box is the honest answer.**

### 4.2 Ironhack capstone

In `capstone/`:
`use_case_definition.md` · `poc/poc_documentation.md` ·
`roi_risk_assessment.md` · `compliance/eu_ai_act_compliance.md` ·
`compliance/gdpr_documentation.md` · `strategic_plan.md` ·
`mvp_documentation.md` · `cost_timeline.md` ·
`research/` · `dashboard/` · `monitoring/` · `feedback/round1_decision.md`

**Outstanding and non-negotiable:** the bootcamp requires write-ups to be in
your own words. Drafts produced with assistance must be rewritten. Priority
order: `use_case_definition.md`, `roi_risk_assessment.md`,
`strategic_plan.md`.

**Known stale figure:** `use_case_definition.md` §2 still says "94
programmes". The catalogue is 394. Fix before submission.

---

## 5. Running it locally — exact steps

### 5.1 Prerequisites

Python 3.11 · Node 18+ · PostgreSQL locally, or a Supabase project.

### 5.2 The product — backend

```bash
cd ~/Documents/kdde-platform/backend
pip install -r requirements.txt
cp ../.env.example ../.env        # then fill in real values by hand
uvicorn app.main:app --reload
```

Tables are created automatically on first start (`lifespan` →
`Base.metadata.create_all`). There is no separate migration step; the
`prisma/` folder is a schema mirror, not the live path.

Check: `http://localhost:8000/health` → `{"status":"ok","version":"1.0.0"}`
Interactive API docs: `http://localhost:8000/docs`

### 5.3 The product — frontend

```bash
cd ~/Documents/kdde-platform/frontend
npm install
npm run dev
```

`NEXT_PUBLIC_API_URL` must point at the backend — `http://localhost:8000`
locally, the Render URL in production. It lives in `frontend/.env.local`.

### 5.4 The agent

```bash
cd ~/Documents/Project-3---Unioptt
pip install -r requirements.txt
cp .env.example .env              # fill in by hand

python run.py groningen           # writes reports/university-of-groningen_...
python run.py tum --print         # also prints the report to the terminal
python run.py --diagram           # prints the LangGraph mermaid diagram
```

Programmes are listed in `data/programmes.json`; the synthetic student in
`data/sample_profile.json`.

The n8n wrapper calls `api.py` over a reserved ngrok domain. The flow JSON is
`n8n/unioptt_research_wrapper.json` — six nodes: form trigger → agent →
branch → Telegram + Airtable, with the failure branch wired. It ran green on
3 December.

### 5.5 Test and verification scripts

```bash
cd ~/Documents/kdde-platform/backend

python scripts/personas.py           # six personas through the engine;
                                     # creates no accounts, sends no email.
                                     # Writes scripts/payloads.json for manual UI testing
python scripts/two_lists.py          # academic list vs. fit list — the measurement
                                     # that settled the suppression rule (F32)
python scripts/sensitivity.py        # how much the assessment moves the ranking
python scripts/check_country_rules.py  # audits country_rules.json coverage
python scripts/harvest_daad.py       # the 300-record register harvest. CAPPED AT 300 —
                                     # see §19 before raising it
python scripts/build_catalogue.py    # assembles programs.json

pytest tests/                        # test_readiness.py, test_task_generator.py
```

---

## 6. Environment variables

**Never print, paste or ask for a value.** Values live only in `.env`
(git-ignored) or in n8n Credentials. `.env.example` is committed with empty
values.

### 6.1 Product — `kdde-platform/.env`

| Key | Required? | What it does |
|---|---|---|
| `DATABASE_URL` | **yes** | Postgres / Supabase connection string |
| `POSTGRES_USER` / `_PASSWORD` / `_DB` | local only | for docker-compose |
| `SECRET_KEY` | **yes** | JWT signing. Generate: `openssl rand -hex 32` |
| `JWT_ALGORITHM` | default `HS256` | |
| `JWT_EXPIRE_MINUTES` | default `1440` | |
| `ALLOWED_ORIGINS` | **yes** | CORS. `http://localhost:3000` locally |
| `ADMIN_SECRET` | yes for `/admin` | guards founder-mode dashboard |
| `SMTP_HOST` / `PORT` / `USER` / `PASSWORD` / `FROM` | **yes in any real deployment** | parental consent OTP + parent summary. Without these the consent email is only written to the console and **no minor can finish registering** |
| `NUMBEO_API_KEY` | optional | falls back to the curated cost table |
| `OPENAI_API_KEY` | **optional and currently unused** | present in `config.py`; **nothing reads it**. This is the checkable proof behind §1.1 |
| `SMS_PROVIDER` / `_KEY` / `SMS_FROM_NUMBER` | unused | consent goes by email; kept for a future SMS route |
| `ENVIRONMENT` | | `development` / `production` |
| `NEXT_PUBLIC_API_URL` | **yes** | frontend → backend |

### 6.2 Agent — `Project-3---Unioptt/.env`

| Key | What it does |
|---|---|
| `OPENAI_API_KEY` | extraction + embeddings |
| `TAVILY_API_KEY` | web search |
| `JINA_API_KEY` | page reading |
| `PINECONE_API_KEY` | RAG corpus vector store |
| `PINECONE_INDEX_NAME` | `unioptt-corpus` |

**Note on the OpenAI key.** The bootcamp-provided key expired. Tavily,
Supabase and Jina are personal accounts. The agent is the only component that
needs an LLM key at all; the product runs completely without one.

---

## 7. Architecture

Two layers that never run at the same time. The separation is the governance
decision, and it is the thing to defend in the viva.

```
LAYER 1 — AI DATA PIPELINE                    operator side · offline · scheduled
┌──────────────────────────────────────────────────────────────────────┐
│  university's own admission page                                     │
│            ↓                                                         │
│  [LLM]  extract facts + the exact source sentence for each           │
│            ↓                                                         │
│  [CODE] four deterministic checks  ─── fail ──→  Needs Review        │
│            ↓ pass                                  ↓                 │
│         Verified                            human review queue       │
│            ↓                                                         │
│  JSON record → catalogue (programs.json / ProgramRequirements)       │
└──────────────────────────────────────────────────────────────────────┘
                                   │
                                   │  (catalogue, at rest)
                                   ▼
LAYER 2 — DETERMINISTIC ENGINE                every student request · <1 second
┌──────────────────────────────────────────────────────────────────────┐
│  student profile  →  hard gates  →  five weighted stages  →  ranked  │
│  (+ optional inventory)                                      results │
│                                                                      │
│  No model in this path. Same profile → same result, always.          │
│  Per-student inference cost: zero.                                   │
└──────────────────────────────────────────────────────────────────────┘
```

**"The model proposes, the code decides."** The LLM is allowed to *suggest*
what a page says; only Python decides whether that suggestion is published as
fact. The hallucination guard is deterministic, so it cannot itself
hallucinate.

---

## 8. The matching engine

`backend/app/services/matching.py` — 2,081 lines. This is the single most
important file in the product.

### 8.1 Hard gates, run before any scoring

- excluded countries
- previously rejected programmes
- curriculum routing rules (Studienkolleg, anabin recognition)
- missing required language
- `MESLEK_LISESI → Canada: block research universities` ← **unsourced. See §15.**

### 8.2 The five stages

| Stage | Scores | Weight |
|---|---|---|
| S1 | Career fit — personality, RIASEC interests, skills, motivation, demand | **0.25** |
| S2 | Curriculum fit | **0.00** — disabled pending validation |
| S3 | University fit | **0.42** |
| S4 | City fit — cost of living, climate, safety, transit | **0.13** |
| S5 | Country fit — entry feasibility, blocked-account limits, post-study work | **0.20** |

Inside S3: admission 0.25 · quality 0.25 · financial 0.20 · cultural 0.15 ·
lifestyle 0.15. The `cultural_fit` term is **dead code** — it is still
weighted at 0.15 but no longer fed. Removing it and redistributing the 0.15
is task #7.

### 8.3 Key constants to know

- `FIT_LIST_MIN_EFFECT = 1.0` — replaced the old `FIT_LIST_MIN_BAND = 4.0` on
  4 December. The old rule suppressed the fit list for **4 of 5 personas**.
  Measurement: band 3.50 vs. effect 7.00 (2.0×). The long comment above the
  constant explains why. See findings log Part 15.
- `VISA_DIFFICULTY` — twelve hardcoded country numbers (Germany 85, NL 80,
  UK 65, USA 55…) with **no source, no date, no verification record**,
  carrying 0.20 of the final score via S5. **Being removed.** See §15.
- `MAX_ATTEMPTS = 4` — in the agent, not here: the retry ceiling on the
  conditional loop.

### 8.4 Graceful degradation

Missing data is scored **neutral**, never as a penalty. An incomplete profile
is not quietly punished. GPA is deliberately not required — a student who has
not sat exams still has a curriculum, a budget and a language level.
Curriculum type *is* required, because it drives recognition: without it
there is no eligibility gate at all, every programme passes, and the result
is a ranked list of noise.

### 8.5 The prediction log

Every run is written to a versioned prediction log
(`services/prediction_log.py`) so later outcomes can be joined back to what
was actually recommended. This is the evidence base a pilot would need.

---

## 9. The research agent

`Project-3---Unioptt/src/graph.py` — a **ten-node LangGraph state machine
with one conditional retry loop**. One agent. No supervisor, no multi-agent
orchestration — be precise about this, because the README's diagram has been
misread before.

### 9.1 LLM usage per programme

| Node | Calls |
|---|---|
| `extract_facts` | 1 per page |
| `country_rules` | 4–8 |
| `cost_in_try` | 1–3 |
| embeddings | 6 |

**Total: 10–30 chat calls + 6 embeddings per programme ≈ €0.10–0.30.**

### 9.2 The four verification checks (`verify.py`)

All four are plain Python, not a second model:

1. the quoted sentence appears verbatim on the fetched page
2. the extracted numbers match the numbers in that quote
3. the page is on the institution's official domain
4. the intake year is the current one

Outcome: **Verified** (all four pass) · **Needs Review** (any fail, queued
for a person) · **Unknown** (nothing found). Up to four retries before
escalation.

### 9.3 What it has actually produced

Two complete end-to-end reports, both `.md` and `.json`, in `reports/`:
TU Munich BSc Informatics (German-language requirement, Turkish diploma
recognition, the "German universities are free" question) and University of
Groningen BSc Artificial Intelligence (Dutch non-EEA tuition for Turkish
citizens, English-language requirement). Same synthetic student for both, so
the pair shows how one student's readiness differs across two programmes.

### 9.4 Its boundary

The agent does **not** rank and does **not** judge fit. That is the
deterministic engine's job. The agent may quote the engine's result; it never
recalculates it.

---

## 10. The catalogue

394 programmes, 14 countries — Germany 321, UK 14, USA 12, Canada 11, NL 9,
Italy 8, France 4, Australia 4, Ireland 4, Hong Kong 2, Singapore 2, Denmark 1,
Japan 1, Türkiye 1. Germany and the Netherlands are covered in
depth and are the only two in scope for the pilot.

| Field | Meaning |
|---|---|
| `Verified` | all four checks passed, quote and source URL attached |
| `Inferred` | listed by a national register, not yet confirmed at the university |
| `Needs Review` | a check failed; queued for a person |
| `Unknown` | nothing found; shown as a gap, never guessed |

Today **every register-sourced record reads `Inferred`**, and the 94
hand-researched records carry no provenance fields at all. The field exists in
the data model and is waiting for the agent. Promoting `Inferred` → `Verified`
is the single highest-value remaining engineering task.

`country_rules.json` covers **DE, NL and FR only.** There is no Canada row
and no `MESLEK_LISESI` row anywhere in the sourced table — which is why the
Canada gate (§15) cannot be audited by `check_country_rules.py`.

---

## 11. API surface

Registered in `backend/app/main.py`:

| Prefix | Router | Purpose |
|---|---|---|
| `/auth` | `auth.py` | registration, login, JWT |
| `/profile` | `profile.py` | student profile; `getMatchVector` |
| `/assessment` | `assessment.py` | RIASEC, OFFPP, IPIP item delivery and scoring |
| `/match` | `match.py` | run matching; `GET /match/prepare/{programme}` |
| `/report` | `report.py` | student report, parent summary, parent email |
| `/shortlist` | `shortlist.py` | per-student shortlist, server sync |
| `/feedback` | `feedback.py` | alpha feedback widget |
| `/analytics` | `analytics.py` | event ingest — **consent text still missing, task #9** |
| `/admin` | `admin.py` | founder-mode dashboard, guarded by `ADMIN_SECRET` |
| `/health` | — | liveness |

---

## 12. Frontend route map

```
src/app/
├── page.tsx                           landing
├── (auth)/login, (auth)/register
└── (dashboard)/
    ├── layout.tsx
    ├── profile/page.tsx               academic profile entry
    ├── assessment/page.tsx            the optional 76-item inventory (~12 min)
    ├── report/page.tsx                full report + parent summary + parent email
    └── results/
        ├── page.tsx                   gate / entry
        ├── layout.tsx
        ├── explore/page.tsx           the DNA strip + academic cards
        ├── choose/page.tsx, choose/[id]/page.tsx
        ├── prepare/page.tsx
        ├── ComparePanel · ConfidenceEngine · DecisionDashboard
        └── GapAdvisoryPanel · OpportunityEngine
src/lib/
├── results-context.tsx    THE data fetch. 30-min localStorage cache,
│                          invalidateMatchCache(), and the auto-rerun effect
├── shortlist.ts           per-student storage key (was global — see §14)
├── api.ts · types.ts · match-utils.ts · evidence.ts · analytics.ts
└── use-prepare.ts · brand.ts
src/components/
├── results/   ExploreCard, ShortlistDock, WorkspaceNav
├── prepare/   ActionPlan, ApplicationPanel, CoachPanel, ReadinessWidget,
│              RequirementsPanel, ScholarshipsPanel, TimelineStrip
├── trust/     TrustLayer
└── feedback/  FeedbackWidget
```

**`results-context.tsx` is load-bearing.** It owns the single data fetch for
every workspace route. Two things in it exist because of bugs:

- `invalidateMatchCache()` — anything that writes to the profile or the
  inventories **must** call it. Without it, finishing the inventory served a
  ranking computed before the answers existed, for up to thirty minutes,
  under a heading telling the student to take the inventory they had just
  taken.
- the `autoRan` ref + effect — clearing the cache left `results` null, so the
  page fell back to its pre-match gate and finishing the inventory *appeared*
  to throw the student back to the start. The ref fires the re-run once per
  mount, so a genuine failure surfaces as an error rather than a retry loop.

---

## 13. What was fixed this cycle

All found by using the product as a student would, not by reading code. Each
is written up in `docs/psychometric-findings-log.md`.

**Fixed by deletion** — the feature could not support what it claimed:

| What | Why |
|---|---|
| MPQ-40 battery, everywhere it appeared | cannot change any ranking (F2); un-normed scores classified minors as adaptation risks (F10) |
| Adaptation risk rating | same |
| DNA strip "Uluslararası Hazırlık x/100" | computed from retired MPQ fields down to `42.5 + 5 × (languages at B2+)` — four reachable values, two unreachable bands (F23) |
| UCAF "Kariyer Süper Gücü" panel | a test that does not exist was being reported on |
| `PROFILE_NARRATIVES` (2,623 chars) | unreferenced dead text |
| Two weight claims in the report | unsupported by the engine |
| Postgraduate scholarships shown to undergraduate applicants | `degree_level == "POSTGRADUATE"` → skip |

**Fixed by correction:**

| What | Where |
|---|---|
| Stale match cache + auto-rerun | `results-context.tsx` |
| Shortlist shared across every account — and `hydrateFromServer()` pushing one student's entries into another's server record | `shortlist.ts`, now keyed per student |
| Three different rankings across report / parent summary / parent email | one `academicOrder()` helper in `report/page.tsx` |
| Fit-list suppression asking the wrong question | `FIT_LIST_MIN_BAND` → `FIT_LIST_MIN_EFFECT` in `matching.py`, gate moved to `_attach_assessment_effect()` in `routers/match.py` |

**Commits, most recent first:**

```
b98b9e9  fix: gate the fit list on the assessment's effect, not on the academic band
9d30637  (same message — duplicate)
0ce98dd  fix: re-run matching when the cache is cleared; correct the inventory completion copy
6d04d41  fix: one ranking across report, parent summary and email; remove the UCAF placeholder
2ff9139  fix: remove unsupported weight claims from the report, scope the shortlist per student
a6f26e6  fix: remove the unfounded readiness index and archetype fallback from the DNA strip
6c4f898  fix: number and score the academic shortlist by the academic ranking
1e55475  fix: stale results cache, assessment detection, postgraduate scholarships, effort estimates
```

**Verified working on 3 December:**

- **Parental consent email.** Plain SMTP via `smtplib` — *not* Resend. End to
  end: code delivered, entered, account activated. Supabase
  `parent_consent_otps` stores `code_hash` as bcrypt (`$2b$12$…`) with
  `expires_at` and `consumed_at`. This is the evidence behind the GDPR claim
  that consent is persisted and hashed rather than held in memory.
  **Do not project that table — it contains a real third party's email address.**
- **The n8n POC flow runs green**, all six nodes including the failure branch.

---

## 14. Known defects — open, measured, written down

Nothing here is a surprise. Do not re-discover it; fix it or cite it.

### 14.1 The three that matter

**F18–F22 · The engine has no concept of field of study.** *The largest known
weakness.* A humanities profile returns ten STEM programmes, for five
separate measured reasons. The engine matches a *style* of work — practical,
analytical, creative, people-facing — not a subject. It correctly keeps a
humanities student out of mechanical engineering and cannot choose between
two humanities programmes. Fix requires the catalogue tagged by discipline
plus a new weighted term. Findings log Part 9. **Task #14.**

**F24 · An unsourced hard eligibility gate.** `MESLEK_LISESI → Canada: block
research universities` removes **8 of the catalogue's 11 Canadian
programmes**. It exists only as a Python condition attributed to an internal
design document — and the information behind it came from a *German* source,
not a Canadian one. `country_rules.json` has no Canada row and no MESLEK row,
so `check_country_rules.py` cannot see it. **The most serious provenance
defect found.** Findings log Part 10. **Task #15.**

**F34 · `VISA_DIFFICULTY` is claimed, not provided.** Twelve hardcoded
numbers, no source, no date, no verification record, carrying 0.20 of the
final score through S5. The only visa-adjacent data with any sourcing is
`financial_proof` (Sperrkonto €11,208 §20 AufenthG; IND €13,500) — and both
are marked `Inferred`, confidence medium/low, `last_verified: null`. **The
product does not provide visa information**, and the 8 December project PDF
was rewritten to remove every such claim. Findings log Part 17. **Task #18.**

### 14.2 F17 · The academic list is numbered more precisely than the data allows

With 300 German register records carrying no quality signal, the 10th and
60th results differ by 2.0 points. "5th" and "40th" are not distinguishable
claims. The score-band test already applied to the fit list should be applied
here too. **Task #13.**

Note the distinction, which was confused once in writing: this is a **missing
quality/ranking signal**, not missing sourcing. Every fact in those records
has a source; the register simply publishes nothing about a programme's
standing.

### 14.3 Smaller, logged

| | Item | Task |
|---|---|---|
| | OFFPP not connected to programme attributes in S1 | #3 |
| | Full fit score not yet validated; climb not measured | #4 |
| | Inventories need ipsative interpretation; norm-free claims removed | #5 |
| | Pilot norm-collection plan not written | #6 |
| | Dead `cultural_fit` term still weighted 0.15 in S3 | #7 |
| | MPQ cleanup — dead code, schema, `mpq40_items.json` | #8 |
| | Analytics consent text missing | #9 |
| | Retention periods not implemented | #10 |
| | High-school list is Istanbul-weighted — İzmir, Ankara, Alanya missing | #12 |
| | n8n flow not wired to the shortlist — **deferred by decision** | #16 |
| | Per-student shortlist fix not yet verified in the live product | #17 |

---

## 15. Compliance state

### 15.1 EU AI Act

Assessed as falling **outside Annex III** (the high-risk education category).
The reasoning: the system determines no one's access to education, holds no
relationship with any institution, and evaluates no learning — it reports
published admission rules, with sources, to the family.

**Important:** the Art. 6(3) derogation is *closed to profiling systems*, so
it is not available here and the argument does not rest on it. The conclusion
is held with stated conditions, not asserted. Full reasoning in
`capstone/compliance/eu_ai_act_compliance.md`.

Transparency and AI-literacy obligations are the ones that apply, and they
are met concretely: AI-extracted data is labelled on the result the student
sees, and the ranking is deterministic so every score traces to a published
rule.

### 15.2 GDPR

Processes academic and — where the optional inventory is taken — psychometric
data belonging to minors.

| Article | State |
|---|---|
| Art. 3(1) | Established in Berlin → GDPR applies directly. Turkish KVKK applies in parallel |
| Art. 8 | Parental consent collected and verified by email before activation, stored bcrypt-hashed |
| Art. 22 | Human review offered on every recommendation |
| Art. 28 | **DPAs with Render and Supabase — NOT SIGNED** |
| Art. 30 | Record of processing maintained |
| Art. 35 | DPIA completed |

### 15.3 Four things that must close before a real student uses it

These are not negotiable against a deadline:

1. Privacy notice published
2. Retention periods implemented (task #10)
3. Processor agreements signed with the hosting providers (Art. 28)
4. API moved to Frankfurt — ends the transfer of minors' data to the US

Plus: a legal entity formed, and the **Next.js 14.2.3 vulnerability** — 9 npm
advisories, 8 high and 1 critical (logged as risk R9).

---

## 16. Costs and commercials

### 16.1 To run for one year

| | | |
|---|---|---|
| Hosting and database | €446 | Render · Netlify · Supabase (free tier today) · domain |
| AI | €158 | all 394 catalogue records re-verified twice a year, once the agent runs at scale |
| Founder time | €16,000 | 400 hours at €40 — not drawn, but a real cost |
| **Total** | **€16,604** | |

### 16.2 Revenue

| | |
|---|---|
| One user, verified shortlist | €99 (less ~€1 AI, ~€10 verification labour → €88 net) |
| One school, a whole year group | €1,500/year |

**Break-even:** 7 paying users, or 1 school, for platform costs alone.
189 users or 12 schools if founder time is paid at market rate. The school
channel is why the second number is reachable — one agreement covers a cohort.

### 16.3 Market anchor

Agency placement packages run €900–1,750. The *academic planning* service —
grades, language, scholarship odds, a shortlist — costs €150–400 and is the
direct comparison. Unioptt prices below that anchor and delivers the sources
with it.

**The conversion rate is an estimate.** Nobody has been charged. The pilot
establishes commercial validation through interest tracking before
monetisation: display the offer, measure intent.

### 16.4 The three top risks

| Score | Risk | Handling |
|---|---|---|
| 20 | Unvalidated psychometrics applied to minors | battery withdrawn, rating removed, limits published |
| 16 | A single maintainer | decisions documented as made; co-founder search open |
| 15 | Catalogue going stale | every record carries a last-checked date; re-verification twice a year |

Likelihood × impact, each 1–5. Nine risks assessed; five were met during
development rather than imagined.

---

## 17. The pilot

**Four weeks, January 2027. Fifty students. Germany and the Netherlands only.**

Purpose: find out whether anyone outside the founder's own network wants
this. Not to grow, earn, or add features.

Measured: how many reach their results · how many choose to take the optional
inventory · how many click the paid offer · whether any recognition rule
shown turns out to be wrong.

**A pilot that cannot fail is not a pilot.** Four conditions must hold before
the next phase. If they do not, the honest responses are: narrow the product
to diploma recognition alone, change the buyer from the family to the school,
or stop.

Build-out (conditional, Q2 2027, three months): the agent moves to scheduled
operation and promotes the catalogue from `Inferred` to `Verified`, one
university page at a time.

---

## 18. Git

**Remote:** `https://github.com/SelfUpdateWorks/unioptt.git` · branch `main`

**Last commit:** `b98b9e9` — *fix: gate the fit list on the assessment's
effect, not on the academic band*

**Uncommitted right now (8 December):**

```
 M capstone/poc/poc_documentation.md
 M docs/psychometric-findings-log.md          (Part 17 — F34)
?? capstone/Elif_Yurdakul_ACOctober_26.pdf
?? capstone/presentation.pdf
?? capstone/presentation.pptx
```

Plus this file and `capstone/yurdakul_elif_unioptt.pdf`, both new.

**The habit:** `git status` before every commit. Never `git add .` without
looking at what it would stage. Then commit → pull → push.

Note `9d30637` and `b98b9e9` carry the same message — a duplicate commit.
Harmless, but do not read it as two separate fixes.

---

## 19. Rules that do not change

1. **Never ask for, print or paste an API key.** Keys live only in `.env`
   (local, git-ignored) or n8n Credentials. `.env.example` is committed with
   empty values; `.env` never is.
2. **`git status` before every commit.** Never `git add .` without checking.
3. **Public or synthetic data only.** Recognition information is reported
   with its source and is not legal advice. The product gives **no visa
   advice** and makes no prediction about a visa decision.
4. **Bootcamp rule: write-ups and code must be your own.** Drafts are fine
   when asked for, but what needs rewriting in your own words must be flagged.
5. **The DAAD harvest is capped at 300 records in code** — DAAD/HRK database
   right, UrhG §87a–87e. Do not raise the cap without a written permission
   reply.
6. **Do not project the `parent_consent_otps` table.** It contains a real
   third party's email address.
7. **Both Netlify and Render must deploy** after any change that adds an API
   field.

---

## 20. Open work, in priority order

### Before the IHK presentation

- [ ] Time the demo recording against the 45-second-per-slide budget
- [ ] Confirm the submission filename convention
- [ ] Fix "94 programmes" → 394 in `use_case_definition.md` §2
- [ ] Rewrite `use_case_definition.md`, `roi_risk_assessment.md`,
      `strategic_plan.md` in your own words
- [ ] Commit and push everything in §18

### Blocking a pilot, not the presentation

- [ ] Privacy notice published
- [ ] Retention periods implemented (#10)
- [ ] DPAs signed with Render and Supabase (#Art. 28)
- [ ] Analytics consent mechanism, or analytics off (#9)
- [ ] API moved to Frankfurt
- [ ] Legal entity formed
- [ ] Next.js 14.2.3 — 9 npm advisories, 8 high / 1 critical (R9)

### Product, by value

- [ ] #14 — field of study (F18–F22). The largest weakness
- [ ] #18 — remove or source `VISA_DIFFICULTY` (F34)
- [ ] #15 — remove or source the Canada / Meslek Lisesi gate (F24)
- [ ] #16 — wire the agent to the shortlist. The €99 scenario depends on it
- [ ] #13 — apply the band test to the academic list (F17)
- [ ] #17 — verify the per-student shortlist fix in the live product
- [ ] #7 — remove the dead `cultural_fit` term, redistribute 0.15
- [ ] #3 — connect OFFPP to programme attributes in S1
- [ ] #8 — MPQ cleanup: dead code, schema, data file
- [ ] #5 — ipsative interpretation of the inventories
- [ ] #6 — pilot norm-collection plan
- [ ] #12 — high-school list: İzmir, Ankara, Alanya
- [ ] #4 — validate the full fit score, measure the climb

---

## 21. Presentation assets

| Asset | Where |
|---|---|
| Deck, 16 slides (11 content + title, 5 backup for Q&A) | `capstone/presentation.pptx` / `.pdf` |
| Deck generator | `outputs/build.js` (archives: `build_v1_archive.js` 22-slide, `build_v2_archive.js`) |
| IHK project PDF | `capstone/yurdakul_elif_unioptt.pdf` |
| Project PDF generator | `outputs/build_doc.py` |
| Agent slides | `Project-3---Unioptt/presentation/project3_slides.pdf` |
| Agent demo recording | linked in `Project-3---Unioptt/README.md` |
| Product screen recordings | `~/Documents/Screen Recording Unioptt.mov`, `Screen Recording Search Agent.mov`, and several dated `.mov` files |

Deck constraints already applied: 24pt body floor, ~10.2 minutes of speaker
notes, the presentation guide's own 10-point structure, zero forbidden words,
all bootcamp identifiers removed **including PDF metadata**.

---

## 22. How to restart a conversation about this project

Paste **this file**. Then say which of these you are doing:

1. **Presentation / documents** → also add `capstone/` and the presentation guide
2. **Technical questions** → also add `docs/technical-walkthrough.md`
3. **Product defects** → also add `docs/psychometric-findings-log.md`
4. **Code changes** → name the file. It must be read before anything is
   proposed about it.

And repeat the working rule from §0: **check the code, do not recall it.** If
an answer contains a number, a filename or a claim about behaviour, it should
have been verified in the same turn it was written.

---

*Keep this file current. When something changes, change it here.*
