"""German and Dutch fee repairs of 19 December 2026."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_catalogue import annual_tuition_usd, parse_eur  # noqa: E402

PROGS = json.loads((ROOT / "app/data/programs.json").read_text(encoding="utf-8"))


def _c(country):
    return [p for p in PROGS if p.get("country") == country]


def test_daad_decimal_and_month_parsing():
    assert parse_eur("440.00") == 440.0
    assert parse_eur("1.500") == 1500.0
    assert parse_eur("1.500,00") == 1500.0
    assert annual_tuition_usd("440.00 EUR/semester") == round(880 * 1.08, 2)
    assert annual_tuition_usd("500.00 EUR/month") == round(6000 * 1.08, 2)


def test_no_german_fee_is_absurd():
    for p in _c("Germany"):
        assert p["base_tuition_international"] < 40000, p["university"]


def test_baden_wuerttemberg_publics_charge_non_eu_fee():
    bw = [p for p in _c("Germany") if p.get("tuition_kind", "").startswith("Baden-Württemberg")]
    assert len(bw) > 50
    assert all(p["tuition_eur"] == 3000.0 for p in bw)
    assert any(p["university"] == "Heidelberg University" for p in bw)


def test_tum_and_hm_not_free():
    for p in _c("Germany"):
        if p["university"].startswith(("Technical University of Munich", "Munich University of Applied")):
            assert p["base_tuition_international"] > 0, p["university"]


def test_dutch_fees_are_in_usd():
    for p in _c("Netherlands"):
        if p.get("tuition_eur"):
            assert abs(p["base_tuition_international"] - p["tuition_eur"] * 1.08) < 1, p["program"]


def test_dutch_unknowns_only_private():
    left = {p["university"] for p in _c("Netherlands") if p.get("tuition_unknown")}
    assert left <= {"Nyenrode Business University", "Netherlands Business Academy"}
