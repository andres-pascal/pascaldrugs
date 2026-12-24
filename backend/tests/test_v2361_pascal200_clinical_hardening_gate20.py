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
