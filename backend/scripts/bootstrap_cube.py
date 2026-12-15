"""Idempotent startup seed for Pascal Clean-Room Commercial Knowledge Cube (Docker & fresh deployments).

Ensures `/app/data/pascal_cache.db` NEVER boots empty on a fresh volume without paying a redundant
full Python data-pack import before Uvicorn launches:
1. If target SQLite DB does not exist (or has 0 cube rows) and `/app/seed/pascal_cache.db` exists,
   copies the pre-warmed Clean-Room Curated Knowledge Cube atomically into `PASCAL_SQLITE_PATH`.
2. Runs `init_db()` cleanly (DDInter 2.0 CC BY-NC-SA permanently retired from runtime bootstrap).
"""

from __future__ import annotations

from pathlib import Path
import shutil
import sqlite3
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.db import cache_stats, init_db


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
                print(f"[bootstrap_cube] Copied pre-warmed Clean-Room Knowledge Cube from {seed} -> {target}")
                break

    init_db(target)
    stats = cache_stats(target)
    print(
        "[bootstrap_cube] Ready (commercial_clean_cube=True): "
        f"faers={stats['cube_faers_drugs']} cima={stats['cube_cima_drugs']} cpic={stats['cube_cpic_drugs']}"
    )
    return stats


if __name__ == "__main__":
    bootstrap_cube()
