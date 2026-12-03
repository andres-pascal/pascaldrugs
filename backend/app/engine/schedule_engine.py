"""Deterministic 24h + non-daily schedule engine (v1.0.1 — Preloaded Printable Schedule Optimizer):
- Separates Weekly/Injectable, Single-Dose, PRN (as-needed), and Hold-Until-Confirmed blocked drugs out of the daily pillbox!
- Preloads per-drug frequency, suggested clock times (LATAM/Spain), duration in days, food instructions,
  interaction alerts, and practical recommendations so the printable medication schedule is ready in 1 click.
- Separates Iron & Calcium >=2h (and both >=4h from Levothyroxine).
"""

from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.transversal_meta import get_transversal_meta
from app.schemas import (
    AllergyAlert,
    DailySchedulePlan,
    DuplicateIngredientAlert,
    ExposureAlert,
    InteractionFinding,
    NormalizedDrug,
    PatientFriendlyGuide,
    PatientProfileInput,
    ScheduleSlotGroup,
    ScheduleSlotId,
    ScheduleSlotItem,
)


_SLOT_LABELS: dict[ScheduleSlotId, tuple[str, str, str]] = {
    # slot_id -> (label_es, latam_time, spain_time)
    "hold_confirm": ("En pausa hasta confirmar (NO incluir hoy en el pastillero)", "Confirmar antes", "Confirmar antes"),
    "fasting_early": ("Al despertar (en ayunas, solo agua)", "07:00", "07:30"),
    "before_breakfast": ("30–60 min antes del desayuno", "07:30", "08:00"),
    "with_breakfast": ("Con el desayuno / Mañana", "08:30", "09:00"),
    "midday": ("Mediodía / Almuerzo (separado de ayunas)", "13:00", "14:00"),
    "with_dinner": ("Con la cena / Tarde", "19:30", "21:30"),
    "bedtime": ("Antes de dormir / Noche", "22:00", "23:00"),
    "weekly_fixed": ("1 vez por semana (mismo día fijo)", "Elegir 1 día/sem", "Elegir 1 día/sem"),
    "single_dose": ("Dosis única (toma puntual única)", "Toma única", "Toma única"),
    "prn_as_needed": ("Solo si hay molestia (uso puntual · fuera del pastillero fijo)", "Según necesidad", "Según necesidad"),
}

_FOOD_LABELS_ES: dict[str, str] = {
    "empty_stomach": "En ayunas / estómago vacío solo con agua (esperar 30–60 min antes de comer)",
    "before_meal_30_60m": "30–60 min antes de la comida con un vaso de agua",
    "with_food_required": "Obligatorio con comida para absorberse bien o proteger el estómago",
    "with_food_preferred": "Mejor junto a una comida (reduce ardor o malestar estomacal)",
    "either": "Con o sin comidas (según te resulte más cómodo)",
}

_SLOT_ORDER: list[ScheduleSlotId] = [
    "hold_confirm",
    "fasting_early",
    "before_breakfast",
    "with_breakfast",
    "midday",
    "with_dinner",
    "bedtime",
    "weekly_fixed",
    "single_dose",
    "prn_as_needed",
]

_PPI_INNS = {"omeprazole", "esomeprazole", "lansoprazole", "pantoprazole", "rabeprazole"}
_WEEKLY_INNS = {"alendronate", "methotrexate", "semaglutide", "tirzepatide"}
_STEROID_INNS = {"prednisone", "prednisolone", "dexamethasone", "methylprednisolone", "deflazacort"}

_ANTIBIOTIC_INNS = {
    "amoxicillin", "clavulanic acid", "azithromycin", "clarithromycin", "ciprofloxacin",
    "levofloxacin", "doxycycline", "tetracycline", "metronidazole", "nitrofurantoin",
    "fosfomycin", "sulfamethoxazole", "trimethoprim", "cefadroxil", "cephalexin",
    "clindamycin", "rifampin", "nirmatrelvir/ritonavir",
}
_NSAID_INNS = {
    "ibuprofen", "naproxen", "diclofenac", "ketoprofen", "dexketoprofen", "ketorolac",
    "meloxicam", "celecoxib", "etoricoxib", "nimesulide", "lysine clonixinate",
}

# Typical outpatient dosing cadence (preloaded, always customizable by clinician/patient before printing!)
_Q12H_INNS = {
    "clarithromycin", "ciprofloxacin", "nitrofurantoin", "doxycycline",
    "sulfamethoxazole", "trimethoprim", "apixaban", "dabigatran",
    "nirmatrelvir/ritonavir", "metformin", "carvedilol", "pregabalin",
    "levetiracetam", "valproic acid", "carbamazepine", "naproxen",
    "cefadroxil", "budesonide",
}
_Q8H_INNS = {
    "amoxicillin", "clavulanic acid", "metronidazole", "clindamycin",
    "ibuprofen", "diclofenac", "dexketoprofen", "acetaminophen",
    "metamizole", "tramadol", "gabapentin", "baclofen", "tizanidine",
    "cyclobenzaprine", "ketorolac", "phenazopyridine", "cephalexin",
}
_Q6H_INNS = {"tetracycline", "bismuth subcitrate"}


def _dedup(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        clean = it.strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            out.append(clean)
    return out


def _infer_frequency_and_times(
    drug: NormalizedDrug,
    slot: ScheduleSlotId,
    dinner_style: str,
) -> tuple[str, list[str]]:
    inn = drug.inn_en
    is_es = dinner_style == "spain"

    if slot == "hold_confirm":
        return "En pausa hasta confirmar", ["Confirmar antes"]
    if slot == "weekly_fixed":
        return "1 vez por semana", ["1 día fijo/semana"]
    if slot == "single_dose":
        return "Dosis única", ["Toma única"]
    if slot == "prn_as_needed":
        if inn == "phenazopyridine":
            return "Cada 8 h si hay ardor (máx. 2 días)", ["08:00", "16:00", "00:00"]
        if inn in ("sildenafil", "tadalafil"):
            return "Solo cuando se necesite (máx. 1/día)", ["30–60 min antes"]
        if inn == "salbutamol":
            return "Rescate a demanda (si hay ahogo/silbidos)", ["Según necesidad"]
        return "Solo si hay molestia (PRN)", ["Según necesidad"]

    # Pylera / bismuth quadruple therapy (4x/day after meals & bedtime)
    if drug.source_combo_brand and "Pylera" in drug.source_combo_brand:
        return "4 veces al día (después de comidas y al acostarse)", (
            ["09:00", "14:30", "21:30", "23:30"] if is_es else ["08:30", "13:30", "19:30", "22:30"]
        )
    # H. pylori PPI is typically BID before breakfast & dinner
    if inn in _PPI_INNS and drug.purpose_code == "h_pylori":
        return "Cada 12 h (antes de desayuno y cena)", (["08:00", "21:00"] if is_es else ["07:30", "19:00"])

    if inn in _Q6H_INNS:
        return "Cada 6 horas (según receta)", (["08:00", "14:00", "20:00", "02:00"] if is_es else ["07:00", "13:00", "19:00", "01:00"])
    if inn in _Q8H_INNS and not drug.is_chronic:
        return "Cada 8 horas (según receta)", (["08:00", "16:00", "00:00"] if is_es else ["07:00", "15:00", "23:00"])
    if inn in _Q12H_INNS:
        if inn == "metformin" and drug.is_chronic:
            return "1–2 veces al día con comidas", (["09:00", "21:30"] if is_es else ["08:30", "19:30"])
        return "Cada 12 horas", (["09:00", "21:00"] if is_es else ["08:00", "20:00"])

    _, latam_t, spain_t = _SLOT_LABELS[slot]
    return "1 vez al día", [spain_t if is_es else latam_t]


def _infer_duration(drug: NormalizedDrug, slot: ScheduleSlotId) -> tuple[int | None, str]:
    inn = drug.inn_en
    if slot == "hold_confirm":
        return None, "En pausa · confirmar antes"
    if slot == "single_dose" or inn in ("fosfomycin", "fluconazole"):
        return 1, "1 día (dosis única)"
    if slot == "weekly_fixed":
        return None, "Continuo · 1 vez por semana"
    if inn == "nirmatrelvir/ritonavir":
        return 5, "5 días (completar ciclo)"
    if inn == "azithromycin":
        return 3, "3–5 días (completar ciclo)"
    if inn == "phenazopyridine":
        return 2, "Máx. 2 días (solo alivio urinario)"
    if inn == "ketorolac":
        return 5, "Máx. 5 días (no prolongar)"
    if drug.purpose_code == "h_pylori":
        if drug.source_combo_brand and "Pylera" in drug.source_combo_brand:
            return 10, "10 días (completar ciclo H. pylori)"
        return 14, "14 días (completar ciclo H. pylori)"
    if inn in _ANTIBIOTIC_INNS:
        return 7, "7 días (completar según receta)"
    if inn == "colchicine":
        if drug.is_chronic:
            return None, "3–6 meses (profilaxis gota)"
        return 3, "1–3 días (brote agudo)"
    if inn in _STEROID_INNS and not drug.is_chronic:
        return 5, "5–7 días (ciclo corto / pauta médica)"
    if inn in _NSAID_INNS and not drug.is_chronic:
        return 5, "3–5 días (menor tiempo posible)"
    if slot == "prn_as_needed":
        return 3, "Puntual · máx. 3–5 días sin control"
    if drug.is_chronic or drug.horizon_class == "chronic_maintenance":
        return None, "Uso continuo (crónico)"
    if inn in _PPI_INNS:
        return 28, "4–8 semanas (reevaluar en control)"
    return 7, "7–14 días (confirmar días en receta)"


def _build_drug_interaction_note(
    drug: NormalizedDrug,
    interactions: list[InteractionFinding],
    exposure_alerts: list[ExposureAlert],
) -> str | None:
    parts: list[str] = []
    for inter in interactions:
        inv = set(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
        if drug.inn_en not in inv:
            continue
        if inter.severity in ("major", "moderate"):
            other = inter.drug_b_es if inter.drug_a_en == drug.inn_en else inter.drug_a_es
            tag = "CRUCE MAYOR" if inter.severity == "major" else "Cruce moderado"
            action = "separar horarios" if inter.spacing_solvable else (inter.patient_title_es or inter.title_es)
            parts.append(f"{tag} con {other}: {action}")
            if len(parts) >= 2:
                break
    for ex in exposure_alerts:
        if ex.drug_inn_en == drug.inn_en and ex.severity == "major":
            parts.append(f"Evitar {ex.exposure_label_es}: {ex.practical_advice_es}")
            break
    return " · ".join(parts) if parts else None


def _build_drug_recommendation(
    drug: NormalizedDrug,
    slot: ScheduleSlotId,
    do_not_crush: bool,
    swallowing_note_es: str | None,
    stay_upright_min: int | None,
) -> str | None:
    tips: list[str] = []
    if slot == "hold_confirm":
        return "NO tomar ni poner en el pastillero hasta confirmar hoy con tu médico o farmacéutico."
    if drug.discontinuation_class == "never_stop_abruptly" and drug.is_chronic:
        tips.append("No suspender de golpe sin indicación médica.")
    elif drug.discontinuation_class == "complete_full_course" and drug.inn_en in _ANTIBIOTIC_INNS:
        tips.append("Completar todos los días indicados aunque te sientas mejor.")
    if stay_upright_min:
        tips.append(f"Tomar con vaso lleno de agua y no acostarse durante {stay_upright_min} min.")
    if do_not_crush:
        tips.append(f"No triturar ni partir ({swallowing_note_es or 'recubrimiento especial'}).")
    cat = DRUG_BY_INN_EN.get(drug.inn_en)
    if cat and cat.practical_tips_es and len(tips) < 2:
        tips.append(cat.practical_tips_es[0])
    return " ".join(_dedup(tips)[:2]) if tips else None


def build_daily_schedule(
    drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    profile: PatientProfileInput,
    dinner_style: str = "latam",
    adherence_barriers: list[str] | None = None,
    allergy_alerts: list[AllergyAlert] | None = None,
    duplicate_alerts: list[DuplicateIngredientAlert] | None = None,
    non_rx_high_inns: set[str] | None = None,
    known_pgx_avoid_inns: set[str] | None = None,
    exposure_alerts: list[ExposureAlert] | None = None,
    friendly_guide: PatientFriendlyGuide | None = None,
    sick_day_rules_es: list[str] | None = None,
) -> DailySchedulePlan:
    buckets: dict[ScheduleSlotId, list[ScheduleSlotItem]] = {s: [] for s in _SLOT_ORDER}
    spacing_conflicts: list[str] = []
    pillbox_warnings: list[str] = []
    exp_alerts = exposure_alerts or []

    paused_drugs = [d for d in drugs if d.is_paused_by_md]
    active_drugs = [d for d in drugs if not d.is_paused_by_md]
    for p_drug in paused_drugs:
        pillbox_warnings.append(
            f"{p_drug.inn_es}: marcado como PAUSADO temporalmente por indicación médica (dejar fuera del pastillero activo hoy y confirmar fecha de reanudación)."
        )

    barriers = set(adherence_barriers or [])
    if "swallowing_difficulty" in barriers and active_drugs:
        pillbox_warnings.append(
            "Dificultad para tragar marcada: confirma en la farmacia qué pastillas pueden partirse, disolverse o cambiarse a sobres/jarabe antes de triturarlas."
        )

    # Identify drugs that MUST be held out of today's active pillbox until confirmed!
    major_allergy_inns = {a.drug_inn_en for a in (allergy_alerts or []) if a.severity == "major"}
    contraindicated_hold_inns: set[str] = set()
    for inter in interactions:
        if "contraindicado" in inter.title_es.lower() and inter.severity == "major":
            # Hold the acute/non-chronic/non-Rx culprit (never tell patient to drop chronic cardiac nitrates abruptly!)
            for cand_inn in (inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en]):
                cand_obj = next((d for d in active_drugs if d.inn_en == cand_inn), None)
                if cand_obj and (not cand_obj.is_chronic or cand_obj.prescription_source != "prescribed_md"):
                    contraindicated_hold_inns.add(cand_inn)
            if not contraindicated_hold_inns.intersection(set(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])):
                contraindicated_hold_inns.add(inter.drug_b_en)

    # Detect duplicated PPI class (e.g. chronic Omeprazole + new Esomeprazole) -> hold the redundant one
    ppi_active = [d for d in active_drugs if d.inn_en in _PPI_INNS]
    dup_ppi_hold_inns: set[str] = set()
    if len(ppi_active) >= 2:
        keep_ppi = next((p for p in ppi_active if p.purpose_code == "h_pylori" or not p.is_chronic), ppi_active[0])
        for p in ppi_active:
            if p.inn_en != keep_ppi.inn_en:
                dup_ppi_hold_inns.add(p.inn_en)
        pillbox_warnings.append(
            f"Duplicidad de protectores gástricos ({', '.join(p.inn_es for p in ppi_active)}): dejar solo uno en el pastillero tras confirmar hoy con tu médico o farmacéutico."
        )

    non_rx_hold = set(non_rx_high_inns or set())
    known_pgx_hold = set(known_pgx_avoid_inns or set())
    pediatric_aspirin_hold = {"aspirin"} if profile.age_band == "0-17" else set()
    all_hold_inns = major_allergy_inns | known_pgx_hold | contraindicated_hold_inns | dup_ppi_hold_inns | non_rx_hold | pediatric_aspirin_hold

    inns = {d.inn_en for d in active_drugs if d.inn_en not in all_hold_inns}
    has_mineral_in_list = bool(inns & {"calcium carbonate", "ferrous sulfate", "magnesium", "zinc", "almagate"})
    has_dairy_exposure = "dairy_supplements" in profile.exposures
    has_levothyroxine = "levothyroxine" in inns
    has_iron = "ferrous sulfate" in inns
    has_calcium = "calcium carbonate" in inns
    has_ppi = bool(inns & _PPI_INNS)
    has_alendronate = "alendronate" in inns

    if has_levothyroxine and has_ppi:
        spacing_conflicts.append(
            "Ayunas ordenadas (Levotiroxina + Protector gástrico): toma Levotiroxina al despertar solo con agua, espera 30–60 min y toma el protector gástrico antes del desayuno (o consulta darlo antes de la cena)."
        )
    if has_levothyroxine and has_alendronate:
        spacing_conflicts.append(
            "Día de Alendronato semanal + Levotiroxina: no los tomes en el mismo sorbo; separa al menos 30–60 min o consulta cómo ordenarlos el día del alendronato."
        )
    if has_levothyroxine and (has_mineral_in_list or has_dairy_exposure):
        spacing_conflicts.append(
            "Levotiroxina lejos de calcio, hierro, magnesio, lácteos concentrados, Ensure® o antiácidos (Almax/Mylanta): mantener al menos 4 horas de separación."
        )
    if has_iron and has_calcium:
        spacing_conflicts.append(
            "Hierro separado del Calcio (≥2 horas): el calcio bloquea la absorción del hierro si se toman juntos; aquí ubicamos Hierro al mediodía y Calcio con la cena."
        )

    cation_sensitive = [
        d.inn_es for d in active_drugs
        if d.inn_en not in all_hold_inns
        and (get_transversal_meta(d.inn_en).schedule.separate_cations_h or 0) > 0
        and d.inn_en not in ("levothyroxine", "magnesium", "calcium carbonate", "ferrous sulfate")
    ]
    if cation_sensitive and (has_mineral_in_list or has_dairy_exposure or bool(inns & {"bismuth subsalicylate", "bismuth subcitrate"})):
        spacing_conflicts.append(
            f"Separar al menos 2 horas de lácteos, calcio, hierro, magnesio, Ensure® y antiácidos: {', '.join(cation_sensitive)} (evita que se bloqueen en el estómago)."
        )

    for drug in active_drugs:
        meta = get_transversal_meta(drug.inn_en, drug.therapeutic_class_es)
        sched = meta.schedule
        badges: list[str] = []
        inter_note = _build_drug_interaction_note(drug, interactions, exp_alerts)

        # 1. Safety Hold Isolation (NEVER schedule allergic, contraindicated, duplicate-PPI, pediatric-Reye, or high-risk non-Rx drugs in active slots!)
        if drug.inn_en in all_hold_inns:
            if drug.inn_en in major_allergy_inns:
                badges.append("ALERTA ALERGIA · NO tomar")
            elif drug.inn_en in known_pgx_hold:
                badges.append("ALERTA GENÉTICA (PGx) · Confirmar hoy")
            elif drug.inn_en in pediatric_aspirin_hold:
                badges.append("Evitar en <18 años (Reye)")
            elif drug.inn_en in contraindicated_hold_inns:
                badges.append("Contraindicado · Confirmar antes")
            elif drug.inn_en in dup_ppi_hold_inns:
                badges.append("Duplicidad de protector · Confirmar")
            else:
                badges.append("Sin receta · Confirmar con médico antes")
            freq_lbl, times_lst = _infer_frequency_and_times(drug, "hold_confirm", dinner_style)
            dur_days, dur_lbl = _infer_duration(drug, "hold_confirm")
            buckets["hold_confirm"].append(
                ScheduleSlotItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=drug.inn_en,
                    is_chronic=drug.is_chronic,
                    dose_text=drug.raw_dose_text,
                    food_rule_code="either",
                    food_instruction_es="Mantener fuera del pastillero activo hoy hasta confirmar con tu médico o farmacéutico.",
                    frequency_label_es=freq_lbl,
                    suggested_times_es=times_lst,
                    duration_days_default=dur_days,
                    duration_label_es=dur_lbl,
                    interaction_note_es=inter_note,
                    recommendation_es=_build_drug_recommendation(drug, "hold_confirm", sched.do_not_crush, sched.swallowing_note_es, sched.stay_upright_min),
                    badges_es=badges,
                    do_not_crush=sched.do_not_crush,
                    swallowing_note_es=sched.swallowing_note_es,
                )
            )
            continue

        # 2. Assign proper slot (daily vs weekly vs single-dose vs PRN)
        slot: ScheduleSlotId = (
            sched.preferred_slot if sched.preferred_slot in _SLOT_LABELS else "with_breakfast"
        )  # type: ignore[assignment]

        # Non-daily routing overrides
        if drug.inn_en in _WEEKLY_INNS:
            # Distinguish oral Rybelsus (daily fasting) from injectable weekly Ozempic/Wegovy
            if drug.inn_en == "semaglutide" and "rybelsus" in (drug.input_query or "").lower():
                slot = "fasting_early"
                badges.append("Oral diario en ayunas (máx 120 mL agua)")
            else:
                slot = "weekly_fixed"
                badges.append("1 vez por semana (no diario)")
        elif drug.treatment_stage == "prn_otc" and not drug.is_chronic and slot not in ("single_dose", "weekly_fixed"):
            slot = "prn_as_needed"
            badges.append("Solo si hay molestia")

        # Smart mineral separation: Levothyroxine (07:00) -> Iron (midday) -> Calcium (with_dinner)!
        if drug.inn_en == "calcium carbonate" and (has_iron or has_levothyroxine):
            slot = "with_dinner" if has_iron else "midday"
        elif drug.inn_en == "ferrous sulfate" and has_levothyroxine:
            slot = "midday"

        # If tetracycline is part of Pylera, follow Pylera's after-meal / dinner rhythm clearly
        if drug.source_combo_brand and "Pylera" in drug.source_combo_brand:
            slot = "with_dinner"

        if drug.inn_en in _STEROID_INNS and slot == "with_breakfast":
            badges.append("De mañana con comida (evita insomnio)")
        if drug.inn_en == "fosfomycin":
            badges.append("Por la noche · vejiga y estómago vacíos")
        if sched.do_not_crush:
            badges.append("No triturar")
            pillbox_warnings.append(
                f"{drug.inn_es}: NO triturar ni abrir sin consultar al farmacéutico ({sched.swallowing_note_es or 'cubierta especial'})."
            )
        if sched.stay_upright_min:
            badges.append(f"No acostarse {sched.stay_upright_min} min")
            pillbox_warnings.append(
                f"{drug.inn_es}: dar con un vaso lleno de agua y mantener a la persona sentada o de pie al menos {sched.stay_upright_min} minutos."
            )
        if sched.avoid_bedtime_diuresis:
            badges.append("Dar de mañana (evita levantarse de noche)")
        if sched.separate_cations_h and slot != "prn_as_needed":
            badges.append(f"Separar {sched.separate_cations_h} h de lácteos/calcio/hierro/Ensure®")
        if sched.consistent_time_daily:
            badges.append("Misma hora cada día")

        freq_lbl, times_lst = _infer_frequency_and_times(drug, slot, dinner_style)
        dur_days, dur_lbl = _infer_duration(drug, slot)
        food_code = sched.food_rule if sched.food_rule in _FOOD_LABELS_ES else "either"
        food_inst = _FOOD_LABELS_ES.get(food_code, _FOOD_LABELS_ES["either"])
        if sched.separate_cations_h and slot != "prn_as_needed":
            food_inst = f"{food_inst} · Separar ≥{sched.separate_cations_h} h de lácteos, calcio, hierro o antiácidos."

        buckets[slot].append(
            ScheduleSlotItem(
                drug_inn_es=drug.inn_es,
                drug_inn_en=drug.inn_en,
                is_chronic=drug.is_chronic,
                dose_text=drug.raw_dose_text,
                food_rule_code=food_code,  # type: ignore[arg-type]
                food_instruction_es=food_inst,
                frequency_label_es=freq_lbl,
                suggested_times_es=times_lst,
                duration_days_default=dur_days,
                duration_label_es=dur_lbl,
                interaction_note_es=inter_note,
                recommendation_es=_build_drug_recommendation(drug, slot, sched.do_not_crush, sched.swallowing_note_es, sched.stay_upright_min),
                badges_es=badges,
                do_not_crush=sched.do_not_crush,
                swallowing_note_es=sched.swallowing_note_es,
            )
        )

    # Explicitly bust the caregiver myth: interactions that CANNOT be solved by spacing hours!
    cannot_fix_by_spacing: list[str] = []
    for inter in interactions:
        if not inter.spacing_solvable and inter.severity in ("major", "moderate"):
            line = (
                f"{inter.drug_a_es} + {inter.drug_b_es}: separar las tomas por 2 o más horas NO evita esta interacción "
                f"(ocurre en el hígado o por efecto sumado). Confirmar manejo con médico o farmacéutico."
            )
            if line not in cannot_fix_by_spacing:
                cannot_fix_by_spacing.append(line)

    # Preloaded Printable Interactions Summary (concise, plain Spanish, prioritized)
    preloaded_interactions: list[str] = []
    for dup in (duplicate_alerts or [])[:2]:
        preloaded_interactions.append(f"[DUPLICIDAD] {dup.title_es}: {dup.patient_summary_es}")
    for al in (allergy_alerts or [])[:2]:
        if al.severity == "major":
            preloaded_interactions.append(f"[ALERGIA] {al.drug_inn_es}: {al.patient_summary_es}")
    for inter in interactions:
        if inter.severity in ("major", "moderate"):
            sev_tag = "PRIORITARIA" if inter.severity == "major" else "MODERADA"
            preloaded_interactions.append(
                f"[{sev_tag}] {inter.drug_a_es} + {inter.drug_b_es}: {inter.patient_title_es or inter.title_es} — {inter.management_es}"
            )
    for ex in exp_alerts[:3]:
        sev_tag = "EVITAR" if ex.severity == "major" else "PRECAUCIÓN"
        preloaded_interactions.append(
            f"[{sev_tag} · {ex.exposure_label_es}] {ex.drug_inn_es}: {ex.practical_advice_es}"
        )

    # Preloaded Printable Practical Recommendations (food, alcohol, smoking, sick-days, pediatric/pregnancy, safety)
    preloaded_recommendations: list[str] = []
    if friendly_guide:
        if friendly_guide.pregnancy_banner_es:
            preloaded_recommendations.append(friendly_guide.pregnancy_banner_es)
        if friendly_guide.pediatric_note_es:
            preloaded_recommendations.append(friendly_guide.pediatric_note_es)
        lg = friendly_guide.lifestyle_guidance
        if lg.food.headline_es:
            preloaded_recommendations.append(f"Comidas: {lg.food.headline_es}. {lg.food.general_tip_es}")
        if profile.age_band != "0-17" and lg.alcohol.status in ("avoid", "caution"):
            preloaded_recommendations.append(f"Alcohol: {lg.alcohol.headline_es}. {lg.alcohol.general_tip_es}")
        if profile.age_band != "0-17" and lg.smoking.status == "avoid":
            preloaded_recommendations.append(f"Tabaco: {lg.smoking.headline_es}. {lg.smoking.general_tip_es}")
        for extra in lg.other_daily_notes_es[:2]:
            preloaded_recommendations.append(extra)
    for rule in (sick_day_rules_es or [])[:2]:
        preloaded_recommendations.append(f"Días enfermos (vómitos/diarrea/deshidratación): {rule}")
    for warn in pillbox_warnings[:2]:
        preloaded_recommendations.append(warn)

    slots_out: list[ScheduleSlotGroup] = []
    for slot_id in _SLOT_ORDER:
        if not buckets[slot_id]:
            continue
        label, latam_t, spain_t = _SLOT_LABELS[slot_id]
        slots_out.append(
            ScheduleSlotGroup(
                slot_id=slot_id,
                label_es=label,
                suggested_time_es=spain_t if dinner_style == "spain" else latam_t,
                items=buckets[slot_id],
            )
        )

    return DailySchedulePlan(
        slots=slots_out,
        spacing_conflicts_resolved_es=spacing_conflicts,
        pillbox_warnings_es=pillbox_warnings,
        cannot_fix_by_spacing_es=cannot_fix_by_spacing,
        preloaded_interactions_es=_dedup(preloaded_interactions)[:6],
        preloaded_recommendations_es=_dedup(preloaded_recommendations)[:6],
    )
