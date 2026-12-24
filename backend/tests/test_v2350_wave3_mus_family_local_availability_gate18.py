"""Gate 18 — Ola 3 (v2.35.0): QuickXplain MUS/MCS, ValidatedFunctionalFamily x Local Availability (7 countries + CIMA psum + Overlay) & 3-Level Confidence UI."""

from __future__ import annotations

import json

from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.local_availability import (
    ORDERED_AVAILABILITY_LEVELS,
    classify_route_delivery_class,
    load_local_availability_matrix,
    resolve_multilevel_availability,
)
from app.data.validated_functional_families import (
    TAU_CONS_MIN_THRESHOLD,
    VALIDATED_FUNCTIONAL_FAMILIES,
    _signed_target_cosine,
    evaluate_target_conservation,
    gather_validated_family_candidates,
)
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import (
    DeclaredConditionContext,
    KnownGenotypeInput,
    LocalFormularyOverlayInput,
    PatientProfileInput,
    RegimenOptimizeRequest,
)


def test_gate18_local_availability_matrix_7countries_routes_cima_and_overlay():
    matrix = load_local_availability_matrix()
    drugs = matrix["drugs"]
    assert len(drugs) >= 250
    assert matrix["supported_countries"] == ["CO", "CL", "MX", "PE", "AR", "ES", "BR"]
    assert tuple(matrix["ordered_levels"]) == ORDERED_AVAILABILITY_LEVELS

    # Zero orphan INNs and valid country level codes across all 7 LATAM+ES countries
    for inn, spec in drugs.items():
        assert inn in DRUG_BY_INN_EN, f"Orphan INN in local_availability_matrix.json: {inn}"
        countries = spec["countries"]
        for iso in ("CO", "CL", "MX", "PE", "AR", "ES", "BR"):
            assert countries[iso] in ORDERED_AVAILABILITY_LEVELS, f"Invalid level for {inn}/{iso}"

    # Formulation & country nuance: Acenocoumarol is universal in ES/CL/AR, not_available in CO/BR
    ac_es = resolve_multilevel_availability("acenocoumarol", "ES", "outpatient")
    ac_co = resolve_multilevel_availability("acenocoumarol", "CO", "outpatient")
    assert ac_es.level == "public_formulary_universal" and ac_es.score == 1.0
    assert ac_co.level == "not_available" and ac_co.score == 0.0

    # Mycophenolate preserves MMF vs Myfortic (EC-MPS) formulation nuance
    mmf_co = resolve_multilevel_availability("mycophenolate", "CO", "hospital_ward")
    assert mmf_co.formulation_note_es and "Myfortic" in mmf_co.formulation_note_es

    # Route x Setting enforcement: IV hospital antibiotics strictly incompatible in outpatient, compatible in ward
    mero_out = resolve_multilevel_availability("meropenem", "CO", "outpatient")
    mero_ward = resolve_multilevel_availability("meropenem", "CO", "hospital_ward")
    assert classify_route_delivery_class("meropenem") == "iv_im_hospital"
    assert mero_out.setting_compatible is False and mero_out.score <= 0.15
    assert mero_ward.setting_compatible is True and mero_ward.score >= 0.80

    # Spain live CIMA `psum` supply-shortage drop
    panto_es_ok = resolve_multilevel_availability("pantoprazole", "ES", "outpatient")
    panto_es_sh = resolve_multilevel_availability(
        "pantoprazole", "ES", "outpatient", cima_shortage_inns={"pantoprazole"}
    )
    assert panto_es_ok.level == "public_formulary_universal"
    assert panto_es_sh.level == "supply_shortage_active" and panto_es_sh.is_cima_shortage and panto_es_sh.score <= 0.15

    # Browser LocalFormularyOverlay overrides (preferred & unavailable)
    szc_pe_base = resolve_multilevel_availability("sodium zirconium cyclosilicate", "PE", "hospital_ward")
    szc_pe_pref = resolve_multilevel_availability(
        "sodium zirconium cyclosilicate",
        "PE",
        "hospital_ward",
        preferred_local_inns={"sodium zirconium cyclosilicate"},
    )
    szc_pe_excl = resolve_multilevel_availability(
        "sodium zirconium cyclosilicate",
        "PE",
        "hospital_ward",
        excluded_inns={"sodium zirconium cyclosilicate"},
    )
    assert szc_pe_base.level == "not_available"
    assert szc_pe_pref.is_user_formulary_preferred and szc_pe_pref.score >= 0.90
    assert szc_pe_excl.is_user_formulary_excluded and szc_pe_excl.score == 0.0


def test_gate18_validated_families_tau_cons_signed_polarity_and_condition_bridges():
    assert len(VALIDATED_FUNCTIONAL_FAMILIES) >= 45
    for fam in VALIDATED_FUNCTIONAL_FAMILIES:
        assert fam.members, f"Empty family {fam.family_id}"
        for inn in fam.members:
            assert inn in DRUG_BY_INN_EN, f"Orphan INN {inn} in family {fam.family_id}"

    # Signed target polarity strictly rejects agonist (+1) vs antagonist (-1) flips!
    cos_flip, flipped = _signed_target_cosine({"beta1_receptor": 1.0}, {"beta1_receptor": -1.0})
    assert flipped is True and cos_flip == 0.0
    cos_same, flipped_same = _signed_target_cosine({"beta1_receptor": -1.0}, {"beta1_receptor": -1.0})
    assert flipped_same is False and cos_same == 1.0

    # Non-standalone entities blocked by Dimension 1
    for bad in ("clavulanic acid", "ritonavir", "patiromer", "sulfamethoxazole"):
        res = evaluate_target_conservation(bad, "amoxicillin", [])
        assert res.accepted is False and res.tau_cons == 0.0

    # Condition-guarded AllowedCrossFamilyBridge vetoes (STRICTLY canonical ClinicalConditionCode!):
    from app.data.condition_catalog import CLINICAL_CONDITION_SPECS
    from app.data.validated_functional_families import ALLOWED_CROSS_FAMILY_BRIDGES

    for br in ALLOWED_CROSS_FAMILY_BRIDGES:
        for fc in br.forbidden_conditions:
            assert fc in CLINICAL_CONDITION_SPECS, f"Non-canonical forbidden_condition '{fc}' on bridge {br.from_family_id}->{br.to_family_id}"

    # 1. MRA -> hydralazine/doxazosin/moxonidine BLOCKED in HFrEF & cirrhosis, ALLOWED in resistant HTN
    assert evaluate_target_conservation("hydralazine", "spironolactone", ["hfref_four_pillars"]).accepted is False
    assert evaluate_target_conservation("doxazosin", "spironolactone", ["cirrhosis_ascites"]).accepted is False
    assert evaluate_target_conservation("moxonidine", "spironolactone", ["cirrhosis_ascites"]).accepted is False
    assert evaluate_target_conservation("moxonidine", "spironolactone", ["portal_htn_variceal_prophylaxis"]).accepted is False
    res_htn = evaluate_target_conservation("doxazosin", "spironolactone", [])
    assert res_htn.accepted is True and res_htn.tau_cons >= TAU_CONS_MIN_THRESHOLD and res_htn.is_cross_family_bridge

    # 2. VKA -> DOAC BLOCKED in mechanical heart valve, ALLOWED in non-valvular AF
    assert evaluate_target_conservation("apixaban", "warfarin", ["mechanical_heart_valve"]).accepted is False
    res_af = evaluate_target_conservation("apixaban", "warfarin", ["af_nonvalvular"])
    assert res_af.accepted is True and res_af.tau_cons >= TAU_CONS_MIN_THRESHOLD

    # 3. PPI -> H2RA BLOCKED in LA C/D esophagitis, ALLOWED in uncomplicated GERD
    assert evaluate_target_conservation("famotidine", "omeprazole", ["esophagitis_la_cd_barrett_ugib"]).accepted is False
    assert evaluate_target_conservation("famotidine", "omeprazole", []).accepted is True

    # 4. Zero cross-pillar leaks (ARB NEVER suggests SGLT2i or GLP-1 RA!)
    arb_cands = {r.candidate_inn_en for r in gather_validated_family_candidates("losartan", {"losartan", "metformin"}, [])}
    assert "dapagliflozin" not in arb_cands
    assert "semaglutide" not in arb_cands
    assert "amlodipine" in arb_cands


def test_gate18_quickxplain_mus_mcs_mechanical_valve_capecitabine_dpyd_and_speed():
    req = RegimenOptimizeRequest(
        medications=["Warfarina", "Capecitabina", "Omeprazol"],
        declared_conditions=[
            DeclaredConditionContext(condition_id="mechanical_heart_valve", source="clinician_selected"),
        ],
        profile=PatientProfileInput(
            age_band="65-79",
            country_iso2="ES",
            care_setting="outpatient_complex",
            known_genotypes=[
                KnownGenotypeInput(gene="DPYD", phenotype="IM", evidence_status="clinical_confirmed"),
            ],
        ),
        use_live_apis=False,
    )
    resp = run_regimen_optimization(req)
    warf_prob = next(
        p for p in resp.conflict_problems if "warfarin" in p.involved_drug_inns_en and "capecitabine" in p.involved_drug_inns_en
    )
    assert warf_prob.mus_certificate is not None
    assert warf_prob.mus_certificate.solver_runtime_ms < 25.0
    cat_codes = {c.category_code for c in warf_prob.mus_certificate.mus_constraints}
    assert "H5" in cat_codes
    assert "H3" in cat_codes  # Mechanical heart valve constraint
    assert warf_prob.mus_certificate.mcs_levers, "QuickXplain must emit MCS repair levers"
    assert warf_prob.three_corner_pareto is not None
    assert "visado" in warf_prob.three_corner_pareto.corner_a_management_path_es.lower()
    # Mechanical valve MUST NEVER propose DOAC in Level-2 fallback!
    l2_inns = {c.inn_en for c in warf_prob.level2_family_fallback}
    assert not (l2_inns & {"apixaban", "rivaroxaban", "dabigatran", "edoxaban"})


def test_gate18_scarcity_and_local_formulary_overlay_trigger_level2_and_three_corner_pareto():
    # Exclude ALL K+ binders & loop diuretics via browser LocalFormularyOverlay -> triggers H7 MUS + Level-2 fallback + 3-Corner Pareto!
    req = RegimenOptimizeRequest(
        medications=["Losartán", "Metformina"],
        local_formulary_overlay=LocalFormularyOverlayInput(
            unavailable_inns=[
                "patiromer",
                "sodium zirconium cyclosilicate",
                "furosemide",
                "torasemide",
                "bumetanide",
                "valsartan",
                "candesartan",
                "telmisartan",
                "irbesartan",
                "olmesartan",
            ],
            preferred_inns=["amlodipine"],
        ),
        profile=PatientProfileInput(
            country_iso2="CO",
            is_hospital_setting=True,
            care_setting="hospital_ward",
            renal_status="moderate_ckd",
            metabolic_flags=["hyperkalemia"],
        ),
        use_live_apis=False,
    )
    resp = run_regimen_optimization(req)
    assert resp.local_formulary_overlay_active is True
    los_prob = next(p for p in resp.conflict_problems if "losartan" in p.involved_drug_inns_en)
    # All options must carry explicit confidence_level
    assert all(o.confidence_level in ("level_1_guideline_mbe", "level_2_family_local", "level_3_irreducible_mus") for o in los_prob.options)
    # If Level-2 fallback candidates exist, EVERY ONE must be strictly E2_MECHANISTIC (NEVER E1_DIRECT!) with mandatory non-guideline notice
    for l2 in los_prob.level2_family_fallback:
        assert l2.epistemic_layer == "E2_MECHANISTIC"
        assert "no equivale" in l2.non_guideline_notice_es.lower()
        assert l2.inn_en not in {"patiromer", "sodium zirconium cyclosilicate", "furosemide"}

    # Now exhaust ALL local antihypertensives via overlay -> guarantees Level-3 MUS with H7 scarcity + MIPRES Corner A!
    req_full_scarcity = RegimenOptimizeRequest(
        medications=["Losartán", "Metformina"],
        local_formulary_overlay=LocalFormularyOverlayInput(
            unavailable_inns=[
                "patiromer", "sodium zirconium cyclosilicate", "furosemide", "torasemide", "bumetanide",
                "amlodipine", "nifedipine", "felodipine", "lercanidipine", "doxazosin", "hydralazine",
                "clonidine", "hydrochlorothiazide", "chlorthalidone", "indapamide", "diltiazem", "verapamil",
                "metoprolol", "bisoprolol", "nebivolol", "atenolol", "labetalol", "methyldopa", "prazosin", "moxonidine",
            ],
            preferred_inns=[],
        ),
        profile=PatientProfileInput(
            country_iso2="CO",
            is_hospital_setting=True,
            care_setting="hospital_ward",
            renal_status="moderate_ckd",
            metabolic_flags=["hyperkalemia"],
        ),
        use_live_apis=False,
    )
    resp_sc = run_regimen_optimization(req_full_scarcity)
    assert resp_sc.mus_dead_end_count >= 1
    los_sc = next(p for p in resp_sc.conflict_problems if "losartan" in p.involved_drug_inns_en)
    assert los_sc.confidence_level == "level_3_irreducible_mus"
    assert los_sc.mus_certificate is not None
    assert any(c.category_code == "H7" for c in los_sc.mus_certificate.mus_constraints)
    assert los_sc.three_corner_pareto is not None
    assert "MIPRES" in los_sc.three_corner_pareto.corner_a_management_path_es


def test_gate18_spain_cima_psum_shortage_wiring_end_to_end():
    req = RegimenOptimizeRequest(
        medications=["Clopidogrel", "Omeprazol", "Atorvastatina"],
        cima_shortage_inns=["pantoprazole"],
        profile=PatientProfileInput(
            age_band="65-79",
            country_iso2="ES",
            care_setting="outpatient",
        ),
        use_live_apis=False,
    )
    resp = run_regimen_optimization(req)
    assert resp.cima_shortage_warnings_es
    assert any("pantoprazol" in w.lower() and "psum" in w.lower() for w in resp.cima_shortage_warnings_es)
    # Any option referencing pantoprazole must carry supply_shortage_active level
    for p in resp.conflict_problems:
        for opt in p.options:
            if opt.replacement_drug_inn_en == "pantoprazole":
                assert opt.local_availability_level == "supply_shortage_active"
        # Level-2 local fallback must NEVER suggest a drug with active CIMA shortage!
        assert all(c.inn_en != "pantoprazole" for c in p.level2_family_fallback)


def test_gate18_nosamd_zero_imperative_phrases_and_outpatient_iv_guard_e2e():
    req = RegimenOptimizeRequest(
        medications=["Claritromicina", "Simvastatina", "Warfarina"],
        profile=PatientProfileInput(
            age_band="65-79",
            country_iso2="CO",
            care_setting="outpatient",
        ),
        use_live_apis=False,
    )
    resp = run_regimen_optimization(req)
    blob = json.dumps(resp.model_dump(mode="json"), ensure_ascii=False).lower()
    # Gate 2 No-SaMD invariants: zero banned imperative verbs & zero diagnostic probabilities
    for banned in ("prescriba ", "administre ", "el paciente padece", "probabilidad diagnóstica", "diagnostic_probability"):
        assert banned not in blob, f"No-SaMD violation in Ola 3 payload: {banned}"
    # Outpatient IV guard: NEVER suggest hospital-only IV antibiotics in standard outpatient!
    iv_hospital_banned = {"meropenem", "vancomycin", "cefepime", "piperacillin/tazobactam", "ertapenem", "daptomycin"}
    for p in resp.conflict_problems:
        for opt in p.options:
            assert opt.replacement_drug_inn_en not in iv_hospital_banned
        for l2 in p.level2_family_fallback:
            assert l2.inn_en not in iv_hospital_banned
