"""v2.5.1: Intentional PK Booster Synergy (HIV/COVID), HIV Guideline Combos & Order-Independent Combo Search."""

import pytest
from fastapi.testclient import TestClient

from app.data.drugs_es import find_local_combo, search_local_drugs, split_multi_drug_input
from app.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. Order-Independent Multi-Token Combo Search & Resolution
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "query,expected_substring",
    [
        ("darunavir + ritonavir", "Darunavir + Ritonavir"),
        ("ritonavir/darunavir", "Darunavir + Ritonavir"),
        ("darunavir rit", "Darunavir + Ritonavir"),
        ("drv/r", "Darunavir + Ritonavir"),
        ("lamivudina + abacavir", "Kivexa / Epzicom"),
        ("abacavir/lamivudina", "Kivexa / Epzicom"),
        ("lamivudina abac", "Kivexa / Epzicom"),
        ("3tc + abc", "Kivexa / Epzicom"),
        ("darunavir + cobicistat", "Rezolsta / Prezcobix"),
        ("cobicistat/darunavir", "Rezolsta / Prezcobix"),
        ("atazanavir + ritonavir", "Atazanavir + Ritonavir"),
        ("ritonavir/atazanavir", "Atazanavir + Ritonavir"),
        ("tenofovir + lamivudina", "Cimduo / Temixys"),
        ("lamivudina + tenofovir", "Cimduo / Temixys"),
        ("hidroclorotiazida + losartan", "Hidroclorotiazida"),
    ],
)
def test_v251_order_independent_combo_search_api_and_local(query: str, expected_substring: str):
    local_hits = search_local_drugs(query, limit=5)
    assert local_hits, f"Expected local search hits for '{query}'"
    top_label = getattr(local_hits[0][0], "brand_display", getattr(local_hits[0][0], "inn_es", ""))
    assert expected_substring.lower() in top_label.lower(), f"Query '{query}' ranked '{top_label}' #1 instead of '{expected_substring}'"

    res = client.get("/api/v1/drugs/search", params={"q": query, "limit": 5})
    assert res.status_code == 200
    items = res.json()
    assert items and items[0]["is_combo"] is True
    assert expected_substring.lower() in items[0]["inn_es"].lower()


def test_v251_find_local_combo_and_split_safety():
    # Exact 2-drug combos resolve cleanly in any order
    c_drvr = find_local_combo("ritonavir + darunavir")
    assert c_drvr is not None and set(c_drvr.ingredients_en) == {"darunavir", "ritonavir"}

    c_kivexa = find_local_combo("lamivudina + abacavir")
    assert c_kivexa is not None and set(c_kivexa.ingredients_en) == {"abacavir", "lamivudine"}

    # Darunavir + Cobicistat maps to 2-drug Rezolsta/Prezcobix (NOT 4-drug Symtuza!)
    c_drvc = find_local_combo("darunavir + cobicistat")
    assert c_drvc is not None and set(c_drvc.ingredients_en) == {"darunavir", "cobicistat"}

    # Non-combo pairs still split cleanly and do NOT false-match any FDC
    assert find_local_combo("omeprazol + ibuprofeno") is None
    assert split_multi_drug_input("omeprazol + ibuprofeno") == ["omeprazol", "ibuprofeno"]

    # Single-drug pediatric slash-doses are never mistaken for combos
    assert find_local_combo("Amoxicilina 250 mg/5 mL") is None
    assert split_multi_drug_input("Amoxicilina 250 mg/5 mL") == ["Amoxicilina 250 mg/5 mL"]


# ---------------------------------------------------------------------------
# 2. Intentional PK Booster Pairs: ZERO Adverse CYP3A4 Phenoconversion / False Red Alerts
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "drug_a,drug_b,expected_inns",
    [
        ("Darunavir", "Ritonavir", {"darunavir", "ritonavir"}),
        ("Darunavir", "Cobicistat", {"darunavir", "cobicistat"}),
        ("Atazanavir", "Ritonavir", {"atazanavir", "ritonavir"}),
        ("Atazanavir", "Cobicistat", {"atazanavir", "cobicistat"}),
        ("Lopinavir", "Ritonavir", {"lopinavir", "ritonavir"}),
        ("Elvitegravir", "Cobicistat", {"elvitegravir", "cobicistat"}),
    ],
)
def test_v251_all_intentional_pk_booster_pairs_emit_calm_synergy_not_red_alert(
    drug_a: str, drug_b: str, expected_inns: set[str]
):
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": [drug_a, drug_b],
            "chronic_medications": [drug_a, drug_b],
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    # Must NEVER emit a Tier 1 red avoid_modify DDI or adverse CYP3A4 phenoconversion between booster & target
    pair_ddis = [
        i for i in body["interactions"]
        if {i["drug_a_en"], i["drug_b_en"]} == expected_inns
    ]
    assert len(pair_ddis) == 1, f"Expected 1 calm reference_only synergy card for {drug_a}+{drug_b}, got {pair_ddis}"
    ddi = pair_ddis[0]
    assert ddi["actionability_tier"] == "reference_only"
    assert ddi["severity"] == "minor"
    assert ddi["is_often_intentional"] is True
    assert "potenciación farmacocinética intencional" in ddi["title_es"].lower()

    assert body["phenoconversions"] == [], f"Unexpected adverse phenoconversion for {drug_a}+{drug_b}: {body['phenoconversions']}"
    assert body["friendly_guide"]["combination_status"] != "priority_pause_and_ask"

    cyp3a4_nodes = [p for p in body["pathway_map"] if p["enzyme"] == "CYP3A4"]
    assert cyp3a4_nodes and cyp3a4_nodes[0]["has_bottleneck"] is False

    # Never put boosted HIV pair into hold_confirm
    hold_slots = [s for s in body["daily_schedule"]["slots"] if s["slot_id"] == "hold_confirm"]
    hold_inns = {it["drug_inn_en"] for s in hold_slots for it in s["items"]}
    assert not (hold_inns & expected_inns)


# ---------------------------------------------------------------------------
# 3. Real-World HIV Guideline Regimens: DRV/r + ABC/3TC, DRV/r + Descovy, ATV/r + Truvada
# ---------------------------------------------------------------------------


def test_v251_hiv_drvr_plus_lamivudine_abacavir_combos_and_singles():
    # A. Two combined inputs in chronic HIV maintenance (exact user scenario!)
    r_chr = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Darunavir + Ritonavir", "Lamivudina + Abacavir"],
            "chronic_medications": ["Darunavir + Ritonavir", "Lamivudina + Abacavir"],
            "use_live_apis": False,
        },
    )
    assert r_chr.status_code == 200
    d_chr = r_chr.json()
    assert {x["drug"]["inn_en"] for x in d_chr["drugs"]} == {"darunavir", "ritonavir", "abacavir", "lamivudine"}
    assert d_chr["overall_vigilance_level"] == "standard"
    assert d_chr["friendly_guide"]["combination_status"] == "expected_with_follow_up"
    assert d_chr["phenoconversions"] == []
    assert any(s["synergy_id"] == "synergy_hiv_art_regimen" for s in d_chr["regimen_coherence"]["synergy_explanations"])
    assert any(g["guideline_id"] == "hiv_tb_who_consolidated" for g in d_chr["clinical_guidelines"])

    # B. De novo initiation (to_start): DRV/r still calm; Abacavir pre-Rx HLA-B*57:01 explained cleanly without "pause DRV/r"!
    r_new = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Darunavir + Ritonavir", "Lamivudina + Abacavir"],
            "use_live_apis": False,
        },
    )
    assert r_new.status_code == 200
    d_new = r_new.json()
    assert d_new["friendly_guide"]["combination_status"] == "expected_with_follow_up"
    assert "farmacogenética preventiva" in d_new["overall_headline_patient_es"].lower()
    assert "abacavir" in d_new["overall_headline_patient_es"].lower()
    assert "darunavir" not in d_new["overall_headline_patient_es"].lower()
    assert "ritonavir" not in d_new["overall_headline_patient_es"].lower()

    # C. 4 individual pills (chronic): calm, intentional PK booster card present, zero red alarms
    r_singles = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Darunavir", "Ritonavir", "Lamivudina", "Abacavir"],
            "chronic_medications": ["Darunavir", "Ritonavir", "Lamivudina", "Abacavir"],
            "use_live_apis": False,
        },
    )
    assert r_singles.status_code == 200
    d_s = r_singles.json()
    assert d_s["overall_vigilance_level"] == "standard"
    assert d_s["friendly_guide"]["combination_status"] == "expected_with_follow_up"
    assert any(
        {i["drug_a_en"], i["drug_b_en"]} == {"darunavir", "ritonavir"}
        and i["actionability_tier"] == "reference_only"
        and i["is_often_intentional"] is True
        for i in d_s["interactions"]
    )


def test_v251_hiv_drvr_plus_descovy_taf_dose_check_not_red_alarm():
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Darunavir + Ritonavir", "Descovy"],
            "chronic_medications": ["Darunavir + Ritonavir", "Descovy"],
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["overall_vigilance_level"] == "moderate"
    assert body["friendly_guide"]["combination_status"] != "priority_pause_and_ask"
    taf_ddis = [
        i for i in body["interactions"]
        if {i["drug_a_en"], i["drug_b_en"]} == {"ritonavir", "tenofovir alafenamide"}
    ]
    assert len(taf_ddis) == 1
    assert taf_ddis[0]["actionability_tier"] == "adjust_monitor"
    assert taf_ddis[0]["is_often_intentional"] is True
    assert "10 mg" in taf_ddis[0]["clinical_detail_es"]


# ---------------------------------------------------------------------------
# 4. External CYP3A4 Victims MUST STILL Fire Full Red Tier 1 Alerts!
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "external_drug,expected_victim_en",
    [
        ("Simvastatina 40 mg", "simvastatin"),
        ("Rifampicina", "rifampin"),
        ("Fluticasona", "fluticasone"),
    ],
)
def test_v251_external_cyp3a4_victim_still_triggers_red_tier1_with_drvr_kivexa(
    external_drug: str, expected_victim_en: str
):
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Darunavir + Ritonavir", "Lamivudina + Abacavir", external_drug],
            "chronic_medications": ["Darunavir + Ritonavir", "Lamivudina + Abacavir"],
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["overall_vigilance_level"] == "priority"
    assert body["friendly_guide"]["combination_status"] == "priority_pause_and_ask"
    assert any(
        i["actionability_tier"] == "avoid_modify"
        and expected_victim_en in {i["drug_a_en"], i["drug_b_en"]}
        for i in body["interactions"]
    ), f"Expected Tier 1 avoid_modify alert for {external_drug} with DRV/r + Kivexa"
    cyp3a4_nodes = [p for p in body["pathway_map"] if p["enzyme"] == "CYP3A4"]
    assert cyp3a4_nodes and cyp3a4_nodes[0]["has_bottleneck"] is True
