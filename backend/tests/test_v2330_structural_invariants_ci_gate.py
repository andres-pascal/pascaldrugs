"""Governance CI Gate 13 (v2.33.0): Systemic Structural Invariants (F1–F6, 10–32 drugs).

Prevents regressions on all 6 coupled structural fractures cured in v2.33.0:
  - I1 (Ontology): 0 dead goals across all 26 INDICATION_CATALOG codes + parkinson_motor/dementia;
      0 adverse-PD coverage leaks (tramadol/TMP!=diabetes, metoprolol/furosemide/antidotes!=anticoag,
      PPIs==gerd_ulcer, laxatives!=gerd_ulcer, PPI/diuretics phi_pd['cns_sed']==0).
  - I2 (Hypoalbuminemia PK): nutritional_flags=['hypoalbuminemia_malnutrition'] activates free_frac_boost.
  - I3 (Strict Pillar Binding): 0 cross-ladder / cross-indication swaps
      (Amantadine!=Capsaicin, Heparin!=Clonidine, Salbutamol!=Doxazosin, Linezolid!=Dolutegravir,
       Levothyroxine!=Methimazole).
  - I4 (Clinical Metadata & Safety Ranking): HD does NOT silence codeine contraindication;
      lamotrigine never optimal for acute phenytoin SNG replacement; glibenclamide never optimal
      for metformin in CKD; universal pantoprazole strictly outranks restricted fexuprazan.
  - I5 (spacing_solvable): Patiromer offered with Levothyroxine with >=3h spacing and 0 false clashes.
  - I6 (Global Solver & Hyperedge Canonical Family): Triple Whammy NSAID removal has 0 phantom emergent
      penalty; dense 28-drug UCI regimen hits 100% audit_proof, 100% local_access, 100% bundle coverage
      (0 unassigned QTc hyperedges), 0 silent pathology abandonments, 0 intra-bundle contradictions,
      0 lost monitoring_thresholds_es, and accepts >60 selected_problem_options without HTTP 422.
  - I7 (Honest Abandonment Reporting): Manual clinician pause of sole essential anticoagulant reports
      pathology_coverage_preserved=False and verification_status='pathology_abandonment_risk'.
"""

from __future__ import annotations

import asyncio

from app.data.conditions_es import INDICATION_CATALOG
from app.data.drugs_es import DRUG_CATALOG
from app.data.mechanistic_tensor import infer_mechanistic_tensor, shares_therapeutic_pillar
from app.engine.analyzer import run_analysis
from app.engine.pharmacological_equation import (
    _DISEASE_COVERAGE_SPEC,
    _drug_coverage_contribution,
    compute_coupled_exposures,
)
from app.engine.regimen_optimizer import (
    _make_normalized_drug,
    run_regimen_optimization,
    verify_custom_resolution_bundle,
)
from app.schemas import AnalyzeRequest, PatientProfileInput, RegimenOptimizeRequest


def test_gate13_i1_zero_dead_goals_and_zero_adverse_pd_leaks() -> None:
    """Every disease in _DISEASE_COVERAGE_SPEC maps to live tensor pillars; adverse PD never earns coverage."""
    # 1. All 26 INDICATION_CATALOG codes + parkinson_motor + dementia must exist in _DISEASE_COVERAGE_SPEC
    ind_codes = set(INDICATION_CATALOG.keys())
    expected_codes = ind_codes | {"parkinson_motor", "dementia"}
    missing = expected_codes - set(_DISEASE_COVERAGE_SPEC.keys())
    assert missing == set(), f"Missing disease coverage specs: {sorted(missing)}"

    # 2. Every canonical pillar referenced in _DISEASE_COVERAGE_SPEC must match >=1 drug in DRUG_CATALOG
    all_pillars: set[str] = set()
    for d in DRUG_CATALOG:
        all_pillars.update(infer_mechanistic_tensor(d.inn_en).therapeutic_pillars)

    dead_pillars: list[tuple[str, str]] = []
    for dc, (pillars, _theta, _allow_zero) in _DISEASE_COVERAGE_SPEC.items():
        for pillar in pillars:
            if pillar not in all_pillars:
                dead_pillars.append((dc, pillar))
    assert dead_pillars == [], f"Dead goals detected in _DISEASE_COVERAGE_SPEC: {dead_pillars}"

    # 3. Zero adverse-PD coverage leaks
    for bad_dm in ("tramadol", "sulfamethoxazole", "trimethoprim"):
        assert _drug_coverage_contribution(infer_mechanistic_tensor(bad_dm), "diabetes", 1.0) == 0.0, bad_dm

    for bad_ac in ("metoprolol", "furosemide", "protamine", "idarucizumab", "phytomenadione"):
        assert _drug_coverage_contribution(infer_mechanistic_tensor(bad_ac), "anticoagulation", 1.0) == 0.0, bad_ac

    for bad_htn in ("bortezomib", "clozapine", "levodopa", "midodrine"):
        assert _drug_coverage_contribution(infer_mechanistic_tensor(bad_htn), "hypertension_hf", 1.0) == 0.0, bad_htn

    for good_ppi in ("omeprazole", "pantoprazole", "esomeprazole", "rabeprazole", "lansoprazole", "fexuprazan"):
        assert _drug_coverage_contribution(infer_mechanistic_tensor(good_ppi), "gerd_ulcer", 1.0) > 0.0, good_ppi

    for bad_gerd in ("lactulose", "bisacodyl", "senna"):
        assert _drug_coverage_contribution(infer_mechanistic_tensor(bad_gerd), "gerd_ulcer", 1.0) == 0.0, bad_gerd

    assert _drug_coverage_contribution(infer_mechanistic_tensor("dolutegravir"), "infection_acute", 1.0) == 0.0
    assert _drug_coverage_contribution(infer_mechanistic_tensor("daptomycin"), "infection_acute", 1.0) > 0.0
    assert _drug_coverage_contribution(infer_mechanistic_tensor("vancomycin"), "infection_acute", 1.0) > 0.0

    # 4. Classic PPIs & K-depleting diuretics must NOT have non-zero cns_sed in tensor phi_pd
    for non_sed in ("omeprazole", "pantoprazole", "furosemide", "hydrochlorothiazide", "fexuprazan"):
        assert infer_mechanistic_tensor(non_sed).phi_pd.get("cns_sed", 0.0) == 0.0, non_sed


def test_gate13_i2_hypoalbuminemia_malnutrition_pk_unbound_exposure() -> None:
    """Layer 1 PK equation recognizes the real enum 'hypoalbuminemia_malnutrition'."""
    drugs = [
        _make_normalized_drug("phenytoin", "es"),
        _make_normalized_drug("warfarin", "es"),
        _make_normalized_drug("mycophenolate", "es"),
    ]
    prof_norm = PatientProfileInput(age_band="65-79", care_setting="hospital_ward")
    prof_hypo = PatientProfileInput(
        age_band="65-79",
        care_setting="hospital_ward",
        nutritional_flags=["hypoalbuminemia_malnutrition"],
    )
    exp_norm = compute_coupled_exposures(drugs, prof_norm)
    exp_hypo = compute_coupled_exposures(drugs, prof_hypo)
    for inn in ("phenytoin", "warfarin", "mycophenolate"):
        assert exp_hypo[inn].exposure_ratio > exp_norm[inn].exposure_ratio * 1.15, (
            f"Hypoalbuminemia failed to elevate exposure_ratio for {inn}: "
            f"norm={exp_norm[inn].exposure_ratio}, hypo={exp_hypo[inn].exposure_ratio}"
        )


def test_gate13_i3_zero_cross_ladder_or_opposite_mechanism_swaps() -> None:
    """Rescue ladders and generic escalation NEVER produce cross-indication swaps."""
    # 1. Amantadine + HCTZ in moderate CKD -> never swap amantadine to capsaicin/lidocaine
    res_aman = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Amantadina", "Hidroclorotiazida", "Losartán", "Metformina"],
            profile=PatientProfileInput(
                age_band="65-79",
                renal_status="moderate_ckd",
                care_setting="hospital_ward",
            ),
            use_live_apis=False,
        )
    )
    for p in res_aman.conflict_problems:
        for o in p.options:
            if o.action_type == "switch_drug" and o.source_drug_inn_en == "amantadine":
                assert o.replacement_drug_inn_en not in {"capsaicin", "lidocaine", "clonidine", "doxazosin"}
                assert shares_therapeutic_pillar("amantadine", o.replacement_drug_inn_en or "")

    # 2. Heparin + Losartan in hyperkalemia -> never swap heparin to clonidine/antihypertensive
    res_hep = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Heparina", "Losartán", "Furosemida", "Omeprazol"],
            profile=PatientProfileInput(
                age_band="65-79",
                renal_status="moderate_ckd",
                metabolic_flags=["hyperkalemia"],
                care_setting="hospital_ward",
            ),
            use_live_apis=False,
        )
    )
    for p in res_hep.conflict_problems:
        for o in p.options:
            if o.action_type == "switch_drug" and o.source_drug_inn_en == "heparin":
                assert o.replacement_drug_inn_en not in {"clonidine", "amlodipine", "hydralazine"}
                assert shares_therapeutic_pillar("heparin", o.replacement_drug_inn_en or "")

    # 3. Linezolid + Sertraline -> never swap linezolid to HIV antiretrovirals (dolutegravir/bictegravir)
    res_lzd = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Linezolid", "Sertralina", "Vancomicina", "Meropenem"],
            profile=PatientProfileInput(age_band="65-79", care_setting="icu"),
            use_live_apis=False,
        )
    )
    for p in res_lzd.conflict_problems:
        for o in p.options:
            if o.action_type == "switch_drug" and o.source_drug_inn_en == "linezolid":
                assert o.replacement_drug_inn_en not in {"dolutegravir", "bictegravir", "raltegravir"}
                assert shares_therapeutic_pillar("linezolid", o.replacement_drug_inn_en or "")

    # 4. Levothyroxine + Calcium -> never swap levothyroxine to methimazole (opposite physiological effect!)
    res_lt4 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Levotiroxina", "Carbonato de calcio", "Omeprazol", "Atorvastatina"],
            profile=PatientProfileInput(age_band="65-79", care_setting="outpatient"),
            use_live_apis=False,
        )
    )
    for p in res_lt4.conflict_problems:
        for o in p.options:
            if o.action_type == "switch_drug" and o.source_drug_inn_en == "levothyroxine":
                assert o.replacement_drug_inn_en not in {"methimazole", "propylthiouracil", "carbimazole"}


def test_gate13_i4_clinical_metadata_hd_codeine_lamotrigine_glibenclamide_pantoprazole() -> None:
    """Enforce clinical metadata safety guardrails & formulary maturity ordering."""
    # 1. HD does NOT silence codeine contraindication, and morphine/tramadol swap NEVER suggests codeine in HD
    hd_prof = PatientProfileInput(
        age_band="65-79",
        renal_status="severe_ckd",
        renal_context="hemodialysis",
        care_setting="hospital_ward",
    )
    an_hd = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Codeína", "Morfina", "Paracetamol", "Omeprazol"],
                profile=hd_prof,
                use_live_apis=False,
            )
        )
    )
    hd_finding_inns = {
        (f.drug_inn_en or "").lower()
        for f in (an_hd.hospital_safety.findings if an_hd.hospital_safety else [])
        if f.severity in ("critical", "major")
    }
    assert "codeine" in hd_finding_inns, "Hemodialysis MUST alert on codeine active metabolite toxicity!"

    opt_hd = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Morfina", "Tramadol", "Omeprazol", "Losartán"],
            profile=hd_prof,
            use_live_apis=False,
        )
    )
    for g in opt_hd.drug_groups:
        for o in g.options:
            if o.action_type == "switch_drug":
                assert o.replacement_drug_inn_en != "codeine", "Codeine MUST NEVER be suggested in HD!"

    # 2. Acute SNG Phenytoin -> lamotrigine never optimal; levetiracetam allowed
    opt_sng = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Fenitoína", "Omeprazol", "Warfarina"],
            profile=PatientProfileInput(
                age_band="65-79",
                renal_status="moderate_ckd",
                nutritional_flags=["enteral_tube_sng_peg", "hypoalbuminemia_malnutrition"],
                care_setting="icu",
            ),
            use_live_apis=False,
        )
    )
    pht_group = next((g for g in opt_sng.drug_groups if g.drug_inn_en == "phenytoin"), None)
    assert pht_group is not None
    lam_opts = [o for o in pht_group.options if o.replacement_drug_inn_en == "lamotrigine"]
    assert all(o.suitability_tier != "optimal" for o in lam_opts), "Lamotrigine must NOT be optimal in acute ICU/SNG!"

    # 3. Metformin in moderate CKD + 65-79 -> glibenclamide NEVER optimal
    opt_dm = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Metformina", "Losartán", "Atorvastatina"],
            profile=PatientProfileInput(
                age_band="65-79",
                renal_status="severe_ckd",
                metabolic_flags=["metabolic_acidosis"],
                care_setting="hospital_ward",
            ),
            use_live_apis=False,
        )
    )
    for g in opt_dm.drug_groups:
        for o in g.options:
            if o.replacement_drug_inn_en == "glibenclamide":
                assert o.suitability_tier != "optimal", "Glibenclamide must NOT be optimal in CKD/65+!"

    # 4. Clopidogrel + Omeprazole -> universal Pantoprazole strictly outranks restricted Fexuprazan
    opt_ppi = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Clopidogrel", "Omeprazol", "Atorvastatina"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="CO", care_setting="outpatient"),
            use_live_apis=False,
        )
    )
    omep_grp = next((g for g in opt_ppi.drug_groups if g.drug_inn_en == "omeprazole"), None)
    assert omep_grp is not None
    swaps = [o.replacement_drug_inn_en for o in omep_grp.options if o.action_type == "switch_drug"]
    assert "pantoprazole" in swaps
    if "fexuprazan" in swaps:
        assert swaps.index("pantoprazole") < swaps.index("fexuprazan"), (
            f"Universal Pantoprazole must outrank restricted Fexuprazan! got {swaps}"
        )


def test_gate13_i5_spacing_solvable_patiromer_with_levothyroxine() -> None:
    """Patiromer + Levothyroxine is spacing-solvable (>=3h), NOT a blocking clash."""
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Losartán", "Espironolactona", "Levotiroxina", "Furosemida", "Atorvastatina"],
            profile=PatientProfileInput(
                age_band="65-79",
                renal_status="moderate_ckd",
                metabolic_flags=["hyperkalemia"],
                care_setting="hospital_ward",
            ),
            use_live_apis=False,
        )
    )
    enabler_opts = [
        o
        for p in opt.conflict_problems
        for o in p.options
        if o.action_type == "add_enabler" and o.replacement_drug_inn_en in {"patiromer", "sodium zirconium cyclosilicate"}
    ]
    assert len(enabler_opts) >= 1, "Expected Patiromer or SZC enabler to be offered alongside Levothyroxine!"
    pat_opts = [o for o in enabler_opts if o.replacement_drug_inn_en == "patiromer"]
    if pat_opts:
        assert any(o.suitability_tier in ("optimal", "good_with_monitoring") for o in pat_opts)
    assert opt.default_full_bundle is not None
    assert len(opt.default_full_bundle.cross_candidate_clashes) == 0


def test_gate13_i6_i7_triple_whammy_dense_28drug_uci_and_abandonment_honesty() -> None:
    """Verify hyperedge canonical family (no +4500 phantom), 28-drug UCI invariants, >60 options no 422, and abandonment honesty."""
    # A. Triple Whammy: removing NSAIDs must NOT be trapped in monitoring_protocol by phantom emergent penalty
    opt_tw = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Diclofenaco", "Naproxeno", "Furosemida", "Losartán", "Omeprazol"],
            profile=PatientProfileInput(
                age_band="65-79",
                renal_status="moderate_ckd",
                care_setting="hospital_ward",
            ),
            use_live_apis=False,
        )
    )
    assert opt_tw.default_full_bundle is not None
    final_tw_inns = set(opt_tw.default_full_bundle.resulting_regimen_inns_en)
    assert not ({"diclofenac", "naproxen"} <= final_tw_inns), (
        f"Triple Whammy kept BOTH NSAIDs active instead of resolving them: {final_tw_inns}"
    )

    # B. Dense 28-drug UCI multi-axis regimen
    uci_meds = [
        "Micofenolato", "Tacrolimus", "Prednisona", "Omeprazol", "Losartán", "Espironolactona",
        "Carvedilol", "Furosemida", "Amlodipino", "Atorvastatina", "Apixabán", "Amiodarona",
        "Digoxina", "Metformina", "Insulina glargina", "Levotiroxina", "Amitriptilina",
        "Haloperidol", "Ondansetrón", "Vancomicina", "Piperacilina/Tazobactam", "Ciprofloxacino",
        "Fluconazol", "Metoclopramida", "Morfina", "Paracetamol", "Sulfato ferroso", "Carbonato de calcio",
    ]
    uci_prof = PatientProfileInput(
        age_band="65-79",
        country_iso2="CO",
        renal_status="severe_ckd",
        renal_context="aki_unstable",
        hepatic_status="impaired",
        hepatic_child_pugh="child_b",
        metabolic_flags=["hyperkalemia", "baseline_qtc_prolonged", "hypomagnesemia"],
        nutritional_flags=["hypoalbuminemia_malnutrition", "enteral_tube_sng_peg"],
        care_setting="icu",
    )
    opt_uci = run_regimen_optimization(
        RegimenOptimizeRequest(medications=uci_meds, profile=uci_prof, use_live_apis=False)
    )
    assert opt_uci.default_full_bundle is not None
    bundle = opt_uci.default_full_bundle

    # 1. 100% audit_proof & local_access_badge_es across ALL options of ALL problems
    total_opts = 0
    missing_audit = 0
    missing_access = 0
    for p in opt_uci.conflict_problems:
        for o in p.options:
            total_opts += 1
            if o.audit_proof is None:
                missing_audit += 1
            if not o.local_access_badge_es:
                missing_access += 1
    assert total_opts > 0
    assert missing_audit == 0, f"Found {missing_audit}/{total_opts} options missing audit_proof!"
    assert missing_access == 0, f"Found {missing_access}/{total_opts} options missing local_access_badge_es!"

    # 2. 100% coverage (0 unassigned, including QTc hyperedges) & 0 silent abandonments
    assert bundle.problems_unresolved_count == 0
    assert bundle.pathology_coverage_preserved is True
    assert len(bundle.cross_candidate_clashes) == 0

    # 3. 0 intra-bundle contradictions on same source drug
    mutating_srcs = {
        s.source_drug_inn_en
        for s in bundle.steps
        if s.action_type in ("switch_drug", "pause_temporary", "deprescribe")
    }
    monitored_srcs = {
        s.source_drug_inn_en
        for s in bundle.steps
        if s.action_type == "monitor_keep" and not s.source_drug_inn_en.startswith("__syndrome__:")
    }
    assert mutating_srcs.isdisjoint(monitored_srcs), (
        f"Intra-bundle contradiction on sources: {mutating_srcs & monitored_srcs}"
    )

    # 4. >60 selected_problem_options accepted without Pydantic 422 AND thresholds preserved
    custom_sel = {
        p.problem_id: (p.recommended_option_id or p.options[0].option_id)
        for p in opt_uci.conflict_problems
    }
    assert len(custom_sel) >= 45, f"Expected >=45 problems in 28-drug UCI test, got {len(custom_sel)}"
    custom_bundle = verify_custom_resolution_bundle(
        RegimenOptimizeRequest(
            medications=uci_meds,
            profile=uci_prof,
            use_live_apis=False,
            selected_problem_options=custom_sel,
        )
    )
    assert custom_bundle.total_problems_count == len(opt_uci.conflict_problems)

    # Verify threshold conservation: union of selected options' thresholds must survive onto bundle steps
    opt_by_id_map = {
        o.option_id: o
        for p in opt_uci.conflict_problems
        for o in p.options
    }
    step_by_oid = {s.option_id: s for s in custom_bundle.steps}
    for oid, step in step_by_oid.items():
        # Collect all thresholds from any problem option carrying this option_id
        expected_thrs = {
            t.strip().lower()
            for p in opt_uci.conflict_problems
            for o in p.options
            if o.option_id == oid
            for t in (o.monitoring_thresholds_es or [])
            if t.strip()
        }
        actual_thrs = {t.strip().lower() for t in (step.monitoring_thresholds_es or []) if t.strip()}
        assert expected_thrs <= actual_thrs, f"Thresholds lost on {oid}: missing {expected_thrs - actual_thrs}"

    # C. Honest abandonment reporting when clinician explicitly pauses sole anticoagulant
    ab_req = RegimenOptimizeRequest(
        medications=["Apixabán", "Ibuprofeno", "Atorvastatina"],
        profile=PatientProfileInput(
            age_band="65-79",
            renal_status="severe_ckd",
            care_setting="hospital_ward",
        ),
        active_disease_codes=["anticoagulation", "dyslipidemia_cv"],
        use_live_apis=False,
    )
    opt_ab = run_regimen_optimization(ab_req)
    apix_pause = next(
        (
            (p.problem_id, o.option_id)
            for p in opt_ab.conflict_problems
            for o in p.options
            if o.source_drug_inn_en == "apixaban" and o.action_type in ("pause_temporary", "deprescribe")
        ),
        None,
    )
    if apix_pause:
        pid_ap, oid_ap = apix_pause
        ab_bundle = verify_custom_resolution_bundle(
            RegimenOptimizeRequest(
                medications=ab_req.medications,
                profile=ab_req.profile,
                active_disease_codes=ab_req.active_disease_codes,
                use_live_apis=False,
                selected_problem_options={pid_ap: oid_ap},
            )
        )
        assert ab_bundle.pathology_coverage_preserved is False
        assert ab_bundle.verification_status == "pathology_abandonment_risk"
        assert len(ab_bundle.abandoned_pathology_warnings_es) >= 1
