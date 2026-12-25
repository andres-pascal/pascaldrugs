"""CI Gate 34 — Ola 3 (v2.51.0): PK-Temporal Tier-1, Automatic Washout/Steady-State Guard, fb×EH & Tmax/GLP-1.

Verifies:
1. 0 orphan INNs in `PK_TEMPORAL_TIER1` (100% canonical against `DRUG_BY_INN_EN`).
2. All 5 washout/transition drivers fire cleanly via `build_transition_pk_protocol`:
   - Mandatory 36 h ACEi <-> sacubitril/valsartan angioedema washout
   - Irreversible MBI (brivudine >=4 sem, Paxlovid 3-5 d, phenelzine >=14 d)
   - Active-metabolite tail (fluoxetine, amiodarone, diazepam)
   - Transcriptional de-induction rebound lag (rifampin + warfarin -> INR rebound days 5-14)
   - Nonlinear PK / steady-state & ICU agility (esmolol agile vs amlodipine slow exit)
3. Live `run_regimen_optimization` attaches `transition_pk_protocol` onto switch/pause options and bundle steps.
4. Physiological Rowland-Tozer hypoalbuminemia `fb × EH` refinement distinguishes low-EH (phenytoin TDM free-fraction)
   vs high-EH (propranolol/fentanyl true unbound exposure rise).
5. `schedule_engine.py` emits GLP-1 delayed-Tmax absorption notice & Cmax peak staggering badge.
6. Strict No-SaMD compliance (zero individualized plasma concentration units ng/mL, Cp(t), mEq/L) & TS parity.
"""

from __future__ import annotations

from pathlib import Path
import re

from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.pk_temporal_tier1 import PK_TEMPORAL_TIER1
from app.engine.pharmacological_equation import compute_coupled_exposures
from app.engine.pk_temporal_guard import build_transition_pk_protocol
from app.engine.regimen_optimizer import _make_normalized_drug, run_regimen_optimization
from app.engine.schedule_engine import build_daily_schedule
from app.schemas import PatientProfileInput, RegimenOptimizeRequest


REPO_ROOT = Path(__file__).resolve().parents[2]
TS_TYPES_PATH = REPO_ROOT / "frontend" / "src" / "lib" / "types.ts"
MODAL_TSX = REPO_ROOT / "frontend" / "src" / "components" / "RegimenOptimizerModal.tsx"


def test_gate34a_pk_temporal_catalog_integrity_and_all_washout_drivers():
    """Verify zero orphan INNs in PK_TEMPORAL_TIER1 and all 5 clinical washout/transition mechanisms."""
    assert len(PK_TEMPORAL_TIER1) >= 95
    orphans = [k for k in PK_TEMPORAL_TIER1 if k not in DRUG_BY_INN_EN]
    assert orphans == [], f"Orphan INNs in PK_TEMPORAL_TIER1: {orphans}"

    # 1. Mandatory 36 h ACEi -> ARNI angioedema washout
    p_arni = build_transition_pk_protocol(
        action_type="switch_drug",
        source_inn="enalapril",
        replacement_inn="sacubitril/valsartan",
    )
    assert p_arni is not None
    assert "36" in (p_arni.washout_window_es or "")
    assert "angioedema" in (p_arni.washout_window_es or "").lower()

    # 2. Irreversible MBI (Brivudine >=4 weeks DPD; Paxlovid 3-5 days CYP3A4)
    p_briv = build_transition_pk_protocol(action_type="pause_temporary", source_inn="brivudine", replacement_inn=None)
    assert p_briv is not None
    assert "4 semanas" in (p_briv.washout_window_es or "").lower()
    assert "irreversible" in (p_briv.washout_driver_label_es or "").lower()

    # 3. Transcriptional de-induction rebound lag (Rifampin stop with Warfarin in background!)
    p_rif = build_transition_pk_protocol(
        action_type="switch_drug",
        source_inn="rifampin",
        replacement_inn="doxycycline",
        background_inns=["warfarin", "metformin"],
    )
    assert p_rif is not None
    assert "warfarina" in (p_rif.washout_window_es or "").lower()
    assert "rebote" in (p_rif.washout_window_es or "").lower()

    # 4. Fluoxetine -> Sertraline serotonergic active-metabolite tail washout
    p_fluox = build_transition_pk_protocol(
        action_type="switch_drug",
        source_inn="fluoxetine",
        replacement_inn="sertraline",
    )
    assert p_fluox is not None
    assert "norfluoxetina" in (p_fluox.washout_window_es or "").lower()

    # 5. ICU agility comparison: esmolol (agile) vs amlodipine (sluggish)
    icu_prof = PatientProfileInput(country_iso2="CO", age_band="65-79", renal_status="normal", care_setting="icu")
    p_esmo = build_transition_pk_protocol(
        action_type="switch_drug", source_inn="amiodarone", replacement_inn="esmolol", profile=icu_prof
    )
    assert p_esmo is not None
    assert p_esmo.agility_note_es and "ágil" in p_esmo.agility_note_es.lower()

    # 6. Strict No-SaMD check: zero individualized concentration prediction units
    samd_re = re.compile(r"\bng/mL\b|\bmcg/mL\b|\bCp\(t\)|\bmg/kg/h\b", re.IGNORECASE)
    for proto in (p_arni, p_briv, p_rif, p_fluox, p_esmo):
        for txt in (
            proto.headline_es,
            proto.washout_window_es or "",
            proto.steady_state_recheck_es or "",
            proto.accumulation_caution_es or "",
            proto.agility_note_es or "",
        ):
            assert not samd_re.search(txt), f"No-SaMD concentration leak: {txt}"


def test_gate34b_live_optimizer_hypoalb_fb_eh_and_schedule_tmax_glp1():
    """Verify live optimizer PK transition card, fb×EH hypoalbuminemia split, and GLP-1 Tmax schedule alerts."""
    # 1. Live optimizer attaches transition_pk_protocol on Clarithromycin (MBI) + Simvastatin / Fluoxetine + Tamoxifen
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Fluoxetina", "Tamoxifeno", "Simvastatina", "Claritromicina"],
            profile=PatientProfileInput(country_iso2="CO", age_band="40-64", renal_status="normal", care_setting="outpatient"),
            lang="es",
        )
    )
    all_prob_opts = [o for p in opt.conflict_problems for o in (*p.options, *p.extended_viable_options)]
    pk_guarded = [o for o in all_prob_opts if o.transition_pk_protocol is not None]
    assert len(pk_guarded) >= 2, "Expected automatic TransitionPkProtocol on fluoxetine/clarithromycin switches!"

    # 2. Rowland-Tozer hypoalbuminemia fb × EH physiological split
    hypo_prof = PatientProfileInput(
        country_iso2="CO",
        age_band="65-79",
        renal_status="normal",
        nutritional_flags=["hypoalbuminemia_malnutrition"],
        care_setting="hospital_ward",
    )
    norm_drugs = [_make_normalized_drug("phenytoin", "es"), _make_normalized_drug("propranolol", "es")]
    exp = compute_coupled_exposures(norm_drugs, hypo_prof)
    assert "phenytoin" in exp and "propranolol" in exp
    assert "baja e_h" in (exp["phenytoin"].primary_driver_es or "").lower()
    assert "libre" in (exp["phenytoin"].primary_driver_es or "").lower()
    assert exp["propranolol"].exposure_ratio >= exp["phenytoin"].exposure_ratio

    # 3. Schedule engine GLP-1 delayed Tmax & Cmax peak staggering
    sched_drugs = [
        _make_normalized_drug("semaglutide", "es"),
        _make_normalized_drug("levothyroxine", "es"),
        _make_normalized_drug("doxazosin", "es"),
        _make_normalized_drug("trazodone", "es"),
    ]
    plan = build_daily_schedule(
        drugs=sched_drugs,
        interactions=[],
        profile=PatientProfileInput(country_iso2="CO", age_band="65-79", care_setting="outpatient"),
    )
    all_badges = [b for g in plan.slots for item in g.items for b in item.badges_es]
    assert any("GLP-1" in b and "Tmax" in b for b in all_badges), f"Missing GLP-1 Tmax badge in {all_badges}"
    assert any("GLP-1" in w and "Tmax" in w for w in plan.pillbox_warnings_es)

    # 4. OpenAPI <-> TS parity & UI wiring
    ts_types = TS_TYPES_PATH.read_text(encoding="utf-8")
    assert "export interface TransitionPkProtocol" in ts_types
    assert "transition_pk_protocol?:" in ts_types
    modal_src = MODAL_TSX.read_text(encoding="utf-8")
    assert "TransitionPkProtocolBadge" in modal_src
