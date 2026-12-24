"""AEMPS CIMA (Spain) active supply-shortage index loader (Clean-Room RISP).

Combines the committed weekly snapshot (`cima_shortages_snapshot.json`) with any live SQLite
`cube_cima_profiles` rows so replacement candidates in `regimen_optimizer.py` are always
shortage-aware for Spain (`country_iso2 == "ES"`).
"""

from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
import sqlite3

from app.config import settings

SNAPSHOT_PATH = Path(__file__).resolve().parent / "cima_shortages_snapshot.json"


@lru_cache(maxsize=1)
def _load_snapshot_shortage_inns() -> frozenset[str]:
    if not SNAPSHOT_PATH.exists():
        return frozenset()
    try:
        data = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        inns = data.get("shortage_inns") or []
        return frozenset(str(x).strip().lower() for x in inns if str(x).strip())
    except Exception:
        return frozenset()


def get_active_cima_shortage_inns() -> set[str]:
    """Return canonical lowercase INN_EN set with active Spain CIMA shortages (`psum`)."""
    out = set(_load_snapshot_shortage_inns())
    db_path = settings.sqlite_path
    if db_path.exists() and db_path.stat().st_size > 0:
        try:
            conn = sqlite3.connect(str(db_path), timeout=1.5)
            try:
                rows = conn.execute("SELECT drug_inn_en, payload_json FROM cube_cima_profiles").fetchall()
                for inn_raw, payload_raw in rows:
                    try:
                        payload = json.loads(payload_raw)
                    except Exception:
                        continue
                    if payload.get("has_supply_shortage"):
                        canon = str(inn_raw or "").strip().lower()
                        if canon:
                            out.add(canon)
            except sqlite3.Error:
                pass
            finally:
                conn.close()
        except sqlite3.Error:
            pass
    return out
