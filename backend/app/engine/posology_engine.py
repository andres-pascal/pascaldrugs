"""2-Tier Clean-Room Posology Reference & Deterministic Prescribing-Error Guardrail Engine (v2.8.0).

Covers 100% of the 409-INN Cube:
- Tier 1 (`curated_v1`): 103 curated high-risk / high-frequency drugs with SmPC reference bands,
  context-folded renal/hepatic/older-adult/DDI ceilings, liquid mg/mL concentrations, and pediatric caps.
- Tier 2 (`class_reference`): Universal safe coverage for all remaining ~306 INNs derived from ATC codes,
  schedule metadata, and organ/geriatric/pediatric cues — NEVER fabricating unverified numeric ceilings.

Strictly No-SaMD (FDA CDS Rev. Jan 2026 · EU MDR MDCG 2019-11 Rev. 1) & 0% PHI.
"""

from __future__ import annotations

import re

from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.cyp_phenoconversion import (
    GERIATRIC_ALERTS_ES,
    HEPATIC_ALERTS_ES,
    LACTATION_ALERTS_ES,
    PEDIATRIC_ALERTS_ES,
    PREGNANCY_ALERTS_ES,
    RENAL_ALERTS_ES,
)
from app.data.drugs_es import DRUG_BY_INN_EN, DrugEntry
from app.data.hospital_safety_catalog import (
    AKI_DIRECT_NEPHROTOXINS,
    ARC_UNDERDOSING_RISK_INNS,
    CHILD_PUGH_SPECIFIC_CEILINGS_ES,
    CRRT_HIGH_CLEARANCE_INNS,
    ENTERAL_DO_NOT_CRUSH_INNS,
    HD_DIALYZABLE_POST_DOSE_INNS,
)
from app.data.hospital_stratum_adjustments import STRATUM_RULES_BY_INN, StratumPosologyRule
from app.data.pack_v260_youth_and_syrups import PEDIATRIC_LIQUID_TRAP_META
from app.data.pack_v280_posology_reference import (
    AEMPS_CIMA_URL,
    FDC_ACETAMINOPHEN_STRENGTH_MG,
    POSOLOGY_CURATED_TIER1,
)
from app.data.pgx_diplotype_tables import (
    get_pgx_action_guidance,
    normalize_pgx_gene,
    normalize_pgx_phenotype,
)
from app.data.transversal_meta import NARROW_THERAPEUTIC_INDEX_NOTES_ES, TRANSVERSAL_META_BY_INN
from app.engine.schedule_engine import (
    _LACTATION_CONTRA_INNS,
    _PEDIATRIC_U6_OTC_CONTRA_INNS,
    _PREGNANCY_TERATOGEN_INNS,
    _Q6H_INNS,
    _Q8H_INNS,
    _Q12H_INNS,
    _SEVERE_CKD_CONTRA_INNS,
    _WEEKLY_INNS,
)
from app.i18n.core import SupportedLang, normalize_lang
from app.i18n.drug_names import get_drug_display_name
from app.schemas import (
    AllergyAlert,
    DrugPosologyReference,
    LiquidConcentrationItem,
    NormalizedDrug,
    PatientProfileInput,
    PosologyAlert,
    PosologyCapBreakdown,
    TypicalRegimenItem,
)

_CONC_RATIO_RE = re.compile(r"(\d+(?:\.\d+)?)\s*mg\s*/\s*(\d+(?:\.\d+)?)?\s*mL", re.IGNORECASE)
_DOSE_UNIT_PARSE_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(mcg/h|mcg|µg|μg|ug|mg|g|ml|ui|unidades|gotas|puff)",
    re.IGNORECASE,
)


def _tr(lang: SupportedLang, es: str, en: str, pt: str) -> str:
    if lang == "en":
        return en
    if lang == "pt":
        return pt
    return es


def _unit_period_suffix(lang: SupportedLang) -> str:
    return _tr(lang, "/día", "/day", "/dia")


def _parse_tier2_liquid_concentrations(inn_en: str) -> list[LiquidConcentrationItem]:
    trap = PEDIATRIC_LIQUID_TRAP_META.get(inn_en)
    if not trap:
        return []
    out: list[LiquidConcentrationItem] = []
    for idx, label in enumerate(trap.common_concentrations_es):
        m = _CONC_RATIO_RE.search(label)
        if not m:
            continue
        mg = float(m.group(1))
        ml = float(m.group(2)) if m.group(2) else 1.0
        if ml <= 0:
            continue
        out.append(
            LiquidConcentrationItem(
                conc_id=f"{inn_en.replace(' ', '_')}_liq_{idx}",
                label_es=label,
                conc_mg=mg,
                conc_ml=ml,
                mg_per_ml=round(mg / ml, 4),
                is_concentrated_drops="gota" in label.lower(),
                storage_note_es=trap.storage_reconstitution_es,
            )
        )
    return out


def _infer_tier2_units_and_freq(entry: DrugEntry | None, inn_en: str) -> tuple[str, list[str], str, list[str]]:
    atc = (entry.atc_code or "").upper() if entry else ""
    cat = entry.product_category if entry else "medication"

    # Smart units by ATC / formulation
    if atc.startswith("R03") and inn_en not in ("montelukast", "theophylline", "roflumilast"):
        canonical = "puff"
        allowed = ["puff", "mcg"]
    elif atc.startswith("S01"):
        canonical = "gota_oft"
        allowed = ["gota_oft"]
    elif atc.startswith("A10A"):
        canonical = "unidades"
        allowed = ["unidades", "UI"]
    elif atc.startswith(("A11CC", "A11CA", "A11HA03")):
        canonical = "UI"
        allowed = ["UI", "mcg"]
    elif atc.startswith(("B03BA", "B03BB", "A11HA05")) or inn_en in ("biotin", "vitamin b12", "folic acid"):
        canonical = "mcg"
        allowed = ["mcg", "mg"]
    elif atc.startswith("D06") or "tópic" in (entry.therapeutic_class_es.lower() if entry else ""):
        canonical = "aplicación"
        allowed = ["aplicación", "mg"]
    else:
        canonical = "mg"
        allowed = ["mg", "g", "mL"] if cat == "medication" else ["mg", "mcg", "UI", "g", "mL"]

    if inn_en in PEDIATRIC_LIQUID_TRAP_META:
        if "mL" not in allowed:
            allowed.append("mL")
        if "gotas" not in allowed:
            allowed.append("gotas")

    # Smart frequency from schedule_engine + transversal_meta
    tm = TRANSVERSAL_META_BY_INN.get(inn_en)
    if inn_en in _WEEKLY_INNS or (tm and tm.schedule.preferred_slot == "weekly_fixed"):
        default_freq = "weekly"
        allowed_freqs = ["weekly"]
    elif inn_en in _Q6H_INNS:
        default_freq = "q6h"
        allowed_freqs = ["q6h", "q8h", "q12h", "prn"]
    elif inn_en in _Q8H_INNS:
        default_freq = "q8h"
        allowed_freqs = ["q8h", "q12h", "q24h_am", "prn"]
    elif inn_en in _Q12H_INNS:
        default_freq = "q12h"
        allowed_freqs = ["q12h", "q24h_am", "q24h_pm"]
    elif tm and tm.schedule.preferred_slot == "fasting_early":
        default_freq = "q24h_fasting"
        allowed_freqs = ["q24h_fasting", "q24h_am", "q12h"]
    elif tm and tm.schedule.preferred_slot == "bedtime":
        default_freq = "q24h_pm"
        allowed_freqs = ["q24h_pm", "q24h_am", "q12h", "prn"]
    elif tm and tm.schedule.preferred_slot == "prn_as_needed":
        default_freq = "prn"
        allowed_freqs = ["prn", "q24h_am", "q12h", "q8h"]
    else:
        default_freq = "q24h_am"
        allowed_freqs = ["q24h_am", "q24h_pm", "q12h", "q8h", "prn"]

    return canonical, allowed, default_freq, allowed_freqs


def _collect_organ_and_age_cues(
    inn_en: str,
    profile: PatientProfileInput,
    lang: SupportedLang = "es",
) -> list[str]:
    cues: list[str] = []
    if profile.has_known_ckd and inn_en in RENAL_ALERTS_ES:
        raw_renal = RENAL_ALERTS_ES[inn_en]
        if isinstance(raw_renal, dict):
            renal_msg = (
                raw_renal.get(profile.renal_status)
                or raw_renal.get("severe_ckd")
                or raw_renal.get("moderate_ckd")
                or next(iter(raw_renal.values()), "")
            )
        else:
            renal_msg = str(raw_renal)
        if renal_msg:
            cues.append(f"{_tr(lang, 'Renal', 'Renal', 'Renal')}: {renal_msg}")
    if profile.hepatic_status == "impaired" and inn_en in HEPATIC_ALERTS_ES:
        raw_hep = HEPATIC_ALERTS_ES[inn_en]
        hep_msg = (
            raw_hep.get("impaired") or next(iter(raw_hep.values()), "")
            if isinstance(raw_hep, dict)
            else str(raw_hep)
        )
        if hep_msg:
            cues.append(f"{_tr(lang, 'Hepático', 'Hepatic', 'Hepático')}: {hep_msg}")
    if (profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult) and inn_en in GERIATRIC_ALERTS_ES:
        cues.append(f"{_tr(lang, 'Mayor ≥65 años', 'Older adult ≥65 y', 'Idoso ≥65 anos')}: {GERIATRIC_ALERTS_ES[inn_en]}")
    if profile.age_band == "0-17" and inn_en in PEDIATRIC_ALERTS_ES:
        cues.append(f"{_tr(lang, 'Pediatría', 'Pediatrics', 'Pediatria')}: {PEDIATRIC_ALERTS_ES[inn_en]}")
    if profile.renal_context == "aki_unstable" and (inn_en in AKI_DIRECT_NEPHROTOXINS or inn_en in RENAL_ALERTS_ES):
        cues.append(
            _tr(
                lang,
                "LRA / TFG inestable: fórmulas crónicas (CKD-EPI) sobrestiman la función renal; valorar depuración diaria, TDM y nefrotoxicidad.",
                "Unstable AKI: chronic eGFR equations overestimate function; reassess daily clearance, TDM, and nephrotoxicity.",
                "LRA / TFG instável: fórmulas crônicas superestimam a função renal; reavaliar depuração diária e TDM.",
            )
        )
    elif profile.renal_context == "crrt" and inn_en in CRRT_HIGH_CLEARANCE_INNS:
        cues.append(
            _tr(
                lang,
                "TRRC / CRRT (UCI): aclaramiento continuo relevante — evitar infradosificación por topes de ERC anúrica; verificar protocolo CRRT y TDM.",
                "CRRT (ICU): meaningful continuous clearance — avoid underdosing from anuric CKD ceilings; verify CRRT protocol & TDM.",
                "TSRC / CRRT (UTI): depuração contínua relevante — evitar subdose de limites de DRC anúrica; confirmar protocolo CRRT e TDM.",
            )
        )
    elif profile.renal_context == "hemodialysis" and inn_en in HD_DIALYZABLE_POST_DOSE_INNS:
        cues.append(
            _tr(
                lang,
                "Hemodiálisis: fracción dializable — confirmar programación posdiálisis o dosis suplementaria en ficha técnica.",
                "Hemodialysis: dialyzable fraction — verify post-dialysis timing or supplemental dosing in official labeling.",
                "Hemodiálise: fração dialisável — confirmar programação pós-diálise ou dose suplementar em bula.",
            )
        )
    elif profile.renal_context == "arc_hyperfiltration" and inn_en in ARC_UNDERDOSING_RISK_INNS:
        cues.append(
            _tr(
                lang,
                "Hiperfiltración renal (ARC en UCI): riesgo de infradosificación estándar; valorar perfusión extendida o TDM.",
                "Augmented renal clearance (ICU ARC): risk of subtherapeutic exposure; consider extended infusion or TDM.",
                "Hiperfiltração renal (ARC em UTI): risco de subexposição; considerar infusão estendida ou TDM.",
            )
        )
    if profile.hepatic_child_pugh in ("child_b", "child_c") and inn_en in CHILD_PUGH_SPECIFIC_CEILINGS_ES:
        cues.append(f"{_tr(lang, 'Child-Pugh B/C', 'Child-Pugh B/C', 'Child-Pugh B/C')}: {CHILD_PUGH_SPECIFIC_CEILINGS_ES[inn_en]}")
    if "enteral_tube_sng_peg" in profile.nutritional_flags and inn_en in ENTERAL_DO_NOT_CRUSH_INNS:
        cues.append(
            _tr(
                lang,
                "Sonda enteral (SNG/PEG): NO triturar (liberación modificada/cubierta entérica o alto riesgo) — valorar alternativa líquida/IV.",
                "Enteral tube (NG/PEG): DO NOT crush (modified-release/enteric or high-risk) — evaluate liquid/IV alternative.",
                "Sonda enteral (SNG/PEG): NÃO triturar (liberação modificada/entérica) — avaliar alternativa líquida/IV.",
            )
        )
    tm = TRANSVERSAL_META_BY_INN.get(inn_en)
    if tm:
        if tm.schedule.do_not_crush and "enteral_tube_sng_peg" not in profile.nutritional_flags:
            cues.append(
                _tr(
                    lang,
                    "Formulación entera: no triturar ni fraccionar sin confirmar ficha técnica.",
                    "Intact formulation: do not crush or split without verifying official product labeling.",
                    "Formulação íntegra: não triturar nem partir sem confirmar a bula oficial.",
                )
            )
        if tm.schedule.separate_cations_h:
            cues.append(
                _tr(
                    lang,
                    f"Separar ≥{tm.schedule.separate_cations_h} h de calcio, hierro, magnesio o antiácidos.",
                    f"Separate by ≥{tm.schedule.separate_cations_h} h from calcium, iron, magnesium, or antacids.",
                    f"Separar em ≥{tm.schedule.separate_cations_h} h de cálcio, ferro, magnésio ou antiácidos.",
                )
            )
    return cues[:5]


def _detect_fdc_apap_mg(drug: NormalizedDrug) -> float | None:
    if drug.inn_en != "acetaminophen":
        return None
    q = (drug.input_query or "").strip().lower()
    for alias, mg in FDC_ACETAMINOPHEN_STRENGTH_MG.items():
        if alias in q:
            return mg
    return None


def _active_hospital_strata(profile: PatientProfileInput) -> list[str]:
    """Return active categorical hospital strata in priority order (acute/organ-specific first)."""
    strata: list[str] = []
    rc = profile.renal_context
    if rc == "crrt":
        strata.append("crrt")
    elif rc == "hemodialysis":
        strata.append("hemodialysis")
    elif rc == "aki_unstable":
        strata.append("aki_unstable")
    elif rc == "arc_hyperfiltration":
        strata.append("arc_hyperfiltration")

    if profile.renal_status == "severe_ckd" and rc not in ("crrt", "arc_hyperfiltration"):
        strata.append("severe_ckd")
    elif profile.renal_status == "moderate_ckd" and rc not in ("crrt", "hemodialysis", "arc_hyperfiltration"):
        strata.append("moderate_ckd")

    cp = profile.hepatic_child_pugh
    if cp == "child_c":
        strata.append("child_c")
    elif cp == "child_b":
        strata.append("child_b")
    elif cp == "acute_cholestatic":
        strata.append("acute_cholestatic")

    mflags = set(profile.metabolic_flags or [])
    if "metabolic_acidosis" in mflags:
        strata.append("metabolic_acidosis")
    if "hyperkalemia" in mflags:
        strata.append("hyperkalemia")

    nflags = set(profile.nutritional_flags or [])
    if "hypoalbuminemia_malnutrition" in nflags:
        strata.append("hypoalbuminemia_malnutrition")

    return strata


def _matching_stratum_rules(inn_en: str, profile: PatientProfileInput) -> list[StratumPosologyRule]:
    """Return curated 4-axis stratum rules matching the current categorical profile (ordered by priority)."""
    drug_rules = STRATUM_RULES_BY_INN.get(inn_en)
    if not drug_rules:
        return []
    active_strata = _active_hospital_strata(profile)
    if not active_strata:
        return []
    by_stratum = {r.stratum_key: r for r in drug_rules}
    has_hd_specific = "hemodialysis" in active_strata and "hemodialysis" in by_stratum
    matched: list[StratumPosologyRule] = []
    seen_keys: set[str] = set()
    for sk in active_strata:
        if sk == "severe_ckd" and has_hd_specific:
            continue
        rule = by_stratum.get(sk)
        if rule and sk not in seen_keys:
            matched.append(rule)
            seen_keys.add(sk)
    # If hemodialysis is selected without explicit renal_status=severe_ckd, still apply ESRD/severe_ckd fallback when no HD-specific rule exists
    if "hemodialysis" in active_strata and not has_hd_specific and "severe_ckd" not in seen_keys:
        fallback_ckd = by_stratum.get("severe_ckd")
        if fallback_ckd:
            matched.append(fallback_ckd)
    return matched


def _apply_hospital_stratum_folding(
    inn_en: str,
    profile: PatientProfileInput,
    canonical_unit: str,
    caps: list[PosologyCapBreakdown],
    regimens: list[TypicalRegimenItem],
    allowed_units: list[str],
    allowed_frequencies: list[str],
    organ_cues: list[str],
) -> tuple[bool, str | None, str | None]:
    """Fold 4-axis hospital stratum rules (caps, contraindications, and stratum-labeled regimens) into posology reference."""
    rules = _matching_stratum_rules(inn_en, profile)
    if not rules:
        return False, None, None

    stratum_contra = False
    stratum_contra_reason: str | None = None
    stratum_source: str | None = None
    prepended_regimens: list[TypicalRegimenItem] = []
    existing_reg_ids = {r.regimen_id for r in regimens}

    for rule in rules:
        stratum_source = stratum_source or rule.official_source
        if rule.contra_or_cap_reason_es and rule.contra_or_cap_reason_es not in organ_cues:
            organ_cues.insert(0, rule.contra_or_cap_reason_es)

        if rule.is_contraindicated:
            stratum_contra = True
            stratum_contra_reason = stratum_contra_reason or rule.contra_or_cap_reason_es
        elif rule.max_daily_dose is not None and rule.canonical_unit == canonical_unit:
            already_has_same = any(
                c.source_kind == rule.source_kind and abs(c.max_daily_dose - rule.max_daily_dose) < 1e-6 and c.unit == rule.canonical_unit
                for c in caps
            )
            if not already_has_same:
                caps.append(
                    PosologyCapBreakdown(
                        source_kind=rule.source_kind,  # type: ignore[arg-type]
                        max_daily_dose=rule.max_daily_dose,
                        unit=rule.canonical_unit,
                        reason_es=rule.contra_or_cap_reason_es,
                        source=rule.official_source,
                    )
                )

        for reg in rule.regimens:
            if reg.regimen_id in existing_reg_ids:
                continue
            existing_reg_ids.add(reg.regimen_id)
            if reg.unit not in allowed_units:
                allowed_units.append(reg.unit)
            if reg.frequency_code not in allowed_frequencies:
                allowed_frequencies.append(reg.frequency_code)
            prepended_regimens.append(
                TypicalRegimenItem(
                    regimen_id=reg.regimen_id,
                    label_es=reg.label_es,
                    indication_es=reg.indication_es,
                    dose_value=reg.dose_value,
                    unit=reg.unit,
                    frequency_code=reg.frequency_code,
                    duration_days_hint=reg.duration_days_hint,
                    population=reg.population,  # type: ignore[arg-type]
                    note_es=reg.note_es,
                )
            )

    if prepended_regimens:
        regimens[:0] = prepended_regimens

    return stratum_contra, stratum_contra_reason, stratum_source


def _apply_pgx_posology_folding(
    inn_en: str,
    profile: PatientProfileInput,
    norm_lang: SupportedLang,
    canonical_unit: str,
    base_max_daily_dose: float | None,
    caps: list[PosologyCapBreakdown],
    organ_cues: list[str],
) -> tuple[bool, str | None]:
    """Fold confirmed actionable pharmacogenomic findings into posology caps and contraindications (No-SaMD)."""
    if not profile.known_genotypes:
        return False, None
    known_map: dict[str, tuple[str, bool]] = {}
    for g in profile.known_genotypes:
        norm_g = normalize_pgx_gene(g.gene)
        norm_p = normalize_pgx_phenotype(norm_g, g.phenotype)
        if norm_p:
            known_map[norm_g] = (norm_p, g.evidence_status == "exploratory_raw_unconfirmed")

    pgx_contra = False
    pgx_contra_reason: str | None = None
    for cpic_spec in CURATED_CPIC_BY_DRUG.get(inn_en, ()):
        gene_key = normalize_pgx_gene(cpic_spec.gene)
        entry = known_map.get(gene_key)
        if not entry:
            continue
        known_pheno, is_exploratory = entry
        if known_pheno not in cpic_spec.actionable_phenotypes:
            continue
        if is_exploratory:
            # Lane 2 (exploratory_raw_unconfirmed): NEVER set contraindication or blocking dose cap!
            # Only surface an explicit non-blocking cue prompting confirmatory clinical PGx testing.
            organ_cues.insert(
                0,
                _tr(
                    norm_lang,
                    f"PGx exploratorio (SIN CONFIRMAR) {gene_key} ({known_pheno}): posible señal en archivo crudo — confirmar mediante ensayo PGx clínico antes de modificar dosis habitual.",
                    f"Exploratory PGx (UNCONFIRMED) {gene_key} ({known_pheno}): raw genomic signal — confirm with a clinical PGx assay before changing standard dosing.",
                    f"PGx exploratório (NÃO CONFIRMADO) {gene_key} ({known_pheno}): sinal em dados brutos — confirmar com exame PGx clínico antes de alterar a dose padrão.",
                ),
            )
            continue
        guidance = get_pgx_action_guidance(inn_en, gene_key, known_pheno)
        source_label = f"CPIC ({gene_key} · {cpic_spec.cpic_level}) / FDA PGx"
        cue_detail = (
            guidance.dose_guidance_es
            if (guidance and norm_lang == "es")
            else _tr(
                norm_lang,
                f"Genotipo confirmado {gene_key} ({known_pheno}): valorar ajuste o alternativa según guía {cpic_spec.cpic_level}.",
                f"Confirmed genotype {gene_key} ({known_pheno}): review dose adjustment or alternative per {cpic_spec.cpic_level} reference.",
                f"Genótipo confirmado {gene_key} ({known_pheno}): avaliar ajuste de dose ou alternativa conforme referência {cpic_spec.cpic_level}.",
            )
        )
        organ_cues.insert(0, f"PGx {gene_key} ({known_pheno}): {cue_detail}")

        is_avoid = bool(
            (guidance and guidance.posology_cap_multiplier == 0.0)
            or (
                cpic_spec.clinical_severity == "fatal_toxicity"
                and (not guidance or guidance.recommended_action_code in ("avoid_drug", "use_alternative"))
            )
        )
        if is_avoid:
            pgx_contra = True
            pgx_contra_reason = pgx_contra_reason or _tr(
                norm_lang,
                f"Alerta farmacogenética {gene_key} ({known_pheno}): {guidance.dose_guidance_es if guidance else cpic_spec.clinical_summary_es}",
                f"Pharmacogenomic alert {gene_key} ({known_pheno}): avoid or choose a non-{gene_key} alternative per {cpic_spec.cpic_level} reference.",
                f"Alerta farmacogenético {gene_key} ({known_pheno}): evitar ou selecionar alternativa fora da via {gene_key} conforme referência {cpic_spec.cpic_level}.",
            )
        elif (
            guidance
            and guidance.posology_cap_multiplier is not None
            and 0.0 < guidance.posology_cap_multiplier < 1.0
            and base_max_daily_dose is not None
            and base_max_daily_dose > 0
        ):
            pgx_cap = round(base_max_daily_dose * guidance.posology_cap_multiplier, 2)
            pct = int(round(guidance.posology_cap_multiplier * 100))
            caps.append(
                PosologyCapBreakdown(
                    source_kind="pgx",
                    max_daily_dose=pgx_cap,
                    unit=canonical_unit,
                    reason_es=_tr(
                        norm_lang,
                        f"Tope reducido por PGx {gene_key} ({known_pheno} · ~{pct}% dosis estándar: ≤{pgx_cap:g} {canonical_unit}/día)",
                        f"PGx-adjusted ceiling for {gene_key} ({known_pheno} · ~{pct}% standard ceiling: ≤{pgx_cap:g} {canonical_unit}/day)",
                        f"Limite reduzido por PGx {gene_key} ({known_pheno} · ~{pct}% da dose padrão: ≤{pgx_cap:g} {canonical_unit}/dia)",
                    ),
                    source=source_label,
                )
            )
    return pgx_contra, pgx_contra_reason


def build_posology_reference_for_drug(
    drug: NormalizedDrug,
    profile: PatientProfileInput,
    active_inns: set[str],
    lang: str = "es",
) -> DrugPosologyReference:
    """Build context-folded posology reference for one drug (Tier 1 curated or Tier 2 safe fallback)."""
    norm_lang = normalize_lang(lang)
    inn_en = drug.inn_en.strip().lower()
    display_name = get_drug_display_name(inn_en, drug.inn_es, norm_lang)
    entry = DRUG_BY_INN_EN.get(inn_en)
    spec = POSOLOGY_CURATED_TIER1.get(inn_en)
    is_older = profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult
    is_ped = profile.age_band == "0-17"
    is_nti = inn_en in NARROW_THERAPEUTIC_INDEX_NOTES_ES
    organ_cues = _collect_organ_and_age_cues(inn_en, profile, lang=norm_lang)
    fdc_apap_mg = _detect_fdc_apap_mg(drug)

    if spec is not None:
        caps: list[PosologyCapBreakdown] = []
        if spec.max_daily_dose is not None:
            caps.append(
                PosologyCapBreakdown(
                    source_kind="adult_label",
                    max_daily_dose=spec.max_daily_dose,
                    unit=spec.canonical_unit,
                    reason_es=_tr(
                        norm_lang,
                        f"Tope diario adulto en ficha técnica ({spec.max_daily_dose:g} {spec.canonical_unit}/día)",
                        f"Official adult label daily ceiling ({spec.max_daily_dose:g} {spec.canonical_unit}/day)",
                        f"Limite diário adulto em bula oficial ({spec.max_daily_dose:g} {spec.canonical_unit}/dia)",
                    ),
                    source=spec.official_source,
                )
            )

        is_contra = False
        contra_reason: str | None = None

        # Renal folding (skip anuric CKD fixed daily ceilings for CRRT high-clearance agents to prevent underdosing!)
        skip_anuric_ckd_cap_in_crrt = profile.renal_context == "crrt" and inn_en in CRRT_HIGH_CLEARANCE_INNS
        if profile.renal_status == "severe_ckd" and not skip_anuric_ckd_cap_in_crrt:
            if spec.renal_contra_severe_ckd:
                is_contra = True
                contra_reason = _tr(
                    norm_lang,
                    "Evitar / contraindicado en enfermedad renal crónica severa (TFGe <30 mL/min) según ficha técnica.",
                    "Avoid / contraindicated in severe chronic kidney disease (eGFR <30 mL/min) per official labeling.",
                    "Evitar / contraindicado na doença renal crônica grave (TFGe <30 mL/min) conforme bula oficial.",
                )
            elif spec.renal_max_daily_severe_ckd is not None:
                caps.append(
                    PosologyCapBreakdown(
                        source_kind="renal",
                        max_daily_dose=spec.renal_max_daily_severe_ckd,
                        unit=spec.canonical_unit,
                        reason_es=_tr(
                            norm_lang,
                            f"Tope ajustado en ERC severa (≤{spec.renal_max_daily_severe_ckd:g} {spec.canonical_unit}/día)",
                            f"Adjusted ceiling in severe CKD (≤{spec.renal_max_daily_severe_ckd:g} {spec.canonical_unit}/day)",
                            f"Limite ajustado na DRC grave (≤{spec.renal_max_daily_severe_ckd:g} {spec.canonical_unit}/dia)",
                        ),
                        source=spec.official_source,
                    )
                )
        elif profile.renal_status == "moderate_ckd" and spec.renal_max_daily_moderate_ckd is not None:
            caps.append(
                PosologyCapBreakdown(
                    source_kind="renal",
                    max_daily_dose=spec.renal_max_daily_moderate_ckd,
                    unit=spec.canonical_unit,
                    reason_es=_tr(
                        norm_lang,
                        f"Tope ajustado en ERC moderada (≤{spec.renal_max_daily_moderate_ckd:g} {spec.canonical_unit}/día)",
                        f"Adjusted ceiling in moderate CKD (≤{spec.renal_max_daily_moderate_ckd:g} {spec.canonical_unit}/day)",
                        f"Limite ajustado na DRC moderada (≤{spec.renal_max_daily_moderate_ckd:g} {spec.canonical_unit}/dia)",
                    ),
                    source=spec.official_source,
                )
            )

        # Hepatic folding
        if profile.hepatic_status == "impaired":
            if spec.hepatic_contra_impaired:
                is_contra = True
                contra_reason = contra_reason or _tr(
                    norm_lang,
                    "Evitar / contraindicado en insuficiencia hepática significativa según ficha técnica.",
                    "Avoid / contraindicated in significant hepatic impairment per official labeling.",
                    "Evitar / contraindicado na insuficiência hepática significativa conforme bula oficial.",
                )
            elif spec.hepatic_max_daily_dose is not None:
                caps.append(
                    PosologyCapBreakdown(
                        source_kind="hepatic",
                        max_daily_dose=spec.hepatic_max_daily_dose,
                        unit=spec.canonical_unit,
                        reason_es=_tr(
                            norm_lang,
                            f"Tope reducido en hepatopatía (≤{spec.hepatic_max_daily_dose:g} {spec.canonical_unit}/día)",
                            f"Reduced ceiling in hepatic impairment (≤{spec.hepatic_max_daily_dose:g} {spec.canonical_unit}/day)",
                            f"Limite reduzido na hepatopatia (≤{spec.hepatic_max_daily_dose:g} {spec.canonical_unit}/dia)",
                        ),
                        source=spec.official_source,
                    )
                )

        # Older adult folding
        if is_older and spec.older_adult_max_daily_dose is not None:
            caps.append(
                PosologyCapBreakdown(
                    source_kind="older_adult",
                    max_daily_dose=spec.older_adult_max_daily_dose,
                    unit=spec.canonical_unit,
                    reason_es=_tr(
                        norm_lang,
                        f"Tope prudente en ≥65 años / fragilidad (≤{spec.older_adult_max_daily_dose:g} {spec.canonical_unit}/día)",
                        f"Conservative ceiling in older adults ≥65 y / frailty (≤{spec.older_adult_max_daily_dose:g} {spec.canonical_unit}/day)",
                        f"Limite prudente em idosos ≥65 anos / fragilidade (≤{spec.older_adult_max_daily_dose:g} {spec.canonical_unit}/dia)",
                    ),
                    source=spec.official_source,
                )
            )

        # Alcohol exposure cap for acetaminophen
        if inn_en == "acetaminophen" and "alcohol" in profile.exposures:
            caps.append(
                PosologyCapBreakdown(
                    source_kind="exposure",
                    max_daily_dose=2000.0,
                    unit="mg",
                    reason_es=_tr(
                        norm_lang,
                        "Uso concomitante de alcohol: tope prudente de paracetamol ≤2000 mg/día.",
                        "Concomitant alcohol use: conservative acetaminophen ceiling ≤2000 mg/day.",
                        "Uso concomitante de álcool: limite prudente de paracetamol ≤2000 mg/dia.",
                    ),
                    source="FDA SPL §5 · AEMPS CIMA",
                )
            )

        # Active DDI-dependent caps
        for ddi_cap in spec.ddi_dose_caps:
            if ddi_cap.perpetrator_inn_en in active_inns:
                if ddi_cap.max_daily_dose <= 0:
                    is_contra = True
                    contra_reason = ddi_cap.rationale_es
                else:
                    caps.append(
                        PosologyCapBreakdown(
                            source_kind="ddi",
                            max_daily_dose=ddi_cap.max_daily_dose,
                            unit=ddi_cap.unit,
                            reason_es=ddi_cap.rationale_es,
                            source=ddi_cap.source,
                        )
                    )

        # Pediatric contraindication & weight-based daily cap folding (v2.46.0 P0: sync is_contra with organ_severity_taxonomy!)
        if is_ped:
            from app.data.organ_severity_taxonomy import classify_pediatric_alert_tier

            if classify_pediatric_alert_tier(inn_en, profile.pediatric_sub_band) == "contraindicated_avoid":
                is_contra = True
                contra_reason = (
                    spec.pediatric_contra_note_es
                    or f"{display_name} está contraindicado en este grupo etario pediátrico (FDA/EMA/AAP)."
                )
            if spec.pediatric_contra_note_es and (
                profile.pediatric_sub_band in ("0-2", "3-5", "6-11") or inn_en == "aspirin" or is_contra
            ):
                organ_cues.insert(0, f"{_tr(norm_lang, 'Pediatría', 'Pediatrics', 'Pediatria')}: {spec.pediatric_contra_note_es}")
        if (
            is_ped
            and profile.weight_kg
            and profile.weight_kg > 0
            and spec.pediatric_mg_kg_day_max
            and spec.canonical_unit == "mg"
        ):
            raw_ped_cap = round(profile.weight_kg * spec.pediatric_mg_kg_day_max, 1)
            abs_limit = spec.pediatric_absolute_max_daily_mg or spec.max_daily_dose or raw_ped_cap
            ped_cap = min(raw_ped_cap, abs_limit)
            caps.append(
                PosologyCapBreakdown(
                    source_kind="pediatric",
                    max_daily_dose=ped_cap,
                    unit="mg",
                    reason_es=_tr(
                        norm_lang,
                        f"Tope pediátrico ponderado por peso ({profile.weight_kg:g} kg × {spec.pediatric_mg_kg_day_max:g} mg/kg/día = {ped_cap:g} mg/día)",
                        f"Weight-based pediatric daily ceiling ({profile.weight_kg:g} kg × {spec.pediatric_mg_kg_day_max:g} mg/kg/day = {ped_cap:g} mg/day)",
                        f"Limite pediátrico ponderado por peso ({profile.weight_kg:g} kg × {spec.pediatric_mg_kg_day_max:g} mg/kg/dia = {ped_cap:g} mg/dia)",
                    ),
                    source=spec.official_source,
                )
            )

        # Pregnancy / Lactation teratogen or contraindication folding
        if profile.pregnant and inn_en in _PREGNANCY_TERATOGEN_INNS:
            is_contra = True
            contra_reason = (
                PREGNANCY_ALERTS_ES.get(inn_en)
                if norm_lang == "es" and PREGNANCY_ALERTS_ES.get(inn_en)
                else _tr(
                    norm_lang,
                    f"{display_name} está contraindicado durante el embarazo por riesgo fetal: coordinar HOY relevo obstétrico seguro.",
                    f"{display_name} is contraindicated during pregnancy due to fetal risk: coordinate a safe obstetric alternative promptly.",
                    f"{display_name} é contraindicado durante a gravidez por risco fetal: coordenar alternativa obstétrica segura com prioridade.",
                )
            )
            organ_cues.insert(0, f"{_tr(norm_lang, 'Embarazo', 'Pregnancy', 'Gravidez')}: {contra_reason}")
        elif profile.lactating and inn_en in _LACTATION_CONTRA_INNS:
            is_contra = True
            contra_reason = (
                LACTATION_ALERTS_ES.get(inn_en)
                if norm_lang == "es" and LACTATION_ALERTS_ES.get(inn_en)
                else _tr(
                    norm_lang,
                    f"{display_name} está contraindicado o desaconsejado durante la lactancia materna: valorar alternativa compatible.",
                    f"{display_name} is contraindicated or discouraged during breastfeeding: consider a lactation-compatible alternative.",
                    f"{display_name} é contraindicado ou desaconselhado na amamentação: avaliar alternativa compatível.",
                )
            )
            organ_cues.insert(0, f"{_tr(norm_lang, 'Lactancia', 'Breastfeeding', 'Amamentação')}: {contra_reason}")

        # Folic acid paired with weekly Methotrexate -> default frequency non_mtx_days!
        effective_default_freq = spec.default_frequency_code
        if inn_en == "folic acid" and "methotrexate" in active_inns:
            effective_default_freq = "non_mtx_days"
            organ_cues.insert(
                0,
                _tr(
                    norm_lang,
                    "Con Metotrexato semanal: indicar en días SIN metotrexato (evitar el mismo día del metotrexato).",
                    "With weekly Methotrexate: schedule on NON-methotrexate days (avoid taking on the same day as methotrexate).",
                    "Com Metotrexato semanal: programar em dias SEM metotrexato (evitar no mesmo dia do metotrexato).",
                ),
            )

        # Confirmed Pharmacogenomic (PGx) dose-cap & contraindication folding
        pgx_contra, pgx_contra_reason = _apply_pgx_posology_folding(
            inn_en=inn_en,
            profile=profile,
            norm_lang=norm_lang,
            canonical_unit=spec.canonical_unit,
            base_max_daily_dose=spec.max_daily_dose,
            caps=caps,
            organ_cues=organ_cues,
        )
        if pgx_contra:
            is_contra = True
            contra_reason = contra_reason or pgx_contra_reason

        # Build typical regimens (prioritize matching population & active 4-axis strata first)
        allowed_units_t1 = list(spec.allowed_units)
        allowed_freqs_t1 = list(spec.allowed_frequencies)
        regimens = [
            TypicalRegimenItem(
                regimen_id=r.regimen_id,
                label_es=r.label_es,
                indication_es=r.indication_es,
                dose_value=r.dose_value,
                unit=r.unit,
                frequency_code=r.frequency_code,
                duration_days_hint=r.duration_days_hint,
                population=r.population,
                note_es=r.note_es,
            )
            for r in spec.typical_regimens
        ]

        # 4-Axis hospital stratum folding (Renal CKD/AKI/HD/CRRT/ARC, Child-Pugh B/C, Malnutrition, Hyperkalemia/Acidosis)
        stratum_contra, stratum_contra_reason, _ = _apply_hospital_stratum_folding(
            inn_en=inn_en,
            profile=profile,
            canonical_unit=spec.canonical_unit,
            caps=caps,
            regimens=regimens,
            allowed_units=allowed_units_t1,
            allowed_frequencies=allowed_freqs_t1,
            organ_cues=organ_cues,
        )
        if stratum_contra:
            is_contra = True
            contra_reason = contra_reason or stratum_contra_reason

        # Pick tightest effective daily cap matching canonical unit (NEVER expose numeric cap on contraindicated drug!)
        matching_caps = [c for c in caps if c.unit == spec.canonical_unit and c.max_daily_dose > 0]
        effective_cap: PosologyCapBreakdown | None = (
            min(matching_caps, key=lambda c: c.max_daily_dose) if (matching_caps and not is_contra) else None
        )

        liquids = [
            LiquidConcentrationItem(
                conc_id=lq.conc_id,
                label_es=lq.label_es,
                conc_mg=lq.conc_mg,
                conc_ml=lq.conc_ml,
                mg_per_ml=lq.mg_per_ml,
                is_concentrated_drops=lq.is_concentrated_drops,
                storage_note_es=lq.storage_note_es,
            )
            for lq in spec.liquid_concentrations
        ]

        return DrugPosologyReference(
            inn_en=inn_en,
            inn_es=display_name,
            coverage_tier="curated_v1",
            coverage_badge_es=_tr(
                norm_lang,
                f"Referencia ficha técnica ({spec.official_source})",
                f"Official label reference ({spec.official_source})",
                f"Referência em bula oficial ({spec.official_source})",
            ),
            canonical_unit=spec.canonical_unit,
            allowed_units=allowed_units_t1,
            confusable_units=list(spec.confusable_units),
            default_frequency_code=effective_default_freq,
            allowed_frequencies=allowed_freqs_t1,
            forbidden_frequencies=list(spec.forbidden_frequencies),
            typical_regimens=regimens,
            min_plausible_single_dose=spec.min_plausible_single_dose,
            max_single_dose=spec.max_single_dose,
            max_daily_dose=spec.max_daily_dose,
            max_weekly_dose=spec.max_weekly_dose,
            max_course_days=spec.max_course_days,
            effective_max_daily_dose=effective_cap.max_daily_dose if effective_cap else None,
            effective_cap_reason_es=(
                contra_reason if is_contra else (effective_cap.reason_es if effective_cap else None)
            ),
            is_contraindicated_in_profile=is_contra,
            contraindication_reason_es=contra_reason,
            cap_breakdown=caps,
            requires_concentration_for_ml=bool(liquids) or ("mL" in spec.allowed_units or "gotas" in spec.allowed_units),
            liquid_concentrations=liquids,
            pediatric_mg_kg_day_range=list(spec.pediatric_mg_kg_day_range) if spec.pediatric_mg_kg_day_range else None,
            pediatric_mg_kg_day_max=spec.pediatric_mg_kg_day_max,
            pediatric_max_single_mg_kg=spec.pediatric_max_single_mg_kg,
            pediatric_absolute_max_daily_mg=spec.pediatric_absolute_max_daily_mg,
            pediatric_contra_note_es=spec.pediatric_contra_note_es,
            allow_tablet_split=spec.allow_tablet_split,
            is_narrow_ti=is_nti,
            high_alert_note_es=spec.high_alert_note_es,
            organ_and_age_cues_es=organ_cues,
            fdc_known_acetaminophen_mg=fdc_apap_mg,
            official_source=spec.official_source,
            official_reference_url=spec.official_reference_url,
            last_reviewed_iso=spec.last_reviewed_iso,
        )

    # ---------------- TIER 2: UNIVERSAL SAFE CLASS COVERAGE ----------------
    canonical_u, allowed_u, default_f, allowed_f = _infer_tier2_units_and_freq(entry, inn_en)
    liquids = _parse_tier2_liquid_concentrations(inn_en)
    tm = TRANSVERSAL_META_BY_INN.get(inn_en)
    allow_split = not (tm and tm.schedule.do_not_crush)
    is_contra_t2 = False
    contra_t2_reason: str | None = None
    if profile.renal_status == "severe_ckd" and inn_en in _SEVERE_CKD_CONTRA_INNS:
        is_contra_t2 = True
        contra_t2_reason = _tr(
            norm_lang,
            "Señal de evitar/contraindicación en ERC severa: verificar ficha técnica oficial.",
            "Avoid / contraindication signal in severe CKD: verify official product labeling.",
            "Sinal de evitar/contraindicação na DRC grave: verificar bula oficial.",
        )
    if is_ped and profile.pediatric_sub_band in ("0-2", "3-5") and inn_en in _PEDIATRIC_U6_OTC_CONTRA_INNS:
        is_contra_t2 = True
        contra_t2_reason = _tr(
            norm_lang,
            "Evitar en menores de 6 años según alertas regulatorias pediátricas.",
            "Avoid in children under 6 years per pediatric regulatory safety alerts.",
            "Evitar em menores de 6 anos conforme alertas regulatórios pediátricos.",
        )
    if profile.pregnant and inn_en in _PREGNANCY_TERATOGEN_INNS:
        is_contra_t2 = True
        contra_t2_reason = (
            PREGNANCY_ALERTS_ES.get(inn_en)
            if norm_lang == "es" and PREGNANCY_ALERTS_ES.get(inn_en)
            else _tr(
                norm_lang,
                f"{display_name} está contraindicado durante el embarazo por riesgo fetal: coordinar HOY relevo obstétrico.",
                f"{display_name} is contraindicated during pregnancy due to fetal risk: coordinate an obstetric alternative promptly.",
                f"{display_name} é contraindicado na gravidez por risco fetal: coordenar alternativa obstétrica segura.",
            )
        )
        organ_cues.insert(0, f"{_tr(norm_lang, 'Embarazo', 'Pregnancy', 'Gravidez')}: {contra_t2_reason}")
    elif profile.lactating and inn_en in _LACTATION_CONTRA_INNS:
        is_contra_t2 = True
        contra_t2_reason = (
            LACTATION_ALERTS_ES.get(inn_en)
            if norm_lang == "es" and LACTATION_ALERTS_ES.get(inn_en)
            else _tr(
                norm_lang,
                f"{display_name} está desaconsejado durante la lactancia materna: verificar alternativa compatible.",
                f"{display_name} is discouraged during breastfeeding: verify a lactation-compatible alternative.",
                f"{display_name} é desaconselhado na amamentação: verificar alternativa compatível.",
            )
        )
        organ_cues.insert(0, f"{_tr(norm_lang, 'Lactancia', 'Breastfeeding', 'Amamentação')}: {contra_t2_reason}")

    caps_t2: list[PosologyCapBreakdown] = []
    regimens_t2: list[TypicalRegimenItem] = []
    pgx_contra_t2, pgx_contra_reason_t2 = _apply_pgx_posology_folding(
        inn_en=inn_en,
        profile=profile,
        norm_lang=norm_lang,
        canonical_unit=canonical_u,
        base_max_daily_dose=None,
        caps=caps_t2,
        organ_cues=organ_cues,
    )
    if pgx_contra_t2:
        is_contra_t2 = True
        contra_t2_reason = contra_t2_reason or pgx_contra_reason_t2

    # 4-Axis hospital stratum folding for Tier-2 hospital drugs (meropenem, cefepime, ertapenem, ondansetron, etc.)
    stratum_contra_t2, stratum_contra_reason_t2, stratum_source_t2 = _apply_hospital_stratum_folding(
        inn_en=inn_en,
        profile=profile,
        canonical_unit=canonical_u,
        caps=caps_t2,
        regimens=regimens_t2,
        allowed_units=allowed_u,
        allowed_frequencies=allowed_f,
        organ_cues=organ_cues,
    )
    if stratum_contra_t2:
        is_contra_t2 = True
        contra_t2_reason = contra_t2_reason or stratum_contra_reason_t2

    matching_caps_t2 = [c for c in caps_t2 if c.unit == canonical_u and c.max_daily_dose > 0]
    effective_cap_t2: PosologyCapBreakdown | None = (
        min(matching_caps_t2, key=lambda c: c.max_daily_dose) if (matching_caps_t2 and not is_contra_t2) else None
    )

    atc_upper = (entry.atc_code or "").upper() if entry else ""
    is_hospital_protocol_iv = atc_upper.startswith(
        (
            "L01", "L03AA09", "L04AJ", "L04AC11", "L04AG10",
            "B01AD", "B01AE03", "B01AX01", "B01AC11",
            "B02AB02", "B02BD", "B05AA", "B05BA", "B05BC", "B05XA", "B06AB", "B06AC",
            "C01CA", "C01CE02", "C01EA01", "C01EB10", "C02DD01", "C07AB09",
            "H01BA", "H01BB02",
            "J01GB", "J05AB06", "J05AD01", "J06AA", "J06BA", "J06BB",
            "N05CM18", "N07AA01", "P01CD", "P01CX", "R07AA02",
            "A16AB", "V03AB", "V03AF09", "V03AN",
        )
    )
    t2_badge = (
        _tr(
            norm_lang,
            "Protocolo hospitalario / especialista · dosis por m², kg o bomba IV (verificar protocolo institucional)",
            "Hospital / specialist protocol · BSA (m²), weight-based, or IV infusion dosing (verify institutional protocol)",
            "Protocolo hospitalar / especialista · dose por m², kg ou bomba IV (verificar protocolo institucional)",
        )
        if is_hospital_protocol_iv
        else _tr(
            norm_lang,
            "Referencia de clase · verificar dosis y topes en ficha técnica oficial",
            "Class reference · verify dosing and ceilings in official product labeling",
            "Referência de classe · verificar dose e limites na bula oficial",
        )
    )
    t2_high_alert = NARROW_THERAPEUTIC_INDEX_NOTES_ES.get(inn_en) or (
        _tr(
            norm_lang,
            "Fármaco de uso hospitalario/especializado (dosificación individualizada por m², peso o protocolo IV institucional; no autoajustar).",
            "Hospital/specialist medication (individualized BSA, weight, or institutional IV infusion protocol dosing).",
            "Medicamento hospitalar/especializado (dosagem individualizada por m², peso ou protocolo IV institucional).",
        )
        if is_hospital_protocol_iv
        else None
    )

    return DrugPosologyReference(
        inn_en=inn_en,
        inn_es=display_name,
        coverage_tier="class_reference",
        coverage_badge_es=t2_badge,
        canonical_unit=canonical_u,
        allowed_units=allowed_u,
        confusable_units=["g"] if canonical_u in ("mg", "mcg") else [],
        default_frequency_code=default_f,
        allowed_frequencies=allowed_f,
        forbidden_frequencies=[],
        typical_regimens=regimens_t2,
        effective_max_daily_dose=effective_cap_t2.max_daily_dose if effective_cap_t2 else None,
        effective_cap_reason_es=(
            contra_t2_reason if is_contra_t2 else (effective_cap_t2.reason_es if effective_cap_t2 else None)
        ),
        is_contraindicated_in_profile=is_contra_t2,
        contraindication_reason_es=contra_t2_reason,
        cap_breakdown=caps_t2,
        requires_concentration_for_ml=bool(liquids) or ("mL" in allowed_u),
        liquid_concentrations=liquids,
        allow_tablet_split=allow_split,
        is_narrow_ti=is_nti,
        high_alert_note_es=t2_high_alert,
        organ_and_age_cues_es=organ_cues,
        fdc_known_acetaminophen_mg=fdc_apap_mg,
        official_source=stratum_source_t2
        or _tr(
            norm_lang,
            "AEMPS CIMA / FDA DailyMed (verificar §4.2 / §2)",
            "FDA DailyMed / EMA / AEMPS CIMA (verify §2 / §4.2)",
            "ANVISA / FDA DailyMed / AEMPS CIMA (verificar posologia oficial)",
        ),
        official_reference_url=AEMPS_CIMA_URL,
        last_reviewed_iso="2026-12-15",
    )


def build_posology_references(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    lang: str = "es",
) -> list[DrugPosologyReference]:
    """Return deduplicated context-folded posology references for all active drugs in regimen."""
    active_inns = {d.inn_en.strip().lower() for d in active_drugs if d.resolved and not d.is_paused_by_md}
    refs: list[DrugPosologyReference] = []
    seen: set[str] = set()
    for drug in active_drugs:
        if not drug.resolved:
            continue
        key = drug.inn_en.strip().lower()
        if key in seen:
            continue
        seen.add(key)
        refs.append(build_posology_reference_for_drug(drug, profile, active_inns, lang=lang))
    return refs


def validate_initial_doses(
    active_drugs: list[NormalizedDrug],
    posology_refs: list[DrugPosologyReference],
    profile: PatientProfileInput,
    allergy_alerts: list[AllergyAlert] | None = None,
    lang: str = "es",
) -> list[PosologyAlert]:
    """Run deterministic prescribing-error checks against any pre-entered `raw_dose_text` on /analyze."""
    norm_lang = normalize_lang(lang)
    day_sfx = _unit_period_suffix(norm_lang)
    ref_by_inn = {r.inn_en: r for r in posology_refs}
    major_allergy_inns = {
        a.drug_inn_en.lower() for a in (allergy_alerts or []) if a.severity == "major"
    }
    alerts: list[PosologyAlert] = []

    for drug in active_drugs:
        if not drug.resolved or drug.is_paused_by_md or not drug.raw_dose_text:
            continue
        inn_en = drug.inn_en.strip().lower()
        ref = ref_by_inn.get(inn_en)
        if not ref:
            continue
        display_name = ref.inn_es or get_drug_display_name(inn_en, drug.inn_es, norm_lang)

        raw = drug.raw_dose_text.strip()
        m = _DOSE_UNIT_PARSE_RE.search(raw)
        if not m:
            continue
        val = float(m.group(1).replace(",", "."))
        unit_raw = m.group(2).lower()
        unit_norm = (
            "mcg/h"
            if unit_raw == "mcg/h"
            else "mcg"
            if unit_raw in ("mcg", "µg", "μg", "ug")
            else "mL"
            if unit_raw == "ml"
            else "UI"
            if unit_raw == "ui"
            else unit_raw
        )

        is_explicit_parenteral_iv = bool(
            re.search(r"\b(?:iv|i\.v\.|intravenos[oa]|infusi[oó]n)\b", raw, re.IGNORECASE)
        )
        is_explicit_daily_total = bool(
            re.search(r"/\s*(?:24\s*h|d[ií]a|day)\b|\b(?:al|por)\s+d[ií]a\b|\bdosis\s+diaria\b", raw, re.IGNORECASE)
        )

        # 1. Unit mismatch (e.g., levothyroxine 100 mg instead of mcg!), skipping explicit IV parenteral overrides on transdermal-modeled drugs (e.g. fentanyl IV mg/24h)
        if unit_norm in ref.confusable_units and not (ref.canonical_unit == "mcg/h" and is_explicit_parenteral_iv):
            alerts.append(
                PosologyAlert(
                    alert_id=f"init_unit_{inn_en}",
                    rule_id="UNIT_SCALE_MISMATCH",
                    severity="critical",
                    drug_inn_en=inn_en,
                    drug_inn_es=display_name,
                    title_es=_tr(
                        norm_lang,
                        f"Posible error de unidad en {display_name}: «{raw}» (se espera {ref.canonical_unit})",
                        f"Possible unit-scale error for {display_name}: '{raw}' (expected {ref.canonical_unit})",
                        f"Possível erro de unidade em {display_name}: «{raw}» (esperado {ref.canonical_unit})",
                    ),
                    detail_es=_tr(
                        norm_lang,
                        f"Se ingresó {val:g} {unit_norm}, pero {display_name} se expresa habitualmente en {ref.canonical_unit} (riesgo de error ×1000). {ref.high_alert_note_es or ''}",
                        f"Entered {val:g} {unit_norm}, but {display_name} is normally dosed in {ref.canonical_unit} (1000-fold scale-error risk).",
                        f"Foi informado {val:g} {unit_norm}, mas {display_name} é habitualmente expresso em {ref.canonical_unit} (risco de erro ×1000).",
                    ).strip(),
                    suggested_check_es=_tr(
                        norm_lang,
                        f"Verificar si la unidad correcta es {ref.canonical_unit} en ficha técnica y receta.",
                        f"Verify whether the intended unit is {ref.canonical_unit} in the official label and prescription.",
                        f"Verificar se a unidade correta é {ref.canonical_unit} na bula oficial e na receita.",
                    ),
                    source=ref.official_source,
                )
            )
            continue

        # 2. Weekly-as-daily text trap (e.g., "10 mg/día" or "10 mg daily" on methotrexate/alendronate/semaglutide).
        # Only fires when once-daily schedules ("q24h_*") are actually forbidden — avoids false positives on BID drugs like apixaban!
        forbids_once_daily = any(f in ("q24h_am", "q24h_pm", "q24h_fasting") for f in ref.forbidden_frequencies)
        if forbids_once_daily and re.search(
            r"diari|c/24|cada\s*24|/24\s*h|/d[ií]a|1\s*vez\s*al\s*d[ií]a|\bdaily\b|/day\b|once\s+daily|todo\s*dia",
            raw,
            re.IGNORECASE,
        ):
            alerts.append(
                PosologyAlert(
                    alert_id=f"init_weekly_{inn_en}",
                    rule_id="WEEKLY_AS_DAILY_TRAP",
                    severity="critical",
                    drug_inn_en=inn_en,
                    drug_inn_es=display_name,
                    title_es=_tr(
                        norm_lang,
                        f"ALERTA CRÍTICA: {display_name} figura con pauta diaria («{raw}»)",
                        f"CRITICAL ALERT: {display_name} is entered with a daily schedule ('{raw}')",
                        f"ALERTA CRÍTICO: {display_name} aparece com posologia diária («{raw}»)",
                    ),
                    detail_es=(
                        ref.high_alert_note_es
                        if norm_lang == "es" and ref.high_alert_note_es
                        else _tr(
                            norm_lang,
                            f"{display_name} tiene frecuencia habitual no diaria ({ref.default_frequency_code}).",
                            f"{display_name} uses a non-daily schedule ({ref.default_frequency_code}); daily administration carries severe toxicity risk.",
                            f"{display_name} tem frequência habitual não diária ({ref.default_frequency_code}); o uso diário traz alto risco de toxicidade grave.",
                        )
                    ),
                    suggested_check_es=_tr(
                        norm_lang,
                        "Confirmar pauta semanal/no diaria antes de emitir el plan acordado.",
                        "Confirm weekly / non-daily frequency before finalizing the agreed plan.",
                        "Confirmar posologia semanal/não diária antes de finalizar o plano acordado.",
                    ),
                    source=ref.official_source,
                )
            )

        # Estimate daily multiplier when an explicit inline frequency is present (e.g. "cada 6 horas" -> 4x/day),
        # unless the text already expresses a 24h daily total (e.g. "2000 mg/24h" or "1000 mg/día").
        freq_mult = 1.0
        if not is_explicit_daily_total:
            m_every_h = re.search(r"(?:cada|c/|every|q)\s*(\d+)\s*(?:h|hs|hrs?|horas?|hours?)\b", raw, re.IGNORECASE)
            if m_every_h:
                hrs = float(m_every_h.group(1))
                if 1.0 <= hrs <= 24.0:
                    freq_mult = round(24.0 / hrs, 2)
            elif re.search(r"\b(?:4\s*(?:veces|x)|cuatro\s+veces|qid)\b", raw, re.IGNORECASE):
                freq_mult = 4.0
            elif re.search(r"\b(?:3\s*(?:veces|x)|tres\s+veces|three\s+times|tid)\b", raw, re.IGNORECASE):
                freq_mult = 3.0
            elif re.search(r"\b(?:2\s*(?:veces|x)|dos\s+veces|twice\s+daily|bid)\b", raw, re.IGNORECASE):
                freq_mult = 2.0
        estimated_daily_val = round(val * freq_mult, 4)

        # 3. Single dose 10x / ceiling / pediatric mg/kg check in canonical unit
        if unit_norm == ref.canonical_unit:
            is_ped_w = profile.age_band == "0-17" and profile.weight_kg and profile.weight_kg > 0
            if (
                is_ped_w
                and not is_explicit_daily_total
                and unit_norm == "mg"
                and ref.pediatric_max_single_mg_kg
                and val > profile.weight_kg * ref.pediatric_max_single_mg_kg * 1.15
            ):
                max_single_w = round(profile.weight_kg * ref.pediatric_max_single_mg_kg, 1)
                alerts.append(
                    PosologyAlert(
                        alert_id=f"init_ped_wt_{inn_en}",
                        rule_id="PEDIATRIC_MG_KG_AND_LIQUID_TRAP",
                        severity="critical",
                        drug_inn_en=inn_en,
                        drug_inn_es=display_name,
                        title_es=_tr(
                            norm_lang,
                            f"Dosis pediátrica por toma ({val:g} mg) supera el rango por peso para {profile.weight_kg:g} kg",
                            f"Pediatric single dose ({val:g} mg) exceeds weight-based reference for {profile.weight_kg:g} kg",
                            f"Dose pediátrica por tomada ({val:g} mg) excede a referência por peso para {profile.weight_kg:g} kg",
                        ),
                        detail_es=_tr(
                            norm_lang,
                            f"Para {profile.weight_kg:g} kg, el tope orientativo por toma de {display_name} es ≈{max_single_w:g} mg ({ref.pediatric_max_single_mg_kg:g} mg/kg/toma). Verificar concentración del frasco (mg/mL) y jeringa oral.",
                            f"For {profile.weight_kg:g} kg, the reference single-dose ceiling for {display_name} is ≈{max_single_w:g} mg ({ref.pediatric_max_single_mg_kg:g} mg/kg/dose). Verify bottle concentration (mg/mL) and oral syringe.",
                            f"Para {profile.weight_kg:g} kg, o limite orientativo por tomada de {display_name} é ≈{max_single_w:g} mg ({ref.pediatric_max_single_mg_kg:g} mg/kg/dose). Verificar concentração do frasco (mg/mL) e seringa oral.",
                        ),
                        suggested_check_es=_tr(
                            norm_lang,
                            "Confirmar dosis en mg/kg y equivalencia exacta en mL según etiqueta del envase.",
                            "Verify mg/kg dose and exact mL volume against the product bottle label.",
                            "Confirmar dose em mg/kg e equivalência exata em mL conforme o rótulo do frasco.",
                        ),
                        source=ref.official_source,
                    )
                )
            elif (
                (not is_explicit_daily_total and ref.max_single_dose and val >= 2.0 * ref.max_single_dose)
                or (is_explicit_daily_total and ref.effective_max_daily_dose and val >= 2.0 * ref.effective_max_daily_dose)
            ):
                alerts.append(
                    PosologyAlert(
                        alert_id=f"init_10x_{inn_en}",
                        rule_id="TENFOLD_DECIMAL_OUTLIER",
                        severity="critical",
                        drug_inn_en=inn_en,
                        drug_inn_es=display_name,
                        title_es=_tr(
                            norm_lang,
                            f"Dosis atípica muy elevada en {display_name} ({val:g} {unit_norm})",
                            f"Unusually high single dose for {display_name} ({val:g} {unit_norm})",
                            f"Dose atípica muito elevada em {display_name} ({val:g} {unit_norm})",
                        ),
                        detail_es=_tr(
                            norm_lang,
                            f"El valor ingresado ({val:g} {unit_norm}) duplica o supera ampliamente la dosis habitual máxima por toma ({ref.max_single_dose:g} {unit_norm}). Posible error decimal.",
                            f"Entered amount ({val:g} {unit_norm}) is at least double the usual maximum single dose ({ref.max_single_dose:g} {unit_norm}). Possible decimal-point error.",
                            f"O valor informado ({val:g} {unit_norm}) é pelo menos o dobro da dose máxima habitual por tomada ({ref.max_single_dose:g} {unit_norm}). Possível erro decimal.",
                        ),
                        suggested_check_es=_tr(
                            norm_lang,
                            "Revisar punto decimal, concentración y unidad exacta antes de confirmar.",
                            "Check decimal point, concentration, and exact unit before confirming.",
                            "Revisar vírgula decimal, concentração e unidade exata antes de confirmar.",
                        ),
                        source=ref.official_source,
                    )
                )
            elif ref.effective_max_daily_dose and estimated_daily_val > ref.effective_max_daily_dose:
                daily_disp = (
                    f"{estimated_daily_val:g} {unit_norm}{day_sfx} ({raw})"
                    if freq_mult > 1.0
                    else f"{val:g} {unit_norm}"
                )
                is_pgx_cap = bool(
                    ref.cap_breakdown
                    and any(
                        c.max_daily_dose == ref.effective_max_daily_dose and c.source_kind == "pgx"
                        for c in ref.cap_breakdown
                    )
                )
                is_ddi_or_organ = bool(
                    ref.cap_breakdown
                    and any(
                        c.max_daily_dose == ref.effective_max_daily_dose
                        and c.source_kind in ("ddi", "renal", "hepatic", "older_adult", "pediatric", "exposure", "nutrition", "metabolic")
                        for c in ref.cap_breakdown
                    )
                )
                cap_rule_id = (
                    "PGX_DOSE_OR_CONTRAINDICATION"
                    if is_pgx_cap
                    else (
                        "DDI_DEPENDENT_MAX_DOSE"
                        if any(
                            c.max_daily_dose == ref.effective_max_daily_dose and c.source_kind == "ddi"
                            for c in ref.cap_breakdown
                        )
                        else ("ORGAN_OR_AGE_CAP_EXCEEDED" if is_ddi_or_organ else "CEILING_OR_DURATION_EXCEEDED")
                    )
                )
                alerts.append(
                    PosologyAlert(
                        alert_id=f"init_cap_{inn_en}",
                        rule_id=cap_rule_id,
                        severity="critical" if (is_pgx_cap or estimated_daily_val >= 1.5 * ref.effective_max_daily_dose) else "major",
                        drug_inn_en=inn_en,
                        drug_inn_es=display_name,
                        title_es=_tr(
                            norm_lang,
                            f"{display_name} ({daily_disp}) supera el tope de referencia ({ref.effective_max_daily_dose:g} {unit_norm}{day_sfx})",
                            f"{display_name} ({daily_disp}) exceeds reference ceiling ({ref.effective_max_daily_dose:g} {unit_norm}{day_sfx})",
                            f"{display_name} ({daily_disp}) excede o limite de referência ({ref.effective_max_daily_dose:g} {unit_norm}{day_sfx})",
                        ),
                        detail_es=ref.effective_cap_reason_es
                        or _tr(
                            norm_lang,
                            f"Tope diario de ficha técnica: {ref.effective_max_daily_dose:g} {unit_norm}/día.",
                            f"Official label daily ceiling: {ref.effective_max_daily_dose:g} {unit_norm}/day.",
                            f"Limite diário em bula oficial: {ref.effective_max_daily_dose:g} {unit_norm}/dia.",
                        ),
                        suggested_check_es=_tr(
                            norm_lang,
                            "Revisar ajuste posológico o alternativa terapéutica en el Constructor de Plan Acordado.",
                            "Review dose adjustment or therapeutic alternative in the Agreed Plan Builder.",
                            "Revisar ajuste posológico ou alternativa terapêutica no Construtor de Plano Acordado.",
                        ),
                        source=ref.official_source,
                    )
                )

        # 4. Active dose on major allergy or profile contraindication (pregnancy / severe CKD / critical DDI)
        if inn_en in major_allergy_inns:
            alerts.append(
                PosologyAlert(
                    alert_id=f"init_allergy_{inn_en}",
                    rule_id="ALLERGY_OR_CONTRAINDICATION",
                    severity="critical",
                    drug_inn_en=inn_en,
                    drug_inn_es=display_name,
                    title_es=_tr(
                        norm_lang,
                        f"Dosis activa sobre alergia mayor reportada ({display_name})",
                        f"Active dose despite reported major allergy ({display_name})",
                        f"Dose ativa sobre alergia maior informada ({display_name})",
                    ),
                    detail_es=_tr(
                        norm_lang,
                        f"El perfil declara alergia compatible con {display_name}; verificar antes de mantener esta pauta.",
                        f"Profile reports an allergy compatible with {display_name}; verify before continuing this regimen.",
                        f"O perfil declara alergia compatível com {display_name}; verificar antes de manter esta posologia.",
                    ),
                    suggested_check_es=_tr(
                        norm_lang,
                        "Valorar suspensión o alternativa sin reactividad cruzada.",
                        "Consider discontinuing or switching to an alternative without cross-reactivity.",
                        "Avaliar suspensão ou alternativa sem reatividade cruzada.",
                    ),
                    source=_tr(
                        norm_lang,
                        "Perfil de alergias + ficha técnica",
                        "Allergy profile + official labeling",
                        "Perfil de alergias + bula oficial",
                    ),
                )
            )
        elif ref.is_contraindicated_in_profile:
            is_pgx_contra = bool(
                ref.contraindication_reason_es
                and ("farmacogen" in ref.contraindication_reason_es.lower() or "pharmacogenom" in ref.contraindication_reason_es.lower())
            )
            alerts.append(
                PosologyAlert(
                    alert_id=f"init_contra_{inn_en}",
                    rule_id="PGX_DOSE_OR_CONTRAINDICATION" if is_pgx_contra else "ALLERGY_OR_CONTRAINDICATION",
                    severity="critical",
                    drug_inn_en=inn_en,
                    drug_inn_es=display_name,
                    title_es=_tr(
                        norm_lang,
                        f"Alerta farmacogenética crítica en {display_name}" if is_pgx_contra else f"Contraindicación o cruce crítico activo en {display_name}",
                        f"Critical pharmacogenomic alert for {display_name}" if is_pgx_contra else f"Active contraindication or critical interaction for {display_name}",
                        f"Alerta farmacogenético crítico em {display_name}" if is_pgx_contra else f"Contraindicação ou interação crítica ativa em {display_name}",
                    ),
                    detail_es=ref.contraindication_reason_es
                    or _tr(
                        norm_lang,
                        f"{display_name} figura contraindicado para este perfil o combinación.",
                        f"{display_name} is flagged as contraindicated for this profile or combination.",
                        f"{display_name} figura como contraindicado para este perfil ou combinação.",
                    ),
                    suggested_check_es=_tr(
                        norm_lang,
                        "Reevaluar indicación o reemplazo seguro en el Constructor de Plan Acordado.",
                        "Re-evaluate indication or safe replacement in the Agreed Plan Builder.",
                        "Reavaliar indicação ou substituição segura no Construtor de Plano Acordado.",
                    ),
                    source=ref.official_source,
                )
            )

    return alerts
