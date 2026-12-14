"""v2.5.0: Evidence-Based Medicine (MBE) Exploratory Mode — curated alternatives when 1st-line is absent,
official evidence grades, honest benefit vs. 1st-line, live profile/DDI safety cross-check & Clean-Room guardrails.
"""

import json
import re

from fastapi.testclient import TestClient

from app.data.guideline_exploratory_ebm import EXPLORATORY_ALTERNATIVES_BY_GUIDELINE
from app.data.guidelines_catalog import INTERNATIONAL_GUIDELINES
from app.main import app

client = TestClient(app)

FORBIDDEN_CLEAN_ROOM = re.compile(
    r"\b(DDInter|Liverpool|Beers Criteria|CredibleMeds|DPWG|ClinPGx|PharmGKB)\b",
    re.IGNORECASE,
)


def test_v250_all_13_guidelines_have_curated_ebm_exploratory_alternatives_and_clean_room():
    assert len(INTERNATIONAL_GUIDELINES) == 13
    total = 0
    for g in INTERNATIONAL_GUIDELINES:
        opts = EXPLORATORY_ALTERNATIVES_BY_GUIDELINE.get(g.guideline_id, ())
        assert len(opts) >= 2, f"Guideline {g.guideline_id} needs >=2 EBM exploratory alternatives"
        total += len(opts)
        for o in opts:
            assert o.evidence_grade_es
            assert o.benefit_vs_first_line_es
            assert len(o.usage_recommendations_es) >= 1
            assert len(o.cautions_and_monitoring_es) >= 1
            assert o.patient_plain_es
            assert o.official_source_url.startswith("https://")
            blob = json.dumps(
                {
                    "when": o.when_absent_or_needed_es,
                    "cls": o.drug_or_class_es,
                    "grade": o.evidence_grade_es,
                    "ben": o.benefit_vs_first_line_es,
                    "use": o.usage_recommendations_es,
                    "cau": o.cautions_and_monitoring_es,
                    "pat": o.patient_plain_es,
                },
                ensure_ascii=False,
            )
            assert not FORBIDDEN_CLEAN_ROOM.search(blob), f"Clean-room leak in {o.option_id}"
    assert total >= 35


def test_v250_guidelines_catalog_exposes_exploratory_alternatives_standalone():
    res = client.get("/api/v1/guidelines?country_iso2=CO&include_local_delta=true&lang=es")
    assert res.status_code == 200
    body = res.json()
    assert len(body["guidelines"]) == 13
    for g in body["guidelines"]:
        assert len(g["exploratory_alternatives"]) >= 2
        assert all(alt["profile_safety_status"] == "not_evaluated" for alt in g["exploratory_alternatives"])


def test_v250_exploratory_mode_live_safety_crosscheck_pregnancy_allergy_and_ddi():
    # 1. Pregnant patient taking Metildopa (hypertension): spironolactone must be flagged caution_in_profile, CCB compatible_basic!
    res_preg = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metildopa"],
            "lang": "es",
            "profile": {"country_iso2": "CL", "age_band": "18-39", "sex": "female", "pregnant": True},
        },
    )
    assert res_preg.status_code == 200
    hta = next(g for g in res_preg.json()["clinical_guidelines"] if g["guideline_id"] == "hypertension_esc_2024")
    alts_hta = {a["option_id"]: a for a in hta["exploratory_alternatives"]}
    assert alts_hta["hta_alt_spironolactone_resistant"]["profile_safety_status"] == "caution_in_profile"
    assert any("embarazo" in n.lower() for n in alts_hta["hta_alt_spironolactone_resistant"]["profile_safety_notes_es"])
    assert alts_hta["hta_alt_ccb_monotherapy"]["profile_safety_status"] == "compatible_basic"
    assert alts_hta["hta_alt_pregnancy_labetalol"]["already_in_regimen"] is True

    # 2. Patient with penicillin allergy & Simvastatina on Pylera (H. pylori):
    #    - hp_alt_pcab_dual (Amoxicillin) must flag allergy!
    #    - hp_alt_concomitant_non_bismuth (Clarithromycin + Amoxicillin) must flag BOTH allergy & Simvastatin DDI!
    res_hp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Pylera", "Esomeprazol", "Simvastatina"],
            "lang": "es",
            "profile": {
                "country_iso2": "ES",
                "age_band": "40-64",
                "allergies": ["penicillin_betalactam"],
            },
        },
    )
    assert res_hp.status_code == 200
    hp = next(g for g in res_hp.json()["clinical_guidelines"] if g["guideline_id"] == "h_pylori_maastricht_vi")
    alts_hp = {a["option_id"]: a for a in hp["exploratory_alternatives"]}
    assert alts_hp["hp_alt_pcab_dual"]["profile_safety_status"] == "caution_in_profile"
    assert any("alergia" in n.lower() for n in alts_hp["hp_alt_pcab_dual"]["profile_safety_notes_es"])
    assert alts_hp["hp_alt_concomitant_non_bismuth"]["profile_safety_status"] == "caution_in_profile"
    assert any("interacción mayor" in n.lower() for n in alts_hp["hp_alt_concomitant_non_bismuth"]["profile_safety_notes_es"])


def test_v250_exploratory_marks_already_active_drug_in_user_query():
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Semaglutida", "Cetirizina", "Rosuvastatina"],
            "lang": "es",
            "profile": {"country_iso2": "CO", "age_band": "40-64"},
        },
    )
    assert res.status_code == 200
    ckd = next(g for g in res.json()["clinical_guidelines"] if g["guideline_id"] == "ckd_kdigo_2024")
    alts_ckd = {a["option_id"]: a for a in ckd["exploratory_alternatives"]}
    assert alts_ckd["ckd_alt_glp1_semaglutide"]["already_in_regimen"] is True
    assert alts_ckd["ckd_alt_glp1_semaglutide"]["profile_safety_status"] == "already_active"



def test_v252_all_exploratory_selectable_drugs_resolve_and_reanalyze_cleanly():
    """Every selectable_drugs chip across all 13 guidelines must resolve cleanly and re-analyze via /api/v1/analyze."""
    from app.data.drugs_es import find_local_combo, find_local_drug

    res = client.get("/api/v1/guidelines", params={"country_iso2": "CO", "include_local_delta": "true", "lang": "es"})
    assert res.status_code == 200
    guidelines = res.json()["guidelines"]
    assert len(guidelines) == 13

    total_chips = 0
    for g in guidelines:
        for alt in g["exploratory_alternatives"]:
            chips = alt.get("selectable_drugs") or []
            assert chips, f"Expected selectable_drugs on {alt['option_id']}"
            for ch in chips:
                total_chips += 1
                q = ch["query_value"]
                d, _ = find_local_drug(q)
                c = find_local_combo(q)
                assert d is not None or c is not None, f"Unresolvable exploratory selectable chip: {ch}"

    assert total_chips >= 75

    # End-to-end re-analysis simulation: Atorvastatina + Losartan -> integrate Ezetimiba & Amlodipino from exploratory mode!
    r1 = client.post(
        "/api/v1/analyze",
        json={"medications": ["Atorvastatina", "Losartán"], "use_live_apis": False},
    )
    assert r1.status_code == 200
    g_dys = next(g for g in r1.json()["clinical_guidelines"] if g["guideline_id"] == "dyslipidemia_esc_eas_2025")
    ez_alt = next(a for a in g_dys["exploratory_alternatives"] if "ezetimibe" in a["example_inns_en"])
    ez_chip = next(c for c in ez_alt["selectable_drugs"] if c["inn_en"] == "ezetimibe")
    assert ez_chip["query_value"].lower() == "ezetimiba"
    assert ez_chip["already_in_regimen"] is False

    # Re-analyze with Ezetimiba integrated into medications!
    r2 = client.post(
        "/api/v1/analyze",
        json={"medications": ["Atorvastatina", "Losartán", ez_chip["query_value"]], "use_live_apis": False},
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["unresolved_inputs"] == []
    assert "ezetimibe" in {x["drug"]["inn_en"] for x in d2["drugs"]}
    g_dys2 = next(g for g in d2["clinical_guidelines"] if g["guideline_id"] == "dyslipidemia_esc_eas_2025")
    ez_alt2 = next(a for a in g_dys2["exploratory_alternatives"] if "ezetimibe" in a["example_inns_en"])
    ez_chip2 = next(c for c in ez_alt2["selectable_drugs"] if c["inn_en"] == "ezetimibe")
    assert ez_chip2["already_in_regimen"] is True



def test_v255_contextual_exploratory_scoping_blocks_off_topic_ibp_aine_ssri_on_hiv():
    """Exact user bug: Lamivudina + Abacavir + Darunavir + Ritonavir MUST NEVER show PPIs, NSAIDs, Sertraline or TB Rifabutin in MBE."""
    res_hiv = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Lamivudina", "Abacavir", "Darunavir", "Ritonavir"],
            "chronic_medications": ["Abacavir"],
            "use_live_apis": False,
        },
    )
    assert res_hiv.status_code == 200
    guides = {g["guideline_id"]: g for g in res_hiv.json()["clinical_guidelines"]}

    # 1. PGx guideline card must show ONLY the Abacavir HLA-B*57:01 alternative (zero IBP, zero Paracetamol/AINE, zero Sertralina!)
    assert "pgx_cpic_fda_aemps" in guides
    pgx_ids = [a["option_id"] for a in guides["pgx_cpic_fda_aemps"]["exploratory_alternatives"]]
    assert pgx_ids == ["pgx_alt_abacavir_hla_b5701"], f"Off-topic PGx options leaked onto HIV case: {pgx_ids}"

    # 2. HIV/TB guideline card must show ONLY HIV options (resistance/INSTI, TDF/TAF backbone, NNRTI/PI) and ZERO TB Rifabutin!
    assert "hiv_tb_who_consolidated" in guides
    hiv_ids = [a["option_id"] for a in guides["hiv_tb_who_consolidated"]["exploratory_alternatives"]]
    assert "hiv_alt_insti_high_barrier" in hiv_ids
    assert "hiv_alt_backbone_tenofovir_vs_abacavir" in hiv_ids
    assert "hiv_alt_doravirine_efavirenz" in hiv_ids
    assert "tb_alt_rifabutin" not in hiv_ids

    # 3. Conversely, TB-only regimen (RHZE) shows ONLY Rifabutin (zero HIV antiretrovirals!)
    res_tb = client.post("/api/v1/analyze", json={"medications": ["RHZE"], "use_live_apis": False})
    assert res_tb.status_code == 200
    tb_g = next(g for g in res_tb.json()["clinical_guidelines"] if g["guideline_id"] == "hiv_tb_who_consolidated")
    assert [a["option_id"] for a in tb_g["exploratory_alternatives"]] == ["tb_alt_rifabutin"]

    # 4. Clopidogrel + Omeprazol shows ONLY gastroprotection CYP2C19 alternatives (Pantoprazol/Rabeprazol + Fexuprazán P-CAB; zero Abacavir, zero Analgesia, zero Sertralina!)
    res_clop = client.post("/api/v1/analyze", json={"medications": ["Clopidogrel", "Omeprazol"], "use_live_apis": False})
    assert res_clop.status_code == 200
    pgx_clop = next(g for g in res_clop.json()["clinical_guidelines"] if g["guideline_id"] == "pgx_cpic_fda_aemps")
    assert [a["option_id"] for a in pgx_clop["exploratory_alternatives"]] == [
        "pgx_alt_pantoprazole_clopidogrel",
        "pgx_alt_pcab_fexuprazan_clopidogrel",
    ]

    # 5. Gout-only regimen (Alopurinol, 45yo) shows ONLY Febuxostat in Ambulatory Core (zero Denosumab, zero Melatonin!)
    res_gout = client.post(
        "/api/v1/analyze",
        json={"medications": ["Alopurinol"], "profile": {"age_band": "40-64"}, "use_live_apis": False},
    )
    assert res_gout.status_code == 200
    amb_gout = next(g for g in res_gout.json()["clinical_guidelines"] if g["guideline_id"] == "ambulatory_thyroid_gout_geriatrics")
    assert [a["option_id"] for a in amb_gout["exploratory_alternatives"]] == ["amb_alt_febuxostat_gout"]


def test_v257_exploratory_linked_active_drugs_en_and_es_for_per_drug_filter():
    """v2.5.7: Every exploratory MBE alternative must expose exact linked_active_drugs_en/es for drug-by-drug filtering."""
    # 1. HIV regimen: Abacavir + Lamivudina + Darunavir + Ritonavir -> crisp separation NRTI backbone vs Anchor/Booster vs PGx Abacavir!
    res_hiv = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Lamivudina", "Abacavir", "Darunavir", "Ritonavir"],
            "profile": {"age_band": "40-64"},
            "use_live_apis": False,
        },
    )
    assert res_hiv.status_code == 200
    hiv_by_opt: dict[str, dict] = {}
    for g in res_hiv.json()["clinical_guidelines"]:
        for alt in g.get("exploratory_alternatives", []):
            hiv_by_opt[alt["option_id"]] = alt

    assert "pgx_alt_abacavir_hla_b5701" in hiv_by_opt
    assert hiv_by_opt["pgx_alt_abacavir_hla_b5701"]["linked_active_drugs_en"] == ["abacavir"]
    assert hiv_by_opt["pgx_alt_abacavir_hla_b5701"]["linked_active_drugs_es"] == ["Abacavir"]

    assert "hiv_alt_backbone_tenofovir_vs_abacavir" in hiv_by_opt
    assert set(hiv_by_opt["hiv_alt_backbone_tenofovir_vs_abacavir"]["linked_active_drugs_en"]) == {
        "lamivudine",
        "abacavir",
    }
    assert "darunavir" not in hiv_by_opt["hiv_alt_backbone_tenofovir_vs_abacavir"]["linked_active_drugs_en"]

    assert "hiv_alt_insti_high_barrier" in hiv_by_opt
    assert set(hiv_by_opt["hiv_alt_insti_high_barrier"]["linked_active_drugs_en"]) == {
        "darunavir",
        "ritonavir",
    }
    assert "abacavir" not in hiv_by_opt["hiv_alt_insti_high_barrier"]["linked_active_drugs_en"]

    # 2. Cardiometabolic multi-drug regimen: Atorvastatina + Losartán + Metformina -> each disease guideline links strictly to its drug!
    res_cm = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Atorvastatina", "Losartán", "Metformina"],
            "profile": {"age_band": "40-64"},
            "use_live_apis": False,
        },
    )
    assert res_cm.status_code == 200
    cm_guides = {g["guideline_id"]: g for g in res_cm.json()["clinical_guidelines"]}

    assert "dyslipidemia_esc_eas_2025" in cm_guides
    for alt in cm_guides["dyslipidemia_esc_eas_2025"]["exploratory_alternatives"]:
        assert alt["linked_active_drugs_en"] == ["atorvastatin"]
        assert alt["linked_active_drugs_es"] == ["Atorvastatina"]

    assert "hypertension_esc_2024" in cm_guides
    for alt in cm_guides["hypertension_esc_2024"]["exploratory_alternatives"]:
        assert alt["linked_active_drugs_en"] == ["losartan"]
        assert alt["linked_active_drugs_es"] == ["Losartán"]

    assert "diabetes_t2_ada_2026" in cm_guides
    for alt in cm_guides["diabetes_t2_ada_2026"]["exploratory_alternatives"]:
        assert alt["linked_active_drugs_en"] == ["metformin"]
        assert alt["linked_active_drugs_es"] == ["Metformina"]


def test_v258_family_comparator_selectable_query_values_resolve_locally():
    """v2.5.8: Same-family comparator options expose locally resolvable selectable_query_values for re-analysis."""
    from app.data.drugs_es import find_local_drug

    # 1. Clopidogrel + Omeprazol -> PPI comparator with clean Pantoprazol, Rabeprazol, Famotidina, Fexuprazán
    res_ppi = client.post(
        "/api/v1/analyze",
        json={"medications": ["Clopidogrel", "Omeprazol"], "profile": {"age_band": "40-64"}, "use_live_apis": False},
    )
    assert res_ppi.status_code == 200
    ppi_comp = next(c for c in res_ppi.json()["family_comparisons"] if c["family_id"] == "family_gastroprotection")
    assert ppi_comp["trigger_drug_en"] == "omeprazole"
    opts_by_inn = {o["inn_en"]: o for o in ppi_comp["options"]}
    assert opts_by_inn["pantoprazole"]["selectable_query_values"] == ["Pantoprazol"]
    assert opts_by_inn["fexuprazan"]["selectable_query_values"] == ["Fexuprazán"]

    # 2. Triple Whammy (Losartán + Hidroclorotiazida + Ibuprofeno) -> NSAID comparator: Paracetamol selectable, topical gel NOT selectable
    res_nsaid = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Losartán", "Hidroclorotiazida", "Ibuprofeno"],
            "profile": {"age_band": "65-79"},
            "use_live_apis": False,
        },
    )
    assert res_nsaid.status_code == 200
    nsaid_comp = next(c for c in res_nsaid.json()["family_comparisons"] if c["family_id"] == "family_analgesics")
    nsaid_by_inn = {o["inn_en"]: o for o in nsaid_comp["options"]}
    assert nsaid_by_inn["acetaminophen"]["selectable_query_values"] == ["Paracetamol"]
    assert nsaid_by_inn["topical_nsaid"]["selectable_query_values"] == []

    # 3. Antihistamines in older adult (Hidroxicina) -> dual option "Cetirizina / Levocetirizina" splits cleanly into 2 resolvable drugs!
    res_ah = client.post(
        "/api/v1/analyze",
        json={"medications": ["Hidroxicina"], "profile": {"age_band": "65-79"}, "use_live_apis": False},
    )
    assert res_ah.status_code == 200
    ah_comp = next(c for c in res_ah.json()["family_comparisons"] if c["family_id"] == "family_antihistamines")
    ah_by_inn = {o["inn_en"]: o for o in ah_comp["options"]}
    assert ah_by_inn["cetirizine"]["selectable_query_values"] == ["Cetirizina", "Levocetirizina"]

    # 4. Every selectable_query_value across all 3 scenarios resolves 100% locally in catalog (ZERO unresolved inputs!)
    for payload in (res_ppi.json(), res_nsaid.json(), res_ah.json()):
        for comp in payload["family_comparisons"]:
            for opt in comp["options"]:
                for q in opt["selectable_query_values"]:
                    hit, _ = find_local_drug(q)
                    assert hit is not None, f"Unresolvable family comparator query value: {q}"


def test_v2510_clopidogrel_omeprazole_surfaces_fexuprazan_mechanism_and_mbe():
    """v2.5.10: Clopidogrel + Omeprazol must expose therapeutic_function_es + mechanism_of_action_es (including Fexuprazán P-CAB) in family_comparisons AND MBE."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Losartán", "Clopidogrel", "Omeprazol"],
            "profile": {"age_band": "40-64"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    # 1. Family comparator exposes Fexuprazán P-CAB with explicit therapeutic function & mechanism of action (no CYP2C19 clash)
    gastro_comp = next(c for c in body["family_comparisons"] if c["family_id"] == "family_gastroprotection")
    assert "Supresión ácida" in gastro_comp["therapeutic_function_es"]
    fexu = next(o for o in gastro_comp["options"] if o["inn_en"] == "fexuprazan")
    assert fexu["has_cyp_clash"] is False
    assert "P-CAB" in fexu["mechanism_of_action_es"]
    assert "CYP2C19" in fexu["mechanism_of_action_es"]
    assert fexu["therapeutic_function_es"] == gastro_comp["therapeutic_function_es"]

    # 2. Exploratory MBE under PGx also includes Fexuprazán P-CAB cleanly linked to Clopidogrel
    pgx_guide = next(g for g in body["clinical_guidelines"] if g["guideline_id"] == "pgx_cpic_fda_aemps")
    opt_ids = [a["option_id"] for a in pgx_guide["exploratory_alternatives"]]
    assert "pgx_alt_pantoprazole_clopidogrel" in opt_ids
    assert "pgx_alt_pcab_fexuprazan_clopidogrel" in opt_ids
    fexu_mbe = next(a for a in pgx_guide["exploratory_alternatives"] if a["option_id"] == "pgx_alt_pcab_fexuprazan_clopidogrel")
    assert fexu_mbe["linked_active_drugs_en"] == ["clopidogrel"]
    assert [sd["query_value"] for sd in fexu_mbe["selectable_drugs"]] == ["Fexuprazán"]
