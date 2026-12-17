"""Export curated clinical interactions (242) and fixed-dose combinations (125)
into a compact, deterministic static JSON snapshot for Next.js SEO pages
(`/interacciones/[slug]`, `/combinaciones/[slug]`, and `/sitemap.xml`).

Zero PHI. Zero runtime backend dependency at frontend build time.
Run from `backend/`:
    python scripts/export_seo_catalog.py
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.ddi_curated import CURATED_DDIS
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN
from app.data.transversal_meta import TRANSVERSAL_META_BY_INN
from app.data.wave_registry import load_registered_waves

LEGACY_BASELINE_ISO = "2026-12-14"


def _slugify(text: str) -> str:
    base = text.split("(")[0].strip() if "(" in text else text.strip()
    norm = unicodedata.normalize("NFD", base)
    ascii_only = "".join(ch for ch in norm if unicodedata.category(ch) != "Mn").lower()
    ascii_only = ascii_only.replace("/", "-").replace("+", "-")
    cleaned = re.sub(r"[^a-z0-9]+", "-", ascii_only).strip("-")
    return re.sub(r"-{2,}", "-", cleaned)


def _base_es(inn_es: str) -> str:
    return inn_es.split("(")[0].strip()


def _combo_category(brand_display: str, note_es: str, ingredients: tuple[str, ...]) -> str:
    text = f"{brand_display} {note_es} {' '.join(ingredients)}".lower()
    if any(k in text for k in ("vih", "prep", "dolutegravir", "bictegravir", "tenofovir", "efavirenz", "rilpivirina", "darunavir", "atazanavir", "lopinavir", "elvitegravir", "doravirina", "zidovudina", "abacavir")):
        return "vih_prep"
    if any(k in text for k in ("pylori", "tubercul", "rifamp", "isoniazid", "hepatitis c", "sofosbuvir", "glecaprevir", "amoxicilina", "cotrimoxazol", "paxlovid")):
        return "infecciones_tb_vhc"
    if any(k in text for k in ("metformina", "insulina", "sartán", "sartan", "amlodipino", "pril", "vastatina", "ezetimiba", "bisoprolol", "furosemida", "clopidogrel", "glip", "gliflozina", "pioglitazona", "bempedoico", "fenofibrato")):
        return "cardio_diabetes"
    if any(k in text for k in ("tramadol", "paracetamol", "ibuprofeno", "diclofenaco", "naproxeno", "oxicodona", "ergotamina", "hioscina", "orfenadrina", "tiocolchic", "budesonida", "fluticasona", "beclometasona", "salbutamol", "levodopa", "entacapona")):
        return "dolor_resp_neuro"
    return "otros"


def _food_label_es(food_rule: str) -> str:
    return {
        "empty_stomach": "En ayunas (estómago vacío)",
        "before_meal_30_60m": "30–60 minutos antes de comer",
        "with_food_required": "Obligatorio junto con comida",
        "with_food_preferred": "Preferiblemente con comida",
        "either": "Con o sin comida",
    }.get(food_rule, "Según indicación médica")


def main() -> None:
    # Build per-DDI and per-FDC lastModified lookup from declarative waves so sitemap.xml
    # emits stable per-URL lastmod dates rather than bumping all URLs on every wave release.
    ddi_reviewed_by_pair: dict[tuple[str, str], str] = {}
    combo_reviewed_by_brand: dict[str, str] = {}
    for pack in load_registered_waves():
        wave_iso = pack.manifest.reviewed_iso
        for d in pack.ddis:
            pair_key = tuple(sorted([d.drug_a.strip().lower(), d.drug_b.strip().lower()]))
            ddi_reviewed_by_pair[pair_key] = d.last_reviewed_iso or wave_iso
        for c in pack.combos:
            combo_reviewed_by_brand[c.brand_display] = wave_iso

    # 1. Build curated interactions catalog (deduped by canonical pair)
    seen_pairs: set[tuple[str, str]] = set()
    used_ddi_slugs: set[str] = set()
    interactions: list[dict] = []
    ddi_slugs_by_inn: dict[str, list[str]] = {}

    for item in CURATED_DDIS:
        a_key = item.drug_a.strip().lower()
        b_key = item.drug_b.strip().lower()
        pair = tuple(sorted([a_key, b_key]))
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)

        entry_a = DRUG_BY_INN_EN.get(a_key)
        entry_b = DRUG_BY_INN_EN.get(b_key)
        a_es = entry_a.inn_es if entry_a else item.drug_a.title()
        b_es = entry_b.inn_es if entry_b else item.drug_b.title()
        a_base = _base_es(a_es)
        b_base = _base_es(b_es)

        raw_slug = f"{_slugify(a_base)}-y-{_slugify(b_base)}"
        slug = raw_slug
        n = 2
        while slug in used_ddi_slugs:
            slug = f"{raw_slug}-{n}"
            n += 1
        used_ddi_slugs.add(slug)

        a_brands = [al for al in (entry_a.aliases if entry_a else ()) if al.lower() != a_base.lower() and al.lower() != a_key][:4]
        b_brands = [al for al in (entry_b.aliases if entry_b else ()) if al.lower() != b_base.lower() and al.lower() != b_key][:4]

        interactions.append({
            "slug": slug,
            "drug_a_en": a_key,
            "drug_b_en": b_key,
            "drug_a_es": a_base,
            "drug_b_es": b_base,
            "drug_a_brands": a_brands,
            "drug_b_brands": b_brands,
            "severity": item.severity,
            "mechanism_type": item.mechanism_type,
            "shared_pathways": list(item.shared_pathways),
            "title_es": item.title_es,
            "patient_title_es": item.patient_title_es,
            "patient_summary_es": item.patient_summary_es,
            "clinical_detail_es": item.clinical_detail_es,
            "red_flag_symptoms_es": list(item.red_flag_symptoms_es),
            "management_es": item.management_es,
            "alternative_discussion_es": item.alternative_discussion_es or "",
            "source": item.source,
            "spacing_solvable": bool(item.spacing_solvable),
            "resolution_owner": item.resolution_owner,
            "reviewed_iso": ddi_reviewed_by_pair.get(pair, LEGACY_BASELINE_ISO),
            "analyze_meds": f"{a_base},{b_base}",
        })
        ddi_slugs_by_inn.setdefault(a_key, []).append(slug)
        ddi_slugs_by_inn.setdefault(b_key, []).append(slug)

    # Sort interactions: major first, then alphabetical Spanish title
    sev_order = {"major": 0, "moderate": 1, "minor": 2}
    interactions.sort(key=lambda x: (sev_order.get(x["severity"], 9), x["drug_a_es"], x["drug_b_es"]))

    # 2. Build FDC combinations catalog
    used_combo_slugs: set[str] = set()
    combos: list[dict] = []
    combo_slugs_by_inn: dict[str, list[str]] = {}

    for combo in COMBO_CATALOG:
        short_name = _base_es(combo.brand_display)
        raw_slug = _slugify(short_name) or _slugify(combo.brand_display)
        slug = raw_slug
        n = 2
        while slug in used_combo_slugs:
            slug = f"{raw_slug}-{n}"
            n += 1
        used_combo_slugs.add(slug)

        ing_list: list[dict] = []
        related_ddi_set: list[str] = []
        seen_rel: set[str] = set()

        for ing_en in combo.ingredients_en:
            ik = ing_en.strip().lower()
            entry = DRUG_BY_INN_EN.get(ik)
            meta = TRANSVERSAL_META_BY_INN.get(ik)
            pgx_pairs = CURATED_CPIC_BY_DRUG.get(ik, [])
            ing_list.append({
                "inn_en": ik,
                "inn_es": entry.inn_es if entry else ing_en.title(),
                "class_es": entry.therapeutic_class_es if entry else "Principio activo",
                "patient_role_es": meta.patient_role_es if meta else (entry.therapeutic_class_es if entry else ""),
                "food_label_es": _food_label_es(meta.schedule.food_rule) if (meta and meta.schedule) else "Según indicación médica",
                "swallowing_note_es": (meta.schedule.swallowing_note_es if (meta and meta.schedule) else "") or "",
                "tips_es": list(entry.practical_tips_es[:2]) if entry else [],
                "red_flags_es": list(entry.red_flag_symptoms_es[:3]) if entry else [],
                "pgx_genes": sorted({p.gene for p in pgx_pairs}),
            })
            combo_slugs_by_inn.setdefault(ik, []).append(slug)
            for d_slug in ddi_slugs_by_inn.get(ik, []):
                if d_slug not in seen_rel:
                    seen_rel.add(d_slug)
                    related_ddi_set.append(d_slug)

        cat = _combo_category(combo.brand_display, combo.note_es, combo.ingredients_en)
        # Clean analyze query token (first short alias or short_name without slashes)
        analyze_token = combo.aliases[0].title() if combo.aliases and len(combo.aliases[0]) <= 22 else short_name
        # Preserve well-known uppercase acronyms
        if analyze_token.lower() in ("tld", "rhze", "4fdc"):
            analyze_token = analyze_token.upper()

        combos.append({
            "slug": slug,
            "brand_display": combo.brand_display,
            "short_name": short_name,
            "aliases": list(combo.aliases[:8]),
            "category": cat,
            "note_es": combo.note_es,
            "ingredients": ing_list,
            "related_interaction_slugs": related_ddi_set[:8],
            "reviewed_iso": combo_reviewed_by_brand.get(combo.brand_display, LEGACY_BASELINE_ISO),
            "analyze_med": analyze_token,
        })

    cat_order = {"vih_prep": 0, "infecciones_tb_vhc": 1, "cardio_diabetes": 2, "dolor_resp_neuro": 3, "otros": 4}
    combos.sort(key=lambda x: (cat_order.get(x["category"], 9), x["short_name"]))

    # 3. Attach related combos & sibling interactions back onto each interaction for rich internal linking
    for ddi in interactions:
        rel_combos: list[str] = []
        seen_c: set[str] = set()
        for ik in (ddi["drug_a_en"], ddi["drug_b_en"]):
            for c_slug in combo_slugs_by_inn.get(ik, []):
                if c_slug not in seen_c:
                    seen_c.add(c_slug)
                    rel_combos.append(c_slug)
        ddi["related_combo_slugs"] = rel_combos[:6]

        rel_ddis: list[str] = []
        seen_d: set[str] = {ddi["slug"]}
        for ik in (ddi["drug_a_en"], ddi["drug_b_en"]):
            for d_slug in ddi_slugs_by_inn.get(ik, []):
                if d_slug not in seen_d:
                    seen_d.add(d_slug)
                    rel_ddis.append(d_slug)
        ddi["related_interaction_slugs"] = rel_ddis[:6]

    out = {
        "version": settings.app_version,
        "reviewed_iso": settings.knowledge_last_reviewed_iso,
        "counts": {
            "inns": len(DRUG_BY_INN_EN),
            "combos": len(combos),
            "interactions": len(interactions),
            "pgx_genes": len({p.gene for pairs in CURATED_CPIC_BY_DRUG.values() for p in pairs}),
        },
        "interactions": interactions,
        "combos": combos,
    }

    dest = ROOT_DIR / "frontend" / "src" / "data" / "seoCatalog.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size_kb = dest.stat().st_size / 1024
    print(f"Exported {len(interactions)} interactions & {len(combos)} FDC combos -> {dest} ({size_kb:.1f} KB)")

    # 4. Also emit frontend/src/data/catalogMetrics.json (single source of truth for brand.ts -> zero manual drift!)
    from app.data.countries import COUNTRIES
    from app.data.drugs_es import DRUG_CATALOG
    from app.data.guidelines_catalog import INTERNATIONAL_GUIDELINES
    from app.data.lab_reference_catalog import LAB_EXAMS_CATALOG
    from app.data.pack_v270_vaccines import LOCAL_VACCINE_PROGRAMS, VACCINE_CATALOG
    from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1

    meds_count = sum(1 for d in DRUG_CATALOG if d.product_category == "medication")
    supps_count = len(DRUG_CATALOG) - meds_count
    metrics = {
        "inns": len(DRUG_CATALOG),
        "medications": meds_count,
        "supplements": supps_count,
        "combos": len(combos),
        "ddis": len(interactions),
        "cpicDrugs": len(CURATED_CPIC_BY_DRUG),
        "cpicGenes": len({p.gene for pairs in CURATED_CPIC_BY_DRUG.values() for p in pairs}),
        "guidelines": len(INTERNATIONAL_GUIDELINES),
        "vaccines": len(VACCINE_CATALOG),
        "vaccinePrograms": len(LOCAL_VACCINE_PROGRAMS),
        "labExams": len(LAB_EXAMS_CATALOG),
        "posologyCurated": len(POSOLOGY_CURATED_TIER1),
        "countries": len(COUNTRIES),
        "reviewedIso": settings.knowledge_last_reviewed_iso,
    }
    metrics_dest = ROOT_DIR / "frontend" / "src" / "data" / "catalogMetrics.json"
    metrics_dest.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Exported live CATALOG_METRICS -> {metrics_dest}")


if __name__ == "__main__":
    main()
