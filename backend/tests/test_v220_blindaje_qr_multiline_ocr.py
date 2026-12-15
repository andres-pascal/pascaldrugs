"""v2.2.0 Express: Multi-line prescription OCR, Apple 3.1.1 anti-steering, Capacitor CORS & version tests."""

from datetime import date

from fastapi.testclient import TestClient

from app.main import app
from app.services.pro_license import (
    generate_ed25519_keypair_b64,
    issue_pro_license_token,
    verify_pro_license_token,
)


client = TestClient(app)


def test_v220_multiline_prescription_matches_six_drugs_with_individual_doses():
    rx_text = (
        "RECETA MEDICA\n"
        "Losartán 50 mg - 1 comp cada mañana\n"
        "Metformina 850 mg - con almuerzo y cena\n"
        "Atorvastatina 20 mg - 1 comp en la noche\n"
        "Eutirox 50 mcg - en ayunas\n"
        "Omeprazol 20 mg - 30 min antes del desayuno\n"
        "Aspirina 100 mg - después del almuerzo"
    )
    res = client.post(
        "/api/v1/drugs/match-box-text",
        json={"raw_text": rx_text, "country_iso2": "CL", "lang": "es"},
    )
    assert res.status_code == 200
    body = res.json()
    matches = body["matches"]
    assert len(matches) == 6
    by_inn = {m["inn_en"]: m["detected_dose_text"] for m in matches}
    assert by_inn["losartan"] == "50 mg"
    assert by_inn["metformin"] == "850 mg"
    assert by_inn["atorvastatin"] == "20 mg"
    assert by_inn["levothyroxine"] == "50 mcg"
    assert by_inn["omeprazole"] == "20 mg"
    assert by_inn["aspirin"] == "100 mg"
    # Preserves prescription top-to-bottom order
    assert [m["inn_en"] for m in matches] == [
        "losartan",
        "metformin",
        "atorvastatin",
        "levothyroxine",
        "omeprazole",
        "aspirin",
    ]


def test_v220_multiline_prescription_never_cross_contaminates_missing_dose():
    rx_text = "Losartán 50 mg\nMetformina 850 mg\nAspirina"
    res = client.post(
        "/api/v1/drugs/match-box-text",
        json={"raw_text": rx_text, "country_iso2": "CL", "lang": "es"},
    )
    assert res.status_code == 200
    by_inn = {m["inn_en"]: m["detected_dose_text"] for m in res.json()["matches"]}
    assert by_inn["losartan"] == "50 mg"
    assert by_inn["metformin"] == "850 mg"
    assert by_inn["aspirin"] is None


def test_v220_single_box_multiline_inherits_strength_from_separate_line():
    single_box = "MERCK\nEutirox\n50 mcg\n50 comprimidos\nVía oral"
    res = client.post(
        "/api/v1/drugs/match-box-text",
        json={"raw_text": single_box, "country_iso2": "CL", "lang": "es"},
    )
    assert res.status_code == 200
    matches = res.json()["matches"]
    assert len(matches) == 1
    assert matches[0]["inn_en"] == "levothyroxine"
    assert matches[0]["detected_dose_text"] == "50 mcg"


def test_v220_expired_pro_license_contains_no_external_steering_url():
    priv_b64, pub_b64 = generate_ed25519_keypair_b64()
    token = issue_pro_license_token(
        private_key_b64=priv_b64,
        plan="pro_clinico",
        holder_hint="Dra. Demo",
        days_valid=365,
        issued_on=date(2024, 1, 1),
    )
    ver = verify_pro_license_token(token, public_key_b64=pub_b64, reference_date=date(2026, 12, 13))
    assert ver.valid is False
    assert "drugsconcomitant.com" not in ver.detail_es.lower()
    assert "/profesionales" not in ver.detail_es.lower()


def test_v220_cors_allows_capacitor_ios_and_android_origins():
    for origin in ("capacitor://localhost", "https://localhost"):
        res = client.options(
            "/api/v1/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        assert res.status_code in (200, 204)
        assert res.headers.get("access-control-allow-origin") == origin


def test_v220_health_reports_2_2_0():
    from app.config import settings

    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["version"] == settings.app_version
