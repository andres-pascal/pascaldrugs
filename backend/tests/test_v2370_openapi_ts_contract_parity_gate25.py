"""CI Gate 25 — Automated OpenAPI <-> TypeScript Contract Parity & Emergency-ED Auth Lock (Ola 3 · v2.37.0).

Prevents silent Backend <-> Frontend schema drift by inspecting live FastAPI `app.openapi()` schemas
and Pydantic Literals directly against `frontend/src/lib/types.ts` and `frontend/src/lib/api.ts`.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import get_args

from app.main import app
from app.schemas import (
    AllergyTag,
    CareSetting,
    ClinicalConditionCode,
    HepaticChildPugh,
    HorizonClass,
    MetabolicFlag,
    NutritionalFlag,
    PgxSourceContext,
    PosologyAlert,
    ProPlanTier,
    RenalContext,
    RenalStatus,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
TS_TYPES_PATH = REPO_ROOT / "frontend" / "src" / "lib" / "types.ts"
TS_API_PATH = REPO_ROOT / "frontend" / "src" / "lib" / "api.ts"


def _extract_ts_union_literals(ts_source: str, type_name: str) -> set[str]:
    """Extract all quoted string literals from `export type <type_name> = ...;` in TypeScript."""
    m = re.search(rf"export\s+type\s+{re.escape(type_name)}\s*=\s*([^;]+);", ts_source, re.DOTALL)
    assert m is not None, f"TypeScript type `{type_name}` not found in types.ts"
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def test_gate25a_pydantic_enums_100pct_synced_with_frontend_typescript():
    """Every canonical backend Literal enum MUST match `frontend/src/lib/types.ts` with ZERO drift."""
    ts_src = TS_TYPES_PATH.read_text(encoding="utf-8")

    pairs = [
        ("HorizonClass", HorizonClass),
        ("PgxSourceContext", PgxSourceContext),
        ("CareSetting", CareSetting),
        ("RenalStatus", RenalStatus),
        ("RenalContext", RenalContext),
        ("HepaticChildPugh", HepaticChildPugh),
        ("MetabolicFlag", MetabolicFlag),
        ("NutritionalFlag", NutritionalFlag),
        ("AllergyTag", AllergyTag),
        ("ClinicalConditionCode", ClinicalConditionCode),
        ("ProPlanTier", ProPlanTier),
    ]
    for ts_name, py_literal in pairs:
        py_vals = set(get_args(py_literal))
        ts_vals = _extract_ts_union_literals(ts_src, ts_name)
        assert py_vals == ts_vals, (
            f"Contract drift on `{ts_name}`: backend-only={sorted(py_vals - ts_vals)}, "
            f"frontend-only={sorted(ts_vals - py_vals)}"
        )

    # Also verify PosologyAlert.rule_id parity
    py_rule_ids = set(get_args(PosologyAlert.model_fields["rule_id"].annotation))
    m_pa = re.search(r"export\s+interface\s+PosologyAlert\s*\{.*?rule_id:\s*([^;]+);", ts_src, re.DOTALL)
    assert m_pa is not None
    ts_rule_ids = set(re.findall(r'"([^"]+)"', m_pa.group(1)))
    assert py_rule_ids == ts_rule_ids, (
        f"PosologyAlert.rule_id drift: backend-only={sorted(py_rule_ids - ts_rule_ids)}, "
        f"frontend-only={sorted(ts_rule_ids - py_rule_ids)}"
    )


def test_gate25b_openapi_response_models_and_frontend_emergency_ed_auth_parity():
    """Verify key OpenAPI response models exist (incl. verify-bundle & Criterion-4 trace) and emergency_ed sends auth header."""
    openapi = app.openapi()
    schemas = openapi["components"]["schemas"]

    # 1. /api/v1/optimize-regimen/verify-bundle MUST declare explicit response schema (FullResolutionBundle)
    vb_op = openapi["paths"]["/api/v1/optimize-regimen/verify-bundle"]["post"]
    vb_ref = vb_op["responses"]["200"]["content"]["application/json"]["schema"].get("$ref", "")
    assert vb_ref.endswith("/FullResolutionBundle"), f"verify-bundle missing FullResolutionBundle response_model: {vb_ref}"

    # 2. Criterion-4 audit trace exposed in both OpenAPI and TypeScript
    opt_props = schemas["RegimenOptimizeResponse"]["properties"]
    assert "suppressed_candidates_trace" in opt_props
    assert "SuppressedCandidateTraceItem" in schemas
    ts_src = TS_TYPES_PATH.read_text(encoding="utf-8")
    assert "export interface SuppressedCandidateTraceItem" in ts_src
    assert "suppressed_candidates_trace?:" in ts_src
    assert "involved_drugs_en?:" in ts_src

    # 3. Regression lock for live HTTP 403 bug: buildHospitalHeaders in api.ts MUST include emergency_ed!
    api_src = TS_API_PATH.read_text(encoding="utf-8")
    m_hdr = re.search(r"function\s+buildHospitalHeaders\([^)]*\)[^{]*\{[^}]+\}", api_src, re.DOTALL)
    assert m_hdr is not None
    assert '"emergency_ed"' in m_hdr.group(0), "api.ts buildHospitalHeaders missing emergency_ed (HTTP 403 regression!)"
