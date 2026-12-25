"""Live OpenFDA client for FAERS (2x2 disjoint age ROR, pediatric units 801-805, co-reported pairs) & Rx Drug Labels."""

import asyncio
import math
import re
from typing import Any

from app.clients.http_cache import FetchStatus, cached_get_json
from app.config import settings
from app.data.countries import REGION_COUNTRY_CODES, REGION_LABELS_ES, get_country


AGE_BAND_RANGES: dict[str, tuple[int, int]] = {
    "0-17": (0, 17),
    "18-39": (18, 39),
    "40-64": (40, 64),
    "65-79": (65, 79),
    "80+": (80, 115),
}

MEDDRA_TO_ES: dict[str, str] = {
    "NAUSEA": "Náuseas",
    "DIARRHOEA": "Diarrea",
    "DIARRHEA": "Diarrea",
    "HEADACHE": "Dolor de cabeza",
    "DIZZINESS": "Mareo",
    "FATIGUE": "Fatiga / cansancio",
    "VOMITING": "Vómitos",
    "RASH": "Erupción en la piel",
    "PRURITUS": "Picazón en la piel",
    "MYALGIA": "Dolor muscular (mialgia)",
    "RHABDOMYOLYSIS": "Lesión muscular grave (rabdomiólisis)",
    "MUSCULAR WEAKNESS": "Debilidad muscular",
    "MUSCLE SPASMS": "Calambres musculares",
    "ARTHRALGIA": "Dolor articular",
    "ABDOMINAL PAIN": "Dolor abdominal",
    "ABDOMINAL PAIN UPPER": "Dolor en la boca del estómago",
    "DYSPEPSIA": "Acidez / indigestión",
    "CONSTIPATION": "Estreñimiento",
    "ACUTE KIDNEY INJURY": "Lesión renal aguda",
    "RENAL FAILURE": "Insuficiencia renal",
    "CHRONIC KIDNEY DISEASE": "Enfermedad renal crónica",
    "HYPOTENSION": "Presión arterial baja (hipotensión)",
    "HYPERTENSION": "Presión arterial alta",
    "DYSPNOEA": "Falta de aire",
    "HYPONATRAEMIA": "Sodio bajo en sangre (hiponatremia)",
    "HYPOMAGNESAEMIA": "Magnesio bajo en sangre (hipomagnesemia)",
    "HYPOKALAEMIA": "Potasio bajo en sangre",
    "HYPERKALAEMIA": "Potasio alto en sangre (hiperkalemia)",
    "GASTROINTESTINAL HAEMORRHAGE": "Sangrado gastrointestinal",
    "HAEMORRHAGE": "Sangrado / hemorragia",
    "EPISTAXIS": "Sangrado nasal",
    "CONTUSION": "Moretones (equimosis)",
    "ANAEMIA": "Anemia",
    "MELAENA": "Heces negras por sangrado digestivo",
    "INTERNATIONAL NORMALISED RATIO INCREASED": "Aumento del INR (exceso de anticoagulación)",
    "ELECTROCARDIOGRAM QT PROLONGED": "Prolongación del intervalo QT cardíaco",
    "PALPITATIONS": "Palpitaciones",
    "BRADYCARDIA": "Pulso lento (bradicardia)",
    "TACHYCARDIA": "Pulso rápido (taquicardia)",
    "ATRIAL FIBRILLATION": "Fibrilación auricular",
    "SOMNOLENCE": "Somnolencia",
    "INSOMNIA": "Insomnio",
    "ANXIETY": "Ansiedad",
    "CONFUSIONAL STATE": "Confusión mental",
    "FALL": "Caída",
    "TREMOR": "Temblor",
    "SEROTONIN SYNDROME": "Síndrome serotoninérgico",
    "SEIZURE": "Convulsión",
    "CLOSTRIDIUM DIFFICILE INFECTION": "Infección intestinal por C. difficile",
    "CLOSTRIDIOIDES DIFFICILE INFECTION": "Infección intestinal por C. difficile",
    "DYSGEUSIA": "Alteración del gusto / sabor metálico",
    "OEDEMA PERIPHERAL": "Hinchazón de pies/tobillos",
    "COUGH": "Tos",
    "ASTHENIA": "Debilidad general",
    "MALAISE": "Malestar general",
    "PYREXIA": "Fiebre",
    "HEPATIC ENZYME INCREASED": "Elevación de enzimas hepáticas",
    "BLOOD CREATINE PHOSPHOKINASE INCREASED": "Elevación de CPK (marcador muscular)",
    "PANCYTOPENIA": "Disminución de células sanguíneas",
    "HYPERSENSITIVITY": "Reacción alérgica / hipersensibilidad",
    "URTICARIA": "Urticaria / ronchas",
    "STEVENS-JOHNSON SYNDROME": "Síndrome de Stevens-Johnson (reacción cutánea grave)",
    "DRUG REACTION WITH EOSINOPHILIA AND SYSTEMIC SYMPTOMS": "Reacción cutánea grave DRESS",
    "TINNITUS": "Zumbido de oídos",
    "DECREASED APPETITE": "Disminución del apetito",
    "WEIGHT INCREASED": "Aumento de peso",
    "WEIGHT DECREASED": "Pérdida de peso",
    "DRY MOUTH": "Boca seca",
    "HYPERHIDROSIS": "Sudoración excesiva",
    "PNEUMONIA": "Neumonía",
    "URINARY TRACT INFECTION": "Infección urinaria",
    "FRACTURE": "Fractura ósea",
    "OSTEOPOROSIS": "Osteoporosis",
    "PAIN": "Dolor",
    "BACK PAIN": "Dolor de espalda",
    "CHEST PAIN": "Dolor de pecho",
    "PAIN IN EXTREMITY": "Dolor en extremidades",
    "SYNCOPAL EPISODE": "Desmayo (síncope)",
    "SYNCOPE": "Desmayo (síncope)",
    "GASTROOESOPHAGEAL REFLUX DISEASE": "Reflujo gastroesofágico",
    "INFECTION": "Infección",
    "DEATH": "Fallecimiento (reporte grave / desenlace)",
    "SEPTIC SHOCK": "Shock séptico",
    "FEBRILE NEUTROPENIA": "Neutropenia febril",
    "CEREBROVASCULAR ACCIDENT": "Accidente cerebrovascular",
    "MYOCARDIAL INFARCTION": "Infarto de miocardio",
    "HYPOGLYCAEMIA": "Azúcar baja en sangre (hipoglucemia)",
    "HYPOGLYCEMIA": "Azúcar baja en sangre (hipoglucemia)",
    "HYPERGLYCAEMIA": "Azúcar alta en sangre (hiperglucemia)",
    "HYPERGLYCEMIA": "Azúcar alta en sangre (hiperglucemia)",
    "BLOOD GLUCOSE INCREASED": "Glucemia elevada",
    "BLOOD GLUCOSE DECREASED": "Glucemia disminuida",
    "BLOOD PRESSURE INCREASED": "Presión arterial elevada",
    "BLOOD PRESSURE DECREASED": "Presión arterial disminuida",
    "ORTHOSTATIC HYPOTENSION": "Mareo al ponerse de pie (hipotensión ortostática)",
    "BLOOD CREATININE INCREASED": "Creatinina elevada en sangre",
    "BLOOD POTASSIUM INCREASED": "Potasio elevado en sangre",
    "BLOOD POTASSIUM DECREASED": "Potasio bajo en sangre",
    "ALANINE AMINOTRANSFERASE INCREASED": "Transaminasa ALT elevada",
    "ASPARTATE AMINOTRANSFERASE INCREASED": "Transaminasa AST elevada",
    "TRANSAMINASES INCREASED": "Enzimas hepáticas (transaminasas) elevadas",
    "PLATELET COUNT DECREASED": "Plaquetas bajas",
    "THROMBOCYTOPENIA": "Plaquetas bajas (trombocitopenia)",
    "NEUTROPENIA": "Defensas bajas (neutropenia)",
    "LEUKOPENIA": "Glóbulos blancos bajos (leucopenia)",
    "AGRANULOCYTOSIS": "Descenso grave de defensas (agranulocitosis)",
    "HAEMOGLOBIN DECREASED": "Hemoglobina baja",
    "DEHYDRATION": "Deshidratación",
    "LACTIC ACIDOSIS": "Acidosis láctica",
    "DIABETIC KETOACIDOSIS": "Cetoacidosis diabética",
    "KETOACIDOSIS": "Cetoacidosis",
    "PANCREATITIS": "Inflamación del páncreas (pancreatitis)",
    "HEPATITIS": "Inflamación del hígado (hepatitis)",
    "JAUNDICE": "Color amarillento en piel u ojos (ictericia)",
    "ANGIOEDEMA": "Hinchazón de labios, párpados o garganta (angioedema)",
    "ANAPHYLACTIC REACTION": "Reacción alérgica grave (anafilaxia)",
    "BRONCHOSPASM": "Cierre de bronquios (broncoespasmo)",
    "CHEST DISCOMFORT": "Molestia en el pecho",
    "FEELING ABNORMAL": "Sensación general extraña",
    "GAIT DISTURBANCE": "Inestabilidad al caminar",
    "MEMORY IMPAIRMENT": "Problemas de memoria",
    "PARAESTHESIA": "Hormigueo o adormecimiento",
    "NEUROPATHY PERIPHERAL": "Hormigueo o dolor nervioso en manos/pies",
    "VERTIGO": "Vértigo",
    "MIGRAINE": "Migraña",
    "SLEEP DISORDER": "Alteración del sueño",
    "NIGHTMARE": "Pesadillas",
    "AGITATION": "Agitación",
    "DEPRESSION": "Ánimo deprimido / depresión",
    "SUICIDAL IDEATION": "Ideación suicida (consultar de urgencia)",
    "HALLUCINATION": "Alucinaciones",
    "DELIRIUM": "Delirio / confusión aguda",
    "DISORIENTATION": "Desorientación",
    "VISION BLURRED": "Visión borrosa",
    "VISUAL IMPAIRMENT": "Alteración visual",
    "ALOPECIA": "Caída de cabello",
    "ERYTHEMA": "Enrojecimiento de la piel",
    "FLUSHING": "Bochorno / enrojecimiento facial",
    "HOT FLUSH": "Sofocos",
    "CHILLS": "Escalofríos",
    "NASOPHARYNGITIS": "Resfriado / rinofaringitis",
    "OEDEMA": "Retención de líquidos / hinchazón",
    "PERIPHERAL SWELLING": "Hinchazón de pies o manos",
    "SWELLING": "Hinchazón",
    "GASTROENTERITIS": "Gastroenteritis",
    "GASTRITIS": "Gastritis",
    "ABDOMINAL DISTENSION": "Hinchazón abdominal",
    "ABDOMINAL DISCOMFORT": "Molestia estomacal",
    "FLATULENCE": "Gases / flatulencia",
    "ERUCTATION": "Eructos",
    "STOMATITIS": "Llagas o inflamación en la boca",
    "INJECTION SITE PAIN": "Dolor en el sitio de inyección",
    "INJECTION SITE REACTION": "Reacción local en el sitio de inyección",
    "INJECTION SITE ERYTHEMA": "Enrojecimiento en el sitio de inyección",
    "HEART RATE INCREASED": "Aumento de la frecuencia cardíaca",
    "HEART RATE DECREASED": "Disminución de la frecuencia cardíaca",
    "HYPOTHYROIDISM": "Hipotiroidismo",
    "HYPERTHYROIDISM": "Hipertiroidismo",
    "HAEMATURIA": "Sangre en la orina",
    "ERECTILE DYSFUNCTION": "Disfunción eréctil",
    "LIBIDO DECREASED": "Disminución del deseo sexual",
}

# Administrative / non-clinical noise filtered from ALL views
NOISE_MEDDRA_TERMS: set[str] = {
    "OFF LABEL USE",
    "PRODUCT USE IN UNAPPROVED INDICATION",
    "PRODUCT USE ISSUE",
    "NO ADVERSE EVENT",
    "INAPPROPRIATE SCHEDULE OF PRODUCT ADMINISTRATION",
    "WRONG TECHNIQUE IN PRODUCT USAGE PROCESS",
    "PRESCRIBED UNDERDOSE",
    "ACCIDENTAL OVERDOSE",
    "PRODUCT DOSE OMISSION ISSUE",
    "DRUG INEFFECTIVE",
    "CONDITION AGGRAVATED",
    "MEDICATION ERROR",
    "OVERDOSE",
    "INTENTIONAL OVERDOSE",
    "THERAPEUTIC RESPONSE UNEXPECTED",
    "DRUG INTERACTION",
}

# Confounding-by-indication / fatal outcome terms hidden from lay Patient View (visible only in Professional View!)
PATIENT_UNSAFE_MEDDRA_TERMS: set[str] = {
    "DEATH",
    "CARDIAC ARREST",
    "COMPLETED SUICIDE",
    "SEPTIC SHOCK",
    "SEPSIS",
    "MYOCARDIAL INFARCTION",
    "CEREBROVASCULAR ACCIDENT",
    "MULTI-ORGAN DISORDER",
    "MULTIPLE ORGAN DYSFUNCTION SYNDROME",
    "FEBRILE NEUTROPENIA",
    "HOSPITALISATION",
    "PNEUMONIA",
    "MALIGNANT NEOPLASM PROGRESSION",
    "COVID-19",
}

# Anti-indication-confounding MedDRA PT mask (v2.50.0): removes underlying-disease signals from FAERS ADR displays!
_INDICATION_CONFOUNDED_PTS_BY_ATC_PREFIX: dict[str, frozenset[str]] = {
    "B01A": frozenset({"PULMONARY EMBOLISM", "DEEP VEIN THROMBOSIS", "MYOCARDIAL INFARCTION", "CEREBROVASCULAR ACCIDENT", "THROMBOSIS", "ISCHAEMIC STROKE"}),
    "C01B": frozenset({"ATRIAL FIBRILLATION", "ARRHYTHMIA", "VENTRICULAR TACHYCARDIA"}),
    "A10": frozenset({"BLOOD GLUCOSE INCREASED", "HYPERGLYCAEMIA", "DIABETES MELLITUS", "GLYCOSYLATED HAEMOGLOBIN INCREASED"}),
    "M01A": frozenset({"PAIN", "ARTHRALGIA", "BACK PAIN", "OSTEOARTHRITIS", "RHEUMATOID ARTHRITIS"}),
    "N02": frozenset({"PAIN", "HEADACHE", "MIGRAINE", "BACK PAIN"}),
    "C09": frozenset({"HYPERTENSION", "BLOOD PRESSURE INCREASED"}),
    "C08": frozenset({"HYPERTENSION", "BLOOD PRESSURE INCREASED"}),
    "C07": frozenset({"HYPERTENSION", "ATRIAL FIBRILLATION", "ANGINA PECTORIS"}),
    "L04": frozenset({"TRANSPLANT REJECTION", "GRAFT REJECTION", "RHEUMATOID ARTHRITIS", "PSORIASIS"}),
    "N03": frozenset({"SEIZURE", "EPILEPSY", "CONVULSION"}),
    "N06A": frozenset({"DEPRESSION", "ANXIETY", "MAJOR DEPRESSION"}),
    "A02B": frozenset({"GASTROOESOPHAGEAL REFLUX DISEASE", "DYSPEPSIA"}),
}


def is_indication_confounded_meddra_pt(inn_en: str, term_upper: str) -> bool:
    """Return True if a MedDRA PT is a classic confounding-by-indication disease signal for this drug."""
    from app.data.drugs_es import DRUG_BY_INN_EN

    up = (term_upper or "").strip().upper()
    if not up:
        return True
    if up in NOISE_MEDDRA_TERMS:
        return True
    entry = DRUG_BY_INN_EN.get((inn_en or "").strip().lower())
    atc = (entry.atc_code or "").upper() if entry else ""
    if not atc:
        return False
    for prefix, blocked_pts in _INDICATION_CONFOUNDED_PTS_BY_ATC_PREFIX.items():
        if atc.startswith(prefix) and up in blocked_pts:
            return True
    return False


def translate_meddra_es(term: str) -> str:
    upper = term.strip().upper()
    if upper in MEDDRA_TO_ES:
        return MEDDRA_TO_ES[upper]
    return term.capitalize()


def escape_lucene_term(value: str) -> str:
    """Strictly sanitize text before embedding into quoted OpenFDA Lucene queries."""
    cleaned = re.sub(r"[^A-Za-z0-9\s\-]", " ", value.strip().upper())
    return " ".join(cleaned.split())[:64]


def _base_params(extra: dict[str, Any]) -> dict[str, Any]:
    params = dict(extra)
    if settings.openfda_api_key:
        params["api_key"] = settings.openfda_api_key
    return params


def _build_drug_clause(inn_en: str, primary_suspect_only: bool = True) -> str:
    clean = escape_lucene_term(inn_en)
    # Match both US SPL harmonized generic_name AND international active substance name (critical for acenocoumarol/metamizole!)
    name_expr = (
        f'(patient.drug.openfda.generic_name:"{clean}" '
        f'OR patient.drug.activesubstance.activesubstancename.exact:"{clean}")'
    )
    if primary_suspect_only:
        return f"({name_expr} AND patient.drug.drugcharacterization:1)"
    return name_expr


def _build_age_clause(age_band: str) -> str:
    if age_band == "0-17":
        # Include neonates, infants, toddlers (months=802, weeks=803, days=804, hours=805) AND pediatric age groups 1-4!
        return (
            "((patient.patientonsetage:[0 TO 17] AND patient.patientonsetageunit:801) "
            "OR (patient.patientonsetage:[0 TO 215] AND patient.patientonsetageunit:802) "
            "OR patient.patientonsetageunit:(803 OR 804 OR 805) "
            "OR patient.patientagegroup:(1 OR 2 OR 3 OR 4))"
        )
    lo, hi = AGE_BAND_RANGES.get(age_band, (18, 64))
    return f"(patient.patientonsetage:[{lo} TO {hi}] AND patient.patientonsetageunit:801)"


def _compute_ror_with_ci(a: int, b: int, c: int, d: int) -> tuple[float | None, float | None, float | None]:
    """2x2 Reporting Odds Ratio (ROR) + Woolf 95% confidence interval."""
    if a < 3 or b <= 0 or c <= 0 or d <= 0:
        return None, None, None
    ror = (a * d) / (b * c)
    se = math.sqrt((1.0 / a) + (1.0 / b) + (1.0 / c) + (1.0 / d))
    ci_low = math.exp(math.log(ror) - 1.96 * se)
    ci_high = math.exp(math.log(ror) + 1.96 * se)
    return round(ror, 2), round(ci_low, 2), round(ci_high, 2)


async def _faers_total_count(search_query: str, use_live: bool = True) -> tuple[int | None, FetchStatus]:
    data, status = await cached_get_json(
        source="openfda_faers",
        url=f"{settings.openfda_base_url}/drug/event.json",
        params=_base_params({"search": search_query, "limit": 1}),
        ttl_seconds=settings.cache_ttl_openfda_seconds,
        use_live=use_live,
    )
    if status == "not_found":
        return 0, status
    if not isinstance(data, dict):
        return None, status
    total = int(data.get("meta", {}).get("results", {}).get("total", 0))
    return total, status


async def _faers_top_reactions(
    search_query: str,
    limit: int = 20,
    use_live: bool = True,
) -> tuple[list[dict[str, Any]], FetchStatus]:
    data, status = await cached_get_json(
        source="openfda_faers",
        url=f"{settings.openfda_base_url}/drug/event.json",
        params=_base_params({
            "search": search_query,
            "count": "patient.reaction.reactionmeddrapt.exact",
            "limit": limit,
        }),
        ttl_seconds=settings.cache_ttl_openfda_seconds,
        use_live=use_live,
    )
    if status == "not_found":
        return [], status
    if not isinstance(data, dict):
        return [], status
    return data.get("results") or [], status


async def fetch_faers_profile(
    inn_en: str,
    age_band: str,
    country_iso2: str,
    sex: str = "unspecified",
    min_scope_reports: int = 50,
    use_live: bool = True,
) -> tuple[dict[str, Any] | None, FetchStatus]:
    """Query OpenFDA FAERS with Country->Region->Global fallback, Primary Suspect filter & disjoint 2x2 age ROR."""
    clean = escape_lucene_term(inn_en)
    if not clean:
        return None, "not_found"

    is_global_only = not country_iso2 or country_iso2.strip().upper() in ("GLOBAL", "ALL", "*")
    country = None if is_global_only else get_country(country_iso2)
    drug_clause = _build_drug_clause(clean, primary_suspect_only=True)
    age_clause = _build_age_clause(age_band)
    sex_clause = ""
    if sex == "male":
        sex_clause = " AND patient.patientsex:1"
    elif sex == "female":
        sex_clause = " AND patient.patientsex:2"

    local_country_reports: int | None = None
    geo_clause = ""
    selected_scope = "global"
    selected_label = f"OpenFDA FAERS global (adultos {age_band} años · Cubo Curado)"
    selected_query = f"{drug_clause} AND {age_clause}{sex_clause}"
    selected_total = 0
    best_status: FetchStatus = "not_found"

    if not is_global_only and country is not None:
        # 1. Country + age band
        geo_clause = f" AND occurcountry:{country.iso2}"
        country_query = f"{drug_clause} AND {age_clause}{geo_clause}{sex_clause}"
        country_total, status = await _faers_total_count(country_query, use_live=use_live)
        if country_total is None:
            return None, status

        local_country_reports = country_total
        selected_scope = "country"
        selected_label = f"{country.name_es} ({age_band} años, fármaco sospechoso principal)"
        selected_query = country_query
        selected_total = country_total
        best_status = status

        # 2. Region + age band fallback if country sample is sparse
        if selected_total < min_scope_reports:
            region_codes = REGION_COUNTRY_CODES.get(country.region, [])
            if len(region_codes) > 1:
                codes_expr = " OR ".join(f"occurcountry:{c}" for c in region_codes)
                region_geo = f" AND ({codes_expr})"
                region_query = f"{drug_clause} AND {age_clause}{region_geo}{sex_clause}"
                region_total, r_status = await _faers_total_count(region_query, use_live=use_live)
                if region_total is not None and region_total >= min_scope_reports:
                    selected_scope = "region"
                    region_name = REGION_LABELS_ES.get(country.region, country.region)
                    selected_label = (
                        f"{region_name} ({age_band} años; respaldo regional por baja muestra en {country.name_es}: n={local_country_reports})"
                    )
                    selected_query = region_query
                    selected_total = region_total
                    geo_clause = region_geo
                    best_status = r_status

    # 3. Global + age band (direct path for Curated Cube, or fallback when local/regional sample is sparse)
    if is_global_only or selected_total < min_scope_reports:
        geo_clause = ""
        global_age_query = f"{drug_clause} AND {age_clause}{sex_clause}"
        global_age_total, g_status = await _faers_total_count(global_age_query, use_live=use_live)
        if global_age_total is not None and global_age_total > 0:
            selected_scope = "global"
            if is_global_only or country is None:
                selected_label = f"OpenFDA FAERS global (adultos {age_band} años · Cubo Curado)"
            else:
                selected_label = (
                    f"Global FAERS ({age_band} años; respaldo global por baja muestra en {country.name_es}: n={local_country_reports})"
                )
            selected_query = global_age_query
            selected_total = global_age_total
            best_status = g_status
        else:
            # Last resort: global all ages (without primary_suspect filter if needed for rare non-US drugs)
            broad_clause = _build_drug_clause(clean, primary_suspect_only=False)
            all_total, a_status = await _faers_total_count(broad_clause, use_live=use_live)
            if not all_total:
                return None, a_status
            selected_scope = "global"
            selected_label = "OpenFDA FAERS global (todas las edades · Cubo Curado)"
            selected_query = broad_clause
            selected_total = all_total
            best_status = a_status

    # Parallelize independent post-scope FAERS queries (bounded by semaphore)
    # Disjoint comparator: SAME geographic scope (geo_clause!) + same drug + same sex + NOT target_age_band!
    comparator_query = f"{drug_clause}{geo_clause}{sex_clause} AND NOT {age_clause}"
    (top_raw, top_status), (serious_total, _), (comp_total, _), (comp_top_raw, _) = await asyncio.gather(
        _faers_top_reactions(selected_query, limit=25, use_live=use_live),
        _faers_total_count(f"{selected_query} AND serious:1", use_live=use_live),
        _faers_total_count(comparator_query, use_live=use_live),
        _faers_top_reactions(comparator_query, limit=50, use_live=use_live),
    )

    comp_counts: dict[str, int] = {}
    for item in comp_top_raw:
        term = str(item.get("term", "")).upper()
        cnt = int(item.get("count", 0))
        if term and cnt > 0:
            comp_counts[term] = cnt

    cleaned_reactions: list[dict[str, Any]] = []
    for item in top_raw:
        term = str(item.get("term", "")).upper()
        cnt = int(item.get("count", 0))
        if not term or cnt < 3 or is_indication_confounded_meddra_pt(inn_en, term):
            continue
        share = (cnt / selected_total) if selected_total > 0 else 0.0

        # True 2x2 disjoint age ROR with Woolf 95% CI
        ror, ci_low, ci_high = None, None, None
        if comp_total and comp_total >= 30 and selected_total >= 20 and term in comp_counts:
            a = cnt
            b = max(selected_total - a, 0)
            c = comp_counts[term]
            d = max(comp_total - c, 0)
            ror, ci_low, ci_high = _compute_ror_with_ci(a, b, c, d)

        elevated = bool(ror is not None and ci_low is not None and ci_low > 1.0 and ror >= 1.25 and cnt >= 5)
        is_patient_safe = (term not in PATIENT_UNSAFE_MEDDRA_TERMS) and (term in MEDDRA_TO_ES)

        cleaned_reactions.append(
            {
                "term_meddra": term,
                "term_es": translate_meddra_es(term),
                "count": cnt,
                "share_pct": round(share * 100.0, 1),
                "ror_age": ror,
                "ror_ci95_low": ci_low,
                "ror_ci95_high": ci_high,
                "age_disproportionality_ratio": ror,
                "elevated_in_age_band": elevated,
                "patient_safe_display": is_patient_safe,
            }
        )
        if len(cleaned_reactions) >= 10:
            break

    # Distinguish failed serious_total (None) from real 0!
    serious_pct = (
        round((serious_total / selected_total) * 100.0, 1)
        if (serious_total is not None and selected_total > 0)
        else None
    )

    foreign_bias_note: str | None = None
    if selected_scope in ("country", "region") and country is not None and country.iso2 != "US":
        foreign_bias_note = (
            "Sesgo regulatorio FAERS (21 CFR 314.80): los reportes enviados a la FDA desde fuera de EE. UU. "
            "corresponden predominantemente a eventos graves/inesperados, por lo que el porcentaje de reportes graves "
            "suele estar sobrerrepresentado respecto al uso real."
        )

    source_tag = "openfda_cached" if (best_status == "cache" and top_status == "cache") else "openfda_live"

    return (
        {
            "scope_used": selected_scope,
            "scope_label_es": selected_label,
            "local_country_reports": local_country_reports,
            "total_reports_in_scope": selected_total,
            "serious_reports_pct": serious_pct,
            "foreign_reporting_bias_note_es": foreign_bias_note,
            "top_reactions": cleaned_reactions,
            "data_source": source_tag,
        },
        best_status,
    )


async def fetch_faers_pair_signal(
    drug_a_en: str,
    drug_b_en: str,
    drug_a_es: str,
    drug_b_es: str,
    age_band: str,
    use_live: bool = True,
) -> dict[str, Any] | None:
    """Empirical FAERS co-reporting query for a major concomitant drug pair."""
    ca = escape_lucene_term(drug_a_en)
    cb = escape_lucene_term(drug_b_en)
    if not ca or not cb:
        return None
    age_clause = _build_age_clause(age_band)
    pair_query = (
        f'patient.drug.openfda.generic_name:"{ca}" AND '
        f'patient.drug.openfda.generic_name:"{cb}" AND {age_clause}'
    )
    total, _ = await _faers_total_count(pair_query, use_live=use_live)
    scope = f"Global FAERS co-reportados ({age_band} años)"
    if not total or total < 5:
        # Fallback to all ages co-reported
        pair_query = (
            f'patient.drug.openfda.generic_name:"{ca}" AND '
            f'patient.drug.openfda.generic_name:"{cb}"'
        )
        total, _ = await _faers_total_count(pair_query, use_live=use_live)
        scope = "Global FAERS co-reportados (todas las edades)"
    if not total or total < 5:
        return None

    top_raw, _ = await _faers_top_reactions(pair_query, limit=12, use_live=use_live)
    reactions_es: list[str] = []
    for item in top_raw:
        term = str(item.get("term", "")).upper()
        if term and term not in NOISE_MEDDRA_TERMS and term not in PATIENT_UNSAFE_MEDDRA_TERMS:
            reactions_es.append(f"{translate_meddra_es(term)} ({int(item.get('count', 0))})")
        if len(reactions_es) >= 4:
            break

    return {
        "drug_a_es": drug_a_es,
        "drug_b_es": drug_b_es,
        "co_reported_count": total,
        "top_co_reactions_es": reactions_es,
        "scope_label_es": scope,
    }


_SPL_STUB_RE = re.compile(
    r"^(?:boxed\s+warning|warning|8\.\d+\s+[\w\s]{2,25}|see\s+warnings?\.?|none\.?)$",
    re.IGNORECASE,
)
_PARENTERAL_PREFERRED_INNS = frozenset({
    "fluorouracil", "insulin", "enoxaparin", "teriparatide", "semaglutide", "tirzepatide", "liraglutide",
})


def _excerpt(fields: list[str] | None, max_len: int = 420) -> str | None:
    if not fields:
        return None
    joined = " ".join(part.strip() for part in fields if isinstance(part, str) and part.strip())
    if not joined or len(joined) < 20 or _SPL_STUB_RE.fullmatch(joined):
        return None
    if len(joined) <= max_len:
        return joined
    return joined[: max_len - 1].rsplit(" ", 1)[0] + "…"


def _is_single_ingredient_spl(doc: dict[str, Any]) -> bool:
    openfda = doc.get("openfda") or {}
    substances = openfda.get("substance_name") or []
    if len(substances) > 1:
        return False
    generics = openfda.get("generic_name") or []
    for g in generics:
        gu = str(g).upper()
        if "," in gu or " AND " in gu or "/" in gu:
            return False
    return len(substances) == 1 or bool(generics)


def _pick_best_spl(results: list[dict[str, Any]], inn_en: str = "") -> dict[str, Any] | None:
    """Select the richest single-ingredient ORAL Rx SPL (never returning multi-ingredient combo contamination)."""
    is_fdc = "/" in inn_en
    candidates = results if is_fdc else [doc for doc in results if _is_single_ingredient_spl(doc)]
    if not candidates:
        return None

    prefer_parenteral = inn_en.strip().lower() in _PARENTERAL_PREFERRED_INNS

    def _rank(doc: dict[str, Any]) -> tuple[int, int, int, int, str]:
        openfda = doc.get("openfda") or {}
        has_rx = 1 if any("PRESCRIPTION" in str(pt).upper() for pt in (openfda.get("product_type") or [])) else 0
        routes = [str(r).upper() for r in (openfda.get("route") or [])]
        is_oral = 1 if any("ORAL" in r for r in routes) else 0
        is_parenteral = 1 if any(k in r for r in routes for k in ("INTRAVENOUS", "SUBCUTANEOUS", "INTRAMUSCULAR")) else 0
        route_pref = is_parenteral if prefer_parenteral else is_oral
        richness = sum(
            1 for k in ("boxed_warning", "drug_interactions", "geriatric_use", "pregnancy", "clinical_pharmacology")
            if _excerpt(doc.get(k)) is not None
        )
        eff = str(doc.get("effective_time") or "")
        return (route_pref, has_rx, richness, 1 if _excerpt(doc.get("drug_interactions")) else 0, eff)

    return max(candidates, key=_rank)


async def fetch_openfda_label(inn_en: str, use_live: bool = True) -> tuple[dict[str, Any] | None, FetchStatus]:
    """Fetch regulatory FDA Drug Label sections (strictly rejecting multi-ingredient combo SPLs for mono-drugs)."""
    clean = escape_lucene_term(inn_en)
    if not clean:
        return None, "not_found"

    # Prefer Prescription Drug Labels first, filtering strictly to single-ingredient SPLs for mono-drugs!
    rx_query = f'openfda.generic_name:"{clean}" AND openfda.product_type:"HUMAN PRESCRIPTION DRUG"'
    data, status = await cached_get_json(
        source="openfda_label",
        url=f"{settings.openfda_base_url}/drug/label.json",
        params=_base_params({"search": rx_query, "limit": 15}),
        ttl_seconds=settings.cache_ttl_openfda_seconds,
        use_live=use_live,
    )
    results = (data.get("results") or []) if isinstance(data, dict) else []
    doc = _pick_best_spl(results, inn_en=inn_en)

    if doc is None and status not in ("rate_limited", "timeout", "offline"):
        # Fallback to any label (e.g. OTC mono-drugs like aspirin, acetaminophen, calcium carbonate, ferrous sulfate)
        data, status = await cached_get_json(
            source="openfda_label",
            url=f"{settings.openfda_base_url}/drug/label.json",
            params=_base_params({"search": f'openfda.generic_name:"{clean}"', "limit": 15}),
            ttl_seconds=settings.cache_ttl_openfda_seconds,
            use_live=use_live,
        )
        results = (data.get("results") or []) if isinstance(data, dict) else []
        doc = _pick_best_spl(results, inn_en=inn_en)

    if not doc:
        return None, status

    boxed = _excerpt(doc.get("boxed_warning"), max_len=460)
    return (
        {
            "boxed_warning_present": bool(boxed),
            "boxed_warning_excerpt": boxed,
            "adverse_reactions_excerpt": _excerpt(doc.get("adverse_reactions"), max_len=420),
            "drug_interactions_excerpt": _excerpt(doc.get("drug_interactions"), max_len=480),
            "geriatric_use_excerpt": _excerpt(doc.get("geriatric_use"), max_len=360),
            "pediatric_use_excerpt": _excerpt(doc.get("pediatric_use"), max_len=360),
            "pregnancy_excerpt": _excerpt(doc.get("pregnancy"), max_len=360),
            "source_status": status,
        },
        status,
    )


_CYP_DOSSIER_RE = re.compile(
    r"\b(CYP1A2|CYP2B6|CYP2C8|CYP2C9|CYP2C19|CYP2D6|CYP3A4|CYP3A5|P-gp|P-glycoprotein|OATP1B1|SLCO1B1|BCRP|ABCG2|UGT1A1|UGT1A4|MAO-A|MAO-B)\b",
    re.IGNORECASE,
)
_QT_DOSSIER_RE = re.compile(r"\b(QT\s*prolong|QTc|Torsades?\s+de\s+Pointes)\b", re.IGNORECASE)
_TERATOGEN_DOSSIER_RE = re.compile(r"\b(teratogen|embryo-?fetal\s+toxicity|pregnancy\s+category\s+X|contraindicated\s+in\s+pregnancy)\b", re.IGNORECASE)
_NTI_DOSSIER_RE = re.compile(r"\b(narrow\s+therapeutic|therapeutic\s+drug\s+monitoring|serum\s+concentrations?\s+should\s+be\s+monitored)\b", re.IGNORECASE)


async def fetch_openfda_curation_dossier(
    inn_en: str,
    use_live: bool = True,
) -> tuple[dict[str, Any] | None, FetchStatus]:
    """Offline Wave-CLI curation helper ONLY (never served to users, never copied verbatim to drugs.json).

    Pulls public-domain FDA SPL §2/§4/§7/§8 excerpts + deterministic CYP/QTc/teratogen/NTI signals
    for human/AI clean-room synthesis and automatic A/B/C tiering.
    """
    clean = escape_lucene_term(inn_en)
    if not clean:
        return None, "not_found"

    rx_query = f'openfda.generic_name:"{clean}" AND openfda.product_type:"HUMAN PRESCRIPTION DRUG"'
    data, status = await cached_get_json(
        source="openfda_label",
        url=f"{settings.openfda_base_url}/drug/label.json",
        params=_base_params({"search": rx_query, "limit": 15}),
        ttl_seconds=settings.cache_ttl_openfda_seconds,
        use_live=use_live,
    )
    results = (data.get("results") or []) if isinstance(data, dict) else []
    doc = _pick_best_spl(results, inn_en=inn_en)
    if doc is None and status not in ("rate_limited", "timeout", "offline"):
        data, status = await cached_get_json(
            source="openfda_label",
            url=f"{settings.openfda_base_url}/drug/label.json",
            params=_base_params({"search": f'openfda.generic_name:"{clean}"', "limit": 15}),
            ttl_seconds=settings.cache_ttl_openfda_seconds,
            use_live=use_live,
        )
        results = (data.get("results") or []) if isinstance(data, dict) else []
        doc = _pick_best_spl(results, inn_en=inn_en)

    if not doc:
        return None, status

    boxed = _excerpt(doc.get("boxed_warning"), max_len=900)
    contra = _excerpt(doc.get("contraindications"), max_len=900)
    dosage = _excerpt(doc.get("dosage_and_administration"), max_len=1400)
    ddi_text = _excerpt(doc.get("drug_interactions"), max_len=3200)
    clin_pharm = _excerpt(doc.get("clinical_pharmacology"), max_len=1600)
    pregnancy = _excerpt(doc.get("pregnancy"), max_len=800)
    lactation = _excerpt(doc.get("nursing_mothers") or doc.get("lactation"), max_len=600)
    pediatric = _excerpt(doc.get("pediatric_use"), max_len=600)
    geriatric = _excerpt(doc.get("geriatric_use"), max_len=600)
    renal_hep = _excerpt(doc.get("use_in_specific_populations"), max_len=1000)

    combined_signal_text = " ".join(
        t for t in (boxed, contra, ddi_text, clin_pharm, pregnancy, renal_hep) if t
    )
    cyp_mentions = sorted({m.group(1).upper() for m in _CYP_DOSSIER_RE.finditer(combined_signal_text)})
    qt_signal = bool(_QT_DOSSIER_RE.search(combined_signal_text))
    teratogen_signal = bool(_TERATOGEN_DOSSIER_RE.search(combined_signal_text))
    nti_signal = bool(_NTI_DOSSIER_RE.search(combined_signal_text))

    openfda_meta = doc.get("openfda") or {}
    us_brands = [
        str(b).strip().lower()
        for b in (openfda_meta.get("brand_name") or [])[:6]
        if str(b).strip() and str(b).strip().lower() != inn_en.strip().lower()
    ]
    routes = [str(r).strip().upper() for r in (openfda_meta.get("route") or [])]

    return (
        {
            "boxed_warning_present": bool(boxed),
            "boxed_warning_excerpt": boxed,
            "contraindications_excerpt": contra,
            "dosage_excerpt": dosage,
            "drug_interactions_full": ddi_text,
            "pregnancy_excerpt": pregnancy,
            "lactation_excerpt": lactation,
            "pediatric_excerpt": pediatric,
            "geriatric_excerpt": geriatric,
            "specific_populations_excerpt": renal_hep,
            "cyp_mentions": cyp_mentions,
            "qt_signal": qt_signal,
            "teratogen_signal": teratogen_signal,
            "nti_signal": nti_signal,
            "us_brands": us_brands,
            "routes": routes,
            "set_id": doc.get("set_id"),
            "dailymed_url": (
                f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={doc['set_id']}"
                if doc.get("set_id")
                else f"https://dailymed.nlm.nih.gov/dailymed/search.cfm?labeltype=all&query={inn_en.replace(' ', '+')}"
            ),
        },
        status,
    )
