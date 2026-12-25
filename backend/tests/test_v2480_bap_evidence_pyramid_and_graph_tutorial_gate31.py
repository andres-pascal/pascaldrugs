"""CI Gate 31 — Bellman–Aubin–Pascal (BAP-Rx) Evidence Pyramid, 10-Run Free Quota & Graph Tutorial (v2.48.0).

Verifies:
1. Exact mathematical invariants of the BAP-Rx projection from `Pascal_Caos`:
   - Superadditive bounded CHM-CIF transform C_100(H) in [0, 100)
   - Credal Pascalian operator P_λ: 0.50 <= λ <= 0.95 and 0 <= L_min <= V_bap <= L_max <= 100
   - Strict Evidence Pyramid ordering at equal hazard: Nivel I < Nivel II < Nivel III < Nivel IV
   - Aubin Viability Barrier: non-viable options never steal `is_bap_recommended`
2. Strict No-SaMD compliance (zero numeric 0-100 clinical scores exposed in BAP UI strings)
3. OpenAPI <-> TypeScript contract parity for `EvidencePyramidLevel`
4. Live end-to-end `run_regimen_optimization` crowning `is_bap_recommended`, populating 4-tier Pyramid
   levels across problem options + drug groups + bundle step counts
5. Frontend PLG quota = 10/month, Hospitalario bypass lock, and interactive Graph Tutorial wiring
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import get_args

from app.engine.bap_evidence_pyramid import (
    PYRAMID_SPECS,
    annotate_and_crown_problem_options_bap,
    chm_cif_100,
    classify_evidence_pyramid_level,
    credal_pascalian_operator,
    evaluate_problem_option_bap,
)
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import (
    EvidencePyramidLevel,
    PatientProfileInput,
    ProblemResolutionOption,
    RegimenOptimizeRequest,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
TS_TYPES_PATH = REPO_ROOT / "frontend" / "src" / "lib" / "types.ts"
PRO_LICENSE_TS = REPO_ROOT / "frontend" / "src" / "lib" / "proLicense.ts"
ACTION_PLAN_TSX = REPO_ROOT / "frontend" / "src" / "components" / "ActionPlanBuilder.tsx"
MODAL_TSX = REPO_ROOT / "frontend" / "src" / "components" / "RegimenOptimizerModal.tsx"
GUIDE_TSX = REPO_ROOT / "frontend" / "src" / "components" / "GraphEvidencePyramidGuide.tsx"


def _make_prob_opt(
    oid: str,
    *,
    action_type: str = "switch_drug",
    epistemic_layer: str = "E1_DIRECT",
    suitability_tier: str = "optimal",
    resolution_rung: int = 1,
    resolution_status: str = "eliminated",
    organ_shift_status: str = "none",
    preserves_pathology_coverage: bool = True,
    preserves_protected_anchors: bool = True,
    resolves_ids: list[str] | None = None,
    siblings: list[str] | None = None,
) -> ProblemResolutionOption:
    return ProblemResolutionOption(
        option_id=oid,
        action_type=action_type,  # type: ignore[arg-type]
        resolution_rung=resolution_rung,
        resolution_status=resolution_status,  # type: ignore[arg-type]
        source_drug_inn_en="atorvastatin",
        source_drug_es="Atorvastatina",
        replacement_drug_inn_en="rosuvastatin" if action_type == "switch_drug" else None,
        replacement_drug_es="Rosuvastatina" if action_type == "switch_drug" else None,
        title_es=f"Opción {oid}",
        suitability_tier=suitability_tier,  # type: ignore[arg-type]
        suitability_badge_es="Simulada",
        preserves_protected_anchors=preserves_protected_anchors,
        resolves_problem_ids=resolves_ids if resolves_ids is not None else ["p1"],
        auto_resolves_sibling_problem_ids=siblings or [],
        organ_shift_status=organ_shift_status,  # type: ignore[arg-type]
        mechanism_basis_es="Vía metabólica alterna sin inhibición CYP3A4.",
        mbe_guideline_basis_es="ESC / AHA Dislipidemias.",
        epistemic_layer=epistemic_layer,  # type: ignore[arg-type]
        preserves_pathology_coverage=preserves_pathology_coverage,
    )


def test_gate31a_bap_math_invariants_and_strict_pyramid_ordering():
    """Verify CHM-CIF bounds, Credal P_λ contraction, Aubin viability barrier, and Nivel I < II < III < IV."""
    # 1. CHM-CIF superadditive boundedness & monotonicity
    assert chm_cif_100(0.0) == 0.0
    assert 0.0 < chm_cif_100(0.5) < chm_cif_100(1.5) < chm_cif_100(5.0) < 100.0
    assert chm_cif_100(50.0) == 100.0

    # 2. Credal Pascalian Operator P_λ bounds
    for lo, hi, k in [(0.0, 10.0, 50.0), (15.0, 45.0, 78.0), (40.0, 95.0, 95.0), (20.0, 20.0, 80.0)]:
        v_bap, lam = credal_pascalian_operator(lo, hi, k_star=k)
        assert 0.50 <= lam <= 0.95
        assert lo <= v_bap <= hi <= 100.0

    # 3. Strict epistemic ordering at equal safety/resolution across all 4 Pyramid Levels
    opt_n1 = _make_prob_opt("opt_n1", action_type="switch_drug", epistemic_layer="E1_DIRECT", suitability_tier="optimal", resolution_rung=1)
    opt_n2 = _make_prob_opt("opt_n2", action_type="formulation_switch", epistemic_layer="E1_DIRECT", suitability_tier="optimal", resolution_rung=2)
    opt_n3 = _make_prob_opt("opt_n3", action_type="switch_drug", epistemic_layer="E2_MECHANISTIC", suitability_tier="optimal", resolution_rung=2)
    opt_n4 = _make_prob_opt("opt_n4", action_type="monitor_keep", epistemic_layer="E3_EXPLORATORY", suitability_tier="good_with_monitoring", resolution_rung=5, resolution_status="monitored_anchor")

    ev1 = evaluate_problem_option_bap(opt_n1, target_problem_id="p1", problem_severity="major")
    ev2 = evaluate_problem_option_bap(opt_n2, target_problem_id="p1", problem_severity="major")
    ev3 = evaluate_problem_option_bap(opt_n3, target_problem_id="p1", problem_severity="major")
    ev4 = evaluate_problem_option_bap(opt_n4, target_problem_id="p1", problem_severity="major")

    assert ev1.pyramid_spec.rank == 1
    assert ev2.pyramid_spec.rank == 2
    assert ev3.pyramid_spec.rank == 3
    assert ev4.pyramid_spec.rank == 4
    assert ev1.v_bap < ev2.v_bap < ev3.v_bap < ev4.v_bap

    # 4. Aubin Viability Barrier: non-viable option NEVER steals BAP crown from viable option
    opt_bad = _make_prob_opt(
        "opt_bad",
        action_type="switch_drug",
        epistemic_layer="E1_DIRECT",
        suitability_tier="optimal",
        organ_shift_status="avoid_vulnerable_organ",
        preserves_pathology_coverage=False,
    )
    ranked = annotate_and_crown_problem_options_bap(
        [opt_bad, opt_n3, opt_n2, opt_n1],
        target_problem_id="p1",
        problem_severity="major",
    )
    assert ranked[0].option_id == "opt_n1"
    assert ranked[0].is_bap_recommended is True
    assert sum(1 for o in ranked if o.is_bap_recommended) == 1
    assert ranked[-1].option_id == "opt_bad"
    assert ranked[-1].is_bap_recommended is False

    # 5. No-SaMD compliance: zero raw 0-100 scores exposed in clinical labels
    score_re = re.compile(r"\b\d{1,3}\s*/\s*100\b|v_bap|score\s*[:=]", re.IGNORECASE)
    for spec in PYRAMID_SPECS.values():
        for txt in (spec.label_es, spec.short_badge_es, spec.weight_label_es, spec.ebm_parallel_es):
            assert not score_re.search(txt), f"No-SaMD numeric score leak in Pyramid spec: {txt}"
    for o in ranked:
        for txt in (o.evidence_pyramid_label_es, o.bap_evidence_weight_label_es, o.bap_viability_band_es, o.bap_rationale_es):
            assert not score_re.search(txt), f"No-SaMD numeric score leak in option BAP text: {txt}"


def test_gate31b_live_optimizer_crowns_bap_and_populates_pyramid_bundle():
    """Live polypharmacy optimization MUST crown BAP winners and summarize Evidence Pyramid counts."""
    req = RegimenOptimizeRequest(
        medications=[
            "Atorvastatina",
            "Claritromicina",
            "Clopidogrel",
            "Omeprazol",
            "Amlodipino",
            "Metformina",
        ],
        profile=PatientProfileInput(
            country_iso2="CO",
            age_band="65-79",
            renal_status="normal",
            care_setting="outpatient",
        ),
        lang="es",
    )
    res = run_regimen_optimization(req)
    valid_levels = set(get_args(EvidencePyramidLevel))

    assert len(res.conflict_problems) >= 2
    for prob in res.conflict_problems:
        assert len(prob.options) >= 1
        bap_winners = [o for o in prob.options if o.is_bap_recommended]
        assert len(bap_winners) <= 1
        if any(o.suitability_tier != "not_recommended" and o.preserves_pathology_coverage and o.organ_shift_status != "avoid_vulnerable_organ" for o in prob.options):
            assert len(bap_winners) == 1
            assert prob.options[0].is_bap_recommended is True
        for o in prob.options:
            assert o.evidence_pyramid_level in valid_levels
            assert o.evidence_pyramid_rank in (1, 2, 3, 4)
            assert o.evidence_pyramid_label_es
            assert o.bap_rationale_es

    for grp in res.drug_groups:
        if grp.options:
            for o in grp.options:
                assert o.evidence_pyramid_level in valid_levels
                assert o.evidence_pyramid_rank in (1, 2, 3, 4)

    bundle = res.default_full_bundle
    assert bundle is not None
    assert sum(bundle.evidence_pyramid_counts.values()) == len(bundle.steps)
    assert "Pirámide de Evidencia BAP" in bundle.bap_pyramid_summary_es or len(bundle.steps) == 0


def test_gate31c_openapi_ts_parity_quota10_hospital_bypass_and_tutorial_wiring():
    """Verify EvidencePyramidLevel TS parity, 10-run free quota, Hospital bypass, and Graph Tutorial UI."""
    ts_types = TS_TYPES_PATH.read_text(encoding="utf-8")
    m = re.search(r"export\s+type\s+EvidencePyramidLevel\s*=\s*([^;]+);", ts_types, re.DOTALL)
    assert m is not None
    ts_vals = set(re.findall(r'"([^"]+)"', m.group(1)))
    py_vals = set(get_args(EvidencePyramidLevel))
    assert ts_vals == py_vals

    pro_ts = PRO_LICENSE_TS.read_text(encoding="utf-8")
    m_runs = re.search(r"export const FREE_ANON_OPTIMIZER_RUNS\s*=\s*(\d+);", pro_ts)
    assert m_runs is not None and int(m_runs.group(1)) >= 10
    assert "isHospitalUnlocked?: boolean;" in pro_ts

    ap_tsx = ACTION_PLAN_TSX.read_text(encoding="utf-8")
    assert "isHospitalUnlocked: isHospitalMode" in ap_tsx
    assert "!isProActive && !isHospitalMode" in ap_tsx

    modal_tsx = MODAL_TSX.read_text(encoding="utf-8")
    assert "GraphOptimizerTutorialModal" in modal_tsx
    assert "BapEvidencePyramidCard" in modal_tsx
    assert "BapOptionBadges" in modal_tsx
    assert "Guía Grafo + Pirámide BAP" in modal_tsx

    assert GUIDE_TSX.exists()
    guide_src = GUIDE_TSX.read_text(encoding="utf-8")
    assert "Recomendada BAP" in guide_src
    assert "Omitir (entrar directo)" in guide_src
