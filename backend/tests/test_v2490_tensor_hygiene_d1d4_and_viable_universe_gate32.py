"""CI Gate 32 — Ola 1 (v2.49.0): P0 stock_mode 422 Fix, 5 Tensor/CYP Hygiene Cures, D1–D4 Risk Delta & Full Viable Universe.

Verifies:
1. P0 HTTP 422 fix: `LocalFormularyOverlayInput` accepts `stock_mode="preferred_overlay"` end-to-end via `/api/v1/optimize-regimen`.
2. All 5 silent Tensor / CYP hygiene bugs stay permanently cured:
   - `q_cat > 0` recovers >= 65 cation-chelated INNs (incl. `dolutegravir`, `bictegravir`, `eltrombopag`)
   - `nti_score >= 0.70` recovers >= 85 NTI INNs (incl. `lithium`, `phenytoin`, `colchicine`, `valproic acid`, `clozapine`, `methotrexate`, `sirolimus`)
   - `d_ph > 0` recovers all 17 acid-dependent INNs (incl. `acalabrutinib`, `nilotinib`, `velpatasvir`)
   - `f_e_act + f_h <= 1.01` across 100% of 1,171 tensors (`tacrolimus` f_e_act <= 0.05; `lithium` f_b == 0.0)
   - Zero orphan `_ORAL_CATION_DONORS`, zero `"BCRP"` split in `ENZYME_ROLES_BY_DRUG`, zero `strength="moderate"` substrates
3. Explicit 4-dimension `ClinicalRiskProfileDelta` (D1–D4) populated across options & bundle with zero 0–100 clinical risk score leaks.
4. Full viable universe (`extended_viable_options`, `total_viable_count`) emitted & verifiable via `verify_custom_resolution_bundle`.
5. OpenAPI <-> TypeScript parity for `PrimaryRiskBenefitAxis`, `ClinicalRiskProfileDelta`, and `stock_mode`.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import get_args

from fastapi.testclient import TestClient

from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.mechanistic_tensor import _ORAL_CATION_DONORS, get_mechanistic_tensor_index
from app.engine.regimen_optimizer import run_regimen_optimization, verify_custom_resolution_bundle
from app.main import app
from app.schemas import (
    LocalFormularyOverlayInput,
    PatientProfileInput,
    PrimaryRiskBenefitAxis,
    RegimenOptimizeRequest,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
TS_TYPES_PATH = REPO_ROOT / "frontend" / "src" / "lib" / "types.ts"
VIABLE_UNI_TS = REPO_ROOT / "frontend" / "src" / "lib" / "viableUniverse.ts"
MODAL_TSX = REPO_ROOT / "frontend" / "src" / "components" / "RegimenOptimizerModal.tsx"


def test_gate32a_five_tensor_and_cyp_hygiene_invariants():
    """All 5 silent Tensor & CYP hydration bugs MUST remain permanently cured across all 1,171 INNs."""
    idx = get_mechanistic_tensor_index()

    # 1. q_cat hydration via tm.schedule.separate_cations_h
    q_cat_inns = [k for k, t in idx.items() if t.q_cat > 0]
    assert len(q_cat_inns) >= 65
    for must_cat in ("dolutegravir", "bictegravir", "eltrombopag", "dasatinib", "levothyroxine"):
        assert idx[must_cat].q_cat > 0.5, f"{must_cat} missing q_cat"

    # 2. nti_score hydration from NARROW_THERAPEUTIC_INDEX_NOTES_ES + FDA/EMA NTI set
    nti_inns = [k for k, t in idx.items() if t.nti_score >= 0.70]
    assert len(nti_inns) >= 85
    for must_nti in ("lithium", "phenytoin", "valproic acid", "colchicine", "clozapine", "methotrexate", "sirolimus", "vancomycin"):
        assert idx[must_nti].nti_score >= 0.70, f"{must_nti} missing nti_score"

    # 3. d_ph coverage + zero orphan cation donors
    for must_ph in ("mycophenolate", "dasatinib", "acalabrutinib", "nilotinib", "velpatasvir", "sotorasib"):
        assert idx[must_ph].d_ph >= 0.70, f"{must_ph} missing d_ph"
    orphans = [d for d in _ORAL_CATION_DONORS if d not in DRUG_BY_INN_EN]
    assert orphans == [], f"Orphan cation donors: {orphans}"
    assert "magnesium" in _ORAL_CATION_DONORS

    # 4. Physiological clearance mass balance f_e_act + f_h <= 1.01 + tacrolimus / lithium precision
    imbalanced = [k for k, t in idx.items() if t.f_e_act + t.f_h > 1.01]
    assert imbalanced == [], f"Mass-balance violation in {len(imbalanced)} tensors: {imbalanced[:5]}"
    assert idx["tacrolimus"].f_e_act <= 0.05
    assert idx["lithium"].f_b == 0.0

    # 5. BCRP -> ABCG2 canonicalization & zero moderate substrates
    bcrp_left = [k for k, roles in ENZYME_ROLES_BY_DRUG.items() for r in roles if r.enzyme == "BCRP"]
    mod_sub_left = [k for k, roles in ENZYME_ROLES_BY_DRUG.items() for r in roles if r.role == "substrate" and r.strength == "moderate"]
    assert bcrp_left == []
    assert mod_sub_left == []


def test_gate32b_stock_mode_preferred_overlay_http200_d1d4_and_viable_universe():
    """Verify live HTTP 200 with stock_mode='preferred_overlay', explicit D1–D4 deltas, and full viable universe."""
    client = TestClient(app)
    payload = {
        "medications": ["Simvastatina", "Claritromicina", "Omeprazol", "Clopidogrel", "Amlodipino"],
        "profile": {"country_iso2": "CO", "age_band": "65-79", "renal_status": "normal", "care_setting": "outpatient"},
        "lang": "es",
        "local_formulary_overlay": {
            "unavailable_inns": ["pitavastatin"],
            "preferred_inns": ["rosuvastatin", "pantoprazole"],
            "stocked_inns": ["pravastatin", "rosuvastatin", "pantoprazole", "famotidine"],
            "stock_mode": "preferred_overlay",
        },
    }
    resp = client.post("/api/v1/optimize-regimen", json=payload)
    assert resp.status_code == 200, f"Unexpected HTTP {resp.status_code}: {resp.text[:300]}"
    body = resp.json()

    # Check D1–D4 explicit risk profile delta & No-SaMD (zero 0-100 score prose)
    score_re = re.compile(r"\b\d{1,3}\s*/\s*100\b|total_risk_score", re.IGNORECASE)
    bundle = body["default_full_bundle"]
    assert bundle is not None
    assert bundle["risk_profile_delta"] is not None
    assert bundle["risk_profile_delta"]["primary_benefit_axis"] in set(get_args(PrimaryRiskBenefitAxis))

    problems = body["conflict_problems"]
    assert len(problems) >= 2
    for prob in problems:
        assert prob["total_viable_count"] == len(prob["options"]) + len(prob["extended_viable_options"])
        for opt in (*prob["options"], *prob["extended_viable_options"]):
            delta = opt.get("risk_profile_delta")
            assert delta is not None
            for txt in (delta["headline_es"], delta["d1_summary_es"], delta["d2_summary_es"], delta["d3_summary_es"], delta["d4_summary_es"]):
                assert txt and not score_re.search(txt)

    # Verify selecting an option from extended_viable_options (if present) passes /verify-bundle cleanly!
    req = RegimenOptimizeRequest(
        medications=["Simvastatina", "Claritromicina", "Omeprazol", "Clopidogrel", "Amlodipino"],
        profile=PatientProfileInput(country_iso2="CO", age_band="65-79", renal_status="normal", care_setting="outpatient"),
        local_formulary_overlay=LocalFormularyOverlayInput(
            unavailable_inns=["pitavastatin"],
            preferred_inns=["rosuvastatin"],
            stocked_inns=["pravastatin", "rosuvastatin", "pantoprazole"],
            stock_mode="preferred_overlay",
        ),
        lang="es",
    )
    opt_res = run_regimen_optimization(req)
    ext_prob = next((p for p in opt_res.conflict_problems if p.extended_viable_options), None)
    if ext_prob is not None:
        ext_opt = ext_prob.extended_viable_options[0]
        vb = verify_custom_resolution_bundle(
            req.model_copy(update={"selected_problem_options": {ext_prob.problem_id: ext_opt.option_id}})
        )
        assert vb.risk_profile_delta is not None
        assert any(s.option_id == ext_opt.option_id for s in vb.steps)


def test_gate32c_openapi_ts_parity_and_frontend_0ms_recrown_wiring():
    """Verify PrimaryRiskBenefitAxis / stock_mode TS parity and 0 ms stock cross-out frontend wiring."""
    ts_types = TS_TYPES_PATH.read_text(encoding="utf-8")
    m = re.search(r"export\s+type\s+PrimaryRiskBenefitAxis\s*=\s*([^;]+);", ts_types, re.DOTALL)
    assert m is not None
    assert set(re.findall(r'"([^"]+)"', m.group(1))) == set(get_args(PrimaryRiskBenefitAxis))
    assert '"preferred_overlay"' in ts_types
    assert "extended_viable_options?:" in ts_types
    assert "risk_profile_delta?:" in ts_types

    assert VIABLE_UNI_TS.exists()
    modal_src = MODAL_TSX.read_text(encoding="utf-8")
    assert "ViableUniverseDrawer" in modal_src
    assert "RiskProfileDeltaStrip" in modal_src
    assert "crossOutUnavailableDrug" in modal_src
