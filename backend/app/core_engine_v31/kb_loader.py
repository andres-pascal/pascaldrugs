"""Versioned knowledge-table loader with SHA-256 manifest verification (0% PHI)."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

KB_DIR = Path(__file__).resolve().parents[1] / "knowledge_tables"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@lru_cache(maxsize=1)
def get_manifest_status() -> dict[str, Any]:
    manifest_path = KB_DIR / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Cube KB manifest missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verified = True
    mismatches: list[str] = []
    for filename, meta in manifest.get("tables", {}).items():
        fpath = KB_DIR / filename
        if not fpath.exists():
            verified = False
            mismatches.append(f"missing:{filename}")
            continue
        actual_hash = _sha256_file(fpath)
        if actual_hash != meta.get("sha256"):
            verified = False
            mismatches.append(f"checksum_mismatch:{filename}")
    return {
        "kb_version": manifest.get("kb_version", "3.1.0"),
        "engine_compatibility": manifest.get("engine_compatibility", "core_engine_v31"),
        "phi_policy": manifest.get("phi_policy", "0_PERCENT_PHI_STATIC_REFERENCE_ONLY"),
        "bundle_sha256": manifest.get("bundle_sha256", ""),
        "table_count": manifest.get("table_count", 0),
        "verified": verified,
        "mismatches": mismatches,
        "tables": manifest.get("tables", {}),
    }


@lru_cache(maxsize=1)
def get_kb_bundle() -> dict[str, Any]:
    status = get_manifest_status()
    if not status["verified"]:
        raise RuntimeError(
            f"Cube knowledge tables failed SHA-256 verification: {status['mismatches']}"
        )
    bundle: dict[str, Any] = {"manifest": status}
    for filename in status["tables"]:
        fpath = KB_DIR / filename
        data = json.loads(fpath.read_text(encoding="utf-8"))
        bundle[data.get("table_name", fpath.stem)] = data
    return bundle
