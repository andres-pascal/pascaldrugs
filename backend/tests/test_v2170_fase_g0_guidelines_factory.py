"""v2.17.0 Fase G0 Integration Suite — Declarative Guideline Pack Factory, 34-Country Deltas,
Live Cube<->Guidelines Bidirectional Feedback (`pretomanid` + Top 21 zero-DDI closure),
Multi-Indication No-SaMD Ambiguity, Per-Chip MBE Safety & 20/20 Duplication Profiles.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.data.country_health_systems import COUNTRY_HEALTH_SYSTEMS
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES, DRUG_GUIDELINE_ROLES_MULTI
from app.data.guidelines_catalog import get_local_delta_for_guideline
from app.data.lab_reference_catalog import LAB_EXAM_BY_ID
from app.engine.analyzer import run_analysis
from app.main import app
from app.schemas import AnalyzeRequest, MedicationCaseItem, PatientProfileInput

client = TestClient(app)


def test_fase_g0_34_countries_zero_wrong_disease_url_leak_and_us_en_fix():
    # All 34 countries resolve cleanly with formulary badges and ZERO cross-disease URL cloning!
    for iso in COUNTRY_HEALTH_SYSTEMS:
        delta = get_local_delta_for_guideline("asthma", iso)
        assert delta.country_iso2 == iso
        assert delta.official_portal_url.startswith("https://")
        assert "ng136" not in delta.official_portal_url.lower()
        assert delta.verbatim_text_allowed is False
        assert len(delta.formulary_badges) >= 1

    # GB asthma specifically uses general NICE portal, NOT NG136 hypertension
    gb_res = client.get("/api/v1/guidelines?country_iso2=GB&domain=asthma&include_local_delta=true&lang=en")
    assert gb_res.status_code == 200
    gb_delta = gb_res.json()["guidelines"][0]["local_delta"]
    assert "ng136" not in gb_delta["official_portal_url"].lower()
    assert gb_delta["delta_specificity"] == "country_system_synthesized"
    assert len(gb_delta["formulary_badges"]) >= 1

    # US EN hypertension delta matcher bug fixed (now localizes cleanly to ACC/AHA English text!)
    us_res = client.get("/api/v1/guidelines?country_iso2=US&domain=hypertension&include_local_delta=true&lang=en")
    assert us_res.status_code == 200
    us_delta = us_res.json()["guidelines"][0]["local_delta"]
    assert "Stage 1 hypertension" in us_delta["formulary_alignment_es"]
    assert "ACC/AHA High Blood Pressure" in us_delta["program_label_es"]


@pytest.mark.asyncio
async def test_fase_g0_wave_08b_pretomanid_bpalm_and_top21_zero_ddi_closure():
    # 1. Pretomanid (J04AK08 · RxCUI 2198359) present in Cube & completes WHO 2025 BPaLM MDR-TB regimen!
    assert "pretomanid" in DRUG_BY_INN_EN
    assert DRUG_BY_INN_EN["pretomanid"].rxcui == "2198359"
    assert DRUG_BY_INN_EN["pretomanid"].atc_code == "J04AK08"

    res_bpalm = await run_analysis(
        AnalyzeRequest(
            medications=["Bedaquilina", "Pretomanid", "Linezolid", "Moxifloxacino"],
            profile=PatientProfileInput(country_iso2="PE", age_band="40-64"),
            lang="es",
        )
    )
    guide_ids = {g.guideline_id for g in res_bpalm.clinical_guidelines}
    assert "hiv_tb_who_consolidated" in guide_ids
    lab_ids = {e.exam_id for e in res_bpalm.lab_exam_guides}
    assert {"qtc_ecg", "liver_panel", "cbc_anc"} <= lab_ids

    # Rifampin + Pretomanid must trigger MAJOR CYP3A4 induction DDI
    res_rif = await run_analysis(
        AnalyzeRequest(
            medications=["Pretomanid", "Rifampicina"],
            profile=PatientProfileInput(country_iso2="CO", age_band="40-64"),
            lang="es",
        )
    )
    assert any(i.severity == "major" for i in res_rif.interactions)

    # 2. All Top 21 previously zero-curated-DDI critical medications now have >=1 curated DDI!
    top21 = [
        "ticagrelor", "prasugrel", "edoxaban", "fondaparinux", "palbociclib", "apalutamide",
        "osimertinib", "imatinib", "nilotinib", "quetiapine", "aripiprazole", "risperidone",
        "trazodone", "gabapentin", "pregabalin", "tapentadol", "etoricoxib",
        "hydroxychloroquine", "terbinafine", "silodosin", "primaquine",
    ]
    ddi_inns = {x for pair in CURATED_DDI_MAP for x in pair}
    still_zero = [k for k in top21 if k not in ddi_inns]
    assert still_zero == [], f"Top critical drugs still missing curated DDIs: {still_zero}"


@pytest.mark.asyncio
async def test_fase_g0_multi_indication_ambiguity_and_live_cube_mbe_chip_safety():
    # Losartan spans Hypertension + CKD KDIGO: without purpose_code -> multi_indication_ambiguity=True!
    res_amb = await run_analysis(
        AnalyzeRequest(
            medications=["Losartán"],
            profile=PatientProfileInput(country_iso2="CL", age_band="40-64"),
            lang="es",
        )
    )
    los_match = next(m for m in res_amb.drug_guideline_matches if m.drug_inn_en == "losartan")
    assert los_match.multi_indication_ambiguity is True
    assert los_match.indication_uncertainty_note_es is not None
    assert "no deduce tu diagnóstico" in los_match.indication_uncertainty_note_es.lower()

    # With explicit purpose_code="hypertension_hf" -> ambiguity resolves cleanly!
    res_decl = await run_analysis(
        AnalyzeRequest(
            medications=["Losartán"],
            medication_entries=[MedicationCaseItem(name="Losartán", purpose_code="hypertension_hf")],
            profile=PatientProfileInput(country_iso2="CL", age_band="40-64"),
            lang="es",
        )
    )
    los_decl = next(m for m in res_decl.drug_guideline_matches if m.drug_inn_en == "losartan")
    assert los_decl.multi_indication_ambiguity is False
    assert los_decl.guideline_id == "hypertension_esc_2024"

    # Live per-chip Cube safety status in MBE alternatives (Clopidogrel + Omeprazol -> Pantoprazol compatible!)
    res_clop = await run_analysis(
        AnalyzeRequest(
            medications=["Clopidogrel", "Omeprazol"],
            profile=PatientProfileInput(country_iso2="CO", age_band="65-79"),
            lang="es",
        )
    )
    pgx_g = next(g for g in res_clop.clinical_guidelines if g.guideline_id == "pgx_cpic_fda_aemps")
    ppi_alt = next(a for a in pgx_g.exploratory_alternatives if a.option_id == "pgx_alt_pantoprazole_clopidogrel")
    panto_chip = next(c for c in ppi_alt.selectable_drugs if c.inn_en == "pantoprazole")
    assert panto_chip.chip_safety_status == "compatible"
    assert panto_chip.public_formulary_friendly is True


@pytest.mark.asyncio
async def test_fase_g0_new_dual_lens_labs_brand_resolution_and_duplication_profiles():
    # 1. Both new dual-lens labs exist in ES, EN & PT
    assert "lipid_panel_apob" in LAB_EXAM_BY_ID
    assert "uacr_urine_protein" in LAB_EXAM_BY_ID
    for lang, expected_tok in (("es", "Perfil Lipídico"), ("en", "Complete Lipid Panel"), ("pt", "Perfil Lipídico")):
        r = client.get(f"/api/v1/labs/reference?drugs=Lipitor,Janumet&lang={lang}")
        assert r.status_code == 200
        body = r.json()
        assert body["matched_only"] is True
        ex_map = {e["exam_id"]: e for e in body["exams"]}
        assert "lipid_panel_apob" in ex_map
        assert "uacr_urine_protein" in ex_map
        assert expected_tok in ex_map["lipid_panel_apob"]["title_clinical_es"]

    # 2. Brand / FDC resolution on /api/v1/guidelines?drugs=Pylera
    g_pyl = client.get("/api/v1/guidelines?drugs=Pylera&country_iso2=ES&lang=es")
    assert g_pyl.status_code == 200
    assert any(g["guideline_id"] == "h_pylori_maastricht_vi" for g in g_pyl.json()["guidelines"])

    # 3. Duplication comparator now has rich profiles across previously unprofiled classes (e.g. NSAIDs, Antihistamines) + official_source_url
    res_dup = await run_analysis(
        AnalyzeRequest(
            medications=["Cetirizina", "Bilastina"],
            profile=PatientProfileInput(country_iso2="EC", age_band="40-64"),
            lang="es",
        )
    )
    dup = next(d for d in res_dup.duplicate_alerts if d.class_id == "oral_antihistamines")
    assert len(dup.head_to_head_candidates) == 2
    assert all("CNMB" in c.local_availability_es for c in dup.head_to_head_candidates)
    assert any(c.official_source_url and c.official_source_url.startswith("https://") for c in dup.head_to_head_candidates)

    # 4. Pack 00 lifted medication guideline coverage > 30% (>300 mapped INNs!)
    assert len(DRUG_GUIDELINE_ROLES) >= 300
    assert sum(1 for v in DRUG_GUIDELINE_ROLES_MULTI.values() if len(v) >= 2) >= 12
