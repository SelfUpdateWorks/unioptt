# MVP Documentation — Unioptt

**Round 2 · Capstone, Ironhack AI Consulting**
**Author:** Elif Yurdakul · **Date:** 3 December 2026
**Live:** frontend on Netlify · API on Render · database on Supabase
**Repository:** `github.com/SelfUpdateWorks/unioptt`

---

## 1. What a user can do today

A Turkish school-leaver can, without talking to anyone:

1. Register — with parental consent by e-mail if under 18
2. Fill in a profile: school, curriculum, grades, exam scores, languages, budget, scholarship need, preferences
3. **See their matches immediately** — the assessment is optional and offered afterwards
4. Open any programme and read why it appears: the score, its eight component dimensions, the obstacles, the scholarships, the next step
5. Take two optional batteries (RIASEC interests, IPIP personality) to refine the list
6. Shortlist programmes and compare them
7. Get a preparation plan with dated tasks for a chosen programme
8. Read their own report, and the parent summary that will be sent — **before** it is sent

Everything above runs now, on the live deployment.

---

## 2. Architecture

```
  Next.js 14 (App Router) ──HTTPS──► FastAPI ──► PostgreSQL
  Netlify                            Render       Supabase (London)
                                     Oregon ⚠️
```

| Layer | Stack | Size |
|---|---|---|
| Frontend | Next.js 14.2.3, TypeScript, Tailwind | 41 files, 13,097 lines |
| Backend | FastAPI 0.111, SQLAlchemy 2.0 async, asyncpg, Pydantic v2 | 44 files, 9,843 lines |
| Database | PostgreSQL on Supabase | |
| Catalogue | 394 programmes, 18 countries | |

```
kdde-platform/
├── backend/
│   ├── app/
│   │   ├── routers/      auth · profile · assessment · match · report
│   │   │                 shortlist · feedback · analytics · admin
│   │   ├── services/     matching · scoring · numbeo · culture_map
│   │   │                 prepare_builder · prediction_log · task_generator
│   │   ├── models/       SQLAlchemy ORM
│   │   ├── schemas/      Pydantic contracts
│   │   └── data/         programs.json · country_rules.json · item banks
│   ├── scripts/          harvest_daad · build_catalogue · personas
│   │                     two_lists · sensitivity · check_country_rules
│   └── requirements.txt
├── frontend/src/
│   ├── app/(dashboard)/  profile · assessment · results · report · prepare
│   └── lib/              api · types · evidence · match-utils · analytics
├── capstone/             this submission
├── docs/                 architecture notes and the findings log
└── .env.example
```

---

## 3. The core capability, described accurately

**The matching engine is deterministic and rule-based. It is not a trained
model, and it makes no model call while a student waits.**

Five stages produce a 0–100 score per programme:

| Stage | Scores | Weight |
|---|---|---|
| S1 | Interest and personality fit to the programme | 0.25 |
| S2 | Curriculum syllabus match | 0.00 (inactive) |
| S3 | Admission probability, quality, finance, lifestyle | 0.42 |
| S4 | City — cost, climate, safety, transit | 0.13 |
| S5 | Country — visa, blocked account, post-study work | 0.20 |

This is a deliberate choice, not a shortfall. The client's objection to AI is
that it cannot be seen into; a system whose every step can be read and
replayed answers that better than a more sophisticated model would. Two
competitors tested on 2 December 2026 put a model in the request path and
both failed at the final step — *"AI service temporarily unavailable"* and
*"Internal Server Error"*. Unioptt has no AI service in that path to fail.

**Where AI genuinely operates:** the LangGraph research agent that builds the
catalogue, described in `poc/poc_documentation.md`. Operator-triggered, never
in a student's request.

### Two engine properties worth knowing

**Graceful degradation.** Missing data scores neutral and is never penalised,
and the gap is disclosed rather than hidden. A student with no exam score yet
is not pushed down the list; they are told which estimates widened.

**Interest matching by profile congruence.** Both the student's six RIASEC
scores and the programme's three-letter Holland code are compared as full
centred profiles. Centring removes response style and leaves differentiation;
a flat, undifferentiated profile returns neutral rather than a confident-looking
match. Before this was fixed in December, 94 programmes collapsed into five
interest classes with 39 sharing an identical score.

---

## 4. Error handling

| Case | Behaviour |
|---|---|
| API cold start | Render's instance sleeps when idle. The frontend allows 75 seconds on the first call and warms the API in the background (`warmUpApi()`) |
| API unreachable | A typed `ApiError` carries the server's structured detail to the interface instead of a blank screen |
| Consent pending | Login returns HTTP 403 with `{"code": "consent_pending", "user_id": …}` so the interface can offer to resend rather than simply refusing |
| OTP wrong or expired | Hashed, DB-persisted, 24-hour TTL, 8 attempts. Looked up by user, so one student's code can never match another's |
| Missing profile data | Scored neutral, listed in the confidence panel with a reason |
| City absent from the cost table | Falls back to a country default, and the record is flagged `city_cost_known: false` so the figure can be shown as an estimate |
| Logging fails | `prediction_log` swallows its own errors. A logging fault must never cost a student their results |
| Duplicate shortlist entry | Unique constraint on (student, programme); the client de-duplicates before sending |

### Three defects found and fixed during this work

**An empty account could run a match and receive a full report.** Making the
assessment optional on 1 December opened a gap it was not meant to open: a new
account with no profile reached the results page, pressed the button, and got
394 programmes "analysed", every card at Çok Düşük confidence. Worse, the
profile endpoint filled the missing curriculum type with a default of
`ANADOLU_LISESI` — inventing a fact about the student that then drove the
diploma recognition rules.

Both are fixed. A minimum profile — curriculum type, budget, at least one
language — is now required by the API, by the results page, and by the same
definition in all three places. GPA is deliberately not required: a student who
has not sat their exams still has a curriculum and a budget, and the engine
scores a missing grade as neutral. **The assessment stays optional; the
profile does not.** The engine has a tested fallback for a missing battery and
none for a missing profile, because there is nothing to fall back to.

**Minors could not register.** The parental-consent OTP was held in an
in-memory dict and looked up *by code value*, so a restart lost every pending
consent and two students could collide. Now hashed, persisted, and looked up
by user. This would have sunk a pilot of mostly 17-year-olds.

**React StrictMode double-fired network calls.** Side effects inside a
`setState` updater ran twice. Moved out; shortlist hydration shares a single
module-level promise so twenty result cards make one request, not twenty.

---

## 5. Data and its provenance

The product's claim is that every statement carries a source, so the
catalogue has to answer for itself.

| Layer | Source | Status |
|---|---|---|
| Recognition rules, Germany and the Netherlands | anabin/KMK, Nuffic | **11 Verified** (source URL + date) · 13 Inferred · 1 Unknown |
| 300 programmes | HRK Hochschulkompass via DAAD, limited attributed sample, 3 Dec 2026 | **Inferred** — listed by a register, not yet checked at the university |
| 94 original programmes | Initial catalogue build | **No provenance.** Recorded as a known gap |
| RIASEC codes | Keyword mapping from subject tags | **Inferred**, with the number of keyword matches stored per record |
| City living costs | Numbeo public pages; country default where absent | Mixed; 238 of 394 use a default and are flagged |
| Psychometric scales | RIASEC written for this project; IPIP (public domain) | **No norms.** Published in `docs/psychometric-findings-log.md` |

`scripts/check_country_rules.py` fails the build on a row marked Verified
without a source and a date. An unearned "Verified" is the most dangerous
state this data can be in, so it is the one the tooling refuses.

---

## 6. Running it

```bash
# Backend
cd backend
pip install -r requirements.txt
cp ../.env.example ../.env          # fill in DATABASE_URL, SECRET_KEY, SMTP_*
uvicorn app.main:app --reload       # http://localhost:8000/docs

# Frontend
cd frontend
npm install
npm run dev                         # http://localhost:3000
```

**No API key is required to run the application.** The matching engine makes
no model call; Numbeo falls back to the curated cost table; match rationales
are composed in Python. `OPENAI_API_KEY` and `NUMBEO_API_KEY` are optional.

`SMTP_*` is the exception: without it the parental consent e-mail is only
written to the console, and no minor can finish registering.

### Verification scripts

| Script | Question it answers |
|---|---|
| `personas.py` | Six synthetic students with item-level answers, for manual and automated testing |
| `sensitivity.py` | Does each collected input change the output? One input varied at a time |
| `two_lists.py` | Do the academic and fit rankings diverge? Runs each persona twice, once with the assessment neutralised |
| `check_country_rules.py` | Is the recognition table complete, free of unearned claims, and consistent with the engine? |
| `harvest_daad.py` · `build_catalogue.py` | Rebuild the catalogue with provenance |

---

## 7. Known limitations

Listed because a reader will find them, and finding them listed is better.

| Limitation | Status |
|---|---|
| **No user has ever used it** except the founder and testers | The pilot is the next step |
| Psychometric instruments have no norms | Published. Interpretation moving to within-person ranking; pilot data gives the first norms |
| 64 of 394 programmes lie outside the verified recognition scope | Germany and the Netherlands only |
| Programme quality signals are empty | Honest, but it leaves 300 German programmes nearly interchangeable — the score band for an Abitur holder collapses to 1.6 points |
| Results are an unbroken list of 82+ | The Academic 10 + Fit 5 split is designed, tested in `two_lists.py`, not yet in the interface |
| Single Render instance, Oregon | No failover; personal data crosses the Atlantic. Frankfurt move scheduled before the pilot |
| No privacy notice, no retention periods, no analytics consent | Blocking items for the pilot — `compliance/gdpr_documentation.md` §7 |
| No automated tests | Verification is by script and by persona, not by CI |
| 9 npm vulnerabilities, 8 high and 1 critical; Next.js 14.2.3 is flagged as carrying one | Not patched before submission — the upgrade crosses a major version with no time to test. First task after submission, and before any real user data |

**The band-width finding is the most interesting of these.** For a student
with an Abitur and a large budget, 393 of 394 programmes are eligible and
their scores sit within 1.6 points, so the assessment reshuffles hundreds of
places on a difference that means nothing. For a student on a narrow budget
without German — the user this product exists for — the band is 6.6 points
and the same feature works. The engine should say so rather than rank
regardless, and that rule is the next thing to be built.

---

> **Before submitting:** rewrite in your own words. Everything here is checkable
> in the repository; the sentences should be yours.
