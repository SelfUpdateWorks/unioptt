"""Every school the profile form offers must resolve to a record in
high_schools_turkey.json, or its language exemption is silently never read
(the F41 failure mode). Added 18 Dec 2026 with the 59 fact-checked schools."""
import json
import re
from pathlib import Path

from app.services.matching import _load_high_schools, _school_key

ROOT = Path(__file__).resolve().parents[2]
FORM = ROOT / "frontend/src/app/(dashboard)/profile/page.tsx"


def _form_schools():
    text = FORM.read_text(encoding="utf-8")
    block = text[text.index("const HIGH_SCHOOLS"): text.index("];", text.index("const HIGH_SCHOOLS"))]
    return re.findall(r'\{ name: "([^"]+)", curriculum: "([A-Z0-9_]+)" \}', block)


def test_every_form_school_resolves():
    index = _load_high_schools()
    missing = [n for n, _ in _form_schools()
               if not n.startswith("Diğer") and _school_key(n) not in index]
    assert missing == []


def test_form_curriculum_matches_record():
    index = _load_high_schools()
    wrong = [(n, c, index[_school_key(n)]["curriculum_type"]) for n, c in _form_schools()
             if not n.startswith("Diğer") and index[_school_key(n)]["curriculum_type"] != c]
    assert wrong == []


def test_both_data_files_identical():
    data = ROOT / "backend/app/data"
    assert json.loads((data / "high_schools.json").read_text("utf-8")) == \
        json.loads((data / "high_schools_turkey.json").read_text("utf-8"))


def test_ib_schools_carry_no_language_exemption():
    # IB in English does not by itself waive IELTS/TOEFL; the safe direction.
    for r in json.loads((ROOT / "backend/app/data/high_schools_turkey.json").read_text("utf-8")):
        if r["curriculum_type"] == "IB":
            assert r["language_test_exempt"] is False, r["name"]
