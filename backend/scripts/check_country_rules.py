"""
Consistency check for country_rules.json.

Run after editing the table, and after any verification pass:

    cd backend && python scripts/check_country_rules.py

It checks three things:

1. **Completeness** — every (diploma × in-scope country) pair has a row.
2. **Nothing over-claims** — no entry is marked Verified unless it carries a
   real source and a verification date. The table is drafted from general
   knowledge, so an unearned "Verified" is the most dangerous state it can be
   in: a student would be told a recognition rule is confirmed when nobody has
   checked it.
3. **Table vs engine** — where the matching engine still has country rules
   hardcoded, the two must agree. A disagreement means either the table draft
   is wrong or the engine has a bug; both need a human decision.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

RULES = Path(__file__).resolve().parent.parent / "app/data/country_rules.json"


def main() -> int:
    d = json.loads(RULES.read_text(encoding="utf-8"))
    diplomas = [x["code"] for x in d["diploma_types"]]
    countries = [c["code"] for c in d["countries"] if c.get("in_scope")]
    rec = d["recognition"]
    problems = 0

    print(f"{len(diplomas)} diploma types · countries in scope: {countries}")
    print(f"{len(rec)} recognition rows (expected {len(diplomas) * len(countries)})\n")

    # 1 · completeness
    missing = [
        (dp, c) for dp in diplomas for c in countries
        if not any(r["diploma"] == dp and r["country"] == c for r in rec)
    ]
    if missing:
        problems += len(missing)
        print("MISSING ROWS")
        for dp, c in missing:
            print(f"  {dp} × {c}")
        print()

    # 2 · nothing over-claims
    status = Counter(r["verification"]["status"] for r in rec)
    print("VERIFICATION STATUS")
    for k, v in sorted(status.items()):
        print(f"  {k:12} {v}")

    unearned = [
        r for r in rec
        if r["verification"]["status"] == "Verified"
        and not (r["verification"].get("source_url") and r["verification"].get("last_verified"))
    ]
    if unearned:
        problems += len(unearned)
        print("\n  UNEARNED 'Verified' — needs a source_url and last_verified:")
        for r in unearned:
            print(f"    {r['diploma']} × {r['country']}")
    print()

    # 3 · table vs engine
    try:
        from app.services.matching import GERMAN_H_PLUS_CURRICULA
    except Exception as exc:                      # engine not importable here
        print(f"(skipped engine comparison: {exc})")
        return 1 if problems else 0

    print("TABLE vs ENGINE — direct access to Germany")
    for r in sorted((x for x in rec if x["country"] == "DE"), key=lambda x: x["diploma"]):
        engine = r["diploma"] in GERMAN_H_PLUS_CURRICULA
        table = r["direct_access"]
        if table is None:
            note, bad = "table undecided — verify", True
        elif engine == table:
            note, bad = "agree", False
        else:
            note, bad = "DISAGREE", True
        problems += bad
        print(f"  {r['diploma']:18} engine={str(engine):5} table={str(table):5}  {note}")

    print()
    if problems:
        print(f"{problems} item(s) need a human decision before this table drives anything.")
    else:
        print("No inconsistencies found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
