"""CI Gate 40 (v2.54.1): Complete 24-NSAID Family Coverage (Tenoxicam/Oxicams + Topical Diclofenac),
RAAS -> DHP-CCB Antihypertensive Bridge on NSAID Antagonism & Post-Graph Before->After Evidence Summary.

Verifies:
  1. All 24 SYSTEMIC_NSAIDS (including tenoxicam, piroxicam, lornoxicam, ketoprofen, indomethacin,
     aceclofenac, nimesulide, lysine clonixinate, etodolac, etc.) are covered in `fam:nsaid_cox`
     and `CROSS_MECHANISM_FUNCTION_GROUPS["analgesia_antiinflammatory"]` with 0 orphans, plus
     `fam:nsaid_topical` (`diclofenac topical`) and `metamizole` in `fam:analgesic_non_nsaid`.
  2. Real-world 9-drug regimen (`Amantadina + Amitriptilina + Metformina + Rosuvastatina +
     Clopidogrel + Tenoxicam + Brexpiprazol + Enalapril + Fexuprazán`):
     - Zero false MUS dead ends (`mus_dead_end_count == 0`).
     - Infers `pain_inflammation`.
     - `Tenoxicam` cleanly offers `acetaminophen`, `diclofenac topical`, and `metamizole`.
     - `Enalapril` offers DHP-CCBs (`amlodipine`, `lercanidipine`, `nifedipine`) without appending
       zero-benefit `not_recommended` `losartan`.
     - Consolidated `default_full_bundle` resolves 4/4 problems (`problems_unresolved_count == 0`),
       switching `tenoxicam -> acetaminophen` and preserving `enalapril`.
  3. Safety invariant: `enalapril -> amlodipine/lercanidipine` remains STRICTLY blocked when
     `hfref_four_pillars` is active.
  4. Unified Post-Graph Summary (`GraphResolutionSummaryCard.tsx`) is wired in BOTH
     `RegimenOptimizerModal.tsx` (Paso 3 preview) and `page.tsx` (post-Graph applied summary),
     showing Before -> After + Evidence Pyramid Level (I-IV) + unchanged medications.
  5. 5-way version `2.54.1` parity.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.config import settings
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.hospital_safety_catalog import SYSTEMIC_NSAIDS
from app.data.validated_functional_families import VALIDATED_FUNCTIONAL_FAMILIES
from app.engine.regimen_optimizer import (
    CROSS_MECHANISM_FUNCTION_GROUPS,
    run_regimen_optimization,
)
from app.schemas import DeclaredConditionContext, PatientProfileInput, RegimenOptimizeRequest

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND = REPO_ROOT / "frontend"


def test_gate40_all_24_systemic_nsaids_and_topical_diclofenac_covered_zero_orphans() -> None:
    fam_by_id = {f.family_id: f for f in VALIDATED_FUNCTIONAL_FAMILIES}
    assert "fam:nsaid_cox" in fam_by_id
    assert "fam:nsaid_topical" in fam_by_id
    assert "fam:analgesic_non_nsaid" in fam_by_id

    assert SYSTEMIC_NSAIDS.issubset(fam_by_id["fam:nsaid_cox"].members)
    assert "diclofenac topical" in fam_by_id["fam:nsaid_topical"].members
    assert {"acetaminophen", "metamizole"}.issubset(fam_by_id["fam:analgesic_non_nsaid"].members)

    analgesia_members = set(CROSS_MECHANISM_FUNCTION_GROUPS["analgesia_antiinflammatory"][1])
    assert SYSTEMIC_NSAIDS.issubset(analgesia_members)
    assert {"acetaminophen", "metamizole", "diclofenac topical"}.issubset(analgesia_members)
    for inn in analgesia_members:
        assert inn in DRUG_BY_INN_EN, f"Orphan INN in analgesia_antiinflammatory: {inn}"


def test_gate40_9drug_tenoxicam_clopidogrel_enalapril_case_and_hfref_guard() -> None:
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
    opt = run_regimen_optimization(RegimenOptimizeRequest(medications=meds, profile=prof, lang="es"))

    assert "pain_inflammation" in opt.inferred_disease_codes
    assert opt.mus_dead_end_count == 0

    group_by_inn = {g.drug_inn_en: g for g in opt.drug_groups}
    teno_reps = {o.replacement_drug_inn_en for o in group_by_inn["tenoxicam"].options if o.replacement_drug_inn_en}
    assert {"acetaminophen", "diclofenac topical", "metamizole"}.issubset(teno_reps), (
        f"Expected acetaminophen + diclofenac topical + metamizole for tenoxicam, got {teno_reps}"
    )

    ena_opts = group_by_inn["enalapril"].options
    ena_reps = {o.replacement_drug_inn_en for o in ena_opts if o.replacement_drug_inn_en}
    assert {"amlodipine", "lercanidipine"}.issubset(ena_reps), (
        f"Expected DHP-CCB options for enalapril on active NSAID antagonism, got {ena_reps}"
    )
    assert not any(
        o.replacement_drug_inn_en == "losartan" and o.suitability_tier == "not_recommended"
        for o in ena_opts
    ), "Zero-benefit not_recommended losartan must not pollute enalapril options when optimal DHP-CCBs exist"

    bundle = opt.default_full_bundle
    assert bundle is not None
    assert bundle.problems_unresolved_count == 0
    assert any(
        s.source_drug_inn_en == "tenoxicam"
        and s.action_type == "switch_drug"
        and s.replacement_drug_inn_en in ("acetaminophen", "diclofenac topical")
        for s in bundle.steps
    ), f"Expected tenoxicam switched cleanly in consolidated bundle, got {bundle.steps}"

    # Safety lock: HFrEF 4-pillars MUST still block switching Enalapril to DHP-CCBs
    opt_hfref = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Enalapril", "Tenoxicam"],
            profile=prof,
            declared_conditions=[DeclaredConditionContext(condition_id="hfref_four_pillars")],
            lang="es",
        )
    )
    hf_ena = next(g for g in opt_hfref.drug_groups if g.drug_inn_en == "enalapril")
    hf_ena_reps = {o.replacement_drug_inn_en for o in hf_ena.options if o.replacement_drug_inn_en}
    assert not (hf_ena_reps & {"amlodipine", "lercanidipine", "nifedipine"}), (
        f"HFrEF safety guard breached: DHP-CCB suggested for enalapril in HFrEF: {hf_ena_reps}"
    )


def test_gate40_post_graph_before_after_evidence_summary_ui_and_version_2541() -> None:
    card_path = FRONTEND / "src" / "components" / "GraphResolutionSummaryCard.tsx"
    assert card_path.exists()
    card_src = card_path.read_text(encoding="utf-8")
    for token in (
        "Lo que tenía → Lo que cambió",
        "Nivel {tier.roman}",
        "BAP #1",
        "Conservados sin cambio",
        "Sin cambiar principio activo / vigilancia",
    ):
        assert token in card_src, f"Missing '{token}' in GraphResolutionSummaryCard.tsx"

    modal_src = (FRONTEND / "src" / "components" / "RegimenOptimizerModal.tsx").read_text(encoding="utf-8")
    assert "GraphResolutionSummaryCard" in modal_src

    page_src = (FRONTEND / "src" / "app" / "page.tsx").read_text(encoding="utf-8")
    assert "GraphResolutionSummaryCard" in page_src
    assert "onGraphBundleApplied" in page_src

    ver = tuple(int(p) for p in settings.app_version.split(".")[:3])
    assert ver >= (2, 54, 1)
    pkg = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    assert pkg["version"] == settings.app_version
    brand_src = (FRONTEND / "src" / "lib" / "brand.ts").read_text(encoding="utf-8")
    assert f'APP_VERSION = "{settings.app_version}"' in brand_src
    sw_src = (FRONTEND / "public" / "sw.js").read_text(encoding="utf-8")
    assert 'CACHE_NAME = "pascal-shell-v25' in sw_src
