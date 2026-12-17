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
from app.i18n.core import normalize_lang
from app.i18n.drug_names import get_drug_display_name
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


def _vtr(lang: SupportedLang, es: str, en: str, pt: str) -> str:
    if lang == "en":
        return en
    if lang == "pt":
        return pt
    return es


VACCINE_DISCLAIMER_ES = (
    "Orientación bibliográfica educativa (No-SaMD · 0 % PHI): nunca guarda tu carné ni sustituye "
    "la verificación del calendario oficial vigente de tu país ni la evaluación de tu médico o vacunatorio."
)

VACCINE_DISCLAIMER_BY_LANG: dict[SupportedLang, str] = {
    "es": VACCINE_DISCLAIMER_ES,
    "en": (
        "Educational bibliographic guidance (Non-SaMD · 0% PHI): never stores your immunization record "
        "and does not replace verifying your country's official immunization schedule or consulting your clinician or vaccine clinic."
    ),
    "pt": (
        "Orientação bibliográfica educativa (Não-SaMD · 0% PHI): nunca armazena sua caderneta nem substitui "
        "a verificação do calendário oficial vigente do seu país nem a avaliação do seu médico ou sala de vacinação."
    ),
}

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

STAGE_LABELS_BY_LANG: dict[SupportedLang, dict[str, str]] = {
    "es": STAGE_LABELS_ES,
    "en": {
        "0-2": "Infants & toddlers (0–2 years)",
        "3-5": "Preschool children (3–5 years)",
        "6-11": "School-age children (6–11 years)",
        "12-17": "Adolescents (12–17 years)",
        "0-17": "Childhood & adolescence (0–17 years)",
        "18-39": "Young adults (18–39 years)",
        "40-64": "Adults (40–64 years)",
        "65-79": "Older adults (65–79 years)",
        "80+": "Older adults (80+ years)",
    },
    "pt": {
        "0-2": "Lactentes e primeira infância (0–2 anos)",
        "3-5": "Pré-escolares (3–5 anos)",
        "6-11": "Escolares (6–11 anos)",
        "12-17": "Adolescentes (12–17 anos)",
        "0-17": "Infância e adolescência (0–17 anos)",
        "18-39": "Adultos jovens (18–39 anos)",
        "40-64": "Adultos (40–64 anos)",
        "65-79": "Idosos (65–79 anos)",
        "80+": "Idosos (80+ anos)",
    },
}

# Strictly non-diagnostic bibliographic medication-group / profile signals (No-SaMD)
RISK_LABELS_ES: dict[str, str] = {
    "immunosuppressed": "Medicación inmunomoduladora o inmunosupresora presente",
    "diabetes": "Fármacos asociados habitualmente a control glucémico",
    "ckd": "Perfil declarado: función renal reducida (ERC)",
    "hepatic": "Perfil declarado: función hepática alterada",
    "respiratory": "Fármacos inhalados o respiratorios presentes",
    "cardiac": "Fármacos de uso cardiovascular presentes",
    "hiv": "Fármacos antirretrovirales presentes en el esquema",
    "older_adult": "Grupo etario ≥65 años",
}

RISK_LABELS_BY_LANG: dict[SupportedLang, dict[str, str]] = {
    "es": RISK_LABELS_ES,
    "en": {
        "immunosuppressed": "Immune-modulating or immunosuppressant medications listed",
        "diabetes": "Glucose-lowering medication class listed",
        "ckd": "Declared profile: reduced kidney function (CKD)",
        "hepatic": "Declared profile: impaired liver function",
        "respiratory": "Inhaled or respiratory medications listed",
        "cardiac": "Cardiovascular medications listed",
        "hiv": "Antiretroviral medications listed in regimen",
        "older_adult": "Age group ≥65 years",
    },
    "pt": {
        "immunosuppressed": "Medicamentos imunomoduladores ou imunossupressores presentes",
        "diabetes": "Classe medicamentosa para controle glicêmico presente",
        "ckd": "Perfil declarado: função renal reduzida (DRC)",
        "hepatic": "Perfil declarado: função hepática alterada",
        "respiratory": "Medicamentos inalatórios ou respiratórios presentes",
        "cardiac": "Medicamentos cardiovasculares presentes",
        "hiv": "Medicamentos antirretrovirais presentes no esquema",
        "older_adult": "Faixa etária ≥65 anos",
    },
}

SUPPORTED_VACCINE_COUNTRIES: list[dict[str, str]] = [
    {
        "iso2": spec.country_iso2,
        "name_es": spec.country_name_es,
        "program_es": spec.program_label_es,
    }
    for spec in LOCAL_VACCINE_PROGRAMS.values()
]


def _resolve_stage_codes(profile: PatientProfileInput, lang: SupportedLang = "es") -> tuple[list[str], str]:
    """Resolve concrete stage codes matching pack_v270_vaccines.routine_stages."""
    labels = STAGE_LABELS_BY_LANG[lang]
    if profile.age_band == "0-17":
        if profile.pediatric_sub_band:
            return [profile.pediatric_sub_band], labels[profile.pediatric_sub_band]
        return ["0-2", "3-5", "6-11", "12-17"], labels["0-17"]
    return [profile.age_band], labels.get(profile.age_band, profile.age_band)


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
    norm_lang = normalize_lang(lang)
    iso = (country_iso2 or profile.country_iso2 or "CL").upper()
    country_obj = get_country(iso)
    region = country_region or country_obj.region
    emerg = emergency_number_es or EMERGENCY_NUMBERS_BY_COUNTRY.get(iso, "112 / 911")
    portals = get_national_portals(iso)
    portal_name = adr_portal_name_es or portals.adr_portal_name_es
    portal_url = adr_portal_url or portals.adr_portal_url

    stage_codes, stage_label = _resolve_stage_codes(profile, norm_lang)
    risk_labels_map = RISK_LABELS_BY_LANG[norm_lang]

    def _dnames(items: list[NormalizedDrug]) -> list[str]:
        return [get_drug_display_name(d.inn_en, d.inn_es, norm_lang) for d in items]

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
        risk_labels_map[r]
        for r in ("immunosuppressed", "hiv", "ckd", "hepatic", "diabetes", "respiratory", "cardiac", "older_adult")
        if r in inferred_risks
    ]

    # 2. Build live Drug × Vaccine safety alerts
    safety_alerts: list[VaccineSafetyAlert] = []
    questions: list[str] = []

    if immuno_drugs:
        names = _dnames(immuno_drugs)
        names_str = ", ".join(names)
        steroid_clause = (
            _vtr(
                norm_lang,
                " (en corticoides sistémicos el bloqueo aplica especialmente a dosis altas/prolongadas, p. ej. ≥20 mg/día de prednisona o equivalente por ≥14 días)",
                " (for systemic corticosteroids this restriction applies particularly to high/prolonged doses, e.g. ≥20 mg/day prednisone equivalent for ≥14 days)",
                " (em corticoides sistêmicos o bloqueio aplica-se especialmente a doses altas/prolongadas, p. ex. ≥20 mg/dia de prednisona ou equivalente por ≥14 dias)",
            )
            if steroid_drugs and len(steroid_drugs) == len(immuno_drugs)
            else ""
        )
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="live_vaccine_contraindicated_immuno",
                severity="priority",
                category="live_vaccine_block",
                trigger_drugs_es=names,
                headline_es=_vtr(
                    norm_lang,
                    f"EVITAR vacunas vivas atenuadas sin autorización médica ({names_str})",
                    f"AVOID live attenuated vaccines without specialist clearance ({names_str})",
                    f"EVITAR vacinas vivas atenuadas sem autorização médica ({names_str})",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        f"Tomas medicamentos que modulan o bajan las defensas ({names_str}). Por seguridad, "
                        f"NO debes aplicarte vacunas de «virus vivo atenuado» (Triple Vírica/SRP, Varicela, "
                        f"Fiebre Amarilla, Rotavirus o BCG) sin permiso explícito de tu especialista. "
                        f"En cambio, las vacunas inactivadas o recombinantes (Influenza inactivada, Neumococo, "
                        f"COVID-19, dTpa, Hepatitis B y Herpes Zóster recombinante RZV) SÍ son seguras y muy recomendables."
                    ),
                    (
                        f"You take immune-modulating medications ({names_str}). For safety, do NOT receive "
                        f"live attenuated vaccines (MMR, Varicella, Yellow Fever, Rotavirus, or BCG) without explicit "
                        f"specialist approval. Inactivated or recombinant vaccines (inactivated Influenza, Pneumococcal, "
                        f"COVID-19, Tdap, Hepatitis B, and recombinant Zoster RZV) ARE safe and strongly encouraged."
                    ),
                    (
                        f"Você usa medicamentos que modulam ou reduzem as defesas ({names_str}). Por segurança, "
                        f"NÃO deve receber vacinas de vírus vivo atenuado (Tríplice Viral, Varicela, Febre Amarela, "
                        f"Rotavírus ou BCG) sem autorização explícita do especialista. Vacinas inativadas ou recombinantes "
                        f"(Influenza inativada, Pneumocócica, COVID-19, dTpa, Hepatite B e Herpes-zóster recombinante RZV) SÃO seguras e recomendadas."
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        f"Terapia inmunosupresora/inmunomoduladora activa ({names_str}){steroid_clause}: "
                        f"contraindicadas vacunas vivas atenuadas (SRP, Varicela, Fiebre Amarilla, BCG, Zóster viva) "
                        f"por riesgo de replicación diseminada. Priorizar vacunas inactivadas/recombinantes "
                        f"(Influenza inactivada, PCV20/PCV15, Herpes Zóster recombinante RZV, HepB, VRS/COVID según edad)."
                    ),
                    (
                        f"Active immunosuppressive/immunomodulatory therapy ({names_str}){steroid_clause}: "
                        f"live attenuated vaccines (MMR, Varicella, Yellow Fever, BCG, live Zoster) are contraindicated "
                        f"due to disseminated replication risk. Prioritize inactivated/recombinant vaccines "
                        f"(inactivated Influenza, PCV20/PCV15, recombinant Zoster RZV, HepB, RSV/COVID by age)."
                    ),
                    (
                        f"Terapia imunossupressora/imunomoduladora ativa ({names_str}){steroid_clause}: "
                        f"vacinas vivas atenuadas (Tríplice Viral, Varicela, Febre Amarela, BCG, Zóster viva) contraindicadas "
                        f"por risco de replicação disseminada. Priorizar inativadas/recombinantes "
                        f"(Influenza inativada, PCV20/PCV15, Herpes-zóster recombinante RZV, HepB, VSR/COVID conforme idade)."
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Confirmar siempre el tipo de plataforma antes de pinchar: exigir inactivada o recombinante y consultar con tu especialista antes de viajes a zonas de Fiebre Amarilla.",
                    "Always verify vaccine platform prior to administration: confirm inactivated or recombinant, and consult your specialist before travel to Yellow Fever zones.",
                    "Confirmar sempre a plataforma antes da aplicação: exigir inativada ou recombinante e consultar o especialista antes de viagens a áreas de Febre Amarela.",
                ),
                evidence_basis_es="ACR 2022 · EULAR · CDC ACIP Altered Immunocompetence · WHO/OMS SAGE",
            )
        )
        questions.append(
            _vtr(
                norm_lang,
                f"Con {names_str} en mi tratamiento, ¿qué vacunas inactivadas o recombinantes (Influenza, Neumococo, Herpes Zóster RZV) debo mantener al día?",
                f"While taking {names_str}, which inactivated or recombinant vaccines (Influenza, Pneumococcal, recombinant Zoster RZV) should I keep up to date?",
                f"Com {names_str} no meu tratamento, quais vacinas inativadas ou recombinantes (Influenza, Pneumocócica, Herpes-zóster RZV) devo manter em dia?",
            )
        )

    if hiv_drugs and not immuno_drugs:
        hiv_names = _dnames(hiv_drugs)
        hiv_names_str = ", ".join(hiv_names[:3])
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="hiv_live_vaccine_cd4_check",
                severity="moderate",
                category="live_vaccine_block",
                trigger_drugs_es=hiv_names,
                headline_es=_vtr(
                    norm_lang,
                    "Terapia antirretroviral (VIH): priorizar vacunas inactivadas y verificar CD4 ≥200 antes de vacunas vivas",
                    "Antiretroviral therapy (HIV): prioritize inactivated vaccines and confirm CD4 ≥200 before live vaccines",
                    "Terapia antirretroviral (HIV): priorizar vacinas inativadas e confirmar CD4 ≥200 antes de vacinas vivas",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        f"Con tu tratamiento antirretroviral ({hiv_names_str}), las vacunas inactivadas o recombinantes "
                        "(Influenza, Neumococo conjugada, Hepatitis B, VPH, COVID-19 y Herpes Zóster recombinante RZV) son seguras y muy recomendables. "
                        "Antes de cualquier vacuna viva (Triple Vírica/SRP, Varicela o Fiebre Amarilla), confirma con tu infectólogo que tu recuento de CD4 sea ≥200 células/µL."
                    ),
                    (
                        f"With your antiretroviral therapy ({hiv_names_str}), inactivated or recombinant vaccines "
                        "(Influenza, conjugate Pneumococcal, Hepatitis B, HPV, COVID-19, and recombinant Zoster RZV) are safe and strongly recommended. "
                        "Before any live vaccine (MMR, Varicella, or Yellow Fever), confirm with your HIV specialist that your CD4 count is ≥200 cells/µL."
                    ),
                    (
                        f"Com sua terapia antirretroviral ({hiv_names_str}), as vacinas inativadas ou recombinantes "
                        "(Influenza, Pneumocócica conjugada, Hepatite B, HPV, COVID-19 e Herpes-zóster recombinante RZV) são seguras e recomendadas. "
                        "Antes de qualquer vacina viva (Tríplice Viral, Varicela ou Febre Amarela), confirme com seu infectologista se o CD4 está ≥200 células/µL."
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        f"Esquema TAR activo ({hiv_names_str}): vacunas inactivadas/recombinantes fuertemente recomendadas con independencia del recuento CD4 "
                        "(PCV20/PCV15, HepB con confirmación anti-HBs, Influenza anual, RZV, VPH según edad). "
                        "Vacunas vivas atenuadas (SRP, Varicela, Fiebre Amarilla) contraindicadas si CD4 <200 células/µL o carga viral no suprimida."
                    ),
                    (
                        f"Active ART regimen ({hiv_names_str}): inactivated/recombinant vaccines strongly recommended regardless of CD4 count "
                        "(PCV20/PCV15, HepB with anti-HBs check, annual Influenza, RZV, HPV by age). "
                        "Live attenuated vaccines (MMR, Varicella, Yellow Fever) contraindicated if CD4 <200 cells/µL or unsuppressed viral load."
                    ),
                    (
                        f"Esquema TARV ativo ({hiv_names_str}): vacinas inativadas/recombinantes fortemente recomendadas independentemente do CD4 "
                        "(PCV20/PCV15, HepB com sorologia anti-HBs, Influenza anual, RZV, HPV conforme idade). "
                        "Vacinas vivas atenuadas contraindicadas se CD4 <200 células/µL ou carga viral detectável."
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Confirmar recuento CD4 reciente antes de vacunas vivas (p. ej. Fiebre Amarilla o SRP) y mantener al día inactivadas/recombinantes.",
                    "Confirm recent CD4 count prior to live vaccines (e.g., Yellow Fever or MMR) and keep inactivated/recombinant vaccines up to date.",
                    "Confirmar contagem recente de CD4 antes de vacinas vivas (p. ex. Febre Amarela ou Tríplice Viral) e manter inativadas/recombinantes em dia.",
                ),
                evidence_basis_es="WHO/OMS SAGE · CDC ACIP HIV · DHHS HIV/OI Guidelines",
            )
        )
        questions.append(
            _vtr(
                norm_lang,
                "Con mi terapia antirretroviral actual, ¿tengo al día Neumococo, Hepatitis B, Influenza y Herpes Zóster recombinante (RZV), y mi recuento CD4 permite vacunas vivas si viajo?",
                "With my current ART regimen, am I up to date on Pneumococcal, Hepatitis B, Influenza, and recombinant Zoster (RZV), and does my CD4 count allow live travel vaccines?",
                "Com minha terapia antirretroviral atual, estou em dia com Pneumocócica, Hepatite B, Influenza e Herpes-zóster recombinante (RZV), e meu CD4 permite vacinas vivas se eu viajar?",
            )
        )

    if mtx_drugs:
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="mtx_timing_optimization",
                severity="moderate",
                category="timing_optimization",
                trigger_drugs_es=_dnames(mtx_drugs),
                headline_es=_vtr(
                    norm_lang,
                    "Ventana óptima de Metotrexato con vacunas inactivadas (Influenza / COVID-19)",
                    "Optimal Methotrexate timing window with inactivated vaccines (Influenza / COVID-19)",
                    "Janela ideal de Metotrexato com vacinas inativadas (Influenza / COVID-19)",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        "NO suspendas el Metotrexato por tu cuenta. Sin embargo, puedes preguntar a tu reumatólogo "
                        "si conviene pausar 1 o 2 tomas semanales justo después de vacunarte contra Influenza o COVID-19 "
                        "cuando tu enfermedad está bien controlada, para mejorar la respuesta de defensas."
                    ),
                    (
                        "Do NOT stop Methotrexate on your own. However, you can ask your rheumatologist whether "
                        "holding 1–2 weekly doses right after Influenza or COVID-19 vaccination is appropriate when your "
                        "condition is stable, to improve antibody response."
                    ),
                    (
                        "NÃO suspenda o Metotrexato por conta própria. Porém, pergunte ao seu reumatologista se convém "
                        "pausar 1 ou 2 doses semanais logo após a vacinação contra Influenza ou COVID-19 quando a doença "
                        "estiver bem controlada, para otimizar a resposta imune."
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        "Consenso ACR 2022 (recomendación condicional): en pacientes con enfermedad inflamatoria estable, "
                        "valorar mantener Metotrexato en pausa durante 1–2 semanas DESPUÉS de vacunación inactivada contra "
                        "Influenza (y valorar en COVID-19) para optimizar seroconversión; continuar sin pausa en el resto de vacunas."
                    ),
                    (
                        "ACR 2022 conditional recommendation: in patients with stable inflammatory disease, consider holding "
                        "Methotrexate for 1–2 weeks AFTER inactivated Influenza vaccination (and consider for COVID-19) to "
                        "improve seroconversion; continue without interruption for other non-live vaccines."
                    ),
                    (
                        "Consenso ACR 2022 (recomendação condicional): em pacientes com doença inflamatória estável, "
                        "avaliar pausa de Metotrexato por 1–2 semanas APÓS vacinação inativada contra Influenza (e avaliar "
                        "em COVID-19) para otimizar soroconversão; manter sem pausa nas demais vacinas."
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Confirmar con reumatología/especialista antes de la campaña anual; nunca suspender sin indicación.",
                    "Confirm with rheumatology/specialist before seasonal vaccination; never hold without medical approval.",
                    "Confirmar com reumatologia/especialista antes da campanha anual; nunca suspender sem orientação médica.",
                ),
                evidence_basis_es="ACR 2022 Vaccination Guideline · EULAR",
            )
        )

    if s1p_bcell_drugs:
        names = _dnames(s1p_bcell_drugs)
        names_str = ", ".join(names)
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="s1p_bcell_timing_window",
                severity="moderate",
                category="timing_optimization",
                trigger_drugs_es=names,
                headline_es=_vtr(
                    norm_lang,
                    f"Planificación de vacunas con {names_str} (respuesta inmune reducida)",
                    f"Vaccine timing planning with {names_str} (attenuated immune response)",
                    f"Planejamento de vacinas com {names_str} (resposta imune reduzida)",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        f"{names_str} puede hacer que algunas vacunas generen menos anticuerpos si se aplican durante el tratamiento. "
                        f"Tu neurólogo o especialista puede coordinar el mejor momento (idealmente antes de iniciar o entre ciclos)."
                    ),
                    (
                        f"{names_str} may lower antibody responses if vaccines are given during treatment. "
                        f"Your neurologist or specialist can coordinate optimal timing (ideally prior to initiation or between cycles)."
                    ),
                    (
                        f"{names_str} pode reduzir a resposta de anticorpos de algumas vacinas aplicadas durante o tratamento. "
                        f"Seu neurologista ou especialista pode coordenar o melhor momento (idealmente antes do início ou entre ciclos)."
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        f"Los moduladores S1P y depletores anti-CD20 ({names_str}) atenúan sustancialmente la respuesta humoral "
                        f"y contraindican vacunas vivas. Completar vacunas vivas ≥4 semanas antes de iniciar y vacunas inactivadas "
                        f"≥2 semanas antes o al final del intervalo entre infusiones (anti-CD20)."
                    ),
                    (
                        f"S1P modulators and anti-CD20 depleting therapies ({names_str}) substantially blunt humoral immunity "
                        f"and contraindicate live vaccines. Complete live vaccines ≥4 weeks before initiation and inactivated "
                        f"vaccines ≥2 weeks prior or toward the end of the infusion cycle (anti-CD20)."
                    ),
                    (
                        f"Moduladores S1P e depletores anti-CD20 ({names_str}) atenuam substancialmente a resposta humoral "
                        f"e contraindicam vacinas vivas. Concluir vacinas vivas ≥4 semanas antes do início e inativadas "
                        f"≥2 semanas antes ou ao final do intervalo entre infusões (anti-CD20)."
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Coordinar calendario vacunal con el especialista antes de iniciar o renovar ciclo.",
                    "Coordinate vaccination schedule with the specialist before initiating or renewing a cycle.",
                    "Coordenar calendário vacinal com o especialista antes de iniciar ou renovar o ciclo.",
                ),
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
                headline_es=_vtr(
                    norm_lang,
                    "Embarazo: priorizar dTpa, Influenza inactivada y VRS; EVITAR vacunas vivas",
                    "Pregnancy: prioritize Tdap, inactivated Influenza & RSV; AVOID live vaccines",
                    "Gravidez: priorizar dTpa, Influenza inativada e VSR; EVITAR vacinas vivas",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        "Durante el embarazo algunas vacunas inactivadas son claves porque pasan defensas protectoras al bebé "
                        "(dTpa en semanas 27–36, Influenza inactivada en cualquier trimestre y VRS materna en semanas 32–36 según tu país). "
                        "Al contrario, deben EVITARSE las vacunas vivas (Triple Vírica/SRP, Varicela y Fiebre Amarilla) hasta después del parto."
                    ),
                    (
                        "During pregnancy, key inactivated vaccines transfer protective antibodies to the newborn "
                        "(Tdap at weeks 27–36, inactivated Influenza in any trimester, and maternal RSV at weeks 32–36 per national schedule). "
                        "Conversely, live vaccines (MMR, Varicella, Yellow Fever) must be AVOIDED until postpartum."
                    ),
                    (
                        "Durante a gravidez algumas vacinas inativadas são essenciais por transferir anticorpos protetores ao bebê "
                        "(dTpa entre semanas 27–36, Influenza inativada em qualquer trimestre e VSR materna conforme o programa nacional). "
                        "Por outro lado, vacinas vivas (Tríplice Viral, Varicela e Febre Amarela) devem ser EVITADAS até o pós-parto."
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        "Embarazo activo: indicar dTpa (27–36 sem., o desde sem. 20–28 según programa nacional), Influenza inactivada "
                        "(cualquier trimestre), COVID-19 según campaña vigente y RSVpreF sin adyuvante (32–36 sem. donde aplique). "
                        "Contraindicadas vacunas vivas atenuadas (SRP, Varicela, Fiebre Amarilla)."
                    ),
                    (
                        "Active pregnancy: prioritize Tdap (weeks 27–36 or per national guidance), inactivated Influenza (any trimester), "
                        "seasonal COVID-19, and unadjuvanted RSVpreF (weeks 32–36 where available). "
                        "Live attenuated vaccines (MMR, Varicella, Yellow Fever) are contraindicated."
                    ),
                    (
                        "Gestação ativa: priorizar dTpa (27–36 sem. ou conforme programa nacional), Influenza inativada (qualquer trimestre), "
                        "COVID-19 conforme campanha vigente e RSVpreF sem adjuvante (32–36 sem. onde disponível). "
                        "Contraindicadas vacinas vivas atenuadas (Tríplice Viral, Varicela, Febre Amarela)."
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Revisar en el control prenatal las semanas exactas del programa nacional y el estado de inmunidad posparto.",
                    "Confirm exact gestational weeks from your national schedule during prenatal visits and review postpartum catch-up immunity.",
                    "Conferir no pré-natal as semanas exatas do programa nacional e a atualização vacinal no pós-parto.",
                ),
                evidence_basis_es="WHO/OMS SAGE · PAHO/OPS · CDC ACIP Pregnancy · ACOG",
            )
        )
        questions.append(
            _vtr(
                norm_lang,
                "¿En qué semana exacta de mi embarazo debo aplicarme dTpa, Influenza y (si corresponde en mi país) la vacuna contra VRS?",
                "At which exact week of pregnancy should I receive Tdap, inactivated Influenza, and (if available in my country) maternal RSV vaccination?",
                "Em qual semana exata da minha gestação devo aplicar dTpa, Influenza e (se disponível no meu país) a vacina materna contra VSR?",
            )
        )

    if anticoag_drugs:
        names = _dnames(anticoag_drugs)
        names_str = ", ".join(names)
        vka_note_patient = (
            _vtr(
                norm_lang,
                " Si tomas warfarina o acenocumarol, conviene haber revisado tu INR recientemente para confirmar que esté en rango.",
                " If you take warfarin or acenocoumarol, it is helpful to have a recent INR within therapeutic range.",
                " Se você toma varfarina ou acenocumarol, vale confirmar um INR recente dentro da faixa terapêutica.",
            )
            if vka_drugs
            else ""
        )
        vka_note_clin = (
            _vtr(
                norm_lang,
                " En antagonistas de vitamina K (warfarina/acenocumarol), verificar INR estable dentro del rango terapéutico reciente.",
                " For vitamin K antagonists (warfarin/acenocoumarol), confirm a recent stable INR within therapeutic range.",
                " Em antagonistas da vitamina K (varfarina/acenocumarol), verificar INR estável recente na faixa terapêutica.",
            )
            if vka_drugs
            else ""
        )
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="anticoagulant_im_pressure",
                severity="moderate",
                category="injection_safety",
                trigger_drugs_es=names,
                headline_es=_vtr(
                    norm_lang,
                    f"Anticoagulante activo ({names_str}): SÍ puedes vacunarte, con técnica IM segura",
                    f"Active anticoagulant ({names_str}): vaccination IS safe with proper IM technique",
                    f"Anticoagulante ativo ({names_str}): você PODE se vacinar com técnica IM segura",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        f"Tomar {names_str} NO te impide vacunarte ni exige suspender tu anticoagulante. Solo avisa en el vacunatorio "
                        f"para que usen aguja fina y presiona firme el brazo (sin frotar ni masajear) durante 2 a 5 minutos para evitar moretones.{vka_note_patient}"
                    ),
                    (
                        f"Taking {names_str} does NOT prevent vaccination and does NOT require skipping doses. Simply inform the "
                        f"vaccinator to use a fine-gauge needle and apply firm pressure (without rubbing) for 2–5 minutes to prevent bruising.{vka_note_patient}"
                    ),
                    (
                        f"Tomar {names_str} NÃO impede a vacinação nem exige suspender o anticoagulante. Apenas avise a equipe de vacinação "
                        f"para usar agulha fina e aplique pressão firme no braço (sem esfregar) por 2 a 5 minutos para evitar hematomas.{vka_note_patient}"
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        f"La anticoagulación ({names_str}) NO contraindica la vía intramuscular ni requiere suspender dosis. "
                        f"Administrar en deltoides con aguja fina (23–25G) y compresión firme sin masaje durante ≥2–5 minutos; "
                        f"vigilar hematoma local.{vka_note_clin}"
                    ),
                    (
                        f"Anticoagulation ({names_str}) does NOT contraindicate IM injection and does not require dose interruption. "
                        f"Inject into the deltoid with a fine needle (23–25G) and apply firm pressure without rubbing for ≥2–5 minutes; "
                        f"monitor for local hematoma.{vka_note_clin}"
                    ),
                    (
                        f"A anticoagulação ({names_str}) NÃO contraindica a via intramuscular nem requer suspensão de dose. "
                        f"Aplicar no deltoide com agulha fina (23–25G) e compressão firme sem massagear por ≥2–5 minutos; "
                        f"observar hematoma local.{vka_note_clin}"
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Avisar al personal del vacunatorio que usas anticoagulante y mantener presión firme sin frotar ≥2–5 min.",
                    "Inform vaccine clinic staff of your anticoagulant and apply firm, non-rubbing pressure for ≥2–5 minutes.",
                    "Avisar a equipe da sala de vacinas sobre o anticoagulante e manter pressão firme sem esfregar por ≥2–5 min.",
                ),
                evidence_basis_es="CDC ACIP General Best Practice · UKHSA Green Book · CAV-AEP",
            )
        )
        questions.append(
            _vtr(
                norm_lang,
                f"Tomo {names_str}: ¿confirman uso de aguja fina y presión firme sin frotar tras la vacuna sin suspender mi dosis?",
                f"I take {names_str}: can you confirm fine-needle IM technique with firm non-rubbing pressure without holding my dose?",
                f"Tomo {names_str}: confirmam uso de agulha fina e compressão firme sem esfregar após a vacina, sem suspender minha dose?",
            )
        )

    if is_pediatric and salicylate_drugs:
        names = _dnames(salicylate_drugs)
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="pediatric_aspirin_varicella_reye",
                severity="priority",
                category="pediatric_safety",
                trigger_drugs_es=names,
                headline_es=_vtr(
                    norm_lang,
                    "Alerta pediátrica: Aspirina + vacuna de Varicela (evitar 6 semanas)",
                    "Pediatric safety alert: Aspirin + Varicella vaccine (avoid salicylates for 6 weeks)",
                    "Alerta pediátrico: Ácido Acetilsalicílico + vacina de Varicela (evitar por 6 semanas)",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        "En niños y adolescentes (<18 años), los salicilatos (Aspirina) deben evitarse durante las 6 semanas "
                        "posteriores a recibir la vacuna contra la Varicela por el riesgo teórico de síndrome de Reye. "
                        "Si el niño toma aspirina por indicación cardiológica crónica, consultar primero con pediatría."
                    ),
                    (
                        "In children and adolescents (<18 years), salicylates (Aspirin) should be avoided for 6 weeks "
                        "after Varicella vaccination due to theoretical Reye syndrome risk. If prescribed chronically for "
                        "a cardiac indication, consult pediatrics before vaccinating."
                    ),
                    (
                        "Em crianças e adolescentes (<18 anos), salicilatos (AAS) devem ser evitados nas 6 semanas "
                        "posteriores à vacina contra Varicela pelo risco teórico de síndrome de Reye. Se houver uso "
                        "cardiológico crônico, consultar primeiro a pediatria."
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        "Contraindicación/precaución mayor en <18 años: evitar salicilatos durante las 6 semanas posteriores a "
                        "vacunación frente a Varicela (riesgo teórico de síndrome de Reye). En terapia antiagregante crónica pediátrica "
                        "(p. ej. Kawasaki), coordinar estrictamente con cardiología/pediatría."
                    ),
                    (
                        "Major pediatric precaution (<18 years): avoid salicylates for 6 weeks following Varicella vaccination "
                        "(theoretical Reye syndrome risk). For chronic pediatric antiplatelet therapy (e.g., Kawasaki disease), "
                        "coordinate closely with pediatric cardiology."
                    ),
                    (
                        "Precaução maior em <18 anos: evitar salicilatos durante 6 semanas após vacinação contra Varicela "
                        "(risco teórico de síndrome de Reye). Em terapia antiagregante pediátrica crônica (p. ex. Kawasaki), "
                        "coordenar estritamente com cardiologia/pediatria."
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Consultar con pediatría antes de vacunar contra Varicela si el menor recibe aspirina.",
                    "Consult pediatrics before Varicella vaccination if the child takes aspirin.",
                    "Consultar a pediatria antes de vacinar contra Varicela se a criança usa AAS.",
                ),
                evidence_basis_es="FDA SPL Varicella · CDC ACIP · CAV-AEP",
            )
        )

    if antipyretic_drugs:
        names = _dnames(antipyretic_drugs)
        names_str = ", ".join(names)
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="antipyretic_preventive_myth",
                severity="info",
                category="preventive_myth",
                trigger_drugs_es=names,
                headline_es=_vtr(
                    norm_lang,
                    f"Dato práctico sobre {names_str}: NO hace falta darlo «antes» de vacunarse",
                    f"Practical note on {names_str}: routine pre-vaccination dosing is NOT recommended",
                    f"Dica prática sobre {names_str}: NÃO é necessário usar «antes» da vacinação",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        f"Las guías internacionales desaconsejan tomar {names_str} de forma preventiva ANTES de vacunarse «por si da fiebre», "
                        f"ya que en algunos casos (sobre todo en bebés) puede reducir levemente la respuesta de defensas. "
                        f"Úsalo solo si aparece fiebre o molestia real después (salvo indicación pediátrica específica para MenB en lactantes)."
                    ),
                    (
                        f"International guidelines advise against taking {names_str} prophylactically BEFORE vaccination 'just in case of fever', "
                        f"as it may modestly blunt antibody titers (particularly in infants). Use only if fever or discomfort develops afterward "
                        f"(unless specifically directed for infant MenB vaccine)."
                    ),
                    (
                        f"Diretrizes internacionais desaconselham o uso profilático de {names_str} ANTES da vacinação «para evitar febre», "
                        f"pois pode reduzir discretamente a resposta imune (sobretudo em lactentes). Use apenas se surgir febre ou desconforto depois "
                        f"(salvo orientação pediátrica específica para MenB em lactentes)."
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        f"OMS SAGE / CDC ACIP / CAV-AEP desaconsejan el uso profiláctico rutinario de antitérmicos ({names_str}) "
                        f"previo a la vacunación por posible atenuación discreta de títulos de anticuerpos; indicar solo manejo sintomático "
                        f"posterior (única excepción habitual: profilaxis en lactantes con vacuna MenB según protocolo local)."
                    ),
                    (
                        f"WHO SAGE / CDC ACIP advise against routine prophylactic antipyretics ({names_str}) before vaccination due to "
                        f"potential modest blunting of antibody titers; reserve for post-vaccination symptom relief (common exception: infant MenB per local protocol)."
                    ),
                    (
                        f"OMS SAGE / CDC ACIP desaconselham antitérmicos profiláticos de rotina ({names_str}) antes da vacinação por possível "
                        f"atenuação discreta de anticorpos; reservar para alívio sintomático posterior (exceção habitual: lactentes com MenB conforme protocolo local)."
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Reservar analgésicos/antitérmicos solo para el alivio posterior si aparece fiebre o dolor.",
                    "Reserve analgesics/antipyretics for post-vaccination relief only if fever or pain appears.",
                    "Reservar analgésicos/antitérmicos apenas para alívio posterior caso surja febre ou dor.",
                ),
                evidence_basis_es="WHO/OMS SAGE · CDC ACIP · CAV-AEP",
            )
        )

    if "latex" in profile.allergies:
        safety_alerts.append(
            VaccineSafetyAlert(
                alert_id="latex_allergy_vaccine_vials",
                severity="moderate",
                category="allergy",
                trigger_drugs_es=[],
                headline_es=_vtr(
                    norm_lang,
                    "Alergia al látex marcada en tu perfil: avisar antes de preparar la vacuna",
                    "Latex allergy flagged in your profile: notify staff before preparing the vaccine",
                    "Alergia ao látex marcada no seu perfil: avisar antes de preparar a vacina",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        "Marcaste alergia al látex. Aunque la mayoría de jeringas actuales no contienen látex, algunos tapones de frascos "
                        "o aplicadores sí pueden tenerlo: avisa siempre al personal del vacunatorio antes de preparar la dosis."
                    ),
                    (
                        "You flagged a latex allergy. While most modern syringes are latex-free, some vial stoppers or tip caps may still "
                        "contain natural rubber latex: always inform vaccine clinic staff before dose preparation."
                    ),
                    (
                        "Você marcou alergia ao látex. Embora a maioria das seringas atuais não contenha látex, algumas tampas de frascos "
                        "podem conter látex natural: avise sempre a equipe de vacinação antes de preparar a dose."
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        "Antecedente de alergia al látex reportado en perfil: verificar en ficha técnica que jeringas, émbolos, "
                        "tapones de viales y guantes sean explícitamente libres de látex natural seco."
                    ),
                    (
                        "Latex allergy reported in profile: verify product labeling to ensure syringes, plungers, vial stoppers, "
                        "and gloves are explicitly free of dry natural rubber latex."
                    ),
                    (
                        "Histórico de alergia ao látex informado no perfil: verificar na bula que seringas, êmbolos, tampas de frascos "
                        "e luvas sejam explicitamente livres de látex natural."
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Solicitar confirmación «libre de látex» en el vacunatorio.",
                    "Request explicit 'latex-free' confirmation at the vaccine clinic.",
                    "Solicitar confirmação «livre de látex» na sala de vacinação.",
                ),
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
                headline_es=_vtr(
                    norm_lang,
                    "Tranquilidad sobre tu alergia a penicilinas: las vacunas NO contienen penicilina",
                    "Reassurance regarding penicillin allergy: routine vaccines do NOT contain penicillin",
                    "Tranquilidade sobre alergia à penicilina: vacinas NÃO contêm penicilina",
                ),
                patient_message_es=_vtr(
                    norm_lang,
                    (
                        "Tener alergia a penicilina o amoxicilina NO impide recibir ninguna vacuna habitual. "
                        "Las vacunas no llevan betalactámicos (solo algunas virales contienen trazas mínimas de neomicina o polimixina)."
                    ),
                    (
                        "Having a penicillin or amoxicillin allergy does NOT prevent receiving any routine vaccine. "
                        "Vaccines do not contain beta-lactams (only trace amounts of neomycin or polymyxin appear in certain viral vaccines)."
                    ),
                    (
                        "Ter alergia à penicilina ou amoxicilina NÃO impede receber nenhuma vacina habitual. "
                        "As vacinas não contêm betalactâmicos (apenas algumas virais têm traços mínimos de neomicina ou polimixina)."
                    ),
                ),
                clinical_message_es=_vtr(
                    norm_lang,
                    (
                        "La alergia a betalactámicos marcada en perfil no contraindica ninguna vacuna del calendario rutinario "
                        "(ausencia de penicilinas/cefalosporinas en formulación)."
                    ),
                    (
                        "Profile beta-lactam allergy does not contraindicate any routine immunization "
                        "(penicillins and cephalosporins are absent from vaccine formulations)."
                    ),
                    (
                        "A alergia a betalactâmicos marcada no perfil não contraindica nenhuma vacina do calendário de rotina "
                        "(ausência de penicilinas/cefalosporinas na formulação)."
                    ),
                ),
                action_es=_vtr(
                    norm_lang,
                    "Seguir el calendario vacunal habitual sin retrasos innecesarios.",
                    "Proceed with the routine immunization schedule without unnecessary delays.",
                    "Seguir o calendário vacinal habitual sem atrasos desnecessários.",
                ),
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
                imm_str = ", ".join(_dnames(immuno_drugs[:2]))
                reasons.append(
                    _vtr(
                        norm_lang,
                        f"EVITAR sin especialista: tomas {imm_str}",
                        f"AVOID without specialist clearance: active {imm_str}",
                        f"EVITAR sem especialista: uso ativo de {imm_str}",
                    )
                )
            if is_pregnant:
                reasons.append(
                    _vtr(
                        norm_lang,
                        "Contraindicada durante el embarazo (vacuna viva)",
                        "Contraindicated during pregnancy (live vaccine)",
                        "Contraindicada durante a gravidez (vacina viva)",
                    )
                )
        else:
            if is_pregnant and spec.pregnancy_status == "recommended":
                reasons.append(_vtr(norm_lang, "Prioritaria en embarazo", "Priority during pregnancy", "Prioritária na gravidez"))
            if stage_hit:
                reasons.append(
                    _vtr(
                        norm_lang,
                        f"Calendario habitual para {stage_label}",
                        f"Routine schedule for {stage_label}",
                        f"Calendário habitual para {stage_label}",
                    )
                )
            for rh in risk_hits:
                if rh == "older_adult" and stage_hit:
                    continue
                reasons.append(
                    _vtr(
                        norm_lang,
                        f"Refuerzo por perfil: {risk_labels_map[rh]}",
                        f"Profile indication: {risk_labels_map[rh]}",
                        f"Reforço por perfil: {risk_labels_map[rh]}",
                    )
                )

            if is_pregnant and spec.pregnancy_status == "recommended":
                relevance_tier = "priority"
            elif risk_hits and spec.vaccine_type == "inactivated_recombinant_mrna":
                relevance_tier = "priority"
            elif stage_hit:
                relevance_tier = "priority" if spec.vaccine_id in ("influenza_inactivated", "pneumococcal_conjugate", "tdap_dtpa", "rsv_maternal_older", "herpes_zoster_rzv", "hexavalent_infant", "hpv_vph") else "routine_stage"
            else:
                relevance_tier = "optional_travel"
                if spec.vaccine_id == "yellow_fever_live":
                    reasons.append(
                        _vtr(
                            norm_lang,
                            "Viajeros o residentes en zonas endémicas (evaluar precauciones ≥60 años y huevo)",
                            "Travelers or residents in endemic regions (evaluate precautions ≥60 y and egg allergy)",
                            "Viajantes ou residentes em áreas endêmicas (avaliar precauções ≥60 anos e alergia a ovo)",
                        )
                    )
                elif not reasons:
                    reasons.append(
                        _vtr(
                            norm_lang,
                            "Valorar según carné de vacunas, viajes o exposición laboral",
                            "Consider based on vaccine history, travel, or occupational exposure",
                            "Avaliar conforme caderneta vacinal, viagens ou exposição ocupacional",
                        )
                    )

        # Extra pearl for Yellow Fever in ≥60 / 65+
        if spec.vaccine_id == "yellow_fever_live" and is_older:
            reasons.append(
                _vtr(
                    norm_lang,
                    "Precaución especial en ≥60 años (evaluar riesgo-beneficio en medicina del viajero)",
                    "Special precaution at age ≥60 y (weigh risk-benefit in travel medicine consultation)",
                    "Precaução especial em ≥60 anos (avaliar risco-benefício em medicina do viajante)",
                )
            )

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
        _vtr(
            norm_lang,
            f"¿Podríamos revisar mi carné de vacunas frente al calendario oficial ({local_program.program_label_es}) para confirmar si tengo dosis pendientes para mi etapa?",
            f"Could we review my immunization record against the official national schedule ({local_program.program_label_es}) to confirm any due doses for my age group?",
            f"Podemos revisar minha caderneta de vacinação frente ao calendário oficial ({local_program.program_label_es}) para confirmar doses pendentes para minha faixa etária?",
        )
    )
    if is_older:
        questions.append(
            _vtr(
                norm_lang,
                "Para mi edad (≥65 años), ¿me corresponden este año Influenza de alta dosis/adyuvada, Neumococo conjugada, Herpes Zóster recombinante (RZV) o VRS?",
                "For my age (≥65 years), am I eligible this year for high-dose/adjuvanted Influenza, conjugate Pneumococcal, recombinant Zoster (RZV), or RSV vaccination?",
                "Para minha idade (≥65 anos), tenho indicação este ano para Influenza de alta dose/adjuvada, Pneumocócica conjugada, Herpes-zóster recombinante (RZV) ou VSR?",
            )
        )
    if is_pediatric:
        questions.append(
            _vtr(
                norm_lang,
                "¿Qué síntomas leves son esperables en las primeras 24–48 horas tras estas vacunas y qué señales sí requieren volver a consultar?",
                "Which mild side effects are expected in the first 24–48 hours after these vaccines, and which warning signs warrant seeking medical care?",
                "Quais sintomas leves são esperados nas primeiras 24–48 horas após estas vacinas e quais sinais exigem retornar para avaliação médica?",
            )
        )

    return VaccineGuidancePayload(
        lang=norm_lang,
        disclaimer_es=VACCINE_DISCLAIMER_BY_LANG[norm_lang],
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
    norm_lang = normalize_lang(lang)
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
                inn_es=_vtr(norm_lang, "Metotrexato (ejemplo inmunosupresor)", "Methotrexate (immunosuppressant example)", "Metotrexato (exemplo imunossupressor)"),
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
                inn_es=_vtr(norm_lang, "Anticoagulante oral", "Oral anticoagulant", "Anticoagulante oral"),
                resolved=True,
                therapeutic_class_es="Anticoagulante oral",
                patient_role_es="Anticoagulante",
            )
        )

    return build_vaccine_guidance(
        synthetic_drugs,
        profile,
        country_iso2=profile.country_iso2,
        lang=norm_lang,
    )
