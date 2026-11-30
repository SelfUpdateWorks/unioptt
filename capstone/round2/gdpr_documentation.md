# GDPR Documentation  (R2 · 10 pts)

## Personal data processed
| Category | Example | Special category? | Legal basis | Retention |
|---|---|---|---|---|
| Identity | email | No | | |
| Academic | GPA, grades | No | | |
| Psychometric | assessment scores | **Consider carefully** | | |
| Guardian contact | parent email | No | Legal obligation (minors) | |

## Minors
Guardian consent flow: code issued, hashed, 24h expiry, emailed to the parent,
verified against that user only. Documented in `backend/app/services/consent_otp.py`.

## Art. 22 — automated decision-making
Why this is advisory, and how human review is offered.

## Data subject rights
Access · rectification · erasure · portability · objection — and how each is served.

## Security measures
RLS on all public tables · owner-only DB access · hashed passwords and consent
codes · identity-decoupled analytics · secrets in environment variables.

## DPIA
High-risk processing (minors + profiling) likely requires one. State whether it
exists; if not, say so and scope it.
