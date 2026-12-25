"""Four-Layer Unified Pharmacological Equation Engine (v2.32.0 · Strictly No-SaMD · 0% PHI).

Mathematical Backbone for Concomitant Pascal's Regimen Optimization & Dead-End Rescue:
  Layer 1 — Coupled Rowland–Giacomini Exposure Model `E_m(R, P)`:
      Combines CYP/UGT phenoconversion (`AS_eff`), hepatic extraction shunt (`E_H`),
      renal filtration + tubular secretion competition (`f_e_act`, `f_sec`, `I_tub`),
      gastric-pH dissolution (`d_ph`), oral cation chelation (`q_cat`), and unbound fraction (`f_b`).
  Layer 2 — 16-Axis Signed Physiological State Projection + Softplus Homeostatic Bands:
      Models directional agonist/antagonist cancellation (e.g., K+ sparing vs K+ wasting)
      and functional saturation redundancy (e.g., Omeprazole + Famotidine, GLP-1 + DPP-4i),
      including zero-shot `E2_MECHANISTIC` inference for uncatalogued drugs.
  Layer 3 — Submodular Noisy-OR Pathology Coverage `U_control(R, d)`:
      Quantifies whether every active pathology retains therapeutic coverage after a proposed
      change, preventing silent therapeutic abandonment (e.g., pausing Spironolactone without
      an antihypertensive replacement).
  Layer 4 — Multi-Objective Pareto Frontier, FDA Criterion 4 `OptionAuditProof` & Scarcity Target Profile:
      Ranks options transparently across non-dominated clinical objectives, emits the 4-pillar
      auditable proof strip (zero hidden 0-100 clinical risk scores), and synthesizes a
      `TargetMechanisticProfile` (E3) when local scarcity or multi-organ constraints exhaust direct options.

GOVERNANCE NOTICE:
- All internal floating-point quantities (`E_m`, `x_k`, `U_control`) are deterministic mechanistic
  calculations used solely for ranking and categorical qualitative classification.
- ZERO fabricated individual clinical risk percentages or diagnostic probabilities are emitted.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Literal

from app.data.country_health_systems import get_country_formulary_short
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.mechanistic_tensor import (
    DrugMechanisticTensor,
    EpistemicLayer,
    PD_AXES,
    compute_epistemic_min,
    get_mechanistic_tensor_index,
    infer_mechanistic_tensor,
)
from app.data.pgx_diplotype_tables import normalize_pgx_gene, normalize_pgx_phenotype
from app.schemas import (
    NormalizedDrug,
    OptionAuditProof,
    PatientProfileInput,
    TargetMechanisticProfile,
)


# ---------------------------------------------------------------------------
# Layer 1: Coupled Rowland-Giacomini Exposure Model E_m(R, P)
# ---------------------------------------------------------------------------

_RENAL_CAPACITY_BY_STRATUM: dict[str, float] = {
    "normal": 1.00,
    "unspecified": 1.00,
    "moderate_ckd": 0.48,
    "severe_ckd": 0.22,
    "aki_unstable": 0.28,
    "hemodialysis": 0.12,
    "peritoneal_dialysis": 0.15,
    "crrt": 0.22,
    "arc_hyperfiltration": 1.38,
}

_HEPATIC_CAPACITY_BY_STRATUM: dict[str, float] = {
    "normal": 1.00,
    "unspecified": 1.00,
    "impaired": 0.72,
    "child_a": 0.80,
    "child_b": 0.52,
    "child_c": 0.28,
    "acute_cholestatic": 0.42,
}

_PGX_AS_MULTIPLIER: dict[str, float] = {
    "PM": 0.15,
    "IM": 0.55,
    "NM": 1.00,
    "RM": 1.35,
    "UM": 1.75,
}


@dataclass(frozen=True)
class DrugExposureResult:
    inn_en: str
    exposure_ratio: float
    exposure_band: Literal["subtherapeutic", "reference", "elevated", "high_accumulation"]
    absorption_factor: float
    renal_cl_ratio: float
    hepatic_cl_ratio: float
    primary_driver_es: str | None
    epistemic_layer: EpistemicLayer


def _effective_renal_capacity(profile: PatientProfileInput, tensor: DrugMechanisticTensor) -> float:
    ctx = (profile.renal_context or "none").strip().lower()
    if ctx == "hemodialysis":
        return min(1.0, 0.12 + 0.35 * tensor.d_hd)
    if ctx == "crrt":
        return min(1.0, 0.20 + 0.45 * tensor.d_crrt)
    if ctx in _RENAL_CAPACITY_BY_STRATUM:
        return _RENAL_CAPACITY_BY_STRATUM[ctx]
    return _RENAL_CAPACITY_BY_STRATUM.get(profile.renal_status or "normal", 1.0)


def _effective_hepatic_capacity(profile: PatientProfileInput, tensor: DrugMechanisticTensor) -> float:
    cp = (profile.hepatic_child_pugh or "none").strip().lower()
    base = _HEPATIC_CAPACITY_BY_STRATUM.get(
        cp if cp != "none" else (profile.hepatic_status or "normal"),
        1.0,
    )
    if base < 1.0 and tensor.e_h >= 0.55:
        # High-extraction drugs undergo portosystemic shunting in cirrhosis -> extra bioavailability jump
        base = max(0.18, base * (1.0 - 0.35 * tensor.e_h))
    if cp == "acute_cholestatic" and tensor.f_bil >= 0.35:
        base = min(base, max(0.20, 1.0 - 0.70 * tensor.f_bil))
    return base


def _confirmed_pgx_as_map(profile: PatientProfileInput) -> dict[str, float]:
    """Only Lane-1 (`clinical_confirmed`) genotypes modulate exposure ratios."""
    out: dict[str, float] = {}
    for g in profile.known_genotypes or []:
        if g.evidence_status != "clinical_confirmed":
            continue
        gn = normalize_pgx_gene(g.gene)
        pn = normalize_pgx_phenotype(gn, g.phenotype) if g.phenotype else None
        if gn and pn and pn in _PGX_AS_MULTIPLIER:
            out[gn] = _PGX_AS_MULTIPLIER[pn]
    return out


def compute_coupled_exposures(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    tensor_override: dict[str, DrugMechanisticTensor] | None = None,
) -> dict[str, DrugExposureResult]:
    """Compute coupled Rowland–Giacomini exposure ratio E_m(R, P) for every active drug."""
    active = [d for d in drugs if not d.is_paused_by_md]
    tensors: dict[str, DrugMechanisticTensor] = {}
    for d in active:
        if tensor_override and d.inn_en in tensor_override:
            tensors[d.inn_en] = tensor_override[d.inn_en]
        else:
            tensors[d.inn_en] = infer_mechanistic_tensor(
                d.inn_en,
                formulation_code=d.confirmed_formulation,
            )

    pgx_as = _confirmed_pgx_as_map(profile)
    nutr_flags = set(profile.nutritional_flags or [])
    has_hypoalb = bool({"hypoalbuminemia", "hypoalbuminemia_malnutrition"} & nutr_flags)
    results: dict[str, DrugExposureResult] = {}

    for d in active:
        t = tensors[d.inn_en]
        others = [tensors[o.inn_en] for o in active if o.inn_en != d.inn_en]
        drivers: list[str] = []

        # 1. Absorption factor (gastric pH + cation chelation)
        rho_abs = 1.0
        if t.d_ph > 0.05:
            max_ph_push = max((o.phi_pd.get("gastric_ph", 0.0) for o in others), default=0.0)
            if max_ph_push >= 0.45:
                ph_drop = 0.50 * t.d_ph * max_ph_push
                rho_abs *= max(0.40, 1.0 - ph_drop)
                drivers.append(f"pH gástrico elevado (↓absorción ~{int(round(ph_drop * 100))}%)")
        if t.q_cat > 0.25:
            max_cat = max((o.c_donor for o in others), default=0.0)
            if max_cat >= 0.45:
                cat_drop = 0.45 * t.q_cat * max_cat
                rho_abs *= max(0.35, 1.0 - cat_drop)
                drivers.append("quelación oral con cationes/resinas (separar tomas)")

        # 2. Renal clearance ratio (filtration + OCT2/MATE1 tubular secretion competition)
        g_r = _effective_renal_capacity(profile, t)
        i_tub = min(0.72, sum(o.tubular_inhibitor_i for o in others))
        tub_factor = (1.0 - t.f_sec_tubular) + t.f_sec_tubular * (1.0 - i_tub)
        cl_ren_rel = max(0.08, g_r * tub_factor)
        if t.f_e_act >= 0.45 and cl_ren_rel < 0.70:
            if i_tub >= 0.25 and t.f_sec_tubular >= 0.30:
                drivers.append("depuración renal + competencia secreción tubular")
            else:
                drivers.append(f"excreción renal elevada (f_e≈{int(round(t.f_e_act * 100))}%)")

        # 3. Hepatic + CYP/UGT phenoconversion clearance ratio
        g_h = _effective_hepatic_capacity(profile, t)
        enz_sub_edges = [e for e in t.enzyme_edges if e.role == "substrate"]
        prodrug_scale = 1.0
        if enz_sub_edges:
            non_prod_fm_sum = 0.0
            non_prod_weighted_cl = 0.0
            for se in enz_sub_edges:
                as_eff = pgx_as.get(se.enzyme, 1.0)
                for o in others:
                    for oe in o.enzyme_edges:
                        if oe.enzyme == se.enzyme and oe.role in ("inhibitor", "inducer"):
                            as_eff *= oe.rho_modifier
                as_eff = max(0.10, min(3.0, as_eff))
                if se.is_prodrug:
                    prodrug_scale = min(prodrug_scale, max(0.25, min(1.5, as_eff)))
                    if as_eff < 0.65:
                        drivers.append(f"menor bioactivación de profármaco ({se.enzyme})")
                else:
                    non_prod_fm_sum += se.f_m
                    non_prod_weighted_cl += se.f_m * as_eff
                    if as_eff < 0.65 and se.f_m >= 0.35:
                        drivers.append(f"inhibición/fenoconversión {se.enzyme}")
                    elif as_eff > 1.45 and se.f_m >= 0.35:
                        drivers.append(f"inducción metabólica {se.enzyme}")
            rem_fm = max(0.0, 1.0 - min(1.0, non_prod_fm_sum))
            cl_enz_rel = non_prod_weighted_cl + rem_fm
            cl_hep_rel = max(0.12, g_h * cl_enz_rel)
        else:
            cl_hep_rel = g_h

        # 4. Coupled total clearance + free-fraction shift
        f_r = max(0.0, min(1.0, t.f_e_act))
        f_h = max(0.0, min(1.0, t.f_h))
        denom_sum = f_r + f_h
        if denom_sum <= 1e-6:
            cl_tot = 1.0
        else:
            cl_tot = (f_r * cl_ren_rel + f_h * cl_hep_rel) / denom_sum
        cl_tot = max(0.15, cl_tot)

        # Physiological Rowland-Tozer hypoalbuminemia refinement (v2.51.0):
        # - Low hepatic extraction (E_H < 0.35, e.g. phenytoin/valproate/warfarin): steady-state unbound C_u,ss
        #   depends mainly on CL_int, while TOTAL measured levels drop artificially (primary hazard: TDM overdose!).
        # - High hepatic extraction (E_H >= 0.35, e.g. fentanyl/propranolol/midazolam): true unbound exposure rises.
        free_frac_boost = 1.0
        if has_hypoalb and t.f_b >= 0.85:
            if t.e_h >= 0.35:
                free_frac_boost = 1.32
                drivers.append("mayor exposición libre en hipoalbuminemia (alta extracción hepática E_H)")
            else:
                free_frac_boost = 1.18
                drivers.append("hipoalbuminemia en baja E_H: interpretar fracción libre (nivel total subestima activo)")

        exposure_ratio = round((rho_abs * prodrug_scale * free_frac_boost) / cl_tot, 2)
        exposure_ratio = max(0.20, min(5.0, exposure_ratio))

        is_nti = t.nti_score >= 0.70
        sub_cut = 0.78 if is_nti else 0.72
        elev_cut = 1.25 if is_nti else 1.38
        high_cut = 1.65 if is_nti else 2.00

        if exposure_ratio <= sub_cut:
            band: Literal["subtherapeutic", "reference", "elevated", "high_accumulation"] = "subtherapeutic"
        elif exposure_ratio >= high_cut:
            band = "high_accumulation"
        elif exposure_ratio >= elev_cut:
            band = "elevated"
        else:
            band = "reference"

        if is_nti and band != "reference":
            drivers.append("margen terapéutico estrecho (NTI)")

        results[d.inn_en] = DrugExposureResult(
            inn_en=d.inn_en,
            exposure_ratio=exposure_ratio,
            exposure_band=band,
            absorption_factor=round(rho_abs, 2),
            renal_cl_ratio=round(cl_ren_rel, 2),
            hepatic_cl_ratio=round(cl_hep_rel, 2),
            primary_driver_es="; ".join(drivers[:2]) if drivers else None,
            epistemic_layer=t.epistemic_layer,
        )

    return results


# ---------------------------------------------------------------------------
# Layer 2: 16-Axis Signed Physiological Projection + Saturation Redundancy
# ---------------------------------------------------------------------------

# Homeostatic safe bounds (tau_low, tau_high) on normalized [-1.5, +1.5] physiological axes
_AXIS_SAFE_BANDS: dict[str, tuple[float, float]] = {
    "potassium": (-0.60, 0.70),
    "sodium": (-0.65, 0.65),
    "magnesium": (-0.60, 0.80),
    "gfr_hemo": (-0.80, 1.50),
    "nephro_direct": (-0.60, 2.00),
    "bp": (-1.35, 0.55),
    "hr": (-1.10, 0.75),
    "qtc": (-1.00, 0.85),
    "gastric_ph": (-1.00, 1.25),
    "acb": (-1.00, 0.90),
    "cns_sed": (-0.60, 1.15),
    "serotonin": (-1.00, 1.10),
    "bleeding": (-0.65, 1.20),
    "myelo": (-0.85, 1.50),
    "glycemic": (-0.75, 0.75),
    "immuno": (-1.00, 1.60),
}

_AXIS_LABELS_ES: dict[str, str] = {
    "potassium": "Potasio (K+)",
    "sodium": "Sodio (Na+)",
    "magnesium": "Magnesio (Mg2+)",
    "gfr_hemo": "Hemodinamia glomerular",
    "nephro_direct": "Seguridad parenquimatosa renal",
    "bp": "Presión arterial",
    "hr": "Frecuencia cardíaca / conducción",
    "qtc": "Intervalo QTc",
    "gastric_ph": "Supresión de ácido gástrico",
    "acb": "Carga anticolinérgica (ACB)",
    "cns_sed": "Sedación / SNC",
    "serotonin": "Tono serotoninérgico",
    "bleeding": "Hemostasia / sangrado",
    "myelo": "Médula ósea / hematología",
    "glycemic": "Balance glucémico",
    "immuno": "Inmunomodulación",
}


def _softplus(z: float, beta: float = 4.0) -> float:
    if z * beta > 20.0:
        return z
    return math.log1p(math.exp(beta * z)) / beta


def _baseline_patient_state(profile: PatientProfileInput) -> dict[str, float]:
    x0: dict[str, float] = {ax: 0.0 for ax in PD_AXES}
    mf = set(profile.metabolic_flags or [])
    if "hyperkalemia" in mf:
        x0["potassium"] = 0.75
    elif "hypokalemia" in mf:
        x0["potassium"] = -0.70
    if "hyponatremia" in mf:
        x0["sodium"] = -0.65
    if "hypomagnesemia" in mf:
        x0["magnesium"] = -0.65
    if "baseline_qtc_prolonged" in mf:
        x0["qtc"] = 0.65
    if "hyperglycemia_dka" in mf:
        x0["glycemic"] = 0.65
    elif "hypoglycemia_risk" in mf:
        x0["glycemic"] = -0.55
    if profile.renal_context == "aki_unstable":
        x0["gfr_hemo"] = -0.55
        x0["nephro_direct"] = -0.45
    elif profile.renal_status == "severe_ckd":
        x0["potassium"] = max(x0["potassium"], 0.25)
        x0["nephro_direct"] = -0.30
    if profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult:
        x0["acb"] = 0.25
        x0["cns_sed"] = 0.20
    return x0


@dataclass(frozen=True)
class PhysiologicalProjection:
    axis_state: dict[str, float]
    axis_excursion: dict[str, float]
    total_excursion_penalty: float
    exceeded_axes_es: list[str]
    gastric_saturation_index: float
    zero_shot_risk_notes_es: list[str]


def project_physiological_state(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    exposures: dict[str, DrugExposureResult] | None = None,
    tensor_override: dict[str, DrugMechanisticTensor] | None = None,
) -> PhysiologicalProjection:
    """Project signed drug PD vectors weighted by exposure ratios onto the 16 physiological axes."""
    active = [d for d in drugs if not d.is_paused_by_md]
    exp_map = exposures if exposures is not None else compute_coupled_exposures(active, profile, tensor_override)
    x0 = _baseline_patient_state(profile)
    x_hat = dict(x0)

    gastric_pushes: list[float] = []
    zero_shot_notes: list[str] = []

    for d in active:
        t = (
            tensor_override[d.inn_en]
            if (tensor_override and d.inn_en in tensor_override)
            else infer_mechanistic_tensor(d.inn_en, formulation_code=d.confirmed_formulation)
        )
        e_res = exp_map.get(d.inn_en)
        # Concave exposure scaling sqrt(E_m) prevents linear blow-up while preserving accumulation direction
        w_e = math.sqrt(max(0.25, min(4.0, e_res.exposure_ratio if e_res else 1.0)))
        for ax, val in t.phi_pd.items():
            if abs(val) < 1e-6:
                continue
            x_hat[ax] = x_hat.get(ax, 0.0) + val * w_e
        g_push = t.phi_pd.get("gastric_ph", 0.0)
        if g_push >= 0.35:
            gastric_pushes.append(g_push)
        if t.provenance.startswith("zero_shot_stem:") and not d.resolved:
            top_axes = [
                f"{_AXIS_LABELS_ES[k]} ({'+' if v > 0 else '−'})"
                for k, v in t.phi_pd.items()
                if abs(v) >= 0.25
            ][:3]
            zero_shot_notes.append(
                f"{d.inn_es}: inferencia mecanística E2 ({t.provenance.split(':', 2)[-1]}) · ejes previstos: {', '.join(top_axes) or 'perfil general'}."
            )

    excursions: dict[str, float] = {}
    exceeded_es: list[str] = []
    total_exc = 0.0
    for ax in PD_AXES:
        lo, hi = _AXIS_SAFE_BANDS[ax]
        val = x_hat[ax]
        exc = 0.0
        if val > hi:
            exc = _softplus(val - hi)
        elif val < lo:
            exc = _softplus(lo - val)
        excursions[ax] = round(exc, 3)
        total_exc += exc
        if (val > hi + 0.05) or (val < lo - 0.05):
            direction = "elevado" if val > hi else "descendido"
            exceeded_es.append(f"{_AXIS_LABELS_ES[ax]} ({direction})")

    # Functional saturation index on acid suppression (e.g. Omeprazole 0.95 + Famotidine 0.55 -> 0.95)
    g_sat = 0.0
    if len(gastric_pushes) >= 2:
        g_sat = round(min(1.0, sum(gastric_pushes) - max(gastric_pushes) + 0.40), 2)

    return PhysiologicalProjection(
        axis_state={k: round(v, 3) for k, v in x_hat.items()},
        axis_excursion=excursions,
        total_excursion_penalty=round(total_exc, 3),
        exceeded_axes_es=exceeded_es,
        gastric_saturation_index=g_sat,
        zero_shot_risk_notes_es=zero_shot_notes,
    )


# ---------------------------------------------------------------------------
# Layer 3: Submodular Noisy-OR Pathology Coverage U_control(R, d)
# ---------------------------------------------------------------------------

# Disease code -> (atomic therapeutic_pillars, minimum threshold theta_d, allow_deprescribe_zero)
# Strictly pillar-based (v2.33.0): ZERO adverse-effect phi_pd leaks, ZERO multi-pillar umbrella guideline_id leaks!
_DISEASE_COVERAGE_SPEC: dict[str, tuple[tuple[str, ...], float, bool]] = {
    "hypertension_hf": (
        ("hta_bp_control", "raas_blockade", "hfref_mortality_pillar", "hta_resistant", "decongestion_loop", "diuretic_natriuresis", "hf_afterload", "cardiorenal_protection"),
        0.45,
        False,
    ),
    "diabetes": (
        ("glycemic_control_dm2", "glycemic_control_basal", "glycemic_control_prandial"),
        0.45,
        False,
    ),
    "anticoagulation": (
        ("anticoagulation_systemic",),
        0.55,
        False,
    ),
    "antiplatelet_cv": (
        ("antiplatelet_cv",),
        0.50,
        False,
    ),
    "dyslipidemia_cv": (
        ("lipid_lowering_cv", "triglyceride_lowering"),
        0.45,
        False,
    ),
    "oncology_transplant": (
        ("immunosuppression_transplant", "oncology_antineoplastic"),
        0.55,
        False,
    ),
    "autoimmune_rheum": (
        ("immunosuppression_transplant", "immunosuppression_systemic", "immunosuppression_targeted", "autoimmune_dmard", "ms_dmt"),
        0.45,
        False,
    ),
    "neuropathic_pain": (
        ("neuropathic_pain", "neuropathic_pain_focal"),
        0.40,
        False,
    ),
    "depression_anxiety": (
        ("depression_anxiety",),
        0.40,
        False,
    ),
    "epilepsy_neuralgia": (
        ("antiepileptic",),
        0.55,
        False,
    ),
    "arrhythmia": (
        ("rate_control_af", "rhythm_control_af"),
        0.45,
        False,
    ),
    "gastroprotection": (
        ("gastric_acid_suppression", "gerd_barrier"),
        0.35,
        True,  # AGA/ACG allows deprescribing redundant PPI if no mandatory GI bleed indication!
    ),
    "gerd_ulcer": (
        ("gastric_acid_suppression", "gerd_barrier"),
        0.35,
        True,
    ),
    "h_pylori": (
        ("gastric_acid_suppression", "h_pylori_acid_block", "h_pylori_bismuth", "antibacterial_systemic", "antibacterial_betalactam", "antibacterial_atypical"),
        0.45,
        False,
    ),
    "pain_inflammation": (
        ("analgesia_antiinflammatory", "analgesia_non_nsaid", "analgesia_opioid"),
        0.35,
        True,
    ),
    "infection_acute": (
        ("antibacterial_systemic", "antibacterial_betalactam", "antibacterial_antipseudomonal", "antibacterial_atypical", "antibacterial_broad", "antibacterial_gram_neg", "antibacterial_mrsa", "antibacterial_uti", "antifungal_systemic"),
        0.50,
        False,
    ),
    "gout": (
        ("urate_lowering_gout", "gout_flare_acute"),
        0.40,
        False,
    ),
    "hypothyroidism": (
        ("thyroid_replacement",),
        0.55,
        False,
    ),
    "osteoporosis": (
        ("bone_antiresorptive",),
        0.40,
        False,
    ),
    "nausea": (
        ("antiemetic_gi", "antiemetic_5ht3", "gi_motility_antiemetic"),
        0.35,
        True,
    ),
    "mineral_supplement": (
        ("mineral_vitamin_supplement",),
        0.35,
        True,
    ),
    "prostate": (
        ("bph_luts",),
        0.40,
        False,
    ),
    "allergy_asthma": (
        ("bronchodilation_rescue_saba", "bronchodilation_beta2", "asthma_controller_ics", "bronchodilation_lama", "asthma_copd_controller"),
        0.40,
        False,
    ),
    "allergy_rhinitis": (
        ("antihistamine_allergy", "nasal_decongestant"),
        0.30,
        True,
    ),
    "contraception": (
        ("hormonal_contraception",),
        0.50,
        False,
    ),
    "psychosis_mood": (
        ("antipsychotic_mood", "bipolar_mood"),
        0.50,
        False,
    ),
    "sleep_anxiety": (
        ("sleep_anxiety_sedative", "anxiolytic_sedative", "insomnia_hypnotic"),
        0.35,
        True,
    ),
    "parkinson_motor": (
        ("parkinson_motor", "ms_fatigue"),
        0.50,
        False,
    ),
    "dementia": (
        ("dementia_cognitive",),
        0.45,
        False,
    ),
}

_DISEASE_HUMAN_LABEL_ES: dict[str, str] = {
    "hypertension_hf": "Hipertensión / Insuficiencia cardíaca",
    "diabetes": "Diabetes mellitus",
    "anticoagulation": "Anticoagulación (FA / TEV)",
    "antiplatelet_cv": "Antiagregación cardiovascular",
    "dyslipidemia_cv": "Dislipidemia / prevención CV",
    "oncology_transplant": "Inmunosupresión / Trasplante / Oncología",
    "autoimmune_rheum": "Control autoinmune / reumatológico",
    "neuropathic_pain": "Dolor neuropático",
    "depression_anxiety": "Depresión / ansiedad",
    "epilepsy_neuralgia": "Control anticonvulsivante",
    "arrhythmia": "Control de frecuencia / arritmia",
    "gastroprotection": "Gastroprotección",
    "gerd_ulcer": "ERGE / enfermedad ácido-péptica",
    "h_pylori": "Erradicación de H. pylori",
    "pain_inflammation": "Analgesia",
    "infection_acute": "Terapia antimicrobiana",
    "gout": "Gota / hiperuricemia",
    "hypothyroidism": "Hipotiroidismo",
    "osteoporosis": "Osteoporosis",
    "nausea": "Antiemético",
    "mineral_supplement": "Suplementación mineral / vitamínica",
    "prostate": "Hiperplasia prostática benigna",
    "allergy_asthma": "Asma / EPOC (controlador respiratorio)",
    "allergy_rhinitis": "Rinitis / congestión / alergia sintomática",
    "contraception": "Anticoncepción hormonal",
    "psychosis_mood": "Trastorno psicótico / bipolar",
    "sleep_anxiety": "Insomnio / ansiedad",
    "parkinson_motor": "Parkinson / fatiga neurológica",
    "dementia": "Deterioro cognitivo / demencia",
}


@dataclass(frozen=True)
class PathologyCoverageReport:
    coverage_by_disease: dict[str, float]
    abandoned_disease_codes: list[str]
    abandoned_warnings_es: list[str]
    all_essential_covered: bool


def _drug_coverage_contribution(
    tensor: DrugMechanisticTensor,
    disease_code: str,
    exposure_ratio: float,
) -> float:
    spec = _DISEASE_COVERAGE_SPEC.get(disease_code)
    if not spec:
        return 0.0
    pillars_req, _, _ = spec
    drug_pillars = tensor.therapeutic_pillars or tensor.physiological_goals
    if not any(p in drug_pillars for p in pillars_req):
        return 0.0
    # Boost contribution slightly when the drug also has a positive MBE guideline rank (never let avoid_caution inflate!)
    best_line = max((ls for ls, _ in tensor.guideline_lines.values() if ls > 0), default=0.75)
    best_c = min(0.88, max(0.70, 0.72 * best_line + 0.14))
    # Subtherapeutic exposure dampens clinical coverage smoothly
    eff_mult = 1.0 if exposure_ratio >= 0.75 else max(0.35, exposure_ratio / 0.75)
    return min(0.95, best_c * eff_mult)


def evaluate_pathology_coverage(
    drugs_before: list[NormalizedDrug],
    drugs_after: list[NormalizedDrug],
    active_disease_codes: list[str],
    profile: PatientProfileInput,
    exposures_after: dict[str, DrugExposureResult] | None = None,
    exposures_before: dict[str, DrugExposureResult] | None = None,
) -> PathologyCoverageReport:
    """Evaluate Submodular Noisy-OR pathology coverage before vs after to block silent therapeutic abandonment."""
    exp_before = exposures_before if exposures_before is not None else compute_coupled_exposures(drugs_before, profile)
    exp_after = exposures_after if exposures_after is not None else compute_coupled_exposures(drugs_after, profile)
    tensors = get_mechanistic_tensor_index()

    def _u_for_set(drug_list: list[NormalizedDrug], exp_map: dict[str, DrugExposureResult], dcode: str) -> float:
        prod_uncovered = 1.0
        for d in drug_list:
            if d.is_paused_by_md:
                continue
            t = tensors.get(d.inn_en) or infer_mechanistic_tensor(d.inn_en, formulation_code=d.confirmed_formulation)
            c = _drug_coverage_contribution(t, dcode, exp_map.get(d.inn_en).exposure_ratio if d.inn_en in exp_map else 1.0)
            if c > 0.0:
                prod_uncovered *= 1.0 - c
        return round(1.0 - prod_uncovered, 3)

    cov_after: dict[str, float] = {}
    abandoned: list[str] = []
    warnings: list[str] = []

    for dc in active_disease_codes:
        spec = _DISEASE_COVERAGE_SPEC.get(dc)
        if not spec:
            continue
        _, theta_d, allow_deprescribe = spec
        u0 = _u_for_set(drugs_before, exp_before, dc)
        u1 = _u_for_set(drugs_after, exp_after, dc)
        cov_after[dc] = u1
        if u0 >= theta_d and u1 < theta_d and not allow_deprescribe:
            abandoned.append(dc)
            lbl = _DISEASE_HUMAN_LABEL_ES.get(dc, dc)
            warnings.append(
                f"Cobertura terapéutica interrumpida en «{lbl}»: pausar o retirar sin sustituto equivalente dejaría la patología sin tratamiento activo."
            )

    return PathologyCoverageReport(
        coverage_by_disease=cov_after,
        abandoned_disease_codes=abandoned,
        abandoned_warnings_es=warnings,
        all_essential_covered=len(abandoned) == 0,
    )


# ---------------------------------------------------------------------------
# Layer 4: Pareto Frontier, FDA Criterion 4 Audit Proof & Scarcity Target Profile
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ParetoObjectiveVector:
    """Strictly lower-is-better 4-dimensional clinical objective vector for Pareto non-domination."""

    option_id: str
    safety_burden: float        # Residual blocking alerts + physiological band excursion
    coverage_loss: float        # 0.0 if all essential pathologies covered; +10.0 per abandoned pathology
    guideline_distance: float   # 0.0 (1st-line matched) -> 1.0 (2nd-line) -> 2.0 (3rd/rescue) -> 3.0 (monitoring only)
    epistemic_penalty: float    # 0.0 (E1) -> 0.4 (E2) -> 1.2 (E3)


def compute_pareto_front_ranks(vectors: list[ParetoObjectiveVector]) -> dict[str, int]:
    """Assign 0-indexed Pareto front ranks (0 = non-dominated frontier) deterministically."""
    if not vectors:
        return {}
    remaining = list(vectors)
    ranks: dict[str, int] = {}
    front_idx = 0

    def _dominates(a: ParetoObjectiveVector, b: ParetoObjectiveVector) -> bool:
        a_t = (a.safety_burden, a.coverage_loss, a.guideline_distance, a.epistemic_penalty)
        b_t = (b.safety_burden, b.coverage_loss, b.guideline_distance, b.epistemic_penalty)
        return all(x <= y + 1e-9 for x, y in zip(a_t, b_t)) and any(x < y - 1e-9 for x, y in zip(a_t, b_t))

    while remaining:
        front: list[ParetoObjectiveVector] = []
        for cand in remaining:
            if not any(_dominates(other, cand) for other in remaining if other.option_id != cand.option_id):
                front.append(cand)
        if not front:
            front = list(remaining)
        front_ids = {f.option_id for f in front}
        for f in front:
            ranks[f.option_id] = front_idx
        remaining = [r for r in remaining if r.option_id not in front_ids]
        front_idx += 1
    return ranks


_EPISTEMIC_LABELS_ES: dict[EpistemicLayer, str] = {
    "E1_DIRECT": "E1 · Evidencia directa (Guía / SmPC / CPIC)",
    "E2_MECHANISTIC": "E2 · Inferencia mecanística PK/PD de clase",
    "E3_EXPLORATORY": "E3 · Perfil orientativo (cobertura parcial / escasez)",
}


def build_option_audit_proof(
    *,
    epistemic_layer: EpistemicLayer,
    mechanism_basis_es: str,
    guideline_line_es: str,
    organ_state_fit_es: str,
    country_iso2: str,
    country_name_es: str,
    local_access_note_es: str | None = None,
    evidence_caveat_es: str | None = None,
) -> OptionAuditProof:
    """Build the FDA Criterion 4 transparent 4-pillar audit proof strip (zero opaque scores)."""
    formulary_short = get_country_formulary_short(country_iso2, country_name_es)
    access_txt = (local_access_note_es or "").strip() or f"Verificar disponibilidad en {formulary_short}"
    mech_short = (mechanism_basis_es or "").strip()
    if len(mech_short) > 130:
        mech_short = mech_short[:127].rstrip(" ,;.") + "…"
    guide_short = (guideline_line_es or "").strip()
    if len(guide_short) > 130:
        guide_short = guide_short[:127].rstrip(" ,;.") + "…"
    organ_short = (organ_state_fit_es or "").strip()
    if len(organ_short) > 130:
        organ_short = organ_short[:127].rstrip(" ,;.") + "…"

    return OptionAuditProof(
        epistemic_layer=epistemic_layer,
        epistemic_label_es=_EPISTEMIC_LABELS_ES[epistemic_layer],
        mechanism_summary_es=mech_short,
        guideline_line_es=guide_short,
        organ_state_summary_es=organ_short,
        local_access_summary_es=access_txt,
        evidence_caveat_es=evidence_caveat_es,
    )


def build_target_mechanistic_profile(
    *,
    source_inn_en: str,
    profile: PatientProfileInput,
    excluded_candidate_inns: set[str],
    active_disease_codes: list[str],
    reference_candidate_inns: list[str] | None = None,
    guideline_basis_es: str = "",
) -> TargetMechanisticProfile:
    """Synthesize an auditable E3 Target Mechanistic Profile when direct E1/E2 options are unavailable/excluded."""
    t_src = infer_mechanistic_tensor(source_inn_en)
    src_entry = DRUG_BY_INN_EN.get(source_inn_en)
    goal_lbl = (
        src_entry.therapeutic_class_es
        if src_entry
        else f"Objetivo terapéutico equivalente a {source_inn_en}"
    )

    required_mechs: list[str] = []
    src_pillars = t_src.therapeutic_pillars or t_src.physiological_goals
    if src_pillars:
        goal_map = {
            "hta_bp_control": "Control antihipertensivo / vasodilatación periférica sin elevación de K+",
            "raas_blockade": "Nefroprotección / bloqueo neurohormonal compatible con potasio y TFGe",
            "hfref_mortality_pillar": "Soporte hemodinámico/cardioprotector en IC compatible con estado electrolítico",
            "rate_control_af": "Control de frecuencia cardíaca selectivo sin toxicidad aditiva",
            "rhythm_control_af": "Control de ritmo antiarrítmico evitando prolongación QTc aditiva",
            "neuropathic_pain": "Modulación analgésica neuropática de baja carga anticolinérgica y mínima acumulación renal",
            "neuropathic_pain_focal": "Analgesia neuropática localizada tópica sin absorción sistémica relevante",
            "analgesia_antiinflammatory": "Control analgésico sin inhibición plaquetaria/COX-1 sistémica ni antagonismo renal prostaglandínico (ej. paracetamol o vía tópica localizada)",
            "analgesia_acute": "Alivio del dolor con margen de seguridad GI, hemorrágico y renal compatible con el esquema activo",
            "analgesia_topical": "Analgesia antiinflamatoria localizada tópica con absorción sistémica mínima",
            "gastric_acid_suppression": "Control sintomático del reflujo sin elevar sostenidamente el pH gástrico ni inhibir CYP2C19",
            "gerd_barrier": "Protección física de mucosa gástrica sin absorción sistémica",
            "glycemic_control_dm2": "Control glucémico sin riesgo de acidosis láctica ni hipoglucemia prolongada en ERC",
            "glycemic_control_basal": "Control glucémico basal titulable seguro en ERC avanzada/hospitalización",
            "anticoagulation_systemic": "Anticoagulación con vía de eliminación compatible con la función renal y hepática actual",
            "antiplatelet_cv": "Antiagregación arterial sin pérdida de bioactivación CYP2C19 ni sangrado excesivo",
            "lipid_lowering_cv": "Control lipídico de prevención CV evitando inhibición CYP3A4 o hepatotoxicidad",
            "parkinson_motor": "Soporte dopaminérgico sin acumulación tubular renal ni choque serotoninérgico",
            "ms_fatigue": "Manejo de fatiga neurológica sin acumulación renal ni prolongación QTc",
            "immunosuppression_transplant": "Inmunosupresión de mantenimiento preservando exposición estable del injerto",
            "antiepileptic": "Control anticonvulsivante sin inducción enzimática intensa ni titulación lenta incompatible con agudo",
            "depression_anxiety": "Control afectivo/ansiolítico con baja carga ACB y menor variabilidad CYP2D6/2C19",
            "antibacterial_mrsa": "Cobertura Gram-positivo / MRSA evitando síndrome serotoninérgico o nefrotoxicidad sinérgica",
            "antibacterial_systemic": "Cobertura antimicrobiana dirigida ajustada a función renal y sin cruces CYP/QTc",
            "bronchodilation_rescue_saba": "Broncodilatación de rescate rápida con mínimo impacto en K+ y frecuencia cardíaca",
        }
        for g in src_pillars[:3]:
            if g in goal_map:
                required_mechs.append(goal_map[g])
    if not required_mechs:
        required_mechs.append(f"Preservar la función terapéutica de {goal_lbl} por vía mecanística alternativa")

    excluded_paths: list[str] = []
    if profile.renal_status in ("moderate_ckd", "severe_ckd") or profile.renal_context in ("aki_unstable", "hemodialysis", "crrt"):
        excluded_paths.append("Evitar moléculas con excreción renal activa >50 % o metabolitos activos renales")
    if profile.hepatic_child_pugh in ("child_b", "child_c", "acute_cholestatic") or profile.hepatic_status == "impaired":
        excluded_paths.append("Evitar fármacos con alta extracción hepática (E_H >0,5) o hepatotoxicidad directa")
    mf = set(profile.metabolic_flags or [])
    if "hyperkalemia" in mf:
        excluded_paths.append("Evitar fármacos ahorradores de potasio o bloqueo SRAA sin quelante/vigilancia")
    if "baseline_qtc_prolonged" in mf:
        excluded_paths.append("Evitar prolongadores de canal hERG / intervalo QTc")
    if "hyponatremia" in mf:
        excluded_paths.append("Evitar inductores de SIADH / pérdida de sodio")
    if excluded_candidate_inns:
        excluded_names = [
            DRUG_BY_INN_EN[i].inn_es.split(" (")[0] if i in DRUG_BY_INN_EN else i
            for i in sorted(excluded_candidate_inns)[:4]
        ]
        excluded_paths.append(f"Excluidos por disponibilidad local o criterio clínico: {', '.join(excluded_names)}")

    ref_es: list[str] = []
    for r_inn in (reference_candidate_inns or [])[:4]:
        if r_inn in DRUG_BY_INN_EN:
            ref_es.append(DRUG_BY_INN_EN[r_inn].inn_es.split(" (")[0])
        else:
            ref_es.append(r_inn.capitalize())

    return TargetMechanisticProfile(
        therapeutic_goal_es=goal_lbl,
        required_mechanisms_es=required_mechs,
        excluded_pathways_es=excluded_paths,
        example_reference_inns_es=ref_es,
        guideline_basis_es=guideline_basis_es or "Referencia mecanística de clase (Guías Internacionales · Ficha técnica oficial)",
        epistemic_layer="E3_EXPLORATORY",
    )
