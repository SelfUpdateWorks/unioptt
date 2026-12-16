"""
tag_vocational_tracks.py — mark degrees that train for a closed profession.

    python scripts/tag_vocational_tracks.py            # preview
    python scripts/tag_vocational_tracks.py --write

WHY
Some degrees are not a route into a field; they are a route into one specific
profession, bound to one country or one church, and an international student
generally cannot enter it. Two kinds are in our catalogue:

  confessional    Evangelische / Katholische Theologie, Applied Theology at a
                  Bible college. These end in a church examination and a
                  ministry, and normally require membership of that church.
  state_teaching  German Lehramt. Ends in the Staatsexamen and a civil-service
                  teaching post, which usually requires EU citizenship for
                  Verbeamtung.

WHY THEY ARE TREATED DIFFERENTLY
The line is where the barrier sits.

  An **entry** barrier behaves like a language requirement: the student cannot
  begin. Confessional programmes ask for something we do not and will not know,
  so they are excluded from the default ranked lists for everyone.

  An **exit** barrier does not stop anyone studying. A DSD II student can read
  Lehramt; what is closed is the civil-service post at the end. So these stay
  in the lists, labelled, and the student decides.

WHAT THIS IS NOT
It is not a judgement about religion, and it is not matched to anyone's faith.
We do not ask a student's religion and we will not: under GDPR Article 9
religious belief is special-category data, and collecting it from minors to
personalise a list of universities would be a disproportionate thing to do.
Nor can it be inferred — a Muslim student may come from an Italian lycée, a
Christian student from Istanbul. The exclusion therefore applies uniformly,
to every student, because of what the programme requires on entry.

Academic study of religion is explicitly NOT in scope. Religious Studies,
Islamic Studies, Arabic Studies and Oriental Studies are humanities subjects
with no confessional entry condition, and a student may well want them. The
keyword lists below keep that line deliberately.

Nothing is deleted. Every record stays in the catalogue, stays searchable, and
carries the reason it is not in a default list.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app/data"
PROGRAMS = DATA / "programs.json"

# Confessional training. Deliberately narrow: the words below name a church or
# a ministry, not the study of religion as a subject.
CONFESSIONAL = re.compile(
    r"\b(protestant|catholic|evangelisch\w*|katholisch\w*|theolog\w*|divinity|"
    r"ministry|pastoral|seminary|religionsp[aä]dagog\w*|religious education)\b",
    re.I,
)

# The academic study of religion, which is a humanities subject and stays.
# Checked first, so "Religious Studies" is never caught by "religious" above.
ACADEMIC_RELIGION = re.compile(
    r"\b(religious studies|study of religions?|religionswissenschaft\w*|"
    r"islamic studies|islamwissenschaft\w*|comparative religion|arabic studies|"
    r"oriental\w*|jewish studies|judaistik)\b",
    re.I,
)

STATE_TEACHING = re.compile(r"\b(teaching degree|lehramt)\b", re.I)


def classify(rec: dict) -> tuple[str | None, str]:
    text = f"{rec.get('program', '')} {rec.get('program_type', '')}"
    if ACADEMIC_RELIGION.search(text):
        return None, "academic study of religion — stays in the lists"
    if CONFESSIONAL.search(text):
        return "confessional", "trains for a ministry; entry normally requires church membership"
    if STATE_TEACHING.search(text):
        return "state_teaching", "Staatsexamen route to a German civil-service teaching post"
    return None, ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    progs = json.loads(PROGRAMS.read_text(encoding="utf-8"))
    tagged: Counter = Counter()
    kept_academic = []

    for rec in progs:
        track, reason = classify(rec)
        rec.pop("vocational_track", None)
        rec.pop("vocational_track_reason", None)
        if track:
            rec["vocational_track"] = track
            rec["vocational_track_reason"] = reason
            tagged[track] += 1
        elif reason:
            kept_academic.append(rec)

    print(f"catalogue {len(progs)}\n")
    for track, n in tagged.most_common():
        print(f"  {track:16} {n}")
        for rec in progs:
            if rec.get("vocational_track") == track:
                print(f"       {rec['program'][:52]:54}{rec['university'][:30]}")
    print(f"\n  untouched, academic study of religion: {len(kept_academic)}")
    for rec in kept_academic:
        print(f"       {rec['program'][:52]:54}{rec['university'][:30]}")

    print("\nconfessional → excluded from the default ranked lists, for every "
          "student, with the reason shown.\nstate_teaching → stays in the "
          "lists, labelled.")

    if not args.write:
        print("\nPreview only. Re-run with --write to save.")
        return
    PROGRAMS.write_text(json.dumps(progs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwritten → {PROGRAMS}")


if __name__ == "__main__":
    main()
