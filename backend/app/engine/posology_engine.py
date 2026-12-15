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

from app.data.cyp_phenoconversion import (
    GERIATRIC_ALERTS_ES,
    HEPATIC_ALERTS_ES,
    LACTATION_ALERTS_ES,
    PEDIATRIC_ALERTS_ES,
    PREGNANCY_ALERTS_ES,
    RENAL_ALERTS_ES,
)
from app.data.drugs_es import DRUG_BY_INN_EN, DrugEntry
from app.data.pack_v260_youth_and_syrups import PEDIATRIC_LIQUID_TRAP_META
from app.data.pack_v280_posology_reference import (
    AEMPS_CIMA_URL,
    FDC_ACETAMINOPHEN_STRENGTH_MG,
    POSOLOGY_CURATED_TIER1,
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


def _collect_organ_and_age_cues(inn_en: str, profile: PatientProfileInput) -> list[str]:
    cues: list[str] = []
    if profile.renal_status != "normal" and inn_en in RENAL_ALERTS_ES:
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
            cues.append(f"Renal: {renal_msg}")
    if profile.hepatic_status == "impaired" and inn_en in HEPATIC_ALERTS_ES:
        raw_hep = HEPATIC_ALERTS_ES[inn_en]
        hep_msg = (
            raw_hep.get("impaired") or next(iter(raw_hep.values()), "")
            if isinstance(raw_hep, dict)
            else str(raw_hep)
        )
        if hep_msg:
            cues.append(f"Hepático: {hep_msg}")
    if (profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult) and inn_en in GERIATRIC_ALERTS_ES:
        cues.append(f"Mayor ≥65 años: {GERIATRIC_ALERTS_ES[inn_en]}")
    if profile.age_band == "0-17" and inn_en in PEDIATRIC_ALERTS_ES:
        cues.append(f"Pediatría: {PEDIATRIC_ALERTS_ES[inn_en]}")
    tm = TRANSVERSAL_META_BY_INN.get(inn_en)
    if tm:
        if tm.schedule.do_not_crush:
            cues.append("Formulación entera: no triturar ni fraccionar sin confirmar ficha técnica.")
        if tm.schedule.separate_cations_h:
            cues.append(f"Separar ≥{tm.schedule.separate_cations_h} h de calcio, hierro, magnesio o antiácidos.")
    return cues[:4]


def _detect_fdc_apap_mg(drug: NormalizedDrug) -> float | None:
    if drug.inn_en != "acetaminophen":
        return None
    q = (drug.input_query or "").strip().lower()
    for alias, mg in FDC_ACETAMINOPHEN_STRENGTH_MG.items():
        if alias in q:
            return mg
    return None


def build_posology_reference_for_drug(
    drug: NormalizedDrug,
    profile: PatientProfileInput,
    active_inns: set[str],
) -> DrugPosologyReference:
    """Build context-folded posology reference for one drug (Tier 1 curated or Tier 2 safe fallback)."""
    inn_en = drug.inn_en.strip().lower()
    entry = DRUG_BY_INN_EN.get(inn_en)
    spec = POSOLOGY_CURATED_TIER1.get(inn_en)
    is_older = profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult
    is_ped = profile.age_band == "0-17"
    is_nti = inn_en in NARROW_THERAPEUTIC_INDEX_NOTES_ES
    organ_cues = _collect_organ_and_age_cues(inn_en, profile)
    fdc_apap_mg = _detect_fdc_apap_mg(drug)

    if spec is not None:
        caps: list[PosologyCapBreakdown] = []
        if spec.max_daily_dose is not None:
            caps.append(
                PosologyCapBreakdown(
                    source_kind="adult_label",
                    max_daily_dose=spec.max_daily_dose,
                    unit=spec.canonical_unit,
                    reason_es=f"Tope diario adulto en ficha técnica ({spec.max_daily_dose:g} {spec.canonical_unit}/día)",
                    source=spec.official_source,
                )
            )

        is_contra = False
        contra_reason: str | None = None

        # Renal folding
        if profile.renal_status == "severe_ckd":
            if spec.renal_contra_severe_ckd:
                is_contra = True
                contra_reason = "Evitar / contraindicado en enfermedad renal crónica severa (TFGe <30 mL/min) según ficha técnica."
            elif spec.renal_max_daily_severe_ckd is not None:
                caps.append(
                    PosologyCapBreakdown(
                        source_kind="renal",
                        max_daily_dose=spec.renal_max_daily_severe_ckd,
                        unit=spec.canonical_unit,
                        reason_es=f"Tope ajustado en ERC severa (≤{spec.renal_max_daily_severe_ckd:g} {spec.canonical_unit}/día)",
                        source=spec.official_source,
                    )
                )
        elif profile.renal_status == "moderate_ckd" and spec.renal_max_daily_moderate_ckd is not None:
            caps.append(
                PosologyCapBreakdown(
                    source_kind="renal",
                    max_daily_dose=spec.renal_max_daily_moderate_ckd,
                    unit=spec.canonical_unit,
                    reason_es=f"Tope ajustado en ERC moderada (≤{spec.renal_max_daily_moderate_ckd:g} {spec.canonical_unit}/día)",
                    source=spec.official_source,
                )
            )

        # Hepatic folding
        if profile.hepatic_status == "impaired":
            if spec.hepatic_contra_impaired:
                is_contra = True
                contra_reason = contra_reason or "Evitar / contraindicado en insuficiencia hepática significativa según ficha técnica."
            elif spec.hepatic_max_daily_dose is not None:
                caps.append(
                    PosologyCapBreakdown(
                        source_kind="hepatic",
                        max_daily_dose=spec.hepatic_max_daily_dose,
                        unit=spec.canonical_unit,
                        reason_es=f"Tope reducido en hepatopatía (≤{spec.hepatic_max_daily_dose:g} {spec.canonical_unit}/día)",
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
                    reason_es=f"Tope prudente en ≥65 años / fragilidad (≤{spec.older_adult_max_daily_dose:g} {spec.canonical_unit}/día)",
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
                    reason_es="Uso concomitante de alcohol: tope prudente de paracetamol ≤2000 mg/día.",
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

        # Pediatric contraindication & weight-based daily cap folding
        if is_ped and spec.pediatric_contra_note_es:
            if profile.pediatric_sub_band in ("0-2", "3-5", "6-11") or inn_en == "aspirin":
                organ_cues.insert(0, f"Pediatría: {spec.pediatric_contra_note_es}")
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
                    reason_es=(
                        f"Tope pediátrico ponderado por peso ({profile.weight_kg:g} kg × "
                        f"{spec.pediatric_mg_kg_day_max:g} mg/kg/día = {ped_cap:g} mg/día)"
                    ),
                    source=spec.official_source,
                )
            )

        # Pregnancy / Lactation teratogen or contraindication folding
        if profile.pregnant and inn_en in _PREGNANCY_TERATOGEN_INNS:
            is_contra = True
            contra_reason = (
                PREGNANCY_ALERTS_ES.get(inn_en)
                or f"{drug.inn_es} está contraindicado durante el embarazo por riesgo fetal: coordinar HOY relevo obstétrico seguro."
            )
            organ_cues.insert(0, f"Embarazo: {contra_reason}")
        elif profile.lactating and inn_en in _LACTATION_CONTRA_INNS:
            is_contra = True
            contra_reason = (
                LACTATION_ALERTS_ES.get(inn_en)
                or f"{drug.inn_es} está contraindicado o desaconsejado durante la lactancia materna: valorar alternativa compatible."
            )
            organ_cues.insert(0, f"Lactancia: {contra_reason}")

        # Folic acid paired with weekly Methotrexate -> default frequency non_mtx_days!
        effective_default_freq = spec.default_frequency_code
        if inn_en == "folic acid" and "methotrexate" in active_inns:
            effective_default_freq = "non_mtx_days"
            organ_cues.insert(0, "Con Metotrexato semanal: indicar en días SIN metotrexato (evitar el mismo día del metotrexato).")

        # Pick tightest effective daily cap matching canonical unit (NEVER expose numeric cap on contraindicated drug!)
        matching_caps = [c for c in caps if c.unit == spec.canonical_unit and c.max_daily_dose > 0]
        effective_cap: PosologyCapBreakdown | None = (
            min(matching_caps, key=lambda c: c.max_daily_dose) if (matching_caps and not is_contra) else None
        )

        # Build typical regimens (prioritize matching population first)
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
            inn_es=drug.inn_es,
            coverage_tier="curated_v1",
            coverage_badge_es=f"Referencia ficha técnica ({spec.official_source})",
            canonical_unit=spec.canonical_unit,
            allowed_units=list(spec.allowed_units),
            confusable_units=list(spec.confusable_units),
            default_frequency_code=effective_default_freq,
            allowed_frequencies=list(spec.allowed_frequencies),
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
        contra_t2_reason = "Señal de evitar/contraindicación en ERC severa: verificar ficha técnica oficial."
    if is_ped and profile.pediatric_sub_band in ("0-2", "3-5") and inn_en in _PEDIATRIC_U6_OTC_CONTRA_INNS:
        is_contra_t2 = True
        contra_t2_reason = "Evitar en menores de 6 años según alertas regulatorias pediátricas."
    if profile.pregnant and inn_en in _PREGNANCY_TERATOGEN_INNS:
        is_contra_t2 = True
        contra_t2_reason = (
            PREGNANCY_ALERTS_ES.get(inn_en)
            or f"{drug.inn_es} está contraindicado durante el embarazo por riesgo fetal: coordinar HOY relevo obstétrico."
        )
        organ_cues.insert(0, f"Embarazo: {contra_t2_reason}")
    elif profile.lactating and inn_en in _LACTATION_CONTRA_INNS:
        is_contra_t2 = True
        contra_t2_reason = (
            LACTATION_ALERTS_ES.get(inn_en)
            or f"{drug.inn_es} está desaconsejado durante la lactancia materna: verificar alternativa compatible."
        )
        organ_cues.insert(0, f"Lactancia: {contra_t2_reason}")

    return DrugPosologyReference(
        inn_en=inn_en,
        inn_es=drug.inn_es,
        coverage_tier="class_reference",
        coverage_badge_es="Referencia de clase · verificar dosis y topes en ficha técnica oficial",
        canonical_unit=canonical_u,
        allowed_units=allowed_u,
        confusable_units=["g"] if canonical_u in ("mg", "mcg") else [],
        default_frequency_code=default_f,
        allowed_frequencies=allowed_f,
        forbidden_frequencies=[],
        typical_regimens=[],
        is_contraindicated_in_profile=is_contra_t2,
        contraindication_reason_es=contra_t2_reason,
        requires_concentration_for_ml=bool(liquids) or ("mL" in allowed_u),
        liquid_concentrations=liquids,
        allow_tablet_split=allow_split,
        is_narrow_ti=is_nti,
        high_alert_note_es=NARROW_THERAPEUTIC_INDEX_NOTES_ES.get(inn_en),
        organ_and_age_cues_es=organ_cues,
        fdc_known_acetaminophen_mg=fdc_apap_mg,
        official_source="AEMPS CIMA / FDA DailyMed (verificar §4.2 / §2)",
        official_reference_url=AEMPS_CIMA_URL,
        last_reviewed_iso="2026-12-14",
    )


def build_posology_references(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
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
        refs.append(build_posology_reference_for_drug(drug, profile, active_inns))
    return refs


def validate_initial_doses(
    active_drugs: list[NormalizedDrug],
    posology_refs: list[DrugPosologyReference],
    profile: PatientProfileInput,
    allergy_alerts: list[AllergyAlert] | None = None,
) -> list[PosologyAlert]:
    """Run deterministic prescribing-error checks against any pre-entered `raw_dose_text` on /analyze."""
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

        # 1. Unit mismatch (e.g., levothyroxine 100 mg instead of mcg!)
        if unit_norm in ref.confusable_units:
            alerts.append(
                PosologyAlert(
                    alert_id=f"init_unit_{inn_en}",
                    rule_id="UNIT_SCALE_MISMATCH",
                    severity="critical",
                    drug_inn_en=inn_en,
                    drug_inn_es=drug.inn_es,
                    title_es=f"Posible error de unidad en {drug.inn_es}: «{raw}» (se espera {ref.canonical_unit})",
                    detail_es=(
                        f"Se ingresó {val:g} {unit_norm}, pero {drug.inn_es} se expresa habitualmente en "
                        f"{ref.canonical_unit} (riesgo de error ×1000). {ref.high_alert_note_es or ''}"
                    ).strip(),
                    suggested_check_es=f"Verificar si la unidad correcta es {ref.canonical_unit} en ficha técnica y receta.",
                    source=ref.official_source,
                )
            )
            continue

        # 2. Weekly-as-daily text trap (e.g., "10 mg/día" on methotrexate)
        if ref.forbidden_frequencies and re.search(r"diari|c/24|cada\s*24|/d[ií]a|1\s*vez\s*al\s*d[ií]a", raw, re.IGNORECASE):
            alerts.append(
                PosologyAlert(
                    alert_id=f"init_weekly_{inn_en}",
                    rule_id="WEEKLY_AS_DAILY_TRAP",
                    severity="critical",
                    drug_inn_en=inn_en,
                    drug_inn_es=drug.inn_es,
                    title_es=f"ALERTA CRÍTICA: {drug.inn_es} figura con pauta diaria («{raw}»)",
                    detail_es=ref.high_alert_note_es
                    or f"{drug.inn_es} tiene frecuencia habitual no diaria ({ref.default_frequency_code}).",
                    suggested_check_es="Confirmar pauta semanal/no diaria antes de emitir el plan acordado.",
                    source=ref.official_source,
                )
            )

        # 3. Single dose 10x / ceiling / pediatric mg/kg check in canonical unit
        if unit_norm == ref.canonical_unit:
            is_ped_w = profile.age_band == "0-17" and profile.weight_kg and profile.weight_kg > 0
            if (
                is_ped_w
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
                        drug_inn_es=drug.inn_es,
                        title_es=f"Dosis pediátrica por toma ({val:g} mg) supera el rango por peso para {profile.weight_kg:g} kg",
                        detail_es=(
                            f"Para {profile.weight_kg:g} kg, el tope orientativo por toma de {drug.inn_es} es "
                            f"≈{max_single_w:g} mg ({ref.pediatric_max_single_mg_kg:g} mg/kg/toma). "
                            "Verificar concentración del frasco (mg/mL) y jeringa oral."
                        ),
                        suggested_check_es="Confirmar dosis en mg/kg y equivalencia exacta en mL según etiqueta del envase.",
                        source=ref.official_source,
                    )
                )
            elif ref.max_single_dose and val >= 2.0 * ref.max_single_dose:
                alerts.append(
                    PosologyAlert(
                        alert_id=f"init_10x_{inn_en}",
                        rule_id="TENFOLD_DECIMAL_OUTLIER",
                        severity="critical",
                        drug_inn_en=inn_en,
                        drug_inn_es=drug.inn_es,
                        title_es=f"Dosis atípica muy elevada en {drug.inn_es} ({val:g} {unit_norm})",
                        detail_es=(
                            f"El valor ingresado ({val:g} {unit_norm}) duplica o supera ampliamente la dosis "
                            f"habitual máxima por toma ({ref.max_single_dose:g} {unit_norm}). Posible error decimal."
                        ),
                        suggested_check_es="Revisar punto decimal, concentración y unidad exacta antes de confirmar.",
                        source=ref.official_source,
                    )
                )
            elif ref.effective_max_daily_dose and val > ref.effective_max_daily_dose:
                is_ddi_or_organ = bool(
                    ref.cap_breakdown
                    and any(
                        c.max_daily_dose == ref.effective_max_daily_dose
                        and c.source_kind in ("ddi", "renal", "hepatic", "older_adult", "pediatric", "exposure")
                        for c in ref.cap_breakdown
                    )
                )
                alerts.append(
                    PosologyAlert(
                        alert_id=f"init_cap_{inn_en}",
                        rule_id="DDI_DEPENDENT_MAX_DOSE"
                        if any(
                            c.max_daily_dose == ref.effective_max_daily_dose and c.source_kind == "ddi"
                            for c in ref.cap_breakdown
                        )
                        else ("ORGAN_OR_AGE_CAP_EXCEEDED" if is_ddi_or_organ else "CEILING_OR_DURATION_EXCEEDED"),
                        severity="critical" if val >= 1.5 * ref.effective_max_daily_dose else "major",
                        drug_inn_en=inn_en,
                        drug_inn_es=drug.inn_es,
                        title_es=f"{drug.inn_es} ({val:g} {unit_norm}) supera el tope de referencia ({ref.effective_max_daily_dose:g} {unit_norm}/día)",
                        detail_es=ref.effective_cap_reason_es
                        or f"Tope diario de ficha técnica: {ref.effective_max_daily_dose:g} {unit_norm}/día.",
                        suggested_check_es="Revisar ajuste posológico o alternativa terapéutica en el Constructor de Plan Acordado.",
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
                    drug_inn_es=drug.inn_es,
                    title_es=f"Dosis activa sobre alergia mayor reportada ({drug.inn_es})",
                    detail_es=f"El perfil declara alergia compatible con {drug.inn_es}; verificar antes de mantener esta pauta.",
                    suggested_check_es="Valorar suspensión o alternativa sin reactividad cruzada.",
                    source="Perfil de alergias + ficha técnica",
                )
            )
        elif ref.is_contraindicated_in_profile:
            alerts.append(
                PosologyAlert(
                    alert_id=f"init_contra_{inn_en}",
                    rule_id="ALLERGY_OR_CONTRAINDICATION",
                    severity="critical",
                    drug_inn_en=inn_en,
                    drug_inn_es=drug.inn_es,
                    title_es=f"Contraindicación o cruce crítico activo en {drug.inn_es}",
                    detail_es=ref.contraindication_reason_es
                    or f"{drug.inn_es} figura contraindicado para este perfil o combinación.",
                    suggested_check_es="Reevaluar indicación o reemplazo seguro en el Constructor de Plan Acordado.",
                    source=ref.official_source,
                )
            )

    return alerts
