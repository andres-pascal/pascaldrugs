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
import contextvars
import re
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import combinations
from typing import Any, Literal

from app.data.cima_shortages import get_active_cima_shortage_inns
from app.data.clinical_line_catalog import (
    gather_ebm_and_ddi_structured_candidates,
    resolve_country_drug_availability,
)
from app.data.condition_catalog import (
    CLINICAL_CONDITION_SPECS,
    check_hard_disease_contraindication,
    infer_contextual_conditions,
    map_conditions_to_parent_indications,
    resolve_dynamic_anchor_tier,
)
from app.data.conditions_es import INDICATION_CATALOG
from app.data.countries import COUNTRIES
from app.data.country_health_systems import get_country_formulary_short
from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, GERIATRIC_ALERTS_ES, PD_RISK_TAGS
from app.data.drugs_es import DRUG_BY_INN_EN, DrugEntry, find_local_combo, find_local_drug
from app.data.guideline_rescue_ladder import RescueLadderStepSpec
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES_MULTI
from app.data.guidelines_catalog import GUIDELINE_BY_ID
from app.data.hospital_safety_catalog import SYSTEMIC_NSAIDS
from app.data.hospital_stratum_adjustments import (
    ENTERAL_TUBE_ALTERNATIVES_MAP,
    STRATUM_RULES_BY_INN,
)
from app.data.local_availability import (
    classify_route_delivery_class,
    is_route_compatible_with_setting,
    resolve_multilevel_availability,
)
from app.data.mechanistic_tensor import SAFE_HOMOGENEOUS_ATC4, infer_mechanistic_tensor, shares_therapeutic_pillar
from app.data.pgx_diplotype_tables import (
    get_pgx_action_guidance,
    normalize_pgx_gene,
    normalize_pgx_phenotype,
)
from app.data.transversal_meta import TRANSVERSAL_META_BY_INN
from app.engine.admissibility_gate import (
    SuppressedCandidateLedger,
    compute_blocked_by_state,
    evaluate_candidate_admissibility,
    is_valid_or_substitute,
    verify_post_simulation_admissibility,
)
from app.engine.adr_tolerability_engine import evaluate_adr_tolerability_clusters
from app.engine.pk_temporal_guard import build_transition_pk_protocol
from app.engine.bap_evidence_pyramid import (
    CLINICAL_LENS_SPECS,
    annotate_and_crown_problem_options_multilens,
    annotate_and_crown_sim_options_bap,
    build_clinical_risk_profile_delta,
    get_available_lens_descriptors,
    summarize_bundle_bap_pyramid,
)
from app.engine.burden_and_allergies import (
    ACB_SCORE_BY_INN,
    compute_anticholinergic_burden,
    evaluate_allergies_and_excipients,
)
from app.engine.ddi_engine import analyze_concomitant_interactions
from app.engine.dead_end_rescue import compute_rescue_budget, run_dead_end_rescue
from app.engine.guideline_escalation_layer import (
    build_mbe_escalation_layer_summary,
    get_external_candidates_for_source,
    normalize_external_condition_lines,
)
from app.engine.duplication_resolver import (
    FUNCTIONAL_REDUNDANCY_RULES,
    SAME_CLASS_DUPLICATION_RULES,
    _DRUG_COMPARATIVE_PROFILES,
)
from app.engine.family_comparator import _MECHANISM_BY_INN_ES
from app.engine.pharmacological_equation import (
    DrugExposureResult,
    ParetoObjectiveVector,
    _drug_coverage_contribution,
    build_option_audit_proof,
    compute_coupled_exposures,
    compute_pareto_front_ranks,
    evaluate_pathology_coverage,
    project_physiological_state,
)
from app.engine.hospital_safety_engine import (
    AKI_DIRECT_NEPHROTOXINS,
    AKI_RAPID_ACCUMULATORS,
    CHILD_PUGH_BC_CONTRA_INNS,
    CHILD_PUGH_C_CONTRA_B_REDUCE_INNS,
    HD_AVOID_OR_CONTRA_INNS,
    HD_DIALYZABLE_POST_DOSE_INNS,
    HEPATIC_ENCEPHALOPATHY_PRECIPITANTS,
    HIGH_RISK_QTC_INNS,
    HYPOGLYCEMIA_AND_MASKING_INNS,
    HYPONATREMIA_SIADH_TRIGGERS,
    NPO_CRITICAL_BRIDGE_INNS,
    evaluate_hospital_safety,
)
from app.engine.organ_load_engine import (
    classify_drug_clinical_domain,
    compute_organ_convergence_diff,
    evaluate_organ_load_profile,
)
from app.engine.dead_end_mus_fallback import (
    build_three_corner_pareto,
    classify_problem_confidence_level,
    compute_level2_family_local_fallback,
    compute_quickxplain_mus_certificate,
)
from app.engine.latent_pathology_voi import compute_voi_disambiguation_prompts
from app.engine.portfolio_line_solver import run_portfolio_line_optimization
from app.engine.pharmacological_graph import (
    _ATC4_FAMILY_LABELS_ES,
    _CLEAN_PK_PREFERENCE_INNS,
    _NEVER_SUGGEST_AS_SUBSTITUTE_INNS,
    _SPECIALIST_LOCKED_ATC_PREFIXES,
)
from app.engine.posology_engine import build_posology_reference_for_drug, build_posology_references
from app.i18n.core import SupportedLang, normalize_lang
from app.i18n.drug_names import get_drug_display_name
from app.schemas import (
    AlertDrugOptimizationGroup,
    AnchorProtectionTier,
    AnchorSourceKind,
    ClinicalConditionCode,
    ClinicalLensId,
    ConflictEdgeKind,
    ConflictGraphEdge,
    ConflictGraphNode,
    ConflictGraphPayload,
    ConflictProblemItem,
    CrossCandidateClash,
    EvidencePyramidLevel,
    ExcludedCandidateItem,
    ExternalConditionAlternativeLineInput,
    FullResolutionBundle,
    GraphExplanationBlock,
    GraphExplanationHighlight,
    GraphOptimizationPath,
    GraphResolutionStep,
    NormalizedDrug,
    OptimizerActionKind,
    OrganConvergenceShift,
    OrganLoadProfile,
    OrganShiftStatus,
    PatientProfileInput,
    ProblemCoverageEntry,
    ProblemResolutionOption,
    RedundantSelectionHint,
    RegimenOptimizeRequest,
    RegimenOptimizeResponse,
    SimulatedAlertCounts,
    SimulatedReplacementOption,
    TherapeuticDomainCluster,
)


@lru_cache(maxsize=1)
def _get_atc4_members() -> dict[str, tuple[str, ...]]:
    """Fast O(1) ATC-4 peer lookup decoupled from Brandes betweenness graph (cuts ~3s cold start to <0.5 ms)."""
    buckets: dict[str, list[str]] = collections.defaultdict(list)
    for inn, entry in DRUG_BY_INN_EN.items():
        if entry.product_category != "medication" or not entry.atc_code:
            continue
        atc = entry.atc_code.strip().upper()
        if len(atc) >= 5:
            buckets[atc[:5]].append(inn)
    return {k: tuple(sorted(v)) for k, v in buckets.items()}


# Concise Spanish edge labels for all 4-Axis Hospital Safety mechanism codes (replaces raw snake_case on graph edges)
_HOSPITAL_MECHANISM_SHORT_ES: dict[str, str] = {
    "aki_nephrotoxin": "LRA: nefrotóxico",
    "aki_rapid_accumulation": "LRA: acumulación",
    "acute_hepatic_clearance_reduction": "Hepatopatía aguda",
    "acute_hepatic_coagulopathy_bleeding": "Coagulopatía hepática",
    "acute_hepatic_injury_caution": "Lesión hepática aguda",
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
        "Supresión ácida / gastroprotección (IBP, P-CAB, Anti-H2, barrera física)",
        (
            "omeprazole",
            "esomeprazole",
            "pantoprazole",
            "rabeprazole",
            "lansoprazole",
            "fexuprazan",
            "tegoprazan",
            "vonoprazan",
            "famotidine",
            "almagate",
            "sodium alginate",
        ),
    ),
    "statins_lipids": (
        "Control lipídico / prevención cardiovascular",
        ("simvastatin", "atorvastatin", "rosuvastatin", "pravastatin", "pitavastatin", "fluvastatin", "ezetimibe"),
    ),
    "lipids_non_statin": (
        "Dislipidemia no estatina / hipertrigliceridemia",
        ("gemfibrozil", "fenofibrate", "bezafibrate", "icosapent ethyl", "bempedoic acid", "ezetimibe"),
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
            "fluvoxamine",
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
        tuple(
            dict.fromkeys(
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
                    "diclofenac topical",
                    *sorted(SYSTEMIC_NSAIDS),
                )
            )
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
    "raas_blockers": (
        "Bloqueadores SRAA (IECA / ARA-II — control PA y nefroprotección)",
        (
            "enalapril",
            "lisinopril",
            "ramipril",
            "losartan",
            "valsartan",
            "candesartan",
            "telmisartan",
            "irbesartan",
            "olmesartan",
        ),
    ),
    "thiazide_diuretics": (
        "Diuréticos tiazídicos y afines (HTA / sobrecarga)",
        ("hydrochlorothiazide", "chlorthalidone", "indapamide"),
    ),
    "beta_blockers": (
        "Betabloqueadores (cardiovascular / control FC)",
        ("metoprolol", "propranolol", "carvedilol", "bisoprolol", "nebivolol", "atenolol"),
    ),
    "ccb_dhp": (
        "Calcioantagonistas dihidropiridínicos (HTA / vasodilatadores)",
        ("amlodipine", "nifedipine", "lercanidipine"),
    ),
    "ccb_non_dhp": (
        "Calcioantagonistas no dihidropiridínicos (control frecuencia · evitar en IC-FEr)",
        ("diltiazem", "verapamil"),
    ),
    "antibiotics_respiratory": (
        "Terapia antibiótica respiratoria / comunitaria",
        ("clarithromycin", "erythromycin", "azithromycin", "amoxicillin", "doxycycline", "levofloxacin", "moxifloxacin"),
    ),
    "antibiotics_uti": (
        "Antimicrobianos comunitarios ITU (ahorradores de fluoroquinolonas / folatos)",
        ("ciprofloxacin", "norfloxacin", "trimethoprim", "fosfomycin", "nitrofurantoin", "cephalexin", "pivmecillinam"),
    ),
    "antibiotics_hospital_pseudomonal": (
        "Cobertura antipseudomónica hospitalaria",
        ("piperacillin/tazobactam", "cefepime", "meropenem", "ceftazidime"),
    ),
    "antibiotics_mrsa_gram_pos": (
        "Cobertura Gram-positivo / MRSA hospitalaria",
        ("linezolid", "vancomycin", "daptomycin"),
    ),
    "nasal_congestion_rhinitis": (
        "Descongestión nasal / rinitis (alternativas locales no presoras)",
        (
            "phenylephrine",
            "pseudoephedrine",
            "beclometasone",
            "mometasone",
            "azelastine",
            "desloratadine",
            "bilastine",
            "cetirizine",
            "loratadine",
            "fexofenadine",
        ),
    ),
    "antihistamines": (
        "Antihistamínicos H1 (alergia / prurito / rinitis · 2.ª gen. no sedante)",
        (
            "chlorpheniramine",
            "dexchlorpheniramine",
            "hydroxyzine",
            "diphenhydramine",
            "doxylamine",
            "promethazine",
            "cetirizine",
            "levocetirizine",
            "loratadine",
            "desloratadine",
            "fexofenadine",
            "bilastine",
            "rupatadine",
            "azelastine",
        ),
    ),
    "antitussives": (
        "Antitusígenos (periféricos sin riesgo serotoninérgico ni CYP2D6)",
        ("dextromethorphan", "cloperastine", "levodropropizine", "benzonatate"),
    ),
    "gi_antispasmodics": (
        "Antiespasmódicos digestivos (alternativas sin carga anticolinérgica)",
        ("scopolamine butylbromide", "dicycloverine", "pargeverine", "mebeverine", "trimebutine", "pinaverium"),
    ),
    "muscle_relaxants": (
        "Relajantes musculares (menor carga anticolinérgica / sin choque CYP1A2)",
        ("cyclobenzaprine", "orphenadrine", "carisoprodol", "tizanidine", "methocarbamol", "tolperisone", "baclofen"),
    ),
    "oab_bladder": (
        "Vejiga hiperactiva (agonistas beta-3 sin carga ACB / amina cuaternaria)",
        ("oxybutynin", "tolterodine", "solifenacin", "fesoterodine", "mirabegron", "vibegron", "trospium"),
    ),
    "migraine_acute": (
        "Tratamiento agudo de migraña (gepantes / ditanes sin vasoconstricción)",
        ("sumatriptan", "rizatriptan", "zolmitriptan", "eletriptan", "naratriptan", "almotriptan", "frovatriptan", "rimegepant", "ubrogepant", "lasmiditan"),
    ),
    "antiemetics_prokinetics": (
        "Antieméticos y procinéticos (alternativas sin bloqueo D2 central)",
        ("metoclopramide", "domperidone", "ondansetron", "granisetron", "palonosetron", "mosapride", "prucalopride"),
    ),
    "laxatives": (
        "Laxantes (osmóticos seguros neutros en potasio)",
        ("bisacodyl", "senna glycosides", "sodium picosulfate", "macrogol", "lactulose"),
    ),
    "vertigo": (
        "Antivertiginosos (betahistina no sedante sin parkinsonismo)",
        ("dimenhydrinate", "cinnarizine", "flunarizine", "sulpiride", "betahistine"),
    ),
    "antidiarrheals": (
        "Antidiarreicos (antisecretores sin enlentecer tránsito ni P-gp)",
        ("loperamide", "racecadotril", "diosmectite"),
    ),
    "dementia": (
        "Deterioro cognitivo / demencia (perfil QTc y CYP)",
        ("donepezil", "galantamine", "rivastigmine", "memantine"),
    ),
    "glaucoma": (
        "Glaucoma oftálmico (alternativas sin bloqueo beta sistémico)",
        ("timolol", "betaxolol", "carteolol", "latanoprost", "bimatoprost", "travoprost", "dorzolamide", "brinzolamide", "brimonidine"),
    ),
    "corticosteroids_systemic": (
        "Corticoides sistémicos (sin inducción potente CYP3A4)",
        ("dexamethasone", "prednisolone", "methylprednisolone", "prednisone"),
    ),
    "osteoporosis": (
        "Antirresortivos en osteoporosis (alternativas en ERC grave / esofagitis)",
        ("alendronate", "risedronate", "ibandronate", "zoledronic acid", "denosumab", "raloxifene"),
    ),
    "hyperthyroidism": (
        "Antitiroideos (metimazol 1.ª línea; PTU solo 1.er trimestre embarazo)",
        ("methimazole", "carbimazole", "propylthiouracil"),
    ),
    "alcohol_use_disorder": (
        "Trastorno por uso de alcohol (acamprosato sin hepatotoxicidad ni choque opioide)",
        ("naltrexone", "disulfiram", "acamprosate"),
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
        ("ketoconazole", "itraconazole", "voriconazole", "fluconazole", "micafungin"),
    ),
    "sedatives_hypnotics": (
        "Ansiolíticos / hipnóticos (alternativas sin modulación GABA-A / menor riesgo de caídas)",
        ("diazepam", "alprazolam", "clonazepam", "lorazepam", "lormetazepam", "temazepam", "zolpidem", "zopiclone", "melatonin", "ramelteon", "daridorexant", "suvorexant", "trazodone"),
    ),
    "gout_urate": (
        "Hipouricemiantes (control de gota)",
        ("allopurinol", "febuxostat"),
    ),
    "antivirals_covid19": (
        "Antivirales precoces frente a COVID-19 (alto riesgo)",
        ("nirmatrelvir/ritonavir", "remdesivir"),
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

# Additional single-mechanism duplication groups beyond SAME_CLASS_DUPLICATION_RULES (v2.31.2 cube-wide parity)
_EXTRA_SAME_CLASS_DUP_GROUPS: tuple[tuple[str, str, frozenset[str], tuple[str, ...], frozenset[str]], ...] = (
    ("salicylate_antiplatelets", "Antiagregantes salicilatos", frozenset({"aspirin", "triflusal"}), (), frozenset()),
    ("systemic_opioids", "Opioides sistémicos", frozenset({"morphine", "oxycodone", "hydromorphone", "fentanyl", "methadone", "tramadol", "tapentadol", "codeine", "buprenorphine", "meperidine", "nalbuphine"}), ("N02AA", "N02AB", "N02AE", "N02AF", "N02AX", "N07BC"), frozenset({"loperamide", "dextromethorphan"})),
    ("h2_blockers", "Antagonistas H2 (A02BA)", frozenset({"famotidine"}), ("A02BA",), frozenset()),
    ("antipsychotics", "Antipsicóticos sistémicos", frozenset(), ("N05AA", "N05AD", "N05AE", "N05AF", "N05AH", "N05AL", "N05AX"), frozenset({"lithium"})),
    ("oral_decongestants", "Descongestionantes orales", frozenset({"phenylephrine", "pseudoephedrine"}), ("R01BA",), frozenset()),
    ("fibrates", "Fibratos (C10AB)", frozenset({"fenofibrate", "gemfibrozil", "bezafibrate", "ciprofibrate"}), ("C10AB",), frozenset()),
    ("pcsk9_inhibitors", "Inhibidores PCSK9", frozenset({"alirocumab", "evolocumab", "inclisiran"}), (), frozenset()),
    ("oab_antimuscarinics", "Antimuscarínicos vesicales (G04BD)", frozenset({"oxybutynin", "solifenacin", "tolterodine", "fesoterodine", "trospium", "propiverine"}), (), frozenset({"mirabegron", "vibegron"})),
    ("pde5_inhibitors", "Inhibidores PDE5 (G04BE)", frozenset({"sildenafil", "tadalafil", "vardenafil"}), ("G04BE",), frozenset()),
    ("bisphosphonates", "Bifosfonatos (M05BA)", frozenset({"alendronate", "risedronate", "ibandronate", "zoledronic acid"}), ("M05BA",), frozenset()),
    ("xanthine_oxidase_inhibitors", "Inhibidores xantina oxidasa (M04AA)", frozenset({"allopurinol", "febuxostat"}), ("M04AA",), frozenset()),
    ("basal_insulins", "Insulinas basales (A10AE)", frozenset({"insulin glargine", "insulin degludec"}), ("A10AE",), frozenset()),
    ("prandial_insulins", "Insulinas prandiales/rápidas (A10AB)", frozenset({"insulin aspart", "insulin lispro", "insulin regular"}), ("A10AB",), frozenset()),
    ("five_ht3_antiemetics", "Antieméticos 5-HT3 (A04AA)", frozenset({"ondansetron", "granisetron", "palonosetron", "tropisetron"}), ("A04AA",), frozenset()),
    ("gi_prokinetics", "Procinéticos GI (A03FA)", frozenset({"metoclopramide", "domperidone", "cinitapride", "mosapride"}), ("A03FA",), frozenset()),
    ("dementia_achei", "Inhibidores colinesterasa demencia (N06DA)", frozenset({"donepezil", "rivastigmine", "galantamine"}), ("N06DA",), frozenset()),
    ("five_alpha_reductase", "Inhibidores 5-alfa-reductasa (G04CB)", frozenset({"finasteride", "dutasteride"}), ("G04CB",), frozenset()),
    ("phosphate_binders", "Quelantes de fósforo (V03AE)", frozenset({"sevelamer", "lanthanum carbonate", "calcium acetate", "sucroferric oxyhydroxide"}), (), frozenset()),
    ("potassium_binders", "Quelantes de potasio (V03AE)", frozenset({"patiromer", "sodium zirconium cyclosilicate", "polystyrene sulfonate"}), (), frozenset()),
)

# Verified homogeneous single-mechanism ATC-4 allowlist (ZERO false positives on DAPT B01AC, N03AX dual AED,
# R03AC SABA+LABA, G04BD OAB+beta3, C10AX ezetimibe+PCSK9i, V03AE phosphate+K+ binders, L01FD HER2 dual blockade!)
_SAFE_HOMOGENEOUS_DUP_ATC4: frozenset[str] = frozenset(
    {
        "A02BA", "A02BC", "A03AA", "A03FA", "A04AA", "A06AB", "A06AH", "A07EC", "A08AA",
        "A10AB", "A10AE", "A10BB", "A10BH", "A10BJ", "A10BK", "A11CC",
        "B01AA", "B01AB", "B01AD", "B01AE", "B01AF", "B02AA", "B03AC",
        "C01BA", "C01BC", "C01BD", "C02AC", "C02CA", "C03AA", "C03BA", "C03CA", "C03DA", "C03DB",
        "C07AA", "C07AB", "C07AG", "C08CA", "C09AA", "C09CA", "C10AA", "C10AB", "C10AC",
        "G02CB", "G03XC", "G04BE", "G04CA", "G04CB", "H01BA", "H01CB", "H03BB",
        "J01AA", "J01CF", "J01DH", "J01FA", "J01GB", "J01MA", "J02AC",
        "L01EA", "L01EB", "L01EC", "L01ED", "L01EE", "L01EF", "L01EH", "L01EJ", "L01EL",
        "L01FA", "L01FF", "L01XA", "L01XK", "L02AE", "L02BA", "L02BB", "L02BG", "L03AA",
        "L04AB", "L04AD", "L04AE", "L04AF", "L04AH", "L04AK",
        "M01AB", "M01AC", "M01AE", "M01AG", "M01AH", "M03BA", "M04AA", "M04AB", "M05BA",
        "N02BF", "N02CC", "N03AA", "N03AB", "N04AA", "N04BD", "N04BX",
        "N05AA", "N05AE", "N05AF", "N05AH", "N05AL", "N05BA", "N05CD", "N05CF", "N05CH", "N05CJ",
        "N06AA", "N06AB", "N06AF", "N06DA", "N07AA",
        "P01AB", "P02CA", "R01BA", "R03BA", "R03BB", "R03DA", "S01EE", "V03AC",
    }
)

_TOPICAL_OR_OPHTHALMIC_TOKENS: tuple[str, ...] = ("tópico", "tópica", "oftálmic", "colirio", "ótico", "ótica")

_RENAL_PROTECTIVE_RAAS_INNS: frozenset[str] = frozenset(
    {
        "enalapril", "lisinopril", "ramipril", "captopril", "perindopril", "benazepril", "quinapril", "trandolapril",
        "losartan", "valsartan", "candesartan", "irbesartan", "telmisartan", "olmesartan", "azilsartan",
        "sacubitril/valsartan",
    }
)

_FIRST_LINE_CLEAN_SWAPS: frozenset[str] = frozenset(
    {
        "acetaminophen", "famotidine", "pantoprazole", "rabeprazole", "fexuprazan",
        "rosuvastatin", "pravastatin", "duloxetine", "gabapentin", "pregabalin",
        "apixaban", "fentanyl", "heparin", "doxycycline", "amoxicillin",
    }
)


@lru_cache(maxsize=2048)
def _dup_groups_for_drug(
    inn_en: str,
    atc_code: str | None = None,
    inn_es: str | None = None,
) -> tuple[tuple[str, str], ...]:
    """Return authoritative (class_id, class_label_es) duplication buckets for any INN across the 1,170-INN cube."""
    low_inn = inn_en.strip().lower()
    entry = DRUG_BY_INN_EN.get(low_inn)
    atc = (atc_code or (entry.atc_code if entry else "") or "").strip().upper()
    low_es = (inn_es or (entry.inn_es if entry else "") or "").lower()
    if any(tok in low_es for tok in _TOPICAL_OR_OPHTHALMIC_TOKENS):
        return ()

    groups: list[tuple[str, str]] = []
    seen_ids: set[str] = set()
    for rule in SAME_CLASS_DUPLICATION_RULES:
        if low_inn in rule.exclude_inns:
            continue
        if low_inn in rule.members_en or (rule.atc_prefixes and any(atc.startswith(p) for p in rule.atc_prefixes)):
            if rule.class_id not in seen_ids:
                seen_ids.add(rule.class_id)
                groups.append((rule.class_id, rule.class_label_es.split(" (")[0].strip()))

    for cid, clbl, members, prefixes, excludes in _EXTRA_SAME_CLASS_DUP_GROUPS:
        if low_inn in excludes or cid in seen_ids:
            continue
        if low_inn in members or (prefixes and any(atc.startswith(p) for p in prefixes)):
            seen_ids.add(cid)
            groups.append((cid, clbl))

    # Guarded homogeneous ATC-4 fallback ONLY when no curated class matched (prevents blind N03AX/B01AC false clashes!)
    if not groups and len(atc) >= 5 and atc[:5] in _SAFE_HOMOGENEOUS_DUP_ATC4:
        atc5 = atc[:5]
        groups.append((f"atc4:{atc5}", _ATC4_FAMILY_LABELS_ES.get(atc5, f"Clase {atc5}")))

    return tuple(groups)


def _is_raas_contraindicated_by_state(profile: PatientProfileInput) -> bool:
    if profile.pregnant:
        return True
    if (profile.renal_context or "") == "aki_unstable":
        return True
    if "hyperkalemia" in (profile.metabolic_flags or []):
        return True
    allergies_low = {str(a).lower() for a in (profile.allergies or [])}
    return bool(allergies_low & {"ace_inhibitors", "ieca", "ara2", "angioedema"})

# Exact Disease / indication code -> canonical GUIDELINE_BY_ID mapping (v2.32.0: eliminates false substring collisions like "cv" -> "hcv" or "cad" -> "BiomarCADores")
_DISEASE_TO_GUIDELINE_IDS: dict[str, tuple[str, ...]] = {
    "h_pylori": ("h_pylori_maastricht_vi", "gi_gerd_ibd_mash_acg_ecco_easl"),
    "gerd_ulcer": ("gi_gerd_ibd_mash_acg_ecco_easl", "ambulatory_thyroid_gout_geriatrics"),
    "gastroprotection": ("gi_gerd_ibd_mash_acg_ecco_easl", "ambulatory_thyroid_gout_geriatrics"),
    "infection_acute": ("common_infections_who_aware_idsa", "hiv_tb_who_consolidated", "tb_mdr_malaria_tropical_who", "viral_hepatitis_hbv_hcv_who_easl"),
    "dyslipidemia_cv": ("dyslipidemia_esc_eas_2025", "coronary_syndromes_antiplatelet_esc_2024"),
    "antiplatelet_cv": ("coronary_syndromes_antiplatelet_esc_2024", "heart_failure_af_esc"),
    "anticoagulation": ("heart_failure_af_esc", "vte_anticoagulation_ash_chest"),
    "hypertension_hf": ("hypertension_esc_2024", "heart_failure_af_esc", "ckd_kdigo_2024"),
    "arrhythmia": ("heart_failure_af_esc",),
    "depression_anxiety": ("depression_anxiety_insomnia_canmat_nice",),
    "neuropathic_pain": ("pain_oa_neuropathic_oarsi_neupsig_cdc", "migraine_headache_ihs_ahs"),
    "sleep_anxiety": ("depression_anxiety_insomnia_canmat_nice",),
    "psychosis_mood": ("bipolar_schizophrenia_canmat_apa",),
    "epilepsy_neuralgia": ("epilepsy_seizures_nice_ilae", "pain_oa_neuropathic_oarsi_neupsig_cdc"),
    "pain_inflammation": ("pain_oa_neuropathic_oarsi_neupsig_cdc", "ambulatory_thyroid_gout_geriatrics"),
    "gout": ("ambulatory_thyroid_gout_geriatrics",),
    "diabetes": ("diabetes_t2_ada_2026", "ckd_kdigo_2024"),
    "hypothyroidism": ("ambulatory_thyroid_gout_geriatrics",),
    "osteoporosis": ("osteoporosis_bone_health_nogg_es", "ambulatory_thyroid_gout_geriatrics"),
    "oncology_transplant": ("autoimmune_rheum_ms_eular_ectrims", "oral_oncology_targeted_esmo_asco_fda", "ckd_kdigo_2024"),
    "nausea": ("gi_gerd_ibd_mash_acg_ecco_easl",),
    "mineral_supplement": ("ambulatory_thyroid_gout_geriatrics", "ckd_kdigo_2024"),
    "prostate": ("urology_bph_oab_eau_aua",),
    "allergy_asthma": ("asthma_gina_2025", "copd_gold_2025", "allergic_rhinitis_urticaria_aria"),
    "contraception": ("womens_health_contraception_menopause_who_ims",),
    "autoimmune_rheum": ("autoimmune_rheum_ms_eular_ectrims", "dermatology_ad_psoriasis_acne_aad_edf"),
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
    problem_id: str = ""
    is_hyperedge: bool = False
    explanation_es: str = ""
    organ_axis: str = "general"
    spacing_solvable: bool = False


@dataclass
class _RegimenSimResult:
    counts: SimulatedAlertCounts
    edges: list[_SimConflictEdge]
    alert_labels_by_drug: dict[str, list[str]]
    all_alert_keys: dict[str, str]  # alert_key -> human label
    organ_load: OrganLoadProfile | None = None
    spacing_solvable_pairs: dict[frozenset[str], str] | None = None
    moderate_hosp_labels_by_drug: dict[str, list[str]] | None = None


_SimCacheKey = tuple[frozenset[tuple[str, str]], frozenset[frozenset[str]], frozenset[tuple[str, str]]]

# ---------------------------------------------------------------------------
# v2.33.0 Unified Architectural Helpers (Spacing, Hyperedge Identity, Option Factory, Maturity)
# ---------------------------------------------------------------------------
_FORMULARY_RANK_MAP: dict[str, int] = {"universal": 0, "wide": 1, "restricted": 2}


def _formulary_maturity_rank(inn_en: str | None) -> int:
    if not inn_en:
        return 1
    t = infer_mechanistic_tensor(inn_en)
    return _FORMULARY_RANK_MAP.get(t.formulary_maturity_tier, 1)


def _is_blocking_non_spacing_edge(e: _SimConflictEdge, profile: PatientProfileInput) -> bool:
    """Unified spacing_solvable predicate (v2.33.0): oral-spacing pairs do NOT hard-block viable candidates/enablers!"""
    if e.spacing_solvable and "npo_fasting" not in (profile.nutritional_flags or []):
        return False
    return True


def _canonical_edge_family(e: _SimConflictEdge) -> str | None:
    """Subset-invariant family key for hyperedges so shrinking a 4-drug syndrome to 3 drugs NEVER incurs phantom emergent penalties!"""
    if not e.is_hyperedge:
        return None
    low_lbl = (e.label_es or "").lower()
    if "triple whammy" in low_lbl:
        return "hyper:triple_whammy"
    if e.edge_kind == "duplication" or e.edge_id.startswith("dup:"):
        parts = (e.problem_id or e.edge_id).split(":")
        return f"hyper:dup:{parts[1] if len(parts) > 1 else 'class'}"
    if e.edge_id.startswith("ddi:"):
        return f"hyper:ddi:{e.organ_axis}:{low_lbl[:42]}"
    return f"hyper:{e.problem_id or e.edge_kind}"


def _build_base_hyper_members(edges: list[_SimConflictEdge]) -> dict[str, set[str]]:
    fam_members: dict[str, set[str]] = collections.defaultdict(set)
    for e in edges:
        fam = _canonical_edge_family(e)
        if fam:
            fam_members[fam].update(e.involved_drug_inns)
    return dict(fam_members)


def _is_truly_emergent_blocking_edge(
    e: _SimConflictEdge,
    base_eids: set[str],
    base_hyper_members: dict[str, set[str]],
    profile: PatientProfileInput,
) -> bool:
    """True iff `e` is a genuine new non-spacing blocking conflict (immune to hyperedge-shrinking phantom IDs!)."""
    if e.edge_id in base_eids or e.edge_id in _DOSE_CEILING_MANAGEABLE_EDGE_IDS:
        return False
    if e.severity not in ("critical", "major"):
        return False
    if not _is_blocking_non_spacing_edge(e, profile):
        return False
    if e.is_hyperedge or e.edge_kind == "duplication" or e.edge_id.startswith("dup:"):
        fam = _canonical_edge_family(e)
        if fam and fam in base_hyper_members:
            if set(e.involved_drug_inns) <= base_hyper_members[fam]:
                # Hyperedge shrunk without introducing any new member -> NOT an emergent clash!
                return False
            if (e.edge_kind == "duplication" or e.edge_id.startswith("dup:")) and len(e.involved_drug_inns) <= len(
                base_hyper_members[fam]
            ):
                # Same pre-existing therapeutic duplication class without expanding duplicate count
                # (e.g. swapping omeprazole->pantoprazole while duplicate esomeprazole is retired in sibling step)
                return False
    return True


def _default_monitoring_thresholds_for_axis(organ_axis: str, src_es: str) -> list[str]:
    """Curated quantitative clinical stop/action thresholds when an option lacks explicit ladder thresholds."""
    axis_map: dict[str, list[str]] = {
        "cardiac_qtc": [
            "ECG / QTc basal y seriado: revalorar si QTc ≥ 500 ms o ↑ ≥ 60 ms respecto al basal",
            "Mantener K+ ≥ 4,0 mEq/L y Mg2+ ≥ 2,0 mg/dL mientras persistan agentes QTc",
        ],
        "renal": [
            f"Controlar creatinina/TFGe y electrolitos en 48–72 h tras ajustar {src_es}",
            "Revalorar conducta si creatinina sube >30 % o TFGe desciende de estrato",
        ],
        "metabolic_electrolyte": [
            "Controlar K+, Na+, Mg2+ y glucemia en 24–72 h según contexto clínico",
            "Actuar de inmediato si K+ ≥ 6,0 mEq/L, Na+ < 125 mEq/L o glucemia < 70 mg/dL",
        ],
        "hepatic": [
            "Controlar AST/ALT, bilirrubina total/directa e INR en 7–14 días (o 48–72 h en hospitalización)",
            "Vigilar signos de descompensación hepática, ictericia o toxicidad hepática",
        ],
        "pk_cyp_metabolism": [
            f"Vigilar eficacia terapéutica y signos de toxicidad de {src_es} por interacción metabólica CYP / fenoconversión",
            "Revalorar necesidad de ajuste o alternativa sin interferencia CYP con el médico tratante",
        ],
        "nutritional_route": [
            f"Confirmar vía de administración (oral / SNG / parenteral / NPO) y ajuste de {src_es} mientras dure el ayuno o soporte nutricional",
            "Monitorizar glucemia capilar, electrolitos y tolerancia clínica durante el episodio",
        ],
        "gi_bleeding": [
            "Vigilar hemoglobina, signos de sangrado digestivo (melena/hematemesis) e INR si anticoagulado",
        ],
        "cns_acb": [
            "Vigilar somnolencia excesiva, delirio, caídas y frecuencia respiratoria en las primeras 48–72 h",
        ],
        "hematologic_immune": [
            "Controlar hemograma completo (neutrófilos/plaquetas) y signos de infección/fiebre en 7–14 días",
        ],
    }
    return list(axis_map.get(organ_axis, [f"Seguimiento clínico y paraclínico dirigido de {src_es} según ficha técnica y evolución"]))


def _build_canonical_problem_option(
    *,
    sim_opt: SimulatedReplacementOption,
    eff_status: Literal["eliminated", "mitigated_by_protocol", "monitored_anchor"],
    preserves_anchors: bool,
    resolves_problem_ids: list[str],
    auto_siblings: list[str],
    new_titles: list[str],
    shift_st: OrganShiftStatus,
    shift_warns: list[str],
    shifts: list[OrganConvergenceShift],
    touches_anchor: bool,
    organ_axis: str,
    country_iso2: str,
    country_lbl: str,
    preserves_cov: bool = True,
    cov_warn: str | None = None,
    explicit_thresholds: list[str] | None = None,
    explicit_rescue_kind: str | None = None,
    explicit_monitoring_role: str | None = None,
) -> ProblemResolutionOption:
    """Single canonical factory guaranteeing 100% FDA Criterion-4 audit_proof, local_access, epistemic_layer & thresholds."""
    conf_form_code = (
        sim_opt.confirmed_formulation_code
        or ("mycophenolate_ec_mps" if (sim_opt.action_type == "formulation_switch" and sim_opt.source_drug_inn_en == "mycophenolate") else None)
    )
    r_kind_val = explicit_rescue_kind or sim_opt.rescue_kind or (
        "deprescribe"
        if sim_opt.action_type == "deprescribe"
        else (
            "formulation_switch"
            if sim_opt.action_type == "formulation_switch"
            else (
                "add_enabler"
                if sim_opt.action_type == "add_enabler"
                else ("monitoring_protocol" if sim_opt.action_type == "monitor_keep" else None)
            )
        )
    )
    target_inn = sim_opt.replacement_drug_inn_en or sim_opt.source_drug_inn_en
    is_syndrome = target_inn.startswith("__syndrome__:")
    if is_syndrome:
        ep_layer: Literal["E1_DIRECT", "E2_MECHANISTIC", "E3_EXPLORATORY"] = "E1_DIRECT"
        access_badge = f"Protocolo clínico sin cambio de fármaco · {get_country_formulary_short(country_iso2, country_lbl)}"
    else:
        t_opt = infer_mechanistic_tensor(target_inn, formulation_code=conf_form_code)
        ep_layer = t_opt.epistemic_layer
        access_badge = sim_opt.local_formulary_note_es or _format_34country_access_badge(
            target_inn, country_iso2, country_lbl
        )

    is_monitor = sim_opt.action_type == "monitor_keep"
    mon_role = explicit_monitoring_role or (
        "bridge_monitoring"
        if sim_opt.action_type == "add_enabler"
        else ("anchor_surveillance" if (is_monitor and touches_anchor) else ("primary_plan" if is_monitor else None))
    )
    thresholds = list(explicit_thresholds or sim_opt.monitoring_thresholds_es or [])
    if not thresholds and (is_monitor or sim_opt.action_type in ("dose_adjust", "add_enabler")):
        thresholds = _default_monitoring_thresholds_for_axis(organ_axis, sim_opt.source_drug_es)

    audit_pf = build_option_audit_proof(
        epistemic_layer=ep_layer,
        mechanism_basis_es=sim_opt.mechanism_basis_es,
        guideline_line_es=sim_opt.mbe_guideline_basis_es,
        organ_state_fit_es=sim_opt.patient_state_fit_es,
        country_iso2=country_iso2,
        country_name_es=country_lbl,
        local_access_note_es=access_badge,
        evidence_caveat_es=cov_warn,
    )

    return ProblemResolutionOption(
        option_id=sim_opt.option_id,
        action_type=sim_opt.action_type,
        resolution_rung=sim_opt.resolution_rung,
        resolution_status=eff_status,
        source_drug_inn_en=sim_opt.source_drug_inn_en,
        source_drug_es=sim_opt.source_drug_es,
        replacement_drug_inn_en=sim_opt.replacement_drug_inn_en,
        replacement_drug_es=sim_opt.replacement_drug_es,
        title_es=sim_opt.title_es,
        suitability_tier=sim_opt.suitability_tier,
        suitability_badge_es=sim_opt.suitability_badge_es,
        preserves_protected_anchors=preserves_anchors,
        resolves_problem_ids=resolves_problem_ids,
        auto_resolves_sibling_problem_ids=auto_siblings,
        persisting_or_new_conflict_titles_es=new_titles,
        organ_shift_status=shift_st,
        organ_shift_warnings_es=list(shift_warns),
        organ_shifts=list(shifts),
        mechanism_basis_es=sim_opt.mechanism_basis_es,
        mbe_guideline_basis_es=sim_opt.mbe_guideline_basis_es,
        mbe_evidence_grade_es=sim_opt.mbe_evidence_grade_es,
        pgx_basis_es=sim_opt.pgx_basis_es,
        support_pillar_tags=list(sim_opt.support_pillar_tags),
        patient_state_fit_es=sim_opt.patient_state_fit_es,
        suggested_timing_note_es=sim_opt.suggested_timing_note_es,
        suggested_resume_days=sim_opt.suggested_resume_days,
        monitoring_labs_es=list(sim_opt.monitoring_labs_es),
        official_sources_es=sim_opt.official_sources_es or "FDA SPL · EMA EPAR · AEMPS CIMA · Guías MBE",
        rescue_kind=r_kind_val,  # type: ignore[arg-type]
        epistemic_layer=ep_layer,
        audit_proof=audit_pf,
        local_access_badge_es=access_badge,
        monitoring_role=mon_role,  # type: ignore[arg-type]
        monitoring_thresholds_es=thresholds,
        confirmed_formulation_code=conf_form_code,  # type: ignore[arg-type]
        preserves_pathology_coverage=preserves_cov,
        pathology_coverage_warning_es=cov_warn,
        escalation_source=sim_opt.escalation_source,
        escalation_line_tier=sim_opt.escalation_line_tier,
    )


@dataclass
class _OptimizerRuntimeCaches:
    """Request-scoped memoization caches (thread/async-safe via ContextVar) eliminating redundant SQLite/posology work."""

    spl_pair_cache: dict[tuple[str, str], dict[str, Any] | None] = field(default_factory=dict)
    posology_contra_cache: dict[str, tuple[bool, str | None, str]] = field(default_factory=dict)
    declared_condition_ids: tuple[ClinicalConditionCode, ...] = ()


_OPT_RT_CACHES: contextvars.ContextVar[_OptimizerRuntimeCaches | None] = contextvars.ContextVar(
    "_opt_rt_caches", default=None
)

_PORTAL_HTN_NSBB_INNS: frozenset[str] = frozenset({"propranolol", "nadolol", "carvedilol"})
_CARDIOSELECTIVE_BB_INNS: frozenset[str] = frozenset(
    {"bisoprolol", "metoprolol", "atenolol", "nebivolol", "celiprolol", "esmolol"}
)
# Dose-ceiling 4-axis warnings that require a reduced daily cap (good_with_monitoring), NOT rejection or blocking clash!
_DOSE_CEILING_MANAGEABLE_EDGE_IDS: frozenset[str] = frozenset(
    {"hosp:nutrition:malnutrition_lean:acetaminophen"}
)


def _get_posology_contra(
    drug: NormalizedDrug,
    profile: PatientProfileInput,
    lang: SupportedLang,
) -> tuple[bool, str | None, str]:
    """Cached (is_contraindicated_in_profile, contraindication_reason_es, inn_es) per inn_en for current profile."""
    rt = _OPT_RT_CACHES.get()
    key = drug.inn_en.strip().lower()
    if rt is not None and key in rt.posology_contra_cache:
        return rt.posology_contra_cache[key]
    ref = build_posology_reference_for_drug(drug, profile, set(), lang=lang)
    val = (bool(ref.is_contraindicated_in_profile), ref.contraindication_reason_es, ref.inn_es)
    if rt is not None:
        rt.posology_contra_cache[key] = val
    return val


def _trim_word_boundary(text: str, max_len: int = 96) -> str:
    clean = (text or "").strip()
    if len(clean) <= max_len:
        return clean
    cut = clean[: max_len - 1].rsplit(" ", 1)[0].rstrip(" ,;:(/-")
    return f"{cut}…" if cut else f"{clean[: max_len - 1]}…"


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
        condition_id=base_drug.condition_id if base_drug else None,
        default_indications=list(getattr(entry, "default_indications", ()) or ()) if entry else [],
        discontinuation_class=tm.discontinuation_class if tm else "md_guided_pause_possible",
        is_chronic=base_drug.is_chronic if base_drug else False,
        treatment_stage=base_drug.treatment_stage if base_drug else "to_start",
        prescription_source=base_drug.prescription_source if base_drug else "prescribed_md",
        is_paused_by_md=False,
        resolved=True,
    )


def _normalize_request_drugs(req: RegimenOptimizeRequest, lang: SupportedLang) -> list[NormalizedDrug]:
    """Fast deterministic local normalization of request medications for simulation (zero external HTTP).

    Expands fixed-dose combinations (`find_local_combo`, e.g. Trimetoprima/Sulfametoxazol, BIC/FTC/TAF)
    with `source_combo_brand` just like `normalizer.py` so raw API calls never silently drop FDCs (P0-3 fix!).
    """
    out: list[NormalizedDrug] = []
    seen_inns: set[str] = set()
    seen_entries: list[
        tuple[str, str | None, ClinicalConditionCode | None, bool, bool, str | None, str | None]
    ] = []
    chronic_low = {c.strip().lower() for c in req.chronic_medications}
    covered_entry_names: set[str] = set()
    if req.medication_entries:
        for item in req.medication_entries:
            clean_name = item.name.strip()
            if not clean_name:
                continue
            covered_entry_names.add(clean_name.lower())
            seen_entries.append(
                (
                    clean_name,
                    item.purpose_code,
                    item.condition_id,
                    item.status == "chronic",
                    item.treatment_stage == "paused_md",
                    item.treatment_stage,
                    item.confirmed_formulation,
                )
            )
    # Always merge any remaining raw strings in `req.medications` not already covered by `medication_entries`!
    for raw in req.medications:
        clean_raw = raw.strip()
        if not clean_raw or clean_raw.lower() in covered_entry_names:
            continue
        seen_entries.append((clean_raw, None, None, clean_raw.lower() in chronic_low, False, None, None))

    def _append_nd(
        inn_en: str,
        raw_name: str,
        purpose_code: str | None,
        condition_id: ClinicalConditionCode | None,
        is_chronic: bool,
        treatment_stage: str | None,
        confirmed_formulation: str | None = None,
        source_combo_brand: str | None = None,
    ) -> None:
        if inn_en in seen_inns:
            return
        seen_inns.add(inn_en)
        nd = _make_normalized_drug(inn_en, lang)
        nd.input_query = raw_name
        nd.purpose_code = purpose_code
        nd.purpose_user_declared = bool(purpose_code)
        nd.condition_id = condition_id
        nd.is_chronic = is_chronic
        if treatment_stage:
            nd.treatment_stage = treatment_stage  # type: ignore[assignment]
        elif is_chronic:
            nd.treatment_stage = "chronic_months"
        if source_combo_brand:
            nd.source_combo_brand = source_combo_brand
        eff_form = confirmed_formulation
        if eff_form is None and inn_en == "mycophenolate":
            q_low = raw_name.lower()
            if any(tok in q_low for tok in ("myfortic", "ec-mps", "ec mps", "micofenolato sodic", "micofenolato sódic", "mycophenolate sodium")):
                eff_form = "mycophenolate_ec_mps"
        if eff_form == "mycophenolate_ec_mps" and inn_en == "mycophenolate":
            nd.confirmed_formulation = "mycophenolate_ec_mps"
            nd.confirmed_formulation_label_es = "Micofenolato sódico entérico (Myfortic® / EC-MPS · inmune al pH gástrico)"
        out.append(nd)

    from app.data.drugs_es import split_multi_drug_input

    combo_origins_low = {
        (k or "").strip().lower(): (v or "").strip()
        for k, v in (getattr(req, "drug_combo_origins", None) or {}).items()
        if (k or "").strip() and (v or "").strip()
    }
    country_iso2 = req.profile.country_iso2
    for raw_name, purpose_code, condition_id, is_chronic, is_paused, treatment_stage, confirmed_formulation in seen_entries:
        if not raw_name or is_paused:
            continue
        sub_parts = split_multi_drug_input(raw_name) or [raw_name]
        for sub_name in sub_parts:
            part = sub_name.strip()
            if not part:
                continue
            combo = find_local_combo(part)
            if not combo and "(" in part:
                combo = find_local_combo(part.split("(", 1)[0].strip())
            if combo:
                for c_inn in combo.ingredients_en:
                    if c_inn in DRUG_BY_INN_EN:
                        _append_nd(
                            c_inn,
                            part,
                            purpose_code,
                            condition_id,
                            is_chronic,
                            treatment_stage,
                            confirmed_formulation=confirmed_formulation,
                            source_combo_brand=combo.brand_display,
                        )
                continue
            hit, _ = find_local_drug(part, country_iso2=country_iso2)
            if hit is not None:
                _append_nd(
                    hit.inn_en,
                    part,
                    purpose_code,
                    condition_id,
                    is_chronic,
                    treatment_stage,
                    confirmed_formulation=confirmed_formulation,
                    source_combo_brand=combo_origins_low.get(hit.inn_en.lower()),
                )
                continue
            low = part.lower()
            if low in DRUG_BY_INN_EN:
                _append_nd(
                    low,
                    part,
                    purpose_code,
                    condition_id,
                    is_chronic,
                    treatment_stage,
                    confirmed_formulation=confirmed_formulation,
                    source_combo_brand=combo_origins_low.get(low),
                )
    return out


_PASCAL_ANCHOR_EVIDENCE_BY_INN: dict[str, tuple[str, str, EvidencePyramidLevel]] = {
    "clopidogrel": (
        "Antiagregante P2Y12 esencial en prevención cardiovascular / stent coronario: suspenderlo o cambiarlo precipitadamente eleva el riesgo de trombosis de stent e infarto agudo; priorizar ajustar el fármaco acompañante.",
        "ESC DAPT / SCA 2023 · ACC/AHA · FDA SPL",
        "nivel_1_mbe_direct",
    ),
    "prasugrel": (
        "Antiagregante P2Y12 potente en síndrome coronario agudo / ICP: riesgo crítico de trombosis intrastent ante interrupción; resolver conflictos actuando sobre el fármaco acompañante.",
        "ESC SCA 2023 · ACC/AHA · EMA EPAR",
        "nivel_1_mbe_direct",
    ),
    "ticagrelor": (
        "Antiagregante P2Y12 reversible de 1.ª línea en SCA / stent: suspenderlo incrementa eventos isquémicos mayores; priorizar ajuste del acompañante.",
        "ESC SCA 2023 · ACC/AHA · FDA Boxed Warning",
        "nivel_1_mbe_direct",
    ),
    "warfarin": (
        "Anticoagulante cumarínico (AVK) de margen terapéutico estrecho (INR): ancla obligatoria en válvula mecánica o SAF y de alto riesgo tromboembólico ante suspensión abrupta.",
        "ESC FA 2024 · CHEST Antithrombotic · FDA Boxed Warning",
        "nivel_1_mbe_direct",
    ),
    "acenocoumarol": (
        "Anticoagulante cumarínico (AVK) de margen terapéutico estrecho (INR): evitar cambios casuales por riesgo de trombosis o hemorragia mayor; resolver desde el acompañante.",
        "ESC FA 2024 · AEMPS CIMA · CHEST Antithrombotic",
        "nivel_1_mbe_direct",
    ),
    "tacrolimus": (
        "Inmunosupresor inhibidor de calcineurina de margen estrecho en trasplante: modificaciones sin especialidad conllevan riesgo de rechazo agudo del injerto o nefrotoxicidad grave.",
        "KDIGO Transplant · ISMP High-Alert · EMA EPAR",
        "nivel_1_mbe_direct",
    ),
    "cyclosporine": (
        "Inmunosupresor inhibidor de calcineurina de margen estrecho: variaciones plasmáticas precipitan rechazo del injerto o toxicidad renal/neurológica.",
        "KDIGO Transplant · ISMP High-Alert · FDA SPL",
        "nivel_1_mbe_direct",
    ),
    "mycophenolate": (
        "Inmunosupresor antiproliferativo esencial en trasplante y nefritis lúpica: evitar suspensión no supervisada; preferir ajuste del acompañante o formulación EC-MPS.",
        "KDIGO Transplant / Lupus · EMA EPAR",
        "nivel_1_mbe_direct",
    ),
    "sirolimus": (
        "Inmunosupresor inhibidor mTOR de margen estrecho en trasplante: priorizar modificar el precipitante metabólico antes de alterar el régimen de rechazo.",
        "KDIGO Transplant · FDA SPL",
        "nivel_1_mbe_direct",
    ),
    "everolimus": (
        "Inmunosupresor / antineoplásico inhibidor mTOR de especialidad: mantener estabilidad de exposición y resolver el cruce actuando sobre el acompañante.",
        "KDIGO Transplant / NCCN · EMA EPAR",
        "nivel_1_mbe_direct",
    ),
    "azathioprine": (
        "Inmunomodulador tiopurínico de mantenimiento en enfermedad inflamatoria/autoinmune y trasplante: evitar reemplazo automático sin especialidad (salvo interacción crítica con alopurinol/TPMT).",
        "ECCO / EULAR · CPIC TPMT/NUDT15 · FDA SPL",
        "nivel_1_mbe_direct",
    ),
    "mercaptopurine": (
        "Tiopurina hemato-oncológica/inmunomoduladora de margen estrecho: requiere manejo exclusivo por especialidad y control hematológico.",
        "CPIC TPMT/NUDT15 · ISMP High-Alert · FDA SPL",
        "nivel_1_mbe_direct",
    ),
    "methotrexate": (
        "Fármaco modificador de enfermedad (FAME) / antineoplásico de especialidad: no sustituir automáticamente fuera de protocolo reumatológico u oncológico.",
        "EULAR AR 2024 · ACR · ISMP High-Alert",
        "nivel_1_mbe_direct",
    ),
    "lithium": (
        "Estabilizador del ánimo de margen terapéutico estrecho (0,6–1,2 mEq/L): riesgo elevado de recaída bipolar/suicidio tras retirada y toxicidad renal/SNC por cambios bruscos.",
        "CANMAT / ISBD Bipolar · NICE CG185 · FDA SPL",
        "nivel_1_mbe_direct",
    ),
    "amiodarone": (
        "Antiarrítmico Clase III de vida media ultra-larga (25–100 días) y margen estrecho: su retirada no elimina el efecto de forma inmediata y exige coordinación con cardiología.",
        "ESC FA / Arritmias 2024 · FDA Boxed Warning",
        "nivel_1_mbe_direct",
    ),
    "digoxin": (
        "Digitálico de margen terapéutico estrecho (0,5–0,9 ng/mL): requiere titulación y vigilancia estricta de K+, función renal y ECG.",
        "ESC IC / FA 2024 · FDA SPL · ISMP High-Alert",
        "nivel_1_mbe_direct",
    ),
    "levodopa": (
        "Terapia dopaminérgica esencial en enfermedad de Parkinson: suspenderla bruscamente puede precipitar síndrome parkinsonismo-hiperpirexia o acinesia grave.",
        "MDS Parkinson Guidelines · NICE NG71 · FDA SPL",
        "nivel_1_mbe_direct",
    ),
    "pyridostigmine": (
        "Inhibidor de acetilcolinesterasa vital en Miastenia Gravis: su suspensión precipitada puede desencadenar crisis miasténica respiratoria.",
        "AAN / MGFA Consensus · EMA EPAR",
        "nivel_1_mbe_direct",
    ),
}


def _classify_anchor_with_evidence(
    drug: NormalizedDrug,
    profile: PatientProfileInput | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    clinician_anchors: frozenset[str] | set[str] | None = None,
) -> tuple[AnchorProtectionTier, str, AnchorSourceKind, str, str, EvidencePyramidLevel | None]:
    """Classify anchor tier WITH explicit verifiable evidence (Pascal MBE vs Clinician-Locked)."""
    inn = drug.inn_en
    is_clinician_locked = bool(clinician_anchors and inn in clinician_anchors)
    entry = DRUG_BY_INN_EN.get(inn)
    atc = (entry.atc_code or "").upper() if entry else ""

    base_tier: AnchorProtectionTier = "modifiable"
    base_note = "Fármaco modificable con alternativas equivalentes o de mecanismo complementario disponibles."
    pascal_rationale = ""
    pascal_citation = ""
    pascal_level: EvidencePyramidLevel | None = None

    # 1. Dynamic disease-and-stage anchor resolution FIRST (Ola 1 · v2.34.0)
    dyn = resolve_dynamic_anchor_tier(drug, profile, active_condition_ids) if active_condition_ids else None
    if dyn is not None:
        base_tier, base_note = dyn
        if base_tier == "protected_anchor":
            pascal_rationale = base_note
            pascal_citation = (
                "IDSA AMR 2024 / ensayo MERINO"
                if inn in ("meropenem", "imipenem", "ertapenem")
                else "Guías clínicas MBE según escenario activo"
            )
            pascal_level = "nivel_1_mbe_direct"
    elif (
        profile is not None
        and inn in _PORTAL_HTN_NSBB_INNS
        and profile.hepatic_child_pugh != "child_c"
        and (
            profile.hepatic_child_pugh in ("child_a", "child_b")
            or profile.hepatic_status == "impaired"
        )
    ):
        base_tier = "protected_anchor"
        base_note = (
            "Betabloqueador no selectivo (BBNS) clave en hipertensión portal / profilaxis variceal "
            "(Baveno VII / EASL): no sustituir por betabloqueador β1-selectivo (bisoprolol/metoprolol)."
        )
        pascal_rationale = base_note
        pascal_citation = "Consenso Baveno VII · EASL Cirrosis"
        pascal_level = "nivel_1_mbe_direct"
    elif inn == "nirmatrelvir/ritonavir" and drug.treatment_stage in ("to_start", "starting_weeks"):
        base_tier = "modifiable"
        base_note = (
            "Antiviral agudo de 5 días por iniciar: modificable hacia Remdesivir IV u otra opción sin inhibición "
            "CYP3A4 para proteger terapias ancla."
        )
    elif inn in _PASCAL_ANCHOR_EVIDENCE_BY_INN:
        base_tier = "protected_anchor"
        pascal_rationale, pascal_citation, pascal_level = _PASCAL_ANCHOR_EVIDENCE_BY_INN[inn]
        base_note = pascal_rationale
    elif inn in _PROTECTED_ANCHOR_INNS or atc.startswith(("L01", "L02", "L03", "L04", "J05", "A10A", "C01B", "B01AA")):
        base_tier = "protected_anchor"
        if atc.startswith("A10A") or inn.startswith("insulin"):
            pascal_rationale = (
                "Insulina vital para control glucémico: nunca suspender; resolver conflictos ajustando fármacos "
                "acompañantes y monitorizando glucemia."
            )
            pascal_citation = "ADA Standards of Care 2025 · ISMP High-Alert"
        elif atc.startswith("J05"):
            pascal_rationale = (
                "Terapia antirretroviral / antiviral crónica ancla: mantener supresión viral continua y evitar "
                "resistencias modificando primero el fármaco acompañante."
            )
            pascal_citation = "DHHS / EACS HIV Guidelines · OMS ART"
        elif atc.startswith(("L01", "L02", "L03", "L04")):
            pascal_rationale = (
                "Terapia antineoplásica o inmunomoduladora de especialidad: no sustituir automáticamente fuera de "
                "protocolo oncológico o reumatológico."
            )
            pascal_citation = "NCCN / ESMO / EULAR · ISMP High-Alert"
        elif atc.startswith("C01B"):
            pascal_rationale = (
                "Antiarrítmico de margen terapéutico estrecho: riesgo proarrítmico ante sustituciones sin cardiología; "
                "priorizar ajuste del fármaco acompañante."
            )
            pascal_citation = "ESC Arritmias / FA 2024 · FDA SPL"
        else:
            pascal_rationale = (
                "Terapia de especialidad / margen estrecho clasificada como ancla: priorizar ajustar el fármaco "
                "acompañante antes de modificar este medicamento."
            )
            pascal_citation = "Guías MBE de especialidad · ISMP High-Alert · FDA SPL"
        pascal_level = "nivel_1_mbe_direct"
        base_note = pascal_rationale
    elif (
        drug.discontinuation_class == "never_stop_abruptly"
        or atc.startswith(("N03A", "N06A", "C07", "C09AA", "C09CA", "C09DX", "B01AF", "B01AE", "N05A"))
    ):
        base_tier = "caution_specialist"
        base_note = (
            "Fármaco de mantenimiento con transición supervisada: valorar ajuste o relevo gradual coordinado con especialista."
        )

    if is_clinician_locked:
        if base_tier == "protected_anchor":
            return (
                "protected_anchor",
                f"{pascal_rationale} Confirmado como ancla clave por el médico tratante.",
                "both",
                f"{pascal_rationale} Confirmado adicionalmente como medicamento clave por el médico tratante.",
                f"{pascal_citation} · Anclaje manual del médico",
                pascal_level or "nivel_1_mbe_direct",
            )
        clin_note = (
            "Anclado como medicamento clave por el médico tratante: Pascal protege este fármaco y re-calcula el grafo "
            "resolviendo conflictos sobre los medicamentos acompañantes o mediante vigilancia dirigida."
        )
        return (
            "protected_anchor",
            clin_note,
            "clinician_locked",
            clin_note,
            "Criterio clínico del médico tratante (anclaje manual · 0 % PHI)",
            "nivel_2_protocol_pgx",
        )

    if base_tier == "protected_anchor":
        return (
            "protected_anchor",
            base_note,
            "pascal_guideline",
            pascal_rationale or base_note,
            pascal_citation or "Guías MBE · FDA SPL / EMA EPAR",
            pascal_level or "nivel_1_mbe_direct",
        )

    return (base_tier, base_note, "none", "", "", None)


def _classify_anchor_tier(
    drug: NormalizedDrug,
    profile: PatientProfileInput | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    clinician_anchors: frozenset[str] | set[str] | None = None,
) -> tuple[AnchorProtectionTier, str]:
    tier, note, *_ = _classify_anchor_with_evidence(drug, profile, active_condition_ids, clinician_anchors)
    return tier, note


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

    # Additive inference from regimen anchors (v2.32.0: tagging 1 drug's purpose_code no longer suppresses
    # detecting hypertension_hf, diabetes, transplant, etc. from the remaining untagged drugs in polypharmacy!)
    inns = {d.inn_en for d in drugs}
    def _add_if_missing(code: str) -> None:
        if code in INDICATION_CATALOG and code not in codes:
            codes.append(code)

    if inns & {"mycophenolate", "tacrolimus", "cyclosporine", "sirolimus", "everolimus", "azathioprine"}:
        _add_if_missing("oncology_transplant")
    if {"clarithromycin", "amoxicillin"}.issubset(inns) or {"bismuth subcitrate", "tetracycline"}.issubset(inns):
        _add_if_missing("h_pylori")
    if inns & {"clopidogrel", "prasugrel", "ticagrelor"}:
        _add_if_missing("antiplatelet_cv")
    if inns & {"apixaban", "rivaroxaban", "dabigatran", "edoxaban", "warfarin", "acenocoumarol"}:
        _add_if_missing("anticoagulation")
    if inns & {"metformin", "empagliflozin", "dapagliflozin", "sitagliptin", "linagliptin", "glimepiride", "glibenclamide", "gliclazide", "semaglutide", "insulin glargine"}:
        _add_if_missing("diabetes")
    if inns & {"atorvastatin", "rosuvastatin", "simvastatin", "pravastatin", "pitavastatin"}:
        _add_if_missing("dyslipidemia_cv")
    if inns & {"enalapril", "lisinopril", "ramipril", "losartan", "valsartan", "candesartan", "telmisartan", "amlodipine", "carvedilol", "bisoprolol", "metoprolol", "furosemide", "hydrochlorothiazide", "spironolactone"}:
        _add_if_missing("hypertension_hf")
    if inns & {"amitriptyline", "pregabalin", "gabapentin", "duloxetine"} and "depression_anxiety" not in codes:
        _add_if_missing("neuropathic_pain")
    if inns & {"sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine", "venlafaxine", "mirtazapine"}:
        _add_if_missing("depression_anxiety")
    if inns & {"phenytoin", "carbamazepine", "valproic acid", "levetiracetam", "lamotrigine", "lacosamide"}:
        _add_if_missing("epilepsy_neuralgia")
    if inns & {"quetiapine", "haloperidol", "olanzapine", "risperidone", "lithium", "aripiprazole"}:
        _add_if_missing("psychosis_mood")
    if inns & {"vancomycin", "piperacillin/tazobactam", "meropenem", "cefepime", "ceftriaxone", "linezolid", "ciprofloxacin", "levofloxacin", "clarithromycin", "azithromycin", "amoxicillin", "doxycycline"}:
        _add_if_missing("infection_acute")
    if inns & SYSTEMIC_NSAIDS:
        _add_if_missing("pain_inflammation")
    if (inns & _ALL_PPI_AND_PCAB_INNS) and not ({"h_pylori", "gerd_ulcer", "gastroprotection"} & set(codes)):
        _add_if_missing("gastroprotection")

    labels = [INDICATION_CATALOG[c].clinical_es for c in codes if c in INDICATION_CATALOG]
    return codes[:16], labels[:16]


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
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
) -> _RegimenSimResult:
    """Fast deterministic end-to-end simulation of a complete medication regimen against patient state."""
    override_resolved_pairs = override_resolved_pairs or set()
    override_resolved_mechanisms = override_resolved_mechanisms or set()

    cache_key: _SimCacheKey | None = None
    if sim_cache is not None:
        cache_key = (
            frozenset((d.inn_en, d.confirmed_formulation or "") for d in drugs),
            frozenset(override_resolved_pairs),
            frozenset(override_resolved_mechanisms),
        )
        hit = sim_cache.get(cache_key)
        if hit is not None:
            return hit

    rt = _OPT_RT_CACHES.get()
    interactions, phenoconversions, _pathway_map, _exp = analyze_concomitant_interactions(
        drugs,
        profile,
        biogeog_group=biogeog_group,
        fast_optimizer_mode=True,
        spl_pair_cache=rt.spl_pair_cache if rt is not None else None,
    )
    allergy_alerts = evaluate_allergies_and_excipients(drugs, profile)
    acb_summary = compute_anticholinergic_burden(drugs, profile)
    hosp_safety = evaluate_hospital_safety(drugs, profile, interactions=interactions, anticholinergic_burden=acb_summary, lang=lang)
    if profile.care_goal == "comfort_palliative_let" and hosp_safety is not None:
        from app.engine.longitudinal_rounds import apply_care_goal_palliative_filter

        hosp_safety = apply_care_goal_palliative_filter(hosp_safety, profile, lang=lang)
    organ_load = evaluate_organ_load_profile(drugs, profile, lang=lang)

    edges: list[_SimConflictEdge] = []
    alert_labels_by_drug: dict[str, list[str]] = collections.defaultdict(list)
    all_alert_keys: dict[str, str] = {}
    seen_ddi_pairs: set[frozenset[str]] = set()
    spacing_pairs: dict[frozenset[str], str] = {}

    def _rec_drug_alert(inn: str, msg: str) -> None:
        if msg not in alert_labels_by_drug[inn]:
            alert_labels_by_drug[inn].append(msg)

    major_ddi = 0
    moderate_ddi = 0
    for inter in interactions:
        if inter.actionability_tier not in ("avoid_modify", "adjust_monitor"):
            continue
        inv_sorted = tuple(sorted(set(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])))
        pair = frozenset(inv_sorted[:2])
        if pair in override_resolved_pairs or frozenset(inv_sorted) in override_resolved_pairs:
            continue
        if inter.spacing_solvable and (
            (inter.drug_a_en, "spacing") in override_resolved_mechanisms
            or (inter.drug_b_en, "spacing") in override_resolved_mechanisms
            or (f"space:{'+'.join(inv_sorted)}", "spacing") in override_resolved_mechanisms
        ):
            continue
        seen_ddi_pairs.add(pair)
        if inter.spacing_solvable and len(inv_sorted) == 2:
            spacing_pairs[pair] = inter.title_es
        is_maj = inter.severity == "major"
        if is_maj:
            major_ddi += 1
        else:
            moderate_ddi += 1
        mech = ", ".join(inter.shared_pathways[:2]) if inter.shared_pathways else inter.mechanism_type
        expl = inter.clinical_detail_es or inter.patient_summary_es or inter.title_es
        # Infer clean organ axis tag for problem explanation (P0-1 fix: CYP/fenoconversion != hepatic encephalopathy!)
        mech_low = f"{mech} {inter.title_es}".lower()
        ax = (
            "cardiac_qtc" if any(k in mech_low for k in ("qt", "torsad", "arritm", "bradicard"))
            else ("renal" if any(k in mech_low for k in ("renal", "whammy", "riñón", "nefro", "lra", "litio"))
            else ("gi_bleeding" if any(k in mech_low for k in ("sangrad", "hemorrag", "digestiv", "gástric", "ph ", "inr"))
            else ("hematologic_immune" if any(k in mech_low for k in ("pancitopen", "mielosupres", "agranulocit", "folat", "médula"))
            else ("cns_acb" if any(k in mech_low for k in ("sedac", "seroton", "anticolin", "snc", "caída", "convuls", "epilépt"))
            else ("hepatic" if any(k in mech_low for k in ("hepatotox", "hepátic", "cirros", "bilirrubin", "transaminas", "biliar"))
            else ("pk_cyp_metabolism" if any(k in mech_low for k in ("cyp", "fenoconv", "p-gp", "ugt", "inducc", "inhibic")) else "general"))))))
        )
        if len(inv_sorted) >= 3:
            # Reified multi-drug hyperedge (e.g., Triple Whammy: RAAS + Diuretic + NSAID) — zero dropped drugs!
            prob_id = f"ddi:{'+'.join(inv_sorted)}"
            hyper_id = f"hyper:{prob_id}"
            for inn_leg in inv_sorted:
                edges.append(
                    _SimConflictEdge(
                        edge_id=f"{prob_id}:{inn_leg}",
                        source_id=f"drug:{inn_leg}",
                        target_id=hyper_id,
                        edge_kind="ddi_major" if is_maj else "ddi_moderate",
                        severity="critical" if is_maj else "moderate",
                        label_es=inter.title_es,
                        mechanism_es=mech[:32],
                        involved_drug_inns=inv_sorted,
                        state_node_label_es=inter.title_es[:28],
                        state_node_sublabel_es=f"Síndrome {len(inv_sorted)} fármacos",
                        problem_id=prob_id,
                        is_hyperedge=True,
                        explanation_es=expl,
                        organ_axis=ax,
                        spacing_solvable=inter.spacing_solvable,
                    )
                )
                _rec_drug_alert(inn_leg, inter.title_es)
            all_alert_keys[prob_id] = inter.title_es
        else:
            ekey = f"ddi:{inv_sorted[0]}:{inv_sorted[1]}" if len(inv_sorted) == 2 else f"ddi:{inv_sorted[0]}"
            edges.append(
                _SimConflictEdge(
                    edge_id=ekey,
                    source_id=f"drug:{inv_sorted[0]}",
                    target_id=f"drug:{inv_sorted[-1]}",
                    edge_kind="ddi_major" if is_maj else "ddi_moderate",
                    severity="critical" if is_maj else "moderate",
                    label_es=inter.title_es,
                    mechanism_es=mech,
                    involved_drug_inns=inv_sorted,
                    problem_id=ekey,
                    explanation_es=expl,
                    organ_axis=ax,
                    spacing_solvable=inter.spacing_solvable,
                )
            )
            all_alert_keys[ekey] = inter.title_es
            for inn_leg in inv_sorted:
                _rec_drug_alert(inn_leg, inter.title_es)

    # Mechanism-class gastric-pH safety net (catches ALL PPIs & P-CABs with Mycophenolate mofetil
    # AND ALL acid suppressants with acid-dependent oncology/HIV/antifungals, even if pairwise DDI isn't listed!)
    inns_present = {d.inn_en for d in drugs}
    drug_es_map = {d.inn_en: d.inn_es.split(" (")[0].strip() for d in drugs}
    myco_is_ec_mps = any(
        d.inn_en == "mycophenolate" and d.confirmed_formulation == "mycophenolate_ec_mps"
        for d in drugs
    )
    if "mycophenolate" in inns_present and not myco_is_ec_mps:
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

    # Same-class duplications (unified across all 28+ curated rules + safe homogeneous ATC-4 allowlist!)
    dup_count = 0
    dup_buckets: dict[str, tuple[str, list[str]]] = {}
    for d in drugs:
        for cid, clbl in _dup_groups_for_drug(d.inn_en, d.atc_code, d.inn_es):
            lbl_cur, members_cur = dup_buckets.setdefault(cid, (clbl, []))
            if d.inn_en not in members_cur:
                members_cur.append(d.inn_en)

    for class_id, (class_lbl, members_raw) in dup_buckets.items():
        present_cls = sorted(members_raw)
        if len(present_cls) >= 2:
            dup_count += 1
            prob_id = f"dup:{class_id}:{'+'.join(present_cls)}"
            names_txt = " + ".join(drug_es_map.get(c, c) for c in present_cls)
            lbl = f"Duplicidad terapéutica ({class_lbl}): {names_txt}"
            if len(present_cls) == 2:
                edges.append(
                    _SimConflictEdge(
                        edge_id=prob_id,
                        source_id=f"drug:{present_cls[0]}",
                        target_id=f"drug:{present_cls[1]}",
                        edge_kind="duplication",
                        severity="critical",
                        label_es=lbl,
                        mechanism_es=f"Duplicidad misma clase ({class_lbl})",
                        involved_drug_inns=tuple(present_cls),
                        problem_id=prob_id,
                        explanation_es=f"Coexisten {len(present_cls)} medicamentos de la misma clase ({class_lbl}) sin beneficio aditivo y con mayor riesgo de toxicidad.",
                    )
                )
            else:
                hyper_id = f"hyper:{prob_id}"
                for m_inn in present_cls:
                    edges.append(
                        _SimConflictEdge(
                            edge_id=f"{prob_id}:{m_inn}",
                            source_id=f"drug:{m_inn}",
                            target_id=hyper_id,
                            edge_kind="duplication",
                            severity="critical",
                            label_es=lbl,
                            mechanism_es=f"Duplicidad ({class_lbl})",
                            involved_drug_inns=tuple(present_cls),
                            state_node_label_es=f"Duplicidad {class_lbl}",
                            state_node_sublabel_es=f"{len(present_cls)} fármacos misma clase",
                            problem_id=prob_id,
                            is_hyperedge=True,
                            explanation_es=f"Coexisten {len(present_cls)} fármacos de la misma clase ({class_lbl}). Consolidar en el único agente más seguro.",
                        )
                    )
            all_alert_keys[prob_id] = lbl
            for m_inn in present_cls:
                _rec_drug_alert(m_inn, lbl)

    # Cross-class functional redundancies (v2.32.0: e.g. Omeprazole + Famotidine, GLP-1 + DPP-4i)
    active_drug_inns_set = {d.inn_en for d in drugs}
    for frule in FUNCTIONAL_REDUNDANCY_RULES:
        hits_a = sorted(active_drug_inns_set & frule.group_a_inns)
        hits_b = sorted(active_drug_inns_set & frule.group_b_inns)
        if hits_a and hits_b:
            pair_mems = sorted(set(hits_a + hits_b))
            dup_count += 1
            prob_id = f"dup:{frule.class_id}:{'+'.join(pair_mems)}"
            names_txt = " + ".join(drug_es_map.get(c, c) for c in pair_mems)
            lbl = f"Redundancia funcional ({frule.class_label_es.split(' (')[0]}): {names_txt}"
            edges.append(
                _SimConflictEdge(
                    edge_id=prob_id,
                    source_id=f"drug:{pair_mems[0]}",
                    target_id=f"drug:{pair_mems[1]}",
                    edge_kind="duplication",
                    severity="major" if frule.severity == "major" else "moderate",
                    label_es=lbl,
                    mechanism_es=f"Redundancia funcional ({frule.class_label_es.split(' (')[0]})",
                    involved_drug_inns=tuple(pair_mems),
                    problem_id=prob_id,
                    organ_axis="gi_bleeding" if frule.class_id == "acid_suppression_dual" else "general",
                    explanation_es=(
                        f"Coexisten dos agentes sobre el mismo eje terapéutico ({names_txt}): "
                        f"{frule.guideline_anchor_es}."
                    ),
                )
            )
            all_alert_keys[prob_id] = lbl
            for m_inn in pair_mems:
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

    # Organ / Age / Pregnancy / Stratum contraindications from cached per-INN posology checks
    organ_contra = 0
    organ_contra_inns: set[str] = set()
    seen_contra_inns: set[str] = set()
    for d_item in drugs:
        if not d_item.resolved or d_item.inn_en in seen_contra_inns:
            continue
        seen_contra_inns.add(d_item.inn_en)
        is_contra, raw_reason, ref_inn_es = _get_posology_contra(d_item, profile, lang)
        is_beers_monotherapy_node = False
        # v2.46.0 P0 + v2.52.1 P1/P2: unified G5 pediatric / pregnancy (T1-T3) / lactation / frail-Beers enforcement!
        if not is_contra:
            from app.data.cyp_phenoconversion import LACTATION_ALERTS_ES, PREGNANCY_ALERTS_ES
            from app.data.organ_severity_taxonomy import (
                classify_lactation_alert_tier,
                classify_pediatric_alert_tier,
                classify_pregnancy_alert_tier,
            )

            tri = getattr(profile, "pregnancy_trimester", "unspecified") or "unspecified"
            if profile.pregnant:
                if d_item.inn_en in ("apixaban", "rivaroxaban", "dabigatran", "edoxaban"):
                    is_contra = True
                    raw_reason = "ACOD contraindicado/evitar en embarazo; guías ASH/ESC/ACOG recomiendan transición a HBPM (enoxaparina)"
                    ref_inn_es = d_item.inn_es
                elif tri == "t3" and d_item.inn_en in (
                    "ibuprofen", "naproxen", "diclofenac", "ketorolac", "celecoxib",
                    "meloxicam", "etoricoxib", "dexketoprofen", "ketoprofen", "metamizole", "indomethacin", "piroxicam",
                ):
                    is_contra = True
                    raw_reason = "CONTRAINDICADO en 3.er trimestre (T3 · ≥28–30 sem): riesgo de cierre prematuro del conducto arterioso y oligohidramnios (FDA/EMA)"
                    ref_inn_es = d_item.inn_es
                elif tri == "t1" and d_item.inn_en in ("methimazole", "carbimazole"):
                    is_contra = True
                    raw_reason = "1.er trimestre (T1): evitar metimazol/carbimazol por embriopatía tiroidea; guías ATA/ACOG prefieren propiltiouracilo en T1"
                    ref_inn_es = d_item.inn_es
                elif tri in ("t2", "t3") and d_item.inn_en in ("doxycycline", "tetracycline", "minocycline"):
                    is_contra = True
                    raw_reason = "2.º–3.er trimestre (T2–T3): tetraciclinas contraindicadas por tinción dental y depósito óseo fetal"
                    ref_inn_es = d_item.inn_es
                elif classify_pregnancy_alert_tier(d_item.inn_en, in_pregnancy_alerts_dict=(d_item.inn_en in PREGNANCY_ALERTS_ES)) == "contraindicated_avoid":
                    is_contra = True
                    raw_reason = PREGNANCY_ALERTS_ES.get(d_item.inn_en) or "Contraindicado durante el embarazo por riesgo fetal/teratogenicidad (FDA/EMA)"
                    ref_inn_es = d_item.inn_es
            elif profile.lactating:
                if d_item.inn_en in ("apixaban", "rivaroxaban", "dabigatran", "edoxaban", "methotrexate"):
                    is_contra = True
                    raw_reason = (
                        "Estrictamente contraindicado en lactancia materna (riesgo citotóxico en el lactante)"
                        if d_item.inn_en == "methotrexate"
                        else "ACOD evitado en lactancia materna; guías ASH/ESC/LactMed recomiendan HBPM (enoxaparina) o warfarina"
                    )
                    ref_inn_es = d_item.inn_es
                elif d_item.inn_en in ("codeine", "tramadol", "diazepam", "amiodarone", "lithium"):
                    is_contra = True
                    raw_reason = LACTATION_ALERTS_ES.get(d_item.inn_en) or "Alto riesgo en lactancia materna (FDA Boxed / LactMed); valorar alternativa compatible"
                    ref_inn_es = d_item.inn_es
                elif classify_lactation_alert_tier(d_item.inn_en, in_lactation_alerts_dict=(d_item.inn_en in LACTATION_ALERTS_ES)) == "contraindicated_avoid":
                    is_contra = True
                    raw_reason = LACTATION_ALERTS_ES.get(d_item.inn_en) or "Contraindicado durante la lactancia materna (FDA/EMA/LactMed)"
                    ref_inn_es = d_item.inn_es
            elif profile.age_band == "0-17":
                if classify_pediatric_alert_tier(d_item.inn_en, profile.pediatric_sub_band) == "contraindicated_avoid":
                    is_contra = True
                    raw_reason = (
                        "FDA Boxed Warning: contraindicado en menores de 12 años por riesgo de depresión respiratoria dependiente de CYP2D6"
                        if d_item.inn_en in ("codeine", "tramadol")
                        else "Contraindicado en el grupo etario pediátrico del paciente (FDA Boxed / EMA SmPC / AAP)"
                    )
                    ref_inn_es = d_item.inn_es
            elif profile.age_band in ("65-79", "80+") and (
                profile.is_frail_older_adult or profile.has_known_ckd or profile.age_band == "80+"
            ):
                _beers_mono_es: dict[str, str] = {
                    "glibenclamide": "Criterio AGS Beers / STOPP (adulto mayor / ERC): alto riesgo de hipoglucemia severa prolongada; valorar gliclazida o iDPP-4 (linagliptina).",
                    "glyburide": "Criterio AGS Beers / STOPP (adulto mayor / ERC): alto riesgo de hipoglucemia severa prolongada; valorar gliclazida o iDPP-4.",
                    "oxybutynin": "Criterio AGS Beers (ACB 3): riesgo de delirium, caídas y deterioro cognitivo en adulto mayor; valorar mirabegrón/vibegrón (ACB 0).",
                    "diphenhydramine": "Criterio AGS Beers (ACB 3): sedación intensa y delirium en ≥65 años; valorar antihistamínico 2.ª gen no sedante (bilastina/loratadina).",
                    "chlorpheniramine": "Criterio AGS Beers (1.ª gen · ACB 3): sedación y caídas en adulto mayor; valorar antihistamínico 2.ª gen no sedante.",
                    "hydroxyzine": "Criterio AGS Beers (ACB 3 + QTc): sedación, caídas y riesgo QTc en adulto mayor; valorar alternativa sin carga anticolinérgica.",
                    "diazepam": "Criterio AGS Beers: benzodiacepina de vida media muy larga (>100 h) con caídas en adulto mayor; valorar deprescripción o LOT (lorazepam).",
                    "ketorolac": "Criterio AGS Beers: alto riesgo de hemorragia GI y LRA en adulto mayor; evitar o sustituir por analgesia no AINE.",
                    "piroxicam": "Criterio AGS Beers: AINE de vida media prolongada con alto riesgo de sangrado GI y LRA en adulto mayor.",
                }
                if d_item.inn_en in _beers_mono_es:
                    is_contra = True
                    is_beers_monotherapy_node = True
                    raw_reason = _beers_mono_es[d_item.inn_en]
                    ref_inn_es = d_item.inn_es
        # v2.56.0 (DM4 fix): Catch explicit declared Class III / absolute disease-drug contraindications at baseline
        # (e.g. Pioglitazone / Verapamil / Diltiazem in declared HFrEF, DOAC in declared Mechanical Valve)
        if not is_contra and rt is not None and rt.declared_condition_ids:
            _BASELINE_DECLARED_CONTRA_RULE_IDS = frozenset(
                {
                    "hfref_forbid_class_iii_harm",
                    "hfref_no_non_dhp_ccb",
                    "mech_valve_no_doac",
                    "cdiff_no_loperamide",
                    "myasthenia_forbid_nmj_blockers",
                }
            )
            for d_cid in rt.declared_condition_ids:
                c_spec = CLINICAL_CONDITION_SPECS.get(d_cid)
                if not c_spec:
                    continue
                for h_rule in c_spec.hard_contraindications:
                    if (
                        h_rule.rule_id in _BASELINE_DECLARED_CONTRA_RULE_IDS
                        and not h_rule.applies_when_source_inns
                        and d_item.inn_en in h_rule.blocked_inns
                    ):
                        is_contra = True
                        raw_reason = f"{c_spec.short_chip_es}: {h_rule.reason_es}"
                        ref_inn_es = d_item.inn_es
                        break
                if is_contra:
                    break
        if not is_contra:
            continue
        reason = raw_reason or "Contraindicado en el perfil actual"
        reason_low = reason.lower()
        if "farmacogen" in reason_low:
            continue  # already tracked under PGx
        organ_contra += 1
        organ_contra_inns.add(d_item.inn_en)
        ekey = f"organ_contra:{d_item.inn_en}"
        # Language-independent structured contraindication axis classifier (ES/EN/PT-safe · Ola 3 v2.37.0)
        from app.data.organ_severity_taxonomy import classify_contraindication_axis

        state_id, state_lbl, org_ax_c = classify_contraindication_axis(d_item.inn_en, profile, reason)
        if is_beers_monotherapy_node:
            lbl = f"Adecuación Beers / Órgano: {ref_inn_es.split(' (')[0]} ({_trim_word_boundary(reason, 96)})"
            edge_sev = "critical" if (profile.renal_status == "severe_ckd" and d_item.inn_en in ("glibenclamide", "glyburide", "ketorolac", "piroxicam")) else "major"
        else:
            lbl = f"Contraindicado en perfil: {ref_inn_es.split(' (')[0]} ({_trim_word_boundary(reason, 96)})"
            edge_sev = "critical"
        edges.append(
            _SimConflictEdge(
                edge_id=ekey,
                source_id=f"drug:{d_item.inn_en}",
                target_id=state_id,
                edge_kind="organ_4axis",
                severity=edge_sev,
                label_es=lbl,
                mechanism_es=state_lbl,
                involved_drug_inns=(d_item.inn_en,),
                state_node_label_es=state_lbl,
                state_node_sublabel_es="Estado del paciente",
                organ_axis=org_ax_c,
            )
        )
        all_alert_keys[ekey] = lbl
        _rec_drug_alert(d_item.inn_en, lbl)

    # 4-Axis Hospital Safety findings (critical, major, AND moderate renal/hepatic adjustments + all multi-drug hyperedges!)
    hosp_crit = 0
    hosp_maj = 0
    hosp_mod = 0
    if hosp_safety:
        nutr_set = set(profile.nutritional_flags or [])
        nutr_sub = (
            "Albúmina / Desnutrición"
            if ("hypoalbuminemia_malnutrition" in nutr_set and not (nutr_set & {"enteral_tube_sng_peg", "parenteral_nutrition_tpn", "npo_fasting"}))
            else "SNG · NPT · NPO · Albúmina"
        )
        axis_node_meta = {
            "renal": ("state:hosp_renal", "Eje Renal (4-Ejes)", "Depuración / TFGe", "renal"),
            "hepatic": ("state:hosp_hepatic", "Eje Hepático (4-Ejes)", "Child-Pugh / Biliar", "hepatic"),
            "metabolic_electrolyte": ("state:hosp_metabolic", "Eje Metabólico / Electrolitos", "Electrolitos / Glucemia / QTc", "metabolic_electrolyte"),
            "nutritional_route": ("state:hosp_nutrition", "Eje Nutrición / Vía", nutr_sub, "nutritional_route"),
        }
        moderate_hosp_labels_by_drug: dict[str, list[str]] = collections.defaultdict(list)
        for hf in hosp_safety.findings:
            if hf.severity not in ("critical", "major", "moderate"):
                continue
            inn_h = hf.drug_inn_en
            if inn_h and (inn_h, hf.mechanism_code) in override_resolved_mechanisms:
                continue
            if not inn_h and (
                (hf.finding_id, hf.mechanism_code) in override_resolved_mechanisms
                or ("*", hf.mechanism_code) in override_resolved_mechanisms
            ):
                continue
            ekey = hf.finding_id
            mech_short = _HOSPITAL_MECHANISM_SHORT_ES.get(hf.mechanism_code, "Alerta 4-Ejes")
            st_id, st_lbl, st_sub, org_ax = axis_node_meta[hf.axis]
            if hf.axis == "metabolic_electrolyte" and ("qtc" in (hf.mechanism_code or "").lower() or "torsad" in (hf.title_es or "").lower()):
                org_ax = "cardiac_qtc"
            # Deduplicate renal/hepatic findings already counted in organ_contra_inns BEFORE incrementing
            # hosp_crit / hosp_maj so contraindicated drugs never double-count (+45 + +40) in total_risk_score!
            if hf.severity in ("critical", "major") and inn_h and inn_h in organ_contra_inns and hf.axis in ("renal", "hepatic"):
                all_alert_keys[ekey] = hf.title_es
                _rec_drug_alert(inn_h, hf.title_es)
                continue
            if hf.severity == "critical":
                hosp_crit += 1
            elif hf.severity == "major":
                hosp_maj += 1
            else:
                hosp_mod += 1
            if hf.severity == "moderate":
                # Track ALL 11 moderate 4-axis mechanisms (CKD, hepatic, hypokalemia, hypomagnesemia, QTc,
                # obesity, malnutrition, TPN lipids/IFALD, dysphagia, HD non-dialyzable) in counts & per-drug
                # warnings without flooding baseline graph edges, so NO candidate with a moderate 4-axis trap
                # is ever misrated "Óptima (0 cruces)"!
                all_alert_keys[ekey] = hf.title_es
                if inn_h:
                    if hf.title_es not in moderate_hosp_labels_by_drug[inn_h]:
                        moderate_hosp_labels_by_drug[inn_h].append(hf.title_es)
                for x_inn in (hf.involved_drugs_en or []):
                    if x_inn in inns_present and hf.title_es not in moderate_hosp_labels_by_drug[x_inn]:
                        moderate_hosp_labels_by_drug[x_inn].append(hf.title_es)
                continue
            all_alert_keys[ekey] = hf.title_es
            if inn_h:
                _rec_drug_alert(inn_h, hf.title_es)
                edges.append(
                    _SimConflictEdge(
                        edge_id=ekey,
                        source_id=f"drug:{inn_h}",
                        target_id=st_id,
                        edge_kind="organ_4axis",
                        severity=hf.severity,
                        label_es=hf.title_es,
                        mechanism_es=mech_short,
                        involved_drug_inns=(inn_h,),
                        state_node_label_es=st_lbl,
                        state_node_sublabel_es=st_sub,
                        problem_id=ekey,
                        explanation_es=hf.clinical_detail_es,
                        organ_axis=org_ax,
                    )
                )
            else:
                # Multi-drug or 0-drug hospital syndrome (eliminates ALL 4 ghost hyperedges!)
                inv_en = [x for x in (hf.involved_drugs_en or []) if x in inns_present]
                if not inv_en and hf.mechanism_code == "synergistic_aki_vanco_piptazo" and "vancomycin" in inns_present and "piperacillin/tazobactam" in inns_present:
                    inv_en = ["vancomycin", "piperacillin/tazobactam"]
                if len(inv_en) == 2 and hf.mechanism_code in ("synergistic_aki_vanco_piptazo", "pyroglutamic_acidosis_5oxoproline"):
                    edges.append(
                        _SimConflictEdge(
                            edge_id=ekey,
                            source_id=f"drug:{inv_en[0]}",
                            target_id=f"drug:{inv_en[1]}",
                            edge_kind="organ_4axis",
                            severity=hf.severity,
                            label_es=hf.title_es,
                            mechanism_es=mech_short,
                            involved_drug_inns=tuple(inv_en),
                            problem_id=ekey,
                            explanation_es=hf.clinical_detail_es,
                            organ_axis=org_ax,
                        )
                    )
                    for x_inn in inv_en:
                        _rec_drug_alert(x_inn, hf.title_es)
                elif inv_en:
                    # Project spoke edges from EVERY contributing drug to the organ/state node sharing problem_id!
                    for x_inn in inv_en:
                        edges.append(
                            _SimConflictEdge(
                                edge_id=f"{ekey}:{x_inn}",
                                source_id=f"drug:{x_inn}",
                                target_id=st_id,
                                edge_kind="organ_4axis",
                                severity=hf.severity,
                                label_es=hf.title_es,
                                mechanism_es=mech_short,
                                involved_drug_inns=tuple(inv_en),
                                state_node_label_es=st_lbl,
                                state_node_sublabel_es=st_sub,
                                problem_id=ekey,
                                is_hyperedge=len(inv_en) >= 2,
                                explanation_es=hf.clinical_detail_es,
                                organ_axis=org_ax,
                            )
                        )
                        _rec_drug_alert(x_inn, hf.title_es)
                elif drugs:
                    # 0-drug prophylaxis gap (e.g. refeeding_thiamine_prophylaxis)
                    edges.append(
                        _SimConflictEdge(
                            edge_id=ekey,
                            source_id=f"drug:{drugs[0].inn_en}",
                            target_id=st_id,
                            edge_kind="organ_4axis",
                            severity=hf.severity,
                            label_es=hf.title_es,
                            mechanism_es=mech_short,
                            involved_drug_inns=(),
                            state_node_label_es=st_lbl,
                            state_node_sublabel_es=st_sub,
                            problem_id=ekey,
                            explanation_es=hf.clinical_detail_es,
                            organ_axis=org_ax,
                        )
                    )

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
                        problem_id=ekey,
                        explanation_es=f"{d.inn_es.split(' (')[0]} aporta ACB={sc} (total={acb_total} ≥3 en adulto mayor), elevando el riesgo de confusión, delirio, caídas y retención urinaria.",
                        organ_axis="cns_acb",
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
        + hosp_mod * 7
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
        hospital_4axis_moderate=hosp_mod,
        acb_total=acb_total,
    )
    sim_res = _RegimenSimResult(
        counts=counts,
        edges=edges,
        alert_labels_by_drug=dict(alert_labels_by_drug),
        all_alert_keys=all_alert_keys,
        organ_load=organ_load,
        spacing_solvable_pairs=spacing_pairs,
        moderate_hosp_labels_by_drug=dict(moderate_hosp_labels_by_drug) if "moderate_hosp_labels_by_drug" in locals() else {},
    )
    if sim_cache is not None and cache_key is not None:
        sim_cache[cache_key] = sim_res
    return sim_res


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
    profile: PatientProfileInput | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    source_inn_en: str | None = None,
) -> tuple[str, str | None, int]:
    """Return (mbe_basis_es, grade_es, mbe_bonus_score) aligned to current patient age, sex, pregnancy & active diseases."""
    roles = DRUG_GUIDELINE_ROLES_MULTI.get(inn_en, ())
    country = COUNTRIES.get(country_iso2.upper())
    country_tag = country.name_es if country else country_iso2.upper()
    cond_set = set(active_condition_ids or [])

    # Disease-specific & OTC/symptomatic clinical guardrails (v2.46.0: prevents pediatric/ADHD leaks onto adults!)
    if source_inn_en in ("phenylephrine", "pseudoephedrine") and inn_en in ("beclometasone", "ciclesonide"):
        return (
            f"Corticoide intranasal sin efecto presor y de mínima dependencia CYP3A4 (compatible incluso con eritromicina, claritromicina o ritonavir · ARIA 2024 · ESC HTA · {country_tag}).",
            "ARIA 2024 · Nasal no-CYP3A4",
            16,
        )
    if source_inn_en in ("phenylephrine", "pseudoephedrine") and inn_en in ("mometasone", "fluticasone", "budesonide"):
        return (
            f"Corticoide intranasal de 1.ª línea para congestión nasal sin efecto presor sobre la PA (ARIA 2024 · sin inhibidores potentes CYP3A4 · {country_tag}).",
            "ARIA 2024 · 1.ª línea nasal",
            15,
        )
    if "h_pylori" in active_disease_codes and inn_en in ("famotidine", "almagate", "sodium alginate"):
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
    if inn_en == "sodium alginate":
        return (
            f"Barrera física antirreflujo sin alterar pH gástrico ni CYP (ACG GERD · vigilar carga de sodio en IC-FEr, cirrosis/ascitis o ERC grave · {country_tag}).",
            "Barrera física ACG",
            10,
        )
    if inn_en in ("phenylephrine", "pseudoephedrine") and (profile is None or profile.age_band != "0-17"):
        return (
            f"Descongestionante simpaticomimético oral presor: evitar en HTA, cardiopatía o polifarmacia con antihipertensivos/ATC; priorizar lavado nasal salino, corticoide intranasal sin choque CYP3A4 o antihistamínico 2.ª gen. (ESC HTA 2024 · ARIA 2024 · FDA SPL · {country_tag}).",
            "Evitar presor OTC (ESC/ARIA)",
            -25,
        )
    if inn_en in ("chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "doxylamine", "promethazine", "hydroxyzine") and (
        profile is None or profile.age_band != "0-17"
    ):
        return (
            f"Antihistamínico H1 de 1.ª generación sedante/anticolinérgico: guías ARIA 2024 y seguridad clínica recomiendan preferir 2.ª generación no sedante (desloratadina, bilastina, fexofenadina, cetirizina, loratadina · {country_tag}).",
            "Preferir 2.ª gen. (ARIA 2024)",
            -20,
        )
    if "neuropathic_pain" in active_disease_codes and inn_en in ("duloxetine", "pregabalin", "gabapentin", "nortriptyline"):
        return (
            f"1.ª línea MBE en dolor neuropático (NeuPSIG / NICE / Guía clínica {country_tag}) con menor carga anticolinérgica que amitriptilina.",
            "1.ª línea Dolor Neuropático",
            18,
        )

    target_gids: set[str] = set()
    for dc in active_disease_codes:
        target_gids.update(_DISEASE_TO_GUIDELINE_IDS.get(dc, ()))

    is_ped = bool(profile and profile.age_band == "0-17")
    is_preg_or_lact = bool(profile and (profile.pregnant or profile.lactating))
    is_female = bool(profile and profile.sex == "female")
    is_male = bool(profile and profile.sex == "male")
    has_tb_or_hiv_ctx = bool(
        cond_set & {"tuberculosis_active_rize", "hiv_art_core"}
        or any(dc in ("hiv_tb", "tuberculosis", "hiv") for dc in active_disease_codes)
    )
    has_onco_ctx = "oncology_transplant" in active_disease_codes or bool(
        cond_set & {"oncology_fluoropyrimidine", "transplant_cni_mtor"}
    )

    def _is_role_context_compatible(r_obj: object, gid_val: str) -> bool:
        lbl_low = (
            f"{getattr(r_obj, 'treatment_line_label_es', '')} "
            f"{getattr(r_obj, 'guideline_short_es', '')} "
            f"{getattr(r_obj, 'clinical_context_es', '')}"
        ).lower()
        # 1. Never leak pediatric / ADHD guideline onto adults!
        if gid_val == "pediatrics_acute_stewardship_who_aap" and not is_ped:
            return False
        # 2. Never leak obstetric/gestational roles onto non-pregnant/non-lactating patients (especially men!)
        if not is_preg_or_lact and any(tok in lbl_low for tok in ("embaraz", "gestac", "preeclamps", "obstétric", "obstetric")):
            return False
        if gid_val == "womens_health_contraception_menopause_who_ims" and is_male:
            return False
        # 3. Never leak male LUTS / prostate roles onto female patients
        if gid_val == "urology_bph_oab_eau_aua" and is_female and any(tok in lbl_low for tok in ("luts", "hpb", "próstat", "prostat", "male")):
            return False
        # 4. Never leak TB-MDR / BPaLM (e.g. moxifloxacin/linezolid) onto non-TB infections when another role exists
        if gid_val in ("hiv_tb_who_consolidated", "tb_mdr_malaria_tropical_who") and not has_tb_or_hiv_ctx:
            if any(
                (getattr(other, "guideline_id", "") or "") not in ("hiv_tb_who_consolidated", "tb_mdr_malaria_tropical_who", "pediatrics_acute_stewardship_who_aap")
                for other in roles
            ):
                return False
        # 5. Never leak oncology roles onto non-oncology patients when a non-oncology role exists
        if gid_val == "oral_oncology_targeted_esmo_asco_fda" and not has_onco_ctx:
            if any(
                (getattr(other, "guideline_id", "") or "") not in ("oral_oncology_targeted_esmo_asco_fda", "pediatrics_acute_stewardship_who_aap")
                for other in roles
            ):
                return False
        # 6. Never leak ophthalmic glaucoma EGS onto systemic drugs (e.g. acetazolamide/ofloxacin) if non-ophthalmic role exists
        if gid_val == "ophthalmology_glaucoma_egs_aao" and inn_en in ("acetazolamide", "ofloxacin", "atropine"):
            if any(
                (getattr(other, "guideline_id", "") or "") != "ophthalmology_glaucoma_egs_aao"
                for other in roles
            ):
                return False
        return True

    best_role = None
    best_select_score = -999
    best_bonus = 0
    for r in roles:
        gid = getattr(r, "guideline_id", "") or ""
        if not _is_role_context_compatible(r, gid):
            continue
        g_obj = GUIDELINE_BY_ID.get(gid)
        matches_disease = bool(target_gids and gid in target_gids)
        line_code = getattr(r, "treatment_line_code", "")
        # Separate ranking penalty (`mbe_bonus`) from citation relevance (`select_score`) so active-disease
        # `avoid_caution` (e.g. moxifloxacin OMS Watch in infection_acute) ALWAYS beats unrelated TB-MDR!
        if line_code == "avoid_caution":
            rank_bonus = -25
            select_score = (40 if matches_disease else 0) + 1
        else:
            rank_bonus = 14 if line_code in ("first_line", "first_line_comorbidity") else (8 if line_code == "second_line" else 3)
            if matches_disease:
                rank_bonus += 10
            select_score = (40 if matches_disease else 0) + (
                14 if line_code in ("first_line", "first_line_comorbidity") else (8 if line_code == "second_line" else 4)
            )
        if select_score > best_select_score:
            best_select_score = select_score
            best_bonus = rank_bonus
            best_role = (r, g_obj, matches_disease)

    if best_role:
        r, g_obj, matches_disease = best_role
        line_lbl = getattr(r, "treatment_line_label_es", "Guía vigente")
        grade = getattr(r, "recommendation_grade_es", None) or "Guía MBE"
        # v2.46.0: Prefer specific `r.guideline_short_es` over broad umbrella `g_obj.organization`
        # (prevents umbrella packs like "AAP · NICE NG87 (TDAH)" from leaking onto unrelated drugs!)
        short_es = (getattr(r, "guideline_short_es", "") or "").strip()
        if short_es:
            has_year = bool(re.search(r"\b20\d{2}\b", short_es))
            org = f"{short_es} ({g_obj.evidence_year})" if (g_obj and not has_year) else short_es
        else:
            org = f"{g_obj.organization} ({g_obj.evidence_year})" if g_obj else "Guía clínica"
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
    action_type: str = "switch_drug",
) -> str | None:
    """Return explicit CPIC / FDA PGx / AEMPS pharmacogenetic backing for source & candidate drugs.

    v2.32.0:
    - Cross-checks BOTH `CURATED_CPIC_BY_DRUG` AND `ENZYME_ROLES_BY_DRUG` so candidates that metabolize via
      the same CYP pathway (e.g. Amitriptyline -> Duloxetine on CYP2D6) NEVER falsely claim "evita la dependencia"!
    - Deprescribing / pause / formulation_switch actions never print inappropriate UM dose-escalation snippets.
    """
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
        cand_genes = set(p.gene for p in cand_pairs)
        # Also detect metabolic substrate/inhibitor overlap directly from ENZYME_ROLES_BY_DRUG!
        cand_enz_genes = {
            e.enzyme.split(" ")[0].upper()
            for e in ENZYME_ROLES_BY_DRUG.get(cand_inn, ())
            if e.role in ("substrate", "inhibitor")
        }
        all_cand_pathways = cand_genes | cand_enz_genes
        if src_pairs:
            top_src = src_pairs[0]
            genes_str = "/".join(src_genes[:2])
            decl_hit = next(
                (f"{g} {declared_pgx[g][0]} ({declared_pgx[g][1]})" for g in src_genes if g in declared_pgx),
                None,
            )
            decl_prefix = f"PGx declarado {decl_hit} · " if decl_hit else ""
            overlap = sorted(set(src_genes) & all_cand_pathways)
            if not overlap:
                return (
                    f"{decl_prefix}CPIC Nivel {top_src.cpic_level} ({genes_str}): evita la dependencia farmacogenética "
                    f"de {DRUG_BY_INN_EN[src_inn].inn_es.split(' (')[0] if src_inn in DRUG_BY_INN_EN else src_inn} "
                    f"(menor variabilidad interindividual · CPIC CC0 / FDA PGx / AEMPS)."
                )
            ov_str = "/".join(overlap[:2])
            cand_has_cpic = bool(set(overlap) & cand_genes)
            if cand_has_cpic:
                return (
                    f"{decl_prefix}CPIC Nivel {top_src.cpic_level} ({ov_str}): esta alternativa aún comparte vía farmacogenética "
                    f"{ov_str}; valorar genotipo o ajuste por guía CPIC / FDA PGx si se dispone."
                )
            return (
                f"{decl_prefix}Vía compartida ({ov_str}): esta alternativa aún emplea {ov_str} en su metabolismo/inhibición "
                f"(evita solo el resto de vías de {DRUG_BY_INN_EN[src_inn].inn_es.split(' (')[0] if src_inn in DRUG_BY_INN_EN else src_inn}); vigilar fenoconversión."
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
    if action_type in ("deprescribe", "pause_temporary"):
        src_es = DRUG_BY_INN_EN[src_inn].inn_es.split(" (")[0] if src_inn in DRUG_BY_INN_EN else src_inn
        return (
            f"{decl_prefix}CPIC Nivel {top_src.cpic_level} ({genes_str}): retirar/desescalar {src_es} elimina "
            f"simultáneamente la variabilidad farmacogenética y fenoconversión sobre {genes_str} (CPIC CC0)."
        )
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
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    trace_ledger: SuppressedCandidateLedger | None = None,
    preferred_local_inns: set[str] | None = None,
    stocked_local_inns: set[str] | None = None,
    external_condition_lines: list[ExternalConditionAlternativeLineInput] | None = None,
) -> list[str]:
    """Gather clean candidate INNs through the Single Admissibility Gate (G1–G4)."""
    src_inn = source_drug.inn_en
    candidates: list[str] = []
    excl_set = excluded_inns or set()
    seen: set[str] = set(active_inns) | {src_inn} | excl_set
    cond_ids: list[ClinicalConditionCode] = list(active_condition_ids or [])
    ext_priority_inns: set[str] = set()

    src_dup_ids: set[str] = {cid for cid, _clbl in _dup_groups_for_drug(src_inn)}
    occupied_dup_ids: set[str] = set()
    for other_inn in active_inns:
        if other_inn == src_inn:
            continue
        for cid, _clbl in _dup_groups_for_drug(other_inn):
            # Only block introducing a NEW duplication class; pre-existing same-class duplications
            # (e.g. omeprazole + esomeprazole) must allow clean sibling replacements (pantoprazole/rabeprazole)
            # while the duplication step retires the redundant duplicate!
            if cid not in src_dup_ids:
                occupied_dup_ids.add(cid)

    blocked_by_state = compute_blocked_by_state(profile, source_inn=src_inn)
    base_acb_sum = sum(ACB_SCORE_BY_INN.get(i, 0) for i in active_inns)

    # Active patient strata so STRATUM_RULES_BY_INN ONLY proposes switches matching the patient's live state!
    active_strata: set[str] = set()
    if profile.renal_status in ("moderate_ckd", "severe_ckd"):
        active_strata.add(profile.renal_status)
    if profile.renal_context != "none":
        active_strata.add(profile.renal_context)
    if profile.hepatic_child_pugh != "none":
        active_strata.add(profile.hepatic_child_pugh)
    elif profile.hepatic_status == "impaired":
        active_strata.add("hepatic_impaired")
    active_strata.update(profile.metabolic_flags or [])
    active_strata.update(profile.nutritional_flags or [])

    def _add(cand: str | None, *, from_external_bridge: bool = False) -> None:
        if not cand or cand in seen or cand not in DRUG_BY_INN_EN:
            return
        entry = DRUG_BY_INN_EN[cand]
        atc = (entry.atc_code or "").upper()
        if (
            not from_external_bridge
            and any(atc.startswith(p) for p in _SPECIALIST_LOCKED_ATC_PREFIXES)
            and cand not in ("heparin", "enoxaparin", "remdesivir", "dolutegravir", "bictegravir", "doravirine")
        ):
            return
        cand_dup_ids = {cid for cid, _clbl in _dup_groups_for_drug(cand, atc, entry.inn_es)}
        verdict = evaluate_candidate_admissibility(
            source_inn=src_inn,
            candidate_inn=cand,
            profile=profile,
            active_inns=active_inns,
            active_condition_ids=cond_ids,
            excluded_inns=excl_set,
            require_or_equivalence=False,
            require_local_available=False,
            check_class_ddi_partners=True,
            occupied_dup_ids=occupied_dup_ids,
            cand_dup_ids=cand_dup_ids,
            blocked_by_state_precomputed=blocked_by_state,
            base_acb_sum=base_acb_sum,
        )
        if not verdict.admissible:
            if trace_ledger is not None:
                trace_ledger.record(
                    source_inn_en=src_inn,
                    candidate_inn_en=cand,
                    origin_lane="level_1_portfolio" if from_external_bridge else "level_0_direct",
                    verdict=verdict,
                )
            return
        # Pre-check cached posology contraindication against active profile (blocks Vibegron/Zoledronic/etc. in O(1)!)
        cand_nd = _make_normalized_drug(cand, "es", base_drug=source_drug)
        is_c_contra, raw_c_reason, _ = _get_posology_contra(cand_nd, profile, "es")
        if is_c_contra and "farmacogen" not in (raw_c_reason or "").lower():
            return
        seen.add(cand)
        candidates.append(cand)
        if from_external_bridge:
            ext_priority_inns.add(cand)

    # 0. External Pascal Clínico / MBE Drawer 2nd-3rd-line escalation candidates FIRST (v2.56.0 · strictly G1-G4!)
    if external_condition_lines:
        norm_ext = normalize_external_condition_lines(external_condition_lines, active_inns, active_inns)
        for ext_cand, _ext_ln in get_external_candidates_for_source(norm_ext, src_inn, active_inns):
            _add(ext_cand, from_external_bridge=True)

    # 1. Explicit hospital 4-axis & enteral tube alternatives FIRST (ONLY for active patient strata!)
    if "enteral_tube_sng_peg" in (profile.nutritional_flags or []):
        tube_alt = ENTERAL_TUBE_ALTERNATIVES_MAP.get(src_inn)
        if tube_alt and tube_alt.replacement_inn_en:
            _add(tube_alt.replacement_inn_en)
    for srule in STRATUM_RULES_BY_INN.get(src_inn, []):
        if srule.suggested_switch_inn_en and srule.stratum_key in active_strata:
            _add(srule.suggested_switch_inn_en)

    # 2. Cross-mechanism same-function groups (DHP vs non-DHP CCBs strictly separated!)
    group_ids = list(_FUNC_GROUPS_BY_INN.get(src_inn, []))
    # v2.56.0 (NP4 fix): When neuropathic_pain is active WITHOUT depression_anxiety, do NOT pull pure depression
    # SSRIs (fluoxetine/fluvoxamine/vortioxetine) for SNRIs/TCAs — restrict to neuropathic_pain options!
    if (
        "neuropathic_pain" in active_disease_codes
        and "depression_anxiety" not in active_disease_codes
        and "neuropathic_pain" in group_ids
        and "depression_anxiety" in group_ids
    ):
        group_ids = [g for g in group_ids if g != "depression_anxiety"]
    elif "neuropathic_pain" in active_disease_codes and "neuropathic_pain" in group_ids:
        group_ids.sort(key=lambda g: 0 if g == "neuropathic_pain" else 1)
    for gid in group_ids:
        _, members = CROSS_MECHANISM_FUNCTION_GROUPS[gid]
        for m in members:
            _add(m)
    # v2.56.1 (HF4/AC3 fix): Non-DHP CCB (verapamil/diltiazem) rate-control escape -> cardioselective / HFrEF beta-blockers
    if "ccb_non_dhp" in group_ids and (
        "hfref_four_pillars" in cond_ids
        or "af_nonvalvular" in cond_ids
        or bool(active_inns & {"dabigatran", "apixaban", "rivaroxaban", "edoxaban", "digoxin", "amiodarone"})
    ):
        for bb_alt in ("bisoprolol", "metoprolol", "carvedilol"):
            _add(bb_alt)
    # v2.56.0 (DM4 fix): TZD (pioglitazone) contraindication escape in HFrEF/edema -> SGLT2i / DPP-4 / GLP-1
    if src_inn == "pioglitazone":
        for dm_alt in ("empagliflozin", "dapagliflozin", "linagliptin", "semaglutide", "dulaglutide", "sitagliptin"):
            _add(dm_alt)
    # Cross-class antihypertensive fallback for RAAS blockers:
    # - In pregnancy (H3 fix): strictly prioritize gestational HTN standard (`nifedipine`, `labetalol`, `methyldopa`) and NEVER thiazides!
    # - In non-pregnant state contraindication (AKI / hyperkalemia / ACEi angioedema): DHP-CCBs + thiazides (blocked in HFrEF!).
    # - With active systemic NSAID: strictly DHP-CCBs (blocked in HFrEF!).
    if "raas_blockers" in group_ids and "hfref_four_pillars" not in cond_ids:
        if profile.pregnant:
            for gest_alt in ("nifedipine", "labetalol", "methyldopa"):
                _add(gest_alt)
        elif _is_raas_contraindicated_by_state(profile):
            for fallback_gid in ("ccb_dhp", "thiazide_diuretics"):
                _, fb_members = CROSS_MECHANISM_FUNCTION_GROUPS[fallback_gid]
                for m in fb_members:
                    _add(m)
        elif bool(active_inns & SYSTEMIC_NSAIDS):
            _, ccb_members = CROSS_MECHANISM_FUNCTION_GROUPS["ccb_dhp"]
            for m in ccb_members:
                _add(m)

    # 2b. Harvest curated DDI structured alternatives & MBE exploratory alternatives under strict OR equivalence!
    matching_gids = [
        gid
        for dc in active_disease_codes
        for gid in _DISEASE_TO_GUIDELINE_IDS.get(dc, ())
    ]
    for ebm_inn, _ebm_lbl, _ebm_grade in gather_ebm_and_ddi_structured_candidates(
        src_inn, active_inns, matching_gids[:4]
    ):
        ok_or, _tau_or, _ = is_valid_or_substitute(src_inn, ebm_inn, cond_ids)
        if ok_or:
            _add(ebm_inn)

    # 3. Fast ATC-4 structural peers (covers homogeneous single-mechanism ATC-4 classes across 1,170 INNs!)
    # Guardrail (v2.46.0 + v2.56.0): restrict blind ATC-4 peer expansion to SAFE_HOMOGENEOUS_ATC4 (excluding
    # sotalol in C07AA, lasmiditan in N02CC, ICU IV argatroban in B01AE, and non-steroidal finerenone in C03DA!).
    src_entry = DRUG_BY_INN_EN.get(src_inn)
    src_atc = (src_entry.atc_code or "").upper() if src_entry else ""
    if (
        len(src_atc) >= 5
        and src_atc[:5] in SAFE_HOMOGENEOUS_ATC4
        and src_inn not in _PROTECTED_ANCHOR_INNS
        and src_inn not in ("sotalol", "lasmiditan", "codeine", "argatroban", "finerenone")
        and not src_atc.startswith("B01AC")
        and not any(src_atc.startswith(p) for p in _SPECIALIST_LOCKED_ATC_PREFIXES)
    ):
        atc4_map = _get_atc4_members()
        for peer in atc4_map.get(src_atc[:5], ()):
            if peer in ("sotalol", "lasmiditan", "argatroban", "finerenone") and src_atc[:5] in ("C07AA", "N02CC", "B01AE", "C03DA"):
                continue
            _add(peer)

    # Prioritize external Pascal Clínico lines + local stocked/preferred arsenal + 34-country availability + clean-PK candidates (cap 24)
    pref_set = preferred_local_inns or set()
    stock_set = stocked_local_inns or set()
    candidates.sort(
        key=lambda c: (
            0 if c in ext_priority_inns else 1,
            0 if c in pref_set else (1 if c in stock_set else 2),
            -round(resolve_country_drug_availability(c, profile.country_iso2, profile.care_setting, excluded_inns)[0], 2),
            _formulary_maturity_rank(c),
            0 if c in _CLEAN_PK_PREFERENCE_INNS else 1,
            c,
        )
    )
    return candidates[:24]


def _build_non_swap_options(
    source_drug: NormalizedDrug,
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    excluded_inns: set[str] | None = None,
    trace_ledger: SuppressedCandidateLedger | None = None,
) -> list[SimulatedReplacementOption]:
    """Generate simulated non-swap options: formulation switch (e.g. MMF -> EC-MPS), stratum/PGx dose adjust, spacing, or acute pause."""
    src_inn = source_drug.inn_en
    src_es = source_drug.inn_es.split(" (")[0].strip()
    inns_present = {d.inn_en for d in baseline_drugs}
    out: list[SimulatedReplacementOption] = []
    base_score = max(1, baseline_sim.counts.total_risk_score)
    cond_ids: list[ClinicalConditionCode] = list(active_condition_ids or [])

    # A. Formulation switch: Mycophenolate mofetil (MMF) -> Mycophenolate sodium (Myfortic / EC-MPS) when clashing with PPI/P-CAB!
    clashing_ppis = sorted(inns_present & _ALL_PPI_AND_PCAB_INNS)
    if src_inn == "mycophenolate" and clashing_ppis:
        resolved_pairs = {frozenset({"mycophenolate", p}) for p in clashing_ppis}
        sim_after = _evaluate_regimen_snapshot(
            baseline_drugs, profile, biogeog_group, lang, override_resolved_pairs=resolved_pairs, sim_cache=sim_cache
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
                resolution_rung=2,
                resolution_status="eliminated",
                source_drug_inn_en="mycophenolate",
                source_drug_es=src_es,
                title_es="Confirmar o valorar Micofenolato sódico entérico (Myfortic® / EC-MPS) — inmune al pH gástrico",
                suitability_tier="optimal" if sim_after.counts.major_ddi == 0 else "good_with_monitoring",
                suitability_badge_es="Peldaño 2 · Sin cambiar IBP/P-CAB ni inmunosupresor",
                risk_reduction_pct=red_pct,
                alerts_before=baseline_sim.counts,
                alerts_after=sim_after.counts,
                resolves_alerts_es=resolves[:4],
                remaining_or_new_alerts_es=remaining,
                mechanism_basis_es="Micofenolato sódico con cubierta entérica (EC-MPS) se libera en intestino delgado y no depende de acidez gástrica (a diferencia de MMF).",
                mbe_guideline_basis_es="Guías AST Trasplante / FDA Myfortic & CellCept SPL §7 · AEMPS SmPC.",
                mbe_evidence_grade_es="Guía Trasplante / Ficha técnica",
                patient_state_fit_es="Mantiene inmunosupresión ancla con 0 traspaso de carga renal cuando existe indicación de supresión ácida.",
                suggested_timing_note_es="Myfortic® / EC-MPS (sal sódica entérica · 360 mg ≈ 500 mg MMF)",
                monitoring_labs_es=["Confirmar presentación exacta (MMF vs. Myfortic®/EC-MPS) con especialista"],
                official_sources_es="FDA SPL · EMA EPAR · AST",
            )
        )

    # B. TPN Ceftriaxone lumen separation + generic spacing_solvable DDIs (e.g. levothyroxine/FQ + cations)
    if src_inn == "ceftriaxone" and "parenteral_nutrition_tpn" in (profile.nutritional_flags or []):
        sim_after = _evaluate_regimen_snapshot(
            baseline_drugs,
            profile,
            biogeog_group,
            lang,
            override_resolved_mechanisms={("ceftriaxone", "tpn_ceftriaxone_calcium_precipitation")},
            sim_cache=sim_cache,
        )
        red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
        resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
        out.append(
            SimulatedReplacementOption(
                option_id="opt_space:ceftriaxone_tpn_lumen",
                action_type="schedule_space",
                resolution_rung=4,
                resolution_status="mitigated_by_protocol",
                source_drug_inn_en="ceftriaxone",
                source_drug_es=src_es,
                title_es="Mantener Ceftriaxona por lumen exclusivo separado de NPT (sin calcio / lavado exhaustivo)",
                suitability_tier="optimal",
                suitability_badge_es="Peldaño 4 · Resuelve incompatibilidad NPT",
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

    for sp_pair, sp_title in (baseline_sim.spacing_solvable_pairs or {}).items():
        if src_inn not in sp_pair:
            continue
        sorted_sp = sorted(sp_pair)
        partner_inn = sorted_sp[1] if sorted_sp[0] == src_inn else sorted_sp[0]
        partner_es = (DRUG_BY_INN_EN[partner_inn].inn_es.split(" (")[0].strip() if partner_inn in DRUG_BY_INN_EN else partner_inn)
        sim_after = _evaluate_regimen_snapshot(
            baseline_drugs,
            profile,
            biogeog_group,
            lang,
            override_resolved_mechanisms={(f"space:{'+'.join(sorted_sp)}", "spacing")},
            sim_cache=sim_cache,
        )
        red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
        resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
        out.append(
            SimulatedReplacementOption(
                option_id=f"opt_space:{'+'.join(sorted_sp)}",
                action_type="schedule_space",
                resolution_rung=4,
                resolution_status="mitigated_by_protocol",
                source_drug_inn_en=src_inn,
                source_drug_es=src_es,
                title_es=f"Separar horarios ≥2–4 horas entre {src_es} y {partner_es} (sin cambiar moléculas)",
                suitability_tier="optimal" if red_pct > 0 else "good_with_monitoring",
                suitability_badge_es="Peldaño 4 · Separación horaria verificada",
                risk_reduction_pct=red_pct,
                alerts_before=baseline_sim.counts,
                alerts_after=sim_after.counts,
                resolves_alerts_es=resolves[:3] or [sp_title],
                remaining_or_new_alerts_es=[],
                mechanism_basis_es="Interacción por quelación o absorción digestiva que se evita separando la administración ≥2–4 horas en el pastillero.",
                mbe_guideline_basis_es="FDA SPL §7 · AEMPS CIMA §4.5 · Conciliación horaria.",
                mbe_evidence_grade_es="Ficha técnica oficial",
                patient_state_fit_es="Conserva ambos tratamientos con 0 cambios de principio activo.",
                suggested_timing_note_es=f"Separar ≥2–4 h de {partner_es} en el pastillero",
                monitoring_labs_es=[],
                official_sources_es="FDA SPL · AEMPS CIMA",
            )
        )

    # C. Acute-stratum temporary pause (Metformin in LRA/acidosis, SGLT2/SU in NPO, K-sparing in HyperK, Lithium/HCTZ in AKI, NSBB in Child-C, Duplication)
    is_npo_pause = src_inn in ("metformin", "empagliflozin", "dapagliflozin", "glibenclamide", "glimepiride", "gliclazide") and "npo_fasting" in (profile.nutritional_flags or [])
    is_hyperk_pause = src_inn in ("spironolactone", "eplerenone", "potassium chloride") and "hyperkalemia" in (profile.metabolic_flags or [])
    is_lithium_aki_pause = (
        profile.renal_context == "aki_unstable"
        and (
            src_inn == "lithium"
            or (src_inn in ("hydrochlorothiazide", "chlorthalidone", "indapamide") and "lithium" in inns_present)
        )
    )
    is_childc_nsbb_pause = src_inn in _PORTAL_HTN_NSBB_INNS and profile.hepatic_child_pugh == "child_c"
    is_dup_with_peer = any(e.edge_kind == "duplication" and src_inn in e.involved_drug_inns for e in baseline_sim.edges)
    is_pause_hard_blocked, _ = check_hard_disease_contraindication(
        candidate_inn=None,
        action_type="pause_temporary",
        active_condition_ids=cond_ids,
        source_inn=src_inn,
        remaining_regimen_inns=(inns_present - {src_inn}) if is_dup_with_peer else None,
    )
    # Renal-aware tie-break for parenteral/DOAC anticoagulant duplication (v2.38.0):
    # In severe CKD / unstable AKI / dialysis / CRRT, NEVER pause unfractionated heparin (UFH) while
    # keeping renally bioaccumulating LMWH/DOAC (`enoxaparin`, `fondaparinux`, `dabigatran`, etc.) —
    # pause the renally accumulating duplicate and keep UFH (`heparin`) per KDIGO/ASH/CHEST!
    # Conversely, in stable normal/moderate renal function with `heparin + enoxaparin`, prefer keeping `enoxaparin`.
    _has_severe_renal_anticoag_ctx = profile.renal_status == "severe_ckd" or profile.renal_context in (
        "aki_unstable",
        "hemodialysis",
        "peritoneal_dialysis",
        "crrt",
    )
    _renal_bioaccum_anticoags = {
        "enoxaparin",
        "dalteparin",
        "tinzaparin",
        "nadroparin",
        "fondaparinux",
        "dabigatran",
        "rivaroxaban",
        "edoxaban",
    }
    _suppress_renal_inverted_anticoag_pause = is_dup_with_peer and (
        (src_inn == "heparin" and _has_severe_renal_anticoag_ctx and bool(inns_present & _renal_bioaccum_anticoags))
        or (src_inn == "enoxaparin" and not _has_severe_renal_anticoag_ctx and "heparin" in inns_present)
    )
    is_acute_pause_candidate = (not is_pause_hard_blocked) and (not _suppress_renal_inverted_anticoag_pause) and (
        (src_inn == "metformin" and (profile.renal_context == "aki_unstable" or "metabolic_acidosis" in (profile.metabolic_flags or []) or "npo_fasting" in (profile.nutritional_flags or [])))
        or is_npo_pause
        or is_hyperk_pause
        or is_lithium_aki_pause
        or is_childc_nsbb_pause
        or is_dup_with_peer
        or (src_inn in ("ibuprofen", "naproxen", "diclofenac", "ketorolac") and (profile.renal_context == "aki_unstable" or profile.renal_status == "severe_ckd" or profile.hepatic_child_pugh in ("child_b", "child_c")))
    )
    if is_acute_pause_candidate:
        without_src = [d for d in baseline_drugs if d.inn_en != src_inn]
        if without_src:
            sim_after = _evaluate_regimen_snapshot(without_src, profile, biogeog_group, lang, sim_cache=sim_cache)
            red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
            resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
            s_days = 3 if is_npo_pause else (5 if is_hyperk_pause else 7)
            out.append(
                SimulatedReplacementOption(
                    option_id=f"opt_pause:{src_inn}",
                    action_type="pause_temporary",
                    resolution_rung=3,
                    resolution_status="eliminated",
                    suggested_resume_days=s_days,
                    source_drug_inn_en=src_inn,
                    source_drug_es=src_es,
                    title_es=f"Pausar / retirar temporalmente {src_es} mientras persista la condición clínica actual",
                    suitability_tier="optimal" if red_pct >= 25 else "good_with_monitoring",
                    suitability_badge_es="Peldaño 3 · Pausa segura en estrato agudo",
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
            baseline_drugs, profile, biogeog_group, lang, override_resolved_mechanisms=resolved_mechs, sim_cache=sim_cache
        )
        red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
        resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
        out.append(
            SimulatedReplacementOption(
                option_id=f"opt_adj:{matching_rule.stratum_key}:{src_inn}",
                action_type="dose_adjust",
                resolution_rung=4,
                resolution_status="mitigated_by_protocol",
                source_drug_inn_en=src_inn,
                source_drug_es=src_es,
                title_es=f"Ajustar pauta de {src_es} según estrato oficial ({reg0.label_es})",
                suitability_tier="optimal" if sim_after.counts.major_ddi == baseline_sim.counts.major_ddi and red_pct > 0 else "good_with_monitoring",
                suitability_badge_es="Peldaño 4 · Ajuste posológico por estrato",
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

    # E. Confirmed Lane-1 CPIC Pharmacogenetic actions: dose_adjust AND avoid_drug / use_alternative (v2.36.1!)
    active_inns_base = {d.inn_en for d in baseline_drugs}
    for g in profile.known_genotypes or []:
        if g.evidence_status != "clinical_confirmed":
            continue
        gkey = normalize_pgx_gene(g.gene)
        kp = normalize_pgx_phenotype(gkey, g.phenotype) if g.phenotype else None
        if not kp:
            continue
        guidance = get_pgx_action_guidance(src_inn, gkey, kp)
        if not guidance:
            continue
        if guidance.recommended_action_code in ("reduce_dose", "dose_adjust", "increase_dose", "titrate_low"):
            sim_after_pgx = _evaluate_regimen_snapshot(
                baseline_drugs,
                profile,
                biogeog_group,
                lang,
                override_resolved_mechanisms={(src_inn, f"pgx:{gkey}")},
                sim_cache=sim_cache,
            )
            red_pgx = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after_pgx.counts.total_risk_score) / base_score)))
            is_dpyd_im = gkey == "DPYD" and kp == "IM" and src_inn in ("capecitabine", "fluorouracil")
            first_opt_lbl = guidance.options[0].get("label_es") if guidance.options else None
            pgx_dose_title = (
                f"Reducir dosis inicial de {src_es} ~50 % por fenotipo DPYD IM confirmado (CPIC Nivel A · EMA · AEMPS)"
                if is_dpyd_im
                else (first_opt_lbl or f"Ajustar dosis de {src_es} según genotipo confirmado {gkey} ({kp}) (CPIC Nivel A)")
            )
            pgx_dose_note = (
                "Reducir dosis inicial ~50 % y titular según tolerabilidad/toxicidad (hemograma, mucositis, diarrea, eritrodisestesia palmoplantar)."
                if is_dpyd_im
                else (guidance.dose_guidance_es or f"Ajuste posológico guiado por genotipo {gkey} ({kp}).")
            )
            out.append(
                SimulatedReplacementOption(
                    option_id=f"opt_pgx_dose:{src_inn}:{gkey}",
                    action_type="dose_adjust",
                    resolution_rung=2,
                    resolution_status="mitigated_by_protocol",
                    source_drug_inn_en=src_inn,
                    source_drug_es=src_es,
                    title_es=pgx_dose_title,
                    suitability_tier="optimal" if red_pgx > 0 else "good_with_monitoring",
                    suitability_badge_es=f"Peldaño 2 · Ajuste Posológico PGx ({gkey} {kp})",
                    risk_reduction_pct=red_pgx,
                    alerts_before=baseline_sim.counts,
                    alerts_after=sim_after_pgx.counts,
                    resolves_alerts_es=[f"PGx {gkey} ({kp}): {src_es}"],
                    remaining_or_new_alerts_es=[],
                    mechanism_basis_es=guidance.dose_guidance_es or f"Ajuste de dosis inicial por metabolización alterada en {gkey} ({kp}).",
                    mbe_guideline_basis_es=f"Guía CPIC Nivel A ({gkey} · {kp}) · EMA · AEMPS Biomarcadores Farmacogenéticos.",
                    mbe_evidence_grade_es="CPIC Nivel A (confirmado clínico)",
                    support_pillar_tags=["PGx (CPIC)", "MBE", "Guías"],
                    patient_state_fit_es=pgx_dose_note,
                    suggested_timing_note_es=pgx_dose_note,
                    monitoring_labs_es=["Hemograma completo / paraclínicos dirigidos y vigilancia de toxicidad según protocolo CPIC"],
                    monitoring_thresholds_es=[
                        pgx_dose_note,
                        "Revalorar interrupción/reducción adicional si aparece toxicidad grado ≥2 o intolerancia clínica",
                    ],
                    official_sources_es="CPIC (CC0) · FDA PGx Table · EMA · AEMPS MUH 16/2024",
                )
            )
        elif guidance.recommended_action_code in ("avoid_drug", "use_alternative"):
            emitted_pgx_switch = False
            excl_pgx = excluded_inns or set()
            occ_dup_pgx: set[str] = set()
            for o_inn in active_inns_base:
                if o_inn != src_inn:
                    for dcid, _ in _dup_groups_for_drug(o_inn):
                        occ_dup_pgx.add(dcid)
            for gopt in guidance.options or ():
                rep_inn = (gopt.get("replacement_drug_inn_en") or "").strip().lower()
                if not rep_inn or rep_inn in active_inns_base or rep_inn not in DRUG_BY_INN_EN:
                    continue
                rep_entry = DRUG_BY_INN_EN[rep_inn]
                rep_dups = {dcid for dcid, _ in _dup_groups_for_drug(rep_inn, (rep_entry.atc_code or "").upper(), rep_entry.inn_es)}
                pgx_verdict = evaluate_candidate_admissibility(
                    source_inn=src_inn,
                    candidate_inn=rep_inn,
                    profile=profile,
                    active_inns=active_inns_base,
                    active_condition_ids=cond_ids,
                    excluded_inns=excl_pgx,
                    require_or_equivalence=False,
                    require_local_available=False,
                    check_class_ddi_partners=True,
                    occupied_dup_ids=occ_dup_pgx,
                    cand_dup_ids=rep_dups,
                )
                if not pgx_verdict.admissible:
                    if trace_ledger is not None:
                        trace_ledger.record(
                            source_inn_en=src_inn,
                            candidate_inn_en=rep_inn,
                            origin_lane="pgx_cpic_switch",
                            verdict=pgx_verdict,
                        )
                    continue
                rep_drug = _make_normalized_drug(rep_inn, lang, base_drug=source_drug)
                is_rep_contra, raw_rep_reason, _ = _get_posology_contra(rep_drug, profile, lang)
                if is_rep_contra and "farmacogen" not in (raw_rep_reason or "").lower():
                    continue
                rep_es = gopt.get("replacement_drug_es") or rep_drug.inn_es.split(" (")[0].strip()
                swapped = [rep_drug if d.inn_en == src_inn else d for d in baseline_drugs]
                sim_sw = _evaluate_regimen_snapshot(swapped, profile, biogeog_group, lang, sim_cache=sim_cache)
                rep_has_blocking_sev = any(
                    rep_inn in e.involved_drug_inns
                    and e.severity in ("critical", "major")
                    and _is_blocking_non_spacing_edge(e, profile)
                    for e in sim_sw.edges
                )
                shifts_sw, sh_st_sw, sh_w_sw = (
                    compute_organ_convergence_diff(baseline_sim.organ_load, sim_sw.organ_load)
                    if (baseline_sim.organ_load and sim_sw.organ_load)
                    else ([], "none", [])
                )
                ok_pgx_post, _ = verify_post_simulation_admissibility(
                    counts_before=baseline_sim.counts,
                    counts_after=sim_sw.counts,
                    organ_shift_status=sh_st_sw,
                    cand_has_blocking_severe_edge=rep_has_blocking_sev,
                )
                if not ok_pgx_post:
                    continue
                red_sw = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_sw.counts.total_risk_score) / base_score)))
                out.append(
                    SimulatedReplacementOption(
                        option_id=f"opt_pgx_switch:{src_inn}:{gkey}:{rep_inn}",
                        action_type="switch_drug",
                        resolution_rung=1,
                        resolution_status="eliminated",
                        source_drug_inn_en=src_inn,
                        source_drug_es=src_es,
                        replacement_drug_inn_en=rep_inn,
                        replacement_drug_es=rep_es,
                        title_es=gopt.get("label_es") or f"Sustituir {src_es} por {rep_es} ({gkey} {kp} · CPIC Nivel A)",
                        suitability_tier="optimal" if red_sw > 0 else "good_with_monitoring",
                        suitability_badge_es=f"Peldaño 1 · Alternativa CPIC ({gkey} {kp})",
                        risk_reduction_pct=red_sw,
                        alerts_before=baseline_sim.counts,
                        alerts_after=sim_sw.counts,
                        resolves_alerts_es=[f"PGx {gkey} ({kp}): {src_es}"],
                        remaining_or_new_alerts_es=[],
                        organ_shift_status=sh_st_sw,
                        organ_shift_warnings_es=sh_w_sw,
                        organ_shifts=shifts_sw,
                        mechanism_basis_es=guidance.dose_guidance_es or f"Evita toxicidad o fallo terapéutico por genotipo {gkey} ({kp}).",
                        mbe_guideline_basis_es=gopt.get("rationale_es") or f"Guía CPIC Nivel A ({gkey} · {kp}) · FDA PGx · AEMPS MUH 16/2024.",
                        mbe_evidence_grade_es=gopt.get("evidence_grade_label_es") or "CPIC Nivel A · Fuerte",
                        support_pillar_tags=["PGx (CPIC)", "MBE", "Guías"],
                        patient_state_fit_es=guidance.dose_guidance_es or f"Alternativa de referencia sin choque farmacogenético {gkey}.",
                        suggested_timing_note_es=f"Coordinar transición clínica de {src_es} a {rep_es} según protocolo CPIC ({gkey} {kp})",
                        monitoring_labs_es=list(gopt.get("monitoring_labs") or ["Confirmar transición terapéutica y vigilancia clínica con especialista"]),
                        monitoring_thresholds_es=[guidance.dose_guidance_es] if guidance.dose_guidance_es else [],
                        official_sources_es="CPIC (CC0) · FDA PGx Table · EMA · AEMPS MUH 16/2024",
                    )
                )
                emitted_pgx_switch = True

            # Always emit CPIC avoidance/pause option for avoid_drug (lethal contraindication) or when no in-cube switch exists
            if guidance.recommended_action_code == "avoid_drug" or not emitted_pgx_switch:
                without_pgx_drug = [d for d in baseline_drugs if d.inn_en != src_inn]
                sim_av = _evaluate_regimen_snapshot(without_pgx_drug, profile, biogeog_group, lang, sim_cache=sim_cache)
                red_av = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_av.counts.total_risk_score) / base_score)))
                first_opt = guidance.options[0] if guidance.options else {}
                av_title = first_opt.get("label_es") or f"Evitar / pausar {src_es} y definir alternativa sin choque {gkey} ({kp} · CPIC Nivel A)"
                av_note = guidance.dose_guidance_es or f"Genotipo confirmado {gkey} ({kp}) contraindica o desaconseja {src_es}; consensuar régimen alternativo con especialista."
                out.append(
                    SimulatedReplacementOption(
                        option_id=f"opt_pgx_avoid:{src_inn}:{gkey}",
                        action_type="pause_temporary",
                        resolution_rung=1,
                        resolution_status="eliminated",
                        source_drug_inn_en=src_inn,
                        source_drug_es=src_es,
                        title_es=av_title,
                        suitability_tier="optimal" if red_av > 0 else "good_with_monitoring",
                        suitability_badge_es=f"Peldaño 1 · Contraindicación / Alternativa CPIC ({gkey} {kp})",
                        risk_reduction_pct=red_av,
                        alerts_before=baseline_sim.counts,
                        alerts_after=sim_av.counts,
                        resolves_alerts_es=[f"PGx {gkey} ({kp}): {src_es}"],
                        remaining_or_new_alerts_es=[],
                        mechanism_basis_es=av_note,
                        mbe_guideline_basis_es=first_opt.get("rationale_es") or f"Guía CPIC Nivel A ({gkey} · {kp}) · FDA PGx · EMA · AEMPS MUH 16/2024.",
                        mbe_evidence_grade_es=first_opt.get("evidence_grade_label_es") or "CPIC Nivel A · Contraindicación",
                        support_pillar_tags=["PGx (CPIC)", "MBE", "Guías"],
                        patient_state_fit_es=av_note,
                        suggested_timing_note_es=f"Evitar/suspender {src_es} y coordinar alternativa no dependiente de {gkey} con especialista",
                        monitoring_labs_es=list(first_opt.get("monitoring_labs") or ["Hemograma completo y coordinación inmediata con especialista"]),
                        monitoring_thresholds_es=[av_note],
                        official_sources_es="CPIC (CC0) · FDA PGx Table · EMA · AEMPS MUH 16/2024",
                    )
                )

    # Enrich all non-swap options with PGx context & support pillars
    for opt in out:
        pgx_txt = _describe_pgx_context(src_inn, None, profile)
        opt.pgx_basis_es = pgx_txt
        opt.support_pillar_tags = _compute_support_pillars(opt.mbe_guideline_basis_es, pgx_txt, opt.action_type)

    return out


def _format_34country_access_badge(inn_en: str, country_iso2: str, country_name_es: str) -> str:
    """Real 34-country public formulary & availability tier (replaces generic placeholder)."""
    f_short = get_country_formulary_short(country_iso2, country_name_es)
    prof = _DRUG_COMPARATIVE_PROFILES.get(inn_en)
    if prof:
        if prof.public_formulary_tier == "universal":
            return f"Alta disponibilidad · {f_short}"
        if prof.public_formulary_tier == "wide":
            return f"Genérico disponible · {f_short}"
        return f"Especialidad / cobertura variable · {f_short}"
    if inn_en in ("patiromer", "sodium zirconium cyclosilicate", "safinamide", "rotigotine", "semaglutide"):
        return f"Uso especializado / disponibilidad variable · {f_short}"
    if inn_en in ("furosemide", "doxazosin", "hydralazine", "clonidine", "famotidine", "lidocaine", "linagliptin", "warfarin", "apixaban", "bisoprolol", "metoprolol", "amlodipine", "sodium alginate"):
        return f"Amplia disponibilidad · {f_short}"
    return f"Verificar disponibilidad · {f_short}"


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
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
) -> list[SimulatedReplacementOption]:
    """Guarantee explicit MBE, Pharmacogenetic (CPIC/FDA/AEMPS) & Clinical Guideline support even when substitutes are excluded."""
    src_inn = source_drug.inn_en
    src_es = source_drug.inn_es.split(" (")[0].strip()
    base_score = max(1, baseline_sim.counts.total_risk_score)
    country = COUNTRIES.get(profile.country_iso2.upper())
    country_lbl = country.name_es if country else profile.country_iso2.upper()
    out: list[SimulatedReplacementOption] = []
    cond_ids: list[ClinicalConditionCode] = list(active_condition_ids or [])

    # 1. AGA / ACG PPI Deprescribing / Reassessment when source is PPI/P-CAB (Peldaño 3 — supersedes generic pause!)
    # HardDiseaseContraindication guard: NEVER deprescribe PPI in LA Grade C/D esophagitis, Barrett or active UGIB!
    deprescribe_id = f"opt_mbe_deprescribe_ppi:{src_inn}"
    is_dep_blocked, _ = check_hard_disease_contraindication(
        candidate_inn=None,
        action_type="deprescribe",
        active_condition_ids=cond_ids,
        source_inn=src_inn,
    )
    ppi_duplication_active = sum(1 for d in baseline_drugs if _is_ppi_or_pcab(d.inn_en)) >= 2
    if (
        _is_ppi_or_pcab(src_inn)
        and ("h_pylori" not in active_disease_codes or ppi_duplication_active)
        and (not is_dep_blocked or ppi_duplication_active)
        and deprescribe_id not in existing_option_ids
    ):
        without_src = [d for d in baseline_drugs if d.inn_en != src_inn]
        if without_src:
            sim_after = _evaluate_regimen_snapshot(without_src, profile, biogeog_group, lang, sim_cache=sim_cache)
            score_diff = baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score
            red_pct = max(0, min(100, round(100 * score_diff / base_score))) if score_diff > 0 else 0
            resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
            pgx_txt = _describe_pgx_context(src_inn, None, profile, action_type="deprescribe")
            mbe_txt = (
                f"Consolidación de duplicidad IBP/P-CAB (ESC / ACG / AGA 2022): nunca mantener dos protectores gástricos "
                f"de la misma clase a la vez; retirar el duplicado {src_es} y consolidar en un único agente compatible ({country_lbl})."
                if ppi_duplication_active
                else (
                    f"Guía AGA 2022 / ACG de Deprescripción de IBP: revisar si persiste indicación obligatoria "
                    f"(úlcera activa, esofagitis C/D, Barrett, alto riesgo de sangrado); si no, valorar desescalada o suspensión ({country_lbl})."
                )
            )
            shifts, sh_status, sh_warns = (
                compute_organ_convergence_diff(baseline_sim.organ_load, sim_after.organ_load)
                if (baseline_sim.organ_load and sim_after.organ_load)
                else ([], "none", [])
            )
            out.append(
                SimulatedReplacementOption(
                    option_id=deprescribe_id,
                    action_type="deprescribe",
                    resolution_rung=1 if ppi_duplication_active else 3,
                    resolution_status="eliminated",
                    suggested_resume_days=None,
                    organ_shift_status=sh_status,
                    organ_shift_warnings_es=sh_warns,
                    organ_shifts=shifts,
                    source_drug_inn_en=src_inn,
                    source_drug_es=src_es,
                    title_es=(
                        f"Retirar duplicado {src_es} (consolidar a un único protector gástrico)"
                        if ppi_duplication_active
                        else f"Reevaluar indicación estricta de {src_es} / desescalar (Guía AGA/ACG Deprescripción IBP)"
                    ),
                    suitability_tier="optimal" if (ppi_duplication_active or red_pct >= 20) else "good_with_monitoring",
                    suitability_badge_es=(
                        "Consolidación de duplicidad (1.ª línea MBE)"
                        if ppi_duplication_active
                        else "Peldaño 3 · Deprescripción MBE (0 traspaso renal)"
                    ),
                    risk_reduction_pct=red_pct,
                    alerts_before=baseline_sim.counts,
                    alerts_after=sim_after.counts,
                    resolves_alerts_es=resolves[:4],
                    remaining_or_new_alerts_es=[],
                    mechanism_basis_es="Retirar supresión ácida no indispensable elimina el bloqueo sostenido de pH gástrico y la inhibición CYP2C19.",
                    mbe_guideline_basis_es=mbe_txt,
                    mbe_evidence_grade_es="Guía AGA / ACG MBE",
                    pgx_basis_es=pgx_txt,
                    support_pillar_tags=_compute_support_pillars(mbe_txt, pgx_txt, "deprescribe"),
                    patient_state_fit_es="Válido cuando no exista indicación absoluta de gastroprotección crónica; ante úlcera activa priorizar EC-MPS o ajuste con especialista.",
                    local_formulary_note_es=f"Sin costo adicional · protocolo deprescripción ({get_country_formulary_short(profile.country_iso2, country_lbl)})",
                    suggested_timing_note_es=f"Desescalada gradual / reevaluación clínica de {src_es}",
                    monitoring_labs_es=["Vigilar síntomas de rebote ácido durante 2–4 semanas"],
                    official_sources_es="AGA 2022 · ACG · FDA SPL · CPIC",
                )
            )

    # 1b. v2.46.0: Symptomatic OTC / Pressor Decongestant / Beers Sedating & PDE5+Nitrate Deprescribing (Peldaño 3!)
    # Includes atomic FDC component-stripping guidance when `source_drug.source_combo_brand` is set (e.g. Dolex Gripa / Tapsin)!
    _OTC_PRESSOR_INNS = frozenset({"phenylephrine", "pseudoephedrine"})
    _OTC_SEDATING_H1_INNS = frozenset(
        {"chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "doxylamine", "promethazine", "hydroxyzine"}
    )
    _OTC_SYMPTOMATIC_BEERS_INNS = frozenset(
        {"dextromethorphan", "cloperastine", "cyclobenzaprine", "orphenadrine", "carisoprodol", "bisacodyl", "senna glycosides", "sodium picosulfate"}
    )
    _PDE5_INNS = frozenset({"sildenafil", "tadalafil", "vardenafil"})
    _NITRATE_INNS = frozenset({"isosorbide mononitrate", "isosorbide dinitrate", "nitroglycerin", "nicorandil"})
    inns_present_now = {d.inn_en for d in baseline_drugs}
    is_pde5_nitrate_clash = src_inn in _PDE5_INNS and bool(inns_present_now & _NITRATE_INNS)
    otc_dep_id = f"opt_mbe_deprescribe_otc:{src_inn}"
    if (
        (
            src_inn in _OTC_PRESSOR_INNS
            or src_inn in _OTC_SEDATING_H1_INNS
            or src_inn in _OTC_SYMPTOMATIC_BEERS_INNS
            or is_pde5_nitrate_clash
        )
        and not is_dep_blocked
        and otc_dep_id not in existing_option_ids
        and bool(baseline_sim.alert_labels_by_drug.get(src_inn))
    ):
        without_src = [d for d in baseline_drugs if d.inn_en != src_inn]
        if without_src:
            cov_after = evaluate_pathology_coverage(
                baseline_drugs,
                without_src,
                active_disease_codes,
                profile,
            )
            if cov_after.all_essential_covered:
                sim_after = _evaluate_regimen_snapshot(without_src, profile, biogeog_group, lang, sim_cache=sim_cache)
                score_diff = baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score
                red_pct = max(0, min(100, round(100 * score_diff / base_score))) if score_diff > 0 else 0
                resolves = [lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys]
                if score_diff > 0 and resolves:
                    pgx_txt = _describe_pgx_context(src_inn, None, profile, action_type="deprescribe")
                    shifts, sh_status, sh_warns = (
                        compute_organ_convergence_diff(baseline_sim.organ_load, sim_after.organ_load)
                        if (baseline_sim.organ_load and sim_after.organ_load)
                        else ([], "none", [])
                    )
                    combo_brand = (source_drug.source_combo_brand or "").strip()
                    combo_short = combo_brand.split(" (")[0].strip() if combo_brand else ""
                    if src_inn in _OTC_PRESSOR_INNS:
                        if combo_short:
                            otc_title = f"Retirar {combo_short} combinado y conservar solo Paracetamol monofármaco (sin {src_es} presora)"
                            otc_timing = f"Cambiar caja {combo_short} por Paracetamol solo + lavado nasal salino (sin {src_es})"
                        else:
                            otc_title = f"Retirar {src_es} (descongestionante presor) y usar medidas locales no presoras (lavado nasal salino)"
                            otc_timing = f"Suspender {src_es} oral; preferir suero fisiológico nasal o spray nasal no presor"
                        otc_mech = "Elimina el agonismo alfa-1 adrenérgico presor responsable de los cruces con antihipertensivos y antidepresivos sin afectar el tratamiento de base."
                        otc_mbe = f"ESC HTA 2024 · ARIA 2024 · FDA SPL: evitar descongestionantes simpaticomiméticos orales en HTA o polifarmacia presora; priorizar lavado nasal salino o terapia nasal local ({country_lbl})."
                        otc_grade = "ESC HTA 2024 · ARIA 2024"
                        otc_labs = ["Control domiciliario de presión arterial si hubo exposición reciente"]
                    elif is_pde5_nitrate_clash:
                        otc_title = f"Suspender / evitar {src_es} mientras exista terapia con nitratos (contraindicación de clase)"
                        otc_timing = f"Suspender {src_es} (respetar lavado ≥24–48 h respecto a nitratos)"
                        otc_mech = "Todos los inhibidores PDE5 comparten contraindicación absoluta con nitratos por riesgo de hipotensión refractaria grave."
                        otc_mbe = f"ESC Síndromes Coronarios 2024 · FDA SPL §4: contraindicación absoluta de clase PDE5i + nitratos ({country_lbl})."
                        otc_grade = "Contraindicación de Clase (ESC/FDA)"
                        otc_labs = ["Presión arterial y valoración clínica de alternativas no-PDE5"]
                    elif src_inn in _OTC_SEDATING_H1_INNS:
                        if combo_short:
                            otc_title = f"Retirar {src_es} sedante del combinado {combo_short} (o sustituir por 2.ª gen. no sedante)"
                            otc_timing = f"Evitar {combo_short} con {src_es} sedante; usar monofármaco si se requiere"
                        else:
                            otc_title = f"Retirar {src_es} (antihistamínico sedante/anticolinérgico de 1.ª generación)"
                            otc_timing = f"Suspender {src_es} o valorar antihistamínico de 2.ª gen. no sedante si persisten síntomas"
                        otc_mech = "Elimina el bloqueo muscarínico M1 y la sedación central responsables de carga anticolinérgica y somnolencia aditiva."
                        otc_mbe = f"ARIA 2024 · EAACI · Seguridad Geriátrica: evitar antihistamínicos H1 de 1.ª generación cuando existen conflictos SNC/ACB ({country_lbl})."
                        otc_grade = "ARIA 2024 · Deprescripción MBE"
                        otc_labs = ["Reevaluar síntomas alérgicos; usar 2.ª generación solo si persisten"]
                    else:
                        otc_title = f"Retirar / deprescribir {src_es} (fármaco sintomático con riesgo de interacción)"
                        otc_timing = f"Suspender {src_es} sintomático y priorizar alternativa no interactuante si persisten síntomas"
                        otc_mech = "Retirar un tratamiento sintomático prescindible elimina directamente la interacción sin modificar fármacos crónicos esenciales."
                        otc_mbe = f"Deprescripción clínica MBE / Seguridad de Polifarmacia: priorizar retirada de sintomáticos de alto riesgo ({country_lbl})."
                        otc_grade = "Deprescripción MBE"
                        otc_labs = ["Reevaluación clínica de síntomas en control ambulatorio"]

                    out.append(
                        SimulatedReplacementOption(
                            option_id=otc_dep_id,
                            action_type="deprescribe",
                            resolution_rung=3,
                            resolution_status="eliminated",
                            suggested_resume_days=None,
                            organ_shift_status=sh_status,
                            organ_shift_warnings_es=sh_warns,
                            organ_shifts=shifts,
                            source_drug_inn_en=src_inn,
                            source_drug_es=src_es,
                            title_es=otc_title,
                            suitability_tier="optimal" if red_pct >= 20 else "good_with_monitoring",
                            suitability_badge_es="Peldaño 3 · Deprescripción MBE (sin efecto presor/ACB)",
                            risk_reduction_pct=red_pct,
                            alerts_before=baseline_sim.counts,
                            alerts_after=sim_after.counts,
                            resolves_alerts_es=resolves[:4],
                            remaining_or_new_alerts_es=[],
                            mechanism_basis_es=otc_mech,
                            mbe_guideline_basis_es=otc_mbe,
                            mbe_evidence_grade_es=otc_grade,
                            pgx_basis_es=pgx_txt,
                            support_pillar_tags=_compute_support_pillars(otc_mbe, pgx_txt, "deprescribe"),
                            patient_state_fit_es="Retirar el fármaco sintomático/OTC resuelve los conflictos sin alterar terapias crónicas esenciales ni introducir nuevas interacciones.",
                            local_formulary_note_es=f"Sin costo adicional · protocolo deprescripción ({get_country_formulary_short(profile.country_iso2, country_lbl)})",
                            suggested_timing_note_es=otc_timing,
                            monitoring_labs_es=otc_labs,
                            official_sources_es="ESC 2024 · ARIA 2024 · FDA SPL · EMA EPAR",
                        )
                    )

    # 2. Explicit Pharmacogenetic (CPIC / FDA PGx / AEMPS) Protocol Option (Peldaño 5 — monitor_keep, NEVER fakes clearance!)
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
                action_type="monitor_keep",
                resolution_rung=5,
                resolution_status="monitored_anchor",
                source_drug_inn_en=src_inn,
                source_drug_es=src_es,
                title_es=f"Orientación Farmacogenética ({genes_str} · CPIC Nivel {top_pair.cpic_level}) y titulación dirigida para {src_es}",
                suitability_tier="good_with_monitoring",
                suitability_badge_es=f"Peldaño 5 · Soporte PGx CPIC {top_pair.cpic_level}",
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
                support_pillar_tags=_compute_support_pillars(mbe_txt, pgx_txt, "monitor_keep"),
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

    # 3. Guaranteed MBE / Clinical Guideline + Targeted Monitoring Fallback (Peldaño 5 — monitor_keep!)
    mbe_opt_id = f"opt_mbe_support:{src_inn}"
    if mbe_opt_id not in existing_option_ids:
        mbe_txt, mbe_grade, _ = _describe_mbe_and_disease_fit(
            src_inn,
            active_disease_codes,
            profile.country_iso2,
            profile=profile,
            active_condition_ids=cond_ids,
        )
        pgx_txt = _describe_pgx_context(src_inn, None, profile)
        mon_cues: list[str] = []
        if "hypoalbuminemia_malnutrition" in (profile.nutritional_flags or []) and src_inn in ("mycophenolate", "phenytoin", "valproic acid", "warfarin", "tacrolimus"):
            mon_cues.append("Albúmina sérica y fracción libre / TDM (vigilar neutropenia o toxicidad)")
            mon_cues.append("Hemograma completo (CBC / RAN)")
        if profile.has_known_ckd or profile.renal_context != "none":
            mon_cues.append("Creatinina sérica / TFGe")
        if profile.hepatic_status == "impaired" or profile.hepatic_child_pugh != "none":
            mon_cues.append("Transaminasas / bilirrubina / Child-Pugh")
        if any(f in (profile.metabolic_flags or []) for f in ("hypokalemia", "hyperkalemia", "hypomagnesemia", "baseline_qtc_prolonged")):
            mon_cues.append("Electrolitos (K+, Mg2+, Na+) y ECG (QTc)")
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
                action_type="monitor_keep",
                resolution_rung=5,
                resolution_status="monitored_anchor",
                source_drug_inn_en=src_inn,
                source_drug_es=src_es,
                title_es=f"Mantener {src_es} con soporte MBE, mínima dosis eficaz y vigilancia clínica dirigida",
                suitability_tier="good_with_monitoring",
                suitability_badge_es="Peldaño 5 · Protocolo MBE y Monitoreo",
                risk_reduction_pct=0,
                alerts_before=baseline_sim.counts,
                alerts_after=baseline_sim.counts,
                resolves_alerts_es=[],
                remaining_or_new_alerts_es=baseline_sim.alert_labels_by_drug.get(src_inn, [])[:2],
                mechanism_basis_es=_describe_mechanism(src_inn),
                mbe_guideline_basis_es=f"{mbe_txt} Respaldo de conciliación con monitoreo activo{excl_note}.",
                mbe_evidence_grade_es=mbe_grade or "Guía MBE",
                pgx_basis_es=pgx_txt,
                support_pillar_tags=_compute_support_pillars(mbe_txt, pgx_txt, "monitor_keep"),
                patient_state_fit_es=(
                    "Cuando se trata de un fármaco ancla esencial o las alternativas se excluyen, "
                    "las guías respaldan conservar la terapia con dosis mínima eficaz y vigilancia estructurada."
                ),
                local_formulary_note_es=f"Protocolo de vigilancia local ({country_lbl})",
                suggested_timing_note_es=f"Mantener con monitoreo dirigido ({', '.join(mon_cues[:2])})",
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
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    trace_ledger: SuppressedCandidateLedger | None = None,
    preferred_local_inns: set[str] | None = None,
    stocked_local_inns: set[str] | None = None,
    active_lens_id: ClinicalLensId = "bap_mbe_balanced",
    external_condition_lines: list[ExternalConditionAlternativeLineInput] | None = None,
) -> list[SimulatedReplacementOption]:
    """Simulate all candidate replacements + non-swap adjustments for a single alert-generating drug."""
    src_inn = source_drug.inn_en
    src_es = source_drug.inn_es.split(" (")[0].strip()
    active_inns = {d.inn_en for d in baseline_drugs}
    other_drugs = [d for d in baseline_drugs if d.inn_en != src_inn]
    base_score = max(1, baseline_sim.counts.total_risk_score)
    excl_set = excluded_inns or set()

    ext_line_by_cand: dict[str, Any] = {}
    if external_condition_lines:
        norm_ext_sim = normalize_external_condition_lines(external_condition_lines, active_inns, active_inns)
        for ext_cand, ext_ln in get_external_candidates_for_source(norm_ext_sim, src_inn, active_inns):
            ext_line_by_cand[ext_cand] = ext_ln

    options: list[SimulatedReplacementOption] = _build_non_swap_options(
        source_drug,
        baseline_drugs,
        baseline_sim,
        profile,
        biogeog_group,
        lang,
        sim_cache=sim_cache,
        active_condition_ids=active_condition_ids,
        excluded_inns=excl_set,
        trace_ledger=trace_ledger,
    )

    candidate_inns = _gather_candidate_substitutes(
        source_drug,
        active_inns,
        active_disease_codes,
        profile,
        excluded_inns=excl_set,
        active_condition_ids=active_condition_ids,
        trace_ledger=trace_ledger,
        preferred_local_inns=preferred_local_inns,
        stocked_local_inns=stocked_local_inns,
        external_condition_lines=external_condition_lines,
    )
    scored_swaps: list[tuple[int, int, SimulatedReplacementOption]] = []
    country = COUNTRIES.get(profile.country_iso2.upper())
    country_lbl = country.name_es if country else profile.country_iso2.upper()

    base_edge_ids = {e.edge_id for e in baseline_sim.edges}
    base_hyper_members = _build_base_hyper_members(baseline_sim.edges)
    src_dup_cids_sim = {cid for cid, _clbl in _dup_groups_for_drug(src_inn)}
    src_dup_partners = {
        d.inn_en
        for d in other_drugs
        if any(cid in src_dup_cids_sim for cid, _clbl in _dup_groups_for_drug(d.inn_en))
    }
    for cand_inn in candidate_inns:
        cand_drug = _make_normalized_drug(cand_inn, lang, base_drug=source_drug)
        cand_es = cand_drug.inn_es.split(" (")[0].strip()
        sim_drugs = [*other_drugs, cand_drug]
        sim_after = _evaluate_regimen_snapshot(sim_drugs, profile, biogeog_group, lang, sim_cache=sim_cache)

        # Hard-reject candidates that trigger a declared allergy, profile organ contraindication, or ANY genuine fresh non-spacing critical clash!
        if sim_after.counts.allergies > baseline_sim.counts.allergies:
            if trace_ledger is not None:
                trace_ledger.record_simulation_veto(
                    source_inn_en=src_inn,
                    candidate_inn_en=cand_inn,
                    veto_code="S1_ALLERGY_SIM",
                    reason_es=f"Descartado en simulación: {cand_es} activa una alerta de alergia o reactividad cruzada declarada.",
                )
            continue
        def _is_inherited_dup_partner_only_edge(edge: _SimConflictEdge) -> bool:
            return bool(
                src_dup_partners
                and edge.involved_drug_inns
                and set(edge.involved_drug_inns) <= ({cand_inn} | src_dup_partners)
                and bool(set(edge.involved_drug_inns) & src_dup_partners)
            )

        emergent_crit_edges = [
            e
            for e in sim_after.edges
            if (e.edge_id == f"organ_contra:{cand_inn}" and e.edge_id not in base_edge_ids)
            or (
                _is_truly_emergent_blocking_edge(e, base_edge_ids, base_hyper_members, profile)
                and e.severity == "critical"
                and cand_inn in e.involved_drug_inns
                and not _is_inherited_dup_partner_only_edge(e)
            )
        ]
        if emergent_crit_edges:
            if trace_ledger is not None:
                cand_entry_meta = DRUG_BY_INN_EN.get(cand_inn)
                class_short = (
                    cand_entry_meta.therapeutic_class_es.split(" — ")[-1].split(" (")[0].strip()
                    if cand_entry_meta and cand_entry_meta.therapeutic_class_es
                    else ""
                )
                class_tag = f" ({class_short})" if class_short else ""
                clash_parts: list[str] = []
                for ce in emergent_crit_edges[:2]:
                    partners = [
                        (DRUG_BY_INN_EN[p_inn].inn_es.split(" (")[0].strip() if p_inn in DRUG_BY_INN_EN else p_inn)
                        for p_inn in ce.involved_drug_inns
                        if p_inn != cand_inn
                    ]
                    partner_txt = f" con {' + '.join(partners)}" if partners else ""
                    clash_parts.append(f"{ce.label_es}{partner_txt}")
                trace_ledger.record_simulation_veto(
                    source_inn_en=src_inn,
                    candidate_inn_en=cand_inn,
                    veto_code="S1_EMERGENT_CRITICAL_DDI",
                    reason_es=f"Descartado en simulación: {cand_es}{class_tag} genera nuevo choque crítico ({'; '.join(clash_parts)}).",
                )
            continue
        cand_emergent_maj = any(
            _is_truly_emergent_blocking_edge(e, base_edge_ids, base_hyper_members, profile)
            and e.severity == "major"
            and cand_inn in e.involved_drug_inns
            and not _is_inherited_dup_partner_only_edge(e)
            for e in sim_after.edges
        )
        cand_spacing_edges = [
            e for e in sim_after.edges
            if e.spacing_solvable and cand_inn in e.involved_drug_inns and e.edge_id not in base_edge_ids
        ]
        cand_has_manageable_cap = any(
            e.edge_id in _DOSE_CEILING_MANAGEABLE_EDGE_IDS and cand_inn in e.involved_drug_inns
            for e in sim_after.edges
        )

        mbe_txt, mbe_grade, mbe_bonus = _describe_mbe_and_disease_fit(
            cand_inn,
            active_disease_codes,
            profile.country_iso2,
            profile=profile,
            active_condition_ids=active_condition_ids,
            source_inn_en=src_inn,
        )
        # v2.53.1 Clinical Guard: NEVER downgrade gastroprotection from PPI to antacid/alginate when patient takes
        # antiplatelets/anticoagulants (ESC/ACC/ACG require non-CYP2C19 PPI like pantoprazole/rabeprazole or H2RA)
        # or when consolidating a PPI duplication!
        _GI_BLEED_AGENTS = frozenset(
            {"clopidogrel", "aspirin", "prasugrel", "ticagrelor", "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban"}
        )
        _has_gi_bleed_agent = bool(active_inns & _GI_BLEED_AGENTS)
        _has_ppi_dup = sum(1 for d_in in active_inns if _is_ppi_or_pcab(d_in)) >= 2
        if _is_ppi_or_pcab(src_inn) and cand_inn in ("almagate", "sodium alginate") and (_has_gi_bleed_agent or _has_ppi_dup):
            mbe_bonus = min(mbe_bonus, -18)
            mbe_grade = "Solo rescate sintomático (no equivale a gastroprotección IBP)"
            mbe_txt = (
                "Antiácido o barrera física de alivio sintomático: no reemplaza la gastroprotección ulcerosa "
                "(pantoprazol/rabeprazol o famotidina) en pacientes con antiagregantes/anticoagulantes ni sustituye "
                "retirar un IBP duplicado (Guías ESC / ACC / ACG)."
            )
        pgx_txt = _describe_pgx_context(src_inn, cand_inn, profile)
        state_fit_txt, mon_labs = _describe_patient_state_fit(cand_inn, profile, sim_after)
        mech_txt = _describe_mechanism(cand_inn)
        shifts, sh_status, sh_warns = (
            compute_organ_convergence_diff(baseline_sim.organ_load, sim_after.organ_load)
            if (baseline_sim.organ_load and sim_after.organ_load)
            else ([], "none", [])
        )
        if sh_status != "none" and any(s.organ_id == "renal" and s.direction in ("worsened", "tradeoff_caution") for s in shifts):
            if "Creatinina / TFGe" not in mon_labs:
                mon_labs = [*mon_labs, "Creatinina / TFGe"]
        if sh_warns:
            state_fit_txt = f"{state_fit_txt} · {sh_warns[0]}" if state_fit_txt else sh_warns[0]

        # Compare alert keys specific to the swap
        src_alerts_before = set(baseline_sim.alert_labels_by_drug.get(src_inn, []))
        cand_alerts_after = sim_after.alert_labels_by_drug.get(cand_inn, [])
        cand_mod_hosp = (sim_after.moderate_hosp_labels_by_drug or {}).get(cand_inn, [])
        eliminated = [
            lbl
            for k, lbl in baseline_sim.all_alert_keys.items()
            if k not in sim_after.all_alert_keys
        ]
        remaining_new = list(dict.fromkeys([*cand_alerts_after, *cand_mod_hosp, *sh_warns]))[:4]

        score_diff = baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score
        red_pct = max(0, min(100, round(100 * score_diff / base_score))) if score_diff > 0 else 0

        # Determine suitability tier transparently (organ-shifting swaps or moderate 4-axis/DDI increases NEVER rated "optimal"!)
        persists_mmf_ph_clash = "mycophenolate" in active_inns and _is_ppi_or_pcab(cand_inn)
        is_older_sim = profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult
        cand_has_severe = (
            cand_emergent_maj
            or any(
                e.severity == "critical"
                and cand_inn in e.involved_drug_inns
                and _is_blocking_non_spacing_edge(e, profile)
                and not _is_inherited_dup_partner_only_edge(e)
                for e in sim_after.edges
            )
            or persists_mmf_ph_clash
            or mbe_bonus < 0
            or sim_after.counts.duplications > baseline_sim.counts.duplications
            or (
                sim_after.counts.major_ddi > baseline_sim.counts.major_ddi
                and not cand_spacing_edges
            )
            or sim_after.counts.hospital_4axis_critical > baseline_sim.counts.hospital_4axis_critical
            or (
                sim_after.counts.hospital_4axis_major > baseline_sim.counts.hospital_4axis_major
                and not cand_has_manageable_cap
            )
            or sim_after.counts.organ_contra > baseline_sim.counts.organ_contra
            or sim_after.counts.pgx_actionable > baseline_sim.counts.pgx_actionable
        )
        cand_has_moderate = (
            any(
                e.severity in ("major", "moderate") and cand_inn in e.involved_drug_inns and _is_blocking_non_spacing_edge(e, profile)
                for e in sim_after.edges
            )
            or bool(cand_spacing_edges)
            or sh_status != "none"
            or bool(cand_mod_hosp)
            or sim_after.counts.hospital_4axis_moderate > baseline_sim.counts.hospital_4axis_moderate
            or sim_after.counts.moderate_ddi > baseline_sim.counts.moderate_ddi
            or sim_after.counts.phenoconversions > baseline_sim.counts.phenoconversions
            or (is_older_sim and sim_after.counts.acb_total >= 3 and sim_after.counts.acb_total > baseline_sim.counts.acb_total)
        )
        no_severe_improvement = (
            sim_after.counts.major_ddi >= baseline_sim.counts.major_ddi
            and sim_after.counts.hospital_4axis_critical >= baseline_sim.counts.hospital_4axis_critical
            and sim_after.counts.hospital_4axis_major >= baseline_sim.counts.hospital_4axis_major
            and sim_after.counts.organ_contra >= baseline_sim.counts.organ_contra
            and sim_after.counts.duplications >= baseline_sim.counts.duplications
            and sim_after.counts.pgx_actionable >= baseline_sim.counts.pgx_actionable
        )

        if cand_emergent_maj:
            tier = "not_recommended"
            badge = "No recomendada (introduce nueva alerta mayor)"
        elif score_diff > 0 and not cand_has_severe and not cand_has_moderate and not (cand_inn == "almagate" and "mycophenolate" in active_inns):
            tier = "optimal"
            badge = "Óptima (0 cruces en simulación)"
        elif score_diff > 0 and not cand_has_severe:
            tier = "good_with_monitoring"
            badge = (
                "Requiere ajuste por traspaso orgánico"
                if sh_status != "none"
                else "Buena opción (con vigilancia / ajuste)"
            )
        elif score_diff > 0 and not no_severe_improvement:
            tier = "partial_improvement"
            badge = "Mejora parcial (persiste alerta)"
        else:
            tier = "not_recommended"
            badge = "No recomendada (persiste o empeora cruce)"

        ext_ln_meta = ext_line_by_cand.get(cand_inn)
        eff_badge = (
            f"Puente Pascal Clínico · {ext_ln_meta.line_tier} · {badge}"
            if (ext_ln_meta is not None and tier != "not_recommended")
            else badge
        )
        eff_mbe_txt = (
            f"{ext_ln_meta.line_label_es} ({ext_ln_meta.guideline_citation_es}). {mbe_txt}"
            if ext_ln_meta is not None
            else mbe_txt
        )
        eff_mbe_grade = ext_ln_meta.evidence_grade_es if ext_ln_meta is not None else mbe_grade
        opt = SimulatedReplacementOption(
            option_id=f"opt_swap:{src_inn}_to_{cand_inn}",
            action_type="switch_drug",
            resolution_rung=1,
            resolution_status="eliminated" if score_diff > 0 else "monitored_anchor",
            organ_shift_status=sh_status,
            organ_shift_warnings_es=sh_warns,
            organ_shifts=shifts,
            source_drug_inn_en=src_inn,
            source_drug_es=src_es,
            replacement_drug_inn_en=cand_inn,
            replacement_drug_es=cand_es,
            title_es=f"Sustituir {src_es} por {cand_es}",
            suitability_tier=tier,  # type: ignore[arg-type]
            suitability_badge_es=eff_badge,
            risk_reduction_pct=red_pct,
            alerts_before=baseline_sim.counts,
            alerts_after=sim_after.counts,
            resolves_alerts_es=(eliminated or list(src_alerts_before))[:4] if score_diff > 0 else [],
            remaining_or_new_alerts_es=remaining_new,
            mechanism_basis_es=mech_txt,
            mbe_guideline_basis_es=eff_mbe_txt,
            mbe_evidence_grade_es=eff_mbe_grade,
            pgx_basis_es=pgx_txt,
            support_pillar_tags=_compute_support_pillars(eff_mbe_txt, pgx_txt, "switch_drug"),
            patient_state_fit_es=state_fit_txt,
            local_formulary_note_es=_format_34country_access_badge(cand_inn, profile.country_iso2, country_lbl),
            suggested_timing_note_es=(
                "Separar ≥2 h de Micofenolato (quelación Mg²⁺/Al³⁺)"
                if cand_inn == "almagate" and "mycophenolate" in active_inns
                else (
                    f"Separar ≥2–3 h de fármacos con quelación oral ({cand_spacing_edges[0].label_es[:48]})"
                    if cand_spacing_edges
                    else (
                        f"Ajustar según función orgánica ({sh_warns[0][:48]})"
                        if sh_warns
                        else f"Relevo simulado por {cand_es} (menor carga de cruces)"
                    )
                )
            ),
            monitoring_labs_es=mon_labs,
            official_sources_es=(
                f"{ext_ln_meta.guideline_citation_es} · FDA SPL · EMA EPAR · Guías MBE"
                if ext_ln_meta is not None
                else "FDA SPL · EMA EPAR · AEMPS CIMA · Guías MBE" + (" · CPIC" if pgx_txt else "")
            ),
            escalation_source="pascal_clinico_bridge" if ext_ln_meta is not None else None,
            escalation_line_tier=ext_ln_meta.line_tier if ext_ln_meta is not None else None,
        )
        shift_pen = 32 if sh_status == "avoid_vulnerable_organ" else (16 if sh_status == "caution_monitor" else 0)
        form_pen = _formulary_maturity_rank(cand_inn) * 6
        ext_boost = 10 if (ext_ln_meta is not None and tier != "not_recommended") else 0
        rank_key = sim_after.counts.total_risk_score + shift_pen + form_pen - mbe_bonus - ext_boost - (4 if cand_inn in _CLEAN_PK_PREFERENCE_INNS else 0)
        scored_swaps.append((rank_key, -red_pct, opt))

    scored_swaps.sort(key=lambda t: (t[0], t[1], _formulary_maturity_rank(t[2].replacement_drug_inn_en), t[2].replacement_drug_es or ""))

    good_swaps = [o for _r, _p, o in scored_swaps if o.suitability_tier != "not_recommended"]
    bad_swaps = [o for _r, _p, o in scored_swaps if o.suitability_tier == "not_recommended"]

    # Keep ALL simulated viable swaps (v2.49.0: caller splits top 7 into primary `options` and remainder into `extended_viable_options`)
    combined = [*options, *good_swaps[:18]]
    strong_count = sum(1 for o in combined if o.suitability_tier in ("optimal", "good_with_monitoring"))
    tier_anchor, _ = _classify_anchor_tier(source_drug, profile, active_condition_ids)
    _OTC_DEPRESCRIBABLE_TRIGGER_INNS = frozenset(
        {
            "phenylephrine", "pseudoephedrine",
            "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "doxylamine", "promethazine", "hydroxyzine",
            "dextromethorphan", "cloperastine", "cyclobenzaprine", "orphenadrine", "carisoprodol",
            "bisacodyl", "senna glycosides", "sodium picosulfate",
            "sildenafil", "tadalafil", "vardenafil",
        }
    )
    if (
        strong_count < 2
        or excl_set
        or tier_anchor == "protected_anchor"
        or _is_ppi_or_pcab(src_inn)
        or src_inn in _OTC_DEPRESCRIBABLE_TRIGGER_INNS
    ):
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
            sim_cache=sim_cache,
            active_condition_ids=active_condition_ids,
        )
        if any(f.option_id in (f"opt_mbe_deprescribe_ppi:{src_inn}", f"opt_mbe_deprescribe_otc:{src_inn}") for f in fallbacks):
            combined = [o for o in combined if o.option_id != f"opt_pause:{src_inn}"]
        for fb in fallbacks:
            if fb.option_id.startswith(("opt_mbe_deprescribe_ppi:", "opt_mbe_deprescribe_otc:", "opt_pgx_support:")):
                combined.append(fb)
            elif strong_count == 0 or tier_anchor == "protected_anchor" or not any(o.suitability_tier in ("optimal", "good_with_monitoring") for o in combined):
                combined.append(fb)

    if (
        bad_swaps
        and len(combined) < 5
        and strong_count == 0
        and (
            not any(o.action_type == "monitor_keep" for o in combined)
            or bad_swaps[0].alerts_after.total_risk_score < baseline_sim.counts.total_risk_score
        )
    ):
        combined.append(bad_swaps[0])

    if trace_ledger is not None and bad_swaps:
        kept_inns = {o.replacement_drug_inn_en for o in combined if o.replacement_drug_inn_en}
        for bopt in bad_swaps:
            b_inn = bopt.replacement_drug_inn_en
            if not b_inn or b_inn in kept_inns:
                continue
            b_es = bopt.replacement_drug_es or b_inn
            b_entry = DRUG_BY_INN_EN.get(b_inn)
            b_cls = (
                b_entry.therapeutic_class_es.split(" — ")[-1].split(" (")[0].strip()
                if b_entry and b_entry.therapeutic_class_es
                else ""
            )
            cls_tag = f" ({b_cls})" if b_cls else ""
            clashes = "; ".join(bopt.remaining_or_new_alerts_es[:2]) if bopt.remaining_or_new_alerts_es else bopt.suitability_badge_es
            trace_ledger.record_simulation_veto(
                source_inn_en=src_inn,
                candidate_inn_en=b_inn,
                veto_code="S2_SIMULATION_CLASH_OR_NO_BENEFIT",
                reason_es=f"Evaluado y no priorizado: {b_es}{cls_tag} — {clashes}.",
            )

    combined = annotate_and_crown_sim_options_bap(
        combined,
        formulary_maturity_fn=_formulary_maturity_rank,
        first_line_clean_inns=_FIRST_LINE_CLEAN_SWAPS,
        active_lens_id=active_lens_id,
        is_older=profile.age_band in ("65-79", "80+"),
    )
    for o in combined:
        o.risk_profile_delta = build_clinical_risk_profile_delta(
            alerts_before=o.alerts_before,
            alerts_after=o.alerts_after,
            organ_shift_status=o.organ_shift_status,
            organ_shifts=o.organ_shifts,
            preserves_pathology_coverage=True,
            preserves_protected_anchors=True,
            action_type=o.action_type,
            resolution_status=o.resolution_status,
            resolves_target=o.risk_reduction_pct > 0,
        )
        o.transition_pk_protocol = build_transition_pk_protocol(
            action_type=o.action_type,
            source_inn=o.source_drug_inn_en,
            replacement_inn=o.replacement_drug_inn_en,
            background_inns=[d.inn_en for d in baseline_drugs if d.inn_en != o.source_drug_inn_en],
            profile=profile,
        )
    return combined[:22]


def _apply_step_to_regimen(
    drugs: list[NormalizedDrug],
    step_opt: SimulatedReplacementOption,
    lang: SupportedLang,
    resolved_pairs: set[frozenset[str]],
    resolved_mechs: set[tuple[str, str]],
) -> list[NormalizedDrug]:
    """Apply a single resolution step faithfully — monitor_keep NEVER fakes clearance!"""
    src = step_opt.source_drug_inn_en
    if step_opt.action_type == "monitor_keep":
        return list(drugs)
    if step_opt.action_type == "switch_drug" and step_opt.replacement_drug_inn_en:
        next_drugs: list[NormalizedDrug] = []
        for d in drugs:
            if d.inn_en == src:
                next_drugs.append(_make_normalized_drug(step_opt.replacement_drug_inn_en, lang, base_drug=d))
            else:
                next_drugs.append(d)
        return next_drugs
    if step_opt.action_type in ("pause_temporary", "deprescribe"):
        return [d for d in drugs if d.inn_en != src]
    if step_opt.action_type == "add_enabler" and step_opt.replacement_drug_inn_en:
        rep_inn = step_opt.replacement_drug_inn_en
        next_drugs = list(drugs)
        if not any(d.inn_en == rep_inn for d in next_drugs):
            next_drugs.append(_make_normalized_drug(rep_inn, lang))
        if rep_inn in ("patiromer", "sodium zirconium cyclosilicate"):
            resolved_mechs.add((src, "hyperkalemia_trap"))
            resolved_mechs.add((src, "hyperkalemia"))
            # Co-apply ≥2-3h oral spacing rule so spacing_solvable pairs (e.g. Patiromer+Levothyroxine) stay cleanly managed!
            resolved_mechs.add((rep_inn, "spacing"))
        return next_drugs
    if step_opt.action_type == "formulation_switch" and src == "mycophenolate":
        next_drugs = [
            (
                d.model_copy(
                    update={
                        "confirmed_formulation": "mycophenolate_ec_mps",
                        "confirmed_formulation_label_es": "Micofenolato sódico entérico (Myfortic® / EC-MPS · inmune al pH gástrico)",
                    }
                )
                if d.inn_en == "mycophenolate"
                else d
            )
            for d in drugs
        ]
        for d in next_drugs:
            if _is_ppi_or_pcab(d.inn_en):
                resolved_pairs.add(frozenset({"mycophenolate", d.inn_en}))
        return next_drugs
    if step_opt.action_type == "schedule_space":
        if src == "ceftriaxone" and step_opt.option_id == "opt_space:ceftriaxone_tpn_lumen":
            resolved_mechs.add(("ceftriaxone", "tpn_ceftriaxone_calcium_precipitation"))
        elif step_opt.option_id.startswith("opt_space:"):
            pair_token = step_opt.option_id.split("opt_space:", 1)[1]
            resolved_mechs.add((f"space:{pair_token}", "spacing"))
    if step_opt.action_type == "dose_adjust" and step_opt.option_id.startswith("opt_adj:"):
        for mc in ("ckd_label_adjustment", "hd_dialyzable_post_dose", "crrt_clearance", "arc_underdosing_risk", "child_pugh_c_contra_or_b_ceiling", "malnutrition_sarcopenia_glutathione"):
            resolved_mechs.add((src, mc))
    if step_opt.action_type == "dose_adjust" and step_opt.option_id.startswith("opt_pgx_dose:"):
        parts_pgx = step_opt.option_id.split(":")
        if len(parts_pgx) >= 3:
            resolved_mechs.add((src, f"pgx:{':'.join(parts_pgx[2:])}"))
    if step_opt.action_type == "add_prophylaxis":
        resolved_mechs.add(("hosp:nutrition:refeeding:thiamine_missing", "refeeding_thiamine_prophylaxis"))
        resolved_mechs.add(("*", "refeeding_thiamine_prophylaxis"))
    return list(drugs)


def _to_graph_step(
    opt: SimulatedReplacementOption,
    prob_opt: ProblemResolutionOption | None = None,
) -> GraphResolutionStep:
    conf_form = prob_opt.confirmed_formulation_code if prob_opt else (
        "mycophenolate_ec_mps" if (opt.action_type == "formulation_switch" and opt.source_drug_inn_en == "mycophenolate") else None
    )
    r_kind = prob_opt.rescue_kind if prob_opt else (
        "formulation_switch" if opt.action_type == "formulation_switch"
        else ("deprescribe" if opt.action_type == "deprescribe"
        else ("add_enabler" if opt.action_type == "add_enabler" else None))
    )
    ep_layer = prob_opt.epistemic_layer if prob_opt else infer_mechanistic_tensor(
        opt.replacement_drug_inn_en or opt.source_drug_inn_en,
        formulation_code=conf_form,
    ).epistemic_layer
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
        monitoring_labs_es=list(opt.monitoring_labs_es),
        suggested_resume_days=opt.suggested_resume_days,
        resolution_rung=opt.resolution_rung,
        resolution_status=opt.resolution_status,
        rescue_kind=r_kind,  # type: ignore[arg-type]
        epistemic_layer=ep_layer,
        confirmed_formulation_code=conf_form,  # type: ignore[arg-type]
        monitoring_thresholds_es=list(prob_opt.monitoring_thresholds_es) if prob_opt else [],
        organ_shift_status=opt.organ_shift_status,
        organ_shift_warnings_es=list(opt.organ_shift_warnings_es),
        evidence_pyramid_level=(prob_opt.evidence_pyramid_level if prob_opt else opt.evidence_pyramid_level),
        evidence_pyramid_rank=(prob_opt.evidence_pyramid_rank if prob_opt else opt.evidence_pyramid_rank),
        evidence_pyramid_label_es=(
            (prob_opt.evidence_pyramid_label_es if prob_opt and prob_opt.evidence_pyramid_label_es else opt.evidence_pyramid_label_es)
        ),
        is_bap_recommended=bool(prob_opt.is_bap_recommended if prob_opt else opt.is_bap_recommended),
        transition_pk_protocol=(prob_opt.transition_pk_protocol if (prob_opt and prob_opt.transition_pk_protocol) else opt.transition_pk_protocol),
    )


_AXIS_LABELS_ES: dict[str, str] = {
    "renal": "Eje renal y depuración",
    "hepatic": "Eje hepático y biliar",
    "cardiac_qtc": "Ritmo cardíaco y QTc",
    "gi_bleeding": "Mucosa gástrica y sangrado",
    "cns_acb": "Sistema nervioso y carga anticolinérgica",
    "hematologic_immune": "Inmunosupresión / hematología",
    "metabolic_electrolyte": "Eje metabólico y electrolitos",
    "nutritional_route": "Eje nutricional, albúmina y vía",
    "pk_cyp_metabolism": "Metabolismo CYP / Fenoconversión PK",
    "pgx": "Farmacogenética clínica (CPIC)",
    "allergy": "Alergia o reactividad cruzada",
    "duplication": "Duplicidad terapéutica",
    "general": "Interacción farmacológica",
}

_PROBLEM_KIND_PRIORITY: dict[str, int] = {
    "allergy": 0,
    "ddi_major": 1,
    "duplication": 2,
    "organ_4axis": 3,
    "pgx": 4,
    "phenoconversion": 5,
    "ddi_moderate": 6,
}

_ORGAN_SHIFT_PENALTY: dict[str, int] = {
    "none": 0,
    "caution_monitor": 10,
    "avoid_vulnerable_organ": 28,
}


def _step_disruption_cost(
    opt: SimulatedReplacementOption,
    group_by_inn: dict[str, AlertDrugOptimizationGroup],
) -> int:
    """Tiered Disruption Cost + Organ-Shift Penalty (PRN/NSAID 4 < modifiable 8 < caution 18 < Pascal anchor 45 < clinician anchor 120)."""
    grp = group_by_inn.get(opt.source_drug_inn_en)
    tier = grp.anchor_protection_tier if grp else "modifiable"
    src_kind = grp.anchor_source if grp else "none"
    if opt.action_type == "monitor_keep":
        base = 1
    elif opt.action_type in ("formulation_switch", "schedule_space", "dose_adjust", "add_prophylaxis", "add_enabler"):
        base = 2
    elif tier == "protected_anchor":
        base = 120 if src_kind in ("clinician_locked", "both") else 45
    elif opt.action_type == "deprescribe":
        base = 3
    elif tier == "caution_specialist":
        base = 18
    else:
        src_entry = DRUG_BY_INN_EN.get(opt.source_drug_inn_en)
        src_atc = (src_entry.atc_code or "").upper() if src_entry else ""
        # Symptom-driven PRN culprits (e.g. systemic NSAIDs) have the lowest clinical disruption cost
        base = 4 if src_atc.startswith(("M01AA", "M01AB", "M01AC", "M01AE", "M01AG", "M01AH")) else 8
    return base + _ORGAN_SHIFT_PENALTY.get(opt.organ_shift_status, 0)


def _evaluate_option_combo(
    steps_opts: list[SimulatedReplacementOption],
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    group_by_inn: dict[str, AlertDrugOptimizationGroup],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
) -> tuple[
    list[NormalizedDrug],
    _RegimenSimResult,
    list[str],
    list[str],
    list[str],
    list[str],
    bool,
    list[OrganConvergenceShift],
    OrganShiftStatus,
    list[str],
]:
    """Simulate a set of candidate resolution steps together against the full regimen + organ convergence."""
    all_base_edge_ids = {e.edge_id for e in baseline_sim.edges}
    sim_drugs = list(baseline_drugs)
    res_pairs: set[frozenset[str]] = set()
    res_mechs: set[tuple[str, str]] = set()
    anchors_ok = True
    monitored_inns: set[str] = set()
    protocol_inns: set[str] = set()

    paused_protected_anchors: list[str] = []
    for opt in steps_opts:
        grp = group_by_inn.get(opt.source_drug_inn_en)
        if grp and grp.anchor_protection_tier == "protected_anchor":
            if opt.action_type == "switch_drug":
                anchors_ok = False
            elif opt.action_type in ("pause_temporary", "deprescribe"):
                paused_protected_anchors.append(opt.source_drug_inn_en)
        if opt.action_type == "monitor_keep":
            monitored_inns.add(opt.source_drug_inn_en)
        elif opt.action_type in ("dose_adjust", "schedule_space", "add_enabler", "formulation_switch"):
            protocol_inns.add(opt.source_drug_inn_en)
        sim_drugs = _apply_step_to_regimen(sim_drugs, opt, lang, res_pairs, res_mechs)

    # Pausing ONE redundant member of a same-class duplication (e.g. Warfarin + Apixaban -> keep Apixaban)
    # is life-saving de-duplication, NOT an anchor violation!
    if paused_protected_anchors:
        remaining_dup_classes: set[str] = set()
        for rd in sim_drugs:
            for cid, _clbl in _dup_groups_for_drug(rd.inn_en, rd.atc_code, rd.inn_es):
                remaining_dup_classes.add(cid)
        for p_inn in paused_protected_anchors:
            p_classes = {cid for cid, _clbl in _dup_groups_for_drug(p_inn)}
            if not (p_classes & remaining_dup_classes):
                anchors_ok = False
                break

    sim_res = _evaluate_regimen_snapshot(
        sim_drugs,
        profile,
        biogeog_group,
        lang,
        override_resolved_pairs=res_pairs,
        override_resolved_mechanisms=res_mechs,
        sim_cache=sim_cache,
    )
    after_ids = {e.edge_id for e in sim_res.edges}
    resolved_ids = sorted(all_base_edge_ids - after_ids)

    mitigated_set: set[str] = set()
    monitored_set: set[str] = set()
    remaining_set: set[str] = set()
    for e in baseline_sim.edges:
        if e.edge_id not in after_ids:
            continue
        if any(inn in protocol_inns for inn in e.involved_drug_inns):
            mitigated_set.add(e.edge_id)
        elif any(inn in monitored_inns for inn in e.involved_drug_inns):
            monitored_set.add(e.edge_id)
        else:
            remaining_set.add(e.edge_id)

    shifts, shift_status, shift_warnings = compute_organ_convergence_diff(
        baseline_sim.organ_load,
        sim_res.organ_load,
    )
    return (
        sim_drugs,
        sim_res,
        resolved_ids,
        sorted(mitigated_set),
        sorted(monitored_set),
        sorted(remaining_set),
        anchors_ok,
        shifts,
        shift_status,
        shift_warnings,
    )


def _prune_redundant_steps(
    steps_opts: list[SimulatedReplacementOption],
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    group_by_inn: dict[str, AlertDrugOptimizationGroup],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
) -> tuple[list[SimulatedReplacementOption], int]:
    """1-Minimal Redundant-Step Pruning (O(k) single pass): drop any step whose removal leaves coverage & risk equal or better."""
    if len(steps_opts) <= 1:
        return list(steps_opts), 0

    current = list(steps_opts)
    pruned = 0
    _, full_sim, full_res, full_mit, full_mon, full_rem, _, _, full_shift_st, _ = _evaluate_option_combo(
        current, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
    )
    full_covered = set(full_res) | set(full_mit) | set(full_mon)
    full_rem_set = set(full_rem)

    # Test highest-disruption / non-hub steps ONCE in deterministic order (O(k) instead of quadratic restart!)
    ordered_oids = [
        o.option_id
        for o in sorted(
            current,
            key=lambda opt: (-_step_disruption_cost(opt, group_by_inn), opt.option_id),
        )
        if o.action_type != "monitor_keep"
    ]
    for target_oid in ordered_oids:
        if len(current) <= 1:
            break
        candidate = [o for o in current if o.option_id != target_oid]
        if len(candidate) == len(current):
            continue
        _, c_sim, c_res, c_mit, c_mon, c_rem, _, _, c_shift_st, _ = _evaluate_option_combo(
            candidate, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
        c_covered = set(c_res) | set(c_mit) | set(c_mon)
        c_rem_set = set(c_rem)
        if (
            c_rem_set.issubset(full_rem_set)
            and full_covered.issubset(c_covered)
            and c_sim.counts.total_risk_score <= full_sim.counts.total_risk_score
            and _ORGAN_SHIFT_PENALTY.get(c_shift_st, 0) <= _ORGAN_SHIFT_PENALTY.get(full_shift_st, 0)
        ):
            current = candidate
            full_sim = c_sim
            full_covered = c_covered
            full_rem_set = c_rem_set
            full_shift_st = c_shift_st
            pruned += 1
    return current, pruned


def _build_conflict_graph_and_paths(
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    drug_groups: list[AlertDrugOptimizationGroup],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
    edge_to_problem_id: dict[str, str] | None = None,
    default_full_bundle: FullResolutionBundle | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    clinician_anchors: frozenset[str] | set[str] | None = None,
) -> ConflictGraphPayload:
    """Build Drug + Patient-State + Syndrome-Hyperedge Conflict Graph and solve minimum-disruption paths."""
    group_by_inn = {g.drug_inn_en: g for g in drug_groups}
    nodes: list[ConflictGraphNode] = []
    seen_aux_nodes: dict[str, ConflictGraphNode] = {}

    # Pre-index per-drug organ roles from categorical organ_load_profile (for 2-Lens Bipartite Graph!)
    organ_roles_by_inn: dict[str, dict[str, str]] = collections.defaultdict(dict)
    if baseline_sim.organ_load:
        for org_item in baseline_sim.organ_load.organs:
            for c in org_item.contributors:
                organ_roles_by_inn[c.inn_en][org_item.organ_id] = c.role_kind

    # 1. Drug nodes enriched with 12-domain therapeutic classification, organ roles & transparent anchor evidence
    domain_buckets: dict[str, tuple[str, str, list[str]]] = {}
    for d in baseline_drugs:
        grp = group_by_inn.get(d.inn_en)
        tier, _tnote, anch_src, anch_rat, anch_cit, anch_lvl = _classify_anchor_with_evidence(
            d, profile, active_condition_ids, clinician_anchors
        )
        dom_meta, _is_multi, _hint = classify_drug_clinical_domain(
            d.inn_en,
            purpose_code=d.purpose_code,
            purpose_user_declared=d.purpose_user_declared,
        )
        dom_id = dom_meta.domain_id
        dom_lbl = dom_meta.short_es
        dom_color = dom_meta.color_token
        if dom_id not in domain_buckets:
            domain_buckets[dom_id] = (dom_lbl, dom_color, [])
        domain_buckets[dom_id][2].append(d.inn_en)
        org_roles = dict(organ_roles_by_inn.get(d.inn_en, {}))

        if grp:
            has_crit = any(e.severity == "critical" and d.inn_en in e.involved_drug_inns for e in baseline_sim.edges)
            has_maj = any(e.severity == "major" and d.inn_en in e.involved_drug_inns for e in baseline_sim.edges)
            sev: str = "critical" if has_crit else ("major" if has_maj else "moderate")
            anchor_tag_es = (
                "Ancla médico + Pascal"
                if anch_src == "both"
                else ("Ancla médico" if anch_src == "clinician_locked" else "Ancla Pascal")
            )
            nodes.append(
                ConflictGraphNode(
                    node_id=f"drug:{d.inn_en}",
                    node_kind="drug",
                    label_es=d.inn_es.split(" (")[0].strip(),
                    sublabel_es=f"{grp.conflict_degree} alerta(s) · {anchor_tag_es if tier == 'protected_anchor' else ('Supervisado' if tier == 'caution_specialist' else 'Modificable')}",
                    inn_en=d.inn_en,
                    severity=sev,  # type: ignore[arg-type]
                    conflict_score=grp.conflict_score,
                    conflict_degree=grp.conflict_degree,
                    anchor_protection_tier=tier,
                    anchor_source=anch_src,
                    anchor_evidence_rationale_es=anch_rat,
                    anchor_evidence_citation_es=anch_cit,
                    anchor_evidence_level=anch_lvl,
                    is_conflict_hub=grp.is_conflict_hub,
                    domain_id=dom_id,
                    domain_label_es=dom_lbl,
                    domain_color=dom_color,
                    organ_roles=org_roles,
                )
            )
        else:
            nodes.append(
                ConflictGraphNode(
                    node_id=f"drug:{d.inn_en}",
                    node_kind="drug",
                    label_es=d.inn_es.split(" (")[0].strip(),
                    sublabel_es=(
                        "Ancla médico · Sin alertas"
                        if anch_src in ("clinician_locked", "both")
                        else ("Ancla Pascal · Sin alertas" if tier == "protected_anchor" else "Sin conflictos activos")
                    ),
                    inn_en=d.inn_en,
                    severity="clear",
                    conflict_score=0,
                    conflict_degree=0,
                    anchor_protection_tier=tier,
                    anchor_source=anch_src,
                    anchor_evidence_rationale_es=anch_rat,
                    anchor_evidence_citation_es=anch_cit,
                    anchor_evidence_level=anch_lvl,
                    is_conflict_hub=False,
                    domain_id=dom_id,
                    domain_label_es=dom_lbl,
                    domain_color=dom_color,
                    organ_roles=org_roles,
                )
            )

    therapeutic_domains = [
        TherapeuticDomainCluster(
            domain_id=did,
            label_es=lbl,
            color_token=color,
            drug_inns_en=inns,
        )
        for did, (lbl, color, inns) in sorted(
            domain_buckets.items(), key=lambda kv: (-len(kv[1][2]), kv[1][0])
        )
    ]

    # 2. Edges + Patient-State constraint nodes + Reified Syndrome-Hyperedge nodes
    graph_edges: list[ConflictGraphEdge] = []
    for e in baseline_sim.edges:
        clean_mech = (e.mechanism_es or "").replace("_", " ").strip()
        pid = e.problem_id or (edge_to_problem_id or {}).get(e.edge_id) or e.edge_id
        graph_edges.append(
            ConflictGraphEdge(
                edge_id=e.edge_id,
                source_id=e.source_id,
                target_id=e.target_id,
                edge_kind=e.edge_kind,
                severity=e.severity,  # type: ignore[arg-type]
                label_es=e.label_es,
                mechanism_es=clean_mech,
                problem_id=pid,
            )
        )
        if e.target_id.startswith(("state:", "hyper:")):
            nkind = "syndrome_hyperedge" if e.target_id.startswith("hyper:") else "patient_state"
            if e.target_id not in seen_aux_nodes:
                seen_aux_nodes[e.target_id] = ConflictGraphNode(
                    node_id=e.target_id,
                    node_kind=nkind,  # type: ignore[arg-type]
                    label_es=e.state_node_label_es or e.target_id.split(":", 1)[-1].replace("_", " "),
                    sublabel_es=e.state_node_sublabel_es or ("Síndrome multifactorial" if nkind == "syndrome_hyperedge" else "Estado clínico actual"),
                    severity="critical" if e.severity == "critical" else "major",
                    conflict_degree=1,
                )
            else:
                seen_aux_nodes[e.target_id].conflict_degree += 1

    nodes.extend(seen_aux_nodes.values())
    all_base_edge_ids = {e.edge_id for e in baseline_sim.edges}
    base_score = max(1, baseline_sim.counts.total_risk_score)

    # 3. Combinatorial Path Solver (1-change Hub -> Multi-Component Joint Optimal -> Conservative Non-Swap -> MBE/PGx)
    optimal_paths: list[GraphOptimizationPath] = []

    actionable_by_drug: list[tuple[AlertDrugOptimizationGroup, SimulatedReplacementOption]] = []
    for g in drug_groups:
        best_opt = next(
            (
                o
                for o in g.options
                if o.suitability_tier in ("optimal", "good_with_monitoring", "partial_improvement")
                and o.risk_reduction_pct > 0
            ),
            None,
        )
        if best_opt:
            actionable_by_drug.append((g, best_opt))

    # Strategy 1: Minimal Intervention (1 single change on the highest-impact modifiable/hub drug!)
    best_single: tuple[
        int,
        SimulatedReplacementOption,
        _RegimenSimResult,
        list[str],
        list[str],
        list[str],
        list[str],
        bool,
        list[OrganConvergenceShift],
    ] | None = None
    for _g, opt in actionable_by_drug:
        _, sim_r, res_ids, mit_ids, mon_ids, rem_ids, anchors_ok, shifts, shift_st, _ = _evaluate_option_combo(
            [opt], baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
        anchor_pen = 0 if anchors_ok else 35
        disrupt_pen = _step_disruption_cost(opt, group_by_inn)
        shift_pen = _ORGAN_SHIFT_PENALTY.get(shift_st, 0)
        rank_val = sim_r.counts.total_risk_score + anchor_pen + disrupt_pen + (shift_pen // 2)
        if best_single is None or rank_val < best_single[0]:
            best_single = (rank_val, opt, sim_r, res_ids, mit_ids, mon_ids, rem_ids, anchors_ok, shifts)

    if best_single is not None:
        _, s_opt, s_sim, s_res_ids, s_mit_ids, s_mon_ids, s_rem_ids, s_anchors, s_shifts = best_single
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
                mitigated_edge_ids=s_mit_ids,
                monitored_anchor_edge_ids=s_mon_ids,
                remaining_edge_ids=s_rem_ids,
                steps=[_to_graph_step(s_opt)],
                residual_notes_es=[e.label_es for e in s_sim.edges[:3]],
                organ_shifts=s_shifts,
            )
        )

    # Strategy 2: Connected-Component + Multi-Drug Joint Optimal Combination
    # Fast path (v2.31.3): for high-complexity regimens (>8 alert drugs), project the ALREADY-verified & pruned
    # default_full_bundle directly — 0 extra snapshots AND 100% consistent with Guided Flow!
    if (
        len(actionable_by_drug) > 8
        and default_full_bundle is not None
        and len(default_full_bundle.steps) >= 2
        and best_single is not None
        and default_full_bundle.alerts_after.total_risk_score < best_single[2].counts.total_risk_score
    ):
        m_red = max(
            0,
            min(
                100,
                round(
                    100
                    * (baseline_sim.counts.total_risk_score - default_full_bundle.alerts_after.total_risk_score)
                    / base_score
                ),
            ),
        )
        prune_note = (
            f" ({default_full_bundle.redundant_steps_pruned_count} paso redundante podado)"
            if default_full_bundle.redundant_steps_pruned_count
            else ""
        )
        optimal_paths.append(
            GraphOptimizationPath(
                path_id="graph_path:combined_optimal",
                strategy_kind="combined_optimal",
                title_es=f"Ruta óptima combinada ({len(default_full_bundle.steps)} ajustes conjuntos)",
                rationale_es=(
                    f"Simulación conjunta verificada: resuelve {len(default_full_bundle.resolved_edge_ids)} de "
                    f"{len(all_base_edge_ids)} aristas de conflicto (−{m_red} % carga de riesgo){prune_note}."
                ),
                changes_count=len(default_full_bundle.steps),
                anchors_preserved=default_full_bundle.anchors_preserved,
                alerts_before=baseline_sim.counts,
                alerts_after=default_full_bundle.alerts_after,
                risk_reduction_pct=m_red,
                resolved_edge_ids=list(default_full_bundle.resolved_edge_ids),
                mitigated_edge_ids=list(default_full_bundle.mitigated_edge_ids),
                monitored_anchor_edge_ids=list(default_full_bundle.monitored_anchor_edge_ids),
                remaining_edge_ids=list(default_full_bundle.remaining_edge_ids),
                steps=list(default_full_bundle.steps),
                residual_notes_es=[],
                organ_shifts=list(default_full_bundle.organ_shifts),
                pruned_redundant_steps_count=default_full_bundle.redundant_steps_pruned_count,
            )
        )
    elif len(actionable_by_drug) >= 2 and best_single is not None and best_single[2].counts.total_risk_score > 0:
        # 2a. Exact 2/3-step search on top 6 drugs (guarantees optimal interaction-coupled clusters)
        pool = actionable_by_drug[:6]
        best_multi_opts: list[SimulatedReplacementOption] | None = None
        best_multi_rank: int | None = None
        best_multi_score: int = best_single[2].counts.total_risk_score

        for r_len in (2, 3):
            if len(pool) < r_len:
                continue
            for combo in combinations(pool, r_len):
                combo_opts = [opt for _g, opt in combo]
                rep_inns = [o.replacement_drug_inn_en for o in combo_opts if o.replacement_drug_inn_en]
                if len(rep_inns) != len(set(rep_inns)):
                    continue
                _, sim_r, _res, _mit, _mon, _rem, anchors_ok, _shifts, shift_st, _ = _evaluate_option_combo(
                    combo_opts, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
                )
                disrupt = sum(_step_disruption_cost(o, group_by_inn) for o in combo_opts)
                anchor_pen = 0 if anchors_ok else 35
                shift_pen = _ORGAN_SHIFT_PENALTY.get(shift_st, 0)
                rank_val = sim_r.counts.total_risk_score + anchor_pen + shift_pen + (disrupt // 3) + r_len * 2
                if best_multi_rank is None or rank_val < best_multi_rank:
                    best_multi_rank = rank_val
                    best_multi_opts = combo_opts
                    best_multi_score = sim_r.counts.total_risk_score

        # 2b. If additional actionable drugs remain unresolved in other components (e.g., 15-40 drug hospital regimen),
        # greedily extend across all remaining actionable drugs!
        chosen_multi = list(best_multi_opts) if best_multi_opts is not None else [best_single[1]]
        chosen_srcs = {o.source_drug_inn_en for o in chosen_multi}
        chosen_reps = {o.replacement_drug_inn_en for o in chosen_multi if o.replacement_drug_inn_en}
        _, cur_sim, _, _, _, cur_rem, _, _, _, _ = _evaluate_option_combo(
            chosen_multi, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
        if cur_rem and len(actionable_by_drug) > len(chosen_multi):
            for _g, cand_opt in actionable_by_drug:
                if cand_opt.source_drug_inn_en in chosen_srcs:
                    continue
                if cand_opt.replacement_drug_inn_en and cand_opt.replacement_drug_inn_en in chosen_reps:
                    continue
                trial = [*chosen_multi, cand_opt]
                _, t_sim, _, _, _, t_rem, _, _, t_shift_st, _ = _evaluate_option_combo(
                    trial, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
                )
                if len(t_rem) < len(cur_rem) and t_sim.counts.total_risk_score < cur_sim.counts.total_risk_score:
                    if t_shift_st != "avoid_vulnerable_organ" or len(t_rem) == 0:
                        chosen_multi = trial
                        chosen_srcs.add(cand_opt.source_drug_inn_en)
                        if cand_opt.replacement_drug_inn_en:
                            chosen_reps.add(cand_opt.replacement_drug_inn_en)
                        cur_sim = t_sim
                        cur_rem = t_rem

        # 2c. 1-Minimal Redundant-Step Pruning
        pruned_multi, pruned_count = _prune_redundant_steps(
            chosen_multi, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
        _, m_sim, m_res_ids, m_mit_ids, m_mon_ids, m_rem_ids, m_anchors, m_shifts, _, _ = _evaluate_option_combo(
            pruned_multi, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
        if len(pruned_multi) >= 2 and m_sim.counts.total_risk_score < best_single[2].counts.total_risk_score:
            m_red = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - m_sim.counts.total_risk_score) / base_score)))
            prune_note = f" ({pruned_count} paso redundante podado)" if pruned_count else ""
            optimal_paths.append(
                GraphOptimizationPath(
                    path_id="graph_path:combined_optimal",
                    strategy_kind="combined_optimal",
                    title_es=f"Ruta óptima combinada ({len(pruned_multi)} ajustes conjuntos)",
                    rationale_es=(
                        f"Simulación conjunta verificada: resuelve {len(m_res_ids)} de {len(all_base_edge_ids)} aristas de conflicto "
                        f"(−{m_red} % carga de riesgo) sin generar nuevas interacciones mayores entre las alternativas elegidas{prune_note}."
                    ),
                    changes_count=len(pruned_multi),
                    anchors_preserved=m_anchors,
                    alerts_before=baseline_sim.counts,
                    alerts_after=m_sim.counts,
                    risk_reduction_pct=m_red,
                    resolved_edge_ids=m_res_ids,
                    mitigated_edge_ids=m_mit_ids,
                    monitored_anchor_edge_ids=m_mon_ids,
                    remaining_edge_ids=m_rem_ids,
                    steps=[_to_graph_step(o) for o in pruned_multi],
                    residual_notes_es=[e.label_es for e in m_sim.edges[:3]],
                    organ_shifts=m_shifts,
                    pruned_redundant_steps_count=pruned_count,
                )
            )

    # Strategy 3: Conservative Non-Swap Path (formulation / spacing / stratum adjust / prophylaxis without replacing molecule)
    conservative_opts = [
        o
        for g in drug_groups
        for o in g.options
        if o.action_type in ("formulation_switch", "schedule_space", "dose_adjust", "add_prophylaxis") and o.risk_reduction_pct > 0
    ]
    if conservative_opts:
        picked_cons: list[SimulatedReplacementOption] = []
        seen_src: set[str] = set()
        for o in conservative_opts:
            if o.source_drug_inn_en not in seen_src:
                seen_src.add(o.source_drug_inn_en)
                picked_cons.append(o)
            if len(picked_cons) >= 4:
                break
        _, c_sim, c_res_ids, c_mit_ids, c_mon_ids, c_rem_ids, c_anchors, c_shifts, _, _ = _evaluate_option_combo(
            picked_cons, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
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
                    mitigated_edge_ids=c_mit_ids,
                    monitored_anchor_edge_ids=c_mon_ids,
                    remaining_edge_ids=c_rem_ids,
                    steps=[_to_graph_step(o) for o in picked_cons],
                    residual_notes_es=[e.label_es for e in c_sim.edges[:3]],
                    organ_shifts=c_shifts,
                )
            )

    # Strategy 4: Guaranteed MBE / Pharmacogenetics (CPIC) / Clinical Guidelines Fallback Path
    has_conservative = any(p.strategy_kind == "conservative_adjust" for p in optimal_paths)
    if not optimal_paths or not has_conservative:
        support_opts: list[SimulatedReplacementOption] = []
        seen_sup_src: set[str] = set()
        for g in drug_groups:
            sup = next(
                (
                    o
                    for o in g.options
                    if o.option_id.startswith(("opt_pgx_support:", "opt_mbe_support:", "opt_form:", "opt_adj:", "opt_mbe_deprescribe_ppi:", "opt_mbe_deprescribe_otc:"))
                ),
                None,
            )
            if sup and sup.source_drug_inn_en not in seen_sup_src:
                seen_sup_src.add(sup.source_drug_inn_en)
                support_opts.append(sup)
            if len(support_opts) >= 4:
                break
        if support_opts:
            _, s_sim, s_res_ids, s_mit_ids, s_mon_ids, s_rem_ids, s_anchors, s_shifts, _, _ = _evaluate_option_combo(
                support_opts, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
            )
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
                    mitigated_edge_ids=s_mit_ids,
                    monitored_anchor_edge_ids=s_mon_ids,
                    remaining_edge_ids=s_rem_ids,
                    steps=[_to_graph_step(o) for o in support_opts],
                    residual_notes_es=[e.label_es for e in s_sim.edges[:3]],
                    organ_shifts=s_shifts,
                )
            )

    hubs = [g.drug_inn_en for g in drug_groups if g.is_conflict_hub]
    hub_names = ", ".join(g.drug_inn_es for g in drug_groups if g.is_conflict_hub) or "los nodos activos"
    summary_es = (
        f"Se identificaron {len(drug_groups)} fármacos involucrados en {len(graph_edges)} conflicto(s) activo(s). "
        f"Nodo(s) hub prioritario(s): {hub_names}. Selecciona una ruta óptima o resuelve problema por problema abajo."
    )

    return ConflictGraphPayload(
        active_alert_drug_count=len(drug_groups),
        hub_drug_inns_en=hubs,
        nodes=nodes,
        edges=graph_edges,
        optimal_paths=optimal_paths,
        therapeutic_domains=therapeutic_domains,
        graph_summary_es=summary_es,
    )


def _synthesize_prophylaxis_option(
    problem_id: str,
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
) -> SimulatedReplacementOption | None:
    """Synthesize Peldaño 1 prophylaxis option for 0-drug nutritional gaps (e.g., refeeding thiamine)."""
    if "refeeding" not in problem_id:
        return None
    anchor_drug = baseline_drugs[0] if baseline_drugs else None
    src_inn = anchor_drug.inn_en if anchor_drug else "thiamine"
    src_es = anchor_drug.inn_es.split(" (")[0].strip() if anchor_drug else "Esquema nutricional"
    res_mechs = {
        ("hosp:nutrition:refeeding:thiamine_missing", "refeeding_thiamine_prophylaxis"),
        ("*", "refeeding_thiamine_prophylaxis"),
    }
    sim_after = _evaluate_regimen_snapshot(
        baseline_drugs,
        profile,
        biogeog_group,
        lang,
        override_resolved_mechanisms=res_mechs,
        sim_cache=sim_cache,
    )
    base_score = max(1, baseline_sim.counts.total_risk_score)
    red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
    return SimulatedReplacementOption(
        option_id="opt_proph:thiamine_refeeding",
        action_type="add_prophylaxis",
        resolution_rung=1,
        resolution_status="eliminated",
        source_drug_inn_en=src_inn,
        source_drug_es=src_es,
        replacement_drug_inn_en="thiamine",
        replacement_drug_es="Tiamina (Vitamina B1)",
        title_es="Agregar profilaxis con Tiamina (Vitamina B1 · 100–300 mg) antes de iniciar carbohidratos / nutrición",
        suitability_tier="optimal",
        suitability_badge_es="Peldaño 1 · Profilaxis directa ASPEN/NICE",
        risk_reduction_pct=red_pct,
        alerts_before=baseline_sim.counts,
        alerts_after=sim_after.counts,
        resolves_alerts_es=["Riesgo de síndrome de realimentación sin cobertura de Tiamina"],
        remaining_or_new_alerts_es=[],
        mechanism_basis_es="Reposición obligatoria de tiamina (cofactor piruvato deshidrogenasa) para prevenir encefalopatía de Wernicke e hipofosfatemia severa.",
        mbe_guideline_basis_es="ASPEN 2020 Refeeding Syndrome Consensus & NICE CG32: administrar tiamina antes de aportes glucídicos + vigilar K+/PO4/Mg2+.",
        mbe_evidence_grade_es="Guía ASPEN / NICE (Fuerte)",
        support_pillar_tags=["MBE", "Guías", "Mecanismo"],
        patient_state_fit_es="Resuelve directamente la brecha de realimentación sin suspender medicamentos activos.",
        suggested_timing_note_es="Administrar Tiamina 100–300 mg IV/VO previo a aporte glucídico y mantener 3–5 días",
        monitoring_labs_es=["Fósforo (PO4), Potasio (K+) y Magnesio (Mg2+) diarios 72 h", "Vigilar signos neurológicos (Wernicke)"],
        official_sources_es="ASPEN 2020 · NICE CG32 · ESPEN",
    )


def _synthesize_modifiable_state_pause_option(
    drug: NormalizedDrug,
    problem_title_es: str,
    state_label_es: str,
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
) -> SimulatedReplacementOption | None:
    """For modifiable drugs causing a patient-state conflict with no clean swap, offer honest temporary pause + review."""
    tier, _ = _classify_anchor_tier(drug, profile, active_condition_ids)
    if tier != "modifiable":
        return None
    src_inn = drug.inn_en
    src_es = drug.inn_es.split(" (")[0].strip()
    sim_drugs = [d for d in baseline_drugs if d.inn_en != src_inn]
    sim_after = _evaluate_regimen_snapshot(sim_drugs, profile, biogeog_group, lang, sim_cache=sim_cache)
    base_score = max(1, baseline_sim.counts.total_risk_score)
    red_pct = max(0, min(100, round(100 * (baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)))
    if red_pct <= 0:
        return None
    shifts, shift_status, shift_warnings = compute_organ_convergence_diff(baseline_sim.organ_load, sim_after.organ_load)
    return SimulatedReplacementOption(
        option_id=f"opt_pause_state:{src_inn}",
        action_type="pause_temporary",
        resolution_rung=4,
        resolution_status="eliminated",
        organ_shift_status=shift_status,
        organ_shift_warnings_es=shift_warnings,
        organ_shifts=shifts,
        suggested_resume_days=7,
        source_drug_inn_en=src_inn,
        source_drug_es=src_es,
        title_es=f"Pausar o suspender temporalmente {src_es} mientras se estabiliza {state_label_es}",
        suitability_tier="good_with_monitoring",
        suitability_badge_es="Peldaño 4 · Pausa temporal supervisada (7 días)",
        risk_reduction_pct=red_pct,
        alerts_before=baseline_sim.counts,
        alerts_after=sim_after.counts,
        resolves_alerts_es=[problem_title_es],
        remaining_or_new_alerts_es=[],
        mechanism_basis_es=f"Evita agravar {state_label_es} mientras se corrige el trastorno clínico de base.",
        mbe_guideline_basis_es="Conciliación terapéutica hospitalaria y guías geriátricas: pausa temporal con reevaluación clínica y paraclínica en 3–7 días.",
        mbe_evidence_grade_es="Conciliación clínica / Seguridad hospitalaria",
        support_pillar_tags=["MBE", "Guías", "Mecanismo"],
        patient_state_fit_es=f"Elimina el factor contribuyente sobre {state_label_es}; confirmar si requiere reemplazo alternativo tras estabilizar.",
        suggested_timing_note_es=f"Pausa temporal supervisada (revaluar en 7 días tras corregir {state_label_es})",
        monitoring_labs_es=["Electrolitos séricos (K+, Na+, Mg2+) y función renal en 48–72 h", "Control clínico / presión arterial"],
        official_sources_es="FDA SPL · EMA EPAR · AEMPS CIMA",
    )


def _build_conflict_problems(
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    drug_groups: list[AlertDrugOptimizationGroup],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    active_disease_codes: list[str] | None = None,
    excluded_inns: set[str] | None = None,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
    baseline_exposures: dict[str, DrugExposureResult] | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    active_lens_id: ClinicalLensId = "bap_mbe_balanced",
    external_condition_lines: list[ExternalConditionAlternativeLineInput] | None = None,
) -> tuple[list[ConflictProblemItem], dict[str, SimulatedReplacementOption], dict[str, str]]:
    """Build canonical Problem 1..N ledger with explanations, Guideline Dead-End Rescue, Layer-4 Pareto & Criterion-4 Audit Proofs."""
    drug_by_inn = {d.inn_en: d for d in baseline_drugs}
    group_by_inn = {g.drug_inn_en: g for g in drug_groups}
    sev_order = {"critical": 0, "major": 1, "moderate": 2}
    active_dc = list(active_disease_codes or [])
    active_conds: list[ClinicalConditionCode] = list(active_condition_ids or [])
    excl_set = set(excluded_inns or set())
    country_obj = COUNTRIES.get(profile.country_iso2.upper())
    country_lbl = country_obj.name_es if country_obj else profile.country_iso2.upper()
    rescue_budget_left = compute_rescue_budget(len(baseline_drugs))
    exp_base = baseline_exposures if baseline_exposures is not None else compute_coupled_exposures(baseline_drugs, profile)
    base_hyper_members = _build_base_hyper_members(baseline_sim.edges)
    cached_rescue_oids: set[str] = set()

    # 1. Group graph edges by canonical problem_id (merges hyperedge spokes into 1 problem!)
    grouped_edges: dict[str, list[_SimConflictEdge]] = collections.defaultdict(list)
    edge_to_problem_id: dict[str, str] = {}
    for e in baseline_sim.edges:
        pid = e.problem_id or e.edge_id
        grouped_edges[pid].append(e)
        edge_to_problem_id[e.edge_id] = pid

    # Pre-collect all available options by option_id (incl. extended viable universe for 0ms promotion & live verify!)
    option_by_id: dict[str, SimulatedReplacementOption] = {}
    for g in drug_groups:
        for opt in (*g.options, *g.extended_viable_options):
            option_by_id[opt.option_id] = opt

    # Order problem groups deterministically
    def _group_sort_key(item: tuple[str, list[_SimConflictEdge]]) -> tuple[int, int, int, str]:
        _pid, elist = item
        worst_sev = min(sev_order.get(e.severity, 2) for e in elist)
        kind_pri = min(_PROBLEM_KIND_PRIORITY.get(e.edge_kind, 9) for e in elist)
        inns = {inn for e in elist for inn in e.involved_drug_inns}
        touches_anchor = 0 if any(
            (group_by_inn[i].anchor_protection_tier == "protected_anchor") for i in inns if i in group_by_inn
        ) else 1
        return (worst_sev, kind_pri, touches_anchor, elist[0].label_es)

    sorted_groups = sorted(grouped_edges.items(), key=_group_sort_key)

    # Precompute which problem_ids each option resolves (O(1) via sim_cache!)
    problem_edge_map: dict[str, set[str]] = {
        pid: {e.edge_id for e in elist} for pid, elist in sorted_groups
    }
    base_edge_ids = {e.edge_id for e in baseline_sim.edges}
    opt_eval_cache: dict[
        str,
        tuple[
            list[str],
            list[str],
            list[OrganConvergenceShift],
            OrganShiftStatus,
            list[str],
        ],
    ] = {}

    def _eval_opt_problem_impact(
        opt: SimulatedReplacementOption,
    ) -> tuple[list[str], list[str], list[OrganConvergenceShift], OrganShiftStatus, list[str]]:
        if opt.option_id in opt_eval_cache:
            return opt_eval_cache[opt.option_id]
        _, sim_r, _res_eids, _mit, _mon, _rem, _anch, shifts, shift_st, shift_warns = _evaluate_option_combo(
            [opt], baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
        after_eids = {e.edge_id for e in sim_r.edges}
        emergent_edges = [e for e in sim_r.edges if e.edge_id not in base_edge_ids]
        rep_inn = opt.replacement_drug_inn_en

        resolved_pids: list[str] = []
        if opt.suitability_tier != "not_recommended":
            for pid, eids in problem_edge_map.items():
                if not (eids and eids.isdisjoint(after_eids)):
                    continue
                # Guard against same-partner / same-state conflict recreation under the new replacement's name!
                # (e.g., Omeprazole->Pantoprazole deletes ddi:mycophenolate:omeprazole ONLY to create ddi:mycophenolate:pantoprazole!)
                if opt.action_type == "switch_drug" and rep_inn:
                    orig_edges = grouped_edges.get(pid, [])
                    other_partners = {
                        inn for oe in orig_edges for inn in oe.involved_drug_inns if inn != opt.source_drug_inn_en
                    }
                    orig_states = {oe.target_id for oe in orig_edges if oe.target_id.startswith(("state:", "hyper:"))}
                    recreated = False
                    for ne in emergent_edges:
                        if rep_inn not in ne.involved_drug_inns:
                            continue
                        if other_partners and any(p_inn in ne.involved_drug_inns for p_inn in other_partners):
                            recreated = True
                            break
                        if orig_states and ne.target_id in orig_states:
                            recreated = True
                            break
                    if recreated:
                        continue
                resolved_pids.append(pid)

        new_titles = [e.label_es for e in emergent_edges][:3]
        result = (resolved_pids, new_titles, shifts, shift_st, shift_warns)
        opt_eval_cache[opt.option_id] = result
        return result

    # Precompute sibling problem links (problems sharing >=1 drug)
    inns_by_pid: dict[str, list[str]] = {}
    for pid, elist in sorted_groups:
        seen_inns: list[str] = []
        for e in elist:
            for inn in e.involved_drug_inns:
                if inn not in seen_inns:
                    seen_inns.append(inn)
        inns_by_pid[pid] = seen_inns

    problems: list[ConflictProblemItem] = []
    for idx, (pid, elist) in enumerate(sorted_groups, start=1):
        rep_edge = min(elist, key=lambda e: sev_order.get(e.severity, 2))
        inns = inns_by_pid[pid]
        drugs_es = [
            (drug_by_inn[i].inn_es.split(" (")[0].strip() if i in drug_by_inn else i.title())
            for i in inns
        ]
        is_hyper = any(e.is_hyperedge or e.target_id.startswith("hyper:") for e in elist)
        state_edge = next((e for e in elist if e.target_id.startswith("state:")), None)
        state_node_id = state_edge.target_id if state_edge else None
        state_label_es = state_edge.state_node_label_es if state_edge else None

        org_axis = rep_edge.organ_axis or (
            "pgx" if rep_edge.edge_kind == "pgx"
            else ("allergy" if rep_edge.edge_kind == "allergy"
            else ("duplication" if rep_edge.edge_kind == "duplication" else "general"))
        )
        axis_lbl = _AXIS_LABELS_ES.get(org_axis, "Seguridad farmacológica")

        protected_inns = [
            i for i in inns if i in group_by_inn and group_by_inn[i].anchor_protection_tier == "protected_anchor"
        ]
        touches_anchor = bool(protected_inns)
        linked_hub = next(
            (
                g.drug_inn_en
                for g in drug_groups
                if g.drug_inn_en in inns and g.is_conflict_hub
            ),
            None,
        ) or (
            max(
                (i for i in inns if i in group_by_inn),
                key=lambda i: group_by_inn[i].conflict_score,
                default=None,
            )
        )
        siblings = [
            other_pid
            for other_pid, other_inns in inns_by_pid.items()
            if other_pid != pid and set(inns).intersection(other_inns)
        ]

        # Collect candidate SimulatedReplacementOptions relevant to this problem (incl. full viable universe!)
        raw_cands: list[SimulatedReplacementOption] = []
        seen_oids: set[str] = set()
        for inn in inns:
            grp = group_by_inn.get(inn)
            if not grp:
                continue
            for opt in (*grp.options, *grp.extended_viable_options):
                if opt.option_id not in seen_oids:
                    seen_oids.add(opt.option_id)
                    raw_cands.append(opt)

        # Synthesize 0-drug prophylaxis option if applicable
        if not inns:
            proph = _synthesize_prophylaxis_option(
                pid, baseline_drugs, baseline_sim, profile, biogeog_group, lang, sim_cache=sim_cache
            )
            if proph and proph.option_id not in seen_oids:
                seen_oids.add(proph.option_id)
                raw_cands.append(proph)
                option_by_id[proph.option_id] = proph

        # Check if any existing option resolves THIS problem directly; if none & modifiable state conflict, add pause_temporary
        resolving_any = False
        for opt in raw_cands:
            r_pids, _, _, _, _ = _eval_opt_problem_impact(opt)
            if pid in r_pids:
                resolving_any = True
                break

        # Always offer temporary sick-day pause for modifiable single-drug critical/unresolvable state conflicts
        # (so even if swaps are blocked by same-class duplication elsewhere in the regimen, e.g. Empagliflozin in DKA/AKI,
        # the solver has a guideline-concordant pause option!).
        if (not resolving_any or rep_edge.severity == "critical") and len(inns) == 1 and state_label_es and inns[0] in drug_by_inn:
            is_pause_blocked_c, _ = check_hard_disease_contraindication(
                candidate_inn=None,
                action_type="pause_temporary",
                active_condition_ids=active_conds,
                source_inn=inns[0],
            )
            pause_opt = (
                None
                if is_pause_blocked_c
                else _synthesize_modifiable_state_pause_option(
                    drug_by_inn[inns[0]],
                    rep_edge.label_es,
                    state_label_es,
                    baseline_drugs,
                    baseline_sim,
                    profile,
                    biogeog_group,
                    lang,
                    sim_cache=sim_cache,
                    active_condition_ids=active_conds,
                )
            )
            if pause_opt and pause_opt.option_id not in seen_oids:
                seen_oids.add(pause_opt.option_id)
                raw_cands.append(pause_opt)
                option_by_id[pause_opt.option_id] = pause_opt

        # Build ranked ProblemResolutionOption list for this problem
        scored_prob_opts: list[tuple[tuple[int, int, int, int, int, str], ProblemResolutionOption]] = []
        tier_rank = {"optimal": 0, "good_with_monitoring": 1, "partial_improvement": 2, "not_recommended": 3}
        for opt in raw_cands:
            r_pids, new_titles, shifts, shift_st, shift_warns = _eval_opt_problem_impact(opt)
            resolves_this = pid in r_pids
            is_monitor = opt.action_type == "monitor_keep"
            is_protocol_for_this = (
                opt.action_type == "dose_adjust"
                and (
                    (opt.option_id.startswith("opt_adj:") and org_axis in ("renal", "hepatic", "nutritional_route"))
                    or (opt.option_id.startswith("opt_pgx_dose:") and pid.startswith("pgx:"))
                )
                and opt.source_drug_inn_en in inns
            )
            if not (resolves_this or is_monitor or is_protocol_for_this or opt.action_type == "add_prophylaxis"):
                continue

            src_grp = group_by_inn.get(opt.source_drug_inn_en)
            # Confirmed CPIC Nivel A PGx contraindications/alternatives legitimately supersede static anchor protection
            is_confirmed_pgx_action = pid.startswith("pgx:") and (
                opt.option_id.startswith(("opt_pgx_avoid:", "opt_pgx_switch:", "opt_pgx_dose:"))
                or (opt.action_type == "switch_drug" and opt.source_drug_inn_en in inns)
            )
            preserves_anchors = is_confirmed_pgx_action or not (
                src_grp is not None
                and src_grp.anchor_protection_tier == "protected_anchor"
                and opt.action_type in ("switch_drug", "pause_temporary", "deprescribe")
            )
            auto_siblings = [sp for sp in r_pids if sp != pid]
            eff_status: Literal["eliminated", "mitigated_by_protocol", "monitored_anchor"]
            if resolves_this:
                eff_status = "eliminated"
            elif is_protocol_for_this:
                eff_status = "mitigated_by_protocol"
            else:
                eff_status = "monitored_anchor"

            # Use the more conservative organ shift between single-drug sim and combo eval
            final_shift_st = opt.organ_shift_status if _ORGAN_SHIFT_PENALTY.get(opt.organ_shift_status, 0) >= _ORGAN_SHIFT_PENALTY.get(shift_st, 0) else shift_st
            final_shift_warns = opt.organ_shift_warnings_es or shift_warns
            final_shifts = opt.organ_shifts or shifts

            preserves_cov = True
            cov_warn: str | None = None
            if opt.action_type in ("pause_temporary", "deprescribe") and active_dc:
                drugs_wo = [d for d in baseline_drugs if d.inn_en != opt.source_drug_inn_en]
                cov_r = evaluate_pathology_coverage(
                    baseline_drugs,
                    drugs_wo,
                    active_dc,
                    profile,
                    exposures_before=exp_base,
                )
                preserves_cov = cov_r.all_essential_covered
                if cov_r.abandoned_warnings_es:
                    cov_warn = cov_r.abandoned_warnings_es[0]

            prob_opt = _build_canonical_problem_option(
                sim_opt=opt,
                eff_status=eff_status,
                preserves_anchors=preserves_anchors,
                resolves_problem_ids=r_pids,
                auto_siblings=auto_siblings,
                new_titles=new_titles,
                shift_st=final_shift_st,
                shift_warns=list(final_shift_warns),
                shifts=list(final_shifts),
                touches_anchor=touches_anchor,
                organ_axis=rep_edge.organ_axis,
                country_iso2=profile.country_iso2,
                country_lbl=country_lbl,
                preserves_cov=preserves_cov,
                cov_warn=cov_warn,
            )
            disrupt_c = _step_disruption_cost(opt, group_by_inn)
            cov_pen = 0 if preserves_cov else 320
            raas_loss_pen = (
                16
                if (
                    opt.action_type in ("switch_drug", "pause_temporary")
                    and opt.source_drug_inn_en in _RENAL_PROTECTIVE_RAAS_INNS
                    and (opt.replacement_drug_inn_en or "") not in _RENAL_PROTECTIVE_RAAS_INNS
                    and not _is_raas_contraindicated_by_state(profile)
                    and (profile.renal_status != "normal" or "hypertension_hf" in active_dc)
                )
                else 0
            )
            eff_score = (
                opt.alerts_after.total_risk_score
                + _ORGAN_SHIFT_PENALTY.get(final_shift_st, 0)
                + disrupt_c
                + cov_pen
                + raas_loss_pen
                + len(new_titles) * 18
                - len(auto_siblings) * 14
            )
            clean_swap_rank = 0 if (opt.replacement_drug_inn_en in _FIRST_LINE_CLEAN_SWAPS) else 1
            first_line_rank = 0 if ("1.ª" in (opt.mbe_evidence_grade_es or "") or "1ª" in (opt.mbe_evidence_grade_es or "")) else 1
            form_mat_rank = _formulary_maturity_rank(opt.replacement_drug_inn_en or opt.source_drug_inn_en)
            sort_k = (
                0 if (resolves_this and preserves_cov) else (1 if is_protocol_for_this else (2 if resolves_this else 3)),
                0 if preserves_anchors else 1,
                eff_score,
                form_mat_rank,
                opt.resolution_rung,
                tier_rank.get(opt.suitability_tier, 3),
                clean_swap_rank,
                first_line_rank,
                opt.title_es,
            )
            scored_prob_opts.append((sort_k, prob_opt))

        # Layer 4 Multi-Objective Pareto Frontier ranking (v2.33.0: live Pareto non-domination across options!)
        if len(scored_prob_opts) >= 2:
            ep_pen_map = {"E1_DIRECT": 0.0, "E2_MECHANISTIC": 0.4, "E3_EXPLORATORY": 1.2}
            pareto_vecs = [
                ParetoObjectiveVector(
                    option_id=po.option_id,
                    safety_burden=float(sk[2]),
                    coverage_loss=0.0 if po.preserves_pathology_coverage else 10.0,
                    guideline_distance=0.0 if ("1.ª" in (po.mbe_evidence_grade_es or "") or "1ª" in (po.mbe_evidence_grade_es or "")) else (
                        3.0 if po.action_type == "monitor_keep" else (2.0 if po.resolution_rung >= 3 else 1.0)
                    ),
                    epistemic_penalty=ep_pen_map.get(po.epistemic_layer, 0.4),
                )
                for sk, po in scored_prob_opts
            ]
            p_ranks = compute_pareto_front_ranks(pareto_vecs)
            scored_prob_opts.sort(key=lambda pair: (pair[0][0], pair[0][1], p_ranks.get(pair[1].option_id, 9), pair[0][2:]))
        else:
            scored_prob_opts.sort(key=lambda pair: pair[0])

        # Keep top 5 diverse options in primary `final_opts`, retain overflow viable options for `extended_viable_options`,
        # and always keep at least 1 Peldaño 5 monitor_keep fallback!
        final_opts: list[ProblemResolutionOption] = []
        extended_prob_opts: list[ProblemResolutionOption] = []
        monitor_fallback: ProblemResolutionOption | None = None
        for _sk, po in scored_prob_opts:
            if po.action_type == "monitor_keep":
                if monitor_fallback is None:
                    monitor_fallback = po
                continue
            if len(final_opts) < 5:
                final_opts.append(po)
            elif po.suitability_tier != "not_recommended" and len(extended_prob_opts) < 18:
                extended_prob_opts.append(po)
        if monitor_fallback is not None:
            final_opts.append(monitor_fallback)
        elif inns:
            # Ultimate guaranteed Peldaño 5 fallback built through the SINGLE canonical option factory (100% audit_proof!)
            fb_inn = inns[0]
            fb_es = drugs_es[0] if drugs_es else fb_inn.title()
            fb_oid = f"opt_mbe_support:{fb_inn}"
            fb_sim_opt = option_by_id.get(fb_oid)
            if fb_sim_opt is None:
                fb_sim_opt = SimulatedReplacementOption(
                    option_id=fb_oid,
                    action_type="monitor_keep",
                    resolution_rung=5,
                    resolution_status="monitored_anchor",
                    source_drug_inn_en=fb_inn,
                    source_drug_es=fb_es,
                    title_es=f"Mantener {fb_es} con vigilancia clínica y paraclínica dirigida",
                    suitability_tier="good_with_monitoring",
                    suitability_badge_es="Peldaño 5 · Protocolo MBE y Monitoreo",
                    alerts_before=baseline_sim.counts,
                    alerts_after=baseline_sim.counts,
                    mechanism_basis_es=_describe_mechanism(fb_inn),
                    mbe_guideline_basis_es="Conciliación clínica con dosis mínima eficaz y vigilancia estructurada.",
                    support_pillar_tags=["MBE", "Guías"],
                    patient_state_fit_es="Vigilancia dirigida ante restricción del estado clínico actual.",
                    monitoring_labs_es=["Control clínico y paraclínico dirigido"],
                    official_sources_es="FDA SPL · EMA EPAR · AEMPS CIMA · Guías MBE",
                )
                option_by_id[fb_oid] = fb_sim_opt
            final_opts.append(
                _build_canonical_problem_option(
                    sim_opt=fb_sim_opt,
                    eff_status="monitored_anchor",
                    preserves_anchors=True,
                    resolves_problem_ids=[],
                    auto_siblings=[],
                    new_titles=[],
                    shift_st="none",
                    shift_warns=[],
                    shifts=[],
                    touches_anchor=touches_anchor,
                    organ_axis=rep_edge.organ_axis,
                    country_iso2=profile.country_iso2,
                    country_lbl=country_lbl,
                    explicit_rescue_kind="monitoring_protocol",
                )
            )

        # Syndrome-scoped monitoring protocol for multi-drug hyperedges (e.g. QTc Torsades stack):
        # Decoupled from any single modifiable drug so swapping inns[0] NEVER orphans the hyperedge!
        if is_hyper and len(inns) >= 2:
            syn_oid = f"opt_syndrome_monitor:{pid}"
            syn_src = f"__syndrome__:{rep_edge.organ_axis}"
            syn_sim_opt = option_by_id.get(syn_oid)
            if syn_sim_opt is None:
                syn_sim_opt = SimulatedReplacementOption(
                    option_id=syn_oid,
                    action_type="monitor_keep",
                    resolution_rung=5,
                    resolution_status="mitigated_by_protocol",
                    source_drug_inn_en=syn_src,
                    source_drug_es=f"Síndrome ({rep_edge.label_es[:42]})",
                    title_es=f"Protocolo de vigilancia de síndrome: {rep_edge.label_es[:68]}",
                    suitability_tier="good_with_monitoring",
                    suitability_badge_es="Peldaño 5 · Protocolo de Síndrome con Umbrales",
                    alerts_before=baseline_sim.counts,
                    alerts_after=baseline_sim.counts,
                    mechanism_basis_es=rep_edge.explanation_es or rep_edge.label_es,
                    mbe_guideline_basis_es="Vigilancia estructurada multi-fármaco (ECG/QTc, electrolitos y función orgánica según guías vigentes).",
                    support_pillar_tags=["MBE", "Guías"],
                    patient_state_fit_es="Se aplica a todos los fármacos contribuyentes activos en el síndrome sin depender de un único agente.",
                    monitoring_labs_es=["ECG / QTc seriado", "Potasio (K+) y Magnesio (Mg2+) séricos"] if rep_edge.organ_axis == "cardiac_qtc" else ["Control clínico y paraclínico dirigido"],
                    official_sources_es="FDA SPL · EMA EPAR · AHA/ACC · Guías MBE",
                )
                option_by_id[syn_oid] = syn_sim_opt
            if not any(o.option_id == syn_oid for o in final_opts):
                final_opts.append(
                    _build_canonical_problem_option(
                        sim_opt=syn_sim_opt,
                        eff_status="mitigated_by_protocol",
                        preserves_anchors=True,
                        resolves_problem_ids=[],
                        auto_siblings=[],
                        new_titles=[],
                        shift_st="none",
                        shift_warns=[],
                        shifts=[],
                        touches_anchor=touches_anchor,
                        organ_axis=rep_edge.organ_axis,
                        country_iso2=profile.country_iso2,
                        country_lbl=country_lbl,
                        explicit_rescue_kind="monitoring_protocol",
                        explicit_monitoring_role="bridge_monitoring",
                    )
                )

        # Dead-End Guideline Rescue Escalation (v2.33.0 + v2.56.0):
        # - Bare `pause_temporary` NEVER suppresses guideline rescue on ANY conflict (pausing is temporary, not a therapeutic line!).
        # - Always invoke rescue when external Pascal Clínico lines explicitly target an involved drug not yet surfaced in `final_opts`!
        has_clean_non_monitor = any(
            o.action_type not in ("monitor_keep", "pause_temporary")
            and o.preserves_pathology_coverage
            and (pid in o.resolves_problem_ids or o.resolution_status == "mitigated_by_protocol")
            for o in final_opts
        )
        has_unsurfaced_ext_line = False
        if external_condition_lines and inns:
            existing_rep_inns = {o.replacement_drug_inn_en for o in final_opts if o.replacement_drug_inn_en}
            norm_ext_p = normalize_external_condition_lines(
                external_condition_lines, {d.inn_en for d in baseline_drugs}, set(inns)
            )
            for inv_i in inns:
                for ext_c, _ in get_external_candidates_for_source(norm_ext_p, inv_i, {d.inn_en for d in baseline_drugs}):
                    if ext_c not in existing_rep_inns:
                        has_unsurfaced_ext_line = True
                        break
                if has_unsurfaced_ext_line:
                    break
        is_dead_end_rescued = False
        dead_end_reason_code = None
        dead_end_banner_es = None
        target_mech_profile = None
        rescue_thresholds: list[str] = []

        if (not has_clean_non_monitor or has_unsurfaced_ext_line or (bool(excl_set) and len(final_opts) <= 2)) and inns:
            has_severe_renal_r = profile.renal_status == "severe_ckd" or profile.renal_context in ("aki_unstable", "hemodialysis", "peritoneal_dialysis", "crrt")
            has_any_ckd_r = profile.has_known_ckd or profile.renal_context != "none"
            nutr_flags_r = set(profile.nutritional_flags or [])

            def _make_rescue_swap(src_d: NormalizedDrug, cand_inn: str, g_cite: str, title_es: str) -> SimulatedReplacementOption | None:
                cand_entry = DRUG_BY_INN_EN.get(cand_inn)
                if not cand_entry:
                    return None
                occ_dup_r: set[str] = set()
                for bd in baseline_drugs:
                    if bd.inn_en != src_d.inn_en:
                        for dcid, _ in _dup_groups_for_drug(bd.inn_en):
                            occ_dup_r.add(dcid)
                cand_dup_r = {dcid for dcid, _ in _dup_groups_for_drug(cand_inn, (cand_entry.atc_code or "").upper(), cand_entry.inn_es)}
                r_verdict = evaluate_candidate_admissibility(
                    source_inn=src_d.inn_en,
                    candidate_inn=cand_inn,
                    profile=profile,
                    active_inns={bd.inn_en for bd in baseline_drugs},
                    active_condition_ids=active_conds,
                    excluded_inns=excl_set,
                    require_or_equivalence=False,
                    require_local_available=False,
                    check_class_ddi_partners=True,
                    occupied_dup_ids=occ_dup_r,
                    cand_dup_ids=cand_dup_r,
                )
                if not r_verdict.admissible:
                    return None
                cand_nd_r = _make_normalized_drug(cand_inn, lang, base_drug=src_d)
                is_r_contra, raw_r_reason, _ = _get_posology_contra(cand_nd_r, profile, lang)
                if is_r_contra and "farmacogen" not in (raw_r_reason or "").lower():
                    return None
                swapped = [
                    (cand_nd_r if d.inn_en == src_d.inn_en else d)
                    for d in baseline_drugs
                ]
                sim_after = _evaluate_regimen_snapshot(swapped, profile, biogeog_group, lang, sim_cache=sim_cache)
                score_diff = baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score
                base_sc = max(1, baseline_sim.counts.total_risk_score)
                red_pct = max(0, min(100, round(100 * score_diff / base_sc))) if score_diff > 0 else 0
                cand_es = cand_entry.inn_es.split(" (")[0].strip()
                src_es_s = src_d.inn_es.split(" (")[0].strip()
                cand_has_sev = any(
                    cand_inn in e.involved_drug_inns
                    and e.severity in ("critical", "major")
                    and _is_blocking_non_spacing_edge(e, profile)
                    for e in sim_after.edges
                )
                shifts, sh_st, sh_warns = (
                    compute_organ_convergence_diff(baseline_sim.organ_load, sim_after.organ_load)
                    if (baseline_sim.organ_load and sim_after.organ_load)
                    else ([], "none", [])
                )
                ok_r_post, _ = verify_post_simulation_admissibility(
                    counts_before=baseline_sim.counts,
                    counts_after=sim_after.counts,
                    organ_shift_status=sh_st,
                    cand_has_blocking_severe_edge=cand_has_sev,
                )
                if not ok_r_post:
                    return None
                pgx_txt = _describe_pgx_context(src_d.inn_en, cand_inn, profile)
                st_fit, mon_l = _describe_patient_state_fit(cand_inn, profile, sim_after)
                return SimulatedReplacementOption(
                    option_id=f"opt_rescue_swap:{src_d.inn_en}_to_{cand_inn}",
                    action_type="switch_drug",
                    resolution_rung=2,
                    resolution_status="eliminated" if score_diff > 0 else "mitigated_by_protocol",
                    organ_shift_status=sh_st,
                    organ_shift_warnings_es=sh_warns,
                    organ_shifts=shifts,
                    source_drug_inn_en=src_d.inn_en,
                    source_drug_es=src_es_s,
                    replacement_drug_inn_en=cand_inn,
                    replacement_drug_es=cand_es,
                    title_es=title_es,
                    suitability_tier="optimal" if (score_diff > 0 and sh_st == "none") else "good_with_monitoring",
                    suitability_badge_es="Rescate por Guía · Otra línea terapéutica",
                    risk_reduction_pct=red_pct,
                    alerts_before=baseline_sim.counts,
                    alerts_after=sim_after.counts,
                    resolves_alerts_es=[lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys][:4],
                    remaining_or_new_alerts_es=[],
                    mechanism_basis_es=_describe_mechanism(cand_inn),
                    mbe_guideline_basis_es=g_cite,
                    mbe_evidence_grade_es="Rescate por Guía MBE",
                    pgx_basis_es=pgx_txt,
                    support_pillar_tags=_compute_support_pillars(g_cite, pgx_txt, "switch_drug"),
                    patient_state_fit_es=st_fit,
                    local_formulary_note_es=_format_34country_access_badge(cand_inn, profile.country_iso2, country_lbl),
                    suggested_timing_note_es=f"Transición guiada a {cand_es} (confirmar posología en consulta)",
                    monitoring_labs_es=mon_l[:3] or ["Control clínico y paraclínico dirigido"],
                    official_sources_es=f"{g_cite} · FDA SPL · EMA EPAR",
                )

            def _make_rescue_enabler(src_inn_e: str, step: RescueLadderStepSpec, _gid: str) -> SimulatedReplacementOption | None:
                if not step.candidate_inn_en or step.candidate_inn_en not in DRUG_BY_INN_EN:
                    return None
                en_entry = DRUG_BY_INN_EN[step.candidate_inn_en]
                en_es = en_entry.inn_es.split(" (")[0].strip()
                src_es_s = drug_by_inn[src_inn_e].inn_es.split(" (")[0].strip() if src_inn_e in drug_by_inn else src_inn_e
                with_en = [*baseline_drugs, _make_normalized_drug(step.candidate_inn_en, lang)]
                sim_after = _evaluate_regimen_snapshot(
                    with_en,
                    profile,
                    biogeog_group,
                    lang,
                    override_resolved_mechanisms={
                        (src_inn_e, "hyperkalemia_trap"),
                        (src_inn_e, "hyperkalemia"),
                        (step.candidate_inn_en, "spacing"),
                    },
                    sim_cache=sim_cache,
                )
                en_has_sev = any(
                    step.candidate_inn_en in e.involved_drug_inns
                    and e.severity in ("critical", "major")
                    and _is_blocking_non_spacing_edge(e, profile)
                    for e in sim_after.edges
                )
                if en_has_sev:
                    return None
                return SimulatedReplacementOption(
                    option_id=f"opt_enabler:{src_inn_e}:{step.candidate_inn_en}",
                    action_type="add_enabler",
                    resolution_rung=2,
                    resolution_status="mitigated_by_protocol",
                    source_drug_inn_en=src_inn_e,
                    source_drug_es=src_es_s,
                    replacement_drug_inn_en=step.candidate_inn_en,
                    replacement_drug_es=en_es,
                    title_es=step.title_es,
                    suitability_tier="good_with_monitoring",
                    suitability_badge_es="Habilitador MBE · Preserva terapia ancla",
                    risk_reduction_pct=max(0, min(100, round(100 * max(0, baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / max(1, baseline_sim.counts.total_risk_score)))),
                    alerts_before=baseline_sim.counts,
                    alerts_after=sim_after.counts,
                    resolves_alerts_es=[rep_edge.label_es],
                    remaining_or_new_alerts_es=[],
                    mechanism_basis_es=step.mechanism_rationale_es,
                    mbe_guideline_basis_es=step.guideline_citation_es,
                    mbe_evidence_grade_es=step.evidence_grade_es,
                    support_pillar_tags=["MBE", "Guías", "Mecanismo"],
                    patient_state_fit_es=f"Permite mantener {src_es_s} bajo control metabólico/orgánico activo.",
                    local_formulary_note_es=_format_34country_access_badge(step.candidate_inn_en, profile.country_iso2, country_lbl),
                    suggested_timing_note_es=step.timing_note_es,
                    monitoring_labs_es=list(step.monitoring_labs_es),
                    official_sources_es=step.guideline_citation_es,
                )

            def _make_rescue_deprescribe(src_d: NormalizedDrug, step: RescueLadderStepSpec, _gid: str) -> SimulatedReplacementOption | None:
                without_d = [d for d in baseline_drugs if d.inn_en != src_d.inn_en]
                if not without_d:
                    return None
                sim_after = _evaluate_regimen_snapshot(without_d, profile, biogeog_group, lang, sim_cache=sim_cache)
                src_es_s = src_d.inn_es.split(" (")[0].strip()
                pgx_txt = _describe_pgx_context(src_d.inn_en, None, profile, action_type="deprescribe")
                return SimulatedReplacementOption(
                    option_id=f"opt_deprescribe_rescue:{src_d.inn_en}",
                    action_type="deprescribe",
                    resolution_rung=3,
                    resolution_status="eliminated",
                    source_drug_inn_en=src_d.inn_en,
                    source_drug_es=src_es_s,
                    title_es=step.title_es,
                    suitability_tier="optimal",
                    suitability_badge_es="Deprescripción MBE (0 traspaso orgánico)",
                    risk_reduction_pct=max(0, min(100, round(100 * max(0, baseline_sim.counts.total_risk_score - sim_after.counts.total_risk_score) / max(1, baseline_sim.counts.total_risk_score)))),
                    alerts_before=baseline_sim.counts,
                    alerts_after=sim_after.counts,
                    resolves_alerts_es=[lbl for k, lbl in baseline_sim.all_alert_keys.items() if k not in sim_after.all_alert_keys][:4],
                    remaining_or_new_alerts_es=[],
                    mechanism_basis_es=step.mechanism_rationale_es,
                    mbe_guideline_basis_es=step.guideline_citation_es,
                    mbe_evidence_grade_es=step.evidence_grade_es,
                    pgx_basis_es=pgx_txt,
                    support_pillar_tags=_compute_support_pillars(step.guideline_citation_es, pgx_txt, "deprescribe"),
                    patient_state_fit_es="Elimina redundancia farmacológica y descarga vías metabólicas/pH.",
                    local_formulary_note_es=f"Sin costo adicional · {get_country_formulary_short(profile.country_iso2, country_lbl)}",
                    monitoring_labs_es=list(step.monitoring_labs_es),
                    official_sources_es=step.guideline_citation_es,
                )

            def _make_rescue_formulation(src_d: NormalizedDrug, step: RescueLadderStepSpec, _gid: str) -> SimulatedReplacementOption | None:
                src_es_s = src_d.inn_es.split(" (")[0].strip()
                return SimulatedReplacementOption(
                    option_id=f"opt_form_rescue:{src_d.inn_en}:ec_mps",
                    action_type="formulation_switch",
                    resolution_rung=2,
                    resolution_status="eliminated",
                    source_drug_inn_en=src_d.inn_en,
                    source_drug_es=src_es_s,
                    title_es=step.title_es,
                    suitability_tier="optimal",
                    suitability_badge_es="Ajuste de formulación (EC-MPS)",
                    risk_reduction_pct=25,
                    alerts_before=baseline_sim.counts,
                    alerts_after=baseline_sim.counts,
                    resolves_alerts_es=[rep_edge.label_es],
                    remaining_or_new_alerts_es=[],
                    mechanism_basis_es=step.mechanism_rationale_es,
                    mbe_guideline_basis_es=step.guideline_citation_es,
                    mbe_evidence_grade_es=step.evidence_grade_es,
                    support_pillar_tags=["MBE", "Guías", "Mecanismo"],
                    patient_state_fit_es="Preserva el inmunosupresor ancla y su protección gástrica sin caída de AUC.",
                    local_formulary_note_es=_format_34country_access_badge(src_d.inn_en, profile.country_iso2, country_lbl),
                    monitoring_labs_es=list(step.monitoring_labs_es),
                    official_sources_es=step.guideline_citation_es,
                )

            rescue_out = run_dead_end_rescue(
                problem_id=pid,
                problem_title_es=f"{rep_edge.label_es} {rep_edge.mechanism_es or ''}",
                involved_inns=inns,
                touches_anchor=touches_anchor,
                has_patient_state_constraint=bool(state_node_id),
                baseline_drugs=baseline_drugs,
                baseline_sim=baseline_sim,
                group_by_inn=group_by_inn,
                profile=profile,
                active_disease_codes=active_dc,
                disease_to_gids=_DISEASE_TO_GUIDELINE_IDS,
                excluded_candidate_inns=excl_set,
                country_iso2=profile.country_iso2,
                country_name_es=country_lbl,
                budget_remaining=rescue_budget_left,
                eval_opt_fn=_eval_opt_problem_impact,
                make_swap_opt_fn=_make_rescue_swap,
                make_enabler_opt_fn=_make_rescue_enabler,
                make_deprescribe_opt_fn=_make_rescue_deprescribe,
                make_formulation_opt_fn=_make_rescue_formulation,
                existing_option_ids={o.option_id for o in final_opts},
                baseline_exposures=exp_base,
                cached_rescue_oids=cached_rescue_oids,
                local_access_badge_fn=lambda i_inn: _format_34country_access_badge(i_inn, profile.country_iso2, country_lbl),
                active_condition_ids=active_conds,
                organ_axis=rep_edge.organ_axis,
                external_condition_lines=external_condition_lines,
            )
            rescue_budget_left = max(0, rescue_budget_left - rescue_out.evaluations_used)
            rescue_thresholds = list(rescue_out.monitoring_thresholds_es)
            target_mech_profile = rescue_out.target_mechanistic_profile
            if rescue_out.rescued_options or rescue_out.target_mechanistic_profile:
                is_dead_end_rescued = True
                dead_end_reason_code = rescue_out.dead_end_reason_code
                dead_end_banner_es = rescue_out.dead_end_banner_es
                for s_opt in rescue_out.new_sim_options:
                    option_by_id[s_opt.option_id] = s_opt
                non_mon_existing = [o for o in final_opts if o.action_type != "monitor_keep"]
                mon_existing = [o for o in final_opts if o.action_type == "monitor_keep"]
                for mo in mon_existing:
                    if rescue_thresholds:
                        merged_th = list(dict.fromkeys([*rescue_thresholds, *(mo.monitoring_thresholds_es or [])]))
                        mo.monitoring_thresholds_es = merged_th[:4]
                # Keep rescued options ahead of plain pause_temporary on RAAS/anchor conflicts while always retaining monitor/syndrome fallbacks
                final_opts = [*rescue_out.rescued_options, *non_mon_existing, *mon_existing][:7]

        # 5-Lens BAP-Rx Evidence Pyramid + 6D Pareto + Minimax Regret across primary + extended universe (v2.50.0)
        dedup_pool: list[ProblemResolutionOption] = []
        seen_pool_oids: set[str] = set()
        for po in (*final_opts, *extended_prob_opts):
            if po.option_id not in seen_pool_oids:
                seen_pool_oids.add(po.option_id)
                dedup_pool.append(po)

        alerts_after_map = {
            po.option_id: option_by_id[po.option_id].alerts_after
            for po in dedup_pool
            if po.option_id in option_by_id
        }
        ranked_pool, dec_geom, lens_summary_es, lens_winners_map = annotate_and_crown_problem_options_multilens(
            dedup_pool,
            target_problem_id=pid,
            problem_severity=rep_edge.severity,
            preserve_top_rescued=is_dead_end_rescued,
            active_lens_id=active_lens_id,
            is_older=profile.age_band in ("65-79", "80+"),
            alerts_before=baseline_sim.counts,
            alerts_after_by_oid=alerts_after_map,
        )

        # WG-5 slice preservation: keep active winner + MBE standard reference + top viable non-monitors + monitor fallback in primary `final_opts`
        primary_non_mon: list[ProblemResolutionOption] = []
        primary_mon: list[ProblemResolutionOption] = []
        overflow_opts: list[ProblemResolutionOption] = []
        pinned_oids = {
            o.option_id
            for o in ranked_pool
            if o.is_bap_recommended or o.is_mbe_standard_reference
        }
        for po in ranked_pool:
            if po.action_type == "monitor_keep":
                if len(primary_mon) < 2:
                    primary_mon.append(po)
                else:
                    overflow_opts.append(po)
            elif po.option_id in pinned_oids or len(primary_non_mon) < 5:
                primary_non_mon.append(po)
            else:
                overflow_opts.append(po)
        final_opts = [*primary_non_mon, *primary_mon]
        extended_prob_opts = overflow_opts[:18]

        # Attach explicit 4-dimension clinical risk breakdown (D1-D4) + automatic PK Transition Guard onto every option
        bg_inns_all = [d.inn_en for d in baseline_drugs]
        for po in (*final_opts, *extended_prob_opts):
            sim_ref = option_by_id.get(po.option_id)
            po.risk_profile_delta = build_clinical_risk_profile_delta(
                alerts_before=sim_ref.alerts_before if sim_ref else baseline_sim.counts,
                alerts_after=sim_ref.alerts_after if sim_ref else baseline_sim.counts,
                organ_shift_status=po.organ_shift_status,
                organ_shifts=po.organ_shifts,
                preserves_pathology_coverage=po.preserves_pathology_coverage,
                preserves_protected_anchors=po.preserves_protected_anchors,
                action_type=po.action_type,
                resolution_status=po.resolution_status,
                resolves_target=pid in (po.resolves_problem_ids or []),
                cascade_count=len(po.auto_resolves_sibling_problem_ids or []),
            )
            po.transition_pk_protocol = build_transition_pk_protocol(
                action_type=po.action_type,
                source_inn=po.source_drug_inn_en,
                replacement_inn=po.replacement_drug_inn_en,
                background_inns=[i for i in bg_inns_all if i != po.source_drug_inn_en],
                profile=profile,
            )

        # Honest 6-State Resolvability Classification (v2.32.0: NEVER calls non-anchor dead-ends "fármaco ancla"!)
        top_opt = final_opts[0] if final_opts else None
        if top_opt and pid in top_opt.resolves_problem_ids:
            if is_dead_end_rescued and top_opt.rescue_kind in ("guideline_escalation", "add_enabler", "deprescribe", "formulation_switch"):
                resolv: Literal[
                    "resolvable_modifiable",
                    "resolvable_non_swap_preferred",
                    "resolvable_specialist_caution",
                    "irreducible_anchor_monitoring",
                    "guideline_rescue_recommended",
                    "monitoring_alternatives_exhausted",
                ] = "guideline_rescue_recommended"
                resolv_note = "Rescate por guía clínica activado: las opciones de la misma clase estaban agotadas o bloqueadas; se proponen alternativas de otra línea o habilitador."
            elif top_opt.action_type in ("formulation_switch", "schedule_space", "dose_adjust", "add_prophylaxis", "add_enabler"):
                resolv = "resolvable_non_swap_preferred"
                resolv_note = "Resoluble sin cambiar principio activo (ajuste de formulación, horario, dosis, habilitador o profilaxis)."
            elif top_opt.source_drug_inn_en in group_by_inn and group_by_inn[top_opt.source_drug_inn_en].anchor_protection_tier == "caution_specialist":
                resolv = "resolvable_specialist_caution"
                resolv_note = "Resoluble ajustando un fármaco supervisado (confirmar con especialista tratante)."
            elif not top_opt.preserves_protected_anchors:
                resolv = "irreducible_anchor_monitoring"
                resolv_note = "Involucra un fármaco ancla protegido: priorizar vigilancia clínica y paraclínica dirigida antes de cambiarlo."
            else:
                resolv = "resolvable_modifiable"
                resolv_note = (
                    "Resoluble modificando el fármaco acompañante sin tocar el fármaco ancla."
                    if touches_anchor
                    else "Resoluble directamente mediante reemplazo o ajuste seguro en fármaco modificable."
                )
        elif top_opt and top_opt.resolution_status == "mitigated_by_protocol":
            if is_dead_end_rescued and top_opt.rescue_kind in ("add_enabler", "guideline_escalation"):
                resolv = "guideline_rescue_recommended"
                resolv_note = "Rescate por guía clínica activado: habilitador terapéutico o línea alternativa con monitoreo estructurado para preservar la cobertura."
            else:
                resolv = "resolvable_non_swap_preferred"
                resolv_note = "Mitigable mediante protocolo de dosificación, formulación o separación de vía/horario."
        elif touches_anchor:
            resolv = "irreducible_anchor_monitoring"
            resolv_note = (
                "Conflicto irreducible en fármaco ancla protegido frente al estado actual del paciente: no se fuerza sustitución; "
                "se documenta protocolo de monitoreo y vigilancia dirigida con umbrales."
            )
        else:
            resolv = "monitoring_alternatives_exhausted"
            resolv_note = (
                "Alternativas directas agotadas o restringidas por el estado clínico o disponibilidad actual (no es un fármaco ancla): "
                "valorar escalada con especialista, perfil mecanístico objetivo y vigilancia clínica con umbrales."
            )

        explanation = (rep_edge.explanation_es or "").strip()
        if not explanation:
            mech_clean = (rep_edge.mechanism_es or "Interacción clínica").replace("_", " ").strip()
            names_joined = " + ".join(drugs_es) if drugs_es else "Esquema actual"
            if state_label_es:
                explanation = f"{names_joined} interactúa con el estado activo ({state_label_es}) por {mech_clean}."
            else:
                explanation = f"Conflicto entre {names_joined} mediado por {mech_clean}."

        problems.append(
            ConflictProblemItem(
                problem_id=pid,
                problem_number=idx,
                edge_kind=rep_edge.edge_kind,
                severity=rep_edge.severity,  # type: ignore[arg-type]
                affected_organ_axis=org_axis,
                affected_axis_label_es=axis_lbl,
                is_hyperedge=is_hyper,
                graph_edge_ids=[e.edge_id for e in elist],
                involved_drug_inns_en=inns,
                involved_drugs_es=drugs_es,
                patient_state_node_id=state_node_id,
                patient_state_label_es=state_label_es,
                title_es=rep_edge.label_es,
                mechanism_short_es=(rep_edge.mechanism_es or "Interacción farmacológica").replace("_", " ").strip(),
                clinical_explanation_es=explanation,
                touches_protected_anchor=touches_anchor,
                protected_anchor_inns_en=protected_inns,
                resolvability=resolv,
                resolvability_note_es=resolv_note,
                is_dead_end_rescued=is_dead_end_rescued,
                dead_end_reason_code=dead_end_reason_code,
                dead_end_banner_es=dead_end_banner_es,
                target_mechanistic_profile=target_mech_profile,
                linked_hub_drug_inn_en=linked_hub,
                sibling_problem_ids=siblings,
                recommended_option_id=top_opt.option_id if top_opt else None,
                options=final_opts,
                extended_viable_options=extended_prob_opts,
                total_viable_count=len(final_opts) + len(extended_prob_opts),
                active_lens_id=active_lens_id,
                decision_geometry=dec_geom,
                lens_consensus_summary_es=lens_summary_es,
                lens_winners_by_id=lens_winners_map,
            )
        )

    return problems, option_by_id, edge_to_problem_id


def _build_graph_explanation(
    problems: list[ConflictProblemItem],
    drug_groups: list[AlertDrugOptimizationGroup],
    organ_load: OrganLoadProfile | None,
) -> GraphExplanationBlock:
    """Build structured Step-1 narrative explaining what collides and how to read the Conflict Graph."""
    n_prob = len(problems)
    n_drugs = len(drug_groups)
    hubs = [g for g in drug_groups if g.is_conflict_hub]
    anchors = [g for g in drug_groups if g.anchor_protection_tier == "protected_anchor"]
    state_probs = [p for p in problems if p.patient_state_node_id]
    hyper_probs = [p for p in problems if p.is_hyperedge]
    ddi_probs = [p for p in problems if not p.patient_state_node_id and not p.is_hyperedge]

    headline_parts = [f"{n_prob} problema(s) activo(s) en {n_drugs} fármaco(s)"]
    if hubs:
        headline_parts.append(f"{len(hubs)} hub prioritario")
    if anchors:
        headline_parts.append(f"{len(anchors)} ancla(s) protegida(s)")
    headline = " · ".join(headline_parts)

    topo_bits: list[str] = []
    if ddi_probs:
        topo_bits.append(f"{len(ddi_probs)} interacción(es) entre medicamentos")
    if state_probs:
        topo_bits.append(f"{len(state_probs)} choque(s) con el estado clínico actual")
    if hyper_probs:
        topo_bits.append(f"{len(hyper_probs)} síndrome(s) multifactorial(es) de ≥2–3 fármacos")
    irred_count = sum(1 for p in problems if p.resolvability == "irreducible_anchor_monitoring")
    resolv_count = n_prob - irred_count
    topology_summary = (
        f"El grafo integra {', '.join(topo_bits) or 'conflictos activos'}. "
        f"{resolv_count} problema(s) admiten resolución directa mediante ajuste o sustitución segura"
        + (f" y {irred_count} requiere(n) protocolo de vigilancia sobre fármaco ancla." if irred_count else ".")
    )

    hub_expl: str | None = None
    if hubs:
        h0 = hubs[0]
        h_probs = [p for p in problems if h0.drug_inn_en in p.involved_drug_inns_en]
        hub_expl = (
            f"Nodo hub prioritario — {h0.drug_inn_es}: concentra {len(h_probs)} problema(s) simultáneos. "
            f"Resolver primero este nodo suele limpiar varias aristas en cascada con una sola intervención."
        )

    anchor_expl: str | None = None
    if anchors:
        details: list[str] = []
        for a in anchors[:4]:
            tag = (
                "Ancla médico + Pascal"
                if a.anchor_source == "both"
                else ("Ancla médico" if a.anchor_source == "clinician_locked" else "Ancla Pascal")
            )
            cit = f" [{a.anchor_evidence_citation_es}]" if a.anchor_evidence_citation_es else ""
            details.append(f"{a.drug_inn_es} ({tag}{cit})")
        anchor_expl = (
            f"Fármaco(s) ancla protegido(s): {'; '.join(details)}. "
            "El motor preserva estas terapias y prioriza resolver los conflictos modificando los medicamentos acompañantes o con vigilancia dirigida."
        )

    organ_guard: str | None = None
    if organ_load:
        vuln_organs = [o for o in organ_load.organs if o.profile_vulnerability_active or o.band == "atencion"]
        if vuln_organs:
            v_labels = ", ".join(
                f"{o.label_clinical_es} ({o.vulnerability_label_es or o.band_label_clinical_es})"
                for o in vuln_organs[:3]
            )
            organ_guard = (
                f"Guardrail orgánico activo en {v_labels}: el simulador penaliza y advierte cualquier sustituto "
                f"que desplace depuración o toxicidad hacia estos órganos vulnerables."
            )

    highlights: list[GraphExplanationHighlight] = []
    for h in hubs[:2]:
        linked_cnt = sum(1 for p in problems if h.drug_inn_en in p.involved_drug_inns_en)
        highlights.append(
            GraphExplanationHighlight(
                highlight_kind="hub_leverage",
                node_id=f"drug:{h.drug_inn_en}",
                label_es=f"Hub: {h.drug_inn_es}",
                linked_problem_count=linked_cnt,
                explanation_es=f"Participa en {linked_cnt} problema(s); actuar aquí maximiza limpieza del esquema.",
            )
        )
    for a in anchors[:2]:
        linked_cnt = sum(1 for p in problems if a.drug_inn_en in p.involved_drug_inns_en)
        highlights.append(
            GraphExplanationHighlight(
                highlight_kind="protected_anchor",
                node_id=f"drug:{a.drug_inn_en}",
                label_es=f"Ancla protegida: {a.drug_inn_es}",
                linked_problem_count=linked_cnt,
                explanation_es=a.anchor_protection_note_es or "Terapia crítica protegida frente a sustituciones casuales.",
            )
        )
    for hp in hyper_probs[:1]:
        highlights.append(
            GraphExplanationHighlight(
                highlight_kind="syndrome_hyperedge",
                node_id=hp.graph_edge_ids[0] if hp.graph_edge_ids else hp.problem_id,
                label_es=hp.title_es,
                linked_problem_count=len(hp.involved_drug_inns_en),
                explanation_es=f"Efecto aditivo entre {', '.join(hp.involved_drugs_es)}; retirar o sustituir 1 componente rompe el síndrome.",
            )
        )

    return GraphExplanationBlock(
        headline_es=headline,
        topology_summary_es=topology_summary,
        hub_leverage_explanation_es=hub_expl,
        anchor_protection_explanation_es=anchor_expl,
        organ_vulnerability_guardrail_es=organ_guard,
        highlights=highlights[:5],
    )


def _find_clash_repair_option(
    target_problem: ConflictProblemItem,
    current_selected_map: dict[str, str],
    option_by_id: dict[str, SimulatedReplacementOption],
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    group_by_inn: dict[str, AlertDrugOptimizationGroup],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
) -> ProblemResolutionOption | None:
    """Search alternative options of target_problem to find a 1-click auto-repair eliminating a cross-clash."""
    cur_oid = current_selected_map.get(target_problem.problem_id)
    base_eids = {e.edge_id for e in baseline_sim.edges}
    other_opts: list[SimulatedReplacementOption] = []
    seen_other: set[str] = set()
    for pid, oid in current_selected_map.items():
        if pid == target_problem.problem_id or not oid or oid in seen_other:
            continue
        if oid in option_by_id:
            seen_other.add(oid)
            other_opts.append(option_by_id[oid])

    other_reps = {o.replacement_drug_inn_en for o in other_opts if o.replacement_drug_inn_en}
    other_rep_dup_classes: set[str] = set()
    for r_inn in other_reps:
        for cid, _clbl in _dup_groups_for_drug(r_inn):
            other_rep_dup_classes.add(cid)
    other_srcs = {o.source_drug_inn_en for o in other_opts if o.action_type in ("switch_drug", "pause_temporary")}
    other_kept_srcs = {o.source_drug_inn_en for o in other_opts if o.action_type in ("monitor_keep", "dose_adjust")}

    # Baseline emergent clash count for current selection so multi-clash repairs succeed incrementally!
    base_hyper_members = _build_base_hyper_members(baseline_sim.edges)
    cur_opts = [*other_opts, option_by_id[cur_oid]] if (cur_oid and cur_oid in option_by_id) else list(other_opts)
    _, cur_sim, _, _, _, _, _, _, cur_shift_st, _ = _evaluate_option_combo(
        cur_opts, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
    )
    cur_emergent_count = sum(
        1 for e in cur_sim.edges if _is_truly_emergent_blocking_edge(e, base_eids, base_hyper_members, profile)
    )

    best_partial: tuple[int, ProblemResolutionOption] | None = None
    for alt in target_problem.options:
        if alt.option_id == cur_oid or alt.option_id not in option_by_id:
            continue
        alt_sim = option_by_id[alt.option_id]
        if alt_sim.suitability_tier == "not_recommended":
            continue
        if alt_sim.replacement_drug_inn_en:
            if alt_sim.replacement_drug_inn_en in other_reps:
                continue
            alt_dup_cids = {cid for cid, _clbl in _dup_groups_for_drug(alt_sim.replacement_drug_inn_en)}
            if alt_dup_cids & other_rep_dup_classes:
                continue
        if alt_sim.action_type in ("switch_drug", "pause_temporary", "deprescribe") and (
            alt_sim.source_drug_inn_en in other_srcs or alt_sim.source_drug_inn_en in other_kept_srcs
        ):
            continue
        if alt_sim.action_type == "monitor_keep" and alt_sim.source_drug_inn_en in other_srcs:
            continue
        trial_opts = [*other_opts, alt_sim]
        _, t_sim, _, _, _, _, _, _, t_shift_st, _ = _evaluate_option_combo(
            trial_opts, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
        emergent_crit_maj = [
            e for e in t_sim.edges if _is_truly_emergent_blocking_edge(e, base_eids, base_hyper_members, profile)
        ]
        alt_rep = alt_sim.replacement_drug_inn_en
        alt_self_clashes = bool(
            alt_rep and any(alt_rep in e.involved_drug_inns or e.edge_id == f"organ_contra:{alt_rep}" for e in emergent_crit_maj)
        )
        if not emergent_crit_maj and t_shift_st != "avoid_vulnerable_organ":
            return alt
        # Multi-clash incremental repair: accept any clean alternative that strictly reduces emergent clashes
        # (or resolves organ-stack shift) WITHOUT introducing a clash on itself!
        if (
            not alt_self_clashes
            and (
                len(emergent_crit_maj) < cur_emergent_count
                or (cur_shift_st == "avoid_vulnerable_organ" and t_shift_st != "avoid_vulnerable_organ" and len(emergent_crit_maj) <= cur_emergent_count)
            )
        ):
            rank_score = len(emergent_crit_maj) * 100 + _ORGAN_SHIFT_PENALTY.get(t_shift_st, 0) + alt.resolution_rung
            if best_partial is None or rank_score < best_partial[0]:
                best_partial = (rank_score, alt)
    return best_partial[1] if best_partial is not None else None


def _verify_selection_bundle(
    bundle_id: str,
    selected_map: dict[str, str],
    problems: list[ConflictProblemItem],
    option_by_id: dict[str, SimulatedReplacementOption],
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    group_by_inn: dict[str, AlertDrugOptimizationGroup],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    is_custom: bool,
    active_disease_codes: list[str] | None = None,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
    baseline_exposures: dict[str, DrugExposureResult] | None = None,
    active_lens_id: ClinicalLensId = "bap_mbe_balanced",
) -> FullResolutionBundle:
    """Verify ANY full or partial problem-by-problem selection end-to-end with clash detection, pathology coverage & 100% ledger."""
    problem_by_id = {p.problem_id: p for p in problems}
    # Merge ProblemResolutionOptions across all problems WITHOUT last-write-wins threshold loss (v2.33.0)!
    prob_opt_by_id: dict[str, ProblemResolutionOption] = {}
    merged_thresholds_by_oid: dict[str, list[str]] = collections.defaultdict(list)
    for p in problems:
        for o in (*p.options, *p.extended_viable_options):
            for th in (o.monitoring_thresholds_es or []):
                if th not in merged_thresholds_by_oid[o.option_id]:
                    merged_thresholds_by_oid[o.option_id].append(th)
            existing_po = prob_opt_by_id.get(o.option_id)
            if existing_po is None or len(o.monitoring_thresholds_es or []) > len(existing_po.monitoring_thresholds_es or []):
                prob_opt_by_id[o.option_id] = o
    for oid, po in list(prob_opt_by_id.items()):
        merged_th = merged_thresholds_by_oid.get(oid, [])
        if merged_th and list(po.monitoring_thresholds_es or []) != merged_th:
            prob_opt_by_id[oid] = po.model_copy(update={"monitoring_thresholds_es": list(merged_th[:6])})
    base_eids = {e.edge_id for e in baseline_sim.edges}
    base_hyper_members = _build_base_hyper_members(baseline_sim.edges)

    # 1. Resolve unique chosen steps + detect same-source conflicting actions & exact/same-class collisions
    clashes: list[CrossCandidateClash] = []
    chosen_opts: list[SimulatedReplacementOption] = []
    seen_oids: set[str] = set()
    oid_to_pids: dict[str, list[str]] = collections.defaultdict(list)
    source_actions: dict[str, list[tuple[str, SimulatedReplacementOption]]] = collections.defaultdict(list)
    rep_targets: dict[str, list[tuple[str, SimulatedReplacementOption]]] = collections.defaultdict(list)
    rep_dup_groups: dict[str, tuple[str, list[tuple[str, SimulatedReplacementOption]]]] = {}

    for pid, oid in selected_map.items():
        if not oid or pid not in problem_by_id or oid not in option_by_id:
            continue
        opt = option_by_id[oid]
        oid_to_pids[oid].append(pid)
        if oid not in seen_oids:
            seen_oids.add(oid)
            chosen_opts.append(opt)
            if opt.action_type in ("switch_drug", "pause_temporary", "deprescribe"):
                source_actions[opt.source_drug_inn_en].append((pid, opt))
            if opt.action_type in ("switch_drug", "add_enabler", "add_prophylaxis") and opt.replacement_drug_inn_en:
                rep_targets[opt.replacement_drug_inn_en].append((pid, opt))
                entry = DRUG_BY_INN_EN.get(opt.replacement_drug_inn_en)
                for cid, clbl in _dup_groups_for_drug(
                    opt.replacement_drug_inn_en,
                    entry.atc_code if entry else None,
                    entry.inn_es if entry else None,
                ):
                    _, bucket_items = rep_dup_groups.setdefault(cid, (clbl, []))
                    bucket_items.append((pid, opt))

    # 1a. Same-source conflicting actions (e.g., swapping Drug X to Y in P1 and to Z or pausing X in P2)
    for src_inn, items in source_actions.items():
        if len(items) >= 2:
            src_es = items[0][1].source_drug_es
            pids = [p for p, _ in items]
            oids = [o.option_id for _, o in items]
            rep_prob = problem_by_id[pids[-1]]
            repair = _find_clash_repair_option(
                rep_prob, selected_map, option_by_id, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
            )
            clashes.append(
                CrossCandidateClash(
                    clash_id=f"clash:same_source:{src_inn}",
                    severity="critical",
                    clash_kind="same_source_drug_conflicting_actions",
                    source_problem_ids=pids,
                    clashing_option_ids=oids,
                    involved_drugs_es=[src_es],
                    title_es=f"Acciones contradictorias sobre {src_es}",
                    explanation_es=(
                        f"Seleccionaste dos conductas incompatibles sobre {src_es} en distintos problemas "
                        f"({'; '.join(o.title_es for _, o in items[:2])}). Elige una única acción para {src_es}."
                    ),
                    suggested_repair_problem_id=rep_prob.problem_id if repair else None,
                    suggested_repair_option_ids=[repair.option_id] if repair else [],
                    suggested_repair_summary_es=f"Cambiar Problema {rep_prob.problem_number} a: {repair.title_es}" if repair else None,
                )
            )

    # 1b. Exact replacement duplication or same ATC-4 therapeutic duplication between two replacements
    for rep_inn, items in rep_targets.items():
        if len(items) >= 2:
            rep_es = items[0][1].replacement_drug_es or rep_inn.title()
            pids = [p for p, _ in items]
            oids = [o.option_id for _, o in items]
            rep_prob = problem_by_id[pids[-1]]
            repair = _find_clash_repair_option(
                rep_prob, selected_map, option_by_id, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
            )
            clashes.append(
                CrossCandidateClash(
                    clash_id=f"clash:dup_target:{rep_inn}",
                    severity="major",
                    clash_kind="same_class_or_exact_duplication",
                    source_problem_ids=pids,
                    clashing_option_ids=oids,
                    involved_drugs_es=[rep_es],
                    title_es=f"Duplicidad entre reemplazos elegidos ({rep_es})",
                    explanation_es=f"Dos reemplazos distintos introducen el mismo principio activo ({rep_es}).",
                    suggested_repair_problem_id=rep_prob.problem_id if repair else None,
                    suggested_repair_option_ids=[repair.option_id] if repair else [],
                    suggested_repair_summary_es=f"Cambiar Problema {rep_prob.problem_number} a: {repair.title_es}" if repair else None,
                )
            )
    for cid, (fam_lbl, items) in rep_dup_groups.items():
        distinct_reps = {o.replacement_drug_inn_en for _, o in items if o.replacement_drug_inn_en}
        if len(distinct_reps) >= 2:
            pids = [p for p, _ in items]
            oids = [o.option_id for _, o in items]
            rep_prob = problem_by_id[pids[-1]]
            repair = _find_clash_repair_option(
                rep_prob, selected_map, option_by_id, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
            )
            clashes.append(
                CrossCandidateClash(
                    clash_id=f"clash:same_class:{cid}",
                    severity="major",
                    clash_kind="same_class_or_exact_duplication",
                    source_problem_ids=pids,
                    clashing_option_ids=oids,
                    involved_drugs_es=[o.replacement_drug_es or "" for _, o in items],
                    title_es=f"Duplicidad de clase terapéutica entre sustitutos ({fam_lbl})",
                    explanation_es=(
                        f"Los sustitutos elegidos ({', '.join(o.replacement_drug_es or '' for _, o in items)}) "
                        f"pertenecen a la misma clase terapéutica ({fam_lbl})."
                    ),
                    suggested_repair_problem_id=rep_prob.problem_id if repair else None,
                    suggested_repair_option_ids=[repair.option_id] if repair else [],
                    suggested_repair_summary_es=f"Cambiar Problema {rep_prob.problem_number} a: {repair.title_es}" if repair else None,
                )
            )

    # 2. Drop superseded monitor_keep/dose_adjust on drugs already switched, paused, or deprescribed
    # (NEVER purge syndrome-scoped monitoring protocols `__syndrome__:*`!)
    if not is_custom:
        active_replaced_or_paused = {
            o.source_drug_inn_en for o in chosen_opts if o.action_type in ("switch_drug", "pause_temporary", "deprescribe")
        }
        if active_replaced_or_paused:
            chosen_opts = [
                o
                for o in chosen_opts
                if not (
                    o.action_type in ("monitor_keep", "dose_adjust")
                    and not o.source_drug_inn_en.startswith("__syndrome__:")
                    and o.source_drug_inn_en in active_replaced_or_paused
                )
            ]

    # 2b. 1-Minimal Pruning (auto-prune for default bundle; emit RedundantSelectionHint for custom clinician selection!)
    pruned_count = 0
    redundant_hints: list[RedundantSelectionHint] = []
    if not is_custom and len(chosen_opts) > 1:
        chosen_opts, pruned_count = _prune_redundant_steps(
            chosen_opts, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
    elif is_custom and len(chosen_opts) > 1:
        pruned_list, _ = _prune_redundant_steps(
            chosen_opts, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
        )
        kept_oids = {o.option_id for o in pruned_list}
        for o in chosen_opts:
            if o.option_id not in kept_oids and o.action_type != "monitor_keep":
                pids = oid_to_pids.get(o.option_id, [])
                if pids:
                    keeper = next((k for k in pruned_list if k.option_id != o.option_id), None)
                    redundant_hints.append(
                        RedundantSelectionHint(
                            redundant_option_id=o.option_id,
                            problem_id=pids[0],
                            covered_by_option_id=keeper.option_id if keeper else "",
                            message_es=(
                                f"«{o.title_es}» resulta redundante porque las demás selecciones ya resuelven ese conflicto."
                            ),
                        )
                    )

    # 3. Simulate FULL combined regimen end-to-end
    (
        final_drugs,
        after_sim,
        resolved_eids,
        mitigated_eids,
        monitored_eids,
        remaining_eids,
        anchors_ok,
        organ_shifts,
        shift_status,
        shift_warnings,
    ) = _evaluate_option_combo(
        chosen_opts, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
    )
    after_eids = {e.edge_id for e in after_sim.edges}

    # 4. Detect genuine emergent non-spacing DDI / phenoconversion / hospital 4-axis clashes NOT present at baseline
    rep_inn_to_opt = {
        o.replacement_drug_inn_en: o for o in chosen_opts if o.replacement_drug_inn_en
    }
    for e in after_sim.edges:
        if not _is_truly_emergent_blocking_edge(e, base_eids, base_hyper_members, profile):
            continue
        involved_opts = [rep_inn_to_opt[i] for i in e.involved_drug_inns if i in rep_inn_to_opt]
        if not involved_opts:
            continue
        inv_pids: list[str] = []
        for io in involved_opts:
            for p_id in oid_to_pids.get(io.option_id, []):
                if p_id not in inv_pids:
                    inv_pids.append(p_id)
        repair_prob = problem_by_id[inv_pids[-1]] if inv_pids and inv_pids[-1] in problem_by_id else None
        repair_opt = (
            _find_clash_repair_option(
                repair_prob, selected_map, option_by_id, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
            )
            if repair_prob
            else None
        )
        inv_es = [
            (DRUG_BY_INN_EN[i].inn_es.split(" (")[0].strip() if i in DRUG_BY_INN_EN else i.title())
            for i in e.involved_drug_inns
        ]
        clashes.append(
            CrossCandidateClash(
                clash_id=f"clash:emergent:{e.edge_id}",
                severity=e.severity,  # type: ignore[arg-type]
                clash_kind="new_ddi_between_candidates",
                source_problem_ids=inv_pids,
                clashing_option_ids=[o.option_id for o in involved_opts],
                involved_drugs_es=inv_es,
                title_es=f"Nuevo choque entre sustitutos: {e.label_es}",
                explanation_es=(
                    f"Al combinar tus selecciones emerge una nueva alerta ({e.mechanism_es.replace('_', ' ')}): "
                    f"{e.explanation_es or e.label_es}"
                ),
                suggested_repair_problem_id=repair_prob.problem_id if (repair_prob and repair_opt) else None,
                suggested_repair_option_ids=[repair_opt.option_id] if repair_opt else [],
                suggested_repair_summary_es=(
                    f"Reparar Problema {repair_prob.problem_number} cambiando a: {repair_opt.title_es}"
                    if (repair_prob and repair_opt)
                    else None
                ),
            )
        )

    # 5. Detect vulnerable organ stack shift across combined replacements (e.g., Famotidine + Gabapentin in moderate CKD!)
    if shift_status == "avoid_vulnerable_organ" and shift_warnings:
        swap_opts = [o for o in chosen_opts if o.action_type == "switch_drug"]
        if swap_opts:
            w_pids: list[str] = []
            for so in swap_opts:
                for p_id in oid_to_pids.get(so.option_id, []):
                    if p_id not in w_pids:
                        w_pids.append(p_id)
            repair_prob = problem_by_id[w_pids[-1]] if w_pids and w_pids[-1] in problem_by_id else None
            repair_opt = (
                _find_clash_repair_option(
                    repair_prob, selected_map, option_by_id, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
                )
                if repair_prob
                else None
            )
            clashes.append(
                CrossCandidateClash(
                    clash_id="clash:organ_stack_shift",
                    severity="major",
                    clash_kind="vulnerable_organ_stack_shift",
                    source_problem_ids=w_pids,
                    clashing_option_ids=[o.option_id for o in swap_opts],
                    involved_drugs_es=[o.replacement_drug_es or o.source_drug_es for o in swap_opts],
                    title_es="Desplazamiento combinado hacia órgano vulnerable",
                    explanation_es=" ".join(shift_warnings[:2]),
                    suggested_repair_problem_id=repair_prob.problem_id if (repair_prob and repair_opt) else None,
                    suggested_repair_option_ids=[repair_opt.option_id] if repair_opt else [],
                    suggested_repair_summary_es=(
                        f"Reducir carga orgánica en Problema {repair_prob.problem_number}: {repair_opt.title_es}"
                        if (repair_prob and repair_opt)
                        else None
                    ),
                )
            )

    # 6. Build 100% ProblemCoverageEntry[] ledger across EVERY problem 1..N
    chosen_oid_set = {o.option_id for o in chosen_opts}
    coverage: list[ProblemCoverageEntry] = []
    anchor_protocols: list[str] = []
    n_direct = 0
    n_cascade = 0
    n_mitigated = 0
    n_monitored = 0
    n_unresolved = 0

    for p in problems:
        p_eids = set(p.graph_edge_ids)
        sel_oid = selected_map.get(p.problem_id)
        sel_opt = option_by_id.get(sel_oid) if (sel_oid and sel_oid in chosen_oid_set) else None

        if p_eids and p_eids.isdisjoint(after_eids):
            if sel_opt is not None and sel_opt.action_type != "monitor_keep":
                n_direct += 1
                coverage.append(
                    ProblemCoverageEntry(
                        problem_id=p.problem_id,
                        problem_title_es=p.title_es,
                        coverage_kind="resolved_by_direct_action",
                        resolved_by_option_id=sel_opt.option_id,
                        resolved_by_problem_id=p.problem_id,
                        action_summary_es=sel_opt.title_es,
                        monitoring_protocol_es=list(sel_opt.monitoring_labs_es),
                    )
                )
            else:
                # Find which sibling step cleared this problem in cascade!
                cascade_opt = next(
                    (o for o in chosen_opts if o.source_drug_inn_en in p.involved_drug_inns_en),
                    chosen_opts[0] if chosen_opts else None,
                )
                cascade_pid = (
                    oid_to_pids[cascade_opt.option_id][0]
                    if (cascade_opt and oid_to_pids.get(cascade_opt.option_id))
                    else None
                )
                n_cascade += 1
                coverage.append(
                    ProblemCoverageEntry(
                        problem_id=p.problem_id,
                        problem_title_es=p.title_es,
                        coverage_kind="auto_resolved_by_sibling_action",
                        resolved_by_option_id=cascade_opt.option_id if cascade_opt else None,
                        resolved_by_problem_id=cascade_pid,
                        action_summary_es=(
                            f"Auto-resuelto en cascada por: {cascade_opt.title_es}"
                            if cascade_opt
                            else "Auto-resuelto por los cambios combinados."
                        ),
                        monitoring_protocol_es=list(cascade_opt.monitoring_labs_es) if cascade_opt else [],
                    )
                )
        elif sel_opt is not None and sel_opt.action_type in ("dose_adjust", "formulation_switch", "schedule_space", "add_prophylaxis", "add_enabler"):
            n_mitigated += 1
            coverage.append(
                ProblemCoverageEntry(
                    problem_id=p.problem_id,
                    problem_title_es=p.title_es,
                    coverage_kind="mitigated_by_protocol",
                    resolved_by_option_id=sel_opt.option_id,
                    resolved_by_problem_id=p.problem_id,
                    action_summary_es=sel_opt.title_es,
                    monitoring_protocol_es=list(sel_opt.monitoring_labs_es),
                )
            )
        elif sel_opt is not None and sel_opt.action_type == "monitor_keep":
            n_monitored += 1
            sel_po_th = (prob_opt_by_id.get(sel_opt.option_id).monitoring_thresholds_es if sel_opt.option_id in prob_opt_by_id else []) or []
            proto_items = list(dict.fromkeys([*sel_po_th[:2], *sel_opt.monitoring_labs_es[:2]]))
            proto_txt = f"{sel_opt.source_drug_es}: {'; '.join(proto_items[:2]) or sel_opt.title_es}"
            if proto_txt not in anchor_protocols:
                anchor_protocols.append(proto_txt)
            coverage.append(
                ProblemCoverageEntry(
                    problem_id=p.problem_id,
                    problem_title_es=p.title_es,
                    coverage_kind="irreducible_anchor_monitoring",
                    resolved_by_option_id=sel_opt.option_id,
                    resolved_by_problem_id=p.problem_id,
                    action_summary_es=sel_opt.title_es,
                    monitoring_protocol_es=proto_items[:4],
                )
            )
        else:
            # Check if an already-active Peldaño 5 / protocol / syndrome step in chosen_opts covers p
            fallback_opt = next(
                (
                    o
                    for o in chosen_opts
                    if (
                        o.option_id == f"opt_syndrome_monitor:{p.problem_id}"
                        or (o.action_type == "add_prophylaxis" and not p.involved_drug_inns_en)
                        or (
                            o.action_type in ("monitor_keep", "dose_adjust", "formulation_switch", "schedule_space", "add_enabler")
                            and o.source_drug_inn_en in p.involved_drug_inns_en
                        )
                    )
                ),
                None,
            )
            if fallback_opt is not None and fallback_opt.action_type in ("dose_adjust", "formulation_switch", "schedule_space", "add_prophylaxis", "add_enabler"):
                n_mitigated += 1
                coverage.append(
                    ProblemCoverageEntry(
                        problem_id=p.problem_id,
                        problem_title_es=p.title_es,
                        coverage_kind="mitigated_by_protocol",
                        resolved_by_option_id=fallback_opt.option_id,
                        resolved_by_problem_id=oid_to_pids[fallback_opt.option_id][0] if oid_to_pids.get(fallback_opt.option_id) else p.problem_id,
                        action_summary_es=fallback_opt.title_es,
                        monitoring_protocol_es=list(fallback_opt.monitoring_labs_es),
                    )
                )
            elif fallback_opt is not None and fallback_opt.action_type == "monitor_keep":
                n_monitored += 1
                proto_txt = f"{fallback_opt.source_drug_es}: {'; '.join(fallback_opt.monitoring_labs_es[:2]) or fallback_opt.title_es}"
                if proto_txt not in anchor_protocols:
                    anchor_protocols.append(proto_txt)
                coverage.append(
                    ProblemCoverageEntry(
                        problem_id=p.problem_id,
                        problem_title_es=p.title_es,
                        coverage_kind="irreducible_anchor_monitoring",
                        resolved_by_option_id=fallback_opt.option_id,
                        resolved_by_problem_id=oid_to_pids[fallback_opt.option_id][0] if oid_to_pids.get(fallback_opt.option_id) else p.problem_id,
                        action_summary_es=fallback_opt.title_es,
                        monitoring_protocol_es=list(fallback_opt.monitoring_labs_es),
                    )
                )
            else:
                n_unresolved += 1
                coverage.append(
                    ProblemCoverageEntry(
                        problem_id=p.problem_id,
                        problem_title_es=p.title_es,
                        coverage_kind="unassigned",
                        action_summary_es="Pendiente de seleccionar conducta o vigilancia.",
                    )
                )

    # 7. Submodular Noisy-OR Pathology Coverage Guard (v2.33.0: emits HONEST pathology_abandonment_risk, NEVER false green!)
    # Exception: clinically authorized acute toxicity holds (organ_contra / AKI nephrotoxicity) or confirmed fatal CPIC PGx avoids
    # document temporary pause + specialist transition rather than casual abandonment.
    cov_report = evaluate_pathology_coverage(
        baseline_drugs,
        final_drugs,
        list(active_disease_codes or []),
        profile,
        exposures_before=baseline_exposures,
    )
    authorized_hold_inns: set[str] = set()
    for p_chk in problems:
        oid_chk = selected_map.get(p_chk.problem_id)
        so_chk = option_by_id.get(oid_chk) if oid_chk else None
        if not so_chk or so_chk.action_type != "pause_temporary":
            continue
        if so_chk.option_id.startswith("opt_pgx_avoid:") or (
            (
                p_chk.problem_id.startswith("hosp:renal:aki_nephro:")
                or (
                    p_chk.problem_id.startswith("organ_contra:")
                    and (profile.hepatic_child_pugh == "child_c" or profile.renal_context == "aki_unstable")
                )
            )
            and (group_by_inn.get(so_chk.source_drug_inn_en) is None or group_by_inn[so_chk.source_drug_inn_en].anchor_protection_tier != "protected_anchor")
        ):
            authorized_hold_inns.add(so_chk.source_drug_inn_en)
    effective_cov_ok = cov_report.all_essential_covered
    if not effective_cov_ok and authorized_hold_inns:
        # Check if every abandoned disease was solely caused by authorized acute holds/CPIC avoids
        drugs_if_holds_kept = list(final_drugs)
        for h_inn in authorized_hold_inns:
            orig_d = next((d for d in baseline_drugs if d.inn_en == h_inn), None)
            if orig_d and not any(d.inn_en == h_inn for d in drugs_if_holds_kept):
                drugs_if_holds_kept.append(orig_d)
        cov_without_holds = evaluate_pathology_coverage(
            baseline_drugs,
            drugs_if_holds_kept,
            list(active_disease_codes or []),
            profile,
            exposures_before=baseline_exposures,
        )
        if cov_without_holds.all_essential_covered:
            effective_cov_ok = True
    has_blocking_clash = any(c.severity in ("critical", "major") for c in clashes)
    if has_blocking_clash:
        v_status: Literal[
            "verified_100pct_clean",
            "verified_with_anchor_monitoring",
            "pathology_abandonment_risk",
            "cross_candidate_conflict",
            "incomplete_coverage",
        ] = "cross_candidate_conflict"
        badge = f"Choque cruzado detectado ({len(clashes)})"
        summary = (
            f"La combinación genera {len(clashes)} conflicto(s) cruzado(s) entre las alternativas elegidas. "
            f"Aplica la reparación sugerida antes de trasladar al Plan Acordado."
        )
    elif n_unresolved > 0:
        v_status = "incomplete_coverage"
        badge = f"Cobertura parcial ({len(problems) - n_unresolved}/{len(problems)})"
        summary = f"Faltan {n_unresolved} de {len(problems)} problema(s) por asignar conducta o protocolo de vigilancia."
    elif not effective_cov_ok:
        v_status = "pathology_abandonment_risk"
        badge = f"Alerta: patología sin cobertura ({len(cov_report.abandoned_disease_codes)})"
        summary = (
            f"{cov_report.abandoned_warnings_es[0]} "
            f"Confirma sustitución equivalente o puente terapéutico antes de aplicar pausas sin reemplazo."
        )
    elif n_monitored > 0 or n_mitigated > 0:
        v_status = "verified_with_anchor_monitoring"
        badge = f"Solución integral {len(problems)}/{len(problems)} (con vigilancia)"
        summary = (
            f"Cobertura integral verificada ({len(problems)}/{len(problems)}): "
            f"{n_direct + n_cascade} resuelto(s), {n_mitigated} mitigado(s) por protocolo y "
            f"{n_monitored} vigilado(s) con monitoreo documentado · {len(chosen_opts)} paso(s) mínimo(s)."
        )
    else:
        v_status = "verified_100pct_clean"
        badge = f"100 % limpio ({len(problems)}/{len(problems)})"
        summary = (
            f"Solución integral 100 % verificada ({len(problems)}/{len(problems)} problemas resueltos "
            f"con {len(chosen_opts)} ajuste(s) mínimo(s), 0 choques cruzados)."
        )

    shift_summary = " · ".join(shift_warnings[:2]) if shift_warnings else None

    built_steps: list[GraphResolutionStep] = []
    for o in chosen_opts:
        st = _to_graph_step(o, prob_opt_by_id.get(o.option_id))
        extra_thrs = merged_thresholds_by_oid.get(o.option_id) or []
        if extra_thrs:
            merged_step_thrs = list(st.monitoring_thresholds_es or [])
            seen_st_thrs = {t.strip().lower() for t in merged_step_thrs if t.strip()}
            for t in extra_thrs:
                tl = t.strip().lower()
                if tl and tl not in seen_st_thrs:
                    seen_st_thrs.add(tl)
                    merged_step_thrs.append(t)
            st.monitoring_thresholds_es = merged_step_thrs
        built_steps.append(st)

    pyr_counts, pyr_summary = summarize_bundle_bap_pyramid(built_steps)
    adr_after = evaluate_adr_tolerability_clusters([d.inn_en for d in final_drugs], profile)
    active_lens_spec = CLINICAL_LENS_SPECS.get(active_lens_id, CLINICAL_LENS_SPECS["bap_mbe_balanced"])
    pyr_shift_note: str | None = None
    if active_lens_id != "bap_mbe_balanced":
        pyr_shift_note = (
            f"Lente activo «{active_lens_spec.label_es}»: "
            f"{pyr_counts.get('nivel_1_mbe_direct', 0)} Nivel I · "
            f"{pyr_counts.get('nivel_2_protocol_pgx', 0)} Nivel II · "
            f"{pyr_counts.get('nivel_3_mechanistic_bridge', 0)} Nivel III · "
            f"{pyr_counts.get('nivel_4_exploratory_anchor', 0)} Nivel IV (100 % barreras G1–G5 y anclas intactas)."
        )
    bundle_risk_delta = build_clinical_risk_profile_delta(
        alerts_before=baseline_sim.counts,
        alerts_after=after_sim.counts,
        organ_shift_status=shift_status,
        organ_shifts=organ_shifts,
        preserves_pathology_coverage=effective_cov_ok,
        preserves_protected_anchors=anchors_ok,
        action_type="switch_drug" if n_direct > 0 else ("monitor_keep" if n_monitored > 0 else "dose_adjust"),
        resolution_status="eliminated" if n_unresolved == 0 and n_monitored == 0 else ("monitored_anchor" if n_direct == 0 and n_mitigated == 0 else "mitigated_by_protocol"),
        resolves_target=n_unresolved == 0,
        cascade_count=n_cascade,
    )

    return FullResolutionBundle(
        bundle_id=bundle_id,
        is_custom_selection=is_custom,
        verification_status=v_status,
        status_badge_es=badge,
        summary_es=summary,
        total_problems_count=len(problems),
        problems_actively_resolved_count=n_direct,
        problems_auto_resolved_cascade_count=n_cascade,
        problems_mitigated_count=n_mitigated,
        problems_anchor_monitoring_count=n_monitored,
        problems_unresolved_count=n_unresolved,
        minimal_steps_count=len(chosen_opts),
        redundant_steps_pruned_count=pruned_count,
        anchors_preserved=anchors_ok,
        organ_shift_status=shift_status,
        organ_shift_summary_es=shift_summary,
        organ_shifts=organ_shifts,
        organ_load_after=after_sim.organ_load,
        alerts_before=baseline_sim.counts,
        alerts_after=after_sim.counts,
        resolved_edge_ids=resolved_eids,
        mitigated_edge_ids=mitigated_eids,
        monitored_anchor_edge_ids=monitored_eids,
        remaining_edge_ids=remaining_eids,
        steps=built_steps,
        problem_coverage=coverage,
        anchor_monitoring_protocols_es=anchor_protocols,
        cross_candidate_clashes=clashes,
        redundant_selection_hints=redundant_hints,
        resulting_regimen_inns_en=[d.inn_en for d in final_drugs],
        resulting_regimen_display_es=[d.inn_es.split(" (")[0].strip() for d in final_drugs],
        pathology_coverage_preserved=effective_cov_ok,
        abandoned_pathology_warnings_es=[] if effective_cov_ok else list(cov_report.abandoned_warnings_es),
        evidence_pyramid_counts=pyr_counts,
        bap_pyramid_summary_es=pyr_summary,
        risk_profile_delta=bundle_risk_delta,
        active_lens_id=active_lens_id,
        active_lens_label_es=active_lens_spec.label_es,
        pyramid_shift_vs_mbe_es=pyr_shift_note,
        adr_tolerability_after=adr_after,
    )


def _solve_default_full_bundle(
    problems: list[ConflictProblemItem],
    option_by_id: dict[str, SimulatedReplacementOption],
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: _RegimenSimResult,
    group_by_inn: dict[str, AlertDrugOptimizationGroup],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: SupportedLang,
    active_disease_codes: list[str] | None = None,
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] | None = None,
    baseline_exposures: dict[str, DrugExposureResult] | None = None,
    active_lens_id: ClinicalLensId = "bap_mbe_balanced",
) -> FullResolutionBundle:
    """Solve a 100% N/N default resolution bundle enforcing Hard Invariants I1–I8 (cumulative U_control, canonical hyperedges, non-blocking monitor_keep)."""
    selected_map: dict[str, str] = {}
    chosen_opts: list[SimulatedReplacementOption] = []
    chosen_srcs: set[str] = set()
    chosen_anchored_non_mon_srcs: set[str] = set()  # ONLY dose_adjust / add_enabler lock keeping a drug; monitor_keep NEVER vetoes curative actions!
    chosen_reps: set[str] = set()
    chosen_rep_dup_classes: set[str] = set()
    deprescribed_dup_classes: set[str] = set()
    covered_pids: set[str] = set()
    active_dc = list(active_disease_codes or [])
    exp_base = baseline_exposures if baseline_exposures is not None else compute_coupled_exposures(baseline_drugs, profile)

    # Order problems: therapeutic duplications & hub-linked most severe first so duplicate retirement unlocks clean single-agent swaps!
    ordered_probs = sorted(
        problems,
        key=lambda p: (
            0 if p.problem_id.startswith("dup:") else 1,
            0 if p.linked_hub_drug_inn_en and group_by_inn.get(p.linked_hub_drug_inn_en) and group_by_inn[p.linked_hub_drug_inn_en].is_conflict_hub else 1,
            {"critical": 0, "major": 1, "moderate": 2}.get(p.severity, 2),
            0 if p.resolvability != "irreducible_anchor_monitoring" else 1,
            p.problem_number,
        ),
    )

    base_eids = {e.edge_id for e in baseline_sim.edges}
    base_hyper_members = _build_base_hyper_members(baseline_sim.edges)

    for p in ordered_probs:
        if p.problem_id in covered_pids:
            continue
        best_pick: tuple[int, ProblemResolutionOption, SimulatedReplacementOption] | None = None
        seen_cands: set[str] = set()
        cand_pool: list[ProblemResolutionOption] = []
        for c_opt in (*p.options, *p.extended_viable_options):
            if c_opt.option_id not in seen_cands:
                seen_cands.add(c_opt.option_id)
                cand_pool.append(c_opt)
        for cand in cand_pool:
            sim_opt = option_by_id.get(cand.option_id)
            if sim_opt is None or sim_opt.suitability_tier == "not_recommended":
                continue
            if sim_opt.action_type in ("switch_drug", "pause_temporary", "deprescribe") and (
                sim_opt.source_drug_inn_en in chosen_srcs or sim_opt.source_drug_inn_en in chosen_anchored_non_mon_srcs
            ):
                continue
            if (
                sim_opt.action_type in ("monitor_keep", "dose_adjust", "add_enabler")
                and not sim_opt.source_drug_inn_en.startswith("__syndrome__:")
                and sim_opt.source_drug_inn_en in chosen_srcs
            ):
                continue
            if sim_opt.replacement_drug_inn_en and sim_opt.action_type in ("switch_drug", "add_enabler", "add_prophylaxis"):
                if sim_opt.replacement_drug_inn_en in chosen_reps:
                    continue
                rep_cids = {cid for cid, _clbl in _dup_groups_for_drug(sim_opt.replacement_drug_inn_en)}
                if rep_cids & chosen_rep_dup_classes:
                    continue

            # If choosing an active action on a drug that earlier got a plain monitor_keep, evict the superseded monitor_keep!
            if sim_opt.action_type in ("switch_drug", "pause_temporary", "deprescribe"):
                trial_opts = [
                    o for o in chosen_opts
                    if not (o.action_type == "monitor_keep" and o.source_drug_inn_en == sim_opt.source_drug_inn_en)
                ] + [sim_opt]
            else:
                trial_opts = [*chosen_opts, sim_opt]

            t_final_drugs, t_sim, _, _, _, _, t_anch, _, t_shift_st, _ = _evaluate_option_combo(
                trial_opts, baseline_drugs, baseline_sim, group_by_inn, profile, biogeog_group, lang, sim_cache=sim_cache
            )
            after_eids = {e.edge_id for e in t_sim.edges}
            resolves_p = bool(p.graph_edge_ids) and set(p.graph_edge_ids).isdisjoint(after_eids)
            emergent_bad = sum(
                1
                for e in t_sim.edges
                if _is_truly_emergent_blocking_edge(e, base_eids, base_hyper_members, profile)
            )
            # Hard Invariant I1: evaluate CUMULATIVE Submodular Noisy-OR pathology coverage on mutable state R_t!
            src_tier_sel = group_by_inn[sim_opt.source_drug_inn_en].anchor_protection_tier if sim_opt.source_drug_inn_en in group_by_inn else "modifiable"
            is_authorized_acute_hold = (
                sim_opt.option_id.startswith("opt_pgx_avoid:")
                or (
                    sim_opt.action_type == "pause_temporary"
                    and (
                        p.problem_id.startswith("hosp:renal:aki_nephro:")
                        or (
                            p.problem_id.startswith("organ_contra:")
                            and (profile.hepatic_child_pugh == "child_c" or profile.renal_context == "aki_unstable")
                        )
                    )
                    and src_tier_sel != "protected_anchor"
                )
            )
            cum_cov_ok = True if is_authorized_acute_hold else cand.preserves_pathology_coverage
            if active_dc and not is_authorized_acute_hold and sim_opt.action_type in ("pause_temporary", "deprescribe", "switch_drug"):
                t_cov = evaluate_pathology_coverage(
                    baseline_drugs,
                    t_final_drugs,
                    active_dc,
                    profile,
                    exposures_before=exp_base,
                )
                cum_cov_ok = t_cov.all_essential_covered
            # Layer 2 Signed 16-Axis Physiological Excursion tie-breaker (live in production!)
            l2_pen = 0
            if sim_opt.action_type != "monitor_keep":
                t_proj = project_physiological_state(t_final_drugs, profile)
                l2_pen = int(round(min(18.0, t_proj.total_excursion_penalty * 2.5)))

            cascade_bonus = len([sp for sp in cand.auto_resolves_sibling_problem_ids if sp not in covered_pids]) * 18
            disrupt = _step_disruption_cost(sim_opt, group_by_inn)
            status_pen = 0 if resolves_p else (18 if cand.resolution_status == "mitigated_by_protocol" else 55)
            is_confirmed_pgx_pref = p.problem_id.startswith("pgx:") and (
                sim_opt.option_id.startswith(("opt_pgx_dose:", "opt_pgx_switch:", "opt_pgx_avoid:"))
                or (sim_opt.action_type == "switch_drug" and cand.preserves_protected_anchors)
            )
            # In confirmed CPIC Nivel A PGx conflicts, do NOT penalize switching/avoiding the contraindicated anchor!
            anchor_pen = 0 if ((t_anch or is_confirmed_pgx_pref) and cand.preserves_protected_anchors) else 2500
            coverage_pen = 0 if cum_cov_ok else 50000
            mbe_bonus = 10 if ("1.ª" in (cand.mbe_evidence_grade_es or "") or "KDIGO" in (cand.mbe_evidence_grade_es or "") or "Rescate" in (cand.mbe_evidence_grade_es or "")) else 0
            # On therapeutic duplication problems, strongly prefer clean deprescribing of the redundant duplicate over swapping to a filler antacid!
            dup_deprescribe_bonus = 45 if (p.problem_id.startswith("dup:") and sim_opt.action_type == "deprescribe") else 0
            # Never wipe out BOTH drugs of a therapeutic duplication (e.g. deprescribing BOTH esomeprazole AND omeprazole
            # leaving a clopidogrel patient with ZERO gastroprotection when pantoprazole/rabeprazole is available!)
            src_dup_cids = {cid for cid, _clbl in _dup_groups_for_drug(sim_opt.source_drug_inn_en)}
            double_deprescribe_pen = 350 if (
                sim_opt.action_type == "deprescribe"
                and bool(src_dup_cids & deprescribed_dup_classes)
            ) else 0
            antacid_downgrade_pen = 50 if (
                sim_opt.replacement_drug_inn_en in ("almagate", "sodium alginate")
                and "Solo rescate sintomático" in (cand.mbe_evidence_grade_es or "")
            ) else 0
            # On antiplatelet/anticoagulant gastroprotection (ESC/ACC/ACG), clean non-CYP2C19 PPIs (pantoprazole/rabeprazole)
            # are 1st-line superior to H2RAs (famotidine) once any duplicate PPI has been retired in t_sim!
            _has_gi_bleed_b = bool(
                {d.inn_en for d in baseline_drugs}
                & {"clopidogrel", "aspirin", "prasugrel", "ticagrelor", "warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban"}
            )
            clean_ppi_antiplatelet_bonus = 28 if (
                _has_gi_bleed_b
                and sim_opt.replacement_drug_inn_en in ("pantoprazole", "rabeprazole")
                and emergent_bad == 0
                and t_sim.counts.duplications == 0
            ) else 0
            # Prefer CPIC dose_adjust / switch / avoid over monitor_keep or degrading PPI to antacid on pgx: problems
            pgx_bonus = 45 if sim_opt.option_id.startswith(("opt_pgx_switch:", "opt_pgx_dose:", "opt_pgx_avoid:")) else (25 if is_confirmed_pgx_pref else 0)
            acute_hold_bonus = 35 if is_authorized_acute_hold else 0
            shift_pen = 600 if t_shift_st == "avoid_vulnerable_organ" else _ORGAN_SHIFT_PENALTY.get(t_shift_st, 0)
            form_pen = _formulary_maturity_rank(sim_opt.replacement_drug_inn_en) * 4
            score = (
                coverage_pen
                + anchor_pen
                + emergent_bad * 1500
                + shift_pen
                + status_pen
                + disrupt
                + l2_pen
                + form_pen
                + antacid_downgrade_pen
                + double_deprescribe_pen
                - cascade_bonus
                - mbe_bonus
                - dup_deprescribe_bonus
                - clean_ppi_antiplatelet_bonus
                - pgx_bonus
                - acute_hold_bonus
                + cand.resolution_rung * 3
            )
            if best_pick is None or score < best_pick[0]:
                best_pick = (score, cand, sim_opt)

        if best_pick is not None:
            _, picked_po, picked_so = best_pick
            selected_map[p.problem_id] = picked_po.option_id
            if picked_so.action_type in ("switch_drug", "pause_temporary", "deprescribe"):
                chosen_opts = [
                    o for o in chosen_opts
                    if not (o.action_type == "monitor_keep" and o.source_drug_inn_en == picked_so.source_drug_inn_en)
                ]
                chosen_srcs.add(picked_so.source_drug_inn_en)
            elif picked_so.action_type in ("dose_adjust", "add_enabler"):
                chosen_anchored_non_mon_srcs.add(picked_so.source_drug_inn_en)
            chosen_opts.append(picked_so)
            if picked_so.action_type == "deprescribe":
                for cid, _clbl in _dup_groups_for_drug(picked_so.source_drug_inn_en):
                    deprescribed_dup_classes.add(cid)
            if picked_so.replacement_drug_inn_en and picked_so.action_type in ("switch_drug", "add_enabler", "add_prophylaxis"):
                chosen_reps.add(picked_so.replacement_drug_inn_en)
                for cid, _clbl in _dup_groups_for_drug(picked_so.replacement_drug_inn_en):
                    chosen_rep_dup_classes.add(cid)
            covered_pids.add(p.problem_id)
            covered_pids.update(picked_po.resolves_problem_ids)

    bundle = _verify_selection_bundle(
        bundle_id="bundle:default_integral",
        selected_map=selected_map,
        problems=problems,
        option_by_id=option_by_id,
        baseline_drugs=baseline_drugs,
        baseline_sim=baseline_sim,
        group_by_inn=group_by_inn,
        profile=profile,
        biogeog_group=biogeog_group,
        lang=lang,
        is_custom=False,
        active_disease_codes=active_disease_codes,
        sim_cache=sim_cache,
        baseline_exposures=exp_base,
        active_lens_id=active_lens_id,
    )

    # Multi-pass automatic clash, abandonment & orphan repair (up to 5 passes) for 100% coverage & 0 silent abandonments!
    problem_by_id = {p.problem_id: p for p in problems}
    for _repair_pass in range(5):
        if (
            not bundle.cross_candidate_clashes
            and bundle.problems_unresolved_count == 0
            and bundle.pathology_coverage_preserved
        ):
            break
        repaired_map = dict(selected_map)
        did_change = False
        for cl in bundle.cross_candidate_clashes:
            if cl.suggested_repair_problem_id and cl.suggested_repair_option_ids:
                repaired_map[cl.suggested_repair_problem_id] = cl.suggested_repair_option_ids[0]
                did_change = True
            elif cl.source_problem_ids:
                for spid in reversed(cl.source_problem_ids):
                    sp = problem_by_id.get(spid)
                    if not sp:
                        continue
                    mon_opt = next((o for o in sp.options if o.action_type == "monitor_keep"), None)
                    if mon_opt and repaired_map.get(spid) != mon_opt.option_id:
                        repaired_map[spid] = mon_opt.option_id
                        did_change = True
                        break
        # Anti-abandonment repair: if any essential pathology lost coverage, revert the abandoning pause/deprescribe to a covering swap or monitor_keep!
        if not bundle.pathology_coverage_preserved and active_dc:
            final_inns_set = set(bundle.resulting_regimen_inns_en)
            final_nd_list = [d for d in baseline_drugs if d.inn_en in final_inns_set]
            for s in bundle.steps:
                if s.replacement_drug_inn_en and s.replacement_drug_inn_en in final_inns_set and not any(d.inn_en == s.replacement_drug_inn_en for d in final_nd_list):
                    final_nd_list.append(_make_normalized_drug(s.replacement_drug_inn_en, lang))
            ab_rep = evaluate_pathology_coverage(baseline_drugs, final_nd_list, active_dc, profile, exposures_before=exp_base)
            for ab_dc in ab_rep.abandoned_disease_codes:
                for pid_k, oid_k in list(repaired_map.items()):
                    so_k = option_by_id.get(oid_k)
                    if not so_k or so_k.action_type not in ("pause_temporary", "deprescribe"):
                        continue
                    t_src_ab = infer_mechanistic_tensor(so_k.source_drug_inn_en)
                    if _drug_coverage_contribution(t_src_ab, ab_dc, 1.0) <= 0.0:
                        continue
                    sp_ab = problem_by_id.get(pid_k)
                    if not sp_ab:
                        continue
                    safe_alt = next(
                        (
                            o for o in sp_ab.options
                            if o.action_type == "switch_drug"
                            and o.suitability_tier != "not_recommended"
                            and o.replacement_drug_inn_en
                            and _drug_coverage_contribution(infer_mechanistic_tensor(o.replacement_drug_inn_en), ab_dc, 1.0) > 0.0
                        ),
                        None,
                    ) or next((o for o in sp_ab.options if o.action_type == "monitor_keep"), None)
                    if safe_alt and repaired_map.get(pid_k) != safe_alt.option_id:
                        repaired_map[pid_k] = safe_alt.option_id
                        did_change = True
                        break
        # Sweep any unassigned problems (prefer syndrome-scoped monitoring on hyperedges!)
        if bundle.problems_unresolved_count > 0:
            cur_used_srcs = {
                option_by_id[oid].source_drug_inn_en
                for oid in repaired_map.values()
                if oid in option_by_id and option_by_id[oid].action_type in ("switch_drug", "pause_temporary", "deprescribe")
            }
            for cov_entry in bundle.problem_coverage:
                if cov_entry.coverage_kind != "unassigned":
                    continue
                up = problem_by_id.get(cov_entry.problem_id)
                if not up or not up.options:
                    continue
                pick = (
                    next((o for o in up.options if o.option_id.startswith("opt_syndrome_monitor:")), None)
                    or next(
                        (
                            o
                            for o in up.options
                            if o.action_type in ("add_prophylaxis", "dose_adjust", "schedule_space", "formulation_switch", "monitor_keep")
                            and o.source_drug_inn_en not in cur_used_srcs
                        ),
                        up.options[-1],
                    )
                )
                if repaired_map.get(up.problem_id) != pick.option_id:
                    repaired_map[up.problem_id] = pick.option_id
                    did_change = True
        if not did_change:
            break
        repaired_bundle = _verify_selection_bundle(
            bundle_id="bundle:default_integral",
            selected_map=repaired_map,
            problems=problems,
            option_by_id=option_by_id,
            baseline_drugs=baseline_drugs,
            baseline_sim=baseline_sim,
            group_by_inn=group_by_inn,
            profile=profile,
            biogeog_group=biogeog_group,
            lang=lang,
            is_custom=False,
            active_disease_codes=active_disease_codes,
            sim_cache=sim_cache,
            baseline_exposures=exp_base,
        )
        better_pathology = (not bundle.pathology_coverage_preserved) and repaired_bundle.pathology_coverage_preserved
        better_clashes = len(repaired_bundle.cross_candidate_clashes) < len(bundle.cross_candidate_clashes)
        same_clashes_better_cov = (
            len(repaired_bundle.cross_candidate_clashes) <= len(bundle.cross_candidate_clashes)
            and repaired_bundle.problems_unresolved_count < bundle.problems_unresolved_count
        )
        if better_pathology or better_clashes or same_clashes_better_cov:
            bundle = repaired_bundle
            selected_map = repaired_map
        else:
            break

    # Mark is_default_selected on the canonical ProblemResolutionOptions so the frontend pre-fills cleanly
    final_step_oids = {s.option_id for s in bundle.steps}
    for p in problems:
        chosen_oid = selected_map.get(p.problem_id)
        for opt in p.options:
            opt.is_default_selected = bool(chosen_oid and opt.option_id == chosen_oid and opt.option_id in final_step_oids)
        if chosen_oid and chosen_oid in final_step_oids:
            p.recommended_option_id = chosen_oid

    return bundle


def _run_optimization_core(
    req: RegimenOptimizeRequest,
    *,
    include_graph: bool = True,
) -> tuple[
    RegimenOptimizeResponse,
    list[NormalizedDrug],
    _RegimenSimResult | None,
    list[ConflictProblemItem],
    dict[str, SimulatedReplacementOption],
    dict[str, AlertDrugOptimizationGroup],
    str,
    SupportedLang,
    dict[_SimCacheKey, _RegimenSimResult],
]:
    """Shared deterministic optimization pipeline with per-request snapshot cache (<45 ms target)."""
    lang = normalize_lang(req.lang)
    country = COUNTRIES.get(req.profile.country_iso2.upper())
    biogeog = req.profile.biogeographical_group or (country.primary_group if country else "Latino")
    drugs = _normalize_request_drugs(req, lang)
    declared_cids = [c.condition_id for c in (req.declared_conditions or [])]
    active_condition_ids, declared_cset, _cond_bindings = infer_contextual_conditions(
        drugs, req.profile, declared_cids
    )
    active_condition_labels = [
        CLINICAL_CONDITION_SPECS[cid].short_chip_es
        for cid in active_condition_ids
        if cid in CLINICAL_CONDITION_SPECS
    ]
    merged_explicit_dc = list(
        dict.fromkeys([*(req.active_disease_codes or []), *map_conditions_to_parent_indications(active_condition_ids)])
    )
    active_disease_codes, active_disease_labels = _infer_active_disease_codes(drugs, merged_explicit_dc)
    state_tags = _patient_state_tags(req.profile)
    sim_cache: dict[_SimCacheKey, _RegimenSimResult] = {}

    # Resolve excluded candidate INNs + browser-persisted LocalFormularyOverlay (0% PHI) + Spain CIMA psum shortages
    excluded_inns: set[str] = set()
    excluded_items: list[ExcludedCandidateItem] = []
    preferred_local_inns: set[str] = set()
    stocked_local_inns: set[str] = set()
    cima_shortage_inns: set[str] = set()
    overlay = req.local_formulary_overlay
    overlay_unavailable = list((overlay.unavailable_inns if overlay else []) or [])
    overlay_preferred = list((overlay.preferred_inns if overlay else []) or [])
    overlay_stocked = list((overlay.stocked_inns if overlay else []) or [])
    institution_label_es = (overlay.institution_label_es.strip() if (overlay and overlay.institution_label_es) else None)
    overlay_active = bool(overlay_unavailable or overlay_preferred or overlay_stocked)

    def _resolve_canon_inn(raw_val: str) -> tuple[str, DrugEntry | None] | None:
        cleaned = (raw_val or "").strip()
        if not cleaned:
            return None
        entry = DRUG_BY_INN_EN.get(cleaned.lower())
        if entry is None:
            found = find_local_drug(cleaned)
            entry = found[0] if found else None
        return (entry.inn_en if entry else cleaned.lower()), entry

    for raw_excl in [*(req.excluded_candidate_inns or []), *overlay_unavailable]:
        res = _resolve_canon_inn(raw_excl)
        if res is None:
            continue
        canon, entry = res
        if canon in excluded_inns:
            continue
        excluded_inns.add(canon)
        disp = (
            get_drug_display_name(entry.inn_en, entry.inn_es, lang).split(" (")[0].strip()
            if entry
            else raw_excl.strip()
        )
        excluded_items.append(ExcludedCandidateItem(inn_en=canon, display_es=disp))

    for raw_pref in overlay_preferred:
        res = _resolve_canon_inn(raw_pref)
        if res is not None and res[0] not in excluded_inns:
            preferred_local_inns.add(res[0])

    for raw_st in overlay_stocked:
        res = _resolve_canon_inn(raw_st)
        if res is not None and res[0] not in excluded_inns:
            stocked_local_inns.add(res[0])

    clinician_anchors_set: set[str] = set()
    for raw_anch in (req.clinician_anchor_inns or []):
        res = _resolve_canon_inn(raw_anch)
        if res is not None:
            clinician_anchors_set.add(res[0])
    clinician_anchors = frozenset(clinician_anchors_set)

    strict_arsenal_whitelist = bool(
        overlay
        and overlay.stock_mode == "strict_arsenal_whitelist"
        and (stocked_local_inns or preferred_local_inns)
    )

    explicit_cima_shortage_inns: set[str] = set()
    if req.profile.country_iso2.upper() == "ES":
        for raw_sh in req.cima_shortage_inns or []:
            res = _resolve_canon_inn(raw_sh)
            if res is not None:
                explicit_cima_shortage_inns.add(res[0])
                cima_shortage_inns.add(res[0])
        # v2.42.0: also merge active CIMA shortages from the Clean-Room snapshot/cube so replacement
        # candidates (not only current drugs) are shortage-aware in Spain!
        for cube_sh in get_active_cima_shortage_inns():
            if cube_sh in DRUG_BY_INN_EN:
                cima_shortage_inns.add(cube_sh)

    if not drugs:
        resp = RegimenOptimizeResponse(
            lang=lang,
            alert_drug_count=0,
            show_conflict_graph=False,
            inferred_disease_codes=active_disease_codes,
            active_disease_labels_es=active_disease_labels,
            resolved_condition_codes=active_condition_ids,
            active_condition_labels_es=active_condition_labels,
            excluded_candidates=excluded_items,
            patient_state_tags_es=state_tags,
            baseline_alerts=SimulatedAlertCounts(),
            headline_es="No se detectaron medicamentos activos resueltos para simular optimizaciones.",
        )
        return resp, drugs, None, [], {}, {}, biogeog, lang, sim_cache

    rt_ctx = _OPT_RT_CACHES.get()
    if rt_ctx is not None:
        rt_ctx.declared_condition_ids = tuple(sorted(declared_cset))
    baseline_sim = _evaluate_regimen_snapshot(drugs, req.profile, biogeog, lang, sim_cache=sim_cache)

    # Compute conflict degree & score per active drug (deduplicating hyperedge spokes per problem_id!)
    deg_by_inn: dict[str, int] = collections.Counter()
    score_by_inn: dict[str, int] = collections.Counter()
    sev_w = {"critical": 40, "major": 25, "moderate": 12}
    seen_prob_inn: set[tuple[str, str]] = set()
    for e in baseline_sim.edges:
        pid_key = e.problem_id or e.edge_id
        for inn in e.involved_drug_inns:
            if (pid_key, inn) in seen_prob_inn:
                continue
            seen_prob_inn.add((pid_key, inn))
            deg_by_inn[inn] += 1
            score_by_inn[inn] += sev_w.get(e.severity, 12)

    alert_drugs = [d for d in drugs if deg_by_inn.get(d.inn_en, 0) > 0]
    if not alert_drugs and not baseline_sim.edges:
        resp = RegimenOptimizeResponse(
            lang=lang,
            alert_drug_count=0,
            show_conflict_graph=False,
            inferred_disease_codes=active_disease_codes,
            active_disease_labels_es=active_disease_labels,
            resolved_condition_codes=active_condition_ids,
            active_condition_labels_es=active_condition_labels,
            excluded_candidates=excluded_items,
            patient_state_tags_es=state_tags,
            baseline_alerts=baseline_sim.counts,
            organ_load_before=baseline_sim.organ_load,
            headline_es="Esquema limpio: no se detectaron alertas mayores, moderadas ni orgánicas que requieran reemplazo.",
        )
        return resp, drugs, baseline_sim, [], {}, {}, biogeog, lang, sim_cache

    # Pieza A (Ola 2 · v2.37.0): Compute VoI Disambiguation BEFORE Level-1 simulation so minimax safety guards
    # (mechanical_heart_valve, hbv_chronic_coinfection) protect Level-1, Conflict Problems, Bundle, Portfolio & Level-2 uniformly!
    voi_prompts, minimax_safe_note = compute_voi_disambiguation_prompts(
        drugs=drugs,
        conflict_inns=set(deg_by_inn.keys()),
        profile=req.profile,
        declared_condition_ids=declared_cset,
        inferred_condition_ids=active_condition_ids,
        max_prompts=2,
    )
    effective_conds: list[ClinicalConditionCode] = list(active_condition_ids)
    unresolved_prompt_ids = {p.prompt_id for p in voi_prompts}
    if "voi:vka_indication" in unresolved_prompt_ids and "mechanical_heart_valve" not in effective_conds:
        effective_conds.append("mechanical_heart_valve")
    if "voi:hiv_hbv_status" in unresolved_prompt_ids and "hbv_chronic_coinfection" not in effective_conds:
        effective_conds.append("hbv_chronic_coinfection")
    trace_ledger = SuppressedCandidateLedger(max_entries=120)

    strictly_modifiable_scores = [
        score_by_inn[d.inn_en]
        for d in alert_drugs
        if _classify_anchor_tier(d, req.profile, effective_conds, clinician_anchors)[0] == "modifiable"
    ]
    modifiable_scores = [
        score_by_inn[d.inn_en]
        for d in alert_drugs
        if _classify_anchor_tier(d, req.profile, effective_conds, clinician_anchors)[0] != "protected_anchor"
    ]
    hub_threshold = (
        max(strictly_modifiable_scores)
        if strictly_modifiable_scores
        else (
            max(modifiable_scores)
            if modifiable_scores
            else (max(score_by_inn[d.inn_en] for d in alert_drugs) if alert_drugs else 0)
        )
    )

    drug_groups: list[AlertDrugOptimizationGroup] = []
    for d in alert_drugs:
        tier, tier_note, anch_src, anch_rat, anch_cit, anch_lvl = _classify_anchor_with_evidence(
            d, req.profile, effective_conds, clinician_anchors
        )
        is_hub = (
            score_by_inn[d.inn_en] >= hub_threshold
            and (
                (tier == "modifiable")
                if strictly_modifiable_scores
                else (tier != "protected_anchor" or not modifiable_scores)
            )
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
        all_drug_options = _simulate_drug_options(
            source_drug=d,
            baseline_drugs=drugs,
            baseline_sim=baseline_sim,
            active_disease_codes=active_disease_codes,
            profile=req.profile,
            biogeog_group=biogeog,
            lang=lang,
            excluded_inns=excluded_inns,
            sim_cache=sim_cache,
            active_condition_ids=effective_conds,
            trace_ledger=trace_ledger,
            preferred_local_inns=preferred_local_inns,
            stocked_local_inns=stocked_local_inns,
            active_lens_id=req.decision_lens,
            external_condition_lines=req.external_condition_lines,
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
                anchor_source=anch_src,
                anchor_evidence_rationale_es=anch_rat,
                anchor_evidence_citation_es=anch_cit,
                anchor_evidence_level=anch_lvl,
                conflict_score=score_by_inn[d.inn_en],
                conflict_degree=deg_by_inn[d.inn_en],
                is_conflict_hub=is_hub,
                active_alert_summaries_es=baseline_sim.alert_labels_by_drug.get(d.inn_en, [])[:5],
                options=all_drug_options[:7],
                extended_viable_options=all_drug_options[7:],
                total_viable_count=len(all_drug_options),
            )
        )

    tier_sort = {"modifiable": 0, "caution_specialist": 1, "protected_anchor": 2}
    drug_groups.sort(
        key=lambda g: (
            0 if g.is_conflict_hub else 1,
            tier_sort.get(g.anchor_protection_tier, 2),
            -g.conflict_score,
            g.drug_inn_es,
        )
    )
    group_by_inn = {g.drug_inn_en: g for g in drug_groups}

    # Precompute Layer-1 baseline exposures ONCE per request (eliminates ~86x O(N^2) redundant computations!)
    baseline_exposures = compute_coupled_exposures(drugs, req.profile)

    # Build canonical Problem 1..N ledger + Graph Explanation + Default 100% Integral Bundle
    conflict_problems, option_by_id, edge_to_problem_id = _build_conflict_problems(
        baseline_drugs=drugs,
        baseline_sim=baseline_sim,
        drug_groups=drug_groups,
        profile=req.profile,
        biogeog_group=biogeog,
        lang=lang,
        active_disease_codes=active_disease_codes,
        excluded_inns=excluded_inns,
        sim_cache=sim_cache,
        baseline_exposures=baseline_exposures,
        active_condition_ids=effective_conds,
        active_lens_id=req.decision_lens,
        external_condition_lines=req.external_condition_lines,
    )
    graph_explanation = _build_graph_explanation(
        problems=conflict_problems,
        drug_groups=drug_groups,
        organ_load=baseline_sim.organ_load,
    )
    default_full_bundle = (
        _solve_default_full_bundle(
            problems=conflict_problems,
            option_by_id=option_by_id,
            baseline_drugs=drugs,
            baseline_sim=baseline_sim,
            group_by_inn=group_by_inn,
            profile=req.profile,
            biogeog_group=biogeog,
            lang=lang,
            active_disease_codes=active_disease_codes,
            sim_cache=sim_cache,
            baseline_exposures=baseline_exposures,
            active_lens_id=req.decision_lens,
        )
        if conflict_problems
        else None
    )

    custom_verified_bundle: FullResolutionBundle | None = None
    if req.selected_problem_options and conflict_problems:
        custom_verified_bundle = _verify_selection_bundle(
            bundle_id="bundle:custom_clinician",
            selected_map=dict(req.selected_problem_options),
            problems=conflict_problems,
            option_by_id=option_by_id,
            baseline_drugs=drugs,
            baseline_sim=baseline_sim,
            group_by_inn=group_by_inn,
            profile=req.profile,
            biogeog_group=biogeog,
            lang=lang,
            is_custom=True,
            active_disease_codes=active_disease_codes,
            sim_cache=sim_cache,
            baseline_exposures=baseline_exposures,
            active_lens_id=req.decision_lens,
        )

    # Reuse VoI minimax-safe `effective_conds` computed before Level-1 uniformly for Portfolio & Level-2
    portfolio_conds: list[ClinicalConditionCode] = list(effective_conds)

    # Pieza B (Ola 2 · v2.34.0): Joint Disease-Line Portfolio Optimizer (AND/OR multi-drug lines + 34-country availability + 5D Pareto)
    base_drug_by_inn = {d.inn_en: d for d in drugs}

    def _eval_portfolio_inns(inns_list: list[str]) -> SimulatedAlertCounts:
        sim_drugs = [
            (base_drug_by_inn[inn] if inn in base_drug_by_inn else _make_normalized_drug(inn, lang))
            for inn in inns_list
            if inn in base_drug_by_inn or inn in DRUG_BY_INN_EN
        ]
        if not sim_drugs:
            return SimulatedAlertCounts()
        return _evaluate_regimen_snapshot(sim_drugs, req.profile, biogeog, lang, sim_cache=sim_cache).counts

    portfolio_opt = run_portfolio_line_optimization(
        baseline_drugs=drugs,
        baseline_counts=baseline_sim.counts,
        conflict_inns=set(deg_by_inn.keys()),
        active_condition_ids=portfolio_conds,
        profile=req.profile,
        excluded_inns=excluded_inns,
        eval_regimen_inns_fn=_eval_portfolio_inns,
        minimax_safe_note_es=minimax_safe_note,
        max_portfolios=3,
        preferred_local_inns=preferred_local_inns,
        stocked_inns=stocked_local_inns or None,
        strict_arsenal_whitelist=strict_arsenal_whitelist,
        institution_label_es=institution_label_es,
        cima_shortage_inns=cima_shortage_inns,
        external_condition_lines=req.external_condition_lines,
    )

    # Pieza C (Ola 3 · v2.35.0): 3-Level Confidence Tagging + QuickXplain MUS/MCS + Level-2 Validated Family x Local Availability + 3-Corner Pareto
    mus_dead_end_count = 0
    for p in conflict_problems:
        # 1. Enrich every ProblemResolutionOption with multilevel local availability & explicit confidence_level
        for opt in p.options:
            cand_inn = opt.replacement_drug_inn_en or opt.source_drug_inn_en
            if cand_inn and not cand_inn.startswith("__syndrome__:"):
                is_replacement = bool(opt.replacement_drug_inn_en)
                av = resolve_multilevel_availability(
                    cand_inn,
                    req.profile.country_iso2,
                    req.profile.care_setting,
                    excluded_inns=excluded_inns if is_replacement else set(),
                    preferred_local_inns=preferred_local_inns,
                    stocked_inns=stocked_local_inns or None,
                    strict_arsenal_whitelist=strict_arsenal_whitelist if is_replacement else False,
                    institution_label_es=institution_label_es,
                    cima_shortage_inns=cima_shortage_inns,
                    nutritional_flags=req.profile.nutritional_flags,
                )
                opt.local_availability_level = av.level
                if (
                    av.is_cima_shortage
                    or av.is_user_formulary_preferred
                    or av.is_user_formulary_stocked
                    or av.is_outside_strict_whitelist
                    or av.source_kind == "matrix_7_countries"
                ):
                    opt.local_access_badge_es = av.badge_es
            if opt.action_type == "monitor_keep":
                opt.confidence_level = "level_3_irreducible_mus"
            elif opt.epistemic_layer == "E1_DIRECT":
                opt.confidence_level = "level_1_guideline_mbe"
            else:
                opt.confidence_level = "level_2_family_local"

        # 2. Trigger QuickXplain MUS/MCS + Level-2 Family Fallback + 3-Corner Pareto on dead-ends / scarcity / anchor-locked / non-L1 problems
        has_active_l1_switch = any(
            o.action_type in ("switch_drug", "formulation_switch", "add_enabler", "add_prophylaxis", "dose_adjust", "schedule_space", "deprescribe", "pause_temporary")
            and o.epistemic_layer == "E1_DIRECT"
            and o.preserves_pathology_coverage
            and (o.local_availability_level not in ("not_available", "supply_shortage_active"))
            for o in p.options
        )
        needs_mus_and_l2 = bool(
            p.dead_end_reason_code
            or p.resolvability in ("irreducible_anchor_monitoring", "monitoring_alternatives_exhausted")
            or not has_active_l1_switch
        )
        if needs_mus_and_l2 and p.involved_drug_inns_en:
            # Prefer a modifiable involved drug over a protected anchor when selecting primary_src for Level-2 / MUS!
            primary_src = next(
                (
                    i_inn
                    for i_inn in p.involved_drug_inns_en
                    if i_inn in group_by_inn and group_by_inn[i_inn].anchor_protection_tier == "modifiable"
                ),
                next(
                    (
                        i_inn
                        for i_inn in p.involved_drug_inns_en
                        if i_inn in group_by_inn and group_by_inn[i_inn].anchor_protection_tier != "protected_anchor"
                    ),
                    p.involved_drug_inns_en[0],
                ),
            )
            mus_cert = compute_quickxplain_mus_certificate(
                problem=p,
                source_inn=primary_src,
                baseline_drugs=drugs,
                active_condition_ids=portfolio_conds,
                profile=req.profile,
                excluded_inns=excluded_inns,
                preferred_local_inns=preferred_local_inns,
                stocked_inns=stocked_local_inns or None,
                strict_arsenal_whitelist=strict_arsenal_whitelist,
                institution_label_es=institution_label_es,
                cima_shortage_inns=cima_shortage_inns,
            )
            l2_cands = compute_level2_family_local_fallback(
                problem=p,
                source_inn=primary_src,
                baseline_drugs=drugs,
                baseline_sim_counts=baseline_sim.counts,
                baseline_alert_keys=baseline_sim.all_alert_keys,
                active_condition_ids=portfolio_conds,
                profile=req.profile,
                biogeog_group=biogeog,
                lang=lang,
                excluded_inns=excluded_inns,
                preferred_local_inns=preferred_local_inns,
                stocked_inns=stocked_local_inns or None,
                strict_arsenal_whitelist=strict_arsenal_whitelist,
                institution_label_es=institution_label_es,
                cima_shortage_inns=cima_shortage_inns,
                evaluate_snapshot_fn=_evaluate_regimen_snapshot,
                sim_cache=sim_cache,
                max_candidates=3,
            )
            p.mus_certificate = mus_cert
            p.level2_family_fallback = l2_cands
            p.three_corner_pareto = build_three_corner_pareto(
                problem=p,
                source_inn=primary_src,
                mus_cert=mus_cert,
                level2_candidates=l2_cands,
                profile=req.profile,
                excluded_inns=excluded_inns,
            )
            p.confidence_level = classify_problem_confidence_level(p, l2_cands)
            if p.confidence_level == "level_3_irreducible_mus" or mus_cert.is_unsatisfiable:
                mus_dead_end_count += 1
        else:
            p.confidence_level = classify_problem_confidence_level(p, [])

    show_graph = len(drug_groups) >= 2
    conflict_graph = (
        _build_conflict_graph_and_paths(
            baseline_drugs=drugs,
            baseline_sim=baseline_sim,
            drug_groups=drug_groups,
            profile=req.profile,
            biogeog_group=biogeog,
            lang=lang,
            sim_cache=sim_cache,
            edge_to_problem_id=edge_to_problem_id,
            default_full_bundle=default_full_bundle,
            active_condition_ids=effective_conds,
            clinician_anchors=clinician_anchors,
        )
        if (include_graph and show_graph)
        else None
    )

    if show_graph:
        best_path = conflict_graph.optimal_paths[0] if (conflict_graph and conflict_graph.optimal_paths) else None
        headline = (
            f"Grafo de Conflictos activo ({len(drug_groups)} fármacos · {len(conflict_problems)} problema(s)): "
            + (
                f"solución integral cubre {len(conflict_problems)}/{len(conflict_problems)} con {default_full_bundle.minimal_steps_count} ajuste(s)."
                if default_full_bundle
                else (
                    f"mejor ruta reduce {best_path.risk_reduction_pct} % la carga de riesgo ({best_path.title_es})."
                    if best_path
                    else "revisa las opciones simuladas por nodo."
                )
            )
        )
    elif drug_groups:
        g0 = drug_groups[0]
        top0 = g0.options[0] if g0.options else None
        headline = (
            f"1 fármaco generando alertas ({g0.drug_inn_es}): "
            + (f"opción mejor posicionada → {top0.title_es} (−{top0.risk_reduction_pct} % riesgo)." if top0 else "revisa las alternativas disponibles.")
        )
    else:
        headline = f"{len(conflict_problems)} brecha(s) de seguridad detectada(s) en el esquema actual."

    # Scope visible CIMA shortage warnings to shortages explicitly passed or relevant to active drugs / evaluated swaps
    relevant_shortage_inns: set[str] = set(explicit_cima_shortage_inns)
    if cima_shortage_inns:
        active_inns = {d.inn_en for d in drugs}
        relevant_shortage_inns.update(active_inns & cima_shortage_inns)
        for grp in drug_groups:
            for opt in grp.options:
                if opt.replacement_drug_inn_en and opt.replacement_drug_inn_en in cima_shortage_inns:
                    relevant_shortage_inns.add(opt.replacement_drug_inn_en)
    cima_shortage_warnings_es: list[str] = [
        f"Desabastecimiento activo CIMA AEMPS (psum): "
        f"{(DRUG_BY_INN_EN[i].inn_es.split(' (')[0].strip() if i in DRUG_BY_INN_EN else i)} — "
        f"penalizado en el ranking de disponibilidad para España."
        for i in sorted(relevant_shortage_inns)
    ]

    # Build orthogonal MBE / Pascal Clínico Escalation Layer summary (v2.56.0 · 0 % PHI · No-SaMD)
    norm_ext_summary = normalize_external_condition_lines(
        req.external_condition_lines, {d.inn_en for d in drugs}, set(deg_by_inn.keys())
    )
    promoted_ext_ids: set[str] = set()
    internal_esc_rows: list[tuple[str, str, str, str, str, Any]] = []
    for p in conflict_problems:
        for opt in (*p.options, *p.extended_viable_options):
            if opt.escalation_source == "pascal_clinico_bridge" and opt.replacement_drug_inn_en:
                for ln in norm_ext_summary:
                    if opt.replacement_drug_inn_en in ln.required_inns_en:
                        promoted_ext_ids.add(ln.line_id)
            elif opt.escalation_source in ("internal_mbe_guideline", "curated_domain_ladder") and opt.replacement_drug_inn_en:
                internal_esc_rows.append(
                    (
                        opt.source_drug_inn_en,
                        opt.replacement_drug_inn_en,
                        opt.escalation_line_tier or "2L",
                        opt.title_es,
                        opt.mbe_guideline_basis_es,
                        opt.escalation_source,
                    )
                )
    portfolio_ext_ids: set[str] = set()
    if portfolio_opt is not None:
        for pf in portfolio_opt.portfolios:
            for tr in pf.transitions:
                if tr.line_id.startswith("ext_pc:"):
                    for ln in norm_ext_summary:
                        if ln.line_id[:48] in tr.line_id:
                            portfolio_ext_ids.add(ln.line_id)
    matched_gids_esc: list[str] = []
    for cid in effective_conds:
        c_sp = CLINICAL_CONDITION_SPECS.get(cid)
        if c_sp:
            for g_i in c_sp.guideline_ids:
                if g_i not in matched_gids_esc:
                    matched_gids_esc.append(g_i)
    for dc in active_disease_codes:
        for g_i in _DISEASE_TO_GUIDELINE_IDS.get(dc, ()):
            if g_i not in matched_gids_esc:
                matched_gids_esc.append(g_i)
    has_dead_end_or_passive = bool(
        mus_dead_end_count > 0
        or (
            default_full_bundle is not None
            and default_full_bundle.problems_actively_resolved_count == 0
            and default_full_bundle.total_problems_count > 0
        )
    )
    mbe_escalation_summary = build_mbe_escalation_layer_summary(
        norm_external_lines=norm_ext_summary,
        promoted_external_line_ids=promoted_ext_ids,
        portfolio_external_line_ids=portfolio_ext_ids,
        internal_escalations=internal_esc_rows,
        matched_guideline_ids=matched_gids_esc,
        has_dead_end_or_passive=has_dead_end_or_passive,
    )

    resp = RegimenOptimizeResponse(
        lang=lang,
        alert_drug_count=len(drug_groups),
        show_conflict_graph=show_graph,
        inferred_disease_codes=active_disease_codes,
        active_disease_labels_es=active_disease_labels,
        resolved_condition_codes=active_condition_ids,
        active_condition_labels_es=active_condition_labels,
        excluded_candidates=excluded_items,
        suppressed_candidates_trace=trace_ledger.items,
        patient_state_tags_es=state_tags,
        baseline_alerts=baseline_sim.counts,
        headline_es=headline,
        drug_groups=drug_groups,
        conflict_graph=conflict_graph,
        organ_load_before=baseline_sim.organ_load,
        conflict_problems=conflict_problems,
        graph_explanation=graph_explanation,
        default_full_bundle=default_full_bundle,
        custom_verified_bundle=custom_verified_bundle,
        disambiguation_prompts=voi_prompts,
        portfolio_optimization=portfolio_opt,
        cima_shortage_warnings_es=cima_shortage_warnings_es,
        local_formulary_overlay_active=overlay_active,
        mus_dead_end_count=mus_dead_end_count,
        external_condition_lines_count=len(req.external_condition_lines or []),
        active_lens_id=req.decision_lens,
        available_lenses=get_available_lens_descriptors(),
        adr_tolerability_before=evaluate_adr_tolerability_clusters([d.inn_en for d in drugs], req.profile),
        clinician_anchor_inns=sorted(clinician_anchors),
        mbe_escalation_layer=mbe_escalation_summary,
    )
    return resp, drugs, baseline_sim, conflict_problems, option_by_id, group_by_inn, biogeog, lang, sim_cache


def run_regimen_optimization(req: RegimenOptimizeRequest) -> RegimenOptimizeResponse:
    """Run deterministic regimen simulation, per-problem integral resolution, and conflict-graph solver."""
    rt_token = _OPT_RT_CACHES.set(_OptimizerRuntimeCaches())
    try:
        resp, *_ = _run_optimization_core(req, include_graph=True)
        return resp
    finally:
        _OPT_RT_CACHES.reset(rt_token)


def verify_custom_resolution_bundle(req: RegimenOptimizeRequest) -> FullResolutionBundle:
    """Live verification endpoint for POST /api/v1/optimize-regimen/verify-bundle (cross-clash + auto-repair)."""
    rt_token = _OPT_RT_CACHES.set(_OptimizerRuntimeCaches())
    try:
        resp, drugs, baseline_sim, problems, option_by_id, group_by_inn, biogeog, lang, sim_cache = _run_optimization_core(
            req, include_graph=False
        )
        if resp.custom_verified_bundle is not None:
            return resp.custom_verified_bundle
        if baseline_sim is None:
            return FullResolutionBundle(
                bundle_id="bundle:empty",
                is_custom_selection=True,
                verification_status="verified_100pct_clean",
                status_badge_es="Sin conflictos activos",
                summary_es="No se detectaron conflictos activos en el esquema actual.",
                alerts_before=SimulatedAlertCounts(),
                alerts_after=SimulatedAlertCounts(),
            )
        return _verify_selection_bundle(
            bundle_id="bundle:custom_clinician",
            selected_map=dict(req.selected_problem_options or {}),
            problems=problems,
            option_by_id=option_by_id,
            baseline_drugs=drugs,
            baseline_sim=baseline_sim,
            group_by_inn=group_by_inn,
            profile=req.profile,
            biogeog_group=biogeog,
            lang=lang,
            is_custom=True,
            active_disease_codes=resp.inferred_disease_codes,
            sim_cache=sim_cache,
            active_lens_id=req.decision_lens,
        )
    finally:
        _OPT_RT_CACHES.reset(rt_token)
