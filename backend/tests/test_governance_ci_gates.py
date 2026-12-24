"""Centralized 7-Gate Governance CI Suite for Concomitant Pascal Knowledge Cube & Guidelines (v2.17.0+).

Every current and future catalog wave (`waves/wave_*/`) AND guideline pack (`guidelines/pack_*/`) MUST pass all 7 gates:
- Gate 1: Clean-Room Commercial & License Provenance (0 restricted commercial/NC mentions including NCCN, 0 DDInter runtime/CSVs)
- Gate 2: No-SaMD Regulatory & Zero Numeric Lab Inputs (ES/EN/PT imperative + diagnostic-assertion linter + 42-biomarker OpenAPI lock)
- Gate 3: Official Provenance, HTTPS URLs, Freshness & Wave/Pack Review Lock (`review_status == "approved"`)
- Gate 4: Structural & Pharmacological Integrity (0 duplicate RxCUIs/INNs/DDIs, WHO ATC format, global schema checks)
- Gate 5: Bidirectional Posology Tier-1 <-> DDI Symmetry & Numeric Posology Bounds
- Gate 6: Search Ranking (#1 exact), ATC-Prefix Allergy Coverage, 0% PHI Demand Sanitizer & ES/EN/PT i18n Layer-1
- Gate 7: Bidirectional Guideline <-> Cube Coherence, 34-Country Clean-Room Deltas, Canonical Vaccines & Freshness Cadence
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import pytest

from app.config import settings
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG
from app.data.ddi_curated import CURATED_DDI_MAP, CURATED_DDIS
from app.data.drugs_es import (
    COMBO_CATALOG,
    DRUG_BY_INN_EN,
    DRUG_CATALOG,
    find_local_combo,
    find_local_drug,
    search_local_drugs,
)
from app.data.pack_v280_posology_reference import (
    FDC_ACETAMINOPHEN_STRENGTH_MG,
    POSOLOGY_CURATED_TIER1,
)
from app.data.transversal_meta import TRANSVERSAL_META_BY_INN
from app.data.wave_registry import (
    WaveManifest,
    WavePosologySpec,
    load_registered_waves,
)
from app.db import (
    _sanitize_unresolved_term_no_phi,
    get_top_unresolved_terms,
    init_db,
    record_unresolved_term_anonymous,
)
from app.engine.burden_and_allergies import evaluate_allergies_and_excipients
from app.engine.ddi_engine import analyze_concomitant_interactions
from app.engine.posology_engine import build_posology_reference_for_drug, validate_initial_doses
from app.engine.vaccine_engine import build_vaccine_guidance
from app.i18n.drug_names import INN_DISPLAY_PT
from app.main import app
from app.schemas import InteractionFinding, NormalizedDrug, PatientProfileInput

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
DATA_DIR = BACKEND_DIR / "app" / "data"
FRONTEND_DIR = REPO_ROOT / "frontend"

RESTRICTED_COMMERCIAL_NC_RE = re.compile(
    r"\b("
    r"UpToDate|DynaMed|Lexicomp|Lexidrug|Micromedex|Sanford|BNF|BNFc|Martindale|"
    r"AHFS|Stockley|DrugBank|Medscape|Epocrates|ClinicalKey|DDInter|Liverpool|"
    r"Beers Criteria|CredibleMeds|DPWG|ClinPGx|PharmGKB|KNMP|PharmVar|PharmCAT|GeneSight|OneOme|Genomind|"
    r"SNPedia|Promethease|Stargazer|PyPGx|Aldy|Genetic\s+Genie|SelfDecode|"
    r"NCCN\s+Compendium|NCCN\s+Guidelines|NCCN\s+Clinical\s+Practice\s+Guidelines|"
    r"BMJ\s+Best\s+Practice|STOPP/START|VisualDx|Vademecum\.es|PR\s+Vademecum|Kairos"
    r")\b",
    re.IGNORECASE,
)

# Negation-aware ES/EN/PT imperative No-SaMD detector (avoids false positives on protective warnings like "nunca debe suspenderse")
NOSAMD_IMPERATIVE_RE = re.compile(
    r"(?<!no\s)(?<!nunca\s)(?<!jam[áa]s\s)(?<!never\s)(?<!do\snot\s)(?<!n[ãa]o\s)"
    r"\b("
    r"suspenda\s+inmediatamente|debe\s+suspender\s+su|tome\s+exactamente|cambie\s+su\s+dosis\s+por|"
    r"stop\s+taking\s+immediately|change\s+your\s+dose\s+to|take\s+exactly|"
    r"pare\s+de\s+tomar\s+imediatamente|altere\s+sua\s+dose\s+para"
    r")\b",
    re.IGNORECASE,
)

# No-SaMD diagnostic assertion blocker (Pascal NEVER confirms a patient's diagnosis from a drug list)
NOSAMD_DIAGNOSTIC_ASSERTION_RE = re.compile(
    r"\b("
    r"usted\s+tiene\s+(?:diabetes|hipertensi[óo]n|asma|c[áa]ncer|vih|epoc|depresi[óo]n)|"
    r"diagn[óo]stico\s+confirmado\s+de|"
    r"you\s+have\s+confirmed\s+(?:diabetes|hypertension|asthma|cancer|hiv)|"
    r"voc[êe]\s+tem\s+diagn[óo]stico\s+confirmado"
    r")\b",
    re.IGNORECASE,
)

# No-SaMD / Non-IVDR Class C: forbid individual diagnostic probabilities & imperative test orders
NOSAMD_GENOMIC_PROBABILITY_RE = re.compile(
    r"\b("
    r"\d{1,3}\s*%\s*(?:de\s+)?(?:probabilidad\s+de\s+portar|certeza\s+diagn[óo]stica|vpp\s+individual)|"
    r"probabilidad\s+diagn[óo]stica\s+individual|"
    r"diagnostic\s+probability\s+of\s+\d|"
    r"probabilidade\s+diagn[óo]stica\s+de\s+\d"
    r")\b",
    re.IGNORECASE,
)
NOSAMD_IMPERATIVE_TEST_ORDER_RE = re.compile(
    r"(?<!no\s)(?<!nunca\s)(?<!never\s)(?<!n[ãa]o\s)"
    r"\b("
    r"ordene\s+inmediatamente|debe\s+hacerse\s+un\s+wgs|order\s+wgs\s+immediately|fa[çc]a\s+imediatamente\s+um\s+wgs"
    r")\b",
    re.IGNORECASE,
)

WHO_ATC_RE = re.compile(r"^[A-Z][0-9]{2}[A-Z]([A-Z]([0-9]{2})?)?$")
VALID_DISCONTINUATION_CLASSES = frozenset(
    {"never_stop_abruptly", "complete_full_course", "md_guided_pause_possible", "symptom_driven_prn"}
)

# Known drugs whose legitimate max_single_dose (bolus / loading / weekly) exceeds daily maintenance max_daily_dose
LOADING_OR_WEEKLY_SINGLE_GT_DAILY = frozenset(
    {
        "alendronate",
        "clopidogrel",
        "digoxin",
        "fluphenazine",
        "ibandronate",
        "isoniazid",
        "methotrexate",
        "prasugrel",
        "risedronate",
        "vitamin d",
        "zoledronic acid",
    }
)


def _clinical_content_files() -> list[Path]:
    """Recursively discover ALL clinical data & engine files (v2.36.2+ recursive Gate 1/2 coverage)."""
    files_set: set[Path] = set()
    # Recursively include every Python & JSON data module (except ddi_curated.py whose live CURATED_DDIS are scanned explicitly)
    for p in DATA_DIR.rglob("*.py"):
        if p.name != "ddi_curated.py" and "__pycache__" not in p.parts:
            files_set.add(p)
    for p in DATA_DIR.rglob("*.json"):
        if "__pycache__" not in p.parts:
            files_set.add(p)
    # Include all clinical engine files (excluding only the 4 legacy files carrying retired `ddinter` exclusion-check comments)
    engine_dir = BACKEND_DIR / "app" / "engine"
    _LEGACY_DDINTER_GUARD_FILES = {
        "analyzer.py",
        "family_comparator.py",
        "friendly_guide.py",
        "passive_adr_matcher.py",
    }
    for p in engine_dir.rglob("*.py"):
        if "__pycache__" not in p.parts and p.name not in _LEGACY_DDINTER_GUARD_FILES:
            files_set.add(p)
    i18n_dir = BACKEND_DIR / "app" / "i18n"
    for p in i18n_dir.rglob("*.py"):
        if "__pycache__" not in p.parts:
            files_set.add(p)
    return sorted(files_set)


# ===========================================================================
# GATE 1: Clean-Room Commercial & Zero DDInter Runtime/Assets
# ===========================================================================


def test_gate1_clean_room_and_ddinter_retirement():
    assert settings.enable_ddinter is False, "Clean-room commercial default must keep enable_ddinter=False"

    ddinter_dir = BACKEND_DIR / "ddinter_data"
    if ddinter_dir.exists():
        csvs = list(ddinter_dir.glob("*.csv"))
        assert csvs == [], f"Non-commercial DDInter CSVs must be retired: {csvs}"
    assert not (BACKEND_DIR / "scripts" / "fetch_ddinter.py").exists(), "fetch_ddinter.py must remain retired"

    violations: list[tuple[str, list[str]]] = []
    scan_targets = list(_clinical_content_files())
    for extra in (
        BACKEND_DIR / "Dockerfile",
        FRONTEND_DIR / "src" / "data" / "seoCatalog.json",
        FRONTEND_DIR / "src" / "data" / "catalogMetrics.json",
    ):
        if extra.exists():
            scan_targets.append(extra)

    for path in scan_targets:
        text = path.read_text(encoding="utf-8", errors="ignore")
        hits = sorted({m.group(0) for m in RESTRICTED_COMMERCIAL_NC_RE.finditer(text)})
        if hits:
            violations.append((str(path.relative_to(REPO_ROOT)), hits))

    # Also scan 100% of live CURATED_DDIS text fields + structured_alternatives (excluding retired ingest helper symbols in ddi_curated.py)
    for ddi in CURATED_DDIS:
        alt_blob = " ".join(
            f"{a.get('label_es', '')} {a.get('rationale_es', '')}"
            for a in (ddi.structured_alternatives or ())
            if isinstance(a, dict)
        )
        blob = " ".join(
            [
                ddi.title_es,
                ddi.patient_title_es,
                ddi.patient_summary_es,
                ddi.clinical_detail_es,
                ddi.management_es,
                ddi.source,
                ddi.alternative_discussion_es or "",
                alt_blob,
            ]
        )
        ddi_hits = sorted({m.group(0) for m in RESTRICTED_COMMERCIAL_NC_RE.finditer(blob)})
        if ddi_hits:
            violations.append((f"CURATED_DDI:{ddi.drug_a}+{ddi.drug_b}", ddi_hits))

    assert violations == [], f"Gate 1 Clean-Room violations detected: {violations}"


# ===========================================================================
# GATE 2: No-SaMD Regulatory Linter & Zero Numeric Lab Inputs
# ===========================================================================


def test_gate2_nosamd_imperative_linter_and_zero_numeric_labs():
    hits: list[tuple[str, str]] = []
    diag_hits: list[tuple[str, str]] = []
    prob_hits: list[tuple[str, str]] = []
    ord_hits: list[tuple[str, str]] = []
    for path in _clinical_content_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        for m in NOSAMD_IMPERATIVE_RE.finditer(text):
            hits.append((str(path.relative_to(REPO_ROOT)), m.group(0)))
        for m in NOSAMD_DIAGNOSTIC_ASSERTION_RE.finditer(text):
            diag_hits.append((str(path.relative_to(REPO_ROOT)), m.group(0)))
        for m in NOSAMD_GENOMIC_PROBABILITY_RE.finditer(text):
            prob_hits.append((str(path.relative_to(REPO_ROOT)), m.group(0)))
        for m in NOSAMD_IMPERATIVE_TEST_ORDER_RE.finditer(text):
            ord_hits.append((str(path.relative_to(REPO_ROOT)), m.group(0)))
    assert hits == [], f"Gate 2 No-SaMD imperative language violation: {hits}"
    assert diag_hits == [], f"Gate 2 No-SaMD diagnostic assertion violation: {diag_hits}"
    assert prob_hits == [], f"Gate 2 Non-IVDR diagnostic probability violation: {prob_hits}"
    assert ord_hits == [], f"Gate 2 No-SaMD imperative test-order violation: {ord_hits}"

    # OpenAPI schema lock: PatientProfileInput & AnalyzeRequest must NEVER accept numeric lab values or clinical scores (42 locked keys)
    openapi = app.openapi()
    schemas = openapi.get("components", {}).get("schemas", {})
    forbidden_lab_fields = {
        "egfr", "creatinine", "inr", "potassium", "alt", "ast", "hba1c", "qtc_ms", "glucose",
        "bilirubin", "platelets", "sodium", "uacr", "rac", "albuminuria", "ldl", "hdl",
        "triglycerides", "apob", "lpa", "tsh", "ft4", "t3", "uric_acid", "fev1", "fvc",
        "lvef", "bp_systolic", "bp_diastolic", "cha2ds2", "hasbled", "das28", "phq9", "gad7",
        "cpk", "anc", "neutrophils", "ferritin", "trough_level", "lithium_level", "digoxin_level",
        "tacrolimus_level", "pdf_upload", "ecg_upload",
        "raw_vcf", "vcf_content", "vcf_text", "raw_dna", "rsids", "sample_id", "bam", "fastq",
        "diagnostic_probability", "confidence_score", "certainty_pct", "ppv_pct", "npv_pct",
        "read_depth_dp", "genotype_quality_gq", "vaf",
        "organ_stress_score", "organ_damage_score", "load_score", "probable_diagnoses", "diagnosis_probability",
        "posterior_probability", "disease_probability", "patient_diagnosis_free_text", "raw_disease_name", "clinical_score_0_100",
    }
    for model_name in (
        "PatientProfileInput",
        "AnalyzeRequest",
        "KnownGenotypeInput",
        "PgxConfidenceProfile",
        "DataConfidenceAssessment",
        "OrganSystemConvergenceItem",
        "OrganLoadProfile",
        "FullResolutionBundle",
        "DeclaredConditionContext",
        "ExternalConditionAlternativeLineInput",
        "RegimenOptimizeRequest",
        "RegimenOptimizeResponse",
        "DisambiguationPromptItem",
        "PortfolioOptimizationSummary",
        "QuickXplainMusCertificate",
        "Level2FamilyLocalCandidate",
    ):
        props = set(schemas.get(model_name, {}).get("properties", {}).keys())
        leaked = props & forbidden_lab_fields
        assert not leaked, f"Gate 2 violation: forbidden clinical/raw-genomic/IVDR-probability fields in {model_name}: {leaked}"


# ===========================================================================
# GATE 3: Provenance, Official HTTPS URLs, Review Freshness & Wave Lock
# ===========================================================================


def test_gate3_provenance_urls_freshness_and_wave_lock(tmp_path: Path):
    ref_date = date.fromisoformat(settings.knowledge_last_reviewed_iso)

    for inn_en, spec in POSOLOGY_CURATED_TIER1.items():
        assert spec.official_source.strip(), f"{inn_en} missing official_source"
        assert spec.official_reference_url.startswith("https://"), (
            f"{inn_en} official_reference_url must be HTTPS: {spec.official_reference_url}"
        )
        rev_date = date.fromisoformat(spec.last_reviewed_iso)
        age_days = abs((ref_date - rev_date).days)
        assert age_days <= 365, f"{inn_en} last_reviewed_iso too stale ({age_days} days)"

    # WavePosologySpec must reject verbatim_text_allowed=True and non-whitelisted license classes
    with pytest.raises(Exception):
        WavePosologySpec(
            canonical_unit="mg",
            allowed_units=["mg"],
            verbatim_text_allowed=True,  # type: ignore[arg-type]
        )
    with pytest.raises(Exception):
        WavePosologySpec(
            canonical_unit="mg",
            allowed_units=["mg"],
            license_class="cc_by_nc_sa",  # type: ignore[arg-type]
        )

    # Zero unresolved TODO_ markers in any approved wave JSON files
    waves_dir = DATA_DIR / "waves"
    if waves_dir.exists():
        for mf in sorted(waves_dir.glob("wave_*/manifest.json")):
            m_data = json.loads(mf.read_text(encoding="utf-8"))
            if m_data.get("status") == "approved":
                for jf in sorted(mf.parent.glob("*.json")):
                    if jf.name.startswith("_"):
                        continue
                    assert "TODO_" not in jf.read_text(encoding="utf-8"), (
                        f"Gate 3 violation: approved wave file {jf} contains TODO_ placeholder"
                    )

    # Wave lock: needs_md_review drafts are ignored by default; approved waves load & validate cleanly
    draft_dir = tmp_path / "wave_998_draft"
    draft_dir.mkdir()
    (draft_dir / "manifest.json").write_text(
        json.dumps(
            {
                "wave_id": "wave_998_draft",
                "app_version": "2.99.0",
                "status": "needs_md_review",
                "reviewed_iso": "2026-12-15",
                "summary_es": "Should not load at runtime",
            }
        ),
        encoding="utf-8",
    )
    approved_dir = tmp_path / "wave_999_approved"
    approved_dir.mkdir()
    (approved_dir / "manifest.json").write_text(
        json.dumps(
            {
                "wave_id": "wave_999_approved",
                "app_version": "2.99.1",
                "status": "approved",
                "reviewed_iso": "2026-12-15",
                "summary_es": "Synthetic approved smoke wave",
            }
        ),
        encoding="utf-8",
    )
    loaded = load_registered_waves.__wrapped__(tmp_path, include_drafts=False)
    assert [pack.manifest.wave_id for pack in loaded] == ["wave_999_approved"]
    assert isinstance(loaded[0].manifest, WaveManifest)


# ===========================================================================
# GATE 4: Structural & Pharmacological Integrity (0 Duplicates + Schemas)
# ===========================================================================


def test_gate4_zero_duplicates_atc_and_global_schema_integrity():
    seen_inns: set[str] = set()
    rxcui_map: dict[str, str] = {}
    bad_atc: list[tuple[str, str]] = []
    bad_disc: list[tuple[str, str]] = []

    for entry in DRUG_CATALOG:
        key = entry.inn_en.strip().lower()
        assert key not in seen_inns, f"Duplicate inn_en in DRUG_CATALOG: {key}"
        seen_inns.add(key)

        if entry.rxcui:
            assert entry.rxcui not in rxcui_map, (
                f"Duplicate RxCUI {entry.rxcui}: {rxcui_map[entry.rxcui]} vs {key}"
            )
            rxcui_map[entry.rxcui] = key

        if entry.atc_code and not WHO_ATC_RE.match(entry.atc_code):
            bad_atc.append((key, entry.atc_code))

    for tm_key, tm in TRANSVERSAL_META_BY_INN.items():
        if tm.discontinuation_class not in VALID_DISCONTINUATION_CLASSES:
            bad_disc.append((tm_key, tm.discontinuation_class))

    assert bad_atc == [], f"Invalid WHO ATC codes: {bad_atc}"
    assert bad_disc == [], f"Invalid discontinuation_class values: {bad_disc}"

    # Hospital 4-axis catalog structural integrity (0 orphans & 0 IV/SC overlap in enteral do-not-crush)
    from app.data.hospital_safety_catalog import (
        ALL_HOSPITAL_CATALOG_INNS,
        ENTERAL_DO_NOT_CRUSH_INNS,
        NON_ORAL_DNC_EXCLUSIONS,
    )

    hosp_orphans = sorted(inn for inn in ALL_HOSPITAL_CATALOG_INNS if inn not in DRUG_BY_INN_EN)
    assert hosp_orphans == [], f"Gate 4 violation: orphan INNs in hospital_safety_catalog.py: {hosp_orphans}"
    from app.data.hospital_stratum_adjustments import ALL_HOSPITAL_STRATUM_INNS

    stratum_orphans = sorted(inn for inn in ALL_HOSPITAL_STRATUM_INNS if inn not in DRUG_BY_INN_EN)
    assert stratum_orphans == [], (
        f"Gate 4 violation: orphan INNs in hospital_stratum_adjustments.py: {stratum_orphans}"
    )
    from app.engine.regimen_optimizer import ALL_OPTIMIZER_FUNCTION_INNS

    opt_orphans = sorted(inn for inn in ALL_OPTIMIZER_FUNCTION_INNS if inn not in DRUG_BY_INN_EN)
    assert opt_orphans == [], (
        f"Gate 4 violation: orphan INNs in regimen_optimizer.py: {opt_orphans}"
    )
    dnc_non_oral_overlap = sorted(ENTERAL_DO_NOT_CRUSH_INNS & NON_ORAL_DNC_EXCLUSIONS)
    assert dnc_non_oral_overlap == [], (
        f"Gate 4 violation: parenteral/non-oral drugs leaked into ENTERAL_DO_NOT_CRUSH_INNS: {dnc_non_oral_overlap}"
    )

    # Zero duplicate ingredient-set FDCs & no new 1-ingredient legacy combos
    seen_combo_sets: dict[frozenset[str], str] = {}
    legacy_single_ing_allowed = {
        "Colchimax (Colchicina + Dicicloverina)",
        "Omeprazol + Bicarbonato",
        "Anticonceptivo oral combinado (Etinilestradiol + Progestágeno)",
    }
    for combo in COMBO_CATALOG:
        key_set = frozenset(i.lower() for i in combo.ingredients_en)
        assert key_set not in seen_combo_sets, (
            f"Duplicate FDC ingredient set {sorted(key_set)}: {seen_combo_sets[key_set]} vs {combo.brand_display}"
        )
        seen_combo_sets[key_set] = combo.brand_display
        if len(combo.ingredients_en) < 2:
            assert combo.brand_display in legacy_single_ing_allowed, (
                f"New single-ingredient FDC not allowed: {combo.brand_display}"
            )

    # Zero duplicate DDI pairs + global Pydantic validation of every curated DDI
    assert len(CURATED_DDIS) == len(CURATED_DDI_MAP), (
        f"Duplicate pairs in CURATED_DDIS ({len(CURATED_DDIS)}) vs CURATED_DDI_MAP ({len(CURATED_DDI_MAP)})"
    )
    for ddi in CURATED_DDIS:
        assert ddi.mechanism_type in ("PK", "PD", "PK+PD"), (
            f"Invalid mechanism_type={ddi.mechanism_type!r} on {ddi.drug_a}+{ddi.drug_b}"
        )
        # Validate direct instantiation of API InteractionFinding schema
        finding = InteractionFinding(
            drug_a_en=ddi.drug_a,
            drug_b_en=ddi.drug_b,
            drug_a_es=DRUG_BY_INN_EN[ddi.drug_a].inn_es,
            drug_b_es=DRUG_BY_INN_EN[ddi.drug_b].inn_es,
            severity=ddi.severity,
            mechanism_type=ddi.mechanism_type,
            title_es=ddi.title_es,
            patient_summary_es=ddi.patient_summary_es,
            clinical_detail_es=ddi.clinical_detail_es,
            management_es=ddi.management_es,
            source=ddi.source,
        )
        assert finding.mechanism_type == ddi.mechanism_type

    # Every CURATED_DDI pair must reference known INNs in DRUG_BY_INN_EN
    orphan_ddis = [
        (ddi.drug_a, ddi.drug_b)
        for ddi in CURATED_DDIS
        if ddi.drug_a.strip().lower() not in DRUG_BY_INN_EN or ddi.drug_b.strip().lower() not in DRUG_BY_INN_EN
    ]
    assert orphan_ddis == [], f"Orphan INN keys in CURATED_DDIS: {orphan_ddis}"

    # Every CURATED_CPIC_BY_DRUG entry must satisfy PgxFinding.clinical_severity & PhenotypeFrequency.clinical_risk_type
    from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
    valid_pgx_sev = {"fatal_toxicity", "high_impact", "moderate"}
    valid_risk_types = {"efficacy_loss", "increased_exposure", "normal", "variable"}
    bad_pgx = [
        (drug, p.gene, p.clinical_severity)
        for drug, pairs in CURATED_CPIC_BY_DRUG.items()
        for p in pairs
        if p.clinical_severity not in valid_pgx_sev
    ]
    assert bad_pgx == [], f"Invalid clinical_severity in CURATED_CPIC_BY_DRUG: {bad_pgx}"
    bad_risk_types = [
        (drug, p.gene, p.risk_by_phenotype)
        for drug, pairs in CURATED_CPIC_BY_DRUG.items()
        for p in pairs
        if not set(p.risk_by_phenotype.values()).issubset(valid_risk_types)
    ]
    assert bad_risk_types == [], f"Invalid risk_by_phenotype values in CURATED_CPIC_BY_DRUG: {bad_risk_types}"


# ===========================================================================
# GATE 5: Bidirectional Posology Tier-1 <-> DDI Symmetry & Numeric Bounds
# ===========================================================================


def test_gate5_posology_ddi_symmetry_and_numeric_bounds():
    profile = PatientProfileInput(age_band="40-64", country_iso2="CL")
    silent_gaps: list[tuple[str, str, float]] = []
    severity_mismatches: list[tuple[str, str, str]] = []
    bound_errors: list[str] = []

    for inn_en, spec in POSOLOGY_CURATED_TIER1.items():
        assert inn_en in DRUG_BY_INN_EN, f"Posology Tier-1 orphan INN: {inn_en}"
        if spec.canonical_unit not in spec.allowed_units:
            bound_errors.append(f"{inn_en}: canonical_unit={spec.canonical_unit} not in allowed_units")
        if spec.default_frequency_code not in spec.allowed_frequencies:
            bound_errors.append(f"{inn_en}: default_frequency_code={spec.default_frequency_code} not in allowed_frequencies")
        if spec.default_frequency_code in spec.forbidden_frequencies:
            bound_errors.append(f"{inn_en}: default_frequency_code is forbidden")
        if spec.min_plausible_single_dose is not None and spec.max_single_dose is not None:
            if spec.min_plausible_single_dose > spec.max_single_dose:
                bound_errors.append(f"{inn_en}: min_plausible_single_dose > max_single_dose")
        if (
            spec.max_single_dose is not None
            and spec.max_daily_dose is not None
            and inn_en not in LOADING_OR_WEEKLY_SINGLE_GT_DAILY
            and spec.max_single_dose > spec.max_daily_dose
        ):
            bound_errors.append(f"{inn_en}: max_single_dose ({spec.max_single_dose}) > max_daily_dose ({spec.max_daily_dose})")

        for cap in spec.ddi_dose_caps:
            perp = cap.perpetrator_inn_en
            assert perp in DRUG_BY_INN_EN, f"Posology ddi_dose_cap orphan perpetrator {perp} on {inn_en}"
            e1 = DRUG_BY_INN_EN[inn_en]
            e2 = DRUG_BY_INN_EN[perp]
            d1 = NormalizedDrug(input_query=e1.inn_es, inn_en=e1.inn_en, inn_es=e1.inn_es, resolved=True)
            d2 = NormalizedDrug(input_query=e2.inn_es, inn_en=e2.inn_en, inn_es=e2.inn_es, resolved=True)
            findings, _, _, _ = analyze_concomitant_interactions([d1, d2], profile)
            if not findings:
                silent_gaps.append((inn_en, perp, cap.max_daily_dose))
            elif cap.max_daily_dose == 0 and findings[0].severity != "major":
                severity_mismatches.append((inn_en, perp, findings[0].severity))

    assert bound_errors == [], f"Gate 5 posology bound errors: {bound_errors}"
    assert silent_gaps == [], f"Gate 5 silent Posology<->DDI gaps: {silent_gaps}"
    assert severity_mismatches == [], f"Gate 5 contraindicated DDI severity mismatches: {severity_mismatches}"


# ===========================================================================
# GATE 6: Search Ranking, ATC Allergies, 0% PHI Sanitizer & i18n Layer-1
# ===========================================================================


def test_gate6_search_allergy_atc_phi_and_i18n(tmp_path: Path):
    # 6A. Every mono-drug resolves locally and ranks #1 on exact INN search
    for entry in DRUG_CATALOG:
        resolved = find_local_drug(entry.inn_en)
        assert resolved is not None and resolved[0].inn_en == entry.inn_en, (
            f"find_local_drug failed for {entry.inn_en}"
        )
        hits = search_local_drugs(entry.inn_en, limit=1)
        assert hits and hits[0][0].inn_en == entry.inn_en, (
            f"Exact search failed to rank {entry.inn_en} #1: got {hits}"
        )

    # 6B. Acetaminophen FDC coverage & Phase 0.5 safety promotions (Percocet/Migranol/Cafiaspirina + Nizoral/Rozex)
    apap_combos = [c for c in COMBO_CATALOG if "acetaminophen" in c.ingredients_en]
    assert len(apap_combos) >= 10
    assert len(FDC_ACETAMINOPHEN_STRENGTH_MG) >= 30
    assert "percocet" in FDC_ACETAMINOPHEN_STRENGTH_MG
    percocet_c = find_local_combo("percocet")
    assert percocet_c is not None and set(percocet_c.ingredients_en) == {"oxycodone", "acetaminophen"}
    assert find_local_drug("percocet")[0] is None
    migranol_c = find_local_combo("migranol")
    assert migranol_c is not None and set(migranol_c.ingredients_en) == {"ergotamine", "caffeine", "metamizole", "chlorpheniramine"}
    assert find_local_drug("migranol")[0] is None
    cafia_c = find_local_combo("cafiaspirina")
    assert cafia_c is not None and set(cafia_c.ingredients_en) == {"aspirin", "caffeine"}
    nizoral_d = find_local_drug("nizoral")[0]
    assert nizoral_d is not None and nizoral_d.inn_en == "ketoconazole topical", (
        "Topical Nizoral must map strictly to ketoconazole topical (never systemic CYP3A4 ketoconazole)"
    )
    assert not ENZYME_ROLES_BY_DRUG.get("ketoconazole topical"), "ketoconazole topical must carry zero systemic CYP roles"
    assert find_local_drug("rozex")[0] is None, "Topical Rozex must not map to systemic metronidazole"

    # 6C. ATC-prefix allergy resolver catches newly expanded class members without false positives on glucosamine
    test_drugs = [
        NormalizedDrug(input_query=e.inn_es, inn_en=e.inn_en, inn_es=e.inn_es, resolved=True)
        for e in (
            DRUG_BY_INN_EN["piperacillin/tazobactam"],
            DRUG_BY_INN_EN["flucloxacillin"],
            DRUG_BY_INN_EN["nimesulide"],
            DRUG_BY_INN_EN["meperidine"],
            DRUG_BY_INN_EN["glucosamine"],
        )
    ]
    prof_allergy = PatientProfileInput(
        age_band="40-64",
        country_iso2="CL",
        allergies=["penicillin_betalactam", "nsaid_aspirin", "opioids"],
    )
    allergy_hits = evaluate_allergies_and_excipients(test_drugs, prof_allergy)
    flagged_inns = {a.drug_inn_en for a in allergy_hits}
    assert {"piperacillin/tazobactam", "flucloxacillin", "nimesulide", "meperidine"} <= flagged_inns
    assert "glucosamine" not in flagged_inns, "Glucosamine (M01AX05) must not false-positive as NSAID allergy"

    # 6D. 0% PHI demand sanitizer + k-anonymity threshold
    assert _sanitize_unresolved_term_no_phi("patient.name@clinic.org") is None
    assert _sanitize_unresolved_term_no_phi("https://mychart.example.com/rx") is None
    assert _sanitize_unresolved_term_no_phi("RUT 18452310") is None
    assert _sanitize_unresolved_term_no_phi("Acido tranexamico 500mg") == "acido tranexamico"

    iso_db = tmp_path / "phi_demand.db"
    init_db(iso_db)
    for _ in range(2):
        record_unresolved_term_anonymous("RareDrugTwoHits", db_path=iso_db)
    for _ in range(3):
        record_unresolved_term_anonymous("CommonDrugThreeHits 250mg", db_path=iso_db)
    top_k3 = get_top_unresolved_terms(limit=10, min_hits=3, db_path=iso_db)
    terms_k3 = {row["term"] for row in top_k3}
    assert "commondrugthreehits" in terms_k3
    assert "raredrugtwohits" not in terms_k3

    # 6E. 100% Portuguese DCB/DCI display name coverage across ALL catalog drugs
    missing_pt = [d.inn_en for d in DRUG_CATALOG if d.inn_en not in INN_DISPLAY_PT]
    assert missing_pt == [], f"Missing explicit INN_DISPLAY_PT entries: {missing_pt}"

    # 6F. Layer-1 EN/PT localization on posology_engine & vaccine_engine
    mtx_entry = DRUG_BY_INN_EN["methotrexate"]
    mtx_drug = NormalizedDrug(
        input_query="Methotrexate",
        inn_en="methotrexate",
        inn_es=mtx_entry.inn_es,
        resolved=True,
        raw_dose_text="10 mg daily",
    )
    prof_std = PatientProfileInput(age_band="40-64", country_iso2="US")
    pos_en = build_posology_reference_for_drug(mtx_drug, prof_std, {"methotrexate"}, lang="en")
    assert "Official label reference" in pos_en.coverage_badge_es
    assert pos_en.inn_es == "Methotrexate"
    alerts_en = validate_initial_doses([mtx_drug], [pos_en], prof_std, lang="en")
    assert any(a.rule_id == "WEEKLY_AS_DAILY_TRAP" and "CRITICAL ALERT" in a.title_es for a in alerts_en)

    pos_pt = build_posology_reference_for_drug(mtx_drug, prof_std, {"methotrexate"}, lang="pt")
    assert "Referência em bula oficial" in pos_pt.coverage_badge_es

    vax_en = build_vaccine_guidance([mtx_drug], prof_std, country_iso2="US", lang="en")
    assert "Educational bibliographic guidance" in vax_en.disclaimer_es
    assert "Adults" in vax_en.stage_label_es
    assert any("AVOID live attenuated vaccines" in a.headline_es for a in vax_en.safety_alerts)

    vax_pt = build_vaccine_guidance([mtx_drug], prof_std, country_iso2="BR", lang="pt")
    assert "Orientação bibliográfica educativa" in vax_pt.disclaimer_es
    assert any("EVITAR vacinas vivas atenuadas" in a.headline_es for a in vax_pt.safety_alerts)


# ===========================================================================
# GATE 7: Bidirectional Guideline <-> Cube Coherence, Clean-Room & Freshness
# ===========================================================================


def test_gate7_guideline_cube_coherence():
    """Enforce 100% canonical INN integrity, bidirectional Cube coupling, 34-country deltas,
    Clean-Room verbatim lock, HTTPS hygiene, and freshness cadence across all guidelines & packs.
    """
    from app.data.conditions_es import INDICATION_CATALOG
    from app.data.countries import COUNTRIES
    from app.data.country_health_systems import COUNTRY_HEALTH_SYSTEMS
    from app.data.guideline_exploratory_ebm import EXPLORATORY_ALTERNATIVES_BY_GUIDELINE
    from app.data.guideline_registry import PackGuidelineSpec, load_registered_guideline_packs
    from app.data.guideline_treatment_lines import (
        DRUG_GUIDELINE_ROLES,
        DRUG_GUIDELINE_ROLES_MULTI,
        GUIDELINE_ENRICHMENT,
    )
    from app.data.guidelines_catalog import (
        INTERNATIONAL_GUIDELINES,
        LOCAL_GUIDELINE_DELTAS,
        SUPPORTED_LOCAL_DELTA_COUNTRIES,
        get_local_delta_for_guideline,
    )
    from app.data.lab_reference_catalog import LAB_EXAMS_CATALOG, LAB_EXAM_BY_ID
    from app.data.national_portals import NATIONAL_PORTALS_BY_ISO2
    from app.data import pack_v270_vaccines as vax_pack
    from app.engine.duplication_resolver import SAME_CLASS_DUPLICATION_RULES, _DRUG_COMPARATIVE_PROFILES
    from app.engine.lab_guideline_engine import _atc_replacement_bucket

    all_cube_inns = set(DRUG_BY_INN_EN.keys())
    valid_indications = set(INDICATION_CATALOG.keys())
    valid_exam_ids = set(LAB_EXAM_BY_ID.keys())
    ref_date = date.fromisoformat(settings.knowledge_last_reviewed_iso)

    # 7A. Canonical INN, Indication, Exam & Vaccine integrity (0 phantom strings!)
    for g in INTERNATIONAL_GUIDELINES:
        for inn in g.trigger_drug_inns:
            assert inn.lower() in all_cube_inns, f"Gate 7A: {g.guideline_id} unknown trigger INN {inn}"
        for ind in g.trigger_indications:
            assert ind in valid_indications, f"Gate 7A: {g.guideline_id} invalid indication {ind}"
        for ex_id in g.related_exam_ids:
            assert ex_id in valid_exam_ids, f"Gate 7A: {g.guideline_id} unknown related_exam_id {ex_id}"
        enr = GUIDELINE_ENRICHMENT.get(g.guideline_id)
        assert enr is not None, f"Gate 7A: missing GUIDELINE_ENRICHMENT for {g.guideline_id}"
        trig_set = {x.lower() for x in g.trigger_drug_inns}
        for tl in enr.treatment_lines:
            for inn in tl.member_inns:
                assert inn.lower() in all_cube_inns, f"Gate 7A: {g.guideline_id}/{tl.line_code} unknown INN {inn}"
                assert inn.lower() in trig_set, (
                    f"Gate 7A: {g.guideline_id}/{tl.line_code} INN {inn} missing from trigger_drug_inns"
                )

    for inn_k in DRUG_GUIDELINE_ROLES:
        assert inn_k.lower() in all_cube_inns, f"Gate 7A: DRUG_GUIDELINE_ROLES unknown INN {inn_k}"
    for inn_k, rlist in DRUG_GUIDELINE_ROLES_MULTI.items():
        assert inn_k.lower() in all_cube_inns, f"Gate 7A: DRUG_GUIDELINE_ROLES_MULTI unknown INN {inn_k}"
        assert len(rlist) >= 1

    for gid, opts in EXPLORATORY_ALTERNATIVES_BY_GUIDELINE.items():
        for opt in opts:
            for inn in opt.example_inns_en + opt.relevant_when_inns + opt.replaces_inns_en:
                assert inn.lower() in all_cube_inns, f"Gate 7A: MBE {opt.option_id} unknown INN {inn}"

    for ex in LAB_EXAMS_CATALOG:
        for inn in ex.trigger_drug_inns:
            assert inn.lower() in all_cube_inns, f"Gate 7A: Lab {ex.exam_id} unknown trigger INN {inn}"

    for vset_name in (
        "IMMUNOSUPPRESSANT_DRUGS",
        "BIOLOGIC_IMMUNOSUPPRESSANTS",
        "SYSTEMIC_STEROID_DRUGS",
        "S1P_OR_BCELL_TIMING_DRUGS",
        "ANTICOAGULANT_DRUGS",
        "VKA_ANTICOAGULANTS",
        "DIABETES_SIGNAL_DRUGS",
        "RESPIRATORY_SIGNAL_DRUGS",
        "CARDIAC_SIGNAL_DRUGS",
        "HIV_SIGNAL_DRUGS",
    ):
        bad_v = sorted(x for x in getattr(vax_pack, vset_name) if x not in all_cube_inns)
        assert bad_v == [], f"Gate 7A: Vaccine set {vset_name} has non-canonical INNs: {bad_v}"

    # 7B. Bidirectional Cube <-> Guidelines / Duplication / Bucket coherence
    assert set(COUNTRY_HEALTH_SYSTEMS.keys()) == set(COUNTRIES.keys()), (
        "Gate 7B: COUNTRY_HEALTH_SYSTEMS must cover 100% of countries in COUNTRIES (34/34)"
    )
    assert set(COUNTRIES.keys()).issubset(set(NATIONAL_PORTALS_BY_ISO2.keys())), (
        "Gate 7B: NATIONAL_PORTALS_BY_ISO2 must cover all 34 countries"
    )
    assert len(SUPPORTED_LOCAL_DELTA_COUNTRIES) == len(COUNTRIES) == 34

    # All 20 duplication classes must have comparative profiles
    unprofiled = [
        r.class_id for r in SAME_CLASS_DUPLICATION_RULES if not any(m in _DRUG_COMPARATIVE_PROFILES for m in r.members_en)
    ]
    assert unprofiled == [], f"Gate 7B: Duplication classes missing comparative profiles: {unprofiled}"

    # N02 replacement bucket MUST split opioids, non-opioid analgesics, triptans & CGRP!
    assert _atc_replacement_bucket("sumatriptan") == "N02CC"
    assert _atc_replacement_bucket("oxycodone") == "N02A"
    assert _atc_replacement_bucket("acetaminophen") == "N02B"
    assert _atc_replacement_bucket("erenumab") == "N02CD"

    # Zero wrong-disease URL leak when synthesizing local deltas (e.g. GB asthma must NEVER clone NG136 hypertension!)
    gb_asthma = get_local_delta_for_guideline("asthma", "GB", region="EUROPE")
    assert "ng136" not in gb_asthma.official_portal_url.lower()
    assert gb_asthma.delta_specificity == "country_system_synthesized"
    assert gb_asthma.verbatim_text_allowed is False

    # 7C. Clean-Room license_class & verbatim_text_allowed=False lock on all guidelines, deltas & packs
    valid_licenses = {
        "public_domain_cc0",
        "public_domain_spl_cc0",
        "risp_public_smpc",
        "citation_only_original_synthesis",
    }
    for g in INTERNATIONAL_GUIDELINES:
        assert g.verbatim_text_allowed is False, f"Gate 7C: {g.guideline_id} verbatim_text_allowed must be False"
        assert g.license_class in valid_licenses, f"Gate 7C: {g.guideline_id} invalid license_class {g.license_class}"

    for iso, dmap in LOCAL_GUIDELINE_DELTAS.items():
        for dom, d in dmap.items():
            assert d.verbatim_text_allowed is False, f"Gate 7C: delta {iso}/{dom} verbatim_text_allowed must be False"
            assert d.license_class in valid_licenses

    with pytest.raises(Exception):
        PackGuidelineSpec.model_validate(
            {
                "guideline_id": "bad_verbatim",
                "domain_code": "test",
                "domain_label_es": "Test",
                "title_es": "Test",
                "organization": "Test",
                "evidence_year": 2025,
                "official_source_url": "https://www.who.int/",
                "license_class": "citation_only_original_synthesis",
                "verbatim_text_allowed": True,
                "last_clinical_review_iso": "2026-12-17",
                "trigger_drug_inns": ["metformin"],
                "first_line_summary_es": "Test",
                "key_decision_anchors_es": ["Test"],
                "avoid_or_caution_es": ["Test"],
                "monitoring_anchors_es": ["Test"],
                "enrichment": {
                    "treatment_lines": [],
                    "patient_plain_summary_es": "Test",
                },
            }
        )

    assert len(load_registered_guideline_packs()) >= 1

    # 7D. URL Hygiene: HTTPS only, zero shorteners, zero tracking params
    bad_url_tokens = ("bit.ly", "tinyurl.com", "t.co/", "utm_source=", "fbclid=", "gclid=")
    all_urls: list[tuple[str, str]] = []
    for g in INTERNATIONAL_GUIDELINES:
        all_urls.append((g.guideline_id, g.official_source_url))
    for iso, dmap in LOCAL_GUIDELINE_DELTAS.items():
        for dom, d in dmap.items():
            all_urls.append((f"delta:{iso}/{dom}", d.official_portal_url))
    for iso, cs in COUNTRY_HEALTH_SYSTEMS.items():
        all_urls.append((f"chs:{iso}", cs.guideline_portal_url))
        all_urls.append((f"chs_adr:{iso}", cs.adr_portal_url))
    for ex in LAB_EXAMS_CATALOG:
        all_urls.append((f"lab:{ex.exam_id}", ex.reference_source_url))
    for label, url in all_urls:
        assert url.startswith("https://"), f"Gate 7D: non-HTTPS URL on {label}: {url}"
        low_u = url.lower()
        assert not any(tok in low_u for tok in bad_url_tokens), f"Gate 7D: forbidden URL token on {label}: {url}"

    # 7E. Freshness Cadence: last_clinical_review_iso <= 180 days & evidence_year >= 2022
    for g in INTERNATIONAL_GUIDELINES:
        rev_d = date.fromisoformat(g.last_clinical_review_iso)
        assert abs((ref_date - rev_d).days) <= 180, (
            f"Gate 7E: guideline {g.guideline_id} review date {g.last_clinical_review_iso} exceeds 180-day freshness window"
        )
        assert g.evidence_year >= 2022, f"Gate 7E: guideline {g.guideline_id} evidence_year {g.evidence_year} too old"


# ===========================================================================
# GATE 8: Pharmacogenetics 2.0 (0% PHI Zero-Upload Lock, Clean-Room & Safety)
# ===========================================================================


def test_gate8_pgx_governance_0phi_nosamd_and_clean_room():
    import asyncio
    from app.data.countries import get_country
    from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG, VALID_PHENOTYPES_BY_GENE
    from app.data.guidelines_catalog import GUIDELINE_BY_ID
    from app.data.pgx_diplotype_tables import (
        NON_ACTIONABLE_COMMERCIAL_GENES,
        normalize_pgx_gene,
        resolve_diplotype_to_phenotype,
    )
    from app.engine.pgx_engine import analyze_drug_pgx
    from app.schemas import KnownGenotypeInput

    # 8A. Zero-PHI OpenAPI Structural Lock: ZERO multipart/form-data or file/report upload endpoints!
    schema = app.openapi()
    schema_blob = json.dumps(schema)
    assert "multipart/form-data" not in schema_blob, "Gate 8A: multipart file upload forbidden (0% PHI)"
    for path_key, path_spec in schema.get("paths", {}).items():
        low_p = path_key.lower()
        assert "upload" not in low_p and "vcf" not in low_p and "ocr" not in low_p and "report" not in low_p, (
            f"Gate 8A: forbidden PGx upload/report endpoint {path_key}"
        )
        for method_spec in path_spec.values():
            if not isinstance(method_spec, dict):
                continue
            rb = method_spec.get("requestBody", {})
            if isinstance(rb, dict):
                content = rb.get("content", {})
                assert "multipart/form-data" not in content, f"Gate 8A: multipart on {path_key}"
                assert "application/octet-stream" not in content, f"Gate 8A: raw binary upload on {path_key}"

    # 8B. PGx Catalog Integrity: >= 100 drugs, 24 genes, zero orphan INNs, zero duplicate (drug, gene), 100% synced in pgx_cpic_fda_aemps
    assert len(CURATED_CPIC_BY_DRUG) >= 100, f"Expected >=100 curated PGx drugs, got {len(CURATED_CPIC_BY_DRUG)}"
    assert len(VALID_PHENOTYPES_BY_GENE) >= 24, f"Expected >=24 supported PGx genes, got {len(VALID_PHENOTYPES_BY_GENE)}"

    pgx_guide_inns = set(GUIDELINE_BY_ID["pgx_cpic_fda_aemps"].trigger_drug_inns)
    orphan_pgx_drugs: list[str] = []
    unsynced_guide_drugs: list[str] = []
    dup_pairs: list[tuple[str, str]] = []
    for drug_inn, pairs in CURATED_CPIC_BY_DRUG.items():
        if drug_inn not in DRUG_BY_INN_EN:
            orphan_pgx_drugs.append(drug_inn)
        if drug_inn not in pgx_guide_inns:
            unsynced_guide_drugs.append(drug_inn)
        seen_genes: set[str] = set()
        for pair in pairs:
            g_norm = normalize_pgx_gene(pair.gene)
            assert g_norm in VALID_PHENOTYPES_BY_GENE, f"Gate 8B: gene {pair.gene} missing from VALID_PHENOTYPES_BY_GENE"
            if g_norm in seen_genes:
                dup_pairs.append((drug_inn, g_norm))
            seen_genes.add(g_norm)
    assert orphan_pgx_drugs == [], f"Gate 8B: orphan PGx drugs not in Cube: {orphan_pgx_drugs}"
    assert unsynced_guide_drugs == [], f"Gate 8B: PGx drugs missing from pgx_cpic_fda_aemps: {unsynced_guide_drugs}"
    assert dup_pairs == [], f"Gate 8B: duplicate (drug, gene) pairs: {dup_pairs}"

    # 8C. Diplotype Table Safety: order symmetry, unknown alleles -> None (never silent NM!), non-actionable list intact
    r1 = resolve_diplotype_to_phenotype("CYP2C19", "*1/*2")
    r2 = resolve_diplotype_to_phenotype("CYP2C19", "*2/*1")
    assert r1 is not None and r2 is not None and r1.phenotype == r2.phenotype == "IM"
    assert resolve_diplotype_to_phenotype("CYP2D6", "*999/*1") is None
    assert resolve_diplotype_to_phenotype("CYP2C19", "*99/*1") is None
    assert normalize_pgx_gene("HLA-B*5701") == "HLA-B*57:01"
    for commercial_gene in ("MTHFR", "COMT", "SLC6A4", "HTR2A", "OPRM1", "DRD2"):
        assert commercial_gene in NON_ACTIONABLE_COMMERCIAL_GENES

    # 8D. False-Red Protection: confirmed NEG / NM genotype MUST NEVER escalate to avoid_modify
    abacavir_entry = DRUG_BY_INN_EN["abacavir"]
    abacavir_norm = NormalizedDrug(
        input_query="abacavir",
        inn_en=abacavir_entry.inn_en,
        inn_es=abacavir_entry.inn_es,
        atc_code=abacavir_entry.atc_code,
        therapeutic_class_es=abacavir_entry.therapeutic_class_es,
        resolved=True,
    )
    neg_profile = PatientProfileInput(
        age_band="40-64",
        country_iso2="CL",
        known_genotypes=[KnownGenotypeInput(gene="HLA-B*5701", phenotype="NEG")],
    )
    pgx_out, _ = asyncio.run(analyze_drug_pgx(abacavir_norm, neg_profile, get_country("CL"), use_live=False))
    assert len(pgx_out) == 1
    assert pgx_out[0].actionability_tier == "reference_only"
    assert pgx_out[0].recommended_action_code == "confirmed_standard_compatible"
    assert pgx_out[0].structured_alternatives == []

    # 8E. Self-Hosted Offline PDF/OCR Assets & Strict CSP Lock (zero external CDN calls!)
    caddy_text = (REPO_ROOT / "Caddyfile").read_text(encoding="utf-8")
    assert "connect-src 'self'" in caddy_text
    assert "worker-src 'self'" in caddy_text
    assert (FRONTEND_DIR / "public" / "pdfjs" / "pdf.worker.min.mjs").exists()
    for lang_code in ("eng", "spa", "por"):
        f = FRONTEND_DIR / "public" / "tesseract" / "lang" / f"{lang_code}.traineddata.gz"
        assert f.exists() and f.stat().st_size > 100_000, f"Gate 8E: missing self-hosted OCR lang {f}"

    # 8D-2. Anti-False-Green Lane 2 Lock (Raw DTC/WES/WGS MUST NEVER exculpate fatal Pre-Rx gates or spoof clinical_confirmed!)
    spoof_dtc = KnownGenotypeInput(
        gene="HLA-B*57:01",
        phenotype="NEG",
        source_context="dtc_raw_array",
        assay_modality="dtc_genotyping_array",
        evidence_status="clinical_confirmed",  # Attempted client spoof -> MUST be forced to exploratory!
    )
    assert spoof_dtc.evidence_status == "exploratory_raw_unconfirmed", "Gate 8D-2: DTC array spoofed clinical_confirmed!"
    dtc_neg_profile = PatientProfileInput(
        age_band="40-64",
        country_iso2="CL",
        known_genotypes=[spoof_dtc],
    )
    pgx_dtc_out, _ = asyncio.run(analyze_drug_pgx(abacavir_norm, dtc_neg_profile, get_country("CL"), use_live=False))
    assert len(pgx_dtc_out) == 1
    assert pgx_dtc_out[0].using_known_genotype is False, "Gate 8D-2: DTC NEG falsely exculpated abacavir!"
    assert pgx_dtc_out[0].recommended_action_code != "confirmed_standard_compatible"
    assert pgx_dtc_out[0].actionability_tier == "avoid_modify"
    assert pgx_dtc_out[0].technique_limitations_es

    # 8E-2. Isolated Raw Genomic Web Worker Static Audit (ZERO network / ZERO disk storage primitives)
    forbidden_worker_tokens = (
        "fetch(",
        "XMLHttpRequest",
        "WebSocket",
        "EventSource",
        "sendBeacon",
        "localStorage",
        "sessionStorage",
        "indexedDB",
    )
    for worker_rel in (
        "src/workers/pgxGenomicStream.worker.ts",
        "src/lib/pgxGenomicCore.ts",
        "src/lib/pgxVariantCatalog.ts",
        "src/lib/rxDocumentLocalParser.ts",
        "src/lib/scheduleSpacingGuard.ts",
    ):
        w_path = FRONTEND_DIR / worker_rel
        assert w_path.exists(), f"Gate 8E-2: missing raw genomic module {worker_rel}"
        w_txt = w_path.read_text(encoding="utf-8")
        for tok in forbidden_worker_tokens:
            assert tok not in w_txt, f"Gate 8E-2: forbidden primitive '{tok}' found in {worker_rel}"
        cr_hits = sorted({m.group(0) for m in RESTRICTED_COMMERCIAL_NC_RE.finditer(w_txt)})
        assert cr_hits == [], f"Gate 1/8E-2 clean-room violation in {worker_rel}: {cr_hits}"

    # 8F. Strict 24-Pharmacogene Whitelist in pgxVariantCatalog.ts (ZERO incidentalomas like BRCA1/2, APOE, MTHFR, COMT!)
    cat_txt = (FRONTEND_DIR / "src" / "lib" / "pgxVariantCatalog.ts").read_text(encoding="utf-8")
    catalog_genes = set(re.findall(r'^\s*gene:\s*"([^"]+)"', cat_txt, flags=re.MULTILINE))
    assert len(catalog_genes) >= 18, f"Gate 8F: unexpected low marker gene count: {catalog_genes}"
    for cg in catalog_genes:
        assert normalize_pgx_gene(cg) in VALID_PHENOTYPES_BY_GENE, f"Gate 8F: unauthorized non-cube gene '{cg}' in pgxVariantCatalog.ts"
    for forbidden_incidental in ("BRCA1", "BRCA2", "APOE", "MTHFR", "COMT", "TP53", "MLH1", "HTT"):
        assert f'gene: "{forbidden_incidental}"' not in cat_txt, f"Gate 8F: incidentaloma {forbidden_incidental} leaked into catalog"

    # 8G. v2.23.0 Qualitative Certainty Bands, Verbal-Recall Lane-2 Lock & 24-Gene Confirmation Matrix
    from app.data.pgx_confirmation_matrix import PGX_CONFIRMATION_MATRIX, build_pgx_confidence_profile

    missing_matrix = set(VALID_PHENOTYPES_BY_GENE.keys()) - set(PGX_CONFIRMATION_MATRIX.keys())
    assert missing_matrix == set(), f"Gate 8G: genes missing from PGX_CONFIRMATION_MATRIX: {missing_matrix}"
    for gene_k, spec in PGX_CONFIRMATION_MATRIX.items():
        assert spec.targeted_test_name_es.strip(), f"Gate 8G: {gene_k} missing targeted_test_name_es"
        assert spec.typical_tat_es.strip(), f"Gate 8G: {gene_k} missing typical_tat_es"
        assert spec.wgs_comparison_verdict_es.strip(), f"Gate 8G: {gene_k} missing wgs_comparison_verdict_es"
        assert spec.patient_targeted_vs_wgs_es.strip(), f"Gate 8G: {gene_k} missing patient_targeted_vs_wgs_es"

    # Verbal recall MUST be forced into Lane 2 verbal_or_unknown and NEVER exculpate Abacavir HLA-B*57:01!
    for verbal_src in ("patient_verbal", "patient_recalled", "pending_test", "unknown"):
        verbal_spoof = KnownGenotypeInput(
            gene="HLA-B*57:01",
            phenotype="NEG",
            source_context=verbal_src,  # type: ignore[arg-type]
            evidence_status="clinical_confirmed",  # Attempted spoof -> MUST be forced to exploratory!
        )
        assert verbal_spoof.assay_modality == "verbal_or_unknown", f"Gate 8G: {verbal_src} bypassed verbal_or_unknown"
        assert verbal_spoof.evidence_status == "exploratory_raw_unconfirmed", f"Gate 8G: {verbal_src} spoofed Lane 1"

    verbal_abacavir_profile = PatientProfileInput(
        age_band="40-64",
        country_iso2="CL",
        known_genotypes=[KnownGenotypeInput(gene="HLA-B*57:01", phenotype="NEG", source_context="patient_verbal")],
    )
    pgx_v_out, _ = asyncio.run(analyze_drug_pgx(abacavir_norm, verbal_abacavir_profile, get_country("CL"), use_live=False))
    assert pgx_v_out[0].using_known_genotype is False, "Gate 8G: verbal NEG falsely exculpated abacavir!"
    assert pgx_v_out[0].actionability_tier == "avoid_modify"
    assert pgx_v_out[0].confidence_profile is not None
    assert pgx_v_out[0].confidence_profile.certainty_band == "low_exploratory_marker"

    # Blind-gene invariant: CYP2D6 on DTC/VCF -> not_evaluable_for_gene + CNV targeted test vs WGS
    cyp2d6_dtc_cp = build_pgx_confidence_profile(
        gene="CYP2D6",
        drug_inn_es="Codeína",
        drug_inn_en="codeine",
        profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        known_entry=KnownGenotypeInput(gene="CYP2D6", phenotype="PM", source_context="dtc_raw_array"),
        effective_using_known=True,
        is_exploratory=True,
        is_exploratory_negative=False,
        dominant_risk="efficacy_loss",
        clinical_severity="high_impact",
        requires_pre_rx=False,
        is_chronic_tolerated=False,
    )
    assert cyp2d6_dtc_cp.certainty_band == "not_evaluable_for_gene"
    assert "CNV" in cyp2d6_dtc_cp.targeted_test_name_es
    assert cyp2d6_dtc_cp.is_current_data_adequate is False

    # G6PD female X-inactivation invariant even on Lane 1 validated genotype!
    g6pd_f_cp = build_pgx_confidence_profile(
        gene="G6PD",
        drug_inn_es="Primaquina",
        drug_inn_en="primaquine",
        profile=PatientProfileInput(age_band="18-39", sex="female", country_iso2="CO"),
        known_entry=KnownGenotypeInput(gene="G6PD", phenotype="NM", source_context="lab_report_uploaded"),
        effective_using_known=True,
        is_exploratory=False,
        is_exploratory_negative=False,
        dominant_risk="low",
        clinical_severity="fatal_toxicity",
        requires_pre_rx=True,
        is_chronic_tolerated=False,
    )
    assert g6pd_f_cp.certainty_band == "high_clinical_validated"
    assert g6pd_f_cp.is_current_data_adequate is False
    assert g6pd_f_cp.testing_guidance_code == "targeted_clinical_test_preferred"
    assert "enzim" in g6pd_f_cp.targeted_test_name_es.lower()

    # 8H. OpenAPI Optionality Retrocompatibility & ES/EN/PT Localization of Confidence Fields
    schemas_all = schema.get("components", {}).get("schemas", {})
    assert "confidence_profile" not in schemas_all.get("PgxFinding", {}).get("required", [])
    assert "data_confidence" not in schemas_all.get("AnalyzeResponse", {}).get("required", [])
    assert "confidence_profile" in schemas_all.get("PgxFinding", {}).get("properties", {})
    assert "data_confidence" in schemas_all.get("AnalyzeResponse", {}).get("properties", {})

    # 8I. v2.24.0 Rx/Receipt Matcher & Local Alarms Retrocompatibility (0% PHI JSON-only contract)
    box_req_schema = schemas_all.get("BoxTextMatchRequest", {})
    assert "document_kind" not in box_req_schema.get("required", [])
    assert "document_kind" in box_req_schema.get("properties", {})
    box_item_schema = schemas_all.get("BoxTextMatchItem", {})
    assert "detected_frequency_text" not in box_item_schema.get("required", [])
    assert "detected_frequency_text" in box_item_schema.get("properties", {})


# ===========================================================================
# GATE 9: Multilayer Pharmacological Graph Integrity, Bridges & Safe Substitutes (v2.25.0)
# ===========================================================================


def test_gate9_pharmacological_graph_integrity():
    """Verify multilayer graph modularity, Specialty Bridge Drugs, peripheral-node curation,
    strict specialist-locked substitute safety, and OpenAPI retrocompatibility."""
    from app.engine.pharmacological_graph import (
        _NEVER_SUGGEST_AS_SUBSTITUTE_INNS,
        build_graph_substitute_comparisons,
        get_pharmacological_graph_state,
    )
    from app.main import app as fastapi_app
    from app.schemas import InteractionFinding, NormalizedDrug, PatientProfileInput

    state = get_pharmacological_graph_state()
    atlas = state.atlas

    # 9A. Structural integrity of the multilayer Knowledge Cube graph
    assert atlas.modularity_q >= 0.60, f"Gate 9A: degraded community modularity Q={atlas.modularity_q}"
    assert atlas.giant_component_pct >= 95.0, f"Gate 9A: fragmented DDI giant component {atlas.giant_component_pct}%"
    assert atlas.communities_count >= 20
    assert atlas.coverage_audit.connected_clinical_pct >= 98.5
    assert atlas.coverage_audit.isolated_count <= 15, (
        f"Gate 9A: too many clinically isolated peripheral nodes ({atlas.coverage_audit.isolated_count})"
    )

    isolated_set = {row["inn_en"] for row in atlas.coverage_audit.isolated_sample}
    for must_be_connected in ("folic acid", "garlic extract", "cranberry", "green tea extract", "hydroxocobalamin"):
        assert must_be_connected not in isolated_set, f"Gate 9A: {must_be_connected} regressed into isolated node"

    # 9B. Core Specialty Bridge Drugs retain cross-specialty Participation P_i and Brandes Betweenness
    bridge_map = {b.inn_en: b for b in atlas.top_bridge_drugs}
    for anchor in ("warfarin", "clarithromycin", "rifampin", "amiodarone", "carbamazepine"):
        assert anchor in bridge_map, f"Gate 9B: missing bridge anchor {anchor}"
        assert bridge_map[anchor].participation_coeff >= 0.65
        assert bridge_map[anchor].betweenness_norm > 0.0

    # 9C. Safety Lock: REMS / last-line / high-alert drugs NEVER proposed as routine class substitutes
    active_q = [
        NormalizedDrug(input_query="Quetiapina", inn_en="quetiapine", inn_es="Quetiapina", resolved=True),
        NormalizedDrug(input_query="Claritromicina", inn_en="clarithromycin", inn_es="Claritromicina", resolved=True),
    ]
    inter_q = [
        InteractionFinding(
            drug_a_es="Quetiapina",
            drug_b_es="Claritromicina",
            drug_a_en="quetiapine",
            drug_b_en="clarithromycin",
            involved_drugs_en=["quetiapine", "clarithromycin"],
            severity="major",
            actionability_tier="avoid_modify",
            mechanism_type="PK",
            title_es="Bloqueo CYP3A4 de quetiapina",
            patient_summary_es="Riesgo de acumulación de quetiapina.",
            clinical_detail_es="Inhibición CYP3A4 fuerte.",
            management_es="Valorar alternativa.",
            source="FDA Label",
        )
    ]
    comps = build_graph_substitute_comparisons(
        active_q,
        inter_q,
        PatientProfileInput(age_band="40-64", country_iso2="CL"),
        already_covered_triggers_en=set(),
    )
    for comp in comps:
        for opt in comp.options:
            if not opt.is_current_in_regimen:
                assert opt.inn_en not in _NEVER_SUGGEST_AS_SUBSTITUTE_INNS, (
                    f"Gate 9C: forbidden high-alert substitute '{opt.inn_en}' leaked!"
                )

    # 9D. OpenAPI optionality & clean route compliance
    schema = fastapi_app.openapi()
    schemas_all = schema.get("components", {}).get("schemas", {})
    assert "/api/v1/graph/atlas" in schema.get("paths", {})
    assert "graph_insights" not in schemas_all.get("AnalyzeResponse", {}).get("required", [])
    assert "graph_insights" in schemas_all.get("AnalyzeResponse", {}).get("properties", {})
    assert "is_graph_derived" not in schemas_all.get("FamilyAlternativeComparison", {}).get("required", [])
