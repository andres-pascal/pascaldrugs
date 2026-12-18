"""Core Engine v3.1 for the Query & Action Cube (Cubo de Consulta y de Acciones).

Stateless, deterministic, 0% PHI clinical decision-support engine implementing:
- 6-Dimension Cube coordinates & canonical 5-block CubeActionCell output
- Stage 0.5 Pre-QC Blacklists & fine ESTABLISHED_DISEASE_OVERRIDE
- Stage 1 Technical QC, 5-Tier Post-Test Credibility & Next-Exam Router
- Layers A-D (Ancestry-calibrated baseline/CIF/TTB, PRS+CalPred abstention,
  pan-ethnic monogenic/modifiers, dynamic AS_eff PGx phenoconversion)
- Stage 2.5 Cross-branch synthesizer, consolidated CLIA STAT orders & Capa 0 triage
"""

from .kb_loader import get_kb_bundle, get_manifest_status
from .stage25_cube_synthesizer import evaluate_cube_query, evaluate_triage_decision

__all__ = [
    "evaluate_cube_query",
    "evaluate_triage_decision",
    "get_kb_bundle",
    "get_manifest_status",
]
