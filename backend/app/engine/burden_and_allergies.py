"""Quantitative Anticholinergic & Sedative Burden (ACB / DBI) + Drug Allergy & Excipient Intolerance Checker."""

from __future__ import annotations

from app.schemas import (
    AllergyAlert,
    AnticholinergicBurdenItem,
    AnticholinergicBurdenSummary,
    NormalizedDrug,
    PatientProfileInput,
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


_apply_v105_burden_expansion()
_apply_v110_burden_expansion()
_apply_v120_burden_expansion()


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


_PENICILLIN_EXACT = {"amoxicillin", "clavulanic acid"}
_CEPHALOSPORIN_CROSS = {"cefadroxil", "cephalexin"}
_SULFA_ANTIBIOTIC_EXACT = {"sulfamethoxazole", "dapsone"}
_SULFA_NON_ABX = {"furosemide", "hydrochlorothiazide", "gliclazide", "glibenclamide", "celecoxib", "torasemide", "indapamide"}
_NSAID_ASPIRIN_GROUP = {
    "aspirin", "ibuprofen", "naproxen", "diclofenac", "ketorolac", "ketoprofen",
    "dexketoprofen", "meloxicam", "celecoxib", "etoricoxib", "nimesulide",
    "metamizole", "lysine clonixinate", "aceclofenac", "piroxicam",
}
_MACROLIDE_GROUP = {"clarithromycin", "azithromycin", "erythromycin"}
_FLUOROQUINOLONE_GROUP = {"ciprofloxacin", "levofloxacin", "moxifloxacin"}
_OPIOID_GROUP = {"tramadol", "codeine", "morphine", "oxycodone", "fentanyl", "tapentadol", "buprenorphine"}
_ACE_INHIBITOR_GROUP = {"enalapril", "lisinopril", "ramipril", "captopril", "perindopril"}
_STATIN_GROUP = {"atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "pitavastatin"}
_IODINE_HIGH_CONTENT = {"amiodarone"}


def evaluate_allergies_and_excipients(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
) -> list[AllergyAlert]:
    alerts: list[AllergyAlert] = []
    allergies = set(profile.allergies)
    excipients = set(profile.excipient_intolerances)

    for d in active_drugs:
        if "penicillin_betalactam" in allergies:
            if d.inn_en in _PENICILLIN_EXACT:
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
            elif d.inn_en in _CEPHALOSPORIN_CROSS:
                alerts.append(
                    AllergyAlert(
                        alert_kind="drug_allergy",
                        tag="penicillin_betalactam",
                        label_es="Posible reactividad cruzada con penicilina (cefalosporina 1.ª gen)",
                        drug_inn_es=d.inn_es,
                        drug_inn_en=d.inn_en,
                        severity="moderate",
                        patient_summary_es=(
                            f"{d.inn_es} es una cefalosporina emparentada con la penicilina (comparte cadena lateral con amoxicilina). "
                            "Confirma con tu médico qué tipo de reacción tuviste a la penicilina antes de tomarla."
                        ),
                        clinical_detail_es=f"Cefalosporina de 1.ª generación ({d.inn_es}) con similitud de cadena lateral R1 respecto a aminopenicilinas; evaluar severidad de alergia previa (anafilaxia vs rash tardío).",
                    )
                )

        if "sulfonamide" in allergies:
            if d.inn_en in _SULFA_ANTIBIOTIC_EXACT:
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

        if "nsaid_aspirin" in allergies and d.inn_en in _NSAID_ASPIRIN_GROUP:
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

        if "macrolides" in allergies and d.inn_en in _MACROLIDE_GROUP:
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

        if "fluoroquinolones" in allergies and d.inn_en in _FLUOROQUINOLONE_GROUP:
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

        if "opioids" in allergies and d.inn_en in _OPIOID_GROUP:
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

        if "ace_inhibitors" in allergies and d.inn_en in _ACE_INHIBITOR_GROUP:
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

        if "statins" in allergies and d.inn_en in _STATIN_GROUP:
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
