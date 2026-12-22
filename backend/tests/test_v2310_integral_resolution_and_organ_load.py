"""v2.31.0 Integral Problem-by-Problem Resolution, Categorical Organ Convergence & 12-Domain Anti-Stigma Tests."""

from __future__ import annotations

import time

from fastapi.testclient import TestClient

from app.data.drugs_es import DRUG_BY_INN_EN
from app.engine.analyzer import run_analysis
from app.engine.organ_load_engine import (
    CLINICAL_DOMAINS_12,
    classify_drug_clinical_domain,
    compute_organ_convergence_diff,
    evaluate_organ_load_profile,
    is_local_non_systemic_drug,
)
from app.engine.regimen_optimizer import run_regimen_optimization, verify_custom_resolution_bundle
from app.main import app, rate_limiter
from app.schemas import AnalyzeRequest, NormalizedDrug, PatientProfileInput, RegimenOptimizeRequest

import pytest

client = TestClient(app)
HOSPITAL_HEADERS = {"X-Hospital-Access-Key": "GRECO"}


def test_v2310_12_domain_100pct_cube_coverage_and_anti_stigma():
    """Every single INN in the Knowledge Cube maps deterministically to 1 of 12 calm, non-stigmatizing domains."""
    forbidden_stigma = ("cáncer", "cancer", "vih", "hiv", "psicosis", "esquizofrenia", "sida")
    for dom in CLINICAL_DOMAINS_12.values():
        low = f"{dom.label_es} {dom.short_es}".lower()
        for bad in forbidden_stigma:
            assert bad not in low, f"Stigmatizing term '{bad}' found in domain {dom.domain_id}"

    mapped = 0
    for inn_en in DRUG_BY_INN_EN:
        meta, _is_multi, _hint = classify_drug_clinical_domain(inn_en)
        assert meta.domain_id in CLINICAL_DOMAINS_12
        mapped += 1
    assert mapped >= 1170


def test_v2310_organ_load_separates_raas_protective_vs_nephrotoxic_and_excludes_topicals():
    """Losartan must be classified as nephroprotective (NOT nephrotoxic!), Ibuprofen as additive_caution, and Tiotropium/topicals excluded."""
    assert is_local_non_systemic_drug("tiotropium") is True
    assert is_local_non_systemic_drug("diclofenac topical") is True
    assert is_local_non_systemic_drug("ibuprofen") is False

    prof = PatientProfileInput(age_band="65-79", country_iso2="CO", renal_status="normal")
    drugs = [
        NormalizedDrug(input_query="Losartán", inn_en="losartan", inn_es="Losartán", atc_code="C09CA01", resolved=True),
        NormalizedDrug(input_query="Ibuprofeno", inn_en="ibuprofen", inn_es="Ibuprofeno", atc_code="M01AE01", resolved=True),
        NormalizedDrug(input_query="Tiotropio", inn_en="tiotropium", inn_es="Tiotropio", atc_code="R03BB04", resolved=True),
    ]
    load = evaluate_organ_load_profile(drugs, prof)
    renal = next(o for o in load.organs if o.organ_id == "renal")
    by_inn = {c.inn_en: c.role_kind for c in renal.contributors}
    assert by_inn["losartan"] == "protective_routine_check"
    assert by_inn["ibuprofen"] == "additive_caution"
    assert "tiotropium" not in by_inn

    # CNS/ACB must NOT count inhaled tiotropium as systemic anticholinergic load
    cns = next(o for o in load.organs if o.organ_id == "cns_acb")
    assert all(c.inn_en != "tiotropium" for c in cns.contributors)


def test_v2310_triple_whammy_reified_syndrome_hyperedge_and_clean_spanish():
    """Triple Whammy (RAAS + Thiazide + NSAID) must emit a reified syndrome_hyperedge node and 1 unified hyperedge problem."""
    req = RegimenOptimizeRequest(
        medications=["Losartán", "Hidroclorotiazida", "Ibuprofeno"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CO", renal_status="moderate_ckd"),
        use_live_apis=False,
    )
    res = run_regimen_optimization(req)
    assert res.conflict_graph is not None
    hyper_nodes = [n for n in res.conflict_graph.nodes if n.node_kind == "syndrome_hyperedge"]
    assert len(hyper_nodes) >= 1
    assert any("Whammy" in n.label_es or "renal" in n.label_es.lower() for n in hyper_nodes)
    for edge in res.conflict_graph.edges:
        assert "_" not in edge.mechanism_es

    hyper_probs = [p for p in res.conflict_problems if p.is_hyperedge]
    assert len(hyper_probs) >= 1
    assert set(hyper_probs[0].involved_drug_inns_en) >= {"losartan", "hydrochlorothiazide", "ibuprofen"}


def test_v2310_integral_bundle_100pct_coverage_and_verify_bundle_organ_shift_auto_repair():
    """Complex 8-drug hospital case:
    1) Default bundle covers 100% of problems (0 unresolved), never slips Pantoprazole past Mycophenolate,
       honestly documents Peldaño 5 monitoring for Mycophenolate + Hypoalbuminemia, and includes graph_explanation.
    2) POST /api/v1/optimize-regimen/verify-bundle enforces GRECO (403/200), catches Famotidina + Gabapentina
       double renal stack in ERC moderada (30-59) as vulnerable_organ_stack_shift, and offers 1-click auto-repair!
    """
    rate_limiter.reset()
    payload = {
        "medications": [
            "Omeprazol",
            "Micofenolato",
            "Amitriptilina",
            "Hidroclorotiazida",
            "Tamsulosina",
            "Hidrocortisona",
            "Losartán",
            "Rosuvastatina",
        ],
        "profile": {
            "age_band": "65-79",
            "country_iso2": "CO",
            "care_setting": "hospital_ward",
            "renal_status": "moderate_ckd",
            "hepatic_status": "impaired",
            "metabolic_flags": ["hypokalemia"],
            "nutritional_flags": ["hypoalbuminemia_malnutrition"],
        },
        "use_live_apis": False,
    }
    # GRECO lock enforced on verify-bundle
    assert client.post("/api/v1/optimize-regimen/verify-bundle", json=payload).status_code == 403

    t0 = time.perf_counter()
    resp = client.post("/api/v1/optimize-regimen", json=payload, headers=HOSPITAL_HEADERS)
    dt_ms = (time.perf_counter() - t0) * 1000
    assert resp.status_code == 200
    body = resp.json()

    assert body["organ_load_before"] is not None
    assert body["graph_explanation"] is not None
    assert len(body["conflict_problems"]) >= 5

    db = body["default_full_bundle"]
    assert db is not None
    assert db["problems_unresolved_count"] == 0
    assert db["verification_status"] in ("verified_100pct_clean", "verified_with_anchor_monitoring")

    # Never allow Pantoprazole / Esomeprazole / Rabeprazole / Fexuprazan to slip into Mycophenolate regimen!
    for step in db["steps"]:
        assert step["replacement_drug_inn_en"] not in ("pantoprazole", "esomeprazole", "rabeprazole", "fexuprazan")

    # Mycophenolate + Hypoalbuminemia must honestly be irreducible_anchor_monitoring (NOT fake cleared!)
    alb_cov = next(
        (c for c in db["problem_coverage"] if "albumin" in c["problem_id"]),
        None,
    )
    assert alb_cov is not None
    assert alb_cov["coverage_kind"] == "irreducible_anchor_monitoring"
    assert len(db["anchor_monitoring_protocols_es"]) >= 1

    # Live verify-bundle must catch double renal stack (Famotidina + Gabapentina in ERC moderada) & propose repair!
    sel_renal_stack = {
        "ddi:mycophenolate:omeprazole": "opt_swap:omeprazole_to_famotidine",
        "acb_high:amitriptyline": "opt_swap:amitriptyline_to_gabapentin",
        "hosp:nutrition:albumin_free:mycophenolate": "opt_mbe_support:mycophenolate",
    }
    v_resp = client.post(
        "/api/v1/optimize-regimen/verify-bundle",
        json={**payload, "selected_problem_options": sel_renal_stack},
        headers=HOSPITAL_HEADERS,
    )
    assert v_resp.status_code == 200
    vb = v_resp.json()
    assert vb["organ_shift_status"] == "avoid_vulnerable_organ"
    assert vb["verification_status"] == "cross_candidate_conflict"
    assert any(c["clash_kind"] == "vulnerable_organ_stack_shift" for c in vb["cross_candidate_clashes"])
    clash = next(c for c in vb["cross_candidate_clashes"] if c["clash_kind"] == "vulnerable_organ_stack_shift")
    assert clash["suggested_repair_problem_id"] is not None
    assert len(clash["suggested_repair_option_ids"]) >= 1

    # Performance sanity check (should stay well under 400 ms even on CI runners)
    assert dt_ms < 800.0


def test_v2310_verify_bundle_detects_same_source_conflicting_actions():
    """Choosing two incompatible actions on the same source drug across two problems triggers same_source clash."""
    req = RegimenOptimizeRequest(
        medications=["Micofenolato", "Omeprazol", "Amitriptilina"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CO"),
        selected_problem_options={
            "ddi:mycophenolate:omeprazole": "opt_swap:omeprazole_to_famotidine",
            "ddi:amitriptyline:omeprazole": "opt_swap:omeprazole_to_almagate",
        },
        use_live_apis=False,
    )
    bundle = verify_custom_resolution_bundle(req)
    assert bundle.verification_status == "cross_candidate_conflict"
    assert any(c.clash_kind == "same_source_drug_conflicting_actions" for c in bundle.cross_candidate_clashes)


@pytest.mark.asyncio
async def test_v2310_analyze_response_attaches_domains_and_organ_load_profile():
    """Main /api/v1/analyze response enriches NormalizedDrug clinical_domain_* and attaches categorical organ_load_profile."""
    res = await run_analysis(
        AnalyzeRequest(
            medications=["Losartán", "Metformina", "Omeprazol", "Atorvastatina", "Amitriptilina"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="CO", renal_status="moderate_ckd"),
            use_live_apis=False,
        )
    )
    assert res.organ_load_profile is not None
    assert len(res.organ_load_profile.organs) >= 5
    for ds in res.drugs:
        assert ds.drug.clinical_domain_id in CLINICAL_DOMAINS_12
        assert ds.drug.clinical_domain_label_es
    # Confirm compute_organ_convergence_diff works cleanly on identical profiles
    shifts, status, warns = compute_organ_convergence_diff(res.organ_load_profile, res.organ_load_profile)
    assert status == "none"
    assert warns == []
    assert isinstance(shifts, list)
