"""Therapeutic Duplication Detector (16 Clinical Classes) & Head-to-Head Best-Choice Comparator (v2.15.1 · No-SaMD · 0% PHI).

Single source of truth for:
1. Same-class therapeutic duplications across 16 major outpatient/clinical drug classes
   (e.g., Atorvastatin + Rosuvastatin, Omeprazole + Pantoprazole, Dual RAAS, Dual NSAIDs, Dual Anticoagulants,
   Dual SSRIs/SNRIs, Dual Beta-blockers, Dual DHP-CCBs, Dual Benzodiazepines/Z-drugs, Dual LAMA/LABA, etc.).
2. Real-time Head-to-Head comparative evaluation of each candidate drug in the duplication based on:
   - Live DDI clashes against the REST of the patient's active regimen (excluding the duplicate sibling),
   - Live patient profile fit (renal CKD, hepatic impairment, age >=65 / ACB / QTc / pregnancy / lactation / allergies),
   - Live pharmacogenomics (CPIC Level A / known genotype / biogeographic reference),
   - Live International Clinical Guidelines & Local Country Formulary / Availability (e.g., CO PBS, ES SNS, CL CESFAM/GES, MX IMSS, BR RENAME),
   giving the clinician an explicit, transparent, 1-click decision support card inside the Agreed Plan Builder
   without ever auto-prescribing (strictly No-SaMD).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, PD_RISK_TAGS
from app.engine.burden_and_allergies import ACB_SCORE_BY_INN
from app.schemas import (
    AllergyAlert,
    ClinicalGuidelineRef,
    CountryContext,
    DrugGuidelineMatchItem,
    DrugPosologyReference,
    DrugVigilanceSummary,
    DuplicateIngredientAlert,
    DuplicateResolutionCandidate,
    InteractionFinding,
    NormalizedDrug,
    PatientProfileInput,
)


@dataclass(frozen=True)
class SameClassDuplicationRule:
    class_id: str
    class_label_es: str
    members_en: frozenset[str]
    atc_prefixes: tuple[str, ...]
    severity: str
    patient_summary_template: str
    caregiver_action_template: str
    clinical_detail_template: str
    guideline_anchor_es: str
    exclude_inns: frozenset[str] = frozenset()


SAME_CLASS_DUPLICATION_RULES: tuple[SameClassDuplicationRule, ...] = (
    SameClassDuplicationRule(
        class_id="statins",
        class_label_es="Estatinas (control de colesterol LDL · C10AA)",
        members_en=frozenset({
            "atorvastatin", "rosuvastatin", "simvastatin", "pravastatin",
            "pitavastatin", "fluvastatin", "lovastatin",
        }),
        atc_prefixes=("C10AA",),
        severity="major",
        patient_summary_template=(
            "Estás tomando dos estatinas a la vez ({names}). Sumar dos estatinas NO protege mejor el corazón, "
            "pero multiplica el riesgo de dolor muscular intenso, rabdomiólisis y alteración del hígado."
        ),
        caregiver_action_template=(
            "Revisar hoy las cajas ({sources}) y confirmar con el médico cuál ÚNICA estatina dejar en el pastillero según las guías y cobertura local."
        ),
        clinical_detail_template=(
            "Duplicidad terapéutica de estatinas ({names} desde {sources}): inhibición redundante de HMG-CoA reductasa con riesgo elevado de miopatía/rabdomiólisis y hepatotoxicidad (ESC/EAS · AHA/ACC). Dejar una única estatina."
        ),
        guideline_anchor_es="ESC/EAS Dislipidemias 2025 · AHA/ACC · Monoterapia estatínica (ajustar intensidad o combinar con ezetimiba, nunca 2 estatinas)",
    ),
    SameClassDuplicationRule(
        class_id="acid_suppressants_ppi_pcab",
        class_label_es="Protectores gástricos IBP / P-CAB (A02BC)",
        members_en=frozenset({
            "omeprazole", "esomeprazole", "pantoprazole", "lansoprazole",
            "rabeprazole", "dexlansoprazole", "fexuprazan", "vonoprazan", "tegoprazan",
        }),
        atc_prefixes=("A02BC",),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos protectores gástricos de la misma familia ({names}). "
            "Tomar dos a la vez no cura mejor el reflujo y aumenta efectos adversos (hipomagnesemia, fracturas, déficit B12 e infecciones digestivas)."
        ),
        caregiver_action_template=(
            "Confirmar en consulta cuál ÚNICO protector gástrico mantener ({sources}) y retirar el duplicado del pastillero."
        ),
        clinical_detail_template=(
            "Duplicidad de supresión ácida potente IBP/P-CAB ({names} desde {sources}). Consolidar a un único agente evitando inhibición CYP2C19 si coexiste clopidogrel."
        ),
        guideline_anchor_es="ACG / AGA / EMA · Usar un único supresor ácido a la mínima dosis eficaz",
    ),
    SameClassDuplicationRule(
        class_id="anticoagulants",
        class_label_es="Anticoagulantes sistémicos (B01A)",
        members_en=frozenset({
            "warfarin", "acenocoumarol", "phenprocoumon", "apixaban", "rivaroxaban",
            "dabigatran", "edoxaban", "enoxaparin", "bemiparin", "nadroparin",
            "dalteparin", "tinzaparin", "heparin", "fondaparinux", "argatroban",
        }),
        atc_prefixes=("B01AA", "B01AB", "B01AE", "B01AF"),
        severity="major",
        patient_summary_template=(
            "¡ALERTA CRÍTICA! Aparecen dos anticoagulantes activos a la vez ({names}). Salvo un puente temporal explícito indicado por tu médico, tomarlos juntos dispara el riesgo de hemorragia grave."
        ),
        caregiver_action_template=(
            "Confirmar HOY mismo con el médico o clínica de anticoagulación cuál único anticoagulante corresponde (salvo puente temporal documentado con fechas exactas)."
        ),
        clinical_detail_template=(
            "Doble anticoagulación sistémica ({names} desde {sources}): riesgo crítico de hemorragia mayor/intracraneal. Confirmar puente temporal explícito o suspender inmediatamente el agente sustituido."
        ),
        guideline_anchor_es="ESC / EHRA / ASH · Nunca mantener doble anticoagulación sin puente temporal documentado",
    ),
    SameClassDuplicationRule(
        class_id="systemic_nsaids",
        class_label_es="Antiinflamatorios AINE sistémicos (M01A)",
        members_en=frozenset({
            "ibuprofen", "naproxen", "diclofenac", "aceclofenac", "dexketoprofen",
            "ketoprofen", "ketorolac", "meloxicam", "piroxicam", "celecoxib",
            "etoricoxib", "nimesulide", "indomethacin", "lysine clonixinate",
            "lornoxicam", "dexibuprofen", "mefenamic acid", "loxoprofen",
            "etodolac", "nabumetone", "sulindac", "acemetacin", "flurbiprofen",
        }),
        atc_prefixes=("M01AA", "M01AB", "M01AC", "M01AE", "M01AG", "M01AH"),
        severity="major",
        patient_summary_template=(
            "Estás sumando dos antiinflamatorios de la misma familia ({names}) a la vez. "
            "Mezclar dos AINEs NO quita mejor el dolor, pero multiplica el riesgo de úlcera, sangrado digestivo, subida de presión y daño renal agudo."
        ),
        caregiver_action_template=(
            "NO tomar ambos antiinflamatorios ({sources}) el mismo día; dejar solo uno o consultar en farmacia/médico usar paracetamol como complemento."
        ),
        clinical_detail_template=(
            "Duplicidad terapéutica AINE + AINE ({names} desde {sources}): inhibición redundante COX-1/COX-2 con riesgo gastroduodenal, cardiovascular y renal severo."
        ),
        guideline_anchor_es="FDA SPL / EMA / ACR · Usar un solo AINE a la menor dosis/duración posible (nunca 2 AINE sistémicos)",
        exclude_inns=frozenset({"glucosamine", "chondroitin", "diacerein"}),
    ),
    SameClassDuplicationRule(
        class_id="raas_blockers",
        class_label_es="Bloqueadores del sistema renina-angiotensina IECA / ARA-II / ARNI (C09)",
        members_en=frozenset({
            "enalapril", "lisinopril", "ramipril", "captopril", "perindopril", "benazepril", "quinapril", "trandolapril",
            "losartan", "valsartan", "candesartan", "irbesartan", "telmisartan", "olmesartan", "azilsartan",
            "sacubitril/valsartan", "aliskiren",
        }),
        atc_prefixes=("C09AA", "C09CA", "C09DX", "C09XA"),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos medicamentos de la familia de presión arterial IECA/ARA-II ({names}). "
            "El doble bloqueo está desaconsejado porque aumenta el riesgo de daño renal agudo, potasio alto (hiperkalemia) e hipotensión grave (y con sacubitril/valsartán + IECA causa angioedema grave)."
        ),
        caregiver_action_template=(
            "Confirmar en consulta cuál único antihipertensivo IECA o ARA-II mantener ({sources}) y retirar el duplicado."
        ),
        clinical_detail_template=(
            "Bloqueo dual o duplicidad RAAS ({names} desde {sources}): contraindicado/desaconsejado por ESC 2024 y KDIGO 2024 por hiperkalemia, lesión renal aguda, hipotensión y riesgo de angioedema (IECA + ARNI)."
        ),
        guideline_anchor_es="ESC Hipertensión 2024 · KDIGO 2024 · Prohibido el doble bloqueo RAAS (elegir 1 único agente)",
    ),
    SameClassDuplicationRule(
        class_id="beta_blockers",
        class_label_es="Betabloqueadores sistémicos (C07A)",
        members_en=frozenset({
            "metoprolol", "bisoprolol", "carvedilol", "propranolol",
            "atenolol", "nebivolol", "labetalol", "nadolol", "sotalol", "esmolol",
        }),
        atc_prefixes=("C07AA", "C07AB", "C07AG"),
        severity="major",
        patient_summary_template=(
            "Aparecen dos betabloqueadores sistémicos juntos ({names}). "
            "Tomarlos a la vez puede bajar demasiado las pulsaciones (bradicardia), la presión arterial o provocar mareos y bloqueos cardíacos."
        ),
        caregiver_action_template=(
            "No suspender ambos de golpe; confirmar con el médico cuál ÚNICO betabloqueador continuar ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad de betabloqueadores ({names} desde {sources}): riesgo elevado de bradicardia severa, bloqueo AV, hipotensión y broncoespasmo."
        ),
        guideline_anchor_es="ESC / AHA Cardiología · Mantener un único betabloqueador adaptado a la indicación (IC, FA, HTA o migraña)",
        exclude_inns=frozenset({"timolol", "betaxolol", "carteolol"}),
    ),
    SameClassDuplicationRule(
        class_id="ccb_dhp",
        class_label_es="Calcioantagonistas dihidropiridínicos (C08CA)",
        members_en=frozenset({
            "amlodipine", "nifedipine", "felodipine", "lercanidipine", "nimodipine", "lacidipine", "nicardipine",
        }),
        atc_prefixes=("C08CA",),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos calcioantagonistas de la misma familia ({names}), lo que aumenta el riesgo de bajadas bruscas de presión arterial, hinchazón marcada de tobillos y taquicardia refleja."
        ),
        caregiver_action_template=(
            "Confirmar en consulta cuál único calcioantagonista mantener ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad de calcioantagonistas dihidropiridínicos ({names} desde {sources}): vasodilatación redundante con hipotensión y edema periférico severo."
        ),
        guideline_anchor_es="ESC Hipertensión 2024 · Usar 1 único calcioantagonista (combinar con IECA/ARA-II o tiazida si falta control)",
    ),
    SameClassDuplicationRule(
        class_id="ssri_snri",
        class_label_es="Antidepresivos ISRS / IRSN (N06AB / N06AX)",
        members_en=frozenset({
            "sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine", "fluvoxamine",
            "venlafaxine", "desvenlafaxine", "duloxetine", "milnacipran", "vortioxetine", "vilazodone",
        }),
        atc_prefixes=("N06AB",),
        severity="major",
        patient_summary_template=(
            "Aparecen dos antidepresivos serotoninérgicos a la vez ({names}). Salvo una transición escalonada (cross-taper) breve pautada por psiquiatría, juntarlos eleva el riesgo de síndrome serotoninérgico, hiponatremia y prolongación QTc."
        ),
        caregiver_action_template=(
            "No suspender de golpe; confirmar con el médico o psiquiatra si están en cambio gradual con fecha de término o cuál único antidepresivo mantener ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad serotoninérgica ISRS/IRSN ({names} desde {sources}): riesgo de síndrome serotoninérgico, sangrado GI, hiponatremia y QTc prolongado. Documentar si es cross-taper o suspender el duplicado."
        ),
        guideline_anchor_es="Guías de Psiquiatría (NICE / APA / CANMAT) · Monoterapia ISRS/IRSN salvo cross-taper temporal explícito",
    ),
    SameClassDuplicationRule(
        class_id="benzodiazepines_zdrugs",
        class_label_es="Benzodiacepinas e hipnóticos Z (N05BA / N05CD / N05CF / N03AE)",
        members_en=frozenset({
            "alprazolam", "clonazepam", "lorazepam", "diazepam", "bromazepam",
            "oxazepam", "temazepam", "triazolam", "chlordiazepoxide", "lormetazepam",
            "clorazepate", "clobazam", "midazolam", "zolpidem", "zopiclone", "clotiazepam",
        }),
        atc_prefixes=("N05BA", "N05CD", "N05CF", "N03AE"),
        severity="major",
        patient_summary_template=(
            "Estás sumando dos sedantes de la familia de las benzodiacepinas/hipnóticos Z ({names}). "
            "Combinarlos multiplica la somnolencia diurna, confusión, caídas, fracturas y el riesgo de depresión respiratoria."
        ),
        caregiver_action_template=(
            "Nunca suspender de golpe por riesgo de abstinencia; acordar con el médico un plan gradual para quedar con la opción mínima necesaria ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad de agonistas GABA-A benzodiacepínicos/Z ({names} desde {sources}): sedación excesiva, deterioro cognitivo, caídas en mayores y depresión respiratoria."
        ),
        guideline_anchor_es="Guías de Deprescripción y Seguridad Geriátrica · Evitar politerapia benzodiacepínica; descenso gradual supervisado",
    ),
    SameClassDuplicationRule(
        class_id="lama_inhalers",
        class_label_es="Inhaladores anticolinérgicos LAMA (R03BB)",
        members_en=frozenset({"tiotropium", "umeclidinium", "glycopyrronium", "ipratropium", "aclidinium"}),
        atc_prefixes=("R03BB",),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos inhaladores de la misma familia anticolinérgica ({names}). "
            "Duplicarlos NO abre mejor los bronquios pero aumenta boca seca, taquicardia, dificultad para orinar (retención urinaria) y glaucoma agudo."
        ),
        caregiver_action_template=(
            "Revisar hoy los inhaladores ({sources}) y confirmar con el médico o neumólogo cuál único mantener (ej. si usas triple terapia como Trelegy/Trimbow, suspender el LAMA aislado como Spiriva)."
        ),
        clinical_detail_template=(
            "Duplicidad terapéutica de clase LAMA/anticolinérgico inhalado ({names} desde {sources}). Conciliar inhaladores (GOLD EPOC)."
        ),
        guideline_anchor_es="GOLD EPOC / GINA Asma · Usar un único broncodilatador LAMA (revisar duplicidad al pasar a triple terapia)",
    ),
    SameClassDuplicationRule(
        class_id="laba_inhalers",
        class_label_es="Inhaladores broncodilatadores LABA (R03AC)",
        members_en=frozenset({"formoterol", "salmeterol", "indacaterol", "vilanterol", "olodaterol"}),
        atc_prefixes=(),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos broncodilatadores de acción prolongada LABA ({names}), lo que aumenta temblor, palpitaciones, bajada de potasio y riesgo cardíaco sin beneficio respiratorio adicional."
        ),
        caregiver_action_template=(
            "Revisar todos los inhaladores en casa ({sources}) y dejar un único esquema controlador según indicación de neumología."
        ),
        clinical_detail_template=(
            "Duplicidad de agonistas beta-2 de acción prolongada LABA ({names} desde {sources}): riesgo de taquicardia, arritmias, hipopotasemia y temblor (GINA/GOLD)."
        ),
        guideline_anchor_es="GINA 2025 / GOLD EPOC · Un único LABA controlador (evitar sumar inhaladores combinados)",
    ),
    SameClassDuplicationRule(
        class_id="loop_diuretics",
        class_label_es="Diuréticos de asa (C03CA)",
        members_en=frozenset({"furosemide", "torasemide", "bumetanide"}),
        atc_prefixes=("C03CA",),
        severity="major",
        patient_summary_template=(
            "Aparecen dos diuréticos de asa a la vez ({names}). Juntarlos puede provocar deshidratación rápida, bajada peligrosa de potasio/sodio, mareos y deterioro renal."
        ),
        caregiver_action_template=(
            "Confirmar hoy con el médico cuál único diurético de asa mantener ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad de diuréticos de asa ({names} desde {sources}): riesgo elevado de hipovolemia, hipokalemia, ototoxicidad y lesión renal prerrenal."
        ),
        guideline_anchor_es="ESC Insuficiencia Cardíaca · Titular un único diurético de asa (o bloqueo secuencial con tiazida/SGLT2, nunca 2 de asa)",
    ),
    SameClassDuplicationRule(
        class_id="thiazide_diuretics",
        class_label_es="Diuréticos tiazídicos y afines (C03AA / C03BA)",
        members_en=frozenset({"hydrochlorothiazide", "chlorthalidone", "indapamide", "metolazone"}),
        atc_prefixes=("C03AA", "C03BA"),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos diuréticos tipo tiazida ({names}) (a veces uno escondido en una pastilla combinada de presión). Esto eleva el riesgo de sodio y potasio bajos, mareos y gota."
        ),
        caregiver_action_template=(
            "Revisar pastillas combinadas de presión ({sources}) y confirmar con el médico cuál único diurético dejar."
        ),
        clinical_detail_template=(
            "Duplicidad de diuréticos tiazídicos/afines ({names} desde {sources}): riesgo de hiponatremia severa, hipokalemia e hipotensión ortostática."
        ),
        guideline_anchor_es="ESC Hipertensión 2024 · Emplear un único diurético tiazídico o afín",
    ),
    SameClassDuplicationRule(
        class_id="incretin_sglt2_su",
        class_label_es="Sulfonilureas (A10BB)",
        members_en=frozenset({"glibenclamide", "glimepiride", "gliclazide", "glipizide"}),
        atc_prefixes=("A10BB",),
        severity="major",
        patient_summary_template=(
            "Aparecen dos sulfonilureas a la vez ({names}), lo que multiplica el riesgo de hipoglucemia grave (bajada peligrosa de azúcar en sangre)."
        ),
        caregiver_action_template=(
            "Confirmar hoy con el médico cuál única sulfonilurea mantener ({sources}) y vigilar signos de bajada de azúcar."
        ),
        clinical_detail_template=(
            "Duplicidad de sulfonilureas ({names} desde {sources}): riesgo crítico de hipoglucemia severa prolongada (ADA 2025)."
        ),
        guideline_anchor_es="ADA Standards of Care 2025 · Nunca combinar dos sulfonilureas",
    ),
    SameClassDuplicationRule(
        class_id="sglt2_inhibitors",
        class_label_es="Inhibidores SGLT2 (A10BK)",
        members_en=frozenset({"empagliflozin", "dapagliflozin", "canagliflozin"}),
        atc_prefixes=("A10BK",),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos medicamentos de la misma familia SGLT2 ({names}). Tomar dos a la vez no aporta beneficio y aumenta el riesgo de deshidratación, infecciones urinarias/genitales y cetoacidosis."
        ),
        caregiver_action_template=(
            "Revisar combinados con metformina ({sources}) y confirmar cuál único SGLT2 dejar."
        ),
        clinical_detail_template=(
            "Duplicidad de inhibidores SGLT2 ({names} desde {sources}): riesgo redundante de depleción de volumen y cetoacidosis euglucémica (ADA / KDIGO / ESC)."
        ),
        guideline_anchor_es="ADA 2025 · KDIGO 2024 · ESC IC · Un único iSGLT2",
    ),
    SameClassDuplicationRule(
        class_id="dpp4_inhibitors",
        class_label_es="Inhibidores DPP-4 (A10BH)",
        members_en=frozenset({"sitagliptin", "linagliptin", "vildagliptin", "saxagliptin"}),
        atc_prefixes=("A10BH",),
        severity="major",
        patient_summary_template=(
            "Aparecen dos inhibidores DPP-4 juntos ({names}) (con frecuencia uno dentro de un combinado con metformina). No aportan eficacia extra y aumentan efectos adversos."
        ),
        caregiver_action_template=(
            "Revisar combinados de diabetes ({sources}) y confirmar en consulta cuál único dejar."
        ),
        clinical_detail_template=(
            "Duplicidad de inhibidores DPP-4 ({names} desde {sources}). Consolidar a un único agente (ADA 2025)."
        ),
        guideline_anchor_es="ADA Standards of Care 2025 · Usar un único inhibidor DPP-4",
    ),
    SameClassDuplicationRule(
        class_id="glp1_agonists",
        class_label_es="Agonistas GLP-1 / GIP-GLP-1 (A10BJ)",
        members_en=frozenset({"semaglutide", "liraglutide", "dulaglutide", "lixisenatide", "tirzepatide"}),
        atc_prefixes=("A10BJ",),
        severity="major",
        patient_summary_template=(
            "Aparecen dos medicamentos incretínicos GLP-1 a la vez ({names}), lo que agrava náuseas, vómitos, deshidratación y riesgo de pancreatitis sin beneficio clínico."
        ),
        caregiver_action_template=(
            "Confirmar con el médico cuál único agonista GLP-1 continuar ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad de agonistas GLP-1/incretinas ({names} desde {sources}): intolerancia GI severa y riesgo pancreático/biliar (ADA 2025)."
        ),
        guideline_anchor_es="ADA Standards of Care 2025 · Nunca combinar dos agonistas GLP-1",
    ),
    SameClassDuplicationRule(
        class_id="triptans",
        class_label_es="Antimigrañosos triptanes (N02CC)",
        members_en=frozenset({
            "sumatriptan", "rizatriptan", "zolmitriptan", "eletriptan",
            "naratriptan", "almotriptan", "frovatriptan",
        }),
        atc_prefixes=("N02CC",),
        severity="major",
        patient_summary_template=(
            "Aparecen dos triptanes distintos para la migraña ({names}). Nunca deben tomarse con menos de 24 horas de diferencia por riesgo de espasmo arterial coronario o cerebral."
        ),
        caregiver_action_template=(
            "Definir en consulta cuál único triptán de rescate conservar ({sources}) para evitar tomas repetidas en menos de 24 h."
        ),
        clinical_detail_template=(
            "Duplicidad de agonistas 5-HT1B/1D ({names} desde {sources}): contraindicado combinarlos dentro de 24 h por riesgo de vasoespasmo coronario y síndrome serotoninérgico."
        ),
        guideline_anchor_es="AHS / IHS Guías de Migraña · Seleccionar 1 único triptán de rescate por paciente",
    ),
    SameClassDuplicationRule(
        class_id="oral_antihistamines",
        class_label_es="Antihistamínicos H1 orales (R06A)",
        members_en=frozenset({
            "cetirizine", "levocetirizine", "loratadine", "desloratadine",
            "fexofenadine", "bilastine", "ebastine", "rupatadine", "ketotifen",
            "diphenhydramine", "chlorpheniramine", "dexchlorpheniramine",
            "hydroxyzine", "doxylamine", "promethazine", "cyproheptadine",
            "dimenhydrinate", "meclizine",
        }),
        atc_prefixes=(),
        severity="moderate",
        patient_summary_template=(
            "Estás tomando dos antihistamínicos orales a la vez ({names}). Salvo pauta específica de dermatología en urticaria crónica, duplicarlos aumenta somnolencia, sequedad y riesgo de caídas (especialmente con los de 1.ª generación)."
        ),
        caregiver_action_template=(
            "Revisar antigripales o pastillas para alergia/sueño ({sources}) y confirmar si basta con un único antihistamínico de 2.ª generación no sedante."
        ),
        clinical_detail_template=(
            "Solapamiento de antihistamínicos H1 orales ({names} desde {sources}): priorizar un único agente de 2.ª generación sin sedación ni carga anticolinérgica (ARIA/EAACI)."
        ),
        guideline_anchor_es="ARIA / EAACI Rinitis y Urticaria · Priorizar monoterapia con H1 de 2.ª generación no sedante",
    ),
    SameClassDuplicationRule(
        class_id="maob_inhibitors",
        class_label_es="Inhibidores MAO-B para Parkinson (N04BD)",
        members_en=frozenset({"selegiline", "rasagiline", "safinamide"}),
        atc_prefixes=("N04BD",),
        severity="major",
        patient_summary_template=(
            "Aparecen dos inhibidores MAO-B de Parkinson a la vez ({names}). Está contraindicado juntarlos por riesgo de crisis hipertensiva y síndrome serotoninérgico."
        ),
        caregiver_action_template=(
            "Contactar hoy con neurología para confirmar cuál único inhibidor MAO-B corresponde ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad contraindicada de inhibidores MAO-B ({names} desde {sources}): riesgo de pérdida de selectividad, crisis hipertensiva y toxicidad serotoninérgica."
        ),
        guideline_anchor_es="MDS / EAN Guías de Enfermedad de Parkinson · Contraindicado combinar dos IMAO-B",
    ),
    # v2.31.2 — Cross-ATC-4 & High-Risk Single-Mechanism Duplication Rules
    SameClassDuplicationRule(
        class_id="k_sparing_mras",
        class_label_es="Antagonistas mineralocorticoides / ahorradores de potasio (C03DA / C03DB)",
        members_en=frozenset({"spironolactone", "eplerenone", "finerenone", "amiloride", "triamterene"}),
        atc_prefixes=("C03DA", "C03DB"),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos fármacos ahorradores de potasio ({names}). Juntarlos puede subir el potasio en sangre a niveles peligrosos para el corazón (hiperkalemia grave)."
        ),
        caregiver_action_template=(
            "Confirmar hoy con el médico cuál único agente ahorrador de potasio mantener ({sources}) y realizar control de potasio y función renal."
        ),
        clinical_detail_template=(
            "Duplicidad de bloqueadores de aldosterona / canales ENaC ({names} desde {sources}): riesgo crítico de hiperkalemia grave y arritmias (KDIGO/ESC)."
        ),
        guideline_anchor_es="KDIGO 2024 · ESC IC · Nunca combinar dos antagonistas mineralocorticoides o ahorradores de K+",
    ),
    SameClassDuplicationRule(
        class_id="non_dhp_ccbs",
        class_label_es="Calcioantagonistas no dihidropiridínicos (C08DA / C08DB)",
        members_en=frozenset({"verapamil", "diltiazem"}),
        atc_prefixes=("C08DA", "C08DB"),
        severity="major",
        patient_summary_template=(
            "Aparecen verapamilo y diltiazem a la vez ({names}). Combinarlos frena en exceso el ritmo cardíaco (bradicardia severa, bloqueo AV o bajada brusca de presión)."
        ),
        caregiver_action_template=(
            "Contactar hoy con cardiología/médico para confirmar cuál único fármaco mantener ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad de calcioantagonistas no dihidropiridínicos ({names} desde {sources}): depresión nodal sinoauricular/AV e inotropismo negativo aditivo."
        ),
        guideline_anchor_es="ESC / AHA Cardiología · Usar un único bloqueador de canales de calcio no dihidropiridínico",
        exclude_inns=frozenset({"diltiazem topical"}),
    ),
    SameClassDuplicationRule(
        class_id="p2y12_antiplatelets",
        class_label_es="Antiagregantes inhibidores P2Y12 (B01AC)",
        members_en=frozenset({"clopidogrel", "prasugrel", "ticagrelor"}),
        atc_prefixes=(),
        severity="major",
        patient_summary_template=(
            "¡ALERTA! Aparecen dos antiagregantes de la familia P2Y12 al mismo tiempo ({names}). Nunca deben tomarse juntos por riesgo muy alto de hemorragia grave."
        ),
        caregiver_action_template=(
            "Confirmar HOY mismo con cardiología cuál único inhibidor P2Y12 continuar ({sources}) (si hubo cambio de clopidogrel a ticagrelor/prasugrel, retirar el anterior)."
        ),
        clinical_detail_template=(
            "Duplicidad de inhibidores del receptor P2Y12 ({names} desde {sources}): riesgo crítico de hemorragia mayor sin beneficio antitrombótico adicional (ESC/AHA)."
        ),
        guideline_anchor_es="ESC SCA 2023 · AHA/ACC · En DAPT combinar aspirina + 1 único P2Y12 (jamás 2 P2Y12)",
    ),
    SameClassDuplicationRule(
        class_id="alpha1_blockers",
        class_label_es="Alfabloqueadores adrenérgicos α1 (G04CA / C02CA)",
        members_en=frozenset({"tamsulosin", "alfuzosin", "silodosin", "terazosin", "doxazosin", "prazosin"}),
        atc_prefixes=("G04CA", "C02CA"),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos alfabloqueadores ({names}). Tomarlos juntos multiplica los mareos al levantarte, desmayos (síncope) y caídas."
        ),
        caregiver_action_template=(
            "Confirmar con el médico o urólogo cuál único alfabloqueador mantener ({sources}) y evitar levantarse bruscamente."
        ),
        clinical_detail_template=(
            "Duplicidad de antagonistas adrenérgicos α1 ({names} desde {sources}): vasodilatación redundante con hipotensión ortostática severa y síncope."
        ),
        guideline_anchor_es="EAU / AUA HPB · ESC HTA · Consolidar en un único bloqueador α1",
    ),
    SameClassDuplicationRule(
        class_id="gabapentinoids",
        class_label_es="Gabapentinoides (N02BF)",
        members_en=frozenset({"gabapentin", "pregabalin"}),
        atc_prefixes=("N02BF",),
        severity="major",
        patient_summary_template=(
            "Estás tomando gabapentina y pregabalina a la vez ({names}). Son de la misma familia; combinarlos multiplica somnolencia, mareos, hinchazón y riesgo de depresión respiratoria."
        ),
        caregiver_action_template=(
            "No suspender ambos de golpe; confirmar con el médico cuál único gabapentinoide dejar ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad terapéutica de ligandos α2δ ({names} desde {sources}): sedación severa, ataxia, caídas y riesgo respiratorio sin beneficio clínico probado (FDA SPL / IASP)."
        ),
        guideline_anchor_es="IASP NeuPSIG 2025 · FDA Safety · Elegir un único gabapentinoide ajustado a TFGe",
    ),
    SameClassDuplicationRule(
        class_id="anti_cd20_bcell",
        class_label_es="Anticuerpos monoclonales depletores de células B anti-CD20/CD19",
        members_en=frozenset({"ocrelizumab", "rituximab", "ofatumumab", "obinutuzumab", "inebilizumab"}),
        atc_prefixes=("L01FA",),
        severity="major",
        patient_summary_template=(
            "¡ALERTA! Aparecen dos terapias biológicas depletoras de linfocitos B a la vez ({names}). Confirmar de inmediato con tu especialista por riesgo de infecciones graves."
        ),
        caregiver_action_template=(
            "Conciliar hoy mismo con neurología/hematología/reumatología cuál único biológico está vigente ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad de depleción de células B anti-CD20/CD19 ({names} desde {sources}): inmunosupresión profunda redundante con alto riesgo infeccioso y de hipogammaglobulinemia."
        ),
        guideline_anchor_es="EMA EPAR · FDA SPL · Nunca administrar dos terapias anti-CD20/CD19 de forma simultánea",
    ),
    SameClassDuplicationRule(
        class_id="tca_antidepressants",
        class_label_es="Antidepresivos tricíclicos (N06AA)",
        members_en=frozenset({"amitriptyline", "nortriptyline", "clomipramine", "imipramine", "desipramine", "doxepin", "trimipramine"}),
        atc_prefixes=("N06AA",),
        severity="major",
        patient_summary_template=(
            "Aparecen dos antidepresivos tricíclicos juntos ({names}). Combinarlos suma toxicidad cardíaca (QTc), confusión, caídas y boca seca intensa."
        ),
        caregiver_action_template=(
            "No suspender de golpe; confirmar con el médico cuál único fármaco mantener ({sources})."
        ),
        clinical_detail_template=(
            "Duplicidad de antidepresivos tricíclicos ({names} desde {sources}): cardiotoxicidad aditiva (QRS/QTc), carga anticolinérgica grave y toxicidad serotoninérgica."
        ),
        guideline_anchor_es="NICE / APA / IASP · Mantener un único tricíclico o valorar alternativa de menor carga anticolinérgica",
    ),
    SameClassDuplicationRule(
        class_id="ics_inhalers",
        class_label_es="Corticoides inhalados ICS (R03BA)",
        members_en=frozenset({"beclometasone", "budesonide", "ciclesonide", "fluticasone"}),
        atc_prefixes=("R03BA",),
        severity="major",
        patient_summary_template=(
            "Estás combinando dos corticoides inhalados distintos ({names}), muchas veces por usar un inhalador combinado más otro simple. Duplicarlos eleva candidiasis bucal, disfonía y riesgo de neumonía."
        ),
        caregiver_action_template=(
            "Revisar todos los inhaladores en casa ({sources}) y confirmar con el médico cuál único esquema controlador conservar."
        ),
        clinical_detail_template=(
            "Duplicidad de corticoides inhalados ICS ({names} desde {sources}): toxicidad local y sistémica redundante (supresión adrenal/neumonía). Conciliar inhaladores (GINA/GOLD)."
        ),
        guideline_anchor_es="GINA 2025 · GOLD EPOC · Usar un único corticoide inhalado controlador",
    ),
)


@dataclass(frozen=True)
class FunctionalRedundancyRule:
    """Cross-class functional redundancy rule (v2.32.0: e.g. PPI/P-CAB + H2RA or GLP-1 + DPP-4i)."""

    class_id: str
    class_label_es: str
    group_a_inns: frozenset[str]
    group_b_inns: frozenset[str]
    severity: str
    patient_summary_template: str
    caregiver_action_template: str
    clinical_detail_template: str
    guideline_anchor_es: str


FUNCTIONAL_REDUNDANCY_RULES: tuple[FunctionalRedundancyRule, ...] = (
    FunctionalRedundancyRule(
        class_id="acid_suppression_dual",
        class_label_es="Supresión ácida dual redundante (IBP/P-CAB + Antagonista H2)",
        group_a_inns=frozenset(
            {
                "omeprazole", "esomeprazole", "pantoprazole", "rabeprazole",
                "lansoprazole", "dexlansoprazole", "ilaprazole",
                "vonoprazan", "fexuprazan", "tegoprazan",
            }
        ),
        group_b_inns=frozenset({"famotidine", "cimetidine", "nizatidine", "ranitidine"}),
        severity="moderate",
        patient_summary_template=(
            "Tomas dos protectores gástricos con efecto superpuesto ({names}). Salvo indicación puntual nocturna "
            "por reflujo refractario, mantener ambos suele ser redundante y añade interacciones o carga renal innecesarias."
        ),
        caregiver_action_template=(
            "Revisar en consulta si basta con conservar un único protector gástrico ({sources}) y confirmar cuál es más compatible con el resto de la receta."
        ),
        clinical_detail_template=(
            "Redundancia funcional de supresión ácida ({names} desde {sources}, A02BC + A02BA): "
            "salvo pauta documentada de escape ácido nocturno refractario, la coadministración crónica duplica el eje "
            "antisecretor y suma riesgo de fenoconversión CYP2C19/pH (IBP) o acumulación renal (H2). Guía AGA/ACG Deprescripción."
        ),
        guideline_anchor_es="Guía AGA 2022 / ACG ERGE · Evitar supresión ácida dual rutinaria; conservar el agente más compatible",
    ),
    FunctionalRedundancyRule(
        class_id="incretin_axis_dual",
        class_label_es="Eje incretina dual redundante (Agonista GLP-1/GIP + iDPP-4)",
        group_a_inns=frozenset(
            {"semaglutide", "liraglutide", "dulaglutide", "exenatide", "lixisenatide", "tirzepatide"}
        ),
        group_b_inns=frozenset(
            {"sitagliptin", "linagliptin", "vildagliptin", "saxagliptin", "alogliptin", "teneligliptin"}
        ),
        severity="major",
        patient_summary_template=(
            "Aparecen juntos dos medicamentos para la diabetes del mismo eje hormonal incretina ({names}). "
            "Las guías ADA desaconsejan combinarlos porque no añaden beneficio glucémico y suman efectos adversos."
        ),
        caregiver_action_template=(
            "Consultar con el médico para suspender el inhibidor DPP-4 al mantener el agonista GLP-1/GIP ({sources})."
        ),
        clinical_detail_template=(
            "Redundancia funcional de eje incretina ({names} desde {sources}, GLP-1/GIP-RA + iDPP-4): "
            "sin beneficio glucémico adicional y con mayor riesgo digestivo/pancreático. ADA Standards of Care 2026 contraindica su combinación."
        ),
        guideline_anchor_es="ADA Standards of Care 2026 · Nunca combinar agonista GLP-1/GIP con inhibidor DPP-4",
    ),
)


from app.data.country_health_systems import get_country_formulary_short

# Line-code score weights (structured — replaces fragile ES substring match)
_LINE_CODE_SCORE_WEIGHT: dict[str, int] = {
    "first_line": 10,
    "first_line_comorbidity": 8,
    "second_line": 2,
    "third_line_special": 0,
    "rescue_symptomatic": 0,
    "avoid_caution": -20,
    "no_guideline_match": 0,
}


@dataclass(frozen=True)
class DrugComparativeProfile:
    mechanism_es: str
    guideline_edge_es: str
    public_formulary_tier: str  # "universal" | "wide" | "restricted"
    renal_advantage: bool = False
    renal_caution_severe: bool = False
    high_intensity_statin: bool = False
    no_cyp3a4: bool = False
    no_cyp2c19: bool = False
    low_acb_elderly_edge: bool = False
    extra_pros_es: tuple[str, ...] = ()
    extra_cons_es: tuple[str, ...] = ()


# High-resolution clinical differentiation facts (Clean-Room FDA SPL / EMA EPAR / ESC / AHA / KDIGO / ADA / ARIA)
_DRUG_COMPARATIVE_PROFILES: dict[str, DrugComparativeProfile] = {
    # --- ACID SUPPRESSION COMPARATIVE PROFILES (v2.32.0: Famotidine & Lansoprazole for dual-acid reconciliation) ---
    "famotidine": DrugComparativeProfile(
        mechanism_es="Antagonista selectivo de receptores H2 (A02BA · sin inhibición CYP2C19)",
        guideline_edge_es="Alternativa preferida para desescalar IBP o evitar choques CYP2C19/pH extremo (requiere ajuste renal si TFGe <50 mL/min).",
        public_formulary_tier="universal",
        renal_caution_severe=True,
        no_cyp3a4=True,
        no_cyp2c19=True,
        extra_pros_es=("Cero inhibición CYP2C19 (seguro con clopidogrel/amitriptilina)", "Menor impacto sostenido en pH gástrico que IBP/P-CAB"),
        extra_cons_es=("Ajustar dosis en ERC moderada-grave (TFGe <50 mL/min)",),
    ),
    "lansoprazole": DrugComparativeProfile(
        mechanism_es="Inhibidor de bomba de protones clásico (A02BC · CYP2C19/CYP3A4)",
        guideline_edge_es="IBP de amplia disponibilidad; reevaluar necesidad crónica (AGA/ACG) y evitar con MMF o clopidogrel sin alternativa.",
        public_formulary_tier="universal",
        renal_advantage=True,
    ),
    # --- STATINS ---
    "atorvastatin": DrugComparativeProfile(
        mechanism_es="Estatina lipofílica de alta intensidad (vía CYP3A4)",
        guideline_edge_es="1.ª línea de alta intensidad (40–80 mg) en ESC/EAS 2025 y AHA/ACC; preferida en ERC avanzada porque no requiere ajuste renal.",
        public_formulary_tier="universal",
        renal_advantage=True,
        high_intensity_statin=True,
        extra_pros_es=("Sin ajuste de dosis en enfermedad renal crónica (ventaja en ERC moderada/grave)", "Alta intensidad disponible (40–80 mg) y genérico universal en red pública"),
        extra_cons_es=("Metabolismo dependiente de CYP3A4 (más sensible a inhibidores como claritromicina, itraconazol o diltiazem)",),
    ),
    "rosuvastatin": DrugComparativeProfile(
        mechanism_es="Estatina hidrofílica de alta intensidad (sin dependencia CYP3A4 · vía OATP1B1/BCRP)",
        guideline_edge_es="1.ª línea de alta intensidad (20–40 mg) en ESC/EAS 2025 y AHA/ACC; máxima potencia por mg sobre LDL y perfil limpio frente a inhibidores CYP3A4.",
        public_formulary_tier="wide",
        renal_caution_severe=True,
        high_intensity_statin=True,
        no_cyp3a4=True,
        extra_pros_es=("NO depende de CYP3A4 (perfil más limpio en polimedicados con inhibidores CYP3A4)", "Máxima reducción porcentual de LDL-C por mg (10–40 mg)"),
        extra_cons_es=("En ERC grave (TFGe <30) el tope baja a 10 mg/día; iniciar con 5 mg en ascendencia asiática/variante ABCG2",),
    ),
    "simvastatin": DrugComparativeProfile(
        mechanism_es="Estatina lipofílica de intensidad moderada (muy sensible a CYP3A4 y SLCO1B1)",
        guideline_edge_es="Intensidad moderada (20–40 mg); desplazada a 2.ª opción en ESC/EAS y AHA/ACC por mayor tasa de interacciones CYP3A4 y miopatía SLCO1B1.",
        public_formulary_tier="universal",
        extra_pros_es=("Genérico universal de muy bajo costo",),
        extra_cons_es=("Alto riesgo de interacciones CYP3A4 (amlodipino tope 20 mg, macrólidos/azoles contraindicados) y miopatía SLCO1B1", "No alcanza alta intensidad de reducción de LDL"),
    ),
    "pravastatin": DrugComparativeProfile(
        mechanism_es="Estatina hidrofílica de intensidad moderada-baja (sin metabolismo CYP450)",
        guideline_edge_es="Alternativa limpia en polimedicación compleja o intolerancia muscular; menor potencia reductora de LDL que atorvastatina/rosuvastatina.",
        public_formulary_tier="wide",
        no_cyp3a4=True,
        extra_pros_es=("Cero dependencia CYP450 (mínimas interacciones farmacocinéticas)",),
        extra_cons_es=("Potencia reductora de LDL moderada-baja (insuficiente sola en muy alto riesgo CV)",),
    ),
    "pitavastatin": DrugComparativeProfile(
        mechanism_es="Estatina de intensidad moderada con mínimo metabolismo CYP (glucuronidación)",
        guideline_edge_es="Alternativa en polimedicados o VIH (estudio REPRIEVE); disponibilidad pública más limitada que atorvastatina/rosuvastatina.",
        public_formulary_tier="restricted",
        no_cyp3a4=True,
        extra_pros_es=("Mínima interacción CYP y perfil neutro sobre glucemia",),
        extra_cons_es=("Menor cobertura pública/genérica y potencia moderada frente a alta intensidad",),
    ),
    "fluvastatin": DrugComparativeProfile(
        mechanism_es="Estatina de intensidad baja-moderada (vía CYP2C9/SLCO1B1)",
        guideline_edge_es="Alternativa en intolerancia a otras estatinas; menor eficacia LDL y menor disponibilidad pública.",
        public_formulary_tier="restricted",
        no_cyp3a4=True,
        extra_cons_es=("Potencia LDL baja-moderada y menor disponibilidad en red pública",),
    ),
    # --- PPIs / P-CABs ---
    "pantoprazole": DrugComparativeProfile(
        mechanism_es="IBP de mínima inhibición CYP2C19",
        guideline_edge_es="IBP preferente junto a clopidogrel (FDA / ESC / CPIC) y con amplio respaldo en polimedicados.",
        public_formulary_tier="universal",
        no_cyp2c19=True,
        extra_pros_es=("Mínima inhibición de CYP2C19 (compatible con clopidogrel)", "Genérico accesible en red pública"),
    ),
    "rabeprazole": DrugComparativeProfile(
        mechanism_es="IBP con aclaramiento mayoritariamente no enzimático",
        guideline_edge_es="Alternativa limpia en polimedicados y usuarios de clopidogrel (menor variabilidad CYP2C19).",
        public_formulary_tier="wide",
        no_cyp2c19=True,
        extra_pros_es=("Mínima dependencia de CYP2C19",),
        extra_cons_es=("Disponibilidad en formularios públicos más variable que omeprazol/pantoprazol",),
    ),
    "omeprazole": DrugComparativeProfile(
        mechanism_es="IBP con inhibición significativa de CYP2C19",
        guideline_edge_es="IBP de referencia universal en formularios públicos cuando NO hay clopidogrel ni sustratos CYP2C19 críticos.",
        public_formulary_tier="universal",
        extra_pros_es=("Máxima disponibilidad y menor costo en todos los formularios públicos",),
        extra_cons_es=("Inhibe CYP2C19 (evitar con clopidogrel y revisar citalopram/diazepam)",),
    ),
    "esomeprazole": DrugComparativeProfile(
        mechanism_es="IBP (S-isómero) con inhibición significativa de CYP2C19",
        guideline_edge_es="Alta potencia antisecretora en ERGE erosiva, pero comparte el bloqueo CYP2C19 de omeprazol.",
        public_formulary_tier="wide",
        extra_cons_es=("Inhibe CYP2C19 (evitar con clopidogrel)",),
    ),
    "fexuprazan": DrugComparativeProfile(
        mechanism_es="Bloqueador ácido competitivo de potasio (P-CAB · sin inhibición CYP2C19, vía CYP3A4)",
        guideline_edge_es="Inicio rápido sin depender de ayunas ni CYP2C19; menor cobertura pública y vigilar inhibidores CYP3A4.",
        public_formulary_tier="restricted",
        no_cyp2c19=True,
        extra_pros_es=("Sin bloqueo CYP2C19 y sin depender estrictamente del ayuno",),
        extra_cons_es=("Disponibilidad privada/reciente (menor cobertura en formulario público)",),
    ),
    # --- ARBs / ACEi ---
    "losartan": DrugComparativeProfile(
        mechanism_es="ARA-II (efecto uricosúrico leve · vía CYP2C9)",
        guideline_edge_es="1.ª línea universal en HTA (ESC 2024 / guías LATAM); ventaja adicional en hiperuricemia/gota.",
        public_formulary_tier="universal",
        extra_pros_es=("Genérico universal de primera línea en red pública", "Efecto uricosúrico favorable si hay gota"),
    ),
    "valsartan": DrugComparativeProfile(
        mechanism_es="ARA-II con evidencia específica en insuficiencia cardíaca y post-IAM",
        guideline_edge_es="1.ª línea en HTA y alternativa consolidada en IC-FEr/post-infarto.",
        public_formulary_tier="wide",
        extra_pros_es=("Mínimo metabolismo CYP y respaldo en IC / post-IAM",),
    ),
    "telmisartan": DrugComparativeProfile(
        mechanism_es="ARA-II de vida media larga (24 h reales · eliminación biliar)",
        guideline_edge_es="Cobertura antihipertensiva sostenida de 24 h con respaldo CV (ONTARGET).",
        public_formulary_tier="wide",
        renal_advantage=True,
        extra_pros_es=("Cobertura real de 24 horas y mínima eliminación renal",),
    ),
    "enalapril": DrugComparativeProfile(
        mechanism_es="IECA de referencia universal (evidencia en HTA, IC-FEr y nefropatía)",
        guideline_edge_es="1.ª línea universal en HTA, IC-FEr y ERC proteinúrica (ESC 2024 / KDIGO 2024).",
        public_formulary_tier="universal",
        extra_pros_es=("Máxima disponibilidad pública y amplia evidencia en IC y nefropatía",),
        extra_cons_es=("Puede producir tos seca (10–15%) o angioedema (preferir ARA-II si hubo tos/angioedema)",),
    ),
    # --- SSRIs ---
    "sertraline": DrugComparativeProfile(
        mechanism_es="ISRS de perfil limpio (bajo impacto CYP2D6 y QTc · ACB 0)",
        guideline_edge_es="ISRS de referencia en polimedicados, adultos mayores y enfermedad cardiovascular.",
        public_formulary_tier="universal",
        low_acb_elderly_edge=True,
        extra_pros_es=("Perfil más limpio en interacciones CYP2D6, QTc y carga anticolinérgica (ACB 0)", "Genérico universal en red pública"),
    ),
    "escitalopram": DrugComparativeProfile(
        mechanism_es="ISRS altamente selectivo (bajo CYP2D6 · vigilar QTc >10 mg en ≥60 años)",
        guideline_edge_es="1.ª línea en depresión y ansiedad con alta tolerabilidad; vigilar QTc si hay otros fármacos QT o ≥60 años.",
        public_formulary_tier="wide",
        extra_pros_es=("Baja inhibición de CYP2D6 y buena tolerabilidad general",),
        extra_cons_es=("Prolongación QTc dosis-dependiente (tope 10 mg/día en ≥60 años)",),
    ),
    "paroxetine": DrugComparativeProfile(
        mechanism_es="ISRS inhibidor potente CYP2D6 con carga anticolinérgica alta (ACB 3)",
        guideline_edge_es="Evitar como primera elección en mayores de 65 años y polimedicados por ACB 3, bloqueo CYP2D6 y síndrome de discontinuación.",
        public_formulary_tier="universal",
        extra_cons_es=("Alta carga anticolinérgica (ACB 3: riesgo cognitivo/caídas en mayores)", "Inhibidor potente CYP2D6 y retirada más difícil"),
    ),
    "fluoxetine": DrugComparativeProfile(
        mechanism_es="ISRS inhibidor potente CYP2D6 con semivida muy prolongada (semanas)",
        guideline_edge_es="Amplia disponibilidad pública, pero múltiples interacciones CYP2D6 y persistencia prolongada tras suspender.",
        public_formulary_tier="universal",
        extra_cons_es=("Inhibición potente y prolongada de CYP2D6 (hasta 5 semanas tras suspensión)",),
    ),
    # --- BETA BLOCKERS ---
    "bisoprolol": DrugComparativeProfile(
        mechanism_es="Betabloqueador beta-1 selectivo (eliminación balanceada renal/hepática · sin CYP2D6 mayor)",
        guideline_edge_es="1.ª línea en IC-FEr, cardiopatía isquémica y control de FA con 1 toma diaria.",
        public_formulary_tier="universal",
        extra_pros_es=("1 toma diaria, alta selectividad beta-1 y menor dependencia CYP2D6 que metoprolol",),
    ),
    "carvedilol": DrugComparativeProfile(
        mechanism_es="Betabloqueador no selectivo + bloqueo alfa-1 vasodilatador",
        guideline_edge_es="1.ª línea en IC-FEr e hipertensión portal; precaución en asma/EPOC.",
        public_formulary_tier="universal",
        extra_pros_es=("Evidencia robusta en insuficiencia cardíaca e hipertensión portal",),
        extra_cons_es=("Dos tomas diarias (IR) y precaución en asma por bloqueo beta-2",),
    ),
    "metoprolol": DrugComparativeProfile(
        mechanism_es="Betabloqueador beta-1 selectivo (sustrato sensible CYP2D6)",
        guideline_edge_es="1.ª línea en cardiopatía isquémica e IC-FEr (succinato LP); sujeto a variabilidad CYP2D6.",
        public_formulary_tier="universal",
        extra_cons_es=("Dependiente de CYP2D6 (acumulación con fluoxetina/paroxetina/bupropión)",),
    ),
    # --- ANTICOAGULANTS ---
    "apixaban": DrugComparativeProfile(
        mechanism_es="ACOD inhibidor directo Factor Xa (menor eliminación renal ~27%)",
        guideline_edge_es="ACOD de referencia (ESC/EHRA) por menor sangrado GI y mejor perfil en función renal moderada.",
        public_formulary_tier="wide",
        renal_advantage=True,
        extra_pros_es=("Menor dependencia renal (~27%) y menor tasa de sangrado GI que rivaroxabán/dabigatrán",),
    ),
    "rivaroxaban": DrugComparativeProfile(
        mechanism_es="ACOD inhibidor directo Factor Xa (1 toma/día con comida en 15–20 mg)",
        guideline_edge_es="1 toma diaria (facilita adherencia); mayor sangrado GI en adultos mayores.",
        public_formulary_tier="wide",
        extra_pros_es=("Una sola toma diaria (15–20 mg con comida)",),
        extra_cons_es=("Mayor tasa relativa de sangrado digestivo en mayores de 75 años",),
    ),
    "warfarin": DrugComparativeProfile(
        mechanism_es="Antagonista de vitamina K (requiere control periódico de INR)",
        guideline_edge_es="Obligatoria en prótesis valvulares mecánicas y estenosis mitral moderada-grave; en FA no valvular las guías priorizan ACOD salvo limitación de acceso.",
        public_formulary_tier="universal",
        extra_pros_es=("Indicación obligatoria en válvulas mecánicas y máxima disponibilidad pública",),
        extra_cons_es=("Múltiples interacciones CYP2C9/dieta y exigencia de controles periódicos de INR",),
    ),
    # --- v2.31.2 Comparative Profiles for Expanded Duplication Rules (Gate 7B Parity) ---
    "spironolactone": DrugComparativeProfile(
        mechanism_es="Antagonista mineralocorticoide esteroideo (C03DA)",
        guideline_edge_es="1.ª línea en HFrEF, cirrosis con ascitis e HTA resistente (ESC/AHA); vigilar K+ y TFGe.",
        public_formulary_tier="universal",
        renal_caution_severe=True,
        extra_pros_es=("Evidencia robusta de mortalidad en IC y amplia disponibilidad pública",),
        extra_cons_es=("Riesgo de hiperkalemia y ginecomastia (preferir eplerenona si aparece intolerancia endocrina)",),
    ),
    "eplerenone": DrugComparativeProfile(
        mechanism_es="Antagonista mineralocorticoide selectivo (sustrato CYP3A4)",
        guideline_edge_es="Alternativa en IC post-IAM o intolerancia endocrina a espironolactona; evitar inhibidores potentes CYP3A4.",
        public_formulary_tier="wide",
        renal_caution_severe=True,
        extra_pros_es=("Sin ginecomastia ni efectos antiandrogénicos",),
        extra_cons_es=("Metabolismo CYP3A4 (interacciones con inhibidores fuertes) y riesgo de hiperkalemia",),
    ),
    "diltiazem": DrugComparativeProfile(
        mechanism_es="Calcioantagonista no dihidropiridínico (inhibidor moderado CYP3A4/P-gp)",
        guideline_edge_es="Control de frecuencia en FA y angina; evitar con betabloqueadores en riesgo de bloqueo AV o en HFrEF.",
        public_formulary_tier="universal",
        extra_cons_es=("Inhibe CYP3A4/P-gp (eleva estatinas, ACOD, tacrolimus) y puede causar bradicardia",),
    ),
    "verapamil": DrugComparativeProfile(
        mechanism_es="Calcioantagonista no dihidropiridínico (inhibidor moderado CYP3A4 y potente P-gp)",
        guideline_edge_es="Control de frecuencia en TSV/FA y profilaxis de cefalea en racimos; mayor efecto inotrópico negativo y estreñimiento.",
        public_formulary_tier="universal",
        extra_cons_es=("Inhibición fuerte de P-gp (eleva digoxina/dabigatrán) y estreñimiento frecuente",),
    ),
    "clopidogrel": DrugComparativeProfile(
        mechanism_es="Inhibidor P2Y12 profármaco (requiere bioactivación CYP2C19)",
        guideline_edge_es="Referencia en prevención secundaria crónica y pacientes de mayor riesgo hemorrágico; verificar fenotipo CYP2C19 y evitar omeprazol/esomeprazol.",
        public_formulary_tier="universal",
        extra_pros_es=("Menor tasa de sangrado mayor que prasugrel/ticagrelor y genérico universal",),
        extra_cons_es=("Pérdida de eficacia en metabolizadores pobres CYP2C19 o junto a omeprazol/esomeprazol",),
    ),
    "ticagrelor": DrugComparativeProfile(
        mechanism_es="Inhibidor P2Y12 directo reversible (independiente de CYP2C19 · sustrato CYP3A4)",
        guideline_edge_es="1.ª línea en SCA (ESC 2023) y alternativa en pérdida de función CYP2C19 (CPIC); evitar inhibidores potentes CYP3A4.",
        public_formulary_tier="wide",
        no_cyp2c19=True,
        extra_pros_es=("No depende de bioactivación CYP2C19",),
        extra_cons_es=("Mayor riesgo de sangrado y disnea benigna; pauta cada 12 h",),
    ),
    "tamsulosin": DrugComparativeProfile(
        mechanism_es="Alfabloqueador α1A uroselectivo (HPB)",
        guideline_edge_es="1.ª línea en síntomas prostáticos (EAU/AUA) por menor hipotensión ortostática que doxazosina/terazosina.",
        public_formulary_tier="universal",
        extra_pros_es=("Menor riesgo de hipotensión ortostática y caídas en mayores",),
    ),
    "doxazosin": DrugComparativeProfile(
        mechanism_es="Alfabloqueador α1 no uroselectivo (HTA resistente / HPB)",
        guideline_edge_es="Útil cuando coexiste HTA resistente y HPB; mayor riesgo de síncope de primera dosis e hipotensión ortostática.",
        public_formulary_tier="universal",
        extra_cons_es=("Mayor riesgo de hipotensión ortostática y caídas (criterios Beers en ≥65 años)",),
    ),
    "gabapentin": DrugComparativeProfile(
        mechanism_es="Ligando α2δ de canales de calcio (eliminación 100 % renal, sin CYP)",
        guideline_edge_es="1.ª línea en dolor neuropático (IASP NeuPSIG); requiere ajuste renal según TFGe y titulación gradual.",
        public_formulary_tier="universal",
        no_cyp3a4=True,
        no_cyp2c19=True,
        extra_pros_es=("Sin interacciones metabólicas CYP450 y amplio acceso público",),
        extra_cons_es=("Acumulación en ERC y riesgo de sedación/caídas (especialmente con opioides)",),
    ),
    "pregabalin": DrugComparativeProfile(
        mechanism_es="Ligando α2δ de absorción lineal (eliminación renal, sin CYP)",
        guideline_edge_es="1.ª línea en dolor neuropático y ansiedad generalizada; ajustar según TFGe.",
        public_formulary_tier="universal",
        no_cyp3a4=True,
        no_cyp2c19=True,
        extra_pros_es=("Farmacocinética lineal (pauta c/12 h) y cero interacciones CYP450",),
        extra_cons_es=("Requiere ajuste renal estricto y precaución con opioides/benzodiacepinas",),
    ),
    "ocrelizumab": DrugComparativeProfile(
        mechanism_es="Anticuerpo monoclonal humanizado anti-CD20 (infusión c/6 meses)",
        guideline_edge_es="Terapia de alta eficacia en esclerosis múltiple (EMR/EMPP); no combinar con otro anti-CD20 ni inmunosupresores sistémicos redundantes.",
        public_formulary_tier="restricted",
        no_cyp3a4=True,
        no_cyp2c19=True,
    ),
    "rituximab": DrugComparativeProfile(
        mechanism_es="Anticuerpo monoclonal quimérico anti-CD20 (hematología / autoinmune)",
        guideline_edge_es="Referencia en linfomas B, vasculitis ANCA y AR refractaria; confirmar ausencia de duplicidad anti-CD20.",
        public_formulary_tier="wide",
        no_cyp3a4=True,
        no_cyp2c19=True,
    ),
    "nortriptyline": DrugComparativeProfile(
        mechanism_es="Antidepresivo tricíclico amina secundaria (menor carga anticolinérgica que amitriptilina)",
        guideline_edge_es="Preferible frente a amitriptilina si se requiere un tricíclico en dolor neuropático (menor sedación e hipotensión ortostática).",
        public_formulary_tier="wide",
    ),
    "amitriptyline": DrugComparativeProfile(
        mechanism_es="Antidepresivo tricíclico amina terciaria (alta carga anticolinérgica ACB=3 · CYP2C19/2D6)",
        guideline_edge_es="Evitar en ≥65 años por criterios Beers/STOPP; considerar nortriptilina, duloxetina o gabapentinoide según indicación.",
        public_formulary_tier="universal",
        extra_cons_es=("Alta carga anticolinérgica (ACB=3), QTc y variabilidad PGx CYP2C19/CYP2D6",),
    ),
    "budesonide": DrugComparativeProfile(
        mechanism_es="Corticoide inhalado (ICS · sustrato CYP3A4)",
        guideline_edge_es="1.ª línea en asma (GINA 2025 terapia MART con formoterol); evitar duplicidad con otro ICS.",
        public_formulary_tier="universal",
    ),
    "beclometasone": DrugComparativeProfile(
        mechanism_es="Corticoide inhalado (ICS con menor dependencia CYP3A4)",
        guideline_edge_es="1.ª línea en asma/EPOC y preferido frente a fluticasona/budesonida junto a inhibidores potentes CYP3A4 (ritonavir/cobicistat).",
        public_formulary_tier="universal",
        no_cyp3a4=True,
    ),
}


def _hydrate_comparative_profile_packs() -> None:
    from app.data.guideline_registry import apply_packs_to_comparative_profiles

    apply_packs_to_comparative_profiles(_DRUG_COMPARATIVE_PROFILES, DrugComparativeProfile)


_hydrate_comparative_profile_packs()


def detect_same_class_duplications(resolved: list[NormalizedDrug]) -> list[DuplicateIngredientAlert]:
    """Detect all same-class therapeutic duplications across the 20 clinical rules (excluding paused drugs)."""
    alerts: list[DuplicateIngredientAlert] = []
    active = [d for d in resolved if d.resolved and not d.is_paused_by_md]

    for rule in SAME_CLASS_DUPLICATION_RULES:
        hits: list[NormalizedDrug] = []
        seen_inns: set[str] = set()
        for d in active:
            if d.inn_en in rule.exclude_inns or d.inn_en in seen_inns:
                continue
            atc = (d.atc_code or "").upper()
            in_members = d.inn_en in rule.members_en
            in_atc = bool(rule.atc_prefixes) and any(atc.startswith(pref) for pref in rule.atc_prefixes)
            if in_members or in_atc:
                # Guard: exclude topical/ophthalmic formulations from systemic class alerts (e.g. diclofenac gel vs ibuprofen)
                low_es = d.inn_es.lower()
                if any(tok in low_es for tok in ("tópico", "tópica", "oftálmic", "colirio", "ótico", "ótica")):
                    continue
                seen_inns.add(d.inn_en)
                hits.append(d)

        if len(hits) >= 2:
            sources = list(dict.fromkeys(d.source_combo_brand or d.input_query for d in hits))
            names_joined = " + ".join(d.inn_es.split(" (")[0].strip() for d in hits)
            sources_joined = " + ".join(sources)
            alerts.append(
                DuplicateIngredientAlert(
                    inn_en=hits[0].inn_en,
                    inn_es=f"{rule.class_label_es.split(' (')[0]} ({names_joined})",
                    source_inputs=sources,
                    severity=rule.severity,  # type: ignore[arg-type]
                    duplication_kind="same_class",
                    class_id=rule.class_id,
                    class_label_es=rule.class_label_es,
                    involved_inns_en=[d.inn_en for d in hits],
                    involved_inns_es=[d.inn_es.split(" (")[0].strip() for d in hits],
                    title_es=f"Duplicidad terapéutica ({rule.class_label_es.split(' (')[0]}): {names_joined}",
                    patient_summary_es=rule.patient_summary_template.format(names=names_joined, sources=sources_joined),
                    caregiver_action_es=rule.caregiver_action_template.format(names=names_joined, sources=sources_joined),
                    clinical_detail_es=rule.clinical_detail_template.format(names=names_joined, sources=sources_joined),
                )
            )

    # Cross-class functional redundancy detection (v2.32.0: e.g. Omeprazole + Famotidine, GLP-1 + DPP-4i)
    for frule in FUNCTIONAL_REDUNDANCY_RULES:
        hits_a = [d for d in active if d.inn_en in frule.group_a_inns]
        hits_b = [d for d in active if d.inn_en in frule.group_b_inns]
        if hits_a and hits_b:
            combined_hits: list[NormalizedDrug] = []
            seen_f: set[str] = set()
            for d in hits_a + hits_b:
                if d.inn_en not in seen_f:
                    seen_f.add(d.inn_en)
                    combined_hits.append(d)
            sources = list(dict.fromkeys(d.source_combo_brand or d.input_query for d in combined_hits))
            names_joined = " + ".join(d.inn_es.split(" (")[0].strip() for d in combined_hits)
            sources_joined = " + ".join(sources)
            alerts.append(
                DuplicateIngredientAlert(
                    inn_en=combined_hits[0].inn_en,
                    inn_es=f"{frule.class_label_es.split(' (')[0]} ({names_joined})",
                    source_inputs=sources,
                    severity=frule.severity,  # type: ignore[arg-type]
                    duplication_kind="same_class",
                    class_id=frule.class_id,
                    class_label_es=frule.class_label_es,
                    involved_inns_en=[d.inn_en for d in combined_hits],
                    involved_inns_es=[d.inn_es.split(" (")[0].strip() for d in combined_hits],
                    title_es=f"Redundancia funcional ({frule.class_label_es.split(' (')[0]}): {names_joined}",
                    patient_summary_es=frule.patient_summary_template.format(names=names_joined, sources=sources_joined),
                    caregiver_action_es=frule.caregiver_action_template.format(names=names_joined, sources=sources_joined),
                    clinical_detail_es=frule.clinical_detail_template.format(names=names_joined, sources=sources_joined),
                )
            )
    return alerts


def _local_formulary_text(inn_en: str, country_ctx: CountryContext, local_delta_note: str | None) -> tuple[str, bool]:
    prof = _DRUG_COMPARATIVE_PROFILES.get(inn_en)
    country_lbl = get_country_formulary_short(country_ctx.iso2, country_ctx.country_name_es)
    if prof is None:
        return (
            f"Verificar cobertura en {country_lbl}",
            True,
        )
    if prof.public_formulary_tier == "universal":
        return (f"Alta disponibilidad · {country_lbl}", True)
    if prof.public_formulary_tier == "wide":
        extra = f" ({local_delta_note})" if local_delta_note and len(local_delta_note) < 60 else ""
        return (f"Genérico disponible · {country_lbl}{extra}", True)
    return (f"Disponibilidad variable / menor cobertura pública en {country_ctx.country_name_es}", False)


def enrich_duplicate_alerts_head_to_head(
    *,
    duplicate_alerts: list[DuplicateIngredientAlert],
    active_drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    drug_summaries: list[DrugVigilanceSummary],
    allergy_alerts: list[AllergyAlert],
    posology_references: list[DrugPosologyReference],
    clinical_guidelines: list[ClinicalGuidelineRef],
    drug_guideline_matches: list[DrugGuidelineMatchItem],
    profile: PatientProfileInput,
    country_ctx: CountryContext,
) -> None:
    """Populate `head_to_head_candidates` and `resolution_summary_es` on every same-class duplication alert."""
    if not duplicate_alerts:
        return

    drug_by_en = {d.inn_en: d for d in active_drugs}
    summary_by_en = {ds.drug.inn_en: ds for ds in drug_summaries}
    pos_by_en = {r.inn_en.lower(): r for r in posology_references}
    allergy_by_en = {a.drug_inn_en.lower(): a for a in allergy_alerts}
    rule_by_id: dict[str, SameClassDuplicationRule | FunctionalRedundancyRule] = {
        r.class_id: r for r in SAME_CLASS_DUPLICATION_RULES
    }
    for fr in FUNCTIONAL_REDUNDANCY_RULES:
        rule_by_id[fr.class_id] = fr

    # Index guideline matches per drug
    gmatch_by_en: dict[str, list[DrugGuidelineMatchItem]] = {}
    for gm in drug_guideline_matches:
        gmatch_by_en.setdefault(gm.drug_inn_en.lower(), []).append(gm)

    guide_by_id = {g.guideline_id: g for g in clinical_guidelines}

    for dup in duplicate_alerts:
        if dup.duplication_kind != "same_class" or len(dup.involved_inns_en) < 2:
            if not dup.involved_inns_en:
                dup.involved_inns_en = [dup.inn_en]
                dup.involved_inns_es = [dup.inn_es]
            if not dup.resolution_summary_es:
                dup.resolution_summary_es = (
                    f"Mismo principio activo ({dup.inn_es}) desde fuentes distintas ({' + '.join(dup.source_inputs)}): "
                    "dejar una sola presentación en el pastillero para evitar sobredosis involuntaria."
                )
            continue

        dup_set = set(dup.involved_inns_en)
        rule = rule_by_id.get(dup.class_id or "")
        candidates: list[DuplicateResolutionCandidate] = []

        for inn_en in dup.involved_inns_en:
            drug = drug_by_en.get(inn_en)
            if not drug:
                continue
            inn_es = drug.inn_es.split(" (")[0].strip()
            prof = _DRUG_COMPARATIVE_PROFILES.get(inn_en)
            pos_ref = pos_by_en.get(inn_en)
            allergy = allergy_by_en.get(inn_en)
            summary = summary_by_en.get(inn_en)
            gmatches = gmatch_by_en.get(inn_en, [])

            score = 100
            pros: list[str] = []
            cons: list[str] = []

            # 1. Live DDI clashes with the REST of the regimen (excluding sibling duplicate!)
            bystander_ddis = [
                inter
                for inter in interactions
                if inn_en in inter.involved_drugs_en
                and not (set(inter.involved_drugs_en) <= dup_set)
            ]
            major_ddis = [i for i in bystander_ddis if i.severity == "major"]
            mod_ddis = [i for i in bystander_ddis if i.severity == "moderate"]

            if major_ddis:
                score -= 35 * len(major_ddis)
                partners = ", ".join(
                    dict.fromkeys(
                        (i.drug_b_es if i.drug_a_en == inn_en else i.drug_a_es).split(" (")[0]
                        for i in major_ddis
                    )
                )
                ddi_summary = f"{len(major_ddis)} cruce(s) MAYOR con: {partners}"
                cons.append(f"Choque mayor con {partners} en este esquema")
            elif mod_ddis:
                score -= 12 * len(mod_ddis)
                partners = ", ".join(
                    dict.fromkeys(
                        (i.drug_b_es if i.drug_a_en == inn_en else i.drug_a_es).split(" (")[0]
                        for i in mod_ddis
                    )
                )
                ddi_summary = f"{len(mod_ddis)} cruce(s) moderado(s) con: {partners}"
                cons.append(f"Interacción moderada con {partners}")
            else:
                score += 12
                ddi_summary = "Sin cruces relevantes con el resto del esquema"
                pros.append("Sin interacciones detectadas con el resto de medicamentos del paciente")

            # 2. Allergy / Profile Contraindication / Organ Fit / Age / ACB / QTc
            is_avoid = False
            renal_hep_notes: list[str] = []
            if allergy and allergy.severity == "major":
                score -= 80
                is_avoid = True
                cons.append(f"Alerta de alergia registrada ({allergy.label_es})")
            if pos_ref and pos_ref.is_contraindicated_in_profile:
                score -= 70
                is_avoid = True
                cons.append(pos_ref.contraindication_reason_es or "Contraindicado/evitar en este perfil clínico")

            renal_caps = [
                c for c in (pos_ref.cap_breakdown if pos_ref else []) if c.source_kind == "renal"
            ]
            hepatic_caps = [
                c for c in (pos_ref.cap_breakdown if pos_ref else []) if c.source_kind == "hepatic"
            ]
            contra_reason_l = (pos_ref.contraindication_reason_es or "").lower() if pos_ref else ""

            if profile.renal_status in ("moderate_ckd", "severe_ckd"):
                if prof and prof.renal_advantage:
                    score += 18 if profile.renal_status == "severe_ckd" else 10
                    pros.append("Ventaja en función renal reducida (sin ajuste renal crítico)")
                    renal_hep_notes.append("Sin ajuste renal requerido")
                elif pos_ref and pos_ref.is_contraindicated_in_profile and (
                    "renal" in contra_reason_l or "erc" in contra_reason_l or "tfg" in contra_reason_l
                ):
                    renal_hep_notes.append("Contraindicado en ERC grave")
                elif renal_caps or (prof and prof.renal_caution_severe):
                    if profile.renal_status == "severe_ckd":
                        score -= 16
                        cons.append(
                            renal_caps[0].reason_es
                            if renal_caps and renal_caps[0].reason_es
                            else "Requiere recorte estricto de dosis máxima en ERC grave"
                        )
                        renal_hep_notes.append("Ajuste obligatorio en ERC grave")
                    else:
                        if renal_caps:
                            score -= 6
                        renal_hep_notes.append("Vigilar función renal")
                else:
                    renal_hep_notes.append("Ajuste renal habitual según TFGe")
            elif profile.has_known_hepatic_impairment:
                if pos_ref and pos_ref.is_contraindicated_in_profile and (
                    "hepát" in contra_reason_l or "hepat" in contra_reason_l or "hígado" in contra_reason_l
                ):
                    renal_hep_notes.append("Contraindicado en hepatopatía")
                elif hepatic_caps:
                    score -= 14
                    cons.append(
                        hepatic_caps[0].reason_es
                        if hepatic_caps[0].reason_es
                        else "Requiere límite máximo reducido en hepatopatía"
                    )
                    renal_hep_notes.append("Límite reducido en hepatopatía")
                else:
                    renal_hep_notes.append("Vigilar función hepática")
            else:
                if prof and prof.renal_advantage:
                    renal_hep_notes.append("Sin ajuste renal")
                else:
                    renal_hep_notes.append("Apto en función renal/hepática normal")

            acb = ACB_SCORE_BY_INN.get(inn_en, 0)
            if profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult:
                if acb >= 3:
                    score -= 28
                    cons.append(f"Alta carga anticolinérgica (ACB {acb}: evitar en ≥65 años)")
                elif acb == 0 and prof and prof.low_acb_elderly_edge:
                    score += 12
                    pros.append("Perfil favorable en ≥65 años (ACB 0)")

            pd_tags = PD_RISK_TAGS.get(inn_en, set())
            other_qt = any(
                "qt_prolongation" in PD_RISK_TAGS.get(d.inn_en, set())
                for d in active_drugs
                if d.inn_en not in dup_set
            )
            if other_qt and "qt_prolongation" in pd_tags:
                score -= 18
                cons.append("Suma riesgo de prolongación QTc con otro fármaco del esquema")

            # 3. Live PGx (CPIC / FDA / AEMPS) signal — evaluate ALL genes for multi-gene drugs!
            pgx_notes: list[str] = []
            if summary and summary.pgx_findings:
                for pf in summary.pgx_findings:
                    if pf.using_known_genotype and pf.evidence_status == "exploratory_raw_unconfirmed":
                        # Lane 2 exploratory: soft tie-breaker ONLY (-8 max), NEVER is_avoid or +10 bonus!
                        score -= 8
                        n_txt = f"Señal exploratoria SIN CONFIRMAR {pf.gene} ({pf.known_phenotype}): confirmar en laboratorio PGx"
                        pgx_notes.append(n_txt)
                        cons.append(n_txt)
                    elif pf.using_known_genotype:
                        if pf.recommended_action_code == "avoid_drug":
                            score -= 50
                            is_avoid = True
                            n_txt = f"Genotipo confirmado {pf.gene} ({pf.known_phenotype}): evitar ({pf.cpic_level})"
                            pgx_notes.append(n_txt)
                            cons.append(n_txt)
                        elif pf.recommended_action_code == "use_alternative" or pf.actionability_tier == "avoid_modify":
                            score -= 40
                            if pf.dominant_risk_type in ("increased_exposure", "dual"):
                                is_avoid = True
                            n_txt = f"Genotipo confirmado {pf.gene} ({pf.known_phenotype}): valorar alternativa ({pf.cpic_level})"
                            pgx_notes.append(n_txt)
                            cons.append(n_txt)
                        elif pf.recommended_action_code == "reduce_dose":
                            score -= 22
                            n_txt = f"Genotipo confirmado {pf.gene} ({pf.known_phenotype}): requiere reducir dosis ({pf.cpic_level})"
                            pgx_notes.append(n_txt)
                            cons.append(n_txt)
                        elif pf.recommended_action_code == "increase_dose":
                            score -= 10
                            n_txt = f"Genotipo confirmado {pf.gene} ({pf.known_phenotype}): requiere ajustar dosis al alza ({pf.cpic_level})"
                            pgx_notes.append(n_txt)
                            cons.append(n_txt)
                        elif pf.recommended_action_code == "confirmed_standard_compatible":
                            score += 10
                            n_txt = f"Genotipo {pf.gene} ({pf.known_phenotype}) confirmado compatible"
                            pgx_notes.append(n_txt)
                            pros.append(n_txt)
                        else:
                            pgx_notes.append(f"Genotipo {pf.gene} ({pf.known_phenotype}) · {pf.cpic_level}")
                    else:
                        pgx_notes.append(
                            f"PGx {pf.gene} ({pf.cpic_level} · {pf.actionable_population_pct:.0f}% en {country_ctx.country_name_es})"
                        )
                        # Mild tie-breaker penalty if strong PGx toxicity liability vs cleaner sibling
                        if pf.gene == "SLCO1B1" and inn_en == "simvastatin":
                            score -= 10
                            cons.append("Mayor sensibilidad a miopatía por SLCO1B1 que otras estatinas")
            pgx_note: str | None = " · ".join(pgx_notes[:2]) if pgx_notes else None

            # 4. International Guidelines & Class-specific clinical edge
            guideline_grade: str | None = None
            guideline_id_ref: str | None = None
            guideline_source_url: str | None = None
            local_delta_short: str | None = None
            if gmatches:
                gm = gmatches[0]
                guideline_grade = gm.recommendation_grade_es
                guideline_id_ref = gm.guideline_id
                guideline_source_url = gm.official_source_url
                gcard = guide_by_id.get(gm.guideline_id)
                if gcard and gcard.local_delta:
                    local_delta_short = gcard.local_delta.authority_name_es
                if gcard and not guideline_source_url:
                    guideline_source_url = gcard.official_source_url
                score += _LINE_CODE_SCORE_WEIGHT.get(gm.treatment_line_code, 0)
                if gm.treatment_line_code == "avoid_caution":
                    cons.append("Posición de precaución o evitar en guía clínica internacional")
                guideline_alignment = (
                    prof.guideline_edge_es
                    if prof
                    else f"{gm.treatment_line_label_es} · {gm.guideline_short_es}"
                )
            elif prof:
                guideline_alignment = prof.guideline_edge_es
                guideline_grade = "Referencia de guía"
            else:
                guideline_alignment = rule.guideline_anchor_es if rule else "Evaluar según guía clínica vigente"

            # Class-specific tie-breakers (e.g., high-intensity statins & clean CYP profiles)
            if prof:
                if prof.high_intensity_statin:
                    score += 10
                if prof.no_cyp3a4 and dup.class_id == "statins":
                    has_3a4_inh = any(
                        r.enzyme == "CYP3A4" and r.role == "inhibitor" and r.strength in ("strong", "moderate")
                        for d in active_drugs if d.inn_en not in dup_set
                        for r in ENZYME_ROLES_BY_DRUG.get(d.inn_en, [])
                    )
                    if has_3a4_inh:
                        score += 18
                        pros.append("Evita la vía CYP3A4 bloqueada en este esquema")
                    else:
                        score += 2
                if prof.no_cyp2c19 and dup.class_id == "acid_suppressants_ppi_pcab" and "clopidogrel" in drug_by_en:
                    score += 22
                    pros.append("No bloquea la activación CYP2C19 de clopidogrel")
                for p_txt in prof.extra_pros_es:
                    if p_txt not in pros:
                        pros.append(p_txt)
                for c_txt in prof.extra_cons_es:
                    if c_txt not in cons:
                        cons.append(c_txt)

            # 5. Local Availability / Public Formulary
            local_avail_es, is_public_friendly = _local_formulary_text(inn_en, country_ctx, local_delta_short)
            if is_public_friendly:
                score += 4
            if drug.is_chronic:
                pros.append("Ya estaba en uso crónico por el paciente (valorar tolerancia previa)")

            mech_note = prof.mechanism_es if prof else drug.therapeutic_class_es

            candidates.append(
                DuplicateResolutionCandidate(
                    inn_en=inn_en,
                    inn_es=inn_es,
                    input_query=drug.input_query,
                    is_chronic=drug.is_chronic,
                    profile_fit_status="avoid" if is_avoid else "acceptable",
                    preference_badge_es="Evitar en este perfil" if is_avoid else "Opción valorable",
                    fit_score=score,
                    active_ddi_count=len(bystander_ddis),
                    major_ddi_count=len(major_ddis),
                    ddi_summary_es=ddi_summary,
                    guideline_alignment_es=guideline_alignment,
                    guideline_grade_es=guideline_grade,
                    guideline_id=guideline_id_ref,
                    official_source_url=guideline_source_url,
                    local_availability_es=local_avail_es,
                    public_formulary_friendly=is_public_friendly,
                    mechanism_note_es=mech_note,
                    renal_hepatic_note_es=" · ".join(renal_hep_notes),
                    pgx_note_es=pgx_note,
                    pros_es=pros[:3],
                    cons_es=cons[:3],
                )
            )

        # Rank head-to-head candidates by fit_score descending
        candidates.sort(key=lambda c: (-c.fit_score, c.major_ddi_count, c.active_ddi_count, c.inn_es))

        if len(candidates) >= 2:
            top = candidates[0]
            second = candidates[1]
            score_gap = top.fit_score - second.fit_score

            for idx, cand in enumerate(candidates):
                if cand.profile_fit_status == "avoid":
                    cand.preference_badge_es = "Evitar en este perfil"
                elif cand.major_ddi_count > 0 and top.major_ddi_count == 0:
                    cand.profile_fit_status = "caution"
                    cand.preference_badge_es = "Menor encaje (choque DDI)"
                elif idx == 0 and score_gap >= 10:
                    cand.profile_fit_status = "preferred"
                    cand.preference_badge_es = "Opción más favorable en este caso"
                elif idx == 0 and score_gap < 10 and cand.major_ddi_count == 0:
                    cand.profile_fit_status = "preferred"
                    cand.preference_badge_es = "Equivalente · definir por guía/disponibilidad local"
                elif score_gap < 10 and cand.major_ddi_count == 0 and cand.fit_score >= top.fit_score - 9:
                    cand.profile_fit_status = "acceptable"
                    cand.preference_badge_es = "Equivalente · definir por guía/disponibilidad local"
                else:
                    cand.profile_fit_status = "caution"
                    cand.preference_badge_es = "Menor prioridad en este perfil"

            if score_gap >= 10:
                dup.resolution_summary_es = (
                    f"No dejar ambos medicamentos activos. Con la información disponible ({country_ctx.country_name_es}), "
                    f"{top.inn_es} presenta el perfil más favorable frente a {second.inn_es} "
                    f"({top.pros_es[0] if top.pros_es else top.ddi_summary_es}). "
                    "Selecciona abajo cuál único medicamento dejar en el plan acordado según criterio médico y disponibilidad local."
                )
            else:
                dup.resolution_summary_es = (
                    f"No dejar ambos medicamentos activos ({' y '.join(c.inn_es for c in candidates)}). "
                    f"Ambas opciones son clínicamente equivalentes en este perfil basal ({country_ctx.country_name_es}): "
                    "la elección de cuál ÚNICO mantener se basa en la meta terapéutica de guía, tolerancia previa y disponibilidad/cobertura local."
                )

        dup.head_to_head_candidates = candidates
