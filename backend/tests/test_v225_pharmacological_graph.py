"""End-to-end tests for v2.25.0 Multilayer Pharmacological Graph, Specialty Bridge Drugs,
Graph-Powered Low-Clash Substitutes, and /api/v1/graph/atlas."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_graph_atlas_endpoint_returns_communities_bridges_and_gap_audit():
    resp = client.get("/api/v1/graph/atlas")
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_inns"] >= 1000
    assert data["modularity_q"] >= 0.65
    assert data["giant_component_pct"] >= 95.0
    assert data["communities_count"] >= 20
    assert len(data["communities"]) == data["communities_count"]

    top_bridges = {b["inn_en"]: b for b in data["top_bridge_drugs"]}
    for anchor in ("warfarin", "clarithromycin", "rifampin", "amiodarone", "carbamazepine"):
        assert anchor in top_bridges, f"Missing expected Specialty Bridge Drug: {anchor}"
        assert top_bridges[anchor]["participation_coeff"] >= 0.65
        assert top_bridges[anchor]["betweenness_norm"] > 0.0

    # Newly cured peripheral clinical nodes must NOT remain isolated
    isolated_inns = {row["inn_en"] for row in data["coverage_audit"]["isolated_sample"]}
    for cured in ("folic acid", "garlic extract", "cranberry", "green tea extract", "hydroxocobalamin"):
        assert cured not in isolated_inns
    assert data["coverage_audit"]["connected_clinical_pct"] >= 98.5
    assert len(data["cross_atc_siblings"]) >= 10


def test_graph_low_clash_substitutes_beta_blockers_and_antipsychotics_with_safety_locks():
    # 1. Metoprolol + Fluoxetina -> Bisoprolol/Atenolol clean, Nebivolol flagged CYP2D6 clash
    r1 = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Metoprolol", "Fluoxetina"],
            "profile": {"age_band": "65-79", "country_iso2": "CL"},
        },
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["graph_insights"] is not None
    assert d1["graph_insights"]["cross_specialty_span_count"] >= 2
    bridge_inns = {b["inn_en"] for b in d1["graph_insights"]["bridge_drugs"]}
    assert "fluoxetine" in bridge_inns

    graph_fams = [c for c in d1["family_comparisons"] if c.get("is_graph_derived")]
    assert len(graph_fams) >= 1
    bb_comp = next(c for c in graph_fams if c["trigger_drug_en"] == "metoprolol")
    opt_by_inn = {o["inn_en"]: o for o in bb_comp["options"]}
    assert "bisoprolol" in opt_by_inn and opt_by_inn["bisoprolol"]["has_cyp_clash"] is False
    assert "atenolol" in opt_by_inn and opt_by_inn["atenolol"]["has_cyp_clash"] is False
    assert opt_by_inn["bisoprolol"]["selectable_query_values"]
    assert "CYP2D6" in (bb_comp.get("clash_reduction_badge_es") or "")

    # 2. Quetiapina + Claritromicina -> Olanzapina clean, Clozapina NEVER suggested
    r2 = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Quetiapina", "Claritromicina"],
            "profile": {"age_band": "40-64", "country_iso2": "ES"},
        },
    )
    assert r2.status_code == 200
    d2 = r2.json()
    q_comp = next(
        (c for c in d2["family_comparisons"] if c.get("is_graph_derived") and c["trigger_drug_en"] == "quetiapine"),
        None,
    )
    assert q_comp is not None
    opt_inns_q = {o["inn_en"] for o in q_comp["options"]}
    assert "olanzapine" in opt_inns_q
    assert "clozapine" not in opt_inns_q, "REMS/last-line Clozapine must NEVER be suggested as a routine substitute!"


def test_specialist_locked_bridge_regimen_emits_bridges_without_unsafe_auto_swaps():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Amiodarona", "Warfarina", "Metotrexato"],
            "profile": {"age_band": "65-79", "country_iso2": "CO"},
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    # None of these specialist-locked narrow-TI drugs should get automated class-swap tables
    graph_fams = [c for c in data["family_comparisons"] if c.get("is_graph_derived")]
    assert graph_fams == []

    # All three must be surfaced as active Specialty Bridge Drugs
    bridges = {b["inn_en"] for b in data["graph_insights"]["bridge_drugs"]}
    assert {"warfarin", "amiodarone", "methotrexate"} <= bridges
