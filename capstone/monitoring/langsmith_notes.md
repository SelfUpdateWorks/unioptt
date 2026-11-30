# LangSmith Monitoring

> **Rubric (R1 · part of 25 pts).** Needs an instructor-accessible link *or*
> screenshots + export. Plus a short note on **what you monitored and what it
> shows about transparency/observability**.

## What is instrumented
The LLM extraction step inside the n8n POC.

## What is monitored
| Signal | Why it matters to a stakeholder |
|---|---|
| Run count | Volume the system handles |
| Latency | Whether it is usable in a real workflow |
| Failure rate | How often a human must intervene |
| Extraction quality across prompt versions | Whether changes actually improve it |

## Evidence
- Link:
- Screenshots: `screenshots/`

## What this shows about transparency
Every AI decision is traceable to an input, a prompt version and an output.
Nothing is unobservable — which is the direct answer to Chleo's objection.
