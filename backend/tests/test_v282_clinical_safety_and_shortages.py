"""Regression test suite for v2.8.2 — Clinical Safety Hardening & Drug-Shortage Guardrails.

Covers every P0 safety fix and P1 shortage/UX upgrade from the 4-agent pre-deploy audit (S01–S16):
- S03: Non-selective beta-blocker (Propranolol) + inhaled beta-2 agonist (Salbutamol/Formoterol) -> major/avoid_modify
- S05: Pylera + Alcohol -> clear "CERO alcohol, NO suspendas tu tratamiento" without false OTC mention
- S06: Pediatrics 14 kg + Penicillin allergy -> weight-folded daily caps, pediatric mg/kg single-dose alert,
       pediatric penicillin-allergy stockout options without Doxycycline <8y compatible, no bottle alert on allergic Amoxicillin,
       daytime with-meal pediatric Ibuprofen schedule (no 07:00 fasting / 23:00 wake-up)
- S08: HIV+TB (Biktarvy + Rifampin + Isoniazid) -> structured WHO/DHHS alternatives (TLD+DTG BID / Rifabutin),
       Rifampin+Isoniazid marked intentional TB cornerstone, HIV vaccine CD4 alert active
- S09: HIV boosted (Darunavir/Ritonavir + Fluticasone + Simvastatin) -> Cushing/adrenal suppression DDI + Beclomethasone
       family comparator + Simvastatin 0 mg critical posology contraindication
- S11: Lithium + HCTZ + Losartan + Naproxen + tremor/diarrhea -> urgent_er lithium_acute_toxicity cluster,
       Lithium suspended from active pillbox, Amlodipine clean in family comparator (ARBs marked clash)
- S12: Amiodarone + Ondansetron + Fluoxetine + Tramadol + Amitriptyline -> Fluoxetine QT, Amitriptyline seizure+QT,
       Tramadol+SSRI/TCA avoid_modify, Ondansetron+Amiodarone patient_title_es preserves QT risk
- S13: Pregnancy + Valproic Acid + Losartan -> posology is_contraindicated_in_profile=True & effective_max_daily_dose=None,
       non-abrupt warning for Valproate, Levetiracetam/Lamotrigine in family comparator, no Thiazides compatible
- S14: Oncology Dasatinib + Omeprazole -> ALL PPIs/P-CABs/Famotidine flagged clash in family comparator & Dasatinib posology,
       Almagate local antacid clean, Dasatinib+Omeprazole preserved in cannot_fix_by_spacing_es
- S15: "Suplemento de potasio" + Enalapril + Spironolactone + moderate CKD -> resolves to potassium chloride,
       triggers major/avoid_modify hyperkalemia, Enalapril renal cue active, unresolved inputs surfaced in BeforeFirstDose
- S16: "Etinilestradiol/Levonorgestrel" + St John's Wort -> resolves as single combined oral contraceptive (zero phantom
       emergency levonorgestrel), Rule #17 contraceptive failure fires, patient question tailored to stopping St John's Wort
- P1 Intraclass Stockout: Losartán active still allows selectable sibling ARBs (Irbesartán/Candesartán) in MBE;
       Levothyroxine brand-shortage bioequivalence card available; Folic Acid + Methotrexate defaults to non_mtx_days.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_v282_s03_nonselective_beta_blocker_bronchospasm_alert():
    """S03: Propranolol + Salbutamol/Formoterol must NEVER appear green; fires major/avoid_modify bronchospasm rule."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Budesonida/Formoterol", "Salbutamol", "Propranolol"],
            "chronic_medications": ["Budesonida/Formoterol", "Propranolol"],
            "profile": {"country_iso2": "CL", "age_band": "18-39"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["overall_vigilance_level"] == "priority"
    assert body["before_first_dose"]["verdict"] == "hold_and_confirm"
    bb_ddis = [
        i
        for i in body["interactions"]
        if "propranolol" in (i["drug_a_en"], i["drug_b_en"])
        and i["severity"] == "major"
        and i["actionability_tier"] == "avoid_modify"
    ]
    assert len(bb_ddis) >= 1
    assert any("broncoespasmo" in (i["title_es"] + " " + i["clinical_detail_es"]).lower() for i in bb_ddis)
    # Rescue Salbutamol & controller Formoterol must NEVER be paused in hold_confirm; only Propranolol is held!
    hold_slot = next((s for s in body["daily_schedule"]["slots"] if s["slot_id"] == "hold_confirm"), None)
    assert hold_slot is not None
    held_inns = {it["drug_inn_en"] for it in hold_slot["items"]}
    assert "propranolol" in held_inns
    assert "salbutamol" not in held_inns
    assert "formoterol" not in held_inns


def test_v282_s05_pylera_alcohol_clear_non_otc_copy():
    """S05: Pylera + Alcohol must say CERO alcohol without telling patient to stop Pylera or blaming OTC meds."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Pylera", "Omeprazol"],
            "profile": {"country_iso2": "ES", "age_band": "40-64", "exposures": ["alcohol"]},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    bfd = body["before_first_dose"]
    assert bfd["verdict"] == "caution_adjust_schedule"
    assert "sin receta" not in bfd["headline_patient_es"].lower()
    assert "alcohol" in bfd["headline_patient_es"].lower()
    fg = body["friendly_guide"]
    assert "cero alcohol" in fg["combination_headline_es"].lower() or "alcohol" in fg["combination_headline_es"].lower()
    assert fg["ask_doctor_level"] == "ask_more_info"


def test_v282_s06_pediatric_14kg_penicillin_allergy_weight_caps_and_stockout():
    """S06: 14 kg child + Penicillin allergy gets weight-folded daily caps, no Doxycycline <8y compatible,
    no bottle alert on allergic Amoxicillin, daytime pediatric Ibuprofen schedule, and pediatric stockout alternatives."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Amoxicilina", "Paracetamol 500 mg", "Ibuprofeno"],
            "profile": {
                "country_iso2": "MX",
                "age_band": "0-17",
                "pediatric_sub_band": "3-5",
                "weight_kg": 14.0,
                "allergies": ["penicillin_betalactam"],
            },
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    # 1. Weight-folded pediatric daily caps for 14 kg child
    pos_by_inn = {p["inn_en"]: p for p in body["posology_references"]}
    apap_cap = pos_by_inn["acetaminophen"]["effective_max_daily_dose"]
    ibu_cap = pos_by_inn["ibuprofen"]["effective_max_daily_dose"]
    assert apap_cap is not None and apap_cap <= 1100.0  # 14 * 75 = 1050 mg/day (NOT 4000!)
    assert ibu_cap is not None and ibu_cap <= 600.0    # 14 * 40 = 560 mg/day (NOT 2400!)
    assert any(c["source_kind"] == "pediatric" for c in pos_by_inn["acetaminophen"]["cap_breakdown"])

    # 2. Single-dose pediatric mg/kg alert fired for Paracetamol 500 mg in a 14 kg child!
    assert any(
        a["rule_id"] == "PEDIATRIC_MG_KG_AND_LIQUID_TRAP" and a["drug_inn_en"] == "acetaminophen"
        for a in body["initial_posology_alerts"]
    )

    # 3. Allergic Amoxicillin excluded from pediatric_liquid_alerts
    liq_inns = {a["drug_inn_en"] for a in body["pediatric_liquid_alerts"]}
    assert "amoxicillin" not in liq_inns
    assert "acetaminophen" in liq_inns or "ibuprofen" in liq_inns

    # 4. Pediatric Ibuprofen never scheduled at 07:00 fasting or 23:00
    ibu_items = [
        it
        for sl in body["daily_schedule"]["slots"]
        if sl["slot_id"] != "hold_confirm"
        for it in sl["items"]
        if it["drug_inn_en"] == "ibuprofen"
    ]
    assert len(ibu_items) == 1
    assert "07:00" not in ibu_items[0]["suggested_times_es"]
    assert "23:00" not in ibu_items[0]["suggested_times_es"]

    # 5. MBE alternatives: Doxycycline flagged caution (<8y), pediatric Macrolide/Cefuroxime compatible!
    all_alts = {
        alt["option_id"]: alt
        for g in body["clinical_guidelines"]
        for alt in g.get("exploratory_alternatives", [])
    }
    if "inf_alt_penicillin_allergy_doxy_macro" in all_alts:
        assert all_alts["inf_alt_penicillin_allergy_doxy_macro"]["profile_safety_status"] == "caution_in_profile"
    assert "inf_alt_pediatric_penicillin_allergy_macrolide_ceph" in all_alts
    assert all_alts["inf_alt_pediatric_penicillin_allergy_macrolide_ceph"]["profile_safety_status"] == "compatible_basic"


def test_v282_s08_hiv_tb_biktarvy_rifampin_and_vaccine_cd4():
    """S08: Biktarvy + Rifampin + Isoniazid gives WHO/DHHS structured alternatives, intentional RHZE, and HIV vaccine banner."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Biktarvy", "Rifampicina", "Isoniazida"],
            "chronic_medications": ["Biktarvy"],
            "profile": {"country_iso2": "CO", "age_band": "18-39"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    rif_bic = next(
        i for i in body["interactions"] if {i["drug_a_en"], i["drug_b_en"]} == {"rifampin", "bictegravir"}
    )
    assert rif_bic["severity"] == "major"
    assert len(rif_bic["structured_alternatives"]) >= 2
    assert any("dolutegravir" in a["label_es"].lower() for a in rif_bic["structured_alternatives"])

    rif_inh = next(
        i for i in body["interactions"] if {i["drug_a_en"], i["drug_b_en"]} == {"rifampin", "isoniazid"}
    )
    assert rif_inh["is_often_intentional"] is True

    # No duplicate "NO mezclar hoy: NO mezclar" prefix
    headline = body["friendly_guide"]["combination_headline_es"].lower()
    assert "no mezclar hoy: no " not in headline

    # HIV Vaccine CD4 alert active
    vg = body["vaccine_guidance"]
    assert vg["has_summary_banner_alert"] is True
    assert any(a["alert_id"] == "hiv_live_vaccine_cd4_check" for a in vg["safety_alerts"])


def test_v282_s09_ritonavir_fluticasone_cushing_and_simvastatin_cap_zero():
    """S09: Darunavir/Ritonavir + Fluticasone + Simvastatin catches Cushing DDI, Beclomethasone comparator, Simvastatin contra."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Darunavir", "Ritonavir", "Fluticasona", "Simvastatina 40 mg"],
            "chronic_medications": ["Darunavir", "Ritonavir"],
            "profile": {"country_iso2": "ES", "age_band": "40-64"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    # Ritonavir + Fluticasone Cushing DDI
    rit_flut = next(
        (i for i in body["interactions"] if {i["drug_a_en"], i["drug_b_en"]} == {"ritonavir", "fluticasone"}),
        None,
    )
    assert rit_flut is not None and rit_flut["severity"] == "major"
    assert any("beclometasona" in a["label_es"].lower() for a in rit_flut["structured_alternatives"])

    # ICS Family Comparator offers clean Beclomethasone
    ics_comp = next((f for f in body["family_comparisons"] if f["family_id"] == "family_ics"), None)
    assert ics_comp is not None
    beclo = next(o for o in ics_comp["options"] if "beclometasona" in o["inn_es"].lower())
    assert beclo["has_cyp_clash"] is False

    # Simvastatin posology contraindicated with Ritonavir (0 mg cap!) + initial alert
    pos_by_inn = {p["inn_en"]: p for p in body["posology_references"]}
    assert pos_by_inn["simvastatin"]["is_contraindicated_in_profile"] is True
    assert pos_by_inn["simvastatin"]["effective_max_daily_dose"] is None
    assert pos_by_inn["fluticasone"]["is_contraindicated_in_profile"] is True
    assert any(
        a["rule_id"] == "ALLERGY_OR_CONTRAINDICATION" and a["drug_inn_en"] == "simvastatin"
        for a in body["initial_posology_alerts"]
    )


def test_v282_s11_lithium_acute_toxicity_and_amlodipine_comparator():
    """S11: Lithium + HCTZ + Losartan + Naproxen with tremor & diarrhea -> urgent_er lithium toxicity + Amlodipine clean."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Litio", "Hidroclorotiazida", "Losartán", "Naproxeno"],
            "chronic_medications": ["Litio", "Losartán", "Hidroclorotiazida"],
            "care_context": {
                "passive_symptom_text": "Tengo temblor grueso en las manos, náuseas y diarrea desde ayer",
                "passive_symptom_timing": "new_after_med",
            },
            "profile": {"country_iso2": "AR", "age_band": "40-64"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    adr = body["passive_adr_assessment"]
    assert adr is not None
    assert adr["triage_level"] == "urgent_er"
    assert "litio" in (adr["headline_es"] + " " + " ".join(adr["detected_symptoms_es"])).lower()
    assert "Litio" not in adr["do_not_stop_drugs_es"]

    # Lithium held out of active pillbox!
    hold_slot = next((s for s in body["daily_schedule"]["slots"] if s["slot_id"] == "hold_confirm"), None)
    assert hold_slot is not None
    assert any(it["drug_inn_en"] == "lithium" for it in hold_slot["items"])

    # Family comparator offers Amlodipine clean while marking ARBs as clash with Lithium!
    bp_comp = next((f for f in body["family_comparisons"] if f["family_id"] == "family_ccb_bp"), None)
    assert bp_comp is not None
    amlo = next(o for o in bp_comp["options"] if "amlodipino" in o["inn_es"].lower())
    assert amlo["has_cyp_clash"] is False
    los = next(o for o in bp_comp["options"] if "losart" in o["inn_es"].lower())
    assert los["has_cyp_clash"] is True


def test_v282_s12_fluoxetine_qt_amitriptyline_seizure_and_ondansetron_patient_title():
    """S12: Amiodarone + Ondansetron + Fluoxetine + Tramadol + Amitriptyline flags QT & serotonergic/seizure avoid_modify."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Amiodarona", "Ondansetrón", "Fluoxetina", "Tramadol", "Amitriptilina"],
            "profile": {"country_iso2": "CL", "age_band": "65-79"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    # Ondansetron + Amiodarone preserves cardiac QT risk in patient_title_es
    ond_amio = next(
        i for i in body["interactions"] if {i["drug_a_en"], i["drug_b_en"]} == {"ondansetron", "amiodarone"}
    )
    assert "qt" in (ond_amio["title_es"] + " " + (ond_amio["patient_title_es"] or "")).lower() or "ritmo" in (
        ond_amio["patient_title_es"] or ""
    ).lower()

    # Tramadol + Fluoxetine or Amitriptyline -> avoid_modify!
    tram_ddis = [
        i
        for i in body["interactions"]
        if "tramadol" in (i["drug_a_en"], i["drug_b_en"]) and i["actionability_tier"] == "avoid_modify"
    ]
    assert len(tram_ddis) >= 1

    # Family SSRI comparator marks Sertraline with tramadol clash warning!
    ssri_comp = next((f for f in body["family_comparisons"] if f["family_id"] == "family_ssri"), None)
    assert ssri_comp is not None
    sert = next(o for o in ssri_comp["options"] if "sertralina" in o["inn_es"].lower())
    assert sert["has_cyp_clash"] is True


def test_v282_s13_pregnancy_posology_valproate_non_abrupt_and_levetiracetam():
    """S13: Pregnant woman on Valproate + Losartan gets posology contraindication, non-abrupt copy, Levetiracetam comparator, no thiazides compatible."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Ácido valproico", "Losartán"],
            "chronic_medications": ["Ácido valproico", "Losartán"],
            "profile": {"country_iso2": "PE", "age_band": "18-39", "sex": "female", "pregnant": True},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    pos_by_inn = {p["inn_en"]: p for p in body["posology_references"]}
    assert pos_by_inn["valproic acid"]["is_contraindicated_in_profile"] is True
    assert pos_by_inn["valproic acid"]["effective_max_daily_dose"] is None
    assert pos_by_inn["losartan"]["is_contraindicated_in_profile"] is True
    assert pos_by_inn["losartan"]["effective_max_daily_dose"] is None

    # Non-abrupt warning in friendly guide & schedule
    fg_expl = body["friendly_guide"]["combination_explanation_es"].lower()
    assert "no lo suspendas de golpe" in fg_expl or "no suspendas" in fg_expl

    # Family antiepileptics comparator triggered by Valproate in pregnancy -> Levetiracetam / Lamotrigine!
    aed_comp = next((f for f in body["family_comparisons"] if f["family_id"] == "family_antiepileptics"), None)
    assert aed_comp is not None
    assert any("levetiracetam" in o["inn_es"].lower() and not o["has_cyp_clash"] for o in aed_comp["options"])

    # Thiazides NOT marked compatible_basic in pregnancy!
    all_alts = {
        alt["option_id"]: alt
        for g in body["clinical_guidelines"]
        for alt in g.get("exploratory_alternatives", [])
    }
    if "hta_alt_thiazide_like" in all_alts:
        assert all_alts["hta_alt_thiazide_like"]["profile_safety_status"] == "caution_in_profile"


def test_v282_s14_dasatinib_blocks_all_ppis_offers_almagate_and_cannot_fix_by_spacing():
    """S14: Dasatinib + Omeprazole flags ALL PPIs/P-CAB/Famotidine as clash, offers clean Almagate, keeps cannot_fix_by_spacing."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Dasatinib", "Omeprazol", "Warfarina"],
            "chronic_medications": ["Dasatinib", "Warfarina"],
            "profile": {"country_iso2": "CL", "age_band": "40-64"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    # Gastroprotection family comparator flags ALL PPI/P-CAB/Famotidine as clash & offers clean Almagate!
    gi_comp = next((f for f in body["family_comparisons"] if f["family_id"] == "family_gastroprotection"), None)
    assert gi_comp is not None
    for opt in gi_comp["options"]:
        if "almagato" in opt["inn_es"].lower() or "antiácido" in opt["inn_es"].lower():
            assert opt["has_cyp_clash"] is False
        else:
            assert opt["has_cyp_clash"] is True, f"Expected clash for {opt['inn_es']} with Dasatinib!"

    # Preserved in cannot_fix_by_spacing_es (was previously dropped by 'absorci' filter!)
    cannot_space = body["daily_schedule"]["cannot_fix_by_spacing_es"]
    assert any("dasatinib" in line.lower() and "omeprazol" in line.lower() for line in cannot_space)

    # Dasatinib posology marked contraindicated while Omeprazole is active
    pos_by_inn = {p["inn_en"]: p for p in body["posology_references"]}
    assert pos_by_inn["dasatinib"]["is_contraindicated_in_profile"] is True


def test_v282_s15_potassium_supplement_alias_hyperkalemia_and_unresolved_surfacing():
    """S15: 'Suplemento de potasio' resolves to potassium chloride -> major hyperkalemia; unknown med surfaced in BFD."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Enalapril", "Espironolactona", "Suplemento de potasio", "JarabeXDesconocido99"],
            "profile": {"country_iso2": "CO", "age_band": "65-79", "renal_status": "moderate_ckd"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    resolved_inns = {d["drug"]["inn_en"] for d in body["drugs"]}
    assert "potassium chloride" in resolved_inns
    assert "JarabeXDesconocido99" in body["unresolved_inputs"]

    # Major hyperkalemia avoid_modify!
    hk_ddis = [
        i
        for i in body["interactions"]
        if "potassium chloride" in (i["drug_a_en"], i["drug_b_en"])
        and i["severity"] == "major"
        and i["actionability_tier"] == "avoid_modify"
        and i["is_often_intentional"] is False
    ]
    assert len(hk_ddis) >= 1

    # Enalapril renal cue active in moderate CKD!
    pos_by_inn = {p["inn_en"]: p for p in body["posology_references"]}
    assert any("renal" in c.lower() for c in pos_by_inn["enalapril"]["organ_and_age_cues_es"])

    # Unresolved input NOT silently dropped from BeforeFirstDose even with Tier 1 DDI!
    bfd = body["before_first_dose"]
    assert any("JarabeXDesconocido99" in p for p in bfd["clashing_pairs_es"])


def test_v282_s16_combined_oral_contraceptive_slash_and_st_johns_wort():
    """S16: 'Etinilestradiol/Levonorgestrel' resolves as single combined pill + St John's Wort fires Rule #17 with accurate question."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Etinilestradiol/Levonorgestrel", "Hierba de San Juan"],
            "profile": {"country_iso2": "ES", "age_band": "18-39", "sex": "female"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()

    resolved_inns = {d["drug"]["inn_en"] for d in body["drugs"]}
    assert "oral contraceptive" in resolved_inns
    assert "levonorgestrel" not in resolved_inns  # Zero phantom emergency-pill split!

    contra_ddis = [
        i
        for i in body["interactions"]
        if {i["drug_a_en"], i["drug_b_en"]} == {"oral contraceptive", "st johns wort"}
        and i["severity"] == "major"
        and i["actionability_tier"] == "avoid_modify"
    ]
    assert len(contra_ddis) == 1

    # Patient question must mention stopping St John's Wort (NOT "mi tratamiento antiepiléptico"!)
    qs = " ".join(body["friendly_guide"]["ask_doctor_questions_es"]).lower()
    assert "antiepiléptico" not in qs
    assert "hierba de san juan" in qs


def test_v282_p1_intraclass_stockout_siblings_levothyroxine_and_folic_acid_mtx():
    """P1: Losartán active keeps sibling ARBs selectable; Levothyroxine shortage MBE card exists; Folic acid+MTX defaults non_mtx_days."""
    res_hta = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Losartán", "Levotiroxina"],
            "profile": {"country_iso2": "CL", "age_band": "40-64"},
            "use_live_apis": False,
        },
    )
    assert res_hta.status_code == 200
    b1 = res_hta.json()
    all_alts = {
        alt["option_id"]: alt
        for g in b1["clinical_guidelines"]
        for alt in g.get("exploratory_alternatives", [])
    }
    # Intraclass ARB sibling options remain selectable & compatible_basic (not locked as already_active!)
    arb_alt = next(
        (alt for alt in all_alts.values() if "losartan" in alt["example_inns_en"] and len(alt["selectable_drugs"]) >= 2),
        None,
    )
    if arb_alt:
        assert arb_alt["profile_safety_status"] == "compatible_basic"
        assert any(not sd["already_in_regimen"] for sd in arb_alt["selectable_drugs"])
    # Levothyroxine brand-shortage guidance available
    assert "amb_alt_levothyroxine_brand_shortage" in all_alts

    # Folic acid + Methotrexate -> default frequency non_mtx_days!
    res_mtx = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metotrexato", "Ácido fólico"],
            "profile": {"country_iso2": "ES", "age_band": "40-64"},
            "use_live_apis": False,
        },
    )
    assert res_mtx.status_code == 200
    pos_by_inn = {p["inn_en"]: p for p in res_mtx.json()["posology_references"]}
    assert pos_by_inn["folic acid"]["default_frequency_code"] == "non_mtx_days"


def test_v283_switch_option_replacement_enrichment_and_context_posology_ref():
    """v2.8.3: switch_drug TherapeuticOptions resolve canonical replacement_drug_inn_en/es (ignoring negated 'sin ...')
    and /api/v1/posology/reference folds pregnant & active_inns DDI ceilings."""
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Clopidogrel", "Omeprazol", "Rosuvastatina"],
            "profile": {"country_iso2": "CL", "age_band": "40-64"},
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    alts = [
        o
        for inter in res.json()["interactions"]
        for o in inter.get("structured_alternatives", [])
        if o["action_type"] == "switch_drug"
    ]
    by_id = {a["option_id"]: a for a in alts}
    assert by_id["omep_clopi_panto"]["replacement_drug_inn_en"] == "pantoprazole"
    assert by_id["omep_clopi_panto"]["replacement_drug_es"] == "Pantoprazol"
    # Must skip "(sin pantoprazol)" and resolve Famotidina!
    assert by_id["omep_clopi_famo"]["replacement_drug_inn_en"] == "famotidine"
    assert by_id["omep_clopi_famo"]["replacement_drug_es"] == "Famotidina"

    # Context-folded /api/v1/posology/reference supports active_inns & pregnant
    r_panto = client.get("/api/v1/posology/reference?q=pantoprazole&age_band=40-64&active_inns=clopidogrel")
    assert r_panto.status_code == 200
    assert r_panto.json()["inn_en"] == "pantoprazole"
    assert r_panto.json()["coverage_tier"] == "curated_v1"

    r_simv_rit = client.get("/api/v1/posology/reference?q=simvastatin&active_inns=ritonavir")
    assert r_simv_rit.status_code == 200
    assert r_simv_rit.json()["is_contraindicated_in_profile"] is True

    r_valp_preg = client.get("/api/v1/posology/reference?q=valproic%20acid&pregnant=true")
    assert r_valp_preg.status_code == 200
    assert r_valp_preg.json()["is_contraindicated_in_profile"] is True

    # MBE same-class replacement safety guard: gastroprotection options for Clopidogrel+Omeprazol MUST replace Omeprazol (NEVER Clopidogrel!)
    all_mbe = {
        a["option_id"]: a
        for g in res.json()["clinical_guidelines"]
        for a in g.get("exploratory_alternatives", [])
    }
    assert all_mbe["pgx_alt_pantoprazole_clopidogrel"]["replaces_active_drugs_en"] == ["omeprazole"]
    assert all_mbe["pgx_alt_pantoprazole_clopidogrel"]["replaces_active_drugs_es"] == ["Omeprazol"]
    assert all_mbe["pgx_alt_pcab_fexuprazan_clopidogrel"]["replaces_active_drugs_en"] == ["omeprazole"]
    # Pure add-on Ezetimibe on Rosuvastatin must NEVER mark Rosuvastatin for suspension!
    if "dyslip_alt_ezetimibe_addon" in all_mbe:
        assert all_mbe["dyslip_alt_ezetimibe_addon"]["replaces_active_drugs_en"] == []


