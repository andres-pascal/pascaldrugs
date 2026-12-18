"""End-to-end tests for v2.23.0 Data Confidence, PGx Origin Certainty & Optimal Confirmatory Pathway."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_allopurinol_tellmegen_hla_b5801_low_certainty_and_4digit_hla_vs_wgs():
    """Real-world user case: Alopurinol + HLA-B*58:01 tag SNP from tellmeGen -> low certainty, 4-digit HLA typing (2-5d), NO WGS."""
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Alopurinol"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {
                        "gene": "HLA-B*58:01",
                        "phenotype": "POS",
                        "diplotype": "Tag SNP +",
                        "source_context": "dtc_raw_array",
                        "assay_modality": "dtc_genotyping_array",
                        "used_proxy_tag": True,
                    }
                ],
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    pgx = next(p for p in body["drugs"][0]["pgx_findings"] if p["gene"] == "HLA-B*58:01")
    cp = pgx["confidence_profile"]
    assert cp is not None
    assert cp["certainty_band"] == "low_exploratory_marker"
    assert cp["testing_guidance_code"] == "targeted_clinical_test_preferred"
    assert cp["is_current_data_adequate"] is False
    assert "4 dígitos" in cp["targeted_test_name_es"]
    assert "2–5 días" in cp["typical_tat_es"]
    assert "no se recomienda un wgs" in cp["wgs_comparison_verdict_es"].lower()
    assert cp["patient_three_questions"]["traffic_tone"] == "amber"
    assert "wgs" in cp["patient_three_questions"]["q3_targeted_vs_wgs_es"].lower()

    # Monitoring orders MUST contain the exact 4-digit HLA confirmatory test instead of a generic label
    order_names = [m["test_name_es"] for m in body["monitoring_orders"]]
    assert any("Tipificación HLA-B*58:01 de alta resolución" in n for n in order_names), order_names

    # Global data confidence MUST reflect unconfirmed PGx
    dc = body["data_confidence"]
    assert dc is not None
    assert dc["overall_band"] == "limited_unconfirmed_inputs"
    assert dc["pgx_profile_status"] == "exploratory_raw_present"


def test_common_snp_dtc_vs_qc_flag_downgrade_on_cyp2c19():
    """High-MAF SNP (CYP2C19*2/*2) cleanly called -> moderate_technical_unconfirmed; borderline QC -> low_exploratory_marker."""
    resp_clean = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Escitalopram"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {
                        "gene": "CYP2C19",
                        "phenotype": "PM",
                        "diplotype": "*2/*2",
                        "source_context": "dtc_raw_array",
                        "assay_modality": "dtc_genotyping_array",
                    }
                ],
            },
        },
    )
    assert resp_clean.status_code == 200
    cp_clean = resp_clean.json()["drugs"][0]["pgx_findings"][0]["confidence_profile"]
    assert cp_clean["certainty_band"] == "moderate_technical_unconfirmed"

    resp_borderline = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Escitalopram"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {
                        "gene": "CYP2C19",
                        "phenotype": "PM",
                        "diplotype": "*2/*2",
                        "source_context": "vcf_wes_local",
                        "assay_modality": "clinical_wes_vcf",
                        "qc_borderline_depth_or_gq": True,
                    }
                ],
            },
        },
    )
    assert resp_borderline.status_code == 200
    cp_low = resp_borderline.json()["drugs"][0]["pgx_findings"][0]["confidence_profile"]
    assert cp_low["certainty_band"] == "low_exploratory_marker"
    assert any("calidad de lectura" in m.lower() for m in cp_low["certainty_modifiers_es"])


def test_chronic_warfarin_biomarker_sufficiency_and_cyp4f2_rm_accepted():
    """Chronic stable Warfarin -> INR clinical monitoring suffices; CYP4F2 RM accepted without silent drop."""
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Warfarina"],
            "chronic_medications": ["Warfarina"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {
                        "gene": "CYP4F2",
                        "phenotype": "RM",
                        "diplotype": "*3/*3",
                        "source_context": "dtc_raw_array",
                        "assay_modality": "dtc_genotyping_array",
                    }
                ],
            },
        },
    )
    assert resp.status_code == 200
    pgx_list = resp.json()["drugs"][0]["pgx_findings"]
    cyp4f2 = next((p for p in pgx_list if p["gene"] == "CYP4F2"), None)
    assert cyp4f2 is not None
    assert cyp4f2["known_phenotype"] == "RM"
    assert cyp4f2["confidence_profile"]["is_current_data_adequate"] is True
    assert cyp4f2["confidence_profile"]["testing_guidance_code"] == "current_data_sufficient"
    assert cyp4f2["confidence_profile"]["patient_three_questions"]["traffic_tone"] == "green"


def test_multigene_regimen_promotes_multigene_pgx_panel_option():
    """Regimen touching >=2 active CPIC genes promotes cost-effective multigene PGx panel option."""
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Clopidogrel", "Simvastatina", "Escitalopram"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CO",
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    all_pgx = [p for d in body["drugs"] for p in d["pgx_findings"]]
    slco = next(p for p in all_pgx if p["gene"] == "SLCO1B1")
    cp = slco["confidence_profile"]
    assert cp["testing_guidance_code"] == "multigene_pgx_panel_option"
    assert cp["multigene_panel_note_es"] is not None
    assert "multigen" in cp["multigene_panel_note_es"].lower()


def test_unspecified_renal_hepatic_never_triggers_false_ckd_alerts_but_surfaces_context_cue():
    """Selecting renal_status='unspecified' on older adult + Metformin MUST NOT fire CKD contraindication, but DOES show a context gap cue."""
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metformina", "Losartán"],
            "use_live_apis": False,
            "profile": {
                "age_band": "65-79",
                "country_iso2": "CL",
                "renal_status": "unspecified",
                "hepatic_status": "unspecified",
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    met = next(d for d in body["drugs"] if d["drug"]["inn_en"] == "metformin")
    assert met["pharmacovigilance"]["organ_function_alerts_es"] == []
    pos_met = next(p for p in body["posology_references"] if p["inn_en"] == "metformin")
    assert pos_met["is_contraindicated_in_profile"] is False

    dc = body["data_confidence"]
    assert dc["overall_band"] == "moderate_context_gaps"
    cue_ids = [c["cue_id"] for c in dc["missing_context_cues"]]
    assert "renal_unspecified" in cue_ids


def test_confidence_localization_en_and_pt_no_spanish_leak():
    """Verify native EN and PT localization for confidence_profile and data_confidence."""
    for lang, expected_band_kw, expected_lay_kw in [
        ("en", "Level 3", "Data needs confirmation"),
        ("pt", "Nível 3", "Dados a confirmar"),
    ]:
        resp = client.post(
            "/api/v1/analyze",
            json={
                "medications": ["Alopurinol"],
                "lang": lang,
                "use_live_apis": False,
                "profile": {
                    "age_band": "40-64",
                    "country_iso2": "US" if lang == "en" else "BR",
                    "known_genotypes": [
                        {
                            "gene": "HLA-B*58:01",
                            "phenotype": "POS",
                            "source_context": "dtc_raw_array",
                            "used_proxy_tag": True,
                        }
                    ],
                },
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        cp = body["drugs"][0]["pgx_findings"][0]["confidence_profile"]
        dc = body["data_confidence"]
        assert expected_band_kw in cp["certainty_label_pro_es"]
        assert expected_lay_kw in dc["headline_lay_es"]
        assert "no hace falta" not in cp["patient_three_questions"]["q3_targeted_vs_wgs_es"].lower()
