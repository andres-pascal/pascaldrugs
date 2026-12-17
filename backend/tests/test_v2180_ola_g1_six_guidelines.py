"""v2.18.0 Ola G1 Integration Suite — 6 Global Ambulatory Guidelines (13 -> 19),
2 New Dual-Lens No-SaMD Labs (19 -> 21: asm_levels_tdm, prolactin_metabolic_psych),
18 MBE Exploratory Options, 18 Curated Local Divergence Deltas, 100% ES/EN/PT Parity,
and Bidirectional Cube Feedback (`wave_08c_v2180`: +36 Clean-Room DDIs).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.guideline_exploratory_ebm import EXPLORATORY_ALTERNATIVES_BY_GUIDELINE
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES, DRUG_GUIDELINE_ROLES_MULTI
from app.data.guidelines_catalog import GUIDELINE_BY_ID, INTERNATIONAL_GUIDELINES
from app.data.lab_reference_catalog import LAB_EXAMS_CATALOG, LAB_EXAM_BY_ID
from app.engine.analyzer import run_analysis
from app.i18n.guidelines_i18n import GUIDELINES_EN, GUIDELINES_PT
from app.i18n.labs_en_data import LABS_EN
from app.i18n.labs_pt_data import LABS_PT
from app.main import app
from app.schemas import AnalyzeRequest, PatientProfileInput

client = TestClient(app)

OLA_G1_IDS = (
    "depression_anxiety_insomnia_canmat_nice",
    "bipolar_schizophrenia_canmat_apa",
    "epilepsy_seizures_nice_ilae",
    "migraine_headache_ihs_ahs",
    "coronary_syndromes_antiplatelet_esc_2024",
    "vte_anticoagulation_ash_chest",
)


def test_ola_g1_19_guidelines_21_labs_and_100_percent_es_en_pt_parity():
    assert len(INTERNATIONAL_GUIDELINES) >= 19
    assert len(LAB_EXAMS_CATALOG) >= 21
    assert len(DRUG_GUIDELINE_ROLES) >= 400
    assert sum(1 for v in DRUG_GUIDELINE_ROLES_MULTI.values() if len(v) >= 2) >= 50

    for gid in OLA_G1_IDS:
        assert gid in GUIDELINE_BY_ID, f"Missing Ola G1 guideline: {gid}"
        assert gid in GUIDELINES_EN, f"Missing EN translation for {gid}"
        assert gid in GUIDELINES_PT, f"Missing PT translation for {gid}"
        assert len(EXPLORATORY_ALTERNATIVES_BY_GUIDELINE.get(gid, ())) >= 3

    for exam_id in ("asm_levels_tdm", "prolactin_metabolic_psych"):
        assert exam_id in LAB_EXAM_BY_ID
        assert exam_id in LABS_EN
        assert exam_id in LABS_PT

    # API parity check across ES, EN, PT
    for lang in ("es", "en", "pt"):
        r_g = client.get(f"/api/v1/guidelines?country_iso2=ES&include_local_delta=true&lang={lang}")
        assert r_g.status_code == 200
        assert len(r_g.json()["guidelines"]) >= 19

        r_l = client.get(f"/api/v1/labs/reference?lang={lang}")
        assert r_l.status_code == 200
        assert len(r_l.json()["exams"]) >= 21


def test_ola_g1_curated_national_divergence_deltas():
    # GB Epilepsy -> NICE NG217 / MHRA strict valproate/topiramate delta
    gb_ep = client.get("/api/v1/guidelines?country_iso2=GB&domain=epilepsy&include_local_delta=true&lang=es")
    assert gb_ep.status_code == 200
    d_gb = gb_ep.json()["guidelines"][0]["local_delta"]
    assert d_gb["delta_specificity"] == "domain_curated"
    assert "MHRA" in d_gb["program_label_es"]
    assert d_gb["divergence_summary_es"] and "55 años" in d_gb["divergence_summary_es"]

    # ES Migraine -> AEMPS IPT hospital visado divergence vs AHS 2024
    es_mig = client.get("/api/v1/guidelines?country_iso2=ES&domain=migraine&include_local_delta=true&lang=es")
    assert es_mig.status_code == 200
    d_es = es_mig.json()["guidelines"][0]["local_delta"]
    assert d_es["delta_specificity"] == "domain_curated"
    assert "AEMPS" in d_es["authority_name_es"]
    assert d_es["divergence_summary_es"] is not None

    # ES VTE -> Acenocoumarol predominant VKA divergence
    es_vte = client.get("/api/v1/guidelines?country_iso2=ES&domain=vte_anticoagulation&include_local_delta=true&lang=es")
    assert es_vte.status_code == 200
    assert "Acenocumarol" in es_vte.json()["guidelines"][0]["local_delta"]["formulary_alignment_es"]


@pytest.mark.asyncio
async def test_ola_g1_mental_health_epilepsy_and_migraine_clinical_cases():
    # 1. Depression + Insomnia + Opioid -> CANMAT/NICE + major zolpidem+oxycodone DDI + sodium exam
    res_dep = await run_analysis(
        AnalyzeRequest(
            medications=["Sertralina", "Zolpidem", "Oxicodona"],
            profile=PatientProfileInput(country_iso2="CL", age_band="65-79"),
            lang="es",
        )
    )
    assert "depression_anxiety_insomnia_canmat_nice" in {g.guideline_id for g in res_dep.clinical_guidelines}
    assert any(
        {"zolpidem", "oxycodone"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_dep.interactions
    )

    # 2. Bipolar + Schizophrenia -> CANMAT/APA + prolactin_metabolic_psych + lithium_trough + major ziprasidone+amiodarone QTc DDI
    res_bip = await run_analysis(
        AnalyzeRequest(
            medications=["Litio", "Ziprasidona", "Amiodarona"],
            profile=PatientProfileInput(country_iso2="BR", age_band="40-64"),
            lang="es",
        )
    )
    assert "bipolar_schizophrenia_canmat_apa" in {g.guideline_id for g in res_bip.clinical_guidelines}
    lab_ids_bip = {e.exam_id for e in res_bip.lab_exam_guides}
    assert {"prolactin_metabolic_psych", "lithium_trough", "qtc_ecg"} <= lab_ids_bip
    assert any(
        {"ziprasidone", "amiodarone"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_bip.interactions
    )

    # 3. Epilepsy -> NICE NG217 + asm_levels_tdm with pre-analytical hold_pill_until_after_draw=True!
    res_epi = await run_analysis(
        AnalyzeRequest(
            medications=["Ácido valproico", "Lamotrigina"],
            profile=PatientProfileInput(country_iso2="CO", age_band="18-39", sex="female"),
            lang="es",
        )
    )
    assert "epilepsy_seizures_nice_ilae" in {g.guideline_id for g in res_epi.clinical_guidelines}
    asm_exam = next((e for e in res_epi.lab_exam_guides if e.exam_id == "asm_levels_tdm"), None)
    assert asm_exam is not None and asm_exam.hold_pill_until_after_draw is True

    # 4. Migraine -> IHS/AHS + flunarizine+haloperidol extrapyramidal major DDI
    res_mig = await run_analysis(
        AnalyzeRequest(
            medications=["Sumatriptán", "Erenumab", "Flunarizina", "Haloperidol"],
            profile=PatientProfileInput(country_iso2="ES", age_band="40-64"),
            lang="es",
        )
    )
    assert "migraine_headache_ihs_ahs" in {g.guideline_id for g in res_mig.clinical_guidelines}
    assert any(
        {"flunarizine", "haloperidol"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_mig.interactions
    )


@pytest.mark.asyncio
async def test_ola_g1_coronary_vte_and_wave_08c_ddi_closure():
    # 5. Coronary Syndromes -> ESC CCS 2024 + lipid_panel_apob
    res_cor = await run_analysis(
        AnalyzeRequest(
            medications=["Aspirina", "Ticagrelor", "Mononitrato de isosorbida", "Rosuvastatina"],
            profile=PatientProfileInput(country_iso2="CO", age_band="65-79"),
            lang="es",
        )
    )
    assert "coronary_syndromes_antiplatelet_esc_2024" in {g.guideline_id for g in res_cor.clinical_guidelines}
    assert "lipid_panel_apob" in {e.exam_id for e in res_cor.lab_exam_guides}

    # 6. VTE & Anticoagulation -> ASH/CHEST + dalteparin+ibuprofen major DDI
    res_vte = await run_analysis(
        AnalyzeRequest(
            medications=["Dalteparina", "Ibuprofeno"],
            profile=PatientProfileInput(country_iso2="MX", age_band="40-64"),
            lang="es",
        )
    )
    assert "vte_anticoagulation_ash_chest" in {g.guideline_id for g in res_vte.clinical_guidelines}
    assert any(
        {"dalteparin", "ibuprofen"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_vte.interactions
    )

    # 7. Wave 08c closed ALL 17 priority zero-DDI Ola G1 drugs!
    closed_targets = [
        "ziprasidone", "clonazepam", "zolpidem", "zopiclone", "lormetazepam",
        "cariprazine", "paliperidone", "cilostazol", "desvenlafaxine", "hydroxyzine",
        "ethosuximide", "levetiracetam", "brivaracetam", "fluphenazine",
        "zuclopenthixol", "dalteparin", "tinzaparin",
    ]
    ddi_inns = {x for pair in CURATED_DDI_MAP for x in pair}
    missing = [k for k in closed_targets if k not in ddi_inns]
    assert missing == [], f"Ola G1 priority drugs still missing curated DDIs: {missing}"
