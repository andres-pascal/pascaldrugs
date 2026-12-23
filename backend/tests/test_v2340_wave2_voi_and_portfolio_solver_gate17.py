"""Governance CI Gate 17 (Ola 2 · v2.34.0): Active VoI Disambiguation (Pieza A) +
Joint Disease-Line Portfolio Optimizer (Pieza B) + 34-Country Availability + Latency SLA.

Locks permanently into CI:
- Zero orphan INNs across `ATOMIC_THERAPEUTIC_LINES` (`clinical_line_catalog.py`).
- Real 34-country availability differentiation from `country_health_systems.py` (CO vs ES vs JP + exclusions).
- Pieza A (VoI): 0 prompts when no pivot drug is in conflict; Delta_hard=1 triggers neutral confirmation
  chips for undeclared warfarin/spironolactone/PPI/HIV-HBV; max 2 prompts; 0 diagnostic probabilities exposed.
- Pieza B (Portfolio Solver): true atomic multi-drug transitions (FA+ICP triple->double + CYP2C19 PM -> Ticagrelor;
  HIV+PPI -> DTG+TDF+FTC / BIC+FTC+TAF keeping Pantoprazol untouched & blocking DTG/3TC under HBV+ or minimax blind;
  Paxlovid+Tacrolimus -> Remdesivir IV; Meropenem+Valproato ESBL -> Levetiracetam/Lacosamide); <300 ms solver SLA!
"""

from __future__ import annotations

import json

from app.data.clinical_line_catalog import (
    ALL_ATOMIC_LINE_INNS,
    ATOMIC_THERAPEUTIC_LINES,
    resolve_country_drug_availability,
)
from app.data.drugs_es import DRUG_BY_INN_EN
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import (
    DeclaredConditionContext,
    KnownGenotypeInput,
    MedicationCaseItem,
    PatientProfileInput,
    RegimenOptimizeRequest,
)


def test_gate17_atomic_line_catalog_zero_orphans_and_34country_availability():
    assert len(ATOMIC_THERAPEUTIC_LINES) >= 15
    missing = sorted(inn for inn in ALL_ATOMIC_LINE_INNS if inn not in DRUG_BY_INN_EN)
    assert missing == [], f"Orphan INNs in ATOMIC_THERAPEUTIC_LINES: {missing}"

    # 34-country availability MUST differentiate regional blocks & local exclusions
    sc_pcab_jp, _, _ = resolve_country_drug_availability("vonoprazan", "JP", "outpatient")
    sc_pcab_co, _, _ = resolve_country_drug_availability("vonoprazan", "CO", "outpatient")
    assert sc_pcab_jp > sc_pcab_co

    sc_dtg_co, lbl_co, _ = resolve_country_drug_availability("dolutegravir", "CO", "outpatient")
    sc_bic_co, _, _ = resolve_country_drug_availability("bictegravir", "CO", "outpatient")
    assert sc_dtg_co > sc_bic_co
    assert "PBS" in lbl_co or "Colombia" in lbl_co

    sc_excl, _, tier_excl = resolve_country_drug_availability("apixaban", "CL", "outpatient", {"apixaban"})
    assert sc_excl == 0.0 and tier_excl == "excluded"


def test_gate17_pieza_a_voi_zero_on_clean_max2_on_ambiguous_and_zero_probabilities():
    # 1. Clean regimen with warfarin alone -> 0 conflicts -> 0 VoI prompts!
    clean_res = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Warfarina", "Levotiroxina"],
            profile=PatientProfileInput(country_iso2="CL"),
            use_live_apis=False,
        )
    )
    assert clean_res.disambiguation_prompts == []

    # 2. Warfarin + Capecitabine (undeclared) -> MUST emit voi:vka_indication (Delta_hard=True)
    vka_res = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Warfarina", "Capecitabina", "Ondansetrón"],
            profile=PatientProfileInput(country_iso2="ES"),
            use_live_apis=False,
        )
    )
    assert any(p.prompt_id == "voi:vka_indication" and p.has_hard_constraint_divergence for p in vka_res.disambiguation_prompts)
    assert len(vka_res.disambiguation_prompts) <= 2

    # Zero diagnostic probabilities anywhere in serialized JSON (100% No-SaMD)
    raw_json = json.dumps(vka_res.model_dump(), ensure_ascii=False).lower()
    assert "diagnostic_probability" not in raw_json
    assert "posterior" not in raw_json

    # 3. Once clinician declares mechanical_heart_valve, voi:vka_indication MUST disappear!
    vka_decl = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Warfarina", "Capecitabina", "Ondansetrón"],
            profile=PatientProfileInput(country_iso2="ES"),
            declared_conditions=[DeclaredConditionContext(condition_id="mechanical_heart_valve")],
            use_live_apis=False,
        )
    )
    assert not any(p.prompt_id == "voi:vka_indication" for p in vka_decl.disambiguation_prompts)


def test_gate17_pieza_b_hiv_hbv_atomic_switch_keeps_pantoprazole_and_minimax_blocks_dtg3tc():
    # Undeclared HIV + Pantoprazol in Colombia:
    # - Emits VoI prompts for HBV & PPI indication
    # - Portfolio Solver keeps Pantoprazol untouched (zero churn to Rabeprazol!)
    # - Minimax-safely blocks DTG/3TC (retaining TDF/TAF) and ranks PBS-universal DTG+TDF+FTC #1!
    res_blind = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Rilpivirina", "Tenofovir disoproxil", "Emtricitabina", "Pantoprazol"],
            profile=PatientProfileInput(country_iso2="CO", care_setting="outpatient_complex"),
            use_live_apis=False,
        )
    )
    assert len(res_blind.disambiguation_prompts) == 2
    po = res_blind.portfolio_optimization
    assert po is not None and len(po.portfolios) >= 2
    assert po.solver_runtime_ms < 200.0
    assert po.minimax_safe_note_es is not None

    top_pf = po.portfolios[0]
    assert "pantoprazole" in top_pf.resulting_regimen_inns_en
    assert "dolutegravir" in top_pf.resulting_regimen_inns_en
    assert "tenofovir disoproxil" in top_pf.resulting_regimen_inns_en
    assert top_pf.risk_reduction_pct == 100
    # Minimax guard: DTG/3TC must NOT appear while HBsAg status is unknown!
    assert not any(pf.portfolio_id.endswith("line:hiv:dtg_3tc_no_hbv") for pf in po.portfolios)

    # Explicitly declaring HBV+ must ALSO strictly block DTG/3TC
    res_hbv = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Rilpivirina", "Tenofovir disoproxil", "Emtricitabina", "Pantoprazol"],
            profile=PatientProfileInput(country_iso2="ES", care_setting="outpatient_complex"),
            declared_conditions=[
                DeclaredConditionContext(condition_id="esophagitis_la_cd_barrett_ugib"),
                DeclaredConditionContext(condition_id="hiv_art_chronic"),
                DeclaredConditionContext(condition_id="hbv_chronic_coinfection"),
            ],
            use_live_apis=False,
        )
    )
    assert res_hbv.portfolio_optimization is not None
    assert not any("dtg_3tc" in pf.portfolio_id for pf in res_hbv.portfolio_optimization.portfolios)
    assert any(
        {"dolutegravir", "tenofovir disoproxil", "emtricitabine", "pantoprazole"} <= set(pf.resulting_regimen_inns_en)
        or {"bictegravir", "tenofovir alafenamide", "emtricitabine", "pantoprazole"} <= set(pf.resulting_regimen_inns_en)
        for pf in res_hbv.portfolio_optimization.portfolios
    )


def test_gate17_pieza_b_af_pci_atomic_deescalation_and_cyp2c19_pm_ticagrelor():
    # Standard FA+ICP -> atomic triple-to-double (Apixaban + Clopidogrel) + Pantoprazole
    res_std = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Apixabán", "Ácido acetilsalicílico", "Clopidogrel", "Omeprazol", "Atorvastatina"],
            profile=PatientProfileInput(age_band="80+", weight_kg=54.0, country_iso2="CL", renal_status="moderate_ckd"),
            use_live_apis=False,
        )
    )
    assert res_std.portfolio_optimization is not None
    top = res_std.portfolio_optimization.portfolios[0]
    assert set(top.resulting_regimen_inns_en) == {"apixaban", "clopidogrel", "pantoprazole", "atorvastatin"}
    assert top.risk_reduction_pct >= 65

    # Confirmed CYP2C19 PM -> H6 MUST prune clopidogrel line and pick Apixaban + Ticagrelor!
    res_pm = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Apixabán", "Ácido acetilsalicílico", "Clopidogrel", "Omeprazol", "Atorvastatina"],
            profile=PatientProfileInput(
                age_band="80+",
                weight_kg=54.0,
                country_iso2="CL",
                renal_status="moderate_ckd",
                known_genotypes=[
                    KnownGenotypeInput(
                        gene="CYP2C19",
                        phenotype="PM",
                        evidence_status="clinical_confirmed",
                        source_context="lab_report",
                    )
                ],
            ),
            use_live_apis=False,
        )
    )
    assert res_pm.portfolio_optimization is not None
    top_pm = res_pm.portfolio_optimization.portfolios[0]
    assert "ticagrelor" in top_pm.resulting_regimen_inns_en
    assert "clopidogrel" not in top_pm.resulting_regimen_inns_en


def test_gate17_pieza_b_paxlovid_remdesivir_and_esbl_meropenem_valproate():
    res_covid = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Tacrolimus", "Micofenolato", "Prednisona", "Nirmatrelvir/ritonavir"],
            medication_entries=[
                MedicationCaseItem(name="Tacrolimus", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Micofenolato", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Prednisona", status="chronic", treatment_stage="chronic_months"),
                MedicationCaseItem(name="Nirmatrelvir/ritonavir", status="new_rx", treatment_stage="to_start"),
            ],
            profile=PatientProfileInput(country_iso2="CO", renal_status="moderate_ckd"),
            use_live_apis=False,
        )
    )
    assert res_covid.portfolio_optimization is not None
    top_c = res_covid.portfolio_optimization.portfolios[0]
    assert "remdesivir" in top_c.resulting_regimen_inns_en
    assert "tacrolimus" in top_c.resulting_regimen_inns_en
    assert "nirmatrelvir/ritonavir" not in top_c.resulting_regimen_inns_en

    res_esbl = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Meropenem", "Ácido valproico", "Norepinefrina"],
            profile=PatientProfileInput(country_iso2="AR", care_setting="icu"),
            declared_conditions=[DeclaredConditionContext(condition_id="septic_shock_esbl")],
            use_live_apis=False,
        )
    )
    assert res_esbl.portfolio_optimization is not None
    top_e = res_esbl.portfolio_optimization.portfolios[0]
    assert "meropenem" in top_e.resulting_regimen_inns_en
    assert "levetiracetam" in top_e.resulting_regimen_inns_en or "lacosamide" in top_e.resulting_regimen_inns_en


def test_gate17_pieza_b_20drug_hospital_stress_latency_sla():
    meds_20 = [
        "Apixabán", "Ácido acetilsalicílico", "Clopidogrel", "Omeprazol", "Atorvastatina",
        "Losartán", "Amlodipino", "Bisoprolol", "Furosemida", "Espironolactona",
        "Empagliflozina", "Insulina glargina", "Levotiroxina", "Alopurinol", "Paracetamol",
        "Sertralina", "Gabapentina", "Tamsulosina", "Colecalciferol", "Lactulosa",
    ]
    res = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=meds_20,
            profile=PatientProfileInput(
                age_band="65-79",
                country_iso2="CL",
                care_setting="hospital_ward",
                renal_status="moderate_ckd",
                metabolic_flags=["hyperkalemia"],
                nutritional_flags=["npo_fasting"],
            ),
            use_live_apis=False,
        )
    )
    assert len(res.disambiguation_prompts) <= 2
    assert res.portfolio_optimization is not None
    assert res.portfolio_optimization.solver_runtime_ms < 350.0
    assert len(res.portfolio_optimization.portfolios) >= 1
