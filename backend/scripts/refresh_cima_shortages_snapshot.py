"""Refresh `backend/app/data/cima_shortages_snapshot.json` from local SQLite cube or live AEMPS CIMA RISP API.

Clean-Room commercial source: AEMPS CIMA public REST API (Ley 37/2007 RISP España).
Usage:
  python scripts/refresh_cima_shortages_snapshot.py --from-db
  python scripts/refresh_cima_shortages_snapshot.py --live --limit 250 --delay 0.15
"""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys
import time
import urllib.parse
import urllib.request

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.data.drugs_es import DRUG_BY_INN_EN, DRUG_CATALOG

OUT_PATH = BACKEND_DIR / "app" / "data" / "cima_shortages_snapshot.json"


def _extract_from_db(db_path: Path) -> set[str]:
    shortages: set[str] = set()
    if not db_path.exists():
        return shortages
    conn = sqlite3.connect(str(db_path), timeout=5.0)
    try:
        rows = conn.execute("SELECT drug_inn_en, payload_json FROM cube_cima_profiles").fetchall()
        for inn_raw, payload_raw in rows:
            try:
                data = json.loads(payload_raw)
            except Exception:
                continue
            if data.get("has_supply_shortage"):
                canon = str(inn_raw or "").strip().lower()
                if canon in DRUG_BY_INN_EN:
                    shortages.add(canon)
    except sqlite3.Error:
        pass
    finally:
        conn.close()
    return shortages


def _fetch_cima_live_shortages(limit: int, delay: float) -> set[str]:
    shortages: set[str] = set()
    # Prioritize drugs with curated DDI/posology/common clinical use
    candidates = [d for d in DRUG_CATALOG if d.product_category != "supplement"]
    if limit > 0:
        candidates = candidates[:limit]

    headers = {"User-Agent": f"ConcomitantPascal/{settings.app_version} (Clean-Room RISP CIMA refresh)"}
    for idx, entry in enumerate(candidates):
        query_name = entry.inn_es.split("(")[0].strip()
        if not query_name:
            continue
        url = f"{settings.cima_base_url.rstrip('/')}/medicamentos?practiv1={urllib.parse.quote(query_name)}"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                if resp.status == 200:
                    payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
                    results = payload.get("resultados") or []
                    # Mark shortage only if majority of commercialized oral/standard presentations report psum=True
                    commercialized = [r for r in results if r.get("comerc")]
                    if commercialized:
                        psum_count = sum(1 for r in commercialized if r.get("psum"))
                        if psum_count > 0 and (psum_count / len(commercialized)) >= 0.5:
                            shortages.add(entry.inn_en.lower())
        except Exception:
            pass
        if delay > 0 and idx + 1 < len(candidates):
            time.sleep(delay)
    return shortages


def main() -> int:
    parser = argparse.ArgumentParser(description="Refresh AEMPS CIMA shortages snapshot JSON (Clean-Room RISP).")
    parser.add_argument("--from-db", action="store_true", help="Extract shortages from local pascal_cache.db")
    parser.add_argument("--live", action="store_true", help="Query live AEMPS CIMA public REST API")
    parser.add_argument("--limit", type=int, default=400, help="Max drugs to query in --live mode (0 = all)")
    parser.add_argument("--delay", type=float, default=0.15, help="Delay between CIMA requests in seconds")
    args = parser.parse_args()

    shortages: set[str] = set()
    if args.live:
        shortages = _fetch_cima_live_shortages(limit=args.limit, delay=args.delay)
    else:
        shortages = _extract_from_db(settings.sqlite_path)

    payload = {
        "schema_version": "1.0.0",
        "source": "AEMPS CIMA (Ley 37/2007 RISP España)",
        "refreshed_iso": date.today().isoformat(),
        "shortage_count": len(shortages),
        "shortage_inns": sorted(shortages),
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(shortages)} active CIMA shortage INNs, refreshed_iso={payload['refreshed_iso']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
