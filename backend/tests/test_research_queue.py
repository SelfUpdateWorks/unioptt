"""Shortlist → research queue → ingest, end to end over the HTTP API (SQLite).

Run:  cd backend && python -m pytest tests/test_research_queue.py -q
"""
import os
import sys
from pathlib import Path

_DB = Path(os.environ["UNIOPTT_TEST_DB"])  # set by conftest.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.services import research_queue  # noqa: E402
from app.services.prepare_builder import to_slug  # noqa: E402

ADMIN = {"X-Admin-Key": os.environ["ADMIN_SECRET"]}


def _pick(country, with_domain=True):
    for slug, rec in research_queue._catalogue_by_slug().items():
        if rec["country"] != country:
            continue
        has = research_queue.official_domain(rec) is not None
        if has == with_domain:
            return slug, rec
    raise AssertionError(f"no {country} programme with_domain={with_domain}")


def _student(client):
    # A sync engine: the app's async engine belongs to the test client's loop.
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.models.student import StudentProfile
    with Session(create_engine(f"sqlite:///{_DB}")) as db:
        if db.get(StudentProfile, "stu-1") is None:
            db.add(StudentProfile(id="stu-1", user_id="u-1", birth_year=2007))
            db.commit()


def _age(slug, started_minutes=None, finished_minutes=None):
    """Move a request's timestamps into the past (SQLite stores them naive UTC)."""
    import sqlite3
    from datetime import datetime, timedelta
    con = sqlite3.connect(_DB)
    now = datetime.utcnow()
    if started_minutes is not None:
        con.execute("UPDATE research_requests SET started_at=? WHERE program_slug=?",
                    ((now - timedelta(minutes=started_minutes)).isoformat(sep=" "), slug))
    if finished_minutes is not None:
        con.execute("UPDATE research_requests SET finished_at=? WHERE program_slug=?",
                    ((now - timedelta(minutes=finished_minutes)).isoformat(sep=" "), slug))
    con.commit()
    con.close()


def test_gives_up_after_three_attempts():
    with TestClient(app) as client:
        _student(client)
        slug, rec = _pick("Netherlands")
        _add(client, slug, rec)
        for attempt in (1, 2, 3):
            job = client.get("/requirements/queue/next", headers=ADMIN).json()
            assert job.get("program_slug") == slug and job["attempt"] == attempt
            st = client.post(f"/requirements/queue/{slug}/fail", json={"error": "x"}, headers=ADMIN).json()["status"]
            _age(slug, finished_minutes=31)
        assert st == "failed"
        assert client.get("/requirements/queue/next", headers=ADMIN).json() == {"empty": True}
        # Shortlisting it again within 7 days does not restart it.
        client.delete(f"/shortlist/stu-1/{slug}")
        _add(client, slug, rec)
        assert client.get(f"/requirements/status?slugs={slug}").json()[slug]["status"] == "failed"


def _add(client, slug, rec):
    r = client.put(f"/shortlist/stu-1/{slug}", json={
        "program_slug": slug, "university_name": rec["university"],
        "program_name": rec["program"], "country": rec["country"],
    })
    assert r.status_code == 200, r.text


REPORT = {
    "programme": {"university": "U", "name": "P"}, "intake": "2027/28", "report_date": "2026-12-19",
    "requirements": {
        "language": {"value": "IELTS 6.5", "options": [], "complete": True,
                     "verification": {"status": "Verified", "source_url": "https://u.example/l"}},
        "application_deadlines": {"value": "15 Jan 2027", "complete": True,
                                  "verification": {"status": "Needs Review"}},
    },
}


def test_official_domain_skips_aggregators():
    rec = {"source_url": "https://www.daad.de/x", "tuition_source_url": "https://www.tum.de/fees"}
    assert research_queue.official_domain(rec) == "tum.de"
    assert research_queue.official_domain({"source_url": "https://dossierappel.parcoursup.fr/a"}) is None
    assert research_queue.official_domain({"source_url": "https://courses.leeds.ac.uk/x"}) == "leeds.ac.uk"


def test_flow():
    with TestClient(app) as client:
        _student(client)
        slug, rec = _pick("UK")
        assert slug == to_slug(rec["university"], rec["program"])

        # Nothing known yet.
        assert client.get(f"/requirements/status?slugs={slug}").json()[slug]["status"] == "none"

        _add(client, slug, rec)
        assert client.get(f"/requirements/status?slugs={slug}").json()[slug]["status"] == "queued"

        # The queue is admin-only.
        assert client.get("/requirements/queue/next").status_code == 403

        job = client.get("/requirements/queue/next", headers=ADMIN).json()
        assert job["empty"] is False and job["program_slug"] == slug
        p = job["programme"]
        assert p["country"] == "UK" and p["domain"] and p["degree"] == "bachelor"
        assert client.get("/requirements/queue/next", headers=ADMIN).json() == {"empty": True}
        assert client.get(f"/requirements/status?slugs={slug}").json()[slug]["status"] == "running"

        # A failure goes back to the queue, but not before the retry delay.
        r = client.post(f"/requirements/queue/{slug}/fail", json={"error": "tunnel down"}, headers=ADMIN)
        assert r.json()["status"] == "queued"
        assert client.get("/requirements/queue/next", headers=ADMIN).json() == {"empty": True}
        _age(slug, finished_minutes=31)
        assert client.get("/requirements/queue/next", headers=ADMIN).json()["attempt"] == 2

        # A run that never reports back counts as a failed attempt after 15 min.
        _age(slug, started_minutes=16)
        assert client.get("/requirements/queue/next", headers=ADMIN).json() == {"empty": True}
        q = {i["program_slug"]: i for i in client.get("/requirements/queue", headers=ADMIN).json()["items"]}
        assert q[slug]["status"] == "queued" and "15 minutes" in q[slug]["error"]
        # A late /fail for that reclaimed run is ignored, not counted twice.
        client.post(f"/requirements/queue/{slug}/fail", json={"error": "late"}, headers=ADMIN)
        _age(slug, finished_minutes=31)
        assert client.get("/requirements/queue/next", headers=ADMIN).json()["attempt"] == 3

        # Ingest stores the record and closes the request.
        r = client.post("/requirements/ingest", json={"program_slug": slug, "report": REPORT}, headers=ADMIN)
        assert r.status_code == 200, r.text
        assert r.json()["sections"] == {"Verified": 1, "Needs Review": 1}
        st = client.get(f"/requirements/status?slugs={slug}").json()[slug]
        assert st["status"] == "verified" and st["sections"]["Verified"] == 1

        got = client.get(f"/requirements/{slug}", headers=ADMIN).json()
        assert got["requirements"]["language"]["source"] == "official"
        assert slug in client.get("/requirements/verified", headers=ADMIN).json()["program_slugs"]

        # Shortlisting a freshly verified programme again does not re-queue it.
        client.delete(f"/shortlist/stu-1/{slug}")
        _add(client, slug, rec)
        assert client.get("/requirements/queue/next", headers=ADMIN).json() == {"empty": True}

        # One at a time: while a run is in progress, nothing else is handed out.
        a = next((s2, r2) for s2, r2 in research_queue._catalogue_by_slug().items()
                 if r2["country"] == "France" and research_queue.official_domain(r2) and s2 != slug)
        b = next((s2, r2) for s2, r2 in research_queue._catalogue_by_slug().items()
                 if r2["country"] == "France" and research_queue.official_domain(r2) and s2 not in (slug, a[0]))
        _add(client, *a)
        _add(client, *b)
        first = client.get("/requirements/queue/next", headers=ADMIN).json()
        assert first["empty"] is False
        assert client.get("/requirements/queue/next", headers=ADMIN).json() == {"empty": True}
        client.post("/requirements/ingest", json={"program_slug": first["program_slug"], "report": REPORT}, headers=ADMIN)
        second = client.get("/requirements/queue/next", headers=ADMIN).json()
        assert second["empty"] is False and second["program_slug"] != first["program_slug"]
        client.post("/requirements/ingest", json={"program_slug": second["program_slug"], "report": REPORT}, headers=ADMIN)

        # A programme the agent cannot research is recorded, not queued.
        other, orec = next((s, r) for s, r in research_queue._catalogue_by_slug().items()
                           if r["country"] == "USA")
        _add(client, other, orec)
        assert client.get(f"/requirements/status?slugs={other}").json()[other]["status"] == "unsupported"
        assert client.get("/requirements/queue/next", headers=ADMIN).json() == {"empty": True}
