"""
apply_uk_fees.py — attach institution-level international fees to UK records.

    python scripts/apply_uk_fees.py docs/uk-institution-fees-ug-updated.csv
    python scripts/apply_uk_fees.py docs/uk-institution-fees-ug-updated.csv --write

WHY THIS IS A SEPARATE STEP
Discover Uni publishes the course but not the price. Every record imported
from it carries `tuition_unknown: True`, and matching.py holds the cost terms
at neutral for those — a missing fee read as zero would make a GBP 30,000
course outrank a genuinely free German one.

This script fills that gap from a hand-collected file: one international
undergraduate fee range per institution, each with the university's own fees
page as its source.

WHICH NUMBER THE ENGINE SCORES, AND WHY THE UPPER BOUND
A range is institution-level. The real fee depends on the subject: at Glasgow
the spread is GBP 27,720 to GBP 62,730, because clinical medicine is not an
arts degree. We hold one number per course, so one has to be chosen.

It is the **maximum**. Not the midpoint, which would be arithmetic dressed as
knowledge, and not the minimum, which flatters every programme. The asymmetry
is the argument: a student who was told GBP 27,000 and meets GBP 62,000 has had
their plan broken, while one told GBP 62,000 who finds it costs GBP 27,000 has
only been pleasantly surprised. When the error cannot be eliminated, it should
fall on the side that does not strand anyone.

Both bounds are stored, so a later version that resolves fees per subject can
replace this without re-collecting anything.

WHAT THIS DOES NOT DO
It does not mark anything Verified. An institution-level range is not a
course-level fact, and the record says so in `tuition_precision`. The research
agent reading each course's own fees page is what earns the upgrade.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app/data"
PROGRAMS = DATA / "programs.json"

GBP_TO_USD = 1.27   # the catalogue stores USD; see the note printed at the end


def load_fees(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in csv.DictReader(path.open(encoding="utf-8-sig")):
        ukprn = (r.get("ukprn") or "").strip()
        lo = (r.get("international_fee_min_gbp") or "").strip()
        if not ukprn or not lo:
            continue
        url = (r.get("fee_source_url") or "").strip()
        if not url:
            # A fee with no source is the thing this project keeps deleting.
            print(f"  skipped (no source URL): {r.get('university')}")
            continue
        hi = (r.get("international_fee_max_gbp") or "").strip() or lo
        out[ukprn] = {
            "min_gbp": float(lo),
            "max_gbp": float(hi),
            "year": (r.get("fee_year") or "").strip(),
            "source_url": url,
            "verified_on": (r.get("last_verified") or "").strip(),
            "notes": (r.get("notes") or "").strip(),
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path")
    ap.add_argument("--rate", type=float, default=GBP_TO_USD,
                    help=f"GBP to USD rate used for the stored figure (default {GBP_TO_USD})")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    path = Path(args.csv_path).expanduser()
    if not path.exists():
        raise SystemExit(f"Not found: {path}")

    fees = load_fees(path)
    print(f"{len(fees)} institutions with a sourced undergraduate fee\n")

    progs = json.loads(PROGRAMS.read_text(encoding="utf-8"))
    touched = 0
    still_unknown: Counter = Counter()

    for p in progs:
        pid = str(p.get("id", ""))
        if not pid.startswith("duk_"):
            continue
        ukprn = pid.split("_")[1]
        f = fees.get(ukprn)
        if not f:
            still_unknown[p.get("university", "?")] += 1
            continue

        usd = round(f["max_gbp"] * args.rate)
        p["base_tuition_international"] = float(usd)
        p["base_tuition_domestic"] = float(usd)      # overseas rate applies either way
        p.pop("tuition_unknown", None)
        p["tuition_gbp_min"] = f["min_gbp"]
        p["tuition_gbp_max"] = f["max_gbp"]
        p["tuition_gbp_used"] = f["max_gbp"]
        p["tuition_precision"] = "institution_range"
        p["tuition_year"] = f["year"]
        p["tuition_source_url"] = f["source_url"]
        p["tuition_verified_on"] = f["verified_on"]
        p["tuition_note"] = (
            "Institution-level international undergraduate range; the upper bound is "
            "used so cost is not understated. The fee for this specific course has "
            "not been read from its own page."
        )
        touched += 1

    uk_total = sum(1 for p in progs if str(p.get("id", "")).startswith("duk_"))
    print(f"UK records: {uk_total}")
    print(f"  fee attached : {touched}")
    print(f"  still unknown: {uk_total - touched}  "
          f"({len(still_unknown)} institutions)")

    if touched:
        priced = [p for p in progs if p.get("tuition_precision") == "institution_range"]
        vals = sorted(p["tuition_gbp_used"] for p in priced)
        print(f"\nfee used (GBP, upper bound): lowest {vals[0]:,.0f} · "
              f"median {vals[len(vals)//2]:,.0f} · highest {vals[-1]:,.0f}")
        print(f"stored in USD at {args.rate} — median "
              f"${vals[len(vals)//2] * args.rate:,.0f}")

    if still_unknown:
        print("\nlargest gaps still to fill:")
        for u, n in still_unknown.most_common(8):
            print(f"   {n:>3}  {u[:52]}")

    if not args.write:
        print("\nPreview only. Re-run with --write to save.")
        return

    PROGRAMS.write_text(json.dumps(progs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwritten → {PROGRAMS}")
    print("Records keep verification_status Inferred: an institution-level range "
          "is not a course-level fact.")


if __name__ == "__main__":
    main()
