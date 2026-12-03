"""Passive, anti-nocebo free-text adverse effect identifier (v0.9.0).

Design principles:
- Strictly PASSIVE & opt-in: never primes or alarms users who did not report a discomfort.
- Zero persistence & zero logging of user free-text (100% ephemeral in memory, 0% PHI).
- Understands everyday Spanish & LATAM phrasing + handles basic negations ("sin fiebre", "no tengo mareo").
- Cross-checks against active drugs, DDI/phenoconversion, ACB burden, curated profiles & Knowledge Cube FAERS profiles.
- Non-diagnostic (no-SaMD): escalates red flags calmly to urgent evaluation, separates expected benign effects,
  and protects critical chronic medications from abrupt self-discontinuation.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal

from app.data.conditions_es import EMERGENCY_NUMBERS_BY_COUNTRY
from app.data.drugs_es import DRUG_BY_INN_EN
from app.db import cube_get_faers
from app.schemas import (
    AnticholinergicBurdenSummary,
    InteractionFinding,
    NormalizedDrug,
    PassiveAdrAssessment,
    PassiveAdrCauseItem,
    PatientProfileInput,
)

TriageLevel = Literal["urgent_er", "consult_24_48h", "expected_monitor", "unmatched_general"]

_ACCENTS = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN")
_CLAUSE_SPLIT_RE = re.compile(r"[,.;\n]+|\b(?:pero|aunque|excepto)\b")
_NEGATION_RE = re.compile(r"\b(?:no|sin|ni|ningun|ninguna|nunca|nada de|tampoco)\s+(?:\w+\s+){0,2}$")
_DARK_URINE_RE = re.compile(
    r"\b(?:orina|pipi|pis|meo)\b[^.,;]{0,24}\b(?:oscur[ao]s?|marron|cafe|te|cola|coca|roj[ao]s?|sangre)\b"
)
_ORANGE_URINE_RE = re.compile(
    r"\b(?:orina|pipi|pis|meo)\b[^.,;]{0,20}\b(?:naranja|anaranjad[ao]s?)\b"
)


def _regex_matches_affirmative(clauses: list[str], pattern: re.Pattern[str]) -> bool:
    for clause in clauses:
        m = pattern.search(clause)
        if not m:
            continue
        prefix = clause[: m.start()].strip()
        if prefix and _NEGATION_RE.search(prefix + " "):
            continue
        return True
    return False


def _norm(text: str) -> str:
    cleaned = text.strip().lower().translate(_ACCENTS)
    return " ".join(re.sub(r"[^a-z0-9\s\-]", " ", cleaned).split())


def _phrase_matches_affirmative(clauses: list[str], phrases: tuple[str, ...]) -> bool:
    """Match phrase in any clause while skipping negated mentions like 'sin fiebre' or 'no tengo mareo'."""
    for clause in clauses:
        for phrase in phrases:
            idx = clause.find(phrase)
            if idx == -1:
                continue
            # Ensure whole-word boundary for short phrases
            if len(phrase) <= 4:
                if not re.search(rf"\b{re.escape(phrase)}\b", clause):
                    continue
                m = re.search(rf"\b{re.escape(phrase)}\b", clause)
                idx = m.start() if m else idx
            prefix = clause[:idx].strip()
            if prefix and _NEGATION_RE.search(prefix + " "):
                continue
            return True
    return False


@dataclass(frozen=True)
class PassiveSymptomCluster:
    code: str
    label_es: str
    phrases: tuple[str, ...]
    base_triage: TriageLevel
    is_red_flag: bool
    known_drugs: frozenset[str]
    mechanism_template_es: str
    expected_harmless_drugs: frozenset[str] = frozenset()
    urgent_drugs: frozenset[str] = frozenset()
    faers_keywords: tuple[str, ...] = ()
    red_flag_advice_es: str = ""
    general_advice_es: str = ""


PASSIVE_CLUSTERS: tuple[PassiveSymptomCluster, ...] = (
    # --- TIER 1: RED FLAGS (Immediate safety escalation, non-diagnostic) ---
    PassiveSymptomCluster(
        code="anaphylaxis_airway",
        label_es="Hinchazón de cara/labios/lengua o dificultad para respirar",
        phrases=(
            "hinchazon de labios", "labios hinchados", "lengua hinchada", "cara hinchada",
            "parpados hinchados", "garganta cerrada", "se me cierra la garganta",
            "no puedo respirar", "dificultad para respirar", "me falta el aire", "ahogo",
            "falta de aire", "silbidos en el pecho",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "amoxicillin", "clavulanic acid", "cefadroxil", "cephalexin", "ibuprofen",
            "naproxen", "diclofenac", "ketorolac", "dexketoprofen", "metamizole", "aspirin",
            "enalapril", "ramipril", "sacubitril/valsartan", "sulfamethoxazole", "trimethoprim",
            "propranolol", "allopurinol", "carbamazepine", "lamotrigine",
        }),
        mechanism_template_es="Puede corresponder a una reacción alérgica aguda o angioedema (también descrito con IECA como enalapril/ramipril o AINEs/antibióticos).",
        red_flag_advice_es="Señal de atención prioritaria: busca evaluación médica de urgencias de inmediato y no tomes otra dosis del medicamento sospechoso hasta que te evalúen.",
        faers_keywords=("falta de aire", "hipersensibilidad", "urticaria"),
    ),
    PassiveSymptomCluster(
        code="gi_bleeding_melena",
        label_es="Heces negras, vómito con sangre o sangrado digestivo",
        phrases=(
            "heces negras", "caca negra", "deposiciones negras", "popó negro", "popo negro",
            "materia fecal negra", "alquitran", "vomito con sangre", "vomite sangre",
            "sangre al vomitar", "sangre en las heces", "sangre al defecar", "sangre en la caca",
            "posos de cafe",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "ibuprofen", "naproxen", "diclofenac", "ketoprofen", "dexketoprofen", "ketorolac",
            "meloxicam", "celecoxib", "etoricoxib", "nimesulide", "lysine clonixinate", "aspirin",
            "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban",
            "clopidogrel", "ticagrelor", "prasugrel", "prednisone", "prednisolone",
            "methylprednisolone", "deflazacort", "dexamethasone", "sertraline", "fluoxetine",
            "escitalopram", "citalopram", "paroxetine", "venlafaxine", "duloxetine", "desvenlafaxine",
            "bismuth subcitrate", "bismuth subsalicylate", "ferrous sulfate",
        }),
        expected_harmless_drugs=frozenset({"bismuth subcitrate", "bismuth subsalicylate", "ferrous sulfate"}),
        mechanism_template_es="Los antiinflamatorios, anticoagulantes, antiagregantes y corticoides aumentan el riesgo de irritación o sangrado digestivo (nota: el hierro y el bismuto también oscurecen las heces de forma inofensiva, pero nunca debe asumirse si hay dolor, mareo o sangrado rojo).",
        red_flag_advice_es="Si notas heces muy negras y pastosas, sangre roja o vómitos oscuros —especialmente con mareo o dolor de estómago— acude hoy a urgencias.",
        faers_keywords=("sangrado", "hemorragia", "heces negras"),
    ),
    PassiveSymptomCluster(
        code="severe_skin_sjs_dress",
        label_es="Erupción cutánea grave (ampollas, llagas en boca o fiebre)",
        phrases=(
            "ampollas en la piel", "piel que se pela", "llagas en la boca", "ulceras en la boca",
            "ojos rojos con sarpullido", "sarpullido con fiebre", "ronchas con fiebre",
            "erupcion con fiebre", "descamacion grave",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "allopurinol", "carbamazepine", "lamotrigine", "phenytoin", "sulfamethoxazole",
            "trimethoprim", "amoxicillin", "clavulanic acid", "ibuprofen", "naproxen",
            "metamizole", "piroxicam", "meloxicam", "abacavir",
        }),
        mechanism_template_es="Algunas reacciones cutáneas con fiebre, ampollas o llagas en mucosas pueden corresponder a hipersensibilidad cutánea grave (SJS/DRESS) descrita con anticonvulsivantes, alopurinol, sulfas o antibióticos.",
        red_flag_advice_es="Evalúa HOY en urgencias. No tomes nuevas dosis del fármaco recién iniciado hasta valoración médica.",
        faers_keywords=("stevens-johnson", "dress", "erupcion"),
    ),
    PassiveSymptomCluster(
        code="chest_pain_syncope",
        label_es="Dolor en el pecho, desmayo o pulso muy alterado",
        phrases=(
            "dolor de pecho", "dolor en el pecho", "opresion en el pecho", "me desmaye",
            "desmayo", "perdida de conocimiento", "sincope", "palpitaciones muy fuertes",
            "corazon muy lento", "pulso muy lento", "corazon acelerado",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "sildenafil", "tadalafil", "isosorbide mononitrate", "nitroglycerin", "nicorandil",
            "ergotamine", "sumatriptan", "amiodarone", "digoxin", "ivabradine", "diltiazem",
            "verapamil", "bisoprolol", "atenolol", "metoprolol", "carvedilol", "propranolol",
            "clarithromycin", "azithromycin", "levofloxacin", "ciprofloxacin", "domperidone",
            "ondansetron", "hydroxyzine", "hydroxychloroquine", "quetiapine", "haloperidol",
            "citalopram", "escitalopram", "phenylephrine", "pseudoephedrine", "methylphenidate",
            "salbutamol", "cilostazol",
        }),
        mechanism_template_es="Puede asociarse a bajada brusca de presión, alteración del ritmo cardíaco (bradicardia o prolongación QT) o efecto vasoconstrictor/estimulante.",
        red_flag_advice_es="Dolor de pecho, desmayo o palpitaciones intensas requieren valoración médica urgente HOY.",
        faers_keywords=("qt", "palpitaciones", "bradicardia", "taquicardia", "hipotension"),
    ),
    PassiveSymptomCluster(
        code="hypoglycemia",
        label_es="Sudor frío, temblor o sospecha de bajada de azúcar",
        phrases=(
            "sudor frio", "azucar baja", "baja de azucar", "bajada de azucar",
            "hipoglucemia", "temblor y sudor", "tiemblan las manos y sudo",
            "mareo con sudor frio", "me baje de azucar",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "insulin", "glibenclamide", "gliclazide", "glimepiride", "metformin",
            "semaglutide", "tirzepatide", "liraglutide", "levofloxacin", "ciprofloxacin",
            "propranolol", "bisoprolol", "atenolol", "carvedilol", "hydroxychloroquine",
        }),
        mechanism_template_es="Compatible con bajada de glucosa en sangre (hipoglucemia), especialmente frecuente con insulina o sulfonilureas (glibenclamida/glimepirida/gliclazida), y agravada por ayuno o alcohol.",
        red_flag_advice_es="Si puedes medirte la glucosa hazlo ahora; si está <70 mg/dL o tienes síntomas claros y estás consciente, toma 15 g de azúcar rápido (jugo/agua con azúcar) y acude a evaluación médica si no mejora o se repite.",
        faers_keywords=("hipoglucemia",),
    ),
    PassiveSymptomCluster(
        code="respiratory_oversedation",
        label_es="Somnolencia extrema, dificultad para despertar o respiración lenta",
        phrases=(
            "respiracion lenta", "respira lento", "cuesta despertar", "no puede despertarse",
            "se queda dormido hablando", "muy dormido y no responde", "sedacion extrema",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "morphine", "oxycodone", "fentanyl", "tapentadol", "tramadol", "codeine",
            "diazepam", "clonazepam", "lorazepam", "alprazolam", "bromazepam",
            "zolpidem", "zopiclone", "pregabalin", "gabapentin", "baclofen", "tizanidine",
            "quetiapine", "olanzapine", "chlorpheniramine", "hydroxyzine",
        }),
        mechanism_template_es="Señal de sedación excesiva del sistema nervioso central (especialmente al combinar opioides, benzodiacepinas, gabapentinoides o alcohol).",
        red_flag_advice_es="Si la persona cuesta despertarla o respira lento, llama a emergencias de inmediato.",
        faers_keywords=("somnolencia", "confusion"),
    ),
    PassiveSymptomCluster(
        code="jaundice_liver",
        label_es="Piel u ojos amarillentos (ictericia)",
        phrases=(
            "piel amarilla", "ojos amarillos", "ictericia", "me puse amarillo",
            "color amarillo en los ojos", "color amarillento",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "amoxicillin", "clavulanic acid", "atorvastatin", "simvastatin", "rosuvastatin",
            "acetaminophen", "allopurinol", "terbinafine", "itraconazole", "voriconazole",
            "fluconazole", "valproic acid", "methotrexate", "azathioprine", "rifampin",
            "ashwagandha", "nimesulide", "diclofenac", "phenazopyridine", "primaquine", "dapsone",
        }),
        mechanism_template_es="La coloración amarilla en ojos o piel puede indicar inflamación hepática (o hemólisis en personas con deficiencia de G6PD).",
        red_flag_advice_es="Requiere evaluación médica y exámenes de sangre el mismo día.",
        faers_keywords=("enzimas hepaticas",),
    ),
    PassiveSymptomCluster(
        code="serotonin_agitation",
        label_es="Agitación intensa, rigidez muscular o fiebre con temblor",
        phrases=(
            "agitacion con fiebre", "rigidez muscular con fiebre", "rigidez y fiebre",
            "sudoracion intensa y temblor", "temblor y fiebre", "sindrome serotoninergico",
            "muy agitado y sudando",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine",
            "venlafaxine", "duloxetine", "desvenlafaxine", "tramadol", "tapentadol",
            "fentanyl", "dextromethorphan", "st johns wort", "sumatriptan", "mirtazapine",
            "trazodone", "amitriptyline", "cyclobenzaprine", "lithium", "haloperidol", "risperidone",
        }),
        mechanism_template_es="Puede corresponder a exceso de actividad serotoninérgica (al sumar fármacos sobre serotonina) o reacción neuromuscular grave.",
        red_flag_advice_es="Acude hoy a evaluación médica en urgencias.",
        faers_keywords=("serotoninergico", "temblor"),
    ),
    # --- TIER 2 & 3: HIGH-FREQUENCY OUTPATIENT ADRs (24-48h vs Expected Monitor) ---
    PassiveSymptomCluster(
        code="myopathy_muscle_pain",
        label_es="Dolor, debilidad o calambres musculares",
        phrases=(
            "dolor muscular", "dolores musculares", "me duelen los musculos", "me duelen las piernas",
            "dolor en las piernas", "dolor en los muslos", "me duelen los muslos",
            "me duelen las pantorrillas", "debilidad muscular", "calambres musculares", "mialgia",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "colchicine",
            "fenofibrate", "ezetimibe", "hydrochlorothiazide", "furosemide", "chlorthalidone",
            "torasemide", "indapamide", "ciprofloxacin", "levofloxacin", "isotretinoin",
        }),
        urgent_drugs=frozenset({"simvastatin", "atorvastatin", "colchicine", "fenofibrate"}),
        mechanism_template_es="Las estatinas (sobre todo si suben sus niveles por un cruce con claritromicina, Paxlovid, diltiazem o colchicina) y los fibratos pueden causar mialgia; los diuréticos también producen calambres si baja el potasio.",
        general_advice_es="Coméntalo con tu médico en 24–48 h (suele evaluarse con un análisis simple de CPK y potasio). Si el dolor es muy intenso o la orina se vuelve oscura (color té/cola), consulta HOY en urgencias.",
        faers_keywords=("dolor muscular", "mialgia", "rabdomiolisis", "debilidad muscular", "calambres"),
    ),
    PassiveSymptomCluster(
        code="dry_cough_acei",
        label_es="Tos seca persistente",
        phrases=(
            "tos seca", "tos persistente", "tos sin flema", "carraspera constante",
            "tos hace dias", "tos hace semanas", "no paro de toser", "toso mucho en seco",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({"enalapril", "ramipril", "amiodarone"}),
        mechanism_template_es="Efecto clásico y bien conocido de los antihipertensivos IECA (enalapril, ramipril) por acumulación de bradiquinina; no es peligroso por sí solo pero resulta muy molesto y suele resolverse cambiando a otra familia (ARA-II como losartán) bajo indicación médica.",
        general_advice_es="No suspendas tu medicamento de la presión de golpe; pide control para confirmar si corresponde a tos por IECA y evaluar un cambio sencillo.",
        faers_keywords=("tos",),
    ),
    PassiveSymptomCluster(
        code="ankle_edema",
        label_es="Hinchazón de pies, tobillos o piernas",
        phrases=(
            "tobillos hinchados", "pies hinchados", "piernas hinchadas", "hinchazon de pies",
            "hinchazon en los tobillos", "hinchazon de tobillos", "hinchazon de piernas",
            "edema en pies", "retencion de liquidos", "zapatos me aprietan",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "amlodipine", "diltiazem", "verapamil", "pioglitazone", "pregabalin", "gabapentin",
            "ibuprofen", "naproxen", "diclofenac", "celecoxib", "etoricoxib", "meloxicam",
            "prednisone", "prednisolone", "methylprednisolone", "deflazacort", "dexamethasone",
        }),
        mechanism_template_es="Muy característico de calcioantagonistas (especialmente amlodipino, dependiente de dosis), AINEs, corticoides, pregabalina o pioglitazona.",
        general_advice_es="Consúltalo con tu médico para valorar ajuste de dosis o alternativa (en vez de sumar diuréticos innecesarios). Si además te falta el aire al acostarte o el aumento es brusco, evalúa HOY.",
        faers_keywords=("hinchazon de pies",),
    ),
    PassiveSymptomCluster(
        code="dizziness_orthostasis_sedation",
        label_es="Mareo, inestabilidad, caídas o somnolencia excesiva",
        phrases=(
            "mareo", "mareos", "me mareo", "mareado", "mareada", "al pararme", "al levantarme",
            "vertigo", "mucho sueno", "somnolencia", "atontado", "atontada", "me cai",
            "caida", "caidas", "inestable", "me voy de lado", "cabeza liviana",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "tamsulosin", "doxazosin", "enalapril", "ramipril", "losartan", "valsartan",
            "olmesartan", "candesartan", "telmisartan", "sacubitril/valsartan", "amlodipine",
            "furosemide", "hydrochlorothiazide", "chlorthalidone", "indapamide", "torasemide",
            "bisoprolol", "carvedilol", "atenolol", "metoprolol", "propranolol", "diltiazem", "verapamil",
            "sildenafil", "tadalafil", "isosorbide mononitrate", "nitroglycerin",
            "diazepam", "clonazepam", "lorazepam", "alprazolam", "bromazepam", "zolpidem", "zopiclone",
            "tramadol", "codeine", "morphine", "oxycodone", "fentanyl", "tapentadol",
            "pregabalin", "gabapentin", "amitriptyline", "quetiapine", "olanzapine", "mirtazapine",
            "trazodone", "chlorpheniramine", "hydroxyzine", "cyclobenzaprine", "tizanidine", "baclofen",
            "oxybutynin", "solifenacin", "cannabidiol", "melatonin", "valerian",
        }),
        mechanism_template_es="Puede deberse a bajada de presión al levantarte (hipotensión ortostática) o a suma de medicamentos sedantes/anticolinérgicos.",
        general_advice_es="Levántate despacio, evita conducir o manejar maquinaria si sientes sueño y revisa tus dosis en 24–48 h (o HOY si hubo desmayo o golpe en la cabeza).",
        faers_keywords=("mareo", "somnolencia", "caida", "hipotension"),
    ),
    PassiveSymptomCluster(
        code="anticholinergic_dry_constipation",
        label_es="Boca seca, estreñimiento, visión borrosa o dificultad para orinar",
        phrases=(
            "boca seca", "sequedad de boca", "sequedad bucal", "estrenimiento", "constipacion",
            "trancado", "no puedo ir al bano", "cuesta orinar", "no puedo orinar",
            "vision borrosa", "olvidos recientes", "mente nublada",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "oxybutynin", "solifenacin", "amitriptyline", "paroxetine", "olanzapine", "quetiapine",
            "chlorpheniramine", "hydroxyzine", "cyclobenzaprine", "scopolamine butylbromide",
            "pargeverine", "tramadol", "codeine", "morphine", "oxycodone", "fentanyl", "tapentadol",
            "verapamil", "diltiazem", "ferrous sulfate", "calcium carbonate", "tiotropium", "loperamide",
        }),
        mechanism_template_es="Efectos anticolinérgicos o de enlentecimiento intestinal muy frecuentes con antiespasmódicos, antihistamínicos de 1.ª generación, fármacos de vejiga hiperactiva, opioides, verapamilo o hierro.",
        general_advice_es="Coméntalo en control para evaluar alternativas con menor carga anticolinérgica (si no logras orinar o hay confusión aguda, consulta HOY).",
        faers_keywords=("boca seca", "estrenimiento"),
    ),
    PassiveSymptomCluster(
        code="gi_nausea_stomach",
        label_es="Náuseas, acidez, reflujo o dolor de estómago",
        phrases=(
            "nauseas", "nausea", "asco", "ganas de vomitar", "vomitos", "vomite",
            "dolor de estomago", "me duele el estomago", "ardor de estomago", "acidez",
            "reflujo", "gastritis", "boca del estomago", "pesadez estomacal",
        ),
        base_triage="expected_monitor",
        is_red_flag=False,
        known_drugs=frozenset({
            "semaglutide", "tirzepatide", "liraglutide", "metformin", "ibuprofen", "naproxen",
            "diclofenac", "ketoprofen", "dexketoprofen", "ketorolac", "meloxicam", "aspirin",
            "prednisone", "prednisolone", "methylprednisolone", "deflazacort", "dexamethasone",
            "sertraline", "fluoxetine", "escitalopram", "venlafaxine", "duloxetine", "desvenlafaxine",
            "amoxicillin", "clavulanic acid", "clarithromycin", "azithromycin", "metronidazole",
            "doxycycline", "nitrofurantoin", "ferrous sulfate", "alendronate", "colchicine",
            "zinc", "tramadol", "codeine", "morphine", "oxycodone", "digoxin", "lithium",
        }),
        expected_harmless_drugs=frozenset({
            "semaglutide", "tirzepatide", "liraglutide", "metformin", "sertraline", "escitalopram",
            "fluoxetine", "amoxicillin", "ferrous sulfate", "zinc",
        }),
        urgent_drugs=frozenset({"colchicine", "digoxin", "lithium"}),
        mechanism_template_es="Muy frecuente al iniciar GLP-1 (semaglutida/tirzepatida), metformina, antidepresivos ISRS, hierro o antibióticos; en AINEs/corticoides puede indicar irritación gástrica; en colchicina, digoxina o litio los vómitos pueden ser señal de toxicidad.",
        general_advice_es="Si es leve al iniciar metformina/GLP-1/ISRS suele mejorar en 1–2 semanas con comidas livianas. Si hay dolor abdominal intenso, vómitos repetidos o tomas AINEs/colchicina/litio/digoxina, consulta pronto.",
        faers_keywords=("nauseas", "vomitos", "acidez", "dolor abdominal", "boca del estomago"),
    ),
    PassiveSymptomCluster(
        code="diarrhea_gi",
        label_es="Diarrea o deposiciones líquidas frecuentes",
        phrases=(
            "diarrea", "heces liquidas", "estomago suelto", "voy mucho al bano",
            "colicos con diarrea", "diarrea acuosa", "diarrea fuerte",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "colchicine", "metformin", "amoxicillin", "clavulanic acid", "clindamycin",
            "clarithromycin", "azithromycin", "ciprofloxacin", "levofloxacin", "fosfomycin",
            "semaglutide", "tirzepatide", "liraglutide", "sertraline", "magnesium",
            "lactulose", "olmesartan", "capecitabine", "fluorouracil", "irinotecan",
            "mycophenolate", "lithium", "omeprazole", "esomeprazole",
        }),
        urgent_drugs=frozenset({"colchicine", "capecitabine", "fluorouracil", "irinotecan", "lithium", "clindamycin"}),
        expected_harmless_drugs=frozenset({"metformin", "magnesium", "lactulose", "fosfomycin"}),
        mechanism_template_es="Común con metformina, antibióticos, magnesio o GLP-1; OJO especial con colchicina (primer signo de sobredosis), clindamicina/antibióticos amplios (C. difficile) y quimioterapia/litio.",
        general_advice_es="Mantén hidratación abundante. Si tomas colchicina, quimioterapia o litio —o si la diarrea es muy acuosa, con fiebre o sangre— consulta HOY.",
        faers_keywords=("diarrea", "c. difficile"),
    ),
    PassiveSymptomCluster(
        code="minor_bleeding_bruising",
        label_es="Moretones fáciles, sangrado de encías o nariz",
        phrases=(
            "moretones", "moratones", "hematomas", "me salen moretones", "sangran las encias",
            "sangrado de encias", "sangrado de nariz", "me sangra la nariz", "epistaxis",
            "sangro facil", "tarda en parar el sangrado",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban",
            "clopidogrel", "ticagrelor", "prasugrel", "aspirin", "cilostazol",
            "ibuprofen", "naproxen", "diclofenac", "ketorolac", "dexketoprofen",
            "sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine",
            "venlafaxine", "duloxetine", "omega 3", "azathioprine", "methotrexate",
        }),
        mechanism_template_es="Aumento de fragilidad capilar o efecto anticoagulante/antiagregante potenciado (especialmente si se sumó un antibiótico, AINE o fibrato).",
        general_advice_es="No suspendas anticoagulantes ni antiagregantes por tu cuenta; agenda revisión pronta (o control de INR si tomas warfarina/Sintrom). Si el sangrado no cede, acude a urgencias.",
        faers_keywords=("moretones", "sangrado", "hemorragia", "inr"),
    ),
    PassiveSymptomCluster(
        code="rash_itching_mild",
        label_es="Sarpullido, ronchas o picazón en la piel",
        phrases=(
            "sarpullido", "salpullido", "ronchas", "erupcion en la piel", "manchas rojas",
            "granos rojos", "picazon en la piel", "picazon en el cuerpo", "comezon", "picor",
            "urticaria", "me pica todo", "me pica el cuerpo",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "amoxicillin", "clavulanic acid", "cefadroxil", "cephalexin", "sulfamethoxazole",
            "trimethoprim", "allopurinol", "lamotrigine", "carbamazepine", "phenytoin",
            "ibuprofen", "naproxen", "metamizole", "aspirin", "abacavir", "doxycycline",
            "ciprofloxacin", "levofloxacin", "hydrochlorothiazide",
        }),
        urgent_drugs=frozenset({"allopurinol", "lamotrigine", "carbamazepine", "phenytoin", "abacavir"}),
        mechanism_template_es="Posible reacción cutánea de hipersensibilidad (o fotosensibilidad). Con alopurinol, lamotrigina, carbamazepina, fenitoína o abacavir cualquier erupción nueva exige evaluación rápida el mismo día.",
        general_advice_es="Consulta con un médico pronto (y HOY mismo si tomas alopurinol/anticonvulsivantes, si se extiende rápido o si aparece fiebre, llagas o hinchazón).",
        faers_keywords=("erupcion", "picazon", "urticaria", "hipersensibilidad"),
    ),
    PassiveSymptomCluster(
        code="headache_flushing",
        label_es="Dolor de cabeza o bochornos / enrojecimiento facial",
        phrases=(
            "dolor de cabeza", "me duele la cabeza", "cefalea", "jaqueca", "bochornos",
            "cara roja", "enrojecimiento facial", "calores en la cara", "latidos en la cabeza",
        ),
        base_triage="expected_monitor",
        is_red_flag=False,
        known_drugs=frozenset({
            "isosorbide mononitrate", "nitroglycerin", "nicorandil", "sildenafil", "tadalafil",
            "amlodipine", "cilostazol", "ergotamine", "isotretinoin", "doxycycline", "tetracycline",
            "oral contraceptive", "omeprazole", "esomeprazole", "montelukast",
        }),
        expected_harmless_drugs=frozenset({"isosorbide mononitrate", "nitroglycerin", "sildenafil", "tadalafil", "amlodipine"}),
        urgent_drugs=frozenset({"isotretinoin"}),
        mechanism_template_es="Muy habitual por vasodilatación al iniciar nitratos (isosorbida/nitroglicerina), amlodipino o sildenafilo/tadalafilo; con isotretinoína + tetraciclinas un dolor de cabeza intenso con visión borrosa es señal de urgencia.",
        general_advice_es="Suele disminuir tras los primeros días de adaptación. Si el dolor es súbito, muy intenso o se acompaña de visión borrosa, rigidez o presión muy alta, consulta HOY.",
        faers_keywords=("dolor de cabeza",),
    ),
    PassiveSymptomCluster(
        code="insomnia_mood_activation",
        label_es="Insomnio, pesadillas, nerviosismo o cambios de ánimo",
        phrases=(
            "insomnio", "no puedo dormir", "me cuesta dormir", "pesadillas", "suenos raros",
            "suenos muy vivos", "nerviosismo", "mas ansiedad", "muy irritable", "irritabilidad",
            "cambios de animo", "bajon de animo", "muy acelerado",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "prednisone", "prednisolone", "methylprednisolone", "deflazacort", "dexamethasone",
            "montelukast", "levetiracetam", "methylphenidate", "bupropion", "fluoxetine",
            "sertraline", "escitalopram", "venlafaxine", "duloxetine", "desvenlafaxine",
            "caffeine", "phenylephrine", "pseudoephedrine", "efavirenz", "isotretinoin",
            "finasteride", "dutasteride", "levothyroxine", "salbutamol", "donepezil", "propranolol",
        }),
        mechanism_template_es="Frecuente con corticoides (especialmente si se toman tarde), descongestionantes/cafeína, estimulantes (metilfenidato), primeras semanas de antidepresivos o advertencia específica de montelukast/levetiracetam.",
        general_advice_es="Revisa horarios (los corticoides y estimulantes van en la mañana) y coméntalo en consulta. Si aparecen ideas de autolesión o agitación severa, busca ayuda médica HOY.",
        faers_keywords=("insomnio", "ansiedad"),
    ),
    PassiveSymptomCluster(
        code="orange_or_dark_urine",
        label_es="Cambio de color en la orina (naranja, roja u oscura)",
        phrases=(
            "orina naranja", "pipi naranja", "orina anaranjada", "orina roja", "orina rojiza",
            "orina oscura", "orina marron", "orina color te", "orina color coca", "orina color cola",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "phenazopyridine", "rifampin", "nitrofurantoin", "metronidazole", "levodopa",
            "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban",
            "atorvastatin", "simvastatin", "rosuvastatin", "primaquine", "dapsone", "pioglitazone",
        }),
        expected_harmless_drugs=frozenset({"phenazopyridine", "rifampin", "nitrofurantoin", "metronidazole", "levodopa"}),
        urgent_drugs=frozenset({"warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "atorvastatin", "simvastatin", "rosuvastatin", "primaquine", "dapsone"}),
        mechanism_template_es="Fenazopiridina y rifampicina tiñen la orina de naranja brillante de forma totalmente esperada e inofensiva (y nitrofurantoína/metronidazol la oscurecen ligeramente). En cambio, orina roja con anticoagulantes o marrón oscuro con estatinas/G6PD requiere evaluación urgente.",
        general_advice_es="Si tomas fenazopiridina o rifampicina, el tono naranja intenso es normal (puede manchar ropa). Si la orina tiene sangre o es color té/cola con dolor muscular o piel amarilla, consulta HOY.",
        faers_keywords=("hemorragia", "rabdomiolisis"),
    ),
    PassiveSymptomCluster(
        code="metallic_taste",
        label_es="Sabor metálico o amargo en la boca",
        phrases=(
            "sabor metalico", "sabor amargo", "boca amarga", "mal sabor en la boca",
            "sabor raro en la boca", "alteracion del gusto", "no siento el gusto",
        ),
        base_triage="expected_monitor",
        is_red_flag=False,
        known_drugs=frozenset({
            "nirmatrelvir/ritonavir", "clarithromycin", "metronidazole", "zopiclone",
            "metformin", "clindamycin", "terbinafine", "zinc", "lithium",
        }),
        expected_harmless_drugs=frozenset({
            "nirmatrelvir/ritonavir", "clarithromycin", "metronidazole", "zopiclone", "metformin", "zinc",
        }),
        mechanism_template_es="Efecto benigno y muy frecuente durante ciclos de claritromicina, metronidazol, Paxlovid o al tomar zopiclona; desaparece al terminar el tratamiento.",
        general_advice_es="Es inofensivo y no es motivo para suspender el tratamiento (en terbinafina, si pierdes totalmente el gusto por días, avisa a tu médico).",
        faers_keywords=("sabor metalico", "gusto"),
    ),
    PassiveSymptomCluster(
        code="tendon_pain",
        label_es="Dolor en tendones (talón / tendón de Aquiles)",
        phrases=(
            "dolor de tendon", "tendon de aquiles", "dolor en el talon", "tendinitis",
            "me duele el tendon", "hinchazon en el tendon",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "ciprofloxacin", "levofloxacin", "prednisone", "prednisolone",
            "methylprednisolone", "deflazacort", "dexamethasone",
        }),
        mechanism_template_es="Advertencia importante (FDA Boxed Warning): las fluoroquinolonas (ciprofloxacino/levofloxacino), especialmente en mayores de 60 años o junto a corticoides, pueden inflamar o romper tendones.",
        red_flag_advice_es="Reposa el tendón y consulta HOY a tu médico para evaluar cambiar el antibiótico antes de continuar.",
        faers_keywords=("tendinitis",),
    ),
    PassiveSymptomCluster(
        code="sexual_gyneco",
        label_es="Baja de deseo sexual, disfunción eréctil o manchado entre reglas",
        phrases=(
            "baja libido", "sin deseo sexual", "disfuncion erectil", "problemas de ereccion",
            "sangrado entre reglas", "manchado entre reglas", "spotting",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine",
            "venlafaxine", "duloxetine", "desvenlafaxine", "finasteride", "dutasteride",
            "spironolactone", "propranolol", "atenolol", "metoprolol", "bisoprolol",
            "oral contraceptive", "carbamazepine", "rifampin", "st johns wort", "topiramate",
        }),
        mechanism_template_es="Descrito frecuentemente con antidepresivos ISRS/IRSN, finasterida/dutasterida o betabloqueantes; el manchado intermenstrual con anticonceptivos puede alertar de pérdida de eficacia si hay un inductor enzimático.",
        general_advice_es="No suspendas antidepresivos ni fármacos cardíacos de golpe; existen alternativas con mucho mejor perfil que puedes conversar abiertamente en consulta.",
        faers_keywords=(),
    ),
)


def evaluate_passive_adr_text(
    symptom_text: str | None,
    timing: Literal["new_after_med", "ongoing", "unclear"],
    active_drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    anticholinergic_burden: AnticholinergicBurdenSummary | None,
    profile: PatientProfileInput,
) -> PassiveAdrAssessment | None:
    """Evaluate optional user-written discomfort passively without priming or persisting free text."""
    if not symptom_text or not symptom_text.strip():
        return None

    normalized_full = _norm(symptom_text)
    if len(normalized_full) < 2:
        return None

    clauses = [c.strip() for c in _CLAUSE_SPLIT_RE.split(normalized_full) if c.strip()]
    if not clauses:
        clauses = [normalized_full]

    has_dark_urine_phrase = _regex_matches_affirmative(clauses, _DARK_URINE_RE)
    has_orange_urine_phrase = _regex_matches_affirmative(clauses, _ORANGE_URINE_RE)

    matched_clusters: list[PassiveSymptomCluster] = [
        cl
        for cl in PASSIVE_CLUSTERS
        if _phrase_matches_affirmative(clauses, cl.phrases)
        or (cl.code == "orange_or_dark_urine" and (has_dark_urine_phrase or has_orange_urine_phrase))
    ]

    emergency_num = EMERGENCY_NUMBERS_BY_COUNTRY.get(profile.country_iso2.upper(), "112 / 911")
    active_by_en = {d.inn_en: d for d in active_drugs if not d.is_paused_by_md}
    active_inns = set(active_by_en.keys())
    do_not_stop = [
        d.inn_es for d in active_drugs if not d.is_paused_by_md and d.discontinuation_class == "never_stop_abruptly"
    ]

    # Case 1: Nothing matched our 23 clusters — still scan Curated Profiles & Knowledge Cube FAERS dynamically!
    if not matched_clusters:
        cube_hits: list[PassiveAdrCauseItem] = []
        words = [w for w in normalized_full.split() if len(w) >= 4]
        for inn, drug in active_by_en.items():
            entry = DRUG_BY_INN_EN.get(inn)
            haystack_parts: list[str] = []
            if entry:
                haystack_parts.extend(entry.common_effects_es)
                haystack_parts.extend(entry.red_flag_symptoms_es)
            faers_snap = cube_get_faers(inn, "global_adult")
            if faers_snap and isinstance(faers_snap.get("top_reactions"), list):
                for rx in faers_snap["top_reactions"][:8]:
                    if isinstance(rx, dict) and rx.get("term_es"):
                        haystack_parts.append(str(rx["term_es"]))
            haystack_norm = _norm(" ".join(haystack_parts))
            matched_word = next((w for w in words if w in haystack_norm), None)
            if matched_word:
                cube_hits.append(
                    PassiveAdrCauseItem(
                        source_label_es=drug.inn_es,
                        inn_en=inn,
                        likelihood="possible_cube",
                        is_expected_harmless=False,
                        never_stop_abruptly=(drug.discontinuation_class == "never_stop_abruptly"),
                        explanation_es=(
                            f"El término «{matched_word}» aparece en el perfil de efectos descritos o reportes del Cubo Curado para {drug.inn_es}. "
                            "Esto no demuestra que sea la causa, pero vale la pena comentarlo en consulta."
                        ),
                    )
                )

        if cube_hits:
            return PassiveAdrAssessment(
                has_input=True,
                detected_symptoms_es=["Molestia descrita por el usuario"],
                triage_level="consult_24_48h",
                headline_es="Encontré una posible coincidencia en tu lista (conviene comentarla con tu médico o farmacéutico)",
                explanation_es=(
                    "Tu descripción coincide parcialmente con efectos descritos para uno o más medicamentos de tu esquema. "
                    "Pascal no diagnostica: no suspendas tratamientos esenciales sin orientación profesional."
                ),
                plausible_causes=cube_hits[:4],
                do_not_stop_drugs_es=do_not_stop[:5],
                next_steps_es=[
                    "Anota desde qué día apareció la molestia y si mejora o empeora tras alguna toma.",
                    "Coméntalo en tu farmacia o control médico; si el síntoma es intenso o empeora rápido, acude a urgencias.",
                ],
                anonymous_report_summary_es=_build_anonymous_summary(
                    active_drugs, ["Molestia reportada por el usuario"], cube_hits, timing
                ),
            )

        return PassiveAdrAssessment(
            has_input=True,
            detected_symptoms_es=[],
            triage_level="unmatched_general",
            headline_es="Esta molestia no coincide de forma directa con los efectos típicos de tu lista actual",
            explanation_es=(
                "Con las palabras ingresadas no identifico una señal clásica de alerta ni un efecto adverso habitual ligado directamente "
                "a los medicamentos de tu esquema. Aun así, cualquier molestia nueva, persistente o que te preocupe merece valoración médica "
                "(puede tener otra causa distinta a los medicamentos o ser una reacción poco frecuente)."
            ),
            plausible_causes=[],
            do_not_stop_drugs_es=do_not_stop[:5],
            next_steps_es=[
                "No suspendas tus medicamentos crónicos por cuenta propia.",
                "Si la molestia continúa o empeora, consúltala con un profesional de salud llevando la lista completa de tus cajas.",
                f"Ante dificultad para respirar, dolor de pecho, desmayo, sangrado o hinchazón facial, acude de inmediato a urgencias ({emergency_num}).",
            ],
            anonymous_report_summary_es=_build_anonymous_summary(
                active_drugs, ["Molestia no clasificada en catálogo pasivo"], [], timing
            ),
        )

    # Case 2: Matched 1+ clinical clusters! Evaluate against active drugs, interactions, ACB & FAERS Cube
    detected_labels = [cl.label_es for cl in matched_clusters]
    causes: list[PassiveAdrCauseItem] = []
    seen_cause_keys: set[str] = set()
    triage_rank = {"urgent_er": 0, "consult_24_48h": 1, "expected_monitor": 2, "unmatched_general": 3}
    worst_triage: TriageLevel = "expected_monitor"
    next_steps: list[str] = []

    # has_dark_urine_phrase & has_orange_urine_phrase already computed affirmatively above!

    for cl in matched_clusters:
        cl_triage: TriageLevel = cl.base_triage
        matched_inns = [inn for inn in active_inns if inn in cl.known_drugs]

        # Clinical nuance 1: Benign bismuth/iron dark stools vs real GI bleeding!
        if cl.code == "gi_bleeding_melena":
            has_bleed_drugs = bool(active_inns & (cl.known_drugs - cl.expected_harmless_drugs))
            has_harmless_dark = bool(active_inns & cl.expected_harmless_drugs)
            has_red_blood = any(k in normalized_full for k in ("sangre", "vomito"))
            if has_harmless_dark and not has_bleed_drugs and not has_red_blood:
                cl_triage = "expected_monitor"

        # Clinical nuance 2: Phenazopyridine/Rifampin harmless orange urine vs anticoag/statin dark/red urine!
        if cl.code == "orange_or_dark_urine":
            has_orange_drug = bool(active_inns & {"phenazopyridine", "rifampin"})
            if has_orange_urine_phrase and has_orange_drug and not has_dark_urine_phrase:
                cl_triage = "expected_monitor"
            elif bool(active_inns & cl.urgent_drugs) or has_dark_urine_phrase:
                cl_triage = "urgent_er"

        # Clinical nuance 3: Myopathy + dark urine OR urgent drugs (colchicine diarrhea / allopurinol rash / lamotrigine rash / isotretinoin+doxy headache)
        if cl.code == "myopathy_muscle_pain" and has_dark_urine_phrase and matched_inns:
            cl_triage = "urgent_er"
        if cl.urgent_drugs and bool(active_inns & cl.urgent_drugs):
            if cl.code in ("diarrhea_gi", "rash_itching_mild"):
                cl_triage = "urgent_er"
            elif cl.code == "headache_flushing" and "isotretinoin" in active_inns and bool(active_inns & {"doxycycline", "tetracycline"}):
                cl_triage = "urgent_er"

        # Clinical nuance 4: Tendon pain is urgent especially if fluoroquinolone is active
        if cl.code == "tendon_pain" and not bool(active_inns & {"ciprofloxacin", "levofloxacin"}):
            cl_triage = "consult_24_48h"

        if triage_rank[cl_triage] < triage_rank[worst_triage]:
            worst_triage = cl_triage

        # Add matched active drugs
        for inn in sorted(matched_inns):
            drug = active_by_en[inn]
            key = f"{cl.code}:{inn}"
            if key in seen_cause_keys:
                continue
            seen_cause_keys.add(key)
            is_harmless = (
                inn in cl.expected_harmless_drugs
                and cl_triage != "urgent_er"
                and not (cl.code == "gi_bleeding_melena" and any(k in normalized_full for k in ("sangre", "vomito")))
            )
            causes.append(
                PassiveAdrCauseItem(
                    source_label_es=drug.inn_es,
                    inn_en=inn,
                    likelihood="high_known",
                    is_expected_harmless=is_harmless,
                    never_stop_abruptly=(drug.discontinuation_class == "never_stop_abruptly"),
                    explanation_es=(
                        f"Efecto esperado y habitualmente inofensivo con {drug.inn_es}. {cl.mechanism_template_es}"
                        if is_harmless
                        else f"Asociación descrita con {drug.inn_es}. {cl.mechanism_template_es}"
                    ),
                )
            )

        # Add relevant active DDI explanations only when the DDI is major OR clinically overlaps this symptom!
        for inter in interactions:
            inter_inns = set(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
            if not (inter_inns & set(matched_inns)):
                continue
            if inter.severity == "major":
                relevant_ddi = True
            elif inter.severity == "moderate":
                inter_haystack = _norm(
                    " ".join(
                        [
                            inter.title_es,
                            inter.patient_title_es,
                            inter.patient_summary_es,
                            *inter.red_flag_symptoms_es,
                            *inter.symptoms_to_watch_es,
                        ]
                    )
                )
                relevant_ddi = bool(cl.faers_keywords) and any(kw in inter_haystack for kw in cl.faers_keywords)
            else:
                relevant_ddi = False
            if relevant_ddi:
                ikey = f"ddi:{inter.finding_id}"
                if ikey not in seen_cause_keys:
                    seen_cause_keys.add(ikey)
                    causes.append(
                        PassiveAdrCauseItem(
                            source_label_es=f"Cruce: {inter.drug_a_es} + {inter.drug_b_es}",
                            inn_en=None,
                            likelihood="interaction_driven",
                            is_expected_harmless=False,
                            never_stop_abruptly=False,
                            explanation_es=(
                                f"Esta interacción activa en tu esquema puede potenciar la molestia: {inter.patient_title_es or inter.title_es}."
                            ),
                        )
                    )

        # Add high ACB burden explanation for dizziness/sedation/anticholinergic symptoms
        if (
            cl.code in ("dizziness_orthostasis_sedation", "anticholinergic_dry_constipation")
            and anticholinergic_burden
            and anticholinergic_burden.total_acb_score >= 3
            and "acb" not in seen_cause_keys
        ):
            seen_cause_keys.add("acb")
            causes.append(
                PassiveAdrCauseItem(
                    source_label_es=f"Carga sedante/anticolinérgica acumulada (puntaje {anticholinergic_burden.total_acb_score})",
                    inn_en=None,
                    likelihood="interaction_driven",
                    is_expected_harmless=False,
                    never_stop_abruptly=False,
                    explanation_es=anticholinergic_burden.patient_summary_es,
                )
            )

        # Dynamic Knowledge Cube FAERS fallback for drugs not in cluster.known_drugs
        if cl.faers_keywords:
            for inn, drug in active_by_en.items():
                if inn in matched_inns:
                    continue
                faers_snap = cube_get_faers(inn, "global_adult")
                if not faers_snap or not isinstance(faers_snap.get("top_reactions"), list):
                    continue
                top_terms = _norm(" ".join(str(r.get("term_es", "")) for r in faers_snap["top_reactions"][:8]))
                if any(kw in top_terms for kw in cl.faers_keywords):
                    fkey = f"cube:{cl.code}:{inn}"
                    if fkey not in seen_cause_keys:
                        seen_cause_keys.add(fkey)
                        causes.append(
                            PassiveAdrCauseItem(
                                source_label_es=drug.inn_es,
                                inn_en=inn,
                                likelihood="possible_cube",
                                is_expected_harmless=False,
                                never_stop_abruptly=(drug.discontinuation_class == "never_stop_abruptly"),
                                explanation_es=f"Reportado en el perfil de farmacovigilancia del Cubo Curado para {drug.inn_es} (señal orientativa; confirmar con tu médico).",
                            )
                        )

        advice = cl.red_flag_advice_es if cl_triage == "urgent_er" and cl.red_flag_advice_es else (cl.general_advice_es or cl.red_flag_advice_es)
        if advice and advice not in next_steps:
            next_steps.append(advice)

    # Sort causes: interaction_driven & high_known first, possible_cube last
    order = {"interaction_driven": 0, "high_known": 1, "possible_cube": 2}
    causes.sort(key=lambda c: (order.get(c.likelihood, 9), c.is_expected_harmless))

    # Build calm, non-diagnostic headline & explanation
    timing_note = (
        " Como comenzó poco después de iniciar o cambiar tu esquema, es especialmente útil comentarlo con tu profesional."
        if timing == "new_after_med"
        else (
            " Como ya lo presentabas antes, puede no deberse al medicamento nuevo, pero igual conviene mencionarlo."
            if timing == "ongoing"
            else ""
        )
    )

    if worst_triage == "urgent_er":
        headline = f"Atención prioritaria: la molestia descrita ({detected_labels[0]}) requiere valoración médica HOY"
        explanation = (
            f"Por precaución, los síntomas que describes merecen evaluación médica rápida (emergencias: {emergency_num}). "
            f"Pascal no diagnostica ni descarta urgencias.{timing_note}"
        )
        next_steps.insert(0, f"Acude hoy a evaluación médica / urgencias ({emergency_num}) llevando tu lista de medicamentos.")
    elif causes and all(c.is_expected_harmless for c in causes):
        headline = f"Efecto esperado y habitualmente inofensivo ({detected_labels[0]})"
        explanation = (
            "Según la evidencia de tu esquema actual, esta señal suele ser esperable y pasajera; en general no requiere suspender el tratamiento, "
            f"salvo que se vuelva intensa o se sume a otras molestias.{timing_note}"
        )
    elif causes:
        headline = f"Posible relación con tu esquema ({detected_labels[0]}): conviene comentarlo en 24–48 h"
        explanation = (
            f"Identifiqué {len(causes)} posible(s) relación(es) descrita(s) con tus medicamentos actuales. "
            f"Esto es orientativo y no confirma la causa: evita suspender tratamientos esenciales sin consultar.{timing_note}"
        )
    else:
        worst_triage = "unmatched_general" if worst_triage != "urgent_er" else "urgent_er"
        headline = f"Molestia identificada ({detected_labels[0]}), sin vínculo habitual directo con tu lista"
        explanation = (
            "No figura entre los efectos adversos más típicos de los medicamentos ingresados, pero puede tener otra causa clínica "
            f"o ser poco frecuente; si persiste o empeora, consúltalo con un médico.{timing_note}"
        )

    if do_not_stop and worst_triage != "urgent_er":
        next_steps.append(
            f"No suspendas de golpe: {', '.join(do_not_stop[:4])} (consulta primero cómo ajustar con seguridad)."
        )

    return PassiveAdrAssessment(
        has_input=True,
        detected_symptoms_es=detected_labels[:4],
        triage_level=worst_triage,
        headline_es=headline,
        explanation_es=explanation,
        plausible_causes=causes[:5],
        do_not_stop_drugs_es=do_not_stop[:5],
        next_steps_es=next_steps[:4],
        anonymous_report_summary_es=_build_anonymous_summary(active_drugs, detected_labels, causes, timing),
    )


def _build_anonymous_summary(
    active_drugs: list[NormalizedDrug],
    detected_labels: list[str],
    causes: list[PassiveAdrCauseItem],
    timing: str,
) -> str:
    timing_es = {
        "new_after_med": "inicio reciente tras cambio/inicio de tratamiento",
        "ongoing": "presente previamente",
        "unclear": "temporalidad no precisada",
    }.get(timing, "no precisada")
    meds_txt = ", ".join(d.inn_es for d in active_drugs if not d.is_paused_by_md) or "Sin lista"
    causes_txt = ", ".join(c.source_label_es for c in causes[:3]) if causes else "sin coincidencia directa en catálogo"
    return (
        "Resumen anónimo para consulta médica o notificación RAM (0% datos personales):\n"
        f"• Medicamentos activos: {meds_txt}\n"
        f"• Molestia clasificada: {', '.join(detected_labels) or 'reportada en texto libre'} ({timing_es})\n"
        f"• Posibles fármacos/cruces relacionados en Cubo Pascal: {causes_txt}"
    )
