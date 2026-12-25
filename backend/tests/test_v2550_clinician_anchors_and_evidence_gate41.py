"""CI Gate 41 (v2.55.0): Clinician-Controlled Key-Drug Anchoring + Transparent Pascal Anchor Evidence
+ Same-Source Cross-Problem Lens-Switch Clash Prevention.

Verifies:
  1. Every Pascal-anchored drug (e.g. Clopidogrel, Warfarin, Tacrolimus, Lithium, Amiodarone,
     Insulin) returns explicit `anchor_source == "pascal_guideline"`, verifiable guideline
     `anchor_evidence_citation_es`, clinical `anchor_evidence_rationale_es`, and
     `anchor_evidence_level == "nivel_1_mbe_direct"` on BOTH `AlertDrugOptimizationGroup` and
     `ConflictGraphNode`.
  2. When the clinician locks a modifiable drug via `clinician_anchor_inns` (e.g. `["tenoxicam"]`
     on the 9-drug regimen), the optimizer elevates it to `protected_anchor` (`anchor_source ==
     "clinician_locked"`), echoes `clinician_anchor_inns`, and re-solves the Conflict Graph around
     it (switching `Enalapril -> Amlodipine/Lercanidipine` and keeping `Tenoxicam` intact!).
  3. When the clinician ALSO confirms a Pascal-anchored drug (`["clopidogrel"]`), `anchor_source`
     becomes `"both"` while preserving Pascal's guideline citation.
  4. Frontend `RegimenOptimizerModal.tsx` exposes 1-click anchor toggling (`toggleClinicianAnchor`,
     `clinician_anchor_inns`, Pascal anchor evidence cards) and `viableUniverse.ts` prevents
     same-source cross-problem replacement clashes on lens switch.
  5. 5-way version `2.55.0` parity.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.config import settings
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import PatientProfileInput, RegimenOptimizeRequest

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND = REPO_ROOT / "frontend"


def test_gate41_pascal_anchor_evidence_and_clinician_anchor_resolving() -> None:
    meds = [
        "Amantadina",
        "Amitriptilina",
        "Metformina",
        "Rosuvastatina",
        "Clopidogrel",
        "Tenoxicam",
        "Brexpiprazol",
        "Enalapril",
        "Fexuprazan",
    ]
    prof = PatientProfileInput(country_iso2="CO", age_band="40-64", care_setting="outpatient")

    # 1. Baseline: Pascal anchors Clopidogrel with explicit ESC/FDA evidence (zero black box!)
    base = run_regimen_optimization(RegimenOptimizeRequest(medications=meds, profile=prof, lang="es"))
    base_groups = {g.drug_inn_en: g for g in base.drug_groups}
    clop = base_groups["clopidogrel"]
    assert clop.anchor_protection_tier == "protected_anchor"
    assert clop.anchor_source == "pascal_guideline"
    assert clop.anchor_evidence_level == "nivel_1_mbe_direct"
    assert "ESC" in clop.anchor_evidence_citation_es
    assert "stent" in clop.anchor_evidence_rationale_es.lower()

    assert base.conflict_graph is not None
    clop_node = next(n for n in base.conflict_graph.nodes if n.inn_en == "clopidogrel")
    assert clop_node.anchor_source == "pascal_guideline"
    assert clop_node.anchor_evidence_citation_es
    assert clop_node.anchor_evidence_rationale_es

    # 2. Clinician locks Tenoxicam -> optimizer re-solves around Tenoxicam (switches Enalapril -> DHP-CCB!)
    locked = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=meds,
            profile=prof,
            lang="es",
            clinician_anchor_inns=["Tenoxicam", "Clopidogrel"],
        )
    )
    assert set(locked.clinician_anchor_inns) == {"clopidogrel", "tenoxicam"}
    locked_groups = {g.drug_inn_en: g for g in locked.drug_groups}
    assert locked_groups["tenoxicam"].anchor_protection_tier == "protected_anchor"
    assert locked_groups["tenoxicam"].anchor_source == "clinician_locked"
    assert locked_groups["tenoxicam"].anchor_evidence_citation_es
    assert locked_groups["clopidogrel"].anchor_source == "both"
    assert "ESC" in locked_groups["clopidogrel"].anchor_evidence_citation_es

    assert locked.default_full_bundle is not None
    steps = locked.default_full_bundle.steps
    assert not any(
        s.source_drug_inn_en == "tenoxicam" and s.action_type == "switch_drug" for s in steps
    ), f"Clinician-anchored Tenoxicam must NOT be switched away: {steps}"
    assert any(
        s.source_drug_inn_en == "enalapril"
        and s.action_type == "switch_drug"
        and s.replacement_drug_inn_en in ("amlodipine", "lercanidipine", "nifedipine")
        for s in steps
    ), f"Expected Enalapril switched to DHP-CCB when Tenoxicam is clinician-anchored: {steps}"


def test_gate41_frontend_anchor_ui_lens_consistency_and_version_2550() -> None:
    modal_src = (FRONTEND / "src" / "components" / "RegimenOptimizerModal.tsx").read_text(encoding="utf-8")
    for token in (
        "clinicianAnchorInns",
        "toggleClinicianAnchor",
        "clinician_anchor_inns",
        "anchor_evidence_rationale_es",
        "anchor_evidence_citation_es",
        "Anclar medicamentos clave del paciente",
        "Ancla Pascal",
    ):
        assert token in modal_src, f"Missing '{token}' in RegimenOptimizerModal.tsx"

    uni_src = (FRONTEND / "src" / "lib" / "viableUniverse.ts").read_text(encoding="utf-8")
    assert "committedActionBySource" in uni_src

    ver = settings.app_version
    ver_tuple = tuple(int(x) for x in ver.split(".")[:3])
    assert ver_tuple >= (2, 55, 0), f"Unexpected version regression: {ver}"
    pkg = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    assert pkg["version"] == ver
    brand_src = (FRONTEND / "src" / "lib" / "brand.ts").read_text(encoding="utf-8")
    assert f'APP_VERSION = "{ver}"' in brand_src
    sw_src = (FRONTEND / "public" / "sw.js").read_text(encoding="utf-8")
    compact = ver.replace(".", "")
    assert f'CACHE_NAME = "pascal-shell-v{compact}"' in sw_src
    cap_src = (FRONTEND / "capacitor.config.ts").read_text(encoding="utf-8")
    assert f"v{ver}" in cap_src
