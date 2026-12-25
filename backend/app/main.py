"""FastAPI application for Concomitant Pascal with rate limiting, pooled HTTP lifecycle & structured logging."""

import asyncio
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import hmac
import logging
import time
import uuid

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.clients.cima import extract_spanish_cn, lookup_cima_by_barcode
from app.clients.http_cache import close_http_client, init_http_client
from app.clients.rxnorm import search_rxnorm_suggestions
from app.config import settings
from app.data.conditions_es import (
    ADHERENCE_BARRIERS_ES,
    EMERGENCY_NUMBERS_BY_COUNTRY,
    INDICATION_CATALOG,
    OBSERVED_SYMPTOM_CATALOG,
    resolve_canonical_indications_for_drug,
)
from app.data.countries import BIOGEOGRAPHICAL_GROUP_LABELS_ES, COUNTRIES
from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG, GENE_PHENOTYPE_LABELS_ES, VALID_PHENOTYPES_BY_GENE
from app.data.ddi_curated import ingest_ddinter_csvs
from app.data.drugs_es import DRUG_BY_INN_EN, DRUG_CATALOG, ComboProduct, find_local_drug, search_local_drugs
from app.data.regimens import PRESET_REGIMENS
from app.data.supplements_catalog import get_product_category_label
from app.data.transversal_meta import get_transversal_meta
from app.db import (
    cache_stats,
    get_pilot_feedback_summary,
    get_top_unresolved_terms,
    init_db,
    record_pilot_feedback_anonymous,
    record_unresolved_term_anonymous,
)
from app.engine.analyzer import run_analysis, run_passive_adr_check
from app.engine.box_text_matcher import match_box_ocr_text
from app.engine.lab_guideline_engine import (
    get_guidelines_catalog_payload,
    get_lab_reference_catalog_payload,
)
from app.engine.monograph_engine import build_quick_monograph
from app.engine.pharmacological_graph import get_pharmacological_graph_state
from app.engine.posology_engine import build_posology_reference_for_drug
from app.engine.regimen_optimizer import run_regimen_optimization
from app.engine.rx_contract_exporter import build_pascal_rx_contract
from app.engine.vaccine_engine import build_standalone_vaccine_catalog
from app.i18n.catalog_i18n import (
    get_biogeog_label,
    get_country_display_name,
    get_phenotype_label,
    localize_admixture_note,
    localize_barrier,
    localize_indication,
    localize_observed_symptom,
    localize_preset_regimen,
)
from app.i18n.core import LANG_METADATA, PLANNED_LANGS, SUPPORTED_LANGS, normalize_lang
from app.i18n.drug_names import get_drug_display_name, localize_drug_class_or_role
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    BoxTextMatchRequest,
    BoxTextMatchResponse,
    DrugPosologyReference,
    DrugSearchItem,
    FullResolutionBundle,
    GraphAtlasResponse,
    GuidelineCatalogResponse,
    HospitalUnlockRequest,
    HospitalUnlockResponse,
    LabReferenceCatalogResponse,
    PassiveAdrAssessment,
    PassiveAdrCheckRequest,
    PilotFeedbackRequest,
    PresetRegimen,
    ProLicenseVerifyRequest,
    ProLicenseVerifyResponse,
    QuickMonographResponse,
    RegimenOptimizeRequest,
    RegimenOptimizeResponse,
    SuggestTermRequest,
    VaccineGuidancePayload,
)
from app.services.pro_license import verify_license_header, verify_pro_license_token

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("pascal.api")


class SlidingWindowRateLimiter:
    def __init__(self, max_keys: int = 5000) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._max_keys = max_keys

    def _evict_stale(self, cutoff: float) -> None:
        stale = [k for k, q in self._buckets.items() if not q or q[-1] < cutoff]
        for k in stale:
            del self._buckets[k]
        if len(self._buckets) > self._max_keys:
            # Drop oldest tracked keys to bound memory under high-cardinality traffic
            for k in list(self._buckets.keys())[: len(self._buckets) - self._max_keys]:
                del self._buckets[k]

    def check(self, key: str, limit: int, window_seconds: float = 60.0) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        if len(self._buckets) > self._max_keys:
            self._evict_stale(cutoff)
        bucket = self._buckets[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            retry_after = max(1, int(window_seconds - (now - bucket[0])))
            return False, retry_after
        bucket.append(now)
        return True, 0

    def reset(self) -> None:
        self._buckets.clear()


rate_limiter = SlidingWindowRateLimiter()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from app.data.mechanistic_tensor import get_mechanistic_tensor_index
    from app.data.wave_registry import load_registered_waves

    init_db()
    init_http_client()
    # Warm up deterministic graph & mechanistic tensors on boot (eliminates ~3.4s cold-start on first clinical query!)
    get_pharmacological_graph_state()
    get_mechanistic_tensor_index()
    # All 11 runtime hubs have already been hydrated at module import time; release raw Pydantic wave cache (~15-25 MB on 1 GB VPS)
    load_registered_waves.cache_clear()
    logger.info(
        "Pascal API v%s started (live_apis=%s, commercial_clean_cube=True)",
        settings.app_version,
        settings.enable_live_apis,
    )
    yield
    await close_http_client()
    logger.info("Pascal API shut down cleanly")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Plataforma de referencia bibliográfica farmacológica y flujo clínico (No-SaMD, 0 % PHI): "
        "farmacogenómica poblacional (CPIC CC0 / FDA PGx / AEMPS Biomarcadores MUH 16/2024), "
        "interacciones concomitantes con fenoconversión Capa 1×2 (FDA SPL / AEMPS CIMA SmPC / EMA EPAR) "
        "y farmacovigilancia estratificada por edad y país (OpenFDA FAERS)."
    ),
    docs_url="/docs" if settings.enable_docs else None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "If-None-Match",
        "X-Hospital-Access-Key",
        "X-Pascal-License",
        "X-Pascal-Opt-Ticket",
        "X-Pascal-Native-Shell",
    ],
    expose_headers=["ETag", "X-Pascal-Opt-Ticket"],
)


def _is_native_shell_request(request: Request) -> bool:
    """Detect Capacitor iOS/Android native shell traffic so ZERO server-side demand telemetry is written
    (Apple App Store 5.1.1 & Google Play Data Safety 'Data Not Collected' guarantee)."""
    if (request.headers.get("x-pascal-native-shell") or "").strip().lower() in ("1", "true", "yes"):
        return True
    origin = (request.headers.get("origin") or "").strip().lower()
    return origin in ("capacitor://localhost", "https://localhost")


@app.middleware("http")
async def request_context_and_security_headers(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    start = time.monotonic()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled exception req_id=%s path=%s", req_id, request.url.path)
        response = JSONResponse(
            status_code=500,
            content={
                "detail": "Error interno procesando la consulta farmacológica. Intenta nuevamente.",
                "request_id": req_id,
            },
        )
    elapsed_ms = int((time.monotonic() - start) * 1000)
    response.headers["X-Request-ID"] = req_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    logger.info("%s %s -> %s (%dms) req_id=%s", request.method, request.url.path, response.status_code, elapsed_ms, req_id)
    return response


def _client_ip(request: Request) -> str:
    cf_ip = (request.headers.get("CF-Connecting-IP") or "").strip()
    if cf_ip:
        return cf_ip
    real_ip = (request.headers.get("X-Real-IP") or "").strip()
    if real_ip:
        return real_ip
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"


def _effective_rate_limit(request: Request, base_limit: int, hospital_multiplier: int = 6) -> int:
    """Allow higher NAT-shared throughput for authenticated Pro/Institutional Ed25519 or Hospitalario sessions."""
    lic = verify_license_header(request.headers.get("x-pascal-license"))
    if lic is not None and lic.valid:
        return base_limit * (hospital_multiplier if lic.hospital_enabled else max(4, hospital_multiplier - 1))
    expected = (settings.hospital_access_code or "").strip()
    provided = (request.headers.get("x-hospital-access-key") or "").strip()
    if settings.allow_legacy_hospital_code and expected and provided and hmac.compare_digest(provided, expected):
        return base_limit * hospital_multiplier
    return base_limit


@app.get("/api/v1/health/live")
def health_live():
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version}


@app.get("/api/v1/health")
@app.get("/api/v1/health/ready")
def health_ready():
    try:
        storage = cache_stats()
    except Exception as exc:
        logger.error("Readiness DB check failed: %s", exc)
        return JSONResponse(status_code=503, content={"status": "degraded", "detail": "SQLite storage unavailable"})
    return {
        "status": "ok",
        "commercial_clean_cube": True,
        "ddinter_enabled": False,
        "ddinter_ready": False,
        "app": settings.app_name,
        "version": settings.app_version,
        "knowledge_last_reviewed_iso": settings.knowledge_last_reviewed_iso,
        "cube_mode_offline_first": not settings.enable_live_apis,
        "live_apis_enabled": settings.enable_live_apis,
        "cima_barcode_lookup_enabled": settings.enable_cima_barcode_lookup,
        "openfda_api_key_configured": bool(settings.openfda_api_key),
        "storage": storage,
    }


@app.get("/api/v1/cube/status")
def cube_status(request: Request):
    """Read-only status of the Curated Knowledge Cube & 0%-PHI anonymous unresolved demand queue."""
    if settings.admin_status_token:
        provided = request.headers.get("X-Pascal-Admin-Token", "").strip()
        if not provided or not hmac.compare_digest(provided, settings.admin_status_token):
            raise HTTPException(status_code=403, detail="Acceso restringido.")
    ok, retry_after = rate_limiter.check(f"cube_status:{_client_ip(request)}", 30)
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas consultas seguidas.",
            headers={"Retry-After": str(retry_after)},
        )
    storage = cache_stats()
    return {
        "status": "ok",
        "app_version": settings.app_version,
        "cube_mode_offline_first": not settings.enable_live_apis,
        "storage": storage,
        "top_unresolved_demand_anonymous": get_top_unresolved_terms(limit=20, min_hits=3),
        "pilot_feedback_summary_anonymous": get_pilot_feedback_summary(),
    }


@app.post("/api/v1/pilot/feedback")
def submit_pilot_feedback(request: Request, payload: PilotFeedbackRequest):
    """0%-PHI structured pilot feedback counter (strict enums + 1-5 rating, zero free text)."""
    ok, retry_after = rate_limiter.check(f"pilot_fb:{_client_ip(request)}", 15)
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiados envíos seguidos. Espera un minuto.",
            headers={"Retry-After": str(retry_after)},
        )
    record_pilot_feedback_anonymous(
        role=payload.role,
        country_iso2=payload.country_iso2,
        helpfulness=payload.helpfulness,
        category=payload.category,
    )
    return {
        "status": "received",
        "message_es": "Gracias por tu valoración anónima (0 % datos personales). Nos ayuda a mejorar Pascal durante el piloto.",
    }


@app.post("/api/v1/cube/suggest-term")
def suggest_missing_drug(request: Request, payload: SuggestTermRequest):
    """0%-PHI anonymous queue to suggest a missing medication or local brand for the next Cube refresh."""
    ok, retry_after = rate_limiter.check(f"suggest:{_client_ip(request)}", 20)
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas sugerencias seguidas. Espera un minuto e intenta nuevamente.",
            headers={"Retry-After": str(retry_after)},
        )
    record_unresolved_term_anonymous(payload.term)
    return {
        "status": "received",
        "message_es": "Gracias. Si el nombre corresponde a un medicamento válido (sin datos personales), se sumará de forma anónima a la lista para la próxima actualización curada del Cubo.",
    }


@app.get("/api/v1/countries")
def list_countries(
    lang: str = Query(default="es", max_length=12),
):
    resolved_lang = normalize_lang(lang)
    priority_regions = {"LATAM", "EUROPE"}
    items = sorted(
        COUNTRIES.values(),
        key=lambda c: (0 if c.region in priority_regions else 1, get_country_display_name(c.iso2, c.name_es, resolved_lang)),
    )
    return {
        "lang": resolved_lang,
        "supported_languages": list(SUPPORTED_LANGS),
        "planned_languages": list(PLANNED_LANGS),
        "languages_meta": LANG_METADATA,
        "countries": [
            {
                "iso2": c.iso2,
                "name_es": get_country_display_name(c.iso2, c.name_es, resolved_lang),
                "locale": c.locale,
                "region": c.region,
                "emergency_number_es": EMERGENCY_NUMBERS_BY_COUNTRY.get(c.iso2, "112 / 911"),
                "primary_biogeographical_group": c.primary_group,
                "primary_biogeographical_group_es": get_biogeog_label(
                    c.primary_group,
                    BIOGEOGRAPHICAL_GROUP_LABELS_ES.get(c.primary_group, c.primary_group),
                    resolved_lang,
                ),
                "secondary_groups": list(c.secondary_groups),
                "admixture_note_es": localize_admixture_note(
                    get_country_display_name(c.iso2, c.name_es, resolved_lang),
                    get_biogeog_label(
                        c.primary_group,
                        BIOGEOGRAPHICAL_GROUP_LABELS_ES.get(c.primary_group, c.primary_group),
                        resolved_lang,
                    ),
                    c.admixture_note_es,
                    resolved_lang,
                ),
            }
            for c in items
        ],
        "biogeographical_groups": [
            {"id": k, "label_es": get_biogeog_label(k, v, resolved_lang)}
            for k, v in BIOGEOGRAPHICAL_GROUP_LABELS_ES.items()
        ],
        "supported_genes": [
            {
                "gene": gene,
                "valid_phenotypes": [
                    {
                        "code": code,
                        "label_es": get_phenotype_label(
                            code,
                            GENE_PHENOTYPE_LABELS_ES.get(gene, {}).get(
                                code,
                                {
                                    "PM": "PM · Metabolizador Lento",
                                    "IM": "IM · Metabolizador Intermedio",
                                    "NM": "NM · Metabolizador Normal",
                                    "RM": "RM · Metabolizador Rápido",
                                    "UM": "UM · Metabolizador Ultrarrápido",
                                    "POS": "POS · Portador Positivo",
                                    "NEG": "NEG · No Portador",
                                    "HIGH": "HIGH · Alta Sensibilidad",
                                }.get(code, code),
                            ),
                            resolved_lang,
                            gene=gene,
                        ),
                    }
                    for code in codes
                ],
            }
            for gene, codes in VALID_PHENOTYPES_BY_GENE.items()
        ],
    }


@app.get("/api/v1/regimens", response_model=list[PresetRegimen])
def list_preset_regimens(lang: str = Query(default="es", max_length=12)):
    resolved_lang = normalize_lang(lang)
    return [localize_preset_regimen(p, resolved_lang) for p in PRESET_REGIMENS]


@app.get("/api/v1/catalog/context")
def get_catalog_context(lang: str = Query(default="es", max_length=12)):
    resolved_lang = normalize_lang(lang)
    return {
        "lang": resolved_lang,
        "indications": [
            {
                "code": spec.code,
                "plain_es": localize_indication(spec.code, spec.plain_es, spec.clinical_es, resolved_lang)[0],
                "clinical_es": localize_indication(spec.code, spec.plain_es, spec.clinical_es, resolved_lang)[1],
                "implies_duration": spec.implies_duration,
            }
            for spec in INDICATION_CATALOG.values()
        ],
        "observed_symptoms": [
            {
                "code": s.code,
                "label_es": localize_observed_symptom(s.code, s.label_es, s.caregiver_cue_es, resolved_lang)[0],
                "caregiver_cue_es": localize_observed_symptom(s.code, s.label_es, s.caregiver_cue_es, resolved_lang)[1],
                "default_urgency": s.default_urgency,
            }
            for s in OBSERVED_SYMPTOM_CATALOG
        ],
        "adherence_barriers": [
            {"code": k, "label_es": localize_barrier(k, v, resolved_lang)}
            for k, v in ADHERENCE_BARRIERS_ES.items()
        ],
        "emergency_numbers": EMERGENCY_NUMBERS_BY_COUNTRY,
    }


@app.get("/api/v1/drugs/search", response_model=list[DrugSearchItem])
async def search_drugs(
    request: Request,
    q: str = Query(default="", max_length=80),
    country_iso2: str = Query(default="CL", min_length=2, max_length=2),
    lang: str = Query(default="es", max_length=12),
    category: str = Query(default="all", pattern=r"^(all|medication|supplement)$"),
    limit: int = Query(default=10, ge=1, le=20),
    include_live: bool = Query(default=True),
):
    resolved_lang = normalize_lang(lang)
    ok, retry_after = rate_limiter.check(
        f"search:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_search_per_min, 5),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas búsquedas seguidas. Espera unos segundos e intenta nuevamente.",
            headers={"Retry-After": str(retry_after)},
        )

    local_hits = search_local_drugs(q, limit=limit, country_iso2=country_iso2, category=category)
    results: list[DrugSearchItem] = []
    seen_inns: set[str] = set()

    for obj, alias in local_hits:
        if isinstance(obj, ComboProduct):
            ing_names = [
                get_drug_display_name(i, DRUG_BY_INN_EN[i].inn_es, resolved_lang)
                for i in obj.ingredients_en
                if i in DRUG_BY_INN_EN
            ]
            first_drug = DRUG_BY_INN_EN.get(obj.ingredients_en[0]) if obj.ingredients_en else None
            first_meta = get_transversal_meta(obj.ingredients_en[0]) if obj.ingredients_en else None
            combo_prefix = {"es": "Combinación fija", "en": "Fixed-dose combination", "pt": "Combinação fixa"}[resolved_lang]
            combo_role = (
                f"{combo_prefix}: {' + '.join(ing_names)}"
                if resolved_lang != "es"
                else (
                    obj.note_es
                    or (
                        f"Combinación fija de {' + '.join(ing_names)}"
                        if len(ing_names) >= 2
                        else (first_meta.patient_role_es if first_meta else "Combinación fija")
                    )
                )
            )
            combo_indications: list[str] = []
            for ing_en in obj.ingredients_en:
                ing_drug = DRUG_BY_INN_EN.get(ing_en)
                ing_meta = get_transversal_meta(ing_en, ing_drug.therapeutic_class_es if ing_drug else "")
                for code in resolve_canonical_indications_for_drug(
                    ing_meta.default_indications if ing_meta else (),
                    atc_code=ing_drug.atc_code if ing_drug else None,
                    inn_en=ing_drug.inn_en if ing_drug else ing_en,
                ):
                    if code not in combo_indications:
                        combo_indications.append(code)
            results.append(
                DrugSearchItem(
                    inn_en=obj.brand_display.lower(),
                    inn_es=obj.brand_display,
                    rxcui=None,
                    therapeutic_class_es=f"{combo_prefix} ({' + '.join(ing_names)})",
                    patient_role_es=combo_role,
                    default_indications=combo_indications,
                    matched_alias=alias,
                    is_combo=True,
                    combo_ingredients_es=ing_names,
                    has_cpic_guideline=any(i in CURATED_CPIC_BY_DRUG for i in obj.ingredients_en),
                    source="local",
                )
            )
        else:
            seen_inns.add(obj.inn_en.lower())
            meta = get_transversal_meta(obj.inn_en, obj.therapeutic_class_es)
            from app.data.supplements_catalog import (
                get_dual_status_profile,
                is_rx_medication_input,
                resolve_effective_product_category,
            )

            dual_prof = get_dual_status_profile(obj.inn_en)
            is_explicit_rx = is_rx_medication_input(obj.inn_en, q, alias)
            eff_cat, eff_sub, is_dual, reg_note, rx_disp = resolve_effective_product_category(
                obj.inn_en, q, alias, lang=resolved_lang
            )

            def _build_rx_dual_item(matched_brand_lbl: str | None, preferred_val: str) -> DrugSearchItem:
                assert dual_prof is not None
                rx_title = {"es": dual_prof.rx_display_es, "en": dual_prof.rx_display_en, "pt": dual_prof.rx_display_pt}.get(
                    resolved_lang, dual_prof.rx_display_es
                )
                rx_note_loc = {"es": dual_prof.rx_note_es, "en": dual_prof.rx_note_en, "pt": dual_prof.rx_note_pt}.get(
                    resolved_lang, dual_prof.rx_note_es
                )
                rx_cls = localize_drug_class_or_role(obj.therapeutic_class_es, resolved_lang).replace(
                    "Suplemento", "Medicamento registrado"
                ).replace("suplemento", "medicamento registrado")
                rx_role = localize_drug_class_or_role(meta.patient_role_es, resolved_lang).replace(
                    "Suplemento", "Medicamento"
                ).replace("suplemento", "medicamento")
                return DrugSearchItem(
                    inn_en=obj.inn_en,
                    inn_es=rx_title,
                    rxcui=obj.rxcui,
                    product_category="medication",
                    supplement_subtype=None,
                    dual_regulatory_status=True,
                    regulatory_status_note_es=rx_note_loc,
                    preferred_add_value=preferred_val,
                    therapeutic_class_es=rx_cls,
                    patient_role_es=rx_role,
                    default_indications=resolve_canonical_indications_for_drug(
                        meta.default_indications,
                        atc_code=obj.atc_code,
                        inn_en=obj.inn_en,
                    ),
                    matched_alias=matched_brand_lbl,
                    has_cpic_guideline=obj.inn_en in CURATED_CPIC_BY_DRUG,
                    source="local",
                )

            if dual_prof is not None and (is_explicit_rx or category == "medication"):
                pref_brand = (
                    alias.title()
                    if alias and not alias.startswith("¿") and is_rx_medication_input(obj.inn_en, alias)
                    else (q.strip().title() if is_explicit_rx and q.strip() else dual_prof.primary_rx_brand)
                )
                results.append(_build_rx_dual_item(alias or dual_prof.primary_rx_brand, pref_brand))
            else:
                results.append(
                    DrugSearchItem(
                        inn_en=obj.inn_en,
                        inn_es=get_drug_display_name(obj.inn_en, obj.inn_es, resolved_lang),
                        rxcui=obj.rxcui,
                        product_category=eff_cat,  # type: ignore[arg-type]
                        supplement_subtype=eff_sub,  # type: ignore[arg-type]
                        dual_regulatory_status=is_dual,
                        regulatory_status_note_es=reg_note,
                        therapeutic_class_es=localize_drug_class_or_role(obj.therapeutic_class_es, resolved_lang),
                        patient_role_es=localize_drug_class_or_role(meta.patient_role_es, resolved_lang),
                        default_indications=resolve_canonical_indications_for_drug(
                        meta.default_indications,
                        atc_code=obj.atc_code,
                        inn_en=obj.inn_en,
                    ),
                        matched_alias=alias,
                        has_cpic_guideline=obj.inn_en in CURATED_CPIC_BY_DRUG,
                        source="local",
                    )
                )
                # When searching in 'all' for a dual-status substance by generic name (e.g. "melatonina"),
                # also surface the registered pharmaceutical formulation right below so the user can choose accurately!
                if dual_prof is not None and category == "all" and len(q.strip()) >= 3 and len(results) < limit:
                    results.append(
                        _build_rx_dual_item(
                            " / ".join(dual_prof.rx_examples_es[:2]),
                            dual_prof.primary_rx_brand,
                        )
                    )

    if include_live and settings.enable_live_apis and len(q.strip()) >= 3 and len(results) < limit:
        rx_hits = await search_rxnorm_suggestions(q, limit=limit - len(results), use_live=True)
        for hit in rx_hits:
            name_low = hit["name"].lower()
            if name_low not in seen_inns:
                seen_inns.add(name_low)
                results.append(
                    DrugSearchItem(
                        inn_en=name_low,
                        inn_es=hit["name"],
                        rxcui=hit["rxcui"],
                        therapeutic_class_es="Sugerencia RxNorm (cobertura parcial)",
                        has_cpic_guideline=name_low in CURATED_CPIC_BY_DRUG,
                        source="rxnorm_live",
                    )
                )

    return results[:limit]


@app.get("/api/v1/supplements")
def list_supplements_catalog(
    lang: str = Query(default="es", max_length=12),
):
    """Differentiated catalog of Supplements, Vitamins, Minerals & Herbal products (never mixed with Rx drugs)."""
    resolved_lang = normalize_lang(lang)
    from app.data.supplements_catalog import get_dual_status_profile

    supp_entries = [d for d in DRUG_CATALOG if d.product_category == "supplement"]
    items = [
        {
            "inn_en": d.inn_en,
            "display_name": get_drug_display_name(d.inn_en, d.inn_es, resolved_lang),
            "supplement_subtype": d.supplement_subtype or "nutraceutical",
            "category_label": get_product_category_label("supplement", d.supplement_subtype, resolved_lang),  # type: ignore[arg-type]
            "therapeutic_class": localize_drug_class_or_role(d.therapeutic_class_es, resolved_lang),
            "practical_tip": d.practical_tips_es[0] if d.practical_tips_es else "",
            "dual_regulatory_status": get_dual_status_profile(d.inn_en) is not None,
            "rx_brand_examples": list(get_dual_status_profile(d.inn_en).rx_examples_es) if get_dual_status_profile(d.inn_en) else [],
        }
        for d in supp_entries
    ]
    return {
        "lang": resolved_lang,
        "total": len(items),
        "disclaimer": {
            "es": "Los suplementos, vitaminas y plantas medicinales NO son medicamentos ni sustituyen tratamientos médicos, pero SÍ pueden causar interacciones o alterar exámenes de sangre.",
            "en": "Dietary supplements, vitamins, and herbal products are NOT medications and never replace medical treatments, yet they CAN cause real drug interactions or skew lab tests.",
            "pt": "Suplementos, vitaminas e fitoterápicos NÃO são medicamentos nem substituem tratamentos médicos, mas PODEM causar interações reais ou alterar exames de sangue.",
        }[resolved_lang],
        "items": items,
    }


@app.get("/api/v1/drugs/monograph", response_model=QuickMonographResponse)
def get_drug_quick_monograph(
    request: Request,
    q: str = Query(..., min_length=2, max_length=80),
    lang: str = Query(default="es", max_length=12),
    country_iso2: str = Query(default="CL", min_length=2, max_length=2),
):
    """Bibliographic 1-drug or 1-supplement quick reference card (Renal, Hepatic, Pregnancy, Lactation · No-SaMD)."""
    ok, retry_after = rate_limiter.check(
        f"search:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_search_per_min, 5),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas consultas seguidas. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    resolved_lang = normalize_lang(lang)
    monograph = build_quick_monograph(q, lang=resolved_lang, country_iso2=country_iso2)
    if monograph is None:
        if not _is_native_shell_request(request):
            record_unresolved_term_anonymous(q)
        raise HTTPException(
            status_code=404,
            detail="No encontramos una ficha rápida curada para ese principio activo o suplemento.",
        )
    return monograph


@app.post("/api/v1/drugs/match-box-text", response_model=BoxTextMatchResponse)
def match_medication_box_text(request: Request, payload: BoxTextMatchRequest):
    """Ephemeral 0%-PHI matcher for short text extracted locally via on-device box photo OCR (never receives images)."""
    ok, retry_after = rate_limiter.check(
        f"search:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_search_per_min, 5),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas consultas seguidas. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    return match_box_ocr_text(
        raw_text=payload.raw_text,
        country_iso2=payload.country_iso2,
        lang=normalize_lang(payload.lang),
        document_kind=payload.document_kind,
    )


@app.get("/api/v1/cima/barcode")
async def resolve_cima_barcode(
    request: Request,
    code: str = Query(..., min_length=6, max_length=80, description="Código DataMatrix GS1, EAN-13 (847000...) o Código Nacional español"),
):
    ok, retry_after = rate_limiter.check(
        f"search:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_search_per_min, 5),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas búsquedas por minuto. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    cn = extract_spanish_cn(code)
    if not cn:
        return {
            "found": False,
            "cn": None,
            "detail_es": "No se reconoció un Código Nacional español (6–7 dígitos o EAN-13 847000... / DataMatrix). Puedes escribir el principio activo manualmente.",
        }
    record, status = await lookup_cima_by_barcode(code, use_live=settings.enable_cima_barcode_lookup)
    if not record:
        return {
            "found": False,
            "cn": cn,
            "status": status,
            "detail_es": f"No se encontró el Código Nacional {cn} en CIMA AEMPS (o la API oficial no respondió). Puedes escribir el medicamento manualmente.",
        }
    # Log official unmapped CIMA active ingredients anonymously on web only (0% server persistence for native apps)
    if not _is_native_shell_request(request):
        for ing in record.get("active_ingredients_es") or []:
            if isinstance(ing, str) and ing.strip():
                hit, _ = find_local_drug(ing)
                if hit is None:
                    record_unresolved_term_anonymous(ing)
    return {"found": True, "status": status, **record}


def _is_hospital_access_granted(request: Request) -> bool:
    lic = verify_license_header(request.headers.get("x-pascal-license"))
    if lic is not None and lic.valid and lic.hospital_enabled:
        return True
    if not settings.allow_legacy_hospital_code:
        return False
    expected = (settings.hospital_access_code or "").strip()
    if not expected:
        return True
    provided = (request.headers.get("x-hospital-access-key") or "").strip()
    return bool(provided) and hmac.compare_digest(provided, expected)


@app.post("/api/v1/hospital/unlock", response_model=HospitalUnlockResponse)
def unlock_hospital_module(request: Request, payload: HospitalUnlockRequest):
    """Hospitalario unlock gate supporting BOTH signed Ed25519 institutional keys (`hosp: true`) and pilot passcode (0% PHI)."""
    ok, retry_after = rate_limiter.check(f"hospital_unlock:{_client_ip(request)}", 10)
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiados intentos de acceso. Espera un minuto e inténtalo de nuevo.",
            headers={"Retry-After": str(retry_after)},
        )
    provided = payload.code.strip()
    # Path 1: Institutional Ed25519 license key with hospital_enabled=True
    if provided.upper().startswith("PASCAL-PRO."):
        lic = verify_pro_license_token(provided)
        if lic.valid and lic.hospital_enabled:
            return HospitalUnlockResponse(
                unlocked=True,
                detail_es=f"Licencia institucional verificada ({lic.holder_hint or 'Hospitalario'} · hasta {lic.expires_at_iso}).",
            )
        if lic.valid and not lic.hospital_enabled:
            raise HTTPException(
                status_code=403,
                detail="Esta llave corresponde a Pascal Pro ambulatorio y no incluye el entorno Hospitalario 4-Ejes.",
            )
        raise HTTPException(
            status_code=403,
            detail=lic.detail_es or "Llave institucional inválida o vencida.",
        )

    # Path 2: Legacy pilot password fallback (e.g. GRECO)
    if not settings.allow_legacy_hospital_code:
        raise HTTPException(
            status_code=403,
            detail="El acceso por contraseña piloto está deshabilitado; ingresa una llave institucional PASCAL-PRO.",
        )
    expected = (settings.hospital_access_code or "").strip()
    if not expected:
        return HospitalUnlockResponse(unlocked=True, detail_es="Módulo Hospitalario disponible.")
    if not hmac.compare_digest(provided, expected):
        raise HTTPException(
            status_code=403,
            detail="Clave o licencia incorrecta. Verifica tu acceso del módulo Hospitalario.",
        )
    return HospitalUnlockResponse(
        unlocked=True,
        detail_es="Módulo Hospitalario desbloqueado para esta sesión.",
    )


@app.post("/api/v1/analyze", response_model=AnalyzeResponse)
async def analyze(request: Request, payload: AnalyzeRequest):
    if payload.profile.is_hospital_setting and not _is_hospital_access_granted(request):
        raise HTTPException(
            status_code=403,
            detail="El módulo Hospitalario está bloqueado temporalmente y requiere contraseña de acceso.",
        )
    ok, retry_after = rate_limiter.check(
        f"analyze:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_analyze_per_min, 6),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Has superado temporalmente el límite de consultas por minuto. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    return await run_analysis(payload, skip_telemetry=_is_native_shell_request(request))


@app.post("/api/v1/optimize-regimen", response_model=RegimenOptimizeResponse)
def optimize_regimen_endpoint(request: Request, payload: RegimenOptimizeRequest):
    """On-demand simulated replacement & conflict-graph optimizer (No-SaMD · 0% PHI · GRECO-gated in Hospitalario)."""
    if payload.profile.is_hospital_setting and not _is_hospital_access_granted(request):
        raise HTTPException(
            status_code=403,
            detail="El módulo Hospitalario está bloqueado temporalmente y requiere contraseña de acceso.",
        )
    ok, retry_after = rate_limiter.check(
        f"analyze:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_analyze_per_min, 6),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Has superado temporalmente el límite de consultas por minuto. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    return run_regimen_optimization(payload)


@app.post("/api/v1/optimize-regimen/verify-bundle", response_model=FullResolutionBundle)
def verify_optimizer_bundle_endpoint(request: Request, payload: RegimenOptimizeRequest):
    """Fast live verification of a clinician-customized problem-by-problem resolution bundle (<10 ms · No-SaMD · 0% PHI)."""
    if payload.profile.is_hospital_setting and not _is_hospital_access_granted(request):
        raise HTTPException(
            status_code=403,
            detail="El módulo Hospitalario está bloqueado temporalmente y requiere contraseña de acceso.",
        )
    ok, retry_after = rate_limiter.check(
        f"analyze:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_analyze_per_min, 6),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Has superado temporalmente el límite de consultas por minuto. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    from app.engine.regimen_optimizer import verify_custom_resolution_bundle

    return verify_custom_resolution_bundle(payload)


@app.post("/api/v1/passive-adr-check", response_model=PassiveAdrAssessment)
async def passive_adr_check(request: Request, payload: PassiveAdrCheckRequest):
    """Passive, opt-in free-text discomfort check (100% ephemeral in memory; never logs or persists user text)."""
    if payload.profile.is_hospital_setting and not _is_hospital_access_granted(request):
        raise HTTPException(
            status_code=403,
            detail="El módulo Hospitalario está bloqueado temporalmente y requiere contraseña de acceso.",
        )
    ok, retry_after = rate_limiter.check(
        f"analyze:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_analyze_per_min, 6),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Has superado temporalmente el límite de consultas por minuto. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    return await run_passive_adr_check(payload)


@app.get("/api/v1/guidelines", response_model=GuidelineCatalogResponse)
def list_clinical_guidelines(
    country_iso2: str = Query(default="CL", min_length=2, max_length=2),
    domain: str | None = Query(default=None, max_length=40),
    drugs: str | None = Query(
        default=None,
        max_length=1200,
        description="Optional comma-separated drug INNs, commercial brands, or FDC combos to filter guidelines (0% PHI).",
    ),
    include_local_delta: bool = Query(default=True),
    lang: str = Query(default="es", max_length=12),
):
    """Read-only international guidelines catalog + on-demand 34-country local deltas (ES/EN/PT, 0% PHI)."""
    return get_guidelines_catalog_payload(
        country_iso2=country_iso2,
        domain=domain,
        include_local_delta=include_local_delta,
        lang=normalize_lang(lang),
        drug_inns_csv=drugs,
    )


@app.get("/api/v1/labs/reference", response_model=LabReferenceCatalogResponse)
def list_lab_references(
    drugs: str | None = Query(
        default=None,
        max_length=1200,
        description="Optional comma-separated drug INNs, brands, or FDC combos (e.g. enalapril,Janumet,levothyroxine). Zero patient numeric values.",
    ),
    country_iso2: str = Query(default="CL", min_length=2, max_length=2),
    lang: str = Query(default="es", max_length=12),
):
    """Strictly No-SaMD dual-lens laboratory reference matrix & patient/caregiver 'Exam Day' literacy catalog (ES/EN/PT)."""
    return get_lab_reference_catalog_payload(
        drug_inns_csv=drugs,
        lang=normalize_lang(lang),
        country_iso2=country_iso2,
    )


@app.get("/api/v1/vaccines/catalog", response_model=VaccineGuidancePayload)
def list_vaccines_catalog(
    request: Request,
    country_iso2: str = Query(default="CL", min_length=2, max_length=2),
    age_band: str = Query(default="40-64", max_length=16),
    pediatric_sub_band: str | None = Query(default=None, max_length=16),
    pregnant: bool = Query(default=False),
    immunosuppressed: bool = Query(default=False),
    anticoagulated: bool = Query(default=False),
    latex_allergy: bool = Query(default=False),
    lang: str = Query(default="es", max_length=12),
):
    """Strictly No-SaMD 0%-PHI dual-lens vaccines schedule, drug safety, allergies & local program catalog."""
    ok, retry_after = rate_limiter.check(
        f"search:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_search_per_min, 5),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas consultas seguidas. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    return build_standalone_vaccine_catalog(
        country_iso2=country_iso2,
        age_band=age_band,
        pediatric_sub_band=pediatric_sub_band,
        pregnant=pregnant,
        immunosuppressed=immunosuppressed,
        anticoagulated=anticoagulated,
        latex_allergy=latex_allergy,
        lang=normalize_lang(lang),
    )


@app.get("/api/v1/graph/atlas", response_model=GraphAtlasResponse)
def get_pharmacological_graph_atlas(request: Request):
    """Read-only multilayer pharmacological graph atlas: therapeutic communities, specialty bridge drugs & gap audit (0% PHI, No-SaMD)."""
    ok, retry_after = rate_limiter.check(
        f"search:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_search_per_min, 5),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas consultas seguidas. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    return get_pharmacological_graph_state().atlas


@app.get("/api/v1/posology/reference", response_model=DrugPosologyReference)
def get_posology_reference_by_inn(
    request: Request,
    q: str = Query(..., min_length=2, max_length=80, description="Canonical drug name or alias (0% PHI)."),
    age_band: str = Query(default="40-64", max_length=16),
    renal_status: str = Query(default="normal", max_length=20),
    hepatic_status: str = Query(default="normal", max_length=20),
    pregnant: bool = Query(default=False),
    lactating: bool = Query(default=False),
    weight_kg: float | None = Query(default=None, ge=2.0, le=250.0),
    renal_context: str = Query(default="none", max_length=28),
    hepatic_child_pugh: str = Query(default="none", max_length=24),
    pediatric_sub_band: str | None = Query(default=None, max_length=24),
    is_frail_older_adult: bool = Query(default=False),
    active_inns: str = Query(default="", max_length=1200, description="Optional comma-separated active INNs for DDI cap folding."),
    lang: str = Query(default="es", max_length=12),
):
    """Read-only SmPC bibliographic posology reference & categorical ceilings (No-SaMD, 0% PHI)."""
    ok, retry_after = rate_limiter.check(
        f"search:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_search_per_min, 5),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas consultas seguidas. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    from app.schemas import NormalizedDrug, PatientProfileInput

    found = find_local_drug(q.strip())
    entry = found[0] if isinstance(found, tuple) else found
    if entry is None:
        if not _is_native_shell_request(request):
            record_unresolved_term_anonymous(q)
        raise HTTPException(
            status_code=404,
            detail="No se encontró el principio activo en el Cubo curado.",
        )
    valid_age = age_band if age_band in ("0-17", "18-39", "40-64", "65-79", "80+") else "40-64"
    valid_renal = renal_status if renal_status in ("unspecified", "normal", "moderate_ckd", "severe_ckd") else "normal"
    valid_hep = hepatic_status if hepatic_status in ("unspecified", "normal", "impaired") else "normal"
    valid_rctx = (
        renal_context
        if renal_context in ("none", "aki_unstable", "hemodialysis", "peritoneal_dialysis", "crrt", "arc_hyperfiltration")
        else "none"
    )
    valid_hcp = (
        hepatic_child_pugh
        if hepatic_child_pugh in ("none", "child_a", "child_b", "child_c", "acute_cholestatic")
        else "none"
    )
    valid_ped = (
        pediatric_sub_band
        if pediatric_sub_band in ("0-2", "3-5", "6-11", "12-17")
        else None
    )
    profile = PatientProfileInput(
        age_band=valid_age,  # type: ignore[arg-type]
        renal_status=valid_renal,  # type: ignore[arg-type]
        renal_context=valid_rctx,  # type: ignore[arg-type]
        hepatic_status=valid_hep,  # type: ignore[arg-type]
        hepatic_child_pugh=valid_hcp,  # type: ignore[arg-type]
        pediatric_sub_band=valid_ped,  # type: ignore[arg-type]
        is_frail_older_adult=is_frail_older_adult,
        pregnant=pregnant,
        lactating=lactating,
        weight_kg=weight_kg,
    )
    norm = NormalizedDrug(
        input_query=q.strip(),
        inn_en=entry.inn_en,
        inn_es=entry.inn_es,
        rxcui=entry.rxcui,
        atc_code=entry.atc_code,
        resolved=True,
        therapeutic_class_es=entry.therapeutic_class_es,
    )
    inns_set = {entry.inn_en}
    for tok in active_inns.split(","):
        clean_t = tok.strip().lower()
        if clean_t:
            inns_set.add(clean_t)
    return build_posology_reference_for_drug(norm, profile, inns_set, lang=normalize_lang(lang))


@app.get("/api/v1/rx-contract/snapshot")
def get_pascal_rx_contract_snapshot(
    request: Request,
    include_supplements: bool = Query(default=True, description="Include supplements/herbals in snapshot."),
    include_combos: bool = Query(default=True, description="Include canonical FDC combination entries."),
    include_supportive: bool = Query(
        default=True,
        description="Include isolated clinical_bridge_only hospital supportive entries (oxygen, crystalloids, blood products, PLEX) exclusively for Pascal Clínico.",
    ),
    include_atc_matrix: bool = Query(default=True, description="Include full Tier-2 ATC class safety matrix."),
):
    """Canonical Clean-Room PASCAL-Rx Contract Snapshot for Pascal Clínico sync (0% PHI, No-SaMD)."""
    ok, retry_after = rate_limiter.check(
        f"search:{_client_ip(request)}",
        _effective_rate_limit(request, settings.rate_limit_search_per_min, 5),
    )
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas consultas seguidas. Espera unos segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    contract = build_pascal_rx_contract(
        include_supplements=include_supplements,
        include_combos=include_combos,
        include_supportive=include_supportive,
        include_atc_matrix=include_atc_matrix,
    )
    etag = f'"{contract["snapshot"]["snapshot_sha256"]}"'
    if_none_match = (request.headers.get("if-none-match") or "").strip()
    if if_none_match in (etag, f"W/{etag}", contract["snapshot"]["snapshot_sha256"]):
        return Response(
            status_code=304,
            headers={
                "ETag": etag,
                "Cache-Control": "public, max-age=3600, stale-while-revalidate=86400",
            },
        )
    return JSONResponse(
        content=contract,
        headers={
            "ETag": etag,
            "Cache-Control": "public, max-age=3600, stale-while-revalidate=86400",
        },
    )


@app.post("/api/v1/license/verify", response_model=ProLicenseVerifyResponse)
async def verify_license(request: Request, payload: ProLicenseVerifyRequest):
    """Stateless Zero-PHI Ed25519 license verification for Pascal Pro Clínico (zero DB / zero PII)."""
    ok, retry_after = rate_limiter.check(f"license:{_client_ip(request)}", 20)
    if not ok:
        raise HTTPException(
            status_code=429,
            detail="Demasiados intentos de verificación de licencia. Espera un minuto.",
            headers={"Retry-After": str(retry_after)},
        )
    return verify_pro_license_token(payload.token)


# Mount Query & Action Cube v3.1 router (0% PHI, stateless RAM-only)
from app.cube_query_api import cube_router  # noqa: E402

app.include_router(cube_router)
