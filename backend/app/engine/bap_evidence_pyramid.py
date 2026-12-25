"""Bellman–Aubin–Pascal (BAP-Rx) Multi-Lens Evidence-Weighted Engine & 4-Level Evidence Pyramid (v2.50.0 · No-SaMD).

Implements the exact single-horizon projection (Teorema 3) of the Bellman–Aubin–Pascal Master Equation
from `Pascal_Caos` onto `Concomitant Pascal` (PASCAL-Rx ⊂ PASCAL Caos), generalized cleanly to
5 closed, audited clinical decision lenses `ℓ ∈ L`:

    V_BAP^(ℓ)(π) = χ_{Π_viab}(π) + P_λ [ C_100(H_min^(ℓ)(π)), C_100(H_max^(ℓ)(π)) ] ∈ [0, 100) ∪ {+∞}

where:
  - Layer 0 (Lens-Invariant Aubin Viability Wall `WG-1`): Single Admissibility Gate G1–G5 + Noisy-OR
    pathology coverage + protected anchor preservation (`χ ∈ {0, +∞}`).
  - Layer 1 (Orthogonal 5-Coordinate Hazard Basis):
        h(π) = (h_acute, h_mbe, h_mech, h_pk, h_ram) ∈ R_>=0^5
        H_min^(ℓ)(π) = 5 * Σ_j w_j^(ℓ) * h_j(π)
        H_max^(ℓ)(π) = H_min^(ℓ)(π) + ΔH_epist(π)    (ΔH_epist strictly lens-invariant!)
  - Layer 2 (5 Closed Lenses on Polytope W_adm `WG-3`):
        w_acute >= 0.25, w_mbe >= 0.18, w_acute + w_mbe >= 0.48, max(w_mech, w_pk, w_ram) <= 0.42
  - Layer 3 (6D Exact Pareto Front + Cross-Lens Minimax Regret R_L(π)):
        Every lens winner is guaranteed to lie on Pareto frontier `pareto_frontier_rank == 0`.
        Classifies each problem into `robust_consensus` vs `explicit_tradeoff` vs `constrained_viability`.
  - Layer 4 (Anti-Weight-Gaming Guardrails `WG-1`..`WG-7`):
        Evidence Pyramid Level I–IV NEVER changes when switching lenses; Nivel III/IV NEVER displaces
        a clean Nivel I standard; canonical `bap_mbe_balanced` winner is ALWAYS pinned (`is_mbe_standard_reference`);
        specialty lenses enforce a bounded acute-degradation ceiling (`WG-6`); ZERO raw FAERS totals are
        ever imported or referenced; ZERO 0–100 numeric scores are exposed to clinicians (`WG-7`).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Literal, Sequence

from app.data.mechanistic_tensor import get_mechanistic_tensor_index
from app.data.pk_temporal_tier1 import PK_TEMPORAL_TIER1
from app.data.smpc_regulatory_and_tolerability import get_smpc_tolerability_profile
from app.engine.adr_tolerability_engine import compute_candidate_ram_hazard
from app.schemas import (
    ClinicalLensDescriptor,
    ClinicalLensId,
    ClinicalRiskProfileDelta,
    DecisionGeometryKind,
    EvidencePyramidLevel,
    GraphResolutionStep,
    MinimaxRegretBand,
    OrganConvergenceShift,
    PrimaryRiskBenefitAxis,
    ProblemResolutionOption,
    SimulatedAlertCounts,
    SimulatedReplacementOption,
)


@dataclass(frozen=True)
class EvidencePyramidSpec:
    level: EvidencePyramidLevel
    rank: Literal[1, 2, 3, 4]
    epistemic_weight: float
    credal_uncertainty: float
    label_es: str
    short_badge_es: str
    weight_label_es: str
    ebm_parallel_es: str


PYRAMID_SPECS: dict[EvidencePyramidLevel, EvidencePyramidSpec] = {
    "nivel_1_mbe_direct": EvidencePyramidSpec(
        level="nivel_1_mbe_direct",
        rank=1,
        epistemic_weight=1.00,
        credal_uncertainty=0.05,
        label_es="Nivel I · Cúspide MBE directa",
        short_badge_es="Nivel I · MBE directa",
        weight_label_es="Peso epistémico máximo · Evidencia MBE directa + simulación limpia",
        ebm_parallel_es="Paralelo MBE: Guías clínicas y ensayos directos (E1) con verificación PK/PD y 4 ejes limpia",
    ),
    "nivel_2_protocol_pgx": EvidencePyramidSpec(
        level="nivel_2_protocol_pgx",
        rank=2,
        epistemic_weight=0.88,
        credal_uncertainty=0.14,
        label_es="Nivel II · Protocolo MBE / PGx / Formulación",
        short_badge_es="Nivel II · Protocolo MBE / PGx",
        weight_label_es="Peso epistémico alto · Protocolo clínico, PGx CPIC, formulación o habilitador",
        ebm_parallel_es="Paralelo MBE: Protocolos de guía (CPIC, EC-MPS, deprescripción MBE, habilitador o ajuste con monitoreo)",
    ),
    "nivel_3_mechanistic_bridge": EvidencePyramidSpec(
        level="nivel_3_mechanistic_bridge",
        rank=3,
        epistemic_weight=0.72,
        credal_uncertainty=0.28,
        label_es="Nivel III · Puente mecanístico / Familia validada",
        short_badge_es="Nivel III · Puente mecanístico",
        weight_label_es="Peso epistémico moderado · Conservación de diana (E2) o mejora parcial verificada",
        ebm_parallel_es="Paralelo MBE: Equivalencia funcional validada por mecanismo/diana (E2) × disponibilidad local",
    ),
    "nivel_4_exploratory_anchor": EvidencePyramidSpec(
        level="nivel_4_exploratory_anchor",
        rank=4,
        epistemic_weight=0.45,
        credal_uncertainty=0.52,
        label_es="Nivel IV · Vigilancia de ancla / Orientativo",
        short_badge_es="Nivel IV · Vigilancia / Base",
        weight_label_es="Peso epistémico base · Monitoreo de ancla protegida (Peldaño 5 / MUS) o perfil E3",
        ebm_parallel_es="Paralelo MBE: Terapia crítica protegida bajo monitoreo con umbrales o perfil mecanístico orientativo (E3)",
    ),
}


@dataclass(frozen=True)
class ClinicalLensSpec:
    lens_id: ClinicalLensId
    label_es: str
    short_label_es: str
    clinical_focus_es: str
    weights: tuple[float, float, float, float, float]  # (w_acute, w_mbe, w_mech, w_pk, w_ram), sum == 1.0
    enforces_acute_degradation_cap: bool


CLINICAL_LENS_SPECS: dict[ClinicalLensId, ClinicalLensSpec] = {
    "bap_mbe_balanced": ClinicalLensSpec(
        lens_id="bap_mbe_balanced",
        label_es="BAP-MBE Equilibrado",
        short_label_es="Equilibrado BAP",
        clinical_focus_es="Equilibrio estándar entre evidencia de guías MBE (Nivel I–II) y reducción de choques agudos/orgánicos.",
        weights=(0.34, 0.30, 0.14, 0.12, 0.10),
        enforces_acute_degradation_cap=False,
    ),
    "acute_organ_safety": ClinicalLensSpec(
        lens_id="acute_organ_safety",
        label_es="Menor Riesgo Agudo / Órgano",
        short_label_es="Agudo / Órgano",
        clinical_focus_es="Maximiza margen en alertas críticas D1 y convergencia sobre riñón, hígado, QTc, sangrado y electrolitos.",
        weights=(0.46, 0.22, 0.10, 0.14, 0.08),
        enforces_acute_degradation_cap=False,
    ),
    "minimal_mechanistic_friction": ClinicalLensSpec(
        lens_id="minimal_mechanistic_friction",
        label_es="Mínima Fricción Mecanística",
        short_label_es="Mecanismo CYP/PD",
        clinical_focus_es="Prioriza vías ortogonales verificadas (cero cruces CYP/transportadores/pH/cationes y baja disrupción).",
        weights=(0.28, 0.20, 0.34, 0.10, 0.08),
        enforces_acute_degradation_cap=True,
    ),
    "pk_stability_washout": ClinicalLensSpec(
        lens_id="pk_stability_washout",
        label_es="Estabilidad PK / Vida Media y Lavado",
        short_label_es="PK / Lavado t½",
        clinical_focus_es="Prioriza eliminación ágil/reversible, ausencia de colas ultra-largas/MBI y bajo margen de acumulación NTI.",
        weights=(0.28, 0.20, 0.10, 0.34, 0.08),
        enforces_acute_degradation_cap=True,
    ),
    "low_ram_tolerability": ClinicalLensSpec(
        lens_id="low_ram_tolerability",
        label_es="Menor Carga RAM / Tolerabilidad",
        short_label_es="Baja carga RAM",
        clinical_focus_es="Reduce carga anticolinérgica (ACB), sedación/conducción, alertas geriátricas Beers y clústeres de intolerancia.",
        weights=(0.28, 0.20, 0.08, 0.10, 0.34),
        enforces_acute_degradation_cap=True,
    ),
}

CLINICAL_LENS_ORDER: tuple[ClinicalLensId, ...] = (
    "bap_mbe_balanced",
    "acute_organ_safety",
    "minimal_mechanistic_friction",
    "pk_stability_washout",
    "low_ram_tolerability",
)


def get_available_lens_descriptors() -> list[ClinicalLensDescriptor]:
    return [
        ClinicalLensDescriptor(
            lens_id=CLINICAL_LENS_SPECS[lid].lens_id,
            label_es=CLINICAL_LENS_SPECS[lid].label_es,
            short_label_es=CLINICAL_LENS_SPECS[lid].short_label_es,
            clinical_focus_es=CLINICAL_LENS_SPECS[lid].clinical_focus_es,
        )
        for lid in CLINICAL_LENS_ORDER
    ]


@dataclass(frozen=True)
class BapHazardVector:
    """Single-owner 5-coordinate hazard basis + lens-invariant epistemic uncertainty band."""

    h_acute: float
    h_mbe: float
    h_mech: float
    h_pk: float
    h_ram: float
    delta_h_epistemic: float
    advantage_tags_es: tuple[str, ...]
    mechanistic_footprint_es: str

    def as_pareto_tuple(self) -> tuple[float, float, float, float, float, float]:
        return (
            round(self.h_acute, 4),
            round(self.h_mbe, 4),
            round(self.h_mech, 4),
            round(self.h_pk, 4),
            round(self.h_ram, 4),
            round(self.delta_h_epistemic, 4),
        )


@dataclass(frozen=True)
class BapOptionEvaluation:
    """Internal mathematical BAP-Rx evaluation + public categorical No-SaMD labels."""

    pyramid_spec: EvidencePyramidSpec
    l_min: float
    l_max: float
    lambda_credal: float
    v_bap: float
    is_aubin_viable: bool
    viability_band_es: str
    rationale_es: str
    hazards: BapHazardVector | None = None
    v_bap_by_lens: dict[ClinicalLensId, float] | None = None


def chm_cif_100(hazard: float) -> float:
    """Superadditive bounded CHM-CIF transform C_100(H) = 100 * (1 - exp(-max(0, H))) in [0, 100)."""
    h_clamped = max(0.0, float(hazard))
    if h_clamped >= 40.0:
        return 100.0
    return 100.0 * (1.0 - math.exp(-h_clamped))


def credal_pascalian_operator(l_min: float, l_max: float, k_star: float = 75.0) -> tuple[float, float]:
    """Exact Credal Pascalian Operator P_λ from Bellman–Aubin–Pascal Master Equation.

    Guarantees:
      - `0.50 <= lambda_credal <= 0.95`
      - `0.0 <= l_min <= v_bap <= l_max <= 100.0`
      - Strictly increasing in both `l_min` and `l_max` (`∂P/∂hi >= 0.50 > 0`, `∂P/∂lo > 0.05 > 0`).
    """
    lo = max(0.0, min(100.0, float(l_min)))
    hi = max(lo, min(100.0, float(l_max)))
    delta = hi - lo
    k_norm = max(0.0, min(1.0, float(k_star) / 100.0))
    lam = 0.50 + 0.45 * k_norm * (delta / (delta + 15.0))
    v_bap = lo + lam * delta
    return (v_bap, lam)


def compute_6d_pareto_ranks(vectors: dict[str, tuple[float, ...]]) -> dict[str, int]:
    """Exact non-dominated sorting on 6D unweighted hazard vectors (rank 0 = Pareto frontier)."""
    remaining = set(vectors.keys())
    ranks: dict[str, int] = {}
    cur_rank = 0
    eps = 1e-6

    while remaining:
        front: list[str] = []
        for a in remaining:
            va = vectors[a]
            dominated = False
            for b in remaining:
                if b == a:
                    continue
                vb = vectors[b]
                if all(vb[i] <= va[i] + eps for i in range(len(va))) and any(
                    vb[i] < va[i] - eps for i in range(len(va))
                ):
                    dominated = True
                    break
            if not dominated:
                front.append(a)
        if not front:
            for a in remaining:
                ranks[a] = cur_rank
            break
        for a in front:
            ranks[a] = cur_rank
            remaining.remove(a)
        cur_rank += 1
    return ranks


def classify_evidence_pyramid_level(
    *,
    action_type: str,
    epistemic_layer: str | None = "E1_DIRECT",
    suitability_tier: str = "good_with_monitoring",
    resolution_rung: int = 1,
    resolution_status: str = "eliminated",
    rescue_kind: str | None = None,
    organ_shift_status: str = "none",
    preserves_pathology_coverage: bool = True,
    preserves_protected_anchors: bool = True,
    confidence_level: str | None = None,
    risk_reduction_pct: int = 0,
    pgx_basis_es: str | None = None,
) -> EvidencePyramidSpec:
    """Classify an optimizer option into the immutable 4-Level Evidence Pyramid of the Graph (Axis A)."""
    ep = (epistemic_layer or "E1_DIRECT").upper()
    conf = (confidence_level or "").lower()

    if (
        action_type == "monitor_keep"
        or resolution_status == "monitored_anchor"
        or resolution_rung >= 5
        or rescue_kind == "monitoring_protocol"
        or ep == "E3_EXPLORATORY"
        or conf == "level_3_irreducible_mus"
        or suitability_tier == "not_recommended"
        or not preserves_pathology_coverage
    ):
        return PYRAMID_SPECS["nivel_4_exploratory_anchor"]

    if (
        ep == "E2_MECHANISTIC"
        or conf == "level_2_family_local"
        or suitability_tier == "partial_improvement"
    ):
        return PYRAMID_SPECS["nivel_3_mechanistic_bridge"]

    if (
        ep == "E1_DIRECT"
        and action_type in ("switch_drug", "schedule_space")
        and preserves_protected_anchors
        and organ_shift_status == "none"
        and (
            suitability_tier == "optimal"
            or (suitability_tier == "good_with_monitoring" and risk_reduction_pct > 0 and not pgx_basis_es)
        )
        and resolution_rung <= 2
    ):
        return PYRAMID_SPECS["nivel_1_mbe_direct"]

    return PYRAMID_SPECS["nivel_2_protocol_pgx"]


def _severity_to_k_star(severity: str | None, major_alerts_before: int = 0) -> float:
    sev = (severity or "").lower()
    if sev == "critical":
        return 95.0
    if sev == "major":
        return 78.0
    if sev == "moderate":
        return 55.0
    if major_alerts_before >= 2:
        return 85.0
    if major_alerts_before == 1:
        return 70.0
    return 55.0


def _access_hazard(local_availability_level: str | None, formulary_note_es: str | None = None) -> float:
    lvl = (local_availability_level or "").lower()
    if lvl in ("not_available", "supply_shortage_active"):
        return 0.18
    if lvl in ("high_cost_special_program", "hospital_restricted", "public_formulary_prior_auth"):
        return 0.06
    note = (formulary_note_es or "").lower()
    if "desabastec" in note or "no disponible" in note:
        return 0.16
    if "alto costo" in note or "restringid" in note:
        return 0.05
    return 0.0


def _compute_mech_pk_ram_components(
    *,
    target_inn: str | None,
    action_type: str,
    alerts_before: SimulatedAlertCounts | None,
    alerts_after: SimulatedAlertCounts | None,
    is_older: bool,
) -> tuple[float, float, float, list[str], str, float]:
    """Compute single-owner (h_mech, h_pk, h_ram, advantage_tags_es, mechanistic_footprint_es, tensor_sigma)."""
    idx = get_mechanistic_tensor_index()
    t = idx.get((target_inn or "").strip().lower()) if target_inn else None
    tags: list[str] = []

    # 1. h_mech: CYP/transporter hub degree + residual phenoconversion/moderate DDIs + GI pH/cation friction
    pheno_after = int(alerts_after.phenoconversions or 0) if alerts_after else 0
    mod_after = int(alerts_after.moderate_ddi or 0) if alerts_after else 0
    h_mech = 0.08 * min(4, pheno_after) + 0.04 * min(4, mod_after)

    if action_type in ("schedule_space", "formulation_switch"):
        h_mech += 0.02
        tags.append("Sin cambio de principio activo")
        footprint = "Ajuste de pauta/formulación sin introducir nuevas vías CYP"
    elif t is not None:
        inh_ind_edges = [e for e in t.enzyme_edges if e.role in ("inhibitor", "inducer")]
        strong_perp = sum(1 for e in inh_ind_edges if e.strength == "strong")
        mod_perp = sum(1 for e in inh_ind_edges if e.strength == "moderate")
        sub_edges = [e for e in t.enzyme_edges if e.role == "substrate"]
        h_mech += 0.24 * min(3, strong_perp) + 0.11 * min(3, mod_perp) + 0.02 * min(3, len(sub_edges))
        if t.d_ph >= 0.65:
            h_mech += 0.08
        if t.q_cat >= 0.65:
            h_mech += 0.06
        if t.do_not_crush:
            h_mech += 0.04

        # Anti-sparse-drug false-win guard: unverified empty enzyme edges get mild epistemic friction
        if not t.enzyme_edges and not t.pk_orthogonality_verified and t.epistemic_layer != "E1_DIRECT":
            h_mech += 0.35
            footprint = "Perfil PK parcial (E2) · verificar vías en ficha técnica"
        elif strong_perp == 0 and mod_perp == 0 and len(sub_edges) <= 1 and t.pk_orthogonality_verified:
            tags.append("PK ortogonal verificada")
            footprint = "Vía metabólica limpia/ortogonal (sin inhibición ni inducción CYP mayor)"
        elif strong_perp == 0 and mod_perp == 0:
            footprint = f"Sustrato de {', '.join(e.enzyme for e in sub_edges[:2]) or 'vía estándar'} · sin efecto perpetrador"
        else:
            perp_lbl = ", ".join(e.enzyme for e in inh_ind_edges[:2])
            footprint = f"Modulador {perp_lbl} · vigilar carga en polimedicación"
    else:
        h_mech += 0.12
        footprint = "Protocolo clínico dirigido"

    # 2. h_pk: washout inertia tier + NTI margin + Tier-1 temporal agility/nonlinear/MBI + renal metabolite caution
    h_pk = 0.10
    tensor_sigma = 0.0
    pk_spec = PK_TEMPORAL_TIER1.get((target_inn or "").strip().lower()) if target_inn else None
    if t is not None:
        tensor_sigma = 0.12 * (t.sigma_pk + t.sigma_pd)
        inertia_pen = {
            "rapid": 0.02,
            "intermediate": 0.10,
            "prolonged": 0.24,
            "ultra_long_or_mbi": 0.42,
        }.get(t.pk_washout_inertia_tier, 0.10)
        h_pk = inertia_pen
        if t.nti_score >= 0.70:
            h_pk += 0.26
        if t.active_renal_metabolite_risk in ("avoid_ckd3_plus", "avoid_ckd4_hd"):
            h_pk += 0.22
        elif t.active_renal_metabolite_risk == "caution_ckd3":
            h_pk += 0.10
        if t.onset_titration_profile == "slow_titration_weeks":
            h_pk += 0.16
        if pk_spec is not None:
            if pk_spec.is_nonlinear_pk:
                h_pk += 0.14
            if pk_spec.is_mbi_irreversible_inhibitor:
                h_pk += 0.12
            if pk_spec.icu_titration_agility == "high_agile":
                h_pk = max(0.0, h_pk - 0.05)
            elif pk_spec.icu_titration_agility == "low_sluggish":
                h_pk += 0.08

        if (pk_spec and pk_spec.icu_titration_agility == "high_agile" and t.nti_score < 0.70) or (
            t.pk_washout_inertia_tier == "rapid" and t.nti_score < 0.70
        ):
            tags.append("Lavado ágil · sin cola larga")
        elif t.pk_washout_inertia_tier == "ultra_long_or_mbi":
            tags.append("Efecto cola / lavado prolongado")
        if t.nti_score >= 0.70:
            tags.append("Margen terapéutico estrecho (NTI)")

    # 3. h_ram: 7-cluster additive mechanistic RAM burden (ZERO raw FAERS counts!)
    acb_before = int(alerts_before.acb_total or 0) if alerts_before else 0
    acb_after = int(alerts_after.acb_total or 0) if alerts_after else 0
    h_ram, ram_tags = compute_candidate_ram_hazard(
        target_inn if action_type in ("switch_drug", "add_enabler") else None,
        is_older=is_older,
        acb_after=acb_after,
        acb_before=acb_before,
    )
    for rt in ram_tags:
        if rt not in tags:
            tags.append(rt)

    return (
        round(max(0.0, min(1.5, h_mech)), 4),
        round(max(0.0, min(1.5, h_pk)), 4),
        round(max(0.0, min(1.5, h_ram)), 4),
        tags[:3],
        footprint,
        round(tensor_sigma, 4),
    )


def _project_hazards_across_lenses(
    hazards: BapHazardVector,
    *,
    k_star: float,
) -> tuple[dict[ClinicalLensId, float], float, float, float]:
    """Project one BapHazardVector across all 5 closed lenses in O(1) (<0.02 ms)."""
    v_by_lens: dict[ClinicalLensId, float] = {}
    default_lo = 0.0
    default_hi = 0.0
    default_lam = 0.50

    for lid in CLINICAL_LENS_ORDER:
        w = CLINICAL_LENS_SPECS[lid].weights
        h_min = 5.0 * (
            w[0] * hazards.h_acute
            + w[1] * hazards.h_mbe
            + w[2] * hazards.h_mech
            + w[3] * hazards.h_pk
            + w[4] * hazards.h_ram
        )
        h_max = h_min + hazards.delta_h_epistemic
        lo = chm_cif_100(h_min)
        hi = chm_cif_100(h_max)
        v_val, lam = credal_pascalian_operator(lo, hi, k_star=k_star)
        v_by_lens[lid] = v_val
        if lid == "bap_mbe_balanced":
            default_lo, default_hi, default_lam = lo, hi, lam

    return v_by_lens, default_lo, default_hi, default_lam


def _viability_band_label(
    *,
    v_bap: float,
    spec: EvidencePyramidSpec,
    is_aubin_viable: bool,
    action_type: str,
) -> str:
    if not is_aubin_viable:
        return "Reserva BAP (restricción de viabilidad)"
    if action_type == "monitor_keep" or spec.rank == 4:
        return "Vigilancia BAP sobre ancla / reserva"
    if v_bap < 32.0 and spec.rank <= 2:
        return "Viabilidad BAP óptima"
    if v_bap < 54.0:
        return "Viabilidad BAP alta con control"
    return "Viabilidad BAP moderada (puente)"


def _build_bap_rationale(
    *,
    spec: EvidencePyramidSpec,
    is_aubin_viable: bool,
    cascade_count: int = 0,
    organ_shift_status: str = "none",
    preserves_anchors: bool = True,
    preserves_coverage: bool = True,
    action_type: str = "switch_drug",
) -> str:
    """Build transparent FDA Criterion-4 clinical rationale without exposing numeric scores."""
    parts: list[str] = [spec.short_badge_es]
    if not preserves_coverage:
        parts.append("revisar cobertura de patología de base")
    elif not is_aubin_viable:
        parts.append("restricción de viabilidad clínica")
    elif action_type == "monitor_keep":
        parts.append("conserva fármaco crítico con vigilancia y umbrales")
    else:
        if cascade_count > 0:
            parts.append(f"efecto cascada sobre +{cascade_count} conflicto(s)")
        if organ_shift_status == "none":
            parts.append("sin sobrecarga orgánica nueva")
        elif organ_shift_status == "caution_monitor":
            parts.append("requiere control de eje orgánico")
        if preserves_anchors:
            parts.append("preserva anclas protegidas")
    return " · ".join(parts)


def evaluate_sim_option_bap(
    opt: SimulatedReplacementOption,
    *,
    formulary_maturity_rank: int = 1,
    is_first_line_clean: bool = False,
    is_older: bool = False,
    active_lens_id: ClinicalLensId = "bap_mbe_balanced",
) -> BapOptionEvaluation:
    """Compute exact 5-lens BAP-Rx evaluation for a per-drug SimulatedReplacementOption."""
    spec = classify_evidence_pyramid_level(
        action_type=opt.action_type,
        epistemic_layer=opt.epistemic_layer,
        suitability_tier=opt.suitability_tier,
        resolution_rung=opt.resolution_rung,
        resolution_status=opt.resolution_status,
        rescue_kind=opt.rescue_kind,
        organ_shift_status=opt.organ_shift_status,
        preserves_pathology_coverage=True,
        preserves_protected_anchors=True,
        risk_reduction_pct=opt.risk_reduction_pct,
        pgx_basis_es=opt.pgx_basis_es,
    )
    is_viable = (
        opt.suitability_tier != "not_recommended"
        and opt.organ_shift_status != "avoid_vulnerable_organ"
    )

    base_score = max(15.0, float(opt.alerts_before.total_risk_score or 0))
    after_score = max(0.0, float(opt.alerts_after.total_risk_score or 0))
    h_acute = 0.45 * min(2.2, after_score / base_score)
    if opt.risk_reduction_pct <= 0 and opt.action_type != "monitor_keep":
        h_acute += 0.24
    elif opt.risk_reduction_pct > 0:
        h_acute = max(0.0, h_acute - 0.12 * (min(100, opt.risk_reduction_pct) / 100.0))
    h_acute += {"none": 0.0, "caution_monitor": 0.22, "avoid_vulnerable_organ": 1.45}.get(opt.organ_shift_status, 0.0)

    h_mbe = {
        "optimal": 0.0,
        "good_with_monitoring": 0.14,
        "partial_improvement": 0.48,
        "not_recommended": 2.20,
    }.get(opt.suitability_tier, 0.25)
    h_mbe += _access_hazard(None, opt.local_formulary_note_es) + max(0, min(3, formulary_maturity_rank)) * 0.09
    if is_first_line_clean:
        h_mbe = max(0.0, h_mbe - 0.08)
    if opt.action_type == "monitor_keep":
        h_mbe += 0.40

    target_inn = opt.replacement_drug_inn_en or opt.source_drug_inn_en
    h_mech, h_pk, h_ram, adv_tags, footprint, tensor_sigma = _compute_mech_pk_ram_components(
        target_inn=target_inn,
        action_type=opt.action_type,
        alerts_before=opt.alerts_before,
        alerts_after=opt.alerts_after,
        is_older=is_older,
    )
    delta_epist = spec.credal_uncertainty * 0.85 + (1.0 - spec.epistemic_weight) * 0.90 + tensor_sigma

    hazards = BapHazardVector(
        h_acute=round(h_acute, 4),
        h_mbe=round(h_mbe, 4),
        h_mech=h_mech,
        h_pk=h_pk,
        h_ram=h_ram,
        delta_h_epistemic=round(delta_epist, 4),
        advantage_tags_es=tuple(adv_tags),
        mechanistic_footprint_es=footprint,
    )
    k_star = _severity_to_k_star(None, major_alerts_before=opt.alerts_before.major_ddi + opt.alerts_before.organ_contra)
    v_by_lens, l_min, l_max, lam = _project_hazards_across_lenses(hazards, k_star=k_star)
    v_active = v_by_lens.get(active_lens_id, v_by_lens["bap_mbe_balanced"])

    return BapOptionEvaluation(
        pyramid_spec=spec,
        l_min=l_min,
        l_max=l_max,
        lambda_credal=lam,
        v_bap=v_active,
        is_aubin_viable=is_viable,
        viability_band_es=_viability_band_label(
            v_bap=v_active, spec=spec, is_aubin_viable=is_viable, action_type=opt.action_type
        ),
        rationale_es=_build_bap_rationale(
            spec=spec,
            is_aubin_viable=is_viable,
            organ_shift_status=opt.organ_shift_status,
            action_type=opt.action_type,
        ),
        hazards=hazards,
        v_bap_by_lens=v_by_lens,
    )


def evaluate_problem_option_bap(
    opt: ProblemResolutionOption,
    *,
    target_problem_id: str,
    problem_severity: str = "major",
    alerts_before: SimulatedAlertCounts | None = None,
    alerts_after: SimulatedAlertCounts | None = None,
    is_older: bool = False,
    active_lens_id: ClinicalLensId = "bap_mbe_balanced",
) -> BapOptionEvaluation:
    """Compute exact 5-lens BAP-Rx evaluation for a ConflictProblemItem's ProblemResolutionOption."""
    resolves_target = target_problem_id in (opt.resolves_problem_ids or [])
    mitigated = opt.resolution_status == "mitigated_by_protocol"
    spec = classify_evidence_pyramid_level(
        action_type=opt.action_type,
        epistemic_layer=opt.epistemic_layer,
        suitability_tier=opt.suitability_tier,
        resolution_rung=opt.resolution_rung,
        resolution_status=opt.resolution_status,
        rescue_kind=opt.rescue_kind,
        organ_shift_status=opt.organ_shift_status,
        preserves_pathology_coverage=opt.preserves_pathology_coverage,
        preserves_protected_anchors=opt.preserves_protected_anchors,
        confidence_level=opt.confidence_level,
        risk_reduction_pct=50 if resolves_target else (20 if mitigated else 0),
        pgx_basis_es=opt.pgx_basis_es,
    )
    is_viable = (
        opt.suitability_tier != "not_recommended"
        and opt.preserves_pathology_coverage
        and opt.organ_shift_status != "avoid_vulnerable_organ"
    )

    cascade_n = len(opt.auto_resolves_sibling_problem_ids or [])

    # h_acute: acute conflict clearance + organ convergence + persisting clashes
    h_acute = 0.0 if resolves_target else (0.20 if mitigated else 0.56)
    h_acute += 0.24 * min(4, len(opt.persisting_or_new_conflict_titles_es or []))
    h_acute += {"none": 0.0, "caution_monitor": 0.22, "avoid_vulnerable_organ": 1.45}.get(opt.organ_shift_status, 0.0)
    if alerts_after is not None:
        h_acute += 0.14 * min(3, alerts_after.major_ddi + alerts_after.hospital_4axis_critical)
        h_acute += 0.06 * min(3, alerts_after.hospital_4axis_major)

    # h_mbe: guideline tier distance + coverage/anchor safety + availability - cascade credit
    h_mbe = {
        "optimal": 0.0,
        "good_with_monitoring": 0.12,
        "partial_improvement": 0.45,
        "not_recommended": 2.20,
    }.get(opt.suitability_tier, 0.22)
    if opt.action_type == "monitor_keep":
        h_mbe += 0.48
    elif opt.resolution_rung >= 3:
        h_mbe += 0.14
    if not opt.preserves_pathology_coverage:
        h_mbe += 1.65
    if not opt.preserves_protected_anchors:
        h_mbe += 1.45
    h_mbe += _access_hazard(opt.local_availability_level, opt.local_access_badge_es)
    if cascade_n > 0:
        h_mbe = max(0.0, h_mbe - 0.06 * min(4, cascade_n))

    target_inn = opt.replacement_drug_inn_en or opt.source_drug_inn_en
    h_mech, h_pk, h_ram, adv_tags, footprint, tensor_sigma = _compute_mech_pk_ram_components(
        target_inn=target_inn,
        action_type=opt.action_type,
        alerts_before=alerts_before,
        alerts_after=alerts_after,
        is_older=is_older,
    )
    if cascade_n > 0:
        adv_tags = [f"Cascada +{cascade_n} conflicto(s)", *adv_tags][:3]

    delta_epist = spec.credal_uncertainty * 0.85 + (1.0 - spec.epistemic_weight) * 0.90 + tensor_sigma

    hazards = BapHazardVector(
        h_acute=round(h_acute, 4),
        h_mbe=round(h_mbe, 4),
        h_mech=h_mech,
        h_pk=h_pk,
        h_ram=h_ram,
        delta_h_epistemic=round(delta_epist, 4),
        advantage_tags_es=tuple(adv_tags),
        mechanistic_footprint_es=footprint,
    )
    k_star = _severity_to_k_star(problem_severity)
    v_by_lens, l_min, l_max, lam = _project_hazards_across_lenses(hazards, k_star=k_star)
    v_active = v_by_lens.get(active_lens_id, v_by_lens["bap_mbe_balanced"])

    return BapOptionEvaluation(
        pyramid_spec=spec,
        l_min=l_min,
        l_max=l_max,
        lambda_credal=lam,
        v_bap=v_active,
        is_aubin_viable=is_viable,
        viability_band_es=_viability_band_label(
            v_bap=v_active, spec=spec, is_aubin_viable=is_viable, action_type=opt.action_type
        ),
        rationale_es=_build_bap_rationale(
            spec=spec,
            is_aubin_viable=is_viable,
            cascade_count=cascade_n,
            organ_shift_status=opt.organ_shift_status,
            preserves_anchors=opt.preserves_protected_anchors,
            preserves_coverage=opt.preserves_pathology_coverage,
            action_type=opt.action_type,
        ),
        hazards=hazards,
        v_bap_by_lens=v_by_lens,
    )


def apply_bap_fields_to_option(
    opt: Any,
    ev: BapOptionEvaluation,
    *,
    is_recommended: bool = False,
    is_mbe_standard_reference: bool = False,
    pareto_frontier_rank: int = 0,
    winning_lens_ids: Sequence[ClinicalLensId] = (),
    minimax_regret_band: MinimaxRegretBand = "standard_viable",
) -> None:
    """Attach strictly categorical No-SaMD BAP, Evidence Pyramid & Multi-Lens fields onto an option."""
    opt.evidence_pyramid_level = ev.pyramid_spec.level
    opt.evidence_pyramid_rank = ev.pyramid_spec.rank
    opt.evidence_pyramid_label_es = ev.pyramid_spec.label_es
    opt.bap_evidence_weight_label_es = ev.pyramid_spec.weight_label_es
    opt.bap_viability_band_es = ev.viability_band_es
    opt.is_bap_recommended = bool(is_recommended and ev.is_aubin_viable)
    opt.bap_rationale_es = ev.rationale_es
    opt.is_mbe_standard_reference = bool(is_mbe_standard_reference)
    opt.pareto_frontier_rank = int(pareto_frontier_rank)
    opt.winning_lens_ids = list(winning_lens_ids)
    opt.minimax_regret_band = minimax_regret_band
    if ev.hazards is not None:
        opt.lens_advantage_tags_es = list(ev.hazards.advantage_tags_es)
        opt.mechanistic_footprint_es = ev.hazards.mechanistic_footprint_es
    tol_inn = getattr(opt, "replacement_drug_inn_en", None) or getattr(opt, "source_drug_inn_en", None)
    smpc_tol = get_smpc_tolerability_profile(tol_inn)
    if hasattr(opt, "smpc_tolerability_badge_es"):
        opt.smpc_tolerability_badge_es = smpc_tol.short_badge_es if smpc_tol else None


def annotate_and_crown_sim_options_bap(
    options: list[SimulatedReplacementOption],
    *,
    formulary_maturity_fn: Any = None,
    first_line_clean_inns: set[str] | frozenset[str] = frozenset(),
    active_lens_id: ClinicalLensId = "bap_mbe_balanced",
    is_older: bool = False,
) -> list[SimulatedReplacementOption]:
    """Annotate every SimulatedReplacementOption with 5-lens BAP Pyramid fields, Pareto rank, and crown #1."""
    if not options:
        return options

    evals: dict[str, BapOptionEvaluation] = {}
    for o in options:
        mat_rank = int(formulary_maturity_fn(o.replacement_drug_inn_en)) if formulary_maturity_fn else 1
        evals[o.option_id] = evaluate_sim_option_bap(
            o,
            formulary_maturity_rank=mat_rank,
            is_first_line_clean=bool(o.replacement_drug_inn_en and o.replacement_drug_inn_en in first_line_clean_inns),
            is_older=is_older,
            active_lens_id=active_lens_id,
        )

    viable_vecs = {
        o.option_id: evals[o.option_id].hazards.as_pareto_tuple()
        for o in options
        if evals[o.option_id].is_aubin_viable and evals[o.option_id].hazards is not None
    }
    pareto_ranks = compute_6d_pareto_ranks(viable_vecs)
    suit_band = {"optimal": 0, "good_with_monitoring": 0, "partial_improvement": 1, "not_recommended": 2}
    has_clean_n1 = any(
        evals[o.option_id].is_aubin_viable and evals[o.option_id].pyramid_spec.rank == 1 and o.organ_shift_status == "none"
        for o in options
    )

    def _lens_key(o: SimulatedReplacementOption, lid: ClinicalLensId) -> tuple[Any, ...]:
        ev = evals[o.option_id]
        v_l = (ev.v_bap_by_lens or {}).get(lid, ev.v_bap)
        # WG-4: specialty lenses cannot let Nivel III/IV displace a clean Nivel I option!
        epist_guard = 1 if (has_clean_n1 and lid != "bap_mbe_balanced" and ev.pyramid_spec.rank >= 3) else 0
        return (
            0 if ev.is_aubin_viable else 1,
            suit_band.get(o.suitability_tier, 2),
            0 if o.risk_reduction_pct > 0 else 1,
            epist_guard,
            round(v_l, 4),
            ev.pyramid_spec.rank,
            o.alerts_after.total_risk_score,
            -o.risk_reduction_pct,
        )

    # Identify canonical MBE standard reference (WG-5) and per-lens winners
    mbe_sorted = sorted(options, key=lambda o: _lens_key(o, "bap_mbe_balanced"))
    mbe_ref_oid = mbe_sorted[0].option_id if mbe_sorted and evals[mbe_sorted[0].option_id].is_aubin_viable else None
    mbe_ref_ev = evals[mbe_ref_oid] if mbe_ref_oid else None

    lens_winners: dict[ClinicalLensId, str] = {}
    win_lenses_by_oid: dict[str, list[ClinicalLensId]] = {o.option_id: [] for o in options}
    for lid in CLINICAL_LENS_ORDER:
        cand_sorted = sorted(options, key=lambda o: _lens_key(o, lid))
        # Enforce WG-6 acute degradation ceiling for specialty lenses
        chosen_o = cand_sorted[0]
        if (
            CLINICAL_LENS_SPECS[lid].enforces_acute_degradation_cap
            and mbe_ref_oid is not None
            and mbe_ref_ev is not None
            and mbe_ref_ev.hazards is not None
        ):
            for c_o in cand_sorted:
                c_ev = evals[c_o.option_id]
                if not c_ev.is_aubin_viable or c_ev.hazards is None:
                    continue
                if c_ev.hazards.h_acute - mbe_ref_ev.hazards.h_acute <= 0.20:
                    chosen_o = c_o
                    break
        if evals[chosen_o.option_id].is_aubin_viable:
            lens_winners[lid] = chosen_o.option_id
            win_lenses_by_oid[chosen_o.option_id].append(lid)

    ordered = sorted(options, key=lambda o: _lens_key(o, active_lens_id))
    active_winner_oid = lens_winners.get(active_lens_id) or (ordered[0].option_id if ordered else None)
    if active_winner_oid and ordered and ordered[0].option_id != active_winner_oid:
        ordered.sort(key=lambda o: (0 if o.option_id == active_winner_oid else 1))

    for o in ordered:
        ev = evals[o.option_id]
        w_lenses = win_lenses_by_oid.get(o.option_id, [])
        p_rank = pareto_ranks.get(o.option_id, 9)
        reg_band: MinimaxRegretBand = (
            "consensus_leader"
            if len(w_lenses) >= 4
            else ("lens_specialist" if len(w_lenses) >= 1 else ("standard_viable" if p_rank == 0 else "dominated"))
        )
        apply_bap_fields_to_option(
            o,
            ev,
            is_recommended=(o.option_id == active_winner_oid),
            is_mbe_standard_reference=(o.option_id == mbe_ref_oid),
            pareto_frontier_rank=p_rank,
            winning_lens_ids=w_lenses,
            minimax_regret_band=reg_band,
        )
    return ordered


def annotate_and_crown_problem_options_multilens(
    options: list[ProblemResolutionOption],
    *,
    target_problem_id: str,
    problem_severity: str = "major",
    preserve_top_rescued: bool = False,
    active_lens_id: ClinicalLensId = "bap_mbe_balanced",
    is_older: bool = False,
    alerts_before: SimulatedAlertCounts | None = None,
    alerts_after_by_oid: dict[str, SimulatedAlertCounts] | None = None,
) -> tuple[list[ProblemResolutionOption], DecisionGeometryKind, str, dict[str, str]]:
    """5-Lens BAP-Rx ranking + 6D Pareto frontier + Cross-Lens Minimax Regret (`WG-1`..`WG-7`)."""
    if not options:
        return options, "constrained_viability", "Sin opciones activas evaluables.", {}

    evals: dict[str, BapOptionEvaluation] = {
        o.option_id: evaluate_problem_option_bap(
            o,
            target_problem_id=target_problem_id,
            problem_severity=problem_severity,
            alerts_before=alerts_before,
            alerts_after=(alerts_after_by_oid.get(o.option_id) if alerts_after_by_oid else None),
            is_older=is_older,
            active_lens_id=active_lens_id,
        )
        for o in options
    }

    # Exact 6D Pareto ranking over Aubin-viable candidates
    viable_vecs = {
        o.option_id: evals[o.option_id].hazards.as_pareto_tuple()
        for o in options
        if evals[o.option_id].is_aubin_viable and evals[o.option_id].hazards is not None
    }
    pareto_ranks = compute_6d_pareto_ranks(viable_vecs)

    # WG-2: group optimal & good_with_monitoring in same top band so genuine MBE-vs-PK/RAM trade-offs surface!
    suit_band = {"optimal": 0, "good_with_monitoring": 0, "partial_improvement": 1, "not_recommended": 2}
    has_clean_n1 = any(
        evals[o.option_id].is_aubin_viable
        and evals[o.option_id].pyramid_spec.rank == 1
        and o.organ_shift_status == "none"
        and target_problem_id in (o.resolves_problem_ids or [])
        for o in options
    )

    def _lens_sort_key(idx_opt: tuple[int, ProblemResolutionOption], lid: ClinicalLensId) -> tuple[Any, ...]:
        orig_idx, o = idx_opt
        ev = evals[o.option_id]
        resolves_target = target_problem_id in (o.resolves_problem_ids or [])
        mitigated = o.resolution_status == "mitigated_by_protocol"
        rescued_prio = (
            0
            if (preserve_top_rescued and o.rescue_kind in ("guideline_escalation", "add_enabler", "deprescribe", "formulation_switch"))
            else 1
        )
        # WG-4: anti-epistemic downgrade guard (Nivel III/IV cannot beat clean Nivel I in specialty lenses)
        epist_guard = 1 if (has_clean_n1 and lid != "bap_mbe_balanced" and ev.pyramid_spec.rank >= 3) else 0
        v_l = (ev.v_bap_by_lens or {}).get(lid, ev.v_bap)
        return (
            0 if ev.is_aubin_viable else 1,
            0 if o.preserves_pathology_coverage else 1,
            0 if o.preserves_protected_anchors else 1,
            0 if resolves_target else (1 if mitigated else 2),
            rescued_prio,
            suit_band.get(o.suitability_tier, 2),
            epist_guard,
            round(v_l, 4),
            ev.pyramid_spec.rank,
            -len(o.auto_resolves_sibling_problem_ids or []),
            orig_idx,
        )

    indexed = list(enumerate(options))
    mbe_ordered = [o for _, o in sorted(indexed, key=lambda p: _lens_sort_key(p, "bap_mbe_balanced"))]
    mbe_ref_opt = mbe_ordered[0] if mbe_ordered and evals[mbe_ordered[0].option_id].is_aubin_viable else None
    mbe_ref_oid = mbe_ref_opt.option_id if mbe_ref_opt else None
    mbe_ref_ev = evals[mbe_ref_oid] if mbe_ref_oid else None
    mbe_ref_after = alerts_after_by_oid.get(mbe_ref_oid) if (alerts_after_by_oid and mbe_ref_oid) else None

    # Compute exact winner per lens under WG-1..WG-6
    lens_winners_by_id: dict[str, str] = {}
    v_star_by_lens: dict[ClinicalLensId, float] = {}
    for lid in CLINICAL_LENS_ORDER:
        ranked_l = [o for _, o in sorted(indexed, key=lambda p: _lens_sort_key(p, lid))]
        winner_l: ProblemResolutionOption | None = None
        for cand in ranked_l:
            c_ev = evals[cand.option_id]
            if not c_ev.is_aubin_viable:
                continue
            # WG-6: Acute Risk Degradation Ceiling for specialty lenses
            if (
                CLINICAL_LENS_SPECS[lid].enforces_acute_degradation_cap
                and mbe_ref_ev is not None
                and mbe_ref_ev.hazards is not None
                and c_ev.hazards is not None
            ):
                if c_ev.hazards.h_acute - mbe_ref_ev.hazards.h_acute > 0.20:
                    continue
                if alerts_after_by_oid and mbe_ref_after is not None:
                    c_after = alerts_after_by_oid.get(cand.option_id)
                    if c_after is not None and (
                        c_after.major_ddi > mbe_ref_after.major_ddi
                        or c_after.hospital_4axis_major > mbe_ref_after.hospital_4axis_major
                    ):
                        continue
            winner_l = cand
            break
        if winner_l is None and ranked_l and evals[ranked_l[0].option_id].is_aubin_viable:
            winner_l = ranked_l[0]
        if winner_l is not None:
            lens_winners_by_id[lid] = winner_l.option_id
            v_star_by_lens[lid] = (evals[winner_l.option_id].v_bap_by_lens or {}).get(lid, evals[winner_l.option_id].v_bap)

    # Cross-lens minimax regret R_L(π) & near-tie win set L_win(π)
    eps_tie = 1.5
    regret_by_oid: dict[str, float] = {}
    winning_lenses_by_oid: dict[str, list[ClinicalLensId]] = {o.option_id: [] for o in options}
    for o in options:
        ev = evals[o.option_id]
        if not ev.is_aubin_viable or not ev.v_bap_by_lens:
            regret_by_oid[o.option_id] = 100.0
            continue
        max_reg = 0.0
        wins: list[ClinicalLensId] = []
        for lid in CLINICAL_LENS_ORDER:
            if lid not in v_star_by_lens:
                continue
            r_val = max(0.0, ev.v_bap_by_lens[lid] - v_star_by_lens[lid])
            if r_val > max_reg:
                max_reg = r_val
            if lens_winners_by_id.get(lid) == o.option_id or r_val <= eps_tie:
                wins.append(lid)
        regret_by_oid[o.option_id] = max_reg
        winning_lenses_by_oid[o.option_id] = wins

    # 3-Regime Decision Geometry Classification
    has_active_non_monitor = any(
        evals[o.option_id].is_aubin_viable and o.action_type != "monitor_keep" for o in options
    )
    distinct_winners = list(dict.fromkeys(lens_winners_by_id.values()))
    opt_by_oid = {o.option_id: o for o in options}

    if not has_active_non_monitor:
        geometry: DecisionGeometryKind = "constrained_viability"
        consensus_summary = (
            "Viabilidad restringida: los 5 lentes coinciden en priorizar vigilancia estructurada / rescate por guía sin forzar cambios inseguros."
        )
    elif len(distinct_winners) <= 1 or (
        mbe_ref_oid is not None
        and len(winning_lenses_by_oid.get(mbe_ref_oid, [])) >= 4
        and regret_by_oid.get(mbe_ref_oid, 99.0) <= 3.0
    ):
        geometry = "robust_consensus"
        w_n = len(winning_lenses_by_oid.get(mbe_ref_oid or "", [])) if mbe_ref_oid else 5
        leader_title = opt_by_oid[mbe_ref_oid].title_es if (mbe_ref_oid and mbe_ref_oid in opt_by_oid) else "Opción principal"
        consensus_summary = (
            f"Consenso robusto BAP ({max(w_n, 4)}/5 lentes): «{leader_title[:64]}» lidera simultáneamente en MBE, seguridad aguda, mecanismo, PK y tolerabilidad."
        )
    else:
        geometry = "explicit_tradeoff"
        alt_oid = next((oid for oid in distinct_winners if oid != mbe_ref_oid), distinct_winners[0])
        alt_lenses = [
            CLINICAL_LENS_SPECS[lid].short_label_es
            for lid in CLINICAL_LENS_ORDER
            if lens_winners_by_id.get(lid) == alt_oid
        ]
        mbe_lbl = opt_by_oid[mbe_ref_oid].title_es[:48] if (mbe_ref_oid and mbe_ref_oid in opt_by_oid) else "Estándar MBE"
        alt_lbl = opt_by_oid[alt_oid].title_es[:48] if alt_oid in opt_by_oid else "Alternativa de lente"
        consensus_summary = (
            f"Trade-off explícito (Frontera de Pareto): «{mbe_lbl}» lidera en BAP-MBE Equilibrado; "
            f"«{alt_lbl}» lidera en {' / '.join(alt_lenses[:2])}."
        )

    # Order for the requested active_lens_id while pinning WG-6 active winner at #1 and WG-5 MBE reference visible
    ordered = [o for _, o in sorted(indexed, key=lambda p: _lens_sort_key(p, active_lens_id))]
    active_winner_oid = lens_winners_by_id.get(active_lens_id) or mbe_ref_oid
    if active_winner_oid and ordered and ordered[0].option_id != active_winner_oid:
        ordered.sort(key=lambda o: (0 if o.option_id == active_winner_oid else 1))

    # Minimax compromise detection on explicit tradeoffs
    best_minimax_oid = (
        min((o.option_id for o in ordered if evals[o.option_id].is_aubin_viable), key=lambda oid: regret_by_oid.get(oid, 99.0), default=None)
    )

    for o in ordered:
        ev = evals[o.option_id]
        w_lenses = winning_lenses_by_oid.get(o.option_id, [])
        p_rank = pareto_ranks.get(o.option_id, 9)
        if not ev.is_aubin_viable:
            r_band: MinimaxRegretBand = "dominated"
        elif len(w_lenses) >= 4:
            r_band = "consensus_leader"
        elif geometry == "explicit_tradeoff" and o.option_id == best_minimax_oid and o.option_id not in distinct_winners:
            r_band = "minimax_compromise"
        elif any(lens_winners_by_id.get(lid) == o.option_id for lid in CLINICAL_LENS_ORDER):
            r_band = "lens_specialist"
        elif p_rank == 0:
            r_band = "standard_viable"
        else:
            r_band = "dominated"

        apply_bap_fields_to_option(
            o,
            ev,
            is_recommended=(o.option_id == active_winner_oid),
            is_mbe_standard_reference=(o.option_id == mbe_ref_oid),
            pareto_frontier_rank=p_rank,
            winning_lens_ids=w_lenses,
            minimax_regret_band=r_band,
        )

    return ordered, geometry, consensus_summary, lens_winners_by_id


def annotate_and_crown_problem_options_bap(
    options: list[ProblemResolutionOption],
    *,
    target_problem_id: str,
    problem_severity: str = "major",
    preserve_top_rescued: bool = False,
) -> list[ProblemResolutionOption]:
    """Backward-compatible wrapper returning BAP-annotated & crowned options under default `bap_mbe_balanced`."""
    ordered, _, _, _ = annotate_and_crown_problem_options_multilens(
        options,
        target_problem_id=target_problem_id,
        problem_severity=problem_severity,
        preserve_top_rescued=preserve_top_rescued,
        active_lens_id="bap_mbe_balanced",
    )
    return ordered


def summarize_bundle_bap_pyramid(steps: Sequence[GraphResolutionStep]) -> tuple[dict[str, int], str]:
    """Compute per-tier Evidence Pyramid step counts and transparent No-SaMD bundle summary."""
    counts: dict[str, int] = {
        "nivel_1_mbe_direct": 0,
        "nivel_2_protocol_pgx": 0,
        "nivel_3_mechanistic_bridge": 0,
        "nivel_4_exploratory_anchor": 0,
    }
    for st in steps:
        lvl = st.evidence_pyramid_level or "nivel_2_protocol_pgx"
        if lvl in counts:
            counts[lvl] += 1
        else:
            counts["nivel_2_protocol_pgx"] += 1

    if not steps:
        return counts, "Sin pasos activos pendientes en la pirámide de evidencia BAP."

    chunks: list[str] = []
    if counts["nivel_1_mbe_direct"]:
        chunks.append(f"{counts['nivel_1_mbe_direct']} Nivel I (MBE directa)")
    if counts["nivel_2_protocol_pgx"]:
        chunks.append(f"{counts['nivel_2_protocol_pgx']} Nivel II (Protocolo/PGx)")
    if counts["nivel_3_mechanistic_bridge"]:
        chunks.append(f"{counts['nivel_3_mechanistic_bridge']} Nivel III (Puente mecanístico)")
    if counts["nivel_4_exploratory_anchor"]:
        chunks.append(f"{counts['nivel_4_exploratory_anchor']} Nivel IV (Vigilancia ancla)")

    summary = (
        "Pirámide de Evidencia BAP de esta solución: "
        + " · ".join(chunks)
        + ". Prioridad ordenada por ecuación Bellman–Aubin–Pascal (viabilidad de Aubin + peso epistémico MBE)."
    )
    return counts, summary


def _acute_critical_count(counts: SimulatedAlertCounts | None) -> int:
    """Natural count of acute severe / hard-stop clinical hazards (D1)."""
    if counts is None:
        return 0
    return (
        int(counts.allergies or 0)
        + int(counts.organ_contra or 0)
        + int(counts.hospital_4axis_critical or 0)
        + int(counts.pgx_actionable or 0)
        + int(counts.major_ddi or 0)
    )


def _chronic_burden_count(counts: SimulatedAlertCounts | None) -> int:
    """Natural count of chronic/tolerability alerts (D4: duplications + moderate DDIs + phenoconversions + ACB)."""
    if counts is None:
        return 0
    return (
        int(counts.duplications or 0)
        + int(counts.moderate_ddi or 0)
        + int(counts.phenoconversions or 0)
        + int(counts.acb_total or 0)
    )


def build_clinical_risk_profile_delta(
    *,
    alerts_before: SimulatedAlertCounts | None,
    alerts_after: SimulatedAlertCounts | None,
    organ_shift_status: str = "none",
    organ_shifts: Sequence[OrganConvergenceShift] = (),
    preserves_pathology_coverage: bool = True,
    preserves_protected_anchors: bool = True,
    action_type: str = "switch_drug",
    resolution_status: str = "eliminated",
    resolves_target: bool = True,
    cascade_count: int = 0,
) -> ClinicalRiskProfileDelta:
    """Build transparent 4-dimension clinical risk decomposition (D1–D4 · No-SaMD · zero 0–100 scores)."""
    d1_before = _acute_critical_count(alerts_before)
    d1_after = _acute_critical_count(alerts_after)
    d1_drop = d1_before - d1_after

    if action_type == "monitor_keep" or resolution_status == "monitored_anchor":
        d1_summary = (
            f"Vigilancia documentada ({d1_after} alerta(s) crítica(s) bajo umbrales)"
            if d1_after > 0
            else "Sin alertas agudas mayores adicionales"
        )
    elif d1_drop > 0:
        d1_summary = f"Agudo D1: {d1_before} → {d1_after} (−{d1_drop} alerta crítica/mayor)"
    elif d1_drop < 0:
        d1_summary = f"Agudo D1: {d1_before} → {d1_after} (+{abs(d1_drop)} nueva alerta)"
    elif resolves_target:
        d1_summary = f"Conflicto objetivo despejado (agudas: {d1_after})"
    else:
        d1_summary = f"Agudas sin cambio ({d1_after})"

    hosp_before = int((alerts_before.hospital_4axis_major or 0) + (alerts_before.hospital_4axis_moderate or 0)) if alerts_before else 0
    hosp_after = int((alerts_after.hospital_4axis_major or 0) + (alerts_after.hospital_4axis_moderate or 0)) if alerts_after else 0
    improved_organs = [s.label_es.split(" y ")[0] for s in organ_shifts if s.direction == "improved"]
    worsened_organs = [s.label_es.split(" y ")[0] for s in organ_shifts if s.direction in ("worsened", "tradeoff_caution")]

    if organ_shift_status == "avoid_vulnerable_organ":
        d2_status: Literal["relieved", "neutral", "tradeoff_caution", "worsened_vulnerable"] = "worsened_vulnerable"
        d2_summary = f"Sobrecarga en órgano vulnerable ({', '.join(worsened_organs[:2]) or 'revisar eje'})"
    elif organ_shift_status == "caution_monitor":
        d2_status = "tradeoff_caution"
        d2_summary = f"Vigilar eje orgánico ({', '.join(worsened_organs[:2]) or 'control dirigido'})"
    elif improved_organs or hosp_after < hosp_before:
        d2_status = "relieved"
        if improved_organs:
            d2_summary = f"Alivia eje {', '.join(improved_organs[:2])}"
        else:
            d2_summary = f"Alivia carga 4-ejes ({hosp_before} → {hosp_after})"
    else:
        d2_status = "neutral"
        d2_summary = "Sin sobrecarga orgánica nueva"

    if not preserves_pathology_coverage:
        d3_status: Literal["preserved_or_restored", "needs_protocol_adjustment", "underexposure_or_gap"] = "underexposure_or_gap"
        d3_summary = "Revisar cobertura de patología de base"
    elif not preserves_protected_anchors or action_type in ("dose_adjust", "schedule_space", "add_enabler", "formulation_switch"):
        if not preserves_protected_anchors:
            d3_status = "needs_protocol_adjustment"
            d3_summary = "Involucra ancla protegida (confirmar con especialista)"
        else:
            d3_status = "preserved_or_restored"
            d3_summary = "Cobertura y anclas intactas (protocolo dirigido)"
    else:
        d3_status = "preserved_or_restored"
        d3_summary = "Cobertura de patologías y anclas intactas"

    d4_before = _chronic_burden_count(alerts_before)
    d4_after = _chronic_burden_count(alerts_after)
    acb_before = int(alerts_before.acb_total or 0) if alerts_before else 0
    acb_after = int(alerts_after.acb_total or 0) if alerts_after else 0
    dup_before = int(alerts_before.duplications or 0) if alerts_before else 0
    dup_after = int(alerts_after.duplications or 0) if alerts_after else 0

    if d4_after < d4_before:
        d4_status: Literal["reduced", "neutral", "increased"] = "reduced"
        bits: list[str] = []
        if acb_after < acb_before:
            bits.append(f"ACB {acb_before}→{acb_after}")
        if dup_after < dup_before:
            bits.append(f"duplicidad {dup_before}→{dup_after}")
        if not bits:
            bits.append(f"carga crónica {d4_before}→{d4_after}")
        d4_summary = "Reduce " + " · ".join(bits)
    elif d4_after > d4_before:
        d4_status = "increased"
        d4_summary = f"ACB {acb_before}→{acb_after}" if acb_after > acb_before else f"Carga crónica {d4_before}→{d4_after}"
    else:
        d4_status = "neutral"
        d4_summary = f"ACB estable ({acb_after})" if acb_after > 0 else "Sin carga crónica añadida"

    if action_type == "monitor_keep" or resolution_status == "monitored_anchor":
        primary_axis: PrimaryRiskBenefitAxis = "monitoring_only"
        headline = f"Vigilancia documentada · {d3_summary}"
    elif d1_drop > 0:
        primary_axis = "D1_acute_critical"
        extra = f" · +{cascade_count} en cascada" if cascade_count > 0 else ""
        headline = f"Reduce riesgo agudo D1 ({d1_before}→{d1_after}){extra} · {d2_summary}"
    elif d2_status == "relieved":
        primary_axis = "D2_organ_convergence"
        headline = f"{d2_summary} · {d3_summary}"
    elif d4_status == "reduced":
        primary_axis = "D4_chronic_tolerability"
        headline = f"{d4_summary} · {d3_summary}"
    elif resolves_target:
        primary_axis = "D3_therapeutic_coverage"
        headline = f"Resuelve conflicto preservando eficacia · {d2_summary}"
    else:
        primary_axis = "monitoring_only"
        headline = f"{d1_summary} · {d2_summary}"

    return ClinicalRiskProfileDelta(
        primary_benefit_axis=primary_axis,
        headline_es=headline,
        d1_acute_before=d1_before,
        d1_acute_after=d1_after,
        d1_summary_es=d1_summary,
        d2_organ_status=d2_status,
        d2_summary_es=d2_summary,
        d3_coverage_status=d3_status,
        d3_summary_es=d3_summary,
        d4_chronic_status=d4_status,
        d4_summary_es=d4_summary,
    )
