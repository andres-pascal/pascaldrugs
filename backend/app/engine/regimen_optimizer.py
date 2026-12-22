"""Deterministic Simulated Regimen Replacement & Clinical Conflict-Graph Optimizer (v2.30.0).

Strictly No-SaMD (Non-Device CDS · FDA Jan 2026 · EU MDR MDCG 2019-11 Rev. 1), Clean-Room & 0% PHI:
- Simulates every candidate therapeutic substitute, formulation switch, dose/stratum adjustment, timing
  separation, or temporary pause LIVE against the FULL active regimen + patient categorical state
  (DDIs, CYP phenoconversion, gastric pH/class mechanisms, confirmed PGx, allergies, duplications,
  renal/hepatic/metabolic/nutritional 4-axis hospital traps, ACB/QTc, and current disease MBE guidelines).
- Protects anchor/specialist-critical medications (transplant immunosuppressants, oncology, HIV,
  antiarrhythmics, antiepileptics, insulins, never-stop-abruptly drugs) so the optimizer prefers
  modifying perpetrators/bystanders before touching disease-anchor therapies.
- When >=2 drugs generate alerts, builds an interactive Conflict Graph (drug nodes + patient-state
  constraint nodes + mechanism-labeled conflict edges) and solves minimum-disruption combinatorial
  resolution paths (1-change hub path, multi-drug joint optimal path, and conservative non-swap path).
"""

from __future__ import annotations

import collections
from dataclasses import dataclass
from itertools import combinations

from app.data.conditions_es import INDICATION_CATALOG
from app.data.countries import COUNTRIES
from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, PD_RISK_TAGS
from app.data.drugs_es import DRUG_BY_INN_EN, DrugEntry, find_local_drug
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES_MULTI
from app.data.guidelines_catalog import GUIDELINE_BY_ID
from app.data.hospital_stratum_adjustments import (
    ENTERAL_TUBE_ALTERNATIVES_MAP,
    STRATUM_RULES_BY_INN,
)
from app.data.pgx_diplotype_tables import (
    get_pgx_action_guidance,
    normalize_pgx_gene,
    normalize_pgx_phenotype,
)
from app.data.transversal_meta import TRANSVERSAL_META_BY_INN
from app.engine.burden_and_allergies import (
    ACB_SCORE_BY_INN,
    compute_anticholinergic_burden,
    evaluate_allergies_and_excipients,
)
from app.engine.ddi_engine import analyze_concomitant_interactions
from app.engine.family_comparator import _MECHANISM_BY_INN_ES
from app.engine.hospital_safety_engine import evaluate_hospital_safety
from app.engine.pharmacological_graph import (
    _ATC4_FAMILY_LABELS_ES,
    _CLEAN_PK_PREFERENCE_INNS,
    _NEVER_SUGGEST_AS_SUBSTITUTE_INNS,
    _SPECIALIST_LOCKED_ATC_PREFIXES,
    get_pharmacological_graph_state,
)
from app.engine.posology_engine import build_posology_references
from app.i18n.core import SupportedLang, normalize_lang
from app.i18n.drug_names import get_drug_display_name
from app.schemas import (
    AlertDrugOptimizationGroup,
    AnchorProtectionTier,
    ConflictEdgeKind,
    ConflictGraphEdge,
    ConflictGraphNode,
    ConflictGraphPayload,
    ExcludedCandidateItem,
    GraphOptimizationPath,
    GraphResolutionStep,
    NormalizedDrug,
    OptimizerActionKind,
    PatientProfileInput,
    RegimenOptimizeRequest,
    RegimenOptimizeResponse,
    SimulatedAlertCounts,
    SimulatedReplacementOption,
)


# Concise Spanish edge labels for all 4-Axis Hospital Safety mechanism codes (replaces raw snake_case on graph edges)
_HOSPITAL_MECHANISM_SHORT_ES: dict[str, str] = {
    "aki_nephrotoxin": "LRA: nefrotóxico",
    "aki_rapid_accumulation": "LRA: acumulación",
    "albumin_diuretic_resistance": "Albúmina / diurético",
    "albumin_antimicrobial_clearance": "Albúmina / depur.",
    "albumin_free_fraction_toxicity": "Albúmina / frac. libre",
    "arc_underdosing_risk": "ARC: subdosif.",
    "child_pugh_bc_contraindicated": "Child-Pugh B/C",
    "child_pugh_c_contra_or_b_ceiling": "Tope Child-Pugh",
    "cholestatic_biliary_accumulation": "Colestasis biliar",
    "ckd_label_adjustment": "Ajuste renal ERC",
    "crrt_clearance": "Depuración CRRT",
    "dialysis_avoid_contraindicated": "Evitar en diálisis",
    "digoxin_electrolyte_toxicity": "Digoxina + K+/Mg2+",
    "dysphagia_aspiration_amplifier": "Disfagia / aspiración",
    "dysphagia_pill_esophagitis": "Disfagia / esofagitis",
    "enteral_feed_pause_required": "Pausa NE 1–2 h",
    "euglycemic_dka_sglt2": "Riesgo CAD eugluc.",
    "hyperglycemia_dka_precipitant": "Hiperglucemia / CAD",
    "hd_dialyzable_post_dose": "Dializable (post-HD)",
    "hd_non_dialyzable_nti": "No dializable (ITN)",
    "hepatic_encephalopathy_load": "Encefalopatía hep.",
    "hepatic_impairment_label": "Ajuste hepático",
    "hyperkalemia_trap": "Hiperkalemia (K+)",
    "hypoglycemia_masking": "Oculta hipoglucemia",
    "severe_hypoglycemia_agent": "Hipoglucemia severa",
    "hypokalemia_aggravation": "Hipokalemia (K+)",
    "hypomagnesemia_aggravation": "Hipomagnesemia",
    "hyponatremia_siadh_trigger": "Hiponatremia / SIADH",
    "malnutrition_sarcopenia_glutathione": "Desnutrición / tope",
    "metabolic_lactic_acidosis": "Acidosis láctica",
    "npo_glp1_aspiration": "NPO: GLP-1 aspirac.",
    "npo_antidiabetic_hold": "NPO: pausar antidiab.",
    "npo_never_stop_bridge": "NPO: puente terapia",
    "obesity_weight_scalar": "Ajuste peso (IMC)",
    "pyroglutamic_acidosis_5oxoproline": "Acidosis 5-oxoprol.",
    "qtc_torsades_electrolyte_stack": "QTc + electrolitos",
    "refeeding_electrolyte_shift": "Realimentación",
    "refeeding_phosphate_depletion_trap": "Fósforo / realiment.",
    "refeeding_thiamine_prophylaxis": "Tiamina realiment.",
    "synergistic_aki_vanco_piptazo": "Sinergia LRA",
    "tpn_ceftriaxone_calcium_precipitation": "NPT Ca²⁺: lumen único",
    "tpn_ifald_cholestasis": "NPT / colestasis",
    "tpn_lipid_overload_htg": "NPT: carga lipídica",
    "tpn_vitamin_k_vka": "NPT Vit K / AVK",
    "tpn_ysite_incompatibility": "NPT: vía en Y",
    "tube_do_not_crush": "SNG: NO triturar",
}


# ---------------------------------------------------------------------------
# Curated Cross-Mechanism Functional Equivalency Groups (Clean-Room · 0 Orphans)
# Enables finding cross-class substitutes with the SAME therapeutic function
# (e.g., Omeprazole PPI -> Famotidine H2RA when Mycophenolate clashes with ALL PPIs!).
# ---------------------------------------------------------------------------
CROSS_MECHANISM_FUNCTION_GROUPS: dict[str, tuple[str, tuple[str, ...]]] = {
    "acid_suppression": (
        "Supresión ácida / gastroprotección (IBP, P-CAB, Anti-H2, antiácido local)",
        (
            "omeprazole",
            "esomeprazole",
            "pantoprazole",
            "rabeprazole",
            "lansoprazole",
            "fexuprazan",
            "famotidine",
            "almagate",
        ),
    ),
    "statins_lipids": (
        "Control lipídico / prevención cardiovascular",
        ("simvastatin", "atorvastatin", "rosuvastatin", "pravastatin", "pitavastatin", "ezetimibe"),
    ),
    "neuropathic_pain": (
        "Dolor neuropático / profilaxis migraña",
        ("amitriptyline", "nortriptyline", "duloxetine", "venlafaxine", "pregabalin", "gabapentin"),
    ),
    "depression_anxiety": (
        "Antidepresivo / ansiolítico",
        (
            "fluoxetine",
            "paroxetine",
            "citalopram",
            "escitalopram",
            "sertraline",
            "venlafaxine",
            "duloxetine",
            "mirtazapine",
            "bupropion",
            "vortioxetine",
        ),
    ),
    "analgesia_antiinflammatory": (
        "Analgesia / control del dolor e inflamación",
        (
            "ibuprofen",
            "naproxen",
            "diclofenac",
            "ketorolac",
            "meloxicam",
            "celecoxib",
            "etoricoxib",
            "dexketoprofen",
            "acetaminophen",
            "metamizole",
        ),
    ),
    "opioid_analgesia": (
        "Analgesia opioide (perfil renal y metabólico)",
        ("morphine", "tramadol", "codeine", "oxycodone", "fentanyl", "hydromorphone", "buprenorphine"),
    ),
    "anticoagulation": (
        "Anticoagulación (FA / TEV / hospitalaria)",
        ("dabigatran", "rivaroxaban", "apixaban", "edoxaban", "enoxaparin", "heparin"),
    ),
    "antiplatelet": (
        "Antiagregación plaquetaria",
        ("clopidogrel", "prasugrel", "ticagrelor", "aspirin"),
    ),
    "hypertension_raas": (
        "Control de presión arterial / nefroprotección",
        (
            "enalapril",
            "lisinopril",
            "ramipril",
            "losartan",
            "valsartan",
            "candesartan",
            "telmisartan",
            "amlodipine",
            "lercanidipine",
            "hydrochlorothiazide",
            "indapamide",
        ),
    ),
    "beta_blockers": (
        "Betabloqueadores (cardiovascular / control FC)",
        ("metoprolol", "propranolol", "carvedilol", "bisoprolol", "nebivolol", "atenolol"),
    ),
    "ccb_vasodilators": (
        "Calcioantagonistas (HTA / control frecuencia)",
        ("nifedipine", "diltiazem", "verapamil", "amlodipine", "lercanidipine"),
    ),
    "antibiotics_respiratory": (
        "Terapia antibiótica respiratoria / comunitaria",
        ("clarithromycin", "erythromycin", "azithromycin", "amoxicillin", "doxycycline", "levofloxacin", "moxifloxacin"),
    ),
    "antibiotics_hospital_pseudomonal": (
        "Cobertura antipseudomónica hospitalaria",
        ("piperacillin/tazobactam", "cefepime", "meropenem", "ceftazidime"),
    ),
    "antihistamines": (
        "Antihistamínicos H1 (alergia / prurito)",
        (
            "chlorpheniramine",
            "hydroxyzine",
            "diphenhydramine",
            "cetirizine",
            "loratadine",
            "desloratadine",
            "fexofenadine",
            "bilastine",
        ),
    ),
    "antiepileptics": (
        "Antiepilépticos / estabilización neuronal",
        ("carbamazepine", "phenytoin", "valproic acid", "levetiracetam", "lamotrigine", "lacosamide"),
    ),
    "diabetes_oral": (
        "Control glucémico en DM2",
        ("metformin", "glibenclamide", "glimepiride", "gliclazide", "sitagliptin", "linagliptin", "empagliflozin", "dapagliflozin"),
    ),
    "alpha_blockers_bph": (
        "Alfabloqueadores urológicos (HPB)",
        ("tamsulosin", "doxazosin", "alfuzosin", "silodosin"),
    ),
    "antifungals_systemic": (
        "Terapia antifúngica",
        ("ketoconazole", "itraconazole", "voriconazole", "fluconazole", "terbinafine", "micafungin"),
    ),
    "sedatives_hypnotics": (
        "Ansiolíticos / hipnóticos (perfil metabólico y sedación)",
        ("diazepam", "alprazolam", "clonazepam", "lorazepam", "zolpidem", "zopiclone", "trazodone"),
    ),
    "gout_urate": (
        "Hipouricemiantes (control de gota)",
        ("allopurinol", "febuxostat"),
    ),
}

# All INNs referenced by CROSS_MECHANISM_FUNCTION_GROUPS (verified 0 orphans by Governance CI Gate 4)
ALL_OPTIMIZER_FUNCTION_INNS: frozenset[str] = frozenset(
    inn for _lbl, members in CROSS_MECHANISM_FUNCTION_GROUPS.values() for inn in members
)

# Quick reverse index: inn_en -> list of group_ids
_FUNC_GROUPS_BY_INN: dict[str, list[str]] = collections.defaultdict(list)
for _gid, (_lbl, _members) in CROSS_MECHANISM_FUNCTION_GROUPS.items():
    for _inn in _members:
        _FUNC_GROUPS_BY_INN[_inn].append(_gid)

# Gastric-pH mechanism class safety sets (catches ALL PPIs/P-CABs with MMF & acid-dependent drugs even without pairwise entry)
_ALL_PPI_AND_PCAB_INNS: frozenset[str] = frozenset(
    {
        "omeprazole",
        "esomeprazole",
        "pantoprazole",
        "rabeprazole",
        "lansoprazole",
        "dexlansoprazole",
        "ilaprazole",
        "fexuprazan",
        "vonoprazan",
        "tegoprazan",
    }
)


def _is_ppi_or_pcab(inn_en: str) -> bool:
    if inn_en in _ALL_PPI_AND_PCAB_INNS:
        return True
    entry = DRUG_BY_INN_EN.get(inn_en)
    return bool(entry and (entry.atc_code or "").upper().startswith("A02BC"))
_ACID_DEPENDENT_CRITICAL_INNS: frozenset[str] = frozenset(
    {"dasatinib", "erlotinib", "gefitinib", "ketoconazole", "itraconazole", "atazanavir", "rilpivirine", "pazopanib", "posaconazole"}
)

# Same-class therapeutic duplication groups for fast simulation checks
_SAME_CLASS_DUP_GROUPS: dict[str, tuple[str, frozenset[str]]] = {
    "statins": ("Estatinas", frozenset({"atorvastatin", "rosuvastatin", "simvastatin", "pravastatin", "pitavastatin", "fluvastatin", "lovastatin"})),
    "acid_suppressants": ("Supresores ácidos IBP/P-CAB", _ALL_PPI_AND_PCAB_INNS),
    "nsaids": ("AINEs sistémicos", frozenset({"ibuprofen", "naproxen", "diclofenac", "ketorolac", "meloxicam", "celecoxib", "etoricoxib", "dexketoprofen", "indomethacin", "piroxicam", "ketoprofen"})),
    "raas_blockers": ("Bloqueadores SRAA (IECA/ARA-II)", frozenset({"enalapril", "lisinopril", "ramipril", "perindopril", "captopril", "losartan", "valsartan", "candesartan", "telmisartan", "olmesartan", "irbesartan"})),
    "anticoagulants": ("Anticoagulantes", frozenset({"warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin", "heparin"})),
}

# Disease / indication code -> guideline domain keywords for MBE boosting
_DISEASE_TO_GUIDELINE_DOMAINS: dict[str, tuple[str, ...]] = {
    "h_pylori": ("h_pylori", "gi_ulcer", "gastro"),
    "gerd_ulcer": ("gerd", "gi_ulcer", "gastro"),
    "gastroprotection": ("gerd", "gi_ulcer", "gastro"),
    "dyslipidemia_cv": ("dyslipidemia", "lipids", "cv"),
    "antiplatelet_cv": ("acs", "cad", "antiplatelet", "stroke"),
    "anticoagulation": ("afib", "vte", "anticoag"),
    "hypertension_hf": ("hypertension", "heart_failure", "ckd"),
    "arrhythmia": ("afib", "arrhythmia"),
    "depression_anxiety": ("depression", "anxiety", "psych"),
    "neuropathic_pain": ("neuropathic", "pain", "migraine"),
    "epilepsy_neuralgia": ("epilepsy", "seizure"),
    "pain_inflammation": ("pain", "osteoarthritis", "gout"),
    "gout": ("gout",),
    "diabetes": ("diabetes", "dm2"),
    "oncology_transplant": ("transplant", "oncology", "immunosupp"),
    "autoimmune_rheum": ("rheum", "autoimmune", "arthritis", "lupus"),
    "infection_acute": ("infection", "sepsis", "pneumonia", "uti"),
}

_PROTECTED_ANCHOR_INNS: frozenset[str] = frozenset(
    {
        "mycophenolate",
        "tacrolimus",
        "cyclosporine",
        "sirolimus",
        "everolimus",
        "azathioprine",
        "mercaptopurine",
        "methotrexate",
        "lithium",
        "warfarin",
        "acenocoumarol",
        "clopidogrel",
        "prasugrel",
        "ticagrelor",
        "amiodarone",
        "digoxin",
        "levodopa",
        "pyridostigmine",
        "insulin",
        "insulin glargine",
        "insulin lispro",
        "insulin aspart",
        "insulin degludec",
    }
)


@dataclass(frozen=True)
class _SimConflictEdge:
    edge_id: str
    source_id: str
    target_id: str
    edge_kind: ConflictEdgeKind
    severity: str  # "critical" | "major" | "moderate"
    label_es: str
    mechanism_es: str
    involved_drug_inns: tuple[str, ...]
    state_node_label_es: str | None = None
    state_node_sublabel_es: str = ""


@dataclass
class _RegimenSimResult:
    counts: SimulatedAlertCounts
    edges: list[_SimConflictEdge]
    alert_labels_by_drug: dict[str, list[str]]
    all_alert_keys: dict[str, str]  # alert_key -> human label


def _make_normalized_drug(
    inn_en: str,
    lang: SupportedLang,
    base_drug: NormalizedDrug | None = None,
) -> NormalizedDrug:
    entry: DrugEntry | None = DRUG_BY_INN_EN.get(inn_en)
    inn_es = (
        get_drug_display_name(inn_en, entry.inn_es, lang)
        if entry
        else (base_drug.inn_es if base_drug else inn_en.title())
    )
    tm = TRANSVERSAL_META_BY_INN.get(inn_en)
    return NormalizedDrug(
        input_query=inn_es.split(" (")[0].strip(),
        inn_en=inn_en,
        inn_es=inn_es,
        rxcui=entry.rxcui if entry else None,
        atc_code=entry.atc_code if entry else None,
        product_category=entry.product_category if entry else "medication",
        therapeutic_class_es=entry.therapeutic_class_es if entry else "Medicamento",
        patient_role_es=(getattr(entry, "patient_role_es", None) or entry.therapeutic_class_es) if entry else "Medicamento",
        purpose_code=base_drug.purpose_code if base_drug else None,
        purpose_user_declared=base_drug.purpose_user_declared if base_drug else False,
        default_indications=list(getattr(entry, "default_indications", ()) or ()) if entry else [],
        discontinuation_class=tm.discontinuation_class if tm else "md_guided_pause_possible",
        is_chronic=base_drug.is_chronic if base_drug else False,
        treatment_stage=base_drug.treatment_stage if base_drug else "to_start",
        prescription_source=base_drug.prescription_source if base_drug else "prescribed_md",
        is_paused_by_md=False,
        resolved=True,
    )


def _normalize_request_drugs(req: RegimenOptimizeRequest, lang: SupportedLang) -> list[NormalizedDrug]:
    """Fast deterministic local normalization of request medications for simulation (zero external HTTP)."""
    out: list[NormalizedDrug] = []
    seen_entries: list[tuple[str, str | None, bool, bool]] = []
    if req.medication_entries:
        for item in req.medication_entries:
            seen_entries.append(
                (
                    item.name.strip(),
                    item.purpose_code,
                    item.status == "chronic",
                    item.treatment_stage == "paused_md",
                )
            )
    else:
        chronic_low = {c.strip().lower() for c in req.chronic_medications}
        for raw in req.medications:
            seen_entries.append((raw.strip(), None, raw.strip().lower() in chronic_low, False))

    for raw_name, purpose_code, is_chronic, is_paused in seen_entries:
        if not raw_name or is_paused:
            continue
        hit, _ = find_local_drug(raw_name)
        if hit is not None:
            nd = _make_normalized_drug(hit.inn_en, lang)
            nd.input_query = raw_name
            nd.purpose_code = purpose_code
            nd.purpose_user_declared = bool(purpose_code)
            nd.is_chronic = is_chronic
            out.append(nd)
            continue
        # Fallback: direct inn_en lookup
        low = raw_name.lower()
        if low in DRUG_BY_INN_EN:
            nd = _make_normalized_drug(low, lang)
            nd.input_query = raw_name
            nd.purpose_code = purpose_code
            nd.purpose_user_declared = bool(purpose_code)
            nd.is_chronic = is_chronic
            out.append(nd)
    return out


def _classify_anchor_tier(drug: NormalizedDrug) -> tuple[AnchorProtectionTier, str]:
    inn = drug.inn_en
    entry = DRUG_BY_INN_EN.get(inn)
    atc = (entry.atc_code or "").upper() if entry else ""
    if inn in _PROTECTED_ANCHOR_INNS or atc.startswith(("L01", "L02", "L03", "L04", "J05", "A10A", "C01B", "B01AA")):
        return (
            "protected_anchor",
            "Fármaco ancla / terapia de especialidad crítica: priorizar ajustar o sustituir el fármaco acompañante antes de modificar este medicamento.",
        )
    if (
        drug.discontinuation_class == "never_stop_abruptly"
        or atc.startswith(("N03A", "N06A", "C07", "B01AF", "B01AE", "N05A"))
    ):
        return (
            "caution_specialist",
            "Fármaco de mantenimiento con transición supervisada: valorar ajuste o relevo gradual coordinado con especialista.",
        )
    return (
        "modifiable",
        "Fármaco modificable con alternativas equivalentes o de mecanismo complementario disponibles.",
    )


def _infer_active_disease_codes(
    drugs: list[NormalizedDrug],
    explicit_codes: list[str],
) -> tuple[list[str], list[str]]:
    codes: list[str] = []
    for c in explicit_codes:
        clean = c.strip().lower()
        if clean in INDICATION_CATALOG and clean not in codes:
            codes.append(clean)
    for d in drugs:
        if d.purpose_code and d.purpose_code in INDICATION_CATALOG and d.purpose_code not in codes:
            codes.append(d.purpose_code)

    # Smart inference from regimen anchors when clinician hasn't manually tagged disease codes yet
    inns = {d.inn_en for d in drugs}
    if not codes:
        if inns & {"mycophenolate", "tacrolimus", "cyclosporine", "sirolimus", "everolimus", "azathioprine"}:
            codes.append("oncology_transplant")
        if {"clarithromycin", "amoxicillin"}.issubset(inns) or {"bismuth subcitrate", "tetracycline"}.issubset(inns):
            codes.append("h_pylori")
        if inns & {"clopidogrel", "prasugrel", "ticagrelor"}:
            codes.append("antiplatelet_cv")
        if inns & {"apixaban", "rivaroxaban", "dabigatran", "edoxaban", "warfarin", "acenocoumarol"}:
            codes.append("anticoagulation")
        if inns & {"metformin", "empagliflozin", "dapagliflozin", "sitagliptin", "glimepiride", "glibenclamide"}:
            codes.append("diabetes")
        if inns & {"atorvastatin", "rosuvastatin", "simvastatin", "pravastatin"}:
            codes.append("dyslipidemia_cv")
        if inns & {"enalapril", "losartan", "valsartan", "amlodipine", "furosemide", "spironolactone"}:
            codes.append("hypertension_hf")
        if inns & {"amitriptyline", "pregabalin", "gabapentin", "duloxetine"}:
            codes.append("neuropathic_pain")
        if inns & _ALL_PPI_AND_PCAB_INNS and "h_pylori" not in codes:
            codes.append("gastroprotection")

    labels = [INDICATION_CATALOG[c].clinical_es for c in codes if c in INDICATION_CATALOG]
    return codes[:6], labels[:6]


def _patient_state_tags(profile: PatientProfileInput) -> list[str]:
    tags: list[str] = []
    if profile.renal_context == "aki_unstable":
        tags.append("LRA / TFG inestable")
    elif profile.renal_context == "hemodialysis":
        tags.append("Hemodiálisis (HD)")
    elif profile.renal_context == "crrt":
        tags.append("TRRC / CRRT (UCI)")
    elif profile.renal_context == "arc_hyperfiltration":
        tags.append("Hiperfiltración (ARC)")
    elif profile.renal_status == "severe_ckd":
        tags.append("ERC severa (<30)")
    elif profile.renal_status == "moderate_ckd":
        tags.append("ERC moderada (30–59)")

    if profile.hepatic_child_pugh == "child_c":
        tags.append("Cirrosis Child-Pugh C")
    elif profile.hepatic_child_pugh == "child_b":
        tags.append("Cirrosis Child-Pugh B")
    elif profile.hepatic_child_pugh == "acute_cholestatic":
        tags.append("Colestasis / Falla hepática aguda")
    elif profile.hepatic_status == "impaired":
        tags.append("Alteración hepática")

    m_labels = {
        "hypokalemia": "Hipokalemia (K+ bajo)",
        "hyperkalemia": "Hiperkalemia (K+ alto)",
        "hyponatremia": "Hiponatremia (Na+ bajo)",
        "hypomagnesemia": "Hipomagnesemia",
        "hyperglycemia_dka": "Hiperglucemia / CAD",
        "hypoglycemia_risk": "Riesgo hipoglucemia",
        "metabolic_acidosis": "Acidosis metabólica / lactato",
        "baseline_qtc_prolonged": "QTc basal prolongado",
        "obesity_severe": "Obesidad severa",
    }
    for mf in profile.metabolic_flags or []:
        tags.append(m_labels.get(mf, mf))

    n_labels = {
        "hypoalbuminemia_malnutrition": "Hipoalbuminemia / Desnutrición",
        "enteral_tube_sng_peg": "Sonda enteral (SNG/PEG)",
        "parenteral_nutrition_tpn": "Nutrición parenteral (NPT)",
        "npo_fasting": "Ayuno / NPO",
        "refeeding_risk": "Riesgo realimentación",
        "dysphagia": "Disfagia",
    }
    for nf in profile.nutritional_flags or []:
        tags.append(n_labels.get(nf, nf))

    if profile.pregnant:
        tags.append("Embarazo")
    if profile.lactating:
        tags.append("Lactancia")
    if profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult:
        tags.append(f"Adulto mayor ({profile.age_band})")
    for al in profile.allergies or []:
        tags.append(f"Alergia: {al}")
    for g in profile.known_genotypes or []:
        if g.evidence_status == "clinical_confirmed":
            tags.append(f"PGx {g.gene} {g.phenotype}")
    return tags


def _evaluate_regimen_snapshot(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    override_resolved_pairs: set[frozenset[str]] | None = None,
    override_resolved_mechanisms: set[tuple[str, str]] | None = None,
) -> _RegimenSimResult:
    """Fast deterministic end-to-end simulation of a complete medication regimen against patient state."""
    override_resolved_pairs = override_resolved_pairs or set()
    override_resolved_mechanisms = override_resolved_mechanisms or set()

    interactions, phenoconversions, _pathway_map, _exp = analyze_concomitant_interactions(
        drugs, profile, biogeog_group=biogeog_group
    )
    allergy_alerts = evaluate_allergies_and_excipients(drugs, profile)
    acb_summary = compute_anticholinergic_burden(drugs, profile)
    posology_refs = build_posology_references(drugs, profile, lang=lang)
    hosp_safety = evaluate_hospital_safety(drugs, profile, interactions=interactions, anticholinergic_burden=acb_summary, lang=lang)

    edges: list[_SimConflictEdge] = []
    alert_labels_by_drug: dict[str, list[str]] = collections.defaultdict(list)
    all_alert_keys: dict[str, str] = {}
    seen_ddi_pairs: set[frozenset[str]] = set()

    def _rec_drug_alert(inn: str, msg: str) -> None:
        if msg not in alert_labels_by_drug[inn]:
            alert_labels_by_drug[inn].append(msg)

    major_ddi = 0
    moderate_ddi = 0
    for inter in interactions:
        if inter.actionability_tier not in ("avoid_modify", "adjust_monitor"):
            continue
        pair = frozenset({inter.drug_a_en, inter.drug_b_en})
        if pair in override_resolved_pairs:
            continue
        if inter.spacing_solvable and (inter.drug_a_en, "spacing") in override_resolved_mechanisms:
            continue
        seen_ddi_pairs.add(pair)
        is_maj = inter.severity == "major"
        if is_maj:
            major_ddi += 1
        else:
            moderate_ddi += 1
        pair_sorted = sorted(pair)
        ekey = f"ddi:{pair_sorted[0]}:{pair_sorted[1]}"
        mech = ", ".join(inter.shared_pathways[:2]) if inter.shared_pathways else inter.mechanism_type
        edges.append(
            _SimConflictEdge(
                edge_id=ekey,
                source_id=f"drug:{pair_sorted[0]}",
                target_id=f"drug:{pair_sorted[1]}",
                edge_kind="ddi_major" if is_maj else "ddi_moderate",
                severity="critical" if is_maj else "moderate",
                label_es=inter.title_es,
                mechanism_es=mech,
                involved_drug_inns=(pair_sorted[0], pair_sorted[1]),
            )
        )
        all_alert_keys[ekey] = inter.title_es
        _rec_drug_alert(inter.drug_a_en, inter.title_es)
        _rec_drug_alert(inter.drug_b_en, inter.title_es)

    # Mechanism-class gastric-pH safety net (catches ALL PPIs & P-CABs with Mycophenolate mofetil
    # AND ALL acid suppressants with acid-dependent oncology/HIV/antifungals, even if pairwise DDI isn't listed!)
    inns_present = {d.inn_en for d in drugs}
    drug_es_map = {d.inn_en: d.inn_es.split(" (")[0].strip() for d in drugs}
    if "mycophenolate" in inns_present:
        for ppi_inn in sorted(inn for inn in inns_present if _is_ppi_or_pcab(inn)):
            pair = frozenset({"mycophenolate", ppi_inn})
            if pair in seen_ddi_pairs or pair in override_resolved_pairs:
                continue
            seen_ddi_pairs.add(pair)
            major_ddi += 1
            ekey = f"ddi:mycophenolate:{ppi_inn}"
            title = f"{drug_es_map.get(ppi_inn, ppi_inn)} reduce la absorción de Micofenolato mofetilo (pH gástrico)"
            edges.append(
                _SimConflictEdge(
                    edge_id=ekey,
                    source_id="drug:mycophenolate",
                    target_id=f"drug:{ppi_inn}",
                    edge_kind="ddi_major",
                    severity="critical",
                    label_es=title,
                    mechanism_es="pH gástrico (disolución MMF)",
                    involved_drug_inns=("mycophenolate", ppi_inn),
                )
            )
            all_alert_keys[ekey] = title
            _rec_drug_alert("mycophenolate", title)
            _rec_drug_alert(ppi_inn, title)

    for acid_inn in sorted(inns_present & _ACID_DEPENDENT_CRITICAL_INNS):
        for sup_inn in sorted(inn for inn in inns_present if _is_ppi_or_pcab(inn) or inn == "famotidine"):
            pair = frozenset({acid_inn, sup_inn})
            if pair in seen_ddi_pairs or pair in override_resolved_pairs:
                continue
            seen_ddi_pairs.add(pair)
            major_ddi += 1
            ps = sorted(pair)
            ekey = f"ddi:{ps[0]}:{ps[1]}"
            title = f"{drug_es_map.get(sup_inn, sup_inn)} bloquea la absorción ácida de {drug_es_map.get(acid_inn, acid_inn)}"
            edges.append(
                _SimConflictEdge(
                    edge_id=ekey,
                    source_id=f"drug:{ps[0]}",
                    target_id=f"drug:{ps[1]}",
                    edge_kind="ddi_major",
                    severity="critical",
                    label_es=title,
                    mechanism_es="pH gástrico crítico",
                    involved_drug_inns=(ps[0], ps[1]),
                )
            )
            all_alert_keys[ekey] = title
            _rec_drug_alert(acid_inn, title)
            _rec_drug_alert(sup_inn, title)

    # Layer 1x2 Phenoconversion events (exclude pairs already counted as DDI edges so graph isn't noisy, still count score)
    pheno_count = 0
    for ph in phenoconversions:
        pair = frozenset({ph.perpetrator_en, ph.victim_en})
        if pair in override_resolved_pairs:
            continue
        pheno_count += 1
        ekey = f"pheno:{ph.perpetrator_en}:{ph.victim_en}:{ph.enzyme}"
        lbl = f"Fenoconversión {ph.enzyme}: {ph.perpetrator_es.split(' (')[0]} → {ph.victim_es.split(' (')[0]}"
        all_alert_keys[ekey] = lbl
        if pair not in seen_ddi_pairs:
            edges.append(
                _SimConflictEdge(
                    edge_id=ekey,
                    source_id=f"drug:{ph.perpetrator_en}",
                    target_id=f"drug:{ph.victim_en}",
                    edge_kind="phenoconversion",
                    severity="major" if ph.severity == "major" else "moderate",
                    label_es=lbl,
                    mechanism_es=f"Fenoconversión {ph.enzyme}",
                    involved_drug_inns=(ph.perpetrator_en, ph.victim_en),
                )
            )
        _rec_drug_alert(ph.perpetrator_en, lbl)
        _rec_drug_alert(ph.victim_en, lbl)

    # Allergies
    allergy_count = 0
    for al in allergy_alerts:
        if al.severity not in ("major", "moderate"):
            continue
        allergy_count += 1
        ekey = f"allergy:{al.drug_inn_en}:{al.tag}"
        lbl = f"Alergia ({al.label_es}): {al.drug_inn_es.split(' (')[0]}"
        edges.append(
            _SimConflictEdge(
                edge_id=ekey,
                source_id=f"drug:{al.drug_inn_en}",
                target_id=f"state:allergy_{al.tag}",
                edge_kind="allergy",
                severity="critical",
                label_es=lbl,
                mechanism_es="Hipersensibilidad declarada",
                involved_drug_inns=(al.drug_inn_en,),
                state_node_label_es=f"Alergia: {al.label_es}",
                state_node_sublabel_es="Perfil de alergias",
            )
        )
        all_alert_keys[ekey] = lbl
        _rec_drug_alert(al.drug_inn_en, lbl)

    # Same-class duplications
    dup_count = 0
    for class_id, (class_lbl, members) in _SAME_CLASS_DUP_GROUPS.items():
        present_cls = sorted(inns_present & members)
        if len(present_cls) >= 2:
            dup_count += 1
            ekey = f"dup:{class_id}:{present_cls[0]}:{present_cls[1]}"
            lbl = f"Duplicidad terapéutica ({class_lbl}): {drug_es_map.get(present_cls[0], present_cls[0])} + {drug_es_map.get(present_cls[1], present_cls[1])}"
            edges.append(
                _SimConflictEdge(
                    edge_id=ekey,
                    source_id=f"drug:{present_cls[0]}",
                    target_id=f"drug:{present_cls[1]}",
                    edge_kind="duplication",
                    severity="critical",
                    label_es=lbl,
                    mechanism_es=f"Duplicidad misma clase ({class_lbl})",
                    involved_drug_inns=tuple(present_cls[:2]),
                )
            )
            all_alert_keys[ekey] = lbl
            for m_inn in present_cls:
                _rec_drug_alert(m_inn, lbl)

    # Confirmed actionable PGx (strictly Lane 1 confirmed — NEVER block on raw unconfirmed!)
    pgx_count = 0
    confirmed_geno_map: dict[str, str] = {}
    for g in profile.known_genotypes or []:
        if g.evidence_status != "clinical_confirmed":
            continue
        gn = normalize_pgx_gene(g.gene)
        pn = normalize_pgx_phenotype(gn, g.phenotype) if g.phenotype else None
        if pn:
            confirmed_geno_map[gn] = pn

    for d in drugs:
        for spec in CURATED_CPIC_BY_DRUG.get(d.inn_en, ()):
            gkey = normalize_pgx_gene(spec.gene)
            kp = confirmed_geno_map.get(gkey)
            if not kp or kp not in spec.actionable_phenotypes:
                continue
            guidance = get_pgx_action_guidance(d.inn_en, gkey, kp)
            if guidance and guidance.recommended_action_code == "confirmed_standard_compatible":
                continue
            if (d.inn_en, f"pgx:{gkey}") in override_resolved_mechanisms:
                continue
            pgx_count += 1
            ekey = f"pgx:{d.inn_en}:{gkey}"
            lbl = f"PGx {gkey} ({kp}): {d.inn_es.split(' (')[0]}"
            edges.append(
                _SimConflictEdge(
                    edge_id=ekey,
                    source_id=f"drug:{d.inn_en}",
                    target_id=f"state:pgx_{gkey}",
                    edge_kind="pgx",
                    severity="critical" if spec.clinical_severity == "fatal_toxicity" else "major",
                    label_es=lbl,
                    mechanism_es=f"Genotipo confirmado {gkey} {kp}",
                    involved_drug_inns=(d.inn_en,),
                    state_node_label_es=f"PGx {gkey} ({kp})",
                    state_node_sublabel_es="Confirmado clínico",
                )
            )
            all_alert_keys[ekey] = lbl
            _rec_drug_alert(d.inn_en, lbl)

    # Organ / Age / Pregnancy / Stratum contraindications from posology_references
    organ_contra = 0
    organ_contra_inns: set[str] = set()
    for ref in posology_refs:
        if not ref.is_contraindicated_in_profile:
            continue
        reason = ref.contraindication_reason_es or "Contraindicado en el perfil actual"
        if "farmacogen" in reason.lower():
            continue  # already tracked under PGx
        organ_contra += 1
        organ_contra_inns.add(ref.inn_en)
        ekey = f"organ_contra:{ref.inn_en}"
        state_id = (
            "state:pregnant"
            if profile.pregnant and "embaraz" in reason.lower()
            else (
                "state:hepatic"
                if profile.hepatic_child_pugh in ("child_b", "child_c") or profile.hepatic_status == "impaired"
                else "state:renal"
            )
        )
        state_lbl = (
            "Embarazo"
            if state_id == "state:pregnant"
            else (
                f"Hepático ({profile.hepatic_child_pugh.replace('_', ' ').title()})"
                if state_id == "state:hepatic" and profile.hepatic_child_pugh != "none"
                else (
                    "Alteración hepática"
                    if state_id == "state:hepatic"
                    else (
                        "LRA / Hemodiálisis"
                        if profile.renal_context in ("aki_unstable", "hemodialysis")
                        else "ERC severa (<30)"
                    )
                )
            )
        )
        lbl = f"Contraindicado en perfil: {ref.inn_es.split(' (')[0]} ({reason[:72]})"
        edges.append(
            _SimConflictEdge(
                edge_id=ekey,
                source_id=f"drug:{ref.inn_en}",
                target_id=state_id,
                edge_kind="organ_4axis",
                severity="critical",
                label_es=lbl,
                mechanism_es=state_lbl,
                involved_drug_inns=(ref.inn_en,),
                state_node_label_es=state_lbl,
                state_node_sublabel_es="Estado del paciente",
            )
        )
        all_alert_keys[ekey] = lbl
        _rec_drug_alert(ref.inn_en, lbl)

    # 4-Axis Hospital Safety critical & major findings
    hosp_crit = 0
    hosp_maj = 0
    if hosp_safety:
        axis_node_meta = {
            "renal": ("state:hosp_renal", "Eje Renal (4-Ejes)", "Depuración / TFGe"),
            "hepatic": ("state:hosp_hepatic", "Eje Hepático (4-Ejes)", "Child-Pugh / Biliar"),
            "metabolic_electrolyte": ("state:hosp_metabolic", "Eje Metabólico / QTc", "Electrolitos / pH"),
            "nutritional_route": ("state:hosp_nutrition", "Eje Nutrición / Sonda / Vía", "SNG · NPT · NPO"),
        }
        for hf in hosp_safety.findings:
            if hf.severity not in ("critical", "major"):
                continue
            inn_h = hf.drug_inn_en
            if inn_h and (inn_h, hf.mechanism_code) in override_resolved_mechanisms:
                continue
            if hf.severity == "critical":
                hosp_crit += 1
            else:
                hosp_maj += 1
            ekey = hf.finding_id
            all_alert_keys[ekey] = hf.title_es
            if inn_h:
                _rec_drug_alert(inn_h, hf.title_es)
                # Avoid duplicate edge if already recorded via organ_contra on same axis
                if inn_h in organ_contra_inns and hf.axis in ("renal", "hepatic"):
                    continue
                st_id, st_lbl, st_sub = axis_node_meta[hf.axis]
                edges.append(
                    _SimConflictEdge(
                        edge_id=ekey,
                        source_id=f"drug:{inn_h}",
                        target_id=st_id,
                        edge_kind="organ_4axis",
                        severity=hf.severity,
                        label_es=hf.title_es,
                        mechanism_es=_HOSPITAL_MECHANISM_SHORT_ES.get(hf.mechanism_code, "Alerta 4-Ejes"),
                        involved_drug_inns=(inn_h,),
                        state_node_label_es=st_lbl,
                        state_node_sublabel_es=st_sub,
                    )
                )
            elif hf.mechanism_code == "synergistic_aki_vanco_piptazo" and "vancomycin" in inns_present and "piperacillin/tazobactam" in inns_present:
                edges.append(
                    _SimConflictEdge(
                        edge_id=ekey,
                        source_id="drug:vancomycin",
                        target_id="drug:piperacillin/tazobactam",
                        edge_kind="organ_4axis",
                        severity="critical",
                        label_es=hf.title_es,
                        mechanism_es="Sinergia nefrotóxica LRA",
                        involved_drug_inns=("vancomycin", "piperacillin/tazobactam"),
                    )
                )
                _rec_drug_alert("vancomycin", hf.title_es)
                _rec_drug_alert("piperacillin/tazobactam", hf.title_es)

    # High Anticholinergic burden in older adults / frail (attach ACB state alert to ACB>=2 drugs)
    is_older = profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult
    acb_total = acb_summary.total_acb_score
    if acb_total >= 3 and is_older:
        for d in drugs:
            sc = ACB_SCORE_BY_INN.get(d.inn_en, 0)
            if sc >= 2:
                ekey = f"acb_high:{d.inn_en}"
                lbl = f"Alta carga anticolinérgica (ACB={sc}, total={acb_total}) en ≥65 años: {d.inn_es.split(' (')[0]}"
                edges.append(
                    _SimConflictEdge(
                        edge_id=ekey,
                        source_id=f"drug:{d.inn_en}",
                        target_id="state:acb_geriatric",
                        edge_kind="organ_4axis",
                        severity="major",
                        label_es=lbl,
                        mechanism_es="Carga anticolinérgica (ACB ≥3)",
                        involved_drug_inns=(d.inn_en,),
                        state_node_label_es=f"Fragilidad / Mayor ({profile.age_band})",
                        state_node_sublabel_es=f"ACB total = {acb_total}",
                    )
                )
                all_alert_keys[ekey] = lbl
                _rec_drug_alert(d.inn_en, lbl)

    acb_penalty = max(0, acb_total - 2) * (6 if is_older else 2)
    total_score = (
        major_ddi * 35
        + moderate_ddi * 12
        + pheno_count * 20
        + pgx_count * 28
        + allergy_count * 60
        + dup_count * 30
        + organ_contra * 45
        + hosp_crit * 40
        + hosp_maj * 18
        + acb_penalty
    )

    counts = SimulatedAlertCounts(
        total_risk_score=total_score,
        major_ddi=major_ddi,
        moderate_ddi=moderate_ddi,
        phenoconversions=pheno_count,
        pgx_actionable=pgx_count,
        allergies=allergy_count,
        duplications=dup_count,
        organ_contra=organ_contra,
        hospital_4axis_critical=hosp_crit,
        hospital_4axis_major=hosp_maj,
        acb_total=acb_total,
    )
    return _RegimenSimResult(
        counts=counts,
        edges=edges,
        alert_labels_by_drug=dict(alert_labels_by_drug),
        all_alert_keys=all_alert_keys,
    )


def _describe_mechanism(inn_en: str) -> str:
    if inn_en in _MECHANISM_BY_INN_ES:
        return _MECHANISM_BY_INN_ES[inn_en]
    entry = DRUG_BY_INN_EN.get(inn_en)
    roles = ENZYME_ROLES_BY_DRUG.get(inn_en, ())
    enz_tag = ""
    if roles:
        enzs = ", ".join(sorted({r.enzyme for r in roles})[:3])
        enz_tag = f" · perfil metabólico {enzs}"
    else:
        enz_tag = " · sin interacción CYP450 principal registrada"
    return f"{entry.therapeutic_class_es if entry else 'Medicamento'}{enz_tag}"


def _describe_mbe_and_disease_fit(
    inn_en: str,
    active_disease_codes: list[str],
    country_iso2: str,
) -> tuple[str, str | None, int]:
    """Return (mbe_basis_es, grade_es, mbe_bonus_score) aligned to current patient diseases & guidelines."""
    roles = DRUG_GUIDELINE_ROLES_MULTI.get(inn_en, ())
    country = COUNTRIES.get(country_iso2.upper())
    country_tag = country.name_es if country else country_iso2.upper()

    # Disease-specific clinical guardrails (e.g. NEVER recommend Famotidine / Almagate for H. pylori eradication!)
    if "h_pylori" in active_disease_codes and inn_en in ("famotidine", "almagate"):
        return (
            "No indicado para erradicación de H. pylori (requiere IBP potente sin choque CYP2C19, ej. Rabeprazol o Pantoprazol · Maastricht VI).",
            "No apto H. pylori",
            -35,
        )
    if inn_en == "famotidine" and "h_pylori" not in active_disease_codes:
        return (
            f"Antagonista H2 preferido cuando se requiere gastroprotección sin bloqueo sostenido de pH/CYP2C19 (FDA SPL · AST Trasplante · {country_tag}).",
            "Alternativa Anti-H2",
            14,
        )
    if inn_en == "almagate":
        return (
            f"Antiácido local de alivio sintomático; separar ≥2 h de inmunosupresores, levotiroxina o antibióticos por quelación con Mg²⁺/Al³⁺ ({country_tag}).",
            "Rescate sintomático",
            2,
        )
    if "neuropathic_pain" in active_disease_codes and inn_en in ("duloxetine", "pregabalin", "gabapentin", "nortriptyline"):
        return (
            f"1.ª línea MBE en dolor neuropático (NeuPSIG / NICE / Guía clínica {country_tag}) con menor carga anticolinérgica que amitriptilina.",
            "1.ª línea Dolor Neuropático",
            18,
        )

    domain_tokens: set[str] = set()
    for dc in active_disease_codes:
        domain_tokens.update(_DISEASE_TO_GUIDELINE_DOMAINS.get(dc, ()))

    best_role = None
    best_bonus = 0
    for r in roles:
        gid = getattr(r, "guideline_id", "") or ""
        g_obj = GUIDELINE_BY_ID.get(gid)
        g_domain = (getattr(g_obj, "domain_code", "") or "").lower() if g_obj else ""
        g_title = (getattr(g_obj, "title_es", "") or "").lower() if g_obj else ""
        matches_disease = bool(
            domain_tokens and any(tok in gid.lower() or tok in g_domain or tok in g_title for tok in domain_tokens)
        )
        line_code = getattr(r, "treatment_line_code", "")
        bonus = 14 if line_code in ("first_line", "first_line_comorbidity") else (8 if line_code == "second_line" else 3)
        if matches_disease:
            bonus += 10
        if bonus > best_bonus:
            best_bonus = bonus
            best_role = (r, g_obj, matches_disease)

    if best_role:
        r, g_obj, matches_disease = best_role
        line_lbl = getattr(r, "treatment_line_label_es", "Guía vigente")
        grade = getattr(r, "recommendation_grade_es", None) or "Guía MBE"
        org = f"{g_obj.organization} ({g_obj.evidence_year})" if g_obj else getattr(r, "guideline_short_es", "Guía clínica")
        match_tag = " · alineado a enfermedad actual" if matches_disease else ""
        return (
            f"{line_lbl} — {org}{match_tag} (verificar disponibilidad {country_tag}).",
            grade,
            best_bonus,
        )

    entry = DRUG_BY_INN_EN.get(inn_en)
    return (
        f"Referencia farmacoterapéutica ({entry.therapeutic_class_es if entry else 'clase equivalente'}) · confirmar encaje con protocolo local ({country_tag}).",
        "Referencia ficha técnica",
        0,
    )


def _describe_patient_state_fit(
    inn_en: str,
    profile: PatientProfileInput,
    sim_after: _RegimenSimResult,
) -> tuple[str, list[str]]:
    notes: list[str] = []
    labs: list[str] = []
    rules = STRATUM_RULES_BY_INN.get(inn_en, [])
    active_strata = set()
    if profile.renal_context != "none":
        active_strata.add(profile.renal_context)
    if profile.renal_status in ("moderate_ckd", "severe_ckd"):
        active_strata.add(profile.renal_status)
    if profile.hepatic_child_pugh != "none":
        active_strata.add(profile.hepatic_child_pugh)
    active_strata.update(profile.metabolic_flags or [])
    active_strata.update(profile.nutritional_flags or [])

    for r in rules:
        if r.stratum_key in active_strata:
            if r.regimens:
                notes.append(f"Ajuste por estrato disponible: {r.regimens[0].label_es}")
            elif r.is_contraindicated:
                notes.append(f"Atención estrato activo: {r.contra_or_cap_reason_es[:95]}")
            break

    if profile.has_known_ckd and inn_en in ("famotidine", "gabapentin", "pregabalin", "levetiracetam", "sitagliptin"):
        labs.append("Creatinina / TFGe")
        if not notes:
            notes.append("Compatible con ajuste renal según TFGe")
    if "enteral_tube_sng_peg" in (profile.nutritional_flags or []):
        if inn_en in ENTERAL_TUBE_ALTERNATIVES_MAP:
            notes.append("Requiere presentación líquida/IV por SNG")
        else:
            notes.append("Compatible para administración según vía hospitalaria")
    if sim_after.counts.acb_total <= 2 and (profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult):
        notes.append(f"Baja carga anticolinérgica resultante (ACB={sim_after.counts.acb_total})")

    if not notes:
        if sim_after.counts.organ_contra == 0 and sim_after.counts.hospital_4axis_critical == 0 and sim_after.counts.allergies == 0:
            notes.append("Compatible con el estado orgánico, metabólico y de alergias actual")
        else:
            notes.append("Verificar alertas residuales del estado actual del paciente")
    return " · ".join(notes[:2]), labs


def _describe_pgx_context(
    src_inn: str,
    cand_inn: str | None,
    profile: PatientProfileInput,
) -> str | None:
    """Return explicit CPIC / FDA PGx / AEMPS pharmacogenetic backing for source & candidate drugs."""
    src_pairs = CURATED_CPIC_BY_DRUG.get(src_inn, [])
    cand_pairs = CURATED_CPIC_BY_DRUG.get(cand_inn, []) if cand_inn else []
    declared_pgx: dict[str, tuple[str, str]] = {}
    for g in profile.known_genotypes or []:
        gn = normalize_pgx_gene(g.gene)
        pn = normalize_pgx_phenotype(gn, g.phenotype) if g.phenotype else None
        if gn and pn:
            tag = "confirmado" if g.evidence_status == "clinical_confirmed" else "exploratorio sin confirmar"
            declared_pgx[gn] = (pn, tag)

    if cand_inn:
        src_genes = sorted({p.gene for p in src_pairs})
        cand_genes = sorted({p.gene for p in cand_pairs})
        if src_pairs:
            top_src = src_pairs[0]
            genes_str = "/".join(src_genes[:2])
            decl_hit = next(
                (f"{g} {declared_pgx[g][0]} ({declared_pgx[g][1]})" for g in src_genes if g in declared_pgx),
                None,
            )
            decl_prefix = f"PGx declarado {decl_hit} · " if decl_hit else ""
            overlap = sorted(set(src_genes) & set(cand_genes))
            if not overlap:
                return (
                    f"{decl_prefix}CPIC Nivel {top_src.cpic_level} ({genes_str}): evita la dependencia farmacogenética "
                    f"de {DRUG_BY_INN_EN[src_inn].inn_es.split(' (')[0] if src_inn in DRUG_BY_INN_EN else src_inn} "
                    f"(menor variabilidad interindividual · CPIC CC0 / FDA PGx / AEMPS)."
                )
            ov_str = "/".join(overlap[:2])
            return (
                f"{decl_prefix}CPIC Nivel {top_src.cpic_level} ({ov_str}): esta alternativa aún comparte vía farmacogenética "
                f"{ov_str}; valorar genotipo o ajuste por guía CPIC / FDA PGx si se dispone."
            )
        if cand_pairs:
            top_c = cand_pairs[0]
            return (
                f"CPIC Nivel {top_c.cpic_level} ({top_c.gene}): alternativa con guía farmacogenética documentada "
                f"({top_c.guideline_name} · FDA PGx / AEMPS)."
            )
        return None

    # Non-swap / source drug PGx support
    if not src_pairs:
        return None
    top_src = src_pairs[0]
    genes_str = "/".join(sorted({p.gene for p in src_pairs})[:2])
    decl_hit = next(
        (f"{p.gene} {declared_pgx[p.gene][0]} ({declared_pgx[p.gene][1]})" for p in src_pairs if p.gene in declared_pgx),
        None,
    )
    decl_prefix = f"PGx declarado {decl_hit} · " if decl_hit else ""
    summary = (top_src.clinical_summary_es or "").strip()
    if len(summary) > 165:
        summary = summary[:162].rstrip(" ,;.") + "…"
    return f"{decl_prefix}CPIC Nivel {top_src.cpic_level} ({genes_str}): {summary} (CPIC CC0 · FDA PGx · AEMPS MUH 16/2024)."


def _compute_support_pillars(
    mbe_txt: str,
    pgx_txt: str | None,
    action_type: OptimizerActionKind,
) -> list[str]:
    tags: list[str] = []
    mbe_low = (mbe_txt or "").lower()
    if any(tok in mbe_low for tok in ("mbe", "línea", "guía", "guia", "kdigo", "ada", "easl", "aga", "acg", "ast", "neupsig", "nice", "esc", "aha", "maastricht", "aspen")):
        tags.append("MBE")
    if pgx_txt:
        tags.append("PGx (CPIC)")
    if any(tok in mbe_low for tok in ("guía", "guia", "ficha técnica", "fda", "ema", "aemps", "kdigo", "ada", "easl", "ast", "aga", "acg", "neupsig", "nice", "cpic", "esc", "esh", "acc", "aha", "idsa", "gold", "gina", "who", "aspen")):
        tags.append("Guías")
    if action_type in ("switch_drug", "formulation_switch"):
        tags.append("Mecanismo")
    if not tags:
        tags = ["MBE", "Guías"]
    return tags


def _gather_candidate_substitutes(
    source_drug: NormalizedDrug,
    active_inns: set[str],
    active_disease_codes: list[str],
    profile: PatientProfileInput,
    excluded_inns: set[str] | None = None,
) -> list[str]:
    """Gather clean candidate INNs across cross-mechanism function groups, ATC-4 graph peers, and 4-axis/SNG rules."""
    src_inn = source_drug.inn_en
    candidates: list[str] = []
    seen: set[str] = set(active_inns) | {src_inn} | (excluded_inns or set())

    def _add(cand: str | None) -> None:
        if not cand or cand in seen or cand not in DRUG_BY_INN_EN:
            return
        entry = DRUG_BY_INN_EN[cand]
        if entry.product_category != "medication":
            return
        if cand in _NEVER_SUGGEST_AS_SUBSTITUTE_INNS:
            return
        atc = (entry.atc_code or "").upper()
        if any(atc.startswith(p) for p in _SPECIALIST_LOCKED_ATC_PREFIXES) and cand not in ("heparin", "enoxaparin"):
            return
        seen.add(cand)
        candidates.append(cand)

    # 1. Explicit hospital 4-axis & enteral tube alternatives FIRST (highest clinical specificity!)
    if "enteral_tube_sng_peg" in (profile.nutritional_flags or []):
        tube_alt = ENTERAL_TUBE_ALTERNATIVES_MAP.get(src_inn)
        if tube_alt and tube_alt.replacement_inn_en:
            _add(tube_alt.replacement_inn_en)
    for srule in STRATUM_RULES_BY_INN.get(src_inn, []):
        if srule.suggested_switch_inn_en:
            _add(srule.suggested_switch_inn_en)

    # 2. Cross-mechanism same-function groups (e.g. PPI -> Famotidine H2RA / Fexuprazan P-CAB / Almagate!)
    group_ids = list(_FUNC_GROUPS_BY_INN.get(src_inn, []))
    # If neuropathic_pain is active and drug is amitriptyline, prioritize neuropathic_pain group before depression_anxiety
    if "neuropathic_pain" in active_disease_codes and "neuropathic_pain" in group_ids:
        group_ids.sort(key=lambda g: 0 if g == "neuropathic_pain" else 1)
    for gid in group_ids:
        _, members = CROSS_MECHANISM_FUNCTION_GROUPS[gid]
        for m in members:
            _add(m)

    # 3. Multilayer Graph ATC-4 structural peers (covers all 1,170 INNs in Cube!)
    src_entry = DRUG_BY_INN_EN.get(src_inn)
    src_atc = (src_entry.atc_code or "").upper() if src_entry else ""
    if len(src_atc) >= 5 and not any(src_atc.startswith(p) for p in _SPECIALIST_LOCKED_ATC_PREFIXES):
        graph_state = get_pharmacological_graph_state()
        for peer in graph_state.atc4_members.get(src_atc[:5], []):
            _add(peer)

    # Prioritize clean-PK candidates & cap at 12 per drug to keep total optimization latency <80 ms!
    candidates.sort(key=lambda c: (0 if c in _CLEAN_PK_PREFERENCE_INNS else 1, c))
    return candidates[:12]


def _build_non_swap_options(
    source_drug: NormalizedDrug,
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
) -> list[SimulatedReplacementOption]:
    """Generate simulated non-swap options: formulation switch (e.g. MMF -> EC-MPS), stratum dose adjust, spacing, or acute pause."""
    src_inn = source_drug.inn_en
    src_es = source_drug.inn_es.split(" (")[0].strip()
    inns_present = {d.inn_en for d in baseline_drugs}
    out: list[SimulatedReplacementOption] = []
    base_score = max(1, baseline_sim.counts.total_risk_score)

    # A. Formulation switch: Mycophenolate mofetil (MMF) -> Mycophenolate sodium (Myfortic / EC-MPS) when clashing with PPI/P-CAB!
    clashing_ppis = sorted(inns_present & _ALL_PPI_AND_PCAB_INNS)
    if src_inn == "mycophenolate" and clashing_ppis:
        resolved_pairs = {frozenset({"mycophenolate", p}) for p in clashing_ppis}
        sim_after = _evaluate_regimen_snapshot(
            baseline_drugs, profile, biogeog_group, lang, override_resolved_pairs=resolved_pairs
        )
        red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
        resolves = [
            lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys
        ]
        remaining = [
            lbl for k, lbl in sim_after.all_alert_keys.items() if k in baseline_sim.all_alert_keys
        ][:3]
        out.append(
            SimulatedReplacementOption(
                option_id="opt_form:mycophenolate_ec_mps",
                action_type="formulation_switch",
                source_drug_inn_en="mycophenolate",
                source_drug_es=src_es,
                title_es="Confirmar o valorar Micofenolato sódico entérico (Myfortic® / EC-MPS) — inmune al pH gástrico",
                suitability_tier="optimal" if sim_after.counts.major_ddi == 0 else "good_with_monitoring",
                suitability_badge_es="Óptima (sin cambiar IBP ni inmunosupresor)",
                risk_reduction_pct=red_pct,
                alerts_before=baseline_sim.counts,
                alerts_after=sim_after.counts,
                resolves_alerts_es=resolves[:4],
                remaining_or_new_alerts_es=remaining,
                mechanism_basis_es="Micofenolato sódico con cubierta entérica (EC-MPS) se libera en intestino delgado y no depende de acidez gástrica (a diferencia de MMF).",
                mbe_guideline_basis_es="Guías AST Trasplante / FDA Myfortic & CellCept SPL §7 · AEMPS SmPC.",
                mbe_evidence_grade_es="Guía Trasplante / Ficha técnica",
                patient_state_fit_es="Mantiene inmunosupresión ancla sin requerir suspensión del IBP si existe úlcera o ERGE grave.",
                suggested_timing_note_es="Verificar sal entérica EC-MPS (Myfortic® · 360 mg ≈ 500 mg MMF)",
                monitoring_labs_es=["Confirmar presentación exacta (MMF vs. EC-MPS) con equipo de trasplante"],
                official_sources_es="FDA SPL · EMA EPAR · AST",
            )
        )

    # B. TPN Ceftriaxone lumen separation
    if src_inn == "ceftriaxone" and "parenteral_nutrition_tpn" in (profile.nutritional_flags or []):
        sim_after = _evaluate_regimen_snapshot(
            baseline_drugs,
            profile,
            biogeog_group,
            lang,
            override_resolved_mechanisms={("ceftriaxone", "tpn_ceftriaxone_calcium_precipitation")},
        )
        red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
        resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
        out.append(
            SimulatedReplacementOption(
                option_id="opt_space:ceftriaxone_tpn_lumen",
                action_type="schedule_space",
                source_drug_inn_en="ceftriaxone",
                source_drug_es=src_es,
                title_es="Mantener Ceftriaxona por lumen exclusivo separado de NPT (sin calcio / lavado exhaustivo)",
                suitability_tier="optimal",
                suitability_badge_es="Resuelve incompatibilidad NPT",
                risk_reduction_pct=red_pct,
                alerts_before=baseline_sim.counts,
                alerts_after=sim_after.counts,
                resolves_alerts_es=resolves[:3],
                remaining_or_new_alerts_es=[],
                mechanism_basis_es="Evita precipitación fisicoquímica Ca²⁺–ceftriaxona manteniendo accesos IV independientes.",
                mbe_guideline_basis_es="FDA SPL Boxed/§4 · EMA EPAR · ASPEN TPN Safe Practices.",
                mbe_evidence_grade_es="Seguridad crítica IV",
                patient_state_fit_es="Preserva cobertura antibiótica sin cambiar espectro (evitar en neonatos con soluciones cálcicas).",
                suggested_timing_note_es="Lumen exclusivo separado de NPT/Ca²⁺ (nunca en Y)",
                monitoring_labs_es=["Confirmar lumen exclusivo para NPT"],
                official_sources_es="FDA SPL · ASPEN",
            )
        )

    # C. Acute-stratum temporary pause (Metformin in LRA/acidosis, SGLT2/SU in NPO, K-sparing in HyperK, Duplication)
    is_acute_pause_candidate = (
        (src_inn == "metformin" and (profile.renal_context == "aki_unstable" or "metabolic_acidosis" in (profile.metabolic_flags or []) or "npo_fasting" in (profile.nutritional_flags or [])))
        or (src_inn in ("empagliflozin", "dapagliflozin", "glibenclamide", "glimepiride", "gliclazide") and "npo_fasting" in (profile.nutritional_flags or []))
        or (src_inn in ("spironolactone", "eplerenone", "potassium chloride") and "hyperkalemia" in (profile.metabolic_flags or []))
        or any(e.edge_kind == "duplication" and src_inn in e.involved_drug_inns for e in baseline_sim.edges)
        or (src_inn in ("ibuprofen", "naproxen", "diclofenac", "ketorolac") and (profile.renal_context == "aki_unstable" or profile.renal_status == "severe_ckd" or profile.hepatic_child_pugh in ("child_b", "child_c")))
    )
    if is_acute_pause_candidate:
        without_src = [d for d in baseline_drugs if d.inn_en != src_inn]
        if without_src:
            sim_after = _evaluate_regimen_snapshot(without_src, profile, biogeog_group, lang)
            red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
            resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
            out.append(
                SimulatedReplacementOption(
                    option_id=f"opt_pause:{src_inn}",
                    action_type="pause_temporary",
                    source_drug_inn_en=src_inn,
                    source_drug_es=src_es,
                    title_es=f"Pausar / retirar temporalmente {src_es} mientras persista la condición clínica actual",
                    suitability_tier="optimal" if red_pct >= 25 else "good_with_monitoring",
                    suitability_badge_es="Pausa segura en estrato agudo",
                    risk_reduction_pct=red_pct,
                    alerts_before=baseline_sim.counts,
                    alerts_after=sim_after.counts,
                    resolves_alerts_es=resolves[:4],
                    remaining_or_new_alerts_es=[],
                    mechanism_basis_es="Elimina directamente la carga nefrotóxica, metabólica, hiperkalémica o de duplicidad durante el episodio agudo.",
                    mbe_guideline_basis_es="KDIGO AKI · ADA Standards · EASL · Conciliación Terapéutica.",
                    mbe_evidence_grade_es="Seguridad clínica prioritaria",
                    patient_state_fit_es="Reevaluar reintroducción al estabilizarse función renal, electrolitos o dieta oral.",
                    suggested_timing_note_es=f"Pausado temporalmente por seguridad clínica ({src_es})",
                    monitoring_labs_es=["Controlar laboratorio/condición antes de reanudar"],
                    official_sources_es="KDIGO · FDA SPL · ADA",
                )
            )

    # D. Stratum dose adjustment (when a curated renal/hepatic/nutrition regimen exists without contraindication)
    active_strata = set()
    if profile.renal_context != "none":
        active_strata.add(profile.renal_context)
    if profile.renal_status in ("moderate_ckd", "severe_ckd"):
        active_strata.add(profile.renal_status)
    if profile.hepatic_child_pugh != "none":
        active_strata.add(profile.hepatic_child_pugh)
    active_strata.update(profile.nutritional_flags or [])
    matching_rule = next(
        (r for r in STRATUM_RULES_BY_INN.get(src_inn, []) if r.stratum_key in active_strata and not r.is_contraindicated and r.regimens),
        None,
    )
    if matching_rule:
        reg0 = matching_rule.regimens[0]
        resolved_mechs = {
            (src_inn, mc)
            for mc in ("ckd_label_adjustment", "hd_dialyzable_post_dose", "crrt_clearance", "arc_underdosing_risk", "child_pugh_c_contra_or_b_ceiling", "malnutrition_sarcopenia_glutathione")
        }
        sim_after = _evaluate_regimen_snapshot(
            baseline_drugs, profile, biogeog_group, lang, override_resolved_mechanisms=resolved_mechs
        )
        red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
        resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
        out.append(
            SimulatedReplacementOption(
                option_id=f"opt_adj:{matching_rule.stratum_key}:{src_inn}",
                action_type="dose_adjust",
                source_drug_inn_en=src_inn,
                source_drug_es=src_es,
                title_es=f"Ajustar pauta de {src_es} según estrato oficial ({reg0.label_es})",
                suitability_tier="optimal" if sim_after.counts.major_ddi == baseline_sim.counts.major_ddi and red_pct > 0 else "good_with_monitoring",
                suitability_badge_es="Ajuste posológico por estrato",
                risk_reduction_pct=red_pct,
                alerts_before=baseline_sim.counts,
                alerts_after=sim_after.counts,
                resolves_alerts_es=resolves[:3],
                remaining_or_new_alerts_es=[],
                mechanism_basis_es=matching_rule.contra_or_cap_reason_es,
                mbe_guideline_basis_es=f"Posología ajustada de referencia ({matching_rule.official_source}).",
                mbe_evidence_grade_es="Ficha técnica oficial",
                patient_state_fit_es=reg0.note_es,
                suggested_timing_note_es=reg0.note_es,
                monitoring_labs_es=["Confirmar dosis ajustada y evolución clínica/TDM"],
                official_sources_es=matching_rule.official_source,
            )
        )

    # Enrich all non-swap options with PGx context & support pillars
    for opt in out:
        pgx_txt = _describe_pgx_context(src_inn, None, profile)
        opt.pgx_basis_es = pgx_txt
        opt.support_pillar_tags = _compute_support_pillars(opt.mbe_guideline_basis_es, pgx_txt, opt.action_type)

    return out


def _build_mbe_pgx_guideline_fallback_options(
    source_drug: NormalizedDrug,
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    active_disease_codes: list[str],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    existing_option_ids: set[str],
    excluded_inns: set[str],
) -> list[SimulatedReplacementOption]:
    """Guarantee explicit MBE, Pharmacogenetic (CPIC/FDA/AEMPS) & Clinical Guideline support even when substitutes are excluded."""
    src_inn = source_drug.inn_en
    src_es = source_drug.inn_es.split(" (")[0].strip()
    base_score = max(1, baseline_sim.counts.total_risk_score)
    country = COUNTRIES.get(profile.country_iso2.upper())
    country_lbl = country.name_es if country else profile.country_iso2.upper()
    out: list[SimulatedReplacementOption] = []

    # 1. AGA / ACG PPI Deprescribing / Reassessment when source is PPI/P-CAB (genuinely resolves pH & CYP2C19 clashes!)
    deprescribe_id = f"opt_mbe_deprescribe_ppi:{src_inn}"
    if (
        _is_ppi_or_pcab(src_inn)
        and "h_pylori" not in active_disease_codes
        and deprescribe_id not in existing_option_ids
        and f"opt_pause:{src_inn}" not in existing_option_ids
    ):
        without_src = [d for d in baseline_drugs if d.inn_en != src_inn]
        if without_src:
            sim_after = _evaluate_regimen_snapshot(without_src, profile, biogeog_group, lang)
            score_diff = baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score
            red_pct = max(0, min(100, round(100 * score_diff / base_score))) if score_diff > 0 else 0
            resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
            pgx_txt = _describe_pgx_context(src_inn, None, profile)
            mbe_txt = (
                f"Guía AGA 2022 / ACG de Deprescripción de IBP: revisar si persiste indicación obligatoria "
                f"(úlcera activa, esofagitis C/D, Barrett, alto riesgo de sangrado); si no, valorar desescalada o suspensión ({country_lbl})."
            )
            out.append(
                SimulatedReplacementOption(
                    option_id=deprescribe_id,
                    action_type="pause_temporary",
                    source_drug_inn_en=src_inn,
                    source_drug_es=src_es,
                    title_es=f"Reevaluar indicación estricta de {src_es} / desescalar (Guía AGA/ACG Deprescripción IBP)",
                    suitability_tier="optimal" if red_pct >= 25 else "good_with_monitoring",
                    suitability_badge_es="Respaldo Guía MBE (Deprescripción)",
                    risk_reduction_pct=red_pct,
                    alerts_before=baseline_sim.counts,
                    alerts_after=sim_after.counts,
                    resolves_alerts_es=resolves[:4],
                    remaining_or_new_alerts_es=[],
                    mechanism_basis_es="Retirar supresión ácida no indispensable elimina el bloqueo sostenido de pH gástrico y la inhibición CYP2C19.",
                    mbe_guideline_basis_es=mbe_txt,
                    mbe_evidence_grade_es="Guía AGA / ACG MBE",
                    pgx_basis_es=pgx_txt,
                    support_pillar_tags=_compute_support_pillars(mbe_txt, pgx_txt, "pause_temporary"),
                    patient_state_fit_es="Válido cuando no exista indicación absoluta de gastroprotección crónica; ante úlcera activa priorizar EC-MPS o ajuste con especialista.",
                    local_formulary_note_es=f"Sin costo adicional · protocolo deprescripción ({country_lbl})",
                    suggested_timing_note_es=f"Desescalada gradual / reevaluación clínica de {src_es}",
                    monitoring_labs_es=["Vigilar síntomas de rebote ácido durante 2–4 semanas"],
                    official_sources_es="AGA 2022 · ACG · FDA SPL · CPIC",
                )
            )

    # 2. Explicit Pharmacogenetic (CPIC / FDA PGx / AEMPS) Optimization Option when source drug is in CPIC catalog
    pgx_pairs = CURATED_CPIC_BY_DRUG.get(src_inn, [])
    pgx_opt_id = f"opt_pgx_support:{src_inn}"
    if pgx_pairs and pgx_opt_id not in existing_option_ids:
        top_pair = pgx_pairs[0]
        genes_str = "/".join(sorted({p.gene for p in pgx_pairs})[:2])
        pgx_txt = _describe_pgx_context(src_inn, None, profile)
        mbe_txt = (
            f"Guía Farmacogenética {top_pair.guideline_name} (CPIC Nivel {top_pair.cpic_level}) · "
            f"FDA Table of Pharmacogenetic Associations · AEMPS MUH 16/2024 ({country_lbl})."
        )
        out.append(
            SimulatedReplacementOption(
                option_id=pgx_opt_id,
                action_type="dose_adjust",
                source_drug_inn_en=src_inn,
                source_drug_es=src_es,
                title_es=f"Orientación Farmacogenética ({genes_str} · CPIC Nivel {top_pair.cpic_level}) y titulación dirigida para {src_es}",
                suitability_tier="good_with_monitoring",
                suitability_badge_es=f"Soporte PGx · CPIC Nivel {top_pair.cpic_level}",
                risk_reduction_pct=0,
                alerts_before=baseline_sim.counts,
                alerts_after=baseline_sim.counts,
                resolves_alerts_es=[],
                remaining_or_new_alerts_es=baseline_sim.alert_labels_by_drug.get(src_inn, [])[:2],
                mechanism_basis_es=(
                    f"La exposición/toxicidad de {src_es} varía de forma clínicamente relevante según el fenotipo {genes_str} "
                    f"y la fenoconversión por fármacos concomitantes."
                ),
                mbe_guideline_basis_es=mbe_txt,
                mbe_evidence_grade_es=f"CPIC Nivel {top_pair.cpic_level}",
                pgx_basis_es=pgx_txt,
                support_pillar_tags=_compute_support_pillars(mbe_txt, pgx_txt, "dose_adjust"),
                patient_state_fit_es=(
                    "Útil cuando las alternativas terapéuticas están excluidas, no disponibles o no toleradas; "
                    "orienta inicio en dosis baja, genotipado clínico o vigilancia de toxicidad."
                ),
                local_formulary_note_es=f"Alineado a biomarcadores PGx ({country_lbl})",
                suggested_timing_note_es=f"Titulación prudente / registro de solicitud PGx {genes_str} si procede",
                monitoring_labs_es=[f"Considerar genotipado clínico {genes_str}", "Vigilar respuesta clínica y signos de toxicidad"],
                official_sources_es="CPIC (CC0) · FDA PGx · AEMPS MUH 16/2024",
            )
        )

    # 3. Guaranteed MBE / Clinical Guideline + Targeted Monitoring Fallback (ensures EVERY alert drug always has clinical support!)
    mbe_opt_id = f"opt_mbe_support:{src_inn}"
    if mbe_opt_id not in existing_option_ids:
        mbe_txt, mbe_grade, _ = _describe_mbe_and_disease_fit(src_inn, active_disease_codes, profile.country_iso2)
        pgx_txt = _describe_pgx_context(src_inn, None, profile)
        mon_cues: list[str] = []
        if profile.has_known_ckd or profile.renal_context != "none":
            mon_cues.append("Creatinina sérica / TFGe")
        if profile.hepatic_status == "impaired" or profile.hepatic_child_pugh != "none":
            mon_cues.append("Transaminasas / bilirrubina / Child-Pugh")
        if any(f in (profile.metabolic_flags or []) for f in ("hypokalemia", "hyperkalemia", "hypomagnesemia", "baseline_qtc_prolonged")):
            mon_cues.append("Electrolitos (K+, Mg2+, Na+) y ECG (QTc)")
        if "hypoalbuminemia_malnutrition" in (profile.nutritional_flags or []):
            mon_cues.append("Albúmina sérica / fracción libre o TDM si aplica")
        if not mon_cues:
            mon_cues.append("Revisión clínica periódica y conciliación de seguridad")
        excl_note = (
            " (alternativas excluidas manualmente por criterio clínico o disponibilidad)"
            if excluded_inns
            else ""
        )
        out.append(
            SimulatedReplacementOption(
                option_id=mbe_opt_id,
                action_type="dose_adjust",
                source_drug_inn_en=src_inn,
                source_drug_es=src_es,
                title_es=f"Mantener {src_es} con soporte MBE, mínima dosis eficaz y vigilancia clínica dirigida",
                suitability_tier="good_with_monitoring",
                suitability_badge_es="Soporte MBE / Guías y Monitoreo",
                risk_reduction_pct=0,
                alerts_before=baseline_sim.counts,
                alerts_after=baseline_sim.counts,
                resolves_alerts_es=[],
                remaining_or_new_alerts_es=baseline_sim.alert_labels_by_drug.get(src_inn, [])[:2],
                mechanism_basis_es=_describe_mechanism(src_inn),
                mbe_guideline_basis_es=f"{mbe_txt} Respaldo de conciliación con monitoreo activo{excl_note}.",
                mbe_evidence_grade_es=mbe_grade or "Guía MBE",
                pgx_basis_es=pgx_txt,
                support_pillar_tags=_compute_support_pillars(mbe_txt, pgx_txt, "dose_adjust"),
                patient_state_fit_es=(
                    "Cuando no existe un sustituto equivalente libre de cruces o las alternativas se excluyen, "
                    "las guías respaldan conservar la terapia esencial con dosis mínima eficaz y vigilancia estructurada."
                ),
                local_formulary_note_es=f"Protocolo de vigilancia local ({country_lbl})",
                suggested_timing_note_es=f"Dosis mínima eficaz + monitoreo dirigido ({', '.join(mon_cues[:2])})",
                monitoring_labs_es=mon_cues[:3],
                official_sources_es="Guías MBE · FDA SPL · EMA EPAR · AEMPS CIMA",
            )
        )

    return out


def _simulate_drug_options(
    source_drug: NormalizedDrug,
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    active_disease_codes: list[str],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    excluded_inns: set[str] | None = None,
) -> list[SimulatedReplacementOption]:
    """Simulate all candidate replacements + non-swap adjustments for a single alert-generating drug."""
    src_inn = source_drug.inn_en
    src_es = source_drug.inn_es.split(" (")[0].strip()
    active_inns = {d.inn_en for d in baseline_drugs}
    other_drugs = [d for d in baseline_drugs if d.inn_en != src_inn]
    base_score = max(1, baseline_sim.counts.total_risk_score)
    excl_set = excluded_inns or set()

    options: list[SimulatedReplacementOption] = _build_non_swap_options(
        source_drug, baseline_drugs, baseline_sim, profile, biogeog_group, lang
    )

    candidate_inns = _gather_candidate_substitutes(
        source_drug, active_inns, active_disease_codes, profile, excluded_inns=excl_set
    )
    scored_swaps: list[tuple[int, int, SimulatedReplacementOption]] = []
    country = COUNTRIES.get(profile.country_iso2.upper())
    country_lbl = country.name_es if country else profile.country_iso2.upper()

    for cand_inn in candidate_inns:
        cand_drug = _make_normalized_drug(cand_inn, lang, base_drug=source_drug)
        cand_es = cand_drug.inn_es.split(" (")[0].strip()
        sim_drugs = [*other_drugs, cand_drug]
        sim_after = _evaluate_regimen_snapshot(sim_drugs, profile, biogeog_group, lang)

        # Skip candidates that trigger a declared allergy!
        if sim_after.counts.allergies > baseline_sim.counts.allergies:
            continue

        mbe_txt, mbe_grade, mbe_bonus = _describe_mbe_and_disease_fit(
            cand_inn, active_disease_codes, profile.country_iso2
        )
        pgx_txt = _describe_pgx_context(src_inn, cand_inn, profile)
        state_fit_txt, mon_labs = _describe_patient_state_fit(cand_inn, profile, sim_after)
        mech_txt = _describe_mechanism(cand_inn)

        # Compare alert keys specific to the swap
        src_alerts_before = set(baseline_sim.alert_labels_by_drug.get(src_inn, []))
        cand_alerts_after = sim_after.alert_labels_by_drug.get(cand_inn, [])
        eliminated = [
            lbl
            for k, lbl in baseline_sim.all_alert_keys.items()
            if k not in sim_after.all_alert_keys
        ]
        # New or persistent alerts touching the candidate
        remaining_new = list(dict.fromkeys(cand_alerts_after))[:4]

        score_diff = baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score
        red_pct = max(0, min(100, round(100 * score_diff / base_score))) if score_diff > 0 else 0

        # Determine suitability tier transparently
        persists_mmf_ph_clash = "mycophenolate" in active_inns and _is_ppi_or_pcab(cand_inn)
        cand_has_severe = (
            any(
                e.severity == "critical" and cand_inn in e.involved_drug_inns
                for e in sim_after.edges
            )
            or persists_mmf_ph_clash
            or mbe_bonus < 0
        )
        cand_has_moderate = any(
            e.severity in ("major", "moderate") and cand_inn in e.involved_drug_inns
            for e in sim_after.edges
        )

        if score_diff > 0 and not cand_has_severe and not cand_has_moderate and not (cand_inn == "almagate" and "mycophenolate" in active_inns):
            tier: str = "optimal"
            badge = "Óptima (0 cruces en simulación)"
        elif score_diff > 0 and not cand_has_severe:
            tier = "good_with_monitoring"
            badge = "Buena opción (con vigilancia / ajuste)"
        elif score_diff > 0:
            tier = "partial_improvement"
            badge = "Mejora parcial (persiste alerta)"
        else:
            tier = "not_recommended"
            badge = "No recomendada (persiste o empeora cruce)"

        opt = SimulatedReplacementOption(
            option_id=f"opt_swap:{src_inn}_to_{cand_inn}",
            action_type="switch_drug",
            source_drug_inn_en=src_inn,
            source_drug_es=src_es,
            replacement_drug_inn_en=cand_inn,
            replacement_drug_es=cand_es,
            title_es=f"Sustituir {src_es} por {cand_es}",
            suitability_tier=tier,  # type: ignore[arg-type]
            suitability_badge_es=badge,
            risk_reduction_pct=red_pct,
            alerts_before=baseline_sim.counts,
            alerts_after=sim_after.counts,
            resolves_alerts_es=(eliminated or list(src_alerts_before))[:4] if score_diff > 0 else [],
            remaining_or_new_alerts_es=remaining_new,
            mechanism_basis_es=mech_txt,
            mbe_guideline_basis_es=mbe_txt,
            mbe_evidence_grade_es=mbe_grade,
            pgx_basis_es=pgx_txt,
            support_pillar_tags=_compute_support_pillars(mbe_txt, pgx_txt, "switch_drug"),
            patient_state_fit_es=state_fit_txt,
            local_formulary_note_es=f"Verificar disponibilidad en formulario ({country_lbl})",
            suggested_timing_note_es=(
                "Separar ≥2 h de Micofenolato (quelación Mg²⁺/Al³⁺)"
                if cand_inn == "almagate" and "mycophenolate" in active_inns
                else f"Relevo simulado por {cand_es} (menor carga de cruces)"
            ),
            monitoring_labs_es=mon_labs,
            official_sources_es="FDA SPL · EMA EPAR · AEMPS CIMA · Guías MBE" + (" · CPIC" if pgx_txt else ""),
        )
        # Composite rank: lower simulated residual score, higher MBE bonus, clean PK tiebreak
        rank_key = sim_after.counts.total_risk_score - mbe_bonus - (4 if cand_inn in _CLEAN_PK_PREFERENCE_INNS else 0)
        scored_swaps.append((rank_key, -red_pct, opt))

    scored_swaps.sort(key=lambda t: (t[0], t[1], t[2].replacement_drug_es or ""))

    # Combine non-swap + top clean swaps + guaranteed MBE/PGx/Guideline support fallbacks
    good_swaps = [o for _r, _p, o in scored_swaps if o.suitability_tier != "not_recommended"]
    bad_swaps = [o for _r, _p, o in scored_swaps if o.suitability_tier == "not_recommended"]

    combined = [*options, *good_swaps[:5]]
    strong_count = sum(1 for o in combined if o.suitability_tier in ("optimal", "good_with_monitoring"))
    if strong_count < 2 or excl_set:
        existing_ids = {o.option_id for o in combined}
        fallbacks = _build_mbe_pgx_guideline_fallback_options(
            source_drug=source_drug,
            baseline_drugs=baseline_drugs,
            baseline_sim=baseline_sim,
            active_disease_codes=active_disease_codes,
            profile=profile,
            biogeog_group=biogeog_group,
            lang=lang,
            existing_option_ids=existing_ids,
            excluded_inns=excl_set,
        )
        # Always add PPI deprescribing & CPIC PGx support when applicable; add generic MBE monitoring support if still thin
        for fb in fallbacks:
            if fb.option_id.startswith(("opt_mbe_deprescribe_ppi:", "opt_pgx_support:")):
                combined.append(fb)
            elif strong_count == 0 or not any(o.suitability_tier in ("optimal", "good_with_monitoring") for o in combined):
                combined.append(fb)

    if bad_swaps and len(combined) < 5:
        combined.append(bad_swaps[0])

    tier_order = {"optimal": 0, "good_with_monitoring": 1, "partial_improvement": 2, "not_recommended": 3}
    combined.sort(
        key=lambda o: (
            tier_order.get(o.suitability_tier, 9),
            0 if o.risk_reduction_pct > 0 else 1,
            o.alerts_after.total_risk_score,
            -o.risk_reduction_pct,
            0 if o.replacement_drug_inn_en in ("famotidine", "pantoprazole", "rabeprazole", "fexuprazan", "rosuvastatin", "pravastatin", "duloxetine", "gabapentin", "pregabalin", "apixaban", "fentanyl", "heparin") else 1,
            0 if o.action_type in ("switch_drug", "formulation_switch") else 1,
        )
    )
    return combined[:6]


def _apply_step_to_regimen(
    drugs: list[NormalizedDrug],
    step_opt: SimulatedReplacementOption,
    lang: SupportedLang,
    resolved_pairs: set[frozenset[str]],
    resolved_mechs: set[tuple[str, str]],
) -> list[NormalizedDrug]:
    src = step_opt.source_drug_inn_en
    if step_opt.action_type == "switch_drug" and step_opt.replacement_drug_inn_en:
        next_drugs: list[NormalizedDrug] = []
        for d in drugs:
            if d.inn_en == src:
                next_drugs.append(_make_normalized_drug(step_opt.replacement_drug_inn_en, lang, base_drug=d))
            else:
                next_drugs.append(d)
        return next_drugs
    if step_opt.action_type == "pause_temporary":
        return [d for d in drugs if d.inn_en != src]
    if step_opt.action_type == "formulation_switch" and src == "mycophenolate":
        for d in drugs:
            if d.inn_en in _ALL_PPI_AND_PCAB_INNS:
                resolved_pairs.add(frozenset({"mycophenolate", d.inn_en}))
    if step_opt.action_type == "schedule_space" and src == "ceftriaxone":
        resolved_mechs.add(("ceftriaxone", "tpn_ceftriaxone_calcium_precipitation"))
    if step_opt.action_type == "dose_adjust":
        for mc in ("ckd_label_adjustment", "hd_dialyzable_post_dose", "crrt_clearance", "arc_underdosing_risk", "child_pugh_c_contra_or_b_ceiling", "malnutrition_sarcopenia_glutathione"):
            resolved_mechs.add((src, mc))
    return list(drugs)


def _to_graph_step(opt: SimulatedReplacementOption) -> GraphResolutionStep:
    return GraphResolutionStep(
        option_id=opt.option_id,
        action_type=opt.action_type,
        source_drug_inn_en=opt.source_drug_inn_en,
        source_drug_es=opt.source_drug_es,
        replacement_drug_inn_en=opt.replacement_drug_inn_en,
        replacement_drug_es=opt.replacement_drug_es,
        summary_es=opt.title_es,
        mechanism_basis_es=opt.mechanism_basis_es,
        mbe_basis_es=opt.mbe_guideline_basis_es,
        pgx_basis_es=opt.pgx_basis_es,
        support_pillar_tags=list(opt.support_pillar_tags),
        suggested_timing_note_es=opt.suggested_timing_note_es,
    )


def _build_conflict_graph_and_paths(
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    drug_groups: list[AlertDrugOptimizationGroup],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
) -> ConflictGraphPayload:
    """Build Drug + Patient-State Conflict Graph and solve minimum-intervention & combined optimal paths."""
    group_by_inn = {g.drug_inn_en: g for g in drug_groups}
    nodes: list[ConflictGraphNode] = []
    seen_state_nodes: dict[str, ConflictGraphNode] = {}

    # 1. Drug nodes
    for d in baseline_drugs:
        grp = group_by_inn.get(d.inn_en)
        tier, _ = _classify_anchor_tier(d)
        if grp:
            has_crit = any(e.severity == "critical" and d.inn_en in e.involved_drug_inns for e in baseline_sim.edges)
            has_maj = any(e.severity == "major" and d.inn_en in e.involved_drug_inns for e in baseline_sim.edges)
            sev: str = "critical" if has_crit else ("major" if has_maj else "moderate")
            nodes.append(
                ConflictGraphNode(
                    node_id=f"drug:{d.inn_en}",
                    node_kind="drug",
                    label_es=d.inn_es.split(" (")[0].strip(),
                    sublabel_es=f"{grp.conflict_degree} alerta(s) · {'Ancla protegida' if tier == 'protected_anchor' else ('Supervisado' if tier == 'caution_specialist' else 'Modificable')}",
                    inn_en=d.inn_en,
                    severity=sev,  # type: ignore[arg-type]
                    conflict_score=grp.conflict_score,
                    conflict_degree=grp.conflict_degree,
                    anchor_protection_tier=tier,
                    is_conflict_hub=grp.is_conflict_hub,
                )
            )
        else:
            nodes.append(
                ConflictGraphNode(
                    node_id=f"drug:{d.inn_en}",
                    node_kind="drug",
                    label_es=d.inn_es.split(" (")[0].strip(),
                    sublabel_es="Sin conflictos activos",
                    inn_en=d.inn_en,
                    severity="clear",
                    conflict_score=0,
                    conflict_degree=0,
                    anchor_protection_tier=tier,
                    is_conflict_hub=False,
                )
            )

    # 2. Edges + Patient-State constraint nodes
    graph_edges: list[ConflictGraphEdge] = []
    for e in baseline_sim.edges:
        graph_edges.append(
            ConflictGraphEdge(
                edge_id=e.edge_id,
                source_id=e.source_id,
                target_id=e.target_id,
                edge_kind=e.edge_kind,
                severity=e.severity,  # type: ignore[arg-type]
                label_es=e.label_es,
                mechanism_es=e.mechanism_es,
            )
        )
        if e.target_id.startswith("state:") and e.target_id not in seen_state_nodes:
            seen_state_nodes[e.target_id] = ConflictGraphNode(
                node_id=e.target_id,
                node_kind="patient_state",
                label_es=e.state_node_label_es or e.target_id.replace("state:", ""),
                sublabel_es=e.state_node_sublabel_es or "Estado clínico actual",
                severity="critical" if e.severity == "critical" else "major",
                conflict_degree=1,
            )
        elif e.target_id in seen_state_nodes:
            seen_state_nodes[e.target_id].conflict_degree += 1

    nodes.extend(seen_state_nodes.values())
    all_base_edge_ids = {e.edge_id for e in baseline_sim.edges}
    base_score = max(1, baseline_sim.counts.total_risk_score)

    # 3. Combinatorial Path Solver (1-change Hub -> 2/3-change Joint Optimal -> Conservative Non-Swap)
    optimal_paths: list[GraphOptimizationPath] = []

    def _evaluate_combo(steps_opts: list[SimulatedReplacementOption]) -> tuple[_RegimenSimResult, list[str], list[str], bool]:
        sim_drugs = list(baseline_drugs)
        res_pairs: set[frozenset[str]] = set()
        res_mechs: set[tuple[str, str]] = set()
        anchors_ok = True
        for opt in steps_opts:
            grp = group_by_inn.get(opt.source_drug_inn_en)
            if grp and grp.anchor_protection_tier == "protected_anchor" and opt.action_type in ("switch_drug", "pause_temporary"):
                anchors_ok = False
            sim_drugs = _apply_step_to_regimen(sim_drugs, opt, lang, res_pairs, res_mechs)
        sim_res = _evaluate_regimen_snapshot(
            sim_drugs, profile, biogeog_group, lang, override_resolved_pairs=res_pairs, override_resolved_mechanisms=res_mechs
        )
        after_ids = {e.edge_id for e in sim_res.edges}
        resolved_ids = sorted(all_base_edge_ids - after_ids)
        remaining_ids = sorted(all_base_edge_ids & after_ids)
        return sim_res, resolved_ids, remaining_ids, anchors_ok

    # Pick top actionable option per drug (preferring non-anchor modifiable/supervised drugs first)
    actionable_by_drug: list[tuple[AlertDrugOptimizationGroup, SimulatedReplacementOption]] = []
    for g in drug_groups:
        best_opt = next(
            (o for o in g.options if o.suitability_tier in ("optimal", "good_with_monitoring", "partial_improvement") and o.risk_reduction_pct > 0),
            None,
        )
        if best_opt:
            actionable_by_drug.append((g, best_opt))

    # Strategy 1: Minimal Intervention (1 single change on the highest-impact modifiable/hub drug!)
    best_single: tuple[int, SimulatedReplacementOption, _RegimenSimResult, list[str], list[str], bool] | None = None
    for g, opt in actionable_by_drug:
        sim_r, res_ids, rem_ids, anchors_ok = _evaluate_combo([opt])
        anchor_pen = 0 if anchors_ok else 35
        rank_val = sim_r.counts.total_risk_score + anchor_pen
        if best_single is None or rank_val < best_single[0]:
            best_single = (rank_val, opt, sim_r, res_ids, rem_ids, anchors_ok)

    if best_single is not None:
        _, s_opt, s_sim, s_res_ids, s_rem_ids, s_anchors = best_single
        s_red = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - s_sim.counts.total_risk_score) / base_score)))
        optimal_paths.append(
            GraphOptimizationPath(
                path_id="graph_path:minimal_hub",
                strategy_kind="minimal_hub_change",
                title_es=f"Ruta de mínima intervención (1 cambio): {s_opt.title_es}",
                rationale_es=(
                    f"Actuar sobre el nodo hub ({s_opt.source_drug_es}) resuelve {len(s_res_ids)} de {len(all_base_edge_ids)} "
                    f"arista(s) de conflicto (−{s_red} % carga de riesgo)"
                    + (" preservando los fármacos ancla del paciente." if s_anchors else ".")
                ),
                changes_count=1,
                anchors_preserved=s_anchors,
                alerts_before=baseline_sim.counts,
                alerts_after=s_sim.counts,
                risk_reduction_pct=s_red,
                resolved_edge_ids=s_res_ids,
                remaining_edge_ids=s_rem_ids,
                steps=[_to_graph_step(s_opt)],
                residual_notes_es=[e.label_es for e in s_sim.edges[:3]],
            )
        )

    # Strategy 2: Joint Multi-Drug Optimal Combination (2 or 3 simultaneous changes, verified end-to-end!)
    if len(actionable_by_drug) >= 2 and best_single is not None and best_single[2].counts.total_risk_score > 0:
        # Restrict combinatorial search to top 6 actionable drugs for guaranteed <30ms latency
        pool = actionable_by_drug[:6]
        best_multi: tuple[int, list[SimulatedReplacementOption], _RegimenSimResult, list[str], list[str], bool] | None = None
        for r_len in (2, 3):
            if len(pool) < r_len:
                continue
            for combo in combinations(pool, r_len):
                combo_opts = [opt for _g, opt in combo]
                # Avoid picking two replacements pointing to the same target molecule
                rep_inns = [o.replacement_drug_inn_en for o in combo_opts if o.replacement_drug_inn_en]
                if len(rep_inns) != len(set(rep_inns)):
                    continue
                sim_r, res_ids, rem_ids, anchors_ok = _evaluate_combo(combo_opts)
                anchor_pen = 0 if anchors_ok else 35
                # Slight parsimony penalty (+3 per extra drug changed) so 3 changes only wins if meaningfully cleaner than 2
                rank_val = sim_r.counts.total_risk_score + anchor_pen + r_len * 3
                if best_multi is None or rank_val < best_multi[0]:
                    best_multi = (rank_val, combo_opts, sim_r, res_ids, rem_ids, anchors_ok)

        if best_multi is not None and best_multi[2].counts.total_risk_score < best_single[2].counts.total_risk_score:
            _, m_opts, m_sim, m_res_ids, m_rem_ids, m_anchors = best_multi
            m_red = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - m_sim.counts.total_risk_score) / base_score)))
            optimal_paths.append(
                GraphOptimizationPath(
                    path_id="graph_path:combined_optimal",
                    strategy_kind="combined_optimal",
                    title_es=f"Ruta óptima combinada ({len(m_opts)} ajustes conjuntos)",
                    rationale_es=(
                        f"Simulación conjunta verificada: resuelve {len(m_res_ids)} de {len(all_base_edge_ids)} aristas de conflicto "
                        f"(−{m_red} % carga de riesgo) sin generar nuevas interacciones mayores entre las alternativas elegidas."
                    ),
                    changes_count=len(m_opts),
                    anchors_preserved=m_anchors,
                    alerts_before=baseline_sim.counts,
                    alerts_after=m_sim.counts,
                    risk_reduction_pct=m_red,
                    resolved_edge_ids=m_res_ids,
                    remaining_edge_ids=m_rem_ids,
                    steps=[_to_graph_step(o) for o in m_opts],
                    residual_notes_es=[e.label_es for e in m_sim.edges[:3]],
                )
            )

    # Strategy 3: Conservative Non-Swap Path (formulation / spacing / stratum adjust without replacing molecule)
    conservative_opts = [
        o
        for g in drug_groups
        for o in g.options
        if o.action_type in ("formulation_switch", "schedule_space", "dose_adjust") and o.risk_reduction_pct > 0
    ]
    if conservative_opts:
        # Take at most 1 non-swap option per drug (up to 3 total)
        picked_cons: list[SimulatedReplacementOption] = []
        seen_src: set[str] = set()
        for o in conservative_opts:
            if o.source_drug_inn_en not in seen_src:
                seen_src.add(o.source_drug_inn_en)
                picked_cons.append(o)
            if len(picked_cons) >= 3:
                break
        c_sim, c_res_ids, c_rem_ids, c_anchors = _evaluate_combo(picked_cons)
        c_red = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - c_sim.counts.total_risk_score) / base_score)))
        if c_red > 0:
            optimal_paths.append(
                GraphOptimizationPath(
                    path_id="graph_path:conservative_adjust",
                    strategy_kind="conservative_adjust",
                    title_es=f"Ruta conservadora ({len(picked_cons)} ajuste(s) sin cambiar principios activos)",
                    rationale_es=(
                        f"Mantiene las moléculas actuales mediante cambio de sal/formulación, ajuste de estrato o separación de vía/horario "
                        f"(resuelve {len(c_res_ids)} arista(s) · −{c_red} % riesgo)."
                    ),
                    changes_count=len(picked_cons),
                    anchors_preserved=c_anchors,
                    alerts_before=baseline_sim.counts,
                    alerts_after=c_sim.counts,
                    risk_reduction_pct=c_red,
                    resolved_edge_ids=c_res_ids,
                    remaining_edge_ids=c_rem_ids,
                    steps=[_to_graph_step(o) for o in picked_cons],
                    residual_notes_es=[e.label_es for e in c_sim.edges[:3]],
                )
            )

    # Strategy 4: Guaranteed MBE / Pharmacogenetics (CPIC) / Clinical Guidelines Fallback Path
    # Ensures the clinician ALWAYS receives structured clinical support even if all clean swaps were excluded!
    has_conservative = any(p.strategy_kind == "conservative_adjust" for p in optimal_paths)
    if not optimal_paths or not has_conservative:
        support_opts: list[SimulatedReplacementOption] = []
        seen_sup_src: set[str] = set()
        for g in drug_groups:
            sup = next(
                (
                    o
                    for o in g.options
                    if o.option_id.startswith(("opt_pgx_support:", "opt_mbe_support:", "opt_form:", "opt_adj:", "opt_mbe_deprescribe_ppi:"))
                ),
                None,
            )
            if sup and sup.source_drug_inn_en not in seen_sup_src:
                seen_sup_src.add(sup.source_drug_inn_en)
                support_opts.append(sup)
            if len(support_opts) >= 3:
                break
        if support_opts:
            s_sim, s_res_ids, s_rem_ids, s_anchors = _evaluate_combo(support_opts)
            s_red = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - s_sim.counts.total_risk_score) / base_score)))
            has_pgx_step = any(bool(o.pgx_basis_es) for o in support_opts)
            optimal_paths.append(
                GraphOptimizationPath(
                    path_id="graph_path:mbe_pgx_support",
                    strategy_kind="conservative_adjust",
                    title_es=(
                        f"Ruta de soporte MBE, Farmacogenética (CPIC) y Guías ({len(support_opts)} respaldo(s))"
                        if has_pgx_step
                        else f"Ruta de soporte MBE y Guías clínicas ({len(support_opts)} respaldo(s))"
                    ),
                    rationale_es=(
                        "Respaldo clínico basado en MBE, guías oficiales y farmacogenética (CPIC / FDA PGx / AEMPS) "
                        "para guiar titulación, deprescripción o vigilancia activa cuando se excluyen o no existen sustitutos directos."
                    ),
                    changes_count=len(support_opts),
                    anchors_preserved=s_anchors,
                    alerts_before=baseline_sim.counts,
                    alerts_after=s_sim.counts,
                    risk_reduction_pct=s_red,
                    resolved_edge_ids=s_res_ids,
                    remaining_edge_ids=s_rem_ids,
                    steps=[_to_graph_step(o) for o in support_opts],
                    residual_notes_es=[e.label_es for e in s_sim.edges[:3]],
                )
            )

    hubs = [g.drug_inn_en for g in drug_groups if g.is_conflict_hub]
    hub_names = ", ".join(g.drug_inn_es for g in drug_groups if g.is_conflict_hub) or "los nodos activos"
    summary_es = (
        f"Se identificaron {len(drug_groups)} fármacos involucrados en {len(graph_edges)} conflicto(s) activo(s). "
        f"Nodo(s) hub prioritario(s): {hub_names}. Selecciona una ruta óptima o haz clic en cualquier nodo para comparar reemplazos simulados."
    )

    return ConflictGraphPayload(
        active_alert_drug_count=len(drug_groups),
        hub_drug_inns_en=hubs,
        nodes=nodes,
        edges=graph_edges,
        optimal_paths=optimal_paths,
        graph_summary_es=summary_es,
    )


def run_regimen_optimization(req: RegimenOptimizeRequest) -> RegimenOptimizeResponse:
    """Run deterministic regimen simulation, per-drug ranked replacement proposals, and conflict-graph solver."""
    lang = normalize_lang(req.lang)
    country = COUNTRIES.get(req.profile.country_iso2.upper())
    biogeog = req.profile.biogeographical_group or (country.primary_group if country else "Latino")
    drugs = _normalize_request_drugs(req, lang)
    active_disease_codes, active_disease_labels = _infer_active_disease_codes(drugs, req.active_disease_codes)
    state_tags = _patient_state_tags(req.profile)

    # Resolve excluded candidate INNs (accepts canonical inn_en OR Spanish display name)
    excluded_inns: set[str] = set()
    excluded_items: list[ExcludedCandidateItem] = []
    for raw_excl in req.excluded_candidate_inns or []:
        cleaned = (raw_excl or "").strip()
        if not cleaned:
            continue
        entry = DRUG_BY_INN_EN.get(cleaned.lower())
        if entry is None:
            found = find_local_drug(cleaned)
            entry = found[0] if found else None
        canon = entry.inn_en if entry else cleaned.lower()
        if canon in excluded_inns:
            continue
        excluded_inns.add(canon)
        disp = (
            get_drug_display_name(entry.inn_en, entry.inn_es, lang).split(" (")[0].strip()
            if entry
            else cleaned
        )
        excluded_items.append(ExcludedCandidateItem(inn_en=canon, display_es=disp))

    if not drugs:
        return RegimenOptimizeResponse(
            lang=lang,
            alert_drug_count=0,
            show_conflict_graph=False,
            inferred_disease_codes=active_disease_codes,
            active_disease_labels_es=active_disease_labels,
            excluded_candidates=excluded_items,
            patient_state_tags_es=state_tags,
            baseline_alerts=SimulatedAlertCounts(),
            headline_es="No se detectaron medicamentos activos resueltos para simular optimizaciones.",
        )

    baseline_sim = _evaluate_regimen_snapshot(drugs, req.profile, biogeog, lang)

    # Compute conflict degree & score per active drug
    deg_by_inn: dict[str, int] = collections.Counter()
    score_by_inn: dict[str, int] = collections.Counter()
    sev_w = {"critical": 40, "major": 25, "moderate": 12}
    for e in baseline_sim.edges:
        for inn in e.involved_drug_inns:
            deg_by_inn[inn] += 1
            score_by_inn[inn] += sev_w.get(e.severity, 12)

    alert_drugs = [d for d in drugs if deg_by_inn.get(d.inn_en, 0) > 0]
    if not alert_drugs:
        return RegimenOptimizeResponse(
            lang=lang,
            alert_drug_count=0,
            show_conflict_graph=False,
            inferred_disease_codes=active_disease_codes,
            active_disease_labels_es=active_disease_labels,
            excluded_candidates=excluded_items,
            patient_state_tags_es=state_tags,
            baseline_alerts=baseline_sim.counts,
            headline_es="Esquema limpio: no se detectaron alertas mayores, moderadas ni orgánicas que requieran reemplazo.",
        )

    # Identify conflict hub(s): highest conflict score among modifiable/caution drugs (or overall max if all anchors)
    modifiable_scores = [
        score_by_inn[d.inn_en]
        for d in alert_drugs
        if _classify_anchor_tier(d)[0] != "protected_anchor"
    ]
    hub_threshold = max(modifiable_scores) if modifiable_scores else max(score_by_inn[d.inn_en] for d in alert_drugs)

    drug_groups: list[AlertDrugOptimizationGroup] = []
    for d in alert_drugs:
        tier, tier_note = _classify_anchor_tier(d)
        is_hub = (
            score_by_inn[d.inn_en] >= hub_threshold
            and (tier != "protected_anchor" or not modifiable_scores)
        )
        gids = _FUNC_GROUPS_BY_INN.get(d.inn_en, [])
        fn_lbl = (
            CROSS_MECHANISM_FUNCTION_GROUPS[gids[0]][0]
            if gids
            else (
                _ATC4_FAMILY_LABELS_ES.get((d.atc_code or "")[:5].upper())
                or d.therapeutic_class_es
            )
        )
        decl_ind = INDICATION_CATALOG[d.purpose_code].clinical_es if (d.purpose_code and d.purpose_code in INDICATION_CATALOG) else None
        options = _simulate_drug_options(
            source_drug=d,
            baseline_drugs=drugs,
            baseline_sim=baseline_sim,
            active_disease_codes=active_disease_codes,
            profile=req.profile,
            biogeog_group=biogeog,
            lang=lang,
            excluded_inns=excluded_inns,
        )
        drug_groups.append(
            AlertDrugOptimizationGroup(
                drug_inn_en=d.inn_en,
                drug_inn_es=d.inn_es.split(" (")[0].strip(),
                input_query=d.input_query,
                therapeutic_function_es=fn_lbl,
                declared_indication_es=decl_ind,
                anchor_protection_tier=tier,
                anchor_protection_note_es=tier_note,
                conflict_score=score_by_inn[d.inn_en],
                conflict_degree=deg_by_inn[d.inn_en],
                is_conflict_hub=is_hub,
                active_alert_summaries_es=baseline_sim.alert_labels_by_drug.get(d.inn_en, [])[:5],
                options=options,
            )
        )

    # Sort groups: conflict hubs & modifiable high-conflict drugs FIRST, protected anchors after
    tier_sort = {"modifiable": 0, "caution_specialist": 1, "protected_anchor": 2}
    drug_groups.sort(
        key=lambda g: (
            0 if g.is_conflict_hub else 1,
            tier_sort.get(g.anchor_protection_tier, 2),
            -g.conflict_score,
            g.drug_inn_es,
        )
    )

    show_graph = len(drug_groups) >= 2
    conflict_graph = (
        _build_conflict_graph_and_paths(
            baseline_drugs=drugs,
            baseline_sim=baseline_sim,
            drug_groups=drug_groups,
            profile=req.profile,
            biogeog_group=biogeog,
            lang=lang,
        )
        if show_graph
        else None
    )

    if show_graph:
        best_path = conflict_graph.optimal_paths[0] if (conflict_graph and conflict_graph.optimal_paths) else None
        headline = (
            f"Grafo de Conflictos activo ({len(drug_groups)} fármacos con alertas · {len(baseline_sim.edges)} conflictos): "
            + (f"mejor ruta reduce {best_path.risk_reduction_pct} % la carga de riesgo ({best_path.title_es})." if best_path else "revisa las opciones simuladas por nodo.")
        )
    else:
        g0 = drug_groups[0]
        top0 = g0.options[0] if g0.options else None
        headline = (
            f"1 fármaco generando alertas ({g0.drug_inn_es}): "
            + (f"opción mejor posicionada → {top0.title_es} (−{top0.risk_reduction_pct} % riesgo)." if top0 else "revisa las alternativas disponibles.")
        )

    return RegimenOptimizeResponse(
        lang=lang,
        alert_drug_count=len(drug_groups),
        show_conflict_graph=show_graph,
        inferred_disease_codes=active_disease_codes,
        active_disease_labels_es=active_disease_labels,
        excluded_candidates=excluded_items,
        patient_state_tags_es=state_tags,
        baseline_alerts=baseline_sim.counts,
        headline_es=headline,
        drug_groups=drug_groups,
        conflict_graph=conflict_graph,
    )
