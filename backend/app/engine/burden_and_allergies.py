"""Quantitative Anticholinergic & Sedative Burden (ACB / DBI) + Drug Allergy & Excipient Intolerance Checker."""

from __future__ import annotations

from app.schemas import (
    AllergyAlert,
    AnticholinergicBurdenItem,
    AnticholinergicBurdenSummary,
    DrivingSafetySummary,
    DrugPharmacovigilance,
    NormalizedDrug,
    PatientProfileInput,
    PhenoconversionEvent,
)

# Validated Anticholinergic Cognitive Burden (ACB) scale scores (0–3; aligned with Boustani / SEFH anticholinergicscales.es)
ACB_SCORE_BY_INN: dict[str, int] = {
    # Score 3: definite / strong anticholinergic burden
    "amitriptyline": 3,
    "paroxetine": 3,
    "olanzapine": 3,
    "quetiapine": 3,
    "chlorpheniramine": 3,
    "scopolamine butylbromide": 3,
    "pargeverine": 3,
    "oxybutynin": 3,
    "solifenacin": 3,
    "hydroxyzine": 3,
    "cyclobenzaprine": 2,
    # Score 2: moderate
    "carbamazepine": 2,
    # Score 1: mild / cumulative (clinically significant when total >= 3!)
    "alprazolam": 1,
    "diazepam": 1,
    "lorazepam": 1,
    "clonazepam": 1,
    "bromazepam": 1,
    "codeine": 1,
    "tramadol": 1,
    "morphine": 1,
    "oxycodone": 1,
    "fentanyl": 1,
    "tapentadol": 1,
    "loperamide": 1,
    "tizanidine": 1,
    "baclofen": 1,
    "furosemide": 1,
    "digoxin": 1,
    "warfarin": 1,
    "prednisone": 1,
    "prednisolone": 1,
    "methylprednisolone": 1,
    "deflazacort": 1,
    "dexamethasone": 1,
    "atenolol": 1,
    "metoprolol": 1,
    "cetirizine": 1,
    "loratadine": 1,
    "mirtazapine": 1,
    "trazodone": 1,
    "haloperidol": 1,
    "risperidone": 1,
    "paliperidone": 1,
    "aripiprazole": 1,
    "metoclopramide": 1,
    "colchicine": 1,
    "citalopram": 1,
    "escitalopram": 1,
    "fluoxetine": 1,
    "venlafaxine": 1,
}

# Drugs contributing to Sedative Burden (DBI-aligned CNS depressants)
SEDATIVE_BURDEN_INNS: set[str] = {
    "alprazolam", "diazepam", "lorazepam", "clonazepam", "bromazepam",
    "zolpidem", "zopiclone", "codeine", "tramadol", "morphine", "oxycodone",
    "fentanyl", "tapentadol", "amitriptyline", "mirtazapine", "trazodone",
    "quetiapine", "olanzapine", "haloperidol", "risperidone", "paliperidone", "pregabalin", "gabapentin",
    "cyclobenzaprine", "chlorpheniramine", "hydroxyzine", "tizanidine", "baclofen",
    "oxybutynin", "solifenacin",
}


def _apply_v105_burden_expansion() -> None:
    from app.data.vademecum_expansion_v105 import EXTRA_ACB_SCORES_V105, EXTRA_SEDATIVE_INNS_V105

    ACB_SCORE_BY_INN.update(EXTRA_ACB_SCORES_V105)
    SEDATIVE_BURDEN_INNS.update(EXTRA_SEDATIVE_INNS_V105)


def _apply_v110_burden_expansion() -> None:
    from app.data.vademecum_expansion_v110 import EXTRA_ACB_SCORES_V110, EXTRA_SEDATIVE_INNS_V110

    ACB_SCORE_BY_INN.update(EXTRA_ACB_SCORES_V110)
    SEDATIVE_BURDEN_INNS.update(EXTRA_SEDATIVE_INNS_V110)


def _apply_v120_burden_expansion() -> None:
    from app.data.vademecum_expansion_v120 import EXTRA_ACB_SCORES_V120, EXTRA_SEDATIVE_INNS_V120

    ACB_SCORE_BY_INN.update(EXTRA_ACB_SCORES_V120)
    SEDATIVE_BURDEN_INNS.update(EXTRA_SEDATIVE_INNS_V120)


def _apply_v290_burden_expansion() -> None:
    from app.data.pack_v290_catalog_expansion import EXTRA_ACB_SCORES_V290, EXTRA_SEDATIVE_INNS_V290

    ACB_SCORE_BY_INN.update(EXTRA_ACB_SCORES_V290)
    SEDATIVE_BURDEN_INNS.update(EXTRA_SEDATIVE_INNS_V290)


def _apply_v2100_burden_expansion() -> None:
    from app.data.pack_v2100_catalog_expansion import EXTRA_ACB_SCORES_V2100, EXTRA_SEDATIVE_INNS_V2100

    ACB_SCORE_BY_INN.update(EXTRA_ACB_SCORES_V2100)
    SEDATIVE_BURDEN_INNS.update(EXTRA_SEDATIVE_INNS_V2100)


def _apply_v2110_burden_expansion() -> None:
    from app.data.pack_v2110_catalog_expansion import EXTRA_ACB_SCORES_V2110, EXTRA_SEDATIVE_INNS_V2110

    ACB_SCORE_BY_INN.update(EXTRA_ACB_SCORES_V2110)
    SEDATIVE_BURDEN_INNS.update(EXTRA_SEDATIVE_INNS_V2110)


_HYPOGLYCEMIA_DRIVING_INNS = {
    "insulin", "insulin glargine", "insulin lispro", "insulin aspart", "insulin detemir", "insulin degludec",
    "glibenclamide", "glimepiride", "gliclazide", "repaglinide",
}
_ORTHOSTASIS_START_INNS = {
    "tamsulosin", "silodosin", "doxazosin", "prazosin", "terazosin",
    "amlodipine", "nifedipine", "lercanidipine", "losartan", "enalapril", "lisinopril",
    "ramipril", "valsartan", "carvedilol", "bisoprolol", "furosemide", "hydrochlorothiazide",
}


def _apply_registered_waves_burden() -> None:
    from app.data.wave_registry import apply_waves_to_burden

    apply_waves_to_burden(ACB_SCORE_BY_INN, SEDATIVE_BURDEN_INNS, _HYPOGLYCEMIA_DRIVING_INNS)


_apply_v105_burden_expansion()
_apply_v110_burden_expansion()
_apply_v120_burden_expansion()
_apply_v290_burden_expansion()
_apply_v2100_burden_expansion()
_apply_v2110_burden_expansion()
_apply_registered_waves_burden()


def compute_anticholinergic_burden(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
) -> AnticholinergicBurdenSummary:
    items: list[AnticholinergicBurdenItem] = []
    total_acb = 0
    sed_count = 0

    for d in active_drugs:
        acb = ACB_SCORE_BY_INN.get(d.inn_en, 0)
        is_sed = d.inn_en in SEDATIVE_BURDEN_INNS
        if acb > 0 or is_sed:
            total_acb += acb
            if is_sed:
                sed_count += 1
            items.append(
                AnticholinergicBurdenItem(
                    drug_inn_es=d.inn_es,
                    drug_inn_en=d.inn_en,
                    acb_score=acb,
                    is_sedative=is_sed,
                )
            )

    items.sort(key=lambda x: (-x.acb_score, not x.is_sedative, x.drug_inn_es))

    is_older_or_frail = profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult
    is_pediatric = profile.age_band == "0-17"
    if is_pediatric:
        return AnticholinergicBurdenSummary(
            total_acb_score=0,
            sedative_count=sed_count,
            risk_level="low",
            items=[],
            patient_summary_es="La escala anticolinérgica geriátrica (ACB) no aplica en menores de 18 años; revisa las alertas pediátricas específicas.",
            clinical_detail_es="Escala ACB geriátrica (Boustani) omitida en <18 años; revisar contraindicaciones pediátricas por edad y peso.",
        )

    if total_acb >= 3 or (is_older_or_frail and sed_count >= 3):
        risk: str = "high"
    elif total_acb == 2 or sed_count >= 2:
        risk = "moderate"
    else:
        risk = "low"

    sed_label = f"{sed_count} fármaco sedante" if sed_count == 1 else f"{sed_count} fármacos sedantes"
    if risk == "high":
        if is_older_or_frail:
            pat_summary = (
                f"Carga anticolinérgica acumulada ALTA (puntaje ACB = {total_acb}"
                + (f", {sed_label}" if sed_count > 0 else "")
                + "). En mayores de 65 años o fragilidad, un puntaje ≥3 eleva el riesgo de confusión, olvidos, boca seca, estreñimiento, retención de orina y caídas. "
                + "No suspendas ninguno de golpe: consulta con tu médico si existen opciones más livianas."
            )
        else:
            pat_summary = (
                f"Carga anticolinérgica/sedante acumulada elevada (puntaje ACB = {total_acb}"
                + (f", {sed_label}" if sed_count > 0 else "")
                + "). Puede provocar somnolencia diurna, boca seca, visión borrosa o estreñimiento"
                + (" (si tomas doxilamina/Cariban® por indicación obstétrica, vigila el sueño y evita sumar otros sedantes sin receta)." if profile.pregnant and any(d.inn_en == "doxylamine" for d in active_drugs) else " (evita sumar antigripales, antiespasmódicos o somníferos sin receta).")
            )
        clin_detail = (
            f"ACB total = {total_acb} (umbral clínico ≥3, escala Boustani / SEFH anticholinergicscales.es) "
            f"+ {sed_count} fármaco(s) con carga sedante (DBI)."
            + (" Priorizar revisión de deprescripción o sustitución por alternativas de ACB 0 en adulto mayor/frágil." if is_older_or_frail else " Revisar si hay productos OTC prescindibles que sumen sedación o sequedad.")
        )
    elif risk == "moderate":
        pat_summary = (
            f"Carga anticolinérgica/sedante moderada (ACB = {total_acb}"
            + (f", {sed_count} sedantes" if sed_count > 0 else "")
            + "). Evitar sumar antigripales o antiespasmódicos de venta libre sin consultar en farmacia."
        )
        clin_detail = (
            f"ACB total = {total_acb} + {sed_count} sedante(s). Vigilar suma inadvertida con OTC anticolinérgicos (clorfenamina/hioscina/doxilamina)."
        )
    else:
        pat_summary = (
            f"Carga anticolinérgica baja (ACB = {total_acb}). Sin acumulación relevante detectada."
        )
        clin_detail = f"ACB total = {total_acb}; carga sedante = {sed_count}."

    return AnticholinergicBurdenSummary(
        total_acb_score=total_acb,
        sedative_count=sed_count,
        risk_level=risk,  # type: ignore[arg-type]
        items=items,
        patient_summary_es=pat_summary,
        clinical_detail_es=clin_detail,
    )


def compute_driving_safety_summary(
    active_drugs: list[NormalizedDrug],
    pv_by_inn: dict[str, DrugPharmacovigilance | None],
    acb: AnticholinergicBurdenSummary | None,
    phenoconversions: list[PhenoconversionEvent],
    profile: PatientProfileInput,
) -> DrivingSafetySummary | None:
    """Accumulated Driving & Occupational Machinery Precaution Meter (AEMPS/FDA/DRUID · 100% No-SaMD).

    Returns None when risk level is 'low' so regimens without driving impact render 0 extra UI clutter.
    Always skipped for children <12 years.
    """
    is_child_under_12 = profile.age_band == "0-17" and profile.pediatric_sub_band != "12-17"
    if is_child_under_12 or not active_drugs:
        return None

    flagged_drugs: list[str] = []
    factors: list[str] = []
    driving_inns_hit: set[str] = set()

    def _add_drug(label: str) -> None:
        clean = label.split(" (")[0].strip()
        if clean and clean not in flagged_drugs:
            flagged_drugs.append(clean)

    # 1. CIMA / AEMPS official driving warning triangle (43 curated INNs + live CIMA)
    for d in active_drugs:
        pv = pv_by_inn.get(d.inn_en)
        if pv and pv.cima_driving_warning:
            driving_inns_hit.add(d.inn_en)
            _add_drug(d.inn_es)

    if driving_inns_hit:
        factors.append(
            f"{len(driving_inns_hit)} fármaco(s) con pictograma de advertencia para conducción (AEMPS/FDA)"
        )

    # 2. Cumulative sedative / anticholinergic burden (ACB / DBI)
    sed_count = acb.sedative_count if acb else 0
    total_acb = acb.total_acb_score if acb else 0
    if sed_count >= 2:
        factors.append(f"Efecto sedante acumulado ({sed_count} fármacos depresores del SNC)")
    if total_acb >= 3:
        factors.append(f"Carga anticolinérgica elevada (ACB = {total_acb}: puede causar somnolencia o visión borrosa)")

    # 3. Exposures amplifying sedation (alcohol, CBD, sedative herbs)
    exp_set = set(profile.exposures)
    amplifying_exp: list[str] = []
    if "alcohol" in exp_set:
        amplifying_exp.append("alcohol")
    if "cbd" in exp_set:
        amplifying_exp.append("CBD/cannabis")
    if "sedative_herbs" in exp_set:
        amplifying_exp.append("infusiones sedantes")
    if amplifying_exp and (driving_inns_hit or sed_count >= 1):
        factors.append(f"Potenciación por consumo de {', '.join(amplifying_exp)}")

    # 4. CYP phenoconversion prolonging next-day hangover/sedation
    pheno_driving: list[str] = []
    for ph in phenoconversions:
        if ph.clinical_effect == "increased_exposure" and ph.victim_en in driving_inns_hit:
            pheno_driving.append(f"{ph.perpetrator_es} eleva {ph.victim_es}")
    if pheno_driving:
        factors.append(f"Fenoconversión CYP con posible sedación prolongada al día siguiente ({'; '.join(pheno_driving[:2])})")

    # 5. Non-sedating driving risks: hypoglycemia & first-dose orthostatic dizziness
    hypo_hits = [d for d in active_drugs if d.inn_en in _HYPOGLYCEMIA_DRIVING_INNS]
    if hypo_hits:
        for d in hypo_hits:
            _add_drug(d.inn_es)
        factors.append("Riesgo de hipoglucemia al volante (insulina/sulfonilurea: llevar carbohidrato rápido)")

    ortho_start_hits = [
        d for d in active_drugs
        if d.inn_en in _ORTHOSTASIS_START_INNS and d.treatment_stage in ("to_start", "starting_weeks")
    ]
    if ortho_start_hits and (driving_inns_hit or len(ortho_start_hits) >= 2):
        for d in ortho_start_hits[:2]:
            _add_drug(d.inn_es)
        factors.append("Inicio reciente de fármaco hipotensor/alfabloqueador (posible mareo ortostático inicial)")

    # Determine accumulated precaution level
    if (
        len(driving_inns_hit) >= 2
        or sed_count >= 2
        or (driving_inns_hit and bool(amplifying_exp))
        or bool(pheno_driving)
        or (driving_inns_hit and total_acb >= 3)
    ):
        level: str = "high"
    elif driving_inns_hit or total_acb >= 3 or bool(hypo_hits):
        level = "moderate"
    else:
        return None

    drugs_txt = ", ".join(flagged_drugs[:4]) + ("…" if len(flagged_drugs) > 4 else "")
    safer_note: str | None = None
    if driving_inns_hit & {"chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "hydroxyzine", "doxylamine"}:
        safer_note = (
            "Si conduces o trabajas con maquinaria, comenta en farmacia/consulta alternativas antihistamínicas no sedantes "
            "(como bilastina, fexofenadina o loratadina)."
        )
    elif driving_inns_hit & {"diazepam", "clonazepam", "alprazolam", "zolpidem", "zopiclone"}:
        safer_note = (
            "Evita conducir si notas somnolencia matinal o reflejos lentos (especialmente al inicio o tras subir dosis); "
            "nunca mezcles con alcohol ni suspendas el tratamiento bruscamente."
        )
    elif hypo_hits:
        safer_note = (
            "Antes de conducir trayectos largos, verifica tu glucemia si corresponde y lleva siempre azúcar o glucosa rápida a mano."
        )

    if level == "high":
        pat_sum = (
            f"Precaución ALTA para conducir o manejar maquinaria ({drugs_txt}): hay efecto acumulado de somnolencia, "
            "reflejos más lentos o potenciación entre medicamentos/hábitos. Evita conducir si notas sueño o mareo y consúltalo con tu médico o farmacéutico."
        )
        cg_sum = (
            f"Precaución ALTA al volante o en actividades de riesgo ({drugs_txt}): vigila somnolencia diurna, mareo al ponerse de pie o lentitud de reacción."
        )
        clin_det = (
            f"Nivel orientativo ALTO de afectación a la conducción/maquinaria (AEMPS/FDA/DRUID). "
            f"Fármacos implicados: {drugs_txt}. Factores: {'; '.join(factors)}."
        )
    else:
        pat_sum = (
            f"Precaución MODERADA para conducir o manejar maquinaria ({drugs_txt}): observa cómo te sientes las primeras veces "
            "(sueño, mareo, visión borrosa o bajada de azúcar) antes de conducir o trabajar en altura."
        )
        cg_sum = (
            f"Precaución MODERADA al volante ({drugs_txt}): comprobar buena tolerancia sin somnolencia ni mareo antes de conducir."
        )
        clin_det = (
            f"Nivel orientativo MODERADO de precaución en conducción/maquinaria (AEMPS/FDA/DRUID). "
            f"Fármacos: {drugs_txt}. Factores: {'; '.join(factors)}."
        )

    return DrivingSafetySummary(
        level=level,  # type: ignore[arg-type]
        flagged_drugs_es=flagged_drugs,
        contributing_factors_es=factors,
        patient_summary_es=pat_sum,
        caregiver_summary_es=cg_sum,
        clinical_detail_es=clin_det,
        safer_discussion_es=safer_note,
    )


_PENICILLIN_EXACT = {"amoxicillin", "clavulanic acid"}
_CEPHALOSPORIN_CROSS = {"cefadroxil", "cephalexin"}
_SULFA_ANTIBIOTIC_EXACT = {"sulfamethoxazole", "dapsone", "sulfasalazine", "sulfadiazine"}
_SULFA_NON_ABX = {"furosemide", "hydrochlorothiazide", "gliclazide", "glibenclamide", "celecoxib", "torasemide", "indapamide"}
_NSAID_ASPIRIN_GROUP = {
    "aspirin", "ibuprofen", "naproxen", "diclofenac", "ketorolac", "ketoprofen",
    "dexketoprofen", "meloxicam", "celecoxib", "etoricoxib", "nimesulide",
    "metamizole", "lysine clonixinate", "aceclofenac", "piroxicam",
}
_NSAID_ATC_EXCLUDED = {"glucosamine"}
_MACROLIDE_GROUP = {"clarithromycin", "azithromycin", "erythromycin"}
_FLUOROQUINOLONE_GROUP = {"ciprofloxacin", "levofloxacin", "moxifloxacin"}
_OPIOID_GROUP = {"tramadol", "codeine", "morphine", "oxycodone", "fentanyl", "tapentadol", "buprenorphine"}
_ACE_INHIBITOR_GROUP = {"enalapril", "lisinopril", "ramipril", "captopril", "perindopril"}
_STATIN_GROUP = {"atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "pitavastatin"}
_IODINE_HIGH_CONTENT = {"amiodarone"}


def _has_atc_prefix(d: NormalizedDrug, prefixes: tuple[str, ...]) -> bool:
    code = (d.atc_code or "").strip().upper()
    if not code and d.inn_en:
        from app.data.drugs_es import DRUG_BY_INN_EN

        entry = DRUG_BY_INN_EN.get(d.inn_en.strip().lower())
        if entry and entry.atc_code:
            code = entry.atc_code.strip().upper()
    return bool(code) and code.startswith(prefixes)


def evaluate_allergies_and_excipients(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
) -> list[AllergyAlert]:
    alerts: list[AllergyAlert] = []
    allergies = set(profile.allergies)
    excipients = set(profile.excipient_intolerances)

    for d in active_drugs:
        if "penicillin_betalactam" in allergies:
            is_penicillin = d.inn_en in _PENICILLIN_EXACT or _has_atc_prefix(d, ("J01C",))
            is_ceph_or_carb = (
                not is_penicillin
                and (
                    d.inn_en in _CEPHALOSPORIN_CROSS
                    or _has_atc_prefix(d, ("J01DB", "J01DC", "J01DD", "J01DE", "J01DH"))
                )
            )
            if is_penicillin:
                alerts.append(
                    AllergyAlert(
                        alert_kind="drug_allergy",
                        tag="penicillin_betalactam",
                        label_es="Alergia a penicilinas / betalactámicos",
                        drug_inn_es=d.inn_es,
                        drug_inn_en=d.inn_en,
                        severity="major",
                        patient_summary_es=(
                            f"¡ATENCIÓN ALERGIA! Marcaste alergia a penicilinas y {d.inn_es} pertenece directamente a esa familia. "
                            "NO tomar sin confirmar antes con tu médico o farmacéutico una alternativa segura."
                        ),
                        clinical_detail_es=f"Contraindicación directa: {d.inn_es} es betalactámico tipo penicilina en paciente con antecedente de alergia reportada.",
                    )
                )
            elif is_ceph_or_carb:
                alerts.append(
                    AllergyAlert(
                        alert_kind="drug_allergy",
                        tag="penicillin_betalactam",
                        label_es="Posible reactividad cruzada con penicilina (betalactámico relacionado)",
                        drug_inn_es=d.inn_es,
                        drug_inn_en=d.inn_en,
                        severity="moderate",
                        patient_summary_es=(
                            f"{d.inn_es} es un betalactámico (cefalosporina/carbapenémico) emparentado con la penicilina. "
                            "Confirma con tu médico qué tipo de reacción tuviste a la penicilina antes de tomarlo."
                        ),
                        clinical_detail_es=f"Betalactámico relacionado ({d.inn_es}, ATC {d.atc_code or 'J01D'}): evaluar similitud de cadena lateral R1 y severidad de la alergia previa (anafilaxia/SCAR vs rash tardío).",
                    )
                )

        if "sulfonamide" in allergies:
            if d.inn_en in _SULFA_ANTIBIOTIC_EXACT or _has_atc_prefix(d, ("J01E",)):
                alerts.append(
                    AllergyAlert(
                        alert_kind="drug_allergy",
                        tag="sulfonamide",
                        label_es="Alergia a sulfamidas antibióticas",
                        drug_inn_es=d.inn_es,
                        drug_inn_en=d.inn_en,
                        severity="major",
                        patient_summary_es=(
                            f"¡ATENCIÓN ALERGIA! {d.inn_es} es una sulfamida/sulfona antimicrobiana. "
                            "Confirmar hoy con tu médico una alternativa antes de iniciar."
                        ),
                        clinical_detail_es=f"Sulfamida arilamina ({d.inn_es}) contraindicada en alergia documentada a sulfonamidas antibióticas.",
                    )
                )
            elif d.inn_en in _SULFA_NON_ABX:
                alerts.append(
                    AllergyAlert(
                        alert_kind="drug_allergy",
                        tag="sulfonamide",
                        label_es="Nota sobre sulfonamida no antibiótica (reactividad cruzada muy rara)",
                        drug_inn_es=d.inn_es,
                        drug_inn_en=d.inn_en,
                        severity="minor",
                        patient_summary_es=(
                            f"{d.inn_es} contiene un grupo sulfonamida no antibiótico: la alergia cruzada con sulfas antibióticas es muy infrecuente, "
                            "pero conviene mencionarlo en consulta (especialmente si tuviste una reacción grave en piel)."
                        ),
                        clinical_detail_es=f"Sulfonamida no arilamina ({d.inn_es}): sin reactividad cruzada inmunológica demostrada con antibióticos sulfa salvo antecedente de SCAR.",
                    )
                )

        if "nsaid_aspirin" in allergies and (
            d.inn_en in _NSAID_ASPIRIN_GROUP
            or (_has_atc_prefix(d, ("M01A",)) and d.inn_en not in _NSAID_ATC_EXCLUDED)
        ):
            alerts.append(
                AllergyAlert(
                    alert_kind="drug_allergy",
                    tag="nsaid_aspirin",
                    label_es="Alergia / hipersensibilidad a AINEs o Aspirina",
                    drug_inn_es=d.inn_es,
                    drug_inn_en=d.inn_en,
                    severity="major",
                    patient_summary_es=(
                        f"¡ATENCIÓN ALERGIA A AINEs! {d.inn_es} pertenece al grupo de antiinflamatorios/analgésicos relacionados con aspirina "
                        "(riesgo de urticaria, hinchazón o crisis asmática). Confirmar con tu médico antes de tomarlo."
                    ),
                    clinical_detail_es=f"Inhibidor COX ({d.inn_es}) en paciente con hipersensibilidad reportada a AINEs/AAS; valorar paracetamol u opción evaluada por alergología.",
                )
            )

        if "macrolides" in allergies and (d.inn_en in _MACROLIDE_GROUP or _has_atc_prefix(d, ("J01FA",))):
            alerts.append(
                AllergyAlert(
                    alert_kind="drug_allergy",
                    tag="macrolides",
                    label_es="Alergia a macrólidos",
                    drug_inn_es=d.inn_es,
                    drug_inn_en=d.inn_en,
                    severity="major",
                    patient_summary_es=(
                        f"¡ATENCIÓN ALERGIA! Marcaste alergia a macrólidos y {d.inn_es} pertenece directamente a esa familia antibiótica. "
                        "NO tomar sin confirmar hoy una alternativa con tu médico."
                    ),
                    clinical_detail_es=f"Macrólido ({d.inn_es}) contraindicado ante antecedente documentado de alergia a macrólidos.",
                )
            )

        if "fluoroquinolones" in allergies and (d.inn_en in _FLUOROQUINOLONE_GROUP or _has_atc_prefix(d, ("J01MA",))):
            alerts.append(
                AllergyAlert(
                    alert_kind="drug_allergy",
                    tag="fluoroquinolones",
                    label_es="Alergia a fluoroquinolonas",
                    drug_inn_es=d.inn_es,
                    drug_inn_en=d.inn_en,
                    severity="major",
                    patient_summary_es=(
                        f"¡ATENCIÓN ALERGIA! {d.inn_es} es una fluoroquinolona. No tomar sin confirmar hoy un antibiótico alternativo con tu médico."
                    ),
                    clinical_detail_es=f"Fluoroquinolona ({d.inn_es}) en paciente con alergia reportada a quinolonas (posible reactividad cruzada de clase).",
                )
            )

        if "opioids" in allergies and (d.inn_en in _OPIOID_GROUP or _has_atc_prefix(d, ("N02A",))):
            alerts.append(
                AllergyAlert(
                    alert_kind="drug_allergy",
                    tag="opioids",
                    label_es="Alergia o intolerancia grave a opioides",
                    drug_inn_es=d.inn_es,
                    drug_inn_en=d.inn_en,
                    severity="major",
                    patient_summary_es=(
                        f"¡ATENCIÓN! {d.inn_es} es un analgésico opioide y marcaste alergia a este grupo. "
                        "Confirmar con tu médico antes de administrarlo (diferenciar alergia real de picazón/náuseas)."
                    ),
                    clinical_detail_es=f"Opioide ({d.inn_es}) con antecedente reportado de alergia/intolerancia a opioides; verificar clase estructural y gravedad previa.",
                )
            )

        if "ace_inhibitors" in allergies and (d.inn_en in _ACE_INHIBITOR_GROUP or _has_atc_prefix(d, ("C09AA",))):
            alerts.append(
                AllergyAlert(
                    alert_kind="drug_allergy",
                    tag="ace_inhibitors",
                    label_es="Antecedente de angioedema / alergia a IECA",
                    drug_inn_es=d.inn_es,
                    drug_inn_en=d.inn_en,
                    severity="major",
                    patient_summary_es=(
                        f"¡ATENCIÓN! {d.inn_es} pertenece a la familia IECA (enalapril/lisinopril/ramipril). "
                        "Si tuviste hinchazón de labios, lengua o alergia a IECA, está CONTRAINDICADO."
                    ),
                    clinical_detail_es=f"IECA ({d.inn_es}) contraindicado ante antecedente de angioedema o hipersensibilidad a inhibidores de la ECA.",
                )
            )

        if "statins" in allergies and (d.inn_en in _STATIN_GROUP or _has_atc_prefix(d, ("C10AA",))):
            alerts.append(
                AllergyAlert(
                    alert_kind="drug_allergy",
                    tag="statins",
                    label_es="Intolerancia grave / alergia previa a estatinas",
                    drug_inn_es=d.inn_es,
                    drug_inn_en=d.inn_en,
                    severity="moderate",
                    patient_summary_es=(
                        f"{d.inn_es} pertenece a la familia de estatinas y registraste alergia/intolerancia previa. "
                        "Confirmar con tu médico si esta estatina distinta está pautada intencionalmente o requiere alternativa (ej. ezetimiba)."
                    ),
                    clinical_detail_es=f"Estatina ({d.inn_es}) en paciente con antecedente reportado de alergia o miopatía grave previa a estatinas.",
                )
            )

        if "iodine_contrast" in allergies and d.inn_en in _IODINE_HIGH_CONTENT:
            alerts.append(
                AllergyAlert(
                    alert_kind="drug_allergy",
                    tag="iodine_contrast",
                    label_es="Antecedente de alergia a yodo / contraste (alto contenido de yodo en Amiodarona)",
                    drug_inn_es=d.inn_es,
                    drug_inn_en=d.inn_en,
                    severity="moderate",
                    patient_summary_es=(
                        f"{d.inn_es} contiene una alta proporción de yodo en su molécula. Aunque la alergia al contraste yodado rara vez impide su uso, "
                        "debes confirmarlo con tu cardiólogo antes de iniciar."
                    ),
                    clinical_detail_es=f"Amiodarona (~37 % yodo por peso) en paciente con alergia reportada a contraste yodado; confirmar tolerancia con cardiología.",
                )
            )

    if active_drugs and "latex" in allergies:
        alerts.append(
            AllergyAlert(
                alert_kind="excipient_intolerance",
                tag="latex",
                label_es="Alergia al látex (verificar tapones y dispositivos inyectables)",
                drug_inn_es="Envases / dispositivos de administración",
                drug_inn_en="all",
                severity="minor",
                patient_summary_es=(
                    "Confirmar en la farmacia o consulta que los tapones de viales, plumas o jeringas (si usa inyectables) estén certificados libres de látex natural."
                ),
                clinical_detail_es="Alergia al látex registrada: verificar declaración 'libre de látex' en ficha técnica/envase si existen presentaciones parenterales o inhaladas.",
            )
        )

    # Excipient intolerances (mandatory verification on the specific brand box / CIMA prospecto)
    if active_drugs and excipients:
        exc_labels = {
            "lactose": ("Intolerancia a la lactosa", "Muchos comprimidos genéricos y de marca usan lactosa como excipiente. Revisa el apartado de excipientes en el prospecto oficial o pide en la farmacia una marca sin lactosa."),
            "gluten": ("Enfermedad celíaca / sensibilidad al gluten", "Algunos comprimidos contienen almidón de trigo; verifica en el prospecto oficial (CIMA/envase) la declaración 'sin gluten' con tu farmacéutico."),
            "sulfites": ("Alergia / sensibilidad a sulfitos", "Algunos medicamentos orales o inyectables contienen metabisulfito sódico; confirma la composición exacta de tu envase en la farmacia."),
        }
        for tag in sorted(excipients):
            if tag in exc_labels:
                lbl, msg = exc_labels[tag]
                alerts.append(
                    AllergyAlert(
                        alert_kind="excipient_intolerance",
                        tag=tag,
                        label_es=lbl,
                        drug_inn_es=", ".join(d.inn_es for d in active_drugs[:4]),
                        drug_inn_en="excipients",
                        severity="moderate",
                        patient_summary_es=msg,
                        clinical_detail_es=f"Verificación obligatoria de excipientes de declaración obligatoria ({lbl}) en la presentación comercial específica (ficha técnica / CIMA AEMPS).",
                    )
                )

    return alerts
