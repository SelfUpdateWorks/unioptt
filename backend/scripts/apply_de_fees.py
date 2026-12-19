"""
apply_de_fees.py — correct German records that show no fee where a non-EU fee applies,
and records whose fee was misread by the DAAD harvest.

    python scripts/apply_de_fees.py            # preview
    python scripts/apply_de_fees.py --write    # save

Run after build_catalogue.py, which writes 0.0 for every German public
programme ("no fee stated" nearly always means free). Three exceptions are
known and sourced; the opposite error, a fee 100x too high, is also repaired.

1. BADEN-WÜRTTEMBERG — state law (Landeshochschulgebührengesetz, since WS
   2017/18): non-EU/EEA students pay EUR 1,500 per semester at every public
   university. Exempt: EU/EEA citizens, holders of a German Abitur
   (Bildungsinländer), refugees on application; a university may exempt up to
   5% of fee payers. Source: Heidelberg University's fee page.
2. TUM — since WS 2024/25 new non-EU students pay EUR 2,000 or 3,000 per
   semester for a bachelor (rising to 2,300 / 3,400 from WS 2027/28). The
   programme-level split is not on the central page, so the upper bound
   (3,000) is scored, as apply_uk_fees.py does. TUM's FAQ has separate rules
   for Turkish nationals that we could not read; the note tells the student.
3. HOCHSCHULE MÜNCHEN (HM) — from WS 2026/27, new international students pay
   EUR 500 per semester for a bachelor.

Not changed: Saxony. A bill for EUR 1,500/semester (AfD, Drs. 8/4703) had its
committee hearing on 27 April 2026 and has not been passed. Other Bavarian
universities may charge under the 2023 Bavarian law, but none in this
catalogue is confirmed, so they stay at 0.

DAAD MISPARSE — build_catalogue.py read "440.00 EUR/semester" as 44,000 and a
monthly fee as annual (parse fixed in the same change). The records it
produced are reset here: public universities to the state rule (the figure was
a semester contribution, which no other German record counts), private or
continuing-education programmes to tuition_unknown, since the true fee cannot
be recovered from the inflated number.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app/data"
PROGRAMS = DATA / "programs.json"

EUR_USD = 1.08
VERIFIED_ON = "2026-12-19"

BW_SOURCE = "https://www.uni-heidelberg.de/studium/interesse/gebuehren/studiengebuehreninternational.html"
TUM_SOURCE = "https://www.tum.de/en/studies/fees/tuition"
HM_SOURCE = "https://hm.edu/studium_1/bewerbung/faq_gebuehren_non_eu_auslaender.en.html"

# Public institutions in Baden-Württemberg, as named in the catalogue.
BW_PUBLIC = (
    "Albstadt-Sigmaringen University",
    "Biberach University of Applied Sciences",
    "Esslingen University of Applied Sciences",
    "Furtwangen University",
    "Business Economics and Environment University, Nürtingen-Geislingen",
    "University of Applied Sciences Offenburg",
    "Heidelberg University",
    "Heilbronn University",
    "Karlsruhe Institute of Technology",
    "Karlsruhe University of Applied Sciences",
    "HTWG Konstanz",
    "University of Mannheim",
    "Reutlingen University",
    "University of Education, Schwäbisch Gmünd",
    "University of Stuttgart",
    "Ravensburg-Weingarten University",
)

# Private, or fee-charging continuing education: misparsed fee → unknown.
MISPARSED_UNKNOWN = (
    "Brand University of Applied Sciences",
    "University of Applied Management Studies",
    "DHGS University of Applied Sciences",
    "Tomorrow University of Applied Sciences",
    "Cologne University of Applied Sciences",      # Rheinische Fachhochschule Köln (private)
    "Alice Salomon University",                    # fee-based continuing master
)
MISPARSED_PUBLIC = (
    "University of Applied Sciences and Arts in Hannover",
    "Mittweida University of Applied Sciences",
)


def _set_fee(p: dict, eur_year: float, kind: str, source: str, note: str, year: str) -> None:
    p["base_tuition_international"] = float(round(eur_year * EUR_USD))
    p["base_tuition_domestic"] = 0.0
    p.pop("tuition_unknown", None)
    p["tuition_eur"] = eur_year
    p["tuition_kind"] = kind
    p["tuition_precision"] = "state_or_institution_rule"
    p["tuition_year"] = year
    p["tuition_source_url"] = source
    p["tuition_verified_on"] = VERIFIED_ON
    p["tuition_exemption_possible"] = True
    p["tuition_note"] = note


def apply(p: dict) -> str | None:
    if p.get("country") != "Germany":
        return None
    name = p.get("university") or ""
    fee = p.get("base_tuition_international") or 0.0

    continuing = "continuing education" in (p.get("program") or "").lower()
    if (any(name.startswith(n) for n in MISPARSED_UNKNOWN) or continuing) and fee:
        p["base_tuition_international"] = 0.0
        p["base_tuition_domestic"] = 0.0
        p["tuition_unknown"] = True
        for k in ("tuition_eur", "tuition_kind", "tuition_precision", "tuition_year",
                  "tuition_source_url", "tuition_verified_on"):
            p.pop(k, None)
        p["tuition_note"] = (
            "DAAD sayfasındaki ücret yanlış okunmuştu (100 kat fazla ya da aylık ücret "
            "yıllık sayılmış). Bu özel veya ücretli bir program; gerçek harcı programın "
            "kendi sayfasından doğrulayın."
        )
        return "misparsed fee → unknown (private / continuing education)"

    if any(name.startswith(n) for n in MISPARSED_PUBLIC) and fee:
        p["base_tuition_international"] = 0.0
        p["base_tuition_domestic"] = 0.0
        p["tuition_note"] = (
            "Devlet üniversitesi: harç yok. Daha önce görünen tutar, dönem katkı payının "
            "(Semesterbeitrag) yanlış okunmasından kaynaklanıyordu."
        )
        return "misparsed semester contribution → 0 (public)"

    if any(name.startswith(n) for n in BW_PUBLIC):
        _set_fee(
            p, 3000.0, "Baden-Württemberg non-EU tuition (EUR 1,500/semester)", BW_SOURCE,
            "Baden-Württemberg eyaleti yasası: AB/AEA dışı öğrenciler dönem başına 1.500 € "
            "(yılda 3.000 €) öğrenim ücreti öder. Alman lise diploması (Abitur) sahipleri "
            "ve AB vatandaşları muaftır; üniversite ücret ödeyenlerin en fazla %5'ini muaf "
            "tutabilir. Buna dönem katkı payı (Semesterbeitrag) dahil değildir.",
            "since WS 2017/18",
        )
        return "Baden-Württemberg EUR 3,000/year"

    if name.startswith("Technical University of Munich"):
        _set_fee(
            p, 6000.0, "TUM non-EU tuition (EUR 2,000–3,000/semester, upper bound)", TUM_SOURCE,
            "TUM, 2024 güzünden beri AB dışı yeni öğrencilerden lisans için dönem başına "
            "2.000 veya 3.000 € alıyor (2027 güzünden itibaren 2.300 / 3.400 €). Programa "
            "göre hangisinin geçerli olduğu doğrulanmadı; puanlamada üst tutar (yılda "
            "6.000 €) kullanıldı. TUM'un Türk vatandaşları için ayrı kuralları var; "
            "TUM'un ücret sayfasından kontrol edin. Burslu muafiyet mümkündür.",
            "2026/27",
        )
        return "TUM EUR 6,000/year (upper bound)"

    if name.startswith("Munich University of Applied Sciences"):
        _set_fee(
            p, 1000.0, "HM international tuition (EUR 500/semester, bachelor)", HM_SOURCE,
            "Hochschule München, 2026 güzünden itibaren yeni uluslararası öğrencilerden "
            "lisans için dönem başına 500 € (yılda 1.000 €) öğrenim ücreti alıyor. Buna "
            "dönem katkı payı dahil değildir.",
            "from WS 2026/27",
        )
        return "HM EUR 1,000/year"
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    progs = json.loads(PROGRAMS.read_text(encoding="utf-8"))
    done: Counter = Counter()
    for p in progs:
        r = apply(p)
        if r:
            done[r] += 1
    for r, n in done.most_common():
        print(f"   {n:>4}  {r}")
    if not args.write:
        print("\nPreview only. Re-run with --write to save.")
        return
    PROGRAMS.write_text(json.dumps(progs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwritten → {PROGRAMS}")


if __name__ == "__main__":
    main()
