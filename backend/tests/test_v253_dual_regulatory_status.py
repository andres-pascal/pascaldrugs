"""v2.5.3: Dual Regulatory Status (Registered Pharmaceutical Medication vs. Dietary Supplement, e.g. Vigisom vs. Melatonina)."""

import pytest
from fastapi.testclient import TestClient

from app.data.supplements_catalog import DUAL_STATUS_REGULATORY_PROFILES
from app.main import app

client = TestClient(app)


@pytest.mark.parametrize(
    "rx_brand,expected_inn",
    [
        ("Vigisom", "melatonin"),
        ("Circadin", "melatonin"),
        ("Slenyto", "melatonin"),
        ("Vascepa", "omega 3"),
        ("Omacor", "omega 3"),
        ("Epidiolex", "cannabidiol"),
        ("Hidroferol", "vitamin d"),
        ("Tardyferon", "ferrous sulfate"),
        ("Acfol", "folic acid"),
        ("Optovite B12", "vitamin b12"),
        ("Slow-K", "potassium chloride"),
        ("Mastical", "calcium carbonate"),
        ("Konakion", "vitamin k"),
        ("Tebokan", "ginkgo biloba"),
        ("Xicil", "glucosamine"),
        ("Laif 900", "st johns wort"),
    ],
)
def test_v253_registered_pharma_brands_classify_as_medication_not_supplement(rx_brand: str, expected_inn: str):
    # 1. Search under 'medication' returns it as medication (dual_regulatory_status=True)
    r_med = client.get("/api/v1/drugs/search", params={"q": rx_brand, "category": "medication", "limit": 5})
    assert r_med.status_code == 200
    items = r_med.json()
    assert items, f"Expected registered medication '{rx_brand}' under category=medication"
    hit = next((i for i in items if i["inn_en"] == expected_inn), None)
    assert hit is not None, f"Expected inn={expected_inn} for '{rx_brand}', got {items}"
    assert hit["product_category"] == "medication"
    assert hit["dual_regulatory_status"] is True
    assert hit["preferred_add_value"]

    # 2. Search under 'supplement' does NOT misclassify a registered pharma brand as supplement
    r_supp = client.get("/api/v1/drugs/search", params={"q": rx_brand, "category": "supplement", "limit": 5})
    assert r_supp.status_code == 200
    assert not any(i["inn_en"] == expected_inn for i in r_supp.json())

    # 3. Quick monograph classifies it as medication without false "NOT a medication" disclaimer
    r_mono = client.get("/api/v1/drugs/monograph", params={"q": rx_brand, "lang": "es"})
    assert r_mono.status_code == 200
    mono = r_mono.json()
    assert mono["inn_en"] == expected_inn
    assert mono["product_category"] == "medication"
    assert mono["dual_regulatory_status"] is True
    assert mono["supplement_disclaimer"] is None
    assert mono["regulatory_status_note_es"]
    assert mono["rx_brand_examples"]


def test_v253_generic_melatonin_shows_both_presentations_in_all_and_separates_by_filter():
    # In 'all', searching "melatonina" surfaces BOTH supplement and registered medication options!
    r_all = client.get("/api/v1/drugs/search", params={"q": "melatonina", "category": "all", "limit": 5})
    assert r_all.status_code == 200
    mel_items = [i for i in r_all.json() if i["inn_en"] == "melatonin"]
    assert len(mel_items) == 2
    cats = {i["product_category"] for i in mel_items}
    assert cats == {"supplement", "medication"}
    assert all(i["dual_regulatory_status"] is True for i in mel_items)

    # Under 'medication' -> Vigisom/Circadin registered LP form
    r_med = client.get("/api/v1/drugs/search", params={"q": "melatonina", "category": "medication", "limit": 5})
    assert r_med.status_code == 200
    assert any(i["inn_en"] == "melatonin" and i["product_category"] == "medication" for i in r_med.json())

    # Under 'supplement' -> Melatonina (Suplemento) with dual_regulatory_status=True
    r_sup = client.get("/api/v1/drugs/search", params={"q": "melatonina", "category": "supplement", "limit": 5})
    assert r_sup.status_code == 200
    assert any(i["inn_en"] == "melatonin" and i["product_category"] == "supplement" for i in r_sup.json())

    # Pure supplements (e.g. Biotina, Colageno) MUST stay strictly out of 'medication' filter!
    r_bio = client.get("/api/v1/drugs/search", params={"q": "biotina", "category": "medication", "limit": 5})
    assert r_bio.status_code == 200
    assert not any(i["inn_en"] == "biotin" for i in r_bio.json())


def test_v253_analyze_vigisom_vs_melatonin_interactions_and_hidden_duplicate():
    # 1. Vigisom + Fluvoxamina -> Vigisom is medication (NOT supplement), STILL catches CYP1A2 DDI!
    r_rx = client.post(
        "/api/v1/analyze",
        json={"medications": ["Vigisom", "Fluvoxamina"], "use_live_apis": False},
    )
    assert r_rx.status_code == 200
    d_rx = r_rx.json()
    mel_rx = next(x["drug"] for x in d_rx["drugs"] if x["drug"]["inn_en"] == "melatonin")
    assert mel_rx["product_category"] == "medication"
    assert mel_rx["dual_regulatory_status"] is True
    assert "suplemento" not in mel_rx["inn_es"].lower()
    assert any("cyp1a2" in i["title_es"].lower() for i in d_rx["interactions"])

    # 2. Melatonina + Fluvoxamina -> Melatonina is supplement (dual_regulatory_status=True), STILL catches CYP1A2 DDI!
    r_sup = client.post(
        "/api/v1/analyze",
        json={"medications": ["Melatonina", "Fluvoxamina"], "use_live_apis": False},
    )
    assert r_sup.status_code == 200
    d_sup = r_sup.json()
    mel_sup = next(x["drug"] for x in d_sup["drugs"] if x["drug"]["inn_en"] == "melatonin")
    assert mel_sup["product_category"] == "supplement"
    assert mel_sup["dual_regulatory_status"] is True
    assert any("cyp1a2" in i["title_es"].lower() for i in d_sup["interactions"])

    # 3. Vigisom + Melatonina together -> catches HIDDEN DUPLICATE active ingredient!
    r_dup = client.post(
        "/api/v1/analyze",
        json={"medications": ["Vigisom", "Melatonina"], "use_live_apis": False},
    )
    assert r_dup.status_code == 200
    d_dup = r_dup.json()
    assert any(dup["inn_en"] == "melatonin" for dup in d_dup["duplicate_alerts"])

    # 4. All 13 dual-status profiles are exposed cleanly
    assert len(DUAL_STATUS_REGULATORY_PROFILES) == 13
