"""v2.24.0 Tests for Multi-Medication Medical Prescription & Pharmacy Receipt OCR Matcher."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_pharmacy_receipt_strips_prices_quantities_pack_counts_and_matches_all_drugs():
    receipt_text = (
        "FARMACIAS CRUZ VERDE\n"
        "BOLETA ELECTRONICA N 00482911\n"
        "1 X LOSARTAN 50MG COMP X30 $4.990\n"
        "2 X METFORMINA 850 MG C/60 $6.490\n"
        "1 X OMEPRAZOL 20 MG CAPS X30 $3.200\n"
        "SUBTOTAL $14.680\n"
        "IVA 19% $2.789\n"
        "TOTAL A PAGAR $14.680\n"
        "TARJETA DEBITO TRANSBANK"
    )
    res = client.post(
        "/api/v1/drugs/match-box-text",
        json={"raw_text": receipt_text, "country_iso2": "CL", "lang": "es"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["document_kind_detected"] == "receipt"
    inns = [m["inn_en"] for m in body["matches"]]
    assert inns == ["losartan", "metformin", "omeprazole"]
    doses = {m["inn_en"]: m["detected_dose_text"] for m in body["matches"]}
    assert doses["losartan"] == "50MG"
    assert doses["metformin"] == "850 MG"
    assert doses["omeprazole"] == "20 MG"


def test_prescription_extracts_slash_combo_dose_and_frequencies():
    rx_text = (
        "RECETA MEDICA\n"
        "1. Janumet 50/850 mg - tomar c/12h con comidas\n"
        "2. Metotrexato 10 mg - diario\n"
        "3. Eutirox 75 mcg - en ayunas\n"
        "4. Atorvastatina 20 mg - en la noche"
    )
    res = client.post(
        "/api/v1/drugs/match-box-text",
        json={"raw_text": rx_text, "country_iso2": "CL", "lang": "es", "document_kind": "prescription"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["document_kind_detected"] == "prescription"
    by_inn = {m["inn_en"]: m for m in body["matches"]}
    assert "janumet (sitagliptina + metformina)" in by_inn or any("janumet" in k for k in by_inn)
    jan_item = next(m for m in body["matches"] if "janumet" in m["inn_en"])
    assert jan_item["detected_dose_text"] == "50/850 mg"
    assert jan_item["detected_frequency_text"] and "12" in jan_item["detected_frequency_text"]

    assert by_inn["methotrexate"]["detected_dose_text"] == "10 mg"
    assert by_inn["methotrexate"]["detected_frequency_text"].lower() == "diario"
    assert by_inn["levothyroxine"]["detected_dose_text"] == "75 mcg"
    assert "ayunas" in (by_inn["levothyroxine"]["detected_frequency_text"] or "").lower()


def test_combo_plus_ingredient_deduplication_on_same_line_and_box():
    # Exforge line explicitly spelling its ingredients MUST NOT duplicate valsartan & amlodipine!
    rx_text = (
        "Exforge (Valsartán + Amlodipino) 160/5 mg - 1 vez al día\n"
        "Omeprazol 20 mg - en ayunas"
    )
    res = client.post(
        "/api/v1/drugs/match-box-text",
        json={"raw_text": rx_text, "country_iso2": "CL", "lang": "es"},
    )
    assert res.status_code == 200
    matches = res.json()["matches"]
    inns = [m["inn_en"] for m in matches]
    assert len(matches) == 2, f"Expected combo + omeprazole without duplicate ingredients, got {inns}"
    assert any("exforge" in i for i in inns)
    assert "omeprazole" in inns
    assert "valsartan" not in inns and "amlodipine" not in inns


def test_single_combo_box_dorflex_suppresses_individual_ingredients():
    box_text = "SANOFI\nDORFLEX\ndipirona monoidratada 300 mg\ncitrato de orfenadrina 35 mg"
    res = client.post(
        "/api/v1/drugs/match-box-text",
        json={"raw_text": box_text, "country_iso2": "BR", "lang": "pt"},
    )
    assert res.status_code == 200
    matches = res.json()["matches"]
    assert len(matches) == 1
    assert "dorflex" in matches[0]["inn_en"]
    assert matches[0]["detected_dose_text"] == "300 mg"
