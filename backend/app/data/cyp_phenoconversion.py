"""FDA Table of Substrates, Inhibitors, and Inducers + PD Risk Classes + Age/Pregnancy/Lactation/Organ/Exposure rules."""

from dataclasses import dataclass


# Canonical transporter identifier shared across inhibitors and substrates!
SLCO1B1_CANONICAL = "SLCO1B1 (OATP1B1)"

ROLE_LABELS_ES: dict[str, str] = {
    "substrate": "Sustrato",
    "inhibitor": "Inhibidor",
    "inducer": "Inductor",
}

STRENGTH_LABELS_ES: dict[str, str] = {
    "strong": "fuerte",
    "moderate": "moderado",
    "weak": "débil",
    "sensitive": "sensible",
    "major": "principal",
    "minor": "secundario",
}


@dataclass(frozen=True)
class EnzymeRoleSpec:
    enzyme: str
    role: str  # substrate | inhibitor | inducer
    strength: str  # strong | moderate | weak | sensitive | major | minor
    is_prodrug_activation: bool = False
    note_es: str | None = None


ENZYME_ROLES_BY_DRUG: dict[str, list[EnzymeRoleSpec]] = {
    "omeprazole": [
        EnzymeRoleSpec("CYP2C19", "substrate", "sensitive", note_es="Vía principal de eliminación (~80%)."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor", note_es="Vía secundaria (sulfona)."),
        EnzymeRoleSpec("CYP2C19", "inhibitor", "moderate", note_es="Inhibe competitivamente CYP2C19 (puede causar fenoconversión sobre clopidogrel)."),
    ],
    "esomeprazole": [
        EnzymeRoleSpec("CYP2C19", "substrate", "major", note_es="Menor dependencia relativa que omeprazol pero aún metabolizado por CYP2C19."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
        EnzymeRoleSpec("CYP2C19", "inhibitor", "moderate", note_es="Inhibe CYP2C19 (riesgo de reducir activación de clopidogrel)."),
    ],
    "lansoprazole": [
        EnzymeRoleSpec("CYP2C19", "substrate", "sensitive", note_es="Metabolismo altamente dependiente de CYP2C19."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "pantoprazole": [
        EnzymeRoleSpec("CYP2C19", "substrate", "major", note_es="Metabolizado por CYP2C19 con mínima inhibición enzimática (preferido con clopidogrel)."),
    ],
    "rabeprazole": [
        EnzymeRoleSpec("CYP2C19", "substrate", "minor", note_es="Principalmente reducción no enzimática; menor sensibilidad a variantes CYP2C19."),
    ],
    "clarithromycin": [
        EnzymeRoleSpec("CYP3A4", "inhibitor", "strong", note_es="Inhibidor potente e irreversible (dependiente de mecanismo) de CYP3A4."),
        EnzymeRoleSpec("P-gp", "inhibitor", "strong", note_es="Inhibidor potente de la glicoproteína P (transportador de eflujo)."),
        EnzymeRoleSpec(SLCO1B1_CANONICAL, "inhibitor", "moderate", note_es="Inhibe la captación hepática de estatinas por OATP1B1 (SLCO1B1)."),
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "amoxicillin": [],
    "clavulanic acid": [],
    "metronidazole": [
        EnzymeRoleSpec("CYP2C9", "inhibitor", "moderate", note_es="Inhibe el metabolismo de S-warfarina, acenocumarol y otros sustratos de CYP2C9."),
    ],
    "ciprofloxacin": [
        EnzymeRoleSpec("CYP1A2", "inhibitor", "strong", note_es="Inhibidor potente de CYP1A2 (eleva teofilina, tizanidina, clozapina y cafeína)."),
    ],
    "sulfamethoxazole": [
        EnzymeRoleSpec("CYP2C9", "inhibitor", "moderate", note_es="Inhibe CYP2C9 (eleva marcadamente warfarina, acenocumarol y fenitoína)."),
    ],
    "atorvastatin": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Metabolismo principal por CYP3A4; sensible a inhibidores potentes."),
        EnzymeRoleSpec(SLCO1B1_CANONICAL, "substrate", "major", note_es="Transportador hepático OATP1B1 (gen SLCO1B1)."),
        EnzymeRoleSpec("P-gp", "substrate", "minor"),
    ],
    "simvastatin": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato altamente sensible a CYP3A4 (riesgo grave de miopatía con inhibidores fuertes)."),
        EnzymeRoleSpec(SLCO1B1_CANONICAL, "substrate", "sensitive", note_es="Fuerte asociación entre variantes SLCO1B1 y miopatía por simvastatina."),
    ],
    "rosuvastatin": [
        EnzymeRoleSpec(SLCO1B1_CANONICAL, "substrate", "major", note_es="Captación hepática por OATP1B1 (SLCO1B1)."),
        EnzymeRoleSpec("ABCG2", "substrate", "major", note_es="Eflujo intestinal/biliar por BCRP (gen ABCG2); mínimo metabolismo CYP."),
        EnzymeRoleSpec("CYP2C9", "substrate", "minor"),
    ],
    "pravastatin": [
        EnzymeRoleSpec(SLCO1B1_CANONICAL, "substrate", "major", note_es="Transportada por OATP1B1 (SLCO1B1); no depende de CYP3A4."),
    ],
    "clopidogrel": [
        EnzymeRoleSpec(
            "CYP2C19",
            "substrate",
            "sensitive",
            is_prodrug_activation=True,
            note_es="Profármaco: requiere CYP2C19 para convertirse en su metabolito activo antiagregante.",
        ),
        EnzymeRoleSpec("CYP2C8", "inhibitor", "strong", note_es="Su metabolito acil-glucurónido inhibe fuertemente CYP2C8 (ej. repaglinida)."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor", is_prodrug_activation=True),
    ],
    "warfarin": [
        EnzymeRoleSpec("CYP2C9", "substrate", "sensitive", note_es="Metaboliza S-warfarina (enantiómero más potente)."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor", note_es="Metaboliza parcialmente R-warfarina."),
        EnzymeRoleSpec("CYP1A2", "substrate", "minor"),
    ],
    "acenocoumarol": [
        EnzymeRoleSpec("CYP2C9", "substrate", "sensitive", note_es="Vía principal de eliminación de acenocumarol (Sintrom)."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "apixaban": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Eliminación dual por CYP3A4 y P-gp."),
        EnzymeRoleSpec("P-gp", "substrate", "major"),
    ],
    "rivaroxaban": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Eliminación dual por CYP3A4 y P-gp; evitar inhibidores/inductores duales fuertes."),
        EnzymeRoleSpec("P-gp", "substrate", "major"),
    ],
    "amlodipine": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Metabolizado extensamente por CYP3A4 (riesgo de hipotensión con inhibidores potentes)."),
        EnzymeRoleSpec("CYP3A4", "inhibitor", "weak", note_es="Inhibición leve de CYP3A4 (límite FDA: simvastatina ≤20 mg/día)."),
    ],
    "losartan": [
        EnzymeRoleSpec(
            "CYP2C9",
            "substrate",
            "major",
            is_prodrug_activation=True,
            note_es="Requiere CYP2C9 para formar su metabolito activo principal (E-3174).",
        ),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "metoprolol": [
        EnzymeRoleSpec("CYP2D6", "substrate", "sensitive", note_es="Metabolismo predominante por CYP2D6 (~70–80%)."),
    ],
    "amiodarone": [
        EnzymeRoleSpec("CYP2C9", "inhibitor", "moderate", note_es="Inhibe fuertemente y por semanas el aclaramiento de warfarina/acenocumarol."),
        EnzymeRoleSpec("CYP2D6", "inhibitor", "moderate"),
        EnzymeRoleSpec("CYP3A4", "inhibitor", "moderate"),
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
        EnzymeRoleSpec("P-gp", "inhibitor", "strong", note_es="Eleva concentraciones de digoxina y anticoagulantes directos."),
    ],
    "digoxin": [
        EnzymeRoleSpec("P-gp", "substrate", "sensitive", note_es="Índice terapéutico estrecho; inhibidores de P-gp elevan rápidamente riesgo de intoxicación."),
    ],
    "sertraline": [
        EnzymeRoleSpec("CYP2C19", "substrate", "major"),
        EnzymeRoleSpec("CYP2B6", "substrate", "minor"),
        EnzymeRoleSpec("CYP2D6", "inhibitor", "weak"),
    ],
    "escitalopram": [
        EnzymeRoleSpec("CYP2C19", "substrate", "sensitive", note_es="Aclaramiento regulado principalmente por CYP2C19."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "citalopram": [
        EnzymeRoleSpec("CYP2C19", "substrate", "sensitive", note_es="Aclaramiento regulado por CYP2C19; riesgo dosis-dependiente de prolongación QT."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "fluoxetine": [
        EnzymeRoleSpec("CYP2D6", "inhibitor", "strong", note_es="Inhibidor potente y prolongado de CYP2D6 (persiste hasta 5 semanas por norfluoxetina)."),
        EnzymeRoleSpec("CYP2C19", "inhibitor", "moderate"),
        EnzymeRoleSpec("CYP2D6", "substrate", "major"),
    ],
    "paroxetine": [
        EnzymeRoleSpec("CYP2D6", "inhibitor", "strong", note_es="Inhibidor potente de CYP2D6 (fenoconversión hacia PM funcional)."),
        EnzymeRoleSpec("CYP2D6", "substrate", "major"),
    ],
    "venlafaxine": [
        EnzymeRoleSpec("CYP2D6", "substrate", "sensitive", note_es="CYP2D6 convierte venlafaxina en O-desmetilvenlafaxina (metabolito activo)."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "amitriptyline": [
        EnzymeRoleSpec("CYP2C19", "substrate", "major", note_es="Convierte amitriptilina en nortriptilina."),
        EnzymeRoleSpec("CYP2D6", "substrate", "major", note_es="Hidroxilación de amitriptilina y nortriptilina."),
    ],
    "bupropion": [
        EnzymeRoleSpec("CYP2D6", "inhibitor", "strong", note_es="Inhibidor potente de CYP2D6."),
        EnzymeRoleSpec("CYP2B6", "substrate", "sensitive"),
    ],
    "quetiapine": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Eliminación casi exclusiva por CYP3A4."),
    ],
    "risperidone": [
        EnzymeRoleSpec("CYP2D6", "substrate", "sensitive", note_es="CYP2D6 convierte risperidona en 9-hidroxirisperidona (paliperidona)."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "carbamazepine": [
        EnzymeRoleSpec("CYP3A4", "inducer", "strong", note_es="Inductor potente que acelera el metabolismo de múltiples fármacos."),
        EnzymeRoleSpec("CYP2C19", "inducer", "strong"),
        EnzymeRoleSpec("CYP2C9", "inducer", "moderate", note_es="Acelera aclaramiento de warfarina/acenocumarol."),
        EnzymeRoleSpec("P-gp", "inducer", "strong"),
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "phenytoin": [
        EnzymeRoleSpec("CYP2C9", "substrate", "sensitive", note_es="Cinética no lineal; pequeñas caídas de CYP2C9 elevan mucho el nivel sérico."),
        EnzymeRoleSpec("CYP2C19", "substrate", "minor"),
        EnzymeRoleSpec("CYP3A4", "inducer", "strong"),
        EnzymeRoleSpec("CYP2C19", "inducer", "strong"),
        EnzymeRoleSpec("CYP2C9", "inducer", "moderate"),
    ],
    "diazepam": [
        EnzymeRoleSpec("CYP2C19", "substrate", "major"),
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "clonazepam": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "alprazolam": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Metabolizado casi exclusivamente por CYP3A4 (riesgo de sedación excesiva con claritromicina/fluconazol)."),
    ],
    "diclofenac": [
        EnzymeRoleSpec("CYP2C9", "substrate", "major"),
    ],
    "glibenclamide": [
        EnzymeRoleSpec("CYP2C9", "substrate", "major", note_es="Metabolizado por CYP2C9 (riesgo de hipoglucemia con inhibidores CYP2C9 como fluconazol/cotrimoxazol)."),
    ],
    "tramadol": [
        EnzymeRoleSpec(
            "CYP2D6",
            "substrate",
            "sensitive",
            is_prodrug_activation=True,
            note_es="Requiere CYP2D6 para generar O-desmetiltramadol (metabolito con alta afinidad opioide mu).",
        ),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "codeine": [
        EnzymeRoleSpec(
            "CYP2D6",
            "substrate",
            "sensitive",
            is_prodrug_activation=True,
            note_es="Profármaco: CYP2D6 convierte codeína en morfina (toxicidad en UM, ineficacia en PM).",
        ),
    ],
    "ibuprofen": [
        EnzymeRoleSpec("CYP2C9", "substrate", "major", note_es="Metabolizado principalmente por CYP2C9."),
    ],
    "celecoxib": [
        EnzymeRoleSpec("CYP2C9", "substrate", "sensitive", note_es="Aclaramiento muy dependiente de CYP2C9."),
    ],
    "meloxicam": [
        EnzymeRoleSpec("CYP2C9", "substrate", "major", note_es="Metabolismo predominante por CYP2C9 (vida media prolongada en PM)."),
    ],
    "naproxen": [
        EnzymeRoleSpec("CYP2C9", "substrate", "minor"),
    ],
    "colchicine": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Índice terapéutico estrecho; inhibidores fuertes de CYP3A4/P-gp son potencialmente fatales."),
        EnzymeRoleSpec("P-gp", "substrate", "sensitive"),
    ],
    "fluconazole": [
        EnzymeRoleSpec("CYP2C19", "inhibitor", "strong", note_es="Inhibidor potente de CYP2C19."),
        EnzymeRoleSpec("CYP2C9", "inhibitor", "moderate", note_es="Inhibidor moderado-fuerte de CYP2C9."),
        EnzymeRoleSpec("CYP3A4", "inhibitor", "moderate"),
    ],
    "voriconazole": [
        EnzymeRoleSpec("CYP2C19", "substrate", "sensitive", note_es="Vía principal de metabolismo; gran variabilidad farmacogenómica."),
        EnzymeRoleSpec("CYP3A4", "inhibitor", "strong"),
        EnzymeRoleSpec("CYP2C19", "inhibitor", "moderate"),
        EnzymeRoleSpec("CYP2C9", "inhibitor", "moderate"),
    ],
    "rifampin": [
        EnzymeRoleSpec("CYP3A4", "inducer", "strong", note_es="Uno de los inductores enzimáticos más potentes en clínica."),
        EnzymeRoleSpec("CYP2C19", "inducer", "strong"),
        EnzymeRoleSpec("CYP2C9", "inducer", "strong"),
        EnzymeRoleSpec("P-gp", "inducer", "strong"),
    ],
    "ondansetron": [
        EnzymeRoleSpec("CYP2D6", "substrate", "major", note_es="Metabolizadores ultrarrápidos pueden presentar menor efecto antiemético."),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "tamoxifen": [
        EnzymeRoleSpec(
            "CYP2D6",
            "substrate",
            "sensitive",
            is_prodrug_activation=True,
            note_es="Requiere CYP2D6 para formar endoxifeno (metabolito activo clave).",
        ),
    ],
    "tacrolimus": [
        EnzymeRoleSpec("CYP3A5", "substrate", "sensitive", note_es="Expresores de CYP3A5 requieren dosis más altas; varía fuertemente según ancestría."),
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive"),
        EnzymeRoleSpec("P-gp", "substrate", "major"),
    ],
    "domperidone": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Contraindicada con inhibidores potentes CYP3A4 (claritromicina, fluconazol) por riesgo de arritmia QT."),
    ],
    "duloxetine": [
        EnzymeRoleSpec("CYP1A2", "substrate", "major"),
        EnzymeRoleSpec("CYP2D6", "substrate", "major"),
        EnzymeRoleSpec("CYP2D6", "inhibitor", "moderate"),
    ],
    "zolpidem": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "trazodone": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "tamsulosin": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
        EnzymeRoleSpec("CYP2D6", "substrate", "major"),
    ],
    "oral contraceptive": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Inductores potentes (rifampicina, carbamazepina, fenitoína, Hierba de San Juan) reducen eficacia anticonceptiva."),
    ],
    "ergotamine": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato CYP3A4 crítico: inhibidores potentes causan ergotismo/vasoespasmo grave."),
    ],
    "sildenafil": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive"),
    ],
    "ticagrelor": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive"),
    ],
    "zopiclone": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "haloperidol": [
        EnzymeRoleSpec("CYP2D6", "substrate", "major"),
        EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
    ],
    "olanzapine": [
        EnzymeRoleSpec("CYP1A2", "substrate", "major"),
    ],
    "aripiprazole": [
        EnzymeRoleSpec("CYP2D6", "substrate", "major"),
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "dexamethasone": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
        EnzymeRoleSpec("CYP3A4", "inducer", "moderate"),
    ],
    "atazanavir": [
        EnzymeRoleSpec("CYP3A4", "inhibitor", "strong"),
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "efavirenz": [
        EnzymeRoleSpec("CYP2B6", "substrate", "major"),
        EnzymeRoleSpec("CYP3A4", "inducer", "moderate"),
    ],
    "dabigatran": [
        EnzymeRoleSpec("P-gp", "substrate", "sensitive"),
    ],
    "tadalafil": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive"),
    ],
    "dextromethorphan": [
        EnzymeRoleSpec("CYP2D6", "substrate", "sensitive"),
    ],
    "melatonin": [
        EnzymeRoleSpec("CYP1A2", "substrate", "major"),
    ],
    "st johns wort": [
        EnzymeRoleSpec("CYP3A4", "inducer", "strong"),
        EnzymeRoleSpec("CYP2C9", "inducer", "moderate"),
        EnzymeRoleSpec("CYP2C19", "inducer", "moderate"),
        EnzymeRoleSpec("P-gp", "inducer", "strong"),
    ],
    "cannabidiol": [
        EnzymeRoleSpec("CYP2C19", "inhibitor", "strong"),
        EnzymeRoleSpec("CYP3A4", "inhibitor", "moderate"),
        EnzymeRoleSpec("CYP2C9", "inhibitor", "moderate"),
    ],
    # --- v0.8.0 Empirical High-Volume Outpatient & High-Concomitance CYP/P-gp Roles ---
    "nirmatrelvir/ritonavir": [
        EnzymeRoleSpec("CYP3A4", "inhibitor", "strong", note_es="Ritonavir produce inhibición irreversible muy potente de CYP3A4 (dura hasta 3 días tras terminar Paxlovid)."),
        EnzymeRoleSpec("P-gp", "inhibitor", "strong"),
    ],
    "itraconazole": [
        EnzymeRoleSpec("CYP3A4", "inhibitor", "strong", note_es="Inhibidor muy potente de CYP3A4 y P-gp."),
        EnzymeRoleSpec("P-gp", "inhibitor", "strong"),
    ],
    "terbinafine": [
        EnzymeRoleSpec("CYP2D6", "inhibitor", "strong", note_es="Inhibición potente y prolongada de CYP2D6 (puede persistir semanas tras finalizar el tratamiento)."),
    ],
    "diltiazem": [
        EnzymeRoleSpec("CYP3A4", "inhibitor", "moderate", note_es="Inhibidor moderado de CYP3A4 (limita simvastatina ≤10 mg/día y eleva DOACs/colchicina)."),
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "verapamil": [
        EnzymeRoleSpec("CYP3A4", "inhibitor", "moderate", note_es="Inhibidor moderado de CYP3A4 y fuerte de P-gp (eleva dabigatrán, digoxina, simvastatina, colchicina)."),
        EnzymeRoleSpec("P-gp", "inhibitor", "strong"),
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "propranolol": [
        EnzymeRoleSpec("CYP2D6", "substrate", "major"),
        EnzymeRoleSpec("CYP1A2", "substrate", "major"),
    ],
    "tizanidine": [
        EnzymeRoleSpec("CYP1A2", "substrate", "sensitive", note_es="Sustrato ultrasensible de CYP1A2: contraindicado con ciprofloxacino o fluvoxamina (sube 10x)."),
    ],
    "ivabradine": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato CYP3A4 estricto: contraindicada con inhibidores potentes CYP3A4 y diltiazem/verapamilo."),
    ],
    "eplerenone": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Contraindicada con inhibidores potentes de CYP3A4 por riesgo grave de hiperkalemia."),
    ],
    "edoxaban": [
        EnzymeRoleSpec("P-gp", "substrate", "sensitive"),
    ],
    "cilostazol": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
        EnzymeRoleSpec("CYP2C19", "substrate", "major"),
    ],
    "oxycodone": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
        EnzymeRoleSpec("CYP2D6", "substrate", "minor", is_prodrug_activation=True),
    ],
    "fentanyl": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Inhibidores potentes CYP3A4 elevan riesgo de depresión respiratoria fatal."),
    ],
    "fluticasone": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Con ritonavir/Paxlovid o itraconazol se acumula sistémicamente (riesgo de síndrome de Cushing y supresión suprarrenal)."),
    ],
    "cyclosporine": [
        EnzymeRoleSpec("CYP3A4", "substrate", "sensitive"),
        EnzymeRoleSpec("P-gp", "substrate", "sensitive"),
        EnzymeRoleSpec("CYP3A4", "inhibitor", "moderate"),
        EnzymeRoleSpec("P-gp", "inhibitor", "strong"),
    ],
    "solifenacin": [
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "loperamide": [
        EnzymeRoleSpec("P-gp", "substrate", "sensitive"),
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    ],
    "topiramate": [
        EnzymeRoleSpec("CYP3A4", "inducer", "moderate", note_es="A dosis ≥200 mg/día induce el metabolismo de estrógenos de anticonceptivos orales."),
    ],
}


# Pharmacodynamic risk tags — ALL tags here are actively evaluated in ddi_engine.py!
PD_RISK_TAGS: dict[str, set[str]] = {
    "clarithromycin": {"qt_prolongation", "cdiff_antibiotic"},
    "azithromycin": {"qt_prolongation", "cdiff_antibiotic"},
    "levofloxacin": {"qt_prolongation", "cdiff_antibiotic", "seizure_threshold"},
    "ciprofloxacin": {"qt_prolongation", "cdiff_antibiotic", "seizure_threshold"},
    "amoxicillin": {"cdiff_antibiotic"},
    "clavulanic acid": {"cdiff_antibiotic"},
    "omeprazole": {"cdiff_ppi", "ppi"},
    "esomeprazole": {"cdiff_ppi", "ppi"},
    "lansoprazole": {"cdiff_ppi", "ppi"},
    "pantoprazole": {"cdiff_ppi", "ppi"},
    "rabeprazole": {"cdiff_ppi", "ppi"},
    # Ondansetron / Granisetron: QT prolongation (keep serotonergic PD off 5-HT3 alone to avoid false-positive tramadol alarms)
    "ondansetron": {"qt_prolongation"},
    "granisetron": {"qt_prolongation"},
    "domperidone": {"qt_prolongation"},
    "amiodarone": {"qt_prolongation"},
    "escitalopram": {"qt_prolongation", "serotonergic", "bleeding_risk", "ssri"},
    "citalopram": {"qt_prolongation", "serotonergic", "bleeding_risk", "ssri"},
    "sertraline": {"serotonergic", "bleeding_risk", "ssri"},
    "fluoxetine": {"qt_prolongation", "serotonergic", "bleeding_risk", "ssri"},
    "paroxetine": {"serotonergic", "bleeding_risk", "anticholinergic", "ssri"},
    "venlafaxine": {"serotonergic", "bleeding_risk", "ssri"},
    "duloxetine": {"serotonergic", "bleeding_risk", "ssri"},
    "mirtazapine": {"serotonergic", "cns_depression"},
    "trazodone": {"qt_prolongation", "serotonergic", "cns_depression"},
    "amitriptyline": {"qt_prolongation", "serotonergic", "cns_depression", "anticholinergic", "seizure_threshold"},
    "clomipramine": {"qt_prolongation", "serotonergic", "cns_depression", "anticholinergic", "seizure_threshold"},
    "quetiapine": {"qt_prolongation", "cns_depression", "anticholinergic", "antipsychotic"},
    "risperidone": {"qt_prolongation", "cns_depression", "antipsychotic"},
    "tramadol": {"serotonergic", "cns_depression", "seizure_threshold"},
    "codeine": {"cns_depression"},
    "diazepam": {"cns_depression", "benzo"},
    "clonazepam": {"cns_depression", "benzo"},
    "lorazepam": {"cns_depression", "benzo"},
    "alprazolam": {"cns_depression", "benzo"},
    "zolpidem": {"cns_depression"},
    "pregabalin": {"cns_depression"},
    "gabapentin": {"cns_depression"},
    "cyclobenzaprine": {"cns_depression", "anticholinergic", "serotonergic"},
    "bupropion": {"seizure_threshold"},
    "warfarin": {"anticoagulant", "bleeding_risk"},
    "acenocoumarol": {"anticoagulant", "bleeding_risk"},
    "apixaban": {"anticoagulant", "bleeding_risk"},
    "rivaroxaban": {"anticoagulant", "bleeding_risk"},
    "clopidogrel": {"antiplatelet", "bleeding_risk"},
    "aspirin": {"antiplatelet", "bleeding_risk", "gi_bleed"},
    "bismuth subsalicylate": {"gi_bleed", "salicylate"},
    "ibuprofen": {"bleeding_risk", "gi_bleed", "nephrotox_nsaid", "nsaid"},
    "naproxen": {"bleeding_risk", "gi_bleed", "nephrotox_nsaid", "nsaid"},
    "meloxicam": {"bleeding_risk", "gi_bleed", "nephrotox_nsaid", "nsaid"},
    "celecoxib": {"bleeding_risk", "nephrotox_nsaid", "nsaid"},
    "dexketoprofen": {"bleeding_risk", "gi_bleed", "nephrotox_nsaid", "nsaid"},
    "diclofenac": {"bleeding_risk", "gi_bleed", "nephrotox_nsaid", "nsaid"},
    "ketoprofen": {"bleeding_risk", "gi_bleed", "nephrotox_nsaid", "nsaid"},
    "prednisone": {"gi_bleed", "corticosteroid"},
    "enalapril": {"hyperkalemia", "raas_blocker"},
    "losartan": {"hyperkalemia", "raas_blocker"},
    "valsartan": {"hyperkalemia", "raas_blocker"},
    "olmesartan": {"hyperkalemia", "raas_blocker"},
    "spironolactone": {"hyperkalemia", "diuretic"},
    "trimethoprim": {"hyperkalemia"},
    "furosemide": {"diuretic", "k_depleting_diuretic"},
    "hydrochlorothiazide": {"diuretic", "k_depleting_diuretic"},
    "empagliflozin": {"sglt2"},
    "dapagliflozin": {"sglt2"},
    "fluconazole": {"qt_prolongation"},
    "voriconazole": {"qt_prolongation"},
    "atorvastatin": {"myopathy_risk", "statin"},
    "simvastatin": {"myopathy_risk", "statin"},
    "rosuvastatin": {"myopathy_risk", "statin"},
    "pravastatin": {"myopathy_risk", "statin"},
    "colchicine": {"myopathy_risk"},
    "tacrolimus": {"nephrotox_cni", "hyperkalemia"},
    "lithium": {"lithium"},
    "methotrexate": {"methotrexate"},
    "ketorolac": {"bleeding_risk", "gi_bleed", "nephrotox_nsaid", "nsaid"},
    "lysine clonixinate": {"bleeding_risk", "gi_bleed", "nephrotox_nsaid", "nsaid"},
    "etoricoxib": {"bleeding_risk", "nephrotox_nsaid", "nsaid"},
    "nimesulide": {"bleeding_risk", "gi_bleed", "nephrotox_nsaid", "nsaid"},
    "ramipril": {"hyperkalemia", "raas_blocker"},
    "candesartan": {"hyperkalemia", "raas_blocker"},
    "telmisartan": {"hyperkalemia", "raas_blocker"},
    "sacubitril/valsartan": {"hyperkalemia", "raas_blocker", "arni"},
    "indapamide": {"diuretic", "k_depleting_diuretic"},
    "torasemide": {"diuretic", "k_depleting_diuretic"},
    "dabigatran": {"anticoagulant", "bleeding_risk"},
    "ticagrelor": {"antiplatelet", "bleeding_risk"},
    "zopiclone": {"cns_depression"},
    "bromazepam": {"cns_depression", "benzo"},
    "haloperidol": {"qt_prolongation", "cns_depression", "antipsychotic"},
    "olanzapine": {"cns_depression", "anticholinergic", "antipsychotic"},
    "aripiprazole": {"antipsychotic"},
    "pargeverine": {"anticholinergic"},
    "scopolamine butylbromide": {"anticholinergic"},
    "chlorpheniramine": {"anticholinergic", "cns_depression"},
    "dexamethasone": {"gi_bleed", "corticosteroid"},
    "ergotamine": {"ergot"},
    "isosorbide mononitrate": {"nitrate"},
    "nitroglycerin": {"nitrate"},
    "nicorandil": {"nitrate"},
    "sildenafil": {"pde5_inhibitor"},
    "tadalafil": {"pde5_inhibitor"},
    "tamsulosin": {"alpha_blocker"},
    "doxazosin": {"alpha_blocker", "antihypertensive"},
    "phenylephrine": {"decongestant"},
    "pseudoephedrine": {"decongestant"},
    "dextromethorphan": {"serotonergic"},
    "sumatriptan": {"serotonergic", "triptan"},
    "st johns wort": {"serotonergic"},
    "cannabidiol": {"cns_depression"},
    "valerian": {"cns_depression"},
    "melatonin": {"cns_depression"},
    "amlodipine": {"antihypertensive"},
    "bisoprolol": {"antihypertensive"},
    "carvedilol": {"antihypertensive", "nonselective_beta_blocker"},
    "nebivolol": {"antihypertensive"},
    "atenolol": {"antihypertensive"},
    "propranolol": {"antihypertensive", "nonselective_beta_blocker"},
    "sotalol": {"antihypertensive", "qt_prolongation", "nonselective_beta_blocker"},
    "labetalol": {"antihypertensive", "nonselective_beta_blocker"},
    "timolol": {"antihypertensive", "nonselective_beta_blocker"},
    "nadolol": {"antihypertensive", "nonselective_beta_blocker"},
    "salbutamol": {"beta2_agonist"},
    "formoterol": {"beta2_agonist"},
    "salmeterol": {"beta2_agonist"},
    "vilanterol": {"beta2_agonist"},
    "terbutaline": {"beta2_agonist"},
    "indacaterol": {"beta2_agonist"},
    "olodaterol": {"beta2_agonist"},
    "potassium chloride": {"hyperkalemia"},
    "diltiazem": {"antihypertensive"},
    "verapamil": {"antihypertensive"},
    "chlorthalidone": {"diuretic", "k_depleting_diuretic", "antihypertensive"},
    "eplerenone": {"hyperkalemia", "diuretic"},
    "edoxaban": {"anticoagulant", "bleeding_risk"},
    "prasugrel": {"antiplatelet", "bleeding_risk"},
    "cilostazol": {"antiplatelet", "bleeding_risk"},
    "fenofibrate": {"myopathy_risk"},
    "morphine": {"cns_depression", "opioid"},
    "oxycodone": {"cns_depression", "opioid"},
    "fentanyl": {"cns_depression", "opioid", "serotonergic"},
    "tapentadol": {"cns_depression", "opioid", "serotonergic", "seizure_threshold"},
    "desvenlafaxine": {"serotonergic", "bleeding_risk", "ssri"},
    "hydroxyzine": {"qt_prolongation", "cns_depression", "anticholinergic"},
    "baclofen": {"cns_depression"},
    "tizanidine": {"cns_depression", "antihypertensive"},
    "oxybutynin": {"anticholinergic", "cns_depression"},
    "solifenacin": {"anticholinergic", "qt_prolongation"},
    "prednisolone": {"gi_bleed", "corticosteroid"},
    "methylprednisolone": {"gi_bleed", "corticosteroid"},
    "deflazacort": {"gi_bleed", "corticosteroid"},
    "hydroxychloroquine": {"qt_prolongation"},
    "cyclosporine": {"nephrotox_cni", "hyperkalemia"},
}


# Age-band safety rules (Geriatric pharmacology / AEMPS-FDA SmPC / pediatric warnings)
GERIATRIC_ALERTS_ES: dict[str, str] = {
    "clarithromycin": "En personas de 65+ años existe mayor sensibilidad a prolongación del intervalo QT, alteraciones electrolíticas/renales e interacciones cardiovasculares.",
    "omeprazole": "En adultos mayores, los IBP son útiles en esquemas cortos (como H. pylori), pero en uso prolongado (>8 semanas) conviene revisar con el médico por C. difficile, magnesio bajo y fragilidad ósea (seguridad geriátrica AEMPS/FDA).",
    "esomeprazole": "En adultos mayores, evitar uso indefinido sin indicación clara (seguridad geriátrica AEMPS/FDA); en esquemas cortos de erradicación suele ser bien tolerado.",
    "lansoprazole": "En mayores de 65 años, revisar duración del tratamiento si se extiende más allá del esquema agudo (seguridad geriátrica AEMPS/FDA).",
    "pantoprazole": "En mayores de 65 años, reevaluar necesidad si el uso se prolonga más de 8 semanas.",
    "rabeprazole": "En mayores de 65 años, revisar necesidad si el tratamiento supera 8 semanas continuas (seguridad geriátrica AEMPS/FDA).",
    "ibuprofen": "Seguridad geriátrica (AEMPS/FDA): en mayores de 65 años los AINE aumentan el riesgo de sangrado digestivo, subida de presión arterial y lesión renal aguda.",
    "naproxen": "Seguridad geriátrica (AEMPS/FDA): en mayores de 65 años vigilar función renal, presión arterial y síntomas gástricos.",
    "meloxicam": "Seguridad geriátrica (AEMPS/FDA): mayor riesgo gastrointestinal y renal en adultos mayores; usar mínima dosis y duración.",
    "celecoxib": "En adultos mayores vigilar presión arterial, retención de líquidos y función renal.",
    "dexketoprofen": "Seguridad geriátrica (AEMPS/FDA): reservar para cursos muy breves en mayores de 65 años por riesgo digestivo y renal.",
    "metamizole": "En adultos mayores vigilar hipotensión y consultar de inmediato ante fiebre o infección de garganta (riesgo de agranulocitosis).",
    "diazepam": "Seguridad geriátrica (AEMPS/FDA): las benzodiazepinas de acción prolongada elevan marcadamente caídas, fracturas y deterioro cognitivo en >65 años.",
    "clonazepam": "Seguridad geriátrica (AEMPS/FDA): mayor sensibilidad a sedación, mareo y caídas en adultos mayores.",
    "lorazepam": "Seguridad geriátrica (AEMPS/FDA): las benzodiazepinas aumentan el riesgo de caídas, fracturas y confusión en mayores de 65 años.",
    "alprazolam": "Seguridad geriátrica (AEMPS/FDA): alto riesgo de caídas, sedación y dependencia en adultos mayores.",
    "diclofenac": "Seguridad geriátrica (AEMPS/FDA): evitar AINEs sistémicos crónicos en mayores de 65 años por riesgo digestivo, renal y cardiovascular.",
    "glibenclamide": "guías de seguridad geriátrica (AEMPS/FDA) (evitar): sulfonilurea de acción prolongada con alto riesgo de hipoglucemia grave y prolongada en mayores de 65 años.",
    "amitriptyline": "Seguridad geriátrica (AEMPS/FDA): fuerte carga anticolinérgica, hipotensión ortostática y riesgo de caídas/confusión en >65 años.",
    "quetiapine": "FDA Boxed Warning & Seguridad geriátrica (AEMPS/FDA): los antipsicóticos conllevan mayor riesgo de eventos cerebrovasculares, caídas y mortalidad en adultos mayores con demencia.",
    "risperidone": "FDA Boxed Warning & Seguridad geriátrica (AEMPS/FDA): evitar en demencia sin psicosis refractaria por riesgo cerebrovascular, parkinsonismo y caídas.",
    "citalopram": "FDA recomienda no exceder 20 mg/día en mayores de 60 años por prolongación del intervalo QT.",
    "escitalopram": "En mayores de 65 años suelen indicarse dosis máximas menores (ej. 10 mg/día) por mayor exposición plasmática y vigilancia de QT/sodio.",
    "tramadol": "En adultos mayores aumenta mareo, caídas, confusión e hiponatremia; iniciar con precaución.",
    "codeine": "En mayores de 65 años aumenta el riesgo de sedación, estreñimiento severo y caídas.",
    "levofloxacin": "En mayores de 65 años aumenta el riesgo de tendinitis/rotura tendinosa, hipoglucemia y confusión.",
    "ciprofloxacin": "En mayores de 65 años vigilar tendones, confusión y ajuste renal.",
    "digoxin": "En mayores de 65 años la función renal disminuye y la digoxina se acumula fácilmente; vigilar dosis bajas y síntomas de toxicidad.",
    "warfarin": "Los adultos mayores suelen requerir dosis menores y controles de INR más cercanos ante cualquier antibiótico nuevo.",
    "acenocoumarol": "Mayor sensibilidad anticoagulante en adultos mayores; controlar INR estrechamente al añadir o retirar medicamentos.",
    "colchicine": "En mayores de 65 años el aclaramiento renal disminuye, elevando rápidamente el riesgo de toxicidad por colchicina.",
    "metformin": "Controlar función renal (TFG/creatinina) al menos anualmente en mayores de 65 años.",
    "spironolactone": "Vigilar potasio y función renal en mayores de 65 años (mayor riesgo de hiperkalemia).",
    "zolpidem": "Seguridad geriátrica (AEMPS/FDA): los hipnóticos Z elevan fuertemente el riesgo de caídas, fracturas y confusión nocturna en mayores de 65 años.",
    "cyclobenzaprine": "Seguridad geriátrica (AEMPS/FDA): relajante muscular con fuerte efecto anticolinérgico y sedante; evitar en mayores de 65 años.",
    "nitrofurantoin": "Seguridad geriátrica (AEMPS/FDA): evitar si la función renal está reducida (TFG <30 mL/min) y en uso supresivo prolongado por toxicidad pulmonar/hepática.",
    "domperidone": "AEMPS/EMA: mayor riesgo de arritmia cardíaca (QT) en mayores de 60 años; usar dosis mínima (≤30 mg/día) y máxima brevedad.",
    "ketoprofen": "Seguridad geriátrica (AEMPS/FDA): mayor riesgo digestivo y renal en mayores de 65 años.",
    "tamsulosin": "Vigilar mareo al levantarse de la cama o al ir al baño de noche (hipotensión ortostática y riesgo de caídas).",
    "pregabalin": "En mayores de 65 años ajustar según función renal y vigilar mareo/somnolencia con riesgo de caídas.",
    "chlorpheniramine": "guías de seguridad geriátrica (AEMPS/FDA) (evitar): antihistamínico de 1ª generación con fuerte carga anticolinérgica (ACB=3), confusión, somnolencia y alto riesgo de caídas en mayores de 65 años.",
    "doxazosin": "Seguridad geriátrica (AEMPS/FDA): alto riesgo de hipotensión ortostática y desmayos al levantarse en mayores de 65 años.",
    "phenylephrine": "Descongestionante que puede elevar la presión arterial, acelerar el pulso y dificultar la micción (próstata) en mayores de 65 años.",
    "pseudoephedrine": "Evitar en mayores de 65 años con hipertensión, cardiopatía o hiperplasia prostática.",
    "oxybutynin": "guías de seguridad geriátrica (AEMPS/FDA) (evitar): anticolinérgico urinario potente (ACB=3) asociado a confusión, deterioro cognitivo, boca seca y caídas en mayores de 65 años.",
    "solifenacin": "Seguridad geriátrica (AEMPS/FDA): alta carga anticolinérgica (ACB=3) en mayores de 65 años; vigilar confusión, estreñimiento y QT.",
    "hydroxyzine": "guías de seguridad geriátrica (AEMPS/FDA) y AEMPS (evitar en >65 años): carga anticolinérgica máxima (ACB=3), sedación intensa y prolongación del QT.",
    "glimepiride": "Seguridad geriátrica (AEMPS/FDA): las sulfonilureas conllevan riesgo aumentado de hipoglucemia grave en mayores de 65 años.",
    "tizanidine": "Seguridad geriátrica (AEMPS/FDA): relajante muscular con alto riesgo de hipotensión, sedación y caídas en mayores de 65 años.",
    "baclofen": "En mayores de 65 años o deterioro renal se acumula fácilmente provocando somnolencia severa y confusión.",
}

PEDIATRIC_ALERTS_ES: dict[str, str] = {
    "codeine": "FDA Boxed Warning: contraindicada en menores de 12 años y desaconsejada en adolescentes de riesgo por depresión respiratoria fatal en CYP2D6 UM.",
    "tramadol": "FDA Boxed Warning: contraindicado en menores de 12 años por depresión respiratoria dependiente de CYP2D6.",
    "tetracycline": "Evitar en menores de 8 años por riesgo de decoloración dental permanente y alteración del esmalte.",
    "doxycycline": "En menores de 8 años solo se usa en cursos cortos bajo indicación pediátrica específica.",
    "levofloxacin": "Las fluoroquinolonas se reservan en pediatría solo para indicaciones específicas por riesgo musculoesquelético.",
    "ciprofloxacin": "Uso restringido en pediatría a indicaciones específicas supervisadas por especialista.",
    "aspirin": "Evitar en niños y adolescentes con cuadros virales por riesgo de síndrome de Reye.",
    "bismuth subsalicylate": "Contiene salicilato: evitar en niños y adolescentes con cuadros febriles/virales por riesgo de síndrome de Reye.",
    "metoclopramide": "EMA / AEMPS: contraindicada en menores de 1 año y restringida en niños/adolescentes por alto riesgo de reacciones extrapiramidales agudas (distonía).",
}

# Separated Pregnancy vs Lactation alerts!
PREGNANCY_ALERTS_ES: dict[str, str] = {
    "warfarin": "Contraindicada en la mayoría de los escenarios del embarazo por riesgo teratogénico y hemorrágico; requiere manejo especializado inmediato.",
    "acenocoumarol": "Evitar en embarazo por riesgo teratogénico (cumarínico); requiere evaluación médica inmediata.",
    "atorvastatin": "Las estatinas generalmente se suspenden durante el embarazo; consultar al médico tratante.",
    "simvastatin": "Evitar en embarazo; consultar con tu médico para planificar manejo.",
    "rosuvastatin": "Evitar en embarazo; revisar con el equipo médico.",
    "pravastatin": "Evaluar riesgo/beneficio con el obstetra; generalmente se evita en embarazo salvo alto riesgo seleccionado.",
    "clarithromycin": "Se prefieren alternativas (como amoxicilina o azitromicina según indicación) durante el embarazo; consultar con tu médico.",
    "tetracycline": "Contraindicada en embarazo por efectos sobre hueso y dentición fetal.",
    "doxycycline": "Generalmente evitada en embarazo salvo indicaciones específicas evaluadas por médico.",
    "enalapril": "FDA Boxed Warning: los IECA causan toxicidad fetal grave (renal/craneal); requieren cambio planificado urgente con tu médico.",
    "losartan": "FDA Boxed Warning: los ARA-II están contraindicados en el embarazo por toxicidad fetal grave.",
    "spironolactone": "Evitar en embarazo por efectos antiandrogénicos potenciales en el feto.",
    "ibuprofen": "Evitar especialmente a partir de la semana 20 de embarazo por riesgo renal fetal y cierre prematuro del conducto arterioso.",
    "naproxen": "Evitar especialmente a partir de la semana 20 de embarazo.",
    "meloxicam": "Evitar en embarazo (especialmente desde la semana 20).",
    "celecoxib": "Evitar en embarazo (especialmente desde la semana 20).",
    "dexketoprofen": "Evitar en embarazo (especialmente desde la semana 20).",
    "metamizole": "Evitar en el tercer trimestre del embarazo (riesgo de cierre del conducto arterioso y oligohidramnios).",
    "bismuth subsalicylate": "Contiene salicilato: evitar en la segunda mitad del embarazo.",
    "carbamazepine": "Requiere planificación especializada por riesgo teratogénico (tubo neural); nunca suspender bruscamente sin neurólogo.",
    "phenytoin": "Riesgo teratogénico conocido (síndrome hidantoínico fetal); requiere ajuste supervisado por neurología/obstetricia.",
    "fluconazole": "Dosis repetidas o altas en embarazo se asocian a riesgo teratogénico y pérdida gestacional; consultar alternativa tópica o evaluación médica.",
    "voriconazole": "Contraindicado en embarazo por daño fetal observado en estudios; requiere alternativa especializada.",
    "paroxetine": "Asociado a pequeño incremento de malformaciones cardíacas en primer trimestre; revisar plan con psiquiatría sin suspender de golpe.",
    "diazepam": "Evitar uso crónico en embarazo por riesgo de sedación/abstinencia neonatal.",
    "clonazepam": "Evaluar balance riesgo/beneficio con especialista; no suspender bruscamente.",
    "tamoxifen": "Contraindicado en el embarazo por riesgo fetal.",
    "capecitabine": "Contraindicada en el embarazo por teratogenicidad y toxicidad embrionaria.",
    "fluorouracil": "Contraindicado en el embarazo por toxicidad fetal grave.",
    "azathioprine": "Requiere evaluación especializada (inmunología/obstetricia); no suspender por cuenta propia.",
    "mercaptopurine": "Riesgo fetal/hematológico; requiere manejo estrictamente especializado.",
    "trimethoprim": "Antagonista de folato: evitar en primer trimestre si hay alternativa disponible.",
    "valproic acid": "CONTRAINDICADO en embarazo (altísimo riesgo de malformaciones del tubo neural y neurodesarrollo): NO suspender de golpe, acudir de urgencia a neurología/obstetricia para plan seguro.",
    "methotrexate": "ESTRICTAMENTE CONTRAINDICADO en embarazo (teratogénico grave): contactar de inmediato al especialista.",
    "valsartan": "FDA Boxed Warning: los ARA-II están contraindicados en el embarazo por toxicidad fetal grave; planificar cambio urgente con tu médico.",
    "olmesartan": "FDA Boxed Warning: contraindicado en el embarazo por toxicidad renal/fetal grave.",
    "lithium": "Requiere evaluación especializada estrecha en embarazo (riesgo cardíaco fetal bajo pero real); nunca suspender de golpe sin psiquiatría.",
    "ketoprofen": "Evitar en embarazo, especialmente a partir de la semana 20.",
    "ergotamine": "CONTRAINDICADA en embarazo (riesgo de contracciones uterinas y reducción del flujo sanguíneo fetal): suspender y consultar de inmediato.",
    "ketorolac": "Evitar en embarazo (especialmente a partir de la semana 20 por riesgo renal fetal y cierre del conducto arterioso).",
    "diclofenac": "Evitar en embarazo (especialmente a partir de la semana 20).",
    "ramipril": "FDA Boxed Warning: los IECA causan toxicidad fetal grave (renal/craneal); requieren cambio planificado urgente con tu médico.",
    "candesartan": "FDA Boxed Warning: los ARA-II están contraindicados en el embarazo por toxicidad fetal grave.",
    "telmisartan": "FDA Boxed Warning: los ARA-II están contraindicados en el embarazo por toxicidad fetal grave.",
    "sacubitril/valsartan": "CONTRAINDICADO en embarazo (bloqueo del sistema renina-angiotensina con toxicidad fetal grave).",
    "semaglutide": "Evitar en embarazo (se recomienda suspender al menos 2 meses antes de buscar embarazo); consultar con tu médico.",
    "tirzepatide": "Evitar en embarazo por datos insuficientes y riesgo fetal potencial; consultar con tu médico.",
    "liraglutide": "Evitar en embarazo; consultar con el equipo médico para opciones seguras en diabetes gestacional.",
    "phenylephrine": "Evitar descongestionantes orales en embarazo (especialmente primer trimestre o si hay hipertensión); preferir lavado nasal salino.",
    "pseudoephedrine": "Evitar en embarazo (especialmente primer trimestre o hipertensión gestacional).",
    "isotretinoin": "ESTRICTAMENTE CONTRAINDICADA en embarazo (altísimo riesgo de malformaciones fetales graves): contactar de inmediato al médico.",
    "mycophenolate": "ESTRICTAMENTE CONTRAINDICADO en embarazo (alto riesgo de aborto y malformaciones congénitas): requiere cambio planificado urgente con especialista.",
    "topiramate": "Evitar en embarazo (riesgo de fisura labiopalatina y bajo peso fetal): consultar con neurología sin suspender bruscamente si es para epilepsia.",
    "finasteride": "CONTRAINDICADA en mujeres embarazadas (incluso manipular comprimidos partidos puede dañar al feto masculino).",
    "dutasteride": "CONTRAINDICADA en mujeres embarazadas (no manipular cápsulas dañadas por riesgo fetal).",
    "eplerenone": "Evitar en embarazo salvo indicación cardiológica estricta.",
    "apixaban": "CONTRAINDICADO / evitar en embarazo (ACOD atraviesa la placenta sin seguridad fetal establecida; guías ASH/ESC/ACOG recomiendan transición inmediata a HBPM como enoxaparina).",
    "rivaroxaban": "CONTRAINDICADO / evitar en embarazo (ACOD atraviesa la placenta con riesgo teratogénico/hemorrágico; guías ASH/ESC/ACOG recomiendan transición a HBPM como enoxaparina).",
    "dabigatran": "CONTRAINDICADO / evitar en embarazo (ACOD sin seguridad fetal; guías ASH/ESC/ACOG recomiendan HBPM como enoxaparina).",
    "edoxaban": "CONTRAINDICADO / evitar en embarazo (ACOD sin seguridad fetal; guías ASH/ESC/ACOG recomiendan HBPM como enoxaparina).",
    "ciprofloxacin": "Evitar fluoroquinolonas durante el embarazo por riesgo articular/cartilaginoso fetal; valorar betalactámicos compatibles (amoxicilina, cefalexina o fosfomicina según indicación).",
    "levofloxacin": "Evitar fluoroquinolonas durante el embarazo salvo ausencia absoluta de alternativa segura.",
    "moxifloxacin": "Evitar fluoroquinolonas durante el embarazo.",
}

# Positive/monitoring pregnancy guidance (informational, NOT a stop-drug red alert!)
PREGNANCY_ADJUSTMENT_NOTES_ES: dict[str, str] = {
    "levothyroxine": "Segura y ESENCIAL en el embarazo: NO suspender nunca. Habitualmente requiere subir la dosis (~25–30%) y controlar TSH cada 4–6 semanas con tu obstetra/endocrinólogo.",
    "folic acid": "Esencial en el embarazo para proteger el desarrollo del tubo neural del bebé.",
    "ferrous sulfate": "Habitual en embarazo para prevenir anemia materna; separar al menos 2 horas del calcio y 4 horas de la levotiroxina.",
    "calcium carbonate": "Habitual en embarazo; separar al menos 2 horas del hierro y 4 horas de la levotiroxina para que ambos se absorban bien.",
}

LACTATION_ALERTS_ES: dict[str, str] = {
    "codeine": "FDA Boxed Warning en lactancia: evitar codeína durante la lactancia materna por riesgo de somnolencia extrema o depresión respiratoria grave en el bebé (especialmente si la madre es metabolizadora ultrarrápida CYP2D6).",
    "tramadol": "FDA Boxed Warning en lactancia: desaconsejado durante la lactancia materna por riesgo de depresión respiratoria en el lactante dependiente de CYP2D6.",
    "amiodarone": "Contraindicada en lactancia por paso significativo de fármaco y alto contenido de yodo (riesgo tiroideo/cardíaco en el lactante).",
    "capecitabine": "Contraindicada durante la lactancia materna.",
    "fluorouracil": "Contraindicado durante la lactancia materna.",
    "tamoxifen": "Evitar en lactancia (inhibe la producción de leche y pasa potencialmente al lactante).",
    "diazepam": "Pasa a la leche materna con vida media larga y puede acumular sedación en el lactante; consultar alternativas.",
    "ciprofloxacin": "Consultar con pediatra/médico; vigilar deposiciones del lactante y valorar alternativas compatibles si existen.",
    "levofloxacin": "Se suelen preferir otros antibióticos durante la lactancia; consultar alternativa.",
    "metronidazole": "Pasa a la leche materna; en cursos cortos consultar con el médico/pediatra sobre compatibilidad y vigilancia digestiva del bebé.",
    "atorvastatin": "Generalmente no recomendada durante la lactancia (consultar con tu médico si se puede posponer).",
    "simvastatin": "Generalmente evitada durante la lactancia.",
    "rosuvastatin": "Generalmente evitada durante la lactancia.",
    "apixaban": "Evitar en lactancia materna (los ACOD pasan a la leche y carecen de seguridad neonatal; guías ASH/ESC/LactMed recomiendan HBPM como enoxaparina o warfarina).",
    "rivaroxaban": "Evitar en lactancia materna (los ACOD pasan a la leche; guías ASH/ESC/LactMed recomiendan HBPM como enoxaparina o warfarina).",
    "dabigatran": "Evitar en lactancia materna (preferir HBPM como enoxaparina o warfarina).",
    "edoxaban": "Evitar en lactancia materna (preferir HBPM como enoxaparina o warfarina).",
    "methotrexate": "ESTRICTAMENTE CONTRAINDICADO durante la lactancia materna (pasa a la leche con riesgo citotóxico, mielosupresión y acumulación tisular en el lactante).",
    "lithium": "Alto riesgo en lactancia materna (excreción significativa en leche con riesgo de toxicidad tiroidea, renal y neurológica en el lactante; evitar o requerir vigilancia neonatal especializada estrecha).",
}

# Renal & Hepatic impairment alerts (optional profile context)
RENAL_ALERTS_ES: dict[str, dict[str, str]] = {
    "metformin": {
        "moderate_ckd": "Con función renal moderadamente reducida (TFG 30–45), suele requerirse ajuste de dosis máxima de metformina y control estrecho.",
        "severe_ckd": "Alerta renal prioritaria: metformina está contraindicada en insuficiencia renal grave (TFG <30 mL/min) por riesgo de acidosis láctica.",
    },
    "colchicine": {
        "moderate_ckd": "En deterioro renal moderado la colchicina se acumula fácilmente; reducir dosis y evitar estrictamente inhibidores CYP3A4/P-gp (como claritromicina).",
        "severe_ckd": "Alerta renal prioritaria: alto riesgo de toxicidad severa/fatal por colchicina (contraindicada junto a inhibidores CYP3A4/P-gp).",
    },
    "digoxin": {
        "moderate_ckd": "Eliminación principalmente renal: requiere dosis reducidas y control de niveles séricos.",
        "severe_ckd": "Alerta renal prioritaria: altísimo riesgo de intoxicación digitálica; requiere ajuste médico estricto.",
    },
    "apixaban": {
        "moderate_ckd": "Revisar criterios de reducción de dosis (edad, peso y creatinina) con tu médico.",
        "severe_ckd": "En insuficiencia renal grave aumenta el riesgo de sangrado; requiere evaluación hematológica/nefrológica.",
    },
    "rivaroxaban": {
        "moderate_ckd": "Requiere ajuste de dosis según función renal (TFG <50 mL/min).",
        "severe_ckd": "Alerta renal prioritaria: evitar rivaroxabán en insuficiencia renal muy grave (TFG <15–30 según indicación).",
    },
    "allopurinol": {
        "moderate_ckd": "En enfermedad renal crónica iniciar con dosis bajas (≤50–100 mg/día) y titular lento: la insuficiencia renal eleva el riesgo de reacciones cutáneas graves.",
        "severe_ckd": "Alerta renal prioritaria: el deterioro renal aumenta significativamente el riesgo de síndrome de hipersensibilidad al alopurinol.",
    },
    "ibuprofen": {
        "moderate_ckd": "Evitar AINEs en enfermedad renal crónica: pueden precipitar una caída brusca de la función renal.",
        "severe_ckd": "Alerta renal prioritaria: contraindicado evitar AINEs en insuficiencia renal grave.",
    },
    "naproxen": {
        "moderate_ckd": "Evitar AINEs en enfermedad renal moderada por riesgo de lesión renal aguda.",
        "severe_ckd": "Alerta renal prioritaria: evitar AINEs en enfermedad renal grave.",
    },
    "meloxicam": {
        "moderate_ckd": "Evitar AINEs en enfermedad renal moderada.",
        "severe_ckd": "Alerta renal prioritaria: evitar AINEs en enfermedad renal grave.",
    },
    "celecoxib": {
        "moderate_ckd": "Precaución/evitar en enfermedad renal crónica por riesgo de empeoramiento renal y retención de sodio.",
        "severe_ckd": "Alerta renal prioritaria: evitar en insuficiencia renal grave.",
    },
    "dexketoprofen": {
        "moderate_ckd": "Evitar o reducir estrictamente en deterioro renal.",
        "severe_ckd": "Alerta renal prioritaria: contraindicado en insuficiencia renal grave.",
    },
    "spironolactone": {
        "moderate_ckd": "Alto riesgo de potasio elevado (hiperkalemia); requiere monitoreo estrecho de electrolitos.",
        "severe_ckd": "Alerta renal prioritaria: contraindicada en insuficiencia renal grave por hiperkalemia potencialmente mortal.",
    },
    "levofloxacin": {
        "moderate_ckd": "Requiere ajuste de intervalo/dosis según depuración de creatinina.",
        "severe_ckd": "Requiere reducción obligatoria de dosis renal para evitar toxicidad neurológica y tendinosa.",
    },
    "ciprofloxacin": {
        "moderate_ckd": "Puede requerir reducción de dosis si TFG <30–50 mL/min.",
        "severe_ckd": "Requiere ajuste de dosis renal obligatorio.",
    },
    "clarithromycin": {
        "moderate_ckd": "En ERC moderada vigilar acumulación y prolongación QTc (en ERC grave TFG <30 mL/min reducir dosis al 50%).",
        "severe_ckd": "Requiere reducir la dosis de claritromicina en 50% por acumulación renal.",
    },
    "capecitabine": {
        "moderate_ckd": "Requiere reducción de dosis inicial al 75% en insuficiencia renal moderada.",
        "severe_ckd": "Alerta renal prioritaria: contraindicada en insuficiencia renal grave (TFG <30).",
    },
    "trimethoprim": {
        "moderate_ckd": "Eleva riesgo de hiperkalemia y falsa elevación de creatinina; ajustar dosis si TFG <30.",
        "severe_ckd": "Alto riesgo de hiperkalemia y toxicidad; evitar o ajustar estrictamente.",
    },
    "bismuth subcitrate": {
        "severe_ckd": "Evitar compuestos de bismuto en insuficiencia renal grave por riesgo de acumulación.",
    },
    "pregabalin": {
        "moderate_ckd": "Eliminación 100% renal: requiere reducción de dosis para evitar somnolencia y confusión.",
        "severe_ckd": "Alerta renal prioritaria: reducir fuertemente la dosis de pregabalina (riesgo alto de neurotoxicidad/sedación).",
    },
    "gabapentin": {
        "moderate_ckd": "Eliminación renal: ajustar dosis según TFG para evitar somnolencia excesiva.",
        "severe_ckd": "Alerta renal prioritaria: reducir dosis de gabapentina estrictamente según función renal.",
    },
    "nitrofurantoin": {
        "moderate_ckd": "Menor eficacia urinaria y mayor toxicidad si TFG <30–45 mL/min; confirmar alternativa con médico.",
        "severe_ckd": "Alerta renal prioritaria: contraindicada en insuficiencia renal grave (TFG <30 mL/min).",
    },
    "lithium": {
        "moderate_ckd": "Alto riesgo de acumulación tóxica de litio; requiere controles estrechos de litemia y función renal.",
        "severe_ckd": "Alerta renal prioritaria: evitar o monitorizar estrechamente por altísimo riesgo de intoxicación por litio.",
    },
    "methotrexate": {
        "moderate_ckd": "Aumenta el riesgo de toxicidad hematológica severa; revisar ajuste con especialista.",
        "severe_ckd": "Alerta renal prioritaria: contraindicado en insuficiencia renal grave por mielosupresión potencialmente mortal.",
    },
    "enalapril": {
        "moderate_ckd": "Controlar creatinina y potasio (K+) a las 1–2 semanas de inicio o ajuste; evitar AINEs y suplementos de potasio.",
        "severe_ckd": "Alerta renal prioritaria: alto riesgo de hiperkalemia y caída aguda de TFG si se suma deshidratación, AINEs o ahorradores/suplementos de potasio; ajustar dosis con nefrología.",
    },
    "ketoprofen": {
        "moderate_ckd": "Evitar AINEs en enfermedad renal moderada por riesgo de lesión renal aguda.",
        "severe_ckd": "Alerta renal prioritaria: evitar AINEs en insuficiencia renal grave.",
    },
}

HEPATIC_ALERTS_ES: dict[str, str] = {
    "acetaminophen": "En enfermedad hepática o consumo crónico de alcohol, limitar estrictamente la dosis máxima diaria (usualmente ≤2 g/día) bajo supervisión médica.",
    "warfarin": "La disfunción hepática reduce factores de coagulación y el aclaramiento de warfarina, elevando fuertemente el riesgo de sangrado.",
    "acenocoumarol": "En enfermedad hepática aumenta notablemente la sensibilidad al acenocumarol y la inestabilidad del INR.",
    "simvastatin": "Las estatinas están contraindicadas en enfermedad hepática activa o transaminasas persistentemente elevadas.",
    "atorvastatin": "Precaución/contraindicación en enfermedad hepática activa; vigilar enzimas hepáticas.",
    "voriconazole": "Requiere reducción del 50% de la dosis de mantenimiento en cirrosis leve-moderada (Child-Pugh A/B).",
    "diazepam": "Vida media muy prolongada en enfermedad hepática (riesgo de sedación prolongada y encefalopatía).",
    "colchicine": "En enfermedad hepática el aclaramiento cae drásticamente; contraindicada con inhibidores de CYP3A4/P-gp.",
    "omeprazole": "En cirrosis hepática ocurre 'fenoconversión por enfermedad' (menor actividad CYP2C19); suelen bastar dosis más bajas.",
    "metronidazole": "En insuficiencia hepática grave se acumula metronidazol; suele requerirse reducir dosis en 50%.",
    "clavulanic acid": "Raro riesgo de lesión hepática colestásica; vigilar ictericia u orina oscura si hay antecedente hepático.",
    "rifampin": "Riesgo de hepatotoxicidad; requiere vigilancia estrecha de transaminasas en enfermedad hepática.",
}

EXPOSURE_LABELS_ES: dict[str, str] = {
    "alcohol": "Consumo de alcohol",
    "grapefruit": "Pomelo / toronja",
    "st_johns_wort": "Hierba de San Juan (Hypericum)",
    "dairy_supplements": "Lácteos, calcio, hierro, Ensure® o antiácidos (Almax/Mylanta)",
    "sedative_herbs": "Infusiones relajantes (valeriana, tila, melisa/toronjil)",
    "bleeding_supplements": "Suplementos naturales (cúrcuma, ginkgo, ajo concentrado, omega-3)",
    "potassium_salt": "Sal baja en sodio con potasio (ej. Biosal)",
    "cbd": "CBD / Cannabidiol",
    "smoking": "Tabaco / fumar",
}

# (exposure, inn_en) -> (severity, title_es, patient_summary_es, clinical_detail_es, practical_advice_es)
EXPOSURE_RULES: dict[tuple[str, str], tuple[str, str, str, str, str]] = {
    ("alcohol", "metronidazole"): (
        "major",
        "CERO alcohol mientras tomas metronidazol (vómitos intensos, rubor y palpitaciones)",
        "Mezclar alcohol con metronidazol (incluido Pylera) puede provocar náuseas intensas, vómitos, rubor facial, dolor de cabeza y palpitaciones. NO suspendas tu antibiótico: simplemente evita el alcohol.",
        "Reacción aguda tipo disulfiram con etanol; evitar alcohol durante la terapia y al menos 48–72 h tras la última dosis.",
        "Sigue tu tratamiento antibiótico según indicación y evita por completo bebidas alcohólicas, cervezas y enjuagues/jarabes con alcohol hasta 3 días después de terminar.",
    ),
    ("alcohol", "warfarin"): (
        "moderate",
        "Descontrol del INR y mayor riesgo de sangrado con alcohol",
        "El alcohol puede alterar el efecto de la warfarina (subiendo el INR en consumos agudos) y aumentar el riesgo de sangrado gástrico.",
        "Consumo agudo inhibe CYP2C9 (↑INR); consumo crónico induce metabolismo (↓INR) y potencia lesión mucosa GI.",
        "Limita o evita el alcohol y comenta tu consumo habitual en tu control de anticoagulación.",
    ),
    ("alcohol", "acenocoumarol"): (
        "moderate",
        "Inestabilidad del INR con alcohol",
        "El alcohol puede desajustar el control del Sintrom y aumentar el riesgo de sangrados.",
        "Altera el metabolismo hepático de cumarínicos y potencia sangrado digestivo.",
        "Evita consumos excesivos de alcohol y mantén controles regulares de INR.",
    ),
    ("alcohol", "diazepam"): (
        "major",
        "Sedación peligrosa y depresión respiratoria con alcohol",
        "El alcohol potencia fuertemente la somnolencia del diazepam, elevando el riesgo de caídas, accidentes y respiración lenta.",
        "Sinergia depresora del SNC sobre receptores GABA-A.",
        "No mezcles benzodiazepinas con alcohol.",
    ),
    ("alcohol", "clonazepam"): (
        "major",
        "Sedación peligrosa con alcohol",
        "Combinar clonazepam con alcohol multiplica la somnolencia y el riesgo de depresión respiratoria y caídas.",
        "Depresión aditiva/sinérgica del SNC.",
        "Evita consumir alcohol mientras tomas clonazepam.",
    ),
    ("alcohol", "tramadol"): (
        "major",
        "Depresión del SNC y riesgo respiratorio con alcohol",
        "Mezclar tramadol con alcohol aumenta mucho la somnolencia, el mareo y el riesgo de dificultad respiratoria.",
        "Interacción farmacodinámica grave (depresión SNC y umbral convulsivo).",
        "Evita el alcohol por completo durante el uso de tramadol.",
    ),
    ("alcohol", "codeine"): (
        "major",
        "Riesgo de sedación grave y depresión respiratoria con alcohol",
        "El alcohol potencia el efecto sedante de la codeína y puede enlentecer peligrosamente la respiración.",
        "Depresión aditiva del SNC por opioide + etanol.",
        "No consumas alcohol mientras tomas codeína.",
    ),
    ("alcohol", "acetaminophen"): (
        "moderate",
        "Mayor exigencia hepática con paracetamol + alcohol",
        "El consumo habitual o alto de alcohol aumenta el riesgo de daño al hígado si se toman dosis altas de paracetamol.",
        "Inducción de CYP2E1 + depleción de glutatión aumentan formación del metabolito hepatotóxico NAPQI.",
        "No superes dosis bajas (≤2 g/día) y evita combinarlo con consumo elevado de alcohol.",
    ),
    ("grapefruit", "simvastatin"): (
        "major",
        "El pomelo multiplica peligrosamente los niveles de simvastatina",
        "El jugo de pomelo (toronja) bloquea la enzima intestinal CYP3A4 y eleva fuertemente la simvastatina, aumentando el riesgo de lesión muscular.",
        "Inhibición irreversible de CYP3A4 intestinal por furanocumarinas (↑AUC de simvastatina varias veces).",
        "Evita pomelo y jugo de pomelo mientras tomas simvastatina.",
    ),
    ("grapefruit", "atorvastatin"): (
        "moderate",
        "El pomelo puede elevar los niveles de atorvastatina",
        "Beber grandes cantidades de jugo de pomelo frena la eliminación de atorvastatina y puede favorecer dolores musculares.",
        "Inhibición de CYP3A4 intestinal aumenta exposición sistémica de atorvastatina.",
        "Evita el consumo regular o elevado de pomelo/toronja.",
    ),
    ("grapefruit", "amlodipine"): (
        "moderate",
        "Posible baja de presión arterial con pomelo",
        "El pomelo puede elevar ligeramente el nivel de amlodipino y causar mareo o presión demasiado baja en personas sensibles.",
        "Inhibición intestinal de CYP3A4 eleva biodisponibilidad de bloqueadores de canales de calcio.",
        "Evita grandes cantidades de pomelo y vigila mareos si lo consumes.",
    ),
    ("grapefruit", "colchicine"): (
        "major",
        "Aumento del riesgo de toxicidad por colchicina con pomelo",
        "El pomelo frena la eliminación intestinal de colchicina y puede provocar acumulación tóxica.",
        "Inhibición de CYP3A4 intestinal sobre sustrato de índice terapéutico estrecho.",
        "Evita el pomelo por completo mientras tomas colchicina.",
    ),
    ("grapefruit", "tacrolimus"): (
        "major",
        "Elevación de niveles de tacrolimus por pomelo",
        "El pomelo puede subir los niveles de tacrolimus en sangre y dañar el riñón.",
        "Inhibición potente de CYP3A4 intestinal eleva concentraciones valle de tacrolimus.",
        "Evita totalmente el pomelo y sus jugos.",
    ),
    ("grapefruit", "quetiapine"): (
        "moderate",
        "Mayor sedación por acumulación de quetiapina con pomelo",
        "El pomelo frena la enzima CYP3A4 que elimina la quetiapina, aumentando la somnolencia y el mareo.",
        "Inhibición intestinal de CYP3A4 sobre sustrato sensible.",
        "Evita jugo de pomelo durante el tratamiento.",
    ),
    ("st_johns_wort", "tacrolimus"): (
        "major",
        "Riesgo de rechazo por pérdida de efecto de tacrolimus",
        "La Hierba de San Juan acelera muchísimo la eliminación de tacrolimus, pudiendo dejar niveles insuficientes para proteger el trasplante.",
        "Inducción potente de CYP3A4 y P-gp por hiperforina.",
        "Evitar estrictamente la Hierba de San Juan.",
    ),
    ("st_johns_wort", "warfarin"): (
        "major",
        "Pérdida de efecto anticoagulante por Hierba de San Juan",
        "La Hierba de San Juan acelera la eliminación de warfarina, bajando el INR y aumentando el riesgo de coágulos.",
        "Inducción enzimática potente de CYP2C9/CYP3A4.",
        "No consumir Hierba de San Juan con anticoagulantes.",
    ),
    ("st_johns_wort", "apixaban"): (
        "major",
        "Pérdida de efecto de apixabán por Hierba de San Juan",
        "La Hierba de San Juan reduce los niveles de apixabán y disminuye su protección contra coágulos.",
        "Inducción dual potente de CYP3A4 y P-gp.",
        "Evitar Hierba de San Juan mientras tomas apixabán.",
    ),
    ("st_johns_wort", "rivaroxaban"): (
        "major",
        "Pérdida de efecto de rivaroxabán por Hierba de San Juan",
        "La Hierba de San Juan baja los niveles de rivaroxabán y reduce la protección anticoagulante.",
        "Inducción dual potente de CYP3A4 y P-gp.",
        "Evitar Hierba de San Juan mientras tomas rivaroxabán.",
    ),
    ("st_johns_wort", "sertraline"): (
        "major",
        "Riesgo de síndrome serotoninérgico con Hierba de San Juan",
        "Combinar Hierba de San Juan con sertralina suma exceso de serotonina (agitación, sudoración, temblor).",
        "Sinergia serotoninérgica clínicamente significativa.",
        "No combinar suplementos de Hierba de San Juan con antidepresivos.",
    ),
    ("st_johns_wort", "escitalopram"): (
        "major",
        "Riesgo de síndrome serotoninérgico con Hierba de San Juan",
        "No debe mezclarse Hierba de San Juan con escitalopram por riesgo de exceso de serotonina.",
        "Potenciación serotoninérgica + inducción CYP2C19.",
        "Evitar Hierba de San Juan junto a antidepresivos.",
    ),
    ("st_johns_wort", "fluoxetine"): (
        "major",
        "Riesgo de síndrome serotoninérgico con Hierba de San Juan",
        "Mezclar Hierba de San Juan con fluoxetina eleva el riesgo de síndrome serotoninérgico.",
        "Interacción PD serotoninérgica mayor.",
        "Evitar Hierba de San Juan.",
    ),
    ("st_johns_wort", "tramadol"): (
        "major",
        "Riesgo serotoninérgico y menor eficacia con Hierba de San Juan",
        "La Hierba de San Juan puede desencadenar exceso de serotonina junto a tramadol.",
        "Potenciación serotoninérgica + inducción CYP3A4.",
        "Evitar Hierba de San Juan mientras tomas tramadol.",
    ),
    ("st_johns_wort", "omeprazole"): (
        "moderate",
        "Menor efecto del omeprazol por Hierba de San Juan",
        "La Hierba de San Juan acelera la eliminación del omeprazol y puede disminuir su efecto en el estómago.",
        "Inducción potente de CYP2C19 y CYP3A4 (reduce AUC de omeprazol ~40–50%).",
        "Evitar Hierba de San Juan durante esquemas como erradicación de H. pylori.",
    ),
    ("dairy_supplements", "tetracycline"): (
        "major",
        "Lácteos, calcio o hierro bloquean la absorción de tetraciclina",
        "Tomar tetraciclina junto a leche, yogur o suplementos de calcio/hierro/magnesio impide que se absorba bien y puede hacer fallar el tratamiento.",
        "Quelación gastrointestinal con cationes divalentes/trivalentes (Ca²⁺, Mg²⁺, Fe²⁺, Al³⁺, Zn²⁺) reduce biodisponibilidad >50%.",
        "Separa la tetraciclina al menos 2 horas antes o después de lácteos, antiácidos y suplementos minerales.",
    ),
    ("dairy_supplements", "doxycycline"): (
        "moderate",
        "Calcio, hierro o magnesio reducen absorción de doxiciclina",
        "Los suplementos de hierro, calcio, magnesio o antiácidos disminuyen cuánto antibiótico absorbe el cuerpo.",
        "Quelación con cationes polivalentes en tracto GI.",
        "Separa doxiciclina al menos 2 horas de suplementos minerales o antiácidos.",
    ),
    ("dairy_supplements", "levofloxacin"): (
        "major",
        "Suplementos minerales/antiácidos bloquean absorción de levofloxacino",
        "El calcio, hierro, zinc, magnesio o antiácidos impiden que el levofloxacino se absorba bien, arriesgando fracaso del antibiótico.",
        "Quelación GI por cationes divalentes/trivalentes reduce absorción drásticamente.",
        "Separa levofloxacino al menos 2 horas antes o 2 horas después de calcio, hierro, multivitamínicos o antiácidos.",
    ),
    ("dairy_supplements", "ciprofloxacin"): (
        "major",
        "Lácteos solos y minerales bloquean absorción de ciprofloxacino",
        "Tomar ciprofloxacino con leche/yogur solos o suplementos de calcio/hierro puede reducir mucho su eficacia antibiótica.",
        "Quelación GI con Ca²⁺, Fe²⁺, Mg²⁺, Al³⁺, Zn²⁺.",
        "Separa al menos 2 horas antes o 4–6 horas después de suplementos minerales, antiácidos o lácteos solos.",
    ),
    ("dairy_supplements", "levothyroxine"): (
        "moderate",
        "Calcio o hierro reducen la absorción de levotiroxina",
        "Tomar suplementos de calcio o hierro cerca de la levotiroxina impide que la hormona tiroidea se absorba de forma pareja.",
        "Adsorción/quelación intestinal reduce biodisponibilidad de T4 y descontrola TSH.",
        "Toma levotiroxina en ayunas solo con agua y separa calcio/hierro por al menos 4 horas.",
    ),
    ("smoking", "warfarin"): (
        "moderate",
        "Cambios en el tabaquismo pueden alterar el INR",
        "El humo del tabaco acelera ciertas enzimas del hígado (CYP1A2); dejar de fumar o cambiar mucho el consumo puede elevar el INR.",
        "Hidrocarburos aromáticos policíclicos inducen CYP1A2 (metabolismo de R-warfarina).",
        "Si dejas de fumar o cambias tus hábitos, avisa a tu médico para controlar el INR.",
    ),
    ("dairy_supplements", "alendronate"): (
        "major",
        "Lácteos, calcio, Ensure® o antiácidos anulan la absorción de alendronato",
        "Tomar alendronato con leche, batidos nutricionales, calcio o antiácidos impide casi totalmente su absorción ósea.",
        "Quelación GI por cationes divalentes reduce biodisponibilidad del bifosfonato a casi cero.",
        "Dar alendronato en ayunas solo con agua simple y esperar al menos 30–60 min antes de cualquier bebida, comida o suplemento.",
    ),
    ("sedative_herbs", "diazepam"): (
        "moderate",
        "Mayor somnolencia y riesgo de caídas con infusiones sedantes",
        "Valeriana, tila o melisa potencian el sueño del diazepam, aumentando mareo o tropiezos nocturnos.",
        "Sinergia depresora del SNC (vía GABAérgica).",
        "Evita sumar infusiones o cápsulas sedantes junto a benzodiazepinas, especialmente en mayores de 65 años.",
    ),
    ("sedative_herbs", "clonazepam"): (
        "moderate",
        "Mayor somnolencia con infusiones sedantes",
        "Valeriana, tila o melisa pueden aumentar la somnolencia diurna y el riesgo de caídas con clonazepam.",
        "Sinergia depresora del SNC.",
        "Comentar su uso habitual con el médico o farmacéutico y vigilar mareo matutino.",
    ),
    ("sedative_herbs", "lorazepam"): (
        "moderate",
        "Sedación aumentada con infusiones relajantes",
        "Combinar Orfidal/lorazepam con valeriana o melisa potencia la somnolencia y el riesgo de caídas.",
        "Depresión aditiva del SNC.",
        "Evitar cápsulas de valeriana/melisa junto a lorazepam.",
    ),
    ("sedative_herbs", "tramadol"): (
        "moderate",
        "Mayor mareo y sueño con infusiones sedantes",
        "Las infusiones relajantes concentradas pueden aumentar el mareo y sueño del tramadol.",
        "Depresión aditiva del SNC.",
        "Vigilar somnolencia y evitar conducir si se combinan.",
    ),
    ("bleeding_supplements", "warfarin"): (
        "moderate",
        "Mayor riesgo de moretones o sangrado con suplementos naturales",
        "Cápsulas concentradas de cúrcuma, ginkgo, ajo o dosis altas de omega-3 pueden potenciar el efecto anticoagulante de warfarina.",
        "Efecto antiplaquetario aditivo y posible modulación CYP2C9 (cúrcuma/ginkgo).",
        "Informar siempre al equipo de anticoagulación antes de iniciar o suspender suplementos herbolarios.",
    ),
    ("bleeding_supplements", "acenocoumarol"): (
        "moderate",
        "Desajuste de INR o sangrado con suplementos naturales (Sintrom)",
        "Suplementos de cúrcuma, ginkgo, ajo concentrado o manzanilla fuerte pueden potenciar al Sintrom.",
        "Sinergia antihemostática y variabilidad de INR.",
        "Evitar suplementos en cápsulas sin avisar a tu unidad de anticoagulación.",
    ),
    ("bleeding_supplements", "apixaban"): (
        "moderate",
        "Mayor facilidad de sangrado con suplementos antiplaquetarios",
        "Ginkgo, ajo concentrado o cúrcuma en dosis altas pueden aumentar moretones o sangrados junto a apixabán.",
        "Sinergia antiplaquetaria / anticoagulante.",
        "Consultar al farmacéutico o médico antes de tomar suplementos herbolarios concentrados.",
    ),
    ("bleeding_supplements", "clopidogrel"): (
        "moderate",
        "Mayor facilidad para moretones/sangrado con ginkgo, ajo o cúrcuma",
        "Estos suplementos también fluidifican las plaquetas y suman riesgo de sangrado con clopidogrel.",
        "Efecto antiagregante aditivo.",
        "Evitar cápsulas concentradas de ginkgo/ajo sin confirmar con tu médico.",
    ),
    ("potassium_salt", "enalapril"): (
        "major",
        "Riesgo de potasio peligrosamente alto con sal baja en sodio (Biosal)",
        "Muchos sustitutos de sal reemplazan el sodio por cloruro de potasio; junto a enalapril pueden subir peligrosamente el potasio en sangre.",
        "Retención renal de potasio por IECA + carga exógena de KCl (riesgo de arritmia hiperkalémica).",
        "Evitar sustitutos de sal a base de potasio salvo indicación explícita y controles de laboratorio.",
    ),
    ("potassium_salt", "losartan"): (
        "major",
        "Riesgo de potasio alto con sustitutos de sal (Biosal)",
        "Los sustitutos de sal con potasio sumados a losartán pueden elevar el potasio en sangre (especialmente si hay riñón delicado).",
        "Retención de potasio por ARA-II + aporte exógeno de K+.",
        "Revisar la etiqueta de la sal dietética y evitar sales de potasio sin autorización médica.",
    ),
    ("potassium_salt", "spironolactone"): (
        "major",
        "Alerta de potasio muy alto: espironolactona + sal de potasio",
        "Espironolactona ya retiene potasio; sumar sustitutos de sal con potasio puede provocar hiperkalemia grave.",
        "Contraindicación relativa/alta de carga de K+ con ahorradores de potasio.",
        "Suspender sustitutos de sal con potasio y consultar al médico o farmacéutico.",
    ),
    ("cbd", "clopidogrel"): (
        "major",
        "CBD puede bloquear la activación de clopidogrel (CYP2C19)",
        "El cannabidiol (CBD) inhibe fuertemente la enzima CYP2C19 que necesita el clopidogrel para proteger tu corazón.",
        "Inhibición potente de CYP2C19 por CBD reduce formación del metabolito activo de clopidogrel.",
        "Comentar siempre el uso de aceites o gotas de CBD con tu cardiólogo o farmacéutico.",
    ),
    ("cbd", "warfarin"): (
        "major",
        "CBD puede elevar el INR y el riesgo de sangrado",
        "El CBD frena la enzima CYP2C9 que elimina la warfarina, pudiendo elevar el INR en pocos días.",
        "Inhibición de CYP2C9 por CBD con reportes clínicos de elevación marcada de INR.",
        "Avisar al equipo de anticoagulación para controlar INR si se inicia o modifica CBD.",
    ),
    ("cbd", "acenocoumarol"): (
        "major",
        "CBD puede elevar el INR del Sintrom",
        "El CBD frena la eliminación del acenocumarol (CYP2C9), aumentando el riesgo de sangrado.",
        "Inhibición de CYP2C9 por CBD.",
        "Controlar INR estrechamente y avisar al equipo de anticoagulación.",
    ),
    ("cbd", "tacrolimus"): (
        "major",
        "CBD eleva peligrosamente los niveles de tacrolimus",
        "El CBD bloquea CYP3A4/P-gp y puede disparar los niveles de tacrolimus en sangre, dañando el riñón.",
        "Inhibición potente de CYP3A4 y P-gp por cannabidiol.",
        "No usar productos con CBD sin autorización y monitoreo estricto del equipo de trasplante.",
    ),
    ("cbd", "escitalopram"): (
        "moderate",
        "CBD puede aumentar niveles de escitalopram (CYP2C19)",
        "El CBD frena la eliminación de escitalopram, pudiendo aumentar somnolencia o efectos adversos.",
        "Inhibición de CYP2C19 por CBD.",
        "Comentar su uso habitual con tu médico o farmacéutico.",
    ),
    ("alcohol", "lorazepam"): (
        "major",
        "Sedación grave y depresión respiratoria con alcohol",
        "Combinar lorazepam (Orfidal) con alcohol multiplica la somnolencia, el riesgo de caídas y la dificultad respiratoria.",
        "Sinergia depresora del SNC (GABA-A).",
        "Evitar alcohol mientras tomas lorazepam.",
    ),
    ("alcohol", "alprazolam"): (
        "major",
        "Sedación peligrosa y caídas con alcohol",
        "El alcohol potencia fuertemente al alprazolam, aumentando confusión, caídas y riesgo respiratorio.",
        "Sinergia depresora del SNC.",
        "Evitar alcohol completamente.",
    ),
    ("alcohol", "zolpidem"): (
        "major",
        "Sedación intensa y riesgo de conductas dormido con alcohol",
        "Mezclar alcohol con zolpidem aumenta fuertemente las caídas, confusión nocturna y depresión respiratoria.",
        "Sinergia GABA-A depresora del SNC.",
        "No combinar zolpidem con alcohol.",
    ),
    ("alcohol", "pregabalin"): (
        "moderate",
        "Mayor mareo y somnolencia con alcohol",
        "El alcohol aumenta el mareo, la falta de reflejos y el riesgo de caídas mientras tomas pregabalina.",
        "Depresión aditiva del SNC.",
        "Evitar o limitar el alcohol.",
    ),
    ("potassium_salt", "valsartan"): (
        "major",
        "Riesgo de potasio alto con sustitutos de sal (Biosal)",
        "Los sustitutos de sal con potasio sumados a valsartán pueden subir el potasio en sangre.",
        "Retención renal de potasio por ARA-II + carga de KCl.",
        "Evitar sales bajas en sodio con potasio sin autorización médica.",
    ),
    ("st_johns_wort", "oral contraceptive"): (
        "major",
        "Fallo anticonceptivo por Hierba de San Juan",
        "La Hierba de San Juan acelera la eliminación de las pastillas anticonceptivas y puede provocar embarazo no planificado.",
        "Inducción potente CYP3A4 sobre etinilestradiol/progestina.",
        "Evitar Hierba de San Juan o usar método de barrera adicional y consultar.",
    ),
    ("dairy_supplements", "gabapentin"): (
        "moderate",
        "Antiácidos (Almax/Mylanta) reducen la absorción de gabapentina",
        "Los antiácidos con aluminio o magnesio disminuyen cuánta gabapentina pasa a la sangre.",
        "Reducción de biodisponibilidad (~20%) por antiácidos con Al/Mg.",
        "Separar gabapentina al menos 2 horas después de antiácidos.",
    ),
    ("smoking", "oral contraceptive"): (
        "major",
        "Riesgo aumentado de trombosis venosa y eventos cardiovasculares al fumar con anticonceptivos",
        "Fumar mientras tomas anticonceptivos con estrógenos multiplica el riesgo de coágulos en piernas, pulmón o arterias (riesgo especialmente elevado a partir de los 35 años).",
        "Sinergia protrombótica entre etinilestradiol y tabaquismo (criterio OMS categoría 3–4 en ≥35 años).",
        "Conversar con ginecología opciones sin estrógenos (solo progestina o DIU) y apoyo para dejar de fumar.",
    ),
    ("cbd", "sertraline"): (
        "moderate",
        "CBD puede elevar niveles de sertralina (inhibición CYP2C19)",
        "El cannabidiol (CBD) frena la enzima CYP2C19 que elimina la sertralina, aumentando somnolencia, náuseas o mareo.",
        "Inhibición potente de CYP2C19 por CBD incrementa exposición a sertralina.",
        "Informar a tu médico antes de combinar gotas/aceites de CBD con sertralina y vigilar somnolencia o inquietud.",
    ),
    ("cbd", "clonazepam"): (
        "major",
        "CBD potencia fuertemente la sedación del clonazepam (CYP3A4 + SNC)",
        "El CBD frena la eliminación del clonazepam y suma efecto sedante, elevando el riesgo de somnolencia intensa, mareos y caídas.",
        "Inhibición CYP3A4/CYP2C19 por CBD + sinergia depresora del SNC.",
        "Evitar combinar CBD con benzodiacepinas sin supervisión médica directa.",
    ),
    ("cbd", "diazepam"): (
        "major",
        "CBD acumula diazepam y potencia la sedación (CYP2C19/CYP3A4)",
        "El CBD frena las enzimas que eliminan el diazepam y multiplica la somnolencia al día siguiente.",
        "Inhibición CYP2C19/CYP3A4 por CBD + depresión aditiva del SNC.",
        "Evitar combinar CBD con diazepam sin supervisión médica.",
    ),
    ("cbd", "alprazolam"): (
        "major",
        "CBD aumenta niveles y sedación de alprazolam (CYP3A4)",
        "El CBD frena la eliminación de alprazolam, aumentando somnolencia, confusión y riesgo de caídas.",
        "Inhibición CYP3A4 por CBD + depresión aditiva del SNC.",
        "Evitar combinar CBD con alprazolam sin evaluación médica.",
    ),
    ("st_johns_wort", "clonazepam"): (
        "major",
        "Hierba de San Juan puede reducir el efecto de clonazepam (inducción CYP3A4)",
        "La Hierba de San Juan acelera la eliminación de clonazepam en el hígado, pudiendo disminuir su efecto o desestabilizar la ansiedad.",
        "Inducción potente de CYP3A4 por hiperforina reduce exposición plasmática de clonazepam.",
        "Evitar suplementos con Hierba de San Juan mientras tomas clonazepam.",
    ),
    ("st_johns_wort", "diazepam"): (
        "moderate",
        "Hierba de San Juan puede disminuir el efecto de diazepam",
        "La Hierba de San Juan acelera las enzimas hepáticas que eliminan el diazepam.",
        "Inducción CYP3A4/CYP2C19 por hiperforina.",
        "Evitar combinar Hierba de San Juan con diazepam.",
    ),
    ("alcohol", "allopurinol"): (
        "moderate",
        "El alcohol (especialmente cerveza y destilados) eleva el ácido úrico y dispara brotes de gota",
        "Aunque no choca químicamente en el hígado con alopurinol, el alcohol reduce la eliminación de ácido úrico (y la cerveza aporta purinas), contrarrestando el tratamiento y desencadenando crisis de gota.",
        "El etanol aumenta lactato/ácido úrico sérico y las bebidas malteadas añaden purinas.",
        "Evitar cerveza y licores especialmente durante brotes o al iniciar alopurinol; priorizar agua abundante.",
    ),
    ("alcohol", "colchicine"): (
        "moderate",
        "Alcohol + colchicina aumenta irritación digestiva y puede empeorar la gota",
        "El alcohol irrita el estómago e intestino (pudiendo confundir o agravar diarrea por colchicina) y sube el ácido úrico.",
        "Toxicidad mucosa GI sumada + hiperuricemia inducida por etanol.",
        "Evitar alcohol mientras tomas colchicina o durante un brote de gota.",
    ),
    ("alcohol", "naproxen"): (
        "moderate",
        "Alcohol + naproxeno eleva el riesgo de gastritis y sangrado digestivo",
        "Combinar bebidas alcohólicas con naproxeno irrita doblemente la mucosa del estómago.",
        "Lesión mucosa gástrica aditiva (AINE + etanol).",
        "Evitar o limitar al máximo el alcohol mientras uses naproxeno.",
    ),
    ("alcohol", "atorvastatin"): (
        "moderate",
        "Consumo frecuente o alto de alcohol suma carga hepática con atorvastatina",
        "Un consumo excesivo de alcohol junto a estatinas eleva el riesgo de inflamación hepática (transaminasas) y debilidad muscular.",
        "Riesgo hepatotóxico aditivo ante consumo excesivo/crónico de etanol.",
        "Mantener consumo moderado o evitar excesos de alcohol.",
    ),
    ("alcohol", "sildenafil"): (
        "moderate",
        "Alcohol + sildenafilo potencia bajadas de presión y mareos",
        "El alcohol también dilata los vasos sanguíneos; junto a sildenafilo aumenta el riesgo de mareo al levantarse, palpitaciones y menor eficacia.",
        "Vasodilatación aditiva (hipotensión ortostática).",
        "Evitar o limitar a muy poca cantidad si un médico confirmó que puedes usar sildenafilo.",
    ),
    ("alcohol", "tadalafil"): (
        "moderate",
        "Alcohol + tadalafilo potencia mareos e hipotensión",
        "Beber alcohol en exceso junto a tadalafilo aumenta el riesgo de bajada brusca de presión, dolor de cabeza y mareo al ponerse de pie.",
        "Vasodilatación aditiva (especialmente con ≥5 unidades de alcohol).",
        "Evitar excesos de alcohol durante las 36–48 h de efecto del tadalafilo.",
    ),
    ("alcohol", "insulin"): (
        "major",
        "Alcohol en ayunas con insulina puede causar hipoglucemia grave y tardía",
        "El alcohol frena la liberación de glucosa desde el hígado durante horas, pudiendo provocar bajadas severas de azúcar (incluso de madrugada) que además se confunden con embriaguez.",
        "Inhibición de gluconeogénesis hepática por etanol sumada a insulina exógena.",
        "Nunca beber alcohol con el estómago vacío; controlar glucemia antes de dormir y avisar a acompañantes.",
    ),
    ("alcohol", "glimepiride"): (
        "major",
        "Alcohol + glimepirida eleva el riesgo de bajadas bruscas de azúcar",
        "Combinar alcohol (especialmente sin comida) con glimepirida puede desencadenar hipoglucemia prolongada.",
        "Inhibición de gluconeogénesis hepática + secretagogo de insulina.",
        "Evitar alcohol en ayunas y nunca saltarse comidas.",
    ),
    ("alcohol", "morphine"): (
        "major",
        "PELIGRO: Alcohol + morfina puede causar sedación extrema y depresión respiratoria",
        "Mezclar morfina con alcohol potencia peligrosamente la sedación y puede enlentecer la respiración hasta niveles de urgencia.",
        "Depresión sinérgica del centro respiratorio (opioide + etanol).",
        "Evitar completamente el alcohol mientras uses morfina.",
    ),
    ("alcohol", "oxycodone"): (
        "major",
        "PELIGRO: Alcohol + oxicodona eleva riesgo de depresión respiratoria",
        "El alcohol multiplica la sedación de la oxicodona y puede acelerar la liberación de comprimidos prolongados (dose-dumping).",
        "Sinergia depresora del SNC + riesgo de liberación rápida en formas retard.",
        "No consumir alcohol bajo ningún concepto con oxicodona.",
    ),
    ("alcohol", "fentanyl"): (
        "major",
        "PELIGRO VITAL: Alcohol + fentanilo puede provocar parada respiratoria",
        "Combinar fentanilo con bebidas alcohólicas conlleva riesgo extremo de sedación profunda y depresión respiratoria.",
        "Depresión respiratoria sinérgica grave (FDA Boxed Warning).",
        "Cero alcohol mientras lleves parche o uses fentanilo.",
    ),
    ("alcohol", "tapentadol"): (
        "major",
        "Alcohol + tapentadol multiplica sedación y riesgo respiratorio",
        "Mezclar tapentadol con alcohol aumenta mareo, somnolencia extrema y riesgo de depresión respiratoria.",
        "Sinergia depresora del SNC.",
        "Evitar el alcohol por completo durante el tratamiento con tapentadol.",
    ),
    ("grapefruit", "diltiazem"): (
        "moderate",
        "Jugo de pomelo puede elevar los niveles de diltiazem",
        "El pomelo frena parcialmente la enzima CYP3A4 intestinal y puede potenciar bajadas de presión o pulso lento con diltiazem.",
        "Inhibición CYP3A4 intestinal por furanocumarinas.",
        "Evitar grandes cantidades de jugo de pomelo/toronja.",
    ),
    ("grapefruit", "verapamil"): (
        "moderate",
        "Jugo de pomelo puede elevar niveles de verapamilo",
        "El pomelo puede aumentar la concentración de verapamilo y causar mareos, hipotensión o bradicardia.",
        "Inhibición CYP3A4 intestinal.",
        "Evitar jugo de pomelo/toronja de forma habitual.",
    ),
    ("grapefruit", "ivabradine"): (
        "major",
        "Jugo de pomelo duplica los niveles de ivabradina (riesgo de pulso muy lento)",
        "El pomelo frena el metabolismo de ivabradina y puede provocar bradicardia excesiva o destellos visuales intensos.",
        "Inhibición CYP3A4 duplica AUC de ivabradina (EMA/AEMPS Procoralan SmPC).",
        "Evitar jugo de pomelo/toronja durante todo el tratamiento con ivabradina.",
    ),
    ("grapefruit", "cyclosporine"): (
        "major",
        "Jugo de pomelo eleva niveles tóxicos de ciclosporina",
        "El pomelo bloquea el metabolismo intestinal de la ciclosporina, aumentando riesgo de daño renal y subida de presión.",
        "Inhibición CYP3A4/P-gp intestinal eleva impredeciblemente niveles de ciclosporina.",
        "Evitar estrictamente pomelo/toronja.",
    ),
    ("grapefruit", "eplerenone"): (
        "moderate",
        "Jugo de pomelo puede elevar niveles de eplerenona y el potasio",
        "El pomelo aumenta la exposición a eplerenona vía CYP3A4, favoreciendo subida de potasio.",
        "Inhibición CYP3A4 intestinal.",
        "Evitar jugo de pomelo/toronja.",
    ),
}


def _apply_v105_cyp_expansion() -> None:
    from app.data.vademecum_expansion_v105 import (
        EXTRA_EXPOSURE_RULES_V105,
        EXTRA_GERIATRIC_ALERTS_V105,
        EXTRA_HEPATIC_ALERTS_V105,
        EXTRA_LACTATION_ALERTS_V105,
        EXTRA_PD_RISK_TAGS_V105,
        EXTRA_PEDIATRIC_ALERTS_V105,
        EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V105,
        EXTRA_PREGNANCY_ALERTS_V105,
        EXTRA_RENAL_ALERTS_V105,
        build_extra_enzyme_roles_v105,
    )

    ENZYME_ROLES_BY_DRUG.update(build_extra_enzyme_roles_v105(EnzymeRoleSpec, SLCO1B1_CANONICAL))
    PD_RISK_TAGS.update(EXTRA_PD_RISK_TAGS_V105)
    GERIATRIC_ALERTS_ES.update(EXTRA_GERIATRIC_ALERTS_V105)
    PEDIATRIC_ALERTS_ES.update(EXTRA_PEDIATRIC_ALERTS_V105)
    PREGNANCY_ALERTS_ES.update(EXTRA_PREGNANCY_ALERTS_V105)
    PREGNANCY_ADJUSTMENT_NOTES_ES.update(EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V105)
    LACTATION_ALERTS_ES.update(EXTRA_LACTATION_ALERTS_V105)
    RENAL_ALERTS_ES.update(EXTRA_RENAL_ALERTS_V105)
    HEPATIC_ALERTS_ES.update(EXTRA_HEPATIC_ALERTS_V105)
    EXPOSURE_RULES.update(EXTRA_EXPOSURE_RULES_V105)


def _apply_v110_cyp_expansion() -> None:
    from app.data.vademecum_expansion_v110 import (
        EXTRA_EXPOSURE_RULES_V110,
        EXTRA_GERIATRIC_ALERTS_V110,
        EXTRA_HEPATIC_ALERTS_V110,
        EXTRA_LACTATION_ALERTS_V110,
        EXTRA_PD_RISK_TAGS_V110,
        EXTRA_PEDIATRIC_ALERTS_V110,
        EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V110,
        EXTRA_PREGNANCY_ALERTS_V110,
        EXTRA_RENAL_ALERTS_V110,
        build_extra_enzyme_roles_v110,
    )

    ENZYME_ROLES_BY_DRUG.update(build_extra_enzyme_roles_v110(EnzymeRoleSpec, SLCO1B1_CANONICAL))
    PD_RISK_TAGS.update(EXTRA_PD_RISK_TAGS_V110)
    GERIATRIC_ALERTS_ES.update(EXTRA_GERIATRIC_ALERTS_V110)
    PEDIATRIC_ALERTS_ES.update(EXTRA_PEDIATRIC_ALERTS_V110)
    PREGNANCY_ALERTS_ES.update(EXTRA_PREGNANCY_ALERTS_V110)
    PREGNANCY_ADJUSTMENT_NOTES_ES.update(EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V110)
    LACTATION_ALERTS_ES.update(EXTRA_LACTATION_ALERTS_V110)
    RENAL_ALERTS_ES.update(EXTRA_RENAL_ALERTS_V110)
    HEPATIC_ALERTS_ES.update(EXTRA_HEPATIC_ALERTS_V110)
    EXPOSURE_RULES.update(EXTRA_EXPOSURE_RULES_V110)


def _apply_v120_cyp_expansion() -> None:
    from app.data.vademecum_expansion_v120 import (
        EXTRA_EXPOSURE_RULES_V120,
        EXTRA_GERIATRIC_ALERTS_V120,
        EXTRA_HEPATIC_ALERTS_V120,
        EXTRA_LACTATION_ALERTS_V120,
        EXTRA_PD_RISK_TAGS_V120,
        EXTRA_PEDIATRIC_ALERTS_V120,
        EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V120,
        EXTRA_PREGNANCY_ALERTS_V120,
        EXTRA_RENAL_ALERTS_V120,
        build_extra_enzyme_roles_v120,
    )

    ENZYME_ROLES_BY_DRUG.update(build_extra_enzyme_roles_v120(EnzymeRoleSpec, SLCO1B1_CANONICAL))
    PD_RISK_TAGS.update(EXTRA_PD_RISK_TAGS_V120)
    GERIATRIC_ALERTS_ES.update(EXTRA_GERIATRIC_ALERTS_V120)
    PEDIATRIC_ALERTS_ES.update(EXTRA_PEDIATRIC_ALERTS_V120)
    PREGNANCY_ALERTS_ES.update(EXTRA_PREGNANCY_ALERTS_V120)
    PREGNANCY_ADJUSTMENT_NOTES_ES.update(EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V120)
    LACTATION_ALERTS_ES.update(EXTRA_LACTATION_ALERTS_V120)
    RENAL_ALERTS_ES.update(EXTRA_RENAL_ALERTS_V120)
    HEPATIC_ALERTS_ES.update(EXTRA_HEPATIC_ALERTS_V120)
    EXPOSURE_RULES.update(EXTRA_EXPOSURE_RULES_V120)


def _apply_v260_youth_expansion() -> None:
    from app.data.pack_v260_youth_and_syrups import (
        EXTRA_EXPOSURE_LABELS_V260,
        EXTRA_EXPOSURE_RULES_V260,
    )

    EXPOSURE_LABELS_ES.update(EXTRA_EXPOSURE_LABELS_V260)
    EXPOSURE_RULES.update(EXTRA_EXPOSURE_RULES_V260)


def _apply_v290_cyp_expansion() -> None:
    from app.data.pack_v290_catalog_expansion import (
        EXTRA_EXPOSURE_RULES_V290,
        EXTRA_GERIATRIC_ALERTS_V290,
        EXTRA_HEPATIC_ALERTS_V290,
        EXTRA_LACTATION_ALERTS_V290,
        EXTRA_PD_RISK_TAGS_V290,
        EXTRA_PEDIATRIC_ALERTS_V290,
        EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V290,
        EXTRA_PREGNANCY_ALERTS_V290,
        EXTRA_RENAL_ALERTS_V290,
        build_extra_enzyme_roles_v290,
    )

    ENZYME_ROLES_BY_DRUG.update(build_extra_enzyme_roles_v290(EnzymeRoleSpec, SLCO1B1_CANONICAL))
    PD_RISK_TAGS.update(EXTRA_PD_RISK_TAGS_V290)
    GERIATRIC_ALERTS_ES.update(EXTRA_GERIATRIC_ALERTS_V290)
    PEDIATRIC_ALERTS_ES.update(EXTRA_PEDIATRIC_ALERTS_V290)
    PREGNANCY_ALERTS_ES.update(EXTRA_PREGNANCY_ALERTS_V290)
    PREGNANCY_ADJUSTMENT_NOTES_ES.update(EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V290)
    LACTATION_ALERTS_ES.update(EXTRA_LACTATION_ALERTS_V290)
    RENAL_ALERTS_ES.update(EXTRA_RENAL_ALERTS_V290)
    HEPATIC_ALERTS_ES.update(EXTRA_HEPATIC_ALERTS_V290)
    EXPOSURE_RULES.update(EXTRA_EXPOSURE_RULES_V290)


def _apply_v2100_cyp_expansion() -> None:
    from app.data.pack_v2100_catalog_expansion import (
        EXTRA_EXPOSURE_RULES_V2100,
        EXTRA_GERIATRIC_ALERTS_V2100,
        EXTRA_HEPATIC_ALERTS_V2100,
        EXTRA_LACTATION_ALERTS_V2100,
        EXTRA_PD_RISK_TAGS_V2100,
        EXTRA_PEDIATRIC_ALERTS_V2100,
        EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V2100,
        EXTRA_PREGNANCY_ALERTS_V2100,
        EXTRA_RENAL_ALERTS_V2100,
        build_extra_enzyme_roles_v2100,
    )

    ENZYME_ROLES_BY_DRUG.update(build_extra_enzyme_roles_v2100(EnzymeRoleSpec, SLCO1B1_CANONICAL))
    PD_RISK_TAGS.update(EXTRA_PD_RISK_TAGS_V2100)
    GERIATRIC_ALERTS_ES.update(EXTRA_GERIATRIC_ALERTS_V2100)
    PEDIATRIC_ALERTS_ES.update(EXTRA_PEDIATRIC_ALERTS_V2100)
    PREGNANCY_ALERTS_ES.update(EXTRA_PREGNANCY_ALERTS_V2100)
    PREGNANCY_ADJUSTMENT_NOTES_ES.update(EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V2100)
    LACTATION_ALERTS_ES.update(EXTRA_LACTATION_ALERTS_V2100)
    RENAL_ALERTS_ES.update(EXTRA_RENAL_ALERTS_V2100)
    HEPATIC_ALERTS_ES.update(EXTRA_HEPATIC_ALERTS_V2100)
    EXPOSURE_RULES.update(EXTRA_EXPOSURE_RULES_V2100)


def _apply_v2110_cyp_expansion() -> None:
    from app.data.pack_v2110_catalog_expansion import (
        EXTRA_EXPOSURE_RULES_V2110,
        EXTRA_GERIATRIC_ALERTS_V2110,
        EXTRA_HEPATIC_ALERTS_V2110,
        EXTRA_LACTATION_ALERTS_V2110,
        EXTRA_PD_RISK_TAGS_V2110,
        EXTRA_PEDIATRIC_ALERTS_V2110,
        EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V2110,
        EXTRA_PREGNANCY_ALERTS_V2110,
        EXTRA_RENAL_ALERTS_V2110,
        build_extra_enzyme_roles_v2110,
    )

    ENZYME_ROLES_BY_DRUG.update(build_extra_enzyme_roles_v2110(EnzymeRoleSpec, SLCO1B1_CANONICAL))
    PD_RISK_TAGS.update(EXTRA_PD_RISK_TAGS_V2110)
    GERIATRIC_ALERTS_ES.update(EXTRA_GERIATRIC_ALERTS_V2110)
    PEDIATRIC_ALERTS_ES.update(EXTRA_PEDIATRIC_ALERTS_V2110)
    PREGNANCY_ALERTS_ES.update(EXTRA_PREGNANCY_ALERTS_V2110)
    PREGNANCY_ADJUSTMENT_NOTES_ES.update(EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V2110)
    LACTATION_ALERTS_ES.update(EXTRA_LACTATION_ALERTS_V2110)
    RENAL_ALERTS_ES.update(EXTRA_RENAL_ALERTS_V2110)
    HEPATIC_ALERTS_ES.update(EXTRA_HEPATIC_ALERTS_V2110)
    EXPOSURE_RULES.update(EXTRA_EXPOSURE_RULES_V2110)


def _apply_registered_waves_cyp() -> None:
    from app.data.wave_registry import apply_waves_to_cyp

    apply_waves_to_cyp(
        ENZYME_ROLES_BY_DRUG,
        PD_RISK_TAGS,
        GERIATRIC_ALERTS_ES,
        PEDIATRIC_ALERTS_ES,
        PREGNANCY_ALERTS_ES,
        PREGNANCY_ADJUSTMENT_NOTES_ES,
        LACTATION_ALERTS_ES,
        RENAL_ALERTS_ES,
        HEPATIC_ALERTS_ES,
        EXPOSURE_RULES,
        EnzymeRoleSpec,
        SLCO1B1_CANONICAL,
    )


_apply_v105_cyp_expansion()
_apply_v110_cyp_expansion()
_apply_v120_cyp_expansion()
_apply_v260_youth_expansion()
_apply_v290_cyp_expansion()
_apply_v2100_cyp_expansion()
_apply_v2110_cyp_expansion()
_apply_registered_waves_cyp()

# Fase G0 (v2.17.0) PK/PD feedback backfill: prasugrel prodrug activation & bleeding risk tag
if "prasugrel" not in ENZYME_ROLES_BY_DRUG:
    ENZYME_ROLES_BY_DRUG["prasugrel"] = [
        EnzymeRoleSpec(
            "CYP3A4",
            "substrate",
            "major",
            is_prodrug_activation=True,
            note_es="Activación metabólica vía CYP3A4 y CYP2B6 (menor dependencia de CYP2C19 que clopidogrel).",
        ),
        EnzymeRoleSpec(
            "CYP2B6",
            "substrate",
            "major",
            is_prodrug_activation=True,
            note_es="Vía secundaria de activación a metabolito activo antiagregante.",
        ),
    ]
PD_RISK_TAGS.setdefault("prasugrel", set()).add("bleeding_risk")
PD_RISK_TAGS.setdefault("ticagrelor", set()).add("bleeding_risk")
PD_RISK_TAGS.setdefault("edoxaban", set()).add("bleeding_risk")
PD_RISK_TAGS.setdefault("fondaparinux", set()).add("bleeding_risk")


def _append_role_if_missing(inn: str, spec: EnzymeRoleSpec) -> None:
    roles = ENZYME_ROLES_BY_DRUG.setdefault(inn, [])
    if not any(r.enzyme == spec.enzyme and r.role == spec.role for r in roles):
        roles.append(spec)


def _apply_v2210_pgx_phenoconversion_backfill() -> None:
    """Ensure Layer 2 phenoconversion covers CYP3A5 (tacrolimus), ABCG2 (rosuvastatin), SLCO1B1 & UGT1A1."""
    for inh_inn, strength in (
        ("ritonavir", "strong"),
        ("nirmatrelvir/ritonavir", "strong"),
        ("itraconazole", "strong"),
        ("voriconazole", "strong"),
        ("clarithromycin", "strong"),
        ("fluconazole", "moderate"),
    ):
        _append_role_if_missing(
            inh_inn,
            EnzymeRoleSpec(
                "CYP3A5",
                "inhibitor",
                strength,
                note_es="Inhibe también la vía CYP3A5 (relevante para tacrolimus en expresores CYP3A5*1).",
            ),
        )
    for ind_inn in ("rifampin", "carbamazepine", "phenytoin"):
        _append_role_if_missing(
            ind_inn,
            EnzymeRoleSpec(
                "CYP3A5",
                "inducer",
                "strong",
                note_es="Induce CYP3A4/CYP3A5 acelerando el aclaramiento de tacrolimus.",
            ),
        )
    for abcg2_inh, strength in (
        ("cyclosporine", "strong"),
        ("ritonavir", "moderate"),
        ("eltrombopag", "strong"),
    ):
        _append_role_if_missing(
            abcg2_inh,
            EnzymeRoleSpec(
                "ABCG2",
                "inhibitor",
                strength,
                note_es="Inhibe el transportador de eflujo BCRP (gen ABCG2), elevando exposición de rosuvastatina.",
            ),
        )
    _append_role_if_missing(
        "cyclosporine",
        EnzymeRoleSpec(
            SLCO1B1_CANONICAL,
            "inhibitor",
            "strong",
            note_es="Inhibidor potente de captación hepática OATP1B1 (SLCO1B1), multiplicando exposición a estatinas.",
        ),
    )
    _append_role_if_missing(
        "fluvastatin",
        EnzymeRoleSpec(
            SLCO1B1_CANONICAL,
            "substrate",
            "minor",
            note_es="Captación hepática parcial menor vía OATP1B1 (SLCO1B1; metabolismo predominante CYP2C9 — estatina preferida a dosis acotada con ciclosporina según AHA/ESC).",
        ),
    )
    _append_role_if_missing(
        "irinotecan",
        EnzymeRoleSpec(
            "UGT1A1",
            "substrate",
            "sensitive",
            note_es="Su metabolito activo SN-38 requiere glucuronidación por UGT1A1 (riesgo de neutropenia y diarrea grave).",
        ),
    )
    _append_role_if_missing(
        "irinotecan",
        EnzymeRoleSpec("CYP3A4", "substrate", "major"),
    )
    _append_role_if_missing(
        "atazanavir",
        EnzymeRoleSpec(
            "UGT1A1",
            "substrate",
            "minor",
            note_es="Inhibe UGT1A1 elevando bilirrubina no conjugada, especialmente en portadores UGT1A1*28.",
        ),
    )


_apply_v2210_pgx_phenoconversion_backfill()


def _normalize_pd_risk_tags_v2310() -> None:
    """Canonicalize fragmented wave PD_RISK_TAGS (fixes uppercase MAOI, RAAS nephrotoxic tag, inhaled LAMA ACB)."""
    alias_map: dict[str, str] = {
        "MAOI": "maoi",
        "maoi_activity": "maoi",
        "bleeding": "bleeding_risk",
        "cns_depressant": "cns_depression",
        "benzodiazepine": "benzo",
        "hypokalemia_risk": "hypokalemia",
        "hyponatremia_risk": "hyponatremia",
        "hypoglycemia_risk": "hypoglycemia",
        "bradycardia": "bradycardia_av_block",
        "bradycardia_risk": "bradycardia_av_block",
        "seizure_risk": "seizure_threshold",
        "nephrotox_nsaid": "nsaid",
        "myopathy": "myopathy_risk",
        "ergot_vasospasm": "ergot",
        "raasi": "raas_blocker",
        "ace_inhibitor": "raas_blocker",
        "arb": "raas_blocker",
        "thrombosis": "thrombosis_risk",
        "serotonin_syndrome": "serotonergic",
        "orthostatic_hypotension": "orthostasis",
        "hypertension_risk": "hypertension",
        "tendon_risk": "fluoroquinolone",
    }
    raas_nephroprotective = {
        "enalapril", "lisinopril", "ramipril", "captopril", "perindopril", "benazepril",
        "quinapril", "trandolapril", "losartan", "valsartan", "candesartan", "irbesartan",
        "telmisartan", "olmesartan", "azilsartan", "sacubitril/valsartan", "aliskiren",
    }
    local_antichol_only = {
        "glycopyrronium", "umeclidinium", "aclidinium", "tiotropium", "ipratropium",
        "cyclopentolate", "tropicamide",
    }
    for inn, raw_tags in list(PD_RISK_TAGS.items()):
        cleaned: set[str] = set()
        for t in raw_tags:
            cleaned.add(alias_map.get(t, t))
        if inn in raas_nephroprotective:
            cleaned.discard("nephrotoxic")
            cleaned.discard("nephrotoxic_triple_whammy")
            cleaned.add("raas_blocker")
        if inn in local_antichol_only and "anticholinergic" in cleaned:
            cleaned.discard("anticholinergic")
            cleaned.add("anticholinergic_local")
        PD_RISK_TAGS[inn] = cleaned


def _backfill_hemato_immuno_pd_tags_v2312() -> None:
    """Backfill canonical agranulocytosis, myelosuppression, and systemic immunosuppression tags across core INNs."""
    for inn in ("metamizole", "clozapine", "deferiprone", "carbimazole", "methimazole", "propylthiouracil", "chloramphenicol"):
        PD_RISK_TAGS.setdefault(inn, set()).add("agranulocytosis_risk")
    for inn in (
        "mycophenolate", "azathioprine", "mercaptopurine", "thioguanine", "methotrexate",
        "leflunomide", "teriflunomide", "cyclophosphamide", "cladribine", "hydroxyurea",
        "linezolid", "ganciclovir", "valganciclovir", "sulfamethoxazole", "trimethoprim",
        "flucytosine", "zidovudine", "pyrimethamine", "dapsone", "ofatumumab",
        "ocrelizumab", "rituximab", "obinutuzumab", "inebilizumab",
    ):
        PD_RISK_TAGS.setdefault(inn, set()).add("myelosuppression")
    for inn in (
        "ocrelizumab", "rituximab", "ofatumumab", "obinutuzumab", "inebilizumab",
        "fingolimod", "siponimod", "ozanimod",
        "tofacitinib", "baricitinib", "upadacitinib", "filgotinib", "abrocitinib", "deucravacitinib",
        "adalimumab", "infliximab", "etanercept", "golimumab", "certolizumab pegol",
        "tocilizumab", "sarilumab", "siltuximab", "secukinumab", "ixekizumab",
        "ustekinumab", "guselkumab", "risankizumab", "anakinra", "abatacept", "vedolizumab", "belimumab",
        "mycophenolate", "azathioprine", "mercaptopurine", "methotrexate", "leflunomide", "teriflunomide",
        "tacrolimus", "cyclosporine", "voclosporin", "sirolimus", "everolimus",
        "cyclophosphamide", "cladribine", "dimethyl fumarate",
    ):
        PD_RISK_TAGS.setdefault(inn, set()).add("immunosuppressive")


def _apply_v2320_renal_parity_expansion() -> None:
    """Backfill Priority-1 renal elimination alerts (FDA SPL §2/§12.3 · EMA EPAR · AEMPS CIMA · KDIGO 2024)."""
    priority1_renal: dict[str, dict[str, str]] = {
        "venlafaxine": {
            "moderate_ckd": "Venlafaxina y su metabolito activo O-desmetilvenlafaxina se excretan ~87% por vía renal: en ERC moderada reducir dosis diaria 25–50% y vigilar presión arterial y sodio.",
            "severe_ckd": "Alerta renal prioritaria: reducir dosis total diaria de venlafaxina ~50% en TFGe <30 mL/min o hemodiálisis (administrar tras HD) por acumulación de metabolito activo.",
        },
        "desvenlafaxine": {
            "moderate_ckd": "Desvenlafaxina tiene excreción renal predominante: limitar a 50 mg/día en ERC moderada (TFGe 30–50 mL/min).",
            "severe_ckd": "Alerta renal prioritaria: limitar desvenlafaxina a 50 mg cada 48 horas (o 25 mg/día) en ERC grave (<30 mL/min) o hemodiálisis.",
        },
        "bupropion": {
            "moderate_ckd": "Los metabolitos activos de bupropión (hidroxibupropión) se acumulan en ERC reduciendo el umbral convulsivo: valorar reducción de dosis/frecuencia.",
            "severe_ckd": "Alerta renal prioritaria: reducir dosis/frecuencia de bupropión (p. ej. 150 mg cada 24–48 h) por acumulación de metabolitos proconvulsivantes.",
        },
        "mirtazapine": {
            "moderate_ckd": "El aclaramiento de mirtazapina cae ~30% en ERC moderada: titular con precaución y vigilar sedación y ortostatismo.",
            "severe_ckd": "El aclaramiento de mirtazapina cae ~50% en ERC grave (<30 mL/min): iniciar con dosis mínimas y vigilar somnolencia intensa.",
        },
        "bisoprolol": {
            "moderate_ckd": "Bisoprolol presenta eliminación dual (50% renal / 50% hepática): vigilar bradicardia y potasio al titular dosis.",
            "severe_ckd": "En ERC grave (TFGe <20 mL/min) no superar 10 mg/día de bisoprolol y monitorizar frecuencia cardíaca y electrolitos.",
        },
        "atenolol": {
            "moderate_ckd": "Atenolol se elimina >85% inalterado por riñón: reducir dosis ~50% si TFGe 15–35 mL/min y vigilar bradicardia.",
            "severe_ckd": "Alerta renal prioritaria: en TFGe <15–30 mL/min reducir atenolol a 25–50 mg cada 48 h o valorar betabloqueante hepático.",
        },
        "oxycodone": {
            "moderate_ckd": "Oxicodona y sus metabolitos activos se acumulan en ERC moderada: iniciar con dosis reducidas y vigilar sedación.",
            "severe_ckd": "Alerta renal prioritaria: reducir dosis inicial de oxicodona ~50% en ERC grave por alto riesgo de sedación profunda y depresión respiratoria.",
        },
        "hydroxyzine": {
            "moderate_ckd": "El metabolito activo cetirizina de hidroxicina es renal: reducir dosis al 50% en ERC moderada y vigilar sedación y QTc.",
            "severe_ckd": "Alerta renal prioritaria: reducir dosis al 50% o evitar hidroxicina en ERC grave (riesgo de sedación marcada y prolongación QTc).",
        },
        "desloratadine": {
            "moderate_ckd": "Vigilar somnolencia en ERC moderada por mayor exposición al metabolito activo 3-hidroxidesloratadina.",
            "severe_ckd": "En ERC grave (TFGe <30 mL/min) espaciar desloratadina a 5 mg en días alternos.",
        },
        "bilastine": {
            "moderate_ckd": "En ERC moderada evitar coadministración de bilastina con inhibidores de P-gp (ketoconazol, eritromicina, diltiazem, ciclosporina).",
            "severe_ckd": "En ERC grave evitar estrictamente inhibidores de P-gp con bilastina por elevación de exposición sistémica.",
        },
        "fosfomycin": {
            "moderate_ckd": "Fosfomicina se elimina casi íntegramente por riñón: dosis única oral suele tolerarse, pero vigilar en pautas repetidas o vía IV.",
            "severe_ckd": "En ERC grave (TFGe <10–20 mL/min) evitar esquemas repetidos orales y ajustar estrictamente la pauta IV.",
        },
        "terbinafine": {
            "moderate_ckd": "Terbinafina oral requiere precaución (no recomendada si TFGe <50 mL/min) por acumulación de metabolitos y datos limitados.",
            "severe_ckd": "Alerta renal: evitar terbinafina oral en ERC grave (<30 mL/min); valorar manejo tópico o alternativa.",
        },
        "sildenafil": {
            "moderate_ckd": "En ERC moderada vigilar hipotensión al iniciar sildenafilo.",
            "severe_ckd": "En ERC grave (TFGe <30 mL/min) el aclaramiento de sildenafilo cae ~50%: iniciar con 25 mg.",
        },
        "gliclazide": {
            "moderate_ckd": "Vigilar glucemia en ERC moderada: las sulfonilureas elevan el riesgo de hipoglucemia si desciende el filtrado.",
            "severe_ckd": "Alerta renal prioritaria: evitar gliclazida en ERC grave (<30 mL/min), LRA o diálisis por alto riesgo de hipoglucemia prolongada grave.",
        },
        "sulpiride": {
            "moderate_ckd": "Sulpirida se elimina >90% inalterada por riñón: reducir dosis 35–50% en ERC moderada y vigilar síntomas extrapiramidales y QTc.",
            "severe_ckd": "Alerta renal prioritaria: reducir dosis 50–70% o evitar sulpirida en ERC grave por alto riesgo extrapiramidal y QTc.",
        },
        "zonisamide": {
            "moderate_ckd": "Zonisamida presenta eliminación renal relevante (~35%) y riesgo de acidosis/cálculos: titular lento y vigilar bicarbonato.",
            "severe_ckd": "En ERC grave o deterioro renal progresivo valorar ajuste/retirada supervisada de zonisamida por acidosis metabólica.",
        },
        "pyridostigmine": {
            "moderate_ckd": "Piridostigmina depende de filtración y secreción tubular renal (~75%): ajustar dosis a la baja y vigilar signos colinérgicos.",
            "severe_ckd": "Alerta renal prioritaria: en ERC grave reducir significativamente la dosis de piridostigmina por riesgo de crisis colinérgica.",
        },
        "bismuth subsalicylate": {
            "moderate_ckd": "Evitar cursos repetidos de subsalicilato de bismuto en ERC moderada por riesgo de acumulación de bismuto y salicilatos.",
            "severe_ckd": "Alerta renal prioritaria: evitar subsalicilato de bismuto en ERC grave por riesgo de encefalopatía por bismuto.",
        },
        "amifampridine": {
            "moderate_ckd": "Amifampridina y su metabolito 3-N-acetilado se eliminan por vía renal: iniciar a dosis mínima y vigilar umbral convulsivo.",
            "severe_ckd": "En ERC grave iniciar amifampridina a la dosis mínima eficaz bajo vigilancia neurológica estrecha.",
        },
        "levetiracetam": {
            "moderate_ckd": "Levetiracetam se excreta ~66% inalterado por riñón: reducir dosis en ERC moderada (500–1000 mg c/12 h).",
            "severe_ckd": "Alerta renal prioritaria: reducir levetiracetam a 250–500 mg c/12 h en ERC grave y suplementar tras hemodiálisis.",
        },
        "topiramate": {
            "moderate_ckd": "Topiramato se elimina ~70% por riñón y favorece acidosis metabólica: reducir dosis al 50% si TFGe <70 mL/min.",
            "severe_ckd": "Alerta renal prioritaria: reducir topiramato al 50% en ERC grave y vigilar acidosis metabólica y nefrolitiasis.",
        },
        "memantine": {
            "moderate_ckd": "Memantina depende de secreción tubular renal: vigilar tolerabilidad en ERC moderada y reducir si TFGe desciende.",
            "severe_ckd": "Alerta renal prioritaria: limitar dosis máxima de memantina a 10 mg/día en ERC grave (TFGe 5–29 mL/min).",
        },
        "amantadine": {
            "moderate_ckd": "Amantadina se elimina ~90% inalterada por filtración y secreción tubular renal: en ERC moderada (TFGe 30–50) reducir a 100 mg/día tras dosis inicial y vigilar delirio, alucinaciones o mioclonías.",
            "severe_ckd": "Alerta renal prioritaria: en ERC grave (<30 mL/min) espaciar amantadina cada 48–72 h/semanal o valorar alternativa por altísimo riesgo de neurotoxicidad.",
        },
        "codeine": {
            "moderate_ckd": "Codeína se bioactiva a morfina y acumula metabolitos activos renales (M6G/C6G): reducir dosis y vigilar sedación o preferir alternativa con menor acumulación renal.",
            "severe_ckd": "Alerta renal prioritaria: evitar codeína en ERC grave (TFGe <30 mL/min) y hemodiálisis por acumulación de metabolitos neurotóxicos/depresores respiratorios y variabilidad CYP2D6.",
        },
        "glibenclamide": {
            "moderate_ckd": "Evitar glibenclamida en ERC moderada (TFGe <60 mL/min): sus metabolitos activos renales causan hipoglucemia grave y prolongada (ADA 2026 / KDIGO 2024 / Beers).",
            "severe_ckd": "Alerta renal prioritaria: contraindicada en ERC grave y hemodiálisis por altísimo riesgo de hipoglucemia refractaria potencialmente mortal.",
        },
        "tramadol": {
            "moderate_ckd": "Tramadol y su metabolito activo O-desmetiltramadol se acumulan en ERC: espaciar intervalos y limitar dosis máxima diaria.",
            "severe_ckd": "Alerta renal prioritaria: evitar o reducir drásticamente tramadol en ERC grave (<30 mL/min) y diálisis por riesgo de convulsiones y depresión respiratoria.",
        },
        "morphine": {
            "moderate_ckd": "Morfina acumula metabolitos activos renales (M3G/M6G): titular con cautela y vigilar somnolencia y mioclonías.",
            "severe_ckd": "Alerta renal prioritaria: evitar morfina en ERC grave (<30 mL/min) y hemodiálisis por acumulación neurotóxica de M3G/M6G (valorar fentanilo o buprenorfina supervisados).",
        },
    }
    for inn, payload in priority1_renal.items():
        if inn not in RENAL_ALERTS_ES:
            RENAL_ALERTS_ES[inn] = payload


def _apply_v2370_class_symmetry_hydration() -> None:
    """Deterministic ATC-derived PD_RISK_TAGS & PK ENZYME_ROLES symmetry hydration (Ola 1 · v2.37.0).

    Closes sibling tag omissions across all 1,171+ catalog INNs (and all future wave packs):
    - Parenteral anticoagulants (heparin/dalteparin/tinzaparin/fondaparinux/argatroban) -> 'anticoagulant'
    - P-CABs & all A02BC -> 'ppi' (closes PPI+P-CAB duplication in Rule 14a)
    - All C10AA statins (incl. lovastatin, pitavastatin) -> 'statin' + 'myopathy_risk'
    - All C03AA/BA/CA diuretics (incl. bumetanide, metolazone) -> 'diuretic' + 'k_depleting_diuretic'
    - All C01DA nitrates (incl. isosorbide dinitrate) -> 'nitrate'; sGC stimulators -> 'sgc_stimulator'
    - All G04BE PDE-5 inhibitors (incl. vardenafil, avanafil) -> 'pde5_inhibitor'
    - Missing sibling PK enzyme roles (P-gp inducers, CYP3A4 ICS, CYP2C9 sulfonylureas)
    """
    from app.data.drugs_es import DRUG_CATALOG

    for drug in DRUG_CATALOG:
        inn = drug.inn_en.lower()
        codes = [drug.atc_code or ""] + list(getattr(drug, "secondary_atc_codes", ()) or ())
        atc_up = [(c or "").upper().strip() for c in codes if c]
        tags = PD_RISK_TAGS.setdefault(inn, set())

        if any(c.startswith(("B01AA", "B01AB", "B01AE", "B01AF")) for c in atc_up) or inn in ("fondaparinux", "argatroban"):
            tags.update({"anticoagulant", "bleeding_risk"})
        if any(c.startswith("A02BC") for c in atc_up) or inn in ("vonoprazan", "fexuprazan", "tegoprazan"):
            tags.add("ppi")
        if any(c.startswith("C10AA") for c in atc_up):
            tags.update({"statin", "myopathy_risk"})
        if any(c.startswith(("C03AA", "C03BA", "C03CA")) for c in atc_up):
            tags.update({"diuretic", "k_depleting_diuretic"})
        if any(c.startswith("C01DA") for c in atc_up) or inn in ("nicorandil", "sodium nitrite"):
            tags.add("nitrate")
        if inn in ("riociguat", "vericiguat"):
            tags.add("sgc_stimulator")
        if any(c.startswith("G04BE") for c in atc_up):
            tags.add("pde5_inhibitor")
        # v2.46.0 P0: ensure ALL DHP CCBs (incl. felodipine, nicardipine), RAAS blockers & systemic beta-blockers
        # carry 'antihypertensive' so oral pressor decongestants (phenylephrine) never leave false-clean CCBs!
        if any(c.startswith(("C08CA", "C09AA", "C09CA", "C07AA", "C07AB", "C07AG")) for c in atc_up):
            tags.add("antihypertensive")

    # v2.46.0 P0: azelastine intranasal CNS sedation caution (FDA Astepro SPL) & mirabegron pressor caution
    PD_RISK_TAGS.setdefault("azelastine", set()).add("cns_depression")
    PD_RISK_TAGS.setdefault("mirabegron", set()).add("pressor_caution")
    RENAL_ALERTS_ES.setdefault("rimegepant", {})["severe_ckd"] = (
        "Evitar rimegepant en enfermedad renal terminal (TFGe <15 mL/min o hemodiálisis; FDA Nurtec SPL §8.6)."
    )
    PREGNANCY_ALERTS_ES.setdefault(
        "rimegepant",
        "Datos limitados en gestación humana (antagonista CGRP): evitar uso rutinario y valorar alternativas de referencia obstétrica (FDA SPL §8.1).",
    )
    LACTATION_ALERTS_ES.setdefault(
        "rimegepant",
        "Excreción muy baja en leche materna, pero datos clínicos limitados en recién nacidos: valorar beneficio/riesgo o alternativa compatible (sumatriptán).",
    )
    # v2.52.1 P1/P2: Pediatric ICU (UCIP) curated guidance (No-SaMD, zero mg/kg dosing calculators) & Pregnancy thyroid/antiarrhythmic coverage
    _v2521_ped_icu_alerts: dict[str, str] = {
        "amiodarone": "Uso pediátrico/UCIP de alta vigilancia: monitorizar ECG (QTc/bradicardia), función tiroidea, hepática y pulmonar; evitar excipiente alcohol bencílico en neonatos.",
        "digoxin": "Margen terapéutico estrecho en pediatría/UCIP: vigilar bradicardia, bloqueos AV, potasio/magnesio y niveles séricos ante cambios de función renal o co-administración con amiodarona.",
        "fentanyl": "Opioide potente en pediatría/UCIP: riesgo elevado de depresión respiratoria y rigidez torácica; monitorización cardiorrespiratoria continua y precaución extrema con benzodiacepinas.",
        "midazolam": "Sedante pediátrico/UCIP: riesgo de depresión respiratoria, hipotensión y acumulación de metabolito activo en disfunción renal o neonatos; sinergia depresora con opioides.",
        "gentamicin": "Aminoglucósido en pediatría/UCIP: alto riesgo de nefrotoxicidad y ototoxicidad (especialmente con vancomicina, furosemida o AKI); requiere monitoreo terapéutico (niveles pico/valle) y creatinina.",
        "vancomycin": "Glicopéptido en pediatría/UCIP: monitorizar función renal y niveles valle/AUC; riesgo nefrotóxico aumentado al combinarse con aminoglucósidos o piperacilina.",
        "milrinone": "Inodilatador de uso exclusivo en UCIP: vigilar hipotensión, arritmias y trombocitopenia; eliminación principalmente renal (riesgo de acumulación en AKI pediátrica).",
        "valproic acid": "Alerta pediátrica crítica (FDA Boxed): riesgo elevado de hepatotoxicidad fatal en menores de 2 años, politerapia antiepiléptica o sospecha de enfermedad mitocondrial (POLG).",
        "chlorpheniramine": "Antihistamínico de 1.ª generación sedante: contraindicado en menores de 2 años y desaconsejado en <6 años por sedación paradójica, apnea y riesgo de sobredosis en antigripales combinados.",
        "phenylephrine": "Descongestionante simpaticomimético oral: evitar en lactantes y niños pequeños (<6 años) por riesgo de taquicardia, agitación e hipertensión sin beneficio demostrado en resfrío común.",
    }
    for _p_inn, _p_msg in _v2521_ped_icu_alerts.items():
        PEDIATRIC_ALERTS_ES.setdefault(_p_inn, _p_msg)

    _v2521_preg_alerts: dict[str, str] = {
        "methimazole": "Alerta obstétrica por trimestre (ATA/ACOG): evitar en 1.er trimestre (T1) por embriopatía tiroidea (preferir propiltiouracilo en T1); en T2–T3 suele preferirse metimazol frente a PTU.",
        "carbimazole": "Profármaco de metimazol: evitar en 1.er trimestre (T1) por riesgo de embriopatía (preferir PTU en T1 y valorar cambio a metimazol/carbimazol en T2–T3).",
        "propylthiouracil": "Guías ATA/ACOG: antitiroideo de elección en 1.er trimestre (T1); a partir del 2.º trimestre (T2–T3) valorar transición a metimazol por riesgo de hepatotoxicidad materna grave.",
        "amiodarone": "Alto riesgo en embarazo: elevado contenido de yodo y paso placentario asociados a hipotiroidismo/bocio fetal, bradicardia y restricción del crecimiento; reservar solo para arritmias refractarias vitales.",
    }
    for _pr_inn, _pr_msg in _v2521_preg_alerts.items():
        PREGNANCY_ALERTS_ES.setdefault(_pr_inn, _pr_msg)

    # Backfill verified missing sibling PK enzyme roles (FDA SPL / EMA EPAR) without duplicating existing entries
    sibling_pk_roles: dict[str, list[EnzymeRoleSpec]] = {
        "enzalutamide": [
            EnzymeRoleSpec("P-gp", "inducer", "strong", note_es="Inductor potente de P-gp/CYP3A4 (reduce exposición de DOACs incluyendo dabigatrán/edoxabán)"),
        ],
        "apalutamide": [
            EnzymeRoleSpec("P-gp", "inducer", "strong", note_es="Inductor potente de P-gp/CYP3A4 (reduce exposición de DOACs)"),
        ],
        "phenytoin": [
            EnzymeRoleSpec("P-gp", "inducer", "strong", note_es="Inductor potente de P-gp/CYP3A4 (reduce eficacia de DOACs)"),
        ],
        "phenobarbital": [
            EnzymeRoleSpec("P-gp", "inducer", "strong", note_es="Inductor potente de P-gp/CYP3A4 (reduce eficacia de DOACs)"),
        ],
        "budesonide": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato CYP3A4 sensible (riesgo de síndrome de Cushing con inhibidores potentes CYP3A4)"),
        ],
        "mometasone": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato CYP3A4 sensible (riesgo de síndrome de Cushing con inhibidores potentes CYP3A4)"),
        ],
        "glimepiride": [
            EnzymeRoleSpec("CYP2C9", "substrate", "major", note_es="Sustrato principal CYP2C9 (riesgo de hipoglucemia severa con inhibidores CYP2C9)"),
        ],
        "gliclazide": [
            EnzymeRoleSpec("CYP2C9", "substrate", "major", note_es="Sustrato principal CYP2C9 (riesgo de hipoglucemia severa con inhibidores CYP2C9)"),
        ],
        "nebivolol": [
            EnzymeRoleSpec("CYP2D6", "substrate", "sensitive", note_es="Sustrato sensible CYP2D6 (inhibidores CYP2D6 como mirabegrón, fluoxetina o bupropión elevan su exposición y bradicardia)."),
        ],
    }
    for inn, specs in sibling_pk_roles.items():
        existing = list(ENZYME_ROLES_BY_DRUG.get(inn, []))
        existing_keys = {(r.enzyme, r.role) for r in existing}
        for sp in specs:
            if (sp.enzyme, sp.role) not in existing_keys:
                existing.append(sp)
                existing_keys.add((sp.enzyme, sp.role))
        ENZYME_ROLES_BY_DRUG[inn] = existing


def _apply_v2490_enzyme_hygiene_normalization() -> None:
    """Canonicalize BCRP -> ABCG2 and normalize substrate strength 'moderate' -> 'major' across ENZYME_ROLES_BY_DRUG."""
    for inn, roles in list(ENZYME_ROLES_BY_DRUG.items()):
        normalized: list[EnzymeRoleSpec] = []
        seen_keys: set[tuple[str, str]] = set()
        for r in roles:
            enz = "ABCG2" if r.enzyme == "BCRP" else r.enzyme
            strength = "major" if (r.role == "substrate" and r.strength == "moderate") else r.strength
            key = (enz, r.role)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            if enz != r.enzyme or strength != r.strength:
                normalized.append(
                    EnzymeRoleSpec(
                        enzyme=enz,
                        role=r.role,
                        strength=strength,
                        is_prodrug_activation=r.is_prodrug_activation,
                        note_es=r.note_es,
                    )
                )
            else:
                normalized.append(r)
        ENZYME_ROLES_BY_DRUG[inn] = normalized


def _apply_v2500_transporter_and_phase2_expansion() -> None:
    """Backfill verified FDA SPL / EMA EPAR renal transporters (OCT2/MATE1, OAT3) and Phase-II UGT1A4/UGT2B7 roles."""
    transporter_phase2_roles: dict[str, list[EnzymeRoleSpec]] = {
        # OCT2 / MATE1 renal tubular secretion substrates & inhibitors
        "metformin": [EnzymeRoleSpec("OCT2/MATE1", "substrate", "major", note_es="Secreción tubular renal OCT2/MATE1 (inhibidores elevan exposición de metformina).")],
        "dofetilide": [EnzymeRoleSpec("OCT2/MATE1", "substrate", "sensitive", note_es="Secreción tubular renal OCT2/MATE1 (inhibidores aumentan riesgo de Torsades).")],
        "memantine": [EnzymeRoleSpec("OCT2/MATE1", "substrate", "major", note_es="Secreción tubular renal OCT2/MATE1.")],
        "dolutegravir": [EnzymeRoleSpec("OCT2/MATE1", "inhibitor", "strong", note_es="Inhibidor potente de OCT2/MATE1 (limitar metformina a ≤1000 mg/d; evitar dofetilida).")],
        "bictegravir": [EnzymeRoleSpec("OCT2/MATE1", "inhibitor", "strong", note_es="Inhibidor potente de OCT2/MATE1 (evitar dofetilida; vigilar metformina).")],
        "cobicistat": [EnzymeRoleSpec("OCT2/MATE1", "inhibitor", "moderate", note_es="Inhibe secreción tubular MATE1.")],
        "trimethoprim": [EnzymeRoleSpec("OCT2/MATE1", "inhibitor", "moderate", note_es="Inhibe OCT2/MATE1 (eleva creatinina tubular, metformina y dofetilida).")],
        "cimetidine": [EnzymeRoleSpec("OCT2/MATE1", "inhibitor", "moderate", note_es="Inhibe secreción tubular OCT2/MATE1.")],
        "ranolazine": [EnzymeRoleSpec("OCT2/MATE1", "inhibitor", "moderate", note_es="Inhibe OCT2/MATE1 (ajustar metformina en dosis altas).")],
        # OAT3 renal tubular secretion (MTX, tenofovir, acyclovir vs NSAIDs/penicillins/probenecid/PPIs)
        "methotrexate": [EnzymeRoleSpec("OAT3", "substrate", "sensitive", note_es="Depuración renal OAT1/OAT3 crítica (AINEs, penicilinas, probenecid e IBP elevan toxicidad).")],
        "tenofovir disoproxil": [EnzymeRoleSpec("OAT3", "substrate", "major", note_es="Secreción tubular OAT1/OAT3 (AINEs potencian nefrotoxicidad tubular).")],
        "acyclovir": [EnzymeRoleSpec("OAT3", "substrate", "major", note_es="Secreción tubular OAT1/OAT3.")],
        "probenecid": [EnzymeRoleSpec("OAT3", "inhibitor", "strong", note_es="Inhibidor potente de OAT1/OAT3 (eleva metotrexato, penicilinas y aciclovir).")],
        "ibuprofen": [EnzymeRoleSpec("OAT3", "inhibitor", "moderate", note_es="Inhibe OAT3 renal (reduce eliminación de metotrexato).")],
        "naproxen": [EnzymeRoleSpec("OAT3", "inhibitor", "moderate", note_es="Inhibe OAT3 renal (reduce eliminación de metotrexato).")],
        "diclofenac": [EnzymeRoleSpec("OAT3", "inhibitor", "moderate", note_es="Inhibe OAT3 renal y UGT2B7.")],
        "amoxicillin": [EnzymeRoleSpec("OAT3", "inhibitor", "moderate", note_es="Compite por secreción tubular OAT3 con metotrexato.")],
        "omeprazole": [EnzymeRoleSpec("OAT3", "inhibitor", "weak", note_es="Inhibe OAT3/ABCG2 reduciendo aclaramiento de metotrexato a dosis altas.")],
        # UGT1A4 Phase-II glucuronidation (lamotrigine, olanzapine, clozapine vs valproate/inducers)
        "lamotrigine": [EnzymeRoleSpec("UGT1A4", "substrate", "sensitive", note_es="Glucuronidación primaria UGT1A4 (valproato duplica niveles y riesgo de SJS/TEN).")],
        "olanzapine": [EnzymeRoleSpec("UGT1A4", "substrate", "major", note_es="Vía secundaria UGT1A4 junto a CYP1A2.")],
        "valproic acid": [
            EnzymeRoleSpec("UGT1A4", "inhibitor", "strong", note_es="Inhibidor potente de UGT1A4 (duplica exposición de lamotrigina; riesgo SJS/TEN)."),
            EnzymeRoleSpec("UGT2B7", "inhibitor", "moderate", note_es="Inhibe glucuronidación UGT2B7 (lorazepam, zidovudina)."),
            EnzymeRoleSpec("UGT2B7", "substrate", "major", note_es="Sustrato UGT2B7/beta-oxidación."),
        ],
        # UGT2B7 Phase-II glucuronidation (LOT benzos & morphine)
        "lorazepam": [EnzymeRoleSpec("UGT2B7", "substrate", "major", note_es="Glucuronidación directa UGT2B7 (independiente de CYP450; preferida en hepatopatía).")],
        "oxazepam": [EnzymeRoleSpec("UGT2B7", "substrate", "major", note_es="Glucuronidación directa UGT2B7 (sin oxidación CYP ni metabolitos activos).")],
        "temazepam": [EnzymeRoleSpec("UGT2B7", "substrate", "major", note_es="Glucuronidación directa UGT2B7 (sin oxidación CYP ni metabolitos activos).")],
        "morphine": [EnzymeRoleSpec("UGT2B7", "substrate", "major", note_es="Glucuronidación UGT2B7 a M6G/M3G (metabolitos activos de eliminación renal).")],
        "zidovudine": [EnzymeRoleSpec("UGT2B7", "substrate", "major", note_es="Glucuronidación UGT2B7 (valproato/fluconazol elevan exposición).")],
    }
    for inn, specs in transporter_phase2_roles.items():
        for sp in specs:
            _append_role_if_missing(inn, sp)


_normalize_pd_risk_tags_v2310()
_backfill_hemato_immuno_pd_tags_v2312()
_apply_v2320_renal_parity_expansion()
_apply_v2370_class_symmetry_hydration()
_apply_v2490_enzyme_hygiene_normalization()
_apply_v2500_transporter_and_phase2_expansion()
