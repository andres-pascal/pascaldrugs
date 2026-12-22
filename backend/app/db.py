"""SQLite WAL-mode Curated Knowledge Cube, DDInter store, cache & 0%-PHI gap queue."""

import asyncio
from contextlib import closing
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
import sqlite3
import time
from typing import Any

from app.config import settings

logger = logging.getLogger("pascal.db")

_UNRESOLVED_SANITIZE_RE = re.compile(r"[^a-záéíóúüñA-ZÁÉÍÓÚÜÑ\s\-/]")


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or settings.sqlite_path
    conn = sqlite3.connect(str(path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def init_db(db_path: Path | None = None) -> None:
    path = db_path or settings.sqlite_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(_connect(path)) as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS api_cache (
                cache_key TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at REAL NOT NULL,
                expires_at REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_api_cache_expires
            ON api_cache (expires_at)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ddinter_pairs (
                drug_a_norm TEXT NOT NULL,
                drug_b_norm TEXT NOT NULL,
                severity TEXT NOT NULL,
                ddinter_id_a TEXT,
                ddinter_id_b TEXT,
                PRIMARY KEY (drug_a_norm, drug_b_norm)
            )
            """
        )
        # --- v0.8.0 Curated Knowledge Cube tables (offline-first, periodically refreshed) ---
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cube_metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cube_faers_profiles (
                drug_inn_en TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                updated_at_iso TEXT NOT NULL,
                PRIMARY KEY (drug_inn_en, scope_key)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cube_cima_profiles (
                drug_inn_en TEXT PRIMARY KEY,
                payload_json TEXT NOT NULL,
                updated_at_iso TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cube_cpic_snapshots (
                drug_inn_en TEXT PRIMARY KEY,
                payload_json TEXT NOT NULL,
                updated_at_iso TEXT NOT NULL
            )
            """
        )
        # 100% Anonymous 0%-PHI gap queue (only bare normalized drug strings + monthly hit count)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS unresolved_term_counts (
                term_norm TEXT NOT NULL,
                month_iso TEXT NOT NULL,
                hit_count INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (term_norm, month_iso)
            )
            """
        )
        # 100% Anonymous 0%-PHI pilot feedback aggregate counters (ZERO free text, ZERO user IDs!)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pilot_feedback_counts (
                month_iso TEXT NOT NULL,
                role TEXT NOT NULL,
                country_iso2 TEXT NOT NULL,
                helpfulness INTEGER NOT NULL,
                category TEXT NOT NULL,
                hit_count INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (month_iso, role, country_iso2, helpfulness, category)
            )
            """
        )
        # Ensure baseline cube_metadata exists
        conn.execute(
            "INSERT OR IGNORE INTO cube_metadata (key, value) VALUES ('cube_version', ?)",
            (settings.cube_version,),
        )
        conn.execute(
            "INSERT OR IGNORE INTO cube_metadata (key, value) VALUES ('refresh_cadence', ?)",
            (settings.cube_refresh_cadence,),
        )
        conn.execute(
            "INSERT OR IGNORE INTO cube_metadata (key, value) VALUES ('knowledge_last_reviewed_iso', ?)",
            (settings.knowledge_last_reviewed_iso,),
        )
        # Prune expired ephemeral cache rows cleanly on startup
        conn.execute("DELETE FROM api_cache WHERE expires_at < ?", (time.time(),))
        conn.commit()


def cache_get(cache_key: str, db_path: Path | None = None) -> Any | None:
    now = time.time()
    try:
        with closing(_connect(db_path)) as conn:
            row = conn.execute(
                "SELECT payload_json, expires_at FROM api_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
            if not row:
                return None
            if row["expires_at"] < now:
                conn.execute("DELETE FROM api_cache WHERE cache_key = ?", (cache_key,))
                conn.commit()
                return None
            return json.loads(row["payload_json"])
    except (sqlite3.Error, ValueError) as exc:
        logger.warning("SQLite cache_get failed for %s: %s", cache_key, exc)
        return None


def cache_set(
    cache_key: str,
    source: str,
    payload: Any,
    ttl_seconds: int,
    db_path: Path | None = None,
) -> None:
    now = time.time()
    try:
        with closing(_connect(db_path)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO api_cache (cache_key, source, payload_json, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (cache_key, source, json.dumps(payload), now, now + ttl_seconds),
            )
            count = conn.execute("SELECT COUNT(*) FROM api_cache").fetchone()[0]
            if count > settings.max_cache_entries:
                excess = int(count - settings.max_cache_entries + 200)
                conn.execute("DELETE FROM api_cache WHERE expires_at < ?", (now,))
                conn.execute(
                    """
                    DELETE FROM api_cache WHERE cache_key IN (
                        SELECT cache_key FROM api_cache ORDER BY created_at ASC LIMIT ?
                    )
                    """,
                    (excess,),
                )
            conn.commit()
    except sqlite3.Error as exc:
        logger.warning("SQLite cache_set failed for %s: %s", cache_key, exc)


async def async_cache_get(cache_key: str, db_path: Path | None = None) -> Any | None:
    return await asyncio.to_thread(cache_get, cache_key, db_path)


async def async_cache_set(
    cache_key: str,
    source: str,
    payload: Any,
    ttl_seconds: int,
    db_path: Path | None = None,
) -> None:
    await asyncio.to_thread(cache_set, cache_key, source, payload, ttl_seconds, db_path)


# --- Curated Knowledge Cube Helpers ---

def set_cube_metadata(updates: dict[str, str], db_path: Path | None = None) -> None:
    if not updates:
        return
    try:
        with closing(_connect(db_path)) as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO cube_metadata (key, value) VALUES (?, ?)",
                [(k, str(v)) for k, v in updates.items()],
            )
            conn.commit()
    except sqlite3.Error as exc:
        logger.warning("SQLite set_cube_metadata failed: %s", exc)


def get_cube_metadata(db_path: Path | None = None) -> dict[str, str]:
    try:
        with closing(_connect(db_path)) as conn:
            rows = conn.execute("SELECT key, value FROM cube_metadata").fetchall()
            return {r["key"]: r["value"] for r in rows}
    except sqlite3.Error:
        return {}


def cube_upsert_faers(
    drug_inn_en: str,
    scope_key: str,
    payload: dict[str, Any],
    db_path: Path | None = None,
) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        with closing(_connect(db_path)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO cube_faers_profiles (drug_inn_en, scope_key, payload_json, updated_at_iso)
                VALUES (?, ?, ?, ?)
                """,
                (drug_inn_en.strip().lower(), scope_key.strip().lower(), json.dumps(payload), now_iso),
            )
            conn.commit()
    except sqlite3.Error as exc:
        logger.warning("cube_upsert_faers failed for %s: %s", drug_inn_en, exc)


def cube_get_faers(
    drug_inn_en: str,
    scope_key: str,
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    try:
        with closing(_connect(db_path)) as conn:
            row = conn.execute(
                "SELECT payload_json FROM cube_faers_profiles WHERE drug_inn_en = ? AND scope_key = ?",
                (drug_inn_en.strip().lower(), scope_key.strip().lower()),
            ).fetchone()
            return json.loads(row["payload_json"]) if row else None
    except (sqlite3.Error, ValueError):
        return None


async def async_cube_get_faers(
    drug_inn_en: str,
    scope_key: str,
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    return await asyncio.to_thread(cube_get_faers, drug_inn_en, scope_key, db_path)


def cube_upsert_cima(
    drug_inn_en: str,
    payload: dict[str, Any],
    db_path: Path | None = None,
) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        with closing(_connect(db_path)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO cube_cima_profiles (drug_inn_en, payload_json, updated_at_iso)
                VALUES (?, ?, ?)
                """,
                (drug_inn_en.strip().lower(), json.dumps(payload), now_iso),
            )
            conn.commit()
    except sqlite3.Error as exc:
        logger.warning("cube_upsert_cima failed for %s: %s", drug_inn_en, exc)


def cube_get_cima(drug_inn_en: str, db_path: Path | None = None) -> dict[str, Any] | None:
    try:
        with closing(_connect(db_path)) as conn:
            row = conn.execute(
                "SELECT payload_json FROM cube_cima_profiles WHERE drug_inn_en = ?",
                (drug_inn_en.strip().lower(),),
            ).fetchone()
            return json.loads(row["payload_json"]) if row else None
    except (sqlite3.Error, ValueError):
        return None


async def async_cube_get_cima(drug_inn_en: str, db_path: Path | None = None) -> dict[str, Any] | None:
    return await asyncio.to_thread(cube_get_cima, drug_inn_en, db_path)


def cube_upsert_cpic(
    drug_inn_en: str,
    payload: dict[str, Any],
    db_path: Path | None = None,
) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        with closing(_connect(db_path)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO cube_cpic_snapshots (drug_inn_en, payload_json, updated_at_iso)
                VALUES (?, ?, ?)
                """,
                (drug_inn_en.strip().lower(), json.dumps(payload), now_iso),
            )
            conn.commit()
    except sqlite3.Error as exc:
        logger.warning("cube_upsert_cpic failed for %s: %s", drug_inn_en, exc)


def cube_get_cpic(drug_inn_en: str, db_path: Path | None = None) -> dict[str, Any] | None:
    try:
        with closing(_connect(db_path)) as conn:
            row = conn.execute(
                "SELECT payload_json FROM cube_cpic_snapshots WHERE drug_inn_en = ?",
                (drug_inn_en.strip().lower(),),
            ).fetchone()
            return json.loads(row["payload_json"]) if row else None
    except (sqlite3.Error, ValueError):
        return None


async def async_cube_get_cpic(drug_inn_en: str, db_path: Path | None = None) -> dict[str, Any] | None:
    return await asyncio.to_thread(cube_get_cpic, drug_inn_en, db_path)


def cube_get_all_batch(
    drug_inns: list[str],
    include_adult_faers: bool = True,
    db_path: Path | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Single-connection SQLite batch fetch for up to 40+ drugs (eliminates N*4 connection fanout on VPS)."""
    clean_inns = sorted({inn.strip().lower() for inn in drug_inns if inn and inn.strip()})
    if not clean_inns:
        return {}, {}, {}, {}
    faers_adult: dict[str, dict[str, Any]] = {}
    faers_label: dict[str, dict[str, Any]] = {}
    cima_map: dict[str, dict[str, Any]] = {}
    cpic_map: dict[str, dict[str, Any]] = {}
    placeholders = ",".join("?" for _ in clean_inns)
    try:
        with closing(_connect(db_path)) as conn:
            if include_adult_faers:
                rows = conn.execute(
                    f"SELECT drug_inn_en, scope_key, payload_json FROM cube_faers_profiles WHERE drug_inn_en IN ({placeholders}) AND scope_key IN ('global_adult', 'label')",
                    clean_inns,
                ).fetchall()
            else:
                rows = conn.execute(
                    f"SELECT drug_inn_en, scope_key, payload_json FROM cube_faers_profiles WHERE drug_inn_en IN ({placeholders}) AND scope_key = 'label'",
                    clean_inns,
                ).fetchall()
            for r in rows:
                try:
                    payload = json.loads(r["payload_json"])
                except ValueError:
                    continue
                if r["scope_key"] == "global_adult":
                    faers_adult[r["drug_inn_en"]] = payload
                elif r["scope_key"] == "label":
                    faers_label[r["drug_inn_en"]] = payload

            for r in conn.execute(
                f"SELECT drug_inn_en, payload_json FROM cube_cima_profiles WHERE drug_inn_en IN ({placeholders})",
                clean_inns,
            ).fetchall():
                try:
                    cima_map[r["drug_inn_en"]] = json.loads(r["payload_json"])
                except ValueError:
                    continue

            for r in conn.execute(
                f"SELECT drug_inn_en, payload_json FROM cube_cpic_snapshots WHERE drug_inn_en IN ({placeholders})",
                clean_inns,
            ).fetchall():
                try:
                    cpic_map[r["drug_inn_en"]] = json.loads(r["payload_json"])
                except ValueError:
                    continue
    except sqlite3.Error:
        pass
    return faers_adult, faers_label, cima_map, cpic_map


async def async_cube_get_all_batch(
    drug_inns: list[str],
    include_adult_faers: bool = True,
    db_path: Path | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    return await asyncio.to_thread(cube_get_all_batch, drug_inns, include_adult_faers, db_path)


_PHI_REJECT_RAW_RE = re.compile(r"(@|://|\bwww\.|\d{5,})", re.IGNORECASE)
_DOSE_SUFFIX_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:mg|mcg|ug|g|ml|ui|%)\b", re.IGNORECASE)


def _sanitize_unresolved_term_no_phi(raw_term: str) -> str | None:
    """Strictly sanitize a drug token before anonymous frequency counting (0% PHI: reject emails, URLs, phones/IDs BEFORE stripping)."""
    raw = (raw_term or "").strip()
    if not raw or len(raw) > 80:
        return None
    if _PHI_REJECT_RAW_RE.search(raw):
        return None
    without_dose = _DOSE_SUFFIX_RE.sub(" ", raw.lower())
    cleaned = _UNRESOLVED_SANITIZE_RE.sub(" ", without_dose)
    cleaned = " ".join(cleaned.split())
    if len(cleaned) < 3 or len(cleaned) > 32:
        return None
    # Reject anything that looks like a phrase/sentence (>3 words) to avoid accidental free text
    if len(cleaned.split()) > 3:
        return None
    return cleaned


def record_unresolved_term_anonymous(raw_term: str, db_path: Path | None = None) -> None:
    """Increment an anonymous monthly counter for an unrecognized medication name (0% PHI)."""
    norm = _sanitize_unresolved_term_no_phi(raw_term)
    if not norm:
        return
    month_iso = datetime.now(timezone.utc).strftime("%Y-%m")
    try:
        with closing(_connect(db_path)) as conn:
            conn.execute(
                """
                INSERT INTO unresolved_term_counts (term_norm, month_iso, hit_count)
                VALUES (?, ?, 1)
                ON CONFLICT(term_norm, month_iso) DO UPDATE SET hit_count = hit_count + 1
                """,
                (norm, month_iso),
            )
            conn.commit()
    except sqlite3.Error:
        pass


async def async_record_unresolved_terms(raw_terms: list[str], db_path: Path | None = None) -> None:
    if not raw_terms:
        return
    for term in raw_terms[:6]:
        await asyncio.to_thread(record_unresolved_term_anonymous, term, db_path)


def get_top_unresolved_terms(
    limit: int = 30,
    min_hits: int = 1,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    try:
        with closing(_connect(db_path)) as conn:
            rows = conn.execute(
                """
                SELECT term_norm, SUM(hit_count) AS total_hits, MAX(month_iso) AS last_month
                FROM unresolved_term_counts
                GROUP BY term_norm
                HAVING SUM(hit_count) >= ?
                ORDER BY total_hits DESC, term_norm ASC
                LIMIT ?
                """,
                (max(1, int(min_hits)), limit),
            ).fetchall()
            return [
                {"term": r["term_norm"], "hits": int(r["total_hits"]), "last_month": r["last_month"]}
                for r in rows
            ]
    except sqlite3.Error:
        return []


_DDINTER_SYNONYMS: dict[str, tuple[str, ...]] = {
    "aspirin": ("acetylsalicylic acid", "aspirin"),
    "glibenclamide": ("glyburide", "glibenclamide"),
    "rifampin": ("rifampicin", "rifampin"),
    "mycophenolate": ("mycophenolic acid", "mycophenolate mofetil", "mycophenolate"),
    "lithium": ("lithium carbonate", "lithium"),
    "alendronate": ("alendronic acid", "alendronate"),
    "st johns wort": ("st. john's wort", "hypericum perforatum", "st johns wort"),
    "nirmatrelvir/ritonavir": ("ritonavir", "nirmatrelvir"),
    "insulin": ("insulin human", "insulin glargine", "insulin"),
    "oral contraceptive": ("ethinylestradiol", "levonorgestrel"),
    "progestin only pill": ("desogestrel", "drospirenone", "levonorgestrel"),
    "vitamin d": ("cholecalciferol", "calcifediol", "ergocalciferol"),
    "magnesium": ("magnesium oxide", "magnesium hydroxide", "magnesium"),
    "zinc": ("zinc sulfate", "zinc"),
    "ferrous sulfate": ("ferrous sulfate", "iron", "ferrous fumarate"),
    "calcium carbonate": ("calcium carbonate", "calcium"),
    "methimazole": ("methimazole", "thiamazole"),
    "beclometasone": ("beclomethasone", "beclometasone"),
    "salbutamol": ("salbutamol", "albuterol"),
    "acetaminophen": ("acetaminophen", "paracetamol"),
    "metamizole": ("metamizole", "dipyrone"),
    "scopolamine butylbromide": ("hyoscine butylbromide", "scopolamine"),
    "clavulanic acid": ("clavulanic acid", "clavulanate"),
    "valproic acid": ("valproic acid", "valproate"),
    "folic acid": ("folic acid",),
    "vitamin b12": ("cyanocobalamin", "hydroxocobalamin"),
    "potassium chloride": ("potassium chloride", "potassium"),
    "sacubitril/valsartan": ("valsartan", "sacubitril"),
    "levomepromazine": ("methotrimeprazine", "levomepromazine"),
    "risedronate": ("risedronic acid", "risedronate"),
    "ibandronate": ("ibandronate", "ibandronic acid"),
    "mesalazine": ("mesalazine", "mesalamine"),
    "ursodeoxycholic acid": ("ursodeoxycholic acid", "ursodiol"),
    "glycopyrronium": ("glycopyrronium", "glycopyrrolate"),
    "tenofovir alafenamide": ("tenofovir alafenamide", "tenofovir"),
    "pyridoxine": ("pyridoxine", "vitamin b6"),
}

_DDINTER_SEV_RANK = {"major": 3, "moderate": 2, "minor": 1, "unknown": 0}


def lookup_ddinter_pairs_batch(
    pairs: list[tuple[str, str]],
    db_path: Path | None = None,
) -> dict[tuple[str, str], dict[str, str]]:
    """Batch lookup of normalized drug pairs with INN-to-DDInter synonym bridging."""
    if not pairs:
        return {}
    # Map every expanded DDInter query pair back to the original canonical pair key
    query_to_originals: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for raw_a, raw_b in pairs:
        orig_key = tuple(sorted([raw_a.strip().lower(), raw_b.strip().lower()]))
        a_syns = _DDINTER_SYNONYMS.get(orig_key[0], (orig_key[0],))
        b_syns = _DDINTER_SYNONYMS.get(orig_key[1], (orig_key[1],))
        for sa in a_syns:
            for sb in b_syns:
                if sa == sb:
                    continue
                q_key = tuple(sorted([sa, sb]))
                query_to_originals.setdefault(q_key, []).append(orig_key)

    norm_pairs = sorted(query_to_originals.keys())
    if not norm_pairs:
        return {}

    results: dict[tuple[str, str], dict[str, str]] = {}
    try:
        with closing(_connect(db_path)) as conn:
            # Chunk queries to stay safely below SQLite parameter limit
            chunk_size = 200
            for start in range(0, len(norm_pairs), chunk_size):
                chunk = norm_pairs[start : start + chunk_size]
                placeholders = " OR ".join("(drug_a_norm = ? AND drug_b_norm = ?)" for _ in chunk)
                params: list[str] = []
                for a, b in chunk:
                    params.extend([a, b])
                rows = conn.execute(
                    f"SELECT drug_a_norm, drug_b_norm, severity, ddinter_id_a, ddinter_id_b FROM ddinter_pairs WHERE {placeholders}",
                    params,
                ).fetchall()
                for row in rows:
                    q_key = (row["drug_a_norm"], row["drug_b_norm"])
                    hit = {
                        "severity": row["severity"],
                        "ddinter_id_a": row["ddinter_id_a"] or "",
                        "ddinter_id_b": row["ddinter_id_b"] or "",
                    }
                    for orig_key in query_to_originals.get(q_key, []):
                        prev = results.get(orig_key)
                        if prev is None or _DDINTER_SEV_RANK.get(hit["severity"].lower(), 0) > _DDINTER_SEV_RANK.get(prev["severity"].lower(), 0):
                            results[orig_key] = hit
    except sqlite3.Error as exc:
        logger.warning("SQLite lookup_ddinter_pairs_batch failed: %s", exc)
    return results


def lookup_ddinter_pair(drug_a: str, drug_b: str, db_path: Path | None = None) -> dict[str, str] | None:
    res = lookup_ddinter_pairs_batch([(drug_a, drug_b)], db_path=db_path)
    key = tuple(sorted([drug_a.strip().lower(), drug_b.strip().lower()]))
    return res.get(key)


_OPENFDA_SPL_CONTRA_RE = re.compile(
    r"\b(?:contraindicated|do\s+not\s+co-?administer|avoid\s+concomitant|avoid\s+co-?administration|avoid\s+use\s+with)\b",
    re.IGNORECASE,
)


_SPL_EXCERPTS_CACHE: dict[tuple[str, float], dict[str, str]] = {}
_SPL_PAIR_RESULT_CACHE: dict[tuple[str, float, str, str], dict[str, Any] | None] = {}


def _load_spl_excerpts_cached(db_path: Path | None = None) -> tuple[tuple[str, float], dict[str, str]]:
    """Load static offline OpenFDA SPL section-7 excerpts once per DB mtime (cuts 506 ms -> <1 ms)."""
    eff = db_path or settings.sqlite_path
    try:
        mtime = eff.stat().st_mtime if eff.exists() else 0.0
    except OSError:
        mtime = 0.0
    cache_key = (str(eff), mtime)
    cached = _SPL_EXCERPTS_CACHE.get(cache_key)
    if cached is not None:
        return cache_key, cached
    excerpts_by_inn: dict[str, str] = {}
    try:
        with closing(_connect(db_path)) as conn:
            rows = conn.execute(
                "SELECT drug_inn_en, payload_json FROM cube_faers_profiles WHERE scope_key = 'label'"
            ).fetchall()
            for row in rows:
                try:
                    payload = json.loads(row["payload_json"])
                    excerpt = str(payload.get("drug_interactions_excerpt") or "").strip()
                    if excerpt:
                        excerpts_by_inn[str(row["drug_inn_en"]).lower()] = excerpt
                except (ValueError, TypeError):
                    continue
    except sqlite3.Error as exc:
        logger.warning("lookup_openfda_spl_interaction_pairs_batch failed: %s", exc)
        return cache_key, {}
    if len(_SPL_EXCERPTS_CACHE) > 8:
        _SPL_EXCERPTS_CACHE.clear()
        _SPL_PAIR_RESULT_CACHE.clear()
    _SPL_EXCERPTS_CACHE[cache_key] = excerpts_by_inn
    return cache_key, excerpts_by_inn


def lookup_openfda_spl_interaction_pairs_batch(
    pairs: list[tuple[str, str]],
    db_path: Path | None = None,
) -> dict[tuple[str, str], dict[str, Any]]:
    """Commercial-clean OpenFDA Drug Label (SPL, US Public Domain) fallback for uncovered drug pairs."""
    if not pairs:
        return {}
    canonical_pairs = [tuple(sorted([a.strip().lower(), b.strip().lower()])) for a, b in pairs if a and b]
    if not canonical_pairs:
        return {}
    cache_key, excerpts_by_inn = _load_spl_excerpts_cached(db_path)
    if not excerpts_by_inn:
        return {}

    hits: dict[tuple[str, str], dict[str, Any]] = {}
    db_str, db_mtime = cache_key
    for a, b in canonical_pairs:
        if len(a) < 5 or len(b) < 5:
            continue
        p_key = (db_str, db_mtime, a, b)
        if p_key in _SPL_PAIR_RESULT_CACHE:
            res = _SPL_PAIR_RESULT_CACHE[p_key]
            if res is not None:
                hits[(a, b)] = res
            continue
        matched_excerpt: str | None = None
        matched_in_drug: str | None = None
        exc_a = excerpts_by_inn.get(a)
        if exc_a and re.search(rf"\b{re.escape(b)}\b", exc_a, re.IGNORECASE):
            matched_excerpt = exc_a
            matched_in_drug = a
        else:
            exc_b = excerpts_by_inn.get(b)
            if exc_b and re.search(rf"\b{re.escape(a)}\b", exc_b, re.IGNORECASE):
                matched_excerpt = exc_b
                matched_in_drug = b
        if matched_excerpt and matched_in_drug:
            is_major = bool(_OPENFDA_SPL_CONTRA_RE.search(matched_excerpt))
            hit_obj = {
                "severity": "major" if is_major else "moderate",
                "matched_in_drug": matched_in_drug,
                "excerpt": matched_excerpt[:340],
            }
            if len(_SPL_PAIR_RESULT_CACHE) < 20000:
                _SPL_PAIR_RESULT_CACHE[p_key] = hit_obj
            hits[(a, b)] = hit_obj
        else:
            if len(_SPL_PAIR_RESULT_CACHE) < 20000:
                _SPL_PAIR_RESULT_CACHE[p_key] = None
    return hits


def record_pilot_feedback_anonymous(
    role: str,
    country_iso2: str,
    helpfulness: int,
    category: str,
    db_path: Path | None = None,
) -> None:
    """Record 0%-PHI structured pilot feedback aggregate count (strict enums + 1-5 rating, zero free text)."""
    month_iso = datetime.now(timezone.utc).strftime("%Y-%m")
    safe_role = role.strip().lower()[:20]
    safe_country = country_iso2.strip().upper()[:2]
    safe_help = max(1, min(5, int(helpfulness)))
    safe_cat = category.strip().lower()[:32]
    try:
        with closing(_connect(db_path)) as conn:
            conn.execute(
                """
                INSERT INTO pilot_feedback_counts (month_iso, role, country_iso2, helpfulness, category, hit_count)
                VALUES (?, ?, ?, ?, ?, 1)
                ON CONFLICT(month_iso, role, country_iso2, helpfulness, category)
                DO UPDATE SET hit_count = hit_count + 1
                """,
                (month_iso, safe_role, safe_country, safe_help, safe_cat),
            )
            conn.commit()
    except sqlite3.Error as exc:
        logger.warning("record_pilot_feedback_anonymous failed: %s", exc)


def get_pilot_feedback_summary(db_path: Path | None = None) -> dict[str, Any]:
    """Return aggregate 0%-PHI pilot feedback counters for quality review."""
    try:
        with closing(_connect(db_path)) as conn:
            total_row = conn.execute("SELECT COALESCE(SUM(hit_count), 0) FROM pilot_feedback_counts").fetchone()
            avg_row = conn.execute(
                "SELECT COALESCE(SUM(helpfulness * hit_count) * 1.0 / NULLIF(SUM(hit_count), 0), 0.0) FROM pilot_feedback_counts"
            ).fetchone()
            by_cat = conn.execute(
                "SELECT category, SUM(hit_count) AS hits FROM pilot_feedback_counts GROUP BY category ORDER BY hits DESC"
            ).fetchall()
            by_country = conn.execute(
                "SELECT country_iso2, SUM(hit_count) AS hits FROM pilot_feedback_counts GROUP BY country_iso2 ORDER BY hits DESC"
            ).fetchall()
            return {
                "total_responses": int(total_row[0]) if total_row else 0,
                "avg_helpfulness": round(float(avg_row[0]), 2) if avg_row and avg_row[0] else None,
                "by_category": {r["category"]: int(r["hits"]) for r in by_cat},
                "by_country": {r["country_iso2"]: int(r["hits"]) for r in by_country},
            }
    except sqlite3.Error:
        return {"total_responses": 0, "avg_helpfulness": None, "by_category": {}, "by_country": {}}


def get_cube_existing_inns(table: str, db_path: Path | None = None) -> set[str]:
    """Return set of drug_inn_en already stored in a given Cube table (for incremental refresh)."""
    allowed = {
        "cima": "SELECT drug_inn_en FROM cube_cima_profiles",
        "cpic": "SELECT drug_inn_en FROM cube_cpic_snapshots",
        "faers": "SELECT DISTINCT drug_inn_en FROM cube_faers_profiles WHERE scope_key = 'global_adult'",
    }
    sql = allowed.get(table)
    if not sql:
        return set()
    try:
        with closing(_connect(db_path)) as conn:
            return {str(r[0]).lower() for r in conn.execute(sql).fetchall()}
    except sqlite3.Error:
        return set()


def cache_stats(db_path: Path | None = None) -> dict[str, Any]:
    now = time.time()
    with closing(_connect(db_path)) as conn:
        total = conn.execute("SELECT COUNT(*) FROM api_cache WHERE expires_at >= ?", (now,)).fetchone()[0]
        ddinter_count = conn.execute("SELECT COUNT(*) FROM ddinter_pairs").fetchone()[0]
        faers_count = conn.execute("SELECT COUNT(DISTINCT drug_inn_en) FROM cube_faers_profiles").fetchone()[0]
        cima_count = conn.execute("SELECT COUNT(*) FROM cube_cima_profiles").fetchone()[0]
        cpic_count = conn.execute("SELECT COUNT(*) FROM cube_cpic_snapshots").fetchone()[0]
        unres_count = conn.execute("SELECT COUNT(DISTINCT term_norm) FROM unresolved_term_counts").fetchone()[0]
        meta_rows = conn.execute("SELECT key, value FROM cube_metadata").fetchall()
        meta = {r["key"]: r["value"] for r in meta_rows}
    return {
        "active_cache_entries": int(total),
        "ddinter_pairs_loaded": int(ddinter_count),
        "cube_faers_drugs": int(faers_count),
        "cube_cima_drugs": int(cima_count),
        "cube_cpic_drugs": int(cpic_count),
        "unresolved_queue_terms": int(unres_count),
        "cube_version": meta.get("cube_version", settings.cube_version),
        "cube_last_refreshed_iso": meta.get("last_refreshed_iso", settings.knowledge_last_reviewed_iso),
        "cube_refresh_cadence": meta.get("refresh_cadence", settings.cube_refresh_cadence),
    }
