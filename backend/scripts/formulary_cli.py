"""Institutional Stock Formulary Compiler & Validator (v2.43.0 · 0% PHI · Clean-Room).

Compiles a hospital, clinic, or pharmacy CSV/TSV arsenal file into a validated,
stateless `pascal-formulary-pack-v1` JSON file (<= 1,500 INNs) ready for 1-click
browser import into Concomitant Pascal — zero code fork, zero PHI, <30 min onboarding.

Usage:
    python scripts/formulary_cli.py compile ^
        --input hospital_stock.csv ^
        --output hospital_pack.json ^
        --institution "Hospital Clinico Demo" ^
        --country CL ^
        --mode preferred_overlay ^
        --ttl-hours 168

    python scripts/formulary_cli.py validate --input hospital_pack.json
"""

from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import io
import json
import re
import sys
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.data.drugs_es import (
    COMBO_CATALOG,
    DRUG_BY_INN_EN,
    find_local_drug,
    normalize_text,
)

FORMULARY_PACK_FORMAT = "pascal-formulary-pack-v1"
MAX_FORMULARY_ITEMS = 1500

_PHI_FORBIDDEN_COLUMNS: frozenset[str] = frozenset(
    {
        "paciente",
        "patient",
        "patient_name",
        "nombre_paciente",
        "rut",
        "run",
        "dni",
        "cedula",
        "curp",
        "nss",
        "ssn",
        "historia_clinica",
        "hc",
        "mrn",
        "dob",
        "fecha_nacimiento",
        "email",
        "correo",
        "telefono",
        "phone",
        "direccion",
        "address",
    }
)

_PHI_VALUE_RE = re.compile(
    r"(?i)([a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|\b\d{1,2}\.\d{3}\.\d{3}-[\dkK]\b|\b(?:mrn|hc|dni|rut)\s*[:=#]\s*\d+)"
)

_DRUG_COL_ALIASES: tuple[str, ...] = (
    "inn_en",
    "inn",
    "dci",
    "principio_activo",
    "medicamento",
    "farmaco",
    "drug",
    "drug_name",
    "nombre",
    "name",
    "molecula",
)

_STATUS_COL_ALIASES: tuple[str, ...] = (
    "status",
    "estado",
    "stock_status",
    "disponibilidad",
    "stock",
    "tier",
    "prioridad",
)

_PREFERRED_STATUSES: frozenset[str] = frozenset(
    {"preferred", "preferente", "preferido", "primera_linea", "1a_linea", "tier1", "tier_1", "first_line"}
)

_UNAVAILABLE_STATUSES: frozenset[str] = frozenset(
    {
        "unavailable",
        "out_of_stock",
        "out",
        "agotado",
        "quiebre",
        "sin_stock",
        "no_disponible",
        "excluido",
        "excluded",
        "suspended",
        "no",
        "0",
        "false",
    }
)

_STOCKED_STATUSES: frozenset[str] = frozenset(
    {"", "stocked", "in_stock", "stock", "disponible", "available", "activo", "active", "si", "yes", "1", "true", "formulary"}
)

_COMBO_BY_NORM: dict[str, tuple[str, ...]] = {}
for _combo in COMBO_CATALOG:
    _norm_brand = normalize_text(_combo.brand_display)
    if _norm_brand:
        _COMBO_BY_NORM[_norm_brand] = tuple(i.strip().lower() for i in _combo.ingredients_en if i.strip())
    for _al in getattr(_combo, "aliases", ()) or ():
        _na = normalize_text(_al)
        if _na:
            _COMBO_BY_NORM[_na] = tuple(i.strip().lower() for i in _combo.ingredients_en if i.strip())


def _resolve_raw_drug_to_inns(raw_name: str) -> list[str]:
    cleaned = (raw_name or "").strip()
    if not cleaned:
        return []
    low = cleaned.lower()
    if low in DRUG_BY_INN_EN:
        return [low]

    # Try normalizing combo / slash-separated FDCs first
    norm = normalize_text(cleaned)
    if norm in _COMBO_BY_NORM:
        return [i for i in _COMBO_BY_NORM[norm] if i in DRUG_BY_INN_EN]

    if "/" in cleaned or "+" in cleaned:
        parts = [p.strip() for p in re.split(r"[/+]", cleaned) if p.strip()]
        resolved_parts: list[str] = []
        for part in parts:
            # Strip common trailing strengths like "50 mg" or "500mg"
            base = re.sub(r"\s*\d+(?:[.,]\d+)?\s*(?:mg|mcg|ug|g|ml|ui|iu|%)\b.*$", "", part, flags=re.I).strip()
            hits = find_local_drug(base or part)
            if hits:
                resolved_parts.append(hits[0].inn_en)
        if resolved_parts:
            return list(dict.fromkeys(resolved_parts))

    # Strip dosage suffix if present (e.g. "Omeprazol 20 mg capsulas")
    stripped = re.sub(
        r"\s*\d+(?:[.,]\d+)?\s*(?:mg|mcg|ug|g|ml|ui|iu|%|meq|mmol)\b.*$",
        "",
        cleaned,
        flags=re.I,
    ).strip()
    for candidate in (cleaned, stripped):
        if not candidate:
            continue
        if candidate.lower() in DRUG_BY_INN_EN:
            return [candidate.lower()]
        hits = find_local_drug(candidate)
        if hits:
            return [hits[0].inn_en]
    return []


def _detect_delimiter(sample_text: str) -> str:
    first_line = (sample_text.splitlines() or [""])[0]
    counts = {sep: first_line.count(sep) for sep in ("\t", ";", ",")}
    best = max(counts, key=lambda k: counts[k])
    return best if counts[best] > 0 else ","


def _canonical_pack_payload(pack: dict[str, Any]) -> bytes:
    unsigned = {k: v for k, v in pack.items() if k != "signature_ed25519"}
    return json.dumps(unsigned, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _sign_pack_ed25519(pack: dict[str, Any], private_key_b64: str) -> str:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    raw = base64.urlsafe_b64decode(private_key_b64.strip() + "=" * (-len(private_key_b64.strip()) % 4))
    if len(raw) != 32:
        raise ValueError("Ed25519 private key must be 32 raw bytes in base64url.")
    priv = Ed25519PrivateKey.from_private_bytes(raw)
    sig = priv.sign(_canonical_pack_payload(pack))
    return base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")


def compile_formulary_csv_text(
    csv_text: str,
    *,
    institution_label_es: str,
    country_iso2: str = "CL",
    stock_mode: str = "preferred_overlay",
    formulary_version: str | None = None,
    ttl_hours: int = 168,
    private_key_b64: str | None = None,
) -> dict[str, Any]:
    """Compile CSV/TSV institutional formulary text into a validated 0%-PHI JSON pack."""
    if stock_mode not in ("preferred_overlay", "strict_arsenal_whitelist"):
        raise ValueError("stock_mode must be 'preferred_overlay' or 'strict_arsenal_whitelist'")
    clean_inst = (institution_label_es or "").strip()
    if not clean_inst:
        raise ValueError("institution_label_es is required")
    if _PHI_VALUE_RE.search(clean_inst):
        raise ValueError("PHI-like token detected in institution_label_es (0% PHI policy).")

    clean_text = (csv_text or "").lstrip("\ufeff").strip()
    if not clean_text:
        raise ValueError("Empty CSV/TSV input.")

    delimiter = _detect_delimiter(clean_text)
    reader = csv.DictReader(io.StringIO(clean_text), delimiter=delimiter)
    if not reader.fieldnames:
        raise ValueError("CSV/TSV input must include a header row.")

    norm_headers: dict[str, str] = {}
    for raw_h in reader.fieldnames:
        if raw_h is None:
            continue
        nh = normalize_text(raw_h).replace(" ", "_").replace("-", "_")
        if nh in _PHI_FORBIDDEN_COLUMNS:
            raise ValueError(
                f"Columna prohibida por política 0 % PHI detectada: '{raw_h}'. "
                "El petitorio institucional nunca debe incluir datos de pacientes."
            )
        norm_headers[nh] = raw_h

    drug_col = next((norm_headers[a] for a in _DRUG_COL_ALIASES if a in norm_headers), None)
    if not drug_col:
        # Fallback: first column if simple 1-column INN list
        drug_col = reader.fieldnames[0]
    status_col = next((norm_headers[a] for a in _STATUS_COL_ALIASES if a in norm_headers), None)

    stocked_set: set[str] = set()
    preferred_set: set[str] = set()
    unavailable_set: set[str] = set()
    unmatched_rows: list[str] = []
    total_rows = 0

    for row_idx, row in enumerate(reader, start=2):
        total_rows += 1
        for val in row.values():
            if isinstance(val, str) and _PHI_VALUE_RE.search(val):
                raise ValueError(
                    f"Posible dato identificatorio (PHI) detectado en fila {row_idx}. "
                    "Compilación abortada por política 0 % PHI."
                )

        raw_drug = (row.get(drug_col) or "").strip()
        if not raw_drug:
            continue
        raw_status = normalize_text(row.get(status_col) or "").replace(" ", "_").replace("-", "_") if status_col else ""

        inns = _resolve_raw_drug_to_inns(raw_drug)
        if not inns:
            unmatched_rows.append(raw_drug)
            continue

        for inn in inns:
            if raw_status in _UNAVAILABLE_STATUSES:
                unavailable_set.add(inn)
                stocked_set.discard(inn)
                preferred_set.discard(inn)
            elif raw_status in _PREFERRED_STATUSES:
                if inn not in unavailable_set:
                    preferred_set.add(inn)
                    stocked_set.add(inn)
            elif raw_status in _STOCKED_STATUSES or not raw_status:
                if inn not in unavailable_set:
                    stocked_set.add(inn)
            else:
                # Unknown status label defaults conservatively to stocked unless explicitly unavailable
                if inn not in unavailable_set:
                    stocked_set.add(inn)

    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    version_tag = (formulary_version or f"stock-{now_iso[:10]}").strip()

    pack: dict[str, Any] = {
        "format": FORMULARY_PACK_FORMAT,
        "schema_version": 1,
        "zero_phi_attested": True,
        "institution_label_es": clean_inst[:120],
        "country_iso2": (country_iso2 or "CL").strip().upper()[:4],
        "formulary_version": version_tag[:48],
        "stock_snapshot_iso": now_iso,
        "ttl_hours": max(1, min(8760, int(ttl_hours))),
        "stock_mode": stock_mode,
        "stocked_inns": sorted(stocked_set)[:MAX_FORMULARY_ITEMS],
        "preferred_inns": sorted(preferred_set)[:MAX_FORMULARY_ITEMS],
        "unavailable_inns": sorted(unavailable_set)[:MAX_FORMULARY_ITEMS],
        "stats": {
            "rows_processed": total_rows,
            "matched_inns_total": len(stocked_set | preferred_set | unavailable_set),
            "stocked_count": min(len(stocked_set), MAX_FORMULARY_ITEMS),
            "preferred_count": min(len(preferred_set), MAX_FORMULARY_ITEMS),
            "unavailable_count": min(len(unavailable_set), MAX_FORMULARY_ITEMS),
            "unmatched_count": len(unmatched_rows),
            "unmatched_sample": unmatched_rows[:25],
        },
    }

    if private_key_b64:
        pack["signature_ed25519"] = _sign_pack_ed25519(pack, private_key_b64)

    return pack


def validate_formulary_pack(pack: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate an InstitutionalFormularyPack v1 JSON dict (schema, bounds, INNs, 0% PHI)."""
    errors: list[str] = []
    if not isinstance(pack, dict):
        return False, ["El archivo no es un objeto JSON."]
    if pack.get("format") != FORMULARY_PACK_FORMAT:
        errors.append(f"format inválido: se esperaba '{FORMULARY_PACK_FORMAT}'.")
    if pack.get("stock_mode") not in ("preferred_overlay", "strict_arsenal_whitelist"):
        errors.append("stock_mode inválido.")
    inst = str(pack.get("institution_label_es") or "").strip()
    if not inst:
        errors.append("institution_label_es faltante.")
    if _PHI_VALUE_RE.search(json.dumps(pack, ensure_ascii=False)):
        errors.append("Patrón compatible con PHI detectado en el JSON (violación 0 % PHI).")

    for field in ("stocked_inns", "preferred_inns", "unavailable_inns"):
        vals = pack.get(field)
        if not isinstance(vals, list):
            errors.append(f"{field} debe ser una lista.")
            continue
        if len(vals) > MAX_FORMULARY_ITEMS:
            errors.append(f"{field} supera el máximo de {MAX_FORMULARY_ITEMS} ítems.")
        unknown = [v for v in vals if not isinstance(v, str) or v.strip().lower() not in DRUG_BY_INN_EN]
        if unknown:
            errors.append(f"{field} contiene {len(unknown)} INN(s) no resueltos en el catálogo: {unknown[:5]}")

    return len(errors) == 0, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Concomitant Pascal — Institutional Stock Formulary CLI (0% PHI)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_comp = sub.add_parser("compile", help="Compile a 0%-PHI CSV/TSV arsenal into pascal-formulary-pack-v1 JSON")
    p_comp.add_argument("--input", "-i", required=True, help="Path to CSV/TSV file")
    p_comp.add_argument("--output", "-o", required=True, help="Output JSON pack path")
    p_comp.add_argument("--institution", required=True, help="Institution / pharmacy display label")
    p_comp.add_argument("--country", default="CL", help="ISO-2 country code (default: CL)")
    p_comp.add_argument(
        "--mode",
        choices=("preferred_overlay", "strict_arsenal_whitelist"),
        default="preferred_overlay",
        help="Stock mode (default: preferred_overlay)",
    )
    p_comp.add_argument("--version", default=None, help="Formulary version label (default: stock-YYYY-MM-DD)")
    p_comp.add_argument("--ttl-hours", type=int, default=168, help="Snapshot freshness TTL in hours (default: 168)")
    p_comp.add_argument("--private-key-b64", default=None, help="Optional Ed25519 private key (base64url) to sign pack")

    p_val = sub.add_parser("validate", help="Validate an existing pascal-formulary-pack-v1 JSON file")
    p_val.add_argument("--input", "-i", required=True, help="Path to JSON pack")

    args = parser.parse_args(argv)
    if args.cmd == "compile":
        csv_text = Path(args.input).read_text(encoding="utf-8")
        pack = compile_formulary_csv_text(
            csv_text,
            institution_label_es=args.institution,
            country_iso2=args.country,
            stock_mode=args.mode,
            formulary_version=args.version,
            ttl_hours=args.ttl_hours,
            private_key_b64=args.private_key_b64,
        )
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        st = pack["stats"]
        print(
            f"[OK] Petitorio compilado -> {out_path} | "
            f"stock={st['stocked_count']}, preferentes={st['preferred_count']}, "
            f"no_disponibles={st['unavailable_count']}, no_resueltos={st['unmatched_count']}"
        )
        return 0

    raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
    ok, errs = validate_formulary_pack(raw)
    if ok:
        print(
            f"[OK] Petitorio válido ({raw.get('institution_label_es')} · "
            f"stock={len(raw.get('stocked_inns', []))}, modo={raw.get('stock_mode')})"
        )
        return 0
    for err in errs:
        print(f"[ERROR] {err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
