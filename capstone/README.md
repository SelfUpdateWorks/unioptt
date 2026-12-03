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

### Round 2

| Deliverable | File |
|---|---|
| Use case definition | [`use_case_definition.md`](use_case_definition.md) |
| No-code / low-code POC | [`poc/poc_documentation.md`](poc/poc_documentation.md) · [`poc/unioptt_flow.json`](poc/unioptt_flow.json) · [`poc/screenshots/`](poc/screenshots/) |
| ROI and risk assessment | [`roi_risk_assessment.md`](roi_risk_assessment.md) |
| EU AI Act compliance | [`compliance/eu_ai_act_compliance.md`](compliance/eu_ai_act_compliance.md) |
| GDPR documentation | [`compliance/gdpr_documentation.md`](compliance/gdpr_documentation.md) |
| Strategic and commercialisation plan | [`strategic_plan.md`](strategic_plan.md) |
| Working MVP | [`../backend`](../backend), [`../frontend`](../frontend) — documented in [`mvp_documentation.md`](mvp_documentation.md) |
| Final presentation | [`presentation.pdf`](presentation.pdf) · editable source [`presentation.pptx`](presentation.pptx) |

### Round 1, kept in place

| Deliverable | File |
|---|---|
| Sector research, opportunities and risks, use cases | [`research/`](research/) |
| **Competitor analysis** — added for Round 2 | [`research/competitor_analysis.md`](research/competitor_analysis.md) |
| Power BI dashboard | [`dashboard/dashboard_documentation.md`](dashboard/dashboard_documentation.md) · [`dashboard/data/`](dashboard/data/) |
| LangSmith monitoring notes | [`monitoring/langsmith_notes.md`](monitoring/langsmith_notes.md) |
| Cost and timeline | [`cost_timeline.md`](cost_timeline.md) |
| Round 1 decision | [`feedback/round1_decision.md`](feedback/round1_decision.md) |

### Worth reading alongside

[`../docs/psychometric-findings-log.md`](../docs/psychometric-findings-log.md) —
a running record of what was tested in the matching engine and the assessment
layer, what was found, what was changed, and what the product is not yet
entitled to claim. Three features were removed on the strength of it. It is
referenced throughout the Round 2 documents and is the evidence behind the
transparency claim.

## Running the MVP

See the root [`../README.md`](../README.md) for setup. The product is deployed
live — frontend on Netlify, API on Render — so the MVP can be demonstrated
without a local install.

## Capstone vs product — what changes where

Documents and the dashboard live here and change nothing about the product.
Product improvements made during the capstone go into `../backend` and
`../frontend` as normal and ship to production.

## What changed in the product during Round 2

Not a feature list. These are the changes the Round 2 analysis forced.

| Change | Why |
|---|---|
| Cross-cultural battery withdrawn — 40 items | It could not affect any ranking, and its scores were shown to minors labelled "low" against no norm |
| Adaptation risk rating removed | It classified minors as a risk on un-normed scores, in their own report and their parent's |
| Interest matching rebuilt | It read one letter of a three-letter code and collapsed 94 programmes into 5 classes, 39 of them identical |
| Assessment made optional | Every comparable platform shows results after nine questions; this one required 20–25 minutes first |
| Catalogue grown 94 → 394 | With source, date and verification status on every harvested field |
| Culture map rewritten | It rated the student; it now describes the destination |
