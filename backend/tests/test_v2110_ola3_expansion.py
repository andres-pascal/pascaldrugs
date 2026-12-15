"""Comprehensive regression tests for v2.11.0 Ola 3 Complete Catalog Expansion (+43 INNs -> 570, +6 FDCs -> 166, +80 DDIs -> 572, +50 Tier-1 posologies -> 300)."""

from __future__ import annotations

import pathlib
import re

from fastapi.testclient import TestClient

from app.data.ddi_curated import CURATED_DDIS, find_curated_ddi
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, DRUG_CATALOG, find_local_combo, find_local_drug
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.main import app


client = TestClient(app)

RESTRICTED_PATTERN = re.compile(
    r"\b(UpToDate|DynaMed|Lexicomp|Micromedex|Sanford|BNF|BNFc|Martindale|AHFS|Stockley|DrugBank|Medscape|Epocrates|ClinicalKey|DDInter|Liverpool|Beers|CredibleMeds|DPWG|ClinPGx|PharmGKB)\b",
    re.IGNORECASE,
)


def test_v2110_catalog_counts_integrity_and_clean_room_sweep():
    assert len(DRUG_CATALOG) >= 570
    assert len(COMBO_CATALOG) >= 166
    assert len(CURATED_DDIS) >= 570
    assert len(POSOLOGY_CURATED_TIER1) >= 300

    # Zero duplicate INNs
    inns = [d.inn_en.lower() for d in DRUG_CATALOG]
    assert len(inns) == len(set(inns))

    # Every Tier-1 posology key & perpetrator cap must exist in DRUG_CATALOG
    catalog_set = set(inns)
    assert [k for k in POSOLOGY_CURATED_TIER1 if k not in catalog_set] == []
    bad_caps = [
        (s.inn_en, c.perpetrator_inn_en)
        for s in POSOLOGY_CURATED_TIER1.values()
        for c in s.ddi_dose_caps
        if c.perpetrator_inn_en not in catalog_set
    ]
    assert bad_caps == [], f"Invalid DDI dose cap perpetrators: {bad_caps}"

    # Global schema validation across ALL 572 curated DDIs & ALL 570 drugs' enzyme roles!
    from app.engine.ddi_engine import get_enzyme_roles_for_drug
    from app.schemas import TherapeuticOption

    for ddi in CURATED_DDIS:
        for alt in ddi.structured_alternatives:
            TherapeuticOption(**alt)
    for d in DRUG_CATALOG:
        get_enzyme_roles_for_drug(d.inn_en)

    # 100% Clean-Room sweep across all three new v2.11.0 data modules
    base = pathlib.Path(__file__).resolve().parent.parent / "app" / "data"
    for fname in (
        "pack_v2110_catalog_expansion.py",
        "pack_v2110_ddis.py",
        "pack_v2110_posology_expansion.py",
    ):
        text = (base / fname).read_text(encoding="utf-8")
        m = RESTRICTED_PATTERN.search(text)
        assert m is None, f"Restricted source '{m.group(0)}' leaked in {fname}"


def test_v2110_spiolto_split_brands_and_new_fdcs():
    # Spiolto is now cleanly a 2-ingredient FDC (tiotropium + olodaterol)
    spiolto = find_local_combo("Spiolto Respimat")
    assert spiolto is not None
    assert set(spiolto.ingredients_en) == {"tiotropium", "olodaterol"}

    # Brand aliases including LASA fix Valcyte -> valganciclovir (NOT valproic acid!)
    for alias, expected in (
        ("Valcyte", "valganciclovir"),
        ("Bridion", "sugammadex"),
        ("Tracleer", "bosentan"),
        ("Leqvio", "inclisiran"),
        ("Repatha", "evolocumab"),
        ("Nurtec", "rimegepant"),
        ("Relpax", "eletriptan"),
        ("Hidrasec", "racecadotril"),
        ("Dicetel", "pinaverium"),
        ("Urinorm", "benzbromarone"),
        ("Rochagan", "benznidazole"),
        ("Ocrevus", "ocrelizumab"),
        ("Actemra", "tocilizumab"),
        ("Calquence", "acalabrutinib"),
    ):
        entry, _ = find_local_drug(alias)
        assert entry is not None and entry.inn_en == expected, f"Failed alias {alias} -> {expected}"

    # End-to-end FDC expansion: Spiolto, Ultibro, Enerzair, Mucinex DM, Mifegymiso
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Spiolto", "Enerzair Breezhaler", "Mucinex DM", "Mifegymiso"],
            "profile": {"age_band": "40-64", "country_iso2": "ES"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    inns = {d["drug"]["inn_en"] for d in resp.json()["drugs"]}
    assert {
        "tiotropium",
        "olodaterol",
        "indacaterol",
        "glycopyrronium",
        "mometasone",
        "guaifenesin",
        "dextromethorphan",
        "mifepristone",
        "misoprostol",
    }.issubset(inns)


def test_v2110_signature_specialty_ddis_frequencies_renal_and_vaccines():
    # Signature Ola-3 curated DDIs
    for pair in (
        ("sugammadex", "oral contraceptive"),
        ("calcium folinate", "capecitabine"),
        ("flumazenil", "amitriptyline"),
        ("bosentan", "cyclosporine"),
        ("bosentan", "glibenclamide"),
        ("benzbromarone", "warfarin"),
        ("eletriptan", "clarithromycin"),
        ("rimegepant", "clarithromycin"),
        ("racecadotril", "enalapril"),
        ("acalabrutinib", "omeprazole"),
        ("ropinirole", "ciprofloxacin"),
        ("mexiletine", "fluvoxamine"),
    ):
        assert find_curated_ddi(*pair) is not None, f"Missing Ola-3 curated DDI: {pair}"

    # End-to-end 1: Bridion (Sugammadex) + Oral Contraceptive + Tracleer (Bosentan) + Cyclosporine + Leqvio (Inclisiran)
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Bridion", "Anticonceptivo oral combinado", "Tracleer", "Ciclosporina", "Leqvio"],
            "profile": {"age_band": "18-39", "sex": "female", "country_iso2": "CL"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    pairs = [{ix["drug_a_en"], ix["drug_b_en"]} for ix in data["interactions"] if ix["severity"] == "major"]
    assert {"sugammadex", "oral contraceptive"} in pairs
    assert {"bosentan", "cyclosporine"} in pairs
    assert {"bosentan", "oral contraceptive"} in pairs

    refs = {r["inn_en"]: r for r in data["posology_references"]}
    assert refs["bosentan"]["coverage_tier"] == "curated_v1"
    assert refs["bosentan"]["is_contraindicated_in_profile"] is True
    assert refs["inclisiran"]["coverage_tier"] == "curated_v1"
    assert refs["inclisiran"]["default_frequency_code"] == "q6m"
    assert "q24h_am" in refs["inclisiran"]["forbidden_frequencies"]
    assert "monthly" in refs["inclisiran"]["forbidden_frequencies"]

    # End-to-end 2: Cefepime + Prucalopride in severe_ckd + Ocrevus (Ocrelizumab) live-vaccine block
    resp2 = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Cefepima", "Resolor", "Ocrevus", "Repatha"],
            "profile": {"age_band": "65-79", "renal_status": "severe_ckd", "country_iso2": "CO"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp2.status_code == 200
    d2 = resp2.json()
    refs2 = {r["inn_en"]: r for r in d2["posology_references"]}
    assert refs2["cefepime"]["effective_max_daily_dose"] == 1.0
    assert refs2["prucalopride"]["effective_max_daily_dose"] == 1.0
    assert refs2["evolocumab"]["default_frequency_code"] == "q14d"
    assert "q24h_am" in refs2["evolocumab"]["forbidden_frequencies"]

    vax = d2.get("vaccine_guidance") or {}
    alert_ids = {a["alert_id"] for a in (vax.get("safety_alerts") or [])}
    assert "live_vaccine_contraindicated_immuno" in alert_ids


def test_v2110_tier1_upgrades_reach_300_and_ddi_caps_fire():
    # Sildenafil + Nitroglycerin & Ivabradine + Diltiazem & Eletriptan + Clarithromycin
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Sildenafilo", "Nitroglicerina", "Ivabradina", "Diltiazem", "Relpax", "Claritromicina"],
            "profile": {"age_band": "65-79", "country_iso2": "ES"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    refs = {r["inn_en"]: r for r in resp.json()["posology_references"]}
    for inn in ("sildenafil", "ivabradine", "eletriptan"):
        assert refs[inn]["coverage_tier"] == "curated_v1"
        assert refs[inn]["is_contraindicated_in_profile"] is True, f"Expected Tier-1 DDI contraindication on {inn}"

    # Verify all 15 Tier-2 -> Tier-1 upgraded existing INNs
    upgraded_15 = (
        "olanzapine",
        "aripiprazole",
        "donepezil",
        "memantine",
        "topiramate",
        "lorazepam",
        "diazepam",
        "duloxetine",
        "mirtazapine",
        "tamsulosin",
        "sildenafil",
        "eplerenone",
        "ivabradine",
        "ranolazine",
        "dronedarone",
    )
    for inn in upgraded_15:
        assert inn in DRUG_BY_INN_EN
        assert inn in POSOLOGY_CURATED_TIER1, f"Missing Tier-1 upgrade: {inn}"
