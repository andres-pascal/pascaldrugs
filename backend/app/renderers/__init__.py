"""Dual-audience renderers for Cube v3.1 (Patient, 1-Page GP Brief, Specialist QR/FHIR Passport)."""

from .gp_brief_1page import render_gp_brief_1page
from .patient_card import render_patient_card
from .specialist_passport import (
    build_specialist_passport,
    decode_compact_qr_payload,
    render_specialist_view,
)

__all__ = [
    "build_specialist_passport",
    "decode_compact_qr_payload",
    "render_gp_brief_1page",
    "render_patient_card",
    "render_specialist_view",
]
