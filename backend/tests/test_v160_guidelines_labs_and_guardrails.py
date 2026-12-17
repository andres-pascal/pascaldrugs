"""v1.6.0 Clinical, Global Rebrand, Guidelines/Labs & Automated No-SaMD Regulatory CI Guardrails."""

import re

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.data.countries import COUNTRIES
from app.data.drugs_es import normalize_text
from app.data.guidelines_catalog import (
    INTERNATIONAL_GUIDELINES,
    LOCAL_GUIDELINE_DELTAS,
    REGIONAL_FALLBACK_DELTA,
    SUPPORTED_LOCAL_DELTA_COUNTRIES,
)
from app.data.lab_reference_catalog import LAB_EXAMS_CATALOG
from app.main import app


client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. Global Rebrand, Unicode NFD & 34-Country Expansion
# ---------------------------------------------------------------------------


def test_global_rebrand_version_and_34_countries():
    assert settings.app_name == "Concomitant Pascal API"
    assert settings.app_version.startswith("2.")
    assert len(COUNTRIES) == 34

    # Check newly added global countries
    for iso in ("PT", "GB", "CA", "AU", "FR", "DE", "IT", "PH", "ZA", "BR", "CL", "ES", "US"):
        assert iso in COUNTRIES, f"Missing expected country {iso}"

    res = client.get("/api/v1/health/ready")
    assert res.status_code == 200
    body = res.json()
    assert body["app"] == "Concomitant Pascal API"
    assert body["version"] == settings.app_version
    assert body["commercial_clean_cube"] is True


def test_unicode_nfd_normalization_multilingual_ready():
    assert normalize_text("Ação Sinvastatina Ção") == "acao sinvastatina cao"
    assert normalize_text("Metoprolol Straße Ômega-3") == "metoprolol strasse omega 3"
    assert normalize_text("Ácido Úrico / Levotiroxina") == "acido urico / levotiroxina"


# ---------------------------------------------------------------------------
# 2. International Clinical Guidelines (12) + On-Demand Local Country Deltas
# ---------------------------------------------------------------------------


def test_guidelines_endpoint_returns_12_international_and_local_deltas():
    res = client.get("/api/v1/guidelines?country_iso2=CL&include_local_delta=true")
    assert res.status_code == 200
    data = res.json()
    assert data["country_iso2"] == "CL"
    assert data["include_local_delta"] is True
    assert len(data["guidelines"]) >= 13
    assert len(data["supported_local_countries"]) == 34

    hta = next(g for g in data["guidelines"] if g["domain_code"] == "hypertension")
    assert hta["local_delta"] is not None
    assert "MINSAL" in hta["local_delta"]["authority_name_es"]
    assert "GES" in hta["local_delta"]["program_label_es"]


@pytest.mark.parametrize(
    "iso2,expected_token",
    [
        ("CL", "MINSAL"),
        ("ES", "GuíaSalud"),
        ("MX", "CENETEC"),
        ("CO", "MinSalud"),
        ("AR", "MSAL"),
        ("PE", "MINSA"),
        ("BR", "SUS"),
        ("PT", "DGS"),
        ("GB", "NICE"),
        ("US", "ACC"),
        ("EC", "HEARTS"),  # LATAM health system + OPS HEARTS
        ("AU", "PBS"),     # Unified 34-country system (PBS Australia / TGA)
    ],
)
def test_guidelines_local_deltas_and_fallbacks_all_jurisdictions(iso2: str, expected_token: str):
    res = client.get(f"/api/v1/guidelines?country_iso2={iso2}&domain=hypertension&include_local_delta=true")
    assert res.status_code == 200
    body = res.json()
    assert len(body["guidelines"]) == 1
    delta = body["guidelines"][0]["local_delta"]
    assert delta is not None
    combined = f"{delta['authority_name_es']} {delta['program_label_es']} {delta['formulary_alignment_es']}"
    assert expected_token in combined


def test_guidelines_international_only_mode_omits_local_delta():
    res = client.get("/api/v1/guidelines?country_iso2=ES&include_local_delta=false")
    assert res.status_code == 200
    body = res.json()
    assert len(body["guidelines"]) >= 13
    assert all(g["local_delta"] is None for g in body["guidelines"])


# ---------------------------------------------------------------------------
# 3. Dual-Lens No-SaMD Laboratory Reference Catalog (17 Biomarkers)
# ---------------------------------------------------------------------------


def test_lab_reference_catalog_returns_17_complete_dual_lens_exams():
    res = client.get("/api/v1/labs/reference")
    assert res.status_code == 200
    body = res.json()
    assert body["matched_only"] is False
    assert len(body["exams"]) >= 17
    assert "No-SaMD" in body["no_samd_notice_es"]

    for ex in body["exams"]:
        assert ex["one_sentence_es"].strip()
        assert ex["what_it_is_es"].strip()
        assert ex["what_it_is_not_es"].strip()
        assert len(ex["exam_day_prep_steps_es"]) >= 2
        assert ex["expected_timeline_es"].strip()
        assert ex["do_not_stop_reminder_es"].strip()
        assert len(ex["doctor_questions_es"]) == 3
        assert len(ex["reference_brackets"]) >= 3
        assert ex["reference_source_url"].startswith("https://")


def test_analyze_regimen_triggers_exact_labs_and_guidelines_levothyroxine_pylera_raas():
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["levotiroxina", "enalapril", "espironolactona", "pylera", "esomeprazol"],
            "profile": {"age_band": "40-64", "country_iso2": "CL"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    lab_ids = [x["exam_id"] for x in body["lab_exam_guides"]]
    assert "potassium" in lab_ids
    assert "egfr_creatinine" in lab_ids
    assert "tsh_ft4" in lab_ids
    assert "h_pylori_eradication_test" in lab_ids

    tsh = next(x for x in body["lab_exam_guides"] if x["exam_id"] == "tsh_ft4")
    assert tsh["hold_pill_until_after_draw"] is True
    assert "biotina" in " ".join(tsh["exam_day_prep_steps_es"]).lower()

    hp = next(x for x in body["lab_exam_guides"] if x["exam_id"] == "h_pylori_eradication_test")
    assert "14 días" in " ".join(hp["exam_day_prep_steps_es"]).lower()

    guide_ids = [g["guideline_id"] for g in body["clinical_guidelines"]]
    assert "h_pylori_maastricht_vi" in guide_ids
    assert "hypertension_esc_2024" in guide_ids


def test_analyze_narrow_ti_regimens_trigger_trough_hold_before_draw():
    for drug, expected_exam in [
        ("tacrolimus", "tacrolimus_trough"),
        ("litio", "lithium_trough"),
        ("digoxina", "digoxin_level"),
    ]:
        res = client.post(
            "/api/v1/analyze",
            json={"medications": [drug], "profile": {"country_iso2": "ES"}, "use_live_apis": False},
        )
        assert res.status_code == 200
        labs = res.json()["lab_exam_guides"]
        found = next((x for x in labs if x["exam_id"] == expected_exam), None)
        assert found is not None, f"{drug} should trigger {expected_exam}"
        assert found["hold_pill_until_after_draw"] is True
        assert found["hold_pill_instruction_es"]


def test_analyze_warfarin_and_metronidazole_triggers_inr_and_platelets():
    res = client.post(
        "/api/v1/analyze",
        json={"medications": ["warfarina", "metronidazol"], "use_live_apis": False},
    )
    assert res.status_code == 200
    lab_ids = [x["exam_id"] for x in res.json()["lab_exam_guides"]]
    assert "inr" in lab_ids
    assert "platelets" in lab_ids


def test_analyze_gout_and_statin_triggers_uric_acid_cpk_liver():
    res = client.post(
        "/api/v1/analyze",
        json={"medications": ["alopurinol", "colchicina", "atorvastatina"], "use_live_apis": False},
    )
    assert res.status_code == 200
    lab_ids = [x["exam_id"] for x in res.json()["lab_exam_guides"]]
    assert "uric_acid" in lab_ids
    assert "cpk" in lab_ids
    assert "liver_panel" in lab_ids


# ---------------------------------------------------------------------------
# 4. AUTOMATED REGULATORY CI GUARDRAILS (NO-SaMD + CLEAN-ROOM COPYRIGHT)
# ---------------------------------------------------------------------------


RESTRICTED_SOURCE_PATTERN = re.compile(
    r"\b(UpToDate|DynaMed|Lexicomp|Micromedex|Sanford|BNF|BNFc|Martindale|AHFS|Stockley|DrugBank|Medscape|Epocrates|ClinicalKey|DDInter|Liverpool|Beers|CredibleMeds|DPWG|ClinPGx|PharmGKB)\b",
    re.IGNORECASE,
)

FORBIDDEN_IMPERATIVE_SAMD_PATTERN = re.compile(
    r"(suspenda inmediatamente|suspende inmediatamente|reduzca su dosis a|administre \d+\s*mg|debe suspender|tome \d+\s*mg|prescriba \d+|indique \d+\s*mg|aumente a \d+)",
    re.IGNORECASE,
)

FORBIDDEN_NUMERIC_LAB_PARAM_PATTERN = re.compile(
    r"(lab_value|numeric_result|patient_egfr|patient_inr|patient_potassium|patient_k|patient_lab|creatinine_value|pdf_upload|ecg_upload)",
    re.IGNORECASE,
)


def _walk_schema_keys(obj) -> list[str]:
    keys: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.append(str(k))
            keys.extend(_walk_schema_keys(v))
    elif isinstance(obj, list):
        for item in obj:
            keys.extend(_walk_schema_keys(item))
    return keys


def test_ci_guardrail_openapi_has_zero_patient_numeric_lab_input_fields():
    """Strict FDA CDS (Jan 2026) & EU MDR MDCG 2019-11 Rev. 1 No-SaMD schema boundary."""
    schema = app.openapi()
    # Inspect all request schemas & path query/body parameters
    paths = schema.get("paths", {})
    all_keys: list[str] = []
    for path_item in paths.values():
        for op in path_item.values():
            if isinstance(op, dict):
                for param in op.get("parameters", []):
                    all_keys.append(str(param.get("name", "")))
    for comp_name, comp_body in schema.get("components", {}).get("schemas", {}).items():
        if comp_name.endswith("Request") or comp_name.endswith("Input") or comp_name.endswith("Item"):
            all_keys.extend(_walk_schema_keys(comp_body.get("properties", {})))

    violations = [k for k in all_keys if FORBIDDEN_NUMERIC_LAB_PARAM_PATTERN.search(k)]
    assert not violations, f"No-SaMD violation: numeric patient lab input fields detected: {violations}"


def test_ci_guardrail_guidelines_and_labs_copyright_clean_and_non_prescriptive():
    """Verify 100% original editorial synthesis, valid official URLs, zero restricted sources, zero imperative SaMD text."""
    assert len(INTERNATIONAL_GUIDELINES) >= 13
    assert len(SUPPORTED_LOCAL_DELTA_COUNTRIES) == 34
    assert len(LAB_EXAMS_CATALOG) >= 17

    texts_to_audit: list[tuple[str, str]] = []

    for g in INTERNATIONAL_GUIDELINES:
        assert g.official_source_url.startswith("https://"), f"{g.guideline_id} invalid URL"
        assert g.evidence_year >= 2022, f"{g.guideline_id} outdated evidence year"
        assert g.verbatim_text_allowed is False, f"{g.guideline_id} must disallow verbatim text copy"
        assert g.license_class in ("public_domain_cc0", "citation_only_original_synthesis")
        texts_to_audit.extend([
            (g.guideline_id, g.title_es),
            (g.guideline_id, g.organization),
            (g.guideline_id, g.first_line_summary_es),
            (g.guideline_id, " ".join(g.key_decision_anchors_es)),
            (g.guideline_id, " ".join(g.avoid_or_caution_es)),
            (g.guideline_id, " ".join(g.monitoring_anchors_es)),
        ])

    for iso, domain_map in LOCAL_GUIDELINE_DELTAS.items():
        for dom, d in domain_map.items():
            assert d.official_portal_url.startswith("https://"), f"{iso}/{dom} invalid portal URL"
            texts_to_audit.append((f"{iso}/{dom}", f"{d.authority_name_es} {d.program_label_es} {d.formulary_alignment_es} {' '.join(d.key_local_nuances_es)}"))

    for key, d in REGIONAL_FALLBACK_DELTA.items():
        assert d.official_portal_url.startswith("https://")
        texts_to_audit.append((f"fallback/{key}", f"{d.authority_name_es} {d.formulary_alignment_es} {' '.join(d.key_local_nuances_es)}"))

    for ex in LAB_EXAMS_CATALOG:
        assert ex.reference_source_url.startswith("https://"), f"{ex.exam_id} invalid URL"
        assert ex.evidence_year >= 2022
        texts_to_audit.append((
            ex.exam_id,
            " ".join([
                ex.title_clinical_es,
                ex.title_patient_es,
                ex.one_sentence_es,
                ex.what_it_is_es,
                ex.what_it_is_not_es,
                ex.hold_pill_instruction_es or "",
                " ".join(ex.exam_day_prep_steps_es),
                ex.expected_timeline_es,
                ex.do_not_stop_reminder_es,
                " ".join(ex.doctor_questions_es),
                " ".join(
                    f"{b.bracket_label_es} {b.clinical_meaning_es} {b.drug_considerations_es} {b.source_citation_es}"
                    for b in ex.reference_brackets
                ),
            ]),
        ))

    for source_id, text in texts_to_audit:
        m_src = RESTRICTED_SOURCE_PATTERN.search(text)
        assert not m_src, f"Clean-room violation in {source_id}: restricted source '{m_src.group(0)}'"
        m_imp = FORBIDDEN_IMPERATIVE_SAMD_PATTERN.search(text)
        assert not m_imp, f"No-SaMD imperative language violation in {source_id}: '{m_imp.group(0)}'"
