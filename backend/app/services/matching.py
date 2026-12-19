"""
Core university matching engine — VL-KDDE Technical Scaffold (5-Stage Architecture).

5-Stage Pipeline:
  Stage 1: Career Match      = 0.25×Personality + 0.30×Interest + 0.20×Skills
                               + 0.15×Motivation + 0.10×IndustryDemand
  Stage 2: Major Syllabus Match  (career interest code → university major workload filter)
  Stage 3: University Match  = 0.25×AdmissionProb + 0.25×ProgramQuality
                               + 0.20×FinancialFit + 0.15×CulturalFit + 0.15×LifestyleFit
  Stage 4: City Match        (Numbeo static table: cost + climate + safety + transit)
  Stage 5: Country Match     (visa feasibility + Sperrkonto limits + post-study work auth)

Final composite:
  M = 0.25×S1 + 0.00×S2 + 0.42×S3 + 0.13×S4 + 0.20×S5
  (S2 weight set to 0 until program_type data is validated — was 0.10)

GPA Normalization (VL-KDDE Scaffold §4.1):
  US 4.0 GPA → Turkish %:  P_TR ≈ 20 × G_US + 15
  German Bavarian:          N_DE = 1 + 3 × (100 − N_foreign) / (100 − 60)

Curriculum Routing (VL-KDDE Scaffold §5):
  ANADOLU_LISESI  → Germany: Studienkolleg (B1 required, direct_entry=False)
  ANADOLU_LISESI  → UK: INTO Manchester unless elite school
  MESLEK_LISESI   → Germany: BLOCKED (needs YKS Yerleştirme Belgesi)
  MESLEK_LISESI   → Canada: block research universities, force applied programs
"""
from __future__ import annotations
import json
import math
from functools import lru_cache
from pathlib import Path
from app.schemas.student import StudentVectorInput
from app.schemas.matching import ProgramMatchResult, MatchResponse
from app.services.numbeo import get_city_living_costs

DATA_DIR = Path(__file__).parent.parent / "data"

# ─── Stage weights ────────────────────────────────────────────────────────────
# Audit 2026-07-01: S2 disabled (outputs constant 55/80 — program_type now enriched
# but S2 still adds no signal beyond career match; re-enable when major-syllabus
# coverage is validated in QA. S3/S5 boosted to redistribute weight.
W_S1 = 0.28
W_S2 = 0.00
W_S3 = 0.49
W_S4 = 0.13
W_S5 = 0.10
# Stage 5 fell from 0.20 to 0.10 on 16 December 2026.
#
# What remains in it is financial proof — sourced for three countries, neutral
# for the rest — and the post-study work window, which is a country constant.
# 95% of the catalogue sits in three countries, so Stage 5 returns one of
# three values for almost every record and cannot separate two German
# programmes from each other. Inside the pilot, which is Germany and the
# Netherlands, it returns two. A fifth of the score was being spent on a
# dimension that does not discriminate where the product is actually used.
#
# The released weight went to Stage 1 and Stage 3, which score the programme
# itself rather than its country.

# Stage 1 sub-weights
W_PERSONALITY     = 0.22
W_INTEREST        = 0.26
W_SKILLS          = 0.18
W_DISCIPLINE_FIT  = 0.25
W_INDUSTRY_DEMAND = 0.09
# W_DISCIPLINE_FIT added 16 December 2026 — field of study, findings F18-F22.
# It takes 0.25 of Stage 1, the four existing terms giving up weight in
# proportion. That makes it 7% of the final score: enough to move a programme
# out of a top ten it does not belong in, not enough to override admission
# odds or cost. The term that lost most is industry demand, which has data on
# 94 of 994 records.
# W_MOTIVATION was 0.15 until 16 December 2026 — removed, see below. Its weight
# is spread over the four survivors in their original proportions.

# Stage 3 sub-weights
W_ADMISSION_PROB  = 0.44
W_FINANCIAL_FIT   = 0.42
W_LIFESTYLE_FIT   = 0.14
# W_PROGRAM_QUALITY (0.26) removed 16 December 2026 — the field behind it was
# unsourced and present on 94 of 994 records. Its weight went to the two
# dimensions with data on every record. Lifestyle rose only slightly: city
# data covers 156.
# W_CULTURAL_FIT (0.15) removed 16 December 2026 — the MPQ-40 behind it is
# retired, so the term was a constant. Its weight went to the two dimensions
# with data on all 994 records (admission probability, financial fit) rather
# than to lifestyle, which has city data on 156.

# ─── Esports rank tiers ───────────────────────────────────────────────────────
ESPORTS_ELITE_RANKS  = {"Radiant", "Grandmaster", "Immortal", "Grand Champion",
                         "Supersonic Legend", "Top 500", "Challenger"}
ESPORTS_JUNIOR_RANKS = {"Champion", "Diamond", "Masters", "Grand Champion", "Immortal"}

# ─── CEFR hierarchy ───────────────────────────────────────────────────────────
CEFR_RANK = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}

# ─── Field of study ──────────────────────────────────────────────────────────
#
# Findings F18–F22, open since 3 December, closed here on 16 December.
#
# The engine had no concept of subject. A student on the Sözel track, 90 in
# Turkish Literature and 90 in History, career goal "Yazar", RIASEC ASE, was
# shown four Computer Science programmes in her academic top ten. The
# programmes that actually suited her — Culture & Media at King's, Anthropology
# & Media at Goldsmiths, Music at Schwäbisch Gmünd — sat at ranks 665, 649 and
# 265, and surfaced only through the optional inventory. The engine knew; the
# ranking buried it.
#
# WHAT THE STUDENT TELLS US, AND WHAT SURVIVES THE JOURNEY
# The form asks for the YKS track. That answer never leaves the browser:
# `highSchoolTrack` in profile/page.tsx decides which grade boxes to show and
# is not in the payload, not in the schema, not in the database. Adding it
# properly needs a column and a migration, and tables here are created with
# `create_all`, which does not alter existing ones. So the track is inferred
# from the subject grades, which *are* sent — the subject sets per track are
# nearly disjoint, so a student with Literature and History and no Mathematics
# or Physics is Sözel whether or not anyone recorded the word.
#
# That is a workaround and it is written down as one. The right fix is to
# persist the answer the student already gave — done 19 December 2026:
# `high_school_track` is now saved, and _expected_disciplines falls back to
# it when no grade is strong enough to speak.
#
# WHY THE PENALTY IS SMALLER THAN THE BONUS
# `discipline_broad` is on all 994 records, but not equally well: 600 from CAH
# codes published with the UK data, 384 from keyword rules over program_type,
# 6 by hand. A wrong label costs more when it subtracts than when it fails to
# add, so a mismatch removes less than a match grants. Being wrong about what
# someone would enjoy is recoverable; pushing a programme out of sight because
# a keyword misfired is not.

# Keys are the canonical subject names below — the ones the profile form saves.
_DISCIPLINE_BY_SUBJECT = {
    "Math":               {"Natural Sciences & Mathematics", "Engineering & Technology",
                           "Computer Science & IT", "Business & Economics"},
    "Physics":            {"Natural Sciences & Mathematics", "Engineering & Technology"},
    "Chemistry":          {"Natural Sciences & Mathematics", "Life Sciences & Medicine",
                           "Agriculture & Environment"},
    "Biology":            {"Life Sciences & Medicine", "Agriculture & Environment",
                           "Natural Sciences & Mathematics"},
    "Computer Science":   {"Computer Science & IT", "Engineering & Technology"},
    "Turkish Literature": {"Humanities", "Arts & Design", "Education", "Social Sciences"},
    "Social Sciences":    {"Humanities", "Social Sciences", "Law", "Education"},
    "Philosophy":         {"Humanities", "Social Sciences", "Law"},
    "Economics":          {"Business & Economics", "Social Sciences"},
}

# ─── One subject vocabulary ───────────────────────────────────────────────────
# Until 18 December 2026 the engine spoke three dialects of subject name and
# the form spoke a fourth. The form saves English keys ("Turkish Literature",
# "Social Sciences", "Philosophy" — SUBJECT_EN_KEY in profile/page.tsx); the
# field-of-study term looked them up by their Turkish labels ("Türk Dili ve
# Edebiyatı"); the grade bonuses looked for "Mathematics", "History" and
# "Literature", which nobody sends. None of them ever matched, so a Sözel
# student with 90 in Literature and 95 in History got a neutral field score on
# every programme and saw Electrical Engineering at the top of her list.
#
# Every lookup now goes through this table: whatever name arrives is mapped to
# the canonical one at the door of run_matching, and every map below uses the
# canonical names only.
_SUBJECT_ALIASES: dict[str, str] = {
    # canonical (what the form saves)
    "math": "Math", "physics": "Physics", "chemistry": "Chemistry",
    "biology": "Biology", "computer science": "Computer Science",
    "turkish literature": "Turkish Literature", "social sciences": "Social Sciences",
    "philosophy": "Philosophy", "economics": "Economics",
    # the form's Turkish display labels
    "matematik": "Math", "fizik": "Physics", "kimya": "Chemistry",
    "biyoloji": "Biology", "bilişim / programlama": "Computer Science",
    "türk dili ve edebiyatı": "Turkish Literature",
    "tarih / sosyal bilimler": "Social Sciences",
    "felsefe": "Philosophy", "ekonomi": "Economics",
    # names the older bonus tables used
    "mathematics": "Math", "literature": "Turkish Literature",
    "history": "Social Sciences", "social studies": "Social Sciences",
}


def canonical_subject_grades(grades: dict | None) -> dict | None:
    """Rename every subject to its canonical name. Unknown names pass through."""
    if not grades:
        return grades
    out: dict = {}
    for name, grade in grades.items():
        key = _SUBJECT_ALIASES.get(str(name).strip().lower(), name)
        try:
            # Two aliases of one subject: keep the better grade, never sum.
            if key in out and float(out[key]) >= float(grade):
                continue
        except (TypeError, ValueError):
            pass
        out[key] = grade
    return out

# Holland letter → the disciplines that letter is usually expressed through.
# Judgement, not measurement — the same standing caveat as riasec_keywords.json.
_DISCIPLINE_BY_RIASEC = {
    "R": {"Engineering & Technology", "Agriculture & Environment", "Architecture & Planning"},
    "I": {"Natural Sciences & Mathematics", "Life Sciences & Medicine", "Computer Science & IT"},
    "A": {"Arts & Design", "Humanities", "Architecture & Planning"},
    # "Life Sciences & Medicine" sits under I, not here. Health careers are
    # Investigative-and-Social in Holland's own coding (ISR, SIR) — they need
    # both letters, not the social one alone. Leaving it under S meant a
    # student with high Social and low Investigative, whose strong subjects
    # were Literature and History, was offered Applied Health Sciences first.
    "S": {"Social Sciences", "Education"},
    "E": {"Business & Economics", "Law", "Social Sciences"},
    "C": {"Business & Economics", "Computer Science & IT", "Law"},
}

GRADE_STRONG = 80.0     # a subject only speaks for the student when it is a strength

# The YKS track, when the student recorded it (persisted since 19 December
# 2026). Used only when no grade is strong enough to speak: a student who
# chose Dil and typed no grades has still told us which side of the
# timetable they sit on. Grades, when present, win — they are the more
# specific evidence.
_DISCIPLINE_BY_TRACK = {
    "sayisal": {"Natural Sciences & Mathematics", "Engineering & Technology",
                "Computer Science & IT", "Life Sciences & Medicine"},
    "ea":      {"Business & Economics", "Social Sciences", "Law"},
    "sozel":   {"Humanities", "Social Sciences", "Law", "Education", "Arts & Design"},
    "dil":     {"Humanities", "Social Sciences", "Education", "Arts & Design"},
}


def _expected_disciplines(student: StudentVectorInput,
                          riasec_scores: dict) -> tuple[set[str], set[str]]:
    """Return (from grades, from interests). Kept apart so agreement can count.

    Either set may be empty — no grades entered, or no inventory taken — and an
    empty set means "no claim", never "no match".
    """
    from_grades: set[str] = set()
    for subject, grade in (student.subject_grades or {}).items():
        try:
            if float(grade) >= GRADE_STRONG:
                from_grades |= _DISCIPLINE_BY_SUBJECT.get(subject, set())
        except (TypeError, ValueError):
            continue
    if not from_grades:
        from_grades = set(_DISCIPLINE_BY_TRACK.get(
            (getattr(student, "high_school_track", None) or "").strip().lower(), set()))

    from_interests: set[str] = set()
    if riasec_scores:
        ranked = sorted(riasec_scores, key=lambda c: -float(riasec_scores.get(c, 0)))
        spread = float(riasec_scores.get(ranked[0], 0)) - float(riasec_scores.get(ranked[-1], 0))
        # A flat profile says nothing about field. The same guard the interest
        # term uses: undifferentiated answers are response style, not interest.
        if spread >= 15:
            for letter in ranked[:2]:
                from_interests |= _DISCIPLINE_BY_RIASEC.get(letter, set())

    return from_grades, from_interests


def _discipline_fit(student: StudentVectorInput, prog: dict, riasec_scores: dict) -> float:
    """0–100. Neutral 50 whenever the student has told us nothing usable."""
    disc = prog.get("discipline_broad")
    if not disc:
        return 50.0

    from_grades, from_interests = _expected_disciplines(student, riasec_scores)
    if not from_grades and not from_interests:
        return 50.0

    in_grades    = disc in from_grades
    in_interests = disc in from_interests

    if in_grades and in_interests:
        return 100.0            # grades and interests agree
    if in_grades or in_interests:
        return 78.0             # one of the two
    # Neither. The floor is 35 rather than 0: a mislabelled programme should
    # fall, not vanish, and a seventeen-year-old is allowed to change direction.
    return 35.0

# ─── School-based language exemption ─────────────────────────────────────────
#
# app/data/high_schools_turkey.json records, per school, which languages it
# teaches in and whether its diploma exempts the holder from a language test.
# A DSD II certificate from Cağaloğlu Anadolu Lisesi certifies German at the
# level German universities require; an Abitur from Özel Alman Lisesi likewise;
# a Lycée Pierre Loti French Baccalauréat does the same for French, and so
# does the Turkish diploma of a LabelFrancÉducation school such as Saint Benoît.
#
# Until 16 December 2026 the engine never opened that file. It read only the
# student's self-reported CEFR level, so a DSD II holder who ticked "German B1"
# — which is what the form invites, since it asks for a self-assessment and
# nothing cross-checks it against the diploma — was penalised 15 points on
# German-taught programmes and shown a warning icon, while holding the exact
# document that removes the requirement. The strongest card in her hand was
# sitting in our own data file, unread.
#
# Note the AP5_TRACK schools are recorded as *not* exempt: Robert College and
# Koç teach in English but their graduates still sit IELTS or TOEFL. The data
# makes that distinction and so does this code.

_LANGUAGE_NAME_TO_CODE = {
    "german": "DE", "french": "FR", "english": "EN", "turkish": "TR",
    "italian": "IT", "spanish": "ES", "dutch": "NL",
}


def _school_key(name: str) -> str:
    """Case, accents, punctuation and spacing do not distinguish two schools."""
    import unicodedata
    text = unicodedata.normalize("NFKD", name.replace("İ", "I").replace("ı", "i"))
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).casefold()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in text).split())


@lru_cache(maxsize=1)
def _load_high_schools() -> dict[str, dict]:
    """Normalised school name or alias → record. Cached: the file never changes at runtime.

    Until 18 December 2026 this was keyed by the exact `name` string, and the
    profile form and the data file spelled schools differently. The form sent
    "Saint Benoît Fransız Lisesi"; the file held one record named "Notre Dame
    de Sion / Saint Benoît / Saint-Joseph / Saint Michel / Sainte Pulchérie".
    The lookup missed, the French exemption was never read, and all 453 French
    programmes were blocked for a student taught in French for five years.
    "Özel Alman Lisesi (İstanbul)" missed its Abitur record the same way.

    Each school now has its own record with the spellings it goes by under
    `aliases`, and names are compared after normalising case and accents.
    """
    path = Path(__file__).resolve().parent.parent / "data/high_schools_turkey.json"
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    rows = rows if isinstance(rows, list) else rows.get("schools", [])
    index: dict[str, dict] = {}
    for r in rows:
        for n in [r.get("name", ""), *(r.get("aliases") or [])]:
            if n:
                index.setdefault(_school_key(str(n)), r)
    return index


def _school_record(student: StudentVectorInput) -> dict | None:
    name = (student.high_school_name or "").strip()
    return _load_high_schools().get(_school_key(name)) if name else None


def _exempt_language_codes(student: StudentVectorInput) -> set[str]:
    """Languages this student's diploma exempts them from proving.

    Empty when the school is unknown or its diploma carries no exemption, which
    is the safe direction: an unrecognised school never gains an advantage.
    """
    school = _school_record(student)
    if not school or not school.get("language_test_exempt"):
        return set()
    codes = set()
    for part in str(school.get("language", "")).split(","):
        code = _LANGUAGE_NAME_TO_CODE.get(part.strip().lower())
        if code:
            codes.add(code)
    codes.discard("TR")          # a Turkish diploma proves nothing abroad
    return codes

# ─── Canonical curriculum sets ────────────────────────────────────────────────
# H+ = direct admission eligible for German universities
GERMAN_H_PLUS_CURRICULA = {
    "ABITUR_GERMAN", "AP_AMERICAN", "GIB_MIXED_IB", "IB_DIPLOMA",
    # Legacy aliases
    "ABITUR", "AP5_TRACK", "GIB", "IB", "MATURA", "DSD_TRACK",
}
# LabelFrancÉducation schools (Galatasaray, Notre Dame de Sion, Saint Benoît,
# Saint-Joseph, …) teach a bilingual French section inside the Turkish
# curriculum and award the Turkish Anadolu Lisesi diploma, not a French
# Baccalauréat. For admission abroad that diploma is read like any other
# Turkish lise diploma — Studienkolleg in Germany, HAVO-plus in the
# Netherlands — and the French it certifies comes in through the school's
# language exemption, not through the curriculum.
#   https://www.labelfranceducation.fr/ — the label is for a bilingual section,
#   not homologation into the French system. Read 18 December 2026.
FRENCH_BILATERAL_CURRICULA = {"FRENCH_BAC_BILATERAL"}
ANADOLU_CURRICULA = {"ANADOLU_LISESI", "STANDARD_YKS"} | FRENCH_BILATERAL_CURRICULA

# Curricula taught in German. Not the same set as GERMAN_H_PLUS_CURRICULA:
# H+ is about the diploma qualifying for direct entry, which an American AP
# track or an English IB can do. It says nothing about speaking German. Until
# 19 December 2026 the language gate used the H+ set, so a Hisar (AP)
# graduate who listed only Arabic was shown a list of German-taught degrees.
GERMAN_TAUGHT_CURRICULA = {
    "ABITUR_GERMAN", "ABITUR", "GIB_MIXED_IB", "GIB", "DSD_TRACK", "MATURA",
}
MESLEK_CURRICULA  = {"MESLEK_LISESI", "VOCATIONAL_YKS"}

# Dutch higher education splits in two and the entry level differs:
# a hogeschool (HBO) asks for HAVO, a research university (WO) for VWO.
# Nuffic — the Dutch credential evaluator — places the Turkish diplomas:
#
#   Lise Diploması          "at least a HAVO diploma", and explicitly
#                           "higher than HAVO, lower than VWO"
#   Teknik Lisesi Diploması HAVO, for the general education component
#   Meslek Lisesi Diploması MBO at level 2 or 3
#
#   https://www.nuffic.nl/en/education-systems/turkiye/primary-and-secondary-education
#   read 18 December 2026
#
# So a standard Turkish diploma opens HBO and not WO, and a meslek lisesi
# diploma opens neither directly. These are the diplomas on their own; the
# routes around them (a foundation year, a completed first year at a Turkish
# university, subject exams) are real but are NOT in the Nuffic page, so the
# notes below say only what the source says.
NL_VWO_EQUIVALENT = {
    "ABITUR_GERMAN", "IB_DIPLOMA", "GIB_MIXED_IB", "FRENCH_AEFE",
    # Legacy aliases
    "ABITUR", "IB", "GIB", "FRENCH_BAC_AEFE", "MATURA",
}

# UK approved schools → +10 admission probability boost for UK programs
UK_ELITE_SCHOOLS = {"Robert College", "Koç School", "Hisar School"}

# EU citizenships → domestic tuition eligibility
EU_CITIZENSHIPS = {"DE", "IT", "FR", "AT", "NL", "BE", "ES", "PT", "DK", "SE", "FI", "PL"}

# Turkish → English country name mapping (for excluded_countries / preferred_countries fields)
# Students type in Turkish; programs.json stores English names.
_TR_COUNTRY_MAP: dict[str, str] = {
    "almanya":        "germany",
    "italya":         "italy",
    "i̇talya":         "italy",   # with dotted ı
    "fransa":         "france",
    "hollanda":       "netherlands",
    "ingiltere":      "uk",
    "i̇ngiltere":      "uk",
    "birleşik krallık": "uk",
    "avusturya":      "austria",
    "isviçre":        "switzerland",
    "i̇sviçre":        "switzerland",
    "belçika":        "belgium",
    "ispanya":        "spain",
    "i̇spanya":        "spain",
    "portekiz":       "portugal",
    "isveç":          "sweden",
    "i̇sveç":          "sweden",
    "finlandiya":     "finland",
    "norveç":         "norway",
    "danimarka":      "denmark",
    "polonya":        "poland",
    "irlanda":        "ireland",
    "kanada":         "canada",
    "abd":            "usa",
    "america":        "usa",
    "amerika":        "usa",
    "avustralya":     "australia",
    "japonya":        "japan",
    "singapur":       "singapore",
    "hong kong":      "hong kong",
    "türkiye":        "turkey",
    "turkiye":        "turkey",
}


def _normalize_country(name: str) -> str:
    """Translate Turkish country names to English; fall back to lowercase original."""
    lower = name.strip().lower()
    return _TR_COUNTRY_MAP.get(lower, lower)

# RIASEC hexagon order
RIASEC_ORDER = ["R", "I", "A", "S", "E", "C"]

# ── Separating the academic ranking from the assessment's effect ─────────────
# The engine returns one blended score, so the assessment's contribution cannot
# be read out of it. It is measured instead by running the same student twice:
# once as they are, and once with every psychometric field neutralised. The
# second run is not a hypothetical — it is exactly what a student who has not
# taken the batteries sees, because the engine already treats a missing battery
# as neutral.
#
# The difference between the two runs is the assessment's whole effect, and the
# programmes that climb are the ones it favours.
PSYCHOMETRIC_FIELDS = [
    "realistic", "investigative", "artistic", "social", "enterprising", "conventional",
    "openness", "conscientiousness", "extraversion", "agreeableness", "emotional_stability",
    "cultural_empathy", "social_initiative", "open_mindedness", "emotional_stability_mpq",
    "flexibility", "transition_safety",
]

# How much the assessment must actually move the scores before a separate fit
# list is worth showing, in points of spread between the programme it helps
# most and the one it helps least.
#
# This replaces a test on the *baseline* band — suppress the fit list when the
# 10th and 60th programmes were within 4 points of each other. That test asked
# the wrong question, and measurement showed it. A profile of A75 S75 E50 C35
# I15 R0 against this catalogue gives a baseline band of 3.5 points and an
# assessment effect of 7.0 points: the inventory moves scores twice as far as
# the entire academic spread, and lifts Social and Cultural Anthropology,
# Communication Science, Arabic Studies and Religious Studies from around rank
# 300 into the top 60. Every one of those is right for that student, and all of
# them were being withheld.
#
# The old rule conflated two claims. "The academic ranking carries little
# information" was true — that is the open quality_score gap. "Therefore the
# fit ranking carries little information" does not follow from it. When
# academic criteria cannot separate the options, interest is the correct
# tiebreaker rather than a discredited one; a flat band is a reason to show
# the fit list, not to hide it.
#
# So the gate is now on the effect itself: did the assessment separate
# anything? A threshold of 1.0 point excludes the genuinely inert case — where
# every programme moves by the same amount and the ordering is unchanged —
# without withholding a real signal because the baseline happened to be flat.
FIT_LIST_MIN_EFFECT = 1.0


def neutralise(student: StudentVectorInput) -> StudentVectorInput:
    """The same student as if they had taken no assessment."""
    patch: dict = {f: 50.0 for f in PSYCHOMETRIC_FIELDS}
    patch.update(riasec_completed=False, offpp_completed=False, mpq_completed=False)
    return student.model_copy(update=patch)


def has_assessment(student: StudentVectorInput) -> bool:
    return any(getattr(student, f, False)
               for f in ("riasec_completed", "offpp_completed", "mpq_completed"))


def score_band(scores: list[float], lo: int = 10, hi: int = 60) -> float:
    """Spread between the lo-th and hi-th programme, descending.

    How much room the ranking actually has. A wide band means the positions
    carry information; a narrow one means the order is close to arbitrary and
    a small nudge reorders half the list.
    """
    if len(scores) < lo + 1:
        return 0.0
    ordered = sorted(scores, reverse=True)
    top = ordered[lo - 1]
    bottom = ordered[min(hi, len(ordered)) - 1]
    return round(top - bottom, 2)

# Industry demand proxy score by program_type (0–100); used when programs.json lacks field
INDUSTRY_DEMAND_DEFAULTS: dict[str, float] = {
    "Computer Science":  92.0,
    "Engineering":       88.0,
    "Data Science":      90.0,
    "Business":          80.0,
    "Medicine":          85.0,
    "Law":               70.0,
    "Architecture":      72.0,
    "Education":         65.0,
    "Arts":              55.0,
    "Social Sciences":   60.0,
    "Natural Sciences":  75.0,
    "Mathematics":       82.0,
}


def _load_programs() -> list[dict]:
    with open(DATA_DIR / "programs.json") as f:
        return json.load(f)


# ─── GPA Normalization helpers ─────────────────────────────────────────────────

def _normalize_gpa_to_turkish_percent(gpa_4: float) -> float:
    """VL-KDDE Scaffold §4.1 — US 4.0 GPA → approximate Turkish % grade."""
    return min(100.0, max(0.0, 20.0 * gpa_4 + 15.0))


def _normalize_foreign_to_bavarian(n_foreign: float, n_max: float = 100.0, n_min: float = 60.0) -> float:
    """
    VL-KDDE Scaffold §4.1 — convert foreign grade (0–100 %) to German Bavarian 1.0–4.0 scale.
    N_DE = 1 + 3 × (N_max − N_foreign) / (N_max − N_min)
    """
    if n_max == n_min:
        return 2.5
    n_de = 1.0 + 3.0 * (n_max - n_foreign) / (n_max - n_min)
    return round(max(1.0, min(4.0, n_de)), 2)


def _abitur_gpa_equivalent(diploma_score: float | None) -> float | None:
    """Convert Abitur/Matura diploma_score (1.0 best–4.0 worst) to 4.0-scale GPA."""
    if not diploma_score or diploma_score <= 0:
        return None
    ds = max(1.0, min(4.0, diploma_score))
    return round(4.0 - (ds - 1.0) * (2.5 / 3.0), 2)


# ─── Stage 1: Career Match ────────────────────────────────────────────────────

def _stage1_career_match(
    student: StudentVectorInput,
    prog: dict,
    riasec_scores: dict[str, float],
) -> float:
    """
    Stage 1: Career Match (0–100)
    = 0.22×Personality + 0.26×Interest + 0.18×Skills + 0.25×DisciplineFit
      + 0.09×IndustryDemand
    """
    # ── Personality (conscientiousness + emotional_stability OFFPP + openness) ─
    conscientiousness   = getattr(student, "conscientiousness", 50.0)
    emotional_stability = getattr(student, "emotional_stability", 50.0)  # OFFPP Big Five
    openness            = getattr(student, "openness", 50.0)
    extraversion        = getattr(student, "extraversion", 50.0)
    agreeableness       = getattr(student, "agreeableness", 50.0)
    personality         = conscientiousness * 0.50 + emotional_stability * 0.30 + openness * 0.20

    # RIASEC-congruent trait adjustments (mirrors the openness→I/A boost pattern).
    # Grounded in Big Five × Holland vocational-fit research:
    #   • Openness       → Investigative / Artistic fields
    #   • Extraversion   → Enterprising / Social fields (people-facing, leadership)
    #   • Agreeableness  → Social fields (helping / caring professions)
    # Each term is a deviation from the neutral 50.0 midpoint, so an incomplete
    # OFFPP (all dimensions defaulting to 50.0) leaves personality unchanged —
    # graceful degradation is preserved and no dimension is collected-but-unused.
    program_code = prog.get("primary_riasec", "")
    if program_code:
        pc = program_code[0]
        if pc in {"I", "A"}:
            personality += (openness - 50.0) * 0.10
        if pc in {"E", "S"}:
            personality += (extraversion - 50.0) * 0.10
        if pc == "S":
            personality += (agreeableness - 50.0) * 0.08
    personality = min(100.0, max(0.0, personality))

    # ── Interest — RIASEC profile congruence ───────────────────────────────────
    # Replaces the previous hexagon-distance method, which read only the FIRST
    # letter of the programme's three-letter Holland code and only the ORDER of
    # the student's six scores. Both losses were severe: 94 programmes collapsed
    # into 5 interest classes (39 of them identical), and a student scoring
    # I=95/R=50 was treated the same as one scoring I=52/R=50.
    #
    # The method here compares two full six-element profiles:
    #
    #   student   — the six RIASEC scores as measured
    #   programme — the three-letter code expanded to six elements with
    #               decaying weights (1.00 / 0.60 / 0.30), so IRC, ISC and IRS
    #               are three different vectors rather than one "I" bucket
    #
    # Both vectors are CENTRED on their own mean before comparison. Centring
    # removes profile elevation — a student who marks everything high is
    # exhibiting response style, not six strong interests — and leaves only
    # differentiation, which is the part that carries interest information.
    # Congruence is then the cosine between the centred vectors, so it reflects
    # the SHAPE of the profile and is continuous rather than categorical.
    #
    # Cosine ignores how pronounced a profile is, so a barely differentiated
    # profile of the right shape would otherwise score as high as a strongly
    # differentiated one. DIFFERENTIATION_REF attenuates the result toward
    # neutral when the student's scores are flat: little differentiation means
    # little interest information, and the engine should say so rather than
    # assert a match it cannot support.
    CODE_WEIGHTS = (1.00, 0.60, 0.30)   # first, second, third letter of the code
    DIFFERENTIATION_REF = 15.0          # SD (0–100 scale) of a well-differentiated profile

    def _centred(vec: list[float]) -> tuple[list[float], float]:
        mean = sum(vec) / len(vec)
        c = [v - mean for v in vec]
        norm = math.sqrt(sum(v * v for v in c))
        return c, norm

    # Graceful degradation: when RIASEC is not completed, all scores default to
    # 50.0. A flat profile centres to the zero vector, so congruence is
    # mathematically undefined — the explicit guard below keeps that case at a
    # strict neutral instead of relying on floating-point behaviour.
    riasec_sentinel = all(v == 50.0 for v in riasec_scores.values())
    riasec_done = getattr(student, "riasec_completed", False) and not riasec_sentinel

    if not riasec_done or not program_code:
        # No assessment, or a programme carrying no Holland code → neutral.
        interest = 50.0
    else:
        s_vec = [float(riasec_scores.get(c, 50.0)) for c in RIASEC_ORDER]
        p_vec = [0.0] * 6
        for letter, weight in zip(program_code[:3], CODE_WEIGHTS):
            if letter in RIASEC_ORDER:
                p_vec[RIASEC_ORDER.index(letter)] = weight

        s_c, s_norm = _centred(s_vec)
        p_c, p_norm = _centred(p_vec)

        if s_norm < 1e-6 or p_norm < 1e-6:
            interest = 50.0     # flat student profile, or a degenerate code
        else:
            cosine = sum(a * b for a, b in zip(s_c, p_c)) / (s_norm * p_norm)
            # s_norm / sqrt(6) is the student's SD across the six scales.
            differentiation = min(1.0, (s_norm / math.sqrt(6)) / DIFFERENTIATION_REF)
            interest = 50.0 + 50.0 * cosine * differentiation
            interest = min(100.0, max(0.0, interest))

    # ── Skills — GPA + subject alignment ──────────────────────────────────────
    gpa = student.gpa_unweighted or 0.0
    if gpa == 0.0 and student.curriculum_type in {"ABITUR_GERMAN", "ABITUR", "MATURA"}:
        converted = _abitur_gpa_equivalent(student.diploma_score)
        if converted:
            gpa = converted

    # Graceful degradation: gpa_unweighted == 0.0 is the default when the student
    # has not yet entered their GPA.  Treat as missing → neutral (50.0) rather than
    # minimum (25.0), which would unfairly suppress recommendations for incomplete profiles.
    if gpa == 0.0:
        skills_gpa = 50.0
    elif gpa >= 3.9: skills_gpa = 100.0
    elif gpa >= 3.7: skills_gpa = 90.0
    elif gpa >= 3.5: skills_gpa = 80.0
    elif gpa >= 3.2: skills_gpa = 68.0
    elif gpa >= 3.0: skills_gpa = 55.0
    elif gpa >= 2.5: skills_gpa = 40.0
    else:            skills_gpa = 25.0

    subject_grades = student.subject_grades or {}
    stem_subjects  = {"Math", "Physics", "Chemistry", "Biology", "Computer Science"}
    prog_type      = prog.get("program_type", "")
    is_stem        = prog_type in {"Engineering", "Computer Science", "Natural Sciences",
                                   "Mathematics", "Data Science", "Medicine"}
    stem_match     = sum(1 for s in stem_subjects if subject_grades.get(s, 0) >= 85)
    stem_bonus     = min(10.0, stem_match * 3.0) if is_stem else 0.0

    # Non-STEM subject alignment bonus (Sprint C): expand academic evidence to
    # humanities/business/arts programs.  A student with strong History/Literature
    # grades aligns better with Law; strong Economics → Business.  Max +6 pts.
    _NON_STEM_SUBJECTS: dict[str, set] = {
        "Business":        {"Math", "Economics"},
        "Law":             {"Social Sciences", "Turkish Literature"},
        "Arts":            {"Art", "Turkish Literature", "Music"},
        "Social Sciences": {"Social Sciences"},
        "Architecture":    {"Math", "Art"},
        "Education":       {"Turkish Literature", "Social Sciences"},
    }
    non_stem_relevant = _NON_STEM_SUBJECTS.get(prog_type, set())
    non_stem_match    = sum(1 for s in non_stem_relevant if subject_grades.get(s, 0) >= 85)
    non_stem_bonus    = min(6.0, non_stem_match * 3.0) if (not is_stem and non_stem_relevant) else 0.0
    skills            = min(100.0, skills_gpa + stem_bonus + non_stem_bonus)

    # ── Motivation — combine all career signals vs program tags ───────────────
    # career_goals: free text (may be Turkish — use for loose substring matching)
    # values + secondary_interests: English-keyed → direct tag matching
    # future_vision (Sprint C): long-term aspiration keys expand the tag vocabulary
    #   without overriding RIASEC or explicit career goals.
    motivations      = student.motivations or {}
    career_goals     = [g.lower() for g in motivations.get("career_goals", [])]
    career_values    = [v.lower() for v in motivations.get("values", [])]
    sec_interests    = [s.lower() for s in (getattr(student, "secondary_interests", []) or [])]

    future_vision    = student.future_vision or {}
    _VISION_TAGS: dict[str, list[str]] = {
        "entrepreneurship":      ["business", "startup", "innovation", "management"],
        "research":              ["research", "science", "academic"],
        "public_service":        ["government", "policy", "social", "nonprofit"],
        "creative_industries":   ["creative", "design", "media", "culture"],
        "corporate_leadership":  ["management", "consulting", "finance", "leadership"],
        "technology":            ["technology", "software", "data", "computer"],
        "global_career":         ["international", "global"],
        "international_mobility":["international", "global", "exchange"],
    }
    vision_tags = [tag for key, tags in _VISION_TAGS.items()
                   if future_vision.get(key) for tag in tags]

    # The motivation term was removed on 16 December 2026.
    #
    # It matched the student's stated career goals and values against each
    # programme's `career_tags` — and `career_tags` exists on 94 of 994
    # records, all of them the hand-authored seed set. The other 900 returned
    # a flat 65, so a student's answers about what they want from a career
    # could only ever raise the ninety-four programmes we wrote ourselves.
    #
    # That is finding F21, and importing the UK catalogue made it worse rather
    # than better: the share went from 94-in-394 to 94-in-994. A term that can
    # move a tenth of the catalogue, and exactly the tenth with the least
    # provenance, is not a matching signal. It is the seed set's thumb on the
    # scale.
    #
    # The student's answers are still collected and still shown in the report.
    # They are not scored until there is a career-outcome field on every
    # record — the Discover Uni LEO and Graduate Outcomes data is the first
    # real candidate, and it covers 584 of the UK 600.

    # ── Industry Demand ────────────────────────────────────────────────────────
    industry_demand = float(prog.get("industry_demand_score",
                        INDUSTRY_DEMAND_DEFAULTS.get(prog_type, 70.0)))

    discipline_fit = _discipline_fit(student, prog, riasec_scores)

    s1 = (
        W_PERSONALITY     * personality
        + W_INTEREST      * interest
        + W_SKILLS        * skills
        + W_DISCIPLINE_FIT * discipline_fit
        + W_INDUSTRY_DEMAND * industry_demand
    )
    return round(min(100.0, s1), 1)


# ─── Stage 2: Major Syllabus Match ───────────────────────────────────────────

def _stage2_major_syllabus_match(
    student: StudentVectorInput,
    prog: dict,
    riasec_scores: dict[str, float],
) -> float:
    """
    Stage 2: Major Syllabus Match (0–100)
    Top RIASEC code → expected major type alignment.
    """
    top_code  = max(RIASEC_ORDER, key=lambda c: riasec_scores.get(c, 0))
    prog_type = prog.get("program_type", "")

    riasec_major_map: dict[str, set[str]] = {
        "R": {"Engineering", "Architecture", "Natural Sciences"},
        "I": {"Computer Science", "Data Science", "Mathematics", "Natural Sciences", "Medicine"},
        "A": {"Arts", "Architecture", "Education"},
        "S": {"Education", "Social Sciences", "Medicine"},
        "E": {"Business", "Law"},
        "C": {"Business", "Computer Science", "Mathematics"},
    }
    base_score = 80.0 if prog_type in riasec_major_map.get(top_code, set()) else 55.0

    # The academic-rigor penalty was removed on 16 December 2026.
    #
    # It compared the student's stated tolerance for intensity against a
    # programme field called `high_workload`. That field was never a measure of
    # workload. build_catalogue.py set it as `inst == "UNIVERSITAET"` — it is
    # institution type under another name, so 150 of the 300 German records
    # were "high workload" for being a university rather than a university of
    # applied sciences. The 94 seed records had it asserted by hand with no
    # source, and the 600 UK records do not have the field at all. It was then
    # OR'd with a hand-typed list of subject names.
    #
    # A student who said they could not cope with intensity lost 25 points on
    # that basis. The question is a reasonable one; there is simply nothing on
    # the programme side to compare it against. If a source ever appears — a
    # stated contact-hour load, an ECTS density, a published attrition rate —
    # the term can come back with that behind it.

    # Subject grade alignment bonus (Sprint C): real grade evidence reinforces academic fit.
    # Max +8 pts.  Applied even while W_S2 = 0 so the value is correct when re-enabled.
    subject_grades_s2 = student.subject_grades or {}
    if subject_grades_s2:
        _S2_SUBJECTS: dict[str, set[str]] = {
            "Engineering":      {"Math", "Physics"},
            "Computer Science": {"Math", "Computer Science"},
            "Data Science":     {"Math"},
            "Mathematics":      {"Math"},
            "Natural Sciences": {"Physics", "Chemistry", "Biology"},
            "Medicine":         {"Biology", "Chemistry"},
            "Architecture":     {"Math", "Art"},
            "Business":         {"Math", "Economics"},
            "Law":              {"Social Sciences", "Turkish Literature"},
            "Arts":             {"Art", "Turkish Literature"},
            "Social Sciences":  {"Social Sciences"},
            "Education":        {"Turkish Literature"},
        }
        relevant_s2 = _S2_SUBJECTS.get(prog_type, set())
        strong_s2   = sum(1 for s in relevant_s2 if subject_grades_s2.get(s, 0) >= 82)
        base_score  = min(100.0, base_score + min(8.0, strong_s2 * 4.0))

    return round(base_score, 1)


# ─── Stage 3: University Match ────────────────────────────────────────────────

def _stage3_university_match(
    student: StudentVectorInput,
    prog: dict,
    lang_map: dict,
    is_eu: bool,
    scholarships: list[str],
    total_annual: float,
    remediation: list[str],
) -> float:
    """
    Stage 3: University Match (0–100)
    = 0.25×AdmissionProb + 0.25×ProgramQuality + 0.20×FinancialFit
      + 0.15×CulturalFit + 0.15×LifestyleFit
    """
    # ── Admission Probability ─────────────────────────────────────────────────
    gpa = student.gpa_unweighted or 0.0
    if gpa == 0.0 and student.curriculum_type in {"ABITUR_GERMAN", "ABITUR", "MATURA"}:
        converted = _abitur_gpa_equivalent(student.diploma_score)
        if converted:
            gpa = converted

    # Graceful degradation: gpa == 0.0 means GPA not entered (default value).
    # Use neutral (50.0) instead of minimum (15.0) to avoid false deflation for
    # incomplete profiles. Only real GPA values > 0 trigger the admission ladder.
    if gpa == 0.0:
        adm_base = 50.0
    elif gpa >= 3.9: adm_base = 90.0
    elif gpa >= 3.7: adm_base = 80.0
    elif gpa >= 3.5: adm_base = 70.0
    elif gpa >= 3.2: adm_base = 58.0
    elif gpa >= 3.0: adm_base = 45.0
    elif gpa >= 2.5: adm_base = 30.0
    else:
        adm_base = 15.0
        remediation.append(
            "GPA'nız 2.5'in altında. Çoğu programın minimum kabul sınırı 3.0'dır — "
            "not ortalamana odaklan."
        )

    # Subject grade admission bonus (Sprint C, max +6 pts).
    # Strong grades in subjects required for this program type are secondary academic
    # evidence that reduces admission uncertainty independently of GPA.
    grade_adm_bonus    = 0.0
    subject_grades_s3  = student.subject_grades or {}
    if subject_grades_s3:
        _ADM_SUBJECTS: dict[str, set[str]] = {
            "Engineering":      {"Math", "Physics"},
            "Computer Science": {"Math", "Computer Science"},
            "Data Science":     {"Math"},
            "Mathematics":      {"Math"},
            "Natural Sciences": {"Physics", "Chemistry", "Biology"},
            "Medicine":         {"Biology", "Chemistry"},
            "Business":         {"Math", "Economics"},
            "Law":              {"Social Sciences", "Turkish Literature"},
        }
        prog_type_s3  = prog.get("program_type", "")
        relevant_adm  = _ADM_SUBJECTS.get(prog_type_s3, set())
        strong_adm    = sum(1 for s in relevant_adm if subject_grades_s3.get(s, 0) >= 85)
        grade_adm_bonus = min(6.0, strong_adm * 3.0)

    # Standardized test admission boost (Sprint C, max +10 pts).
    # Objective external scores supplement the GPA-based admission estimate.
    # Missing tests are strictly neutral — no penalty, no boost.
    std_tests  = student.standardized_tests or {}
    test_boost = 0.0
    if std_tests:
        _sat = float(std_tests.get("SAT") or 0)
        if   _sat >= 1500: test_boost = max(test_boost, 10.0)
        elif _sat >= 1400: test_boost = max(test_boost, 7.0)
        elif _sat >= 1300: test_boost = max(test_boost, 4.0)

        _act = float(std_tests.get("ACT") or 0)
        if   _act >= 33:   test_boost = max(test_boost, 10.0)
        elif _act >= 30:   test_boost = max(test_boost, 7.0)
        elif _act >= 27:   test_boost = max(test_boost, 4.0)

        _ib  = float(std_tests.get("IB") or 0)
        if   _ib >= 40:    test_boost = max(test_boost, 10.0)
        elif _ib >= 36:    test_boost = max(test_boost, 6.0)
        elif _ib >= 30:    test_boost = max(test_boost, 3.0)

        # A-Level: stored as count of A or A* grades achieved
        _al = float(std_tests.get("A_Level_A_grades") or 0)
        if   _al >= 3:     test_boost = max(test_boost, 10.0)
        elif _al >= 2:     test_boost = max(test_boost, 6.0)
        elif _al >= 1:     test_boost = max(test_boost, 3.0)

        # AP: number of exams scored 5/5
        _ap5 = float(std_tests.get("AP_5s") or 0)
        test_boost = max(test_boost, min(8.0, _ap5 * 2.5))

        # YKS (Turkish national exam, SAY/numerical track, max ~500)
        _yks = float(student.yks_numerical_score or std_tests.get("YKS_SAY") or 0)
        if   _yks >= 480:  test_boost = max(test_boost, 8.0)
        elif _yks >= 450:  test_boost = max(test_boost, 5.0)
        elif _yks >= 400:  test_boost = max(test_boost, 2.0)

    adm_base = min(100.0, adm_base + grade_adm_bonus + test_boost)

    target_lang   = prog.get("language", "EN")
    min_cefr      = prog.get("min_language_cefr", "B2")
    min_cefr_rank = CEFR_RANK.get(min_cefr, 4)
    lang_penalty  = 0.0

    exempt_langs = _exempt_language_codes(student)

    if target_lang in exempt_langs:
        # The diploma itself satisfies the requirement, whatever the student
        # typed into the self-assessment. No bonus either: being exempt means
        # the condition is met, not exceeded.
        pass
    elif target_lang in lang_map:
        lang = lang_map[target_lang]
        gap  = CEFR_RANK.get(lang.cefr_level, 0) - min_cefr_rank
        if gap >= 1:
            adm_base += 8.0
        elif gap < 0:
            lang_penalty = 15.0
            remediation.append(
                f"Bu program {min_cefr} seviyesi {target_lang} gerektiriyor; "
                f"mevcut seviyeniz {lang.cefr_level}."
            )
    else:
        lang_penalty = 20.0
        remediation.append(
            f"Bu program {target_lang} dilinde eğitim vermektedir. "
            f"CEFR {min_cefr} seviyesine ulaşmak bu rotayı açar."
        )

    if prog.get("country") == "UK":
        school = student.high_school_name or ""
        tier   = student.high_school_tier or "STANDARD"
        if tier == "ELITE" or school in UK_ELITE_SCHOOLS:
            adm_base += 10.0
        else:
            remediation.append(
                "İngiltere'deki üniversiteler Robert College, Koç ve Hisar gibi "
                "'onaylı okul' listesindeki mezunlara doğrudan başvuru hakkı tanıyor."
            )

    # ── Programme-side admission difficulty ───────────────────────────────────
    #
    # Added 16 December 2026. Until today `admission_prob` was almost entirely
    # a function of the student: the GPA ladder above returns the same number
    # for all 994 programmes, and only the language check and a small subject
    # bonus varied. A term named "admission probability" that cannot tell one
    # programme from another is not estimating admission to a programme; it is
    # restating the student's GPA. That mattered because the term carries 21.6%
    # of the final score.
    #
    # Two sourced signals already sat unused in the catalogue:
    #
    #   admission_mode    — DAAD/HRK states whether a German programme is
    #                       capped (numerus clausus) or open to all qualified
    #                       applicants. 300 records.
    #   ucas_tariff_mean  — the mean UCAS tariff of entrants, computed from
    #                       Discover Uni's published band distribution.
    #                       598 records; national median 116, quartiles 99/149.
    #
    # Each is applied only inside its own system. A German "Local admission
    # restriction" and a UCAS tariff of 144 are not on a common scale, and
    # converting between them would be an invention. What is comparable is the
    # direction: both say "this programme is harder to enter than its national
    # average", and both are bounded to a similar range so neither country
    # gains an advantage from having better data.
    #
    # The signals are sourced; the magnitudes below are model parameters, the
    # same as every weight in this file. The distinction matters: a parameter
    # can be tuned against pilot outcomes, an unsourced input cannot.
    adm_difficulty = 0.0

    mode = str(prog.get("admission_mode") or "")
    if mode.startswith("Local admission restriction"):
        adm_difficulty = 8.0
    elif mode.startswith("Selection procedure"):
        adm_difficulty = 12.0
    elif mode.startswith("Without admission restriction"):
        adm_difficulty = -6.0

    tariff = prog.get("ucas_tariff_mean")
    if tariff:
        # Centred on the national median and scaled so the interquartile range
        # maps to roughly ±8, with hard bounds either side.
        adm_difficulty = max(-10.0, min(14.0, (float(tariff) - 116.0) / 4.0))

    admission_prob = max(5.0, min(100.0, adm_base - lang_penalty - adm_difficulty))

    # Programme quality was removed as a scored dimension on 16 December 2026.
    #
    # It read `quality_score`, falling back to a band in `ranking_tier`. Both
    # exist on 94 of 994 records — the hand-authored seed set — and neither
    # carries a source: no ranking is named, no year, no link. The values were
    # six numbers (52, 55, 62, 72, 82, 92) assigned by hand from a tier the
    # same hand chose.
    #
    # That is the defect removed from VISA_DIFFICULTY this morning, and worse
    # on every axis: more weight, and an advantage rather than a distortion,
    # because the other 900 records fell to a default. A seeded TOP_50 programme
    # collected 3.82 points over a harvested one before anything about the
    # student was considered. This is finding F22.
    #
    # Nothing replaces it yet, and that is the honest position: the catalogue
    # holds no ranking position anywhere. The only sourced quality-adjacent
    # data we have is the UK outcome set — LEO and Graduate Outcomes earnings
    # on 584 records — and earnings are not quality. Mapping them to a quality
    # score would push medicine and economics above music and education at
    # every institution, which is a statement about labour markets, not about
    # how good a programme is.
    #
    # When a ranking signal returns it should be named, dated and linked
    # (ranking_name / ranking_position / ranking_url, as in
    # docs/catalogue-data-spec.md), shown to the student as that named thing,
    # and scored only where it exists. Note that QS and THE are commercial
    # products: licensing comes before engineering.

    # ── Financial Fit ─────────────────────────────────────────────────────────
    #
    # `tuition_unknown` marks a record whose international fee no source states.
    # Some registers publish the course but not the price — Discover Uni is one.
    # Scoring those as 0 would read as "free" and float them above genuinely
    # affordable programmes; the student would be shown a cheap-looking option
    # that may cost £30,000. Neither is a guess acceptable. So the term is held
    # at neutral and the gap is told to the student, which is the same rule the
    # catalogue follows elsewhere: an empty field is the truth, an invented
    # number only looks like knowledge.
    max_budget = student.max_annual_budget_usd or 0.0
    if prog.get("tuition_unknown"):
        financial_fit = 50.0
        remediation.append(
            "Bu programın uluslararası öğrenci harcı doğrulanmadı — "
            "maliyet puanlamaya katılmadı. Üniversitenin ücret sayfasından teyit et."
        )
    elif max_budget <= 0:
        financial_fit = 50.0
    elif total_annual <= max_budget:
        financial_fit = 100.0
    else:
        ratio         = total_annual / max_budget
        financial_fit = max(10.0, round(100.0 / ratio, 1))
        remediation.append(
            f"Tahmini yıllık maliyet (${total_annual:,.0f}) bütçenizi "
            f"${total_annual - max_budget:,.0f} aşıyor."
        )

    scholarship_level = getattr(student, "scholarship_need_level", "NOT_NECESSARY")
    if scholarship_level == "ESSENTIAL" and not scholarships:
        financial_fit = max(10.0, financial_fit - 35.0)
        remediation.append(
            "Bu program için burs imkânı bulunmuyor. Burs 'zorunlu' olarak işaretlediniz."
        )
    elif scholarship_level == "PREFERRED" and not scholarships:
        financial_fit = max(10.0, financial_fit - 15.0)

    # Cultural fit was removed on 16 December 2026.
    #
    # It averaged five MPQ-40 scales. The MPQ-40 was withdrawn at the start of
    # December (F2: it could not change any ranking; F10: it classified minors
    # as adaptation risks on un-normed scores), so `mpq_completed` has been
    # permanently False ever since and the term returned a constant 50 for
    # every programme in the catalogue.
    #
    # A term that returns the same number for all 994 records cannot reorder
    # anything, but it still held 0.15 of Stage 3 — 6.3% of the final score
    # reserved for an instrument that no longer exists. Removing it is not a
    # change of behaviour; it is making the weights describe what the engine
    # actually does.

    # ── Lifestyle Fit ─────────────────────────────────────────────────────────
    # Graceful degradation: empty lifestyle dict → 0 mismatches → old code returned 80.0.
    # That inflated recommendations for students who haven't stated lifestyle preferences.
    # Fix: no lifestyle data → strictly neutral (50.0), never elevated.
    lifestyle = student.lifestyle or {}
    if not lifestyle:
        lifestyle_fit = 50.0  # No preferences provided → neutral, never inflated
    else:
        mismatches = sum([
            lifestyle.get("urban") is not None and lifestyle["urban"] != prog.get("city_urban", True),
            lifestyle.get("warm_climate") is not None and lifestyle["warm_climate"] != prog.get("city_warm_climate", False),
            # `prefers_small_city` was dropped on 16 December 2026. `city_small`
            # exists on 156 of 994 records, so for 838 programmes the comparison
            # was against a default rather than a fact — and the question
            # duplicated `urban`, which asks the same thing from the other side.
            # Campus atmosphere is something the research agent could read from
            # a university's own page; it is not something to infer from a
            # missing boolean.
        ])
        lifestyle_fit = max(30.0, 80.0 - mismatches * 15.0)

    s3 = (
        W_ADMISSION_PROB  * admission_prob
        + W_FINANCIAL_FIT   * financial_fit
        + W_LIFESTYLE_FIT   * lifestyle_fit
    )
    return round(min(100.0, s3), 1)


# ─── Stage 4: City Match ──────────────────────────────────────────────────────

def _stage4_city_match(student: StudentVectorInput, prog: dict, monthly_living: float) -> float:
    """Stage 4: City Match (0–100) — cost, climate, safety, transit."""
    max_budget    = student.max_annual_budget_usd or 0.0
    tuition_est   = prog.get("base_tuition_international") or 0.0
    monthly_budget = (max_budget - tuition_est) / 12.0 if max_budget > 0 else 0.0

    if prog.get("tuition_unknown"):
        # Unknown fee: the money left for living costs cannot be computed, so
        # the cost component is held neutral rather than assuming a fee of zero.
        cost_score = 50.0
    elif monthly_budget <= 0:
        cost_score = 50.0
    elif monthly_living <= monthly_budget:
        cost_score = 100.0
    else:
        cost_score = max(10.0, 100.0 / (monthly_living / monthly_budget))

    climate_score = float(prog.get("city_climate_score", 65.0))
    safety_score  = float(prog.get("city_safety_score", 70.0))
    transit_score = float(prog.get("city_transit_score", 65.0))

    lifestyle = student.lifestyle or {}
    if lifestyle.get("warm_climate") is True and prog.get("city_warm_climate"):
        climate_score = min(100.0, climate_score + 10.0)
    elif lifestyle.get("warm_climate") is False and prog.get("city_warm_climate"):
        climate_score = max(30.0, climate_score - 10.0)

    s4 = 0.40 * cost_score + 0.25 * climate_score + 0.20 * safety_score + 0.15 * transit_score

    # Sprint C: future_vision work_life_balance → safe cities score higher.
    # Safety is the best available proxy for liveability in the city data model.
    future_vision_s4 = student.future_vision or {}
    if future_vision_s4.get("work_life_balance") and safety_score >= 70:
        s4 = min(100.0, s4 + 4.0)

    return round(min(100.0, s4), 1)


# ─── Stage 5: Country Match ───────────────────────────────────────────────────

SPERRKONTO_LIMITS: dict[str, float] = {
    "Germany":     11_208.0,   # §20 AufenthG (936 EUR/month × 12)
    "Austria":     10_452.0,
    "Netherlands": 12_000.0,
}

POST_STUDY_WORK: dict[str, int] = {
    "Germany":     18,   "Canada":      36,   "USA":         12,
    "UK":          24,   "Netherlands": 12,   "Italy":       12,
    "France":      24,   "Australia":   24,
}

# VISA_DIFFICULTY was removed on 16 December 2026 — finding F34.
#
# It was twelve numbers typed into this file (Germany 85, Netherlands 80,
# UK 65, USA 55…) with no source, no date and no verification record, and it
# carried 0.45 of Stage 5, which is 9% of the final score on every programme.
#
# It was never visa information. It was a country-level opinion about how hard
# a visa is to get, expressed to two significant figures. There is no published
# index these numbers correspond to, so they could not be sourced after the
# fact — and a product whose claim is that every statement carries its source
# cannot keep its single largest unsourced input because removing it is
# inconvenient. For a Turkish student applying to Germany, a wrong signal about
# visa odds is the most damaging thing this engine could emit.
#
# Stage 5's remaining weight is redistributed over the two components that do
# have published sources behind them: the financial proof a residence permit
# requires, and the post-study work window. Both keep their original ratio
# (0.25 : 0.30 → 0.45 : 0.55).
#
# What the product may still say about entry: diploma recognition, with its
# source, and the sum a student must prove, labelled Inferred. Nothing about
# visa approval. See docs/psychometric-findings-log.md Part 17.

EU_COUNTRIES = {"Germany", "France", "Netherlands", "Italy", "Belgium",
                "Austria", "Denmark", "Finland", "Sweden", "Spain"}


def _stage5_country_match(student: StudentVectorInput, prog: dict, is_eu: bool) -> float:
    """Stage 5: Country Match (0–100) — financial proof and post-study work.

    Visa difficulty used to be 45% of this stage. It was unsourced and is gone
    (F34); the note above VISA_DIFFICULTY's old home explains why.
    """
    country    = prog.get("country", "")

    # Financial proof — the sum a student must show to be granted residence.
    #
    # Until 16 December 2026 a country missing from SPERRKONTO_LIMITS scored
    # 100: the table holds Germany, Austria and the Netherlands, so 664 of 994
    # programmes were handed full marks on this dimension, while the 330 that
    # *are* in the table could fall to 30. The ranking inverted — a
    # budget-constrained student saw tuition-free German programmes pushed
    # below GBP 21,500 British ones, on a measure of affordability.
    #
    # The table being short is not evidence that those countries ask for
    # nothing. The UK Student visa has a maintenance requirement, Canada has
    # the GIC, Australia and the US have their own thresholds. We simply have
    # not sourced them. So an absent country is now *unknown*, scored neutral,
    # exactly as an unsourced tuition is (see tuition_unknown in Stage 3).
    #
    # Known-and-affordable still beats unknown, which is the right order: we
    # can say a student meets Germany's EUR 11,208; we cannot say anything
    # about the UK until someone sources it.
    budget_eur = (student.max_annual_budget_usd or 0.0) * 0.92
    if country not in SPERRKONTO_LIMITS:
        sperrkonto_score = 50.0
    else:
        sperrkonto_req = SPERRKONTO_LIMITS[country]
        if budget_eur < sperrkonto_req:
            sperrkonto_score = max(30.0, 80.0 * (budget_eur / sperrkonto_req))
        else:
            sperrkonto_score = 100.0

    months = POST_STUDY_WORK.get(country, 0)
    if   months >= 36: post_score = 100.0
    elif months >= 24: post_score = 85.0
    elif months >= 12: post_score = 65.0
    else:              post_score = 40.0

    future_vision = student.future_vision or {}
    # Existing: stay-in-host-country penalty when PSW window is short
    if future_vision.get("stay_in_host_country") and months < 12:
        post_score = max(20.0, post_score - 20.0)
    # Sprint C: global career / international mobility → reward long-PSW countries
    if future_vision.get("global_career") or future_vision.get("international_mobility"):
        if months >= 24:
            post_score = min(100.0, post_score + 8.0)
        elif months < 12:
            post_score = max(20.0, post_score - 5.0)
    # Sprint C: research aspiration → Germany, Netherlands, Nordics are research hubs
    if future_vision.get("research"):
        if country in {"Germany", "Netherlands", "Sweden", "Finland", "Denmark"}:
            post_score = min(100.0, post_score + 5.0)
    # Sprint C: entrepreneurship → Canada, UK, USA, Netherlands have startup ecosystems
    if future_vision.get("entrepreneurship"):
        if country in {"Canada", "UK", "USA", "Netherlands"}:
            post_score = min(100.0, post_score + 5.0)

    s5 = 0.45 * sperrkonto_score + 0.55 * post_score
    return round(min(100.0, s5), 1)


# ─── Scholarship logic ─────────────────────────────────────────────────────────

def _apply_scholarships(
    student: StudentVectorInput,
    prog: dict,
    gross_tuition: float,
) -> tuple[float, list[str]]:
    net_tuition  = gross_tuition
    scholarships: list[str] = []

    has_esports     = any(t.category == "ESPORTS" for t in student.talents)
    esports_profile = next((t for t in student.talents if t.category == "ESPORTS"), None)

    for scholarship in prog.get("scholarships", []):
        # The catalogue is undergraduate-only, so a postgraduate award can
        # never apply to anything in it. Chevening, Jean Monnet, Eiffel and
        # the TEV co-funded programmes are all Master's-level; they were
        # being printed on Bachelor's cards as though the student could
        # apply. Telling a seventeen-year-old about $28,000 they are not
        # eligible for is the most expensive kind of wrong answer this
        # product can give.
        if scholarship.get("degree_level") == "POSTGRADUATE":
            continue

        stype = scholarship["type"]
        if stype == "DDP_AUTO":
            discount    = scholarship["amount_usd"]
            net_tuition = max(0.0, net_tuition - discount)
            scholarships.append(f"{scholarship['name']} (${discount:,.0f}/yr)")
        elif stype == "BILATERAL":
            scholarships.append(
                f"🏅 Başvuru gerekli: {scholarship['name']} "
                f"(up to ${scholarship['amount_usd']:,.0f}) — {scholarship.get('notes', '')}"
            )
        elif stype == "ESPORTS_MERIT" and has_esports and esports_profile:
            discount    = scholarship["amount_usd"]
            net_tuition = max(0.0, net_tuition - discount)
            scholarships.append(f"{scholarship['name']} (${discount:,.0f}/yr)")

    if prog.get("esports_active") and has_esports and esports_profile:
        rank             = esports_profile.in_game_rank or ""
        prog_esports_max = prog.get("esports_scholarship_max", 0)
        if rank in ESPORTS_ELITE_RANKS:
            award       = max(10_000.0, prog_esports_max * 0.8)
            net_tuition = max(0.0, net_tuition - award)
            scholarships.append(
                f"Varsity Esports Elite Award — {esports_profile.branch} (${award:,.0f}/yr)"
            )
        elif rank in ESPORTS_JUNIOR_RANKS:
            already = any("esports" in s.lower() for s in scholarships if not s.startswith("🏅"))
            if not already:
                award       = max(5_000.0, prog_esports_max * 0.5)
                net_tuition = max(0.0, net_tuition - award)
                scholarships.append(f"Junior Varsity Esports Award (${award:,.0f}/yr)")

    return net_tuition, scholarships


# ─── Curriculum routing hard gate ─────────────────────────────────────────────

def _curriculum_gate(
    student: StudentVectorInput,
    prog: dict,
    remediation: list[str],
) -> bool:
    """
    Apply VL-KDDE Scaffold §5 curriculum routing.
    Returns False to hard-skip the program, True to allow (with remediation notes).
    """
    country    = prog.get("country", "")
    curriculum = student.curriculum_type

    if curriculum in MESLEK_CURRICULA:
        if country == "Germany":
            has_yks = bool(student.yks_numerical_score or student.yks_equal_weight)
            if not has_yks:
                return False
            remediation.append(
                "Meslek lisesi diplomasıyla Almanya'da Studienkolleg'e başvurabilmek için "
                "YKS'den 4 yıllık üniversiteye yerleşim belgeniz olmalıdır (anabin kuralı)."
            )
        elif country == "Canada" and prog.get("is_research_university", True):
            return False   # Applied programs only for MESLEK_LISESI in Canada
        elif country == "Netherlands":
            remediation.append(
                "Nuffic meslek lisesi diplomasını Hollanda'da MBO seviye 2–3'e denk "
                "sayıyor. Ne HBO ne WO'ya doğrudan yeterli; önce MBO seviye 4 ya da "
                "bir hazırlık yılı gerekir."
            )

    if curriculum in ANADOLU_CURRICULA:
        if country == "Germany":
            lang_map_temp = {lang.language_code: lang for lang in student.languages}
            has_b1_german = (
                "DE" in lang_map_temp
                and CEFR_RANK.get(lang_map_temp["DE"].cefr_level, 0) >= CEFR_RANK["B1"]
            )
            if prog.get("language", "EN") != "DE":
                # An English-taught degree. The B1 German line below used to be
                # shown here too, which read as "you need German for this
                # English programme". What is true for every programme is that
                # the Turkish diploma alone is usually not a direct entry
                # qualification, and that most Studienkollegs teach in German
                # (DAAD, corpus/de_studienkolleg.md). Which route this
                # programme accepts is the programme's to say.
                remediation.append(
                    "Türk lise diploması Almanya'da çoğu zaman tek başına doğrudan "
                    "kabul sağlamaz. Bu İngilizce program için diplomanın nasıl "
                    "tanındığını (Studienkolleg, YKS yerleşmesi ya da başka bir yol) "
                    "programın kabul sayfasından ve uni-assist'ten doğrulayın; "
                    "Studienkolleg'lerin çoğu Almanca eğitim verir."
                )
            elif not has_b1_german:
                remediation.append(
                    "Standart Türk diploması Almanya'da Studienkolleg gerektirir. "
                    "En az B1 Almanca sertifikasına ihtiyacınız var."
                )
        elif country == "UK":
            school = student.high_school_name or ""
            tier   = student.high_school_tier or "STANDARD"
            if tier != "ELITE" and school not in UK_ELITE_SCHOOLS:
                remediation.append(
                    "Anadolu Lisesi mezunları için İngiltere'de genellikle INTO Manchester "
                    "gibi hazırlık programı önerilir. Robert College / Koç / Hisar "
                    "mezunları doğrudan başvurabilir."
                )
        elif country == "Netherlands" and prog.get("ho_type") == "WO":
            remediation.append(
                "Nuffic Türk lise diplomasını HAVO'nun üstünde, VWO'nun altında "
                "konumlandırıyor. Araştırma üniversiteleri (WO) VWO denkliği istediği "
                "için bu diploma tek başına doğrudan kabule yetmez; aynı okulun "
                "uygulamalı bilimler (HBO) programlarına doğrudan başvurulabilir."
            )

    # A diploma Nuffic does not place against VWO — an American AP track, say —
    # is not refused here, because what each WO programme accepts differs and
    # the Nuffic page does not cover it. The student is told to check.
    if (country == "Netherlands" and prog.get("ho_type") == "WO"
            and curriculum not in NL_VWO_EQUIVALENT
            and curriculum not in ANADOLU_CURRICULA
            and curriculum not in MESLEK_CURRICULA):
        remediation.append(
            "Araştırma üniversiteleri (WO) VWO denkliği istiyor. Diplomanızın "
            "denkliğini programın kendi kabul sayfasından doğrulayın."
        )

    return True


# ─── Justification narrative builder ─────────────────────────────────────────

def _build_rationale(
    student: StudentVectorInput,
    prog: dict,
    riasec_scores: dict[str, float],
    S1: float,
    S3: float,
    S4: float,
    S5: float,
    scholarships: list[str],
    net_tuition: float,
    total_annual: float,
    monthly_living: float,
    remediation: list[str],
    lang_map: dict,
    is_eu: bool,
) -> str:
    """
    Build a justification narrative traceable to assessment, profile, engine, and
    program metadata.  Answers: Why this university?  Why does it fit this student?
    Why did it rank above comparable programs?  What trade-offs exist?  What next?

    Sentence order matters — the frontend uses sentence[0] as the compact card
    one-liner (30–180 chars) and all sentences as expandable why-bullets (20–160 chars).

    Evidence gate: every sentence is emitted only when the underlying data exists.
    Generic motivational text is never generated.
    """
    sentences: list[str] = []

    # ── Evidence extraction ────────────────────────────────────────────────────
    gpa          = student.gpa_unweighted or 0.0
    prog_type    = prog.get("program_type", "")
    prog_riasec  = prog.get("primary_riasec", "")   # e.g. "IR", "SE", "EI"
    country      = prog.get("country", "")
    target_lang  = prog.get("language", "EN")
    min_cefr     = prog.get("min_language_cefr", "B2")
    city         = prog.get("city", "")
    budget       = student.max_annual_budget_usd or 0.0
    psw_months   = POST_STUDY_WORK.get(country, 0)

    # RIASEC — check both the explicit completion flag AND the sentinel value.
    # riasec_not_done is True when: (a) the explicit flag says not completed, OR
    # (b) all scores happen to be at the 50.0 sentinel (battery likely not taken).
    # This prevents placeholder RIASEC from appearing as evidence in rationale sentences.
    riasec_sentinel  = all(v == 50.0 for v in riasec_scores.values())
    riasec_not_done  = riasec_sentinel or not getattr(student, "riasec_completed", False)
    sorted_r         = sorted(RIASEC_ORDER, key=lambda c: riasec_scores.get(c, 0), reverse=True)
    top1, top2       = sorted_r[0], sorted_r[1]

    # Hexagon distance: student's top code vs program's primary code
    positions = {c: i for i, c in enumerate(RIASEC_ORDER)}

    def _hex(c1: str, c2: str) -> int:
        p1, p2 = positions.get(c1, 0), positions.get(c2, 0)
        return min(abs(p1 - p2), 6 - abs(p1 - p2))

    riasec_gap = _hex(top1, prog_riasec[0]) if (prog_riasec and not riasec_not_done) else 99

    # Career signal × program tag overlap
    motivations   = student.motivations or {}
    all_signals   = (
        [g.lower() for g in motivations.get("career_goals", [])]
        + [v.lower() for v in motivations.get("values", [])]
        + [s.lower() for s in (getattr(student, "secondary_interests", []) or [])]
    )
    prog_tags     = [t.lower() for t in prog.get("career_tags", [])]
    matched_tags  = [g for g in all_signals if any(g in t or t in g for t in prog_tags)]

    # Language gap (positive = student below requirement)
    student_cefr   = ""
    lang_gap_steps = 0
    if target_lang in lang_map:
        student_cefr   = lang_map[target_lang].cefr_level
        lang_gap_steps = CEFR_RANK.get(min_cefr, 4) - CEFR_RANK.get(student_cefr, 0)
    has_lang_gap = lang_gap_steps > 0

    # Financial
    over_budget   = max(0.0, total_annual - budget) if budget > 0 else 0.0
    within_budget = budget > 0 and total_annual <= budget
    auto_schol    = [s for s in scholarships if not s.startswith("🏅")]

    # The MPQ-40 average was computed here to gate a rationale sentence that
    # showed the student their raw score ("MPQ-40 kültürel uyum 38/100") and
    # read it as a deficit. Both the average and the sentence were removed with
    # the battery. See docs/psychometric-findings-log.md, F6 and F9b.

    # RANKING_LABELS turned `ranking_tier` into "QS top-50" / "QS top-100" and
    # three rationale sentences were gated on it, telling the student their GPA
    # "met the QS top-100 admission threshold". No QS data was ever in the
    # catalogue: ranking_tier was hand-assigned on 94 of 994 records with no
    # source and no year, and the score it fed (quality_score) was removed on
    # 16 December 2025. The sentences below keep the evidence that is real —
    # the interest-code distance, the GPA, the career-tag match — and assert
    # nothing about where the university sits in any ranking table.

    # ── Sentence 0: Why this university fits this student ──────────────────────
    # Evidence priority: RIASEC × GPA > career tags > financial
    if not riasec_not_done and riasec_gap <= 1 and gpa >= 3.0:
        sentences.append(
            f"'{top1}' ilgi kodun {prog_riasec[0]}-ağırlıklı {prog_type} programıyla "
            f"1 hexagon adımı içinde; {gpa:.1f}/4.0 GPA akademik eşiği karşılıyor."
        )
    elif not riasec_not_done and riasec_gap == 0:
        sentences.append(
            f"Baskın ilgi kodun '{top1}' bu {prog_type} programının birincil meslek "
            f"koduyla tam örtüşüyor — kariyer vektörü hizalı."
        )
    elif matched_tags:
        tag = matched_tags[0]
        sentences.append(
            f"Belirttiğin '{tag}' hedefi bu programın kariyer çıktı etiketleriyle "
            f"doğrudan örtüşüyor."
        )
    elif net_tuition == 0 and within_budget:
        sentences.append(
            f"Öğrenim ücreti sıfır ({country}); yaşam maliyetiyle yıllık toplam "
            f"${total_annual:,.0f} — bütçenin içinde kalıyor."
        )
    elif auto_schol and within_budget:
        sentences.append(
            f"{len(auto_schol)} otomatik burs net öğrenim ücretini ${net_tuition:,.0f}/yıl'a "
            f"düşürdü; toplam maliyet bütçe içinde."
        )
    elif matched_tags:
        tag = matched_tags[0]
        sentences.append(
            f"Kariyer sinyalleri '{tag}' ile bu programın mezun rotası örtüşüyor "
            f"— envanter eşleşmesi bu uyumu destekliyor."
        )
    elif not riasec_not_done and riasec_gap <= 2:
        sentences.append(
            f"RIASEC kodun '{top1}{top2}', bu {prog_type} programının beklediği "
            f"profille hexagon mesafesi {riasec_gap} — ilgi vektörü eşleşmiş."
        )
    else:
        # Fallback: explain in plain language what drove the match,
        # without exposing internal stage labels or machine-speak comparatives.
        if S3 >= S1 and S3 >= S5:
            sentences.append(
                f"{country}'deki bu {prog_type} programı; kabul eşiği, "
                f"program kalitesi ve maliyet dengesi açısından mevcut profiline "
                f"bu listedeki en yakın seçeneklerden biri."
            )
        elif S5 >= S1:
            sentences.append(
                f"{country} vize koşulları ve mezuniyet sonrası çalışma imkânları "
                f"bu programın öne çıkmasını sağlayan temel etken."
            )
        else:
            # S1 nominally highest but RIASEC/tags gave no signal — be transparent
            sentences.append(
                f"Kariyer envanteri tamamlandığında bu {prog_type} programının "
                f"uyumu daha net ortaya çıkacak — şu anda üniversite ve ülke "
                f"profili ({max(S3, S5):.0f}/100) bu öneriyi destekliyor."
            )

    # ── Sentence 1: Why it ranked above comparable programs ────────────────────
    # Identify the dominant stage and explain the mechanism, not just the number
    stage_vals = {"S1": S1, "S3": S3, "S4": S4, "S5": S5}
    dominant   = max(stage_vals, key=lambda k: stage_vals[k])
    dom_val    = stage_vals[dominant]

    rank_sent = ""
    if dominant == "S5" and dom_val >= 75:
        if is_eu and country in EU_COUNTRIES:
            rank_sent = (
                f"AB pasaportu {country}'de yurt içi öğrenci statüsü sağlıyor "
                f"— bu listedeki programların çoğu bu avantaja sahip değil."
            )
        elif psw_months >= 24:
            rank_sent = (
                f"{country} {psw_months} aylık mezuniyet sonrası çalışma vizesi sunuyor "
                f"— bu listedeki ortalamanın üzerinde."
            )
        elif dom_val >= 78:
            rank_sent = (
                f"{country} vize erişilebilirliği ve çalışma izni kuralları "
                f"Türk pasaportunla güçlü uyum içinde."
            )
    elif dominant == "S5" and dom_val >= 60:
        # Lower-tier: still explain the country mechanism without opaque score labels
        if psw_months >= 12:
            rank_sent = (
                f"{country} {psw_months} aylık mezuniyet sonrası çalışma imkânı "
                f"sunuyor — ülke uyumu sıralama pozisyonunu etkileyen etken."
            )
        else:
            rank_sent = (
                f"{country} için vize ve yerleşim koşulları bu listedeki "
                f"alternatiflere kıyasla uygun — ülke profili öne çıkaran etken."
            )
    elif dominant == "S3" and dom_val >= 75:
        if net_tuition == 0:
            rank_sent = (
                f"Ücretsiz öğrenim ve ${monthly_living:,.0f}/ay yaşam maliyeti "
                f"bu programın finansal açıdan öne çıkmasını sağlayan iki etken."
            )
        else:
            rank_sent = (
                f"Kabul eşiği, finansal erişim ve kültürel uyum birlikte "
                f"bu programı benzer alternatifler arasında öne çıkarıyor."
            )
    elif dominant == "S3" and dom_val >= 60:
        # Lower-tier S3 explanation without score label
        if net_tuition == 0:
            rank_sent = (
                f"Ücretsiz öğrenim bu programın finansal erişim açısından "
                f"sıralamada bu konumda olmasını sağlayan temel etken."
            )
        else:
            rank_sent = (
                f"Kabul koşulları, maliyet dengesi ve program kalitesi "
                f"bu programın sıralamada bu konumda olmasını belirleyen etken."
            )
    elif dominant == "S1" and dom_val >= 75 and not riasec_not_done:
        rank_sent = (
            f"RIASEC profil, motivasyon sinyalleri ve {prog_type} sektör talebi "
            f"kariyer uyumunu bu listedeki alternatiflerden yüksek tutuyor."
        )
    elif dominant == "S1" and dom_val >= 60 and not riasec_not_done:
        rank_sent = (
            f"Kariyer profili bu {prog_type} programının odağıyla uyumlu "
            f"— bu benzerlik sıralamayı etkileyen etken."
        )
    elif dominant == "S4" and dom_val >= 75:
        rank_sent = (
            f"{city} yaşam maliyeti, güvenlik ve iklim koşulları "
            f"bu programın şehir uyumunu bu listedeki alternatiflerden yükseğe taşıyor."
        )
    elif dominant == "S4" and dom_val >= 60:
        rank_sent = (
            f"{city} yaşam koşulları profil tercihlerinle örtüşüyor "
            f"— şehir uyumu sıralama pozisyonunu etkileyen etken."
        )

    if rank_sent:
        sentences.append(rank_sent)

    # ── Sentence 2: Primary trade-off (single most impactful) ──────────────────
    if has_lang_gap:
        sentences.append(
            f"Dil kısıtı: {min_cefr} {target_lang} gerekiyor, "
            f"şu anki seviyen {student_cefr} ({lang_gap_steps} CEFR basamak eksik)."
        )
    elif over_budget > 500:
        sentences.append(
            f"Maliyet kısıtı: yıllık tahmini ${total_annual:,.0f}, "
            f"bütçeyi ${over_budget:,.0f} aşıyor."
        )

    # ── Sentence 3: Single concrete next step ──────────────────────────────────
    if remediation:
        step = remediation[0]
        # Cap to bullet length limit
        step_short = step if len(step) <= 135 else step[:130].rsplit(" ", 1)[0] + "…"
        sentences.append(f"Öncelikli adım: {step_short}")
    elif within_budget and not has_lang_gap:
        sentences.append(
            "Tüm gereksinimler mevcut profille karşılanmış — başvuruya doğrudan geçilebilir."
        )

    # ── Sentence 4: Academic evidence — subject grades or standardized tests ───
    # Evidence-gated: emitted only when the student has entered real scores.
    subject_grades_r = student.subject_grades or {}
    std_tests_r      = student.standardized_tests or {}
    _PROG_SUBJ_R: dict[str, set[str]] = {
        "Engineering":      {"Math", "Physics"},
        "Computer Science": {"Math", "Computer Science"},
        "Data Science":     {"Math"},
        "Mathematics":      {"Math"},
        "Natural Sciences": {"Physics", "Chemistry", "Biology"},
        "Medicine":         {"Biology", "Chemistry"},
        "Business":         {"Math", "Economics"},
        "Law":              {"Social Sciences", "Turkish Literature"},
    }
    relevant_r   = _PROG_SUBJ_R.get(prog_type, set())
    strong_subj  = sorted(s for s in relevant_r if subject_grades_r.get(s, 0) >= 85)
    if strong_subj:
        subj_str = " ve ".join(strong_subj)
        sentences.append(
            f"{subj_str} ders notu {prog_type} programının gerektirdiği akademik güçlü yönü "
            f"doğruluyor — kabul olasılığı tahmini bu puanlara dayanıyor."
        )
    elif std_tests_r:
        _sat_r = float(std_tests_r.get("SAT") or 0)
        _act_r = float(std_tests_r.get("ACT") or 0)
        _ib_r  = float(std_tests_r.get("IB")  or 0)
        if _sat_r >= 1300:
            sentences.append(
                f"SAT {_sat_r:.0f} bu programın beklediği akademik seviyeyle örtüşüyor "
                f"— kabul olasılığı tahmini bu puana dayanıyor."
            )
        elif _act_r >= 27:
            sentences.append(
                f"ACT {_act_r:.0f} bu programa başvuru için güçlü akademik kanıt sağlıyor."
            )
        elif _ib_r >= 30:
            sentences.append(
                f"IB diploma puanın ({_ib_r:.0f}/45) {prog_type} programı için "
                f"akademik hazırlığı doğruluyor."
            )

    # ── Sentence 5: Future vision alignment ────────────────────────────────────
    future_vision_r = student.future_vision or {}
    _psw_r = POST_STUDY_WORK.get(country, 0)
    fv_sent = ""
    if future_vision_r.get("global_career") or future_vision_r.get("international_mobility"):
        if _psw_r >= 24:
            fv_sent = (
                f"Uluslararası kariyer hedefin {country}'nin {_psw_r} aylık mezuniyet sonrası "
                f"çalışma viziyle örtüşüyor — uzun vadeli küresel mobilite sağlıyor."
            )
    elif future_vision_r.get("research"):
        if country in {"Germany", "Netherlands", "Sweden", "Finland", "Denmark"}:
            fv_sent = (
                f"Araştırma hedefin {country}'nin güçlü akademik araştırma ekosistemiyle "
                f"örtüşüyor."
            )
    elif future_vision_r.get("entrepreneurship"):
        if country in {"Canada", "UK", "USA", "Netherlands"}:
            fv_sent = (
                f"Girişimcilik hedefin {country}'nin aktif startup ekosistemiyle örtüşüyor."
            )
    elif future_vision_r.get("work_life_balance") and S4 >= 70:
        fv_sent = (
            f"İş-yaşam dengesi önceliklendirmen ve S4 şehir skoru ({S4:.0f}/100) "
            f"bu lokasyonun tercihlerinle örtüştüğünü gösteriyor."
        )
    if fv_sent:
        sentences.append(fv_sent)

    # ── Sentence 6: Secondary interest as match differentiator ─────────────────
    # Fires only when secondary interests drive the match but primary signals don't —
    # surfacing "exploration" recommendations the student might otherwise miss.
    sec_interests_r  = [s.lower() for s in (getattr(student, "secondary_interests", []) or [])]
    primary_signals_r = (
        [g.lower() for g in motivations.get("career_goals", [])]
        + [v.lower() for v in motivations.get("values", [])]
    )
    prog_tags_r = [t.lower() for t in prog.get("career_tags", [])]
    sec_matched = [s for s in sec_interests_r if any(s in t or t in s for t in prog_tags_r)]
    pri_matched = [g for g in primary_signals_r if any(g in t or t in g for t in prog_tags_r)]
    if sec_matched and not pri_matched:
        tag_r = sec_matched[0]
        sentences.append(
            f"İkincil ilgi alanın '{tag_r}' bu programın kariyer çıktılarıyla örtüşüyor "
            f"— keşif amaçlı bir alternatif olarak öne çıkıyor."
        )

    # Join as sentences (frontend splits on `. ` boundary)
    return "  ".join(s.rstrip(".") + "." for s in sentences if s.strip())


# ─── Main matching engine ─────────────────────────────────────────────────────

def _prior_application_status(student: StudentVectorInput, prog: dict) -> str:
    """
    Check if this program's university appears in the student's prior applications.
    Returns "REJECTED" | "ACCEPTED" | "PENDING" | "NONE".
    Matching is case-insensitive substring: "TUM" matches "Technical University of Munich (TUM)".
    """
    apps = getattr(student, "prior_applications", None) or []
    uni_name = prog.get("university", "").lower()
    prog_name = prog.get("program", "").lower()

    for app in apps:
        app_uni  = (app.get("university_name") or "").lower()
        app_prog = (app.get("program_name") or "").lower()
        status   = (app.get("status") or "NONE").upper()

        if not app_uni:
            continue

        # Match if stored name appears in program name or vice versa
        uni_match = app_uni in uni_name or uni_name in app_uni
        # Program match is optional — if not stored we match on university alone
        prog_match = (not app_prog) or (app_prog in prog_name or prog_name in app_prog)

        if uni_match and prog_match:
            return status

    return "NONE"


def _prior_application_patterns(student: StudentVectorInput) -> list[str]:
    """
    Detect strategic patterns in the student's prior application history.
    Returns advisory notes added to remediation_steps in the explanation layer.
    NEVER modifies any matching score — guidance only.
    """
    apps = getattr(student, "prior_applications", None) or []
    if not apps:
        return []

    notes: list[str] = []
    rejections = [a for a in apps if (a.get("status") or "").upper() == "REJECTED"]
    pending    = [a for a in apps if (a.get("status") or "").upper() == "PENDING"]

    if len(rejections) >= 2:
        notes.append(
            "Başvuru geçmişin yüksek rekabetli programlara yoğunlaştığını gösteriyor. "
            "Bölgesel lider veya TOP_200 üniversiteleri portföye eklemek başarı olasılığını "
            "dengeleyebilir."
        )

    if pending:
        pend_names = " / ".join(a.get("university_name", "?") for a in pending[:2])
        notes.append(
            f"Sonuç bekleyen başvuruların var ({pend_names}). "
            "Bu üniversitelerden yanıt gelmeden son kararı ertelemen önerilir."
        )

    return notes


def _compute_confidence(student: StudentVectorInput, prog: dict) -> float:
    """
    Compute a 0.0–1.0 confidence score for a given student×program match.
    Higher confidence = more real evidence present to compute the match scores.
    Missing signals reduce confidence without penalising match ranking.
    """
    conf = 0.15  # base: demographics, citizenship, and budget are always present

    # Assessment batteries — each completed battery adds strong signal.
    # The MPQ-40 used to contribute 0.08 here. It was retired (see
    # docs/psychometric-findings-log.md, F9b), and its share was redistributed
    # across the two remaining batteries rather than dropped: otherwise every
    # student's confidence would have fallen by 0.08 overnight for no reason
    # connected to their own data. RIASEC keeps the larger share because it
    # carries more of the matching work.
    if getattr(student, "riasec_completed", False): conf += 0.16
    if getattr(student, "offpp_completed",  False): conf += 0.12

    # Academic evidence
    if (student.gpa_unweighted or 0.0) > 0.0: conf += 0.10
    if student.subject_grades:                 conf += 0.06
    if student.standardized_tests:             conf += 0.06

    # Profile depth signals
    if student.languages:                                   conf += 0.06
    if student.motivations:                                 conf += 0.05
    if student.future_vision:                               conf += 0.05
    if student.lifestyle:                                   conf += 0.04
    if getattr(student, "secondary_interests", None):       conf += 0.04
    if getattr(student, "prior_applications", None):        conf += 0.03

    # Program-specific: confirmed language sufficiency adds local precision
    _lmap = {lang.language_code: lang for lang in student.languages}
    _tlang = prog.get("language", "EN")
    _mcefr = prog.get("min_language_cefr", "B2")
    if _tlang in _lmap:
        _gap = (CEFR_RANK.get(_lmap[_tlang].cefr_level, 0)
                - CEFR_RANK.get(_mcefr, 4))
        if _gap >= 0:
            conf += 0.04  # language confirmed sufficient for this specific program

    return round(min(1.0, conf), 2)


# ─── Sprint D: Explanation Layer & Decision Transparency ─────────────────────


def _confidence_label(conf: float) -> str:
    """Map 0.0–1.0 confidence to Turkish display tier (single source)."""
    if conf >= 0.85: return "Çok Yüksek"
    if conf >= 0.70: return "Yüksek"
    if conf >= 0.50: return "Orta"
    if conf >= 0.30: return "Düşük"
    return "Çok Düşük"


def _confidence_reasons(student: StudentVectorInput, prog: dict) -> list[str]:
    """
    Return missing-evidence bullets explaining why confidence is at its current level.

    Single source of truth consumed by:
      • Recommendation cards
      • Decision Lab
      • Comparison tables
      • Premium PDF report
      • Opportunity Simulation

    Each bullet identifies the exact missing signal and its scoring impact,
    so the student knows precisely how to raise confidence.
    """
    reasons: list[str] = []
    if not getattr(student, "riasec_completed", False):
        reasons.append(
            "Kariyer ilgi envanteri (RIASEC) tamamlanmadı — "
            "S1 kariyer uyumu nötr değerde (50/100) kalıyor."
        )
    if not getattr(student, "offpp_completed", False):
        reasons.append(
            "Kişilik değerlendirmesi (OFFPP) tamamlanmadı — "
            "S1 kişilik bileşeni varsayılan değerde."
        )
    # The MPQ-40 caveat was removed with the battery itself. Left in place it
    # would have fired for every single student — nobody can complete a battery
    # that is no longer offered — telling each of them that a test they were
    # never shown was missing. See docs/psychometric-findings-log.md, F9b.
    if (student.gpa_unweighted or 0.0) == 0.0:
        reasons.append(
            "GPA girilmedi — S1 beceri ve S3 kabul bileşenleri nötr değerde."
        )
    if not student.subject_grades:
        reasons.append(
            "Ders notları eklenmedi — akademik kanıt eksik, kabul tahmini daha geniş aralıklı."
        )
    if not student.standardized_tests:
        reasons.append(
            "Standart sınav sonucu (SAT/IB/A-Level) eklenmedi — S3 kabul tahmini daha az kesin."
        )
    _lmap = {lang.language_code: lang for lang in student.languages}
    _tlang = prog.get("language", "EN")
    if _tlang not in _lmap:
        reasons.append(
            f"Eğitim dili {_tlang} için seviye girilmedi — "
            f"dil uyum bileşeni olumsuz varsayılan aldı."
        )
    if not student.motivations:
        reasons.append(
            "Kariyer hedefleri / değerler belirtilmedi — S1 motivasyon bileşeni varsayılan (65/100)."
        )
    if not student.future_vision:
        reasons.append(
            "Gelecek vizyonu belirtilmedi — S4 ve S5 kişiselleştirilemiyor."
        )
    return reasons


def _portfolio_action(
    student: StudentVectorInput,
    prog: dict,
    lang_map: dict,
    has_lang_gap: bool,
    lang_gap_steps: int,
    min_cefr: str,
    target_lang: str,
    over_budget: float,
    requires_portfolio: bool,
) -> dict:
    """
    Generate one primary strategic action for this programme.

    Priority waterfall (first matching condition wins):
      1. Language barrier — always the hardest blocking constraint
      2. Portfolio required — mandatory deliverable, early preparation needed
      3. Significant budget overrun — financial access constraint
      4. No standardised test — admission certainty booster
      5. No subject grades — easy profile completion with scoring impact
      6. RIASEC not completed — major confidence and S1 signal
      7. OFFPP not completed — secondary confidence signal
      8. No future vision — quick personalisation of S4/S5
      9. Everything covered — ready to apply

    Returns a dict matching the PortfolioAction TypeScript interface.
    """
    prog_type = prog.get("program_type", "")

    # 1. Language barrier
    if has_lang_gap:
        difficulty  = "hard"   if lang_gap_steps >= 2 else "medium"
        duration    = "12-18 ay" if lang_gap_steps >= 2 else "6-12 ay"
        return {
            "action": f"Dil seviyeni {target_lang} {min_cefr} düzeyine yükselt",
            "category": "language",
            "priority": "high",
            "difficulty": difficulty,
            "estimated_duration": duration,
            "expected_impact": (
                f"S3 dil bileşeni +15-20 puan; "
                f"{lang_gap_steps} CEFR basamak engeli kaldırılır"
            ),
            "affected_dimensions": ["S3 Kabul Olasılığı", "S3 CEFR Uyumu"],
        }

    # 2. Portfolio required by programme
    if requires_portfolio:
        return {
            "action": "Portfolyo hazırla ve akademik çalışma örnekleri derle",
            "category": "application",
            "priority": "high",
            "difficulty": "hard",
            "estimated_duration": "2-4 ay",
            "expected_impact": "Başvuru için zorunlu koşul — eksikliği doğrudan redde yol açar",
            "affected_dimensions": ["Başvuru Uygunluğu"],
        }

    # 3. Significant budget overrun
    if over_budget > 5000:
        return {
            "action": "Burs ve finansal destek seçeneklerini araştır",
            "category": "financial",
            "priority": "high",
            "difficulty": "medium",
            "estimated_duration": "1-3 ay",
            "expected_impact": (
                f"Net ücret ${over_budget:,.0f} azalırsa S3 finansal uyum "
                f"+5-15 puan; başvuru erişilebilir olur"
            ),
            "affected_dimensions": ["S3 Finansal Uyum"],
        }

    # 4. No standardised test
    if not student.standardized_tests:
        _prog_tests: dict[str, str] = {
            "Engineering":      "SAT / A-Level Matematik",
            "Computer Science": "SAT / A-Level",
            "Business":         "SAT / GMAT hazırlığı",
            "Medicine":         "BMAT / SAT",
            "Natural Sciences":  "SAT / IB",
            "Data Science":     "SAT / A-Level Matematik",
        }
        test_rec = _prog_tests.get(prog_type, "SAT, IB veya A-Level")
        return {
            "action": f"Standart sınav hazırlığı başlat ({test_rec})",
            "category": "academic",
            "priority": "medium",
            "difficulty": "medium",
            "estimated_duration": "3-6 ay",
            "expected_impact": (
                "S3 kabul olasılığı +4-10 puan; "
                "burs başvurularını güçlendirir"
            ),
            "affected_dimensions": ["S3 Kabul Olasılığı"],
        }

    # 5. No subject grades
    if not student.subject_grades:
        return {
            "action": "Transkriptini profile ekle (ders bazında notlar)",
            "category": "profile",
            "priority": "medium",
            "difficulty": "easy",
            "estimated_duration": "5 dakika",
            "expected_impact": (
                "S1 ve S3 akademik bileşenler gerçek veriye dayanır; "
                "güven skoru +0.06"
            ),
            "affected_dimensions": ["S1 Beceriler", "S3 Kabul Olasılığı", "Güven Skoru"],
        }

    # 6. RIASEC not completed
    if not getattr(student, "riasec_completed", False):
        return {
            "action": "Kariyer ilgi envanterini (RIASEC, ~15 dk) tamamla",
            "category": "assessment",
            "priority": "medium",
            "difficulty": "easy",
            "estimated_duration": "15 dakika",
            "expected_impact": (
                "S1 kariyer uyumu aktif olur; "
                "güven skoru +0.12"
            ),
            "affected_dimensions": ["S1 Kariyer Uyumu", "Güven Skoru"],
        }

    # 7. OFFPP not completed
    if not getattr(student, "offpp_completed", False):
        return {
            "action": "Kişilik değerlendirmesini (OFFPP, ~20 dk) tamamla",
            "category": "assessment",
            "priority": "low",
            "difficulty": "easy",
            "estimated_duration": "20 dakika",
            "expected_impact": (
                "S1 kişilik bileşeni aktif olur; "
                "güven skoru +0.08"
            ),
            "affected_dimensions": ["S1 Kişilik Uyumu", "Güven Skoru"],
        }

    # 8. No future vision declared
    if not student.future_vision:
        return {
            "action": "Gelecek vizyonu formunu doldur",
            "category": "profile",
            "priority": "low",
            "difficulty": "easy",
            "estimated_duration": "5 dakika",
            "expected_impact": (
                "S4 ve S5 kişiselleşir; "
                "ülke ve şehir önerileri uzun vadeli hedeflere göre ayarlanır"
            ),
            "affected_dimensions": ["S4 Şehir Uyumu", "S5 Ülke Uyumu"],
        }

    # 9. Everything covered — ready to apply
    return {
        "action": "Başvuruya hazırsın — doğrudan başvur",
        "category": "application",
        "priority": "high",
        "difficulty": "easy",
        "estimated_duration": "2-4 hafta",
        "expected_impact": "Kabul alındığında program aktif olur",
        "affected_dimensions": [],
    }


def _comparison_vs_top(
    my_stages: dict[str, float],
    top_stages: dict[str, float],
    my_prog: dict,
    top_prog: dict,
    student: StudentVectorInput,
    my_net_tuition: float,
    top_net_tuition: float,
) -> str:
    """
    Generate a deterministic, dimension-referenced explanation of why this result
    ranks below #1.  The sentence references real S1–S5 values and programme metadata.

    Returns empty string when:
      • This IS #1 (total weighted gap ≤ 0.05)
      • Stage scores are tied

    Logic:
      1. Compute weighted gap per stage: delta * weight
      2. Identify dominant gap dimension
      3. Emit one targeted sentence that names the specific sub-factor responsible
         (language requirement, quality delta, PSW months, budget gap, RIASEC gap, etc.)
    """
    gap_s1 = (top_stages.get("S1", 0) - my_stages.get("S1", 0)) * W_S1
    gap_s3 = (top_stages.get("S3", 0) - my_stages.get("S3", 0)) * W_S3
    gap_s4 = (top_stages.get("S4", 0) - my_stages.get("S4", 0)) * W_S4
    gap_s5 = (top_stages.get("S5", 0) - my_stages.get("S5", 0)) * W_S5

    total_gap = gap_s1 + gap_s3 + gap_s4 + gap_s5
    if total_gap <= 0.05:
        return ""

    gaps = {"S1": gap_s1, "S3": gap_s3, "S4": gap_s4, "S5": gap_s5}
    dominant = max(gaps, key=lambda k: gaps[k])

    my_country   = my_prog.get("country", "")
    top_country  = top_prog.get("country", "")
    my_lang      = my_prog.get("language", "EN")
    my_min_cefr  = my_prog.get("min_language_cefr", "B2")
    my_prog_type = my_prog.get("program_type", "")
    my_city      = my_prog.get("city", "")
    my_psw       = POST_STUDY_WORK.get(my_country, 0)
    top_psw      = POST_STUDY_WORK.get(top_country, 0)

    lang_map  = {l.language_code: l for l in student.languages}
    has_lang_gap = False
    if my_lang in lang_map:
        s_rank   = CEFR_RANK.get(lang_map[my_lang].cefr_level, 0)
        min_rank = CEFR_RANK.get(my_min_cefr, 4)
        has_lang_gap = s_rank < min_rank

    my_s1  = my_stages.get("S1", 0)
    my_s3  = my_stages.get("S3", 0)
    my_s4  = my_stages.get("S4", 0)
    my_s5  = my_stages.get("S5", 0)
    top_s1 = top_stages.get("S1", 0)
    top_s3 = top_stages.get("S3", 0)
    top_s5 = top_stages.get("S5", 0)
    top_s4 = top_stages.get("S4", 0)

    if dominant == "S3":
        if has_lang_gap:
            return (
                f"Dil gereksinimi ({my_lang} {my_min_cefr}) kabul olasılığını aşağı çekiyor "
                f"— 1. sıradan {top_s3 - my_s3:.0f} puanlık üniversite uyumu farkının kaynağı bu."
            )
        elif my_net_tuition > top_net_tuition + 3000:
            diff = my_net_tuition - top_net_tuition
            return (
                f"Net öğrenim ücreti 1. sıradan ${diff:,.0f} daha yüksek "
                f"— finansal erişim farkı sıralamayı belirliyor."
            )
        else:
            return (
                f"Akademik uyum, finansal erişim ve kültürel uyum birlikte "
                f"bu programı 1. sıradan {top_s3 - my_s3:.0f} puan geride tutuyor."
            )

    elif dominant == "S5":
        if top_psw > my_psw:
            return (
                f"1. sıranın ülkesi {top_country} {top_psw} ay mezuniyet sonrası çalışma "
                f"imkânı sunuyor; {my_country} {my_psw} ay — bu fark ülke uyumunu etkiliyor."
            )
        else:
            return (
                f"{my_country} vize erişilebilirliği veya yerleşim koşulları 1. sıranın "
                f"gerisinde — ülke uyumu farkı {top_s5 - my_s5:.0f} puan."
            )

    elif dominant == "S1":
        riasec_vals = {
            "R": student.realistic, "I": student.investigative, "A": student.artistic,
            "S": student.social,    "E": student.enterprising,  "C": student.conventional,
        }
        riasec_sentinel = all(v == 50.0 for v in riasec_vals.values())
        if riasec_sentinel or not getattr(student, "riasec_completed", False):
            return (
                f"Kariyer ilgi envanteri tamamlanmadığından kariyer uyumu varsayılan değerde "
                f"— envanter tamamlanırsa 1. sıra ile {top_s1 - my_s1:.0f} puanlık fark kapanabilir."
            )
        else:
            return (
                f"Bu {my_prog_type} programıyla kariyer vektörü 1. sıradan daha az hizalı "
                f"— fark {top_s1 - my_s1:.0f} puan."
            )

    else:  # S4
        return (
            f"Şehir uyum skoru (S4: {my_s4:.0f}/100) 1. sıranın "
            f"{top_s4 - my_s4:.0f} puan gerisinde — {my_city}'nin yaşam "
            f"maliyeti, güvenlik veya iklim koşulları fark yaratıyor."
        )


def _no_matches_rationale(
    student: StudentVectorInput,
    lang_map: dict,
    ineligible_count: int,
    blocked_by_lang: int,
    blocked_by_curriculum: int,
    blocked_by_rejection: int,
) -> dict:
    """
    Produce a deterministic diagnostic when zero eligible programmes exist.

    Every factor and improvement is traced to actual profile fields or
    curriculum routing rules.  Generic motivational text is never produced.

    Parameters track counts gathered during the eligibility gate loop.
    """
    factors: list[str] = []
    improvements: list[dict] = []

    # 1. Rejection gate (prior applications)
    if blocked_by_rejection > 0:
        factors.append(
            f"Daha önce başvurulan ve reddedilen {blocked_by_rejection} program "
            f"otomatik olarak dışlandı."
        )

    # 2. Language gate
    if blocked_by_lang > 0:
        factors.append(
            f"Eğitim dili için yeterli CEFR seviyesi olmadığından "
            f"{blocked_by_lang} program elendi."
        )
        improvements.append({
            "action": "Eğitim dili yeterliliğini profilde güncelle veya dil kursuna başla",
            "expected_score_increase": 0.0,
            "expected_new_matches": blocked_by_lang,
            "difficulty": "medium",
            "duration": "6-12 ay",
        })

    # 3. Curriculum gate
    if blocked_by_curriculum > 0:
        curriculum = student.curriculum_type
        if curriculum in MESLEK_CURRICULA:
            factors.append(
                "Meslek lisesi müfredatı (MESLEK_LİSESİ) bazı ülkelerde "
                "doğrudan üniversite girişini engelliyor."
            )
            improvements.append({
                "action": (
                    "YKS Yerleştirme Belgesi hazırla veya ön yükseköğretim / "
                    "temel yıl programlarını araştır"
                ),
                "expected_score_increase": 0.0,
                "expected_new_matches": blocked_by_curriculum,
                "difficulty": "hard",
                "duration": "6-12 ay",
            })
        else:
            factors.append(
                f"Müfredat yönlendirme kuralları {blocked_by_curriculum} programı "
                f"kapsam dışına çıkardı."
            )

    # 4. Profile incompleteness (no language data at all)
    if not student.languages:
        factors.append("Hiç dil yeterlilik bilgisi girilmedi — dil eşleşmesi yapılamıyor.")
        improvements.append({
            "action": "Dil yeterlilik bilgilerini profile ekle (CEFR seviyesi)",
            "expected_score_increase": 15.0,
            "expected_new_matches": 10,
            "difficulty": "easy",
            "duration": "5 dakika",
        })

    # 5. GPA constraint
    gpa = student.gpa_unweighted or 0.0
    if 0.0 < gpa < 2.5:
        factors.append(
            f"GPA {gpa:.1f}/4.0 birçok programın minimum giriş eşiğinin altında."
        )
        improvements.append({
            "action": "Hazırlık veya temel yıl programlarını değerlendir",
            "expected_score_increase": 8.0,
            "expected_new_matches": 6,
            "difficulty": "hard",
            "duration": "6-12 ay",
        })

    # Fallback when no specific factor was identified
    if not factors:
        factors.append(
            "Mevcut profil ve başvuru geçmişine göre uygun program bulunamadı."
        )
        improvements.append({
            "action": "Profili tamamla: dil, GPA ve müfredat bilgilerini gir",
            "expected_score_increase": 20.0,
            "expected_new_matches": 15,
            "difficulty": "easy",
            "duration": "10 dakika",
        })

    return {
        "message": (
            "Mevcut profille eşleşen program bulunamadı. "
            "Aşağıdaki adımlar tavsiye kümesini genişletebilir."
        ),
        "primary_factors": factors,
        "top_improvements": improvements[:3],
    }


async def run_matching(student: StudentVectorInput) -> MatchResponse:
    programs = _load_programs()

    # One subject vocabulary from here on — see _SUBJECT_ALIASES.
    if student.subject_grades:
        student = student.model_copy(
            update={"subject_grades": canonical_subject_grades(student.subject_grades)})

    lang_map = {lang.language_code: lang for lang in student.languages}
    riasec_scores = {
        "R": student.realistic,    "I": student.investigative,
        "A": student.artistic,     "S": student.social,
        "E": student.enterprising, "C": student.conventional,
    }
    is_eu = (
        student.primary_citizenship in EU_CITIZENSHIPS
        or (student.dual_citizenship or "") in EU_CITIZENSHIPS
    )

    results:      list[ProgramMatchResult] = []
    result_progs: list[dict] = []  # parallel list: prog dict for each result (Sprint D)
    ineligible    = 0

    # Sprint D: gate counters for no_matches_rationale diagnostic
    _blocked_by_rejection  = 0
    _blocked_by_lang       = 0
    _blocked_by_curriculum = 0
    _blocked_by_vocation   = 0

    # Prior application strategic patterns — computed once per student, injected
    # into each eligible program's remediation_steps as advisory guidance.
    prior_patterns = _prior_application_patterns(student)

    # ── Pre-compute hard exclusion / preference sets from lifestyle ───────────
    _lifestyle     = student.lifestyle or {}
    _excluded_raw  = _lifestyle.get("excluded_countries") or []
    _preferred_raw = _lifestyle.get("preferred_countries") or []
    # Normalise + translate Turkish → English ("Italya" → "italy", "Italy" → "italy")
    excluded_countries  = {_normalize_country(c) for c in _excluded_raw if c.strip()}
    preferred_countries = {_normalize_country(c) for c in _preferred_raw if c.strip()}

    for prog in programs:
        remediation: list[str] = []
        target_lang = prog.get("language", "EN")
        country     = prog.get("country", "")

        # ── Hard gate: excluded countries ─────────────────────────────────────
        if excluded_countries and _normalize_country(country) in excluded_countries:
            ineligible += 1
            continue

        # ── Hard gate: prior application — skip rejected programs ─────────────
        app_status = _prior_application_status(student, prog)
        if app_status == "REJECTED":
            ineligible += 1
            _blocked_by_rejection += 1
            continue

        # Strategic advice from prior application history (non-score, guidance only)
        if prior_patterns and app_status == "NONE":
            remediation.extend(prior_patterns)

        # ── Hard gate: curriculum routing ─────────────────────────────────────
        if not _curriculum_gate(student, prog, remediation):
            ineligible += 1
            _blocked_by_curriculum += 1
            continue

        # ── Hard gate: confessional training ──────────────────────────────────
        #
        # A handful of degrees train for a ministry and normally require
        # membership of that church to enter. We do not know a student's
        # religion, we do not ask, and we will not infer it: under GDPR
        # Article 9 it is special-category data, and inferring it from a
        # passport or a school would be the same collection by other means —
        # a Muslim student may come from an Italian lycée, a Christian one
        # from Istanbul.
        #
        # So the exclusion is uniform. These programmes are out of the default
        # ranked lists for every student, because of a condition the programme
        # sets on entry, not because of anything we believe about the person
        # reading the screen. They stay in the catalogue and stay findable.
        #
        # Recommending Protestant Theology to a Turkish seventeen-year-old is
        # not a small ranking error. It is the kind of result that ends a
        # product's credibility in its own market, and it happened in testing
        # on 16 December before this gate existed.
        #
        # The academic study of religion is not affected: Religious Studies,
        # Islamic Studies, Arabic Studies and Oriental Studies carry no
        # confessional entry condition and remain in the lists.
        if prog.get("vocational_track") == "confessional":
            ineligible += 1
            _blocked_by_vocation += 1
            continue

        # ── Hard gate: the language of instruction ────────────────────────────
        #
        # Until 16 December 2026 this gate fired for German only. Every other
        # language passed: a student with no French at all was shown Sciences
        # Po Paris among her five recommended programmes, and nothing in the
        # ranking stopped it — the language term is a penalty of at most 20
        # points on one component, which is about four points of the final
        # score and never enough to remove a programme from a list.
        #
        # A three-year degree taught in a language the student does not speak
        # is not a weaker recommendation. It is not a recommendation. The gate
        # now applies to every language, and blocked programmes are counted so
        # the student is told how many and why rather than simply not seeing
        # them.
        #
        # Two ways through: the diploma exempts them (DSD II, Abitur, French
        # Bac — read from the school record), or the curriculum is one that
        # implies the language. Knowing the language at *any* level also
        # passes, because a gap is something a student can close before
        # entry, and the penalty above already reflects the work involved.
        # English is not carved out. It is the route most students take, so an
        # exemption here would be tempting — and it would mean recommending
        # English-taught degrees to someone who never listed English. If that
        # empties a list, the honest reading is that the profile is incomplete,
        # and the blocked-programme message says so.
        if target_lang not in lang_map:
            if (target_lang not in _exempt_language_codes(student)
                    and not (target_lang == "DE"
                             and student.curriculum_type in GERMAN_TAUGHT_CURRICULA)):
                ineligible += 1
                _blocked_by_lang += 1
                continue

        # ── Tuition: EU citizenship backdoor ──────────────────────────────────
        if country in ("Germany", "Austria") and is_eu:
            gross_tuition = prog.get("base_tuition_domestic", 0.0)
        elif country in ("Italy", "Netherlands") and is_eu:
            gross_tuition = prog.get("base_tuition_domestic",
                                     prog.get("base_tuition_international", 0.0))
        else:
            gross_tuition = prog.get("base_tuition_international") or 0.0

        # ── Scholarships ──────────────────────────────────────────────────────
        net_tuition, scholarships = _apply_scholarships(student, prog, gross_tuition)

        # ── Numbeo cost of living ─────────────────────────────────────────────
        monthly_living = await get_city_living_costs(prog["city"], prog["country"])
        total_annual   = net_tuition + (monthly_living * 12)

        # ── 5-Stage scoring ───────────────────────────────────────────────────
        S1 = _stage1_career_match(student, prog, riasec_scores)
        S2 = _stage2_major_syllabus_match(student, prog, riasec_scores)
        S3 = _stage3_university_match(
            student, prog, lang_map, is_eu, scholarships, total_annual, remediation
        )
        S4 = _stage4_city_match(student, prog, monthly_living)
        S5 = _stage5_country_match(student, prog, is_eu)

        # Preferred country bonus: student explicitly listed this country → +8 S5
        if preferred_countries and _normalize_country(country) in preferred_countries:
            S5 = min(100.0, S5 + 8.0)

        M = round(W_S1 * S1 + W_S2 * S2 + W_S3 * S3 + W_S4 * S4 + W_S5 * S5, 1)

        # ── Confidence (Sprint C — single computation) ────────────────────────
        confidence = _compute_confidence(student, prog)

        # ── Rationale ─────────────────────────────────────────────────────────
        rationale = _build_rationale(
            student=student,
            prog=prog,
            riasec_scores=riasec_scores,
            S1=S1,
            S3=S3,
            S4=S4,
            S5=S5,
            scholarships=scholarships,
            net_tuition=net_tuition,
            total_annual=total_annual,
            monthly_living=monthly_living,
            remediation=remediation,
            lang_map=lang_map,
            is_eu=is_eu,
        )

        # ── Pathway label ─────────────────────────────────────────────────────
        pathway = "Çift Diploma" if prog.get("is_dual_degree") else "Doğrudan Kayıt"
        if student.curriculum_type in ANADOLU_CURRICULA and country == "Germany":
            pathway = "Studienkolleg → Üniversite"
        elif student.curriculum_type in MESLEK_CURRICULA and country == "Germany":
            pathway = "YKS Yerleştirme + Studienkolleg"

        # ── Prior application badge ────────────────────────────────────────────
        if app_status == "ACCEPTED":
            rationale = "✅ Bu üniversiteden kabul aldın. " + rationale
        elif app_status == "PENDING":
            rationale = "⏳ Başvurun sonuç bekliyor. " + rationale

        # ── Sprint D: language gap for portfolio_action ───────────────────────
        budget          = student.max_annual_budget_usd or 0.0
        over_budget     = max(0.0, total_annual - budget) if budget > 0 else 0.0
        has_lang_gap_d  = False
        lang_gap_steps_d = 0
        min_cefr_d      = prog.get("min_language_cefr", "B2")
        if target_lang in lang_map:
            s_rank       = CEFR_RANK.get(lang_map[target_lang].cefr_level, 0)
            min_rank     = CEFR_RANK.get(min_cefr_d, 4)
            lang_gap_steps_d = max(0, min_rank - s_rank)
            has_lang_gap_d   = lang_gap_steps_d > 0
        requires_portfolio_d = "portfolio_required" in prog.get("career_tags", [])

        pa = _portfolio_action(
            student=student,
            prog=prog,
            lang_map=lang_map,
            has_lang_gap=has_lang_gap_d,
            lang_gap_steps=lang_gap_steps_d,
            min_cefr=min_cefr_d,
            target_lang=target_lang,
            over_budget=over_budget,
            requires_portfolio=requires_portfolio_d,
        )

        results.append(
            ProgramMatchResult(
                university_name=prog["university"],
                program_name=prog["program"],
                country=country,
                city=prog["city"],
                match_score=M,
                language_of_instruction=target_lang,
                language_exempt_by_school=target_lang in _exempt_language_codes(student),
                gross_tuition_usd=gross_tuition,
                net_tuition_usd=net_tuition,
                monthly_living_cost_usd=monthly_living,
                total_annual_cost_usd=total_annual,
                is_dual_degree=prog.get("is_dual_degree", False),
                pathway_type=pathway,
                scholarships_awarded=scholarships,
                match_rationale=rationale,
                remediation_steps=remediation,
                application_status=app_status,
                requires_portfolio=requires_portfolio_d,
                confidence=confidence,
                # Sprint D fields
                stage_scores={"S1": S1, "S3": S3, "S4": S4, "S5": S5},
                comparison_vs_top="",   # filled in second pass below
                portfolio_action=pa,
                confidence_label=_confidence_label(confidence),
                confidence_reasons=_confidence_reasons(student, prog),
            )
        )
        result_progs.append(prog)

    # ── Sort by composite score ────────────────────────────────────────────────
    paired = sorted(zip(results, result_progs), key=lambda x: x[0].match_score, reverse=True)
    if paired:
        results, result_progs = map(list, zip(*paired))  # type: ignore[assignment]
    else:
        results, result_progs = [], []

    # ── Sprint D: second pass — comparison_vs_top ─────────────────────────────
    # Requires sorted order; #1 is index 0. comparison_vs_top is empty for #1.
    if len(results) >= 2:
        top_stages  = results[0].stage_scores
        top_prog    = result_progs[0]
        top_tuition = results[0].net_tuition_usd
        updated: list[ProgramMatchResult] = [results[0]]   # #1 keeps empty string
        for res, prog_dict in zip(results[1:], result_progs[1:]):
            comp = _comparison_vs_top(
                my_stages=res.stage_scores,
                top_stages=top_stages,
                my_prog=prog_dict,
                top_prog=top_prog,
                student=student,
                my_net_tuition=res.net_tuition_usd,
                top_net_tuition=top_tuition,
            )
            updated.append(res.model_copy(update={"comparison_vs_top": comp}))
        results = updated

    # ── Sprint D: no_matches_rationale ────────────────────────────────────────
    no_matches: dict | None = None
    if not results:
        no_matches = _no_matches_rationale(
            student=student,
            lang_map=lang_map,
            ineligible_count=ineligible,
            blocked_by_lang=_blocked_by_lang,
            blocked_by_curriculum=_blocked_by_curriculum,
            blocked_by_rejection=_blocked_by_rejection,
        )

    from app.schemas.matching import NoMatchesRationale as _NMR  # local to avoid circular
    return MatchResponse(
        student_id=student.student_id,
        results=results,
        total_programs_evaluated=len(programs),
        eligible_count=len(results),
        ineligible_count=ineligible,
        hitl_review_available=True,
        no_matches_rationale=_NMR(**no_matches) if no_matches else None,
    )
