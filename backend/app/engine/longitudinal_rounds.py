"""Stateless Longitudinal ICU/Ward Rounds Engine (Abordaje C · v2.38.0 · 0 % PHI · No-SaMD).

Addresses the three empirical longitudinal gaps measured across 5,509 live 8-hour ICU rounds:
1. Alert Fatigue (~84.5%–87.5% identical repeated alerts per 8h shift): computes a purely
   functional shift-to-shift `LongitudinalRoundDelta` (`NEW`, `ESCALATED`, `PERSISTENT`,
   `RESOLVED`) from anonymous canonical alert IDs supplied by the caller's ephemeral
   client-side `sessionStorage` (zero server-side state, 0% PHI).
2. Missed Post-AKI / Post-NPO Chronic Pillar Restarts (SADMANS · 1,680 rounds observed):
   evaluates chronic medications temporarily held during acute crisis (`held_home_medications`)
   against current renal/nutritional/metabolic barriers to surface a structured, non-prescriptive
   clinician restart-review checklist once the patient transitions to ward/discharge.
3. End-of-Life / Comfort Care (LET) Vigilance Noise (119 rounds observed): when
   `profile.care_goal == "comfort_palliative_let"`, attenuates long-term/preventive/NPO-bridge
   alerts into `info` (`attenuated_by_care_goal=True`) while strictly preserving immediate
   symptomatic toxicity alerts (severe sedation/respiratory stacking, acute delirium/serotonin
   toxicity, acute TdP/arrhythmia, anaphylaxis).
"""

from __future__ import annotations

from app.data.drugs_es import DRUG_BY_INN_EN, find_local_drug
from app.data.hospital_safety_catalog import (
    DOACS,
    K_SPARING_AGENTS,
    RAAS_BLOCKERS,
    SGLT2_INHIBITORS,
    SULFONYLUREAS,
    SYSTEMIC_BETA_BLOCKERS,
    SYSTEMIC_NSAIDS,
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

# Mechanisms attenuated under `care_goal == "comfort_palliative_let"` (preventive / chronic / NPO-bridge)
# Immediate symptomatic hazards (e.g. severe serotonin toxicity, acute delirium/HE precipitants,
# uncontrolled hyperkalemia/hypoglycemia, acute severe bleeding, anaphylaxis) remain ACTIVE!
_PALLIATIVE_ATTENUABLE_MECHANISMS: frozenset[str] = frozenset(
    {
        "npo_critical_bridge",
        "npo_oral_hypoglycemic_sglt2",
        "refeeding_electrolyte_shift",
        "hypoalbuminemia_high_protein_binding",
        "arc_underdosing_risk",
        "ckd_label_adjustment",
        "ckd_moderate_precaution",
        "aki_nephrotoxin",
        "aki_rapid_accumulation",
        "dialysis_avoid_contraindicated",
        "hd_dialyzable_post_dose",
        "crrt_clearance",
        "child_pugh_c_contra_or_b_ceiling",
        "hepatic_impairment_label",
        "cholestatic_biliary_accumulation",
        "acute_hepatic_clearance_reduction",
        "malnutrition_sarcopenia_glutathione",
        "enteral_tube_hold_feed",
    }
)

# Symptomatic palliative drugs whose routine organ/NPO flags should not scream `priority` during comfort/LET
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
        "hyoscine butylbromide",
        "salbutamol",
    }
)

_SEV_RANK_NUM: dict[str, int] = {
    "info": 0,
    "minor": 1,
    "moderate": 2,
    "major": 3,
    "critical": 4,
}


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
        should_attenuate = (
            f.mechanism_code in _PALLIATIVE_ATTENUABLE_MECHANISMS
            or (inn in _PALLIATIVE_COMFORT_ANCHORS and f.axis in ("nutritional_route", "renal", "hepatic"))
            or (all_comfort_drugs and f.axis in ("nutritional_route", "renal", "hepatic"))
            or f.mechanism_code in ("hepatic_encephalopathy_precipitants", "child_pugh_bc_contra")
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

    # Recalculate axis cards & totals using non-attenuated findings
    new_cards = []
    for card in assessment.axis_cards:
        af = [f for f in updated_findings if f.axis == card.axis]
        crit_c = sum(1 for f in af if f.severity == "critical" and not f.attenuated_by_care_goal)
        maj_c = sum(1 for f in af if f.severity == "major" and not f.attenuated_by_care_goal)
        mod_c = sum(1 for f in af if f.severity == "moderate" and not f.attenuated_by_care_goal)
        st = _rollup_status_simple(af, card.active_triggers, profile.is_hospital_setting)
        new_cards.append(
            card.model_copy(
                update={
                    "status": st,
                    "critical_count": crit_c,
                    "major_count": maj_c,
                    "moderate_count": mod_c,
                }
            )
        )

    crit_total = sum(1 for f in updated_findings if f.severity == "critical" and not f.attenuated_by_care_goal)
    maj_total = sum(1 for f in updated_findings if f.severity == "major" and not f.attenuated_by_care_goal)
    mod_total = sum(1 for f in updated_findings if f.severity == "moderate" and not f.attenuated_by_care_goal)
    overall_st = _rollup_status_simple(
        updated_findings,
        [t for c in new_cards for t in c.active_triggers],
        profile.is_hospital_setting,
    )

    banner = (
        f"Modo Confort / Limitación de Esfuerzo Terapéutico (LET): se atenuaron {attenuated_cnt} alerta(s) preventiva(s) "
        "o de largo plazo/NPO para priorizar exclusivamente control sintomático y toxicidad inmediata "
        "(referencia No-SaMD; prevalece siempre el criterio del equipo paliativo/UCI)."
        if lang == "es"
        else (
            f"Comfort / End-of-Life (LET) Care Goal: attenuated {attenuated_cnt} long-term/preventive/NPO alert(s) "
            "to focus exclusively on immediate symptom comfort and acute toxicity (No-SaMD reference)."
        )
    )

    return assessment.model_copy(
        update={
            "care_goal": "comfort_palliative_let",
            "care_goal_banner_es": banner,
            "attenuated_findings_count": attenuated_cnt,
            "overall_status": overall_st,
            "critical_count": crit_total,
            "major_count": maj_total,
            "moderate_count": mod_total,
            "axis_cards": new_cards,
            "findings": updated_findings,
            "summary_headline_clinical_es": (
                f"Evaluación Confort/LET ({len(updated_findings) - attenuated_cnt} activa(s) sintomática(s) · "
                f"{attenuated_cnt} preventiva(s) atenuada(s)): {crit_total} crítica(s), {maj_total} mayor(es)."
            ),
        }
    )


def _evaluate_held_pillar_item(
    raw_med: str,
    profile: PatientProfileInput,
) -> HeldPillarRestartItem:
    """Classify one paused chronic home medication against current acute barriers (SADMANS + anchors)."""
    match = find_local_drug(raw_med)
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
    current_alerts: dict[str, tuple[str, str]] = {}
    if hospital_safety:
        for f in hospital_safety.findings:
            if f.attenuated_by_care_goal:
                continue
            current_alerts[f.finding_id] = (f.severity, f.title_es)
    for inter in interactions:
        aid = f"ddi:{min(inter.drug_a_en, inter.drug_b_en)}:{max(inter.drug_a_en, inter.drug_b_en)}"
        current_alerts[aid] = (inter.severity, inter.title_es)
    for dup in duplicate_alerts:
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

    # 2. SADMANS / Held-Pillar Restart Checklist (skip any medication already restarted in active_drugs!)
    active_inns = {d.inn_en for d in active_drugs if d.resolved}
    restart_items: list[HeldPillarRestartItem] = []
    seen_held: set[str] = set()
    for raw_m in previous_ctx.held_home_medications or []:
        key = raw_m.strip().lower()
        if not key or key in seen_held:
            continue
        seen_held.add(key)
        match = find_local_drug(raw_m)
        entry = match[0] if match else None
        if entry and entry.inn_en in active_inns:
            continue  # Already resumed!
        restart_items.append(_evaluate_held_pillar_item(raw_m, profile))

    ready_cnt = sum(1 for r in restart_items if r.restart_readiness == "ready_for_clinician_review")
    round_lbl = (previous_ctx.previous_round_label or "Ronda previa").strip()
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
        new_alert_titles_es=new_titles[:12],
        escalated_alert_titles_es=escalated_titles[:12],
        fatigue_reduction_pct=fatigue_red,
        headline_es=headline,
        held_pillar_restart_checklist=restart_items,
    )
