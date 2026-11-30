"""
Test personas — end-to-end data-flow check for the matching engine.

Each persona is built to trigger a *different* branch of the engine, not merely
to look like a different person. Between them they exercise: curriculum routing
gates, the EU-citizenship tuition backdoor, the diploma-to-GPA conversion, the
language hard gate, the ESSENTIAL-scholarship penalty, prior-application
exclusion, excluded-country filtering, the elite-school UK boost, standardised
test boosts, and full graceful degradation with no assessment at all.

Run offline — creates no accounts, sends no email:

    cd backend && python scripts/personas.py

Also writes scripts/payloads.json so the same personas can be typed into the UI
by hand or posted to the API.
"""
from __future__ import annotations

import json
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.schemas.student import StudentVectorInput          # noqa: E402
from app.services.matching import run_matching              # noqa: E402

# ─── Assessment response generation ──────────────────────────────────────────
# Item keying mirrors app/data/*.json. A target level (0-100) becomes a Likert
# answer per item, inverted for reverse-keyed items, so the battery scores back
# out to roughly the level requested.

RIASEC_ITEMS = {s: [f"{s}{i}" for i in range(1, 6)] for s in "RIASEC"}

OFFPP_SCALES = {
    "Warmth":             [("A1", "+"), ("A2", "-"), ("A3", "+"), ("A4", "-"), ("A5", "+")],
    "Reasoning":          [("B1", "+"), ("B2", "+"), ("B3", "-")],
    "EmotionalStability": [("C1", "+"), ("C2", "-"), ("C3", "+"), ("C4", "-")],
    "Dominance":          [("E1", "+"), ("E2", "-"), ("E3", "+")],
    "Liveliness":         [("F1", "+"), ("F2", "-"), ("F3", "+")],
    "RuleConsciousness":  [("G1", "+"), ("G2", "-"), ("G3", "+"), ("G4", "+"), ("G5", "+")],
    "SocialBoldness":     [("H1", "+"), ("H2", "-"), ("H3", "+"), ("H4", "+"), ("H5", "+")],
    "Sensitivity":        [("I1", "+"), ("I2", "-")],
    "Vigilance":          [("L1", "+"), ("L2", "-")],
    "Abstractedness":     [("M1", "+"), ("M2", "-")],
    "Privateness":        [("N1", "+"), ("N2", "-")],
    "Apprehension":       [("O1", "+"), ("O2", "-")],
    "OpennessToChange":   [("Q1", "+"), ("Q1b", "+"), ("Q1c", "+"), ("Q1d", "+"), ("Q1e", "+")],
    "SelfReliance":       [("Q2", "+")],
    "Perfectionism":      [("Q3", "+")],
    "Tension":            [("Q4", "+")],
}

MPQ_SCALES = {
    s: [(f"{s}{i}", "-" if i in (3, 6, 8) else "+") for i in range(1, 9)]
    for s in ("CE", "SI", "OM", "ES", "FL")
}


def _likert(level: float, keyed: str) -> int:
    raw = 1 + (level / 100.0) * 4
    return max(1, min(5, round(6 - raw if keyed == "-" else raw)))


def riasec_answers(lv: dict[str, float]) -> dict[str, int]:
    return {i: _likert(lv.get(s, 50), "+") for s, items in RIASEC_ITEMS.items() for i in items}


def offpp_answers(lv: dict[str, float]) -> dict[str, int]:
    return {i: _likert(lv.get(s, 50), k) for s, items in OFFPP_SCALES.items() for i, k in items}


def mpq_answers(lv: dict[str, float]) -> dict[str, int]:
    return {i: _likert(lv.get(s, 50), k) for s, items in MPQ_SCALES.items() for i, k in items}


# ─── Personas ────────────────────────────────────────────────────────────────
# "tests" records which engine branch each persona is meant to exercise, so a
# surprising result can be read against an explicit expectation.

PERSONAS: list[dict] = [
    {
        "id": "P1",
        "name": "Zeynep — Anadolu Lisesi, STEM, Almanca yok, dar bütçe",
        "tests": [
            "ANADOLU_LISESI → Almanya Studienkolleg remediation",
            "Almanca yok → DE dilli programlar hard gate ile elenmeli",
            "scholarship ESSENTIAL → bursu olmayan programlarda -35 finansal ceza",
            "RIASEC I baskın → fen/mühendislik programları öne çıkmalı",
        ],
        "profile": dict(
            student_id="persona-P1", city_of_residence="İzmir", birth_year=2008,
            primary_citizenship="TR", curriculum_type="ANADOLU_LISESI",
            gpa_unweighted=3.4, max_annual_budget_usd=15000,
            scholarship_need_level="ESSENTIAL",
            languages=[{"language_code": "EN", "cefr_level": "C1"}],
            subject_grades={"Mathematics": 92, "Physics": 88, "Chemistry": 84},
            motivations={"career_goals": ["research", "engineer"], "values": ["impact"]},
            future_vision={"research": True, "global_career": True},
            lifestyle={"urban": True},
            academic_rigor_tolerance="HIGH",
        ),
        "riasec": {"R": 70, "I": 90, "A": 35, "S": 30, "E": 45, "C": 55},
        "offpp":  {"OpennessToChange": 75, "RuleConsciousness": 80,
                   "EmotionalStability": 65, "SocialBoldness": 45, "Warmth": 55},
        "mpq":    None,   # MPQ-40 emekliye ayrildi (bkz. docs/psychometric-findings-log.md, F9b)
    },
    {
        "id": "P2",
        "name": "Can — Meslek Lisesi, YKS var, Kanada ilgisi",
        "tests": [
            "MESLEK_LISESI + YKS var → Almanya izinli ama anabin uyarısı çıkmalı",
            "MESLEK_LISESI → Kanada araştırma üniversiteleri bloklanmalı",
            "GPA 2.9 → kabul merdiveninde düşük basamak",
        ],
        "profile": dict(
            student_id="persona-P2", city_of_residence="Bursa", birth_year=2007,
            primary_citizenship="TR", curriculum_type="MESLEK_LISESI",
            gpa_unweighted=2.9, yks_numerical_score=420.0,
            max_annual_budget_usd=22000, scholarship_need_level="PREFERRED",
            languages=[{"language_code": "EN", "cefr_level": "B2"}],
            motivations={"career_goals": ["technology"], "values": ["autonomy"]},
            academic_rigor_tolerance="MEDIUM",
        ),
        "riasec": {"R": 85, "I": 60, "A": 30, "S": 35, "E": 50, "C": 60},
        "offpp":  {"OpennessToChange": 55, "RuleConsciousness": 60,
                   "EmotionalStability": 55, "SocialBoldness": 50, "Warmth": 60},
        "mpq":    None,   # MPQ-40 emekliye ayrildi (bkz. docs/psychometric-findings-log.md, F9b)
    },
    {
        "id": "P3",
        "name": "Elif D. — Abitur, çifte vatandaş (DE), GPA girilmemiş",
        "tests": [
            "ABITUR_GERMAN → H+ doğrudan giriş, Studienkolleg yok",
            "gpa_unweighted=0 + diploma_score → _abitur_gpa_equivalent devreye girmeli",
            "dual_citizenship DE → Almanya/Avusturya'da yurt içi harç (neredeyse sıfır)",
            "DE C2 → Almanca programlar açık",
        ],
        "profile": dict(
            student_id="persona-P3", city_of_residence="İstanbul", birth_year=2008,
            primary_citizenship="TR", dual_citizenship="DE",
            curriculum_type="ABITUR_GERMAN",
            gpa_unweighted=0.0, diploma_score=1.8,
            max_annual_budget_usd=18000, scholarship_need_level="NOT_NECESSARY",
            languages=[{"language_code": "DE", "cefr_level": "C2"},
                       {"language_code": "EN", "cefr_level": "C1"}],
            subject_grades={"Mathematics": 90, "Economics": 86},
            motivations={"career_goals": ["business", "management"]},
            future_vision={"entrepreneurship": True},
            academic_rigor_tolerance="HIGH",
        ),
        "riasec": {"R": 35, "I": 60, "A": 45, "S": 55, "E": 85, "C": 70},
        "offpp":  {"OpennessToChange": 70, "RuleConsciousness": 75,
                   "EmotionalStability": 70, "SocialBoldness": 80, "Warmth": 65},
        "mpq":    None,   # MPQ-40 emekliye ayrildi (bkz. docs/psychometric-findings-log.md, F9b)
    },
    {
        "id": "P4",
        "name": "Mert — Robert College, AP, SAT 1520, yüksek bütçe",
        "tests": [
            "high_school_tier ELITE → UK programlarında +10 kabul puanı",
            "SAT 1520 → +10 standart sınav bonusu",
            "yüksek bütçe → finansal uyum tam puan, maliyet uyarısı çıkmamalı",
            "RIASEC E baskın → işletme/girişimcilik programları",
        ],
        "profile": dict(
            student_id="persona-P4", city_of_residence="İstanbul", birth_year=2008,
            primary_citizenship="TR", curriculum_type="AP_AMERICAN",
            high_school_name="Robert College", high_school_tier="ELITE",
            gpa_unweighted=3.9, max_annual_budget_usd=70000,
            scholarship_need_level="NOT_NECESSARY",
            languages=[{"language_code": "EN", "cefr_level": "C2"}],
            standardized_tests={"SAT": 1520, "AP_5s": 4},
            subject_grades={"Mathematics": 96, "Economics": 93, "History": 88},
            motivations={"career_goals": ["finance", "consulting"], "values": ["leadership"]},
            future_vision={"corporate_leadership": True, "global_career": True},
            lifestyle={"urban": True, "prefers_small_city": False},
            academic_rigor_tolerance="HIGH",
        ),
        "riasec": {"R": 30, "I": 65, "A": 40, "S": 50, "E": 92, "C": 75},
        "offpp":  {"OpennessToChange": 72, "RuleConsciousness": 82,
                   "EmotionalStability": 75, "SocialBoldness": 88, "Warmth": 70},
        "mpq":    None,   # MPQ-40 emekliye ayrildi (bkz. docs/psychometric-findings-log.md, F9b)
    },
    {
        "id": "P5",
        "name": "Deniz — IB, sanat odaklı, bir ret geçmişi, ABD hariç",
        "tests": [
            "prior_applications REJECTED → o program hard gate ile elenmeli",
            "excluded_countries USA → tüm ABD programları elenmeli",
            "RIASEC A baskın → sanat/mimarlık programları",
            "IB 38 → standart sınav bonusu (+10)",
        ],
        "profile": dict(
            student_id="persona-P5", city_of_residence="Ankara", birth_year=2008,
            primary_citizenship="TR", curriculum_type="IB_DIPLOMA",
            gpa_unweighted=3.6, max_annual_budget_usd=30000,
            scholarship_need_level="PREFERRED",
            languages=[{"language_code": "EN", "cefr_level": "C1"},
                       {"language_code": "IT", "cefr_level": "B1"}],
            standardized_tests={"IB": 38},
            subject_grades={"Art": 94, "Literature": 90, "Mathematics": 78},
            prior_applications=[{"university_name": "Politecnico di Milano",
                                 "program_name": "", "status": "REJECTED"}],
            lifestyle={"excluded_countries": ["ABD"], "preferred_countries": ["İtalya"],
                       "urban": True, "warm_climate": True},
            motivations={"career_goals": ["design", "creative"], "values": ["expression"]},
            future_vision={"creative_industries": True},
            secondary_interests=["design", "architecture"],
            academic_rigor_tolerance="MEDIUM",
        ),
        "riasec": {"R": 40, "I": 50, "A": 92, "S": 60, "E": 45, "C": 30},
        "offpp":  {"OpennessToChange": 88, "RuleConsciousness": 50,
                   "EmotionalStability": 55, "SocialBoldness": 60, "Warmth": 72},
        "mpq":    None,   # MPQ-40 emekliye ayrildi (bkz. docs/psychometric-findings-log.md, F9b)
    },
    {
        "id": "P6",
        "name": "Ayşe — eksik profil, hiç envanter yok (graceful degradation)",
        "tests": [
            "Hiç envanter yok → tüm skorlar 50.0, *_completed = False",
            "S1 ilgi nötr 50 kalmalı, uydurma sinyal üretilmemeli",
            "confidence DÜŞÜK olmalı ve confidence_reasons dolu gelmeli",
            "Yine de sonuç dönmeli — boş profil çökertmemeli",
        ],
        "profile": dict(
            student_id="persona-P6", city_of_residence="Antalya", birth_year=2008,
            primary_citizenship="TR", curriculum_type="ANADOLU_LISESI",
            gpa_unweighted=0.0, max_annual_budget_usd=0.0,
            languages=[{"language_code": "EN", "cefr_level": "B2"}],
        ),
        "riasec": None,   # envanter yapılmamış
        "offpp":  None,
        "mpq":    None,
    },
]


# ─── Build + run ─────────────────────────────────────────────────────────────

def build_vector(p: dict) -> StudentVectorInput:
    """Assemble the match vector exactly as the API would after scoring."""
    data = dict(p["profile"])
    data.setdefault("has_blue_card", False)
    data.setdefault("talents", [])

    if p["riasec"]:
        lv = p["riasec"]
        data.update(realistic=lv["R"], investigative=lv["I"], artistic=lv["A"],
                    social=lv["S"], enterprising=lv["E"], conventional=lv["C"],
                    riasec_completed=True)
    if p["offpp"]:
        lv = p["offpp"]
        data.update(openness=lv["OpennessToChange"], conscientiousness=lv["RuleConsciousness"],
                    extraversion=lv["SocialBoldness"], agreeableness=lv["Warmth"],
                    emotional_stability=lv["EmotionalStability"], offpp_completed=True)
    if p["mpq"]:
        lv = p["mpq"]
        ts = round(0.3 * lv["ES"] + 0.25 * lv["FL"] + 0.2 * lv["OM"]
                   + 0.15 * lv["SI"] + 0.1 * lv["CE"], 2)
        data.update(cultural_empathy=lv["CE"], social_initiative=lv["SI"],
                    open_mindedness=lv["OM"], emotional_stability_mpq=lv["ES"],
                    flexibility=lv["FL"], transition_safety=ts, mpq_completed=True)

    return StudentVectorInput(**data)


def payload(p: dict) -> dict:
    """Full payload for manual UI entry or API posting."""
    out = {"persona": p["name"], "tests": p["tests"], "profile": p["profile"]}
    if p["riasec"]:
        out["assessment_riasec"] = riasec_answers(p["riasec"])
    if p["offpp"]:
        out["assessment_offpp"] = offpp_answers(p["offpp"])
    if p["mpq"]:
        out["assessment_mpq40"] = mpq_answers(p["mpq"])
    return out


async def main() -> None:
    payloads = {}

    for p in PERSONAS:
        print("=" * 78)
        print(f"{p['id']} · {p['name']}")
        print("=" * 78)
        print("Test ettiği kurallar:")
        for t in p["tests"]:
            print(f"   • {t}")

        vec = build_vector(p)
        res = await run_matching(vec)
        payloads[p["id"]] = payload(p)

        print(f"\nSONUÇ: {res.eligible_count} uygun / {res.total_programs_evaluated} "
              f"değerlendirildi · {res.ineligible_count} elendi")

        if not res.results:
            nm = res.no_matches_rationale
            print("   ⚠ Hiç sonuç yok.")
            if nm:
                for f in nm.primary_factors:
                    print(f"     - {f}")
            print()
            continue

        for r in res.results[:4]:
            print(f"\n   {r.match_score:5.1f}  {r.university_name} — {r.program_name}")
            print(f"          {r.country} · {r.language_of_instruction} · "
                  f"${r.total_annual_cost_usd:,.0f}/yıl · net ücret ${r.net_tuition_usd:,.0f}")
            print(f"          güven: {r.confidence:.2f} ({r.confidence_label}) · "
                  f"rota: {r.pathway_type}")
            print(f"          S1={r.stage_scores.get('S1')} S3={r.stage_scores.get('S3')} "
                  f"S4={r.stage_scores.get('S4')} S5={r.stage_scores.get('S5')}")
            if r.scholarships_awarded:
                print(f"          burs: {r.scholarships_awarded[0][:70]}")
            first = r.match_rationale.split(".")[0] if r.match_rationale else "(gerekçe yok)"
            print(f"          gerekçe: {first[:110]}")

        top = res.results[0]
        if top.remediation_steps:
            print(f"\n   Öncelikli adım: {top.remediation_steps[0][:100]}")
        if top.confidence_reasons:
            print(f"   Eksik kanıt ({len(top.confidence_reasons)}): "
                  f"{top.confidence_reasons[0][:95]}")
        print()

    out = Path(__file__).parent / "payloads.json"
    out.write_text(json.dumps(payloads, ensure_ascii=False, indent=2), encoding="utf-8")
    print("=" * 78)
    print(f"Tam payload'lar yazıldı: {out}")
    print("(profil + madde madde envanter cevapları — UI'ya elle girmek veya API'ye")
    print(" göndermek için kullanılabilir)")


if __name__ == "__main__":
    asyncio.run(main())
