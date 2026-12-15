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
import unicodedata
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

def _strip_diacritics_adr(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.replace("ß", "ss"))
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


_CLAUSE_SPLIT_RE = re.compile(r"[,.;\n]+|\b(?:pero|aunque|excepto|but|except|mas|porem|exceto)\b")
_NEGATION_RE = re.compile(r"\b(?:no|sin|ni|ningun|ninguna|nunca|nada de|tampoco|not|without|never|neither|nao|sem|nenhum|nenhuma)\s+(?:\w+\s+){0,2}$")

# Multilingual EN/PT -> canonical ES symptom phrase bridge (preserves negations & clause boundaries!)
_MULTILINGUAL_ADR_BRIDGE: tuple[tuple[str, str], ...] = (
    # English everyday phrases -> canonical Spanish phrases matched by lexicon
    ("dark urine", "orina oscura"),
    ("tea colored urine", "orina color te oscuro"),
    ("cola colored urine", "orina color te oscuro"),
    ("brown urine", "orina oscura"),
    ("orange urine", "orina naranja"),
    ("muscle pain", "dolor muscular"),
    ("muscle aches", "dolor muscular"),
    ("muscle ache", "dolor muscular"),
    ("muscle weakness", "debilidad muscular"),
    ("muscle cramps", "calambres musculares"),
    ("sore throat", "dolor de garganta"),
    ("mouth ulcers", "llagas en la boca"),
    ("mouth sores", "llagas en la boca"),
    ("high fever", "fiebre"),
    ("fever", "fiebre"),
    ("chills", "escalofrios"),
    ("bleeding gums", "sangrado de encias"),
    ("nosebleed", "sangrado de nariz"),
    ("black stools", "heces negras"),
    ("tarry stools", "heces negras"),
    ("dark stools", "heces oscuras"),
    ("dark stool", "heces oscuras"),
    ("bruising", "moretones"),
    ("bruises", "moretones"),
    ("bleeding", "sangrado"),
    ("fainting", "desmayo"),
    ("passed out", "desmayo"),
    ("palpitations", "palpitaciones"),
    ("racing heart", "corazon acelerado"),
    ("slow pulse", "pulso lento"),
    ("shortness of breath", "falta de aire"),
    ("trouble breathing", "dificultad para respirar"),
    ("wheezing", "silbidos en el pecho"),
    ("dry cough", "tos seca"),
    ("cough", "tos"),
    ("dizziness", "mareo"),
    ("dizzy", "mareo"),
    ("lightheaded", "mareo"),
    ("drowsiness", "somnolencia"),
    ("drowsy", "somnoliento"),
    ("sleepy", "somnoliento"),
    ("swollen ankles", "tobillos hinchados"),
    ("swollen legs", "piernas hinchadas"),
    ("swollen lips", "labios hinchados"),
    ("swollen face", "cara hinchada"),
    ("hives", "ronchas"),
    ("skin rash", "sarpullido"),
    ("rash", "sarpullido"),
    ("itching", "picazon"),
    ("headache", "dolor de cabeza"),
    ("stomach pain", "dolor de estomago"),
    ("heartburn", "acidez"),
    ("nausea", "nauseas"),
    ("vomiting", "vomitos"),
    ("watery diarrhea", "diarrea acuosa"),
    ("diarrhea", "diarrea"),
    ("constipation", "estrenimiento"),
    ("metallic taste", "sabor metalico"),
    ("dry mouth", "boca seca"),
    ("blurred vision", "vision borrosa"),
    ("tremor", "temblor"),
    ("shaking", "temblor"),
    ("agitation", "agitacion"),
    ("confusion", "confusion"),
    ("insomnia", "insomnio"),
    ("yellow eyes", "ojos amarillos"),
    ("yellow skin", "piel amarilla"),
    # Portuguese everyday phrases -> canonical Spanish phrases
    ("urina escura", "orina oscura"),
    ("urina cor de cha", "orina color te oscuro"),
    ("urina laranja", "orina naranja"),
    ("dor muscular", "dolor muscular"),
    ("dores musculares", "dolor muscular"),
    ("fraqueza muscular", "debilidad muscular"),
    ("caimbras", "calambres"),
    ("dor de garganta", "dolor de garganta"),
    ("feridas na boca", "llagas en la boca"),
    ("febre", "fiebre"),
    ("calafrios", "escalofrios"),
    ("sangramento gengival", "sangrado de encias"),
    ("sangramento", "sangrado"),
    ("fezes pretas", "heces negras"),
    ("fezes escuras", "heces oscuras"),
    ("manchas roxas", "moretones"),
    ("hematomas", "moretones"),
    ("desmaio", "desmayo"),
    ("palpitacoes", "palpitaciones"),
    ("falta de ar", "falta de aire"),
    ("chiado no peito", "silbidos en el pecho"),
    ("tosse seca", "tos seca"),
    ("tosse", "tos"),
    ("tontura", "mareo"),
    ("tonturas", "mareo"),
    ("sonolencia", "somnolencia"),
    ("tornozelos inchados", "tobillos hinchados"),
    ("pernas inchadas", "piernas hinchadas"),
    ("inchaco", "hinchazon"),
    ("manchas na pele", "sarpullido"),
    ("coceira", "picazon"),
    ("dor de cabeca", "dolor de cabeza"),
    ("dor de estomago", "dolor de estomago"),
    ("azia", "acidez"),
    ("nausea", "nauseas"),
    ("vomitos", "vomitos"),
    ("diarreia aquosa", "diarrea acuosa"),
    ("diarreia", "diarrea"),
    ("prisao de ventre", "estrenimiento"),
    ("gosto metalico", "sabor metalico"),
    ("boca seca", "boca seca"),
    ("visao borrada", "vision borrosa"),
    ("olhos amarelados", "ojos amarillos"),
    ("pele amarelada", "piel amarilla"),
    ("insonia", "insomnio"),
    ("agitacao", "agitacion"),
    ("confusao", "confusion"),
)


def _bridge_multilingual_symptom_text(normalized_text: str) -> str:
    out = normalized_text
    for src, dst in _MULTILINGUAL_ADR_BRIDGE:
        if src in out:
            out = re.sub(rf"\b{re.escape(src)}\b", dst, out)
    return out
_DARK_URINE_RE = re.compile(
    r"\b(?:orina|pipi|pis|meo)\b[^.,;]{0,24}\b(?:oscur[ao]s?|marron|cafe|te|cola|coca|roj[ao]s?|sangre)\b"
)
_ORANGE_URINE_RE = re.compile(
    r"\b(?:orina|pipi|pis|meo)\b[^.,;]{0,20}\b(?:naranja|anaranjad[ao]s?)\b"
)
_BRADYCARDIA_NUM_RE = re.compile(
    r"\b(?:pulso|latidos|pulsaciones|fc|frecuencia cardiaca|corazon)\b[^.,;]{0,24}\b(?:[234]\d)\b"
)
_MILD_FAST_HEART_RE = re.compile(
    r"\b(?:corazon|pulso)\s+(?:\w+\s+){0,3}(?:acelerad[oa]|rapido|fuerte|palpitando)\b"
)
_CLZ_ILEUS_RE = re.compile(
    r"\b(?:[3-9]|1\d|tres|cuatro|cinco|seis|siete|varios)\s+dias\s+sin\s+"
    r"(?:ir\s+al\s+bano|defecar|evacuar|hacer\s+(?:caca|popo|deposicion(?:es)?))\b"
)
_FEVER_RE = re.compile(
    r"\b(?:fiebre|febricula|calentura|3[89](?:[.,]\d)?|40(?:[.,]\d)?)\b"
)
_SORE_THROAT_MUCOSITIS_RE = re.compile(
    r"\b(?:dolor de garganta|garganta|placas|amigdalas|anginas|llagas|ulceras en la boca|"
    r"mucositis|escalofrios|aftas|odinofagia)\b"
)
_NEXT_DAY_DROWSY_RE = re.compile(
    r"\b(?:sueno\s+al\s+dia\s+siguiente|resaca\s+al\s+dia\s+siguiente|"
    r"dormid[oa]\s+(?:todo\s+el\s+dia|al\s+dia\s+siguiente|en\s+la\s+manana)|"
    r"muy\s+dormid[oa]|adormilad[oa]|somnolient[oa]|me\s+da\s+sueno)\b"
)
_BRONCHOSPASM_RE = re.compile(
    r"\b(?:me\s+silba\s+el\s+pecho|silba\s+el\s+pecho|silbidos?\s+en\s+el\s+pecho|"
    r"pitos?\s+en\s+el\s+pecho|sibilancias|pecho\s+apretado|cierre\s+de\s+pecho|"
    r"crisis\s+de\s+asma|broncoespasmo)\b"
)
_OBSTETRIC_VISUAL_RE = re.compile(
    r"\b(?:lucecitas|destellos|fotopsias|vision\s+borrosa|veo\s+borroso|manchas\s+en\s+la\s+vista|escotomas)\b"
)
_OBSTETRIC_EDEMA_RE = re.compile(
    r"\b(?:cara\s+hinchada|manos\s+hinchadas|hinchazon\s+de\s+(?:cara|manos|parpados)|"
    r"pies\s+muy\s+hinchados|se\s+me\s+hincho\s+la\s+cara|se\s+me\s+hincharon\s+las\s+manos|"
    r"edema\s+(?:facial|de\s+manos|generalizado))\b"
)
_OBSTETRIC_EPIGASTRIC_BP_RE = re.compile(
    r"\b(?:boca\s+del\s+estomago|epigastrio|debajo\s+de\s+las\s+costillas|"
    r"tension\s+alta|presion\s+alta|sangrado\s+vaginal|no\s+se\s+mueve\s+el\s+bebe)\b"
)
_TREMOR_RE = re.compile(
    r"\b(?:temblor|temblores|tiemblan\s+las\s+manos|me\s+tiemblan|tembloroso|temblorosa)\b"
)
_MYOPATHY_FLEX_RE = re.compile(
    r"\b(?:duelen|dolor|debilidad|calambres?)\s+(?:\w+\s+){0,3}(?:musculos?|piernas?|muslos?|pantorrillas?)\b"
)

_MYELOTOXIC_DRUGS = frozenset({
    "methimazole", "metamizole", "clozapine", "methotrexate",
    "azathioprine", "capecitabine", "fluorouracil", "carbamazepine",
    "sulfamethoxazole", "trimethoprim",
})
_PPI_GI_PROTECTORS = frozenset({
    "omeprazole", "esomeprazole", "pantoprazole", "rabeprazole",
    "lansoprazole", "famotidine", "sucralfate",
})
_CUBE_STOPWORDS = frozenset({
    "dolor", "mucho", "mucha", "muchos", "poco", "poca", "algo", "tengo", "tiene",
    "siento", "siente", "hace", "dias", "desde", "toma", "tomo", "tome", "tomar",
    "medicamento", "medicamentos", "pastilla", "pastillas", "cuando", "despues",
    "antes", "todo", "toda", "todos", "esta", "este", "esto", "para", "como",
    "pero", "porque", "puede", "estoy", "noto", "nota", "lleva", "llevo", "solo",
    "casi", "nada", "bien", "peor", "mejor", "fuerte", "leve", "grave", "otro",
    "otra", "otros", "otras", "cada", "veces", "noche", "manana", "tarde", "ayer",
    "hoy", "semana", "semanas", "meses", "unos", "unas", "muy", "mas", "menos",
    "aqui", "donde", "cuerpo", "persona", "paciente", "mama", "papa", "abuelo", "abuela",
})


def _extract_affirmative_words(clauses: list[str]) -> list[str]:
    """Extract non-negated, non-stopword tokens >=4 chars across clauses for Cube fallback."""
    out: list[str] = []
    seen: set[str] = set()
    for clause in clauses:
        for m in re.finditer(r"\b[a-z0-9\-]{4,}\b", clause):
            w = m.group(0)
            if w in _CUBE_STOPWORDS or w in seen:
                continue
            prefix = clause[: m.start()].strip()
            if prefix and _NEGATION_RE.search(prefix + " "):
                continue
            seen.add(w)
            out.append(w)
    return out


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
    cleaned = _strip_diacritics_adr(text.strip().lower())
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
        code="pediatric_fever_lethargy",
        label_es="Fiebre con somnolencia marcada o decaimiento en lactante / niño (urgencia pediátrica)",
        phrases=("fiebre y muy dormido", "fiebre y muy dormida", "bebe muy dormido", "lactante muy dormido", "nino muy dormido", "fiebre con letargia"),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "diphenhydramine", "chlorpheniramine", "dexchlorpheniramine", "doxylamine",
            "hydroxyzine", "dextromethorphan", "codeine", "acetaminophen", "ibuprofen",
        }),
        mechanism_template_es="En lactantes y niños pequeños, fiebre acompañada de somnolencia marcada, decaimiento o dificultad para despertar es una señal de alerta pediátrica urgente (y puede agravarse gravemente por antihistamínicos sedantes como difenhidramina/clorfenamina, contraindicados en menores de 2–6 años).",
        red_flag_advice_es="URGENCIA PEDIÁTRICA HOY: acude de inmediato a urgencias pediátricas para valoración clínica. NO administres más dosis de antihistamínicos ni anticatarrales sedantes (como difenhidramina).",
        faers_keywords=("somnolencia", "sedacion", "letargia", "depresion respiratoria"),
    ),
    PassiveSymptomCluster(
        code="intracranial_hypertension",
        label_es="Cefalea intensa con visión borrosa (sospecha de hipertensión intracraneal / pseudotumor cerebri)",
        phrases=("hipertension intracraneal", "pseudotumor cerebri", "cefalea intensa y vision borrosa", "dolor de cabeza fuerte y vision borrosa"),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({"isotretinoin", "doxycycline", "tetracycline"}),
        mechanism_template_es="La combinación de Isotretinoína con tetraciclinas (doxiciclina/tetraciclina) está CONTRAINDICADA porque puede disparar la presión dentro del cráneo (pseudotumor cerebri), manifestándose con cefalea intensa, visión borrosa/doble o zumbidos y riesgo de daño visual permanente.",
        red_flag_advice_es="URGENCIA HOY: acude de inmediato a urgencias para evaluación neurológica y de fondo de ojo; suspende de inmediato la combinación (no tomes la siguiente dosis de doxiciclina/isotretinoína hasta valoración médica de hoy).",
        faers_keywords=("hipertension intracraneal", "pseudotumor", "cefalea", "vision borrosa"),
    ),
    PassiveSymptomCluster(
        code="obstetric_preeclampsia",
        label_es="Señal de alarma en el embarazo (posible preeclampsia / emergencia obstétrica)",
        phrases=("preeclampsia", "eclampsia", "no se mueve el bebe", "sangrado vaginal"),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "lisinopril", "enalapril", "ramipril", "perindopril", "losartan", "valsartan",
            "ibuprofen", "naproxen", "diclofenac", "dexketoprofen",
        }),
        mechanism_template_es="En el embarazo, cefalea intensa, ver lucecitas/visión borrosa, hinchazón de cara o manos, dolor en la boca del estómago o presión alta son señales de alarma obstétrica prioritaria (posible preeclampsia) que superan cualquier efecto menor de medicamentos.",
        red_flag_advice_es="EMERGENCIA OBSTÉTRICA: acude HOY DE INMEDIATO a urgencias maternidad/obstetricia para control de presión arterial, orina y bienestar fetal. No te automediques con analgésicos para esperar.",
        faers_keywords=("hipertension", "edema", "cefalea"),
    ),
    PassiveSymptomCluster(
        code="agranulocytosis_febrile_neutropenia",
        label_es="Fiebre con dolor de garganta/placas o sospecha de bajada grave de defensas (agranulocitosis/neutropenia)",
        phrases=("agranulocitosis", "neutropenia febril", "bajada de defensas con fiebre"),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=_MYELOTOXIC_DRUGS,
        mechanism_template_es="Con medicamentos que pueden bajar los glóbulos blancos (metimazol/tiamazol, metamizol, clozapina, metotrexato, azatioprina, capecitabina, carbamazepina o cotrimoxazol), la fiebre con dolor de garganta, placas, llagas en la boca o escalofríos puede ser una agranulocitosis o neutropenia febril potencialmente mortal.",
        red_flag_advice_es="URGENCIA HOY: acude de inmediato a urgencias para un hemograma con recuento de neutrófilos (RAN) y NO tomes la siguiente dosis del medicamento sospechoso hasta tener el resultado médico.",
        faers_keywords=("agranulocitosis", "neutropenia", "pancitopenia", "mielosupresion", "infeccion", "mucositis"),
    ),
    PassiveSymptomCluster(
        code="clozapine_ileus",
        label_es="Estreñimiento grave prolongado o sospecha de íleo intestinal (Clozapina / anticolinérgicos)",
        phrases=("ileo paralitico", "obstruccion intestinal", "no paso gases y duele la panza"),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "clozapine", "olanzapine", "quetiapine", "amitriptyline", "oxybutynin",
            "tramadol", "morphine", "oxycodone", "fentanyl", "verapamil",
        }),
        mechanism_template_es="La clozapina (especialmente si sus niveles suben por fluvoxamina o ciprofloxacino) puede paralizar gravemente el intestino (íleo paralítico), una emergencia médica con riesgo vital que suele empezar como varios días sin evacuar + dolor o distensión abdominal.",
        red_flag_advice_es="URGENCIA HOY: acude de inmediato a urgencias (y avisa al psiquiatra) para evaluación abdominal; no tomes la siguiente dosis de clozapina hasta valoración médica si hay dolor abdominal, fiebre o vómitos.",
        faers_keywords=("estrenimiento", "ileo", "obstruccion", "clozapina"),
    ),
    PassiveSymptomCluster(
        code="tacrolimus_neurotoxicity_diarrhea",
        label_es="Diarrea y/o temblor en usuario de Tacrolimus (sospecha de toxicidad por aumento de niveles)",
        phrases=("toxicidad por tacrolimus",),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({"tacrolimus", "mycophenolate", "nirmatrelvir/ritonavir", "clarithromycin", "fluconazole"}),
        mechanism_template_es="En personas trasplantadas con Tacrolimus, la diarrea paradójicamente AUMENTA los niveles de tacrolimus en sangre (por pérdida del metabolismo intestinal CYP3A4/P-gp), precipitando neurotoxicidad (temblor, confusión) y daño renal agudo.",
        red_flag_advice_es="Contacta HOY a tu unidad de trasplante o urgencias para medir nivel valle de Tacrolimus (C0), creatinina y potasio, e hidratación. Nunca suspendas el inmunosupresor por tu cuenta sin orden del equipo de trasplante.",
        faers_keywords=("tacrolimus", "temblor", "diarrea", "neurotoxicidad", "nefrotoxicidad"),
    ),
    PassiveSymptomCluster(
        code="bronchospasm_wheezing",
        label_es="Silbidos en el pecho, pitos al respirar o broncoespasmo",
        phrases=(
            "me silba el pecho", "silba el pecho", "silbidos en el pecho", "silbido en el pecho",
            "pitos en el pecho", "sibilancias", "pecho apretado", "crisis de asma", "broncoespasmo",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "timolol", "propranolol", "carvedilol", "atenolol", "bisoprolol", "metoprolol",
            "ibuprofen", "naproxen", "diclofenac", "dexketoprofen", "ketorolac", "aspirin",
            "metamizole",
        }),
        mechanism_template_es="Los betabloqueantes (incluso en colirio ocular como timolol/Xalacom® por absorción sistémica) y los AINEs/aspirina pueden desencadenar cierre bronquial (broncoespasmo) y bloquear el efecto del inhalador de rescate.",
        red_flag_advice_es="Señal respiratoria prioritaria: acude HOY a urgencias si notas silbidos persistentes o falta de aire (avisa al médico si usas colirios con timolol o betabloqueantes).",
        faers_keywords=("broncoespasmo", "asma", "sibilancias", "falta de aire", "timolol"),
    ),
    PassiveSymptomCluster(
        code="delirium_acute_confusion",
        label_es="Confusión aguda, desorientación o alucinaciones (posible delirium farmacológico)",
        phrases=(
            "confundido", "confundida", "muy confundido", "muy confundida", "confusion",
            "desorientado", "desorientada", "desorientacion", "delirio", "delirium",
            "habla incoherencias", "alucinaciones", "ve cosas", "no reconoce", "no sabe donde esta",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "oxybutynin", "solifenacin", "amitriptyline", "doxylamine", "chlorpheniramine",
            "diphenhydramine", "hydroxyzine", "pridinol", "cyclobenzaprine", "scopolamine butylbromide", "pargeverine",
            "tramadol", "codeine", "morphine", "oxycodone", "fentanyl", "tapentadol", "buprenorphine", "hydrocodone",
            "diazepam", "clonazepam", "lorazepam", "alprazolam", "lormetazepam", "zolpidem", "zopiclone", "clobazam",
            "clozapine", "quetiapine", "olanzapine", "levomepromazine", "chlorpromazine",
            "pregabalin", "gabapentin", "digoxin", "lithium",
            "tacrolimus", "prednisone", "ciprofloxacin", "levofloxacin",
        }),
        mechanism_template_es="La confusión o desorientación aguda (especialmente en adultos mayores) suele precipitarse por carga anticolinérgica acumulada (doxilamina, pridinol, oxibutinina), opioides (tramadol), benzodiacepinas, infecciones o alteración renal/electrolítica.",
        red_flag_advice_es="Requiere valoración médica HOY en urgencias (lleva la lista completa de medicamentos y frascos OTC). No des dosis adicionales de sedantes, relajantes musculares ni somníferos sin receta.",
        faers_keywords=("confusion", "delirio", "anticolinergico", "sedacion", "somnolencia"),
    ),
    PassiveSymptomCluster(
        code="urinary_retention_urgent",
        label_es="Imposibilidad de orinar o retención urinaria aguda",
        phrases=(
            "no logra orinar", "no puede orinar", "no orina", "sin poder orinar",
            "retencion urinaria", "retencion de orina", "lleva horas sin orinar",
            "vejiga llena y no orina", "no puedo orinar",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "oxybutynin", "solifenacin", "amitriptyline", "doxylamine", "chlorpheniramine",
            "hydroxyzine", "pridinol", "cyclobenzaprine", "scopolamine butylbromide", "pargeverine",
            "tramadol", "morphine", "oxycodone", "fentanyl", "clozapine", "olanzapine", "quetiapine",
            "pseudoephedrine", "phenylephrine", "tiotropium", "flecainide",
        }),
        mechanism_template_es="La imposibilidad aguda para orinar (retención urinaria) es una urgencia frecuente al acumular anticolinérgicos (doxilamina, pridinol, antihistamínicos, antiespasmódicos), opioides o descongestionantes, especialmente en adultos mayores.",
        red_flag_advice_es="Acude HOY a urgencias para valoración y vaciamiento vesical seguro; suspende de inmediato somníferos o antiespasmódicos de venta libre hasta valoración médica.",
        faers_keywords=("retencion urinaria", "orinar", "anticolinergico"),
    ),
    PassiveSymptomCluster(
        code="esophageal_pill_injury",
        label_es="Dolor retroesternal o dolor al tragar (posible irritación/úlcera esofágica por pastilla)",
        phrases=(
            "dolor al tragar", "me duele al tragar", "ardor al tragar", "dolor retroesternal",
            "dolor detras del pecho", "se me quedo pegada la pastilla", "pastilla atascada",
            "odinofagia",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "alendronate", "risedronate", "ibandronate", "doxycycline", "tetracycline",
            "potassium chloride", "ferrous sulfate", "ibuprofen", "naproxen", "diclofenac", "aspirin",
        }),
        mechanism_template_es="Los bisfosfonatos (alendronato), doxiciclina, potasio y AINEs pueden lesionar o ulcerar el esófago si no se tragan con abundante agua permaneciendo erguido al menos 30 minutos (además, todo dolor retroesternal exige descartar causa cardíaca).",
        red_flag_advice_es="Consulta HOY en urgencias para descartar tanto causa cardíaca como esofagitis/úlcera; no tomes otra dosis de alendronato o doxiciclina hasta valoración médica.",
        faers_keywords=("esofagitis", "esofago", "ulcera", "alendronato", "doxiciclina"),
    ),
    PassiveSymptomCluster(
        code="anaphylaxis_airway",
        label_es="Hinchazón de cara/labios/lengua o dificultad para respirar",
        phrases=(
            "hinchazon de labios", "labios hinchados", "lengua hinchada", "cara hinchada",
            "parpados hinchados", "garganta cerrada", "se me cierra la garganta",
            "no puedo respirar", "dificultad para respirar", "me falta el aire", "ahogo",
            "falta de aire",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "amoxicillin", "clavulanic acid", "cefadroxil", "cephalexin", "ibuprofen",
            "naproxen", "diclofenac", "ketorolac", "dexketoprofen", "metamizole", "aspirin",
            "enalapril", "ramipril", "lisinopril", "perindopril", "sacubitril/valsartan",
            "sulfamethoxazole", "trimethoprim", "propranolol", "allopurinol", "carbamazepine", "lamotrigine",
        }),
        mechanism_template_es="Puede corresponder a una reacción alérgica aguda o angioedema (también descrito con IECA como enalapril/ramipril/lisinopril o AINEs/antibióticos).",
        red_flag_advice_es="Señal de atención prioritaria: busca evaluación médica de urgencias de inmediato y no tomes otra dosis del medicamento sospechoso hasta que te evalúen.",
        faers_keywords=("falta de aire", "hipersensibilidad", "urticaria", "angioedema"),
    ),
    PassiveSymptomCluster(
        code="gi_bleeding_melena",
        label_es="Heces negras/oscuras, vómito con sangre o sangrado digestivo",
        phrases=(
            "heces negras", "caca negra", "deposiciones negras", "popó negro", "popo negro",
            "materia fecal negra", "heces oscuras", "deposiciones oscuras", "caca oscura", "popo oscuro",
            "heces verdosas", "alquitran", "vomito con sangre", "vomite sangre",
            "sangre al vomitar", "sangre en las heces", "sangre al defecar", "sangre en la caca",
            "posos de cafe",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "ibuprofen", "naproxen", "diclofenac", "ketoprofen", "dexketoprofen", "ketorolac",
            "meloxicam", "celecoxib", "etoricoxib", "nimesulide", "lysine clonixinate", "aspirin",
            "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin",
            "clopidogrel", "ticagrelor", "prasugrel", "prednisone", "prednisolone",
            "methylprednisolone", "deflazacort", "dexamethasone", "sertraline", "fluoxetine",
            "escitalopram", "citalopram", "paroxetine", "venlafaxine", "duloxetine", "desvenlafaxine",
            "bismuth subcitrate", "bismuth subsalicylate", "ferrous sulfate",
        }),
        expected_harmless_drugs=frozenset({"bismuth subcitrate", "bismuth subsalicylate", "ferrous sulfate"}),
        mechanism_template_es="Los antiinflamatorios, anticoagulantes, antiagregantes y corticoides aumentan el riesgo de irritación o sangrado digestivo (nota: el hierro y el bismuto también oscurecen las heces de forma inofensiva, pero nunca debe asumirse si hay dolor, mareo o sangrado rojo).",
        red_flag_advice_es="Si notas heces muy negras y pastosas, sangre roja o vómitos oscuros —especialmente con mareo o dolor de estómago— acude hoy a urgencias.",
        faers_keywords=("sangrado", "hemorragia", "heces negras", "melena"),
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
            "metamizole", "piroxicam", "meloxicam", "abacavir", "methotrexate",
        }),
        mechanism_template_es="Algunas reacciones cutáneas con fiebre, ampollas o llagas en mucosas pueden corresponder a hipersensibilidad cutánea grave (SJS/DRESS) o toxicidad grave de mucosas.",
        red_flag_advice_es="Evalúa HOY en urgencias. No tomes nuevas dosis del fármaco sospechoso hasta valoración médica.",
        faers_keywords=("stevens-johnson", "dress", "erupcion", "mucositis"),
    ),
    PassiveSymptomCluster(
        code="chest_pain_syncope",
        label_es="Dolor en el pecho, desmayo o pulso muy lento/alterado",
        phrases=(
            "dolor de pecho", "dolor en el pecho", "opresion en el pecho", "me desmaye",
            "desmayo", "perdida de conocimiento", "sincope", "palpitaciones muy fuertes",
            "corazon muy lento", "pulso muy lento", "pulso lento", "latidos lentos",
            "bradicardia", "corazon acelerado",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "sildenafil", "tadalafil", "isosorbide mononitrate", "nitroglycerin", "nicorandil",
            "ergotamine", "sumatriptan", "amiodarone", "flecainide", "digoxin", "ivabradine", "diltiazem",
            "verapamil", "bisoprolol", "atenolol", "metoprolol", "carvedilol", "propranolol", "timolol",
            "clarithromycin", "azithromycin", "levofloxacin", "ciprofloxacin", "domperidone",
            "ondansetron", "hydroxyzine", "hydroxychloroquine", "quetiapine", "haloperidol", "clozapine",
            "citalopram", "escitalopram", "phenylephrine", "pseudoephedrine", "caffeine", "methylphenidate",
            "salbutamol", "salmeterol", "cilostazol",
        }),
        mechanism_template_es="Puede asociarse a bradicardia/bloqueo auriculoventricular (p. ej., verapamilo/amiodarona/flecainida/betabloqueantes o colirio de timolol), bajada brusca de presión, alteración del ritmo QT o efecto vasoconstrictor/estimulante.",
        red_flag_advice_es="Dolor de pecho, desmayo, pulso <50 lpm o palpitaciones intensas requieren valoración médica urgente HOY (electrocardiograma).",
        faers_keywords=("qt", "palpitaciones", "bradicardia", "taquicardia", "hipotension", "bloqueo", "arritmia"),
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
            "somnolencia extrema",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({
            "morphine", "oxycodone", "fentanyl", "tapentadol", "tramadol", "codeine", "buprenorphine", "hydrocodone",
            "diazepam", "clonazepam", "lorazepam", "alprazolam", "bromazepam", "lormetazepam",
            "clorazepate", "clotiazepam", "clobazam", "zolpidem", "zopiclone", "pregabalin", "gabapentin",
            "baclofen", "tizanidine", "quetiapine", "olanzapine", "clozapine", "levomepromazine", "chlorpromazine",
            "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "hydroxyzine", "doxylamine", "pridinol",
        }),
        mechanism_template_es="Señal de sedación excesiva del sistema nervioso central (especialmente al combinar opioides, benzodiacepinas, clozapina, gabapentinoides o alcohol).",
        red_flag_advice_es="Si la persona presenta somnolencia extrema, cuesta despertarla o respira lento, acude a urgencias de inmediato.",
        faers_keywords=("somnolencia", "confusion", "sedacion", "respiracion"),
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
            "methimazole",
        }),
        mechanism_template_es="La coloración amarilla en ojos o piel puede indicar inflamación hepática (o hemólisis en personas con deficiencia de G6PD).",
        red_flag_advice_es="Requiere evaluación médica y exámenes de sangre el mismo día.",
        faers_keywords=("enzimas hepaticas", "hepatica", "ictericia", "bilirrubina"),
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
            "sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine", "fluvoxamine",
            "venlafaxine", "duloxetine", "desvenlafaxine", "tramadol", "tapentadol",
            "fentanyl", "dextromethorphan", "st johns wort", "sumatriptan", "mirtazapine",
            "trazodone", "amitriptyline", "cyclobenzaprine", "lithium", "haloperidol", "risperidone",
        }),
        mechanism_template_es="Puede corresponder a exceso de actividad serotoninérgica (al sumar fármacos sobre serotonina) o reacción neuromuscular grave.",
        red_flag_advice_es="Acude hoy a evaluación médica en urgencias.",
        faers_keywords=("serotoninergico", "temblor", "agitacion"),
    ),
    # --- TIER 2 & 3: HIGH-FREQUENCY OUTPATIENT ADRs (24-48h vs Expected Monitor) ---
    PassiveSymptomCluster(
        code="palpitations_bp_spike",
        label_es="Palpitaciones leves, pulso algo acelerado o subida de tensión arterial",
        phrases=(
            "corazon un poco acelerado", "pulso un poco acelerado", "palpitaciones",
            "taquicardia", "pulso rapido", "tension alta", "presion alta",
            "me sube la tension", "me sube la presion", "subida de tension", "subida de presion",
            "tension elevada", "presion elevada", "tension mas alta", "presion mas alta",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "pseudoephedrine", "phenylephrine", "caffeine", "salbutamol", "salmeterol",
            "ibuprofen", "naproxen", "diclofenac", "dexketoprofen", "ketorolac", "etoricoxib",
            "celecoxib", "meloxicam", "prednisone", "prednisolone", "methylprednisolone",
            "dexamethasone", "levothyroxine", "methylphenidate", "bupropion", "venlafaxine",
            "duloxetine", "ergotamine", "sumatriptan", "clozapine", "amiodarone", "flecainide",
        }),
        mechanism_template_es="Los descongestionantes orales (pseudoefedrina/fenilefrina), cafeína, broncodilatadores y AINEs pueden acelerar el pulso o elevar la tensión arterial (y restar efecto a antihipertensivos como IECA/ARA-II).",
        general_advice_es="Mide tu presión arterial y pulso en reposo; evita descongestionantes, cafeína extra y AINEs sin receta, y coméntalo con tu médico en 24–48 h (o acude HOY a urgencias si la presión supera 180/110 mmHg o aparece dolor de pecho, falta de aire o mareo intenso).",
        faers_keywords=("palpitaciones", "taquicardia", "hipertension", "presion arterial", "tension", "qt"),
    ),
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
        faers_keywords=("dolor muscular", "mialgia", "rabdomiolisis", "debilidad muscular", "calambres", "miopatia"),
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
        known_drugs=frozenset({"enalapril", "ramipril", "lisinopril", "perindopril", "amiodarone"}),
        mechanism_template_es="Efecto clásico y bien conocido de los antihipertensivos IECA (enalapril, ramipril, lisinopril, perindopril) por acumulación de bradiquinina; no es peligroso por sí solo pero resulta muy molesto y suele resolverse cambiando a otra familia (ARA-II como losartán) bajo indicación médica.",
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
            "amlodipine", "lercanidipine", "nifedipine", "diltiazem", "verapamil", "pioglitazone",
            "pregabalin", "gabapentin", "ibuprofen", "naproxen", "diclofenac", "celecoxib",
            "etoricoxib", "meloxicam", "prednisone", "prednisolone", "methylprednisolone",
            "deflazacort", "dexamethasone",
        }),
        mechanism_template_es="Muy característico de calcioantagonistas (especialmente amlodipino/lercanidipino, dependiente de dosis), AINEs, corticoides, pregabalina o pioglitazona.",
        general_advice_es="Consúltalo con tu médico para valorar ajuste de dosis o alternativa (en vez de sumar diuréticos innecesarios). Si además te falta el aire al acostarte o el aumento es brusco, evalúa HOY.",
        faers_keywords=("hinchazon de pies", "edema", "retencion"),
    ),
    PassiveSymptomCluster(
        code="dizziness_orthostasis_sedation",
        label_es="Mareo, inestabilidad, caídas o somnolencia",
        phrases=(
            "mareo", "mareos", "me mareo", "mareado", "mareada", "al pararme", "al levantarme",
            "vertigo", "mucho sueno", "somnolencia", "atontado", "atontada", "me cai",
            "caida", "caidas", "inestable", "me voy de lado", "cabeza liviana",
            "sueno al dia siguiente", "me da sueno", "adormilado", "adormilada",
            "somnoliento", "somnolienta", "muy dormido", "muy dormida", "decaimiento", "letargia",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "tamsulosin", "silodosin", "doxazosin", "enalapril", "ramipril", "lisinopril", "perindopril",
            "losartan", "valsartan", "olmesartan", "candesartan", "telmisartan", "irbesartan",
            "sacubitril/valsartan", "amlodipine", "lercanidipine", "nifedipine", "methyldopa",
            "furosemide", "hydrochlorothiazide", "chlorthalidone", "indapamide", "torasemide",
            "bisoprolol", "carvedilol", "atenolol", "metoprolol", "propranolol", "diltiazem", "verapamil",
            "flecainide", "amiodarone", "sotalol", "sildenafil", "tadalafil", "isosorbide mononitrate", "nitroglycerin",
            "diazepam", "clonazepam", "lorazepam", "alprazolam", "bromazepam", "lormetazepam",
            "clorazepate", "clotiazepam", "clobazam", "zolpidem", "zopiclone", "tramadol", "codeine", "morphine",
            "oxycodone", "fentanyl", "tapentadol", "buprenorphine", "hydrocodone",
            "pregabalin", "gabapentin", "amitriptyline", "clomipramine",
            "quetiapine", "olanzapine", "clozapine", "levomepromazine", "chlorpromazine", "brexpiprazole",
            "lurasidone", "cariprazine", "paliperidone", "risperidone", "aripiprazole",
            "mirtazapine", "trazodone", "fluvoxamine", "carbamazepine", "oxcarbazepine",
            "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "rupatadine",
            "hydroxyzine", "doxylamine", "pridinol", "cyclobenzaprine", "thiocolchicoside",
            "tizanidine", "baclofen", "oxybutynin", "solifenacin",
            "cannabidiol", "melatonin", "valerian",
        }),
        mechanism_template_es="Puede deberse a bajada de presión al incorporarse (hipotensión ortostática) o a efecto acumulado de medicamentos sedantes/anticolinérgicos.",
        general_advice_es="Levántate despacio, evita conducir o manejar maquinaria si sientes sueño y revisa tus dosis en 24–48 h (o HOY si hubo desmayo o golpe en la cabeza).",
        faers_keywords=("mareo", "somnolencia", "caida", "hipotension", "sedacion"),
    ),
    PassiveSymptomCluster(
        code="anticholinergic_dry_constipation",
        label_es="Boca seca, estreñimiento, visión borrosa o dificultad para orinar",
        phrases=(
            "boca seca", "sequedad de boca", "sequedad bucal", "estrenimiento", "constipacion",
            "trancado", "no puedo ir al bano", "cuesta orinar",
            "vision borrosa", "olvidos recientes", "mente nublada",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "oxybutynin", "solifenacin", "amitriptyline", "paroxetine", "olanzapine", "quetiapine",
            "clozapine", "chlorpheniramine", "dexchlorpheniramine", "hydroxyzine", "doxylamine",
            "pridinol", "cyclobenzaprine", "scopolamine butylbromide", "pargeverine",
            "tramadol", "codeine", "morphine", "oxycodone", "fentanyl", "tapentadol",
            "verapamil", "diltiazem", "ferrous sulfate", "calcium carbonate", "tiotropium", "loperamide",
        }),
        mechanism_template_es="Efectos anticolinérgicos o de enlentecimiento intestinal muy frecuentes con antiespasmódicos, antihistamínicos de 1.ª generación/doxilamina, relajantes musculares (pridinol/ciclobenzaprina), fármacos de vejiga hiperactiva, opioides, verapamilo o hierro.",
        general_advice_es="Coméntalo en control para evaluar alternativas con menor carga anticolinérgica (si no logra orinar, lleva ≥4 días sin evacuar con dolor abdominal o hay confusión aguda, consulta HOY).",
        faers_keywords=("boca seca", "estrenimiento", "anticolinergico"),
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
            "sertraline", "fluoxetine", "escitalopram", "paroxetine", "fluvoxamine",
            "venlafaxine", "duloxetine", "desvenlafaxine", "amoxicillin", "clavulanic acid",
            "clarithromycin", "azithromycin", "metronidazole", "doxycycline", "nitrofurantoin",
            "ferrous sulfate", "alendronate", "colchicine", "zinc", "tramadol", "codeine",
            "morphine", "oxycodone", "digoxin", "lithium",
        }),
        expected_harmless_drugs=frozenset({
            "semaglutide", "tirzepatide", "liraglutide", "metformin", "sertraline", "escitalopram",
            "fluoxetine", "amoxicillin", "ferrous sulfate", "zinc",
        }),
        urgent_drugs=frozenset({"colchicine", "digoxin", "lithium"}),
        mechanism_template_es="Muy frecuente al iniciar GLP-1 (semaglutida/tirzepatida), metformina, antidepresivos ISRS, hierro o antibióticos; en AINEs/corticoides puede indicar irritación gástrica; en colchicina, digoxina o litio los vómitos pueden ser señal de toxicidad.",
        general_advice_es="Si es leve al iniciar metformina/GLP-1/ISRS suele mejorar en 1–2 semanas con comidas livianas. Si hay dolor abdominal intenso, vómitos repetidos o tomas AINEs/colchicina/litio/digoxina, consulta pronto.",
        faers_keywords=("nauseas", "vomitos", "acidez", "dolor abdominal", "gastritis", "sangrado digestivo"),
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
            "mycophenolate", "tacrolimus", "lithium", "omeprazole", "esomeprazole",
        }),
        urgent_drugs=frozenset({"colchicine", "capecitabine", "fluorouracil", "irinotecan", "lithium", "clindamycin", "tacrolimus"}),
        expected_harmless_drugs=frozenset({"metformin", "magnesium", "lactulose", "fosfomycin"}),
        mechanism_template_es="Común con metformina, antibióticos, magnesio o GLP-1; OJO especial con colchicina (primer signo de sobredosis), tacrolimus (la diarrea eleva sus niveles y puede intoxicar), clindamicina/antibióticos amplios (C. difficile) y quimioterapia/litio.",
        general_advice_es="Mantén hidratación abundante. Si tomas colchicina, quimioterapia o litio —o si la diarrea es muy acuosa, con fiebre o sangre— consulta HOY.",
        faers_keywords=("diarrea", "c. difficile"),
    ),
    PassiveSymptomCluster(
        code="minor_bleeding_bruising",
        label_es="Moretones grandes, sangrado de encías o sangrado nasal (riesgo hemorrágico)",
        phrases=(
            "moretones", "moratones", "hematomas", "me salen moretones", "sangran las encias",
            "sangrado de encias", "sangrado de nariz", "me sangra la nariz", "epistaxis",
            "sangro facil", "tarda en parar el sangrado", "sangrado activo",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin",
            "clopidogrel", "ticagrelor", "prasugrel", "aspirin", "cilostazol", "ibrutinib",
            "miconazole", "fluconazole", "ibuprofen", "naproxen", "diclofenac", "ketorolac", "dexketoprofen",
            "sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine", "fluvoxamine",
            "venlafaxine", "duloxetine", "omega 3", "azathioprine", "methotrexate", "capecitabine",
        }),
        urgent_drugs=frozenset({
            "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin", "ibrutinib",
        }),
        mechanism_template_es="Aumento de fragilidad capilar o sobredosificación anticoagulante (p. ej., elevación peligrosa del INR por Sintrom/warfarina junto a miconazol/fluconazol/antibióticos o AINEs).",
        red_flag_advice_es="URGENCIA HOY (anticoagulado con sangrado/hematomas): acude HOY a urgencias para medir INR/coagulación y hemograma. NO tomes la próxima dosis del anticoagulante ni antifúngicos/AINEs sospechosos hasta que te evalúen hoy.",
        general_advice_es="No suspendas anticoagulantes ni antiagregantes por tu cuenta; agenda revisión pronta (o control de INR si tomas warfarina/Sintrom). Si el sangrado no cede, acude a urgencias.",
        faers_keywords=("moretones", "sangrado", "hemorragia", "inr"),
    ),
    PassiveSymptomCluster(
        code="akathisia_eps",
        label_es="Inquietud motora intensa o incapacidad de quedarse quieto (posible acatisia)",
        phrases=(
            "acatisia", "inquietud motora", "no puedo quedarme quieto", "no puedo quedarme quieta",
            "no puede quedarse quieto", "no puede quedarse quieta", "necesidad de moverme",
            "piernas inquietas", "inquietud en las piernas", "no paro de mover las piernas",
            "inquietud interna intensa", "temblor y rigidez",
        ),
        base_triage="consult_24_48h",
        is_red_flag=False,
        known_drugs=frozenset({
            "brexpiprazole", "aripiprazole", "lurasidone", "cariprazine", "risperidone",
            "paliperidone", "haloperidol", "chlorpromazine", "levomepromazine", "ziprasidone",
            "quetiapine", "olanzapine", "metoclopramide", "levosulpiride",
            "fluoxetine", "paroxetine", "sertraline", "escitalopram", "venlafaxine",
        }),
        mechanism_template_es="La inquietud motora interna o necesidad imperiosa de moverse (acatisia) es un efecto dosis-dependiente típico de antipsicóticos (como brexpiprazol/aripiprazol/lurasidona/risperidona) y se dispara si otro fármaco (ej. fluoxetina o paroxetina por CYP2D6) eleva sus niveles en sangre.",
        general_advice_es="No suspendas tu tratamiento psiquiátrico de golpe; contacta pronto (24–48 h) a tu psiquiatra o médico para valorar ajuste de dosis o revisión del cruce metabólico (si aparece agitación severa o ideas de autolesión, acude HOY a urgencias).",
        faers_keywords=("acatisia", "inquietud", "extrapiramidal", "cyp2d6", "acumul"),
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
        faers_keywords=("hemorragia", "sangrado", "rabdomiolisis", "miopatia", "muscular", "orina oscura"),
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
    PassiveSymptomCluster(
        code="lithium_acute_toxicity",
        label_es="Posible intoxicación aguda por Litio (temblor grueso, náuseas/vómitos, diarrea o confusión)",
        phrases=(
            "intoxicacion por litio", "litio alto", "temblor grueso", "habla arrastrada",
            "ataxia", "inestabilidad al caminar",
        ),
        base_triage="urgent_er",
        is_red_flag=True,
        known_drugs=frozenset({"lithium"}),
        urgent_drugs=frozenset({"lithium"}),
        mechanism_template_es="Con Litio (índice terapéutico muy estrecho), la aparición de temblor grueso, diarrea, náuseas/vómitos, mareo intenso, habla arrastrada o confusión —especialmente junto a diuréticos tiazídicos, IECA/ARA-II o AINE— es señal clásica de intoxicación aguda por acumulación de litio.",
        red_flag_advice_es="Acudir HOY a urgencias para medir litemia, electrolitos y creatinina urgentes; NO tomar la siguiente dosis de Litio ni AINE/diuréticos hasta evaluación médica.",
        faers_keywords=("litio", "temblor", "ataxia", "intoxicacion"),
    ),
)


def evaluate_passive_adr_with_holds(
    symptom_text: str | None,
    timing: Literal["new_after_med", "ongoing", "unclear"],
    active_drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    anticholinergic_burden: AnticholinergicBurdenSummary | None,
    profile: PatientProfileInput,
) -> tuple[PassiveAdrAssessment | None, set[str]]:
    """Evaluate optional user-written discomfort passively and also return acute-toxicity suspend culprits."""
    if not symptom_text or not symptom_text.strip():
        return None, set()

    normalized_full = _bridge_multilingual_symptom_text(_norm(symptom_text))
    if len(normalized_full) < 2:
        return None, set()

    clauses = [c.strip() for c in _CLAUSE_SPLIT_RE.split(normalized_full) if c.strip()]
    if not clauses:
        clauses = [normalized_full]

    emergency_num = EMERGENCY_NUMBERS_BY_COUNTRY.get(profile.country_iso2.upper(), "112 / 911")
    active_by_en = {d.inn_en: d for d in active_drugs if not d.is_paused_by_md}
    active_inns = set(active_by_en.keys())

    has_dark_urine_phrase = _regex_matches_affirmative(clauses, _DARK_URINE_RE)
    has_orange_urine_phrase = _regex_matches_affirmative(clauses, _ORANGE_URINE_RE)
    has_bradycardia_num = _regex_matches_affirmative(clauses, _BRADYCARDIA_NUM_RE)
    has_mild_fast_heart = _regex_matches_affirmative(clauses, _MILD_FAST_HEART_RE)
    has_clz_ileus = ("clozapine" in active_inns) and _regex_matches_affirmative(clauses, _CLZ_ILEUS_RE)
    has_fever = _regex_matches_affirmative(clauses, _FEVER_RE)
    has_sore_throat_or_mucositis = _regex_matches_affirmative(clauses, _SORE_THROAT_MUCOSITIS_RE)
    has_myelotoxic_drug = bool(active_inns & _MYELOTOXIC_DRUGS)
    has_agranulocytosis_trigger = has_myelotoxic_drug and has_fever and (
        has_sore_throat_or_mucositis
        or bool(active_inns & {"methimazole", "metamizole", "clozapine", "methotrexate", "azathioprine", "capecitabine"})
    )
    has_next_day_drowsy = _regex_matches_affirmative(clauses, _NEXT_DAY_DROWSY_RE)
    has_bronchospasm = _regex_matches_affirmative(clauses, _BRONCHOSPASM_RE)
    has_tremor = _regex_matches_affirmative(clauses, _TREMOR_RE)
    has_diarrhea_phrase = _phrase_matches_affirmative(
        clauses,
        ("diarrea", "heces liquidas", "estomago suelto", "voy mucho al bano", "colicos con diarrea", "diarrea acuosa", "diarrea fuerte"),
    )
    has_tacrolimus_tox = ("tacrolimus" in active_inns) and (has_tremor or (has_diarrhea_phrase and ("neuro" in normalized_full or "confusion" in normalized_full or "temblor" in normalized_full)))
    has_lithium_tox = ("lithium" in active_inns) and (
        has_tremor
        or has_diarrhea_phrase
        or any(
            k in normalized_full
            for k in ("nausea", "vomito", "confusion", "ataxia", "desorient", "habla arrastrada", "somnolencia intensa")
        )
    )
    has_obstetric_alarm = bool(profile.pregnant) and (
        _regex_matches_affirmative(clauses, _OBSTETRIC_VISUAL_RE)
        or _regex_matches_affirmative(clauses, _OBSTETRIC_EDEMA_RE)
        or _regex_matches_affirmative(clauses, _OBSTETRIC_EPIGASTRIC_BP_RE)
        or (
            _phrase_matches_affirmative(clauses, ("dolor de cabeza", "me duele la cabeza", "cefalea", "jaqueca"))
            and any(k in normalized_full for k in ("fuerte", "intenso", "intensa", "no cede", "hinch", "borros", "lucec", "tension", "presion"))
        )
    )
    is_mild_fast_heart_only = has_mild_fast_heart and any(k in normalized_full for k in ("un poco", "leve", "algo"))
    is_pediatric = profile.age_band == "0-17"
    is_frail_older = profile.age_band == "80+" or profile.is_frail_older_adult
    has_pediatric_fever_lethargy = (
        is_pediatric
        and has_fever
        and (
            has_next_day_drowsy
            or any(k in normalized_full for k in ("dormid", "somnol", "letarg", "decai", "no responde", "cuesta despertar"))
        )
    )
    has_headache_phrase = _phrase_matches_affirmative(
        clauses, ("dolor de cabeza", "me duele la cabeza", "cefalea", "jaqueca")
    )
    has_visual_blur = _regex_matches_affirmative(clauses, _OBSTETRIC_VISUAL_RE) or any(
        k in normalized_full for k in ("vision doble", "diplopia")
    )
    has_intracranial_htn = (
        "isotretinoin" in active_inns
        and bool(active_inns & {"doxycycline", "tetracycline"})
        and (has_headache_phrase or has_visual_blur)
    )

    matched_clusters: list[PassiveSymptomCluster] = []
    for cl in PASSIVE_CLUSTERS:
        if cl.code == "pediatric_fever_lethargy":
            if has_pediatric_fever_lethargy or (is_pediatric and _phrase_matches_affirmative(clauses, cl.phrases)):
                matched_clusters.append(cl)
            continue
        if cl.code == "intracranial_hypertension":
            if has_intracranial_htn or _phrase_matches_affirmative(clauses, cl.phrases):
                matched_clusters.append(cl)
            continue
        if cl.code == "obstetric_preeclampsia":
            if has_obstetric_alarm or (profile.pregnant and _phrase_matches_affirmative(clauses, cl.phrases)):
                matched_clusters.append(cl)
            continue
        if cl.code == "agranulocytosis_febrile_neutropenia":
            if has_agranulocytosis_trigger or _phrase_matches_affirmative(clauses, cl.phrases):
                matched_clusters.append(cl)
            continue
        if cl.code == "clozapine_ileus":
            if has_clz_ileus or _phrase_matches_affirmative(clauses, cl.phrases):
                matched_clusters.append(cl)
            continue
        if cl.code == "tacrolimus_neurotoxicity_diarrhea":
            if has_tacrolimus_tox or _phrase_matches_affirmative(clauses, cl.phrases):
                matched_clusters.append(cl)
            continue
        if cl.code == "lithium_acute_toxicity":
            if has_lithium_tox or ("lithium" in active_inns and _phrase_matches_affirmative(clauses, cl.phrases)):
                matched_clusters.append(cl)
            continue
        if cl.code == "bronchospasm_wheezing":
            if has_bronchospasm or _phrase_matches_affirmative(clauses, cl.phrases):
                matched_clusters.append(cl)
            continue
        if cl.code == "chest_pain_syncope":
            if has_bradycardia_num or _phrase_matches_affirmative(clauses, cl.phrases):
                matched_clusters.append(cl)
            elif has_mild_fast_heart and not is_mild_fast_heart_only:
                matched_clusters.append(cl)
            continue
        if cl.code == "palpitations_bp_spike":
            if _phrase_matches_affirmative(clauses, cl.phrases) or is_mild_fast_heart_only:
                matched_clusters.append(cl)
            continue
        if cl.code == "dizziness_orthostasis_sedation":
            if has_pediatric_fever_lethargy:
                # Handled with pediatric urgent_er specificity above (never dilute with adult orthostasis!)
                continue
            if has_next_day_drowsy or _phrase_matches_affirmative(clauses, cl.phrases):
                matched_clusters.append(cl)
            continue
        if cl.code == "anticholinergic_dry_constipation" and has_intracranial_htn:
            # Never misattribute isotretinoin+doxycycline blurred vision to benign dry-mouth anticholinergics!
            continue
        if cl.code == "myopathy_muscle_pain":
            if _regex_matches_affirmative(clauses, _MYOPATHY_FLEX_RE) or _phrase_matches_affirmative(clauses, cl.phrases):
                matched_clusters.append(cl)
            continue
        if cl.code == "headache_flushing" and (has_obstetric_alarm or has_intracranial_htn):
            # Never dilute obstetric preeclampsia or pseudotumor cerebri alarm with benign headache copy!
            continue
        if cl.code == "orange_or_dark_urine":
            if has_dark_urine_phrase or has_orange_urine_phrase or _phrase_matches_affirmative(clauses, cl.phrases):
                matched_clusters.append(cl)
            continue
        if _phrase_matches_affirmative(clauses, cl.phrases):
            matched_clusters.append(cl)

    # Hold acute-toxicity culprits out of do_not_stop_drugs_es so we never tell a patient
    # with agranulocytosis, clozapine ileus, intracranial HTN, or esophageal ulcer to keep taking the culprit!
    matched_codes = {cl.code for cl in matched_clusters}
    suspend_culprits_en: set[str] = set()
    if "pediatric_fever_lethargy" in matched_codes:
        suspend_culprits_en.update(active_inns & {"diphenhydramine", "chlorpheniramine", "dexchlorpheniramine", "doxylamine", "hydroxyzine", "dextromethorphan", "codeine"})
    if "intracranial_hypertension" in matched_codes:
        suspend_culprits_en.update(active_inns & {"isotretinoin", "doxycycline", "tetracycline"})
    if "agranulocytosis_febrile_neutropenia" in matched_codes:
        suspend_culprits_en.update(active_inns & _MYELOTOXIC_DRUGS)
    if "clozapine_ileus" in matched_codes:
        suspend_culprits_en.add("clozapine")
    if "severe_skin_sjs_dress" in matched_codes:
        suspend_culprits_en.update(active_inns & {"allopurinol", "carbamazepine", "lamotrigine", "phenytoin", "sulfamethoxazole", "trimethoprim", "abacavir", "methotrexate", "metamizole"})
    if "esophageal_pill_injury" in matched_codes:
        suspend_culprits_en.update(active_inns & {"alendronate", "risedronate", "ibandronate", "doxycycline", "tetracycline"})
    if "tendon_pain" in matched_codes:
        suspend_culprits_en.update(active_inns & {"ciprofloxacin", "levofloxacin"})
    if "bronchospasm_wheezing" in matched_codes and "timolol" in active_inns:
        suspend_culprits_en.add("timolol")
    if "lithium_acute_toxicity" in matched_codes:
        suspend_culprits_en.add("lithium")

    _PREG_TERAT_EXCL = {
        "lisinopril", "enalapril", "ramipril", "perindopril", "losartan", "valsartan",
        "olmesartan", "candesartan", "telmisartan", "irbesartan", "sacubitril/valsartan",
        "isotretinoin", "methotrexate", "valproic acid", "warfarin", "acenocoumarol",
        "mycophenolate", "finasteride", "dutasteride", "ergotamine", "atorvastatin",
        "simvastatin", "rosuvastatin", "pravastatin",
    }
    _SEVERE_CKD_EXCL = {
        "nitrofurantoin", "lercanidipine", "metformin", "nirmatrelvir/ritonavir",
        "spironolactone", "eplerenone", "ketorolac", "ibuprofen", "naproxen",
        "diclofenac", "aceclofenac", "dexketoprofen", "meloxicam", "celecoxib", "etoricoxib",
    }
    do_not_stop = [
        d.inn_es
        for d in active_drugs
        if not d.is_paused_by_md
        and d.discontinuation_class == "never_stop_abruptly"
        and d.inn_en not in suspend_culprits_en
        and not (profile.pregnant and d.inn_en in _PREG_TERAT_EXCL)
        and not (profile.renal_status == "severe_ckd" and d.inn_en in _SEVERE_CKD_EXCL)
    ]

    # Case 1: Nothing matched our clinical clusters — scan Curated Profiles & Knowledge Cube FAERS dynamically
    # applying negation awareness, stopword filtering, expected_harmless_es, and pediatric FAERS guard!
    if not matched_clusters:
        cube_hits: list[PassiveAdrCauseItem] = []
        words = _extract_affirmative_words(clauses)
        for inn, drug in active_by_en.items():
            entry = DRUG_BY_INN_EN.get(inn)
            harmless_norm = _norm(" ".join(drug.expected_harmless_es)) if drug.expected_harmless_es else ""
            haystack_parts: list[str] = []
            if entry:
                haystack_parts.extend(entry.common_effects_es)
                haystack_parts.extend(entry.red_flag_symptoms_es)
            if not is_pediatric:
                faers_snap = cube_get_faers(inn, "global_adult")
                if faers_snap and isinstance(faers_snap.get("top_reactions"), list):
                    for rx in faers_snap["top_reactions"][:8]:
                        if isinstance(rx, dict) and rx.get("term_es"):
                            haystack_parts.append(str(rx["term_es"]))
            haystack_norm = _norm(" ".join(haystack_parts))
            harmless_word = next((w for w in words if w in harmless_norm), None) if harmless_norm else None
            matched_word = harmless_word or next((w for w in words if w in haystack_norm), None)
            if matched_word:
                is_harmless_hit = bool(harmless_word) and (
                    not entry or matched_word not in _norm(" ".join(entry.red_flag_symptoms_es))
                )
                cube_hits.append(
                    PassiveAdrCauseItem(
                        source_label_es=drug.inn_es,
                        inn_en=inn,
                        likelihood="high_known" if is_harmless_hit else "possible_cube",
                        is_expected_harmless=is_harmless_hit,
                        never_stop_abruptly=(drug.discontinuation_class == "never_stop_abruptly"),
                        explanation_es=(
                            f"Efecto esperado y habitualmente inofensivo descrito para {drug.inn_es} («{matched_word}»)."
                            if is_harmless_hit
                            else (
                                f"El término «{matched_word}» aparece en el perfil de efectos descritos o reportes del Cubo Curado para {drug.inn_es}. "
                                "Esto no demuestra que sea la causa, pero vale la pena comentarlo en consulta."
                            )
                        ),
                    )
                )

        if cube_hits:
            all_harmless_cube = all(c.is_expected_harmless for c in cube_hits)
            return (
                PassiveAdrAssessment(
                    has_input=True,
                    detected_symptoms_es=["Molestia descrita por el usuario"],
                    triage_level="expected_monitor" if all_harmless_cube else "consult_24_48h",
                    headline_es=(
                        "Efecto esperado y habitualmente inofensivo en tu esquema"
                        if all_harmless_cube
                        else "Encontré una posible coincidencia en tu lista (conviene comentarla con tu médico o farmacéutico)"
                    ),
                    explanation_es=(
                        "Lo descrito coincide con un efecto esperable y benigno documentado en uno de tus medicamentos actuales; en general no requiere suspender el tratamiento salvo signos de alarma."
                        if all_harmless_cube
                        else (
                            "Tu descripción coincide parcialmente con efectos descritos para uno o más medicamentos de tu esquema. "
                            "Pascal no diagnostica: no suspendas tratamientos esenciales sin orientación profesional."
                        )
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
                ),
                suspend_culprits_en,
            )

        return (
            PassiveAdrAssessment(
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
                    "No suspendas medicamentos crónicos esenciales por cuenta propia.",
                    "Si la molestia continúa o empeora, consúltala con un profesional de salud llevando la lista completa de las cajas.",
                    f"Ante dificultad para respirar, dolor de pecho, desmayo, sangrado o hinchazón facial, acude de inmediato a urgencias ({emergency_num}).",
                ],
                anonymous_report_summary_es=_build_anonymous_summary(
                    active_drugs, ["Molestia no clasificada en catálogo pasivo"], [], timing
                ),
            ),
            suspend_culprits_en,
        )

    # Case 2: Matched 1+ clinical clusters! Evaluate against active drugs, interactions, ACB & FAERS Cube
    causes: list[PassiveAdrCauseItem] = []
    seen_cause_keys: set[str] = set()
    triage_rank = {"urgent_er": 0, "consult_24_48h": 1, "expected_monitor": 2, "unmatched_general": 3}
    worst_triage: TriageLevel = "expected_monitor"
    next_steps: list[str] = []
    cluster_triages: list[tuple[int, str]] = []

    _BRADYCARDIA_CULPRITS = frozenset({
        "amiodarone", "flecainide", "digoxin", "ivabradine", "diltiazem", "verapamil",
        "bisoprolol", "atenolol", "metoprolol", "carvedilol", "propranolol", "timolol",
        "clarithromycin", "donepezil", "clonidine",
    })
    is_bradycardia_only = (
        has_bradycardia_num
        or any(k in normalized_full for k in ("bradicardia", "pulso lento", "pulso muy lento", "corazon muy lento", "latidos lentos"))
    ) and not any(k in normalized_full for k in ("dolor de pecho", "dolor en el pecho", "opresion en el pecho", "palpitaciones", "acelerado"))

    causes_by_cluster: list[tuple[int, list[PassiveAdrCauseItem]]] = []
    for cl in matched_clusters:
        cl_triage: TriageLevel = cl.base_triage
        matched_inns = [inn for inn in active_inns if inn in cl.known_drugs]
        if cl.code == "chest_pain_syncope" and is_bradycardia_only:
            matched_inns = [inn for inn in matched_inns if inn in _BRADYCARDIA_CULPRITS]
        skip_cube_for_cluster = False
        cl_known_items: list[PassiveAdrCauseItem] = []

        # Clinical nuance 1: Benign bismuth/iron dark stools vs real GI bleeding!
        if cl.code == "gi_bleeding_melena":
            has_bleed_drugs = bool(active_inns & (cl.known_drugs - cl.expected_harmless_drugs))
            has_harmless_dark = bool(active_inns & cl.expected_harmless_drugs)
            has_red_blood = any(k in normalized_full for k in ("sangre", "vomito", "mareo", "desmayo", "dolor fuerte"))
            if has_harmless_dark and not has_bleed_drugs and not has_red_blood:
                cl_triage = "expected_monitor"
                skip_cube_for_cluster = True

        # Clinical nuance 2: Phenazopyridine/Rifampin harmless orange urine vs anticoag/statin dark/red urine!
        if cl.code == "orange_or_dark_urine":
            has_orange_drug = bool(active_inns & {"phenazopyridine", "rifampin"})
            if has_orange_urine_phrase and has_orange_drug and not has_dark_urine_phrase:
                cl_triage = "expected_monitor"
                skip_cube_for_cluster = True
            elif bool(active_inns & cl.urgent_drugs) or has_dark_urine_phrase:
                cl_triage = "urgent_er"

        # Clinical nuance 3: Myopathy + dark urine OR urgent drugs (colchicine/tacrolimus diarrhea / allopurinol rash / isotretinoin+doxy headache)
        if cl.code == "myopathy_muscle_pain" and has_dark_urine_phrase and matched_inns:
            cl_triage = "urgent_er"
        if cl.urgent_drugs and bool(active_inns & cl.urgent_drugs):
            if cl.code in ("diarrhea_gi", "gi_nausea_stomach", "rash_itching_mild", "minor_bleeding_bruising"):
                cl_triage = "urgent_er"
            elif cl.code == "headache_flushing" and "isotretinoin" in active_inns and bool(active_inns & {"doxycycline", "tetracycline"}):
                cl_triage = "urgent_er"

        # Clinical nuance 4: Tendon pain is urgent especially if fluoroquinolone is active
        if cl.code == "tendon_pain" and not bool(active_inns & {"ciprofloxacin", "levofloxacin"}):
            cl_triage = "consult_24_48h"

        # Clinical nuance 5: Esophageal injury on bisphosphonate/doxy vs non-culprit drugs
        if cl.code == "esophageal_pill_injury" and not matched_inns:
            cl_triage = "urgent_er"  # Retroesternal pain still merits urgent evaluation

        if triage_rank[cl_triage] < triage_rank[worst_triage]:
            worst_triage = cl_triage
        cluster_triages.append((triage_rank[cl_triage], cl.label_es))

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
            mech_txt = cl.mechanism_template_es
            if cl.code == "headache_flushing":
                if inn in {"isosorbide mononitrate", "nitroglycerin", "nicorandil", "sildenafil", "tadalafil", "amlodipine", "cilostazol"}:
                    mech_txt = f"Muy habitual por vasodilatación al iniciar o ajustar {drug.inn_es}; suele disminuir tras los primeros días de adaptación."
                elif inn == "isotretinoin" or (inn in {"doxycycline", "tetracycline"} and "isotretinoin" in active_inns):
                    mech_txt = "Con isotretinoína (especialmente junto a tetraciclinas como doxiciclina/tetraciclina), un dolor de cabeza intenso o con visión borrosa exige evaluación urgente para descartar hipertensión intracraneal."
                else:
                    mech_txt = f"El dolor de cabeza figura entre las molestias descritas al iniciar o ajustar {drug.inn_es}; suele ser leve y transitorio, pero consulta hoy si es súbito, muy intenso o con visión borrosa."
            item_k = PassiveAdrCauseItem(
                source_label_es=drug.inn_es,
                inn_en=inn,
                likelihood="high_known",
                is_expected_harmless=is_harmless,
                never_stop_abruptly=(
                    drug.discontinuation_class == "never_stop_abruptly"
                    and inn not in suspend_culprits_en
                ),
                explanation_es=(
                    f"Efecto esperado y habitualmente inofensivo con {drug.inn_es}. {mech_txt}"
                    if is_harmless
                    else f"Asociación descrita con {drug.inn_es}. {mech_txt}"
                ),
            )
            causes.append(item_k)
            cl_known_items.append(item_k)
        causes_by_cluster.append((triage_rank[cl_triage], cl_known_items))

        # Add relevant active DDI explanations only when the DDI clinically overlaps this symptom!
        # Block generic DDInter-only pairs without real symptom-specific match from hijacking cause #1!
        if cl_triage != "expected_monitor" or not skip_cube_for_cluster:
            for inter in interactions:
                inter_inns = set(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
                if not (inter_inns & set(matched_inns)):
                    continue
                is_ddinter_generic = "ddinter" in inter.source.lower() and inter.source.strip().lower().startswith("ddinter")
                inter_haystack = _norm(
                    " ".join(
                        [
                            inter.title_es,
                            inter.patient_title_es,
                            inter.patient_summary_es,
                            inter.clinical_detail_es,
                            *inter.red_flag_symptoms_es,
                            *inter.symptoms_to_watch_es,
                        ]
                    )
                )
                keyword_overlap = bool(cl.faers_keywords) and any(kw in inter_haystack for kw in cl.faers_keywords)
                if is_ddinter_generic:
                    relevant_ddi = keyword_overlap
                elif inter.severity == "major":
                    relevant_ddi = keyword_overlap or not cl.faers_keywords or (
                        cl.code in ("clozapine_ileus", "respiratory_oversedation", "agranulocytosis_febrile_neutropenia")
                        and "clozapine" in inter_inns
                    )
                elif inter.severity == "moderate":
                    relevant_ddi = keyword_overlap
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
                                    f"Esta interacción activa en el esquema puede potenciar la molestia: {inter.patient_title_es or inter.title_es}."
                                ),
                            )
                        )

        # Add high ACB burden explanation for dizziness/sedation/anticholinergic/delirium/retention symptoms
        if (
            cl.code in ("dizziness_orthostasis_sedation", "anticholinergic_dry_constipation", "delirium_acute_confusion", "urinary_retention_urgent")
            and not is_pediatric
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
        # Skipped for pediatric patients (<18), benign expected-only clusters, and PPI indication bias on heartburn!
        if cl.faers_keywords and not is_pediatric and not skip_cube_for_cluster:
            for inn, drug in active_by_en.items():
                if inn in matched_inns:
                    continue
                if cl.code == "gi_nausea_stomach" and inn in _PPI_GI_PROTECTORS:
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
                                never_stop_abruptly=(
                                    drug.discontinuation_class == "never_stop_abruptly"
                                    and inn not in suspend_culprits_en
                                ),
                                explanation_es=f"Reportado en el perfil de farmacovigilancia del Cubo Curado para {drug.inn_es} (señal orientativa; confirmar con el médico).",
                            )
                        )

        if cl.code == "dizziness_orthostasis_sedation" and is_frail_older:
            advice = (
                "Acompaña al incorporarse, evita levantarse de golpe para prevenir caídas en casa y revisa las dosis en 24–48 h "
                "(o acude HOY a urgencias si hubo caída, desmayo, confusión o golpe en la cabeza)."
            )
        elif cl.code == "dizziness_orthostasis_sedation" and is_pediatric:
            advice = (
                "Vigila el nivel de alerta del menor y evita cualquier antihistamínico o anticatarral sedante; "
                "si cuesta despertarlo, respira lento o hay fiebre, acude HOY a urgencias pediátricas."
            )
        elif cl.code == "gi_nausea_stomach" and not (
            active_inns & {"metformin", "semaglutide", "tirzepatide", "liraglutide", "sertraline", "fluoxetine", "escitalopram", "citalopram", "paroxetine", "fluvoxamine"}
        ):
            advice = (
                "Si la acidez o dolor de estómago apareció junto a un antiinflamatorio (AINE) o corticoide, evita seguir tomándolo sin indicación "
                "y consúltalo en 24–48 h (o acude HOY si hay dolor fuerte o heces negras)."
            )
        else:
            advice = (
                cl.red_flag_advice_es
                if cl_triage == "urgent_er" and cl.red_flag_advice_es
                else (cl.general_advice_es or cl.red_flag_advice_es)
            )
        if advice and advice not in next_steps:
            next_steps.append(advice)

    # Prioritize urgent_er clusters first in detected_labels so the headline always highlights the emergency!
    cluster_triages.sort(key=lambda pair: pair[0])
    detected_labels = list(dict.fromkeys(label for _, label in cluster_triages))

    # Cluster-fair balanced deduplication across ALL matched clusters so multi-symptom emergencies
    # (e.g. CG1 delirium+anuria+HR 44 -> Amiodarone/Flecainide; NF1 bronchospasm+HR 46 -> Timolol+Verapamil;
    # P1 palpitations+acidez -> Dexketoprofen) NEVER drop a critical organ culprit!
    inter_causes = [c for c in causes if c.likelihood == "interaction_driven"]
    causes_by_cluster.sort(key=lambda pair: pair[0])
    ordered_known: list[PassiveAdrCauseItem] = []
    seen_known_inns: set[str] = set()
    # Round-robin across clusters (urgent clusters first) so every matched symptom cluster gets represented!
    max_depth = max((len(items) for _, items in causes_by_cluster), default=0)
    for depth in range(max_depth):
        for _, cl_items in causes_by_cluster:
            sorted_cl = sorted(cl_items, key=lambda c: c.is_expected_harmless)
            if depth < len(sorted_cl):
                cand = sorted_cl[depth]
                k_id = cand.inn_en or cand.source_label_es
                if k_id not in seen_known_inns:
                    seen_known_inns.add(k_id)
                    ordered_known.append(cand)
    dedup_cube: list[PassiveAdrCauseItem] = []
    seen_cube_inns: set[str] = set(seen_known_inns)
    for c in causes:
        if c.likelihood == "possible_cube":
            k_id = c.inn_en or c.source_label_es
            if k_id not in seen_cube_inns:
                seen_cube_inns.add(k_id)
                dedup_cube.append(c)

    balanced_causes: list[PassiveAdrCauseItem] = []
    if ordered_known:
        # Reserve up to 3-4 slots for distinct direct culprits (especially when >=2 urgent clusters matched)
        max_inter = 1 if len(causes_by_cluster) >= 3 else 2
        balanced_causes.extend(inter_causes[:max_inter])
        balanced_causes.extend(ordered_known[: max(3, 5 - len(balanced_causes))])
        remaining_slots = max(0, 5 - len(balanced_causes))
        balanced_causes.extend(inter_causes[max_inter : max_inter + remaining_slots])
        remaining_slots = max(0, 5 - len(balanced_causes))
        balanced_causes.extend(dedup_cube[:remaining_slots])
    else:
        balanced_causes = (inter_causes + dedup_cube)[:5]
    causes = balanced_causes

    # Build calm, non-diagnostic headline & explanation
    timing_note = (
        " Como comenzó poco después de iniciar o cambiar el esquema, es especialmente útil comentarlo con el equipo médico."
        if timing == "new_after_med"
        else (
            " Como ya estaba presente antes, puede no deberse al medicamento nuevo, pero igual conviene mencionarlo."
            if timing == "ongoing"
            else ""
        )
    )

    if worst_triage == "urgent_er":
        headline = f"Atención prioritaria: la molestia descrita ({detected_labels[0]}) requiere valoración médica HOY"
        explanation = (
            f"Por precaución, los síntomas descritos merecen evaluación médica rápida (emergencias: {emergency_num}). "
            f"Pascal no diagnostica ni descarta urgencias.{timing_note}"
        )
        next_steps.insert(0, f"Acude hoy a evaluación médica / urgencias ({emergency_num}) llevando la lista completa de medicamentos.")
        if suspend_culprits_en:
            culprit_names = ", ".join(active_by_en[i].inn_es for i in sorted(suspend_culprits_en) if i in active_by_en)
            if culprit_names:
                next_steps.insert(
                    1,
                    f"NO tomes la siguiente dosis de {culprit_names} hasta la valoración médica de urgencias de HOY.",
                )
    elif causes and all(c.is_expected_harmless for c in causes):
        worst_triage = "expected_monitor"
        headline = f"Efecto esperado y habitualmente inofensivo ({detected_labels[0]})"
        explanation = (
            "Según la evidencia del esquema actual, esta señal suele ser esperable y pasajera; en general no requiere suspender el tratamiento, "
            f"salvo que se vuelva intensa o se sume a otras molestias.{timing_note}"
        )
    elif causes:
        # Keep badge severity strictly synced with the 24-48h recommendation (never green expected_monitor!)
        if worst_triage == "expected_monitor":
            worst_triage = "consult_24_48h"
        headline = f"Posible relación con el esquema ({detected_labels[0]}): conviene comentarlo en 24–48 h"
        explanation = (
            f"Identifiqué {len(causes)} posible(s) relación(es) descrita(s) con los medicamentos actuales. "
            f"Esto es orientativo y no confirma la causa: evita suspender tratamientos esenciales sin consultar.{timing_note}"
        )
    else:
        worst_triage = "unmatched_general" if worst_triage != "urgent_er" else "urgent_er"
        headline = f"Molestia identificada ({detected_labels[0]}), sin vínculo habitual directo con la lista"
        explanation = (
            "No figura entre los efectos adversos más típicos de los medicamentos ingresados, pero puede tener otra causa clínica "
            f"o ser poco frecuente; si persiste o empeora, consúltalo con un médico.{timing_note}"
        )

    if do_not_stop and worst_triage != "urgent_er":
        next_steps.append(
            f"No suspendas de golpe: {', '.join(do_not_stop[:4])} (consulta primero cómo ajustar con seguridad)."
        )

    return (
        PassiveAdrAssessment(
            has_input=True,
            detected_symptoms_es=detected_labels[:4],
            triage_level=worst_triage,
            headline_es=headline,
            explanation_es=explanation,
            plausible_causes=causes[:5],
            do_not_stop_drugs_es=do_not_stop[:5],
            next_steps_es=next_steps[:4],
            anonymous_report_summary_es=_build_anonymous_summary(active_drugs, detected_labels, causes, timing),
        ),
        suspend_culprits_en,
    )


def evaluate_passive_adr_text(
    symptom_text: str | None,
    timing: Literal["new_after_med", "ongoing", "unclear"],
    active_drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    anticholinergic_burden: AnticholinergicBurdenSummary | None,
    profile: PatientProfileInput,
) -> PassiveAdrAssessment | None:
    """Backwards-compatible wrapper returning only PassiveAdrAssessment."""
    assessment, _ = evaluate_passive_adr_with_holds(
        symptom_text=symptom_text,
        timing=timing,
        active_drugs=active_drugs,
        interactions=interactions,
        anticholinergic_burden=anticholinergic_burden,
        profile=profile,
    )
    return assessment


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
