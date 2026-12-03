"""Mocked HTTP client, OpenFDA statistical/pediatric, CPIC, RxNorm, DDInter and security tests."""

from fastapi.testclient import TestClient
import httpx
import pytest

from app import config
from app.clients.cima import extract_spanish_cn, lookup_cima_by_barcode
from app.clients.cpic import _sanitize_postgrest_text
from app.clients.http_cache import close_http_client, init_http_client, make_cache_key
from app.clients.openfda import (
    _build_age_clause,
    _compute_ror_with_ci,
    escape_lucene_term,
    fetch_faers_profile,
    fetch_openfda_label,
)
from app.clients.rxnorm import lookup_ingredients_by_name
from app.data.ddi_curated import ingest_ddinter_csvs
from app.db import lookup_ddinter_pair
from app.engine.analyzer import run_analysis
from app.main import app, rate_limiter
from app.schemas import AnalyzeRequest, PatientProfileInput


def test_security_sanitizers_and_cache_key_excludes_api_key():
    # Lucene injection chars stripped
    assert escape_lucene_term('omeprazole" OR *:* \\') == "OMEPRAZOLE OR"
    # PostgREST wildcards and delimiters stripped
    assert _sanitize_postgrest_text("omeprazol*,%_(test)") == "omeprazoltest"
    # API key excluded from cache key hash
    k1 = make_cache_key("openfda", "https://api.fda.gov/drug/event.json", {"search": "x", "api_key": "secret1"})
    k2 = make_cache_key("openfda", "https://api.fda.gov/drug/event.json", {"search": "x", "api_key": "secret2"})
    assert k1 == k2


def test_pediatric_age_clause_and_2x2_ror_math():
    clause = _build_age_clause("0-17")
    assert "patientonsetageunit:801" in clause
    assert "patientonsetageunit:802" in clause
    assert "803 OR 804 OR 805" in clause
    assert "patientagegroup:(1 OR 2 OR 3 OR 4)" in clause

    ror, ci_lo, ci_hi = _compute_ror_with_ci(a=30, b=70, c=10, d=90)
    assert ror is not None and ror > 3.0
    assert ci_lo is not None and ci_lo > 1.0
    assert ci_hi is not None and ci_hi > ror


@pytest.mark.asyncio
async def test_mocked_openfda_rx_label_and_faers_patient_safe_filtering():
    def handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if "/drug/label.json" in url_str:
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "effective_time": "20240101",
                            "openfda": {
                                "product_type": ["HUMAN OTC DRUG"],
                                "substance_name": ["OMEPRAZOLE"],
                            },
                        },
                        {
                            "effective_time": "20250601",
                            "openfda": {
                                "product_type": ["HUMAN PRESCRIPTION DRUG"],
                                "substance_name": ["OMEPRAZOLE"],
                            },
                            "boxed_warning": ["Simulated Boxed Warning"],
                            "drug_interactions": ["Clopidogrel CYP2C19 interaction"],
                            "pregnancy": ["Raw English FDA pregnancy section"],
                        },
                    ]
                },
            )
        if "/drug/event.json" in url_str:
            if "count=" in url_str:
                return httpx.Response(
                    200,
                    json={
                        "results": [
                            {"term": "DEATH", "count": 15},
                            {"term": "SEPTIC SHOCK", "count": 12},
                            {"term": "DIARRHOEA", "count": 20},
                            {"term": "HEADACHE", "count": 10},
                        ]
                    },
                )
            return httpx.Response(200, json={"meta": {"results": {"total": 100}}})
        return httpx.Response(404)

    await close_http_client()
    init_http_client(transport=httpx.MockTransport(handler))
    try:
        label, st_lbl = await fetch_openfda_label("omeprazole", use_live=True)
        assert st_lbl == "live"
        assert label is not None
        # MUST pick the HUMAN PRESCRIPTION DRUG SPL, NOT the OTC one!
        assert label["boxed_warning_present"] is True
        assert "Clopidogrel" in (label["drug_interactions_excerpt"] or "")

        faers, st_faers = await fetch_faers_profile("omeprazole", "65-79", "CL", use_live=True)
        assert st_faers == "live"
        assert faers is not None
        by_term = {r["term_meddra"]: r for r in faers["top_reactions"]}
        assert by_term["DEATH"]["patient_safe_display"] is False
        assert by_term["SEPTIC SHOCK"]["patient_safe_display"] is False
        assert by_term["DIARRHOEA"]["patient_safe_display"] is True
        assert faers["foreign_reporting_bias_note_es"] is not None
    finally:
        await close_http_client()


@pytest.mark.asyncio
async def test_mocked_rxnorm_multi_ingredient_combo_expansion():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/rxcui.json"):
            return httpx.Response(200, json={"idGroup": {"rxnormId": ["2587899"]}})
        if path.endswith("/properties.json"):
            return httpx.Response(200, json={"properties": {"tty": "BPCK", "name": "Paxlovid"}})
        if path.endswith("/related.json"):
            return httpx.Response(
                200,
                json={
                    "relatedGroup": {
                        "conceptGroup": [
                            {
                                "conceptProperties": [
                                    {"rxcui": "2587892", "name": "nirmatrelvir"},
                                    {"rxcui": "85762", "name": "ritonavir"},
                                ]
                            }
                        ]
                    }
                },
            )
        if "/rxclass/" in path:
            return httpx.Response(200, json={"rxclassDrugInfoList": {"rxclassDrugInfo": []}})
        return httpx.Response(404)

    await close_http_client()
    init_http_client(transport=httpx.MockTransport(handler))
    try:
        ings, status = await lookup_ingredients_by_name("Paxlovid", use_live=True)
        assert status == "live"
        assert {i["inn_en"] for i in ings} == {"nirmatrelvir", "ritonavir"}
    finally:
        await close_http_client()


@pytest.mark.asyncio
async def test_server_kill_switch_cannot_be_bypassed_by_client(monkeypatch):
    monkeypatch.setattr(config.settings, "enable_live_apis", False)
    req = AnalyzeRequest(
        medications=["Omeprazol"],
        profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        use_live_apis=True,  # Client attempts bypass!
    )
    res = await run_analysis(req)
    assert all(sh.status in ("offline", "curated_only") for sh in res.source_health)


def test_rate_limiter_enforces_429(monkeypatch):
    monkeypatch.setattr(config.settings, "rate_limit_search_per_min", 2)
    rate_limiter.reset()
    with TestClient(app) as client:
        assert client.get("/api/v1/drugs/search", params={"q": "omep", "include_live": False}).status_code == 200
        assert client.get("/api/v1/drugs/search", params={"q": "omep", "include_live": False}).status_code == 200
        r3 = client.get("/api/v1/drugs/search", params={"q": "omep", "include_live": False})
        assert r3.status_code == 429
        assert r3.headers.get("Retry-After")


def test_ddinter_importer_keeps_id_pairing_and_max_severity(tmp_path):
    csv_file = tmp_path / "ddinter_sample.csv"
    csv_file.write_text(
        "DDInterID_A,Drug_A,DDInterID_B,Drug_B,Level\n"
        "ID_Z,Zolpidem,ID_A,Alprazolam,Major\n"
        "ID_A,Alprazolam,ID_Z,Zolpidem,Minor\n",
        encoding="utf-8",
    )
    count = ingest_ddinter_csvs(csv_dir=tmp_path)
    assert count == 1
    hit = lookup_ddinter_pair("zolpidem", "alprazolam")
    assert hit is not None
    # Max severity MUST NOT be overwritten by Minor, and IDs MUST stay matched to alphabetical drugs!
    assert hit["severity"] == "major"
    assert hit["ddinter_id_a"] == "ID_A"
    assert hit["ddinter_id_b"] == "ID_Z"


@pytest.mark.asyncio
async def test_cima_barcode_parser_mocked_lookup_and_openfda_same_geo_comparator():
    # 1. Spanish CN extraction from GS1 DataMatrix, EAN-13, 6-digit CN, and invalid code
    assert extract_spanish_cn("01084700065432191726123110ABC") == "654321"
    assert extract_spanish_cn("8470007123454") == "712345"
    assert extract_spanish_cn("654321") == "654321"
    assert extract_spanish_cn("123") is None

    captured_faers_searches: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if "/cima/rest/medicamento" in url_str:
            return httpx.Response(
                200,
                json={
                    "nregistro": "12345",
                    "nombre": "SINTROM 4 mg COMPRIMIDOS",
                    "dosis": "4 mg",
                    "pactivos": "ACENOCUMAROL",
                    "principiosActivos": [{"nombre": "ACENOCUMAROL"}],
                    "psum": True,
                    "conduc": False,
                    "triangulo": False,
                    "receta": True,
                    "docs": [
                        {"tipo": 1, "urlHtml": "https://cima.aemps.es/cima/dochtml/ft/12345/FT_12345.html"},
                        {"tipo": 2, "urlHtml": "https://cima.aemps.es/cima/dochtml/p/12345/P_12345.html"},
                    ],
                },
            )
        if "/drug/event.json" in url_str:
            search = request.url.params.get("search", "")
            captured_faers_searches.append(search)
            if "count=" in url_str:
                return httpx.Response(
                    200,
                    json={
                        "results": [
                            {"term": "HAEMORRHAGE", "count": 25},
                            {"term": "EPISTAXIS", "count": 15},
                        ]
                    },
                )
            # Return 120 reports so country_iso2="ES" meets min_scope_reports=50
            return httpx.Response(200, json={"meta": {"results": {"total": 120}}})
        return httpx.Response(404)

    await close_http_client()
    init_http_client(transport=httpx.MockTransport(handler))
    try:
        # 2. Mocked AEMPS CIMA barcode lookup
        cima_med, cima_status = await lookup_cima_by_barcode("01084700065432191726123110ABC", use_live=True)
        assert cima_status == "live"
        assert cima_med is not None
        assert cima_med["cn"] == "654321"
        assert cima_med["product_name"] == "SINTROM 4 mg COMPRIMIDOS"
        assert cima_med["active_ingredients_es"] == ["ACENOCUMAROL"]
        assert cima_med["has_supply_shortage"] is True
        assert "P_12345.html" in (cima_med["prospecto_url"] or "")

        # 3. OpenFDA v0.5.0 geographic scope fix: when ES meets min_scope_reports, comparator MUST also keep occurcountry:"ES"
        faers, faers_status = await fetch_faers_profile(
            "acenocoumarol",
            age_band="65-79",
            country_iso2="ES",
            use_live=True,
        )
        assert faers_status == "live"
        assert faers is not None
        assert faers["scope_used"] == "country"
        comparator_queries = [q for q in captured_faers_searches if "NOT (" in q]
        assert comparator_queries, "Expected a disjoint age comparator query"
        assert any("occurcountry:ES" in q for q in comparator_queries)
    finally:
        await close_http_client()

