# POC Documentation — n8n Live Programme Discovery

> **Rubric (R1 · 25 pts, with monitoring).** Exceeds = POC *runs*, matches a
> use case, monitoring shows transparency thinking, **limits stated honestly**.

## What it does
Serves **UC2 — live programme discovery**: finds programmes beyond the curated
catalogue, extracts structured fields, and routes low-confidence extractions to
a human rather than publishing them.

## Flow
```
Trigger (webhook / schedule)
  → Build search query from student profile
  → Tavily: live programme search
  → Jina Reader: fetch + clean the programme page
  → LLM: extract structured fields (tuition, language, CEFR, deadline)
  → IF "extraction confident?"
       true  → write to curation queue
       false → alert + human review queue
  → Log run
```

## Why this fits the use case
Chleo's stated fear is that AI is a black box. This workflow **scores its own
confidence and hands uncertain cases to a person** — observable transparency,
not a claim on a slide.

## Limits vs production
- Extraction is not verified against the university's official page
- No rate limiting or retry/backoff strategy yet
- Human review queue is manual
- _add honest limits as you build — this is explicitly rewarded_

## Files
- `n8n_workflow.json` — exported workflow
- `screenshots/` — annotated screenshots
