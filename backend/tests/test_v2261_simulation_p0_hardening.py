"""Regression tests for v2.26.1 — Empirical P0/P1/P2 safety fixes discovered by the 100-user simulation suite."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.data.ddi_curated import find_curated_ddi
from app.data.drugs_es import extract_dose_info, find_local_drug
from app.main import app


client = TestClient(app)


def test_p0_latam_nitrate_spelling_isosorbide_catches_sildenafil_contraindication():
    """S030: 'Mononitrato de isosorbide' (MX/LATAM spelling with final 'e') MUST resolve and fire major DDI with Viagra."""
    d_mono, _ = find_local_drug("Mononitrato de isosorbide")
    d_di, _ = find_local_drug("Dinitrato de isosorbide")
    assert d_mono is not None and d_mono.inn_en == "isosorbide mononitrate"
    assert d_di is not None and d_di.inn_en == "isosorbide dinitrate"

    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Mononitrato de isosorbide", "Viagra"],
            "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "MX"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["unresolved_inputs"] == []
    pairs = {frozenset([i["drug_a_en"], i["drug_b_en"]]): i["severity"] for i in body["interactions"]}
    assert pairs.get(frozenset(["isosorbide mononitrate", "sildenafil"])) == "major"


def test_p0_inline_frequency_in_quick_search_triggers_methotrexate_and_apap_guardrails():
    """S088/S089: Free-text frequency phrases in quick input preserve raw_dose_text and trigger critical posology alerts."""
    name_mtx, mg_mtx, raw_mtx = extract_dose_info("Metotrexato 10 mg diario")
    assert name_mtx.lower() == "metotrexato"
    assert mg_mtx == 10.0
    assert raw_mtx is not None and "diario" in raw_mtx.lower()

    name_apap, mg_apap, raw_apap = extract_dose_info("Paracetamol 2000 mg cada 6 horas")
    assert name_apap.lower() == "paracetamol"
    assert mg_apap == 2000.0
    assert raw_apap is not None and "cada 6 horas" in raw_apap.lower()

    # Protect brand suffixes like "Tapsin Dia" / "Tapsin Noche" (bare dia/noche must NOT be stripped)
    name_tapsin, _, _ = extract_dose_info("Tapsin Dia")
    assert "dia" in name_tapsin.lower()

    # Live /analyze S088: Methotrexate daily -> WEEKLY_AS_DAILY_TRAP
    r_mtx = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metotrexato 10 mg diario", "Ácido fólico 5 mg"],
            "profile": {"age_band": "65-79", "country_iso2": "CL"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert r_mtx.status_code == 200
    b_mtx = r_mtx.json()
    assert b_mtx["unresolved_inputs"] == []
    assert any(a["rule_id"] == "WEEKLY_AS_DAILY_TRAP" for a in b_mtx["initial_posology_alerts"])

    # Live /analyze S089: Paracetamol 2000 mg q6h -> critical outlier AND 1500 mg q6h (6 g/day) -> daily ceiling exceeded
    r_apap = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Paracetamol 2000 mg cada 6 horas"],
            "profile": {"age_band": "40-64", "country_iso2": "CO"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert r_apap.status_code == 200
    assert len(r_apap.json()["initial_posology_alerts"]) >= 1

    r_apap_daily = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Paracetamol 1500 mg cada 6 horas"],
            "profile": {"age_band": "40-64", "country_iso2": "CO"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert r_apap_daily.status_code == 200
    assert any(a["rule_id"] == "CEILING_OR_DURATION_EXCEEDED" for a in r_apap_daily.json()["initial_posology_alerts"])


def test_p0_st_johns_wort_as_supplement_card_fires_major_ddis_and_cyp2c9():
    """S021: Entering 'Hierba de San Juan' in main search bar MUST trigger major DDIs with warfarin/DOACs/transplant/SSRIs."""
    for partner in ("warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "cyclosporine", "tacrolimus", "ethinyl estradiol", "sertraline", "escitalopram", "digoxin"):
        rule = find_curated_ddi("st johns wort", partner)
        assert rule is not None and rule.severity == "major", f"Missing major DDI st johns wort + {partner}"

    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Warfarina", "Hierba de San Juan", "Ajo"],
            "profile": {"age_band": "65-79", "country_iso2": "ES"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["unresolved_inputs"] == []
    pairs = {frozenset([i["drug_a_en"], i["drug_b_en"]]): i["severity"] for i in body["interactions"]}
    assert pairs.get(frozenset(["warfarin", "st johns wort"])) == "major"
    assert frozenset(["warfarin", "garlic extract"]) in pairs


def test_p1_everyday_supplement_aliases_green_tea_and_garlic_fire_bortezomib_ddi():
    """S060: Typing plain 'Té verde' resolves to green tea extract and fires critical Bortezomib + EGCG DDI."""
    d_gt, _ = find_local_drug("Té verde")
    d_ga, _ = find_local_drug("Ajo")
    assert d_gt is not None and d_gt.inn_en == "green tea extract"
    assert d_ga is not None and d_ga.inn_en == "garlic extract"

    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Bortezomib", "Té verde"],
            "profile": {"age_band": "65-79", "country_iso2": "MX"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["unresolved_inputs"] == []
    pairs = {frozenset([i["drug_a_en"], i["drug_b_en"]]): i["severity"] for i in body["interactions"]}
    assert pairs.get(frozenset(["bortezomib", "green tea extract"])) == "major"


def test_p2_pediatric_adhd_latam_herbals_and_hospital_iv_posology_badge():
    """S006, S016, S099, S100: Methylphenidate+Sertraline, Star Anise infant alert, Matico+Warfarin, and Cisplatin hospital badge."""
    assert find_curated_ddi("methylphenidate", "sertraline") is not None
    assert find_curated_ddi("star anise", "valproic acid") is not None
    assert find_curated_ddi("matico", "warfarin") is not None

    # S016 Star Anise infant alert
    r_sa = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Tempra", "Anís estrella"],
            "profile": {"age_band": "0-17", "pediatric_sub_band": "0-2", "country_iso2": "MX"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert r_sa.status_code == 200
    b_sa = r_sa.json()
    assert b_sa["unresolved_inputs"] == []
    sa_card = next(d for d in b_sa["drugs"] if d["drug"]["inn_en"] == "star anise")
    assert sa_card["drug"]["product_category"] == "supplement"
    assert any("convuls" in a.lower() or "anisatina" in a.lower() for a in sa_card["pharmacovigilance"]["age_alerts_es"])

    # S100 Cisplatin hospital IV protocol badge
    r_cis = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Cisplatino", "Furosemida"],
            "profile": {"age_band": "40-64", "country_iso2": "ES"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert r_cis.status_code == 200
    cis_pos = next(p for p in r_cis.json()["posology_references"] if p["inn_en"] == "cisplatin")
    assert "hospitalario" in cis_pos["coverage_badge_es"].lower()
    assert cis_pos["coverage_tier"] == "class_reference"
