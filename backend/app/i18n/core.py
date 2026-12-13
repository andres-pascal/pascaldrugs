"""Core locale types & Accept-Language parser (zero PHI, ready for Web + iOS/Android clients)."""

from typing import Literal

SupportedLang = Literal["es", "en", "pt"]

SUPPORTED_LANGS: tuple[SupportedLang, ...] = ("es", "en", "pt")
PLANNED_LANGS: tuple[str, ...] = ("fr", "de", "it")

LANG_METADATA: dict[str, dict[str, str]] = {
    "es": {
        "code": "es",
        "native_name": "Español",
        "html_lang": "es",
        "subtitle": "Seguridad de medicamentos, exámenes y cuidado compartido",
    },
    "en": {
        "code": "en",
        "native_name": "English",
        "html_lang": "en",
        "subtitle": "Medication, Lab & Care Companion",
    },
    "pt": {
        "code": "pt",
        "native_name": "Português",
        "html_lang": "pt",
        "subtitle": "Segurança de medicamentos, exames e cuidado compartilhado",
    },
}


def normalize_lang(raw: str | None = None, accept_language: str | None = None) -> SupportedLang:
    """Resolve requested locale safely to 'es' | 'en' | 'pt' without raising errors."""
    candidates: list[str] = []
    if raw:
        candidates.append(raw)
    if accept_language:
        for chunk in accept_language.split(","):
            token = chunk.split(";")[0].strip()
            if token:
                candidates.append(token)
    for cand in candidates:
        base = cand.strip().lower().replace("_", "-").split("-")[0]
        if base in ("es", "en", "pt"):
            return base  # type: ignore[return-value]
    return "es"
