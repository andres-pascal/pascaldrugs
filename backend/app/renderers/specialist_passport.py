"""Specialist Longitudinal Passport Renderer:
- Compact offline QR payload <= 1,800 bytes (U-PGx Safety-Code style, zlib + base64url, 0% PHI)
- PIN-gated conditional vault (APOE e4/e4)
- HL7 FHIR R4 Genomics / IPS-LAC (OPS/PAHO LACPASS) Bundle
"""

from __future__ import annotations

import base64
import json
import zlib
from typing import Any

from app.core_engine_v31.schemas_cube import (
    CubeSliceResponse,
    PassportExportResponse,
)

MAX_QR_BYTES = 1800


def _encode_compact_payload(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    compressed = zlib.compress(raw, level=9)
    return "CUBE31:" + base64.urlsafe_b64encode(compressed).decode("ascii")


def decode_compact_qr_payload(encoded: str) -> dict[str, Any]:
    """Decode and verify a CUBE31 offline QR payload back to structured JSON."""
    if not encoded.startswith("CUBE31:"):
        raise ValueError("Invalid Cube QR prefix; expected 'CUBE31:'")
    b64 = encoded[len("CUBE31:") :]
    raw = zlib.decompress(base64.urlsafe_b64decode(b64.encode("ascii")))
    return json.loads(raw.decode("utf-8"))


def _build_fhir_r4_ips_lac_bundle(
    response: CubeSliceResponse,
    patient_pseudonym: str,
    unlock_vault: bool,
) -> dict[str, Any]:
    """Build a 0% PHI HL7 FHIR R4 Genomics / IPS-LAC compatible Bundle."""
    entries: list[dict[str, Any]] = []
    patient_ref = f"Patient/{patient_pseudonym}"

    entries.append(
        {
            "fullUrl": f"urn:uuid:patient-{patient_pseudonym}",
            "resource": {
                "resourceType": "Patient",
                "id": patient_pseudonym,
                "meta": {
                    "profile": [
                        "http://hl7.org/fhir/uv/ips/StructureDefinition/Patient-uv-ips"
                    ]
                },
                "identifier": [
                    {
                        "system": "urn:concomitant-pascal:pseudonym:no-phi",
                        "value": patient_pseudonym,
                    }
                ],
                "active": True,
            },
        }
    )

    obs_refs: list[dict[str, str]] = []
    for idx, cell in enumerate(response.cells):
        ep = cell.credibility_verdict.epistemic_state
        if ep == "SUPPRESSED_NON_ACTIONABLE":
            continue
        is_vaulted_locked = (ep == "VAULTED_CONDITIONAL" or cell.clinician_handover_block.vaulted_conditional) and not unlock_vault
        obs_id = f"obs-{idx + 1}-{cell.cell_id}"
        obs_refs.append({"reference": f"Observation/{obs_id}"})

        if is_vaulted_locked:
            value_text = "VAULTED_CONDITIONAL_LOCKED (Requires explicit clinician PIN in anti-amyloid context)"
        else:
            value_text = cell.clinician_handover_block.one_line_clinical_action

        entries.append(
            {
                "fullUrl": f"urn:uuid:{obs_id}",
                "resource": {
                    "resourceType": "Observation",
                    "id": obs_id,
                    "status": "final" if ep in {"ACTIONABLE_CONFIRMED", "NEGATIVE_COMPLETE"} else "preliminary",
                    "category": [
                        {
                            "coding": [
                                {
                                    "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                    "code": "laboratory",
                                    "display": "Laboratory",
                                }
                            ]
                        }
                    ],
                    "code": {
                        "coding": [
                            {
                                "system": "http://loinc.org",
                                "code": "51969-4",
                                "display": f"Genetic analysis summary ({cell.gene_or_domain})",
                            }
                        ],
                        "text": cell.gene_or_domain,
                    },
                    "subject": {"reference": patient_ref},
                    "valueString": value_text,
                    "interpretation": [
                        {
                            "text": f"Tier {cell.credibility_verdict.tier} | {ep} | {cell.credibility_verdict.prov_subtype}"
                        }
                    ],
                    "note": [
                        {"text": limit}
                        for limit in cell.credibility_verdict.declared_limits[:2]
                    ],
                },
            }
        )

    for idx, hs in enumerate(response.active_hard_stops):
        di_id = f"issue-{idx + 1}"
        entries.append(
            {
                "fullUrl": f"urn:uuid:{di_id}",
                "resource": {
                    "resourceType": "DetectedIssue",
                    "id": di_id,
                    "status": "final",
                    "severity": "high",
                    "patient": {"reference": patient_ref},
                    "detail": hs,
                },
            }
        )

    if response.consolidated_clia_order.recommended:
        sr_id = "sr-clia-consolidated"
        entries.append(
            {
                "fullUrl": f"urn:uuid:{sr_id}",
                "resource": {
                    "resourceType": "ServiceRequest",
                    "id": sr_id,
                    "status": "draft",
                    "intent": "proposal",
                    "priority": "stat" if response.consolidated_clia_order.urgency == "STAT_24_72H" else "routine",
                    "subject": {"reference": patient_ref},
                    "code": {
                        "text": f"Consolidated CLIA Confirmation: {', '.join(response.consolidated_clia_order.modalities)}"
                    },
                    "note": [
                        {"text": response.consolidated_clia_order.rationale},
                        {"text": "Targets: " + ", ".join(response.consolidated_clia_order.targets)},
                    ],
                },
            }
        )

    entries.append(
        {
            "fullUrl": "urn:uuid:diag-report-cube-v31",
            "resource": {
                "resourceType": "DiagnosticReport",
                "id": "diag-report-cube-v31",
                "meta": {
                    "profile": [
                        "http://hl7.org/fhir/uv/genomics-reporting/StructureDefinition/genomic-report"
                    ]
                },
                "status": "final",
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": "81247-9",
                            "display": "Master HL7 genetic variant reporting panel",
                        }
                    ],
                    "text": f"Query & Action Cube v{response.engine_version} Genomics Passport (IPS-LAC)",
                },
                "subject": {"reference": patient_ref},
                "result": obs_refs,
                "conclusion": (
                    f"Dominant ancestry: {response.dominant_ancestry}; PRS engine: {response.prs_engine_selected}; "
                    f"Utility grade: {response.overall_utility_grade}; KB SHA256: {response.kb_bundle_sha256[:16]}"
                ),
            },
        }
    )

    return {
        "resourceType": "Bundle",
        "type": "collection",
        "meta": {
            "profile": [
                "http://hl7.org/fhir/uv/ips/StructureDefinition/Bundle-uv-ips",
                "https://lacpass.racsel.org/StructureDefinition/IPS-LAC-Bundle",
            ],
            "tag": [
                {"system": "urn:concomitant-pascal:governance", "code": "0_PERCENT_PHI"},
                {"system": "urn:concomitant-pascal:engine", "code": f"v{response.engine_version}"},
            ],
        },
        "entry": entries,
    }


def build_specialist_passport(
    response: CubeSliceResponse,
    patient_pseudonym: str = "ANON-PATIENT",
    include_fhir_bundle: bool = True,
    unlock_vault_with_clinician_pin: bool = False,
) -> PassportExportResponse:
    """Build offline QR (<= 1,800 bytes), emergency banners, vault status & FHIR R4 IPS-LAC bundle."""
    emergency_banners: list[str] = []
    vaulted_locked: list[str] = []
    compact_pgx: list[dict[str, Any]] = []
    compact_blind: list[str] = []

    for cell in response.cells:
        ep = cell.credibility_verdict.epistemic_state
        badge = cell.clinician_handover_block.passport_badge
        if ep == "SUPPRESSED_NON_ACTIONABLE":
            continue
        if (ep == "VAULTED_CONDITIONAL" or cell.clinician_handover_block.vaulted_conditional) and not unlock_vault_with_clinician_pin:
            vaulted_locked.append(cell.gene_or_domain)
            continue
        if ep == "INDETERMINATE_BLIND_SPOT":
            compact_blind.append(cell.gene_or_domain)
            continue
        if badge and (badge.startswith("EMERGENCY:") or badge.startswith("HARD_STOP:")):
            emergency_banners.append(f"{badge} ({ep})")
        compact_pgx.append(
            {
                "g": cell.gene_or_domain,
                "st": ep[:12],
                "t": cell.credibility_verdict.tier,
                "pv": cell.credibility_verdict.prov_subtype[:12] if cell.credibility_verdict.prov_subtype != "NONE" else "",
                "b": badge or cell.alert_tier,
                "act": cell.clinician_handover_block.one_line_clinical_action[:110],
            }
        )

    compact_payload: dict[str, Any] = {
        "v": response.engine_version,
        "kb": response.kb_bundle_sha256[:12],
        "id": patient_pseudonym[:24],
        "anc": response.dominant_ancestry,
        "emg": emergency_banners[:6],
        "pgx": compact_pgx,
        "bld": compact_blind[:12],
        "vlt": vaulted_locked,
        "ovr": [o[:80] for o in response.orthogonal_overrides[:4]],
    }

    encoded = _encode_compact_payload(compact_payload)
    # Enforce hard <= 1,800 byte QR budget cleanly if many cells are present
    while len(encoded.encode("utf-8")) > MAX_QR_BYTES and compact_payload["pgx"]:
        # First shorten action strings, then trim lowest-priority non-emergency entries
        shortened = False
        for item in compact_payload["pgx"]:
            if len(item["act"]) > 40:
                item["act"] = item["act"][:40]
                shortened = True
        if not shortened:
            compact_payload["pgx"].pop()
        encoded = _encode_compact_payload(compact_payload)

    qr_bytes = len(encoded.encode("utf-8"))
    fhir_bundle = (
        _build_fhir_r4_ips_lac_bundle(
            response, patient_pseudonym, unlock_vault_with_clinician_pin
        )
        if include_fhir_bundle
        else None
    )

    return PassportExportResponse(
        engine_version=response.engine_version,
        kb_version=response.kb_version,
        qr_payload_encoded=encoded,
        qr_payload_bytes=qr_bytes,
        qr_within_1800_byte_limit=qr_bytes <= MAX_QR_BYTES,
        emergency_banners=emergency_banners,
        vaulted_findings_locked=vaulted_locked,
        compact_payload_preview=compact_payload,
        fhir_r4_ips_lac_bundle=fhir_bundle,
    )


def render_specialist_view(response: CubeSliceResponse) -> dict[str, Any]:
    passport = build_specialist_passport(response, include_fhir_bundle=True)
    return {
        "lens": "SPECIALIST_LONGITUDINAL_PASSPORT",
        "qr_payload_bytes": passport.qr_payload_bytes,
        "qr_within_1800_byte_limit": passport.qr_within_1800_byte_limit,
        "qr_payload_encoded": passport.qr_payload_encoded,
        "emergency_banners": passport.emergency_banners,
        "vaulted_findings_locked": passport.vaulted_findings_locked,
        "fhir_bundle_entry_count": len((passport.fhir_r4_ips_lac_bundle or {}).get("entry", [])),
    }
