"""Stateless Longitudinal ICU/Ward Rounds Engine (Abordaje C · v2.39.0 · 0 % PHI · No-SaMD).

Addresses the three empirical longitudinal gaps measured across 5,509 live 8-hour ICU rounds:
1. Alert Fatigue (~84.5%–87.5% identical repeated alerts per 8h shift): computes a purely
   functional shift-to-shift `LongitudinalRoundDelta` (`NEW`, `ESCALATED`, `PERSISTENT`,
   `RESOLVED`) from anonymous canonical alert IDs supplied by the caller's ephemeral
   client-side `sessionStorage` (zero server-side state, 0% PHI).
2. Missed Post-AKI / Post-NPO Chronic Pillar Restarts (SADMANS · 1,680 rounds observed):
   evaluates chronic medications temporarily held during acute crisis (`held_home_medications`)
   — including fixed-dose combinations (FDCs like Janumet, Xigduo, Cozaar Plus) — against
   current renal/nutritional/metabolic barriers to surface a structured, non-prescriptive
   clinician restart-review checklist once the patient transitions to ward/discharge.
3. End-of-Life / Comfort Care (LET) Vigilance Noise (119 rounds observed): when
   `profile.care_goal == "comfort_palliative_let"`, attenuates long-term/preventive/NPO-bridge
   alerts into `info` (`attenuated_by_care_goal=True`) while strictly preserving immediate
   symptomatic toxicity alerts (severe sedation/respiratory stacking, acute delirium/serotonin
   toxicity, acute TdP/arrhythmia, acute severe bleeding, anaphylaxis, opioid duplication).
"""

from __future__ import annotations

from app.data.drugs_es import (
    DRUG_BY_INN_EN,
    find_local_combo,
    find_local_drug,
    split_multi_drug_input,
)
from app.data.hospital_safety_catalog import (
    DOACS,
    K_SPARING_AGENTS,
    RAAS_BLOCKERS,
    SGLT2_INHIBITORS,
    SULFONYLUREAS,
    SYSTEMIC_BETA_BLOCKERS,
    SYSTEMIC_NSAIDS,
)
from app.schemas import (
    AllergyAlert,
    DrugVigilanceSummary,
    DuplicateIngredientAlert,
    HeldPillarRestartItem,
    HospitalAxisStatus,
    HospitalSafetyAssessment,
    HospitalSafetyFinding,
    InteractionFinding,
    LongitudinalRoundDelta,
    NormalizedDrug,
    PatientProfileInput,
    PreviousRoundContextInput,
    SupportedLang,
)

_THIAZIDE_AND_LOOP_DIURETICS: frozenset[str] = frozenset(
    {
        "hydrochlorothiazide",
        "chlorthalidone",
        "indapamide",
        "metolazone",
        "bendroflumethiazide",
        "furosemide",
        "torasemide",
        "bumetanide",
        "ethacrynic acid",
    }
)

# Exact mechanism_code values emitted by `hospital_safety_engine.py` that represent
# preventive / long-term / chronic-organ / NPO-bridge maintenance rather than immediate
# symptomatic comfort toxicity.
# Immediate symptomatic hazards (e.g. `qtc_torsades_electrolyte_stack`, `severe_hypoglycemia_agent`,
# `hyperkalemia_trap`, `metabolic_lactic_acidosis`, `acute_hepatic_coagulopathy_bleeding`,
# `dysphagia_aspiration_amplifier`, `hepatic_encephalopathy_load` on non-comfort drugs) remain ACTIVE!
_PALLIATIVE_ATTENUABLE_MECHANISMS: frozenset[str] = frozenset(
    {
        "npo_never_stop_bridge",
        "npo_antidiabetic_hold",
        "npo_glp1_aspiration",
        "refeeding_electrolyte_shift",
        "refeeding_phosphate_depletion_trap",
        "refeeding_thiamine_prophylaxis",
        "albumin_free_fraction_toxicity",
        "albumin_antimicrobial_clearance",
        "albumin_diuretic_resistance",
        "arc_underdosing_risk",
        "ckd_label_adjustment",
        "aki_nephrotoxin",
        "aki_rapid_accumulation",
        "dialysis_avoid_contraindicated",
        "hd_dialyzable_post_dose",
        "crrt_clearance",
        "child_pugh_bc_contraindicated",
        "child_pugh_c_contra_or_b_ceiling",
        "hepatic_impairment_label",
        "cholestatic_biliary_accumulation",
        "acute_hepatic_clearance_reduction",
        "malnutrition_sarcopenia_glutathione",
        "enteral_feed_pause_required",
        "tube_do_not_crush",
    }
)

# Symptomatic palliative comfort drugs whose routine organ/NPO/HE flags should not scream `priority`
# during comfort/LET (palliative team titrates to symptom relief).
_PALLIATIVE_COMFORT_ANCHORS: frozenset[str] = frozenset(
    {
        "morphine",
        "fentanyl",
        "hydromorphone",
        "oxycodone",
        "midazolam",
        "lorazepam",
        "haloperidol",
        "ondansetron",
        "metoclopramide",
        "dexamethasone",
        "furosemide",
        "scopolamine",
        "scopolamine butylbromide",
        "hyoscine butylbromide",
        "salbutamol",
    }
)

# Acute symptomatic lethal DDI keywords preserved as `priority` even under `comfort_palliative_let`
_ACUTE_COMFORT_DDI_KEYWORDS: tuple[str, ...] = (
    "serotonin",
    "serotoninérgic",
    "serotoninergic",
    "torsad",
    "qt ",
    "qtc",
    "arritm",
    "arrhythm",
    "depresión respiratoria",
    "depresion respiratoria",
    "respiratory depression",
    "sobre-sedación",
    "sobresedación",
    "sedación extrema",
    "coma",
    "convuls",
    "seizure",
    "hemorragia",
    "sangrado grave",
    "sangrado mayor",
    "major bleeding",
    "anafilax",
    "anaphylax",
    "hiperkalemia grave",
    "hyperkalemia",
    "hipoglucemia grave",
    "hipoglucemia severa",
    "severe hypoglycemia",
    "ergotism",
    "hipertensiva",
    "crisis hipertensiva",
    "mao",
    "imao",
    "delirio agudo",
    "delirium",
)

_HIGH_ALERT_COMFORT_DUP_INNS: frozenset[str] = frozenset(
    {
        "morphine",
        "fentanyl",
        "hydromorphone",
        "oxycodone",
        "tramadol",
        "methadone",
        "codeine",
        "buprenorphine",
        "midazolam",
        "lorazepam",
        "diazepam",
        "clonazepam",
        "alprazolam",
        "haloperidol",
        "quetiapine",
        "olanzapine",
        "risperidone",
        "insulin",
        "warfarin",
        "enoxaparin",
        "heparin",
        "apixaban",
        "rivaroxaban",
        "dabigatran",
        "digoxin",
        "amiodarone",
        "lithium",
    }
)

_SEV_RANK_NUM: dict[str, int] = {
    "info": 0,
    "minor": 1,
    "moderate": 2,
    "major": 3,
    "critical": 4,
}


def is_acute_lethal_comfort_ddi(inter: InteractionFinding) -> bool:
    """Return True if an interaction poses an immediate symptomatic/lethal hazard even in comfort/LET care."""
    if inter.spacing_solvable:
        return False
    if inter.severity != "major" and inter.actionability_tier != "avoid_modify":
        return False
    # Intentional titrated palliative comfort sedation (single opioid + single benzodiazepine) is governed by
    # the palliative/ICU comfort protocol and should not scream priority in LET unless serotonin/TdP/bleeding.
    inv_set = {d.strip().lower() for d in (inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en]) if d}
    palliative_sedation_set = {"morphine", "fentanyl", "hydromorphone", "oxycodone", "midazolam", "lorazepam"}
    blob = " ".join(
        [
            inter.title_es or "",
            inter.clinical_detail_es or "",
            inter.patient_summary_es or "",
            inter.mechanism_type or "",
            " ".join(inter.shared_pathways or []),
        ]
    ).lower()
    if (
        len(inv_set) == 2
        and inv_set.issubset(palliative_sedation_set)
        and not any(k in blob for k in ("serotonin", "torsad", "qt ", "qtc", "arritm", "arrhythm", "hemorragia", "anafilax"))
    ):
        return False
    if any(kw in blob for kw in _ACUTE_COMFORT_DDI_KEYWORDS):
        return True
    # Any non-intentional contraindicated / avoid_modify pharmacodynamic toxicity stack remains priority
    if inter.actionability_tier == "avoid_modify" and not inter.is_often_intentional and inter.mechanism_type == "PD":
        return True
    return False


def is_acute_lethal_comfort_duplicate(dup: DuplicateIngredientAlert) -> bool:
    """Return True if a duplicate alert involves high-alert opioids/sedatives/anticoagulants/insulin."""
    inns = {i.strip().lower() for i in (dup.involved_inns_en or []) if i}
    if dup.inn_en:
        inns.add(dup.inn_en.strip().lower())
    return bool(inns & _HIGH_ALERT_COMFORT_DUP_INNS) or (dup.severity == "major" and "opioid" in (dup.title_es or "").lower())


def _rollup_status_simple(findings: list[HospitalSafetyFinding], triggers: list[str], is_hosp: bool) -> HospitalAxisStatus:
    active = [f for f in findings if not f.attenuated_by_care_goal]
    if any(f.severity == "critical" for f in active):
        return "critical"
    if any(f.severity == "major" for f in active):
        return "caution"
    if any(f.severity == "moderate" for f in active):
        return "monitor"
    if triggers or is_hosp:
        return "clear"
    return "not_triggered"


def apply_care_goal_palliative_filter(
    assessment: HospitalSafetyAssessment | None,
    profile: PatientProfileInput,
    lang: SupportedLang = "es",
) -> HospitalSafetyAssessment | None:
    """Attenuate preventive/long-term/NPO alerts when `care_goal == 'comfort_palliative_let'`."""
    if assessment is None or profile.care_goal != "comfort_palliative_let":
        return assessment

    attenuated_cnt = 0
    updated_findings: list[HospitalSafetyFinding] = []
    for f in assessment.findings:
        inn = (f.drug_inn_en or "").strip().lower()
        involved_en = {i.strip().lower() for i in (f.involved_drugs_en or []) if i}
        if inn:
            involved_en.add(inn)
        all_comfort_drugs = bool(involved_en) and involved_en.issubset(_PALLIATIVE_COMFORT_ANCHORS)
        # Attenuate preventive/chronic/NPO mechanisms OR organ/NPO/HE flags on explicit comfort anchors
        # (non-comfort hepatic_encephalopathy_load remains ACTIVE to prevent acute iatrogenic delirium!)
        should_attenuate = (
            f.mechanism_code in _PALLIATIVE_ATTENUABLE_MECHANISMS
            or (inn in _PALLIATIVE_COMFORT_ANCHORS and f.axis in ("nutritional_route", "renal", "hepatic"))
            or (all_comfort_drugs and f.axis in ("nutritional_route", "renal", "hepatic"))
        )
        if should_attenuate and f.severity != "info":
            attenuated_cnt += 1
            updated_findings.append(
                f.model_copy(
                    update={
                        "severity": "info",
                        "attenuated_by_care_goal": True,
                    }
                )
            )
        else:
            updated_findings.append(f)

    active_findings = [f for f in updated_findings if not f.attenuated_by_care_goal]

    # Recalculate EVERY field on axis_cards (status, counts, headline, affected_drugs, key_monitoring)
    new_cards = []
    for card in assessment.axis_cards:
        af = [f for f in updated_findings if f.axis == card.axis]
        af_active = [f for f in af if not f.attenuated_by_care_goal]
        crit_c = sum(1 for f in af_active if f.severity == "critical")
        maj_c = sum(1 for f in af_active if f.severity == "major")
        mod_c = sum(1 for f in af_active if f.severity == "moderate")
        att_c = sum(1 for f in af if f.attenuated_by_care_goal)
        st = _rollup_status_simple(af, card.active_triggers, profile.is_hospital_setting)
        affected_drugs = list(
            dict.fromkeys(
                d
                for f in af_active
                for d in (f.involved_drugs_es or ([f.drug_inn_es] if f.drug_inn_es else []))
                if d
            )
        )[:8]
        key_mon = list(
            dict.fromkeys(cue for f in af_active for cue in (f.monitoring_cues_es or []) if cue)
        )[:5]
        if crit_c or maj_c:
            card_headline = (
                f"{crit_c} alerta(s) crítica(s) y {maj_c} mayor(es) sintomática(s) activa(s) en {card.axis_label_es}."
                if lang == "es"
                else f"{crit_c} critical and {maj_c} major active symptomatic alert(s) in {card.axis_label_es}."
            )
        elif mod_c:
            card_headline = (
                f"{mod_c} alerta(s) moderada(s) activa(s) en {card.axis_label_es}."
                if lang == "es"
                else f"{mod_c} moderate active alert(s) in {card.axis_label_es}."
            )
        elif att_c > 0:
            card_headline = (
                f"Sin alertas sintomáticas activas en {card.axis_label_es} ({att_c} preventiva(s) atenuada(s) por Confort/LET)."
                if lang == "es"
                else f"No active symptomatic alerts in {card.axis_label_es} ({att_c} preventive attenuated under Comfort/LET)."
            )
        else:
            card_headline = (
                f"Sin alertas activas en {card.axis_label_es}."
                if lang == "es"
                else f"No active alerts in {card.axis_label_es}."
            )
        new_cards.append(
            card.model_copy(
                update={
                    "status": st,
                    "critical_count": crit_c,
                    "major_count": maj_c,
                    "moderate_count": mod_c,
                    "headline_es": card_headline,
                    "affected_drugs_es": affected_drugs,
                    "key_monitoring_es": key_mon,
                }
            )
        )

    crit_total = sum(1 for f in active_findings if f.severity == "critical")
    maj_total = sum(1 for f in active_findings if f.severity == "major")
    mod_total = sum(1 for f in active_findings if f.severity == "moderate")
    overall_st = _rollup_status_simple(
        updated_findings,
        [t for c in new_cards for t in c.active_triggers],
        profile.is_hospital_setting,
    )

    # Recalculate monitoring cues & NPO/SNG pills strictly from NON-attenuated findings
    active_priority_cues = list(
        dict.fromkeys(
            cue
            for f in active_findings
            if f.severity in ("critical", "major")
            for cue in (f.monitoring_cues_es or [])
            if cue
        )
    )[:10]
    active_npo_drugs = list(
        dict.fromkeys(
            d
            for f in active_findings
            if f.mechanism_code in ("npo_never_stop_bridge", "npo_antidiabetic_hold", "npo_glp1_aspiration")
            for d in (f.involved_drugs_es or ([f.drug_inn_es] if f.drug_inn_es else []))
            if d
        )
    )
    active_dnc_drugs = list(
        dict.fromkeys(
            d
            for f in active_findings
            if f.mechanism_code == "tube_do_not_crush"
            for d in (f.involved_drugs_es or ([f.drug_inn_es] if f.drug_inn_es else []))
            if d
        )
    )

    if lang == "pt":
        banner = (
            f"Modo Conforto / Limitação de Esforço Terapêutico (LET): {attenuated_cnt} alerta(s) preventivo(s) "
            "ou de longo prazo/NPO foram atenuado(s) para priorizar controle sintomático e toxicidade imediata "
            "(referência No-SaMD; prevalece sempre o critério da equipe paliativa/UTI)."
        )
        clin_headline = (
            f"Avaliação Conforto/LET ({len(active_findings)} ativa(s) sintomática(s) · "
            f"{attenuated_cnt} preventiva(s) atenuada(s)): {crit_total} crítica(s), {maj_total} maior(es)."
        )
        pat_headline = (
            f"Foco em conforto e controle de sintomas: {crit_total + maj_total} ponto(s) sintomático(s) ativo(s) "
            f"({attenuated_cnt} alerta(s) preventivo(s) de longo prazo atenuado(s))."
        )
    elif lang == "en":
        banner = (
            f"Comfort / End-of-Life (LET) Care Goal: attenuated {attenuated_cnt} long-term/preventive/NPO alert(s) "
            "to focus exclusively on immediate symptom comfort and acute toxicity (No-SaMD reference)."
        )
        clin_headline = (
            f"Comfort/LET Assessment ({len(active_findings)} active symptomatic · "
            f"{attenuated_cnt} preventive attenuated): {crit_total} critical, {maj_total} major."
        )
        pat_headline = (
            f"Comfort-focused review: {crit_total + maj_total} active symptomatic safety item(s) "
            f"({attenuated_cnt} preventive long-term alert(s) attenuated)."
        )
    else:
        banner = (
            f"Modo Confort / Limitación de Esfuerzo Terapéutico (LET): se atenuaron {attenuated_cnt} alerta(s) preventiva(s) "
            "o de largo plazo/NPO para priorizar exclusivamente control sintomático y toxicidad inmediata "
            "(referencia No-SaMD; prevalece siempre el criterio del equipo paliativo/UCI)."
        )
        clin_headline = (
            f"Evaluación Confort/LET ({len(active_findings)} activa(s) sintomática(s) · "
            f"{attenuated_cnt} preventiva(s) atenuada(s)): {crit_total} crítica(s), {maj_total} mayor(es)."
        )
        pat_headline = (
            f"Enfoque en confort y alivio sintomático: {crit_total + maj_total} alerta(s) sintomática(s) activa(s) "
            f"({attenuated_cnt} alerta(s) preventiva(s) de largo plazo atenuada(s))."
        )

    return assessment.model_copy(
        update={
            "care_goal": "comfort_palliative_let",
            "care_goal_banner_es": banner,
            "attenuated_findings_count": attenuated_cnt,
            "overall_status": overall_st,
            "total_findings": len(active_findings),
            "critical_count": crit_total,
            "major_count": maj_total,
            "moderate_count": mod_total,
            "axis_cards": new_cards,
            "findings": updated_findings,
            "priority_monitoring_cues_es": active_priority_cues,
            "npo_or_route_bridge_drugs_es": active_npo_drugs,
            "do_not_crush_drugs_es": active_dnc_drugs,
            "summary_headline_clinical_es": clin_headline,
            "summary_headline_patient_es": pat_headline,
        }
    )


def _resolve_held_constituents(
    raw_med: str,
    country_iso2: str = "CL",
) -> list[tuple[str | None, str]]:
    """Expand a held home medication (monotherapy, multi-drug string, OR FDC combo like Janumet/Xigduo) into INNs."""
    cleaned = raw_med.strip()
    if not cleaned:
        return []
    parts = split_multi_drug_input(cleaned) or [cleaned]
    resolved: list[tuple[str | None, str]] = []
    seen: set[str] = set()
    for part in parts:
        p = part.strip()
        if not p:
            continue
        combo = find_local_combo(p)
        if not combo and "(" in p:
            combo = find_local_combo(p.split("(", 1)[0].strip())
        if combo:
            for c_inn in combo.ingredients_en:
                if c_inn in seen:
                    continue
                seen.add(c_inn)
                entry = DRUG_BY_INN_EN.get(c_inn)
                disp = entry.inn_es.split(" (")[0].strip() if entry else c_inn.capitalize()
                resolved.append((c_inn, f"{combo.brand_display} ({disp})"))
            continue
        match = find_local_drug(p, country_iso2=country_iso2)
        entry = match[0] if match else None
        if entry:
            if entry.inn_en not in seen:
                seen.add(entry.inn_en)
                resolved.append((entry.inn_en, entry.inn_es.split(" (")[0].strip()))
        else:
            key = p.lower()
            if key not in seen:
                seen.add(key)
                resolved.append((None, p))
    return resolved


def _evaluate_held_pillar_item(
    raw_med: str,
    profile: PatientProfileInput,
    *,
    resolved_inn: str | None = None,
    display_override: str | None = None,
    was_aki_or_npo_previously: bool = False,
) -> HeldPillarRestartItem:
    """Classify one paused chronic home medication (or expanded FDC constituent) against current acute barriers (SADMANS)."""
    if resolved_inn is not None or display_override is not None:
        inn = resolved_inn
        disp = display_override or raw_med.strip()
    else:
        match = find_local_drug(raw_med, country_iso2=profile.country_iso2)
        entry = match[0] if match else None
        inn = entry.inn_en if entry else None
        disp = entry.inn_es.split(" (")[0].strip() if entry else raw_med.strip()
    met = set(profile.metabolic_flags or [])
    nutr = set(profile.nutritional_flags or [])

    barriers: list[str] = []
    if profile.renal_context == "aki_unstable":
        barriers.append("LRA inestable activa")
    if "npo_fasting" in nutr:
        barriers.append("Ayuno / NPO activo")

    pillar_group = "Terapia crónica pausada"
    prereqs = ["Confirmar tolerancia oral / vía adecuada", "Revisar evolución hemodinámica y paraclínicos"]
    guidance = (
        f"Reevaluar con el equipo clínico si persiste indicación crónica de {disp} y cuándo reanudar de forma segura."
    )
    citation = "Conciliación Terapéutica al Alta · OMS Medication Safety in Transitions of Care"

    if inn in RAAS_BLOCKERS or inn == "sacubitril/valsartan":
        pillar_group = "Bloqueador SRAA / ARNI (SADMANS · pilar modificador de mortalidad)"
        if "hyperkalemia" in met:
            barriers.append("Hiperkalemia activa (K+ >5,0 mEq/L)")
        prereqs = ["Creatinina/TFGe estabilizada", "Potasio sérico <5,0 mEq/L", "Presión arterial estable sin vasopresores"]
        guidance = (
            f"{disp} suele pausarse temporalmente en LRA/hipotensión; una vez resueltas las barreras agudas, "
            "las guías ESC/KDIGO recomiendan valorar su reintroducción gradual para no perder protección cardiovascular/renal."
        )
        citation = "KDIGO AKI/CKD 2024 · ESC Heart Failure 2023 · Regla SADMANS"
    elif inn in SGLT2_INHIBITORS:
        pillar_group = "Inhibidor SGLT2 (SADMANS · protección cardiorrenal)"
        if "metabolic_acidosis" in met or "hyperglycemia_dka" in met:
            barriers.append("Acidosis metabólica / riesgo de CAD euglucémica activo")
        prereqs = ["Resolución de ayuno/NPO y cetosis/acidosis", "Volemia y función renal estabilizadas"]
        guidance = (
            f"{disp} se pausa por riesgo de CAD euglucémica en ayuno/sepsis/LRA; al recuperar vía oral y estabilidad "
            "metabólica, valorar su reinicio en piso o al alta."
        )
        citation = "ADA Standards 2026 · KDIGO 2024 · FDA SGLT2i Safety · Regla SADMANS"
    elif inn == "metformin":
        pillar_group = "Metformina (SADMANS)"
        if "metabolic_acidosis" in met:
            barriers.append("Acidosis metabólica / riesgo de acidosis láctica")
        if profile.renal_status == "severe_ckd" or profile.is_dialysis_or_crrt:
            barriers.append("ERC grave (TFGe <30 mL/min) o diálisis — contraindicada")
        prereqs = ["TFGe estable ≥30 mL/min/1,73 m²", "Sin hipoperfusión ni acidosis láctica", "Tolerancia vía oral"]
        guidance = (
            "Valorar reinicio de Metformina únicamente si la TFGe se estabilizó ≥30 mL/min (ajuste a 50 % si TFGe 30–44) "
            "y sin riesgo de acidosis."
        )
        citation = "ADA 2026 · KDIGO 2024 · FDA SPL · Regla SADMANS"
    elif inn in K_SPARING_AGENTS or inn in _THIAZIDE_AND_LOOP_DIURETICS:
        pillar_group = "Diurético / ARM (SADMANS)"
        if inn in K_SPARING_AGENTS and "hyperkalemia" in met:
            barriers.append("Hiperkalemia activa (K+ >5,0 mEq/L)")
        if inn in _THIAZIDE_AND_LOOP_DIURETICS and ("hyponatremia" in met or "hypokalemia" in met):
            barriers.append("Alteración hidroelectrolítica activa (Na+/K+)")
        prereqs = ["Electrolitos (K+, Na+) y volemia en rango objetivo", "Creatinina estable"]
        guidance = (
            f"Valorar reintroducción escalonada de {disp} con control de K+/Na+ y peso/volemia tras superar la fase aguda."
        )
        citation = "ESC HF 2023 · EASL Ascites · KDIGO AKI · Regla SADMANS"
    elif inn in SULFONYLUREAS:
        pillar_group = "Sulfonilurea (SADMANS · alto riesgo hipoglucemia)"
        if "hypoglycemia_risk" in met:
            barriers.append("Riesgo de hipoglucemia activo")
        if profile.renal_status == "severe_ckd":
            barriers.append("ERC grave (evitar sulfonilureas de metabolitos renales)")
        prereqs = ["Ingesta oral regular asegurada", "Evaluar si conviene reemplazar por alternativa sin hipoglucemia"]
        guidance = (
            f"Antes de reiniciar {disp}, confirmar ingesta oral estable y valorar con el médico si existen opciones "
            "más seguras según función renal y edad."
        )
        citation = "ADA 2026 · Regla SADMANS"
    elif inn in (DOACS | {"warfarin", "acenocoumarol", "phenprocoumon"}):
        pillar_group = "Anticoagulante oral ancla (riesgo trombótico si se omite al alta)"
        if inn == "dabigatran" and (profile.renal_status == "severe_ckd" or profile.is_dialysis_or_crrt):
            barriers.append("ERC grave/diálisis (dabigatrán contraindicado)")
        prereqs = ["Hemostasia estable sin sangrado activo", "Confirmar puente desde HBPM/HNF sin duplicidad ni brecha"]
        guidance = (
            f"Verificar transición coordinada hacia {disp} (o anticoagulante compatible con función renal/hepática) "
            "antes del egreso para prevenir eventos tromboembólicos."
        )
        citation = "ASH VTE · ESC FA 2024 · CHEST Perioperative"
    elif inn in SYSTEMIC_BETA_BLOCKERS:
        pillar_group = "Betabloqueador crónico (IC-FEr / FA / HTA portal)"
        prereqs = ["Estabilidad hemodinámica sin vasopresores ni bradicardia", "Reintroducción gradual para evitar rebote"]
        guidance = (
            f"Valorar reintroducción progresiva de {disp} una vez superada la inestabilidad hemodinámica o el episodio agudo."
        )
        citation = "ESC HF 2023 · Baveno VII"
    elif inn in SYSTEMIC_NSAIDS:
        pillar_group = "AINE sistémico (SADMANS — revisar si NO debe reiniciarse)"
        if profile.renal_status in ("moderate_ckd", "severe_ckd") or profile.hepatic_child_pugh in ("child_b", "child_c"):
            barriers.append("ERC o hepatopatía moderada-grave (preferir evitar reinicio de AINE)")
        prereqs = ["Confirmar si persiste necesidad analgésica", "Valorar alternativa no nefrotóxica"]
        guidance = f"En la mayoría de pacientes pos-LRA/UCI conviene evitar reiniciar {disp} y conciliar analgesia segura."
        citation = "KDIGO AKI/CKD 2024 · Regla SADMANS"
    elif inn in ("lithium", "methotrexate", "valproic acid", "levothyroxine"):
        pillar_group = "Fármaco crónico de margen estrecho / especialista"
        prereqs = ["Niveles/función orgánica de control", "Conciliación directa con especialidad tratante"]
        guidance = (
            f"Coordinar con el especialista el momento, dosis y control de laboratorio para reanudar o sustituir {disp}."
        )
        citation = "Conciliación Hospitalaria · FDA SPL"

    readiness = "defer_acute_barrier_active" if barriers else "ready_for_clinician_review"
    if was_aki_or_npo_previously and not barriers:
        prereqs = ["Resolución confirmada de LRA/ayuno previo frente a la ronda anterior"] + prereqs
    return HeldPillarRestartItem(
        medication_input=raw_med,
        inn_en=inn,
        display_es=disp,
        pillar_group_es=pillar_group,
        restart_readiness=readiness,
        blocking_barriers_es=barriers,
        review_guidance_es=guidance,
        prerequisite_checks_es=prereqs,
        source_citation_es=citation,
    )


def collect_canonical_round_alerts(
    *,
    interactions: list[InteractionFinding],
    duplicate_alerts: list[DuplicateIngredientAlert],
    allergy_alerts: list[AllergyAlert],
    hospital_safety: HospitalSafetyAssessment | None,
    drug_summaries: list[DrugVigilanceSummary],
    profile: PatientProfileInput,
) -> dict[str, tuple[str, str]]:
    """Build the single canonical 5-family alert catalog `{alert_id: (severity, title_es)}` shared by Round 1 & Round N."""
    current_alerts: dict[str, tuple[str, str]] = {}
    if hospital_safety:
        for f in hospital_safety.findings:
            if f.attenuated_by_care_goal:
                continue
            current_alerts[f.finding_id] = (f.severity, f.title_es)
    for inter in interactions:
        if profile.care_goal == "comfort_palliative_let" and not is_acute_lethal_comfort_ddi(inter):
            continue
        if inter.finding_id:
            aid = inter.finding_id
        else:
            inv = sorted(set(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en]))
            aid = f"ddi:{'+'.join(inv)}" if len(inv) >= 3 else f"ddi:{min(inter.drug_a_en, inter.drug_b_en)}:{max(inter.drug_a_en, inter.drug_b_en)}"
        current_alerts[aid] = (inter.severity, inter.title_es)
    for dup in duplicate_alerts:
        if profile.care_goal == "comfort_palliative_let" and not is_acute_lethal_comfort_duplicate(dup):
            continue
        inns_sorted = sorted(d.lower() for d in (dup.involved_inns_en or ([dup.inn_en] if dup.inn_en else [])))
        aid = f"dup:{'+'.join(inns_sorted)}"
        current_alerts[aid] = (dup.severity or "major", (dup.title_es or dup.clinical_detail_es or "Duplicidad terapéutica")[:120])
    for alg in allergy_alerts:
        aid = f"allergy:{alg.drug_inn_en}:{alg.tag}"
        current_alerts[aid] = (alg.severity, alg.label_es)
    for ds in drug_summaries:
        if ds.actionability_tier == "avoid_modify" and profile.care_goal != "comfort_palliative_let":
            aid = f"avoid:{ds.drug.inn_en}"
            current_alerts.setdefault(aid, ("major", f"{ds.drug.inn_es}: vigilancia prioritaria (Tier 1)"))
    return current_alerts


def build_longitudinal_round_delta(
    *,
    previous_ctx: PreviousRoundContextInput | None,
    active_drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    duplicate_alerts: list[DuplicateIngredientAlert],
    allergy_alerts: list[AllergyAlert],
    hospital_safety: HospitalSafetyAssessment | None,
    drug_summaries: list[DrugVigilanceSummary],
    profile: PatientProfileInput,
    lang: SupportedLang = "es",
) -> LongitudinalRoundDelta | None:
    """Compute stateless shift-to-shift `finding_delta` and SADMANS restart checklist (0% PHI)."""
    if previous_ctx is None:
        return None

    # 1. Build canonical current alert catalog `{alert_id: (severity, title_es)}`
    current_alerts = collect_canonical_round_alerts(
        interactions=interactions,
        duplicate_alerts=duplicate_alerts,
        allergy_alerts=allergy_alerts,
        hospital_safety=hospital_safety,
        drug_summaries=drug_summaries,
        profile=profile,
    )

    prev_ids = set(previous_ctx.previous_alert_ids or [])
    prev_sevs = previous_ctx.previous_alert_severities or {}

    new_ids: list[str] = []
    escalated_ids: list[str] = []
    persistent_ids: list[str] = []
    new_titles: list[str] = []
    escalated_titles: list[str] = []

    for aid, (sev, title) in current_alerts.items():
        if aid not in prev_ids:
            new_ids.append(aid)
            new_titles.append(title)
        else:
            prev_rank = _SEV_RANK_NUM.get((prev_sevs.get(aid) or "").lower(), -1)
            curr_rank = _SEV_RANK_NUM.get(sev.lower(), 0)
            if prev_rank >= 0 and curr_rank > prev_rank:
                escalated_ids.append(aid)
                escalated_titles.append(title)
            else:
                persistent_ids.append(aid)

    resolved_ids = sorted(prev_ids - set(current_alerts.keys()))
    total_curr = len(current_alerts)
    fatigue_red = round(100.0 * len(persistent_ids) / max(1, total_curr), 1) if total_curr > 0 else 0.0

    # 2. SADMANS / Held-Pillar Restart Checklist (expands FDC combos like Janumet/Xigduo & skips resumed INNs!)
    active_inns = {d.inn_en for d in active_drugs if d.resolved}
    restart_items: list[HeldPillarRestartItem] = []
    seen_constituent_keys: set[str] = set()
    for raw_m in previous_ctx.held_home_medications or []:
        if not raw_m or not raw_m.strip():
            continue
        constituents = _resolve_held_constituents(raw_m, country_iso2=profile.country_iso2)
        for c_inn, c_disp in constituents:
            if c_inn and c_inn in active_inns:
                continue  # Constituent already resumed!
            ckey = c_inn or c_disp.strip().lower()
            if ckey in seen_constituent_keys:
                continue
            seen_constituent_keys.add(ckey)
            restart_items.append(
                _evaluate_held_pillar_item(
                    raw_m,
                    profile,
                    resolved_inn=c_inn,
                    display_override=c_disp,
                    was_aki_or_npo_previously=bool(previous_ctx.was_aki_or_npo_previously),
                )
            )

    ready_cnt = sum(1 for r in restart_items if r.restart_readiness == "ready_for_clinician_review")
    round_lbl = (previous_ctx.previous_round_label or "Ronda previa").strip()
    if lang == "en":
        headline = (
            f"Comparison vs. {round_lbl}: {len(new_ids)} NEW, {len(escalated_ids)} ESCALATED, "
            f"{len(resolved_ids)} RESOLVED and {len(persistent_ids)} persistent alert(s) "
            f"({fatigue_red:.0f} % repeated noise separable)"
            + (f" · {ready_cnt} held pillar(s) ready for restart review." if ready_cnt > 0 else ".")
        )
    elif lang == "pt":
        headline = (
            f"Comparativo vs. {round_lbl}: {len(new_ids)} NOVA(s), {len(escalated_ids)} ESCALADA(s), "
            f"{len(resolved_ids)} RESOLVIDA(s) e {len(persistent_ids)} persistente(s) "
            f"({fatigue_red:.0f} % de ruído repetido separável)"
            + (f" · {ready_cnt} pilar(es) pausado(s) pronto(s) para revisar reinício." if ready_cnt > 0 else ".")
        )
    else:
        headline = (
            f"Comparativa vs. {round_lbl}: {len(new_ids)} alerta(s) NUEVA(s), {len(escalated_ids)} ESCALADA(s), "
            f"{len(resolved_ids)} RESUELTA(s) y {len(persistent_ids)} persistente(s) sin cambio "
            f"({fatigue_red:.0f} % de ruido repetido separable)"
            + (f" · {ready_cnt} pilar(es) pausado(s) listo(s) para revisar reinicio." if ready_cnt > 0 else ".")
        )

    return LongitudinalRoundDelta(
        previous_round_label=round_lbl,
        total_current_alerts=total_curr,
        new_alert_ids=new_ids,
        escalated_alert_ids=escalated_ids,
        persistent_alert_ids=persistent_ids,
        resolved_alert_ids=resolved_ids,
        current_alert_ids=list(current_alerts.keys()),
        current_alert_severities={aid: sev for aid, (sev, _) in current_alerts.items()},
        new_alert_titles_es=new_titles[:12],
        escalated_alert_titles_es=escalated_titles[:12],
        fatigue_reduction_pct=fatigue_red,
        headline_es=headline,
        held_pillar_restart_checklist=restart_items,
    )
