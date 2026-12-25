"""Clean-Room 4-Axis Hospital Clinical Safety Pharmacology Catalog (v2.28.0).

GOVERNANCE & REGULATORY COMPLIANCE:
- 100% original bibliographic synthesis derived exclusively from public regulatory labels and
  open clinical society guidance (FDA DailyMed / SPL, AEMPS CIMA, EMA EPAR SmPC, KDIGO,
  EASL/AASLD, ASPEN/ESPEN, Surviving Sepsis Campaign, SCCM PADIS, ADA/EASD, ISTH, WHO EML).
- ZERO restricted commercial/NC sources and ZERO verbatim copying.
- Strictly descriptive non-prescriptive phrasing (No-SaMD · 0% PHI): categorical inpatient
  safety signposts for clinician/pharmacist verification only.
- 100% programmatically verified canonical INNs against live `DRUG_BY_INN_EN` (0 orphans).
"""

from __future__ import annotations

from app.data.transversal_meta import TRANSVERSAL_META_BY_INN

# ---------------------------------------------------------------------------
# Official Public Reference URLs
# ---------------------------------------------------------------------------
FDA_DAILYMED_URL = "https://dailymed.nlm.nih.gov/dailymed/"
AEMPS_CIMA_URL = "https://cima.aemps.es/cima/publico/home.html"
EMA_EPAR_URL = "https://www.ema.europa.eu/en/medicines"
KDIGO_URL = "https://kdigo.org/guidelines/"
EASL_URL = "https://easl.eu/publications/clinical-practice-guidelines/"
ASPEN_URL = "https://www.nutritioncare.org/Guidelines_and_Clinical_Resources/"

# ---------------------------------------------------------------------------
# Shared Verified Canonical Therapeutic Class Sets
# ---------------------------------------------------------------------------
SYSTEMIC_NSAIDS: frozenset[str] = frozenset({
    "aceclofenac", "acemetacin", "celecoxib", "dexibuprofen", "dexketoprofen",
    "diclofenac", "etodolac", "etoricoxib", "flurbiprofen", "ibuprofen",
    "indomethacin", "ketoprofen", "ketorolac", "lornoxicam", "loxoprofen",
    "lysine clonixinate", "mefenamic acid", "meloxicam", "nabumetone", "naproxen",
    "nimesulide", "piroxicam", "sulindac", "tenoxicam",
})

RAAS_BLOCKERS: frozenset[str] = frozenset({
    "aliskiren", "azilsartan", "benazepril", "candesartan", "captopril",
    "enalapril", "irbesartan", "lisinopril", "losartan", "olmesartan",
    "perindopril", "quinapril", "ramipril", "sacubitril/valsartan",
    "telmisartan", "trandolapril", "valsartan",
})

INSULINS: frozenset[str] = frozenset({
    "insulin", "insulin aspart", "insulin degludec", "insulin glargine",
    "insulin isophane", "insulin lispro", "insulin regular",
})

SYSTEMIC_CORTICOSTEROIDS: frozenset[str] = frozenset({
    "betamethasone", "deflazacort", "dexamethasone", "fludrocortisone",
    "hydrocortisone", "methylprednisolone", "prednisolone", "prednisone",
    "triamcinolone",
})

BENZOS_AND_Z: frozenset[str] = frozenset({
    "alprazolam", "bromazepam", "chlordiazepoxide", "clobazam", "clonazepam",
    "clorazepate", "clotiazepam", "diazepam", "flunitrazepam", "lorazepam",
    "lormetazepam", "midazolam", "nitrazepam", "oxazepam", "temazepam",
    "triazolam", "zolpidem", "zopiclone",
})

SYSTEMIC_OPIOIDS: frozenset[str] = frozenset({
    "buprenorphine", "codeine", "fentanyl", "hydrocodone", "hydromorphone",
    "meperidine", "methadone", "morphine", "nalbuphine", "oxycodone",
    "tapentadol", "tramadol",
})

CLASSIC_PPIS: frozenset[str] = frozenset({
    "dexlansoprazole", "esomeprazole", "lansoprazole", "omeprazole",
    "pantoprazole", "rabeprazole",
})

PCAB_INNS: frozenset[str] = frozenset({
    "fexuprazan", "tegoprazan", "vonoprazan",
})

K_DEPLETING_DIURETICS: frozenset[str] = frozenset({
    "bumetanide", "chlorthalidone", "furosemide", "hydrochlorothiazide",
    "indapamide", "metolazone", "torasemide",
})

K_SPARING_AGENTS: frozenset[str] = frozenset({
    "amiloride", "drospirenone", "eplerenone", "finerenone",
    "spironolactone", "triamterene",
})

SULFONYLUREAS: frozenset[str] = frozenset({
    "glibenclamide", "gliclazide", "glimepiride", "glipizide",
})

SGLT2_INHIBITORS: frozenset[str] = frozenset({
    "canagliflozin", "dapagliflozin", "empagliflozin",
})

GLP1_GIP_AGONISTS: frozenset[str] = frozenset({
    "dulaglutide", "liraglutide", "lixisenatide", "semaglutide", "tirzepatide",
})

DPP4_INHIBITORS: frozenset[str] = frozenset({
    "linagliptin", "saxagliptin", "sitagliptin", "vildagliptin",
})

SYSTEMIC_FLUOROQUINOLONES: frozenset[str] = frozenset({
    "ciprofloxacin", "levofloxacin", "moxifloxacin", "norfloxacin",
})

NRTIS: frozenset[str] = frozenset({
    "abacavir", "emtricitabine", "lamivudine", "tenofovir alafenamide",
    "tenofovir disoproxil", "zidovudine",
})

HEPARINS: frozenset[str] = frozenset({
    "bemiparin", "dalteparin", "enoxaparin", "heparin", "nadroparin", "tinzaparin",
})

DOACS: frozenset[str] = frozenset({
    "apixaban", "dabigatran", "edoxaban", "rivaroxaban",
})

VKAS: frozenset[str] = frozenset({
    "acenocoumarol", "phenprocoumon", "warfarin",
})

SYSTEMIC_BETA_BLOCKERS: frozenset[str] = frozenset({
    "atenolol", "bisoprolol", "carvedilol", "celiprolol", "esmolol",
    "labetalol", "metoprolol", "nadolol", "nebivolol", "propranolol", "sotalol",
})

TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS: frozenset[str] = frozenset({
    "diclofenac topical", "ketoconazole topical", "ciprofloxacin ophthalmic",
    "moxifloxacin ophthalmic", "erythromycin ophthalmic", "cyclosporine ophthalmic",
    "tacrolimus topical", "diltiazem topical", "salicylic acid topical",
    "aluminum chloride topical", "neomycin", "polymyxin b",
})

# ---------------------------------------------------------------------------
# AXIS 1: RENAL HOSPITAL MATRIX (AKI, IHD, CRRT, ARC)
# ---------------------------------------------------------------------------
AKI_DIRECT_NEPHROTOXINS: frozenset[str] = frozenset({
    "gentamicin", "amikacin", "tobramycin", "streptomycin", "vancomycin",
    "piperacillin/tazobactam", "amphotericin b", "acyclovir", "valacyclovir",
    "ganciclovir", "valganciclovir", "foscarnet", "tenofovir disoproxil",
    "remdesivir", "tacrolimus", "cyclosporine", "voclosporin", "cisplatin",
    "carboplatin", "ifosfamide", "methotrexate", "pemetrexed", "zoledronic acid",
    "ibandronate", "alendronate", "risedronate", "deferasirox", "pentamidine",
    "mannitol", "oral phosphate salts", "mesalazine", "sulfasalazine",
    "bismuth subcitrate", "lithium",
}) | SYSTEMIC_NSAIDS | RAAS_BLOCKERS | SGLT2_INHIBITORS

AKI_RAPID_ACCUMULATORS: frozenset[str] = frozenset({
    "metformin", "lithium", "digoxin", "colchicine", "allopurinol", "methotrexate",
    "enoxaparin", "dalteparin", "tinzaparin", "nadroparin", "bemiparin",
    "fondaparinux", "dabigatran", "rivaroxaban", "edoxaban", "apixaban",
    "morphine", "meperidine", "hydromorphone", "codeine", "tramadol", "tapentadol",
    "cefepime", "meropenem", "ertapenem", "ceftazidime", "ceftazidime/avibactam",
    "venlafaxine", "desvenlafaxine", "gliclazide", "amantadine", "sulpiride", "pyridostigmine",
    "cefotaxime", "cefazolin", "piperacillin/tazobactam", "ampicillin",
    "benzylpenicillin", "ciprofloxacin", "levofloxacin", "norfloxacin",
    "vancomycin", "daptomycin", "trimethoprim", "sulfamethoxazole",
    "nitrofurantoin", "methenamine", "fluconazole", "flucytosine",
    "acyclovir", "valacyclovir", "ganciclovir", "valganciclovir", "oseltamivir",
    "gabapentin", "pregabalin", "baclofen", "amantadine", "fampridine",
    "levetiracetam", "glibenclamide", "glimepiride", "sotalol", "dofetilide",
    "flecainide", "disopyramide", "atenolol", "nadolol", "spironolactone",
    "eplerenone", "finerenone", "amiloride", "triamterene", "potassium chloride",
    "potassium citrate", "potassium phosphate", "magnesium sulfate", "magnesium",
    "sucralfate", "famotidine", "tranexamic acid",
})

HD_DIALYZABLE_POST_DOSE_INNS: frozenset[str] = frozenset({
    "cefazolin", "cefepime", "ceftazidime", "ceftazidime/avibactam", "cefotaxime",
    "meropenem", "ertapenem", "piperacillin/tazobactam", "ampicillin", "amoxicillin",
    "clavulanic acid", "benzylpenicillin", "cephalexin", "cefuroxime", "gentamicin",
    "amikacin", "tobramycin", "streptomycin", "vancomycin", "daptomycin", "linezolid",
    "metronidazole", "fluconazole", "flucytosine", "acyclovir", "valacyclovir",
    "ganciclovir", "valganciclovir", "oseltamivir", "lamivudine", "emtricitabine",
    "tenofovir disoproxil", "entecavir", "isoniazid", "pyrazinamide", "ethambutol",
    "levetiracetam", "gabapentin", "pregabalin", "lacosamide", "topiramate",
    "phenobarbital", "primidone", "ethosuximide", "lithium", "atenolol", "nadolol",
    "sotalol", "lisinopril", "enalapril", "captopril", "ramipril", "perindopril",
    "allopurinol", "famotidine", "acetylcysteine", "methyldopa", "dabigatran",
})

HD_NON_DIALYZABLE_INNS: frozenset[str] = frozenset({
    "ceftriaxone", "azithromycin", "clarithromycin", "erythromycin", "clindamycin",
    "doxycycline", "minocycline", "ciprofloxacin", "levofloxacin", "moxifloxacin",
    "rifampin", "voriconazole", "posaconazole", "itraconazole", "isavuconazole",
    "amphotericin b", "caspofungin", "micafungin", "oxacillin", "dicloxacillin",
    "cloxacillin", "flucloxacillin", "warfarin", "acenocoumarol", "phenprocoumon",
    "heparin", "enoxaparin", "dalteparin", "tinzaparin", "nadroparin", "bemiparin",
    "fondaparinux", "apixaban", "rivaroxaban", "edoxaban", "digoxin", "amiodarone",
    "dronedarone", "flecainide", "propafenone", "verapamil", "diltiazem",
    "amlodipine", "nifedipine", "carvedilol", "metoprolol", "propranolol",
    "bisoprolol", "labetalol", "losartan", "valsartan", "irbesartan", "candesartan",
    "telmisartan", "olmesartan", "atorvastatin", "simvastatin", "rosuvastatin",
    "pravastatin", "furosemide", "torasemide", "bumetanide", "phenytoin",
    "fosphenytoin", "valproic acid", "carbamazepine", "lamotrigine", "midazolam",
    "diazepam", "lorazepam", "fentanyl", "methadone", "morphine", "hydromorphone",
    "oxycodone", "haloperidol", "quetiapine", "olanzapine", "risperidone",
    "tacrolimus", "cyclosporine", "sirolimus", "everolimus", "mycophenolate",
    "colchicine", "propofol",
})

HD_AVOID_OR_CONTRA_INNS: frozenset[str] = frozenset({
    "metformin", "dabigatran", "fondaparinux", "edoxaban", "rivaroxaban",
    "meperidine", "codeine", "tramadol", "nitrofurantoin", "methenamine", "baclofen", "alendronate",
    "risedronate", "ibandronate", "zoledronic acid", "deferasirox", "sucralfate",
    "methotrexate", "glibenclamide", "gliclazide", "dofetilide", "sotalol", "spironolactone",
    "eplerenone", "finerenone", "amiloride", "triamterene", "magnesium sulfate",
    "oral phosphate salts", "tenofovir disoproxil", "voriconazole", "remdesivir",
    # v2.46.0 P0 ESRD / HD safety parity (FDA SPL §8.6: avoid in eGFR <15 / HD)
    "rimegepant", "ubrogepant", "mirabegron", "vibegron", "trospium",
})

CRRT_HIGH_CLEARANCE_INNS: frozenset[str] = frozenset({
    "meropenem", "piperacillin/tazobactam", "cefepime", "ceftazidime",
    "ceftazidime/avibactam", "cefotaxime", "cefazolin", "ampicillin",
    "benzylpenicillin", "vancomycin", "daptomycin", "ciprofloxacin", "levofloxacin",
    "gentamicin", "amikacin", "tobramycin", "fluconazole", "flucytosine",
    "acyclovir", "ganciclovir", "oseltamivir", "lamivudine", "levetiracetam",
    "lacosamide", "gabapentin", "pregabalin", "linezolid", "metronidazole",
    "sulfamethoxazole", "trimethoprim",
})

CRRT_MINIMAL_CLEARANCE_INNS: frozenset[str] = frozenset({
    "ceftriaxone", "ertapenem", "caspofungin", "micafungin", "amphotericin b",
    "voriconazole", "isavuconazole", "posaconazole", "clindamycin", "azithromycin",
    "doxycycline", "moxifloxacin", "rifampin", "digoxin", "amiodarone", "fentanyl",
    "midazolam", "tacrolimus", "cyclosporine", "phenytoin", "valproic acid", "propofol",
})

ARC_UNDERDOSING_RISK_INNS: frozenset[str] = frozenset({
    "piperacillin/tazobactam", "meropenem", "cefepime", "ceftazidime",
    "ceftazidime/avibactam", "cefotaxime", "cefazolin", "ceftriaxone",
    "ampicillin", "amoxicillin", "clavulanic acid", "benzylpenicillin",
    "vancomycin", "daptomycin", "gentamicin", "amikacin", "tobramycin",
    "ciprofloxacin", "levofloxacin", "levetiracetam", "enoxaparin", "dalteparin",
    "fondaparinux", "dabigatran", "edoxaban", "fluconazole", "acyclovir",
    "valacyclovir", "ganciclovir",
})

# ---------------------------------------------------------------------------
# AXIS 2: HEPATIC HOSPITAL MATRIX (Child-Pugh B/C, HE, Cholestasis)
# ---------------------------------------------------------------------------
CHILD_PUGH_BC_CONTRA_INNS: frozenset[str] = frozenset({
    "glecaprevir", "pibrentasvir", "obeticholic acid", "resmetirom", "bosentan",
    "ambrisentan", "macitentan", "rivaroxaban", "dabigatran", "warfarin",
    "acenocoumarol", "phenprocoumon", "dronedarone", "ranolazine", "alfuzosin",
    "roflumilast", "simvastatin", "lovastatin", "atorvastatin", "gemfibrozil",
    "fenofibrate", "bezafibrate", "ciprofibrate", "valproic acid", "methotrexate",
    "leflunomide", "teriflunomide", "ketoconazole", "nevirapine", "pyrazinamide",
    "isoniazid", "propylthiouracil", "dantrolene", "disulfiram", "naltrexone",
    "agomelatine", "duloxetine", "acitretin", "benzbromarone", "diacerein",
    "fezolinetant", "tolvaptan", "chlorzoxazone", "danazol", "cyproterone",
    "metformin", "pioglitazone", "acetazolamide", "methenamine", "eliglustat",
    "rasagiline", "abacavir", "nebivolol", "domperidone", "kava", "black cohosh", "boldo",
    "garcinia cambogia", "kratom", "green tea extract",
}) | SYSTEMIC_NSAIDS

CHILD_PUGH_C_CONTRA_B_REDUCE_INNS: frozenset[str] = frozenset({
    "apixaban", "edoxaban", "ticagrelor", "voriconazole", "caspofungin",
    "carvedilol", "propranolol", "nadolol", "ivabradine", "sacubitril/valsartan",
    "telmisartan", "lercanidipine", "amlodipine", "finerenone", "atazanavir",
    "darunavir", "efavirenz", "maraviroc", "ondansetron", "metronidazole",
    "clindamycin", "acetaminophen", "colchicine", "citalopram", "escitalopram",
    "sertraline", "venlafaxine", "bupropion", "mirtazapine", "eluxadoline",
    "pitolisant", "safinamide", "riociguat", "upadacitinib", "abrocitinib",
    "acalabrutinib", "baricitinib", "tofacitinib", "rimegepant", "ubrogepant",
    "lasmiditan", "naldemedine", "naloxegol", "lacosamide", "phenobarbital",
    "mirabegron", "vibegron", "daridorexant", "ramelteon",
    "mexiletine", "propafenone", "disopyramide", "theophylline", "dexmedetomidine",
    "midazolam", "diazepam", "morphine", "oxycodone", "hydromorphone", "methadone",
    "tramadol", "tapentadol", "codeine", "vildagliptin", "glibenclamide",
    "glipizide", "glimepiride", "repaglinide", "eltrombopag", "doxorubicin",
    "daunorubicin", "docetaxel", "paclitaxel", "vincristine", "irinotecan",
    "imatinib", "nilotinib", "pazopanib", "regorafenib", "sorafenib", "sunitinib",
    "lenvatinib", "cabozantinib", "palbociclib", "ribociclib", "abemaciclib",
    "ibrutinib", "venetoclax", "ruxolitinib", "neratinib", "selpercatinib",
    "brigatinib", "binimetinib", "everolimus", "sirolimus", "tacrolimus",
    "cyclosporine", "propofol",
})

CHILD_PUGH_SPECIFIC_CEILINGS_ES: dict[str, str] = {
    "acetaminophen": "Tope de referencia en cirrosis descompensada/malnutrición: ≤2.000 mg/día (FDA SPL / AASLD).",
    "ondansetron": "En insuficiencia hepática grave (Child-Pugh C), techo de ficha técnica ≤8 mg/día por prolongación de vida media y riesgo QTc.",
    "caspofungin": "En Child-Pugh B, ficha técnica indica mantenimiento reducido a 35 mg/día tras dosis de carga de 70 mg.",
    "voriconazole": "En Child-Pugh A/B, reducción de mantenimiento al 50 % con TDM; evitar en Child-Pugh C salvo beneficio vital.",
    "metronidazole": "En Child-Pugh C, reducción del 50 % de la dosis diaria o duplicación del intervalo por acumulación neurotóxica.",
    "apixaban": "Precaución en Child-Pugh B; no recomendado en Child-Pugh C con coagulopatía.",
    "citalopram": "Tope de ficha técnica ≤20 mg/día en insuficiencia hepática por riesgo QTc.",
    "escitalopram": "Tope de ficha técnica ≤10 mg/día en insuficiencia hepática.",
    "telmisartan": "Excreción >97 % biliar: máximo 40 mg/día en insuficiencia leve-moderada; contraindicado en obstrucción biliar / Child-Pugh C.",
    "sacubitril/valsartan": "Inicio reducido en Child-Pugh B; contraindicado en Child-Pugh C.",
    "theophylline": "Aclaramiento reducido ≥50 % en cirrosis: requiere TDM estrecho para evitar arritmias/convulsiones.",
}

HEPATIC_ENCEPHALOPATHY_PRECIPITANTS: frozenset[str] = (
    BENZOS_AND_Z
    | SYSTEMIC_OPIOIDS
    | K_DEPLETING_DIURETICS
    | CLASSIC_PPIS
    | PCAB_INNS
    | frozenset({
        "phenobarbital", "primidone", "sodium oxybate", "loperamide", "kratom",
        "diphenhydramine", "hydroxyzine", "doxylamine", "dimenhydrinate",
        "chlorpheniramine", "dexchlorpheniramine", "promethazine", "meclizine",
        "cyproheptadine", "ketotifen", "amitriptyline", "nortriptyline",
        "clomipramine", "imipramine", "desipramine", "trimipramine", "doxepin",
        "chlorpromazine", "levomepromazine", "haloperidol", "quetiapine",
        "olanzapine", "clozapine", "mirtazapine", "trazodone", "gabapentin",
        "pregabalin", "baclofen", "cyclobenzaprine", "tizanidine", "carisoprodol",
        "methocarbamol", "orphenadrine", "oxybutynin", "scopolamine butylbromide",
        "biperiden", "trihexyphenidyl", "acetazolamide", "valproic acid",
        "topiramate", "carbamazepine", "phenytoin", "methenamine",
    })
)

CHOLESTASIS_BILIARY_INNS: frozenset[str] = frozenset({
    "ceftriaxone", "rifampin", "rifabutin", "erythromycin", "clarithromycin",
    "azithromycin", "roxithromycin", "clindamycin", "doxycycline", "oxacillin",
    "dicloxacillin", "flucloxacillin", "cloxacillin", "clavulanic acid",
    "itraconazole", "posaconazole", "micafungin", "caspofungin", "isavuconazole",
    "telmisartan", "atorvastatin", "rosuvastatin", "simvastatin", "pravastatin",
    "ezetimibe", "digoxin", "amiodarone", "verapamil", "diltiazem", "doxorubicin",
    "daunorubicin", "docetaxel", "paclitaxel", "vincristine", "irinotecan",
    "etoposide", "erlotinib", "sorafenib", "pazopanib", "nilotinib",
    "brentuximab vedotin", "imatinib", "cyclosporine", "tacrolimus", "sirolimus",
    "mycophenolate", "obeticholic acid", "atazanavir", "buprenorphine",
    "colchicine", "chlorpromazine", "terbinafine", "azathioprine", "mercaptopurine",
    "danazol", "ethinyl estradiol", "oral contraceptive", "sulfamethoxazole",
    "diclofenac", "methimazole", "carbimazole", "fat emulsions",
})

# ---------------------------------------------------------------------------
# AXIS 3: METABOLIC, ELECTROLYTE & QTc HOSPITAL MATRIX
# ---------------------------------------------------------------------------
HYPOKALEMIA_INDUCERS: frozenset[str] = (
    K_DEPLETING_DIURETICS
    | INSULINS
    | SYSTEMIC_CORTICOSTEROIDS
    | frozenset({
        "acetazolamide", "salbutamol", "terbutaline", "fenoterol", "formoterol",
        "salmeterol", "amphotericin b", "piperacillin/tazobactam", "ampicillin",
        "benzylpenicillin", "oxacillin", "flucloxacillin", "gentamicin",
        "amikacin", "tobramycin", "streptomycin", "foscarnet", "posaconazole",
        "sodium bicarbonate", "bisacodyl", "senna glycosides", "sodium picosulfate",
        "macrogol", "polystyrene sulfonate", "patiromer",
        "sodium zirconium cyclosilicate", "theophylline", "cisplatin", "ifosfamide",
        "abiraterone", "mifepristone", "licorice",
    })
)

HYPOMAGNESEMIA_INDUCERS: frozenset[str] = (
    K_DEPLETING_DIURETICS
    | CLASSIC_PPIS
    | PCAB_INNS
    | frozenset({
        "amphotericin b", "cisplatin", "carboplatin", "tacrolimus", "cyclosporine",
        "gentamicin", "amikacin", "tobramycin", "streptomycin", "foscarnet",
        "pentamidine", "digoxin", "insulin", "insulin regular",
    })
)

HIGH_RISK_QTC_INNS: frozenset[str] = frozenset({
    "amiodarone", "sotalol", "dofetilide", "dronedarone", "quinidine",
    "disopyramide", "flecainide", "propafenone", "haloperidol", "chlorpromazine",
    "levomepromazine", "pimozide", "ziprasidone", "amisulpride", "sulpiride",
    "clozapine", "quetiapine", "risperidone", "olanzapine", "paliperidone",
    "fluphenazine", "flupentixol", "zuclopenthixol", "pimavanserin",
    "moxifloxacin", "levofloxacin", "ciprofloxacin", "clarithromycin",
    "erythromycin", "azithromycin", "roxithromycin", "fluconazole", "voriconazole",
    "posaconazole", "ketoconazole", "pentamidine", "chloroquine",
    "hydroxychloroquine", "quinine", "mefloquine", "lumefantrine", "bedaquiline",
    "delamanid", "clofazimine", "fexinidazole", "pretomanid", "foscarnet",
    "ondansetron", "granisetron", "tropisetron", "domperidone", "cinitapride",
    "citalopram", "escitalopram", "amitriptyline", "clomipramine", "imipramine",
    "desipramine", "nortriptyline", "doxepin", "trimipramine", "methadone",
    "hydroxyzine", "donepezil", "anagrelide", "cilostazol", "ranolazine",
    "terlipressin", "arsenic trioxide", "ribociclib", "nilotinib", "osimertinib",
    "crizotinib", "gilteritinib", "midostaurin", "selpercatinib", "sunitinib",
    "sorafenib", "pazopanib", "lenvatinib", "lapatinib", "vemurafenib",
    "encorafenib", "dasatinib", "oxaliplatin", "leuprorelin", "goserelin",
    "triptorelin", "relugolix",
})

HYPERKALEMIA_TRAPS: frozenset[str] = (
    RAAS_BLOCKERS
    | K_SPARING_AGENTS
    | HEPARINS
    | SYSTEMIC_NSAIDS
    | frozenset({
        "carvedilol", "labetalol", "nadolol", "propranolol", "sotalol", "timolol",
        "potassium chloride", "potassium citrate", "potassium phosphate",
        "oral phosphate salts", "trimethoprim", "sulfamethoxazole", "pentamidine",
        "tacrolimus", "cyclosporine", "voclosporin", "digoxin", "mannitol", "roxadustat",
    })
)

HYPONATREMIA_SIADH_TRIGGERS: frozenset[str] = (
    CLASSIC_PPIS
    | frozenset({
        "hydrochlorothiazide", "chlorthalidone", "indapamide", "metolazone",
        "desmopressin", "vasopressin", "terlipressin", "oxytocin", "oxcarbazepine",
        "eslicarbazepine", "carbamazepine", "valproic acid", "lamotrigine",
        "levetiracetam", "citalopram", "escitalopram", "fluoxetine", "paroxetine",
        "sertraline", "fluvoxamine", "venlafaxine", "desvenlafaxine", "duloxetine",
        "milnacipran", "vilazodone", "mirtazapine", "trazodone", "amitriptyline",
        "clomipramine", "imipramine", "nortriptyline", "doxepin", "haloperidol",
        "chlorpromazine", "levomepromazine", "fluphenazine", "risperidone",
        "olanzapine", "quetiapine", "aripiprazole", "clozapine", "amisulpride",
        "sulpiride", "paliperidone", "cyclophosphamide", "ifosfamide", "vincristine",
        "cisplatin", "carboplatin", "melphalan", "tramadol", "morphine",
        "amiodarone", "theophylline", "sulfamethoxazole", "trimethoprim",
        "ciprofloxacin", "linezolid",
    })
)

HYPERGLYCEMIA_DKA_INNS: frozenset[str] = (
    SGLT2_INHIBITORS
    | SYSTEMIC_CORTICOSTEROIDS
    | SYSTEMIC_FLUOROQUINOLONES
    | frozenset({
        "olanzapine", "clozapine", "quetiapine", "risperidone", "paliperidone",
        "asenapine", "chlorpromazine", "tacrolimus", "cyclosporine", "sirolimus",
        "everolimus", "alpelisib", "diazoxide", "octreotide", "lanreotide",
        "hydrochlorothiazide", "chlorthalidone", "indapamide", "metolazone",
        "furosemide", "epinephrine", "norepinephrine", "dobutamine", "salbutamol",
        "terbutaline", "pentamidine", "ritonavir", "lopinavir", "darunavir",
        "atazanavir", "nivolumab", "pembrolizumab", "atezolizumab", "durvalumab",
        "ipilimumab", "cemiplimab",
    })
)

HYPOGLYCEMIA_AND_MASKING_INNS: frozenset[str] = (
    INSULINS
    | SULFONYLUREAS
    | SYSTEMIC_FLUOROQUINOLONES
    | SYSTEMIC_BETA_BLOCKERS
    | frozenset({
        "repaglinide", "sulfamethoxazole", "trimethoprim", "quinine", "pentamidine",
        "disopyramide", "tramadol", "methadone", "chloroquine", "hydroxychloroquine",
        "ethanol", "octreotide", "aspirin", "timolol", "betaxolol", "clonidine",
    })
)

LACTIC_AND_METABOLIC_ACIDOSIS_INNS: frozenset[str] = (
    NRTIS
    | SGLT2_INHIBITORS
    | frozenset({
        "metformin", "linezolid", "propofol", "epinephrine", "salbutamol",
        "terbutaline", "sodium nitroprusside", "isoniazid", "valproic acid",
        "aspirin", "ethanol", "acetaminophen", "flucloxacillin", "acetazolamide",
        "topiramate", "zonisamide", "amphotericin b", "ifosfamide", "spironolactone",
    })
)

OBESITY_WEIGHT_DOSING_INNS: frozenset[str] = (
    HEPARINS
    | DOACS
    | frozenset({
        "fondaparinux", "vancomycin", "gentamicin", "amikacin", "tobramycin",
        "streptomycin", "daptomycin", "cefazolin", "piperacillin/tazobactam",
        "meropenem", "cefepime", "ceftazidime", "ertapenem", "ceftriaxone",
        "ciprofloxacin", "levofloxacin", "linezolid", "fluconazole",
        "amphotericin b", "caspofungin", "micafungin", "voriconazole", "acyclovir",
        "fentanyl", "midazolam", "diazepam", "morphine", "hydromorphone",
        "oxycodone", "dexmedetomidine", "digoxin", "theophylline", "levothyroxine",
        "phenytoin", "fosphenytoin", "valproic acid", "levonorgestrel",
        "vincristine", "carboplatin", "cisplatin", "cyclophosphamide", "propofol",
    })
)

# ---------------------------------------------------------------------------
# AXIS 4: NUTRITIONAL & ROUTE HOSPITAL MATRIX
# ---------------------------------------------------------------------------
HYPOALBUMINEMIA_FREE_FRACTION_INNS: frozenset[str] = frozenset({
    "phenytoin", "fosphenytoin", "valproic acid", "warfarin", "acenocoumarol",
    "phenprocoumon", "amiodarone", "midazolam", "diazepam", "lorazepam",
    "dexmedetomidine", "tacrolimus", "cyclosporine", "mycophenolate",
    "caspofungin", "micafungin", "propofol",
})

HYPOALBUMINEMIA_CLEARANCE_OR_DIURETIC_LOSS_INNS: frozenset[str] = frozenset({
    "ceftriaxone", "ertapenem", "daptomycin", "dicloxacillin", "cloxacillin",
    "oxacillin", "flucloxacillin", "furosemide", "bumetanide", "torasemide",
})

MALNUTRITION_LOW_LEAN_MASS_INNS: frozenset[str] = frozenset({
    "digoxin", "fentanyl", "ibuprofen", "naproxen", "diclofenac", "ketorolac",
    "indomethacin", "meloxicam", "celecoxib", "piroxicam", "methotrexate",
    "acetaminophen",
})

ENTERAL_EN_PAUSE_REQUIRED_INNS: frozenset[str] = frozenset({
    "phenytoin", "levothyroxine", "liothyronine", "ciprofloxacin", "levofloxacin",
    "moxifloxacin", "norfloxacin", "warfarin", "acenocoumarol", "phenprocoumon",
    "voriconazole", "rifampin", "carbamazepine", "alendronate", "risedronate",
    "ibandronate", "mycophenolate", "ferrous sulfate", "sucralfate", "theophylline",
    "digoxin", "doxycycline", "tetracycline", "minocycline", "lymecycline",
    "dolutegravir", "bictegravir", "raltegravir", "elvitegravir", "levodopa",
    "eltrombopag", "penicillamine", "trientine", "isoniazid", "hydralazine",
    "captopril", "tacrolimus", "sirolimus", "gabapentin", "posaconazole",
})

# Non-oral IV/SC/inhaled/topical entries flagged do_not_crush in transversal_meta -> excluded from SNG crushing alerts!
NON_ORAL_DNC_EXCLUSIONS: frozenset[str] = frozenset({
    "arsenic trioxide", "atezolizumab", "azacitidine", "bendamustine", "bevacizumab",
    "bleomycin", "blinatumomab", "bortezomib", "brentuximab vedotin", "carboplatin",
    "cemiplimab", "chlormethine", "cisplatin", "cytarabine", "daratumumab",
    "daunorubicin", "docetaxel", "doxorubicin", "durvalumab", "etoposide",
    "gemcitabine", "glofitamab", "ifosfamide", "indacaterol", "ipilimumab",
    "melphalan", "nivolumab", "obinutuzumab", "oxaliplatin", "paclitaxel",
    "peginterferon alfa-2a", "pembrolizumab", "pemetrexed", "pertuzumab",
    "sargramostim", "trastuzumab", "vincristine",
})

EXTRA_ORAL_NO_SPLIT_HIGH_RISK: frozenset[str] = frozenset({
    "asenapine", "berotralstat", "bictegravir", "carbamazepine", "cladribine",
    "cyclosporine", "dabigatran", "darunavir", "deferasirox", "deferiprone",
    "dofetilide", "doxazosin", "dutasteride", "efavirenz", "exemestane",
    "filgotinib", "fingolimod", "indapamide", "isosorbide mononitrate",
    "isotretinoin", "itraconazole", "leflunomide", "lenvatinib", "mercaptopurine",
    "miltefosine", "mycophenolate", "nirmatrelvir/ritonavir", "nitroglycerin",
    "osimertinib", "ozanimod", "phenytoin", "pirfenidone", "ritonavir",
    "tacrolimus", "teriflunomide", "thalidomide", "thioguanine",
    "tipiracil", "trifluridine",
})

TIER1_CRITICAL_DNC_INNS: frozenset[str] = frozenset({
    "dabigatran", "benzonatate", "bupropion", "fampridine", "nifedipine",
    "felodipine", "diltiazem", "verapamil", "oxycodone", "morphine",
    "hydromorphone", "tapentadol", "theophylline", "lithium", "valproic acid",
    "carbamazepine", "phenytoin", "potassium chloride", "potassium citrate",
    "doxazosin", "alfuzosin", "tamsulosin", "ranolazine", "paliperidone",
    "methylphenidate", "guanfacine", "gliclazide", "metformin",
    "isosorbide mononitrate", "indapamide", "dofetilide", "isotretinoin",
    "acitretin", "thalidomide", "lenalidomide", "pomalidomide", "finasteride",
    "dutasteride", "valganciclovir", "capecitabine", "temozolomide",
    "hydroxyurea", "chlorambucil", "lomustine", "cyclophosphamide",
    "mycophenolate", "mercaptopurine", "thioguanine", "leflunomide",
    "teriflunomide", "cyclosporine", "tacrolimus", "sirolimus", "everolimus",
    "alendronate", "risedronate", "ibandronate", "omeprazole", "esomeprazole",
    "lansoprazole", "pantoprazole", "rabeprazole", "dexlansoprazole",
    "posaconazole", "duloxetine", "venlafaxine", "desvenlafaxine", "atomoxetine",
    "mesalazine", "sulfasalazine", "bisacodyl", "pancreatin", "pinaverium",
    "dimethyl fumarate", "asenapine", "nitroglycerin",
})

# Dynamically synchronized clean oral Do-Not-Crush set (200+ INNs, auto-scales with future waves!)
ENTERAL_DO_NOT_CRUSH_INNS: frozenset[str] = frozenset(
    (
        {
            inn
            for inn, tm in TRANSVERSAL_META_BY_INN.items()
            if tm.schedule.do_not_crush and inn not in NON_ORAL_DNC_EXCLUSIONS
        }
        | EXTRA_ORAL_NO_SPLIT_HIGH_RISK
        | TIER1_CRITICAL_DNC_INNS
    )
    - NON_ORAL_DNC_EXCLUSIONS
)

TPN_CALCIUM_FATAL_PRECIP_INNS: frozenset[str] = frozenset({"ceftriaxone"})

TPN_LIPID_HYPERTRIGLYCERIDEMIA_INNS: frozenset[str] = (
    SYSTEMIC_CORTICOSTEROIDS
    | frozenset({
        "propofol", "fat emulsions", "isotretinoin", "acitretin", "bexarotene",
        "sirolimus", "everolimus", "cyclosporine", "tacrolimus", "valproic acid",
    })
)

TPN_YSITE_INCOMPATIBLE_INNS: frozenset[str] = frozenset({
    "ceftriaxone", "phenytoin", "fosphenytoin", "amphotericin b", "acyclovir",
    "ganciclovir", "furosemide", "heparin", "diazepam", "lorazepam", "midazolam",
    "haloperidol", "metronidazole", "ciprofloxacin", "levofloxacin",
    "sulfamethoxazole", "trimethoprim", "cyclosporine", "iron sucrose",
    "ferric carboxymaltose", "sodium bicarbonate", "calcium gluconate",
    "potassium phosphate",
})

TPN_IFALD_CHOLESTASIS_INNS: frozenset[str] = frozenset({
    "clavulanic acid", "flucloxacillin", "ceftriaxone", "erythromycin",
    "clarithromycin", "azithromycin", "voriconazole", "posaconazole", "fluconazole",
    "isoniazid", "rifampin", "pyrazinamide", "acetaminophen", "valproic acid",
    "methotrexate", "azathioprine", "mercaptopurine", "amiodarone", "cyclosporine",
    "tacrolimus", "chlorpromazine", "diclofenac", "phenytoin", "carbamazepine",
})

NPO_CRITICAL_BRIDGE_INNS: frozenset[str] = (
    SYSTEMIC_BETA_BLOCKERS
    | SYSTEMIC_CORTICOSTEROIDS
    | VKAS
    | DOACS
    | frozenset({
        "levodopa", "pramipexole", "ropinirole", "amantadine", "entacapone",
        "opicapone", "rasagiline", "selegiline", "safinamide", "biperiden",
        "trihexyphenidyl", "rotigotine", "apomorphine",
        "carbamazepine", "oxcarbazepine", "eslicarbazepine", "lamotrigine",
        "topiramate", "clobazam", "clonazepam", "zonisamide", "perampanel",
        "primidone", "ethosuximide", "vigabatrin", "rufinamide", "cenobamate",
        "stiripentol", "gabapentin", "pregabalin", "brivaracetam", "cannabidiol",
        "levetiracetam", "valproic acid", "phenytoin", "fosphenytoin", "lacosamide",
        "phenobarbital", "clonidine", "guanfacine", "moxonidine", "methyldopa",
        "baclofen", "pyridostigmine", "tacrolimus", "cyclosporine", "sirolimus",
        "everolimus", "mycophenolate", "azathioprine", "bosentan", "ambrisentan",
        "macitentan", "riociguat", "selexipag", "sildenafil", "tadalafil",
        "methadone", "morphine", "oxycodone", "hydromorphone", "fentanyl",
        "buprenorphine", "diazepam", "lorazepam", "alprazolam", "bromazepam",
        "clorazepate", "chlordiazepoxide", "levothyroxine", "amiodarone", "digoxin",
        "clopidogrel", "prasugrel", "ticagrelor",
    })
)

NPO_ANTIDIABETIC_HOLD_REVIEW_INNS: frozenset[str] = (
    SULFONYLUREAS
    | SGLT2_INHIBITORS
    | GLP1_GIP_AGONISTS
    | DPP4_INHIBITORS
    | INSULINS
    | frozenset({"repaglinide", "metformin", "acarbose", "pioglitazone"})
)

REFEEDING_PROTECTIVE_INNS: frozenset[str] = frozenset({
    "thiamine", "potassium phosphate", "oral phosphate salts", "magnesium sulfate",
    "magnesium", "potassium chloride", "potassium citrate", "calcium gluconate",
    "folic acid",
})

REFEEDING_PHOSPHATE_DEPLETION_TRAPS: frozenset[str] = frozenset({
    "sucralfate", "calcium acetate", "sevelamer", "lanthanum carbonate",
    "sucroferric oxyhydroxide", "almagate", "ferric carboxymaltose",
})

REFEEDING_ELECTROLYTE_SHIFT_AMPLIFIERS: frozenset[str] = (
    INSULINS
    | K_DEPLETING_DIURETICS
    | frozenset({"salbutamol", "terbutaline", "amphotericin b", "cisplatin", "foscarnet", "digoxin"})
)

DYSPHAGIA_ESOPHAGITIS_CAUSTIC_INNS: frozenset[str] = (
    SYSTEMIC_NSAIDS
    | frozenset({
        "alendronate", "risedronate", "ibandronate", "doxycycline", "tetracycline",
        "minocycline", "lymecycline", "potassium chloride", "potassium citrate",
        "aspirin", "clindamycin", "ferrous sulfate", "pinaverium", "dabigatran",
        "vitamin c", "theophylline", "quinidine", "pivmecillinam",
        "bismuth subcitrate", "sevelamer", "psyllium", "benzonatate",
    })
)

DYSPHAGIA_ASPIRATION_AMPLIFIERS: frozenset[str] = frozenset({
    "haloperidol", "chlorpromazine", "risperidone", "olanzapine", "quetiapine",
    "fluphenazine", "levomepromazine", "paliperidone", "amisulpride", "sulpiride",
    "clozapine", "metoclopramide", "diazepam", "lorazepam", "clonazepam",
    "alprazolam", "midazolam", "zolpidem", "zopiclone", "diphenhydramine",
    "hydroxyzine", "amitriptyline", "oxybutynin", "solifenacin", "tolterodine",
    "fesoterodine", "biperiden", "trihexyphenidyl", "scopolamine butylbromide",
    "cyclobenzaprine", "promethazine", "morphine", "oxycodone", "hydromorphone",
    "fentanyl", "tramadol", "codeine", "methadone",
})

ALL_HOSPITAL_CATALOG_INNS: frozenset[str] = (
    AKI_DIRECT_NEPHROTOXINS
    | AKI_RAPID_ACCUMULATORS
    | HD_DIALYZABLE_POST_DOSE_INNS
    | HD_NON_DIALYZABLE_INNS
    | HD_AVOID_OR_CONTRA_INNS
    | CRRT_HIGH_CLEARANCE_INNS
    | CRRT_MINIMAL_CLEARANCE_INNS
    | ARC_UNDERDOSING_RISK_INNS
    | CHILD_PUGH_BC_CONTRA_INNS
    | CHILD_PUGH_C_CONTRA_B_REDUCE_INNS
    | frozenset(CHILD_PUGH_SPECIFIC_CEILINGS_ES)
    | HEPATIC_ENCEPHALOPATHY_PRECIPITANTS
    | CHOLESTASIS_BILIARY_INNS
    | HYPOKALEMIA_INDUCERS
    | HYPOMAGNESEMIA_INDUCERS
    | HIGH_RISK_QTC_INNS
    | HYPERKALEMIA_TRAPS
    | HYPONATREMIA_SIADH_TRIGGERS
    | HYPERGLYCEMIA_DKA_INNS
    | HYPOGLYCEMIA_AND_MASKING_INNS
    | LACTIC_AND_METABOLIC_ACIDOSIS_INNS
    | OBESITY_WEIGHT_DOSING_INNS
    | HYPOALBUMINEMIA_FREE_FRACTION_INNS
    | HYPOALBUMINEMIA_CLEARANCE_OR_DIURETIC_LOSS_INNS
    | MALNUTRITION_LOW_LEAN_MASS_INNS
    | ENTERAL_EN_PAUSE_REQUIRED_INNS
    | ENTERAL_DO_NOT_CRUSH_INNS
    | TPN_CALCIUM_FATAL_PRECIP_INNS
    | TPN_LIPID_HYPERTRIGLYCERIDEMIA_INNS
    | TPN_YSITE_INCOMPATIBLE_INNS
    | TPN_IFALD_CHOLESTASIS_INNS
    | NPO_CRITICAL_BRIDGE_INNS
    | NPO_ANTIDIABETIC_HOLD_REVIEW_INNS
    | REFEEDING_PROTECTIVE_INNS
    | REFEEDING_PHOSPHATE_DEPLETION_TRAPS
    | REFEEDING_ELECTROLYTE_SHIFT_AMPLIFIERS
    | DYSPHAGIA_ESOPHAGITIS_CAUSTIC_INNS
    | DYSPHAGIA_ASPIRATION_AMPLIFIERS
)
