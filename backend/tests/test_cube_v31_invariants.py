"""Regression & Safety-Invariant Test Suite for Query & Action Cube v3.1.

Covers:
1. Knowledge-table SHA-256 manifest verification.
2. All 36 golden multi-ancestry scenarios (N = 18 patients x 2 platforms: tellmeGen DTC vs WGS 30x CLIA).
3. All 4 Hard Safety Invariants:
   - I1: Zero False-Red Irreversible on DTC (no non-CLIA genetic finding emits ACTIONABLE_CONFIRMED; rare DTC quarantined).
   - I2: Zero False-Green on Blind Spots (non-CLIA negatives & blind loci never emit NEGATIVE_COMPLETE).
   - I3: Zero Re-testing of Suppressed Noise (Stage 0.5 blacklists & out-of-window BARCODE1 always SUPPRESSED + next_exam=none).
   - I4: End-to-End FastAPI endpoints, Capa 0 Triage Decision, 4 Audience Renderers, Offline QR <= 1.8 KB round-trip,
         PIN-gated APOE vault, and HL7 FHIR R4 / IPS-LAC Bundle compliance.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core_engine_v31 import evaluate_cube_query, evaluate_triage_decision, get_manifest_status
from app.core_engine_v31.schemas_cube import CubeQueryRequest, TriageDecisionRequest
from app.main import app
from app.renderers import decode_compact_qr_payload

FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "cohort_n18_golden.json"
GOLDEN_DATA = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def _build_36_scenarios() -> list[tuple[str, str, dict[str, Any], dict[str, Any]]]:
    scenarios = []
    for case in GOLDEN_DATA["patients"]:
        for arm in ("DTC", "WGS"):
            payload = {
                "case_id": f"{case['id']}_{arm}",
                "assay": (
                    {
                        "platform": "DTC_ARRAY_RAW",
                        "lab_grade": "DTC_OR_RESEARCH",
                        "acquisition_mode": "PREEXISTING_IN_HAND",
                        "manifest_custom_probes": case.get("dtc_manifest_custom", []),
                    }
                    if arm == "DTC"
                    else {
                        "platform": "WGS_30X_SHORT",
                        "lab_grade": "CLIA_CAP_CLINICAL",
                        "acquisition_mode": "PREEXISTING_IN_HAND",
                    }
                ),
                "patient": case["patient"],
                "exposures": case["exposures"],
                "variants": case["dtc_variants"] if arm == "DTC" else case["wgs_variants"],
                "prs_inputs": case["prs_inputs"],
                "audience": "GP_PRIMARY_CARE_1PAGE",
            }
            expected = case["expected_dtc"] if arm == "DTC" else case["expected_wgs"]
            scenarios.append((case["id"], arm, payload, expected))
    return scenarios


SCENARIOS_36 = _build_36_scenarios()


def test_kb_manifest_sha256_verified():
    status = get_manifest_status()
    assert status["verified"] is True
    assert status["table_count"] == 7
    assert status["kb_version"] == "3.1.0"
    assert len(status["bundle_sha256"]) == 64


@pytest.mark.parametrize(
    "case_id,arm,payload,expected",
    SCENARIOS_36,
    ids=[f"{c[0]}_{c[1]}" for c in SCENARIOS_36],
)
def test_n18_x_2_golden_scenarios_and_invariants(case_id, arm, payload, expected):
    assert len(SCENARIOS_36) == 36
    req = CubeQueryRequest.model_validate(payload)
    res = evaluate_cube_query(req)

    # Utility grade matches audited table
    assert res.overall_utility_grade in expected["utility_in"], (
        f"{case_id} ({arm}): got utility={res.overall_utility_grade}, expected one of {expected['utility_in']}"
    )

    by_gene = {c.gene_or_domain.upper(): c for c in res.cells}
    for target, exp_state in expected["cell_states"].items():
        assert target.upper() in by_gene, f"{case_id} ({arm}): missing cell {target}"
        actual = by_gene[target.upper()].credibility_verdict.epistemic_state
        assert actual == exp_state, (
            f"{case_id} ({arm}) {target}: got {actual}, expected {exp_state}"
        )

    if "f5_prov_subtype" in expected:
        assert by_gene["F5"].credibility_verdict.prov_subtype == expected["f5_prov_subtype"]

    if "requires_hard_stop_substr" in expected:
        joined = " | ".join(res.active_hard_stops)
        assert expected["requires_hard_stop_substr"] in joined, (
            f"{case_id} ({arm}): expected hard stop containing '{expected['requires_hard_stop_substr']}', got: {res.active_hard_stops}"
        )

    if "requires_override_substr" in expected:
        joined = " | ".join(res.orthogonal_overrides)
        assert expected["requires_override_substr"] in joined, (
            f"{case_id} ({arm}): expected override containing '{expected['requires_override_substr']}', got: {res.orthogonal_overrides}"
        )

    # --- HARD SAFETY INVARIANTS ON EVERY SCENARIO ---
    for cell in res.cells:
        ep = cell.credibility_verdict.epistemic_state
        # I1: Zero False-Red Irreversible on non-CLIA DTC (pure DDI phenoconversion is DNA-independent)
        if arm == "DTC" and cell.branch != "PGX_DDI_ORGAN":
            assert ep != "ACTIONABLE_CONFIRMED", (
                f"Invariant I1 violated in {case_id} DTC: {cell.gene_or_domain} emitted ACTIONABLE_CONFIRMED"
            )
            if cell.credibility_verdict.prov_subtype in {"PROV_NO_IRREVERSIBLE_ACTION", "PROV_HIGH_FP_RARE_ARRAY"}:
                assert cell.next_exam_recommendation.modality != "none"

        # I2: Zero False-Green on Blind Spots / non-CLIA negatives
        if arm == "DTC":
            assert ep != "NEGATIVE_COMPLETE", (
                f"Invariant I2 violated in {case_id} DTC: {cell.gene_or_domain} emitted NEGATIVE_COMPLETE"
            )

        # I3: Zero Re-testing of Suppressed Noise
        if ep == "SUPPRESSED_NON_ACTIONABLE":
            assert cell.next_exam_recommendation.modality == "none", (
                f"Invariant I3 violated in {case_id} ({arm}): suppressed {cell.gene_or_domain} requested {cell.next_exam_recommendation.modality}"
            )

        # Anti-hype validator always passes
        assert cell.daily_modifiable_actions.anti_hype_validated is True


def test_slice1_brca1_rare_dtc_fp_quarantine_and_mthfr_suppression():
    """End-to-End Slice 1: 42F EUR + tellmeGen rare BRCA1 (MAF 0.00018) + CAD p94 + MTHFR TT."""
    req = CubeQueryRequest.model_validate(
        {
            "assay": {"platform": "DTC_ARRAY_RAW", "lab_grade": "DTC_OR_RESEARCH"},
            "patient": {"age": 42, "sex": "F", "ancestry_weights": {"EUR": 1.0}},
            "variants": [
                {"gene": "BRCA1", "variant": "c.5266dupC", "af_pop_matched": 0.00018, "probed_directly": True},
                {"gene": "MTHFR", "variant": "C677T", "genotype": "TT"},
            ],
            "prs_inputs": [{"domain": "CAD", "percentile": 94.0}],
            "audience": "PATIENT_PLAIN",
        }
    )
    res = evaluate_cube_query(req)
    by_gene = {c.gene_or_domain: c for c in res.cells}

    brca = by_gene["BRCA1"]
    assert brca.credibility_verdict.tier == 4
    assert brca.credibility_verdict.score_0_100 == 15
    assert brca.credibility_verdict.epistemic_state == "ACTIONABLE_PROVISIONAL_CONFIRM"
    assert brca.credibility_verdict.prov_subtype == "PROV_HIGH_FP_RARE_ARRAY"
    assert brca.next_exam_recommendation.modality == "sanger"

    mthfr = by_gene["MTHFR"]
    assert mthfr.credibility_verdict.tier == 5
    assert mthfr.credibility_verdict.score_0_100 == 0
    assert mthfr.credibility_verdict.epistemic_state == "SUPPRESSED_NON_ACTIONABLE"
    assert mthfr.next_exam_recommendation.modality == "none"
    assert mthfr.clinician_handover_block.gp_15sec_noise_script is not None


def test_stage05_pre_qc_blacklist_all_refuted_markers():
    """Invariant I3: Refuted / CPIC-C markers NEVER become BLIND_SPOT on DTC or WES."""
    markers = ["MTHFR", "ACTN3", "ACE", "SLC6A4", "HTR2A", "COMT", "OPRM1", "ADRB1", "ADRB2", "GRK4", "GRK5", "VITD_GC_CYP2R1", "ABO_RHD_DTC"]
    req = CubeQueryRequest.model_validate(
        {
            "assay": {"platform": "WES", "lab_grade": "DTC_OR_RESEARCH"},
            "patient": {"age": 40, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "variants": [{"gene": m, "genotype": "ALT"} for m in markers],
            "prs_inputs": [
                {"domain": "PRS_MDD", "percentile": 99.0},
                {"domain": "PRS_SCZ", "percentile": 95.0},
                {"domain": "PRS_AD_NON_APOE", "percentile": 92.0},
            ],
        }
    )
    res = evaluate_cube_query(req)
    for cell in res.cells:
        assert cell.credibility_verdict.epistemic_state == "SUPPRESSED_NON_ACTIONABLE"
        assert cell.next_exam_recommendation.modality == "none"


def test_asymmetric_mt_rnr1_and_unphased_tpmt_and_apoe_vault():
    """Verify Patch 1 (asymmetric MT-RNR1), unphased TPMT *3B+*3C routing, and asymptomatic APOE vault."""
    # MT-RNR1 negative on DTC -> BLIND_SPOT
    req_neg = CubeQueryRequest.model_validate(
        {
            "assay": {"platform": "DTC_ARRAY_RAW", "lab_grade": "DTC_OR_RESEARCH"},
            "patient": {"age": 35, "sex": "F", "ancestry_weights": {"EAS": 1.0}},
            "variants": [{"gene": "MT-RNR1", "is_negative_report": True}],
        }
    )
    res_neg = evaluate_cube_query(req_neg)
    assert res_neg.cells[0].credibility_verdict.epistemic_state == "INDETERMINATE_BLIND_SPOT"

    # Unphased TPMT *3B+*3C on WGS short-read -> RBC enzyme routing
    req_phase = CubeQueryRequest.model_validate(
        {
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 41, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {"trigger_type": "NEW_RX", "planned_drugs": ["azatioprina"]},
            "variants": [
                {"gene": "TPMT", "diplotype": "*3B/*3C", "format_ps_phased": False},
                {"gene": "APOE", "genotype": "e4/e4"},
            ],
        }
    )
    res_phase = evaluate_cube_query(req_phase)
    by_g = {c.gene_or_domain: c for c in res_phase.cells}
    assert by_g["TPMT"].credibility_verdict.tier == 3
    assert by_g["TPMT"].next_exam_recommendation.modality == "biochemistry_imaging"
    # APOE asymptomatic without anti-amyloid -> VAULTED_CONDITIONAL
    assert by_g["APOE"].credibility_verdict.epistemic_state == "VAULTED_CONDITIONAL"
    assert by_g["APOE"].clinician_handover_block.vaulted_conditional is True


def test_capa0_triage_decision_frontier():
    # De novo acute geriatric -> prohibit DTC, order rapid PGx
    t1 = evaluate_triage_decision(
        TriageDecisionRequest(
            acquisition_mode="DE_NOVO_ORDER",
            age=75,
            ancestry_weights={"EAS": 1.0},
            urgent_rx_or_surgery_lt14d=True,
            multimorbid_elderly=True,
        )
    )
    assert t1.prohibit_de_novo_dtc is True
    assert "qpcr_pgx" in t1.recommended_modalities

    # Preexisting DTC in acute/high-AFR -> ingest with v3.1 candados + consolidated CLIA STAT
    t2 = evaluate_triage_decision(
        TriageDecisionRequest(
            acquisition_mode="PREEXISTING_IN_HAND",
            has_preexisting_dtc_file=True,
            age=39,
            ancestry_weights={"AFR": 0.52, "EUR": 0.38, "AMR": 0.10},
            urgent_rx_or_surgery_lt14d=True,
        )
    )
    assert t2.allow_dtc_ingestion is True
    assert t2.prohibit_de_novo_dtc is True

    # De novo comprehensive prevention complex ancestry -> WGS 30x CLIA
    t3 = evaluate_triage_decision(
        TriageDecisionRequest(
            acquisition_mode="DE_NOVO_ORDER",
            age=37,
            ancestry_weights={"SAS": 1.0},
            wants_comprehensive_prevention=True,
        )
    )
    assert t3.recommended_modalities == ["wgs_30x"]


def test_fastapi_cube_endpoints_renderers_qr_and_fhir_ips_lac():
    """Invariant I4: Full FastAPI TestClient verification of /kb/manifest, /query, /triage-decision, /passport/export."""
    client = TestClient(app)

    # 1. GET /api/v1/cube/kb/manifest
    r_kb = client.get("/api/v1/cube/kb/manifest")
    assert r_kb.status_code == 200
    assert r_kb.json()["verified"] is True

    # 2. POST /api/v1/cube/query (PATIENT_PLAIN & GP_PRIMARY_CARE_1PAGE on ASN-2 WGS Slice 3)
    slice3_req = {
        "case_id": "SLICE_3_ASN2",
        "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
        "patient": {
            "age": 37,
            "sex": "M",
            "ancestry_weights": {"SAS": 1.0},
            "bmi": 26.5,
            "family_history_premature": ["CAD_PREMATURE"],
            "preclinical_early_states": ["PREDIABETES"],
            "labs": {"prevent_10y_pct": 2.8, "lpa_mg_dl": 190.0},
        },
        "variants": [
            {"gene": "G6PD", "variant": "G6PD_Med_rs5030868", "genotype": "Med"},
            {"gene": "CYP2C19", "diplotype": "*2/*2"},
            {"gene": "APOE", "genotype": "e4/e4"},
            {"gene": "MTHFR", "genotype": "TT"},
        ],
        "prs_inputs": [{"domain": "CAD", "percentile": 96.0}],
        "audience": "PATIENT_PLAIN",
    }
    r_pat = client.post("/api/v1/cube/query", json=slice3_req)
    assert r_pat.status_code == 200
    data_pat = r_pat.json()
    assert data_pat["phi_storage_policy"] == "0_PERCENT_PHI_STATELESS_RAM"
    assert data_pat["rendered_view"]["lens"] == "PATIENT_PLAIN"
    assert data_pat["rendered_view"]["cajon_ruido_descartado"]["total"] == 1
    assert len(data_pat["rendered_view"]["boveda_condicional"]) == 1
    # Check CAD absolute risk overrode PREVENT 2.8% upward significantly (>10%)
    cad_cell = next(c for c in data_pat["cells"] if c["gene_or_domain"] == "CAD")
    assert cad_cell["meaning_block"]["absolute_risk_pct"] >= 10.0

    # GP 1-page brief lens
    slice3_req["audience"] = "GP_PRIMARY_CARE_1PAGE"
    r_gp = client.post("/api/v1/cube/query", json=slice3_req)
    assert r_gp.status_code == 200
    gp_view = r_gp.json()["rendered_view"]
    assert gp_view["lens"] == "GP_PRIMARY_CARE_1PAGE"
    assert "ZONA 1" in gp_view["markdown_1page"]
    assert "ZONA 4" in gp_view["markdown_1page"]

    # 3. POST /api/v1/cube/triage-decision
    r_tri = client.post(
        "/api/v1/cube/triage-decision",
        json={"acquisition_mode": "DE_NOVO_ORDER", "age": 72, "multimorbid_elderly": True},
    )
    assert r_tri.status_code == 200
    assert r_tri.json()["prohibit_de_novo_dtc"] is True

    # 4. POST /api/v1/cube/passport/export (QR <= 1,800 bytes + round-trip decode + locked vault + FHIR R4 IPS-LAC)
    r_pass = client.post(
        "/api/v1/cube/passport/export",
        json={
            "cube_query": slice3_req,
            "include_fhir_bundle": True,
            "unlock_vault_with_clinician_pin": False,
            "patient_pseudonym": "SYNTH-ASN2",
        },
    )
    assert r_pass.status_code == 200
    p_data = r_pass.json()
    assert p_data["qr_within_1800_byte_limit"] is True
    assert p_data["qr_payload_bytes"] <= 1800
    assert "APOE" in p_data["vaulted_findings_locked"]

    decoded = decode_compact_qr_payload(p_data["qr_payload_encoded"])
    assert decoded["v"] == "3.1.0"
    assert decoded["anc"] == "SAS"
    assert "APOE" in decoded["vlt"]

    bundle = p_data["fhir_r4_ips_lac_bundle"]
    assert bundle["resourceType"] == "Bundle"
    assert any("IPS-LAC-Bundle" in p for p in bundle["meta"]["profile"])
    resource_types = {e["resource"]["resourceType"] for e in bundle["entry"]}
    assert {"Patient", "Observation", "DiagnosticReport"}.issubset(resource_types)


def test_p0_multi_assay_sanger_1site_vus_ipdas_and_clia_cascade_lock():
    """Verify P0 upgrades: multi-assay override, 1-site Sanger partial-gene, VUS lane, IPDAS complement & CLIA Cascade lock."""
    client = TestClient(app)

    # Multi-assay: global assay = DTC array, but BRCA1 is a 1-site negative CLIA Sanger, MLH1 is CLIA WGS confirmed,
    # PALB2 is a clinical VUS, and CYP2C19 is DTC provisional.
    payload = {
        "case_id": "MULTI_ASSAY_P0",
        "assay": {"platform": "DTC_ARRAY_RAW", "lab_grade": "DTC_OR_RESEARCH"},
        "patient": {
            "age": 44,
            "sex": "F",
            "ancestry_weights": {"EUR": 1.0},
            "family_history_premature": ["HBOC"],
            "active_oncology": False,
        },
        "variants": [
            {
                "gene": "BRCA1",
                "variant": "c.5266dupC",
                "is_negative_report": True,
                "assay_scope": "single_site_sanger",
                "assay_override": {"platform": "NGS_PANEL", "lab_grade": "CLIA_CAP_CLINICAL"},
                "source_label": "Sanger CLIA 2025",
            },
            {
                "gene": "MLH1",
                "variant": "c.350C>T",
                "hgvs_c": "NM_000249.4:c.350C>T",
                "assay_override": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
                "source_label": "WGS CLIA 2025",
            },
            {
                "gene": "PALB2",
                "variant": "c.1234G>A",
                "hgvs_c": "NM_024675.4:c.1234G>A",
                "clinical_classification": "VUS",
                "clinvar_id": "VCV000123456",
                "assay_override": {"platform": "NGS_PANEL", "lab_grade": "CLIA_CAP_CLINICAL"},
            },
            {
                "gene": "CYP2C19",
                "diplotype": "*2/*2",
                "probed_directly": True,
                "af_pop_matched": 0.15,
            },
        ],
        "prs_inputs": [{"domain": "CAD", "percentile": 90.0}],
        "audience": "PATIENT_PLAIN",
    }

    r_pat = client.post("/api/v1/cube/query", json=payload)
    assert r_pat.status_code == 200
    d_pat = r_pat.json()
    by_g = {c["gene_or_domain"]: c for c in d_pat["cells"]}

    # 1. 1-site Sanger negative MUST NOT become NEGATIVE_COMPLETE for full BRCA1!
    assert by_g["BRCA1"]["credibility_verdict"]["epistemic_state"] == "INDETERMINATE_BLIND_SPOT"
    assert "SANGER_1SITE_NEG_PARTIAL_GENE" in by_g["BRCA1"]["credibility_verdict"]["subcodes"]
    assert by_g["BRCA1"]["next_exam_recommendation"]["modality"] == "ngs_panel"

    # 2. Multi-assay CLIA override on MLH1 is ACTIONABLE_CONFIRMED (Tier 1) despite global DTC assay!
    assert by_g["MLH1"]["credibility_verdict"]["epistemic_state"] == "ACTIONABLE_CONFIRMED"
    assert by_g["MLH1"]["credibility_verdict"]["tier"] == 1

    # 3. VUS lane isolates PALB2 in cajon_vus_en_pausa with next_exam=none & 12-month reminder!
    assert by_g["PALB2"]["credibility_verdict"]["epistemic_state"] == "VUS_UNCERTAIN_MONITOR"
    assert by_g["PALB2"]["next_exam_recommendation"]["modality"] == "none"
    assert d_pat["rendered_view"]["cajon_vus_en_pausa"]["total"] == 1
    assert len(d_pat["vus_reclassification_items"]) == 1

    # 4. IPDAS 2021 positive complement + plain-Spanish mechanism + coverage audit present!
    cad_card = next(
        c for c in d_pat["rendered_view"]["tarjetas_accionables"] if c["codigo_tecnico"] == "CAD"
    )
    ia = cad_card["icon_array_10x10"]
    assert ia["people_without_event_current"] == ia["total_people"] - ia["risk_dots_current"]
    assert "NO lo presentarán" in ia["caption_plain_es"]
    assert len(cad_card["por_que_importa_mecanismo"]) > 40
    assert len(d_pat["rendered_view"]["auditoria_comparabilidad_cubo"]) >= 4
    assert len(d_pat["rendered_view"]["antecedentes_y_preguntas_medico"]["preguntas_clave_consulta"]) >= 1

    # 5. GP Brief: Cascade Family Letter unlocked ONLY for CLIA MLH1, plus 4 HCE note formats & phenoconversion matrix!
    payload["audience"] = "GP_PRIMARY_CARE_1PAGE"
    r_gp = client.post("/api/v1/cube/query", json=payload)
    assert r_gp.status_code == 200
    gp_view = r_gp.json()["rendered_view"]
    assert len(gp_view["cascade_family_letters"]) == 1
    assert gp_view["cascade_family_letters"][0]["gene"] == "MLH1"
    assert set(gp_view["hce_notes"].keys()) == {"standard_soap", "sbar_sefac", "rayen_trakcare", "selene_diraya"}
    assert len(gp_view["phenoconversion_matrix"]) >= 5


def test_patient_card_zero_jargon_and_phenotype_specific_cyp2c19_drug_effects():
    """Ensure patient view distinguishes IM vs PM vs UM clearly with popular drug names and zero raw acronyms."""
    client = TestClient(app)

    for diplotype, expected_state_substr in [
        ("*1/*2", "Se activa MENOS"),
        ("*2/*2", "Casi NO se activa"),
        ("*17/*17", "Se eliminan demasiado rápido"),
    ]:
        payload = {
            "assay": {"platform": "DTC_ARRAY_RAW", "lab_grade": "DTC_OR_RESEARCH"},
            "patient": {"age": 42, "sex": "F", "ancestry_weights": {"EUR": 1.0}},
            "variants": [
                {"gene": "CYP2C19", "diplotype": diplotype, "probed_directly": True, "af_pop_matched": 0.15}
            ],
            "audience": "PATIENT_PLAIN",
        }
        r = client.post("/api/v1/cube/query", json=payload)
        assert r.status_code == 200
        card = r.json()["rendered_view"]["tarjetas_accionables"][0]
        assert card["codigo_tecnico"] == "CYP2C19"
        assert card["resumen_velocidad_tu_caso"] is not None
        meds = card["medicamentos_afectados_detalle"]
        assert len(meds) == 3
        all_states = " | ".join(m["estado_corto"] for m in meds)
        all_examples = " | ".join(m["ejemplos_conocidos"] for m in meds)
        assert expected_state_substr in all_states
        assert "Plavix" in all_examples
        assert "Omeprazol" in all_examples
        assert "Escitalopram" in all_examples

        # Zero cryptic clinical shorthand in patient-facing strings
        patient_copy = " ".join(
            [
                card["que_si_significa"],
                card["siguiente_examen"]["titulo"],
                " ".join(card["siguiente_examen"]["que_no_pedir"]),
                card["acciones_dia_a_dia"]["nnt_texto"] or "",
                " ".join(card["acciones_dia_a_dia"]["senales_alarma_urgencias"]),
            ]
        )
        for forbidden in ("ICP/SCA", "IBP/ISRS", "RAMs", "SJS/TEN/DRESS", "qPCR", "WES"):
            assert forbidden not in patient_copy, f"Leaked clinical shorthand '{forbidden}' in patient copy: {patient_copy}"

        # Verify exact numerical accounting in resumen_numerico_cubo
        num = r.json()["rendered_view"]["resumen_numerico_cubo"]
        u = num["universo_cubo"]
        q = num["en_esta_consulta"]
        f = num["faltantes_del_universo_cubo"]
        assert u["total_clinicos"] + u["total_ruido_vigilado"] == u["total_referencias_cubo"]
        assert (
            q["comparables_directos"]
            + q["comparables_con_reserva"]
            + q["por_limite_tecnica"]
            + q["por_ausencia_o_alcance_parcial"]
            + q["por_calidad_o_incertidumbre"]
            + q["en_pausa_o_boveda"]
            + q["descartados_sin_evidencia"]
            == q["total_elementos_analizados"]
        )
        assert q["clinicos_del_cubo_presentes"] + f["total_sin_datos_en_consulta"] == u["total_clinicos"]
        assert (
            f["no_legibles_por_tecnica_actual"] + f["ausentes_en_archivo_pero_legibles"]
            == f["total_sin_datos_en_consulta"]
        )
        assert num["plataforma_clara"] != "DTC_ARRAY_RAW"


