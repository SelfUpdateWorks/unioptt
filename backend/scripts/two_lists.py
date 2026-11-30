"""
Two-list test — do the "academic" and "fit" lists actually differ?

THE QUESTION
We want a report with two sections: 10 programmes that fit the student
academically and financially, and 5 that fit who they are. That is only worth
building if the two lists genuinely diverge. If the fit list is just the
academic list again, the feature adds a heading and nothing else.

THE METHOD — neutralisation
The engine produces one blended score, so we cannot simply read an "academic
part" out of it. Instead we run the SAME student through the engine twice:

  run A — assessments neutralised: every psychometric score set to 50 and the
          *_completed flags set to False. The engine already treats this as
          "no assessment taken" and falls back to neutral, so run A is the
          ranking the student would get on academics, money and visa alone.

  run B — the real profile, assessments included.

Nothing is faked: run A is exactly what the product shows a student who has
not done the batteries yet.

  Academic Top 10  = the top 10 of run A
  Fit Top 5        = the programmes that CLIMB the most from run A to run B,
                     excluding anything already in the academic ten

A programme climbs only because the assessment moved it, since that is the
only thing that changed. The overlap between the two lists is the result we
are after: high overlap means the feature is not worth building, low overlap
means the assessment is surfacing options the academic ranking buries.

    cd backend && python scripts/two_lists.py
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.schemas.student import StudentVectorInput        # noqa: E402
from app.services.matching import run_matching            # noqa: E402
from scripts.personas import PERSONAS, build_vector       # noqa: E402

ACADEMIC_N = 10
FIT_N = 5

# The fields the batteries write. Neutralising these is what separates run A
# from run B.
PSYCHOMETRIC_FIELDS = [
    "realistic", "investigative", "artistic", "social", "enterprising", "conventional",
    "openness", "conscientiousness", "extraversion", "agreeableness", "emotional_stability",
    "cultural_empathy", "social_initiative", "open_mindedness", "emotional_stability_mpq",
    "flexibility", "transition_safety",
]


def neutralise(vec: StudentVectorInput) -> StudentVectorInput:
    """Return the same student as if they had not taken any battery."""
    patch = {f: 50.0 for f in PSYCHOMETRIC_FIELDS}
    patch.update(riasec_completed=False, offpp_completed=False, mpq_completed=False)
    return vec.model_copy(update=patch)


def key(r) -> str:
    return f"{r.university_name} — {r.program_name}"


def riasec_order(p: dict) -> str:
    """The six RIASEC letters, highest first — the only part of RIASEC the
    engine currently reads. Two students with the same order are, as far as
    interest matching is concerned, the same student."""
    if not p["riasec"]:
        return "—"
    return "".join(k[0].upper() for k, _ in
                   sorted(p["riasec"].items(), key=lambda kv: kv[1], reverse=True))


async def analyse(persona: dict) -> dict:
    real = build_vector(persona)
    blank = neutralise(real)

    run_b = await run_matching(real)      # with assessment
    run_a = await run_matching(blank)     # without

    rank_a = {key(r): i for i, r in enumerate(run_a.results, 1)}
    rank_b = {key(r): i for i, r in enumerate(run_b.results, 1)}
    score_a = {key(r): r.match_score for r in run_a.results}
    score_b = {key(r): r.match_score for r in run_b.results}

    academic = [key(r) for r in run_a.results[:ACADEMIC_N]]

    # How far each programme climbed once the assessment was included.
    # Positive = the assessment pushed it up the list.
    climb = {k: rank_a[k] - rank_b[k] for k in rank_a if k in rank_b}

    fit = [k for k, _ in sorted(climb.items(), key=lambda kv: kv[1], reverse=True)
           if k not in academic][:FIT_N]

    # How much of run B's own top 10 is shared with run A's — i.e. how much the
    # assessment reshuffles the list the student actually sees today.
    top10_b = [key(r) for r in run_b.results[:ACADEMIC_N]]
    overlap = len(set(academic) & set(top10_b))

    # DENSITY — the real question behind a big rank jump.
    # If the scores between rank 10 and rank 60 span almost nothing, then a
    # half-point score change reshuffles dozens of places and the climb is
    # score compression, not a signal. Measured on run A, where no assessment
    # is involved at all.
    ordered = [score_a[k] for k in sorted(score_a, key=lambda x: rank_a[x])]
    lo, hi = min(ACADEMIC_N, len(ordered)) - 1, min(60, len(ordered)) - 1
    band = ordered[lo] - ordered[hi] if hi > lo else 0.0

    return {"academic": academic, "fit": fit, "climb": climb,
            "overlap": overlap, "rank_a": rank_a, "rank_b": rank_b,
            "score_a": score_a, "score_b": score_b,
            "band": band, "n": len(ordered)}


async def main() -> None:
    overlaps: list[int] = []
    bands: list[float] = []
    biggest: list[float] = []   # largest score gain per persona

    for p in PERSONAS:
        if not p["riasec"]:                       # P6 has no assessment to remove
            print(f"\n{p['id']} · {p['name']}\n   (atlandı — envanteri yok, iki çalıştırma aynı)")
            continue

        res = await analyse(p)
        overlaps.append(res["overlap"])
        bands.append(res["band"])
        if res["fit"]:
            biggest.append(max(res["score_b"][k] - res["score_a"][k] for k in res["fit"]))

        print("\n" + "═" * 78)
        print(f"{p['id']} · {p['name']}")
        print(f"RIASEC sırası: {riasec_order(p)}   ·   {res['n']} uygun program")
        print(f"Puan bandı (10. sıra − 60. sıra, envantersiz): {res['band']:.1f} puan")
        print("═" * 78)

        print(f"\nAKADEMİK İLK 10  (envanter olmadan)")
        for i, k in enumerate(res["academic"], 1):
            print(f"  {i:2}. {k[:66]}")

        print(f"\nUYUM İLK 5  (envanterle en çok tırmananlar)")
        if not res["fit"]:
            print("   — hiçbiri akademik listenin dışından tırmanmadı")
        print(f"   {'program':52} {'sıra':>10}  {'puan':>14}  {'Δpuan':>6}")
        for k in res["fit"]:
            a, b, c = res["rank_a"][k], res["rank_b"][k], res["climb"][k]
            sa, sb = res["score_a"][k], res["score_b"][k]
            print(f"   {k[:50]:52} {a:>3}→{b:<3}(+{c:<2}) "
                  f"{sa:>6.1f}→{sb:<6.1f} {sb - sa:>+6.1f}")

        print(f"\n  Üst 10 örtüşmesi: {res['overlap']}/10")

    if overlaps:
        avg = sum(overlaps) / len(overlaps)
        print("\n" + "═" * 78)
        print(f"ORTALAMA ÖRTÜŞME: {avg:.1f}/10")
        if bands:
            print(f"ORTALAMA PUAN BANDI (10.–60. sıra): {sum(bands) / len(bands):.1f} puan")
        if biggest:
            print(f"EN BÜYÜK PUAN KAZANCI (ortalama):  {sum(biggest) / len(biggest):+.1f} puan")
            print()
            print("Bu iki sayıyı birlikte okumak lazım: puan bandı dar ve kazanç")
            print("küçükse, büyük sıra atlamaları gerçek bir tercih değil,")
            print("sıkışmış puanların yeniden dizilmesidir.")
        print()
        if avg >= 9:
            print("SONUÇ: Envanter sıralamayı neredeyse hiç değiştirmiyor.")
            print("İki ayrı liste göstermek şu hâliyle anlamsız — önce envanterin")
            print("etkisini artırmak ya da uyum listesini başka bir mantıkla kurmak gerek.")
        elif avg >= 7:
            print("SONUÇ: Envanter sıralamayı az ama gerçek biçimde değiştiriyor.")
            print("İki liste savunulabilir; uyum listesi birkaç gerçek alternatif getiriyor.")
        else:
            print("SONUÇ: Listeler belirgin biçimde ayrışıyor.")
            print("İki bölümlü rapor net bir değer katıyor.")


if __name__ == "__main__":
    asyncio.run(main())
