"""Dual-lens Laboratory & Diagnostic Reference Catalog (17 high-impact outpatient exams).

REGULATORY ARCHITECTURE (STRICTLY NO-SaMD):
- FDA CDS Guidance (2022 / rev. Jan 2026) & EU MDR MDCG 2019-11 Rev. 1 (June 2025).
- ZERO patient numeric lab value inputs, ZERO algorithmic patient-specific dose calculations,
  ZERO imperative prescribing or discontinuation commands.
- Professional lens: Regimen-indexed glass-box reference matrix of published guideline & SmPC
  thresholds with verifiable external citations.
- Patient & Caregiver lens: 6-block anti-nocebo health literacy & pre-analytical "Día de Examen"
  guide designed to prevent false readings, unnecessary panic, and abrupt treatment withdrawal.
- Stable `exam_id` and `bracket_id` keys prepared for v2.0.0 multilingual (ES/EN/PT) overlays.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class LabBracketSpec:
    bracket_id: str
    bracket_label_es: str
    severity_tone: str  # "normal" | "caution" | "warning" | "critical"
    clinical_meaning_es: str
    drug_considerations_es: str
    source_citation_es: str


@dataclass(frozen=True)
class LabExamSpec:
    exam_id: str
    category_code: str  # "organ_safety" | "therapeutic_monitoring" | "efficacy_control" | "micronutrients"
    category_label_es: str
    priority_rank: int  # Lower = higher clinical urgency when matched to a regimen
    title_clinical_es: str
    title_patient_es: str
    short_code: str
    typical_timing_es: str
    trigger_drug_inns: tuple[str, ...]
    trigger_indications: tuple[str, ...] = ()
    trigger_on_ckd: bool = False
    trigger_on_hepatic: bool = False
    trigger_on_older_adult_polypharmacy: bool = False
    # Patient & Caregiver 6-block anti-nocebo health literacy
    one_sentence_es: str = ""
    what_it_is_es: str = ""
    what_it_is_not_es: str = ""
    hold_pill_until_after_draw: bool = False
    hold_pill_instruction_es: str | None = None
    fasting_required_es: str = "Consultar con el laboratorio si el pedido incluye glucosa o triglicéridos."
    exam_day_prep_steps_es: tuple[str, ...] = ()
    expected_timeline_es: str = ""
    do_not_stop_reminder_es: str = ""
    doctor_questions_es: tuple[str, ...] = ()
    # Professional No-SaMD glass-box reference matrix
    reference_brackets: tuple[LabBracketSpec, ...] = ()
    reference_source_label_es: str = ""
    reference_source_url: str = ""
    evidence_year: int = 2024


LAB_EXAMS_CATALOG: tuple[LabExamSpec, ...] = (
    # 1. Tacrolimus Trough (C0) — Highest narrow-TI pre-analytical impact
    LabExamSpec(
        exam_id="tacrolimus_trough",
        category_code="therapeutic_monitoring",
        category_label_es="Monitorización de Nivel en Sangre (Margen Estrecho)",
        priority_rank=10,
        title_clinical_es="Tacrolimus Valle (C0 en sangre total EDTA)",
        title_patient_es="Nivel de Tacrolimus en sangre (antes de la dosis)",
        short_code="Tac C0",
        typical_timing_es="Frecuente al inicio, tras cada cambio de dosis o al añadir/retirar inhibidores o inductores CYP3A4",
        trigger_drug_inns=("tacrolimus", "cyclosporine", "sirolimus", "everolimus"),
        one_sentence_es="Mide cuánta defensa inmunosupresora queda en tu sangre justo antes de la siguiente dosis, para proteger el órgano trasplantado sin dañar riñones ni nervios.",
        what_it_is_es="Un control de precisión («valle C0») que permite confirmar que el medicamento está en la zona exacta de equilibrio entre protección y seguridad.",
        what_it_is_not_es="No es un examen de «todo o nada» que por sí solo indique rechazo ni intoxicación irreversible; un valor fuera de meta suele deberse a la hora de la toma o a otro remedio añadido.",
        hold_pill_until_after_draw=True,
        hold_pill_instruction_es="Lleva tu dosis de la mañana de Tacrolimus/inmunosupresor en un estuche y tómala INMEDIATAMENTE DESPUÉS de la extracción de sangre (a las 12 h o 24 h exactas desde tu última toma).",
        fasting_required_es="No requiere ayuno estricto para el nivel valle, pero mantén el mismo patrón de comidas de siempre.",
        exam_day_prep_steps_es=(
            "NO tomes tu dosis de la mañana antes de llegar al laboratorio: si la tomas antes, el resultado saldrá falsamente altísimo.",
            "Lleva el comprimido contigo y tómalo apenas termine la toma de muestra.",
            "Anota la hora exacta en que tomaste la última dosis ayer y la hora de la extracción hoy.",
            "Evita pomelo/toronja y hierba de San Juan; avisa al equipo si empezaste algún antibiótico, antifúngico o suplemento esta semana.",
        ),
        expected_timeline_es="Los niveles en sangre reflejan cambios de dosis o interacciones en pocos días (habitualmente 3–5 días hasta estabilizarse).",
        do_not_stop_reminder_es="Nunca omitas ni reduzcas por tu cuenta un inmunosupresor tras ver un resultado en el portal del laboratorio: comunícalo ese mismo día a tu equipo de trasplante.",
        doctor_questions_es=(
            "¿Cuál es mi rango valle objetivo exacto de Tacrolimus en esta etapa de mi tratamiento?",
            "Si me indican un antibiótico o antifúngico en urgencias, ¿cuándo debería adelantar el control de nivel en sangre?",
            "¿Debo mantener siempre el mismo laboratorio/marca comercial de mi inmunosupresor?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="tac_target",
                bracket_label_es="Rango valle objetivo individualizado (C0)",
                severity_tone="normal",
                clinical_meaning_es="El rango objetivo varía según órgano trasplantado, tiempo post-trasplante y esquema inmunosupresor concomitante (frecuentemente 4–12 ng/mL según protocolo).",
                drug_considerations_es="Verificar siempre que la extracción se realizó realmente en valle (12 h en liberación inmediata, 24 h en liberación prolongada) y sin cambio reciente de marca bioequivalente.",
                source_citation_es="Fichas técnicas EMA/FDA Tacrolimus · CPIC CYP3A5",
            ),
            LabBracketSpec(
                bracket_id="tac_low",
                bracket_label_es="Nivel por debajo del rango objetivo",
                severity_tone="warning",
                clinical_meaning_es="Aumenta el riesgo de rechazo agudo o infraterapia.",
                drug_considerations_es="Descartar olvidos de dosis, toma irregular respecto a comidas ricas en grasa, diarrea/vómitos, metabolizador CYP3A5 expresor o coadministración de inductores CYP3A4 (rifampicina, carbamazepina, fenitoína, hierba de San Juan).",
                source_citation_es="FDA DailyMed / AEMPS SmPC Tacrolimus",
            ),
            LabBracketSpec(
                bracket_id="tac_high",
                bracket_label_es="Nivel por encima del rango objetivo",
                severity_tone="critical",
                clinical_meaning_es="Mayor riesgo de nefrotoxicidad aguda, hiperkalemia, temblor, cefalea, hipertensión y neurotoxicidad.",
                drug_considerations_es="Descartar error pre-analítico (toma matinal antes de la extracción) e inhibidores potentes CYP3A4/P-gp (claritromicina, eritromicina, fluconazol, voriconazol, itraconazol, paxlovid/ritonavir, diltiazem, pomelo). Evaluar creatinina y K+.",
                source_citation_es="FDA DailyMed / AEMPS SmPC Tacrolimus",
            ),
        ),
        reference_source_label_es="FDA DailyMed · AEMPS CIMA SmPC · CPIC CYP3A5",
        reference_source_url="https://cpicpgx.org/guidelines/guideline-for-tacrolimus-and-cyp3a5/",
        evidence_year=2024,
    ),

    # 2. Lithium Trough (C0 12h)
    LabExamSpec(
        exam_id="lithium_trough",
        category_code="therapeutic_monitoring",
        category_label_es="Monitorización de Nivel en Sangre (Margen Estrecho)",
        priority_rank=12,
        title_clinical_es="Litemia (Litio sérico valle a las 12 h)",
        title_patient_es="Nivel de Litio en sangre (Litemia)",
        short_code="Litio C0",
        typical_timing_es="5–7 días tras ajuste de dosis, luego cada 3–6 meses (o antes ante deshidratación o cambio de fármacos)",
        trigger_drug_inns=("lithium",),
        one_sentence_es="Mide con precisión cuánto litio hay en tu sangre para mantener estable el estado de ánimo evitando efectos tóxicos.",
        what_it_is_es="Un análisis que evalúa la concentración real de litio exactamente 12 horas después de tu dosis nocturna.",
        what_it_is_not_es="No mide tu estado emocional ni «si te estás portando bien»; el nivel cambia fácilmente con el calor, la hidratación, la sal o ciertos analgésicos.",
        hold_pill_until_after_draw=True,
        hold_pill_instruction_es="Si tomas litio por la mañana, espera a hacerte la extracción primero (idealmente 12 horas tras tu dosis de la noche anterior) y toma tu dosis matinal después.",
        fasting_required_es="No requiere ayuno estricto; mantén tu hidratación normal con agua.",
        exam_day_prep_steps_es=(
            "Programa la extracción de sangre exactamente 12 horas después de tu última dosis nocturna de litio.",
            "No tomes la dosis de la mañana (si tienes toma matinal) hasta después de sacar la muestra.",
            "No hagas dietas drásticas sin sal ni restrinjas líquidos en los días previos: la deshidratación sube bruscamente el litio.",
            "Avisa al médico si tomaste antiinflamatorios (ibuprofeno, naproxeno, diclofenaco) o diuréticos recientemente.",
        ),
        expected_timeline_es="Tras cambiar la dosis, el nuevo equilibrio en sangre tarda aproximadamente 5 a 7 días en reflejarse en la litemia.",
        do_not_stop_reminder_es="No suspendas el litio de golpe por tu cuenta ante un resultado alto o bajo; consulta pronto con tu psiquiatra (y acude a urgencias si hay temblor grueso, vómitos repetidos, confusión o inestabilidad al caminar).",
        doctor_questions_es=(
            "¿Qué rango de litemia buscamos mantener en mi fase actual del tratamiento?",
            "¿Qué analgésico seguro puedo usar para un dolor de cabeza o fiebre sin subir el litio?",
            "¿Cada cuánto debemos controlar también mi función renal (creatinina) y tiroides (TSH)?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="li_maint",
                bracket_label_es="0.6 – 0.8 mEq/L (Mantenimiento habitual)",
                severity_tone="normal",
                clinical_meaning_es="Rango de referencia frecuentemente empleado en mantenimiento de trastorno bipolar en adultos (en adultos mayores suelen usarse rangos en el extremo inferior).",
                drug_considerations_es="Mantener hidratación estable y vigilancia periódica de TFGe, TSH y calcemia.",
                source_citation_es="FDA DailyMed / AEMPS SmPC Carbonato de Litio",
            ),
            LabBracketSpec(
                bracket_id="li_upper",
                bracket_label_es="0.8 – 1.2 mEq/L (Fase aguda / límite superior)",
                severity_tone="caution",
                clinical_meaning_es="Rango descrito en episodios maníacos agudos; en terapia crónica o en mayores de 65 años aumenta la probabilidad de temblor, poliuria y deterioro renal.",
                drug_considerations_es="Revisar si se añadió un AINE, tiazida (HCTZ), IECA o ARA-II, o si existió deshidratación/diarrea.",
                source_citation_es="FDA DailyMed / AEMPS SmPC Carbonato de Litio",
            ),
            LabBracketSpec(
                bracket_id="li_toxic",
                bracket_label_es="> 1.2 – 1.5 mEq/L (Zona de riesgo de toxicidad)",
                severity_tone="critical",
                clinical_meaning_es="Asociado a toxicidad neurológica, gastrointestinal y renal (temblor grosero, ataxia, disartria, confusión, vómitos).",
                drug_considerations_es="Correlacionar siempre con clínica y hora real de extracción (descartar toma previa a la muestra) + evaluar función renal y electrolitos de forma prioritaria.",
                source_citation_es="FDA DailyMed / AEMPS SmPC Carbonato de Litio",
            ),
        ),
        reference_source_label_es="FDA DailyMed · AEMPS CIMA SmPC Litio",
        reference_source_url="https://dailymed.nlm.nih.gov/dailymed/",
        evidence_year=2024,
    ),

    # 3. INR (Warfarin / Acenocoumarol)
    LabExamSpec(
        exam_id="inr",
        category_code="therapeutic_monitoring",
        category_label_es="Monitorización de Coagulación",
        priority_rank=15,
        title_clinical_es="INR (Razón Internacional Normalizada / Tiempo de Protrombina)",
        title_patient_es="Control de INR (coagulación de la sangre)",
        short_code="INR",
        typical_timing_es="Periódico según estabilidad, y a los 3–5 días tras añadir o retirar antibióticos, antifúngicos o analgésicos",
        trigger_drug_inns=("warfarin", "acenocoumarol"),
        trigger_indications=("anticoagulation",),
        one_sentence_es="Mide cuánto tarda tu sangre en coagular para protegerte de trombos sin aumentar innecesariamente el riesgo de sangrados.",
        what_it_is_es="Un número estandarizado mundialmente que indica si tu anticoagulante (warfarina o acenocumarol) está haciendo el efecto justo.",
        what_it_is_not_es="Un INR ligeramente alto o bajo no significa que tengas una enfermedad nueva ni que debas eliminar todas las verduras verdes de tu dieta.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Puedes mantener tu toma habitual (generalmente en la tarde/noche) según tu calendario de anticoagulación.",
        fasting_required_es="No requiere ayuno estricto (a menos que te pidan otros exámenes el mismo día).",
        exam_day_prep_steps_es=(
            "Lleva tu carnet o esquema semanal de anticoagulación anotado con las últimas dosis tomadas.",
            "No elimines de golpe verduras de hoja verde (espinaca, acelga, brócoli): la clave es comer una cantidad constante cada semana.",
            "Avisa al equipo si en los últimos 7 días tomaste antibióticos, paracetamol en dosis altas por varios días, antiinflamatorios, hierbas o alcohol.",
            "Si notas moretones sin golpe, sangrado de encías persistente o heces negras pegajosas, infórmalo de inmediato.",
        ),
        expected_timeline_es="El INR tarda entre 3 y 5 días en reflejar completamente un cambio de dosis o una interacción con un medicamento nuevo.",
        do_not_stop_reminder_es="Nunca cambies ni suspendas tus pastillas de warfarina/acenocumarol por tu cuenta al ver el resultado; espera la pauta ajustada de tu policlínico o médico.",
        doctor_questions_es=(
            "¿Cuál es mi rango meta de INR (habitualmente 2.0–3.0, o 2.5–3.5 en ciertas válvulas)?",
            "Como me indicaron un medicamento nuevo esta semana, ¿debo adelantar mi próximo control de INR en 3–5 días?",
            "Si alguna vez olvido una dosis nocturna, ¿qué protocolo debo seguir?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="inr_low",
                bracket_label_es="INR < 2.0 (Subterapéutico habitual)",
                severity_tone="warning",
                clinical_meaning_es="Menor protección frente a eventos tromboembólicos en fibrilación auricular o tromboembolismo venoso.",
                drug_considerations_es="Revisar adherencia, aumento súbito de ingesta de vitamina K o inicio de inductores enzimáticos (rifampicina, carbamazepina, fenitoína, hierba de San Juan).",
                source_citation_es="ESC FA 2024 · FDA/AEMPS SmPC Warfarina/Acenocumarol",
            ),
            LabBracketSpec(
                bracket_id="inr_target",
                bracket_label_es="INR 2.0 – 3.0 (Rango terapéutico estándar)",
                severity_tone="normal",
                clinical_meaning_es="Rango de referencia habitual en fibrilación auricular no valvular y TEV (prótesis valvulares mecánicas específicas pueden tener metas distintas, ej. 2.5–3.5).",
                drug_considerations_es="Mantener estabilidad dietaria y reevaluar INR en 3–5 días si se añade cualquier antimicrobiano, amiodarona, azol o AINE.",
                source_citation_es="ESC FA 2024 · Guías de Anticoagulación",
            ),
            LabBracketSpec(
                bracket_id="inr_mod_high",
                bracket_label_es="INR 3.1 – 4.5 (Supraterapéutico moderado)",
                severity_tone="warning",
                clinical_meaning_es="Riesgo creciente de sangrado mucocutáneo o digestivo; requiere revisión clínica del esquema semanal.",
                drug_considerations_es="Investigar inhibidores CYP2C9/3A4 añadidos recientemente (cotrimoxazol, metronidazol, fluconazol, claritromicina, amiodarona, miconazol en gel oral) o cuadros febriles/ayuno.",
                source_citation_es="ESC FA 2024 · AEMPS SmPC",
            ),
            LabBracketSpec(
                bracket_id="inr_high",
                bracket_label_es="INR > 4.5 o cualquier sangrado activo",
                severity_tone="critical",
                clinical_meaning_es="Riesgo elevado de hemorragia mayor (especialmente gastrointestinal o intracraneal); requiere evaluación médica prioritaria.",
                drug_considerations_es="Las guías describen valoración urgente de signos de sangrado, revisión de interacciones precipitantes y medidas de reversión según clínica y protocolos locales.",
                source_citation_es="ESC FA 2024 · Guías Internacionales de Anticoagulación",
            ),
        ),
        reference_source_label_es="ESC FA 2024 · FDA DailyMed · AEMPS CIMA",
        reference_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Atrial-Fibrillation",
        evidence_year=2024,
    ),

    # 4. Digoxin Level
    LabExamSpec(
        exam_id="digoxin_level",
        category_code="therapeutic_monitoring",
        category_label_es="Monitorización de Nivel en Sangre (Margen Estrecho)",
        priority_rank=18,
        title_clinical_es="Digoxinemia (Nivel sérico de Digoxina)",
        title_patient_es="Nivel de Digoxina en sangre",
        short_code="Digoxina",
        typical_timing_es="Ante cambio de dosis, deterioro renal, adición de inhibidores P-gp o síntomas compatibles",
        trigger_drug_inns=("digoxin",),
        one_sentence_es="Comprueba que la digoxina ayude al ritmo de tu corazón sin acumularse de más, especialmente si los riñones trabajan más lento.",
        what_it_is_es="Un examen de sangre tomado antes de la dosis del día para evitar que la digoxina pase a niveles molestos o tóxicos.",
        what_it_is_not_es="No reemplaza el control del pulso ni del potasio: con potasio bajo, la digoxina puede dar molestias incluso con un nivel «normal».",
        hold_pill_until_after_draw=True,
        hold_pill_instruction_es="Saca la muestra ANTES de tomar tu pastilla de digoxina de ese día (deben haber pasado al menos 6–8 horas, idealmente 12–24 h, desde la última dosis).",
        fasting_required_es="No requiere ayuno estricto.",
        exam_day_prep_steps_es=(
            "Espera a que te extraigan la sangre antes de tomar la digoxina de esa mañana (tomarla antes distorsiona por completo la fase de distribución).",
            "Avisa si sientes náuseas nuevas, pérdida de apetito, pulso muy lento o visión borrosa/amarillenta.",
            "Conviene revisar el resultado siempre junto con creatinina (riñón) y potasio/magnesio.",
        ),
        expected_timeline_es="Por su vida media prolongada (especialmente en mayores o ERC), un ajuste tarda 7–14 días en alcanzar nuevo estado estable.",
        do_not_stop_reminder_es="No suspendas la digoxina por tu cuenta sin consultar, salvo que un profesional indique pausa tras evaluar tus síntomas o resultado.",
        doctor_questions_es=(
            "¿Mi potasio y función renal están en un rango seguro para mi dosis actual de digoxina?",
            "¿Algún antibiótico o antiarrítmico de mi lista puede hacer que la digoxina se acumule?",
            "¿Qué frecuencia de pulso o síntomas deben hacerme consultar antes de tiempo?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="dig_opt",
                bracket_label_es="0.5 – 0.9 ng/mL (Rango óptimo en IC)",
                severity_tone="normal",
                clinical_meaning_es="Rango preferente descrito por guías de insuficiencia cardíaca por mejor balance beneficio/seguridad.",
                drug_considerations_es="Verificar siempre K+ y Mg2+: la hipokalemia por diuréticos potencia la toxicidad digitálica aun con niveles dentro de rango.",
                source_citation_es="ESC Insuficiencia Cardíaca · FDA/AEMPS SmPC Digoxina",
            ),
            LabBracketSpec(
                bracket_id="dig_border",
                bracket_label_es="1.0 – 1.2 ng/mL (Zona límite superior)",
                severity_tone="caution",
                clinical_meaning_es="Margen estrecho, especialmente en adultos mayores, bajo peso o TFGe reducida.",
                drug_considerations_es="Revisar inhibidores P-gp (amiodarona, verapamilo, diltiazem, claritromicina, itraconazol, espironolactona) y tendencia de TFGe.",
                source_citation_es="ESC IC · FDA DailyMed Digoxina",
            ),
            LabBracketSpec(
                bracket_id="dig_high",
                bracket_label_es="> 1.2 – 2.0 ng/mL (Riesgo de intoxicación digitálica)",
                severity_tone="critical",
                clinical_meaning_es="Riesgo significativo de bradiarritmias, bloqueo AV, taquiarritmias, náuseas/vómitos, confusión y alteraciones visuales.",
                drug_considerations_es="Confirmar que no hubo toma previa reciente (<6–8 h), valorar ECG, potasio sérico y función renal de forma prioritaria.",
                source_citation_es="FDA DailyMed / AEMPS SmPC Digoxina",
            ),
        ),
        reference_source_label_es="ESC IC · FDA DailyMed · AEMPS CIMA",
        reference_source_url="https://dailymed.nlm.nih.gov/dailymed/",
        evidence_year=2024,
    ),

    # 5. QTc Interval (ECG)
    LabExamSpec(
        exam_id="qtc_ecg",
        category_code="organ_safety",
        category_label_es="Seguridad Cardíaca",
        priority_rank=20,
        title_clinical_es="Electrocardiograma (Intervalo QTc y Ritmo Cardíaco)",
        title_patient_es="Electrocardiograma (control del ritmo eléctrico QTc)",
        short_code="ECG / QTc",
        typical_timing_es="Basal y 1–2 semanas tras iniciar o combinar fármacos que prolongan el QTc",
        trigger_drug_inns=(
            "amiodarone", "sotalol", "dronedarone", "flecainide", "propafenone", "ranolazine",
            "clarithromycin", "erythromycin", "azithromycin", "levofloxacin", "moxifloxacin", "ciprofloxacin",
            "haloperidol", "quetiapine", "ziprasidone", "chlorpromazine", "levomepromazine", "risperidone", "paliperidone",
            "citalopram", "escitalopram", "amitriptyline", "clomipramine", "ondansetron", "domperidone",
            "fluconazole", "voriconazole", "hydroxychloroquine", "nilotinib", "ribociclib", "osimertinib", "fingolimod", "siponimod",
        ),
        trigger_indications=("arrhythmia",),
        one_sentence_es="Es una foto rápida y sin dolor de la electricidad de tu corazón para confirmar que el tiempo de recarga entre latidos (QTc) está en zona segura.",
        what_it_is_es="Un registro sencillo de 2 minutos que permite saber si tus medicamentos dejan descansar el ritmo eléctrico del corazón normalmente.",
        what_it_is_not_es="Que te pidan un electrocardiograma preventivo NO significa que tengas un problema grave del corazón; es un chequeo de rutina cuando coinciden ciertos remedios.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Toma tus medicamentos habituales como siempre antes del electrocardiograma.",
        fasting_required_es="No requiere ayuno.",
        exam_day_prep_steps_es=(
            "Evita aplicarte cremas o aceites corporales en el pecho, muñecas y tobillos esa mañana para que los parches se adhieran bien.",
            "Lleva ropa cómoda de dos piezas (blusa o camisa fácil de abrir).",
            "Avisa si recientemente tuviste diarrea fuerte, vómitos o tomas diuréticos: el potasio o magnesio bajos alargan el QTc.",
            "Acude a urgencias de inmediato si presentas desmayo real (síncope) o palpitaciones rápidas con mareo intenso.",
        ),
        expected_timeline_es="El efecto eléctrico aparece una vez que el medicamento alcanza niveles estables (de días a 1–2 semanas según el fármaco).",
        do_not_stop_reminder_es="No interrumpas antipsicóticos, antidepresivos ni antiarrítmicos por cuenta propia; comparte el trazado de ECG con tu médico para decidir si se mantiene o ajusta.",
        doctor_questions_es=(
            "¿Cuál fue mi valor de QTc en este electrocardiograma y respecto al previo?",
            "¿Conviene revisar también mi potasio y magnesio en sangre para proteger el ritmo cardíaco?",
            "Si en el futuro me recetan un antibiótico o remedio para náuseas, ¿cuáles debería avisar que eviten por mi QTc?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="qtc_norm",
                bracket_label_es="QTc < 450 ms (H) / < 460 ms (M)",
                severity_tone="normal",
                clinical_meaning_es="Rango de referencia basal habitual sin prolongación clínicamente relevante.",
                drug_considerations_es="Mantener electrolitos (K+, Mg2+) en rango normal y evitar sumar sin revisión nuevos fármacos con riesgo conocido de prolongación QT.",
                source_citation_es="AHA/ACC · Fichas Técnicas FDA/EMA/AEMPS",
            ),
            LabBracketSpec(
                bracket_id="qtc_border",
                bracket_label_es="QTc 470 – 499 ms (Zona de cautela)",
                severity_tone="warning",
                clinical_meaning_es="Prolongación moderada que incrementa la vulnerabilidad ante factores desencadenantes (hipokalemia, hipomagnesemia, bradicardia).",
                drug_considerations_es="Revisar carga combinada de fármacos prolongadores de QT e inhibidores metabólicos (ej. claritromicina/fluconazol), corregir K+ y Mg2+ y considerar alternativas con menor impacto QT.",
                source_citation_es="EMA / AEMPS Notas de Seguridad QTc · FDA Labeling",
            ),
            LabBracketSpec(
                bracket_id="qtc_crit",
                bracket_label_es="QTc ≥ 500 ms o aumento Δ ≥ 60 ms sobre basal",
                severity_tone="critical",
                clinical_meaning_es="Umbral clásico asociado a mayor riesgo de arritmia ventricular polimórfica (torsades de pointes).",
                drug_considerations_es="Las fichas técnicas FDA/EMA recomiendan reevaluación clínica prioritaria del esquema, corrección urgente de K+/Mg2+ y monitorización electrocardiográfica.",
                source_citation_es="FDA DailyMed · EMA EPAR · Guías Arritmias ESC",
            ),
        ),
        reference_source_label_es="ESC Arritmias · FDA DailyMed · EMA/AEMPS QTc",
        reference_source_url="https://www.ema.europa.eu/en/human-regulatory-overview",
        evidence_year=2024,
    ),

    # 6. Potassium (K+)
    LabExamSpec(
        exam_id="potassium",
        category_code="organ_safety",
        category_label_es="Seguridad Renal y Electrolitos",
        priority_rank=22,
        title_clinical_es="Potasio sérico (K+)",
        title_patient_es="Potasio en sangre (Electrolito clave del corazón)",
        short_code="K+",
        typical_timing_es="Basal y a las 2–4 semanas tras iniciar o ajustar IECA, ARA-II, espironolactona, finerenona o diuréticos",
        trigger_drug_inns=(
            "enalapril", "lisinopril", "ramipril", "perindopril",
            "losartan", "valsartan", "candesartan", "irbesartan", "olmesartan", "telmisartan", "sacubitril/valsartan",
            "spironolactone", "eplerenone", "finerenone", "potassium chloride", "trimethoprim", "sulfamethoxazole",
            "furosemide", "torasemide", "hydrochlorothiazide", "chlorthalidone", "indapamide", "digoxin", "abiraterone", "fludrocortisone",
        ),
        trigger_on_ckd=True,
        one_sentence_es="Mide el nivel de potasio que regula el impulso eléctrico del corazón y la fuerza de los músculos.",
        what_it_is_es="Un mineral esencial que varios medicamentos de la presión o del corazón pueden subir (IECA, ARA-II, espironolactona) o bajar (diuréticos).",
        what_it_is_not_es="Un valor ligeramente alto en el papel no siempre es real: apretar el puño al sacar la sangre puede inflar falsamente el potasio.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Toma tus remedios habituales con normalidad el día del examen.",
        fasting_required_es="No requiere ayuno solo por el potasio.",
        exam_day_prep_steps_es=(
            "TRAMPA PRE-ANALÍTICA CLAVE: NO abras y cierres repetidamente el puño («bombear») mientras tienes el torniquete puesto; eso libera potasio del músculo y da un resultado falsamente alto.",
            "Evita sales dietéticas «bajas en sodio» (sal de potasio / cloruro de potasio) si tomas IECA, ARA-II o espironolactona sin haberlo consultado.",
            "Avisa al médico si tuviste vómitos o diarrea recientes (pueden bajar o desbalancear el potasio).",
        ),
        expected_timeline_es="Los cambios en el potasio por medicamentos nuevos suelen evidenciarse entre 1 y 4 semanas después del inicio o ajuste.",
        do_not_stop_reminder_es="No suspendas tus remedios de presión o corazón de forma abrupta; si el informe marca un valor muy alto o bajo, contacta al equipo médico para confirmar si requiere repetir muestra o ajustar.",
        doctor_questions_es=(
            "¿Alguno de mis medicamentos tiende a subir o bajar el potasio y necesito algún cuidado con la dieta o sustitutos de sal?",
            "Si el potasio salió levemente elevado, ¿conviene repetir la muestra sin torniquete prolongado antes de cambiar mis remedios?",
            "¿Cuándo toca mi próximo control de electrolitos?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="k_low",
                bracket_label_es="K+ < 3.5 mEq/L (Hipokalemia)",
                severity_tone="warning",
                clinical_meaning_es="Aumenta el riesgo de calambres, debilidad, prolongación del QTc y toxicidad por digoxina.",
                drug_considerations_es="Frecuente con diuréticos de asa (furosemida/torasemida), tiazidas, laxantes o abiraterona; valorar también magnesio sérico (la hipomagnesemia dificulta corregir el K+).",
                source_citation_es="ESC HTA/IC 2024 · KDIGO 2024",
            ),
            LabBracketSpec(
                bracket_id="k_norm",
                bracket_label_es="K+ 3.5 – 5.0 mEq/L (Rango de referencia)",
                severity_tone="normal",
                clinical_meaning_es="Equilibrio electrolítico adecuado para continuidad habitual de terapia cardioprotectora y nefroprotectora.",
                drug_considerations_es="Repetir a las 2–4 semanas tras escalar dosis de IECA/ARA-II/ARNI, espironolactona o finerenona.",
                source_citation_es="KDIGO 2024 · ESC 2024",
            ),
            LabBracketSpec(
                bracket_id="k_mild",
                bracket_label_es="K+ 5.1 – 5.5 mEq/L (Hiperkalemia leve)",
                severity_tone="warning",
                clinical_meaning_es="Requiere verificar artefacto pre-analítico (hemólisis / bombeo de puño) y revisar fuentes ocultas de potasio antes de abandonar terapias modificadoras de pronóstico.",
                drug_considerations_es="Revisar sales de potasio, AINE, cotrimoxazol, suplementos herbales, ingesta dietaria excesiva y combinación IECA/ARA-II + MRA; KDIGO enfatiza medidas para preservar nefroprotección cuando es seguro.",
                source_citation_es="KDIGO 2024 CKD · ESC IC",
            ),
            LabBracketSpec(
                bracket_id="k_high",
                bracket_label_es="K+ > 5.5 / ≥ 6.0 mEq/L (Alerta clínica)",
                severity_tone="critical",
                clinical_meaning_es="Riesgo creciente de trastornos graves de conducción cardíaca y arritmias.",
                drug_considerations_es="Las guías describen evaluación clínica prioritaria, ECG para descartar cambios de membrana, confirmación sin hemólisis y revisión inmediata de fármacos ahorradores de potasio / cotrimoxazol / AINE.",
                source_citation_es="KDIGO 2024 · ESC 2024",
            ),
        ),
        reference_source_label_es="KDIGO 2024 · ESC HTA & IC 2024",
        reference_source_url="https://kdigo.org/guidelines/ckd-evaluation-and-management/",
        evidence_year=2024,
    ),

    # 7. eGFR & Serum Creatinine
    LabExamSpec(
        exam_id="egfr_creatinine",
        category_code="organ_safety",
        category_label_es="Seguridad Renal y Electrolitos",
        priority_rank=24,
        title_clinical_es="Función Renal: TFGe (CKD-EPI) y Creatinina sérica",
        title_patient_es="Función de los Riñones (Creatinina y TFGe)",
        short_code="TFGe / Cr",
        typical_timing_es="Basal, a las 2–4 semanas tras iniciar IECA/ARA-II/SGLT2, y cada 6–12 meses (más frecuente si ERC)",
        trigger_drug_inns=(
            "metformin", "enalapril", "lisinopril", "ramipril", "perindopril",
            "losartan", "valsartan", "candesartan", "irbesartan", "olmesartan", "telmisartan", "sacubitril/valsartan",
            "empagliflozin", "dapagliflozin", "finerenone", "spironolactone", "eplerenone",
            "furosemide", "torasemide", "hydrochlorothiazide", "chlorthalidone", "indapamide",
            "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin",
            "ibuprofen", "naproxen", "diclofenac", "ketorolac", "ketoprofen", "meloxicam", "celecoxib", "etoricoxib", "dexketoprofen",
            "allopurinol", "colchicine", "nitrofurantoin", "tenofovir disoproxil", "lithium", "digoxin", "gabapentin", "pregabalin", "methotrexate", "amikacin", "gentamicin", "acyclovir", "valacyclovir",
        ),
        trigger_on_ckd=True,
        one_sentence_es="Estima qué porcentaje de filtración tienen tus riñones para eliminar con seguridad los medicamentos que salen por la orina.",
        what_it_is_es="Un cálculo (TFGe) basado en la creatinina de tu sangre que sirve de «filtro de seguridad» para saber si tus dosis siguen siendo adecuadas.",
        what_it_is_not_es="Un descenso leve de la TFGe justo después de iniciar un remedio protector del riñón (como enalapril, losartán o empagliflozina) NO significa necesariamente daño renal: muchas veces es un ajuste de presión beneficioso.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Toma tus remedios crónicos habitualmente el día del examen, salvo que tu médico indique otra pauta.",
        fasting_required_es="No requiere ayuno estricto, pero evita comer una comida muy abundante en carne roja justo antes del examen.",
        exam_day_prep_steps_es=(
            "Bebe agua normalmente el día anterior y la mañana del examen: llegar deshidratado hace subir la creatinina artificialmente.",
            "Evita suplementos de creatina deportiva y comidas muy abundantes en carne cocida 24 h antes (pueden elevar la creatinina sin que el riñón haya empeorado).",
            "Avisa si tomaste antiinflamatorios de venta libre (ibuprofeno, naproxeno, ketorolaco) en los últimos días.",
            "Recuerda consultar en «días de enfermedad» (vómitos o diarrea intensa) si tomas metformina, IECA/ARA-II, diuréticos o SGLT2.",
        ),
        expected_timeline_es="El riñón responde rápido a cambios de hidratación o fármacos (días a 2–4 semanas); los controles de rutina en estabilidad suelen hacerse cada 6–12 meses.",
        do_not_stop_reminder_es="No suspendas tus protectores cardíacos o renales sin indicación médica; si ves un cambio en tu TFGe, compáralo con tus exámenes anteriores junto a tu médico.",
        doctor_questions_es=(
            "¿Cómo está mi tendencia de TFGe comparada con el control del año pasado?",
            "Con mi función renal actual, ¿todas las dosis de mis medicamentos (metformina, anticoagulantes, gota) siguen en rango seguro?",
            "¿Qué debo hacer con mis remedios si tengo un cuadro de diarrea o vómitos que me deshidrate?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="egfr_60",
                bracket_label_es="TFGe ≥ 60 mL/min/1.73 m²",
                severity_tone="normal",
                clinical_meaning_es="Filtración conservada (evaluar siempre junto a albuminuria uACR para estadificación completa KDIGO).",
                drug_considerations_es="Dosificación estándar para la mayoría de fármacos ambulatorios.",
                source_citation_es="KDIGO 2024 CKD",
            ),
            LabBracketSpec(
                bracket_id="egfr_45_59",
                bracket_label_es="TFGe 45 – 59 mL/min/1.73 m² (Estadio G3a)",
                severity_tone="caution",
                clinical_meaning_es="Descenso leve-moderado de filtración; vigilar fármacos de eliminación renal y evitar nefrotoxinas.",
                drug_considerations_es="Revisar dosis de ACOD según criterios de ficha técnica (edad/peso/Cr), vigilar AINE sistémicos, evaluar dosis máxima de metformina si tendencia descendente y ajustar gabapentinoides/alopurinol.",
                source_citation_es="KDIGO 2024 · Fichas Técnicas EMA/FDA",
            ),
            LabBracketSpec(
                bracket_id="egfr_30_44",
                bracket_label_es="TFGe 30 – 44 mL/min/1.73 m² (Estadio G3b)",
                severity_tone="warning",
                clinical_meaning_es="Descenso moderado-grave con acumulación significativa de múltiples fármacos ambulatorios.",
                drug_considerations_es="Metformina: fichas técnicas/ADA señalan revisar riesgo-beneficio, no iniciar de novo y considerar reducción de dosis máxima (p. ej. ≤1000 mg/día). Evitar AINE; ajustar ACOD, colchicina, alopurinol, pregabalina/gabapentina, sulfonilureas (evitar glibenclamida).",
                source_citation_es="KDIGO 2024 · ADA 2026 · FDA/AEMPS SmPC",
            ),
            LabBracketSpec(
                bracket_id="egfr_lt30",
                bracket_label_es="TFGe < 30 mL/min/1.73 m² (Estadio G4–G5)",
                severity_tone="critical",
                clinical_meaning_es="Enfermedad renal avanzada; alto riesgo de acidosis láctica, hemorragia, neurotoxicidad e hiperkalemia.",
                drug_considerations_es="Contraindicados/evitar según ficha técnica: metformina, nitrofurantoína, AINE, dabigatrán, glibenclamida, espironolactona (riesgo K+). iSGLT2 pueden iniciarse hasta TFGe ≥20 mL/min según etiqueta vigente y mantenerse bajo seguimiento nefrológico.",
                source_citation_es="KDIGO 2024 · ADA 2026 · FDA DailyMed / AEMPS",
            ),
        ),
        reference_source_label_es="KDIGO 2024 · ADA 2026 · FDA/AEMPS SmPC",
        reference_source_url="https://kdigo.org/guidelines/ckd-evaluation-and-management/",
        evidence_year=2024,
    ),

    # 8. CBC / Absolute Neutrophil Count (ANC / RAN)
    LabExamSpec(
        exam_id="cbc_anc",
        category_code="organ_safety",
        category_label_es="Seguridad Hematológica",
        priority_rank=26,
        title_clinical_es="Hemograma y Recuento Absoluto de Neutrófilos (RAN)",
        title_patient_es="Hemograma (defensas blancas y glóbulos rojos)",
        short_code="Hemograma / RAN",
        typical_timing_es="Según protocolo del fármaco (frecuente al inicio en clozapina/tiopurinas/metotrexato) o URGENTE ante fiebre/dolor de garganta",
        trigger_drug_inns=(
            "clozapine", "metamizole", "methimazole", "carbamazepine", "azathioprine", "mercaptopurine",
            "methotrexate", "sulfasalazine", "leflunomide", "capecitabine", "fluorouracil", "irinotecan",
            "palbociclib", "ribociclib", "venetoclax", "imatinib", "dasatinib", "tofacitinib", "mycophenolate", "zidovudine", "dapsone", "colchicine",
        ),
        one_sentence_es="Revisa tus glóbulos blancos (defensas contra infecciones), glóbulos rojos y plaquetas para detectar a tiempo si un medicamento está bajando las defensas.",
        what_it_is_es="Un conteo completo de las células de tu sangre; el número clave de defensas frente a bacterias se llama «neutrófilos» (RAN).",
        what_it_is_not_es="Una pequeña variación en los porcentajes de la hoja de laboratorio casi nunca es alarmante por sí sola; lo que importa es el recuento absoluto y cómo te sientes.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Puedes tomar tus medicamentos habituales el día del hemograma, salvo indicación expresa de tu hematólogo/oncólogo.",
        fasting_required_es="No requiere ayuno.",
        exam_day_prep_steps_es=(
            "SEÑAL DE ALARMA INMEDIATA (no esperar al control de rutina): si tomas metamizol, metimazol, clozapina, carbamazepina, metotrexato o quimioterapia oral y aparece FIEBRE, ESCALOFRÍOS, DOLOR DE GARGANTA SÚBITO o LLAGAS EN LA BOCA, acude a urgencias para un hemograma hoy mismo.",
            "Lleva anotados tus últimos hemogramas si te atiendes en más de un centro para ver la tendencia.",
        ),
        expected_timeline_es="Las bajas de neutrófilos pueden ocurrir de forma impredecible (metamizol/metimazol) o en las primeras semanas de inicio/escalada (clozapina, azatioprina, oncológicos).",
        do_not_stop_reminder_es="Ante un resultado alterado sin síntomas, comunícalo a tu médico antes de la próxima dosis; ante fiebre con dolor de garganta, acude a urgencias hoy mismo.",
        doctor_questions_es=(
            "¿Con qué frecuencia corresponde repetir mi hemograma con este tratamiento?",
            "¿Cuál es el valor mínimo de neutrófilos (RAN) con el que debemos avisar o pausar?",
            "Si aparece fiebre un fin de semana, ¿a qué urgencia debo acudir y qué medicamentos debo mencionar primero?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="anc_norm",
                bracket_label_es="RAN ≥ 1500 células/µL (Habitual)",
                severity_tone="normal",
                clinical_meaning_es="Reserva neutrofílica conservada para continuar seguimiento según protocolo del fármaco.",
                drug_considerations_es="Considerar variante étnica benigna (neutropenia étnica benigna Duffy-null) donde el basal fisiológico puede ser levemente inferior sin mayor riesgo infeccioso.",
                source_citation_es="FDA REMS Clozapina · AEMPS Notas Metamizol/Tiopurinas",
            ),
            LabBracketSpec(
                bracket_id="anc_mild",
                bracket_label_es="RAN 1000 – 1499 células/µL (Neutropenia leve)",
                severity_tone="warning",
                clinical_meaning_es="Requiere monitorización más estrecha de tendencia y valoración de causa farmacológica o viral.",
                drug_considerations_es="Revisar pautas específicas de frecuencia de hemogramas (clozapina, metotrexato, azatioprina, inhibidores CDK4/6 como palbociclib/ribociclib) y confirmar estatus TPMT/NUDT15 o DPYD cuando aplique.",
                source_citation_es="CPIC Tiopurinas/DPYD · Fichas Técnicas EMA/FDA",
            ),
            LabBracketSpec(
                bracket_id="anc_crit",
                bracket_label_es="RAN < 1000 / < 500 células/µL (Neutropenia moderada-grave / Agranulocitosis)",
                severity_tone="critical",
                clinical_meaning_es="Riesgo elevado de infección bacteriana grave o sepsis; si coexiste fiebre (≥38 °C), constituye una emergencia médica (neutropenia febril).",
                drug_considerations_es="Fichas técnicas de clozapina, metamizol, metimazol, carbamazepina y citotóxicos establecen interrupción/evaluación hematológica urgente y protocolos de no reexposición según fármaco.",
                source_citation_es="EMA/AEMPS Revisión Metamizol 2024 · FDA/EMA SmPC",
            ),
        ),
        reference_source_label_es="EMA/AEMPS 2024 · CPIC · FDA DailyMed",
        reference_source_url="https://www.aemps.gob.es/",
        evidence_year=2024,
    ),

    # 9. Liver Panel (ALT / AST / Bilirubin — Hy's Law)
    LabExamSpec(
        exam_id="liver_panel",
        category_code="organ_safety",
        category_label_es="Seguridad Hepática",
        priority_rank=28,
        title_clinical_es="Perfil Hepático (ALT / AST y Bilirrubina — Criterio Ley de Hy)",
        title_patient_es="Perfil Hepático (cuidado del hígado: ALT, AST y Bilirrubina)",
        short_code="ALT / Bili",
        typical_timing_es="Basal en fármacos hepatotóxicos y seguimiento periódico (o ante orina oscura, piel amarilla o náuseas persistentes)",
        trigger_drug_inns=(
            "atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "pitavastatin", "fenofibrate",
            "isoniazid", "rifampin", "pyrazinamide", "methotrexate", "leflunomide", "azathioprine", "agomelatine",
            "valproic acid", "carbamazepine", "phenytoin", "amiodarone", "ketoconazole", "itraconazole", "voriconazole", "terbinafine", "fluconazole",
            "acetaminophen", "clavulanic acid", "abiraterone", "isotretinoin", "teriflunomide", "bosentan", "dronedarone", "allopurinol", "sulfasalazine",
        ),
        trigger_on_hepatic=True,
        one_sentence_es="Mide enzimas que el hígado libera cuando está trabajando exigido o inflamado, para asegurarnos de que tolera bien tus tratamientos.",
        what_it_is_es="Un grupo de exámenes (transaminasas ALT/AST y bilirrubina) que muestran cómo procesa el hígado tus medicamentos.",
        what_it_is_not_es="Una elevación discreta (menos del triple de lo normal) en personas que toman estatinas o tienen hígado graso es frecuente y suele vigilarse sin entrar en pánico.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Toma tus remedios habituales con normalidad salvo indicación médica distinta.",
        fasting_required_es="Idealmente ayuno ligero de 8 horas si se incluye bilirrubina/perfil completo (agua libre).",
        exam_day_prep_steps_es=(
            "Evita beber alcohol en las 48–72 horas previas al examen: puede elevar transaminasas y confundir la lectura.",
            "Evita ejercicio físico extenuante las 48 horas previas (el músculo también libera AST y puede simular alteración hepática).",
            "Suma todas las fuentes ocultas de paracetamol (antigripales, sobres para fiebre, analgésicos combinados) y productos de herbolaria (ej. té verde concentrado, ashwagandha) para comentarlos al médico.",
            "Consulta de urgencia si notas color amarillo en ojos/piel, orina color té oscuro o dolor bajo las costillas derechas.",
        ),
        expected_timeline_es="Cuando un medicamento irrita el hígado, las enzimas suelen moverse en las primeras 2–12 semanas (o antes en antibióticos/antituberculosos).",
        do_not_stop_reminder_es="No suspendas tratamientos esenciales (como antituberculosos o anticonvulsivos) sin contacto médico; si hay ojos amarillos u orina muy oscura, acude a evaluación el mismo día.",
        doctor_questions_es=(
            "¿Qué valor de ALT/AST es esperable en mi caso si tengo hígado graso basal?",
            "¿Hay algún suplemento natural o analgésico que deba evitar mientras tomo este esquema?",
            "¿Cuándo corresponde repetir el perfil hepático?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="liv_mild",
                bracket_label_es="ALT/AST normal a < 3× LSN (con bilirrubina normal)",
                severity_tone="normal",
                clinical_meaning_es="Elevación leve frecuentemente transitoria o atribuible a esteatosis hepática (MASLD); en estatinas las guías ESC/EAS no recomiendan suspender rutinariamente.",
                drug_considerations_es="En estatinas con ALT <3× LSN repetir en 4–6 semanas; en agomelatina, metotrexato o antituberculosos seguir calendario específico de ficha técnica.",
                source_citation_es="ESC/EAS 2025 · FDA DILI Guidance · EASL",
            ),
            LabBracketSpec(
                bracket_id="liv_mod",
                bracket_label_es="ALT/AST 3 – 5× LSN (Bilirrubina normal)",
                severity_tone="warning",
                clinical_meaning_es="Señal de lesión hepatocelular que requiere confirmación precoz, anamnesis de alcohol/herbolaria/paracetamol y reevaluación del fármaco sospechoso.",
                drug_considerations_es="En antituberculosos (isoniazida/pirazinamida/rifampicina), agomelatina, leflunomida o terbinafina, las fichas técnicas describen criterios estrictos de vigilancia o interrupción si supera 3× con síntomas o 5× asintomático.",
                source_citation_es="FDA DILI Guidance · WHO TB Guidelines · AEMPS SmPC",
            ),
            LabBracketSpec(
                bracket_id="liv_hy",
                bracket_label_es="ALT/AST > 3× LSN + Bilirrubina > 2× LSN (Criterio Ley de Hy)",
                severity_tone="critical",
                clinical_meaning_es="Indicador clásico de daño hepático inducido por fármacos (DILI) potencialmente grave con riesgo de insuficiencia hepática aguda.",
                drug_considerations_es="Requiere evaluación médica urgente, descarte de colestasis/hepatitis viral/isquemia y revisión inmediata de toda exposición farmacológica y herbolaria (especialmente amoxicilina-clavulánico, antituberculosos, valproato, paracetamol, azoles).",
                source_citation_es="FDA Guidance for Industry: Drug-Induced Liver Injury (Hy's Law)",
            ),
        ),
        reference_source_label_es="FDA DILI Guidance (Ley de Hy) · ESC/EAS 2025 · OMS TB",
        reference_source_url="https://www.fda.gov/regulatory-information/search-fda-guidance-documents/drug-induced-liver-injury-premarketing-clinical-evaluation",
        evidence_year=2025,
    ),

    # 10. Sodium (Na+)
    LabExamSpec(
        exam_id="sodium",
        category_code="organ_safety",
        category_label_es="Seguridad Renal y Electrolitos",
        priority_rank=30,
        title_clinical_es="Sodio sérico (Na+)",
        title_patient_es="Sodio en sangre (equilibrio de agua y sales)",
        short_code="Na+",
        typical_timing_es="A las 2–4 semanas tras iniciar tiazidas, ISRS, carbamazepina/oxcarbazepina o ante confusión/mareo en mayores",
        trigger_drug_inns=(
            "hydrochlorothiazide", "chlorthalidone", "indapamide", "furosemide", "torasemide",
            "carbamazepine", "oxcarbazepine",
            "sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine", "venlafaxine", "duloxetine", "mirtazapine", "amitriptyline",
        ),
        trigger_on_older_adult_polypharmacy=True,
        one_sentence_es="Mide el equilibrio entre el agua y el sodio de tu sangre, fundamental para la lucidez mental, el equilibrio y evitar caídas.",
        what_it_is_es="Un examen de electrolitos que ayuda a detectar a tiempo la bajada de sodio (hiponatremia), un efecto posible de ciertos diuréticos, antidepresivos o anticonvulsivos.",
        what_it_is_not_es="Tener el sodio bajo en sangre casi nunca se resuelve simplemente «comiendo mucha sal»; a menudo es un exceso relativo de agua por un medicamento y debe guiarlo el médico.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Toma tus remedios habituales con normalidad el día del examen.",
        fasting_required_es="No requiere ayuno.",
        exam_day_prep_steps_es=(
            "Consulta pronto si en las primeras semanas de un diurético tiazídico o antidepresivo notas confusión nueva, somnolencia inusual, dolor de cabeza, náuseas o inestabilidad al caminar.",
            "En olas de calor en adultos mayores, evita beber litros excesivos de agua sola sin electrolitos ni comida si usas hidroclorotiazida o clortalidona.",
        ),
        expected_timeline_es="La hiponatremia por medicamentos suele aparecer en las primeras 2 a 6 semanas de iniciar o subir la dosis, aunque puede ocurrir más tarde ante calor o infecciones.",
        do_not_stop_reminder_es="No suspendas anticonvulsivos (carbamazepina/oxcarbazepina) ni antidepresivos de golpe; comparte el valor de sodio con tu médico para definir ajuste seguro.",
        doctor_questions_es=(
            "Como coinciden medicamentos que pueden bajar el sodio, ¿conviene medirlo en mis controles de rutina?",
            "¿Qué señales de confusión o cansancio en casa deben hacernos pedir un sodio antes de la cita?",
            "¿Hay alguna pauta de líquidos recomendada para mí en días de mucho calor?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="na_norm",
                bracket_label_es="Na+ 135 – 145 mEq/L (Rango de referencia)",
                severity_tone="normal",
                clinical_meaning_es="Natremia normal.",
                drug_considerations_es="En mayores de 65 años que inician tiazida + ISRS o oxcarbazepina, considerar control basal y a las 2–4 semanas.",
                source_citation_es="ESE / ERA-EDTA Hyponatraemia Guideline",
            ),
            LabBracketSpec(
                bracket_id="na_mild",
                bracket_label_es="Na+ 130 – 134 mEq/L (Hiponatremia leve)",
                severity_tone="warning",
                clinical_meaning_es="Incluso leve y crónica se asocia a mayor inestabilidad de la marcha, caídas y fracturas en adultos mayores.",
                drug_considerations_es="Revisar tiazidas (HCTZ, clortalidona, indapamida), ISRS/IRSN, oxcarbazepina/carbamazepina, IBP y estado de volemia.",
                source_citation_es="ESE Clinical Practice Guideline on Hyponatraemia",
            ),
            LabBracketSpec(
                bracket_id="na_crit",
                bracket_label_es="Na+ < 130 mEq/L (Moderada-grave / Síntomas neurológicos)",
                severity_tone="critical",
                clinical_meaning_es="Riesgo de confusión, caídas, convulsiones o edema cerebral; la corrección debe ser controlada para evitar desmielinización osmótica.",
                drug_considerations_es="Evaluación médica urgente; reevaluar tiazidas, oxcarbazepina/carbamazepina e ISRS implicados en SIADH/pérdida renal.",
                source_citation_es="ESE / ESICM Hyponatraemia Guideline",
            ),
        ),
        reference_source_label_es="Guía Europea de Hiponatremia (ESE) · AEMPS SmPC",
        reference_source_url="https://eje.bioscientifica.com/",
        evidence_year=2024,
    ),

    # 11. TSH & Free T4
    LabExamSpec(
        exam_id="tsh_ft4",
        category_code="efficacy_control",
        category_label_es="Control de Eficacia y Equilibrio Hormonal",
        priority_rank=32,
        title_clinical_es="Perfil Tiroideo (TSH y T4 Libre)",
        title_patient_es="Examen de Tiroides (TSH y T4 Libre)",
        short_code="TSH / T4L",
        typical_timing_es="6–8 semanas tras iniciar o ajustar levotiroxina (o cada 4–8 sem en metimazol), luego cada 6–12 meses si estable",
        trigger_drug_inns=("levothyroxine", "methimazole", "amiodarone", "lithium"),
        trigger_indications=("hypothyroidism",),
        one_sentence_es="Confirma si tu dosis de hormona tiroidea está exactamente en equilibrio para tu energía, pulso y metabolismo.",
        what_it_is_es="La TSH es el «termostato» del cerebro hacia la tiroides: cuando falta hormona la TSH sube; cuando sobra hormona la TSH baja.",
        what_it_is_not_es="Una TSH fuera de meta al poco tiempo de empezar NO significa que el remedio no sirva: muchas veces indica que se tomó junto a calcio, hierro, café o con menos de 6 semanas de ajuste.",
        hold_pill_until_after_draw=True,
        hold_pill_instruction_es="Lleva tu pastilla de Levotiroxina y tómala DESPUÉS de la extracción de sangre si también te pidieron T4 Libre (tomarla antes crea un pico artificial de T4L en las horas siguientes).",
        fasting_required_es="Se prefiere por la mañana temprano (la TSH tiene ritmo circadiano); idealmente en ayunas.",
        exam_day_prep_steps_es=(
            "TRAMPA OCULTA #1 (BIOTINA): Si tomas vitaminas para el pelo, uñas o multivitamínicos con biotina (vitamina B7), consulta con tu médico o laboratorio si conviene pausar ese suplemento 48–72 horas antes del examen: la biotina altera el método del laboratorio y puede simular falsamente hipertiroidismo.",
            "TRAMPA OCULTA #2: Si tu orden incluye T4 Libre, espera a sacarte la sangre y toma tu Levotiroxina inmediatamente después.",
            "Saca el examen a una hora similar cada vez (ojalá entre 7:30 y 9:30 AM) para que las comparaciones sean reales.",
            "Recuerda separar a diario la Levotiroxina al menos 4 horas de calcio, hierro, magnesio y antiácidos.",
        ),
        expected_timeline_es="Paciencia fisiológica: la TSH tarda 6 a 8 semanas completas en reflejar un cambio de dosis de levotiroxina. Medirla a los 10 días no muestra el resultado final.",
        do_not_stop_reminder_es="Nunca dejes de tomar levotiroxina ni dupliques tu dosis por cuenta propia; un cambio de laboratorio/marca puede mover levemente la TSH y conviene revisarlo con tu médico.",
        doctor_questions_es=(
            "¿Cuál es mi meta personalizada de TSH (según mi edad o si estoy en embarazo)?",
            "Si mi TSH cambió sin cambiar la dosis, ¿podría deberse a algún suplemento, protector gástrico o cambio de marca?",
            "¿Debo repetir el control recién en 6–8 semanas después de este ajuste?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="tsh_target",
                bracket_label_es="TSH en rango de referencia (~0.4 – 4.0 mUI/L)",
                severity_tone="normal",
                clinical_meaning_es="Eutiroidismo bioquímico habitual en adultos (rangos trimestrales específicos en embarazo y metas más flexibles en adultos muy mayores).",
                drug_considerations_es="Mantener misma marca/bioequivalente, horario estable y control cada 6–12 meses.",
                source_citation_es="ATA Hypothyroidism Guideline · ETA",
            ),
            LabBracketSpec(
                bracket_id="tsh_high",
                bracket_label_es="TSH elevada (> 4.0 – 10 mUI/L)",
                severity_tone="warning",
                clinical_meaning_es="Sugiere posible infradosificación, malabsorción o interacción con la absorción de levotiroxina (o hipotiroidismo inducido por amiodarona/litio).",
                drug_considerations_es="Antes de escalar dosis, revisar adherencia y separación ≥4 h de calcio, hierro, magnesio, sucralfato, café o inicio de IBP/estrógenos orales.",
                source_citation_es="ATA Guideline · FDA DailyMed Levotiroxina",
            ),
            LabBracketSpec(
                bracket_id="tsh_low",
                bracket_label_es="TSH suprimida (< 0.1 – 0.4 mUI/L)",
                severity_tone="warning",
                clinical_meaning_es="Riesgo de tirotoxicosis iatrogénica (fibrilación auricular y pérdida de densidad ósea, especialmente en ≥65 años o posmenopausia).",
                drug_considerations_es="Descartar interferencia por biotina (vitamina B7 en suplementos de cabello/uñas) y confirmar con T4 libre; revisar si corresponde ajustar dosis en consulta.",
                source_citation_es="FDA Safety Communication Biotin · ATA Guideline",
            ),
        ),
        reference_source_label_es="ATA · FDA Alerta Biotina · AEMPS CIMA",
        reference_source_url="https://www.fda.gov/medical-devices/in-vitro-diagnostics/biotin-interference-troponin-lab-tests-assays-subject-biotin-interference",
        evidence_year=2024,
    ),

    # 12. CPK (Creatine Kinase)
    LabExamSpec(
        exam_id="cpk",
        category_code="organ_safety",
        category_label_es="Seguridad Muscular",
        priority_rank=34,
        title_clinical_es="CPK / Creatina Quinasa (Enzima muscular)",
        title_patient_es="CPK en sangre (control de salud muscular)",
        short_code="CPK",
        typical_timing_es="Dirigida si aparecen dolores, debilidad muscular nueva o tras interacción mayor con estatinas/colchicina",
        trigger_drug_inns=(
            "atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "pitavastatin",
            "fluvastatin", "lovastatin", "gemfibrozil", "fenofibrate", "colchicine",
        ),
        one_sentence_es="Mide una proteína que liberan los músculos cuando están irritados, para diferenciar una molestia muscular común de una reacción real al medicamento.",
        what_it_is_es="Un examen de apoyo que el médico solicita cuando aparecen dolores o debilidad muscular simétrica (muslos, hombros, pantorrillas) tomando estatinas o colchicina.",
        what_it_is_not_es="No hace falta pedir CPK de rutina si te sientes bien, y una CPK ligeramente alta después de hacer pesas o caminar mucho NO significa toxicidad por la estatina.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Toma tus medicamentos según lo indicado mientras el médico evalúa el resultado (salvo orina color té oscuro o debilidad intensa, que requiere urgencias).",
        fasting_required_es="No requiere ayuno.",
        exam_day_prep_steps_es=(
            "TRAMPA PRE-ANALÍTICA CLAVE: Evita entrenamientos de fuerza, pesas, correr largas distancias o masajes profundos durante las 48–72 horas antes del examen: el ejercicio intenso dispara la CPK de forma benigna.",
            "Informa al médico si recibiste una inyección intramuscular reciente o sufriste una caída/golpe.",
            "Si además del dolor muscular ves la orina color té oscuro o bebida cola, acude a urgencias ese mismo día.",
        ),
        expected_timeline_es="La CPK sube en 24–72 horas tras una lesión o esfuerzo muscular y suele descender en 1–2 semanas una vez resuelta la causa.",
        do_not_stop_reminder_es="Muchas molestias musculares leves con estatinas se manejan cambiando de estatina o ajustando dosis sin perder protección cardiovascular; convérsalo con tu médico.",
        doctor_questions_es=(
            "¿Mi molestia muscular tiene el patrón típico de estatina o podría relacionarse con otro factor (vitamina D, tiroides, ejercicio)?",
            "Si confirmamos intolerancia a esta estatina, ¿qué alternativa con menos interacciones (rosuvastatina, pravastatina o ezetimiba) podríamos considerar?",
            "¿Necesito evitar algún antibiótico como claritromicina mientras tomo mi estatina?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="cpk_low",
                bracket_label_es="CPK normal a < 4× LSN",
                severity_tone="normal",
                clinical_meaning_es="Descarta rabdomiólisis; si existen mialgias tolerables, evaluar causas secundarias (ejercicio, hipotiroidismo, déficit de vitamina D, efecto nocebo).",
                drug_considerations_es="En síntomas musculares asociados a estatinas (SAMS) con CPK <4× LSN, ESC/EAS describe estrategias de reevaluación, reducción de dosis o cambio a estatina alternativa.",
                source_citation_es="ESC / EAS Dislipidemias 2025 · CPIC SLCO1B1",
            ),
            LabBracketSpec(
                bracket_id="cpk_mod",
                bracket_label_es="CPK 4 – 10× LSN",
                severity_tone="warning",
                clinical_meaning_es="Miopatía bioquímica significativa que amerita valoración clínica estrecha, descarte de ejercicio reciente y revisión de interacciones PK.",
                drug_considerations_es="Investigar inhibidores CYP3A4 (claritromicina, itraconazol, ritonavir), gemfibrozilo, colchicina o posible fenotipo SLCO1B1 disminuido; evaluar función renal.",
                source_citation_es="ESC/EAS 2025 · CPIC SLCO1B1",
            ),
            LabBracketSpec(
                bracket_id="cpk_crit",
                bracket_label_es="CPK > 10× LSN o síntomas graves / mioglobinuria",
                severity_tone="critical",
                clinical_meaning_es="Alto riesgo de rabdomiólisis y lesión renal aguda por mioglobina.",
                drug_considerations_es="Evaluación médica urgente con hidratación, creatinina, potasio y examen de orina; las guías señalan interrupción del agente desencadenante y no reiniciar la misma estatina a igual dosis.",
                source_citation_es="ESC/EAS 2025 · FDA DailyMed Estatinas",
            ),
        ),
        reference_source_label_es="ESC/EAS 2025 · CPIC SLCO1B1 · FDA DailyMed",
        reference_source_url="https://cpicpgx.org/guidelines/cpic-guideline-for-statins/",
        evidence_year=2025,
    ),

    # 13. H. pylori Eradication Test (Breath / Stool Antigen)
    LabExamSpec(
        exam_id="h_pylori_eradication_test",
        category_code="efficacy_control",
        category_label_es="Confirmación de Erradicación",
        priority_rank=35,
        title_clinical_es="Confirmación H. pylori (Test de Aliento con Urea o Antígeno Fecal)",
        title_patient_es="Examen de control H. pylori (Test de Aliento o Deposiciones)",
        short_code="H. pylori",
        typical_timing_es="Al menos 4 semanas después de terminar los antibióticos/bismuto Y al menos 14 días sin protector gástrico (IBP)",
        trigger_drug_inns=("bismuth subcitrate", "bismuth subsalicylate", "tetracycline", "vonoprazan", "fexuprazan", "tegoprazan"),
        trigger_indications=("h_pylori",),
        one_sentence_es="Confirma de verdad si la bacteria Helicobacter pylori desapareció del estómago tras terminar el tratamiento.",
        what_it_is_es="Una prueba sencilla y no invasiva (soplar en un tubo o entregar una muestra de deposiciones) que evita repetir endoscopias innecesarias.",
        what_it_is_not_es="NO sirve hacerse este examen apenas terminas las pastillas ni mientras sigues tomando omeprazol/esomeprazol: la bacteria queda «escondida» y el examen da un falso negativo.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="El test se agenda semanas DESPUÉS de acabar el tratamiento y exige una pausa planificada del protector gástrico (IBP) de 14 días previos.",
        fasting_required_es="Test de aliento: ayuno de 6–8 horas (ni chicles ni fumar esa mañana). Antígeno fecal: no requiere ayuno.",
        exam_day_prep_steps_es=(
            "REGLA DE ORO #1 (4 SEMANAS): Deben haber pasado al menos 4 semanas completas desde la última dosis de antibióticos o bismuto (Pylera/Pepto-Bismol).",
            "REGLA DE ORO #2 (14 DÍAS SIN IBP): Debes estar al menos 14 días sin omeprazol, esomeprazol, pantoprazol, lansoprazol o rabeprazol antes del examen (pregunta a tu médico si puedes usar famotidina o almagato en esos días si tienes acidez).",
            "Si te harán test de aliento, no fumes ni mastiques chicle ni comas en las 6–8 horas previas.",
        ),
        expected_timeline_es="El calendario habitual es: 10–14 días de tratamiento → esperar 4 semanas (los últimos 14 días sin IBP) → realizar test de control.",
        do_not_stop_reminder_es="Completa todos los días del tratamiento antibiótico aunque te sientas mejor antes; el sabor metálico o las heces oscuras por bismuto son esperados y pasajeros.",
        doctor_questions_es=(
            "¿En qué fecha exacta debo hacerme el test de aliento o antígeno fecal tras terminar el ciclo?",
            "Si siento acidez durante los 14 días de pausa del protector gástrico antes del examen, ¿qué opción segura puedo usar sin alterar el resultado?",
            "¿En mi caso basta con test de aliento/deposiciones o necesito endoscopia de control?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="hp_valid",
                bracket_label_es="Ventana válida: ≥4 sem sin antibióticos/bismuto Y ≥14 días sin IBP",
                severity_tone="normal",
                clinical_meaning_es="Sensibilidad y especificidad óptimas (>90–95 %) para confirmar erradicación real de H. pylori.",
                drug_considerations_es="Los antagonistas H2 (ej. famotidina) y antiácidos simples tienen mínimo impacto frente a IBP y suelen utilizarse como puente sintomático si se requiere (con pausa de 24–48 h previas según indicación).",
                source_citation_es="Consenso Maastricht VI / Florencia (2022)",
            ),
            LabBracketSpec(
                bracket_id="hp_invalid",
                bracket_label_es="Ventana inválida (<14 días sin IBP o <4 sem sin antibiótico/bismuto)",
                severity_tone="warning",
                clinical_meaning_es="Alta tasa de falsos negativos por supresión transitoria de la actividad ureasa bacteriana.",
                drug_considerations_es="La serología (anticuerpos en sangre) NO sirve para confirmar erradicación porque permanece positiva meses o años después de curarse.",
                source_citation_es="Consenso Maastricht VI / Florencia (2022)",
            ),
            LabBracketSpec(
                bracket_id="hp_pos",
                bracket_label_es="Resultado positivo en ventana válida (Persistencia)",
                severity_tone="caution",
                clinical_meaning_es="Indica fallo de erradicación; las guías recomiendan no repetir claritromicina ni levofloxacino ya fallidos.",
                drug_considerations_es="Revisar adherencia del ciclo previo, supresión ácida óptima (considerando variabilidad CYP2C19 en IBP) y elegir esquema de rescate diferente (p. ej. cuádruple con bismuto).",
                source_citation_es="Maastricht VI (2022) · CPIC CYP2C19-PPI",
            ),
        ),
        reference_source_label_es="Consenso Maastricht VI / Florencia · CPIC CYP2C19",
        reference_source_url="https://gut.bmj.com/content/71/9/1724",
        evidence_year=2022,
    ),

    # 14. HbA1c
    LabExamSpec(
        exam_id="hba1c",
        category_code="efficacy_control",
        category_label_es="Control Metabólico y Eficacia",
        priority_rank=38,
        title_clinical_es="Hemoglobina Glicosilada (HbA1c)",
        title_patient_es="Hemoglobina Glicosilada (HbA1c · promedio de 3 meses)",
        short_code="HbA1c",
        typical_timing_es="Cada 3 meses si hubo cambios de tratamiento o cada 6 meses cuando está estable",
        trigger_drug_inns=(
            "metformin", "empagliflozin", "dapagliflozin", "semaglutide", "tirzepatide", "liraglutide", "dulaglutide",
            "sitagliptin", "linagliptin", "vildagliptin", "saxagliptin", "glibenclamide", "gliclazide", "glimepiride", "repaglinide", "pioglitazone", "insulin",
        ),
        trigger_indications=("diabetes",),
        one_sentence_es="Muestra el promedio real de tu azúcar en sangre durante los últimos 2 a 3 meses, como una película y no solo una foto de hoy.",
        what_it_is_es="Un examen de sangre que mide qué porcentaje de tu hemoglobina estuvo en contacto con glucosa durante los últimos 90 días.",
        what_it_is_not_es="NO cambia por lo que cenaste anoche ni por un solo desayuno; además, NO necesita ayuno si te la piden sola.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Toma tus antidiabéticos normalmente (si también te pidieron glucosa en ayunas, consulta si debes esperar a desayunar para tomar sulfonilureas o insulina prandial).",
        fasting_required_es="La HbA1c sola NO requiere ayuno (solo ayunas si el pedido incluye además glicemia en ayunas o triglicéridos).",
        exam_day_prep_steps_es=(
            "No te saltes comidas ni hagas «dieta extrema» el día anterior pensando en mejorar la HbA1c: refleja 3 meses completos.",
            "Si te piden glucosa en ayunas el mismo día y usas insulina rápida o sulfonilureas (glibenclamida/glimepirida/gliclazida), lleva tu desayuno y pregunta cómo coordinar esa dosis para evitar bajas de azúcar.",
            "Informa al médico si tienes anemia, transfusiones recientes o enfermedad renal avanzada: pueden hacer menos precisa la lectura de HbA1c.",
        ),
        expected_timeline_es="Como refleja glóbulos rojos de 90 días, los cambios de tratamiento tardan aproximadamente 3 meses en mostrarse completamente en la HbA1c.",
        do_not_stop_reminder_es="Un valor más bajo de lo esperado no significa suspender tus medicamentos por cuenta propia; en mayores de 75 años, metas demasiado bajas con sulfonilureas/insulina se revisan en consulta para evitar hipoglucemias.",
        doctor_questions_es=(
            "¿Cuál es mi meta personalizada de HbA1c según mi edad y otros diagnósticos?",
            "¿Alguno de mis medicamentos actuales protege además mi corazón o mis riñones independientemente de la HbA1c?",
            "¿Qué síntomas de bajada de azúcar (hipoglucemia) debo vigilar con mi esquema actual?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="a1c_lt7",
                bracket_label_es="HbA1c < 7.0 % (Meta general adultos no gestantes)",
                severity_tone="normal",
                clinical_meaning_es="Objetivo de referencia habitual ADA en adultos con expectativa de vida larga cuando se logra sin hipoglucemia significativa.",
                drug_considerations_es="En usuarios de sulfonilureas o insulina con HbA1c <6.5 % y edad avanzada/fragilidad, valorar desintensificación para evitar hipoglucemias graves.",
                source_citation_es="ADA Standards of Care in Diabetes 2025/2026",
            ),
            LabBracketSpec(
                bracket_id="a1c_7_8",
                bracket_label_es="HbA1c 7.0 – 8.0 % (Zona de meta individualizada)",
                severity_tone="caution",
                clinical_meaning_es="Rango frecuentemente apropiado en adultos mayores frágiles, multimorbilidad compleja o alto riesgo de hipoglucemia; en adultos jóvenes suele motivar optimización gradual.",
                drug_considerations_es="Considerar beneficios cardiorrenales independientes (iSGLT2 / GLP-1) y adherencia/barreras antes de sumar complejidad.",
                source_citation_es="ADA Standards of Care 2025/2026",
            ),
            LabBracketSpec(
                bracket_id="a1c_gt85",
                bracket_label_es="HbA1c > 8.5 – 9.0 % (Revisión de esquema terapéutico)",
                severity_tone="warning",
                clinical_meaning_es="Exposición hiperglucémica sostenida asociada a mayor riesgo de complicaciones microvasculares.",
                drug_considerations_es="Revisar adherencia, técnica de insulina si aplica, fármacos hiperglucemiantes concomitantes (corticoides sistémicos) y necesidad de intensificación escalonada.",
                source_citation_es="ADA Standards of Care 2025/2026",
            ),
        ),
        reference_source_label_es="ADA Standards of Care in Diabetes (2025/2026)",
        reference_source_url="https://diabetesjournals.org/care/standards-of-care",
        evidence_year=2026,
    ),

    # 15. Platelets & Hemoglobin
    LabExamSpec(
        exam_id="platelets",
        category_code="organ_safety",
        category_label_es="Seguridad Hematológica y Sangrado",
        priority_rank=40,
        title_clinical_es="Plaquetas y Hemoglobina",
        title_patient_es="Plaquetas y Hemoglobina (control de sangrado y anemia)",
        short_code="Plaquetas / Hb",
        typical_timing_es="Basal y periódico en anticoagulantes, doble antiagregación, enoxaparina o ácido valproico",
        trigger_drug_inns=(
            "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "warfarin", "acenocoumarol", "enoxaparin",
            "clopidogrel", "prasugrel", "ticagrelor", "aspirin", "valproic acid",
        ),
        one_sentence_es="Controla las plaquetas (que tapan pequeños sangrados) y la hemoglobina (que detecta sangrados ocultos o anemia).",
        what_it_is_es="Parte del hemograma de rutina que ayuda a verificar que tomar anticoagulantes, antiagregantes o valproato sigue siendo seguro para ti.",
        what_it_is_not_es="Una leve bajada de plaquetas sin síntomas a veces ocurre solo porque las plaquetas se agrupan en el tubo de laboratorio («pseudotrombocitopenia»).",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Toma tus remedios normalmente antes del examen.",
        fasting_required_es="No requiere ayuno.",
        exam_day_prep_steps_es=(
            "Comprime suavemente con algodón el sitio del pinchazo durante 3–5 minutos completos si tomas anticoagulantes o antiagregantes para evitar moretón en el brazo.",
            "Avisa al médico si notas pequeños puntitos rojos en las piernas (petequias), sangrado de encías persistente o cansancio marcado nuevo.",
        ),
        expected_timeline_es="Se controla habitualmente cada 6–12 meses en terapia estable (o antes si aparecen moretones o sangrado digestivo).",
        do_not_stop_reminder_es="Nunca suspendas un antiagregante (sobre todo si tienes un stent cardíaco) ni un anticoagulante sin indicación médica directa.",
        doctor_questions_es=(
            "¿Mi hemoglobina y plaquetas se mantienen estables con mi anticoagulante o antiagregante?",
            "¿Necesito un protector gástrico mientras combino estos medicamentos?",
            "¿Qué señales de sangrado oculto debo vigilar en casa?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="plt_norm",
                bracket_label_es="Plaquetas ≥ 150 000 /µL",
                severity_tone="normal",
                clinical_meaning_es="Recuento plaquetario habitual.",
                drug_considerations_es="En anticoagulados crónicos vigilar también tendencia de hemoglobina y ferritina para detectar sangrado digestivo oculto.",
                source_citation_es="ESC FA 2024 · ISTH",
            ),
            LabBracketSpec(
                bracket_id="plt_mod",
                bracket_label_es="Plaquetas 50 000 – 149 000 /µL (Trombocitopenia leve-moderada)",
                severity_tone="warning",
                clinical_meaning_es="Incremento gradual del riesgo hemorrágico; descartar siempre pseudotrombocitopenia por EDTA (frotis) antes de decisiones mayores.",
                drug_considerations_es="Evaluar dosis de valproato, descarte de trombocitopenia inducida por heparina (HIT) si descenso >50 % con enoxaparina, y revisar co-prescripción de AINE.",
                source_citation_es="ESC FA 2024 · Guías Hematología",
            ),
            LabBracketSpec(
                bracket_id="plt_crit",
                bracket_label_es="Plaquetas < 50 000 /µL (Alto riesgo hemorrágico)",
                severity_tone="critical",
                clinical_meaning_es="Riesgo elevado de sangrado significativo, especialmente en combinación con anticoagulantes o doble antiagregación.",
                drug_considerations_es="Valoración médica prioritaria de balance riesgo trombótico vs. hemorrágico y suspensión de fármacos no esenciales que alteren hemostasia.",
                source_citation_es="ESC / ISTH Guidance on Anticoagulation in Thrombocytopenia",
            ),
        ),
        reference_source_label_es="ESC 2024 · Guías Hematología / ISTH",
        reference_source_url="https://www.escardio.org/Guidelines",
        evidence_year=2024,
    ),

    # 16. Uric Acid
    LabExamSpec(
        exam_id="uric_acid",
        category_code="efficacy_control",
        category_label_es="Control de Gota y Eficacia",
        priority_rank=42,
        title_clinical_es="Ácido Úrico Sérico (Uricemia)",
        title_patient_es="Ácido Úrico en sangre (seguimiento de gota)",
        short_code="Ác. Úrico",
        typical_timing_es="A las 4–6 semanas tras iniciar o ajustar alopurinol o febuxostat (fuera de un brote agudo)",
        trigger_drug_inns=("allopurinol", "febuxostat", "colchicine"),
        trigger_indications=("gout",),
        one_sentence_es="Mide si tu tratamiento está disolviendo los cristales de ácido úrico por debajo de la meta para evitar futuros ataques de gota.",
        what_it_is_es="Un marcador que guía al médico para subir lentamente la dosis de alopurinol o febuxostat hasta llegar al objetivo (usualmente menos de 6 mg/dL).",
        what_it_is_not_es="Un ácido úrico «normal» sacado EN MEDIO de un ataque doloroso de gota NO descarta la gota: durante el brote el valor en sangre baja artificialmente.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Sigue tomando tu alopurinol o febuxostat normalmente.",
        fasting_required_es="No requiere ayuno estricto; mantén buena hidratación.",
        exam_day_prep_steps_es=(
            "TRAMPA TEMPORAL: Si acabas de tener un ataque agudo de gota, lo ideal es medir el ácido úrico al menos 2 semanas después de que pase el brote para conocer tu valor real.",
            "Evita alcohol (especialmente cerveza) y comidas muy ricas en vísceras/mariscos el día previo.",
        ),
        expected_timeline_es="Cada ajuste de alopurinol o febuxostat tarda alrededor de 3–6 semanas en mostrar su nuevo nivel estable; los ataques tardan meses en desaparecer por completo mientras se disuelven los depósitos.",
        do_not_stop_reminder_es="MUY IMPORTANTE: Si ya tomas alopurinol o febuxostat y te da un brote agudo de gota, NO lo suspendas de golpe: suspenderlo y retomarlo provoca más brotes (consulta para tratar la inflamación mientras sigues tu base).",
        doctor_questions_es=(
            "¿Cuál es mi meta numérica de ácido úrico (<6 mg/dL o <5 mg/dL)?",
            "¿Es normal tener algún brote en los primeros meses al empezar alopurinol mientras los cristales se disuelven?",
            "¿Qué medicamento antiinflamatorio seguro puedo usar si aparece un ataque, cuidando mis riñones y estómago?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="ua_lt5",
                bracket_label_es="< 5.0 mg/dL (Meta en gota tofácea / severa)",
                severity_tone="normal",
                clinical_meaning_es="Acelera la disolución de tofos y depósitos articulares de urato monosódico.",
                drug_considerations_es="Mantener terapia de mantenimiento de largo plazo para evitar recurrencia.",
                source_citation_es="ACR 2020 Gout Guideline · EULAR",
            ),
            LabBracketSpec(
                bracket_id="ua_lt6",
                bracket_label_es="< 6.0 mg/dL (Meta habitual en gota)",
                severity_tone="normal",
                clinical_meaning_es="Por debajo del punto de saturación fisiológica del urato (6.8 mg/dL), previniendo nuevos brotes a mediano plazo.",
                drug_considerations_es="En primeros 3–6 meses de inicio, las guías recomiendan profilaxis antiinflamatoria (ej. colchicina dosis baja ajustada a TFGe) y no suspender hipouricemiante durante crisis.",
                source_citation_es="ACR Gout Guideline · EULAR",
            ),
            LabBracketSpec(
                bracket_id="ua_gt6",
                bracket_label_es="≥ 6.0 mg/dL (Por encima de meta en paciente con gota)",
                severity_tone="warning",
                clinical_meaning_es="Persiste riesgo de formación de cristales y ataques recurrentes.",
                drug_considerations_es="Evaluar adherencia, titulación progresiva de alopurinol (respetando inicio bajo en ERC y tamizaje HLA-B*58:01 en poblaciones de alto riesgo) y fármacos hiperuricemiantes (tiazidas, furosemida, aspirina baja dosis).",
                source_citation_es="ACR Gout Guideline · CPIC HLA-B*58:01",
            ),
        ),
        reference_source_label_es="ACR Gout Guideline · EULAR · CPIC HLA-B*58:01",
        reference_source_url="https://rheumatology.org/gout-guideline",
        evidence_year=2024,
    ),

    # 17. Micronutrients Polypharmacy Cluster (Vitamin B12, Magnesium, Ferritin)
    LabExamSpec(
        exam_id="micronutrients_b12_mg_ferritin",
        category_code="micronutrients",
        category_label_es="Vigilancia en Polifarmacia Prolongada",
        priority_rank=45,
        title_clinical_es="Vitamina B12, Magnesio sérico y Ferritina (Clúster Polifarmacia)",
        title_patient_es="Vitamina B12, Magnesio y Hierro/Ferritina (control en tratamientos largos)",
        short_code="B12 / Mg / Ferr",
        typical_timing_es="Control anual en uso prolongado (>1–2 años) de metformina, IBP crónico (omeprazol/esomeprazol) o diuréticos",
        trigger_drug_inns=(
            "metformin", "omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole",
            "furosemide", "torasemide", "hydrochlorothiazide", "chlorthalidone", "ferrous sulfate", "vitamin b12", "magnesium",
        ),
        one_sentence_es="Revisa reservas de vitaminas y minerales que algunos medicamentos de uso muy prolongado (como metformina u omeprazol) pueden reducir poco a poco.",
        what_it_is_es="Un chequeo preventivo silencioso para detectar bajas de vitamina B12, magnesio o hierro antes de que causen hormigueo en pies, calambres o fatiga.",
        what_it_is_not_es="Que te recomienden revisar B12 o magnesio NO significa que la metformina o el protector gástrico te estén haciendo daño grave: simplemente se previene y corrige con facilidad.",
        hold_pill_until_after_draw=False,
        hold_pill_instruction_es="Toma tus remedios crónicos habitualmente; si ya tomas suplemento de hierro, consúltalo porque puede alterar el hierro sérico del día (aunque no tanto la ferritina).",
        fasting_required_es="Ayuno ligero de 8 horas si se incluye perfil de hierro (ferritina y B12 son poco sensibles al ayuno).",
        exam_day_prep_steps_es=(
            "Si ya tomas suplementos de B12, magnesio o hierro por tu cuenta, cuéntaselo al médico para interpretar bien los resultados.",
            "Informa si sientes hormigueo/adormecimiento en los pies, cansancio nuevo, calambres nocturnos o palpitaciones.",
            "Si tienes una infección o inflamación activa ese día, la ferritina puede salir falsamente normal o alta.",
        ),
        expected_timeline_es="Estas reservas bajan lentamente a lo largo de 1 a 4 años de uso continuo; un control anual suele ser suficiente.",
        do_not_stop_reminder_es="No suspendas metformina ni un protector gástrico indicado por riesgo de sangrado sin consultar; la reposición de B12 o magnesio es sencilla cuando se confirma déficit.",
        doctor_questions_es=(
            "Como llevo tiempo tomando metformina y/o protector gástrico, ¿conviene incluir Vitamina B12 y Magnesio en mi chequeo anual?",
            "¿Sigo necesitando el protector gástrico todos los días o podríamos evaluar reducirlo gradualmente?",
            "Si sale baja la B12 o el magnesio, ¿qué dosis y vía de suplementación me recomienda?",
        ),
        reference_brackets=(
            LabBracketSpec(
                bracket_id="micro_b12",
                bracket_label_es="Vitamina B12: < 200 pg/mL (Déficit) · 200–300 pg/mL (Zona gris)",
                severity_tone="warning",
                clinical_meaning_es="El déficit sostenido puede causar neuropatía periférica (confundible con neuropatía diabética) y anemia megaloblástica.",
                drug_considerations_es="ADA 2025/2026 recomienda medición periódica en terapia prolongada con metformina (riesgo aditivo junto a IBP crónico).",
                source_citation_es="ADA Standards of Care 2025/2026 · AGA PPI Guidance",
            ),
            LabBracketSpec(
                bracket_id="micro_mg",
                bracket_label_es="Magnesio sérico: < 1.7 mg/dL (< 0.7 mmol/L, Hipomagnesemia)",
                severity_tone="warning",
                clinical_meaning_es="Asociada a calambres, arritmias/prolongación QTc e hipokalemia o hipocalcemia refractaria.",
                drug_considerations_es="Advertencia regulatoria FDA/AEMPS en IBP prolongado (>3–12 meses), especialmente junto a diuréticos de asa/tiazidas o digoxina.",
                source_citation_es="FDA Drug Safety Communication PPIs · AEMPS",
            ),
            LabBracketSpec(
                bracket_id="micro_ferr",
                bracket_label_es="Ferritina sérica: < 30 ng/mL (Ferropenia)",
                severity_tone="caution",
                clinical_meaning_es="Refleja depósitos de hierro; recordar que es reactante de fase aguda (en inflamación o ERC puede requerir corte más alto + saturación de transferrina).",
                drug_considerations_es="Evaluar pérdidas ocultas en usuarios de anticoagulantes/AINE/aspirina y separación horaria si se inicia sulfato ferroso (≥2–4 h de levotiroxina, fluoroquinolonas, dolutegravir, calcio).",
                source_citation_es="OMS Ferritin Guideline · ESC IC",
            ),
        ),
        reference_source_label_es="ADA 2026 · FDA Seguridad IBP · OMS Ferritina",
        reference_source_url="https://www.fda.gov/drugs/drug-safety-and-availability/fda-drug-safety-communication-low-magnesium-levels-can-be-associated-long-term-use-proton-pump",
        evidence_year=2025,
    ),
)

LAB_EXAM_BY_ID: dict[str, LabExamSpec] = {e.exam_id: e for e in LAB_EXAMS_CATALOG}


def _hydrate_lab_exam_packs() -> None:
    global LAB_EXAMS_CATALOG
    from app.data.guideline_registry import apply_packs_to_lab_catalog

    ex_list = list(LAB_EXAMS_CATALOG)
    apply_packs_to_lab_catalog(ex_list, LAB_EXAM_BY_ID, LabExamSpec, LabBracketSpec)
    LAB_EXAMS_CATALOG = tuple(ex_list)


_hydrate_lab_exam_packs()
