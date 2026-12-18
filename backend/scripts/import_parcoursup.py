#!/usr/bin/env python3
"""
Import a balanced sample of degree-level French programmes from the Parcoursup
course map into app/data/programs.json.

Source
------
*Cartographie des formations Parcoursup*, published by the Ministère de
l'Enseignement supérieur, de la Recherche et de l'Espace on data.gouv.fr under
the **Licence Ouverte v2.0 (Etalab)** — commercial reuse permitted, attribution
required. Updated daily; the export carries sessions 2020 through 2026 and only
the current session is read.

  https://www.data.gouv.fr/datasets/cartographie-des-formations-parcoursup

Who this is for
---------------
Four entries in app/data/high_schools_turkey.json award a French
baccalauréat — Lycée Français Pierre Loti, Lycée Français Charles de Gaulle,
Lycée Galatasaray, and the Notre Dame de Sion / Saint Benoît / Saint Joseph
group. A holder of the French bac applies through Parcoursup wherever they
live, so the whole French catalogue is directly open to them, and they already
hold the language. For every other student the language gate closes these
records, which is the correct answer: they are taught in French.

What this source does NOT carry
-------------------------------
No tuition, no language requirement, no entry requirement. Every record is
written with `tuition_unknown` and the engine's financial term stays neutral
for it.

That is not laziness about the fee — the fee is genuinely indeterminate. The
*droits différenciés* apply to non-EU students, and holding a French
baccalauréat does not by itself exempt anyone: the ministry's own FAQ says so.
Exemption is a case-by-case dérogation, and décret n° 2026-385 of 19 May 2026
capped what universities may grant. In practice most non-EU students do receive
one — 100,400 of 111,400 in the 2024 intake — but "most" is not a number we can
put against a programme. Each record carries a note and the student is sent to
the institution's own page.

Scope
-----
Degree-level formations only: Licence (and its sélective / santé variants),
BUT, écoles d'ingénieurs, écoles de commerce, CMI, DEUST. BTS and CPGE are
excluded — a BTS is a two-year diploma and a CPGE is not a degree at all, and
showing either beside a three-year licence invites a comparison that is not
meaningful. Both are real routes for a Galatasaray graduate and are a separate
piece of work, together with the foundation-year question.

The sample is balanced the way the UK import is: round-robin across discipline
groups, capped per institution, so one large université cannot take a fifth of
the slots.

Usage
-----
    python scripts/import_parcoursup.py                 # dry run
    python scripts/import_parcoursup.py --write         # merge
    python scripts/import_parcoursup.py --target 450 --per-institution 4
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import re
from datetime import date
from pathlib import Path

HERE     = Path(__file__).resolve().parent
DATA     = HERE.parent / "app" / "data"
PROGRAMS = DATA / "programs.json"
EXTERNAL = DATA / "_external"

SOURCE_NAME = "Cartographie des formations Parcoursup (MESR)"
DATASET_URL = "https://www.data.gouv.fr/datasets/cartographie-des-formations-parcoursup"
LICENCE     = "Licence Ouverte v2.0 (Etalab)"
SESSION     = "2026"
TODAY       = date.today().isoformat()

ETAB = "Nom de l'établissement"
TYPE = "Types de formation"
MENT = "Mentions/Spécialités"
NAME = "Nom long de la formation"
FICHE = "Lien vers la fiche formation"
SITE = "Site internet de l'établissement"

DEGREE_KINDS = {
    "Licence", "Licence sélective", "BUT", "DEUST", "Etudes de santé",
    "Formations des écoles d'ingénieurs",
    "Formations des écoles de commerce et de management",
    "C.M.I - Cursus Master en Ingénierie",
}
EXCLUDED_KINDS = {"BTS - BTSA - BTSM", "CPGE", "Certificats de spécialisation et FCIL"}

TUITION_NOTE = (
    "Parcoursup yayını harç bilgisi içermiyor. Fransa'da AB dışı öğrenciler için "
    "droits différenciés geçerli; Fransız bakaloryası tek başına muafiyet hakkı "
    "vermiyor ve 19 Mayıs 2026 tarihli 2026-385 sayılı kararname üniversitelerin "
    "verebileceği muafiyete tavan getirdi. Muafiyet kuruma ve başvuruya bağlı. "
    "Güncel tutarı programın kendi sayfasından doğrulayın."
)

# ── discipline mapping ────────────────────────────────────────────────────────
# Over the mention / spécialité, which is the field that names the subject.
# Order matters: the first match wins, so narrower patterns come first.
DISCIPLINE_RULES: list[tuple[str, str]] = [
    (r"ingénieur|sciences pour l'ingénieur|génie |mécanique|électronique|électrotechnique"
     r"|matériaux|énergétique|aéronautique|automatique|industrialis|conception|maintenance"
     r"|production|technicien|cupge|prépa.*ingénieur|polytech", "Engineering & Technology"),
    (r"informatique|numérique|données|intelligence artificielle|réseaux|cyber",
     "Computer Science & IT"),
    (r"mathématiques|physique|chimie|statistique|sciences fondamentales", "Natural Sciences & Mathematics"),
    (r"santé|sanitaire|pass|infirmier|médecine|médical|pharmac|kinésithérap|imagerie"
     r"|orthoph|orthopt|ergothérap|psychomotric|pédicure|podolog|diétét|manipulateur"
     r"|maïeutique|sage-femme|odontolog|dentaire|biomédical|sciences de la vie|biolog"
     r"|vétérinaire|soins|audioprothés|prothésiste|biotechnolog", "Life Sciences & Medicine"),
    (r"agronom|agricole|environnement|écolog|sciences de la terre|géolog|forestier",
     "Agriculture & Environment"),
    (r"architecture|urbanisme|aménagement|géographie|bâtiment|travaux publics|construction",
     "Architecture & Planning"),
    (r"droit|juridique|science politique|notariat", "Law"),
    (r"commerce|management|gestion|économie|comptab|finance|marketing|administration économique"
     r"|entrepreneuriat|banque|assurance|immobilier|logistique|supply chain|transport"
     r"|tourisme|hôtellerie|deg\b|droit-économie",
     "Business & Economics"),
    (r"professorat|éducation|enseignement|pédagog", "Education"),
    (r"psycholog|sociolog|anthropolog|information\s+(et\s+)?communication|journalisme"
     r"|sciences sociales|sciences humaines|démograph|activités physiques et sportives"
     r"|sciences du sport|travail social|intervention sociale|carrières sociales"
     r"|animation soci|médiation|pluridisciplinaire", "Social Sciences"),
    (r"arts|design|spectacle|musique|danse|théâtre|cinéma|audiovisuel|patrimoine créa",
     "Arts & Design"),
    (r"langues|lettres|littérature|civilisation|philosoph|histoire|archéolog|humanités"
     r"|sciences du langage|théolog|musicolog|traduct", "Humanities"),
]


# Écoles publish a mention of "Formation Bac + 3" or "Formation d'ingénieur
# Bac + 5", which names a level and not a subject. In those rows the subject is
# in the institution name — "Bachelor UniLaSalle - Géologie et Environnement" —
# so that is read as a fallback, and recorded as such.
GENERIC_MENTION = re.compile(r"^formation\s+(bac|d'ingénieur|des écoles)|^bac\s*\+", re.I)


# Last resort: the formation type itself. An école d'ingénieurs teaches
# engineering and an école de commerce teaches business whatever its mention
# field says, and several of them publish nothing more specific than
# "Formation Bac + 3".
TYPE_FALLBACK = [
    ("écoles d'ingénieurs", "Engineering & Technology"),
    ("Cursus Master en Ingénierie", "Engineering & Technology"),
    ("écoles de commerce et de management", "Business & Economics"),
]


def map_discipline(mention: str, name: str, institution: str = "",
                   formation_type: str = "") -> tuple[str | None, str]:
    text = f"{mention} {name}".lower()
    for pattern, label in DISCIPLINE_RULES:
        if re.search(pattern, text):
            return label, f"mapped from Parcoursup mention ({mention[:60]})"
    if institution and (not mention or GENERIC_MENTION.search(mention)):
        low = institution.lower()
        for pattern, label in DISCIPLINE_RULES:
            if re.search(pattern, low):
                return label, f"mapped from institution name ({institution[:60]})"
    for needle, label in TYPE_FALLBACK:
        if needle in (formation_type or ""):
            return label, f"mapped from Parcoursup formation type ({needle})"
    return None, ""


def clean_commune(s: str) -> str:
    """'Paris  6e  Arrondissement' and 'Saint-Denis' both appear; squeeze spaces."""
    s = re.sub(r"\s+", " ", (s or "")).strip()
    return re.sub(r"\s+\d+e?\s+Arrondissement$", "", s, flags=re.I)


def clean_institution(s: str) -> str:
    """Names carry a trailing locality and département: 'Université de Lille (59)'."""
    s = re.sub(r"\s*\([^)]*\)\s*$", "", (s or "")).strip()
    return re.sub(r"\s+", " ", s)


def parent_institution(s: str) -> str:
    """
    The per-institution cap counts the university, not the campus. Parcoursup
    lists each site and each UFR as its own row — "Aix-Marseille Université -
    Site d'Aix", "Antenne de Cergy de l'UFR Lettres et Sciences Humaines" —
    and without this the cap is no cap at all: one université took four slots
    four times over in the first run.
    """
    s = clean_institution(s)
    s = re.sub(r"^Antenne d[eu]\s+\S+\s+de\s+l[ae']?\s*", "", s, flags=re.I)
    s = re.sub(r"\s+-\s+(Site|Campus|Antenne|Pôle|Centre|UFR|IUT|Département)\b.*$", "",
               s, flags=re.I)
    s = re.sub(r"\s+-\s+[A-ZÀ-Ý][\w'À-ÿ-]*(\s+[A-ZÀ-Ý][\w'À-ÿ-]*)?$", "", s)
    return s.strip(" -")


def clean_mention(s: str) -> str:
    return re.sub(r"^\s*L1\s*-\s*", "", (s or "")).strip()


def parse_latlon(s: str) -> tuple[float, float] | None:
    try:
        lat, lon = (x.strip() for x in (s or "").split(","))
        return float(lat), float(lon)
    except (ValueError, AttributeError):
        return None


def load_candidates(csv_path: Path) -> list[dict]:
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f, delimiter=";") if r.get("Session") == SESSION]
    out = []
    for r in rows:
        kinds = set(r[TYPE].split(","))
        if not (kinds & DEGREE_KINDS) or (kinds & EXCLUDED_KINDS):
            continue
        out.append(r)
    return out


def sample(rows: list[dict], target: int, per_institution: int) -> list[dict]:
    """Round-robin across discipline groups, capped per institution."""
    buckets: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        disc, _ = map_discipline(clean_mention(r[MENT]), r[NAME],
                                 clean_institution(r[ETAB]), r[TYPE])
        buckets[disc or "—"].append(r)

    for key in buckets:
        buckets[key].sort(key=lambda r: (parent_institution(r[ETAB]), r[MENT]))

    picked: list[dict] = []
    seen_inst: collections.Counter = collections.Counter()
    seen_key: set[tuple[str, str]] = set()
    order = sorted(buckets, key=lambda k: -len(buckets[k]))
    cursor = {k: 0 for k in buckets}

    while len(picked) < target:
        progressed = False
        for key in order:
            if len(picked) >= target:
                break
            bucket = buckets[key]
            i = cursor[key]
            while i < len(bucket):
                r = bucket[i]
                i += 1
                inst = parent_institution(r[ETAB])
                dedupe = (inst.lower(), clean_mention(r[MENT]).lower())
                if dedupe in seen_key or seen_inst[inst] >= per_institution:
                    continue
                picked.append(r)
                seen_inst[inst] += 1
                seen_key.add(dedupe)
                progressed = True
                break
            cursor[key] = i
        if not progressed:
            break
    return picked


def to_record(r: dict) -> dict:
    inst    = clean_institution(r[ETAB])
    mention = clean_mention(r[MENT])
    city    = clean_commune(r["Commune"])
    gta     = r.get("Code interne Parcoursup de la formation") or ""
    uai     = r.get("Identifiant de l'établissement") or ""

    rec: dict = {
        "id": f"fr_{uai}_{gta}_{abs(hash((inst, mention))) % 10**6}",
        "university": inst,
        "institution_group": parent_institution(r[ETAB]),
        "program": mention or r[NAME],
        "country": "France",
        "city": city,
        "region": r.get("Région") or None,
        "language": "FR",          # Parcoursup publishes no language; French is the default
        "program_type": mention or r[NAME],
        "formation_type": r[TYPE],
        "institution_sector": r.get("Types d'établissement"),
        "scholarships": [],
        "required_curriculum": [],
        "verification_status": "Inferred",
        "data_source": SOURCE_NAME,
        "data_licence": LICENCE,
        "dataset_url": DATASET_URL,
        "session": SESSION,
        "last_verified": TODAY,
        "base_tuition_international": 0.0,
        "base_tuition_domestic": 0.0,
        "tuition_unknown": True,
        "tuition_note": TUITION_NOTE,
    }

    if r.get(FICHE):
        rec["source_url"] = r[FICHE]
    if r.get(SITE):
        rec["institution_url"] = r[SITE]

    ll = parse_latlon(r.get("Localisation", ""))
    if ll:
        rec["latitude"], rec["longitude"] = ll

    disc, how = map_discipline(mention, r[NAME], inst, r[TYPE])
    if disc:
        rec["discipline_broad"] = disc
        rec["discipline_source"] = how

    if r.get("Formations en apprentissage"):
        rec["apprenticeship_available"] = True
    if "Licence sélective" in r[TYPE] or "écoles" in r[TYPE]:
        rec["admission_mode"] = "Selection procedure"
    else:
        rec["admission_mode"] = "Without admission restriction"

    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=None)
    ap.add_argument("--target", type=int, default=450)
    ap.add_argument("--per-institution", type=int, default=4)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    if args.csv:
        csv_path = Path(args.csv)
    else:
        found = sorted(EXTERNAL.glob("fr-esr-cartographie_formations_parcoursup*.csv"))
        if not found:
            raise SystemExit(f"No fr-esr-cartographie_formations_parcoursup*.csv in {EXTERNAL}")
        csv_path = found[-1]

    candidates = load_candidates(csv_path)
    chosen = sample(candidates, args.target, args.per_institution)
    recs = [to_record(r) for r in chosen]

    print(f"source      : {csv_path.name}  (session {SESSION})")
    print(f"degree-level: {len(candidates)}")
    print(f"sampled     : {len(recs)}  (cap {args.per_institution} per institution)")
    print(f"institutions: {len({r['university'] for r in recs})}")
    print(f"cities      : {len({r['city'] for r in recs})}")
    print(f"tuition     : 0/{len(recs)}  — not published in this source")
    print(f"discipline  : {sum(1 for r in recs if r.get('discipline_broad'))}/{len(recs)}")
    print(f"source_url  : {sum(1 for r in recs if r.get('source_url'))}/{len(recs)}")

    print("\ndiscipline:")
    for k, n in collections.Counter(r.get("discipline_broad") for r in recs).most_common():
        print(f"  {n:>4}  {k}")

    top = collections.Counter(r["university"] for r in recs).most_common(5)
    print("\nlargest institutions:", ", ".join(f"{k[:36]}·{n}" for k, n in top))
    parents = collections.Counter(r["institution_group"] for r in recs)
    print("largest parents     :",
          ", ".join(f"{k[:36]}·{n}" for k, n in parents.most_common(5)))

    unmapped = [r for r in recs if not r.get("discipline_broad")]
    if unmapped:
        print(f"\nunmapped ({len(unmapped)}):")
        for r in unmapped[:10]:
            print(f"    {r['program'][:48]:50}{r['university'][:34]}")

    if not args.write:
        print("\n(dry run — pass --write to merge)")
        return

    progs = json.loads(PROGRAMS.read_text(encoding="utf-8"))
    before = len(progs)
    keep = [p for p in progs if not str(p.get("id", "")).startswith("fr_")]
    replaced = before - len(keep)
    keep.extend(recs)
    PROGRAMS.write_text(json.dumps(keep, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nmerged: {before} → {len(keep)}"
          + (f"  (replaced {replaced} earlier fr_ records)" if replaced else ""))


if __name__ == "__main__":
    main()
