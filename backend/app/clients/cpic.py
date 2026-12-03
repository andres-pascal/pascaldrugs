"""Live CPIC PostgREST API client (https://api.cpicpgx.org/v1/) with sanitized filters & embedded guidelines."""

import re
from typing import Any

from app.clients.http_cache import FetchStatus, cached_get_json
from app.config import settings


_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9:_-]{1,40}$")


def _sanitize_postgrest_text(value: str) -> str:
    """Strip PostgREST wildcards and filter syntax delimiters to prevent filter injection."""
    cleaned = re.sub(r"[*%_,.()\"'\\]", "", value.strip())
    return " ".join(cleaned.split())[:60]


async def fetch_cpic_drug(
    inn_en: str,
    rxcui: str | None = None,
    use_live: bool = True,
) -> tuple[dict[str, Any] | None, FetchStatus]:
    """Look up a drug record in CPIC by strict RxNorm ID or sanitized generic name."""
    if rxcui and rxcui.isdigit():
        data, status = await cached_get_json(
            source="cpic",
            url=f"{settings.cpic_base_url}/drug",
            params={"rxnormid": f"eq.{rxcui}", "select": "drugid,name,rxnormid,atcid,guidelineid"},
            ttl_seconds=settings.cache_ttl_cpic_seconds,
            use_live=use_live,
        )
        if isinstance(data, list) and data:
            return data[0], status
        if status in ("rate_limited", "timeout", "error", "offline"):
            return None, status

    safe_name = _sanitize_postgrest_text(inn_en)
    if not safe_name:
        return None, "not_found"

    data, status = await cached_get_json(
        source="cpic",
        url=f"{settings.cpic_base_url}/drug",
        params={"name": f"ilike.{safe_name}", "select": "drugid,name,rxnormid,atcid,guidelineid"},
        ttl_seconds=settings.cache_ttl_cpic_seconds,
        use_live=use_live,
    )
    if isinstance(data, list):
        if data:
            return data[0], status
        return None, status  # HTTP 200 [] -> genuinely no CPIC drug, NOT an outage!
    return None, status


async def fetch_cpic_pairs(
    inn_en: str,
    rxcui: str | None = None,
    use_live: bool = True,
) -> tuple[list[dict[str, Any]], FetchStatus]:
    """Fetch gene-drug pairs with embedded guideline metadata (eliminating N+1 HTTP queries)."""
    drug, status = await fetch_cpic_drug(inn_en, rxcui=rxcui, use_live=use_live)
    if not drug:
        return [], status

    drug_id = str(drug.get("drugid") or "")
    if not drug_id or not _SAFE_ID_RE.match(drug_id):
        return [], status

    # Single embedded PostgREST request joining guideline(id,name,url)
    pairs, pair_status = await cached_get_json(
        source="cpic",
        url=f"{settings.cpic_base_url}/pair",
        params={
            "drugid": f"eq.{drug_id}",
            "select": "pairid,genesymbol,drugid,cpiclevel,pgxtesting,guidelineid,usedforrecommendation,guideline(id,name,url)",
        },
        ttl_seconds=settings.cache_ttl_cpic_seconds,
        use_live=use_live,
    )
    if not isinstance(pairs, list):
        return [], pair_status

    enriched: list[dict[str, Any]] = []
    for pair in pairs:
        level = (pair.get("cpiclevel") or "").upper()
        if level not in {"A", "A/B", "B"}:
            continue
        guideline_info = pair.get("guideline") or {}
        if isinstance(guideline_info, list):
            guideline_info = guideline_info[0] if guideline_info else {}
        url = guideline_info.get("url")
        if url and not str(url).startswith(("https://", "http://")):
            url = None
        enriched.append(
            {
                **pair,
                "drug_name": drug.get("name", inn_en),
                "guideline_name": guideline_info.get("name"),
                "guideline_url": url,
            }
        )
    return enriched, pair_status


async def fetch_cpic_recommendations(
    drug_id: str,
    pediatric: bool = False,
    use_live: bool = True,
) -> list[dict[str, Any]]:
    """Fetch actionable clinical recommendations from CPIC /recommendation filtered by population & classification."""
    if not drug_id or not _SAFE_ID_RE.match(drug_id):
        return []
    data, _ = await cached_get_json(
        source="cpic",
        url=f"{settings.cpic_base_url}/recommendation",
        params={
            "drugid": f"eq.{drug_id}",
            "classification": "neq.No Recommendation",
            "select": "phenotypes,implications,drugrecommendation,classification,population,comments",
            "limit": 100,
        },
        ttl_seconds=settings.cache_ttl_cpic_seconds,
        use_live=use_live,
    )
    if not isinstance(data, list):
        return []

    # Filter pediatric vs adult/general recommendations cleanly
    preferred: list[dict[str, Any]] = []
    general: list[dict[str, Any]] = []
    for rec in data:
        pop = str(rec.get("population") or "general").lower()
        if pediatric and "pediatric" in pop:
            preferred.append(rec)
        elif not pediatric and "pediatric" not in pop:
            preferred.append(rec)
        elif pop in ("general", "", "none"):
            general.append(rec)

    return preferred or general or data
