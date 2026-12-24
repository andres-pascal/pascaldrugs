"""Gate 20 (v2.36.1) — Regression Lock for All 6 Clinical Hardening Clusters Uncovered by Pascal-200."""

from __future__ import annotations

import asyncio

from app.engine.analyzer import run_analysis
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import (
    AnalyzeRequest,
    DeclaredConditionContext,
    KnownGenotypeInput,
    PatientProfileInput,
    RegimenOptimizeRequest,
)


def _dc(*ids: str) -> list[DeclaredConditionContext]:
    return [DeclaredConditionContext(condition_id=c, source="clinician_selected") for c in ids]


def test_gate20_pgx_optimizer_active_cpic_actions_on_high_risk_genotypes():
    """Cluster P0-1: Confirmed CPIC Nivel A PM/POS genotypes must emit active optimizer actions, NEVER passive monitor_keep only."""
    cases = [
        (["Fluorouracilo", "Oxaliplatino"], KnownGenotypeInput(gene="DPYD", phenotype="PM", diplotype="*2A/*2A", evidence_status="clinical_confirmed"), "pgx:fluorouracil:DPYD"),
        (["Abacavir", "Lamivudina", "Dolutegravir"], KnownGenotypeInput(gene="HLA-B*57:01", phenotype="POS", evidence_status="clinical_confirmed"), "pgx:abacavir:HLA-B*57:01"),
        (["Tamoxifeno", "Atorvastatina"], KnownGenotypeInput(gene="CYP2D6", phenotype="PM", diplotype="*4/*4", evidence_status="clinical_confirmed"), "pgx:tamoxifen:CYP2D6"),
        (["Irinotecán", "Fluorouracilo"], KnownGenotypeInput(gene="UGT1A1", phenotype="PM", diplotype="*28/*28", evidence_status="clinical_confirmed"), "pgx:irinotecan:UGT1A1"),
        (["Mercaptopurina", "Prednisona"], KnownGenotypeInput(gene="TPMT", phenotype="PM", diplotype="*3A/*3A", evidence_status="clinical_confirmed"), "pgx:mercaptopurine:TPMT"),
        (["Azatioprina", "Prednisona"], KnownGenotypeInput(gene="NUDT15", phenotype="PM", diplotype="*3/*3", evidence_status="clinical_confirmed"), "pgx:azathioprine:NUDT15"),
        (["Ácido acetilsalicílico", "Clopidogrel", "Pantoprazol"], KnownGenotypeInput(gene="CYP2C19", phenotype="PM", diplotype="*2/*2", evidence_status="clinical_confirmed"), "pgx:clopidogrel:CYP2C19"),
    ]
    for meds, geno, expected_pid in cases:
        opt = run_regimen_optimization(
            RegimenOptimizeRequest(
                medications=meds,
                profile=PatientProfileInput(age_band="65-79", country_iso2="ES", known_genotypes=[geno]),
                declared_conditions=_dc("acs_recent_dapt_lt12m") if "Clopidogrel" in meds else [],
                use_live_apis=False,
            )
        )
        prob = next((p for p in opt.conflict_problems if p.problem_id == expected_pid), None)
        assert prob is not None, f"Missing expected PGx problem {expected_pid}"
        active_opts = [o for o in prob.options if o.action_type != "monitor_keep"]
        assert active_opts, f"PGx problem {expected_pid} offered ONLY monitor_keep!"
        default_opt = next((o for o in prob.options if o.is_default_selected), None)
        assert default_opt is not None and default_opt.action_type != "monitor_keep", (
            f"PGx problem {expected_pid} defaulted to monitor_keep instead of active CPIC action"
        )


def test_gate20_zero_moxonidine_leak_in_cirrhosis_and_portal_htn():
    """Cluster P0-2: Cirrhosis Child C + hyperkalemia + Portal HTN must NEVER propose moxonidine/hydralazine/doxazosin/SZC in L1 or L2."""
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Carvedilol", "Espironolactona", "Furosemida", "Naproxeno"],
            profile=PatientProfileInput(
                age_band="65-79",
                care_setting="icu",
                renal_status="moderate_ckd",
                renal_context="aki_unstable",
                hepatic_status="impaired",
                hepatic_child_pugh="child_c",
                metabolic_flags=["hyperkalemia"],
                country_iso2="ES",
            ),
            declared_conditions=_dc("cirrhosis_ascites", "portal_htn_variceal_prophylaxis"),
            use_live_apis=False,
        )
    )
    forbidden = {"moxonidine", "hydralazine", "doxazosin", "prazosin", "terazosin", "clonidine", "sodium zirconium cyclosilicate"}
    for p in opt.conflict_problems:
        for o in p.options:
            assert (o.replacement_drug_inn_en or "").lower() not in forbidden
        for c in p.level2_family_fallback:
            assert c.inn_en.lower() not in forbidden, f"Forbidden L2 candidate {c.inn_en} leaked on {p.problem_id}"
    assert opt.default_full_bundle is not None
    assert opt.default_full_bundle.pathology_coverage_preserved is True
    assert any(s.source_drug_inn_en == "carvedilol" and s.action_type == "pause_temporary" for s in opt.default_full_bundle.steps)


def test_gate20_obstetric_lactation_pediatric_and_hbv_proactive_alerts():
    """Cluster P1-1 & P1-3: Pregnancy/lactation DOACs, <12yr opioid Boxed Warnings, and proactive HBV loss on DTG/3TC."""
    an_preg = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Apixabán", "Nifedipino"],
                profile=PatientProfileInput(age_band="18-39", sex="female", pregnant=True, country_iso2="AR"),
                declared_conditions=_dc("obstetric_vte_pregnancy"),
                use_live_apis=False,
            )
        )
    )
    assert an_preg.overall_vigilance_level == "priority"

    an_lact = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Metotrexato", "Rivaroxabán"],
                profile=PatientProfileInput(age_band="18-39", sex="female", lactating=True, country_iso2="CO"),
                use_live_apis=False,
            )
        )
    )
    assert an_lact.overall_vigilance_level == "priority"

    an_ped = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Tramadol", "Metoclopramida"],
                profile=PatientProfileInput(age_band="0-17", pediatric_sub_band="0-2", weight_kg=10, country_iso2="ES"),
                use_live_apis=False,
            )
        )
    )
    assert an_ped.overall_vigilance_level == "priority"
    tram = next(d for d in an_ped.drugs if d.drug.inn_en == "tramadol")
    assert tram.vigilance_level == "priority"

    an_hbv = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Dolutegravir", "Lamivudina", "Pantoprazol"],
                profile=PatientProfileInput(age_band="40-64", country_iso2="CO"),
                declared_conditions=_dc("hiv_art_chronic", "hbv_chronic_coinfection", "esophagitis_la_cd_barrett_ugib"),
                use_live_apis=False,
            )
        )
    )
    assert an_hbv.overall_vigilance_level == "priority"
    hbv_blob = " ".join(r for d in an_hbv.drugs for r in d.reasons_clinical_es).lower()
    assert "vhb" in hbv_blob and ("tdf" in hbv_blob or "taf" in hbv_blob or "entecavir" in hbv_blob)


def test_gate20_combos_curated_ddis_voi_and_zero_copy_leaks():
    """Cluster P1-2, P1-3 & P2: Imipenem/Cilastatina, Levodopa/Carbidopa, Carvedilol+Verapamil, VoI ICU, and zero copy leaks."""
    an_imi = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Ácido valproico", "Imipenem/Cilastatina"],
                profile=PatientProfileInput(age_band="40-64", care_setting="icu", country_iso2="MX"),
                use_live_apis=False,
            )
        )
    )
    assert an_imi.unresolved_inputs == []
    assert any({i.drug_a_en, i.drug_b_en} == {"imipenem", "valproic acid"} for i in an_imi.interactions)

    opt_voi = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Ácido valproico", "Meropenem"],
            profile=PatientProfileInput(age_band="40-64", care_setting="icu", country_iso2="MX"),
            use_live_apis=False,
        )
    )
    assert any(v.prompt_id == "voi:carbapenem_esbl" for v in opt_voi.disambiguation_prompts)

    an_levo = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Levodopa/Carbidopa", "Haloperidol"],
                profile=PatientProfileInput(age_band="65-79", country_iso2="CO"),
                declared_conditions=_dc("parkinson_motor_fluctuations"),
                use_live_apis=False,
            )
        )
    )
    assert an_levo.unresolved_inputs == []
    assert any({i.drug_a_en, i.drug_b_en} == {"levodopa", "haloperidol"} for i in an_levo.interactions)

    an_cv = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Carvedilol", "Verapamilo", "Losartán"],
                profile=PatientProfileInput(age_band="65-79", care_setting="hospital_ward", country_iso2="CL"),
                declared_conditions=_dc("hfref_four_pillars"),
                use_live_apis=False,
            )
        )
    )
    assert an_cv.overall_vigilance_level == "priority"
    assert any({i.drug_a_en, i.drug_b_en} == {"carvedilol", "verapamil"} for i in an_cv.interactions)

    # Zero ESC/AUGUSTUS copy leak on obstetric Enoxaparin + Aspirin without P2Y12
    opt_ob = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Enoxaparina", "Ácido acetilsalicílico", "Labetalol"],
            profile=PatientProfileInput(age_band="18-39", sex="female", pregnant=True, care_setting="hospital_ward", country_iso2="ES"),
            declared_conditions=_dc("obstetric_vte_pregnancy"),
            use_live_apis=False,
        )
    )
    ob_titles = " ".join(o.title_es.lower() for p in opt_ob.conflict_problems for o in p.options)
    assert "augustus" not in ob_titles and "acod + clopidogrel" not in ob_titles

    # Zero MMF/Myfortic threshold leak on Pantoprazole without mycophenolate
    opt_hiv = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Rilpivirina", "Emtricitabina", "Tenofovir alafenamida", "Pantoprazol"],
            profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
            declared_conditions=_dc("hiv_art_chronic", "hbv_chronic_coinfection", "esophagitis_la_cd_barrett_ugib"),
            use_live_apis=False,
        )
    )
    hiv_thrs = " ".join(th.lower() for p in opt_hiv.conflict_problems for o in p.options for th in o.monitoring_thresholds_es)
    assert "myfortic" not in hiv_thrs and "mmf" not in hiv_thrs

    # Default bundle preselects Omeprazol -> Pantoprazol in AF+PCI + LA C/D esophagitis
    opt_c1 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Apixabán", "Ácido acetilsalicílico", "Clopidogrel", "Omeprazol", "Atorvastatina"],
            profile=PatientProfileInput(age_band="65-79", weight_kg=62, sex="female", country_iso2="ES"),
            declared_conditions=_dc("af_recent_pci", "esophagitis_la_cd_barrett_ugib"),
            use_live_apis=False,
        )
    )
    assert opt_c1.default_full_bundle is not None
    assert any(
        s.source_drug_inn_en == "omeprazole" and s.action_type == "switch_drug" and s.replacement_drug_inn_en in ("pantoprazole", "rabeprazole")
        for s in opt_c1.default_full_bundle.steps
    )


def test_gate20_v2362_hosp100_longitudinal_hardening_and_hygiene():
    """Ola 0 (v2.36.2) regression locks for Hosp-100 P0/P1 findings + renal key & ontology hygiene."""
    from app.data.condition_catalog import CLINICAL_CONDITION_SPECS, VALID_CONDITION_CODES
    from app.data.cyp_phenoconversion import RENAL_ALERTS_ES
    from app.data.guideline_rescue_ladder import GUIDELINE_RESCUE_LADDERS
    from app.data.guidelines_catalog import GUIDELINE_BY_ID
    from app.data.validated_functional_families import VALIDATED_FUNCTIONAL_FAMILIES
    from app.engine.hospital_safety_engine import evaluate_hospital_safety
    from app.data.drugs_es import DRUG_BY_INN_EN

    # 1. VALID_CONDITION_CODES must include all 40+ P0 + P1 declarative conditions
    assert len(VALID_CONDITION_CODES) == len(CLINICAL_CONDITION_SPECS) >= 40
    # 2. fam:bb_nonselective_portal must NOT contain beta1-cardioselective atenolol and MUST include nadolol
    fam_by_id = {f.family_id: f for f in VALIDATED_FUNCTIONAL_FAMILIES}
    portal_bb = fam_by_id["fam:bb_nonselective_portal"].members
    assert "atenolol" not in portal_bb and "nadolol" in portal_bb
    # 3. Zero orphan guideline_ids in GUIDELINE_RESCUE_LADDERS
    for lad in GUIDELINE_RESCUE_LADDERS:
        assert lad.guideline_id in GUIDELINE_BY_ID, f"Orphan guideline_id in rescue ladder: {lad.guideline_id}"
    # 4. Zero dead "moderate"/"severe" keys and zero moderate-only dropouts in RENAL_ALERTS_ES
    for inn, rdict in RENAL_ALERTS_ES.items():
        assert "moderate" not in rdict and "severe" not in rdict, f"Dead renal key on {inn}: {list(rdict.keys())}"
        if "moderate_ckd" in rdict:
            assert "severe_ckd" in rdict, f"Missing severe_ckd fallback on {inn}"
    assert "severe_ckd" in RENAL_ALERTS_ES.get("dofetilide", {})
    assert "severe_ckd" in RENAL_ALERTS_ES.get("cisplatin", {})
    assert "severe_ckd" in RENAL_ALERTS_ES.get("pemetrexed", {})

    # 5. Zero triple counting in Hemodialysis (hd_avoid vs hd_contra typo fixed)
    hd_prof = PatientProfileInput(
        age_band="65-79", renal_status="severe_ckd", renal_context="hemodialysis", care_setting="hospital_ward", country_iso2="CO"
    )
    hs_hd = evaluate_hospital_safety([DRUG_BY_INN_EN["metformin"]], hd_prof)
    met_renal_ids = [f.finding_id for f in hs_hd.findings if f.drug_inn_en == "metformin" and f.axis == "renal"]
    assert met_renal_ids == ["hosp:renal:hd_avoid:metformin"], f"Duplicate HD renal findings: {met_renal_ids}"

    # 6. H004 (IC-FEr): Diltiazem NEVER suggested in hfref_four_pillars on Carvedilol + Verapamil
    opt_h004 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Carvedilol", "Verapamilo", "Losartán", "Furosemida"],
            profile=PatientProfileInput(age_band="65-79", care_setting="hospital_ward", country_iso2="CO"),
            declared_conditions=_dc("hfref_four_pillars"),
            use_live_apis=False,
        )
    )
    h004_reps = {o.replacement_drug_inn_en for p in opt_h004.conflict_problems for o in p.options if o.replacement_drug_inn_en}
    assert "diltiazem" not in h004_reps, f"Diltiazem leaked in HFrEF: {h004_reps}"

    # 7. H029 (Cirrosis Child B + HTP): Furosemida NEVER swapped to Bisoprolol
    opt_h029 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Ceftriaxona", "Paracetamol", "Furosemida"],
            profile=PatientProfileInput(
                age_band="40-64", hepatic_status="impaired", hepatic_child_pugh="child_b", care_setting="hospital_ward", country_iso2="MX"
            ),
            declared_conditions=_dc("cirrhosis_ascites", "portal_htn_variceal_prophylaxis"),
            use_live_apis=False,
        )
    )
    h029_reps = {o.replacement_drug_inn_en for p in opt_h029.conflict_problems for o in p.options if o.replacement_drug_inn_en}
    assert "bisoprolol" not in h029_reps, f"Bisoprolol leaked in portal HTN: {h029_reps}"

    # 8. H067 (LLA + 6-MP + Alopurinol): Febuxostat NEVER proposed in Level 1 OR Level 2
    opt_h067 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Mercaptopurina", "Alopurinol", "Trimetoprima", "Sulfametoxazol"],
            profile=PatientProfileInput(age_band="18-39", care_setting="hospital_ward", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    h067_l1 = {o.replacement_drug_inn_en for p in opt_h067.conflict_problems for o in p.options if o.replacement_drug_inn_en}
    h067_l2 = {c.inn_en for p in opt_h067.conflict_problems for c in (p.level2_family_fallback or [])}
    assert "febuxostat" not in h067_l1 and "febuxostat" not in h067_l2, f"Febuxostat leaked on 6-MP: L1={h067_l1} L2={h067_l2}"

    # 9. H012/H016 (Alta ERC G4): KDIGO-safe Insulin glargine + Linagliptin + Amlodipine + Atorvastatin is NOT priority
    an_h012 = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Insulina glargina", "Linagliptina", "Amlodipino", "Atorvastatina"],
                profile=PatientProfileInput(age_band="65-79", renal_status="severe_ckd", care_setting="outpatient", country_iso2="CO"),
                declared_conditions=_dc("chronic_kidney_disease_g4_g5"),
                use_live_apis=False,
            )
        )
    )
    assert an_h012.overall_vigilance_level != "priority", f"KDIGO-safe CKD G4 discharge flagged priority!"
    # Also verify no cross-organ contamination: hepatic-only omeprazole in severe_ckd + impaired hepatic is NOT avoid_modify
    an_xorg = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Omeprazol"],
                profile=PatientProfileInput(age_band="40-64", renal_status="severe_ckd", hepatic_status="impaired", country_iso2="ES"),
                use_live_apis=False,
            )
        )
    )
    assert an_xorg.overall_vigilance_level != "priority"
