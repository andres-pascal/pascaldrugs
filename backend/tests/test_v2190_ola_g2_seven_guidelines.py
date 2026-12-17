"""v2.19.0 Ola G2 Integration Suite — 7 Specialty Clinical Guidelines (19 -> 26),
4 New Dual-Lens No-SaMD Labs (21 -> 25: dexa_vitamin_d_calcium, psa_urology_5ari,
inflammation_crp_esr_calprotectin, pregnancy_beta_hcg_teratogen),
21 MBE Exploratory Options, 21 Curated Local Divergence Deltas, 100% ES/EN/PT Parity,
and Bidirectional Cube Feedback (`wave_08d_v2190`: +43 Clean-Room DDIs).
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

OLA_G2_IDS = (
    "pain_oa_neuropathic_oarsi_neupsig_cdc",
    "osteoporosis_bone_health_nogg_es",
    "autoimmune_rheum_ms_eular_ectrims",
    "gi_gerd_ibd_mash_acg_ecco_easl",
    "parkinson_dementia_mds_nice",
    "womens_health_contraception_menopause_who_ims",
    "urology_bph_oab_eau_aua",
)

OLA_G2_LAB_IDS = (
    "dexa_vitamin_d_calcium",
    "psa_urology_5ari",
    "inflammation_crp_esr_calprotectin",
    "pregnancy_beta_hcg_teratogen",
)


def test_ola_g2_26_guidelines_25_labs_and_100_percent_es_en_pt_parity():
    assert len(INTERNATIONAL_GUIDELINES) >= 26
    assert len(LAB_EXAMS_CATALOG) >= 25
    assert len(DRUG_GUIDELINE_ROLES) >= 590
    assert sum(1 for v in DRUG_GUIDELINE_ROLES_MULTI.values() if len(v) >= 2) >= 75

    for gid in OLA_G2_IDS:
        assert gid in GUIDELINE_BY_ID, f"Missing Ola G2 guideline: {gid}"
        assert gid in GUIDELINES_EN, f"Missing EN translation for {gid}"
        assert gid in GUIDELINES_PT, f"Missing PT translation for {gid}"
        assert len(EXPLORATORY_ALTERNATIVES_BY_GUIDELINE.get(gid, ())) >= 3

    for exam_id in OLA_G2_LAB_IDS:
        assert exam_id in LAB_EXAM_BY_ID, f"Missing Ola G2 lab: {exam_id}"
        assert len(LAB_EXAM_BY_ID[exam_id].reference_brackets) >= 3
        assert len(LAB_EXAM_BY_ID[exam_id].doctor_questions_es) == 3
        assert exam_id in LABS_EN, f"Missing EN lab translation: {exam_id}"
        assert exam_id in LABS_PT, f"Missing PT lab translation: {exam_id}"

    # API parity check across ES, EN, PT
    for lang in ("es", "en", "pt"):
        r_g = client.get(f"/api/v1/guidelines?country_iso2=CO&include_local_delta=true&lang={lang}")
        assert r_g.status_code == 200
        assert len(r_g.json()["guidelines"]) >= 26

        r_l = client.get(f"/api/v1/labs/reference?lang={lang}")
        assert r_l.status_code == 200
        assert len(r_l.json()["exams"]) >= 25


def test_ola_g2_curated_national_divergence_deltas():
    # ES Pain -> AEMPS metamizole agranulocytosis restrictions (diverges from US where metamizole is non-FDA)
    es_pain = client.get("/api/v1/guidelines?country_iso2=ES&domain=pain_oa_neuropathic&include_local_delta=true&lang=es")
    assert es_pain.status_code == 200
    d_es = es_pain.json()["guidelines"][0]["local_delta"]
    assert d_es["delta_specificity"] == "domain_curated"
    assert "AEMPS" in d_es["authority_name_es"]
    assert d_es["divergence_summary_es"] and "metamizol" in d_es["divergence_summary_es"].lower()

    # GB Osteoporosis -> NOGG / NICE TA
    gb_ost = client.get("/api/v1/guidelines?country_iso2=GB&domain=osteoporosis&include_local_delta=true&lang=es")
    assert gb_ost.status_code == 200
    d_gb = gb_ost.json()["guidelines"][0]["local_delta"]
    assert d_gb["delta_specificity"] == "domain_curated"
    assert "NOGG" in d_gb["program_label_es"] or "NICE" in d_gb["authority_name_es"]

    # CL Parkinson -> GES MINSAL
    cl_pk = client.get("/api/v1/guidelines?country_iso2=CL&domain=parkinson_dementia&include_local_delta=true&lang=es")
    assert cl_pk.status_code == 200
    d_cl = cl_pk.json()["guidelines"][0]["local_delta"]
    assert d_cl["delta_specificity"] == "domain_curated"
    assert "GES" in d_cl["program_label_es"]

    # BR Autoimmune -> CONITEC PCDT
    br_ai = client.get("/api/v1/guidelines?country_iso2=BR&domain=autoimmune_rheum_ms&include_local_delta=true&lang=es")
    assert br_ai.status_code == 200
    d_br = br_ai.json()["guidelines"][0]["local_delta"]
    assert d_br["delta_specificity"] == "domain_curated"
    assert "PCDT" in d_br["program_label_es"]


@pytest.mark.asyncio
async def test_ola_g2_pain_osteoporosis_autoimmune_gi_clinical_cases():
    # 1. Pain & Opioids -> IASP/OARSI/CDC + major hydromorphone+clonazepam respiratory depression DDI
    res_pain = await run_analysis(
        AnalyzeRequest(
            medications=["Hidromorfona", "Clonazepam", "Piroxicam"],
            profile=PatientProfileInput(country_iso2="US", age_band="65-79"),
            lang="es",
        )
    )
    assert "pain_oa_neuropathic_oarsi_neupsig_cdc" in {g.guideline_id for g in res_pain.clinical_guidelines}
    assert any(
        {"hydromorphone", "clonazepam"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_pain.interactions
    )

    # 2. Osteoporosis -> NOGG/ES + dexa_vitamin_d_calcium + spacing-solvable risedronate+calcium carbonate chelation
    res_ost = await run_analysis(
        AnalyzeRequest(
            medications=["Risedronato", "Carbonato de calcio", "Vitamina D"],
            profile=PatientProfileInput(country_iso2="GB", age_band="65-79", sex="female"),
            lang="es",
        )
    )
    assert "osteoporosis_bone_health_nogg_es" in {g.guideline_id for g in res_ost.clinical_guidelines}
    assert "dexa_vitamin_d_calcium" in {e.exam_id for e in res_ost.lab_exam_guides}
    assert any(
        {"risedronate", "calcium carbonate"} == {i.drug_a_en, i.drug_b_en}
        and i.severity == "major"
        and i.spacing_solvable is True
        for i in res_ost.interactions
    )

    # 3. Autoimmune (RA/IBD/MS) -> EULAR/ECTRIMS + inflammation_crp_esr_calprotectin + pregnancy_beta_hcg_teratogen
    res_ai = await run_analysis(
        AnalyzeRequest(
            medications=["Metotrexato", "Adalimumab", "Prednisolona"],
            profile=PatientProfileInput(country_iso2="CO", age_band="18-39", sex="female"),
            lang="es",
        )
    )
    assert "autoimmune_rheum_ms_eular_ectrims" in {g.guideline_id for g in res_ai.clinical_guidelines}
    ai_labs = {e.exam_id for e in res_ai.lab_exam_guides}
    assert {"inflammation_crp_esr_calprotectin", "pregnancy_beta_hcg_teratogen"} <= ai_labs

    # 4. GI GERD/IBD/MASH -> ACG/ECCO/EASL + domperidone+clarithromycin QTc major DDI + mesalazine+azathioprine
    res_gi = await run_analysis(
        AnalyzeRequest(
            medications=["Mesalazina", "Azatioprina", "Domperidona", "Claritromicina"],
            profile=PatientProfileInput(country_iso2="ES", age_band="40-64"),
            lang="es",
        )
    )
    assert "gi_gerd_ibd_mash_acg_ecco_easl" in {g.guideline_id for g in res_gi.clinical_guidelines}
    assert any(
        {"domperidone", "clarithromycin"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_gi.interactions
    )
    assert any(
        {"mesalazine", "azathioprine"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_gi.interactions
    )


@pytest.mark.asyncio
async def test_ola_g2_parkinson_womens_urology_and_wave_08d_ddi_closure():
    # 5. Parkinson & Dementia -> NICE NG71/NG97 + memantine+amantadine major NMDA DDI
    res_pk = await run_analysis(
        AnalyzeRequest(
            medications=["Levodopa", "Memantina", "Amantadina"],
            profile=PatientProfileInput(country_iso2="CL", age_band="65-79"),
            lang="es",
        )
    )
    assert "parkinson_dementia_mds_nice" in {g.guideline_id for g in res_pk.clinical_guidelines}
    assert any(
        {"memantine", "amantadine"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_pk.interactions
    )

    # 6. Women's Health -> WHO MEC 2025 + norethisterone+rifampin contraceptive failure major DDI
    res_wh = await run_analysis(
        AnalyzeRequest(
            medications=["Noretisterona", "Rifampicina"],
            profile=PatientProfileInput(country_iso2="MX", age_band="18-39", sex="female"),
            lang="es",
        )
    )
    assert "womens_health_contraception_menopause_who_ims" in {g.guideline_id for g in res_wh.clinical_guidelines}
    assert any(
        {"norethisterone", "rifampin"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_wh.interactions
    )

    # 7. Urology BPH/OAB -> EAU/AUA + psa_urology_5ari + trospium+donepezil moderate DDI
    res_uro = await run_analysis(
        AnalyzeRequest(
            medications=["Finasterida", "Tamsulosina", "Trospio", "Donepezilo"],
            profile=PatientProfileInput(country_iso2="AR", age_band="65-79", sex="male"),
            lang="es",
        )
    )
    assert "urology_bph_oab_eau_aua" in {g.guideline_id for g in res_uro.clinical_guidelines}
    assert "psa_urology_5ari" in {e.exam_id for e in res_uro.lab_exam_guides}
    assert any(
        {"trospium", "donepezil"} == {i.drug_a_en, i.drug_b_en}
        for i in res_uro.interactions
    )

    # 8. Wave 08d closed ALL 26 priority zero-DDI Ola G2 drugs!
    closed_targets = [
        "domperidone", "cyclobenzaprine", "hydromorphone",
        "piroxicam", "dexketoprofen", "ketoprofen", "nimesulide", "aceclofenac",
        "prednisolone", "methylprednisolone", "betamethasone",
        "baclofen", "memantine", "mesalazine", "risedronate", "ibandronate",
        "naldemedine", "prucalopride", "mosapride",
        "norethisterone", "dienogest", "medroxyprogesterone",
        "dutasteride", "finasteride", "trospium", "bazedoxifene",
    ]
    ddi_inns = {x for pair in CURATED_DDI_MAP for x in pair}
    missing = [k for k in closed_targets if k not in ddi_inns]
    assert missing == [], f"Ola G2 priority drugs still missing curated DDIs: {missing}"
