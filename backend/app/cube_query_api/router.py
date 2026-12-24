"""Stateless 0% PHI FastAPI router for the Query & Action Cube (Engine v3.1) with IP rate limiting."""

from __future__ import annotations

from collections import defaultdict, deque
import time
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.core_engine_v31 import (
    evaluate_cube_query,
    evaluate_triage_decision,
    get_manifest_status,
)
from app.core_engine_v31.schemas_cube import (
    CubeQueryRequest,
    CubeSliceResponse,
    PassportExportRequest,
    PassportExportResponse,
    TriageDecisionRequest,
    TriageDecisionResponse,
)
from app.renderers import (
    build_specialist_passport,
    render_gp_brief_1page,
    render_patient_card,
    render_specialist_view,
)
from .adapters_pascal import load_pascal_ddi_overrides, normalize_drug_names_es_en

router = APIRouter(prefix="/api/v1/cube", tags=["Query & Action Cube v3.1"])


class _CubeRateLimiter:
    def __init__(self, max_keys: int = 5000) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._max_keys = max_keys

    def check(self, key: str, limit: int, window_seconds: float = 60.0) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        if len(self._buckets) > self._max_keys:
            stale = [k for k, q in self._buckets.items() if not q or q[-1] < cutoff]
            for k in stale:
                del self._buckets[k]
        q = self._buckets[key]
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= limit:
            retry_after = max(1, int(window_seconds - (now - q[0])))
            return False, retry_after
        q.append(now)
        return True, 0


_cube_limiter = _CubeRateLimiter()


def _client_ip(request: Request) -> str:
    cf_ip = (request.headers.get("cf-connecting-ip") or "").strip()
    if cf_ip:
        return cf_ip
    real_ip = (request.headers.get("x-real-ip") or "").strip()
    if real_ip:
        return real_ip
    xff = request.headers.get("x-forwarded-for")
    if xff:
        first = xff.split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"


def _enforce_rate_limit(request: Request, scope: str, limit: int) -> None:
    ok, retry_after = _cube_limiter.check(f"{scope}:{_client_ip(request)}", limit)
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas consultas seguidas al Cubo Genómico. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )


def _run_cube_with_adapter(payload: CubeQueryRequest) -> CubeSliceResponse:
    normalized = payload.model_copy(deep=True)
    normalized.exposures.active_drugs = normalize_drug_names_es_en(normalized.exposures.active_drugs)
    normalized.exposures.planned_drugs = normalize_drug_names_es_en(normalized.exposures.planned_drugs)
    ddi_overrides = load_pascal_ddi_overrides()
    response = evaluate_cube_query(normalized, external_ddi_overrides=ddi_overrides)

    if normalized.audience == "PATIENT_PLAIN":
        response.rendered_view = render_patient_card(response, caregiver_mode=False)
    elif normalized.audience == "CAREGIVER_PROXY":
        response.rendered_view = render_patient_card(response, caregiver_mode=True)
    elif normalized.audience == "GP_PRIMARY_CARE_1PAGE":
        response.rendered_view = render_gp_brief_1page(response)
    else:
        response.rendered_view = render_specialist_view(response)
    return response


@router.get("/kb/manifest")
async def get_cube_kb_manifest(request: Request) -> dict[str, Any]:
    """Return versioned knowledge-table manifest with SHA-256 verification status (0% PHI)."""
    _enforce_rate_limit(request, "cube_kb", 120)
    return get_manifest_status()


@router.post("/query", response_model=CubeSliceResponse)
async def query_cube(request: Request, payload: CubeQueryRequest) -> CubeSliceResponse:
    """Stateless 6-Dimension Query & Action Cube evaluation (0% PHI, RAM-only, No-SaMD)."""
    _enforce_rate_limit(request, "cube_query", 60)
    return _run_cube_with_adapter(payload)


@router.post("/triage-decision", response_model=TriageDecisionResponse)
async def triage_decision(request: Request, payload: TriageDecisionRequest) -> TriageDecisionResponse:
    """Capa 0 operational decision frontier: preexisting DTC triage vs de novo CLIA/WGS order."""
    _enforce_rate_limit(request, "cube_triage", 60)
    return evaluate_triage_decision(payload)


@router.post("/passport/export", response_model=PassportExportResponse)
async def export_passport(request: Request, payload: PassportExportRequest) -> PassportExportResponse:
    """Export offline compact QR (<=1.8 KB, U-PGx style) + HL7 FHIR R4 / IPS-LAC Bundle (0% PHI)."""
    _enforce_rate_limit(request, "cube_passport", 40)
    query_copy = payload.cube_query.model_copy(deep=True)
    if payload.unlock_vault_with_clinician_pin:
        query_copy.vault_unlock_context = True
    response = _run_cube_with_adapter(query_copy)
    return build_specialist_passport(
        response=response,
        patient_pseudonym=payload.patient_pseudonym,
        include_fhir_bundle=payload.include_fhir_bundle,
        unlock_vault_with_clinician_pin=payload.unlock_vault_with_clinician_pin,
    )
