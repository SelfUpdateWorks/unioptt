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

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.research import ResearchRequest, VerifiedRequirement
from app.services.matching import _load_programs
from app.services.prepare_builder import to_slug

# A record older than this is re-checked when a student shortlists the programme.
# Fees and deadlines change once a year; half a year keeps one cycle covered.
FRESH_DAYS = 180

# ── Retry limits (agreed with Elif, 19 Dec 2026) ─────────────────────────────
# 1. Each run: the n8n flow gives the agent at most 10 minutes (a run takes
#    about 3 minutes on its own, longer when two share the agent's half CPU).
# 2. A run that was claimed but never reported back (n8n crashed, agent
#    restarted) counts as a failed attempt after STALE_RUNNING. It must be
#    longer than the 10-minute run limit, or a slow run would be taken twice.
# 3. A failed attempt is retried no sooner than RETRY_DELAY later, so a
#    university site or API that is briefly down is not hit three times in a row.
# 4. After MAX_ATTEMPTS attempts the request stays `failed`. Worst case from
#    the first claim to giving up: about 3 × (15 + 30) minutes ≈ 2¼ hours.
STALE_RUNNING = timedelta(minutes=15)
RETRY_DELAY = timedelta(minutes=30)
MAX_ATTEMPTS = 3
# 5. Only one programme is researched at a time (see claim_next).
# 6. A request that used up its attempts is tried afresh only if a student
#    shortlists the programme again at least this long after it gave up.
FAILED_COOLDOWN = timedelta(days=7)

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
        if row.status == "failed" and _aware(row.finished_at) is not None \
                and _now() - _aware(row.finished_at) < FAILED_COOLDOWN:
            return row.status
        # A stale record, or a failure old enough to try again: a fresh request.
        row.status, row.error = "queued", None
        row.attempts, row.finished_at, row.started_at = 0, None, None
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
    now = _now()
    # Runs that never reported back count as a failed attempt.
    stale = (await db.execute(
        select(ResearchRequest)
        .where(ResearchRequest.status == "running",
               ResearchRequest.started_at < now - STALE_RUNNING)
    )).scalars().all()
    for r in stale:
        _fail(r, f"No result within {int(STALE_RUNNING.total_seconds() // 60)} minutes "
                 "(run timed out or the flow stopped).", now)

    # One programme at a time. Two runs share the agent's half CPU and both
    # slow past the time limit (Neubrandenburg, 19 Dec), so while one is
    # running the next poll simply finds nothing to do.
    busy = (await db.execute(
        select(ResearchRequest.program_slug)
        .where(ResearchRequest.status == "running").limit(1)
    )).scalar_one_or_none()
    if busy is not None:
        await db.flush()
        return None

    stmt = (
        select(ResearchRequest)
        .where(ResearchRequest.status == "queued",
               or_(ResearchRequest.finished_at.is_(None),
                   ResearchRequest.finished_at <= now - RETRY_DELAY))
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


def _fail(row: ResearchRequest, error: str, now: datetime) -> None:
    """Record a failed attempt: retry after RETRY_DELAY, or give up."""
    row.error = (error or "")[:2000]
    row.finished_at = now
    row.status = "failed" if (row.attempts or 0) >= MAX_ATTEMPTS else "queued"


async def mark_failed(db: AsyncSession, program_slug: str, error: str) -> Optional[ResearchRequest]:
    row = await db.get(ResearchRequest, program_slug)
    if row is None:
        return None
    if row.status != "running":
        # Already reclaimed as stale (and possibly retried): do not count twice.
        return row
    _fail(row, error, _now())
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
