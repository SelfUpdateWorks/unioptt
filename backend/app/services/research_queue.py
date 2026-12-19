"""
research_queue.py — turns a student's shortlist into work for the research agent.

THE FLOW
  1. A student adds a programme to their shortlist (PUT /shortlist/...).
  2. `enqueue()` records a research request for that programme, unless one is
     already waiting or running, or a fresh record already exists.
  3. The n8n operator flow calls GET /requirements/queue/next (admin key). That
     claims the oldest waiting request and returns what the agent's
     POST /research needs.
  4. n8n calls the agent, then posts its report to POST /requirements/ingest.
     Ingest stores the record and marks the request done. On failure the flow
     calls POST /requirements/queue/{slug}/fail.

The agent is never called from here. The student's request path stays free of
LLM calls and of anything that takes minutes; the backend only keeps the list.

WHAT GETS SKIPPED
- A programme with a verified record younger than `FRESH_DAYS`.
- A programme the agent cannot research: it needs the university's own
  domain (to keep its web search on official pages) and one of the countries
  it has rules for. Those requests are stored as `unsupported` with the reason,
  so the operator can see demand for them without the flow wasting a run.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any, Optional
from urllib.parse import urlparse

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.research import ResearchRequest, VerifiedRequirement
from app.services.matching import _load_programs
from app.services.prepare_builder import to_slug

# A record older than this is re-checked when a student shortlists the programme.
# Fees and deadlines change once a year; half a year keeps one cycle covered.
FRESH_DAYS = 180

# A run that was claimed but never reported back (laptop closed, tunnel down)
# goes back to the queue after this long. Agent runs take 1–3 minutes.
STALE_RUNNING = timedelta(minutes=30)

# After this many failed runs a request stays failed until an operator resets it.
MAX_ATTEMPTS = 3

# Catalogue country → the code the agent's country rules use.
_AGENT_COUNTRIES = {"Germany": "DE", "Netherlands": "NL", "France": "FR", "UK": "UK"}

# Catalogue language code → the agent's teaching_language.
_LANGUAGES = {"EN": "English", "DE": "German", "FR": "French", "NL": "Dutch", "IT": "Italian"}

# Hosts that list programmes but are not the university. The agent restricts
# its search to the domain it is given, so handing it one of these would make
# it "verify" facts against an aggregator.
_AGGREGATORS = (
    "daad.de", "parcoursup.fr", "studielink.nl", "studyinholland.nl",
    "ucas.com", "discoveruni.gov.uk", "hochschulkompass.de", "uni-assist.de",
    "campusfrance.org", "studyportals.com", "bachelorsportal.com",
)

_URL_FIELDS = ("institution_url", "admission_source_url", "tuition_source_url", "source_url")


def _host(url: str) -> Optional[str]:
    try:
        host = urlparse(url if "//" in url else f"https://{url}").hostname
    except ValueError:
        return None
    if not host:
        return None
    return _registrable(host.lower())


# Second-level suffixes under which a registrable domain has three labels.
_SECOND_LEVEL = {"ac.uk", "co.uk", "org.uk", "gov.uk", "edu.au", "ac.jp", "edu.hk", "edu.sg", "edu.tr"}


def _registrable(host: str) -> str:
    """courses.leeds.ac.uk → leeds.ac.uk, www.uni-passau.de → uni-passau.de.

    The agent keeps its search on the given domain *and its subdomains*, so it
    must get the university's root, not the page's subdomain.
    """
    labels = host.split(".")
    keep = 3 if ".".join(labels[-2:]) in _SECOND_LEVEL else 2
    return ".".join(labels[-keep:])


def official_domain(record: dict[str, Any]) -> Optional[str]:
    """The university's own domain, from the catalogue record, or None."""
    candidates = [record.get("domain")] + [record.get(f) for f in _URL_FIELDS]
    for value in candidates:
        if not value:
            continue
        host = _host(str(value))
        if host and not any(host == a or host.endswith("." + a) for a in _AGGREGATORS):
            return host
    return None


@lru_cache(maxsize=1)
def _catalogue_by_slug() -> dict[str, dict[str, Any]]:
    return {to_slug(p["university"], p["program"]): p for p in _load_programs()}


def agent_programme(program_slug: str) -> tuple[Optional[dict[str, Any]], Optional[str]]:
    """What the agent's POST /research takes as `programme`, or (None, reason)."""
    record = _catalogue_by_slug().get(program_slug)
    if record is None:
        return None, "Programme not found in the catalogue."
    country = _AGENT_COUNTRIES.get(record.get("country", ""))
    if country is None:
        return None, f"The agent has no country rules for {record.get('country')}."
    domain = official_domain(record)
    if domain is None:
        return None, "No official university domain in the catalogue record."
    return {
        "university":        record["university"],
        "name":              record["program"],
        # The catalogue holds undergraduate programmes only.
        "degree":            "bachelor",
        "country":           country,
        "domain":            domain,
        "teaching_language": _LANGUAGES.get(record.get("language", ""), record.get("language")),
    }, None


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    # SQLite (tests) returns naive datetimes; Postgres returns aware ones.
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


async def enqueue(
    db: AsyncSession,
    program_slug: str,
    university_name: str,
    program_name: str,
    country: Optional[str],
) -> str:
    """Record that a student wants this programme checked. Returns the status.

    Never raises for the caller's sake: a shortlist add must succeed whether or
    not the queue does.
    """
    record = await db.get(VerifiedRequirement, program_slug)
    fresh = (
        record is not None
        and _aware(record.updated_at) is not None
        and _now() - _aware(record.updated_at) < timedelta(days=FRESH_DAYS)
    )

    row = await db.get(ResearchRequest, program_slug)
    if row is not None:
        row.request_count = (row.request_count or 0) + 1
        if fresh or row.status in ("queued", "running", "unsupported"):
            return "done" if fresh else row.status
        if row.status == "failed" and (row.attempts or 0) >= MAX_ATTEMPTS:
            return row.status
        # done-but-stale, or failed with attempts left: back in the queue.
        row.status, row.error = "queued", None
        row.requested_at = _now()
        return row.status

    if fresh:
        return "done"

    programme, reason = agent_programme(program_slug)
    db.add(ResearchRequest(
        program_slug=program_slug,
        university_name=university_name,
        program_name=program_name,
        country=country,
        agent_programme=programme,
        status="queued" if programme else "unsupported",
        error=reason,
        attempts=0,
        request_count=1,
        requested_at=_now(),
    ))
    return "queued" if programme else "unsupported"


async def claim_next(db: AsyncSession) -> Optional[ResearchRequest]:
    """Claim the oldest waiting request for the operator flow, or None."""
    # Runs that never reported back go back to the queue first.
    await db.execute(
        update(ResearchRequest)
        .where(ResearchRequest.status == "running",
               ResearchRequest.started_at < _now() - STALE_RUNNING)
        .values(status="queued")
    )
    stmt = (
        select(ResearchRequest)
        .where(ResearchRequest.status == "queued")
        .order_by(ResearchRequest.request_count.desc(), ResearchRequest.requested_at)
        .limit(1)
    )
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        # Two flows polling at once must not take the same programme.
        stmt = stmt.with_for_update(skip_locked=True)
    row = (await db.execute(stmt)).scalar_one_or_none()
    if row is None:
        return None
    row.status = "running"
    row.started_at = _now()
    row.attempts = (row.attempts or 0) + 1
    await db.flush()
    return row


async def mark_done(db: AsyncSession, program_slug: str) -> None:
    row = await db.get(ResearchRequest, program_slug)
    if row is not None:
        row.status, row.error, row.finished_at = "done", None, _now()


async def mark_failed(db: AsyncSession, program_slug: str, error: str) -> Optional[ResearchRequest]:
    row = await db.get(ResearchRequest, program_slug)
    if row is None:
        return None
    row.error = (error or "")[:2000]
    row.finished_at = _now()
    # Give it another go later unless it has failed too often.
    row.status = "failed" if (row.attempts or 0) >= MAX_ATTEMPTS else "queued"
    return row


async def statuses(db: AsyncSession, slugs: list[str]) -> dict[str, dict[str, Any]]:
    """Per-slug status for the student-facing badge.

    verified   a record exists (with its date and per-status counts)
    queued / running / failed / unsupported   from the queue
    none       nothing known
    """
    slugs = [s for s in dict.fromkeys(slugs) if s][:20]
    out: dict[str, dict[str, Any]] = {s: {"status": "none"} for s in slugs}
    if not slugs:
        return out

    reqs = await db.execute(select(ResearchRequest).where(ResearchRequest.program_slug.in_(slugs)))
    for r in reqs.scalars().all():
        out[r.program_slug] = {"status": r.status}

    recs = await db.execute(
        select(VerifiedRequirement.program_slug, VerifiedRequirement.updated_at,
               VerifiedRequirement.sections)
        .where(VerifiedRequirement.program_slug.in_(slugs))
    )
    for slug, updated_at, sections in recs.all():
        out[slug] = {
            "status": "verified",
            # A re-check in progress does not hide the record the student can use.
            "recheck": out[slug]["status"] if out[slug]["status"] in ("queued", "running") else None,
            "verified_at": _aware(updated_at).isoformat() if updated_at else None,
            "sections": sections or {},
        }
    return out
