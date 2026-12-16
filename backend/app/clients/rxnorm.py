"""Live RxNav / RxNorm client with Spanish stem cleanup, rxcui validation & ALL-ingredient combo expansion."""

import re
from typing import Any

from app.clients.http_cache import FetchStatus, cached_get_json
from app.config import settings


_SPANISH_SALT_PREFIXES = re.compile(
    r"^(?:clorhidrato|maleato|tartrato|mesilato|besilato|succinato|fumarato|sodio|potasio|calcio)\s+de\s+",
    re.IGNORECASE,
)


def _prepare_rxnorm_term(raw: str) -> str:
    replacements = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN")
    clean = raw.strip().translate(replacements)
    clean = re.sub(r"\b\d+(?:[.,]\d+)?\s*(?:mg|mcg|ug|g|ml|ui)\b", " ", clean, flags=re.IGNORECASE)
    clean = _SPANISH_SALT_PREFIXES.sub("", clean)
    clean = " ".join(clean.split())
    return clean


def _spanish_to_english_inn_guess(term: str) -> str | None:
    low = term.lower().strip()
    if " " in low or len(low) < 5:
        return None
    if low.endswith("ina"):
        return low[:-1] + "e"
    if low.endswith("zol"):
        return low + "e"
    if low.endswith("mab") or low.endswith("nib") or low.endswith("pril") or low.endswith("sartan"):
        return low
    if low.endswith("oico") or low.endswith("ico"):
        return None
    if low.endswith("ano"):
        return low[:-1] + "e"
    return None


async def lookup_ingredients_by_name(
    name: str,
    use_live: bool = True,
) -> tuple[list[dict[str, Any]], FetchStatus]:
    """Resolve a drug or multi-ingredient product via RxNav, expanding ALL active ingredients (tty=IN)."""
    clean = _prepare_rxnorm_term(name)
    if not clean:
        return [], "not_found"

    rxcui: str | None = None
    matched_name: str | None = None
    last_status: FetchStatus = "not_found"

    candidates_to_try = [clean]
    guess = _spanish_to_english_inn_guess(clean)
    if guess and guess != clean.lower():
        candidates_to_try.append(guess)

    # 1. Exact/normalized RxNorm lookup
    for term in candidates_to_try:
        data, status = await cached_get_json(
            source="rxnorm",
            url=f"{settings.rxnav_base_url}/rxcui.json",
            params={"name": term, "search": 2},
            ttl_seconds=settings.cache_ttl_rxnorm_seconds,
            use_live=use_live,
        )
        last_status = status
        if isinstance(data, dict):
            ids = data.get("idGroup", {}).get("rxnormId") or []
            if ids and str(ids[0]).isdigit():
                rxcui = str(ids[0])
                break

    # 2. Approximate match fallback (raised strict threshold >= 70 to prevent false-positive matches)
    if not rxcui:
        approx, status = await cached_get_json(
            source="rxnorm",
            url=f"{settings.rxnav_base_url}/approximateTerm.json",
            params={"term": candidates_to_try[-1], "maxEntries": 3},
            ttl_seconds=settings.cache_ttl_rxnorm_seconds,
            use_live=use_live,
        )
        last_status = status
        if isinstance(approx, dict):
            cands = approx.get("approximateGroup", {}).get("candidate") or []
            for cand in cands:
                cid = str(cand.get("rxcui") or "")
                score = int(float(cand.get("score") or 0))
                if cid.isdigit() and score >= 70:
                    rxcui = cid
                    matched_name = cand.get("name")
                    break

    if not rxcui or not rxcui.isdigit():
        return [], last_status

    # 3. Inspect properties & expand ALL active ingredients (IN) for MIN/SBD/SCD/BPCK/GPCK!
    props, prop_status = await cached_get_json(
        source="rxnorm",
        url=f"{settings.rxnav_base_url}/rxcui/{rxcui}/properties.json",
        ttl_seconds=settings.cache_ttl_rxnorm_seconds,
        use_live=use_live,
    )
    tty = ""
    prop_name = matched_name or clean
    if isinstance(props, dict) and props.get("properties"):
        tty = str(props["properties"].get("tty") or "")
        if props["properties"].get("name"):
            prop_name = str(props["properties"]["name"])

    ingredients: list[dict[str, str]] = []
    if tty == "IN":
        ingredients.append({"rxcui": rxcui, "inn_en": prop_name.lower()})
    else:
        rel, _ = await cached_get_json(
            source="rxnorm",
            url=f"{settings.rxnav_base_url}/rxcui/{rxcui}/related.json",
            params={"tty": "IN"},
            ttl_seconds=settings.cache_ttl_rxnorm_seconds,
            use_live=use_live,
        )
        if isinstance(rel, dict):
            groups = rel.get("relatedGroup", {}).get("conceptGroup") or []
            seen_ids: set[str] = set()
            for grp in groups:
                for concept in grp.get("conceptProperties") or []:
                    cid = str(concept.get("rxcui") or "")
                    cname = str(concept.get("name") or "").strip()
                    if cid.isdigit() and cname and cid not in seen_ids:
                        seen_ids.add(cid)
                        ingredients.append({"rxcui": cid, "inn_en": cname.lower()})

    if not ingredients:
        ingredients.append({"rxcui": rxcui, "inn_en": prop_name.lower()})

    # 4. Enrich each resolved ingredient with ATC code via RxClass
    enriched: list[dict[str, Any]] = []
    for ing in ingredients:
        cid = ing["rxcui"]
        atc_code: str | None = None
        if cid.isdigit():
            rxclass, _ = await cached_get_json(
                source="rxnorm",
                url=f"{settings.rxnav_base_url}/rxclass/class/byRxcui.json",
                params={"rxcui": cid, "relaSource": "ATC"},
                ttl_seconds=settings.cache_ttl_rxnorm_seconds,
                use_live=use_live,
            )
            if isinstance(rxclass, dict):
                items = rxclass.get("rxclassDrugInfoList", {}).get("rxclassDrugInfo") or []
                if items:
                    atc_code = items[0].get("rxclassMinConceptItem", {}).get("classId")
        enriched.append({**ing, "atc_code": atc_code})

    final_status: FetchStatus = "cache" if (last_status == "cache" and prop_status == "cache") else "live"
    return enriched, final_status


async def search_rxnorm_suggestions(query: str, limit: int = 5, use_live: bool = True) -> list[dict[str, str]]:
    """Autocomplete fallback using RxNorm approximateTerm with strict score threshold."""
    clean = _prepare_rxnorm_term(query)
    if len(clean) < 3:
        return []
    data, _ = await cached_get_json(
        source="rxnorm",
        url=f"{settings.rxnav_base_url}/approximateTerm.json",
        params={"term": clean, "maxEntries": limit * 2},
        ttl_seconds=min(settings.cache_ttl_rxnorm_seconds, 86400),
        use_live=use_live,
    )
    if not isinstance(data, dict):
        return []
    candidates = data.get("approximateGroup", {}).get("candidate") or []
    results: list[dict[str, str]] = []
    seen: set[str] = set()
    for cand in candidates:
        name = (cand.get("name") or "").strip()
        rxcui = str(cand.get("rxcui") or "")
        score = int(cand.get("score", 0))
        if score >= 60 and name and rxcui.isdigit() and len(name) <= 55 and name.lower() not in seen:
            seen.add(name.lower())
            results.append({"name": name, "rxcui": rxcui})
            if len(results) >= limit:
                break
    return results
