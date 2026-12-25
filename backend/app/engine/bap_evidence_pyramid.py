"""Bellman–Aubin–Pascal (BAP-Rx) Evidence-Weighted Ranking & 4-Level Evidence Pyramid (v2.48.0 · No-SaMD).

Implements the exact single-horizon projection (Teorema 3) of the Bellman–Aubin–Pascal Master Equation
from `Pascal_Caos` onto `Concomitant Pascal` (PASCAL-Rx ⊂ PASCAL Caos):

    V_BAP(π) = P_λ [ C_100(H_min(π)), C_100(H_max(π)) ] ∈ [0, 100]

where:
  1. Aubin Lexicographic Viability Barrier χ_{Π_viab} (Single Admissibility Gate G1–G5 + pathology
     coverage + protected anchor preservation): safety violations can NEVER be compensated numerically.
  2. Superadditive bounded CHM-CIF loss: C_100(H) = 100 * (1 - exp(-max(0, H))) ∈ [0, 100).
  3. Evidence Pyramid Epistemic Weight Variable (w_ev, Δ_ev) mapping every option transparently to
     one of 4 Evidence Pyramid Levels parallel to Evidence-Based Medicine (MBE):
       - Nivel I  (nivel_1_mbe_direct,         w_ev=1.00, Δ_ev=0.05): Direct MBE guideline (E1) + clean simulation
       - Nivel II (nivel_2_protocol_pgx,       w_ev=0.88, Δ_ev=0.14): MBE protocol / PGx / formulation / enabler / deprescribing
       - Nivel III (nivel_3_mechanistic_bridge, w_ev=0.72, Δ_ev=0.28): Validated functional family / cross-family bridge (E2)
       - Nivel IV (nivel_4_exploratory_anchor, w_ev=0.45, Δ_ev=0.52): Irreducible anchor monitoring (Peldaño 5 / MUS) / E3
  4. Credal Pascalian Operator P_λ with asymmetric aversion to epistemic uncertainty:
       λ = 0.50 + 0.45 * min(1, K*/100) * (Δ / (Δ + 15.0)) ∈ [0.50, 0.95]
       V_BAP = L_min + λ * (L_max - L_min)

No-SaMD / FDA Criterion-4 Compliance:
  V_BAP is strictly an internal mathematical ordering & minimax-regret selector. Only transparent,
  ordinal, auditable categorical descriptors (Pyramid Level I–IV, epistemic weight tier, viability band,
  and human-readable clinical rationale) are surfaced to the user — NEVER opaque 0–100 clinical scores.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Literal, Sequence

from app.schemas import (
    ClinicalRiskProfileDelta,
    EvidencePyramidLevel,
    GraphResolutionStep,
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


def chm_cif_100(hazard: float) -> float:
    """Superadditive bounded CHM-CIF transform C_100(H) = 100 * (1 - exp(-max(0, H))) in [0, 100)."""
    h_clamped = max(0.0, float(hazard))
    if h_clamped >= 40.0:
        return 100.0
    return 100.0 * (1.0 - math.exp(-h_clamped))


def credal_pascalian_operator(l_min: float, l_max: float, k_star: float = 75.0) -> tuple[float, float]:
    """Exact Credal Pascalian Operator P_λ from Bellman–Aubin–Pascal Master Equation.

    Returns `(v_bap, lambda_credal)` satisfying:
      - `0.50 <= lambda_credal <= 0.95`
      - `0.0 <= l_min <= v_bap <= l_max <= 100.0`
      - Strictly increasing in both `l_min` and `l_max` (contraction & monotonicity).
    """
    lo = max(0.0, min(100.0, float(l_min)))
    hi = max(lo, min(100.0, float(l_max)))
    delta = hi - lo
    k_norm = max(0.0, min(1.0, float(k_star) / 100.0))
    lam = 0.50 + 0.45 * k_norm * (delta / (delta + 15.0))
    v_bap = lo + lam * delta
    return (v_bap, lam)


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
    """Classify an optimizer option into the transparent 4-Level Evidence Pyramid of the Graph."""
    ep = (epistemic_layer or "E1_DIRECT").upper()
    conf = (confidence_level or "").lower()

    # Nivel IV · Base: passive anchor monitoring, exploratory E3, MUS irreducible, or non-viable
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

    # Nivel III · Mechanistic / validated functional family bridge (E2) or partial-improvement swap
    if (
        ep == "E2_MECHANISTIC"
        or conf == "level_2_family_local"
        or suitability_tier == "partial_improvement"
    ):
        return PYRAMID_SPECS["nivel_3_mechanistic_bridge"]

    # Nivel I · Cúspide MBE directa: direct E1 guideline swap or Peldaño-1 spacing preserving anchors & organs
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

    # Nivel II · Protocolo MBE / PGx / Formulación / Habilitador / Deprescripción / Ajuste con monitoreo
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
    if v_bap < 28.0 and spec.rank <= 2:
        return "Viabilidad BAP óptima"
    if v_bap < 50.0:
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
) -> BapOptionEvaluation:
    """Compute exact BAP-Rx evaluation for a per-drug SimulatedReplacementOption."""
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
    h_residual = 0.55 * min(2.5, after_score / base_score)
    if opt.risk_reduction_pct <= 0 and opt.action_type != "monitor_keep":
        h_residual += 0.28
    elif opt.risk_reduction_pct > 0:
        h_residual = max(0.0, h_residual - 0.14 * (min(100, opt.risk_reduction_pct) / 100.0))

    h_organ = {"none": 0.0, "caution_monitor": 0.18, "avoid_vulnerable_organ": 1.45}.get(
        opt.organ_shift_status, 0.0
    )
    h_suit = {
        "optimal": 0.0,
        "good_with_monitoring": 0.14,
        "partial_improvement": 0.48,
        "not_recommended": 2.20,
    }.get(opt.suitability_tier, 0.25)
    h_action = 0.0 if opt.action_type in ("switch_drug", "formulation_switch") else (
        0.05 if opt.action_type in ("add_enabler", "deprescribe", "schedule_space", "dose_adjust") else 0.22
    )
    h_access = _access_hazard(None, opt.local_formulary_note_es) + max(0, min(3, formulary_maturity_rank)) * 0.02
    if is_first_line_clean:
        h_access = max(0.0, h_access - 0.02)

    h_min = max(0.0, h_residual + h_organ + h_suit + h_action + h_access)
    h_max = h_min + spec.credal_uncertainty * 0.85 + (1.0 - spec.epistemic_weight) * 0.90

    l_min = chm_cif_100(h_min)
    l_max = chm_cif_100(h_max)
    k_star = _severity_to_k_star(None, major_alerts_before=opt.alerts_before.major_ddi + opt.alerts_before.organ_contra)
    v_bap, lam = credal_pascalian_operator(l_min, l_max, k_star=k_star)

    band = _viability_band_label(
        v_bap=v_bap,
        spec=spec,
        is_aubin_viable=is_viable,
        action_type=opt.action_type,
    )
    rationale = _build_bap_rationale(
        spec=spec,
        is_aubin_viable=is_viable,
        cascade_count=0,
        organ_shift_status=opt.organ_shift_status,
        preserves_anchors=True,
        preserves_coverage=True,
        action_type=opt.action_type,
    )
    return BapOptionEvaluation(
        pyramid_spec=spec,
        l_min=l_min,
        l_max=l_max,
        lambda_credal=lam,
        v_bap=v_bap,
        is_aubin_viable=is_viable,
        viability_band_es=band,
        rationale_es=rationale,
    )


def evaluate_problem_option_bap(
    opt: ProblemResolutionOption,
    *,
    target_problem_id: str,
    problem_severity: str = "major",
) -> BapOptionEvaluation:
    """Compute exact BAP-Rx evaluation for a ConflictProblemItem's ProblemResolutionOption."""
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

    h_residual = 0.0 if resolves_target else (0.20 if mitigated else 0.58)
    h_residual += 0.24 * min(4, len(opt.persisting_or_new_conflict_titles_es or []))
    cascade_n = len(opt.auto_resolves_sibling_problem_ids or [])
    if cascade_n > 0:
        h_residual = max(0.0, h_residual - 0.06 * min(4, cascade_n))

    h_organ = {"none": 0.0, "caution_monitor": 0.18, "avoid_vulnerable_organ": 1.45}.get(
        opt.organ_shift_status, 0.0
    )
    h_coverage = 0.0
    if not opt.preserves_pathology_coverage:
        h_coverage += 1.65
    if not opt.preserves_protected_anchors:
        h_coverage += 0.85

    h_suit = {
        "optimal": 0.0,
        "good_with_monitoring": 0.14,
        "partial_improvement": 0.48,
        "not_recommended": 2.20,
    }.get(opt.suitability_tier, 0.25)
    h_access = _access_hazard(opt.local_availability_level, opt.local_access_badge_es)

    h_min = max(0.0, h_residual + h_organ + h_coverage + h_suit + h_access)
    h_max = h_min + spec.credal_uncertainty * 0.85 + (1.0 - spec.epistemic_weight) * 0.90

    l_min = chm_cif_100(h_min)
    l_max = chm_cif_100(h_max)
    k_star = _severity_to_k_star(problem_severity)
    v_bap, lam = credal_pascalian_operator(l_min, l_max, k_star=k_star)

    band = _viability_band_label(
        v_bap=v_bap,
        spec=spec,
        is_aubin_viable=is_viable,
        action_type=opt.action_type,
    )
    rationale = _build_bap_rationale(
        spec=spec,
        is_aubin_viable=is_viable,
        cascade_count=cascade_n,
        organ_shift_status=opt.organ_shift_status,
        preserves_anchors=opt.preserves_protected_anchors,
        preserves_coverage=opt.preserves_pathology_coverage,
        action_type=opt.action_type,
    )
    return BapOptionEvaluation(
        pyramid_spec=spec,
        l_min=l_min,
        l_max=l_max,
        lambda_credal=lam,
        v_bap=v_bap,
        is_aubin_viable=is_viable,
        viability_band_es=band,
        rationale_es=rationale,
    )


def apply_bap_fields_to_option(opt: Any, ev: BapOptionEvaluation, *, is_recommended: bool = False) -> None:
    """Attach categorical No-SaMD BAP & Evidence Pyramid metadata onto a Pydantic option model."""
    opt.evidence_pyramid_level = ev.pyramid_spec.level
    opt.evidence_pyramid_rank = ev.pyramid_spec.rank
    opt.evidence_pyramid_label_es = ev.pyramid_spec.label_es
    opt.bap_evidence_weight_label_es = ev.pyramid_spec.weight_label_es
    opt.bap_viability_band_es = ev.viability_band_es
    opt.is_bap_recommended = bool(is_recommended and ev.is_aubin_viable)
    opt.bap_rationale_es = ev.rationale_es


def annotate_and_crown_sim_options_bap(
    options: list[SimulatedReplacementOption],
    *,
    formulary_maturity_fn: Any = None,
    first_line_clean_inns: set[str] | frozenset[str] = frozenset(),
) -> list[SimulatedReplacementOption]:
    """Annotate every SimulatedReplacementOption with BAP Pyramid fields, sort preserving safety + BAP, and crown #1."""
    if not options:
        return options

    evals: dict[str, BapOptionEvaluation] = {}
    tier_order = {"optimal": 0, "good_with_monitoring": 1, "partial_improvement": 2, "not_recommended": 3}
    for o in options:
        mat_rank = int(formulary_maturity_fn(o.replacement_drug_inn_en)) if formulary_maturity_fn else 1
        ev = evaluate_sim_option_bap(
            o,
            formulary_maturity_rank=mat_rank,
            is_first_line_clean=bool(o.replacement_drug_inn_en and o.replacement_drug_inn_en in first_line_clean_inns),
        )
        evals[o.option_id] = ev

    def _sort_key(o: SimulatedReplacementOption) -> tuple[Any, ...]:
        ev = evals[o.option_id]
        return (
            0 if ev.is_aubin_viable else 1,
            tier_order.get(o.suitability_tier, 9),
            0 if o.risk_reduction_pct > 0 else 1,
            round(ev.v_bap, 4),
            ev.pyramid_spec.rank,
            o.alerts_after.total_risk_score,
            -o.risk_reduction_pct,
            0 if o.action_type in ("switch_drug", "formulation_switch") else 1,
        )

    ordered = sorted(options, key=_sort_key)
    crowned = False
    for o in ordered:
        ev = evals[o.option_id]
        can_crown = (not crowned) and ev.is_aubin_viable
        apply_bap_fields_to_option(o, ev, is_recommended=can_crown)
        if can_crown:
            crowned = True
    return ordered


def annotate_and_crown_problem_options_bap(
    options: list[ProblemResolutionOption],
    *,
    target_problem_id: str,
    problem_severity: str = "major",
    preserve_top_rescued: bool = False,
) -> list[ProblemResolutionOption]:
    """Annotate every ProblemResolutionOption with BAP Pyramid fields, rank via Aubin+BAP, and crown #1."""
    if not options:
        return options

    evals: dict[str, BapOptionEvaluation] = {
        o.option_id: evaluate_problem_option_bap(
            o,
            target_problem_id=target_problem_id,
            problem_severity=problem_severity,
        )
        for o in options
    }

    tier_order = {"optimal": 0, "good_with_monitoring": 1, "partial_improvement": 2, "not_recommended": 3}

    def _sort_key(idx_opt: tuple[int, ProblemResolutionOption]) -> tuple[Any, ...]:
        orig_idx, o = idx_opt
        ev = evals[o.option_id]
        resolves_target = target_problem_id in (o.resolves_problem_ids or [])
        mitigated = o.resolution_status == "mitigated_by_protocol"
        # Preserve dead-end guideline rescues ahead of generic pauses/monitors while still applying BAP inside tiers
        rescued_prio = 0 if (preserve_top_rescued and o.rescue_kind in ("guideline_escalation", "add_enabler", "deprescribe", "formulation_switch")) else 1
        return (
            0 if ev.is_aubin_viable else 1,
            0 if o.preserves_pathology_coverage else 1,
            0 if o.preserves_protected_anchors else 1,
            0 if resolves_target else (1 if mitigated else 2),
            rescued_prio,
            tier_order.get(o.suitability_tier, 9),
            round(ev.v_bap, 4),
            ev.pyramid_spec.rank,
            -len(o.auto_resolves_sibling_problem_ids or []),
            orig_idx,
        )

    ordered = [o for _, o in sorted(enumerate(options), key=_sort_key)]
    crowned = False
    for o in ordered:
        ev = evals[o.option_id]
        can_crown = (not crowned) and ev.is_aubin_viable
        apply_bap_fields_to_option(o, ev, is_recommended=can_crown)
        if can_crown:
            crowned = True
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

    # D2: Organ convergence & 4-axis hospital load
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

    # D3: Therapeutic coverage / underexposure / anchor preservation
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

    # D4: Chronic / geriatric / tolerability burden (ACB, duplications, moderate DDI, phenoconversion)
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

    # Primary clinical benefit axis & 1-line headline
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
