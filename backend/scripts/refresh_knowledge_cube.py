"""Periodic Offline Curated Knowledge Cube Refresher & Physician Diff Generator (Clean-Room Commercial).

Decouples runtime user queries (100% local SQLite, <50ms, zero external rate limits)
from periodic (fortnightly/monthly) external knowledge ingestion:
  - AEMPS CIMA Spanish leaflets, SmPC links, driving warnings & supply shortages (Spain RISP)
  - CPIC API pairs & recommendations (CC0)
  - OpenFDA Rx Labels & Global FAERS safety profiles (US Public Domain)
  - 0%-PHI anonymous unresolved-term demand queue summary (k>=3) for clinical curation

Usage (from project root):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\refresh_knowledge_cube.py --all --limit 40 --diff-out backend\\cube_diff_report.md
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
from pathlib import Path
import sys
import time

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.clients.cima import fetch_cima_drug_reference
from app.clients.cpic import fetch_cpic_pairs, fetch_cpic_recommendations
from app.clients.http_cache import close_http_client, init_http_client
from app.clients.openfda import fetch_faers_profile, fetch_openfda_label
from app.config import settings
from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.drugs_es import DRUG_CATALOG
from app.data.smpc_regulatory_and_tolerability import (
    SMPC_INTRAFAMILY_TOLERABILITY_PROFILES,
    get_offline_regulatory_baseline,
)
from app.db import (
    cache_stats,
    cube_upsert_cima,
    cube_upsert_cpic,
    cube_upsert_faers,
    get_cube_existing_inns,
    get_top_unresolved_terms,
    init_db,
    set_cube_metadata,
)


async def _refresh_cima(limit: int | None, delay: float, missing_only: bool = False) -> tuple[int, list[str]]:
    existing = get_cube_existing_inns("cima") if missing_only else set()
    candidates = [d for d in DRUG_CATALOG if d.inn_en.lower() not in existing]
    drugs = candidates[:limit] if limit else candidates
    ok = 0
    shortages: list[str] = []
    for drug in drugs:
        rec, status = await fetch_cima_drug_reference(drug.inn_es, use_live=True)
        if rec:
            cube_upsert_cima(drug.inn_en, rec)
            ok += 1
            if rec.get("has_supply_shortage"):
                shortages.append(drug.inn_es)
        if delay > 0:
            await asyncio.sleep(delay)
    print(f"  [CIMA] {ok}/{len(drugs)} fármacos actualizados en Cubo ({len(shortages)} con aviso de suministro).")
    return ok, shortages


async def _refresh_cpic(limit: int | None, delay: float, missing_only: bool = False) -> tuple[int, list[str]]:
    existing = get_cube_existing_inns("cpic") if missing_only else set()
    # Prioritize curated CPIC drugs first, then rest
    ordered = sorted(DRUG_CATALOG, key=lambda d: (0 if d.inn_en in CURATED_CPIC_BY_DRUG else 1, d.inn_en))
    candidates = [d for d in ordered if d.inn_en.lower() not in existing]
    drugs = candidates[:limit] if limit else candidates
    ok = 0
    new_genes_notes: list[str] = []
    for drug in drugs:
        pairs, status = await fetch_cpic_pairs(drug.inn_en, rxcui=drug.rxcui, use_live=True)
        if pairs:
            drug_id = str(pairs[0].get("drugid") or "")
            recs_adult = await fetch_cpic_recommendations(drug_id, pediatric=False, use_live=True) if drug_id else []
            cube_upsert_cpic(
                drug.inn_en,
                {
                    "pairs": pairs,
                    "recommendations_adult": recs_adult[:25],
                },
            )
            ok += 1
            genes = sorted({str(p.get("genesymbol", "")).upper() for p in pairs if p.get("genesymbol")})
            curated_genes = {p.gene.upper() for p in CURATED_CPIC_BY_DRUG.get(drug.inn_en, [])}
            extra = [g for g in genes if g not in curated_genes]
            if extra:
                new_genes_notes.append(f"{drug.inn_es}: CPIC reporta gen(es) adicionales {', '.join(extra)}")
        if delay > 0:
            await asyncio.sleep(delay)
    print(f"  [CPIC] {ok}/{len(drugs)} fármacos con snapshot CPIC en Cubo.")
    return ok, new_genes_notes


async def _refresh_openfda(
    limit: int | None,
    delay: float,
    missing_only: bool = False,
    labels_only: bool = False,
    medications_only: bool = False,
) -> tuple[int, list[str]]:
    existing = get_cube_existing_inns("faers") if missing_only else set()
    pool = [d for d in DRUG_CATALOG if (not medications_only or getattr(d, "entity_type", "medication") == "medication")]
    candidates = [d for d in pool if d.inn_en.lower() not in existing]
    drugs = candidates[:limit] if limit else candidates
    ok = 0
    boxed_list: list[str] = []
    consecutive_429 = 0
    for drug in drugs:
        label, st_lbl = await fetch_openfda_label(drug.inn_en, use_live=True)
        if st_lbl == "rate_limited":
            consecutive_429 += 1
            if consecutive_429 >= 3:
                print("  [OpenFDA] Rate limit alcanzado; deteniendo lote limpiamente (se conserva todo lo previo).")
                break
            await asyncio.sleep(max(delay * 4, 2.0))
            continue
        consecutive_429 = 0
        if label:
            cube_upsert_faers(drug.inn_en, "label", label)
            if label.get("boxed_warning_present"):
                boxed_list.append(drug.inn_es)

        if labels_only:
            if label:
                ok += 1
        else:
            # Explicitly query GLOBAL adult FAERS (NEVER hardcoded to a single country!)
            faers_global, st_faers = await fetch_faers_profile(drug.inn_en, "40-64", "GLOBAL", use_live=True)
            if st_faers == "rate_limited":
                consecutive_429 += 1
                if consecutive_429 >= 3:
                    print("  [OpenFDA] Rate limit en FAERS; deteniendo lote limpiamente.")
                    break
            if faers_global:
                cube_upsert_faers(drug.inn_en, "global_adult", faers_global)
                ok += 1
            elif label:
                ok += 1

        if delay > 0:
            await asyncio.sleep(delay)
    mode_lbl = "Labels SPL (Boxed + §6)" if labels_only else "Labels + FAERS global"
    print(f"  [OpenFDA · {mode_lbl}] {ok}/{len(drugs)} fármacos guardados en Cubo ({len(boxed_list)} con Boxed Warning).")
    return ok, boxed_list


def _write_diff_report(
    out_path: Path,
    before: dict,
    after: dict,
    elapsed_s: float,
    ddinter_notes: list[str],
    cima_shortages: list[str],
    cpic_extras: list[str],
    boxed_drugs: list[str],
    top_unresolved: list[dict],
) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"# Informe de Curación del Cubo Pascal (`cube_diff_report`)",
        "",
        f"- **Fecha de ejecución:** {now_iso}",
        f"- **Versión del Cubo:** `{after.get('cube_version')}` (cadencia `{after.get('cube_refresh_cadence')}`)",
        f"- **Duración del lote offline:** {elapsed_s:.1f} s",
        "",
        "## 1. Resumen Antes vs Después (Cubo Local SQLite)",
        "",
        "| Indicador del Cubo | Antes | Después | Delta |",
        "|---|---:|---:|---:|",
        f"| Pares DDInter 2.0 (`ddinter_pairs`) | {before.get('ddinter_pairs_loaded', 0):,} | {after.get('ddinter_pairs_loaded', 0):,} | {after.get('ddinter_pairs_loaded', 0) - before.get('ddinter_pairs_loaded', 0):+,} |",
        f"| Perfiles AEMPS CIMA (`cube_cima_profiles`) | {before.get('cube_cima_drugs', 0):,} | {after.get('cube_cima_drugs', 0):,} | {after.get('cube_cima_drugs', 0) - before.get('cube_cima_drugs', 0):+,} |",
        f"| Snapshots CPIC (`cube_cpic_snapshots`) | {before.get('cube_cpic_drugs', 0):,} | {after.get('cube_cpic_drugs', 0):,} | {after.get('cube_cpic_drugs', 0) - before.get('cube_cpic_drugs', 0):+,} |",
        f"| Perfiles OpenFDA (`cube_faers_profiles`) | {before.get('cube_faers_drugs', 0):,} | {after.get('cube_faers_drugs', 0):,} | {after.get('cube_faers_drugs', 0) - before.get('cube_faers_drugs', 0):+,} |",
    ]
    med_catalog = [d for d in DRUG_CATALOG if getattr(d, "entity_type", "medication") == "medication"]
    offline_boxed_cnt = sum(1 for d in med_catalog if get_offline_regulatory_baseline(d.inn_en).boxed_warning_present)
    offline_tri_cnt = sum(1 for d in med_catalog if get_offline_regulatory_baseline(d.inn_en).ema_additional_monitoring)
    lines.extend([
        "",
        "## 1b. Cobertura Regulatoria Offline-First (v2.52.0 · 100 % Catálogo Medicamentos)",
        "",
        f"- **Medicamentos totales en catálogo:** {len(med_catalog):,}",
        f"- **Cobertura baseline offline FDA Boxed / Clase:** {offline_boxed_cnt:,} fármacos señalizados sin depender de red",
        f"- **Cobertura baseline offline Triángulo Negro EMA (`▲`):** {offline_tri_cnt:,} fármacos",
        f"- **Comparador intra-familia SmPC §4.8 / SPL §6:** {len(SMPC_INTRAFAMILY_TOLERABILITY_PROFILES):,} fármacos curados",
        "",
        "## 2. Alertas para Curación Médica por Excepción",
        "",
    ])
    if cima_shortages:
        lines.append(f"- **Desabastecimientos reportados en AEMPS CIMA ({len(cima_shortages)}):** {', '.join(cima_shortages[:25])}")
    else:
        lines.append("- **Desabastecimientos AEMPS CIMA:** sin novedades en este lote.")

    if cpic_extras:
        lines.append(f"- **Pares gen-fármaco adicionales detectados en CPIC API ({len(cpic_extras)}):**")
        for note in cpic_extras[:20]:
            lines.append(f"  - {note}")
    else:
        lines.append("- **CPIC API:** sin pares nuevos pendientes de curación.")

    if boxed_drugs:
        lines.append(f"- **Fármacos con Boxed Warning activo en OpenFDA ({len(boxed_drugs)}):** {', '.join(boxed_drugs[:25])}")

    if ddinter_notes:
        lines.append("- **Notas DDInter 2.0:**")
        for note in ddinter_notes:
            lines.append(f"  - {note}")

    lines.extend([
        "",
        "## 3. Cola Anónima de Demanda Real (Términos no reconocidos · 0 % PHI)",
        "",
    ])
    if top_unresolved:
        lines.append("| Término buscado (anónimo) | Consultas acumuladas | Último mes |")
        lines.append("|---|---:|---|")
        for row in top_unresolved:
            lines.append(f"| `{row['term']}` | {row['hits']} | {row['last_month']} |")
    else:
        lines.append("_Sin términos pendientes en la cola anónima._")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nDiff report generado en: {out_path}")


async def _run(args: argparse.Namespace) -> int:
    init_db()
    before = cache_stats()
    t0 = time.monotonic()

    ddinter_notes: list[str] = []
    cima_shortages: list[str] = []
    cpic_extras: list[str] = []
    boxed_drugs: list[str] = []

    if args.cima or args.cpic or args.openfda:
        init_http_client()
        try:
            if args.cima:
                print("=== 2) Actualizando snapshot AEMPS CIMA ===")
                _, cima_shortages = await _refresh_cima(args.limit, args.delay, missing_only=args.missing_only)
            if args.cpic:
                print("=== 3) Actualizando snapshot CPIC ===")
                _, cpic_extras = await _refresh_cpic(args.limit, args.delay, missing_only=args.missing_only)
            if args.openfda:
                print("=== 4) Actualizando snapshot OpenFDA ===")
                _, boxed_drugs = await _refresh_openfda(
                    args.limit,
                    args.delay,
                    missing_only=args.missing_only,
                    labels_only=bool(getattr(args, "regulatory_only", False) or getattr(args, "full_regulatory_catalog", False)),
                    medications_only=bool(getattr(args, "full_regulatory_catalog", False)),
                )
        finally:
            await close_http_client()

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cube_ver = args.cube_version or datetime.now(timezone.utc).strftime("%Y.%m.%d")
    set_cube_metadata(
        {
            "cube_version": cube_ver,
            "last_refreshed_iso": now_iso,
            "refresh_cadence": settings.cube_refresh_cadence,
        }
    )

    after = cache_stats()
    # Flush SQLite WAL back into main pascal_cache.db so Docker seed images are 100% self-contained
    try:
        from app.db import _connect
        with _connect() as conn:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception:
        pass
    elapsed_s = time.monotonic() - t0
    top_unres = get_top_unresolved_terms(limit=30, min_hits=3)

    if args.diff_out:
        _write_diff_report(
            Path(args.diff_out),
            before,
            after,
            elapsed_s,
            ddinter_notes,
            cima_shortages,
            cpic_extras,
            boxed_drugs,
            top_unres,
        )

    print(f"\nCubo Curado listo: {after}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Refresh Pascal Offline Clean-Room Curated Knowledge Cube.")
    parser.add_argument("--cima", action="store_true", help="Refresh AEMPS CIMA snapshot")
    parser.add_argument("--cpic", action="store_true", help="Refresh CPIC snapshot")
    parser.add_argument("--openfda", action="store_true", help="Refresh OpenFDA labels & FAERS global snapshot")
    parser.add_argument("--all", action="store_true", help="Refresh Clean-Room Commercial sources (CIMA + CPIC + OpenFDA)")
    parser.add_argument(
        "--regulatory-only",
        action="store_true",
        help="Fast regulatory mode: CIMA (conduc/triangulo/psum) + OpenFDA SPL Labels (Boxed + §6) without slow FAERS counts",
    )
    parser.add_argument(
        "--full-regulatory-catalog",
        action="store_true",
        help="Resumable 100% medication catalog refresh (1,093 meds) for CIMA + OpenFDA SPL regulatory signals",
    )
    parser.add_argument("--limit", type=int, default=None, help="Optional cap on catalog drugs per source")
    parser.add_argument("--missing-only", action="store_true", help="Only fetch drugs missing from the Cube")
    parser.add_argument("--delay", type=float, default=0.25, help="Polite delay between requests (seconds)")
    parser.add_argument("--cube-version", type=str, default=None, help="Explicit cube version label")
    parser.add_argument(
        "--diff-out",
        type=str,
        default=str(BACKEND_DIR / "cube_diff_report.md"),
        help="Path for Markdown diff report for physician curation",
    )
    args = parser.parse_args()
    if args.full_regulatory_catalog:
        args.cima = True
        args.openfda = True
        args.regulatory_only = True
        args.missing_only = True
    elif args.regulatory_only:
        args.cima = True
        args.openfda = True
    elif args.all or not (args.cima or args.cpic or args.openfda):
        args.cima = args.cpic = args.openfda = True
    return asyncio.run(_run(args))


if __name__ == "__main__":
    raise SystemExit(main())
