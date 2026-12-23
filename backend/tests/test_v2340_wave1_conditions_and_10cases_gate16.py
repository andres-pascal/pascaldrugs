"""Governance CI Gate 16 (Ola 1 · v2.34.0): Entity Roles, Hard Disease Contraindications,
Dynamic Anchors, 4 P0 Bug Eradications & 10-Case Clinical Pharmacology Regression Suite.

Locks permanently into CI:
- Zero non-standalone entities (clavulanic acid, sulbactam, ritonavir booster, co-formulated halves,
  enablers) ever proposed as standalone `switch_drug` substitutes.
- Zero heterogeneous ATC-4 swaps in `pharmacological_graph.build_graph_substitute_comparisons()`.
- Zero P0-1 threshold leaks across axes (no hepatic encephalopathy on Clopidogrel/Insulin glargine,
  no QTc >= 500 ms on Empagliflozin acidosis, no "Pausar metformina" on non-metformin regimens).
- Zero P0-2 cirrhosis/HFrEF traps (no Carvedilol -> SZC, no Spironolactone -> Hydralazine/Doxazosin).
- Zero P0-3 Cotrimoxazole FDC drops or false TMP+SMX self-DDI.
- Zero P0-4 false priority escalation on lactation-compatible Labetalol.
- Full verification across all 10 audited clinical pharmacology cases (Cases 1–10).
"""

from __future__ import annotations

import asyncio

from app.data.condition_catalog import (
    CLINICAL_CONDITION_SPECS,
    check_hard_disease_contraindication,
)
from app.data.conditions_es import INDICATION_CATALOG
from app.data.mechanistic_tensor import (
    SAFE_HOMOGENEOUS_ATC4,
    infer_mechanistic_tensor,
    shares_therapeutic_pillar,
)
from app.engine.analyzer import run_analysis
from app.engine.pharmacological_graph import build_graph_substitute_comparisons
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import (
    AnalyzeRequest,
    DeclaredConditionContext,
    InteractionFinding,
    KnownGenotypeInput,
    MedicationCaseItem,
    NormalizedDrug,
    PatientProfileInput,
    RegimenOptimizeRequest,
)


def _all_opt_options(res):
    out = []
    for p in res.conflict_problems:
        out.extend(p.options)
    return out


def test_gate16_condition_catalog_referential_integrity():
    assert len(CLINICAL_CONDITION_SPECS) >= 20
    for cid, spec in CLINICAL_CONDITION_SPECS.items():
        assert spec.condition_id == cid
        assert spec.parent_indication_code in INDICATION_CATALOG, f"{cid} has invalid parent {spec.parent_indication_code}"


def test_gate16_entity_role_blocks_adjuvants_boosters_and_heterogeneous_graph_atc4():
    non_standalone = [
        "clavulanic acid",
        "sulbactam",
        "ritonavir",
        "cobicistat",
        "sulfamethoxazole",
        "patiromer",
        "sodium zirconium cyclosilicate",
    ]
    for inn in non_standalone:
        t = infer_mechanistic_tensor(inn)
        assert t.therapeutic_entity_role != "standalone_active", f"{inn} must not be standalone_active"
        assert t.substitute_policy == "never_suggest_auto", f"{inn} must have never_suggest_auto"

    assert shares_therapeutic_pillar("trimethoprim", "clavulanic acid") is False
    assert shares_therapeutic_pillar("nirmatrelvir/ritonavir", "remdesivir") is True

    # Live regression: trimethoprim in hyperkalemia with amoxicillin excluded MUST NEVER suggest clavulanic acid
    res = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Trimetoprima", "Losartán", "Espironolactona"],
            profile=PatientProfileInput(
                country_iso2="CO",
                care_setting="hospital_ward",
                renal_status="moderate_ckd",
                metabolic_flags=["hyperkalemia"],
            ),
            excluded_candidate_inns=["amoxicillin"],
            use_live_apis=False,
        )
    )
    swaps = [o.replacement_drug_inn_en for o in _all_opt_options(res) if o.action_type == "switch_drug"]
    assert "clavulanic acid" not in swaps
    assert "sulbactam" not in swaps

    # Heterogeneous ATC-4 buckets (e.g. N07XX riluzole, J01XX linezolid, R03AC salbutamol) MUST be blocked in graph comparisons
    assert "N07XX" not in SAFE_HOMOGENEOUS_ATC4
    assert "J01XX" not in SAFE_HOMOGENEOUS_ATC4
    assert "J01CR" not in SAFE_HOMOGENEOUS_ATC4
    assert "R03AC" not in SAFE_HOMOGENEOUS_ATC4
    dummy_drugs = [
        NormalizedDrug(input_query="Riluzol", inn_en="riluzole", inn_es="Riluzol", atc_code="N07XX02", resolved=True),
        NormalizedDrug(input_query="Ciprofloxacino", inn_en="ciprofloxacin", inn_es="Ciprofloxacino", atc_code="J01MA02", resolved=True),
    ]
    dummy_inter = [
        InteractionFinding(
            drug_a_es="Riluzol",
            drug_b_es="Ciprofloxacino",
            drug_a_en="riluzole",
            drug_b_en="ciprofloxacin",
            involved_drugs_en=["riluzole", "ciprofloxacin"],
            severity="major",
            actionability_tier="avoid_modify",
            mechanism_type="PK",
            title_es="Test N07XX",
            patient_summary_es="Test",
            clinical_detail_es="Test",
            management_es="Test",
            source="Test",
        )
    ]
    comps = build_graph_substitute_comparisons(dummy_drugs, dummy_inter, PatientProfileInput(), set())
    for c in comps:
        assert "riluzole" not in [opt.inn_en for opt in c.options]
        assert "tafamidis" not in [opt.inn_en for opt in c.options]


def test_gate16_case1_af_pci_apixaban_abc_pantoprazole_and_zero_hepatic_leak():
    profile = PatientProfileInput(
        age_band="80+",
        weight_kg=54.0,
        country_iso2="CL",
        care_setting="outpatient_complex",
        renal_status="moderate_ckd",
    )
    meds = ["Apixabán", "Ácido acetilsalicílico", "Clopidogrel", "Omeprazol", "Atorvastatina"]
    an = asyncio.run(run_analysis(AnalyzeRequest(medications=meds, profile=profile, use_live_apis=False)))
    apix = next(d for d in an.drugs if d.drug.inn_en == "apixaban")
    assert any("abc" in r.lower() or "2,5 mg" in r.lower() for r in apix.reasons_clinical_es)

    opt = run_regimen_optimization(RegimenOptimizeRequest(medications=meds, profile=profile, use_live_apis=False))
    assert "af_recent_pci" in opt.resolved_condition_codes

    # P0-1: zero hepatic encephalopathy / ascites threshold leak on Clopidogrel+Omeprazol CYP2C19 problem
    for p in opt.conflict_problems:
        if "clopidogrel" in p.involved_drug_inns_en:
            for o in p.options:
                joined_th = " ".join(o.monitoring_thresholds_es).lower()
                assert "encefalopatía hepática" not in joined_th
                assert "ascitis" not in joined_th

    all_opts = _all_opt_options(opt)
    assert any(o.source_drug_inn_en == "omeprazole" and o.replacement_drug_inn_en == "pantoprazole" for o in all_opts)
    assert any(o.source_drug_inn_en == "aspirin" and o.action_type == "deprescribe" for o in all_opts)


def test_gate16_case2_lithium_hctz_aki_copy_extrip_and_amlodipine():
    profile = PatientProfileInput(
        age_band="40-64",
        country_iso2="CL",
        care_setting="emergency_ed",
        renal_context="aki_unstable",
    )
    meds = ["Litio", "Hidroclorotiazida", "Ibuprofeno"]
    an = asyncio.run(run_analysis(AnalyzeRequest(medications=meds, profile=profile, use_live_apis=False)))
    hctz_li = next(
        i for i in an.interactions if set(i.involved_drugs_en) == {"lithium", "hydrochlorothiazide"}
    )
    assert "evitar aines" not in hctz_li.clinical_detail_es.lower()
    assert "proximal" in hctz_li.clinical_detail_es.lower()
    assert "extrip" in hctz_li.clinical_detail_es.lower()

    opt = run_regimen_optimization(RegimenOptimizeRequest(medications=meds, profile=profile, use_live_apis=False))
    all_opts = _all_opt_options(opt)
    assert any(
        o.source_drug_inn_en == "hydrochlorothiazide" and o.replacement_drug_inn_en == "amlodipine"
        for o in all_opts
    ) or any(
        o.source_drug_inn_en in ("hydrochlorothiazide", "lithium") and o.action_type == "pause_temporary"
        for o in all_opts
    )


def test_gate16_case3_transplant_paxlovid_modifiable_to_remdesivir():
    profile = PatientProfileInput(
        age_band="40-64",
        country_iso2="CO",
        care_setting="outpatient_complex",
        renal_status="moderate_ckd",
    )
    entries = [
        MedicationCaseItem(name="Tacrolimus", status="chronic", treatment_stage="chronic_months"),
        MedicationCaseItem(name="Micofenolato", status="chronic", treatment_stage="chronic_months"),
        MedicationCaseItem(name="Prednisona", status="chronic", treatment_stage="chronic_months"),
        MedicationCaseItem(name="Nirmatrelvir/ritonavir", status="new_rx", treatment_stage="to_start"),
    ]
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=[e.name for e in entries],
            medication_entries=entries,
            profile=profile,
            use_live_apis=False,
        )
    )
    pax_grp = next(g for g in opt.drug_groups if g.drug_inn_en == "nirmatrelvir/ritonavir")
    tac_grp = next(g for g in opt.drug_groups if g.drug_inn_en == "tacrolimus")
    assert pax_grp.anchor_protection_tier == "modifiable"
    assert tac_grp.anchor_protection_tier == "protected_anchor"
    assert any(
        o.source_drug_inn_en == "nirmatrelvir/ritonavir" and o.replacement_drug_inn_en == "remdesivir"
        for o in _all_opt_options(opt)
    )


def test_gate16_case4_eucad_sglt2i_npo_zero_qtc_hepatic_metformin_leaks():
    profile = PatientProfileInput(
        age_band="40-64",
        country_iso2="MX",
        care_setting="hospital_ward",
        metabolic_flags=["metabolic_acidosis", "hyperglycemia_dka"],
        nutritional_flags=["npo_fasting"],
    )
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Empagliflozina", "Insulina glargina"],
            profile=profile,
            use_live_apis=False,
        )
    )
    assert "dka_euglycemic_sglt2i" in opt.resolved_condition_codes
    for p in opt.conflict_problems:
        for o in p.options:
            th_blob = " ".join(o.monitoring_thresholds_es).lower()
            if "empagliflozin" in p.involved_drug_inns_en:
                assert "qtc ≥ 500" not in th_blob
            if "insulin glargine" in p.involved_drug_inns_en:
                assert "encefalopatía hepática" not in th_blob
                assert "pausar metformina" not in th_blob
    assert any(
        o.source_drug_inn_en == "empagliflozin" and o.action_type == "pause_temporary"
        for o in _all_opt_options(opt)
    )


def test_gate16_case5_hiv_hbv_esophagitis_d_blocks_ppi_downgrade_and_proposes_insti():
    profile = PatientProfileInput(age_band="40-64", country_iso2="ES", care_setting="outpatient_complex")
    meds = ["Rilpivirina", "Tenofovir disoproxil", "Emtricitabina", "Pantoprazol"]
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=meds,
            profile=profile,
            declared_conditions=[
                DeclaredConditionContext(condition_id="esophagitis_la_cd_barrett_ugib"),
                DeclaredConditionContext(condition_id="hiv_art_chronic"),
                DeclaredConditionContext(condition_id="hbv_chronic_coinfection"),
            ],
            use_live_apis=False,
        )
    )
    all_opts = _all_opt_options(opt)
    # HardDiseaseContraindication MUST block downgrading Pantoprazol to antacid/H2 or deprescribing it in LA Grade D!
    assert not any(
        o.source_drug_inn_en == "pantoprazole"
        and (o.action_type in ("deprescribe", "pause_temporary") or o.replacement_drug_inn_en in ("almagate", "famotidine", "sucralfate", "sodium alginate"))
        for o in all_opts
    )
    # Must propose rotating Rilpivirine -> Dolutegravir / Bictegravir / Doravirine with HBV warning
    insti_opts = [
        o for o in all_opts
        if o.source_drug_inn_en == "rilpivirine" and o.replacement_drug_inn_en in ("dolutegravir", "bictegravir", "doravirine")
    ]
    assert len(insti_opts) >= 1
    assert any("vhb" in (o.title_es + " " + " ".join(o.monitoring_thresholds_es)).lower() for o in insti_opts)


def test_gate16_case6_septic_shock_esbl_locks_meropenem_and_bridges_valproate():
    profile = PatientProfileInput(age_band="65-79", country_iso2="AR", care_setting="icu")
    meds = ["Meropenem", "Ácido valproico", "Norepinefrina"]
    an = asyncio.run(run_analysis(AnalyzeRequest(medications=meds, profile=profile, use_live_apis=False)))
    mero_valp = next(i for i in an.interactions if set(i.involved_drugs_en) == {"meropenem", "valproic acid"})
    assert "merino" in mero_valp.clinical_detail_es.lower()
    assert "7–14" in mero_valp.clinical_detail_es

    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=meds,
            profile=profile,
            declared_conditions=[DeclaredConditionContext(condition_id="septic_shock_esbl")],
            use_live_apis=False,
        )
    )
    mero_grp = next(g for g in opt.drug_groups if g.drug_inn_en == "meropenem")
    assert mero_grp.anchor_protection_tier == "protected_anchor"
    all_opts = _all_opt_options(opt)
    # MERINO hard contraindication: NEVER swap Meropenem -> Cefepime / Ceftazidime / Pip-Tazo!
    assert not any(
        o.source_drug_inn_en == "meropenem" and o.replacement_drug_inn_en in ("cefepime", "ceftazidime", "piperacillin/tazobactam")
        for o in all_opts
    )
    assert any(
        o.source_drug_inn_en == "valproic acid" and o.replacement_drug_inn_en in ("levetiracetam", "lacosamide")
        for o in all_opts
    )


def test_gate16_case7_mechanical_valve_blocks_doac_and_dpyd_im_dose_adjust():
    profile = PatientProfileInput(
        age_band="65-79",
        country_iso2="ES",
        care_setting="outpatient_complex",
        known_genotypes=[
            KnownGenotypeInput(
                gene="DPYD",
                phenotype="IM",
                evidence_status="clinical_confirmed",
                source_context="lab_report",
            )
        ],
    )
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Warfarina", "Capecitabina", "Oxaliplatino", "Ondansetrón"],
            profile=profile,
            declared_conditions=[
                DeclaredConditionContext(condition_id="mechanical_heart_valve"),
                DeclaredConditionContext(condition_id="oncology_fluoropyrimidine"),
            ],
            use_live_apis=False,
        )
    )
    all_opts = _all_opt_options(opt)
    # Mechanical heart valve MUST block ANY DOAC switch on warfarin
    assert not any(
        o.source_drug_inn_en == "warfarin" and o.replacement_drug_inn_en in ("apixaban", "rivaroxaban", "dabigatran", "edoxaban")
        for o in all_opts
    )
    # Confirmed DPYD IM MUST yield explicit dose_adjust (~50%) for Capecitabine
    dpyd_prob = next(p for p in opt.conflict_problems if p.problem_id == "pgx:capecitabine:DPYD")
    assert any(o.action_type == "dose_adjust" and "50 %" in o.title_es for o in dpyd_prob.options)


def test_gate16_case8_mtx_cotrimoxazole_combo_expansion_leucovorin_and_zero_self_ddi():
    profile = PatientProfileInput(
        age_band="65-79",
        country_iso2="CO",
        care_setting="emergency_ed",
        renal_context="aki_unstable",
    )
    an = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Metotrexato", "Trimetoprima", "Sulfametoxazol"],
                profile=profile,
                use_live_apis=False,
            )
        )
    )
    # P0-3: ZERO false DDI between trimethoprim and sulfamethoxazole themselves!
    assert not any(set(i.involved_drugs_en) == {"trimethoprim", "sulfamethoxazole"} for i in an.interactions)
    mtx_tmp = next(i for i in an.interactions if set(i.involved_drugs_en) == {"methotrexate", "trimethoprim"})
    assert "leucovorina" in mtx_tmp.clinical_detail_es.lower()

    # Raw combo input MUST expand in optimizer (never dropped silently!) and never propose clavulanic acid
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Metotrexato", "Trimetoprima/Sulfametoxazol"],
            profile=profile,
            use_live_apis=False,
        )
    )
    assert any("trimethoprim" in p.involved_drug_inns_en or "sulfamethoxazole" in p.involved_drug_inns_en for p in opt.conflict_problems)
    assert not any(o.replacement_drug_inn_en == "clavulanic acid" for o in _all_opt_options(opt))


def test_gate16_case9_pregnancy_asra_and_labetalol_lactation_not_priority():
    preg_profile = PatientProfileInput(age_band="18-39", sex="female", pregnant=True, country_iso2="CL")
    an_preg = asyncio.run(
        run_analysis(AnalyzeRequest(medications=["Enoxaparina", "Labetalol"], profile=preg_profile, use_live_apis=False))
    )
    enox = next(d for d in an_preg.drugs if d.drug.inn_en == "enoxaparin")
    assert any("asra" in r.lower() or "24 h" in r.lower() for r in enox.reasons_clinical_es)

    # P0-4: Labetalol in lactation is compatible -> must NOT escalate to priority!
    lact_profile = PatientProfileInput(age_band="18-39", sex="female", lactating=True, country_iso2="CL")
    an_lact = asyncio.run(
        run_analysis(AnalyzeRequest(medications=["Enoxaparina", "Labetalol"], profile=lact_profile, use_live_apis=False))
    )
    labet = next(d for d in an_lact.drugs if d.drug.inn_en == "labetalol")
    assert labet.vigilance_level != "priority"
    assert an_lact.overall_vigilance_level != "priority"


def test_gate16_case10_cirrhosis_child_c_and_hfref_block_szc_and_vasodilators():
    profile_c = PatientProfileInput(
        age_band="65-79",
        country_iso2="CO",
        care_setting="hospital_ward",
        renal_context="aki_unstable",
        hepatic_child_pugh="child_c",
        metabolic_flags=["hyperkalemia", "hyponatremia"],
        nutritional_flags=["hypoalbuminemia_malnutrition"],
    )
    opt_c = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Espironolactona", "Furosemida", "Carvedilol", "Ceftriaxona", "Lactulosa", "Rifaximina"],
            profile=profile_c,
            use_live_apis=False,
        )
    )
    assert "cirrhosis_ascites" in opt_c.resolved_condition_codes
    assert "portal_htn_variceal_prophylaxis" in opt_c.resolved_condition_codes
    all_opts_c = _all_opt_options(opt_c)
    # P0-2: ZERO Carvedilol->SZC, ZERO SZC in Child C, ZERO Spironolactone->Hydralazine/Doxazosin/Clonidine, ZERO Carvedilol->Bisoprolol!
    assert not any(o.replacement_drug_inn_en == "sodium zirconium cyclosilicate" for o in all_opts_c)
    assert not any(
        o.source_drug_inn_en == "spironolactone"
        and o.replacement_drug_inn_en in ("hydralazine", "doxazosin", "clonidine", "prazosin")
        for o in all_opts_c
    )
    assert not any(
        o.source_drug_inn_en == "carvedilol" and o.replacement_drug_inn_en in ("bisoprolol", "metoprolol", "atenolol")
        for o in all_opts_c
    )

    # Also verify HFrEF 4-pillars hard block on Spironolactone -> Hydralazine
    blocked_hf, _ = check_hard_disease_contraindication(
        candidate_inn="hydralazine",
        action_type="switch_drug",
        active_condition_ids=["hfref_four_pillars"],
        source_inn="spironolactone",
    )
    assert blocked_hf is True
