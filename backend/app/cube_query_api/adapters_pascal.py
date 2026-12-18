"""Adapter bridging Concomitant Pascal's curated CYP phenoconversion tables with Cube Engine v3.1."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

ES_TO_EN_DRUG_ALIASES: dict[str, str] = {
    "bupropión": "bupropion",
    "fluoxetina": "fluoxetine",
    "paroxetina": "paroxetine",
    "quinidina": "quinidine",
    "duloxetina": "duloxetine",
    "omeprazol": "omeprazole",
    "esomeprazol": "esomeprazole",
    "fluvoxamina": "fluvoxamine",
    "fluconazol": "fluconazole",
    "amiodarona": "amiodarone",
    "claritromicina": "clarithromycin",
    "rifampicina": "rifampin",
    "metronidazol": "metronidazole",
    "voriconazol": "voriconazole",
}


def _normalize_enzyme_name(raw_enzyme: str) -> str | None:
    up = raw_enzyme.strip().upper()
    if "OATP1B1" in up or "SLCO1B1" in up:
        return "OATP1B1"
    for target in ("CYP2D6", "CYP2C19", "CYP2C9", "CYP3A4", "UGT1A1"):
        if up.startswith(target):
            return target
    return None


@lru_cache(maxsize=1)
def load_pascal_ddi_overrides() -> dict[str, dict[str, float]]:
    """Convert Concomitant Pascal ENZYME_ROLES_BY_DRUG into isoform-specific phi_DDI multipliers."""
    try:
        from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG
    except Exception:
        return {}

    overrides: dict[str, dict[str, float]] = {}
    for drug_name, specs in ENZYME_ROLES_BY_DRUG.items():
        drug_key = drug_name.strip().lower()
        enz_map: dict[str, float] = {}
        for spec in specs:
            if spec.role != "inhibitor":
                continue
            enz = _normalize_enzyme_name(spec.enzyme)
            if not enz:
                continue
            if spec.strength == "strong":
                mult = 0.0 if enz == "CYP2D6" else 0.15
            elif spec.strength == "moderate":
                mult = 0.50
            else:
                continue
            prev = enz_map.get(enz, 1.0)
            if mult < prev:
                enz_map[enz] = mult
        if enz_map:
            overrides[drug_key] = enz_map

    # Mirror Spanish aliases
    for es_name, en_name in ES_TO_EN_DRUG_ALIASES.items():
        if en_name in overrides and es_name not in overrides:
            overrides[es_name] = dict(overrides[en_name])
    return overrides


def normalize_drug_names_es_en(drugs: list[str]) -> list[str]:
    """Return normalized drug names preserving originals while mapping common ES inhibitor aliases."""
    out: list[str] = []
    for d in drugs:
        clean = d.strip().lower()
        if not clean:
            continue
        mapped = ES_TO_EN_DRUG_ALIASES.get(clean, clean)
        out.append(mapped)
    return out
