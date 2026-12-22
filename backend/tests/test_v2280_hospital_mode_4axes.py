"""v2.28.0 Hospitalario Mode (≤40 meds), Wave 10D (Propofol), and 4-Axis Clinical Safety Engine tests."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from app.data.drugs_es import DRUG_BY_INN_EN
from app.engine.analyzer import run_analysis
from app.main import app, rate_limiter
from app.schemas import AnalyzeRequest, PatientProfileInput

client = TestClient(app)
HOSPITAL_HEADERS = {"X-Hospital-Access-Key": "GRECO"}


def test_hospital_password_gate_enforced_on_api():
    rate_limiter.reset()
    # 1. Unlock endpoint rejects wrong password and accepts GRECO
    r_bad = client.post("/api/v1/hospital/unlock", json={"code": "WRONG"})
    assert r_bad.status_code == 403
    r_lower = client.post("/api/v1/hospital/unlock", json={"code": "greco"})
    assert r_lower.status_code == 403
    r_ok = client.post("/api/v1/hospital/unlock", json={"code": "GRECO"})
    assert r_ok.status_code == 200
    assert r_ok.json()["unlocked"] is True

    # 2. /api/v1/analyze blocks hospital_ward / icu without header or with wrong key
    hosp_payload = {
        "medications": ["Propofol", "Fentanilo"],
        "profile": {"age_band": "65-79", "country_iso2": "CL", "care_setting": "icu"},
        "use_live_apis": False,
    }
    assert client.post("/api/v1/analyze", json=hosp_payload).status_code == 403
    assert (
        client.post(
            "/api/v1/analyze",
            json=hosp_payload,
            headers={"X-Hospital-Access-Key": "INVALID"},
        ).status_code
        == 403
    )

    # 3. Outpatient remains completely open without any hospital header
    out_payload = {
        "medications": ["Losartán", "Atorvastatina"],
        "profile": {"age_band": "40-64", "country_iso2": "CL", "care_setting": "outpatient"},
        "use_live_apis": False,
    }
    assert client.post("/api/v1/analyze", json=out_payload).status_code == 200


def test_wave10d_propofol_in_catalog_and_icu_ddis():
    assert "propofol" in DRUG_BY_INN_EN
    entry = DRUG_BY_INN_EN["propofol"]
    assert entry.atc_code == "N01AX10"
    assert entry.rxcui == "8782"

    resp = client.post(
        "/api/v1/analyze",
        headers=HOSPITAL_HEADERS,
        json={
            "medications": ["Propofol", "Fentanilo", "Amiodarona", "Ácido valproico"],
            "profile": {
                "age_band": "65-79",
                "country_iso2": "CL",
                "care_setting": "icu",
            },
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    inns = {d["drug"]["inn_en"] for d in body["drugs"]}
    assert {"propofol", "fentanyl", "amiodarone", "valproic acid"}.issubset(inns)
    ddi_pairs = {frozenset({i["drug_a_en"], i["drug_b_en"]}) for i in body["interactions"]}
    assert frozenset({"propofol", "fentanyl"}) in ddi_pairs
    assert frozenset({"propofol", "amiodarone"}) in ddi_pairs


def test_medication_cap_18_outpatient_vs_40_hospital():
    meds_22 = [
        "Losartán", "Metformina", "Atorvastatina", "Omeprazol", "Aspirina",
        "Furosemida", "Espironolactona", "Enalapril", "Carvedilol", "Amlodipino",
        "Digoxina", "Amiodarona", "Enoxaparina", "Vancomicina", "Meropenem",
        "Noradrenalina", "Propofol", "Fentanilo", "Midazolam", "Insulina glargina",
        "Levotiroxina", "Paracetamol",
    ]
    # Outpatient strictly rejects >18 drugs (HTTP 422)
    r_out = client.post(
        "/api/v1/analyze",
        json={
            "medications": meds_22,
            "profile": {"age_band": "65-79", "country_iso2": "CL", "care_setting": "outpatient"},
            "use_live_apis": False,
        },
    )
    assert r_out.status_code == 422

    # Hospitalario (ward / ICU) accepts >20 up to 40 drugs when unlocked with GRECO!
    r_hosp = client.post(
        "/api/v1/analyze",
        headers=HOSPITAL_HEADERS,
        json={
            "medications": meds_22,
            "profile": {
                "age_band": "65-79",
                "country_iso2": "CL",
                "care_setting": "hospital_ward",
                "renal_context": "aki_unstable",
            },
            "use_live_apis": False,
        },
    )
    assert r_hosp.status_code == 200
    body = r_hosp.json()
    assert len(body["drugs"]) == 22
    assert body["hospital_safety"] is not None
    assert body["hospital_safety"]["care_setting"] == "hospital_ward"


@pytest.mark.asyncio
async def test_icu_30_drug_4axis_stress_and_latency():
    meds_30 = [
        "Noradrenalina", "Propofol", "Fentanilo", "Midazolam", "Meropenem",
        "Vancomicina", "Ceftriaxona", "Furosemida", "Espironolactona", "Enalapril",
        "Digoxina", "Amiodarona", "Haloperidol", "Enoxaparina", "Heparina",
        "Insulina regular", "Metformina", "Empagliflozina", "Fenitoína", "Levotiroxina",
        "Omeprazol", "Cloruro de potasio", "Atorvastatina", "Paracetamol", "Ibuprofeno",
        "Alopurinol", "Carvedilol", "Sertralina", "Dexametasona", "Ondansetrón",
    ]
    req = AnalyzeRequest(
        medications=meds_30,
        profile=PatientProfileInput(
            age_band="65-79",
            country_iso2="CL",
            care_setting="icu",
            renal_context="aki_unstable",
            hepatic_child_pugh="child_c",
            metabolic_flags=[
                "hypokalemia",
                "hyponatremia",
                "metabolic_acidosis",
                "baseline_qtc_prolonged",
                "obesity_severe",
            ],
            nutritional_flags=[
                "hypoalbuminemia_malnutrition",
                "enteral_tube_sng_peg",
                "parenteral_nutrition_tpn",
                "npo_fasting",
                "refeeding_risk",
            ],
        ),
        use_live_apis=False,
    )
    t0 = time.perf_counter()
    res = await run_analysis(req)
    elapsed = time.perf_counter() - t0

    assert elapsed < 5.0, f"30-drug ICU analysis too slow: {elapsed:.2f}s"
    assert len(res.drugs) == 30
    hs = res.hospital_safety
    assert hs is not None
    assert hs.care_setting == "icu"
    assert len(hs.axis_cards) == 4
    assert hs.critical_count >= 5
    assert hs.overall_status == "critical"

    axes_with_findings = {f.axis for f in hs.findings}
    assert axes_with_findings == {"renal", "hepatic", "metabolic_electrolyte", "nutritional_route"}

    # Key clinical traps must fire across all 4 axes
    finding_ids = {f.finding_id for f in hs.findings}
    assert any("ceftriaxone" in fid and "tpn" in fid for fid in finding_ids)
    assert any("phenytoin" in fid and "albumin_free" in fid for fid in finding_ids)
    assert any("ibuprofen" in fid and "cpbc" in fid for fid in finding_ids)
    assert any("metformin" in fid for fid in finding_ids)
    assert "hosp:metabolic:digoxin_low_k_mg" in finding_ids
    assert "hosp:metabolic:qtc_torsades_multiplier" in finding_ids
    assert any("propofol" in fid and "tpn" in fid for fid in finding_ids)

    # Parenteral drugs must NEVER be flagged as SNG "NO TRITURAR"
    dnc_lower = {d.lower() for d in hs.do_not_crush_drugs_es}
    assert not (dnc_lower & {"propofol", "enoxaparina", "heparina", "vancomicina", "meropenem", "noradrenalina"})
    assert any("potasio" in d or "omeprazol" in d for d in dnc_lower)

    # Per-drug reason cap prevents UI explosion on 30-drug schemes
    for ds in res.drugs:
        assert len(ds.reasons_clinical_es) <= 11


@pytest.mark.asyncio
async def test_crrt_does_not_apply_anuric_ckd_cap_and_arc_flags_underdosing():
    req_crrt = AnalyzeRequest(
        medications=["Meropenem", "Vancomicina"],
        profile=PatientProfileInput(
            age_band="40-64",
            country_iso2="ES",
            care_setting="icu",
            renal_context="crrt",
        ),
        use_live_apis=False,
    )
    res_crrt = await run_analysis(req_crrt)
    assert res_crrt.hospital_safety is not None
    assert any("crrt" in f.finding_id for f in res_crrt.hospital_safety.findings)
    mero_pos = next(r for r in res_crrt.posology_references if r.inn_en == "meropenem")
    assert any("CRRT" in c or "TRRC" in c for c in mero_pos.organ_and_age_cues_es)

    req_arc = AnalyzeRequest(
        medications=["Meropenem", "Piperacilina", "Vancomicina"],
        profile=PatientProfileInput(
            age_band="18-39",
            country_iso2="CL",
            care_setting="icu",
            renal_context="arc_hyperfiltration",
        ),
        use_live_apis=False,
    )
    res_arc = await run_analysis(req_arc)
    assert res_arc.hospital_safety is not None
    assert any("arc" in f.finding_id for f in res_arc.hospital_safety.findings)


@pytest.mark.asyncio
async def test_clean_outpatient_returns_none_and_multilingual_hospital_en_pt():
    # Clean outpatient query must NOT attach hospital_safety noise
    req_out = AnalyzeRequest(
        medications=["Losartán", "Atorvastatina"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="CL", care_setting="outpatient"),
        use_live_apis=False,
    )
    res_out = await run_analysis(req_out)
    assert res_out.hospital_safety is None

    # English & Portuguese native output
    for lang, expected_axis in (("en", "Renal & Clearance"), ("pt", "Renal e Depuração")):
        req_lang = AnalyzeRequest(
            medications=["Metformin", "Ceftriaxone", "Phenytoin"],
            profile=PatientProfileInput(
                age_band="65-79",
                country_iso2="BR" if lang == "pt" else "US",
                care_setting="icu",
                renal_context="aki_unstable",
                nutritional_flags=["hypoalbuminemia_malnutrition", "parenteral_nutrition_tpn"],
            ),
            lang=lang,  # type: ignore[arg-type]
            use_live_apis=False,
        )
        res_lang = await run_analysis(req_lang)
        assert res_lang.hospital_safety is not None
        assert res_lang.hospital_safety.axis_cards[0].axis_label_es == expected_axis
