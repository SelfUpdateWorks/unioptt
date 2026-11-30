# MVP Documentation  (R2 · 15 pts)

> Rubric: *runs; core AI capability actually works; basic error handling;
> **lets someone else start it***. Write it for a stranger with no context.

## What the MVP does
## Live URLs
- Frontend: https://unioptt.netlify.app
- API: https://unioptt-api.onrender.com

## Running locally
Prerequisites, env vars (see `.env.example`), backend steps, frontend steps.

## Core AI capability
Where it lives and what it does — `backend/app/services/matching.py`
(5-stage scoring) and the explanation layer.

## Error handling
Cold-start retry, graceful degradation on missing data, best-effort prediction
logging that never blocks a response, honest failure when consent email cannot
be sent.

## Known limitations
Be specific. Stated limits score better than hidden ones.
