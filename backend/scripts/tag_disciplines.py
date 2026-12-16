"""
tag_disciplines.py — give every catalogue record the same subject vocabulary.

    python scripts/tag_disciplines.py                 # preview + write a review file
    python scripts/tag_disciplines.py --write         # apply to programs.json

WHY
The 600 UK records imported from Discover Uni carry `discipline_broad`,
derived from CAH codes. The other 394 — 300 German register records and 94
hand-authored ones — carry nothing. Build the field-of-study term (F18–F22)
on that and it works for the UK and nowhere else.

That is the two-standards problem again, in a new field. The first time it was
`quality_score`: present for the 94, absent for the 300, worth a flat +3.15
points to whoever happened to have it. This script closes the gap before the
engine can start depending on it.

HOW, AND WHAT IT REFUSES TO DO
Keyword rules over `program_type` and the programme name, in a fixed
precedence order so that "Engineering and Management" lands in Engineering
rather than Business, and "Commercial Law" in Law rather than Business.

A record the rules cannot place is **left empty** and written to a review file.
It is not assigned a nearest guess and it is not quietly dropped into
Humanities, which is where a lazy fallback would put it. An empty field is
visible; a wrong one is not.

Every tagged record records how it was tagged, in `discipline_source`, the
same way the harvested records record `riasec_source`. Nothing here claims to
be verified: this is a classification we derived, not a fact a university
stated, and the record says so.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app/data"
PROGRAMS = DATA / "programs.json"
REVIEW = DATA / "_discipline_review.csv"

# Precedence matters. The first discipline whose pattern matches wins, so the
# narrower, more diagnostic subjects are tested before the broad ones.
# Business is last on purpose: "management" appears inside half the German
# engineering and informatics titles, and would otherwise swallow them.
RULES: list[tuple[str, str]] = [
    ("Law", r"\b(law|jura|jurisprudence|recht\w*|legal|notar\w*)\b"),

    ("Education", r"\b(education\w*|p[aä]dagog\w*|pedagog\w*|teaching degree|"
                  r"lehramt|erziehung\w*|didakt\w*|primary teaching)\b"),

    ("Architecture & Planning",
     r"\b(architect\w*|architektur|urban (design|planning|studies)|stadtplanung|"
     r"raumplanung|landscape (architect\w*|planning)|interior architect\w*)\b"),

    ("Computer Science & IT",
     r"\b(computer scien\w*|computer applicat\w*|informatik|information system\w*|"
     r"business informatic\w*|wirtschaftsinformatik|software|data scien\w*|"
     r"artificial intelligence|machine learning|cyber\w*|comput\w* engineer\w*|"
     r"computing|media informatic\w*|information technolog\w*|"
     r"games? (design|engineer\w*|simulat\w*|scien\w*)|it[- ]security)\b"),

    ("Engineering & Technology",
     r"\b(engineer\w*|ingenieur\w*|maschinenbau|mechanical|electrical|"
     r"elektrotechnik|mechatronic\w*|bauingenieur\w*|aerospace|aeronaut\w*|"
     r"automotive|vehicle|robotic\w*|verfahrenstechnik|telecommunicat\w*|"
     r"(production|energy|materials?|manufacturing) (engineer\w*|technolog\w*))\b"),

    ("Life Sciences & Medicine",
     r"\b(medic(ine|al)|medizin\w*|nursing|pflege\w*|health\w*|gesundheit\w*|"
     r"pharma\w*|biolog\w*|biotech\w*|biomedical|molecular|neuroscien\w*|"
     r"psycholog\w*|veterinar\w*|dental|dentistry|zahnmedizin|physiotherap\w*|"
     r"midwif\w*|hebamme|nutrition|ern[aä]hrung|life scien\w*|therapeut\w*|"
     r"sport (scien\w*|therap\w*)|occupational therapy|speech therapy)\b"),

    ("Agriculture & Environment",
     r"\b(agricultur\w*|agrar\w*|forestry|forstwirtschaft|environment\w*|umwelt\w*|"
     r"sustainab\w*|nachhaltig\w*|lebensmittel|horticultur\w*|marine|ecolog\w*|"
     r"climate|water management|food (scien\w*|technolog\w*))\b"),

    ("Natural Sciences & Mathematics",
     r"\b(mathemat\w*|physics|physik|chemistry|chemie|chemical|statistic\w*|"
     r"stochastic\w*|geolog\w*|mineralog\w*|geoscien\w*|geograph\w*|astronom\w*|"
     r"actuarial|natural scien\w*|naturwissenschaft\w*)\b"),

    ("Arts & Design",
     r"\b(design\w*|arts?|kunst\w*|music|musik|film|fashion|mode|"
     r"performing|theatre|theater|schauspiel|photograph\w*|fotografie|"
     r"animation|illustration|ceramic\w*|glass|craft\w*|dance|tanz)\b"),

    ("Humanities",
     r"\b(history|histor\w*|geschichte|philosoph\w*|theolog\w*|religio\w*|"
     r"linguistic\w*|literatur\w*|germanistik|anglistik|romanistik|"
     r"(english|american|german|cultural|area|classical) studies|"
     r"musicolog\w*|ethnolog\w*|archaeolog\w*|classics|translation|languages?)\b"),

    ("Social Sciences",
     r"\b(social work|soziale arbeit|sociolog\w*|soziolog\w*|political|politik\w*|"
     r"international relations|social (scien\w*|pedagog\w*)|sozialp[aä]dagog\w*|"
     r"anthropolog\w*|communicat\w*|kommunikation|media studies|journalis\w*|"
     r"public administration|verwaltung|social|gesellschaft\w*)\b"),

    ("Business & Economics",
     r"\b(business|betriebswirtschaft\w*|bwl|management|economic\w*|economy|"
     r"volkswirtschaft\w*|finance|financial|accounting|marketing|logistic\w*|"
     r"tourism|hospitality|insurance|versicherung|commerce|commercial|"
     r"entrepreneur\w*|supply chain|real estate|immobilien|controlling|"
     r"human resource\w*|personal)\b"),
]

COMPILED = [(name, re.compile(pat, re.I)) for name, pat in RULES]


def classify(record: dict) -> tuple[str | None, str | None]:
    """Return (discipline, which field matched), or (None, None).

    The first version took the first discipline whose pattern matched, in the
    precedence order above. That is wrong for the compound subject strings the
    German register uses: "Health Management Health Economics Health Pedagogy
    Health Sciences" matched Education on the single word "Pedagogy" and was
    filed there, because Education is tested before Life Sciences. One
    sub-stream out of four decided the whole record, and the result reached a
    student as a top recommendation.

    So count instead. Every discipline is scored by how many of its keywords
    appear, and the highest count wins; precedence only breaks ties. A string
    naming health four times is health, whatever else it mentions once.
    """
    ptype = str(record.get("program_type") or "")
    pname = str(record.get("program") or "")
    for field, label in ((ptype, "program_type"), (pname, "program")):
        if not field:
            continue
        best, best_n = None, 0
        for name, rx in COMPILED:          # COMPILED is in precedence order
            n = len(rx.findall(field))
            if n > best_n:                 # strictly greater → earlier wins ties
                best, best_n = name, n
        if best:
            return best, label
    return None, None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    progs = json.loads(PROGRAMS.read_text(encoding="utf-8"))
    targets = [p for p in progs if not p.get("discipline_broad")]
    print(f"catalogue {len(progs)} · untagged {len(targets)}\n")

    tagged, unmatched = 0, []
    by_disc: Counter = Counter()
    by_field: Counter = Counter()

    for p in targets:
        disc, via = classify(p)
        if not disc:
            unmatched.append(p)
            continue
        p["discipline_broad"] = disc
        p["discipline_source"] = f"mapped_from_{via} (keyword rule)"
        tagged += 1
        by_disc[disc] += 1
        by_field[via] += 1

    print(f"tagged {tagged} · could not place {len(unmatched)}")
    print(f"matched on: {dict(by_field)}\n")
    for d, n in by_disc.most_common():
        print(f"   {n:>4}  {d}")

    if unmatched:
        REVIEW.parent.mkdir(exist_ok=True)
        with REVIEW.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "university", "program", "program_type",
                        "country", "discipline_broad  <-- fill this in"])
            for p in unmatched:
                w.writerow([p.get("id"), p.get("university"), p.get("program"),
                            p.get("program_type"), p.get("country"), ""])
        print(f"\n{len(unmatched)} left empty, listed in {REVIEW.name} for review:")
        for p in unmatched[:15]:
            print(f"   {str(p.get('program_type'))[:38]:40}{str(p.get('program'))[:44]}")
        if len(unmatched) > 15:
            print(f"   … and {len(unmatched) - 15} more")

    # whole-catalogue picture, which is the point of the exercise
    print("\n── catalogue after this pass ──")
    have = sum(1 for p in progs if p.get("discipline_broad"))
    print(f"with discipline_broad: {have} / {len(progs)}")
    src = Counter("CAH (Discover Uni)" if str(p.get("id","")).startswith("duk_")
                  else "keyword rule" if p.get("discipline_source")
                  else "none"
                  for p in progs)
    print(f"by origin: {dict(src)}")

    if not args.write:
        print("\nPreview only. Re-run with --write to save.")
        return

    PROGRAMS.write_text(json.dumps(progs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwritten → {PROGRAMS}")
    print("discipline_source records how each was derived. Nothing is marked "
          "Verified: this is our classification, not a university's statement.")


if __name__ == "__main__":
    main()
