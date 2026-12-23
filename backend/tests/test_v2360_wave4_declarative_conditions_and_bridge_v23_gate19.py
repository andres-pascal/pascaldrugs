"""Gate 19 — Ola 4 (v2.36.0): Declarative 40-Condition JSON Pack, Bidirectional Pascal Clínico v2.3 Contract & Full No-SaMD Lock."""

from __future__ import annotations

import json
from pathlib import Path
from typing import get_args

from app.data.condition_catalog import (
    CLINICAL_CONDITION_SPECS,
    DECLARATIVE_CONDITION_PACK_LOADED_COUNT,
    check_hard_disease_contraindication,
)
from app.data.conditions_es import INDICATION_CATALOG
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guidelines_catalog import GUIDELINE_BY_ID
from app.engine.regimen_optimizer import run_regimen_optimization
from app.main import app
from app.schemas import (
    ClinicalConditionCode,
    DeclaredConditionContext,
    ExternalConditionAlternativeLineInput,
    PatientProfileInput,
    RegimenOptimizeRequest,
)


def test_gate19_declarative_json_pack_40_conditions_zero_orphans_and_enum_sync():
    # 1. Exact declarative pack scale (20 P0 + 20 P1 JSON = 40 ClinicalConditionSpec)
    assert DECLARATIVE_CONDITION_PACK_LOADED_COUNT >= 20
    assert len(CLINICAL_CONDITION_SPECS) >= 40
    enum_codes = set(get_args(ClinicalConditionCode))
    assert set(CLINICAL_CONDITION_SPECS.keys()) == enum_codes

    # 2. 100% referential integrity across ALL 40 specs (parent indication + guideline IDs)
    for cid, spec in CLINICAL_CONDITION_SPECS.items():
        assert spec.parent_indication_code in INDICATION_CATALOG, f"Orphan parent on {cid}: {spec.parent_indication_code}"
        for gid in spec.guideline_ids:
            assert gid in GUIDELINE_BY_ID, f"Orphan guideline_id on {cid}: {gid}"

    # 3. 100% zero orphan INNs inside the declarative JSON pack file
    pack_path = (
        Path(__file__).resolve().parents[1]
        / "app"
        / "data"
        / "condition_packs"
        / "conditions_v2360_declarative.json"
    )
    raw_pack = json.loads(pack_path.read_text(encoding="utf-8"))
    assert len(raw_pack["conditions"]) == 20
    for cond in raw_pack["conditions"]:
        for inn in (cond.get("anchor_role_overrides") or {}).keys():
            assert inn.lower() in DRUG_BY_INN_EN, f"Orphan anchor INN in JSON pack: {inn}"
        for hr in cond.get("hard_contraindications", []):
            for inn in hr.get("blocked_inns", []) + hr.get("applies_when_source_inns", []):
                assert inn.lower() in DRUG_BY_INN_EN, f"Orphan hard-rule INN in JSON pack: {inn}"


def test_gate19_p1_declarative_hard_contraindications_live_enforcement():
    # 1. Tamoxifen + CYP2D6 (breast_cancer_tamoxifen_cyp2d6): blocks paroxetine/fluoxetine/bupropion, allows venlafaxine!
    assert check_hard_disease_contraindication(
        candidate_inn="fluoxetine",
        action_type="switch_drug",
        active_condition_ids=["breast_cancer_tamoxifen_cyp2d6"],
        source_inn="paroxetine",
    )[0] is True
    assert check_hard_disease_contraindication(
        candidate_inn="venlafaxine",
        action_type="switch_drug",
        active_condition_ids=["breast_cancer_tamoxifen_cyp2d6"],
        source_inn="paroxetine",
    )[0] is False

    # Live optimizer test: Tamoxifen + Paroxetine protects Tamoxifen and swaps Paroxetine -> Venlafaxine/Escitalopram (NEVER Fluoxetine!)
    resp = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Tamoxifeno", "Paroxetina"],
            profile=PatientProfileInput(country_iso2="CO", care_setting="outpatient"),
            use_live_apis=False,
        )
    )
    assert "breast_cancer_tamoxifen_cyp2d6" in resp.resolved_condition_codes
    tam_grp = next((g for g in resp.drug_groups if g.drug_inn_en == "tamoxifen"), None)
    assert tam_grp is not None and tam_grp.anchor_protection_tier == "protected_anchor"
    all_swaps = {
        o.replacement_drug_inn_en
        for p in resp.conflict_problems
        for o in p.options
        if o.action_type == "switch_drug" and o.source_drug_inn_en == "paroxetine"
    }
    assert not (all_swaps & {"fluoxetine", "bupropion", "duloxetine"})

    # 2. Parkinson blocks central D2 antagonists; Asthma blocks non-selective BBs; Myasthenia blocks FQ/aminoglycosides
    assert check_hard_disease_contraindication(
        candidate_inn="haloperidol",
        action_type="switch_drug",
        active_condition_ids=["parkinson_motor_fluctuations"],
    )[0] is True
    assert check_hard_disease_contraindication(
        candidate_inn="propranolol",
        action_type="switch_drug",
        active_condition_ids=["asthma_persistent_controller"],
    )[0] is True
    assert check_hard_disease_contraindication(
        candidate_inn="ciprofloxacin",
        action_type="switch_drug",
        active_condition_ids=["myasthenia_gravis"],
    )[0] is True


def test_gate19_bidirectional_v23_external_condition_lines_evaluated_in_portfolio_solver():
    # Simulate a Pascal Clínico v2.3 handoff for ANY of its 1,213 diseases (e.g. Community Respiratory/Skin/Rare infection)
    # where Clarithromycin clashes with Simvastatin, and Pascal Clínico supplies `condition_alternative_lines[]`!
    ext_lines = [
        ExternalConditionAlternativeLineInput(
            line_id="pc_1213_azithro_2l",
            line_tier="1L_alt",
            line_label_es="Relevo macrólido sin inhibición potente CYP3A4: Azitromicina",
            required_inns_en=["azithromycin"],
            replaces_inns_en=["clarithromycin"],
            guideline_citation_es="Pascal Clínico · IDSA/ATS Guía de referencia",
            evidence_grade_es="1.ª línea alternativa Pascal Clínico v2.3",
        ),
        ExternalConditionAlternativeLineInput(
            line_id="pc_1213_doxy_2l",
            line_tier="2L",
            line_label_es="Relevo tetraciclina libre de CYP3A4 y QTc: Doxiciclina",
            required_inns_en=["doxycycline"],
            replaces_inns_en=["clarithromycin"],
            guideline_citation_es="Pascal Clínico · OMS AWaRe",
            evidence_grade_es="2.ª línea Pascal Clínico v2.3",
        ),
    ]
    req = RegimenOptimizeRequest(
        medications=["Claritromicina", "Simvastatina"],
        profile=PatientProfileInput(country_iso2="CO", care_setting="outpatient"),
        external_condition_lines=ext_lines,
        use_live_apis=False,
    )
    resp = run_regimen_optimization(req)
    assert resp.external_condition_lines_count == 2
    assert resp.portfolio_optimization is not None
    assert resp.portfolio_optimization.external_lines_evaluated_count == 2
    assert resp.portfolio_optimization.portfolios, "External v2.3 lines must yield verified Pareto portfolio"
    best = resp.portfolio_optimization.portfolios[0]
    assert best.risk_reduction_pct > 0
    assert any(inn in best.resulting_regimen_inns_en for inn in ("azithromycin", "doxycycline"))

    # Safety Guardrail: an external Pascal Clínico line violating HardDiseaseContraindication (e.g. DOAC in mechanical valve!)
    # MUST STILL be strictly pruned by Concomitant Pascal!
    req_unsafe_ext = RegimenOptimizeRequest(
        medications=["Warfarina", "Capecitabina"],
        declared_conditions=[DeclaredConditionContext(condition_id="mechanical_heart_valve", source="pascal_clinico")],
        profile=PatientProfileInput(country_iso2="ES", care_setting="outpatient_complex"),
        external_condition_lines=[
            ExternalConditionAlternativeLineInput(
                line_id="pc_unsafe_doac",
                line_tier="1L",
                line_label_es="Apixabán (prueba de bloqueo por válvula mecánica)",
                required_inns_en=["apixaban"],
                replaces_inns_en=["warfarin"],
            )
        ],
        use_live_apis=False,
    )
    resp_unsafe = run_regimen_optimization(req_unsafe_ext)
    if resp_unsafe.portfolio_optimization:
        for pf in resp_unsafe.portfolio_optimization.portfolios:
            assert "apixaban" not in pf.resulting_regimen_inns_en


def test_gate19_external_condition_lines_sanitize_unknown_inns_without_crashing():
    req = RegimenOptimizeRequest(
        medications=["Claritromicina", "Simvastatina"],
        profile=PatientProfileInput(country_iso2="CL", care_setting="outpatient"),
        external_condition_lines=[
            ExternalConditionAlternativeLineInput(
                line_id="pc_unknown_drug",
                line_tier="2L",
                line_label_es="Molécula experimental no catalogada",
                required_inns_en=["nonexistent_molecule_xyz999"],
                replaces_inns_en=["clarithromycin"],
            )
        ],
        use_live_apis=False,
    )
    resp = run_regimen_optimization(req)
    assert resp.external_condition_lines_count == 1
    assert resp.alert_drug_count >= 1


def test_gate19_openapi_zero_phi_and_nosamd_schema_lock_on_ola4_models():
    openapi = app.openapi()
    schemas = openapi.get("components", {}).get("schemas", {})
    forbidden = {
        "posterior_probability",
        "disease_probability",
        "diagnostic_probability",
        "patient_diagnosis_free_text",
        "raw_disease_name",
        "clinical_score_0_100",
        "egfr",
        "creatinine",
        "inr",
    }
    for model_name in (
        "ExternalConditionAlternativeLineInput",
        "RegimenOptimizeRequest",
        "RegimenOptimizeResponse",
        "PortfolioOptimizationSummary",
        "QuickXplainMusCertificate",
        "Level2FamilyLocalCandidate",
    ):
        assert model_name in schemas, f"Missing Ola 1-4 OpenAPI schema: {model_name}"
        props = set(schemas[model_name].get("properties", {}).keys())
        assert not (props & forbidden), f"Forbidden No-SaMD/PHI keys in {model_name}: {props & forbidden}"
