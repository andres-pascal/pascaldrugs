"""Regression tests for v2.27.0 — Waves 10A/10B/10C, isolated clinical_bridge_only supportive layer, PASCAL-Rx Contract Exporter & daily-dose fixes."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.data.clinico_supportive_contract import CLINICO_SUPPORTIVE_CATALOG
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG
from app.data.ddi_curated import CURATED_DDIS, find_curated_ddi
from app.data.drugs_es import DRUG_BY_INN_EN, DRUG_CATALOG, extract_dose_info, find_local_drug, search_local_drugs
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.engine.rx_contract_exporter import (
    SNAKE_ID_RE,
    VALID_ROUTES_RX,
    build_pascal_rx_contract,
    compute_snapshot_sha256,
    resolve_clinico_key_in_contract,
)
from app.main import app


client = TestClient(app)


def test_v2270_wave10_scale_and_posology_promotions():
    assert len(DRUG_CATALOG) >= 1169
    assert len(CURATED_DDIS) >= 1940
    assert len(POSOLOGY_CURATED_TIER1) >= 960
    for inn in (
        "metronidazole",
        "calcium carbonate",
        "thiamine",
        "tiotropium",
        "macrogol",
        "cefazolin",
        "octreotide",
        "acetylcysteine",
        "anagrelide",
        "avapritinib",
        "clobetasol",
        "cyclosporine ophthalmic",
        "moxifloxacin ophthalmic",
        "diclofenac topical",
    ):
        assert inn in POSOLOGY_CURATED_TIER1, f"Expected Tier-1 posology for {inn}"


def test_v2270_clinical_bridge_only_strictly_isolated_from_consumer_ux():
    """All 11 hospital supportive/procedural entities are EXCLUSIVELY in PASCAL-Rx Contract and NEVER visible to end users."""
    assert len(CLINICO_SUPPORTIVE_CATALOG) == 11
    for sup in CLINICO_SUPPORTIVE_CATALOG:
        assert sup.drug_id not in DRUG_BY_INN_EN
        assert sup.inn_en not in DRUG_BY_INN_EN
        entry, _ = find_local_drug(sup.drug_id)
        assert entry is None, f"Supportive item {sup.drug_id} leaked into find_local_drug!"
        search_hits = search_local_drugs(sup.drug_id, limit=5)
        assert not any(
            getattr(h, "inn_en", "").lower() == sup.inn_en for h in search_hits
        ), f"Supportive item {sup.drug_id} leaked into search_local_drugs!"

    # Also verify HTTP /api/v1/drugs/search does NOT return medical_oxygen or balanced_crystalloid
    for q in ("medical_oxygen", "balanced_crystalloid", "therapeutic_plasma_exchange", "cpap_positive_airway_pressure"):
        resp = client.get("/api/v1/drugs/search", params={"q": q})
        assert resp.status_code == 200
        items = resp.json()
        assert len(items) == 0, f"Consumer search leaked {q}: {items}"


def test_v2270_pascal_rx_contract_snapshot_and_http_etag():
    contract = build_pascal_rx_contract()
    snap = contract["snapshot"]
    assert snap["drug_count"] >= 1200
    assert snap["snapshot_sha256"] == compute_snapshot_sha256(snap)

    # All 30 v2.1 seed keys preserved + metronidazole + FDCs + 11 supportive bridge entries
    for req_key in (
        "acetaminophen",
        "amiodarone",
        "apixaban",
        "ciprofloxacin",
        "calcium_carbonate",
        "posaconazole_susp",
        "valproate",
        "metronidazole",
        "amoxicillin_clavulanate",
        "sulfamethoxazole_trimethoprim",
        "medical_oxygen",
        "balanced_crystalloid",
        "therapeutic_plasma_exchange",
    ):
        assert req_key in snap["drugs"], f"Missing key {req_key} in PASCAL-Rx snapshot"

    assert snap["drugs"]["metronidazole"]["monograph_tier"] == "tier1_curated"
    assert snap["drugs"]["metronidazole"]["clinical_bridge_only"] is False
    assert snap["drugs"]["medical_oxygen"]["clinical_bridge_only"] is True
    assert snap["drugs"]["medical_oxygen"]["monograph_tier"] == "hospital_supportive_protocol"
    assert snap["drugs"]["medical_oxygen"]["daily_dose_mg"] is None

    # Validate SNAKE_ID_RE & VALID_ROUTES_RX across entire snapshot
    for k, d in snap["drugs"].items():
        assert SNAKE_ID_RE.match(k), f"Invalid snake key: {k}"
        assert d["route"] in VALID_ROUTES_RX
        assert d["route"] in d["available_routes"]

    # Resolve raw Pascal Clínico aliases including supportive & FDCs
    for raw_k, expected in (
        ("metronidazole", "metronidazole"),
        ("trimethoprim_sulfamethoxazole", "sulfamethoxazole_trimethoprim"),
        ("amoxicillin_clavulanate", "amoxicillin_clavulanate"),
        ("lactated_ringers", "balanced_crystalloid"),
        ("hyperbaric_oxygen", "medical_oxygen"),
        ("oral_rehydration_water_bolus", "oral_rehydration_salts"),
        ("cyclosporine_ophthalmic", "cyclosporine_ophthalmic"),
    ):
        assert resolve_clinico_key_in_contract(raw_k, contract) == expected

    # HTTP GET /api/v1/rx-contract/snapshot + 304 ETag + include_supportive=false
    r1 = client.get("/api/v1/rx-contract/snapshot")
    assert r1.status_code == 200
    etag = r1.headers.get("etag")
    assert etag == f'"{snap["snapshot_sha256"]}"'

    r2 = client.get("/api/v1/rx-contract/snapshot", headers={"If-None-Match": etag})
    assert r2.status_code == 304

    r3 = client.get("/api/v1/rx-contract/snapshot", params={"include_supportive": "false", "include_atc_matrix": "false"})
    assert r3.status_code == 200
    b3 = r3.json()
    assert "atc_class_matrix" not in b3
    assert "medical_oxygen" not in b3["snapshot"]["drugs"]
    assert "metronidazole" in b3["snapshot"]["drugs"]


@pytest.mark.parametrize(
    "drug_a,drug_b,expected_sev",
    [
        ("rifaximin", "cyclosporine", "major"),
        ("sulfasalazine", "azathioprine", "major"),
        ("desmopressin", "carbamazepine", "major"),
        ("eplerenone", "clarithromycin", "major"),
        ("darunavir", "simvastatin", "major"),
        ("oxytocin", "misoprostol", "major"),
        ("melatonin", "fluvoxamine", "major"),
        ("empagliflozin", "furosemide", "moderate"),
        ("cefepime", "gentamicin", "major"),
        ("ferric carboxymaltose", "tenofovir disoproxil", "major"),
    ],
)
def test_v2270_wave10b_previously_silent_systemic_ddis(drug_a: str, drug_b: str, expected_sev: str):
    rule = find_curated_ddi(drug_a, drug_b)
    assert rule is not None, f"Expected Wave 10B curated DDI for {drug_a} + {drug_b}"
    assert rule.severity == expected_sev


def test_v2270_wave10c_topical_ophthalmic_splits_have_zero_systemic_cyp():
    for inn in (
        "cyclosporine ophthalmic",
        "erythromycin ophthalmic",
        "ciprofloxacin ophthalmic",
        "moxifloxacin ophthalmic",
        "diltiazem topical",
        "diclofenac topical",
    ):
        assert inn in DRUG_BY_INN_EN
        assert not ENZYME_ROLES_BY_DRUG.get(inn), f"{inn} must NOT carry systemic CYP roles (Gate 6B)"
        entry, _ = find_local_drug(inn)
        assert entry is not None and entry.inn_en == inn

    # Verify cyclosporine ophthalmic + simvastatin does NOT trigger systemic CYP3A4 rhabdomyolysis!
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["cyclosporine_ophthalmic", "Simvastatina 20 mg"],
            "profile": {"age_band": "40-64", "country_iso2": "CL"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    inns = {d["drug"]["inn_en"] for d in body["drugs"] if d["drug"]["resolved"]}
    assert "cyclosporine ophthalmic" in inns
    assert "cyclosporine" not in inns
    assert not any(i["severity"] == "major" for i in body["interactions"])


def test_v2270_daily_dose_parser_and_apixaban_weekly_trap_fix():
    # 1. extract_dose_info preserves parsed_mg on "/24h" and "/día"
    name, mg, raw = extract_dose_info("Apixaban 10 mg/24h")
    assert name.lower() == "apixaban"
    assert mg == 10.0
    assert raw and "10 mg" in raw

    # 2. Apixaban 10 mg/24h + Paracetamol 2000 mg/24h + Fentanilo 1.2 mg/24h IV must NOT fire false-positive critical alerts!
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Apixaban", "Paracetamol", "Fentanilo"],
            "medication_items": [
                {"name": "Apixaban", "dose_text": "10 mg/24h"},
                {"name": "Paracetamol", "dose_text": "2000 mg/24h"},
                {"name": "Fentanilo", "dose_text": "1.2 mg/24h IV"},
            ],
            "profile": {"age_band": "40-64", "country_iso2": "CL"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    pos_alerts = resp.json().get("initial_posology_alerts") or []
    critical_rules = {(a["drug_inn_en"], a["rule_id"]) for a in pos_alerts if a["severity"] == "critical"}
    assert ("apixaban", "WEEKLY_AS_DAILY_TRAP") not in critical_rules
    assert ("acetaminophen", "TENFOLD_DECIMAL_OUTLIER") not in critical_rules
    assert ("fentanyl", "UNIT_SCALE_MISMATCH") not in critical_rules

    # 3. Methotrexate "10 mg/día" MUST STILL fire CRITICAL WEEKLY_AS_DAILY_TRAP!
    resp_mtx = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metotrexato 10 mg/día"],
            "profile": {"age_band": "40-64", "country_iso2": "CL"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp_mtx.status_code == 200
    mtx_rules = {a["rule_id"] for a in (resp_mtx.json().get("initial_posology_alerts") or [])}
    assert "WEEKLY_AS_DAILY_TRAP" in mtx_rules
