"""Governance CI Gates 10-12 & Unified Mechanistic Equation + Dead-End Rescue Suite (v2.32.0).

Enforces permanently:
- Gate 10: Zero foreign-drug guideline label leaks across all 32 guidelines + pack_03 sync + exact disease->guideline map.
- Gate 11: 1,170/1,170 unified mechanistic tensor hydration, 0 orphans in Tier-1 & rescue ladders, BCRP==ABCG2, zero-shot stem inference.
- Gate 12: Monotonic epistemic layers (E1 > E2 > E3), zero fabricated clinical probabilities, zero banned OpenAPI fields.
- Clinical E2E: Exact 10-drug live hospital case, persistent EC-MPS close-the-loop, therapeutic abandonment guard,
  MAOI+serotonergic live guard, scarcity TargetMechanisticProfile, and honest PGx enzyme cross-check.
"""

from __future__ import annotations

import asyncio
import time

import pytest

from app.data.cyp_phenoconversion import RENAL_ALERTS_ES
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guideline_rescue_ladder import ALL_RESCUE_LADDER_INNS
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES_MULTI, GUIDELINE_ENRICHMENT
from app.data.guidelines_catalog import GUIDELINE_BY_ID
from app.data.mechanistic_curated_tier1 import CURATED_MECHANISTIC_TIER1
from app.data.mechanistic_tensor import (
    compute_epistemic_min,
    get_mechanistic_tensor_index,
    infer_mechanistic_tensor,
)
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.engine.analyzer import run_analysis
from app.engine.organ_load_engine import _RENAL_CLEARANCE_CURATED
from app.engine.pharmacological_equation import (
    compute_coupled_exposures,
    evaluate_pathology_coverage,
    project_physiological_state,
)
from app.engine.regimen_optimizer import (
    _DISEASE_TO_GUIDELINE_IDS,
    _describe_pgx_context,
    run_regimen_optimization,
)
from app.main import app
from app.schemas import (
    AnalyzeRequest,
    MedicationCaseItem,
    NormalizedDrug,
    PatientProfileInput,
    RegimenOptimizeRequest,
)


# ===========================================================================
# GATE 10: Zero Foreign-Drug Guideline Label Leaks + Pack Sync + Exact Map
# ===========================================================================


def test_gate10_zero_foreign_drug_guideline_label_leaks_and_sync():
    forbidden_label_leaks = [
        ("mycophenolate", "Metotrexato"),
        ("solifenacin", "Beta-3"),
        ("tolterodine", "Beta-3"),
        ("famotidine", "P-CAB"),
        ("sodium alginate", "P-CAB"),
        ("dapoxetine", "nitratos"),
        ("atenolol", "embarazo: labetalol"),
        ("calcium carbonate", "alendronato"),
        ("vitamin d", "alendronato"),
        ("trazodone", "en ATC"),
        ("buspirone", "en ATC"),
        ("triflusal", "cilostazol"),
        ("dipyridamole", "cilostazol"),
        ("ceftriaxone", "Paxlovid"),
        ("oseltamivir", "Paxlovid"),
        ("mupirocin", "terbinafina"),
        ("minoxidil", "terbinafina"),
        ("macrogol", "fidaxomicina"),
        ("voclosporin", "iJAK"),
        ("febuxostat", "colchicina"),
        ("strontium ranelate", "romosozumab"),
        ("nefopam", "metamizol"),
        ("cyclobenzaprine", "ketorolaco"),
        ("scopolamine butylbromide", "metoclopramida"),
        ("glatiramer acetate", "CNI-mTOR"),
    ]
    leaks: list[tuple[str, str, str]] = []
    for inn, bad_token in forbidden_label_leaks:
        for role in DRUG_GUIDELINE_ROLES_MULTI.get(inn, ()):
            if bad_token.lower() in role.treatment_line_label_es.lower():
                leaks.append((inn, bad_token, role.treatment_line_label_es))
    assert leaks == [], f"Gate 10 violation — foreign-drug guideline label leaks: {leaks}"

    # Verify pack_03 auto-sync into GUIDELINE_ENRICHMENT and GUIDELINE_BY_ID
    ckd_members = {m for tl in GUIDELINE_ENRICHMENT["ckd_kdigo_2024"].treatment_lines for m in tl.member_inns}
    assert "patiromer" in ckd_members
    assert "sodium zirconium cyclosilicate" in ckd_members
    assert "patiromer" in GUIDELINE_BY_ID["ckd_kdigo_2024"].trigger_drug_inns

    # Verify exact disease -> guideline ID map has 0 invalid guideline IDs and zero false substring matches
    bad_gids = [g for gids in _DISEASE_TO_GUIDELINE_IDS.values() for g in gids if g not in GUIDELINE_BY_ID]
    assert bad_gids == [], f"Gate 10 violation — invalid guideline IDs in _DISEASE_TO_GUIDELINE_IDS: {bad_gids}"
    assert "viral_hepatitis_hbv_hcv_who_easl" not in _DISEASE_TO_GUIDELINE_IDS["dyslipidemia_cv"]
    assert "heart_failure_af_esc" in _DISEASE_TO_GUIDELINE_IDS["arrhythmia"]


# ===========================================================================
# GATE 11: Unified Mechanistic Tensor, Zero Orphans & Zero-Shot Inference
# ===========================================================================


def test_gate11_unified_mechanistic_tensor_and_rescue_ladder_integrity():
    idx = get_mechanistic_tensor_index()
    assert len(idx) == len(DRUG_BY_INN_EN)
    assert len(idx) >= 1170

    tier1_orphans = sorted(set(CURATED_MECHANISTIC_TIER1.keys()) - set(DRUG_BY_INN_EN.keys()))
    assert tier1_orphans == [], f"Gate 11 violation — orphan Tier-1 tensors: {tier1_orphans}"

    rescue_orphans = sorted(ALL_RESCUE_LADDER_INNS - set(DRUG_BY_INN_EN.keys()))
    assert rescue_orphans == [], f"Gate 11 violation — orphan INNs in GUIDELINE_RESCUE_LADDERS: {rescue_orphans}"

    # Canonical BCRP -> ABCG2 everywhere
    bcrp_left = [k for k, t in idx.items() if any(e.enzyme == "BCRP" for e in t.enzyme_edges)]
    assert bcrp_left == [], f"Gate 11 violation — uncanonicalized BCRP edges: {bcrp_left}"

    # Venlafaxine renal parity across all 4 engines
    v = idx["venlafaxine"]
    assert v.f_e_act >= 0.85
    assert "venlafaxine" in RENAL_ALERTS_ES
    assert "venlafaxine" in _RENAL_CLEARANCE_CURATED
    assert "venlafaxine" in POSOLOGY_CURATED_TIER1
    assert "patiromer" in POSOLOGY_CURATED_TIER1
    assert "thiamine" in POSOLOGY_CURATED_TIER1

    # Formulation-aware tensor delta for EC-MPS
    mmf = idx["mycophenolate"]
    ec_mps = mmf.with_formulation("mycophenolate_ec_mps")
    assert mmf.d_ph >= 0.70
    assert ec_mps.d_ph <= 0.10

    # Zero-shot WHO INN stem inference for unseen molecule Sotagliflozina
    sota = infer_mechanistic_tensor("Sotagliflozina")
    assert sota.atc4 == "A10BK"
    assert sota.epistemic_layer == "E2_MECHANISTIC"
    assert sota.phi_pd["nephro_direct"] > 0.5


# ===========================================================================
# GATE 12: Epistemic Monotonicity & No-SaMD OpenAPI Lock on New Schemas
# ===========================================================================


def test_gate12_epistemic_monotonicity_and_nosamd_schema_lock():
    assert compute_epistemic_min(["E1_DIRECT", "E1_DIRECT"]) == "E1_DIRECT"
    assert compute_epistemic_min(["E1_DIRECT", "E2_MECHANISTIC"]) == "E2_MECHANISTIC"
    assert compute_epistemic_min(["E2_MECHANISTIC", "E3_EXPLORATORY"]) == "E3_EXPLORATORY"
    assert compute_epistemic_min(["E1_DIRECT", "E3_EXPLORATORY"]) == "E3_EXPLORATORY"

    openapi = app.openapi()
    schemas = openapi.get("components", {}).get("schemas", {})
    banned = {
        "egfr", "potassium", "diagnostic_probability", "confidence_score",
        "certainty_pct", "ppv_pct", "npv_pct", "organ_stress_score", "load_score",
    }
    for model_name in (
        "OptionAuditProof",
        "TargetMechanisticProfile",
        "ProblemResolutionOption",
        "ConflictProblemItem",
        "DataConfidenceAssessment",
        "FullResolutionBundle",
    ):
        props = set(schemas.get(model_name, {}).get("properties", {}).keys())
        assert not (props & banned), f"Gate 12 violation — banned field in {model_name}: {props & banned}"


# ===========================================================================
# END-TO-END CLINICAL REGRESSION SUITE (v2.32.0)
# ===========================================================================


def test_e2e_user_10drug_live_case_guideline_rescue_and_maoi_guard():
    t0 = time.perf_counter()
    req = RegimenOptimizeRequest(
        medications=[
            "Micofenolato", "Amlodipino", "Amantadina", "Metformina", "Famotidina",
            "Hidroclorotiazida", "Carvedilol", "Losartán", "Amitriptilina", "Omeprazol",
        ],
        profile=PatientProfileInput(
            is_hospital_setting=True,
            country_iso2="CO",
            renal_status="moderate_ckd",
            metabolic_flags=["hyperkalemia"],
        ),
        use_live_apis=False,
    )
    resp = run_regimen_optimization(req)
    elapsed_s = time.perf_counter() - t0
    assert elapsed_s < 2.0, f"10-drug live case too slow: {elapsed_s:.2f}s"

    assert resp.default_full_bundle is not None
    assert resp.default_full_bundle.problems_unresolved_count == 0
    assert resp.default_full_bundle.pathology_coverage_preserved is True
    assert resp.default_full_bundle.cross_candidate_clashes == []

    # P1: Omeprazol + Micofenolato offers AGA/ACG deprescribe AND EC-MPS formulation_switch
    mmf_prob = next(p for p in resp.conflict_problems if "micofenolato" in p.title_es.lower())
    assert any(o.action_type == "deprescribe" for o in mmf_prob.options)
    assert any(
        o.action_type == "formulation_switch" and o.confirmed_formulation_code == "mycophenolate_ec_mps"
        for o in mmf_prob.options
    )

    # Losartán + HyperK+ is rescued via KDIGO 2024 Patiromer/SZC enabler or Furosemida — NOT fake anchor dead-end!
    los_prob = next(p for p in resp.conflict_problems if "losart" in p.title_es.lower())
    assert los_prob.is_dead_end_rescued is True
    assert los_prob.resolvability == "guideline_rescue_recommended"
    assert los_prob.touches_protected_anchor is False
    assert any(o.action_type == "add_enabler" and o.replacement_drug_inn_en == "patiromer" for o in los_prob.options)
    assert any(o.monitoring_thresholds_es for o in los_prob.options)

    # Dual acid suppression (Omeprazol + Famotidina) explicitly detected
    assert any("supresión ácida dual" in p.title_es.lower() for p in resp.conflict_problems)

    # Amantadina + HCTZ rescued with Rotigotine (and NEVER unsafe MAOI Rasagiline/Safinamide while Amitriptyline present!)
    aman_prob = next(p for p in resp.conflict_problems if "amantadina" in p.title_es.lower())
    assert aman_prob.is_dead_end_rescued is True
    assert any(o.replacement_drug_inn_en == "rotigotine" for o in aman_prob.options)
    assert not any(o.replacement_drug_inn_en in ("rasagiline", "safinamide") for o in aman_prob.options)

    # Zero non-anchor problems falsely labeled "Conflicto irreducible en fármaco ancla"
    for p in resp.conflict_problems:
        if not p.touches_protected_anchor:
            assert p.resolvability != "irreducible_anchor_monitoring"
            assert "fármaco ancla" not in p.resolvability_note_es.lower()


def test_e2e_persistent_ec_mps_closes_the_loop_on_reanalysis():
    async def _run():
        # 1. Explicit confirmed_formulation via MedicationCaseItem
        req_explicit = AnalyzeRequest(
            medications=["Micofenolato", "Omeprazol"],
            medication_entries=[
                MedicationCaseItem(name="Micofenolato", confirmed_formulation="mycophenolate_ec_mps"),
            ],
            use_live_apis=False,
        )
        res1 = await run_analysis(req_explicit)
        mmf_d = next(d.drug for d in res1.drugs if d.drug.inn_en == "mycophenolate")
        assert mmf_d.confirmed_formulation == "mycophenolate_ec_mps"
        mmf_ix = [i for i in res1.interactions if set(i.involved_drugs_en) == {"mycophenolate", "omeprazole"}]
        assert len(mmf_ix) == 1
        assert mmf_ix[0].actionability_tier == "reference_only"
        assert mmf_ix[0].severity == "minor"

        # 2. Auto-detect via brand input "Myfortic 360 mg"
        req_brand = AnalyzeRequest(
            medications=["Myfortic 360 mg", "Omeprazol"],
            use_live_apis=False,
        )
        res2 = await run_analysis(req_brand)
        mmf_d2 = next(d.drug for d in res2.drugs if d.drug.inn_en == "mycophenolate")
        assert mmf_d2.confirmed_formulation == "mycophenolate_ec_mps"
        mmf_ix2 = [i for i in res2.interactions if set(i.involved_drugs_en) == {"mycophenolate", "omeprazole"}]
        assert len(mmf_ix2) == 1 and mmf_ix2[0].actionability_tier == "reference_only"

    asyncio.run(_run())


def test_e2e_therapeutic_abandonment_guard_and_scarcity_target_profile():
    # 1. Metformina + Espironolactona under hyperkalemia must rescue via Furosemida/enabler, NEVER silently abandon HTN!
    req = RegimenOptimizeRequest(
        medications=["Metformina", "Espironolactona"],
        profile=PatientProfileInput(
            is_hospital_setting=True,
            renal_status="moderate_ckd",
            metabolic_flags=["hyperkalemia"],
        ),
        use_live_apis=False,
    )
    resp = run_regimen_optimization(req)
    assert resp.default_full_bundle is not None
    assert resp.default_full_bundle.pathology_coverage_preserved is True
    assert not any(
        s.action_type == "pause_temporary" and s.source_drug_inn_en == "spironolactone"
        for s in resp.default_full_bundle.steps
    )

    # 2. Scarcity: exclude ALL direct K+-safe rescue options -> emits auditable E3 TargetMechanisticProfile!
    req_scarcity = RegimenOptimizeRequest(
        medications=["Losartán", "Metformina"],
        excluded_candidate_inns=[
            "patiromer", "sodium zirconium cyclosilicate", "furosemide", "torasemide",
            "doxazosin", "hydralazine", "clonidine", "amlodipine", "nifedipine", "felodipine", "lercanidipine",
            "hydrochlorothiazide", "chlorthalidone", "indapamide", "diltiazem", "verapamil",
            "metoprolol", "bisoprolol", "nebivolol", "atenolol", "labetalol", "methyldopa", "prazosin", "moxonidine",
        ],
        profile=PatientProfileInput(
            is_hospital_setting=True,
            renal_status="moderate_ckd",
            metabolic_flags=["hyperkalemia"],
        ),
        use_live_apis=False,
    )
    resp_sc = run_regimen_optimization(req_scarcity)
    los_p = next(p for p in resp_sc.conflict_problems if "losart" in p.title_es.lower())
    assert los_p.dead_end_reason_code == "D4_LOCAL_SCARCITY"
    assert los_p.target_mechanistic_profile is not None
    assert los_p.target_mechanistic_profile.epistemic_layer == "E3_EXPLORATORY"
    assert len(los_p.target_mechanistic_profile.excluded_pathways_es) >= 2


def test_e2e_honest_pgx_context_and_zero_shot_projection():
    prof = PatientProfileInput()
    pgx_dul = _describe_pgx_context("amitriptyline", "duloxetine", prof)
    assert pgx_dul is not None and "CYP2D6" in pgx_dul
    assert "evita la dependencia farmacogenética" not in pgx_dul

    pgx_dep = _describe_pgx_context("omeprazole", None, prof, action_type="deprescribe")
    assert pgx_dep is not None and "aumentar dosis" not in pgx_dep.lower()

    sota = NormalizedDrug(
        input_query="Sotagliflozina",
        inn_en="sotagliflozina",
        inn_es="Sotagliflozina",
        resolved=False,
        resolution_source="unresolved",
    )
    proj = project_physiological_state([sota], prof)
    assert len(proj.zero_shot_risk_notes_es) == 1
    assert "A10BK" in infer_mechanistic_tensor("Sotagliflozina").atc4
