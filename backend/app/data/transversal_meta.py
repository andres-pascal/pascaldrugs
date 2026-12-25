"""Structured patient-role, discontinuation safety, schedule/pillbox rules & LATAM/Spain clinical metadata per INN."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DrugScheduleSpec:
    preferred_slot: str  # fasting_early | before_breakfast | with_breakfast | midday | with_dinner | bedtime | flexible
    food_rule: str       # empty_stomach | before_meal_30_60m | with_food_required | with_food_preferred | either
    do_not_crush: bool = False
    stay_upright_min: int | None = None
    avoid_bedtime_diuresis: bool = False
    consistent_time_daily: bool = False
    separate_cations_h: int | None = None  # dairy / Ca / Fe / Mg / Ensure / antacids
    swallowing_note_es: str | None = None


@dataclass(frozen=True)
class DrugTransversalMeta:
    patient_role_es: str
    default_indications: tuple[str, ...]
    discontinuation_class: str  # never_stop_abruptly | complete_full_course | md_guided_pause_possible | symptom_driven_prn
    discontinuation_note_es: str
    expected_harmless_es: tuple[str, ...] = ()
    schedule: DrugScheduleSpec = DrugScheduleSpec("flexible", "either")


DISCONTINUATION_LABELS_ES: dict[str, str] = {
    "never_stop_abruptly": "Protección clave · NUNCA suspender de golpe",
    "complete_full_course": "Completar el ciclo indicado (salvo orden médica)",
    "md_guided_pause_possible": "Conversable con tu médico (posible ajuste o pausa temporal)",
    "symptom_driven_prn": "Alivio sintomático (conversar alternativas si choca)",
}


TRANSVERSAL_META_BY_INN: dict[str, DrugTransversalMeta] = {
    # --- H. pylori & GI ---
    "omeprazole": DrugTransversalMeta(
        patient_role_es="Baja el ácido del estómago (en H. pylori ayuda a que los antibióticos puedan eliminar la bacteria)",
        default_indications=("h_pylori", "gastroprotection", "gerd_ulcer"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="En erradicación de H. pylori es clave tomarlo todo el ciclo antes de comer; en uso crónico se puede conversar cambio a pantoprazol/rabeprazol si tomas clopidogrel.",
        schedule=DrugScheduleSpec("before_breakfast", "before_meal_30_60m", do_not_crush=True, swallowing_note_es="Cápsula/comprimido gastrorresistente: tragar entero sin triturar."),
    ),
    "esomeprazole": DrugTransversalMeta(
        patient_role_es="Reduce el ácido del estómago para proteger la mucosa o potenciar la erradicación de H. pylori",
        default_indications=("h_pylori", "gerd_ulcer", "gastroprotection"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Completar el ciclo si es parte de erradicación de H. pylori; en uso con clopidogrel preguntar por cambio a pantoprazol.",
        schedule=DrugScheduleSpec("before_breakfast", "before_meal_30_60m", do_not_crush=True, swallowing_note_es="Gránulos con cubierta entérica: no masticar ni triturar."),
    ),
    "lansoprazole": DrugTransversalMeta(
        patient_role_es="Baja el ácido gástrico para cicatrizar el estómago o ayudar a erradicar H. pylori",
        default_indications=("h_pylori", "gerd_ulcer", "gastroprotection"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Completar el esquema si es para H. pylori; consultar al médico antes de modificar en uso crónico.",
        schedule=DrugScheduleSpec("before_breakfast", "before_meal_30_60m", do_not_crush=True, swallowing_note_es="No triturar los gránulos entéricos."),
    ),
    "pantoprazole": DrugTransversalMeta(
        patient_role_es="Reduce el ácido del estómago con menor interferencia sobre otros medicamentos",
        default_indications=("gastroprotection", "gerd_ulcer", "h_pylori"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Suele ser el protector gástrico preferido cuando se toma clopidogrel.",
        schedule=DrugScheduleSpec("before_breakfast", "before_meal_30_60m", do_not_crush=True, swallowing_note_es="Comprimido gastrorresistente: tragar entero sin partir ni triturar."),
    ),
    "rabeprazole": DrugTransversalMeta(
        patient_role_es="Baja el ácido del estómago dependiendo menos de variaciones genéticas CYP2C19",
        default_indications=("h_pylori", "gerd_ulcer", "gastroprotection"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Opción habitual cuando interesa menor dependencia de CYP2C19.",
        schedule=DrugScheduleSpec("before_breakfast", "before_meal_30_60m", do_not_crush=True, swallowing_note_es="Tragar entero sin masticar ni triturar."),
    ),
    "famotidine": DrugTransversalMeta(
        patient_role_es="Reduce el ácido del estómago por vía distinta a omeprazol (alternativa útil con clopidogrel)",
        default_indications=("gastroprotection", "gerd_ulcer"),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Buena alternativa de bajo costo en canasta pública cuando se requiere evitar omeprazol.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "clarithromycin": DrugTransversalMeta(
        patient_role_es="Antibiótico que elimina bacterias como H. pylori o infecciones respiratorias",
        default_indications=("h_pylori", "infection_acute"),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Completar los días indicados evita resistencia bacteriana; si choca con una estatina o anticoagulante, consultar ANTES de la primera dosis.",
        expected_harmless_es=("sabor metálico o amargo en la boca (muy frecuente e inofensivo: no significa alergia)",),
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "amoxicillin": DrugTransversalMeta(
        patient_role_es="Antibiótico (penicilina) que elimina bacterias en estómago, vías respiratorias u otras infecciones",
        default_indications=("h_pylori", "infection_acute"),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Completar todo el esquema salvo signos de alergia (ronchas/hinchazón).",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "clavulanic acid": DrugTransversalMeta(
        patient_role_es="Acompaña a la amoxicilina para vencer bacterias resistentes",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Tomarlo al inicio de las comidas mejora mucho la tolerancia digestiva.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "metronidazole": DrugTransversalMeta(
        patient_role_es="Antibiótico contra H. pylori y otras infecciones digestivas o parasitarias",
        default_indications=("h_pylori", "infection_acute"),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Completar los días indicados; evitar alcohol completamente hasta 72 horas después de la última dosis.",
        expected_harmless_es=("sabor metálico en la boca", "orina ligeramente más oscura/rojiza (inofensivo si no hay dolor muscular ni piel amarilla)"),
        schedule=DrugScheduleSpec("with_dinner", "with_food_preferred"),
    ),
    "tetracycline": DrugTransversalMeta(
        patient_role_es="Antibiótico usado en terapia cuádruple de H. pylori y otras infecciones",
        default_indications=("h_pylori", "infection_acute"),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Respetar separación de 2 h de lácteos, calcio, hierro, Ensure® y antiácidos para que funcione.",
        schedule=DrugScheduleSpec("midday", "empty_stomach", stay_upright_min=30, separate_cations_h=2),
    ),
    "doxycycline": DrugTransversalMeta(
        patient_role_es="Antibiótico tetraciclina de amplio espectro",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Tomar con vaso lleno de agua sin recostarse 30 minutos; protegerse del sol.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", stay_upright_min=30, separate_cations_h=2),
    ),
    "bismuth subsalicylate": DrugTransversalMeta(
        patient_role_es="Recubre el estómago y ayuda a debilitar a la bacteria H. pylori",
        default_indications=("h_pylori", "gerd_ulcer"),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="En esquemas de H. pylori se usa solo por 10–14 días.",
        expected_harmless_es=("oscurecimiento temporal e inofensivo de lengua y heces firmes (diferenciar de sangrado digestivo alquitranado y fétido)",),
        schedule=DrugScheduleSpec("with_dinner", "either", separate_cations_h=2),
    ),
    "bismuth subcitrate": DrugTransversalMeta(
        patient_role_es="Recubre la mucosa del estómago y debilita directamente a H. pylori (parte de Pylera)",
        default_indications=("h_pylori",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Usar solo durante el ciclo corto indicado (10–14 días).",
        expected_harmless_es=("oscurecimiento temporal e inofensivo de lengua y heces firmes (no es sangrado si no hay mareo ni olor fétido alquitranado)",),
        schedule=DrugScheduleSpec("with_dinner", "with_food_preferred", stay_upright_min=30, separate_cations_h=2),
    ),
    "levofloxacin": DrugTransversalMeta(
        patient_role_es="Antibiótico de segunda línea para H. pylori u otras infecciones",
        default_indications=("infection_acute", "h_pylori"),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Consultar de inmediato si aparece dolor en tendones (especialmente tendón de Aquiles).",
        schedule=DrugScheduleSpec("with_breakfast", "either", separate_cations_h=2),
    ),
    "ciprofloxacin": DrugTransversalMeta(
        patient_role_es="Antibiótico fluoroquinolona para infecciones urinarias, digestivas u otras",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Separar al menos 2 horas de lácteos solos, calcio, hierro, Ensure® y antiácidos.",
        schedule=DrugScheduleSpec("with_breakfast", "either", separate_cations_h=2),
    ),
    "azithromycin": DrugTransversalMeta(
        patient_role_es="Antibiótico macrólido con muchas menos interacciones hepáticas que claritromicina",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Completar el ciclo breve (habitualmente 3 a 5 días).",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "ondansetron": DrugTransversalMeta(
        patient_role_es="Controla náuseas y vómitos",
        default_indications=("nausea",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Uso puntual según indicación.",
        schedule=DrugScheduleSpec("flexible", "either"),
    ),

    # --- Cardiovascular & Anticoagulants ---
    "atorvastatin": DrugTransversalMeta(
        patient_role_es="Reduce el colesterol y protege tus arterias y corazón a largo plazo",
        default_indications=("dyslipidemia_cv",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Su beneficio es a meses/años: si inicias claritromicina por 14 días, tu médico suele poder pausarla temporalmente con seguridad.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "simvastatin": DrugTransversalMeta(
        patient_role_es="Reduce el colesterol para proteger arterias y corazón a largo plazo",
        default_indications=("dyslipidemia_cv",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="NUNCA combinar con claritromicina: pregunta al médico si pausarla durante el antibiótico o cambiar de estatina.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "rosuvastatin": DrugTransversalMeta(
        patient_role_es="Reduce el colesterol y protege el sistema cardiovascular",
        default_indications=("dyslipidemia_cv",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="No depende de CYP3A4; vigilar dosis máximas si hay variantes SLCO1B1/ABCG2.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "pravastatin": DrugTransversalMeta(
        patient_role_es="Estatina con muy pocas interacciones hepáticas",
        default_indications=("dyslipidemia_cv",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Frecuente alternativa cuando otros remedios inhiben CYP3A4.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "clopidogrel": DrugTransversalMeta(
        patient_role_es="Evita que las plaquetas formen coágulos que tapen una arteria o un stent",
        default_indications=("antiplatelet_cv",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspendas clopidogrel por tu cuenta: incluso pocos días sin tomarlo aumentan el riesgo de coágulo grave en arterias o stents. Si choca con omeprazol, se cambia el protector gástrico.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "aspirin": DrugTransversalMeta(
        patient_role_es="En dosis baja protege diariamente contra coágulos cardíacos; en dosis alta alivia dolor/fiebre",
        default_indications=("antiplatelet_cv", "pain_inflammation"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Si la tomas todos los días para el corazón (75–100 mg, ej. Adiro/Cardioaspirina), no la suspendas sin indicación médica.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "warfarin": DrugTransversalMeta(
        patient_role_es="Mantiene la sangre en un punto exacto de fluidez (medido por INR) para evitar coágulos y embolias",
        default_indications=("anticoagulation",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender ni cambiar dosis sin control de INR y equipo de anticoagulación.",
        schedule=DrugScheduleSpec("with_dinner", "either", consistent_time_daily=True),
    ),
    "acenocoumarol": DrugTransversalMeta(
        patient_role_es="Anticoagulante (Sintrom) que mantiene la sangre fluida según control de INR para prevenir coágulos",
        default_indications=("anticoagulation",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender ni autoajustar Sintrom; avisar al policlínico/unidad de anticoagulación ante cualquier antibiótico nuevo.",
        schedule=DrugScheduleSpec("with_dinner", "either", consistent_time_daily=True),
    ),
    "apixaban": DrugTransversalMeta(
        patient_role_es="Anticoagulante directo que previene coágulos y embolias",
        default_indications=("anticoagulation",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender sin médico: aumenta rápidamente el riesgo de embolia o trombosis.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "rivaroxaban": DrugTransversalMeta(
        patient_role_es="Anticoagulante directo para prevenir coágulos y accidentes cerebrovasculares",
        default_indications=("anticoagulation",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender sin médico; las dosis de 15 mg y 20 mg deben tomarse con comida.",
        schedule=DrugScheduleSpec("with_dinner", "with_food_required", consistent_time_daily=True),
    ),
    "amlodipine": DrugTransversalMeta(
        patient_role_es="Relaja las arterias para mantener la presión arterial controlada",
        default_indications=("hypertension_hf",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Mantener uso diario y controlar presión si se añade claritromicina.",
        expected_harmless_es=("leve hinchazón de tobillos (comentar en control, no cortar de golpe)",),
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "losartan": DrugTransversalMeta(
        patient_role_es="Controla la presión arterial y protege el corazón y los riñones",
        default_indications=("hypertension_hf",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="No suspender sin indicación médica; evitar combinar con AINEs y diuréticos sin control.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "enalapril": DrugTransversalMeta(
        patient_role_es="Relaja vasos sanguíneos para controlar presión y proteger corazón y riñones",
        default_indications=("hypertension_hf",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="No suspender sin médico (salvo urgencia de hinchazón de labios/lengua).",
        expected_harmless_es=("tos seca molesta pero benigna (se puede conversar cambio a losartán con tu médico)",),
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "metoprolol": DrugTransversalMeta(
        patient_role_es="Regula el pulso cardíaco, controla presión y protege el corazón",
        default_indications=("hypertension_hf", "arrhythmia"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe: puede disparar taquicardia, subida brusca de presión o angina.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", consistent_time_daily=True),
    ),
    "amiodarone": DrugTransversalMeta(
        patient_role_es="Estabiliza el ritmo eléctrico del corazón frente a arritmias",
        default_indications=("arrhythmia",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender sin cardiólogo; además permanece semanas en el organismo tras cualquier cambio.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", consistent_time_daily=True),
    ),
    "digoxin": DrugTransversalMeta(
        patient_role_es="Fortalece y regula el latido del corazón (margen de dosis estrecho)",
        default_indications=("arrhythmia", "hypertension_hf"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="No cambiar dosis ni suspender sin médico; vigilar potasio y síntomas digestivos/visuales.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "spironolactone": DrugTransversalMeta(
        patient_role_es="Elimina exceso de líquido y protege el corazón reteniendo potasio",
        default_indications=("hypertension_hf",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Evitar sustitutos de sal con potasio (ej. Biosal) y mantener controles de laboratorio.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", avoid_bedtime_diuresis=True),
    ),
    "furosemide": DrugTransversalMeta(
        patient_role_es="Ayuda a eliminar exceso de líquido e hinchazón por la orina",
        default_indications=("hypertension_hf",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar en la mañana (o antes de las 17 h) para evitar levantarse de madrugada y riesgo de caídas.",
        schedule=DrugScheduleSpec("with_breakfast", "either", avoid_bedtime_diuresis=True),
    ),
    "hydrochlorothiazide": DrugTransversalMeta(
        patient_role_es="Diurético suave que ayuda a controlar la presión arterial",
        default_indications=("hypertension_hf",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Preferir toma en la mañana para no interrumpir el sueño nocturno.",
        schedule=DrugScheduleSpec("with_breakfast", "either", avoid_bedtime_diuresis=True),
    ),

    # --- Mental Health & Neurology ---
    "sertraline": DrugTransversalMeta(
        patient_role_es="Regula serotonina para mejorar ánimo, ansiedad o estrés prolongado",
        default_indications=("depression_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="No suspender de golpe: los ajustes deben ser graduales con tu médico.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "escitalopram": DrugTransversalMeta(
        patient_role_es="Regula serotonina para tratar ansiedad o depresión",
        default_indications=("depression_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="No suspender abruptamente; revisar dosis máxima en mayores de 65 años.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "citalopram": DrugTransversalMeta(
        patient_role_es="Regula serotonina para el ánimo o ansiedad",
        default_indications=("depression_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="No suspender de golpe; en mayores de 60 años no exceder 20 mg/día.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "fluoxetine": DrugTransversalMeta(
        patient_role_es="Antidepresivo de acción muy prolongada para ánimo o ansiedad",
        default_indications=("depression_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="No suspender de golpe; recuerda que su efecto inhibidor dura semanas incluso tras retirarla.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "paroxetine": DrugTransversalMeta(
        patient_role_es="Regula serotonina para ansiedad, pánico o depresión",
        default_indications=("depression_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe: produce síntomas intensos de retirada (mareos, malestar eléctrico).",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "venlafaxine": DrugTransversalMeta(
        patient_role_es="Regula serotonina y noradrenalina para depresión, ansiedad o dolor crónico",
        default_indications=("depression_anxiety", "neuropathic_pain"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender abruptamente (síndrome de retirada rápido); tomar con comida y sin triturar si es liberación prolongada.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", do_not_crush=True, swallowing_note_es="Si es liberación prolongada (Retard/XR), no abrir ni triturar."),
    ),
    "amitriptyline": DrugTransversalMeta(
        patient_role_es="Alivia dolor nervioso/migraña en dosis bajas, o trata ánimo/sueño en dosis mayores",
        default_indications=("neuropathic_pain", "depression_anxiety"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Muchas veces se indica para dolor nervioso o migraña (no solo depresión); reducir siempre gradualmente.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "bupropion": DrugTransversalMeta(
        patient_role_es="Mejora ánimo/energía o apoya para dejar de fumar",
        default_indications=("depression_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Comprimidos de liberación modificada: tragar enteros (triturar aumenta riesgo de convulsiones).",
        schedule=DrugScheduleSpec("with_breakfast", "either", do_not_crush=True, swallowing_note_es="NUNCA partir ni triturar: eleva el riesgo de convulsiones."),
    ),
    "quetiapine": DrugTransversalMeta(
        patient_role_es="Estabiliza el ánimo, pensamientos o sueño bajo indicación psiquiátrica/neurológica",
        default_indications=("psychosis_mood", "sleep_anxiety"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="No suspender abruptamente; vigilar mareo al levantarse en mayores de 65 años.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "risperidone": DrugTransversalMeta(
        patient_role_es="Estabiliza pensamientos, conducta o ánimo bajo seguimiento especializado",
        default_indications=("psychosis_mood",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Ajustar siempre con el especialista.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "carbamazepine": DrugTransversalMeta(
        patient_role_es="Controla convulsiones, dolor facial nervioso (trigémino) o estabilidad del ánimo",
        default_indications=("epilepsy_neuralgia", "psychosis_mood"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe (riesgo de crisis convulsivas), salvo urgencia médica por erupción cutánea grave.",
        schedule=DrugScheduleSpec("with_dinner", "with_food_preferred", consistent_time_daily=True),
    ),
    "phenytoin": DrugTransversalMeta(
        patient_role_es="Previene crisis convulsivas (margen de dosis estrecho)",
        default_indications=("epilepsy_neuralgia",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe; separar de suplementos/nutrición enteral tipo Ensure®.",
        schedule=DrugScheduleSpec("with_dinner", "either", consistent_time_daily=True, separate_cations_h=2),
    ),
    "diazepam": DrugTransversalMeta(
        patient_role_es="Calmante muscular/ansiolítico de acción larga",
        default_indications=("sleep_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="En uso diario, reducir siempre de forma paulatina con médico; evitar alcohol y opioides.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "clonazepam": DrugTransversalMeta(
        patient_role_es="Controla ansiedad intensa o ciertos tipos de epilepsia",
        default_indications=("sleep_anxiety", "epilepsy_neuralgia"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe en uso continuo (riesgo de ansiedad rebote o convulsiones).",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "lorazepam": DrugTransversalMeta(
        patient_role_es="Ansiolítico o inductor del sueño de acción intermedia (Orfidal)",
        default_indications=("sleep_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="En uso regular, no suspender bruscamente; alto riesgo de somnolencia y caídas en mayores de 65 años.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "alprazolam": DrugTransversalMeta(
        patient_role_es="Ansiolítico de acción rápida",
        default_indications=("sleep_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe en uso diario; muy sensible a inhibidores CYP3A4 (claritromicina, fluconazol).",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),

    # --- Pain, Inflammation & Bone ---
    "tramadol": DrugTransversalMeta(
        patient_role_es="Analgésico para dolor moderado a fuerte (necesita activarse parcialmente en el hígado)",
        default_indications=("pain_inflammation",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Si no alivia el dolor junto a un antidepresivo, NUNCA subas la dosis por tu cuenta: consulta alternativa.",
        schedule=DrugScheduleSpec("flexible", "either"),
    ),
    "codeine": DrugTransversalMeta(
        patient_role_es="Analgésico/antitusivo que se transforma en morfina dentro del organismo",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Evitar en menores de 12 años y durante la lactancia materna.",
        schedule=DrugScheduleSpec("flexible", "either"),
    ),
    "ibuprofen": DrugTransversalMeta(
        patient_role_es="Antiinflamatorio para aliviar dolor agudo, fiebre o inflamación",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Fácilmente sustituible bajo consejo médico/farmacéutico si tomas anticoagulantes, antihipertensivos+diurético o tienes riñón delicado.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "celecoxib": DrugTransversalMeta(
        patient_role_es="Antiinflamatorio para dolor articular/inflamatorio",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Usar la menor dosis y duración posibles.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "meloxicam": DrugTransversalMeta(
        patient_role_es="Antiinflamatorio de acción prolongada para dolor articular/muscular",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Evitar duplicarlo con otros AINEs (ibuprofeno, naproxeno, diclofenaco).",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "naproxen": DrugTransversalMeta(
        patient_role_es="Antiinflamatorio para dolor o inflamación",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Conversar alternativas si tomas anticoagulantes o tienes problemas renales/gástricos.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "dexketoprofen": DrugTransversalMeta(
        patient_role_es="Antiinflamatorio de acción rápida para dolor agudo (Enantyum)",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Solo para cursos cortos; evitar combinar con otros AINEs o anticoagulantes.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "diclofenac": DrugTransversalMeta(
        patient_role_es="Antiinflamatorio potente para dolor articular, muscular o lumbar (Voltaren)",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Alto riesgo gástrico, renal y cardiovascular en mayores de 65 años; evitar con anticoagulantes o Triple Whammy.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", do_not_crush=True, swallowing_note_es="Si es gastrorresistente o Retard, tragar entero."),
    ),
    "metamizole": DrugTransversalMeta(
        patient_role_es="Analgésico y antipirético para dolor moderado/fuerte o fiebre (Nolotil / Dipirona)",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Consultar de urgencia si aparece fiebre súbita, escalofríos o dolor de garganta inexplicable.",
        schedule=DrugScheduleSpec("flexible", "either"),
    ),
    "acetaminophen": DrugTransversalMeta(
        patient_role_es="Alivia dolor y fiebre sin irritar el estómago ni el riñón (cuidando el tope diario del hígado)",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Suele ser la alternativa más segura frente a AINEs si respetas el máximo diario y evitas duplicarlo en antigripales/Zaldiar.",
        schedule=DrugScheduleSpec("flexible", "either"),
    ),
    "colchicine": DrugTransversalMeta(
        patient_role_es="Trata o previene crisis de gota o inflamación cardíaca (margen de seguridad estrecho)",
        default_indications=("gout",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="NUNCA combinar con claritromicina sin reevaluación médica urgente; diarrea intensa es señal de acumulación.",
        schedule=DrugScheduleSpec("with_dinner", "either"),
    ),
    "allopurinol": DrugTransversalMeta(
        patient_role_es="Baja el ácido úrico en sangre para prevenir ataques de gota",
        default_indications=("gout",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Consultar URGENTE si aparece sarpullido con fiebre; nunca sumar azatioprina sin ajuste drástico.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "prednisone": DrugTransversalMeta(
        patient_role_es="Corticoide antiinflamatorio o inmunomodulador",
        default_indications=("pain_inflammation", "oncology_transplant"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Si se toma por más de 1–2 semanas, NUNCA suspender de golpe (requiere bajada progresiva). Tomar de mañana con desayuno.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required"),
    ),
    "alendronate": DrugTransversalMeta(
        patient_role_es="Fortalece los huesos para prevenir fracturas por osteoporosis",
        default_indications=("osteoporosis",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Seguir estrictamente la regla de ayunas con vaso de agua sin acostarse 30–60 min y separado de calcio/lácteos.",
        schedule=DrugScheduleSpec("fasting_early", "empty_stomach", do_not_crush=True, stay_upright_min=30, separate_cations_h=2, swallowing_note_es="NUNCA triturar ni chupar: puede causar úlceras esofágicas graves."),
    ),
    "calcium carbonate": DrugTransversalMeta(
        patient_role_es="Suplemento de calcio para huesos (puede bloquear absorción de otros remedios si van juntos)",
        default_indications=("mineral_supplement", "osteoporosis"),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Separar siempre 2–4 horas de levotiroxina, tetraciclina, fluoroquinolonas y alendronato.",
        schedule=DrugScheduleSpec("midday", "with_food_preferred"),
    ),
    "ferrous sulfate": DrugTransversalMeta(
        patient_role_es="Suplemento de hierro para anemia (bloquea la absorción de varios medicamentos si se dan juntos)",
        default_indications=("mineral_supplement",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Separar 2–4 horas de levotiroxina, antibióticos (tetraciclina/levofloxacino) y calcio/lácteos.",
        expected_harmless_es=("heces de color verde oscuro o negruzco firme (efecto normal del hierro)",),
        schedule=DrugScheduleSpec("midday", "either"),
    ),

    # --- Endocrine, Infectious, Oncology, Transplant ---
    "sulfamethoxazole": DrugTransversalMeta(
        patient_role_es="Antibiótico (parte de cotrimoxazol / Bactrim / Septrin)",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Avisar siempre si tomas warfarina o Sintrom (sube rápidamente el INR).",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "trimethoprim": DrugTransversalMeta(
        patient_role_es="Antibiótico (parte de cotrimoxazol) que puede elevar el potasio en sangre",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Vigilar potasio si tomas enalapril, losartán o espironolactona.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "fluconazole": DrugTransversalMeta(
        patient_role_es="Antifúngico contra infecciones por hongos/cándida",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Inhibe varias enzimas hepáticas: revisar siempre anticoagulantes y estatinas.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "voriconazole": DrugTransversalMeta(
        patient_role_es="Antifúngico especializado para infecciones fúngicas graves",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Tomar 1 hora antes o 1 hora después de las comidas; alto potencial de interacciones.",
        schedule=DrugScheduleSpec("before_breakfast", "empty_stomach"),
    ),
    "rifampin": DrugTransversalMeta(
        patient_role_es="Antibiótico antimicobacteriano que acelera la eliminación de muchos medicamentos",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Completar estrictamente el esquema supervisado.",
        expected_harmless_es=("coloración anaranjada inofensiva de orina, sudor y lágrimas (puede teñir lentes de contacto)",),
        schedule=DrugScheduleSpec("before_breakfast", "empty_stomach"),
    ),
    "metformin": DrugTransversalMeta(
        patient_role_es="Ayuda al cuerpo a controlar el azúcar en sangre (diabetes tipo 2)",
        default_indications=("diabetes",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar con comidas reduce diarrea/molestias; controlar riñón periódicamente.",
        schedule=DrugScheduleSpec("with_dinner", "with_food_preferred", do_not_crush=True, swallowing_note_es="Si es liberación prolongada (XR/LP), tragar entera sin partir."),
    ),
    "glibenclamide": DrugTransversalMeta(
        patient_role_es="Estimula la liberación de insulina para bajar el azúcar en sangre (riesgo de hipoglucemia)",
        default_indications=("diabetes",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="En mayores de 65 años vigilar sudor frío, temblor o confusión (baja de azúcar); tomar justo antes/con desayuno.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required"),
    ),
    "levothyroxine": DrugTransversalMeta(
        patient_role_es="Reemplaza la hormona tiroidea que regula tu energía y metabolismo",
        default_indications=("hypothyroidism",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Tomar siempre en ayunas solo con agua (30–60 min antes del desayuno) y separar 4 h de calcio, hierro y antiácidos.",
        schedule=DrugScheduleSpec("fasting_early", "empty_stomach", consistent_time_daily=True, separate_cations_h=4),
    ),
    "tamoxifen": DrugTransversalMeta(
        patient_role_es="Terapia hormonal oncológica que requiere activarse en el hígado (CYP2D6)",
        default_indications=("oncology_transplant",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender sin oncología; evitar antidepresivos que bloquean CYP2D6 (fluoxetina/paroxetina/bupropión).",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "tacrolimus": DrugTransversalMeta(
        patient_role_es="Inmunosupresor vital para evitar el rechazo de un órgano trasplantado",
        default_indications=("oncology_transplant",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender ni modificar horario sin tu equipo de trasplante; evitar pomelo, Hierba de San Juan y AINEs.",
        schedule=DrugScheduleSpec("before_breakfast", "empty_stomach", consistent_time_daily=True),
    ),
    "azathioprine": DrugTransversalMeta(
        patient_role_es="Inmunosupresor para enfermedades autoinmunes o trasplantes",
        default_indications=("oncology_transplant",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Vigilar hemograma y fiebre; NUNCA añadir alopurinol sin ajuste médico inmediato.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "mercaptopurine": DrugTransversalMeta(
        patient_role_es="Medicamento inmunosupresor/oncológico sensible a TPMT y NUDT15",
        default_indications=("oncology_transplant",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Separar de lácteos (la xantina oxidasa de la leche puede reducir su absorción) y evitar alopurinol sin ajuste.",
        schedule=DrugScheduleSpec("bedtime", "empty_stomach", separate_cations_h=2),
    ),
    "capecitabine": DrugTransversalMeta(
        patient_role_es="Quimioterapia oral sensible al gen DPYD (ciclos con semanas de descanso)",
        default_indications=("oncology_transplant",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar dentro de los 30 min después de una comida siguiendo los ciclos de oncología; pausar y consultar URGENTE ante diarrea severa, fiebre o llagas bucales.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required", do_not_crush=True, swallowing_note_es="Comprimido citotóxico: NO partir ni triturar; lavarse las manos tras manipular."),
    ),
    "fluorouracil": DrugTransversalMeta(
        patient_role_es="Quimioterapia intravenosa sensible al gen DPYD",
        default_indications=("oncology_transplant",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Manejo exclusivo por oncología; testeo DPYD previo recomendado por EMA/AEMPS/CPIC.",
        schedule=DrugScheduleSpec("flexible", "either"),
    ),
    # --- Everyday LATAM & Spain v0.4.0 Expansion ---
    "bisoprolol": DrugTransversalMeta(
        patient_role_es="Protege el corazón y baja la presión o palpitaciones",
        default_indications=("hypertension_hf", "arrhythmia"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA cortar de golpe (riesgo de taquicardia o subida brusca de presión).",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "valsartan": DrugTransversalMeta(
        patient_role_es="Controla la presión arterial y cuida corazón y riñones",
        default_indications=("hypertension_hf",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Tomar todos los días sin saltos; evitar sales con potasio (Biosal).",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "olmesartan": DrugTransversalMeta(
        patient_role_es="Controla la presión arterial diariamente",
        default_indications=("hypertension_hf",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Mantener toma diaria continua; avisar si aparece diarrea crónica inusual.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "empagliflozin": DrugTransversalMeta(
        patient_role_es="Baja el azúcar y protege corazón y riñones eliminando glucosa por la orina",
        default_indications=("diabetes", "hypertension_hf"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Mantener buena hidratación; consultar al médico si pausar temporalmente ante fiebre alta, vómitos o cirugía.",
        schedule=DrugScheduleSpec("with_breakfast", "either", avoid_bedtime_diuresis=True),
    ),
    "dapagliflozin": DrugTransversalMeta(
        patient_role_es="Controla el azúcar y protege corazón y riñones",
        default_indications=("diabetes", "hypertension_hf"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Consultar al médico si pausar brevemente en días de deshidratación, vómitos o cirugía.",
        schedule=DrugScheduleSpec("with_breakfast", "either", avoid_bedtime_diuresis=True),
    ),
    "gliclazide": DrugTransversalMeta(
        patient_role_es="Ayuda a bajar el azúcar en sangre estimulando insulina",
        default_indications=("diabetes",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar siempre con el desayuno; no saltarse comidas para evitar bajones de azúcar.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required", do_not_crush=True, swallowing_note_es="Comprimido de liberación modificada (MR): tragar entero."),
    ),
    "ezetimibe": DrugTransversalMeta(
        patient_role_es="Reduce la absorción de colesterol en el intestino (trabaja en equipo con la estatina)",
        default_indications=("dyslipidemia_cv",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Puede tomarse a cualquier hora; potencia el control del colesterol LDL junto a estatinas.",
        schedule=DrugScheduleSpec("with_dinner", "either"),
    ),
    "tamsulosin": DrugTransversalMeta(
        patient_role_es="Relaja la próstata y facilita orinar mejor",
        default_indications=("prostate",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Levantarse despacio de la cama al inicio para evitar mareos.",
        schedule=DrugScheduleSpec("with_dinner", "with_food_preferred", do_not_crush=True, swallowing_note_es="Cápsula de liberación prolongada: tragar entera sin abrir ni triturar."),
    ),
    "pregabalin": DrugTransversalMeta(
        patient_role_es="Calma el dolor de origen nervioso, ciática o ansiedad",
        default_indications=("neuropathic_pain", "depression_anxiety"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NO suspender de golpe (riesgo de insomnio, rebote de ansiedad o malestar); ajustar si hay deterioro renal.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "gabapentin": DrugTransversalMeta(
        patient_role_es="Alivia dolor neuropático o previene crisis nerviosas",
        default_indications=("neuropathic_pain", "epilepsy_neuralgia"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="No cortar bruscamente; separar 2 h de antiácidos (Almax/Mylanta).",
        schedule=DrugScheduleSpec("bedtime", "either", separate_cations_h=2),
    ),
    "duloxetine": DrugTransversalMeta(
        patient_role_es="Regula el ánimo, ansiedad o alivia el dolor nervioso crónico",
        default_indications=("depression_anxiety", "neuropathic_pain"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NO suspender de golpe (riesgo de mareos y síntomas de retirada).",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", do_not_crush=True, swallowing_note_es="Cápsula gastrorresistente: tragar entera sin abrir."),
    ),
    "mirtazapine": DrugTransversalMeta(
        patient_role_es="Ayuda a mejorar el ánimo, el sueño y el apetito",
        default_indications=("depression_anxiety", "sleep_anxiety"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Tomar antes de dormir; bajar gradualmente con tu médico cuando corresponda.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "trazodone": DrugTransversalMeta(
        patient_role_es="Apoya el sueño nocturno o el equilibrio del ánimo",
        default_indications=("sleep_anxiety", "depression_anxiety"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Tomar tras la cena o antes de acostarse; levantarse despacio de noche.",
        schedule=DrugScheduleSpec("bedtime", "with_food_preferred"),
    ),
    "zolpidem": DrugTransversalMeta(
        patient_role_es="Inductor del sueño de acción corta (para uso temporal supervisado)",
        default_indications=("sleep_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Tomar justo al acostarse sin alcohol; si llevas semanas usándolo, planificar retiro gradual con tu médico.",
        schedule=DrugScheduleSpec("bedtime", "empty_stomach"),
    ),
    "valproic acid": DrugTransversalMeta(
        patient_role_es="Previene convulsiones o estabiliza el ánimo",
        default_indications=("epilepsy_neuralgia", "psychosis_mood"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe (riesgo de crisis); contraindicado en embarazo sin plan neurológico.",
        schedule=DrugScheduleSpec("with_dinner", "with_food_preferred", do_not_crush=True, swallowing_note_es="Tableta de liberación prolongada/entérica: no triturar."),
    ),
    "lamotrigine": DrugTransversalMeta(
        patient_role_es="Estabiliza el ánimo o previene crisis convulsivas",
        default_indications=("epilepsy_neuralgia", "psychosis_mood"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender ni reiniciar dosis altas de golpe; consultar URGENTE ante cualquier sarpullido nuevo.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "lithium": DrugTransversalMeta(
        patient_role_es="Estabilizador del ánimo que requiere niveles estables en sangre",
        default_indications=("psychosis_mood",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe; evitar AINEs (ibuprofeno/diclofenaco) y mantener buena hidratación.",
        schedule=DrugScheduleSpec("with_dinner", "with_food_preferred", consistent_time_daily=True, do_not_crush=True, swallowing_note_es="Si es liberación prolongada (Plenur), no triturar."),
    ),
    "cyclobenzaprine": DrugTransversalMeta(
        patient_role_es="Relajante muscular para contracturas agudas (uso muy breve)",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Produce sueño y boca seca; evitar conducir y evitar en mayores de 65 años.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "ketoprofen": DrugTransversalMeta(
        patient_role_es="Antiinflamatorio para aliviar dolor e inflamación puntuales",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Tomar con comida el menor número de días posible; evitar si tomas anticoagulantes o tienes problemas renales.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required"),
    ),
    "nitrofurantoin": DrugTransversalMeta(
        patient_role_es="Antibiótico específico para infecciones de orina",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Completar los días recetados siempre junto a una comida.",
        expected_harmless_es=("orina color amarillo intenso o pardo inofensivo",),
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required"),
    ),
    "domperidone": DrugTransversalMeta(
        patient_role_es="Alivia náuseas, vómitos o pesadez gástrica (uso muy breve)",
        default_indications=("nausea",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Usar por pocos días antes de comer; NUNCA combinar con claritromicina o fluconazol.",
        schedule=DrugScheduleSpec("before_breakfast", "before_meal_30_60m"),
    ),
    "methotrexate": DrugTransversalMeta(
        patient_role_es="Regula defensas en artritis o psoriasis (¡ATENCIÓN: toma SEMANAL!)",
        default_indications=("autoimmune_rheum",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Se toma SOLO 1 DÍA A LA SEMANA (nunca a diario); acompañar de ácido fólico en días distintos y consultar URGENTE para pausar si aparece fiebre, llagas en la boca o infección.",
        schedule=DrugScheduleSpec("weekly_fixed", "either", consistent_time_daily=False),
    ),
    "oral contraceptive": DrugTransversalMeta(
        patient_role_es="Anticonceptivo hormonal diario",
        default_indications=("contraception",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar a la misma hora cada día; antibióticos inductores (rifampicina), antiepilépticos o Hierba de San Juan reducen su protección.",
        schedule=DrugScheduleSpec("bedtime", "either", consistent_time_daily=True),
    ),
    "cetirizine": DrugTransversalMeta(
        patient_role_es="Alivia síntomas de alergia (estornudos, picazón, urticaria)",
        default_indications=("allergy_asthma",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Puede dar algo de sueño en personas sensibles; preferir toma nocturna si produce somnolencia.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "loratadine": DrugTransversalMeta(
        patient_role_es="Alivia síntomas de alergia con mínimo sueño",
        default_indications=("allergy_asthma",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Puede suspenderse cuando terminan los síntomas alérgicos.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "salbutamol": DrugTransversalMeta(
        patient_role_es="Inhalador de rescate rápido para abrir los bronquios",
        default_indications=("allergy_asthma",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Si necesitas usarlo con mayor frecuencia cada semana, consulta para ajustar tu tratamiento de base.",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "itraconazole": DrugTransversalMeta(
        patient_role_es="Antifúngico azol para infecciones por hongos (cápsulas requieren comida y acidez gástrica)",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Completar el ciclo indicado; tomar las CÁPSULAS siempre justo después de una comida completa y evitar omeprazol/P-CABs.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required", consistent_time_daily=True),
    ),
    "vitamin d": DrugTransversalMeta(
        patient_role_es="Ayuda a absorber calcio y fortalecer los huesos y defensas",
        default_indications=("mineral_supplement", "osteoporosis"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Se absorbe mejor con una comida principal.",
        schedule=DrugScheduleSpec("midday", "with_food_preferred"),
    ),
    "vitamin b12": DrugTransversalMeta(
        patient_role_es="Vitamina esencial para nervios, energía y glóbulos rojos",
        default_indications=("mineral_supplement",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Útil especialmente en uso prolongado de metformina o protectores gástricos si el examen muestra niveles bajos.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    # --- v0.7.0 High-Frequency Everyday & Safety Metadata ---
    "olanzapine": DrugTransversalMeta(
        patient_role_es="Estabiliza el ánimo, el pensamiento o el descanso profundo según indicación psiquiátrica",
        default_indications=("depression_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe (riesgo de recaída o insomnio de rebote); coordinar siempre con psiquiatría.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "semaglutide": DrugTransversalMeta(
        patient_role_es="Regula el azúcar en sangre, frena el apetito y protege el corazón (agonista GLP-1)",
        default_indications=("diabetes",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="La presentación inyectable (Ozempic/Wegovy) es SEMANAL el mismo día; si usas Rybelsus oral, va diario en ayunas con un pequeño sorbo de agua.",
        schedule=DrugScheduleSpec("weekly_fixed", "either"),
    ),
    "tirzepatide": DrugTransversalMeta(
        patient_role_es="Agonista dual GIP/GLP-1 semanal para diabetes tipo 2 y control metabólico",
        default_indications=("diabetes",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Se aplica 1 vez por semana el mismo día; avisar si tomas anticonceptivos orales durante las 4 semanas tras iniciar o subir dosis.",
        schedule=DrugScheduleSpec("weekly_fixed", "either"),
    ),
    "liraglutide": DrugTransversalMeta(
        patient_role_es="Agonista GLP-1 inyectable diario para control glucémico y metabólico",
        default_indications=("diabetes",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Mantener a una hora fija diaria; iniciar con titulación gradual para reducir náuseas.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "fosfomycin": DrugTransversalMeta(
        patient_role_es="Antibiótico de dosis única (habitualmente 1 sobre) para infección urinaria baja",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Tomar el sobre disuelto en agua por la noche, con estómago vacío y después de vaciar la vejiga para que actúe durante el sueño.",
        schedule=DrugScheduleSpec("single_dose", "empty_stomach"),
    ),
    "fluconazole": DrugTransversalMeta(
        patient_role_es="Antifúngico contra hongos (como candidiasis vaginal; frecuentemente dosis única de 150 mg)",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="En candidiasis habitual suele bastar una dosis única de 150 mg; no corta las pastillas anticonceptivas.",
        schedule=DrugScheduleSpec("single_dose", "either"),
    ),
    "phenazopyridine": DrugTransversalMeta(
        patient_role_es="Calma el ardor y dolor al orinar (no cura la infección, solo alivia el síntoma)",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Usar máximo 2 días junto al antibiótico indicado; tiñe la orina de color naranja intenso de forma esperada e inofensiva.",
        expected_harmless_es=("orina color naranja o rojizo intenso (esperado e inofensivo; puede manchar ropa interior o lentes de contacto)",),
        schedule=DrugScheduleSpec("prn_as_needed", "with_food_preferred"),
    ),
    "clotrimazole": DrugTransversalMeta(
        patient_role_es="Antifúngico local en óvulos o crema para candidiasis (sin interacciones con pastillas orales)",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Aplicar preferentemente por la noche al acostarse; puede debilitar preservativos de látex mientras se usa.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "sildenafil": DrugTransversalMeta(
        patient_role_es="Mejora el flujo sanguíneo en disfunción eréctil (uso puntual, 30–60 min antes)",
        default_indications=(),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="NUNCA combinar con nitratos para el corazón (isosorbida/nitroglicerina) en un margen de 24 horas.",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "tadalafil": DrugTransversalMeta(
        patient_role_es="Inhibidor PDE-5 de acción prolongada (36–48 h) para disfunción eréctil o síntomas prostáticos",
        default_indications=(),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="NUNCA combinar con nitratos cardíacos en al menos 48 horas tras su toma.",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "isosorbide mononitrate": DrugTransversalMeta(
        patient_role_es="Nitrato que dilata las arterias coronarias para prevenir dolor de pecho (angina)",
        default_indications=("antiplatelet_cv",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Medicación cardíaca esencial: NUNCA suspender de golpe y NUNCA mezclar con sildenafilo o tadalafilo.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "nitroglycerin": DrugTransversalMeta(
        patient_role_es="Nitrato vasodilatador coronario (rescate de angina o parches)",
        default_indications=("antiplatelet_cv",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA combinar con sildenafilo ni tadalafilo (riesgo de caída fatal de presión arterial).",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "doxazosin": DrugTransversalMeta(
        patient_role_es="Relaja la próstata y los vasos sanguíneos para facilitar la micción o bajar la presión",
        default_indications=("hypertension",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar por la noche al acostarse para evitar mareos al levantarse.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "phenylephrine": DrugTransversalMeta(
        patient_role_es="Descongestionante nasal incluido en muchos antigripales (puede subir la presión arterial)",
        default_indications=(),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Evitar si tienes hipertensión arterial o problemas cardíacos; preferir lavado nasal salino.",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "pseudoephedrine": DrugTransversalMeta(
        patient_role_es="Descongestionante oral potente (puede elevar la presión y el pulso)",
        default_indications=(),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Evitar en hipertensión no controlada y antes de dormir.",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "dextromethorphan": DrugTransversalMeta(
        patient_role_es="Calma la tos seca irritativa (sin flema)",
        default_indications=(),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Uso breve solo para tos seca; evitar si tomas antidepresivos sin confirmar.",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "chlorpheniramine": DrugTransversalMeta(
        patient_role_es="Antihistamínico clásico para alergia o resfrío (causa somnolencia importante)",
        default_indications=("allergy_asthma",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Evitar en mayores de 65 años por somnolencia, confusión y riesgo de caídas (preferir cetirizina/loratadina/bilastina).",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "ketorolac": DrugTransversalMeta(
        patient_role_es="Antiinflamatorio muy potente para dolor agudo breve (máximo 5 días)",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Nunca usar por más de 5 días continuos por alto riesgo gástrico y renal.",
        schedule=DrugScheduleSpec("prn_as_needed", "with_food_required"),
    ),
    "ergotamine": DrugTransversalMeta(
        patient_role_es="Antimigrañoso de rescate puntual para crisis de migraña (estrecha vasos sanguíneos)",
        default_indications=("neuropathic_pain",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Solo uso muy puntual en crisis; contraindicado con claritromicina/antifúngicos CYP3A4, triptanes y embarazo.",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "sumatriptan": DrugTransversalMeta(
        patient_role_es="Triptán de rescate para cortar crisis de migraña",
        default_indications=("neuropathic_pain",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Uso puntual en crisis; separar al menos 24 h de ergotamina (Migranol).",
        schedule=DrugScheduleSpec("prn_as_needed", "either"),
    ),
    "melatonin": DrugTransversalMeta(
        patient_role_es="Suplemento que ayuda a sincronizar el reloj del sueño",
        default_indications=("insomnia",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Tomar 30–60 min antes de dormir; vigilar somnolencia sumada si tomas benzodiacepinas.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "magnesium": DrugTransversalMeta(
        patient_role_es="Suplemento mineral para músculo, descanso o reposición",
        default_indications=("mineral_supplement",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Separar al menos 2 horas de antibióticos (tetraciclinas/quinolonas) y 4 horas de levotiroxina.",
        schedule=DrugScheduleSpec("with_dinner", "with_food_preferred", separate_cations_h=2),
    ),
    "st johns wort": DrugTransversalMeta(
        patient_role_es="Planta medicinal para ánimo leve, pero con múltiples interacciones hepáticas graves",
        default_indications=(),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Evitar junto a antidepresivos, anticonceptivos, anticoagulantes y clonazepam.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred"),
    ),
    "cannabidiol": DrugTransversalMeta(
        patient_role_es="Suplemento cannabinoide (CBD) que inhibe enzimas hepáticas CYP2C19 y CYP3A4",
        default_indications=(),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Comentar siempre con tu médico si tomas benzodiacepinas, antidepresivos, clopidogrel o anticoagulantes.",
        schedule=DrugScheduleSpec("with_dinner", "with_food_preferred"),
    ),
    "valerian": DrugTransversalMeta(
        patient_role_es="Planta medicinal relajante para el descanso",
        default_indications=("insomnia",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Evitar combinar con benzodiacepinas, zolpidem o alcohol por exceso de sueño.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "folic acid": DrugTransversalMeta(
        patient_role_es="Vitamina B9 esencial en embarazo, anemia y como protector con metotrexato",
        default_indications=("mineral_supplement",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Muy seguro; en embarazo mantener la dosis diaria indicada.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "budesonide": DrugTransversalMeta(
        patient_role_es="Corticoide inhalado diario para desinflamar los bronquios y prevenir crisis de asma",
        default_indications=("allergy_asthma",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Es tratamiento de control diario (no de rescate); enjuagar la boca con agua tras cada inhalación.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    # --- v0.8.0 High-Volume Outpatient & High-Concomitance Metadata ---
    "nirmatrelvir/ritonavir": DrugTransversalMeta(
        patient_role_es="Antiviral de 5 días contra COVID-19 (requiere revisar toda tu medicación antes de empezar)",
        default_indications=("infection_acute",),
        discontinuation_class="complete_full_course",
        discontinuation_note_es="Completar los 5 días una vez que tu médico confirme que no choca con tus crónicos.",
        expected_harmless_es=("sabor metálico o amargo intenso en la boca durante los 5 días (desaparece al terminar)",),
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "insulin": DrugTransversalMeta(
        patient_role_es="Controla directamente el azúcar en sangre",
        default_indications=("diabetes",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender la insulina basal sin indicación médica; evitar alcohol en ayunas.",
        schedule=DrugScheduleSpec("bedtime", "either", consistent_time_daily=True),
    ),
    "propranolol": DrugTransversalMeta(
        patient_role_es="Controla pulso, presión, temblor, ansiedad física o previene migrañas",
        default_indications=("hypertension_hf", "migraine_prevent", "arrhythmia"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender bruscamente (riesgo de taquicardia o subida de presión de rebote).",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", consistent_time_daily=True),
    ),
    "diltiazem": DrugTransversalMeta(
        patient_role_es="Controla la presión arterial, angina o frecuencia cardíaca",
        default_indications=("hypertension_hf", "arrhythmia"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Mantener toma diaria continua; no partir ni triturar formas retard.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True, do_not_crush=True, swallowing_note_es="Formas retard/liberación prolongada: tragar entero."),
    ),
    "verapamil": DrugTransversalMeta(
        patient_role_es="Controla frecuencia cardíaca, presión arterial o previene cefalea en racimos",
        default_indications=("hypertension_hf", "arrhythmia"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Mantener toma regular; vigilar estreñimiento y avisar si tomas estatinas o anticoagulantes.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", consistent_time_daily=True, do_not_crush=True, swallowing_note_es="Formas retard: tragar entero sin triturar."),
    ),
    "chlorthalidone": DrugTransversalMeta(
        patient_role_es="Diurético diario para bajar la presión arterial eliminando exceso de sal/agua",
        default_indications=("hypertension_hf",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar en la mañana para evitar levantarse de noche a orinar.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_preferred", avoid_bedtime_diuresis=True),
    ),
    "eplerenone": DrugTransversalMeta(
        patient_role_es="Protege el corazón controlando la presión y la retención de líquidos sin perder potasio",
        default_indications=("hypertension_hf",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Evitar sales con potasio (Biosal) y respetar controles de potasio y riñón.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "edoxaban": DrugTransversalMeta(
        patient_role_es="Anticoagulante oral que previene trombos e ictus",
        default_indications=("anticoagulation",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender por cuenta propia (alto riesgo de trombosis); evitar AINEs sin indicación.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "prasugrel": DrugTransversalMeta(
        patient_role_es="Evita coágulos en las arterias del corazón o stents coronarios",
        default_indications=("antiplatelet_cv",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender sin autorización de cardiología.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "glimepiride": DrugTransversalMeta(
        patient_role_es="Baja el azúcar en sangre estimulando liberación de insulina",
        default_indications=("diabetes",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar con el desayuno y no saltarse comidas para prevenir hipoglucemias.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required", consistent_time_daily=True),
    ),
    "morphine": DrugTransversalMeta(
        patient_role_es="Analgésico opioide potente para dolor intenso supervisado",
        default_indications=("pain_inflammation",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Cero alcohol; nunca aumentar dosis por tu cuenta ni cortar de golpe si llevas semanas.",
        schedule=DrugScheduleSpec("with_breakfast", "either", do_not_crush=True, swallowing_note_es="Si es liberación prolongada (MST), tragar entero sin triturar."),
    ),
    "oxycodone": DrugTransversalMeta(
        patient_role_es="Analgésico opioide potente para dolor severo",
        default_indications=("pain_inflammation",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Cero alcohol; no partir ni triturar formas prolongadas (OxyContin/Targin).",
        schedule=DrugScheduleSpec("with_breakfast", "either", do_not_crush=True, swallowing_note_es="Liberación prolongada: tragar entero (triturar libera dosis peligrosa)."),
    ),
    "fentanyl": DrugTransversalMeta(
        patient_role_es="Analgésico opioide potente en parche/sublingual para dolor crónico intenso",
        default_indications=("pain_inflammation",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Cero alcohol; nunca aplicar calor sobre el parche ni retirarlo bruscamente sin plan médico.",
        schedule=DrugScheduleSpec("weekly_fixed", "either"),
    ),
    "tapentadol": DrugTransversalMeta(
        patient_role_es="Analgésico opioide dual para dolor intenso o neuropático",
        default_indications=("pain_inflammation", "neuropathic_pain"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Evitar alcohol; bajar gradualmente con tu médico tras uso prolongado.",
        schedule=DrugScheduleSpec("with_breakfast", "either", do_not_crush=True, swallowing_note_es="Formas retard (Palexia Retard): tragar entero."),
    ),
    "levetiracetam": DrugTransversalMeta(
        patient_role_es="Previene crisis epilépticas de forma diaria",
        default_indications=("epilepsy_neuralgia",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe (riesgo de crisis convulsivas).",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "topiramate": DrugTransversalMeta(
        patient_role_es="Previene migrañas frecuentes o crisis epilépticas",
        default_indications=("epilepsy_neuralgia", "migraine_prevent"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender bruscamente; hidratarse muy bien y consultar si usas anticonceptivos orales.",
        schedule=DrugScheduleSpec("bedtime", "either", consistent_time_daily=True),
    ),
    "desvenlafaxine": DrugTransversalMeta(
        patient_role_es="Regula el ánimo y la ansiedad",
        default_indications=("depression_anxiety",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NO suspender de golpe (síntomas intensos de retirada); tragar entero.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True, do_not_crush=True, swallowing_note_es="Comprimido de liberación prolongada: tragar entero."),
    ),
    "hydroxyzine": DrugTransversalMeta(
        patient_role_es="Antihistamínico sedante para picazón intensa o ansiedad puntual (evitar en >65 años)",
        default_indications=("allergy_asthma", "sleep_anxiety"),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Produce sueño y prolonga QT; usar menor dosis/días posibles y evitar en mayores de 65 años.",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "methylphenidate": DrugTransversalMeta(
        patient_role_es="Mejora la atención y control de impulsos en TDAH",
        default_indications=("adhd",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar por la mañana para no afectar el sueño; no triturar formas prolongadas (Concerta).",
        schedule=DrugScheduleSpec("with_breakfast", "either", do_not_crush=True, swallowing_note_es="Concerta / liberación prolongada: tragar entero."),
    ),
    "baclofen": DrugTransversalMeta(
        patient_role_es="Relajante muscular para espasticidad o contracturas",
        default_indications=("pain_inflammation",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender de golpe si llevas semanas tomándolo; evitar alcohol.",
        schedule=DrugScheduleSpec("bedtime", "with_food_preferred"),
    ),
    "tizanidine": DrugTransversalMeta(
        patient_role_es="Relajante muscular central para contracturas agudas",
        default_indications=("pain_inflammation",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="CONTRAINDICADA con ciprofloxacino; da sueño y baja la presión (evitar en >65 años).",
        schedule=DrugScheduleSpec("bedtime", "either"),
    ),
    "oxybutynin": DrugTransversalMeta(
        patient_role_es="Reduce urgencia urinaria (vejiga hiperactiva · carga anticolinérgica alta)",
        default_indications=("urology",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="En mayores de 65 años aumenta confusión y caídas (ACB=3); revisar alternativas con tu médico.",
        schedule=DrugScheduleSpec("with_dinner", "either"),
    ),
    "solifenacin": DrugTransversalMeta(
        patient_role_es="Reduce urgencia urinaria (vejiga hiperactiva · carga anticolinérgica alta)",
        default_indications=("urology",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Suma carga anticolinérgica (ACB=3); avisar si notas boca muy seca, estreñimiento o mareos.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "prednisolone": DrugTransversalMeta(
        patient_role_es="Corticoide antiinflamatorio para brotes agudos (asma, alergia, inflamación)",
        default_indications=("allergy_asthma", "pain_inflammation"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar por la mañana con comida; en cursos largos (>2 semanas) nunca suspender de golpe.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required"),
    ),
    "methylprednisolone": DrugTransversalMeta(
        patient_role_es="Corticoide antiinflamatorio para brotes agudos o autoinmunes",
        default_indications=("allergy_asthma", "autoimmune_rheum"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar con el desayuno; en cursos largos reducir gradualmente según receta.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required"),
    ),
    "deflazacort": DrugTransversalMeta(
        patient_role_es="Corticoide antiinflamatorio oral",
        default_indications=("allergy_asthma", "autoimmune_rheum"),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar por la mañana con comida; si llevas >2 semanas, bajar gradualmente con tu médico.",
        schedule=DrugScheduleSpec("with_breakfast", "with_food_required"),
    ),
    "fluticasone": DrugTransversalMeta(
        patient_role_es="Corticoide inhalado/nasal para control diario de asma, EPOC o rinitis",
        default_indications=("allergy_asthma",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Enjuagar la boca tras inhalar; avisar siempre si recibes Paxlovid, ritonavir o itraconazol.",
        schedule=DrugScheduleSpec("with_breakfast", "either"),
    ),
    "tiotropium": DrugTransversalMeta(
        patient_role_es="Broncodilatador inhalado diario de mantenimiento para EPOC o asma",
        default_indications=("allergy_asthma",),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="Inhalar a la misma hora cada día (NO tragar cápsulas); no sustituye al inhalador de rescate.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "isotretinoin": DrugTransversalMeta(
        patient_role_es="Retinoide oral para acné severo (requiere anticoncepción estricta y control médico)",
        default_indications=("dermatology",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="Tomar con comida grasa; NUNCA mezclar con doxiciclina/tetraciclinas y evitar totalmente embarazo.",
        schedule=DrugScheduleSpec("with_dinner", "with_food_required"),
    ),
    "cyclosporine": DrugTransversalMeta(
        patient_role_es="Inmunosupresor de margen estrecho para trasplante o enfermedad autoinmune",
        default_indications=("oncology_transplant", "autoimmune_rheum"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender ni cambiar de marca sin especialista; evitar pomelo, Hierba de San Juan y AINEs.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
    "mycophenolate": DrugTransversalMeta(
        patient_role_es="Inmunosupresor diario para trasplante o lupus",
        default_indications=("oncology_transplant", "autoimmune_rheum"),
        discontinuation_class="never_stop_abruptly",
        discontinuation_note_es="NUNCA suspender sin especialista; separar de antiácidos/hierro; contraindicado en embarazo.",
        schedule=DrugScheduleSpec("with_breakfast", "either", separate_cations_h=2, consistent_time_daily=True),
    ),
    "febuxostat": DrugTransversalMeta(
        patient_role_es="Reduce el ácido úrico en sangre a largo plazo para prevenir crisis de gota",
        default_indications=("gout",),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="CONTRAINDICADO con azatioprina/mercaptopurina; mantener diario incluso durante un brote.",
        schedule=DrugScheduleSpec("with_breakfast", "either", consistent_time_daily=True),
    ),
}


THERAPEUTIC_GOAL_LABELS_ES: dict[str, str] = {
    "cure": "Curar / Eliminar la causa",
    "control_symptoms": "Aliviar síntomas",
    "prevent_silent": "Protección silenciosa",
    "protect_other_drug": "Escudo de otro remedio",
    "replace_regulate": "Reemplazar / Regular equilibrio",
}

# Narrow therapeutic index drugs where brand/lab switching at clinic/pharmacy requires extra monitoring
NARROW_THERAPEUTIC_INDEX_NOTES_ES: dict[str, str] = {
    "levothyroxine": "Margen estrecho: si en el consultorio o farmacia cambian el laboratorio/marca de levotiroxina, avisa a tu médico para repetir TSH a las 6–8 semanas.",
    "warfarin": "Margen estrecho: mantén la misma marca si es posible; si cambia el laboratorio, confirma un control de INR cercano.",
    "acenocoumarol": "Margen estrecho: ante cambios de presentación o dosis de Sintrom, respeta el control de INR.",
    "carbamazepine": "Margen estrecho: intenta mantener siempre el mismo laboratorio/marca y avisa a neurología ante cualquier cambio.",
    "phenytoin": "Margen estrecho: evitar cambios bruscos de marca sin avisar a neurología.",
    "valproic acid": "Margen estrecho: procurar continuidad de marca/liberación y avisar ante cambios.",
    "lamotrigine": "Margen estrecho: mantener la misma marca y pauta gradual indicada.",
    "lithium": "Margen estrecho: mantener la misma marca y avisar ante cambios de presentación para vigilar litemia.",
    "tacrolimus": "Margen estrecho (trasplante): NUNCA cambiar de marca/liberación (ej. Prograf vs Advagraf) sin autorización expresa del equipo de trasplante.",
    "digoxin": "Margen estrecho: pequeñas variaciones de dosis o función renal alteran sus niveles.",
    "colchicine": "Margen terapéutico muy estrecho: nunca exceder la dosis máxima diaria indicada; la diarrea acuosa intensa o vómitos son el primer signo de intoxicación (pausar dosis nueva y consultar hoy).",
    "cyclosporine": "Margen muy estrecho (trasplante/inmunología): mantener siempre la misma marca/formulación y respetar niveles en sangre.",
    "clozapine": "Margen terapéutico estrecho (psiquiatría): controles hematológicos periódicos obligatorios; NUNCA cambiar hábito tabáquico ni sumar inhibidores CYP1A2 (fluvoxamina/ciprofloxacino) sin ajuste de niveles.",
    "flecainide": "Margen terapéutico estrecho (antiarrítmico): no cambiar dosis ni combinar con otros antiarrítmicos/inhibidores CYP2D6 sin seguimiento cardiológico y ECG.",
}

# Notable washout / persistent metabolic tail windows
WASHOUT_NOTES_ES: dict[str, str] = {
    "fluoxetine": "Efecto cola largo: aunque se suspenda fluoxetina, su efecto bloqueador sobre CYP2D6 y serotonina puede durar hasta 4–5 semanas.",
    "amiodarone": "Efecto cola muy prolongado: amiodarona permanece semanas o meses en el organismo incluso tras suspenderla.",
    "metronidazole": "Ventana tras terminar: evitar alcohol durante todo el tratamiento y al menos 72 horas después de la última cápsula.",
    "rifampin": "Efecto inductor residual: la aceleración enzimática de rifampicina puede tardar 1–2 semanas en normalizarse al finalizar.",
    "carbamazepine": "Al suspender carbamazepina, el metabolismo de otros remedios (ej. warfarina) se frena en 1–2 semanas y puede requerir reajuste.",
    "tadalafil": "Efecto prolongado (36–48 h): NUNCA usar nitratos cardíacos hasta pasadas al menos 48 horas desde la última toma.",
    "sildenafil": "Ventana de seguridad: NUNCA usar nitratos cardíacos hasta pasadas al menos 24 horas desde la última toma.",
    "nirmatrelvir/ritonavir": "Efecto inhibidor persistente (3–5 días tras terminar Paxlovid): esperar al menos 3 días (5 días en simvastatina) antes de reanudar medicamentos pausados según tu médico.",
    "terbinafine": "Efecto inhibidor residual sobre CYP2D6 que puede persistir varias semanas después de finalizar el tratamiento oral.",
}

# Curated drug-class defaults for (goal, onset_short_es, how_to_know_works_es, horizon_class, reassessment_note_es)
_ANTIBIOTIC_INNS = {
    "clarithromycin", "amoxicillin", "clavulanic acid", "metronidazole", "tetracycline",
    "doxycycline", "levofloxacin", "ciprofloxacin", "azithromycin", "sulfamethoxazole",
    "trimethoprim", "rifampin", "nitrofurantoin", "cefadroxil", "cephalexin", "cefuroxime",
    "erythromycin", "clindamycin", "fosfomycin", "gentamicin", "amikacin", "mupirocin",
}
_ANTIVIRAL_INNS = {"acyclovir", "valacyclovir", "nirmatrelvir/ritonavir"}
_PPI_INNS = {"omeprazole", "esomeprazole", "lansoprazole", "pantoprazole", "rabeprazole"}
_STATIN_INNS = {"atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "ezetimibe"}
_SSRI_SNRI_INNS = {
    "sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine",
    "fluvoxamine", "venlafaxine", "duloxetine", "desvenlafaxine", "mirtazapine",
}
_BENZO_Z_INNS = {
    "diazepam", "clonazepam", "lorazepam", "alprazolam", "bromazepam",
    "lormetazepam", "clorazepate", "clotiazepam", "zolpidem", "zopiclone",
}
_NSAID_INNS = {
    "ibuprofen", "naproxen", "meloxicam", "celecoxib", "dexketoprofen",
    "diclofenac", "aceclofenac", "ketoprofen", "ketorolac", "etoricoxib", "nimesulide", "lysine clonixinate",
}
_ANTICOAG_ANTIPLATELET_INNS = {
    "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran",
    "edoxaban", "enoxaparin", "clopidogrel", "ticagrelor", "prasugrel",
}
_ANTIHYPERTENSIVE_INNS = {
    "enalapril", "ramipril", "lisinopril", "perindopril",
    "losartan", "valsartan", "olmesartan", "candesartan", "telmisartan", "irbesartan",
    "sacubitril/valsartan", "amlodipine", "nifedipine", "lercanidipine", "methyldopa",
    "metoprolol", "bisoprolol", "carvedilol", "nebivolol", "atenolol", "propranolol",
    "diltiazem", "verapamil", "furosemide", "torasemide", "hydrochlorothiazide",
    "chlorthalidone", "indapamide", "spironolactone", "eplerenone", "doxazosin",
}
_DIABETES_INNS = {
    "metformin", "glibenclamide", "gliclazide", "glimepiride", "repaglinide",
    "empagliflozin", "dapagliflozin", "semaglutide", "tirzepatide", "liraglutide",
    "sitagliptin", "linagliptin", "vildagliptin", "insulin",
}


def resolve_horizon_and_goal(
    inn_en: str,
    purpose_code: str | None = None,
    is_chronic: bool = False,
) -> tuple[str, str, str, str, str, str | None, str | None, str | None]:
    """Return (goal, goal_label_es, onset_short_es, how_to_know_works_es, horizon_class, reassessment_note_es, washout_note_es, narrow_ti_note_es)."""
    inn = inn_en.lower()
    washout = WASHOUT_NOTES_ES.get(inn)
    narrow_ti = NARROW_THERAPEUTIC_INDEX_NOTES_ES.get(inn)

    # 1. Multipurpose dynamic overrides by purpose_code!
    if inn in _PPI_INNS:
        if purpose_code == "h_pylori":
            return (
                "cure", THERAPEUTIC_GOAL_LABELS_ES["cure"],
                "Reduce el ácido desde los primeros 2–3 días para que los antibióticos puedan eliminar H. pylori.",
                "La erradicación se confirma con test de aliento o antígeno en heces al menos 4 semanas después de terminar.",
                "short_course_fixed", None, washout, narrow_ti,
            )
        if purpose_code == "gastroprotection":
            return (
                "protect_other_drug", THERAPEUTIC_GOAL_LABELS_ES["protect_other_drug"],
                "Protege el estómago de forma continua tras 2–5 días de toma diaria antes del desayuno.",
                "Evita irritación o sangrado mientras sigas tomando el antiagregante, AINE o corticoide que lo motivó.",
                "review_after_weeks",
                "Revisar en control si el medicamento que requería protección sigue activo; no suspender bruscamente (evita rebote ácido)." if is_chronic else None,
                washout, narrow_ti,
            )
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "No es instantáneo como un antiácido: alcanza efecto pleno tras 2–5 días tomándolo diario en ayunas.",
            "Disminución sostenida de ardor y reflujo sin necesitar tomas extras.",
            "review_after_weeks",
            "Si llevas más de 8 semanas seguidas con protector gástrico por acidez, pregunta en tu control si puedes bajar dosis o planificar retirada gradual (evita rebote ácido)." if is_chronic else None,
            washout, narrow_ti,
        )

    if inn == "aspirin":
        if purpose_code == "pain_inflammation":
            return (
                "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
                "Alivia dolor o fiebre en 30–60 minutos.",
                "Disminución del dolor/fiebre; usar la menor cantidad de días posible.",
                "prn_minimal", None, washout, narrow_ti,
            )
        return (
            "prevent_silent", THERAPEUTIC_GOAL_LABELS_ES["prevent_silent"],
            "Protege las arterias desde el primer día sin producir ninguna sensación física.",
            "Escudo preventivo diario: su beneficio es evitar coágulos/infartos a largo plazo, no aliviar síntomas.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in ("bismuth subcitrate", "bismuth subsalicylate"):
        if purpose_code == "h_pylori" or inn == "bismuth subcitrate":
            return (
                "cure", THERAPEUTIC_GOAL_LABELS_ES["cure"],
                "Actúa localmente sobre la mucosa gástrica durante el ciclo de 10–14 días.",
                "Se evalúa con test de erradicación de H. pylori al menos 4 semanas después de finalizar.",
                "short_course_fixed", None, washout, narrow_ti,
            )
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "Alivia malestar estomacal o diarrea en 1–4 horas.",
            "Mejoría de síntomas digestivos; uso breve.",
            "prn_minimal", None, washout, narrow_ti,
        )

    if inn == "prednisone":
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "Empieza a desinflamar en 24–48 horas.",
            "Reducción de inflamación, brote alérgico o dolor articular.",
            "review_after_weeks",
            "Si llevas más de 2 semanas con prednisona, pregunta en control por plan de descenso gradual y cuidado óseo/gástrico." if is_chronic else None,
            washout, narrow_ti,
        )

    if inn in _ANTIVIRAL_INNS:
        if inn == "nirmatrelvir/ritonavir":
            return (
                "cure", THERAPEUTIC_GOAL_LABELS_ES["cure"],
                "Antiviral oral de 5 días para frenar la replicación viral en COVID-19 de riesgo (revisar cruces antes de iniciar).",
                "Completar el ciclo exacto de 5 días tras confirmar seguridad con tu esquema habitual.",
                "short_course_fixed", None, washout, narrow_ti,
            )
        return (
            "cure", THERAPEUTIC_GOAL_LABELS_ES["cure"],
            "Antiviral frente al virus herpes (simple o zóster); frena el brote con mayor eficacia al iniciarse en las primeras 48–72 horas.",
            "Secado de lesiones y alivio progresivo del ardor/dolor durante los 5 a 10 días del ciclo (mantener muy buena hidratación).",
            "short_course_fixed", None, washout, narrow_ti,
        )

    if inn == "methimazole":
        return (
            "replace_regulate", THERAPEUTIC_GOAL_LABELS_ES["replace_regulate"],
            "Reduce gradualmente el exceso de hormona tiroidea en 4–8 semanas (tratamiento sostenido habitual de 12 a 18 meses).",
            "Se confirma con controles periódicos de TSH y T4 libre; consultar URGENTE con hemograma si aparece fiebre o dolor de garganta.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn == "teriparatide":
        return (
            "prevent_silent", THERAPEUTIC_GOAL_LABELS_ES["prevent_silent"],
            "Estimula la formación de hueso nuevo durante un ciclo osteoformador finito (máximo 24 meses acumulados en la vida).",
            "Seguimiento con calcemia, vitamina D y densitometría; al finalizar el ciclo requiere terapia secuencial antiresortiva (p. ej. alendronato/denosumab) para consolidar el hueso ganado.",
            "review_after_weeks",
            "Duración máxima estricta: 24 meses acumulados en la vida, seguidos de terapia antiresortiva secuencial.",
            washout, narrow_ti,
        )

    if inn == "isotretinoin":
        return (
            "cure", THERAPEUTIC_GOAL_LABELS_ES["cure"],
            "Tratamiento dermatológico finito (habitualmente 16–24 semanas según dosis acumulada); al inicio puede haber brote transitorio.",
            "Mejoría sostenida del acné severo con control de GOT/GPT, triglicéridos y Plan de Prevención de Embarazos (β-hCG mensual en mujeres en edad fértil).",
            "review_after_weeks",
            "Curso finito (usualmente 4–6 meses) bajo Plan de Prevención de Embarazos y controles de laboratorio periódicos.",
            washout, narrow_ti,
        )

    if inn in ("clozapine", "quetiapine", "risperidone", "haloperidol", "aripiprazole"):
        return (
            "replace_regulate", THERAPEUTIC_GOAL_LABELS_ES["replace_regulate"],
            "Estabiliza los síntomas progresivamente en 2–6 semanas bajo seguimiento psiquiátrico continuo.",
            "Seguimiento clínico, metabólico y (en clozapina) hemograma/RAN periódico obligatorio; nunca suspender bruscamente.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in (
        "flecainide", "amiodarone", "digoxin", "ivabradine", "timolol", "latanoprost", "dorzolamide",
        "fluticasone", "salmeterol", "budesonide", "tiotropium", "beclometasone", "formoterol",
        "vilanterol", "umeclidinium", "glycopyrronium", "progestin only pill", "oral contraceptive",
        "carbamazepine", "oxcarbazepine", "topiramate", "levetiracetam", "valproic acid", "lamotrigine",
        "phenytoin", "clobazam", "lithium", "tacrolimus", "cyclosporine", "mycophenolate", "azathioprine",
        "methotrexate", "leflunomide", "sulfasalazine", "fingolimod", "siponimod", "teriflunomide",
        "tofacitinib", "enzalutamide", "apalutamide", "abiraterone", "imatinib", "dasatinib", "ribociclib",
        "palbociclib", "ibrutinib", "venetoclax", "osimertinib", "nilotinib", "sirolimus", "everolimus",
        "finerenone", "ranolazine", "sotalol", "dronedarone", "propafenone", "brexpiprazole", "lurasidone",
        "cariprazine", "paliperidone", "dolutegravir", "bictegravir", "darunavir", "cobicistat", "ritonavir",
        "emtricitabine", "tenofovir alafenamide", "lamivudine", "donepezil", "memantine", "hydrocortisone",
        "fludrocortisone", "mesalazine",
    ):
        goal_c = (
            "prevent_silent"
            if inn in (
                "flecainide", "amiodarone", "sotalol", "dronedarone", "propafenone", "timolol",
                "latanoprost", "dorzolamide", "fluticasone", "budesonide", "progestin only pill",
                "oral contraceptive", "finerenone",
            )
            else "replace_regulate"
        )
        onset_c = (
            "Tratamiento de mantenimiento semanal (SOLO 1 vez por semana en día fijo, nunca a diario)."
            if inn == "methotrexate"
            else (
                "Terapia antirretroviral diaria continua para mantener el virus indetectable."
                if inn in ("dolutegravir", "bictegravir", "darunavir", "cobicistat", "ritonavir", "emtricitabine", "tenofovir alafenamide", "lamivudine")
                else (
                    "Terapia oncológica/inmunomoduladora oral de uso prolongado bajo seguimiento especializado."
                    if inn in ("enzalutamide", "apalutamide", "abiraterone", "imatinib", "dasatinib", "ribociclib", "palbociclib", "ibrutinib", "venetoclax", "osimertinib", "nilotinib", "sirolimus", "everolimus", "fingolimod", "siponimod", "teriflunomide")
                    else "Tratamiento de mantenimiento o control sostenido (uso continuo según pauta médica)."
                )
            )
        )
        return (
            goal_c,
            THERAPEUTIC_GOAL_LABELS_ES[goal_c],
            onset_c,
            "Seguimiento periódico clínico y/o de laboratorio con el especialista.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn == "capecitabine":
        return (
            "cure", THERAPEUTIC_GOAL_LABELS_ES["cure"],
            "Quimioterapia oral en ciclos oncológicos definidos (usualmente 14 días de toma + 7 días de descanso).",
            "Seguimiento estrecho con oncología; pausar y consultar urgente ante diarrea intensa, mucositis o fiebre.",
            "review_after_weeks", None, washout, narrow_ti,
        )

    if inn == "sucralfate":
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "Recubre y protege directamente la mucosa gástrica/esofágica (no necesita absorberse a la sangre para actuar).",
            "Alivio del ardor y cicatrización de la mucosa en ciclos habituales de 4–8 semanas (separar 2–4 h de otros fármacos críticos).",
            "review_after_weeks", None, washout, narrow_ti,
        )

    if inn == "levothyroxine":
        return (
            "replace_regulate", THERAPEUTIC_GOAL_LABELS_ES["replace_regulate"],
            "Mejora gradual en 2–4 semanas; el equilibrio hormonal estable tarda 4–6 semanas.",
            "Se confirma midiendo TSH en sangre a las 6–8 semanas (no cambiar dosis por cómo te sientes el día 4).",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in _ANTIBIOTIC_INNS:
        if purpose_code == "h_pylori":
            return (
                "cure", THERAPEUTIC_GOAL_LABELS_ES["cure"],
                "Combate la bacteria durante los 10–14 días completos del esquema.",
                "Confirmar curación con test de aliento o antígeno fecal ≥4 semanas tras finalizar.",
                "short_course_fixed", None, washout, narrow_ti,
            )
        return (
            "cure", THERAPEUTIC_GOAL_LABELS_ES["cure"],
            "Suele aliviar fiebre o síntomas en 48–72 horas, pero la bacteria requiere completar todos los días.",
            "Baja de fiebre y mejoría al día 2–3; si no hay cambio tras 72 h, consultar al médico.",
            "short_course_fixed", None, washout, narrow_ti,
        )

    if inn in _STATIN_INNS:
        return (
            "prevent_silent", THERAPEUTIC_GOAL_LABELS_ES["prevent_silent"],
            "Baja el colesterol LDL en 4–6 semanas sin dar ningún síntoma palpable.",
            "Se verifica con examen de perfil lipídico (colesterol LDL) en tus controles periódicos.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in _ANTICOAG_ANTIPLATELET_INNS:
        return (
            "prevent_silent", THERAPEUTIC_GOAL_LABELS_ES["prevent_silent"],
            "Protege activamente contra coágulos y embolias sin dar ninguna sensación física.",
            "Con warfarina/Sintrom se mide mediante controles periódicos de INR; con clopidogrel/apixabán/rivaroxabán, mediante adherencia diaria sin saltos.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in _ANTIHYPERTENSIVE_INNS:
        return (
            "prevent_silent", THERAPEUTIC_GOAL_LABELS_ES["prevent_silent"],
            "Empieza a bajar la presión en horas/días y estabiliza su efecto pleno en 2–4 semanas.",
            "Se comprueba midiendo la presión arterial en casa (tensiómetro/AMPA) o en control, NO por si duele la cabeza.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in _DIABETES_INNS:
        return (
            "prevent_silent", THERAPEUTIC_GOAL_LABELS_ES["prevent_silent"],
            "Comienza a regular el azúcar desde la primera semana y consolida en 2–3 meses.",
            "Se confirma con hemoglobina glicosilada (HbA1c cada 3–6 meses) y controles de glucemia.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in _SSRI_SNRI_INNS:
        return (
            "replace_regulate", THERAPEUTIC_GOAL_LABELS_ES["replace_regulate"],
            "Primeras mejoras en 2–4 semanas (pleno en 6–8 sem); las náuseas o inquietud de los días 1–7 suelen ceder solas.",
            "Mejoría progresiva en descanso, angustia y funcionalidad diaria; sostener el plazo acordado evita recaídas.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in _BENZO_Z_INNS:
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "Efecto calmante o inductor del sueño en 30–60 minutos.",
            "Alivio puntual de ansiedad aguda o insomnio; su eficacia disminuye con el uso prolongado.",
            "review_after_weeks",
            "Si llevas más de 4–12 semanas tomándolo de forma continua, pregunta en tu control por un plan gradual y seguro de reducción (nunca cortar de golpe)." if is_chronic else None,
            washout, narrow_ti,
        )

    if inn in _NSAID_INNS:
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "Alivia dolor e inflamación en 30–90 minutos.",
            "Reducción del dolor agudo; usar la mínima dosis y el menor número de días.",
            "prn_minimal",
            "El uso continuo de antiinflamatorios por más de 1–2 semanas eleva el riesgo gástrico, renal y de presión; conversa alternativas más seguras en control." if is_chronic else None,
            washout, narrow_ti,
        )

    if inn == "acetaminophen":
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "Alivia fiebre o dolor leve a moderado en 30–60 minutos.",
            "Mejoría de fiebre o malestar; respetar el intervalo de horas y no sumar antigripales que también contengan paracetamol.",
            "prn_minimal", None, washout, narrow_ti,
        )

    if inn in ("metamizole", "tramadol", "codeine", "cyclobenzaprine", "ondansetron", "domperidone", "salbutamol", "ergotamine", "sumatriptan", "chlorpheniramine", "phenylephrine", "pseudoephedrine", "dextromethorphan", "phenazopyridine", "sildenafil", "tadalafil", "pargeverine", "scopolamine butylbromide"):
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "Actúa en minutos a 1 hora para aliviar el síntoma agudo o puntual.",
            "Si los síntomas no ceden o empeoran, NO dupliques la dosis por tu cuenta: consulta.",
            "prn_minimal", None, washout, narrow_ti,
        )

    if inn == "fluconazole":
        return (
            "cure", THERAPEUTIC_GOAL_LABELS_ES["cure"],
            "Antifúngico que actúa sobre la infección por hongos (en candidiasis vaginal suele ser dosis única de 150 mg y alivia en 24–72 h).",
            "Mejoría progresiva de picazón/molestias en 2–3 días; si no cede tras una semana, consultar.",
            "short_course_fixed", None, washout, narrow_ti,
        )

    if inn == "colchicine":
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "Reduce la inflamación aguda de la gota en 12–24 horas (y previene brotes durante los primeros meses al iniciar alopurinol).",
            "Alivio del dolor articular; suspender dosis extra y consultar HOY si aparece diarrea acuosa intensa o vómitos.",
            "review_after_weeks", None, washout, narrow_ti,
        )

    if inn in ("semaglutide", "tirzepatide", "liraglutide"):
        return (
            "prevent_silent", THERAPEUTIC_GOAL_LABELS_ES["prevent_silent"],
            "Regula la glucosa y el apetito de forma gradual con titulación de dosis (las náuseas leves iniciales suelen mejorar en 2–4 semanas).",
            "Se confirma con hemoglobina glicosilada (HbA1c cada 3–6 meses) y controles médicos periódicos.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn == "olanzapine":
        return (
            "replace_regulate", THERAPEUTIC_GOAL_LABELS_ES["replace_regulate"],
            "Estabiliza el descanso desde los primeros días y consolida su efecto pleno en 2–4 semanas.",
            "Seguimiento con tu médico/psiquiatra (incluyendo control metabólico periódico); nunca suspender de golpe.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn == "allopurinol":
        return (
            "prevent_silent", THERAPEUTIC_GOAL_LABELS_ES["prevent_silent"],
            "Baja el ácido úrico en 2–4 semanas; al principio puede haber un brote pasajero (no suspender sin consultar).",
            "Examen de ácido úrico sérico (<6 mg/dL) y menos crisis de gota en los meses siguientes.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn == "alendronate":
        return (
            "prevent_silent", THERAPEUTIC_GOAL_LABELS_ES["prevent_silent"],
            "Fortalece el hueso de forma silenciosa durante meses y años sin síntomas perceptibles.",
            "Densitometría ósea periódica (cada 1–2 años) y prevención de fracturas.",
            "review_after_weeks",
            "Tras 3–5 años continuos de alendronato, tu médico suele evaluar si conviene continuar o hacer una pausa programada." if is_chronic else None,
            washout, narrow_ti,
        )

    if inn == "ferrous sulfate":
        return (
            "replace_regulate", THERAPEUTIC_GOAL_LABELS_ES["replace_regulate"],
            "Reponer reservas de hierro lleva habitualmente 3 a 6 meses continuos.",
            "Se confirma con exámenes de sangre (ferritina y hemograma).",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in ("calcium carbonate", "vitamin d", "vitamin b12", "folic acid", "magnesium", "omega 3", "zinc"):
        return (
            "replace_regulate", THERAPEUTIC_GOAL_LABELS_ES["replace_regulate"],
            "Aporta o repone nutrientes de forma progresiva a lo largo de semanas o meses.",
            "Seguimiento según exámenes de sangre o etapa clínica (ej. embarazo o controles óseos).",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    if inn in ("pregabalin", "gabapentin", "amitriptyline"):
        return (
            "control_symptoms", THERAPEUTIC_GOAL_LABELS_ES["control_symptoms"],
            "El alivio del dolor nervioso o migraña suele construirse gradualmente en 1–3 semanas.",
            "Menor intensidad de punzadas, hormigueo o crisis de dolor en tu bitácora diaria.",
            "chronic_maintenance", None, washout, narrow_ti,
        )

    return (
        "replace_regulate" if is_chronic else "control_symptoms",
        THERAPEUTIC_GOAL_LABELS_ES["replace_regulate" if is_chronic else "control_symptoms"],
        "Sigue la pauta y horarios indicados; pregunta en farmacia o consulta cuándo esperar el efecto.",
        "Seguimiento clínico o exámenes periódicos acordados con tu profesional de salud.",
        "chronic_maintenance" if is_chronic else "prn_minimal",
        None, washout, narrow_ti,
    )


def _apply_v105_transversal_expansion() -> None:
    from app.data.vademecum_expansion_v105 import build_extra_transversal_meta_v105

    TRANSVERSAL_META_BY_INN.update(build_extra_transversal_meta_v105(DrugTransversalMeta, DrugScheduleSpec))


def _apply_v110_transversal_expansion() -> None:
    from app.data.vademecum_expansion_v110 import build_extra_transversal_meta_v110

    TRANSVERSAL_META_BY_INN.update(build_extra_transversal_meta_v110(DrugTransversalMeta, DrugScheduleSpec))


def _apply_v120_transversal_expansion() -> None:
    from app.data.vademecum_expansion_v120 import build_extra_transversal_meta_v120

    TRANSVERSAL_META_BY_INN.update(build_extra_transversal_meta_v120(DrugTransversalMeta, DrugScheduleSpec))


def _apply_v290_transversal_expansion() -> None:
    from app.data.pack_v290_catalog_expansion import (
        EXTRA_NTI_NOTES_V290,
        build_extra_transversal_meta_v290,
    )

    TRANSVERSAL_META_BY_INN.update(build_extra_transversal_meta_v290(DrugTransversalMeta, DrugScheduleSpec))
    NARROW_THERAPEUTIC_INDEX_NOTES_ES.update(EXTRA_NTI_NOTES_V290)


def _apply_v2100_transversal_expansion() -> None:
    from app.data.pack_v2100_catalog_expansion import (
        EXTRA_NTI_NOTES_V2100,
        build_extra_transversal_meta_v2100,
    )

    TRANSVERSAL_META_BY_INN.update(build_extra_transversal_meta_v2100(DrugTransversalMeta, DrugScheduleSpec))
    NARROW_THERAPEUTIC_INDEX_NOTES_ES.update(EXTRA_NTI_NOTES_V2100)


def _apply_v2110_transversal_expansion() -> None:
    from app.data.pack_v2110_catalog_expansion import (
        EXTRA_NTI_NOTES_V2110,
        build_extra_transversal_meta_v2110,
    )

    TRANSVERSAL_META_BY_INN.update(build_extra_transversal_meta_v2110(DrugTransversalMeta, DrugScheduleSpec))
    NARROW_THERAPEUTIC_INDEX_NOTES_ES.update(EXTRA_NTI_NOTES_V2110)


def _apply_registered_waves_transversal() -> None:
    from app.data.wave_registry import apply_waves_to_transversal

    apply_waves_to_transversal(
        TRANSVERSAL_META_BY_INN, NARROW_THERAPEUTIC_INDEX_NOTES_ES, DrugTransversalMeta, DrugScheduleSpec
    )


_apply_v105_transversal_expansion()
_apply_v110_transversal_expansion()
_apply_v120_transversal_expansion()
_apply_v290_transversal_expansion()
_apply_v2100_transversal_expansion()
_apply_v2110_transversal_expansion()
_apply_registered_waves_transversal()

# v2.46.0 P0 transversal safety metadata parity (azelastine intranasal + pinaverium stay_upright_min=30)
TRANSVERSAL_META_BY_INN.setdefault(
    "azelastine",
    DrugTransversalMeta(
        patient_role_es="Spray nasal antihistamínico local para congestión y rinitis alérgica (sin efecto presor sobre la PA)",
        default_indications=("allergy_asthma",),
        discontinuation_class="symptom_driven_prn",
        discontinuation_note_es="Uso sintomático intranasal; puede producir sabor amargo leve o somnolencia aditiva con alcohol/sedantes.",
        expected_harmless_es=("Sabor amargo pasajero tras la pulverización (inclinar ligeramente la cabeza hacia delante al aplicar).",),
        schedule=DrugScheduleSpec(
            preferred_slot="with_breakfast",
            food_rule="either",
            do_not_crush=False,
            stay_upright_min=0,
            avoid_bedtime_diuresis=False,
            consistent_time_daily=False,
            separate_cations_h=0,
            swallowing_note_es="Uso intranasal: aplicar 1 pulverización por fosa nasal; evitar alcohol o conducción si produce somnolencia.",
        ),
    ),
)
if "pinaverium" in TRANSVERSAL_META_BY_INN:
    _pin = TRANSVERSAL_META_BY_INN["pinaverium"]
    TRANSVERSAL_META_BY_INN["pinaverium"] = DrugTransversalMeta(
        patient_role_es=_pin.patient_role_es,
        default_indications=_pin.default_indications,
        discontinuation_class=_pin.discontinuation_class,
        discontinuation_note_es=_pin.discontinuation_note_es,
        expected_harmless_es=_pin.expected_harmless_es,
        schedule=DrugScheduleSpec(
            preferred_slot=_pin.schedule.preferred_slot,
            food_rule="with_food_required",
            do_not_crush=True,
            stay_upright_min=30,
            avoid_bedtime_diuresis=False,
            consistent_time_daily=True,
            separate_cations_h=0,
            swallowing_note_es="Tragar entero en medio de la comida con un vaso lleno de agua y NO acostarse en 30 min (riesgo de úlcera esofágica).",
        ),
    )


def get_transversal_meta(inn_en: str, fallback_class_es: str = "Medicamento") -> DrugTransversalMeta:
    meta = TRANSVERSAL_META_BY_INN.get(inn_en.lower())
    if meta:
        return meta
    return DrugTransversalMeta(
        patient_role_es=fallback_class_es,
        default_indications=(),
        discontinuation_class="md_guided_pause_possible",
        discontinuation_note_es="No suspendas ni cambies la dosis sin consultarlo con tu médico o farmacéutico.",
    )
