# Use Cases

> **Rubric (R1 · part of 20 pts).** 2–3 use cases, each tied to the company
> size. For an SME, "hire a data team" is not a viable constraint.

## UC1 — Transparent student–programme matching  *(primary)*
- **Problem.**
- **Users.** Student (17), parent (payer), school counsellor
- **AI capability.** Multi-criteria scoring + generated natural-language justification
- **Success criteria.** _measurable_ — e.g. % of recommendations the student shortlists
- **Scope limits.** What it deliberately does *not* do
- **Why it fits an SME.** No training data required; rules + LLM explanation

## UC2 — Live programme discovery (agentic retrieval)
- Widens the option set beyond the curated catalogue
- Tavily/Jina + LLM extraction + confidence gating + human review queue
- **This is the n8n POC** — see `../poc/`

## UC3 — Preparation planning
- Converts a match into a dated, dependency-aware task plan
- Already implemented: `task_generator.py`, `readiness.py`, `prepare_builder.py`
