"""Multilingual localization layer (ES / EN / PT, extensible to FR / DE / IT) for Concomitant Pascal."""

from app.i18n.core import PLANNED_LANGS, SUPPORTED_LANGS, SupportedLang, normalize_lang

__all__ = ["SupportedLang", "SUPPORTED_LANGS", "PLANNED_LANGS", "normalize_lang"]
