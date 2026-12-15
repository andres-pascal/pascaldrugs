"""Periodic Offline Curated Knowledge Cube Refresher & Physician Diff Generator (v0.8.0).

Decouples runtime user queries (100% local SQLite, <50ms, zero external rate limits)
from periodic (fortnightly/monthly) external knowledge ingestion:
  - DDInter 2.0 (CC BY-NC-SA 4.0) full ATC DDI fallback pairs
  - AEMPS CIMA Spanish leaflets, SmPC links, driving warnings & supply shortages
  - CPIC API pairs & recommendations
  - OpenFDA Rx Labels & Global FAERS safety profiles (polite throttled batch)
  - 0%-PHI anonymous unresolved-term demand queue summary for clinical curation

Usage (from project root):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\refresh_knowledge_cube.py --ddinter --cima --cpic --openfda --limit 40 --diff-out backend\\cube_diff_report.md
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.clients.cima import fetch_cima_drug_reference
from app.clients.cpic import fetch_cpic_pairs, fetch_cpic_recommendations
from app.clients.http_cache import close_http_client, init_http_client
from app.clients.openfda import fetch_faers_profile, fetch_openfda_label
from app.config import settings
from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.ddi_curated import ingest_ddinter_csvs
from app.data.drugs_es import DRUG_CATALOG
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

DDINTER_ATC_CODES = ["A", "B", "D", "H", "L", "P", "R", "V"]
DDINTER_BASE_URL = "https://ddinter2.scbdd.com/static/media/download/ddinter_downloads_code_{code}.csv"


def _refresh_ddinter() -> tuple[int, int, list[str]]:
    """Download DDInter 2.0 ATC CSVs if missing/requested and ingest into SQLite."""
    target_dir = settings.ddinter_csv_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    notes: list[str] = []

    for code in DDINTER_ATC_CODES:
        url = DDINTER_BASE_URL.format(code=code)
        dest = target_dir / f"ddinter_downloads_code_{code}.csv"
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": f"DrugsConcomitantPascal/{settings.app_version} (non-commercial research)"},
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                raw = resp.read()
            if b"Drug_A" not in raw[:512]:
                notes.append(f"ATC {code}: cabecera CSV inesperada, omitido.")
                continue
            dest.write_bytes(raw)
            downloaded += 1
            print(f"  [DDInter] ATC {code}: OK ({len(raw):,} bytes)")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            notes.append(f"ATC {code}: no descargado ({exc})")
            print(f"  [DDInter] ATC {code}: WARN {exc}")

    ingested = ingest_ddinter_csvs(target_dir)
    print(f"  [DDInter] Total pares activos en Cubo SQLite: {ingested:,}")
    return downloaded, ingested, notes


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


async def _refresh_openfda(limit: int | None, delay: float, missing_only: bool = False) -> tuple[int, list[str]]:
    existing = get_cube_existing_inns("faers") if missing_only else set()
    candidates = [d for d in DRUG_CATALOG if d.inn_en.lower() not in existing]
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
    print(f"  [OpenFDA] {ok}/{len(drugs)} fármacos guardados en Cubo ({len(boxed_list)} con Boxed Warning).")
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
        "",
        "## 2. Alertas para Curación Médica por Excepción",
        "",
    ]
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

    if args.ddinter:
        print("=== 1) Actualizando DDInter 2.0 (CC BY-NC-SA 4.0) ===")
        _, _, ddinter_notes = _refresh_ddinter()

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
                print("=== 4) Actualizando snapshot OpenFDA (Labels + FAERS global) ===")
                _, boxed_drugs = await _refresh_openfda(args.limit, args.delay, missing_only=args.missing_only)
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
    top_unres = get_top_unresolved_terms(limit=30)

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
    parser = argparse.ArgumentParser(description="Refresh Pascal Offline Curated Knowledge Cube.")
    parser.add_argument("--ddinter", action="store_true", help="Fetch and ingest DDInter 2.0 ATC CSVs")
    parser.add_argument("--cima", action="store_true", help="Refresh AEMPS CIMA snapshot")
    parser.add_argument("--cpic", action="store_true", help="Refresh CPIC snapshot")
    parser.add_argument("--openfda", action="store_true", help="Refresh OpenFDA labels & FAERS global snapshot")
    parser.add_argument("--all", action="store_true", help="Refresh Clean-Room Commercial sources (CIMA + CPIC + OpenFDA; excludes NC DDInter)")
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
    if args.all or not (args.ddinter or args.cima or args.cpic or args.openfda):
        args.cima = args.cpic = args.openfda = True
    return asyncio.run(_run(args))


if __name__ == "__main__":
    raise SystemExit(main())
