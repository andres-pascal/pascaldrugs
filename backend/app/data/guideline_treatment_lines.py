"""Structured Treatment Lines (1st / 2nd / 3rd line) & Drug-to-Guideline Match Matrix (100% No-SaMD).

GOVERNANCE & COPYRIGHT NOTICE:
- 100% original editorial bibliographic syntheses written for Concomitant Pascal.
- Never copies copyrighted society tables or proprietary commercial databases verbatim.
- Reports published society recommendation grades (ESC Class/Level, ADA Grade, KDIGO 1A/2B,
  GINA/GOLD Evidence A/B, GRADE Strong/Conditional, CPIC Level A) strictly as population-level
  bibliographic references — individual prescribing always belongs to the treating clinician.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TreatmentLineSpec:
    line_code: str  # "first_line" | "second_line" | "third_line_special" | "rescue_symptomatic" | "avoid_caution"
    line_label_es: str
    summary_es: str
    example_agents_es: tuple[str, ...]
    evidence_grade_es: str
    member_inns: tuple[str, ...]


@dataclass(frozen=True)
class GuidelineEnrichmentSpec:
    guideline_id: str
    treatment_lines: tuple[TreatmentLineSpec, ...]
    preferred_combinations_es: tuple[str, ...]
    avoid_combinations_es: tuple[str, ...]
    reference_goals_es: tuple[str, ...]
    patient_plain_summary_es: str
    patient_questions_es: tuple[str, ...]


@dataclass(frozen=True)
class DrugGuidelineRoleSpec:
    guideline_id: str
    condition_label_es: str
    treatment_line_code: str  # "first_line" | "first_line_comorbidity" | "second_line" | "third_line_special" | "rescue_symptomatic" | "avoid_caution"
    treatment_line_label_es: str
    guideline_short_es: str
    recommendation_grade_es: str
    grade_system_note_es: str
    clinical_rationale_es: str
    patient_plain_es: str
    secondary_matches_es: tuple[str, ...] = field(default_factory=tuple)


# Explanation glossary for official grading scales (shown as tooltip / helper in UI)
GRADE_SYSTEM_NOTES: dict[str, str] = {
    "ESC_IA": "Escala ESC/ACC-AHA: Clase I = recomendado/indicado por beneficio demostrado; Nivel A = múltiples ensayos clínicos aleatorizados o metaanálisis.",
    "ESC_IB": "Escala ESC/ACC-AHA: Clase I = recomendado/indicado; Nivel B = ensayo clínico aleatorizado único o estudios amplios no aleatorizados.",
    "ESC_IIaB": "Escala ESC/ACC-AHA: Clase IIa = razonable considerar según perfil clínico; Nivel B = evidencia moderada.",
    "ESC_III": "Escala ESC/ACC-AHA: Clase III = no recomendado o desaconsejado en este escenario por ausencia de beneficio o riesgo de daño.",
    "ADA_A": "Escala ADA (Diabetes): Grado A = evidencia clara proveniente de ensayos clínicos aleatorizados bien conducidos y generalizables.",
    "ADA_B": "Escala ADA (Diabetes): Grado B = evidencia de respaldo proveniente de estudios de cohorte bien conducidos o registros robustos.",
    "KDIGO_1A": "Escala KDIGO (Nefrología): Nivel 1 = recomendación fuerte ('se recomienda'); Grado A = certeza alta de la evidencia.",
    "KDIGO_1B": "Escala KDIGO (Nefrología): Nivel 1 = recomendación fuerte; Grado B = certeza moderada de la evidencia.",
    "KDIGO_2B": "Escala KDIGO (Nefrología): Nivel 2 = sugerencia condicional ('se sugiere valorar'); Grado B = certeza moderada.",
    "GINA_A": "Escala GINA (Asma): Evidencia A = ensayos clínicos aleatorizados con datos consistentes en poblaciones amplias.",
    "GINA_B": "Escala GINA (Asma): Evidencia B = ensayos clínicos con datos más limitados o subgrupos específicos.",
    "GOLD_A": "Escala GOLD (EPOC): Evidencia A = ensayos clínicos aleatorizados amplios con resultados consistentes.",
    "GRADE_STRONG_HIGH": "Sistema GRADE (ARIA / EAACI / OMS / IDSA / Maastricht VI): Recomendación fuerte con certeza alta de beneficio neto.",
    "GRADE_STRONG_MOD": "Sistema GRADE: Recomendación fuerte con certeza moderada de la evidencia.",
    "GRADE_CONDITIONAL": "Sistema GRADE: Recomendación condicional (la elección depende de preferencias, comorbilidades y disponibilidad local).",
    "CPIC_A": "Escala CPIC (Farmacogenómica, CC0): Nivel A = la evidencia genética respalda cambios accionables de fármaco o dosis.",
    "ATA_STRONG": "Guía ATA / ACR / USPSTF: Recomendación fuerte basada en evidencia clínica consolidada de práctica ambulatoria.",
    "CANMAT_L1": "Escala CANMAT / ISBD: Nivel 1 = metaanálisis con intervalos estrechos o ≥2 ensayos clínicos aleatorizados con alta eficacia y tolerabilidad.",
    "CANMAT_L2": "Escala CANMAT / ISBD: Nivel 2 = ≥1 ensayo clínico aleatorizado o metaanálisis más acotado; alternativa sólida de 2.ª línea.",
    "APA_1A": "Escala APA / NICE Psiquiatría: Recomendación fuerte (1A/1B) basada en ensayos clínicos controlados de eficacia y seguridad.",
    "NICE_STRONG": "Escala NICE / ILAE (GRADE): Recomendación fuerte ('ofrecer') respaldada por evidencia clínica y seguridad regulatoria (MHRA/EMA/FDA).",
    "IHS_OPTIMAL": "Escala IHS Global Practice 2024 / AHS: Nivel Óptimo (eficacia/tolerabilidad máxima en ensayos) y Nivel Esencial (acceso universal en APS).",
    "ASH_STRONG": "Escala ASH / CHEST (GRADE): Recomendación fuerte basada en certeza alta-moderada de beneficio neto trombótico frente a sangrado.",
    "ASH_COND": "Escala ASH / CHEST (GRADE): Recomendación condicional que se individualiza según riesgo hemorrágico, función renal y preferencia del paciente.",
    "OARSI_STRONG": "Escala IASP NeuPSIG 2025 / OARSI / CDC Opioids: Recomendación fuerte por balance eficacia-seguridad en ensayos clínicos controlados.",
    "NOGG_STRONG": "Escala NOGG 2024 / Endocrine Society: Recomendación fuerte de prevención de fracturas por fragilidad basada en ensayos fase III.",
    "EULAR_1A": "Escala EULAR / ECTRIMS-EAN: Nivel de Evidencia 1A / Recomendación Fuerte basada en metaanálisis y ensayos controlados en reumatología y EM.",
    "ECCO_STRONG": "Escala ECCO / ACG / EASL: Recomendación fuerte con nivel de evidencia alto-moderado en gastroenterología y hepatología.",
    "MDS_STRONG": "Escala MDS-ES / NICE NG71 & NG97: Recomendación clínica consolidada por beneficio sintomático y perfil de seguridad en neurología.",
    "WHO_MEC": "Escala OMS MEC 6.ª ed. (2025) / CDC MEC 2024 / IMS: Categorías de elegibilidad médica (1–4) y consenso internacional de salud femenina.",
    "EAU_STRONG": "Escala EAU Male LUTS 2024/2025 / AUA-SUFU OAB 2024: Recomendación fuerte respaldada por ensayos aleatorizados de urología.",
    "WHO_HBV_STRONG": "Escala OMS Hepatitis B 2024 / EASL 2025 / AASLD-IDSA VHC Living: Recomendación fuerte basada en evidencia alta de curación viral o supresión sostenida.",
    "WHO_TB_MALARIA": "Escala OMS TB Módulo 4 (2025 · BPaLM) / OMS Malaria 2024–2025 / OPS Chagas: Recomendación fuerte de salud pública global basada en ensayos aleatorizados.",
    "ESMO_MCBS": "Escala ESMO Living / ESMO-MCBS / ASCO / CPIC Nivel A: Evidencia de ensayos clínicos fase III y farmacogenómica accionable (síntesis bibliográfica Clean-Room).",
    "AAD_EDF_STRONG": "Escala AAD 2024 (Dermatitis Atópica y Acné) / EuroGuiDerm EDF Living 2024–2025: Recomendación fuerte respaldada por ensayos clínicos dermatológicos.",
    "EGS_AAO_STRONG": "Escala European Glaucoma Society 6.ª ed. (2025) / AAO PPP POAG 2025: Recomendación fuerte para control de presión intraocular y preservación del campo visual.",
    "WHO_AAP_PEDS": "Escala OMS Pocket Book / AWaRe Pediátrico / AAP / NICE NG87 (TDAH): Recomendación pediátrica basada en balance seguridad-eficacia por grupo etario.",
}


GUIDELINE_ENRICHMENT: dict[str, GuidelineEnrichmentSpec] = {
    "hypertension_esc_2024": GuidelineEnrichmentSpec(
        guideline_id="hypertension_esc_2024",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea (inicio habitual combinado a dosis bajas)",
                summary_es="Bloqueo SRAA (IECA o ARA-II) combinado con calcioantagonista dihidropiridínico (CCB) o diurético tipo tiazida/similar; monoterapia reservada a adultos frágiles o presión limítrofe.",
                example_agents_es=("Enalapril / Lisinopril / Ramipril", "Losartán / Valsartán / Telmisartán / Candesartán", "Amlodipino / Nifedipino LP", "Hidroclorotiazida / Clortalidona / Indapamida"),
                evidence_grade_es="Clase I · Nivel A (ESC 2024)",
                member_inns=(
                    "enalapril", "lisinopril", "ramipril", "perindopril",
                    "losartan", "valsartan", "candesartan", "irbesartan", "olmesartan", "telmisartan",
                    "amlodipine", "nifedipine", "lercanidipine",
                    "hydrochlorothiazide", "chlorthalidone", "indapamide",
                ),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="2.ª línea (terapia triple estándar)",
                summary_es="Si la presión no alcanza la meta con terapia doble, se suele escalar a terapia triple (IECA o ARA-II + calcioantagonista + diurético tiazídico/similar), preferentemente en comprimido combinado para mejorar adherencia.",
                example_agents_es=("IECA/ARA-II + Amlodipino + Hidroclorotiazida o Indapamida",),
                evidence_grade_es="Clase I · Nivel A (ESC 2024)",
                member_inns=("amlodipine", "hydrochlorothiazide", "indapamide", "chlorthalidone"),
            ),
            TreatmentLineSpec(
                line_code="third_line_special",
                line_label_es="3.ª / 4.ª línea y situaciones especiales",
                summary_es="En hipertensión resistente (≥3 fármacos optimizados): espironolactona como cuarta línea si potasio y TFGe lo permiten; betabloqueadores cuando coexiste cardiopatía/FA; labetalol, nifedipino LP o metildopa en embarazo.",
                example_agents_es=("Espironolactona / Eplerenona", "Bisoprolol / Carvedilol / Metoprolol / Nebivolol", "Labetalol / Metildopa (embarazo)", "Doxazosina"),
                evidence_grade_es="Clase IIa · Nivel B (ESC 2024)",
                member_inns=("spironolactone", "eplerenone", "bisoprolol", "carvedilol", "metoprolol", "nebivolol", "atenolol", "labetalol", "methyldopa", "doxazosin", "diltiazem", "verapamil"),
            ),
        ),
        preferred_combinations_es=(
            "IECA o ARA-II + calcioantagonista (ej. losartán o enalapril + amlodipino): sinergia antihipertensiva y menor edema maleolar.",
            "IECA o ARA-II + diurético tiazídico/similar (ej. enalapril + hidroclorotiazida o perindopril + indapamida): potencia control y equilibra potasio.",
        ),
        avoid_combinations_es=(
            "IECA + ARA-II juntos (doble bloqueo SRAA): no aporta beneficio neto y aumenta hiperkalemia y daño renal.",
            "IECA/ARA-II + diurético + AINE sistémico («triple golpe renal»): riesgo elevado de lesión renal aguda.",
        ),
        reference_goals_es=(
            "Meta orientativa general en adultos que la toleran bien: presión sistólica en torno a 120–129 mmHg (ESC 2024), siempre individualizada en adultos mayores frágiles o con hipotensión ortostática.",
        ),
        patient_plain_summary_es=(
            "Las guías internacionales suelen empezar combinando dos medicamentos de familias distintas en dosis bajas (a veces en una sola pastilla) porque bajan la presión con menos efectos secundarios que subir mucho una sola pastilla."
        ),
        patient_questions_es=(
            "¿Cuál es mi meta personalizada de presión arterial en casa y cómo conviene registrarla?",
            "¿Necesito control de sangre (riñón y potasio) en las próximas semanas tras este ajuste?",
            "¿Mis pastillas para la presión se pueden juntar en un solo horario cómodo para no olvidar tomas?",
        ),
    ),
    "heart_failure_af_esc": GuidelineEnrichmentSpec(
        guideline_id="heart_failure_af_esc",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea (4 pilares en IC-FEr · ACOD en FA no valvular)",
                summary_es="En IC-FEr: ARNI (sacubitrilo/valsartán) o IECA + betabloqueador con evidencia + antagonista mineralocorticoide + inhibidor SGLT2. En FA no valvular: anticoagulantes orales directos (apixabán, rivaroxabán, dabigatrán, edoxabán).",
                example_agents_es=("Sacubitrilo/valsartán", "Bisoprolol / Carvedilol / Metoprolol succinato / Nebivolol", "Espironolactona / Eplerenona", "Dapagliflozina / Empagliflozina", "Apixabán / Rivaroxabán / Dabigatrán / Edoxabán"),
                evidence_grade_es="Clase I · Nivel A (ESC IC 2023 / FA 2024)",
                member_inns=(
                    "sacubitril/valsartan", "empagliflozin", "dapagliflozin", "spironolactone", "eplerenone",
                    "bisoprolol", "carvedilol", "metoprolol", "nebivolol",
                    "apixaban", "rivaroxaban", "dabigatran", "edoxaban",
                ),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="2.ª línea / Control de congestión y escenarios específicos",
                summary_es="Diuréticos de asa (furosemida, torasemida) para aliviar sobrecarga de líquidos; antagonistas de vitamina K (warfarina/acenocumarol) como elección obligada en válvulas mecánicas o estenosis mitral moderada-grave.",
                example_agents_es=("Furosemida / Torasemida (congestión)", "Warfarina / Acenocumarol (valvular o alternativa)", "Digoxina / Ivabradina"),
                evidence_grade_es="Clase I · Nivel B / Clase IIa (ESC)",
                member_inns=("furosemide", "torasemide", "warfarin", "acenocoumarol", "ivabradine", "digoxin"),
            ),
            TreatmentLineSpec(
                line_code="third_line_special",
                line_label_es="Control del ritmo / Antiarrítmicos bajo seguimiento cardiológico",
                summary_es="Antiarrítmicos seleccionados según cardiopatía estructural y QTc basal (amiodarona, flecainida, propafenona, sotalol, dronedarona); verapamilo/diltiazem solo en FA con fracción de eyección preservada.",
                example_agents_es=("Amiodarona", "Flecainida / Propafenona (sin cardiopatía estructural)", "Sotalol / Dronedarona", "Diltiazem / Verapamilo (solo FE preservada)"),
                evidence_grade_es="Clase I–IIa según cardiopatía (ESC FA 2024)",
                member_inns=("amiodarone", "flecainide", "propafenone", "sotalol", "dronedarone", "verapamil", "diltiazem"),
            ),
        ),
        preferred_combinations_es=(
            "Cuádruple terapia gradual en IC-FEr (ARNI/IECA + betabloqueador + MRA + iSGLT2): efecto aditivo demostrado sobre hospitalizaciones y supervivencia.",
            "En FA con riesgo tromboembólico: ACOD ajustado a TFGe/peso/edad frente a aspirina sola.",
        ),
        avoid_combinations_es=(
            "IECA + sacubitrilo/valsartán sin lavado estricto de 36 horas (alto riesgo de angioedema).",
            "Anticoagulante oral + AINE (ibuprofeno, naproxeno, diclofenaco) o antiagregantes sin indicación vigente.",
            "Diltiazem/verapamilo y AINE en insuficiencia cardíaca con fracción de eyección reducida.",
        ),
        reference_goals_es=(
            "Alcanzar dosis objetivo toleradas de los pilares protectores, mantener euvolemia sin deterioro renal progresivo y sostener anticoagulación continua en FA cuando está indicada.",
        ),
        patient_plain_summary_es=(
            "Para proteger el corazón o prevenir coágulos en fibrilación auricular se usan varios medicamentos que trabajan en equipo desde distintos ángulos; por eso conviene revisarlos juntos y nunca suspenderlos de golpe."
        ),
        patient_questions_es=(
            "¿Qué señales de alerta (peso rápido, hinchazón de tobillos, falta de aire o sangrados) debo vigilar en casa?",
            "¿Cada cuánto corresponde revisar mi función renal, potasio o INR con este esquema?",
            "Si tomo un analgésico por dolor ocasional, ¿cuál es más seguro con mis medicamentos del corazón?",
        ),
    ),
    "dyslipidemia_esc_eas_2025": GuidelineEnrichmentSpec(
        guideline_id="dyslipidemia_esc_eas_2025",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea (estatina de intensidad adecuada al riesgo CV)",
                summary_es="Estatinas de alta o moderada intensidad (rosuvastatina, atorvastatina; o pitavastatina/pravastatina en polimedicación CYP3A4) como base de reducción de colesterol LDL y eventos cardiovasculares.",
                example_agents_es=("Rosuvastatina", "Atorvastatina", "Simvastatina / Pravastatina / Pitavastatina"),
                evidence_grade_es="Clase I · Nivel A (ESC/EAS 2025)",
                member_inns=("rosuvastatin", "atorvastatin", "simvastatin", "pravastatin", "pitavastatin"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="2.ª línea / Combinación precoz en muy alto riesgo",
                summary_es="Añadir ezetimiba cuando la estatina tolerada no alcanza la meta de c-LDL, o como combinación inicial precoz en riesgo cardiovascular muy alto.",
                example_agents_es=("Ezetimiba (junto a estatina o en intolerancia)",),
                evidence_grade_es="Clase I · Nivel B (ESC/EAS 2025)",
                member_inns=("ezetimibe",),
            ),
            TreatmentLineSpec(
                line_code="third_line_special",
                line_label_es="3.ª línea / Intolerancia a estatinas o hipertrigliceridemia",
                summary_es="Ácido bempedoico (intolerancia parcial/total a estatinas o adición a ezetimiba), fenofibrato u omega-3 purificados en hipertrigliceridemia seleccionada; evitar gemfibrozilo junto a estatinas.",
                example_agents_es=("Ácido bempedoico", "Fenofibrato (triglicéridos altos)", "Ácidos grasos Omega-3"),
                evidence_grade_es="Clase IIa · Nivel B (ESC/EAS 2025)",
                member_inns=("bempedoic acid", "fenofibrate", "omega 3", "gemfibrozil"),
            ),
        ),
        preferred_combinations_es=(
            "Estatina de alta intensidad (rosuvastatina o atorvastatina) + ezetimiba: reducción adicional ~20–24 % de c-LDL con baja tasa de mialgias.",
            "Rosuvastatina, pravastatina o pitavastatina cuando el paciente usa inhibidores potentes de CYP3A4.",
        ),
        avoid_combinations_es=(
            "Gemfibrozilo + cualquier estatina (alto riesgo de rabdomiólisis).",
            "Simvastatina o atorvastatina en dosis altas junto a claritromicina, itraconazol o ritonavir/cobicistat.",
        ),
        reference_goals_es=(
            "Metas escalonadas según riesgo cardiovascular global (p. ej. <55 mg/dL en riesgo muy alto, <70 mg/dL en riesgo alto, <100 mg/dL en riesgo moderado según ESC/EAS), siempre definidas por el médico.",
        ),
        patient_plain_summary_es=(
            "Las estatinas son el punto de partida más respaldado para bajar el colesterol LDL y cuidar las arterias; si no basta con una sola pastilla o hay molestias musculares, existen combinaciones bien toleradas como sumar ezetimiba."
        ),
        patient_questions_es=(
            "¿Cuál es la meta de colesterol LDL recomendada para mi nivel de riesgo cardiovascular?",
            "¿A las cuántas semanas conviene repetir el perfil lipídico para comprobar la respuesta?",
            "¿Qué síntomas musculares debo comentarles y cuáles son molestias pasajeras habituales?",
        ),
    ),
    "diabetes_t2_ada_2026": GuidelineEnrichmentSpec(
        guideline_id="diabetes_t2_ada_2026",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea (metformina y/o protección cardiorrenal precoz)",
                summary_es="Metformina sigue siendo pilar inicial por eficacia, seguridad y costo; en personas con enfermedad CV aterosclerótica, IC o ERC, ADA prioriza incorporar agonistas GLP-1/GIP (semaglutida, tirzepatida, liraglutida) y/o inhibidores SGLT2 (empagliflozina, dapagliflozina) desde el inicio.",
                example_agents_es=("Metformina", "Semaglutida / Tirzepatida / Liraglutida / Dulaglutida", "Empagliflozina / Dapagliflozina"),
                evidence_grade_es="Grado A (ADA Standards of Care 2026)",
                member_inns=("metformin", "semaglutide", "tirzepatide", "liraglutide", "dulaglutide", "lixisenatide", "empagliflozin", "dapagliflozin"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="2.ª línea / Intensificación glucémica",
                summary_es="Inhibidores DPP-4 (sitagliptina, linagliptina, vildagliptina) por perfil neutro de peso y bajo riesgo de hipoglucemia; sulfonilureas de menor hipoglucemia (gliclazida, glimepirida) cuando el costo/acceso es determinante; pioglitazona en perfiles seleccionados sin IC.",
                example_agents_es=("Sitagliptina / Linagliptina / Vildagliptina", "Gliclazida / Glimepirida", "Pioglitazona"),
                evidence_grade_es="Grado A–B (ADA 2026)",
                member_inns=("sitagliptin", "linagliptin", "vildagliptin", "saxagliptin", "gliclazide", "glimepiride", "glibenclamide", "repaglinide", "pioglitazone"),
            ),
            TreatmentLineSpec(
                line_code="third_line_special",
                line_label_es="Insulinoterapia y descompensación metabólica",
                summary_es="Insulina basal o esquemas basal-bolo cuando existe hiperglucemia marcada, pérdida de peso catabólica o metas no alcanzadas con terapias combinadas previas.",
                example_agents_es=("Insulina basal / prandial"),
                evidence_grade_es="Grado A (ADA 2026)",
                member_inns=("insulin",),
            ),
        ),
        preferred_combinations_es=(
            "Metformina + inhibidor SGLT2 y/o agonista GLP-1: mínimo riesgo de hipoglucemia con protección cardiovascular y renal.",
            "Linagliptina cuando existe deterioro renal avanzado (no requiere ajuste por TFGe).",
        ),
        avoid_combinations_es=(
            "Inhibidor DPP-4 + agonista GLP-1 juntos (mecanismo redundante sin beneficio adicional).",
            "Glibenclamida en adultos mayores o ERC (alto riesgo de hipoglucemia prolongada).",
            "Pioglitazona en personas con insuficiencia cardíaca.",
        ),
        reference_goals_es=(
            "Meta orientativa frecuente en adultos no gestantes: HbA1c <7,0 %, flexibilizada (p. ej. <7,5–8,0 %) en adultos mayores frágiles o alto riesgo de hipoglucemia.",
        ),
        patient_plain_summary_es=(
            "Hoy el cuidado de la diabetes tipo 2 no solo busca bajar el azúcar: los tratamientos modernos como metformina, iSGLT2 o semaglutida también ayudan a proteger el corazón y los riñones."
        ),
        patient_questions_es=(
            "¿Qué meta de hemoglobina glicosilada (HbA1c) es la más adecuada y segura para mi edad?",
            "¿Debo ajustar o pausar algún medicamento si tengo vómitos, diarrea o una cirugía programada?",
            "¿Necesito medir vitamina B12 o función renal junto con mi próximo control de azúcar?",
        ),
    ),
    "ckd_kdigo_2024": GuidelineEnrichmentSpec(
        guideline_id="ckd_kdigo_2024",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea de nefroprotección (bloqueo SRAA + iSGLT2)",
                summary_es="IECA o ARA-II a dosis máxima tolerada (en albuminuria/HTA) más inhibidor SGLT2 (empagliflozina o dapagliflozina, iniciables hasta TFGe ≥20 mL/min según ficha técnica) como base para frenar la progresión renal.",
                example_agents_es=("Enalapril / Lisinopril / Ramipril / Losartán / Valsartán", "Empagliflozina / Dapagliflozina"),
                evidence_grade_es="Recomendación 1A (KDIGO 2024)",
                member_inns=("empagliflozin", "dapagliflozin", "enalapril", "lisinopril", "ramipril", "losartan", "valsartan", "irbesartan", "telmisartan", "candesartan"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="2.ª línea aditiva en ERC diabética con albuminuria persistente",
                summary_es="Antagonista mineralocorticoide no esteroideo (finerenona) si el potasio es adecuado y/o agonista GLP-1 con beneficio renal demostrado (semaglutida) para protección cardiorrenal adicional.",
                example_agents_es=("Finerenona", "Semaglutida (ERC diabética)"),
                evidence_grade_es="Recomendación 1A–2A (KDIGO 2024 / ADA 2026)",
                member_inns=("finerenone", "semaglutide"),
            ),
            TreatmentLineSpec(
                line_code="third_line_special",
                line_label_es="Fármacos de eliminación renal crítica (vigilar ajuste de dosis)",
                summary_es="Metformina, gabapentina/pregabalina, colchicina, alopurinol, litio, digoxina y diuréticos requieren verificar periódicamente la TFGe y planificar reglas de «días de enfermedad» (SADMANS).",
                example_agents_es=("Metformina (<45 ajustar / <30 evitar)", "Gabapentina / Pregabalina", "Alopurinol / Colchicina", "Litio / Digoxina / Furosemida / Espironolactona"),
                evidence_grade_es="Recomendación 1B / Buenas prácticas KDIGO 2024",
                member_inns=("metformin", "furosemide", "torasemide", "spironolactone", "allopurinol", "colchicine", "lithium", "digoxin", "gabapentin", "pregabalin"),
            ),
        ),
        preferred_combinations_es=(
            "IECA o ARA-II + inhibidor SGLT2: sinergia nefroprotectora que además amortigua el riesgo de hiperkalemia.",
            "En ERC diabética con albuminuria persistente: añadir finerenona o semaglutida bajo control de potasio y TFGe.",
        ),
        avoid_combinations_es=(
            "AINE sistémicos (ibuprofeno, naproxeno, diclofenaco, ketorolaco) en ERC moderada-grave.",
            "IECA + ARA-II combinados, o exceso de sales/suplementos de potasio junto a espironolactona/finerenona.",
        ),
        reference_goals_es=(
            "Control de presión arterial, reducción sostenida de albuminuria (uACR) y revisión de todos los medicamentos de eliminación renal ante cada cambio de TFGe.",
        ),
        patient_plain_summary_es=(
            "Cuidar los riñones implica combinar medicamentos protectores que reducen la presión interna del riñón y evitar analgésicos antiinflamatorios de venta libre que pueden lastimarlos."
        ),
        patient_questions_es=(
            "¿Cuál fue mi último valor de filtración renal (TFGe) y necesita ajuste alguno de mis medicamentos?",
            "¿Qué medicamentos debo pausar temporalmente si tengo diarrea, vómitos intensos o deshidratación?",
            "¿Qué analgésicos puedo usar con seguridad si tengo dolor de cabeza o de articulaciones?",
        ),
    ),
    "asthma_gina_2025": GuidelineEnrichmentSpec(
        guideline_id="asthma_gina_2025",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea (vía preferente Track 1: ICS-formoterol)",
                summary_es="GINA desaconseja el rescate solo con salbutamol (SABA): prioriza inhalador combinado con corticoide inhalado + formoterol (ICS-formoterol) a demanda en pasos 1–2 y en mantenimiento y rescate (MART) en pasos 3–5.",
                example_agents_es=("Budesonida / Formoterol", "Beclometasona / Formoterol"),
                evidence_grade_es="Evidencia A (GINA 2025 · Track 1)",
                member_inns=("budesonide", "beclometasone", "formoterol"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="Vía alternativa (Track 2: ICS diario + rescate)",
                summary_es="Corticoide inhalado diario (fluticasona, budesonida, beclometasona, mometasona) o combinado ICS-LABA (fluticasona/salmeterol o fluticasona/vilanterol) con rescatador indicado.",
                example_agents_es=("Fluticasona / Salmeterol o Vilanterol", "Budesonida o Beclometasona diaria", "Salbutamol (nunca como única terapia sin ICS)"),
                evidence_grade_es="Evidencia A (GINA 2025 · Track 2)",
                member_inns=("fluticasone", "mometasone", "salmeterol", "vilanterol", "salbutamol"),
            ),
            TreatmentLineSpec(
                line_code="third_line_special",
                line_label_es="Complementos y exacerbaciones (vigilar seguridad)",
                summary_es="Montelukast como coadyuvante menos eficaz que ICS (vigilar efectos neuropsiquiátricos); ciclos breves de corticoides orales (prednisona/prednisolona) solo ante exacerbaciones agudas.",
                example_agents_es=("Montelukast (coadyuvante)", "Prednisona / Prednisolona (crisis aguda corta)"),
                evidence_grade_es="Evidencia B (GINA 2025)",
                member_inns=("montelukast", "prednisone", "prednisolone"),
            ),
        ),
        preferred_combinations_es=(
            "ICS + formoterol en un solo inhalador (terapia antiinflamatoria de rescate y mantenimiento): reduce crisis graves.",
            "Uso de aerocámara y enjuague bucal tras cada inhalación de corticoide.",
        ),
        avoid_combinations_es=(
            "Salbutamol (SABA) solo sin corticoide inhalado en adultos/adolescentes con asma.",
            "Betabloqueadores no selectivos (propranolol, timolol incluso en gotas oculares) por riesgo de broncoespasmo.",
        ),
        reference_goals_es=(
            "Síntomas mínimos de día y noche, actividad física sin limitación y uso de inhalador de rescate ≤2 veces por semana.",
        ),
        patient_plain_summary_es=(
            "El asma es inflamación de los bronquios: por eso las guías actuales prefieren inhaladores antiinflamatorios de base en vez de depender únicamente del inhalador azul de alivio rápido."
        ),
        patient_questions_es=(
            "¿Podemos revisar mi técnica con el inhalador (y si conviene usar aerocámara) en esta consulta?",
            "¿Qué debo hacer paso a paso si noto que necesito el inhalador de rescate más de 2 veces por semana?",
            "¿Debo enjuagarme la boca después de usar mi inhalador diario?",
        ),
    ),
    "copd_gold_2025": GuidelineEnrichmentSpec(
        guideline_id="copd_gold_2025",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea (broncodilatadores de acción prolongada LABA / LAMA)",
                summary_es="Grupo A: broncodilatador (preferible acción prolongada). Grupos B y E: doble broncodilatación LABA + LAMA como pilar central para reducir disnea y exacerbaciones.",
                example_agents_es=("Tiotropio / Umeclidinio / Glicopirronio (LAMA)", "Formoterol / Salmeterol / Vilanterol (LABA)"),
                evidence_grade_es="Evidencia A (GOLD 2025)",
                member_inns=("tiotropium", "umeclidinium", "glycopyrronium", "formoterol", "salmeterol", "vilanterol"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="2.ª línea / Triple terapia (LABA + LAMA + ICS)",
                summary_es="Añadir corticoide inhalado (budesonida, fluticasona, beclometasona) en pacientes del grupo E con exacerbaciones recurrentes y eosinófilos en sangre ≥300 células/µL (o ≥100 con brotes repetidos).",
                example_agents_es=("Budesonida / Fluticasona / Beclometasona en triple terapia",),
                evidence_grade_es="Evidencia A (GOLD 2025)",
                member_inns=("budesonide", "fluticasone", "beclometasone"),
            ),
            TreatmentLineSpec(
                line_code="rescue_symptomatic",
                line_label_es="Alivio rápido / Rescate sintomático",
                summary_es="Broncodilatadores de acción corta (salbutamol, ipratropio) únicamente para alivio puntual complementario al esquema diario de mantenimiento.",
                example_agents_es=("Salbutamol", "Bromuro de ipratropio"),
                evidence_grade_es="Evidencia B (GOLD 2025)",
                member_inns=("salbutamol", "ipratropium"),
            ),
        ),
        preferred_combinations_es=(
            "LABA + LAMA en un único dispositivo inhalador: mejora capacidad de ejercicio y simplifica la adherencia.",
            "Vacunación respiratoria (influenza, neumococo, VRS, COVID-19) + cesación tabáquica.",
        ),
        avoid_combinations_es=(
            "Duplicar dos LAMA (ej. tiotropio + umeclidinio) o dos LABA en inhaladores distintos.",
            "Corticoide inhalado en monoterapia en EPOC o sedantes respiratorios (opioides + benzodiacepinas) sin estrecha vigilancia.",
        ),
        reference_goals_es=(
            "Aliviar la falta de aire diaria, prevenir hospitalizaciones por exacerbaciones y preservar tolerancia al esfuerzo.",
        ),
        patient_plain_summary_es=(
            "En EPOC la base son inhaladores diarios de larga duración que mantienen abiertos los bronquios todo el día; añadir corticoide inhalado depende de tus antecedentes de crisis y un examen simple de sangre (eosinófilos)."
        ),
        patient_questions_es=(
            "¿Mis inhaladores actuales se complementan bien o repiten el mismo tipo de broncodilatador?",
            "¿Qué vacunas respiratorias me corresponden este año?",
            "¿Cuándo conviene revisar un hemograma con eosinófilos o una espirometría de control?",
        ),
    ),
    "allergic_rhinitis_urticaria_aria": GuidelineEnrichmentSpec(
        guideline_id="allergic_rhinitis_urticaria_aria",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea (antihistamínicos H1 de 2.ª generación no sedantes / corticoide nasal)",
                summary_es="En rinitis alérgica y urticaria crónica espontánea, ARIA y EAACI recomiendan antihistamínicos H1 orales de segunda generación (cetirizina, levocetirizina, loratadina, desloratadina, fexofenadina, bilastina, rupatadina) por su seguridad y baja sedación; en rinitis persistente moderada-grave con congestión, el corticoide intranasal (mometasona, fluticasona) es pilar de primera línea.",
                example_agents_es=("Cetirizina / Levocetirizina", "Loratadina / Desloratadina", "Fexofenadina / Bilastina / Rupatadina", "Mometasona / Fluticasona intranasal"),
                evidence_grade_es="GRADE Recomendación fuerte · Certeza alta (ARIA / EAACI 2024)",
                member_inns=("cetirizine", "levocetirizine", "loratadine", "desloratadine", "fexofenadine", "bilastine", "rupatadine", "mometasone", "fluticasone", "azelastine"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="2.ª línea / Control insuficiente",
                summary_es="En rinitis moderada-grave persistente: combinación de corticoide intranasal + antihistamínico intranasal (ej. azelastina/fluticasona) o ajuste guiado; montelukast solo cuando coexiste asma y valorando riesgo neuropsiquiátrico.",
                example_agents_es=("Azelastina intranasal + corticoide nasal", "Montelukast (si coexiste asma)"),
                evidence_grade_es="GRADE Recomendación condicional (ARIA)",
                member_inns=("azelastine", "montelukast"),
            ),
            TreatmentLineSpec(
                line_code="avoid_caution",
                line_label_es="Evitar como rutina (1.ª generación sedantes)",
                summary_es="ARIA y EAACI desaconsejan los antihistamínicos H1 de primera generación (clorfenamina, difenhidramina, hidroxicina) como uso rutinario por somnolencia, alteración cognitiva y carga anticolinérgica (especialmente en mayores de 65 años).",
                example_agents_es=("Clorfenamina", "Difenhidramina", "Hidroxicina"),
                evidence_grade_es="GRADE Recomendación fuerte en contra (EAACI / ARIA)",
                member_inns=("chlorpheniramine", "diphenhydramine", "hydroxyzine"),
            ),
        ),
        preferred_combinations_es=(
            "Antihistamínico H1 de 2.ª generación (cetirizina, loratadina, fexofenadina o bilastina) + lavado nasal salino.",
            "Corticoide intranasal en rinitis persistente con obstrucción nasal predominante.",
        ),
        avoid_combinations_es=(
            "Duplicar dos antihistamínicos orales a la vez sin indicación médica.",
            "Antihistamínicos sedantes de 1.ª generación (clorfenamina/difenhidramina) en adultos mayores o al conducir.",
            "Jugo de frutas cítricas con fexofenadina o bilastina (reducen absorción digestiva).",
        ),
        reference_goals_es=(
            "Controlar estornudos, picazón, rinorrea o ronchas sin producir somnolencia diurna ni afectar concentración o sueño.",
        ),
        patient_plain_summary_es=(
            "Para alergias nasales o ronchas en la piel, las guías recomiendan primero antialérgicos modernos que no dan sueño (como cetirizina, loratadina, fexofenadina o bilastina) en vez de los antiguos sedantes."
        ),
        patient_questions_es=(
            "Si mi alergia es frecuente, ¿conviene usar el antialérgico todos los días o solo cuando hay síntomas?",
            "¿Este antialérgico puede producirme sueño o conviene tomarlo por la noche?",
            "¿Necesito además un spray nasal o basta con el comprimido diario?",
        ),
    ),
    "h_pylori_maastricht_vi": GuidelineEnrichmentSpec(
        guideline_id="h_pylori_maastricht_vi",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea empírica (terapia cuádruple con bismuto 10–14 días)",
                summary_es="En áreas con resistencia a claritromicina >15 % o desconocida: IBP potente (esomeprazol/rabeprazol) o P-CAB (vonoprazán) + bismuto + tetraciclina + metronidazol durante 10–14 días (o cápsula combinada tipo Pylera).",
                example_agents_es=("Bismuto + Tetraciclina + Metronidazol + IBP/P-CAB", "Vonoprazán / Esomeprazol / Rabeprazol"),
                evidence_grade_es="GRADE Recomendación fuerte · Certeza alta (Maastricht VI)",
                member_inns=("bismuth subcitrate", "bismuth subsalicylate", "tetracycline", "metronidazole", "esomeprazole", "rabeprazole", "vonoprazan", "fexuprazan", "tegoprazan", "omeprazole"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="Alternativa guiada o 2.ª línea tras fallo inicial",
                summary_es="Terapia triple con claritromicina + amoxicilina solo si se conoce susceptibilidad o resistencia local <15 %; en rescate tras fallo, esquemas basados en levofloxacino o cuádruple con bismuto si no se usó previamente.",
                example_agents_es=("Amoxicilina + Claritromicina + IBP (solo baja resistencia)", "Amoxicilina + Levofloxacino + IBP (rescate)"),
                evidence_grade_es="GRADE Recomendación fuerte (Maastricht VI)",
                member_inns=("clarithromycin", "amoxicillin", "levofloxacin"),
            ),
        ),
        preferred_combinations_es=(
            "Esomeprazol, rabeprazol o P-CAB (menor variabilidad por CYP2C19) junto a la terapia antibiótica completa de 10–14 días.",
        ),
        avoid_combinations_es=(
            "Alcohol durante metronidazol y hasta 48 h después.",
            "Lácteos, hierro o calcio pegados a tetraciclina/bismuto (separar ≥2–3 h).",
            "Claritromicina junto a simvastatina/atorvastatina, colchicina o fármacos prolongadores de QT.",
        ),
        reference_goals_es=(
            "Erradicación confirmada mediante test de aliento o antígeno fecal ≥4 semanas tras acabar antibióticos y ≥14 días sin IBP.",
        ),
        patient_plain_summary_es=(
            "Erradicar Helicobacter pylori requiere combinar un protector gástrico con antibióticos durante 10 a 14 días seguidos; completar el ciclo y esperar los días correctos antes del examen de control es clave para que funcione."
        ),
        patient_questions_es=(
            "¿Qué efectos pasajeros son normales (como heces oscuras o sabor metálico) y no significan que deba suspender?",
            "¿En qué fecha exacta debo hacerme el examen de control sin estar tomando protector gástrico?",
            "¿Algún medicamento crónico mío debe pausarse mientras completo estos 10–14 días?",
        ),
    ),
    "common_infections_who_aware_idsa": GuidelineEnrichmentSpec(
        guideline_id="common_infections_who_aware_idsa",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea (OMS Grupo Access · espectro estrecho)",
                summary_es="Antibióticos con menor impacto en resistencia: amoxicilina (± ácido clavulánico según foco), cefalexina/cefadroxilo, nitrofurantoína o fosfomicina (cistitis no complicada) y doxiciclina en infecciones específicas.",
                example_agents_es=("Amoxicilina / Amoxicilina-clavulánico", "Nitrofurantoína / Fosfomicina (ITU baja)", "Cefalexina / Doxiciclina"),
                evidence_grade_es="OMS AWaRe Grupo Access · GRADE Fuerte",
                member_inns=("amoxicillin", "clavulanic acid", "nitrofurantoin", "fosfomycin", "cephalexin", "cefadroxil", "doxycycline", "metronidazole", "sulfamethoxazole", "trimethoprim", "clindamycin", "valacyclovir", "acyclovir", "fluconazole"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="2.ª línea / Uso vigilado (OMS Grupo Watch)",
                summary_es="Macrólidos (azitromicina, claritromicina), cefuroxima y fluoroquinolonas (ciprofloxacino, levofloxacino, moxifloxacino): reservar cuando hay alergia verdadera o foco que lo justifique, revisando interacciones QTc/CYP3A4 y alertas tendinosas.",
                example_agents_es=("Azitromicina / Claritromicina / Cefuroxima", "Ciprofloxacino / Levofloxacino / Moxifloxacino (reservar)"),
                evidence_grade_es="OMS AWaRe Grupo Watch · Revisar interacciones",
                member_inns=("azithromycin", "clarithromycin", "erythromycin", "cefuroxime", "ciprofloxacin", "levofloxacin", "moxifloxacin"),
            ),
        ),
        preferred_combinations_es=(
            "Elegir ciclos cortos eficaces del grupo Access y separar doxiciclina/quinolonas ≥2–4 h de calcio, hierro, magnesio y lácteos.",
        ),
        avoid_combinations_es=(
            "Fluoroquinolonas en infecciones leves autolimitadas o cistitis simple cuando existen opciones Access.",
            "Claritromicina o fluconazol sin revisar warfarina, estatinas, colchicina y prolongación del intervalo QT.",
        ),
        reference_goals_es=(
            "Resolución clínica completa minimizando daño colateral de microbiota, interacciones agudas y resistencia antimicrobiana.",
        ),
        patient_plain_summary_es=(
            "Los antibióticos se eligen según el tipo exacto de infección, prefiriendo los más específicos y seguros para evitar resistencias; es importante respetar los horarios y completar los días indicados."
        ),
        patient_questions_es=(
            "¿Cuántos días exactos debo completar este antibiótico aunque me sienta mejor antes?",
            "¿Debo separarlo de lácteos, vitaminas o algún medicamento diario que ya tomo?",
            "¿Qué señales indican que debo volver a consultar si no mejoro en 48–72 horas?",
        ),
    ),
    "hiv_tb_who_consolidated": GuidelineEnrichmentSpec(
        guideline_id="hiv_tb_who_consolidated",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea global (INSTI de 2.ª generación: TLD / Bictegravir)",
                summary_es="Esquema TLD (tenofovir disoproxilo + lamivudina + dolutegravir) o bictegravir/emtricitabina/TAF por alta barrera genética y tolerabilidad; en TB sensible, esquema estándar RHZE (rifampicina, isoniazida, pirazinamida, etambutol).",
                example_agents_es=("Dolutegravir + TDF + Lamivudina (TLD)", "Bictegravir + Emtricitabina + TAF", "Rifampicina + Isoniazida + Pirazinamida + Etambutol (TB)"),
                evidence_grade_es="GRADE Recomendación fuerte · Certeza alta (OMS 2024–2025)",
                member_inns=("dolutegravir", "bictegravir", "tenofovir disoproxil", "tenofovir alafenamide", "lamivudine", "emtricitabine", "rifampin", "isoniazid", "pyrazinamide", "ethambutol"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="Alternativas seleccionadas / 2.ª línea",
                summary_es="Abacavir (obligatorio HLA-B*57:01 negativo), doravirina, rilpivirina, efavirenz o inhibidores de proteasa potenciados (darunavir/atazanavir + ritonavir/cobicistat) y rifabutina en coinfecciones seleccionadas.",
                example_agents_es=("Abacavir (previo HLA-B*57:01)", "Doravirina / Rilpivirina / Efavirenz", "Darunavir o Atazanavir potenciado", "Rifabutina"),
                evidence_grade_es="GRADE Recomendación condicional / Especialista (OMS)",
                member_inns=("abacavir", "efavirenz", "doravirine", "rilpivirine", "darunavir", "atazanavir", "lopinavir", "ritonavir", "cobicistat", "elvitegravir", "zidovudine", "rifabutin"),
            ),
        ),
        preferred_combinations_es=(
            "Tableta única diaria basada en dolutegravir o bictegravir separada de minerales (calcio, hierro, magnesio, antiácidos).",
        ),
        avoid_combinations_es=(
            "Rifampicina con bictegravir o esquemas potenciados (ritonavir/cobicistat); con dolutegravir requiere esquema ajustado por especialista.",
            "Rilpivirina con inhibidores de bomba de protones (omeprazol/esomeprazol).",
            "Ritonavir/cobicistat con fluticasona inhalada, simvastatina o anticoagulantes sin revisión experta.",
        ),
        reference_goals_es=(
            "Supresión viral sostenida (carga viral indetectable) en VIH y curación microbiológica completa en TB con vigilancia hepática y renal.",
        ),
        patient_plain_summary_es=(
            "Los tratamientos actuales contra VIH y tuberculosis son muy eficaces, pero tienen cruces importantes con vitaminas minerales, antiácidos y otros medicamentos diarios; revisar cada nueva pastilla protege su eficacia."
        ),
        patient_questions_es=(
            "¿Debo separar mi tratamiento de vitaminas con calcio, hierro, magnesio o antiácidos?",
            "Antes de iniciar cualquier remedio nuevo o suplemento, ¿cómo verifico que no baje el efecto de mi esquema?",
            "¿Cuándo corresponde mi próximo control de carga viral, riñón o hígado?",
        ),
    ),
    "pgx_cpic_fda_aemps": GuidelineEnrichmentSpec(
        guideline_id="pgx_cpic_fda_aemps",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="Seguridad preventiva mandatoria (genotipo antes de iniciar)",
                summary_es="Pares gen-fármaco donde el tamizaje previo previene toxicidad severa: HLA-B*57:01 (abacavir), DPYD (capecitabina/5-FU), TPMT/NUDT15 (azatioprina/mercaptopurina), HLA-B*15:02 (carbamazepina en ancestría asiática) y HLA-B*58:01 (alopurinol en poblaciones de riesgo).",
                example_agents_es=("Abacavir (HLA-B*57:01)", "Capecitabina / 5-FU (DPYD)", "Azatioprina / Mercaptopurina (TPMT/NUDT15)", "Carbamazepina / Alopurinol (HLA-B)"),
                evidence_grade_es="CPIC Nivel A (Fuerte) · FDA / AEMPS",
                member_inns=("abacavir", "capecitabine", "fluorouracil", "azathioprine", "mercaptopurine", "carbamazepine", "oxcarbazepine", "allopurinol", "irinotecan"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="Ajuste de eficacia o dosis por enzimas CYP / SLCO1B1",
                summary_es="Pares donde la genética o la fenoconversión por otros fármacos modifican activación o toxicidad: CYP2C19 (clopidogrel, IBP, citalopram/escitalopram, voriconazol), CYP2D6 (codeína, tramadol, tamoxifeno, tricíclicos), CYP2C9/VKORC1 (warfarina), CYP3A5 (tacrolimus), SLCO1B1 (simvastatina/atorvastatina).",
                example_agents_es=("Clopidogrel (CYP2C19)", "Codeína / Tramadol / Tamoxifeno (CYP2D6)", "Warfarina / Tacrolimus / Simvastatina"),
                evidence_grade_es="CPIC Nivel A (Fuerte · CC0)",
                member_inns=(
                    "clopidogrel", "codeine", "tramadol", "tamoxifen", "warfarin", "acenocoumarol",
                    "simvastatin", "atorvastatin", "tacrolimus", "phenytoin",
                    "citalopram", "escitalopram", "sertraline", "paroxetine", "amitriptyline", "clomipramine",
                    "voriconazole", "omeprazole", "esomeprazole", "lansoprazole", "pantoprazole",
                ),
            ),
        ),
        preferred_combinations_es=(
            "Evitar inhibidores potentes sobre la enzima activadora de un profármaco (ej. preferir pantoprazol/rabeprazol en vez de omeprazol junto a clopidogrel).",
        ),
        avoid_combinations_es=(
            "Omeprazol/esomeprazol + clopidogrel; fluoxetina/paroxetina/bupropión + tamoxifeno o codeína.",
        ),
        reference_goals_es=(
            "Prevenir reacciones adversas graves previsibles y evitar fracasos terapéuticos por bloqueo enzimático (fenoconversión).",
        ),
        patient_plain_summary_es=(
            "Algunas personas procesan ciertos medicamentos más rápido o más lento por genética o por otros remedios que toman a la vez; esto orienta qué combinaciones vigilar, aunque solo un examen genético confirma tu perfil individual."
        ),
        patient_questions_es=(
            "¿Alguno de mis medicamentos requiere un examen genético previo o vigilancia especial por cómo lo procesa el organismo?",
            "¿Hay otro medicamento que esté bloqueando la activación de mi tratamiento principal?",
            "Si presento poco alivio o efectos inesperados, ¿qué alternativa de la misma familia podríamos evaluar?",
        ),
    ),
    "ambulatory_thyroid_gout_geriatrics": GuidelineEnrichmentSpec(
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        treatment_lines=(
            TreatmentLineSpec(
                line_code="first_line",
                line_label_es="1.ª línea ambulatoria (tiroides, gota crónica, hueso)",
                summary_es="Levotiroxina en hipotiroidismo (ATA); alopurinol con titulación progresiva treat-to-target en gota crónica (ACR); bifosfonato oral (alendronato) + calcio/vitamina D cuando corresponde en osteoporosis.",
                example_agents_es=("Levotiroxina (hipotiroidismo)", "Alopurinol (gota crónica)", "Alendronato / Vitamina D (osteoporosis)"),
                evidence_grade_es="Recomendación fuerte (ATA / ACR / USPSTF)",
                member_inns=("levothyroxine", "methimazole", "allopurinol", "alendronate", "calcium carbonate", "vitamin d"),
            ),
            TreatmentLineSpec(
                line_code="second_line",
                line_label_es="2.ª línea / Manejo de brotes y alternativas",
                summary_es="Febuxostat en intolerancia a alopurinol o metas no logradas (valorando riesgo CV); colchicina en dosis bajas para brote/profilaxis de gota (ajustar en ERC e inhibidores CYP3A4); denosumab o teriparatida en osteoporosis de muy alto riesgo.",
                example_agents_es=("Febuxostat / Colchicina (gota)", "Denosumab / Teriparatida (hueso)"),
                evidence_grade_es="Recomendación condicional / Especialista (ACR)",
                member_inns=("febuxostat", "colchicine", "denosumab", "teriparatide"),
            ),
            TreatmentLineSpec(
                line_code="avoid_caution",
                line_label_es="Revisión periódica y deprescripción guiada en mayores (≥65 años)",
                summary_es="Evaluar riesgo-beneficio y reducción gradual supervisada de benzodiacepinas, hipnóticos Z, anticolinérgicos urinarios/sedantes e IBP crónicos sin indicación vigente para prevenir caídas y deterioro cognitivo.",
                example_agents_es=("Diazepam / Clonazepam / Lorazepam / Alprazolam / Zolpidem", "Amitriptilina / Oxibutinina / Hidroxicina", "IBP crónicos sin indicación activa"),
                evidence_grade_es="Seguridad geriátrica FDA / AEMPS / USPSTF",
                member_inns=("diazepam", "clonazepam", "lorazepam", "alprazolam", "zolpidem", "zopiclone", "amitriptyline", "hydroxyzine", "chlorpheniramine", "diphenhydramine", "oxybutynin", "quetiapine", "risperidone", "haloperidol", "omeprazole", "esomeprazole"),
            ),
        ),
        preferred_combinations_es=(
            "Levotiroxina separada ≥4 h de calcio, hierro y magnesio; profilaxis con dosis bajas al iniciar alopurinol para evitar brotes iniciales.",
        ),
        avoid_combinations_es=(
            "≥3 medicamentos sedantes simultáneos en adultos mayores (benzodiacepinas + opioides + antidepresivos sedantes/antipsicóticos).",
            "Colchicina junto a claritromicina o en ERC grave sin ajuste estricto.",
            "Biotina en dosis altas los días previos a exámenes de TSH/T4.",
        ),
        reference_goals_es=(
            "TSH estable en rango objetivo (6–8 semanas post-ajuste), ácido úrico <6 mg/dL en gota crónica y mínima carga sedante/anticolinérgica en mayores.",
        ),
        patient_plain_summary_es=(
            "En tratamientos diarios como tiroides, ácido úrico o salud ósea, pequeños detalles de horario y revisiones periódicas ayudan a mantener el beneficio evitando caídas o pastillas que ya no hacen falta."
        ),
        patient_questions_es=(
            "¿Todos los medicamentos de mi lista siguen siendo necesarios hoy o alguno podría reducirse con supervisión?",
            "¿Estoy separando bien mi levotiroxina (o alendronato) de las comidas, calcio, hierro y café?",
            "¿Cuándo corresponde repetir mi examen de TSH o ácido úrico?",
        ),
    ),
}


def _build_drug_guideline_roles() -> dict[str, DrugGuidelineRoleSpec]:
    """Build curated Drug -> Guideline / Disease / Line / Official Grade lookup across all 13 guidelines."""
    roles: dict[str, DrugGuidelineRoleSpec] = {}

    def add_group(
        inns: tuple[str, ...],
        *,
        guideline_id: str,
        condition_label_es: str,
        treatment_line_code: str,
        treatment_line_label_es: str,
        guideline_short_es: str,
        recommendation_grade_es: str,
        grade_note_key: str,
        clinical_rationale_es: str,
        patient_plain_es: str,
        secondary_matches_es: tuple[str, ...] = (),
    ) -> None:
        note = GRADE_SYSTEM_NOTES[grade_note_key]
        for inn in inns:
            roles[inn] = DrugGuidelineRoleSpec(
                guideline_id=guideline_id,
                condition_label_es=condition_label_es,
                treatment_line_code=treatment_line_code,
                treatment_line_label_es=treatment_line_label_es,
                guideline_short_es=guideline_short_es,
                recommendation_grade_es=recommendation_grade_es,
                grade_system_note_es=note,
                clinical_rationale_es=clinical_rationale_es,
                patient_plain_es=patient_plain_es,
                secondary_matches_es=secondary_matches_es,
            )

    # 1. Dyslipidemia (ESC/EAS 2025)
    add_group(
        ("rosuvastatin", "atorvastatin"),
        guideline_id="dyslipidemia_esc_eas_2025",
        condition_label_es="Dislipidemia y Prevención Cardiovascular",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (estatina de alta intensidad)",
        guideline_short_es="ESC / EAS Dislipidemias 2025",
        recommendation_grade_es="Clase I · Nivel A",
        grade_note_key="ESC_IA",
        clinical_rationale_es="Estatina de alta intensidad de referencia para reducir c-LDL y eventos cardiovasculares mayores.",
        patient_plain_es="Es una de las opciones principales de inicio con mayor respaldo científico para bajar el colesterol LDL y proteger las arterias.",
    )
    add_group(
        ("simvastatin", "pravastatin", "pitavastatin"),
        guideline_id="dyslipidemia_esc_eas_2025",
        condition_label_es="Dislipidemia y Prevención Cardiovascular",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (estatina de intensidad moderada)",
        guideline_short_es="ESC / EAS Dislipidemias 2025",
        recommendation_grade_es="Clase I · Nivel A",
        grade_note_key="ESC_IA",
        clinical_rationale_es="Estatina consolidada para reducción de c-LDL; pravastatina y pitavastatina presentan menor interacción con CYP3A4.",
        patient_plain_es="Medicamento habitual de primera línea para controlar el colesterol; tu médico elige la intensidad según tu riesgo cardiovascular.",
    )
    add_group(
        ("ezetimibe",),
        guideline_id="dyslipidemia_esc_eas_2025",
        condition_label_es="Dislipidemia y Prevención Cardiovascular",
        treatment_line_code="second_line",
        treatment_line_label_es="2.ª línea / Combinación precoz con estatina",
        guideline_short_es="ESC / EAS Dislipidemias 2025",
        recommendation_grade_es="Clase I · Nivel B",
        grade_note_key="ESC_IB",
        clinical_rationale_es="Complemento oral de primera elección añadido a estatina cuando no se alcanza la meta de c-LDL o en intolerancia parcial.",
        patient_plain_es="Suele sumarse a una estatina (o usarse si esta no se tolera bien) para alcanzar la meta de colesterol LDL.",
    )
    add_group(
        ("bempedoic acid", "fenofibrate", "omega 3"),
        guideline_id="dyslipidemia_esc_eas_2025",
        condition_label_es="Dislipidemia y Triglicéridos Elevados",
        treatment_line_code="third_line_special",
        treatment_line_label_es="3.ª línea / Casos especiales o intolerancia",
        guideline_short_es="ESC / EAS Dislipidemias 2025",
        recommendation_grade_es="Clase IIa · Nivel B",
        grade_note_key="ESC_IIaB",
        clinical_rationale_es="Alternativa o complemento en intolerancia a estatinas (ácido bempedoico) o hipertrigliceridemia seleccionada (fenofibrato/omega-3).",
        patient_plain_es="Opción complementaria utilizada en situaciones específicas de colesterol o triglicéridos cuando las opciones iniciales no bastan.",
    )
    add_group(
        ("gemfibrozil",),
        guideline_id="dyslipidemia_esc_eas_2025",
        condition_label_es="Hipertrigliceridemia (cautela con estatinas)",
        treatment_line_code="avoid_caution",
        treatment_line_label_es="Evitar combinado con estatinas",
        guideline_short_es="ESC / EAS Dislipidemias 2025",
        recommendation_grade_es="Clase III (en combinación con estatina)",
        grade_note_key="ESC_III",
        clinical_rationale_es="Aumenta el riesgo de miopatía/rabdomiólisis combinado con estatinas; las guías prefieren fenofibrato si se requiere fibrato.",
        patient_plain_es="Requiere precaución especial si se junta con medicamentos para el colesterol (estatinas); conviene revisarlo con el médico.",
    )

    # 2. Diabetes T2 (ADA 2026)
    add_group(
        ("metformin",),
        guideline_id="diabetes_t2_ada_2026",
        condition_label_es="Diabetes Mellitus Tipo 2",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (pilar inicial de referencia)",
        guideline_short_es="ADA Standards of Care 2026",
        recommendation_grade_es="Grado A",
        grade_note_key="ADA_A",
        clinical_rationale_es="Pilar inicial por eficacia glucémica, bajo riesgo de hipoglucemia y costo; vigilar TFGe y vitamina B12 en uso prolongado.",
        patient_plain_es="Es el medicamento de inicio más habitual y respaldado para controlar el azúcar en diabetes tipo 2.",
        secondary_matches_es=("Seguridad renal (ajustar si TFGe <45 mL/min) · KDIGO 2024 · Buenas prácticas",),
    )
    add_group(
        ("semaglutide", "tirzepatide", "liraglutide", "dulaglutide", "lixisenatide"),
        guideline_id="diabetes_t2_ada_2026",
        condition_label_es="Diabetes Mellitus Tipo 2",
        treatment_line_code="first_line_comorbidity",
        treatment_line_label_es="1.ª línea (en riesgo CV / ERC / peso) · 2.ª línea tras metformina",
        guideline_short_es="ADA Standards of Care 2026",
        recommendation_grade_es="Grado A",
        grade_note_key="ADA_A",
        clinical_rationale_es="Agonista GLP-1/GIP con beneficio demostrado en control glucémico, peso y reducción de eventos cardiovasculares (y renales en semaglutida).",
        patient_plain_es="Opción de alto respaldo científico en diabetes tipo 2, especialmente valorada cuando también se busca proteger el corazón, los riñones o el peso.",
        secondary_matches_es=("Protección cardiorrenal en ERC diabética · KDIGO / ADA 2024–2026 · Grado A",),
    )
    add_group(
        ("empagliflozin", "dapagliflozin"),
        guideline_id="diabetes_t2_ada_2026",
        condition_label_es="Diabetes Tipo 2 · Insuficiencia Cardíaca · ERC",
        treatment_line_code="first_line_comorbidity",
        treatment_line_label_es="1.ª línea (cardiorrenal en DM2, IC y ERC)",
        guideline_short_es="ADA 2026 · KDIGO 2024 · ESC IC 2023",
        recommendation_grade_es="Grado A · KDIGO 1A · ESC Clase I-A",
        grade_note_key="KDIGO_1A",
        clinical_rationale_es="Inhibidor SGLT2 con evidencia sólida independiente de la HbA1c basal para protección renal, insuficiencia cardíaca y diabetes tipo 2.",
        patient_plain_es="Medicamento de primera línea con respaldo muy alto tanto para diabetes como para proteger el corazón y los riñones.",
        secondary_matches_es=(
            "Pilar de 1.ª línea en Insuficiencia Cardíaca · ESC 2023 · Clase I · Nivel A",
            "1.ª línea de nefroprotección en ERC · KDIGO 2024 · Recomendación 1A",
        ),
    )
    add_group(
        ("sitagliptin", "linagliptin", "vildagliptin", "saxagliptin", "gliclazide", "glimepiride", "repaglinide", "pioglitazone"),
        guideline_id="diabetes_t2_ada_2026",
        condition_label_es="Diabetes Mellitus Tipo 2",
        treatment_line_code="second_line",
        treatment_line_label_es="2.ª línea / Intensificación glucémica",
        guideline_short_es="ADA Standards of Care 2026",
        recommendation_grade_es="Grado A–B",
        grade_note_key="ADA_B",
        clinical_rationale_es="Opción de adición para control glucémico cuando no se alcanzan metas con terapias de primera línea o según tolerabilidad y acceso.",
        patient_plain_es="Suele utilizarse como apoyo o alternativa junto a otros tratamientos para mantener estable el nivel de azúcar.",
    )
    add_group(
        ("glibenclamide",),
        guideline_id="diabetes_t2_ada_2026",
        condition_label_es="Diabetes Mellitus Tipo 2 (vigilar hipoglucemia)",
        treatment_line_code="avoid_caution",
        treatment_line_label_es="2.ª línea · Evitar en mayores/ERC (hipoglucemia)",
        guideline_short_es="ADA Standards of Care 2026",
        recommendation_grade_es="Grado B (precaución en mayores)",
        grade_note_key="ADA_B",
        clinical_rationale_es="Sulfonilurea de vida media larga asociada a mayor riesgo de hipoglucemia grave; en mayores o ERC las guías favorecen alternativas más seguras.",
        patient_plain_es="Ayuda a bajar el azúcar, pero puede producir bajones de azúcar (hipoglucemia), sobre todo en personas mayores o con función renal baja.",
    )
    add_group(
        ("insulin",),
        guideline_id="diabetes_t2_ada_2026",
        condition_label_es="Diabetes Mellitus (Tipo 1 y Tipo 2)",
        treatment_line_code="third_line_special",
        treatment_line_label_es="1.ª línea en DM1 · Intensificación / descompensación en DM2",
        guideline_short_es="ADA Standards of Care 2026",
        recommendation_grade_es="Grado A",
        grade_note_key="ADA_A",
        clinical_rationale_es="Terapia esencial en DM1 y en DM2 con hiperglucemia marcada, síntomas catabólicos o metas no logradas con terapias previas.",
        patient_plain_es="Tratamiento clave con respaldo sólido cuando el organismo necesita apoyo directo de insulina para regular el azúcar.",
    )

    # 3. Hypertension (ESC 2024)
    add_group(
        ("enalapril", "lisinopril", "ramipril", "perindopril", "losartan", "valsartan", "candesartan", "irbesartan", "olmesartan", "telmisartan"),
        guideline_id="hypertension_esc_2024",
        condition_label_es="Hipertensión Arterial",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (bloqueo SRAA · habitual en combinación)",
        guideline_short_es="ESC Hipertensión 2024",
        recommendation_grade_es="Clase I · Nivel A",
        grade_note_key="ESC_IA",
        clinical_rationale_es="IECA o ARA-II de primera línea para control tensional y protección de órgano blanco (renal y cardiovascular).",
        patient_plain_es="Es una de las opciones principales de inicio para controlar la presión arterial y proteger el corazón y los riñones.",
        secondary_matches_es=("1.ª línea de nefroprotección en ERC con albuminuria · KDIGO 2024 · 1A",),
    )
    add_group(
        ("amlodipine", "nifedipine", "lercanidipine", "hydrochlorothiazide", "chlorthalidone", "indapamide"),
        guideline_id="hypertension_esc_2024",
        condition_label_es="Hipertensión Arterial",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (combinado con IECA/ARA-II o monoterapia)",
        guideline_short_es="ESC Hipertensión 2024",
        recommendation_grade_es="Clase I · Nivel A",
        grade_note_key="ESC_IA",
        clinical_rationale_es="Calcioantagonista dihidropiridínico o diurético tipo tiazida de primera línea, habitualmente combinado con bloqueo SRAA.",
        patient_plain_es="Opción de primera línea muy respaldada para controlar la presión arterial, sola o combinada con otra familia.",
    )
    add_group(
        ("spironolactone", "eplerenone"),
        guideline_id="heart_failure_af_esc",
        condition_label_es="Insuficiencia Cardíaca · Hipertensión Resistente",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea en IC-FEr · 4.ª línea en HTA resistente",
        guideline_short_es="ESC IC 2023 · ESC Hipertensión 2024",
        recommendation_grade_es="Clase I · Nivel A (IC) · Clase IIa-B (HTA)",
        grade_note_key="ESC_IA",
        clinical_rationale_es="Antagonista mineralocorticoide pilar en IC-FEr y elección preferente como cuarto fármaco en hipertensión resistente (vigilar K+ y TFGe).",
        patient_plain_es="Medicamento clave para proteger el corazón o ayudar cuando la presión arterial es difícil de controlar; requiere controles periódicos de potasio.",
        secondary_matches_es=("Hipertensión resistente (4.ª línea) · ESC 2024 · Clase IIa · Nivel B",),
    )
    add_group(
        ("bisoprolol", "carvedilol", "metoprolol", "nebivolol"),
        guideline_id="heart_failure_af_esc",
        condition_label_es="Insuficiencia Cardíaca · FA · Hipertensión con indicación CV",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea en IC-FEr y control de frecuencia en FA",
        guideline_short_es="ESC IC 2023 · ESC FA 2024 · ESC HTA 2024",
        recommendation_grade_es="Clase I · Nivel A",
        grade_note_key="ESC_IA",
        clinical_rationale_es="Betabloqueador cardioselectivo/con evidencia modificadora en IC-FEr, cardiopatía isquémica y control de frecuencia cardíaca.",
        patient_plain_es="Opción principal de alto respaldo para proteger el corazón y regular los latidos; nunca debe suspenderse bruscamente.",
        secondary_matches_es=("Hipertensión con cardiopatía/FA · ESC 2024 · Clase I · Nivel A",),
    )
    add_group(
        ("labetalol", "methyldopa"),
        guideline_id="hypertension_esc_2024",
        condition_label_es="Hipertensión Arterial en Embarazo",
        treatment_line_code="first_line_comorbidity",
        treatment_line_label_es="1.ª línea en hipertensión gestacional (ESC 2024 · ACOG)",
        guideline_short_es="ESC Hipertensión 2024 · ACOG",
        recommendation_grade_es="Clase I (embarazo)",
        grade_note_key="ESC_IA",
        clinical_rationale_es="Labetalol y metildopa son referentes de seguridad y eficacia en hipertensión del embarazo y posparto.",
        patient_plain_es="Medicamento de primera elección para controlar la presión arterial de forma segura durante el embarazo.",
    )
    add_group(
        ("atenolol", "doxazosin"),
        guideline_id="hypertension_esc_2024",
        condition_label_es="Hipertensión Arterial (Línea Complementaria)",
        treatment_line_code="third_line_special",
        treatment_line_label_es="Línea complementaria en HTA / perfiles específicos (ESC 2024)",
        guideline_short_es="ESC Hipertensión 2024",
        recommendation_grade_es="Clase IIa–IIb (complemento)",
        grade_note_key="ESC_IIaB",
        clinical_rationale_es="Alternativas complementarias en HTA cuando existen indicaciones específicas (ej. HPB con doxazosina; control de frecuencia con atenolol evitando su uso en embarazo por restricción de crecimiento fetal).",
        patient_plain_es="Medicamento complementario para controlar la presión arterial en situaciones particulares definidas por tu médico.",
    )

    # 4. Heart Failure & Atrial Fibrillation (ESC)
    add_group(
        ("sacubitril/valsartan",),
        guideline_id="heart_failure_af_esc",
        condition_label_es="Insuficiencia Cardíaca con FE Reducida (IC-FEr)",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (uno de los 4 pilares en IC-FEr)",
        guideline_short_es="ESC Insuficiencia Cardíaca 2021/2023",
        recommendation_grade_es="Clase I · Nivel B",
        grade_note_key="ESC_IB",
        clinical_rationale_es="ARNI modificador de pronóstico en IC-FEr; requiere lavado estricto de 36 h al cambiar desde un IECA.",
        patient_plain_es="Uno de los medicamentos centrales más modernos para fortalecer y proteger el corazón en insuficiencia cardíaca.",
    )
    add_group(
        ("apixaban", "rivaroxaban", "dabigatran", "edoxaban"),
        guideline_id="heart_failure_af_esc",
        condition_label_es="Fibrilación Auricular no Valvular · Prevención de Trombosis",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (anticoagulante oral directo preferente)",
        guideline_short_es="ESC Fibrilación Auricular 2024",
        recommendation_grade_es="Clase I · Nivel A",
        grade_note_key="ESC_IA",
        clinical_rationale_es="Anticoagulante oral directo preferido frente a antagonistas de vitamina K en FA no valvular por perfil de seguridad hemorrágica intracraneal.",
        patient_plain_es="Anticoagulante moderno de primera línea para prevenir coágulos y ACV; debe tomarse con constancia sin olvidar tomas.",
    )
    add_group(
        ("warfarin", "acenocoumarol"),
        guideline_id="heart_failure_af_esc",
        condition_label_es="Anticoagulación (Válvula Mecánica / FA / Trombosis)",
        treatment_line_code="second_line",
        treatment_line_label_es="1.ª línea en válvula mecánica · Alternativa en FA no valvular",
        guideline_short_es="ESC Fibrilación Auricular 2024",
        recommendation_grade_es="Clase I · Nivel A (valvular) · Nivel B",
        grade_note_key="ESC_IA",
        clinical_rationale_es="Anticoagulante obligatorio en prótesis valvulares mecánicas y estenosis mitral moderada-grave; exige control regular de INR.",
        patient_plain_es="Anticoagulante muy eficaz que requiere controles periódicos de sangre (INR) y constancia con alimentos ricos en vitamina K.",
        secondary_matches_es=("Farmacogenómica CYP2C9 / VKORC1 · CPIC Nivel A",),
    )
    add_group(
        ("furosemide", "torasemide"),
        guideline_id="heart_failure_af_esc",
        condition_label_es="Insuficiencia Cardíaca / Congestión Hídrica",
        treatment_line_code="second_line",
        treatment_line_label_es="Control de congestión (diurético de asa)",
        guideline_short_es="ESC Insuficiencia Cardíaca 2021/2023",
        recommendation_grade_es="Clase I · Nivel C (alivio congestivo)",
        grade_note_key="ESC_IB",
        clinical_rationale_es="Diurético de asa recomendado para aliviar retención de líquidos y disnea congestiva, ajustando a la menor dosis que mantenga euvolemia.",
        patient_plain_es="Ayuda a eliminar el exceso de líquido para respirar mejor y reducir hinchazón; suele vigilarse el potasio y la función renal.",
    )
    add_group(
        ("amiodarone", "flecainide", "propafenone", "sotalol", "dronedarone", "ivabradine", "digoxin", "diltiazem", "verapamil"),
        guideline_id="heart_failure_af_esc",
        condition_label_es="Control del Ritmo o Frecuencia Cardíaca (FA / IC)",
        treatment_line_code="third_line_special",
        treatment_line_label_es="2.ª / 3.ª línea (control ritmo/frecuencia bajo seguimiento)",
        guideline_short_es="ESC FA 2024 · ESC IC 2023",
        recommendation_grade_es="Clase I–IIa según cardiopatía",
        grade_note_key="ESC_IIaB",
        clinical_rationale_es="Fármaco de control de ritmo o frecuencia cuya selección exige verificar cardiopatía estructural, QTc basal y función renal.",
        patient_plain_es="Medicamento especializado para ayudar a mantener ordenado el ritmo o la velocidad del corazón bajo seguimiento médico.",
    )

    # 5. CKD specific (KDIGO 2024)
    add_group(
        ("finerenone",),
        guideline_id="ckd_kdigo_2024",
        condition_label_es="Enfermedad Renal Crónica Diabética con Albuminuria",
        treatment_line_code="second_line",
        treatment_line_label_es="2.ª línea aditiva (nefroprotección sobre SRAA + iSGLT2)",
        guideline_short_es="KDIGO ERC 2024 · ADA 2026",
        recommendation_grade_es="Recomendación 2A (KDIGO) · Grado A (ADA)",
        grade_note_key="KDIGO_1B",
        clinical_rationale_es="Antagonista mineralocorticoide no esteroideo que reduce progresión renal y eventos CV en ERC diabética con potasio controlado.",
        patient_plain_es="Medicamento protector adicional para cuidar los riñones y el corazón en personas con diabetes; requiere vigilar el potasio.",
    )

    # 6. Allergic Rhinitis & Chronic Urticaria (ARIA / EAACI 2024) — FIXES CETIRIZINE!
    add_group(
        ("cetirizine", "levocetirizine", "loratadine", "desloratadine", "fexofenadine", "bilastine", "rupatadine"),
        guideline_id="allergic_rhinitis_urticaria_aria",
        condition_label_es="Rinitis Alérgica y Urticaria Crónica",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (antihistamínico H1 2.ª generación no sedante)",
        guideline_short_es="ARIA Rinitis · EAACI Urticaria 2024",
        recommendation_grade_es="GRADE Recomendación fuerte · Certeza alta",
        grade_note_key="GRADE_STRONG_HIGH",
        clinical_rationale_es="Antihistamínico H1 de 2.ª generación preferido frente a 1.ª generación por eficacia sintomática con baja sedación y sin carga anticolinérgica relevante.",
        patient_plain_es="Es una opción habitual de primera línea con respaldo científico alto para aliviar alergias nasales o ronchas sin dar el sueño fuerte de los antialérgicos antiguos.",
    )
    add_group(
        ("azelastine",),
        guideline_id="allergic_rhinitis_urticaria_aria",
        condition_label_es="Rinitis Alérgica",
        treatment_line_code="second_line",
        treatment_line_label_es="1.ª / 2.ª línea tópica nasal (inicio rápido)",
        guideline_short_es="ARIA Rinitis Alérgica",
        recommendation_grade_es="GRADE Recomendación fuerte · Certeza moderada",
        grade_note_key="GRADE_STRONG_MOD",
        clinical_rationale_es="Antihistamínico intranasal de inicio rápido; especialmente eficaz combinado con corticoide intranasal en rinitis moderada-grave.",
        patient_plain_es="Spray antialérgico de acción rápida directamente en la nariz; suele combinarse con corticoide nasal si la alergia persiste.",
    )
    add_group(
        ("chlorpheniramine", "diphenhydramine", "hydroxyzine"),
        guideline_id="allergic_rhinitis_urticaria_aria",
        condition_label_es="Alergia / Urticaria (1.ª generación sedante)",
        treatment_line_code="avoid_caution",
        treatment_line_label_es="Evitar como rutina (sedación / carga anticolinérgica)",
        guideline_short_es="ARIA · EAACI 2024 · Seguridad Geriátrica",
        recommendation_grade_es="GRADE Recomendación fuerte en contra de uso rutinario",
        grade_note_key="GRADE_STRONG_HIGH",
        clinical_rationale_es="Antihistamínico sedante de 1.ª generación desaconsejado como rutina por somnolencia, alteración psicomotora y riesgo de confusión/caídas en mayores.",
        patient_plain_es="Antialérgico antiguo que produce bastante sueño y sequedad; las guías suelen preferir opciones modernas no sedantes como cetirizina o loratadina.",
    )

    # 7. Asthma (GINA 2025) & COPD (GOLD 2025)
    add_group(
        ("budesonide", "beclometasone", "formoterol"),
        guideline_id="asthma_gina_2025",
        condition_label_es="Asma Bronquial (y EPOC seleccionado)",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (base antiinflamatoria Track 1 GINA)",
        guideline_short_es="GINA Asma 2025",
        recommendation_grade_es="Evidencia A",
        grade_note_key="GINA_A",
        clinical_rationale_es="Corticoide inhalado / combinación ICS-formoterol recomendada como vía preferente para reducir inflamación y exacerbaciones graves.",
        patient_plain_es="Inhalador antiinflamatorio de primera línea con respaldo científico muy alto para controlar el asma y prevenir crisis.",
    )
    add_group(
        ("fluticasone", "mometasone"),
        guideline_id="asthma_gina_2025",
        condition_label_es="Asma Bronquial · Rinitis Alérgica (si es spray nasal)",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea controladora (inhalado en asma · nasal en rinitis)",
        guideline_short_es="GINA Asma 2025 · ARIA Rinitis",
        recommendation_grade_es="Evidencia A · GRADE Fuerte",
        grade_note_key="GINA_A",
        clinical_rationale_es="Corticoide tópico de primera línea en control de asma (inhalado) o rinitis alérgica moderada-grave (intranasal); enjuagar boca tras uso inhalado.",
        patient_plain_es="Medicamento antiinflamatorio de primera línea muy respaldado para mantener desinflamados los bronquios o la nariz según la presentación.",
        secondary_matches_es=("1.ª línea en Rinitis Alérgica persistente (presentación intranasal) · ARIA · GRADE Fuerte",),
    )
    add_group(
        ("salmeterol", "vilanterol"),
        guideline_id="asthma_gina_2025",
        condition_label_es="Asma (siempre con ICS) · EPOC",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea en EPOC · Combinado con ICS en asma",
        guideline_short_es="GINA 2025 · GOLD 2025",
        recommendation_grade_es="Evidencia A",
        grade_note_key="GOLD_A",
        clinical_rationale_es="Broncodilatador LABA de mantenimiento; en asma nunca debe usarse en monoterapia sin corticoide inhalado concomitante.",
        patient_plain_es="Broncodilatador diario de acción prolongada que ayuda a mantener abiertos los bronquios; en asma siempre va acompañado de corticoide inhalado.",
    )
    add_group(
        ("tiotropium", "umeclidinium", "glycopyrronium"),
        guideline_id="copd_gold_2025",
        condition_label_es="EPOC (Enfermedad Pulmonar Obstructiva Crónica)",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea de mantenimiento (broncodilatador LAMA)",
        guideline_short_es="GOLD EPOC 2025",
        recommendation_grade_es="Evidencia A",
        grade_note_key="GOLD_A",
        clinical_rationale_es="Antimuscarínico inhalado de acción prolongada (LAMA) base en mantenimiento de EPOC para disminuir disnea y exacerbaciones.",
        patient_plain_es="Inhalador diario de primera línea con respaldo muy alto para mantener abiertos los bronquios en EPOC.",
    )
    add_group(
        ("salbutamol", "ipratropium"),
        guideline_id="asthma_gina_2025",
        condition_label_es="Asma / EPOC (Alivio rápido de rescate)",
        treatment_line_code="rescue_symptomatic",
        treatment_line_label_es="Rescate puntual (no usar solo sin controlador en asma)",
        guideline_short_es="GINA 2025 · GOLD 2025",
        recommendation_grade_es="Evidencia A (nunca monoterapia SABA en asma)",
        grade_note_key="GINA_A",
        clinical_rationale_es="Broncodilatador de acción corta para alivio sintomático puntual; el uso >2 veces/semana en asma sugiere inflamación no controlada.",
        patient_plain_es="Sirve para alivio rápido de falta de aire puntual, pero si se necesita con frecuencia conviene revisar un inhalador controlador con el médico.",
    )
    add_group(
        ("montelukast",),
        guideline_id="asthma_gina_2025",
        condition_label_es="Asma / Rinitis Alérgica (coadyuvante)",
        treatment_line_code="second_line",
        treatment_line_label_es="2.ª línea / Coadyuvante (vigilar ánimo y sueño)",
        guideline_short_es="GINA 2025 · ARIA",
        recommendation_grade_es="Evidencia B (inferior a ICS · alerta regulatoria)",
        grade_note_key="GINA_B",
        clinical_rationale_es="Antagonista de leucotrienos menos eficaz que corticoides inhalados/nasales; FDA/AEMPS recomiendan vigilar cambios de ánimo, pesadillas o agitación.",
        patient_plain_es="Opción complementaria en alergia o asma; conviene avisar al médico si aparecen cambios de ánimo, pesadillas o nerviosismo.",
    )
    add_group(
        ("prednisone", "prednisolone"),
        guideline_id="asthma_gina_2025",
        condition_label_es="Exacerbaciones Inflamatorias / Asma Aguda",
        treatment_line_code="third_line_special",
        treatment_line_label_es="Ciclos cortos en crisis agudas (evitar uso crónico evitable)",
        guideline_short_es="GINA 2025 · Práctica Clínica",
        recommendation_grade_es="Evidencia A (ciclo corto en crisis)",
        grade_note_key="GINA_A",
        clinical_rationale_es="Corticoide sistémico eficaz en ciclos breves de exacerbación aguda; el uso prolongado requiere vigilancia metabólica, ósea y descenso gradual.",
        patient_plain_es="Antiinflamatorio potente muy útil en ciclos cortos para brotes agudos; si se toma más de 1–2 semanas, nunca se suspende de golpe.",
    )

    # 8. H. pylori (Maastricht VI)
    add_group(
        ("bismuth subcitrate", "bismuth subsalicylate", "tetracycline"),
        guideline_id="h_pylori_maastricht_vi",
        condition_label_es="Infección por Helicobacter pylori",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea empírica (terapia cuádruple con bismuto)",
        guideline_short_es="Consenso Maastricht VI",
        recommendation_grade_es="GRADE Recomendación fuerte · Certeza alta",
        grade_note_key="GRADE_STRONG_HIGH",
        clinical_rationale_es="Componente clave de la terapia cuádruple con bismuto (10–14 días), recomendada en regiones con resistencia alta o desconocida a claritromicina.",
        patient_plain_es="Forma parte del esquema combinado de primera línea más efectivo para eliminar la bacteria Helicobacter pylori.",
    )
    add_group(
        ("vonoprazan", "fexuprazan", "tegoprazan"),
        guideline_id="h_pylori_maastricht_vi",
        condition_label_es="Enfermedad Ácido-Péptica / Erradicación H. pylori",
        treatment_line_code="first_line",
        treatment_line_label_es="Supresión ácida potente (P-CAB · ERGE / H. pylori)",
        guideline_short_es="Maastricht VI · Gastroenterología",
        recommendation_grade_es="GRADE Recomendación fuerte · Certeza moderada-alta",
        grade_note_key="GRADE_STRONG_MOD",
        clinical_rationale_es="Bloqueador ácido competitivo de potasio (P-CAB) con supresión ácida sostenida y menor variabilidad por polimorfismos CYP2C19.",
        patient_plain_es="Protector gástrico moderno que controla el ácido de forma rápida y sostenida; se usa tanto en reflujo como en esquemas contra H. pylori.",
    )

    # 9. Common Outpatient Infections (WHO AWaRe / IDSA)
    add_group(
        ("amoxicillin", "clavulanic acid", "nitrofurantoin", "fosfomycin", "cephalexin", "cefadroxil", "doxycycline", "metronidazole", "sulfamethoxazole", "trimethoprim", "clindamycin"),
        guideline_id="common_infections_who_aware_idsa",
        condition_label_es="Infecciones Ambulatorias Frecuentes",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (OMS AWaRe Grupo Access)",
        guideline_short_es="OMS Libro Antibióticos AWaRe · IDSA",
        recommendation_grade_es="GRADE Recomendación fuerte (Grupo Access)",
        grade_note_key="GRADE_STRONG_HIGH",
        clinical_rationale_es="Antibiótico del grupo Access priorizado por espectro dirigido, eficacia probada y menor presión de resistencia antimicrobiana.",
        patient_plain_es="Antibiótico de primera elección para infecciones frecuentes según la OMS; completa todos los días indicados por tu médico.",
    )
    add_group(
        ("azithromycin", "clarithromycin", "erythromycin", "cefuroxime"),
        guideline_id="common_infections_who_aware_idsa",
        condition_label_es="Infecciones Respiratorias / Alternativa en Alergia",
        treatment_line_code="second_line",
        treatment_line_label_es="2.ª línea / Uso vigilado (OMS AWaRe Grupo Watch)",
        guideline_short_es="OMS AWaRe · IDSA",
        recommendation_grade_es="Grupo Watch · Revisar interacciones CYP3A4 / QTc",
        grade_note_key="GRADE_CONDITIONAL",
        clinical_rationale_es="Antibiótico del grupo Watch reservado a indicaciones específicas o alergia betalactámica; revisar interacciones metabólicas y QTc.",
        patient_plain_es="Antibiótico de uso específico (por ejemplo en ciertas infecciones respiratorias o alergia a penicilina); conviene revisar cruces con remedios diarios.",
    )
    add_group(
        ("ciprofloxacin", "levofloxacin", "moxifloxacin"),
        guideline_id="common_infections_who_aware_idsa",
        condition_label_es="Infecciones Bacterianas Seleccionadas",
        treatment_line_code="avoid_caution",
        treatment_line_label_es="2.ª / 3.ª línea · Reservar (OMS Watch · alerta FDA/EMA)",
        guideline_short_es="OMS AWaRe · Alertas FDA / EMA / AEMPS",
        recommendation_grade_es="Reservar si existen alternativas Access",
        grade_note_key="GRADE_STRONG_MOD",
        clinical_rationale_es="Fluoroquinolona restringida por agencias regulatorias a infecciones sin alternativa más segura debido a riesgo tendinoso, neurológico y QTc.",
        patient_plain_es="Antibiótico potente que se reserva para infecciones concretas; avisa de inmediato si sientes dolor en tendones o tobillos.",
    )
    add_group(
        ("valacyclovir", "acyclovir", "fluconazole"),
        guideline_id="common_infections_who_aware_idsa",
        condition_label_es="Infecciones Virales (Herpes) o Micóticas Ambulatorias",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea dirigida (antiviral / antifúngico)",
        guideline_short_es="IDSA / Práctica Infectológica",
        recommendation_grade_es="GRADE Recomendación fuerte",
        grade_note_key="GRADE_STRONG_MOD",
        clinical_rationale_es="Tratamiento dirigido de primera línea para infecciones herpéticas o candidiásicas seleccionadas; revisar hidratación renal y cruces CYP (fluconazol).",
        patient_plain_es="Tratamiento específico de primera elección para este tipo de infección; respeta la duración y revisa posibles cruces si tomas remedios crónicos.",
    )

    # 10. HIV & TB (WHO Consolidated)
    add_group(
        ("dolutegravir", "bictegravir", "tenofovir disoproxil", "tenofovir alafenamide", "lamivudine", "emtricitabine"),
        guideline_id="hiv_tb_who_consolidated",
        condition_label_es="Terapia Antirretroviral (VIH / PrEP)",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea global (esquema basado en INSTI)",
        guideline_short_es="OMS Guías Consolidadas VIH 2024–2025",
        recommendation_grade_es="GRADE Recomendación fuerte · Certeza alta",
        grade_note_key="GRADE_STRONG_HIGH",
        clinical_rationale_es="Componente esencial de esquemas de primera línea (TLD o BIC/FTC/TAF) por alta barrera a resistencia y perfil favorable.",
        patient_plain_es="Parte del tratamiento estándar de primera línea recomendado a nivel mundial por su gran eficacia y buena tolerancia.",
    )
    add_group(
        ("rifampin", "isoniazid", "pyrazinamide", "ethambutol"),
        guideline_id="hiv_tb_who_consolidated",
        condition_label_es="Tuberculosis Sensible",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (esquema combinado estándar RHZE)",
        guideline_short_es="OMS Guías Consolidadas TB 2024–2025",
        recommendation_grade_es="GRADE Recomendación fuerte · Certeza alta",
        grade_note_key="GRADE_STRONG_HIGH",
        clinical_rationale_es="Fármaco núcleo del tratamiento curativo de primera línea de tuberculosis; exige control hepático y revisión estricta de interacciones (rifampicina).",
        patient_plain_es="Medicamento indispensable del tratamiento de primera línea contra la tuberculosis; es vital no saltar dosis y revisar cualquier remedio adicional.",
    )
    add_group(
        ("abacavir", "efavirenz", "doravirine", "rilpivirine", "darunavir", "atazanavir", "lopinavir", "ritonavir", "cobicistat", "elvitegravir", "zidovudine", "rifabutin"),
        guideline_id="hiv_tb_who_consolidated",
        condition_label_es="VIH / Tuberculosis (alternativa o 2.ª línea)",
        treatment_line_code="second_line",
        treatment_line_label_es="2.ª línea / Alternativa supervisada por especialista",
        guideline_short_es="OMS Guías Consolidadas VIH & TB",
        recommendation_grade_es="GRADE Recomendación condicional / Especialista",
        grade_note_key="GRADE_CONDITIONAL",
        clinical_rationale_es="Opción alternativa o de segunda línea seleccionada según resistencias, HLA-B*57:01 (abacavir) o interacciones concomitantes.",
        patient_plain_es="Opción especializada elegida por tu equipo tratante según tus exámenes previos y compatibilidad con otros tratamientos.",
    )

    # 11. Pharmacogenomics High-Impact (CPIC CC0 / FDA / AEMPS)
    add_group(
        ("clopidogrel",),
        guideline_id="pgx_cpic_fda_aemps",
        condition_label_es="Prevención Cardiovascular Antiagregante (CYP2C19)",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea antiagregante (requiere bioactivación CYP2C19)",
        guideline_short_es="CPIC CYP2C19 (CC0) · ESC / FDA",
        recommendation_grade_es="CPIC Nivel A (Fuerte)",
        grade_note_key="CPIC_A",
        clinical_rationale_es="Profármaco dependiente de CYP2C19: evitar inhibidores fuertes (omeprazol/esomeprazol) y valorar alternativa en metabolizadores lentos.",
        patient_plain_es="Ayuda a prevenir coágulos en arterias; para que se active bien, conviene evitar mezclarlo con omeprazol o esomeprazol.",
    )
    add_group(
        ("codeine", "tramadol", "tamoxifen"),
        guideline_id="pgx_cpic_fda_aemps",
        condition_label_es="Analgesia / Oncología dependiente de CYP2D6",
        treatment_line_code="second_line",
        treatment_line_label_es="Fármaco sensible a CYP2D6 (fenoconversión / genética)",
        guideline_short_es="CPIC CYP2D6 (CC0) · FDA / AEMPS",
        recommendation_grade_es="CPIC Nivel A (Fuerte)",
        grade_note_key="CPIC_A",
        clinical_rationale_es="Requiere activación vía CYP2D6; metabolizadores lentos o inhibidores fuertes (fluoxetina/paroxetina/bupropión) reducen notablemente su eficacia.",
        patient_plain_es="Su efecto depende de una enzima (CYP2D6) que puede cambiar por genética o por otros medicamentos que tomas al mismo tiempo.",
    )
    add_group(
        ("capecitabine", "fluorouracil", "azathioprine", "mercaptopurine", "carbamazepine", "oxcarbazepine", "phenytoin", "tacrolimus", "irinotecan", "voriconazole"),
        guideline_id="pgx_cpic_fda_aemps",
        condition_label_es="Medicina de Precisión · Biomarcador Farmacogenómico",
        treatment_line_code="third_line_special",
        treatment_line_label_es="Terapia especializada con biomarcador CPIC / AEMPS",
        guideline_short_es="CPIC (CC0) · FDA · AEMPS MUH 16/2024",
        recommendation_grade_es="CPIC Nivel A (Fuerte)",
        grade_note_key="CPIC_A",
        clinical_rationale_es="Fármaco con asociación gen-toxicidad o ajuste de dosis accionable (DPYD, TPMT/NUDT15, HLA-B, CYP3A5 o CYP2C19).",
        patient_plain_es="Medicamento especializado donde la genética o exámenes de control ayudan a ajustar la dosis de forma mucho más segura.",
    )
    add_group(
        ("citalopram", "escitalopram", "sertraline", "paroxetine"),
        guideline_id="pgx_cpic_fda_aemps",
        condition_label_es="Salud Mental · Ansiedad y Depresión (ISRS · CYP2C19/2D6)",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea antidepresiva/ansiolítica (revisar CYP y QT)",
        guideline_short_es="CPIC ISRS (CC0) · Guías de Psiquiatría",
        recommendation_grade_es="CPIC Nivel A (Fuerte)",
        grade_note_key="CPIC_A",
        clinical_rationale_es="ISRS de primera línea en trastornos depresivos y de ansiedad; dosis máxima y riesgo de interacciones dependen de CYP2C19/CYP2D6 y QTc.",
        patient_plain_es="Tratamiento habitual de primera línea para ansiedad o depresión; suele tardar algunas semanas en mostrar su beneficio completo y no se suspende de golpe.",
    )

    # 12. Ambulatory Core: Thyroid, Gout, Osteoporosis, Geriatrics
    add_group(
        ("levothyroxine",),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Hipotiroidismo",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea (terapia hormonal de reemplazo estándar)",
        guideline_short_es="ATA Hipotiroidismo · Práctica Clínica",
        recommendation_grade_es="Recomendación fuerte · Evidencia alta",
        grade_note_key="ATA_STRONG",
        clinical_rationale_es="Monoterapia de elección en hipotiroidismo; mantener constancia horaria, separar ≥4 h de calcio/hierro y controlar TSH a las 6–8 semanas.",
        patient_plain_es="Es el tratamiento estándar de primera línea para la tiroides; tomarlo siempre en las mismas condiciones y lejos del calcio o hierro mejora su efecto.",
    )
    add_group(
        ("methimazole",),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Hipertiroidismo",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea antitiroidea (salvo 1.er trimestre embarazo)",
        guideline_short_es="ATA Hipertiroidismo",
        recommendation_grade_es="Recomendación fuerte",
        grade_note_key="ATA_STRONG",
        clinical_rationale_es="Antitiroideo oral preferente en hipertiroidismo no gestacional; vigilar fiebre o dolor de garganta agudo (alerta hematológica).",
        patient_plain_es="Tratamiento habitual de primera línea para regular la tiroides acelerada; avisa al médico si aparece fiebre o dolor fuerte de garganta.",
    )
    add_group(
        ("allopurinol",),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Gota Crónica / Hiperuricemia",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea hipouricemiante (inicio gradual)",
        guideline_short_es="ACR Gota · CPIC HLA-B*58:01",
        recommendation_grade_es="Recomendación fuerte · CPIC Nivel A",
        grade_note_key="ATA_STRONG",
        clinical_rationale_es="Primera línea para reducir ácido úrico a meta (<6 mg/dL) incluso en ERC, iniciando a dosis baja; no suspender durante un brote agudo.",
        patient_plain_es="Es el medicamento principal para prevenir ataques de gota a largo plazo; no se suspende aunque aparezca un brote puntual.",
        secondary_matches_es=("Biomarcador HLA-B*58:01 (riesgo cutáneo grave) · CPIC Nivel A",),
    )
    add_group(
        ("colchicine",),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Gota Aguda / Profilaxis de Brotes",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea en brote agudo y profilaxis de gota (ACR · ajuste renal/CYP3A4)",
        guideline_short_es="ACR Gota · Seguridad Renal/CYP3A4",
        recommendation_grade_es="Recomendación fuerte (dosis bajas)",
        grade_note_key="GRADE_STRONG_MOD",
        clinical_rationale_es="Colchicina a dosis bajas trata y previene brotes de gota; ajustar estrictamente en ERC y evitar inhibidores potentes CYP3A4/P-gp (claritromicina, ciclosporina).",
        patient_plain_es="Frena los brotes dolorosos de gota o evita que reaparezcan al iniciar tratamiento crónico; respeta exactamente la dosis indicada y avisa si tomas antibióticos.",
    )
    add_group(
        ("febuxostat",),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Gota Crónica / Hiperuricemia (2.ª Línea)",
        treatment_line_code="second_line",
        treatment_line_label_es="2.ª línea hipouricemiante crónica en gota (ACR)",
        guideline_short_es="ACR Gota",
        recommendation_grade_es="Recomendación condicional (si intolerancia a alopurinol)",
        grade_note_key="GRADE_STRONG_MOD",
        clinical_rationale_es="Alternativa hipouricemiante cuando alopurinol está contraindicado, no se tolera o existe riesgo HLA-B*58:01; valorar perfil cardiovascular.",
        patient_plain_es="Reduce el ácido úrico a largo plazo cuando alopurinol no es adecuado para tu caso; no se suspende durante un brote agudo.",
    )
    add_group(
        ("alendronate",),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Osteoporosis y Salud Ósea (Bifosfonato Oral)",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea oral en osteoporosis (bifosfonato · toma en ayunas)",
        guideline_short_es="Guías de Osteoporosis · USPSTF",
        recommendation_grade_es="Recomendación fuerte · Evidencia alta",
        grade_note_key="ATA_STRONG",
        clinical_rationale_es="Bifosfonato oral de primera línea para reducir fracturas vertebrales y de cadera; verificar TFGe ≥35 mL/min y calcemia.",
        patient_plain_es="Fortalece los huesos para prevenir fracturas; tómalo en ayunas con un vaso de agua simple y permanece erguido al menos 30 minutos.",
    )
    add_group(
        ("denosumab", "teriparatide"),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Osteoporosis de Alto / Muy Alto Riesgo",
        treatment_line_code="second_line",
        treatment_line_label_es="2.ª línea / terapia especializada en osteoporosis de alto riesgo",
        guideline_short_es="Guías de Osteoporosis · Endocrine Society",
        recommendation_grade_es="Recomendación fuerte · Evidencia alta",
        grade_note_key="ATA_STRONG",
        clinical_rationale_es="Terapia antirresortiva (denosumab c/6 meses exactos, sin suspensión brusca) o anabólica (teriparatida) en osteoporosis de alto/muy alto riesgo de fractura.",
        patient_plain_es="Tratamiento especializado para fortalecer huesos frágiles; respeta puntualmente las fechas de aplicación y coordina cualquier cambio con tu médico.",
    )
    add_group(
        ("calcium carbonate", "vitamin d"),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Salud Ósea · Suplementación de Soporte",
        treatment_line_code="rescue_symptomatic",
        treatment_line_label_es="Soporte nutricional óseo / adyuvante en osteoporosis",
        guideline_short_es="Guías de Osteoporosis · Endocrine Society",
        recommendation_grade_es="Soporte adyuvante estándar",
        grade_note_key="ATA_STRONG",
        clinical_rationale_es="Aporte basal de calcio y vitamina D para asegurar mineralización ósea y acompañar terapias antirresortivas; separar sales de calcio ≥2–4 h de levotiroxina y quinolonas.",
        patient_plain_es="Aporta minerales o vitamina esenciales para la salud de tus huesos; si tomas calcio, tómalo con comidas y sepáralo al menos 2 a 4 horas de levotiroxina o ciertos antibióticos.",
    )
    add_group(
        ("omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole"),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Reflujo Gastroesofágico / Protección Gástrica (IBP)",
        treatment_line_code="first_line",
        treatment_line_label_es="1.ª línea en ERGE/úlcera · Revisar necesidad en uso crónico",
        guideline_short_es="Gastroenterología · CPIC CYP2C19 · Deprescripción",
        recommendation_grade_es="Evidencia alta (corto plazo) · Reevaluar uso crónico",
        grade_note_key="GRADE_STRONG_MOD",
        clinical_rationale_es="Inhibidor de bomba de protones eficaz en ERGE, úlcera y gastroprotección indicada; reevaluar periódicamente si persiste indicación y vigilar B12/Mg.",
        patient_plain_es="Muy eficaz para controlar la acidez y proteger el estómago; si lo tomas hace muchos meses, conviene confirmar en consulta si sigue siendo necesario.",
        secondary_matches_es=("Farmacogenómica CYP2C19 · CPIC Nivel A",),
    )
    add_group(
        ("diazepam", "clonazepam", "lorazepam", "alprazolam", "zolpidem", "zopiclone", "amitriptyline", "clomipramine", "oxybutynin", "quetiapine", "risperidone", "haloperidol"),
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        condition_label_es="Sueño, Ansiedad o Síntomas SNC (revisar en mayores ≥65)",
        treatment_line_code="avoid_caution",
        treatment_line_label_es="Uso acotado · Revisar riesgo de sedación y caídas",
        guideline_short_es="Seguridad Geriátrica FDA / AEMPS · Deprescripción",
        recommendation_grade_es="Cautela en adultos mayores · Descenso gradual supervisado",
        grade_note_key="GRADE_STRONG_MOD",
        clinical_rationale_es="Fármaco con acción sedante o anticolinérgica relevante; en mayores de 65 años se recomienda revisar periódicamente la dosis mínima eficaz y nunca suspender bruscamente.",
        patient_plain_es="Puede aliviar síntomas específicos, pero también producir sueño o inestabilidad al caminar; nunca se deja de golpe y conviene revisarlo en cada control.",
    )

    return roles


DRUG_GUIDELINE_ROLES: dict[str, DrugGuidelineRoleSpec] = _build_drug_guideline_roles()
DRUG_GUIDELINE_ROLES_MULTI: dict[str, list[DrugGuidelineRoleSpec]] = {
    k: [v] for k, v in DRUG_GUIDELINE_ROLES.items()
}


def _hydrate_treatment_line_packs() -> None:
    from app.data.guideline_registry import apply_packs_to_treatment_lines

    apply_packs_to_treatment_lines(
        GUIDELINE_ENRICHMENT,
        DRUG_GUIDELINE_ROLES,
        DRUG_GUIDELINE_ROLES_MULTI,
        GRADE_SYSTEM_NOTES,
        GuidelineEnrichmentSpec,
        TreatmentLineSpec,
        DrugGuidelineRoleSpec,
    )


_hydrate_treatment_line_packs()
