"""Reproducible utility to fetch official DDInter 2.0 ATC CSVs (CC BY-NC-SA 4.0) and load SQLite fallback.

Usage (from project root):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\fetch_ddinter.py

Note: DDInter 2.0 data is licensed under CC BY-NC-SA 4.0 (strictly non-commercial).
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import sys
import urllib.error
import urllib.request

# Ensure backend/app is importable
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.data.ddi_curated import ingest_ddinter_csvs
from app.db import init_db

ATC_CODES = ["A", "B", "C", "D", "G", "H", "J", "L", "M", "N", "P", "R", "S", "V"]
BASE_URL = "https://ddinter2.scbdd.com/static/media/download/ddinter_downloads_code_{code}.csv"


def main() -> int:
    target_dir = settings.ddinter_csv_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    downloaded = 0

    for code in ATC_CODES:
        url = BASE_URL.format(code=code)
        dest = target_dir / f"ddinter_downloads_code_{code}.csv"
        print(f"Downloading {url} -> {dest.name} ...")
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": f"DrugsConcomitantPascal/{settings.app_version} (non-commercial research)"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read()
            if b"Drug_A" not in raw[:512]:
                print(f"  [WARN] Unexpected CSV header for ATC {code}; skipping.")
                continue
            dest.write_bytes(raw)
            digest = hashlib.sha256(raw).hexdigest()[:16]
            print(f"  OK ({len(raw):,} bytes, sha256={digest}...)")
            downloaded += 1
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"  [WARN] Could not fetch ATC {code}: {exc}")

    init_db()
    ingested = ingest_ddinter_csvs(target_dir)
    print(f"\nFinished: {downloaded} CSV file(s) downloaded, {ingested:,} DDInter pairs active in SQLite.")
    return 0 if ingested > 0 or downloaded > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
