"""CI Gate 26 (v2.38.0): UCI-200 Hyper-Polypharmacy Fixes + Stateless Longitudinal Rounds (0% PHI).

Permanently locks every clinical safety gap uncovered across 5,509 live 8-hour ICU rounds
(UCI-100 + UCI-100-HyperPoly across 24 distinct critical diseases up to 30 simultaneous drugs)
plus the stateless Abordaje C longitudinal shift layer:
1. Unconditional ESBL septic shock block (`septic_shock_esbl`): ceftriaxone, cefepime,
   ceftazidime, and piperacillin/tazobactam NEVER leak in L1, Bundle, or L2 even when
   replacing a non-carbapenem beta-lactam (e.g. piperacillin/tazobactam + vancomycin).
2. Acute VTE / CAT (`vte_active_acute_lt3m`, `vte_cancer_associated`) heparin H3 parity +
   renal-aware anticoagulant duplication tie-break:
   - Single `heparin` is strictly protected against unbridged `pause_temporary`/`deprescribe`.
   - Duplicated `heparin + enoxaparin` in `severe_ckd / aki_unstable`: NEVER proposes pausing
     UFH (`heparin`); ranks `opt_pause:enoxaparin` first while preserving `heparin`.
   - Duplicated `heparin + enoxaparin` in stable normal renal function: prefers keeping `enoxaparin`.
3. Acute cholestatic / HELLP hepatic injury (`acute_cholestatic`): emits explicit hepatic
   safety alerts for DOACs (`apixaban`/`rivaroxaban`), `labetalol`, and `nifedipine`.
4. Stateless `longitudinal_delta` (`finding_delta`: NEW/ESCALATED/PERSISTENT/RESOLVED +
   fatigue reduction %) and SADMANS `held_pillar_restart_checklist` before & after AKI/NPO resolution.
5. `care_goal="comfort_palliative_let"`: attenuates preventive/long-term/NPO alerts while
   preserving immediate symptomatic hazards and lowering false priority alarm fatigue.
"""

from __future__ import annotations

import asyncio

from app.data.condition_catalog import check_hard_disease_contraindication
from app.engine.analyzer import run_analysis
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import (
    AnalyzeRequest,
    DeclaredConditionContext,
    PatientProfileInput,
    PreviousRoundContextInput,
    RegimenOptimizeRequest,
)


def test_gate26_esbl_unconditional_blocks_l1_bundle_and_l2() -> None:
    """In `septic_shock_esbl`, ceftriaxone/cefepime must NEVER leak even when replacing pip/tazo."""
    blk_ctx, _ = check_hard_disease_contraindication(
        candidate_inn="ceftriaxone",
        action_type="switch_drug",
        active_condition_ids=["septic_shock_esbl"],
        source_inn="piperacillin/tazobactam",
    )
    blk_cef, _ = check_hard_disease_contraindication(
        candidate_inn="cefepime",
        action_type="switch_drug",
        active_condition_ids=["septic_shock_esbl"],
        source_inn="piperacillin/tazobactam",
    )
    assert blk_ctx is True
    assert blk_cef is True

    # Live optimizer test reproducing exact U025 D6 00h ICU readmission case
    prof = PatientProfileInput(
        age_band="18-39",
        country_iso2="PE",
        care_setting="icu",
        renal_status="severe_ckd",
        renal_context="aki_unstable",
        nutritional_flags=["npo_fasting", "hypoalbuminemia_malnutrition"],
    )
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=[
                "Meropenem",
                "Vancomicina",
                "Piperacilina/Tazobactam",
                "Levetiracetam",
                "Noradrenalina",
                "Furosemida",
                "Omeprazol",
            ],
            profile=prof,
            declared_conditions=[
                DeclaredConditionContext(condition_id="septic_shock_esbl", source="clinician_selected"),
                DeclaredConditionContext(condition_id="epilepsy_status_or_refractory", source="clinician_selected"),
            ],
            use_live_apis=False,
        )
    )
    forbidden = {"ceftriaxone", "cefepime", "ceftazidime", "piperacillin/tazobactam"}
    l1_viable = {
        o.replacement_drug_inn_en
        for p in opt.conflict_problems
        for o in p.options
        if o.action_type == "switch_drug" and o.suitability_tier in ("optimal", "good_with_monitoring")
    }
    l2_all = {c.inn_en for p in opt.conflict_problems for c in (p.level2_family_fallback or [])}
    bundle_reps = {
        s.replacement_drug_inn_en
        for s in (opt.default_full_bundle.steps if opt.default_full_bundle else [])
        if s.action_type == "switch_drug"
    }
    assert not (l1_viable & forbidden), f"L1 ESBL leak: {l1_viable & forbidden}"
    assert not (l2_all & forbidden), f"L2 ESBL leak: {l2_all & forbidden}"
    assert not (bundle_reps & forbidden), f"Bundle ESBL leak: {bundle_reps & forbidden}"


def test_gate26_vte_heparin_protection_and_renal_duplication_tiebreak() -> None:
    """Heparin is protected when solo in VTE, and preferred over enoxaparin when duplicated in severe AKI."""
    # 1. Solo heparin pause MUST be blocked by H3 in acute VTE & CAT
    blk_vte, _ = check_hard_disease_contraindication(
        candidate_inn=None,
        action_type="pause_temporary",
        active_condition_ids=["vte_active_acute_lt3m"],
        source_inn="heparin",
        remaining_regimen_inns={"meropenem", "furosemide"},
    )
    blk_cat, _ = check_hard_disease_contraindication(
        candidate_inn=None,
        action_type="pause_temporary",
        active_condition_ids=["vte_cancer_associated"],
        source_inn="heparin",
        remaining_regimen_inns={"meropenem"},
    )
    assert blk_vte is True
    assert blk_cat is True

    # 2. Duplicated heparin + enoxaparin in severe_ckd/aki_unstable -> NEVER pause heparin; offer pausing enoxaparin!
    prof_aki = PatientProfileInput(
        age_band="65-79",
        country_iso2="CO",
        care_setting="icu",
        renal_status="severe_ckd",
        renal_context="aki_unstable",
    )
    opt_aki = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Heparina", "Enoxaparina", "Meropenem", "Furosemida", "Pantoprazol"],
            profile=prof_aki,
            declared_conditions=[
                DeclaredConditionContext(condition_id="vte_active_acute_lt3m", source="clinician_selected"),
            ],
            use_live_apis=False,
        )
    )
    all_opt_ids = {o.option_id for p in opt_aki.conflict_problems for o in p.options}
    assert "opt_pause:heparin" not in all_opt_ids, "Must NEVER pause UFH heparin in severe AKI when duplicated with enoxaparin"
    assert "opt_pause:enoxaparin" in all_opt_ids, "Must allow pausing renally bioaccumulating enoxaparin while keeping UFH heparin"

    # 3. Duplicated heparin + enoxaparin in normal stable renal function -> prefer keeping enoxaparin (pause heparin)!
    prof_ok = PatientProfileInput(
        age_band="40-64",
        country_iso2="CO",
        care_setting="hospital_ward",
        renal_status="normal",
        renal_context="none",
    )
    opt_ok = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Heparina", "Enoxaparina", "Pantoprazol", "Amlodipino"],
            profile=prof_ok,
            declared_conditions=[
                DeclaredConditionContext(condition_id="vte_active_acute_lt3m", source="clinician_selected"),
            ],
            use_live_apis=False,
        )
    )
    all_ok_ids = {o.option_id for p in opt_ok.conflict_problems for o in p.options}
    assert "opt_pause:heparin" in all_ok_ids
    assert "opt_pause:enoxaparin" not in all_ok_ids


def test_gate26_acute_cholestatic_hellp_hepatic_coverage() -> None:
    """Obstetric HELLP / acute cholestatic injury must trigger hepatic alerts for DOACs, labetalol, and nifedipine."""
    prof = PatientProfileInput(
        age_band="18-39",
        sex="female",
        pregnant=True,
        country_iso2="CO",
        care_setting="icu",
        hepatic_status="impaired",
        hepatic_child_pugh="acute_cholestatic",
        nutritional_flags=["npo_fasting"],
    )
    an = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Labetalol", "Nifedipino", "Sulfato de magnesio", "Enoxaparina", "Apixabán"],
                profile=prof,
                use_live_apis=False,
            )
        )
    )
    assert an.hospital_safety is not None
    hep_by_inn = {f.drug_inn_en: f.severity for f in an.hospital_safety.findings if f.axis == "hepatic"}
    assert hep_by_inn.get("apixaban") == "critical"
    assert hep_by_inn.get("labetalol") == "major"
    assert hep_by_inn.get("nifedipine") == "moderate"


def test_gate26_longitudinal_round_delta_and_sadmans_restart_checklist() -> None:
    """Stateless shift-to-shift `longitudinal_delta` separates NEW/ESCALATED/PERSISTENT/RESOLVED & SADMANS restarts."""
    # Round 1 (ICU AKI + NPO)
    prof_r1 = PatientProfileInput(
        age_band="65-79",
        country_iso2="CO",
        care_setting="icu",
        renal_status="moderate_ckd",
        renal_context="aki_unstable",
        nutritional_flags=["npo_fasting"],
    )
    r1 = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Meropenem", "Vancomicina", "Furosemida", "Pantoprazol"],
                profile=prof_r1,
                use_live_apis=False,
            )
        )
    )
    assert r1.hospital_safety is not None
    prev_ids = [f.finding_id for f in r1.hospital_safety.findings]
    prev_sevs = {f.finding_id: f.severity for f in r1.hospital_safety.findings}

    # Round 2 (same ICU AKI + NPO, adds Piperacillin/Tazobactam -> 1 NEW critical synergy, prior alerts PERSISTENT!)
    r2 = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Meropenem", "Vancomicina", "Piperacilina/Tazobactam", "Furosemida", "Pantoprazol"],
                profile=prof_r1,
                previous_round_context=PreviousRoundContextInput(
                    previous_round_label="Turno 00:00",
                    previous_alert_ids=prev_ids,
                    previous_alert_severities=prev_sevs,
                    held_home_medications=["Enalapril", "Empagliflozina", "Metformina"],
                    was_aki_or_npo_previously=True,
                ),
                use_live_apis=False,
            )
        )
    )
    assert r2.longitudinal_delta is not None
    assert len(r2.longitudinal_delta.new_alert_ids) >= 1
    assert len(r2.longitudinal_delta.persistent_alert_ids) >= 1
    assert r2.longitudinal_delta.fatigue_reduction_pct > 0.0
    # During active AKI + NPO, all 3 SADMANS pillars must report defer_acute_barrier_active
    assert len(r2.longitudinal_delta.held_pillar_restart_checklist) == 3
    assert all(
        item.restart_readiness == "defer_acute_barrier_active"
        for item in r2.longitudinal_delta.held_pillar_restart_checklist
    )

    # Round 3 (stabilized on hospital_ward, AKI & NPO resolved -> SADMANS ready_for_clinician_review!)
    prof_r3 = PatientProfileInput(
        age_band="65-79",
        country_iso2="CO",
        care_setting="hospital_ward",
        renal_status="moderate_ckd",
        renal_context="none",
        nutritional_flags=[],
    )
    r3 = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Levetiracetam", "Pantoprazol", "Atorvastatina"],
                profile=prof_r3,
                previous_round_context=PreviousRoundContextInput(
                    previous_round_label="Turno UCI previo",
                    previous_alert_ids=prev_ids,
                    previous_alert_severities=prev_sevs,
                    held_home_medications=["Enalapril", "Empagliflozina", "Metformina"],
                    was_aki_or_npo_previously=True,
                ),
                use_live_apis=False,
            )
        )
    )
    assert r3.longitudinal_delta is not None
    assert len(r3.longitudinal_delta.resolved_alert_ids) >= 1
    assert all(
        item.restart_readiness == "ready_for_clinician_review"
        for item in r3.longitudinal_delta.held_pillar_restart_checklist
    )


def test_gate26_comfort_palliative_let_attenuates_preventive_noise() -> None:
    """`care_goal='comfort_palliative_let'` attenuates preventive/NPO/chronic alerts and drops false priority noise."""
    base_kwargs = dict(
        age_band="80+",
        country_iso2="CL",
        care_setting="icu",
        renal_status="severe_ckd",
        renal_context="aki_unstable",
        hepatic_status="impaired",
        hepatic_child_pugh="child_c",
        nutritional_flags=["npo_fasting", "hypoalbuminemia_malnutrition"],
    )
    an_std = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Fentanilo", "Midazolam", "Ondansetrón"],
                profile=PatientProfileInput(**base_kwargs, care_goal="standard"),
                use_live_apis=False,
            )
        )
    )
    an_let = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Fentanilo", "Midazolam", "Ondansetrón"],
                profile=PatientProfileInput(**base_kwargs, care_goal="comfort_palliative_let"),
                use_live_apis=False,
            )
        )
    )
    assert an_std.overall_vigilance_level == "priority"
    assert an_let.hospital_safety is not None
    assert an_let.hospital_safety.care_goal == "comfort_palliative_let"
    assert an_let.hospital_safety.attenuated_findings_count >= 2
    assert an_let.hospital_safety.care_goal_banner_es is not None
    assert an_let.hospital_safety.critical_count <= an_std.hospital_safety.critical_count
    assert an_let.overall_vigilance_level != "priority"


def test_gate26_longitudinal_delta_handles_duplicates_and_allergies_without_500() -> None:
    """Regression guard (v2.38.1): `longitudinal_delta` must handle duplicates + allergies + DDIs + 4-axes cleanly."""
    prof = PatientProfileInput(
        age_band="40-64",
        country_iso2="CO",
        care_setting="icu",
        renal_status="moderate_ckd",
        renal_context="aki_unstable",
        hepatic_status="impaired",
        hepatic_child_pugh="acute_cholestatic",
        nutritional_flags=["npo_fasting"],
        allergies=["penicillin_betalactam"],
    )
    an = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Enoxaparina", "Apixabán", "Amoxicilina", "Labetalol", "Nifedipino"],
                profile=prof,
                previous_round_context=PreviousRoundContextInput(
                    previous_round_label="Turno 00:00",
                    previous_alert_ids=["hosp:hepatic:acute_coag_doac:apixaban"],
                    previous_alert_severities={"hosp:hepatic:acute_coag_doac:apixaban": "critical"},
                    held_home_medications=["Enalapril", "Empagliflozina"],
                ),
                use_live_apis=False,
            )
        )
    )
    assert an.duplicate_alerts, "Expected anticoagulant duplication alert (enoxaparin + apixaban)"
    assert an.allergy_alerts, "Expected penicillin allergy alert (amoxicillin)"
    assert an.longitudinal_delta is not None
    assert any(aid.startswith("dup:") for aid in an.longitudinal_delta.new_alert_ids)
    assert any(aid.startswith("allergy:") for aid in an.longitudinal_delta.new_alert_ids)
    assert "hosp:hepatic:acute_coag_doac:apixaban" in an.longitudinal_delta.persistent_alert_ids


def test_gate26_drug_scoped_canonical_indications_never_return_unrelated_or_raw_strings() -> None:
    """v2.38.3: Every drug's `default_indications` must resolve strictly to canonical `INDICATION_CATALOG` codes."""
    from app.data.conditions_es import INDICATION_CATALOG, resolve_canonical_indications_for_drug
    from app.data.drugs_es import DRUG_BY_INN_EN, DRUG_CATALOG
    from app.data.transversal_meta import get_transversal_meta

    valid_codes = set(INDICATION_CATALOG.keys())
    # Losartan must ONLY map to hypertension_hf (NEVER H. pylori / osteoporosis / insomnia!)
    los = DRUG_BY_INN_EN["losartan"]
    los_inds = resolve_canonical_indications_for_drug(
        get_transversal_meta(los.inn_en, los.therapeutic_class_es).default_indications,
        atc_code=los.atc_code,
        inn_en=los.inn_en,
    )
    assert los_inds == ["hypertension_hf"]

    # Carvedilol must map to canonical codes (NOT raw Spanish strings!)
    carv = DRUG_BY_INN_EN["carvedilol"]
    carv_inds = resolve_canonical_indications_for_drug(
        get_transversal_meta(carv.inn_en, carv.therapeutic_class_es).default_indications,
        atc_code=carv.atc_code,
        inn_en=carv.inn_en,
    )
    assert carv_inds == ["hypertension_hf", "arrhythmia"]

    # Universal invariant across ALL 1,171 catalog drugs: ZERO non-canonical codes
    covered = 0
    for d in DRUG_CATALOG:
        m = get_transversal_meta(d.inn_en, d.therapeutic_class_es)
        resolved = resolve_canonical_indications_for_drug(
            m.default_indications,
            atc_code=d.atc_code,
            inn_en=d.inn_en,
        )
        assert all(c in valid_codes for c in resolved), f"Invalid code on {d.inn_en}: {resolved}"
        if resolved:
            covered += 1
    assert covered >= 850, f"Expected broad canonical indication coverage, got {covered}/{len(DRUG_CATALOG)}"


def test_gate26_http_drugs_search_handles_monotherapy_combos_and_dual_status_without_500() -> None:
    """v2.38.5 regression guard: GET /api/v1/drugs/search must return HTTP 200 on combos, monotherapy & dual-status."""
    from fastapi.testclient import TestClient

    from app.data.conditions_es import INDICATION_CATALOG
    from app.main import app

    valid_codes = set(INDICATION_CATALOG.keys())
    client = TestClient(app)

    queries = [
        "losar",
        "losartan",
        "metfor",
        "amoxi",
        "pylera",
        "exforge",
        "janumet",
        "tapsin",
        "melaton",
        "omep",
        "carved",
        "clopid",
        "atorva",
        "hierro",
    ]
    for q in queries:
        r = client.get(f"/api/v1/drugs/search?q={q}&limit=10&country_iso2=CL&category=all")
        assert r.status_code == 200, f"GET /api/v1/drugs/search?q={q} failed with {r.status_code}: {r.text}"
        items = r.json()
        assert isinstance(items, list) and len(items) >= 1, f"Expected hits for q={q}"
        for item in items:
            assert all(c in valid_codes for c in item.get("default_indications", [])), (
                f"Non-canonical indication on search hit {item.get('inn_en')}: {item.get('default_indications')}"
            )

    # Specifically verify `losar` includes Losartán monotherapy with ONLY hypertension_hf + combo hits without 500
    r_los = client.get("/api/v1/drugs/search?q=losar&limit=10&country_iso2=CL&category=all")
    assert r_los.status_code == 200
    los_hits = r_los.json()
    los_mono = next((x for x in los_hits if x.get("inn_en") == "losartan" and not x.get("is_combo")), None)
    assert los_mono is not None
    assert los_mono["default_indications"] == ["hypertension_hf"]
    assert any(x.get("is_combo") for x in los_hits), "Expected FDC combo hit (e.g. Losartan+HCTZ) in q=losar"



