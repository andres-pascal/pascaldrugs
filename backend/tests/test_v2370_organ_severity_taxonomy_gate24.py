"""CI Gate 24 — Typed Organ & Life-Stage Severity Taxonomy (Ola 3 · v2.37.0).

Verifies ZERO false reds on KDIGO/EASL/obstetric-safe discharge regimens AND ZERO false ambers
on major teratogens, lactation contraindications (incl. ciprofloxacin), and fatal pediatric Boxed Warnings.
"""

from __future__ import annotations

import asyncio

from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.organ_severity_taxonomy import (
    classify_contraindication_axis,
    classify_lactation_alert_tier,
    classify_pediatric_alert_tier,
    classify_pregnancy_alert_tier,
    classify_renal_alert_tier,
)
from app.engine.analyzer import run_analysis
from app.engine.hospital_safety_engine import evaluate_hospital_safety
from app.schemas import AnalyzeRequest, DeclaredConditionContext, PatientProfileInput


def test_gate24a_renal_severity_taxonomy_zero_false_reds_and_true_contras():
    """KDIGO-safe CKD G4 discharge regimens MUST NOT turn priority; true contraindications MUST fire avoid_modify."""
    # 1. Preferred / titration-safe under severe_ckd
    for inn in ("insulin glargine", "insulin lispro", "insulin aspart", "calcitriol", "linagliptin"):
        assert classify_renal_alert_tier(inn, "severe_ckd") == "preferred_titrate_monitor"
    # 2. Dose-adjusted under severe_ckd (NOT avoid_modify)
    for inn in ("apixaban", "bisoprolol", "enalapril", "sacubitril/valsartan", "levetiracetam", "famotidine"):
        assert classify_renal_alert_tier(inn, "severe_ckd") == "dose_reduce_adjust"
    # 3. True severe_ckd contraindications MUST be contraindicated_avoid
    for inn in ("metformin", "dabigatran", "nitrofurantoin", "glibenclamide", "ibuprofen", "cisplatin", "pemetrexed", "dofetilide"):
        assert classify_renal_alert_tier(inn, "severe_ckd") == "contraindicated_avoid"

    # Live KDIGO-safe CKD G4 discharge plans MUST NEVER raise overall priority
    for meds in [
        ["Insulina glargina", "Linagliptina", "Amlodipino", "Atorvastatina"],
        ["Apixabán", "Bisoprolol", "Atorvastatina"],
    ]:
        an = asyncio.run(
            run_analysis(
                AnalyzeRequest(
                    medications=meds,
                    profile=PatientProfileInput(age_band="65-79", renal_status="severe_ckd", care_setting="outpatient", country_iso2="CO"),
                    declared_conditions=[DeclaredConditionContext(condition_id="chronic_kidney_disease_g4_g5", source="clinician_selected")],
                    use_live_apis=False,
                )
            )
        )
        assert an.overall_vigilance_level != "priority", f"KDIGO-safe CKD G4 discharge {meds} falsely raised priority!"

    # True severe_ckd contraindication (Metformin) MUST still raise priority + avoid_modify
    an_met = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Metformina"],
                profile=PatientProfileInput(age_band="65-79", renal_status="severe_ckd", care_setting="outpatient", country_iso2="CO"),
                use_live_apis=False,
            )
        )
    )
    assert an_met.overall_vigilance_level == "priority"
    assert an_met.drugs[0].actionability_tier == "avoid_modify"


def test_gate24b_pregnancy_teratogens_and_lactation_zero_regex_bugs():
    """Major teratogens (thalidomide, vericiguat, tamoxifen, voriconazole, etc.) MUST be priority/avoid_modify;
    ciprofloxacin MUST be avoid_modify in lactation while compatible drugs stay non-priority."""
    for tera in ("thalidomide", "vericiguat", "aliskiren", "ambrisentan", "tamoxifen", "voriconazole", "temozolomide", "bortezomib", "trastuzumab", "isotretinoin", "valproic acid", "apixaban"):
        if tera in DRUG_BY_INN_EN:
            assert classify_pregnancy_alert_tier(tera, in_pregnancy_alerts_dict=True) == "contraindicated_avoid", f"Teratogen {tera} missed!"

    an_thal = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Talidomida"],
                profile=PatientProfileInput(age_band="18-39", sex="female", pregnant=True, country_iso2="ES"),
                use_live_apis=False,
            )
        )
    )
    assert an_thal.overall_vigilance_level == "priority"
    assert an_thal.drugs[0].actionability_tier == "avoid_modify"

    # Lactation: ciprofloxacin MUST NOT falsely pass as compatible (regression for regex 'compatibles' bug!)
    assert classify_lactation_alert_tier("ciprofloxacin", in_lactation_alerts_dict=True) == "contraindicated_avoid"
    an_cip = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Ciprofloxacino"],
                profile=PatientProfileInput(age_band="18-39", sex="female", lactating=True, country_iso2="ES"),
                use_live_apis=False,
            )
        )
    )
    assert an_cip.overall_vigilance_level == "priority"
    assert an_cip.drugs[0].actionability_tier == "avoid_modify"

    # Lactation: previously false-red compatible drugs MUST stay non-priority
    for comp_es in ("Labetalol", "Enoxaparina", "Sertralina", "Buprenorfina", "Abatacept"):
        an_c = asyncio.run(
            run_analysis(
                AnalyzeRequest(
                    medications=[comp_es],
                    profile=PatientProfileInput(age_band="18-39", sex="female", lactating=True, country_iso2="ES"),
                    use_live_apis=False,
                )
            )
        )
        assert an_c.overall_vigilance_level != "priority", f"Lactation-compatible {comp_es} falsely flagged priority!"


def test_gate24c_pediatric_boxed_warnings_and_child_pugh_c_alignment():
    """Fatal pediatric Boxed Warnings MUST fire avoid_modify; safe hydration notes stay standard;
    Child-Pugh C 1st-line ceiling drugs (acetaminophen, propranolol) emit major dose-cap, NOT critical."""
    for inn, sub in [
        ("benzonatate", "3-5"),
        ("promethazine", "0-2"),
        ("propofol", "6-11"),
        ("ceftriaxone", "0-2"),
        ("brimonidine", "0-2"),
        ("benzocaine", "0-2"),
        ("linaclotide", "0-2"),
        ("codeine", "6-11"),
        ("tramadol", "6-11"),
    ]:
        assert classify_pediatric_alert_tier(inn, sub) == "contraindicated_avoid", f"Pediatric Boxed {inn} ({sub}) missed!"

    an_prom = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Prometazina"],
                profile=PatientProfileInput(age_band="0-17", pediatric_sub_band="0-2", weight_kg=10.0, country_iso2="ES"),
                use_live_apis=False,
            )
        )
    )
    assert an_prom.overall_vigilance_level == "priority"
    assert an_prom.drugs[0].actionability_tier == "avoid_modify"

    # Child-Pugh C ceiling-permitted drugs emit `major` (dose-cap), NEVER `critical`!
    cp_c_prof = PatientProfileInput(
        age_band="40-64", hepatic_status="impaired", hepatic_child_pugh="child_c", care_setting="hospital_ward", country_iso2="ES"
    )
    hs_c = evaluate_hospital_safety([DRUG_BY_INN_EN["acetaminophen"], DRUG_BY_INN_EN["propranolol"]], cp_c_prof)
    for inn in ("acetaminophen", "propranolol"):
        f_cpc = next((f for f in hs_c.findings if f.finding_id == f"hosp:hepatic:cpc_cap:{inn}"), None)
        assert f_cpc is not None and f_cpc.severity == "major", f"Child-Pugh C {inn} should be major dose-cap, got {f_cpc}"

    # Multilingual contraindication axis classifier works cleanly even with English/Portuguese reason strings!
    st_id, _, ax = classify_contraindication_axis("metformin", PatientProfileInput(age_band="65-79", renal_status="severe_ckd", country_iso2="ES"), "Contraindicated in eGFR <30")
    assert st_id == "state:renal" and ax == "renal"
