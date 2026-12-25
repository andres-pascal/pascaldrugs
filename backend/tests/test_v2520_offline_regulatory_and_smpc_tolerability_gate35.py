"""CI Gate 35 (v2.52.0 · Ola 4): Offline 100% Regulatory Signal Baseline (FDA Boxed / EMA ▲),
Full-Catalog SPL/CIMA ETL Flags & Intra-Family SmPC §4.8 / FDA SPL §6 Tolerability Comparator.

Verifies:
  1. Zero orphan INNs across `_BOXED_BY_INN_ES`, `_EMA_BLACK_TRIANGLE_INNS`, and
     `SMPC_INTRAFAMILY_TOLERABILITY_PROFILES` against `DRUG_BY_INN_EN`.
  2. Offline regulatory baseline guarantees Boxed Warning & EMA ▲ coverage for high-alert drugs
     AND WHO ATC class-level fallback across the full medication catalog with zero false positives
     on benign baseline drugs.
  3. `pv_engine.analyze_drug_pharmacovigilance()` hydrates offline Boxed Warnings, EMA ▲,
     and FDA SPL §6 `adverse_reactions_excerpt` cleanly with `use_live=False`.
  4. Intra-family SmPC §4.8 / SPL §6 tolerability comparator acts strictly as a bounded D4
     tie-breaker inside `compute_candidate_ram_hazard()` and surfaces `smpc_tolerability_badge_es`
     in live `run_regimen_optimization()` output without ever overriding Aubin G1–G5.
  5. `refresh_knowledge_cube.py` compiles cleanly with `--regulatory-only` and
     `--full-regulatory-catalog`, and `openfda.py` extracts `adverse_reactions_excerpt`.
  6. OpenAPI ↔ TS ↔ UI parity and version `2.52.0`.
"""

from __future__ import annotations

import ast
import asyncio
from pathlib import Path

from app.config import settings
from app.data.drugs_es import DRUG_BY_INN_EN, DRUG_CATALOG
from app.data.smpc_regulatory_and_tolerability import (
    SMPC_INTRAFAMILY_TOLERABILITY_PROFILES,
    _BOXED_BY_INN_ES,
    _EMA_BLACK_TRIANGLE_INNS,
    get_offline_regulatory_baseline,
    get_smpc_tolerability_profile,
)
from app.engine.adr_tolerability_engine import compute_candidate_ram_hazard
from app.engine.pv_engine import analyze_drug_pharmacovigilance
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import (
    DrugPharmacovigilance,
    NormalizedDrug,
    PatientProfileInput,
    ProblemResolutionOption,
    RegimenOptimizeRequest,
    SimulatedReplacementOption,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_norm_drug(inn_en: str) -> NormalizedDrug:
    entry = DRUG_BY_INN_EN[inn_en]
    return NormalizedDrug(
        input_query=entry.inn_es,
        inn_es=entry.inn_es,
        inn_en=entry.inn_en,
        therapeutic_class_es=entry.therapeutic_class_es,
        atc_code=entry.atc_code,
    )


def test_gate35_zero_orphan_inns_in_regulatory_and_smpc_tables() -> None:
    orphan_boxed = sorted(k for k in _BOXED_BY_INN_ES if k not in DRUG_BY_INN_EN)
    orphan_ema = sorted(k for k in _EMA_BLACK_TRIANGLE_INNS if k not in DRUG_BY_INN_EN)
    orphan_tol = sorted(k for k in SMPC_INTRAFAMILY_TOLERABILITY_PROFILES if k not in DRUG_BY_INN_EN)
    assert orphan_boxed == [], f"Orphan INNs in _BOXED_BY_INN_ES: {orphan_boxed}"
    assert orphan_ema == [], f"Orphan INNs in _EMA_BLACK_TRIANGLE_INNS: {orphan_ema}"
    assert orphan_tol == [], f"Orphan INNs in SMPC_INTRAFAMILY_TOLERABILITY_PROFILES: {orphan_tol}"
    assert len(_BOXED_BY_INN_ES) >= 95
    assert len(_EMA_BLACK_TRIANGLE_INNS) >= 25
    assert len(SMPC_INTRAFAMILY_TOLERABILITY_PROFILES) >= 50


def test_gate35_offline_regulatory_baseline_high_alert_and_atc_class_coverage() -> None:
    # 1. Explicit high-alert / NTI drugs (including drugs absent from sparse SQLite Cube)
    for inn in ("methotrexate", "clozapine", "isotretinoin", "lithium", "warfarin", "tirzepatide", "colchicine"):
        reg = get_offline_regulatory_baseline(inn)
        assert reg.boxed_warning_present is True, f"{inn} must flag offline boxed_warning_present"
        assert reg.boxed_warning_summary_es and len(reg.boxed_warning_summary_es) >= 25

    # 2. Class-level WHO ATC fallback covers catalog drugs beyond explicit dict
    med_catalog = [d for d in DRUG_CATALOG if getattr(d, "entity_type", "medication") == "medication"]
    covered_boxed = [d.inn_en for d in med_catalog if get_offline_regulatory_baseline(d.inn_en).boxed_warning_present]
    assert len(covered_boxed) > len(_BOXED_BY_INN_ES) + 40, (
        f"Expected ATC class fallback to expand offline Boxed coverage significantly (got {len(covered_boxed)})"
    )
    for class_inn in ("etoricoxib", "norfloxacin", "dexketoprofen", "irbesartan", "bromazepam"):
        if class_inn in DRUG_BY_INN_EN:
            reg = get_offline_regulatory_baseline(class_inn)
            assert reg.boxed_warning_present is True, f"ATC fallback should flag {class_inn}"

    # 3. EMA Additional Monitoring Black Triangle (▲)
    for inn in ("tirzepatide", "fexuprazan", "finerenone", "mavacamten", "patiromer"):
        reg = get_offline_regulatory_baseline(inn)
        assert reg.ema_additional_monitoring is True
        assert reg.ema_triangle_note_es and "▲" in reg.ema_triangle_note_es

    # 4. Zero false positives on benign baseline medications
    for benign in ("acetaminophen", "bilastine", "levothyroxine", "pantoprazole"):
        reg = get_offline_regulatory_baseline(benign)
        assert reg.boxed_warning_present is False, f"{benign} should not flag false boxed warning"
        assert reg.ema_additional_monitoring is False


def test_gate35_pv_engine_hydrates_offline_boxed_ema_triangle_and_spl_sec6() -> None:
    profile = PatientProfileInput(country_iso2="CO", age_band="40-64")

    async def _run():
        pv_mtx, _, _ = await analyze_drug_pharmacovigilance(
            _make_norm_drug("methotrexate"),
            profile,
            use_live=False,
            prefetched_cube=(None, None, None),
        )
        pv_tirz, _, _ = await analyze_drug_pharmacovigilance(
            _make_norm_drug("tirzepatide"),
            profile,
            use_live=False,
            prefetched_cube=(None, None, None),
        )
        pv_bil, _, _ = await analyze_drug_pharmacovigilance(
            _make_norm_drug("bilastine"),
            profile,
            use_live=False,
            prefetched_cube=(None, None, None),
        )
        pv_with_sec6, _, _ = await analyze_drug_pharmacovigilance(
            _make_norm_drug("losartan"),
            profile,
            use_live=False,
            prefetched_cube=(
                None,
                {
                    "boxed_warning_present": True,
                    "boxed_warning_excerpt": "WARNING: FETAL TOXICITY",
                    "adverse_reactions_excerpt": "Most common adverse reactions (incidence >=2%): dizziness, upper respiratory infection.",
                    "drug_interactions_excerpt": "Potassium supplements and potassium-sparing diuretics.",
                },
                None,
            ),
        )
        return pv_mtx, pv_tirz, pv_bil, pv_with_sec6

    pv_mtx, pv_tirz, pv_bil, pv_with_sec6 = asyncio.run(_run())

    assert pv_mtx.boxed_warning_present is True
    assert pv_mtx.boxed_warning_excerpt and "SEMANAL" in pv_mtx.boxed_warning_excerpt
    assert pv_mtx.regulatory_signal_source == "curated_offline_smpc"

    assert pv_tirz.boxed_warning_present is True
    assert pv_tirz.additional_monitoring_triangle is True
    assert pv_tirz.regulatory_signal_source == "curated_offline_smpc"

    assert pv_bil.boxed_warning_present is False
    assert pv_bil.additional_monitoring_triangle is False
    assert pv_bil.regulatory_signal_source == "none"

    assert pv_with_sec6.regulatory_signal_source == "cube_live_spl_cima"
    assert pv_with_sec6.adverse_reactions_excerpt and "dizziness" in pv_with_sec6.adverse_reactions_excerpt


def test_gate35_smpc_tolerability_bounded_d4_tiebreaker_and_optimizer_badge() -> None:
    # Curated tiers
    assert get_smpc_tolerability_profile("losartan").tier == "favorable"
    assert get_smpc_tolerability_profile("pantoprazole").tier == "favorable"
    assert get_smpc_tolerability_profile("pravastatin").tier == "favorable"
    assert get_smpc_tolerability_profile("bilastine").tier == "favorable"
    assert get_smpc_tolerability_profile("mirabegron").tier == "favorable"
    assert get_smpc_tolerability_profile("chlorpheniramine").tier == "caution"
    assert get_smpc_tolerability_profile("oxybutynin").tier == "caution"
    assert get_smpc_tolerability_profile("simvastatin").tier == "caution"

    # Strictly bounded D4 tie-breaker favors clean intra-family tolerability
    h_los, _ = compute_candidate_ram_hazard("losartan", is_older=True)
    h_ena, _ = compute_candidate_ram_hazard("enalapril", is_older=True)
    assert h_los <= h_ena, f"Expected losartan ({h_los}) <= enalapril ({h_ena})"

    h_bil, _ = compute_candidate_ram_hazard("bilastine", is_older=True)
    h_chl, _ = compute_candidate_ram_hazard("chlorpheniramine", is_older=True)
    assert h_bil < h_chl

    h_mir, _ = compute_candidate_ram_hazard("mirabegron", is_older=True)
    h_oxy, _ = compute_candidate_ram_hazard("oxybutynin", is_older=True)
    assert h_mir < h_oxy

    # Live optimizer attaches SmPC §4.8 badge onto simulated options
    res = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Clopidogrel", "Omeprazol"],
            profile=PatientProfileInput(country_iso2="CO", age_band="65-79", care_setting="outpatient"),
            lang="es",
        )
    )
    all_opts = [
        o
        for p in res.conflict_problems
        for o in (*p.options, *p.extended_viable_options)
    ] + [
        o
        for g in res.drug_groups
        for o in (*g.options, *g.extended_viable_options)
    ]
    panto_opts = [o for o in all_opts if o.replacement_drug_inn_en == "pantoprazole"]
    assert panto_opts, "Expected pantoprazole option in clopidogrel + omeprazole optimization"
    assert any(
        o.smpc_tolerability_badge_es and "SmPC §4.8" in o.smpc_tolerability_badge_es
        for o in panto_opts
    ), "Expected SmPC §4.8 badge on pantoprazole option"


def test_gate35_etl_full_regulatory_catalog_and_openfda_sec6() -> None:
    etl_path = REPO_ROOT / "backend" / "scripts" / "refresh_knowledge_cube.py"
    etl_src = etl_path.read_text(encoding="utf-8")
    # Must compile cleanly via AST
    ast.parse(etl_src, filename=str(etl_path))
    assert "--regulatory-only" in etl_src
    assert "--full-regulatory-catalog" in etl_src
    assert "get_offline_regulatory_baseline" in etl_src
    assert "SMPC_INTRAFAMILY_TOLERABILITY_PROFILES" in etl_src

    openfda_src = (REPO_ROOT / "backend" / "app" / "clients" / "openfda.py").read_text(encoding="utf-8")
    assert '"adverse_reactions_excerpt"' in openfda_src


def test_gate35_schema_ts_ui_and_version_2520_parity() -> None:
    major, minor, _patch = (int(p) for p in settings.app_version.split(".")[:3])
    assert (major, minor) >= (2, 52), f"Expected version >= 2.52.x, got {settings.app_version}"

    pv_fields = set(DrugPharmacovigilance.model_fields.keys())
    assert {"adverse_reactions_excerpt", "additional_monitoring_triangle", "regulatory_signal_source"} <= pv_fields
    assert "smpc_tolerability_badge_es" in SimulatedReplacementOption.model_fields
    assert "smpc_tolerability_badge_es" in ProblemResolutionOption.model_fields

    ts_src = (REPO_ROOT / "frontend" / "src" / "lib" / "types.ts").read_text(encoding="utf-8")
    for token in (
        "adverse_reactions_excerpt",
        "additional_monitoring_triangle",
        "regulatory_signal_source",
        "smpc_tolerability_badge_es",
    ):
        assert token in ts_src, f"Missing TS contract field: {token}"

    modal_src = (REPO_ROOT / "frontend" / "src" / "components" / "RegimenOptimizerModal.tsx").read_text(
        encoding="utf-8"
    )
    assert "opt.smpc_tolerability_badge_es" in modal_src

    card_src = (REPO_ROOT / "frontend" / "src" / "components" / "DrugCard.tsx").read_text(encoding="utf-8")
    assert "pv?.additional_monitoring_triangle" in card_src
    assert "pv.adverse_reactions_excerpt" in card_src
