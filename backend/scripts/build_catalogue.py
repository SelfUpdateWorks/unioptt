"""
build_catalogue.py — turn the DAAD harvest into programme records the engine can score.

    python scripts/build_catalogue.py            # preview, writes nothing
    python scripts/build_catalogue.py --write    # merge into programs.json

WHAT IT DOES
Reads app/data/daad_harvest.csv and produces records in the shape
app/data/programs.json uses. Three things have to be derived, because DAAD
does not carry them:

  primary_riasec   from subject keywords (app/data/riasec_keywords.json)
  tuition          from the stated semester fee, annualised
  city scores      from the existing Numbeo table, matched on city name

Everything derived is marked Inferred. Nothing here is Verified: DAAD lists
these programmes, and until the agent has read the university's own page and
quoted it, no claim in a record has been checked at its source.

WHAT IT DELIBERATELY LEAVES EMPTY
quality_score, ranking_tier, industry_demand_score. There is no honest source
for them in this pipeline, and the engine already treats a missing value as
neutral rather than penalising it (docs/psychometric-findings-log.md). An
invented 70 would look like knowledge; an empty field is the truth.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app/data"
HARVEST = DATA / "daad_harvest.csv"
PROGRAMS = DATA / "programs.json"
KEYWORDS = DATA / "riasec_keywords.json"

RIASEC_ORDER = ["R", "I", "A", "S", "E", "C"]

# DAAD gives German city names; the cost table was built with English ones.
# Three of the largest German study cities were being counted as "no data"
# purely over spelling, which is a worse error than a missing town: these are
# the cities most students actually ask about.
CITY_ALIASES = {
    "köln": "cologne",
    "münchen": "munich",
    "frankfurt am main": "frankfurt",
    "frankfurt (oder)": "frankfurt",
    "braunschweig": "brunswick",
    "hannover": "hanover",
    "nürnberg": "nuremberg",
    "wien": "vienna",
    "zürich": "zurich",
}


def city_key(name: str) -> str:
    low = (name or "").strip().lower()
    return CITY_ALIASES.get(low, low)
SEMESTERS_PER_YEAR = 2
EUR_USD = 1.08          # rough; the engine works in USD and the fee is stated in EUR


# German institution naming is regulated enough to classify from the name.
# The distinction is not cosmetic: a Fachhochschule teaches toward practice,
# with placements and applied projects, while a Universität teaches toward
# research. For a Turkish family it also affects what comes after the degree.
FH_MARKERS = ("university of applied sciences", "hochschule für angewandte",
              "fachhochschule", "hochschule für technik", "applied sciences")
ART_MARKERS = ("college of music", "university of music", "academy of fine arts",
               "kunsthochschule", "musikhochschule", "college of art", "of theatre")
UNI_MARKERS = ("universität", "university", "technische universität",
               "technical university", "universitaet")


def institution_type(name: str) -> str:
    low = name.lower()
    if any(m in low for m in ART_MARKERS):
        return "KUNST_MUSIK"
    if any(m in low for m in FH_MARKERS):
        return "FACHHOCHSCHULE"
    if any(m in low for m in UNI_MARKERS):
        return "UNIVERSITAET"
    if "hochschule" in low:          # plain "Hochschule X" is normally applied
        return "FACHHOCHSCHULE"
    return "UNKNOWN"


# Institution type deliberately does NOT feed the RIASEC code. It was tried and
# reverted: pushing Universität toward Investigative cut Artistic codes from 23
# to 12 across the catalogue, which amounts to saying a research university
# makes an architecture programme less artistic. RIASEC answers *what* a
# student would study; the institution answers *how* it is taught. That belongs
# to the personality match, and it reaches it through is_research_university
# and high_workload below.
# See docs/psychometric-findings-log.md — the same separation of concerns.


def riasec_for(text: str, table: dict) -> tuple[str, int]:
    """Score the subject text against the keyword table and return the
    three-letter code plus the number of keywords that fired.

    The second value matters: a code derived from one weak keyword is a much
    weaker claim than one derived from six, and the caller flags the former.
    """
    low = text.lower()
    score = Counter()
    hits = 0
    for kw, weights in table.items():
        if kw in low:
            hits += 1
            for letter, w in weights.items():
                score[letter] += w
    if not score:
        return "", 0

    # Ties break on the fixed RIASEC order, so the same input always gives the
    # same code regardless of dict iteration.
    ranked = sorted(RIASEC_ORDER, key=lambda c: (-score[c], RIASEC_ORDER.index(c)))
    return "".join(ranked[:3]), hits


def parse_eur(num: str) -> float:
    """DAAD writes "440.00" (English) as well as "1.500" or "1.500,00" (German).
    Reading every dot as a thousands separator turned 440.00 into 44,000 and
    inflated those fees a hundredfold (found 19 December 2026). A dot or comma
    followed by exactly two final digits is the decimal mark."""
    num = num.strip()
    m = re.fullmatch(r"([\d.,]*?)[.,](\d{2})", num)
    if m:
        whole = re.sub(r"[.,]", "", m.group(1)) or "0"
        return float(f"{whole}.{m.group(2)}")
    return float(re.sub(r"[.,]", "", num) or 0)


def annual_tuition_usd(stated: str) -> float:
    """German public universities mostly charge a semester contribution rather
    than tuition. An empty field therefore means 'no fee stated', which is
    nearly always 'free', and 0.0 is the honest reading."""
    if not stated:
        return 0.0
    m = re.search(r"([\d.,]+)\s*EUR\s*/\s*(\w+)", stated)
    if not m:
        return 0.0
    amount = parse_eur(m.group(1))
    per = m.group(2).lower()
    if per.startswith("semester"):
        amount *= SEMESTERS_PER_YEAR
    elif per.startswith("month"):
        amount *= 12
    return round(amount * EUR_USD, 2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="merge into programs.json")
    args = ap.parse_args()

    table = json.loads(KEYWORDS.read_text(encoding="utf-8"))["keywords"]
    rows = list(csv.DictReader(HARVEST.open(encoding="utf-8")))
    existing = json.loads(PROGRAMS.read_text(encoding="utf-8"))

    # Reuse the city data already in the catalogue rather than inventing it.
    city_data: dict[str, dict] = {}
    for p in existing:
        c = city_key(p.get("city"))
        # Only count a city as known if it carries real cost/quality figures.
        # After the first merge the catalogue contains the harvested records
        # themselves, which have a city name and no data behind it; reading
        # those back made every city look covered.
        if c and c not in city_data and isinstance(p.get("city_safety_score"), (int, float)):
            city_data[c] = {k: p[k] for k in p
                            if k.startswith("city_") and k != "city_cost_known"}

    by_hec = {p.get("hec_id"): p for p in existing if p.get("hec_id")}
    new, updated, weak, no_city = [], 0, 0, 0

    for r in rows:
        inst = institution_type(r["university"])
        subject_text = f"{r['area_of_study']} {r['focus']} {r['programme']}"
        code, hits = riasec_for(subject_text, table)
        if hits < 2:
            weak += 1

        city = (r.get("location") or "").strip()
        rec = {
            "id": f"daad_{r['hec_id']}",
            "hec_id": r["hec_id"],
            "university": r["university"],
            "program": r["programme"],
            "country": "Germany",
            "city": city,
            "language": "DE" if r["main_language"].strip().lower().startswith("german") else "EN",
            "base_tuition_international": annual_tuition_usd(r["tuition_stated"]),
            "base_tuition_domestic": annual_tuition_usd(r["tuition_stated"]),
            "primary_riasec": code,
            "institution_type": inst,
            # The engine already reads this field; a Universität is a research
            # institution, a Fachhochschule teaches toward practice.
            "is_research_university": inst == "UNIVERSITAET",
            "high_workload": inst == "UNIVERSITAET",
            "program_type": r["area_of_study"][:60],
            "min_language_cefr": "C1" if r["main_language"].strip().lower().startswith("german") else "B2",
            "application_deadline_non_eu": r["deadline_non_eu"],
            "admission_mode": r["admission_mode"],
            "domain": r["domain"],
            "scholarships": [],
            "required_curriculum": [],

            # ── provenance, the whole point of this pipeline ──────────────
            "data_source": r["source"],
            "source_url": r["detail_url"],
            "last_verified": r["fetched_on"],
            "verification_status": "Inferred",
            "riasec_source": f"mapped_from_subject ({hits} keyword hits)",
        }
        known = city_data.get(city_key(city))
        rec.update(known or {})
        # Most of the harvest sits in small German towns — Freiberg, Chemnitz,
        # Schwäbisch Gmünd — that the cost table, built around large
        # international cities, has never seen. Without a figure the engine
        # falls back to a global monthly default that is too high for exactly
        # those places, so the cheapest options are made to look dearer than
        # they are. Flagging it lets the interface say "estimated" instead of
        # quietly presenting a number nobody measured.
        rec["city_cost_known"] = bool(known)
        if not known:
            no_city += 1

        if rec["hec_id"] in by_hec:
            by_hec[rec["hec_id"]].update(rec)
            updated += 1
        else:
            new.append(rec)

    merged = existing + new

    # Count every record touched this run, not only the newly created ones.
    # On a second run everything is an update, which made the spread report
    # come back empty exactly when it was being used to check a re-import.
    touched = new + [by_hec[r["hec_id"]] for r in rows if r["hec_id"] in by_hec]
    types = Counter(r.get("institution_type", "") for r in touched)
    codes = Counter(r["primary_riasec"][:1] for r in touched if r.get("primary_riasec"))
    print(f"harvest rows : {len(rows)}")
    print(f"new records  : {len(new)}   updated: {updated}")
    print(f"weak RIASEC  : {weak} record(s) matched fewer than 2 keywords")
    print(f"no city data : {no_city}")
    print(f"catalogue    : {len(existing)} -> {len(merged)}")
    print(f"institutions : {dict(types)}")
    print(f"\nleading RIASEC letter across the new records:")
    for c in RIASEC_ORDER:
        print(f"  {c}  {codes.get(c, 0):4}  {'#' * (codes.get(c, 0) // 2)}")
    print("\nA catalogue skewed to one or two letters cannot serve the interest")
    print("match: a student whose profile points elsewhere would get neutral")
    print("scores everywhere. Check the spread above before writing.")

    print("\nsamples:")
    for rec in touched[:6]:
        print(f"  {rec['primary_riasec']:4} {rec['university'][:34]:36} {rec['program'][:34]}")

    if args.write:
        PROGRAMS.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nwrote {PROGRAMS} ({len(merged)} records)")
    else:
        print("\npreview only — pass --write to merge into programs.json")


if __name__ == "__main__":
    main()
