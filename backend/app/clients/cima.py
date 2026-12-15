"""Official Spanish AEMPS CIMA REST API client (free, no API key): leaflets, supply shortages & GS1 DataMatrix/CN barcode lookup."""

from __future__ import annotations

import re
from typing import Any

from app.clients.http_cache import FetchStatus, cached_get_json
from app.config import settings


def extract_spanish_cn(raw_code: str) -> str | None:
    """Extract 6-digit Spanish Código Nacional (CN) from GS1 DataMatrix, EAN-13 (847000...), or direct CN input."""
    cleaned = re.sub(r"[^0-9A-Za-z]", "", raw_code.strip())
    if not cleaned:
        return None

    # 1. GS1 DataMatrix starting with AI (01) + 14-digit GTIN (e.g. 010847000654321X...)
    m_gs1 = re.search(r"010?(847000(\d{6})\d)", cleaned)
    if m_gs1:
        return m_gs1.group(2)

    # 2. Direct Spanish pharmaceutical EAN-13 (847000 + 6 digits CN + 1 check digit)
    m_ean = re.search(r"847000(\d{6})\d?", cleaned)
    if m_ean:
        return m_ean.group(1)

    # 3. Direct 6-digit or 7-digit CN (7th digit is check digit, strip it)
    digits_only = re.sub(r"\D", "", raw_code)
    if len(digits_only) == 6:
        return digits_only
    if len(digits_only) == 7:
        return digits_only[:6]

    return None


def _parse_cima_med_record(med: dict[str, Any]) -> dict[str, Any]:
    docs = med.get("docs") or []
    prospecto_url: str | None = None
    ficha_tecnica_url: str | None = None
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        doc_type = doc.get("tipo")
        url_html = doc.get("urlHtml") or doc.get("url")
        if doc_type == 2 and not prospecto_url:
            prospecto_url = url_html
        elif doc_type == 1 and not ficha_tecnica_url:
            ficha_tecnica_url = url_html

    nregistro = str(med.get("nregistro") or "").strip() or None
    if nregistro and not prospecto_url:
        prospecto_url = f"https://cima.aemps.es/cima/dochtml/p/{nregistro}/P_{nregistro}.html"
    if nregistro and not ficha_tecnica_url:
        ficha_tecnica_url = f"https://cima.aemps.es/cima/dochtml/ft/{nregistro}/FT_{nregistro}.html"

    # Extract active ingredients (vtm / pactivos / principiosActivos)
    ingredients: list[str] = []
    raw_pa = med.get("principiosActivos")
    if isinstance(raw_pa, list):
        for pa in raw_pa:
            if isinstance(pa, dict) and pa.get("nombre"):
                ingredients.append(str(pa["nombre"]).strip())
    elif isinstance(med.get("pactivos"), str) and med["pactivos"].strip():
        ingredients = [x.strip() for x in med["pactivos"].split(",") if x.strip()]

    # Excipients of mandatory declaration (if returned by /medicamento detail endpoint)
    excipients: list[str] = []
    raw_exc = med.get("excipientes")
    if isinstance(raw_exc, list):
        for ex in raw_exc:
            if isinstance(ex, dict) and ex.get("nombre"):
                excipients.append(str(ex["nombre"]).strip())

    return {
        "nregistro": nregistro,
        "product_name": str(med.get("nombre") or "").strip(),
        "active_ingredients_es": ingredients,
        "dose_text": str(med.get("dosis") or "").strip() or None,
        "prospecto_url": prospecto_url,
        "ficha_tecnica_url": ficha_tecnica_url,
        "has_supply_shortage": bool(med.get("psum")),
        "driving_warning": bool(med.get("conduc")),
        "additional_monitoring_triangle": bool(med.get("triangulo")),
        "requires_prescription": bool(med.get("receta")),
        "excipients_es": excipients[:10],
    }


async def fetch_cima_drug_reference(
    inn_es: str,
    use_live: bool = True,
) -> tuple[dict[str, Any] | None, FetchStatus]:
    """Fetch official AEMPS CIMA Spanish leaflet, SmPC & real-time supply-shortage status for an INN."""
    # Strip parenthetical brand/synonym qualifiers (e.g. "Ácido acetilsalicílico (Aspirina)" -> "Ácido acetilsalicílico")
    base_name = re.sub(r"\s*\([^)]*\)", " ", inn_es.strip())
    base_name = base_name.split("/")[0].strip()
    clean = re.sub(r"[^A-Za-zÁÉÍÓÚáéíóúÑñ0-9\s\-]", " ", base_name)
    clean = " ".join(clean.split())[:60]
    if not clean:
        return None, "not_found"

    data, status = await cached_get_json(
        source="cima_aemps",
        url=f"{settings.cima_base_url}/medicamentos",
        params={"practiv1": clean, "comerc": 1, "pagina": 1},
        ttl_seconds=settings.cache_ttl_cima_seconds,
        use_live=use_live,
    )
    if not isinstance(data, dict):
        return None, status
    results = data.get("resultados") or []
    if not results:
        return None, "not_found"

    # Prefer mono-ingredient commercialized product (no comma in pactivos) when available
    chosen = next(
        (r for r in results if isinstance(r, dict) and "," not in str(r.get("pactivos") or "")),
        results[0],
    )
    if not isinstance(chosen, dict):
        return None, "not_found"

    parsed = _parse_cima_med_record(chosen)
    # Check if ANY commercialized presentation of this active ingredient has supply shortage flag
    shortage_any = any(bool(r.get("psum")) for r in results[:8] if isinstance(r, dict))
    parsed["has_supply_shortage"] = parsed["has_supply_shortage"] or shortage_any
    return parsed, status


async def lookup_cima_by_barcode(
    raw_code: str,
    use_live: bool = True,
) -> tuple[dict[str, Any] | None, FetchStatus]:
    """Resolve a Spanish DataMatrix GS1 / EAN-13 (847000...) / 6-digit CN via AEMPS CIMA."""
    cn = extract_spanish_cn(raw_code)
    if not cn:
        return None, "not_found"

    data, status = await cached_get_json(
        source="cima_aemps_cn",
        url=f"{settings.cima_base_url}/medicamento",
        params={"cn": cn},
        ttl_seconds=settings.cache_ttl_cima_seconds,
        use_live=use_live,
    )
    if not isinstance(data, dict) or not data.get("nombre"):
        return None, status

    parsed = _parse_cima_med_record(data)
    parsed["cn"] = cn
    return parsed, status


_CIMA_GENERIC_TOKENS = frozenset(
    {
        "EFG", "CINFA", "NORMON", "STADA", "TEVA", "SANDOZ", "KERN", "PHARMA", "PENSA",
        "MYLAN", "VIATRIS", "RATIOPHARM", "ALTER", "ARISTO", "QUALIGEN", "TARBIS",
        "ACCORD", "KRKA", "APOTEX", "AUROBINDO", "AUROVITAS", "COMBK", "COMBIX",
        "MABO", "BEXAL", "SUN", "ALMUS", "DAVUR", "LAREQ", "PHARMACIA", "DR", "REDDYS",
    }
)


async def fetch_cima_batch_metadata_by_atc(
    atc_code: str | None = None,
    inn_es_hint: str | None = None,
    use_live: bool = True,
) -> tuple[dict[str, Any] | None, FetchStatus]:
    """Offline Wave-CLI curation helper: query AEMPS CIMA by WHO ATC-7 (preferred) or Spanish INN.

    Returns official Spanish INN, up to 6 real Spanish commercial brand roots (excluding EFG generics),
    route/form hints (topical/local vs oral ER/gastroresistant), driving/triangle flags & SmPC URL.
    """
    params: dict[str, Any] | None = None
    if atc_code and re.fullmatch(r"[A-Z][0-9]{2}[A-Z]{2}[0-9]{2}", atc_code.strip().upper()):
        params = {"atc": atc_code.strip().upper(), "comerc": 1, "pagina": 1}
    elif inn_es_hint and inn_es_hint.strip():
        clean = re.sub(r"[^A-Za-zÁÉÍÓÚáéíóúÑñ0-9\s\-]", " ", inn_es_hint.strip())
        clean = " ".join(clean.split())[:60]
        if clean:
            params = {"practiv1": clean, "comerc": 1, "pagina": 1}

    if not params:
        return None, "not_found"

    data, status = await cached_get_json(
        source="cima_aemps_atc",
        url=f"{settings.cima_base_url}/medicamentos",
        params=params,
        ttl_seconds=settings.cache_ttl_cima_seconds,
        use_live=use_live,
    )
    if not isinstance(data, dict):
        return None, status
    results = [r for r in (data.get("resultados") or []) if isinstance(r, dict)]
    if not results:
        return None, "not_found"

    mono_results = [r for r in results if "," not in str(r.get("pactivos") or "")]
    pool = mono_results or results
    primary = _parse_cima_med_record(pool[0])

    inn_es_official = (
        primary["active_ingredients_es"][0].capitalize()
        if primary["active_ingredients_es"]
        else (inn_es_hint or "").strip().capitalize()
    )
    inn_es_low = inn_es_official.lower()

    brands: list[str] = []
    seen_brands: set[str] = set()
    routes: set[str] = set()
    forms: set[str] = set()
    do_not_crush = False

    for rec in pool[:20]:
        nombre = str(rec.get("nombre") or "").strip()
        if nombre:
            upper_nom = nombre.upper()
            is_generic = " EFG" in upper_nom or any(f" {g} " in f" {upper_nom} " for g in _CIMA_GENERIC_TOKENS)
            # Extract brand prefix before first digit or dosage token
            prefix = re.split(r"\s+\d|\s+EFG\b|\s+COMPRIMID|\s+C[ÁA]PSUL|\s+SOLUCI[ÓO]N|\s+CREMA|\s+POMADA|\s+GEL|\s+COLIRIO", nombre, maxsplit=1, flags=re.IGNORECASE)[0].strip()
            pref_low = prefix.lower()
            if (
                not is_generic
                and prefix
                and len(prefix) >= 3
                and len(prefix) <= 32
                and pref_low != inn_es_low
                and not pref_low.startswith(inn_es_low[:6] if len(inn_es_low) >= 6 else inn_es_low)
                and pref_low not in seen_brands
            ):
                seen_brands.add(pref_low)
                brands.append(pref_low)

        for v in rec.get("viasAdministracion") or []:
            if isinstance(v, dict) and v.get("nombre"):
                routes.add(str(v["nombre"]).strip().upper())
        ff = rec.get("formaFarmaceutica")
        if isinstance(ff, dict) and ff.get("nombre"):
            ff_name = str(ff["nombre"]).strip().upper()
            forms.add(ff_name)
            if any(k in ff_name for k in ("GASTRORRESISTENTE", "LIBERACIÓN PROLONGADA", "LIBERACION PROLONGADA", "LIBERACIÓN MODIFICADA", "LIBERACION MODIFICADA", "RETARD")):
                do_not_crush = True

    local_routes = {"USO CUTÁNEO", "USO CUTANEO", "VÍA OFTÁLMICA", "VIA OFTALMICA", "VÍA ÓTICA", "VIA OTICA", "USO TÓPICO", "USO TOPICO", "VÍA VAGINAL", "VIA VAGINAL"}
    is_topical_or_local = bool(routes) and routes.issubset(local_routes)

    return (
        {
            "inn_es_official": inn_es_official,
            "brand_examples": brands[:6],
            "routes": sorted(routes),
            "forms": sorted(forms)[:6],
            "is_topical_or_local": is_topical_or_local,
            "do_not_crush_hint": do_not_crush,
            "driving_warning": any(bool(r.get("conduc")) for r in pool[:10]),
            "additional_monitoring_triangle": any(bool(r.get("triangulo")) for r in pool[:10]),
            "ficha_tecnica_url": primary.get("ficha_tecnica_url"),
            "nregistro": primary.get("nregistro"),
        },
        status,
    )
