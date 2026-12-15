"""Comprehensive clinical tracer tests covering all 3 layers & audit-verified safety scenarios."""

import pytest

from app.engine.analyzer import run_analysis
from app.schemas import (
    AnalyzeRequest,
    CareContextInput,
    KnownGenotypeInput,
    MedicationCaseItem,
    ObservedSymptomInput,
    PatientProfileInput,
)


@pytest.mark.asyncio
async def test_hpylori_triple_plus_atorvastatin_chile_geriatric():
    req = AnalyzeRequest(
        medications=["Losec", "Klaricid", "Amoxicilina", "Atorvastatina"],
        chronic_medications=["Atorvastatina"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL", treatment_duration="short_course"),
        use_live_apis=False,
    )
    res = await run_analysis(req)

    assert res.overall_vigilance_level == "priority"
    assert res.country_context.iso2 == "CL"
    assert res.country_context.locale == "es-CL"
    assert res.country_context.primary_biogeographical_group == "Latino"

    resolved_inns = {d.drug.inn_en for d in res.drugs}
    assert {"omeprazole", "clarithromycin", "amoxicillin", "atorvastatin"} == resolved_inns

    atorv = next(d for d in res.drugs if d.drug.inn_en == "atorvastatin")
    assert atorv.drug.is_chronic is True

    # Major DDI + CYP3A4 AND SLCO1B1 (OATP1B1) unified phenoconversion!
    assert any(
        i.severity == "major" and {i.drug_a_en, i.drug_b_en} == {"clarithromycin", "atorvastatin"}
        for i in res.interactions
    )
    pheno_enzymes = {p.enzyme for p in res.phenoconversions if p.victim_en == "atorvastatin"}
    assert "CYP3A4" in pheno_enzymes
    assert "SLCO1B1 (OATP1B1)" in pheno_enzymes

    # Omeprazole CYP2C19 short_course -> efficacy_loss dominates
    omep = next(d for d in res.drugs if d.drug.inn_en == "omeprazole")
    pgx = omep.pgx_findings[0]
    assert pgx.gene == "CYP2C19"
    assert pgx.dominant_risk_type == "efficacy_loss"
    assert pgx.actionable_population_pct > 20.0

    # Both CYP3A4 and SLCO1B1 bottlenecks unified in pathway map
    bottlenecks = {n.enzyme for n in res.pathway_map if n.has_bottleneck}
    assert "CYP3A4" in bottlenecks
    assert "SLCO1B1 (OATP1B1)" in bottlenecks


@pytest.mark.asyncio
async def test_pylera_fdc_expansion_catches_warfarin_metronidazole_and_chelation():
    req = AnalyzeRequest(
        medications=["Pylera", "Warfarina"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
        use_live_apis=False,
    )
    res = await run_analysis(req)

    inns = {d.drug.inn_en for d in res.drugs}
    assert {"bismuth subcitrate", "metronidazole", "tetracycline", "warfarin"} == inns
    assert len(res.combo_expansions_es) >= 1
    # Metronidazole + warfarin major interaction MUST be caught via Pylera expansion!
    assert any(
        i.severity == "major" and {i.drug_a_en, i.drug_b_en} == {"metronidazole", "warfarin"}
        for i in res.interactions
    )
    # Intra-FDC Pylera (bismuth subcitrate + tetracycline inside the SAME capsule) MUST NOT raise a false DDI card;
    # instead it is cleanly handled by DailySchedulePlan spacing guidance!
    assert not any(
        {i.drug_a_en, i.drug_b_en} == {"bismuth subcitrate", "tetracycline"}
        for i in res.interactions
    )
    assert res.daily_schedule is not None
    assert len(res.daily_schedule.spacing_conflicts_resolved_es) >= 1


@pytest.mark.asyncio
async def test_fixed_aliases_and_country_scoped_brands():
    # Goval -> risperidone (NOT quetiapine), Isoflox -> levofloxacin (NOT meloxicam), Tavor in CL -> fluconazole
    req_cl = AnalyzeRequest(
        medications=["Goval", "Isoflox", "Tavor"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        use_live_apis=False,
    )
    res_cl = await run_analysis(req_cl)
    inns_cl = {d.drug.inn_en for d in res_cl.drugs}
    assert {"risperidone", "levofloxacin", "fluconazole"} == inns_cl

    # In Spain, Tavor is lorazepam -> MUST resolve to lorazepam (NEVER fluconazole!)
    req_es = AnalyzeRequest(
        medications=["Tavor"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        use_live_apis=False,
    )
    res_es = await run_analysis(req_es)
    assert {d.drug.inn_en for d in res_es.drugs} == {"lorazepam"}
    assert "112" in res_es.country_context.emergency_number_es

    # Unknown drug MUST return incomplete, NEVER green standard!
    req_unk = AnalyzeRequest(
        medications=["MedicamentoInexistenteXYZ"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        use_live_apis=False,
    )
    res_unk = await run_analysis(req_unk)
    assert "MedicamentoInexistenteXYZ" in res_unk.unresolved_inputs
    assert res_unk.overall_vigilance_level == "incomplete"


@pytest.mark.asyncio
async def test_clopidogrel_genetic_pm_floor_effect_and_rifampin_prodrug_polarity():
    # 1. Genetic CYP2C19 PM + omeprazole + clopidogrel -> triggers genetic floor effect
    req_pm = AnalyzeRequest(
        medications=["Plavix", "Omeprazol"],
        profile=PatientProfileInput(
            age_band="65-79",
            country_iso2="ES",
            known_genotypes=[KnownGenotypeInput(gene="CYP2C19", phenotype="PM")],
        ),
        use_live_apis=False,
    )
    res_pm = await run_analysis(req_pm)
    assert any(
        p.victim_en == "clopidogrel" and p.clinical_effect == "no_change_genetic_floor"
        for p in res_pm.phenoconversions
    )

    # 2. Rifampin (strong CYP2C19 inducer) + clopidogrel (prodrug) -> increased_exposure (NOT efficacy_loss!)
    req_ind = AnalyzeRequest(
        medications=["Rifampicina", "Clopidogrel"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="MX"),
        use_live_apis=False,
    )
    res_ind = await run_analysis(req_ind)
    assert any(
        p.perpetrator_en == "rifampin"
        and p.victim_en == "clopidogrel"
        and p.clinical_effect == "increased_exposure"
        for p in res_ind.phenoconversions
    )


@pytest.mark.asyncio
async def test_latam_spain_critical_pgx_nudt15_hla_dpyd_vkorc1_acenocoumarol():
    # Azathioprine + Allopurinol: fatal DDI + TPMT + NUDT15 + HLA-B*58:01
    req1 = AnalyzeRequest(
        medications=["Azatioprina", "Alopurinol"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="PE"),
        use_live_apis=False,
    )
    res1 = await run_analysis(req1)
    assert res1.overall_vigilance_level == "priority"
    assert any({i.drug_a_en, i.drug_b_en} == {"allopurinol", "azathioprine"} and i.severity == "major" for i in res1.interactions)
    aza = next(d for d in res1.drugs if d.drug.inn_en == "azathioprine")
    assert {"TPMT", "NUDT15"}.issubset({p.gene for p in aza.pgx_findings})
    allo = next(d for d in res1.drugs if d.drug.inn_en == "allopurinol")
    assert any(p.gene == "HLA-B*58:01" and p.clinical_severity == "fatal_toxicity" for p in allo.pgx_findings)

    # Capecitabine alone: low DPYD prevalence (~4%) MUST STILL score >= moderate/high (never green standard!)
    req2 = AnalyzeRequest(
        medications=["Capecitabina"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        use_live_apis=False,
    )
    res2 = await run_analysis(req2)
    assert res2.overall_vigilance_level in ("moderate", "priority")
    assert res2.drugs[0].score >= 35

    # Acenocoumarol (Sintrom) + Claritromicina: CYP2C9 + VKORC1 (DPWG) + Major DDI
    req3 = AnalyzeRequest(
        medications=["Sintrom", "Claritromicina"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="AR"),
        use_live_apis=False,
    )
    res3 = await run_analysis(req3)
    assert res3.overall_vigilance_level == "priority"
    aceno = next(d for d in res3.drugs if d.drug.inn_en == "acenocoumarol")
    assert {"CYP2C9", "VKORC1"}.issubset({p.gene for p in aceno.pgx_findings})
    assert any({i.drug_a_en, i.drug_b_en} == {"clarithromycin", "acenocoumarol"} and i.severity == "major" for i in res3.interactions)


@pytest.mark.asyncio
async def test_pk_pd_merging_active_pd_tags_and_ondansetron_fix():
    # Claritromicina + Amiodarona: PK + QT PD merged cleanly as major
    req_qt = AnalyzeRequest(
        medications=["Claritromicina", "Amiodarona"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        use_live_apis=False,
    )
    res_qt = await run_analysis(req_qt)
    assert any(i.severity == "major" and "QT" in i.title_es for i in res_qt.interactions)

    # Ondansetron + Tramadol: efficacy reduction (moderate), NOT false-positive serotonin syndrome!
    req_ond = AnalyzeRequest(
        medications=["Ondansetrón", "Tramadol"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="MX"),
        use_live_apis=False,
    )
    res_ond = await run_analysis(req_ond)
    assert any("analgésico" in i.title_es.lower() for i in res_ond.interactions)
    assert not any("serotonina" in i.title_es.lower() for i in res_ond.interactions)

    # Colchicine + Simvastatin (myopathy) & Bupropion + Tramadol (seizures + CYP2D6) & Dual RAAS
    req_pd = AnalyzeRequest(
        medications=["Colchicina", "Simvastatina", "Enalapril", "Losartán"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CO"),
        use_live_apis=False,
    )
    res_pd = await run_analysis(req_pd)
    assert any({i.drug_a_en, i.drug_b_en} == {"colchicine", "simvastatin"} and i.severity == "major" for i in res_pd.interactions)
    assert any({i.drug_a_en, i.drug_b_en} == {"enalapril", "losartan"} and i.severity == "major" for i in res_pd.interactions)


@pytest.mark.asyncio
async def test_triple_whammy_scores_diuretic_and_exposures_lactation_renal():
    req = AnalyzeRequest(
        medications=["Enalapril", "Furosemida", "Ibuprofeno", "Metronidazol", "Codeína", "Metformina"],
        profile=PatientProfileInput(
            age_band="40-64",
            country_iso2="CL",
            sex="female",
            lactating=True,
            renal_status="severe_ckd",
            exposures=["alcohol"],
        ),
        use_live_apis=False,
    )
    res = await run_analysis(req)

    # Diuretic (furosemide) MUST receive Triple Whammy score!
    furo = next(d for d in res.drugs if d.drug.inn_en == "furosemide")
    assert furo.score >= 55

    # Codeine lactation FDA Boxed Warning
    cod = next(d for d in res.drugs if d.drug.inn_en == "codeine")
    assert cod.pharmacovigilance is not None
    assert cod.pharmacovigilance.lactation_alert_es is not None

    # Metformin severe CKD alert
    metf = next(d for d in res.drugs if d.drug.inn_en == "metformin")
    assert metf.pharmacovigilance is not None
    assert len(metf.pharmacovigilance.organ_function_alerts_es) >= 1

    # Alcohol + Metronidazole major exposure alert
    assert any(e.exposure == "alcohol" and e.drug_inn_en == "metronidazole" and e.severity == "major" for e in res.exposure_alerts)


@pytest.mark.asyncio
async def test_hidden_duplicate_detection_lipitor_atorvastatin_and_zaldiar_tapsin():
    # 1. Brand + generic same active ingredient
    req_dup = AnalyzeRequest(
        medications=["Lipitor", "Atorvastatina"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        use_live_apis=False,
    )
    res_dup = await run_analysis(req_dup)
    assert len(res_dup.duplicate_alerts) == 1
    assert res_dup.duplicate_alerts[0].inn_en == "atorvastatin"
    assert res_dup.overall_vigilance_level == "priority"
    assert res_dup.before_first_dose is not None
    assert res_dup.before_first_dose.verdict == "hold_and_confirm"

    # 2. Hidden double Paracetamol inside two separate OTC/combo brands (Zaldiar + Tapsin)
    req_para = AnalyzeRequest(
        medications=["Zaldiar", "Tapsin"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        use_live_apis=False,
    )
    res_para = await run_analysis(req_para)
    assert any(d.inn_en == "acetaminophen" for d in res_para.duplicate_alerts)
    assert res_para.overall_vigilance_level == "priority"


@pytest.mark.asyncio
async def test_anti_red_alarm_inflation_and_dose_gated_simvastatin_ddi():
    # 1. Ungenotyped Clopidogrel alone MUST NOT trigger RED priority alarm!
    req_clopi = AnalyzeRequest(
        medications=["Clopidogrel"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
        use_live_apis=False,
    )
    res_clopi = await run_analysis(req_clopi)
    assert res_clopi.overall_vigilance_level == "moderate"
    clopi_pgx = res_clopi.drugs[0].pgx_findings[0]
    assert clopi_pgx.actionability_tier == "pgx_population_context"
    assert clopi_pgx.sns_spain_note_es is not None
    assert clopi_pgx.how_to_monitor_without_test_es

    # 2. Simvastatin 10 mg + Amlodipine -> within FDA <=20 mg limit -> downgraded to minor/reference_only!
    req_low = AnalyzeRequest(
        medications=["Simvastatina 10 mg", "Amlodipino"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        use_live_apis=False,
    )
    res_low = await run_analysis(req_low)
    ddi_low = next(i for i in res_low.interactions if {i.drug_a_en, i.drug_b_en} == {"amlodipine", "simvastatin"})
    assert ddi_low.severity == "minor"
    assert ddi_low.actionability_tier == "reference_only"
    assert ddi_low.dose_note_es is not None and "≤20" in ddi_low.dose_note_es
    assert res_low.overall_vigilance_level != "priority"

    # 3. Simvastatin 40 mg + Amlodipine -> exceeds FDA 20 mg cap -> Tier 1 priority!
    req_high = AnalyzeRequest(
        medications=["Simvastatina 40 mg", "Amlodipino"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        use_live_apis=False,
    )
    res_high = await run_analysis(req_high)
    ddi_high = next(i for i in res_high.interactions if {i.drug_a_en, i.drug_b_en} == {"amlodipine", "simvastatin"})
    assert ddi_high.severity == "major"
    assert ddi_high.actionability_tier == "avoid_modify"
    assert res_high.overall_vigilance_level == "priority"


@pytest.mark.asyncio
async def test_transversal_schedule_symptom_correlator_clinical_brief_and_exposures():
    req = AnalyzeRequest(
        medications=["Omeprazol", "Claritromicina", "Atorvastatina 40 mg", "Levotiroxina", "Carbonato de calcio", "Enalapril", "Clopidogrel"],
        chronic_medications=["Atorvastatina 40 mg", "Levotiroxina", "Carbonato de calcio", "Enalapril", "Clopidogrel"],
        medication_entries=[
            MedicationCaseItem(name="Omeprazol", status="new_rx", purpose_code="h_pylori"),
            MedicationCaseItem(name="Atorvastatina 40 mg", status="chronic", purpose_code="dyslipidemia_cv", dose_text="40 mg"),
        ],
        care_context=CareContextInput(
            observed_symptoms=[ObservedSymptomInput(code="muscle_pain", onset="new_after_med", onset_days=3)],
            dinner_style="spain",
        ),
        profile=PatientProfileInput(
            age_band="65-79",
            country_iso2="ES",
            exposures=["potassium_salt", "cbd"],
        ),
        use_live_apis=False,
    )
    res = await run_analysis(req)

    # 24h schedule separates Levothyroxine (fasting_early) from Calcium (midday) and uses Spain dinner time (21:30)
    assert res.daily_schedule is not None
    slot_map = {s.slot_id: [it.drug_inn_en for it in s.items] for s in res.daily_schedule.slots}
    assert "levothyroxine" in slot_map.get("fasting_early", [])
    assert "calcium carbonate" in slot_map.get("midday", [])
    assert len(res.daily_schedule.cannot_fix_by_spacing_es) >= 1

    # Observed muscle pain correlates with Atorvastatin + Clarithromycin and escalates to urgent_er!
    assert len(res.symptom_correlations) == 1
    assert res.symptom_correlations[0].urgency_tier == "urgent_er"
    assert "Atorvastatina" in res.symptom_correlations[0].suspected_drugs_es

    # 3-tier symptom triage & teach-back populated
    assert len(res.symptom_triage) >= 3
    assert len(res.teach_back_points_es) >= 2

    # 30-second clinical brief has EHR copy + SEFAC/Dader SBAR referral note
    assert res.clinical_brief_30s is not None
    assert "REVISIÓN FARMACOTERAPÉUTICA" in res.clinical_brief_30s.ehr_copy_text_es
    assert "SBAR" in res.clinical_brief_30s.pharmacist_referral_sbar_es
    assert res.clinical_brief_30s.tier1_count >= 2

    # New everyday exposures (potassium salt + enalapril, CBD + clopidogrel)
    assert any(e.exposure == "potassium_salt" and e.drug_inn_en == "enalapril" for e in res.exposure_alerts)
    assert any(e.exposure == "cbd" and e.drug_inn_en == "clopidogrel" for e in res.exposure_alerts)


@pytest.mark.asyncio
async def test_v040_corticosteroid_and_class_duplication_safety_fixes():
    # 1. Safety Fix #1: Prednisone + Ibuprofen (MAJOR GI bleed/ulcer) and Prednisone + Warfarin (MAJOR)
    req_cort = AnalyzeRequest(
        medications=["Prednisona", "Ibuprofeno", "Warfarina"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        use_live_apis=False,
    )
    res_cort = await run_analysis(req_cort)
    assert res_cort.overall_vigilance_level == "priority"
    assert any(
        {i.drug_a_en, i.drug_b_en} == {"prednisone", "ibuprofen"} and i.severity == "major"
        for i in res_cort.interactions
    )
    assert any(
        {i.drug_a_en, i.drug_b_en} == {"prednisone", "warfarin"} and i.severity == "major"
        for i in res_cort.interactions
    )

    # 2. Safety Fix #2: Therapeutic class duplications (PPI+PPI, Statin+Statin, Benzo+Benzo, SSRI+SSRI)
    req_dups = AnalyzeRequest(
        medications=[
            "Omeprazol", "Esomeprazol",
            "Atorvastatina", "Simvastatina",
            "Lorazepam", "Alprazolam",
            "Sertralina", "Escitalopram",
        ],
        profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        use_live_apis=False,
    )
    res_dups = await run_analysis(req_dups)
    dup_pairs = [{i.drug_a_en, i.drug_b_en} for i in res_dups.interactions if "duplic" in i.title_es.lower()]
    assert {"omeprazole", "esomeprazole"} in dup_pairs
    assert {"atorvastatin", "simvastatin"} in dup_pairs
    assert {"lorazepam", "alprazolam"} in dup_pairs
    assert {"sertraline", "escitalopram"} in dup_pairs
    assert res_dups.clinical_brief_30s is not None
    assert len(res_dups.clinical_brief_30s.prm_need_bullets_es) >= 3


@pytest.mark.asyncio
async def test_v040_regimen_coherence_synergies_cascades_start_sadmans_and_prm():
    # Flagship polypharmacy older-adult case: cascades, Triple Whammy, B12, SADMANS, HTA synergy & PRM Dáder
    req = AnalyzeRequest(
        medications=["Amlodipino", "Furosemida", "Enalapril", "Ibuprofeno", "Omeprazol", "Metformina", "Codeína"],
        chronic_medications=["Amlodipino", "Furosemida", "Enalapril", "Omeprazol", "Metformina"],
        medication_entries=[
            MedicationCaseItem(name="Amlodipino", status="chronic", treatment_stage="chronic_months", purpose_code="hypertension"),
            MedicationCaseItem(name="Furosemida", status="chronic", treatment_stage="chronic_months", purpose_code="hypertension"),
            MedicationCaseItem(name="Enalapril", status="chronic", treatment_stage="chronic_months", purpose_code="hypertension"),
            MedicationCaseItem(name="Ibuprofeno", status="otc_supplement", treatment_stage="prn_otc", purpose_code="pain_inflammation"),
            MedicationCaseItem(name="Omeprazol", status="chronic", treatment_stage="chronic_months", purpose_code="gerd_ulcer"),
            MedicationCaseItem(name="Metformina", status="chronic", treatment_stage="chronic_months", purpose_code="diabetes"),
            MedicationCaseItem(name="Codeína", status="new_rx", treatment_stage="to_start"),
        ],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        use_live_apis=False,
    )
    res = await run_analysis(req)
    assert res.regimen_coherence is not None
    coh = res.regimen_coherence

    # Synergy (RAAS + Amlodipine) + Goal groups + Timeline milestones + SADMANS sick-day rules
    assert any(s.synergy_id == "synergy_htn_raas_ccb" for s in coh.synergy_explanations)
    assert len(coh.goal_groups) >= 2
    assert len(coh.sick_day_rules_es) >= 1

    # Prescribing cascades: Amlodipine->Furosemide, Enalapril->Codeine, Chronic PPI+Metformin B12
    prompt_ids = {p.prompt_id for p in coh.optimization_prompts}
    assert "cascade_amlodipine_diuretic" in prompt_ids
    assert "cascade_enalapril_codeine" in prompt_ids
    assert "cascade_ppi_metformin_b12" in prompt_ids
    for p in coh.optimization_prompts:
        assert p.when_intentional_es
        assert p.shared_decision_question_es

    # Monitoring orders split into safety (Vit B12) AND efficacy (HbA1c)
    assert any("b12" in m.test_name_es.lower() and m.order_purpose == "safety" for m in res.monitoring_orders)
    assert any("hba1c" in m.test_name_es.lower() and m.order_purpose == "efficacy" for m in res.monitoring_orders)

    # PRM Dáder populated in 30s brief
    assert res.clinical_brief_30s is not None
    assert len(res.clinical_brief_30s.prm_need_bullets_es) >= 1
    assert len(res.clinical_brief_30s.prm_safety_bullets_es) >= 1


@pytest.mark.asyncio
async def test_v040_paused_by_md_excludes_false_active_ddi_and_new_catalog_drugs():
    # 1. Paused Atorvastatin during Clarithromycin H. pylori course must NOT fire active red DDI or enter pillbox!
    req_paused = AnalyzeRequest(
        medications=["Omeprazol", "Claritromicina", "Amoxicilina", "Atorvastatina 40 mg"],
        medication_entries=[
            MedicationCaseItem(name="Omeprazol", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Claritromicina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Amoxicilina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Atorvastatina 40 mg", status="chronic", treatment_stage="paused_md", purpose_code="dyslipidemia_cv", dose_text="40 mg"),
        ],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        use_live_apis=False,
    )
    res_p = await run_analysis(req_paused)
    atorva = next(d for d in res_p.drugs if d.drug.inn_en == "atorvastatin")
    assert atorva.drug.is_paused_by_md is True
    assert atorva.actionability_tier == "reference_only"
    assert not any({i.drug_a_en, i.drug_b_en} == {"atorvastatin", "clarithromycin"} for i in res_p.interactions)
    pillbox_inns = {it.drug_inn_en for s in res_p.daily_schedule.slots for it in s.items}
    assert "atorvastatin" not in pillbox_inns
    assert any("Atorvastatina" in w and "PAUSADO" in w for w in res_p.daily_schedule.pillbox_warnings_es)
    # H. pylori synergy + eradication breath/stool efficacy test order
    assert any(s.synergy_id == "synergy_h_pylori" for s in res_p.regimen_coherence.synergy_explanations)
    assert any("aliento" in m.test_name_es.lower() and m.order_purpose == "efficacy" for m in res_p.monitoring_orders)

    # 2. New LATAM/Spain drugs & combos: Frenadol + Paracetamol dup, Lithium + Ibuprofen, Methotrexate + Cotrimoxazol, OC + Rifampin
    req_new = AnalyzeRequest(
        medications=["Frenadol", "Paracetamol", "Litio", "Ibuprofeno", "Metotrexato", "Cotrimoxazol", "Anticonceptivo oral", "Rifampicina"],
        profile=PatientProfileInput(age_band="18-39", country_iso2="ES", sex="female"),
        use_live_apis=False,
    )
    res_new = await run_analysis(req_new)
    assert any(dup.inn_en == "acetaminophen" for dup in res_new.duplicate_alerts)
    assert any({i.drug_a_en, i.drug_b_en} == {"lithium", "ibuprofen"} and i.severity == "major" for i in res_new.interactions)
    assert any("methotrexate" in {i.drug_a_en, i.drug_b_en} and i.severity == "major" for i in res_new.interactions)
    assert any({i.drug_a_en, i.drug_b_en} == {"oral contraceptive", "rifampin"} and i.severity == "major" for i in res_new.interactions)

    # 3. START omission: DAPT (Aspirina + Clopidogrel) without gastroprotection in 65-79y + chronic PPI reassessment in 40-64y
    req_start = AnalyzeRequest(
        medications=["Aspirina", "Clopidogrel", "Empagliflozina"],
        chronic_medications=["Aspirina", "Clopidogrel", "Empagliflozina"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
        use_live_apis=False,
    )
    res_start = await run_analysis(req_start)
    assert any(p.prompt_id == "start_dapt_gastroprotection" for p in res_start.regimen_coherence.optimization_prompts)
    assert any(s.synergy_id == "synergy_dapt_cv" for s in res_start.regimen_coherence.synergy_explanations)
    assert len(res_start.regimen_coherence.sick_day_rules_es) >= 1

    req_ppi_adult = AnalyzeRequest(
        medications=["Omeprazol"],
        chronic_medications=["Omeprazol"],
        medication_entries=[MedicationCaseItem(name="Omeprazol", status="chronic", treatment_stage="chronic_months", purpose_code="gerd_ulcer")],
        profile=PatientProfileInput(age_band="40-64", country_iso2="MX"),
        use_live_apis=False,
    )
    res_ppi_adult = await run_analysis(req_ppi_adult)
    assert res_ppi_adult.drugs[0].drug.reassessment_note_es is not None
    assert any(p.prompt_id == "legacy_chronic_ppi_review" for p in res_ppi_adult.regimen_coherence.optimization_prompts)


@pytest.mark.asyncio
async def test_v050_sns_five_new_genes_and_ribef_subregions():
    req_es = AnalyzeRequest(
        medications=["Abacavir", "Irinotecán", "Efavirenz", "Primaquina", "Gentamicina"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        use_live_apis=False,
    )
    res_es = await run_analysis(req_es)
    genes_found = {pgx.gene for ds in res_es.drugs for pgx in ds.pgx_findings}
    assert {"HLA-B*57:01", "UGT1A1", "CYP2B6", "G6PD", "MT-RNR1"}.issubset(genes_found)
    assert all(
        pgx.sns_spain_note_es is not None and "cgen.sanidad.gob.es" in pgx.sns_spain_note_es
        for ds in res_es.drugs
        for pgx in ds.pgx_findings
    )
    assert res_es.country_context.adr_portal_url == "https://www.notificaram.es"
    assert res_es.country_context.ribef_subregion_note_es is not None

    req_mx = AnalyzeRequest(
        medications=["Azatioprina"],
        profile=PatientProfileInput(age_band="18-39", country_iso2="MX"),
        use_live_apis=False,
    )
    res_mx = await run_analysis(req_mx)
    assert "NUDT15*3" in (res_mx.country_context.ribef_subregion_note_es or "")
    assert "OrganizationID=MX" in res_mx.country_context.adr_portal_url


@pytest.mark.asyncio
async def test_v050_ergotamine_arni_allergies_acb_comparator_and_frailty_tapering():
    # 1. Ergotamine (Migranol) + Clarithromycin + Sacubitril/Valsartan + Enalapril + Plidan in MX
    req_crit = AnalyzeRequest(
        medications=["Migranol", "Claritromicina", "Entresto", "Enalapril", "Plidan"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="MX"),
        use_live_apis=False,
    )
    res_crit = await run_analysis(req_crit)
    assert any(
        {i.drug_a_en, i.drug_b_en} == {"ergotamine", "clarithromycin"} and i.severity == "major"
        for i in res_crit.interactions
    )
    assert any(
        {i.drug_a_en, i.drug_b_en} == {"sacubitril/valsartan", "enalapril"} and i.severity == "major"
        for i in res_crit.interactions
    )
    # Country-scoped Plidan in MX resolves cleanly to pargeverine (NOT diazepam)!
    assert any(ds.drug.inn_en == "pargeverine" for ds in res_crit.drugs)

    # 2. Penicillin allergy + Excipient intolerance + Quantitative ACB >= 3 + Family Comparator + Frailty tapering
    req_full = AnalyzeRequest(
        medications=["Amoxicilina", "Clopidogrel", "Omeprazol", "Amitriptilina", "Paroxetina", "Lorazepam", "Glibenclamida", "Atorvastatina"],
        chronic_medications=["Clopidogrel", "Omeprazol", "Amitriptilina", "Paroxetina", "Lorazepam", "Glibenclamida", "Atorvastatina"],
        profile=PatientProfileInput(
            age_band="80+",
            country_iso2="CL",
            allergies=["penicillin_betalactam"],
            excipient_intolerances=["lactose"],
            is_frail_older_adult=True,
        ),
        use_live_apis=False,
    )
    res_full = await run_analysis(req_full)
    assert res_full.overall_vigilance_level == "priority"
    assert any(a.tag == "penicillin_betalactam" and a.drug_inn_en == "amoxicillin" and a.severity == "major" for a in res_full.allergy_alerts)
    assert any(a.alert_kind == "excipient_intolerance" and a.tag == "lactose" for a in res_full.allergy_alerts)
    assert res_full.anticholinergic_burden is not None
    assert res_full.anticholinergic_burden.total_acb_score >= 7
    assert res_full.anticholinergic_burden.risk_level == "high"
    # Family comparator surfaces PPI comparison (Pantoprazol clean vs Omeprazol clash with Clopidogrel!)
    ppi_comp = next((c for c in res_full.family_comparisons if c.family_id == "family_gastroprotection"), None)
    assert ppi_comp is not None
    panto = next(o for o in ppi_comp.options if o.inn_en == "pantoprazole")
    omep = next(o for o in ppi_comp.options if o.inn_en == "omeprazole")
    assert omep.has_cyp_clash is True
    assert panto.has_cyp_clash is False
    # Frailty + Bruyere tapering guides
    assert any(p.prompt_id == "frail_hypoglycemia_review" for p in res_full.regimen_coherence.optimization_prompts)
    assert any(len(p.tapering_guide_steps_es) >= 2 for p in res_full.regimen_coherence.optimization_prompts)
    assert res_full.country_context.adr_portal_url == "https://svi.ispch.gob.cl/"


@pytest.mark.asyncio
async def test_v060_friendly_guide_expected_combination_duration_food_alcohol_and_smoking_cyp1a2():
    # 1. Clean H. pylori regimen -> expected combination, calm mood, food + smoking notes
    req_hp = AnalyzeRequest(
        medications=["Omeprazol", "Claritromicina", "Amoxicilina"],
        medication_entries=[
            MedicationCaseItem(name="Omeprazol", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Claritromicina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Amoxicilina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
        ],
        profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        use_live_apis=False,
    )
    res_hp = await run_analysis(req_hp)
    fg = res_hp.friendly_guide
    assert fg is not None
    assert fg.companion_mood == "calm"
    assert fg.combination_status in ("expected_with_follow_up", "expected_well_known")
    assert len(fg.ask_doctor_questions_es) >= 2
    assert all(d.status == "expected" for d in fg.duration_assessments)
    assert fg.lifestyle_guidance.food.status == "caution"
    assert any("h. pylori" in it.advice_es.lower() for it in fg.lifestyle_guidance.smoking.items)
    assert fg.non_prescription_guidance is None

    # 2. Smoking CYP1A2 (Olanzapina) + Alcohol Disulfiram (Metronidazol) + Chronic NSAID duration mismatch
    req_life = AnalyzeRequest(
        medications=["Olanzapina", "Metronidazol", "Ibuprofeno"],
        chronic_medications=["Olanzapina", "Ibuprofeno"],
        medication_entries=[
            MedicationCaseItem(name="Olanzapina", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Metronidazol", status="new_rx", treatment_stage="to_start"),
            MedicationCaseItem(name="Ibuprofeno", status="chronic", treatment_stage="chronic_months"),
        ],
        profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        use_live_apis=False,
    )
    res_life = await run_analysis(req_life)
    fg2 = res_life.friendly_guide
    assert fg2 is not None
    assert fg2.lifestyle_guidance.alcohol.status == "avoid"
    assert any("72 horas" in it.advice_es for it in fg2.lifestyle_guidance.alcohol.items)
    assert fg2.lifestyle_guidance.smoking.status == "avoid"
    assert any("CYP1A2" in it.advice_es and "dejar de fumar" in it.advice_es.lower() for it in fg2.lifestyle_guidance.smoking.items)
    ibu_dur = next(d for d in fg2.duration_assessments if d.drug_inn_en == "ibuprofen")
    assert ibu_dur.status == "review_duration"


@pytest.mark.asyncio
async def test_v060_non_prescription_pharmacy_and_self_medication_guidance():
    req_nrx = AnalyzeRequest(
        medications=["Enalapril", "Metformina", "Ibuprofeno", "Amoxicilina"],
        chronic_medications=["Enalapril", "Metformina"],
        medication_entries=[
            MedicationCaseItem(name="Enalapril", status="chronic", treatment_stage="chronic_months", prescription_source="prescribed_md"),
            MedicationCaseItem(name="Metformina", status="chronic", treatment_stage="chronic_months", prescription_source="prescribed_md"),
            MedicationCaseItem(name="Ibuprofeno", status="otc_supplement", treatment_stage="prn_otc", prescription_source="pharmacy_suggested"),
            MedicationCaseItem(name="Amoxicilina", status="new_rx", treatment_stage="to_start", prescription_source="self_or_other"),
        ],
        profile=PatientProfileInput(age_band="65-79", country_iso2="MX"),
        use_live_apis=False,
    )
    res_nrx = await run_analysis(req_nrx)
    fg = res_nrx.friendly_guide
    assert fg is not None
    assert fg.companion_mood == "guardian"
    assert fg.combination_status == "priority_pause_and_ask"
    assert fg.non_prescription_guidance is not None
    nrx = fg.non_prescription_guidance
    assert nrx.has_non_rx_items is True
    assert nrx.highest_risk_level == "high_risk_needs_md"
    assert len(nrx.items) == 2
    by_inn = {it.drug_inn_en: it for it in nrx.items}
    assert by_inn["amoxicillin"].source_origin == "self_or_other"
    assert by_inn["amoxicillin"].risk_tier == "high_risk_needs_md"
    assert "antibiótico" in by_inn["amoxicillin"].why_needs_medical_review_es.lower()
    assert by_inn["ibuprofen"].source_origin == "pharmacy_suggested"
    assert by_inn["ibuprofen"].risk_tier == "high_risk_needs_md"
    # Clinician brief also sees the non-Rx reconciliation tags!
    assert res_nrx.clinical_brief_30s is not None
    assert "[sin receta: farmacia]" in res_nrx.clinical_brief_30s.ehr_copy_text_es
    assert "[sin receta: tercero/propia]" in res_nrx.clinical_brief_30s.ehr_copy_text_es


@pytest.mark.asyncio
async def test_v070_nitrates_pde5_contraindication_and_unresolved_anti_false_reassurance():
    # 1. Héctor: Sildenafilo (farmacia) + Mononitrato de isosorbida + Tamsulosina + Bisoprolol + Aspirina
    req_hector = AnalyzeRequest(
        medications=[
            "Mononitrato de isosorbida",
            "Tamsulosina",
            "Bisoprolol",
            "Aspirina",
            "Sildenafilo",
        ],
        chronic_medications=["Mononitrato de isosorbida", "Tamsulosina", "Bisoprolol", "Aspirina"],
        medication_entries=[
            MedicationCaseItem(name="Mononitrato de isosorbida", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Tamsulosina", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Bisoprolol", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Aspirina", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Sildenafilo", status="otc_supplement", treatment_stage="prn_otc", prescription_source="pharmacy_suggested"),
        ],
        profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="PE"),
        use_live_apis=False,
    )
    res_h = await run_analysis(req_hector)
    assert res_h.unresolved_inputs == []
    assert res_h.overall_vigilance_level == "priority"
    assert res_h.friendly_guide is not None
    assert res_h.friendly_guide.companion_mood == "guardian"
    assert res_h.friendly_guide.combination_status == "priority_pause_and_ask"
    assert any(
        {"isosorbide mononitrate", "sildenafil"}.issubset({i.drug_a_en, i.drug_b_en}) and i.severity == "major"
        for i in res_h.interactions
    )
    assert any(
        {"tamsulosin", "sildenafil"}.issubset({i.drug_a_en, i.drug_b_en}) and i.severity == "major"
        for i in res_h.interactions
    )
    # Sildenafil MUST be isolated in hold_confirm and separated from chronic meds
    hold_slot = next((s for s in res_h.daily_schedule.slots if s.slot_id == "hold_confirm"), None)
    assert hold_slot is not None
    assert any(it.drug_inn_en == "sildenafil" for it in hold_slot.items)
    nrx = res_h.friendly_guide.non_prescription_guidance
    assert nrx is not None
    assert "Sildenafilo" in nrx.pause_non_rx_drugs_es
    assert "Mononitrato de isosorbida (Nitrato)" in nrx.keep_chronic_drugs_es

    # 2. Hard anti-false-reassurance gate whenever ANY input is unresolved (even when prescribed_md!)
    req_unres = AnalyzeRequest(
        medications=["MedicamentoInexistenteXYZ", "Sildenafilo"],
        medication_entries=[
            MedicationCaseItem(name="MedicamentoInexistenteXYZ", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Sildenafilo", status="otc_supplement", treatment_stage="prn_otc", prescription_source="prescribed_md"),
        ],
        profile=PatientProfileInput(age_band="40-64", country_iso2="PE"),
        use_live_apis=False,
    )
    res_u = await run_analysis(req_unres)
    assert "MedicamentoInexistenteXYZ" in res_u.unresolved_inputs
    assert res_u.friendly_guide is not None
    assert res_u.friendly_guide.companion_mood == "guardian"
    assert res_u.friendly_guide.combination_status == "incomplete_review"
    assert "MedicamentoInexistenteXYZ" in res_u.friendly_guide.combination_headline_es


@pytest.mark.asyncio
async def test_v070_pediatric_reye_allergy_hold_and_pregnancy_zero_alcohol():
    # 1. Pediatric 6yo child: Aspirina -> Reye alert, hold_confirm, NOT never_stop_abruptly, no adult alcohol/smoking copy
    req_ped = AnalyzeRequest(
        medications=["Amoxicilina", "Ibuprofeno", "Paracetamol", "Aspirina"],
        medication_entries=[
            MedicationCaseItem(name="Amoxicilina", status="new_rx", treatment_stage="to_start"),
            MedicationCaseItem(name="Ibuprofeno", status="otc_supplement", treatment_stage="prn_otc"),
            MedicationCaseItem(name="Paracetamol", status="otc_supplement", treatment_stage="prn_otc"),
            MedicationCaseItem(name="Aspirina", status="otc_supplement", treatment_stage="prn_otc", prescription_source="self_or_other"),
        ],
        profile=PatientProfileInput(
            age_band="0-17", pediatric_sub_band="6-11", weight_kg=22.0, country_iso2="MX"
        ),
        use_live_apis=False,
    )
    res_p = await run_analysis(req_ped)
    assert res_p.overall_vigilance_level == "priority"
    asa_card = next(c for c in res_p.drugs if c.drug.inn_en == "aspirin")
    assert asa_card.actionability_tier == "avoid_modify"
    assert asa_card.drug.discontinuation_class != "never_stop_abruptly"
    hold_slot = next((s for s in res_p.daily_schedule.slots if s.slot_id == "hold_confirm"), None)
    assert hold_slot is not None and any(it.drug_inn_en == "aspirin" for it in hold_slot.items)
    assert res_p.friendly_guide is not None
    assert res_p.friendly_guide.pediatric_note_es is not None
    assert "pediátrico" in res_p.friendly_guide.lifestyle_guidance.alcohol.headline_es.lower()

    # 2. Pregnant allergy (penicillin + Amoxicilina) + Levotiroxina/Hierro/Calcio spacing + zero alcohol/tobacco
    req_preg = AnalyzeRequest(
        medications=["Levotiroxina", "Sulfato ferroso", "Carbonato de calcio", "Amoxicilina"],
        chronic_medications=["Levotiroxina", "Sulfato ferroso", "Carbonato de calcio"],
        medication_entries=[
            MedicationCaseItem(name="Levotiroxina", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Sulfato ferroso", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Carbonato de calcio", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Amoxicilina", status="new_rx", treatment_stage="to_start"),
        ],
        profile=PatientProfileInput(
            age_band="18-39", sex="female", pregnant=True, allergies=["penicillin_betalactam"], country_iso2="CO"
        ),
        use_live_apis=False,
    )
    res_pr = await run_analysis(req_preg)
    assert len(res_pr.allergy_alerts) == 1
    amox_card = next(c for c in res_pr.drugs if c.drug.inn_en == "amoxicillin")
    assert amox_card.vigilance_level == "priority" and amox_card.actionability_tier == "avoid_modify"
    slots_map = {s.slot_id: [i.drug_inn_en for i in s.items] for s in res_pr.daily_schedule.slots}
    assert "amoxicillin" in slots_map.get("hold_confirm", [])
    assert "levothyroxine" in slots_map.get("fasting_early", [])
    assert "ferrous sulfate" in slots_map.get("midday", [])
    assert "calcium carbonate" in slots_map.get("with_dinner", [])
    assert res_pr.friendly_guide is not None
    assert res_pr.friendly_guide.pregnancy_banner_es is not None
    assert res_pr.friendly_guide.lifestyle_guidance.alcohol.status == "avoid"
    assert res_pr.friendly_guide.lifestyle_guidance.smoking.status == "avoid"


@pytest.mark.asyncio
async def test_v070_tapsin_decongestant_glp1_weekly_uti_and_herbs_cbd():
    # 1. Tapsin 4-ingredient expansion + bare-dose Tafirol 500 + Losartán decongestant clash
    req_flu = AnalyzeRequest(
        medications=["Losartán", "Tapsin", "Tafirol 500"],
        chronic_medications=["Losartán"],
        medication_entries=[
            MedicationCaseItem(name="Losartán", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Tapsin", status="otc_supplement", treatment_stage="prn_otc", prescription_source="pharmacy_suggested"),
            MedicationCaseItem(name="Tafirol 500", status="otc_supplement", treatment_stage="prn_otc", prescription_source="self_or_other"),
        ],
        profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        use_live_apis=False,
    )
    res_flu = await run_analysis(req_flu)
    assert res_flu.unresolved_inputs == []
    assert any(d.inn_en == "acetaminophen" for d in res_flu.duplicate_alerts)
    assert any(
        {"phenylephrine", "losartan"}.issubset({i.drug_a_en, i.drug_b_en}) and i.severity == "major"
        for i in res_flu.interactions
    )

    # 2. GLP-1 Semaglutide weekly_fixed + Levothyroxine + GI nausea symptom correlation
    req_glp = AnalyzeRequest(
        medications=["Semaglutida", "Metformina", "Levotiroxina", "Rosuvastatina"],
        chronic_medications=["Metformina", "Levotiroxina", "Rosuvastatina"],
        medication_entries=[
            MedicationCaseItem(name="Semaglutida", status="new_rx", treatment_stage="starting_weeks"),
            MedicationCaseItem(name="Metformina", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Levotiroxina", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Rosuvastatina", status="chronic", treatment_stage="chronic_months"),
        ],
        care_context=CareContextInput(
            observed_symptoms=[ObservedSymptomInput(code="gi_nausea_diarrhea", onset="new_after_med")]
        ),
        profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        use_live_apis=False,
    )
    res_glp = await run_analysis(req_glp)
    slots_glp = {s.slot_id: [i.drug_inn_en for i in s.items] for s in res_glp.daily_schedule.slots}
    assert "semaglutide" in slots_glp.get("weekly_fixed", [])
    assert any({"semaglutide", "levothyroxine"}.issubset({i.drug_a_en, i.drug_b_en}) for i in res_glp.interactions)
    assert any(c.symptom_code == "gi_nausea_diarrhea" for c in res_glp.symptom_correlations)

    # 3. Camila: UTI + candidiasis + OCP (zero unresolved, single_dose lane, moderate/attentive aligned)
    req_uti = AnalyzeRequest(
        medications=["Anticonceptivo oral combinado", "Fosfomicina", "Fluconazol", "Fenazopiridina"],
        chronic_medications=["Anticonceptivo oral combinado"],
        medication_entries=[
            MedicationCaseItem(name="Anticonceptivo oral combinado", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Fosfomicina", status="new_rx", treatment_stage="to_start"),
            MedicationCaseItem(name="Fluconazol", status="new_rx", treatment_stage="to_start", prescription_source="pharmacy_suggested"),
            MedicationCaseItem(name="Fenazopiridina", status="otc_supplement", treatment_stage="prn_otc", prescription_source="pharmacy_suggested"),
        ],
        profile=PatientProfileInput(age_band="18-39", sex="female", country_iso2="CO"),
        use_live_apis=False,
    )
    res_uti = await run_analysis(req_uti)
    assert res_uti.unresolved_inputs == []
    assert res_uti.overall_vigilance_level == "moderate"
    assert res_uti.friendly_guide is not None
    assert res_uti.friendly_guide.companion_mood == "attentive"
    slots_uti = {s.slot_id: [i.drug_inn_en for i in s.items] for s in res_uti.daily_schedule.slots}
    assert {"fosfomycin", "fluconazole"}.issubset(set(slots_uti.get("single_dose", [])))
    assert "phenazopyridine" in slots_uti.get("prn_as_needed", [])

    # 4. Diego: Sertralina + Clonazepam + Melatonina + Magnesio + Hypericum/CBD exposures + offline driving warning
    req_herbs = AnalyzeRequest(
        medications=["Sertralina", "Clonazepam", "Melatonina", "Magnesio"],
        chronic_medications=["Sertralina"],
        medication_entries=[
            MedicationCaseItem(name="Sertralina", status="new_rx", treatment_stage="starting_weeks"),
            MedicationCaseItem(name="Clonazepam", status="otc_supplement", treatment_stage="prn_otc"),
            MedicationCaseItem(name="Melatonina", status="otc_supplement", treatment_stage="prn_otc", prescription_source="pharmacy_suggested"),
            MedicationCaseItem(name="Magnesio", status="chronic", treatment_stage="chronic_months", prescription_source="self_or_other"),
        ],
        profile=PatientProfileInput(age_band="18-39", country_iso2="MX", exposures=["st_johns_wort", "cbd"]),
        use_live_apis=False,
    )
    res_hb = await run_analysis(req_herbs)
    assert res_hb.unresolved_inputs == []
    assert any(e.exposure == "cbd" and e.drug_inn_en == "clonazepam" for e in res_hb.exposure_alerts)
    assert any(e.exposure == "st_johns_wort" and e.drug_inn_en == "sertraline" for e in res_hb.exposure_alerts)
    clon_card = next(c for c in res_hb.drugs if c.drug.inn_en == "clonazepam")
    assert clon_card.pharmacovigilance is not None and clon_card.pharmacovigilance.cima_driving_warning is True
    assert res_hb.friendly_guide is not None
    assert res_hb.friendly_guide.lifestyle_guidance.smoking.status == "caution"


@pytest.mark.asyncio
async def test_v070_short_protected_cort_nsaid_geriatric_acb6_and_colchicine_gout():
    # 1. Protected short-course Dexketoprofeno + Prednisona + Omeprazol (<65, no alcohol) -> moderate intentional
    req_back = AnalyzeRequest(
        medications=["Dexketoprofeno", "Prednisona", "Omeprazol"],
        medication_entries=[
            MedicationCaseItem(name="Dexketoprofeno", status="new_rx", treatment_stage="to_start"),
            MedicationCaseItem(name="Prednisona", status="new_rx", treatment_stage="to_start"),
            MedicationCaseItem(name="Omeprazol", status="new_rx", treatment_stage="to_start", purpose_code="gastroprotection"),
        ],
        profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        use_live_apis=False,
    )
    res_back = await run_analysis(req_back)
    cort_nsaid = next(
        i for i in res_back.interactions if {"prednisone", "dexketoprofen"}.issubset({i.drug_a_en, i.drug_b_en})
    )
    assert cort_nsaid.severity == "moderate"
    assert cort_nsaid.is_often_intentional is True

    # 2. Sofía geriatric ACB=6 -> priority + guardian + Beers sedatives held + safer_options_es
    req_sofia = AnalyzeRequest(
        medications=["Enalapril", "Amlodipino", "Furosemida", "Glibenclamida", "Omeprazol", "Clorfenamina", "Ciclobenzaprina"],
        chronic_medications=["Enalapril", "Amlodipino", "Furosemida", "Glibenclamida", "Omeprazol"],
        medication_entries=[
            MedicationCaseItem(name="Enalapril", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Amlodipino", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Furosemida", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Glibenclamida", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Omeprazol", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Clorfenamina", status="otc_supplement", treatment_stage="prn_otc", prescription_source="pharmacy_suggested"),
            MedicationCaseItem(name="Ciclobenzaprina", status="otc_supplement", treatment_stage="prn_otc", prescription_source="self_or_other"),
        ],
        profile=PatientProfileInput(age_band="80+", is_frail_older_adult=True, country_iso2="PE"),
        use_live_apis=False,
    )
    res_sof = await run_analysis(req_sofia)
    assert res_sof.anticholinergic_burden is not None and res_sof.anticholinergic_burden.total_acb_score >= 6
    assert res_sof.overall_vigilance_level == "priority"
    assert res_sof.friendly_guide is not None
    assert res_sof.friendly_guide.companion_mood == "guardian"
    nrx_sof = res_sof.friendly_guide.non_prescription_guidance
    assert nrx_sof is not None
    assert any(len(it.safer_options_es) > 0 for it in nrx_sof.items)
    hold_sof = next((s for s in res_sof.daily_schedule.slots if s.slot_id == "hold_confirm"), None)
    assert hold_sof is not None
    assert {"chlorpheniramine", "cyclobenzaprine"}.issubset({it.drug_inn_en for it in hold_sof.items})

    # 3. Esteban gout: Colchicina + Atorvastatina + Alopurinol + Naproxeno + severe_diarrhea -> urgent_er + uric acid lab
    req_gout = AnalyzeRequest(
        medications=["Alopurinol", "Colchicina", "Naproxeno", "Atorvastatina"],
        chronic_medications=["Alopurinol", "Atorvastatina"],
        medication_entries=[
            MedicationCaseItem(name="Alopurinol", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Atorvastatina", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Colchicina", status="new_rx", treatment_stage="to_start"),
            MedicationCaseItem(name="Naproxeno", status="otc_supplement", treatment_stage="prn_otc"),
        ],
        care_context=CareContextInput(
            observed_symptoms=[ObservedSymptomInput(code="severe_diarrhea", onset="new_after_med")]
        ),
        profile=PatientProfileInput(age_band="40-64", sex="male", exposures=["alcohol"], country_iso2="AR"),
        use_live_apis=False,
    )
    res_g = await run_analysis(req_gout)
    assert any("ácido úrico" in o.test_name_es.lower() for o in res_g.monitoring_orders)
    diar = next(c for c in res_g.symptom_correlations if c.symptom_code == "severe_diarrhea")
    assert diar.urgency_tier == "urgent_er"
    statin_comp = next((f for f in res_g.family_comparisons if f.family_id == "family_statins"), None)
    assert statin_comp is not None
    assert "claritromicina" not in statin_comp.trigger_reason_es.lower()


@pytest.mark.asyncio
async def test_v080_curated_knowledge_cube_offline_first_and_high_volume_expansion(tmp_path, monkeypatch):
    from app import db as db_mod

    # 1. Paxlovid + Simvastatina + Combodart + Combogesic + Paracetamol -> CONTRAINDICADO + combo expansions + hidden duplicate!
    req_pax = AnalyzeRequest(
        medications=["Paxlovid", "Simvastatina", "Combodart", "Combogesic", "Paracetamol"],
        chronic_medications=["Simvastatina", "Combodart"],
        medication_entries=[
            MedicationCaseItem(name="Paxlovid", status="new_rx", treatment_stage="to_start"),
            MedicationCaseItem(name="Simvastatina", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Combodart", status="chronic", treatment_stage="chronic_months"),
            MedicationCaseItem(name="Combogesic", status="otc_supplement", treatment_stage="prn_otc"),
            MedicationCaseItem(name="Paracetamol", status="otc_supplement", treatment_stage="prn_otc"),
        ],
        profile=PatientProfileInput(age_band="65-79", sex="male", country_iso2="ES"),
        use_live_apis=False,
    )
    res_pax = await run_analysis(req_pax)
    assert res_pax.unresolved_inputs == []
    inns = {d.drug.inn_en for d in res_pax.drugs}
    assert {"nirmatrelvir/ritonavir", "simvastatin", "dutasteride", "tamsulosin", "acetaminophen", "ibuprofen"}.issubset(inns)
    assert any(
        {"nirmatrelvir/ritonavir", "simvastatin"}.issubset({i.drug_a_en, i.drug_b_en}) and i.severity == "major"
        for i in res_pax.interactions
    )
    assert any(d.inn_en == "acetaminophen" for d in res_pax.duplicate_alerts)

    # 2. Ciprofloxacin + Tizanidine CONTRAINDICADO, Isotretinoin + Doxycycline CONTRAINDICADO, Oxybutynin + Solifenacin ACB=6
    req_hi = AnalyzeRequest(
        medications=["Ciprofloxacino", "Tizanidina", "Isotretinoína", "Doxiciclina", "Oxibutinina", "Solifenacina"],
        profile=PatientProfileInput(age_band="18-39", sex="female", pregnant=True, country_iso2="CL"),
        use_live_apis=False,
    )
    res_hi = await run_analysis(req_hi)
    assert res_hi.unresolved_inputs == []
    assert any({"ciprofloxacin", "tizanidine"}.issubset({i.drug_a_en, i.drug_b_en}) and i.severity == "major" for i in res_hi.interactions)
    assert any({"isotretinoin", "doxycycline"}.issubset({i.drug_a_en, i.drug_b_en}) and i.severity == "major" for i in res_hi.interactions)
    assert res_hi.anticholinergic_burden is not None and res_hi.anticholinergic_burden.total_acb_score >= 6
    iso_card = next(c for c in res_hi.drugs if c.drug.inn_en == "isotretinoin")
    assert iso_card.pharmacovigilance is not None and iso_card.pharmacovigilance.pregnancy_alert_es is not None

    # 3. Isolated SQLite Knowledge Cube offline-first reads + 0%-PHI anonymous unresolved term sanitizer
    cube_db = tmp_path / "test_cube.db"
    db_mod.init_db(cube_db)
    db_mod.cube_upsert_cima(
        "omeprazole",
        {
            "prospecto_url": "https://cima.aemps.es/test-p",
            "ficha_tecnica_url": "https://cima.aemps.es/test-ft",
            "has_supply_shortage": True,
            "driving_warning": False,
        },
        db_path=cube_db,
    )
    db_mod.record_unresolved_term_anonymous("Neurobion", db_path=cube_db)
    db_mod.record_unresolved_term_anonymous("Neurobion", db_path=cube_db)
    # PII-like strings (emails, phone numbers, long sentences) MUST be rejected/sanitized safely!
    db_mod.record_unresolved_term_anonymous("juan.perez@mail.com 12345678 me duele la cabeza hace tres dias", db_path=cube_db)
    top_terms = db_mod.get_top_unresolved_terms(limit=10, db_path=cube_db)
    assert len(top_terms) == 1
    assert top_terms[0]["term"] == "neurobion" and top_terms[0]["hits"] == 2
    cima_hit = db_mod.cube_get_cima("omeprazole", db_path=cube_db)
    assert cima_hit is not None and cima_hit["has_supply_shortage"] is True


@pytest.mark.asyncio
async def test_v090_passive_adr_free_text_anti_nocebo_and_negations():
    from app.engine.analyzer import run_passive_adr_check
    from app.schemas import PassiveAdrCheckRequest

    # 1. Enalapril dry cough + negation ("no tengo dolor de pecho ni falta de aire") -> MUST NOT trigger urgent_er!
    r1 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Enalapril"],
            symptom_text="Llevo 2 semanas con tos seca, pero no tengo dolor de pecho ni falta de aire",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        )
    )
    assert r1.triage_level == "consult_24_48h"
    assert any(c.inn_en == "enalapril" for c in r1.plausible_causes)
    assert not any("pecho" in s.lower() or "respirar" in s.lower() for s in r1.detected_symptoms_es)

    # 2. Statin + Clarithromycin muscle pain + dark urine -> urgent_er + interaction_driven cause!
    r2 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Atorvastatina", "Claritromicina"],
            symptom_text="Me duelen mucho las piernas y noté la orina oscura",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        )
    )
    assert r2.triage_level == "urgent_er"
    assert any(c.inn_en == "atorvastatin" for c in r2.plausible_causes)
    assert any(c.likelihood == "interaction_driven" for c in r2.plausible_causes)

    # 3. Phenazopyridine harmless orange urine -> expected_monitor + is_expected_harmless
    r3 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Fenazopiridina", "Fosfomicina"],
            symptom_text="Hice orina naranja intenso",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="18-39", country_iso2="CO"),
        )
    )
    assert r3.triage_level == "expected_monitor"
    assert any(c.inn_en == "phenazopyridine" and c.is_expected_harmless for c in r3.plausible_causes)

    # 4. Bismuth benign dark stools vs NSAID+Warfarin GI bleed melena!
    r4_benign = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Pylera"],
            symptom_text="Noté heces negras desde ayer",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        )
    )
    assert r4_benign.triage_level == "expected_monitor"
    assert any(c.is_expected_harmless for c in r4_benign.plausible_causes)

    r4_bleed = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Ibuprofeno", "Warfarina"],
            symptom_text="Hice caca negra y tengo mareo",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        )
    )
    assert r4_bleed.triage_level == "urgent_er"

    # 5. Colchicine diarrhea -> urgent_er; Allopurinol rash -> urgent_er
    r5 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Colchicina", "Alopurinol"],
            symptom_text="Tengo mucha diarrea acuosa desde anoche",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="AR"),
        )
    )
    assert r5.triage_level == "urgent_er"

    r6 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Alopurinol"],
            symptom_text="Me salieron ronchas y picazón en el cuerpo",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="AR"),
        )
    )
    assert r6.triage_level == "urgent_er"

    # 6. Amlodipine ankle edema + Geriatric ACB dizziness/dry mouth + Paxlovid metallic taste
    r7 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Amlodipino"],
            symptom_text="Tengo los tobillos hinchados hace varios días",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="65-79", country_iso2="PE"),
        )
    )
    assert r7.triage_level == "consult_24_48h"
    assert any(c.inn_en == "amlodipine" for c in r7.plausible_causes)

    r8 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Oxibutinina", "Clorfenamina"],
            symptom_text="Me mareo al pararme, tengo mucho sueño y boca seca",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="80+", country_iso2="PE"),
        )
    )
    assert any("anticolinérgica" in c.source_label_es.lower() for c in r8.plausible_causes)

    r9 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Paxlovid"],
            symptom_text="Siento un sabor metálico muy amargo en la boca",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        )
    )
    assert r9.triage_level == "expected_monitor"
    assert any(c.is_expected_harmless for c in r9.plausible_causes)

    # 7. Unrelated symptom -> honest unmatched_general, zero false alarm!
    r10 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Losartán"],
            symptom_text="Me duele la uña del dedo gordo al ponerme zapatos",
            timing="unclear",
            profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        )
    )
    assert r10.triage_level == "unmatched_general"
    assert r10.plausible_causes == []

    # 8. Integrated AnalyzeRequest with passive_symptom_text populates passive_adr_assessment
    res_int = await run_analysis(
        AnalyzeRequest(
            medications=["Enalapril", "Metformina"],
            care_context=CareContextInput(
                passive_symptom_text="Llevo días con tos seca",
                passive_symptom_timing="new_after_med",
            ),
            profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    assert res_int.passive_adr_assessment is not None
    assert any(c.inn_en == "enalapril" for c in res_int.passive_adr_assessment.plausible_causes)
    # Must NOT falsely blame unrelated moderate DDI (Enalapril + Metformina) for ACEi dry cough
    assert not any("metformina" in c.source_label_es.lower() for c in res_int.passive_adr_assessment.plausible_causes)


@pytest.mark.asyncio
async def test_v095_clinical_tracer_safety_regressions():
    from app.schemas import KnownGenotypeInput

    # 1. Known fatal PGx genotype (HLA-B*58:01 POS + Allopurinol) -> guardian + hold_and_confirm + hold_confirm slot!
    res_hla = await run_analysis(
        AnalyzeRequest(
            medications=["Alopurinol"],
            medication_entries=[MedicationCaseItem(name="Alopurinol", status="new_rx", prescription_source="prescribed_md")],
            profile=PatientProfileInput(
                age_band="40-64",
                sex="male",
                country_iso2="PE",
                known_genotypes=[KnownGenotypeInput(gene="HLA-B*58:01", phenotype="POS")],
            ),
            use_live_apis=False,
        )
    )
    assert res_hla.overall_vigilance_level == "priority"
    assert res_hla.friendly_guide is not None
    assert res_hla.friendly_guide.companion_mood == "guardian"
    assert res_hla.friendly_guide.combination_status == "priority_pause_and_ask"
    assert res_hla.before_first_dose is not None
    assert res_hla.before_first_dose.verdict == "hold_and_confirm"
    hold_slot = next((s for s in res_hla.daily_schedule.slots if s.slot_id == "hold_confirm"), None)
    assert hold_slot is not None and any(it.drug_inn_en == "allopurinol" for it in hold_slot.items)

    # 2. Adverbial dark urine ("orina muy oscura como té") + Atorvastatin/Clarithromycin -> urgent_er!
    res_rhab = await run_analysis(
        AnalyzeRequest(
            medications=["Atorvastatina", "Claritromicina"],
            care_context=CareContextInput(
                passive_symptom_text="Tengo dolor muscular muy fuerte en las piernas y hoy hice orina muy oscura como té",
                passive_symptom_timing="new_after_med",
            ),
            profile=PatientProfileInput(age_band="65-79", sex="male", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert res_rhab.passive_adr_assessment is not None
    assert res_rhab.passive_adr_assessment.triage_level == "urgent_er"

    # 3. Salbutamol chronic overuse shows GINA note (NEVER NSAID stomach/kidney text!) & PRN stays calm
    res_saba_over = await run_analysis(
        AnalyzeRequest(
            medications=["Budesonida", "Salbutamol"],
            medication_entries=[
                MedicationCaseItem(name="Budesonida", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Salbutamol", status="chronic", treatment_stage="chronic_months"),
            ],
            profile=PatientProfileInput(age_band="18-39", sex="female", country_iso2="AR"),
            use_live_apis=False,
        )
    )
    saba_dur = next(d for d in res_saba_over.friendly_guide.duration_assessments if d.drug_inn_en == "salbutamol")
    assert saba_dur.status == "review_duration"
    assert "estómago" not in saba_dur.friendly_note_es.lower()
    assert "preventivo" in saba_dur.friendly_note_es.lower()

    res_saba_prn = await run_analysis(
        AnalyzeRequest(
            medications=["Budesonida", "Salbutamol"],
            medication_entries=[
                MedicationCaseItem(name="Budesonida", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Salbutamol", status="new_rx", treatment_stage="prn_otc"),
            ],
            profile=PatientProfileInput(age_band="18-39", sex="female", country_iso2="AR"),
            use_live_apis=False,
        )
    )
    assert res_saba_prn.overall_vigilance_level == "standard"
    assert res_saba_prn.friendly_guide.companion_mood == "calm"

    # 4. Chronic Clopidogrel (never_stop_abruptly) + CYP2C19 IM + new Omeprazole -> MUST keep Clopidogrel out of hold_confirm!
    res_clop = await run_analysis(
        AnalyzeRequest(
            medications=["Clopidogrel", "Omeprazol"],
            medication_entries=[
                MedicationCaseItem(name="Clopidogrel", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Omeprazol", status="new_rx", treatment_stage="to_start"),
            ],
            profile=PatientProfileInput(
                age_band="65-79",
                sex="male",
                country_iso2="ES",
                known_genotypes=[KnownGenotypeInput(gene="CYP2C19", phenotype="IM")],
            ),
            use_live_apis=False,
        )
    )
    assert res_clop.friendly_guide.companion_mood == "guardian"
    assert "no suspender" in res_clop.friendly_guide.combination_headline_es.lower()
    hold_clop = next((s for s in res_clop.daily_schedule.slots if s.slot_id == "hold_confirm"), None)
    hold_inns = {it.drug_inn_en for it in hold_clop.items} if hold_clop else set()
    assert "clopidogrel" not in hold_inns
    breakfast_slot = next((s for s in res_clop.daily_schedule.slots if s.slot_id == "with_breakfast"), None)
    assert breakfast_slot is not None and any(it.drug_inn_en == "clopidogrel" for it in breakfast_slot.items)


@pytest.mark.asyncio
async def test_v100_physician_calibration_and_anonymous_suggest():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.schemas import KnownGenotypeInput

    # CAL-01: Losartan + Amlodipine + Atorvastatin (0 DDIs, no known genotype):
    # - Europe (ES) -> overall_vigilance_level == "moderate" (SLCO1B1 European prevalence), Pascal calm
    # - LATAM (CL) -> overall_vigilance_level == "standard", Pascal calm
    meds_cv = [
        MedicationCaseItem(name="Losartán", status="chronic", treatment_stage="chronic_months"),
        MedicationCaseItem(name="Amlodipino", status="chronic", treatment_stage="chronic_months"),
        MedicationCaseItem(name="Atorvastatina", status="chronic", treatment_stage="chronic_months"),
    ]
    res_es = await run_analysis(
        AnalyzeRequest(
            medications=["Losartán", "Amlodipino", "Atorvastatina"],
            medication_entries=meds_cv,
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert res_es.overall_vigilance_level == "moderate"
    assert res_es.friendly_guide is not None and res_es.friendly_guide.companion_mood == "calm"

    res_cl = await run_analysis(
        AnalyzeRequest(
            medications=["Losartán", "Amlodipino", "Atorvastatina"],
            medication_entries=meds_cv,
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    assert res_cl.overall_vigilance_level == "standard"
    assert res_cl.friendly_guide is not None and res_cl.friendly_guide.companion_mood == "calm"

    # CAL-02: Allopurinol HLA-B*58:01 pre-Rx fatal gate:
    # - Chronic tolerated (no known genotype) -> NOT priority (pgx_population_context)
    # - De novo initiation (to_start) -> priority (avoid_modify)
    # - Known HLA-B*58:01 POS (even if chronic) -> priority + guardian
    res_allo_chr = await run_analysis(
        AnalyzeRequest(
            medications=["Alopurinol"],
            medication_entries=[MedicationCaseItem(name="Alopurinol", status="chronic", treatment_stage="chronic_months")],
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="AR"),
            use_live_apis=False,
        )
    )
    assert res_allo_chr.overall_vigilance_level != "priority"
    assert res_allo_chr.drugs[0].pgx_findings[0].actionability_tier == "pgx_population_context"

    res_allo_new = await run_analysis(
        AnalyzeRequest(
            medications=["Alopurinol"],
            medication_entries=[MedicationCaseItem(name="Alopurinol", status="new_rx", treatment_stage="to_start")],
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="AR"),
            use_live_apis=False,
        )
    )
    assert res_allo_new.overall_vigilance_level == "priority"
    assert res_allo_new.drugs[0].pgx_findings[0].actionability_tier == "avoid_modify"

    res_allo_pos = await run_analysis(
        AnalyzeRequest(
            medications=["Alopurinol"],
            medication_entries=[MedicationCaseItem(name="Alopurinol", status="chronic", treatment_stage="chronic_months")],
            profile=PatientProfileInput(
                age_band="40-64",
                sex="male",
                country_iso2="AR",
                known_genotypes=[KnownGenotypeInput(gene="HLA-B*58:01", phenotype="POS")],
            ),
            use_live_apis=False,
        )
    )
    assert res_allo_pos.overall_vigilance_level == "priority"
    assert res_allo_pos.friendly_guide is not None and res_allo_pos.friendly_guide.companion_mood == "guardian"

    # 3. 0%-PHI anonymous missing-drug suggestion endpoint
    client = TestClient(app)
    resp = client.post("/api/v1/cube/suggest-term", json={"term": "Tamsulosina Duo"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "received"


@pytest.mark.asyncio
async def test_v101_preloaded_printable_schedule_days_times_food_interactions():
    req = AnalyzeRequest(
        medications=["Omeprazol", "Claritromicina", "Amoxicilina", "Atorvastatina 40 mg"],
        chronic_medications=["Atorvastatina 40 mg"],
        medication_entries=[
            MedicationCaseItem(name="Omeprazol", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Claritromicina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Amoxicilina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Atorvastatina 40 mg", status="chronic", treatment_stage="chronic_months"),
        ],
        profile=PatientProfileInput(age_band="65-79", sex="male", country_iso2="CL"),
        use_live_apis=False,
    )
    res = await run_analysis(req)
    sched = res.daily_schedule
    assert sched is not None
    all_items = [it for s in sched.slots for it in s.items]
    by_en = {it.drug_inn_en: it for it in all_items}

    # v1.0.6 safety invariant: while Atorvastatina 40 mg is active (not paused), new Claritromicina is SAFELY isolated
    # in hold_confirm (avoid_modify new_vs_chronic rhabdomyolysis risk!) with its interaction note preloaded.
    hold_slot = next((s for s in sched.slots if s.slot_id == "hold_confirm"), None)
    assert hold_slot is not None and any(it.drug_inn_en == "clarithromycin" for it in hold_slot.items)
    assert by_en["clarithromycin"].interaction_note_es is not None
    assert "atorvastatina" in by_en["clarithromycin"].interaction_note_es.lower()

    assert by_en["amoxicillin"].duration_days_default == 14
    assert "14 días" in by_en["amoxicillin"].duration_label_es
    assert by_en["omeprazole"].food_rule_code == "before_meal_30_60m"
    assert len(by_en["omeprazole"].suggested_times_es) == 2

    assert by_en["atorvastatin"].duration_days_default is None
    assert "continuo" in by_en["atorvastatin"].duration_label_es.lower()
    assert by_en["atorvastatin"].recommendation_es is not None

    # Once Atorvastatina is marked paused_md by physician, Claritromicina schedules cleanly for 14 days c/12h!
    req_paused = AnalyzeRequest(
        medications=["Omeprazol", "Claritromicina", "Amoxicilina", "Atorvastatina 40 mg"],
        chronic_medications=["Atorvastatina 40 mg"],
        medication_entries=[
            MedicationCaseItem(name="Omeprazol", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Claritromicina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Amoxicilina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            MedicationCaseItem(name="Atorvastatina 40 mg", status="chronic", treatment_stage="paused_md"),
        ],
        profile=PatientProfileInput(age_band="65-79", sex="male", country_iso2="CL"),
        use_live_apis=False,
    )
    res_paused = await run_analysis(req_paused)
    by_en_p = {it.drug_inn_en: it for s in res_paused.daily_schedule.slots for it in s.items}
    assert by_en_p["clarithromycin"].duration_days_default == 14
    assert "14 días" in by_en_p["clarithromycin"].duration_label_es
    assert len(by_en_p["clarithromycin"].suggested_times_es) == 2

    # Consolidated printable preloaded interactions & recommendations
    assert len(sched.preloaded_interactions_es) >= 1
    assert len(sched.preloaded_recommendations_es) >= 1


def test_v105_zero_catalog_collisions_ranking_lasa_and_dose_parsing():
    from app.data.ddi_curated import CURATED_DDIS
    from app.data.drugs_es import (
        COMBO_CATALOG,
        COUNTRY_SCOPED_BRANDS,
        DRUG_BY_INN_EN,
        DRUG_CATALOG,
        extract_dose_info,
        find_local_combo,
        find_local_drug,
        normalize_text,
        search_local_drugs,
        split_multi_drug_input,
    )

    assert len(DRUG_CATALOG) >= 275
    assert len(COMBO_CATALOG) >= 55

    # 1. Zero alias collisions across DRUG_CATALOG & COMBO_CATALOG + 100% referential integrity
    seen: dict[str, str] = {}
    for d in DRUG_CATALOG:
        keys = {normalize_text(d.inn_en), normalize_text(d.inn_es), *(normalize_text(a) for a in d.aliases)}
        for k in keys:
            if not k or k in COUNTRY_SCOPED_BRANDS:
                continue
            assert k not in seen or seen[k] == d.inn_en, f"Drug alias collision: {k} ({seen[k]} vs {d.inn_en})"
            seen[k] = d.inn_en

    combo_seen: dict[str, str] = {}
    for c in COMBO_CATALOG:
        for a in c.aliases:
            k = normalize_text(a)
            assert k not in seen, f"Drug-Combo alias collision: {k} ({seen[k]} vs {c.brand_display})"
            assert k not in combo_seen or combo_seen[k] == c.brand_display, f"Combo collision: {k}"
            combo_seen[k] = c.brand_display
        for ing in c.ingredients_en:
            assert ing in DRUG_BY_INN_EN, f"Missing ingredient {ing} in {c.brand_display}"

    for ddi in CURATED_DDIS:
        assert ddi.drug_a in DRUG_BY_INN_EN and ddi.drug_b in DRUG_BY_INN_EN

    # 2. P0-1 Search ranking: mono-drug ALWAYS #1 over FDC combos!
    for q, expected_inn in [
        ("paracetamol", "acetaminophen"),
        ("buscapina", "scopolamine butylbromide"),
        ("dolex", "acetaminophen"),
        ("panadol", "acetaminophen"),
        ("diovan", "valsartan"),
        ("avodart", "dutasteride"),
        ("fluticasona", "fluticasone"),
        ("dormidina", "doxylamine"),
        ("metimazol", "methimazole"),
        ("daflon", "diosmin"),
    ]:
        hits = search_local_drugs(q)
        assert hits, f"No search results for {q}"
        top_obj = hits[0][0]
        assert hasattr(top_obj, "inn_en") and top_obj.inn_en == expected_inn, f"Ranking failed for {q}: got {top_obj}"

    # 3. P0-2 Zero LASA silent Levenshtein mis-mappings
    for absent in ("oxazepam", "ampicilina", "felodipino", "fluvastatina", "tobramicina"):
        hit, _ = find_local_drug(absent)
        assert hit is None, f"LASA silent mis-map for {absent} -> {hit}"

    # 4. Safe dose / slash-dose / mcg / generic lab parsing (never strips Plus/Duo/Forte!)
    _, eut_mg, eut_raw = extract_dose_info("Eutirox 75")
    assert eut_mg == 0.075 and eut_raw == "75 mcg"

    aug_clean, _, aug_raw = extract_dose_info("Augmentine 500/125")
    assert aug_raw == "500/125"
    assert split_multi_drug_input("Augmentine 500/125") == ["Augmentine 500/125"]
    aug_combo = find_local_combo("Augmentine 500/125")
    assert aug_combo is not None and set(aug_combo.ingredients_en) == {"amoxicillin", "clavulanic acid"}

    assert find_local_drug("Omeprazol Cinfa 20 mg")[0].inn_en == "omeprazole"
    assert find_local_drug("Losartán Genfar 50 mg")[0].inn_en == "losartan"
    assert find_local_drug("T4 Montpellier")[0].inn_en == "levothyroxine"
    assert find_local_drug("Dalsy")[0].inn_en == "ibuprofen"
    assert find_local_drug("Apiretal")[0].inn_en == "acetaminophen"
    assert find_local_drug("Dbi")[0].inn_en == "metformin"

    # Country-scoped homonyms (Atemperator MX vs CL, Plidan PE vs AR, Tavor ES vs CL)
    assert find_local_drug("Atemperator", "MX")[0].inn_en == "valproic acid"
    assert find_local_drug("Atemperator", "CL")[0].inn_en == "bromazepam"
    assert find_local_drug("Plidan", "PE")[0].inn_en == "pargeverine"
    assert find_local_drug("Plidan", "AR")[0].inn_en == "diazepam"

    # Combo fidelity fixes
    assert set(find_local_combo("Couldina").ingredients_en) == {"aspirin", "chlorpheniramine", "phenylephrine"}
    assert set(find_local_combo("Dolo-Neurobion").ingredients_en) == {"diclofenac", "vitamin b12"}
    assert set(find_local_combo("Symbicort").ingredients_en) == {"budesonide", "formoterol"}
    assert set(find_local_combo("Seretide").ingredients_en) == {"fluticasone", "salmeterol"}
    assert find_local_drug("Cerazette")[0].inn_en == "progestin only pill"


@pytest.mark.asyncio
async def test_v105_expanded_clinical_rules_country_isolation_and_pilot_feedback(tmp_path):
    from app.db import _connect, init_db, lookup_ddinter_pair

    # 1. DDInter synonym bridge: aspirin -> acetylsalicylic acid & glibenclamide -> glyburide
    iso_db = tmp_path / "ddinter_syn.db"
    init_db(iso_db)
    with _connect(iso_db) as conn:
        conn.execute(
            "INSERT INTO ddinter_pairs VALUES (?, ?, ?, ?, ?)",
            ("acetylsalicylic acid", "warfarin", "major", "DDInter20", "DDInter1951"),
        )
        conn.execute(
            "INSERT INTO ddinter_pairs VALUES (?, ?, ?, ?, ?)",
            ("fluconazole", "glyburide", "major", "DDInter743", "DDInter831"),
        )
        conn.commit()
    hit_asa = lookup_ddinter_pair("aspirin", "warfarin", db_path=iso_db)
    assert hit_asa is not None and hit_asa["severity"].lower() == "major"
    hit_glib = lookup_ddinter_pair("glibenclamide", "fluconazole", db_path=iso_db)
    assert hit_glib is not None and hit_glib["severity"].lower() == "major"

    # 2. New high-impact DDI: Clopidogrel + Repaglinida (CYP2C8 major hypoglycemia)
    res_rep = await run_analysis(
        AnalyzeRequest(
            medications=["Clopidogrel", "Repaglinida"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert any({"clopidogrel", "repaglinide"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major" for i in res_rep.interactions)

    # 3. CIMA supply shortage NEVER leaks to LATAM countries (e.g. CO/MX) + honest global FAERS label
    res_co = await run_analysis(
        AnalyzeRequest(
            medications=["Omeprazol", "Atorvastatina"],
            profile=PatientProfileInput(age_band="40-64", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    for card in res_co.drugs:
        assert card.pharmacovigilance is not None
        assert card.pharmacovigilance.cima_supply_shortage is False
        assert "chile" not in (card.pharmacovigilance.scope_label_es or "").lower()
        assert card.pharmacovigilance.official_portal_url is not None

    # 4. 0%-PHI structured pilot feedback endpoint & health readiness
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    r_fb = client.post(
        "/api/v1/pilot/feedback",
        json={"role": "clinician", "country_iso2": "ES", "helpfulness": 5, "category": "very_clear"},
    )
    assert r_fb.status_code == 200
    assert r_fb.json()["status"] == "received"

    from app.config import settings

    r_ready = client.get("/api/v1/health/ready")
    assert r_ready.status_code == 200
    body_ready = r_ready.json()
    assert body_ready["version"] == settings.app_version
    assert body_ready["commercial_clean_cube"] is True
    assert body_ready["ddinter_enabled"] is False
    assert body_ready["cima_barcode_lookup_enabled"] is True


@pytest.mark.asyncio
async def test_v106_passive_adr_vital_emergencies_obstetrics_and_caregiver_3rd_person():
    from app.engine.analyzer import run_passive_adr_check
    from app.schemas import PassiveAdrCheckRequest

    # 1. Agranulocytosis on Methimazole -> urgent_er + Methimazole REMOVED from do_not_stop!
    r_agran = await run_analysis(
        AnalyzeRequest(
            medications=["Tirodril", "Warfarina", "Propranolol"],
            chronic_medications=["Tirodril", "Warfarina", "Propranolol"],
            care_context=CareContextInput(
                passive_symptom_text="Tengo fiebre de 39 y dolor de garganta con placas",
                passive_symptom_timing="new_after_med",
            ),
            profile=PatientProfileInput(age_band="40-64", sex="female", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    assert r_agran.passive_adr_assessment is not None
    assert r_agran.passive_adr_assessment.triage_level == "urgent_er"
    assert not any("metimazol" in d.lower() for d in r_agran.passive_adr_assessment.do_not_stop_drugs_es)
    assert r_agran.friendly_guide is not None and r_agran.friendly_guide.companion_mood == "guardian"
    meth_dur = next(d for d in r_agran.friendly_guide.duration_assessments if d.drug_inn_en == "methimazole")
    assert "12 a 18 meses" in meth_dur.expected_window_es.lower()

    # 2. Obstetric preeclampsia alarm -> urgent_er (never benign headache!) + Lisinopril out of green & Cariban clean (no doxepin!)
    r_preg = await run_analysis(
        AnalyzeRequest(
            medications=["Lisinopril", "Metildopa", "Enoxaparina", "Cariban", "Ibuprofeno"],
            chronic_medications=["Lisinopril", "Metildopa", "Enoxaparina"],
            medication_entries=[
                MedicationCaseItem(name="Lisinopril", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Metildopa", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Enoxaparina", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Cariban", status="new_rx", treatment_stage="to_start"),
                MedicationCaseItem(name="Ibuprofeno", status="otc_supplement", treatment_stage="prn_otc", prescription_source="self_or_other"),
            ],
            care_context=CareContextInput(
                passive_symptom_text="Tengo dolor de cabeza fuerte, veo lucecitas y se me hinchó la cara y las manos",
                passive_symptom_timing="new_after_med",
            ),
            profile=PatientProfileInput(age_band="18-39", sex="female", pregnant=True, country_iso2="CO"),
            use_live_apis=False,
        )
    )
    assert r_preg.passive_adr_assessment is not None
    assert r_preg.passive_adr_assessment.triage_level == "urgent_er"
    assert any("preeclampsia" in s.lower() for s in r_preg.passive_adr_assessment.detected_symptoms_es)
    hold_preg = {it.drug_inn_en for s in r_preg.daily_schedule.slots if s.slot_id == "hold_confirm" for it in s.items}
    assert "lisinopril" in hold_preg
    assert not any("lisinopril" in d.lower() for d in r_preg.friendly_guide.non_prescription_guidance.keep_chronic_drugs_es)
    dox_card = next(d for d in r_preg.drugs if d.drug.inn_en == "doxylamine")
    assert len(dox_card.pgx_findings) == 0

    # 3. Caregiver 3rd-person: pulso en 44 + confundido + no logra orinar -> urgent_er & NO "conducir maquinaria"
    r_cg = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Amiodarona", "Flecainida", "Dormidina", "Tramadol"],
            symptom_text="Mi padre está muy confundido, tiene el pulso en 44 y no logra orinar",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="80+", is_frail_older_adult=True, country_iso2="ES"),
        )
    )
    assert r_cg.triage_level == "urgent_er"
    assert not any("conducir" in s.lower() for s in r_cg.next_steps_es)

    # 4. Clozapine ileus + fever -> urgent_er; Timolol bronchospasm -> urgent_er; Tacrolimus diarrhea+tremor -> urgent_er
    r_clz = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Clozapina", "Fluvoxamina"],
            symptom_text="Tiene fiebre de 38.5 y lleva 5 días sin ir al baño",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        )
    )
    assert r_clz.triage_level == "urgent_er"

    r_tim = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Xalacom", "Verapamilo", "Seretide"],
            symptom_text="Me silba el pecho y noto el pulso en 46",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
        )
    )
    assert r_tim.triage_level == "urgent_er"
    assert any(c.inn_en == "timolol" for c in r_tim.plausible_causes)

    r_tac = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Tacrolimus", "Micofenolato"],
            symptom_text="Tengo diarrea fuerte y me tiemblan las manos",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="MX"),
        )
    )
    assert r_tac.triage_level == "urgent_er"
    assert any("tacrolimus" in s.lower() for s in r_tac.detected_symptoms_es)

    # 5. Mild palpitations + heartburn on Enalapril/Omeprazol/Enantyum/Frenadol -> triage synced consult_24_48h, NEVER blame Omeprazole!
    r_p1 = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Enalapril", "Omeprazol", "Enantyum", "Frenadol Descongestivo"],
            symptom_text="Tengo un poco de acidez y siento el corazón un poco acelerado",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
        )
    )
    assert r_p1.triage_level == "consult_24_48h"
    assert not any(c.inn_en == "omeprazole" for c in r_p1.plausible_causes)


@pytest.mark.asyncio
async def test_v106_fdc_atomicity_hold_confirm_ddinter_suppression_and_curated_ddis():
    # 1. Atomic FDC hold (Dioxaflex Plus -> both diclofenac & pridinol held!) + atomic active FDCs (Xalacom bedtime, Natecal D same slot, Glucovance same slot)
    r_diox = await run_analysis(
        AnalyzeRequest(
            medications=["Losartán", "Hidroclorotiazida", "Dioxaflex Plus"],
            chronic_medications=["Losartán", "Hidroclorotiazida"],
            medication_entries=[
                MedicationCaseItem(name="Losartán", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Hidroclorotiazida", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Dioxaflex Plus", status="otc_supplement", treatment_stage="prn_otc", prescription_source="pharmacy_suggested"),
            ],
            profile=PatientProfileInput(age_band="65-79", renal_status="moderate_ckd", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    hold_diox = {it.drug_inn_en for s in r_diox.daily_schedule.slots if s.slot_id == "hold_confirm" for it in s.items}
    assert {"diclofenac", "pridinol"}.issubset(hold_diox)
    assert "erc moderada" in r_diox.clinical_brief_30s.ehr_copy_text_es.lower()

    r_combos = await run_analysis(
        AnalyzeRequest(
            medications=["Xalacom", "Natecal D", "Glucovance", "Eutirox 75", "Sulfato ferroso", "Sucralfato"],
            chronic_medications=["Xalacom", "Natecal D", "Glucovance", "Eutirox 75", "Sulfato ferroso"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    xala_slots = {s.slot_id for s in r_combos.daily_schedule.slots for it in s.items if it.drug_inn_en in ("latanoprost", "timolol")}
    nate_slots = {s.slot_id for s in r_combos.daily_schedule.slots for it in s.items if it.drug_inn_en in ("calcium carbonate", "vitamin d")}
    gluco_slots = {s.slot_id for s in r_combos.daily_schedule.slots for it in s.items if it.drug_inn_en in ("glibenclamide", "metformin")}
    suc_slot = next(s.slot_id for s in r_combos.daily_schedule.slots for it in s.items if it.drug_inn_en == "sucralfate")
    iron_slot = next(s.slot_id for s in r_combos.daily_schedule.slots for it in s.items if it.drug_inn_en == "ferrous sulfate")
    assert xala_slots == {"bedtime"}
    assert len(nate_slots) == 1
    assert len(gluco_slots) == 1
    assert suc_slot != iron_slot  # Sucralfate separated from ferrous sulfate!
    assert not any({"glibenclamide", "metformin"} == {i.drug_a_en, i.drug_b_en} for i in r_combos.interactions)
    assert not any("hígado" in l.lower() and "sucralfato" in l.lower() for l in r_combos.daily_schedule.cannot_fix_by_spacing_es)

    # 2. MTX + Folic Acid protective synergy + Bactrim held in hold_confirm + no harmful MTX+Folate DDInter noise
    r_mtx = await run_analysis(
        AnalyzeRequest(
            medications=["Metotrexato", "Ácido fólico", "Bactrim"],
            chronic_medications=["Metotrexato", "Ácido fólico"],
            medication_entries=[
                MedicationCaseItem(name="Metotrexato", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Ácido fólico", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Bactrim", status="new_rx", treatment_stage="to_start"),
            ],
            profile=PatientProfileInput(age_band="40-64", country_iso2="AR"),
            use_live_apis=False,
        )
    )
    hold_mtx = {it.drug_inn_en for s in r_mtx.daily_schedule.slots if s.slot_id == "hold_confirm" for it in s.items}
    assert {"sulfamethoxazole", "trimethoprim"}.issubset(hold_mtx)
    assert any(s.synergy_id == "synergy_mtx_folate" for s in r_mtx.regimen_coherence.synergy_explanations)
    assert not any({"methotrexate", "folic acid"} == {i.drug_a_en, i.drug_b_en} for i in r_mtx.interactions)

    # 3. Critical new curated DDIs: Capecitabine+Warfarin T1, MMF+Omeprazole, Cipro+Glibenclamide, Dolex Forte caffeine+Cipro, Clarityne D+XL-3 double decongestant, Cerazette+Carbamazepine
    r_ddis = await run_analysis(
        AnalyzeRequest(
            medications=["Capecitabina", "Warfarina", "Micofenolato", "Omeprazol", "Ciprofloxacino", "Glibenclamida", "Dolex Forte", "Clarityne D", "XL-3", "Cerazette", "Carbamazepina"],
            profile=PatientProfileInput(age_band="40-64", sex="female", country_iso2="MX"),
            use_live_apis=False,
        )
    )
    pairs_t1 = {frozenset({i.drug_a_en, i.drug_b_en}) for i in r_ddis.interactions if i.actionability_tier == "avoid_modify"}
    assert frozenset({"capecitabine", "warfarin"}) in pairs_t1
    assert frozenset({"mycophenolate", "omeprazole"}) in pairs_t1
    assert frozenset({"ciprofloxacin", "glibenclamide"}) in pairs_t1
    assert frozenset({"pseudoephedrine", "phenylephrine"}) in pairs_t1
    assert frozenset({"carbamazepine", "progestin only pill"}) in pairs_t1
    assert any({"ciprofloxacin", "caffeine"} == {i.drug_a_en, i.drug_b_en} for i in r_ddis.interactions)

    # 4. DDInter false-positive suppression: Clopidogrel + Rabeprazol clean; Atorvastatina + Omeprazol clean
    r_clean = await run_analysis(
        AnalyzeRequest(
            medications=["Clopidogrel", "Rabeprazol", "Atorvastatina", "Omeprazol"],
            chronic_medications=["Clopidogrel", "Atorvastatina"],
            profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert not any({"clopidogrel", "rabeprazole"} == {i.drug_a_en, i.drug_b_en} for i in r_clean.interactions)
    assert not any({"atorvastatin", "omeprazole"} == {i.drug_a_en, i.drug_b_en} for i in r_clean.interactions)


@pytest.mark.asyncio
async def test_v106_ehr_sbar_sync_pediatrics_hpylori_prm_and_pgx_multigene_fixes():
    from app.schemas import KnownGenotypeInput

    # 1. Pediatric 7yo 24kg with Penicillin allergy + Optamox Duo + Aspirina + Betametasona:
    #    - Allergy + Reye + 24 kg synced into EHR & SBAR
    #    - Betametasona + Aspirina NEVER says "no suspender el antiagregante"
    #    - Zero adult FAERS & zero adult ACB
    r_ped = await run_analysis(
        AnalyzeRequest(
            medications=["Optamox Duo", "Betametasona", "Aspirina"],
            profile=PatientProfileInput(
                age_band="0-17",
                pediatric_sub_band="6-11",
                weight_kg=24.0,
                allergies=["penicillin_betalactam"],
                country_iso2="AR",
            ),
            use_live_apis=False,
        )
    )
    ehr = r_ped.clinical_brief_30s.ehr_copy_text_es.lower()
    sbar = r_ped.clinical_brief_30s.pharmacist_referral_sbar_es.lower()
    assert "alergias críticas" in ehr and "reye" in ehr and "24 kg" in ehr
    assert "alergia" in sbar and "reye" in sbar
    cort_asa = next(i for i in r_ped.interactions if {"betamethasone", "aspirin"} == {i.drug_a_en, i.drug_b_en})
    assert "antiagregante" not in cort_asa.management_es.lower()
    assert all(d.pharmacovigilance.total_reports_in_scope == 0 for d in r_ped.drugs)
    assert r_ped.anticholinergic_burden.total_acb_score == 0

    # 2. H. pylori Clopidogrel + Omeprazole -> Rabeprazol/Pantoprazol BID (NO Famotidina!) + PRM Efectividad restored!
    r_hp = await run_analysis(
        AnalyzeRequest(
            medications=["Clopidogrel", "Omeprazol", "Claritromicina", "Amoxicilina"],
            chronic_medications=["Clopidogrel"],
            medication_entries=[
                MedicationCaseItem(name="Clopidogrel", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Omeprazol", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
                MedicationCaseItem(name="Claritromicina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
                MedicationCaseItem(name="Amoxicilina", status="new_rx", treatment_stage="to_start", purpose_code="h_pylori"),
            ],
            profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    clop_omep = next(i for i in r_hp.interactions if {"clopidogrel", "omeprazole"} == {i.drug_a_en, i.drug_b_en})
    assert any("rabeprazol" in a.label_es.lower() for a in clop_omep.structured_alternatives)
    assert not any("famotidina" in a.label_es.lower() for a in clop_omep.structured_alternatives)
    assert any("clopidogrel" in b.lower() for b in r_hp.clinical_brief_30s.prm_effectiveness_bullets_es)

    # 3. PGx multi-gene cpic_raw filter (NUDT15 IM excludes NUDT15 Poor) + CYP3A5 RM expresser mapping + Severe CKD Lercanidipine/Famotidine alerts
    r_pgx = await run_analysis(
        AnalyzeRequest(
            medications=["Azatioprina", "Tacrolimus", "Lercanidipino", "Famotidina"],
            chronic_medications=["Azatioprina", "Tacrolimus", "Lercanidipino", "Famotidina"],
            profile=PatientProfileInput(
                age_band="40-64",
                renal_status="severe_ckd",
                country_iso2="MX",
                known_genotypes=[
                    KnownGenotypeInput(gene="NUDT15", phenotype="IM"),
                    KnownGenotypeInput(gene="CYP3A5", phenotype="RM"),
                ],
            ),
            use_live_apis=False,
        )
    )
    aza_nudt = next(p for d in r_pgx.drugs if d.drug.inn_en == "azathioprine" for p in d.pgx_findings if p.gene == "NUDT15")
    assert all("nudt15: poor" not in r.lower() for r in aza_nudt.cpic_recommendations_raw)
    tac_3a5 = next(p for d in r_pgx.drugs if d.drug.inn_en == "tacrolimus" for p in d.pgx_findings if p.gene == "CYP3A5")
    assert tac_3a5.using_known_genotype is True and tac_3a5.known_phenotype == "NM"
    lerc = next(d for d in r_pgx.drugs if d.drug.inn_en == "lercanidipine")
    fam = next(d for d in r_pgx.drugs if d.drug.inn_en == "famotidine")
    assert len(lerc.pharmacovigilance.organ_function_alerts_es) >= 1
    assert len(fam.pharmacovigilance.organ_function_alerts_es) >= 1


@pytest.mark.asyncio
async def test_v106_post_independent_audit_clinical_hardening():
    """Lock in all critical clinical & patient/caregiver findings from both independent v1.0.6 audits."""
    from app.engine.analyzer import run_passive_adr_check
    from app.schemas import KnownGenotypeInput, PassiveAdrCheckRequest

    # 1. Standalone run_passive_adr_check MUST preserve do_not_stop_drugs_es (Warfarin, Propranolol) while excluding Methimazole!
    r_sa = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Tirodril", "Warfarina", "Propranolol"],
            symptom_text="Tengo fiebre de 39 y dolor de garganta con placas",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        )
    )
    assert r_sa.triage_level == "urgent_er"
    assert "Warfarina" in r_sa.do_not_stop_drugs_es
    assert "Propranolol" in r_sa.do_not_stop_drugs_es
    assert not any("metimazol" in d.lower() for d in r_sa.do_not_stop_drugs_es)

    # 2. NF2 full analysis: urgent ADR -> BFD hold_and_confirm, caregiver urgent headline, Methimazole held out of active pillbox
    r_nf2 = await run_analysis(
        AnalyzeRequest(
            medications=["Tirodril", "Warfarina", "Propranolol", "Kitadol"],
            chronic_medications=["Tirodril", "Warfarina", "Propranolol"],
            care_context=CareContextInput(passive_symptom_text="Tengo fiebre de 39 y dolor de garganta con placas", passive_symptom_timing="new_after_med"),
            profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    assert r_nf2.before_first_dose.verdict == "hold_and_confirm"
    assert "urgente" in r_nf2.overall_headline_caregiver_es.lower()
    hold_nf2 = {it.drug_inn_en for s in r_nf2.daily_schedule.slots if s.slot_id == "hold_confirm" for it in s.items}
    assert "methimazole" in hold_nf2

    # 3. NF1: Timolol + Seretide + Verapamilo + Claritromicina + bronchospasm/HR 46:
    #    - Seretide MUST stay ACTIVE (NEVER paused over Timolol!)
    #    - Salmeterol MUST NOT be blamed for bradycardia HR 46; Verapamilo + Timolol present in causes
    r_nf1 = await run_analysis(
        AnalyzeRequest(
            medications=["Xalacom", "Verapamilo", "Seretide", "Claritromicina"],
            chronic_medications=["Xalacom", "Verapamilo", "Seretide"],
            medication_entries=[
                MedicationCaseItem(name="Xalacom", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Verapamilo", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Seretide", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Claritromicina", status="new_rx", treatment_stage="to_start"),
            ],
            care_context=CareContextInput(passive_symptom_text="Me silba el pecho y noto el pulso en 46", passive_symptom_timing="new_after_med"),
            profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    hold_nf1 = {it.drug_inn_en for s in r_nf1.daily_schedule.slots if s.slot_id == "hold_confirm" for it in s.items}
    assert "timolol" in hold_nf1
    assert "salmeterol" not in hold_nf1 and "fluticasone" not in hold_nf1
    nf1_inns = {c.inn_en for c in r_nf1.passive_adr_assessment.plausible_causes if c.inn_en}
    assert "timolol" in nf1_inns and "verapamil" in nf1_inns
    assert "salmeterol" not in nf1_inns

    # 4. I2-PF1: Paroxetine in pregnancy (without Lisinopril/NSAID) MUST NOT be labeled CONTRAINDICATED in BFD!
    r_pf1_clean = await run_analysis(
        AnalyzeRequest(
            medications=["Metildopa", "Enoxaparina", "Levotiroxina", "Paroxetina", "Cariban", "Ácido fólico"],
            chronic_medications=["Metildopa", "Enoxaparina", "Levotiroxina", "Paroxetina", "Cariban", "Ácido fólico"],
            profile=PatientProfileInput(age_band="18-39", sex="female", pregnant=True, country_iso2="CO"),
            use_live_apis=False,
        )
    )
    assert "contraindicado" not in r_pf1_clean.before_first_dose.headline_patient_es.lower()
    assert r_pf1_clean.overall_vigilance_level != "priority"

    # 5. I2-M3: Infant 0-2y with Qura Plus marked prescribed_md STILL held in hold_confirm + BFD hold_and_confirm!
    r_m3_inf = await run_analysis(
        AnalyzeRequest(
            medications=["Qura Plus"],
            medication_entries=[MedicationCaseItem(name="Qura Plus", status="new_rx", treatment_stage="to_start", prescription_source="prescribed_md")],
            profile=PatientProfileInput(age_band="0-17", pediatric_sub_band="0-2", weight_kg=10.5, country_iso2="AR"),
            use_live_apis=False,
        )
    )
    hold_inf = {it.drug_inn_en for s in r_m3_inf.daily_schedule.slots if s.slot_id == "hold_confirm" for it in s.items}
    assert {"acetaminophen", "phenylephrine", "chlorpheniramine"}.issubset(hold_inf)
    assert r_m3_inf.before_first_dose.verdict == "hold_and_confirm"

    # 6. MS1 (Isotretinoin PPP in woman 18-39 + Ashwagandha DILI) & MS2 (Alendronate+Teriparatide + clinical SBAR voice)
    r_ms1 = await run_analysis(
        AnalyzeRequest(
            medications=["Isotretinoína", "Ashwagandha"],
            profile=PatientProfileInput(age_band="18-39", sex="female", pregnant=False, country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert r_ms1.friendly_guide.pregnancy_banner_es and "ppp" in r_ms1.friendly_guide.pregnancy_banner_es.lower()
    assert "ppp" in r_ms1.clinical_brief_30s.ehr_copy_text_es.lower()
    assert any({"isotretinoin", "ashwagandha"} == {i.drug_a_en, i.drug_b_en} for i in r_ms1.interactions)

    r_ms2 = await run_analysis(
        AnalyzeRequest(
            medications=["Alendronato", "Teriparatida", "Omeprazol", "Sulfato ferroso", "Sucralfato"],
            chronic_medications=["Alendronato", "Omeprazol"],
            profile=PatientProfileInput(age_band="65-79", sex="female", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    assert any({"alendronate", "teriparatide"} == {i.drug_a_en, i.drug_b_en} and i.actionability_tier == "avoid_modify" for i in r_ms2.interactions)
    assert "llevo bastante tiempo" not in r_ms2.clinical_brief_30s.pharmacist_referral_sbar_es.lower()

    # 7. C1 SBAR must NEVER say "4–8 semanas" Fluvoxamina + HCE must list Tabaco & all urgent ADR clusters;
    #    I2-C2 HCE must NEVER truncate CYP2D6 UM; I2-C3 must resolve "MMF" and advise TDM C0 (not "alternativa") for Tacrolimus CYP3A5!
    r_c1 = await run_analysis(
        AnalyzeRequest(
            medications=["Clozapina", "Fluvoxamina", "Ciprofloxacino", "Lormetazepam"],
            chronic_medications=["Clozapina", "Lormetazepam"],
            care_context=CareContextInput(passive_symptom_text="Fiebre 38.5, 5 días sin ir al baño y somnolencia extrema", passive_symptom_timing="new_after_med"),
            profile=PatientProfileInput(age_band="40-64", exposures=["smoking"], country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert "4–8 semanas" not in r_c1.clinical_brief_30s.pharmacist_referral_sbar_es.lower()
    assert "urgente" in r_c1.clinical_brief_30s.pharmacist_referral_sbar_es.lower()
    assert "tabaco" in r_c1.clinical_brief_30s.ehr_copy_text_es.lower()
    assert "íleo" in r_c1.clinical_brief_30s.ehr_copy_text_es.lower()

    r_c2 = await run_analysis(
        AnalyzeRequest(
            medications=["Capecitabina", "Azatioprina", "Febuxostat", "Warfarina", "Tramadol", "Ondansetrón"],
            profile=PatientProfileInput(
                age_band="40-64",
                country_iso2="CL",
                known_genotypes=[
                    KnownGenotypeInput(gene="DPYD", phenotype="IM"),
                    KnownGenotypeInput(gene="NUDT15", phenotype="IM"),
                    KnownGenotypeInput(gene="CYP2D6", phenotype="UM"),
                ],
            ),
            use_live_apis=False,
        )
    )
    ehr_c2 = r_c2.clinical_brief_30s.ehr_copy_text_es.lower()
    assert "tramadol/cyp2d6 (um)" in ehr_c2 and "ondansetrón/cyp2d6 (um)" in ehr_c2
    assert "febuxostat" in r_c2.clinical_brief_30s.pharmacist_referral_sbar_es.lower()

    r_c3 = await run_analysis(
        AnalyzeRequest(
            medications=["Tacrolimus", "MMF", "Famotidina", "Pravastatina", "Lercanidipino"],
            chronic_medications=["Tacrolimus", "MMF", "Famotidina", "Pravastatina", "Lercanidipino"],
            profile=PatientProfileInput(
                age_band="40-64",
                renal_status="severe_ckd",
                country_iso2="MX",
                known_genotypes=[KnownGenotypeInput(gene="CYP3A5", phenotype="RM")],
            ),
            use_live_apis=False,
        )
    )
    assert r_c3.unresolved_inputs == []
    assert "alternativa para tacrolimus" not in r_c3.before_first_dose.headline_patient_es.lower()
    assert "c0" in r_c3.before_first_dose.headline_patient_es.lower()


@pytest.mark.asyncio
async def test_v110_cube_expansion_safety_fixes_and_universal_alternatives():
    from app.data.drugs_es import COMBO_CATALOG, DRUG_CATALOG, find_local_drug

    assert len(DRUG_CATALOG) >= 355
    assert len(COMBO_CATALOG) >= 90

    # 1. Critical safety & alias fixes verified
    d_vig, _ = find_local_drug("Vigisom", country_iso2="CL")
    assert d_vig is not None and d_vig.inn_en == "melatonin"
    d_bup_es, _ = find_local_drug("Buprex", country_iso2="ES")
    d_bup_ec, _ = find_local_drug("Buprex", country_iso2="EC")
    assert d_bup_es is not None and d_bup_es.inn_en == "buprenorphine"
    assert d_bup_ec is not None and d_bup_ec.inn_en == "ibuprofen"
    d_rex, _ = find_local_drug("Rexulti", country_iso2="CO")
    d_brex_typo, _ = find_local_drug("brexpriprazol", country_iso2="CO")
    assert d_rex is not None and d_rex.inn_en == "brexpiprazole"
    assert d_brex_typo is not None and d_brex_typo.inn_en == "brexpiprazole"
    d_fex, _ = find_local_drug("Fexuclue", country_iso2="CL")
    assert d_fex is not None and d_fex.inn_en == "fexuprazan"
    d_max, _ = find_local_drug("Maxalt", country_iso2="ES")
    assert d_max is not None and d_max.inn_en == "rizatriptan"
    d_vis, _ = find_local_drug("Visanne", country_iso2="CO")
    assert d_vis is not None and d_vis.inn_en == "dienogest"

    # 2. Live clinical tests for Rexulti + Fluoxetine (CYP2D6 PGx + DDI + alternative) and Fexuprazan + Itraconazole
    r_psy = await run_analysis(
        AnalyzeRequest(
            medications=["Rexulti", "Fluoxetina", "Fexuclue", "Itraconazol"],
            chronic_medications=["Rexulti", "Fluoxetina"],
            profile=PatientProfileInput(age_band="40-64", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    assert r_psy.unresolved_inputs == []
    brex_card = next(d for d in r_psy.drugs if d.drug.inn_en == "brexpiprazole")
    assert any(p.gene == "CYP2D6" for p in brex_card.pgx_findings)
    assert any({"brexpiprazole", "fluoxetine"} == {i.drug_a_en, i.drug_b_en} for i in r_psy.interactions)
    assert any({"fexuprazan", "itraconazole"} == {i.drug_a_en, i.drug_b_en} for i in r_psy.interactions)
    # 100% of major/moderate interactions MUST carry an alternative_discussion_es!
    for inter in r_psy.interactions:
        if inter.actionability_tier != "reference_only":
            assert inter.alternative_discussion_es and len(inter.alternative_discussion_es.strip()) > 20

    # 3. Fatal & high-risk specialist traps: Brivudine + Capecitabine, Daktarin + Sintrom, Maxalt + Propranolol, Dasatinib + Omeprazole, Dovato + Metformin
    r_fatal = await run_analysis(
        AnalyzeRequest(
            medications=["Nervinex", "Capecitabina", "Daktarin", "Sintrom", "Maxalt", "Propranolol"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    pairs = {frozenset({i.drug_a_en, i.drug_b_en}) for i in r_fatal.interactions if i.severity == "major"}
    assert frozenset({"brivudine", "capecitabine"}) in pairs
    assert frozenset({"miconazole", "acenocoumarol"}) in pairs
    assert frozenset({"rizatriptan", "propranolol"}) in pairs
    for inter in r_fatal.interactions:
        if inter.actionability_tier != "reference_only":
            assert inter.alternative_discussion_es

    r_onc = await run_analysis(
        AnalyzeRequest(
            medications=["Sprycel", "Omeprazol", "Dovato", "Metformina"],
            chronic_medications=["Sprycel", "Dovato", "Metformina"],
            profile=PatientProfileInput(age_band="40-64", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    onc_pairs = {frozenset({i.drug_a_en, i.drug_b_en}) for i in r_onc.interactions if i.severity == "major"}
    assert frozenset({"dasatinib", "omeprazole"}) in onc_pairs
    assert frozenset({"dolutegravir", "metformin"}) in onc_pairs

    # 4. Expanded family_comparisons (Clarithromycin + Simvastatin triggers BOTH statins AND antibiotics)
    r_fam = await run_analysis(
        AnalyzeRequest(
            medications=["Claritromicina", "Simvastatina", "Amiodarona"],
            chronic_medications=["Simvastatina", "Amiodarona"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    fam_ids = {f.family_id for f in r_fam.family_comparisons}
    assert "family_statins" in fam_ids
    assert "family_antibiotics" in fam_ids
    abx_fam = next(f for f in r_fam.family_comparisons if f.family_id == "family_antibiotics")
    azith = next(o for o in abx_fam.options if o.inn_en == "azithromycin")
    # Regimen-aware filter: Azithromycin MUST be flagged as clash when Amiodarone (QT) is active!
    assert azith.has_cyp_clash is True


@pytest.mark.asyncio
async def test_v110_lifespan_20_persona_p0_p1_hardening():
    """Comprehensive regression test locking all 9 P0 clinical safety fixes & structural invariants from the 20-persona lifespan audit."""
    from app.data import cyp_phenoconversion as cyp
    from app.data import drugs_es
    from app.data import transversal_meta as tm

    # 0. Structural data invariants across entire cube (prevents tuple/str regressions forever!)
    for k, v in cyp.PREGNANCY_ALERTS_ES.items():
        assert isinstance(v, str), f"PREGNANCY_ALERTS_ES[{k}] must be str"
    for k, v in cyp.LACTATION_ALERTS_ES.items():
        assert isinstance(v, str), f"LACTATION_ALERTS_ES[{k}] must be str"
    valid_exps = set(cyp.EXPOSURE_LABELS_ES.keys())
    for (ek, ik), rule in cyp.EXPOSURE_RULES.items():
        assert ek in valid_exps, f"Invalid exposure key order: {(ek, ik)}"
        assert isinstance(rule, tuple) and len(rule) == 5, f"EXPOSURE_RULES[{(ek, ik)}] must be 5-tuple"
    valid_slots = {"fasting_early", "before_breakfast", "with_breakfast", "midday", "with_dinner", "bedtime", "weekly_fixed", "single_dose", "prn_as_needed", "flexible"}
    for k, m in tm.TRANSVERSAL_META_BY_INN.items():
        assert m.schedule.preferred_slot in valid_slots, f"Invalid preferred_slot on {k}: {m.schedule.preferred_slot}"
    for e in drugs_es.DRUG_CATALOG:
        for fld in ("aliases", "red_flag_symptoms_es", "common_effects_es", "practical_tips_es"):
            val = getattr(e, fld)
            assert not isinstance(val, str), f"{e.inn_en}.{fld} is str instead of tuple!"
            assert not any(isinstance(x, str) and len(x) == 1 for x in val), f"{e.inn_en}.{fld} has 1-char items!"

    # 1. P0-1: Lactation & Pregnancy with v1.1.0 drugs (ZERO HTTP 500 crash + compatible notes + hold_confirm!)
    r_lact = await run_analysis(
        AnalyzeRequest(
            medications=["Sertralina", "Augmentine", "Tiocolchicósido"],
            profile=PatientProfileInput(age_band="18-39", sex="female", lactating=True, country_iso2="ES"),
            use_live_apis=False,
        )
    )
    sert_card = next(c for c in r_lact.drugs if c.drug.inn_en == "sertraline")
    tio_card = next(c for c in r_lact.drugs if c.drug.inn_en == "thiocolchicoside")
    assert sert_card.pharmacovigilance.lactation_alert_es and "compatible" in sert_card.pharmacovigilance.lactation_alert_es.lower()
    assert tio_card.pharmacovigilance.lactation_alert_es and "contraindicado" in tio_card.pharmacovigilance.lactation_alert_es.lower()
    hold_lact = {it.drug_inn_en for sl in r_lact.daily_schedule.slots if sl.slot_id == "hold_confirm" for it in sl.items}
    assert "thiocolchicoside" in hold_lact

    r_preg = await run_analysis(
        AnalyzeRequest(
            medications=["Labetalol", "Levotiroxina", "Tiocolchicósido"],
            profile=PatientProfileInput(age_band="18-39", sex="female", pregnant=True, country_iso2="CL"),
            use_live_apis=False,
        )
    )
    assert r_preg.before_first_dose.verdict == "hold_and_confirm"
    tio_p = next(c for c in r_preg.drugs if c.drug.inn_en == "thiocolchicoside")
    assert tio_p.pharmacovigilance.pregnancy_alert_es and "contraindicado" in tio_p.pharmacovigilance.pregnancy_alert_es.lower()

    # 2. P0-2 & P0-8 (Infant 0-2y): Diphenhydramine hold + fever/lethargy urgent_er + zero geriatric text
    r_inf = await run_analysis(
        AnalyzeRequest(
            medications=["Paracetamol", "Ibuprofeno", "Benadryl"],
            medication_entries=[
                MedicationCaseItem(name="Paracetamol", status="new_rx", prescription_source="prescribed_md"),
                MedicationCaseItem(name="Ibuprofeno", status="new_rx", prescription_source="prescribed_md"),
                MedicationCaseItem(name="Benadryl", status="otc_supplement", prescription_source="self_or_other"),
            ],
            care_context=CareContextInput(
                passive_symptom_text="Tiene fiebre y está muy dormido desde que le di el jarabe",
                passive_symptom_timing="new_after_med",
            ),
            profile=PatientProfileInput(age_band="0-17", pediatric_sub_band="0-2", weight_kg=8.0, country_iso2="MX"),
            use_live_apis=False,
        )
    )
    assert r_inf.passive_adr_assessment is not None
    assert r_inf.passive_adr_assessment.triage_level == "urgent_er"
    assert not any("incorporarse" in s.lower() or "caídas en casa" in s.lower() for s in r_inf.passive_adr_assessment.next_steps_es)
    hold_inf = {it.drug_inn_en for sl in r_inf.daily_schedule.slots if sl.slot_id == "hold_confirm" for it in sl.items}
    assert "diphenhydramine" in hold_inf
    assert "adulto mayor" not in r_inf.friendly_guide.combination_headline_es.lower()

    # 3. P0-3 (Penicillin allergy enum penicillin_betalactam) + Prescribed Prednisone NOT held by OTC Aspirin
    r_ped_al = await run_analysis(
        AnalyzeRequest(
            medications=["Claritromicina", "Prednisona", "Salbutamol", "Aspirina"],
            medication_entries=[
                MedicationCaseItem(name="Claritromicina", status="new_rx", prescription_source="prescribed_md"),
                MedicationCaseItem(name="Prednisona", status="new_rx", prescription_source="prescribed_md"),
                MedicationCaseItem(name="Salbutamol", status="new_rx", prescription_source="prescribed_md"),
                MedicationCaseItem(name="Aspirina", status="otc_supplement", prescription_source="self_or_other"),
            ],
            profile=PatientProfileInput(
                age_band="0-17", pediatric_sub_band="6-11", weight_kg=24.0, allergies=["penicillin_betalactam"], country_iso2="AR"
            ),
            use_live_apis=False,
        )
    )
    for fc in r_ped_al.family_comparisons:
        if fc.family_id == "family_antibiotics":
            assert not any(o.inn_en == "amoxicillin" for o in fc.options)
    for inter in r_ped_al.interactions:
        if inter.alternative_discussion_es:
            assert "amoxicilina" not in inter.alternative_discussion_es.lower()
    hold_p3 = {it.drug_inn_en for sl in r_ped_al.daily_schedule.slots if sl.slot_id == "hold_confirm" for it in sl.items}
    assert "aspirin" in hold_p3 and "prednisone" not in hold_p3
    prn_p3 = {it.drug_inn_en for sl in r_ped_al.daily_schedule.slots if sl.slot_id == "prn_as_needed" for it in sl.items}
    assert "salbutamol" in prn_p3

    # 4. P0-4 (Abiraterone & Nilotinib strict fasting_early slot, NEVER with_breakfast!)
    r_onc_fast = await run_analysis(
        AnalyzeRequest(
            medications=["Zytiga", "Tasigna"],
            profile=PatientProfileInput(age_band="65-79", sex="male", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    fast_inns = {it.drug_inn_en for sl in r_onc_fast.daily_schedule.slots if sl.slot_id == "fasting_early" for it in sl.items}
    assert "abiraterone" in fast_inns and "nilotinib" in fast_inns

    # 5. P0-5 (Fosavance weekly_fixed + Elcal D Vitamin D3 non-blocking moderate overlap!)
    r_osteo = await run_analysis(
        AnalyzeRequest(
            medications=["Fosavance", "Elcal D", "Levotiroxina"],
            chronic_medications=["Fosavance", "Elcal D", "Levotiroxina"],
            profile=PatientProfileInput(age_band="65-79", sex="female", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    weekly_inns = {it.drug_inn_en for sl in r_osteo.daily_schedule.slots if sl.slot_id == "weekly_fixed" for it in sl.items}
    daily_fast_inns = {it.drug_inn_en for sl in r_osteo.daily_schedule.slots if sl.slot_id == "fasting_early" for it in sl.items}
    assert "alendronate" in weekly_inns and "alendronate" not in daily_fast_inns
    vitd_dups = [d for d in r_osteo.duplicate_alerts if d.inn_en == "vitamin d"]
    assert vitd_dups and vitd_dups[0].severity == "moderate"
    assert r_osteo.before_first_dose.verdict != "hold_and_confirm"

    # 6. P0-6 & P0-7 (Zero intra-FDC false positives in Symtuza/Voquezna + curated HIV/statin/glaucoma/EC/LAMA/dose-cap!)
    r_hiv = await run_analysis(
        AnalyzeRequest(
            medications=["Symtuza", "Simvastatina 40 mg"],
            chronic_medications=["Symtuza", "Simvastatina 40 mg"],
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    hiv_pairs = {frozenset({i.drug_a_en, i.drug_b_en}) for i in r_hiv.interactions}
    assert frozenset({"cobicistat", "darunavir"}) not in hiv_pairs
    assert frozenset({"cobicistat", "tenofovir alafenamide"}) not in hiv_pairs
    assert frozenset({"cobicistat", "simvastatin"}) in hiv_pairs

    r_dovato = await run_analysis(
        AnalyzeRequest(
            medications=["Dovato", "Almax"],
            medication_entries=[
                MedicationCaseItem(name="Dovato", status="chronic", prescription_source="prescribed_md"),
                MedicationCaseItem(name="Almax", status="otc_supplement", prescription_source="pharmacy_suggested"),
            ],
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"dolutegravir", "almagate"}) and i.spacing_solvable for i in r_dovato.interactions)
    assert r_dovato.friendly_guide.non_prescription_guidance is not None
    assert r_dovato.friendly_guide.non_prescription_guidance.highest_risk_level != "otc_verify_safe"

    r_ms = await run_analysis(
        AnalyzeRequest(
            medications=["Gilenya", "Xalacom"],
            profile=PatientProfileInput(age_band="40-64", sex="female", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    ft = next(i for i in r_ms.interactions if frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"fingolimod", "timolol"}))
    assert ft.severity == "major"
    assert ft.alternative_discussion_es and "latanoprost" in ft.alternative_discussion_es.lower()
    assert "amlodipino" not in ft.alternative_discussion_es.lower()

    r_ec = await run_analysis(
        AnalyzeRequest(
            medications=["Carbamazepina", "Postinor"],
            profile=PatientProfileInput(age_band="18-39", sex="female", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    ec_ddi = next(i for i in r_ec.interactions if frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"carbamazepine", "levonorgestrel"}))
    assert ec_ddi.severity == "major" and "diu" in (ec_ddi.alternative_discussion_es or "").lower()

    r_ger = await run_analysis(
        AnalyzeRequest(
            medications=["Trelegy Ellipta", "Spiriva", "Ranolazina", "Simvastatina 40 mg", "Sotalol"],
            chronic_medications=["Trelegy Ellipta", "Spiriva", "Ranolazina", "Simvastatina 40 mg", "Sotalol"],
            profile=PatientProfileInput(age_band="80+", sex="male", renal_status="severe_ckd", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert any("lama" in d.title_es.lower() and d.severity == "major" for d in r_ger.duplicate_alerts)
    rs_ddi = next(i for i in r_ger.interactions if frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"ranolazine", "simvastatin"}))
    assert rs_ddi.dose_note_es and "20 mg" in rs_ddi.dose_note_es
    hold_ger = {it.drug_inn_en for sl in r_ger.daily_schedule.slots if sl.slot_id == "hold_confirm" for it in sl.items}
    assert "sotalol" in hold_ger and "ranolazine" in hold_ger

    # 7. P0-8 (Active anticoagulant bleeding -> urgent_er + INR order + Digoxin/Furosemide non-QT alternative + Akathisia + Intracranial HTN)
    r_bleed = await run_analysis(
        AnalyzeRequest(
            medications=["Sintrom", "Daktarin gel oral", "Digoxina", "Furosemida"],
            chronic_medications=["Sintrom", "Digoxina", "Furosemida"],
            care_context=CareContextInput(
                passive_symptom_text="Sangrado de encías y moretones grandes desde ayer",
                passive_symptom_timing="new_after_med",
            ),
            profile=PatientProfileInput(age_band="80+", sex="female", is_frail_older_adult=True, country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert r_bleed.passive_adr_assessment is not None and r_bleed.passive_adr_assessment.triage_level == "urgent_er"
    assert any("inr" in mo.test_name_es.lower() for mo in r_bleed.monitoring_orders)
    df_ddi = next(i for i in r_bleed.interactions if frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"digoxin", "furosemide"}))
    assert df_ddi.alternative_discussion_es and "potasio" in df_ddi.alternative_discussion_es.lower()
    assert "intervalo qt" not in df_ddi.alternative_discussion_es.lower()

    r_ihtn = await run_analysis(
        AnalyzeRequest(
            medications=["Isotretinoína", "Doxiciclina"],
            care_context=CareContextInput(
                passive_symptom_text="Dolor de cabeza fuerte y visión borrosa desde hace dos días",
                passive_symptom_timing="new_after_med",
            ),
            profile=PatientProfileInput(age_band="0-17", pediatric_sub_band="12-17", sex="female", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    assert r_ihtn.passive_adr_assessment is not None and r_ihtn.passive_adr_assessment.triage_level == "urgent_er"
    assert r_ihtn.friendly_guide.pregnancy_banner_es and "embarazo" in r_ihtn.friendly_guide.pregnancy_banner_es.lower()

    r_aka = await run_analysis(
        AnalyzeRequest(
            medications=["Rexulti", "Fluoxetina"],
            care_context=CareContextInput(
                passive_symptom_text="Siento mucha inquietud motora, no puedo quedarme quieto",
                passive_symptom_timing="new_after_med",
            ),
            profile=PatientProfileInput(age_band="18-39", sex="male", country_iso2="MX"),
            use_live_apis=False,
        )
    )
    assert r_aka.passive_adr_assessment is not None
    assert any(c.inn_en == "brexpiprazole" for c in r_aka.passive_adr_assessment.plausible_causes)

    r_dem = await run_analysis(
        AnalyzeRequest(
            medications=["Donepezilo", "Solifenacina", "Alprazolam"],
            profile=PatientProfileInput(age_band="80+", sex="female", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"donepezil", "solifenacin"}) and "colinérgico" in i.title_es.lower() for i in r_dem.interactions)
    alp_card = next(c for c in r_dem.drugs if c.drug.inn_en == "alprazolam")
    assert "Trankimazin" not in alp_card.drug.inn_es


@pytest.mark.asyncio
async def test_v120_fdc_hiv_tb_hcv_parkinson_naltrexone_expansion():
    from app.data.drugs_es import COMBO_CATALOG, DRUG_CATALOG, search_local_drugs

    # 1. Catalog scale & discovery search checks
    assert len(DRUG_CATALOG) >= 380
    assert len(COMBO_CATALOG) >= 125
    for term in ("vih", "antiretroviral", "tuberculosis", "hepatitis c", "pylera", "tld", "truvada", "epclusa", "maviret", "rhze", "mysimba", "stalevo"):
        hits = search_local_drugs(term, limit=8, country_iso2="CO")
        assert len(hits) >= 1, f"Expected autocomplete hit for '{term}'"

    # 2. TLD (TDF + 3TC + DTG) + Metformina + Ibuprofeno -> 1->3 FDC unpack + DTG/Metformin + TDF/Ibuprofen renal alert
    r_tld = await run_analysis(
        AnalyzeRequest(
            medications=["TLD", "Metformina", "Ibuprofeno"],
            chronic_medications=["TLD", "Metformina"],
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    inns_tld = {c.drug.inn_en for c in r_tld.drugs}
    assert {"tenofovir disoproxil", "lamivudine", "dolutegravir", "metformin", "ibuprofen"}.issubset(inns_tld)
    assert r_tld.unresolved_inputs == []
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"tenofovir disoproxil", "ibuprofen"}) and i.severity == "major" for i in r_tld.interactions)
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"dolutegravir", "metformin"}) for i in r_tld.interactions)

    # 3. Odefsey (FTC + Rilpivirine + TAF) + Omeprazol -> CONTRAINDICATED gastric pH failure
    r_ode = await run_analysis(
        AnalyzeRequest(
            medications=["Odefsey", "Omeprazol"],
            chronic_medications=["Odefsey"],
            profile=PatientProfileInput(age_band="18-39", sex="male", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert {"emtricitabine", "rilpivirine", "tenofovir alafenamide", "omeprazole"}.issubset({c.drug.inn_en for c in r_ode.drugs})
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"rilpivirine", "omeprazole"}) and i.severity == "major" for i in r_ode.interactions)

    # 4. Evotaz (Atazanavir + Cobicistat) + Simvastatina -> UGT1A1 CPIC Level A + Cobicistat/Simvastatin contraindication
    r_evo = await run_analysis(
        AnalyzeRequest(
            medications=["Evotaz", "Simvastatina"],
            chronic_medications=["Evotaz"],
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    atv_card = next(c for c in r_evo.drugs if c.drug.inn_en == "atazanavir")
    assert any(pg.gene == "UGT1A1" for pg in atv_card.pgx_findings)
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"cobicistat", "simvastatin"}) and i.severity == "major" for i in r_evo.interactions)

    # 5. Atripla (EFV + FTC + TDF) -> true 1->3 unpack preserving CYP2B6 PGx
    r_atr = await run_analysis(
        AnalyzeRequest(
            medications=["Atripla", "Naproxeno"],
            chronic_medications=["Atripla"],
            profile=PatientProfileInput(age_band="40-64", sex="female", country_iso2="MX"),
            use_live_apis=False,
        )
    )
    assert {"efavirenz", "emtricitabine", "tenofovir disoproxil"}.issubset({c.drug.inn_en for c in r_atr.drugs})
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"tenofovir disoproxil", "naproxen"}) for i in r_atr.interactions)

    # 6. Epclusa (Sofosbuvir + Velpatasvir) + Amiodarona + Omeprazol -> FDA Boxed bradycardia + PPI absorption alert
    r_epc = await run_analysis(
        AnalyzeRequest(
            medications=["Epclusa", "Amiodarona", "Omeprazol"],
            chronic_medications=["Amiodarona", "Omeprazol"],
            profile=PatientProfileInput(age_band="65-79", sex="male", country_iso2="AR"),
            use_live_apis=False,
        )
    )
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"sofosbuvir", "amiodarone"}) and i.severity == "major" for i in r_epc.interactions)
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"velpatasvir", "omeprazole"}) and i.severity == "major" for i in r_epc.interactions)

    # 7. Maviret (Glecaprevir + Pibrentasvir) + Yasmin (oral contraceptive) + Atorvastatina -> ALT + statin contraindications
    r_mav = await run_analysis(
        AnalyzeRequest(
            medications=["Maviret", "Yasmin", "Atorvastatina"],
            chronic_medications=["Yasmin", "Atorvastatina"],
            profile=PatientProfileInput(age_band="18-39", sex="female", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"glecaprevir", "oral contraceptive"}) and i.severity == "major" for i in r_mav.interactions)
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"glecaprevir", "atorvastatin"}) and i.severity == "major" for i in r_mav.interactions)

    # 8. RHZE (4FDC TB) + Paracetamol + Alcohol -> 1->4 unpack + INH/Paracetamol + Alcohol hepatotoxicity
    r_tb = await run_analysis(
        AnalyzeRequest(
            medications=["RHZE", "Paracetamol"],
            chronic_medications=["RHZE"],
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="PE", exposures=["alcohol"]),
            use_live_apis=False,
        )
    )
    assert {"rifampin", "isoniazid", "pyrazinamide", "ethambutol"}.issubset({c.drug.inn_en for c in r_tb.drugs})
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"isoniazid", "acetaminophen"}) and i.severity == "major" for i in r_tb.interactions)
    assert any(e.exposure == "alcohol" and e.drug_inn_en == "isoniazid" for e in r_tb.exposure_alerts)

    # 9. Mysimba (Naltrexone + Bupropion) + Ultracet/Zaldiar (Tramadol + Paracetamol) -> opioid blockade contraindication
    r_mys = await run_analysis(
        AnalyzeRequest(
            medications=["Mysimba", "Ultracet"],
            chronic_medications=["Mysimba"],
            profile=PatientProfileInput(age_band="40-64", sex="female", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    assert {"naltrexone", "bupropion", "tramadol", "acetaminophen"}.issubset({c.drug.inn_en for c in r_mys.drugs})
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"naltrexone", "tramadol"}) and i.severity == "major" for i in r_mys.interactions)

    # 10. Stalevo + Hierro + Norflex Plus in 75y -> entacapone/iron chelation + ACB>=3 orphenadrine Beers alert
    r_pk = await run_analysis(
        AnalyzeRequest(
            medications=["Stalevo", "Sulfato ferroso", "Norflex Plus"],
            chronic_medications=["Stalevo"],
            profile=PatientProfileInput(age_band="65-79", sex="male", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    assert {"levodopa", "entacapone", "ferrous sulfate", "orphenadrine", "acetaminophen"}.issubset({c.drug.inn_en for c in r_pk.drugs})
    assert any(frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"entacapone", "ferrous sulfate"}) for i in r_pk.interactions)
    assert r_pk.anticholinergic_burden.total_acb_score >= 3


@pytest.mark.asyncio
async def test_v150_clean_room_commercial_cube_clinical_fixes_and_ed25519_license():
    import re
    from datetime import date, timedelta
    from fastapi.testclient import TestClient
    from app.main import app
    from app.services.pro_license import (
        generate_ed25519_keypair_b64,
        issue_pro_license_token,
        verify_pro_license_token,
    )

    # 1. TLD + RHZE -> Dolutegravir + Rifampin Tier 1 major (50 mg c/12 h) + Dolutegravir enzyme roles non-empty
    r_hiv_tb = await run_analysis(
        AnalyzeRequest(
            medications=["TLD", "RHZE"],
            chronic_medications=["TLD"],
            profile=PatientProfileInput(age_band="40-64", sex="male", country_iso2="PE"),
            use_live_apis=False,
        )
    )
    dtg_rif = [
        i for i in r_hiv_tb.interactions
        if frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"dolutegravir", "rifampin"})
    ]
    assert dtg_rif and dtg_rif[0].severity == "major" and dtg_rif[0].actionability_tier == "avoid_modify"
    assert "50 mg" in (dtg_rif[0].clinical_detail_es + dtg_rif[0].title_es).lower()
    dtg_card = next(d for d in r_hiv_tb.drugs if d.drug.inn_en == "dolutegravir")
    assert len(dtg_card.enzyme_roles) >= 1

    # 2. Biktarvy + Magnesio -> Tier 1 spacing_solvable chelation
    r_bik = await run_analysis(
        AnalyzeRequest(
            medications=["Biktarvy", "Magnesio"],
            chronic_medications=["Biktarvy"],
            profile=PatientProfileInput(age_band="18-39", sex="male", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    bik_mg = [
        i for i in r_bik.interactions
        if frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"bictegravir", "magnesium"})
    ]
    assert bik_mg and bik_mg[0].severity == "major" and bik_mg[0].spacing_solvable is True

    # 3. Levotiroxina + Metformina -> calm reference_only/minor note (no alarm!)
    r_lt4 = await run_analysis(
        AnalyzeRequest(
            medications=["Levotiroxina 50 mcg", "Metformina 850 mg"],
            chronic_medications=["Levotiroxina 50 mcg", "Metformina 850 mg"],
            profile=PatientProfileInput(age_band="40-64", sex="female", country_iso2="MX"),
            use_live_apis=False,
        )
    )
    lt4_met = [
        i for i in r_lt4.interactions
        if frozenset({i.drug_a_en, i.drug_b_en}) == frozenset({"levothyroxine", "metformin"})
    ]
    assert lt4_met and lt4_met[0].severity == "minor" and lt4_met[0].actionability_tier == "reference_only"
    assert r_lt4.overall_vigilance_level == "standard"

    # 4. Risperidona included in ACB + sedative burden
    r_risp = await run_analysis(
        AnalyzeRequest(
            medications=["Risperidona", "Clonazepam", "Quetiapina"],
            chronic_medications=["Risperidona", "Clonazepam", "Quetiapina"],
            profile=PatientProfileInput(age_band="65-79", sex="male", country_iso2="CL"),
            use_live_apis=False,
        )
    )
    assert r_risp.anticholinergic_burden is not None
    risp_acb = [it for it in r_risp.anticholinergic_burden.items if it.drug_inn_en == "risperidone"]
    assert risp_acb and risp_acb[0].acb_score >= 1 and risp_acb[0].is_sedative is True

    # 5. Pediatric syrup "250 mg/5 mL", oncologic "1000 mg/m2", and FDC no-cloning of "50/12.5 mg"
    r_doses = await run_analysis(
        AnalyzeRequest(
            medications=["Amoxicilina 250 mg/5 mL", "Paracetamol 100 mg/5 mL"],
            profile=PatientProfileInput(age_band="0-17", pediatric_sub_band="3-5", weight_kg=16.0, country_iso2="CL"),
            use_live_apis=False,
        )
    )
    amox = next(d.drug for d in r_doses.drugs if d.drug.inn_en == "amoxicillin")
    assert amox.raw_dose_text == "250 mg/5 mL"
    # Pediatric friendly guide should NOT mention "té o café" anywhere!
    assert "té o café" not in r_doses.friendly_guide.model_dump_json().lower()

    r_fdc_dose = await run_analysis(
        AnalyzeRequest(
            medications=["Losartán/Hidroclorotiazida 50/12.5 mg", "Calcio + Vit D"],
            chronic_medications=["Losartán/Hidroclorotiazida 50/12.5 mg"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
            use_live_apis=False,
        )
    )
    for d in r_fdc_dose.drugs:
        if d.drug.inn_en in ("losartan", "hydrochlorothiazide"):
            assert d.drug.raw_dose_text is None
    assert {"calcium carbonate", "vitamin d"}.issubset({d.drug.inn_en for d in r_fdc_dose.drugs})

    # 6. 11-drug SBAR includes ALL 11 drugs (no silent [:10] drop!) + expanded macrolides allergy
    meds_11 = [
        "Enalapril", "Furosemida", "Espironolactona", "Atorvastatina", "Metformina",
        "Omeprazol", "Aspirina", "Bisoprolol", "Levotiroxina", "Alopurinol", "Claritromicina",
    ]
    r_11 = await run_analysis(
        AnalyzeRequest(
            medications=meds_11,
            chronic_medications=meds_11[:10],
            profile=PatientProfileInput(age_band="65-79", country_iso2="CL", allergies=["macrolides"]),
            use_live_apis=False,
        )
    )
    assert "claritromicina" in r_11.clinical_brief_30s.pharmacist_referral_sbar_es.lower()
    assert any(al.tag == "macrolides" and al.drug_inn_en == "clarithromycin" for al in r_11.allergy_alerts)

    # 7. Headache ADR on Omeprazol does NOT leak unrelated nitrates/amlodipine/isotretinoin text
    from app.engine.analyzer import run_passive_adr_check
    from app.schemas import PassiveAdrCheckRequest

    r_ha = await run_passive_adr_check(
        PassiveAdrCheckRequest(
            medications=["Omeprazol"],
            symptom_text="Tengo un poco de dolor de cabeza desde ayer",
            timing="new_after_med",
            profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        )
    )
    for cause in r_ha.plausible_causes:
        low_exp = cause.explanation_es.lower()
        assert "nitratos" not in low_exp and "amlodipino" not in low_exp and "isotretino" not in low_exp

    # 8. Clean-Room Commercial JSON Audit: ZERO restricted non-commercial sources in API output!
    restricted_re = re.compile(
        r"DDInter|Liverpool|Beers|CredibleMeds|DPWG|ClinPGx|PharmGKB|scbdd\.com|americangeriatrics|crediblemeds",
        re.IGNORECASE,
    )
    for resp in (r_hiv_tb, r_bik, r_lt4, r_risp, r_doses, r_fdc_dose, r_11):
        dumped = resp.model_dump_json()
        m = restricted_re.search(dumped)
        assert m is None, f"Restricted non-commercial reference leaked in API response: {m.group(0)}"

    # 9. Zero-PHI Ed25519 License Issuance & Verification (unit + FastAPI endpoint)
    priv_b64, pub_b64 = generate_ed25519_keypair_b64()
    tok_ok = issue_pro_license_token(
        private_key_b64=priv_b64,
        plan="pro_clinico",
        holder_hint="Dra. Prueba Unitaria",
        days_valid=180,
    )
    v_ok = verify_pro_license_token(tok_ok, public_key_b64=pub_b64)
    assert v_ok.valid is True and v_ok.plan == "pro_clinico" and v_ok.holder_hint == "Dra. Prueba Unitaria"

    # Tampered signature -> invalid
    tampered = tok_ok[:-4] + ("AAAA" if not tok_ok.endswith("AAAA") else "BBBB")
    assert verify_pro_license_token(tampered, public_key_b64=pub_b64).valid is False

    # Expired token -> invalid
    tok_exp = issue_pro_license_token(
        private_key_b64=priv_b64,
        plan="pro_clinico",
        holder_hint="Expirado",
        days_valid=5,
        issued_on=date.today() - timedelta(days=30),
    )
    v_exp = verify_pro_license_token(tok_exp, public_key_b64=pub_b64)
    assert v_exp.valid is False and "expirada" in v_exp.detail_es.lower()

    # FastAPI endpoint check
    client = TestClient(app)
    r_bad = client.post("/api/v1/license/verify", json={"token": "PASCAL-PRO.invalid.sig"})
    assert r_bad.status_code == 200 and r_bad.json()["valid"] is False














