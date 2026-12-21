"""CLI exporter for the canonical PASCAL-Rx Contract (drop-in JSON & ES module for `pascal-diseases`).

Usage:
  python backend/scripts/export_pascal_rx_contract.py --out-json rx_contract_v22.json --out-js rx_contract_v22.js
  python backend/scripts/export_pascal_rx_contract.py --clinico-cube path/to/engine_core_v3.json
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, os.path.abspath(Path(__file__).resolve().parent.parent))

from app.engine.rx_contract_exporter import build_pascal_rx_contract, resolve_clinico_key_in_contract


def main() -> int:
    parser = argparse.ArgumentParser(description="Export canonical PASCAL-Rx Contract snapshot from Concomitant Pascal.")
    parser.add_argument("--out-json", type=Path, help="Output path for canonical JSON contract (rx_contract_v22.json)")
    parser.add_argument("--out-js", type=Path, help="Output path for drop-in ES module (rx_contract_v22.js)")
    parser.add_argument("--clinico-cube", type=Path, help="Optional Pascal Clínico engine_core_v3.json to verify 100% link coverage")
    parser.add_argument("--exclude-supplements", action="store_true")
    parser.add_argument("--no-combos", action="store_true")
    parser.add_argument("--no-supportive", action="store_true")
    parser.add_argument("--no-atc-matrix", action="store_true")
    args = parser.parse_args()

    contract = build_pascal_rx_contract(
        include_supplements=not args.exclude_supplements,
        include_combos=not args.no_combos,
        include_supportive=not args.no_supportive,
        include_atc_matrix=not args.no_atc_matrix,
    )
    snap = contract["snapshot"]
    print(
        f"PASCAL-Rx Contract v{snap['contract_version']} | source={snap['source_kb_version']} | "
        f"drugs={snap['drug_count']} | aliases={len(snap['id_aliases'])} | sha256={snap['snapshot_sha256']}"
    )
    print(f"Tier breakdown: {snap['tier_counts']}")

    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(contract, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote JSON: {args.out_json} ({args.out_json.stat().st_size:,} bytes)")

    if args.out_js:
        args.out_js.parent.mkdir(parents=True, exist_ok=True)
        compact = json.dumps(contract, ensure_ascii=False, separators=(",", ":"))
        escaped = json.dumps(compact, ensure_ascii=False)
        js_src = (
            "// Auto-generated from Concomitant Pascal canonical PASCAL-Rx contract exporter\n"
            f"// source_kb_version={snap['source_kb_version']} drug_count={snap['drug_count']} sha256={snap['snapshot_sha256']}\n"
            f"const data = JSON.parse({escaped});\n"
            "export default data;\n"
        )
        args.out_js.write_text(js_src, encoding="utf-8")
        print(f"Wrote ES module: {args.out_js} ({args.out_js.stat().st_size:,} bytes)")

    if args.clinico_cube:
        core = json.loads(args.clinico_cube.read_text(encoding="utf-8"))
        diseases = core.get("diseases", {})
        all_keys: set[str] = set()
        total_mentions = 0
        resolved_mentions = 0
        unresolved: set[str] = set()
        supportive_hits: set[str] = set()
        for d in diseases.values():
            for sc in d.get("treatment_schemes") or []:
                for ln in sc.get("lines") or []:
                    for dr in ln.get("regimen_drugs") or []:
                        inn = (dr.get("inn_en") or "").strip()
                        if not inn:
                            continue
                        all_keys.add(inn)
                        total_mentions += 1
                        hit = resolve_clinico_key_in_contract(inn, contract)
                        if hit:
                            resolved_mentions += 1
                            if snap["drugs"][hit].get("clinical_bridge_only"):
                                supportive_hits.add(inn)
                        else:
                            unresolved.add(inn)
        resolved_keys = len(all_keys) - len(unresolved)
        print(
            f"\nPascal Clínico verification ({len(diseases)} diseases): "
            f"{resolved_keys}/{len(all_keys)} unique keys ({100*resolved_keys/max(1,len(all_keys)):.2f}%) | "
            f"{resolved_mentions}/{total_mentions} mentions ({100*resolved_mentions/max(1,total_mentions):.2f}%) | "
            f"clinical_bridge_only keys={len(supportive_hits)}"
        )
        if unresolved:
            print(f"UNRESOLVED ({len(unresolved)}): {sorted(unresolved)}")
            return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
