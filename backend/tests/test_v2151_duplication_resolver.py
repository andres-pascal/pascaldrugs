"""Regression suite for v2.15.1 — 20-Class Therapeutic Duplication Detector & Head-to-Head Best-Choice Resolver."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_v2151_statin_duplication_atorva_rosuva_colombia_case():
    """Exact case from clinical screenshot: Atorvastatina + Rosuvastatina + Omeprazol + Clopidogrel (CO)."""
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Atorvastatina", "Rosuvastatina", "Omeprazol", "Clopidogrel"],
            "profile": {"country_iso2": "CO", "age_band": "40-64"},
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    dups = body["duplicate_alerts"]
    statin_dups = [d for d in dups if d.get("class_id") == "statins"]
    assert len(statin_dups) == 1
    dup = statin_dups[0]
    assert dup["severity"] == "major"
    assert dup["duplication_kind"] == "same_class"
    assert set(dup["involved_inns_en"]) == {"atorvastatin", "rosuvastatin"}
    assert len(dup["head_to_head_candidates"]) == 2
    for cand in dup["head_to_head_candidates"]:
        assert cand["guideline_alignment_es"]
        assert "Colombia" in cand["local_availability_es"]
        assert cand["ddi_summary_es"]

    # Family comparator must NEVER propose switching Atorvastatin -> Simvastatin as a clean CYP option
    for fc in body.get("family_comparisons", []):
        if fc["family_id"] == "family_statins":
            simva = [o for o in fc["options"] if o["inn_en"] == "simvastatin"]
            assert simva and simva[0]["has_cyp_clash"] is True


def test_v2151_head_to_head_adapts_to_severe_ckd_vs_cyp3a4_inhibitor():
    # 1. In severe CKD, Atorvastatin (no renal adjustment) ranks clearly ahead of Rosuvastatin (10 mg cap)
    r_ckd = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Atorvastatina", "Rosuvastatina"],
            "profile": {"country_iso2": "CO", "renal_status": "severe_ckd"},
        },
    )
    assert r_ckd.status_code == 200
    cands_ckd = r_ckd.json()["duplicate_alerts"][0]["head_to_head_candidates"]
    assert cands_ckd[0]["inn_en"] == "atorvastatin"
    assert cands_ckd[0]["profile_fit_status"] == "preferred"

    # 2. With Clarithromycin (strong CYP3A4 inhibitor), Rosuvastatin (non-CYP3A4) ranks clearly ahead of Atorvastatin
    r_cyp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Atorvastatina", "Rosuvastatina", "Claritromicina"],
            "profile": {"country_iso2": "CO", "renal_status": "normal"},
        },
    )
    assert r_cyp.status_code == 200
    cands_cyp = r_cyp.json()["duplicate_alerts"][0]["head_to_head_candidates"]
    assert cands_cyp[0]["inn_en"] == "rosuvastatin"
    assert cands_cyp[0]["profile_fit_status"] == "preferred"
    atorva_cand = [c for c in cands_cyp if c["inn_en"] == "atorvastatin"][0]
    assert atorva_cand["major_ddi_count"] >= 1


def test_v2151_ppi_ssri_raas_and_legitimate_non_duplicates():
    # PPI duplication with Clopidogrel -> Pantoprazole beats Omeprazole decisively
    r_ppi = client.post(
        "/api/v1/analyze",
        json={"medications": ["Omeprazol", "Pantoprazol", "Clopidogrel"], "profile": {"country_iso2": "ES"}},
    )
    assert r_ppi.status_code == 200
    ppi_dups = [d for d in r_ppi.json()["duplicate_alerts"] if d.get("class_id") == "acid_suppressants_ppi_pcab"]
    assert len(ppi_dups) == 1
    assert ppi_dups[0]["head_to_head_candidates"][0]["inn_en"] == "pantoprazole"

    # SSRI duplication in older adult -> Sertraline beats Paroxetine (ACB 3 + CYP2D6)
    r_ssri = client.post(
        "/api/v1/analyze",
        json={"medications": ["Sertralina", "Paroxetina"], "profile": {"age_band": "65-79", "country_iso2": "CL"}},
    )
    assert r_ssri.status_code == 200
    ssri_dups = [d for d in r_ssri.json()["duplicate_alerts"] if d.get("class_id") == "ssri_snri"]
    assert len(ssri_dups) == 1
    assert ssri_dups[0]["head_to_head_candidates"][0]["inn_en"] == "sertraline"

    # Dual RAAS blockade (Enalapril + Losartán) detected as major same-class duplication
    r_raas = client.post(
        "/api/v1/analyze",
        json={"medications": ["Enalapril", "Losartán"], "profile": {"country_iso2": "CO"}},
    )
    assert r_raas.status_code == 200
    assert any(d.get("class_id") == "raas_blockers" for d in r_raas.json()["duplicate_alerts"])

    # Legitimate combinations MUST NOT trigger false-positive class duplications
    for legit_pair in (
        ["Clopidogrel", "Aspirina"],
        ["Insulina glargina", "Insulina lispro"],
        ["Metformina", "Empagliflozina"],
    ):
        r_ok = client.post("/api/v1/analyze", json={"medications": legit_pair})
        assert r_ok.status_code == 200
        assert r_ok.json()["duplicate_alerts"] == [], f"False positive duplicate for {legit_pair}"
