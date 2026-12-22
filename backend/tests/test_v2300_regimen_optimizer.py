"""v2.30.0 Simulated Regimen Replacement & Interactive Conflict-Graph Optimizer tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.engine.analyzer import run_analysis
from app.engine.regimen_optimizer import run_regimen_optimization
from app.main import app, rate_limiter
from app.schemas import AnalyzeRequest, PatientProfileInput, RegimenOptimizeRequest

import pytest

client = TestClient(app)
HOSPITAL_HEADERS = {"X-Hospital-Access-Key": "GRECO"}


def test_v2300_mycophenolate_omeprazole_azathioprine_amitriptyline_graph_and_ranking():
    """Exact clinical scenario: protects Mycophenolate anchor, ranks Famotidine #1 over PPIs/P-CABs, builds Conflict Graph."""
    req = RegimenOptimizeRequest(
        medications=["Micofenolato", "Omeprazol", "Azatioprina", "Amitriptilina"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CO"),
        use_live_apis=False,
    )
    res = run_regimen_optimization(req)
    assert res.alert_drug_count >= 2
    assert res.show_conflict_graph is True
    assert res.conflict_graph is not None

    groups_by_inn = {g.drug_inn_en: g for g in res.drug_groups}
    assert "omeprazole" in groups_by_inn
    assert "mycophenolate" in groups_by_inn
    assert groups_by_inn["mycophenolate"].anchor_protection_tier == "protected_anchor"
    assert groups_by_inn["omeprazole"].anchor_protection_tier == "modifiable"
    assert groups_by_inn["omeprazole"].is_conflict_hub is True

    # Omeprazole #1 replacement must be Famotidine (optimal, 0 clashes) — NEVER Pantoprazole/Esomeprazole/P-CAB as optimal!
    omep_opts = groups_by_inn["omeprazole"].options
    assert omep_opts[0].replacement_drug_inn_en == "famotidine"
    assert omep_opts[0].suitability_tier == "optimal"
    for bad_ppi in ("esomeprazole", "pantoprazole", "rabeprazole", "fexuprazan", "tegoprazan"):
        matches = [o for o in omep_opts if o.replacement_drug_inn_en == bad_ppi]
        assert all(m.suitability_tier != "optimal" for m in matches)

    # Mycophenolate offers EC-MPS formulation switch (Myfortic)
    mmf_opts = groups_by_inn["mycophenolate"].options
    assert any(o.action_type == "formulation_switch" for o in mmf_opts)

    # Conflict graph produces minimal hub path, combined multi-step path, and conservative path
    strategies = {p.strategy_kind for p in res.conflict_graph.optimal_paths}
    assert "minimal_hub_change" in strategies
    assert "combined_optimal" in strategies
    assert "conservative_adjust" in strategies
    min_path = next(p for p in res.conflict_graph.optimal_paths if p.strategy_kind == "minimal_hub_change")
    assert min_path.anchors_preserved is True
    assert min_path.steps[0].source_drug_inn_en == "omeprazole"
    assert min_path.steps[0].replacement_drug_inn_en == "famotidine"
    assert len(min_path.resolved_edge_ids) >= 2


@pytest.mark.asyncio
async def test_v2300_family_comparator_blocks_ppis_and_pcabs_with_mycophenolate():
    """Root-cause fix: family_comparator must flag ALL PPIs & Fexuprazan as clashing with Mycophenolate, leaving Famotidine clean."""
    res = await run_analysis(
        AnalyzeRequest(
            medications=["Micofenolato", "Omeprazol"],
            profile=PatientProfileInput(age_band="40-64", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    gastro = next(c for c in res.family_comparisons if c.family_id == "family_gastroprotection")
    by_inn = {o.inn_en: o for o in gastro.options}
    for ppi in ("omeprazole", "esomeprazole", "pantoprazole", "rabeprazole", "fexuprazan"):
        assert by_inn[ppi].has_cyp_clash is True, f"{ppi} should be flagged as clashing with mycophenolate"
    assert by_inn["famotidine"].has_cyp_clash is False


def test_v2300_disease_context_h_pylori_excludes_famotidine_for_clopidogrel_omeprazole():
    """Current disease context (H. pylori) must demote Famotidine and promote CYP2C19-clean PPI/P-CABs."""
    req = RegimenOptimizeRequest(
        medications=["Clopidogrel", "Omeprazol"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="ES"),
        active_disease_codes=["h_pylori", "antiplatelet_cv"],
        use_live_apis=False,
    )
    res = run_regimen_optimization(req)
    groups = {g.drug_inn_en: g for g in res.drug_groups}
    assert groups["clopidogrel"].anchor_protection_tier == "protected_anchor"
    omep_opts = groups["omeprazole"].options
    assert omep_opts[0].replacement_drug_inn_en in ("pantoprazole", "rabeprazole", "fexuprazan")
    assert omep_opts[0].suitability_tier == "optimal"
    # Famotidine must NEVER be optimal in H. pylori eradication!
    famo = [o for o in omep_opts if o.replacement_drug_inn_en == "famotidine"]
    assert all(o.suitability_tier != "optimal" for o in famo)


def test_v2300_single_alert_drug_uses_focused_view_without_graph():
    """When only 1 drug generates alerts, show_conflict_graph must be False with clean per-drug proposals."""
    req = RegimenOptimizeRequest(
        medications=["Ibuprofeno"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL", renal_status="severe_ckd"),
        use_live_apis=False,
    )
    res = run_regimen_optimization(req)
    assert res.alert_drug_count == 1
    assert res.show_conflict_graph is False
    assert res.conflict_graph is None
    assert res.drug_groups[0].drug_inn_en == "ibuprofen"
    opt_targets = {o.replacement_drug_inn_en for o in res.drug_groups[0].options}
    assert "acetaminophen" in opt_targets


def test_v2300_hospital_4axis_graph_and_greco_password_lock():
    """Hospitalario /api/v1/optimize-regimen must enforce GRECO (403 without key, 200 with key) and emit 4-axis state nodes."""
    rate_limiter.reset()
    payload = {
        "medications": ["Meropenem", "Ibuprofeno", "Metformina", "Ceftriaxona", "Omeprazol"],
        "profile": {
            "age_band": "65-79",
            "country_iso2": "CL",
            "care_setting": "icu",
            "renal_context": "aki_unstable",
            "nutritional_flags": ["enteral_tube_sng_peg", "parenteral_nutrition_tpn"],
        },
        "use_live_apis": False,
    }
    # Blocked without GRECO
    assert client.post("/api/v1/optimize-regimen", json=payload).status_code == 403

    # Allowed with GRECO
    resp = client.post("/api/v1/optimize-regimen", json=payload, headers=HOSPITAL_HEADERS)
    assert resp.status_code == 200
    body = resp.json()
    assert body["show_conflict_graph"] is True
    assert body["alert_drug_count"] >= 3
    cg = body["conflict_graph"]
    assert cg is not None
    state_nodes = [n for n in cg["nodes"] if n["node_kind"] == "patient_state"]
    assert len(state_nodes) >= 2
    assert len(cg["optimal_paths"]) >= 1

    # Allergy lock: penicillin allergy must block Amoxicillin as a substitute for Clarithromycin
    req_allergy = RegimenOptimizeRequest(
        medications=["Claritromicina", "Simvastatina"],
        profile=PatientProfileInput(
            age_band="40-64",
            country_iso2="CL",
            allergies=["penicillin_betalactam"],
        ),
        use_live_apis=False,
    )
    res_allergy = run_regimen_optimization(req_allergy)
    clari_grp = next(g for g in res_allergy.drug_groups if g.drug_inn_en == "clarithromycin")
    assert all(o.replacement_drug_inn_en != "amoxicillin" for o in clari_grp.options)


def test_v2301_exclude_candidates_pivots_graph_and_preserves_mbe_pgx_support():
    """v2.30.1: Excluding Famotidina & Gabapentina must pivot the graph to next-best MBE/PGx/Guideline options with clean Spanish 4-axis labels."""
    prof = PatientProfileInput(
        age_band="65-79",
        country_iso2="CO",
        care_setting="hospital_ward",
        renal_status="moderate_ckd",
        hepatic_status="impaired",
        metabolic_flags=["hypokalemia"],
        nutritional_flags=["hypoalbuminemia_malnutrition"],
    )
    meds = [
        "Omeprazol",
        "Micofenolato",
        "Amitriptilina",
        "Hidroclorotiazida",
        "Tamsulosina",
        "Hidrocortisona",
        "Losartán",
        "Rosuvastatina",
    ]
    res = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=meds,
            profile=prof,
            excluded_candidate_inns=["Famotidina", "gabapentin"],
            use_live_apis=False,
        )
    )
    assert res.conflict_graph is not None
    assert {e.inn_en for e in res.excluded_candidates} == {"famotidine", "gabapentin"}

    # Clean Spanish 4-axis edge labels (zero raw English snake_case like "albumin free")
    for edge in res.conflict_graph.edges:
        assert "albumin free" not in edge.mechanism_es.lower()
        assert "_" not in edge.mechanism_es
    assert any("Albúmina" in e.mechanism_es for e in res.conflict_graph.edges)

    # Neither excluded molecule may appear in any option or graph path step
    for g in res.drug_groups:
        assert all(o.replacement_drug_inn_en not in ("famotidine", "gabapentin") for o in g.options)
    for p in res.conflict_graph.optimal_paths:
        assert all(s.replacement_drug_inn_en not in ("famotidine", "gabapentin") for s in p.steps)

    # Omeprazole pivots to AGA/ACG deprescribing, Almagate, and CPIC CYP2C19 PGx support
    groups = {g.drug_inn_en: g for g in res.drug_groups}
    omep_opts = groups["omeprazole"].options
    assert any(o.option_id.startswith("opt_mbe_deprescribe_ppi:") for o in omep_opts)
    assert any(o.pgx_basis_es and "CYP2C19" in o.pgx_basis_es for o in omep_opts)

    # Amitriptyline pivots to Pregabalin / Venlafaxine and carries CPIC CYP2D6/CYP2C19 PGx context
    ami_opts = groups["amitriptyline"].options
    assert ami_opts[0].replacement_drug_inn_en in ("pregabalin", "venlafaxine", "duloxetine")
    assert any(o.pgx_basis_es and "CYP2D6" in o.pgx_basis_es for o in ami_opts)


def test_v2301_excluding_all_clean_swaps_still_guarantees_mbe_pgx_guideline_support():
    """v2.30.1: Even when ALL clean swap candidates are excluded, every drug & the graph still deliver MBE/PGx/Guideline support."""
    rate_limiter.reset()
    payload = {
        "medications": ["Omeprazol", "Micofenolato", "Amitriptilina", "Hidroclorotiazida"],
        "profile": {
            "age_band": "65-79",
            "country_iso2": "CL",
            "care_setting": "hospital_ward",
            "renal_status": "moderate_ckd",
            "hepatic_status": "impaired",
            "metabolic_flags": ["hypokalemia"],
            "nutritional_flags": ["hypoalbuminemia_malnutrition"],
        },
        "excluded_candidate_inns": [
            "famotidine",
            "almagate",
            "gabapentin",
            "pregabalin",
            "duloxetine",
            "venlafaxine",
            "nortriptyline",
            "desipramine",
            "amlodipine",
            "lercanidipine",
            "indapamide",
        ],
        "use_live_apis": False,
    }
    resp = client.post("/api/v1/optimize-regimen", json=payload, headers=HOSPITAL_HEADERS)
    assert resp.status_code == 200
    body = resp.json()
    assert body["show_conflict_graph"] is True
    assert len(body["excluded_candidates"]) == 11
    assert len(body["conflict_graph"]["optimal_paths"]) >= 1

    # Every single alert-generating drug MUST retain at least 1 MBE / PGx / Guideline-backed option
    for grp in body["drug_groups"]:
        assert len(grp["options"]) >= 1, f"{grp['drug_inn_en']} lost all clinical support options"
        assert any(
            o["suitability_tier"] in ("optimal", "good_with_monitoring")
            and len(o.get("support_pillar_tags") or []) >= 1
            for o in grp["options"]
        ), f"{grp['drug_inn_en']} missing actionable MBE/PGx/Guideline fallback"


@pytest.mark.asyncio
async def test_v2302_core_ddi_engine_catches_fexuprazan_and_all_pcabs_ppis_with_mycophenolate():
    """v2.30.2: Main analyzer (ddi_engine) MUST emit a major PK gastric-pH DDI for Fexuprazan + Mycophenolate (and Vonoprazan/Tegoprazan/Rabeprazole/Lansoprazole), while Famotidine stays clean."""
    # Exact regimen from user PDF where Fexuprazan previously slipped past run_analysis
    res = await run_analysis(
        AnalyzeRequest(
            medications=["Amitriptilina", "Azitromicina", "Clopidogrel", "Fexuprazán", "Loperamida", "Micofenolato"],
            profile=PatientProfileInput(
                age_band="40-64",
                country_iso2="CO",
                renal_status="moderate_ckd",
                hepatic_status="impaired",
            ),
            use_live_apis=False,
        )
    )
    fexu_mmf = [
        it
        for it in res.interactions
        if {it.drug_a_en, it.drug_b_en} == {"mycophenolate", "fexuprazan"}
    ]
    assert len(fexu_mmf) == 1
    assert fexu_mmf[0].severity == "major"
    assert fexu_mmf[0].actionability_tier == "avoid_modify"
    assert fexu_mmf[0].spacing_solvable is False
    assert any("Myfortic" in alt.label_es for alt in fexu_mmf[0].structured_alternatives)
    assert any("Famotidina" in alt.label_es for alt in fexu_mmf[0].structured_alternatives)

    # All other P-CABs & uncovered PPIs must also fire major DDI with mycophenolate
    for drug_es, inn_en in (
        ("Vonoprazán", "vonoprazan"),
        ("Tegoprazán", "tegoprazan"),
        ("Rabeprazol", "rabeprazole"),
        ("Lansoprazol", "lansoprazole"),
    ):
        r2 = await run_analysis(
            AnalyzeRequest(
                medications=["Micofenolato", drug_es],
                profile=PatientProfileInput(age_band="40-64", country_iso2="CO"),
                use_live_apis=False,
            )
        )
        hits = [it for it in r2.interactions if {it.drug_a_en, it.drug_b_en} == {"mycophenolate", inn_en}]
        assert len(hits) == 1 and hits[0].severity == "major", f"{inn_en} + mycophenolate must emit major DDI"

    # Famotidine (H2RA) stays compatible with Mycophenolate (no major gastric-pH block)
    r_famo = await run_analysis(
        AnalyzeRequest(
            medications=["Micofenolato", "Famotidina"],
            profile=PatientProfileInput(age_band="40-64", country_iso2="CO"),
            use_live_apis=False,
        )
    )
    assert not any(
        {it.drug_a_en, it.drug_b_en} == {"mycophenolate", "famotidine"} and it.severity == "major"
        for it in r_famo.interactions
    )


def test_v2302_ebm_candidate_evaluator_blocks_fexuprazan_and_ppis_with_mycophenolate():
    """v2.30.2: EBM exploratory chip safety evaluator must flag Fexuprazan/Pantoprazole as 'avoid' when Mycophenolate is active (leaving Famotidine compatible)."""
    from app.engine.lab_guideline_engine import evaluate_candidate_against_cube

    active = {"mycophenolate": "Micofenolato (Mofetilo / Sódico)", "clopidogrel": "Clopidogrel"}
    prof = PatientProfileInput(age_band="40-64", country_iso2="CO")

    for bad_inn in ("fexuprazan", "vonoprazan", "tegoprazan", "pantoprazole", "rabeprazole"):
        status, reasons, _ = evaluate_candidate_against_cube(bad_inn, active, prof)
        assert status == "avoid", f"{bad_inn} should be 'avoid' alongside mycophenolate, got {status}"
        assert any("Micofenolato" in r for r in reasons)

    famo_status, _, _ = evaluate_candidate_against_cube("famotidine", active, prof)
    assert famo_status == "compatible"


