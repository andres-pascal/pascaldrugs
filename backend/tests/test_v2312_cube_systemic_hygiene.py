"""Cube-Wide Systemic Hygiene & Pharmacology Regression Suite (v2.31.2).

Validates every systemic cure across the entire 1,170-INN / 303-FDC Knowledge Cube:
1. 0 false slash-split duplications or unresolved names across ALL 1,170 INNs (ES/EN/PT) & 303 FDC combos.
2. 0 runtime `resolution_owner="patient_self"` crashes across ALL curated DDIs.
3. All 3 Class-Level DDI Safety Nets (myelosuppression/agranulocytosis, dual systemic immunosuppression
   with intentional-combo & transplant exemptions, and oral polyvalent cation chelation).
4. Same-class duplication parity, moderate 4-axis suitability guardrails, nephroprotective RAAS protection,
   non-false-clashing N03AX dual AED verification, and Tier-1 posology coverage for Almagato & substitutes.
5. 0 orphan `linked_lab_exam_ids` & drug-specific (non-boilerplate) 4-Axis hospital safety copy.
"""

from __future__ import annotations

import asyncio

from app.data.ddi_curated import CURATED_DDIS
from app.data.drugs_es import (
    COMBO_CATALOG,
    DRUG_BY_INN_EN,
    DRUG_CATALOG,
    find_local_drug,
    split_multi_drug_input,
)
from app.data.lab_reference_catalog import LAB_EXAM_BY_ID
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.engine.ddi_engine import analyze_concomitant_interactions
from app.engine.hospital_safety_engine import evaluate_hospital_safety
from app.engine.normalizer import normalize_drugs
from app.engine.regimen_optimizer import (
    ALL_OPTIMIZER_FUNCTION_INNS,
    _dup_groups_for_drug,
    run_regimen_optimization,
)
from app.i18n.drug_names import get_drug_display_name
from app.schemas import PatientProfileInput, RegimenOptimizeRequest


def _norm_sync(meds: list[str], country: str = "CL"):
    return asyncio.run(normalize_drugs(meds, country, use_live=False))[0]


def test_v2312_zero_slash_split_failures_across_all_1170_inns_and_303_combos():
    """Every INN (full & paren-stripped in ES/EN/PT) and every FDC brand must parse without false splits."""
    bad_drugs: list[tuple[str, str, str, object]] = []
    for entry in DRUG_CATALOG:
        disp_en = get_drug_display_name(entry.inn_en, entry.inn_es, "en")
        disp_pt = get_drug_display_name(entry.inn_en, entry.inn_es, "pt")
        for label, raw in (
            ("es_full", entry.inn_es),
            ("es_clean", entry.inn_es.split(" (")[0].strip()),
            ("en_clean", disp_en.split(" (")[0].strip()),
            ("pt_clean", disp_pt.split(" (")[0].strip()),
        ):
            parts = split_multi_drug_input(raw)
            if len(parts) != 1:
                bad_drugs.append((entry.inn_en, label, raw, parts))
                continue
            hit, _ = find_local_drug(parts[0])
            if hit is None or hit.inn_en != entry.inn_en:
                bad_drugs.append((entry.inn_en, label, raw, hit.inn_en if hit else None))
    assert not bad_drugs, f"Slash/display resolution regressions: {bad_drugs[:10]}"

    bad_combos: list[tuple[str, str, list[str]]] = []
    for combo in COMBO_CATALOG:
        clean = combo.brand_display.split(" (")[0].strip()
        if clean.lower() in ("antigripal combinado", "anticonceptivo oral combinado"):
            continue
        parts = split_multi_drug_input(clean)
        if len(parts) != 1:
            bad_combos.append((combo.brand_display, clean, parts))
    assert not bad_combos, f"FDC slash-split regressions: {bad_combos[:10]}"

    # Intentional multi-drug user queries MUST still split properly!
    assert split_multi_drug_input("Lipitor + Atorvastatina") == ["Lipitor", "Atorvastatina"]
    assert split_multi_drug_input("Omeprazol + Ibuprofeno") == ["Omeprazol", "Ibuprofeno"]


def test_v2312_zero_patient_self_curated_ddi_crashes():
    """All curated DDIs must have schema-valid resolution_owner and run cleanly without Pydantic crashes."""
    valid_owners = {"prescriber", "pharmacist", "shared"}
    invalid = [
        (d.drug_a_en, d.drug_b_en, d.resolution_owner)
        for d in CURATED_DDIS
        if d.resolution_owner not in valid_owners
    ]
    assert not invalid, f"Curated DDIs with invalid resolution_owner: {invalid[:10]}"

    prof = PatientProfileInput()
    for pair in (
        ["Baloxavir marboxil", "Carbonato de calcio"],
        ["Limeciclina", "Sulfato ferroso"],
        ["Norfloxacino", "Carbonato de calcio"],
    ):
        drugs = _norm_sync(pair)
        findings, _, _, _ = analyze_concomitant_interactions(drugs, prof)
        assert findings, f"Expected valid interaction without crash for {pair}"


def test_v2312_three_class_level_ddi_safety_nets():
    """Verify myelosuppression stacking, dual systemic immunosuppression (w/ exemptions), and cation chelation."""
    prof = PatientProfileInput()

    # 1. Myelosuppression / agranulocytosis stacking
    f_meta_mmf, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Metamizol", "Micofenolato"]), prof)
    assert any(f.severity == "major" and "agranulocit" in f.title_es.lower() for f in f_meta_mmf)

    f_cloz_fing, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Clozapina", "Fingolimod"]), prof)
    assert any(f.severity == "major" for f in f_cloz_fing)

    # 2. Dual systemic immunosuppression
    f_ocre_mmf, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Ocrelizumab", "Micofenolato"]), prof)
    assert any(f.severity == "major" and not f.is_often_intentional for f in f_ocre_mmf)

    f_mtx_ada, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Metotrexato", "Adalimumab"]), prof)
    assert any(f.severity == "moderate" and f.is_often_intentional for f in f_mtx_ada)

    # Transplant gold-standard backbone MUST remain exempt!
    f_tac_mmf, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Tacrolimus", "Micofenolato"]), prof)
    assert not any("inmunosupres" in f.title_es.lower() for f in f_tac_mmf)

    # 3. Oral polyvalent cation chelation
    f_alm_mmf, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Almagato", "Micofenolato"]), prof)
    assert any(f.severity == "moderate" and f.spacing_solvable for f in f_alm_mmf)

    f_alm_cipro, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Almagato", "Ciprofloxacino"]), prof)
    assert any(f.severity == "major" and f.spacing_solvable for f in f_alm_cipro)

    f_alm_ral, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Almagato", "Raltegravir"]), prof)
    assert any(f.severity == "major" and not f.spacing_solvable for f in f_alm_ral)

    f_fe_ldopa, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Sulfato ferroso", "Levodopa"]), prof)
    assert any(f.severity == "moderate" and f.spacing_solvable for f in f_fe_ldopa)

    # Almagato + Levodopa must NOT false-positive (iron-only catechol chelation)
    f_alm_ldopa, _, _, _ = analyze_concomitant_interactions(_norm_sync(["Almagato", "Levodopa"]), prof)
    assert not any("quelación" in f.title_es.lower() for f in f_alm_ldopa)


def test_v2312_nine_drug_hospitalario_optimizer_and_duplication_parity():
    """Verify the user's exact 9-drug Hospitalario case + zero false N03AX clash + Almagato Tier-1 posology."""
    assert "almagate" in POSOLOGY_CURATED_TIER1
    assert len(POSOLOGY_CURATED_TIER1["almagate"].typical_regimens) >= 2
    assert all(inn in DRUG_BY_INN_EN for inn in ALL_OPTIMIZER_FUNCTION_INNS)

    # Same-class duplication parity: HCTZ/indapamide & amlodipine/lercanidipine collide; levetiracetam/lamotrigine do NOT!
    assert {c for c, _ in _dup_groups_for_drug("hydrochlorothiazide")} & {c for c, _ in _dup_groups_for_drug("indapamide")}
    assert {c for c, _ in _dup_groups_for_drug("amlodipine")} & {c for c, _ in _dup_groups_for_drug("lercanidipine")}
    assert not ({c for c, _ in _dup_groups_for_drug("levetiracetam")} & {c for c, _ in _dup_groups_for_drug("lamotrigine")})
    assert not ({c for c, _ in _dup_groups_for_drug("aspirin")} & {c for c, _ in _dup_groups_for_drug("clopidogrel")})
    assert not ({c for c, _ in _dup_groups_for_drug("solifenacin")} & {c for c, _ in _dup_groups_for_drug("mirabegron")})

    req = RegimenOptimizeRequest(
        medications=[
            "Micofenolato", "Losartán", "Amlodipino", "Carvedilol",
            "Hidroclorotiazida", "Omeprazol", "Clopidogrel", "Diclofenaco", "Ocrelizumab",
        ],
        profile=PatientProfileInput(
            renal_status="moderate_ckd",
            metabolic_flags=["hypokalemia"],
            nutritional_flags=["hypoalbuminemia_malnutrition"],
            care_setting="hospital_ward",
        ),
    )
    resp = run_regimen_optimization(req)
    group_by_inn = {g.drug_inn_en: g for g in resp.drug_groups}

    # Diclofenaco is a priority hub; Losartán is caution_specialist (NOT a hub!)
    assert group_by_inn["diclofenac"].is_conflict_hub is True
    assert group_by_inn["losartan"].anchor_protection_tier == "caution_specialist"
    assert group_by_inn["losartan"].is_conflict_hub is False

    # Ocrelizumab + Micofenolato dual immunosuppression is surfaced as a problem
    assert any(
        p.problem_id == "ddi:mycophenolate:ocrelizumab"
        or ("ocrelizumab" in p.involved_drug_inns and "mycophenolate" in p.involved_drug_inns)
        for p in resp.conflict_problems
    )

    # Triple Whammy problem: NEVER suggests Losartán -> Indapamida or Lercanidipino; Paracetamol beats Metamizol!
    tw_prob = next(p for p in resp.conflict_problems if "triple whammy" in p.title_es.lower())
    tw_option_ids = [o.option_id for o in tw_prob.options]
    assert "opt_swap:losartan_to_indapamide" not in tw_option_ids
    assert "opt_swap:losartan_to_lercanidipine" not in tw_option_ids
    assert tw_prob.options[0].replacement_drug_inn_en == "acetaminophen"


def test_v2312_four_axis_zero_orphan_lab_ids_and_drug_specific_copy():
    """Validate 0 orphan linked_lab_exam_ids and zero misdirected multi-drug boilerplate across 4-Axis hospital engine."""
    valid_lab_ids = set(LAB_EXAM_BY_ID.keys())

    # 1. User's hypoalbuminemia / malnutrition case: Diclofenac & Mycophenolate drug-specific copy
    drugs_case = _norm_sync(["Diclofenaco", "Micofenolato", "Hidroclorotiazida", "Fenitoína"])
    prof_mal = PatientProfileInput(
        renal_status="moderate_ckd",
        metabolic_flags=["hypokalemia"],
        nutritional_flags=["hypoalbuminemia_malnutrition", "enteral_tube_sng_peg"],
        care_setting="hospital_ward",
    )
    hs_mal = evaluate_hospital_safety(drugs_case, prof_mal, lang="es")
    for f in hs_mal.findings:
        for lid in f.linked_lab_exam_ids:
            assert lid in valid_lab_ids, f"Orphan linked_lab_exam_id {lid!r} in {f.finding_id}"

    diclo_mal = next(f for f in hs_mal.findings if f.finding_id == "hosp:nutrition:malnutrition_lean:diclofenac")
    diclo_blob = f"{diclo_mal.clinical_detail_es} {diclo_mal.action_cue_es}".lower()
    assert "paracetamol" not in diclo_blob and "glutatión" not in diclo_blob and "digoxin" not in diclo_blob

    mmf_alb = next(f for f in hs_mal.findings if f.finding_id == "hosp:nutrition:albumin_free:mycophenolate")
    mmf_blob = f"{mmf_alb.clinical_detail_es} {mmf_alb.action_cue_es}".lower()
    assert "fenitoína" not in mmf_blob and "valproato" not in mmf_blob and "inr" not in mmf_blob

    # 2. Metabolic acidosis, hypomagnesemia, hyperglycemia, hypoglycemia, and TPN cyclosporine
    drugs_icu = _norm_sync(["Metformina", "Furosemida", "Prednisona", "Propranolol", "Timolol", "Ciclosporina", "Empagliflozina"])
    prof_icu = PatientProfileInput(
        metabolic_flags=["metabolic_acidosis", "hypomagnesemia", "hyperglycemia_dka", "hypoglycemia_risk"],
        nutritional_flags=["parenteral_nutrition_tpn"],
        care_setting="icu",
    )
    hs_icu = evaluate_hospital_safety(drugs_icu, prof_icu, lang="es")
    for f in hs_icu.findings:
        for lid in f.linked_lab_exam_ids:
            assert lid in valid_lab_ids, f"Orphan linked_lab_exam_id {lid!r} in {f.finding_id}"

    met_ac = next(f for f in hs_icu.findings if f.finding_id == "hosp:metabolic:acidosis:metformin")
    assert "pris" not in met_ac.title_es.lower() and "cpk" not in met_ac.linked_lab_exam_ids

    emp_ac = next(f for f in hs_icu.findings if f.finding_id == "hosp:metabolic:acidosis:empagliflozin")
    assert emp_ac.severity == "critical"

    fur_mg = next(f for f in hs_icu.findings if f.finding_id == "hosp:metabolic:hypomg:furosemide")
    assert "ibp" not in fur_mg.action_cue_es.lower()

    pred_glu = next(f for f in hs_icu.findings if f.finding_id == "hosp:metabolic:hyperglu:prednisone")
    assert "isglt2" not in pred_glu.action_cue_es.lower() and "metformina" not in pred_glu.action_cue_es.lower()

    prop_hypo = next(f for f in hs_icu.findings if f.finding_id == "hosp:metabolic:hypoglu:propranolol")
    assert "sulfonilurea" not in prop_hypo.action_cue_es.lower()

    tim_hypo = next(f for f in hs_icu.findings if f.finding_id == "hosp:metabolic:hypoglu:timolol")
    assert tim_hypo.mechanism_code == "hypoglycemia_masking"

    # Cyclosporine must emit BOTH tpn_lipid AND tpn_ysite (no elif shadowing!)
    csa_ids = {f.finding_id for f in hs_icu.findings if f.drug_inn_en == "cyclosporine"}
    assert "hosp:nutrition:tpn_lipid:cyclosporine" in csa_ids
    assert "hosp:nutrition:tpn_ysite:cyclosporine" in csa_ids
