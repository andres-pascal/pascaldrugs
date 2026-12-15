"""Dual-Lens Vaccine Safety & Schedule Matching Engine (v2.7.0 — No-SaMD, 0% PHI).

Cross-checks active medications, age/pediatric sub-band, pregnancy, renal/hepatic status,
allergies, and local country immunization program against the curated clean-room pack
(`pack_v270_vaccines.py`).
"""

from __future__ import annotations

from app.data.conditions_es import EMERGENCY_NUMBERS_BY_COUNTRY
from app.data.countries import get_country
from app.data.national_portals import get_national_portals
from app.data.pack_v270_vaccines import (
    ALL_LIVE_VACCINE_BLOCK_DRUGS,
    ANTICOAGULANT_DRUGS,
    CARDIAC_SIGNAL_DRUGS,
    DIABETES_SIGNAL_DRUGS,
    HIV_SIGNAL_DRUGS,
    LOCAL_VACCINE_PROGRAMS,
    MTX_TIMING_DRUGS,
    PREVENTIVE_ANTIPYRETIC_DRUGS,
    RESPIRATORY_SIGNAL_DRUGS,
    S1P_OR_BCELL_TIMING_DRUGS,
    SALICYLATE_REYE_DRUGS,
    SYSTEMIC_STEROID_DRUGS,
    VACCINE_ALLERGY_MATRIX,
    VACCINE_CATALOG,
    VACCINE_SIDE_EFFECTS_GUIDE,
    VKA_ANTICOAGULANTS,
    get_local_vaccine_program,
)
from app.schemas import (
    LocalVaccineProgramOverlay,
    NormalizedDrug,
    PatientProfileInput,
    SupportedLang,
    VaccineAllergyItem,
    VaccineCatalogItem,
    VaccineGuidancePayload,
    VaccineSafetyAlert,
    VaccineSideEffectTier,
)

VACCINE_DISCLAIMER_ES = (
    "Orientación bibliográfica educativa (No-SaMD · 0 % PHI): nunca guarda tu carné ni sustituye "
    "la verificación del calendario oficial vigente de tu país ni la evaluación de tu médico o vacunatorio."
)

STAGE_LABELS_ES: dict[str, str] = {
    "0-2": "Lactantes y primera infancia (0–2 años)",
    "3-5": "Preescolares (3–5 años)",
    "6-11": "Escolares (6–11 años)",
    "12-17": "Adolescentes (12–17 años)",
    "0-17": "Infancia y adolescencia (0–17 años)",
    "18-39": "Adultos jóvenes (18–39 años)",
    "40-64": "Adultos (40–64 años)",
    "65-79": "Personas mayores (65–79 años)",
    "80+": "Personas mayores (80+ años)",
}

RISK_LABELS_ES: dict[str, str] = {
    "immunosuppressed": "Inmunosupresión / defensas moduladas por medicamentos",
    "diabetes": "Esquema metabólico / diabetes",
    "ckd": "Función renal reducida (ERC)",
    "hepatic": "Función hepática alterada",
    "respiratory": "Esquema respiratorio (asma / EPOC)",
    "cardiac": "Esquema cardiovascular / insuficiencia cardíaca",
    "hiv": "Terapia antirretroviral (VIH)",
    "older_adult": "Edad ≥65 años",
}

SUPPORTED_VACCINE_COUNTRIES: list[dict[str, str]] = [
    {
        "iso2": spec.country_iso2,
        "name_es": spec.country_name_es,
        "program_es": spec.program_label_es,
    }
    for spec in LOCAL_VACCINE_PROGRAMS.values()
]


def _resolve_stage_codes(profile: PatientProfileInput) -> tuple[list[str], str]:
    """Resolve concrete stage codes matching pack_v270_vaccines.routine_stages."""
    if profile.age_band == "0-17":
        if profile.pediatric_sub_band:
            return [profile.pediatric_sub_band], STAGE_LABELS_ES[profile.pediatric_sub_band]
        return ["0-2", "3-5", "6-11", "12-17"], STAGE_LABELS_ES["0-17"]
    return [profile.age_band], STAGE_LABELS_ES.get(profile.age_band, profile.age_band)


def _drug_matches(active_drugs: list[NormalizedDrug], target_set: frozenset[str]) -> list[NormalizedDrug]:
    matched: list[NormalizedDrug] = []
    seen: set[str] = set()
    for d in active_drugs:
        if d.is_paused_by_md or not d.resolved:
            continue
        key = (d.inn_en or "").strip().lower()
        if key in target_set and key not in seen:
            seen.add(key)
            matched.append(d)
    return matched


def build_vaccine_guidance(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    *,
    country_iso2: str | None = None,
    country_region: str | None = None,
    emergency_number_es: str | None = None,
    adr_portal_name_es: str | None = None,
    adr_portal_url: str | None = None,
    lang: SupportedLang = "es",
) -> VaccineGuidancePayload:
    """Build live Drug × Profile × Country vaccine safety & schedule guidance."""
    iso = (country_iso2 or profile.country_iso2 or "CL").upper()
    country_obj = get_country(iso)
    region = country_region or country_obj.region
    emerg = emergency_number_es or EMERGENCY_NUMBERS_BY_COUNTRY.get(iso, "112 / 911")
    portals = get_national_portals(iso)
    portal_name = adr_portal_name_es or portals.adr_portal_name_es
    portal_url = adr_portal_url or portals.adr_portal_url

    stage_codes, stage_label = _resolve_stage_codes(profile)
    is_pediatric = profile.age_band == "0-17"
    is_older = profile.age_band in ("65-79", "80+")
    is_pregnant = bool(profile.pregnant)

    # 1. Detect live medication & profile signals
    immuno_drugs = _drug_matches(active_drugs, ALL_LIVE_VACCINE_BLOCK_DRUGS)
    steroid_drugs = _drug_matches(active_drugs, SYSTEMIC_STEROID_DRUGS)
    mtx_drugs = _drug_matches(active_drugs, MTX_TIMING_DRUGS)
    s1p_bcell_drugs = _drug_matches(active_drugs, S1P_OR_BCELL_TIMING_DRUGS)
    anticoag_drugs = _drug_matches(active_drugs, ANTICOAGULANT_DRUGS)
    vka_drugs = _drug_matches(active_drugs, VKA_ANTICOAGULANTS)
    salicylate_drugs = _drug_matches(active_drugs, SALICYLATE_REYE_DRUGS)
    antipyretic_drugs = _drug_matches(active_drugs, PREVENTIVE_ANTIPYRETIC_DRUGS)

    diabetes_drugs = _drug_matches(active_drugs, DIABETES_SIGNAL_DRUGS)
    resp_drugs = _drug_matches(active_drugs, RESPIRATORY_SIGNAL_DRUGS)
    cardiac_drugs = _drug_matches(active_drugs, CARDIAC_SIGNAL_DRUGS)
    hiv_drugs = _drug_matches(active_drugs, HIV_SIGNAL_DRUGS)

    inferred_risks: set[str] = set()
    if immuno_drugs:
        inferred_risks.add("immunosuppressed")
    if diabetes_drugs:
        inferred_risks.add("diabetes")
    if profile.renal_status != "normal":
        inferred_risks.add("ckd")
    if profile.hepatic_status != "normal":
        inferred_risks.add("hepatic")
    if resp_drugs:
        inferred_risks.add("respiratory")
    if cardiac_drugs:
        inferred_risks.add("cardiac")
    if hiv_drugs:
        inferred_risks.add("hiv")
    if is_older:
        inferred_risks.add("older_adult")

    inferred_risk_labels = [
        RISK_LABELS_ES[r]
        for r in ("immunosuppressed", "hiv", "ckd", "hepatic", "diabetes", "respiratory", "cardiac", "older_adult")
        if r in inferred_risks
    ]

    # 2. Build live Drug × Vaccine safety alerts
    safety_alerts: list[VaccineSafetyAlert] = []
    questions: list[str] = []

    if immuno_drugs:
        names = [d.inn_es for d in immuno_drugs]
        names_str = ", ".join(names)
        steroid_clause = (
            " (en corticoides sistémicos el bloqueo aplica especialmente a dosis altas/prolongadas, p. ej. ≥20 mg/día de prednisona o equivalente por ≥14 días)"
            if steroid_drugs and len(steroid_drugs) == len(immuno_drugs)
            else ""
        )
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="live_vaccine_contraindicated_immuno",
                severity="priority",
                category="live_vaccine_block",
                trigger_drugs_es=names,
                headline_es=f"EVITAR vacunas vivas atenuadas sin autorización médica ({names_str})",
                patient_message_es=(
                    f"Tomas medicamentos que modulan o bajan las defensas ({names_str}). Por seguridad, "
                    f"NO debes aplicarte vacunas de «virus vivo atenuado» (Triple Vírica/SRP, Varicela, "
                    f"Fiebre Amarilla, Rotavirus o BCG) sin permiso explícito de tu especialista. "
                    f"En cambio, las vacunas inactivadas o recombinantes (Influenza inactivada, Neumococo, "
                    f"COVID-19, dTpa, Hepatitis B y Herpes Zóster recombinante RZV) SÍ son seguras y muy recomendables."
                ),
                clinical_message_es=(
                    f"Terapia inmunosupresora/inmunomoduladora activa ({names_str}){steroid_clause}: "
                    f"contraindicadas vacunas vivas atenuadas (SRP, Varicela, Fiebre Amarilla, BCG, Zóster viva) "
                    f"por riesgo de replicación diseminada. Priorizar vacunas inactivadas/recombinantes "
                    f"(Influenza inactivada, PCV20/PCV15, Herpes Zóster recombinante RZV, HepB, VRS/COVID según edad)."
                ),
                action_es=(
                    "Confirmar siempre el tipo de plataforma antes de pinchar: exigir inactivada o recombinante y consultar "
                    "con tu especialista antes de viajes a zonas de Fiebre Amarilla."
                ),
                evidence_basis_es="ACR 2022 · EULAR · CDC ACIP Altered Immunocompetence · OMS SAGE",
            )
        )
        questions.append(
            f"Con {names_str} en mi tratamiento, ¿qué vacunas inactivadas o recombinantes (Influenza, Neumococo, Herpes Zóster RZV) debo mantener al día?"
        )

    if hiv_drugs and not immuno_drugs:
        hiv_names = [d.inn_es for d in hiv_drugs]
        hiv_names_str = ", ".join(hiv_names[:3])
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="hiv_live_vaccine_cd4_check",
                severity="moderate",
                category="live_vaccine_block",
                trigger_drugs_es=hiv_names,
                headline_es="Terapia antirretroviral (VIH): priorizar vacunas inactivadas y verificar CD4 ≥200 antes de vacunas vivas",
                patient_message_es=(
                    f"Con tu tratamiento antirretroviral ({hiv_names_str}), las vacunas inactivadas o recombinantes "
                    "(Influenza, Neumococo conjugada, Hepatitis B, VPH, COVID-19 y Herpes Zóster recombinante RZV) son seguras y muy recomendables. "
                    "Antes de cualquier vacuna viva (Triple Vírica/SRP, Varicela o Fiebre Amarilla), confirma con tu infectólogo que tu recuento de CD4 sea ≥200 células/µL."
                ),
                clinical_message_es=(
                    f"Esquema TAR activo ({hiv_names_str}): vacunas inactivadas/recombinantes fuertemente recomendadas con independencia del recuento CD4 "
                    "(PCV20/PCV15, HepB con confirmación anti-HBs, Influenza anual, RZV, VPH según edad). "
                    "Vacunas vivas atenuadas (SRP, Varicela, Fiebre Amarilla) contraindicadas si CD4 <200 células/µL o carga viral no suprimida."
                ),
                action_es="Confirmar recuento CD4 reciente antes de vacunas vivas (p. ej. Fiebre Amarilla o SRP) y mantener al día inactivadas/recombinantes.",
                evidence_basis_es="OMS SAGE · CDC ACIP HIV · DHHS HIV/OI Guidelines",
            )
        )
        questions.append(
            "Con mi terapia antirretroviral actual, ¿tengo al día Neumococo, Hepatitis B, Influenza y Herpes Zóster recombinante (RZV), y mi recuento CD4 permite vacunas vivas si viajo?"
        )

    if mtx_drugs:
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="mtx_timing_optimization",
                severity="moderate",
                category="timing_optimization",
                trigger_drugs_es=[d.inn_es for d in mtx_drugs],
                headline_es="Ventana óptima de Metotrexato con vacunas inactivadas (Influenza / COVID-19)",
                patient_message_es=(
                    "NO suspendas el Metotrexato por tu cuenta. Sin embargo, puedes preguntar a tu reumatólogo "
                    "si conviene pausar 1 o 2 tomas semanales justo después de vacunarte contra Influenza o COVID-19 "
                    "cuando tu enfermedad está bien controlada, para mejorar la respuesta de defensas."
                ),
                clinical_message_es=(
                    "Consenso ACR 2022 (recomendación condicional): en pacientes con enfermedad inflamatoria estable, "
                    "valorar mantener Metotrexato en pausa durante 1–2 semanas DESPUÉS de vacunación inactivada contra "
                    "Influenza (y valorar en COVID-19) para optimizar seroconversión; continuar sin pausa en el resto de vacunas."
                ),
                action_es="Confirmar con reumatología/especialista antes de la campaña anual; nunca suspender sin indicación.",
                evidence_basis_es="ACR 2022 Vaccination Guideline · EULAR",
            )
        )

    if s1p_bcell_drugs:
        names = [d.inn_es for d in s1p_bcell_drugs]
        names_str = ", ".join(names)
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="s1p_bcell_timing_window",
                severity="moderate",
                category="timing_optimization",
                trigger_drugs_es=names,
                headline_es=f"Planificación de vacunas con {names_str} (respuesta inmune reducida)",
                patient_message_es=(
                    f"{names_str} puede hacer que algunas vacunas generen menos anticuerpos si se aplican durante el tratamiento. "
                    f"Tu neurólogo o especialista puede coordinar el mejor momento (idealmente antes de iniciar o entre ciclos)."
                ),
                clinical_message_es=(
                    f"Los moduladores S1P y depletores anti-CD20 ({names_str}) atenúan sustancialmente la respuesta humoral "
                    f"y contraindican vacunas vivas. Completar vacunas vivas ≥4 semanas antes de iniciar y vacunas inactivadas "
                    f"≥2 semanas antes o al final del intervalo entre infusiones (anti-CD20)."
                ),
                action_es="Coordinar calendario vacunal con el especialista antes de iniciar o renovar ciclo.",
                evidence_basis_es="FDA SPL · AEMPS CIMA · EULAR / AAN",
            )
        )

    if is_pregnant:
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="pregnancy_vaccine_shield",
                severity="priority",
                category="pregnancy",
                trigger_drugs_es=[],
                headline_es="Embarazo: priorizar dTpa, Influenza inactivada y VRS; EVITAR vacunas vivas",
                patient_message_es=(
                    "Durante el embarazo algunas vacunas inactivadas son claves porque pasan defensas protectoras al bebé "
                    "(dTpa en semanas 27–36, Influenza inactivada en cualquier trimestre y VRS materna en semanas 32–36 según tu país). "
                    "Al contrario, deben EVITARSE las vacunas vivas (Triple Vírica/SRP, Varicela y Fiebre Amarilla) hasta después del parto."
                ),
                clinical_message_es=(
                    "Embarazo activo: indicar dTpa (27–36 sem., o desde sem. 20–28 según programa nacional), Influenza inactivada "
                    "(cualquier trimestre), COVID-19 según campaña vigente y RSVpreF sin adyuvante (32–36 sem. donde aplique). "
                    "Contraindicadas vacunas vivas atenuadas (SRP, Varicela, Fiebre Amarilla)."
                ),
                action_es="Revisar en el control prenatal las semanas exactas del programa nacional y el estado de inmunidad posparto.",
                evidence_basis_es="OMS SAGE · OPS · CDC ACIP Pregnancy · ACOG",
            )
        )
        questions.append(
            "¿En qué semana exacta de mi embarazo debo aplicarme dTpa, Influenza y (si corresponde en mi país) la vacuna contra VRS?"
        )

    if anticoag_drugs:
        names = [d.inn_es for d in anticoag_drugs]
        names_str = ", ".join(names)
        vka_note_patient = (
            " Si tomas warfarina o acenocumarol, conviene haber revisado tu INR recientemente para confirmar que esté en rango."
            if vka_drugs
            else ""
        )
        vka_note_clin = (
            " En antagonistas de vitamina K (warfarina/acenocumarol), verificar INR estable dentro del rango terapéutico reciente."
            if vka_drugs
            else ""
        )
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="anticoagulant_im_pressure",
                severity="moderate",
                category="injection_safety",
                trigger_drugs_es=names,
                headline_es=f"Anticoagulante activo ({names_str}): SÍ puedes vacunarte, con técnica IM segura",
                patient_message_es=(
                    f"Tomar {names_str} NO te impide vacunarte ni exige suspender tu anticoagulante. Solo avisa en el vacunatorio "
                    f"para que usen aguja fina y presiona firme el brazo (sin frotar ni masajear) durante 2 a 5 minutos para evitar moretones.{vka_note_patient}"
                ),
                clinical_message_es=(
                    f"La anticoagulación ({names_str}) NO contraindica la vía intramuscular ni requiere suspender dosis. "
                    f"Administrar en deltoides con aguja fina (23–25G) y compresión firme sin masaje durante ≥2–5 minutos; "
                    f"vigilar hematoma local.{vka_note_clin}"
                ),
                action_es="Avisar al personal del vacunatorio que usas anticoagulante y mantener presión firme sin frotar ≥2–5 min.",
                evidence_basis_es="CDC ACIP General Best Practice · UKHSA Green Book · CAV-AEP",
            )
        )
        questions.append(
            f"Tomo {names_str}: ¿confirman uso de aguja fina y presión firme sin frotar tras la vacuna sin suspender mi dosis?"
        )

    if is_pediatric and salicylate_drugs:
        names = [d.inn_es for d in salicylate_drugs]
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="pediatric_aspirin_varicella_reye",
                severity="priority",
                category="pediatric_safety",
                trigger_drugs_es=names,
                headline_es="Alerta pediátrica: Aspirina + vacuna de Varicela (evitar 6 semanas)",
                patient_message_es=(
                    "En niños y adolescentes (<18 años), los salicilatos (Aspirina) deben evitarse durante las 6 semanas "
                    "posteriores a recibir la vacuna contra la Varicela por el riesgo teórico de síndrome de Reye. "
                    "Si el niño toma aspirina por indicación cardiológica crónica, consultar primero con pediatría."
                ),
                clinical_message_es=(
                    "Contraindicación/precaución mayor en <18 años: evitar salicilatos durante las 6 semanas posteriores a "
                    "vacunación frente a Varicela (riesgo teórico de síndrome de Reye). En terapia antiagregante crónica pediátrica "
                    "(p. ej. Kawasaki), coordinar estrictamente con cardiología/pediatría."
                ),
                action_es="Consultar con pediatría antes de vacunar contra Varicela si el menor recibe aspirina.",
                evidence_basis_es="FDA SPL Varicella · CDC ACIP · CAV-AEP",
            )
        )

    if antipyretic_drugs:
        names = [d.inn_es for d in antipyretic_drugs]
        names_str = ", ".join(names)
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="antipyretic_preventive_myth",
                severity="info",
                category="preventive_myth",
                trigger_drugs_es=names,
                headline_es=f"Dato práctico sobre {names_str}: NO hace falta darlo «antes» de vacunarse",
                patient_message_es=(
                    f"Las guías internacionales desaconsejan tomar {names_str} de forma preventiva ANTES de vacunarse «por si da fiebre», "
                    f"ya que en algunos casos (sobre todo en bebés) puede reducir levemente la respuesta de defensas. "
                    f"Úsalo solo si aparece fiebre o molestia real después (salvo indicación pediátrica específica para MenB en lactantes)."
                ),
                clinical_message_es=(
                    f"OMS SAGE / CDC ACIP / CAV-AEP desaconsejan el uso profiláctico rutinario de antitérmicos ({names_str}) "
                    f"previo a la vacunación por posible atenuación discreta de títulos de anticuerpos; indicar solo manejo sintomático "
                    f"posterior (única excepción habitual: profilaxis en lactantes con vacuna MenB según protocolo local)."
                ),
                action_es="Reservar analgésicos/antitérmicos solo para el alivio posterior si aparece fiebre o dolor.",
                evidence_basis_es="OMS SAGE · CDC ACIP · CAV-AEP",
            )
        )

    if "latex" in profile.allergies:
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="latex_allergy_vaccine_vials",
                severity="moderate",
                category="allergy",
                trigger_drugs_es=[],
                headline_es="Alergia al látex marcada en tu perfil: avisar antes de preparar la vacuna",
                patient_message_es=(
                    "Marcaste alergia al látex. Aunque la mayoría de jeringas actuales no contienen látex, algunos tapones de frascos "
                    "o aplicadores sí pueden tenerlo: avisa siempre al personal del vacunatorio antes de preparar la dosis."
                ),
                clinical_message_es=(
                    "Antecedente de alergia al látex reportado en perfil: verificar en ficha técnica que jeringas, émbolos, "
                    "tapones de viales y guantes sean explícitamente libres de látex natural seco."
                ),
                action_es="Solicitar confirmación «libre de látex» en el vacunatorio.",
                evidence_basis_es="CDC ACIP · FDA SPL · AEMPS CIMA",
            )
        )

    if "penicillin_betalactam" in profile.allergies:
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="penicillin_allergy_vaccine_safe",
                severity="info",
                category="allergy",
                trigger_drugs_es=[],
                headline_es="Tranquilidad sobre tu alergia a penicilinas: las vacunas NO contienen penicilina",
                patient_message_es=(
                    "Tener alergia a penicilina o amoxicilina NO impide recibir ninguna vacuna habitual. "
                    "Las vacunas no llevan betalactámicos (solo algunas virales contienen trazas mínimas de neomicina o polimixina)."
                ),
                clinical_message_es=(
                    "La alergia a betalactámicos marcada en perfil no contraindica ninguna vacuna del calendario rutinario "
                    "(ausencia de penicilinas/cefalosporinas en formulación)."
                ),
                action_es="Seguir el calendario vacunal habitual sin retrasos innecesarios.",
                evidence_basis_es="CDC ACIP · CAV-AEP · UKHSA Green Book",
            )
        )

    # 3. Match & prioritize the 15 curated vaccines for this profile + country
    has_live_block = bool(immuno_drugs) or is_pregnant
    tier_rank = {"avoid_live": 0, "priority": 1, "routine_stage": 2, "optional_travel": 3}
    matched_vaccines: list[VaccineCatalogItem] = []

    for spec in VACCINE_CATALOG:
        reasons: list[str] = []
        stage_hit = any(s in spec.routine_stages for s in stage_codes)
        risk_hits = [r for r in spec.risk_groups if r in inferred_risks]

        # Skip infant-only vaccines for adult/older profiles unless live_attenuated travel/pregnancy alert needs noting
        if spec.vaccine_id in ("hexavalent_infant", "rotavirus_live") and not is_pediatric:
            continue
        if spec.vaccine_id == "rotavirus_live" and profile.pediatric_sub_band in ("3-5", "6-11", "12-17"):
            continue
        if spec.vaccine_id == "hexavalent_infant" and profile.pediatric_sub_band in ("6-11", "12-17"):
            continue

        # Determine relevance tier
        if spec.vaccine_type == "live_attenuated" and has_live_block:
            relevance_tier = "avoid_live"
            if immuno_drugs:
                reasons.append(f"EVITAR sin especialista: tomas {', '.join(d.inn_es for d in immuno_drugs[:2])}")
            if is_pregnant:
                reasons.append("Contraindicada durante el embarazo (vacuna viva)")
        else:
            if is_pregnant and spec.pregnancy_status == "recommended":
                reasons.append("Prioritaria en embarazo")
            if stage_hit:
                reasons.append(f"Calendario habitual para {stage_label}")
            for rh in risk_hits:
                if rh == "older_adult" and stage_hit:
                    continue
                reasons.append(f"Refuerzo por perfil: {RISK_LABELS_ES[rh]}")

            if is_pregnant and spec.pregnancy_status == "recommended":
                relevance_tier = "priority"
            elif risk_hits and spec.vaccine_type == "inactivated_recombinant_mrna":
                relevance_tier = "priority"
            elif stage_hit:
                relevance_tier = "priority" if spec.vaccine_id in ("influenza_inactivated", "pneumococcal_conjugate", "tdap_dtpa", "rsv_maternal_older", "herpes_zoster_rzv", "hexavalent_infant", "hpv_vph") else "routine_stage"
            else:
                relevance_tier = "optional_travel"
                if spec.vaccine_id == "yellow_fever_live":
                    reasons.append("Viajeros o residentes en zonas endémicas (evaluar precauciones ≥60 años y huevo)")
                elif not reasons:
                    reasons.append("Valorar según carné de vacunas, viajes o exposición laboral")

        # Extra pearl for Yellow Fever in ≥60 / 65+
        if spec.vaccine_id == "yellow_fever_live" and is_older:
            reasons.append("Precaución especial en ≥60 años (evaluar riesgo-beneficio en medicina del viajero)")

        local_note = spec.country_notes_es.get(iso)
        matched_vaccines.append(
            VaccineCatalogItem(
                vaccine_id=spec.vaccine_id,
                name_es=spec.name_es,
                short_label_es=spec.short_label_es,
                vaccine_type=spec.vaccine_type,  # type: ignore[arg-type]
                platform_label_es=spec.platform_label_es,
                target_diseases_es=spec.target_diseases_es,
                relevance_tier=relevance_tier,  # type: ignore[arg-type]
                match_reasons_es=reasons,
                pregnancy_status=spec.pregnancy_status,  # type: ignore[arg-type]
                pregnancy_note_es=spec.pregnancy_note_es,
                schedule_summary_es=spec.schedule_summary_es,
                patient_summary_es=spec.patient_summary_es,
                clinical_notes_es=spec.clinical_notes_es,
                allergy_guidance_es=spec.allergy_guidance_es,
                expected_side_effects_es=list(spec.expected_side_effects_es),
                red_flag_side_effects_es=list(spec.red_flag_side_effects_es),
                local_country_note_es=local_note,
                evidence_basis_es=spec.evidence_basis_es,
                official_source_url=spec.official_source_url,
            )
        )

    matched_vaccines.sort(key=lambda v: (tier_rank.get(v.relevance_tier, 9), v.name_es))

    # 4. Allergy matrix with profile highlights
    allergy_items = [
        VaccineAllergyItem(
            allergy_id=a.allergy_id,
            title_es=a.title_es,
            is_myth=a.is_myth,
            matches_user_profile=(
                a.linked_profile_allergy_tag is not None
                and a.linked_profile_allergy_tag in profile.allergies
            ),
            badge_es=a.badge_es,
            summary_patient_es=a.summary_patient_es,
            summary_clinical_es=a.summary_clinical_es,
            affected_vaccines_es=a.affected_vaccines_es,
            action_es=a.action_es,
        )
        for a in VACCINE_ALLERGY_MATRIX
    ]
    # Bubble user-matched allergy cards to the top
    allergy_items.sort(key=lambda x: (0 if x.matches_user_profile else 1))

    # 5. Side effects guide
    side_effects = [
        VaccineSideEffectTier(
            tier=s.tier,  # type: ignore[arg-type]
            title_es=s.title_es,
            timeframe_es=s.timeframe_es,
            items_es=list(s.items_es),
            guidance_patient_es=s.guidance_patient_es,
            guidance_clinical_es=s.guidance_clinical_es,
        )
        for s in VACCINE_SIDE_EFFECTS_GUIDE
    ]

    # 6. Local country program overlay
    local_spec = get_local_vaccine_program(iso, region=region)
    local_program = LocalVaccineProgramOverlay(
        country_iso2=local_spec.country_iso2,
        country_name_es=local_spec.country_name_es,
        authority_name_es=local_spec.authority_name_es,
        program_label_es=local_spec.program_label_es,
        overview_es=local_spec.overview_es,
        highlights_es=list(local_spec.highlights_es),
        official_portal_url=local_spec.official_portal_url,
        last_reviewed_iso=local_spec.last_reviewed_iso,
    )

    # 7. Contextual Resumen summary strip (STRICTLY only when high/moderate real alert triggers!)
    actionable_alerts = [a for a in safety_alerts if a.severity in ("priority", "moderate")]
    has_banner = len(actionable_alerts) > 0
    banner_headline: str | None = None
    banner_detail: str | None = None
    banner_sev: str = "info"
    if actionable_alerts:
        top = sorted(actionable_alerts, key=lambda x: 0 if x.severity == "priority" else 1)[0]
        banner_sev = top.severity
        banner_headline = top.headline_es
        banner_detail = top.patient_message_es

    # 8. Clinic questions
    questions.append(
        f"¿Podríamos revisar mi carné de vacunas frente al calendario oficial ({local_program.program_label_es}) para confirmar si tengo dosis pendientes para mi etapa?"
    )
    if is_older:
        questions.append(
            "Para mi edad (≥65 años), ¿me corresponden este año Influenza de alta dosis/adyuvada, Neumococo conjugada, Herpes Zóster recombinante (RZV) o VRS?"
        )
    if is_pediatric:
        questions.append(
            "¿Qué síntomas leves son esperables en las primeras 24–48 horas tras estas vacunas y qué señales sí requieren volver a consultar?"
        )

    return VaccineGuidancePayload(
        lang=lang,
        disclaimer_es=VACCINE_DISCLAIMER_ES,
        stage_label_es=stage_label,
        inferred_risk_labels_es=inferred_risk_labels,
        has_summary_banner_alert=has_banner,
        summary_banner_headline_es=banner_headline,
        summary_banner_detail_es=banner_detail,
        summary_banner_severity=banner_sev,  # type: ignore[arg-type]
        local_program=local_program,
        supported_countries=SUPPORTED_VACCINE_COUNTRIES,
        safety_alerts=safety_alerts,
        vaccines=matched_vaccines,
        allergy_matrix=allergy_items,
        side_effects_guide=side_effects,
        questions_for_clinic_es=questions[:4],
        emergency_number_es=emerg,
        adr_portal_name_es=portal_name,
        adr_portal_url=portal_url,
    )


def build_standalone_vaccine_catalog(
    *,
    country_iso2: str = "CL",
    age_band: str = "40-64",
    pediatric_sub_band: str | None = None,
    pregnant: bool = False,
    immunosuppressed: bool = False,
    anticoagulated: bool = False,
    latex_allergy: bool = False,
    lang: SupportedLang = "es",
) -> VaccineGuidancePayload:
    """Standalone read-only explorer payload for `/vacunas` and `GET /api/v1/vaccines/catalog`."""
    valid_age = age_band if age_band in ("0-17", "18-39", "40-64", "65-79", "80+") else "40-64"
    valid_ped = (
        pediatric_sub_band
        if valid_age == "0-17" and pediatric_sub_band in ("0-2", "3-5", "6-11", "12-17")
        else None
    )
    allergies = ["latex"] if latex_allergy else []
    profile = PatientProfileInput(
        age_band=valid_age,  # type: ignore[arg-type]
        pediatric_sub_band=valid_ped,  # type: ignore[arg-type]
        country_iso2=(country_iso2 or "CL").upper()[:2],
        pregnant=pregnant,
        allergies=allergies,  # type: ignore[arg-type]
    )

    synthetic_drugs: list[NormalizedDrug] = []
    if immunosuppressed:
        synthetic_drugs.append(
            NormalizedDrug(
                input_query="Metotrexato",
                inn_en="methotrexate",
                inn_es="Metotrexato (ejemplo inmunosupresor)",
                resolved=True,
                therapeutic_class_es="Inmunosupresor / FAME",
                patient_role_es="Modulador de defensas",
            )
        )
    if anticoagulated:
        synthetic_drugs.append(
            NormalizedDrug(
                input_query="Apixabán",
                inn_en="apixaban",
                inn_es="Anticoagulante oral",
                resolved=True,
                therapeutic_class_es="Anticoagulante oral",
                patient_role_es="Anticoagulante",
            )
        )

    return build_vaccine_guidance(
        synthetic_drugs,
        profile,
        country_iso2=profile.country_iso2,
        lang=lang,
    )
