"""Quick 1-Drug & 1-Supplement Bibliographic Monograph Engine (v2.3.0 — 100% No-SaMD, 0% PHI).

Provides structured reference tables for Renal (eGFR/CrCl brackets), Hepatic (Child-Pugh A/B/C),
Pregnancy by Trimester (PLLR), and Lactation Semaphore aligned strictly with public regulatory
sources (FDA SPL, AEMPS CIMA SmPC §4.2/§4.6, EMA EPAR/HMPC, WHO, NIH ODS).
NEVER takes numeric patient lab values or prescribes individual doses.
"""

from __future__ import annotations

from urllib.parse import quote_plus

from app.data.cyp_phenoconversion import (
    HEPATIC_ALERTS_ES,
    LACTATION_ALERTS_ES,
    PREGNANCY_ADJUSTMENT_NOTES_ES,
    PREGNANCY_ALERTS_ES,
    RENAL_ALERTS_ES,
)
from app.data.drugs_es import DRUG_BY_INN_EN, DrugEntry, find_local_drug
from app.data.supplements_catalog import (
    get_dual_status_profile,
    get_product_category,
    get_product_category_label,
    get_supplement_subtype,
    resolve_effective_product_category,
)
from app.data.transversal_meta import get_transversal_meta
from app.engine.lab_guideline_engine import build_single_drug_guideline_matches
from app.i18n.core import SupportedLang
from app.i18n.drug_names import get_drug_display_name, localize_drug_class_or_role
from app.schemas import (
    LactationGuide,
    OrganBracketRow,
    PregnancyTrimesterGuide,
    QuickMonographResponse,
)

# ---------------------------------------------------------------------------
# Curated Renal 5-Bracket Tables (SmPC §4.2 / FDA SPL — No-SaMD bibliographic)
# ---------------------------------------------------------------------------
_RENAL_TABLES_ES: dict[str, list[tuple[str, str, str]]] = {
    "metformin": [
        ("≥60 mL/min", "standard", "Sin ajuste por función renal según ficha técnica (vigilancia anual de TFGe)."),
        ("45–59 mL/min", "adjust_caution", "Uso posible con vigilancia cada 3–6 meses; revisar factores de acidosis láctica."),
        ("30–44 mL/min", "adjust_caution", "SmPC/FDA: no iniciar de novo; si ya la tomaba, limitar dosis máxima habitual (≤1000 mg/día) con control estrecho."),
        ("15–29 mL/min", "avoid_contraindicated", "Contraindicada en ficha técnica (riesgo de acidosis láctica)."),
        ("<15 / Diálisis", "avoid_contraindicated", "Contraindicada."),
    ],
    "apixaban": [
        ("≥60 mL/min", "standard", "Pauta estándar según indicación clínica (FA no valvular vs ETV)."),
        ("45–59 mL/min", "standard", "Pauta estándar; en FA evaluar criterios combinados de reducción (edad ≥80, peso ≤60 kg, creatinina ≥1.5 mg/dL)."),
        ("30–44 mL/min", "adjust_caution", "Vigilar criterios de reducción de dosis en FA y función renal periódica."),
        ("15–29 mL/min", "adjust_caution", "AEMPS/EMA: en FA suele emplearse dosis reducida (2.5 mg c/12 h) con extrema precaución y vigilancia hemorrágica."),
        ("<15 / Diálisis", "specialist_dialysis", "No recomendado en EMA; en FDA existen datos limitados con seguimiento estricto por nefrología/hematología."),
    ],
    "rivaroxaban": [
        ("≥60 mL/min", "standard", "Pauta estándar (tomar dosis ≥15 mg siempre con comidas)."),
        ("45–59 mL/min", "adjust_caution", "En FA con CrCl 15–49 mL/min, ficha técnica indica dosis reducida (15 mg/día con comida)."),
        ("30–44 mL/min", "adjust_caution", "Dosis reducida en FA (15 mg/día con comida); vigilar sangrado."),
        ("15–29 mL/min", "adjust_caution", "Uso con extrema precaución (15 mg/día en FA según EMA; valorar alternativas en riesgo alto de sangrado)."),
        ("<15 / Diálisis", "avoid_contraindicated", "No recomendado / contraindicado en ficha técnica."),
    ],
    "dabigatran": [
        ("≥60 mL/min", "standard", "Pauta estándar (eliminación ~80% renal)."),
        ("45–59 mL/min", "adjust_caution", "Vigilar función renal ≥1–2 veces/año y evitar inhibidores P-gp potentes."),
        ("30–44 mL/min", "adjust_caution", "Mayor exposición; considerar dosis reducida (110 mg c/12 h EMA) especialmente si edad ≥75–80 años o riesgo de sangrado."),
        ("15–29 mL/min", "avoid_contraindicated", "Contraindicado en EMA (<30 mL/min); FDA contempla dosis reducida 75 mg c/12 h solo con vigilancia estrecha."),
        ("<15 / Diálisis", "avoid_contraindicated", "Contraindicado."),
    ],
    "enoxaparin": [
        ("≥60 mL/min", "standard", "Sin ajuste renal habitual."),
        ("45–59 mL/min", "standard", "Sin ajuste rutinario; vigilar signos de sangrado en cursos prolongados."),
        ("30–44 mL/min", "adjust_caution", "Precaución clínica; vigilar acumulación en tratamientos >7 días."),
        ("15–29 mL/min", "adjust_caution", "SmPC/FDA: requiere ajuste de intervalo/dosis (ej. terapéutica cada 24 h en vez de cada 12 h) y valorar actividad anti-Xa."),
        ("<15 / Diálisis", "specialist_dialysis", "No recomendada en ficha técnica salvo protocolos especializados de hemodiálisis."),
    ],
    "gabapentin": [
        ("≥60 mL/min", "standard", "Sin ajuste renal habitual (excreción 100% renal inalterada)."),
        ("45–59 mL/min", "adjust_caution", "Reducir dosis diaria máxima según ficha técnica (ej. rango 200–700 mg/día en CrCl 30–59)."),
        ("30–44 mL/min", "adjust_caution", "Reducción obligatoria de dosis total por riesgo de sedación, mareo y mioclonías."),
        ("15–29 mL/min", "adjust_caution", "Reducción marcada (ej. 100–300 mg/día según SmPC/FDA)."),
        ("<15 / Diálisis", "specialist_dialysis", "Dosis baja + suplemento post-hemodiálisis según protocolo nefrológico."),
    ],
    "pregabalin": [
        ("≥60 mL/min", "standard", "Sin ajuste renal habitual (excreción >95% renal)."),
        ("45–59 mL/min", "adjust_caution", "En CrCl 30–59 mL/min, reducir ~50% la dosis diaria máxima (máx. habitual 300 mg/día)."),
        ("30–44 mL/min", "adjust_caution", "Reducción ~50% de dosis diaria para prevenir somnolencia, caídas y edema."),
        ("15–29 mL/min", "adjust_caution", "Reducción ~75% (máx. habitual 150 mg/día en 1–2 tomas según SmPC)."),
        ("<15 / Diálisis", "specialist_dialysis", "Dosis mínima diaria + dosis suplementaria post-hemodiálisis."),
    ],
    "ciprofloxacin": [
        ("≥60 mL/min", "standard", "Sin ajuste renal."),
        ("45–59 mL/min", "standard", "Sin ajuste habitual en infecciones no complicadas."),
        ("30–44 mL/min", "adjust_caution", "SmPC/FDA: ajustar dosis o espaciar intervalo (ej. 250–500 mg c/12 h)."),
        ("15–29 mL/min", "adjust_caution", "Espaciar a cada 18–24 h (máx. habitual 250–500 mg c/18–24 h)."),
        ("<15 / Diálisis", "specialist_dialysis", "Administrar tras la sesión de diálisis según protocolo."),
    ],
    "levofloxacin": [
        ("≥60 mL/min", "standard", "Sin ajuste renal."),
        ("45–59 mL/min", "adjust_caution", "En CrCl 20–49 mL/min, mantener dosis inicial y reducir dosis de mantenimiento o espaciar a cada 48 h según indicación."),
        ("30–44 mL/min", "adjust_caution", "Reducción obligatoria de dosis/intervalo (SmPC §4.2)."),
        ("15–29 mL/min", "adjust_caution", "Espaciar a cada 48 h con dosis reducida; vigilar QTc y SNC."),
        ("<15 / Diálisis", "specialist_dialysis", "No se dializa significativamente; requiere pauta cada 48 h supervisada."),
    ],
    "amoxicillin": [
        ("≥60 mL/min", "standard", "Sin ajuste renal."),
        ("45–59 mL/min", "standard", "Sin ajuste renal."),
        ("30–44 mL/min", "standard", "Sin ajuste habitual (>30 mL/min)."),
        ("15–29 mL/min", "adjust_caution", "Espaciar intervalo a cada 12 horas (evitar formulaciones de liberación prolongada)."),
        ("<15 / Diálisis", "specialist_dialysis", "Espaciar a cada 24 horas + dosis adicional post-hemodiálisis."),
    ],
    "nitrofurantoin": [
        ("≥60 mL/min", "standard", "Adecuada en cistitis no complicada."),
        ("45–59 mL/min", "standard", "Usable en cursos cortos (3–5 días) si CrCl ≥45 mL/min (EMA/AEMPS)."),
        ("30–44 mL/min", "avoid_contraindicated", "EMA/AEMPS: contraindicada <45 mL/min por baja concentración urinaria y toxicidad pulmonar/neuropatía."),
        ("15–29 mL/min", "avoid_contraindicated", "Contraindicada (ineficaz en orina y tóxica sistémica)."),
        ("<15 / Diálisis", "avoid_contraindicated", "Contraindicada."),
    ],
    "allopurinol": [
        ("≥60 mL/min", "standard", "Inicio gradual (100 mg/día) con titulación según ácido úrico."),
        ("45–59 mL/min", "adjust_caution", "Iniciar con dosis baja (≤100 mg/día) y titular lentamente vigilando rash (SCAR)."),
        ("30–44 mL/min", "adjust_caution", "Iniciar con 50–100 mg/día y escalar con precaución por acumulación de oxipurinol."),
        ("15–29 mL/min", "adjust_caution", "Iniciar con 50 mg/día (o 100 mg días alternos) y control estrecho."),
        ("<15 / Diálisis", "specialist_dialysis", "Ajuste estricto por nefrología/reumatología (oxipurinol dializable)."),
    ],
    "digoxin": [
        ("≥60 mL/min", "standard", "Margen terapéutico estrecho; vigilar K+ y función renal."),
        ("45–59 mL/min", "adjust_caution", "Reducir dosis de mantenimiento y vigilar signos de intoxicación + digoxinemia."),
        ("30–44 mL/min", "adjust_caution", "Reducción significativa (ej. 0.0625–0.125 mg/día o días alternos) + niveles plasmáticos."),
        ("15–29 mL/min", "adjust_caution", "Alto riesgo de toxicidad; ajustar dosis con niveles séricos y K+/Mg2+."),
        ("<15 / Diálisis", "specialist_dialysis", "No se elimina eficazmente por diálisis; manejo estricto por especialista."),
    ],
    "lithium": [
        ("≥60 mL/min", "standard", "Monitorizar litemia, creatinina/TFGe y TSH periódicamente."),
        ("45–59 mL/min", "adjust_caution", "Mayor riesgo de acumulación; controles más frecuentes de litemia y TFGe."),
        ("30–44 mL/min", "adjust_caution", "Precaución alta: reducir dosis guiada por litemia y coordinación psiquiatría-nefrología."),
        ("15–29 mL/min", "avoid_contraindicated", "Evitar salvo indicación insustituible bajo monitoreo hospitalario estrecho."),
        ("<15 / Diálisis", "avoid_contraindicated", "Contraindicado de rutina (toxicidad neurológica/renal severa)."),
    ],
    "spironolactone": [
        ("≥60 mL/min", "standard", "Vigilar potasio (K+) y creatinina al iniciar y tras cambios de dosis."),
        ("45–59 mL/min", "adjust_caution", "Vigilar K+ sérico (riesgo aumentado si se combina con IECA/ARA-II)."),
        ("30–44 mL/min", "adjust_caution", "Dosis bajas (ej. 12.5–25 mg/día o días alternos) con control estrecho de K+."),
        ("15–29 mL/min", "avoid_contraindicated", "Contraindicada / evitar en ficha técnica por alto riesgo de hiperpotasemia grave."),
        ("<15 / Diálisis", "avoid_contraindicated", "Contraindicada."),
    ],
    "alendronate": [
        ("≥60 mL/min", "standard", "Sin ajuste renal."),
        ("45–59 mL/min", "standard", "Sin ajuste renal."),
        ("30–44 mL/min", "adjust_caution", "AEMPS/FDA: no recomendado si CrCl <35 mL/min."),
        ("15–29 mL/min", "avoid_contraindicated", "No recomendado / evitar (<35 mL/min)."),
        ("<15 / Diálisis", "avoid_contraindicated", "Contraindicado / no recomendado."),
    ],
    "methotrexate": [
        ("≥60 mL/min", "standard", "Pauta semanal + ácido fólico; hemograma y creatinina periódicos."),
        ("45–59 mL/min", "adjust_caution", "Mayor riesgo de mielosupresión; considerar reducción de dosis y vigilancia hematológica."),
        ("30–44 mL/min", "adjust_caution", "Reducir dosis (~50%) o valorar alternativa (alto riesgo de pancitopenia)."),
        ("15–29 mL/min", "avoid_contraindicated", "Contraindicado / evitar (riesgo letal de toxicidad medular)."),
        ("<15 / Diálisis", "avoid_contraindicated", "Contraindicado."),
    ],
    "colchicine": [
        ("≥60 mL/min", "standard", "Sin ajuste renal habitual (evitar inhibidores CYP3A4/P-gp)."),
        ("45–59 mL/min", "standard", "Vigilar toxicidad GI/neuromuscular."),
        ("30–44 mL/min", "adjust_caution", "No repetir ciclos agudos con frecuencia; reducir dosis de profilaxis (SmPC/FDA)."),
        ("15–29 mL/min", "adjust_caution", "Reducción marcada de dosis y contraindicación estricta junto a inhibidores CYP3A4/P-gp."),
        ("<15 / Diálisis", "avoid_contraindicated", "Evitar / contraindicada en diálisis (no dializable, toxicidad medular/muscular)."),
    ],
    "sitagliptin": [
        ("≥60 mL/min", "standard", "Dosis habitual 100 mg/día."),
        ("45–59 mL/min", "standard", "Dosis habitual 100 mg/día (≥45 mL/min)."),
        ("30–44 mL/min", "adjust_caution", "SmPC/FDA: reducir a 50 mg/día."),
        ("15–29 mL/min", "adjust_caution", "SmPC/FDA: reducir a 25 mg/día."),
        ("<15 / Diálisis", "specialist_dialysis", "25 mg/día independiente del horario de diálisis."),
    ],
    "empagliflozin": [
        ("≥60 mL/min", "standard", "Pauta estándar (efecto glucémico y cardiorrenal plenos)."),
        ("45–59 mL/min", "standard", "Sin ajuste (beneficio cardiorrenal KDIGO confirmado)."),
        ("30–44 mL/min", "adjust_caution", "Beneficio cardiorrenal mantenido (10 mg/día); menor potencia hipoglucemiante."),
        ("15–29 mL/min", "adjust_caution", "KDIGO/SmPC: se puede iniciar/mantener 10 mg/día hasta TFGe ≥20 mL/min por protección renal/IC; vigilar volemia."),
        ("<15 / Diálisis", "avoid_contraindicated", "No iniciar en diálisis (consultar nefrología si ya estaba en curso)."),
    ],
    "dapagliflozin": [
        ("≥60 mL/min", "standard", "Pauta estándar 10 mg/día."),
        ("45–59 mL/min", "standard", "Sin ajuste (beneficio cardiorrenal KDIGO confirmado)."),
        ("30–44 mL/min", "adjust_caution", "Protección renal/IC mantenida (10 mg/día); menor eficacia glucémica."),
        ("15–29 mL/min", "adjust_caution", "SmPC/KDIGO: se puede iniciar si TFGe ≥25 mL/min y continuar hasta diálisis bajo seguimiento nefrológico."),
        ("<15 / Diálisis", "avoid_contraindicated", "No iniciar en diálisis."),
    ],
}

# NSAIDs share a clean bibliographic renal profile
_NSAID_RENAL_INNS = frozenset({
    "ibuprofen", "naproxen", "diclofenac", "ketorolac", "celecoxib",
    "meloxicam", "etoricoxib", "ketoprofen", "dexketoprofen", "indomethacin", "piroxicam",
})
_NSAID_RENAL_TABLE: list[tuple[str, str, str]] = [
    ("≥60 mL/min", "standard", "Usar la menor dosis eficaz durante el menor tiempo posible; vigilar hidratación."),
    ("45–59 mL/min", "adjust_caution", "Precaución (riesgo de deterioro agudo de TFGe, especialmente junto a IECA/ARA-II + diurético = «triple whammy»)."),
    ("30–44 mL/min", "avoid_contraindicated", "Evitar AINEs sistémicos según guías KDIGO y fichas técnicas (riesgo de FRA e hiperpotasemia)."),
    ("15–29 mL/min", "avoid_contraindicated", "Contraindicados / evitar."),
    ("<15 / Diálisis", "avoid_contraindicated", "Contraindicados (riesgo de pérdida de función renal residual y sangrado GI)."),
]

# Predominantly non-renal clearance drugs (no routine renal dose adjustment per SmPC)
_NON_RENAL_CLEARANCE_INNS = frozenset({
    "levothyroxine", "atorvastatin", "simvastatin", "amlodipine", "nifedipine",
    "omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole",
    "sertraline", "fluoxetine", "escitalopram", "citalopram", "mirtazapine",
    "azithromycin", "clindamycin", "doxycycline", "metronidazole", "linagliptin",
    "clopidogrel", "warfarin", "acenocoumarol", "losartan", "valsartan", "telmisartan",
    "carvedilol", "metoprolol", "propranolol", "acetaminophen", "prednisone",
    "salbutamol", "budesonide", "fluticasone", "montelukast", "loratadine",
    "vitamin d", "vitamin b12", "folic acid", "biotin", "vitamin e", "vitamin k",
    "thiamine", "omega 3", "melatonin", "coenzyme q10", "probiotics", "collagen",
})

# ---------------------------------------------------------------------------
# Curated Hepatic Child-Pugh A / B / C Reference Tables (SmPC §4.2 / FDA SPL)
# ---------------------------------------------------------------------------
_HEPATIC_TABLES_ES: dict[str, list[tuple[str, str, str]]] = {
    "acetaminophen": [
        ("Child-Pugh A (leve)", "standard", "Usable con prudencia (límite conservador ≤2–3 g/día; evitar alcohol)."),
        ("Child-Pugh B (moderada)", "adjust_caution", "Limitar estrictamente a ≤2 g/día en tomas espaciadas; evitar alcohol."),
        ("Child-Pugh C (grave)", "adjust_caution", "Uso solo puntual a dosis reducida (≤2 g/día) bajo supervisión médica; evitar si desnutrición o consumo activo de alcohol."),
    ],
    "atorvastatin": [
        ("Child-Pugh A (leve)", "adjust_caution", "Vigilar transaminasas basales; usar con precaución en enfermedad hepática crónica estable."),
        ("Child-Pugh B (moderada)", "avoid_contraindicated", "Exposición muy aumentada (AUC ×4–11); evitar en hepatopatía activa o transaminasas >3× LSN."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Contraindicada en ficha técnica."),
    ],
    "simvastatin": [
        ("Child-Pugh A (leve)", "adjust_caution", "Precaución y control basal de transaminasas."),
        ("Child-Pugh B (moderada)", "avoid_contraindicated", "Contraindicada en enfermedad hepática activa."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Contraindicada."),
    ],
    "rosuvastatin": [
        ("Child-Pugh A (leve)", "standard", "Sin ajuste habitual en hepatopatía leve sin elevación activa de transaminasas."),
        ("Child-Pugh B (moderada)", "adjust_caution", "Aumento de exposición en puntuaciones Child-Pugh 8–9; limitar dosis o evitar si enfermedad activa."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Contraindicada."),
    ],
    "warfarin": [
        ("Child-Pugh A (leve)", "adjust_caution", "Mayor sensibilidad por menor síntesis hepática de factores de coagulación; titular con INR estrecho."),
        ("Child-Pugh B (moderada)", "adjust_caution", "Alto riesgo de sangrado y variabilidad de INR; control especializado."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Contraindicada / riesgo hemorrágico muy elevado."),
    ],
    "apixaban": [
        ("Child-Pugh A (leve)", "standard", "Usable con precaución (control basal de pruebas hepáticas)."),
        ("Child-Pugh B (moderada)", "adjust_caution", "Experiencia clínica limitada; usar con cautela si no hay coagulopatía asociada."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "No recomendado / contraindicado en ficha técnica."),
    ],
    "rivaroxaban": [
        ("Child-Pugh A (leve)", "standard", "Sin ajuste en Child-Pugh A sin coagulopatía."),
        ("Child-Pugh B (moderada)", "avoid_contraindicated", "Contraindicado en SmPC/FDA (exposición AUC >2 veces y riesgo hemorrágico)."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Contraindicado."),
    ],
    "valproic acid": [
        ("Child-Pugh A (leve)", "avoid_contraindicated", "Riesgo de hepatotoxicidad severa e hiperamonemia; evitar en enfermedad hepática significativa."),
        ("Child-Pugh B (moderada)", "avoid_contraindicated", "Contraindicado."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Contraindicado."),
    ],
    "methotrexate": [
        ("Child-Pugh A (leve)", "adjust_caution", "Riesgo de hepatotoxicidad/fibrosis; evitar alcohol y vigilar transaminasas."),
        ("Child-Pugh B (moderada)", "avoid_contraindicated", "Contraindicado en enfermedad hepática crónica moderada/grave."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Contraindicado."),
    ],
    "diazepam": [
        ("Child-Pugh A (leve)", "adjust_caution", "Vida media muy prolongada (metabolitos activos); preferir lorazepam/oxazepam si se requiere ansiolítico."),
        ("Child-Pugh B (moderada)", "avoid_contraindicated", "Alto riesgo de acumulación y precipitación de encefalopatía hepática."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Contraindicado (riesgo de coma/encefalopatía hepática)."),
    ],
    "green tea extract": [
        ("Child-Pugh A (leve)", "adjust_caution", "Evitar extractos concentrados EGCG en ayunas (casos de lesión hepática documentados por EFSA)."),
        ("Child-Pugh B (moderada)", "avoid_contraindicated", "Evitar suplementos concentrados de té verde."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Evitar completamente."),
    ],
    "red yeast rice": [
        ("Child-Pugh A (leve)", "adjust_caution", "Contiene lovastatina natural (monacolina K): mismas precauciones hepáticas que una estatina."),
        ("Child-Pugh B (moderada)", "avoid_contraindicated", "Evitar en enfermedad hepática activa."),
        ("Child-Pugh C (grave)", "avoid_contraindicated", "Evitar completamente."),
    ],
}

# ---------------------------------------------------------------------------
# Curated Pregnancy Trimester & Lactation Classification (>85% Catalog Coverage)
# ---------------------------------------------------------------------------
_PREG_CONTRA_INNS = frozenset({
    "valproic acid", "methotrexate", "isotretinoin", "warfarin", "acenocoumarol",
    "atorvastatin", "rosuvastatin", "simvastatin", "pravastatin", "pitavastatin", "fluvastatin",
    "red yeast rice", "finasteride", "dutasteride", "mycophenolate", "leflunomide",
    "misoprostol", "ribavirin", "thalidomide", "ergotamine", "topiramate", "carbamazepine",
    "phenytoin", "lithium", "bosentan", "amiodarone", "st johns wort", "berberine",
})

_PREG_RAAS_INNS = frozenset({
    "enalapril", "lisinopril", "ramipril", "perindopril", "captopril", "benazepril",
    "losartan", "valsartan", "candesartan", "telmisartan", "irbesartan", "olmesartan",
    "sacubitril/valsartan", "aliskiren",
})

_PREG_COMPATIBLE_INNS = frozenset({
    "levothyroxine", "amoxicillin", "amoxicillin clavulanate", "cephalexin", "cefadroxil",
    "azithromycin", "erythromycin", "acetaminophen", "labetalol", "methyldopa", "nifedipine",
    "insulin", "insulin glargine", "insulin lispro", "insulin aspart", "metformin",
    "omeprazole", "pantoprazole", "famotidine", "salbutamol", "budesonide", "loratadine",
    "cetirizine", "doxylamine", "pyridoxine", "folic acid", "ferrous sulfate", "calcium carbonate",
    "vitamin d", "vitamin b12", "vitamin c", "magnesium", "probiotics", "psyllium",
    "enoxaparin", "aspirin", "ondansetron",
})

_LACTATION_COMPATIBLE_INNS = frozenset({
    "acetaminophen", "ibuprofen", "naproxen", "amoxicillin", "amoxicillin clavulanate",
    "cephalexin", "azithromycin", "clindamycin", "erythromycin", "levothyroxine",
    "metformin", "insulin", "insulin glargine", "insulin lispro", "insulin aspart",
    "labetalol", "nifedipine", "methyldopa", "enalapril", "captopril", "metoprolol",
    "propranolol", "amlodipine", "hydrochlorothiazide", "sertraline", "paroxetine",
    "omeprazole", "pantoprazole", "esomeprazole", "famotidine", "salbutamol",
    "budesonide", "fluticasone", "montelukast", "loratadine", "cetirizine",
    "prednisone", "prednisolone", "warfarin", "acenocoumarol", "enoxaparin",
    "heparin", "digoxin", "acyclovir", "valacyclovir", "fluconazole", "clotrimazole",
    "sumatriptan", "ondansetron", "metoclopramide", "domperidone", "doxylamine",
    "vitamin d", "vitamin b12", "folic acid", "pyridoxine", "vitamin c", "biotin",
    "thiamine", "calcium carbonate", "ferrous sulfate", "magnesium", "zinc",
    "selenium", "omega 3", "multivitamin", "probiotics", "psyllium", "collagen",
    "vitamin k", "vitamin e", "potassium chloride", "dolutegravir", "tenofovir disoproxil",
    "lamivudine", "emtricitabine", "rifampin", "isoniazid", "ethambutol", "pyrazinamide",
    "gabapentin", "lamotrigine", "levetiracetam", "carbamazepine", "valproic acid",
    "furosemide", "spironolactone", "nitrofurantoin", "trimethoprim", "doxycycline",
    "ciprofloxacin", "metronidazole", "atorvastatin", "rosuvastatin", "clopidogrel",
    "bisoprolol", "losartan", "valsartan", "candesartan", "fexofenadine", "desloratadine",
    "loperamide", "simethicone", "lactulose", "polyethylene glycol", "sucralfate",
    "tamsulosin", "allopurinol", "colchicine", "hydroxychloroquine", "sulfasalazine",
    "azathioprine", "tacrolimus", "cyclosporine", "quetiapine", "olanzapine", "risperidone",
    "haloperidol", "fluoxetine", "escitalopram", "citalopram", "venlafaxine", "duloxetine",
    "mirtazapine", "amitriptyline", "nortriptyline", "bupropion", "methylphenidate",
    "morphine", "oxycodone", "lidocaine", "bupivacaine", "iron",
})

_LACTATION_CAUTION_INNS = frozenset({
    "fluoxetine", "citalopram", "diazepam", "alprazolam", "clonazepam", "lorazepam",
    "zolpidem", "zopiclone", "tramadol", "pregabalin", "atenolol", "sotalol",
    "aspirin", "ketorolac", "celecoxib", "diclofenac", "meloxicam", "metronidazole",
    "ciprofloxacin", "levofloxacin", "doxycycline", "nitrofurantoin", "clarithromycin",
    "ethinylestradiol", "oral contraceptive", "pseudoephedrine", "phenylephrine",
    "diphenhydramine", "chlorpheniramine", "hydroxyzine", "gabapentin", "topiramate",
    "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "semaglutide", "liraglutide",
    "tirzepatide", "empagliflozin", "dapagliflozin", "sitagliptin", "glimepiride",
    "glibenclamide", "melatonin", "valerian", "ashwagandha", "ginkgo biloba",
    "turmeric", "ginseng", "garlic extract", "coenzyme q10", "glucosamine",
    "milk thistle", "cranberry", "activated charcoal", "green tea extract",
})

_LACTATION_AVOID_INNS = frozenset({
    "amiodarone", "lithium", "methotrexate", "isotretinoin", "codeine",
    "mycophenolate", "leflunomide", "ergotamine", "bromocriptine", "cabergoline",
    "clozapine", "doxepin", "chloramphenicol", "linezolid", "ribavirin",
    "tamoxifen", "cyclophosphamide", "fluorouracil", "capecitabine", "paclitaxel",
    "cannabidiol", "st johns wort", "red yeast rice", "berberine", "atorvastatin",
    "simvastatin", "rosuvastatin", "pravastatin", "finasteride", "dutasteride",
    "bismuth subsalicylate",
})


def _build_renal_section(entry: DrugEntry, lang: SupportedLang) -> tuple[list[OrganBracketRow], str]:
    inn = entry.inn_en.lower()
    raw_rows = _RENAL_TABLES_ES.get(inn)
    if not raw_rows and inn in _NSAID_RENAL_INNS:
        raw_rows = _NSAID_RENAL_TABLE
    if raw_rows:
        brackets = [
            OrganBracketRow(bracket_label=lbl, status=st, guidance_text=txt)  # type: ignore[arg-type]
            for lbl, st, txt in raw_rows
        ]
        note = {
            "es": "Tabla bibliográfica orientativa según SmPC §4.2 / FDA SPL (no sustituye el cálculo clínico individual).",
            "en": "Bibliographic reference table aligned with SmPC §4.2 / FDA SPL (never replaces individualized clinical dosing).",
            "pt": "Tabela bibliográfica orientativa conforme SmPC §4.2 / FDA SPL (não substitui o ajuste clínico individual).",
        }[lang]
        return brackets, note

    # Fallback from RENAL_ALERTS_ES if present
    renal_alert = RENAL_ALERTS_ES.get(inn)
    if renal_alert:
        mod_txt = renal_alert.get("moderate_ckd") or renal_alert.get("severe_ckd") or "Evaluar ajuste renal según ficha técnica."
        sev_txt = renal_alert.get("severe_ckd") or mod_txt
        brackets = [
            OrganBracketRow(bracket_label="≥60 mL/min", status="standard", guidance_text="Pauta habitual según indicación."),
            OrganBracketRow(bracket_label="45–59 mL/min", status="adjust_caution", guidance_text=mod_txt),
            OrganBracketRow(bracket_label="30–44 mL/min", status="adjust_caution", guidance_text=mod_txt),
            OrganBracketRow(bracket_label="15–29 mL/min", status="avoid_contraindicated", guidance_text=sev_txt),
            OrganBracketRow(bracket_label="<15 / Diálisis", status="specialist_dialysis", guidance_text=sev_txt),
        ]
        note = {
            "es": "Requiere precaución o ajuste en enfermedad renal crónica según ficha técnica oficial.",
            "en": "Requires caution or dose adjustment in chronic kidney disease per official product labeling.",
            "pt": "Requer cautela ou ajuste na doença renal crônica conforme bula oficial.",
        }[lang]
        return brackets, note

    if inn in _NON_RENAL_CLEARANCE_INNS:
        brackets = [
            OrganBracketRow(bracket_label="≥60 mL/min", status="standard", guidance_text="Sin ajuste renal rutinario (eliminación predominantemente no renal)."),
            OrganBracketRow(bracket_label="30–59 mL/min", status="standard", guidance_text="Generalmente sin ajuste renal específico; vigilar respuesta clínica."),
            OrganBracketRow(bracket_label="<30 / Diálisis", status="adjust_caution", guidance_text="Sin ajuste renal estándar en la mayoría de los casos; verificar ficha técnica en ERC avanzada."),
        ]
        note = {
            "es": "Eliminación predominantemente no renal: habitualmente no exige ajuste por TFGe (verificar ficha técnica en diálisis).",
            "en": "Predominantly non-renal clearance: routine eGFR adjustment is usually not required (verify SmPC/SPL in dialysis).",
            "pt": "Eliminação predominantemente não renal: em geral não exige ajuste por TFGe (conferir bula em diálise).",
        }[lang]
        return brackets, note

    brackets = [
        OrganBracketRow(bracket_label="≥60 mL/min", status="standard", guidance_text="Pauta habitual según ficha técnica."),
        OrganBracketRow(bracket_label="30–59 mL/min", status="adjust_caution", guidance_text="Consultar sección 4.2 de ficha técnica (SmPC/FDA SPL) si existe ERC moderada."),
        OrganBracketRow(bracket_label="<30 / Diálisis", status="specialist_dialysis", guidance_text="Verificar ajuste o alternativa en ficha técnica oficial antes de administrar en ERC grave."),
    ]
    note = {
        "es": "Confirmar ajuste específico en ficha técnica oficial (AEMPS CIMA / FDA SPL) si existe deterioro renal.",
        "en": "Confirm specific renal guidance in official labeling (FDA SPL / EMA SmPC) in renal impairment.",
        "pt": "Confirmar ajuste específico em bula oficial (ANVISA / FDA SPL / EMA) em caso de doença renal.",
    }[lang]
    return brackets, note


def _build_hepatic_section(entry: DrugEntry, lang: SupportedLang) -> tuple[list[OrganBracketRow], str]:
    inn = entry.inn_en.lower()
    raw_rows = _HEPATIC_TABLES_ES.get(inn)
    if raw_rows:
        brackets = [
            OrganBracketRow(bracket_label=lbl, status=st, guidance_text=txt)  # type: ignore[arg-type]
            for lbl, st, txt in raw_rows
        ]
        note = {
            "es": "Referencia Child-Pugh según SmPC §4.2 / FDA SPL (valoración médica individual imprescindible).",
            "en": "Child-Pugh reference per SmPC §4.2 / FDA SPL (individualized clinician review required).",
            "pt": "Referência Child-Pugh conforme SmPC §4.2 / FDA SPL (avaliação médica individual indispensável).",
        }[lang]
        return brackets, note

    hep_alert = HEPATIC_ALERTS_ES.get(inn)
    if hep_alert:
        txt = hep_alert if isinstance(hep_alert, str) else str(hep_alert)
        brackets = [
            OrganBracketRow(bracket_label="Child-Pugh A (leve)", status="adjust_caution", guidance_text=f"Precaución clínica: {txt}"),
            OrganBracketRow(bracket_label="Child-Pugh B (moderada)", status="adjust_caution", guidance_text=f"Valorar reducción de dosis o alternativa: {txt}"),
            OrganBracketRow(bracket_label="Child-Pugh C (grave)", status="avoid_contraindicated", guidance_text=f"Evitar salvo indicación especializada: {txt}"),
        ]
        note = {
            "es": "Metabolismo hepático relevante o riesgo hepatotóxico descrito en ficha técnica.",
            "en": "Clinically relevant hepatic metabolism or hepatotoxicity precaution described in labeling.",
            "pt": "Metabolismo hepático relevante ou precaução hepática descrita em bula oficial.",
        }[lang]
        return brackets, note

    brackets = [
        OrganBracketRow(bracket_label="Child-Pugh A (leve)", status="standard", guidance_text="Habitualmente sin ajuste específico en hepatopatía leve."),
        OrganBracketRow(bracket_label="Child-Pugh B (moderada)", status="adjust_caution", guidance_text="Vigilar tolerancia clínica; revisar SmPC §4.2 si metabolismo hepático predominante."),
        OrganBracketRow(bracket_label="Child-Pugh C (grave)", status="adjust_caution", guidance_text="Datos limitados en cirrosis avanzada; verificar ficha técnica oficial."),
    ]
    note = {
        "es": "Sin alerta hepática mayor curada; verificar ficha técnica oficial en cirrosis Child-Pugh B/C.",
        "en": "No major curated hepatic restriction; verify official labeling in Child-Pugh B/C cirrhosis.",
        "pt": "Sem restrição hepática maior curada; conferir bula oficial em cirrose Child-Pugh B/C.",
    }[lang]
    return brackets, note


def _build_pregnancy_section(entry: DrugEntry, lang: SupportedLang) -> PregnancyTrimesterGuide:
    inn = entry.inn_en.lower()
    preg_alert = PREGNANCY_ALERTS_ES.get(inn)
    preg_note = PREGNANCY_ADJUSTMENT_NOTES_ES.get(inn)

    if inn in _PREG_CONTRA_INNS:
        lbl = {"es": "Evitar / Contraindicado en embarazo", "en": "Avoid / Contraindicated in pregnancy", "pt": "Evitar / Contraindicado na gravidez"}[lang]
        summary = preg_alert or "Riesgo fetal documentado en ficha técnica (PLLR / SmPC §4.6). Confirmar reemplazo seguro con obstetricia."
        return PregnancyTrimesterGuide(
            overall_status="avoid_contraindicated",
            overall_label=lbl,
            trimester_1="Evitar: periodo crítico de organogénesis (riesgo teratogénico / pérdida gestacional documentado).",
            trimester_2="Evitar: riesgo de toxicidad fetal mantenido.",
            trimester_3="Evitar: riesgo fetal/neonatal elevado.",
            clinical_summary=summary,
        )

    if inn in _PREG_RAAS_INNS:
        lbl = {"es": "Evitar (toxicidad fetal 2.º y 3.º trimestre)", "en": "Avoid (2nd & 3rd trimester fetal toxicity)", "pt": "Evitar (toxicidade fetal 2º e 3º trimestres)"}[lang]
        return PregnancyTrimesterGuide(
            overall_status="avoid_contraindicated",
            overall_label=lbl,
            trimester_1="Suspender apenas se confirme embarazo y cambiar a antihipertensivo compatible (ej. labetalol, nifedipino, metildopa).",
            trimester_2="Contraindicado (FDA Boxed Warning): toxicidad renal fetal, oligohidramnios e hipoplasia pulmonar.",
            trimester_3="Contraindicado: fallo renal fetal, anuria neonatal y riesgo de muerte fetal.",
            clinical_summary=preg_alert or "Los IECA y ARA-II llevan advertencia mayor (Boxed Warning) por toxicidad fetal directa en 2.º y 3.º trimestre.",
        )

    if inn in _NSAID_RENAL_INNS:
        lbl = {"es": "Evitar desde semana 20 (3.º trimestre contraindicado)", "en": "Avoid from week 20 (3rd trimester contraindicated)", "pt": "Evitar a partir da semana 20 (3º trimestre contraindicado)"}[lang]
        return PregnancyTrimesterGuide(
            overall_status="avoid_contraindicated",
            overall_label=lbl,
            trimester_1="Precaución: evitar salvo indicación puntual breve; preferir paracetamol para fiebre/dolor.",
            trimester_2="FDA Warning (≥20 semanas): riesgo de disfunción renal fetal y oligohidramnios; evitar.",
            trimester_3="Contraindicado (≥28–30 semanas): cierre prematuro del conducto arterioso fetal y sangrado materno.",
            clinical_summary=preg_alert or "Alerta FDA/EMA sobre AINEs desde la semana 20 (oligohidramnios) y contraindicación en 3.º trimestre (conducto arterioso).",
        )

    if inn in _PREG_COMPATIBLE_INNS:
        lbl = {"es": "Uso habitual compatible (con control obstétrico)", "en": "Commonly compatible (with obstetric review)", "pt": "Uso habitual compatível (com acompanhamento obstétrico)"}[lang]
        extra = preg_note or "Amplia experiencia clínica en embarazo según guías obstétricas y fichas técnicas oficiales."
        t1 = (
            "Crucial mantener y reevaluar TSH al confirmar embarazo (suele requerirse aumento ~25–30% guiado por médico)."
            if inn == "levothyroxine"
            else "Opción habitual compatible cuando está clínicamente indicada."
        )
        return PregnancyTrimesterGuide(
            overall_status="compatible_preferred",
            overall_label=lbl,
            trimester_1=t1,
            trimester_2="Compatible con seguimiento obstétrico habitual.",
            trimester_3="Compatible; confirmar pauta en control prenatal.",
            clinical_summary=extra,
        )

    if preg_alert:
        lbl = {"es": "Precaución · Valorar riesgo/beneficio", "en": "Caution · Benefit-risk evaluation", "pt": "Cautela · Avaliar risco-benefício"}[lang]
        return PregnancyTrimesterGuide(
            overall_status="caution_benefit_risk",
            overall_label=lbl,
            trimester_1="Evaluar riesgo/beneficio con el médico antes de iniciar o suspender.",
            trimester_2="Seguimiento obstétrico si se mantiene el tratamiento.",
            trimester_3="Vigilar posibles efectos neonatales al final del embarazo según ficha técnica.",
            clinical_summary=preg_alert,
        )

    lbl = {"es": "Datos limitados · Confirmar en consulta", "en": "Limited data · Confirm with clinician", "pt": "Dados limitados · Confirmar na consulta"}[lang]
    return PregnancyTrimesterGuide(
        overall_status="limited_data",
        overall_label=lbl,
        trimester_1="Evitar automedicación o suplementos no esenciales en 1.º trimestre sin revisión obstétrica.",
        trimester_2="Confirmar compatibilidad en ficha técnica oficial (PLLR / SmPC §4.6).",
        trimester_3="Confirmar seguridad en 3.º trimestre y parto con el prescriptor.",
        clinical_summary="Evidencia humana limitada en ficha técnica; confirmar siempre con tu obstetra o médico tratante.",
    )


def _build_lactation_section(entry: DrugEntry, lang: SupportedLang) -> LactationGuide:
    inn = entry.inn_en.lower()
    lact_alert = LACTATION_ALERTS_ES.get(inn)

    if inn in _LACTATION_AVOID_INNS:
        lbl = {"es": "Evitar durante la lactancia", "en": "Avoid during breastfeeding", "pt": "Evitar durante a amamentação"}[lang]
        return LactationGuide(
            status="avoid",
            status_label=lbl,
            summary=lact_alert or "Paso significativo a la leche materna o riesgo de efectos adversos relevantes en el lactante según ficha técnica (SmPC §4.6 / FDA PLLR).",
            practical_tip="Consultar alternativa compatible con la lactancia antes de administrar.",
        )

    if inn in _LACTATION_CAUTION_INNS or lact_alert:
        lbl = {"es": "Precaución · Vigilar al lactante", "en": "Caution · Monitor infant", "pt": "Cautela · Observar o lactente"}[lang]
        return LactationGuide(
            status="caution",
            status_label=lbl,
            summary=lact_alert or "Paso moderado o datos parciales en leche materna; evaluar alternativa de menor paso o vigilar somnolencia, succión o irritabilidad en el bebé.",
            practical_tip="Si se indica, preferir la menor dosis eficaz y tomar justo después de una toma del bebé cuando sea posible.",
        )

    if inn in _LACTATION_COMPATIBLE_INNS:
        lbl = {"es": "Compatible con la lactancia (bajo paso)", "en": "Compatible with breastfeeding (low transfer)", "pt": "Compatível com a amamentação (baixo passo)"}[lang]
        return LactationGuide(
            status="compatible",
            status_label=lbl,
            summary="Paso mínimo a la leche materna y amplio historial de seguridad en lactancia según fichas técnicas (AEMPS/EMA/FDA) y guías OMS.",
            practical_tip="No requiere suspender la lactancia; seguir la dosis habitual indicada.",
        )

    lbl = {"es": "Datos limitados en lactancia", "en": "Limited lactation data", "pt": "Dados limitados na lactação"}[lang]
    return LactationGuide(
        status="limited_data",
        status_label=lbl,
        summary="Datos clínicos limitados sobre excreción en leche materna; contrastar en consulta médica/pediátrica antes de usar.",
        practical_tip="Evitar suplementos o fármacos no esenciales sin confirmación profesional durante la lactancia.",
    )


def build_quick_monograph(
    query: str,
    lang: SupportedLang = "es",
    country_iso2: str = "CL",
) -> QuickMonographResponse | None:
    """Resolve 1 medication or 1 supplement and return its structured bibliographic quick monograph."""
    clean = (query or "").strip()
    if not clean:
        return None
    entry: DrugEntry | None = DRUG_BY_INN_EN.get(clean.lower())
    matched_alias: str | None = None
    if entry is None:
        entry, matched_alias = find_local_drug(clean, country_iso2=country_iso2)
    if entry is None:
        return None

    cat, sub, is_dual, reg_note, rx_disp_override = resolve_effective_product_category(
        entry.inn_en, clean, matched_alias, lang=lang
    )
    dual_prof = get_dual_status_profile(entry.inn_en)
    meta = get_transversal_meta(entry.inn_en, entry.therapeutic_class_es)
    display_name = rx_disp_override or get_drug_display_name(entry.inn_en, entry.inn_es, lang)
    renal_brackets, renal_note = _build_renal_section(entry, lang)
    hepatic_brackets, hepatic_note = _build_hepatic_section(entry, lang)
    pregnancy = _build_pregnancy_section(entry, lang)
    lactation = _build_lactation_section(entry, lang)
    guideline_matches = build_single_drug_guideline_matches(
        inn_en=entry.inn_en,
        display_name=display_name,
        product_category=cat,
        lang=lang,
    )

    supp_disclaimer: str | None = None
    if cat == "supplement":
        supp_disclaimer = {
            "es": "Suplemento / Vitamina / Fitoterápico — NO es un medicamento y no sustituye tratamientos recetados, pero SÍ puede interactuar con fármacos o alterar exámenes de sangre.",
            "en": "Dietary Supplement / Vitamin / Herbal — NOT a prescription drug and never replaces medical treatment, yet it CAN interact with medications or skew lab tests.",
            "pt": "Suplemento / Vitamina / Fitoterápico — NÃO é um medicamento e não substitui tratamentos médicos, mas PODE interagir com remédios ou alterar exames de sangue.",
        }[lang]

    cat_label = get_product_category_label(cat, sub, lang)
    if is_dual and cat == "medication":
        cat_label = {
            "es": "Medicamento registrado (doble estatus)",
            "en": "Registered Medication (dual status)",
            "pt": "Medicamento registrado (duplo status)",
        }[lang]

    therapeutic_cls = localize_drug_class_or_role(entry.therapeutic_class_es, lang)
    patient_role = localize_drug_class_or_role(meta.patient_role_es, lang)
    if is_dual and cat == "medication":
        therapeutic_cls = therapeutic_cls.replace("Suplemento", "Medicamento registrado").replace("suplemento", "medicamento registrado")
        patient_role = patient_role.replace("Suplemento", "Medicamento").replace("suplemento", "medicamento")

    q_en = quote_plus(entry.inn_en)
    q_es = quote_plus(entry.inn_es.split("(")[0].strip())
    links: list[dict[str, str]] = [
        {
            "label": "DailyMed · FDA Drug Labels (SPL)",
            "url": f"https://dailymed.nlm.nih.gov/dailymed/search.cfm?labeltype=all&query={q_en}",
        },
        {
            "label": "AEMPS CIMA (Prospectos y Fichas Técnicas)",
            "url": f"https://cima.aemps.es/cima/publico/lista.html?texto={q_es}",
        },
        {
            "label": "EMA · European Medicines Agency",
            "url": f"https://www.ema.europa.eu/en/search?search_api_fulltext={q_en}",
        },
    ]
    if cat == "supplement":
        links.insert(
            0,
            {
                "label": "NIH Office of Dietary Supplements (ODS)",
                "url": "https://ods.od.nih.gov/factsheets/list-all/",
            },
        )

    return QuickMonographResponse(
        lang=lang,
        inn_en=entry.inn_en,
        display_name=display_name,
        atc_code=entry.atc_code,
        rxcui=entry.rxcui,
        product_category=cat,
        supplement_subtype=sub,
        dual_regulatory_status=is_dual,
        regulatory_status_note_es=reg_note,
        rx_brand_examples=list(dual_prof.rx_examples_es) if dual_prof else [],
        supplement_examples=list(dual_prof.supp_examples_es) if dual_prof else [],
        category_label=cat_label,
        supplement_disclaimer=supp_disclaimer,
        therapeutic_class=therapeutic_cls,
        patient_role=patient_role,
        practical_tips=list(entry.practical_tips_es),
        red_flag_symptoms=list(entry.red_flag_symptoms_es),
        common_effects=list(entry.common_effects_es),
        renal_brackets=renal_brackets,
        renal_note=renal_note,
        hepatic_brackets=hepatic_brackets,
        hepatic_note=hepatic_note,
        pregnancy=pregnancy,
        lactation=lactation,
        guideline_matches=guideline_matches,
        official_links=links,
        last_reviewed_iso="2026-12-13",
    )
