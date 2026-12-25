"""Deterministic 24h + non-daily schedule engine (v1.0.1 — Preloaded Printable Schedule Optimizer):
- Separates Weekly/Injectable, Single-Dose, PRN (as-needed), and Hold-Until-Confirmed blocked drugs out of the daily pillbox!
- Preloads per-drug frequency, suggested clock times (LATAM/Spain), duration in days, food instructions,
  interaction alerts, and practical recommendations so the printable medication schedule is ready in 1 click.
- Separates Iron & Calcium >=2h (and both >=4h from Levothyroxine).
"""

import re

from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.pack_v260_youth_and_syrups import PEDIATRIC_LIQUID_TRAP_META
from app.data.pk_temporal_tier1 import PK_TEMPORAL_TIER1
from app.data.transversal_meta import get_transversal_meta
from app.schemas import (
    AllergyAlert,
    DailySchedulePlan,
    DuplicateIngredientAlert,
    ExposureAlert,
    InteractionFinding,
    NormalizedDrug,
    PatientFriendlyGuide,
    PatientProfileInput,
    PediatricLiquidAlert,
    ScheduleSlotGroup,
    ScheduleSlotId,
    ScheduleSlotItem,
)

_LIQUID_CONC_DETECT_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?(?:\s*/\s*\d+(?:[.,]\d+)?)?\s*(?:mg|mcg|g|ui)\s*/\s*\d*(?:[.,]\d+)?\s*m?l\b",
    re.IGNORECASE,
)


def build_pediatric_liquid_alerts(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    excluded_inns: set[str] | None = None,
) -> list[PediatricLiquidAlert]:
    """Build ISMP/AAP bottle-concentration verification alerts for pediatric patients (0-17, 100% No-SaMD)."""
    if profile.age_band != "0-17" or not active_drugs:
        return []

    excluded = excluded_inns or set()
    alerts: list[PediatricLiquidAlert] = []
    seen_inns: set[str] = set()
    for drug in active_drugs:
        if drug.inn_en in excluded:
            continue
        spec = PEDIATRIC_LIQUID_TRAP_META.get(drug.inn_en)
        if spec is None or drug.inn_en in seen_inns:
            continue
        seen_inns.add(drug.inn_en)

        text_blob = f"{drug.raw_dose_text or ''} {drug.input_query or ''}"
        m = _LIQUID_CONC_DETECT_RE.search(text_blob)
        conc_found = m.group(0).strip() if m else None
        clean_name = drug.inn_es.split(" (")[0].strip()

        if conc_found:
            stamp = f"VERIFICAR FRASCO: {conc_found}"
            warn = (
                f"Comprueba que tu envase físico diga exactamente {conc_found} y mide SIEMPRE con jeringa oral graduada en mL "
                f"(nunca cucharita de cocina). {spec.specific_tip_es}"
            )
        else:
            conc_opts = " vs. ".join(spec.common_concentrations_es[:2])
            stamp = f"CONFIRMAR mg/mL DEL FRASCO ({conc_opts})"
            warn = (
                f"Falta anotar la concentración exacta de TU frasco ({' · '.join(spec.common_concentrations_es)}). "
                f"Anotarla antes de imprimir o entregar al jardín/colegio evita dar el doble o la mitad. {spec.specific_tip_es}"
            )

        alerts.append(
            PediatricLiquidAlert(
                drug_inn_es=clean_name,
                drug_inn_en=drug.inn_en,
                has_concentration_entered=bool(conc_found),
                detected_concentration_text=conc_found,
                common_concentrations_es=list(spec.common_concentrations_es),
                verification_stamp_es=stamp,
                storage_reconstitution_es=spec.storage_reconstitution_es,
                warning_es=warn,
            )
        )
    return alerts


_SLOT_LABELS: dict[ScheduleSlotId, tuple[str, str, str]] = {
    # slot_id -> (label_es, latam_time, spain_time)
    "hold_confirm": ("En pausa hasta confirmar (NO incluir hoy en el pastillero)", "Confirmar antes", "Confirmar antes"),
    "fasting_early": ("Al despertar (en ayunas, solo agua)", "07:00", "07:30"),
    "before_breakfast": ("30–60 min antes del desayuno", "07:30", "08:00"),
    "with_breakfast": ("Con el desayuno / Mañana", "08:30", "09:00"),
    "midday": ("Mediodía / Almuerzo (separado de ayunas)", "13:00", "14:00"),
    "with_dinner": ("Con la cena / Tarde", "19:30", "21:30"),
    "bedtime": ("Antes de dormir / Noche", "22:00", "23:00"),
    "weekly_fixed": ("1 vez por semana (mismo día fijo)", "Elegir 1 día/sem", "Elegir 1 día/sem"),
    "single_dose": ("Dosis única (toma puntual única)", "Toma única", "Toma única"),
    "prn_as_needed": ("Solo si hay molestia (uso puntual · fuera del pastillero fijo)", "Según necesidad", "Según necesidad"),
}

_FOOD_LABELS_ES: dict[str, str] = {
    "empty_stomach": "En ayunas / estómago vacío solo con agua (esperar 30–60 min antes de comer)",
    "before_meal_30_60m": "30–60 min antes de la comida con un vaso de agua",
    "with_food_required": "Obligatorio con comida para absorberse bien o proteger el estómago",
    "with_food_preferred": "Mejor junto a una comida (reduce ardor o malestar estomacal)",
    "either": "Con o sin comidas (según te resulte más cómodo)",
}

_SLOT_ORDER: list[ScheduleSlotId] = [
    "hold_confirm",
    "fasting_early",
    "before_breakfast",
    "with_breakfast",
    "midday",
    "with_dinner",
    "bedtime",
    "weekly_fixed",
    "single_dose",
    "prn_as_needed",
]

_PPI_INNS = {"omeprazole", "esomeprazole", "lansoprazole", "pantoprazole", "rabeprazole"}
_WEEKLY_INNS = {"alendronate", "methotrexate", "semaglutide", "tirzepatide", "dulaglutide"}
_STEROID_INNS = {"prednisone", "prednisolone", "dexamethasone", "methylprednisolone", "deflazacort"}

_ANTIBIOTIC_INNS = {
    "amoxicillin", "clavulanic acid", "azithromycin", "clarithromycin", "ciprofloxacin",
    "levofloxacin", "doxycycline", "tetracycline", "metronidazole", "nitrofurantoin",
    "fosfomycin", "sulfamethoxazole", "trimethoprim", "cefadroxil", "cephalexin", "cefuroxime",
    "erythromycin", "clindamycin", "rifampin", "mupirocin",
}
_ANTIVIRAL_INNS = {"acyclovir", "valacyclovir", "nirmatrelvir/ritonavir"}
_NSAID_INNS = {
    "ibuprofen", "naproxen", "diclofenac", "aceclofenac", "ketoprofen", "dexketoprofen", "ketorolac",
    "meloxicam", "celecoxib", "etoricoxib", "nimesulide", "lysine clonixinate",
}

# Typical outpatient dosing cadence (preloaded, always customizable by clinician/patient before printing!)
_Q12H_INNS = {
    "clarithromycin", "ciprofloxacin", "nitrofurantoin", "doxycycline",
    "sulfamethoxazole", "trimethoprim", "apixaban", "dabigatran",
    "nirmatrelvir/ritonavir", "metformin", "carvedilol", "pregabalin",
    "levetiracetam", "valproic acid", "carbamazepine", "oxcarbazepine",
    "naproxen", "aceclofenac", "cefadroxil", "cefuroxime", "budesonide",
    "fluticasone", "salmeterol", "beclometasone", "formoterol",
    "sacubitril/valsartan", "flecainide", "methyldopa", "capecitabine",
    "mycophenolate", "tacrolimus", "ranolazine", "labetalol", "sotalol",
    "dronedarone", "nilotinib", "thiocolchicoside",
}
_Q8H_INNS = {
    "amoxicillin", "clavulanic acid", "metronidazole", "clindamycin", "erythromycin",
    "acyclovir", "valacyclovir", "ibuprofen", "diclofenac", "dexketoprofen", "acetaminophen",
    "metamizole", "tramadol", "gabapentin", "baclofen", "tizanidine",
    "cyclobenzaprine", "ketorolac", "phenazopyridine", "cephalexin",
}
_Q6H_INNS = {"tetracycline", "bismuth subcitrate"}

# Teratogens contraindicated in pregnancy -> hold_confirm + urgent obstetric replacement!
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

# Lactation contraindications (EMA/AEMPS/e-lactancia high risk -> hold_confirm!)
_LACTATION_CONTRA_INNS = {
    "thiocolchicoside", "leflunomide", "teriflunomide", "fingolimod", "denosumab",
    "hydrocodone", "codeine", "methotrexate", "isotretinoin", "amiodarone", "lithium",
    "apixaban", "rivaroxaban", "dabigatran", "edoxaban",
}

# Severe CKD (TFG <30 mL/min) contraindicated / hold-until-confirmed drugs
_SEVERE_CKD_CONTRA_INNS = {
    "nitrofurantoin", "lercanidipine", "metformin", "nirmatrelvir/ritonavir",
    "spironolactone", "eplerenone", "ketorolac", "ibuprofen", "naproxen",
    "diclofenac", "aceclofenac", "dexketoprofen", "meloxicam", "celecoxib", "etoricoxib",
    "piroxicam", "sotalol", "ranolazine", "silodosin", "deferasirox",
}

# Beers geriatric high-risk sedatives/anticholinergics (hold when OTC/PRN or acute in >=65 / frail!)
_GERIATRIC_HOLD_BEERS_INNS = {
    "doxylamine", "pridinol", "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine",
    "cyclobenzaprine", "hydroxyzine", "scopolamine butylbromide", "pargeverine", "thiocolchicoside",
}

# Pediatric <6y contraindicated cough/cold OTC ingredients (hold even if marked prescribed_md!)
_PEDIATRIC_U6_OTC_CONTRA_INNS = {
    "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "phenylephrine", "pseudoephedrine",
    "dextromethorphan", "doxylamine", "codeine", "hydroxyzine",
}

# GI chelation / absorption-binding agents (spacing IS solvable — never print "ocurre en el hígado"!)
_GI_CHELATION_AGENTS = {
    "sucralfate", "calcium carbonate", "ferrous sulfate", "magnesium", "zinc",
    "almagate", "bismuth subsalicylate", "bismuth subcitrate",
}
_GI_CHELATION_TARGETS = {
    "levothyroxine", "ciprofloxacin", "levofloxacin", "moxifloxacin", "doxycycline", "tetracycline",
    "alendronate", "risedronate", "ibandronate", "methyldopa", "mycophenolate",
    "dolutegravir", "bictegravir",
}


def _apply_v290_schedule_sets() -> None:
    from app.data.pack_v290_catalog_expansion import EXTRA_SCHEDULE_SETS_V290

    _WEEKLY_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("weekly", set()))
    _Q12H_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("q12h", set()))
    _Q8H_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("q8h", set()))
    _Q6H_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("q6h", set()))
    _ANTIBIOTIC_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("antibiotic", set()))
    _ANTIVIRAL_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("antiviral", set()))
    _NSAID_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("nsaid", set()))
    _PREGNANCY_TERATOGEN_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("pregnancy_teratogen", set()))
    _LACTATION_CONTRA_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("lactation_contra", set()))
    _SEVERE_CKD_CONTRA_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("severe_ckd_contra", set()))
    _GERIATRIC_HOLD_BEERS_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("geriatric_hold", set()))
    _PEDIATRIC_U6_OTC_CONTRA_INNS.update(EXTRA_SCHEDULE_SETS_V290.get("pediatric_u6_contra", set()))
    _GI_CHELATION_AGENTS.update(EXTRA_SCHEDULE_SETS_V290.get("gi_chelation_agents", set()))
    _GI_CHELATION_TARGETS.update(EXTRA_SCHEDULE_SETS_V290.get("gi_chelation_targets", set()))


def _apply_v2100_schedule_sets() -> None:
    from app.data.pack_v2100_catalog_expansion import EXTRA_SCHEDULE_SETS_V2100

    _WEEKLY_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("weekly", set()))
    _Q12H_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("q12h", set()))
    _Q8H_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("q8h", set()))
    _Q6H_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("q6h", set()))
    _ANTIBIOTIC_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("antibiotic", set()))
    _ANTIVIRAL_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("antiviral", set()))
    _NSAID_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("nsaid", set()))
    _PREGNANCY_TERATOGEN_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("pregnancy_teratogen", set()))
    _LACTATION_CONTRA_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("lactation_contra", set()))
    _SEVERE_CKD_CONTRA_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("severe_ckd_contra", set()))
    _GERIATRIC_HOLD_BEERS_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("geriatric_hold", set()))
    _PEDIATRIC_U6_OTC_CONTRA_INNS.update(EXTRA_SCHEDULE_SETS_V2100.get("pediatric_u6_contra", set()))
    _GI_CHELATION_AGENTS.update(EXTRA_SCHEDULE_SETS_V2100.get("gi_chelation_agents", set()))
    _GI_CHELATION_TARGETS.update(EXTRA_SCHEDULE_SETS_V2100.get("gi_chelation_targets", set()))


def _apply_v2110_schedule_sets() -> None:
    from app.data.pack_v2110_catalog_expansion import EXTRA_SCHEDULE_SETS_V2110

    _WEEKLY_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("weekly", set()))
    _Q12H_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("q12h", set()))
    _Q8H_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("q8h", set()))
    _Q6H_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("q6h", set()))
    _ANTIBIOTIC_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("antibiotic", set()))
    _ANTIVIRAL_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("antiviral", set()))
    _NSAID_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("nsaid", set()))
    _PREGNANCY_TERATOGEN_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("pregnancy_teratogen", set()))
    _LACTATION_CONTRA_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("lactation_contra", set()))
    _SEVERE_CKD_CONTRA_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("severe_ckd_contra", set()))
    _GERIATRIC_HOLD_BEERS_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("geriatric_hold", set()))
    _PEDIATRIC_U6_OTC_CONTRA_INNS.update(EXTRA_SCHEDULE_SETS_V2110.get("pediatric_u6_contra", set()))
    _GI_CHELATION_AGENTS.update(EXTRA_SCHEDULE_SETS_V2110.get("gi_chelation_agents", set()))
    _GI_CHELATION_TARGETS.update(EXTRA_SCHEDULE_SETS_V2110.get("gi_chelation_targets", set()))


def _apply_registered_waves_schedule() -> None:
    from app.data.wave_registry import apply_waves_to_schedule

    apply_waves_to_schedule(
        {
            "weekly": _WEEKLY_INNS,
            "q12h": _Q12H_INNS,
            "q8h": _Q8H_INNS,
            "q6h": _Q6H_INNS,
            "antibiotic": _ANTIBIOTIC_INNS,
            "antiviral": _ANTIVIRAL_INNS,
            "nsaid": _NSAID_INNS,
            "pregnancy_teratogen": _PREGNANCY_TERATOGEN_INNS,
            "lactation_contra": _LACTATION_CONTRA_INNS,
            "severe_ckd_contra": _SEVERE_CKD_CONTRA_INNS,
            "geriatric_hold": _GERIATRIC_HOLD_BEERS_INNS,
            "pediatric_u6_contra": _PEDIATRIC_U6_OTC_CONTRA_INNS,
            "gi_chelation_agents": _GI_CHELATION_AGENTS,
            "gi_chelation_targets": _GI_CHELATION_TARGETS,
        }
    )


_apply_v290_schedule_sets()
_apply_v2100_schedule_sets()
_apply_v2110_schedule_sets()
_apply_registered_waves_schedule()


def _dedup(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        clean = it.strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            out.append(clean)
    return out


def _short_combo_name(source_combo_brand: str | None) -> str | None:
    if not source_combo_brand:
        return None
    return source_combo_brand.split(" (")[0].strip()


def _infer_frequency_and_times(
    drug: NormalizedDrug,
    slot: ScheduleSlotId,
    dinner_style: str,
    has_methotrexate: bool = False,
    is_pediatric: bool = False,
) -> tuple[str, list[str]]:
    inn = drug.inn_en
    is_es = dinner_style == "spain"
    combo_l = (drug.source_combo_brand or "").lower()
    query_l = (drug.input_query or "").lower()
    dose_l = (drug.raw_dose_text or "").lower()

    if slot == "hold_confirm":
        return "En pausa hasta confirmar", ["Confirmar antes"]
    if inn == "buprenorphine":
        return "Parche transdérmico (cambiar cada 3–7 días según marca)", ["Cambiar parche c/3–7 d"]
    if slot == "weekly_fixed":
        return "1 vez por semana (mismo día fijo)", ["1 día fijo/semana"]
    if slot == "single_dose":
        return "Dosis única", ["Toma única"]
    if slot == "prn_as_needed":
        if inn == "phenazopyridine":
            return "Cada 8 h si hay ardor (máx. 2 días)", ["08:00", "16:00", "00:00"]
        if inn in ("sildenafil", "tadalafil"):
            return "Solo cuando se necesite (máx. 1/día)", ["30–60 min antes"]
        if inn == "salbutamol":
            return "Rescate a demanda (si hay ahogo/silbidos)", ["Según necesidad"]
        return "Solo si hay molestia (PRN)", ["Según necesidad"]

    # Folic acid paired with weekly Methotrexate -> non-MTX days!
    if inn == "folic acid" and has_methotrexate:
        return "Días SIN Metotrexato (según pauta médica)", ["Días sin MTX"]

    # Pylera / bismuth quadruple therapy (4x/day after meals & bedtime)
    if "pylera" in combo_l:
        return "4 veces al día (después de comidas y al acostarse)", (
            ["09:00", "14:30", "21:30", "23:30"] if is_es else ["08:30", "13:30", "19:30", "22:30"]
        )
    # Xalacom (Latanoprost + Timolol) -> 1 drop at night in the same bottle!
    if "xalacom" in combo_l:
        return "1 gota en la noche (frasco combinado)", (["23:00"] if is_es else ["22:00"])
    # Relvar / Breo / Trelegy Ellipta -> 1x/day; Seretide / Symbicort / Foster / Trimbow / Trixeo -> BID c/12h
    if any(k in combo_l for k in ("relvar", "breo", "trelegy")):
        return "1 inhalación al día (inhalador combinado)", (["09:00"] if is_es else ["08:30"])
    if any(k in combo_l for k in ("seretide", "advair", "symbicort", "foster", "formodual", "trimbow", "trixeo")):
        return "Cada 12 horas (inhalador combinado)", (["09:00", "21:00"] if is_es else ["08:00", "20:00"])
    # Glucovance / Amaryl M -> 1-2x/day with meals (same tablet!)
    if "glucovance" in combo_l or "amaryl m" in combo_l:
        return "1–2 veces al día con comidas (comprimido combinado)", (
            ["09:00", "21:30"] if is_es else ["08:30", "19:30"]
        )
    # Optamox Duo / Augmentine 875/125 -> q12h (NEVER q8h!)
    if inn in ("amoxicillin", "clavulanic acid") and ("duo" in query_l or "duo" in combo_l or "875" in dose_l):
        return "Cada 12 horas (formulación Duo)", (["09:00", "21:00"] if is_es else ["08:00", "20:00"])

    # Repaglinide -> 15 min before main meals (2-3x/day)
    if inn == "repaglinide":
        return "2–3 veces al día (15 min antes de comidas)", (
            ["08:45", "13:45", "21:15"] if is_es else ["08:15", "12:45", "19:15"]
        )
    # Methyldopa -> q8-12h
    if inn == "methyldopa":
        return "Cada 8–12 horas (según pauta médica)", (["09:00", "21:00"] if is_es else ["08:00", "20:00"])
    # Sucralfate -> 2-4x/day on empty stomach, separated >=2h from other drugs
    if inn == "sucralfate":
        return "2–4 veces al día (1 h antes de comidas, estómago vacío)", (
            ["08:00", "13:00", "20:00", "23:00"] if is_es else ["08:00", "12:00", "18:00", "22:00"]
        )
    # Acyclovir / Valacyclovir -> antiviral dosing (never clash with 07:00 levothyroxine!)
    if inn == "acyclovir":
        return "Cada 8 h o 5 veces/día (según receta antiviral)", (
            ["09:00", "17:00", "01:00"] if is_es else ["08:30", "16:30", "23:30"]
        )
    if inn == "valacyclovir":
        return "Cada 8–12 horas (según receta antiviral)", (["09:00", "21:00"] if is_es else ["08:00", "20:00"])

    # H. pylori PPI is typically BID before breakfast & dinner
    if inn in _PPI_INNS and drug.purpose_code == "h_pylori":
        return "Cada 12 h (antes de desayuno y cena)", (["08:00", "21:00"] if is_es else ["07:30", "19:00"])

    # Pediatric non-chronic antipyretics: never schedule ibuprofen fasting at 07:00 or wake a child at 23:00!
    if is_pediatric and not drug.is_chronic and inn == "ibuprofen":
        return (
            "Según fiebre/dolor (c/6–8 h CON comida; no despertar ni alternar fijo sin indicación pediátrica)",
            ["09:00", "15:00", "21:00"] if is_es else ["08:30", "14:30", "20:30"],
        )
    if is_pediatric and not drug.is_chronic and inn == "acetaminophen":
        return (
            "Según fiebre/dolor (c/6–8 h; respetar tope diario por peso mg/kg)",
            ["08:30", "14:30", "20:30"] if is_es else ["08:00", "14:00", "20:00"],
        )

    if inn in _Q6H_INNS:
        return "Cada 6 horas (según receta)", (["08:00", "14:00", "20:00", "02:00"] if is_es else ["07:00", "13:00", "19:00", "01:00"])
    if inn in _Q8H_INNS and not drug.is_chronic:
        return "Cada 8 horas (según receta)", (["08:00", "16:00", "00:00"] if is_es else ["07:00", "15:00", "23:00"])
    if inn in _Q12H_INNS:
        if inn == "metformin" and drug.is_chronic:
            return "1–2 veces al día con comidas", (["09:00", "21:30"] if is_es else ["08:30", "19:30"])
        return "Cada 12 horas", (["09:00", "21:00"] if is_es else ["08:00", "20:00"])

    _, latam_t, spain_t = _SLOT_LABELS[slot]
    return "1 vez al día", [spain_t if is_es else latam_t]


def _infer_duration(drug: NormalizedDrug, slot: ScheduleSlotId) -> tuple[int | None, str]:
    inn = drug.inn_en
    if slot == "hold_confirm":
        return None, "En pausa · confirmar antes"
    if slot == "single_dose" or inn in ("fosfomycin", "fluconazole"):
        return 1, "1 día (dosis única)"
    if slot == "weekly_fixed":
        return None, "Continuo · 1 vez por semana"
    if inn == "nirmatrelvir/ritonavir":
        return 5, "5 días (completar ciclo antiviral)"
    if inn in ("acyclovir", "valacyclovir"):
        return 7, "5–10 días (completar ciclo antiviral)"
    if inn == "methimazole":
        return None, "12–18 meses (tratamiento sostenido con TSH/T4L)"
    if inn == "teriparatide":
        return None, "Ciclo osteoformador · máx. 24 meses en la vida"
    if inn == "isotretinoin":
        return None, "16–24 semanas (curso dermatológico finito)"
    if inn == "enoxaparin":
        return None, "Curso anticoagulante según indicación médica"
    if inn == "capecitabine":
        return 14, "Ciclos oncológicos (habitual 14 días + 7 descanso)"
    if inn == "azithromycin":
        return 3, "3–5 días (completar ciclo)"
    if inn == "phenazopyridine":
        return 2, "Máx. 2 días (solo alivio urinario)"
    if inn == "ketorolac":
        return 5, "Máx. 5 días (no prolongar)"
    if drug.purpose_code == "h_pylori":
        if drug.source_combo_brand and "Pylera" in drug.source_combo_brand:
            return 10, "10 días (completar ciclo H. pylori)"
        return 14, "14 días (completar ciclo H. pylori)"
    if inn in _ANTIBIOTIC_INNS:
        return 7, "7 días (completar según receta)"
    if inn == "colchicine":
        if drug.is_chronic:
            return None, "3–6 meses (profilaxis gota)"
        return 3, "1–3 días (brote agudo)"
    if inn in _STEROID_INNS and not drug.is_chronic:
        return 5, "5–7 días (ciclo corto / pauta médica)"
    if inn in _NSAID_INNS and not drug.is_chronic:
        return 5, "3–5 días (menor tiempo posible)"
    if slot == "prn_as_needed":
        return 3, "Puntual · máx. 3–5 días sin control"
    if drug.is_chronic or drug.horizon_class == "chronic_maintenance":
        return None, "Uso continuo (crónico)"
    if inn in _PPI_INNS or inn == "sucralfate":
        return 28, "4–8 semanas (reevaluar en control)"
    return 7, "7–14 días (confirmar días en receta)"


def _build_drug_interaction_note(
    drug: NormalizedDrug,
    interactions: list[InteractionFinding],
    exposure_alerts: list[ExposureAlert],
    active_by_en: dict[str, NormalizedDrug] | None = None,
) -> str | None:
    parts: list[str] = []
    for inter in interactions:
        inv = list(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
        if drug.inn_en not in inv:
            continue
        if inter.severity in ("major", "moderate"):
            if active_by_en and len(inv) > 2:
                others = [active_by_en[x].inn_es for x in inv if x != drug.inn_en and x in active_by_en]
                other = " + ".join(others[:2]) if others else (inter.drug_b_es if inter.drug_a_en == drug.inn_en else inter.drug_a_es)
            else:
                if inter.drug_a_en == drug.inn_en:
                    other = inter.drug_b_es
                elif inter.drug_b_en == drug.inn_en:
                    other = inter.drug_a_es
                else:
                    other_parts = [p.strip() for p in inter.drug_a_es.split(" + ") if p.strip().lower() != drug.inn_es.lower()]
                    other = " + ".join(other_parts + [inter.drug_b_es]) if other_parts else inter.drug_b_es
            tag = "CRUCE MAYOR" if inter.severity == "major" else "Cruce moderado"
            action = "separar horarios" if inter.spacing_solvable else (inter.patient_title_es or inter.title_es)
            parts.append(f"{tag} con {other}: {action}")
            if len(parts) >= 2:
                break
    for ex in exposure_alerts:
        if ex.drug_inn_en == drug.inn_en and ex.severity == "major":
            parts.append(f"Evitar {ex.exposure_label_es}: {ex.practical_advice_es}")
            break
    return " · ".join(parts) if parts else None


def _build_drug_recommendation(
    drug: NormalizedDrug,
    slot: ScheduleSlotId,
    do_not_crush: bool,
    swallowing_note_es: str | None,
    stay_upright_min: int | None,
    is_pregnancy_teratogen: bool = False,
    has_methotrexate: bool = False,
    is_older_or_frail: bool = False,
    is_pregnant: bool = False,
    is_adr_suspend: bool = False,
    is_ped_u6_contra: bool = False,
) -> str | None:
    tips: list[str] = []
    if slot == "hold_confirm":
        if is_adr_suspend:
            return "NO tomar la siguiente dosis hasta la valoración médica de urgencias de HOY (posible reacción adversa grave)."
        if is_ped_u6_contra:
            return "CONTRAINDICADO en menores de 6 años: NO dar antigripales combinados ni antihistamínicos sedantes; usar lavado nasal salino y confirmar paracetamol monodroga por peso (mg/kg)."
        if is_pregnancy_teratogen:
            if drug.discontinuation_class == "never_stop_abruptly":
                return (
                    f"URGENTE EMBARAZO: {drug.inn_es} está contraindicado en gestación, pero NO debe suspenderse de golpe por cuenta propia "
                    "(riesgo de recaída o crisis). Contacta HOY a neurología/obstetricia para pauta inmediata de relevo seguro."
                )
            return "CONTRAINDICADO en embarazo: NO tomar hoy y contactar a tu obstetra para reemplazo seguro."
        return "NO tomar ni poner en el pastillero hasta confirmar hoy con tu médico o farmacéutico."
    if drug.inn_en == "folic acid":
        if has_methotrexate:
            return "Tomar en los días en que NO tomas Metotrexato (nunca el mismo día del Metotrexato): protege tu médula, hígado y boca sin restar eficacia."
        return "Suplemento vitamínico seguro; en embarazo ayuda a prevenir defectos del tubo neural (tomar a diario según indicación)."
    if drug.inn_en == "doxylamine" and (is_pregnant or "cariban" in (drug.input_query or "").lower()):
        return "En embarazo bajo Cariban® (doxilamina + piridoxina B6): primera línea segura aprobada para náuseas y vómitos; vigilar somnolencia."
    if drug.inn_en == "teriparatide":
        return "Inyección subcutánea refrigerada · Duración máxima total 24 meses en la vida, seguida de terapia antiresortiva secuencial (nunca junto a alendronato)."
    if slot == "single_dose":
        if drug.inn_en == "fosfomycin":
            return "Toma única: disolver el sobre en agua por la noche, con estómago vacío y tras vaciar la vejiga."
        return "Toma única según indicación médica."
    if drug.discontinuation_class == "never_stop_abruptly" and drug.is_chronic:
        tips.append("No suspender de golpe sin indicación médica.")
    elif drug.discontinuation_class == "complete_full_course" and (drug.inn_en in _ANTIBIOTIC_INNS or drug.inn_en in _ANTIVIRAL_INNS):
        tips.append("Completar todos los días indicados aunque te sientas mejor.")
    if stay_upright_min:
        tips.append(f"Tomar con vaso lleno de agua y no acostarse durante {stay_upright_min} min.")
    if do_not_crush:
        tips.append(f"No triturar ni partir ({swallowing_note_es or 'recubrimiento especial'}).")
    cat = DRUG_BY_INN_EN.get(drug.inn_en)
    if cat and cat.practical_tips_es and len(tips) < 2:
        first_tip = cat.practical_tips_es[0]
        tip_l = first_tip.lower()
        is_geriatric_tip = any(k in tip_l for k in ("geriátrica", "geriatrica", ">65", "mayores de 65"))
        is_mtx_tip = "metotrexato" in tip_l and not has_methotrexate
        if not (is_geriatric_tip and not is_older_or_frail) and not is_mtx_tip:
            tips.append(first_tip)
        elif drug.inn_en == "glibenclamide":
            tips.append("Tomar junto al desayuno y no saltarse comidas para prevenir bajadas bruscas de azúcar (hipoglucemia).")
    return " ".join(_dedup(tips)[:2]) if tips else None


def build_daily_schedule(
    drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    profile: PatientProfileInput,
    dinner_style: str = "latam",
    adherence_barriers: list[str] | None = None,
    allergy_alerts: list[AllergyAlert] | None = None,
    duplicate_alerts: list[DuplicateIngredientAlert] | None = None,
    non_rx_high_inns: set[str] | None = None,
    known_pgx_avoid_inns: set[str] | None = None,
    exposure_alerts: list[ExposureAlert] | None = None,
    friendly_guide: PatientFriendlyGuide | None = None,
    sick_day_rules_es: list[str] | None = None,
    adr_suspend_inns: set[str] | None = None,
) -> DailySchedulePlan:
    buckets: dict[ScheduleSlotId, list[ScheduleSlotItem]] = {s: [] for s in _SLOT_ORDER}
    spacing_conflicts: list[str] = []
    pillbox_warnings: list[str] = []
    exp_alerts = exposure_alerts or []
    is_older_or_frail = profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult

    paused_drugs = [d for d in drugs if d.is_paused_by_md]
    active_drugs = [d for d in drugs if not d.is_paused_by_md]
    active_by_en = {d.inn_en: d for d in active_drugs}
    for p_drug in paused_drugs:
        pillbox_warnings.append(
            f"{p_drug.inn_es}: marcado como PAUSADO temporalmente por indicación médica (dejar fuera del pastillero activo hoy y confirmar fecha de reanudación)."
        )

    barriers = set(adherence_barriers or [])
    if "swallowing_difficulty" in barriers and active_drugs:
        pillbox_warnings.append(
            "Dificultad para tragar marcada: confirma en la farmacia qué pastillas pueden partirse, disolverse o cambiarse a sobres/jarabe antes de triturarlas."
        )

    # 1. Identify drugs that MUST be held out of today's active pillbox until confirmed!
    major_allergy_inns = {a.drug_inn_en for a in (allergy_alerts or []) if a.severity == "major"}
    pregnancy_teratogen_hold_inns: set[str] = (
        {d.inn_en for d in active_drugs if d.inn_en in _PREGNANCY_TERATOGEN_INNS}
        if profile.pregnant
        else set()
    )
    lactation_contra_hold_inns: set[str] = (
        {d.inn_en for d in active_drugs if d.inn_en in _LACTATION_CONTRA_INNS}
        if profile.lactating
        else set()
    )
    severe_ckd_hold_inns: set[str] = (
        {d.inn_en for d in active_drugs if d.inn_en in _SEVERE_CKD_CONTRA_INNS}
        if profile.renal_status == "severe_ckd"
        else set()
    )
    geriatric_beers_hold_inns: set[str] = (
        {
            d.inn_en
            for d in active_drugs
            if d.inn_en in _GERIATRIC_HOLD_BEERS_INNS
            and (not d.is_chronic or d.prescription_source != "prescribed_md" or d.treatment_stage == "prn_otc")
        }
        if is_older_or_frail
        else set()
    )

    # Structured Tier 1 DDI hold (NEVER rely solely on literal substring "contraindicado"!)
    contraindicated_hold_inns: set[str] = set()
    _FATAL_TOKENS = (
        "contraindicado", "fatal", "mortal", "letal", "pancitopenia", "aplasia",
        "toxicidad severa", "riesgo vital", "hipoglucemia grave", "pseudotumor",
        "co-prescripción inapropiada", "antagonismo bronquial",
    )
    for inter in interactions:
        if inter.actionability_tier != "avoid_modify" or inter.spacing_solvable:
            continue
        blob = f"{inter.title_es} {inter.patient_title_es} {inter.clinical_detail_es}".lower()
        is_fatal_or_contra = any(tok in blob for tok in _FATAL_TOKENS)
        is_new_clash = inter.interaction_context in ("new_vs_chronic", "new_vs_new")
        # In inpatient/ICU settings, restrict outpatient "hold_confirm" pillbox removals strictly to fatal/contraindicated pairs!
        if profile.is_hospital_setting:
            if not is_fatal_or_contra:
                continue
        elif not (is_fatal_or_contra or is_new_clash):
            continue
        pair_inns = list(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
        # Hold acute/new/non-Rx/non-essential culprits FIRST; never tell patients to drop chronic essential meds abruptly
        # AND never hold a prescribed drug (e.g. Prednisone in P3) when its only clashing partner is an OTC/self-medicated culprit (e.g. Aspirin)!
        pair_objs = [active_by_en[c] for c in pair_inns if c in active_by_en]
        non_rx_in_pair = [o.inn_en for o in pair_objs if o.prescription_source != "prescribed_md"]
        ped_asp_in_pair = ["aspirin"] if (profile.age_band == "0-17" and "aspirin" in pair_inns) else []
        _NS_BB = {"propranolol", "carvedilol", "sotalol", "labetalol", "timolol", "nadolol"}
        _B2_AG = {"salbutamol", "formoterol", "salmeterol", "vilanterol", "terbutaline", "indacaterol", "olodaterol"}
        nsbb_over_inhaler = (
            [p for p in pair_inns if p in _NS_BB]
            if (set(pair_inns) & _NS_BB) and (set(pair_inns) & _B2_AG)
            else []
        )
        culprit_only = set(non_rx_in_pair) | set(ped_asp_in_pair) | set(nsbb_over_inhaler)
        held_any = False
        if culprit_only and len(culprit_only) < len(pair_objs):
            for c_inn in culprit_only:
                contraindicated_hold_inns.add(c_inn)
                held_any = True
        else:
            for cand_inn in pair_inns:
                cand_obj = active_by_en.get(cand_inn)
                if not cand_obj:
                    continue
                if (
                    not cand_obj.is_chronic
                    or cand_obj.prescription_source != "prescribed_md"
                    or cand_obj.treatment_stage in ("to_start", "prn_otc")
                ):
                    if (
                        cand_obj.discontinuation_class == "never_stop_abruptly"
                        and any(
                            (o in active_by_en and active_by_en[o].discontinuation_class != "never_stop_abruptly")
                            for o in pair_inns if o != cand_inn
                        )
                    ):
                        continue
                    contraindicated_hold_inns.add(cand_inn)
                    held_any = True
        if not held_any and is_fatal_or_contra:
            # Prefer explicit structured_alternatives target (e.g. Alendronate in Alendronate+Teriparatide)
            alt_targets = {a.target_drug_es.lower() for a in (inter.structured_alternatives or []) if a.target_drug_es}
            matched_alt = [
                c for c in pair_inns
                if c in active_by_en and (
                    active_by_en[c].inn_es.lower() in alt_targets
                    or any(active_by_en[c].inn_es.lower().split(" (")[0] in t for t in alt_targets)
                )
            ]
            if matched_alt:
                contraindicated_hold_inns.add(matched_alt[0])
            elif "timolol" in pair_inns and "salmeterol" in pair_inns:
                # Never hold chronic inhaled LABA (Seretide) over offending ophthalmic timolol!
                contraindicated_hold_inns.add("timolol")
            else:
                non_critical = [
                    c for c in pair_inns
                    if c in active_by_en and active_by_en[c].discontinuation_class != "never_stop_abruptly"
                ]
                if non_critical:
                    contraindicated_hold_inns.add(non_critical[0])

    # Pediatric <6y contraindicated cough/cold OTCs -> ALWAYS hold atomic box even if marked prescribed_md!
    pediatric_u6_otc_hold: set[str] = (
        {d.inn_en for d in active_drugs if d.inn_en in _PEDIATRIC_U6_OTC_CONTRA_INNS}
        if (profile.age_band == "0-17" and profile.pediatric_sub_band in ("0-2", "3-5"))
        else set()
    )
    # Hyperkalemia KCl hold when CKD + K+-sparing/RAAS blocker active
    active_inns_all = set(active_by_en.keys())
    hyperkalemia_kcl_hold: set[str] = (
        {"potassium chloride"}
        if (
            "potassium chloride" in active_inns_all
            and profile.renal_status in ("moderate_ckd", "severe_ckd")
            and bool(active_inns_all & {"spironolactone", "eplerenone", "sacubitril/valsartan", "enalapril", "lisinopril", "ramipril", "losartan", "valsartan"})
        )
        else set()
    )
    # Naive-entry high-ACB + alcohol sedative safety hold (e.g., Dormidina/Buscapina Fem + alcohol when user forgot OTC tags)
    alcohol_high_sed_hold: set[str] = set()
    if "alcohol" in profile.exposures:
        sed_non_chr = [
            d.inn_en for d in active_drugs
            if d.inn_en in _GERIATRIC_HOLD_BEERS_INNS and not d.is_chronic
        ]
        if len(sed_non_chr) >= 2:
            alcohol_high_sed_hold.update(sed_non_chr)

    adr_hold = set(adr_suspend_inns or set()) & active_inns_all

    # Detect duplicated PPI class (e.g. chronic Omeprazole + new Esomeprazole) -> hold the redundant one
    ppi_active = [d for d in active_drugs if d.inn_en in _PPI_INNS]
    dup_ppi_hold_inns: set[str] = set()
    if len(ppi_active) >= 2:
        keep_ppi = next((p for p in ppi_active if p.purpose_code == "h_pylori" or not p.is_chronic), ppi_active[0])
        for p in ppi_active:
            if p.inn_en != keep_ppi.inn_en:
                dup_ppi_hold_inns.add(p.inn_en)
        pillbox_warnings.append(
            f"Duplicidad de protectores gástricos ({', '.join(p.inn_es for p in ppi_active)}): dejar solo uno en el pastillero tras confirmar hoy con tu médico o farmacéutico."
        )

    non_rx_hold = set(non_rx_high_inns or set())
    known_pgx_hold = set(known_pgx_avoid_inns or set())
    pediatric_aspirin_hold = {"aspirin"} if profile.age_band == "0-17" else set()
    all_hold_inns = (
        major_allergy_inns
        | adr_hold
        | pediatric_u6_otc_hold
        | known_pgx_hold
        | contraindicated_hold_inns
        | hyperkalemia_kcl_hold
        | alcohol_high_sed_hold
        | dup_ppi_hold_inns
        | non_rx_hold
        | pediatric_aspirin_hold
        | pregnancy_teratogen_hold_inns
        | lactation_contra_hold_inns
        | severe_ckd_hold_inns
        | geriatric_beers_hold_inns
    )

    # ATOMIC FDC HOLD: If ANY ingredient of a fixed-dose combination (e.g., Dioxaflex Plus, Frenadol, XL-3,
    # Clarityne D, Buscapina Fem, Migral) is in hold_confirm, hold ALL ingredients of that box together!
    held_combo_brands = {
        d.source_combo_brand
        for d in active_drugs
        if d.inn_en in all_hold_inns and d.source_combo_brand
    }
    combo_sibling_hold_inns: set[str] = set()
    if held_combo_brands:
        for d in active_drugs:
            if d.source_combo_brand in held_combo_brands and d.inn_en not in all_hold_inns:
                combo_sibling_hold_inns.add(d.inn_en)
        all_hold_inns |= combo_sibling_hold_inns
        for cb in sorted(held_combo_brands):
            pillbox_warnings.append(
                f"Caja combinada en pausa completa ({_short_combo_name(cb)}): al contener un principio activo en alerta, toda la caja queda en pausa hasta confirmar alternativa."
            )

    if pregnancy_teratogen_hold_inns:
        terat_names = ", ".join(active_by_en[i].inn_es for i in sorted(pregnancy_teratogen_hold_inns) if i in active_by_en)
        pillbox_warnings.append(
            f"EMBARAZO — RELEVO OBSTÉTRICO URGENTE ({terat_names}): medicamento contraindicado en el embarazo; dejado fuera del pastillero activo para coordinar hoy el reemplazo seguro con tu obstetra."
        )

    inns = {d.inn_en for d in active_drugs if d.inn_en not in all_hold_inns}
    has_mineral_in_list = bool(inns & {"calcium carbonate", "ferrous sulfate", "magnesium", "zinc", "almagate", "sucralfate"})
    has_dairy_exposure = "dairy_supplements" in profile.exposures
    has_levothyroxine = "levothyroxine" in inns
    has_iron = "ferrous sulfate" in inns
    has_calcium = "calcium carbonate" in inns
    has_ppi = bool(inns & _PPI_INNS)
    has_alendronate = "alendronate" in inns
    has_methotrexate = "methotrexate" in inns

    if has_levothyroxine and has_ppi:
        spacing_conflicts.append(
            "Ayunas ordenadas (Levotiroxina + Protector gástrico): toma Levotiroxina al despertar solo con agua, espera 30–60 min y toma el protector gástrico antes del desayuno (o consulta darlo antes de la cena)."
        )
    if has_levothyroxine and has_alendronate:
        spacing_conflicts.append(
            "Día de Alendronato semanal + Levotiroxina: no los tomes en el mismo sorbo; separa al menos 30–60 min o consulta cómo ordenarlos el día del alendronato."
        )
    if has_levothyroxine and (has_mineral_in_list or has_dairy_exposure):
        spacing_conflicts.append(
            "Levotiroxina lejos de sucralfato, calcio, hierro, magnesio, lácteos concentrados, Ensure® o antiácidos (Almax/Mylanta): mantener al menos 4 horas de separación."
        )
    if has_iron and has_calcium:
        spacing_conflicts.append(
            "Hierro separado del Calcio (≥2 horas): el calcio bloquea la absorción del hierro si se toman juntos; aquí ubicamos Hierro al mediodía y Calcio con la cena."
        )
    if "sucralfate" in inns and (has_iron or has_calcium or has_levothyroxine or "ciprofloxacin" in active_inns_all):
        spacing_conflicts.append(
            "Sucralfato separado ≥2 h de hierro, calcio y quinolonas (y ≥4 h de levotiroxina): al recubrir el estómago con aluminio, bloquea su absorción si coincide en el mismo horario."
        )

    cation_sensitive = [
        d.inn_es for d in active_drugs
        if d.inn_en not in all_hold_inns
        and (get_transversal_meta(d.inn_en).schedule.separate_cations_h or 0) > 0
        and d.inn_en not in ("levothyroxine", "magnesium", "calcium carbonate", "ferrous sulfate", "sucralfate")
    ]
    if cation_sensitive and (has_mineral_in_list or has_dairy_exposure or bool(inns & {"bismuth subsalicylate", "bismuth subcitrate"})):
        spacing_conflicts.append(
            f"Separar al menos 2 horas de sucralfato, lácteos, calcio, hierro, magnesio, Ensure® y antiácidos: {', '.join(cation_sensitive)} (evita que se bloqueen en el estómago)."
        )

    # Pre-compute ATOMIC ACTIVE FDC slot map so active combos (Xalacom, Natecal D, Glucovance, Seretide, Pylera) NEVER split!
    combo_unified_slot: dict[str, ScheduleSlotId] = {}
    for d in active_drugs:
        if d.inn_en in all_hold_inns or not d.source_combo_brand:
            continue
        cb = d.source_combo_brand
        if cb in combo_unified_slot:
            continue
        cb_l = cb.lower()
        if "pylera" in cb_l:
            combo_unified_slot[cb] = "with_breakfast"
        elif any(k in cb_l for k in ("fosavance", "alendronat")):
            # CRITICAL P0-5: Weekly bisphosphonate combo MUST stay in weekly_fixed (NEVER daily fasting_early!)
            combo_unified_slot[cb] = "weekly_fixed"
        elif any(k in cb_l for k in ("zanipress", "lercanidip")):
            combo_unified_slot[cb] = "before_breakfast"
        elif "xalacom" in cb_l:
            combo_unified_slot[cb] = "bedtime"
        elif any(k in cb_l for k in ("calcio + vitamina d", "natecal d", "ideos", "elcal d", "caltrate")):
            combo_unified_slot[cb] = "with_dinner" if has_iron else ("midday" if has_levothyroxine else "with_dinner")
        elif any(k in cb_l for k in ("glucovance", "amaryl m")):
            combo_unified_slot[cb] = "with_breakfast"
        elif any(k in cb_l for k in ("seretide", "advair", "symbicort", "foster", "formodual", "relvar", "breo", "trelegy", "trimbow", "trixeo", "combivent")):
            combo_unified_slot[cb] = "with_breakfast"
        elif d.treatment_stage == "prn_otc" and not d.is_chronic:
            combo_unified_slot[cb] = "prn_as_needed"
        else:
            pref = get_transversal_meta(d.inn_en, d.therapeutic_class_es).schedule.preferred_slot
            combo_unified_slot[cb] = pref if pref in _SLOT_LABELS else "with_breakfast"  # type: ignore[assignment]

    for drug in active_drugs:
        meta = get_transversal_meta(drug.inn_en, drug.therapeutic_class_es)
        sched = meta.schedule
        badges: list[str] = []
        inter_note = _build_drug_interaction_note(drug, interactions, exp_alerts, active_by_en=active_by_en)
        short_brand = _short_combo_name(drug.source_combo_brand)

        # 1. Safety Hold Isolation (NEVER schedule allergic, ADR-urgent-culprit, <6y OTC, teratogenic, severe-CKD, contraindicated, duplicate-PPI, pediatric-Reye, or high-risk non-Rx drugs in active slots!)
        if drug.inn_en in all_hold_inns:
            if drug.inn_en in major_allergy_inns:
                badges.append("ALERTA ALERGIA · NO tomar")
            elif drug.inn_en in adr_hold:
                badges.append("SEÑAL DE ALARMA HOY · Consultar antes de tomar")
            elif drug.inn_en in pediatric_u6_otc_hold:
                badges.append("CONTRAINDICADO <6 años · NO dar")
            elif drug.inn_en in pregnancy_teratogen_hold_inns:
                badges.append("EMBARAZO · Reemplazar HOY con obstetra")
            elif drug.inn_en in lactation_contra_hold_inns:
                badges.append("LACTANCIA · Contraindicado · Confirmar hoy")
            elif drug.inn_en in known_pgx_hold:
                badges.append("ALERTA GENÉTICA (PGx) · Confirmar hoy")
            elif drug.inn_en in pediatric_aspirin_hold:
                badges.append("Evitar en <18 años (Reye)")
            elif drug.inn_en in severe_ckd_hold_inns:
                badges.append("ERC grave (TFG <30) · Confirmar hoy")
            elif drug.inn_en in hyperkalemia_kcl_hold:
                badges.append("Riesgo hiperkalemia · Confirmar K+ antes")
            elif drug.inn_en in contraindicated_hold_inns:
                badges.append("Cruce prioritario · Confirmar antes")
            elif drug.inn_en in geriatric_beers_hold_inns:
                badges.append("Sedante alto riesgo (>65a) · Evitar")
            elif drug.inn_en in alcohol_high_sed_hold:
                badges.append("Alta carga sedante + alcohol · Evitar")
            elif drug.inn_en in dup_ppi_hold_inns:
                badges.append("Duplicidad de protector · Confirmar")
            elif drug.inn_en in combo_sibling_hold_inns:
                badges.append("Pausado junto a su caja combinada")
            else:
                badges.append("Sin receta · Confirmar con médico antes")
            if short_brand:
                badges.append(f"Caja: {short_brand}")
            freq_lbl, times_lst = _infer_frequency_and_times(
                drug, "hold_confirm", dinner_style, has_methotrexate, is_pediatric=(profile.age_band == "0-17")
            )
            dur_days, dur_lbl = _infer_duration(drug, "hold_confirm")
            buckets["hold_confirm"].append(
                ScheduleSlotItem(
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=drug.inn_en,
                    product_category=drug.product_category,
                    supplement_subtype=drug.supplement_subtype,
                    is_chronic=drug.is_chronic,
                    dose_text=drug.raw_dose_text,
                    food_rule_code="either",
                    food_instruction_es=(
                        "NO tomar la siguiente dosis hasta la valoración médica de urgencias de HOY."
                        if drug.inn_en in adr_hold
                        else (
                            "Contraindicado en menores de 6 años: NO administrar."
                            if drug.inn_en in pediatric_u6_otc_hold
                            else (
                                (
                                    "URGENTE EMBARAZO: contactar HOY a neurología/obstetricia para cambio inmediato "
                                    "(NO suspender de golpe sin pauta médica de relevo)."
                                    if drug.discontinuation_class == "never_stop_abruptly"
                                    else "Contraindicado en el embarazo: NO tomar hoy y confirmar reemplazo seguro con tu obstetra."
                                )
                                if drug.inn_en in pregnancy_teratogen_hold_inns
                                else "Mantener fuera del pastillero activo hoy hasta confirmar con tu médico o farmacéutico."
                            )
                        )
                    ),
                    frequency_label_es=freq_lbl,
                    suggested_times_es=times_lst,
                    duration_days_default=dur_days,
                    duration_label_es=dur_lbl,
                    interaction_note_es=inter_note,
                    recommendation_es=_build_drug_recommendation(
                        drug,
                        "hold_confirm",
                        sched.do_not_crush,
                        sched.swallowing_note_es,
                        sched.stay_upright_min,
                        is_pregnancy_teratogen=(drug.inn_en in pregnancy_teratogen_hold_inns),
                        has_methotrexate=has_methotrexate,
                        is_older_or_frail=is_older_or_frail,
                        is_pregnant=profile.pregnant,
                        is_adr_suspend=(drug.inn_en in adr_hold),
                        is_ped_u6_contra=(drug.inn_en in pediatric_u6_otc_hold),
                    ),
                    badges_es=badges,
                    do_not_crush=sched.do_not_crush,
                    swallowing_note_es=sched.swallowing_note_es,
                )
            )
            continue

        # 2. Assign proper slot (atomic FDC unified slot OR daily vs weekly vs single-dose vs PRN)
        if drug.source_combo_brand and drug.source_combo_brand in combo_unified_slot:
            slot: ScheduleSlotId = combo_unified_slot[drug.source_combo_brand]
            if short_brand:
                badges.append(f"En {short_brand}")
        else:
            slot = (
                sched.preferred_slot if sched.preferred_slot in _SLOT_LABELS else "with_breakfast"
            )  # type: ignore[assignment]

            # Non-daily routing overrides
            if drug.inn_en in _WEEKLY_INNS:
                if drug.inn_en == "semaglutide" and "rybelsus" in (drug.input_query or "").lower():
                    slot = "fasting_early"
                    badges.append("Oral diario en ayunas (máx 120 mL agua)")
                else:
                    slot = "weekly_fixed"
                    badges.append("1 vez por semana (no diario)")
            elif drug.treatment_stage == "prn_otc" and not drug.is_chronic and slot not in ("single_dose", "weekly_fixed"):
                slot = "prn_as_needed"
                badges.append("Solo si hay molestia")

            # Smart mineral separation: Levothyroxine (07:00) -> Iron (midday) -> Calcium (with_dinner) -> Sucralfate (bedtime / separate empty stomach)!
            if drug.inn_en == "calcium carbonate" and (has_iron or has_levothyroxine):
                slot = "with_dinner" if has_iron else "midday"
            elif drug.inn_en == "ferrous sulfate" and has_levothyroxine:
                slot = "midday"
            elif drug.inn_en == "sucralfate":
                if has_iron or has_levothyroxine or "ciprofloxacin" in active_inns_all:
                    slot = "bedtime" if (has_iron or has_levothyroxine) else "before_breakfast"
                else:
                    slot = "before_breakfast"

        if drug.inn_en == "folic acid" and has_methotrexate:
            badges.append("Días SIN Metotrexato (nunca el mismo día)")
        if drug.inn_en in _STEROID_INNS and slot == "with_breakfast":
            badges.append("De mañana con comida (evita insomnio)")
        if drug.inn_en == "fosfomycin":
            badges.append("Por la noche · vejiga y estómago vacíos")
        if sched.do_not_crush:
            badges.append("No triturar")
            pillbox_warnings.append(
                f"{drug.inn_es}: NO triturar ni abrir sin consultar al farmacéutico ({sched.swallowing_note_es or 'cubierta especial'})."
            )
        if sched.stay_upright_min:
            badges.append(f"No acostarse {sched.stay_upright_min} min")
            pillbox_warnings.append(
                f"{drug.inn_es}: dar con un vaso lleno de agua y mantener a la persona sentada o de pie al menos {sched.stay_upright_min} minutos."
            )
        if sched.avoid_bedtime_diuresis:
            badges.append("Dar de mañana (evita levantarse de noche)")
        if drug.inn_en == "sucralfate":
            badges.append("Quelante de aluminio · separar ≥2 h de otros fármacos")
        elif sched.separate_cations_h and slot != "prn_as_needed":
            badges.append(f"Separar {sched.separate_cations_h} h de lácteos/calcio/hierro/Ensure®")
        if sched.consistent_time_daily and slot not in ("weekly_fixed", "single_dose", "prn_as_needed", "hold_confirm"):
            badges.append("Misma hora cada día")

        # v2.51.0 PK-Temporal Tmax / GLP-1 delayed gastric emptying & Cmax peak staggering
        pk_t = PK_TEMPORAL_TIER1.get(drug.inn_en)
        has_glp1 = bool(active_inns_all & {"semaglutide", "tirzepatide", "dulaglutide", "liraglutide"})
        if pk_t and pk_t.glp1_gastric_emptying_sensitive and has_glp1:
            badges.append("GLP-1 puede retrasar Tmax oral")
            pillbox_warnings.append(
                f"{drug.inn_es}: el análogo GLP-1/GIP concomitante enlentece el vaciamiento gástrico y puede retrasar la absorción (Tmax) — mantener horario estable y vigilar respuesta clínica."
            )
        if pk_t and pk_t.cmax_driven_toxicity and slot in ("before_breakfast", "with_breakfast", "midday"):
            cmax_peers = [
                i for i in active_inns_all
                if i != drug.inn_en and (PK_TEMPORAL_TIER1.get(i) and PK_TEMPORAL_TIER1[i].cmax_driven_toxicity)
            ]
            if cmax_peers:
                badges.append("Pico Cmax: valorar toma nocturna")

        freq_lbl, times_lst = _infer_frequency_and_times(
            drug, slot, dinner_style, has_methotrexate, is_pediatric=(profile.age_band == "0-17")
        )
        dur_days, dur_lbl = _infer_duration(drug, slot)

        # Harmonize food rule for special drugs & FDCs (Pylera, Glucovance, Repaglinide, Sucralfate, Abiraterone, Nilotinib, Lercanidipine)
        combo_l = (drug.source_combo_brand or "").lower()
        if "pylera" in combo_l:
            food_code = "with_food_preferred"
            food_inst = "4 tomas/día tras desayuno, almuerzo, cena y al acostarse con un vaso lleno de agua (permanecer erguido ≥30 min tras cada toma, incluida la nocturna; separar ≥2 h de lácteos/calcio)."
        elif "glucovance" in combo_l or "amaryl m" in combo_l:
            food_code = "with_food_required"
            food_inst = "Obligatorio con comida para prevenir bajadas de azúcar (hipoglucemia) y mejorar tolerancia digestiva."
        elif "zanipress" in combo_l or drug.inn_en == "lercanidipine":
            food_code = "before_meal_30_60m"
            food_inst = "Tomar al menos 15 minutos ANTES del desayuno (una comida grasa multiplica los niveles de lercanidipino y el riesgo de mareo)."
        elif drug.inn_en == "abiraterone":
            food_code = "empty_stomach"
            food_inst = "AYUNAS ESTRICTAS: tomar al menos 1 h antes o 2 h después de comer (la comida dispara 5–10× la absorción y la toxicidad)."
        elif drug.inn_en == "nilotinib":
            food_code = "empty_stomach"
            food_inst = "AYUNAS ESTRICTAS (c/12 h): sin alimentos al menos 2 h antes y 1 h después de cada toma (la comida aumenta +82 % su absorción y el riesgo QT)."
        elif drug.inn_en in ("dolutegravir", "bictegravir"):
            food_code = "either"
            food_inst = "Con o sin comidas · Separar estrictamente ≥2 h ANTES o ≥6 h DESPUÉS de antiácidos (Almax/Al/Mg), calcio o hierro."
        elif drug.inn_en == "repaglinide":
            food_code = "before_meal_30_60m"
            food_inst = "15 minutos antes de cada comida principal (si saltas una comida, omite esa dosis para evitar hipoglucemia)."
        elif drug.inn_en == "sucralfate":
            food_code = "empty_stomach"
            food_inst = "Con estómago vacío (1 h antes de comidas, 2–4×/día) para recubrir la mucosa gástrica · Separar ≥2 h de hierro/calcio/quinolonas y ≥4 h de levotiroxina."
        else:
            food_code = sched.food_rule if sched.food_rule in _FOOD_LABELS_ES else "either"
            food_inst = _FOOD_LABELS_ES.get(food_code, _FOOD_LABELS_ES["either"])
            if sched.separate_cations_h and slot != "prn_as_needed":
                food_inst = f"{food_inst} · Separar ≥{sched.separate_cations_h} h de lácteos, calcio, hierro o antiácidos."

        if drug.product_category == "supplement" and "Suplemento / Vitamina" not in badges:
            badges.insert(0, "Suplemento / Vitamina")

        liquid_verify_stamp: str | None = None
        if profile.age_band == "0-17" and drug.inn_en in PEDIATRIC_LIQUID_TRAP_META:
            liq_spec = PEDIATRIC_LIQUID_TRAP_META[drug.inn_en]
            liq_match = _LIQUID_CONC_DETECT_RE.search(f"{drug.raw_dose_text or ''} {drug.input_query or ''}")
            if liq_match:
                liquid_verify_stamp = f"VERIFICAR FRASCO: {liq_match.group(0).strip()} · jeringa oral mL"
            else:
                liquid_verify_stamp = f"CONFIRMAR mg/mL ({' vs '.join(liq_spec.common_concentrations_es[:2])}) · jeringa oral mL"
            badges.append("Verificar mg/mL + jeringa")

        buckets[slot].append(
            ScheduleSlotItem(
                drug_inn_es=drug.inn_es,
                drug_inn_en=drug.inn_en,
                product_category=drug.product_category,
                supplement_subtype=drug.supplement_subtype,
                is_chronic=drug.is_chronic,
                dose_text=drug.raw_dose_text,
                food_rule_code=food_code,  # type: ignore[arg-type]
                food_instruction_es=food_inst,
                frequency_label_es=freq_lbl,
                suggested_times_es=times_lst,
                duration_days_default=dur_days,
                duration_label_es=dur_lbl,
                interaction_note_es=inter_note,
                recommendation_es=_build_drug_recommendation(
                    drug,
                    slot,
                    sched.do_not_crush,
                    sched.swallowing_note_es,
                    sched.stay_upright_min,
                    has_methotrexate=has_methotrexate,
                    is_older_or_frail=is_older_or_frail,
                    is_pregnant=profile.pregnant,
                ),
                badges_es=badges,
                do_not_crush=sched.do_not_crush,
                swallowing_note_es=sched.swallowing_note_es,
                liquid_verify_stamp_es=liquid_verify_stamp,
            )
        )

    # Explicitly bust the caregiver myth: interactions that CANNOT be solved by spacing hours!
    # NEVER print "ocurre en el hígado" for GI chelation/absorption pairs!
    cannot_fix_by_spacing: list[str] = []
    for inter in interactions:
        if inter.spacing_solvable or inter.severity not in ("major", "moderate"):
            continue
        pair_set = {inter.drug_a_en, inter.drug_b_en}
        if (pair_set & _GI_CHELATION_AGENTS) and (pair_set & (_GI_CHELATION_TARGETS | _GI_CHELATION_AGENTS)):
            # Pure GI absorption chelation is solvable by separating hours — never list as liver interaction!
            continue
        detail_l = f"{inter.title_es} {inter.clinical_detail_es}".lower()
        if any(k in detail_l for k in ("quelaci", "bisfosfonato")):
            continue
        if inter.mechanism_type == "PD":
            mech_reason = "por efecto farmacológico sumado en el organismo"
        elif inter.mechanism_type == "PK":
            mech_reason = "ocurre a nivel metabólico/enzimático"
        else:
            mech_reason = "ocurre a nivel metabólico y/o por efecto sumado"
        line = (
            f"{inter.drug_a_es} + {inter.drug_b_es}: separar las tomas por 2 o más horas NO evita esta interacción "
            f"({mech_reason}). Confirmar manejo con médico o farmacéutico."
        )
        if line not in cannot_fix_by_spacing:
            cannot_fix_by_spacing.append(line)
    if len(cannot_fix_by_spacing) > 12:
        extra_cf = len(cannot_fix_by_spacing) - 12
        cannot_fix_by_spacing = cannot_fix_by_spacing[:12] + [
            f"(+{extra_cf} interacciones adicionales no resolubles por espaciamiento horario — revisar tabla DDI completa)."
        ]

    # Preloaded Printable Interactions Summary (concise, plain Spanish, prioritized)
    preloaded_interactions: list[str] = []
    for dup in (duplicate_alerts or [])[:2]:
        preloaded_interactions.append(f"[DUPLICIDAD] {dup.title_es}: {dup.patient_summary_es}")
    for al in (allergy_alerts or [])[:2]:
        if al.severity == "major":
            preloaded_interactions.append(f"[ALERGIA] {al.drug_inn_es}: {al.patient_summary_es}")
    for inter in interactions:
        if inter.severity in ("major", "moderate"):
            sev_tag = "PRIORITARIA" if inter.severity == "major" else "MODERADA"
            preloaded_interactions.append(
                f"[{sev_tag}] {inter.drug_a_es} + {inter.drug_b_es}: {inter.patient_title_es or inter.title_es} — {inter.management_es}"
            )
    for ex in exp_alerts[:3]:
        sev_tag = "EVITAR" if ex.severity == "major" else "PRECAUCIÓN"
        preloaded_interactions.append(
            f"[{sev_tag} · {ex.exposure_label_es}] {ex.drug_inn_es}: {ex.practical_advice_es}"
        )

    # Preloaded Printable Practical Recommendations (food, alcohol, smoking, sick-days, pediatric/pregnancy, safety)
    preloaded_recommendations: list[str] = []
    if friendly_guide:
        if friendly_guide.pregnancy_banner_es:
            preloaded_recommendations.append(friendly_guide.pregnancy_banner_es)
        if friendly_guide.pediatric_note_es:
            preloaded_recommendations.append(friendly_guide.pediatric_note_es)
        lg = friendly_guide.lifestyle_guidance
        if lg.food.headline_es:
            preloaded_recommendations.append(f"Comidas: {lg.food.headline_es}. {lg.food.general_tip_es}")
        if profile.age_band != "0-17" and lg.alcohol.status in ("avoid", "caution"):
            preloaded_recommendations.append(f"Alcohol: {lg.alcohol.headline_es}. {lg.alcohol.general_tip_es}")
        if profile.age_band != "0-17" and lg.smoking.status == "avoid":
            preloaded_recommendations.append(f"Tabaco: {lg.smoking.headline_es}. {lg.smoking.general_tip_es}")
        for extra in lg.other_daily_notes_es[:2]:
            preloaded_recommendations.append(extra)
    for rule in (sick_day_rules_es or [])[:2]:
        preloaded_recommendations.append(f"Días enfermos (vómitos/diarrea/deshidratación): {rule}")
    for warn in pillbox_warnings[:2]:
        preloaded_recommendations.append(warn)

    slots_out: list[ScheduleSlotGroup] = []
    for slot_id in _SLOT_ORDER:
        if not buckets[slot_id]:
            continue
        label, latam_t, spain_t = _SLOT_LABELS[slot_id]
        slots_out.append(
            ScheduleSlotGroup(
                slot_id=slot_id,
                label_es=label,
                suggested_time_es=spain_t if dinner_style == "spain" else latam_t,
                items=buckets[slot_id],
            )
        )

    return DailySchedulePlan(
        slots=slots_out,
        spacing_conflicts_resolved_es=spacing_conflicts,
        pillbox_warnings_es=pillbox_warnings,
        cannot_fix_by_spacing_es=cannot_fix_by_spacing,
        preloaded_interactions_es=_dedup(preloaded_interactions)[:6],
        preloaded_recommendations_es=_dedup(preloaded_recommendations)[:6],
    )
