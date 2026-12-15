"""Idempotent startup seed for Pascal Curated Knowledge Cube (Docker & fresh deployments).

Ensures `/app/data/pascal_cache.db` NEVER boots empty on a fresh volume:
1. If target SQLite DB does not exist (or has 0 ddinter_pairs) and `/app/seed/pascal_cache.db` exists,
   copies the pre-warmed Curated Knowledge Cube atomically into `PASCAL_SQLITE_PATH`.
2. Runs `init_db()` and `ingest_ddinter_csvs()` (idempotent SHA-256 check) so DDInter 2.0 pairs
   are always present even when building from raw CSVs alone.
"""

from __future__ import annotations

from pathlib import Path
import os
import shutil
import sqlite3
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.data.ddi_curated import ingest_ddinter_csvs
from app.db import cache_stats, init_db


def _ddinter_count(db_path: Path) -> int:
    if not db_path.exists() or db_path.stat().st_size == 0:
        return 0
    try:
        conn = sqlite3.connect(str(db_path), timeout=3.0)
        try:
            row = conn.execute("SELECT COUNT(*) FROM ddinter_pairs").fetchone()
            return int(row[0]) if row else 0
        finally:
            conn.close()
    except sqlite3.Error:
        return 0


def _has_cube_rows(db_path: Path) -> bool:
    if not db_path.exists() or db_path.stat().st_size == 0:
        return False
    try:
        conn = sqlite3.connect(str(db_path), timeout=3.0)
        try:
            for table in ("cube_cima_profiles", "cube_faers_profiles", "cube_cpic_profiles", "cube_openfda_labels"):
                try:
                    row = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
                    if row and int(row[0]) > 0:
                        return True
                except sqlite3.Error:
                    continue
            return False
        finally:
            conn.close()
    except sqlite3.Error:
        return False


def bootstrap_cube() -> dict:
    target = settings.sqlite_path
    target.parent.mkdir(parents=True, exist_ok=True)

    seed_candidates = [
        Path("/app/seed/pascal_cache.db"),
        BACKEND_DIR / "seed" / "pascal_cache.db",
    ]
    if not _has_cube_rows(target):
        for seed in seed_candidates:
            if seed.exists() and seed.stat().st_size > 0 and seed.resolve() != target.resolve():
                tmp = target.with_suffix(".db.seedtmp")
                shutil.copy2(seed, tmp)
                tmp.replace(target)
                print(f"[bootstrap_cube] Copied pre-warmed Curated Knowledge Cube from {seed} -> {target}")
                break

    init_db(target)
    if settings.enable_ddinter and _ddinter_count(target) == 0:
        csv_files = list(settings.ddinter_csv_dir.glob("*.csv")) if settings.ddinter_csv_dir.exists() else []
        if not csv_files and os.getenv("PASCAL_BOOTSTRAP_DOWNLOAD_DDINTER", "false").lower() == "true":
            print("[bootstrap_cube] No local DDInter CSVs found; downloading DDInter 2.0 ATC datasets once...")
            from scripts.refresh_knowledge_cube import _refresh_ddinter
            _refresh_ddinter()
        else:
            ingested = ingest_ddinter_csvs(settings.ddinter_csv_dir)
            print(f"[bootstrap_cube] Ingested {ingested:,} DDInter 2.0 pairs from {settings.ddinter_csv_dir}")

    stats = cache_stats(target)
    print(
        f"[bootstrap_cube] Ready (commercial_clean_cube={not settings.enable_ddinter}): "
        f"faers={stats['cube_faers_drugs']} cima={stats['cube_cima_drugs']} cpic={stats['cube_cpic_drugs']}"
    )
    return stats


if __name__ == "__main__":
    bootstrap_cube()
