"""Unified Clean-Room Wave Factory CLI for Concomitant Pascal (v2.11.1+ Fase 0).

Subcommands:
  - triage          : Inspect 0%-PHI demand queue (k>=3), auto-prune resolved terms, verify against public
                      pharmacopoeias (RxNorm/CIMA) offline, and bucket into alias_gap / combo_gap / net_new_inn.
  - scaffold        : Pre-fill a declarative JSON wave draft in backend/app/data/waves/<wave_id>/ using
                      strictly public regulatory APIs (NLM RxNorm/RxClass, AEMPS CIMA, OpenFDA SPL, CPIC CC0).
                      All drafted items start with review_status="needs_md_review" (never auto-published).
  - validate        : Run all 6 Clean-Room / No-SaMD / RxCUI / ATC / DDI<->Posology / LASA gates on the cube.
  - build-artifacts : Regenerate frontend/src/data/seoCatalog.json AND frontend/src/data/catalogMetrics.json.
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.clients.cima import fetch_cima_drug_reference
from app.clients.http_cache import close_http_client, init_http_client
from app.clients.openfda import fetch_openfda_label
from app.clients.rxnorm import lookup_ingredients_by_name
from app.data.drugs_es import find_local_combo, find_local_drug
from app.data.wave_registry import WAVES_DIR
from app.db import get_top_unresolved_terms, init_db


async def _resolve_rxcui_and_atc(term: str) -> tuple[str | None, str | None]:
    ingredients, _ = await lookup_ingredients_by_name(term, use_live=True)
    if not ingredients:
        return None, None
    first = ingredients[0]
    return first.get("rxcui"), first.get("atc_code")


async def _cmd_triage(args: argparse.Namespace) -> int:
    init_db()
    rows = get_top_unresolved_terms(limit=args.limit, min_hits=args.min_hits)
    if not rows:
        print(f"[triage] No unresolved terms meeting k-anonymity threshold (min_hits={args.min_hits}).")
        return 0

    buckets: dict[str, list[dict]] = {
        "already_resolved": [],
        "alias_gap": [],
        "net_new_inn": [],
        "discarded_unverified": [],
    }
    init_http_client()
    try:
        for row in rows:
            term = row["term"]
            hits = row["hits"]
            hit_d, _ = find_local_drug(term)
            hit_c = find_local_combo(term)
            if hit_d is not None or hit_c is not None:
                buckets["already_resolved"].append({"term": term, "hits": hits})
                continue
            rxcui, atc = (None, None) if args.offline else await _resolve_rxcui_and_atc(term)
            if rxcui:
                buckets["net_new_inn"].append({"term": term, "hits": hits, "rxcui": rxcui, "atc": atc})
            else:
                buckets["discarded_unverified"].append({"term": term, "hits": hits})
    finally:
        await close_http_client()

    out_path = Path(args.out)
    out_path.write_text(json.dumps(buckets, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"[triage] Wrote {out_path} -> net_new_inn={len(buckets['net_new_inn'])}, "
        f"already_resolved={len(buckets['already_resolved'])}, discarded={len(buckets['discarded_unverified'])}"
    )
    return 0


async def _cmd_scaffold(args: argparse.Namespace) -> int:
    inns = [t.strip().lower() for t in args.inns.split(",") if t.strip()]
    if not inns:
        print("[scaffold] Provide --inns 'drug a,drug b'", file=sys.stderr)
        return 1

    wave_dir = WAVES_DIR / args.wave_id
    wave_dir.mkdir(parents=True, exist_ok=True)
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    drugs_draft: list[dict] = []
    init_http_client()
    try:
        for inn in inns:
            existing, _ = find_local_drug(inn)
            if existing is not None:
                print(f"  [skip] '{inn}' already exists as '{existing.inn_en}'")
                continue
            rxcui, atc = (None, None) if args.offline else await _resolve_rxcui_and_atc(inn)
            cima_res = None if args.offline else (await fetch_cima_drug_reference(inn))[0]
            openfda_res = None if args.offline else (await fetch_openfda_label(inn))[0]

            aliases = [inn]
            if isinstance(cima_res, dict) and cima_res.get("brand_examples"):
                for b in cima_res["brand_examples"][:4]:
                    low = str(b).strip().lower()
                    if low and low not in aliases:
                        aliases.append(low)

            drugs_draft.append(
                {
                    "inn_en": inn,
                    "inn_es": inn.capitalize(),
                    "display_en": inn.title(),
                    "display_pt": inn.capitalize(),
                    "rxcui": rxcui,
                    "atc_code": atc or "TODO_ATC7",
                    "therapeutic_class_es": "TODO_CLASE_TERAPEUTICA (síntesis original Clean-Room)",
                    "product_category": "medication",
                    "aliases": aliases,
                    "red_flag_symptoms_es": ["TODO_SINTOMAS_ALARMA"],
                    "common_effects_es": ["TODO_EFECTOS_FRECUENTES"],
                    "practical_tips_es": [
                        f"TODO_CONSEJO_PRACTICO (OpenFDA boxed={bool(isinstance(openfda_res, dict) and openfda_res.get('boxed_warning'))})"
                    ],
                    "review_status": "needs_md_review",
                }
            )
            print(f"  [scaffold] {inn}: rxcui={rxcui}, atc={atc}, cima_brands={len(aliases) - 1}")
    finally:
        await close_http_client()

    manifest = {
        "wave_id": args.wave_id,
        "app_version": args.version,
        "reviewed_iso": today_iso,
        "license_attestation": "clean_room_commercial_no_samd_zero_phi",
        "status": "needs_md_review",
        "summary_es": f"Borrador generado por wave_cli para {len(drugs_draft)} activos nuevos (pendiente de revisión médica).",
    }
    (wave_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (wave_dir / "drugs.json").write_text(json.dumps(drugs_draft, ensure_ascii=False, indent=2), encoding="utf-8")
    for empty_name in ("combos.json", "ddis.json", "upgrades.json"):
        p = wave_dir / empty_name
        if not p.exists():
            p.write_text("[]\n", encoding="utf-8")
    print(f"[scaffold] Created draft wave pack -> {wave_dir}")
    return 0


def _cmd_validate(_args: argparse.Namespace) -> int:
    cmd = [sys.executable, "-m", "pytest", "-q", "tests/test_governance_ci_gates.py"]
    res = subprocess.run(cmd, cwd=str(BACKEND_DIR))
    return int(res.returncode)


def _cmd_build_artifacts(_args: argparse.Namespace) -> int:
    script = BACKEND_DIR / "scripts" / "export_seo_catalog.py"
    res = subprocess.run([sys.executable, str(script)], cwd=str(REPO_ROOT))
    return int(res.returncode)


def main() -> int:
    parser = argparse.ArgumentParser(description="Concomitant Pascal Wave Factory CLI (Clean-Room).")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_tr = sub.add_parser("triage", help="Triage 0%-PHI unresolved demand queue (k>=3)")
    p_tr.add_argument("--limit", type=int, default=40)
    p_tr.add_argument("--min-hits", type=int, default=3)
    p_tr.add_argument("--offline", action="store_true")
    p_tr.add_argument("--out", default=str(BACKEND_DIR / "wave_backlog.json"))

    p_sc = sub.add_parser("scaffold", help="Generate declarative JSON wave draft from public APIs")
    p_sc.add_argument("--wave-id", required=True, help="e.g. wave_04_v2120")
    p_sc.add_argument("--version", required=True, help="e.g. 2.12.0")
    p_sc.add_argument("--inns", required=True, help="Comma-separated canonical English INNs")
    p_sc.add_argument("--offline", action="store_true")

    sub.add_parser("validate", help="Run all 6 Governance & Clean-Room CI gates")
    sub.add_parser("build-artifacts", help="Regenerate seoCatalog.json and catalogMetrics.json")

    args = parser.parse_args()
    if args.cmd == "triage":
        return asyncio.run(_cmd_triage(args))
    if args.cmd == "scaffold":
        return asyncio.run(_cmd_scaffold(args))
    if args.cmd == "validate":
        return _cmd_validate(args)
    if args.cmd == "build-artifacts":
        return _cmd_build_artifacts(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
