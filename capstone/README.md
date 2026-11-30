# Capstone — Unioptt

AI Consulting Bootcamp capstone. The **product** lives in `../backend` and
`../frontend`; this folder holds the **consulting deliverables** that document,
measure and justify it.

> **Scenario framing.** Sector: *Education / overseas study counselling*.
> Company size: *SME*. "Chleo" is the CEO of a Turkish education consultancy
> who distrusts AI because it is not transparent. Unioptt is the proposed
> solution — and transparency is precisely what it is engineered for:
> evidence-gated explanations, confidence scoring, explicit
> Verified / Inferred / Unknown provenance, and GDPR Art. 22 human review.

## Where things are

| Deliverable | Location | Rubric |
|---|---|---|
| Sector research, opportunities/risks, use cases | `research/` | R1 · 20 pts |
| PowerBI dashboard + docs | `dashboard/` | R1 · 25 pts |
| n8n POC + LangSmith monitoring | `poc/`, `monitoring/` | R1 · 25 pts |
| Cost & timeline | `cost_timeline.md` | R1 · 15 pts |
| Presentation + decision | `feedback/round1_decision.md` | R1 · 15 pts |
| Round 2 package | `round2/` | R2 · 100 pts |
| **Working MVP** | `../backend`, `../frontend` | R2 · 15 pts |

## Running the MVP

See the root [`../README.md`](../README.md) for setup. The product is deployed
live — frontend on Netlify, API on Render — so the MVP can be demonstrated
without a local install.

## Capstone vs product — what changes where

Documents and the dashboard live here and change nothing about the product.
Product improvements made during the capstone (high-school recognition table,
live programme discovery, retrieval over regulatory sources) go into
`../backend` and `../frontend` as normal and ship to production.
