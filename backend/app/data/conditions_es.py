"""Curated indications, observable symptoms, adherence barriers, timing constraints & emergency numbers (LATAM + Spain)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class IndicationSpec:
    code: str
    plain_es: str
    clinical_es: str
    implies_duration: str | None = None  # "short_course" | "chronic" | None


@dataclass(frozen=True)
class ObservedSymptomSpec:
    code: str
    label_es: str
    caregiver_cue_es: str
    default_urgency: str  # "urgent_er" | "call_clinic_48h" | "expected_home"
    linked_keywords: tuple[str, ...]
    linked_drugs_en: tuple[str, ...]


INDICATION_CATALOG: dict[str, IndicationSpec] = {
    "h_pylori": IndicationSpec("h_pylori", "Eliminar bacteria H. pylori del estómago", "Erradicación de H. pylori", "short_course"),
    "gerd_ulcer": IndicationSpec("gerd_ulcer", "Acidez, reflujo o gastritis/úlcera", "ERGE / Enfermedad ácido-péptica", "chronic"),
    "gastroprotection": IndicationSpec("gastroprotection", "Proteger el estómago por otros remedios", "Gastroprotección farmacológica", "chronic"),
    "infection_acute": IndicationSpec("infection_acute", "Tratar una infección bacteriana o por hongos", "Infección aguda", "short_course"),
    "dyslipidemia_cv": IndicationSpec("dyslipidemia_cv", "Bajar colesterol y proteger arterias/corazón", "Dislipidemia / Prevención CV", "chronic"),
    "antiplatelet_cv": IndicationSpec("antiplatelet_cv", "Prevenir coágulos en arterias o stent", "Antiagregación / Prevención CV", "chronic"),
    "anticoagulation": IndicationSpec("anticoagulation", "Mantener la sangre fluida (prevenir embolias/coágulos)", "Anticoagulación (FA / TEV / Válvula)", "chronic"),
    "hypertension_hf": IndicationSpec("hypertension_hf", "Controlar la presión arterial o cuidar el corazón", "Hipertensión arterial / IC", "chronic"),
    "arrhythmia": IndicationSpec("arrhythmia", "Controlar el ritmo o latidos del corazón", "Arritmia cardíaca", "chronic"),
    "depression_anxiety": IndicationSpec("depression_anxiety", "Ánimo, ansiedad o estrés prolongado", "Trastorno depresivo / ansiedad", "chronic"),
    "neuropathic_pain": IndicationSpec("neuropathic_pain", "Dolor nervioso, ciática, fibromialgia o migraña", "Dolor neuropático / profilaxis migraña", "chronic"),
    "sleep_anxiety": IndicationSpec("sleep_anxiety", "Dormir mejor o calmar crisis de ansiedad", "Insomnio / ansiedad", "chronic"),
    "psychosis_mood": IndicationSpec("psychosis_mood", "Estabilizar el ánimo o pensamientos", "Trastorno psicótico / bipolar", "chronic"),
    "epilepsy_neuralgia": IndicationSpec("epilepsy_neuralgia", "Prevenir convulsiones o dolor facial nervioso", "Epilepsia / neuralgia del trigémino", "chronic"),
    "pain_inflammation": IndicationSpec("pain_inflammation", "Aliviar dolor agudo, fiebre o inflamación", "Analgesia / Antiinflamatorio", "short_course"),
    "gout": IndicationSpec("gout", "Controlar ácido úrico o crisis de gota", "Gota / hiperuricemia", "chronic"),
    "diabetes": IndicationSpec("diabetes", "Controlar el azúcar (glucosa) en sangre", "Diabetes mellitus tipo 2", "chronic"),
    "hypothyroidism": IndicationSpec("hypothyroidism", "Reemplazar hormona de la tiroides", "Hipotiroidismo", "chronic"),
    "osteoporosis": IndicationSpec("osteoporosis", "Fortalecer los huesos (osteoporosis)", "Osteoporosis", "chronic"),
    "oncology_transplant": IndicationSpec("oncology_transplant", "Tratamiento oncológico, inmune o trasplante", "Oncología / Inmunosupresión", "chronic"),
    "nausea": IndicationSpec("nausea", "Aliviar náuseas o vómitos", "Antiemético", "short_course"),
    "mineral_supplement": IndicationSpec("mineral_supplement", "Suplemento de calcio, hierro o vitaminas", "Suplementación mineral / vitamínica", "chronic"),
    "prostate": IndicationSpec("prostate", "Mejorar el flujo urinario (próstata)", "Hiperplasia prostática benigna", "chronic"),
    "allergy_asthma": IndicationSpec("allergy_asthma", "Alergia, asma o respiración", "Alergia / Asma / EPOC", "chronic"),
    "contraception": IndicationSpec("contraception", "Anticoncepción o regulación hormonal", "Anticoncepción hormonal", "chronic"),
    "autoimmune_rheum": IndicationSpec("autoimmune_rheum", "Artritis, psoriasis o enfermedad autoinmune", "Reumatología / Autoinmune", "chronic"),
}

OBSERVED_SYMPTOM_CATALOG: list[ObservedSymptomSpec] = [
    ObservedSymptomSpec(
        code="muscle_pain",
        label_es="Dolor o debilidad muscular nueva (muslos, hombros, pantorrillas)",
        caregiver_cue_es="Le cuesta levantarse de la silla o refiere calambres/pesadez muscular bilateral nueva.",
        default_urgency="call_clinic_48h",
        linked_keywords=("muscular", "miopatía", "rabdomiólisis", "calambres", "cpk"),
        linked_drugs_en=("atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "colchicine", "clarithromycin"),
    ),
    ObservedSymptomSpec(
        code="dark_urine",
        label_es="Orina color té oscuro o bebida cola",
        caregiver_cue_es="Orina marrón oscura (no solo amarillo intenso), sobre todo si hay dolor muscular o piel amarilla.",
        default_urgency="urgent_er",
        linked_keywords=("orina oscura", "orina marrón", "rabdomiólisis", "ictericia", "hepática"),
        linked_drugs_en=("atorvastatin", "simvastatin", "rosuvastatin", "clarithromycin", "clavulanic acid", "rifampin"),
    ),
    ObservedSymptomSpec(
        code="bleeding_bruising",
        label_es="Moretones grandes sin golpe, sangrado de encías/nariz o heces negras pegajosas",
        caregiver_cue_es="Revisar si las heces son negras brillantes y muy fétidas (distinto a heces oscuras firmes por bismuto).",
        default_urgency="urgent_er",
        linked_keywords=("sangrado", "hemorragia", "heces negras", "moretones", "inr"),
        linked_drugs_en=("warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "clopidogrel", "aspirin", "ibuprofen", "naproxen", "diclofenac", "dexketoprofen", "meloxicam"),
    ),
    ObservedSymptomSpec(
        code="dizziness_falls",
        label_es="Mareo al levantarse, somnolencia fuerte o caídas",
        caregiver_cue_es="Tomar la presión arterial sentada y de pie si hay tensiómetro; vigilar riesgo de caída nocturna.",
        default_urgency="call_clinic_48h",
        linked_keywords=("mareo", "hipotensión", "caídas", "somnolencia", "sedación", "presión baja", "hipoglucemia"),
        linked_drugs_en=(
            "amlodipine", "clarithromycin", "diazepam", "clonazepam", "lorazepam", "alprazolam",
            "amitriptyline", "quetiapine", "risperidone", "tramadol", "codeine", "furosemide",
            "enalapril", "losartan", "metoprolol", "chlorpheniramine", "cyclobenzaprine",
            "glibenclamide", "gliclazide", "zolpidem", "zopiclone", "olanzapine", "pregabalin",
            "gabapentin", "tamsulosin", "doxazosin", "sildenafil", "tadalafil",
            "isosorbide mononitrate", "nitroglycerin",
        ),
    ),
    ObservedSymptomSpec(
        code="palpitations_syncope",
        label_es="Palpitaciones rápidas/irregulares, pulso muy lento o sensación de desmayo",
        caregiver_cue_es="Si hubo desmayo real o dolor de pecho, acudir a urgencias hoy mismo.",
        default_urgency="urgent_er",
        linked_keywords=("palpitaciones", "qt", "arritmia", "desmayo", "pulso lento", "bradicardia"),
        linked_drugs_en=("clarithromycin", "amiodarone", "escitalopram", "citalopram", "levofloxacin", "ciprofloxacin", "azithromycin", "ondansetron", "fluconazole", "voriconazole", "digoxin", "metoprolol", "quetiapine"),
    ),
    ObservedSymptomSpec(
        code="severe_diarrhea",
        label_es="Diarrea acuosa intensa o persistente (≥4 veces/día) con fiebre o dolor",
        caregiver_cue_es="Vigilar hidratación y consultar si empeora durante o semanas después del antibiótico.",
        default_urgency="call_clinic_48h",
        linked_keywords=("diarrea", "difficile", "colchicina", "dpyd"),
        linked_drugs_en=("clarithromycin", "amoxicillin", "clavulanic acid", "omeprazole", "esomeprazole", "colchicine", "capecitabine", "fluorouracil", "metformin"),
    ),
    ObservedSymptomSpec(
        code="rash_fever_throat",
        label_es="Sarpullido con fiebre, llagas en la boca o dolor de garganta súbito",
        caregiver_cue_es="Tomar foto del sarpullido y evaluar en urgencias hoy mismo (posible alergia grave o baja de defensas).",
        default_urgency="urgent_er",
        linked_keywords=("erupción", "sarpullido", "llagas", "fiebre", "garganta", "agranulocitosis", "stevens", "hla", "mielosupresión"),
        linked_drugs_en=("allopurinol", "carbamazepine", "phenytoin", "metamizole", "azathioprine", "mercaptopurine", "amoxicillin", "sulfamethoxazole", "capecitabine"),
    ),
    ObservedSymptomSpec(
        code="agitation_tremor",
        label_es="Agitación inusual, temblor, sudoración excesiva o confusión",
        caregiver_cue_es="Especialmente importante si toma antidepresivos + tramadol o múltiples sedantes.",
        default_urgency="urgent_er",
        linked_keywords=("serotonin", "agitación", "temblor", "sudoración", "confusión", "convuls"),
        linked_drugs_en=("tramadol", "fluoxetine", "paroxetine", "sertraline", "escitalopram", "venlafaxine", "amitriptyline", "bupropion", "levofloxacin"),
    ),
    ObservedSymptomSpec(
        code="poor_relief_or_stomach",
        label_es="El dolor/acidez no alivia o molestia estomacal marcada",
        caregiver_cue_es="Nunca aumentar la dosis por cuenta propia; anotar cuándo empezó para revisar con el médico.",
        default_urgency="call_clinic_48h",
        linked_keywords=("eficacia", "alivio", "dolor de estómago", "acidez", "gástric"),
        linked_drugs_en=("omeprazole", "esomeprazole", "lansoprazole", "tramadol", "codeine", "ibuprofen", "naproxen", "diclofenac", "ketoprofen", "aspirin", "prednisone"),
    ),
    ObservedSymptomSpec(
        code="poor_efficacy_general",
        label_es="Llevo días tomándolo y siento que aún no me hace efecto",
        caregiver_cue_es="Revisar primero el tiempo habitual de inicio (ej. antidepresivos 2–4 sem, levotiroxina 4–6 sem) y que no haya un bloqueo por otro remedio o alimento.",
        default_urgency="call_clinic_48h",
        linked_keywords=("eficacia", "activación", "absorción", "pérdida", "alivio"),
        linked_drugs_en=("sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine", "venlafaxine", "duloxetine", "levothyroxine", "omeprazole", "esomeprazole", "tramadol", "codeine", "clopidogrel", "alendronate"),
    ),
    ObservedSymptomSpec(
        code="metallic_or_dark_stool_bismuth",
        label_es="Sabor metálico en la boca o lengua/heces oscuras (sin mareo ni olor fétido)",
        caregiver_cue_es="Muy frecuente e inofensivo con claritromicina, metronidazol o bismuto (Pylera/Pepto-Bismol).",
        default_urgency="expected_home",
        linked_keywords=("sabor metálico", "oscurecimiento", "lengua", "bismuto"),
        linked_drugs_en=("clarithromycin", "metronidazole", "bismuth subcitrate", "bismuth subsalicylate"),
    ),
    ObservedSymptomSpec(
        code="gi_nausea_diarrhea",
        label_es="Náuseas, acidez o malestar digestivo al iniciar un tratamiento",
        caregiver_cue_es="Común al iniciar GLP-1 (Ozempic/Mounjaro), metformina, antidepresivos o antibióticos; si hay dolor abdominal intenso/vómitos repetidos, acudir a urgencias.",
        default_urgency="expected_home",
        linked_keywords=("náuseas", "digestivo", "vaciamiento", "pancreatitis", "estómago"),
        linked_drugs_en=("semaglutide", "tirzepatide", "liraglutide", "metformin", "sertraline", "duloxetine", "fluoxetine", "ferrous sulfate", "clarithromycin", "amoxicillin", "metronidazole"),
    ),
]

OBSERVED_SYMPTOM_BY_CODE: dict[str, ObservedSymptomSpec] = {
    s.code: s for s in OBSERVED_SYMPTOM_CATALOG
}

ADHERENCE_BARRIERS_ES: dict[str, str] = {
    "multiple_prescribers": "Recetas de varios especialistas distintos",
    "swallowing_difficulty": "Dificultad para tragar pastillas (a veces se trituran)",
    "forgets_doses": "Cuesta recordar horarios o tomas nocturnas",
    "caregiver_rotates": "Varias personas se turnan para dar los remedios",
    "irregular_meals": "Horarios de comida irregulares",
}


_RAW_INDICATION_TO_CANONICAL: dict[str, str] = {
    "hypertension": "hypertension_hf",
    "heart_failure": "hypertension_hf",
    "hipertensión arterial": "hypertension_hf",
    "hipertension arterial": "hypertension_hf",
    "insuficiencia cardíaca": "hypertension_hf",
    "insuficiencia cardiaca": "hypertension_hf",
    "post-infarto": "hypertension_hf",
    "renal_ckd": "hypertension_hf",
    "venous_insufficiency": "hypertension_hf",
    "infection": "infection_acute",
    "antibiotic": "infection_acute",
    "pain": "pain_inflammation",
    "pain_muscle": "pain_inflammation",
    "inflammation": "pain_inflammation",
    "allergy": "allergy_asthma",
    "asthma": "allergy_asthma",
    "asthma_copd": "allergy_asthma",
    "cough": "allergy_asthma",
    "insomnia": "sleep_anxiety",
    "anxiety": "sleep_anxiety",
    "depression": "depression_anxiety",
    "schizophrenia": "psychosis_mood",
    "psychosis": "psychosis_mood",
    "bipolar": "psychosis_mood",
    "parkinson": "psychosis_mood",
    "epilepsy": "epilepsy_neuralgia",
    "migraine": "neuropathic_pain",
    "migraine_prevent": "neuropathic_pain",
    "dyslipidemia": "dyslipidemia_cv",
    "arthritis": "autoimmune_rheum",
    "artritis reumatoide": "autoimmune_rheum",
    "artritis psoriásica": "autoimmune_rheum",
    "colitis ulcerosa": "autoimmune_rheum",
    "crohn": "autoimmune_rheum",
    "lupus": "autoimmune_rheum",
    "psoriasis": "autoimmune_rheum",
    "gerd": "gerd_ulcer",
    "gi_symptoms": "gerd_ulcer",
    "constipation": "gerd_ulcer",
    "ibs": "gerd_ulcer",
    "urology": "prostate",
    "hypokalemia": "mineral_supplement",
    "hormonal": "contraception",
}

_INN_CANONICAL_INDICATIONS_OVERRIDE: dict[str, tuple[str, ...]] = {
    "losartan": ("hypertension_hf",),
    "valsartan": ("hypertension_hf",),
    "telmisartan": ("hypertension_hf",),
    "irbesartan": ("hypertension_hf",),
    "candesartan": ("hypertension_hf",),
    "olmesartan": ("hypertension_hf",),
    "enalapril": ("hypertension_hf",),
    "lisinopril": ("hypertension_hf",),
    "ramipril": ("hypertension_hf",),
    "amlodipine": ("hypertension_hf",),
    "nifedipine": ("hypertension_hf",),
    "carvedilol": ("hypertension_hf", "arrhythmia"),
    "bisoprolol": ("hypertension_hf", "arrhythmia"),
    "metoprolol": ("hypertension_hf", "arrhythmia"),
    "nebivolol": ("hypertension_hf", "arrhythmia"),
    "atenolol": ("hypertension_hf", "arrhythmia"),
    "propranolol": ("hypertension_hf", "arrhythmia", "neuropathic_pain"),
    "diltiazem": ("hypertension_hf", "arrhythmia"),
    "verapamil": ("hypertension_hf", "arrhythmia"),
    "aspirin": ("antiplatelet_cv", "pain_inflammation"),
    "amitriptyline": ("neuropathic_pain", "depression_anxiety"),
    "duloxetine": ("depression_anxiety", "neuropathic_pain"),
    "venlafaxine": ("depression_anxiety", "neuropathic_pain"),
    "gabapentin": ("neuropathic_pain", "epilepsy_neuralgia"),
    "pregabalin": ("neuropathic_pain", "epilepsy_neuralgia"),
    "carbamazepine": ("epilepsy_neuralgia", "psychosis_mood"),
    "valproic acid": ("epilepsy_neuralgia", "psychosis_mood"),
    "lamotrigine": ("epilepsy_neuralgia", "psychosis_mood"),
    "topiramate": ("epilepsy_neuralgia", "neuropathic_pain"),
    "methotrexate": ("autoimmune_rheum", "oncology_transplant"),
    "azathioprine": ("autoimmune_rheum", "oncology_transplant"),
    "mycophenolate": ("oncology_transplant", "autoimmune_rheum"),
    "prednisone": ("autoimmune_rheum", "allergy_asthma", "pain_inflammation"),
    "methylprednisolone": ("autoimmune_rheum", "allergy_asthma", "pain_inflammation"),
    "dexamethasone": ("autoimmune_rheum", "pain_inflammation", "nausea"),
    "hydrocortisone": ("autoimmune_rheum", "allergy_asthma"),
    "sildenafil": ("prostate", "hypertension_hf"),
    "tadalafil": ("prostate", "hypertension_hf"),
    "doxazosin": ("hypertension_hf", "prostate"),
    "prazosin": ("hypertension_hf", "prostate"),
    "terazosin": ("hypertension_hf", "prostate"),
    "colchicine": ("gout", "pain_inflammation"),
}

_ATC_PREFIX_TO_INDICATIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("A02BC", ("gerd_ulcer", "gastroprotection", "h_pylori")),
    ("A02BA", ("gerd_ulcer", "gastroprotection")),
    ("A02B", ("gerd_ulcer", "gastroprotection")),
    ("A02A", ("gerd_ulcer", "gastroprotection")),
    ("A04A", ("nausea",)),
    ("A03FA", ("nausea",)),
    ("A10", ("diabetes",)),
    ("A11", ("mineral_supplement",)),
    ("A12", ("mineral_supplement",)),
    ("B01AA", ("anticoagulation",)),
    ("B01AB", ("anticoagulation",)),
    ("B01AE", ("anticoagulation",)),
    ("B01AF", ("anticoagulation",)),
    ("B01AX", ("anticoagulation",)),
    ("B01AC", ("antiplatelet_cv",)),
    ("B03A", ("mineral_supplement",)),
    ("B03B", ("mineral_supplement",)),
    ("C01B", ("arrhythmia",)),
    ("C01AA", ("arrhythmia", "hypertension_hf")),
    ("C01D", ("hypertension_hf",)),
    ("C02", ("hypertension_hf",)),
    ("C03", ("hypertension_hf",)),
    ("C07", ("hypertension_hf", "arrhythmia")),
    ("C08", ("hypertension_hf",)),
    ("C09", ("hypertension_hf",)),
    ("C10", ("dyslipidemia_cv",)),
    ("G03A", ("contraception",)),
    ("G04C", ("prostate",)),
    ("H02AB", ("autoimmune_rheum", "allergy_asthma", "pain_inflammation")),
    ("H03AA", ("hypothyroidism",)),
    ("J01", ("infection_acute",)),
    ("J02", ("infection_acute",)),
    ("J04", ("infection_acute",)),
    ("J05", ("infection_acute",)),
    ("L01", ("oncology_transplant",)),
    ("L02", ("oncology_transplant",)),
    ("L04", ("oncology_transplant", "autoimmune_rheum")),
    ("M01A", ("pain_inflammation",)),
    ("M03", ("pain_inflammation",)),
    ("M04", ("gout",)),
    ("M05B", ("osteoporosis",)),
    ("N02A", ("pain_inflammation",)),
    ("N02B", ("pain_inflammation",)),
    ("N02C", ("neuropathic_pain",)),
    ("N03", ("epilepsy_neuralgia",)),
    ("N05A", ("psychosis_mood",)),
    ("N05B", ("sleep_anxiety",)),
    ("N05C", ("sleep_anxiety",)),
    ("N06A", ("depression_anxiety",)),
    ("P01", ("infection_acute",)),
    ("P02", ("infection_acute",)),
    ("R03", ("allergy_asthma",)),
    ("R06", ("allergy_asthma",)),
)


def resolve_canonical_indications_for_drug(
    raw_indications: tuple[str, ...] | list[str] | None = None,
    *,
    atc_code: str | None = None,
    inn_en: str = "",
) -> list[str]:
    """Return strictly valid `INDICATION_CATALOG` codes tailored to a single drug (never all 26!)."""
    inn_low = (inn_en or "").strip().lower()
    out: list[str] = []

    def _add(code: str) -> None:
        if code in INDICATION_CATALOG and code not in out:
            out.append(code)

    if inn_low in _INN_CANONICAL_INDICATIONS_OVERRIDE:
        for c in _INN_CANONICAL_INDICATIONS_OVERRIDE[inn_low]:
            _add(c)
        return out

    for raw in raw_indications or ():
        key = (raw or "").strip()
        if not key:
            continue
        if key in INDICATION_CATALOG:
            _add(key)
        else:
            mapped = _RAW_INDICATION_TO_CANONICAL.get(key.lower())
            if mapped:
                _add(mapped)

    if not out and atc_code:
        atc_up = atc_code.strip().upper()
        for prefix, codes in _ATC_PREFIX_TO_INDICATIONS:
            if atc_up.startswith(prefix):
                for c in codes:
                    _add(c)
                break

    return out


EMERGENCY_NUMBERS_BY_COUNTRY: dict[str, str] = {
    "ES": "112 (Emergencias) / 061 (Urgencias sanitarias)",
    "CL": "131 (SAMU) / Salud Responde 600 360 7777",
    "MX": "911 (Emergencias)",
    "AR": "107 (SAME/Emergencias médicas) / 911",
    "CO": "123 (Emergencias)",
    "PE": "106 (SAMU) / 116",
    "UY": "911 / 105 (ASSE)",
    "BR": "192 (SAMU)",
    "EC": "911",
    "BO": "165 / 911",
    "PY": "141 (SEME) / 911",
    "VE": "911",
    "CR": "911",
    "PA": "911",
    "DO": "911",
    "GT": "122 / 123",
    "CU": "104 (Urgencias médicas)",
    "HN": "911",
    "SV": "132 / 911",
    "NI": "128",
    "PR": "911",
    "US": "911",
    "CA": "911",
    "GB": "999 / 111 (NHS)",
    "PT": "112 / SNS 24 (808 24 24 24)",
    "FR": "15 (SAMU) / 112",
    "DE": "112",
    "IT": "112 / 118",
    "AU": "000",
    "IN": "112 / 108",
    "PH": "911",
    "ZA": "10177 / 112",
    "JP": "119",
    "CN": "120",
}
