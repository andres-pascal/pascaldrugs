"""Centralized 6-Gate Governance CI Suite for Concomitant Pascal Knowledge Cube (v2.11.1+).

Every current and future catalog wave (`waves/wave_*/manifest.json`) MUST pass all 6 gates:
- Gate 1: Clean-Room Commercial & License Provenance (0 restricted commercial/NC mentions, 0 DDInter runtime/CSVs)
- Gate 2: No-SaMD Regulatory & Zero Numeric Lab Inputs (ES/EN/PT imperative linter + OpenAPI schema lock)
- Gate 3: Official Provenance, HTTPS URLs, Freshness & Wave Review Lock (`review_status == "approved"`)
- Gate 4: Structural & Pharmacological Integrity (0 duplicate RxCUIs/INNs/DDIs, WHO ATC format, global schema checks)
- Gate 5: Bidirectional Posology Tier-1 <-> DDI Symmetry & Numeric Posology Bounds
- Gate 6: Search Ranking (#1 exact), ATC-Prefix Allergy Coverage, 0% PHI Demand Sanitizer & ES/EN/PT i18n Layer-1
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
    r"Beers Criteria|CredibleMeds|DPWG|ClinPGx|PharmGKB"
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
    files: list[Path] = []
    for pattern in (
        "drugs_es.py",
        "vademecum_expansion_*.py",
        "pack_v2*.py",
        "supplements_catalog.py",
        "guidelines_catalog.py",
        "guideline_*.py",
        "lab_reference_catalog.py",
        "cyp_phenoconversion.py",
        "transversal_meta.py",
    ):
        files.extend(sorted(DATA_DIR.glob(pattern)))
    waves_dir = DATA_DIR / "waves"
    if waves_dir.exists():
        files.extend(sorted(waves_dir.rglob("*.json")))
    return files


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

    assert violations == [], f"Gate 1 Clean-Room violations detected: {violations}"


# ===========================================================================
# GATE 2: No-SaMD Regulatory Linter & Zero Numeric Lab Inputs
# ===========================================================================


def test_gate2_nosamd_imperative_linter_and_zero_numeric_labs():
    hits: list[tuple[str, str]] = []
    for path in _clinical_content_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        for m in NOSAMD_IMPERATIVE_RE.finditer(text):
            hits.append((str(path.relative_to(REPO_ROOT)), m.group(0)))
    assert hits == [], f"Gate 2 No-SaMD imperative language violation: {hits}"

    # OpenAPI schema lock: PatientProfileInput & AnalyzeRequest must NEVER accept numeric lab values
    openapi = app.openapi()
    schemas = openapi.get("components", {}).get("schemas", {})
    forbidden_lab_fields = {
        "egfr",
        "creatinine",
        "inr",
        "potassium",
        "alt",
        "ast",
        "hba1c",
        "qtc_ms",
        "glucose",
        "bilirubin",
        "platelets",
        "sodium",
    }
    for model_name in ("PatientProfileInput", "AnalyzeRequest"):
        props = set(schemas.get(model_name, {}).get("properties", {}).keys())
        leaked = props & forbidden_lab_fields
        assert not leaked, f"Gate 2 violation: numeric lab fields in {model_name}: {leaked}"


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
