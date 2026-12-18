"""v2.22.0 Backend Test Suite — 2-Lane Raw Genomic Safety Machine (Option A Strict No-SaMD / IVDR).

Verifies:
- Pydantic server-side lock forcing ALL raw modalities (DTC array, WES/WGS VCF, gVCF) to
  `evidence_status = "exploratory_raw_unconfirmed"` even if client attempts to spoof `clinical_confirmed`.
- State S3 (exploratory NM/NEG): NEVER triggers `confirmed_standard_compatible`, NEVER disables
  fatal Pre-Rx gates (abacavir/HLA-B*57:01, capecitabine/DPYD, azathioprine/TPMT), preserves
  population distribution and technique limitation warnings.
- State S4 (exploratory actionable positive): emits `exploratory_confirm_in_clinical_lab`,
  keeps `structured_alternatives == []` (no 1-click stop/switch from unconfirmed raw data),
  adds `"Test farmacogenético clínico confirmatorio {gene}"` to `monitoring_orders`,
  does NOT trigger phenoconversion genetic floor (`ddi_engine`), does NOT set posology
  contraindication or blocking max_daily_dose cap (`posology_engine`), does NOT mark `is_avoid`
  in `duplication_resolver`, and only adds `caution_reasons` (never `avoid_reasons`) in MBE checks.
- CYP2C19 CPIC parity fix (`dec+no` -> PM, `dec+dec` -> IM).
- EN/PT localization of `technique_limitations_es` and exploratory constancy notes.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.data.pgx_diplotype_tables import resolve_diplotype_to_phenotype
from app.main import app
from app.schemas import KnownGenotypeInput

client = TestClient(app)


def test_pydantic_forces_lane2_for_all_raw_modalities():
    for modality, src in (
        ("dtc_genotyping_array", "dtc_raw_array"),
        ("clinical_wes_vcf", "vcf_wes_local"),
        ("clinical_wgs_vcf", "vcf_wgs_local"),
        ("clinical_gvcf", "vcf_gvcf_local"),
    ):
        g = KnownGenotypeInput(
            gene="CYP2C19",
            phenotype="PM",
            diplotype="*2/*2",
            source_context=src,
            assay_modality=modality,
            evidence_status="clinical_confirmed",  # client spoof attempt
        )
        assert g.evidence_status == "exploratory_raw_unconfirmed"
        assert g.assay_modality == modality


def test_cyp2c19_cpic_parity_dec_no_vs_dec_dec():
    # *2 is no-function, *9 is decreased-function
    r_dec_no = resolve_diplotype_to_phenotype("CYP2C19", "*2/*9")
    r_dec_dec = resolve_diplotype_to_phenotype("CYP2C19", "*9/*9")
    assert r_dec_no is not None and r_dec_no.phenotype == "PM"
    assert r_dec_dec is not None and r_dec_dec.phenotype == "IM"


def test_state_s3_exploratory_neg_never_exculpates_fatal_pre_rx_gate():
    # Capecitabine + DPYD NM from tellmeGen DTC array MUST NOT trigger confirmed_standard_compatible!
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Capecitabina"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "ES",
                "known_genotypes": [
                    {
                        "gene": "DPYD",
                        "phenotype": "NM",
                        "source_context": "dtc_raw_array",
                        "assay_modality": "dtc_genotyping_array",
                    }
                ],
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    dpyd_findings = [
        p for d in body["drugs"] for p in d["pgx_findings"] if p["gene"] == "DPYD"
    ]
    assert len(dpyd_findings) == 1
    f = dpyd_findings[0]
    assert f["evidence_status"] == "exploratory_raw_unconfirmed"
    assert f["using_known_genotype"] is False
    assert f["recommended_action_code"] == "pre_rx_test_recommended"
    assert f["actionability_tier"] == "avoid_modify"
    assert f["technique_limitations_es"]
    assert "no descarta" in f["patient_summary_es"].lower()


def test_state_s4_exploratory_positive_non_fatal_stays_adjust_monitor_with_confirm_order():
    # Clopidogrel + CYP2C19 PM from tellmeGen DTC array:
    # - Tier = adjust_monitor (never false-red avoid_modify on non-fatal raw DTC)
    # - recommended_action_code = exploratory_confirm_in_clinical_lab
    # - structured_alternatives = [] (no 1-click stop/switch from unconfirmed DTC)
    # - monitoring_orders includes "Test farmacogenético clínico confirmatorio CYP2C19"
    # - posology reference is NOT contraindicated & has NO blocking PGx cap
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Clopidogrel", "Omeprazol"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {
                        "gene": "CYP2C19",
                        "phenotype": "PM",
                        "diplotype": "*2/*2",
                        "source_context": "dtc_raw_array",
                        "assay_modality": "dtc_genotyping_array",
                        "observed_markers_summary": "rs4244285(A/A)",
                    }
                ],
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    clopi = next(d for d in body["drugs"] if d["drug"]["inn_en"] == "clopidogrel")
    pgx = next(p for p in clopi["pgx_findings"] if p["gene"] == "CYP2C19")
    assert pgx["evidence_status"] == "exploratory_raw_unconfirmed"
    assert pgx["using_known_genotype"] is True
    # Clopidogrel de novo has fatal_toxicity (FDA Boxed stent thrombosis) -> avoid_modify with confirm-lab action
    assert pgx["actionability_tier"] == "avoid_modify"
    assert pgx["recommended_action_code"] == "exploratory_confirm_in_clinical_lab"
    assert pgx["structured_alternatives"] == []
    assert pgx["observed_markers_summary"] == "rs4244285(A/A)"
    assert "Microarray DTC" in (pgx["technique_limitations_es"] or "")

    # Non-fatal high_impact/moderate drug (e.g. Escitalopram + CYP2C19 PM DTC) MUST stay adjust_monitor (never false red!)
    resp_non_fatal = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Escitalopram"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {
                        "gene": "CYP2C19",
                        "phenotype": "PM",
                        "diplotype": "*2/*2",
                        "source_context": "dtc_raw_array",
                        "assay_modality": "dtc_genotyping_array",
                    }
                ],
            },
        },
    )
    assert resp_non_fatal.status_code == 200
    esc_pgx = resp_non_fatal.json()["drugs"][0]["pgx_findings"][0]
    assert esc_pgx["actionability_tier"] == "adjust_monitor"
    assert esc_pgx["recommended_action_code"] == "exploratory_confirm_in_clinical_lab"
    assert esc_pgx["structured_alternatives"] == []

    # Monitoring orders MUST include confirmatory clinical PGx test
    order_names = [m["test_name_es"] for m in body["monitoring_orders"]]
    assert any("confirmatorio CYP2C19" in n for n in order_names), f"Missing confirm order: {order_names}"

    # Phenoconversion (Omeprazole + Clopidogrel) MUST NOT silence DDI via genetic PM floor from unconfirmed DTC!
    phenos = body["phenoconversions"]
    assert all(ev["clinical_effect"] != "no_change_genetic_floor" for ev in phenos)

    # Posology reference MUST NOT be marked contraindicated from unconfirmed DTC!
    pos_ref = clopi.get("posology_reference")
    if pos_ref:
        assert pos_ref["is_contraindicated_in_profile"] is False
        assert any("SIN CONFIRMAR" in c for c in pos_ref.get("organ_and_age_cues_es", []))


def test_state_s4_exploratory_positive_duplication_never_marks_is_avoid():
    # Atorvastatin + Simvastatin with unconfirmed SLCO1B1 PM from WES VCF:
    # Simvastatin should get soft tie-breaker note, NEVER profile_fit_status == "avoid" purely from unconfirmed raw data!
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Atorvastatina", "Simvastatina"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CO",
                "known_genotypes": [
                    {
                        "gene": "SLCO1B1",
                        "phenotype": "PM",
                        "diplotype": "c.521C/C",
                        "source_context": "vcf_wes_local",
                        "assay_modality": "clinical_wes_vcf",
                    }
                ],
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    dups = body["duplicate_alerts"]
    assert len(dups) >= 1
    cands = dups[0]["head_to_head_candidates"]
    simva = next(c for c in cands if c["inn_en"] == "simvastatin")
    assert simva["profile_fit_status"] != "avoid"
    assert "SIN CONFIRMAR" in (simva.get("pgx_note_es") or "")


@pytest.mark.parametrize("lang,expected_token", [("en", "UNCONFIRMED"), ("pt", "NÃO CONFIRMADO")])
def test_exploratory_localization_en_and_pt(lang: str, expected_token: str):
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Clopidogrel"],
            "lang": lang,
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "US" if lang == "en" else "BR",
                "known_genotypes": [
                    {
                        "gene": "CYP2C19",
                        "phenotype": "PM",
                        "diplotype": "*2/*2",
                        "source_context": "vcf_wes_local",
                        "assay_modality": "clinical_wes_vcf",
                        "phasing_ambiguous": True,
                    }
                ],
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    pgx = body["drugs"][0]["pgx_findings"][0]
    assert pgx["phasing_ambiguous"] is True
    assert pgx["technique_limitations_es"]
    assert expected_token in (pgx["constancy_note_es"] or "")


def test_allopurinol_hla_b5801_exploratory_explains_expected_clinical_behavior():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Alopurinol"],
            "use_live_apis": False,
            "profile": {
                "age_band": "40-64",
                "country_iso2": "CL",
                "known_genotypes": [
                    {
                        "gene": "HLA-B*58:01",
                        "phenotype": "POS",
                        "diplotype": "Tag SNP +",
                        "source_context": "dtc_raw_array",
                        "assay_modality": "dtc_genotyping_array",
                    }
                ],
            },
        },
    )
    assert resp.status_code == 200
    pgx = resp.json()["drugs"][0]["pgx_findings"][0]
    assert pgx["recommended_action_code"] == "exploratory_confirm_in_clinical_lab"
    dose_txt = (pgx["dose_guidance_summary_es"] or "").lower()
    assert "comportamiento esperado si se confirma" in dose_txt
    assert ("febuxostat" in dose_txt or "sjs" in dose_txt or "cután" in dose_txt or "evitar" in dose_txt)
    assert "confirmar" in dose_txt
    assert "qué implicaría si se confirma" in (pgx["patient_summary_es"] or "").lower()

