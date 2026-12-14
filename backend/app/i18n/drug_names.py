"""Multilingual INN display names (ES / EN / PT) + therapeutic class/role localizer for all 382 drugs."""

from __future__ import annotations

import re

from app.data.supplements_catalog import SUPPLEMENT_NAMES_EN, SUPPLEMENT_NAMES_PT
from app.i18n.core import SupportedLang

# Explicit English clinical display names (highlighting USAN/BAN dualities where helpful!)
INN_DISPLAY_EN: dict[str, str] = {
    **SUPPLEMENT_NAMES_EN,
    "acetaminophen": "Acetaminophen (Paracetamol)",
    "salbutamol": "Salbutamol (Albuterol)",
    "metamizole": "Metamizole (Dipyrone)",
    "rifampin": "Rifampin (Rifampicin)",
    "glibenclamide": "Glyburide (Glibenclamide)",
    "scopolamine butylbromide": "Hyoscine Butylbromide (Scopolamine)",
    "oral contraceptive": "Combined Oral Contraceptive (Estrogen/Progestin)",
    "progestin only pill": "Progestin-Only Pill (Minipill)",
    "st johns wort": "St. John's Wort (Hypericum)",
    "omega 3": "Omega-3 Fatty Acids",
    "vitamin b12": "Vitamin B12 (Cyanocobalamin)",
    "vitamin d": "Vitamin D (Cholecalciferol)",
    "ferrous sulfate": "Ferrous Sulfate (Oral Iron)",
    "calcium carbonate": "Calcium Carbonate",
    "potassium chloride": "Potassium Chloride",
    "bismuth subcitrate": "Bismuth Subcitrate",
    "bismuth subsalicylate": "Bismuth Subsalicylate",
    "clavulanic acid": "Clavulanic Acid",
    "valproic acid": "Valproic Acid (Valproate)",
    "folic acid": "Folic Acid",
    "bempedoic acid": "Bempedoic Acid",
    "isosorbide mononitrate": "Isosorbide Mononitrate",
    "sacubitril/valsartan": "Sacubitril / Valsartan",
    "nirmatrelvir/ritonavir": "Nirmatrelvir / Ritonavir (Paxlovid)",
    "tenofovir disoproxil": "Tenofovir Disoproxil (TDF)",
    "tenofovir alafenamide": "Tenofovir Alafenamide (TAF)",
    "lysine clonixinate": "Lysine Clonixinate",
}

# Curated Brazilian/Portuguese DCB/DCI overrides for drugs whose spelling diverges from simple suffix rules
INN_DISPLAY_PT: dict[str, str] = {
    **SUPPLEMENT_NAMES_PT,
    "acetaminophen": "Paracetamol",
    "metamizole": "Dipirona (Metamizol)",
    "aspirin": "Ácido Acetilsalicílico (AAS)",
    "simvastatin": "Sinvastatina",
    "atorvastatin": "Atorvastatina",
    "rosuvastatin": "Rosuvastatina",
    "pravastatin": "Pravastatina",
    "pitavastatin": "Pitavastatina",
    "amlodipine": "Anlodipino",
    "nifedipine": "Nifedipino",
    "lercanidipine": "Lercanidipino",
    "losartan": "Losartana",
    "valsartan": "Valsartana",
    "candesartan": "Candesartana",
    "irbesartan": "Irbesartana",
    "olmesartan": "Olmesartana",
    "telmisartan": "Telmisartana",
    "sacubitril/valsartan": "Sacubitril / Valsartana",
    "hydrochlorothiazide": "Hidroclorotiazida",
    "chlorthalidone": "Clortalidona",
    "indapamide": "Indapamida",
    "furosemide": "Furosemida",
    "torasemide": "Torasemida",
    "spironolactone": "Espironolactona",
    "eplerenone": "Eplerenona",
    "finerenone": "Finerenona",
    "warfarin": "Varfarina",
    "acenocoumarol": "Acenocumarol",
    "apixaban": "Apixabana",
    "rivaroxaban": "Rivaroxabana",
    "dabigatran": "Dabigatrana",
    "edoxaban": "Edoxabana",
    "enoxaparin": "Enoxaparina",
    "metformin": "Metformina",
    "empagliflozin": "Empagliflozina",
    "dapagliflozin": "Dapagliflozina",
    "semaglutide": "Semaglutida",
    "tirzepatide": "Tirzepatida",
    "liraglutide": "Liraglutida",
    "dulaglutide": "Dulaglutida",
    "lixisenatide": "Lixisenatida",
    "sitagliptin": "Sitagliptina",
    "linagliptin": "Linagliptina",
    "vildagliptin": "Vildagliptina",
    "saxagliptin": "Saxagliptina",
    "glibenclamide": "Glibenclamida",
    "gliclazide": "Gliclazida",
    "glimepiride": "Glimepirida",
    "repaglinide": "Repaglinida",
    "pioglitazone": "Pioglitazona",
    "insulin": "Insulina",
    "levothyroxine": "Levotiroxina",
    "methimazole": "Metimazol (Tiamazol)",
    "omeprazole": "Omeprazol",
    "esomeprazole": "Esomeprazol",
    "pantoprazole": "Pantoprazol",
    "lansoprazole": "Lansoprazol",
    "rabeprazole": "Rabeprazol",
    "vonoprazan": "Vonoprazana",
    "fexuprazan": "Fexuprazana",
    "tegoprazan": "Tegoprazana",
    "famotidine": "Famotidina",
    "bismuth subcitrate": "Subcitrato de Bismuto",
    "bismuth subsalicylate": "Subsalicilato de Bismuto",
    "tetracycline": "Tetraciclina",
    "metronidazole": "Metronidazol",
    "clarithromycin": "Claritromicina",
    "azithromycin": "Azitromicina",
    "erythromycin": "Eritromicina",
    "amoxicillin": "Amoxicilina",
    "clavulanic acid": "Ácido Clavulânico",
    "ciprofloxacin": "Ciprofloxacino",
    "levofloxacin": "Levofloxacino",
    "moxifloxacin": "Moxifloxacino",
    "doxycycline": "Doxiciclina",
    "nitrofurantoin": "Nitrofurantoína",
    "fosfomycin": "Fosfomicina",
    "cephalexin": "Cefalexina",
    "cefadroxil": "Cefadroxila",
    "cefuroxime": "Cefuroxima",
    "clindamycin": "Clindamicina",
    "sulfamethoxazole": "Sulfametoxazol",
    "trimethoprim": "Trimetoprima",
    "fluconazole": "Fluconazol",
    "itraconazole": "Itraconazol",
    "ketoconazole": "Cetoconazol",
    "voriconazole": "Voriconazol",
    "miconazole": "Miconazol",
    "terbinafine": "Terbinafina",
    "acyclovir": "Aciclovir",
    "valacyclovir": "Valaciclovir",
    "rifampin": "Rifampicina",
    "rifabutin": "Rifabutina",
    "isoniazid": "Isoniazida",
    "pyrazinamide": "Pirazinamida",
    "ethambutol": "Etambutol",
    "dolutegravir": "Dolutegravir",
    "bictegravir": "Bictegravir",
    "tenofovir disoproxil": "Tenofovir Desoproxila (TDF)",
    "tenofovir alafenamide": "Tenofovir Alafenamida (TAF)",
    "lamivudine": "Lamivudina",
    "emtricitabine": "Entricitabina",
    "tacrolimus": "Tacrolimo",
    "cyclosporine": "Ciclosporina",
    "sirolimus": "Sirolimo",
    "everolimus": "Everolimo",
    "mycophenolate": "Micofenolato",
    "methotrexate": "Metotrexato",
    "azathioprine": "Azatioprina",
    "mercaptopurine": "Mercaptopurina",
    "leflunomide": "Leflunomida",
    "sulfasalazine": "Sulfassalazina",
    "lithium": "Lítio",
    "digoxin": "Digoxina",
    "amiodarone": "Amiodarona",
    "flecainide": "Flecainida",
    "propafenone": "Propafenona",
    "sotalol": "Sotalol",
    "dronedarone": "Dronedarona",
    "ivabradine": "Ivabradina",
    "ranolazine": "Ranolazina",
    "isosorbide mononitrate": "Mononitrato de Isossorbida",
    "nitroglycerin": "Nitroglicerina",
    "allopurinol": "Alopurinol",
    "febuxostat": "Febuxostate",
    "colchicine": "Colchicina",
    "alendronate": "Alendronato",
    "denosumab": "Denosumabe",
    "teriparatide": "Teriparatida",
    "ibuprofen": "Ibuprofeno",
    "naproxen": "Naproxeno",
    "diclofenac": "Diclofenaco",
    "ketorolac": "Cetorolaco",
    "ketoprofen": "Cetoprofeno",
    "dexketoprofen": "Dexcetoprofeno",
    "celecoxib": "Celecoxibe",
    "etoricoxib": "Etoricoxibe",
    "codeine": "Codeína",
    "morphine": "Morfina",
    "oxycodone": "Oxicodona",
    "fentanyl": "Fentanila",
    "buprenorphine": "Buprenorfina",
    "cyclobenzaprine": "Ciclobenzaprina",
    "orphenadrine": "Orfenadrina",
    "baclofen": "Baclofeno",
    "tizanidine": "Tizanidina",
    "caffeine": "Cafeína",
    "sertraline": "Sertralina",
    "fluoxetine": "Fluoxetina",
    "paroxetine": "Paroxetina",
    "venlafaxine": "Venlafaxina",
    "desvenlafaxine": "Desvenlafaxina",
    "duloxetine": "Duloxetina",
    "bupropion": "Bupropiona",
    "mirtazapine": "Mirtazapina",
    "trazodone": "Trazodona",
    "amitriptyline": "Amitriptilina",
    "clomipramine": "Clomipramina",
    "vortioxetine": "Vortioxetina",
    "quetiapine": "Quetiapina",
    "risperidone": "Risperidona",
    "olanzapine": "Olanzapina",
    "clozapine": "Clozapina",
    "paliperidone": "Paliperidona",
    "ziprasidone": "Ziprasidona",
    "lurasidone": "Lurasidona",
    "chlorpromazine": "Clorpromazina",
    "levomepromazine": "Levomepromazina",
    "carbamazepine": "Carbamazepina",
    "oxcarbazepine": "Oxcarbazepina",
    "valproic acid": "Ácido Valproico",
    "lamotrigine": "Lamotrigina",
    "topiramate": "Topiramato",
    "gabapentin": "Gabapentina",
    "pregabalin": "Pregabalina",
    "phenytoin": "Fenitoína",
    "methylphenidate": "Metilfenidato",
    "lisdexamfetamine": "Lisdexanfetamina",
    "atomoxetine": "Atomoxetina",
    "donepezil": "Donepezila",
    "memantine": "Memantina",
    "budesonide": "Budesonida",
    "fluticasone": "Fluticasona",
    "beclometasone": "Beclometasona",
    "mometasone": "Mometasona",
    "tiotropium": "Tiotrópio",
    "umeclidinium": "Umeclidínio",
    "glycopyrronium": "Glicopirrônio",
    "ipratropium": "Ipratrópio",
    "montelukast": "Montelucaste",
    "cetirizine": "Cetirizina",
    "levocetirizine": "Levocetirizina",
    "loratadine": "Loratadina",
    "desloratadine": "Desloratadina",
    "fexofenadine": "Fexofenadina",
    "diphenhydramine": "Difenidramina",
    "chlorpheniramine": "Clorfeniramina",
    "hydroxyzine": "Hidroxizina",
    "prednisone": "Prednisona",
    "prednisolone": "Prednisolona",
    "methylprednisolone": "Metilprednisolona",
    "dexamethasone": "Dexametasona",
    "hydrocortisone": "Hidrocortisona",
    "betamethasone": "Betametasona",
    "fludrocortisone": "Fludrocortisona",
    "tamsulosin": "Tansulosina",
    "doxazosin": "Doxazosina",
    "silodosin": "Silodosina",
    "finasteride": "Finasterida",
    "dutasteride": "Dutasterida",
    "oxybutynin": "Oxibutinina",
    "solifenacin": "Solifenacina",
    "sildenafil": "Sildenafila",
    "tadalafil": "Tadalafila",
    "calcium carbonate": "Carbonato de Cálcio",
    "ferrous sulfate": "Sulfato Ferroso",
    "potassium chloride": "Cloreto de Potássio",
    "magnesium": "Magnésio",
    "zinc": "Zinco",
    "folic acid": "Ácido Fólico",
    "vitamin b12": "Vitamina B12",
    "vitamin d": "Vitamina D",
    "omega 3": "Ômega-3",
    "st johns wort": "Erva-de-São-João (Hipérico)",
    "oral contraceptive": "Anticoncepcional Oral Combinado",
    "progestin only pill": "Minipílula (Progestagênio)",
    "scopolamine butylbromide": "Butilbrometo de Escopolamina",
    "bempedoic acid": "Ácido Bempedoico",
    "fenofibrate": "Fenofibrato",
    "gemfibrozil": "Genfibrozila",
    "ezetimibe": "Ezetimiba",
    "nirmatrelvir/ritonavir": "Nirmatrelvir / Ritonavir (Paxlovid)",
    "isotretinoin": "Isotretinoína",
    "capecitabine": "Capecitabina",
    "fluorouracil": "Fluoruracila",
    "irinotecan": "Irinotecano",
    "tamoxifen": "Tamoxifeno",
    "imatinib": "Imatinibe",
    "dasatinib": "Dasatinibe",
    "nilotinib": "Nilotinibe",
    "osimertinib": "Osimertinibe",
    "ibrutinib": "Ibrutinibe",
    "palbociclib": "Palbociclibe",
    "ribociclib": "Ribociclibe",
    "tofacitinib": "Tofacitinibe",
    "abiraterone": "Abiraterona",
    "enzalutamide": "Enzalutamida",
    "apalutamide": "Apalutamida",
    "fingolimod": "Fingolimode",
    "siponimod": "Siponimode",
    "teriflunomide": "Teriflunomida",
    "hydroxychloroquine": "Hidroxicloroquina",
    "melatonin": "Melatonina",
    "valerian": "Valeriana",
    "cannabidiol": "Canabidiol (CBD)",
}


def get_drug_display_name(inn_en: str, inn_es: str, lang: SupportedLang) -> str:
    """Return localized display name for any of the 382 catalog drugs in ES, EN or PT."""
    if lang == "es":
        return inn_es
    key = inn_en.strip().lower()
    if lang == "en":
        if key in INN_DISPLAY_EN:
            return INN_DISPLAY_EN[key]
        return " ".join(w.capitalize() if "/" not in w else "/".join(p.capitalize() for p in w.split("/")) for w in key.split())
    # Portuguese (DCB/DCI)
    if key in INN_DISPLAY_PT:
        return INN_DISPLAY_PT[key]
    # Clean deterministic Portuguese morphology fallback from Spanish base name
    base_pt = inn_es
    base_pt = re.sub(r"\bÁcido\b", "Ácido", base_pt)
    if key.endswith("nib"):
        return inn_en.capitalize() + "e"
    if key.endswith("mab"):
        return inn_en.capitalize() + "e"
    if key.endswith("xib"):
        return inn_en.capitalize() + "e"
    return base_pt


# Therapeutic class & patient role concise translation helpers (EN / PT)
_CLASS_PHRASE_EN: tuple[tuple[str, str], ...] = (
    ("Inhibidor de la bomba de protones (IBP)", "Proton Pump Inhibitor (PPI)"),
    ("Bloqueador ácido competitivo de potasio (P-CAB)", "Potassium-Competitive Acid Blocker (P-CAB)"),
    ("Antagonista H2 (protector gástrico sin inhibición CYP2C19)", "H2 Receptor Antagonist (No CYP2C19 inhibition)"),
    ("Antibiótico macrólido", "Macrolide Antibiotic"),
    ("Antibiótico betalactámico (penicilina)", "Beta-Lactam Antibiotic (Penicillin)"),
    ("Antibiótico fluoroquinolona", "Fluoroquinolone Antibiotic"),
    ("Antibiótico nitroimidazol", "Nitroimidazole Antibiotic"),
    ("Antibiótico tetraciclina", "Tetracycline Antibiotic"),
    ("Antibiótico", "Antibiotic"),
    ("Antifúngico azol", "Azole Antifungal"),
    ("Antifúngico", "Antifungal"),
    ("Antiviral", "Antiviral"),
    ("Antirretroviral", "Antiretroviral (HIV)"),
    ("Antituberculoso", "Antituberculosis Agent"),
    ("Antihipertensivo IECA", "ACE Inhibitor (Antihypertensive)"),
    ("Antihipertensivo ARA-II", "ARB (Angiotensin Receptor Blocker)"),
    ("Bloqueador de canales de calcio", "Calcium Channel Blocker"),
    ("Betabloqueador", "Beta-Blocker"),
    ("Diurético de asa", "Loop Diuretic"),
    ("Diurético tiazídico", "Thiazide Diuretic"),
    ("Antagonista mineralocorticoide", "Mineralocorticoid Receptor Antagonist"),
    ("Diurético", "Diuretic"),
    ("Estatina (hipolipemiante)", "Statin (Lipid-Lowering)"),
    ("Estatina", "Statin"),
    ("Anticoagulante oral directo (ACOD)", "Direct Oral Anticoagulant (DOAC)"),
    ("Anticoagulante antagonista de vitamina K", "Vitamin K Antagonist Anticoagulant"),
    ("Anticoagulante", "Anticoagulant"),
    ("Antiagregante plaquetario", "Antiplatelet Agent"),
    ("Antiarrítmico", "Antiarrhythmic"),
    ("Antidiabético biguanida", "Biguanide Antidiabetic"),
    ("Inhibidor SGLT2", "SGLT2 Inhibitor"),
    ("Agonista GLP-1", "GLP-1 Receptor Agonist"),
    ("Sulfonilurea", "Sulfonylurea"),
    ("Antidiabético", "Antidiabetic"),
    ("Hormona tiroidea", "Thyroid Hormone"),
    ("Antitiroideo", "Antithyroid Agent"),
    ("Analgésico / antipirético", "Analgesic / Antipyretic"),
    ("Antiinflamatorio no esteroideo (AINE)", "Nonsteroidal Anti-Inflammatory Drug (NSAID)"),
    ("Analgésico opioide", "Opioid Analgesic"),
    ("Relajante muscular", "Muscle Relaxant"),
    ("Antidepresivo ISRS", "SSRI Antidepressant"),
    ("Antidepresivo IRSN", "SNRI Antidepressant"),
    ("Antidepresivo tricíclico", "Tricyclic Antidepressant"),
    ("Antidepresivo", "Antidepressant"),
    ("Ansiolítico benzodiacepina", "Benzodiazepine Anxiolytic"),
    ("Hipnótico", "Hypnotic / Sleep Aid"),
    ("Antipsicótico atípico", "Atypical Antipsychotic"),
    ("Antipsicótico", "Antipsychotic"),
    ("Estabilizador del ánimo", "Mood Stabilizer"),
    ("Anticonvulsivo", "Anticonvulsant"),
    ("Broncodilatador", "Bronchodilator"),
    ("Corticoide inhalado", "Inhaled Corticosteroid"),
    ("Corticoide sistémico", "Systemic Corticosteroid"),
    ("Antihistamínico", "Antihistamine"),
    ("Inmunosupresor", "Immunosuppressant"),
    ("Oncológico", "Oncology Agent"),
    ("Antigotoso", "Gout / Urate-Lowering Agent"),
    ("Suplemento mineral", "Mineral Supplement"),
    ("Suplemento", "Supplement"),
    ("Combinación fija", "Fixed-Dose Combination"),
    ("Medicamento", "Medication"),
)

_CLASS_PHRASE_PT: tuple[tuple[str, str], ...] = (
    ("Inhibidor de la bomba de protones (IBP)", "Inibidor da bomba de prótons (IBP)"),
    ("Bloqueador ácido competitivo de potasio (P-CAB)", "Bloqueador ácido competitivo de potássio (P-CAB)"),
    ("Antagonista H2 (protector gástrico sin inhibición CYP2C19)", "Antagonista H2 (sem inibição CYP2C19)"),
    ("Antibiótico macrólido", "Antibiótico macrolídeo"),
    ("Antibiótico betalactámico (penicilina)", "Antibiótico betalactâmico (penicilina)"),
    ("Antibiótico fluoroquinolona", "Antibiótico fluoroquinolona"),
    ("Antibiótico", "Antibiótico"),
    ("Antifúngico azol", "Antifúngico azólico"),
    ("Antihipertensivo IECA", "Anti-hipertensivo IECA"),
    ("Antihipertensivo ARA-II", "Anti-hipertensivo BRA"),
    ("Bloqueador de canales de calcio", "Bloqueador dos canais de cálcio"),
    ("Betabloqueador", "Betabloqueador"),
    ("Diurético de asa", "Diurético de alça"),
    ("Diurético tiazídico", "Diurético tiazídico"),
    ("Antagonista mineralocorticoide", "Antagonista mineralocorticoide"),
    ("Estatina (hipolipemiante)", "Estatina (redutor de colesterol)"),
    ("Anticoagulante oral directo (ACOD)", "Anticoagulante oral direto (DOAC)"),
    ("Anticoagulante antagonista de vitamina K", "Anticoagulante antagonista da vitamina K"),
    ("Antiagregante plaquetario", "Antiagregante plaquetário"),
    ("Antiarrítmico", "Antiarrítmico"),
    ("Inhibidor SGLT2", "Inibidor SGLT2"),
    ("Hormona tiroidea", "Hormônio tireoidiano"),
    ("Analgésico / antipirético", "Analgésico / antitérmico"),
    ("Antiinflamatorio no esteroideo (AINE)", "Anti-inflamatório não esteroidal (AINE)"),
    ("Analgésico opioide", "Analgésico opioide"),
    ("Relajante muscular", "Relaxante muscular"),
    ("Antidepresivo ISRS", "Antidepressivo ISRS"),
    ("Antidepresivo IRSN", "Antidepressivo IRSN"),
    ("Antidepresivo tricíclico", "Antidepressivo tricíclico"),
    ("Antidepresivo", "Antidepressivo"),
    ("Ansiolítico benzodiacepina", "Ansiolítico benzodiazepínico"),
    ("Antipsicótico atípico", "Antipsicótico atípico"),
    ("Estabilizador del ánimo", "Estabilizador do humor"),
    ("Corticoide inhalado", "Corticoide inalatório"),
    ("Corticoide sistémico", "Corticoide sistêmico"),
    ("Antihistamínico", "Anti-histamínico"),
    ("Inmunosupresor", "Imunossupressor"),
    ("Suplemento mineral", "Suplemento mineral"),
    ("Combinación fija", "Combinação em dose fixa"),
)


def localize_drug_class_or_role(text_es: str, lang: SupportedLang) -> str:
    if lang == "es" or not text_es:
        return text_es
    out = text_es
    table = _CLASS_PHRASE_EN if lang == "en" else _CLASS_PHRASE_PT
    for src, dst in table:
        if src in out:
            out = out.replace(src, dst)
    if lang == "en":
        out = (
            out.replace("Protector gástrico", "Acid-reducing stomach medicine")
            .replace("para el corazón o presión", "for blood pressure / heart")
            .replace("para la presión arterial", "for blood pressure")
            .replace("para bajar el colesterol", "for cholesterol")
            .replace("para el azúcar (diabetes)", "for blood sugar (diabetes)")
            .replace("para la tiroides", "for thyroid hormone")
            .replace("para infecciones", "for infections")
            .replace("para el dolor o fiebre", "for pain or fever")
            .replace("para el dolor o inflamación", "for pain or inflammation")
            .replace("para evitar coágulos", "blood thinner (clot prevention)")
            .replace("para ánimo o ansiedad", "for mood or anxiety")
            .replace("para dormir o ansiedad", "for sleep or anxiety")
            .replace("para alergias", "for allergies")
            .replace("para asma o respiración", "for asthma / breathing")
            .replace("para ácido úrico o gota", "for uric acid / gout")
            .replace("Medicamento de especialidad", "Specialty medication")
        )
    elif lang == "pt":
        out = (
            out.replace("Protector gástrico", "Protetor gástrico")
            .replace("para el corazón o presión", "para pressão arterial ou coração")
            .replace("para la presión arterial", "para pressão arterial")
            .replace("para bajar el colesterol", "para reduzir colesterol")
            .replace("para el azúcar (diabetes)", "para controle de glicemia (diabetes)")
            .replace("para la tiroides", "para tireoide")
            .replace("para infecciones", "para infecções")
            .replace("para el dolor o fiebre", "para dor ou febre")
            .replace("para el dolor o inflamación", "para dor ou inflamação")
            .replace("para evitar coágulos", "anticoagulante / prevenção de coágulos")
            .replace("para ánimo o ansiedad", "para humor ou ansiedade")
            .replace("para dormir o ansiedad", "para sono ou ansiedade")
            .replace("para alergias", "para alergias")
            .replace("para asma o respiración", "para asma ou respiração")
            .replace("para ácido úrico o gota", "para ácido úrico ou gota")
            .replace("Medicamento de especialidad", "Medicamento de especialidade")
        )
    return out
