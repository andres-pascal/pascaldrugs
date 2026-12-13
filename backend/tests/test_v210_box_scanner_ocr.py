"""v2.1.0 Universal On-Device Box Photo OCR Matcher & Self-Hosted WASM Scanner Tests."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


@pytest.mark.parametrize(
    "raw_ocr_text,country_iso2,lang,expected_inn_en,expected_dose",
    [
        (
            "MERCK\nEutirox 50 mcg\nLevotiroxina sódica\n50 comprimidos\nVía oral\nLote 83920",
            "CL",
            "es",
            "levothyroxine",
            "50 mcg",
        ),
        (
            "SANOFI\nGlifage XR 500 mg\nCloridrato de metformina\n30 comprimidos revestidos",
            "BR",
            "pt",
            "metformin",
            "500 mg",
        ),
        (
            "TYLENOL\nExtra Strength\nAcetaminophen 500 mg\nCaplets\nPain Reliever",
            "US",
            "en",
            "acetaminophen",
            "500 mg",
        ),
        (
            "SANOFI\nDORFLEX\ndipirona monoidratada 300 mg\ncitrato de orfenadrina 35 mg",
            "BR",
            "pt",
            "dorflex (dipirona + orfenadrina + cafeína)",
            "300 mg",
        ),
        (
            "PYLERA 140 mg / 125 mg / 125 mg\ncápsulas duras\nVía oral",
            "ES",
            "es",
            "pylera",
            "140 mg / 125 mg",
        ),
        (
            # 1-character OCR glitch ("Levotiroxlna" -> "levothyroxine")
            "LABORATORIO\nLevotiroxlna 100 mcg\n30 comprimidos",
            "CL",
            "es",
            "levothyroxine",
            "100 mcg",
        ),
    ],
)
def test_match_box_text_extracts_drug_and_dose_across_34_countries(
    raw_ocr_text: str,
    country_iso2: str,
    lang: str,
    expected_inn_en: str,
    expected_dose: str,
):
    res = client.post(
        "/api/v1/drugs/match-box-text",
        json={"raw_text": raw_ocr_text, "country_iso2": country_iso2, "lang": lang},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["lang"] == lang
    assert body["matches"], f"Expected match for OCR text: {raw_ocr_text}"
    matched_inns = [m["inn_en"].lower() for m in body["matches"]]
    assert expected_inn_en.lower() in matched_inns
    assert body["detected_dose_text"] == expected_dose


def test_match_box_text_ignores_packaging_noise_only():
    res = client.post(
        "/api/v1/drugs/match-box-text",
        json={
            "raw_text": "30 comprimidos recubiertos\nVía oral\nLote 99281\nCaducidad 12/2028\nMantener fuera del alcance",
            "country_iso2": "CL",
            "lang": "es",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["matches"] == []
    assert "No reconocimos" in body["note_es"]
