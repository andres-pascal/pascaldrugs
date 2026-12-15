"""v2.3.0: Differentiated Supplements/Vitamins Catalog (37), Supplement-Drug DDIs,
Quick 1-Drug/1-Supplement Monograph (Renal/Hepatic/Pregnancy/Lactation) & 100% DDI Citations."""

import re

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_v230_supplements_catalog_endpoint_is_differentiated_and_multilingual():
    for lang in ("es", "en", "pt"):
        res = client.get(f"/api/v1/supplements?lang={lang}")
        assert res.status_code == 200
        body = res.json()
        assert body["lang"] == lang
        assert body["total"] >= 41
        assert len(body["items"]) >= 41
        assert body["disclaimer"]
        inns = {it["inn_en"] for it in body["items"]}
        assert {"biotin", "vitamin k", "red yeast rice", "multivitamin", "magnesium", "turmeric", "berberine"} <= inns


def test_v230_search_category_filter_strictly_separates_medications_and_supplements():
    res_supp = client.get("/api/v1/drugs/search?q=biotina&category=supplement&lang=es")
    assert res_supp.status_code == 200
    items_supp = res_supp.json()
    assert items_supp and items_supp[0]["inn_en"] == "biotin"
    assert items_supp[0]["product_category"] == "supplement"
    assert items_supp[0]["supplement_subtype"] == "vitamin"

    res_med_only = client.get("/api/v1/drugs/search?q=biotina&category=medication&lang=es")
    assert res_med_only.status_code == 200
    assert all(it["product_category"] != "supplement" for it in res_med_only.json())


def test_v230_supplement_drug_interactions_and_clean_room_citations():
    # 1. Biotin + Levothyroxine -> FDA Safety Communication + differentiated product_category
    res_bio = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Biotina", "Levotiroxina 50 mcg"],
            "profile": {"age_band": "40-64", "country_iso2": "CL"},
            "use_live_apis": False,
        },
    )
    assert res_bio.status_code == 200
    b_bio = res_bio.json()
    cats = {d["drug"]["inn_en"]: d["drug"]["product_category"] for d in b_bio["drugs"]}
    assert cats["biotin"] == "supplement"
    assert cats["levothyroxine"] == "medication"
    assert any("tsh" in (i["title_es"] + i["clinical_detail_es"]).lower() for i in b_bio["interactions"])
    from app.config import settings

    for inter in b_bio["interactions"]:
        assert inter["evidence_url"]
        assert inter["source_section"]
        assert inter["last_reviewed_iso"] == settings.knowledge_last_reviewed_iso

    # 2. Red Yeast Rice + Atorvastatin -> Hidden duplicate statin major DDI
    res_ryr = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Arroz de levadura roja", "Atorvastatina 20 mg"],
            "profile": {"age_band": "40-64", "country_iso2": "ES"},
            "use_live_apis": False,
        },
    )
    assert res_ryr.status_code == 200
    b_ryr = res_ryr.json()
    assert any(
        i["severity"] == "major" and "monacolina" in (i["title_es"] + i["clinical_detail_es"]).lower()
        for i in b_ryr["interactions"]
    )

    # 3. Multivitamin + Levothyroxine -> spacing_solvable chelation
    res_mv = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Centrum", "Levotiroxina 50 mcg"],
            "profile": {"age_band": "40-64", "country_iso2": "CL"},
            "use_live_apis": False,
        },
    )
    assert res_mv.status_code == 200
    b_mv = res_mv.json()
    assert any(i["spacing_solvable"] is True for i in b_mv["interactions"])


def test_v230_quick_monograph_endpoint_for_medication_and_supplement():
    restricted_re = re.compile(
        r"DDInter|Liverpool|Beers|CredibleMeds|DPWG|ClinPGx|PharmGKB|scbdd\.com|americangeriatrics|crediblemeds",
        re.IGNORECASE,
    )

    # Medication: Metformin (5 renal brackets + 3 hepatic + pregnancy + lactation)
    r_met = client.get("/api/v1/drugs/monograph?q=metformina&lang=es&country_iso2=CL")
    assert r_met.status_code == 200
    met = r_met.json()
    assert met["inn_en"] == "metformin"
    assert met["product_category"] == "medication"
    assert met["supplement_disclaimer"] is None
    assert len(met["renal_brackets"]) == 5
    assert len(met["hepatic_brackets"]) == 3
    assert met["pregnancy"]["overall_status"] == "compatible_preferred"
    assert met["lactation"]["status"] == "compatible"
    assert len(met["official_links"]) >= 3
    assert restricted_re.search(r_met.text) is None

    # Supplement: Red Yeast Rice (explicit supplement disclaimer + avoid in pregnancy & lactation + NIH ODS link)
    r_ryr = client.get("/api/v1/drugs/monograph?q=arroz%20de%20levadura%20roja&lang=en&country_iso2=US")
    assert r_ryr.status_code == 200
    ryr = r_ryr.json()
    assert ryr["inn_en"] == "red yeast rice"
    assert ryr["product_category"] == "supplement"
    assert ryr["supplement_subtype"] == "herbal"
    assert ryr["supplement_disclaimer"] and "NOT a prescription drug" in ryr["supplement_disclaimer"]
    assert ryr["pregnancy"]["overall_status"] == "avoid_contraindicated"
    assert ryr["lactation"]["status"] == "avoid"
    assert any("ods.od.nih.gov" in lnk["url"] for lnk in ryr["official_links"])
    assert restricted_re.search(r_ryr.text) is None


def test_v231_all_localized_catalog_names_and_combos_pass_schema_and_resolve():
    """Permanent invariant: 100% of ES/EN/PT drug & supplement display names + combos must pass SafeMedicationStr & resolve."""
    from app.data.drugs_es import COMBO_CATALOG, DRUG_CATALOG, find_local_combo, find_local_drug
    from app.i18n.drug_names import get_drug_display_name
    from app.schemas import AnalyzeRequest

    for d in DRUG_CATALOG:
        for lang in ("es", "en", "pt"):
            display = get_drug_display_name(d.inn_en, d.inn_es, lang)
            req = AnalyzeRequest(medications=[display])
            assert req.medications == [display]
            resolved, _ = find_local_drug(display)
            assert resolved is not None and resolved.inn_en == d.inn_en, (
                f"Failed resolving localized display name ({lang}): {display}"
            )
    for combo in COMBO_CATALOG:
        req = AnalyzeRequest(medications=[combo.brand_display])
        assert req.medications == [combo.brand_display]
        assert find_local_combo(combo.brand_display) is not None

    # End-to-end POST /api/v1/analyze with middle-dot display names from search dropdown
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": [
                "Biotina (Vitamina B7 · Suplemento)",
                "Hierba de San Juan (Hipérico · Natural)",
                "Levotiroxina",
                "Vitamina K (K1 / K2 · Suplemento)",
            ],
            "profile": {"age_band": "40-64", "country_iso2": "CL"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    assert len(res.json()["drugs"]) == 4

