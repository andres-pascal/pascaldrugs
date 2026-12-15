"""Comprehensive regression tests for v2.9.0 Ola 1 Complete Catalog Expansion (+54 INNs, +14 FDCs, +62 DDIs, +74 Tier-1 posologies)."""

from __future__ import annotations

import pathlib
import re

from fastapi.testclient import TestClient

from app.data.ddi_curated import CURATED_DDIS, find_curated_ddi
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, DRUG_CATALOG, find_local_drug
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.main import app


client = TestClient(app)

RESTRICTED_PATTERN = re.compile(
    r"\b(UpToDate|DynaMed|Lexicomp|Micromedex|Sanford|BNF|BNFc|Martindale|AHFS|Stockley|DrugBank|Medscape|Epocrates|ClinicalKey|DDInter|Liverpool|Beers|CredibleMeds|DPWG|ClinPGx|PharmGKB)\b",
    re.IGNORECASE,
)


def test_v290_catalog_counts_and_clean_room_sweep():
    assert len(DRUG_CATALOG) >= 463
    assert len(COMBO_CATALOG) >= 152
    assert len(CURATED_DDIS) >= 365
    assert len(POSOLOGY_CURATED_TIER1) >= 186

    # Verify zero duplicate INNs
    inns = [d.inn_en.lower() for d in DRUG_CATALOG]
    assert len(inns) == len(set(inns))

    # Clean-Room sweep across all three new v2.9.0 data modules
    base = pathlib.Path(__file__).resolve().parent.parent / "app" / "data"
    for fname in (
        "pack_v290_catalog_expansion.py",
        "pack_v290_ddis.py",
        "pack_v290_posology_expansion.py",
    ):
        text = (base / fname).read_text(encoding="utf-8")
        m = RESTRICTED_PATTERN.search(text)
        assert m is None, f"Restricted source '{m.group(0)}' leaked in {fname}"


def test_v290_tranexamic_acid_brands_ddi_and_renal_tier1_guardrails():
    for alias in ("Ácido tranexámico", "Espercil", "Amchafibrin", "Cyklokapron", "Lysteda", "Transamin"):
        entry, _ = find_local_drug(alias)
        assert entry is not None and entry.inn_en == "tranexamic acid", f"Failed alias: {alias}"

    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Espercil 1000 mg", "Anticonceptivo oral combinado"],
            "profile": {
                "age_band": "18-39",
                "sex": "female",
                "renal_status": "moderate_ckd",
                "country_iso2": "CL",
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()

    # Major contraindicated DDI fires with safe structured alternatives
    txa_ddi = [
        ix for ix in data["interactions"]
        if {ix["drug_a_en"], ix["drug_b_en"]} == {"tranexamic acid", "oral contraceptive"}
    ]
    assert len(txa_ddi) == 1
    assert txa_ddi[0]["severity"] == "major"
    assert len(txa_ddi[0]["structured_alternatives"]) >= 2

    # Tier-1 posology folds both moderate_ckd (2000 mg/d) AND critical DDI contraindication (with combined OC)
    refs = {r["inn_en"]: r for r in data["posology_references"]}
    txa_ref = refs["tranexamic acid"]
    assert txa_ref["coverage_tier"] == "curated_v1"
    assert any(c["source_kind"] == "renal" and c["max_daily_dose"] == 2000.0 for c in txa_ref["cap_breakdown"])
    assert txa_ref["is_contraindicated_in_profile"] is True
    assert "tromboembolismo" in (txa_ref["contraindication_reason_es"] or "").lower()


def test_v290_high_alert_clinical_scenarios_ddis_fdcs_vaccines_and_upgrades():
    # 1. Linezolid + Sertraline (MAOI serotonin syndrome) + Meropenem + Valproic Acid + Mebendazole + Metronidazole
    assert find_curated_ddi("linezolid", "sertraline") is not None
    assert find_curated_ddi("meropenem", "valproic acid") is not None
    assert find_curated_ddi("mebendazole", "metronidazole") is not None
    assert find_curated_ddi("theophylline", "ciprofloxacin") is not None
    assert find_curated_ddi("ulipristal", "oral contraceptive") is not None
    assert find_curated_ddi("cholestyramine", "mycophenolate") is not None

    # 2. Upgraded existing INNs: Narcan -> naloxone, Uperio -> sacubitril/valsartan
    for brand, expected in (
        ("Narcan", "naloxone"),
        ("Nyxoid", "naloxone"),
        ("Uperio", "sacubitril/valsartan"),
        ("Vymada", "sacubitril/valsartan"),
    ):
        entry, _ = find_local_drug(brand)
        assert entry is not None and entry.inn_en == expected

    # 3. FDC expansion: Arthrotec -> diclofenac + misoprostol; Ameride -> amiloride + HCTZ; Hemicraneal -> APAP + caffeine + ergotamine
    resp_fdc = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Arthrotec", "Ameride", "Hemicraneal"],
            "profile": {"age_band": "18-39", "pregnant": True, "country_iso2": "ES"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp_fdc.status_code == 200
    inns_resolved = {d["drug"]["inn_en"] for d in resp_fdc.json()["drugs"]}
    assert {"diclofenac", "misoprostol", "amiloride", "hydrochlorothiazide", "acetaminophen", "ergotamine"}.issubset(inns_resolved)

    # 4. Adalimumab live-vaccine contraindication + q14d Tier-1 frequency guardrail
    resp_bio = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Humira", "Ciclosporina", "Timolol"],
            "profile": {"age_band": "40-64", "country_iso2": "CO"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp_bio.status_code == 200
    bio_data = resp_bio.json()
    refs = {r["inn_en"]: r for r in bio_data["posology_references"]}
    assert refs["adalimumab"]["coverage_tier"] == "curated_v1"
    assert refs["adalimumab"]["default_frequency_code"] == "q14d"
    assert "q24h_am" in refs["adalimumab"]["forbidden_frequencies"]
    # Cyclosporine & ophthalmic timolol upgraded to Tier-1!
    assert refs["cyclosporine"]["coverage_tier"] == "curated_v1"
    assert refs["timolol"]["coverage_tier"] == "curated_v1"
    assert refs["timolol"]["canonical_unit"] == "gota_oft"
    # Live-vaccine safety block activated by Adalimumab!
    vax = bio_data.get("vaccine_guidance") or {}
    alert_ids = {a["alert_id"] for a in (vax.get("safety_alerts") or [])}
    assert "live_vaccine_contraindicated_immuno" in alert_ids

    # 5. All 19 Tier-2 -> Tier-1 upgraded existing INNs verified Tier-1
    upgraded_19 = (
        "cyclosporine", "venetoclax", "azathioprine", "mycophenolate", "alprazolam",
        "sotalol", "sacubitril/valsartan", "propafenone", "metoclopramide", "etoricoxib",
        "ticagrelor", "prasugrel", "tadalafil", "hydrocortisone", "fluconazole",
        "valacyclovir", "rifampin", "voriconazole", "timolol", "naloxone", "vitamin k",
    )
    for inn in upgraded_19:
        assert inn in DRUG_BY_INN_EN
        assert inn in POSOLOGY_CURATED_TIER1, f"Missing Tier-1 upgrade: {inn}"
