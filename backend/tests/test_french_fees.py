"""French public university records carry the regulated non-EU fee (droits
différenciés, 2026/27) with its source; private ones stay unknown. Added
19 December 2026 after every Parcoursup record scored ~18 points below the
hand-entered French programmes because its fee was unknown."""
import json
from pathlib import Path

PROGRAMS = Path(__file__).resolve().parent.parent / "app/data/programs.json"


def _french():
    return [p for p in json.loads(PROGRAMS.read_text(encoding="utf-8"))
            if p.get("country") == "France" and str(p.get("id", "")).startswith("fr_")]


def test_private_records_stay_unknown():
    private = [p for p in _french() if p.get("institution_sector") != "Publics"]
    assert private and all(p.get("tuition_unknown") for p in private)


def test_priced_records_are_sourced_regulated_rates():
    priced = [p for p in _french() if not p.get("tuition_unknown")]
    assert len(priced) > 200
    for p in priced:
        assert p["institution_sector"] == "Publics"
        assert p["tuition_eur"] in (2902.0, 3950.0)
        assert p["tuition_source_url"].startswith("https://www.enseignementsup-recherche.gouv.fr/")
        assert p["tuition_exemption_possible"] is True
        assert "2026-385" in p["tuition_note"]
        assert p["verification_status"] == "Inferred"


def test_own_fee_institutions_not_priced():
    for p in _french():
        name = p["university"].lower()
        if any(k in name for k in ("dauphine", "cnam", "sciences po", "ecole polytechnique", "cfa")):
            assert p.get("tuition_unknown"), p["university"]
