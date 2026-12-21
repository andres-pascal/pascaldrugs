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
    assert status["kb_version"] == "3.2.0"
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
    assert decoded["v"] == "3.2.0"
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


# ===========================================================================
# CORE v3.2 FORENSIC P0 REGRESSION BATTERY
# ===========================================================================


def test_p0_pgx_cyp2c19_2_17_tpmt_cyp3a5_hlab1502_crp_and_bilingual():
    """Verify Core v3.2 P0 PGx fixes: CYP2C19 *2/*17=IM, TPMT PM, CYP3A5 *3/*3 non-expresser,
    HLA-B*15:02 lamotrigine block, CYP2C9 CRP=1.0, and bilingual/brand drug normalization."""
    client = TestClient(app)

    # 1. CYP2C19 *2/*17 + brand "Plavix" -> MUST be IM (NOT NM!) & fire TIER_0_STAT
    r_cyp = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 58, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {"planned_drugs": ["Plavix"], "trigger_type": "NEW_RX"},
            "variants": [{"gene": "CYP2C19", "diplotype": "*2/*17", "dp": 35, "gq": 99}],
            "audience": "GP_PRIMARY_CARE_1PAGE",
        },
    )
    assert r_cyp.status_code == 200
    d_cyp = r_cyp.json()
    c2c19 = next(c for c in d_cyp["cells"] if c["gene_or_domain"] == "CYP2C19")
    assert c2c19["provenance_detail"]["eff_pheno"] == "IM"
    assert c2c19["alert_tier"] == "TIER_0_STAT"
    assert any("STAT_CLOPIDOGREL_SWITCH" in hs for hs in d_cyp["active_hard_stops"])

    # 2. TPMT *3A/*3A + English "azathioprine" -> PM + TIER_0_STAT Hard-Stop
    r_tpmt = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 34, "sex": "F", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {"planned_drugs": ["azathioprine"], "trigger_type": "NEW_RX"},
            "variants": [{"gene": "TPMT", "diplotype": "*3A/*3A", "dp": 40, "gq": 99}],
            "audience": "GP_PRIMARY_CARE_1PAGE",
        },
    )
    assert r_tpmt.status_code == 200
    d_tpmt = r_tpmt.json()
    c_tpmt = next(c for c in d_tpmt["cells"] if c["gene_or_domain"] == "TPMT")
    assert c_tpmt["provenance_detail"]["eff_pheno"] == "PM"
    assert c_tpmt["alert_tier"] == "TIER_0_STAT"
    assert any("STAT_THIOPURINE_STOP" in hs for hs in d_tpmt["active_hard_stops"])

    # 3. CYP3A5 *3/*3 (non-expresser) + tacrolimus -> standard dose (NEVER 1.5-2x increase!)
    r_3a5 = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 48, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {"planned_drugs": ["tacrolimus"], "trigger_type": "NEW_RX"},
            "variants": [{"gene": "CYP3A5", "diplotype": "*3/*3", "dp": 35, "gq": 99}],
            "audience": "PATIENT_PLAIN",
        },
    )
    assert r_3a5.status_code == 200
    d_3a5 = r_3a5.json()
    c_3a5 = next(c for c in d_3a5["cells"] if c["gene_or_domain"] == "CYP3A5")
    assert c_3a5["provenance_detail"]["eff_pheno"] == "NON_EXPRESSER"
    assert c_3a5["alert_tier"] != "TIER_0_STAT"
    pat_3a5 = next(c for c in d_3a5["rendered_view"]["tarjetas_accionables"] if c["codigo_tecnico"] == "CYP3A5")
    assert "estándar" in pat_3a5["resumen_velocidad_tu_caso"]["etiqueta_clara"].lower()
    assert "más rápido" not in pat_3a5["resumen_velocidad_tu_caso"]["etiqueta_clara"].lower()

    # 4. HLA-B*15:02 + "lamotrigine" -> TIER_0_STAT and lamotrigine MUST NOT be in safe alternatives
    r_hla = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "NGS_PANEL", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 30, "sex": "F", "ancestry_weights": {"EAS": 1.0}},
            "exposures": {"planned_drugs": ["lamotrigine"], "trigger_type": "NEW_RX"},
            "variants": [{"gene": "HLA-B*15:02", "variant": "HLA-B*15:02_POS", "dp": 50, "gq": 99}],
            "audience": "GP_PRIMARY_CARE_1PAGE",
        },
    )
    assert r_hla.status_code == 200
    d_hla = r_hla.json()
    c_hla = next(c for c in d_hla["cells"] if c["gene_or_domain"] == "HLA-B*15:02")
    assert c_hla["alert_tier"] == "TIER_0_STAT"
    assert not any("lamotrigin" in a.lower() for a in c_hla["clinician_handover_block"]["alternatives"])

    # 5. CYP2C9 *1/*3 + elevated CRP=120 mg/L -> phi_inflam MUST equal 1.0 & keep IM (NEVER promote to NM!)
    r_crp = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 65, "sex": "M", "ancestry_weights": {"EUR": 1.0}, "crp_mg_l": 120.0},
            "exposures": {"active_drugs": ["warfarin"], "trigger_type": "NEW_RX"},
            "variants": [{"gene": "CYP2C9", "diplotype": "*1/*3", "dp": 35, "gq": 99}],
            "audience": "GP_PRIMARY_CARE_1PAGE",
        },
    )
    assert r_crp.status_code == 200
    d_crp = r_crp.json()
    pm_c9 = next(p for p in d_crp["phenoconversion_matrix"] if p["enzyme"] == "CYP2C9")
    assert pm_c9["phi_inflam"] == 1.0
    c_c9 = next(c for c in d_crp["cells"] if c["gene_or_domain"] == "CYP2C9")
    assert c_c9["provenance_detail"]["eff_pheno"] == "IM"


def test_p0_pgx_eff_pheno_gates_opioid_um_and_new_core_v32_genes():
    """Verify eff_pheno gates (UGT1A1 IM, CYP2D6 NM vs UM lethal opioid toxicity, IM<=1.24)
    and new Core v3.2 PGx handlers (HLA-B*57:01, CYP2B6, NAT2, BCHE, CYP3A4)."""
    client = TestClient(app)

    # 1. UGT1A1 *1/*28 (IM) + accented "irinotecán" -> MUST NOT fire STAT dose reduction!
    r_ugt = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 55, "sex": "M", "ancestry_weights": {"EUR": 1.0}, "active_oncology": True},
            "exposures": {"planned_drugs": ["irinotecán"], "trigger_type": "PLANNED_SURGERY_CHEMO"},
            "variants": [{"gene": "UGT1A1", "diplotype": "*1/*28", "dp": 35, "gq": 99}],
        },
    )
    assert r_ugt.status_code == 200
    c_ugt = next(c for c in r_ugt.json()["cells"] if c["gene_or_domain"] == "UGT1A1")
    assert c_ugt["provenance_detail"]["eff_pheno"] == "IM"
    assert c_ugt["alert_tier"] != "TIER_0_STAT"

    # 2. CYP2D6 *1/*1 (NM) + accented "codeína" -> MUST NOT fire STAT; CYP2D6 *1x2/*1 (UM) -> MUST fire STAT opioid toxicity!
    r_nm = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 40, "sex": "F", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {"planned_drugs": ["codeína"], "trigger_type": "NEW_RX"},
            "variants": [{"gene": "CYP2D6", "diplotype": "*1/*1", "dp": 35, "gq": 99}],
        },
    )
    c_nm = next(c for c in r_nm.json()["cells"] if c["gene_or_domain"] == "CYP2D6")
    assert c_nm["provenance_detail"]["eff_pheno"] == "NM"
    assert c_nm["alert_tier"] != "TIER_0_STAT"

    r_um = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 40, "sex": "F", "ancestry_weights": {"MENA": 1.0}},
            "exposures": {"planned_drugs": ["codeína"], "trigger_type": "NEW_RX"},
            "variants": [{"gene": "CYP2D6", "diplotype": "*1x2/*1", "dp": 35, "gq": 99}],
        },
    )
    d_um = r_um.json()
    c_um = next(c for c in d_um["cells"] if c["gene_or_domain"] == "CYP2D6")
    assert c_um["provenance_detail"]["eff_pheno"] == "UM"
    assert c_um["alert_tier"] == "TIER_0_STAT"
    assert any("OPIOID" in hs or "UM" in hs for hs in d_um["active_hard_stops"])

    # 3. New Core v3.2 genes: HLA-B*57:01 (abacavir, NOT carbamazepina!), BCHE, CYP2B6, NAT2, CYP3A4
    r_new = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 50, "sex": "M", "ancestry_weights": {"EUR": 1.0}, "planned_surgery": True},
            "exposures": {"planned_drugs": ["Triumeq", "Zoloft", "hidralazina", "Seroquel"], "trigger_type": "NEW_RX"},
            "variants": [
                {"gene": "HLA-B*57:01", "variant": "HLA-B*57:01_POS", "dp": 40, "gq": 99},
                {"gene": "BCHE", "variant": "p.Asp70Gly", "dp": 40, "gq": 99},
                {"gene": "CYP2B6", "diplotype": "*6/*6", "dp": 40, "gq": 99},
                {"gene": "NAT2", "diplotype": "*5/*6", "dp": 40, "gq": 99},
                {"gene": "CYP3A4", "diplotype": "*22/*22", "dp": 40, "gq": 99},
            ],
            "audience": "PATIENT_PLAIN",
        },
    )
    assert r_new.status_code == 200
    d_new = r_new.json()
    by_g = {c["gene_or_domain"]: c for c in d_new["cells"]}
    assert by_g["HLA-B*57:01"]["alert_tier"] == "TIER_0_STAT"
    assert by_g["BCHE"]["alert_tier"] == "TIER_0_STAT"
    assert by_g["CYP2B6"]["alert_tier"] == "TIER_0_STAT"
    assert by_g["NAT2"]["alert_tier"] == "TIER_0_STAT"
    assert by_g["CYP3A4"]["alert_tier"] == "TIER_0_STAT"

    pat_abac = next(c for c in d_new["rendered_view"]["tarjetas_accionables"] if c["codigo_tecnico"] == "HLA-B*57:01")
    assert "abacavir" in pat_abac["que_si_significa"].lower()
    assert "carbamazepina" not in pat_abac["que_si_significa"].lower()


def test_p0_joint_iwpc_warfarin_and_non_cyp_lethal_phenoconverters():
    """Verify authentic Stage 2.5 joint IWPC warfarin (VKORC1+CYP2C9+CYP4F2), non-CYP lethal DDI
    (brivudina->DPYD, alopurinol+azatioprina->XO), Paxlovid->CYP3A4, and active strong inducers."""
    client = TestClient(app)

    # 1. Stage 2.5 joint IWPC warfarin synthesis + VKORC1 G/G vs A/A ordering
    r_aa = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 65, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {"planned_drugs": ["warfarin"], "trigger_type": "NEW_RX"},
            "variants": [
                {"gene": "VKORC1", "genotype": "A/A", "dp": 35, "gq": 99},
                {"gene": "CYP2C9", "diplotype": "*1/*3", "dp": 35, "gq": 99},
                {"gene": "CYP4F2", "diplotype": "*1/*3", "dp": 35, "gq": 99},
            ],
        },
    )
    assert r_aa.status_code == 200
    c_vk_aa = next(c for c in r_aa.json()["cells"] if c["gene_or_domain"] == "VKORC1")
    joint_aa = c_vk_aa["provenance_detail"]["joint_iwpc_daily_mg"]
    assert 1.0 <= joint_aa <= 3.5

    r_gg = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 65, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {"planned_drugs": ["warfarin"], "trigger_type": "NEW_RX"},
            "variants": [
                {"gene": "VKORC1", "genotype": "G/G", "dp": 35, "gq": 99},
                {"gene": "CYP2C9", "diplotype": "*1/*1", "dp": 35, "gq": 99},
            ],
        },
    )
    c_vk_gg = next(c for c in r_gg.json()["cells"] if c["gene_or_domain"] == "VKORC1")
    assert c_vk_gg["provenance_detail"]["joint_iwpc_daily_mg"] > joint_aa + 1.5

    # 2. Lethal non-CYP DDI: brivudina -> DPYD=0.0, alopurinol + azatioprina -> XO_THIOPURINE, Paxlovid -> CYP3A4=0.0
    r_ddi = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "DTC_ARRAY_RAW", "lab_grade": "DTC_OR_RESEARCH"},
            "patient": {"age": 62, "sex": "F", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {
                "active_drugs": ["brivudina", "alopurinol", "azatioprina", "Paxlovid"],
                "trigger_type": "NEW_RX",
            },
            "variants": [],
        },
    )
    assert r_ddi.status_code == 200
    d_ddi = r_ddi.json()
    by_g = {c["gene_or_domain"]: c for c in d_ddi["cells"]}
    assert by_g["DPYD_DDI_PHENOCONVERSION"]["alert_tier"] == "TIER_0_STAT"
    assert by_g["XO_THIOPURINE_DDI_PHENOCONVERSION"]["alert_tier"] == "TIER_0_STAT"
    assert by_g["CYP3A4_DDI_PHENOCONVERSION"]["alert_tier"] == "TIER_0_STAT"
    assert any("brivudina" in hs.lower() for hs in d_ddi["active_hard_stops"])
    assert any("azatioprina" in hs.lower() for hs in d_ddi["active_hard_stops"])

    # 3. Active strong inducer (rifampicina) emits ONE consolidated CYP_STRONG_INDUCER_PHENOCONVERSION cell
    r_ind = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "DTC_ARRAY_RAW", "lab_grade": "DTC_OR_RESEARCH"},
            "patient": {"age": 45, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {"active_drugs": ["rifampicina"], "trigger_type": "NEW_RX"},
            "variants": [],
        },
    )
    assert r_ind.status_code == 200
    ind_cells = [c for c in r_ind.json()["cells"] if c["gene_or_domain"] == "CYP_STRONG_INDUCER_PHENOCONVERSION"]
    assert len(ind_cells) == 1
    assert ind_cells[0]["credibility_verdict"]["epistemic_state"] == "ACTIONABLE_CONFIRMED"


def test_p0_acmg_sf_v33_84_genes_stage15_gates_and_dtc_quarantine():
    """Verify exact 84 ACMG SF v3.3 genes (CDH1 excluded), Stage 1.5 gates (B_LB, AR monoallelic,
    ABCD1 XX vs XY, PCSK9 LOF, APC I1307K, TTN non-high-PSI), active CLIA handlers & DTC quarantine."""
    from app.core_engine_v31.kb_loader import get_kb_bundle

    acmg_kb = get_kb_bundle()["acmg_monogenic_v31"]
    sf33 = acmg_kb["high_penetrance_acmg_sf_v33"]
    assert len(sf33) == 84
    assert "CDH1" not in sf33
    assert {"ABCD1", "CYP27A1", "PLN", "LDLR", "MYBPC3", "KCNQ1", "TTN", "TTR"}.issubset(sf33.keys())

    client = TestClient(app)

    # 1. Stage 1.5 suppression gates in 46,XX female + active CLIA LDLR / KCNQ1 / MYBPC3 handlers
    r_f = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 38, "sex": "F", "ancestry_weights": {"EUR": 1.0}},
            "exposures": {"trigger_type": "PREEMPTIVE"},
            "variants": [
                {"gene": "BRCA1", "variant": "c.123A>G", "clinical_classification": "B_LB", "dp": 40, "gq": 99},
                {"gene": "MUTYH", "variant": "p.Tyr179Cys", "zygosity": "HET", "dp": 40, "gq": 99},
                {"gene": "ABCD1", "variant": "p.Arg617His", "zygosity": "HET", "dp": 40, "gq": 99},
                {"gene": "PCSK9", "variant": "p.Cys679Ter", "variant_mechanism": "LOF", "dp": 40, "gq": 99},
                {"gene": "APC", "variant": "p.Ile1307Lys", "dp": 40, "gq": 99},
                {"gene": "TTN", "variant": "p.Arg100Cys", "variant_mechanism": "MISSENSE", "dp": 40, "gq": 99},
                {"gene": "LDLR", "variant": "c.662A>G", "dp": 40, "gq": 99},
                {"gene": "KCNQ1", "variant": "p.Arg518Ter", "dp": 40, "gq": 99},
            ],
            "audience": "GP_PRIMARY_CARE_1PAGE",
        },
    )
    assert r_f.status_code == 200
    d_f = r_f.json()
    by_g = {c["gene_or_domain"]: c for c in d_f["cells"]}
    for suppressed_g in ("BRCA1", "MUTYH", "ABCD1", "PCSK9", "APC", "TTN"):
        assert by_g[suppressed_g]["credibility_verdict"]["epistemic_state"] == "SUPPRESSED_NON_ACTIONABLE", (
            f"{suppressed_g} should be suppressed by Stage 1.5 gate"
        )
    assert by_g["LDLR"]["credibility_verdict"]["epistemic_state"] == "ACTIONABLE_CONFIRMED"
    assert by_g["LDLR"]["clinician_handover_block"]["cascade_family_letter_indicated"] is True
    assert by_g["KCNQ1"]["credibility_verdict"]["epistemic_state"] == "ACTIONABLE_CONFIRMED"
    assert by_g["KCNQ1"]["clinician_handover_block"]["cascade_family_letter_indicated"] is True
    assert "alergia" not in by_g["LDLR"]["meaning_block"]["what_it_does_not_mean_no"].lower()

    # 2. ABCD1 in 46,XY male MUST be confirmed and actionable (contrast with 46,XX above)
    r_m = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 32, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "variants": [{"gene": "ABCD1", "variant": "p.Arg617His", "zygosity": "HEMI", "dp": 40, "gq": 99}],
        },
    )
    c_ab_m = next(c for c in r_m.json()["cells"] if c["gene_or_domain"] == "ABCD1")
    assert c_ab_m["credibility_verdict"]["epistemic_state"] == "ACTIONABLE_CONFIRMED"

    # 3. Rare KCNQ1 / MYBPC3 on DTC array MUST be quarantined Tier 4 PROV_HIGH_FP_RARE_ARRAY
    r_dtc = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "DTC_ARRAY_RAW", "lab_grade": "DTC_OR_RESEARCH"},
            "patient": {"age": 35, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "variants": [
                {"gene": "KCNQ1", "variant": "p.Arg518Ter", "af_pop_matched": 0.0002},
                {"gene": "MYBPC3", "variant": "c.1504C>T", "af_pop_matched": 0.0003},
            ],
        },
    )
    by_dtc = {c["gene_or_domain"]: c for c in r_dtc.json()["cells"]}
    for g_rare in ("KCNQ1", "MYBPC3"):
        assert by_dtc[g_rare]["credibility_verdict"]["tier"] == 4
        assert by_dtc[g_rare]["credibility_verdict"]["prov_subtype"] == "PROV_HIGH_FP_RARE_ARRAY"


def test_p0_stage1_qc_gates_wes_tokens_wgs_short_blind_and_exact_blacklist():
    """Verify exact blacklist (ACE never blocks ACE2), drug-gene pair suppression (CYP2D6::oxicodona),
    normalized WES blind tokens, WGS_30X_SHORT blind spots without callers, and QC degradation."""
    from app.core_engine_v31.stage0_to_1_credibility import check_stage05_blacklist

    assert check_stage05_blacklist("ACE") is not None
    assert check_stage05_blacklist("ACE2") is None

    client = TestClient(app)

    # 1. WES normalized tokens ("DPYD HapB3", "CYP2C19 *17", "CYP3A4 *22") -> INDETERMINATE_BLIND_SPOT
    r_wes = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WES", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 50, "sex": "F", "ancestry_weights": {"EUR": 1.0}},
            "variants": [
                {"gene": "DPYD", "variant": "HapB3", "dp": 40, "gq": 99},
                {"gene": "CYP2C19", "diplotype": "*1/*17", "dp": 40, "gq": 99},
                {"gene": "CYP3A4", "diplotype": "*1/*22", "dp": 40, "gq": 99},
            ],
        },
    )
    by_wes = {c["gene_or_domain"]: c for c in r_wes.json()["cells"]}
    for g in ("DPYD", "CYP2C19", "CYP3A4"):
        assert by_wes[g]["credibility_verdict"]["epistemic_state"] == "INDETERMINATE_BLIND_SPOT"

    # 2. WGS_30X_SHORT: SMN1 blind without caller; raw non-CLIA WGS CYP2D6 blind without CYP2D6_CALLER;
    #    QC failures (filter_pass=False, mq=25, TP53 vaf=0.12 CHIP) degrade out of Tier 1
    r_wgs_qc = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "DTC_OR_RESEARCH", "specialized_callers": []},
            "patient": {"age": 68, "sex": "M", "ancestry_weights": {"EUR": 1.0}},
            "variants": [
                {"gene": "SMN1", "variant": "exon7_del", "dp": 35, "gq": 99},
                {"gene": "CYP2D6", "diplotype": "*1/*4", "dp": 35, "gq": 99},
                {"gene": "TP53", "variant": "p.Arg175His", "dp": 40, "gq": 99, "vaf": 0.12},
                {"gene": "SLCO1B1", "diplotype": "*5/*5", "dp": 35, "gq": 99, "filter_pass": False, "mq": 22.0},
            ],
        },
    )
    by_qc = {c["gene_or_domain"]: c for c in r_wgs_qc.json()["cells"]}
    assert by_qc["SMN1"]["credibility_verdict"]["epistemic_state"] == "INDETERMINATE_BLIND_SPOT"
    assert by_qc["CYP2D6"]["credibility_verdict"]["epistemic_state"] == "INDETERMINATE_BLIND_SPOT"
    assert by_qc["TP53"]["credibility_verdict"]["tier"] >= 3
    assert any("CHIP" in sc or "VAF" in sc for sc in by_qc["TP53"]["credibility_verdict"]["subcodes"])
    assert by_qc["SLCO1B1"]["credibility_verdict"]["tier"] >= 3


def test_p0_prs_prostate_multi_crc_breast_sex_ttb_and_panethnic_modifiers():
    """Verify PROSTATE_MULTI (never falls to CAD!), CRC, BREAST sex!=F block & BI-RADS D,
    CAD PREVENT + Lp(a)=50 HR>1.0, MODERATE_COMORBID per-domain TTB, APOL1 biallelic, HFE EASL AND,
    HLA-DQ2 NPV-only, and LCT non-EUR DTC blind spot."""
    client = TestClient(app)

    # 1. PROSTATE_MULTI in 48M AFR + CRC + BREAST blocked in male + CAD PREVENT Lp(a)=50 vs Lp(a)=10
    r_m = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {
                "age": 48,
                "sex": "M",
                "ancestry_weights": {"AFR": 1.0},
                "labs": {"lpa_mg_dl": 50.0},
            },
            "prs_inputs": [
                {"domain": "PROSTATE_MULTI", "percentile": 94.0},
                {"domain": "CRC", "percentile": 92.0},
                {"domain": "BREAST", "percentile": 95.0},
                {"domain": "CAD", "percentile": 85.0, "risk_calculator": "PREVENT"},
            ],
        },
    )
    assert r_m.status_code == 200
    by_m = {c["gene_or_domain"]: c for c in r_m.json()["cells"]}
    assert by_m["PROSTATE_MULTI"]["credibility_verdict"]["epistemic_state"] in {
        "MODIFIER_CALIBRATED",
        "ABSTAIN_DEFER_ORTHOGONAL",
    }
    assert "PROSTATE_MULTI_ANCESTRY_CALIBRATED" in by_m["PROSTATE_MULTI"]["credibility_verdict"]["subcodes"]
    assert "estatina" not in by_m["PROSTATE_MULTI"]["clinician_handover_block"]["one_line_clinical_action"].lower()
    assert by_m["CRC"]["credibility_verdict"]["epistemic_state"] in {
        "MODIFIER_CALIBRATED",
        "ABSTAIN_DEFER_ORTHOGONAL",
    }
    assert by_m["BREAST"]["credibility_verdict"]["epistemic_state"] == "SUPPRESSED_NON_ACTIONABLE"
    assert "LPA_RISK_ENHANCER_APPLIED" in by_m["CAD"]["credibility_verdict"]["subcodes"]
    cad_risk_lpa50 = by_m["CAD"]["meaning_block"]["absolute_risk_pct"]

    r_lpa10 = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 48, "sex": "M", "ancestry_weights": {"AFR": 1.0}, "labs": {"lpa_mg_dl": 10.0}},
            "prs_inputs": [{"domain": "CAD", "percentile": 85.0, "risk_calculator": "PREVENT"}],
        },
    )
    cad_risk_lpa10 = r_lpa10.json()["cells"][0]["meaning_block"]["absolute_risk_pct"]
    assert cad_risk_lpa50 > cad_risk_lpa10

    # 2. MODERATE_COMORBID suppresses BREAST (TTB 10y) while keeping CAD (TTB 5y); BI-RADS D lifts BREAST risk
    r_ttb = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {
                "age": 62,
                "sex": "F",
                "ancestry_weights": {"EUR": 1.0},
                "competing_mortality_tier": "MODERATE_COMORBID",
            },
            "prs_inputs": [
                {"domain": "BREAST", "percentile": 92.0},
                {"domain": "CAD", "percentile": 92.0},
            ],
        },
    )
    by_ttb = {c["gene_or_domain"]: c for c in r_ttb.json()["cells"]}
    assert by_ttb["BREAST"]["credibility_verdict"]["epistemic_state"] == "SUPPRESSED_NON_ACTIONABLE"
    assert by_ttb["CAD"]["credibility_verdict"]["epistemic_state"] in {"MODIFIER_CALIBRATED", "ABSTAIN_DEFER_ORTHOGONAL"}

    r_bd_b = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 45, "sex": "F", "ancestry_weights": {"EUR": 1.0}, "breast_density_birads": "B"},
            "prs_inputs": [{"domain": "BREAST", "percentile": 85.0}],
        },
    )
    r_bd_d = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {"age": 45, "sex": "F", "ancestry_weights": {"EUR": 1.0}, "breast_density_birads": "D"},
            "prs_inputs": [{"domain": "BREAST", "percentile": 85.0}],
        },
    )
    assert (
        r_bd_d.json()["cells"][0]["meaning_block"]["absolute_risk_pct"]
        > r_bd_b.json()["cells"][0]["meaning_block"]["absolute_risk_pct"]
    )

    # 3. Modifiers: APOL1 G0/G1 suppressed; HFE EASL 2022 requires TSAT AND ferritin; HLA-DQ2 NPV-only; LCT non-EUR DTC blind
    r_mod = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "WGS_30X_SHORT", "lab_grade": "CLIA_CAP_CLINICAL"},
            "patient": {
                "age": 42,
                "sex": "F",
                "ancestry_weights": {"AFR": 0.6, "EUR": 0.4},
                "labs": {"ferritin_ng_ml": 350.0, "tsat_pct": 30.0},
            },
            "variants": [
                {"gene": "APOL1", "diplotype": "G0/G1", "zygosity": "HET", "dp": 35, "gq": 99},
                {"gene": "HFE", "genotype": "C282Y/C282Y", "zygosity": "HOM", "dp": 35, "gq": 99},
                {"gene": "HLA-DQ2", "variant": "HLA-DQ2_POS", "dp": 35, "gq": 99},
            ],
            "audience": "PATIENT_PLAIN",
        },
    )
    assert r_mod.status_code == 200
    d_mod = r_mod.json()
    by_mod = {c["gene_or_domain"]: c for c in d_mod["cells"]}
    assert by_mod["APOL1"]["credibility_verdict"]["epistemic_state"] == "SUPPRESSED_NON_ACTIONABLE"
    assert not any("SOBRECARGA" in ov.upper() for ov in d_mod["orthogonal_overrides"])
    pat_dq2 = next(c for c in d_mod["rendered_view"]["tarjetas_accionables"] if c["codigo_tecnico"] == "HLA-DQ2")
    assert "celíaca" in pat_dq2["que_si_significa"].lower()
    assert "carbamazepina" not in pat_dq2["que_si_significa"].lower()

    r_lct_afr_dtc = client.post(
        "/api/v1/cube/query",
        json={
            "assay": {"platform": "DTC_ARRAY_RAW", "lab_grade": "DTC_OR_RESEARCH"},
            "patient": {"age": 35, "sex": "M", "ancestry_weights": {"AFR": 1.0}},
            "variants": [{"gene": "LCT", "variant": "C/C", "probed_directly": True}],
        },
    )
    assert r_lct_afr_dtc.json()["cells"][0]["credibility_verdict"]["epistemic_state"] == "INDETERMINATE_BLIND_SPOT"



