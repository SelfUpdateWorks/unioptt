"""
apply_fr_fees.py — attach the regulated non-EU fee to French public university records.

    python scripts/apply_fr_fees.py            # preview
    python scripts/apply_fr_fees.py --write    # save

WHY THIS IS A SEPARATE STEP
Parcoursup publishes the course but not the price, so every record imported
by import_parcoursup.py carries `tuition_unknown: True` and matching.py holds
the cost terms at neutral. That costs each French record about 18 points
against the few hand-entered French programmes, which is why the same three or
four of them topped every French list.

For one group of records the price is not a guess: at a public university under
the higher education ministry, a non-EU student on a national diploma pays the
"droits d'inscription différenciés" fixed by the arrêté of 19 April 2019 and
re-indexed each year. For 2026/27 the ministry's own table gives:

    national diploma, licence cycle (Licence, BUT, DEUST, CMI, PASS):  2,902 EUR
    certificat de capacité d'orthoptiste:                              2,902 EUR
    certificat de capacité d'orthophoniste:                            3,950 EUR
    national rate (EU / exempt students), licence cycle:                178 EUR

WHAT IS LEFT UNKNOWN, AND WHY
Only records where the regulated rate is certain to apply get a fee:
  - private schools (Parcoursup "Privés…"): set their own fees;
  - grands établissements with their own fee policy (Dauphine, PSL,
    Polytechnique, Sciences Po, Cnam) and "formation valant grade de licence",
    which is an établissement diploma, not a national one;
  - engineering schools, IFSI and hospital schools, conservatoires,
    business schools: different fee regimes;
  - CPES run jointly with a lycée, apprenticeship (CFA) and continuing
    education (FCU) routes: apprentices and continuing-education students are
    outside the differentiated fees;
  - university health diplomas other than orthophonie / orthoptie, whose
    differentiated amount we have not confirmed row by row.

WHAT THE STUDENT SHOULD STILL BE TOLD
The fee is the regulated maximum, not the certain price. A university may
exempt a non-EU student down to the national rate, but décret n° 2026-385
(19 May 2026) caps such exemptions at 30% of its non-EU students for 2026/27
(25% in 2027/28, 20% from 2028). Several categories (refugees, long-term
residents, two years of French tax residence, …) are exempt by right. Scoring
the maximum follows the same rule as apply_uk_fees.py: an error should fall on
the side that does not strand anyone.

Records keep verification_status Inferred: a national rate is not a fact read
from the programme's own page.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app/data"
PROGRAMS = DATA / "programs.json"

EUR_USD = 1.08   # same rough rate as build_catalogue.py; the engine works in USD

FEE_YEAR = "2026/27"
VERIFIED_ON = "2026-12-19"
SOURCE_URL = (
    "https://www.enseignementsup-recherche.gouv.fr/sites/default/files/2026-06/"
    "montant-des-droits-de-scolarit-au-titre-de-l-ann-e-universitaire-2026-2027---"
    "tablissements-publics-relevant-du-ministre-charg-de-l-enseignement-superi-40672.pdf"
)
FAQ_URL = (
    "https://www.enseignementsup-recherche.gouv.fr/fr/"
    "faq-droits-d-inscription-differencies-pour-les-etudiants-extra-communautaires-101557"
)

LICENCE_NON_EU, LICENCE_NATIONAL = 2902.0, 178.0
MASTER_NON_EU, MASTER_NATIONAL = 3950.0, 255.0

# Parcoursup "formation_type" tokens that are national diplomas of the licence cycle.
LICENCE_CYCLE = {
    "Licence",
    "Licence sélective",
    "BUT",
    "DEUST",
    "C.M.I - Cursus Master en Ingénierie",
}

# Institution-name fragments (matched case-insensitively): if present, the
# regulated rate is not certain.
NOT_REGULATED = {
    "Dauphine": "grand établissement with its own fee policy",
    "Paris Sciences Lettres": "grand établissement with its own fee policy",
    "Ecole polytechnique": "grand établissement with its own fee policy",
    "Sciences Po": "own fee policy",
    "cnam": "Cnam sets its own fees",
    "conservatoire national des arts": "Cnam sets its own fees",
    "Lycée": "programme run jointly with a lycée",
    "cfa": "apprenticeship route, outside the differentiated fees",
    "fcu": "continuing education, outside the differentiated fees",
}

# Matched case-insensitively.
UNIVERSITY_MARKERS = (
    "universit", "i.u.t", "iut", "inspe", "inspé", "institut national supérieur du professorat",
    "ufr", "faculté", "inalco", "champollion", "insset", "urca", "institut d'études politiques",
)


def regulated_fee(p: dict) -> tuple[tuple[float, float] | None, str]:
    """Return ((non_eu_eur, national_eur), reason) or (None, why_not)."""
    if p.get("country") != "France" or not p.get("tuition_unknown"):
        return None, "not an unpriced French record"
    if p.get("institution_sector") != "Publics":
        return None, "private institution"

    name = (p.get("university") or "").lower()
    for frag, why in NOT_REGULATED.items():
        if frag.lower() in name:
            return None, why
    if "grade de licence" in (p.get("program_type") or ""):
        return None, "établissement diploma, not a national one"
    if not any(m in name for m in UNIVERSITY_MARKERS):
        return None, "not a university (engineering, hospital or business school): own fee regime"

    ptype = p.get("program_type") or ""
    if "Orthophoniste" in ptype:
        return (MASTER_NON_EU, MASTER_NATIONAL), "certificat d'orthophoniste"
    if "Orthoptiste" in ptype:
        return (LICENCE_NON_EU, LICENCE_NATIONAL), "certificat d'orthoptiste"

    tokens = {t.strip() for t in (p.get("formation_type") or "").split(",")}
    if tokens & LICENCE_CYCLE:
        return (LICENCE_NON_EU, LICENCE_NATIONAL), "national diploma, licence cycle"
    return None, "other diploma (health, engineering, …): fee regime not confirmed"


def note_for(p: dict, non_eu: float, national: float) -> str:
    note = (
        f"Fransa devlet üniversitesi, ulusal diploma: AB dışı öğrenciler için yasal "
        f"harç (droits différenciés) {FEE_YEAR} yılı için {non_eu:,.0f} € "
        f"(AB vatandaşları ve muaf öğrenciler {national:,.0f} €). Kaynak: Yükseköğretim "
        f"Bakanlığı tarifesi (19 Nisan 2019 kararnamesi). Üniversite muafiyet verebilir, "
        f"ancak 19 Mayıs 2026 tarihli 2026-385 sayılı kararname bunu AB dışı öğrencilerin "
        f"%30'u ile sınırladı; Fransız bakaloryası tek başına muafiyet sağlamaz. "
        f"Puanlamada üst tutar kullanıldı."
    )
    if p.get("apprenticeship_available"):
        note += " Çıraklık (alternance) yolundan kayıt olanlar bu harcı ödemez."
    return note


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=float, default=EUR_USD,
                    help=f"EUR to USD rate for the stored figure (default {EUR_USD})")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    progs = json.loads(PROGRAMS.read_text(encoding="utf-8"))
    touched: Counter = Counter()
    skipped: Counter = Counter()

    for p in progs:
        fee, reason = regulated_fee(p)
        if fee is None:
            if p.get("country") == "France" and p.get("tuition_unknown"):
                skipped[reason] += 1
            continue
        non_eu, national = fee
        p["base_tuition_international"] = float(round(non_eu * args.rate))
        p["base_tuition_domestic"] = float(round(national * args.rate))
        p.pop("tuition_unknown", None)
        p["tuition_eur"] = non_eu
        p["tuition_eur_national"] = national
        p["tuition_kind"] = "droits d'inscription différenciés (non-EU, regulated)"
        p["tuition_precision"] = "national_regulated_rate"
        p["tuition_year"] = FEE_YEAR
        p["tuition_source"] = (
            "Ministère de l'Enseignement supérieur, montant des droits de scolarité "
            "2026-2027 (arrêté du 19 avril 2019, art. 8); exemption cap per décret "
            "n° 2026-385 (FAQ: " + FAQ_URL + ")"
        )
        p["tuition_source_url"] = SOURCE_URL
        p["tuition_verified_on"] = VERIFIED_ON
        p["tuition_exemption_possible"] = True
        p["tuition_note"] = note_for(p, non_eu, national)
        touched[reason] += 1

    print(f"fee attached : {sum(touched.values())}")
    for r, n in touched.most_common():
        print(f"   {n:>4}  {r}")
    print(f"still unknown: {sum(skipped.values())}")
    for r, n in skipped.most_common():
        print(f"   {n:>4}  {r}")

    if not args.write:
        print("\nPreview only. Re-run with --write to save.")
        return
    PROGRAMS.write_text(json.dumps(progs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwritten → {PROGRAMS}")


if __name__ == "__main__":
    main()
