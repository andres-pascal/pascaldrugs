"""v2.4.0: Language Purity (ES), Zero False-Positive Guidelines (13th ARIA/EAACI),
Drug-to-Guideline Match Matrix with Official Grades, Treatment Line Ladders & Local Delta Default.
"""

import json
import re

import pytest
from fastapi.testclient import TestClient

from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES, GUIDELINE_ENRICHMENT
from app.data.guidelines_catalog import INTERNATIONAL_GUIDELINES
from app.main import app

client = TestClient(app)

FORBIDDEN_ES_LEAK_PATTERNS = re.compile(
    r"(excluded from active|inhibidor strong|inhibidor moderate|sustrato sensitive|"
    r"inductor strong|\(pharmacokinetic\)|\(pharmacodynamic\)|'European'|'East Asian'|"
    r"'Sub-Saharan African'|'Central/South Asian'|ADR URGENTE|ni OTC|"
    r"Acesso gratuito|Comparticipação|Hypertension in Adults|High Blood Pressure Guideline|"
    r"Type 2 Diabetes in Adults)",
    re.IGNORECASE,
)

FORBIDDEN_CLEAN_ROOM_SOURCES = re.compile(
    r"\b(DDInter|Liverpool|Beers Criteria|CredibleMeds|DPWG|ClinPGx|PharmGKB)\b",
    re.IGNORECASE,
)


def test_v240_cetirizine_semaglutide_rosuvastatin_zero_false_positives_and_exact_matches():
    """Exact regression test for user query: Cetirizina must match ARIA/EAACI (NEVER GINA Asthma or GOLD COPD)."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Semaglutida", "Cetirizina", "Rosuvastatina"],
            "lang": "es",
            "profile": {"country_iso2": "CO", "age_band": "40-64"},
        },
    )
    assert res.status_code == 200
    body = res.json()

    # 1. Guidelines: zero false positives, zero orphan cards without drugs/profile reason, active CO local delta
    guide_ids = [g["guideline_id"] for g in body["clinical_guidelines"]]
    assert "asthma_gina_2025" not in guide_ids
    assert "copd_gold_2025" not in guide_ids
    assert "allergic_rhinitis_urticaria_aria" in guide_ids
    assert "dyslipidemia_esc_eas_2025" in guide_ids
    assert "diabetes_t2_ada_2026" in guide_ids
    assert "ckd_kdigo_2024" in guide_ids

    for g in body["clinical_guidelines"]:
        assert len(g["matched_drugs_es"]) > 0, f"Orphan guideline without drug: {g['guideline_id']}"
        assert g["match_reason_es"], f"Missing match_reason_es on {g['guideline_id']}"
        assert len(g["treatment_lines"]) >= 2, f"Missing treatment_lines on {g['guideline_id']}"
        assert g["patient_plain_summary_es"]
        assert len(g["patient_questions_es"]) == 3
        assert g["local_delta"] is not None, f"Local delta must be active by default on {g['guideline_id']}"
        assert g["local_delta"]["country_iso2"] == "CO"

    # 2. Drug-to-Guideline Match Matrix
    matches = {m["drug_inn_en"]: m for m in body["drug_guideline_matches"]}
    assert set(matches.keys()) == {"semaglutide", "cetirizine", "rosuvastatin"}

    assert matches["rosuvastatin"]["matched"] is True
    assert "Clase I" in matches["rosuvastatin"]["recommendation_grade_es"]
    assert "1.ª línea" in matches["rosuvastatin"]["treatment_line_label_es"]

    assert matches["semaglutide"]["matched"] is True
    assert "Grado A" in matches["semaglutide"]["recommendation_grade_es"]
    assert len(matches["semaglutide"]["secondary_matches_es"]) >= 1

    assert matches["cetirizine"]["matched"] is True
    assert matches["cetirizine"]["guideline_id"] == "allergic_rhinitis_urticaria_aria"
    assert "GRADE" in matches["cetirizine"]["recommendation_grade_es"]
    assert "1.ª línea" in matches["cetirizine"]["treatment_line_label_es"]


def test_v240_amoxicillin_never_falsely_triggers_hiv_tb_and_supplement_honest_no_match():
    """Amoxicillin must NOT trigger HIV/TB; supplements must report honest no-guideline status."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Amoxicilina", "Biotina (Vitamina B7 · Suplemento)"],
            "lang": "es",
            "profile": {"country_iso2": "CL", "age_band": "18-39"},
        },
    )
    assert res.status_code == 200
    body = res.json()

    guide_ids = [g["guideline_id"] for g in body["clinical_guidelines"]]
    assert "common_infections_who_aware_idsa" in guide_ids
    assert "hiv_tb_who_consolidated" not in guide_ids

    matches = {m["drug_inn_en"]: m for m in body["drug_guideline_matches"]}
    assert matches["amoxicillin"]["matched"] is True
    assert matches["biotin"]["matched"] is False
    assert matches["biotin"]["treatment_line_code"] == "no_guideline_match"


def test_v240_quick_monograph_includes_guideline_position_and_grade():
    res = client.get("/api/v1/drugs/monograph?q=cetirizina&lang=es&country_iso2=CO")
    assert res.status_code == 200
    data = res.json()
    assert len(data["guideline_matches"]) == 1
    gm = data["guideline_matches"][0]
    assert gm["matched"] is True
    assert gm["guideline_id"] == "allergic_rhinitis_urticaria_aria"
    assert "GRADE" in gm["recommendation_grade_es"]


@pytest.mark.parametrize("country_iso2", ["ES", "CL", "CO", "MX", "BR", "PT", "GB", "US", "JP", "ZA"])
def test_v240_spanish_language_purity_across_countries_paused_drugs_and_strong_ddis(country_iso2: str):
    """Permanent automated guardrail preventing English/Portuguese leaks in lang='es' API responses."""
    g_res = client.get(f"/api/v1/guidelines?country_iso2={country_iso2}&include_local_delta=true&lang=es")
    assert g_res.status_code == 200
    g_raw = json.dumps(g_res.json(), ensure_ascii=False)
    m_g = FORBIDDEN_ES_LEAK_PATTERNS.search(g_raw)
    assert m_g is None, f"Language leak in /guidelines (ES, {country_iso2}): {m_g.group(0)}"

    a_res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Claritromicina", "Simvastatina", "Levotiroxina", "Arándano rojo"],
            "medication_entries": [
                {"name": "Claritromicina", "status": "new_rx", "treatment_stage": "to_start"},
                {"name": "Simvastatina", "status": "chronic", "treatment_stage": "paused_md"},
                {"name": "Levotiroxina", "status": "chronic", "treatment_stage": "chronic_months"},
                {"name": "Arándano rojo", "status": "otc_supplement", "treatment_stage": "prn_otc"},
            ],
            "lang": "es",
            "profile": {"country_iso2": country_iso2, "age_band": "65-79"},
        },
    )
    assert a_res.status_code == 200
    a_raw = json.dumps(a_res.json(), ensure_ascii=False)
    m_a = FORBIDDEN_ES_LEAK_PATTERNS.search(a_raw)
    assert m_a is None, f"Language leak in /analyze (ES, {country_iso2}): {m_a.group(0)}"
    m_cr = FORBIDDEN_CLEAN_ROOM_SOURCES.search(a_raw)
    assert m_cr is None, f"Clean-room violation in /analyze: {m_cr.group(0)}"


def test_v240_all_13_guidelines_have_enrichment_and_clean_room_compliance():
    assert len(INTERNATIONAL_GUIDELINES) >= 13
    for g in INTERNATIONAL_GUIDELINES:
        assert g.guideline_id in GUIDELINE_ENRICHMENT, f"Missing enrichment for {g.guideline_id}"
        enr = GUIDELINE_ENRICHMENT[g.guideline_id]
        assert len(enr.treatment_lines) >= 2
        assert enr.patient_plain_summary_es
        assert len(enr.patient_questions_es) == 3
        blob = json.dumps(
            {
                "lines": [s.summary_es for s in enr.treatment_lines],
                "pref": enr.preferred_combinations_es,
                "avoid": enr.avoid_combinations_es,
                "goals": enr.reference_goals_es,
                "patient": enr.patient_plain_summary_es,
            },
            ensure_ascii=False,
        )
        assert not FORBIDDEN_CLEAN_ROOM_SOURCES.search(blob), f"Clean-room leak in {g.guideline_id}"

    assert len(DRUG_GUIDELINE_ROLES) >= 120
    for inn, role in DRUG_GUIDELINE_ROLES.items():
        assert role.recommendation_grade_es
        assert role.grade_system_note_es
        assert not FORBIDDEN_CLEAN_ROOM_SOURCES.search(
            f"{role.guideline_short_es} {role.clinical_rationale_es} {role.patient_plain_es}"
        ), f"Clean-room leak in role {inn}"
