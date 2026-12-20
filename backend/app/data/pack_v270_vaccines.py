"""Modular specialty pack v2.7.0 — Dual-Lens Vaccines, Drug × Vaccine Safety, Allergies & Local Schedules.

GOVERNANCE & CLEAN-ROOM NOTICE:
- 100% original editorial bibliographic syntheses written for Concomitant Pascal (No-SaMD, 0% PHI).
- Zero verbatim copying of copyrighted society guidelines or restricted commercial/NC databases.
- Grounded exclusively in public international & national immunization frameworks:
  WHO SAGE / OPS-PAHO, CDC ACIP, ACR/EULAR vaccination consensuses, CAV-AEP, UKHSA Green Book,
  FDA SPL / AEMPS CIMA, and official national schedules (PNI CL, CISNS ES, PAI CO, CENSIA MX,
  MSAL AR, MINSA PE, PNI/CRIE BR, PNV PT, NHS GB, CDC US).
- Designed with stable IDs for multi-language expansion (ES/EN/PT).
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class LocalVaccineProgramSpec:
    country_iso2: str
    country_name_es: str
    authority_name_es: str
    program_label_es: str
    overview_es: str
    highlights_es: tuple[str, ...]
    official_portal_url: str
    last_reviewed_iso: str = "2026-12-14"


@dataclass(frozen=True)
class VaccineSpec:
    vaccine_id: str
    name_es: str
    short_label_es: str
    vaccine_type: str  # "inactivated_recombinant_mrna" | "live_attenuated"
    platform_label_es: str
    target_diseases_es: str
    routine_stages: tuple[str, ...]  # "0-2","3-5","6-11","12-17","18-39","40-64","65-79","80+"
    pregnancy_status: str  # "recommended" | "contraindicated" | "case_by_case"
    pregnancy_note_es: str
    risk_groups: tuple[str, ...]
    schedule_summary_es: str
    patient_summary_es: str
    clinical_notes_es: str
    allergy_guidance_es: str
    expected_side_effects_es: tuple[str, ...]
    red_flag_side_effects_es: tuple[str, ...]
    evidence_basis_es: str
    official_source_url: str
    country_notes_es: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class VaccineAllergySpec:
    allergy_id: str
    title_es: str
    is_myth: bool
    badge_es: str
    summary_patient_es: str
    summary_clinical_es: str
    affected_vaccines_es: str
    action_es: str
    linked_profile_allergy_tag: str | None = None


@dataclass(frozen=True)
class SideEffectTierSpec:
    tier: str  # "expected_24_48h" | "urgent_immediate_or_delayed"
    title_es: str
    timeframe_es: str
    items_es: tuple[str, ...]
    guidance_patient_es: str
    guidance_clinical_es: str


# ---------------------------------------------------------------------------
# Live Drug × Vaccine Safety Classification Sets (Canonical lowercase INN_EN)
# ---------------------------------------------------------------------------

IMMUNOSUPPRESSANT_DRUGS: frozenset[str] = frozenset(
    {
        "methotrexate",
        "azathioprine",
        "mycophenolate",
        "tacrolimus",
        "cyclosporine",
        "sirolimus",
        "everolimus",
        "leflunomide",
        "teriflunomide",
        "fingolimod",
        "siponimod",
        "cyclophosphamide",
        "hydroxyurea",
        "lenalidomide",
        "olaparib",
        "mercaptopurine",
        "prednisone",
        "prednisolone",
        "dexamethasone",
        "methylprednisolone",
        "imatinib",
        "ibrutinib",
        "venetoclax",
        "capecitabine",
        "abemaciclib",
        "ruxolitinib",
        "dimethyl fumarate",
        "acalabrutinib",
        "sunitinib",
        "tamoxifen",  # excluded below from hard live block — keep strictly true immunosuppressants
    }
    - {"tamoxifen"}
)

# Add monoclonal / targeted biologic DMARDs if resolved via local/live RxNorm
BIOLOGIC_IMMUNOSUPPRESSANTS: frozenset[str] = frozenset(
    {
        "adalimumab",
        "etanercept",
        "infliximab",
        "certolizumab pegol",
        "golimumab",
        "rituximab",
        "ocrelizumab",
        "secukinumab",
        "ustekinumab",
        "tocilizumab",
        "abatacept",
        "tofacitinib",
        "baricitinib",
        "upadacitinib",
        "belimumab",
    }
)

from app.data.wave_registry import get_wave_vaccine_additions as _get_wave_vaccine_additions

_W_IMMUNO, _W_BIO, _W_ANTICOAG, _W_S1P_BCELL = _get_wave_vaccine_additions()
IMMUNOSUPPRESSANT_DRUGS = IMMUNOSUPPRESSANT_DRUGS | _W_IMMUNO
BIOLOGIC_IMMUNOSUPPRESSANTS = BIOLOGIC_IMMUNOSUPPRESSANTS | _W_BIO
ALL_LIVE_VACCINE_BLOCK_DRUGS: frozenset[str] = IMMUNOSUPPRESSANT_DRUGS | BIOLOGIC_IMMUNOSUPPRESSANTS

SYSTEMIC_STEROID_DRUGS: frozenset[str] = frozenset(
    {"prednisone", "prednisolone", "dexamethasone", "methylprednisolone"}
)

MTX_TIMING_DRUGS: frozenset[str] = frozenset({"methotrexate"})

S1P_OR_BCELL_TIMING_DRUGS: frozenset[str] = (
    frozenset({"fingolimod", "siponimod", "rituximab", "ocrelizumab"}) | _W_S1P_BCELL
)

ANTICOAGULANT_DRUGS: frozenset[str] = (
    frozenset(
        {
            "warfarin",
            "acenocoumarol",
            "apixaban",
            "rivaroxaban",
            "dabigatran",
            "edoxaban",
            "enoxaparin",
            "dalteparin",
            "tinzaparin",
            "fondaparinux",
            "heparin",
        }
    )
    | _W_ANTICOAG
)

VKA_ANTICOAGULANTS: frozenset[str] = frozenset({"warfarin", "acenocoumarol"})

SALICYLATE_REYE_DRUGS: frozenset[str] = frozenset({"aspirin"})

PREVENTIVE_ANTIPYRETIC_DRUGS: frozenset[str] = frozenset({"acetaminophen", "ibuprofen"})

# Clinical risk-group inference signals (purely educational, never diagnostic)
DIABETES_SIGNAL_DRUGS: frozenset[str] = frozenset(
    {
        "metformin",
        "insulin",
        "insulin glargine",
        "insulin lispro",
        "insulin aspart",
        "insulin degludec",
        "empagliflozin",
        "dapagliflozin",
        "canagliflozin",
        "sitagliptin",
        "linagliptin",
        "vildagliptin",
        "saxagliptin",
        "glimepiride",
        "gliclazide",
        "glibenclamide",
        "semaglutide",
        "liraglutide",
        "dulaglutide",
        "tirzepatide",
        "pioglitazone",
    }
)

RESPIRATORY_SIGNAL_DRUGS: frozenset[str] = frozenset(
    {
        "salbutamol",
        "budesonide",
        "fluticasone",
        "beclometasone",
        "formoterol",
        "salmeterol",
        "tiotropium",
        "ipratropium",
        "montelukast",
        "umeclidinium",
        "vilanterol",
        "theophylline",
    }
)

CARDIAC_SIGNAL_DRUGS: frozenset[str] = frozenset(
    {
        "furosemide",
        "torasemide",
        "sacubitril/valsartan",
        "spironolactone",
        "eplerenone",
        "digoxin",
        "amiodarone",
        "bisoprolol",
        "carvedilol",
        "metoprolol",
        "clopidogrel",
        "ticagrelor",
        "prasugrel",
        "isosorbide mononitrate",
        "nitroglycerin",
        "ivabradine",
    }
)

HIV_SIGNAL_DRUGS: frozenset[str] = frozenset(
    {
        "dolutegravir",
        "bictegravir",
        "tenofovir disoproxil",
        "tenofovir alafenamide",
        "emtricitabine",
        "lamivudine",
        "abacavir",
        "darunavir",
        "ritonavir",
        "efavirenz",
        "atazanavir",
        "raltegravir",
        "cobicistat",
    }
)


# ---------------------------------------------------------------------------
# 15 Curated Core Vaccines (Clean-Room International + Local Deltas)
# ---------------------------------------------------------------------------

VACCINE_CATALOG: tuple[VaccineSpec, ...] = (
    VaccineSpec(
        vaccine_id="influenza_inactivated",
        name_es="Influenza estacional (inactivada / alta dosis en ≥65 años)",
        short_label_es="Influenza anual",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Inactivada (sin virus vivo · segura en inmunosupresión y embarazo)",
        target_diseases_es="Gripe estacional (Influenza A y B) y sus complicaciones respiratorias/cardiovasculares",
        routine_stages=("0-2", "3-5", "6-11", "12-17", "18-39", "40-64", "65-79", "80+"),
        pregnancy_status="recommended",
        pregnancy_note_es="Recomendada en cualquier trimestre del embarazo para proteger a la gestante y al recién nacido.",
        risk_groups=("immunosuppressed", "diabetes", "ckd", "hepatic", "respiratory", "cardiac", "hiv", "older_adult"),
        schedule_summary_es="1 dosis cada año antes de la temporada invernal (en lactantes de 6 meses a 8 años vacunados por primera vez suelen requerirse 2 dosis separadas por 4 semanas).",
        patient_summary_es="Reduce de forma importante las hospitalizaciones por gripe grave, neumonía y descompensaciones del corazón o el azúcar. Al no tener virus vivo, NO puede «contagiar gripe».",
        clinical_notes_es="En personas de ≥65 años, guías internacionales (CDC ACIP / ECDC / CAV-AEP) prefieren formulaciones de alta dosis, adyuvadas o recombinantes cuando están disponibles; coadministrable en sitio anatómico distinto con COVID-19, Neumococo o VRS.",
        allergy_guidance_es="La alergia al huevo (incluso grave) YA NO es contraindicación para la vacuna de influenza inactivada estándar (OMS / CDC ACIP / AEP). Solo evitar si existió anafilaxia confirmada a una dosis previa de influenza.",
        expected_side_effects_es=(
            "Dolor, leve hinchazón o enrojecimiento en el brazo durante 24–48 h.",
            "Cansancio leve, dolor muscular suave o febrícula pasajera.",
        ),
        red_flag_side_effects_es=(
            "Urticaria generalizada, hinchazón de labios/párpados o dificultad para respirar en los primeros 15–30 minutos.",
            "Fiebre alta persistente >48–72 h o debilidad muscular progresiva infrecuente.",
        ),
        evidence_basis_es="OMS SAGE · OPS · CDC ACIP 2025/2026 · CAV-AEP",
        official_source_url="https://www.who.int/teams/immunization-vaccines-and-biologicals/diseases/influenza",
        country_notes_es={
            "CL": "Campaña anual gratuita PNI MINSAL (hemisferio sur, marzo–mayo) para gestantes, niños desde 6 meses a 5.º básico, crónicos y personas de ≥60 años.",
            "ES": "Campaña otoñal SNS/CISNS para ≥60 años, gestantes, grupos de riesgo y población infantil de 6–59 meses.",
            "CO": "Incluida en PAI MinSalud para gestantes, niños de 6–23 meses, adultos ≥60 años y personas con patologías crónicas.",
            "MX": "Campaña invernal CENSIA/SSA (octubre–marzo) priorizando 6–59 meses, ≥60 años, gestantes y crónicos.",
            "AR": "Calendario Nacional gratuito MSAL para gestantes, puérperas, 6–24 meses, ≥65 años y personas de 2–64 años con factores de riesgo.",
            "BR": "Campaña nacional PNI/SUS priorizando niños, gestantes, puérperas, ≥60 años y portadores de enfermedades crónicas.",
            "GB": "NHS Annual Flu Programme gratuito para ≥65 años, gestantes, grupos clínicos de riesgo y niños escolares.",
            "US": "CDC ACIP recomienda vacunación anual universal desde los 6 meses de edad (preferencia alta dosis/adyuvada en ≥65 años).",
        },
    ),
    VaccineSpec(
        vaccine_id="covid19_updated",
        name_es="COVID-19 actualizada (ARNm / recombinante)",
        short_label_es="COVID-19",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="ARNm o subunidad recombinante (sin virus vivo)",
        target_diseases_es="Enfermedad grave, hospitalización y complicaciones por SARS-CoV-2",
        routine_stages=("65-79", "80+"),
        pregnancy_status="recommended",
        pregnancy_note_es="Recomendada durante el embarazo según la campaña estacional vigente del país por el mayor riesgo de complicaciones respiratorias gestacionales.",
        risk_groups=("immunosuppressed", "diabetes", "ckd", "hepatic", "respiratory", "cardiac", "hiv", "older_adult"),
        schedule_summary_es="Refuerzo periódico con la cepa actualizada de la temporada en personas mayores, gestantes, crónicos e inmunocomprometidos (en inmunosupresión severa pueden indicarse dosis adicionales a los 6 meses).",
        patient_summary_es="Mantiene actualizada la defensa contra cuadros graves de COVID-19 en mayores, embarazadas, personas con defensas bajas o enfermedades crónicas.",
        clinical_notes_es="Apta en inmunosupresión (no contiene virus replicativo). En pacientes con metotrexato o depletores de células B, coordinar el momento óptimo con el especialista sin suspender inmunosupresores por cuenta propia.",
        allergy_guidance_es="No contiene huevo ni antibióticos. Revisar antecedente de anafilaxia a polietilenglicol (PEG) en plataformas ARNm o polisorbato 80 en recombinantes y valorar alternativa en vacunatorio.",
        expected_side_effects_es=(
            "Dolor en el brazo, cansancio, dolor de cabeza, escalofríos o febrícula durante 24–48 h.",
            "Inflamación pasajera de un ganglio en la axila del mismo brazo (suele bajar en pocos días).",
        ),
        red_flag_side_effects_es=(
            "Dolor u opresión en el pecho, falta de aire o palpitaciones rápidas en los días posteriores (descartar miocarditis/pericarditis infrecuente).",
            "Reacción alérgica inmediata (hinchazón facial, dificultad para respirar o ronchas extensas).",
        ),
        evidence_basis_es="OMS SAGE Roadmap · CDC ACIP · ECDC",
        official_source_url="https://www.who.int/emergencies/diseases/novel-coronavirus-2019/covid-19-vaccines",
        country_notes_es={
            "CL": "Incluida en campaña de refuerzo anual MINSAL junto con influenza para grupos objetivo (≥60 años, gestantes, inmunocomprometidos y crónicos).",
            "ES": "Coadministración estacional recomendada por CISNS en ≥60 años, embarazadas, residentes y personas con condiciones de riesgo.",
            "AR": "Refuerzo cada 6 meses para alto riesgo (≥50 años, gestantes, inmunocomprometidos) y anual para riesgo intermedio según MSAL.",
        },
    ),
    VaccineSpec(
        vaccine_id="pneumococcal_conjugate",
        name_es="Neumococo conjugada (PCV20 / PCV15 / PCV13)",
        short_label_es="Neumococo",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Conjugada inactivada (sin bacteria viva)",
        target_diseases_es="Neumonía neumocócica grave, meningitis y sepsis por Streptococcus pneumoniae",
        routine_stages=("0-2", "65-79", "80+"),
        pregnancy_status="case_by_case",
        pregnancy_note_es="Suele posponerse al posparto salvo alto riesgo clínico individual; confirmar con obstetricia.",
        risk_groups=("immunosuppressed", "diabetes", "ckd", "hepatic", "respiratory", "cardiac", "hiv", "older_adult"),
        schedule_summary_es="En lactantes: serie primaria + refuerzo según calendario local (ej. 2+1 o 3+1). En adultos ≥65 años o adultos con riesgo (DM2, ERC, asma/EPOC, cardiopatía, hepatopatía, VIH o inmunosupresión): 1 dosis única de PCV20 (o PCV15 seguida de PPSV23 según disponibilidad local).",
        patient_summary_es="Protege los pulmones y la sangre contra una de las bacterias que más neumonías graves causa en bebés, adultos mayores y personas con diabetes, asma/EPOC, corazón, riñón o defensas bajas.",
        clinical_notes_es="Prioridad absoluta antes o durante terapias inmunosupresoras, en ERC, diabetes, cardiopatía crónica, hepatopatía, tabaquismo y VIH. Verificar historial previo (PCV13/PPSV23) antes de indicar PCV20 para respetar intervalos mínimos.",
        allergy_guidance_es="No contiene huevo ni penicilina. Solo contraindicada ante anafilaxia previa a la vacuna neumocócica o a toxoide diftérico (proteína portadora CRM197).",
        expected_side_effects_es=(
            "Dolor o sensibilidad en el brazo/muslo por 1–2 días.",
            "Cansancio leve, irritabilidad en lactantes o febrícula pasajera.",
        ),
        red_flag_side_effects_es=(
            "Signos de reacción alérgica inmediata (urticaria extensa, sibilancias, edema facial).",
            "Fiebre persistente >39 °C o decaimiento marcado en lactantes.",
        ),
        evidence_basis_es="OMS SAGE · CDC ACIP Adult/Child · EULAR/ACR · CAV-AEP",
        official_source_url="https://www.cdc.gov/pneumococcal/vaccines/index.html",
        country_notes_es={
            "CL": "PNI MINSAL cubre PCV13 en lactantes (2, 4 y 12 meses; +6 meses en prematuros) y vacuna neumocócica gratuita a los 65 años (y grupos de riesgo).",
            "ES": "Calendario CISNS incluye conjugada en lactantes (2, 4 y 11 meses) y ampliación progresiva de PCV20 en adultos ≥65 años y grupos de riesgo.",
            "CO": "PAI cubre PCV13 en infancia (2, 4 y 12 meses); en adultos mayores y crónicos revisar disponibilidad en EPS/PBS.",
            "AR": "Calendario Nacional cubre PCV13 en lactantes y esquema secuencial/conjugado en ≥65 años y crónicos.",
            "BR": "PNI cubre PCV10 en infancia; los centros CRIE del SUS proveen PCV13/PPSV23 para inmunocomprometidos, VIH y crónicos seleccionados.",
            "US": "CDC ACIP amplió la recomendación rutinaria de vacuna neumocócica conjugada a adultos desde los ≥50 años y grupos de riesgo 19–49 años.",
        },
    ),
    VaccineSpec(
        vaccine_id="tdap_dtpa",
        name_es="dTpa / Tdap (Difteria, Tétanos y Tos ferina acelular)",
        short_label_es="dTpa (Tétanos/Tos ferina)",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Toxoides y antígenos acelulares inactivados (sin microorganismo vivo)",
        target_diseases_es="Tétanos, difteria y tos ferina (coqueluche / pertussis)",
        routine_stages=("6-11", "12-17", "18-39", "40-64", "65-79", "80+"),
        pregnancy_status="recommended",
        pregnancy_note_es="PRIORITARIA en CADA embarazo (idealmente semanas 27–36; desde semana 28 en varios programas LATAM) para transferir anticuerpos que protegen al recién nacido contra la tos ferina.",
        risk_groups=("immunosuppressed", "older_adult"),
        schedule_summary_es="Refuerzo escolar/adolescente (según país: 1.º/8.º básico o 11–14 años), 1 dosis en CADA embarazo (sem. 27–36), y refuerzo antitetánico (Td o dTpa) cada 10 años en adultos (o antes ante heridas de riesgo).",
        patient_summary_es="Mantiene activa la protección contra el tétanos (heridas), la difteria y la tos ferina. En el embarazo es clave porque pasa defensas directas al bebé durante sus primeros meses de vida.",
        clinical_notes_es="Segura en embarazo e inmunosupresión. En adultos que cuidan recién nacidos («estrategia capullo») o personal de salud, dTpa aporta protección indirecta adicional frente a Bordetella pertussis.",
        allergy_guidance_es="No contiene huevo ni penicilina. Precaución si hubo antecedente de encefalopatía no explicada dentro de los 7 días tras una dosis previa con componente pertussis (valorar Td sin componente pertussis).",
        expected_side_effects_es=(
            "Dolor o endurecimiento local en el brazo (muy frecuente y pasajero, 24–72 h).",
            "Dolor de cabeza leve, cansancio o febrícula.",
        ),
        red_flag_side_effects_es=(
            "Reacción alérgica inmediata (dificultad respiratoria, edema labial/lingual).",
            "Inflamación extensa de todo el brazo con fiebre alta persistente.",
        ),
        evidence_basis_es="OMS SAGE · OPS · CDC ACIP · CAV-AEP",
        official_source_url="https://www.cdc.gov/pertussis/vaccines/index.html",
        country_notes_es={
            "CL": "PNI MINSAL: refuerzo escolar en 1.º y 8.º básico + obligatoria/gratuita en cada embarazo desde la semana 28.",
            "ES": "CISNS: refuerzo infantil/adolescente, 1 dosis en cada embarazo (sem. 27–28 preferentemente) y refuerzo Td a los 65 años.",
            "CO": "PAI MinSalud: dTpa gratuita para gestantes desde la semana 26 en cada embarazo.",
            "MX": "CENSIA: Tdpa a partir de la semana 20 de embarazo y refuerzo Td cada 10 años.",
            "AR": "MSAL: dTpa a los 11 años y a partir de la semana 20 en cada embarazo.",
            "BR": "PNI/SUS: dTpa a partir de la semana 20 de gestación y para profesionales de salud.",
        },
    ),
    VaccineSpec(
        vaccine_id="rsv_maternal_older",
        name_es="Virus Respiratorio Sincicial — VRS (materna, adulto mayor y protección infantil)",
        short_label_es="VRS (Sincicial)",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Proteína recombinante inactivada (y anticuerpo monoclonal Nirsevimab en lactantes)",
        target_diseases_es="Bronquiolitis grave en lactantes y neumonía/descompensación cardiorrespiratoria por VRS en adultos mayores",
        routine_stages=("0-2", "65-79", "80+"),
        pregnancy_status="recommended",
        pregnancy_note_es="Vacuna materna (proteína F pre-fusión sin adyuvante, p. ej. Abrysvo®) indicada entre semanas 32 y 36 de gestación (según calendario local) para proteger al recién nacido.",
        risk_groups=("respiratory", "cardiac", "immunosuppressed", "ckd", "diabetes", "older_adult"),
        schedule_summary_es="• Embarazo: 1 dosis entre semanas 32–36 (si el país utiliza estrategia materna).\n• Lactantes: inmunización pasiva con Nirsevimab en países con cobertura universal (como Chile y España).\n• Adultos mayores: 1 dosis en ≥75 años (y 60–74 años con EPOC/asma, IC, diabetes, ERC o inmunosupresión según guía local).",
        patient_summary_es="El VRS es la causa principal de hospitalización respiratoria en bebés y también puede complicar mucho a personas mayores con asma, EPOC o problemas del corazón. Hoy existe protección segura según la edad.",
        clinical_notes_es="Diferenciar claramente: para embarazo SOLO está autorizada la formulación bivalente sin adyuvante (RSVpreF, sem. 32–36); en lactantes Nirsevimab es un anticuerpo monoclonal de dosis única (no interfiere con vacunas del calendario); en adultos ≥60/75 años no se requiere revacunación anual rutinaria por ahora según CDC ACIP 2024–2025.",
        allergy_guidance_es="Libre de huevo y antibióticos. Solo contraindicada ante alergia grave a alguno de sus excipientes (p. ej., polisorbato 80).",
        expected_side_effects_es=(
            "Dolor leve en el sitio de inyección, fatiga o dolor de cabeza por 1–2 días.",
        ),
        red_flag_side_effects_es=(
            "Reacción alérgica inmediata (ronchas extensas, hinchazón facial, dificultad para respirar).",
            "Debilidad progresiva en piernas/brazos u hormigueo inusual en las semanas posteriores (señal muy rara vigilada en adultos mayores).",
        ),
        evidence_basis_es="OMS SAGE · CDC ACIP 2024/2025 · UKHSA · CAV-AEP",
        official_source_url="https://www.cdc.gov/rsv/vaccines/index.html",
        country_notes_es={
            "CL": "Chile es pionero en LATAM con cobertura universal gratuita de Nirsevimab (anticuerpo contra VRS) para recién nacidos y lactantes en temporada invernal (PNI MINSAL); la vacuna VRS adulto mayor está en circuito privado.",
            "ES": "Cobertura pública universal de Nirsevimab en lactantes (<6 meses en temporada VRS) a través del SNS/CCAA; vacuna VRS adulto mayor valorada en grupos de riesgo.",
            "AR": "Vacuna VRS materna incorporada de forma gratuita y obligatoria al Calendario Nacional MSAL entre semanas 32 y 36 de gestación (temporada marzo–julio).",
            "GB": "NHS ofrece gratuitamente la vacuna VRS a embarazadas (desde semana 28) y a adultos mayores (75–79 años).",
            "US": "CDC ACIP recomienda VRS en todos los ≥75 años, en 60–74 años con riesgo elevado, y estrategia materna (32–36 sem.) o Nirsevimab en lactantes.",
        },
    ),
    VaccineSpec(
        vaccine_id="herpes_zoster_rzv",
        name_es="Herpes Zóster recombinante inactivada (RZV, ej. Shingrix®)",
        short_label_es="Herpes Zóster (RZV)",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Recombinante adyuvada inactivada (NO contiene virus vivo — segura en inmunosupresión)",
        target_diseases_es="Herpes zóster («culebrilla») y neuralgia postherpética crónica",
        routine_stages=("65-79", "80+"),
        pregnancy_status="case_by_case",
        pregnancy_note_es="Habitualmente se pospone hasta después del embarazo por datos limitados en gestación.",
        risk_groups=("immunosuppressed", "hiv", "older_adult"),
        schedule_summary_es="Serie de 2 dosis intramusculares separadas por 2 a 6 meses (en inmunocomprometidos puede acortarse a 1–2 meses) a partir de los 50 años, o desde los 18 años en adultos con inmunosupresión (metotrexato, biológicos, inhibidores JAK, corticoides crónicos, VIH).",
        patient_summary_es="Previene el brote doloroso de herpes zóster («culebrilla») y el dolor nervioso prolongado posterior. A diferencia de una vacuna antigua, la versión recombinante moderna NO tiene virus vivo y es segura incluso si tomas medicamentos que bajan las defensas.",
        clinical_notes_es="Crucial aclarar al paciente y en receta: RZV (recombinante) es la ÚNICA opción apta en inmunocomprometidos (la vacuna zóster viva atenuada antigua ZVL está contraindicada y retirada en la mayoría de países). Altamente recomendada en usuarios de inhibidores JAK, metotrexato, corticoides prolongados y ≥50 años.",
        allergy_guidance_es="No contiene huevo, gelatina ni neomicina. Contraindicada únicamente si hubo anafilaxia a una dosis previa de RZV o a sus excipientes (polisorbato 80).",
        expected_side_effects_es=(
            "Dolor local notable en el brazo, cansancio, dolor muscular, escalofríos o fiebre leve durante 1–3 días (la reactogenicidad es frecuente y refleja respuesta inmune robusta).",
        ),
        red_flag_side_effects_es=(
            "Reacción alérgica inmediata (hinchazón de rostro/garganta, dificultad para respirar).",
            "Debilidad progresiva simétrica en extremidades (síndrome de Guillain-Barré, evento sumamente infrecuente).",
        ),
        evidence_basis_es="CDC ACIP · ACR 2022 · EULAR · CISNS España · UKHSA",
        official_source_url="https://www.cdc.gov/shingles/vaccines/index.html",
        country_notes_es={
            "ES": "Incluida en el Calendario Común CISNS de forma gratuita a los 65 años (y cohortes de 80 años en varias CCAA) y en adultos ≥18 años de alto riesgo inmunológico.",
            "GB": "NHS incluye RZV (2 dosis) a partir de los 65 años y desde los 50 años en inmunosupresión severa.",
            "CL": "Disponible en vacunatorios privados (recomendada por sociedades médicas en ≥50 años e inmunocomprometidos; consultar cobertura complementaria).",
            "BR": "Disponible en red privada; altamente recomendada por SBIm/SBR en ≥50 años e inmunocomprometidos desde 18 años.",
            "US": "CDC ACIP recomienda 2 dosis de RZV para todos los adultos ≥50 años y para ≥19 años inmunocomprometidos.",
        },
    ),
    VaccineSpec(
        vaccine_id="hepatitis_b",
        name_es="Hepatitis B recombinante",
        short_label_es="Hepatitis B",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Antígeno de superficie recombinante inactivado (sin virus vivo)",
        target_diseases_es="Infección por virus de Hepatitis B, cirrosis y cáncer hepático asociado",
        routine_stages=("0-2", "18-39", "40-64"),
        pregnancy_status="recommended",
        pregnancy_note_es="Segura en embarazo si la gestante no está inmunizada o tiene factores de riesgo (utilizar formulación estándar autorizada en gestación).",
        risk_groups=("diabetes", "ckd", "hepatic", "hiv", "immunosuppressed"),
        schedule_summary_es="Al nacer + serie infantil (incluida en hexavalente). En adultos no vacunados (especialmente con diabetes, enfermedad renal/diálisis, hepatopatía crónica, VIH o antes de inmunosupresión): serie de 3 dosis (0, 1 y 6 meses) o 2 dosis según formulación.",
        patient_summary_es="Protege el hígado a largo plazo contra la hepatitis B. Es especialmente importante en recién nacidos y en adultos no vacunados que tienen diabetes, enfermedad del riñón, problemas hepáticos o que iniciarán terapias inmunosupresoras.",
        clinical_notes_es="En enfermedad renal crónica avanzada/diálisis e inmunosupresión se utilizan esquemas de dosis doble o adyuvados y se comprueba seroconversión (anti-HBs ≥10 mUI/mL). Antes de iniciar depletores anti-CD20 (rituximab) o corticoides prolongados, tamizar HBsAg/anti-HBc para prevenir reactivación.",
        allergy_guidance_es="No contiene huevo ni antibióticos. Precaución únicamente ante anafilaxia severa documentada a levadura de panadería (Saccharomyces cerevisiae), utilizada en la producción recombinante.",
        expected_side_effects_es=(
            "Molestia leve en el lugar de la inyección o cansancio pasajero 24–48 h.",
        ),
        red_flag_side_effects_es=(
            "Reacción alérgica inmediata (ronchas generalizadas, dificultad para respirar, mareo súbito).",
        ),
        evidence_basis_es="OMS SAGE · CDC ACIP · KDIGO ERC · EASL",
        official_source_url="https://www.who.int/news-room/fact-sheets/detail/hepatitis-b",
        country_notes_es={
            "CL": "Dosis gratuita al recién nacido + incluida en Hexavalente (2, 4, 6 y 18 meses) y grupos de riesgo/diálisis en PNI.",
            "ES": "Universal en lactantes (2, 4 y 11 meses) y catch-up en adultos no inmunizados de riesgo (ERC, DM, hepatopatía, VIH).",
            "US": "CDC ACIP recomienda vacunación universal de Hepatitis B para todos los adultos de 19–59 años sin esquema previo y ≥60 años con riesgo.",
        },
    ),
    VaccineSpec(
        vaccine_id="hepatitis_a",
        name_es="Hepatitis A inactivada",
        short_label_es="Hepatitis A",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Virus inactivado (sin virus vivo)",
        target_diseases_es="Hepatitis A aguda y fallo hepático fulminante en personas con hepatopatía previa",
        routine_stages=("0-2",),
        pregnancy_status="case_by_case",
        pregnancy_note_es="Al ser inactivada, puede valorarse durante el embarazo si existe riesgo real de exposición o brote.",
        risk_groups=("hepatic", "hiv", "immunosuppressed", "travel_endemic"),
        schedule_summary_es="En infancia (en países con vacunación universal): 1 o 2 dosis desde los 12–18 meses. En adultos con enfermedad hepática crónica, VIH o viajeros a zonas endémicas: 2 dosis separadas por 6 meses.",
        patient_summary_es="Previene la infección del hígado transmitida por agua o alimentos contaminados. Es prioritaria en niños según el calendario regional y en cualquier adulto que ya tenga un problema del hígado.",
        clinical_notes_es="Indicación clave en toda hepatopatía crónica (cirrosis, esteatohepatitis avanzada, hepatitis B/C crónica) para evitar descompensación hepática grave por sobreinfección.",
        allergy_guidance_es="No contiene huevo ni penicilina. Algunas presentaciones contienen trazas mínimas de neomicina; avisar si existe anafilaxia previa a neomicina (no aplica a alergia cutánea leve por cremas).",
        expected_side_effects_es=(
            "Dolor suave en el brazo, ligero dolor de cabeza o falta de apetito pasajera por 1–2 días.",
        ),
        red_flag_side_effects_es=(
            "Signos de reacción alérgica inmediata (dificultad respiratoria, edema labial o urticaria generalizada).",
        ),
        evidence_basis_es="OMS SAGE · OPS · CDC ACIP",
        official_source_url="https://www.who.int/news-room/fact-sheets/detail/hepatitis-a",
        country_notes_es={
            "CL": "PNI MINSAL incluye 1 dosis universal gratuita a los 18 meses de edad.",
            "AR": "Calendario Nacional MSAL incluye dosis universal gratuita a los 12 meses.",
            "CO": "PAI MinSalud incluye 1 dosis universal gratuita a los 12 meses.",
            "BR": "PNI/SUS incluye 1 dosis universal a los 15 meses (y en CRIE para hepatopatías e inmunocomprometidos).",
            "ES": "Incluida en calendario infantil de algunas CCAA (Cataluña, Ceuta, Melilla) y universal para grupos de riesgo (hepatopatía, viajeros).",
        },
    ),
    VaccineSpec(
        vaccine_id="hpv_vph",
        name_es="Virus del Papiloma Humano — VPH (nonavalente / tetravalente)",
        short_label_es="VPH (Papiloma)",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Partículas similares al virus recombinantes (sin virus vivo)",
        target_diseases_es="Cáncer de cuello uterino, orofaríngeo, anal, vulvar/peneano y verrugas genitales por VPH",
        routine_stages=("6-11", "12-17", "18-39"),
        pregnancy_status="case_by_case",
        pregnancy_note_es="No se administra de forma rutinaria durante el embarazo (se completa tras el parto); si se aplicó sin saber del embarazo, NO requiere intervención especial.",
        risk_groups=("hiv", "immunosuppressed"),
        schedule_summary_es="Niñas y niños entre 9 y 14 años (1 dosis única en calendarios alineados con OMS 2022 o 2 dosis separadas por 6 meses según país). En personas de 15–26 años no vacunadas o inmunocomprometidas (incluyendo VIH): pauta completa de 2 o 3 dosis.",
        patient_summary_es="Es una vacuna que previene varios tipos de cáncer asociados al virus del papiloma humano. Funciona mejor cuando se aplica antes de la adolescencia (9–14 años), tanto en niñas como en niños.",
        clinical_notes_es="Al ser recombinante no infecciosa, es segura y especialmente recomendada (pauta de 3 dosis) en personas con VIH o inmunosupresión. Recordar que la vacunación no sustituye el tamizaje cervical periódico.",
        allergy_guidance_es="No contiene huevo ni antibióticos. Revisar alergia grave a levaduras (Saccharomyces cerevisiae) o polisorbato 80; vigilar 15 minutos sentado por riesgo frecuente de síncope vasovagal (mareo) en adolescentes.",
        expected_side_effects_es=(
            "Dolor local en el brazo por 1–2 días.",
            "Mareo o desmayo pasajero en adolescentes inmediatamente tras el pinchazo (permanecer sentado 15 minutos).",
        ),
        red_flag_side_effects_es=(
            "Reacción alérgica inmediata (urticaria extensa, hinchazón facial o falta de aire).",
        ),
        evidence_basis_es="OMS SAGE (pauta 1–2 dosis) · OPS · CDC ACIP · CAV-AEP",
        official_source_url="https://www.who.int/news-room/fact-sheets/detail/human-papilloma-virus-and-cancer",
        country_notes_es={
            "CL": "PNI MINSAL aplica vacuna VPH nonavalente gratuita en 4.º básico (niñas y niños, pauta actualizada a dosis única en inmunocompetentes).",
            "ES": "CISNS incluye vacunación universal gratuita a niñas y niños a los 12 años (1 dosis en mayoría de CCAA, catch-up hasta 18 años).",
            "CO": "PAI MinSalud cubre vacunación gratuita de VPH para niñas y niños desde los 9 años (dosis única).",
            "AR": "MSAL cubre dosis única gratuita a los 11 años para niñas y niños.",
            "PE": "MINSA cubre vacunación gratuita a niñas y niños de 9–13 años (y ampliación catch-up adolescente).",
            "BR": "PNI/SUS adoptó dosis única gratuita para niñas y niños de 9–14 años (3 dosis en inmunocomprometidos/VIH).",
        },
    ),
    VaccineSpec(
        vaccine_id="meningococcal_acwy_b",
        name_es="Meningococo (MenACWY y MenB)",
        short_label_es="Meningococo",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Conjugada / proteica recombinante inactivada (sin bacteria viva)",
        target_diseases_es="Meningitis meningocócica y sepsis fulminante por Neisseria meningitidis",
        routine_stages=("0-2", "12-17"),
        pregnancy_status="case_by_case",
        pregnancy_note_es="MenACWY puede usarse si hay alto riesgo epidemiológico; MenB suele posponerse tras el embarazo salvo riesgo elevado.",
        risk_groups=("hiv", "immunosuppressed", "travel_endemic"),
        schedule_summary_es="Lactantes y refuerzo adolescente (11–14 años) según el calendario del país; imprescindible en personas sin bazo (asplenia), déficit de complemento, usuarios de eculizumab/ravulizumab, VIH o viajeros a zonas de riesgo.",
        patient_summary_es="Protege contra infecciones meningocócicas poco frecuentes pero muy rápidas y graves (meningitis), sobre todo en bebés, adolescentes y personas con defensas especiales.",
        clinical_notes_es="Segura en inmunosupresión. La vacuna MenB en lactantes suele producir fiebre frecuente en las primeras 24 h; en algunos países (p. ej., NHS/CAV-AEP) el pediatra puede valorar paracetamol post-vacuna SOLO para MenB en lactantes, a diferencia del resto de vacunas.",
        allergy_guidance_es="No contiene huevo ni penicilina. Verificar alergia grave previa a toxoide diftérico/tetánico (proteínas conjugadas) o kanamicina (trazas en algunas MenB).",
        expected_side_effects_es=(
            "Dolor, enrojecimiento o sensibilidad en el brazo/muslo.",
            "Fiebre pasajera (más frecuente con MenB en lactantes), irritabilidad o cansancio.",
        ),
        red_flag_side_effects_es=(
            "Reacción alérgica inmediata (dificultad respiratoria, hinchazón facial, ronchas generalizadas).",
            "Fiebre muy alta con decaimiento marcado, rigidez o manchas que no desaparecen al presionar.",
        ),
        evidence_basis_es="OMS · CDC ACIP · CAV-AEP · UKHSA",
        official_source_url="https://www.cdc.gov/meningococcal/vaccines/index.html",
        country_notes_es={
            "CL": "PNI MINSAL cubre MenB (2, 4 y 18 meses) y MenACWY (12 meses) de forma universal gratuita.",
            "ES": "CISNS cubre MenB en lactantes (2, 4 y 12 meses), MenC/ACWY en infancia y MenACWY universal a los 12 años.",
            "AR": "Calendario Nacional MSAL incluye MenACWY a los 3, 5 y 15 meses y refuerzo a los 11 años.",
            "GB": "NHS cubre MenB en lactantes y MenACWY en adolescentes (14 años).",
        },
    ),
    VaccineSpec(
        vaccine_id="hexavalent_infant",
        name_es="Hexavalente / Pentavalente + Polio inactivada (IPV)",
        short_label_es="Hexavalente infantil",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Combinada inactivada (DTaP/DTPw + Hib + HepB + Polio IPV — sin virus vivo)",
        target_diseases_es="Difteria, tétanos, tos ferina, Haemophilus influenzae b, Hepatitis B y Poliomielitis",
        routine_stages=("0-2", "3-5"),
        pregnancy_status="case_by_case",
        pregnancy_note_es="Esquema exclusivo de población pediátrica (en gestantes corresponde dTpa adulta).",
        risk_groups=(),
        schedule_summary_es="Serie primaria en el primer año (p. ej. 2, 4 y 6 meses o 2 y 4 meses) + refuerzo a los 11–18 meses, más refuerzo preescolar (4–6 años) con DTPa + Polio inactivada.",
        patient_summary_es="Es la base del calendario de bebés: en un solo pinchazo protege contra 6 infecciones graves de la infancia sin usar virus vivos.",
        clinical_notes_es="Al ser 100 % inactivada (con Polio IPV), evita el riesgo de polio asociada a vacuna oral en lactantes inmunocomprometidos o convivientes de inmunodeprimidos.",
        allergy_guidance_es="No contiene huevo ni penicilina. Trazas mínimas de neomicina/estreptomicina/polimixina B en el componente IPV (solo relevante ante anafilaxia sistémica confirmada a esos antibióticos).",
        expected_side_effects_es=(
            "Enrojecimiento, nódulo suave o dolor en el muslo por 24–48 h.",
            "Llanto, somnolencia o febrícula pasajera.",
        ),
        red_flag_side_effects_es=(
            "Llanto inconsolable persistente (>3 horas), hipotonía/flacidez marcada, convulsión o fiebre ≥40 °C.",
            "Signos de reacción alérgica inmediata.",
        ),
        evidence_basis_es="OMS SAGE · OPS · CAV-AEP · CDC ACIP",
        official_source_url="https://www.who.int/teams/immunization-vaccines-and-biologicals/policies/who-recommendations-for-routine-immunization---summary-tables",
        country_notes_es={
            "CL": "PNI MINSAL: Hexavalente acelular gratuita a los 2, 4, 6 y 18 meses.",
            "ES": "CISNS: Hexavalente gratuita a los 2, 4 y 11 meses + refuerzo DTPa-VPI a los 6 años.",
            "MX": "CENSIA: Hexavalente acelular a los 2, 4, 6 y 18 meses.",
            "CO": "PAI MinSalud: Pentavalente + Polio IPV a los 2, 4 y 6 meses + refuerzo a los 18 meses.",
        },
    ),
    VaccineSpec(
        vaccine_id="rotavirus_live",
        name_es="Rotavirus oral (VIVA ATENUADA)",
        short_label_es="Rotavirus (Viva)",
        vaccine_type="live_attenuated",
        platform_label_es="Virus vivo atenuado oral (contraindicada en inmunodeficiencia severa)",
        target_diseases_es="Gastroenteritis grave y deshidratación por rotavirus en lactantes",
        routine_stages=("0-2",),
        pregnancy_status="contraindicated",
        pregnancy_note_es="Vacuna exclusiva de lactantes (2–6 meses). Si la madre usó biológicos inmunosupresores (anti-TNF) en el 2.º–3.er trimestre, consultar con pediatría/inmunología antes de administrar vacunas vivas al recién nacido.",
        risk_groups=(),
        schedule_summary_es="2 o 3 dosis orales (gotas) entre las 6 semanas y los 6–8 meses de edad (ventanas estrictas de edad máxima; NO se inicia en niños mayores ni adultos).",
        patient_summary_es="Gotitas tomadas por boca para proteger a los bebés contra diarreas graves con deshidratación. Por ser vacuna viva, debe consultarse siempre si el bebé tiene defensas bajas o si la mamá recibió medicamentos biológicos en el embarazo.",
        clinical_notes_es="Contraindicada en inmunodeficiencia combinada grave (SCID) y antecedente de invaginación intestinal. Revisar exposición intrauterina a anti-TNF / anti-CD20 maternos durante el embarazo (muchas guías difieren vacunas vivas en el lactante 6–12 meses).",
        allergy_guidance_es="Algunas presentaciones con aplicador oral pueden contener látex natural en la punta del émbolo (verificar ficha técnica si hay alergia severa al látex). No contiene huevo ni penicilina.",
        expected_side_effects_es=(
            "Irritabilidad leve o deposiciones un poco más blandas durante 1–2 días.",
            "Lavarse bien las manos al cambiar pañales la primera semana (especialmente si convive con alguien inmunocomprometido).",
        ),
        red_flag_side_effects_es=(
            "Dolor abdominal en crisis (llanto agudo encogiendo piernas), vómitos repetidos o sangre en las heces (descartar invaginación intestinal infrecuente).",
        ),
        evidence_basis_es="OMS SAGE · OPS · CDC ACIP · CAV-AEP",
        official_source_url="https://www.cdc.gov/rotavirus/vaccines/index.html",
        country_notes_es={
            "CO": "Incluida gratuitamente en el PAI MinSalud a los 2 y 4 meses.",
            "AR": "Incluida gratuitamente en el Calendario Nacional MSAL a los 2 y 4 meses.",
            "MX": "Incluida gratuitamente en Cartilla Nacional CENSIA (2 y 4 meses).",
            "PE": "Incluida gratuitamente en NTS MINSA (2 y 4 meses).",
            "BR": "Incluida gratuitamente en PNI/SUS (2 y 4 meses).",
            "ES": "Incorporación progresiva en el Calendario Común CISNS para todos los lactantes.",
            "CL": "Recomendada por sociedades pediátricas; actualmente fuera del PNI gratuito (disponible en vacunatorio privado).",
        },
    ),
    VaccineSpec(
        vaccine_id="mmr_srp_live",
        name_es="Triple Vírica / SRP (Sarampión, Rubéola y Paperas — VIVA ATENUADA)",
        short_label_es="Triple Vírica / SRP (Viva)",
        vaccine_type="live_attenuated",
        platform_label_es="Virus vivo atenuado (EVITAR en inmunosupresión severa y embarazo)",
        target_diseases_es="Sarampión, rubéola (y síndrome de rubéola congénita) y parotiditis (paperas)",
        routine_stages=("0-2", "3-5"),
        pregnancy_status="contraindicated",
        pregnancy_note_es="CONTRAINDICADA durante el embarazo por ser vacuna viva atenuada; además se recomienda evitar embarazo durante las 4 semanas posteriores a recibirla. Si la mujer no tiene defensas, vacunar en el posparto inmediato (es compatible con la lactancia).",
        risk_groups=(),
        schedule_summary_es="2 dosis en infancia (p. ej., 12 meses y refuerzo a los 3–4 años según país). Adultos jóvenes sin 2 dosis documentadas deben verificar su esquema antes de embarazarse o viajar.",
        patient_summary_es="Protege de por vida contra sarampión, rubéola y paperas. Como contiene virus vivos debilitados, NO debe aplicarse durante el embarazo ni cuando tomas medicamentos que bajan fuerte las defensas sin permiso del especialista.",
        clinical_notes_es="Contraindicada en inmunosupresión severa (quimioterapia, biológicos, corticoides sistémicos a dosis inmunosupresora ≥20 mg/día prednisona ≥14 días, fingolimod/siponimod, VIH con CD4 <200) y en embarazo. Completar idealmente ≥4 semanas antes de iniciar inmunosupresores.",
        allergy_guidance_es="MITO DESMENTIDO: la alergia al huevo NO contraindica la Triple Vírica (SRP) — se cultiva en fibroblastos de embrión de pollo y es segura (OMS/CDC/AEP). Precaución solo ante anafilaxia confirmada a neomicina o gelatina.",
        expected_side_effects_es=(
            "Puede aparecer fiebre leve o sarpullido rosado suave entre 7 y 12 días después (esperable y no contagioso).",
            "Dolor local o molestia articular transitoria en mujeres adultas.",
        ),
        red_flag_side_effects_es=(
            "Reacción alérgica inmediata (dificultad respiratoria, edema facial).",
            "Moretones espontáneos inusuales o fiebre alta persistente.",
        ),
        evidence_basis_es="OMS SAGE · OPS · CDC ACIP · ACR/EULAR",
        official_source_url="https://www.cdc.gov/measles/vaccines/index.html",
        country_notes_es={
            "CL": "PNI MINSAL: 2 dosis universales gratuitas a los 12 y 36 meses.",
            "ES": "CISNS: 2 dosis gratuitas a los 12 meses y a los 3–4 años.",
            "CO": "PAI MinSalud: 12 meses y refuerzo a los 18 meses.",
            "AR": "MSAL: 12 meses y refuerzo a los 5 años (ingreso escolar).",
        },
    ),
    VaccineSpec(
        vaccine_id="varicella_live",
        name_es="Varicela (VIVA ATENUADA)",
        short_label_es="Varicela (Viva)",
        vaccine_type="live_attenuated",
        platform_label_es="Virus vivo atenuado (EVITAR en inmunosupresión y embarazo)",
        target_diseases_es="Varicela («peste cristal» / «lechina») y sus complicaciones cutáneas o neurológicas",
        routine_stages=("0-2", "3-5"),
        pregnancy_status="contraindicated",
        pregnancy_note_es="CONTRAINDICADA en el embarazo; evitar concebir durante las 4 semanas posteriores a la aplicación. Compatible con lactancia materna en el posparto.",
        risk_groups=(),
        schedule_summary_es="2 dosis en infancia (p. ej. 18 y 36 meses o 15 meses y 3–4 años según país), o 2 dosis separadas por 4–8 semanas en adolescentes/adultos susceptibles sin antecedente de varicela.",
        patient_summary_es="Evita la varicela y sus complicaciones. Por ser vacuna viva, NO se aplica en embarazo ni en personas con medicamentos inmunosupresores fuertes. En niños y adolescentes, evitar dar aspirina durante las 6 semanas posteriores.",
        clinical_notes_es="Contraindicada en inmunosupresión severa y embarazo. IMPORTANTE EN PEDIATRÍA: evitar salicilatos (aspirina) durante 6 semanas tras vacuna de varicela por riesgo teórico de síndrome de Reye (FDA SPL / CDC ACIP). Para mayores de 50 años o inmunocomprometidos que buscan prevenir herpes zóster, usar RZV inactivada (NO esta vacuna).",
        allergy_guidance_es="No contiene huevo ni penicilina. Revisar antecedente de anafilaxia a gelatina o neomicina.",
        expected_side_effects_es=(
            "Dolor/enrojecimiento local y febrícula leve.",
            "A veces aparecen 2 a 10 vesículas pequeñas cerca del pinchazo 1–3 semanas después (cubrirlas si convive con inmunocomprometidos).",
        ),
        red_flag_side_effects_es=(
            "Erupción vesicular extensa con fiebre alta en personas con defensas bajas.",
            "Reacción alérgica inmediata (urticaria extensa, dificultad para respirar).",
        ),
        evidence_basis_es="OMS · CDC ACIP · CAV-AEP · FDA SPL",
        official_source_url="https://www.cdc.gov/chickenpox/vaccines/index.html",
        country_notes_es={
            "CL": "PNI MINSAL: 2 dosis gratuitas a los 18 y 36 meses.",
            "ES": "CISNS: 2 dosis gratuitas a los 15 meses y a los 3–4 años.",
            "CO": "PAI MinSalud: 12 meses y refuerzo a los 5 años.",
            "AR": "MSAL: 15 meses y refuerzo a los 5 años.",
        },
    ),
    VaccineSpec(
        vaccine_id="yellow_fever_live",
        name_es="Fiebre Amarilla (VIVA ATENUADA — Zonas endémicas y viajeros)",
        short_label_es="Fiebre Amarilla (Viva)",
        vaccine_type="live_attenuated",
        platform_label_es="Virus vivo atenuado (CONTRAINDICADA en inmunosupresión; precaución ≥60 años y alergia grave a huevo)",
        target_diseases_es="Fiebre amarilla selvática o urbana en zonas endémicas de Sudamérica y África",
        routine_stages=("0-2",),
        pregnancy_status="contraindicated",
        pregnancy_note_es="Evitar en embarazo y lactancia de bebés <9 meses salvo brote ineludible evaluado por especialista en medicina del viajero.",
        risk_groups=("travel_endemic",),
        schedule_summary_es="1 dosis única (al menos 10 días antes del viaje a zona endémica; inmunidad prolongada de por vida para la mayoría de viajeros según OMS). En países con áreas endémicas (CO, BR, PE, AR-norte) se aplica en infancia desde los 9–18 meses.",
        patient_summary_es="Protege contra la fiebre amarilla al vivir o viajar a selva o zonas endémicas. Requiere cuidado especial porque ES vacuna viva: está contraindicada si tomas inmunosupresores, en embarazo, y necesita evaluación médica especial si tienes ≥60 años o alergia grave al huevo.",
        clinical_notes_es="CONTRAINDICADA en inmunosupresión (corticoides sistémicos, metotrexato, biológicos, fingolimod, timoma/enfermedad tímica), lactantes <6 meses y alergia anafiláctica al huevo. En adultos ≥60 años (primovacunación), sopesar estrictamente riesgo de exposición frente al riesgo aumentado de enfermedad viscerotrópica/neurotrópica asociada a vacuna (YEL-AVD/AND); emitir certificado de exención médica si no debe aplicarse.",
        allergy_guidance_es="EXCEPCIÓN REAL AL HUEVO: a diferencia de Influenza y SRP, la vacuna de Fiebre Amarilla se cultiva en huevos embrionados y SÍ requiere evaluación por alergología/medicina del viajero ante alergia grave (anafilaxia) al huevo o proteínas de pollo/gelatina.",
        expected_side_effects_es=(
            "Dolor en el brazo, febrícula leve, dolor de cabeza o malestar muscular entre el día 3 y 7.",
        ),
        red_flag_side_effects_es=(
            "Reacción alérgica inmediata (dificultad respiratoria, edema facial).",
            "Fiebre alta persistente, coloración amarilla en piel/ojos (ictericia), confusión, dolor de cabeza intenso o sangrados entre los días 2 y 30 post-vacuna (urgencia médica inmediata).",
        ),
        evidence_basis_es="OMS Reglamento Sanitario Internacional · OPS · CDC Yellow Book",
        official_source_url="https://www.who.int/news-room/fact-sheets/detail/yellow-fever",
        country_notes_es={
            "CO": "PAI MinSalud incluye Fiebre Amarilla gratuita a los 18 meses y para viajeros/residentes en municipios de riesgo.",
            "BR": "PNI/SUS incluye Fiebre Amarilla gratuita en todo el país (9 meses y refuerzo a los 4 años; dosis única en adultos 5–59 años).",
            "PE": "NTS MINSA incluye Fiebre Amarilla gratuita a los 15 meses y viajeros a zonas amazónicas/endémicas.",
            "AR": "MSAL incluye Fiebre Amarilla gratuita para residentes en zonas de riesgo (Misiones, Formosa, partes de Corrientes/Chaco/Salta/Jujuy) y viajeros.",
            "CL": "No endémica en Chile continental (excepto viajeros a zonas endémicas e Isla de Pascua según indicación epidemiológica); evaluar en vacunatorio internacional.",
        },
    ),
    VaccineSpec(
        vaccine_id="rabies_inactivated",
        name_es="Antirrábica inactivada de cultivos celulares (PVRV / PCECV — PEP y PrEP)",
        short_label_es="Antirrábica (PEP/PrEP)",
        vaccine_type="inactivated_recombinant_mrna",
        platform_label_es="Virus inactivado en cultivos celulares (sin virus vivo · segura en embarazo e inmunosupresión)",
        target_diseases_es="Rabia humana (profilaxis postexposición de urgencia tras mordedura/arañazo y profilaxis preexposición ocupacional/viajeros)",
        routine_stages=(),
        pregnancy_status="recommended",
        pregnancy_note_es="El embarazo y la lactancia JAMÁS contraindican la profilaxis antirrábica postexposición (PEP): la rabia clínica es prácticamente 100 % mortal y la vacuna es inactivada.",
        risk_groups=("travel_endemic", "immunosuppressed"),
        schedule_summary_es="Postexposición (PEP) sin vacunación previa: lavado inmediato con agua y jabón ≥15 min + esquema IM días 0, 3, 7 y 14 (5.ª dosis el día 28 en inmunocomprometidos) + Inmunoglobulina Antirrábica Humana (HRIG) en exposiciones categoría III (en sitio anatómico distinto a la vacuna). Preexposición (PrEP): días 0 y 7.",
        patient_summary_es="Vacuna de urgencia que salva la vida tras una mordedura, rasguño o contacto con saliva de perro, gato, murciélago u otro mamífero sospechoso. Es inactivada (no contiene virus vivo) y puede aplicarse a cualquier edad, incluso en embarazo.",
        clinical_notes_es="Esquema Essen/CDC ACIP/OMS (4 dosis días 0, 3, 7, 14 IM en deltoides o muslo anterolateral en niños; NUNCA en glúteo por baja inmunogenicidad). En inmunocomprometidos (incluidos corticoides sistémicos, antimetabolitos o antimaláricos como cloroquina/hidroxicloroquina), aplicar 5 dosis (días 0, 3, 7, 14 y 28) + HRIG obligatoria en categoría II–III y valorar titulación serológica (RFFIT).",
        allergy_guidance_es="No existe contraindicación absoluta para PEP ante exposición real de alto riesgo: en caso de alergia grave a componentes (ej. neomicina/polimixina B/anfotericina B según fabricante o huevo en PCECV), cambiar de plataforma celular (PVRV ↔ HDCV) y administrar bajo vigilancia hospitalaria con equipo de anafilaxia.",
        expected_side_effects_es=(
            "Dolor, enrojecimiento o leve endurecimiento en el lugar del pinchazo durante 24–48 h.",
            "Dolor de cabeza suave, malestar muscular o febrícula pasajera.",
        ),
        red_flag_side_effects_es=(
            "Signos de reacción alérgica inmediata (ronchas extendidas, dificultad respiratoria o edema facial) en los primeros 15–30 minutos.",
            "Síntomas neurológicos agudos inusuales o fiebre alta persistente.",
        ),
        evidence_basis_es="OMS SAGE Rabies Position Paper · OPS · CDC ACIP · AEMPS CIMA",
        official_source_url="https://www.who.int/news-room/fact-sheets/detail/rabies",
        country_notes_es={
            "CL": "MINSAL garantiza profilaxis antirrábica gratuita en urgencias públicas (especialmente relevante ante exposición a murciélagos — principal reservorio en Chile).",
            "CO": "PAI MinSalud / INS garantiza vacuna antirrábica e inmunoglobulina gratuitas en urgencias ante exposiciones graves o leves por animales sospechosos.",
            "ES": "Ministerio de Sanidad / CCAA dispone de centros de vacunación antirrábica PEP gratuitos y circuitos de urgencia hospitalaria (atención a murciélagos y viajeros).",
            "MX": "SSA / CENAPRECE provee profilaxis antirrábica postexposición gratuita en unidades de salud públicas según norma oficial.",
            "AR": "MSAL provee vacuna antirrábica gratuita en centros antirrábicos y hospitales públicos (atención a mordeduras urbanas y murciélagos).",
            "BR": "PNI/SUS garantiza vacuna antirrábica de cultivo celular y soro/imunoglobulina gratuitos en unidades de urgencia.",
        },
    ),
)


# ---------------------------------------------------------------------------
# 10 Official Local National Immunization Programs + Regional Fallbacks
# ---------------------------------------------------------------------------

LOCAL_VACCINE_PROGRAMS: dict[str, LocalVaccineProgramSpec] = {
    "CL": LocalVaccineProgramSpec(
        country_iso2="CL",
        country_name_es="Chile",
        authority_name_es="MINSAL Chile · Programa Nacional de Inmunizaciones (PNI)",
        program_label_es="Calendario Nacional PNI Chile",
        overview_es="Vacunación pública gratuita y universal en vacunatorios públicos y privados en convenio para población objetivo, destacando inmunización universal contra VRS (Nirsevimab) en lactantes, Hexavalente acelular, MenB/MenACWY, VPH nonavalente escolar y campañas anuales de Influenza y COVID-19.",
        highlights_es=(
            "Lactantes: cobertura universal de Nirsevimab (anticuerpo contra VRS) en temporada invernal + Hexavalente, PCV13, MenB y MenACWY.",
            "Embarazo: dTpa obligatoria desde semana 28 + Influenza y COVID-19 en campaña.",
            "Personas mayores: Influenza anual desde los 60 años y Neumococo gratuita a los 65 años.",
        ),
        official_portal_url="https://vacunas.minsal.cl/",
    ),
    "ES": LocalVaccineProgramSpec(
        country_iso2="ES",
        country_name_es="España",
        authority_name_es="Ministerio de Sanidad (CISNS) · CAV-AEP · SNS",
        program_label_es="Calendario Común a lo Largo de Toda la Vida (CISNS)",
        overview_es="Calendario unificado de por vida con financiación pública en el SNS, incluyendo Nirsevimab en lactantes, VPH universal en niños y niñas, MenB/MenACWY, dTpa gestacional y Herpes Zóster recombinante (RZV) en mayores de 65/80 años y grupos de riesgo.",
        highlights_es=(
            "Infancia: Hexavalente, PCV, MenB, MenACWY (12 años), VPH universal (12 años) y Nirsevimab en temporada VRS.",
            "Adultos mayores y riesgo: Herpes Zóster recombinante (RZV) financiada a los 65 años y en inmunocomprometidos ≥18 años, más Neumococo PCV20 e Influenza.",
            "Confirmar siempre la adaptación autonómica vigente de tu Comunidad Autónoma.",
        ),
        official_portal_url="https://www.sanidad.gob.es/areas/promocionPrevencion/vacunaciones/calendario/",
    ),
    "CO": LocalVaccineProgramSpec(
        country_iso2="CO",
        country_name_es="Colombia",
        authority_name_es="MinSalud Colombia · Programa Ampliado de Inmunizaciones (PAI)",
        program_label_es="Esquema Nacional PAI Colombia",
        overview_es="Esquema gratuito de amplio alcance con cobertura universal infantil (Pentavalente, Polio IPV, Rotavirus, Neumococo, Hepatitis A, Varicela, Fiebre Amarilla), VPH para niñas y niños desde los 9 años, dTpa en gestantes e Influenza para grupos de riesgo.",
        highlights_es=(
            "Fiebre Amarilla incluida gratuitamente a los 18 meses y en zonas endémicas (evitar en inmunosupresión, embarazo o alergia grave al huevo).",
            "VPH gratuita para niñas y niños desde los 9 años; dTpa gratuita para gestantes desde semana 26.",
            "Vacunas complementarias de adulto (p. ej. Herpes Zóster RZV o VRS adulto mayor) deben consultarse en EPS o vacunatorio particular.",
        ),
        official_portal_url="https://www.minsalud.gov.co/salud/publica/Vacunacion/Paginas/pai.aspx",
    ),
    "MX": LocalVaccineProgramSpec(
        country_iso2="MX",
        country_name_es="México",
        authority_name_es="Secretaría de Salud · CENSIA · Cartilla Nacional de Salud",
        program_label_es="Esquema Nacional de Vacunación (CENSIA)",
        overview_es="Esquema público gratuito integrado en la Cartilla Nacional de Salud (IMSS, ISSSTE, IMSS-Bienestar y SSA): Hexavalente acelular, Rotavirus, Neumococo, SRP, VPH escolar, Tdpa en embarazo (desde sem. 20) y campañas invernales de Influenza/COVID-19.",
        highlights_es=(
            "Infancia: Hexavalente acelular (2, 4, 6 y 18 meses), Rotavirus, PCV13 y SRP.",
            "Embarazo: Tdpa a partir de la semana 20 de gestación + Influenza estacional.",
            "Adultos mayores (≥60 años): Influenza anual, Neumococo y refuerzo Td cada 10 años.",
        ),
        official_portal_url="https://www.gob.mx/salud/censia",
    ),
    "AR": LocalVaccineProgramSpec(
        country_iso2="AR",
        country_name_es="Argentina",
        authority_name_es="Ministerio de Salud de la Nación (MSAL)",
        program_label_es="Calendario Nacional de Vacunación Argentina",
        overview_es="Calendario gratuito y obligatorio en todo el país, destacando la incorporación de vacuna VRS materna (sem. 32–36), Hepatitis A, Varicela, Rotavirus, MenACWY, VPH a los 11 años y Fiebre Amarilla en regiones de riesgo.",
        highlights_es=(
            "Embarazo: dTpa desde semana 20, Influenza en cualquier trimestre y vacuna VRS materna gratuita entre semanas 32 y 36 (temporada estacional).",
            "Infancia y adolescencia: Rotavirus, Neumococo, MenACWY, Hepatitis A (12m), Varicela y VPH (11 años).",
            "Adultos ≥65 y crónicos: esquema secuencial/conjugado contra Neumococo e Influenza anual gratuita.",
        ),
        official_portal_url="https://www.argentina.gob.ar/salud/vacunas",
    ),
    "PE": LocalVaccineProgramSpec(
        country_iso2="PE",
        country_name_es="Perú",
        authority_name_es="MINSA Perú · Norma Técnica de Salud (NTS) de Inmunizaciones",
        program_label_es="Esquema Nacional de Vacunación MINSA Perú",
        overview_es="Esquema público gratuito en establecimientos del MINSA y EsSalud con cobertura infantil completa (Pentavalente, IPV, Rotavirus, Neumococo, Varicela, Fiebre Amarilla), VPH escolar (niñas y niños), dTpa en gestantes y Neumococo/Influenza en adultos ≥60 años.",
        highlights_es=(
            "Fiebre Amarilla incluida a los 15 meses y para personas que ingresan a zonas endémicas amazónicas.",
            "Adultos mayores (≥60 años): vacuna Neumococo gratuita (dosis única) e Influenza anual.",
            "Embarazo: dTpa entre semanas 20 y 36 + Influenza y Hepatitis B si corresponde.",
        ),
        official_portal_url="https://www.gob.pe/minsa",
    ),
    "BR": LocalVaccineProgramSpec(
        country_iso2="BR",
        country_name_es="Brasil",
        authority_name_es="Ministério da Saúde · PNI / CRIE (SUS)",
        program_label_es="Calendário Nacional PNI & Centros CRIE (SUS)",
        overview_es="Uno de los programas públicos más amplios del mundo a través del SUS, con una red dedicada de Centros de Referência para Imunobiológicos Especiais (CRIE) para pacientes inmunocomprometidos, trasplantados, VIH, oncológicos y crónicos.",
        highlights_es=(
            "Si tomas inmunosupresores o tienes enfermedad crónica grave, consulta acceso a vacunas especiales (PCV13, Hib, HepA, HepB dosis especial) en los centros CRIE del SUS.",
            "Fiebre Amarilla integrada en el PNI nacional (evaluar contraindicaciones en inmunosupresión, embarazo y ≥60 años).",
            "VPH en dosis única gratuita para niñas y niños de 9–14 años (3 dosis en inmunocomprometidos).",
        ),
        official_portal_url="https://www.gov.br/saude/pt-br/vacinacao",
    ),
    "PT": LocalVaccineProgramSpec(
        country_iso2="PT",
        country_name_es="Portugal",
        authority_name_es="Direção-Geral da Saúde (DGS) · SNS",
        program_label_es="Programa Nacional de Vacinação (PNV Portugal)",
        overview_es="Programa universal gratuito en centros de salud del SNS cubriendo Hexavalente, PCV, MenB, MenC, VPH universal (niñas y niños), dTpa en embarazo y campañas estacionales de Gripe/COVID-19.",
        highlights_es=(
            "MenB y VPH universal incluidos gratuitamente en el PNV para niñas y niños.",
            "Gripe gratuita en mayores de ≥60 años, gestantes y grupos de riesgo clínico.",
            "Verificar normas DGS específicas para grupos inmunocomprometidos y adultos mayores (Neumococo/VRS).",
        ),
        official_portal_url="https://www.sns24.gov.pt/tema/vacinas/programa-nacional-de-vacinacao/",
    ),
    "GB": LocalVaccineProgramSpec(
        country_iso2="GB",
        country_name_es="Reino Unido",
        authority_name_es="NHS · UKHSA (The Green Book)",
        program_label_es="NHS Routine & Selective Immunisation Schedule",
        overview_es="Esquema NHS basado en las guías técnicas de UKHSA (The Green Book), incluyendo protección contra VRS en embarazo (desde sem. 28) y adultos de 75–79 años, Herpes Zóster RZV desde los 65 años (y ≥50 en inmunosupresión severa), MenB y PCV.",
        highlights_es=(
            "VRS gratuita por NHS en embarazo (desde semana 28) y en adultos mayores (75–79 años).",
            "Herpes Zóster recombinante (Shingrix®) en NHS a los 65 años y en inmunocomprometidos severos ≥50 años.",
            "Consultar siempre el capítulo correspondiente de UKHSA Green Book para inmunosupresión.",
        ),
        official_portal_url="https://www.nhs.uk/vaccinations/nhs-vaccinations-and-when-to-have-them/",
    ),
    "US": LocalVaccineProgramSpec(
        country_iso2="US",
        country_name_es="Estados Unidos",
        authority_name_es="CDC · Advisory Committee on Immunization Practices (ACIP)",
        program_label_es="CDC ACIP Recommended Schedules (Child & Adult)",
        overview_es="Calendarios de referencia global actualizados anualmente por CDC ACIP para infancia/adolescencia y adultos, incluyendo VRS (≥75 años y 60–74 con riesgo), Herpes Zóster RZV (≥50 años y ≥19 inmunocomprometidos) y Neumococo conjugada desde los 50 años.",
        highlights_es=(
            "Influenza anual universal desde los 6 meses (alta dosis/adyuvada preferida en ≥65 años).",
            "Herpes Zóster RZV (2 dosis) recomendada universalmente desde los 50 años y desde los 19 en inmunocomprometidos.",
            "Neumococo conjugada (PCV20/PCV21) recomendada desde los 50 años y en adultos 19–49 años con condiciones de riesgo.",
        ),
        official_portal_url="https://www.cdc.gov/vaccines/hcp/imz-schedules/index.html",
    ),
}

REGIONAL_VACCINE_FALLBACKS: dict[str, LocalVaccineProgramSpec] = {
    "LATAM": LocalVaccineProgramSpec(
        country_iso2="RL",
        country_name_es="Latinoamérica (Referencia Regional)",
        authority_name_es="OPS / OMS · Programa Ampliado de Inmunizaciones (PAI Américas)",
        program_label_es="Marco Regional de Inmunización OPS / OMS",
        overview_es="Referencia armonizada de inmunización para las Américas (OPS/OMS). Contrasta siempre estas vacunas con el calendario oficial vigente y el carné nacional de tu país.",
        highlights_es=(
            "Verifica la cobertura gratuita de tu Ministerio de Salud local para campañas de Influenza, dTpa en embarazo, VPH escolar y Fiebre Amarilla en zonas endémicas.",
            "Confirma siempre con tu médico tratante antes de aplicar vacunas vivas atenuadas si tomas inmunosupresores.",
        ),
        official_portal_url="https://www.paho.org/es/temas/inmunizacion",
    ),
    "GLOBAL": LocalVaccineProgramSpec(
        country_iso2="GL",
        country_name_es="Referencia Internacional",
        authority_name_es="OMS · Strategic Advisory Group of Experts on Immunization (SAGE)",
        program_label_es="Recomendaciones Globales de Inmunización OMS SAGE",
        overview_es="Síntesis internacional de referencia OMS SAGE. Cada país adapta edades exactas, marcas y financiación según su epidemiología local.",
        highlights_es=(
            "Contrasta estas pautas con el calendario oficial de tu autoridad sanitaria nacional y tu carné real de vacunas.",
        ),
        official_portal_url="https://www.who.int/teams/immunization-vaccines-and-biologicals/policies/who-recommendations-for-routine-immunization---summary-tables",
    ),
}


# ---------------------------------------------------------------------------
# Structured Allergies Matrix (Real Contraindications vs. Common Myths)
# ---------------------------------------------------------------------------

VACCINE_ALLERGY_MATRIX: tuple[VaccineAllergySpec, ...] = (
    VaccineAllergySpec(
        allergy_id="egg_flu_mmr_myth",
        title_es="Alergia al huevo frente a Influenza y Triple Vírica (SRP)",
        is_myth=True,
        badge_es="Mito frecuente · SÍ se pueden aplicar",
        summary_patient_es="Tener alergia al huevo (incluso fuerte) YA NO impide vacunarse contra la gripe (Influenza) ni contra sarampión/rubéola/paperas (Triple Vírica / SRP).",
        summary_clinical_es="CDC ACIP (2023+), OMS y CAV-AEP confirman que las vacunas de Influenza inactivada y SRP pueden administrarse sin precauciones adicionales distintas a las habituales en personas con alergia al huevo de cualquier gravedad.",
        affected_vaccines_es="Influenza estacional · Triple Vírica (SRP)",
        action_es="Puedes vacunarte en un vacunatorio estándar cumpliendo la observación habitual de 15 minutos.",
    ),
    VaccineAllergySpec(
        allergy_id="egg_yellow_fever_real",
        title_es="Alergia grave (anafilaxia) al huevo frente a Fiebre Amarilla",
        is_myth=False,
        badge_es="Precaución real · Evaluar con especialista",
        summary_patient_es="La vacuna de Fiebre Amarilla es la excepción importante: sí se fabrica en huevo y, si tuviste una reacción grave (anafilaxia) al huevo, NO debe aplicarse sin evaluación previa.",
        summary_clinical_es="La vacuna contra Fiebre Amarilla contiene cantidades relevantes de proteína de huevo (ovoalbúmina). Ante antecedente de anafilaxia al huevo está contraindicada en circuito rutinario; derivar a alergología/medicina del viajero (pruebas cutáneas o certificado de exención).",
        affected_vaccines_es="Fiebre Amarilla (y ciertas formulaciones excepcionales derivadas de huevo)",
        action_es="Avisar antes al médico de viajes o alergólogo; si no se puede vacunar, valorar exención médica y medidas estrictas antimosquitos.",
    ),
    VaccineAllergySpec(
        allergy_id="penicillin_myth",
        title_es="Alergia a penicilina / amoxicilina u otros betalactámicos",
        is_myth=True,
        badge_es="Mito frecuente · Las vacunas NO llevan penicilina",
        summary_patient_es="Ser alérgico a la penicilina, amoxicilina o cefalosporinas NO impide recibir ninguna vacuna del calendario: las vacunas no contienen penicilinas.",
        summary_clinical_es="Ninguna vacuna de uso habitual contiene antibióticos betalactámicos. Solo algunas vacunas virales contienen trazas nanomolares de neomicina, estreptomicina o polimixina B (solo contraindicadas si existió anafilaxia sistémica a esos antibióticos, no dermatitis de contacto leve).",
        affected_vaccines_es="Todas las vacunas del calendario habitual",
        action_es="Vacunación normal; si tuviste anafilaxia a neomicina/estreptomicina/polimixina, coméntalo al equipo del vacunatorio.",
        linked_profile_allergy_tag="penicillin_betalactam",
    ),
    VaccineAllergySpec(
        allergy_id="latex_real",
        title_es="Alergia grave al látex natural",
        is_myth=False,
        badge_es="Precaución real · Avisar en el vacunatorio",
        summary_patient_es="Si tienes alergia grave (anafilaxia) al látex, avisa al entrar al vacunatorio para que verifiquen que el tapón del frasco, la jeringa y los guantes sean libres de látex.",
        summary_clinical_es="La mayoría de las jeringas precargadas actuales son libres de látex, pero algunos tapones de viales multidosis o aplicadores (p. ej., ciertas presentaciones orales de rotavirus o viales antiguos) pueden contener caucho natural seco. Verificar ficha técnica del lote.",
        affected_vaccines_es="Viales con tapón de caucho natural o aplicadores específicos",
        action_es="Notificar alergia al látex antes de preparar la dosis; preferir presentaciones confirmadas «latex-free».",
        linked_profile_allergy_tag="latex",
    ),
    VaccineAllergySpec(
        allergy_id="peg_polysorbate_real",
        title_es="Alergia confirmada a PEG (polietilenglicol) o Polisorbato 80",
        is_myth=False,
        badge_es="Precaución real · Elegir plataforma alternativa",
        summary_patient_es="El PEG y el polisorbato 80 son excipientes usados en algunas vacunas (como COVID-19 ARNm o algunas recombinantes). Si tuviste alergia confirmada a ellos, el médico puede elegir otra plataforma segura.",
        summary_clinical_es="Ante hipersensibilidad inmediata documentada a PEG o polisorbato 80, revisar composición exacta de excipientes en ficha técnica (AEMPS CIMA / FDA SPL) y derivar a alergología para selección de plataforma alternativa y observación de 30 minutos.",
        affected_vaccines_es="COVID-19 ARNm (PEG) · Algunas vacunas recombinantes/inyectables (Polisorbato 80)",
        action_es="Llevar informe de alergología al vacunatorio para elegir presentación sin ese excipiente.",
    ),
    VaccineAllergySpec(
        allergy_id="prior_anaphylaxis_real",
        title_es="Anafilaxia a una dosis previa de la MISMA vacuna (o gelatina)",
        is_myth=False,
        badge_es="Contraindicación real · Evaluar en alergología",
        summary_patient_es="Si una vacuna te provocó ronchas en todo el cuerpo, hinchazón de labios/garganta o falta de aire minutos después de aplicarla, NO debes repetir esa misma vacuna sin estudio previo.",
        summary_clinical_es="La anafilaxia confirmada a una dosis previa de una vacuna (o a gelatina porcina en vacunas vivas que la contengan como estabilizante) constituye contraindicación formal para repetirla hasta valoración especializada.",
        affected_vaccines_es="Misma vacuna causante · Vacunas con gelatina (algunas presentaciones de SRP, Varicela, Fiebre Amarilla)",
        action_es="Consultar con alergología antes de la siguiente dosis y permanecer siempre 15–30 minutos en observación tras vacunarse.",
    ),
)


# ---------------------------------------------------------------------------
# Expected Side Effects (24–48 h) vs. Real Red Flags
# ---------------------------------------------------------------------------

VACCINE_SIDE_EFFECTS_GUIDE: tuple[SideEffectTierSpec, ...] = (
    SideEffectTierSpec(
        tier="expected_24_48h",
        title_es="Efectos esperables (señal de que tus defensas están respondiendo)",
        timeframe_es="Habitualmente primeras 24 a 48 horas (en vacunas vivas como SRP/Varicela puede aparecer fiebre o sarpullido suave entre el día 7 y 12)",
        items_es=(
            "Dolor, calor leve o enrojecimiento en el brazo o muslo donde se aplicó.",
            "Cansancio, dolor de cabeza suave, malestar muscular o febrícula pasajera.",
            "Ganglio ligeramente hinchado y sensible en la axila del mismo brazo (suele ceder en pocos días).",
            "En bebés: irritabilidad pasajera, un poco más de sueño o menor apetito 1–2 días.",
        ),
        guidance_patient_es="Puedes aplicar paño frío limpio en la zona, mover suavemente el brazo y mantener buena hidratación. NO hace falta dar paracetamol o ibuprofeno «por si acaso» antes de vacunarse; úsalos solo si aparece dolor o fiebre molesta después (y nunca aspirina en menores).",
        guidance_clinical_es="Reactogenicidad local/sistémica autolimitada. Evitar antitérmicos profilácticos pre-vacunación (OMS/CDC/AEP) salvo indicación pediátrica puntual con MenB en lactantes; tratar sintomáticamente si el malestar lo requiere.",
    ),
    SideEffectTierSpec(
        tier="urgent_immediate_or_delayed",
        title_es="Señales de alarma (requieren atención médica inmediata o el mismo día)",
        timeframe_es="Inmediatas (primeros 15–30 minutos en vacunatorio) o diferidas (hasta días/semanas después)",
        items_es=(
            "INMEDIATAS (urgencia): dificultad para respirar, silbido en el pecho, hinchazón de labios, lengua o cara, ronchas extendidas por todo el cuerpo o mareo con caída de presión.",
            "Fiebre muy alta (≥39–40 °C) que no cede o dura más de 48–72 horas.",
            "Dolor u opresión en el pecho, falta de aire o palpitaciones rápidas en los días siguientes a vacunas ARNm.",
            "En bebés tras Rotavirus: crisis de llanto agudo encogiendo las piernas, vómitos repetidos o sangre en las heces.",
            "Tras Fiebre Amarilla (días 2–30): fiebre alta, coloración amarilla en piel/ojos, confusión intensa o sangrados inusuales.",
        ),
        guidance_patient_es="Permanece siempre 15 minutos en el vacunatorio (30 minutos si tienes antecedentes de alergia grave). Ante cualquier señal inmediata acude a urgencias o llama al teléfono de emergencias de tu país, y reporta el evento adverso (ESAVI) en el portal oficial.",
        guidance_clinical_es="Manejo protocolizado de anafilaxia (adrenalina IM inmediata en cara anterolateral del muslo) y notificación obligatoria de Evento Supuestamente Atribuible a Vacunación o Inmunización (ESAVI) ante la autoridad sanitaria nacional.",
    ),
)


def get_local_vaccine_program(country_iso2: str, region: str = "LATAM") -> LocalVaccineProgramSpec:
    iso = (country_iso2 or "CL").upper()
    if iso in LOCAL_VACCINE_PROGRAMS:
        return LOCAL_VACCINE_PROGRAMS[iso]
    if region == "LATAM":
        return REGIONAL_VACCINE_FALLBACKS["LATAM"]
    return REGIONAL_VACCINE_FALLBACKS["GLOBAL"]
