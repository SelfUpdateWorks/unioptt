# Unioptt

Transparent, commission-free university matching for students applying abroad.

Unioptt assesses a student's interests, personality, academic record, budget
and language level, then scores international degree programmes against that
profile — and explains *why* each recommendation was made. It takes no
commission and has no agreements with any university.

**Live:** [unioptt.netlify.app](https://unioptt.netlify.app) ·
API: [unioptt-api.onrender.com](https://unioptt-api.onrender.com)

---

## What makes it different

Most tools in this market return a ranked list. Unioptt returns reasoning:

- **Evidence-gated explanations** — a justification sentence is emitted only
  when the data behind it exists. The system never generates motivational
  filler to fill a gap.
- **Confidence scoring** — every recommendation carries a confidence level and
  a list of the specific evidence that is missing.
- **Provenance** — requirements are labelled Verified, Inferred, Needs Review
  or Unknown. A gap is shown as a gap.
- **Graceful degradation** — missing data is treated as neutral, never as a
  penalty, so an incomplete profile is not quietly punished.
- **Human review** — automated recommendations can always be escalated to a
  person (GDPR Art. 22).

---

## Repository structure

```
backend/          FastAPI service — matching engine, assessments, preparation
  app/
    routers/      API endpoints
    services/     business logic (matching, scoring, task generation)
    models/       SQLAlchemy tables
    schemas/      Pydantic contracts
    data/         programme catalogue + assessment items
  scripts/        test personas and utilities
  tests/
frontend/         Next.js 14 App Router application
capstone/         AI Consulting Bootcamp deliverables  ← see capstone/README.md
docs/             architecture and design documents
prisma/           schema mirror
```

---

## Setup

### Requirements
Python 3.11 · Node 18+ · PostgreSQL (or a Supabase project)

### Backend
```bash
cd backend
pip install -r requirements.txt
cp ../.env.example ../.env     # then fill in real values
uvicorn app.main:app --reload
```
Tables are created automatically on first start. API docs at `/docs`.

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Set `NEXT_PUBLIC_API_URL` to point at the backend.

### Environment
See [`.env.example`](.env.example). Required: `DATABASE_URL`, `SECRET_KEY`,
`ALLOWED_ORIGINS`. Needed for guardian consent email: `SMTP_HOST`, `SMTP_PORT`,
`SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`. No real secrets are committed.

---

## How matching works

A five-stage pipeline scores every programme in the catalogue:

| Stage | What it scores | Weight |
|---|---|---|
| S1 | Career fit — personality, RIASEC interests, skills, motivation, demand | 0.25 |
| S2 | Curriculum fit | 0.00 *(disabled pending validation)* |
| S3 | University fit — admission odds, quality, cost, cultural and lifestyle fit | 0.42 |
| S4 | City fit — cost of living, climate, safety, transit | 0.13 |
| S5 | Country fit — visa feasibility, blocked-account limits, post-study work | 0.20 |

Hard gates run before scoring: excluded countries, previously rejected
programmes, curriculum routing rules (Studienkolleg, anabin), and missing
required language.

Every run is written to a versioned prediction log so later outcomes can be
joined back to what was actually recommended.

---

## Testing

Six personas exercise different engine branches — curriculum gates, the
EU-citizenship tuition route, diploma-to-GPA conversion, prior-application
exclusion, and full graceful degradation with no assessment at all:

```bash
cd backend && python scripts/personas.py
```

Creates no accounts and sends no email. Writes `scripts/payloads.json` with
complete profiles and item-level assessment answers for manual UI testing.

---

## Capstone

This repository is also the submission for the AI Consulting Bootcamp capstone.
Consulting deliverables — research, dashboard, POC, monitoring, compliance —
are in [`capstone/`](capstone/README.md). The working MVP is the product itself.
