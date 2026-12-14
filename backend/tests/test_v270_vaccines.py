"""Comprehensive tests for v2.7.0 Dual-Lens Vaccines, Drug × Vaccine Safety, Allergies & Local Programs."""

import re

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_immunosuppressant_blocks_live_vaccines_and_suggests_rzv_and_mtx_timing():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metotrexato", "Prednisona", "Losartán"],
            "profile": {
                "age_band": "65-79",
                "country_iso2": "CL",
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    vg = data["vaccine_guidance"]
    assert vg is not None
    assert vg["has_summary_banner_alert"] is True
    assert vg["summary_banner_severity"] == "priority"

    alert_ids = {a["alert_id"] for a in vg["safety_alerts"]}
    assert "live_vaccine_contraindicated_immuno" in alert_ids
    assert "mtx_timing_optimization" in alert_ids

    by_id = {v["vaccine_id"]: v for v in vg["vaccines"]}
    # Live attenuated vaccines must be marked avoid_live
    assert by_id["mmr_srp_live"]["relevance_tier"] == "avoid_live"
    assert by_id["varicella_live"]["relevance_tier"] == "avoid_live"
    assert by_id["yellow_fever_live"]["relevance_tier"] == "avoid_live"

    # Inactivated/recombinant vaccines including RZV must be prioritized
    assert by_id["herpes_zoster_rzv"]["relevance_tier"] == "priority"
    assert by_id["herpes_zoster_rzv"]["vaccine_type"] == "inactivated_recombinant_mrna"
    assert by_id["influenza_inactivated"]["relevance_tier"] == "priority"
    assert by_id["pneumococcal_conjugate"]["relevance_tier"] == "priority"
    assert vg["local_program"]["country_iso2"] == "CL"
    assert "PNI" in vg["local_program"]["program_label_es"]


def test_anticoagulant_gives_im_pressure_guidance_and_vka_inr_check():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Warfarina", "Bisoprolol"],
            "profile": {
                "age_band": "65-79",
                "country_iso2": "ES",
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    vg = resp.json()["vaccine_guidance"]
    assert vg["has_summary_banner_alert"] is True
    anticoag_alerts = [a for a in vg["safety_alerts"] if a["alert_id"] == "anticoagulant_im_pressure"]
    assert len(anticoag_alerts) == 1
    assert "NO te impide vacunarte" in anticoag_alerts[0]["patient_message_es"]
    assert "INR" in anticoag_alerts[0]["clinical_message_es"]
    assert vg["local_program"]["country_iso2"] == "ES"


def test_pregnancy_prioritizes_maternal_vaccines_and_blocks_live_vaccines():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Levotiroxina"],
            "profile": {
                "age_band": "18-39",
                "sex": "female",
                "pregnant": True,
                "country_iso2": "AR",
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    vg = resp.json()["vaccine_guidance"]
    assert vg["has_summary_banner_alert"] is True
    alert_ids = {a["alert_id"] for a in vg["safety_alerts"]}
    assert "pregnancy_vaccine_shield" in alert_ids

    by_id = {v["vaccine_id"]: v for v in vg["vaccines"]}
    assert by_id["tdap_dtpa"]["relevance_tier"] == "priority"
    assert by_id["influenza_inactivated"]["relevance_tier"] == "priority"
    assert by_id["rsv_maternal_older"]["relevance_tier"] == "priority"
    assert by_id["mmr_srp_live"]["relevance_tier"] == "avoid_live"
    assert by_id["varicella_live"]["relevance_tier"] == "avoid_live"
    assert "MSAL" in vg["local_program"]["authority_name_es"]


def test_pediatric_sub_bands_and_aspirin_reye_plus_antipyretic_myth():
    # Infant 0-2 with paracetamol -> hexavalent + rotavirus present, antipyretic myth triggered, no high banner bloat
    resp_inf = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Paracetamol"],
            "profile": {
                "age_band": "0-17",
                "pediatric_sub_band": "0-2",
                "country_iso2": "CO",
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp_inf.status_code == 200
    vg_inf = resp_inf.json()["vaccine_guidance"]
    inf_ids = {v["vaccine_id"] for v in vg_inf["vaccines"]}
    assert "hexavalent_infant" in inf_ids
    assert "rotavirus_live" in inf_ids
    assert any(a["alert_id"] == "antipyretic_preventive_myth" for a in vg_inf["safety_alerts"])
    # Info-only preventive myth must NOT pollute Resumen banner
    assert vg_inf["has_summary_banner_alert"] is False

    # Adolescent 12-17 with aspirin -> Reye alert + HPV/Tdap prioritized, no infant hexavalent/rotavirus
    resp_adol = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Aspirina"],
            "profile": {
                "age_band": "0-17",
                "pediatric_sub_band": "12-17",
                "country_iso2": "CL",
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp_adol.status_code == 200
    vg_adol = resp_adol.json()["vaccine_guidance"]
    adol_ids = {v["vaccine_id"] for v in vg_adol["vaccines"]}
    assert "hexavalent_infant" not in adol_ids
    assert "rotavirus_live" not in adol_ids
    assert "hpv_vph" in adol_ids
    assert any(a["alert_id"] == "pediatric_aspirin_varicella_reye" for a in vg_adol["safety_alerts"])
    assert vg_adol["has_summary_banner_alert"] is True


def test_allergies_latex_and_penicillin_reassurance_plus_egg_myths():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metformina"],
            "profile": {
                "age_band": "40-64",
                "country_iso2": "MX",
                "allergies": ["latex", "penicillin_betalactam"],
            },
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    vg = resp.json()["vaccine_guidance"]
    alert_ids = {a["alert_id"] for a in vg["safety_alerts"]}
    assert "latex_allergy_vaccine_vials" in alert_ids
    assert "penicillin_allergy_vaccine_safe" in alert_ids

    allergy_by_id = {a["allergy_id"]: a for a in vg["allergy_matrix"]}
    assert allergy_by_id["egg_flu_mmr_myth"]["is_myth"] is True
    assert allergy_by_id["egg_yellow_fever_real"]["is_myth"] is False
    assert allergy_by_id["latex_real"]["matches_user_profile"] is True
    assert allergy_by_id["penicillin_myth"]["matches_user_profile"] is True
    # Diabetes risk inferred from metformin prioritizes Pneumococcal + HepB
    by_id = {v["vaccine_id"]: v for v in vg["vaccines"]}
    assert by_id["pneumococcal_conjugate"]["relevance_tier"] == "priority"
    assert by_id["hepatitis_b"]["relevance_tier"] == "priority"


def test_standalone_vaccines_catalog_endpoint_all_10_countries_and_clean_room():
    for iso in ("CL", "ES", "CO", "MX", "AR", "PE", "BR", "PT", "GB", "US"):
        r = client.get(f"/api/v1/vaccines/catalog?country_iso2={iso}&age_band=65-79&lang=es")
        assert r.status_code == 200
        payload = r.json()
        assert payload["local_program"]["country_iso2"] == iso
        assert len(payload["vaccines"]) >= 12
        assert len(payload["allergy_matrix"]) == 6
        assert len(payload["side_effects_guide"]) == 2
        # Clean-room check: zero restricted NC source names anywhere in payload
        raw_blob = str(payload)
        assert not re.search(
            r"DDInter|Liverpool|Beers Criteria|CredibleMeds|DPWG|ClinPGx|PharmGKB",
            raw_blob,
            flags=re.IGNORECASE,
        )

    # Regional fallback for a LATAM country without dedicated table (e.g. UY)
    r_fb = client.get("/api/v1/vaccines/catalog?country_iso2=UY&age_band=18-39&immunosuppressed=true&lang=es")
    assert r_fb.status_code == 200
    fb = r_fb.json()
    assert fb["local_program"]["country_iso2"] == "RL"
    assert any(a["alert_id"] == "live_vaccine_contraindicated_immuno" for a in fb["safety_alerts"])
