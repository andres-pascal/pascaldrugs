"""Kind, plain-language clinical guide engine (v0.7.0):
- Master severity alignment (zero mismatch with PriorityBanner / BeforeFirstDose)
- Hard anti-false-reassurance gate when unresolved_inputs is non-empty
- Accurate duration expectations (zero antibiotic copy leak onto NSAIDs/migraine/antihistamines/GLP-1/colchicine)
- Pregnancy & Pediatric (<18) context-aware lifestyle rules (zero alcohol/tobacco in pregnancy or children)
- Non-judgmental, evidence-based guidance with explicit 'keep chronic' vs 'pause non-Rx' separation & inline safer options.
"""

from __future__ import annotations

import re

from app.data.cyp_phenoconversion import PD_RISK_TAGS
from app.data.transversal_meta import get_transversal_meta
from app.schemas import (
    AllergyAlert,
    AnticholinergicBurdenSummary,
    BeforeFirstDoseSummary,
    CompanionMood,
    DailySchedulePlan,
    DuplicateIngredientAlert,
    DurationExpectationItem,
    ExposureAlert,
    InteractionFinding,
    LifestyleDrugNote,
    LifestyleGuidanceSummary,
    LifestyleRuleSummary,
    NonPrescriptionDrugAdvice,
    NonPrescriptionGuidance,
    NormalizedDrug,
    PatientFriendlyGuide,
    PatientProfileInput,
    PgxFinding,
    PhenoconversionEvent,
    RegimenCoherenceSummary,
)


_STAGE_LABELS_ES: dict[str, str] = {
    "to_start": "Por empezar / recién indicado",
    "starting_weeks": "Primeras semanas de uso",
    "chronic_months": "Uso continuo (meses o más)",
    "prn_otc": "Uso puntual / según molestia",
    "paused_md": "Pausado temporalmente por médico",
}

_SOURCE_LABELS_ES: dict[str, str] = {
    "prescribed_md": "Recetado por médico",
    "pharmacy_suggested": "Sugerido en farmacia sin receta médica",
    "self_or_other": "Recomendado por otra persona o por cuenta propia",
}

_ANTIBIOTIC_INNS = {
    "amoxicillin", "clavulanic acid", "clarithromycin", "azithromycin",
    "metronidazole", "tetracycline", "doxycycline", "ciprofloxacin",
    "levofloxacin", "trimethoprim", "sulfamethoxazole", "cefadroxil",
    "cephalexin", "cefuroxime", "erythromycin", "clindamycin", "fosfomycin",
    "nitrofurantoin", "gentamicin", "amikacin", "rifampin", "mupirocin",
}

_ANTIVIRAL_INNS = {"acyclovir", "valacyclovir", "nirmatrelvir/ritonavir"}

_SYSTEMIC_STEROID_INNS = {"prednisone", "prednisolone", "dexamethasone", "methylprednisolone", "deflazacort", "betamethasone"}

_ANTICOAG_ANTIPLATELET_INNS = {
    "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran",
    "edoxaban", "enoxaparin", "clopidogrel", "ticagrelor", "prasugrel",
}

_NSAID_INNS = {
    "ibuprofen", "naproxen", "diclofenac", "aceclofenac", "celecoxib", "meloxicam",
    "ketoprofen", "dexketoprofen", "ketorolac", "etoricoxib", "nimesulide",
    "lysine clonixinate", "indomethacin", "piroxicam",
}

_PPI_INNS = {"omeprazole", "esomeprazole", "lansoprazole", "pantoprazole", "rabeprazole"}

_BENZO_Z_INNS = {
    "clonazepam", "lorazepam", "alprazolam", "diazepam", "bromazepam",
    "lormetazepam", "clorazepate", "clotiazepam", "zolpidem", "zopiclone",
}

_OPIOID_INNS = {"tramadol", "codeine", "morphine", "oxycodone", "fentanyl", "tapentadol", "buprenorphine", "hydrocodone"}

_PSYCHOTROPIC_INNS = {
    "sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine", "fluvoxamine",
    "venlafaxine", "duloxetine", "desvenlafaxine", "amitriptyline", "clomipramine", "quetiapine", "risperidone",
    "haloperidol", "olanzapine", "clozapine", "aripiprazole", "brexpiprazole", "lurasidone", "cariprazine",
    "paliperidone", "levomepromazine", "chlorpromazine", "lithium", "carbamazepine", "oxcarbazepine",
    "valproic acid", "phenytoin", "clobazam", "pregabalin", "gabapentin", "topiramate",
}

_NARROW_TI_OR_HIGH_RISK_RX = {
    "lithium", "digoxin", "methotrexate", "azathioprine", "mercaptopurine",
    "carbamazepine", "oxcarbazepine", "phenytoin", "valproic acid", "amiodarone", "flecainide",
    "sotalol", "dronedarone", "propafenone", "ranolazine", "colchicine",
    "ergotamine", "sumatriptan", "rizatriptan", "metamizole", "allopurinol", "levothyroxine", "abacavir",
    "irinotecan", "efavirenz", "atazanavir", "primaquine", "dapsone", "clozapine",
    "tacrolimus", "cyclosporine", "sirolimus", "everolimus", "mycophenolate", "capecitabine", "isotretinoin",
    "methimazole", "teriparatide", "sacubitril/valsartan", "insulin", "glibenclamide", "gliclazide",
    "spironolactone", "finerenone", "furosemide", "torasemide", "isosorbide mononitrate",
    "nitroglycerin", "nicorandil", "doxazosin", "brivudine", "leflunomide", "teriflunomide",
    "fingolimod", "siponimod", "enzalutamide", "apalutamide", "abiraterone", "imatinib",
    "dasatinib", "ribociclib", "palbociclib", "ibrutinib", "venetoclax", "nilotinib", "osimertinib",
}

_GERIATRIC_BEERS_SEDATIVES = {
    "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "doxylamine", "hydroxyzine",
    "cyclobenzaprine", "pridinol", "thiocolchicoside", "pargeverine", "scopolamine butylbromide",
}

_MODERATE_NON_RX_INNS = {
    "cyclobenzaprine", "pridinol", "thiocolchicoside", "pargeverine", "scopolamine butylbromide",
    "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "doxylamine", "metoclopramide", "domperidone",
    "sildenafil", "tadalafil", "salbutamol", "montelukast", "phenylephrine", "pseudoephedrine",
    "dextromethorphan", "phenazopyridine", "fluconazole", "miconazole", "st johns wort", "cannabidiol",
    "ashwagandha", "caffeine",
}

_LOW_RISK_OTC_INNS = {
    "acetaminophen", "famotidine", "cetirizine", "loratadine", "bilastine",
    "fexofenadine", "desloratadine", "ebastine", "levocetirizine", "vitamin d", "vitamin b12",
    "folic acid", "calcium carbonate", "ferrous sulfate", "bismuth subsalicylate",
    "almagate", "ambroxol", "clotrimazole", "melatonin", "magnesium", "omega 3", "zinc",
    "simethicone", "macrogol",
}

_PREGNANCY_TERATOGEN_INNS = {
    "lisinopril", "enalapril", "ramipril", "perindopril",
    "losartan", "valsartan", "olmesartan", "candesartan", "telmisartan", "irbesartan",
    "sacubitril/valsartan", "isotretinoin", "methotrexate", "valproic acid",
    "warfarin", "acenocoumarol", "mycophenolate", "finasteride", "dutasteride",
    "ergotamine", "estradiol", "atorvastatin", "simvastatin", "rosuvastatin", "pravastatin",
    "thiocolchicoside", "leflunomide", "teriflunomide", "fingolimod", "siponimod",
    "denosumab", "piroxicam", "enzalutamide", "apalutamide", "abiraterone",
    "imatinib", "dasatinib", "ribociclib", "venetoclax",
    "apixaban", "rivaroxaban", "dabigatran", "edoxaban",
    "ciprofloxacin", "levofloxacin", "moxifloxacin", "doxycycline",
}

_LACTATION_CONTRA_INNS = {
    "thiocolchicoside", "leflunomide", "teriflunomide", "fingolimod", "denosumab",
    "hydrocodone", "codeine", "methotrexate", "isotretinoin", "amiodarone", "lithium",
    "apixaban", "rivaroxaban", "dabigatran", "edoxaban",
}

_PEDIATRIC_U6_CONTRA_INNS = {
    "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "phenylephrine", "pseudoephedrine",
    "dextromethorphan", "doxylamine", "codeine", "hydroxyzine",
}

_SEVERE_CKD_CONTRA_INNS = {
    "nitrofurantoin", "lercanidipine", "metformin", "nirmatrelvir/ritonavir",
    "spironolactone", "eplerenone", "ketorolac", "ibuprofen", "naproxen",
    "diclofenac", "aceclofenac", "dexketoprofen", "meloxicam", "celecoxib", "etoricoxib",
    "piroxicam", "sotalol", "ranolazine", "silodosin", "deferasirox",
}

_GRAPEFRUIT_INNS = {
    "simvastatin", "atorvastatin", "amlodipine", "lercanidipine", "nifedipine", "amiodarone",
    "carbamazepine", "ergotamine", "sildenafil", "tadalafil", "tacrolimus", "cyclosporine",
    "sirolimus", "everolimus", "clopidogrel", "colchicine", "fexofenadine",
    "lurasidone", "rupatadine", "finerenone", "ribociclib", "ibrutinib", "venetoclax", "nilotinib",
}

_VITAMIN_K_INNS = {"warfarin", "acenocoumarol"}

_POTASSIUM_SENSITIVE_INNS = {
    "spironolactone", "eplerenone", "finerenone", "enalapril", "ramipril", "lisinopril", "perindopril",
    "losartan", "valsartan", "olmesartan", "candesartan", "telmisartan", "irbesartan",
    "sacubitril/valsartan",
}

# Proactive Alcohol Rules
_ALCOHOL_DISULFIRAM = {"metronidazole"}
_ALCOHOL_CNS_DEPRESSANTS = (
    _BENZO_Z_INNS
    | _OPIOID_INNS
    | {"pregabalin", "gabapentin", "cyclobenzaprine", "pridinol", "methocarbamol", "thiocolchicoside",
       "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "doxylamine", "hydroxyzine",
       "amitriptyline", "clomipramine", "quetiapine", "haloperidol", "olanzapine", "clozapine",
       "risperidone", "aripiprazole", "brexpiprazole", "lurasidone", "cariprazine", "paliperidone",
       "levomepromazine", "chlorpromazine", "carbamazepine", "oxcarbazepine", "clobazam",
       "valerian", "cannabidiol"}
)
_ALCOHOL_HEPATO_AVOID = {"methotrexate", "azathioprine", "mercaptopurine", "rifampin", "isotretinoin", "leflunomide", "teriflunomide", "agomelatine"}
_ALCOHOL_BLEED_AVOID = {"warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin"}
_ALCOHOL_HYPOGLYCEMIA = {"glibenclamide", "gliclazide", "glimepiride", "repaglinide", "insulin", "metformin", "semaglutide", "tirzepatide", "liraglutide"}
_ALCOHOL_GI_IRRITANTS = _NSAID_INNS | _SYSTEMIC_STEROID_INNS | {"aspirin"}
_ALCOHOL_BP_ORTHOSTASIS = {
    "enalapril", "ramipril", "lisinopril", "perindopril", "losartan", "valsartan",
    "olmesartan", "candesartan", "telmisartan", "irbesartan", "amlodipine", "nifedipine",
    "lercanidipine", "methyldopa", "hydrochlorothiazide", "chlorthalidone", "indapamide",
    "furosemide", "torasemide", "carvedilol", "bisoprolol", "nebivolol", "atenolol",
    "propranolol", "sacubitril/valsartan", "sildenafil", "tadalafil", "tamsulosin",
    "doxazosin", "isosorbide mononitrate", "nitroglycerin",
}
_ALCOHOL_MOOD_CAUTION = {
    "sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine", "fluvoxamine",
    "venlafaxine", "duloxetine", "desvenlafaxine", "melatonin",
}
_ALCOHOL_GOUT_CAUTION = {"allopurinol", "colchicine", "febuxostat"}

# Proactive Smoking (Tobacco Smoke -> CYP1A2 induction + vascular/GI impact)
_SMOKING_CYP1A2_MAJOR = {
    "clozapine", "olanzapine", "haloperidol", "duloxetine", "amitriptyline",
    "fluvoxamine", "tizanidine", "propranolol",
}
_SMOKING_CYP1A2_MILD = {"melatonin", "naproxen", "caffeine"}
_SMOKING_VASCULAR_AVOID = {"ergotamine", "warfarin", "acenocoumarol", "oral contraceptive"}
_SMOKING_GI_HPYLORI = _PPI_INNS | _NSAID_INNS | _SYSTEMIC_STEROID_INNS | {"bismuth subcitrate", "bismuth subsalicylate"}
_SMOKING_CV_RESP_CAUTION = (
    _ALCOHOL_BP_ORTHOSTASIS
    | {"atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "clopidogrel",
       "ticagrelor", "prasugrel", "aspirin", "salbutamol", "salmeterol", "montelukast",
       "budesonide", "fluticasone", "beclometasone", "tiotropium"}
)

_PHOTOSENSITIVE_INNS = {
    "doxycycline", "tetracycline", "ciprofloxacin", "levofloxacin",
    "amiodarone", "hydrochlorothiazide", "naproxen", "ketoprofen", "st johns wort", "isotretinoin",
}

_CHRONIC_MAINTENANCE_INNS = (
    _ALCOHOL_BP_ORTHOSTASIS
    | _ANTICOAG_ANTIPLATELET_INNS
    | {"atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "ezetimibe", "levothyroxine",
       "methimazole", "metformin", "empagliflozin", "dapagliflozin", "sitagliptin", "linagliptin",
       "vildagliptin", "repaglinide", "glimepiride", "semaglutide", "tirzepatide", "liraglutide",
       "allopurinol", "febuxostat", "alendronate", "levodopa", "donepezil", "memantine",
       "oral contraceptive", "progestin only pill", "olanzapine", "clozapine", "quetiapine",
       "risperidone", "aripiprazole", "budesonide", "fluticasone", "salmeterol", "tiotropium",
       "beclometasone", "formoterol", "vilanterol", "timolol", "latanoprost", "dorzolamide",
       "flecainide", "amiodarone", "tacrolimus", "cyclosporine", "mycophenolate", "azathioprine",
       "methotrexate", "carbamazepine", "topiramate", "levetiracetam", "valproic acid", "lamotrigine"}
    | _ALCOHOL_MOOD_CAUTION
)


def _dedup(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        clean = item.strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            out.append(clean)
    return out


def _strip_parens(text: str) -> str:
    return re.sub(r"\s*\([^)]*\)", "", text).strip()


def _is_child_under_12(profile: PatientProfileInput) -> bool:
    return profile.age_band == "0-17" and profile.pediatric_sub_band != "12-17"


def _build_duration_assessments(drugs: list[NormalizedDrug], profile: PatientProfileInput) -> list[DurationExpectationItem]:
    items: list[DurationExpectationItem] = []
    active_inns = {d.inn_en for d in drugs if not d.is_paused_by_md}
    has_gastro_risk_partner = bool(active_inns & (_NSAID_INNS | _ANTICOAG_ANTIPLATELET_INNS | _SYSTEMIC_STEROID_INNS | {"aspirin"}))
    for drug in drugs:
        if drug.is_paused_by_md:
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=drug.inn_en,
                    current_stage_label_es=_STAGE_LABELS_ES["paused_md"],
                    expected_window_es="En pausa médica temporal",
                    status="clarify_duration",
                    friendly_note_es=(
                        "Anota la fecha exacta en que tu médico te indicó retomarlo para que no quede olvidado fuera del pastillero."
                    ),
                )
            )
            continue

        inn = drug.inn_en
        stage = drug.treatment_stage
        stage_lbl = _STAGE_LABELS_ES.get(stage, "En uso")

        # Pediatric Aspirin guard (NEVER label Aspirin as "antiagregante arterial crónico" in <18!)
        if inn == "aspirin" and profile.age_band == "0-17":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="CONTRAINDICADA en menores de 18 años con fiebre/cuadros virales",
                    status="review_duration",
                    friendly_note_es="Evitar Aspirina en niños y adolescentes por riesgo de síndrome de Reye (salvo indicación estricta de cardiología pediátrica como enfermedad de Kawasaki). Confirmar paracetamol por peso (mg/kg).",
                )
            )
            continue

        # 0. Antivirals (NEVER fall into antibiotic or prn_minimal!)
        if inn in _ANTIVIRAL_INNS:
            window = (
                "Ciclo cerrado: 5 días exactos (antiviral COVID-19)"
                if inn == "nirmatrelvir/ritonavir"
                else "Ciclo antiviral habitual: 5 a 10 días (herpes simple / zóster)"
            )
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es=window,
                    status="expected",
                    friendly_note_es=(
                        "Es un antiviral (no antibiótico): completar los días indicados junto con buena hidratación ayuda a controlar el virus y acelerar la recuperación."
                    ),
                )
            )
            continue

        # 0B. Specialized finite/sustained horizons (Methimazole, Teriparatide, Isotretinoin, Methotrexate, Capecitabine)
        if inn == "methimazole":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Tratamiento sostenido: habitualmente 12 a 18 meses con controles de TSH/T4L",
                    status="expected",
                    friendly_note_es="El control del hipertiroidismo requiere tratamiento continuo prolongado y controles hormonales periódicos; consulta HOY en urgencias solo si aparece fiebre o dolor de garganta (hemograma).",
                )
            )
            continue

        if inn == "teriparatide":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Ciclo osteoformador finito: MÁXIMO 24 meses acumulados en la vida",
                    status="expected",
                    friendly_note_es="Duración máxima estricta de 24 meses acumulados en la vida; al terminar debe planificarse terapia secuencial antiresortiva (p. ej. alendronato/denosumab) para mantener el hueso ganado.",
                )
            )
            continue

        if inn == "isotretinoin":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Curso dermatológico finito: habitualmente 16 a 24 semanas (dosis acumulada)",
                    status="expected",
                    friendly_note_es="Requiere seguimiento dermatológico periódico (GOT/GPT y lípidos) y Plan de Prevención de Embarazos estricto durante el curso y hasta 1 mes después.",
                )
            )
            continue

        if inn == "methotrexate":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Tratamiento SEMANAL continuo (SOLO 1 día a la semana + ácido fólico en días distintos)",
                    status="expected",
                    friendly_note_es="Se toma únicamente 1 día fijo por semana (nunca a diario), acompañado de ácido fólico en días distintos y controles periódicos de hemograma y hepatograma.",
                )
            )
            continue

        if inn == "capecitabine":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Ciclos oncológicos definidos (habitual 14 días de toma + 7 días de descanso)",
                    status="expected",
                    friendly_note_es="Sigue estrictamente el calendario de ciclos de tu equipo de oncología; pausa y consulta HOY ante diarrea intensa, fiebre o llagas bucales.",
                )
            )
            continue

        # 1. Antibiotics ONLY (never leak antibiotic text to NSAIDs, migraine, antihistamines or GLP-1!)
        if inn in _ANTIBIOTIC_INNS:
            if drug.purpose_code == "h_pylori":
                window = "Ciclo cerrado: 10 a 14 días"
            elif inn == "fosfomycin":
                window = "Dosis única habitual (1 sobre) o pauta muy breve"
            elif inn == "azithromycin":
                window = "Ciclo breve: 3 a 5 días"
            else:
                window = "Ciclo corto: habitualmente 5 a 14 días"

            if stage == "chronic_months":
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="review_duration",
                        friendly_note_es=(
                            f"{drug.inn_es} es un antibiótico que suele indicarse por pocos días. "
                            f"Si lo llevas tomando meses, confirma con tu médico si es profilaxis especial o si ya correspondía terminarlo."
                        ),
                    )
                )
            else:
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="expected",
                        friendly_note_es=(
                            "Tiempo esperado para este antibiótico. Si fue recetado por un médico, completar los días indicados ayuda a eliminar bien la infección y evitar recaídas."
                            if drug.prescription_source == "prescribed_md"
                            else "Los antibióticos solo deben usarse tras confirmación médica de infección bacteriana, nunca por cuenta propia."
                        ),
                    )
                )
            continue

        # 1B. Antifungals (Fluconazole / Clotrimazole)
        if inn == "fluconazole":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Candidiasis habitual: dosis única (150 mg) · Otros hongos: según receta",
                    status="review_duration" if stage == "chronic_months" else "expected",
                    friendly_note_es=(
                        "Para candidiasis vaginal común suele indicarse una sola cápsula de 150 mg; si los episodios se repiten o llevas semanas tomándolo, consulta con ginecología/medicina."
                    ),
                )
            )
            continue

        # 1C. Colchicine (Gout acute flare vs initiation prophylaxis)
        if inn == "colchicine":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Brote agudo: 1–3 días · Profilaxis al iniciar Alopurinol: 3–6 meses",
                    status="expected",
                    friendly_note_es=(
                        "Tiene margen estrecho: respeta estrictamente el tope diario recetado. Si aparece diarrea acuosa intensa o vómitos, detén dosis nuevas y consulta hoy."
                    ),
                )
            )
            continue

        # 1D. Phenazopyridine (max 2 days!)
        if inn == "phenazopyridine":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Uso muy breve: máximo 2 días junto al antibiótico",
                    status="review_duration" if stage in ("starting_weeks", "chronic_months") else "expected",
                    friendly_note_es="Solo calma el ardor al orinar (no cura la infección). No usar más de 2 días; la orina naranja intenso es normal e inofensiva.",
                )
            )
            continue

        # 1E. Ketorolac (max 5 days!)
        if inn == "ketorolac":
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Máximo 5 días continuos (antiinflamatorio potente)",
                    status="review_duration" if stage in ("starting_weeks", "chronic_months") else "expected",
                    friendly_note_es="Ketorolaco nunca debe superar los 5 días seguidos por riesgo elevado de úlcera gástrica y daño renal.",
                )
            )
            continue

        # 1F. Sildenafil / Tadalafil & Migraine acute rescue (Ergotamine / Sumatriptan)
        if inn in ("sildenafil", "tadalafil"):
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Uso puntual según necesidad (o tadalafilo 5 mg diario si recetado)",
                    status="clarify_duration" if drug.prescription_source != "prescribed_md" else "expected",
                    friendly_note_es="Nunca superar 1 dosis en 24 horas y jamás combinar con nitratos cardíacos (esperar ≥24 h en sildenafilo o ≥48 h en tadalafilo).",
                )
            )
            continue

        if inn in ("ergotamine", "sumatriptan"):
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Solo rescate puntual en crisis de migraña (evitar uso frecuente)",
                    status="review_duration" if stage == "chronic_months" else "expected",
                    friendly_note_es="Pensado solo para cortar crisis puntuales; usarlo más de 2 días por semana puede provocar cefalea de rebote o estrechamiento vascular.",
                )
            )
            continue

        # 2. Benzodiazepines / Z-drugs
        if inn in _BENZO_Z_INNS:
            window = "Idealmente breve: 2 a 4 semanas (revisión periódica si continúa)"
            if stage == "chronic_months":
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="review_duration",
                        friendly_note_es=(
                            f"Llevar meses con {drug.inn_es} es muy común, pero con el tiempo pierde eficacia y aumenta caídas o somnolencia. "
                            f"Nunca lo suspendas de golpe: pide a tu médico revisar si conviene un plan gradual."
                        ),
                    )
                )
            else:
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="expected",
                        friendly_note_es="Conviene acordar con tu médico desde el inicio hasta qué fecha se evaluará su continuidad.",
                    )
                )
            continue

        # 3. Systemic corticosteroids
        if inn in _SYSTEMIC_STEROID_INNS:
            window = "Idealmente ciclo corto (3–14 días) o pauta controlada con descenso"
            if stage == "chronic_months":
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="review_duration",
                        friendly_note_es=(
                            f"En uso prolongado de {drug.inn_es} conviene revisar con tu médico controles de presión, azúcar, huesos y si existe plan de descenso gradual (nunca cortar bruscamente)."
                        ),
                    )
                )
            else:
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="expected",
                        friendly_note_es="Sigue exactamente los días y el descenso indicados en tu receta.",
                    )
                )
            continue

        # 3B. Rescue bronchodilator (Salbutamol SABA — GINA guideline!)
        if inn == "salbutamol":
            is_overuse = stage == "chronic_months"
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Inhalador de rescate a demanda (idealmente <2 veces por semana)",
                    status="review_duration" if is_overuse else "expected",
                    friendly_note_es=(
                        "Necesitar salbutamol de rescate todos los días durante meses suele indicar que el asma o EPOC requiere ajustar el tratamiento preventivo (ej. corticoides inhalados); coméntalo en control."
                        if is_overuse
                        else "Es un inhalador de rescate para usar solo ante silbidos o falta de aire; si notas que lo usas más de 2 veces por semana, conviene revisar tu esquema de base."
                    ),
                )
            )
            continue

        # 4. NSAIDs & acute symptom relievers
        if inn == "doxylamine" and profile.pregnant:
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es="Durante el período de náuseas del embarazo (primera línea con piridoxina B6)",
                    status="expected",
                    friendly_note_es="En embarazo (ej. Cariban®: doxilamina + vitamina B6) es tratamiento aprobado y seguro de primera línea; mantener según indicación obstétrica y vigilar somnolencia.",
                )
            )
            continue

        if inn in _NSAID_INNS or inn in _GERIATRIC_BEERS_SEDATIVES or drug.horizon_class == "prn_minimal":
            is_older = profile.age_band in ("65-79", "80+")
            window = (
                "Evitar en mayores de 65 años (uso puntual solo si el médico lo confirma)"
                if (inn in _GERIATRIC_BEERS_SEDATIVES and is_older)
                else "Uso puntual: idealmente pocos días (3 a 7 días, menor dosis efectiva)"
            )
            if stage == "chronic_months" or (inn in _GERIATRIC_BEERS_SEDATIVES and is_older):
                if inn in _GERIATRIC_BEERS_SEDATIVES and is_older:
                    note_txt = f"En mayores de 65 años {drug.inn_es} eleva el riesgo de mareo, confusión y caídas; consulta alternativas más seguras."
                elif inn in _NSAID_INNS:
                    note_txt = f"Tomar {drug.inn_es} de forma continua durante meses supera el tiempo habitual y puede exigir demasiado al estómago, los riñones o la presión. Pregunta a tu médico por opciones más seguras."
                else:
                    note_txt = f"Usar {drug.inn_es} de forma continua durante meses supera el uso puntual habitual; conviene revisar con tu médico si sigue siendo necesario o si existe un tratamiento de base más adecuado."
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="review_duration",
                        friendly_note_es=note_txt,
                    )
                )
            else:
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="expected",
                        friendly_note_es="Pensado para alivio puntual y breve. Si el síntoma persiste más de 3–5 días, conviene evaluar la causa con un médico.",
                    )
                )
            continue

        # 5. PPIs
        if inn in _PPI_INNS:
            if drug.purpose_code == "h_pylori":
                window = "Durante el ciclo de H. pylori (10–14 días; a veces 4 sem totales)"
                status = "review_duration" if stage == "chronic_months" else "expected"
                note = (
                    "Para H. pylori suele usarse por semanas definidas; si sigues tomándolo meses después, pregunta a tu médico si aún lo necesitas."
                    if stage == "chronic_months"
                    else "Es esperado durante el esquema de erradicación: ayuda a que los antibióticos funcionen mejor."
                )
            elif drug.purpose_code == "gastroprotection" or has_gastro_risk_partner:
                window = "Mientras mantengas el tratamiento que requiere protección gástrica"
                status = "expected"
                note = "Tiene sentido mantenerlo mientras siga activo el antiinflamatorio, antiagregante, anticoagulante o corticoide que protege tu estómago (no suspender por cuenta propia mientras siga el riesgo gástrico)."
            else:
                window = "Reflujo/gastritis: habitualmente 4 a 8 semanas, luego reevaluar"
                status = "review_duration" if stage == "chronic_months" else "expected"
                note = (
                    "Si llevas más de 8 semanas con protector gástrico sin indicación crónica clara, pregunta a tu médico si conviene reducirlo gradualmente (sin cortar de golpe por rebote ácido)."
                    if stage == "chronic_months"
                    else "Duración esperada inicial; confirma en control si se suspende al completar 4–8 semanas."
                )
            items.append(
                DurationExpectationItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=inn,
                    current_stage_label_es=stage_lbl,
                    expected_window_es=window,
                    status=status,  # type: ignore[arg-type]
                    friendly_note_es=note,
                )
            )
            continue

        # 6. Chronic maintenance (CV, diabetes/GLP-1, thyroid, antidepressants, antipsychotics, ACO, etc.)
        if inn in _CHRONIC_MAINTENANCE_INNS or drug.horizon_class == "chronic_maintenance":
            window = (
                "Tratamiento semanal continuo (con titulación gradual)"
                if inn in ("semaglutide", "tirzepatide")
                else "Tratamiento continuo (meses o largo plazo con controles periódicos)"
            )
            if stage == "prn_otc":
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="clarify_duration",
                        friendly_note_es=(
                            f"{drug.inn_es} está pensado para tomarse de forma regular según pauta, no solo cuando sientes molestias. Confirma con tu médico."
                        ),
                    )
                )
            else:
                items.append(
                    DurationExpectationItem(
                        drug_inn_es=drug.inn_es,
                        drug_inn_en=inn,
                        current_stage_label_es=stage_lbl,
                        expected_window_es=window,
                        status="expected",
                        friendly_note_es=(
                            f"Es completamente esperado usarlo a mediano/largo plazo. {drug.onset_short_es}"
                            if drug.onset_short_es
                            else "Es esperado su uso continuo con seguimiento periódico."
                        ),
                    )
                )
            continue

        # Clean non-antibiotic fallback
        items.append(
            DurationExpectationItem(
                drug_inn_es=drug.inn_es,
                drug_inn_en=inn,
                current_stage_label_es=stage_lbl,
                expected_window_es="Según indicación y reevaluación en control",
                status="expected",
                friendly_note_es=drug.reassessment_note_es or "Confirma en tu próximo control o farmacia por cuánto tiempo conviene mantenerlo.",
            )
        )
    return items


def _build_lifestyle_guidance(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    daily_schedule: DailySchedulePlan | None,
    anticholinergic_burden: AnticholinergicBurdenSummary | None,
) -> LifestyleGuidanceSummary:
    active = [d for d in drugs if not d.is_paused_by_md]
    inns = {d.inn_en for d in active}
    is_child = _is_child_under_12(profile)
    is_pregnant = bool(profile.pregnant)

    # --- 1. FOOD ---
    food_items: list[LifestyleDrugNote] = []
    has_strict_food = False
    for d in active:
        meta = get_transversal_meta(d.inn_en, d.therapeutic_class_es)
        rule = meta.schedule.food_rule
        parts: list[str] = []
        lvl: str = "ok"
        if d.inn_en in ("semaglutide", "tirzepatide", "liraglutide"):
            parts.append("preferir porciones pequeñas y evitar comidas muy grasas o fritas las primeras semanas para disminuir náuseas y reflujo")
            lvl = "important"
            has_strict_food = True
        elif d.inn_en == "sucralfate":
            parts.append("tomar con el estómago vacío (1 h antes de comidas) para recubrir la mucosa gástrica")
            lvl = "important"
            has_strict_food = True
        elif d.inn_en == "repaglinide":
            parts.append("tomar 15 minutos antes de cada comida principal (si saltas una comida, omite esa dosis para evitar hipoglucemia)")
            lvl = "important"
            has_strict_food = True
        elif rule == "empty_stomach":
            parts.append("tomar en ayunas / estómago vacío solo con agua para que se absorba bien")
            lvl = "important"
            has_strict_food = True
        elif rule == "before_meal_30_60m":
            parts.append("tomar 30 a 60 minutos antes de comer")
            lvl = "important"
            has_strict_food = True
        elif rule == "with_food_required":
            parts.append("tomar obligatoriamente con comida para mejorar absorción y proteger el estómago")
            lvl = "important"
            has_strict_food = True
        elif rule == "with_food_preferred":
            parts.append("mejor junto a una comida para proteger el estómago")
            lvl = "caution"

        if meta.schedule.separate_cations_h:
            parts.append(
                f"separar al menos {meta.schedule.separate_cations_h} h de lácteos (leche/té con leche/yogur), calcio, hierro, magnesio, Ensure® y antiácidos"
            )
            lvl = "important"
            has_strict_food = True
        if d.inn_en in _GRAPEFRUIT_INNS:
            parts.append("evitar jugo de pomelo/toronja (puede alterar su metabolismo o absorción)")
            lvl = "important"
            has_strict_food = True
        if d.inn_en in _VITAMIN_K_INNS:
            parts.append("mantener estable el consumo semanal de verduras de hoja verde (vitamina K) sin cambios bruscos")
            lvl = "important"
            has_strict_food = True
        if d.inn_en in _POTASSIUM_SENSITIVE_INNS:
            parts.append("evitar sustitutos de sal ricos en potasio sin consultar")
            if lvl == "ok":
                lvl = "caution"

        if parts:
            food_items.append(
                LifestyleDrugNote(
                    drug_inn_es=d.inn_es,
                    drug_inn_en=d.inn_en,
                    level=lvl,  # type: ignore[arg-type]
                    advice_es="; ".join(parts).capitalize() + ".",
                )
            )

    if has_strict_food:
        food_status = "caution"
        food_headline = "Sí importa cómo los combinas con las comidas"
        food_tip = (
            "Algunos medicamentos de tu lista necesitan ayunas, ir con comida o separarse de lácteos/pomelo para hacer bien su efecto."
        )
    elif food_items:
        food_status = "caution"
        food_headline = "Conviene acompañar algunos con comida"
        food_tip = (
            "Darlos junto a las comidas o la toma habitual de leche/alimento según la edad ayuda a proteger el estómago (salvo las excepciones indicadas arriba)."
            if profile.age_band == "0-17"
            else "Tomarlos junto a las comidas mejora la tolerancia del estómago (y el té o café con leche no choca con esta lista salvo que se indique arriba)."
        )
    else:
        food_status = "flexible"
        food_headline = "Sin restricciones estrictas con alimentos ni lácteos"
        food_tip = (
            "Pueden administrarse con o sin alimento (con agua o la toma habitual según la edad), idealmente a la misma hora."
            if profile.age_band == "0-17"
            else "Puedes tomarlos con o sin comida (incluyendo té con leche o desayuno habitual), idealmente con agua y a la misma hora."
        )

    food_summary = LifestyleRuleSummary(
        status=food_status,  # type: ignore[arg-type]
        headline_es=food_headline,
        general_tip_es=food_tip,
        user_reported_exposure=("grapefruit" in profile.exposures or "dairy_supplements" in profile.exposures),
        items=food_items[:8],
    )

    # --- 2. ALCOHOL (Pregnancy = ZERO alcohol; Child <12 = Pediatric hydration instead!) ---
    alc_items: list[LifestyleDrugNote] = []
    alc_level = "flexible"
    if is_child:
        alcohol_summary = LifestyleRuleSummary(
            status="flexible",
            headline_es="Hidratación y medición segura (uso pediátrico)",
            general_tip_es="En niños, usa siempre jeringa dosificadora en mL (nunca cucharas de cocina) y ofrece líquidos frecuentes si hay fiebre o malestar.",
            user_reported_exposure=False,
            items=[],
        )
    elif is_pregnant:
        alcohol_summary = LifestyleRuleSummary(
            status="avoid",
            headline_es="Embarazo: cero alcohol (ninguna cantidad es segura para el bebé)",
            general_tip_es="Durante todo el embarazo se recomienda evitar por completo cualquier bebida alcohólica, independientemente de los medicamentos.",
            user_reported_exposure=("alcohol" in profile.exposures),
            items=[],
        )
    else:
        for d in active:
            inn = d.inn_en
            if inn in _ALCOHOL_DISULFIRAM:
                alc_level = "avoid"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="avoid",
                        advice_es="Evitar completamente el alcohol durante todo el tratamiento y hasta 72 horas después de la última dosis (efecto disulfiram: náuseas intensas, bochornos y palpitaciones).",
                    )
                )
            elif inn in _ALCOHOL_CNS_DEPRESSANTS:
                alc_level = "avoid"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="avoid",
                        advice_es="Evitar alcohol: potencia la sedación, reduce reflejos y aumenta el riesgo de caídas o depresión respiratoria.",
                    )
                )
            elif inn in _ALCOHOL_HEPATO_AVOID:
                alc_level = "avoid"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="avoid",
                        advice_es="Evitar alcohol por riesgo aumentado de toxicidad hepática acumulada.",
                    )
                )
            elif inn in _ALCOHOL_BLEED_AVOID:
                alc_level = "avoid"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="avoid",
                        advice_es="Evitar o consultar estrictamente con tu médico: el alcohol desestabiliza la coagulación y eleva el riesgo de sangrado.",
                    )
                )
            elif inn in ("lithium", "ergotamine"):
                alc_level = "avoid"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="avoid",
                        advice_es="Evitar alcohol: puede deshidratar, empeorar toxicidad o desencadenar crisis vasculares.",
                    )
                )
            elif inn in _ALCOHOL_GOUT_CAUTION:
                if alc_level == "flexible":
                    alc_level = "caution"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="caution",
                        advice_es=(
                            "Evitar cerveza y destilados: el alcohol eleva el ácido úrico y dispara brotes de gota, contrarrestando el tratamiento."
                            if inn == "allopurinol"
                            else "Evitar alcohol durante brotes: irrita el estómago/intestino junto a colchicina y eleva el ácido úrico."
                        ),
                    )
                )
            elif inn == "acetaminophen":
                if alc_level == "flexible":
                    alc_level = "caution"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="caution",
                        advice_es="Evitar consumo frecuente o alto de alcohol junto a paracetamol para proteger el hígado (y nunca superar la dosis máxima diaria).",
                    )
                )
            elif inn in _ALCOHOL_GI_IRRITANTS:
                if alc_level == "flexible":
                    alc_level = "caution"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="caution",
                        advice_es="Evitar o limitar al máximo el alcohol: sumado a este medicamento irrita el estómago y eleva el riesgo de sangrado digestivo.",
                    )
                )
            elif inn in _ALCOHOL_HYPOGLYCEMIA:
                if alc_level == "flexible":
                    alc_level = "caution"
                note = (
                    "Evitar excesos de alcohol (sobre todo en ayunas): aumenta el riesgo de acidosis láctica y bajadas de azúcar."
                    if inn == "metformin"
                    else (
                        "El alcohol en ayunas puede empeorar náuseas, reflujo o bajadas de azúcar al iniciar tratamientos GLP-1."
                        if inn in ("semaglutide", "tirzepatide", "liraglutide")
                        else "El alcohol (especialmente sin comer) puede provocar bajadas bruscas de azúcar (hipoglucemia) horas después."
                    )
                )
                alc_items.append(
                    LifestyleDrugNote(drug_inn_es=d.inn_es, drug_inn_en=inn, level="caution", advice_es=note)
                )
            elif inn in _ALCOHOL_BP_ORTHOSTASIS:
                if alc_level == "flexible":
                    alc_level = "caution"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="caution",
                        advice_es="Precaución: el alcohol puede bajar de más la presión arterial y causar mareo al ponerte de pie.",
                    )
                )
            elif inn in _ALCOHOL_MOOD_CAUTION:
                if alc_level == "flexible":
                    alc_level = "caution"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="caution",
                        advice_es="Mejor evitar o limitar mucho: el alcohol puede potenciar somnolencia e interferir con la mejoría del ánimo o el descanso.",
                    )
                )
            elif inn in _ANTIBIOTIC_INNS:
                if alc_level == "flexible":
                    alc_level = "caution"
                alc_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="caution",
                        advice_es="Es preferible evitar alcohol mientras dure la infección para mejorar la tolerancia digestiva y la hidratación.",
                    )
                )

        # Sort alcohol items so 'avoid' ALWAYS appears first!
        alc_items.sort(key=lambda x: 0 if x.level == "avoid" else 1)

        if alc_level == "avoid":
            alc_headline = "Recomendación clara: evitar alcohol con este esquema"
            alc_tip = "Al menos uno de tus medicamentos tiene un riesgo importante si se mezcla con bebidas alcohólicas."
        elif alc_level == "caution":
            alc_headline = "Conviene evitar o moderar mucho el alcohol"
            alc_tip = "Aunque no haya una prohibición absoluta para todos, el alcohol puede potenciar mareos, malestar gástrico, brotes de gota o sobrecarga hepática."
        else:
            alc_headline = "Sin choque farmacológico mayor directo con alcohol"
            alc_tip = "No se detecta una interacción grave directa con alcohol en estos medicamentos; aun así, la moderación cuida tu hígado y tu descanso."

        alcohol_summary = LifestyleRuleSummary(
            status=alc_level,  # type: ignore[arg-type]
            headline_es=alc_headline,
            general_tip_es=alc_tip,
            user_reported_exposure=("alcohol" in profile.exposures),
            items=alc_items[:8],
        )

    # --- 3. SMOKING / TOBACCO (Pregnancy = ZERO tobacco; Child <12 = Pediatric fever/dosing note!) ---
    smoke_items: list[LifestyleDrugNote] = []
    smoke_level = "flexible"
    has_cyp1a2_smoke = False
    if is_child:
        smoking_summary = LifestyleRuleSummary(
            status="flexible",
            headline_es="Seguridad infantil en casa (dosis por peso)",
            general_tip_es="Verifica siempre la dosis en mg/kg según el peso actual del niño y mantén los medicamentos fuera de su alcance.",
            user_reported_exposure=False,
            items=[],
        )
    elif is_pregnant:
        smoking_summary = LifestyleRuleSummary(
            status="avoid",
            headline_es="Embarazo: evitar por completo el tabaco y el humo ambiental",
            general_tip_es="Fumar o exponerse al humo reduce el oxígeno que llega a la placenta y afecta el crecimiento fetal; consulta programas de apoyo gratuitos si necesitas ayuda para dejarlo.",
            user_reported_exposure=("smoking" in profile.exposures),
            items=[],
        )
    else:
        for d in active:
            inn = d.inn_en
            if inn in _SMOKING_CYP1A2_MAJOR:
                smoke_level = "avoid"
                has_cyp1a2_smoke = True
                smoke_items.append(
                    LifestyleDrugNote(
                        drug_inn_es=d.inn_es,
                        drug_inn_en=inn,
                        level="avoid",
                        advice_es=(
                            f"Interacción metabólica directa (enzima CYP1A2): el humo del tabaco acelera la eliminación de {d.inn_es} "
                            f"y puede reducir su efecto. MUY IMPORTANTE: si fumas y decides dejar de fumar o bajar de golpe, avisa a tu médico "
                            f"porque los niveles de {d.inn_es} pueden subir y requerir ajuste de dosis."
                        ),
                    )
                )
            elif inn in _SMOKING_CYP1A2_MILD:
                if smoke_level == "flexible":
                    smoke_level = "caution"
                note = (
                    f"El humo de tabaco acelera parcialmente el metabolismo de {d.inn_es} (vía CYP1A2) y puede restarle eficacia."
                    if inn == "melatonin"
                    else f"El tabaco irrita el estómago y puede acelerar ligeramente la eliminación de {d.inn_es}."
                )
                smoke_items.append(
                    LifestyleDrugNote(drug_inn_es=d.inn_es, drug_inn_en=inn, level="caution", advice_es=note)
                )
            elif inn in _SMOKING_VASCULAR_AVOID:
                smoke_level = "avoid"
                if inn == "ergotamine":
                    note = "Evitar fumar: sumado a ergotamina eleva el riesgo de estrechamiento peligroso de vasos sanguíneos (vasoespasmo)."
                elif inn == "oral contraceptive":
                    note = "Riesgo trombótico: fumar mientras tomas anticonceptivos con estrógenos multiplica el riesgo de coágulos en piernas, pulmón o arterias (especialmente a partir de los 35 años)."
                else:
                    note = f"El tabaco puede alterar cómo se metaboliza {d.inn_es} y desestabilizar el INR; avisa a tu médico si cambias cuánto fumas."
                smoke_items.append(
                    LifestyleDrugNote(drug_inn_es=d.inn_es, drug_inn_en=inn, level="avoid", advice_es=note)
                )
            elif inn in _SMOKING_GI_HPYLORI:
                if smoke_level == "flexible":
                    smoke_level = "caution"
                note = (
                    "Fumar irrita el estómago y está demostrado que reduce la probabilidad de erradicar H. pylori; evitar el tabaco durante el ciclo mejora el éxito."
                    if d.purpose_code == "h_pylori"
                    else f"El tabaco irrita la mucosa gástrica y puede contrarrestar el cuidado del estómago mientras usas {d.inn_es}."
                )
                smoke_items.append(
                    LifestyleDrugNote(drug_inn_es=d.inn_es, drug_inn_en=inn, level="caution", advice_es=note)
                )
            elif inn in _SMOKING_CV_RESP_CAUTION:
                if smoke_level == "flexible":
                    smoke_level = "caution"
                note = (
                    "El humo del tabaco inflama las vías respiratorias y reduce la respuesta al tratamiento bronquial."
                    if inn in ("salbutamol", "montelukast", "budesonide")
                    else f"Aunque no bloquea químicamente a {d.inn_es}, fumar contrarresta directamente la protección arterial y cardíaca que buscas con este tratamiento."
                )
                smoke_items.append(
                    LifestyleDrugNote(drug_inn_es=d.inn_es, drug_inn_en=inn, level="caution", advice_es=note)
                )

        smoke_items.sort(key=lambda x: 0 if x.level == "avoid" else 1)

        if smoke_level == "avoid":
            smoke_headline = "El tabaco sí interfiere directamente con estos medicamentos"
            smoke_tip = (
                "El humo de cigarrillo (no el parche de nicotina) activa la enzima hepática CYP1A2 o suma riesgo vascular/trombótico. "
                "Si fumas —o si planeas dejar de fumar pronto— cuéntaselo a tu médico para ajustar con seguridad."
                if has_cyp1a2_smoke
                else "Fumar aumenta riesgos vasculares/trombóticos o desestabiliza el control de tu tratamiento."
            )
        elif smoke_level == "caution":
            smoke_headline = "Fumar puede restar eficacia o irritar más tu tratamiento"
            smoke_tip = "Especialmente en tratamientos del estómago (como H. pylori), corazón o pulmones, reducir o pausar el tabaco mejora notablemente el resultado."
        else:
            smoke_headline = "Sin interacción metabólica directa conocida con el humo de tabaco"
            smoke_tip = "No se identifica un choque enzimático directo con CYP1A2 en esta lista; igualmente, si fumas y decides dejarlo, mencionarlo en control siempre ayuda."

        smoking_summary = LifestyleRuleSummary(
            status=smoke_level,  # type: ignore[arg-type]
            headline_es=smoke_headline,
            general_tip_es=smoke_tip,
            user_reported_exposure=("smoking" in profile.exposures),
            items=smoke_items[:6],
        )

    # --- 4. OTHER DAILY PRACTICAL NOTES ---
    other_notes: list[str] = []
    photo_drugs = [d.inn_es for d in active if d.inn_en in _PHOTOSENSITIVE_INNS]
    if photo_drugs:
        other_notes.append(
            f"Sol y piel ({', '.join(photo_drugs[:3])}): pueden aumentar la sensibilidad al sol; usa protector solar y evita exposición intensa."
        )
    if not is_child and (
        (anticholinergic_burden and anticholinergic_burden.total_acb_score >= 3)
        or bool(inns & _ALCOHOL_CNS_DEPRESSANTS)
    ):
        is_frail_or_80 = profile.age_band == "80+" or profile.is_frail_older_adult
        has_long_bzd = bool(inns & {"diazepam", "clonazepam", "bromazepam", "clorazepate"})
        if is_frail_or_80:
            other_notes.append(
                "Prevención de caídas en casa: hay medicamentos sedantes o anticolinérgicos que pueden causar somnolencia o mareo al levantarse; acompañar al incorporarse y revisar si sobran productos sedantes."
            )
        else:
            extra_drive = (
                " Ojo especial al día siguiente: diazepam/clonazepam permanecen muchas horas en el cuerpo (aún más si tomas omeprazol) y reducen reflejos al volante."
                if has_long_bzd
                else ""
            )
            other_notes.append(
                f"Conducción y reflejos: hay medicamentos sedantes que pueden disminuir tus reflejos; evita conducir o manejar maquinaria si notas somnolencia.{extra_drive}"
            )
    if "oral contraceptive" in inns and bool(inns & _ANTIBIOTIC_INNS) and "rifampin" not in inns:
        other_notes.append(
            "Anticonceptivo oral + antibióticos comunes: la mayoría de antibióticos habituales (amoxicilina, fosfomicina, azitromicina, claritromicina) NO cortan la píldora por sí solos; solo requiere método de respaldo si hay vómitos en las 3–4 h tras tomarla o diarrea acuosa intensa >24–48 h."
        )
    if is_child and {"acetaminophen", "ibuprofen"}.issubset(inns):
        other_notes.append(
            "Fiebre infantil (Paracetamol + Ibuprofeno): no los mezcles a la misma hora sin pauta pediátrica; anota la hora y dosis en mL en un papel para evitar errores si el pediatra indicó alternarlos cada 4–6 horas."
        )
    if daily_schedule and daily_schedule.cannot_fix_by_spacing_es:
        other_notes.append(
            "Horarios: separar las tomas por 2 horas ayuda con la absorción de minerales/lácteos, pero NO elimina interacciones hepáticas ni efectos sumados."
        )

    return LifestyleGuidanceSummary(
        food=food_summary,
        alcohol=alcohol_summary,
        smoking=smoking_summary,
        other_daily_notes_es=other_notes,
    )


def _build_non_prescription_guidance(
    drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    pgx_findings: list[PgxFinding],
    duplicate_alerts: list[DuplicateIngredientAlert],
    allergy_alerts: list[AllergyAlert],
    anticholinergic_burden: AnticholinergicBurdenSummary | None,
    profile: PatientProfileInput,
    unresolved_inputs: list[str],
    adr_suspend_inns: set[str] | None = None,
) -> NonPrescriptionGuidance | None:
    non_rx_drugs = [
        d for d in drugs
        if d.prescription_source in ("pharmacy_suggested", "self_or_other") and not d.is_paused_by_md
    ]
    if not non_rx_drugs:
        return None

    active_all = [d for d in drugs if not d.is_paused_by_md]
    inns = {d.inn_en for d in active_all}
    is_older = profile.age_band in ("65-79", "80+")
    is_pediatric = profile.age_band == "0-17"
    is_preg_or_lact = profile.pregnant or profile.lactating or profile.pregnant_or_lactating
    has_renal_or_hep = profile.has_known_ckd or profile.has_known_hepatic_impairment
    high_acb = bool(anticholinergic_burden and anticholinergic_burden.total_acb_score >= 3)
    has_cv_meds = bool(inns & (_ALCOHOL_BP_ORTHOSTASIS | _ANTICOAG_ANTIPLATELET_INNS | {"isosorbide mononitrate", "nitroglycerin", "nicorandil", "aspirin"}))

    major_ddi_inns = {
        inn
        for inter in interactions
        if inter.severity == "major"
        for inn in (inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
    }
    mod_ddi_inns = {
        inn
        for inter in interactions
        if inter.severity == "moderate"
        for inn in (inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
    }
    dup_inns = {dup.inn_en for dup in duplicate_alerts}
    allergy_inns = {al.drug_inn_en for al in allergy_alerts}
    pgx_by_inn: dict[str, list[PgxFinding]] = {}
    for p in pgx_findings:
        pgx_by_inn.setdefault(p.drug_inn_en, []).append(p)

    advice_items: list[NonPrescriptionDrugAdvice] = []
    pause_non_rx_names: list[str] = []
    highest_rank = 2  # 0=high_risk_needs_md, 1=moderate_caution, 2=otc_verify_safe

    for d in non_rx_drugs:
        inn = d.inn_en
        src = d.prescription_source
        src_lbl = _SOURCE_LABELS_ES.get(src, "Sin receta médica")
        reasons: list[str] = []
        steps: list[str] = []
        safer_opts: list[str] = []

        is_nsaid_high_risk = inn in _NSAID_INNS and (
            is_older
            or is_preg_or_lact
            or has_renal_or_hep
            or bool(inns & (_ANTICOAG_ANTIPLATELET_INNS | {"aspirin", "lithium", "methotrexate"}))
            or bool(inns & _POTASSIUM_SENSITIVE_INNS)
        )
        is_sedative_geriatric_high = inn in _GERIATRIC_BEERS_SEDATIVES and (
            is_older or profile.is_frail_older_adult
        )
        is_sedative_non_rx_high_acb = inn in _GERIATRIC_BEERS_SEDATIVES and high_acb and not is_sedative_geriatric_high
        is_pde5_high_risk = inn in ("sildenafil", "tadalafil") and (
            has_cv_meds or bool(unresolved_inputs) or is_older
        )
        is_decong_hta_high = inn in ("phenylephrine", "pseudoephedrine") and (
            has_cv_meds or is_older or is_preg_or_lact
        )
        is_pediatric_reye_high = inn in ("aspirin", "bismuth subsalicylate") and is_pediatric

        if (
            inn in _ANTIBIOTIC_INNS
            or inn in _SYSTEMIC_STEROID_INNS
            or inn in _ANTICOAG_ANTIPLATELET_INNS
            or inn in _BENZO_Z_INNS
            or inn in _OPIOID_INNS
            or inn in _PSYCHOTROPIC_INNS
            or inn in _NARROW_TI_OR_HIGH_RISK_RX
            or is_nsaid_high_risk
            or is_sedative_geriatric_high
            or is_sedative_non_rx_high_acb
            or is_pde5_high_risk
            or is_decong_hta_high
            or is_pediatric_reye_high
            or inn in major_ddi_inns
            or inn in dup_inns
            or inn in allergy_inns
            or is_pediatric
            or is_preg_or_lact
        ):
            risk_tier = "high_risk_needs_md"
            highest_rank = min(highest_rank, 0)
            pause_non_rx_names.append(d.inn_es)
        elif inn in _NSAID_INNS or inn in _PPI_INNS or inn in _MODERATE_NON_RX_INNS or inn in mod_ddi_inns:
            risk_tier = "moderate_caution"
            highest_rank = min(highest_rank, 1)
        else:
            risk_tier = "otc_verify_safe"

        # Specific clinical rationale (ZERO mention of 'embarazo' when male or older, ZERO Beers geriatric text in <65!)
        if is_pediatric_reye_high:
            reasons.append(
                f"ALERTA PEDIÁTRICA: evitar {d.inn_es} en menores de 18 años con fiebre o infecciones virales por riesgo de síndrome de Reye."
            )
            safer_opts.append("Paracetamol o Ibuprofeno (si >6 meses), siempre calculados en mg/kg según peso con tu pediatra")
            steps.append(f"No dar {d.inn_es} al menor; confirmar antipirético y dosis exacta en mL con pediatría.")
        elif inn in _ANTIBIOTIC_INNS:
            reasons.append(
                f"{d.inn_es} es un antibiótico que requiere diagnóstico médico: no sirve para infecciones virales (como resfríos), "
                f"puede ocultar una infección que necesita otro enfoque, alterar tu flora intestinal y generar bacterias resistentes."
            )
            steps.append(f"Consulta a un médico antes de iniciar o continuar {d.inn_es} para confirmar si realmente hay infección bacteriana y cuál es la dosis/días exactos.")
        elif inn in _SYSTEMIC_STEROID_INNS:
            reasons.append(
                f"{d.inn_es} es un corticoide potente: aliviar rápido una molestia sin diagnóstico puede enmascarar infecciones, subir el azúcar o la presión arterial y requerir un descenso controlado."
            )
            steps.append("Pide valoración médica antes de usarlo o para definir cómo retirarlo con seguridad si ya lo empezaste.")
        elif inn in ("sildenafil", "tadalafil"):
            reasons.append(
                f"{d.inn_es} puede causar bajadas peligrosas de presión —y es potencialmente MORTAL si tomas nitratos para el corazón (isosorbida/nitroglicerina) o alfabloqueantes de próstata (tamsulosina/doxazosina)."
            )
            steps.append("Antes de tomarlo, confirma con un médico que ninguno de tus medicamentos del corazón o próstata es nitrato ni choca con tu presión.")
        elif is_decong_hta_high:
            reasons.append(
                f"{d.inn_es} (presente en antigripales compuestos) estrecha los vasos sanguíneos y puede subir tu presión arterial o acelerar el pulso."
            )
            safer_opts.append("Paracetamol solo (sin descongestionante) + lavado nasal con suero fisiológico")
            steps.append("Pide en la farmacia una opción apta para hipertensión (sin fenilefrina ni pseudoefedrina).")
        elif is_sedative_geriatric_high:
            reasons.append(
                f"En personas mayores o frágiles, {d.inn_es} suma carga sedante y anticolinérgica (seguridad geriátrica AEMPS/FDA), elevando mucho el riesgo de mareo, confusión y caídas."
            )
            if inn in ("chlorpheniramine", "dexchlorpheniramine"):
                safer_opts.append("Para alergia sin sueño: cetirizina, loratadina o bilastina (consultar con médico o farmacéutico)")
            elif inn == "doxylamine":
                safer_opts.append("Para sueño en mayores: medidas de higiene del sueño o valorar melatonina con tu médico (evitar antihistamínicos sedantes)")
            elif inn in ("scopolamine butylbromide", "pargeverine"):
                safer_opts.append("Para dolor o espasmo abdominal: consultar la causa con médico antes de usar antiespasmódicos anticolinérgicos")
            else:
                safer_opts.append("Para dolor muscular/espalda en mayores: medidas físicas locales o consultar analgésico sin sedación")
            steps.append(f"Evitar dar {d.inn_es} hoy sin evaluación médica; llevar todas las cajas a control para simplificar el esquema.")
        elif is_sedative_non_rx_high_acb:
            reasons.append(
                f"{d.inn_es} suma carga anticolinérgica y sedación junto a los otros productos de tu lista (somnolencia diurna, boca seca, visión borrosa o estreñimiento, potenciados por alcohol)."
            )
            if inn in ("chlorpheniramine", "dexchlorpheniramine"):
                safer_opts.append("Para alergia o resfrío sin somnolencia: loratadina, cetirizina o bilastina")
            elif inn == "doxylamine":
                safer_opts.append("Para dificultad puntual para dormir: higiene del sueño o valorar melatonina sin mezclar con alcohol ni antigripales sedantes")
            elif inn in ("scopolamine butylbromide", "pargeverine"):
                safer_opts.append("Para cólicos menstruales o abdominales: calor local y consultar analgesia simple sin anticolinérgicos repetidos")
            else:
                safer_opts.append("Revisar en farmacia si puedes simplificar a un solo producto sin sedación acumulada")
            steps.append(f"Evitar combinar {d.inn_es} con otros sedantes o alcohol; simplifica a lo estrictamente necesario.")
        elif inn in ("pseudoephedrine", "phenylephrine"):
            reasons.append(
                f"{d.inn_es} es un descongestionante vasoconstrictor que puede elevar la presión arterial, acelerar el pulso, causar insomnio o sumarse peligrosamente si aparece en más de un antigripal."
            )
            safer_opts.append("Lavado nasal con suero fisiológico o agua de mar + paracetamol monodroga si hay fiebre o malestar")
            steps.append("Evitar combinar dos productos con descongestionante (pseudoefedrina/fenilefrina) y consultar en farmacia opciones simples.")
        elif inn == "ashwagandha":
            reasons.append(
                "Ashwagandha es un suplemento herbal con reportes crecientes de daño hepático idiosincrático (DILI), alteración tiroidea e interacciones con sedantes o inmunosupresores."
            )
            steps.append("Confirma con tu médico si conviene suspenderla, especialmente si tomas otros fármacos de metabolismo hepático (como isotretinoína o psicofármacos).")
        elif inn in _NSAID_INNS:
            if is_nsaid_high_risk:
                risk_factors = ["edad", "función renal", "medicamentos diarios que ya tomas"]
                if profile.sex != "male" and not is_older and profile.age_band != "0-17":
                    risk_factors.append("posible embarazo")
                reasons.append(
                    f"Aunque {d.inn_es} se consigue fácil en farmacias, en tu perfil actual ({', '.join(risk_factors)}) "
                    f"conlleva un riesgo elevado para el estómago, los riñones, la presión arterial o sangrado."
                )
                safer_opts.append("Paracetamol (si no hay problema hepático ni duplicidad con antigripales)")
                if not is_pediatric and not profile.pregnant and d.purpose_code != "neuropathic_pain":
                    safer_opts.append("Gel antiinflamatorio tópico local (si el dolor es en rodilla, manos o articulación localizada)")
                steps.append("Antes de tomarlo, consulta a tu médico o farmacéutico por una alternativa más segura para el dolor.")
            else:
                reasons.append(
                    f"{d.inn_es} es un antiinflamatorio: sin evaluación médica conviene evitar dosis altas o uso por más de 3–5 días por riesgo gástrico y renal."
                )
                safer_opts.append("Paracetamol como primera opción si solo buscas bajar fiebre o dolor leve")
                steps.append("Úsalo solo si no tienes úlcera, hipertensión descontrolada ni enfermedad renal, junto con comida y por el menor número de días posible.")
        elif inn in (_BENZO_Z_INNS | _OPIOID_INNS | _PSYCHOTROPIC_INNS):
            reasons.append(
                f"{d.inn_es} actúa sobre el sistema nervioso central: tomarlo sin supervisión médica expone a sedación excesiva, caídas, dependencia o choques con otros medicamentos."
            )
            steps.append("Conversa con un médico antes de tomarlo; si ya lo vienes tomando hace semanas, nunca lo cortes de golpe.")
        elif inn in _ANTICOAG_ANTIPLATELET_INNS or inn in _NARROW_TI_OR_HIGH_RISK_RX:
            reasons.append(
                f"{d.inn_es} es un medicamento de alta vigilancia (margen estrecho o efectos sistémicos importantes): nunca debe iniciarse ni cambiarse sin evaluación médica."
            )
            steps.append("Confirma de inmediato con un médico si este medicamento corresponde realmente a tu caso.")
        elif inn in _PPI_INNS:
            reasons.append(
                f"{d.inn_es} alivia la acidez, pero usado por cuenta propia más de 2 semanas puede tapar síntomas digestivos que requieren estudio médico (y si llevas meses, no se corta de golpe por rebote ácido)."
            )
            steps.append("Si la acidez dura más de 14 días, hay dificultad para tragar, pérdida de peso o dolor intenso, consulta al médico.")
        elif inn in _LOW_RISK_OTC_INNS:
            reasons.append(
                f"Aunque {d.inn_es} suele ser de venta libre o suplemento, igualmente conviene verificar la dosis máxima diaria, que no esté repetido en otro producto y si encaja con tus otros medicamentos."
            )
            steps.append("Si el síntoma no mejora en 3 a 5 días o empeora, consulta a un profesional de salud.")
        else:
            reasons.append(
                f"Al no contar con una evaluación médica previa para {d.inn_es}, existe el riesgo de que no trate la causa real del síntoma o choque con tu salud o tus otros medicamentos."
            )
            steps.append("Confirma con un médico o químico farmacéutico si es adecuado para tu edad, antecedentes y resto del esquema.")

        if is_pediatric and not is_pediatric_reye_high:
            reasons.append("En menores de 18 años la dosis depende del peso exacto (mg/kg) y varios medicamentos de adulto no son seguros.")
        if is_preg_or_lact:
            reasons.append("Durante embarazo o lactancia siempre debe confirmarse su seguridad con obstetra/pediatra antes de tomarlo.")
        if inn in allergy_inns:
            reasons.append("ALERTA: coincide con una alergia o intolerancia que marcaste en tu perfil.")
        if inn in dup_inns:
            reasons.append("ALERTA: ya aparece repetido en otro medicamento de tu lista (riesgo de sobredosis involuntaria).")
        if inn in major_ddi_inns:
            reasons.append("ALERTA: se detectó un cruce importante con otro medicamento de tu esquema actual.")

        # Scientific evidence-based guidance pulled from Pascal's clinical engine (NEVER claim safe when unresolved_inputs exist!)
        sci_parts: list[str] = [f"Qué hace según la evidencia: {d.patient_role_es}."]
        if d.onset_short_es:
            sci_parts.append(d.onset_short_es)
        related_inters = [
            i for i in interactions
            if inn in (i.involved_drugs_en or [i.drug_a_en, i.drug_b_en])
        ]
        if related_inters:
            top_i = related_inters[0]
            sci_parts.append(f"Cruce detectado en tu esquema: {top_i.patient_title_es or top_i.title_es}.")
        elif unresolved_inputs:
            sci_parts.append(
                f"REVISIÓN INCOMPLETA: no pude identificar {', '.join(unresolved_inputs)}, por lo que NO se puede confirmar que {d.inn_es} sea seguro junto al resto de tu lista."
            )
        else:
            sci_parts.append("Entre los medicamentos reconocidos no se detectaron choques mayores con este producto (esto no reemplaza confirmar el diagnóstico médico).")
        if inn in pgx_by_inn:
            pgx_genes = ", ".join(sorted({p.gene for p in pgx_by_inn[inn]}))
            sci_parts.append(f"Además tiene variación farmacogenómica documentada en tu población ({pgx_genes}).")

        meta = get_transversal_meta(inn, d.therapeutic_class_es)
        if meta.schedule.food_rule in ("with_food_required", "with_food_preferred"):
            steps.append("Si un profesional confirma que puedes usarlo, acompáñalo con comida para cuidar el estómago.")

        advice_items.append(
            NonPrescriptionDrugAdvice(
                drug_inn_es=d.inn_es,
                drug_inn_en=inn,
                source_origin=src,  # type: ignore[arg-type]
                source_label_es=src_lbl,
                risk_tier=risk_tier,  # type: ignore[arg-type]
                why_needs_medical_review_es=" ".join(reasons),
                scientific_guidance_es=" ".join(sci_parts),
                safer_options_es=_dedup(safer_opts)[:3],
                safe_next_steps_es=_dedup(steps)[:3],
            )
        )

    highest_map = {0: "high_risk_needs_md", 1: "moderate_caution", 2: "otc_verify_safe"}
    highest_level = highest_map[highest_rank]

    # Explicit patient-safe split: keep prescribed chronic essentials vs hold risky non-Rx!
    # NEVER place pregnancy teratogens (e.g. Lisinopril), severe-CKD contraindications,
    # urgent ADR suspend culprits (e.g. Methimazole in agranulocytosis, Timolol in bronchospasm),
    # or hyperkalemic KCl in CKD+RAAS/spironolactone inside green "Mantén hoy"!
    active_inns_set = {d.inn_en for d in active_all}
    kcl_hyperk_hold = (
        profile.renal_status in ("moderate_ckd", "severe_ckd")
        and bool(active_inns_set & {"spironolactone", "eplerenone", "sacubitril/valsartan", "enalapril", "lisinopril", "ramipril", "losartan", "valsartan"})
    )
    adr_susp = set(adr_suspend_inns or set())
    keep_chronic = [
        d.inn_es
        for d in active_all
        if d.prescription_source == "prescribed_md"
        and (d.is_chronic or d.discontinuation_class == "never_stop_abruptly")
        and d.inn_en not in adr_susp
        and not (profile.pregnant and d.inn_en in _PREGNANCY_TERATOGEN_INNS)
        and not (profile.renal_status == "severe_ckd" and d.inn_en in _SEVERE_CKD_CONTRA_INNS)
        and not (kcl_hyperk_hold and d.inn_en == "potassium chloride")
    ]

    has_antibiotic = any(d.inn_en in _ANTIBIOTIC_INNS for d in non_rx_drugs)
    general_risks = [
        "Aliviar un síntoma sin evaluación médica puede ocultar la causa real o retrasar un diagnóstico importante.",
        "Un medicamento recomendado para otra persona puede no ser seguro para tu edad, alergias, riñón, hígado o tus otros medicamentos.",
        "La dosis o los días sugeridos informalmente pueden resultar insuficientes o excesivos.",
    ]
    if has_antibiotic:
        general_risks.append(
            "Usar antibióticos sin receta médica no cura virus y aumenta el riesgo de bacterias resistentes y efectos adversos evitables."
        )

    names_non_rx = ", ".join(d.inn_es for d in non_rx_drugs)
    return NonPrescriptionGuidance(
        has_non_rx_items=True,
        highest_risk_level=highest_level,  # type: ignore[arg-type]
        empathy_intro_es=(
            f"Gracias por contarlo con confianza: marcaste {names_non_rx} como indicado fuera de consulta médica. "
            f"Aquí no te juzgamos —al contrario, revisarlo con evidencia científica es una excelente decisión para cuidarte."
        ),
        keep_chronic_drugs_es=_dedup(keep_chronic),
        pause_non_rx_drugs_es=_dedup(pause_non_rx_names),
        general_risks_of_unsupervised_use_es=general_risks,
        items=advice_items,
        evidence_summary_es=(
            "Pascal analizó estos medicamentos con las mismas fuentes científicas (interacciones, duplicidades, alergias, "
            "farmacogenómica poblacional y farmacovigilancia) para que tengas datos claros y objetivos antes de decidir o consultar."
        ),
    )


def build_patient_friendly_guide(
    drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    phenoconversions: list[PhenoconversionEvent],
    pgx_findings: list[PgxFinding],
    duplicate_alerts: list[DuplicateIngredientAlert],
    allergy_alerts: list[AllergyAlert],
    exposure_alerts: list[ExposureAlert],
    coherence: RegimenCoherenceSummary | None,
    daily_schedule: DailySchedulePlan | None,
    anticholinergic_burden: AnticholinergicBurdenSummary | None,
    before_first_dose: BeforeFirstDoseSummary | None,
    profile: PatientProfileInput,
    unresolved_inputs: list[str],
    passive_adr_urgent: bool = False,
    adr_suspend_inns: set[str] | None = None,
) -> PatientFriendlyGuide:
    active_drugs = [d for d in drugs if not d.is_paused_by_md]
    duration_items = _build_duration_assessments(drugs, profile)
    lifestyle = _build_lifestyle_guidance(drugs, profile, daily_schedule, anticholinergic_burden)
    non_rx = _build_non_prescription_guidance(
        drugs,
        interactions,
        pgx_findings,
        duplicate_alerts,
        allergy_alerts,
        anticholinergic_burden,
        profile,
        unresolved_inputs,
        adr_suspend_inns=adr_suspend_inns,
    )

    is_older = profile.age_band in ("65-79", "80+")
    is_child = _is_child_under_12(profile)
    has_chronic_drugs = any(d.is_chronic for d in active_drugs)

    # Sort major_non_spacing so fatal / contraindicated DDIs ALWAYS lead the headline & questions!
    def _ddi_urgency_rank(inter: InteractionFinding) -> tuple[int, int]:
        blob = f"{inter.title_es} {inter.patient_title_es} {inter.clinical_detail_es}".lower()
        is_fatal = any(k in blob for k in ("contraindicado", "fatal", "mortal", "letal", "pancitopenia", "vasoespasmo", "boxed"))
        is_curated = 0 if "ddinter" not in inter.source.lower() else 1
        return (0 if is_fatal else 1, is_curated)

    major_non_spacing = sorted(
        [i for i in interactions if i.actionability_tier == "avoid_modify" and not i.spacing_solvable],
        key=_ddi_urgency_rank,
    )
    moderate_ddis = [i for i in interactions if i.actionability_tier == "adjust_monitor" or i.spacing_solvable]
    major_allergies = [a for a in allergy_alerts if a.severity == "major"]
    known_pgx_avoid = [p for p in pgx_findings if p.using_known_genotype and p.actionability_tier == "avoid_modify"]
    major_non_spacing_exposures = [e for e in exposure_alerts if e.severity == "major" and not e.spacing_solvable]
    duration_reviews = [d for d in duration_items if d.status == "review_duration"]
    synergies = coherence.synergy_explanations if coherence else []
    high_acb = bool(anticholinergic_burden and anticholinergic_burden.total_acb_score >= 3 and profile.age_band != "0-17")
    high_acb_geriatric = high_acb and (is_older or profile.is_frail_older_adult)
    pediatric_u6_otc = (
        [d for d in active_drugs if d.inn_en in _PEDIATRIC_U6_CONTRA_INNS]
        if (profile.age_band == "0-17" and profile.pediatric_sub_band in ("0-2", "3-5"))
        else []
    )
    pediatric_reye = profile.age_band == "0-17" and any(d.inn_en in ("aspirin", "bismuth subsalicylate") for d in active_drugs)
    pregnancy_teratogens = (
        [d for d in active_drugs if d.inn_en in _PREGNANCY_TERATOGEN_INNS]
        if profile.pregnant
        else []
    )
    lactation_contras = (
        [d for d in active_drugs if d.inn_en in _LACTATION_CONTRA_INNS]
        if profile.lactating
        else []
    )
    severe_ckd_contras = (
        [d for d in active_drugs if d.inn_en in _SEVERE_CKD_CONTRA_INNS]
        if profile.renal_status == "severe_ckd"
        else []
    )
    major_dups = [d for d in duplicate_alerts if d.severity == "major"]
    non_rx_high = bool(non_rx and non_rx.highest_risk_level == "high_risk_needs_md")
    non_rx_mod = bool(non_rx and non_rx.highest_risk_level == "moderate_caution")
    single_drug = len(active_drugs) == 1

    # Contextual Pregnancy / PPP (Isotretinoin in women of childbearing potential, including 12-17!) / Pediatric banners
    pregnancy_banner: str | None = None
    active_inns_fg = {d.inn_en for d in active_drugs}
    has_isotretinoin_wocbp = (
        "isotretinoin" in active_inns_fg
        and profile.sex == "female"
        and (profile.age_band in ("18-39", "40-64") or (profile.age_band == "0-17" and profile.pediatric_sub_band == "12-17"))
        and not profile.pregnant
    )
    if profile.pregnant or profile.lactating:
        stage_txt = "embarazo y lactancia" if (profile.pregnant and profile.lactating) else ("embarazo" if profile.pregnant else "lactancia")
        if pregnancy_teratogens:
            terat_names = ", ".join(d.inn_es for d in pregnancy_teratogens)
            pregnancy_banner = (
                f"ALERTA DE EMBARAZO: {terat_names} está(n) CONTRAINDICADO(S) durante el embarazo por riesgo fetal. "
                f"Contacta HOY a tu obstetra/matrona para reemplazo inmediato por alternativa segura; además alcohol y tabaco deben evitarse por completo."
            )
        elif lactation_contras:
            lact_names = ", ".join(d.inn_es for d in lactation_contras)
            pregnancy_banner = (
                f"ALERTA DE LACTANCIA MATERNA: evita {lact_names} mientras amamantas (riesgo de paso a leche o toxicidad en el lactante). "
                f"Consulta hoy alternativas compatibles con la lactancia (p. ej. paracetamol/ibuprofeno o sertralina/amoxicilina según indicación)."
            )
        else:
            pregnancy_banner = (
                f"Perfil en {stage_txt} activo: alcohol y tabaco deben evitarse por completo; confirma siempre cada medicamento "
                f"(y los ajustes de dosis esenciales como Levotiroxina o Ácido fólico) con tu obstetra/matrona antes de iniciar o suspender."
            )
    elif has_isotretinoin_wocbp:
        pregnancy_banner = (
            "PLAN DE PREVENCIÓN DE EMBARAZOS (PPP · Isotretinoína): medicamento altamente teratogénico. "
            "Requiere anticoncepción eficaz estricta y test de embarazo (β-hCG) mensual durante todo el tratamiento y hasta 1 mes después de finalizar."
        )

    pediatric_note: str | None = None
    if profile.age_band == "0-17":
        wt_txt = f" (peso ingresado: {profile.weight_kg:g} kg)" if profile.weight_kg else ""
        pediatric_note = (
            f"Modo pediátrico activo{wt_txt}: en menores de 18 años las dosis siempre se calculan por peso (mg/kg) en jeringa de mL; "
            f"evitar Aspirina y salicilatos en fiebre/cuadros virales (síndrome de Reye) y nunca usar topes de adultos."
        )

    # --- 1. Master Severity Aligned Combination Status & Pascal Companion Mood ---
    has_priority_trigger = bool(
        passive_adr_urgent
        or pregnancy_teratogens
        or lactation_contras
        or major_allergies
        or known_pgx_avoid
        or pediatric_u6_otc
        or pediatric_reye
        or severe_ckd_contras
        or major_non_spacing
        or major_dups
        or non_rx_high
        or major_non_spacing_exposures
        or high_acb_geriatric
    )

    if has_priority_trigger:
        mood: CompanionMood = "guardian"
        combo_status = "priority_pause_and_ask"
        ask_level = "confirm_before_next_dose"
        unres_tail = (
            f" Además, no pude identificar {', '.join(unresolved_inputs)}: muéstralos también en farmacia o consulta."
            if unresolved_inputs
            else ""
        )
        chronic_tail = (
            " No suspendas tus otros medicamentos crónicos clave sin indicación médica."
            if has_chronic_drugs
            else ""
        )
        if passive_adr_urgent:
            combo_headline = "ATENCIÓN PRIORITARIA HOY: la molestia que describiste requiere evaluación médica urgente"
            combo_expl = (
                "Revisa el recuadro de evaluación de síntomas arriba: por seguridad conviene acudir HOY a valoración médica / urgencias llevando la lista completa de tus medicamentos."
                f"{unres_tail}"
            )
            greeting = "Hola, soy Pascal. Lo más importante hoy es la molestia que describiste: requiere valoración médica rápida para cuidar tu salud."
        elif pregnancy_teratogens:
            terat_names = ", ".join(d.inn_es for d in pregnancy_teratogens)
            non_abrupt_terats = [d for d in pregnancy_teratogens if d.discontinuation_class == "never_stop_abruptly"]
            non_abrupt_note = (
                f" Importante: si tomas {', '.join(d.inn_es for d in non_abrupt_terats)} de forma crónica, "
                "NO lo suspendas de golpe por tu cuenta (riesgo de crisis o descompensación); acude HOY a neurología/obstetricia para el cambio inmediato."
                if non_abrupt_terats
                else ""
            )
            combo_headline = f"ALERTA EMBARAZO: confirmar HOY reemplazo de {terat_names} con tu obstetra"
            combo_expl = (
                f"{terat_names} está(n) contraindicado(s) durante el embarazo por riesgo fetal. "
                f"Lo(s) aislamos fuera del pastillero activo para que coordines HOY con tu obstetra el reemplazo por alternativas seguras.{non_abrupt_note}{unres_tail}"
            )
            greeting = f"Hola, soy Pascal. Qué importante que revisaras tu lista en el embarazo: detecté {terat_names}, que debe reemplazarse HOY con tu obstetra."
        elif lactation_contras:
            lact_names = ", ".join(d.inn_es for d in lactation_contras)
            combo_headline = f"ALERTA LACTANCIA: evitar {lact_names} mientras amamantas"
            combo_expl = (
                f"{lact_names} está(n) contraindicado(s) o desaconsejado(s) en la lactancia materna. "
                f"Lo(s) dejamos fuera del pastillero activo para que consultes hoy una alternativa compatible con la lactancia.{unres_tail}"
            )
            greeting = f"Hola, soy Pascal. Qué bueno que revisaste esto durante la lactancia: detecté {lact_names}, que conviene evitar mientras amamantas."
        elif major_allergies:
            al_drug = major_allergies[0].drug_inn_es
            combo_headline = f"ALERTA DE ALERGIA: NO tomes {al_drug} sin confirmar hoy con tu médico"
            combo_expl = (
                f"Marcaste una alergia relacionada directamente con {al_drug} ({major_allergies[0].label_es}). "
                f"Evita tomar {al_drug} y solicita hoy una alternativa segura.{chronic_tail}{unres_tail}"
            )
            greeting = f"Hola, soy Pascal. Qué bueno que revisaste esto aquí: detecté una alerta de alergia con {al_drug} que debemos frenar y confirmar hoy mismo."
        elif known_pgx_avoid:
            pgx0 = known_pgx_avoid[0]
            pgx_drug_obj = next((d for d in active_drugs if d.inn_en == pgx0.drug_inn_en), None)
            is_chronic_critical = bool(
                pgx_drug_obj and pgx_drug_obj.is_chronic and pgx_drug_obj.discontinuation_class == "never_stop_abruptly"
            )
            if is_chronic_critical:
                combo_headline = f"ALERTA GENÉTICA ({pgx0.gene}): confirma hoy alternativa para {pgx0.drug_inn_es} (NO suspender solo)"
                combo_expl = (
                    f"Ingresaste un resultado farmacogenético conocido ({pgx0.gene} = {pgx0.known_phenotype or 'riesgo'}) que afecta a {pgx0.drug_inn_es} "
                    f"({pgx0.patient_summary_es}). Como es un medicamento crónico esencial, NO lo suspendas por tu cuenta: contacta hoy a tu médico para evaluar cambio o ajuste seguro.{unres_tail}"
                )
            else:
                combo_headline = f"ALERTA GENÉTICA ({pgx0.gene}): NO iniciar {pgx0.drug_inn_es} sin confirmar hoy con tu médico"
                combo_expl = (
                    f"Ingresaste un resultado farmacogenético conocido ({pgx0.gene} = {pgx0.known_phenotype or 'riesgo'}) con recomendación clínica de evitar o cambiar {pgx0.drug_inn_es} "
                    f"({pgx0.patient_summary_es}). No inicies este medicamento sin conversar hoy con tu médico sobre una alternativa segura.{unres_tail}"
                )
            greeting = (
                f"Hola, soy Pascal. Hiciste muy bien en ingresar tu resultado genético ({pgx0.gene}): detecté una alerta prioritaria con {pgx0.drug_inn_es} que conviene confirmar hoy con tu médico."
            )
        elif pediatric_u6_otc:
            u6_names = ", ".join(d.inn_es for d in pediatric_u6_otc[:3])
            combo_headline = f"ALERTA PEDIÁTRICA (<6 años): NO administrar {u6_names}"
            combo_expl = (
                f"En lactantes y menores de 6 años, los antihistamínicos sedantes y antigripales ({u6_names}) están contraindicados por riesgo de sedación grave, agitación paradójica o depresión respiratoria. "
                f"Usa lavado nasal salino y confirma con pediatría paracetamol monodroga calculado por peso (mg/kg).{unres_tail}"
            )
            greeting = f"Hola, soy Pascal. Te acompaño a cuidar a tu pequeño/a: detecté {u6_names}, que no debe administrarse en menores de 6 años."
        elif pediatric_reye:
            combo_headline = "Alerta pediátrica: evitar Aspirina en menores de 18 años con fiebre"
            combo_expl = (
                "En niños y adolescentes con fiebre o cuadros virales, la Aspirina se asocia al síndrome de Reye. "
                f"Evita darla y confirma con pediatría la dosis por peso (mg/kg) de paracetamol o ibuprofeno.{unres_tail}"
            )
            greeting = "Hola, soy Pascal. Te acompaño a cuidar a tu hijo/a: hay un medicamento en la lista que conviene evitar en menores con fiebre."
        elif severe_ckd_contras:
            ckd_names = ", ".join(d.inn_es for d in severe_ckd_contras[:3])
            combo_headline = f"Alerta renal (TFG <30): confirmar HOY ajuste o reemplazo de {ckd_names}"
            combo_expl = (
                f"Con función renal reducida severa (ERC grave), {ckd_names} puede(n) acumularse o perder eficacia y requerir cambio de medicamento o ajuste estricto.{chronic_tail}{unres_tail}"
            )
            greeting = f"Hola, soy Pascal. Revisando tu función renal, detecté que {ckd_names} requiere(n) confirmación médica HOY."
        elif major_dups:
            dup = major_dups[0]
            combo_headline = f"Duplicidad detectada: dos productos contienen {dup.inn_es}"
            combo_expl = (
                f"Ingresaste {' y '.join(dup.source_inputs[:2])}, pero ambos contienen {dup.inn_es}. "
                f"Confirma hoy con tu médico o farmacéutico cuál único dejar para evitar una sobredosis involuntaria.{unres_tail}"
            )
            greeting = f"Hola, soy Pascal. Qué bueno que miraste tus cajas aquí: encontré {dup.inn_es} repetido en dos productos."
        elif major_non_spacing:
            inter = major_non_spacing[0]
            is_contra = any(k in inter.title_es.lower() for k in ("contraindicado", "fatal", "mortal"))
            syn_clean = _strip_parens(synergies[0].title_es) if synergies else ""
            if syn_clean:
                syn_clean = syn_clean[0].lower() + syn_clean[1:]
            syn_prefix = (
                f"Parte de tu esquema ({syn_clean}) sí es habitual, pero "
                if syn_clean and not is_contra
                else ""
            )
            top_pair = f"{inter.drug_a_es} y {inter.drug_b_es}"
            raw_inter_title = (inter.patient_title_es or inter.title_es).strip()
            for dup_pref in (
                "NO mezclar hoy:",
                "NO mezclar:",
                "NO mezclar ",
                "NO combinar hoy:",
                "NO combinar:",
                "NO combinar ",
                "Combinación de alto cuidado:",
            ):
                if raw_inter_title.lower().startswith(dup_pref.lower()):
                    raw_inter_title = raw_inter_title[len(dup_pref):].strip()
                    break
            combo_headline = (
                f"NO mezclar hoy: {raw_inter_title}"
                if is_contra
                else f"Conviene confirmar esta combinación ({top_pair}) antes de seguir"
            )
            summary_body = inter.patient_summary_es
            if syn_prefix and len(summary_body) > 1 and summary_body[0].isupper() and summary_body[1].islower():
                summary_body = summary_body[0].lower() + summary_body[1:]
            combo_expl = (
                f"{syn_prefix}{summary_body}{chronic_tail}{unres_tail}"
            )
            greeting = (
                f"Hola, soy Pascal. Hiciste muy bien en consultar antes: encontré una combinación de alto riesgo entre {top_pair} que conviene frenar y confirmar."
                if is_contra
                else "Hola, soy Pascal. Te acompaño a revisar tu esquema: hay un cruce importante que vale la pena confirmar con tu médico antes de la siguiente dosis."
            )
        elif high_acb_geriatric:
            combo_headline = "Alerta en adulto mayor: carga sedante alta con riesgo de mareos y caídas"
            combo_expl = (
                f"La suma de medicamentos sedantes/anticolinérgicos está elevada (puntuación {anticholinergic_burden.total_acb_score if anticholinergic_burden else 3}). "
                f"En mayores de 65 años o personas frágiles, esto explica mareos, confusión y caídas; revisa hoy cuáles fueron indicados sin receta para pausarlos y consulta.{unres_tail}"
            )
            greeting = "Hola, soy Pascal. Prefiero cuidarte con honestidad: la suma de sedantes en esta lista conlleva un riesgo alto de caídas y conviene revisarla hoy."
        elif major_non_spacing_exposures:
            ex = major_non_spacing_exposures[0]
            ask_level = "ask_more_info"
            combo_headline = f"CERO {ex.exposure_label_es} con {ex.drug_inn_es} (NO suspendas tu tratamiento médico)"
            combo_expl = f"{ex.patient_summary_es} {ex.practical_advice_es}{unres_tail}"
            greeting = f"Hola, soy Pascal. Detecté una alerta clave entre {ex.drug_inn_es} y {ex.exposure_label_es}: mantén tu tratamiento médico y evita por completo {ex.exposure_label_es}."
        else:
            combo_headline = "Conviene confirmar antes con un médico: hay un medicamento sin receta de alta vigilancia"
            combo_expl = (
                "No te preocupes, hiciste muy bien en revisarlo aquí. Uno o más medicamentos indicados fuera de consulta médica "
                f"necesitan valoración profesional antes de tomarlos o combinarlos para proteger tu salud.{unres_tail}"
            )
            greeting = "Hola, soy Pascal. Revisé tu lista con calma y prefiero cuidarte: hay un medicamento sin receta que conviene confirmar primero con un médico."
    elif unresolved_inputs:
        # HARD ANTI-FALSE-REASSURANCE GATE (Case Héctor U7 — 1/10 fix!):
        # NEVER say "Combinación frecuente" or "No aparece una urgencia inmediata" when ANY drug is unresolved!
        mood = "guardian"
        combo_status = "incomplete_review"
        ask_level = "confirm_before_next_dose"
        unres_txt = ", ".join(unresolved_inputs)
        combo_headline = f"Revisión incompleta: no pude verificar {unres_txt} (no asumas que es seguro)"
        combo_expl = (
            f"No reconocí {unres_txt} en mi catálogo, así que NO puedo confirmar que esta combinación esté libre de riesgos graves. "
            f"Mira la caja debajo del nombre comercial y escribe el principio activo en letra pequeña (o muestra todas las cajas en la farmacia antes de tomarlo)."
        )
        greeting = (
            f"Hola, soy Pascal. Prefiero ser 100% honesto contigo: no pude identificar {unres_txt}, así que todavía no puedo darte tranquilidad. "
            f"Busquemos su principio activo en la caja antes de tomar nada nuevo."
        )
    elif moderate_ddis or duration_reviews or high_acb or non_rx_mod:
        mood = "attentive"
        combo_status = "needs_doctor_review"
        ask_level = "ask_more_info"
        reasons_plain: list[str] = []
        if synergies:
            reasons_plain.append(f"reconozco una combinación habitual ({_strip_parens(synergies[0].title_es).lower()})")
        if moderate_ddis:
            reasons_plain.append("hay un cruce moderado o un ajuste de horarios que conviene confirmar")
        if duration_reviews:
            reasons_plain.append(f"el tiempo de uso de {duration_reviews[0].drug_inn_es} merece una revisión")
        if high_acb:
            reasons_plain.append("la suma de efectos que causan somnolencia/sequedad está elevada")
        if non_rx_mod:
            reasons_plain.append("incluiste un medicamento sugerido sin receta médica")

        combo_headline = (
            "Combinación frecuente, pero conviene pedirle un poco más de información a tu médico"
            if synergies or not single_drug
            else "Vale la pena pedir un poco más de información a tu médico o farmacéutico"
        )
        combo_expl = (
            "No se detectan contraindicaciones absolutas entre los medicamentos reconocidos, pero sí detalles útiles para conversar en consulta o farmacia: "
            + "; ".join(reasons_plain)
            + "."
        )
        greeting = "Hola, soy Pascal. Miré cada medicamento de tu lista: todo se entiende bien, pero tengo un par de preguntas útiles para que le lleves a tu médico."
    elif synergies:
        mood = "calm"
        combo_status = "expected_with_follow_up"
        ask_level = "routine_next_visit"
        combo_headline = "Sí, esta combinación es esperada y trabaja en equipo"
        combo_expl = (
            f"{synergies[0].patient_explanation_es} No se detectaron choques mayores entre tus medicamentos; "
            f"solo revisa abajo los horarios, comidas y dudas para tu próximo control."
        )
        greeting = "Hola, soy Pascal. Buenas noticias: tu combinación es habitual y tiene sentido clínico. Te dejo claros los tiempos y cuidados cotidianos."
    else:
        mood = "calm"
        combo_status = "expected_well_known"
        ask_level = "routine_next_visit"
        combo_headline = (
            "Esquema habitual sin choques mayores detectados"
            if not single_drug
            else f"Información clara y cotidiana sobre {active_drugs[0].inn_es}"
        )
        combo_expl = (
            "No encontré interacciones graves ni duplicidades entre los medicamentos reconocidos. "
            "Revisa abajo si el tiempo de uso coincide con lo esperado y los cuidados cotidianos."
            if not single_drug
            else f"Aquí tienes una guía práctica sobre cuánto tiempo suele usarse {active_drugs[0].inn_es}, cómo tomarlo y cuidados cotidianos."
        )
        greeting = "Hola, soy Pascal. Revisé tu consulta con calma: no encontré choques mayores. Aquí tienes lo más práctico para tu día a día."

    # --- 2. Friendly, deduplicated questions in PATIENT voice (never caregiver "Antes de dar..."!) ---
    questions: list[str] = []
    if unresolved_inputs:
        questions.append(
            f"¿Puedes verificar si {', '.join(unresolved_inputs)} interactúa con mis otros medicamentos antes de iniciar o combinarlos?"
        )
    if major_allergies:
        questions.append(
            f"Marqué alergia relacionada con {major_allergies[0].drug_inn_es}: ¿cuál es la alternativa segura para reemplazarlo hoy?"
        )
    if known_pgx_avoid:
        pgx0 = known_pgx_avoid[0]
        if pgx0.gene.upper() == "CYP3A5" and pgx0.drug_inn_en == "tacrolimus":
            questions.append(
                f"Mi resultado farmacogenético (CYP3A5) indica metabolización rápida de {pgx0.drug_inn_es}: ¿requiere ajustar la dosis inicial guiada por niveles valle (C0)?"
            )
        else:
            questions.append(
                f"Mi resultado farmacogenético ({pgx0.gene}) advierte evitar o ajustar {pgx0.drug_inn_es}: ¿qué alternativa segura podemos usar en mi caso?"
            )
    if duplicate_alerts:
        questions.append(
            f"Tengo dos productos con {duplicate_alerts[0].inn_es} ({' y '.join(duplicate_alerts[0].source_inputs[:2])}): ¿cuál es el único que debo tomar?"
        )
    # Surface contraceptive failure (with teratogen risk!) even if another fatal DDI is #1 (e.g. NF3)
    contra_fail_inter = next(
        (
            i for i in major_non_spacing
            if (set(i.involved_drugs_en or [i.drug_a_en, i.drug_b_en]) & {"oral contraceptive", "progestin only pill"})
            and (set(i.involved_drugs_en or [i.drug_a_en, i.drug_b_en]) & {"carbamazepine", "topiramate", "rifampin", "phenytoin", "efavirenz", "st johns wort"})
        ),
        None,
    )
    if major_non_spacing:
        inter = major_non_spacing[0]
        if inter is contra_fail_inter:
            inv_cf = set(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
            if "st johns wort" in inv_cf:
                questions.append(
                    "¿Debo suspender la Hierba de San Juan (suplemento herbal) y usar respaldo anticonceptivo (preservativo/DIU) durante 28 días?"
                )
            elif inv_cf & {"rifampin", "rifabutin"}:
                questions.append(
                    f"Mientras tomo {inter.drug_a_es} / {inter.drug_b_es}, ¿qué método anticonceptivo de respaldo (barrera o DIU) debo usar hasta 28 días después de terminar?"
                )
            else:
                questions.append(
                    f"¿Necesito un método anticonceptivo de respaldo (barrera o DIU) junto a {inter.drug_a_es} + {inter.drug_b_es} (sin suspender mi tratamiento de base)?"
                )
        else:
            questions.append(
                f"¿Cómo manejamos la combinación de {inter.drug_a_es} con {inter.drug_b_es} (conviene cambiar una alternativa, ajustar dosis o pausar temporalmente alguno)?"
            )
            if contra_fail_inter is not None:
                questions.append(
                    f"¿Necesito un método anticonceptivo de respaldo (barrera o DIU) porque {contra_fail_inter.drug_a_es} + {contra_fail_inter.drug_b_es} reduce la eficacia anticonceptiva?"
                )
    if non_rx:
        risky_nrx = [it for it in non_rx.items if it.risk_tier != "otc_verify_safe" or it.drug_inn_en not in _LOW_RISK_OTC_INNS]
        for nrx_it in risky_nrx[:2]:
            questions.append(
                f"Me sugirieron {nrx_it.drug_inn_es} fuera de consulta médica: ¿es realmente necesario y seguro para mi caso y mis otros medicamentos?"
            )
    if duration_reviews:
        dr = duration_reviews[0]
        if dr.current_stage_label_es == _STAGE_LABELS_ES["prn_otc"] and dr.drug_inn_en in _GERIATRIC_BEERS_SEDATIVES:
            questions.append(
                f"En mayores de 65 años conviene evitar {dr.drug_inn_es} por riesgo de mareo/caídas: ¿qué alternativa más segura podemos usar?"
            )
        else:
            questions.append(
                f"Llevo tiempo tomando {dr.drug_inn_es}: ¿sigue siendo necesario mantenerlo o podríamos planificar una revisión / descenso seguro?"
            )
    if not is_child and lifestyle.alcohol.status == "avoid" and lifestyle.alcohol.items:
        alc_top = lifestyle.alcohol.items[0]
        if alc_top.drug_inn_en in _ALCOHOL_DISULFIRAM:
            questions.append(
                f"¿Hasta cuántos días después de terminar {alc_top.drug_inn_es} debo evitar completamente el alcohol?"
            )
        else:
            questions.append(
                f"Mientras uso {alc_top.drug_inn_es}, ¿debo evitar por completo el alcohol?"
            )
    # Only emit a tobacco question if the user actually reported smoking!
    if not is_child and "smoking" in profile.exposures and lifestyle.smoking.status == "avoid" and lifestyle.smoking.items:
        smoke_names = " y ".join(it.drug_inn_es for it in lifestyle.smoking.items[:2])
        questions.append(
            f"Como fumo (o si planeo dejar de fumar), ¿requiere ajustar la dosis o vigilar los niveles de {smoke_names}?"
        )
    if profile.pregnant:
        questions.append("Considerando mi embarazo actual, ¿todos los medicamentos y dosis de esta lista son seguros para el bebé?")
    if is_child:
        questions.append("¿Cuál es la dosis exacta en mililitros (mL) según el peso actual y cada cuántas horas corresponde darla?")
    if len(questions) < 2:
        questions.append("¿Hasta qué fecha o próximo examen debo mantener este tratamiento y qué señal me indicaría que está funcionando bien?")
        questions.append("¿Hay algún horario especial con las comidas o algún examen de control que convenga agendar?")

    if ask_level == "confirm_before_next_dose":
        ask_summary = (
            "Sí conviene pedir confirmación a tu médico o químico farmacéutico antes de tomar la próxima dosis (sin suspender de golpe medicamentos crónicos clave)."
            if has_chronic_drugs
            else "Sí conviene pedir confirmación a tu médico o químico farmacéutico antes de tomar la próxima dosis."
        )
    elif ask_level == "ask_more_info":
        ask_summary = "Sí es buena idea pedirle un poco más de información a tu médico o farmacéutico en tu próximo control para afinar duración, horarios o alternativas."
    else:
        ask_summary = "No se ve nada urgente por aclarar hoy; puedes llevar estas preguntas tranquilamente a tu próximo control habitual."

    return PatientFriendlyGuide(
        companion_mood=mood,
        companion_greeting_es=greeting,
        combination_status=combo_status,  # type: ignore[arg-type]
        combination_headline_es=combo_headline,
        combination_explanation_es=combo_expl,
        ask_doctor_level=ask_level,  # type: ignore[arg-type]
        ask_doctor_summary_es=ask_summary,
        ask_doctor_questions_es=_dedup(questions)[:5],
        pregnancy_banner_es=pregnancy_banner,
        pediatric_note_es=pediatric_note,
        duration_assessments=duration_items,
        lifestyle_guidance=lifestyle,
        non_prescription_guidance=non_rx,
    )
