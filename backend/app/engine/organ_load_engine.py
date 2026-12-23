"""Strictly Categorical Organ Convergence & Anti-Stigma 12-Domain Therapeutic Function Engine (v2.31.0).

GOVERNANCE, NO-SaMD & 0% PHI GUARANTEE:
- Zero 0-100 organ-stress numeric scores and zero diagnostic probabilities (passes FDA Non-Device CDS
  Jan 2026, EU MDR MDCG 2019-11 Rev. 1, and all 9 Governance CI Gates).
- Separates 3 biological organ roles explicitly so nephroprotective/cardioprotective/gastroprotective
  medications (e.g., Losartan, Enalapril, Empagliflozin) are NEVER mislabeled as "organ stress":
    1. `protective_routine_check`: Protective / beneficial therapy needing routine controls.
    2. `clearance_pathway`: Pharmacokinetic elimination/processing route (review dose if organ reduced).
    3. `additive_caution`: Direct toxicity, narrow-margin stacking, or synergistic risk.
- Maps 100% of the 1,170-INN Knowledge Cube into 12 plain-language, non-stigmatizing therapeutic
  domains (NEVER inferring scary/stigmatizing diagnoses like Cancer/HIV/Psychosis from a drug list).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.data.cyp_phenoconversion import (
    ENZYME_ROLES_BY_DRUG,
    HEPATIC_ALERTS_ES,
    PD_RISK_TAGS,
    RENAL_ALERTS_ES,
)
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES_MULTI
from app.data.hospital_safety_catalog import (
    AKI_DIRECT_NEPHROTOXINS,
    AKI_RAPID_ACCUMULATORS,
    CHILD_PUGH_BC_CONTRA_INNS,
    CHILD_PUGH_C_CONTRA_B_REDUCE_INNS,
    CHOLESTASIS_BILIARY_INNS,
    DOACS,
    HD_AVOID_OR_CONTRA_INNS,
    HD_DIALYZABLE_POST_DOSE_INNS,
    HEPARINS,
    HEPATIC_ENCEPHALOPATHY_PRECIPITANTS,
    HIGH_RISK_QTC_INNS,
    HYPOALBUMINEMIA_FREE_FRACTION_INNS,
    SGLT2_INHIBITORS,
    TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS,
    VKAS,
)
from app.data.hospital_stratum_adjustments import STRATUM_RULES_BY_INN
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.data.transversal_meta import TRANSVERSAL_META_BY_INN
from app.engine.burden_and_allergies import ACB_SCORE_BY_INN, SEDATIVE_BURDEN_INNS
from app.i18n.core import SupportedLang
from app.i18n.drug_names import get_drug_display_name
from app.schemas import (
    NormalizedDrug,
    OrganContributorDrug,
    OrganConvergenceBand,
    OrganConvergenceShift,
    OrganDrugRoleKind,
    OrganLoadProfile,
    OrganShiftStatus,
    OrganSystemConvergenceItem,
    OrganSystemId,
    PatientProfileInput,
)


# ---------------------------------------------------------------------------
# 1. Systemic-Safe Local / Topical Exclusion Filter (2-Layer Exact Guard)
# ---------------------------------------------------------------------------
_LOCAL_EXCLUDED_ATC_PREFIXES: tuple[str, ...] = (
    "D01AA", "D01AC", "D01AE", "D05AX", "D06AX05", "D06AX09", "D06BA", "D06BB",
    "D07A", "D10AD03", "D10AE", "D10AX", "D11AA", "D11AF", "D11AH01", "D11AH02", "D11AX11",
    "M02A", "C05AE03", "G01A", "P03A",
    "R01AA", "R01AC", "R01AD", "R03BA", "R03BB",
    "S01AA03", "S01AA17", "S01AA18", "S01AE03", "S01AE07", "S01BA", "S01EE",
    "S01FA04", "S01FA06", "S01GX", "S01LA", "S01XA", "S02", "S03",
)

_LOCAL_EXCLUDED_EXPLICIT_INNS: frozenset[str] = frozenset(TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS) | frozenset(
    {
        "diclofenac topical", "ketoconazole topical", "ciprofloxacin ophthalmic",
        "moxifloxacin ophthalmic", "erythromycin ophthalmic", "cyclosporine ophthalmic",
        "tacrolimus topical", "diltiazem topical", "salicylic acid topical",
        "aluminum chloride topical", "neomycin", "polymyxin b",
        "sodium hyaluronate ophthalmic", "capsaicin", "benzocaine", "prilocaine",
        "glycopyrronium", "umeclidinium", "aclidinium", "tiotropium", "ipratropium",
        "cyclopentolate", "tropicamide",
    }
)

_SYSTEMIC_EXCEPTIONS_NEVER_EXCLUDED: frozenset[str] = frozenset(
    {
        "terbinafine", "griseofulvin", "acitretin", "isotretinoin", "dupilumab",
        "abrocitinib", "afamelanotide", "fusidic acid", "minoxidil", "tretinoin",
        "phenylephrine", "pseudoephedrine", "acetazolamide", "miconazole",
        "tobramycin", "ofloxacin", "pilocarpine", "atropine",
        "calcium dobesilate", "horse chestnut", "diosmin",
    }
)

_OPHTHALMIC_SYSTEMIC_BB_INNS: frozenset[str] = frozenset({"timolol", "betaxolol", "carteolol"})


from functools import lru_cache


@lru_cache(maxsize=2048)
def is_local_non_systemic_drug(inn_en: str) -> bool:
    """Return True when a medication is strictly local/topical/inhaled and should not load systemic organs."""
    clean = (inn_en or "").strip().lower()
    if not clean or clean in _SYSTEMIC_EXCEPTIONS_NEVER_EXCLUDED:
        return False
    if clean in _LOCAL_EXCLUDED_EXPLICIT_INNS:
        return True
    entry = DRUG_BY_INN_EN.get(clean)
    if entry and entry.atc_code:
        atc = entry.atc_code.strip().upper()
        if any(atc.startswith(p) for p in _LOCAL_EXCLUDED_ATC_PREFIXES):
            return True
    return False


# ---------------------------------------------------------------------------
# 2. Anti-Stigma 12-Domain Therapeutic Function Taxonomy (1,170 / 1,170 INNs)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ClinicalDomainMeta:
    domain_id: str
    label_es: str
    short_es: str
    color_token: str  # muted categorical UI key: rose | teal | amber | sky | orange | indigo | emerald | violet | cyan | pink | slate | blue


CLINICAL_DOMAINS_12: dict[str, ClinicalDomainMeta] = {
    "cardiovascular_circulation": ClinicalDomainMeta(
        "cardiovascular_circulation", "Corazón, presión y circulación", "Cardiovascular", "rose"
    ),
    "metabolic_endocrine": ClinicalDomainMeta(
        "metabolic_endocrine", "Azúcar, tiroides y metabolismo", "Metabolismo", "teal"
    ),
    "digestive_gi": ClinicalDomainMeta(
        "digestive_gi", "Estómago y digestión", "Digestivo", "amber"
    ),
    "respiratory_allergy": ClinicalDomainMeta(
        "respiratory_allergy", "Respiración y alergias", "Respiratorio", "sky"
    ),
    "pain_inflammation_msk": ClinicalDomainMeta(
        "pain_inflammation_msk", "Dolor, inflamación y articulaciones", "Dolor / MSK", "orange"
    ),
    "nervous_system_wellbeing": ClinicalDomainMeta(
        "nervous_system_wellbeing", "Sistema nervioso, descanso y bienestar emocional", "Sistema nervioso", "indigo"
    ),
    "infection_antimicrobial": ClinicalDomainMeta(
        "infection_antimicrobial", "Infecciones (antibióticos y antivirales)", "Infecciones", "emerald"
    ),
    "immune_specialized_therapy": ClinicalDomainMeta(
        "immune_specialized_therapy", "Defensas, inmunidad y terapias de especialidad", "Inmune / Espec.", "violet"
    ),
    "urinary_reproductive_health": ClinicalDomainMeta(
        "urinary_reproductive_health", "Salud urinaria, hormonal y reproductiva", "Urinario / Horm.", "cyan"
    ),
    "skin_eyes_ears": ClinicalDomainMeta(
        "skin_eyes_ears", "Piel, ojos y oídos", "Piel / Ojos", "pink"
    ),
    "blood_minerals_supplements": ClinicalDomainMeta(
        "blood_minerals_supplements", "Sangre, vitaminas, minerales y suplementos", "Sangre / Supl.", "slate"
    ),
    "hospital_emergency_support": ClinicalDomainMeta(
        "hospital_emergency_support", "Soporte hospitalario y procedimientos", "Hospital / UCI", "blue"
    ),
}

_PURPOSE_CODE_TO_DOMAIN: dict[str, str] = {
    "hypertension_hf": "cardiovascular_circulation",
    "dyslipidemia_cv": "cardiovascular_circulation",
    "antiplatelet_cv": "cardiovascular_circulation",
    "anticoagulation": "cardiovascular_circulation",
    "arrhythmia": "cardiovascular_circulation",
    "diabetes": "metabolic_endocrine",
    "hypothyroidism": "metabolic_endocrine",
    "thyroid": "metabolic_endocrine",
    "osteoporosis": "metabolic_endocrine",
    "gout": "metabolic_endocrine",
    "gerd_ulcer": "digestive_gi",
    "gastroprotection": "digestive_gi",
    "h_pylori": "digestive_gi",
    "allergy_asthma": "respiratory_allergy",
    "asthma_copd": "respiratory_allergy",
    "allergy_rhinitis": "respiratory_allergy",
    "pain_inflammation": "pain_inflammation_msk",
    "neuropathic_pain": "pain_inflammation_msk",
    "migraine_prevent": "nervous_system_wellbeing",
    "depression_anxiety": "nervous_system_wellbeing",
    "sleep_anxiety": "nervous_system_wellbeing",
    "sleep_insomnia": "nervous_system_wellbeing",
    "psychosis_mood": "nervous_system_wellbeing",
    "epilepsy_neuralgia": "nervous_system_wellbeing",
    "infection_acute": "infection_antimicrobial",
    "oncology_transplant": "immune_specialized_therapy",
    "autoimmune_rheum": "immune_specialized_therapy",
    "nausea": "digestive_gi",
    "prostate": "urinary_reproductive_health",
    "contraception": "urinary_reproductive_health",
    "contraception_hormone": "urinary_reproductive_health",
    "mineral_supplement": "blood_minerals_supplements",
    "vitamin_supplement": "blood_minerals_supplements",
}

_ATC_L4_DOMAIN_OVERRIDES: tuple[tuple[str, str], ...] = (
    ("N01A", "hospital_emergency_support"),
    ("N01B", "pain_inflammation_msk"),
    ("M04AC", "pain_inflammation_msk"),
    ("M04AA", "metabolic_endocrine"),
    ("M04AB", "metabolic_endocrine"),
    ("M04AX", "metabolic_endocrine"),
    ("V03AE", "metabolic_endocrine"),
    ("V03AH", "metabolic_endocrine"),
    ("V03AC", "blood_minerals_supplements"),
    ("V03AX03", "infection_antimicrobial"),
    ("V03AB", "hospital_emergency_support"),
    ("V03AF", "hospital_emergency_support"),
    ("V03AN", "hospital_emergency_support"),
)

_ATC_L2_DOMAIN_MAP: dict[str, str] = {
    "B01": "cardiovascular_circulation",
    "C01": "cardiovascular_circulation",
    "C02": "cardiovascular_circulation",
    "C03": "cardiovascular_circulation",
    "C04": "cardiovascular_circulation",
    "C05": "cardiovascular_circulation",
    "C07": "cardiovascular_circulation",
    "C08": "cardiovascular_circulation",
    "C09": "cardiovascular_circulation",
    "C10": "cardiovascular_circulation",
    "A08": "metabolic_endocrine",
    "A10": "metabolic_endocrine",
    "A16": "metabolic_endocrine",
    "H01": "metabolic_endocrine",
    "H03": "metabolic_endocrine",
    "H04": "metabolic_endocrine",
    "H05": "metabolic_endocrine",
    "M05": "metabolic_endocrine",
    "A01": "digestive_gi",
    "A02": "digestive_gi",
    "A03": "digestive_gi",
    "A04": "digestive_gi",
    "A05": "digestive_gi",
    "A06": "digestive_gi",
    "A07": "digestive_gi",
    "A09": "digestive_gi",
    "R01": "respiratory_allergy",
    "R03": "respiratory_allergy",
    "R05": "respiratory_allergy",
    "R06": "respiratory_allergy",
    "R07": "respiratory_allergy",
    "M01": "pain_inflammation_msk",
    "M02": "pain_inflammation_msk",
    "M03": "pain_inflammation_msk",
    "M09": "pain_inflammation_msk",
    "N02": "pain_inflammation_msk",
    "H02": "pain_inflammation_msk",
    "N03": "nervous_system_wellbeing",
    "N04": "nervous_system_wellbeing",
    "N05": "nervous_system_wellbeing",
    "N06": "nervous_system_wellbeing",
    "N07": "nervous_system_wellbeing",
    "J01": "infection_antimicrobial",
    "J02": "infection_antimicrobial",
    "J04": "infection_antimicrobial",
    "J05": "infection_antimicrobial",
    "P01": "infection_antimicrobial",
    "P02": "infection_antimicrobial",
    "J06": "immune_specialized_therapy",
    "J07": "immune_specialized_therapy",
    "L01": "immune_specialized_therapy",
    "L02": "immune_specialized_therapy",
    "L03": "immune_specialized_therapy",
    "L04": "immune_specialized_therapy",
    "B06": "immune_specialized_therapy",
    "G01": "urinary_reproductive_health",
    "G02": "urinary_reproductive_health",
    "G03": "urinary_reproductive_health",
    "G04": "urinary_reproductive_health",
    "D01": "skin_eyes_ears",
    "D02": "skin_eyes_ears",
    "D03": "skin_eyes_ears",
    "D04": "skin_eyes_ears",
    "D05": "skin_eyes_ears",
    "D06": "skin_eyes_ears",
    "D07": "skin_eyes_ears",
    "D08": "skin_eyes_ears",
    "D09": "skin_eyes_ears",
    "D10": "skin_eyes_ears",
    "D11": "skin_eyes_ears",
    "S01": "skin_eyes_ears",
    "S02": "skin_eyes_ears",
    "S03": "skin_eyes_ears",
    "P03": "skin_eyes_ears",
    "A11": "blood_minerals_supplements",
    "A12": "blood_minerals_supplements",
    "A13": "blood_minerals_supplements",
    "B02": "blood_minerals_supplements",
    "B03": "blood_minerals_supplements",
    "B05": "blood_minerals_supplements",
    "V06": "blood_minerals_supplements",
    "V03": "hospital_emergency_support",
}

_CROSS_CUTTING_SAFETY_GUIDELINES: frozenset[str] = frozenset(
    {
        "pgx_cpic_fda_aemps",
        "pediatrics_acute_stewardship_who_aap",
        "ckd_kdigo_2024",
        "ambulatory_thyroid_gout_geriatrics",
    }
)

_HIGH_AMBIGUITY_MULTI_USE_HINTS_ES: dict[str, str] = {
    "amitriptyline": "Uso versátil en ficha técnica (dolor nervioso, migraña o ánimo/descanso) — confirma tu indicación con tu médico.",
    "duloxetine": "Uso versátil en ficha técnica (dolor neuropático/muscular o ánimo/ansiedad) — confirma tu indicación con tu médico.",
    "pregabalin": "Uso versátil en ficha técnica (dolor nervioso, ansiedad o control neurológico) — confirma tu indicación con tu médico.",
    "gabapentin": "Uso versátil en ficha técnica (dolor nervioso o control neurológico) — confirma tu indicación con tu médico.",
    "mycophenolate": "Uso de especialidad (protección de trasplante o control del sistema inmune) — nunca suspender sin especialista.",
    "azathioprine": "Uso de especialidad (control del sistema inmune o trasplante) — nunca suspender sin especialista.",
    "methotrexate": "Uso versátil (articulaciones/piel o protocolos de especialidad) — respetar estrictamente la pauta indicada.",
    "propranolol": "Uso versátil (presión/ritmo cardíaco, migraña o temblor) — confirma tu indicación con tu médico.",
    "spironolactone": "Uso versátil (presión/corazón o equilibrio hormonal) — confirma tu indicación con tu médico.",
    "empagliflozin": "Uso versátil (azúcar, protección cardíaca o protección renal) — confirma tu indicación con tu médico.",
    "dapagliflozin": "Uso versátil (azúcar, protección cardíaca o protección renal) — confirma tu indicación con tu médico.",
    "quetiapine": "Uso versátil en salud del sistema nervioso y descanso — confirma la dosis e indicación con tu médico.",
    "tamsulosin": "Uso urinario (vías urinarias o próstata) — confirma tu indicación con tu médico.",
    "colchicine": "Uso versátil (inflamación articular/gota o pericardio/corazón) — confirma tu indicación con tu médico.",
    "metformin": "Uso metabólico habitual (control glucémico u otras indicaciones metabólicas) — confirma tu indicación con tu médico.",
}


def classify_drug_clinical_domain(
    inn_en: str,
    purpose_code: str | None = None,
    purpose_user_declared: bool = False,
) -> tuple[ClinicalDomainMeta, bool, str | None]:
    """Deterministically map any Cube INN (1,170/1,170) to 1 of 12 non-stigmatizing clinical domains.

    Returns `(domain_meta, is_multi_indication, multi_indication_hint_es)`.
    """
    clean = (inn_en or "").strip().lower()
    entry = DRUG_BY_INN_EN.get(clean)
    domain_id: str | None = None

    # 1. Explicit user-declared purpose wins
    if purpose_user_declared and purpose_code and purpose_code in _PURPOSE_CODE_TO_DOMAIN:
        domain_id = _PURPOSE_CODE_TO_DOMAIN[purpose_code]

    # 2. Supplements -> blood_minerals_supplements
    if domain_id is None and entry and entry.product_category == "supplement":
        domain_id = "blood_minerals_supplements"

    # 3. Deterministic ATC-L4 / ATC-L2 waterfall (100% medication coverage)
    if domain_id is None and entry and entry.atc_code:
        atc = entry.atc_code.strip().upper()
        for pref, did in _ATC_L4_DOMAIN_OVERRIDES:
            if atc.startswith(pref):
                domain_id = did
                break
        if domain_id is None and len(atc) >= 3:
            domain_id = _ATC_L2_DOMAIN_MAP.get(atc[:3])

    if domain_id is None:
        domain_id = "blood_minerals_supplements" if (entry and entry.product_category == "supplement") else "hospital_emergency_support"

    meta = CLINICAL_DOMAINS_12[domain_id]

    # Multi-indication detection (excluding cross-cutting safety/PGx guidelines)
    is_multi = False
    hint_es: str | None = None
    if not purpose_user_declared:
        if clean in _HIGH_AMBIGUITY_MULTI_USE_HINTS_ES:
            is_multi = True
            hint_es = _HIGH_AMBIGUITY_MULTI_USE_HINTS_ES[clean]
        else:
            roles = [
                r for r in DRUG_GUIDELINE_ROLES_MULTI.get(clean, ())
                if getattr(r, "guideline_id", "") not in _CROSS_CUTTING_SAFETY_GUIDELINES
            ]
            tmeta = TRANSVERSAL_META_BY_INN.get(clean)
            if len({getattr(r, "guideline_id", "") for r in roles}) >= 2 or (tmeta and len(tmeta.default_indications) >= 2):
                is_multi = True
                hint_es = "Este medicamento puede indicarse para distintos usos habituales en ficha técnica — confirma tu indicación con tu médico."

    return meta, is_multi, hint_es


# ---------------------------------------------------------------------------
# 3. Categorical Organ Convergence Engine (5 Core + 1 Conditional · 3 Roles)
# ---------------------------------------------------------------------------
_RAAS_BLOCKER_INNS: frozenset[str] = frozenset(
    {
        "enalapril", "lisinopril", "ramipril", "captopril", "perindopril", "benazepril",
        "quinapril", "trandolapril", "losartan", "valsartan", "candesartan", "irbesartan",
        "telmisartan", "olmesartan", "azilsartan", "sacubitril/valsartan", "aliskiren",
    }
)
_RENAL_PROTECTIVE_INNS: frozenset[str] = _RAAS_BLOCKER_INNS | frozenset(SGLT2_INHIBITORS) | frozenset({"finerenone"})
_HEPATIC_PROTECTIVE_INNS: frozenset[str] = frozenset({"ursodeoxycholic acid", "entecavir", "tenofovir alafenamide"})
_CARDIAC_PROTECTIVE_BB_INNS: frozenset[str] = frozenset({"bisoprolol", "carvedilol", "metoprolol", "nebivolol"})
_GI_PROTECTIVE_INNS: frozenset[str] = frozenset(
    {
        "omeprazole", "esomeprazole", "pantoprazole", "rabeprazole", "lansoprazole",
        "dexlansoprazole", "ilaprazole", "fexuprazan", "vonoprazan", "tegoprazan",
        "famotidine", "misoprostol", "sucralfate",
    }
)
_CNS_PROCHOLINERGIC_INNS: frozenset[str] = frozenset({"donepezil", "rivastigmine", "galantamine"})
_HEME_PROTECTIVE_INNS: frozenset[str] = frozenset(
    {"folic acid", "calcium folinate", "vitamin b12", "ferrous sulfate", "hydroxocobalamin"}
)
_HEME_IMMUNE_MAINTENANCE_INNS: frozenset[str] = frozenset(
    {"mycophenolate", "tacrolimus", "cyclosporine", "sirolimus", "everolimus", "azathioprine", "methotrexate", "leflunomide"}
)
_SYSTEMIC_NSAID_INNS: frozenset[str] = frozenset(
    {
        "ibuprofen", "naproxen", "diclofenac", "ketorolac", "meloxicam", "celecoxib",
        "etoricoxib", "indomethacin", "ketoprofen", "piroxicam", "aceclofenac",
        "dexketoprofen", "lornoxicam", "dexibuprofen", "mefenamic acid", "loxoprofen",
        "etodolac", "nabumetone", "sulindac", "acemetacin",
    }
)
_ANTIPLATELET_INNS: frozenset[str] = frozenset({"clopidogrel", "prasugrel", "ticagrelor", "aspirin", "dipyridamole", "cilostazol"})
_ANTICOAG_ALL_INNS: frozenset[str] = frozenset(VKAS) | frozenset(DOACS) | frozenset(HEPARINS) | frozenset({"fondaparinux"})
_RENAL_DIRECT_NEPHROTOX_ONLY: frozenset[str] = (frozenset(AKI_DIRECT_NEPHROTOXINS) - _RENAL_PROTECTIVE_INNS) | _SYSTEMIC_NSAID_INNS
from app.data.mechanistic_tensor import get_unified_renal_clearance_inns

_RENAL_CLEARANCE_CURATED: frozenset[str] = (
    frozenset(AKI_RAPID_ACCUMULATORS)
    | frozenset(HD_AVOID_OR_CONTRA_INNS)
    | frozenset(HD_DIALYZABLE_POST_DOSE_INNS)
    | frozenset(RENAL_ALERTS_ES.keys())
    | get_unified_renal_clearance_inns()
    | frozenset(
        inn for inn, spec in POSOLOGY_CURATED_TIER1.items()
        if spec.renal_max_daily_moderate_ckd is not None
        or spec.renal_max_daily_severe_ckd is not None
        or spec.renal_contra_severe_ckd
    )
    | frozenset(
        inn for inn, rules in STRATUM_RULES_BY_INN.items()
        if any(r.stratum_key in ("moderate_ckd", "severe_ckd", "aki_unstable", "hemodialysis", "crrt", "arc_hyperfiltration") for r in rules)
    )
) - _RENAL_PROTECTIVE_INNS

_HEPATIC_CLEARANCE_CURATED: frozenset[str] = (
    frozenset(CHILD_PUGH_C_CONTRA_B_REDUCE_INNS)
    | frozenset(CHOLESTASIS_BILIARY_INNS)
    | frozenset(HYPOALBUMINEMIA_FREE_FRACTION_INNS)
    | frozenset(HEPATIC_ALERTS_ES.keys())
    | frozenset(
        inn for inn, spec in POSOLOGY_CURATED_TIER1.items()
        if spec.hepatic_max_daily_dose is not None or spec.hepatic_contra_impaired
    )
)

_BAND_RANK: dict[OrganConvergenceBand, int] = {"habitual": 0, "vigilar": 1, "atencion": 2}
_BAND_LABELS_PATIENT: dict[OrganConvergenceBand, str] = {
    "habitual": "Trabajo habitual",
    "vigilar": "Conviene cuidar y controlar",
    "atencion": "Mayor atención · revisar en control",
}
_BAND_LABELS_CLINICAL: dict[OrganConvergenceBand, str] = {
    "habitual": "Habitual",
    "vigilar": "Vigilar",
    "atencion": "Atención",
}

_ORGAN_META: dict[OrganSystemId, tuple[str, str, str | None]] = {
    "renal": ("Riñones", "Riñón y eliminación renal", "egfr_creatinine"),
    "hepatic": ("Hígado", "Hígado y vía biliar", "liver_panel"),
    "cardiac_qtc": ("Corazón y ritmo", "Corazón y ritmo (QTc / conducción)", "qtc_ecg"),
    "gi_bleeding": ("Estómago y sangrado", "Mucosa GI y coagulación", "cbc_anc"),
    "cns_acb": ("Cerebro, sueño y equilibrio", "SNC, sedación y carga anticolinérgica (ACB)", None),
    "hematologic_immune": ("Sangre y defensas", "Sangre, médula ósea e inmunidad", "cbc_anc"),
}


def _short_es(drug: NormalizedDrug, lang: SupportedLang) -> str:
    return get_drug_display_name(drug.inn_en, drug.inn_es, lang).split(" (")[0].strip()


def _is_never_stop(drug: NormalizedDrug) -> bool:
    if drug.discontinuation_class in ("never_stop_abruptly", "complete_full_course"):
        return True
    tmeta = TRANSVERSAL_META_BY_INN.get(drug.inn_en)
    return bool(tmeta and tmeta.discontinuation_class in ("never_stop_abruptly", "complete_full_course"))


def evaluate_organ_load_profile(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    lang: SupportedLang = "es",
) -> OrganLoadProfile:
    """Compute strictly categorical 5+1 organ convergence profile (No-SaMD · 0% PHI · zero 0-100 scores)."""
    active_drugs = [d for d in drugs if d.resolved and not d.is_paused_by_md]
    systemic_drugs = [d for d in active_drugs if not is_local_non_systemic_drug(d.inn_en)]
    sys_inns = {d.inn_en for d in systemic_drugs}
    exposures = set(profile.exposures or [])
    met_flags = set(profile.metabolic_flags or [])
    nutr_flags = set(profile.nutritional_flags or [])
    is_older = profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult
    is_pediatric = profile.age_band == "0-17"

    # Pre-check regimen-level synergy flags
    has_raas = bool(sys_inns & _RAAS_BLOCKER_INNS)
    has_diuretic = any("diuretic" in PD_RISK_TAGS.get(inn, ()) for inn in sys_inns)
    has_nsaid = bool(sys_inns & _SYSTEMIC_NSAID_INNS)
    is_triple_whammy = has_raas and has_diuretic and has_nsaid
    brady_inns = {
        d.inn_en for d in active_drugs
        if (d.inn_en in _OPHTHALMIC_SYSTEMIC_BB_INNS or not is_local_non_systemic_drug(d.inn_en))
        and ("bradycardia_av_block" in PD_RISK_TAGS.get(d.inn_en, ()) or d.inn_en in _CARDIAC_PROTECTIVE_BB_INNS or d.inn_en in ("diltiazem", "verapamil", "digoxin", "ivabradine", "amiodarone"))
    }
    bleed_stack_inns = {
        d.inn_en for d in systemic_drugs
        if d.inn_en in _ANTICOAG_ALL_INNS
        or d.inn_en in _ANTIPLATELET_INNS
        or d.inn_en in _SYSTEMIC_NSAID_INNS
        or "corticosteroid" in PD_RISK_TAGS.get(d.inn_en, ())
        or "ssri" in PD_RISK_TAGS.get(d.inn_en, ())
    }
    has_gi_shield = bool(sys_inns & _GI_PROTECTIVE_INNS)
    total_acb = sum(ACB_SCORE_BY_INN.get(d.inn_en, 0) for d in systemic_drugs)
    sedative_inns = {
        d.inn_en for d in systemic_drugs
        if d.inn_en in SEDATIVE_BURDEN_INNS or "cns_depression" in PD_RISK_TAGS.get(d.inn_en, ())
    }
    has_opioid = any("opioid" in PD_RISK_TAGS.get(inn, ()) for inn in sys_inns)
    has_benzo = any("benzo" in PD_RISK_TAGS.get(inn, ()) for inn in sys_inns)
    serot_inns = {inn for inn in sys_inns if "serotonergic" in PD_RISK_TAGS.get(inn, ())}

    items: list[OrganSystemConvergenceItem] = []

    # ---- 1. RENAL ----
    renal_vuln = (
        profile.renal_status in ("moderate_ckd", "severe_ckd")
        or profile.renal_context != "none"
        or "hyperkalemia" in met_flags
    )
    renal_vuln_lbl = (
        "LRA / TFG inestable" if profile.renal_context == "aki_unstable"
        else ("Hemodiálisis / Diálisis" if profile.renal_context in ("hemodialysis", "peritoneal_dialysis")
        else ("TRRC / CRRT" if profile.renal_context == "crrt"
        else ("ERC severa (<30)" if profile.renal_status == "severe_ckd"
        else ("ERC moderada (30–59)" if profile.renal_status == "moderate_ckd"
        else ("Hiperkalemia (K+ alto)" if "hyperkalemia" in met_flags else None)))))
    )
    r_prot: list[OrganContributorDrug] = []
    r_clear: list[OrganContributorDrug] = []
    r_caut: list[OrganContributorDrug] = []
    has_renal_contra = False
    for d in systemic_drugs:
        inn = d.inn_en
        nm = _short_es(d, lang)
        ns = _is_never_stop(d)
        spec = POSOLOGY_CURATED_TIER1.get(inn)
        is_contra_here = bool(
            (profile.renal_status == "severe_ckd" and spec and spec.renal_contra_severe_ckd)
            or (profile.renal_context in ("hemodialysis", "peritoneal_dialysis") and inn in HD_AVOID_OR_CONTRA_INNS)
        )
        if is_contra_here:
            has_renal_contra = True
        if inn in _RENAL_PROTECTIVE_INNS:
            if profile.renal_context == "aki_unstable" or is_triple_whammy or ("hyperkalemia" in met_flags and inn in _RAAS_BLOCKER_INNS):
                r_caut.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="additive_caution", role_label_es="Cautela hemodinámica / K+ en contexto agudo", is_never_stop=ns))
            else:
                r_prot.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="protective_routine_check", role_label_es="Protege el riñón (control rutinario TFGe/K+)", is_never_stop=ns))
        elif is_contra_here or inn in _RENAL_DIRECT_NEPHROTOX_ONLY or "nephrotoxic" in PD_RISK_TAGS.get(inn, ()):
            r_caut.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="additive_caution", role_label_es="Exige cautela renal / posible carga hemodinámica", is_never_stop=ns))
        elif inn in _RENAL_CLEARANCE_CURATED:
            r_clear.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="clearance_pathway", role_label_es="Eliminación renal (verificar dosis según TFGe)", is_never_stop=ns))
        elif inn in ("almagate", "sucralfate") and renal_vuln:
            r_clear.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="clearance_pathway", role_label_es="Sales de Al³⁺/Mg²⁺ (precaución en ERC)", is_never_stop=ns))

    if has_renal_contra or is_triple_whammy or len(r_caut) >= 2 or (len(r_caut) >= 1 and renal_vuln) or (len(r_clear) >= 2 and renal_vuln):
        r_band: OrganConvergenceBand = "atencion"
    elif len(r_caut) == 1 or (len(r_clear) >= 1 and renal_vuln) or len(r_clear) >= 3:
        r_band = "vigilar"
    else:
        r_band = "habitual"
    r_all = [*r_caut, *r_clear, *r_prot]
    r_habits = (
        ["Mantener buena hidratación durante fiebre o diarrea y evitar sumar antiinflamatorios sin receta (ibuprofeno/naproxeno)."]
        if is_pediatric
        else [
            "Mantener hidratación diaria adecuada; si hay vómitos o diarrea intensa, consultar con tu equipo antes de repetir tomas.",
            "Evitar sumar antiinflamatorios de venta libre (ibuprofeno, naproxeno, ketorolaco) sin revisar compatibilidad.",
        ]
    )
    if r_prot and not r_caut:
        r_habits.insert(0, f"{', '.join(c.inn_es for c in r_prot[:2])} ayudan a proteger el riñón; sus controles de sangre son de rutina y no significan daño.")
    items.append(
        OrganSystemConvergenceItem(
            organ_id="renal",
            label_patient_es=_ORGAN_META["renal"][0],
            label_clinical_es=_ORGAN_META["renal"][1],
            band=r_band,
            band_label_patient_es=_BAND_LABELS_PATIENT[r_band],
            band_label_clinical_es=_BAND_LABELS_CLINICAL[r_band],
            profile_vulnerability_active=renal_vuln,
            vulnerability_label_es=renal_vuln_lbl,
            protective_count=len(r_prot),
            clearance_count=len(r_clear),
            caution_count=len(r_caut),
            contributors=r_all,
            patient_care_habits_es=r_habits[:3],
            caregiver_watch_signs_es=["Disminución marcada de la orina", "Hinchazón nueva de tobillos o fatiga inusual"],
            clinical_note_es=(
                f"{len(r_caut)} fármaco(s) de cautela renal, {len(r_clear)} dependiente(s) de depuración renal y {len(r_prot)} nefroprotector(es)."
                + (f" Estrato activo: {renal_vuln_lbl}." if renal_vuln_lbl else "")
            ),
            linked_lab_exam_id=_ORGAN_META["renal"][2],
            has_never_stop_drug=any(c.is_never_stop for c in r_all),
        )
    )

    # ---- 2. HEPATIC ----
    hep_vuln = (
        profile.hepatic_status == "impaired"
        or profile.hepatic_child_pugh != "none"
        or "hypoalbuminemia_malnutrition" in nutr_flags
        or "alcohol" in exposures
    )
    hep_vuln_lbl = (
        f"Cirrosis {profile.hepatic_child_pugh.replace('_', ' ').title()}" if profile.hepatic_child_pugh in ("child_a", "child_b", "child_c")
        else ("Colestasis / Falla hepática aguda" if profile.hepatic_child_pugh == "acute_cholestatic"
        else ("Alteración hepática" if profile.hepatic_status == "impaired"
        else ("Hipoalbuminemia / Desnutrición" if "hypoalbuminemia_malnutrition" in nutr_flags
        else ("Consumo de alcohol" if "alcohol" in exposures else None))))
    )
    h_prot: list[OrganContributorDrug] = []
    h_clear: list[OrganContributorDrug] = []
    h_caut: list[OrganContributorDrug] = []
    for d in systemic_drugs:
        inn = d.inn_en
        nm = _short_es(d, lang)
        ns = _is_never_stop(d)
        tags = PD_RISK_TAGS.get(inn, ())
        has_cyp = any(r.role == "substrate" and r.strength in ("sensitive", "major") for r in ENZYME_ROLES_BY_DRUG.get(inn, ()))
        if inn in _HEPATIC_PROTECTIVE_INNS:
            h_prot.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="protective_routine_check", role_label_es="Protege/apoya la vía hepática (control de rutina)", is_never_stop=ns))
        elif (
            "hepatotoxic" in tags
            or (profile.hepatic_child_pugh in ("child_b", "child_c") and (inn in CHILD_PUGH_BC_CONTRA_INNS or inn in HEPATIC_ENCEPHALOPATHY_PRECIPITANTS))
            or (profile.hepatic_status == "impaired" and inn in CHILD_PUGH_BC_CONTRA_INNS and (POSOLOGY_CURATED_TIER1.get(inn) and POSOLOGY_CURATED_TIER1[inn].hepatic_contra_impaired))
        ):
            h_caut.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="additive_caution", role_label_es="Cautela hepática / vigilancia de transaminasas", is_never_stop=ns))
        elif inn in _HEPATIC_CLEARANCE_CURATED or has_cyp:
            h_clear.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="clearance_pathway", role_label_es="Procesamiento hepático / unión proteica o CYP", is_never_stop=ns))

    if len(h_caut) >= 2 or (len(h_caut) >= 1 and hep_vuln) or (len(h_clear) >= 2 and profile.hepatic_child_pugh in ("child_b", "child_c", "acute_cholestatic")):
        h_band: OrganConvergenceBand = "atencion"
    elif len(h_caut) == 1 or (len(h_clear) >= 1 and hep_vuln) or len(h_clear) >= 4:
        h_band = "vigilar"
    else:
        h_band = "habitual"
    h_all = [*h_caut, *h_clear, *h_prot]
    h_habits = (
        ["Revisar etiquetas de jarabes o antigripales para no duplicar paracetamol en el mismo día."]
        if is_pediatric
        else [
            "Evitar o limitar el alcohol y revisar antigripales combinados para no duplicar paracetamol.",
            "No añadir hierbas o suplementos detox sin verificar compatibilidad hepática.",
        ]
    )
    items.append(
        OrganSystemConvergenceItem(
            organ_id="hepatic",
            label_patient_es=_ORGAN_META["hepatic"][0],
            label_clinical_es=_ORGAN_META["hepatic"][1],
            band=h_band,
            band_label_patient_es=_BAND_LABELS_PATIENT[h_band],
            band_label_clinical_es=_BAND_LABELS_CLINICAL[h_band],
            profile_vulnerability_active=hep_vuln,
            vulnerability_label_es=hep_vuln_lbl,
            protective_count=len(h_prot),
            clearance_count=len(h_clear),
            caution_count=len(h_caut),
            contributors=h_all,
            patient_care_habits_es=h_habits[:2],
            caregiver_watch_signs_es=["Color amarillento en piel/ojos o orina muy oscura", "Náuseas persistentes o cansancio marcado"],
            clinical_note_es=(
                f"{len(h_caut)} fármaco(s) de cautela hepática/DILI y {len(h_clear)} de depuración hepática/biliar/CYP."
                + (f" Contexto activo: {hep_vuln_lbl}." if hep_vuln_lbl else "")
            ),
            linked_lab_exam_id=_ORGAN_META["hepatic"][2],
            has_never_stop_drug=any(c.is_never_stop for c in h_all),
        )
    )

    # ---- 3. CARDIAC / QTc ----
    card_vuln = (
        "baseline_qtc_prolonged" in met_flags
        or "hypokalemia" in met_flags
        or "hypomagnesemia" in met_flags
    )
    card_vuln_lbl = (
        "QTc basal prolongado" if "baseline_qtc_prolonged" in met_flags
        else ("Hipokalemia (K+ bajo)" if "hypokalemia" in met_flags
        else ("Hipomagnesemia (Mg2+ bajo)" if "hypomagnesemia" in met_flags else None))
    )
    c_prot: list[OrganContributorDrug] = []
    c_clear: list[OrganContributorDrug] = []
    c_caut: list[OrganContributorDrug] = []
    for d in active_drugs:
        inn = d.inn_en
        if is_local_non_systemic_drug(inn) and inn not in _OPHTHALMIC_SYSTEMIC_BB_INNS:
            continue
        nm = _short_es(d, lang)
        ns = _is_never_stop(d)
        tags = PD_RISK_TAGS.get(inn, ())
        if inn in HIGH_RISK_QTC_INNS or "qt_prolongation" in tags or "cardiotoxic" in tags or (len(brady_inns) >= 2 and inn in brady_inns):
            c_caut.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="additive_caution", role_label_es="Influye en ritmo cardíaco (QTc / conducción)", is_never_stop=ns))
        elif inn in _CARDIAC_PROTECTIVE_BB_INNS:
            c_prot.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="protective_routine_check", role_label_es="Protege el corazón y controla pulso (control rutinario)", is_never_stop=ns))
        elif inn in brady_inns or (inn == "loperamide" and hep_vuln):
            c_clear.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="clearance_pathway", role_label_es="Modula ritmo/conducción (vigilar pulso y síntomas)", is_never_stop=ns))

    if len(c_caut) >= 2 or (len(c_caut) >= 1 and card_vuln):
        c_band: OrganConvergenceBand = "atencion"
    elif len(c_caut) == 1 or len(c_clear) >= 2:
        c_band = "vigilar"
    else:
        c_band = "habitual"
    c_all = [*c_caut, *c_clear, *c_prot]
    items.append(
        OrganSystemConvergenceItem(
            organ_id="cardiac_qtc",
            label_patient_es=_ORGAN_META["cardiac_qtc"][0],
            label_clinical_es=_ORGAN_META["cardiac_qtc"][1],
            band=c_band,
            band_label_patient_es=_BAND_LABELS_PATIENT[c_band],
            band_label_clinical_es=_BAND_LABELS_CLINICAL[c_band],
            profile_vulnerability_active=card_vuln,
            vulnerability_label_es=card_vuln_lbl,
            protective_count=len(c_prot),
            clearance_count=len(c_clear),
            caution_count=len(c_caut),
            contributors=c_all,
            patient_care_habits_es=[
                "Mantener hidratación y niveles adecuados de potasio/magnesio (especialmente ante diarrea o vómitos).",
                "No añadir antibióticos o antigripales nuevos sin revisar su efecto sobre el ritmo cardíaco.",
            ],
            caregiver_watch_signs_es=["Palpitaciones rápidas o irregulares", "Mareo súbito al ponerse de pie o desmayo"],
            clinical_note_es=(
                f"{len(c_caut)} fármaco(s) con señal QTc/conducción y {len(c_prot)} cardioprotector(es)."
                + (f" Vulnerabilidad activa: {card_vuln_lbl}." if card_vuln_lbl else "")
            ),
            linked_lab_exam_id=_ORGAN_META["cardiac_qtc"][2],
            has_never_stop_drug=any(c.is_never_stop for c in c_all),
        )
    )

    # ---- 4. GI / BLEEDING ----
    gi_vuln = (
        profile.hepatic_child_pugh in ("child_b", "child_c")
        or profile.renal_status == "severe_ckd"
        or "bleeding_supplements" in exposures
        or (is_older and len(bleed_stack_inns) >= 2)
    )
    gi_vuln_lbl = (
        "Riesgo aumentado de sangrado en perfil actual" if gi_vuln else None
    )
    g_prot: list[OrganContributorDrug] = []
    g_clear: list[OrganContributorDrug] = []
    g_caut: list[OrganContributorDrug] = []
    for d in systemic_drugs:
        inn = d.inn_en
        nm = _short_es(d, lang)
        ns = _is_never_stop(d)
        if inn in _GI_PROTECTIVE_INNS:
            g_prot.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="protective_routine_check", role_label_es="Protege la mucosa gástrica", is_never_stop=ns))
        elif inn in _SYSTEMIC_NSAID_INNS or (len(bleed_stack_inns) >= 2 and inn in bleed_stack_inns):
            g_caut.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="additive_caution", role_label_es="Cautela mucosa gástrica / sangrado aditivo", is_never_stop=ns))
        elif inn in bleed_stack_inns:
            g_clear.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="clearance_pathway", role_label_es="Efecto sobre coagulación/plaquetas (vigilancia habitual)", is_never_stop=ns))

    if (len(g_caut) >= 2 and not has_gi_shield) or (len(g_caut) >= 1 and gi_vuln):
        g_band: OrganConvergenceBand = "atencion"
    elif len(g_caut) >= 1 or (len(g_clear) >= 1 and gi_vuln):
        g_band = "vigilar"
    else:
        g_band = "habitual"
    g_all = [*g_caut, *g_clear, *g_prot]
    items.append(
        OrganSystemConvergenceItem(
            organ_id="gi_bleeding",
            label_patient_es=_ORGAN_META["gi_bleeding"][0],
            label_clinical_es=_ORGAN_META["gi_bleeding"][1],
            band=g_band,
            band_label_patient_es=_BAND_LABELS_PATIENT[g_band],
            band_label_clinical_es=_BAND_LABELS_CLINICAL[g_band],
            profile_vulnerability_active=gi_vuln,
            vulnerability_label_es=gi_vuln_lbl,
            protective_count=len(g_prot),
            clearance_count=len(g_clear),
            caution_count=len(g_caut),
            contributors=g_all,
            patient_care_habits_es=[
                "Tomar con alimentos los medicamentos que lo indiquen y evitar sumar aspirina o antiinflamatorios sin consulta.",
                "Observar signos de irritación gástrica o moretones espontáneos sin suspender anticoagulantes/antiagregantes por cuenta propia.",
            ],
            caregiver_watch_signs_es=["Deposiciones negras pegajosas o sangre al toser/vomitar", "Moretones grandes sin golpe o sangrado persistente de encías"],
            clinical_note_es=(
                f"{len(g_caut)} fármaco(s) con cautela GI/sangrado, {len(g_clear)} antitrombótico/hemostático basal y {len(g_prot)} gastroprotector(es)."
            ),
            linked_lab_exam_id=_ORGAN_META["gi_bleeding"][2],
            has_never_stop_drug=any(c.is_never_stop for c in g_all),
        )
    )

    # ---- 5. CNS / ACB / SEDATION ----
    cns_vuln = (
        is_older
        or "dysphagia" in nutr_flags
        or profile.hepatic_child_pugh in ("child_b", "child_c")
        or bool(exposures & {"alcohol", "sedative_herbs", "cbd"})
    )
    cns_vuln_lbl = (
        f"Adulto mayor / fragilidad ({profile.age_band})" if is_older
        else ("Disfagia / riesgo aspiración" if "dysphagia" in nutr_flags
        else ("Cirrosis Child-Pugh B/C" if profile.hepatic_child_pugh in ("child_b", "child_c")
        else ("Alcohol / sedantes herbales" if (exposures & {"alcohol", "sedative_herbs", "cbd"}) else None)))
    )
    n_prot: list[OrganContributorDrug] = []
    n_clear: list[OrganContributorDrug] = []
    n_caut: list[OrganContributorDrug] = []
    for d in systemic_drugs:
        inn = d.inn_en
        nm = _short_es(d, lang)
        ns = _is_never_stop(d)
        acb = ACB_SCORE_BY_INN.get(inn, 0)
        tags = PD_RISK_TAGS.get(inn, ())
        if inn in _CNS_PROCHOLINERGIC_INNS:
            n_prot.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="protective_routine_check", role_label_es="Apoyo cognitivo (evitar anticolinérgicos que lo anulen)", is_never_stop=ns))
        elif (
            acb >= 2
            or "opioid" in tags
            or "benzo" in tags
            or "antipsychotic" in tags
            or (len(serot_inns) >= 2 and inn in serot_inns)
            or (inn in ("gabapentin", "pregabalin") and renal_vuln and is_older)
        ):
            lbl = f"Carga anticolinérgica (ACB={acb})" if acb >= 2 else "Efecto sedante / vigilar equilibrio"
            n_caut.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="additive_caution", role_label_es=lbl, is_never_stop=ns))
        elif acb == 1 or inn in sedative_inns:
            lbl = f"Aporte leve (ACB=1)" if acb == 1 else "Posible somnolencia leve"
            n_clear.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="clearance_pathway", role_label_es=lbl, is_never_stop=ns))

    if (total_acb >= 3 and is_older) or (has_opioid and has_benzo) or len(sedative_inns) >= 3 or len(n_caut) >= 2 or (len(n_caut) >= 1 and cns_vuln):
        n_band: OrganConvergenceBand = "atencion"
    elif total_acb >= 2 or len(sedative_inns) >= 2 or len(n_caut) == 1:
        n_band = "vigilar"
    else:
        n_band = "habitual"
    n_all = [*n_caut, *n_clear, *n_prot]
    n_habits = (
        ["Observar somnolencia excesiva y mantener los medicamentos fuera del alcance infantil."]
        if is_pediatric
        else [
            "Levantarse despacio de la cama/silla, mantener buena iluminación nocturna y evitar alcohol o antialérgicos sedantes sin receta.",
            "No suspender medicamentos neurológicos o del sueño de golpe: cualquier ajuste debe ser gradual con el médico.",
        ]
    )
    items.append(
        OrganSystemConvergenceItem(
            organ_id="cns_acb",
            label_patient_es=_ORGAN_META["cns_acb"][0],
            label_clinical_es=_ORGAN_META["cns_acb"][1],
            band=n_band,
            band_label_patient_es=_BAND_LABELS_PATIENT[n_band],
            band_label_clinical_es=_BAND_LABELS_CLINICAL[n_band],
            profile_vulnerability_active=cns_vuln,
            vulnerability_label_es=cns_vuln_lbl,
            protective_count=len(n_prot),
            clearance_count=len(n_clear),
            caution_count=len(n_caut),
            contributors=n_all,
            patient_care_habits_es=n_habits[:2],
            caregiver_watch_signs_es=["Confusión nueva, somnolencia diurna marcada o tropiezos/caídas", "Boca muy seca, estreñimiento severo o retención urinaria"],
            clinical_note_es=f"Carga anticolinérgica total ACB={total_acb} · {len(sedative_inns)} agente(s) con efecto sedante/SNC.",
            linked_lab_exam_id=None,
            has_never_stop_drug=any(c.is_never_stop for c in n_all),
        )
    )

    # ---- 6. CONDITIONAL: HEMATOLOGIC / IMMUNE ----
    m_prot: list[OrganContributorDrug] = []
    m_clear: list[OrganContributorDrug] = []
    m_caut: list[OrganContributorDrug] = []
    heme_vuln = "hypoalbuminemia_malnutrition" in nutr_flags or profile.renal_status == "severe_ckd"
    heme_vuln_lbl = (
        "Hipoalbuminemia (mayor fracción libre)" if "hypoalbuminemia_malnutrition" in nutr_flags
        else ("ERC severa (<30)" if profile.renal_status == "severe_ckd" else None)
    )
    for d in systemic_drugs:
        inn = d.inn_en
        nm = _short_es(d, lang)
        ns = _is_never_stop(d)
        tags = PD_RISK_TAGS.get(inn, ())
        atc = (d.atc_code or "").upper()
        if inn in _HEME_PROTECTIVE_INNS:
            m_prot.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="protective_routine_check", role_label_es="Soporte hematológico / vitamínico", is_never_stop=ns))
        elif (
            "myelosuppression" in tags
            or "agranulocytosis_risk" in tags
            or (inn == "mycophenolate" and "hypoalbuminemia_malnutrition" in nutr_flags)
            or atc.startswith("L01")
        ):
            lbl = "Fracción libre elevada por hipoalbuminemia (vigilar hemograma)" if (inn == "mycophenolate" and "hypoalbuminemia_malnutrition" in nutr_flags) else "Requiere vigilancia hematológica periódica (hemograma)"
            m_caut.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="additive_caution", role_label_es=lbl, is_never_stop=ns))
        elif inn in _HEME_IMMUNE_MAINTENANCE_INNS or atc.startswith("L04"):
            m_clear.append(OrganContributorDrug(inn_en=inn, inn_es=nm, role_kind="clearance_pathway", role_label_es="Terapia inmunomoduladora de mantenimiento (controles periódicos)", is_never_stop=ns))

    if m_caut or m_clear:
        if len(m_caut) >= 2 or (len(m_caut) >= 1 and heme_vuln) or (len(m_clear) >= 2 and len(m_caut) >= 1):
            m_band: OrganConvergenceBand = "atencion"
        elif len(m_caut) == 1 or len(m_clear) >= 2:
            m_band = "vigilar"
        else:
            m_band = "habitual"
        m_all = [*m_caut, *m_clear, *m_prot]
        items.append(
            OrganSystemConvergenceItem(
                organ_id="hematologic_immune",
                label_patient_es=_ORGAN_META["hematologic_immune"][0],
                label_clinical_es=_ORGAN_META["hematologic_immune"][1],
                band=m_band,
                band_label_patient_es=_BAND_LABELS_PATIENT[m_band],
                band_label_clinical_es=_BAND_LABELS_CLINICAL[m_band],
                profile_vulnerability_active=heme_vuln,
                vulnerability_label_es=heme_vuln_lbl,
                protective_count=len(m_prot),
                clearance_count=len(m_clear),
                caution_count=len(m_caut),
                contributors=m_all,
                patient_care_habits_es=[
                    "Mantener al día los análisis de sangre indicados por tu especialista y NUNCA suspender tratamientos de defensas por tu cuenta.",
                    "Consultar pronto ante fiebre sin explicación, llagas en la boca o infecciones repetidas.",
                ],
                caregiver_watch_signs_es=["Fiebre >38 °C, escalofríos o dolor de garganta intenso", "Palidez marcada, úlceras bucales o diarrea persistente"],
                clinical_note_es=f"{len(m_caut)} fármaco(s) con vigilancia hematológica prioritaria y {len(m_clear)} inmunomodulador(es) de mantenimiento.",
                linked_lab_exam_id=_ORGAN_META["hematologic_immune"][2],
                has_never_stop_drug=any(c.is_never_stop for c in m_all),
            )
        )

    elevated = [o for o in items if o.band in ("vigilar", "atencion")]
    if elevated:
        names = ", ".join(o.label_patient_es for o in elevated[:3])
        pat_hl = f"Órganos con controles o cuidados prioritarios en este esquema: {names}."
        care_hl = f"En casa conviene poner atención práctica en: {names} (sin suspender tratamientos crónicos)."
        clin_hl = f"Convergencia farmacológica activa en {len(elevated)} sistema(s): {', '.join(o.label_clinical_es for o in elevated[:3])}."
    else:
        pat_hl = "Todos tus órganos trabajan en carga habitual según las fichas técnicas de tus medicamentos."
        care_hl = "Carga orgánica habitual en este esquema; mantener los controles médicos habituales."
        clin_hl = "Sin convergencia orgánica elevada acumulada en el perfil categórico actual."

    return OrganLoadProfile(
        organs=items,
        elevated_count=len(elevated),
        patient_headline_es=pat_hl,
        caregiver_headline_es=care_hl,
        clinical_headline_es=clin_hl,
    )


def compute_organ_convergence_diff(
    before: OrganLoadProfile,
    after: OrganLoadProfile,
) -> tuple[list[OrganConvergenceShift], OrganShiftStatus, list[str]]:
    """Compare Before vs After categorical OrganLoadProfile to expose reliefs & silent vulnerable-organ shifts."""
    before_by_id = {o.organ_id: o for o in before.organs}
    after_by_id = {o.organ_id: o for o in after.organs}
    all_ids: list[OrganSystemId] = ["renal", "hepatic", "cardiac_qtc", "gi_bleeding", "cns_acb", "hematologic_immune"]

    shifts: list[OrganConvergenceShift] = []
    worst_status: OrganShiftStatus = "none"
    warnings: list[str] = []

    for oid in all_ids:
        ob = before_by_id.get(oid)
        oa = after_by_id.get(oid)
        if not ob and not oa:
            continue
        band_b: OrganConvergenceBand = ob.band if ob else "habitual"
        band_a: OrganConvergenceBand = oa.band if oa else "habitual"
        clr_b = ob.clearance_count if ob else 0
        clr_a = oa.clearance_count if oa else 0
        cau_b = ob.caution_count if ob else 0
        cau_a = oa.caution_count if oa else 0
        vuln = bool((oa and oa.profile_vulnerability_active) or (ob and ob.profile_vulnerability_active))
        vuln_lbl = (oa.vulnerability_label_es if oa else None) or (ob.vulnerability_label_es if ob else None)

        inns_b = {c.inn_en: c.inn_es for c in (ob.contributors if ob else []) if c.role_kind != "protective_routine_check"}
        inns_a = {c.inn_en: c.inn_es for c in (oa.contributors if oa else []) if c.role_kind != "protective_routine_check"}
        added = [nm for inn, nm in inns_a.items() if inn not in inns_b]
        removed = [nm for inn, nm in inns_b.items() if inn not in inns_a]

        rank_b = _BAND_RANK[band_b]
        rank_a = _BAND_RANK[band_a]
        lbl = _ORGAN_META[oid][1]

        direction: str = "unchanged"
        summary = f"{lbl}: {_BAND_LABELS_CLINICAL[band_b]} → {_BAND_LABELS_CLINICAL[band_a]}"
        if rank_a > rank_b:
            direction = "worsened"
            if vuln and band_a == "atencion":
                worst_status = "avoid_vulnerable_organ" if (oid in ("renal", "hepatic", "cns_acb") and (clr_a - clr_b >= 2 or cau_a > cau_b)) else (
                    "avoid_vulnerable_organ" if worst_status == "avoid_vulnerable_organ" else "caution_monitor"
                )
            elif worst_status == "none":
                worst_status = "caution_monitor"
            added_txt = f" (+{', '.join(added[:2])})" if added else ""
            vuln_txt = f" con {vuln_lbl}" if vuln_lbl else ""
            summary = f"Aumenta carga en {lbl}: {_BAND_LABELS_CLINICAL[band_b]} → {_BAND_LABELS_CLINICAL[band_a]}{added_txt}{vuln_txt}"
            warnings.append(summary)
        elif vuln and (cau_a > cau_b or (cau_a == cau_b and clr_a > clr_b)):
            direction = "tradeoff_caution"
            if oid in ("renal", "hepatic", "cns_acb") and (clr_a - clr_b >= 2 or cau_a - cau_b >= 2):
                worst_status = "avoid_vulnerable_organ"
            elif worst_status == "none":
                worst_status = "caution_monitor"
            added_txt = f" (+{', '.join(added[:2])})" if added else ""
            vuln_txt = f" ({vuln_lbl})" if vuln_lbl else ""
            summary = f"Traslada carga a {lbl}{vuln_txt}: {clr_b + cau_b} → {clr_a + cau_a} fármacos{added_txt}"
            warnings.append(summary)
        elif rank_a < rank_b or cau_a < cau_b or (clr_a + cau_a < clr_b + cau_b and removed):
            direction = "improved"
            rem_txt = f" (−{', '.join(removed[:2])})" if removed else ""
            summary = f"Alivia {lbl}: {_BAND_LABELS_CLINICAL[band_b]} → {_BAND_LABELS_CLINICAL[band_a]}{rem_txt}"

        if direction != "unchanged" or band_a != "habitual" or band_b != "habitual":
            shifts.append(
                OrganConvergenceShift(
                    organ_id=oid,
                    label_es=lbl,
                    band_before=band_b,
                    band_after=band_a,
                    direction=direction,  # type: ignore[arg-type]
                    clearance_count_before=clr_b,
                    clearance_count_after=clr_a,
                    caution_count_before=cau_b,
                    caution_count_after=cau_a,
                    added_drugs_es=added[:3],
                    removed_drugs_es=removed[:3],
                    summary_es=summary,
                )
            )

    return shifts, worst_status, warnings
