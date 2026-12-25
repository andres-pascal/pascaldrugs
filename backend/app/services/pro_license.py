"""Stateless Zero-PHI Ed25519 v2 License Key Issuance & Verification for Pascal Pro & Institutional B2B.

Token format (URL-safe, copy-paste friendly, zero patient data, zero DB state):
    PASCAL-PRO.<payload_b64url>.<sig_b64url>

Backward-compatible with v1 tokens and extended in v2.43.0 with:
- Multi-plan tiers: `pro_trial`, `residente`, `pro_clinico`, `farmacia`, `campus`,
  `hospital_pilot`, `hospital_servicio`, `hospital_institucional`
- Explicit `hosp` (Hospitalario 4-axis unlock), `trial`, `feats`, `qday`, `jti` (revocable ID), `kid` (key rotation)
- Cached Ed25519 public-key instances (<0.05 ms verification in RAM, 0 DB lookups, 0 external URLs for Apple 3.1.1).
"""

from __future__ import annotations

import base64
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import json
import secrets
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
VALID_PLANS = frozenset(
    {
        "pro_trial",
        "residente",
        "pro_clinico",
        "farmacia",
        "campus",
        "hospital_pilot",
        "hospital_servicio",
        "hospital_institucional",
    }
)
HOSPITAL_PLANS = frozenset({"hospital_pilot", "hospital_servicio", "hospital_institucional"})
TRIAL_PLANS = frozenset({"pro_trial", "hospital_pilot"})

DEFAULT_PLAN_FEATURES: dict[str, list[str]] = {
    "pro_trial": ["opt", "pro_docs", "hce", "protocols", "formulary"],
    "residente": ["opt", "pro_docs", "hce", "protocols"],
    "pro_clinico": ["opt", "pro_docs", "hce", "protocols", "formulary"],
    "farmacia": ["opt", "pro_docs", "hce", "protocols", "formulary"],
    "campus": ["opt", "pro_docs", "hce", "protocols", "formulary"],
    "hospital_pilot": ["opt", "pro_docs", "hce", "protocols", "formulary", "hospital_4axis"],
    "hospital_servicio": ["opt", "pro_docs", "hce", "protocols", "formulary", "hospital_4axis"],
    "hospital_institucional": ["opt", "pro_docs", "hce", "protocols", "formulary", "hospital_4axis"],
}

DEFAULT_PLAN_DAILY_QUOTA: dict[str, int] = {
    "pro_trial": 100,
    "residente": 300,
    "pro_clinico": 500,
    "farmacia": 800,
    "campus": 1500,
    "hospital_pilot": 1000,
    "hospital_servicio": 2000,
    "hospital_institucional": 5000,
}

PLAN_DISPLAY_LABELS_ES: dict[str, str] = {
    "pro_trial": "Pase de Prueba Pascal Pro (14 días)",
    "residente": "Pascal Pro Residente / Estudiante",
    "pro_clinico": "Pascal Pro Clínico",
    "farmacia": "Pascal Pro Farmacia / Clínica",
    "campus": "Pascal Campus / Academia",
    "hospital_pilot": "Piloto Hospitalario 4-Ejes",
    "hospital_servicio": "Pascal Hospitalario (Servicio / UCI)",
    "hospital_institucional": "Pascal Hospitalario Institucional",
}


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


@lru_cache(maxsize=16)
def _load_ed25519_public_key_cached(pub_b64: str) -> Ed25519PublicKey:
    pub_raw = _decode_raw_key(pub_b64)
    return Ed25519PublicKey.from_public_bytes(pub_raw)


BUILTIN_PUBLIC_KEYS: dict[str, str] = {
    "trial_cf_1": "aEJATNxZdsSIUbPeXSbqC1zgis8FIdIHWJpaz0YHasY",
}


def _resolve_configured_public_keys(override_pub_b64: str | None) -> dict[str, str]:
    if override_pub_b64 is not None:
        cleaned = override_pub_b64.strip()
        return {"k1": cleaned} if cleaned else {}
    keys: dict[str, str] = dict(BUILTIN_PUBLIC_KEYS)
    default_k1 = (settings.pro_license_public_key_b64 or "").strip()
    if default_k1:
        keys["k1"] = default_k1
    raw_json = (settings.pro_public_keys_json or "").strip()
    if raw_json:
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict):
                for kid, val in parsed.items():
                    if isinstance(kid, str) and kid.strip():
                        if isinstance(val, str) and val.strip():
                            keys[kid.strip()] = val.strip()
                        elif val == "" or val is None:
                            keys.pop(kid.strip(), None)
        except ValueError:
            pass
    return keys


def _get_revoked_jtis() -> set[str]:
    raw = (settings.revoked_license_jtis or "").strip()
    if not raw:
        return set()
    return {tok.strip() for tok in raw.split(",") if tok.strip()}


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
    hospital_enabled: bool | None = None,
    is_trial: bool | None = None,
    features: list[str] | None = None,
    daily_quota: int | None = None,
    jti: str | None = None,
    key_id: str = "k1",
) -> str:
    """Sign a stateless Zero-PHI Pascal Pro / Institutional v2 license token with Ed25519."""
    clean_plan = plan.strip().lower()
    if clean_plan not in VALID_PLANS:
        raise ValueError(f"Plan no soportado: {plan}. Usa uno de {sorted(VALID_PLANS)}.")
    priv_raw = _decode_raw_key(private_key_b64)
    if len(priv_raw) != 32:
        raise ValueError("La llave privada Ed25519 debe tener exactamente 32 bytes crudos.")

    priv = Ed25519PrivateKey.from_private_bytes(priv_raw)
    today = issued_on or datetime.now(timezone.utc).date()
    exp_date = today + timedelta(days=max(1, int(days_valid)))
    eff_hosp = (clean_plan in HOSPITAL_PLANS) if hospital_enabled is None else bool(hospital_enabled)
    eff_trial = (clean_plan in TRIAL_PLANS) if is_trial is None else bool(is_trial)
    eff_feats = list(features) if features is not None else list(DEFAULT_PLAN_FEATURES.get(clean_plan, ["opt", "pro_docs"]))
    if eff_hosp and "hospital_4axis" not in eff_feats:
        eff_feats.append("hospital_4axis")
    eff_qday = int(daily_quota) if daily_quota is not None else DEFAULT_PLAN_DAILY_QUOTA.get(clean_plan, 200)
    eff_jti = (jti or f"{'tr' if eff_trial else 'lc'}_{secrets.token_hex(6)}").strip()[:32]

    payload: dict[str, Any] = {
        "v": 2,
        "kid": (key_id or "k1").strip()[:16],
        "jti": eff_jti,
        "plan": clean_plan,
        "sub": holder_hint.strip()[:60] or "Profesional Pro",
        "seats": max(1, min(500, int(seats))),
        "hosp": eff_hosp,
        "trial": eff_trial,
        "feats": eff_feats,
        "qday": max(1, min(5000, eff_qday)),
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
    """Verify an Ed25519 v1/v2 Pascal Pro or Institutional token offline/stateless (<0.05 ms, 0% PHI)."""
    pub_keys = _resolve_configured_public_keys(public_key_b64)
    if not pub_keys:
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="El servidor aún no tiene configurada la clave pública de licencias.",
        )

    cleaned = "".join((token or "").strip().split())
    parts = cleaned.split(".")
    if len(parts) != 3 or parts[0] != TOKEN_PREFIX:
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="Formato de llave inválido. Debe comenzar con PASCAL-PRO.<datos>.<firma>.",
        )

    _, payload_b64, sig_b64 = parts
    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Payload no es objeto JSON")
    except (ValueError, UnicodeDecodeError):
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="No se pudo leer el contenido de la licencia.",
        )

    kid = str(payload.get("kid") or "k1").strip()
    candidate_pub_b64 = pub_keys.get(kid) or pub_keys.get("k1")
    if not candidate_pub_b64:
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="Identificador de clave de firma no reconocido.",
        )

    try:
        pub_key = _load_ed25519_public_key_cached(candidate_pub_b64)
        sig_bytes = _b64url_decode(sig_b64)
        signing_input = f"{TOKEN_PREFIX}.{payload_b64}".encode("ascii")
        pub_key.verify(sig_bytes, signing_input)
    except (InvalidSignature, ValueError, TypeError):
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="Firma criptográfica inválida o llave alterada. Verifica que copiaste la llave completa.",
        )

    plan = str(payload.get("plan") or "").strip().lower()
    if plan not in VALID_PLANS:
        return ProLicenseVerifyResponse(
            valid=False,
            detail_es="El plan incluido en la licencia no es reconocido.",
        )

    # Defense-in-depth key-scope isolation: trial_cf_* keys may ONLY issue non-hospital pro_trial tokens!
    if kid.startswith("trial_cf_") and (plan != "pro_trial" or bool(payload.get("hosp"))):
        return ProLicenseVerifyResponse(
            valid=False,
            key_id=kid,
            detail_es="Alcance de clave de firma no autorizado para este tipo de plan.",
        )

    jti_raw = payload.get("jti")
    jti = str(jti_raw).strip()[:32] if isinstance(jti_raw, str) and jti_raw.strip() else None
    if jti and jti in _get_revoked_jtis():
        return ProLicenseVerifyResponse(
            valid=False,
            plan=plan,  # type: ignore[arg-type]
            jti=jti,
            key_id=kid,
            detail_es="Esta llave de licencia ha sido revocada y ya no se encuentra vigente.",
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
    is_trial = bool(payload.get("trial")) if "trial" in payload else (plan in TRIAL_PLANS)
    hospital_enabled = bool(payload.get("hosp")) if "hosp" in payload else (plan in HOSPITAL_PLANS)
    raw_feats = payload.get("feats")
    features = (
        [str(f).strip() for f in raw_feats if isinstance(f, str) and f.strip()][:16]
        if isinstance(raw_feats, list)
        else list(DEFAULT_PLAN_FEATURES.get(plan, ["opt", "pro_docs"]))
    )
    if hospital_enabled and "hospital_4axis" not in features:
        features.append("hospital_4axis")
    raw_qday = payload.get("qday")
    daily_quota = (
        int(raw_qday)
        if isinstance(raw_qday, int) and raw_qday > 0
        else DEFAULT_PLAN_DAILY_QUOTA.get(plan, 200)
    )

    if days_remaining < 0:
        return ProLicenseVerifyResponse(
            valid=False,
            plan=plan,  # type: ignore[arg-type]
            holder_hint=holder_hint,
            seats=seats,
            issued_at_iso=iat_str or None,
            expires_at_iso=exp_str,
            days_remaining=days_remaining,
            is_trial=is_trial,
            hospital_enabled=False,
            features=[],
            daily_quota=None,
            jti=jti,
            key_id=kid,
            detail_es=f"Licencia expirada el {exp_str}. Actualiza o renueva tu suscripción para continuar usando las funciones de productividad Pro.",
        )

    return ProLicenseVerifyResponse(
        valid=True,
        plan=plan,  # type: ignore[arg-type]
        holder_hint=holder_hint,
        seats=seats,
        issued_at_iso=iat_str or None,
        expires_at_iso=exp_str,
        days_remaining=days_remaining,
        is_trial=is_trial,
        hospital_enabled=hospital_enabled,
        features=features,
        daily_quota=daily_quota,
        jti=jti,
        key_id=kid,
        detail_es=f"{PLAN_DISPLAY_LABELS_ES.get(plan, 'Pascal Pro')} activo hasta {exp_str} ({days_remaining} días restantes · 0 % PHI).",
    )


def verify_license_header(header_value: str | None) -> ProLicenseVerifyResponse | None:
    """Fast helper to verify optional `X-Pascal-License` header without raising on absence."""
    if not header_value or not header_value.strip():
        return None
    res = verify_pro_license_token(header_value)
    return res if res.valid else None
