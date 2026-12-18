"""CPIC (CC0), FDA PGx & AEMPS Biomarcadores (MUH 16/2024) biogeographical phenotype distributions and guideline summaries.

Includes critical LATAM + Spain pharmacogenes: CYP2C19, CYP2D6, CYP2C9, VKORC1, SLCO1B1, ABCG2,
CYP3A5, TPMT, NUDT15, DPYD, HLA-B*58:01, HLA-B*15:02, HLA-A*31:01.
"""

from dataclasses import dataclass


# Default enzyme metabolizer labels
DEFAULT_PHENOTYPE_LABELS_ES: dict[str, str] = {
    "PM": "Metabolizador Lento (PM)",
    "IM": "Metabolizador Intermedio (IM)",
    "NM": "Metabolizador Normal (NM)",
    "RM": "Metabolizador Rápido (RM)",
    "UM": "Metabolizador Ultrarrápido (UM)",
    "POS": "Portador Positivo",
    "NEG": "No Portador (Negativo)",
    "HIGH": "Alta Sensibilidad",
}

# Gene-specific biologically accurate Spanish labels & valid phenotype options
GENE_PHENOTYPE_LABELS_ES: dict[str, dict[str, str]] = {
    "SLCO1B1": {
        "PM": "Función Pobre del Transportador",
        "IM": "Función Disminuida del Transportador",
        "NM": "Función Normal del Transportador",
    },
    "ABCG2": {
        "PM": "Función Pobre (BCRP)",
        "IM": "Función Disminuida (BCRP)",
        "NM": "Función Normal (BCRP)",
    },
    "CYP3A5": {
        "PM": "No Expresor (*3/*3 — habitual en Europa/LATAM)",
        "IM": "Expresor Intermedio (*1/*3)",
        "NM": "Expresor Normal (*1/*1 — metabolismo acelerado)",
    },
    "VKORC1": {
        "HIGH": "Alta Sensibilidad (A/A — requiere menor dosis)",
        "IM": "Sensibilidad Intermedia (G/A)",
        "NM": "Sensibilidad Habitual (G/G)",
    },
    "HLA-B*58:01": {
        "POS": "Portador HLA-B*58:01 (Alto riesgo SCAR)",
        "NEG": "No Portador HLA-B*58:01",
    },
    "HLA-B*15:02": {
        "POS": "Portador HLA-B*15:02 (Alto riesgo SJS/TEN)",
        "NEG": "No Portador HLA-B*15:02",
    },
    "HLA-A*31:01": {
        "POS": "Portador HLA-A*31:01 (Riesgo DRESS/SJS)",
        "NEG": "No Portador HLA-A*31:01",
    },
    "HLA-B*57:01": {
        "POS": "Portador HLA-B*57:01 (Contraindicado abacavir)",
        "NEG": "No Portador HLA-B*57:01",
    },
    "UGT1A1": {
        "PM": "Metabolizador Lento UGT1A1 (*28/*28)",
        "IM": "Metabolizador Intermedio UGT1A1",
        "NM": "Metabolizador Normal UGT1A1",
    },
    "CYP2B6": {
        "PM": "Metabolizador Lento CYP2B6",
        "IM": "Metabolizador Intermedio CYP2B6",
        "NM": "Metabolizador Normal CYP2B6",
    },
    "G6PD": {
        "PM": "Deficiencia de G6PD (Alto riesgo de hemólisis)",
        "NM": "Actividad G6PD Normal",
    },
    "MT-RNR1": {
        "POS": "Variante MT-RNR1 presente (Riesgo ototoxicidad grave)",
        "NEG": "Sin variante de riesgo MT-RNR1",
    },
    "CYP4F2": {
        "RM": "Portador CYP4F2*3 (menor catabolismo Vit K)",
        "NM": "Actividad CYP4F2 Normal (*1/*1)",
    },
    "CFTR": {
        "POS": "Variante CFTR respondedora confirmada",
        "NEG": "Sin variante CFTR respondedora",
    },
    "POLG": {
        "POS": "Variante patogénica POLG (Contraindicado valproato)",
        "NEG": "Sin variante patogénica POLG",
    },
    "F5": {
        "POS": "Portador Factor V Leiden (Contraindicado estrógeno combinado)",
        "NEG": "No Portador Factor V Leiden",
    },
    "NAT2": {
        "PM": "Acetilador Lento NAT2",
        "IM": "Acetilador Intermedio NAT2",
        "NM": "Acetilador Rápido NAT2",
    },
    "CYP3A4": {
        "PM": "Metabolizador Lento CYP3A4 (*22/*22)",
        "IM": "Metabolizador Intermedio CYP3A4 (*1/*22)",
        "NM": "Metabolizador Normal CYP3A4",
    },
}

VALID_PHENOTYPES_BY_GENE: dict[str, tuple[str, ...]] = {
    "CYP2C19": ("PM", "IM", "NM", "RM", "UM"),
    "CYP2D6": ("PM", "IM", "NM", "UM"),
    "CYP2C9": ("PM", "IM", "NM"),
    "SLCO1B1": ("PM", "IM", "NM"),
    "ABCG2": ("PM", "IM", "NM"),
    "CYP3A5": ("PM", "IM", "NM"),
    "CYP3A4": ("PM", "IM", "NM"),
    "TPMT": ("PM", "IM", "NM"),
    "NUDT15": ("PM", "IM", "NM"),
    "DPYD": ("PM", "IM", "NM"),
    "VKORC1": ("HIGH", "IM", "NM"),
    "CYP4F2": ("RM", "NM"),
    "HLA-B*58:01": ("POS", "NEG"),
    "HLA-B*15:02": ("POS", "NEG"),
    "HLA-A*31:01": ("POS", "NEG"),
    "HLA-B*57:01": ("POS", "NEG"),
    "UGT1A1": ("PM", "IM", "NM"),
    "CYP2B6": ("PM", "IM", "NM", "RM", "UM"),
    "G6PD": ("PM", "NM"),
    "MT-RNR1": ("POS", "NEG"),
    "CFTR": ("POS", "NEG"),
    "POLG": ("POS", "NEG"),
    "F5": ("POS", "NEG"),
    "NAT2": ("PM", "IM", "NM"),
}


def phenotype_label_es(gene: str, code: str) -> str:
    return GENE_PHENOTYPE_LABELS_ES.get(gene, {}).get(
        code, DEFAULT_PHENOTYPE_LABELS_ES.get(code, code)
    )


# Non-stigmatizing, everyday-Spanish labels for Patient & Caregiver views (avoiding "Pobre", "Deficiente", "Anormal")
DEFAULT_PATIENT_PHENOTYPE_LABELS_ES: dict[str, str] = {
    "PM": "Procesamiento más lento",
    "IM": "Procesamiento algo más lento",
    "NM": "Procesamiento habitual",
    "RM": "Procesamiento más rápido",
    "UM": "Procesamiento muy rápido",
    "POS": "Variante de sensibilidad presente",
    "NEG": "Sin esta variante",
    "HIGH": "Mayor sensibilidad habitual",
}

GENE_PATIENT_PHENOTYPE_LABELS_ES: dict[str, dict[str, str]] = {
    "SLCO1B1": {
        "PM": "Entrada al hígado más lenta",
        "IM": "Entrada al hígado algo más lenta",
        "NM": "Entrada habitual al hígado",
    },
    "ABCG2": {
        "PM": "Eliminación más lenta",
        "IM": "Eliminación algo más lenta",
        "NM": "Eliminación habitual",
    },
    "CYP3A5": {
        "PM": "Ritmo habitual en LATAM/España",
        "IM": "Procesamiento algo más rápido",
        "NM": "Procesamiento más rápido",
    },
    "VKORC1": {
        "HIGH": "Mayor sensibilidad (suele requerir dosis menor)",
        "IM": "Sensibilidad intermedia",
        "NM": "Sensibilidad habitual",
    },
    "HLA-B*58:01": {
        "POS": "Marcador de alerta cutánea presente",
        "NEG": "Sin marcador de alerta cutánea",
    },
    "HLA-B*15:02": {
        "POS": "Marcador de alerta cutánea presente",
        "NEG": "Sin marcador de alerta cutánea",
    },
    "HLA-A*31:01": {
        "POS": "Marcador de alerta cutánea presente",
        "NEG": "Sin marcador de alerta cutánea",
    },
    "HLA-B*57:01": {
        "POS": "Marcador de hipersensibilidad presente",
        "NEG": "Sin marcador de hipersensibilidad",
    },
    "G6PD": {
        "PM": "Sensibilidad de glóbulos rojos (G6PD baja)",
        "NM": "Actividad G6PD habitual",
    },
    "MT-RNR1": {
        "POS": "Variante de sensibilidad auditiva presente",
        "NEG": "Sin variante de sensibilidad auditiva",
    },
    "CYP4F2": {
        "RM": "Variante de ajuste de vitamina K presente",
        "NM": "Procesamiento habitual",
    },
    "CFTR": {
        "POS": "Variante CFTR respondedora confirmada",
        "NEG": "Sin variante CFTR respondedora",
    },
    "POLG": {
        "POS": "Marcador mitocondrial de precaución hepática presente",
        "NEG": "Sin marcador POLG",
    },
    "F5": {
        "POS": "Marcador de coagulación (Factor V Leiden) presente",
        "NEG": "Sin variante Factor V Leiden",
    },
    "NAT2": {
        "PM": "Procesamiento más lento (acetilador lento)",
        "IM": "Procesamiento intermedio",
        "NM": "Procesamiento habitual",
    },
    "CYP3A4": {
        "PM": "Procesamiento más lento (CYP3A4)",
        "IM": "Procesamiento algo más lento",
        "NM": "Procesamiento habitual",
    },
}


def patient_phenotype_label_es(gene: str, code: str) -> str:
    return GENE_PATIENT_PHENOTYPE_LABELS_ES.get(gene, {}).get(
        code, DEFAULT_PATIENT_PHENOTYPE_LABELS_ES.get(code, code)
    )


# Genes with mandatory / strongly recommended pre-prescription fatal/irreversible toxicity screening gates
PRE_RX_FATAL_GATE_GENES: set[str] = {
    "DPYD",
    "TPMT",
    "NUDT15",
    "HLA-B*58:01",
    "HLA-B*15:02",
    "HLA-A*31:01",
    "HLA-B*57:01",
    "G6PD",
    "MT-RNR1",
}

# Genes included in Spain's SNS Cartera Común de Servicios de Farmacogenómica (CISNS 2023 / C-GEN / AEMPS MUH 16/2024)
SNS_SPAIN_CARTERA_GENES: set[str] = {
    "DPYD",
    "TPMT",
    "NUDT15",
    "CYP2C19",
    "CYP2D6",
    "CYP2C9",
    "VKORC1",
    "SLCO1B1",
    "CYP3A5",
    "HLA-B*58:01",
    "HLA-B*15:02",
    "HLA-A*31:01",
    "HLA-B*57:01",
    "UGT1A1",
    "CYP2B6",
    "G6PD",
    "MT-RNR1",
}

HOW_TO_MONITOR_WITHOUT_TEST_ES: dict[tuple[str, str], str] = {
    ("omeprazole", "CYP2C19"): (
        "En erradicación de H. pylori, tu médico confirma que funcionó con un examen de control (test de aliento o antígeno en heces al menos 4 semanas después de terminar). "
        "Si es uso crónico, se revisa si los síntomas están controlados con la dosis mínima eficaz."
    ),
    ("esomeprazole", "CYP2C19"): (
        "En H. pylori se confirma la erradicación con un test de control al terminar el esquema; si persiste acidez intensa, coméntalo antes de subir dosis por tu cuenta."
    ),
    ("lansoprazole", "CYP2C19"): (
        "Se evalúa por respuesta clínica (alivio de acidez o examen de erradicación de H. pylori tras finalizar). En uso prolongado, revisar dosis con tu médico."
    ),
    ("pantoprazole", "CYP2C19"): (
        "Se monitorea por respuesta de síntomas o test de erradicación tras el esquema. Ventaja: apenas bloquea CYP2C19 si además tomas clopidogrel."
    ),
    ("clopidogrel", "CYP2C19"): (
        "Sin examen genético, lo más útil hoy es evitar omeprazol/esomeprazol junto al clopidogrel, tomarlo cada día sin saltos y consultar de inmediato ante dolor de pecho o falta de aire."
    ),
    ("simvastatin", "SLCO1B1"): (
        "La señal más clara en casa es notar dolor, debilidad o calambres nuevos en muslos u hombros; si aparecen, el médico puede confirmarlo con un examen de sangre simple (CPK)."
    ),
    ("atorvastatin", "SLCO1B1"): (
        "En casa basta con observar si aparece dolor o pesadez muscular nueva en ambos muslos u hombros (distinta a dolores articulares previos) y consultar para medir CPK si ocurre."
    ),
    ("rosuvastatin", "SLCO1B1"): (
        "Observar molestias o debilidad muscular nueva; si se presentan, comentar con tu médico para evaluar dosis o pedir CPK en sangre."
    ),
    ("rosuvastatin", "ABCG2"): (
        "Si inicias dosis altas y notas dolores musculares inusuales, el médico puede reducir la dosis o revisar un examen de CPK."
    ),
    ("pravastatin", "SLCO1B1"): (
        "Pravastatina suele tolerarse mejor que otras estatinas; igual conviene avisar si aparece dolor muscular generalizado nuevo."
    ),
    ("codeine", "CYP2D6"): (
        "Observar dos señales opuestas: si casi no calma el dolor (nunca doblar la dosis por cuenta propia) o si aparece somnolencia extrema o respiración lenta (urgencias hoy)."
    ),
    ("tramadol", "CYP2D6"): (
        "Vigilar si el dolor no mejora nada (evitar subir dosis sin orden médica) o si produce mareo/somnolencia intensa, sudoración o temblor."
    ),
    ("warfarin", "CYP2C9"): (
        "El control periódico de INR mide directamente cómo responde tu sangre a la dosis actual; por eso es fundamental respetar los controles al inicio o tras sumar antibióticos."
    ),
    ("warfarin", "VKORC1"): (
        "Los exámenes de INR ya captan en la práctica si eres más sensible a la warfarina; lleva siempre tu carnet de anticoagulación a cualquier consulta."
    ),
    ("acenocoumarol", "CYP2C9"): (
        "El control de INR refleja en la práctica si tu cuerpo elimina Sintrom más lento; avisa siempre antes de iniciar antibióticos o analgésicos nuevos."
    ),
    ("acenocoumarol", "VKORC1"): (
        "El seguimiento estrecho del INR durante las primeras semanas permite ajustar la dosis semanal exacta de Sintrom de forma segura."
    ),
    ("azathioprine", "TPMT"): (
        "Además de preguntar por el examen TPMT/NUDT15 previo, el equipo realiza hemogramas frecuentes al inicio; consultar hoy ante fiebre, dolor de garganta o moretones."
    ),
    ("azathioprine", "NUDT15"): (
        "El control con hemogramas seriados al inicio es imprescindible; avisa de inmediato si aparece fiebre, llagas en la boca o cansancio extremo."
    ),
    ("capecitabine", "DPYD"): (
        "Antes de la primera dosis, pregunta directamente a tu equipo oncológico si ya se realizó el análisis DPYD (recomendado de forma rutinaria antes de iniciar)."
    ),
    ("fluorouracil", "DPYD"): (
        "Preguntar al equipo oncológico por el test DPYD previo al primer ciclo y reportar de inmediato diarrea intensa, llagas bucales o fiebre."
    ),
    ("allopurinol", "HLA-B*58:01"): (
        "Durante las primeras 8 semanas, revisar la piel a diario: si aparece sarpullido con fiebre o llagas en boca/ojos, consultar en urgencias el mismo día."
    ),
    ("carbamazepine", "HLA-A*31:01"): (
        "Vigilar la piel durante los primeros 2 meses: ante sarpullido nuevo con fiebre o malestar, consultar en urgencias el mismo día."
    ),
    ("carbamazepine", "HLA-B*15:02"): (
        "Vigilar lesiones en piel, boca u ojos durante las primeras 8 semanas y acudir a urgencias si aparecen."
    ),
    ("abacavir", "HLA-B*57:01"): (
        "El tamizaje HLA-B*57:01 es obligatorio antes de iniciar abacavir en guías clínicas; si ya lo tomas y aparece fiebre con sarpullido o malestar general, consultar de inmediato."
    ),
    ("irinotecan", "UGT1A1"): (
        "El equipo oncológico vigila hemograma (neutrófilos) y diarrea severa; confirmar si se realizó estudio UGT1A1 antes de ciclos a dosis plenas."
    ),
    ("atazanavir", "UGT1A1"): (
        "En metabolizadores lentos UGT1A1 puede aparecer coloración amarillenta leve en ojos (bilirrubina indirecta benigna); comentarlo con tu infectólogo antes de suspender."
    ),
    ("efavirenz", "CYP2B6"): (
        "Tomar antes de dormir con el estómago vacío y comentar pronto si persisten mareos intensos, sueños muy vívidos o alteración del ánimo."
    ),
    ("primaquine", "G6PD"): (
        "Preguntar por test G6PD antes de iniciar; acudir a urgencias si aparece orina oscura (color cola), palidez, fatiga intensa o coloración amarilla."
    ),
    ("dapsone", "G6PD"): (
        "Controlar hemograma y consultar de inmediato ante orina oscura, cansancio marcado o color amarillento en piel/ojos."
    ),
    ("phenazopyridine", "G6PD"): (
        "Usar máximo 2 días; la orina naranja brillante es normal, pero consultar si aparece piel/ojos amarillentos, fatiga intensa u orina marrón oscura."
    ),
    ("gentamicin", "MT-RNR1"): (
        "Consultar al equipo médico si existe antecedente familiar de pérdida auditiva tras antibióticos aminoglucósidos y avisar ante zumbidos o mareo."
    ),
    ("amikacin", "MT-RNR1"): (
        "Informar siempre antecedentes familiares de sordera por antibióticos y avisar ante zumbido de oídos o pérdida de audición."
    ),
}

HOW_TO_MONITOR_BY_GENE_FALLBACK_ES: dict[str, str] = {
    "CYP2C19": "Se vigila observando la respuesta esperada y efectos adversos iniciales durante las primeras semanas, comentándolo en control.",
    "CYP2D6": "Observar tanto si el medicamento hace menos efecto del esperado (sin subir dosis por tu cuenta) como si produce más somnolencia o efectos secundarios.",
    "CYP2C9": "Vigilar signos de efecto aumentado (molestia gástrica, mareo o sangrado según el fármaco) y respetar los análisis de control indicados.",
    "SLCO1B1": "Avisar si aparece dolor, pesadez o debilidad muscular nueva; tu médico puede verificarlo fácilmente con un análisis de CPK.",
    "DPYD": "Consultar al equipo tratante por el test previo DPYD y reportar de inmediato diarrea severa, llagas en boca o fiebre.",
    "TPMT": "Realizar los hemogramas de control indicados y consultar hoy ante fiebre, infecciones o moretones espontáneos.",
    "NUDT15": "Realizar hemogramas seriados al inicio y avisar de inmediato ante fiebre, dolor de garganta o llagas bucales.",
    "ABCG2": "Avisar si aparecen dolores o debilidad muscular nuevos; el médico puede controlar CPK y valorar ajuste de estatina.",
    "CYP3A5": "Cumplir puntualmente los análisis de niveles valle (C0) antes de la toma matutina para ajustar dosis con precisión.",
    "CYP3A4": "Vigilar somnolencia excesiva, mareo al levantarse o efectos adversos iniciales y comentarlo con el médico.",
    "VKORC1": "Cumplir puntualmente los primeros controles de INR tras iniciar anticoagulante antivitamina K.",
    "CYP4F2": "El seguimiento regular del INR ajusta automáticamente el efecto real del anticoagulante.",
    "UGT1A1": "Consultar si aparece coloración amarilla en ojos/piel o diarrea/fiebre según el medicamento indicado.",
    "CYP2B6": "Avisar si aparecen mareos, sueños intensos, somnolencia o efectos adversos inusuales durante las primeras semanas.",
    "HLA-B*58:01": "Consultar de inmediato ante cualquier sarpullido nuevo, fiebre o ampollas durante las primeras semanas de alopurinol.",
    "HLA-B*15:02": "Consultar de inmediato ante erupción cutánea, fiebre o llagas en boca/ojos al iniciar antiepilépticos aromáticos.",
    "HLA-A*31:01": "Vigilar aparición de erupción cutánea, fiebre o ganglios inflamados durante el primer trimestre y consultar sin demora.",
    "HLA-B*57:01": "El examen HLA-B*57:01 se realiza antes de iniciar abacavir; ante fiebre, rash o malestar general consultar hoy.",
    "G6PD": "Consultar de inmediato ante orina color té oscuro, piel amarilla o cansancio brusco durante el ciclo.",
    "MT-RNR1": "Consultar ante zumbido de oídos o pérdida auditiva; confirmar alternativas antes de aminoglucósidos sistémicos.",
    "CFTR": "El equipo de fibrosis quística verifica siempre el estudio genético CFTR antes de indicar moduladores.",
    "POLG": "Vigilar náuseas intensas, somnolencia marcada o ictericia y confirmar evaluación hepática con neurología.",
    "F5": "Comentar siempre cualquier antecedente personal o familiar de trombosis venosa antes de usar estrógenos.",
    "NAT2": "Cumplir controles de perfil hepático y tomar vitamina B6 (piridoxina) cuando se indique con isoniazida.",
}

# Structured public-formulary-friendly options for clinician ActionPlanBuilder
PGX_ALTERNATIVES_SPEC: dict[tuple[str, str], list[dict]] = {
    ("omeprazole", "CYP2C19"): [
        {
            "option_id": "pgx_omeprazole_rabeprazole",
            "action_type": "switch_drug",
            "target_drug_es": "Omeprazol",
            "label_es": "Cambiar a Rabeprazol (menor dependencia de CYP2C19)",
            "rationale_es": "Útil en esquemas de erradicación H. pylori o cuando se sospecha metabolismo rápido CYP2C19.",
            "public_formulary_friendly": False,
            "monitoring_labs": [],
        },
        {
            "option_id": "pgx_omeprazole_dose_opt",
            "action_type": "dose_adjust",
            "target_drug_es": "Omeprazol",
            "label_es": "Optimizar dosis de Omeprazol (40 mg c/12 h en H. pylori o reducir 50% en uso crónico si PM/IM)",
            "rationale_es": "Opción disponible en formularios públicos de LATAM y España según duración clínica.",
            "public_formulary_friendly": True,
            "monitoring_labs": [],
        },
    ],
    ("clopidogrel", "CYP2C19"): [
        {
            "option_id": "pgx_clopidogrel_switch",
            "action_type": "switch_drug",
            "target_drug_es": "Clopidogrel",
            "label_es": "Si CYP2C19 PM/IM confirmado (SCA/stent): valorar Prasugrel o Ticagrelor",
            "rationale_es": "Guía CPIC 2022 Nivel A; antiagregantes no dependientes de bioactivación CYP2C19.",
            "public_formulary_friendly": True,
            "monitoring_labs": [],
        },
    ],
    ("simvastatin", "SLCO1B1"): [
        {
            "option_id": "pgx_simvastatin_switch",
            "action_type": "switch_drug",
            "target_drug_es": "Simvastatina",
            "label_es": "Cambiar a Pravastatina o Rosuvastatina / Atorvastatina a dosis moderada",
            "rationale_es": "Menor impacto miotóxico en variantes SLCO1B1 según guía CPIC Estatinas 2022.",
            "public_formulary_friendly": True,
            "monitoring_labs": ["CPK si síntomas musculares"],
        },
    ],
    ("codeine", "CYP2D6"): [
        {
            "option_id": "pgx_codeine_switch",
            "action_type": "switch_drug",
            "target_drug_es": "Codeína",
            "label_es": "Preferir analgésico no dependiente de CYP2D6 (ej. Paracetamol o morfina ajustada)",
            "rationale_es": "Evita tanto ineficacia (PM) como toxicidad opioide severa (UM).",
            "public_formulary_friendly": True,
            "monitoring_labs": [],
        },
    ],
    ("tramadol", "CYP2D6"): [
        {
            "option_id": "pgx_tramadol_switch",
            "action_type": "switch_drug",
            "target_drug_es": "Tramadol",
            "label_es": "Valorar analgésico sin activación CYP2D6 ni carga serotoninérgica",
            "rationale_es": "Reduce riesgo de fracaso analgésico (PM) y toxicidad opioide (UM).",
            "public_formulary_friendly": True,
            "monitoring_labs": [],
        },
    ],
    ("allopurinol", "HLA-B*58:01"): [
        {
            "option_id": "pgx_allopurinol_febuxostat",
            "action_type": "switch_drug",
            "target_drug_es": "Alopurinol",
            "label_es": "Si HLA-B*58:01 positivo: evitar alopurinol y considerar Febuxostat",
            "rationale_es": "Contraindicado en portadores por alto riesgo de SJS/TEN/DRESS.",
            "public_formulary_friendly": False,
            "monitoring_labs": ["Ácido úrico sérico", "Perfil hepático"],
        },
    ],
}


# Frequencies (%) by gene -> CPIC (CC0) biogeographical reference group -> phenotype code
GENE_PHENOTYPE_FREQUENCIES: dict[str, dict[str, dict[str, float]]] = {
    "CYP2C19": {
        "Latino": {"PM": 2.1, "IM": 21.2, "NM": 52.8, "RM": 20.8, "UM": 3.1},
        "European": {"PM": 2.4, "IM": 25.5, "NM": 40.1, "RM": 27.3, "UM": 4.7},
        "East Asian": {"PM": 13.0, "IM": 45.8, "NM": 38.7, "RM": 2.4, "UM": 0.1},
        "Central/South Asian": {"PM": 8.2, "IM": 40.3, "NM": 35.1, "RM": 14.7, "UM": 1.7},
        "African American/Afro-Caribbean": {"PM": 4.1, "IM": 30.5, "NM": 36.8, "RM": 24.2, "UM": 4.4},
        "Sub-Saharan African": {"PM": 3.5, "IM": 28.0, "NM": 37.5, "RM": 26.0, "UM": 5.0},
        "Near Eastern": {"PM": 2.5, "IM": 22.5, "NM": 44.0, "RM": 26.5, "UM": 4.5},
        "American": {"PM": 1.5, "IM": 18.5, "NM": 65.0, "RM": 13.5, "UM": 1.5},
        "Oceanian": {"PM": 27.5, "IM": 47.0, "NM": 22.5, "RM": 2.8, "UM": 0.2},
    },
    "CYP2D6": {
        "Latino": {"PM": 3.2, "IM": 25.8, "NM": 66.2, "UM": 4.8},
        "European": {"PM": 6.5, "IM": 38.0, "NM": 52.0, "UM": 3.5},
        "East Asian": {"PM": 0.9, "IM": 42.1, "NM": 55.6, "UM": 1.4},
        "Central/South Asian": {"PM": 2.8, "IM": 31.2, "NM": 63.5, "UM": 2.5},
        "African American/Afro-Caribbean": {"PM": 2.9, "IM": 37.5, "NM": 54.6, "UM": 5.0},
        "Sub-Saharan African": {"PM": 2.3, "IM": 41.2, "NM": 49.0, "UM": 7.5},
        "Near Eastern": {"PM": 2.7, "IM": 27.3, "NM": 59.0, "UM": 11.0},
        "American": {"PM": 1.8, "IM": 19.2, "NM": 75.5, "UM": 3.5},
        "Oceanian": {"PM": 0.8, "IM": 12.2, "NM": 68.0, "UM": 19.0},
    },
    "CYP2C9": {
        "Latino": {"PM": 1.4, "IM": 21.6, "NM": 77.0},
        "European": {"PM": 2.9, "IM": 31.1, "NM": 66.0},
        "East Asian": {"PM": 0.3, "IM": 7.7, "NM": 92.0},
        "Central/South Asian": {"PM": 2.4, "IM": 27.6, "NM": 70.0},
        "African American/Afro-Caribbean": {"PM": 1.0, "IM": 19.0, "NM": 80.0},
        "Sub-Saharan African": {"PM": 1.2, "IM": 22.8, "NM": 76.0},
        "Near Eastern": {"PM": 2.2, "IM": 28.8, "NM": 69.0},
        "American": {"PM": 0.5, "IM": 11.5, "NM": 88.0},
        "Oceanian": {"PM": 0.4, "IM": 9.6, "NM": 90.0},
    },
    "VKORC1": {
        # rs9923231 (-1639G>A): HIGH=A/A, IM=G/A, NM=G/G
        "Latino": {"HIGH": 17.5, "IM": 48.0, "NM": 34.5},
        "European": {"HIGH": 15.0, "IM": 47.0, "NM": 38.0},
        "East Asian": {"HIGH": 81.0, "IM": 17.5, "NM": 1.5},
        "Central/South Asian": {"HIGH": 3.5, "IM": 27.5, "NM": 69.0},
        "African American/Afro-Caribbean": {"HIGH": 1.5, "IM": 19.0, "NM": 79.5},
        "Sub-Saharan African": {"HIGH": 0.5, "IM": 9.5, "NM": 90.0},
        "Near Eastern": {"HIGH": 22.0, "IM": 49.0, "NM": 29.0},
        "American": {"HIGH": 25.0, "IM": 50.0, "NM": 25.0},
        "Oceanian": {"HIGH": 42.0, "IM": 44.0, "NM": 14.0},
    },
    "SLCO1B1": {
        "Latino": {"PM": 2.1, "IM": 24.4, "NM": 73.5},
        "European": {"PM": 2.7, "IM": 26.8, "NM": 70.5},
        "East Asian": {"PM": 1.6, "IM": 21.9, "NM": 76.5},
        "Central/South Asian": {"PM": 0.6, "IM": 12.4, "NM": 87.0},
        "African American/Afro-Caribbean": {"PM": 0.4, "IM": 9.6, "NM": 90.0},
        "Sub-Saharan African": {"PM": 0.2, "IM": 5.8, "NM": 94.0},
        "Near Eastern": {"PM": 3.0, "IM": 28.0, "NM": 69.0},
        "American": {"PM": 3.5, "IM": 29.5, "NM": 67.0},
        "Oceanian": {"PM": 0.5, "IM": 11.5, "NM": 88.0},
    },
    "ABCG2": {
        # rs2231142 (c.421C>A): PM=A/A, IM=C/A, NM=C/C
        "Latino": {"PM": 2.2, "IM": 23.8, "NM": 74.0},
        "European": {"PM": 1.1, "IM": 18.4, "NM": 80.5},
        "East Asian": {"PM": 9.2, "IM": 42.3, "NM": 48.5},
        "Central/South Asian": {"PM": 1.0, "IM": 17.5, "NM": 81.5},
        "African American/Afro-Caribbean": {"PM": 0.1, "IM": 5.9, "NM": 94.0},
        "Sub-Saharan African": {"PM": 0.05, "IM": 1.95, "NM": 98.0},
        "Near Eastern": {"PM": 0.6, "IM": 12.4, "NM": 87.0},
        "American": {"PM": 3.5, "IM": 29.5, "NM": 67.0},
        "Oceanian": {"PM": 2.5, "IM": 25.0, "NM": 72.5},
    },
    "CYP3A5": {
        "Latino": {"PM": 61.0, "IM": 33.5, "NM": 5.5},
        "European": {"PM": 86.0, "IM": 13.0, "NM": 1.0},
        "East Asian": {"PM": 52.0, "IM": 40.0, "NM": 8.0},
        "Central/South Asian": {"PM": 49.0, "IM": 41.5, "NM": 9.5},
        "African American/Afro-Caribbean": {"PM": 16.0, "IM": 48.0, "NM": 36.0},
        "Sub-Saharan African": {"PM": 12.0, "IM": 45.0, "NM": 43.0},
        "Near Eastern": {"PM": 76.0, "IM": 22.0, "NM": 2.0},
        "American": {"PM": 58.0, "IM": 35.0, "NM": 7.0},
        "Oceanian": {"PM": 45.0, "IM": 43.0, "NM": 12.0},
    },
    "TPMT": {
        "Latino": {"PM": 0.2, "IM": 8.8, "NM": 91.0},
        "European": {"PM": 0.3, "IM": 8.7, "NM": 91.0},
        "East Asian": {"PM": 0.05, "IM": 3.55, "NM": 96.4},
        "Central/South Asian": {"PM": 0.1, "IM": 4.4, "NM": 95.5},
        "African American/Afro-Caribbean": {"PM": 0.4, "IM": 10.6, "NM": 89.0},
        "Sub-Saharan African": {"PM": 0.5, "IM": 12.0, "NM": 87.5},
        "Near Eastern": {"PM": 0.1, "IM": 4.9, "NM": 95.0},
        "American": {"PM": 0.3, "IM": 9.7, "NM": 90.0},
        "Oceanian": {"PM": 0.1, "IM": 4.9, "NM": 95.0},
    },
    "NUDT15": {
        # Critical for LATAM & Indigenous American + Asian ancestry!
        "Latino": {"PM": 0.5, "IM": 9.5, "NM": 90.0},
        "American": {"PM": 1.6, "IM": 20.4, "NM": 78.0},
        "European": {"PM": 0.02, "IM": 0.78, "NM": 99.2},
        "East Asian": {"PM": 1.4, "IM": 19.6, "NM": 79.0},
        "Central/South Asian": {"PM": 0.6, "IM": 13.4, "NM": 86.0},
        "African American/Afro-Caribbean": {"PM": 0.05, "IM": 1.15, "NM": 98.8},
        "Sub-Saharan African": {"PM": 0.02, "IM": 0.48, "NM": 99.5},
        "Near Eastern": {"PM": 0.05, "IM": 1.25, "NM": 98.7},
        "Oceanian": {"PM": 0.3, "IM": 7.7, "NM": 92.0},
    },
    "DPYD": {
        "Latino": {"PM": 0.1, "IM": 3.9, "NM": 96.0},
        "European": {"PM": 0.2, "IM": 6.8, "NM": 93.0},
        "East Asian": {"PM": 0.05, "IM": 1.95, "NM": 98.0},
        "Central/South Asian": {"PM": 0.1, "IM": 4.9, "NM": 95.0},
        "African American/Afro-Caribbean": {"PM": 0.2, "IM": 6.3, "NM": 93.5},
        "Sub-Saharan African": {"PM": 0.3, "IM": 7.2, "NM": 92.5},
        "Near Eastern": {"PM": 0.1, "IM": 4.9, "NM": 95.0},
        "American": {"PM": 0.1, "IM": 3.4, "NM": 96.5},
        "Oceanian": {"PM": 0.1, "IM": 2.9, "NM": 97.0},
    },
    "HLA-B*58:01": {
        "Latino": {"POS": 2.5, "NEG": 97.5},
        "European": {"POS": 1.5, "NEG": 98.5},
        "East Asian": {"POS": 11.5, "NEG": 88.5},
        "Central/South Asian": {"POS": 6.5, "NEG": 93.5},
        "African American/Afro-Caribbean": {"POS": 6.5, "NEG": 93.5},
        "Sub-Saharan African": {"POS": 7.5, "NEG": 92.5},
        "Near Eastern": {"POS": 4.0, "NEG": 96.0},
        "American": {"POS": 1.0, "NEG": 99.0},
        "Oceanian": {"POS": 2.0, "NEG": 98.0},
    },
    "HLA-B*15:02": {
        "Latino": {"POS": 0.2, "NEG": 99.8},
        "European": {"POS": 0.1, "NEG": 99.9},
        "East Asian": {"POS": 7.5, "NEG": 92.5},
        "Central/South Asian": {"POS": 3.5, "NEG": 96.5},
        "African American/Afro-Caribbean": {"POS": 0.2, "NEG": 99.8},
        "Sub-Saharan African": {"POS": 0.1, "NEG": 99.9},
        "Near Eastern": {"POS": 0.2, "NEG": 99.8},
        "American": {"POS": 0.2, "NEG": 99.8},
        "Oceanian": {"POS": 2.5, "NEG": 97.5},
    },
    "HLA-A*31:01": {
        "Latino": {"POS": 6.5, "NEG": 93.5},
        "European": {"POS": 4.0, "NEG": 96.0},
        "East Asian": {"POS": 5.5, "NEG": 94.5},
        "Central/South Asian": {"POS": 4.5, "NEG": 95.5},
        "African American/Afro-Caribbean": {"POS": 1.5, "NEG": 98.5},
        "Sub-Saharan African": {"POS": 1.2, "NEG": 98.8},
        "Near Eastern": {"POS": 3.5, "NEG": 96.5},
        "American": {"POS": 9.5, "NEG": 90.5},
        "Oceanian": {"POS": 1.0, "NEG": 99.0},
    },
    "HLA-B*57:01": {
        "Latino": {"POS": 2.4, "NEG": 97.6},
        "European": {"POS": 5.8, "NEG": 94.2},
        "East Asian": {"POS": 1.5, "NEG": 98.5},
        "Central/South Asian": {"POS": 6.0, "NEG": 94.0},
        "African American/Afro-Caribbean": {"POS": 1.8, "NEG": 98.2},
        "Sub-Saharan African": {"POS": 0.9, "NEG": 99.1},
        "Near Eastern": {"POS": 3.2, "NEG": 96.8},
        "American": {"POS": 1.2, "NEG": 98.8},
        "Oceanian": {"POS": 1.0, "NEG": 99.0},
    },
    "UGT1A1": {
        "Latino": {"PM": 14.0, "IM": 45.0, "NM": 41.0},
        "European": {"PM": 10.5, "IM": 43.5, "NM": 46.0},
        "East Asian": {"PM": 8.0, "IM": 38.0, "NM": 54.0},
        "Central/South Asian": {"PM": 15.0, "IM": 46.0, "NM": 39.0},
        "African American/Afro-Caribbean": {"PM": 19.0, "IM": 47.0, "NM": 34.0},
        "Sub-Saharan African": {"PM": 21.0, "IM": 48.0, "NM": 31.0},
        "Near Eastern": {"PM": 11.5, "IM": 44.5, "NM": 44.0},
        "American": {"PM": 13.0, "IM": 44.0, "NM": 43.0},
        "Oceanian": {"PM": 9.0, "IM": 41.0, "NM": 50.0},
    },
    "CYP2B6": {
        "Latino": {"PM": 10.5, "IM": 41.5, "NM": 48.0},
        "European": {"PM": 6.5, "IM": 36.5, "NM": 57.0},
        "East Asian": {"PM": 3.5, "IM": 28.5, "NM": 68.0},
        "Central/South Asian": {"PM": 14.0, "IM": 44.0, "NM": 42.0},
        "African American/Afro-Caribbean": {"PM": 16.0, "IM": 45.0, "NM": 39.0},
        "Sub-Saharan African": {"PM": 18.0, "IM": 46.0, "NM": 36.0},
        "Near Eastern": {"PM": 9.0, "IM": 39.0, "NM": 52.0},
        "American": {"PM": 11.0, "IM": 42.0, "NM": 47.0},
        "Oceanian": {"PM": 22.0, "IM": 46.0, "NM": 32.0},
    },
    "G6PD": {
        "Latino": {"PM": 2.5, "NM": 97.5},
        "European": {"PM": 1.0, "NM": 99.0},
        "East Asian": {"PM": 4.5, "NM": 95.5},
        "Central/South Asian": {"PM": 5.5, "NM": 94.5},
        "African American/Afro-Caribbean": {"PM": 11.0, "NM": 89.0},
        "Sub-Saharan African": {"PM": 14.0, "NM": 86.0},
        "Near Eastern": {"PM": 7.5, "NM": 92.5},
        "American": {"PM": 1.2, "NM": 98.8},
        "Oceanian": {"PM": 6.0, "NM": 94.0},
    },
    "MT-RNR1": {
        "Latino": {"POS": 0.25, "NEG": 99.75},
        "European": {"POS": 0.2, "NEG": 99.8},
        "East Asian": {"POS": 0.4, "NEG": 99.6},
        "Central/South Asian": {"POS": 0.2, "NEG": 99.8},
        "African American/Afro-Caribbean": {"POS": 0.15, "NEG": 99.85},
        "Sub-Saharan African": {"POS": 0.1, "NEG": 99.9},
        "Near Eastern": {"POS": 0.2, "NEG": 99.8},
        "American": {"POS": 0.2, "NEG": 99.8},
        "Oceanian": {"POS": 0.2, "NEG": 99.8},
    },
    "CYP4F2": {
        "Latino": {"RM": 43.0, "NM": 57.0},
        "European": {"RM": 49.0, "NM": 51.0},
        "East Asian": {"RM": 41.0, "NM": 59.0},
        "Central/South Asian": {"RM": 61.0, "NM": 39.0},
        "African American/Afro-Caribbean": {"RM": 21.0, "NM": 79.0},
        "Sub-Saharan African": {"RM": 17.0, "NM": 83.0},
        "Near Eastern": {"RM": 55.0, "NM": 45.0},
        "American": {"RM": 44.0, "NM": 56.0},
        "Oceanian": {"RM": 38.0, "NM": 62.0},
    },
    "CFTR": {
        "Latino": {"POS": 3.0, "NEG": 97.0},
        "European": {"POS": 4.0, "NEG": 96.0},
        "East Asian": {"POS": 0.5, "NEG": 99.5},
        "Central/South Asian": {"POS": 1.5, "NEG": 98.5},
        "African American/Afro-Caribbean": {"POS": 1.5, "NEG": 98.5},
        "Sub-Saharan African": {"POS": 1.0, "NEG": 99.0},
        "Near Eastern": {"POS": 2.5, "NEG": 97.5},
        "American": {"POS": 2.0, "NEG": 98.0},
        "Oceanian": {"POS": 1.0, "NEG": 99.0},
    },
    "POLG": {
        "Latino": {"POS": 0.2, "NEG": 99.8},
        "European": {"POS": 0.3, "NEG": 99.7},
        "East Asian": {"POS": 0.1, "NEG": 99.9},
        "Central/South Asian": {"POS": 0.2, "NEG": 99.8},
        "African American/Afro-Caribbean": {"POS": 0.1, "NEG": 99.9},
        "Sub-Saharan African": {"POS": 0.1, "NEG": 99.9},
        "Near Eastern": {"POS": 0.2, "NEG": 99.8},
        "American": {"POS": 0.2, "NEG": 99.8},
        "Oceanian": {"POS": 0.1, "NEG": 99.9},
    },
    "F5": {
        "Latino": {"POS": 2.5, "NEG": 97.5},
        "European": {"POS": 5.0, "NEG": 95.0},
        "East Asian": {"POS": 0.2, "NEG": 99.8},
        "Central/South Asian": {"POS": 2.0, "NEG": 98.0},
        "African American/Afro-Caribbean": {"POS": 1.2, "NEG": 98.8},
        "Sub-Saharan African": {"POS": 0.3, "NEG": 99.7},
        "Near Eastern": {"POS": 6.0, "NEG": 94.0},
        "American": {"POS": 1.5, "NEG": 98.5},
        "Oceanian": {"POS": 0.5, "NEG": 99.5},
    },
    "NAT2": {
        "Latino": {"PM": 42.0, "IM": 44.0, "NM": 14.0},
        "European": {"PM": 55.0, "IM": 38.0, "NM": 7.0},
        "East Asian": {"PM": 14.0, "IM": 46.0, "NM": 40.0},
        "Central/South Asian": {"PM": 58.0, "IM": 35.0, "NM": 7.0},
        "African American/Afro-Caribbean": {"PM": 39.0, "IM": 46.0, "NM": 15.0},
        "Sub-Saharan African": {"PM": 36.0, "IM": 47.0, "NM": 17.0},
        "Near Eastern": {"PM": 60.0, "IM": 34.0, "NM": 6.0},
        "American": {"PM": 35.0, "IM": 47.0, "NM": 18.0},
        "Oceanian": {"PM": 20.0, "IM": 48.0, "NM": 32.0},
    },
    "CYP3A4": {
        "Latino": {"PM": 0.3, "IM": 5.7, "NM": 94.0},
        "European": {"PM": 0.5, "IM": 9.5, "NM": 90.0},
        "East Asian": {"PM": 0.1, "IM": 1.9, "NM": 98.0},
        "Central/South Asian": {"PM": 0.2, "IM": 3.8, "NM": 96.0},
        "African American/Afro-Caribbean": {"PM": 0.1, "IM": 2.9, "NM": 97.0},
        "Sub-Saharan African": {"PM": 0.1, "IM": 1.9, "NM": 98.0},
        "Near Eastern": {"PM": 0.4, "IM": 7.6, "NM": 92.0},
        "American": {"PM": 0.2, "IM": 3.8, "NM": 96.0},
        "Oceanian": {"PM": 0.1, "IM": 1.9, "NM": 98.0},
    },
}


@dataclass(frozen=True)
class CuratedCpicPair:
    drug_inn_en: str
    gene: str
    cpic_level: str
    clinical_severity: str  # fatal_toxicity | high_impact | moderate
    guideline_name: str
    guideline_url: str
    risk_by_phenotype: dict[str, str]
    actionable_phenotypes: tuple[str, ...]
    patient_note_efficacy_es: str
    patient_note_exposure_es: str
    clinical_summary_es: str


CURATED_CPIC_PAIRS: list[CuratedCpicPair] = [
    CuratedCpicPair(
        drug_inn_en="omeprazole",
        gene="CYP2C19",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for CYP2C19 and Proton Pump Inhibitors (2021)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-proton-pump-inhibitors-and-cyp2c19/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal", "RM": "efficacy_loss", "UM": "efficacy_loss"},
        actionable_phenotypes=("RM", "UM", "PM", "IM"),
        patient_note_efficacy_es=(
            "En tu población de referencia, aproximadamente un {eff_pct:.1f}% procesa el omeprazol más rápido "
            "de lo habitual (metabolizadores rápidos/ultrarrápidos CYP2C19). En tratamientos cortos como la erradicación "
            "de H. pylori esto puede reducir el control del ácido y favorecer falla terapéutica."
        ),
        patient_note_exposure_es=(
            "Un {exp_pct:.1f}% (lentos/intermedios) lo elimina más lento: en esquemas cortos suele ayudar al control ácido, "
            "pero en uso crónico (>12 semanas) las guías CPIC sugieren valorar reducción de dosis."
        ),
        clinical_summary_es=(
            "Guía CPIC (Nivel A, 2021): en CYP2C19 UM aumentar dosis inicial 100% (y vigilar RM/NM en erradicación H. pylori "
            "o preferir rabeprazol). En PM e IM, reducir dosis de mantenimiento en 50% si el tratamiento es crónico (>12 semanas)."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="esomeprazole",
        gene="CYP2C19",
        cpic_level="FDA/AEMPS PGx",
        clinical_severity="moderate",
        guideline_name="CPIC / FDA & AEMPS Biomarcadores (Esomeprazol · CYP2C19)",
        guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "RM": "efficacy_loss", "UM": "efficacy_loss"},
        actionable_phenotypes=("UM", "RM", "PM"),
        patient_note_efficacy_es=(
            "Aunque esomeprazol depende algo menos de CYP2C19 que omeprazol, un {eff_pct:.1f}% en tu población "
            "(metabolizadores rápidos/ultrarrápidos) puede requerir vigilancia de respuesta en erradicación de H. pylori."
        ),
        patient_note_exposure_es="",
        clinical_summary_es=(
            "Referencia PGx (CPIC/FDA/AEMPS): en CYP2C19 UM considerar aumentar dosis de esomeprazol (50–100% en H. pylori) "
            "y vigilar respuesta clínica. Además inhibe CYP2C19 (evitar con clopidogrel)."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="lansoprazole",
        gene="CYP2C19",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for CYP2C19 and Proton Pump Inhibitors (2021)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-proton-pump-inhibitors-and-cyp2c19/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal", "RM": "efficacy_loss", "UM": "efficacy_loss"},
        actionable_phenotypes=("RM", "UM", "PM", "IM"),
        patient_note_efficacy_es=(
            "Alrededor de un {eff_pct:.1f}% de tu población metaboliza lansoprazol con rapidez (CYP2C19 RM/UM), "
            "lo que puede disminuir su eficacia en erradicación de H. pylori."
        ),
        patient_note_exposure_es=(
            "Un {exp_pct:.1f}% (PM/IM) lo elimina más lento; en usos prolongados (>12 semanas) conviene revisar dosis."
        ),
        clinical_summary_es=(
            "Guía CPIC (Nivel A): CYP2C19 UM presenta riesgo elevado de fracaso terapéutico (aumentar dosis inicial 100%); "
            "en PM/IM considerar reducir dosis 50% en uso crónico."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="pantoprazole",
        gene="CYP2C19",
        cpic_level="A",
        clinical_severity="moderate",
        guideline_name="CPIC Guideline for CYP2C19 and Proton Pump Inhibitors (2021)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-proton-pump-inhibitors-and-cyp2c19/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal", "RM": "efficacy_loss", "UM": "efficacy_loss"},
        actionable_phenotypes=("RM", "UM", "PM", "IM"),
        patient_note_efficacy_es=(
            "Cerca de un {eff_pct:.1f}% en tu población metaboliza pantoprazol más rápido (CYP2C19 RM/UM)."
        ),
        patient_note_exposure_es=(
            "En uso crónico (>12 semanas), un {exp_pct:.1f}% (PM/IM) puede requerir ajuste a la baja."
        ),
        clinical_summary_es=(
            "Guía CPIC (Nivel A): aumentar dosis 100% en CYP2C19 UM para H. pylori o esofagitis; "
            "ventaja clínica: mínima inhibición de CYP2C19 (IBP preferido con clopidogrel)."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="clopidogrel",
        gene="CYP2C19",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for CYP2C19 and Clopidogrel Therapy (2022)",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-clopidogrel-and-cyp2c19/",
        risk_by_phenotype={"PM": "efficacy_loss", "IM": "efficacy_loss", "NM": "normal", "RM": "normal", "UM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es=(
            "El clopidogrel necesita activarse mediante CYP2C19. En tu población, alrededor de un {eff_pct:.1f}% "
            "(metabolizadores lentos o intermedios) lo activa con menor eficiencia, reduciendo su protección frente a coágulos."
        ),
        patient_note_exposure_es="",
        clinical_summary_es=(
            "Guía CPIC (Nivel A, 2022): en CYP2C19 IM y PM (especialmente SCA/PCI) evitar clopidogrel y usar prasugrel o ticagrelor. "
            "Atención a fenoconversión por omeprazol/esomeprazol."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="simvastatin",
        gene="SLCO1B1",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for Statins and SLCO1B1, ABCG2, CYP2C9 (2022)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-statins/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Alrededor de un {exp_pct:.1f}% de tu población porta variantes en el transportador hepático SLCO1B1 "
            "que elevan el nivel de simvastatina y el riesgo de dolor o lesión muscular."
        ),
        clinical_summary_es=(
            "Guía CPIC Estatinas (2022, Nivel A): en función disminuida o pobre de SLCO1B1 evitar simvastatina "
            "(o limitar estrictamente) y preferir rosuvastatina o pravastatina."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="atorvastatin",
        gene="SLCO1B1",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for Statins and SLCO1B1, ABCG2, CYP2C9 (2022)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-statins/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Cerca de un {exp_pct:.1f}% en tu población presenta función reducida del transportador SLCO1B1, "
            "lo que aumenta el riesgo de molestias musculares, sobre todo en dosis altas (≥40 mg) o con interacciones CYP3A4."
        ),
        clinical_summary_es=(
            "Guía CPIC Estatinas (2022, Nivel A): en SLCO1B1 función pobre/disminuida considerar dosis ≤20–40 mg "
            "o estatina alternativa; riesgo fuertemente potenciado por inhibidores CYP3A4/OATP1B1 (ej. claritromicina)."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="rosuvastatin",
        gene="SLCO1B1",
        cpic_level="A",
        clinical_severity="moderate",
        guideline_name="CPIC Guideline for Statins and SLCO1B1, ABCG2, CYP2C9 (2022)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-statins/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Aproximadamente un {exp_pct:.1f}% presenta función reducida de SLCO1B1; vigilar dolores musculares en dosis altas."
        ),
        clinical_summary_es=(
            "Guía CPIC Estatinas (2022, Nivel A): evaluar conjuntamente SLCO1B1 y ABCG2; iniciar con ≤20 mg si hay función pobre."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="rosuvastatin",
        gene="ABCG2",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for Statins and SLCO1B1, ABCG2, CYP2C9 (2022)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-statins/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Alrededor de un {exp_pct:.1f}% en tu población porta variantes en el transportador ABCG2 (c.421C>A), "
            "que duplican la exposición a rosuvastatina y sugieren usar dosis iniciales más bajas."
        ),
        clinical_summary_es=(
            "Guía CPIC Estatinas (2022, Nivel A): en función pobre de ABCG2 iniciar rosuvastatina ≤20 mg y considerar alternativa si se requiere mayor potencia."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="pravastatin",
        gene="SLCO1B1",
        cpic_level="A",
        clinical_severity="moderate",
        guideline_name="CPIC Guideline for Statins and SLCO1B1, ABCG2, CYP2C9 (2022)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-statins/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal"},
        actionable_phenotypes=("PM",),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Un {exp_pct:.1f}% estimado tiene función pobre en SLCO1B1, sugiriendo limitar dosis altas (≤40 mg)."
        ),
        clinical_summary_es=(
            "Guía CPIC Estatinas (2022, Nivel A): en SLCO1B1 función pobre limitar pravastatina a ≤40 mg/día."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="codeine",
        gene="CYP2D6",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Opioids and CYP2D6 (2021)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-codeine-therapy-in-the-context-of-cytochrome-p450-2d6-cyp2d6-genotype/",
        risk_by_phenotype={"PM": "efficacy_loss", "IM": "normal", "NM": "normal", "UM": "increased_exposure"},
        actionable_phenotypes=("UM", "PM"),
        patient_note_efficacy_es=(
            "La codeína necesita CYP2D6 para convertirse en morfina: cerca de un {eff_pct:.1f}% (metabolizadores lentos PM) "
            "no obtiene alivio suficiente del dolor."
        ),
        patient_note_exposure_es=(
            "Alerta crítica: cerca de un {exp_pct:.1f}% son metabolizadores ultrarrápidos (UM) de CYP2D6 y pueden sufrir "
            "somnolencia extrema o depresión respiratoria grave incluso con dosis habituales."
        ),
        clinical_summary_es=(
            "Guía CPIC Opioides (Nivel A, 2021): evitar codeína en CYP2D6 UM (toxicidad fatal) y PM (ineficacia); en IM usar dosis estándar con vigilancia."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="tramadol",
        gene="CYP2D6",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Opioids and CYP2D6 (2021)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-codeine-therapy-in-the-context-of-cytochrome-p450-2d6-cyp2d6-genotype/",
        risk_by_phenotype={"PM": "efficacy_loss", "IM": "normal", "NM": "normal", "UM": "increased_exposure"},
        actionable_phenotypes=("UM", "PM"),
        patient_note_efficacy_es=(
            "Tramadol depende de CYP2D6 para su principal efecto analgésico: cerca de un {eff_pct:.1f}% (PM) "
            "tiene menor alivio (y el riesgo se dispara si se combina con inhibidores de CYP2D6 como fluoxetina)."
        ),
        patient_note_exposure_es=(
            "Cerca de un {exp_pct:.1f}% son metabolizadores ultrarrápidos (UM), con riesgo de toxicidad opioide intensa."
        ),
        clinical_summary_es=(
            "Guía CPIC Opioides (Nivel A, 2021): evitar tramadol en CYP2D6 UM y PM; vigilar respuesta en IM y evitar inhibidores fuertes de CYP2D6."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="escitalopram",
        gene="CYP2C19",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for SSRIs and CYP2D6/CYP2C19 (2023)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-ssri-and-snri-antidepressants/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "RM": "normal", "UM": "efficacy_loss"},
        actionable_phenotypes=("PM", "UM"),
        patient_note_efficacy_es=(
            "Un {eff_pct:.1f}% estimado (CYP2C19 UM) elimina escitalopram muy rápido, lo que puede reducir su efecto."
        ),
        patient_note_exposure_es=(
            "Un {exp_pct:.1f}% estimado es metabolizador lento (PM), con mayor concentración en sangre y riesgo de prolongación del intervalo QT."
        ),
        clinical_summary_es=(
            "Guía CPIC ISRS (2023, Nivel A): en CYP2C19 PM reducir dosis 50% o elegir alternativa; en UM elegir alternativa. En RM iniciar con dosis estándar."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="citalopram",
        gene="CYP2C19",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for SSRIs and CYP2D6/CYP2C19 (2023)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-ssri-and-snri-antidepressants/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "RM": "normal", "UM": "efficacy_loss"},
        actionable_phenotypes=("PM", "UM"),
        patient_note_efficacy_es=(
            "Un {eff_pct:.1f}% estimado (CYP2C19 UM) elimina citalopram muy rápido."
        ),
        patient_note_exposure_es=(
            "Un {exp_pct:.1f}% estimado es metabolizador lento (PM), elevando el riesgo de prolongación del intervalo QT cardíaco."
        ),
        clinical_summary_es=(
            "Guía CPIC ISRS (2023, Nivel A): en CYP2C19 PM limitar dosis (reducción 50% / máx 20 mg) o cambiar fármaco; en UM considerar alternativa."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="sertraline",
        gene="CYP2C19",
        cpic_level="A",
        clinical_severity="moderate",
        guideline_name="CPIC Guideline for SSRIs and CYP2D6/CYP2C19 (2023)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-ssri-and-snri-antidepressants/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "RM": "normal", "UM": "normal"},
        actionable_phenotypes=("PM",),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Un {exp_pct:.1f}% estimado (CYP2C19 PM) puede tener más efectos adversos iniciales (náuseas/somnolencia) y beneficiarse de iniciar con dosis baja."
        ),
        clinical_summary_es=(
            "Guía CPIC ISRS (2023, Nivel A): en CYP2C19 PM iniciar con menor dosis y titulación lenta, o elegir alternativa."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="paroxetine",
        gene="CYP2D6",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for SSRIs and CYP2D6/CYP2C19 (2023)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-ssri-and-snri-antidepressants/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "efficacy_loss"},
        actionable_phenotypes=("PM", "UM"),
        patient_note_efficacy_es="Un {eff_pct:.1f}% (CYP2D6 UM) puede tener niveles bajos y falla terapéutica con paroxetina.",
        patient_note_exposure_es="Un {exp_pct:.1f}% (CYP2D6 PM) acumula más medicamento y presenta más efectos adversos.",
        clinical_summary_es="Guía CPIC ISRS (2023, Nivel A): en CYP2D6 UM elegir alternativa; en PM considerar alternativa o reducir dosis inicial en 50%.",
    ),
    CuratedCpicPair(
        drug_inn_en="venlafaxine",
        gene="CYP2D6",
        cpic_level="B",
        clinical_severity="moderate",
        guideline_name="CPIC & FDA Table of PGx Associations (Venlafaxina · CYP2D6, 2023)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-ssri-and-snri-antidepressants/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "normal"},
        actionable_phenotypes=("PM",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Un {exp_pct:.1f}% (CYP2D6 PM) puede experimentar más efectos adversos cardiovasculares/gastrointestinales o menor tolerancia.",
        clinical_summary_es="CPIC 2023 / FDA PGx: en CYP2D6 PM considerar antidepresivo alternativo o monitorear presión arterial y tolerabilidad.",
    ),
    CuratedCpicPair(
        drug_inn_en="amitriptyline",
        gene="CYP2D6",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for Tricyclic Antidepressants and CYP2D6/CYP2C19",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-tricyclic-antidepressants-and-cyp2d6-and-cyp2c19/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal", "UM": "efficacy_loss"},
        actionable_phenotypes=("PM", "IM", "UM"),
        patient_note_efficacy_es="Un {eff_pct:.1f}% (CYP2D6 UM) elimina amitriptilina muy rápido y puede tener menor eficacia.",
        patient_note_exposure_es="Un {exp_pct:.1f}% (CYP2D6 PM/IM) acumula más medicamento, elevando sedación, boca seca, caídas y riesgo cardíaco.",
        clinical_summary_es="Guía CPIC Tricíclicos (Nivel A, gen dual CYP2D6+CYP2C19): evitar en CYP2D6 PM/UM o ajustar (-25% IM, -50% PM si imprescindible).",
    ),
    CuratedCpicPair(
        drug_inn_en="amitriptyline",
        gene="CYP2C19",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for Tricyclic Antidepressants and CYP2D6/CYP2C19",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-tricyclic-antidepressants-and-cyp2d6-and-cyp2c19/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "RM": "efficacy_loss", "UM": "efficacy_loss"},
        actionable_phenotypes=("PM", "RM", "UM"),
        patient_note_efficacy_es="Un {eff_pct:.1f}% (CYP2C19 RM/UM) transforma amitriptilina rápido en nortriptilina, cambiando el perfil de respuesta/efectos.",
        patient_note_exposure_es="Un {exp_pct:.1f}% (CYP2C19 PM) acumula amitriptilina; combinar información con CYP2D6.",
        clinical_summary_es="Guía CPIC Tricíclicos (Nivel A): en CYP2C19 PM reducir dosis inicial 50% o elegir alternativa; en RM/UM considerar alternativa por metabolismo acelerado a nortriptilina.",
    ),
    CuratedCpicPair(
        drug_inn_en="metoprolol",
        gene="CYP2D6",
        cpic_level="FDA/AEMPS PGx",
        clinical_severity="moderate",
        guideline_name="FDA Table of PGx Associations / AEMPS Biomarcadores (Metoprolol · CYP2D6)",
        guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal", "UM": "efficacy_loss"},
        actionable_phenotypes=("PM", "IM", "UM"),
        patient_note_efficacy_es="Un {eff_pct:.1f}% (CYP2D6 UM) puede notar menor control de frecuencia cardíaca o presión.",
        patient_note_exposure_es="En metabolizadores lentos (PM, ~{exp_pct:.1f}% incluyendo IM) puede presentarse pulso más lento (bradicardia) y fatiga.",
        clinical_summary_es="FDA Table of PGx Associations / AEMPS MUH 16/2024: en CYP2D6 PM reducir dosis máxima a 25% y titular lento (riesgo de bradicardia); en UM vigilar eficacia o elegir bisoprolol/atenolol.",
    ),
    CuratedCpicPair(
        drug_inn_en="risperidone",
        gene="CYP2D6",
        cpic_level="FDA/AEMPS PGx",
        clinical_severity="high_impact",
        guideline_name="FDA Table of PGx Associations / AEMPS Biomarcadores (Risperidona · CYP2D6)",
        guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "efficacy_loss"},
        actionable_phenotypes=("PM", "UM"),
        patient_note_efficacy_es="Un {eff_pct:.1f}% (CYP2D6 UM) puede presentar menor eficacia terapéutica.",
        patient_note_exposure_es="Un {exp_pct:.1f}% (CYP2D6 PM) tiene mayor riesgo de rigidez muscular, temblor o sedación.",
        clinical_summary_es="FDA PGx / AEMPS MUH 16/2024: en CYP2D6 PM reducir dosis a 67% (50% si aparecen efectos extrapiramidales); en UM considerar alternativa.",
    ),
    CuratedCpicPair(
        drug_inn_en="warfarin",
        gene="CYP2C9",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Warfarin and CYP2C9/VKORC1/CYP4F2",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-warfarin-and-cyp2c9-and-vkorc1/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Alrededor de un {exp_pct:.1f}% en tu población metaboliza la warfarina más lento por CYP2C9 (PM/IM), "
            "requiriendo dosis más bajas y vigilancia estrecha del INR para prevenir sangrados."
        ),
        clinical_summary_es=(
            "Guía CPIC Warfarina (Nivel A): variantes CYP2C9 (*2, *3, *5, *6, *8, *11) reducen aclaramiento de S-warfarina "
            "y exigen dosificación guiada junto con VKORC1."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="warfarin",
        gene="VKORC1",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Warfarin and CYP2C9/VKORC1/CYP4F2",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-warfarin-and-cyp2c9-and-vkorc1/",
        risk_by_phenotype={"HIGH": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("HIGH", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Cerca de un {exp_pct:.1f}% en tu población tiene sensibilidad aumentada en VKORC1 (-1639G>A), "
            "lo que explica por qué muchas personas necesitan dosis más bajas de warfarina al inicio."
        ),
        clinical_summary_es=(
            "Guía CPIC Warfarina (Nivel A): VKORC1 rs9923231 explica la mayor fracción de variabilidad de dosis de warfarina; combinar con CYP2C9 y algoritmos IWPC/Gage."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="acenocoumarol",
        gene="CYP2C9",
        cpic_level="FDA/AEMPS PGx",
        clinical_severity="fatal_toxicity",
        guideline_name="AEMPS Base de Biomarcadores (MUH 16/2024) / SEFF (Acenocumarol · CYP2C9/VKORC1)",
        guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Alrededor de un {exp_pct:.1f}% en tu población elimina el acenocumarol (Sintrom) más lento por CYP2C9, "
            "lo que aumenta la sensibilidad al anticoagulante y el riesgo de INR elevado."
        ),
        clinical_summary_es=(
            "Base de Biomarcadores AEMPS (MUH 16/2024) / Cartera Común SNS España: CYP2C9 *2/*3 reducen aclaramiento de acenocumarol; reducir dosis inicial y estrechar controles de INR."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="acenocoumarol",
        gene="VKORC1",
        cpic_level="FDA/AEMPS PGx",
        clinical_severity="fatal_toxicity",
        guideline_name="AEMPS Base de Biomarcadores (MUH 16/2024) / SEFF (Acenocumarol · CYP2C9/VKORC1)",
        guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
        risk_by_phenotype={"HIGH": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("HIGH", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Cerca de un {exp_pct:.1f}% en España y Latinoamérica presenta variantes de mayor sensibilidad en VKORC1, "
            "requiriendo dosis iniciales más bajas de Sintrom y controles tempranos de INR."
        ),
        clinical_summary_es=(
            "Base de Biomarcadores AEMPS (MUH 16/2024) / SEFF: en VKORC1 A/A reducir dosis inicial de acenocumarol ~40–50% y vigilar INR estrechamente durante las primeras semanas."
        ),
    ),
    CuratedCpicPair(
        drug_inn_en="celecoxib",
        gene="CYP2C9",
        cpic_level="A",
        clinical_severity="moderate",
        guideline_name="CPIC Guideline for NSAIDs and CYP2C9 (2020)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-nsaids-based-on-cyp2c9-genotype/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Cerca de un {exp_pct:.1f}% (CYP2C9 PM/IM) elimina celecoxib más lento, aumentando el riesgo gástrico y renal en uso continuo.",
        clinical_summary_es="Guía CPIC AINE (2020, Nivel A): en CYP2C9 PM iniciar con 25–50% de la dosis mínima o elegir alternativa no dependiente de CYP2C9.",
    ),
    CuratedCpicPair(
        drug_inn_en="ibuprofen",
        gene="CYP2C9",
        cpic_level="A",
        clinical_severity="moderate",
        guideline_name="CPIC Guideline for NSAIDs and CYP2C9 (2020)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-nsaids-based-on-cyp2c9-genotype/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal"},
        actionable_phenotypes=("PM",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Un {exp_pct:.1f}% estimado (CYP2C9 PM) elimina ibuprofeno más lento, elevando el riesgo gástrico y renal si se toma varios días.",
        clinical_summary_es="Guía CPIC AINE (2020, Nivel A): en CYP2C9 PM iniciar con 25–50% de la dosis más baja recomendada.",
    ),
    CuratedCpicPair(
        drug_inn_en="meloxicam",
        gene="CYP2C9",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for NSAIDs and CYP2C9 (2020)",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-nsaids-based-on-cyp2c9-genotype/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Alrededor de un {exp_pct:.1f}% (CYP2C9 PM/IM) acumula meloxicam por más tiempo, aumentando riesgo digestivo y renal.",
        clinical_summary_es="Guía CPIC AINE (2020, Nivel A): evitar meloxicam en CYP2C9 PM (vida media muy prolongada); en IM iniciar con 50% de la dosis más baja.",
    ),
    CuratedCpicPair(
        drug_inn_en="voriconazole",
        gene="CYP2C19",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for Voriconazole and CYP2C19",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-voriconazole-and-cyp2c19/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "RM": "efficacy_loss", "UM": "efficacy_loss"},
        actionable_phenotypes=("RM", "UM", "PM"),
        patient_note_efficacy_es="Cerca de un {eff_pct:.1f}% (CYP2C19 RM/UM) elimina voriconazol muy rápido, con alto riesgo de niveles insuficientes.",
        patient_note_exposure_es="Cerca de un {exp_pct:.1f}% (CYP2C19 PM) acumula niveles elevados con riesgo de toxicidad visual, neurológica o hepática.",
        clinical_summary_es="Guía CPIC Voriconazol (Nivel A): elegir antifúngico alternativo en CYP2C19 UM, RM y PM, o realizar monitoreo terapéutico (TDM) estricto.",
    ),
    CuratedCpicPair(
        drug_inn_en="tamoxifen",
        gene="CYP2D6",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Tamoxifen and CYP2D6",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-tamoxifen-based-on-cyp2d6-genotype/",
        risk_by_phenotype={"PM": "efficacy_loss", "IM": "efficacy_loss", "NM": "normal", "UM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="Alrededor de un {eff_pct:.1f}% (CYP2D6 PM/IM) activa tamoxifeno con menor eficiencia; además es clave evitar inhibidores de CYP2D6.",
        patient_note_exposure_es="",
        clinical_summary_es="Guía CPIC Tamoxifeno (Nivel A): en CYP2D6 PM/IM considerar inhibidor de aromatasa (si posmenopáusica) o ajuste; evitar inhibidores fuertes/moderados de CYP2D6.",
    ),
    CuratedCpicPair(
        drug_inn_en="tacrolimus",
        gene="CYP3A5",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for Tacrolimus and CYP3A5",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-tacrolimus-and-cyp3a5/",
        risk_by_phenotype={"PM": "normal", "IM": "efficacy_loss", "NM": "efficacy_loss"},
        actionable_phenotypes=("IM", "NM"),
        patient_note_efficacy_es="Alrededor de un {eff_pct:.1f}% en tu población expresa CYP3A5 y procesa tacrolimus más rápido, requiriendo dosis iniciales más altas y controles estrechos de niveles.",
        patient_note_exposure_es="",
        clinical_summary_es="Guía CPIC Tacrolimus (Nivel A): expresores de CYP3A5 (*1/*1 o *1/*3) requieren 1.5–2x la dosis estándar inicial guiada por TDM.",
    ),
    CuratedCpicPair(
        drug_inn_en="azathioprine",
        gene="TPMT",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Thiopurines and TPMT/NUDT15",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-thiopurines-and-tpmt/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Cerca de un {exp_pct:.1f}% tiene actividad reducida o ausente de TPMT, con alto riesgo de caída severa de defensas (mielosupresión). Las guías recomiendan testeo previo.",
        clinical_summary_es="Guía CPIC Tiopurinas (Nivel A): evaluar TPMT y NUDT15 antes de iniciar; reducir dosis inicial 30–80% en IM y evitar/reducir 10x en PM.",
    ),
    CuratedCpicPair(
        drug_inn_en="azathioprine",
        gene="NUDT15",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Thiopurines and TPMT/NUDT15 (Update)",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-thiopurines-and-tpmt/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Especialmente relevante en Latinoamérica: cerca de un {exp_pct:.1f}% (hasta ~22% en ancestría indígena americana) "
            "porta variantes en NUDT15 que elevan el riesgo de toxicidad hematológica grave por azatioprina."
        ),
        clinical_summary_es="Guía CPIC Tiopurinas (Nivel A): NUDT15*3 es un biomarcador crítico en poblaciones latinoamericanas e indígenas americanas; reducir dosis en IM y evitar en PM.",
    ),
    CuratedCpicPair(
        drug_inn_en="mercaptopurine",
        gene="TPMT",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Thiopurines and TPMT/NUDT15",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-thiopurines-and-tpmt/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Un {exp_pct:.1f}% estimado tiene menor actividad TPMT, con riesgo grave de baja de glóbulos blancos.",
        clinical_summary_es="Guía CPIC Tiopurinas (Nivel A): ajustar dosis según TPMT y NUDT15 antes de iniciar mercaptopurina.",
    ),
    CuratedCpicPair(
        drug_inn_en="mercaptopurine",
        gene="NUDT15",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Thiopurines and TPMT/NUDT15",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-thiopurines-and-tpmt/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Especialmente relevante en Latinoamérica (~{exp_pct:.1f}%): variantes NUDT15 causan mielosupresión severa si no se reduce la dosis.",
        clinical_summary_es="Guía CPIC Tiopurinas (Nivel A): NUDT15 IM requiere reducción 30–80%; en PM reducir a 10 mg/m²/semana o evitar.",
    ),
    CuratedCpicPair(
        drug_inn_en="capecitabine",
        gene="DPYD",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC / EMA / AEMPS Guideline for Fluoropyrimidines and DPYD",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-fluoropyrimidines-and-dpyd/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Alerta prioritaria: aunque afecta a un {exp_pct:.1f}% estimado, una deficiencia en DPYD puede causar toxicidad grave y temprana "
            "(diarrea severa, llagas bucales, baja de defensas). La EMA/AEMPS y CPIC recomiendan examen DPYD previo al inicio."
        ),
        clinical_summary_es="Guía CPIC / AEMPS-EMA (Nivel A, testeo pre-tratamiento recomendado): reducir dosis 50% en DPYD IM y evitar fluoropirimidinas en DPYD PM.",
    ),
    CuratedCpicPair(
        drug_inn_en="fluorouracil",
        gene="DPYD",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC / EMA / AEMPS Guideline for Fluoropyrimidines and DPYD",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-fluoropyrimidines-and-dpyd/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Alerta prioritaria (~{exp_pct:.1f}%): una deficiencia en DPYD eleva fuertemente el riesgo de toxicidad grave; se recomienda testeo DPYD previo.",
        clinical_summary_es="Guía CPIC / EMA (Nivel A): reducir dosis 50% en DPYD IM y evitar en DPYD PM.",
    ),
    CuratedCpicPair(
        drug_inn_en="allopurinol",
        gene="HLA-B*58:01",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Allopurinol and HLA-B*58:01",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-allopurinol-and-hla-b/",
        risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
        actionable_phenotypes=("POS",),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Alerta cutánea grave: en tu población, cerca de un {exp_pct:.1f}% porta el marcador HLA-B*58:01 "
            "(más frecuente en ancestría asiática y afrodescendiente), que se asocia a reacciones cutáneas graves al inicio de alopurinol."
        ),
        clinical_summary_es="Guía CPIC Alopurinol (Nivel A): contraindicado en portadores HLA-B*58:01 (riesgo de SJS/TEN/DRESS); elegir febuxostat u otra alternativa.",
    ),
    CuratedCpicPair(
        drug_inn_en="carbamazepine",
        gene="HLA-A*31:01",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Carbamazepine/Oxcarbazepine and HLA-B*15:02 / HLA-A*31:01",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-carbamazepine-and-hla-b/",
        risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
        actionable_phenotypes=("POS",),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "En Latinoamérica y España, cerca de un {exp_pct:.1f}% porta el marcador HLA-A*31:01, "
            "asociado a reacciones alérgicas cutáneas graves (DRESS/SJS) al iniciar carbamazepina."
        ),
        clinical_summary_es="Guía CPIC Carbamazepina (Nivel A): en portadores HLA-A*31:01 sin uso previo, evitar carbamazepina y elegir anticonvulsivante alternativo.",
    ),
    CuratedCpicPair(
        drug_inn_en="carbamazepine",
        gene="HLA-B*15:02",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Carbamazepine/Oxcarbazepine and HLA-B*15:02 / HLA-A*31:01",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-carbamazepine-and-hla-b/",
        risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
        actionable_phenotypes=("POS",),
        patient_note_efficacy_es="",
        patient_note_exposure_es=(
            "Aunque poco frecuente en Europa/LATAM (~{exp_pct:.1f}%), el marcador HLA-B*15:02 (frecuente en ancestría asiática) "
            "conlleva un riesgo muy alto de síndrome de Stevens-Johnson; la FDA exige tamizaje en pacientes de riesgo."
        ),
        clinical_summary_es="Guía CPIC / FDA Boxed Warning (Nivel A): contraindicada en portadores HLA-B*15:02 por riesgo fatal de SJS/TEN.",
    ),
    CuratedCpicPair(
        drug_inn_en="phenytoin",
        gene="CYP2C9",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for Phenytoin and CYP2C9/HLA-B",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-phenytoin-and-cyp2c9-and-hla-b/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Aproximadamente un {exp_pct:.1f}% (CYP2C9 PM/IM) elimina fenitoína más lento, elevando el riesgo de mareo, inestabilidad y toxicidad neurológica.",
        clinical_summary_es="Guía CPIC Fenitoína (Nivel A): reducir dosis de mantenimiento 25% (IM) a 50% (PM) y monitorear niveles séricos.",
    ),
    CuratedCpicPair(
        drug_inn_en="phenytoin",
        gene="HLA-B*15:02",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for Phenytoin and CYP2C9/HLA-B",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-phenytoin-and-cyp2c9-and-hla-b/",
        risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
        actionable_phenotypes=("POS",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Portadores del marcador HLA-B*15:02 (~{exp_pct:.1f}% en tu referencia; mayor en ancestría asiática) tienen alto riesgo de reacción cutánea grave (SJS/TEN).",
        clinical_summary_es="Guía CPIC Fenitoína (Nivel A): evitar fenitoína/fosfenitoína en portadores HLA-B*15:02.",
    ),
    CuratedCpicPair(
        drug_inn_en="ondansetron",
        gene="CYP2D6",
        cpic_level="A",
        clinical_severity="moderate",
        guideline_name="CPIC Guideline for Ondansetron/Tropisetron and CYP2D6",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-ondansetron-and-tropisetron-based-on-cyp2d6-genotype/",
        risk_by_phenotype={"PM": "normal", "IM": "normal", "NM": "normal", "UM": "efficacy_loss"},
        actionable_phenotypes=("UM",),
        patient_note_efficacy_es="Cerca de un {eff_pct:.1f}% (CYP2D6 UM) elimina ondansetrón muy rápido, pudiendo notar menor control de náuseas/vómitos.",
        patient_note_exposure_es="",
        clinical_summary_es="Guía CPIC Ondansetrón (Nivel A): en CYP2D6 UM seleccionar antiemético alternativo no dependiente de CYP2D6 (ej. granisetrón).",
    ),
    CuratedCpicPair(
        drug_inn_en="abacavir",
        gene="HLA-B*57:01",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC / AEMPS Guideline for Abacavir and HLA-B*57:01",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-abacavir-and-hla-b/",
        risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
        actionable_phenotypes=("POS",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Tamizaje obligatorio antes de iniciar: alrededor de un {exp_pct:.1f}% porta HLA-B*57:01, lo que conlleva alto riesgo de reacción de hipersensibilidad grave con abacavir.",
        clinical_summary_es="Guía CPIC / AEMPS (Nivel A): test HLA-B*57:01 obligatorio previo al inicio; abacavir está estrictamente contraindicado en portadores positivos.",
    ),
    CuratedCpicPair(
        drug_inn_en="irinotecan",
        gene="UGT1A1",
        cpic_level="FDA/AEMPS PGx",
        clinical_severity="high_impact",
        guideline_name="AEMPS Biomarcadores (MUH 16/2024) / FDA PGx (Irinotecán · UGT1A1)",
        guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal"},
        actionable_phenotypes=("PM",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Alrededor de un {exp_pct:.1f}% (UGT1A1 PM, ej. *28/*28) elimina más lento el metabolito activo SN-38 de irinotecán, elevando el riesgo de neutropenia y diarrea intensa.",
        clinical_summary_es="AEMPS MUH 16/2024 / FDA PGx: reducir dosis inicial de irinotecán un 30% en UGT1A1 PM (*28/*28) cuando se indican dosis ≥180 mg/m².",
    ),
    CuratedCpicPair(
        drug_inn_en="atazanavir",
        gene="UGT1A1",
        cpic_level="A",
        clinical_severity="moderate",
        guideline_name="CPIC Guideline for Atazanavir and UGT1A1",
        guideline_url="https://cpicpgx.org/guidelines/guideline-for-atazanavir-and-ugt1a1/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal"},
        actionable_phenotypes=("PM",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Aproximadamente un {exp_pct:.1f}% (UGT1A1 PM) puede desarrollar bilirrubina elevada e ictericia visible (inofensiva pero molesta) con atazanavir.",
        clinical_summary_es="Guía CPIC Atazanavir (Nivel A): en UGT1A1 PM considerar antirretroviral alternativo si la ictericia compromete la adherencia.",
    ),
    CuratedCpicPair(
        drug_inn_en="efavirenz",
        gene="CYP2B6",
        cpic_level="A",
        clinical_severity="high_impact",
        guideline_name="CPIC Guideline for Efavirenz and CYP2B6",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-efavirenz-based-on-cyp2b6-genotype/",
        risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM", "IM"),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Cerca de un {exp_pct:.1f}% (CYP2B6 PM/IM) acumula más efavirenz, aumentando el riesgo de mareos, sueños intensos o toxicidad del sistema nervioso central.",
        clinical_summary_es="Guía CPIC Efavirenz (Nivel A): considerar reducción de dosis inicial (400 mg en IM; 200–400 mg en PM) o régimen alternativo para prevenir neurotoxicidad.",
    ),
    CuratedCpicPair(
        drug_inn_en="primaquine",
        gene="G6PD",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC / WHO Guideline for Primaquine/Tafenoquine and G6PD",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-g6pd/",
        risk_by_phenotype={"PM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Alerta de hemólisis (~{exp_pct:.1f}% en tu referencia; mayor en ancestría afrodescendiente/mediterránea): la deficiencia de G6PD puede desencadenar anemia hemolítica aguda grave con primaquina.",
        clinical_summary_es="Guía CPIC / OMS G6PD (Nivel A): determinar estado G6PD antes de iniciar primaquina a dosis estándar; evitar o usar pauta semanal supervisada en deficiencia.",
    ),
    CuratedCpicPair(
        drug_inn_en="dapsone",
        gene="G6PD",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC Guideline for G6PD Deficiency and Oxidant Drugs",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-g6pd/",
        risk_by_phenotype={"PM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Cerca de un {exp_pct:.1f}% en tu población puede presentar deficiencia de G6PD, elevando el riesgo de destrucción aguda de glóbulos rojos (hemólisis) con dapsona.",
        clinical_summary_es="Guía CPIC / AEMPS G6PD: evaluar actividad G6PD previo a dapsona y evitar en deficiencia confirmada.",
    ),
    CuratedCpicPair(
        drug_inn_en="gentamicin",
        gene="MT-RNR1",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC / AEMPS Guideline for Aminoglycosides and MT-RNR1",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-aminoglycosides-and-mt-rnr1/",
        risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
        actionable_phenotypes=("POS",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Aunque poco frecuente (~{exp_pct:.2f}%), portar una variante MT-RNR1 conlleva un riesgo muy alto de pérdida auditiva permanente incluso tras dosis habituales de gentamicina.",
        clinical_summary_es="Guía CPIC / AEMPS MT-RNR1 (Nivel A): evitar aminoglucósidos en portadores de variantes de riesgo MT-RNR1 (m.1555A>G / m.1494C>T) salvo urgencia vital sin alternativa.",
    ),
    CuratedCpicPair(
        drug_inn_en="amikacin",
        gene="MT-RNR1",
        cpic_level="A",
        clinical_severity="fatal_toxicity",
        guideline_name="CPIC / AEMPS Guideline for Aminoglycosides and MT-RNR1",
        guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-aminoglycosides-and-mt-rnr1/",
        risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
        actionable_phenotypes=("POS",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="Aunque rara (~{exp_pct:.2f}%), la variante mitocondrial MT-RNR1 predispone a pérdida auditiva irreversible con amikacina.",
        clinical_summary_es="Guía CPIC / AEMPS MT-RNR1 (Nivel A): evitar amikacina en portadores de variantes de riesgo MT-RNR1 salvo ausencia de alternativa eficaz.",
    ),
    CuratedCpicPair(
        drug_inn_en="phenazopyridine",
        gene="G6PD",
        cpic_level="FDA/AEMPS PGx",
        clinical_severity="moderate",
        guideline_name="FDA SPL / Precaución G6PD (Fenazopiridina · CPIC 2022 bajo riesgo)",
        guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
        risk_by_phenotype={"PM": "increased_exposure", "NM": "normal"},
        actionable_phenotypes=("PM",),
        patient_note_efficacy_es="",
        patient_note_exposure_es="En personas con deficiencia severa de G6PD (~{exp_pct:.1f}% en tu referencia), fenazopiridina tiene precaución en ficha técnica; usar máximo 2 días y consultar ante orina oscura o piel amarilla.",
        clinical_summary_es="FDA SPL / AEMPS precaución (CPIC 2022 reclasificó riesgo bajo-nulo en dosis habituales): limitar fenazopiridina a ≤48 h y vigilar signos de hemólisis o metahemoglobinemia en deficiencia severa de G6PD.",
    ),
]


def _extend_dedup_cpic(extra_pairs: list[CuratedCpicPair]) -> None:
    seen = {(p.drug_inn_en.lower(), p.gene.upper()) for p in CURATED_CPIC_PAIRS}
    for p in extra_pairs:
        key = (p.drug_inn_en.lower(), p.gene.upper())
        if key not in seen:
            seen.add(key)
            CURATED_CPIC_PAIRS.append(p)


def _apply_v110_cpic_expansion() -> None:
    from app.data.vademecum_expansion_v110 import build_extra_cpic_pairs_v110

    _extend_dedup_cpic(build_extra_cpic_pairs_v110(CuratedCpicPair))


def _apply_v120_cpic_expansion() -> None:
    from app.data.vademecum_expansion_v120 import build_extra_cpic_pairs_v120

    _extend_dedup_cpic(build_extra_cpic_pairs_v120(CuratedCpicPair))


def _apply_registered_waves_cpic() -> None:
    from app.data.wave_registry import apply_waves_to_cpic

    tmp: list[CuratedCpicPair] = []
    apply_waves_to_cpic(tmp, CuratedCpicPair)
    _extend_dedup_cpic(tmp)


def _apply_v2210_pgx_expansion() -> None:
    from app.data.pgx_diplotype_tables import build_extra_cpic_pairs_v2210

    _extend_dedup_cpic(build_extra_cpic_pairs_v2210(CuratedCpicPair))


_apply_v110_cpic_expansion()
_apply_v120_cpic_expansion()
_apply_registered_waves_cpic()
_apply_v2210_pgx_expansion()

CURATED_CPIC_BY_DRUG: dict[str, list[CuratedCpicPair]] = {}
for _pair in CURATED_CPIC_PAIRS:
    CURATED_CPIC_BY_DRUG.setdefault(_pair.drug_inn_en, []).append(_pair)
