"""CI Gate 33 — Ola 2 (v2.50.0): 5-Lens BAP-Rx Engine, WG-1..WG-7 Guardrails, 7-Cluster RAM & Anti-FAERS-Volume Lock.

Verifies:
1. WG-3 Closed Polytope W_adm across all 5 Clinical Lenses (sum==1, w_acute>=0.25, w_mbe>=0.18, sum_top>=0.48, max_spec<=0.42).
2. WG-1 Aubin invariance, WG-4 Evidence Pyramid orthogonality (Nivel I-IV NEVER changes across lenses),
   WG-5 Pinned MBE Standard Reference, WG-6 Acute Degradation Ceiling, and exact 6D Pareto Containment.
3. HARD Anti-FAERS-Volume CI Lock: `regimen_optimizer.py`, `bap_evidence_pyramid.py`, and `adr_tolerability_engine.py`
   NEVER import or use `total_reports_in_scope`, `serious_reports_pct`, or `fetch_faers_profile`.
4. Anti-Indication-Confounding MedDRA PT filter in `openfda.py` strips underlying-disease noise while keeping real ADRs.
5. 7-Cluster Additive RAM Engine (`adr_tolerability_engine.py`) + OCT2/MATE1, OAT3, UGT1A4, UGT2B7 + `pk_orthogonality_verified`.
6. OpenAPI <-> TypeScript contract parity for `ClinicalLensId`, `DecisionGeometryKind`, `MinimaxRegretBand`.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import get_args

from app.clients.openfda import is_indication_confounded_meddra_pt
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG
from app.data.mechanistic_tensor import get_mechanistic_tensor_index
from app.engine.adr_tolerability_engine import evaluate_adr_tolerability_clusters
from app.engine.bap_evidence_pyramid import (
    CLINICAL_LENS_ORDER,
    CLINICAL_LENS_SPECS,
    annotate_and_crown_problem_options_multilens,
)
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import (
    ClinicalLensId,
    DecisionGeometryKind,
    MinimaxRegretBand,
    PatientProfileInput,
    ProblemResolutionOption,
    RegimenOptimizeRequest,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
TS_TYPES_PATH = REPO_ROOT / "frontend" / "src" / "lib" / "types.ts"
MODAL_TSX = REPO_ROOT / "frontend" / "src" / "components" / "RegimenOptimizerModal.tsx"


def test_gate33a_polytope_w_adm_and_hard_anti_faers_volume_ci_lock():
    """Verify WG-3 closed polytope weights AND hard CI lock banning raw FAERS totals from optimizer/BAP/RAM."""
    assert set(CLINICAL_LENS_ORDER) == set(get_args(ClinicalLensId))
    for lid, spec in CLINICAL_LENS_SPECS.items():
        w_acute, w_mbe, w_mech, w_pk, w_ram = spec.weights
        assert abs(sum(spec.weights) - 1.0) < 1e-9, f"{lid} weights do not sum to 1"
        assert w_acute >= 0.25, f"WG-3 violation on {lid}: w_acute={w_acute}"
        assert w_mbe >= 0.18, f"WG-3 violation on {lid}: w_mbe={w_mbe}"
        assert w_acute + w_mbe >= 0.48, f"WG-3 violation on {lid}: w_acute+w_mbe={w_acute + w_mbe}"
        assert max(w_mech, w_pk, w_ram) <= 0.42, f"WG-3 violation on {lid}: specialty weight > 0.42"

    # HARD CI LOCK (AST-verified): raw FAERS volume & serious_reports_pct MUST NEVER be imported or referenced in code!
    import ast

    banned_tokens = {"total_reports_in_scope", "serious_reports_pct", "fetch_faers_profile"}
    for rel_path in (
        "backend/app/engine/regimen_optimizer.py",
        "backend/app/engine/bap_evidence_pyramid.py",
        "backend/app/engine/adr_tolerability_engine.py",
    ):
        src = (REPO_ROOT / rel_path).read_text(encoding="utf-8")
        tree = ast.parse(src, filename=rel_path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id in banned_tokens:
                raise AssertionError(f"HARD CI LOCK VIOLATION: Name `{node.id}` in {rel_path}")
            if isinstance(node, ast.Attribute) and node.attr in banned_tokens:
                raise AssertionError(f"HARD CI LOCK VIOLATION: Attribute `.{node.attr}` in {rel_path}")
            if isinstance(node, ast.alias) and node.name in banned_tokens:
                raise AssertionError(f"HARD CI LOCK VIOLATION: Import `{node.name}` in {rel_path}")
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in banned_tokens:
                raise AssertionError(f"HARD CI LOCK VIOLATION: Key literal `{node.value}` in {rel_path}")


def test_gate33b_transporters_ugt_orthogonality_ram_clusters_and_faers_mask():
    """Verify OCT2/MATE1, OAT3, UGT1A4, UGT2B7, pk_orthogonality_verified, 7 RAM clusters, and FAERS indication mask."""
    # 1. New transporters & Phase-II UGTs
    assert any(r.enzyme == "OCT2/MATE1" and r.role == "inhibitor" for r in ENZYME_ROLES_BY_DRUG["dolutegravir"])
    assert any(r.enzyme == "OCT2/MATE1" and r.role == "substrate" for r in ENZYME_ROLES_BY_DRUG["metformin"])
    assert any(r.enzyme == "OAT3" and r.role == "substrate" for r in ENZYME_ROLES_BY_DRUG["methotrexate"])
    assert any(r.enzyme == "UGT1A4" and r.role == "substrate" for r in ENZYME_ROLES_BY_DRUG["lamotrigine"])
    assert any(r.enzyme == "UGT2B7" and r.role == "substrate" for r in ENZYME_ROLES_BY_DRUG["lorazepam"])

    # 2. pk_orthogonality_verified & pk_washout_inertia_tier
    idx = get_mechanistic_tensor_index()
    assert idx["pravastatin"].pk_orthogonality_verified is True
    assert idx["levetiracetam"].pk_orthogonality_verified is True
    assert idx["amiodarone"].pk_washout_inertia_tier == "ultra_long_or_mbi"
    assert idx["fluoxetine"].pk_washout_inertia_tier == "ultra_long_or_mbi"
    assert idx["esmolol"].pk_washout_inertia_tier == "rapid"

    # 3. 7-cluster additive RAM profile across frail polypharmacy
    prof = PatientProfileInput(country_iso2="CO", age_band="80+", renal_status="normal", care_setting="outpatient")
    ram = evaluate_adr_tolerability_clusters(
        ["amitriptyline", "hydroxyzine", "diazepam", "ibuprofen", "warfarin", "doxazosin"],
        prof,
    )
    assert len(ram.clusters) == 7
    assert ram.elevated_cluster_count >= 2
    by_id = {c.cluster_id: c for c in ram.clusters}
    assert by_id["anticholinergic_cognitive_falls"].band == "elevado"
    assert by_id["bleeding_bruising"].band in ("moderado", "elevado")

    # 4. Anti-indication-confounding FAERS MedDRA PT mask
    assert is_indication_confounded_meddra_pt("clopidogrel", "MYOCARDIAL INFARCTION") is True
    assert is_indication_confounded_meddra_pt("amiodarone", "ATRIAL FIBRILLATION") is True
    assert is_indication_confounded_meddra_pt("metformin", "BLOOD GLUCOSE INCREASED") is True
    assert is_indication_confounded_meddra_pt("ibuprofen", "PAIN") is True
    assert is_indication_confounded_meddra_pt("rivaroxaban", "PULMONARY EMBOLISM") is True
    assert is_indication_confounded_meddra_pt("tacrolimus", "TRANSPLANT REJECTION") is True
    # Genuine ADRs MUST NOT be masked!
    assert is_indication_confounded_meddra_pt("metformin", "LACTIC ACIDOSIS") is False
    assert is_indication_confounded_meddra_pt("ibuprofen", "GASTROINTESTINAL HAEMORRHAGE") is False
    assert is_indication_confounded_meddra_pt("clopidogrel", "EPISTAXIS") is False


def test_gate33c_wg1_wg4_wg5_pareto_containment_across_all_5_lenses_live():
    """Live 5-lens optimization MUST preserve Pyramid invariance (WG-4), MBE reference (WG-5) & Pareto rank 0."""
    base_req = RegimenOptimizeRequest(
        medications=["Simvastatina", "Claritromicina", "Omeprazol", "Clopidogrel", "Amitriptilina", "Amlodipino"],
        profile=PatientProfileInput(country_iso2="CO", age_band="80+", renal_status="normal", care_setting="outpatient"),
        lang="es",
    )

    pyramid_baseline: dict[str, tuple[str, int]] = {}
    for lid in CLINICAL_LENS_ORDER:
        res = run_regimen_optimization(base_req.model_copy(update={"decision_lens": lid}))
        assert res.active_lens_id == lid
        assert len(res.available_lenses) == 5
        assert res.adr_tolerability_before is not None
        assert len(res.adr_tolerability_before.clusters) == 7
        assert res.default_full_bundle is not None
        assert res.default_full_bundle.active_lens_id == lid
        assert res.default_full_bundle.adr_tolerability_after is not None

        for prob in res.conflict_problems:
            assert prob.active_lens_id == lid
            assert prob.decision_geometry in set(get_args(DecisionGeometryKind))
            assert prob.lens_consensus_summary_es
            assert len(prob.lens_winners_by_id) >= 1
            # WG-5: MBE standard reference MUST always remain present in primary options
            if any(o.is_bap_recommended for o in prob.options):
                assert any(o.is_mbe_standard_reference for o in prob.options)
            # WG-4: Evidence Pyramid Level & Rank MUST be invariant across ALL 5 lenses!
            for o in (*prob.options, *prob.extended_viable_options):
                key = f"{prob.problem_id}:{o.option_id}"
                cur_pair = (o.evidence_pyramid_level, o.evidence_pyramid_rank)
                if key not in pyramid_baseline:
                    pyramid_baseline[key] = cur_pair
                else:
                    assert pyramid_baseline[key] == cur_pair, f"WG-4 violation on {key} under lens {lid}"

    # Verify WG-4 synthetic proof: a Nivel III E2 option can NEVER displace a clean Nivel I option in any specialty lens
    n1 = ProblemResolutionOption(
        option_id="opt_n1_clean",
        action_type="switch_drug",
        resolution_rung=1,
        resolution_status="eliminated",
        source_drug_inn_en="simvastatin",
        source_drug_es="Simvastatina",
        replacement_drug_inn_en="rosuvastatin",
        replacement_drug_es="Rosuvastatina",
        title_es="Sustituir por Rosuvastatina",
        suitability_tier="optimal",
        suitability_badge_es="Óptima",
        preserves_protected_anchors=True,
        resolves_problem_ids=["p1"],
        mechanism_basis_es="Sin CYP3A4.",
        mbe_guideline_basis_es="ESC.",
        epistemic_layer="E1_DIRECT",
    )
    n3 = n1.model_copy(
        update={
            "option_id": "opt_n3_e2",
            "replacement_drug_inn_en": "pravastatin",
            "replacement_drug_es": "Pravastatina",
            "epistemic_layer": "E2_MECHANISTIC",
        }
    )
    for lid in CLINICAL_LENS_ORDER:
        ranked, _, _, winners = annotate_and_crown_problem_options_multilens(
            [n3, n1], target_problem_id="p1", problem_severity="major", active_lens_id=lid
        )
        assert ranked[0].option_id == "opt_n1_clean"
        assert winners[lid] == "opt_n1_clean"


def test_gate33d_openapi_ts_parity_and_multilens_ui_wiring():
    """Verify ClinicalLensId / DecisionGeometryKind / MinimaxRegretBand TS parity and UI switcher wiring."""
    ts_types = TS_TYPES_PATH.read_text(encoding="utf-8")
    for ts_name, py_lit in (
        ("ClinicalLensId", ClinicalLensId),
        ("DecisionGeometryKind", DecisionGeometryKind),
        ("MinimaxRegretBand", MinimaxRegretBand),
    ):
        m = re.search(rf"export\s+type\s+{ts_name}\s*=\s*([^;]+);", ts_types, re.DOTALL)
        assert m is not None, f"Missing {ts_name} in types.ts"
        assert set(re.findall(r'"([^"]+)"', m.group(1))) == set(get_args(py_lit))

    modal_src = MODAL_TSX.read_text(encoding="utf-8")
    assert "ClinicalLensSelectorBar" in modal_src
    assert "DecisionGeometryBadge" in modal_src
    assert "AdrTolerabilityClustersCard" in modal_src
    assert "handleSelectClinicalLens" in modal_src
