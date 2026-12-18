"""Compile and verify SHA-256 checksums for versioned Cube v3.1 knowledge tables.

Usage:
    python backend/scripts/compile_cube_kb.py            # writes manifest.json
    python backend/scripts/compile_cube_kb.py --verify   # verifies manifest.json (exit 0/1)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

KB_DIR = Path(__file__).resolve().parents[1] / "app" / "knowledge_tables"
MANIFEST_PATH = KB_DIR / "manifest.json"
KB_VERSION = "3.1.0"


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
    return len(errors) == 0, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile or verify Cube v3.1 knowledge manifest.")
    parser.add_argument("--verify", action="store_true", help="Verify manifest checksums instead of writing.")
    args = parser.parse_args()

    if args.verify:
        ok, errors = verify_manifest(KB_DIR)
        if ok:
            print(f"OK: Cube KB manifest v{KB_VERSION} verified ({MANIFEST_PATH})")
            return 0
        print("ERROR: Cube KB manifest verification failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    manifest = build_manifest(KB_DIR)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {MANIFEST_PATH} ({manifest['table_count']} tables, bundle_sha256={manifest['bundle_sha256'][:16]}...)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
