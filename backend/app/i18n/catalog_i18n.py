"""Multilingual catalog localizer (ES / EN / PT) for 34 countries, indications, symptoms, barriers & presets."""

from __future__ import annotations

from app.i18n.core import SupportedLang
from app.schemas import PresetRegimen

COUNTRY_NAMES_EN: dict[str, str] = {
    "AR": "Argentina", "AU": "Australia", "BO": "Bolivia", "BR": "Brazil", "CA": "Canada",
    "CL": "Chile", "CN": "China", "CO": "Colombia", "CR": "Costa Rica", "CU": "Cuba",
    "DE": "Germany", "DO": "Dominican Republic", "EC": "Ecuador", "ES": "Spain", "FR": "France",
    "GB": "United Kingdom", "GT": "Guatemala", "HN": "Honduras", "IN": "India", "IT": "Italy",
    "JP": "Japan", "MX": "Mexico", "NI": "Nicaragua", "PA": "Panama", "PE": "Peru",
    "PH": "Philippines", "PR": "Puerto Rico", "PT": "Portugal", "PY": "Paraguay",
    "SV": "El Salvador", "US": "United States", "UY": "Uruguay", "VE": "Venezuela", "ZA": "South Africa",
}

COUNTRY_NAMES_PT: dict[str, str] = {
    "AR": "Argentina", "AU": "Austrália", "BO": "Bolívia", "BR": "Brasil", "CA": "Canadá",
    "CL": "Chile", "CN": "China", "CO": "Colômbia", "CR": "Costa Rica", "CU": "Cuba",
    "DE": "Alemanha", "DO": "República Dominicana", "EC": "Equador", "ES": "Espanha", "FR": "França",
    "GB": "Reino Unido", "GT": "Guatemala", "HN": "Honduras", "IN": "Índia", "IT": "Itália",
    "JP": "Japão", "MX": "México", "NI": "Nicarágua", "PA": "Panamá", "PE": "Peru",
    "PH": "Filipinas", "PR": "Porto Rico", "PT": "Portugal", "PY": "Paraguai",
    "SV": "El Salvador", "US": "Estados Unidos", "UY": "Uruguai", "VE": "Venezuela", "ZA": "África do Sul",
}

BIOGEOG_LABELS_EN: dict[str, str] = {
    "Latino": "Latino / Admixed Latin American (CPIC)",
    "European": "European (CPIC)",
    "African American/Afro-Caribbean": "African American / Afro-Caribbean (CPIC)",
    "Sub-Saharan African": "Sub-Saharan African (CPIC)",
    "East Asian": "East Asian (CPIC)",
    "Central/South Asian": "Central / South Asian (CPIC)",
    "Near Eastern": "Near Eastern / North African (CPIC)",
    "American": "Indigenous American (CPIC)",
    "Oceanian": "Oceanian (CPIC)",
}

BIOGEOG_LABELS_PT: dict[str, str] = {
    "Latino": "Latino-americano / Miscigenado (CPIC)",
    "European": "Europeu (CPIC)",
    "African American/Afro-Caribbean": "Afro-americano / Afro-caribenho (CPIC)",
    "Sub-Saharan African": "Africano Subsaariano (CPIC)",
    "East Asian": "Leste Asiático (CPIC)",
    "Central/South Asian": "Sul / Centro-Asiático (CPIC)",
    "Near Eastern": "Oriente Próximo / Norte da África (CPIC)",
    "American": "Indígena Americano (CPIC)",
    "Oceanian": "Oceânico (CPIC)",
}

PHENOTYPE_LABELS_EN: dict[str, str] = {
    "PM": "PM · Poor Metabolizer",
    "IM": "IM · Intermediate Metabolizer",
    "NM": "NM · Normal Metabolizer",
    "RM": "RM · Rapid Metabolizer",
    "UM": "UM · Ultrarapid Metabolizer",
    "POS": "POS · Positive Carrier",
    "NEG": "NEG · Non-Carrier",
    "HIGH": "HIGH · High Sensitivity",
}

PHENOTYPE_LABELS_PT: dict[str, str] = {
    "PM": "PM · Metabolizador Lento",
    "IM": "IM · Metabolizador Intermediário",
    "NM": "NM · Metabolizador Normal",
    "RM": "RM · Metabolizador Rápido",
    "UM": "UM · Metabolizador Ultrarrápido",
    "POS": "POS · Portador Positivo",
    "NEG": "NEG · Não Portador",
    "HIGH": "HIGH · Alta Sensibilidade",
}

GENE_PHENOTYPE_LABELS_EN: dict[str, dict[str, str]] = {
    "SLCO1B1": {"PM": "Poor Function (OATP1B1)", "IM": "Decreased Function (OATP1B1)", "NM": "Normal Function (OATP1B1)"},
    "ABCG2": {"PM": "Poor Function (BCRP)", "IM": "Decreased Function (BCRP)", "NM": "Normal Function (BCRP)"},
    "CYP3A5": {"PM": "Non-Expresser (*3/*3 · Standard)", "IM": "Intermediate Expresser (*1/*3)", "NM": "Normal Expresser (*1/*1)"},
    "VKORC1": {"HIGH": "High Sensitivity (A/A · Lower Dose)", "IM": "Intermediate Sensitivity (G/A)", "NM": "Normal Sensitivity (G/G)"},
    "G6PD": {"PM": "G6PD Deficient (<30% activity)", "IM": "Intermediate / Heterozygous", "NM": "Normal G6PD Activity"},
    "NAT2": {"PM": "Slow Acetylator", "IM": "Intermediate Acetylator", "NM": "Rapid Acetylator"},
    "CYP4F2": {"RM": "Variant Carrier (*3 · Slightly Higher Dose)", "NM": "Normal (*1/*1)"},
    "CFTR": {"POS": "Responsive CFTR Variant Present", "NEG": "No Responsive Variant Detected"},
    "POLG": {"POS": "Pathogenic POLG Variant (Avoid Valproate)", "NEG": "No POLG Variant Detected"},
    "F5": {"POS": "Factor V Leiden Carrier (Avoid Estrogens)", "NEG": "Non-Carrier (Negative)"},
    "MT-RNR1": {"POS": "MT-RNR1 Risk Variant (Avoid Aminoglycosides)", "NEG": "Non-Carrier (Negative)"},
}

GENE_PHENOTYPE_LABELS_PT: dict[str, dict[str, str]] = {
    "SLCO1B1": {"PM": "Função Pobre (OATP1B1)", "IM": "Função Diminuída (OATP1B1)", "NM": "Função Normal (OATP1B1)"},
    "ABCG2": {"PM": "Função Pobre (BCRP)", "IM": "Função Diminuída (BCRP)", "NM": "Função Normal (BCRP)"},
    "CYP3A5": {"PM": "Não Expressor (*3/*3 · Padrão)", "IM": "Expressor Intermediário (*1/*3)", "NM": "Expressor Normal (*1/*1)"},
    "VKORC1": {"HIGH": "Alta Sensibilidade (A/A · Menor Dose)", "IM": "Sensibilidade Intermediária (G/A)", "NM": "Sensibilidade Normal (G/G)"},
    "G6PD": {"PM": "Deficiente em G6PD (<30% atividade)", "IM": "Intermediário / Heterozigoto", "NM": "Atividade G6PD Normal"},
    "NAT2": {"PM": "Acetilador Lento", "IM": "Acetilador Intermediário", "NM": "Acetilador Rápido"},
    "CYP4F2": {"RM": "Portador de Variante (*3 · Dose Ligeiramente Maior)", "NM": "Normal (*1/*1)"},
    "CFTR": {"POS": "Variante CFTR Responsiva Presente", "NEG": "Sem Variante Responsiva Detectada"},
    "POLG": {"POS": "Variante Patogênica POLG (Evitar Valproato)", "NEG": "Sem Variante POLG Detectada"},
    "F5": {"POS": "Portador Fator V Leiden (Evitar Estrógenos)", "NEG": "Não Portador (Negativo)"},
    "MT-RNR1": {"POS": "Variante de Risco MT-RNR1 (Evitar Aminoglicosídeos)", "NEG": "Não Portador (Negativo)"},
}

INDICATIONS_EN: dict[str, tuple[str, str]] = {
    "h_pylori": ("Clear H. pylori stomach bacteria", "H. pylori Eradication"),
    "gerd_ulcer": ("Heartburn, reflux, gastritis or ulcer", "GERD / Peptic Acid Disease"),
    "gastroprotection": ("Protect stomach while taking other medicines", "Pharmacologic Gastroprotection"),
    "infection_acute": ("Treat an acute bacterial or fungal infection", "Acute Infection"),
    "dyslipidemia_cv": ("Lower cholesterol and protect heart/arteries", "Dyslipidemia / CV Prevention"),
    "antiplatelet_cv": ("Prevent arterial clots or protect a stent", "Antiplatelet / CV Prevention"),
    "anticoagulation": ("Prevent blood clots / stroke (blood thinner)", "Anticoagulation (AF / VTE / Valve)"),
    "hypertension_hf": ("Control blood pressure or support the heart", "Hypertension / Heart Failure"),
    "arrhythmia": ("Control heart rhythm or rate", "Cardiac Arrhythmia"),
    "depression_anxiety": ("Mood, depression, or ongoing anxiety", "Depressive / Anxiety Disorder"),
    "neuropathic_pain": ("Nerve pain, sciatica, fibromyalgia or migraine", "Neuropathic Pain / Migraine Prophylaxis"),
    "sleep_anxiety": ("Sleep support or acute anxiety relief", "Insomnia / Anxiety"),
    "psychosis_mood": ("Stabilize mood or thought symptoms", "Psychotic / Bipolar Disorder"),
    "epilepsy_neuralgia": ("Prevent seizures or facial nerve pain", "Epilepsy / Trigeminal Neuralgia"),
    "pain_inflammation": ("Relieve acute pain, fever or inflammation", "Analgesia / Anti-inflammatory"),
    "gout": ("Lower uric acid or treat gout flares", "Gout / Hyperuricemia"),
    "diabetes": ("Control blood sugar (glucose)", "Type 2 Diabetes Mellitus"),
    "hypothyroidism": ("Replace thyroid hormone", "Hypothyroidism"),
    "osteoporosis": ("Strengthen bones (osteoporosis)", "Osteoporosis"),
    "oncology_transplant": ("Oncology, immune, or transplant therapy", "Oncology / Immunosuppression"),
    "nausea": ("Relieve nausea or vomiting", "Antiemetic"),
    "mineral_supplement": ("Calcium, iron, or vitamin supplement", "Mineral / Vitamin Supplement"),
    "prostate": ("Improve urinary flow (prostate)", "Benign Prostatic Hyperplasia"),
    "allergy_asthma": ("Allergies, asthma, or breathing", "Allergy / Asthma / COPD"),
    "contraception": ("Contraception or hormonal regulation", "Hormonal Contraception"),
    "autoimmune_rheum": ("Arthritis, psoriasis, or autoimmune care", "Rheumatology / Autoimmune"),
}

INDICATIONS_PT: dict[str, tuple[str, str]] = {
    "h_pylori": ("Eliminar bactéria H. pylori do estômago", "Erradicação de H. pylori"),
    "gerd_ulcer": ("Azia, refluxo, gastrite ou úlcera", "DRGE / Doença Ácido-Péptica"),
    "gastroprotection": ("Proteger o estômago por outros remédios", "Gastroproteção Farmacológica"),
    "infection_acute": ("Tratar infecção bacteriana ou fúngica aguda", "Infecção Aguda"),
    "dyslipidemia_cv": ("Baixar colesterol e proteger artérias/coração", "Dislipidemia / Prevenção CV"),
    "antiplatelet_cv": ("Prevenir coágulos em artérias ou stent", "Antiagregação / Prevenção CV"),
    "anticoagulation": ("Prevenir trombos/embolias (anticoagulante)", "Anticoagulação (FA / TEV / Válvula)"),
    "hypertension_hf": ("Controlar pressão arterial ou cuidar do coração", "Hipertensão Arterial / IC"),
    "arrhythmia": ("Controlar ritmo ou batimentos cardíacos", "Arritmia Cardíaca"),
    "depression_anxiety": ("Humor, depressão ou ansiedade prolongada", "Transtorno Depressivo / Ansiedade"),
    "neuropathic_pain": ("Dor nervosa, ciática, fibromialgia ou enxaqueca", "Dor Neuropática / Profilaxia Enxaqueca"),
    "sleep_anxiety": ("Dormir melhor ou aliviar ansiedade", "Insônia / Ansiedade"),
    "psychosis_mood": ("Estabilizar humor ou pensamentos", "Transtorno Psicótico / Bipolar"),
    "epilepsy_neuralgia": ("Prevenir convulsões ou dor facial nervosa", "Epilepsia / Neuralgia do Trigêmeo"),
    "pain_inflammation": ("Aliviar dor aguda, febre ou inflamação", "Analgesia / Anti-inflamatório"),
    "gout": ("Controlar ácido úrico ou crises de gota", "Gota / Hiperuricemia"),
    "diabetes": ("Controlar o açúcar (glicemia) no sangue", "Diabetes Mellitus Tipo 2"),
    "hypothyroidism": ("Repor hormônio da tireoide", "Hipotireoidismo"),
    "osteoporosis": ("Fortalecer os ossos (osteoporose)", "Osteoporose"),
    "oncology_transplant": ("Tratamento oncológico, imune ou transplante", "Oncologia / Imunossupressão"),
    "nausea": ("Aliviar náuseas ou vômitos", "Antiemético"),
    "mineral_supplement": ("Suplemento de cálcio, ferro ou vitaminas", "Suplementação Mineral / Vitamínica"),
    "prostate": ("Melhorar fluxo urinário (próstata)", "Hiperplasia Prostática Benigna"),
    "allergy_asthma": ("Alergia, asma ou respiração", "Alergia / Asma / DPOC"),
    "contraception": ("Anticoncepção ou regulação hormonal", "Anticoncepção Hormonal"),
    "autoimmune_rheum": ("Artrite, psoríase ou doença autoimune", "Reumatologia / Autoimune"),
}

OBSERVED_SYMPTOMS_EN: dict[str, tuple[str, str]] = {
    "muscle_pain": ("New muscle aches or weakness (thighs, shoulders, calves)", "Trouble standing from a chair or new symmetrical muscle cramps/heaviness."),
    "dark_urine": ("Dark tea- or cola-colored urine", "Brownish-dark urine (not just dark yellow), especially with muscle aches or yellow skin."),
    "bleeding_bruising": ("Large unexplained bruises, gum/nosebleeds, or black tarry stools", "Note whether stools are glossy black & foul-smelling (distinct from firm dark bismuth stools)."),
    "dizziness_falls": ("Dizziness when standing, heavy drowsiness, or falls", "Check seated and standing blood pressure if a cuff is available; guard against night falls."),
    "palpitations_syncope": ("Fast/irregular palpitations, very slow pulse, or fainting", "If true fainting or chest pain occurred, go to emergency care today."),
    "severe_diarrhea": ("Severe or persistent watery diarrhea (≥4×/day) with fever/pain", "Watch hydration and seek clinical review if worsening during or weeks after antibiotics."),
    "rash_fever_throat": ("Rash with fever, mouth ulcers, or sudden sore throat", "Photograph the rash and seek same-day urgent evaluation (possible severe allergy or low white cells)."),
    "agitation_tremor": ("Unusual agitation, tremor, heavy sweating, or confusion", "Especially important if antidepressants combine with tramadol or multiple CNS drugs."),
    "poor_relief_or_stomach": ("Pain/reflux not improving or notable stomach upset", "Never raise doses on your own; note onset date to discuss with your clinician."),
    "poor_efficacy_general": ("Taking it for days and feeling it hasn't started working yet", "Check typical onset window (antidepressants 2–4 wks, levothyroxine 4–6 wks) and absorption blockers."),
    "metallic_or_dark_stool_bismuth": ("Metallic taste or dark tongue/stools (without dizziness or foul odor)", "Very common and harmless with clarithromycin, metronidazole, or bismuth."),
    "gi_nausea_diarrhea": ("Nausea, heartburn, or mild GI upset when starting a treatment", "Common when starting GLP-1s, metformin, antidepressants, or antibiotics; severe abdominal pain or repeated vomiting requires urgent care."),
}

OBSERVED_SYMPTOMS_PT: dict[str, tuple[str, str]] = {
    "muscle_pain": ("Dor ou fraqueza muscular nova (coxas, ombros, panturrilhas)", "Dificuldade para levantar da cadeira ou câimbras/peso muscular bilateral novo."),
    "dark_urine": ("Urina cor de chá escuro ou refrigerante cola", "Urina marrom escura (não apenas amarelo forte), sobretudo com dor muscular ou pele amarelada."),
    "bleeding_bruising": ("Manchas roxas grandes sem batida, sangramento gengival/nasal ou fezes pretas pegajosas", "Observar se as fezes são pretas brilhantes e fétidas (diferente de fezes escuras firmes por bismuto)."),
    "dizziness_falls": ("Tontura ao levantar, sonolência forte ou quedas", "Aferir pressão sentado e em pé se houver aparelho; atenção ao risco de queda noturna."),
    "palpitations_syncope": ("Palpitações rápidas/irregulares, pulso muito lento ou sensação de desmaio", "Se houve desmaio real ou dor no peito, procurar urgência hoje mesmo."),
    "severe_diarrhea": ("Diarreia aquosa intensa ou persistente (≥4×/dia) com febre ou dor", "Vigiar hidratação e consultar se piorar durante ou semanas após antibiótico."),
    "rash_fever_throat": ("Manchas na pele com febre, feridas na boca ou dor de garganta súbita", "Fotografar a erupção e avaliar em urgência hoje (possível alergia grave ou queda de defesas)."),
    "agitation_tremor": ("Agitação incomum, tremor, suor excessivo ou confusão", "Especialmente importante se usa antidepressivos com tramadol ou múltiplos sedativos."),
    "poor_relief_or_stomach": ("A dor/azia não alivia ou desconforto gástrico forte", "Nunca aumentar a dose por conta própria; anotar o início para revisar com o médico."),
    "poor_efficacy_general": ("Vários dias tomando e sinto que ainda não fez efeito", "Conferir o tempo habitual de início (antidepressivos 2–4 sem, levotiroxina 4–6 sem) e bloqueios de absorção."),
    "metallic_or_dark_stool_bismuth": ("Gosto metálico na boca ou língua/fezes escuras (sem tontura nem odor fétido)", "Muito comum e inofensivo com claritromicina, metronidazol ou bismuto."),
    "gi_nausea_diarrhea": ("Náuseas, azia ou desconforto digestivo ao iniciar tratamento", "Comum ao iniciar GLP-1, metformina, antidepressivos ou antibióticos; dor abdominal intensa ou vômitos repetidos exigem urgência."),
}

BARRIERS_EN: dict[str, str] = {
    "multiple_prescribers": "Prescriptions from multiple different specialists",
    "swallowing_difficulty": "Trouble swallowing tablets (sometimes crushed)",
    "forgets_doses": "Hard to remember schedules or evening doses",
    "caregiver_rotates": "Multiple family members/caregivers rotate giving doses",
    "irregular_meals": "Irregular meal times",
}

BARRIERS_PT: dict[str, str] = {
    "multiple_prescribers": "Receitas de vários especialistas diferentes",
    "swallowing_difficulty": "Dificuldade para engolir comprimidos (às vezes triturados)",
    "forgets_doses": "Dificuldade para lembrar horários ou doses noturnas",
    "caregiver_rotates": "Várias pessoas se revezam para dar os remédios",
    "irregular_meals": "Horários de refeições irregulares",
}

PRESET_TRANSLATIONS_EN: dict[str, dict[str, str]] = {
    "hpylori_cardio_older": {
        "title_es": "H. pylori + Statin & Heart Regimen (Older Adult)",
        "subtitle_es": "Triple therapy (omeprazole + clarithromycin + amoxicillin) added to chronic simvastatin & amlodipine",
        "patient_focus_es": "Check how a short antibiotic course interacts with daily cholesterol & blood-pressure pills.",
        "caregiver_focus_es": "See what to confirm before the first dose so chronic heart pills stay safe.",
        "clinical_focus_es": "Tier 1 CYP3A4 inhibition (clarithromycin + simvastatin/amlodipine) + CYP2C19/SLCO1B1 context.",
    },
    "cv_clopidogrel_omeprazole": {
        "title_es": "Post-Stent Antiplatelet + Acid Reducer",
        "subtitle_es": "Clopidogrel + omeprazole + atorvastatin + aspirin",
        "patient_focus_es": "Learn why some stomach protectors work better than others alongside clopidogrel.",
        "caregiver_focus_es": "Compare safer stomach-protection options to discuss with the cardiologist.",
        "clinical_focus_es": "CYP2C19 phenoconversion reducing clopidogrel activation + pantoprazole/rabeprazole/famotidine comparison.",
    },
    "pain_ssri_tramadol": {
        "title_es": "Antidepressant + Pain Relief (CYP2D6 & Serotonin)",
        "subtitle_es": "Fluoxetine + tramadol + ibuprofen",
        "patient_focus_es": "Check why tramadol may lose pain relief or increase side effects with fluoxetine.",
        "caregiver_focus_es": "Watch for dizziness, agitation, or stomach bleeding signals.",
        "clinical_focus_es": "CYP2D6 phenoconversion (fluoxetine blocking tramadol activation) + serotonergic & GI bleed risk.",
    },
    "anticoag_warfarin_infection": {
        "title_es": "Warfarin + Short Antibiotic Course",
        "subtitle_es": "Warfarin + metronidazole + acetaminophen",
        "patient_focus_es": "Know when to recheck INR and which bleeding signs to watch for.",
        "caregiver_focus_es": "Plan an early 3–5 day INR check without stopping warfarin abruptly.",
        "clinical_focus_es": "CYP2C9 inhibition elevating INR + VKORC1/CYP2C9 PGx & INR lab matrix.",
    },
    "triple_whammy_older": {
        "title_es": "Blood Pressure + Water Pill + OTC Painkiller",
        "subtitle_es": "Enalapril + hydrochlorothiazide + ibuprofen + metformin",
        "patient_focus_es": "Understand why adding over-the-counter ibuprofen strains kidneys alongside blood-pressure pills.",
        "caregiver_focus_es": "Avoid the kidney 'triple whammy' and review safer pain options.",
        "clinical_focus_es": "Triple Whammy AKI risk + eGFR/K+ lab thresholds & sick-day rules (KDIGO).",
    },
    "thyroid_mineral_spacing": {
        "title_es": "Thyroid Hormone + Calcium & Iron Timing",
        "subtitle_es": "Levothyroxine + calcium carbonate + ferrous sulfate + omeprazole",
        "patient_focus_es": "See exact spacing hours so minerals do not block thyroid absorption—plus Exam Day TSH prep.",
        "caregiver_focus_es": "Organize morning vs. midday/evening pillbox slots clearly.",
        "clinical_focus_es": "Cation chelation resolved by ≥4 h scheduling + TSH/FT4 hold-pill & biotin pre-analytical guide.",
    },
}

PRESET_TRANSLATIONS_PT: dict[str, dict[str, str]] = {
    "hpylori_cardio_older": {
        "title_es": "H. pylori + Estatina e Coração (Idoso)",
        "subtitle_es": "Terapia tríplice (omeprazol + claritromicina + amoxicilina) somada a sinvastatina e anlodipino",
        "patient_focus_es": "Veja como um antibiótico curto cruza com os remédios diários de colesterol e pressão.",
        "caregiver_focus_es": "Confira o que validar antes da primeira dose para proteger os remédios crônicos.",
        "clinical_focus_es": "Inibição CYP3A4 Tier 1 (claritromicina + sinvastatina/anlodipino) + contexto CYP2C19/SLCO1B1.",
    },
    "cv_clopidogrel_omeprazole": {
        "title_es": "Pós-Stent Antiagregante + Protetor Gástrico",
        "subtitle_es": "Clopidogrel + omeprazol + atorvastatina + AAS",
        "patient_focus_es": "Entenda por que alguns protetores gástricos combinam melhor com clopidogrel.",
        "caregiver_focus_es": "Compare alternativas mais seguras de proteção gástrica para conversar com o cardiologista.",
        "clinical_focus_es": "Fenoconversão CYP2C19 reduzindo ativação do clopidogrel + comparativo pantoprazol/rabeprazol/famotidina.",
    },
    "pain_ssri_tramadol": {
        "title_es": "Antidepressivo + Analgésico (CYP2D6 e Serotonina)",
        "subtitle_es": "Fluoxetina + tramadol + ibuprofeno",
        "patient_focus_es": "Veja por que o tramadol pode perder efeito ou dar mais efeitos colaterais com fluoxetina.",
        "caregiver_focus_es": "Observe sinais de tontura, agitação ou sangramento gástrico.",
        "clinical_focus_es": "Fenoconversão CYP2D6 (fluoxetina bloqueando ativação do tramadol) + risco serotoninérgico/GI.",
    },
    "anticoag_warfarin_infection": {
        "title_es": "Varfarina + Antibiótico de Ciclo Curto",
        "subtitle_es": "Varfarina + metronidazol + paracetamol",
        "patient_focus_es": "Saiba quando antecipar o exame de INR e quais sinais de sangramento observar.",
        "caregiver_focus_es": "Planeje controle de INR em 3–5 dias sem suspender a varfarina por conta própria.",
        "clinical_focus_es": "Inibição CYP2C9 elevando INR + PGx VKORC1/CYP2C9 e matriz de exames.",
    },
    "triple_whammy_older": {
        "title_es": "Pressão + Diurético + Anti-inflamatório sem receita",
        "subtitle_es": "Enalapril + hidroclorotiazida + ibuprofeno + metformina",
        "patient_focus_es": "Entenda por que somar ibuprofeno sobrecarrega os rins junto aos remédios da pressão.",
        "caregiver_focus_es": "Evite o «triplo golpe renal» e revise opções mais seguras para dor.",
        "clinical_focus_es": "Risco de LRA (Triple Whammy) + limiares TFGe/K+ e regras de dias de doença (KDIGO).",
    },
    "thyroid_mineral_spacing": {
        "title_es": "Tireoide + Cálcio e Ferro (Horários e Exame)",
        "subtitle_es": "Levotiroxina + carbonato de cálcio + sulfato ferroso + omeprazol",
        "patient_focus_es": "Veja a separação horária para os minerais não bloquearem a levotiroxina + preparo Dia de Exame.",
        "caregiver_focus_es": "Organize facilmente as faixas da manhã, almoço e noite no porta-comprimidos.",
        "clinical_focus_es": "Quelação por cátions resolvida por espaçamento ≥4 h + guia pré-analítico TSH/T4L e biotina.",
    },
}


def get_country_display_name(iso2: str, fallback_es: str, lang: SupportedLang) -> str:
    if lang == "es":
        return fallback_es
    key = (iso2 or "").upper()
    if lang == "en":
        return COUNTRY_NAMES_EN.get(key, fallback_es)
    return COUNTRY_NAMES_PT.get(key, fallback_es)


def get_biogeog_label(group_id: str, fallback_es: str, lang: SupportedLang) -> str:
    if lang == "es":
        return fallback_es
    if lang == "en":
        return BIOGEOG_LABELS_EN.get(group_id, fallback_es)
    return BIOGEOG_LABELS_PT.get(group_id, fallback_es)


def get_phenotype_label(code: str, fallback_es: str, lang: SupportedLang, gene: str | None = None) -> str:
    if lang == "es":
        return fallback_es
    gene_key = (gene or "").strip().upper()
    if lang == "en":
        if gene_key and gene_key in GENE_PHENOTYPE_LABELS_EN and code in GENE_PHENOTYPE_LABELS_EN[gene_key]:
            return GENE_PHENOTYPE_LABELS_EN[gene_key][code]
        return PHENOTYPE_LABELS_EN.get(code, fallback_es)
    if gene_key and gene_key in GENE_PHENOTYPE_LABELS_PT and code in GENE_PHENOTYPE_LABELS_PT[gene_key]:
        return GENE_PHENOTYPE_LABELS_PT[gene_key][code]
    return PHENOTYPE_LABELS_PT.get(code, fallback_es)


def localize_admixture_note(country_name: str, primary_group_label: str, fallback_es: str, lang: SupportedLang) -> str:
    if lang == "es":
        return fallback_es
    if lang == "en":
        return (
            f"Population pharmacogenomic reference for {country_name} uses {primary_group_label} "
            "as a contextual benchmark. Individual ancestry and genetics vary widely—population frequencies never replace a personal genetic test."
        )
    return (
        f"A referência farmacogenômica populacional para {country_name} utiliza {primary_group_label} "
        "como contexto estatístico. A ancestralidade individual varia amplamente—frequências populacionais nunca substituem um teste genético pessoal."
    )


def localize_indication(code: str, plain_es: str, clinical_es: str, lang: SupportedLang) -> tuple[str, str]:
    if lang == "es":
        return plain_es, clinical_es
    table = INDICATIONS_EN if lang == "en" else INDICATIONS_PT
    return table.get(code, (plain_es, clinical_es))


def localize_observed_symptom(code: str, label_es: str, cue_es: str, lang: SupportedLang) -> tuple[str, str]:
    if lang == "es":
        return label_es, cue_es
    table = OBSERVED_SYMPTOMS_EN if lang == "en" else OBSERVED_SYMPTOMS_PT
    return table.get(code, (label_es, cue_es))


def localize_barrier(code: str, label_es: str, lang: SupportedLang) -> str:
    if lang == "es":
        return label_es
    table = BARRIERS_EN if lang == "en" else BARRIERS_PT
    return table.get(code, label_es)


def localize_preset_regimen(preset: PresetRegimen, lang: SupportedLang) -> PresetRegimen:
    if lang == "es":
        return preset
    ov = (PRESET_TRANSLATIONS_EN if lang == "en" else PRESET_TRANSLATIONS_PT).get(preset.id)
    if not ov:
        return preset
    return preset.model_copy(update=ov)
