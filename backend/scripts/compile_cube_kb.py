"""Compile and verify SHA-256 checksums & clinical integrity for versioned Cube Core v3.2 knowledge tables.

Usage:
    python backend/scripts/compile_cube_kb.py            # writes manifest.json
    python backend/scripts/compile_cube_kb.py --verify   # verifies manifest.json + Core v3.2 invariants (exit 0/1)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

KB_DIR = Path(__file__).resolve().parents[1] / "app" / "knowledge_tables"
MANIFEST_PATH = KB_DIR / "manifest.json"
KB_VERSION = "3.2.0"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(kb_dir: Path = KB_DIR) -> dict:
    files: dict[str, dict] = {}
    for p in sorted(kb_dir.glob("*.json")):
        if p.name == "manifest.json":
            continue
        raw = json.loads(p.read_text(encoding="utf-8"))
        files[p.name] = {
            "sha256": _sha256_file(p),
            "bytes": p.stat().st_size,
            "schema_version": raw.get("schema_version", KB_VERSION),
            "table_name": raw.get("table_name", p.stem),
        }
    bundle_digest = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "kb_version": KB_VERSION,
        "engine_compatibility": "core_engine_v31",
        "phi_policy": "0_PERCENT_PHI_STATIC_REFERENCE_ONLY",
        "bundle_sha256": bundle_digest,
        "table_count": len(files),
        "tables": files,
    }


def verify_clinical_integrity(kb_dir: Path = KB_DIR) -> list[str]:
    """Verify Core v3.2 hard clinical-curation invariants across the 7 knowledge tables."""
    errors: list[str] = []
    acmg = json.loads((kb_dir / "acmg_monogenic_v31.json").read_text(encoding="utf-8"))
    sf33 = acmg.get("high_penetrance_acmg_sf_v33", {})
    if len(sf33) != 84:
        errors.append(f"ACMG SF v3.3 must contain exactly 84 genes, found {len(sf33)}")
    if "CDH1" in sf33:
        errors.append("CDH1 must NOT be inside high_penetrance_acmg_sf_v33 (indication-based non-ACMG)")
    if "CDH1" not in acmg.get("indication_based_non_acmg_cancer", {}):
        errors.append("CDH1 must be listed in indication_based_non_acmg_cancer")

    pheno = json.loads((kb_dir / "phenoconversion_v31.json").read_text(encoding="utf-8"))
    if pheno.get("inflam_crp", {}).get("elevated", {}).get("CYP2C9") != 1.0:
        errors.append("phenoconversion_v31: inflam_crp.elevated.CYP2C9 must equal 1.0 (never >1.0)")
    if "brivudine" not in pheno.get("ddi_modifiers", {}):
        errors.append("phenoconversion_v31: missing lethal non-CYP DPYD inhibitor 'brivudine'")

    cpic = json.loads((kb_dir / "cpic_pharmvar_v31.json").read_text(encoding="utf-8"))
    if len(cpic.get("core_level1_pgx_genes", [])) != 24:
        errors.append(f"cpic_pharmvar_v31: expected 24 core_level1_pgx_genes, found {len(cpic.get('core_level1_pgx_genes', []))}")
    cbz_rule = cpic.get("drug_gene_rules", {}).get("carbamazepina", {})
    if "lamotrigina" not in cbz_rule.get("aromatic_class_blocked", []):
        errors.append("cpic_pharmvar_v31: 'lamotrigina' must be in drug_gene_rules.carbamazepina.aromatic_class_blocked")
    if "alternativa segura inmediata: lamotrigina" in str(cbz_rule.get("action_confirmed", "")).lower():
        errors.append("cpic_pharmvar_v31: 'lamotrigina' must NOT be recommended as a safe alternative for HLA-B*15:02")

    prs = json.loads((kb_dir / "prs_calpred_v31.json").read_text(encoding="utf-8"))
    for req_dom in ("CAD", "BREAST", "PROSTATE_MULTI", "CRC", "T2D", "CKD", "AF"):
        if req_dom not in prs.get("domains", {}):
            errors.append(f"prs_calpred_v31: missing required domain '{req_dom}'")

    return errors


def verify_manifest(kb_dir: Path = KB_DIR) -> tuple[bool, list[str]]:
    manifest_file = kb_dir / "manifest.json"
    if not manifest_file.exists():
        return False, ["manifest.json does not exist"]
    recorded = json.loads(manifest_file.read_text(encoding="utf-8"))
    computed = build_manifest(kb_dir)
    errors: list[str] = []
    if recorded.get("bundle_sha256") != computed["bundle_sha256"]:
        errors.append(
            f"bundle_sha256 mismatch: recorded={recorded.get('bundle_sha256')} computed={computed['bundle_sha256']}"
        )
    rec_tables = recorded.get("tables", {})
    for name, info in computed["tables"].items():
        if name not in rec_tables:
            errors.append(f"Unregistered table on disk: {name}")
        elif rec_tables[name].get("sha256") != info["sha256"]:
            errors.append(
                f"Checksum mismatch for {name}: recorded={rec_tables[name].get('sha256')} computed={info['sha256']}"
            )
    for name in rec_tables:
        if name not in computed["tables"]:
            errors.append(f"Missing table listed in manifest: {name}")
    errors.extend(verify_clinical_integrity(kb_dir))
    return len(errors) == 0, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile or verify Cube Core v3.2 knowledge manifest.")
    parser.add_argument("--verify", action="store_true", help="Verify manifest checksums and invariants instead of writing.")
    args = parser.parse_args()

    if args.verify:
        ok, errors = verify_manifest(KB_DIR)
        if ok:
            print(f"OK: Cube KB manifest v{KB_VERSION} + clinical invariants verified ({MANIFEST_PATH})")
            return 0
        print("ERROR: Cube KB manifest verification failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    integrity_errors = verify_clinical_integrity(KB_DIR)
    if integrity_errors:
        print("ERROR: Refusing to compile manifest due to clinical integrity errors:", file=sys.stderr)
        for err in integrity_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    manifest = build_manifest(KB_DIR)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {MANIFEST_PATH} ({manifest['table_count']} tables, kb_version={KB_VERSION}, bundle_sha256={manifest['bundle_sha256'][:16]}...)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
