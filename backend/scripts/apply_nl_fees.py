"""
apply_nl_fees.py — Dutch catalogue fixes: EUR→USD conversion and the 74 unpriced records.

    python scripts/apply_nl_fees.py            # preview
    python scripts/apply_nl_fees.py --write    # save

1. CONVERSION. import_studiekeuzedatabase.py stored the LCSK fee in EUR in the
   USD fields the engine reads, so every priced Dutch programme looked ~8%
   cheaper than a French, German or UK one. The importer now converts; this
   repairs the existing records (base_tuition_* = tuition_eur × 1.08).

2. UNPRICED RECORDS. LCSK carries no institutional fee for 74 programmes. The
   Dutch statutory fee does not apply to non-EU students, so there is no
   national rate to fall back on. Two sources, in order:
     a. the institution's own published non-EU institutional fee for bachelors
        (latest year shown; where the page has already moved to 2027-28, that
        is the year a student applying now would start);
     b. otherwise, the highest non-EU tariff LCSK publishes for the same
        institution's other bachelors in this catalogue (upper bound, as in
        apply_uk_fees.py).
   Private institutions with neither (Nyenrode, Netherlands Business Academy)
   stay unknown.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app/data"
PROGRAMS = DATA / "programs.json"

EUR_USD = 1.08
VERIFIED_ON = "2026-12-19"

# Institution's own page: (EUR per year, academic year, URL)
OFFICIAL = {
    "Delft University of Technology": (
        20563.0, "2027/28",
        "https://tudelft.nl/en/onderwijs/opleidingen/bachelors/computer-science-and-engineering/"
        "bachelor-of-computer-science-and-engineering/from-application-to-enrollment/tuition-and-fees"),
    "Eindhoven University of Technology": (
        18600.0, "2026/27",
        "https://www.tue.nl/en/education/become-a-tue-student/tuition-fees-and-other-study-costs/tuition-fee"),
    "The Hague University of Applied Sciences": (
        10528.0, "2026/27", "https://www.thuas.com/media/collegegeldmeter-2026-2027-eng"),
    "NHL Stenden University of Applied Sciences": (
        10630.0, "2027/28",
        "https://www.nhlstenden.com/en/practical-information/tuition-fees/institutional-tuition-fee"),
    "ArtEZ University of the Arts": (
        12205.0, "2026/27", "https://www.artez.nl/en/study-at-artez/financial-matters/tuition-fees"),
    "Amsterdam University of Applied Sciences": (
        10951.0, "2027/28", "https://amsterdamuas.com/study/international-admissions/tuition-fees"),
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    progs = json.loads(PROGRAMS.read_text(encoding="utf-8"))
    nl = [p for p in progs if p.get("country") == "Netherlands"]
    done: Counter = Counter()

    # 1. conversion (idempotent: only where the USD field still equals the EUR figure)
    for p in nl:
        eur = p.get("tuition_eur")
        if eur and p.get("base_tuition_international") == eur:
            usd = round(eur * EUR_USD, 2)
            p["base_tuition_international"] = usd
            if p.get("base_tuition_domestic") == eur:
                p["base_tuition_domestic"] = usd
            done["EUR stored as USD → converted"] += 1

    # 2. unpriced records
    sibling_max: dict[str, tuple[float, str]] = {}
    by_inst = defaultdict(list)
    for p in nl:
        if p.get("tuition_kind") == "Non-EU/EAA" and p.get("tuition_eur"):
            by_inst[p["university"]].append(p)
    for inst, ps in by_inst.items():
        top = max(ps, key=lambda q: q["tuition_eur"])
        sibling_max[inst] = (top["tuition_eur"], top.get("tuition_source_url", ""))

    for p in nl:
        if not p.get("tuition_unknown"):
            continue
        inst = p["university"]
        if inst in OFFICIAL:
            eur, year, url = OFFICIAL[inst]
            precision, src = "institution_level", "Institution's published non-EU institutional fee (bachelor)"
            note = (f"Kurumun kendi sayfasında yayımlanan AB dışı lisans harcı ({year}). Programa "
                    f"özel tutar okunmadı; bazı programlar farklı olabilir.")
        elif inst in sibling_max:
            eur, url = sibling_max[inst]
            year = "2026"
            precision, src = "institution_range", "Highest LCSK non-EU tariff among this institution's bachelors"
            note = ("Bu program için harç yayımlanmamış; aynı kurumun diğer lisans programlarında "
                    "yayımlanan en yüksek AB dışı harç kullanıldı, böylece maliyet düşük gösterilmez.")
        else:
            done["still unknown (private, no source)"] += 1
            continue
        p["base_tuition_international"] = round(eur * EUR_USD, 2)
        p["base_tuition_domestic"] = round(eur * EUR_USD, 2)
        p.pop("tuition_unknown", None)
        p["tuition_eur"] = eur
        p["tuition_kind"] = "Non-EU institutional fee"
        p["tuition_precision"] = precision
        p["tuition_year"] = year
        p["tuition_source"] = src
        if url:
            p["tuition_source_url"] = url
        p["tuition_verified_on"] = VERIFIED_ON
        p["tuition_note"] = note
        done[f"unknown → {precision}"] += 1

    for r, n in done.most_common():
        print(f"   {n:>4}  {r}")
    if not args.write:
        print("\nPreview only. Re-run with --write to save.")
        return
    PROGRAMS.write_text(json.dumps(progs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwritten → {PROGRAMS}")


if __name__ == "__main__":
    main()
