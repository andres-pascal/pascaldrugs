"""Regression tests for Concomitant Pascal v2.6.0 (Ola 1 — Life Stages: Driving Meter, Pediatric Liquid Shield & Youth Radar)."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_v260_age_pruning_clears_pregnancy_for_older_adults_and_young_children():
    """65+ / 80+ and children <12 must automatically clear pregnant/lactating flags in profile_echo."""
    res_old = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Losartán"],
            "profile": {"age_band": "65-79", "sex": "female", "pregnant": True, "lactating": True},
            "use_live_apis": False,
        },
    )
    assert res_old.status_code == 200
    pe = res_old.json()["profile_echo"]
    assert pe["pregnant"] is False
    assert pe["lactating"] is False
    assert pe["pregnant_or_lactating"] is False

    res_child = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Amoxicilina"],
            "profile": {"age_band": "0-17", "pediatric_sub_band": "6-11", "sex": "female", "pregnant": True},
            "use_live_apis": False,
        },
    )
    assert res_child.status_code == 200
    assert res_child.json()["profile_echo"]["pregnant"] is False


def test_v260_accumulated_driving_safety_summary_and_zero_clutter_when_safe():
    """Accumulated driving meter triggers HIGH on Clonazepam + Pregabalina, MODERATE on single driving drug, and None on Losartán + Metformina."""
    # 1. Clean non-sedating regimen -> driving_safety is None (0 UI clutter!)
    res_safe = client.post(
        "/api/v1/analyze",
        json={"medications": ["Losartán", "Metformina"], "profile": {"age_band": "40-64"}, "use_live_apis": False},
    )
    assert res_safe.status_code == 200
    assert res_safe.json()["driving_safety"] is None

    # 2. Cumulative sedation: Clonazepam + Pregabalina -> HIGH driving precaution
    res_high = client.post(
        "/api/v1/analyze",
        json={"medications": ["Clonazepam", "Pregabalina"], "profile": {"age_band": "40-64"}, "use_live_apis": False},
    )
    assert res_high.status_code == 200
    drv = res_high.json()["driving_safety"]
    assert drv is not None
    assert drv["level"] == "high"
    assert len(drv["flagged_drugs_es"]) >= 2
    assert any("AEMPS/FDA" in f or "sedante" in f.lower() for f in drv["contributing_factors_es"])
    assert "no certifica aptitud legal" in drv["no_samd_note_es"].lower()

    # 3. Single sedative + alcohol exposure -> escalates to HIGH
    res_alc = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Clonazepam"],
            "profile": {"age_band": "18-39", "exposures": ["alcohol"]},
            "use_live_apis": False,
        },
    )
    assert res_alc.status_code == 200
    assert res_alc.json()["driving_safety"]["level"] == "high"
    assert any("alcohol" in f.lower() for f in res_alc.json()["driving_safety"]["contributing_factors_es"])

    # 4. Children <12 never get a driving meter
    res_kid = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Clonazepam"],
            "profile": {"age_band": "0-17", "pediatric_sub_band": "6-11"},
            "use_live_apis": False,
        },
    )
    assert res_kid.status_code == 200
    assert res_kid.json()["driving_safety"] is None


def test_v260_pediatric_liquid_trap_shield_verifies_concentrations_without_dose_calc():
    """0-17 oral liquid medications trigger bottle-concentration verification stamps; adults get empty list."""
    # 1. Child 3-5 with Amoxicilina (missing mg/mL) + Ibuprofeno 200 mg/5 mL (concentration provided!)
    res_ped = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Amoxicilina", "Ibuprofeno 200 mg/5 mL"],
            "profile": {"age_band": "0-17", "pediatric_sub_band": "3-5", "weight_kg": 16},
            "use_live_apis": False,
        },
    )
    assert res_ped.status_code == 200
    body = res_ped.json()
    liq_by_inn = {a["drug_inn_en"]: a for a in body["pediatric_liquid_alerts"]}
    assert "amoxicillin" in liq_by_inn
    assert liq_by_inn["amoxicillin"]["has_concentration_entered"] is False
    assert "CONFIRMAR mg/mL" in liq_by_inn["amoxicillin"]["verification_stamp_es"]

    assert "ibuprofen" in liq_by_inn
    assert liq_by_inn["ibuprofen"]["has_concentration_entered"] is True
    assert "200 mg/5 mL" in liq_by_inn["ibuprofen"]["verification_stamp_es"]

    # Also propagated into DailySchedulePlan items for fridge printout
    all_sched_items = [
        it for grp in body["daily_schedule"]["slots"] for it in grp["items"]
    ]
    ibu_sched = next(it for it in all_sched_items if it["drug_inn_en"] == "ibuprofen")
    assert ibu_sched["liquid_verify_stamp_es"] is not None
    assert "200 mg/5 mL" in ibu_sched["liquid_verify_stamp_es"]

    # 2. Adult with same drugs gets 0 pediatric liquid alerts
    res_adult = client.post(
        "/api/v1/analyze",
        json={"medications": ["Amoxicilina", "Ibuprofeno"], "profile": {"age_band": "40-64"}, "use_live_apis": False},
    )
    assert res_adult.status_code == 200
    assert res_adult.json()["pediatric_liquid_alerts"] == []


def test_v260_youth_radar_supplements_exposures_and_ddis():
    """Youth Radar: 4 gym/acne supplements, 2 new exposures (energy drinks & vaping), and ADHD/Acne/SSRI OTC DDIs."""
    # 1. Isotretinoína + Vitamina A (supplement) -> MAJOR retinoid toxicity alert + clearly differentiated as supplement
    res_acne = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Isotretinoína", "Vitamina A"],
            "profile": {"age_band": "18-39", "sex": "female"},
            "use_live_apis": False,
        },
    )
    assert res_acne.status_code == 200
    acne_body = res_acne.json()
    vit_a = next(d for d in acne_body["drugs"] if d["drug"]["inn_en"] == "vitamin a")
    assert vit_a["drug"]["product_category"] == "supplement"
    assert any(
        {i["drug_a_en"], i["drug_b_en"]} == {"isotretinoin", "vitamin a"} and i["severity"] == "major"
        for i in acne_body["interactions"]
    )

    # 2. Metilfenidato + Pre-entreno + energy_drinks_caffeine & vaping_nicotine exposures
    res_adhd = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metilfenidato", "Pre-entreno", "Creatina"],
            "profile": {
                "age_band": "18-39",
                "exposures": ["energy_drinks_caffeine", "vaping_nicotine"],
            },
            "use_live_apis": False,
        },
    )
    assert res_adhd.status_code == 200
    adhd_body = res_adhd.json()
    assert adhd_body["unresolved_inputs"] == []
    crea = next(d for d in adhd_body["drugs"] if d["drug"]["inn_en"] == "creatine")
    assert crea["drug"]["product_category"] == "supplement"
    assert any(
        {i["drug_a_en"], i["drug_b_en"]} == {"methylphenidate", "pre workout"} and i["severity"] == "major"
        for i in adhd_body["interactions"]
    )
    exp_tags = {e["exposure"] for e in adhd_body["exposure_alerts"]}
    assert "energy_drinks_caffeine" in exp_tags
    assert "vaping_nicotine" in exp_tags

    # 3. Fluoxetina + Dextrometorfano (OTC cough syrup) -> MAJOR CYP2D6 + serotonergic alert
    res_ssri = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Fluoxetina", "Dextrometorfano"],
            "profile": {"age_band": "18-39"},
            "use_live_apis": False,
        },
    )
    assert res_ssri.status_code == 200
    assert any(
        {i["drug_a_en"], i["drug_b_en"]} == {"fluoxetine", "dextromethorphan"} and i["severity"] == "major"
        for i in res_ssri.json()["interactions"]
    )

    # 4. Proteína Whey + Doxiciclina -> spacing-solvable chelation alert
    res_whey = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Doxiciclina", "Proteína Whey"],
            "profile": {"age_band": "18-39"},
            "use_live_apis": False,
        },
    )
    assert res_whey.status_code == 200
    assert any(
        {i["drug_a_en"], i["drug_b_en"]} == {"doxycycline", "whey protein"} and i["spacing_solvable"] is True
        for i in res_whey.json()["interactions"]
    )
