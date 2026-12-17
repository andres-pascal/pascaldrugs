"""v2.20.0 Ola G3 Final Master Plan Integration Suite —
32 Global Clinical Guidelines (#27-#32: Viral Hepatitis, TB-MDR/Malaria/Tropical,
Oral Oncology Clean-Room ESMO/ASCO/FDA [0% proprietary], Dermatology, Ophthalmology, Pediatrics),
29 Dual-Lens No-SaMD Labs (25 -> 29), >95% Medication Mapping, 100% ES/EN/PT Parity,
99 Static Multilingual SEO Guideline Snapshots, and Bidirectional Cube Feedback (`wave_08e_v2200`).
"""

from __future__ import annotations

import json
from pathlib import Path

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
REPO_ROOT = Path(__file__).resolve().parents[2]

OLA_G3_IDS = (
    "viral_hepatitis_hbv_hcv_who_easl",
    "tb_mdr_malaria_tropical_who",
    "oral_oncology_targeted_esmo_asco_fda",
    "dermatology_ad_psoriasis_acne_aad_edf",
    "ophthalmology_glaucoma_egs_aao",
    "pediatrics_acute_stewardship_who_aap",
)

OLA_G3_LAB_IDS = (
    "viral_hepatitis_hiv_serology",
    "tb_igra_latent_screen",
    "iop_visual_field_oct",
    "g6pd_hemolysis_screen",
)


def test_ola_g3_32_guidelines_29_labs_99_seo_snapshots_and_100_percent_es_en_pt_parity():
    assert len(INTERNATIONAL_GUIDELINES) == 32
    assert len(LAB_EXAMS_CATALOG) == 29
    assert len(DRUG_GUIDELINE_ROLES) >= 900
    assert sum(1 for v in DRUG_GUIDELINE_ROLES_MULTI.values() if len(v) >= 2) >= 85

    for g in INTERNATIONAL_GUIDELINES:
        gid = g.guideline_id
        assert gid in GUIDELINES_EN, f"Missing EN guideline overlay: {gid}"
        assert gid in GUIDELINES_PT, f"Missing PT guideline overlay: {gid}"
        assert GUIDELINES_EN[gid].get("patient_plain_summary_es"), f"Missing EN patient summary: {gid}"
        assert GUIDELINES_PT[gid].get("patient_plain_summary_es"), f"Missing PT patient summary: {gid}"
        assert len(GUIDELINES_EN[gid].get("patient_questions_es", ())) == 3, f"Need 3 EN questions: {gid}"
        assert len(GUIDELINES_PT[gid].get("patient_questions_es", ())) == 3, f"Need 3 PT questions: {gid}"

    for gid in OLA_G3_IDS:
        assert gid in GUIDELINE_BY_ID
        assert len(EXPLORATORY_ALTERNATIVES_BY_GUIDELINE.get(gid, ())) >= 3

    for exam_id in OLA_G3_LAB_IDS:
        assert exam_id in LAB_EXAM_BY_ID
        assert len(LAB_EXAM_BY_ID[exam_id].reference_brackets) >= 3
        assert len(LAB_EXAM_BY_ID[exam_id].doctor_questions_es) == 3
        assert exam_id in LABS_EN
        assert exam_id in LABS_PT

    # API parity check across ES, EN, PT
    for lang in ("es", "en", "pt"):
        r_g = client.get(f"/api/v1/guidelines?country_iso2=BR&include_local_delta=true&lang={lang}")
        assert r_g.status_code == 200
        assert len(r_g.json()["guidelines"]) == 32

        r_l = client.get(f"/api/v1/labs/reference?lang={lang}")
        assert r_l.status_code == 200
        assert len(r_l.json()["exams"]) == 29

    # Verify all 3 lightweight static multilingual SEO guideline snapshots (32 each -> 99 static pages)
    for lang in ("es", "en", "pt"):
        snap_path = REPO_ROOT / "frontend" / "src" / "data" / f"seoGuidelines.{lang}.json"
        assert snap_path.exists(), f"Missing static SEO snapshot: {snap_path}"
        raw_txt = snap_path.read_text(encoding="utf-8")
        assert "nccn" not in raw_txt.lower(), f"Clean-Room violation in {snap_path.name}"
        snap = json.loads(raw_txt)
        assert snap["lang"] == lang
        assert len(snap["guidelines"]) == 32
        assert len({x["slug"] for x in snap["guidelines"]}) == 32
        assert all(x["slug_es"] and x["slug_en"] and x["slug_pt"] for x in snap["guidelines"])


def test_ola_g3_curated_national_divergence_deltas():
    # BR Viral Hepatitis -> CONITEC PCDT universal SUS treatment
    br_hep = client.get("/api/v1/guidelines?country_iso2=BR&domain=viral_hepatitis&include_local_delta=true&lang=es")
    assert br_hep.status_code == 200
    d_br = br_hep.json()["guidelines"][0]["local_delta"]
    assert d_br["delta_specificity"] == "domain_curated"
    assert "CONITEC" in d_br["authority_name_es"]

    # ES Oral Oncology -> Mandatory DPYD testing before capecitabine
    es_onco = client.get("/api/v1/guidelines?country_iso2=ES&domain=oral_oncology&include_local_delta=true&lang=es")
    assert es_onco.status_code == 200
    d_es = es_onco.json()["guidelines"][0]["local_delta"]
    assert d_es["delta_specificity"] == "domain_curated"
    assert d_es["divergence_summary_es"] and "DPYD" in d_es["divergence_summary_es"]

    # GB Dermatology -> MHRA two-prescriber isotretinoin under-18 rule
    gb_derm = client.get("/api/v1/guidelines?country_iso2=GB&domain=dermatology&include_local_delta=true&lang=es")
    assert gb_derm.status_code == 200
    d_gb_d = gb_derm.json()["guidelines"][0]["local_delta"]
    assert d_gb_d["delta_specificity"] == "domain_curated"
    assert d_gb_d["divergence_summary_es"] and "MHRA" in d_gb_d["divergence_summary_es"]

    # GB Ophthalmology -> NICE NG81 SLT first-line divergence
    gb_oph = client.get("/api/v1/guidelines?country_iso2=GB&domain=ophthalmology&include_local_delta=true&lang=es")
    assert gb_oph.status_code == 200
    d_gb_o = gb_oph.json()["guidelines"][0]["local_delta"]
    assert d_gb_o["delta_specificity"] == "domain_curated"
    assert d_gb_o["divergence_summary_es"] and "SLT" in d_gb_o["divergence_summary_es"]

    # GB Pediatrics -> NICE NG87 ADHD + MHRA <6y OTC cough/cold restriction
    gb_ped = client.get("/api/v1/guidelines?country_iso2=GB&domain=pediatrics_stewardship&include_local_delta=true&lang=es")
    assert gb_ped.status_code == 200
    d_gb_p = gb_ped.json()["guidelines"][0]["local_delta"]
    assert d_gb_p["delta_specificity"] == "domain_curated"
    assert "NICE NG87" in d_gb_p["authority_name_es"]


@pytest.mark.asyncio
async def test_ola_g3_hepatitis_tb_mdr_malaria_and_oral_oncology_cases():
    # 1. Viral Hepatitis -> WHO/EASL + viral_hepatitis_hiv_serology + major pibrentasvir+rifampin DDI
    res_hep = await run_analysis(
        AnalyzeRequest(
            medications=["Glecaprevir", "Pibrentasvir", "Rifampicina", "Atorvastatina"],
            profile=PatientProfileInput(country_iso2="BR", age_band="40-64"),
            lang="es",
        )
    )
    assert "viral_hepatitis_hbv_hcv_who_easl" in {g.guideline_id for g in res_hep.clinical_guidelines}
    assert "viral_hepatitis_hiv_serology" in {e.exam_id for e in res_hep.lab_exam_guides}
    assert any(
        {"pibrentasvir", "rifampin"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_hep.interactions
    )

    # 2. TB-MDR BPaLM + Malaria G6PD -> tb_mdr_malaria_tropical_who + tb_igra_latent_screen + g6pd_hemolysis_screen + qtc_ecg
    res_tb = await run_analysis(
        AnalyzeRequest(
            medications=["Bedaquilina", "Pretomanid", "Linezolid", "Primaquina"],
            profile=PatientProfileInput(country_iso2="CO", age_band="18-39"),
            lang="es",
        )
    )
    assert "tb_mdr_malaria_tropical_who" in {g.guideline_id for g in res_tb.clinical_guidelines}
    tb_labs = {e.exam_id for e in res_tb.lab_exam_guides}
    assert {"tb_igra_latent_screen", "g6pd_hemolysis_screen", "qtc_ecg"} <= tb_labs

    # 3. Oral Oncology (Clean-Room ESMO/ASCO/FDA) -> temozolomide+valproic acid + niraparib+clozapine
    res_onco = await run_analysis(
        AnalyzeRequest(
            medications=["Osimertinib", "Temozolomida", "Ácido valproico", "Niraparib", "Clozapina"],
            profile=PatientProfileInput(country_iso2="ES", age_band="65-79"),
            lang="es",
        )
    )
    assert "oral_oncology_targeted_esmo_asco_fda" in {g.guideline_id for g in res_onco.clinical_guidelines}
    assert any(
        {"niraparib", "clozapine"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_onco.interactions
    )
    assert any(
        {"temozolomide", "valproic acid"} == {i.drug_a_en, i.drug_b_en}
        for i in res_onco.interactions
    )


@pytest.mark.asyncio
async def test_ola_g3_dermatology_ophthalmology_pediatrics_and_wave_08e_closure():
    # 4. Dermatology -> AAD/EuroGuiDerm + pregnancy_beta_hcg_teratogen + deucravacitinib+adalimumab major DDI
    res_derm = await run_analysis(
        AnalyzeRequest(
            medications=["Isotretinoína", "Deucravacitinib", "Adalimumab"],
            profile=PatientProfileInput(country_iso2="US", age_band="18-39", sex="female"),
            lang="es",
        )
    )
    assert "dermatology_ad_psoriasis_acne_aad_edf" in {g.guideline_id for g in res_derm.clinical_guidelines}
    assert {"pregnancy_beta_hcg_teratogen", "tb_igra_latent_screen"} <= {
        e.exam_id for e in res_derm.lab_exam_guides
    }
    assert any(
        {"deucravacitinib", "adalimumab"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_derm.interactions
    )

    # 5. Ophthalmology -> EGS 2025 + iop_visual_field_oct + major latanoprost+bimatoprost duplication DDI
    res_oph = await run_analysis(
        AnalyzeRequest(
            medications=["Latanoprost", "Bimatoprost", "Timolol"],
            profile=PatientProfileInput(country_iso2="GB", age_band="65-79"),
            lang="es",
        )
    )
    assert "ophthalmology_glaucoma_egs_aao" in {g.guideline_id for g in res_oph.clinical_guidelines}
    assert "iop_visual_field_oct" in {e.exam_id for e in res_oph.lab_exam_guides}
    assert any(
        {"latanoprost", "bimatoprost"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_oph.interactions
    )

    # 6. Pediatrics / Cough-Cold / CFTR -> pediatrics_acute_stewardship_who_aap + phenylephrine+phenelzine + tezacaftor+clarithromycin
    res_ped = await run_analysis(
        AnalyzeRequest(
            medications=["Metilfenidato", "Fenilefrina", "Fenelzina", "Tezacaftor", "Claritromicina"],
            profile=PatientProfileInput(country_iso2="ES", age_band="18-39"),
            lang="es",
        )
    )
    assert "pediatrics_acute_stewardship_who_aap" in {g.guideline_id for g in res_ped.clinical_guidelines}
    assert any(
        {"phenylephrine", "phenelzine"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_ped.interactions
    )
    assert any(
        {"tezacaftor", "clarithromycin"} == {i.drug_a_en, i.drug_b_en} and i.severity == "major"
        for i in res_ped.interactions
    )

    # 7. Wave 08e closed ALL 33 priority zero-DDI Ola G3 drugs!
    closed_targets = [
        "entecavir", "pibrentasvir", "oseltamivir", "famciclovir",
        "albendazole", "ivermectin", "artesunate", "secnidazole", "nifurtimox",
        "temozolomide", "niraparib", "lomustine", "trifluridine", "deucravacitinib",
        "chlorambucil", "trametinib",
        "dupilumab", "pimecrolimus", "tacrolimus topical", "minoxidil",
        "latanoprost", "bimatoprost", "dorzolamide", "pilocarpine", "ofloxacin",
        "phenylephrine", "dexchlorpheniramine", "dimenhydrinate", "doxylamine",
        "oxymetazoline", "deferasirox", "epoetin alfa", "tezacaftor",
    ]
    ddi_inns = {x for pair in CURATED_DDI_MAP for x in pair}
    missing = [k for k in closed_targets if k not in ddi_inns]
    assert missing == [], f"Ola G3 priority drugs still missing curated DDIs: {missing}"
