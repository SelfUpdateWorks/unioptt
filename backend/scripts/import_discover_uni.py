"""
import_discover_uni.py — turn the UK Discover Uni dataset into catalogue records.

    python scripts/import_discover_uni.py                       # preview, writes nothing
    python scripts/import_discover_uni.py --write               # merge into programs.json
    python scripts/import_discover_uni.py --limit 600 --per-institution 6

Input:  app/data/_external/DiscoverUni_latest.zip  (downloaded by hand — the
        HESA download sits behind a terms acceptance, and the operator clicks it)
Output: app/data/programs.json

WHAT THIS DATASET IS
Discover Uni is published by HESA and jointly owned by the Office for Students,
Medr, the Scottish Funding Council and the Department for the Economy NI. The
licence permits copying, use, sharing and adaptation for any purpose. Every
course is maintained by the provider. 30,633 courses, 498 institutions.

WHAT IT GIVES US THAT NOTHING ELSE DOES
Outcome data per course, from national surveys and tax records: graduate
earnings three and five years out (LEO), earnings fifteen months out (Graduate
Outcomes), student satisfaction (NSS) and continuation rates. These are the
first *sourced* quality signals in the catalogue. Our 300 German records have
none, which is finding F22 — prestige exists only for the 94 hand-authored
records, worth a flat +3.15 points before anything about the student.

AND THE SUBJECT TAXONOMY
The SBJ table tags every course with CAH codes (Common Aggregation Hierarchy),
a three-level national standard. This is a real answer to F18–F22, which is
the engine having no concept of field of study. A published taxonomy beats a
list of categories we invented, because other datasets join to it.

WHAT IT DOES NOT GIVE US, AND WHAT WE DO ABOUT IT
No international tuition. No language requirement. No application deadline.
No admission rules — the ENTRY table describes *what qualifications entrants
held*, which is not the same as what the course accepts, and must never be
written into `required_curriculum` as though it were.

So every record here carries `tuition_unknown: True`, and matching.py holds
the financial term at neutral for those rather than reading a missing fee as
free. A UK degree can cost £30,000 a year; scoring it as £0 would put it top
of a budget-constrained student's list. See the comment at Stage 3.

WHY NOT IMPORT ALL 30,633
The catalogue holds 394 records. Importing everything would make it 98% UK and
repeat, at scale, the concentration problem found in the German harvest. This
script takes a balanced sample instead: spread across the 21 CAH subject
groups, capped per institution.

QUALITY SCORE IS DELIBERATELY LEFT EMPTY
The outcome fields are stored raw, with their source. `quality_score` is not
derived from them here, because turning median earnings into a 0–100 score is
a modelling decision that needs its own documentation and its own argument —
and an undocumented transform is exactly the thing this project keeps
deleting. The raw numbers are in the record, ready for that decision.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app/data"
ZIP_DEFAULT = DATA / "_external/DiscoverUni_latest.zip"
PROGRAMS = DATA / "programs.json"

SOURCE_NAME = "Discover Uni (HESA / Office for Students)"
DATASET_URL = "https://www.hesa.ac.uk/data-and-analysis/discover-uni-dataset"

# KISLEVEL 03 = first degree. KISMODE 01 = full time. DISTANCE 0 = on campus.
LEVEL_FIRST_DEGREE, MODE_FULL_TIME, NOT_DISTANCE = "03", "01", "0"

# Country codes used in INSTITUTION.COUNTRY
UK_NATIONS = {"XF": "England", "XG": "Northern Ireland",
              "XH": "Scotland", "XI": "Wales"}

# CAH top level → the discipline vocabulary in docs/catalogue-data-spec.md.
# CAH is the authority; this map exists only so the engine sees one vocabulary
# across every country. Where a CAH group spans two of our categories the
# broader one wins, and the exact CAH code is kept on the record regardless.
CAH_TO_DISCIPLINE = {
    "CAH01": "Life Sciences & Medicine",        # medicine and dentistry
    "CAH02": "Life Sciences & Medicine",        # subjects allied to medicine
    "CAH03": "Life Sciences & Medicine",        # biological and sport sciences
    "CAH04": "Life Sciences & Medicine",        # psychology
    "CAH05": "Life Sciences & Medicine",        # veterinary
    "CAH06": "Agriculture & Environment",
    "CAH07": "Natural Sciences & Mathematics",  # physical sciences
    "CAH09": "Natural Sciences & Mathematics",  # mathematical sciences
    "CAH10": "Engineering & Technology",
    "CAH11": "Computer Science & IT",
    "CAH13": "Architecture & Planning",
    "CAH15": "Social Sciences",
    "CAH16": "Law",
    "CAH17": "Business & Economics",
    "CAH19": "Humanities",                      # language and area studies
    "CAH20": "Humanities",                      # historical, philosophical, religious
    "CAH21": "Arts & Design",                   # creative arts and design
    "CAH22": "Education",
    "CAH23": "Humanities",                      # combined, general
    "CAH24": "Humanities",
    "CAH25": "Arts & Design",                   # design, creative and performing arts
    "CAH26": "Social Sciences",
}


def clean_city(locname: str, university: str) -> str:
    """LOCNAME is "University of X (Bournemouth Campus)" or just the place.

    Pull the parenthetical when there is one, strip the word Campus, and fall
    back to the whole string. This is cosmetic only — the record also carries
    latitude and longitude, which is what anything serious should use.
    """
    m = re.search(r"\(([^)]+)\)", locname)
    text = m.group(1) if m else locname
    text = re.sub(r"\b(campus|site|centre|center)\b", "", text, flags=re.I)
    text = text.replace(university, "").strip(" ,-")
    return text or locname


def read_tables(zpath: Path) -> dict[str, list[dict]]:
    zf = zipfile.ZipFile(zpath)
    names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
    if not names:
        raise SystemExit(f"No CSV files inside {zpath}")
    prefix = names[0].rsplit("/", 1)[0] if "/" in names[0] else ""
    out: dict[str, list[dict]] = {}
    for n in names:
        key = n.rsplit("/", 1)[-1][:-4].upper()
        text = zf.read(n).decode("utf-8-sig", errors="replace")
        out[key] = list(csv.DictReader(io.StringIO(text)))
    return out


def num(v: str | None) -> float | None:
    """Return a number, or None. Discover Uni suppresses small populations."""
    if v is None:
        return None
    v = v.strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def build_records(t: dict[str, list[dict]], limit: int, per_inst: int) -> list[dict]:
    key = lambda r: (r["PUBUKPRN"], r["KISCOURSEID"], r["KISMODE"])

    inst = {r["PUBUKPRN"]: r for r in t["INSTITUTION"]}
    aim = {r["KISAIMCODE"]: r["KISAIMLABEL"] for r in t["KISAIM"]}
    loc = {(r["UKPRN"], r["LOCID"]): r for r in t["LOCATION"]}

    course_loc: dict[tuple, dict] = {}
    for r in t["COURSELOCATION"]:
        course_loc.setdefault(key(r), loc.get((r["UKPRN"], r["LOCID"])) or {})

    subjects: dict[tuple, list[str]] = defaultdict(list)
    for r in t["SBJ"]:
        subjects[key(r)].append(r["SBJ"])

    leo3 = {key(r): r for r in t.get("LEO3", [])}
    leo5 = {key(r): r for r in t.get("LEO5", [])}
    gosal = {key(r): r for r in t.get("GOSALARY", [])}
    cont = {key(r): r for r in t.get("CONTINUATION", [])}
    tariff = {key(r): r for r in t.get("TARIFF", [])}

    courses = [
        c for c in t["KISCOURSE"]
        if c.get("KISLEVEL") == LEVEL_FIRST_DEGREE
        and c.get("KISMODE") == MODE_FULL_TIME
        and c.get("DISTANCE") == NOT_DISTANCE
        and c.get("TITLE", "").strip()
    ]

    # Balanced sample: round-robin across CAH groups, capped per institution,
    # preferring courses that actually carry outcome data — an imported record
    # with every outcome suppressed adds a row and no information.
    by_group: dict[str, list[dict]] = defaultdict(list)
    for c in courses:
        k = key(c)
        cah = (subjects.get(k) or ["CAH23"])[0].split("-")[0]
        by_group[cah].append(c)

    def richness(c: dict) -> int:
        k = key(c)
        return sum(bool(num((d.get(k) or {}).get(f)))
                   for d, f in ((leo3, "LEO3INSTMED"), (gosal, "GOINSTMED"),
                                (cont, "UCCONT"), (tariff, "TARPOP")))

    for g in by_group:
        by_group[g].sort(key=lambda c: (-richness(c), c["TITLE"]))

    picked: list[dict] = []
    inst_count: Counter = Counter()
    cursors = {g: 0 for g in by_group}
    groups = sorted(by_group)
    while len(picked) < limit and any(cursors[g] < len(by_group[g]) for g in groups):
        for g in groups:
            if len(picked) >= limit:
                break
            while cursors[g] < len(by_group[g]):
                c = by_group[g][cursors[g]]
                cursors[g] += 1
                if inst_count[c["PUBUKPRN"]] < per_inst:
                    picked.append(c)
                    inst_count[c["PUBUKPRN"]] += 1
                    break

    today = date.today().isoformat()
    out: list[dict] = []
    for c in picked:
        k = key(c)
        i = inst.get(c["PUBUKPRN"], {})
        l = course_loc.get(k, {})
        cahs = subjects.get(k) or []
        cah_top = cahs[0].split("-")[0] if cahs else None
        uni = (i.get("LEGAL_NAME") or "").strip()

        rec = {
            "id": f"duk_{c['PUBUKPRN']}_{c['KISCOURSEID']}",
            "university": uni,
            "program": c["TITLE"].strip(),
            "country": "UK",
            "uk_nation": UK_NATIONS.get(i.get("COUNTRY", ""), ""),
            "city": clean_city(l.get("LOCNAME", ""), uni),
            "latitude": num(l.get("LATITUDE")),
            "longitude": num(l.get("LONGITUDE")),
            "language": "EN",
            "degree_award": aim.get(c.get("KISAIMCODE", ""), ""),

            # Subject — CAH is the authority, our vocabulary is the translation
            "cah_codes": cahs,
            "discipline_broad": CAH_TO_DISCIPLINE.get(cah_top or "", None),
            "program_type": c["TITLE"].strip(),

            # Structure
            "is_research_university": None,     # not stated in this dataset
            "sandwich_year": c.get("SANDWICH") not in ("0", "", None),
            "year_abroad": c.get("YEARABROAD") not in ("0", "", None),
            "foundation_year": c.get("FOUNDATION") not in ("0", "", None),
            "course_length_stages": num(c.get("NUMSTAGE")),

            # Money — nothing here states it, and that is recorded as a gap
            "tuition_unknown": True,
            "base_tuition_international": 0.0,
            "base_tuition_domestic": 0.0,
            "scholarships": [],

            # Admission — NOT derived. The ENTRY table describes the entrant
            # cohort, not the entry rule; UCAS tariff is a distribution, not a
            # threshold. Both are carried raw so a human can read them.
            "required_curriculum": [],
            "min_language_cefr": None,
            "ucas_tariff_population": num((tariff.get(k) or {}).get("TARPOP")),

            # Outcomes — the sourced quality signal
            "outcomes": {
                "leo3_median_earnings_gbp": num((leo3.get(k) or {}).get("LEO3INSTMED")),
                "leo5_median_earnings_gbp": num((leo5.get(k) or {}).get("LEO5INSTMED")),
                "go15_median_salary_gbp": num((gosal.get(k) or {}).get("GOINSTMED")),
                "source": SOURCE_NAME,
                "note": "LEO is HMRC tax data; GO is the Graduate Outcomes survey "
                        "15 months after graduation. Suppressed where the "
                        "population is too small.",
            },
            # Left empty on purpose — see the module docstring.
            "quality_score": None,
            "ranking_tier": None,

            # Provenance
            "verification_status": "Inferred",
            "data_source": SOURCE_NAME,
            "source_url": c.get("CRSEURL") or DATASET_URL,
            "dataset_url": DATASET_URL,
            "last_verified": today,
        }
        # Drop every key whose value is None. A missing key and a key set to
        # None mean the same thing to a reader, but not to the engine:
        # `float(prog.get("quality_score", 0.0))` returns the default only when
        # the key is absent, and raises TypeError when it is present and None.
        # The harvested German records simply omit the fields they lack; these
        # records do the same, so both behave identically.
        out.append({k: v for k, v in rec.items() if v is not None})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", default=str(ZIP_DEFAULT))
    ap.add_argument("--limit", type=int, default=600,
                    help="how many courses to keep (default 600)")
    ap.add_argument("--per-institution", type=int, default=6,
                    help="cap per institution, so no provider dominates (default 6)")
    ap.add_argument("--write", action="store_true",
                    help="merge into programs.json; without it, nothing is written")
    args = ap.parse_args()

    zpath = Path(args.zip).expanduser()
    if not zpath.exists():
        raise SystemExit(
            f"Not found: {zpath}\n"
            f"Download it from {DATASET_URL} (accept the terms) and put the zip there."
        )

    print(f"reading {zpath.name} …")
    tables = read_tables(zpath)
    recs = build_records(tables, args.limit, args.per_institution)

    unis = Counter(r["university"] for r in recs)
    disc = Counter(r["discipline_broad"] for r in recs)
    with_leo = sum(1 for r in recs if r["outcomes"]["leo3_median_earnings_gbp"])
    with_go = sum(1 for r in recs if r["outcomes"]["go15_median_salary_gbp"])

    print(f"\n{len(recs)} records · {len(unis)} institutions · "
          f"largest provider {unis.most_common(1)[0][1] if unis else 0}")
    print(f"outcome data: LEO earnings on {with_leo}, Graduate Outcomes salary on {with_go}")
    print("\ndisciplines:")
    for d, n in disc.most_common():
        print(f"   {n:>4}  {d}")
    print("\nfirst five:")
    for r in recs[:5]:
        o = r["outcomes"]["leo3_median_earnings_gbp"]
        print(f"   {r['program'][:44]:46}{r['university'][:30]:32}"
              f"{'£%s' % int(o) if o else '—'}")

    print("\nEvery record: tuition_unknown=True (no fee in this dataset), "
          "verification_status=Inferred,\nquality_score empty — the outcome "
          "numbers are stored raw, converting them is a separate decision.")

    if not args.write:
        print("\nPreview only. Re-run with --write to merge into programs.json.")
        return

    existing = json.loads(PROGRAMS.read_text(encoding="utf-8"))
    have = {r.get("id") for r in existing}
    fresh = [r for r in recs if r["id"] not in have]
    merged = existing + fresh
    PROGRAMS.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nmerged {len(fresh)} new records → {PROGRAMS}")
    print(f"catalogue is now {len(merged)} programmes")


if __name__ == "__main__":
    main()
