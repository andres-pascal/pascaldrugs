"""Automatic PK-Temporal Transition, Washout & Steady-State Guard (v2.51.0 · Clean-Room · No-SaMD · 0% PHI).

Attaches published SmPC §4.2/§4.5/§5.2 and FDA SPL §12.3 transition protocols onto optimizer steps
whenever a switch, pause, deprescribing, or enabler action touches:
  1. Ultra-long parent/metabolite t½ tails (amiodarone, fluoxetine, diazepam, leflunomide, methadone)
  2. Irreversible MBI enzyme inactivation (brivudine ≥4 sem, nirmatrelvir/ritonavir 3–5 d, MAOIs ≥14 d, clarithromycin)
  3. Transcriptional induction de-induction rebound lag (rifampin, carbamazepine, phenytoin, enzalutamide → 7–14 d INR/level rebound)
  4. Mandatory PD/receptor washouts (ACEi ↔ sacubitril/valsartan ≥36 h angioedema; PDE5i ↔ nitrates 24–48 h)
  5. Nonlinear Michaelis–Menten kinetics, slow steady-state horizons (anti-dose-stacking / TDM timing),
     active renal metabolite accumulation in CKD/elderly, or low ICU titration agility in acute care.

Strictly No-SaMD: NEVER computes patient-specific Cp(t) curves or individualized mg doses.
"""

from __future__ import annotations

from typing import Sequence

from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.pk_temporal_tier1 import PK_TEMPORAL_TIER1, PkTemporalSpec, WashoutDriver
from app.schemas import PatientProfileInput, TransitionPkProtocol

_ACE_INHIBITOR_INNS: frozenset[str] = frozenset(
    {"enalapril", "lisinopril", "ramipril", "perindopril", "captopril", "benazepril", "quinapril", "fosinopril"}
)
_SEROTONERGIC_SWITCH_INNS: frozenset[str] = frozenset(
    {
        "sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine", "fluvoxamine",
        "venlafaxine", "desvenlafaxine", "duloxetine", "vortioxetine", "trazodone",
        "amitriptyline", "nortriptyline", "clomipramine", "linezolid", "tramadol",
    }
)
_IRREVERSIBLE_MAOI_INNS: frozenset[str] = frozenset({"phenelzine", "tranylcypromine"})
_DEINDUCTION_SENSITIVE_VICTIMS: frozenset[str] = frozenset(
    {"warfarin", "acenocoumarol", "tacrolimus", "cyclosporine", "apixaban", "rivaroxaban", "edoxaban", "dabigatran", "digoxin"}
)

_WASHOUT_DRIVER_LABELS_ES: dict[WashoutDriver, str] = {
    "none": "",
    "parent_t12": "Vida media de eliminación prolongada (t½)",
    "active_metabolite_t12": "Cola de metabolito activo prolongado",
    "irreversible_mbi_enzyme": "Inhibición enzimática irreversible (MBI · síntesis de novo)",
    "induction_deinduction_lag": "Rezago de des-inducción enzimática (riesgo de rebote 7–14 d)",
    "pd_turnover_receptors": "Lavado farmacodinámico / recambio de receptores",
}


def _disp_es(inn: str | None) -> str:
    if not inn:
        return ""
    e = DRUG_BY_INN_EN.get(inn.strip().lower())
    return e.inn_es.split(" (")[0].strip() if e else inn.strip().title()


def _format_washout_window_es(days_min: float) -> str:
    if days_min <= 0:
        return ""
    if abs(days_min - 1.5) < 0.05:
        return "≥36 horas"
    if days_min < 2.0:
        return "≥24 horas"
    if days_min >= 28.0:
        weeks = int(round(days_min / 7.0))
        return f"≥{weeks} semanas ({int(round(days_min))} días)"
    return f"≥{int(round(days_min))} días"


def build_transition_pk_protocol(
    *,
    action_type: str,
    source_inn: str | None,
    replacement_inn: str | None,
    background_inns: Sequence[str] = (),
    profile: PatientProfileInput | None = None,
) -> TransitionPkProtocol | None:
    """Build a structured, strictly No-SaMD SmPC/SPL PK transition card if clinically relevant."""
    if action_type == "monitor_keep":
        # Emit kinetic guard on monitored anchors with nonlinear PK, renal active metabolites,
        # ultra-long t½ tails (amiodarone/fluoxetine/leflunomide), MBI, or de-induction rebound lag (rifampin/CBZ)
        src_spec = PK_TEMPORAL_TIER1.get((source_inn or "").strip().lower())
        if not src_spec:
            return None
        has_renal = bool(profile and (profile.renal_status in ("moderate_ckd", "severe_ckd") or profile.renal_context != "none"))
        is_ultra_long = src_spec.half_life_band == "ultra_long_gt72h" or src_spec.washout_days_min >= 7.0
        is_deinduction = src_spec.washout_driver == "induction_deinduction_lag"
        is_mbi = bool(src_spec.is_mbi_irreversible_inhibitor)
        if not (
            src_spec.is_nonlinear_pk
            or (has_renal and src_spec.active_metabolite_renal_cleared)
            or is_ultra_long
            or is_deinduction
            or is_mbi
        ):
            return None
        src_es = _disp_es(source_inn)
        win_txt = _format_washout_window_es(src_spec.washout_days_min) if src_spec.washout_days_min >= 1.5 else ""
        washout_msg: str | None = None
        driver_lbl: str | None = None
        if is_deinduction:
            bg_set = {(i or "").strip().lower() for i in background_inns if i}
            victims = sorted(bg_set & _DEINDUCTION_SENSITIVE_VICTIMS)
            v_hint = f" (vigilar rebote en {', '.join(_disp_es(v) for v in victims[:3])} entre días 5–14)" if victims else ""
            washout_msg = f"Inductor persistente en monitoreo: si se suspende o ajusta {src_es}, la des-inducción tarda {win_txt or '≥7–14 días'}{v_hint}."
            driver_lbl = _WASHOUT_DRIVER_LABELS_ES["induction_deinduction_lag"]
        elif is_ultra_long:
            washout_msg = (
                src_spec.washout_clinical_note_es
                or f"Cola cinética ultra-larga de {src_es} (t½ ref.: {src_spec.half_life_smpc_range_es}): sus interacciones persisten semanas incluso tras ajuste o suspensión."
            )
            driver_lbl = _WASHOUT_DRIVER_LABELS_ES.get(src_spec.washout_driver) or _WASHOUT_DRIVER_LABELS_ES["parent_t12"]
        elif is_mbi:
            washout_msg = (
                src_spec.washout_clinical_note_es
                or f"Inhibición enzimática irreversible (MBI) por {src_es}: el bloqueo persiste hasta síntesis de novo ({win_txt or '3–5 días'})."
            )
            driver_lbl = _WASHOUT_DRIVER_LABELS_ES["irreversible_mbi_enzyme"]
        accum_msg: str | None = None
        if src_spec.is_nonlinear_pk:
            accum_msg = f"Cinética no lineal ({src_es}): evitar escalados rápidos y reevaluar tras alcanzar estado estacionario."
        elif has_renal and src_spec.active_metabolite_renal_cleared:
            accum_msg = f"Metabolito(s) renal(es) ({', '.join(src_spec.active_metabolite_names)}): vigilar acumulación en ERC."
        return TransitionPkProtocol(
            headline_es=f"Seguimiento cinético {src_es} (t½ ref.: {src_spec.half_life_smpc_range_es})",
            washout_window_es=washout_msg,
            washout_driver_label_es=driver_lbl,
            steady_state_recheck_es=f"Estado estacionario típico: {src_spec.steady_state_band_es}",
            accumulation_caution_es=accum_msg,
            source_citation_es=src_spec.official_source,
        )

    src = (source_inn or "").strip().lower()
    rep = (replacement_inn or "").strip().lower() if replacement_inn else ""
    bg = {(i or "").strip().lower() for i in background_inns if i}
    src_spec: PkTemporalSpec | None = PK_TEMPORAL_TIER1.get(src)
    rep_spec: PkTemporalSpec | None = PK_TEMPORAL_TIER1.get(rep) if rep else None

    src_es = _disp_es(src)
    rep_es = _disp_es(rep)

    is_ckd_or_aki = bool(
        profile
        and (
            profile.renal_status in ("moderate_ckd", "severe_ckd")
            or profile.renal_context in ("aki_unstable", "hemodialysis", "peritoneal_dialysis", "crrt")
        )
    )
    is_cirrhosis = bool(profile and (profile.hepatic_child_pugh in ("child_b", "child_c") or profile.hepatic_status == "impaired"))
    is_older = bool(profile and profile.age_band in ("65-79", "80+"))
    is_acute_hospital = bool(
        profile and (profile.care_setting in ("icu", "emergency_ed", "hospital_ward") or profile.renal_context == "aki_unstable")
    )

    washout_window: str | None = None
    washout_driver_lbl: str | None = None
    steady_state_note: str | None = None
    accum_note: str | None = None
    agility_note: str | None = None
    headline_parts: list[str] = []

    # 1. Pairwise mandatory cross-washout overrides (highest clinical priority!)
    if (src in _ACE_INHIBITOR_INNS and rep == "sacubitril/valsartan") or (
        src == "sacubitril/valsartan" and rep in _ACE_INHIBITOR_INNS
    ):
        washout_window = "Lavado estricto ≥36 horas entre última dosis de IECA y primera de sacubitril/valsartán (riesgo de angioedema)."
        washout_driver_lbl = _WASHOUT_DRIVER_LABELS_ES["pd_turnover_receptors"]
        headline_parts.append("Lavado obligatorio ≥36 h (IECA ↔ ARNI)")
    elif (src in _IRREVERSIBLE_MAOI_INNS and rep in _SEROTONERGIC_SWITCH_INNS) or (
        src == "fluoxetine" and rep in (_IRREVERSIBLE_MAOI_INNS | _SEROTONERGIC_SWITCH_INNS)
    ):
        days_w = 35.0 if src == "fluoxetine" and rep in _IRREVERSIBLE_MAOI_INNS else (14.0 if src in _IRREVERSIBLE_MAOI_INNS else 7.0)
        washout_window = (
            f"Respetar ventana {_format_washout_window_es(days_w)} al suspender {src_es} antes de escalar {rep_es} "
            f"(cola de norfluoxetina/MAO · prevención de síndrome serotoninérgico)."
        )
        washout_driver_lbl = _WASHOUT_DRIVER_LABELS_ES[src_spec.washout_driver] if src_spec else _WASHOUT_DRIVER_LABELS_ES["active_metabolite_t12"]
        headline_parts.append(f"Transición serotonérgica con lavado {_format_washout_window_es(days_w)}")
    elif src_spec and action_type in ("switch_drug", "pause_temporary", "deprescribe") and src_spec.washout_days_min >= 1.5:
        win_txt = _format_washout_window_es(src_spec.washout_days_min)
        if src_spec.washout_driver == "induction_deinduction_lag":
            victims = sorted(bg & _DEINDUCTION_SENSITIVE_VICTIMS)
            victim_hint = (
                f" (vigilar rebote en {', '.join(_disp_es(v) for v in victims[:3])} entre días 5–14)"
                if victims
                else ""
            )
            washout_window = (
                f"Al retirar {src_es}, la des-inducción enzimática tarda {win_txt}{victim_hint}."
            )
            headline_parts.append(f"Des-inducción {win_txt} tras retirar {src_es}")
        else:
            washout_window = (
                src_spec.washout_clinical_note_es
                or f"Efecto residual de {src_es} durante {win_txt} (t½ ref.: {src_spec.half_life_smpc_range_es})."
            )
            headline_parts.append(f"Lavado {src_es} ({win_txt})")
        washout_driver_lbl = _WASHOUT_DRIVER_LABELS_ES.get(src_spec.washout_driver) or None

    # 1b. Retained background ultra-long tail / de-induction modulator guard (v2.52.1 P1)
    # E.g. rotating simvastatin->pravastatin or ondansetron->palonosetron while amiodarone or rifampin stays active in background!
    bg_retained_spec: PkTemporalSpec | None = None
    if not washout_window and action_type in ("switch_drug", "add_enabler", "schedule_space", "formulation_switch"):
        retained_bg = sorted(bg - {src, rep})
        for bg_inn in retained_bg:
            cand_spec = PK_TEMPORAL_TIER1.get(bg_inn)
            if cand_spec and (
                cand_spec.half_life_band == "ultra_long_gt72h"
                or cand_spec.washout_driver == "induction_deinduction_lag"
            ):
                bg_retained_spec = cand_spec
                bg_es = _disp_es(bg_inn)
                win_bg = _format_washout_window_es(cand_spec.washout_days_min)
                if cand_spec.washout_driver == "induction_deinduction_lag":
                    washout_window = (
                        f"Modulador retenido ({bg_es}): mantiene inducción enzimática activa; si se suspende {bg_es} más adelante, "
                        f"la des-inducción tarda {win_bg or '≥7–14 días'} (vigilar rebote de niveles/INR)."
                    )
                    headline_parts.append(f"Inductor retenido ({bg_es} · des-inducción {win_bg or '7–14 d'})")
                else:
                    washout_window = (
                        f"Modulador de cola ultra-larga retenido ({bg_es}, t½ ref.: {cand_spec.half_life_smpc_range_es}): "
                        f"su efecto inhibitorio/QTc persiste semanas incluso tras reducir o retirar {bg_es}."
                    )
                    headline_parts.append(f"Cola ultra-larga retenida ({bg_es})")
                washout_driver_lbl = _WASHOUT_DRIVER_LABELS_ES.get(cand_spec.washout_driver) or _WASHOUT_DRIVER_LABELS_ES["parent_t12"]
                break

    # 2. Replacement steady-state / nonlinear PK / accumulation / ICU agility checks
    if rep_spec and action_type in ("switch_drug", "add_enabler"):
        if rep_spec.is_nonlinear_pk or rep_spec.half_life_band in ("long_24_72h", "ultra_long_gt72h", "variable_nonlinear"):
            steady_state_note = f"{rep_es}: t½ ref. {rep_spec.half_life_smpc_range_es} · estado estacionario típico {rep_spec.steady_state_band_es}."
            if not headline_parts:
                headline_parts.append(f"Estado estacionario {rep_es}: {rep_spec.steady_state_band_es}")
        if rep_spec.is_nonlinear_pk:
            accum_note = f"{rep_es} presenta cinética no lineal: evitar escalados rápidos antes de alcanzar estado estacionario."
        elif (is_ckd_or_aki or is_older) and rep_spec.active_metabolite_renal_cleared:
            accum_note = (
                f"{rep_es} genera metabolito(s) renal(es) ({', '.join(rep_spec.active_metabolite_names)}): "
                f"posible elongación de t½ efectiva en ERC/adulto mayor."
            )
        elif (is_cirrhosis or is_older) and rep_spec.active_metabolite_prolongs_tail:
            accum_note = (
                f"{rep_es} posee metabolito activo prolongado ({', '.join(rep_spec.active_metabolite_names)}): "
                f"vigilar acumulación tardía en hepatopatía/adulto mayor."
            )
        if is_acute_hospital and rep_spec.icu_titration_agility == "high_agile":
            agility_note = f"Perfil ágil en entorno agudo/UCI: {rep_es} (t½ ref. {rep_spec.half_life_smpc_range_es}) permite ajuste y reversión rápida."
            if not headline_parts:
                headline_parts.append(f"Perfil PK ágil ({rep_es})")
        elif is_acute_hospital and rep_spec.icu_titration_agility == "low_sluggish":
            agility_note = f"Velocidad de salida lenta en agudos: {rep_es} (t½ ref. {rep_spec.half_life_smpc_range_es}) persiste días tras suspender."

    if not any((washout_window, steady_state_note, accum_note, agility_note)):
        return None

    headline = " · ".join(headline_parts[:2]) if headline_parts else f"Perfil cinético de transición ({src_es or rep_es})"
    src_cite = (
        src_spec.official_source
        if src_spec
        else (
            rep_spec.official_source
            if rep_spec
            else (bg_retained_spec.official_source if bg_retained_spec else "FDA SPL §12.3 · EMA EPAR §5.2")
        )
    )

    return TransitionPkProtocol(
        headline_es=headline,
        washout_window_es=washout_window,
        washout_driver_label_es=washout_driver_lbl,
        steady_state_recheck_es=steady_state_note,
        accumulation_caution_es=accum_note,
        agility_note_es=agility_note,
        source_citation_es=src_cite,
    )
