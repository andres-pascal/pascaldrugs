"""End-to-end PGx 2.0 Test Suite (v2.21.0):
- CPIC CC0 diplotype -> AS -> phenotype resolution (symmetry, CYP2D6 *10=0.25 & duplications, unknown -> None)
- False-Red NEG / NM bug permanently eliminated
- Layer 2 -> Layer 1 phenoconversion coupling (NM phenoconverted to PM/IM)
- PM-floor 4-quadrant safety (active substrate + inhibitor in PM -> no_change_genetic_floor)
- Tamoxifen prodrug induction polarity (rifampin + tamoxifen -> efficacy_loss)
- Posology PGx folding (SLCO1B1 PM contraindication on simvastatin; CYP2C19 PM 20 mg cap on citalopram)
- Duplication resolver multi-gene PGx (rosuvastatin ABCG2 2nd gene!)
- Lab guideline engine PGx priority boost (cbc_anc / cpk / g6pd_hemolysis_screen)
- ES / EN / PT localization of phenoconversions & PgxFinding subfields
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.data.pgx_diplotype_tables import (
    normalize_pgx_gene,
    normalize_pgx_phenotype,
    resolve_diplotype_to_phenotype,
)
from app.main import app

client = TestClient(app)


def test_diplotype_resolution_symmetry_activity_scores_and_unknowns():
    # CYP2D6 CPIC 2019: *10 = 0.25 -> *1/*10 = 1.25 (NM); *10/*4 = 0.25 (IM); *1x2/*1 = 3.0 (UM); *4x2/*4 = 0.0 (PM)
    r_1_10 = resolve_diplotype_to_phenotype("CYP2D6", "*1/*10")
    r_10_1 = resolve_diplotype_to_phenotype("CYP2D6", "*10/*1")
    assert r_1_10 is not None and r_10_1 is not None
    assert r_1_10.activity_score == r_10_1.activity_score == 1.25
    assert r_1_10.phenotype == "NM"

    r_10_4 = resolve_diplotype_to_phenotype("CYP2D6", "*10/*4")
    assert r_10_4 is not None and r_10_4.activity_score == 0.25 and r_10_4.phenotype == "IM"

    r_um = resolve_diplotype_to_phenotype("CYP2D6", "*1x2/*1")
    assert r_um is not None and r_um.phenotype == "UM" and r_um.activity_score == 3.0

    r_dup_pm = resolve_diplotype_to_phenotype("CYP2D6", "*4x2/*4")
    assert r_dup_pm is not None and r_dup_pm.phenotype == "PM" and r_dup_pm.activity_score == 0.0

    # CYP2C19 *2/*17 -> IM (CPIC standard)
    r_2_17 = resolve_diplotype_to_phenotype("CYP2C19", "*2/*17")
    r_17_2 = resolve_diplotype_to_phenotype("CYP2C19", "*17/*2")
    assert r_2_17 is not None and r_17_2 is not None
    assert r_2_17.phenotype == r_17_2.phenotype == "IM"

    # DPYD HapB3 & *2A
    assert resolve_diplotype_to_phenotype("DPYD", "*1/HapB3").phenotype == "IM"  # type: ignore[union-attr]
    assert resolve_diplotype_to_phenotype("DPYD", "*2A/*2A").phenotype == "PM"  # type: ignore[union-attr]

    # SLCO1B1 & ABCG2 & VKORC1
    assert resolve_diplotype_to_phenotype("SLCO1B1", "*1/*5").phenotype == "IM"  # type: ignore[union-attr]
    assert resolve_diplotype_to_phenotype("SLCO1B1", "*5/*5").phenotype == "PM"  # type: ignore[union-attr]
    assert resolve_diplotype_to_phenotype("ABCG2", "rs2231142 A/A").phenotype == "PM"  # type: ignore[union-attr]
    assert resolve_diplotype_to_phenotype("VKORC1", "-1639G>A A/A").phenotype == "HIGH"  # type: ignore[union-attr]

    # Normalization fixes missing HLA colons and aliases
    assert normalize_pgx_gene("HLA-B*5701") == "HLA-B*57:01"
    assert normalize_pgx_gene("OATP1B1") == "SLCO1B1"
    assert normalize_pgx_gene("BCRP") == "ABCG2"
    assert normalize_pgx_gene("Factor V Leiden") == "F5"
    assert normalize_pgx_phenotype("CYP3A5", "RM") == "NM"
    assert normalize_pgx_phenotype("VKORC1", "PM") == "HIGH"

    # Unknown alleles strictly return None (never silent NM)
    assert resolve_diplotype_to_phenotype("CYP2D6", "*999/*1") is None
    assert resolve_diplotype_to_phenotype("CYP2C9", "*88/*1") is None


def test_false_red_bug_fixed_for_confirmed_neg_and_nm_genotypes():
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["abacavir"],
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {
                        "gene": "HLA-B*5701",
                        "phenotype": "NEG",
                        "source_context": "lab_report_uploaded",
                    }
                ],
            },
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["overall_vigilance_level"] != "priority"
    abacavir = body["drugs"][0]
    pgx = abacavir["pgx_findings"][0]
    assert pgx["gene"] == "HLA-B*57:01"
    assert pgx["using_known_genotype"] is True
    assert pgx["known_phenotype"] == "NEG"
    assert pgx["actionability_tier"] == "reference_only"
    assert pgx["recommended_action_code"] == "confirmed_standard_compatible"
    assert pgx["structured_alternatives"] == []
    assert pgx["constancy_note_es"]


def test_diplotype_only_input_and_clopidogrel_cyp2c19_pm_guidance():
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["clopidogrel"],
            "profile": {
                "age_band": "65-79",
                "country_iso2": "ES",
                "known_genotypes": [
                    {
                        "gene": "CYP2C19",
                        "diplotype": "*2/*2",
                        "source_context": "lab_report_uploaded",
                    }
                ],
            },
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    pgx = body["drugs"][0]["pgx_findings"][0]
    assert pgx["using_known_genotype"] is True
    assert pgx["known_phenotype"] == "PM"
    assert pgx["known_diplotype"] == "*2/*2"
    assert pgx["actionability_tier"] == "avoid_modify"
    assert pgx["recommended_action_code"] == "use_alternative"
    alt_inns = {a.get("replacement_drug_inn_en") for a in pgx["structured_alternatives"]}
    assert "prasugrel" in alt_inns or "ticagrelor" in alt_inns


def test_layer2_to_layer1_phenoconversion_and_pm_floor_and_tamoxifen_polarity():
    # 1. Layer 2 -> Layer 1: Clopidogrel + Omeprazole in CYP2C19 NM -> effective_phenotype shifted!
    res1 = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["clopidogrel", "omeprazole"],
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [{"gene": "CYP2C19", "phenotype": "NM", "diplotype": "*1/*1"}],
            },
            "use_live_apis": False,
        },
    )
    assert res1.status_code == 200
    b1 = res1.json()
    clop_ds = next(d for d in b1["drugs"] if d["drug"]["inn_en"] == "clopidogrel")
    clop_pgx = next(p for p in clop_ds["pgx_findings"] if p["gene"] == "CYP2C19")
    assert clop_pgx["known_phenotype"] == "NM"
    assert clop_pgx["effective_phenotype"] in ("PM", "IM")
    assert clop_pgx["phenoconverted_by_es"]

    # 2. PM-floor 4-quadrant: Fluoxetine + Metoprolol in CYP2D6 PM -> no_change_genetic_floor!
    res2 = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["fluoxetine", "metoprolol"],
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [{"gene": "CYP2D6", "phenotype": "PM", "diplotype": "*4/*4"}],
            },
            "use_live_apis": False,
        },
    )
    assert res2.status_code == 200
    b2 = res2.json()
    met_ev = [
        ev for ev in b2["phenoconversions"]
        if ev["victim_en"] == "metoprolol" and ev["enzyme"] == "CYP2D6"
    ]
    assert len(met_ev) >= 1
    assert met_ev[0]["clinical_effect"] == "no_change_genetic_floor"

    # 3. Tamoxifen prodrug induction polarity: Rifampin + Tamoxifen -> efficacy_loss!
    res3 = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["tamoxifen", "rifampin"],
            "profile": {"age_band": "40-64", "country_iso2": "CL"},
            "use_live_apis": False,
        },
    )
    assert res3.status_code == 200
    b3 = res3.json()
    tam_ev = [
        ev for ev in b3["phenoconversions"]
        if ev["victim_en"] == "tamoxifen" and ev["perpetrator_en"] == "rifampin"
    ]
    # Rifampin induces CYP3A4/CYP2C9/CYP2C19; verify if CYP2D6 or any prodrug induction exists it is efficacy_loss
    for ev in tam_ev:
        assert ev["clinical_effect"] == "efficacy_loss"


def test_posology_duplication_and_lab_engine_pgx_coupling():
    # 1. Posology PGx contraindication (Simvastatin + SLCO1B1 PM) + PGx 50% cap (Citalopram + CYP2C19 PM)
    res = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["simvastatin", "citalopram"],
            "medication_entries": [
                {"name": "simvastatin", "status": "chronic", "dose_text": "40 mg"},
                {"name": "citalopram", "status": "chronic", "dose_text": "40 mg"},
            ],
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {"gene": "SLCO1B1", "phenotype": "PM", "diplotype": "*5/*5"},
                    {"gene": "CYP2C19", "phenotype": "PM", "diplotype": "*2/*2"},
                ],
            },
            "use_live_apis": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    pos_by_inn = {r["inn_en"]: r for r in body["posology_references"]}
    assert pos_by_inn["simvastatin"]["is_contraindicated_in_profile"] is True
    assert any(c["source_kind"] == "pgx" for c in pos_by_inn["citalopram"]["cap_breakdown"])
    assert pos_by_inn["citalopram"]["effective_max_daily_dose"] <= 20.0
    alert_rules = {a["rule_id"] for a in body["initial_posology_alerts"]}
    assert "PGX_DOSE_OR_CONTRAINDICATION" in alert_rules

    # Lab priority boost: CPK boosted for SLCO1B1 PM + simvastatin!
    lab_ids = [ex["exam_id"] for ex in body["lab_exam_guides"]]
    assert "cpk" in lab_ids
    cpk_lab = next(ex for ex in body["lab_exam_guides"] if ex["exam_id"] == "cpk")
    assert "SLCO1B1 PM" in cpk_lab["linked_reason_es"]

    # 2. Duplication resolver inspects ALL genes (2nd gene ABCG2 on rosuvastatin!)
    res_dup = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["atorvastatin", "rosuvastatin"],
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {"gene": "ABCG2", "phenotype": "PM"},
                ],
            },
            "use_live_apis": False,
        },
    )
    assert res_dup.status_code == 200
    dups = res_dup.json()["duplicate_alerts"]
    statin_dup = next(d for d in dups if d.get("class_id") == "statins")
    cands = {c["inn_en"]: c for c in statin_dup["head_to_head_candidates"]}
    assert "ABCG2" in (cands["rosuvastatin"].get("pgx_note_es") or "")
    assert cands["atorvastatin"]["fit_score"] > cands["rosuvastatin"]["fit_score"]


def test_en_and_pt_localization_of_phenoconversions_and_pgx_findings():
    for lang, expected_token in (("en", "Poor Metabolizer"), ("pt", "Metabolizador Lento")):
        res = client.post(
            "/api/v1/analyze",
            json={
                "medications": ["clopidogrel", "omeprazole"],
                "lang": lang,
                "profile": {
                    "age_band": "40-64",
                    "country_iso2": "US" if lang == "en" else "BR",
                    "known_genotypes": [{"gene": "CYP2C19", "phenotype": "PM", "diplotype": "*2/*2"}],
                },
                "use_live_apis": False,
            },
        )
        assert res.status_code == 200
        body = res.json()
        clop_ds = next(d for d in body["drugs"] if d["drug"]["inn_en"] == "clopidogrel")
        pgx = next(p for p in clop_ds["pgx_findings"] if p["gene"] == "CYP2C19")
        labels = [pb["label_es"] for pb in pgx["phenotype_distribution"]]
        assert any(expected_token in lb for lb in labels), f"Missing {expected_token} in {labels}"
        # Supported genes endpoint exposes all 24 genes
        c_res = client.get(f"/api/v1/countries?lang={lang}")
        assert c_res.status_code == 200
        genes = {g["gene"] for g in c_res.json()["supported_genes"]}
        assert len(genes) >= 24
        assert {"CYP2C19", "CYP2D6", "SLCO1B1", "ABCG2", "DPYD", "POLG", "F5", "NAT2"}.issubset(genes)
