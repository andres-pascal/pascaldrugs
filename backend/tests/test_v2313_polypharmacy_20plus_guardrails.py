"""Permanent regression guardrails for v2.31.3 (>=20-drug multi-axis polypharmacy P0 & P1 fixes)."""

from __future__ import annotations

import time

from app.engine.ddi_engine import analyze_concomitant_interactions
from app.engine.pharmacological_graph import _NEVER_SUGGEST_AS_SUBSTITUTE_INNS
from app.engine.regimen_optimizer import _classify_anchor_tier, run_regimen_optimization
from app.schemas import NormalizedDrug, PatientProfileInput, RegimenOptimizeRequest


def test_v2313_thiamine_refeeding_prophylaxis_resolves_with_zero_opt_eq_zero():
    """P0-A: Refeeding missing thiamine MUST emit Peldaño 1 add_prophylaxis option and never leave options=[]."""
    req = RegimenOptimizeRequest(
        medications=["Furosemida", "Omeprazol", "Metformina", "Espironolactona"],
        profile=PatientProfileInput(
            renal_status="severe_ckd",
            nutritional_flags=["refeeding_risk", "hypoalbuminemia_malnutrition"],
            care_setting="hospital_ward",
        ),
    )
    resp = run_regimen_optimization(req)
    thiamine_probs = [p for p in resp.conflict_problems if "tiamina" in p.title_es.lower() or "thiamine" in p.problem_id.lower()]
    assert thiamine_probs, "Expected refeeding thiamine problem to be present"
    for tp in thiamine_probs:
        assert len(tp.options) >= 1, f"Zero options on {tp.problem_id}"
        assert any(o.action_type == "add_prophylaxis" for o in tp.options)
    assert resp.default_full_bundle is not None
    assert resp.default_full_bundle.problems_unresolved_count == 0


def test_v2313_cirrhosis_nsbb_protected_anchor_never_swaps_to_bisoprolol():
    """P0-C: Propranolol in cirrhosis Child-Pugh B/C MUST be protected_anchor and NEVER swap to beta1-selective Bisoprolol."""
    prof = PatientProfileInput(
        hepatic_status="impaired",
        hepatic_child_pugh="child_b",
        metabolic_flags=["baseline_qtc_prolonged", "hypoglycemia_risk"],
        nutritional_flags=["hypoalbuminemia_malnutrition"],
        care_setting="hospital_ward",
    )
    tier, _ = _classify_anchor_tier(
        NormalizedDrug(input_query="Propranolol", inn_en="propranolol", inn_es="Propranolol", resolved=True),
        prof,
    )
    assert tier == "protected_anchor"

    req = RegimenOptimizeRequest(
        medications=[
            "Propranolol", "Espironolactona", "Furosemida", "Lactulosa", "Rifaximina",
            "Omeprazol", "Ibuprofeno", "Alprazolam", "Tramadol", "Amitriptilina",
            "Ondansetrón", "Amiodarona", "Ciprofloxacino", "Warfarina", "Simvastatina",
        ],
        profile=prof,
    )
    resp = run_regimen_optimization(req)
    grp_map = {g.drug_inn_en: g for g in resp.drug_groups}
    if "propranolol" in grp_map:
        assert grp_map["propranolol"].anchor_protection_tier == "protected_anchor"
        swapped_to = {o.replacement_drug_inn_en for o in grp_map["propranolol"].options if o.action_type == "switch_drug"}
        assert not (swapped_to & {"bisoprolol", "metoprolol", "atenolol", "nebivolol"})
    assert resp.default_full_bundle is not None
    for st in resp.default_full_bundle.steps:
        if st.source_drug_inn_en == "propranolol":
            assert st.replacement_drug_inn_en not in {"bisoprolol", "metoprolol", "atenolol", "nebivolol"}


def test_v2313_forbidden_orphan_and_junk_drawer_atc4_swaps_blocked():
    """P0-C: Clopidogrel->Iloprost, Ivabradine->Adenosine, Fluconazole->Terbinafine, Valproate->Vigabatrin, Carbamazepine->Rufinamide blocked."""
    for banned in ("iloprost", "selexipag", "adenosine", "mavacamten", "vigabatrin", "rufinamide", "terbinafine", "paromomycin"):
        assert banned in _NEVER_SUGGEST_AS_SUBSTITUTE_INNS

    req = RegimenOptimizeRequest(
        medications=[
            "Clopidogrel", "Omeprazol", "Ivabradina", "Claritromicina",
            "Fluconazol", "Carbamazepina", "Ácido valproico", "Rifaximina",
        ],
        profile=PatientProfileInput(
            renal_status="moderate_ckd",
            hepatic_status="impaired",
            hepatic_child_pugh="child_b",
            care_setting="hospital_ward",
        ),
    )
    resp = run_regimen_optimization(req)
    all_rep_inns = {
        o.replacement_drug_inn_en
        for g in resp.drug_groups
        for o in g.options
        if o.replacement_drug_inn_en
    }
    assert not (all_rep_inns & {"iloprost", "selexipag", "adenosine", "mavacamten", "vigabatrin", "rufinamide", "terbinafine", "paromomycin"})


def test_v2313_4axis_contraindicated_substitutes_and_dpp4_duplication_blocked():
    """P0-B: Vibegron in hepatic impairment, Zoledronic in severe CKD, Famotidine in AKI/HD, and Linagliptin+Sitagliptin dup MUST NOT enter default bundle."""
    req = RegimenOptimizeRequest(
        medications=[
            "Solifenacina", "Alendronato", "Almagato", "Metformina", "Empagliflozina",
            "Glibenclamida", "Losartán", "Hidroclorotiazida", "Diclofenaco", "Omeprazol",
            "Clopidogrel", "Levotiroxina", "Sevelámero",
        ],
        profile=PatientProfileInput(
            renal_status="severe_ckd",
            renal_context="aki_unstable",
            hepatic_status="impaired",
            hepatic_child_pugh="child_b",
            metabolic_flags=["hyperglycemia_dka", "hypokalemia"],
            nutritional_flags=["hypoalbuminemia_malnutrition", "enteral_tube_sng_peg"],
            care_setting="icu",
        ),
    )
    resp = run_regimen_optimization(req)
    bundle = resp.default_full_bundle
    assert bundle is not None
    step_reps = {s.replacement_drug_inn_en for s in bundle.steps if s.replacement_drug_inn_en}
    assert "vibegron" not in step_reps
    assert "zoledronic acid" not in step_reps
    assert "famotidine" not in step_reps
    assert not ({"linagliptin", "sitagliptin"} <= step_reps)
    assert len(bundle.cross_candidate_clashes) == 0
    assert bundle.problems_unresolved_count == 0


def test_v2313_corticosteroid_doac_does_not_say_coumarin_or_inr():
    """P0 copy fix: Prednisone + Apixaban (DOAC) must NOT call Apixaban a coumarin or mention INR."""
    drugs = [
        NormalizedDrug(input_query="Prednisona", inn_en="prednisone", inn_es="Prednisona", resolved=True),
        NormalizedDrug(input_query="Apixabán", inn_en="apixaban", inn_es="Apixabán", resolved=True),
    ]
    prof = PatientProfileInput(age_band="65-79", country_iso2="CL")
    interactions, _, _, _ = analyze_concomitant_interactions(drugs, prof)
    cort_ac = [i for i in interactions if {"prednisone", "apixaban"} <= set(i.involved_drugs_en)]
    assert cort_ac, "Expected Prednisone + Apixaban GI bleeding interaction"
    for f in cort_ac:
        blob = f"{f.title_es} {f.clinical_detail_es} {f.management_es}".lower()
        assert "cumarínic" not in blob and "inr" not in blob


def test_v2313_dual_anticoag_dedup_preserves_anchor_and_24drug_icu_fast_and_clean():
    """P0-C + P1-E: Dual anticoagulation dedup preserves anchor, zero intra-bundle contradictions, and 24-drug ICU optimizes in <2.5s."""
    req = RegimenOptimizeRequest(
        medications=[
            "Apixabán", "Warfarina", "Metformina", "Empagliflozina", "Semaglutida",
            "Insulina glargina", "Glibenclamida", "Clopidogrel", "Levodopa", "Prednisona",
            "Metoprolol", "Losartán", "Hidroclorotiazida", "Atorvastatina", "Omeprazol",
            "Almagato", "Ketorolaco", "Linezolid", "Furosemida", "Amlodipino",
            "Levotiroxina", "Sevelámero", "Sertralina", "Pantoprazol",
        ],
        profile=PatientProfileInput(
            age_band="65-79",
            renal_status="severe_ckd",
            renal_context="aki_unstable",
            hepatic_status="impaired",
            hepatic_child_pugh="child_b",
            metabolic_flags=["metabolic_acidosis", "hyperglycemia_dka", "hypokalemia"],
            nutritional_flags=["npo_fasting", "refeeding_risk", "hypoalbuminemia_malnutrition"],
            care_setting="icu",
        ),
    )
    t0 = time.perf_counter()
    resp = run_regimen_optimization(req)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    bundle = resp.default_full_bundle
    assert bundle is not None
    assert bundle.problems_unresolved_count == 0
    assert len(bundle.cross_candidate_clashes) == 0
    assert bundle.anchors_preserved is True
    # Zero contradictory actions on same source drug (no simultaneous switch/pause + monitor_keep)
    switched_or_paused = {s.source_drug_inn_en for s in bundle.steps if s.action_type in ("switch_drug", "pause_temporary")}
    kept = {s.source_drug_inn_en for s in bundle.steps if s.action_type == "monitor_keep"}
    assert not (switched_or_paused & kept), f"Contradictory intra-bundle steps on: {switched_or_paused & kept}"
    assert elapsed_ms < 2500.0, f"24-drug ICU optimization took {elapsed_ms:.1f}ms (target <2500ms)"
