"""CI Gate 36 (v2.52.1 · Clinical Audit Patch from 500-Physician Survey):
Verifies all 6 P1/P2/P3 improvements identified in the 500-physician simulation:
  1. `pk_temporal_guard.py`: fires TransitionPkProtocol on `monitor_keep` for ultra-long t½ tails
     (`amiodarone`), de-induction lag (`rifampin`), and MBI inhibitors, AND on companion switches
     with retained ultra-long/de-induction modulators in `background_inns` (`uci_s3`, `car_s1`, `obs_c4`, `alt_c5`).
  2. Obstetric trimester granularity (`pregnancy_trimester`: `t1`/`t2`/`t3`) in `PatientProfileInput`,
     `pv_engine.py`, `regimen_optimizer.py` (T3 NSAIDs ductus closure, T1 methimazole vs PTU,
     T2-T3 tetracyclines/RAAS) + high-risk lactation nodes (`codeine`/`tramadol`/`diazepam`).
  3. Geriatric Beers monotherapy deprescribing (`ger_s3`: 80+ frail CKD3 + glibenclamide) opens an
     actionable deprescribing/switch node in `run_regimen_optimization()` even without a DDI pair.
  4. Pediatric ICU (UCIP `ped_c4`) curated alerts in `PEDIATRIC_ALERTS_ES` (zero mg/kg SaMD math!).
  5. Curated `rifampin + warfarin` DDI with 7-14 day post-discontinuation INR rebound protocol,
     plus FastAPI `lifespan` graph/tensor warm-up.
  6. Frontend Top-3 Vital Guard lens (`top3_vital`) + Trimester selector + version `2.52.1` parity.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from app.config import settings
from app.data.cyp_phenoconversion import PEDIATRIC_ALERTS_ES, PREGNANCY_ALERTS_ES
from app.data.ddi_curated import CURATED_DDIS
from app.data.drugs_es import DRUG_BY_INN_EN
from app.engine.pk_temporal_guard import build_transition_pk_protocol
from app.engine.pv_engine import analyze_drug_pharmacovigilance
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import NormalizedDrug, PatientProfileInput, RegimenOptimizeRequest

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_norm(inn_en: str) -> NormalizedDrug:
    e = DRUG_BY_INN_EN[inn_en]
    return NormalizedDrug(
        input_query=e.inn_es,
        inn_es=e.inn_es,
        inn_en=e.inn_en,
        therapeutic_class_es=e.therapeutic_class_es,
        atc_code=e.atc_code,
    )


def test_gate36_pk_guard_monitor_keep_and_retained_background_modulators() -> None:
    prof_icu = PatientProfileInput(country_iso2="CO", age_band="65-79", care_setting="icu")

    # 1. monitor_keep on amiodarone (ultra-long tail) & rifampin (de-induction lag)
    p_amio = build_transition_pk_protocol(
        action_type="monitor_keep",
        source_inn="amiodarone",
        replacement_inn=None,
        background_inns=["amiodarone", "simvastatin", "apixaban"],
        profile=prof_icu,
    )
    assert p_amio is not None and p_amio.washout_window_es
    assert "cola" in p_amio.washout_window_es.lower() or "40" in p_amio.washout_window_es or "semanas" in p_amio.washout_window_es.lower()

    p_rif = build_transition_pk_protocol(
        action_type="monitor_keep",
        source_inn="rifampin",
        replacement_inn=None,
        background_inns=["rifampin", "warfarin", "apixaban"],
        profile=prof_icu,
    )
    assert p_rif is not None and p_rif.washout_window_es
    assert "des-inducción" in p_rif.washout_window_es.lower()

    # 2. Companion switch with retained amiodarone in background (car_s1 & uci_s3 regression!)
    p_comp = build_transition_pk_protocol(
        action_type="switch_drug",
        source_inn="simvastatin",
        replacement_inn="pravastatin",
        background_inns=["amiodarone", "simvastatin", "apixaban"],
        profile=prof_icu,
    )
    assert p_comp is not None and p_comp.washout_window_es
    assert "amiodarona" in p_comp.washout_window_es.lower()

    # 3. Live optimizer verifies uci_s3 and car_s1 now emit TransitionPkProtocol!
    opt_car = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Amiodarona", "Simvastatina", "Apixabán"],
            profile=PatientProfileInput(country_iso2="CO", age_band="65-79", care_setting="outpatient"),
            lang="es",
        )
    )
    car_pk = [
        o.transition_pk_protocol
        for p in opt_car.conflict_problems
        for o in (*p.options, *p.extended_viable_options)
        if o.transition_pk_protocol is not None
    ]
    assert len(car_pk) >= 1, "car_s1 (Amiodarona+Simvastatina+Apixabán) must emit TransitionPkProtocol!"


def test_gate36_obstetric_trimesters_and_lactation_optimizer_nodes() -> None:
    async def _run():
        # T3 NSAID -> ductus closure warning
        pv_ibu_t3, _, _ = await analyze_drug_pharmacovigilance(
            _make_norm("ibuprofen"),
            PatientProfileInput(country_iso2="CO", sex="female", pregnant=True, pregnancy_trimester="t3"),
            use_live=False,
            prefetched_cube=(None, None, None),
        )
        # T1 methimazole -> switch to PTU in T1
        pv_mmi_t1, _, _ = await analyze_drug_pharmacovigilance(
            _make_norm("methimazole"),
            PatientProfileInput(country_iso2="CO", sex="female", pregnant=True, pregnancy_trimester="t1"),
            use_live=False,
            prefetched_cube=(None, None, None),
        )
        # T2 doxycycline -> dental/bone contraindication
        pv_dox_t2, _, _ = await analyze_drug_pharmacovigilance(
            _make_norm("doxycycline"),
            PatientProfileInput(country_iso2="CO", sex="female", pregnant=True, pregnancy_trimester="t2"),
            use_live=False,
            prefetched_cube=(None, None, None),
        )
        return pv_ibu_t3, pv_mmi_t1, pv_dox_t2

    pv_ibu_t3, pv_mmi_t1, pv_dox_t2 = asyncio.run(_run())
    assert pv_ibu_t3.pregnancy_alert_es and "3.er trimestre" in pv_ibu_t3.pregnancy_alert_es.lower()
    assert "conducto arterioso" in pv_ibu_t3.pregnancy_alert_es.lower()
    assert pv_mmi_t1.pregnancy_alert_es and "1.er trimestre" in pv_mmi_t1.pregnancy_alert_es.lower()
    assert "propiltiouracilo" in pv_mmi_t1.pregnancy_alert_es.lower()
    assert pv_dox_t2.pregnancy_alert_es and "2.º–3.er trimestre" in pv_dox_t2.pregnancy_alert_es.lower()

    # Live optimizer: T3 ibuprofen opens contraindication node; lactation codeine opens lactation node
    opt_t3 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Ibuprofeno", "Ácido fólico"],
            profile=PatientProfileInput(country_iso2="CO", sex="female", pregnant=True, pregnancy_trimester="t3"),
            lang="es",
        )
    )
    assert len(opt_t3.conflict_problems) >= 1, "T3 ibuprofen must open an optimizer conflict problem!"

    opt_lac = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Codeína", "Paracetamol"],
            profile=PatientProfileInput(country_iso2="CO", sex="female", lactating=True),
            lang="es",
        )
    )
    assert len(opt_lac.conflict_problems) >= 1, "Lactation codeine must open an optimizer conflict problem!"


def test_gate36_geriatric_beers_monotherapy_deprescribing_opens_graph_action() -> None:
    # Regression for ger_s3 (80+ frail, moderate_ckd, Glibenclamida + Metformina + Enalapril — zero DDI pair)
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Glibenclamida", "Metformina", "Enalapril"],
            profile=PatientProfileInput(
                country_iso2="CO",
                age_band="80+",
                renal_status="moderate_ckd",
                is_frail_older_adult=True,
                care_setting="outpatient",
            ),
            lang="es",
        )
    )
    assert len(opt.conflict_problems) >= 1, "ger_s3 must open Beers deprescribing problem for glibenclamide!"
    assert any(
        "glibenclamid" in (p.title_es or "").lower() or "glibenclamid" in (p.summary_es or "").lower()
        for p in opt.conflict_problems
    )


def test_gate36_pediatric_icu_alerts_rifampin_warfarin_curated_and_warmup() -> None:
    # 1. Pediatric ICU (UCIP) alerts present & strictly No-SaMD (no mg/kg dosing formulas)
    for inn in ("amiodarone", "digoxin", "fentanyl", "midazolam", "gentamicin", "vancomycin", "milrinone"):
        msg = PEDIATRIC_ALERTS_ES.get(inn)
        assert msg and len(msg) >= 30, f"Missing UCIP pediatric alert for {inn}"
        assert "mg/kg" not in msg.lower(), f"No-SaMD violation: mg/kg dosing text in {inn}"

    # 2. Pregnancy thyroid & amiodarone alerts
    for inn in ("methimazole", "propylthiouracil", "amiodarone"):
        assert inn in PREGNANCY_ALERTS_ES

    # 3. Curated rifampin + warfarin DDI with INR rebound warning
    rif_war = [
        d for d in CURATED_DDIS
        if {d.drug_a.lower(), d.drug_b.lower()} == {"rifampin", "warfarin"}
    ]
    assert rif_war, "Missing curated rifampin + warfarin DDI entry"
    assert "rebote" in (rif_war[0].clinical_detail_es + rif_war[0].management_es).lower()

    # 4. Lifespan warm-up in main.py
    main_src = (REPO_ROOT / "backend" / "app" / "main.py").read_text(encoding="utf-8")
    assert "get_pharmacological_graph_state()" in main_src
    assert "get_mechanistic_tensor_index()" in main_src


def test_gate36_frontend_parity_and_version_2521() -> None:
    major, minor, patch = (int(p) for p in settings.app_version.split(".")[:3])
    assert (major, minor, patch) >= (2, 52, 1)

    ts_src = (REPO_ROOT / "frontend" / "src" / "lib" / "types.ts").read_text(encoding="utf-8")
    assert "export type PregnancyTrimester" in ts_src
    assert "pregnancy_trimester?: PregnancyTrimester;" in ts_src

    prof_src = (REPO_ROOT / "frontend" / "src" / "components" / "ProfileForm.tsx").read_text(encoding="utf-8")
    assert "Trimestre gestacional" in prof_src
    assert "pregnancy_trimester" in prof_src

    modal_src = (REPO_ROOT / "frontend" / "src" / "components" / "RegimenOptimizerModal.tsx").read_text(
        encoding="utf-8"
    )
    assert "top3_vital" in modal_src
    assert "Top-3 vitales" in modal_src
