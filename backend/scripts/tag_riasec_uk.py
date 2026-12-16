"""
tag_riasec_uk.py — derive a RIASEC code for the UK records, the same way the
German ones got theirs.

    python scripts/tag_riasec_uk.py            # preview, writes nothing
    python scripts/tag_riasec_uk.py --write

WHY
`primary_riasec` is on 393 of 994 records — the German harvest and the seed
set — and on **none** of the 600 UK programmes imported from Discover Uni.
The interest term is 9.8% of the final score, so for 60% of the catalogue it
had nothing to compare the student's RIASEC profile against.

This is the same gap `discipline_broad` had yesterday, in a field nobody
checked. It was introduced by the UK import itself: the records arrived with
CAH subject codes and outcome data, and without the one field the interest
term reads.

HOW — deliberately the same method, not a better one
`build_catalogue.py` derives RIASEC for the German records by scoring the
subject text against `riasec_keywords.json` and recording the hit count in
`riasec_source`. This script calls the identical keyword table over the UK
programme title and CAH-derived discipline, and writes the same provenance
string.

Using a second, cleverer method here would be worse even if it were more
accurate: the engine compares programmes to each other, so two halves of the
catalogue scored by two different methods is the two-standards problem again.
Consistency between records matters more than sophistication within one.

WHAT THIS IS NOT
The keyword weights are a judgement about which subjects express which
interests. `riasec_keywords.json` says so itself: *"not measured, not
validated against any sample of students"*. Every code written here is
Inferred and the record says how many keywords fired, so a code resting on
one weak match is distinguishable from one resting on six.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app/data"
PROGRAMS = DATA / "programs.json"
KEYWORDS = DATA / "riasec_keywords.json"

RIASEC_ORDER = ["R", "I", "A", "S", "E", "C"]

# A discipline alone is a coarse signal, so it is only consulted when the title
# produced nothing. These follow the same reading as the keyword table.
DISCIPLINE_FALLBACK = {
    "Engineering & Technology":        "RIC",
    "Computer Science & IT":           "IRC",
    "Natural Sciences & Mathematics":  "IRC",
    "Life Sciences & Medicine":        "ISR",
    "Agriculture & Environment":       "RIS",
    "Business & Economics":            "ECS",
    "Law":                             "ESC",
    "Social Sciences":                 "SEI",
    "Humanities":                      "AIS",
    "Arts & Design":                   "AIR",
    "Education":                       "SAE",
    "Architecture & Planning":         "AIR",
}


def riasec_for(text: str, table: dict) -> tuple[str, int]:
    """Identical to build_catalogue.riasec_for — same table, same tie-break.

    Returns the three-letter code and how many keywords fired. The hit count
    is the honest part: one weak match is a far weaker claim than six.
    """
    low = text.lower()
    score: Counter = Counter()
    hits = 0
    for kw, weights in table.items():
        if kw in low:
            hits += 1
            for letter, w in weights.items():
                score[letter] += w
    if not score:
        return "", 0
    ranked = sorted(RIASEC_ORDER, key=lambda c: (-score[c], RIASEC_ORDER.index(c)))
    return "".join(ranked[:3]), hits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    table = json.loads(KEYWORDS.read_text(encoding="utf-8"))["keywords"]
    progs = json.loads(PROGRAMS.read_text(encoding="utf-8"))

    targets = [p for p in progs if not p.get("primary_riasec")]
    print(f"catalogue {len(progs)} · without primary_riasec {len(targets)}\n")

    from_title, from_discipline, unplaced = 0, 0, []
    hit_dist: Counter = Counter()
    code_dist: Counter = Counter()

    for p in targets:
        # Score the title *plus* the discipline label. A UK record carries a
        # short course title where a German one carries a full subject
        # description, so on the title alone 61% of UK codes rested on a
        # single keyword against a German median of six. Adding the discipline
        # is not padding: it is the same subject information the German
        # records already had in their `area_of_study` text, recovered from
        # the CAH classification.
        title = " ".join(filter(None, [
            str(p.get("program") or ""),
            str(p.get("discipline_narrow") or ""),
            str(p.get("discipline_broad") or ""),
            str(p.get("program_type") or ""),
        ]))
        code, hits = riasec_for(title, table)
        if code:
            p["primary_riasec"] = code
            p["riasec_source"] = f"mapped_from_subject ({hits} keyword hits)"
            from_title += 1
            hit_dist[min(hits, 6)] += 1
            code_dist[code] += 1
            continue

        disc = p.get("discipline_broad")
        fallback = DISCIPLINE_FALLBACK.get(disc or "")
        if fallback:
            p["primary_riasec"] = fallback
            p["riasec_source"] = f"mapped_from_discipline ({disc}) — no title keyword matched"
            from_discipline += 1
            code_dist[fallback] += 1
        else:
            unplaced.append(p)

    print(f"from the programme title  : {from_title}")
    print(f"from discipline, as a fallback: {from_discipline}")
    print(f"could not place           : {len(unplaced)}")

    if hit_dist:
        print("\nkeyword hits behind each title-derived code "
              "(1 hit = a weak claim, and the record says so):")
        for h in sorted(hit_dist):
            label = f"{h}+" if h == 6 else str(h)
            print(f"   {label} hit(s): {hit_dist[h]}")

    print("\nmost common codes assigned:")
    for c, n in code_dist.most_common(8):
        print(f"   {c}  {n}")

    if unplaced:
        print("\nno code and no discipline fallback:")
        for p in unplaced[:10]:
            print(f"   {str(p.get('program'))[:60]}")

    done = sum(1 for p in progs if p.get("primary_riasec"))
    print(f"\n── catalogue after this pass: {done} / {len(progs)} have primary_riasec")

    if not args.write:
        print("\nPreview only. Re-run with --write to save.")
        return
    PROGRAMS.write_text(json.dumps(progs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwritten → {PROGRAMS}")
    print("Every code is Inferred; riasec_source records the method and the "
          "strength of the match.")


if __name__ == "__main__":
    main()
