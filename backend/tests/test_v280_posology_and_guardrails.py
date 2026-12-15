"""Comprehensive tests for v2.8.0 2-Tier Posology Reference, Error Guardrails & Clean-Room Compliance."""

import re

from fastapi.testclient import TestClient

from app.data.drugs_es import DRUG_BY_INN_EN, DRUG_CATALOG
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.engine.posology_engine import build_posology_reference_for_drug
from app.main import app
from app.schemas import NormalizedDrug, PatientProfileInput


client = TestClient(app)

RESTRICTED_PATTERN = re.compile(
    r"\b(UpToDate|DynaMed|Lexicomp|Micromedex|Sanford|BNF|BNFc|Martindale|AHFS|Stockley|DrugBank|Medscape|Epocrates|ClinicalKey|DDInter|Liverpool|Beers|CredibleMeds|DPWG|ClinPGx|PharmGKB)\b",
    re.IGNORECASE,
)

FORBIDDEN_SAMD_IMPERATIVE = re.compile(
    r"(suspenda inmediatamente|suspende inmediatamente|reduzca su dosis a|administre \d+\s*mg|debe suspender|tome \d+\s*mg|prescriba \d+|indique \d+\s*mg)",
    re.IGNORECASE,
)


def test_all_409_cube_inns_covered_cleanly_without_fabricated_tier2_ceilings():
    """Every single drug/supplement in the 409-INN Cube gets valid Tier 1 or safe Tier 2 coverage."""
    profile = PatientProfileInput(age_band="40-64", country_iso2="CL")
    tier1_count = 0
    tier2_count = 0

    # Every Tier-1 curated key must match a real INN in DRUG_BY_INN_EN
    for key, spec in POSOLOGY_CURATED_TIER1.items():
        assert key in DRUG_BY_INN_EN, f"Tier-1 key '{key}' missing from DRUG_BY_INN_EN"
        assert spec.verbatim_text_allowed is False
        assert spec.official_reference_url.startswith("https://")
        blob = str(spec)
        assert not RESTRICTED_PATTERN.search(blob), f"Restricted source leaked in {key}"
        assert not FORBIDDEN_SAMD_IMPERATIVE.search(blob), f"Imperative SaMD phrasing in {key}"

    for entry in DRUG_CATALOG:
        norm = NormalizedDrug(
            input_query=entry.inn_es,
            inn_en=entry.inn_en,
            inn_es=entry.inn_es,
            rxcui=entry.rxcui,
            atc_code=entry.atc_code,
            resolved=True,
            therapeutic_class_es=entry.therapeutic_class_es,
        )
        ref = build_posology_reference_for_drug(norm, profile, {entry.inn_en})
        assert ref.canonical_unit
        assert len(ref.allowed_units) >= 1
        assert len(ref.allowed_frequencies) >= 1
        if ref.coverage_tier == "curated_v1":
            tier1_count += 1
        else:
            tier2_count += 1
            # Golden rule: Tier 2 NEVER fabricates unverified numeric caps!
            assert ref.max_single_dose is None
            assert ref.max_daily_dose is None
            assert ref.effective_max_daily_dose is None
            assert ref.pediatric_mg_kg_day_max is None

    assert tier1_count >= 100
    assert tier1_count + tier2_count == len(DRUG_CATALOG)


def test_analyze_returns_context_folded_ddi_renal_geriatric_caps_and_initial_alerts():
    # 1. Simvastatin 40 mg + Amlodipine -> DDI cap folds to 20 mg + initial alert fires!
    # 2. Levothyroxine 100 mg -> UNIT_SCALE_MISMATCH critical alert!
    # 3. Citalopram 40 mg in 65-79 -> older_adult cap 20 mg + initial alert!
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Simvastatina 40 mg", "Amlodipino 5 mg", "Levotiroxina 100 mg", "Citalopram 40 mg"],
            "profile": {
                "age_band": "65-79",
                "country_iso2": "CL",
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    refs = {r["inn_en"]: r for r in data["posology_references"]}

    assert refs["simvastatin"]["effective_max_daily_dose"] == 20.0
    assert any(c["source_kind"] == "ddi" for c in refs["simvastatin"]["cap_breakdown"])
    assert refs["citalopram"]["effective_max_daily_dose"] == 20.0
    assert refs["levothyroxine"]["canonical_unit"] == "mcg"
    assert "mg" in refs["levothyroxine"]["confusable_units"]

    alerts_by_drug = {a["drug_inn_en"]: a for a in data["initial_posology_alerts"]}
    assert alerts_by_drug["levothyroxine"]["rule_id"] == "UNIT_SCALE_MISMATCH"
    assert alerts_by_drug["levothyroxine"]["severity"] == "critical"
    assert alerts_by_drug["simvastatin"]["rule_id"] == "DDI_DEPENDENT_MAX_DOSE"
    assert alerts_by_drug["citalopram"]["rule_id"] == "ORGAN_OR_AGE_CAP_EXCEEDED"


def test_methotrexate_weekly_trap_and_renal_severe_ckd_contraindication():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metotrexato", "Metformina"],
            "profile": {
                "age_band": "65-79",
                "renal_status": "severe_ckd",
                "country_iso2": "ES",
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    refs = {r["inn_en"]: r for r in resp.json()["posology_references"]}
    assert refs["methotrexate"]["default_frequency_code"] == "weekly"
    assert "q24h_am" in refs["methotrexate"]["forbidden_frequencies"]
    assert refs["methotrexate"]["is_contraindicated_in_profile"] is True
    assert refs["metformin"]["is_contraindicated_in_profile"] is True


def test_pediatric_liquid_concentrations_and_apap_fdc_strength_exposed():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Amoxicilina", "Paracetamol", "Zaldiar"],
            "profile": {
                "age_band": "0-17",
                "pediatric_sub_band": "3-5",
                "weight_kg": 16.0,
                "country_iso2": "CL",
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    refs = {r["inn_en"]: r for r in resp.json()["posology_references"]}
    amox = refs["amoxicillin"]
    assert amox["requires_concentration_for_ml"] is True
    assert any(c["conc_mg"] == 250 and c["conc_ml"] == 5 for c in amox["liquid_concentrations"])
    assert amox["pediatric_mg_kg_day_max"] == 100.0
    apap = refs["acetaminophen"]
    assert any(c["is_concentrated_drops"] and c["mg_per_ml"] == 100.0 for c in apap["liquid_concentrations"])


def test_posology_reference_endpoint_by_inn_and_unknown_404():
    r = client.get("/api/v1/posology/reference?q=Pantoprazol&age_band=65-79&renal_status=moderate_ckd")
    assert r.status_code == 200
    body = r.json()
    assert body["inn_en"] == "pantoprazole"
    assert body["coverage_tier"] == "curated_v1"
    assert len(body["typical_regimens"]) >= 1

    r_404 = client.get("/api/v1/posology/reference?q=MedicamentoInexistenteXYZ")
    assert r_404.status_code == 404


def test_v281_renal_cues_never_render_raw_python_dict_repr():
    """P0 regression guard: RENAL_ALERTS_ES dicts must extract clean localized strings, never raw Python dict repr."""
    for drug_q in ("Metformina", "Gabapentina", "Alopurinol", "Enoxaparina"):
        for renal_st in ("moderate_ckd", "severe_ckd"):
            r = client.get(f"/api/v1/posology/reference?q={drug_q}&renal_status={renal_st}")
            assert r.status_code == 200
            body = r.json()
            cues = body.get("organ_and_age_cues_es", [])
            assert len(cues) >= 1
            for cue in cues:
                assert "{" not in cue and "}" not in cue, f"Raw dict leaked in cue for {drug_q}: {cue}"
                assert "'moderate_ckd'" not in cue and "'severe_ckd'" not in cue


def test_v281_bootstrap_cube_detects_populated_tables(tmp_path):
    """P0 regression guard: bootstrap_cube._has_cube_rows must query real cube tables so restarts never wipe data."""
    import sqlite3
    from scripts.bootstrap_cube import _has_cube_rows

    empty_db = tmp_path / "empty.db"
    assert _has_cube_rows(empty_db) is False

    pop_db = tmp_path / "populated.db"
    conn = sqlite3.connect(pop_db)
    conn.execute("CREATE TABLE cube_cima_profiles (inn_en TEXT PRIMARY KEY)")
    conn.execute("INSERT INTO cube_cima_profiles (inn_en) VALUES ('omeprazole')")
    conn.commit()
    conn.close()
    assert _has_cube_rows(pop_db) is True


def test_v281_clean_room_dockerfile_and_rate_limit_hardening():
    """P0 regression guard: commercial Docker image excludes DDInter CSVs and disables Uvicorn query access logs."""
    from pathlib import Path
    from app.main import SlidingWindowRateLimiter

    dockerfile_text = (Path(__file__).resolve().parent.parent / "Dockerfile").read_text(encoding="utf-8")
    assert "ddinter_data" not in dockerfile_text
    assert "--no-access-log" in dockerfile_text

    limiter = SlidingWindowRateLimiter(max_keys=10)
    for i in range(25):
        allowed, _ = limiter.check(f"10.0.0.{i}", limit=5, window_seconds=60.0)
        assert allowed is True
    assert len(limiter._buckets) <= 11

