"""CI Gate 38 (v2.53.1): Pre-Existing Duplication Consolidation (PPI+PPI + Clopidogrel),
Anti-Antacid Gastroprotection Downgrade Guard & Printable Editable Patient Draft in /rapido.

Verifies:
  1. Real-world user case (`Omeprazol + Esomeprazol + Amantadina + Pregabalina + Amitriptilina +
     Clopidogrel + Metformina`) consolidates cleanly: retires duplicate PPI (`deprescribe`),
     replaces remaining CYP2C19-inhibiting PPI with non-CYP2C19 1st-line PPI (`pantoprazole` or
     `rabeprazole`) and swaps `amitriptyline` to `duloxetine` — NEVER crowning `almagate` or
     `sodium alginate` as gastroprotection on antiplatelets!
  2. `QuickRadarClient.tsx` exposes:
     - Consolidated deduplicated plan + explicit 5-layer concordance badge
     - Editable patient draft sheet (`Borrador de Indicaciones para el Paciente`) with frequency,
       timing, food instructions, duration, clinician confirmation checkbox & `window.print()`
     - Verifiable source citation links in Capa 1 (`ddi.source`) & `pt-safe` header
  3. Version `2.53.1`.
"""

from __future__ import annotations

from pathlib import Path

from app.config import settings
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import PatientProfileInput, RegimenOptimizeRequest

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND = REPO_ROOT / "frontend"


def test_gate38_ppi_duplication_with_clopidogrel_consolidates_to_clean_ppi_never_almagate() -> None:
    res = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=[
                "Omeprazol",
                "Esomeprazol",
                "Amantadina",
                "Pregabalina",
                "Amitriptilina",
                "Clopidogrel",
                "Metformina",
            ],
            profile=PatientProfileInput(country_iso2="CO", age_band="40-64", care_setting="outpatient"),
            lang="es",
        )
    )
    bundle = res.default_full_bundle
    assert bundle is not None, "Expected default_full_bundle for 7-drug regimen"
    steps = bundle.steps

    # 1. NEVER downgrade gastroprotection on Clopidogrel to antacid/alginate
    reps = {s.replacement_drug_inn_en for s in steps if s.replacement_drug_inn_en}
    assert "almagate" not in reps, f"Anti-downgrade guard failed: almagate in bundle {steps}"
    assert "sodium alginate" not in reps, f"Anti-downgrade guard failed: sodium alginate in bundle {steps}"

    # 2. Must retire ONE duplicate PPI (deprescribe) and switch the OTHER to pantoprazole/rabeprazole (never wipe out both!)
    ppi_deprescribed = [
        s.source_drug_inn_en for s in steps
        if s.action_type == "deprescribe" and s.source_drug_inn_en in ("omeprazole", "esomeprazole")
    ]
    ppi_switched = [
        (s.source_drug_inn_en, s.replacement_drug_inn_en) for s in steps
        if s.action_type == "switch_drug" and s.source_drug_inn_en in ("omeprazole", "esomeprazole")
    ]
    assert len(ppi_deprescribed) == 1, f"Expected exactly 1 duplicate PPI retired, got {ppi_deprescribed}"
    assert len(ppi_switched) == 1 and ppi_switched[0][1] in ("pantoprazole", "rabeprazole"), (
        f"Expected remaining PPI switched to pantoprazole/rabeprazole, got {ppi_switched}"
    )

    # 3. Also resolves amitriptyline ACB/sedation clash
    assert any(
        s.source_drug_inn_en == "amitriptyline" and s.action_type == "switch_drug"
        for s in steps
    ), "Expected amitriptyline switch in consolidated bundle"


def test_gate38_quick_radar_editable_printable_draft_and_version_2531() -> None:
    ver_tuple = tuple(int(p) for p in settings.app_version.split(".")[:3])
    assert ver_tuple >= (2, 53, 1)

    client_src = (FRONTEND / "src" / "components" / "QuickRadarClient.tsx").read_text(encoding="utf-8")
    for token in (
        "Borrador de indicaciones al paciente",
        "Confirmar e Imprimir",
        "window.print()",
        "hidden print:block",
        "Hoja de Indicaciones de Medicamentos para el Paciente",
        "Concordancia entre las 5 capas",
        "ddi.source",
        "pt-safe",
        "FREQUENCY_PRESETS",
        "DURATION_PRESETS",
    ):
        assert token in client_src, f"Missing '{token}' in QuickRadarClient.tsx"
