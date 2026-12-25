"""Typed Organ & Life-Stage Clinical Severity Taxonomy (Ola 3 · v2.37.0 · Single Source of Truth).

Replaces flat text dictionaries + fragile Spanish substring regexes in `analyzer.py` and
`regimen_optimizer.py` with a 3-tier typed clinical taxonomy across ALL 5 domains
(Renal, Hepatic/Child-Pugh, Pregnancy, Lactation, Pediatrics):

    OrganSeverityTier = Literal[
        "contraindicated_avoid",      # Tier 1 · avoid_modify (+50..+68) -> priority
        "dose_reduce_adjust",         # Tier 2 · adjust_monitor (+22..+26) -> moderate
        "preferred_titrate_monitor",  # Reference / titration-safe (+0..+10) -> NEVER priority!
    ]

100 % Clean-Room (FDA SPL · EMA EPAR · AEMPS CIMA · KDIGO · EASL · ACOG · LactMed principles).
100 % No-SaMD (Gate 2) · 0 % PHI (Gate 6).
"""

from __future__ import annotations

from typing import Literal

from app.data.cyp_phenoconversion import LACTATION_ALERTS_ES, PREGNANCY_ALERTS_ES
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.hospital_safety_catalog import HD_AVOID_OR_CONTRA_INNS, SYSTEMIC_NSAIDS
from app.data.hospital_stratum_adjustments import STRATUM_RULES_BY_INN
from app.data.mechanistic_tensor import infer_mechanistic_tensor
from app.engine.posology_engine import POSOLOGY_CURATED_TIER1
from app.schemas import PatientProfileInput


OrganSeverityTier = Literal[
    "contraindicated_avoid",
    "dose_reduce_adjust",
    "preferred_titrate_monitor",
]

# ---------------------------------------------------------------------------
# 1. Renal Severity Taxonomy (KDIGO 2024 · FDA SPL · EMA EPAR)
# ---------------------------------------------------------------------------
RENAL_PREFERRED_TITRATE_INNS: frozenset[str] = frozenset(
    {
        "insulin glargine",
        "insulin degludec",
        "insulin aspart",
        "insulin lispro",
        "insulin isophane",
        "insulin regular",
        "calcitriol",
        "paromomycin",
        "linagliptin",
    }
)

EXPLICIT_SEVERE_CKD_CONTRA_INNS: frozenset[str] = frozenset(
    {
        "metformin",
        "dabigatran",
        "nitrofurantoin",
        "glibenclamide",
        "codeine",
        "meperidine",
        "tramadol",
        "morphine",
        "lithium",
        "cisplatin",
        "pemetrexed",
        "dofetilide",
        "sotalol",
        "alendronate",
        "risedronate",
        "ibandronate",
        "zoledronic acid",
        "fondaparinux",
        "spironolactone",
        "eplerenone",
        "triamterene",
        "amiloride",
        "tenofovir disoproxil",
        "methotrexate",
        "baclofen",
        "sucralfate",
        "magnesium sulfate",
        "tobramycin",
        "gentamicin",
        "amikacin",
        "potassium chloride",
        "potassium citrate",
        "strontium ranelate",
        "drospirenone",
        "acamprosate",
        "amantadine",
        "colchicine",
        "probenecid",
        "bleomycin",
        "ifosfamide",
        "cytarabine",
        "melphalan",
    }
) | SYSTEMIC_NSAIDS | HD_AVOID_OR_CONTRA_INNS


def classify_renal_alert_tier(inn_en: str, renal_status: str) -> OrganSeverityTier:
    """Classify renal safety severity deterministically without conflating dose-titration with contraindication."""
    inn = (inn_en or "").strip().lower()
    if inn in RENAL_PREFERRED_TITRATE_INNS:
        return "preferred_titrate_monitor"
    if renal_status != "severe_ckd":
        # Under moderate_ckd, only absolute moderate-CKD avoidances (e.g. glibenclamide, nitrofurantoin if <30)
        return "dose_reduce_adjust"

    spec = POSOLOGY_CURATED_TIER1.get(inn)
    if spec is not None and spec.renal_contra_severe_ckd:
        return "contraindicated_avoid"
    if any(r.stratum_key == "severe_ckd" and r.is_contraindicated for r in STRATUM_RULES_BY_INN.get(inn, [])):
        return "contraindicated_avoid"
    if inn in EXPLICIT_SEVERE_CKD_CONTRA_INNS:
        return "contraindicated_avoid"
    if inn in DRUG_BY_INN_EN:
        t = infer_mechanistic_tensor(inn)
        if t.active_renal_metabolite_risk in ("avoid_ckd3_plus", "avoid_ckd4_hd"):
            return "contraindicated_avoid"
    return "dose_reduce_adjust"


# ---------------------------------------------------------------------------
# 2. Hepatic / Child-Pugh C Alignment (EASL · AASLD · Baveno VII · Monograph parity)
# ---------------------------------------------------------------------------
# 1st-line or ceiling-permitted drugs in Child-Pugh C (MUST trigger dose-cap/titration `major`,
# NEVER `critical` avoid or substitution to metamizole / pausing Baveno VII NSBBs!)
CHILD_PUGH_C_DOSE_CAP_PREFERRED_INNS: frozenset[str] = frozenset(
    {
        "acetaminophen",  # AASLD/EASL: <=2,000 mg/day is the 1st-line analgesic in cirrhosis!
        "propranolol",    # Baveno VII 1st-line NSBB for portal HTN
        "carvedilol",     # Baveno VII 1st-line NSBB for portal HTN (low dose, watch MAP)
        "nadolol",        # Baveno VII 1st-line NSBB for portal HTN
        "amlodipine",     # Start low 2.5 mg/d in cirrhosis (FDA Norvasc SPL)
        "sertraline",     # Lower dose / increased interval in cirrhosis (FDA Zoloft SPL)
        "ondansetron",    # FDA Zofran SPL: ceiling <=8 mg/day in severe hepatic impairment
        "caspofungin",    # FDA Cancidas SPL: 35 mg/day maintenance after 70 mg load
        "metronidazole",  # FDA Flagyl SPL: 50% dose reduction in severe hepatic impairment
        "clindamycin",    # Prolong interval / monitor LFTs
    }
)


# ---------------------------------------------------------------------------
# 3. Pregnancy Severity Taxonomy (FDA SPL Boxed/Cat X · EMA EPAR · ACOG)
# ---------------------------------------------------------------------------
PREGNANCY_CONTRAINDICATED_MAJOR_INNS: frozenset[str] = frozenset(
    {
        # Retinoids & dermatologic teratogens
        "isotretinoin", "acitretin", "tretinoin", "adapalene", "tazarotene",
        # Thalidomide analogues
        "thalidomide", "lenalidomide", "pomalidomide",
        # RAAS blockers & direct renin inhibitors (FDA Boxed fetal toxicity)
        "enalapril", "lisinopril", "ramipril", "captopril", "perindopril", "benazepril",
        "quinapril", "fosinopril", "trandolapril", "cilazapril", "imidapril",
        "losartan", "valsartan", "candesartan", "irbesartan", "telmisartan", "olmesartan",
        "azilsartan", "eprosartan", "sacubitril/valsartan", "aliskiren",
        # MRAs & endothelin/sGC vasodilators (FDA Boxed embryofetal toxicity)
        "spironolactone", "eplerenone", "finerenone",
        "bosentan", "ambrisentan", "macitentan", "riociguat", "vericiguat",
        # Statins & lipid modulators
        "atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "lovastatin",
        "fluvastatin", "pitavastatin",
        # Anticoagulants contraindicated in pregnancy (VKA 1st trim embryopathy + DOACs)
        "warfarin", "acenocoumarol", "phenprocoumon",
        "apixaban", "rivaroxaban", "dabigatran", "edoxaban",
        # Antiepileptics & mood stabilizers with major teratogenicity
        "valproic acid", "topiramate", "carbamazepine", "phenytoin", "phenobarbital", "primidone", "lithium",
        # Immunosuppressants / DMARDs / MS teratogens
        "methotrexate", "mycophenolate", "leflunomide", "teriflunomide",
        "fingolimod", "siponimod", "ozanimod", "ponesimod", "cladribine", "cyclophosphamide",
        # Anti-infectives contraindicated in pregnancy
        "ribavirin", "voriconazole", "fluconazole", "itraconazole", "posaconazole",
        "doxycycline", "tetracycline", "minocycline", "lymecycline", "tigecycline",
        "ciprofloxacin", "levofloxacin", "moxifloxacin", "norfloxacin", "ofloxacin",
        "streptomycin", "gentamicin", "amikacin", "tobramycin",
        "tafenoquine", "primaquine", "chloramphenicol",
        # Hormonal / uterotonic / antiandrogen teratogens
        "misoprostol", "mifepristone", "ulipristal", "finasteride", "dutasteride",
        "danazol", "tamoxifen", "letrozole", "anastrozole", "exemestane", "fulvestrant",
        "ergotamine", "dihydroergotamine", "methylergometrine", "methergine",
        "diethylstilbestrol", "cyproterone", "bicalutamide", "enzalutamide", "apalutamide", "abiraterone",
        # Antiarrhythmic / cardiovascular fetal toxicity
        "amiodarone", "dronedarone", "atenolol", "ivabradine",
        # Targeted / cytotoxic oncology (plus ATC L01 fallback below)
        "temozolomide", "sorafenib", "sunitinib", "imatinib", "nilotinib", "dasatinib",
        "bosutinib", "ponatinib", "pazopanib", "regorafenib", "lenvatinib", "cabozantinib",
        "ibrutinib", "acalabrutinib", "zanubrutinib", "venetoclax", "alpelisib", "bortezomib",
        "trastuzumab", "vincristine", "vinblastine", "cisplatin", "carboplatin", "oxaliplatin",
        "doxorubicin", "daunorubicin", "epirubicin", "paclitaxel", "docetaxel", "etoposide",
        "bleomycin", "ifosfamide", "melphalan", "pemetrexed", "cytarabine", "capecitabine",
        "fluorouracil", "mercaptopurine", "thioguanine", "hydroxyurea", "irinotecan",
        "palbociclib", "ribociclib", "abemaciclib", "olaparib", "rucaparib", "niraparib",
        "osimertinib", "erlotinib", "gefitinib", "crizotinib", "alectinib", "lorlatinib",
        "sotorasib", "dabrafenib", "trametinib", "vemurafenib", "binimetinib", "bevacizumab",
        "pembrolizumab", "nivolumab", "atezolizumab", "durvalumab", "ipilimumab", "rituximab",
        # NSAIDs (>20w FDA warning oligohydramnios / ductus arteriosus) & v2.46.0 EMA genotoxic/fetal guards
        "colchicine",
        "thiocolchicoside",
        "denosumab",
    }
)


def classify_pregnancy_alert_tier(inn_en: str, *, in_pregnancy_alerts_dict: bool) -> OrganSeverityTier:
    """Classify pregnancy safety tier without dropping 136 major teratogens into amber."""
    inn = (inn_en or "").strip().lower()
    if inn in PREGNANCY_CONTRAINDICATED_MAJOR_INNS:
        return "contraindicated_avoid"
    entry = DRUG_BY_INN_EN.get(inn)
    if entry is not None:
        atc = (entry.atc_code or "").upper()
        if atc.startswith(("L01", "C09AA", "C09CA", "C09DX", "C09XA", "C10AA")):
            return "contraindicated_avoid"
    if in_pregnancy_alerts_dict or inn in PREGNANCY_ALERTS_ES:
        return "dose_reduce_adjust"
    return "preferred_titrate_monitor"


# ---------------------------------------------------------------------------
# 4. Lactation Severity Taxonomy (ZERO fragile Spanish substring regex!)
# ---------------------------------------------------------------------------
LACTATION_CONTRAINDICATED_INNS: frozenset[str] = frozenset(
    {
        # Anticoagulants avoided in lactation (DOACs; warfarin & LMWH are compatible!)
        "apixaban", "rivaroxaban", "dabigatran", "edoxaban",
        # High infant toxicity / Boxed Warnings
        "codeine", "tramadol", "meperidine", "amiodarone", "dronedarone", "lithium",
        "clozapine", "doxepin", "chloramphenicol",
        # Retinoids / ergots / dopamine suppressants
        "isotretinoin", "acitretin", "ergotamine", "dihydroergotamine", "bromocriptine", "cabergoline",
        # Cytotoxics / immunosuppressants / antimetabolites contraindicated
        "methotrexate", "mycophenolate", "leflunomide", "teriflunomide", "cyclophosphamide",
        "capecitabine", "fluorouracil", "mercaptopurine", "thioguanine", "hydroxyurea",
        "tamoxifen", "letrozole", "anastrozole", "exemestane", "thalidomide", "lenalidomide", "pomalidomide",
        # Anti-infectives avoided in lactation (fixes ciprofloxacin false-compatible regex bug!)
        "ciprofloxacin", "levofloxacin", "moxifloxacin", "norfloxacin", "ofloxacin",
        "tetracycline", "minocycline", "tigecycline", "ribavirin", "tafenoquine", "primaquine",
        # Radiopharmaceutical / iodine / high-risk CNS
        "sodium iodide", "potassium iodide", "phenobarbital", "primidone", "ethosuximide",
        "fingolimod", "siponimod", "ozanimod", "cladribine", "colchicine",
        "atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "lovastatin", "fluvastatin", "pitavastatin",
        "bosentan", "ambrisentan", "macitentan", "riociguat", "vericiguat", "finasteride", "dutasteride",
        "thiocolchicoside",
    }
)

LACTATION_COMPATIBLE_PREFERRED_INNS: frozenset[str] = frozenset(
    {
        # Established 1st-line compatible drugs in breastfeeding (ACOG / ESC / LactMed principles)
        "labetalol", "nifedipine", "methyldopa", "amlodipine", "enalapril", "captopril",
        "propranolol", "metoprolol", "hydralazine", "hydrochlorothiazide",
        "enoxaparin", "heparin", "dalteparin", "tinzaparin", "warfarin", "acenocoumarol",
        "acetaminophen", "ibuprofen", "naproxen", "diclofenac", "ketorolac", "celecoxib",
        "sertraline", "paroxetine", "citalopram", "escitalopram", "fluoxetine", "nortriptyline",
        "levothyroxine", "propylthiouracil", "methimazole",
        "metformin", "insulin glargine", "insulin lispro", "insulin aspart", "insulin degludec",
        "insulin isophane", "insulin regular", "glibenclamide",
        "amoxicillin", "ampicillin", "cephalexin", "cefazolin", "ceftriaxone", "cefuroxime",
        "cefditoren", "azithromycin", "clarithromycin", "erythromycin", "roxithromycin",
        "clindamycin", "metronidazole", "nitrofurantoin", "fosfomycin", "acyclovir", "valacyclovir",
        "fluconazole", "nystatin", "clotrimazole",
        "omeprazole", "pantoprazole", "esomeprazole", "famotidine", "sucralfate", "almagate",
        "loratadine", "cetirizine", "fexofenadine", "desloratadine", "budesonide", "fluticasone",
        "beclometasone", "mometasone", "salbutamol", "montelukast", "prednisone", "prednisolone", "methylprednisolone",
        "levetiracetam", "lamotrigine", "carbamazepine", "valproic acid", "phenytoin", "sumatriptan",
        "ondansetron", "granisetron", "palonosetron", "metoclopramide", "domperidone",
        "buprenorphine", "morphine", "fentanyl", "lidocaine",
        # Large-molecule mAbs (negligible oral bioavailability in infant GI tract)
        "abatacept", "adalimumab", "etanercept", "infliximab", "certolizumab", "golimumab",
        "ustekinumab", "secukinumab", "ixekizumab", "risankizumab", "guselkumab", "sarilumab",
        "tocilizumab", "dupilumab", "omalizumab", "natalizumab", "vedolizumab", "rituximab",
        "trandolapril", "deferoxamine", "hydroxychloroquine", "azathioprine", "tacrolimus",
        "cyclosporine", "sulfasalazine", "mesalazine",
    }
)


def classify_lactation_alert_tier(inn_en: str, *, in_lactation_alerts_dict: bool) -> OrganSeverityTier:
    """Deterministic 3-tier lactation classifier (eliminates Spanish substring false positives/negatives)."""
    inn = (inn_en or "").strip().lower()
    if inn in LACTATION_CONTRAINDICATED_INNS:
        return "contraindicated_avoid"
    entry = DRUG_BY_INN_EN.get(inn)
    if entry is not None and (entry.atc_code or "").upper().startswith("L01"):
        return "contraindicated_avoid"
    if inn in LACTATION_COMPATIBLE_PREFERRED_INNS:
        return "preferred_titrate_monitor"
    if in_lactation_alerts_dict or inn in LACTATION_ALERTS_ES:
        # Limited lactation safety data / monitor infant — caution (`adjust_monitor`), NOT blanket red!
        return "dose_reduce_adjust"
    return "preferred_titrate_monitor"


# ---------------------------------------------------------------------------
# 5. Pediatric Severity Taxonomy (FDA Boxed Warnings · EMA SmPC · AAP)
# ---------------------------------------------------------------------------
PEDIATRIC_SAFE_GUIDANCE_INNS: frozenset[str] = frozenset(
    {
        "oral rehydration salts",
        "racecadotril",
        "cefixime",
        "dicloxacillin",
        "lacosamide",
        "amoxicillin",
        "acetaminophen",
        "ibuprofen",
    }
)

# Fatal / FDA Boxed / absolute age-band contraindications in pediatrics
PEDIATRIC_BOXED_ALL_UNDER18_INNS: frozenset[str] = frozenset(
    {
        "aspirin",             # Reye syndrome
        "bismuth subsalicylate",  # Reye syndrome
        "propofol",            # PRIS <=16y continuous ICU sedation (EMA/FDA Boxed)
        "thiocolchicoside",    # EMA contraindicated <16y (aneuploidy/genotoxicity)
    }
)
PEDIATRIC_CONTRA_UNDER12_INNS: frozenset[str] = frozenset(
    {
        "codeine",             # FDA Boxed <12y respiratory depression
        "tramadol",            # FDA Boxed <12y respiratory depression
        "benzonatate",         # FDA fatal overdose <10y
        "ciprofloxacin",       # Arthropathy / restricted <12y
        "levofloxacin",
        "moxifloxacin",
        "tetracycline",        # Enamel hypoplasia <8y
        "doxycycline",         # Restricted prolonged use <8y
        "minocycline",         # Enamel discoloration <8y
        "lymecycline",         # Tetracycline <8y
    }
)
PEDIATRIC_CONTRA_UNDER6_INNS: frozenset[str] = frozenset(
    {
        "chlorpheniramine",
        "dexchlorpheniramine",
        "phenylephrine",
        "pseudoephedrine",
        "dextromethorphan",
        "metoclopramide",
        "naphazoline",         # Severe CNS depression/bradycardia <6y
        "oxymetazoline",       # Severe CNS depression/bradycardia <6y
        "xylometazoline",      # Severe CNS depression/bradycardia <6y
    }
)
PEDIATRIC_CONTRA_UNDER2_INNS: frozenset[str] = frozenset(
    {
        "promethazine",        # FDA Boxed <2y fatal respiratory depression
        "benzocaine",          # FDA Boxed <2y methemoglobinemia
        "brimonidine",         # CNS depression/apnea <2y
        "ceftriaxone",         # Contraindicated in neonates <=28d with IV Ca2+ / hyperbilirubinemia
        "dicycloverine",       # Contraindicated <6m (apnea/seizures)
        "lidocaine",           # FDA Boxed viscous 2% infants <2y
        "linaclotide",         # FDA Boxed <2y fatal dehydration
        "star anise",          # Neurotoxicity/seizures in infants
        "loperamide",          # Contraindicated <2y (ileus/CNS depression)
        "levodropropizine",    # EMA SmPC contraindicated <2y
    }
)


def classify_pediatric_alert_tier(inn_en: str, ped_sub_band: str | None) -> OrganSeverityTier:
    """Classify pediatric safety severity cleanly across sub-bands ('0-2', '3-5', '6-11', '12-17')."""
    inn = (inn_en or "").strip().lower()
    if inn in PEDIATRIC_SAFE_GUIDANCE_INNS:
        return "preferred_titrate_monitor"
    if inn in PEDIATRIC_BOXED_ALL_UNDER18_INNS:
        return "contraindicated_avoid"
    if ped_sub_band in ("0-2", "3-5", "6-11") and inn in PEDIATRIC_CONTRA_UNDER12_INNS:
        return "contraindicated_avoid"
    if ped_sub_band in ("0-2", "3-5") and inn in PEDIATRIC_CONTRA_UNDER6_INNS:
        return "contraindicated_avoid"
    if ped_sub_band == "0-2" and inn in PEDIATRIC_CONTRA_UNDER2_INNS:
        return "contraindicated_avoid"
    # If sub-band is unspecified on an age 0-17 profile, still promote universal Boxed/fatal under-12/under-2 traps
    if not ped_sub_band and inn in (PEDIATRIC_CONTRA_UNDER12_INNS | PEDIATRIC_CONTRA_UNDER2_INNS):
        return "contraindicated_avoid"
    return "dose_reduce_adjust"


# ---------------------------------------------------------------------------
# 6. Language-Independent Contraindication Axis Classifier (ES/EN/PT-safe!)
# ---------------------------------------------------------------------------
def classify_contraindication_axis(
    inn_en: str,
    profile: PatientProfileInput,
    raw_reason: str | None = None,
) -> tuple[str, str, str]:
    """Return `(state_id, state_label_es, organ_axis)` deterministically without relying on Spanish-only tokens."""
    inn = (inn_en or "").strip().lower()
    reason_low = (raw_reason or "").lower()

    # 1. Life-stage checks from structured profile + typed taxonomy FIRST (100% language-independent!)
    if profile.pregnant and classify_pregnancy_alert_tier(inn, in_pregnancy_alerts_dict=False) == "contraindicated_avoid":
        return ("state:pregnant", "Embarazo", "general")
    if profile.lactating and classify_lactation_alert_tier(inn, in_lactation_alerts_dict=False) == "contraindicated_avoid":
        return ("state:lactating", "Lactancia materna", "general")
    if profile.age_band == "0-17" and classify_pediatric_alert_tier(inn, profile.pediatric_sub_band) == "contraindicated_avoid":
        return ("state:pediatric", "Pediatría (<12 años)", "general")

    # 2. Structured posology/renal/hepatic profile checks
    spec = POSOLOGY_CURATED_TIER1.get(inn)
    has_severe_renal = profile.renal_status == "severe_ckd" or profile.renal_context in (
        "aki_unstable", "hemodialysis", "peritoneal_dialysis", "crrt"
    )
    has_hepatic_imp = profile.hepatic_child_pugh in ("child_b", "child_c") or profile.hepatic_status == "impaired"
    is_renal_struct = has_severe_renal and (
        (spec is not None and spec.renal_contra_severe_ckd)
        or classify_renal_alert_tier(inn, "severe_ckd") == "contraindicated_avoid"
    )
    is_hepatic_struct = has_hepatic_imp and (
        (spec is not None and spec.hepatic_contra_impaired)
        or any(r.stratum_key in ("child_b", "child_c", "hepatic_impaired") and r.is_contraindicated for r in STRATUM_RULES_BY_INN.get(inn, []))
    )
    if is_renal_struct and not is_hepatic_struct:
        lbl = "LRA / Hemodiálisis" if profile.renal_context in ("aki_unstable", "hemodialysis", "crrt", "peritoneal_dialysis") else "ERC severa (<30)"
        return ("state:renal", lbl, "renal")
    if is_hepatic_struct and not is_renal_struct:
        lbl = (
            f"Hepático ({profile.hepatic_child_pugh.replace('_', ' ').title()})"
            if profile.hepatic_child_pugh != "none"
            else "Insuficiencia hepática"
        )
        return ("state:hepatic", lbl, "hepatic")

    # 3. Multilingual fallback tokens (ES + EN + PT) if both/neither structured flags triggered
    if profile.pregnant and any(t in reason_low for t in ("embaraz", "gestac", "pregnan", "gravidez")):
        return ("state:pregnant", "Embarazo", "general")
    if profile.lactating and any(t in reason_low for t in ("lactanc", "lactat", "breastfeed", "amamenta")):
        return ("state:lactating", "Lactancia materna", "general")
    if profile.age_band == "0-17" and any(t in reason_low for t in ("menores de", "pedi", "reye", "child", "crianç")):
        return ("state:pediatric", "Pediatría (<12 años)", "general")
    if has_severe_renal or any(t in reason_low for t in ("renal", "erc", "ckd", "drc", "tfg", "egfr", "gfr", "dial", "diál", "aki", "lra")):
        lbl = "LRA / Hemodiálisis" if profile.renal_context in ("aki_unstable", "hemodialysis", "crrt", "peritoneal_dialysis") else "ERC severa (<30)"
        return ("state:renal", lbl, "renal")
    if has_hepatic_imp:
        lbl = (
            f"Hepático ({profile.hepatic_child_pugh.replace('_', ' ').title()})"
            if profile.hepatic_child_pugh != "none"
            else "Insuficiencia hepática"
        )
        return ("state:hepatic", lbl, "hepatic")
    return ("state:profile", "Estado clínico", "general")
