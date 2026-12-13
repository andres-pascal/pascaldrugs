"""Stateless Zero-PHI Ed25519 License Key Issuance & Verification for Pascal Pro Clínico.

Token format (URL-safe, copy-paste friendly, zero patient data, zero DB state):
    PASCAL-PRO.<payload_b64url>.<sig_b64url>

Payload JSON (compact UTF-8, sorted keys):
    {
      "v": 1,
      "plan": "pro_clinico" | "farmacia" | "campus",
      "sub": "Dr. Fundador" (optional non-sensitive display hint),
      "seats": 1,
      "iat": "2026-12-12",
      "exp": "2027-12-12"
    }
"""

from __future__ import annotations

import base64
from datetime import date, datetime, timedelta, timezone
import json
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)

from app.config import settings
from app.schemas import ProLicenseVerifyResponse

TOKEN_PREFIX = "PASCAL-PRO"
VALID_PLANS = frozenset({"pro_clinico", "farmacia", "campus"})


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64url_decode(encoded: str) -> bytes:
    cleaned = encoded.strip()
    padding = "=" * (-len(cleaned) % 4)
    return base64.urlsafe_b64decode(cleaned + padding)


def _decode_raw_key(key_b64: str) -> bytes:
    cleaned = key_b64.strip()
    padding = "=" * (-len(cleaned) % 4)
    try:
        return base64.urlsafe_b64decode(cleaned + padding)
    except Exception:
        return base64.b64decode(cleaned + padding)


def generate_ed25519_keypair_b64() -> tuple[str, str]:
    """Generate a fresh Ed25519 keypair as (private_b64, public_b64) raw 32-byte keys."""
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()
    priv_raw = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_raw = pub.public_bytes(Encoding.Raw, PublicFormat.Raw)
    return _b64url_encode(priv_raw), _b64url_encode(pub_raw)


def issue_pro_license_token(
    *,
    private_key_b64: str,
    plan: str = "pro_clinico",
    holder_hint: str = "Miembro Fundador",
    days_valid: int = 365,
    seats: int = 1,
    issued_on: date | None = None,
) -> str:
    """Sign a stateless Zero-PHI Pascal Pro license token with the Ed25519 private key."""
    clean_plan = plan.strip().lower()
    if clean_plan not in VALID_PLANS:
        raise ValueError(f"Plan no soportado: {plan}. Usa uno de {sorted(VALID_PLANS)}.")
    priv_raw = _decode_raw_key(private_key_b64)
    if len(priv_raw) != 32:
        raise ValueError("La llave privada Ed25519 debe tener exactamente 32 bytes crudos.")

    priv = Ed25519PrivateKey.from_private_bytes(priv_raw)
    today = issued_on or datetime.now(timezone.utc).date()
    exp_date = today + timedelta(days=max(1, int(days_valid)))

    payload: dict[str, Any] = {
        "v": 1,
        "plan": clean_plan,
        "sub": holder_hint.strip()[:60] or "Profesional Pro",
        "seats": max(1, min(500, int(seats))),
        "iat": today.isoformat(),
        "exp": exp_date.isoformat(),
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode("utf-8")
    payload_b64 = _b64url_encode(payload_bytes)
    signing_input = f"{TOKEN_PREFIX}.{payload_b64}".encode("ascii")
    sig_bytes = priv.sign(signing_input)
    sig_b64 = _b64url_encode(sig_bytes)
    return f"{TOKEN_PREFIX}.{payload_b64}.{sig_b64}"


def verify_pro_license_token(
    token: str,
    *,
    public_key_b64: str | None = None,
    reference_date: date | None = None,
) -> ProLicenseVerifyResponse:
    """Verify an Ed25519 Pascal Pro token completely offline/stateless (0% PHI, 0 DB lookups)."""
    pub_b64 = (public_key_b64 if public_key_b64 is not None else settings.pro_license_public_key_b64).strip()
    if not pub_b64:
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="El servidor aún no tiene configurada la clave pública de licencias Pro.",
        )

    cleaned = "".join(token.strip().split())
    parts = cleaned.split(".")
    if len(parts) != 3 or parts[0] != TOKEN_PREFIX:
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="Formato de llave inválido. Debe comenzar con PASCAL-PRO.<datos>.<firma>.",
        )

    _, payload_b64, sig_b64 = parts
    try:
        pub_raw = _decode_raw_key(pub_b64)
        pub_key = Ed25519PublicKey.from_public_bytes(pub_raw)
        sig_bytes = _b64url_decode(sig_b64)
        signing_input = f"{TOKEN_PREFIX}.{payload_b64}".encode("ascii")
        pub_key.verify(sig_bytes, signing_input)
    except (InvalidSignature, ValueError, TypeError):
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="Firma criptográfica inválida o llave alterada. Verifica que copiaste la llave completa.",
        )

    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Payload no es objeto JSON")
    except (ValueError, UnicodeDecodeError):
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="No se pudo leer el contenido de la licencia.",
        )

    plan = str(payload.get("plan") or "").strip().lower()
    if plan not in VALID_PLANS:
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="El plan incluido en la licencia no es reconocido.",
        )

    iat_str = str(payload.get("iat") or "").strip()
    exp_str = str(payload.get("exp") or "").strip()
    try:
        exp_date = date.fromisoformat(exp_str)
    except ValueError:
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="La fecha de vencimiento de la licencia no es válida.",
        )

    today = reference_date or datetime.now(timezone.utc).date()
    days_remaining = (exp_date - today).days
    holder_hint = str(payload.get("sub") or "Profesional Pro").strip()[:60]
    seats = int(payload.get("seats") or 1)

    if days_remaining < 0:
        return ProLicenseVerifyResponse(
            valid=False,
            plan=plan,  # type: ignore[arg-type]
            holder_hint=holder_hint,
            seats=seats,
            issued_at_iso=iat_str or None,
            expires_at_iso=exp_str,
            days_remaining=days_remaining,
            detail_es=f"Licencia expirada el {exp_str}. Actualiza o renueva tu suscripción para continuar usando las funciones de productividad Pro.",
        )

    plan_labels = {
        "pro_clinico": "Pascal Pro Clínico",
        "farmacia": "Pascal Pro Farmacia",
        "campus": "Pascal Campus / Residencia",
    }
    return ProLicenseVerifyResponse(
        valid=True,
        plan=plan,  # type: ignore[arg-type]
        holder_hint=holder_hint,
        seats=seats,
        issued_at_iso=iat_str or None,
        expires_at_iso=exp_str,
        days_remaining=days_remaining,
        detail_es=f"{plan_labels.get(plan, 'Pascal Pro')} activo hasta {exp_str} ({days_remaining} días restantes · 0 % PHI).",
    )
