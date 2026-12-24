"""Export a compact, 0%-PHI, 100% Clean-Room local drug & FDC lexicon for on-device Rx/Box OCR matching.

Generated artifact: `frontend/src/data/localDrugLexicon.json`
Used by `frontend/src/lib/localDrugMatcher.ts` so scanned box/prescription/receipt text NEVER leaves
the user's device (zero network calls, works offline in hospitals/pharmacies, eliminates residual PHI risk).
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.data.drugs_es import (
    COMBO_CATALOG,
    COUNTRY_SCOPED_BRANDS,
    DRUG_BY_INN_EN,
    DRUG_CATALOG,
    normalize_text,
)
from app.data.supplements_catalog import get_product_category, get_supplement_subtype


def build_local_lexicon() -> dict:
    drugs_rows: list[list] = []
    for entry in sorted(DRUG_CATALOG, key=lambda d: d.inn_en.lower()):
        inn_en = entry.inn_en.strip().lower()
        display_es = entry.inn_es.strip()
        cls_es = (entry.therapeutic_class_es or "Medicamento").strip()
        cat = get_product_category(inn_en)
        sub = get_supplement_subtype(inn_en)
        alias_set: set[str] = set()
        for raw in (entry.inn_en, entry.inn_es.split("(")[0], *entry.aliases):
            norm = normalize_text(raw)
            if norm and len(norm) >= 3:
                alias_set.add(norm)
        # Keep concise, deduplicated aliases sorted deterministically
        aliases = sorted(alias_set)
        # Tuple: [inn_en, display_es, class_es, cat_code(0=med,1=supp), subtype_or_null, aliases]
        drugs_rows.append([
            inn_en,
            display_es,
            cls_es,
            1 if cat == "supplement" else 0,
            sub,
            aliases,
        ])

    combos_rows: list[list] = []
    for combo in sorted(COMBO_CATALOG, key=lambda c: c.brand_display.lower()):
        ing_en = [i.strip().lower() for i in combo.ingredients_en if i.strip()]
        ing_es = [
            DRUG_BY_INN_EN[i].inn_es.split("(")[0].strip() if i in DRUG_BY_INN_EN else i.title()
            for i in ing_en
        ]
        alias_set = set()
        for raw in (combo.brand_display, combo.brand_display.split("(")[0], *combo.aliases):
            norm = normalize_text(raw)
            if norm and len(norm) >= 3:
                alias_set.add(norm)
        combos_rows.append([
            combo.brand_display.strip(),
            ing_en,
            ing_es,
            sorted(alias_set),
        ])

    country_scoped: dict[str, dict[str, list[str]]] = {}
    for brand, mapping in sorted(COUNTRY_SCOPED_BRANDS.items()):
        norm_b = normalize_text(brand)
        if not norm_b:
            continue
        norm_map: dict[str, list[str]] = {}
        for iso, target in sorted(mapping.items()):
            if isinstance(target, (list, tuple)):
                norm_map[iso.upper()] = [str(x).strip().lower() for x in target if str(x).strip()]
            else:
                norm_map[iso.upper()] = [str(target).strip().lower()]
        country_scoped[norm_b] = norm_map

    return {
        "version": settings.app_version,
        "reviewed_iso": settings.knowledge_last_reviewed_iso,
        "drug_count": len(drugs_rows),
        "combo_count": len(combos_rows),
        "drugs": drugs_rows,
        "combos": combos_rows,
        "country_brands": country_scoped,
    }


def main() -> int:
    payload = build_local_lexicon()
    out_path = REPO_ROOT / "frontend" / "src" / "data" / "localDrugLexicon.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    out_path.write_text(raw_text, encoding="utf-8")
    raw_bytes = raw_text.encode("utf-8")
    gz_bytes = gzip.compress(raw_bytes, compresslevel=9)
    print(
        f"Wrote {out_path} ({payload['drug_count']} INNs, {payload['combo_count']} FDCs, "
        f"{len(raw_bytes)/1024:.1f} KB raw, {len(gz_bytes)/1024:.1f} KB gzip)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
