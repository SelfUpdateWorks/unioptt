#!/usr/bin/env python3
"""
Import English-taught full-time bachelor programmes from the Studiekeuzedatabase
into app/data/programs.json.

Source
------
Studiekeuzedatabase, run by Landelijk Centrum Studiekeuze (LCSK), an initiative
of the Dutch Ministry of OCW. The programme list comes from DUO's RIO register,
so it covers every NVAO-accredited programme in Dutch higher education.

Access was applied for on 15 December 2026 and approved on 17 December 2026.
The export used here is the CSV bundle from portal.skdb.nl, API v1 release 26.7.
Use is governed by the leveringsvoorwaarden v. 25.1 and the publication
guidelines, both accepted in the application. LCSK must be credited as the
source wherever this data is shown.

What this script does and does not take
---------------------------------------
Takes, unchanged, the values LCSK supplies: programme and institution names,
city, degree title, ECTS, instruction language, the non-statutory tuition
(instellingscollegegeld — the fee a non-EEA student actually pays), the
language admission requirement with its exam and minimum score, the numerus
fixus capacity where one exists, and the NSE satisfaction average.

Derives two things, both recorded as ours:

  discipline_broad  — a translation of LCSK's own lcskSector/lcskCluster into
                      the twelve-value vocabulary the rest of the catalogue
                      uses. This is a mapping of a field they supply, not an
                      inference from free text.

  min_language_cefr — the CEFR band the engine compares against, read off the
                      IELTS score LCSK publishes, using the standard IELTS/CEFR
                      alignment. The original exam name and score are kept
                      beside it so the derivation can be checked.

Does NOT derive primary_riasec. That one is inferred from programme text, and
the question of whether derived fields need anything further from LCSK was
asked in the application and has not been answered. Without it the interest
term returns a flat 50 for every Dutch record — a real cost, and a deliberate
one. `scripts/tag_riasec_uk.py` fills it in one command if the answer comes
back, or if the decision is taken to proceed and document it.

Usage
-----
    python scripts/import_studiekeuzedatabase.py              # dry run
    python scripts/import_studiekeuzedatabase.py --write      # merge
"""

from __future__ import annotations

import argparse
import collections
import csv
import io
import json
import re
import zipfile
from datetime import date
from pathlib import Path

EUR_USD = 1.08   # same rough rate as build_catalogue.py and apply_fr_fees.py

HERE      = Path(__file__).resolve().parent
DATA      = HERE.parent / "app" / "data"
PROGRAMS  = DATA / "programs.json"
EXTERNAL  = DATA / "_external"

SOURCE_NAME = "Studiekeuzedatabase (LCSK / Studiekeuze123, from DUO RIO)"
PORTAL_URL  = "https://portal.skdb.nl/"
TODAY       = date.today().isoformat()


# ── discipline mapping ────────────────────────────────────────────────────────
# Cluster first, because a sector is too coarse: "Exact en Informatica" holds
# both Informatica and Natuur- en Sterrenkunde, which belong in different
# buckets. Sector is the fallback when no cluster rule matches.

CLUSTER_RULES: list[tuple[str, str]] = [
    (r"informatica|informatiekunde|kunstmatige intelligentie|digitale veiligheid|game architecture",
     "Computer Science & IT"),
    (r"wiskunde|natuur- en sterrenkunde|technische natuurkunde|chemie|scheikunde|aardwetenschappen|bèta en beleid",
     "Natural Sciences & Mathematics"),
    (r"bouwkunde|ruimtelijke ordening|planologie|sociale geografie",
     "Architecture & Planning"),
    (r"landbouw|milieu|voeding",
     "Agriculture & Environment"),
    (r"biologie|geneeskunde|verpleegkunde|fysiotherapie|ergotherapie|logopedie|farmaceut"
     r"|mondzorg|tandheelkunde|verloskunde|diagnostiek|di[eë]tetiek|gezondheid|diergeneeskunde"
     r"|dierwetenschappen|biowetenschappen|labaratorium|laboratorium",
     "Life Sciences & Medicine"),
    (r"^recht|rechten|fiscaal recht|internationaal en europees recht",
     "Law"),
    (r"kunstacademie|muziek|dans|toneel|ontwerpen|industrieel produkt ontwerpen",
     "Arts & Design"),
    (r"wijsbegeerte|geschiedenis|archeologie|theologie|levensbeschouwing|kunst- en cultuurstudies"
     r"|kunstgeschiedenis|taal|literatuur|talen|cultuur|vertaalopleidingen",
     "Humanities"),
    (r"communicatie|journalistiek|mediastudies|informatiestudies",
     "Social Sciences"),
    (r"leraar|lerarenopleiding|pedagogiek|onderwijskunde|lichamelijke opvoeding",
     "Education"),
    (r"econometrie|economie|bedrijfs|business|management|accountancy|toerisme|hotelschool"
     r"|vastgoed|makelaardij|financial services|retail",
     "Business & Economics"),
    (r"werktuigbouwkunde|elektrotechniek|civiele techniek|mechatronica|constructiestudies"
     r"|vervoer en logistiek|zee- en luchtvaart|techniek",
     "Engineering & Technology"),
    (r"psychologie|sociologie|sociale studies|social work|antropologie|politicologie"
     r"|bestuur|criminologie|veiligheidskunde|maatschappelijk werk|sport en bewegen"
     r"|creatieve therapie|juridische dienstverlening",
     "Social Sciences"),
]

SECTOR_FALLBACK = {
    "Aarde en Milieu":        "Agriculture & Environment",
    "Economie en Bedrijf":    "Business & Economics",
    "Exact en Informatica":   "Natural Sciences & Mathematics",
    "Gedrag en Maatschappij": "Social Sciences",
    "Gezondheid":             "Life Sciences & Medicine",
    "Kunst en Cultuur":       "Arts & Design",
    "Onderwijs en Opvoeding": "Education",
    "Recht en Bestuur":       "Law",
    "Taal en Communicatie":   "Humanities",
    "Techniek":               "Engineering & Technology",
    # "Interdisciplinair" is deliberately absent: Liberal Arts and Sciences,
    # Militaire Wetenschappen and Aarde en Economie do not share a bucket, and
    # an empty field is truer than a guess.
}


def map_discipline(sector: str, cluster: str) -> tuple[str | None, str]:
    text = (cluster or "").lower()
    for pattern, label in CLUSTER_RULES:
        if re.search(pattern, text):
            return label, f"mapped from LCSK lcskCluster ({cluster})"
    if sector in SECTOR_FALLBACK:
        return SECTOR_FALLBACK[sector], f"mapped from LCSK lcskSector ({sector})"
    return None, ""


# ── vocational track ──────────────────────────────────────────────────────────
# Same rule the rest of the catalogue uses: academic study *about* religion is
# a humanities subject and stays; training *for* ministry is gated out for
# every student alike. No question about religion is ever asked of a student.

CONFESSIONAL_NL = re.compile(
    r"\b(predikant|pastoraal|priesteropleiding|theologische universiteit|seminarie)\b", re.I
)
ACADEMIC_RELIGION_NL = re.compile(
    r"\b(religiewetenschap|religious studies|levensbeschouwing|godsdienstwetenschap)\b", re.I
)
STATE_TEACHING_NL = re.compile(r"\b(lerarenopleiding|leraar|pabo)\b", re.I)


def vocational_track(name: str, cluster: str) -> str | None:
    text = f"{name} {cluster}"
    if ACADEMIC_RELIGION_NL.search(text):
        return None
    if CONFESSIONAL_NL.search(text):
        return "confessional"
    if STATE_TEACHING_NL.search(text):
        return "state_teaching"
    return None


# ── IELTS → CEFR ──────────────────────────────────────────────────────────────
# The British Council / IELTS published alignment. Bands are wide on purpose:
# 6.5 sits at the top of B2 and is not read as C1, because rounding a student
# up into a level they do not hold would admit them to a programme that will
# reject them.

def ielts_to_cefr(score: float) -> str | None:
    if score >= 8.0:  return "C2"
    if score >= 7.0:  return "C1"
    if score >= 5.5:  return "B2"
    if score >= 4.0:  return "B1"
    return None


DEGREE_AWARD = {
    "Bachelor of Science":                 "BSc",
    "Bachelor of Arts":                    "BA",
    "Bachelor of Laws":                    "LLB",
    "Bachelor of Business Administration": "BBA",
    "Bachelor of Education":               "BEd",
    "Bachelor of Social Work":             "BSW",
    "Bachelor of Music":                   "BMus",
}


def read_table(z: zipfile.ZipFile, name: str) -> list[dict]:
    raw = z.read(f"data/{name}.csv").decode("utf-8-sig", "replace")
    return list(csv.DictReader(io.StringIO(raw)))


def title_city(s: str) -> str:
    """LCSK stores cities upper-case. 's-Hertogenbosch and Den Haag must survive."""
    out = " ".join(w.capitalize() for w in (s or "").split())
    return out.replace("'S-", "'s-")


def build(zip_path: Path) -> list[dict]:
    z = zipfile.ZipFile(zip_path)

    inst = {r["instellingSkdb"]: r for r in read_table(z, "instellingen")}
    vest = {(r["instellingSkdb"], r["vestigingSkdb"]): r for r in read_table(z, "vestigingen")}

    # instruction language, full-time only, dominant language wins
    langs: dict[str, dict[str, float]] = collections.defaultdict(dict)
    for r in read_table(z, "talen"):
        if r["hoviProductVorm"] == "fulltime":
            try:
                langs[r["opleidingSkdb"]][r["taalOnderwijs"]] = float(r["taalOnderwijsPerc"] or 0)
            except ValueError:
                pass

    # The fee a non-EEA student pays. LCSK publishes three kinds of tariff in
    # this table — collegeGeldSoort is "Non-EU/EAA", "EU/EAA" or the generic
    # "Instellingscollegegeld" — and they differ by a factor of five. A Turkish
    # applicant pays the first; the second is wrong for her and would make a
    # EUR 15,000 programme look like EUR 2,700. So Non-EU/EAA is taken where it
    # exists, the generic institutional tariff only as a fallback, and EU/EAA
    # never. Where several tariffs share the kind and the year the highest is
    # used, for the same reason the UK upper bound is: a student who budgets
    # for the low band and meets the high one has a broken plan.
    FEE_RANK = {"Non-EU/EAA": 0, "Instellingscollegegeld": 1}
    fees: dict[str, list[tuple[int, int, float, str]]] = collections.defaultdict(list)
    for r in read_table(z, "nietwettelijkecollegegelden"):
        if r["hoviProductVorm"] != "fulltime":
            continue
        if r.get("collegeGeldPeriode") != "Jaar":
            continue
        rank = FEE_RANK.get(r.get("collegeGeldSoort", ""))
        if rank is None:
            continue
        try:
            fees[r["opleidingSkdb"]].append(
                (rank, int(r["collegeGeldJaar"]), float(r["collegeGeldBedragNietWettelijk"]),
                 r.get("collegeGeldSoort") or "")
            )
        except (ValueError, TypeError):
            pass

    # language admission requirements
    reqs: dict[str, list[dict]] = collections.defaultdict(list)
    for r in read_table(z, "taaltoelatingseisen"):
        if r["hoviProductVorm"] == "fulltime":
            reqs[r["opleidingSkdb"]].append(r)

    # numerus fixus / decentralised selection, keyed by opleidingCode
    fixus: dict[str, dict] = {}
    for r in read_table(z, "lotingopleidingendecentralesele"):
        if r.get("opleidingVorm") == "Voltijd":
            fixus[r["opleidingCode"]] = r

    out: list[dict] = []
    for op in read_table(z, "opleidingen"):
        if op["graad"] != "Bachelor" or op["isVoltijd"] != "1":
            continue
        sk = op["opleidingSkdb"]
        d = langs.get(sk)
        if not d or max(d, key=d.get) != "en":
            continue

        i = inst.get(op["instellingSkdb"], {})
        v = vest.get((op["instellingSkdb"], op["vestigingSkdb"]), {})

        name = (op.get("opleidingNaamEngels") or op.get("hoviOpleidingNaamEngels")
                or op.get("opleidingNaam") or "").strip()
        university = (i.get("instellingNaamEngels") or i.get("instellingNaam") or "").strip()
        city = title_city(op.get("bezoekAdresStad") or v.get("bezoekAdresStad") or "")
        cluster, sector = op.get("lcskCluster", ""), op.get("lcskSector", "")

        rec: dict = {
            "id":       f"nl_{op['instellingCode']}_{op['opleidingCode']}_{sk}",
            "university": university,
            "program":    name,
            "country":    "Netherlands",
            "city":       city,
            "language":   "EN",
            "program_type": name,
            "croho_code": op.get("opleidingCode"),
            "rio_name":   op.get("rioNaam"),
            "institution_type": i.get("instellingSoort"),      # Universiteit / Hogeschool
            "ho_type":    op.get("soortHo"),                    # WO / HBO
            "degree_award": DEGREE_AWARD.get(op.get("diplomaTitel", ""), ""),
            "scholarships": [],
            "required_curriculum": [],
            "verification_status": "Inferred",
            "data_source": SOURCE_NAME,
            "dataset_url": PORTAL_URL,
            "dataset_release": "API v1 — 26.7",
            "last_verified": TODAY,
        }

        try:
            rec["course_length_stages"] = float(op["studieLastEcts"]) / 60.0
        except (ValueError, TypeError, KeyError):
            pass

        # ── discipline ────────────────────────────────────────────────────
        disc, how = map_discipline(sector, cluster)
        if disc:
            rec["discipline_broad"] = disc
            rec["discipline_source"] = how
        if op.get("iscedCluster"):
            rec["isced_cluster"] = op["iscedCluster"]

        track = vocational_track(name, cluster)
        if track:
            rec["vocational_track"] = track

        # ── tuition ───────────────────────────────────────────────────────
        f = fees.get(sk)
        if f:
            best_rank = min(r_ for r_, _, _, _ in f)
            same_kind = [(y, a, s) for r_, y, a, s in f if r_ == best_rank]
            latest = max(y for y, _, _ in same_kind)
            same_year = [(a, s) for y, a, s in same_kind if y == latest]
            amount = max(a for a, _ in same_year)
            kind = same_year[0][1]
            # The engine works in USD (as apply_uk_fees.py and build_catalogue.py
            # do); LCSK publishes EUR. Storing the EUR figure unconverted made
            # every Dutch programme look ~8% cheaper than it is.
            rec["base_tuition_international"] = round(amount * EUR_USD, 2)
            rec["base_tuition_domestic"] = round(amount * EUR_USD, 2)
            rec["tuition_eur"] = amount
            rec["tuition_year"] = str(latest)
            rec["tuition_kind"] = kind
            rec["tuition_precision"] = "programme_level"
            rec["tuition_verified_on"] = TODAY
            rec["tuition_source"] = f"{kind} tariff, as published to LCSK"
            if kind != "Non-EU/EAA":
                rec["tuition_note"] = (
                    "No separate non-EEA tariff is published for this programme; the "
                    "general institutional tariff is used. A non-EEA applicant may be "
                    "charged more."
                )
            elif len(same_year) > 1:
                rec["tuition_note"] = (
                    f"{len(same_year)} non-EEA tariffs published for {latest}; the highest "
                    f"is used so the cost is not understated."
                )
            if op.get("collegeGeldUrl"):
                rec["tuition_source_url"] = op["collegeGeldUrl"]
        else:
            # 0.0 with the flag beside it, matching the convention the UK import
            # set: the engine neutralises the financial term when tuition_unknown
            # is true, and a missing key raises where a zero does not.
            rec["base_tuition_international"] = 0.0
            rec["base_tuition_domestic"] = 0.0
            rec["tuition_unknown"] = True
            rec["tuition_note"] = (
                "No instellingscollegegeld published to LCSK for this programme. The "
                "financial term is neutral for this record rather than treating a "
                "missing fee as free."
            )

        # ── language requirement ──────────────────────────────────────────
        rr = reqs.get(sk, [])
        ielts = [float(x["minimumScore"]) for x in rr
                 if x["taalExamenNaam"] == "IELTS overall band" and x.get("minimumScore")]
        if ielts:
            band = ielts_to_cefr(max(ielts))
            if band:
                rec["min_language_cefr"] = band
                rec["language_requirement_source"] = (
                    f"IELTS overall {max(ielts):g} (LCSK taaltoelatingseisen), "
                    f"read as {band} on the published IELTS/CEFR alignment"
                )
        if rr:
            rec["language_exams"] = sorted({
                f"{x['taalExamenNaam']} {x['minimumScore']}" for x in rr if x.get("minimumScore")
            })

        # ── admission difficulty ──────────────────────────────────────────
        nf = fixus.get(op["opleidingCode"])
        if nf:
            rec["admission_mode"] = "Selection procedure"
            rec["numerus_fixus_capacity"] = nf.get("capaciteit")
            rec["application_deadline"] = nf.get("aanmeldDatumUiterlijk")
            if nf.get("lotingUrl"):
                rec["admission_source_url"] = nf["lotingUrl"]
        else:
            rec["admission_mode"] = "Without admission restriction"

        # ── satisfaction: stored, never scored ────────────────────────────
        avg = op.get("algemeenOordeelGewogenGemiddelde")
        if avg:
            try:
                rec["nse_satisfaction"] = {
                    "weighted_average_of_5": round(float(avg), 2),
                    "respondents": op.get("algemeenOordeelAantal") or None,
                    "survey_year": op.get("enqueteJaar") or None,
                    "source": "Nationale Studenten Enquête, via LCSK",
                    "note": ("Shown to the student with its source. Not used in scoring: it "
                             "exists for Dutch records only, and a signal present on a "
                             "quarter of the catalogue would rank records by whether data "
                             "exists rather than by fit. See findings-log F22."),
                }
            except ValueError:
                pass

        if op.get("studentenAantal"):
            rec["enrolled_students"] = op["studentenAantal"]

        out.append(rec)

    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", default=None, help="path to the skdb CSV export")
    ap.add_argument("--write", action="store_true", help="merge into programs.json")
    args = ap.parse_args()

    if args.zip:
        zip_path = Path(args.zip)
    else:
        found = sorted(EXTERNAL.glob("export-skdb-*csv.zip"))
        if not found:
            raise SystemExit(f"No export-skdb-*csv.zip in {EXTERNAL}")
        zip_path = found[-1]

    recs = build(zip_path)

    print(f"source : {zip_path.name}")
    print(f"records: {len(recs)}  (English-taught, full-time, bachelor)")
    fee_n  = sum(1 for r in recs if not r.get("tuition_unknown"))
    cefr_n = sum(1 for r in recs if r.get("min_language_cefr"))
    disc_n = sum(1 for r in recs if r.get("discipline_broad"))
    nse_n  = sum(1 for r in recs if r.get("nse_satisfaction"))
    fix_n  = sum(1 for r in recs if r.get("admission_mode") == "Selection procedure")
    print(f"  tuition published   {fee_n:>4}/{len(recs)}")
    print(f"  CEFR from IELTS     {cefr_n:>4}/{len(recs)}")
    print(f"  discipline mapped   {disc_n:>4}/{len(recs)}")
    print(f"  NSE stored          {nse_n:>4}/{len(recs)}   (not scored)")
    print(f"  numerus fixus       {fix_n:>4}/{len(recs)}")
    print(f"  primary_riasec         0/{len(recs)}   (held — LCSK question unanswered)")

    amounts = sorted(r["base_tuition_international"] for r in recs
                     if r.get("base_tuition_international"))
    if amounts:
        print(f"  fee range           EUR {amounts[0]:,.0f} – {amounts[-1]:,.0f}  "
              f"median {amounts[len(amounts)//2]:,.0f}")

    print("\ndiscipline:")
    for k, n in collections.Counter(r.get("discipline_broad") for r in recs).most_common():
        print(f"  {n:>4}  {k}")

    unmapped = [r for r in recs if not r.get("discipline_broad")]
    if unmapped:
        print(f"\nunmapped ({len(unmapped)}):")
        for r in unmapped[:12]:
            print(f"    {r['program'][:48]:50}{r['university'][:34]}")

    track = collections.Counter(r.get("vocational_track") for r in recs if r.get("vocational_track"))
    if track:
        print("\nvocational_track:", dict(track))

    if not args.write:
        print("\n(dry run — pass --write to merge)")
        return

    progs = json.loads(PROGRAMS.read_text(encoding="utf-8"))
    before = len(progs)
    keep = [p for p in progs if not str(p.get("id", "")).startswith("nl_")]
    replaced = before - len(keep)

    # Nine Dutch records were hand-written in June, before any register was
    # available. Where LCSK now carries the same programme its version wins on
    # every count: an official source, the real non-EEA fee with the year, the
    # language requirement as an exam score, and whether a numerus fixus
    # applies. Keeping both would show the student one programme twice, with
    # two different fees. Matched by institution and programme name after
    # stripping the degree prefix and any parenthetical.
    def norm(s: str) -> str:
        s = re.sub(r"\([^)]*\)", " ", (s or "").lower())
        s = re.sub(r"^\s*(bsc|ba|llb|bba)\b", " ", s)
        s = re.sub(r"\b(university of|university|technology|the)\b", " ", s)
        return re.sub(r"[^a-z0-9]+", "", s)

    index = {(norm(r["university"]), norm(r["program"])) for r in recs}
    superseded = [
        q for q in keep
        if q.get("country") == "Netherlands"
        and (norm(q.get("university", "")), norm(q.get("program", ""))) in index
    ]
    if superseded:
        print("\nsuperseded by the register, dropped:")
        for q in superseded:
            print(f"    {q['id']:26}{q.get('university','')[:34]:36}{q.get('program','')[:36]}")
        drop = {id(q) for q in superseded}
        keep = [q for q in keep if id(q) not in drop]

    keep.extend(recs)
    PROGRAMS.write_text(json.dumps(keep, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nmerged: {before} → {len(keep)}"
          + (f"  (replaced {replaced} earlier nl_ records)" if replaced else "")
          + (f", {len(superseded)} hand-written Dutch records superseded" if superseded else ""))


if __name__ == "__main__":
    main()
