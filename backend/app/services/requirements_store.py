"""
requirements_store.py — where verified programme requirements land, and the
adapter that makes the research agent's output usable by the preparation engine.

WHY THIS FILE EXISTS
The research agent (Project-3---Unioptt) reads a university's own admission
pages and emits a Programme Due Diligence Report: every fact with the sentence
it came from, a verification status and a source URL. Until now there was no
way to put that report into the product. `build_prepare_response()` has always
accepted a `requirements` dict and degraded honestly to country-level inference
when it was None — the socket existed, nothing could plug into it.

THE TWO SCHEMAS ARE NOT THE SAME, AND THAT IS DELIBERATE
The agent emits, per section:

    {"value": str, "options": [...], "complete": bool,
     "verification": {"status", "source", "source_url",
                      "last_verified", "confidence", "notes"}}

The preparation engine reads a flatter, typed shape — `min_cefr` on language,
`required` on portfolio, `items` on deadlines — and `readiness.py` looks for
`section["source"] == "official"` one level shallower than the agent nests it.

Neither side is wrong. The agent's shape is organised around *evidence*: what
was claimed, where it was quoted, whether the check passed. The product's shape
is organised around *action*: what the student must now do. Translating between
them is this adapter's whole job, and keeping it in one named place means
neither side has to know about the other.

WHAT THE ADAPTER WILL NOT DO
It never upgrades a status. A section the agent marked `Needs Review` arrives
here as `Needs Review`; it is stored, it is shown, and it does not count as
official data for the confidence calculation. Only `Verified` does. An adapter
that quietly rounded "nearly checked" up to "checked" would undo the entire
point of the verification pipeline.

STORAGE
One row per programme slug in the `verified_requirements` table (Supabase).
Until 19 Dec 2026 this was one JSON file per slug under `app/data/`, which
Render wiped on every deploy — every record the n8n flow wrote was lost at the
next push to main. See app/models/research.py.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.research import VerifiedRequirement

# Sections the agent reports on, mapped to the key the preparation engine reads.
# Anything not in this table is stored but not surfaced — a new agent section
# does not silently change the plan until someone decides what it means here.
_SECTION_MAP = {
    "language":              "language",
    "academic":              "academic",
    "application_deadlines": "application_deadlines",
    "application_platform":  "application_platform",
    "financial":             "financial",
    "portfolio":             "portfolio",
    "interview":             "interview",
    "required_documents":    "required_documents",
}

# Only this status counts as checked at source. See the note above.
_OFFICIAL = "Verified"

_CEFR = re.compile(r"\b([ABC][12])\b")


def slugify(university: str, programme: str) -> str:
    """Mirror of prepare_builder.to_slug, duplicated deliberately.

    The agent writes its reports under its own slug and this module has to
    recognise them without importing the matching engine. Keeping the rule in
    both places is a known duplication; if they ever disagree, prepare_builder
    is the authority, because that is the slug the student's URL carries.
    """
    raw = f"{university} {programme}".lower()
    return re.sub(r"[^a-z0-9]+", "-", raw).strip("-")


# ── adapter ───────────────────────────────────────────────────────────────────

def _flatten(section: dict[str, Any]) -> dict[str, Any]:
    """Lift the agent's `verification` block to the level the engine reads.

    The engine asks `section["source"] == "official"`; the agent nests source
    inside `verification`. Rather than teach the engine about the agent, the
    fields it needs are lifted here and the original block is kept intact
    alongside, so nothing is lost and the record stays auditable.
    """
    v = section.get("verification") or {}
    status = v.get("status")
    return {
        "value":        section.get("value"),
        "options":      section.get("options") or [],
        "complete":     bool(section.get("complete")),
        # Lifted for the engine. `source` is reported as official ONLY when the
        # four checks actually passed — an unverified claim from an official
        # page is still an unverified claim.
        "source":       "official" if status == _OFFICIAL else "inferred",
        "source_url":   v.get("source_url"),
        "last_verified": v.get("last_verified"),
        "status":       status,
        "confidence":   v.get("confidence"),
        # The untouched original, so the provenance trail survives the mapping.
        "verification": v,
    }


def _language_fields(section: dict[str, Any]) -> dict[str, Any]:
    """Derive the typed language fields the task generator reads.

    `min_cefr` drives a blocking task and a months-of-study estimate, so it is
    set only when the agent's own text leaves no room for interpretation:
    the section must be Verified, and exactly one CEFR level may appear across
    the whole record.

    The first version of this function took the highest level mentioned. Tested
    against the TUM report it produced C2 — read off 'Goethe Certificate C2',
    which is one accepted option among several. The same page also accepts
    DSD II at B2. A student would have been shown a C2 requirement and an
    estimate of years of study for a programme they already qualified for.

    Taking the lowest instead would be the same mistake pointing the other way:
    one of those options may be programme-specific or carry conditions the
    adapter cannot see. When a university lists five routes to the same door,
    the honest machine-readable answer is not a number — it is the list. So the
    accepted options are recorded as evidence, `min_cefr` is left unset, and
    the engine falls back to country-level inference and labels it as such.

    Never derive CEFR from an exam name. TestDaF 4 is *roughly* B2/C1, and
    'roughly' has no place in a field that blocks an application.
    """
    out: dict[str, Any] = {}

    exams = [o.get("option") for o in (section.get("options") or [])
             if o.get("kind") == "requirement" and o.get("option")]
    if exams:
        out["accepted_exams"] = exams

    if (section.get("verification") or {}).get("status") != _OFFICIAL:
        return out

    haystack = " ".join(
        [str(section.get("value") or "")]
        + [str(o.get("option", "")) + " " + str(o.get("quote", ""))
           for o in (section.get("options") or [])]
    )
    levels = set(_CEFR.findall(haystack))
    if len(levels) == 1:
        out["min_cefr"] = levels.pop()

    return out


def _deadline_fields(section: dict[str, Any]) -> dict[str, Any]:
    """The task generator reads `items`; the agent reports one `value` string."""
    value = section.get("value")
    if not value:
        return {}
    return {"items": [{"label": "Application period", "date": str(value)}]}


def adapt_agent_report(report: dict[str, Any]) -> dict[str, Any]:
    """Turn one Programme Due Diligence Report into a product requirements dict.

    Input is the agent's `.json` report, whole. Only its `requirements` block
    is translated; `programme_facts`, `country_rules` and `readiness` are the
    agent's own analysis and the product computes its equivalents itself from
    the student's profile. Keeping them out avoids two sources of truth for the
    same question.
    """
    agent_reqs = (report or {}).get("requirements") or {}
    out: dict[str, Any] = {}

    for agent_key, product_key in _SECTION_MAP.items():
        section = agent_reqs.get(agent_key)
        if not isinstance(section, dict):
            continue
        mapped = _flatten(section)
        if agent_key == "language":
            mapped.update(_language_fields(section))
        elif agent_key == "application_deadlines":
            mapped.update(_deadline_fields(section))
        out[product_key] = mapped

    return out


def summarise(adapted: dict[str, Any]) -> dict[str, int]:
    """Counts by status — what the operator sees in the run log."""
    counts: dict[str, int] = {}
    for section in adapted.values():
        key = section.get("status") or "Unknown"
        counts[key] = counts.get(key, 0) + 1
    return counts


# ── storage ───────────────────────────────────────────────────────────────────

async def save(db: AsyncSession, program_slug: str, report: dict[str, Any]) -> dict[str, Any]:
    """Store the raw report and its adapted form side by side (upsert).

    The raw report is kept because it is the evidence: the quotes, the failed
    checks and the notes explaining why a section is Needs Review. The adapted
    form is what the product serves. If the adapter is ever found to be wrong,
    every record can be rebuilt from the raw without re-running the agent — and
    re-running costs money and may hit a page that has since changed.
    """
    report = report or {}
    adapted = adapt_agent_report(report)
    sections = summarise(adapted)

    row = await db.get(VerifiedRequirement, program_slug)
    if row is None:
        row = VerifiedRequirement(program_slug=program_slug)
        db.add(row)
    row.programme = _str_or_none(report.get("programme"))
    row.intake = _str_or_none(report.get("intake"))
    row.report_date = _str_or_none(report.get("report_date"))
    row.requirements = adapted
    row.sections = sections
    row.raw_report = report
    await db.flush()
    return {"stored": program_slug, "sections": sections}


def _str_or_none(v: Any) -> Optional[str]:
    """The agent sometimes sends `programme` as an object; keep a readable label."""
    if v is None:
        return None
    if isinstance(v, dict):
        parts = [v.get("university"), v.get("name")]
        return " — ".join(p for p in parts if p) or None
    return str(v)


async def load(db: AsyncSession, program_slug: str) -> Optional[dict[str, Any]]:
    """Return the adapted requirements for a slug, or None if never verified.

    None is the normal case and the preparation engine handles it: it falls
    back to country-level inference and labels every section accordingly. A
    missing row is an honest 'not checked yet', not an error.
    """
    try:
        row = await db.get(VerifiedRequirement, program_slug)
    except Exception:
        # A storage failure must not take the Prepare page down with it. The
        # student gets the inferred plan, which is what they had yesterday.
        return None
    return row.requirements if row is not None else None


async def list_verified(db: AsyncSession) -> list[str]:
    """Slugs that have a stored record. Used by the admin view and by tests."""
    rows = await db.execute(
        select(VerifiedRequirement.program_slug).order_by(VerifiedRequirement.program_slug)
    )
    return list(rows.scalars().all())
