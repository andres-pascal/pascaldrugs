"""Unified Mechanistic Drug Tensor μ(m, r) — Single Source of Truth across 1,170 INNs (v2.32.0).

Eliminates class-set drift and binary yes/no fragmentation by compiling a single, immutable,
epistemically tagged pharmacological tensor for EVERY INN in Concomitant Pascal — plus zero-shot
WHO INN-stem / ATC-L4 inference for newly marketed or uncatalogued drugs.

Strictly Clean-Room, No-SaMD & 0% PHI.
"""

from __future__ import annotations

import collections
import math
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Literal

from app.data.atc4_mechanistic_priors import (
    ATC4_MECHANISTIC_PRIORS,
    Atc4MechanisticPrior,
    infer_atc4_from_inn_stem,
)
from app.data.cyp_phenoconversion import (
    ENZYME_ROLES_BY_DRUG,
    GERIATRIC_ALERTS_ES,
    HEPATIC_ALERTS_ES,
    PD_RISK_TAGS,
    RENAL_ALERTS_ES,
)
from app.data.drugs_es import DRUG_BY_INN_EN, find_local_drug
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES_MULTI
from app.data.hospital_safety_catalog import (
    AKI_DIRECT_NEPHROTOXINS,
    AKI_RAPID_ACCUMULATORS,
    CHILD_PUGH_BC_CONTRA_INNS,
    CHILD_PUGH_C_CONTRA_B_REDUCE_INNS,
    CHOLESTASIS_BILIARY_INNS,
    CLASSIC_PPIS,
    CRRT_HIGH_CLEARANCE_INNS,
    ENTERAL_DO_NOT_CRUSH_INNS,
    HD_AVOID_OR_CONTRA_INNS,
    HD_DIALYZABLE_POST_DOSE_INNS,
    HEPATIC_ENCEPHALOPATHY_PRECIPITANTS,
    HIGH_RISK_QTC_INNS,
    HYPERGLYCEMIA_DKA_INNS,
    HYPERKALEMIA_TRAPS,
    HYPOALBUMINEMIA_FREE_FRACTION_INNS,
    HYPOGLYCEMIA_AND_MASKING_INNS,
    HYPOKALEMIA_INDUCERS,
    HYPOMAGNESEMIA_INDUCERS,
    HYPONATREMIA_SIADH_TRIGGERS,
    K_DEPLETING_DIURETICS,
    K_SPARING_AGENTS,
    PCAB_INNS,
    RAAS_BLOCKERS,
    SGLT2_INHIBITORS,
    SYSTEMIC_NSAIDS,
    TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS,
)
from app.data.hospital_stratum_adjustments import STRATUM_RULES_BY_INN
from app.data.mechanistic_curated_tier1 import CURATED_MECHANISTIC_TIER1
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.data.transversal_meta import NARROW_THERAPEUTIC_INDEX_NOTES_ES, TRANSVERSAL_META_BY_INN
from app.engine.burden_and_allergies import ACB_SCORE_BY_INN, SEDATIVE_BURDEN_INNS

EpistemicLayer = Literal["E1_DIRECT", "E2_MECHANISTIC", "E3_EXPLORATORY"]
OnsetTitrationProfile = Literal["immediate_loadable", "days", "slow_titration_weeks"]
ActiveRenalMetaboliteRisk = Literal["none", "caution_ckd3", "avoid_ckd3_plus", "avoid_ckd4_hd"]
SubstitutePolicy = Literal["preferred", "standard", "caution_only", "never_suggest_auto"]
FormularyMaturityTier = Literal["universal", "wide", "restricted"]
PkWashoutInertiaTier = Literal["rapid", "intermediate", "prolonged", "ultra_long_or_mbi"]
TherapeuticEntityRole = Literal[
    "standalone_active",
    "adjuvant_beta_lactamase_inhibitor",
    "pk_booster",
    "coformulated_half",
    "reversal_antidote",
    "electrolyte_or_vehicle",
    "enabler_adjunct",
]

# Single-source-of-truth homogeneous ATC-4 allowlist (shared by optimizer + pharmacological_graph!)
# Eliminates 97 heterogeneous ATC-4 buckets (e.g. N07XX, G04BX, J01XX, J01CR, R03AC, A10BX, B05XA, S01EC)
# and v2.46.0 non-interchangeable mirror/antiarrhythmic/SAMA-LAMA buckets (C01BA/BC/BD, R01BA, R03BB).
SAFE_HOMOGENEOUS_ATC4: frozenset[str] = frozenset(
    {
        "A02BA", "A02BC", "A03AA", "A03FA", "A04AA", "A06AB", "A06AH", "A07EC", "A08AA",
        "A10AB", "A10AE", "A10BB", "A10BH", "A10BJ", "A10BK", "A11CC",
        "B01AA", "B01AB", "B01AD", "B01AE", "B01AF", "B02AA", "B03AC",
        "C02AC", "C02CA", "C03AA", "C03BA", "C03CA", "C03DA", "C03DB",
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
        "P01AB", "P02CA", "R03BA", "R03DA", "S01EE", "V03AC",
    }
)

# Non-standalone pharmacological roles: NEVER eligible as standalone `switch_drug` substitutes!
_ADJUVANT_BLI_INNS: frozenset[str] = frozenset(
    {"clavulanic acid", "sulbactam", "tazobactam", "avibactam", "vaborbactam", "relebactam", "cilastatin"}
)
_PK_BOOSTER_INNS: frozenset[str] = frozenset({"ritonavir", "cobicistat", "tipiracil"})
_COFORMULATED_HALF_INNS: frozenset[str] = frozenset({"sulfamethoxazole", "carbidopa", "benserazide"})
_ENABLER_ADJUNCT_INNS: frozenset[str] = frozenset({"patiromer", "sodium zirconium cyclosilicate", "thiamine"})
_ELECTROLYTE_VEHICLE_INNS: frozenset[str] = frozenset(
    {
        "magnesium sulfate", "sodium bicarbonate", "potassium chloride", "potassium phosphate",
        "calcium gluconate", "calcium chloride", "oral rehydration salts",
    }
)


def classify_therapeutic_entity_role(inn_en: str) -> TherapeuticEntityRole:
    inn = (inn_en or "").strip().lower()
    if inn in _ADJUVANT_BLI_INNS:
        return "adjuvant_beta_lactamase_inhibitor"
    if inn in _PK_BOOSTER_INNS:
        return "pk_booster"
    if inn in _COFORMULATED_HALF_INNS:
        return "coformulated_half"
    if inn in _ANTIDOTE_REVERSAL_INNS:
        return "reversal_antidote"
    if inn in _ENABLER_ADJUNCT_INNS:
        return "enabler_adjunct"
    if inn in _ELECTROLYTE_VEHICLE_INNS:
        return "electrolyte_or_vehicle"
    return "standalone_active"

# First-class clinical restriction sets hydrated cleanly into the Unified Tensor (v2.33.0)
_SLOW_TITRATION_WEEKS_INNS: frozenset[str] = frozenset({
    "lamotrigine", "cenobamate", "clozapine", "tiagabine", "topiramate",
})
_IMMEDIATE_LOADABLE_INNS: frozenset[str] = frozenset({
    "phenytoin", "fosphenytoin", "levetiracetam", "lacosamide", "valproic acid", "phenobarbital",
    "midazolam", "lorazepam", "diazepam", "fentanyl", "morphine", "hydromorphone", "ketorolac",
    "salbutamol", "terbutaline", "fenoterol", "ipratropium", "epinephrine", "norepinephrine",
    "insulin regular", "insulin aspart", "insulin lispro", "heparin", "enoxaparin", "amiodarone",
    "adenosine", "esmolol", "labetalol", "nicardipine",
})
_AVOID_CKD3_PLUS_METABOLITE_INNS: frozenset[str] = frozenset({"glibenclamide", "meperidine"})
_AVOID_CKD4_HD_METABOLITE_INNS: frozenset[str] = frozenset({
    "codeine", "tramadol", "morphine", "gliclazide", "glimepiride", "metformin",
    "dabigatran", "nitrofurantoin", "baclofen", "allopurinol", "alendronate",
    "risedronate", "ibandronate", "zoledronic acid", "fondaparinux", "rivaroxaban", "edoxaban",
})
_CAUTION_CKD3_METABOLITE_INNS: frozenset[str] = frozenset({
    "oxycodone", "hydromorphone", "tapentadol", "bupropion", "venlafaxine",
    "desvenlafaxine", "duloxetine", "hydroxyzine", "gabapentin", "pregabalin",
    "amantadine", "famotidine", "sulpiride", "atenolol", "nadolol",
})
_ANTIDOTE_REVERSAL_INNS: frozenset[str] = frozenset({
    "vitamin k", "phytomenadione", "protamine", "idarucizumab", "andexanet alfa",
    "naloxone", "flumazenil", "sugammadex", "acetylcysteine", "calcium folinate", "mesna",
    "deferasirox", "deferiprone", "deferoxamine",
})
_UNIVERSAL_FORMULARY_INNS: frozenset[str] = frozenset({
    "pantoprazole", "omeprazole", "famotidine", "losartan", "enalapril", "amlodipine",
    "hydrochlorothiazide", "furosemide", "spironolactone", "bisoprolol", "metoprolol",
    "carvedilol", "atorvastatin", "rosuvastatin", "pravastatin", "simvastatin", "ezetimibe",
    "aspirin", "clopidogrel", "warfarin", "enoxaparin", "heparin", "metformin", "insulin glargine",
    "insulin isophane", "insulin regular", "sitagliptin", "linagliptin", "empagliflozin",
    "dapagliflozin", "acetaminophen", "ibuprofen", "naproxen", "sertraline", "escitalopram",
    "citalopram", "venlafaxine", "duloxetine", "mirtazapine", "gabapentin", "pregabalin",
    "levetiracetam", "valproic acid", "carbamazepine", "levothyroxine", "allopurinol",
    "amoxicillin", "ceftriaxone", "cefepime", "meropenem", "vancomycin",
    "azithromycin", "doxycycline", "ciprofloxacin", "levofloxacin", "metronidazole",
    "fluconazole", "salbutamol", "budesonide", "tiotropium", "cetirizine", "loratadine",
    "prednisone", "prednisolone", "dexamethasone", "hydrocortisone", "ondansetron",
    "lactulose", "tamsulosin", "alendronate", "fentanyl", "hydromorphone", "buprenorphine",
})
_RESTRICTED_FORMULARY_INNS: frozenset[str] = frozenset({
    "fexuprazan", "vonoprazan", "tegoprazan", "patiromer", "sodium zirconium cyclosilicate",
    "isavuconazole", "posaconazole", "fidaxomicin", "ceftazidime/avibactam", "daptomycin",
    "dalbavancin", "tedizolid", "finerenone", "sacubitril/valsartan", "semaglutide",
    "tirzepatide", "dulaglutide", "mirabegron", "vibegron", "daridorexant", "suvorexant",
    "lemborexant", "safinamide", "opicapone", "rotigotine", "pimavanserin", "valbenazine",
    "tofacitinib", "baricitinib", "upadacitinib", "adalimumab", "ocrelizumab", "rituximab",
    "fingolimod", "siponimod", "ozanimod", "resmetirom", "obeticholic acid", "mavacamten",
    "iloprost", "selexipag", "bosentan", "ambrisentan", "macitentan", "riociguat",
    "lacosamide", "brivaracetam", "cenobamate", "perampanel", "rufinamide", "vigabatrin",
    "stiripentol", "fenfluramine", "dexlansoprazole", "rabeprazole", "desvenlafaxine",
    "vortioxetine", "vilazodone", "agomelatine", "bilastine", "rupatadine", "edoxaban",
})
_NEVER_SUGGEST_AUTO_INNS: frozenset[str] = frozenset({
    "codeine", "meperidine", "glibenclamide", "metoclopramide", "domperidone", "cinitapride",
    "hydroxyzine", "chlorpheniramine", "diphenhydramine", "promethazine", "oxybutynin",
    "cyclobenzaprine", "carisoprodol", "orphenadrine", "indomethacin", "ketorolac", "piroxicam",
    "iloprost", "selexipag", "adenosine", "mavacamten", "vigabatrin", "rufinamide",
    "fenfluramine", "stiripentol", "terbinafine", "paromomycin", "calcium gluconate",
    "midodrine", "ergotamine", "methysergide",
    # v2.46.0 P0 unified high-risk exclusions (prevents Rohypnol/sotalol/dofetilide/irreversible MAOI suggestions!)
    "flunitrazepam", "nitrazepam", "triazolam", "midazolam",
    "sotalol", "dofetilide", "dronedarone", "pimozide", "colchicine",
    "phenelzine", "tranylcypromine", "chlorpromazine",
    "phenylephrine", "pseudoephedrine", "doxylamine", "dexchlorpheniramine",
})
_SABA_RESCUE_INNS: frozenset[str] = frozenset({"salbutamol", "terbutaline", "fenoterol"})
_ICS_CONTROLLER_INNS: frozenset[str] = frozenset({
    "budesonide", "beclometasone", "fluticasone", "mometasone", "ciclesonide",
})
_MRSA_GRAM_POS_INNS: frozenset[str] = frozenset({
    "linezolid", "vancomycin", "daptomycin", "teicoplanin", "tedizolid", "dalbavancin", "ceftaroline",
})
_HERBAL_NON_RX_DIABETES_EXCLUSIONS: frozenset[str] = frozenset({
    "berberine", "alpha lipoic acid", "horse chestnut", "cinnamon", "bitter melon", "fenugreek",
})


def _infer_atc_therapeutic_pillars(inn: str, atc: str, atc4: str) -> list[str]:
    """Deterministic atomic TherapeuticPillarId hydration from WHO ATC & curated clinical taxonomy (0 adverse-PD leaks!)."""
    if inn in _ANTIDOTE_REVERSAL_INNS or atc4 in ("V03AB", "B02BA"):
        return ["anticoagulant_reversal_antidote"]
    if inn in _HERBAL_NON_RX_DIABETES_EXCLUSIONS:
        return ["herbal_supplement_adjunct"]
    if inn in ("nirmatrelvir/ritonavir", "remdesivir"):
        return ["antiviral_covid19"]
    if inn in _MRSA_GRAM_POS_INNS:
        return ["antibacterial_mrsa", "antibacterial_systemic"]
    if inn in _SABA_RESCUE_INNS:
        return ["bronchodilation_rescue_saba"]
    if inn in _ICS_CONTROLLER_INNS:
        return ["asthma_controller_ics"]

    out: list[str] = []
    if atc4 in ("A02BC", "A02BA", "A02AD"):
        out.append("gastric_acid_suppression")
    elif atc4 == "A02BX":
        if inn in ("sodium alginate", "sucralfate", "bismuth subcitrate", "bismuth subsalicylate", "misoprostol", "rebamipide"):
            out.extend(["gastric_acid_suppression", "gerd_barrier"])
    elif atc4 in ("A04AA", "A04AD", "A03FA"):
        out.append("antiemetic_gi")
    elif atc4 in ("A06AA", "A06AB", "A06AD", "A06AG", "A06AX"):
        out.append("gi_laxative")
    elif atc4 in ("A07DA", "A07XA", "A07BC"):
        out.append("antidiarrheal")
    elif atc4 == "A07EC":
        out.append("ibd_aminosalicylate")
    elif atc4 in ("A10AA", "A10AB", "A10AC", "A10AD"):
        out.append("glycemic_control_prandial")
    elif atc4 == "A10AE":
        out.append("glycemic_control_basal")
    elif atc4.startswith("A10B") and inn not in _HERBAL_NON_RX_DIABETES_EXCLUSIONS:
        out.append("glycemic_control_dm2")
    elif atc4 in ("A11CC", "A11DA", "A11EA", "A11GA", "A12AA", "A12BA", "A12CC", "B03AA", "B03AB", "B03BA", "B03BB"):
        out.append("mineral_vitamin_supplement")
    elif atc4 in ("B01AA", "B01AB", "B01AE", "B01AF") or inn in ("fondaparinux", "bivalirudin", "argatroban"):
        out.append("anticoagulation_systemic")
    elif atc4 == "B01AC":
        out.append("antiplatelet_cv")
    elif atc4 in ("C01AA", "C08DA", "C08DB"):
        out.append("rate_control_af")
    elif atc4 in ("C01BA", "C01BB", "C01BC", "C01BD"):
        out.append("rhythm_control_af")
    elif atc4 in ("C01DA", "C01EB"):
        if inn != "ivabradine":
            out.append("antianginal_vasodilator")
        else:
            out.extend(["rate_control_af", "hfref_mortality_pillar"])
    elif atc4 in ("C02AB", "C02AC", "C02CA", "C02DB", "C03AA", "C03BA", "C03CA", "C03DA", "C03DB", "C07AA", "C07AB", "C07AG", "C08CA", "C09AA", "C09CA", "C09DX", "C09XA"):
        out.append("hta_bp_control")
        if atc4 in ("C07AA", "C07AB", "C07AG"):
            out.append("rate_control_af")
        if atc4 in ("C09AA", "C09CA", "C09DX"):
            out.extend(["raas_blockade", "cardiorenal_protection"])
    elif atc4 in ("C10AA", "C10AX"):
        if inn in ("ezetimibe", "evolocumab", "alirocumab", "inclisiran", "bempedoic acid", "icosapent ethyl") or atc4 == "C10AA":
            out.append("lipid_lowering_cv")
    elif atc4 in ("C10AB", "C10AC"):
        out.append("lipid_lowering_cv")
    elif atc4 in ("G03AA", "G03AB", "G03AC", "G03AD"):
        out.append("hormonal_contraception")
    elif atc4 in ("G04CA", "G04CB"):
        out.append("bph_luts")
    elif atc4 == "G04BD":
        out.append("oab_bladder_control")
    elif atc4 == "H02AB":
        out.extend(["antiinflammatory_steroid", "immunosuppression_systemic"])
    elif atc4 == "H03AA":
        out.append("thyroid_replacement")
    elif atc4 in ("H03BA", "H03BB"):
        out.append("antithyroid")
    elif atc4.startswith("J01"):
        if inn in _ADJUVANT_BLI_INNS:
            out.append("beta_lactamase_inhibitor_adjuvant")
        else:
            out.append("antibacterial_systemic")
    elif atc4.startswith("J02"):
        out.append("antifungal_systemic")
    elif atc4.startswith("J04"):
        out.append("antitubercular")
    elif atc4 in ("J05AE", "J05AF", "J05AG", "J05AJ", "J05AR"):
        out.append("antiviral_hiv_chronic")
    elif atc4.startswith("J05"):
        out.append("antiviral_acute")
    elif atc4.startswith("L01"):
        out.append("oncology_antineoplastic")
    elif atc4 == "L04AD" or inn in ("mycophenolate", "sirolimus", "everolimus", "belatacept"):
        out.extend(["immunosuppression_transplant", "immunosuppression_systemic"])
    elif atc4 in ("L04AB", "L04AC", "L04AF", "L04AX") or inn in ("methotrexate", "leflunomide", "hydroxychloroquine", "sulfasalazine", "azathioprine"):
        out.extend(["autoimmune_dmard", "immunosuppression_systemic"])
    elif atc4 == "L04AE" or inn in ("ocrelizumab", "ofatumumab", "glatiramer", "interferon beta-1a", "dimethyl fumarate", "natalizumab", "cladribine"):
        out.append("ms_dmt")
    elif atc4.startswith("M01A"):
        out.extend(["analgesia_antiinflammatory", "analgesia_acute"])
    elif atc4 == "M02AA":
        out.extend(["analgesia_topical", "analgesia_acute"])
    elif atc4 == "M04AA" or inn in ("probenecid", "benzbromarone", "lesinurad"):
        out.append("urate_lowering_gout")
    elif atc4 == "M04AC" or inn == "colchicine":
        out.append("gout_flare_acute")
    elif atc4 in ("M05BA", "M05BB", "M05BX"):
        out.append("bone_antiresorptive")
    elif atc4 in ("N02AA", "N02AB", "N02AE", "N02AJ", "N02AX"):
        out.append("analgesia_opioid")
    elif atc4 in ("N02BE", "N02BB"):
        out.extend(["analgesia_non_nsaid", "analgesia_acute"])
    elif atc4 == "N02BF":
        out.extend(["neuropathic_pain", "antiepileptic"])
    elif atc4 in ("N02CC", "N02CD"):
        out.append("migraine_acute")
    elif atc4.startswith("N03A"):
        out.append("antiepileptic")
    elif atc4.startswith("N04"):
        out.append("parkinson_motor")
    elif atc4.startswith("N05A"):
        out.append("antipsychotic_mood")
    elif atc4 in ("N05BA", "N05CD", "N05CF", "N05CH", "N05CJ", "N05CM"):
        out.append("sleep_anxiety_sedative")
    elif atc4 in ("N06AA", "N06AB", "N06AF", "N06AG", "N06AX"):
        if atc4 != "N06AX" or inn in ("mirtazapine", "trazodone", "bupropion", "venlafaxine", "desvenlafaxine", "duloxetine", "vortioxetine", "vilazodone", "agomelatine", "milnacipran", "reboxetine"):
            out.append("depression_anxiety")
        if inn == "trazodone":
            out.append("sleep_anxiety_sedative")
    elif atc4 in ("N06DA", "N06DX"):
        out.append("dementia_cognitive")
    elif atc4 in ("R01AA", "R01AC", "R01AD", "R01BA"):
        out.append("nasal_decongestant")
    elif atc4 == "R03AC":
        out.append("bronchodilation_beta2")
    elif atc4 == "R03BA":
        out.append("asthma_controller_ics")
    elif atc4 == "R03BB":
        out.append("bronchodilation_lama")
    elif atc4 in ("R03DC", "R03DA"):
        out.append("asthma_copd_controller")
    elif atc4.startswith("R06A"):
        out.append("antihistamine_allergy")
    return out

# Canonical 16 signed physiological PD axes (all values in [-1.0, +1.0])
PD_AXES: tuple[str, ...] = (
    "potassium",
    "sodium",
    "magnesium",
    "gfr_hemo",
    "nephro_direct",
    "bp",
    "hr",
    "qtc",
    "gastric_ph",
    "acb",
    "cns_sed",
    "serotonin",
    "bleeding",
    "myelo",
    "glycemic",
    "immuno",
)

# Canonicalize enzyme/transporter aliases (eliminates BCRP vs ABCG2 split!)
_ENZYME_CANON_MAP: dict[str, str] = {
    "BCRP": "ABCG2",
    "ABCG2": "ABCG2",
    "SLCO1B1 (OATP1B1)": "SLCO1B1",
    "OATP1B1": "SLCO1B1",
    "UGT": "UGT1A1",
}

_FM_BY_STRENGTH: dict[str, float] = {
    "sensitive": 0.80,
    "major": 0.55,
    "minor": 0.20,
}

# Multiplicative enzyme activity factor rho (aligned with core_engine_v31/phenoconversion_v31.json)
_RHO_INH_BY_STRENGTH: dict[str, float] = {
    "strong": 0.15,
    "moderate": 0.45,
    "weak": 0.75,
}
_RHO_IND_BY_STRENGTH: dict[str, float] = {
    "strong": 2.40,
    "moderate": 1.60,
    "weak": 1.25,
}

_LINE_SCORE_MAP: dict[str, float] = {
    "first_line": 1.00,
    "first_line_comorbidity": 1.00,
    "second_line": 0.75,
    "third_line_special": 0.55,
    "rescue_symptomatic": 0.35,
    "avoid_caution": -0.60,
}

_ORAL_CATION_DONORS: frozenset[str] = frozenset(
    {
        "almagate", "sucralfate", "calcium carbonate", "calcium acetate",
        "ferrous sulfate", "magnesium", "zinc", "zinc acetate",
        "sevelamer", "lanthanum carbonate", "sucroferric oxyhydroxide",
        "bismuth subsalicylate", "bismuth subcitrate", "patiromer",
    }
)

_ACID_DEPENDENT_HIGH_DPH: frozenset[str] = frozenset(
    {
        "mycophenolate", "dasatinib", "erlotinib", "gefitinib", "pazopanib",
        "ketoconazole", "itraconazole", "posaconazole", "atazanavir", "rilpivirine",
        "bosutinib", "neratinib", "nilotinib", "acalabrutinib", "ledipasvir",
        "velpatasvir", "sotorasib",
    }
)

# Curated FDA/EMA NTI drugs not already in CuratedMechanisticTier1 or NARROW_THERAPEUTIC_INDEX_NOTES_ES
_EXTRA_NTI_INNS: frozenset[str] = frozenset(
    {
        "theophylline", "aminophylline", "vancomycin", "methotrexate", "sirolimus", "everolimus",
        "phenobarbital", "quinidine", "methadone", "gentamicin", "amikacin", "tobramycin",
        "procainamide", "disopyramide", "dofetilide", "sotalol", "busulfan", "mercaptopurine", "azathioprine",
    }
)

# Curated verified clean/known PK orthogonality set (distinguishes verified non-CYP/clean drugs from uncurated E2/E3!)
_PK_ORTHOGONALITY_VERIFIED_INNS: frozenset[str] = frozenset(
    {
        "pravastatin", "rosuvastatin", "pitavastatin", "ezetimibe",
        "pantoprazole", "rabeprazole", "famotidine",
        "levetiracetam", "lacosamide", "gabapentin", "pregabalin",
        "lorazepam", "oxazepam", "temazepam",
        "desvenlafaxine", "sertraline", "escitalopram", "citalopram", "mirtazapine", "duloxetine", "venlafaxine",
        "bisoprolol", "atenolol", "nebivolol", "metoprolol", "carvedilol",
        "linagliptin", "sitagliptin", "empagliflozin", "dapagliflozin", "metformin",
        "amoxicillin", "fosfomycin", "doxycycline", "azithromycin", "ceftriaxone", "cefepime", "meropenem", "vancomycin",
        "acetaminophen", "ibuprofen", "naproxen", "celecoxib", "meloxicam",
        "cetirizine", "levocetirizine", "fexofenadine", "bilastine", "loratadine", "desloratadine",
        "mirabegron", "vibegron", "allopurinol", "febuxostat",
        "telmisartan", "valsartan", "candesartan", "olmesartan", "losartan", "lisinopril", "enalapril", "ramipril",
        "amlodipine", "lercanidipine", "nifedipine", "nicardipine",
        "hydrochlorothiazide", "chlorthalidone", "furosemide", "torsemide", "spironolactone", "eplerenone",
        "lithium", "apixaban", "rivaroxaban", "edoxaban", "dabigatran", "enoxaparin", "heparin",
        "clopidogrel", "prasugrel", "ticagrelor", "aspirin",
        "insulin glargine", "insulin lispro", "insulin aspart", "insulin regular", "levothyroxine",
        "dolutegravir", "bictegravir", "doravirine", "tenofovir alafenamide", "tenofovir disoproxil", "emtricitabine", "lamivudine", "abacavir",
        "fentanyl", "hydromorphone", "buprenorphine", "morphine", "oxycodone",
        "esmolol", "propofol", "dexmedetomidine", "ondansetron", "sumatriptan",
        "salbutamol", "tiotropium", "budesonide",
    }
)

# Categorical SmPC/FDA SPL washout & pharmacokinetic inertia bands (strictly No-SaMD · zero fabricated hours!)
_PK_ULTRA_LONG_OR_MBI_INNS: frozenset[str] = frozenset(
    {
        "amiodarone", "fluoxetine", "brivudine", "leflunomide", "teriflunomide",
        "chloroquine", "hydroxychloroquine", "phenelzine", "tranylcypromine",
        "rifampin", "carbamazepine", "phenytoin", "phenobarbital",
        "enzalutamide", "apalutamide", "st johns wort",
        "nirmatrelvir/ritonavir", "ritonavir", "cobicistat",
        "clarithromycin", "erythromycin", "paroxetine", "terbinafine",
        "fingolimod", "siponimod", "ocrelizumab", "rituximab",
        "diazepam", "methadone", "tamoxifen", "clopidogrel", "prasugrel",
    }
)
_PK_PROLONGED_INERTIA_INNS: frozenset[str] = frozenset(
    {
        "amlodipine", "digoxin", "warfarin", "acenocoumarol",
        "piroxicam", "tenoxicam", "meloxicam", "naproxen",
        "glibenclamide", "glimepiride", "allopurinol",
        "clonazepam", "clobazam", "semaglutide", "tirzepatide", "dulaglutide",
        "levothyroxine", "alendronate", "zoledronic acid", "azithromycin",
        "tadalafil", "verapamil", "diltiazem", "voriconazole", "itraconazole",
        "posaconazole", "ketoconazole", "fluconazole", "dronedarone", "sotalol",
    }
)
_PK_RAPID_REVERSIBLE_INNS: frozenset[str] = frozenset(
    {
        "esmolol", "heparin", "fentanyl", "hydromorphone", "propofol", "dexmedetomidine",
        "adenosine", "nicardipine", "nitroglycerin", "norepinephrine", "epinephrine",
        "insulin regular", "insulin aspart", "insulin lispro",
        "acetaminophen", "ibuprofen", "ketorolac", "dexketoprofen", "captopril",
        "furosemide", "torsemide", "bumetanide",
        "lorazepam", "oxazepam", "temazepam", "zolpidem", "zopiclone",
        "salbutamol", "ipratropium", "metformin", "repaglinide", "glipizide",
        "amoxicillin", "ampicillin", "cefazolin", "cefepime", "meropenem", "vancomycin",
        "piperacillin/tazobactam", "famotidine", "pantoprazole", "rabeprazole",
        "levetiracetam", "gabapentin", "pregabalin", "pravastatin", "rosuvastatin",
        "ondansetron", "sumatriptan", "desvenlafaxine", "bilastine", "cetirizine",
    }
)

# Hepatically/biliary-cleared nephrotoxins (must NOT be assigned high renal excretion f_e_act!)
_HEPATIC_NEPHROTOXINS_LOW_FE: frozenset[str] = frozenset(
    {"tacrolimus", "cyclosporine", "sirolimus", "everolimus", "amphotericin b", "deferasirox"}
)


def canonicalize_enzyme(raw_enzyme: str) -> str:
    clean = (raw_enzyme or "").strip()
    return _ENZYME_CANON_MAP.get(clean, clean)


@dataclass(frozen=True)
class EnzymePathwayEdge:
    """Single canonical enzyme/transporter kinetic interaction for Rowland-Giacomini."""

    enzyme: str
    role: Literal["substrate", "inhibitor", "inducer"]
    strength: str
    f_m: float = 0.0             # fraction metabolized via enzyme (for substrates)
    is_prodrug: bool = False
    rho_modifier: float = 1.0    # multiplicative effect on enzyme activity (for inh/ind)


@dataclass(frozen=True)
class DrugMechanisticTensor:
    """Unified Single-Source-of-Truth PK/PD/Target/Epistemic tensor μ(m, r)."""

    inn_en: str
    atc_code: str
    atc4: str
    is_heterogeneous_x_bucket: bool
    is_local_non_systemic: bool
    # Block A — Quantitative / Calibrated PK
    f_e_act: float
    f_sec_tubular: float
    f_h: float
    e_h: float
    f_bil: float
    f_b: float
    nti_score: float
    d_ph: float
    q_cat: float
    c_donor: float
    d_hd: float
    d_crrt: float
    do_not_crush: bool
    tubular_inhibitor_i: float
    enzyme_edges: tuple[EnzymePathwayEdge, ...]
    route_f_sys: dict[str, float] = field(default_factory=dict)
    # Block B — Signed 16-axis physiological PD vector [-1, +1]
    phi_pd: dict[str, float] = field(default_factory=dict)
    # Block C — Targets, atomic therapeutic pillars & MBE guideline lines
    targets: dict[str, float] = field(default_factory=dict)
    physiological_goals: tuple[str, ...] = ()
    therapeutic_pillars: tuple[str, ...] = ()
    guideline_lines: dict[str, tuple[float, str]] = field(default_factory=dict)
    discontinuation_criticality: float = 0.35
    onset_titration_profile: OnsetTitrationProfile = "days"
    active_renal_metabolite_risk: ActiveRenalMetaboliteRisk = "none"
    substitute_policy: SubstitutePolicy = "standard"
    therapeutic_entity_role: TherapeuticEntityRole = "standalone_active"
    formulary_maturity_tier: FormularyMaturityTier = "wide"
    # Block D — Epistemic Provenance & Uncertainty
    epistemic_layer: EpistemicLayer = "E2_MECHANISTIC"
    provenance: str = "hydrated_kb"
    sigma_pk: float = 0.25
    sigma_pd: float = 0.20
    epistemic_gap: bool = False
    has_direct_pk_data: bool = False
    has_direct_pd_data: bool = False
    curated_ddi_degree: int = 0
    pk_orthogonality_verified: bool = False
    pk_washout_inertia_tier: PkWashoutInertiaTier = "intermediate"

    def effective_phi(self, route: str | None = None) -> dict[str, float]:
        """Scale systemic PD vector by route systemic bioavailability F_sys(m, r)."""
        if route and route in self.route_f_sys:
            f_sys = self.route_f_sys[route]
        elif self.is_local_non_systemic:
            f_sys = 0.05
        else:
            f_sys = 1.0
        if abs(f_sys - 1.0) < 1e-6:
            return dict(self.phi_pd)
        return {k: round(v * f_sys, 3) for k, v in self.phi_pd.items()}

    def with_formulation(self, formulation_code: str | None) -> DrugMechanisticTensor:
        """Return a formulation-adjusted tensor (e.g. MMF -> EC-MPS Myfortic® immune to gastric pH)."""
        if formulation_code == "mycophenolate_ec_mps" and self.inn_en == "mycophenolate":
            return DrugMechanisticTensor(
                **{
                    **self.__dict__,
                    "d_ph": 0.05,
                    "provenance": "curated_smpc:ec_mps",
                }
            )
        return self


def _clamp(val: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, round(val, 3)))


def _merge_signed(cur: float, new_val: float) -> float:
    """Combine signed physiological pushes without exceeding [-1, +1] while preserving strongest signal."""
    if abs(cur) < 1e-6:
        return _clamp(new_val)
    if (cur > 0 and new_val > 0) or (cur < 0 and new_val < 0):
        return _clamp(cur if abs(cur) >= abs(new_val) else new_val)
    return _clamp(cur + new_val)


@lru_cache(maxsize=1)
def _curated_ddi_degrees() -> dict[str, int]:
    from app.data.ddi_curated import CURATED_DDIS

    deg: dict[str, int] = collections.Counter()
    for d in CURATED_DDIS:
        deg[d.drug_a] += 1
        deg[d.drug_b] += 1
    return dict(deg)


@lru_cache(maxsize=1)
def get_mechanistic_tensor_index() -> dict[str, DrugMechanisticTensor]:
    """Compile the Single-Source-of-Truth mechanistic tensor across all 1,170 INNs in <15 ms."""
    ddi_deg_map = _curated_ddi_degrees()
    tensors: dict[str, DrugMechanisticTensor] = {}

    for inn, entry in DRUG_BY_INN_EN.items():
        atc = (entry.atc_code or "").strip().upper()
        atc4 = atc[:5] if len(atc) >= 5 else ""
        is_x = bool(atc4 and atc4.endswith("X"))
        prior: Atc4MechanisticPrior | None = ATC4_MECHANISTIC_PRIORS.get(atc4)
        cur = CURATED_MECHANISTIC_TIER1.get(inn)

        is_local = inn in TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS
        pd_tags = set(PD_RISK_TAGS.get(inn, ()))
        tm = TRANSVERSAL_META_BY_INN.get(inn)
        poso = POSOLOGY_CURATED_TIER1.get(inn)
        srules = STRATUM_RULES_BY_INN.get(inn, ())
        enz_specs = ENZYME_ROLES_BY_DRUG.get(inn, ())

        # --- Block A: PK ---
        has_renal_poso = bool(
            poso and (poso.renal_max_daily_moderate_ckd or poso.renal_max_daily_severe_ckd or poso.renal_contra_severe_ckd)
        )
        has_renal_stratum = any(sr.source_kind == "renal" for sr in srules)
        has_hep_poso = bool(poso and (poso.hepatic_max_daily_dose or poso.hepatic_contra_impaired))
        has_hep_stratum = any(sr.source_kind == "hepatic" for sr in srules)

        # Renal excretion fraction f_e_act (separate true renal clearance from hepatic nephrotoxins!)
        if cur and cur.f_e_act is not None:
            f_e_act = cur.f_e_act
        elif inn in _HEPATIC_NEPHROTOXINS_LOW_FE:
            f_e_act = 0.03
        elif inn in (AKI_RAPID_ACCUMULATORS | HD_AVOID_OR_CONTRA_INNS):
            f_e_act = 0.80
        elif inn in HD_DIALYZABLE_POST_DOSE_INNS or has_renal_stratum:
            f_e_act = 0.70
        elif inn in RENAL_ALERTS_ES or has_renal_poso:
            f_e_act = 0.55
        elif prior and prior.f_e_act is not None:
            f_e_act = prior.f_e_act
        else:
            f_e_act = 0.15 if not is_local else 0.02

        # Hepatic fraction f_h & extraction E_H (enforce physiological mass balance f_e_act + f_h <= 1.0!)
        if cur and cur.f_h is not None:
            f_h = cur.f_h
        elif inn in (CHILD_PUGH_BC_CONTRA_INNS | CHILD_PUGH_C_CONTRA_B_REDUCE_INNS) or inn in HEPATIC_ALERTS_ES or has_hep_poso or has_hep_stratum or bool(enz_specs):
            f_h = round(max(0.10, min(0.95, 1.0 - f_e_act)), 2) if f_e_act >= 0.40 else max(0.65, round(1.0 - f_e_act, 2))
        elif prior and prior.f_h is not None:
            f_h = prior.f_h
        else:
            f_h = round(max(0.05, 1.0 - f_e_act), 2) if not is_local else 0.05

        if f_e_act + f_h > 1.0:
            if cur and cur.f_e_act is not None:
                f_h = round(max(0.0, 1.0 - f_e_act), 2)
            elif cur and cur.f_h is not None:
                f_e_act = round(max(0.0, 1.0 - f_h), 2)
            else:
                scale_cl = 1.0 / (f_e_act + f_h)
                f_e_act = round(f_e_act * scale_cl, 2)
                f_h = round(1.0 - f_e_act, 2)

        e_h = cur.e_h if (cur and cur.e_h is not None) else (prior.e_h if (prior and prior.e_h is not None) else (0.50 if inn in CHILD_PUGH_BC_CONTRA_INNS else 0.25))
        f_bil = cur.f_bil if cur else (0.60 if inn in CHOLESTASIS_BILIARY_INNS else 0.05)
        f_b = (
            0.0
            if inn == "lithium"
            else (
                cur.f_b
                if (cur and cur.f_b is not None)
                else (
                    0.95
                    if inn in HYPOALBUMINEMIA_FREE_FRACTION_INNS
                    else (prior.f_b if (prior and prior.f_b is not None) else 0.50)
                )
            )
        )
        f_sec = cur.f_sec_tubular if cur else 0.0
        tub_inh = cur.tubular_inhibitor_i if cur else 0.0

        nti_score = (
            cur.nti_score
            if (cur and cur.nti_score is not None and cur.nti_score > 0)
            else (
                0.85
                if (inn in NARROW_THERAPEUTIC_INDEX_NOTES_ES or inn in _EXTRA_NTI_INNS)
                else (prior.nti_score if prior else 0.0)
            )
        )
        d_ph = cur.d_ph if (cur and cur.d_ph is not None) else (
            0.75 if inn in _ACID_DEPENDENT_HIGH_DPH else (prior.d_ph if prior else 0.0)
        )
        sep_cat_h = getattr(tm.schedule, "separate_cations_h", None) if (tm and getattr(tm, "schedule", None)) else None
        q_cat = cur.q_cat if (cur and cur.q_cat is not None and cur.q_cat > 0) else (
            0.85 if (sep_cat_h and sep_cat_h > 0) else (prior.q_cat if prior else 0.0)
        )
        c_donor = cur.c_donor if (cur and cur.c_donor is not None) else (
            0.85 if inn in _ORAL_CATION_DONORS else (prior.c_donor if prior else 0.0)
        )
        d_hd = cur.d_hd if (cur and cur.d_hd is not None) else (
            0.70 if inn in HD_DIALYZABLE_POST_DOSE_INNS else (0.10 if f_b >= 0.85 else 0.30)
        )
        d_crrt = cur.d_crrt if (cur and cur.d_crrt is not None) else (
            0.75 if inn in CRRT_HIGH_CLEARANCE_INNS else 0.25
        )
        do_not_crush = bool(inn in ENTERAL_DO_NOT_CRUSH_INNS or (tm and getattr(tm, "do_not_crush", False)))

        # Unified canonical enzyme edges (BCRP -> ABCG2 + curated extras)
        edges_list: list[EnzymePathwayEdge] = []
        seen_edge_keys: set[tuple[str, str]] = set()
        for es in enz_specs:
            ce = canonicalize_enzyme(es.enzyme)
            role_k = es.role
            if (ce, role_k) in seen_edge_keys:
                continue
            seen_edge_keys.add((ce, role_k))
            if role_k == "substrate":
                fm_v = _FM_BY_STRENGTH.get(es.strength, 0.35)
                edges_list.append(EnzymePathwayEdge(ce, "substrate", es.strength, f_m=fm_v, is_prodrug=bool(es.is_prodrug_activation)))
            elif role_k == "inhibitor":
                rho_v = _RHO_INH_BY_STRENGTH.get(es.strength, 0.65)
                edges_list.append(EnzymePathwayEdge(ce, "inhibitor", es.strength, rho_modifier=rho_v))
            elif role_k == "inducer":
                rho_v = _RHO_IND_BY_STRENGTH.get(es.strength, 1.40)
                edges_list.append(EnzymePathwayEdge(ce, "inducer", es.strength, rho_modifier=rho_v))
        if cur and cur.extra_enzymes:
            for raw_e, role_k, strg, is_prod in cur.extra_enzymes:
                ce = canonicalize_enzyme(raw_e)
                if (ce, role_k) in seen_edge_keys:
                    continue
                seen_edge_keys.add((ce, role_k))
                if role_k == "substrate":
                    edges_list.append(EnzymePathwayEdge(ce, "substrate", strg, f_m=_FM_BY_STRENGTH.get(strg, 0.45), is_prodrug=is_prod))
                elif role_k == "inhibitor":
                    edges_list.append(EnzymePathwayEdge(ce, "inhibitor", strg, rho_modifier=_RHO_INH_BY_STRENGTH.get(strg, 0.55)))
                elif role_k == "inducer":
                    edges_list.append(EnzymePathwayEdge(ce, "inducer", strg, rho_modifier=_RHO_IND_BY_STRENGTH.get(strg, 1.50)))

        # --- Block B: 16-Axis Signed Physiological PD Vector ---
        phi: dict[str, float] = {ax: 0.0 for ax in PD_AXES}
        if prior:
            for k, v in prior.phi_pd.items():
                if k in phi:
                    phi[k] = v

        # Hydrate & unify from ALL existing silos (resolving QTc & HyperK+ class-set drift!)
        if inn in HYPERKALEMIA_TRAPS or inn in K_SPARING_AGENTS or "hyperkalemia" in pd_tags:
            phi["potassium"] = _merge_signed(phi["potassium"], 0.85 if inn in K_SPARING_AGENTS else 0.55)
        if inn in HYPOKALEMIA_INDUCERS or inn in K_DEPLETING_DIURETICS or "hypokalemia" in pd_tags:
            phi["potassium"] = _merge_signed(phi["potassium"], -0.75 if inn in K_DEPLETING_DIURETICS else -0.50)
        if inn in HYPONATREMIA_SIADH_TRIGGERS or "hyponatremia" in pd_tags:
            phi["sodium"] = _merge_signed(phi["sodium"], -0.55)
        if inn in HYPOMAGNESEMIA_INDUCERS:
            phi["magnesium"] = _merge_signed(phi["magnesium"], -0.50)
        if inn in SYSTEMIC_NSAIDS:
            phi["gfr_hemo"] = _merge_signed(phi["gfr_hemo"], -0.65)
            phi["nephro_direct"] = _merge_signed(phi["nephro_direct"], -0.45)
            phi["bleeding"] = _merge_signed(phi["bleeding"], 0.55)
            phi["bp"] = _merge_signed(phi["bp"], 0.35)
        if inn in RAAS_BLOCKERS:
            phi["gfr_hemo"] = _merge_signed(phi["gfr_hemo"], -0.35)
            phi["nephro_direct"] = _merge_signed(phi["nephro_direct"], 0.85)
            phi["bp"] = _merge_signed(phi["bp"], -0.70)
        if inn in SGLT2_INHIBITORS:
            phi["gfr_hemo"] = _merge_signed(phi["gfr_hemo"], -0.20)
            phi["nephro_direct"] = _merge_signed(phi["nephro_direct"], 0.85)
        if inn in AKI_DIRECT_NEPHROTOXINS and inn not in RAAS_BLOCKERS and inn not in SGLT2_INHIBITORS:
            phi["nephro_direct"] = _merge_signed(phi["nephro_direct"], -0.70)
        if "hypotension" in pd_tags or "antihypertensive" in pd_tags:
            phi["bp"] = _merge_signed(phi["bp"], -0.60)
        if "hypertension" in pd_tags:
            phi["bp"] = _merge_signed(phi["bp"], 0.35)
        if "bradycardia_av_block" in pd_tags:
            phi["hr"] = _merge_signed(phi["hr"], -0.70)
        if inn in HIGH_RISK_QTC_INNS or "qt_prolongation" in pd_tags:
            phi["qtc"] = _merge_signed(phi["qtc"], 0.70 if inn in HIGH_RISK_QTC_INNS else 0.40)
        if inn in CLASSIC_PPIS or atc4 == "A02BC":
            phi["gastric_ph"] = _merge_signed(phi["gastric_ph"], 0.95)
        acb_val = ACB_SCORE_BY_INN.get(inn, 0)
        if acb_val > 0 or "anticholinergic" in pd_tags:
            phi["acb"] = _merge_signed(phi["acb"], {1: 0.30, 2: 0.65, 3: 1.00}.get(acb_val, 0.55))
        # Separate true CNS depressants from indirect HE precipitants (PPIs/P-CABs/diuretics are NOT CNS sedatives!)
        he_cns_direct = HEPATIC_ENCEPHALOPATHY_PRECIPITANTS - CLASSIC_PPIS - PCAB_INNS - K_DEPLETING_DIURETICS
        if inn in SEDATIVE_BURDEN_INNS or inn in he_cns_direct or "cns_depression" in pd_tags:
            phi["cns_sed"] = _merge_signed(phi["cns_sed"], 0.65)
        if "seizure_threshold" in pd_tags and phi["cns_sed"] == 0.0:
            phi["cns_sed"] = -0.35
        if "serotonergic" in pd_tags or "maoi" in pd_tags:
            phi["serotonin"] = _merge_signed(phi["serotonin"], 0.90 if "maoi" in pd_tags else 0.65)
        if "bleeding_risk" in pd_tags or "anticoagulant" in pd_tags or "gi_bleed" in pd_tags:
            phi["bleeding"] = _merge_signed(phi["bleeding"], 0.90 if "anticoagulant" in pd_tags else 0.50)
        if "thrombosis_risk" in pd_tags:
            phi["bleeding"] = _merge_signed(phi["bleeding"], -0.55)
        if "myelosuppression" in pd_tags or "agranulocytosis_risk" in pd_tags:
            phi["myelo"] = _merge_signed(phi["myelo"], -0.65)
        if inn in HYPOGLYCEMIA_AND_MASKING_INNS or "hypoglycemia" in pd_tags:
            phi["glycemic"] = _merge_signed(phi["glycemic"], -0.55)
        if inn in HYPERGLYCEMIA_DKA_INNS:
            phi["glycemic"] = _merge_signed(phi["glycemic"], 0.55)
        if "immunosuppressive" in pd_tags:
            phi["immuno"] = _merge_signed(phi["immuno"], 0.80)

        # Tier-1 quantitative PD overrides take precedence (exact receptor pharmacology!)
        if cur and cur.phi_pd:
            for k, v in cur.phi_pd.items():
                if k in phi:
                    phi[k] = _clamp(v)

        # --- Block C: Molecular Targets, Atomic Therapeutic Pillars & Guideline Lines ---
        # v2.46.0 P0: explicit target-vector overrides for drugs whose WHO ATC-4 groups distinct mechanisms
        # (prevents mirabegron/vibegron inheriting CHRM3, lasmiditan inheriting HTR1B_1D, mosapride inheriting DRD2!)
        _EXACT_TARGET_OVERRIDES: dict[str, dict[str, float]] = {
            "mirabegron": {"ADRB3": 0.95},
            "vibegron": {"ADRB3": 0.95},
            "lasmiditan": {"HTR1F": 0.95},
            "mosapride": {"HTR4": 0.85},
            "prucalopride": {"HTR4": 0.90},
            "mebeverine": {"SMOOTH_MUSCLE_SPASMOLYSIS": 0.85},
            "trimebutine": {"OPIOID_PERIPHERAL_GI": 0.80, "SMOOTH_MUSCLE_SPASMOLYSIS": 0.75},
            "pinaverium": {"CA_L_GI_SMOOTH": -0.85, "SMOOTH_MUSCLE_SPASMOLYSIS": 0.80},
            "levodropropizine": {"PERIPHERAL_COUGH_C_FIBER": -0.85},
            "benzonatate": {"PERIPHERAL_STRETCH_RECEPTOR": -0.85},
            "azelastine": {"HRH1_LOCAL_NASAL": -0.90},
            "sodium alginate": {"GI_MECHANICAL_RAFT": 0.90},
        }
        if inn in _EXACT_TARGET_OVERRIDES:
            targets = dict(_EXACT_TARGET_OVERRIDES[inn])
        else:
            targets = dict(prior.targets) if prior else {}
            if cur and cur.targets:
                targets.update(cur.targets)
        goals_set: list[str] = list(prior.physiological_goals) if prior else []
        if cur and cur.physiological_goals:
            for g in cur.physiological_goals:
                if g not in goals_set:
                    goals_set.append(g)
        for p_id in _infer_atc_therapeutic_pillars(inn, atc, atc4):
            if p_id not in goals_set:
                goals_set.append(p_id)
        if inn in _SABA_RESCUE_INNS and "bronchodilation_beta2" in goals_set:
            goals_set = [g for g in goals_set if g != "bronchodilation_beta2"]
            if "bronchodilation_rescue_saba" not in goals_set:
                goals_set.insert(0, "bronchodilation_rescue_saba")
        if inn in _ANTIDOTE_REVERSAL_INNS:
            goals_set = ["anticoagulant_reversal_antidote"]
        if inn in _HERBAL_NON_RX_DIABETES_EXCLUSIONS:
            goals_set = ["herbal_supplement_adjunct"]

        g_lines: dict[str, tuple[float, str]] = {}
        has_avoid_caution_role = False
        has_first_line_role = False
        for role in DRUG_GUIDELINE_ROLES_MULTI.get(inn, ()):
            gid = getattr(role, "guideline_id", "")
            lcode = getattr(role, "treatment_line_code", "")
            grade = getattr(role, "recommendation_grade_es", None) or "Guía MBE"
            lscore = _LINE_SCORE_MAP.get(lcode, 0.50)
            if lcode == "avoid_caution":
                has_avoid_caution_role = True
            elif lcode in ("first_line", "first_line_comorbidity"):
                has_first_line_role = True
            if gid and (gid not in g_lines or lscore > g_lines[gid][0]):
                g_lines[gid] = (lscore, grade)

        onset_prof: OnsetTitrationProfile = (
            "slow_titration_weeks"
            if inn in _SLOW_TITRATION_WEEKS_INNS
            else ("immediate_loadable" if inn in _IMMEDIATE_LOADABLE_INNS else "days")
        )
        renal_metab_risk: ActiveRenalMetaboliteRisk = (
            "avoid_ckd3_plus"
            if inn in _AVOID_CKD3_PLUS_METABOLITE_INNS
            else (
                "avoid_ckd4_hd"
                if inn in _AVOID_CKD4_HD_METABOLITE_INNS
                else ("caution_ckd3" if inn in _CAUTION_CKD3_METABOLITE_INNS else "none")
            )
        )
        entity_role = classify_therapeutic_entity_role(inn)
        # v2.46.0 P0: population-scoped `avoid_caution` roles (e.g. pediatric benzonatate/levodropropizine or
        # geriatric lorazepam/levofloxacin/mosapride) MUST map to `caution_only` (guarded contextually by G3!),
        # NEVER globally lock `never_suggest_auto` across healthy young adults!
        if entity_role != "standalone_active" or inn in _NEVER_SUGGEST_AUTO_INNS:
            sub_policy: SubstitutePolicy = "never_suggest_auto"
        elif inn in GERIATRIC_ALERTS_ES or has_avoid_caution_role:
            sub_policy = "caution_only"
        elif has_first_line_role and inn in _UNIVERSAL_FORMULARY_INNS:
            sub_policy = "preferred"
        else:
            sub_policy = "standard"

        form_tier: FormularyMaturityTier = (
            "universal"
            if inn in _UNIVERSAL_FORMULARY_INNS
            else ("restricted" if inn in _RESTRICTED_FORMULARY_INNS else "wide")
        )

        disc_cls = getattr(tm, "discontinuation_class", "md_guided_pause_possible") if tm else "md_guided_pause_possible"
        disc_crit = {"never_stop_abruptly": 0.90, "taper_required": 0.70, "md_guided_pause_possible": 0.35}.get(disc_cls, 0.35)

        # --- Block D: Epistemic Provenance & Uncertainty ---
        has_direct_pk = bool(cur or enz_specs or has_renal_poso or has_hep_poso or has_renal_stratum or has_hep_stratum or inn in RENAL_ALERTS_ES or inn in HEPATIC_ALERTS_ES)
        has_direct_pd = bool(cur or pd_tags or acb_val > 0 or inn in HIGH_RISK_QTC_INNS or inn in HYPERKALEMIA_TRAPS or inn in HYPOKALEMIA_INDUCERS or inn in SYSTEMIC_NSAIDS or inn in RAAS_BLOCKERS)
        ddi_deg = ddi_deg_map.get(inn, 0)

        if cur is not None:
            ep_layer: EpistemicLayer = "E1_DIRECT"
            prov = f"curated_smpc:{cur.official_source[:48]}"
            sig_pk, sig_pd = 0.08, 0.08
            ep_gap = False
        elif has_direct_pk and has_direct_pd:
            ep_layer = "E1_DIRECT"
            prov = "hydrated_kb_full"
            sig_pk, sig_pd = 0.16, 0.14
            ep_gap = False
        elif has_direct_pk or has_direct_pd or ddi_deg > 0 or (prior is not None and not is_x):
            ep_layer = "E2_MECHANISTIC"
            prov = f"atc4_prior:{atc4}" if (prior and not has_direct_pd) else ("hydrated_kb_ddi" if ddi_deg > 0 and not (has_direct_pk or has_direct_pd) else "hydrated_kb_partial")
            sig_pk = prior.sigma_pk if prior else 0.32
            sig_pd = prior.sigma_pd if prior else 0.28
            ep_gap = bool(is_x and not (has_direct_pk and has_direct_pd) and ddi_deg == 0)
        else:
            ep_layer = "E3_EXPLORATORY"
            prov = f"atc4_heterogeneous:{atc4}" if is_x else f"sparse_entry:{atc4 or 'unknown'}"
            sig_pk, sig_pd = 0.65, 0.60
            ep_gap = True

        route_map = dict(cur.route_f_sys) if (cur and cur.route_f_sys) else ({"topical": 0.05} if is_local else {"oral": 1.0})

        tensors[inn] = DrugMechanisticTensor(
            inn_en=inn,
            atc_code=atc,
            atc4=atc4,
            is_heterogeneous_x_bucket=is_x,
            is_local_non_systemic=is_local,
            f_e_act=round(f_e_act, 3),
            f_sec_tubular=round(f_sec, 3),
            f_h=round(f_h, 3),
            e_h=round(e_h, 3),
            f_bil=round(f_bil, 3),
            f_b=round(f_b, 3),
            nti_score=round(nti_score, 3),
            d_ph=round(d_ph, 3),
            q_cat=round(q_cat, 3),
            c_donor=round(c_donor, 3),
            d_hd=round(d_hd, 3),
            d_crrt=round(d_crrt, 3),
            do_not_crush=do_not_crush,
            tubular_inhibitor_i=round(tub_inh, 3),
            enzyme_edges=tuple(edges_list),
            route_f_sys=route_map,
            phi_pd=phi,
            targets=targets,
            physiological_goals=tuple(goals_set),
            therapeutic_pillars=tuple(goals_set),
            guideline_lines=g_lines,
            discontinuation_criticality=disc_crit,
            onset_titration_profile=onset_prof,
            active_renal_metabolite_risk=renal_metab_risk,
            substitute_policy=sub_policy,
            therapeutic_entity_role=entity_role,
            formulary_maturity_tier=form_tier,
            epistemic_layer=ep_layer,
            provenance=prov,
            sigma_pk=round(sig_pk, 3),
            sigma_pd=round(sig_pd, 3),
            epistemic_gap=ep_gap,
            has_direct_pk_data=has_direct_pk,
            has_direct_pd_data=has_direct_pd,
            curated_ddi_degree=ddi_deg,
            pk_orthogonality_verified=bool(inn in _PK_ORTHOGONALITY_VERIFIED_INNS or cur is not None),
            pk_washout_inertia_tier=(
                "ultra_long_or_mbi"
                if inn in _PK_ULTRA_LONG_OR_MBI_INNS
                else (
                    "prolonged"
                    if inn in _PK_PROLONGED_INERTIA_INNS
                    else ("rapid" if inn in _PK_RAPID_REVERSIBLE_INNS else "intermediate")
                )
            ),
        )

    return tensors


def infer_mechanistic_tensor(
    inn_or_name: str,
    *,
    formulation_code: str | None = None,
) -> DrugMechanisticTensor:
    """Resolve μ(m, r) for ANY catalogued drug OR perform zero-shot INN-stem/ATC inference for unseen drugs."""
    idx = get_mechanistic_tensor_index()
    clean = (inn_or_name or "").strip().lower()
    if clean in idx:
        return idx[clean].with_formulation(formulation_code)

    hit, _ = find_local_drug(inn_or_name)
    if hit is not None and hit.inn_en in idx:
        return idx[hit.inn_en].with_formulation(formulation_code)

    # Zero-shot WHO INN-stem mechanistic inference for newly marketed / uncatalogued drugs (e.g. Sotagliflozina!)
    stem_hit = infer_atc4_from_inn_stem(inn_or_name)
    if stem_hit is not None:
        atc4, reason = stem_hit
        prior = ATC4_MECHANISTIC_PRIORS.get(atc4)
        phi = {ax: 0.0 for ax in PD_AXES}
        if prior:
            for k, v in prior.phi_pd.items():
                if k in phi:
                    phi[k] = v
        return DrugMechanisticTensor(
            inn_en=clean,
            atc_code=atc4,
            atc4=atc4,
            is_heterogeneous_x_bucket=atc4.endswith("X"),
            is_local_non_systemic=False,
            f_e_act=prior.f_e_act if (prior and prior.f_e_act is not None) else 0.30,
            f_sec_tubular=0.0,
            f_h=prior.f_h if (prior and prior.f_h is not None) else 0.70,
            e_h=prior.e_h if (prior and prior.e_h is not None) else 0.30,
            f_bil=0.05,
            f_b=prior.f_b if (prior and prior.f_b is not None) else 0.50,
            nti_score=prior.nti_score if prior else 0.0,
            d_ph=prior.d_ph if prior else 0.0,
            q_cat=prior.q_cat if prior else 0.0,
            c_donor=prior.c_donor if prior else 0.0,
            d_hd=0.25,
            d_crrt=0.25,
            do_not_crush=False,
            tubular_inhibitor_i=0.0,
            enzyme_edges=(),
            route_f_sys={"oral": 1.0},
            phi_pd=phi,
            targets=dict(prior.targets) if prior else {},
            physiological_goals=prior.physiological_goals if prior else (),
            therapeutic_pillars=prior.physiological_goals if prior else (),
            guideline_lines={},
            discontinuation_criticality=0.45,
            epistemic_layer="E2_MECHANISTIC",
            provenance=f"zero_shot_stem:{atc4}:{reason}",
            sigma_pk=0.45,
            sigma_pd=0.30,
            epistemic_gap=True,
            has_direct_pk_data=False,
            has_direct_pd_data=False,
            curated_ddi_degree=0,
        )

    # Completely unknown molecule: transparent E3_EXPLORATORY placeholder with high epistemic sigma
    return DrugMechanisticTensor(
        inn_en=clean,
        atc_code="",
        atc4="",
        is_heterogeneous_x_bucket=True,
        is_local_non_systemic=False,
        f_e_act=0.35,
        f_sec_tubular=0.0,
        f_h=0.65,
        e_h=0.30,
        f_bil=0.05,
        f_b=0.50,
        nti_score=0.0,
        d_ph=0.0,
        q_cat=0.0,
        c_donor=0.0,
        d_hd=0.25,
        d_crrt=0.25,
        do_not_crush=False,
        tubular_inhibitor_i=0.0,
        enzyme_edges=(),
        route_f_sys={"oral": 1.0},
        phi_pd={ax: 0.0 for ax in PD_AXES},
        targets={},
        physiological_goals=(),
        therapeutic_pillars=(),
        guideline_lines={},
        discontinuation_criticality=0.50,
        epistemic_layer="E3_EXPLORATORY",
        provenance="unknown_molecule",
        sigma_pk=0.80,
        sigma_pd=0.80,
        epistemic_gap=True,
        has_direct_pk_data=False,
        has_direct_pd_data=False,
        curated_ddi_degree=0,
    )


# --- Derived Single-Source-of-Truth Views (eliminating class-set drift across engines!) ---

@lru_cache(maxsize=1)
def get_unified_renal_clearance_inns() -> frozenset[str]:
    idx = get_mechanistic_tensor_index()
    return frozenset(
        inn for inn, t in idx.items() if not t.is_local_non_systemic and t.f_e_act >= 0.45
    )


@lru_cache(maxsize=1)
def get_unified_high_risk_qtc_inns() -> frozenset[str]:
    idx = get_mechanistic_tensor_index()
    return frozenset(
        inn for inn, t in idx.items() if not t.is_local_non_systemic and t.phi_pd.get("qtc", 0.0) >= 0.40
    )


@lru_cache(maxsize=1)
def get_unified_hyperkalemia_inns() -> frozenset[str]:
    idx = get_mechanistic_tensor_index()
    return frozenset(
        inn for inn, t in idx.items() if not t.is_local_non_systemic and t.phi_pd.get("potassium", 0.0) >= 0.40
    )


@lru_cache(maxsize=1)
def get_unified_ppi_pcab_inns() -> frozenset[str]:
    idx = get_mechanistic_tensor_index()
    return frozenset(
        inn for inn, t in idx.items() if t.atc4 == "A02BC" or t.phi_pd.get("gastric_ph", 0.0) >= 0.85
    )


def compute_epistemic_min(layers: list[EpistemicLayer]) -> EpistemicLayer:
    """Monotonic uncertainty invariant: Capa(A ∧ B) = min(Capa(A), Capa(B))."""
    if not layers:
        return "E3_EXPLORATORY"
    rank = {"E1_DIRECT": 2, "E2_MECHANISTIC": 1, "E3_EXPLORATORY": 0}
    inv = {2: "E1_DIRECT", 1: "E2_MECHANISTIC", 0: "E3_EXPLORATORY"}
    return inv[min(rank.get(l, 0) for l in layers)]  # type: ignore[return-value]


@lru_cache(maxsize=4096)
def shares_therapeutic_pillar(inn_a: str, inn_b: str) -> bool:
    """Strict therapeutic-pillar equivalence contract (v2.33.0): blocks cross-indication swaps by construction."""
    a = (inn_a or "").strip().lower()
    b = (inn_b or "").strip().lower()
    if not a or not b:
        return False
    if a == b:
        return True
    ta = infer_mechanistic_tensor(a)
    tb = infer_mechanistic_tensor(b)
    # Non-standalone entities (adjuvant beta-lactamase inhibitors, PK boosters, antidotes, electrolytes,
    # co-formulated halves, enablers) NEVER qualify as standalone therapeutic pillar equivalents!
    if ta.therapeutic_entity_role != "standalone_active" or tb.therapeutic_entity_role != "standalone_active":
        return False
    pa = set(ta.therapeutic_pillars or ta.physiological_goals)
    pb = set(tb.therapeutic_pillars or tb.physiological_goals)
    if pa and pb:
        return bool(pa & pb)
    if ta.atc4 and ta.atc4 == tb.atc4 and not ta.is_heterogeneous_x_bucket:
        return True
    return False
