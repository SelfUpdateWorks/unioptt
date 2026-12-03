# Unioptt — Technical Walkthrough

**A study document, written to be learned from and then explained out loud.**
Every number in it was counted from the code on 3 December 2026, not estimated.

---

## 0. The thirty-second answer

If someone asks "so what is this, technically?", this is the whole thing:

> Unioptt is an **AI system with the AI deliberately placed outside the
> request path.**
>
> The AI capability is **agentic information extraction with
> retrieval-grounding**: a LangGraph agent that reads official university pages
> and returns admission requirements as structured data, each fact carrying the
> sentence it came from. It runs when a programme is added to the catalogue.
>
> The **ranking** a student sees is then computed by a deterministic
> rule-based engine — five stages, hand-set weights, no model call. That is a
> design decision, not a missing feature: a ranking produced by a model would
> be unexplainable, slightly different on every run, and billed per student.
>
> One agent, not a team of them. No supervisor. Ten steps and one retry loop.

**Say "the AI is in the pipeline, not in the request path." Never say "there
is no AI."** The second is false at the system level — the catalogue the
engine ranks is produced by an AI agent — and it contradicts the EU AI Act
analysis, which classifies Unioptt as an AI system under Art. 3(1) precisely
because that agent exists.

Everything below is the detail behind those four sentences.

**Why this split matters so much.** My client's objection to AI was that she
cannot see inside it. If a model produced the rankings, every recommendation
would be unexplainable and slightly different each time. Instead the model only
*fetches facts*, and those facts are then fed to arithmetic anyone can read.
That is the single most important design decision in the project, and it is the
answer to at least three of the questions the panel will ask.

---

## 1. The vocabulary, defined once

Learn these eight and the rest of the document reads normally. Nothing here is
Unioptt-specific; these are the words any developer would use.

| Word | What it actually means |
|---|---|
| **API** | A way for one program to ask another program for something, over the internet. Not a user interface — no buttons, no pages. The website asks the API "rank these programmes for this student" and gets back a list. |
| **Endpoint** | One specific question an API can answer. `/match` is an endpoint. `/profile/{id}` is another. An API is just a collection of endpoints. |
| **Backend / frontend** | Frontend = what the student sees in the browser. Backend = the program on a server that does the thinking and holds the data. They talk over the API. |
| **Framework** | Pre-written code that handles the boring parts so you only write the interesting parts. FastAPI handles receiving web requests; Next.js handles drawing pages. |
| **Schema** | A written definition of what a piece of data must look like — "a student has a birth year, which is a whole number, and a budget, which is a decimal." If data arrives in the wrong shape, it is rejected before it can cause damage. |
| **Deterministic** | Same input → same output, every single time. The opposite of a language model, which can phrase the same answer differently twice. Our ranking engine is deterministic. This is a feature, not a limitation. |
| **Agent** | A program that works through a task in steps, deciding at certain points what to do next, and using tools (search, reading a page) along the way. "Agent" does not mean "chatbot". |
| **LLM** | Large Language Model — GPT-4o-mini in our case. A program that reads text and writes text. In our agent it is used for exactly one job: reading a page and pulling out facts. |

Two more you will need in section 5:

| Word | What it means |
|---|---|
| **Embedding** | A piece of text turned into a long list of numbers, arranged so that texts about similar things end up with similar numbers. It is how a computer finds "passages about visa money requirements" without matching exact words. |
| **RAG** | Retrieval-Augmented Generation. A pattern: *first* look up relevant passages from a library of documents you trust, *then* give only those passages to the model and ask it to answer from them. It stops the model answering from memory. |

---

## 2. The map — two systems, one data file between them

```
  BUILDING THE CATALOGUE — operator side
  ┌──────────────────────────────────────────────────────────────────────────┐
  │ (a) National register ──► harvest_daad.py ──► 300 programmes             │
  │     DAAD / HRK           plain Python          status: Inferred          │
  │                          NO AI                                            │
  │                                                                           │
  │ (b) University's own ──► AGENT ──► facts with quotes                      │
  │     pages                LangGraph, LLM        status: Verified           │
  │                          ★ THIS IS THE AI      ← proven on 2 programmes,  │
  │                                                  not yet run at scale     │
  │                                                                           │
  │ (c) 94 older records, hand-written by me, no provenance fields at all     │
  └───────────────────────────────┬──────────────────────────────────────────┘
                                  ▼
                     ┌──────────────────────────┐
                     │  programs.json           │  394 programmes
                     │  country_rules.json      │  25 recognition rules
                     └───────────┬──────────────┘
                                 │ read by
  ┌──────────────────────────────▼───────────────────────────────────────────┐
  │  THE PRODUCT   kdde-platform/                                             │
  │  Every student request. Under a second. No model call.                    │
  │                                                                           │
  │  profile ──► five-stage scoring ──► ranked list with reasons              │
  │                        │                                                  │
  │                        └──► shortlist ──► /match/prepare/…                │
  │                                   endpoint live, falls back to            │
  │                                   country-level inference                 │
  │                                           │                               │
  │                                           ╎ ② NOT BUILT: this is where    │
  │                                           ╎   the agent would be called   │
  └───────────────────────────────────────────╎───────────────────────────────┘
                                              ╎
                                              └──► back to the AGENT, on demand
                                                   (Scenario A · €99)
```

**Three ways data entered the catalogue, and only one of them is AI.** This is
the distinction most worth being precise about, because the whole product rests
on it:

| Path | How | AI? | Status given | How many |
|---|---|---|---|---|
| (a) Register harvest | `harvest_daad.py` — plain Python, no AI library imported | **No** | **Inferred** | 300 |
| (b) The agent | LangGraph + gpt-4o-mini, every fact quoted, four Python checks | **Yes** | **Verified** / Needs Review / Unknown | 0 in the catalogue so far — 2 sample reports exist |
| (c) Original seed | Hand-written by me in the first weeks | No | none — these records carry no provenance fields at all | 94 |

The RIASEC interest code on the 300 harvested records is also not AI: it comes
from `riasec_keywords.json`, a lookup table, and each record records how it was
derived — `"mapped_from_subject (6 keyword hits)"`.

**Why the harvest and the agent are both needed.** `harvest_daad.py` says it
in its own opening comment: it fetches a *list* of programmes "so the agent can
then verify the facts that matter against each university's own pages." The
register tells you a programme **exists**. Only the university's own page tells
you what it **requires**. Inferred → Verified is that second step, and it is
the agent's job.

**Arrow ① is built. Arrow ② is designed, priced and not yet wired.** Know the
difference cold, because it is the most likely place to accidentally overclaim.

**What exists today.** One hand-off, in one direction: the agent writes facts
into the catalogue, the product reads them. The backend makes exactly one
outbound internet call in its entire codebase (Numbeo, optional), and it is not
to the agent. The two never talk.

**What arrow ② would be.** A student shortlists five programmes and asks for
them to be verified; the agent goes to those five universities' own pages,
right now, and returns deadline, fee, diploma rule and what is missing from
their file — each with its quote. That is not a vague roadmap item: it is
**Scenario A of the revenue model, at €99**, and it is the only part of the
product that is sellable, because it is visible labour with a sourced document
at the end of it.

**The hook is already there.** `GET /match/prepare/{programme}` exists and is
live. `prepare_builder.py` states its own honesty contract in its opening
comment: programme-level requirements data does not exist yet, so both engines
accept `requirements=None` and degrade to country-level inference, with every
section carrying a record saying it is Inferred rather than confirmed. **The
socket is wired and labelled; the agent is not plugged into it.** Connecting
them is the single highest-value piece of engineering left.

**Why the separation is deliberate even after arrow ② exists.** Even then, the
agent would run on five programmes a student explicitly asked about and paid
for — never on 394 programmes inside a ranking request. A slow,
non-deterministic, metered process must never sit in the path of a free page
load.

---

## 3. The product — what each file does

Stack, in plain words:

- **Frontend:** Next.js + React + Tailwind. The pages the student sees. Hosted on Netlify.
- **Backend:** FastAPI (Python). The API. Hosted on Render.
- **Database:** PostgreSQL, hosted by Supabase. Student accounts, profiles, assessment scores, shortlists.

### 3.1 The folders

```
backend/app/
  main.py          starts the API, connects the nine routers
  config.py        reads settings from the .env file (never from code)
  database.py      opens the connection to PostgreSQL

  models/          what a table looks like in the database
  schemas/         what data must look like coming in and going out of the API
  routers/         the endpoints — one file per area of the product
  services/        the actual thinking. No web code here, just logic.
  data/            the JSON files: programmes, recognition rules, inventory items
  scripts/         things I run myself, never the student
```

The split between `models`, `schemas` and `services` is standard and worth
being able to explain: **models** describe storage, **schemas** describe the
contract with the outside world, **services** hold the reasoning. Keeping them
apart is why the matching logic can be tested without a database or a browser.

### 3.2 Every file, one line each

**Entry and plumbing**

| File | Lines | What it does |
|---|---|---|
| `main.py` | 64 | Starts the API; registers the nine routers under their URL prefixes |
| `config.py` | 51 | Loads secrets and settings from `.env`. Keys never appear in code |
| `database.py` | 33 | Opens the async connection pool to PostgreSQL |

**models/ — the database tables**

| File | Lines | What it stores |
|---|---|---|
| `student.py` | 151 | Profile, languages, talents |
| `psychometrics.py` | 93 | RIASEC and personality scores |
| `user.py` | 46 | Login accounts, hashed passwords |
| `consent_otp.py` | 57 | Parental consent codes, hashed, with expiry |
| `shortlist.py` | 57 | The programmes a student saved |
| `feedback.py` | 50 | Alpha-tester feedback |
| `analytics.py` | 36 | Usage events |

**schemas/ — the data contracts**

| File | Lines | What it defines |
|---|---|---|
| `student.py` | 140 | The complete student vector the engine needs — 60+ fields |
| `matching.py` | 113 | The shape of a result: score, reasons, confidence, provenance |
| `requirements.py` | 439 | Admission requirements with their verification status |
| `prepare.py` | 400 | The "what to do next" plan for one programme |
| `auth.py`, `feedback.py` | 82 | Login and feedback shapes |

**routers/ — the endpoints**

| File | Lines | Endpoints it owns |
|---|---|---|
| `auth.py` | 230 | `/auth/register`, `/auth/login`, parental consent request and verify |
| `profile.py` | 264 | Read, update, and — most importantly — `/profile/{id}/match-vector`, which assembles the student's data from three tables into one object the engine can score |
| `assessment.py` | 110 | Serves inventory questions, receives answers, scores and stores them |
| `match.py` | 194 | `/match` — the main event. Also `/match/prepare/{programme}` and the culture map |
| `report.py` | 291 | The full student report and the parent summary |
| `shortlist.py` | 182 | Save, remove and sync chosen programmes |
| `analytics.py` | 83 | Receives usage events from the frontend |
| `feedback.py` | 44 | Receives tester feedback |
| `admin.py` | 215 | My own dashboard — signups, completion rate, catalogue health |

**services/ — the reasoning. This is the product.**

| File | Lines | What it does |
|---|---|---|
| **`matching.py`** | **2,081** | **The engine.** Five stages, all the weights, eligibility gates, scholarship logic, confidence scoring, and the Turkish explanation sentences. If you read one file, read this one |
| `task_generator.py` | 1,154 | Turns a gap ("you need C1 German, you have B1") into dated, checkable tasks |
| `readiness.py` | 503 | Compares the student against one programme's requirements: met / gap / needs checking |
| `prepare_builder.py` | 473 | Assembles the preparation plan page from the above |
| `verification.py` | 477 | The four-state provenance system: Verified / Inferred / Needs Review / Unknown |
| `culture_map.py` | 437 | Describes the destination country's communication and work culture |
| `numbeo.py` | 207 | Monthly living cost per city. **The only place the backend calls the outside internet**, and it falls back to a static table if the call fails |
| `scoring.py` | 194 | Converts raw inventory answers (1–5) into 0–100 scale scores |
| `prediction_log.py` | 178 | Records every ranking produced, so later outcomes can be joined back to it |
| `consent_otp.py` | 187 | Generates and checks parental consent codes |

**scripts/ — tools for me, never for the student**

| File | Lines | What it does |
|---|---|---|
| `harvest_daad.py` | 411 | Pulls programme listings from the DAAD/HRK national register |
| `build_catalogue.py` | 257 | Converts a harvest into catalogue records with source, date and status |
| `two_lists.py` | 176 | The experiment that measured whether the inventory changes the ranking |
| `sensitivity.py` | 147 | Measures how much each weight actually moves results |
| `personas.py` | 339 | Six invented test students used by every experiment |
| `check_country_rules.py` | 101 | Fails the build if a rule is marked "Verified" without a source URL |

**tests/** — `test_readiness.py` (653) and `test_task_generator.py` (499). Automated checks that run the logic against known inputs and fail loudly if the answers change.

### 3.3 What happens when a student clicks "Match"

Nine steps. No AI in any of them.

1. The browser sends the student's ID to `GET /profile/{id}/match-vector`.
2. `profile.py` loads three database tables and assembles one object: curriculum, grades, budget, languages, talents, inventory scores, and three flags saying which inventories were completed.
3. It **refuses** if curriculum, budget or languages are missing — returns an error instead of a confident-looking ranking built on nothing.
4. The browser sends that object to `POST /match`.
5. `match.py` checks the same three things again (never trust the caller) and hands it to `matching.py`.
6. `run_matching()` loops over all 394 programmes. For each one it applies an eligibility gate, then scores five stages, then combines them with fixed weights.
7. It runs a **second time** with the inventory scores neutralised to 50. The difference between the two runs is exactly what the inventory contributed — that is how the Academic and Fit lists are separated.
8. Results are written to the prediction log.
9. The browser receives a ranked list, each entry carrying its score, its reasons in Turkish, a confidence level and the provenance of each claim.

Typical time: well under a second. Cost: zero.

### 3.4 The five stages

```
final score =  0.25 × S1   interest and personality fit
             + 0.00 × S2   curriculum syllabus match   ← built, not trusted, switched off
             + 0.42 × S3   admission probability, quality, finance, lifestyle
             + 0.13 × S4   city: cost, climate, safety, transit
             + 0.20 × S5   country: visa, blocked account, post-study work
```

Inside S3, the weights are: admission 0.25, programme quality 0.25, financial fit 0.20, cultural fit 0.15, lifestyle 0.15.

Two properties you should be able to state:

- **Graceful degradation.** Missing data scores a neutral 50, never a penalty, and the gap is disclosed to the student. A student who has not sat their exams is not punished for it.
- **Weight 0.00 is honest.** S2 exists and works but I do not yet trust it, so it is switched off rather than quietly diluted to 0.05.

---

## 4. The agent — what it is and what it is not

Location: `Project-3---Unioptt/` (a separate folder from the product).

### 4.1 Is it a multi-agent system with a supervisor?

**No.** Say this plainly, because the honest answer is more impressive than a
vague one.

There is **one agent**. It is built with LangGraph, which is a library for
describing a program as a set of steps with arrows between them — a
**state machine**. Ten steps, one decision point, one loop back.

A multi-agent system would mean several independent agents, each with its own
goal, coordinated by a "supervisor" agent that decides who works next. I did not
build that, and for this task it would be the wrong shape: the work is a fixed
sequence — find the page, read it, extract, check, repeat if incomplete. There
is nothing for a supervisor to arbitrate. Adding one would add
non-determinism and cost without adding capability.

What it does have is the thing people usually *want* from a multi-agent system:
a **verification step that the model does not control.**

### 4.2 The ten steps

```
START
 1 load_input            the programme and the student profile        — no AI
 2 find_official_page    Tavily search, restricted to the             — no AI
                         university's own domain
 3 read_pages            Jina Reader turns each page into clean text  — no AI
 4 extract_facts         ★ LLM reads ONE page, returns facts in a      — AI
                         fixed shape, each with a word-for-word quote
 5 check_facts           PYTHON runs four checks on every fact        — no AI
     │
     ├── facts missing AND attempts < 4 ──► back to step 2    ← THE LOOP
     └── otherwise ──► continue
 6 mark_unknown          what was never found is recorded as          — no AI
                         Unknown, not guessed
 7 country_rules         ★ RAG: look up national rules, LLM answers    — AI
                         4 fixed questions from retrieved passages
 8 cost_in_try           ★ RAG: living costs, then Frankfurter API     — AI
                         converts to Turkish lira
 9 readiness             compares profile against requirements        — no AI
10 write_report          writes Markdown and JSON                     — no AI
END
```

**Seven of the ten steps contain no AI at all.** Three do. That ratio is the
point of the architecture, and it is a good thing to say out loud.

### 4.3 The loop is the interesting part

When step 5 finds a required fact missing, the agent goes back to step 2 and
searches again, up to **four rounds** (`MAX_ATTEMPTS = 4`). Each round reads up
to five new pages. In the first three rounds the search is restricted to the
university's own domain; only in the last round is the wider web allowed.

When four rounds still produce nothing, step 6 records the fact as **Unknown**.
It does not ask the model to fill the gap. That single choice — the agent
reporting what it could not establish — is the difference between a research
tool and a plausible-sounding guess machine.

### 4.4 The four checks, run in Python

`verify.py` — none of these involves the model:

1. **Is the quote really on the page?** The model's quote is searched for in the page text, character by character.
2. **Do the numbers in the value appear in the quote?** If the model says "€19,800" the quote must contain 19800.
3. **Is the source the university's own domain?** Not a blog, not a forum.
4. **Is the page for the right intake year?** A 2015 PDF is ignored entirely.

A fact that passes all four is **Verified**. One that passes some is **Needs
Review**. One never found is **Unknown**. The model is never asked to grade its
own work — that is the meaning of *"the model proposes, the code decides."*

### 4.5 Two failures worth telling

Both came from real runs and both are better material than any success:

**The menu problem.** TUM's pages begin with about 80,000 characters of
navigation links. The real content fell outside the model's reading window and
the first runs returned almost nothing. The fix (`strip_menus`) deletes lines
that are only links before the model sees the page. *The agent was not made
cleverer; the input was made readable.*

**The two caught errors.** On the TUM run the checks caught the model inventing
a quote, and offering a fee *payment* deadline as an *application* deadline.
Both were flagged as weak evidence instead of passed through. This is the
verification layer earning its place.

---

## 5. How many LLM calls, exactly

Counted from the code. All calls use **gpt-4o-mini** at temperature 0
(temperature 0 means "always pick the most likely wording" — as close to
repeatable as a language model gets).

### In the request path: **zero**

Not "few". Zero. `backend/requirements.txt` lists fourteen libraries and none of
them is an AI library — no `openai`, no `anthropic`, no `langchain`. There is a
leftover unused `openai_api_key` setting in `config.py` and nothing reads it.

**A student request costs €0 in model spend and makes no call to any AI
provider.** The AI cost was already paid, once, when the programme entered the
catalogue.

### In the agent: 10–30 chat calls plus 6 embedding calls, per programme

| Step | Calls | Why that number |
|---|---|---|
| 4 · `extract_facts` | **1 per page**, up to 5 pages per round, up to 4 rounds → **1–20**, typically 5–12 | Each page is read separately so the model can never blend two sources |
| 7 · `country_rules` | **4–8** | Four fixed questions; each may be retried once if the quote check fails |
| 8 · `cost_in_try` | **1–3** typically (max 12) | Walks through retrieved passages and stops at the first answer whose quote and number both check out |
| Embeddings | **6** | One per search query: four in step 7, two in step 8 |

**Total: roughly 10 to 30 model calls per programme, €0.10–0.30, 1–3 minutes.**

A one-off cost not counted above: building the reference library (15 pages
chunked and embedded into Pinecone) happens once, not per run.

### The sentence to remember

> Model spend is **per programme added to the catalogue**, never per student
> served. Adding a thousand students costs nothing. Adding a thousand
> programmes costs about €200.

---

## 6. APIs and external services

### 6.1 Our own API (the product)

FastAPI, nine routers, about twenty endpoints:

| Prefix | Purpose |
|---|---|
| `/auth` | register, login, parental consent request and verify |
| `/profile` | read, update, assemble the match vector |
| `/assessment` | serve questions, submit answers |
| `/match` | **rank programmes**, preparation plan, culture map |
| `/report` | full report, parent summary |
| `/shortlist` | save and sync chosen programmes |
| `/analytics`, `/feedback` | usage events, tester feedback |
| `/admin` | my own metrics dashboard |

### 6.2 The agent's own small API

Three endpoints, so that n8n (or anything else) can start a run:
`/health`, `/programmes`, `POST /research`.

### 6.3 Third-party services we call

| Service | Used by | What for |
|---|---|---|
| **OpenAI** | agent | gpt-4o-mini for extraction; embeddings for retrieval |
| **Tavily** | agent | Web search, restricted to one domain at a time |
| **Jina Reader** | agent | Turns a web page into clean text (`r.jina.ai`) |
| **Pinecone** | agent | Vector database holding the 15 reference documents |
| **Frankfurter** | agent | European Central Bank exchange rates, EUR → TRY |
| **Numbeo** | product | Monthly living cost per city — **optional**, falls back to a static table on any failure. The only outbound call in the entire backend |

Hosting, which is not quite the same thing: **Netlify** (frontend),
**Render** (API), **Supabase** (PostgreSQL).

### 6.4 MCPs

**There are none.** MCP — Model Context Protocol — is a standard way to plug
tools into an AI assistant. We do not use it anywhere. The agent calls Tavily,
Jina and OpenAI through their ordinary Python client libraries, wired together
by LangGraph.

This is worth saying confidently rather than apologetically: MCP solves the
problem of letting a *general-purpose* assistant discover tools at runtime. Our
agent has a fixed job and four fixed tools. A protocol for dynamic tool
discovery would add a layer and buy nothing.

---

## 7. The n8n automation

n8n is a no-code automation tool — you drag boxes and connect them. Six boxes:

```
Request a report (web form)
      ↓
Run research agent (HTTP call to the agent's /research endpoint)
      ↓
Report OK? ──── yes ──► Send summary (Telegram) ──► Log run (Airtable)
      │
      └──────── no ───► Alert: agent failed (Telegram)
```

**The failure branch is the part to point at.** When the agent is unreachable,
the operator gets a Telegram alert rather than silence. Two competitor
platforms tested on 2 December did exactly the opposite: the form completed and
nothing ever arrived.

Why no-code for this layer: the operator who adds programmes to the catalogue
should not need me in order to run it.

---

## 8. Questions you will be asked, and the honest answers

**"Where is the AI, exactly?"**
In one place: an agent that reads university web pages and extracts admission
requirements. It runs when I add a programme, never when a student asks for
results. The ranking itself is arithmetic with hand-set weights.

**"Is it a multi-agent system?"**
No. One agent, ten steps, one retry loop, no supervisor. The work is a fixed
sequence, so there is nothing for a supervisor to coordinate. What people
usually want from multi-agent — independent checking — I get from a
verification step written in Python that the model cannot influence.

**"How many LLM calls?"**
Zero per student. Ten to thirty per programme added to the catalogue, at
€0.10–0.30. Cost scales with catalogue growth, which I control, not with
traffic, which I do not.

**"What happens if the AI output is wrong? Who is liable?"**
Four checks run in Python on every extracted fact: the quote must be present on
the page, the numbers must match the quote, the source must be the
university's own domain, and the page must be for the right year. A fact
failing any of them is marked Needs Review, not shown as fact. Nothing the
agent produces reaches a student without passing through those checks, and
every claim shown carries its source so the family can check it in thirty
seconds. The product states it is not legal advice, and GDPR Art. 22 human
review is offered on every recommendation.

**"Why build this instead of using an existing tool?"**
The three comparable platforms all answer before asking who you are, which is
better than us on speed. None of them answers the question Turkish families ask
first — *will my diploma be accepted, and on whose authority?* That needs
recognition rules with sources attached, which is the thing I built.

**"Why not use a model for the ranking too? It would be easier."**
It would be easier and it would destroy the product's only claim. A model
ranking would be unexplainable, slightly different on every run, and would cost
money per student. My client's stated objection to AI is that she cannot see
inside it. A deterministic engine is the answer to that objection.

**"What would you do differently with more time?"**
Give the engine a concept of field of study. A humanities profile currently
returns a list of STEM programmes, for five separate reasons I have measured and
written up. That is the largest known weakness and it is documented rather than
hidden.

---

## 8b. Naming the AI capability, in the course's own vocabulary

The presentation guide asks, on Slide 3: *"What type of AI capability does it
use? (NLP, classification, generation, automation, etc.)"* That question has a
checkbox behind it. Answer it in those words, not in yours:

| Capability | Where it is in Unioptt |
|---|---|
| **Information extraction (NLP)** | The agent turns unstructured web pages into structured, typed fields — the core capability |
| **Retrieval-augmented generation (RAG)** | Steps 7 and 8: passages retrieved from a 15-document reference library, then answered from *only* those passages |
| **Agentic automation** | A ten-node state graph with a conditional retry loop and tool use — search, page reading, exchange rates |
| **Workflow automation (no-code)** | n8n: form trigger → agent → Telegram → Airtable, with a failure branch |
| **Deliberately *not* used: generation** | The product never generates prose for a student. Every sentence shown is assembled from templates over verified fields, so it can be audited |

That last row is worth saying out loud. Choosing not to generate is the
decision that makes per-claim provenance possible at all.

---

## 8c. "Is a rule-based engine enough for an AI certificate?"

You will think this, so settle it now.

**The certificate is for an AI *Manager*, not an AI engineer.** The IHK
KI-Manager qualification is explicitly strategic and organisational — deciding
*where and how* AI gets used in an organisation — as distinct from the data
scientist who builds the models. Ironhack's own description of the AI
Consulting bootcamp is the same shape: AI strategy, automation, agentic AI, EU
AI compliance, integration.

Measured against that, the project is not marginal, it is central:

| What the role is assessed on | What this project shows |
|---|---|
| Scoping a use case | A real business problem with a costed conflict of interest |
| Choosing where AI belongs | AI for extraction, arithmetic for ranking — with the reason stated |
| Building a POC | A working ten-node agent with grounded extraction and programmatic verification |
| Integration and automation | n8n orchestration with a failure branch; FastAPI endpoint |
| Regulatory judgement | Full EU AI Act classification chain and a GDPR DPIA on minors' data |
| Business case | Costs, ROI scenarios, break-even, assumptions listed as challengeable |
| Risk management | Nine risks, five of them actually encountered |
| Knowing the limits | Three features withdrawn, six defects published, one open weakness measured |

**The decision not to put a model in the ranking is itself the deliverable.**
An AI Manager who adds an LLM to everything has not managed anything. One who
can say *"here is where a model earns its cost, here is where it would destroy
auditability, and here is the measurement behind that line"* is demonstrating
exactly the judgement the certificate exists to certify.

The one thing that would genuinely damage you is the sentence **"my product
has no AI in it"** — because it is not true, and because it contradicts your
own EU AI Act analysis. Say instead:

> "The AI runs in the pipeline that builds the catalogue, not in the path a
> student's request takes. That is the architecture, and it is why every
> recommendation can be explained and replayed."

---

## 9. Five numbers to memorise

| | |
|---|---|
| **0** | model calls in the product, per student, ever |
| **1** | agent — ten steps, one loop, no supervisor |
| **10–30** | model calls per programme added to the catalogue (€0.10–0.30) |
| **5** | scoring stages, weights 0.25 / 0.00 / 0.42 / 0.13 / 0.20 |
| **4** | verification checks, all written in Python, none controlled by the model |

---

> **Before the defence:** read this once, then close it and explain the diagram
> in section 2 out loud to someone. If you can say *why* the two systems are
> separate without looking, you can answer almost every technical question the
> panel has.
