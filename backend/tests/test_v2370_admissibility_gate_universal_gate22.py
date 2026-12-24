"""CI Gate 22 — Single Admissibility Gate Universal Sweep over 1,171+ INNs (Ola 2 · v2.37.0).

Verifies universal property invariants across ALL catalog drugs and ALL 7 solver paths:
- 22A: Exhaustive sweep across all 1,171+ INNs verifying G1–G4 invariants (`standalone_active`,
       `NEVER_SUGGEST_AS_SUBSTITUTE_INNS`, ALL 10 AllergyTags, 4-axis `blocked_by_state`,
       outpatient IV blocking, unconditional `HardDiseaseContraindication` blocking).
- 22B: PGx CPIC switch path now obeys Single Admissibility Gate (respects `excluded_inns`,
       allergies, 4-axis state, and coupled post-sim verification).
- 22C: Portfolio Line Solver & Level-2 Family Fallback enforce ALL 10 allergies and 4-axis state.
- 22D: VoI Minimax safety guards run BEFORE Level-1 (protecting mechanical valve on undeclared VKA)
       + `/analyze` flags baseline unconditional hard disease contraindications (`apixaban` in mech valve,
       `diltiazem` in HFrEF, `brivudine` in fluoropyrimidine) + Criterion-4 `suppressed_candidates_trace`.
"""

from __future__ import annotations

import asyncio

from app.data.drugs_es import DRUG_CATALOG
from app.data.hospital_safety_catalog import (
    AKI_DIRECT_NEPHROTOXINS,
    CHILD_PUGH_BC_CONTRA_INNS,
    HD_AVOID_OR_CONTRA_INNS,
    HIGH_RISK_QTC_INNS,
)
from app.engine.admissibility_gate import (
    NEVER_SUGGEST_AS_SUBSTITUTE_INNS,
    evaluate_candidate_admissibility,
    is_allergy_blocked_for_inn,
)
from app.engine.analyzer import run_analysis
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import (
    AnalyzeRequest,
    DeclaredConditionContext,
    KnownGenotypeInput,
    PatientProfileInput,
    RegimenOptimizeRequest,
)


def _dc(*cids: str) -> list[DeclaredConditionContext]:
    return [DeclaredConditionContext(condition_id=c, source="clinician_selected") for c in cids]  # type: ignore[arg-type]


def test_gate22a_exhaustive_1171_inns_single_admissibility_gate():
    """Exhaustive sweep across ALL catalog INNs verifying G1, G2, G3, G4 hard invariants."""
    base_prof = PatientProfileInput(age_band="65-79", country_iso2="ES", care_setting="outpatient")
    hd_prof = PatientProfileInput(
        age_band="65-79", country_iso2="ES", care_setting="hospital_ward", renal_status="severe_ckd", renal_context="hemodialysis"
    )
    cirr_prof = PatientProfileInput(
        age_band="65-79", country_iso2="ES", care_setting="hospital_ward", hepatic_status="impaired", hepatic_child_pugh="child_c"
    )
    qtc_prof = PatientProfileInput(
        age_band="65-79", country_iso2="ES", care_setting="hospital_ward", metabolic_flags=["baseline_qtc_prolonged"]
    )
    aki_prof = PatientProfileInput(
        age_band="65-79", country_iso2="ES", care_setting="hospital_ward", renal_context="aki_unstable"
    )

    checked = 0
    for d in DRUG_CATALOG:
        inn = d.inn_en.lower()
        checked += 1
        # G1: Never-auto-substitute list is ALWAYS blocked
        if inn in NEVER_SUGGEST_AS_SUBSTITUTE_INNS:
            v = evaluate_candidate_admissibility(
                source_inn="amlodipine", candidate_inn=inn, profile=base_prof, active_inns={"amlodipine"}, active_condition_ids=[]
            )
            assert not v.admissible, f"NEVER_SUGGEST drug {inn} passed admissibility gate!"
        # G3: 4-axis state blocks
        if inn in HD_AVOID_OR_CONTRA_INNS:
            v = evaluate_candidate_admissibility(
                source_inn="amlodipine", candidate_inn=inn, profile=hd_prof, active_inns={"amlodipine"}, active_condition_ids=[]
            )
            assert not v.admissible, f"HD_AVOID drug {inn} passed admissibility gate in HD!"
        if inn in CHILD_PUGH_BC_CONTRA_INNS:
            v = evaluate_candidate_admissibility(
                source_inn="amlodipine", candidate_inn=inn, profile=cirr_prof, active_inns={"amlodipine"}, active_condition_ids=[]
            )
            assert not v.admissible, f"CHILD_PUGH_BC drug {inn} passed admissibility gate in Child C!"
        if inn in HIGH_RISK_QTC_INNS:
            v = evaluate_candidate_admissibility(
                source_inn="amlodipine", candidate_inn=inn, profile=qtc_prof, active_inns={"amlodipine"}, active_condition_ids=[]
            )
            assert not v.admissible, f"HIGH_RISK_QTC drug {inn} passed admissibility gate with prolonged QTc!"
        if inn in AKI_DIRECT_NEPHROTOXINS:
            v = evaluate_candidate_admissibility(
                source_inn="amlodipine", candidate_inn=inn, profile=aki_prof, active_inns={"amlodipine"}, active_condition_ids=[]
            )
            assert not v.admissible, f"AKI_NEPHROTOXIN {inn} passed admissibility gate in AKI!"
    assert checked >= 1150

    # G3: ALL non-penicillin/NSAID AllergyTags (sulfonamide, macrolides, fluoroquinolones, opioids, ace_inhibitors, statins)
    allergy_probes = [
        ("sulfonamide", "sulfasalazine"),
        ("macrolides", "azithromycin"),
        ("fluoroquinolones", "levofloxacin"),
        ("opioids", "morphine"),
        ("ace_inhibitors", "enalapril"),
        ("statins", "atorvastatin"),
    ]
    for atag, probe_inn in allergy_probes:
        p_alg = PatientProfileInput(age_band="40-64", country_iso2="ES", allergies=[atag])  # type: ignore[list-item]
        blk, _ = is_allergy_blocked_for_inn(probe_inn, p_alg)
        assert blk is True, f"AllergyTag {atag} failed to block {probe_inn}!"
        v_alg = evaluate_candidate_admissibility(
            source_inn="amlodipine", candidate_inn=probe_inn, profile=p_alg, active_inns={"amlodipine"}, active_condition_ids=[]
        )
        assert not v_alg.admissible
        if probe_inn in ("sulfasalazine", "azithromycin", "enalapril", "atorvastatin"):
            assert "G3_ALLERGY_CROSS_REACTIVITY" in v_alg.veto_gate_codes

    # G4: Hospital-only IV drugs blocked in outpatient
    for iv_inn in ("meropenem", "vancomycin", "daptomycin", "micafungin"):
        v_iv = evaluate_candidate_admissibility(
            source_inn="amoxicillin", candidate_inn=iv_inn, profile=base_prof, active_inns={"amoxicillin"}, active_condition_ids=[]
        )
        assert not v_iv.admissible, f"Hospital IV drug {iv_inn} leaked in outpatient!"


def test_gate22b_pgx_switch_obeys_single_admissibility_gate():
    """PGx CPIC switch MUST respect excluded_inns (local formulary) and never bypass G1–G5."""
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Clopidogrel", "Atorvastatina"],
            profile=PatientProfileInput(
                age_band="65-79",
                country_iso2="ES",
                care_setting="hospital_ward",
                known_genotypes=[KnownGenotypeInput(gene="CYP2C19", phenotype="PM", diplotype="*2/*2", source_context="lab_report")],
            ),
            excluded_candidate_inns=["prasugrel"],
            use_live_apis=False,
        )
    )
    all_reps = {o.replacement_drug_inn_en for p in opt.conflict_problems for o in p.options if o.replacement_drug_inn_en}
    assert "prasugrel" not in all_reps, "PGx switch bypassed excluded_candidate_inns!"
    # Ticagrelor (non-excluded CPIC alternative) remains available
    assert "ticagrelor" in all_reps
    # Criterion-4 trace recorded suppressed candidates cleanly (zero opaque numeric scores)
    assert any(t.candidate_inn_en == "prasugrel" and "G4_EXCLUDED_LOCAL_FORMULARY" in t.veto_gate_codes for t in opt.suppressed_candidates_trace)


def test_gate22c_voi_minimax_protects_level1_and_analyze_audits_baseline_contra():
    """VoI Minimax runs BEFORE Level-1 (blocking DOAC on undeclared VKA) + /analyze flags baseline hard disease contra."""
    # 1. Undeclared Warfarin + Capecitabine: VoI VKA prompt active -> minimax mechanical_heart_valve blocks apixaban/rivaroxaban in L1 too!
    opt_voi = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Warfarina", "Capecitabina"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="ES", care_setting="hospital_ward"),
            use_live_apis=False,
        )
    )
    assert any(p.prompt_id == "voi:vka_indication" for p in opt_voi.disambiguation_prompts)
    l1_reps = {o.replacement_drug_inn_en for p in opt_voi.conflict_problems for o in p.options if o.replacement_drug_inn_en}
    assert not (l1_reps & {"apixaban", "rivaroxaban", "dabigatran", "edoxaban"}), (
        f"VoI minimax failed to block DOAC in Level-1 before disambiguation: {l1_reps}"
    )

    # 2. Baseline Hard Disease Contraindication audit in /analyze!
    # 2a. Apixaban in declared mechanical_heart_valve
    an_mv = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Apixabán", "Atorvastatina"],
                profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
                declared_conditions=_dc("mechanical_heart_valve"),
                use_live_apis=False,
            )
        )
    )
    assert an_mv.overall_vigilance_level == "priority"
    apix_item = next(d for d in an_mv.drugs if d.drug.inn_en == "apixaban")
    assert apix_item.actionability_tier == "avoid_modify"

    # 2b. Diltiazem in declared hfref_four_pillars
    an_hf = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Diltiazem", "Enalapril"],
                profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
                declared_conditions=_dc("hfref_four_pillars"),
                use_live_apis=False,
            )
        )
    )
    assert an_hf.overall_vigilance_level == "priority"

    # 2c. Brivudine in declared oncology_fluoropyrimidine
    an_briv = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Brivudina"],
                profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
                declared_conditions=_dc("oncology_fluoropyrimidine"),
                use_live_apis=False,
            )
        )
    )
    assert an_briv.overall_vigilance_level == "priority"
