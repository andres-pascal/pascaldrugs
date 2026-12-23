"""Quick-load clinical example regimens with purposes, chronic baseline tags & caregiver focus."""

from app.schemas import PresetRegimen


PRESET_REGIMENS: list[PresetRegimen] = [
    PresetRegimen(
        id="hpylori-triple-statin",
        title_es="Erradicación H. pylori + Estatina crónica",
        subtitle_es="Omeprazol + Claritromicina + Amoxicilina + Atorvastatina 40 mg",
        medications=["Omeprazol", "Claritromicina", "Amoxicilina", "Atorvastatina 40 mg"],
        chronic_medications=["Atorvastatina 40 mg"],
        default_purposes={
            "Omeprazol": "h_pylori",
            "Claritromicina": "h_pylori",
            "Amoxicilina": "h_pylori",
            "Atorvastatina 40 mg": "dyslipidemia_cv",
        },
        suggested_age_band="65-79",
        suggested_country_iso2="CL",
        patient_focus_es=(
            "Ejemplo típico al iniciar 14 días para curar H. pylori mientras se toma medicación diaria para el colesterol."
        ),
        caregiver_focus_es=(
            "Ayuda a decidir antes de la 1ª dosis si pausar la estatina con el médico, armar el pastillero y vigilar dolor muscular."
        ),
        clinical_focus_es=(
            "Demuestra CYP2C19 poblacional en IBP (indicación H. pylori), fenoconversión CYP3A4/SLCO1B1 por claritromicina sobre atorvastatina 40 mg y conciliación Nuevo×Habitual."
        ),
    ),
    PresetRegimen(
        id="post-acs-clopidogrel-ppi",
        title_es="Prevención cardiovascular + Protector gástrico",
        subtitle_es="Clopidogrel + Omeprazol + Adiro (AAS)",
        medications=["Clopidogrel", "Omeprazol", "Adiro"],
        chronic_medications=["Clopidogrel", "Adiro"],
        default_purposes={
            "Clopidogrel": "antiplatelet_cv",
            "Omeprazol": "gastroprotection",
            "Adiro": "antiplatelet_cv",
        },
        suggested_age_band="65-79",
        suggested_country_iso2="ES",
        patient_focus_es=(
            "Explica por qué NUNCA se suspende Clopidogrel y cómo cambiar solo el protector gástrico (Pantoprazol/Famotidina) resuelve el choque."
        ),
        caregiver_focus_es=(
            "Aclara que separar las horas NO resuelve este choque y muestra qué preguntar hoy para proteger el corazón y el estómago."
        ),
        clinical_focus_es=(
            "Demuestra DAPT intencional (AAS+Clopidogrel), fenoconversión CYP2C19 por omeprazol y alternativas financiadas (pantoprazol/famotidina)."
        ),
    ),
    PresetRegimen(
        id="pain-ssri-cyp2d6",
        title_es="Dolor crónico + Antidepresivo ISRS",
        subtitle_es="Tramadol + Fluoxetina",
        medications=["Tramadol", "Fluoxetina"],
        chronic_medications=["Fluoxetina"],
        default_purposes={
            "Tramadol": "pain_inflammation",
            "Fluoxetina": "depression_anxiety",
        },
        suggested_age_band="40-64",
        suggested_country_iso2="MX",
        patient_focus_es=(
            "Explica por qué el dolor puede no calmar y por qué NO debes subir la dosis de tramadol por tu cuenta."
        ),
        caregiver_focus_es=(
            "Enseña a vigilar signos tempranos de exceso de serotonina (agitación, sudoración, temblor) y no cortar fluoxetina de golpe."
        ),
        clinical_focus_es=(
            "Demuestra doble mecanismo: fenoconversión CYP2D6 (pérdida de activación analgésica) + riesgo de síndrome serotoninérgico."
        ),
    ),
    PresetRegimen(
        id="anticoagulation-sintrom-risk",
        title_es="Anticoagulación (Sintrom) + Antibiótico / AINE",
        subtitle_es="Acenocumarol (Sintrom) + Metronidazol + Ibuprofeno",
        medications=["Sintrom", "Metronidazol", "Ibuprofeno"],
        chronic_medications=["Sintrom"],
        default_purposes={
            "Sintrom": "anticoagulation",
            "Metronidazol": "infection_acute",
            "Ibuprofeno": "pain_inflammation",
        },
        suggested_age_band="65-79",
        suggested_country_iso2="AR",
        patient_focus_es=(
            "Ejemplo frecuente en Cono Sur y España: cómo un antibiótico y un antiinflamatorio desajustan el Sintrom y el INR."
        ),
        caregiver_focus_es=(
            "Prioriza evitar el ibuprofeno, prohibir alcohol por 72 h tras metronidazol y coordinar control anticipado de INR en 3–5 días."
        ),
        clinical_focus_es=(
            "Demuestra farmacogenómica CYP2C9 + VKORC1 (AEMPS MUH 16/2024 / CPIC), inhibición CYP2C9 por metronidazol y sangrado GI por AINE."
        ),
    ),
    PresetRegimen(
        id="hpylori-pylera-combo",
        title_es="Erradicación H. pylori (Pylera + Esomeprazol)",
        subtitle_es="Pylera (Bismuto + Metronidazol + Tetraciclina) + Esomeprazol + Levotiroxina",
        medications=["Pylera", "Esomeprazol", "Levotiroxina"],
        chronic_medications=["Levotiroxina"],
        default_purposes={
            "Pylera": "h_pylori",
            "Esomeprazol": "h_pylori",
            "Levotiroxina": "hypothyroidism",
        },
        suggested_age_band="40-64",
        suggested_country_iso2="CO",
        patient_focus_es=(
            "Desempaqueta Pylera en sus 3 componentes, ordena los horarios con Levotiroxina y tranquiliza sobre heces oscuras inofensivas por bismuto."
        ),
        caregiver_focus_es=(
            "Organiza el pastillero de mañana (ayunas vs comidas vs lácteos/Ensure®) y resuelve dudas de tolerancia sin falsas alarmas."
        ),
        clinical_focus_es=(
            "Demuestra expansión 1→3 de FDC (Pylera), farmacogenómica CYP2C19 de esomeprazol (CPIC/FDA), horarios de absorción con levotiroxina y vigilancia sin falsos DDI internos."
        ),
    ),
    PresetRegimen(
        id="polypharmacy-older-cascades",
        title_es="Adulto mayor polimedicado (Presión + Diabetes + Dolor)",
        subtitle_es="Amlodipino + Furosemida + Enalapril + Ibuprofeno + Omeprazol + Metformina",
        medications=["Amlodipino", "Furosemida", "Enalapril", "Ibuprofeno", "Omeprazol", "Metformina"],
        chronic_medications=["Amlodipino", "Furosemida", "Enalapril", "Omeprazol", "Metformina"],
        default_purposes={
            "Amlodipino": "hypertension_hf",
            "Furosemida": "hypertension_hf",
            "Enalapril": "hypertension_hf",
            "Ibuprofeno": "pain_inflammation",
            "Omeprazol": "gerd_ulcer",
            "Metformina": "diabetes",
        },
        suggested_age_band="65-79",
        suggested_country_iso2="CL",
        patient_focus_es=(
            "Muestra por qué el ibuprofeno choca con la presión/riñón, cómo trabajan juntos tus remedios diarios, qué revisar en días con diarrea/fiebre y temas útiles para tu próximo control."
        ),
        caregiver_focus_es=(
            "Detecta Triple Whammy renal, posible cascada de tobillos hinchados (Amlodipino→Furosemida), chequeo de B12 por Omeprazol+Metformina y reglas de días enfermos (SADMANS)."
        ),
        clinical_focus_es=(
            "Demuestra clasificación PRM Dáder completa (Necesidad/Efectividad/Seguridad): Triple Whammy, cascada prescriptiva CCB→diurético, déficit B12 IBP+metformina, revisión IBP crónico y reglas SADMANS."
        ),
    ),
    PresetRegimen(
        id="nonrx-pharmacy-selfmed-check",
        title_es="Medicamento de farmacia / sin receta sobre tratamiento diario",
        subtitle_es="Enalapril + Metformina (diarios) + Ibuprofeno (farmacia) + Amoxicilina (recomendada)",
        medications=["Enalapril", "Metformina", "Ibuprofeno", "Amoxicilina"],
        chronic_medications=["Enalapril", "Metformina"],
        default_purposes={
            "Enalapril": "hypertension_hf",
            "Metformina": "diabetes",
            "Ibuprofeno": "pain_inflammation",
            "Amoxicilina": "infection_acute",
        },
        default_sources={
            "Enalapril": "prescribed_md",
            "Metformina": "prescribed_md",
            "Ibuprofeno": "pharmacy_suggested",
            "Amoxicilina": "self_or_other",
        },
        suggested_age_band="40-64",
        suggested_country_iso2="MX",
        patient_focus_es=(
            "Explica con respeto y base científica los riesgos reales de tomar un antibiótico recomendado por otra persona o un antiinflamatorio de farmacia junto a remedios de presión y diabetes."
        ),
        caregiver_focus_es=(
            "Muestra cómo revisar sin juicios medicamentos comprados sin receta, sus cruces renales y qué preguntar hoy en consulta o farmacia."
        ),
        clinical_focus_es=(
            "Demuestra conciliación de automedicación/dispensación sin receta (PRM de necesidad y seguridad): antibiótico sin diagnóstico, AINE+IECA y orientación basada en evidencia."
        ),
    ),
    PresetRegimen(
        id="hiv-tld-combo-metformin-nsaid",
        title_es="Antirretroviral VIH (TLD) + Diabetes + Dolor",
        subtitle_es="TLD (Tenofovir TDF + Lamivudina + Dolutegravir) + Metformina + Ibuprofeno",
        medications=["TLD", "Metformina", "Ibuprofeno"],
        chronic_medications=["TLD", "Metformina"],
        default_purposes={
            "Metformina": "diabetes",
            "Ibuprofeno": "pain_inflammation",
        },
        default_sources={
            "TLD": "prescribed_md",
            "Metformina": "prescribed_md",
            "Ibuprofeno": "pharmacy_suggested",
        },
        suggested_age_band="40-64",
        suggested_country_iso2="CO",
        patient_focus_es=(
            "Desempaqueta tu comprimido único de VIH (TLD) en sus 3 principios activos, avisa sobre el tope de metformina y por qué preferir paracetamol frente a ibuprofeno para cuidar el riñón."
        ),
        caregiver_focus_es=(
            "Recuerda nunca suspender el tratamiento VIH, evitar antiinflamatorios de farmacia sobre TDF y revisar la dosis diaria de metformina en control."
        ),
        clinical_focus_es=(
            "Demuestra expansión 1→3 de FDC VIH de primera línea OMS/LATAM (TLD), inhibición OCT2/MATE1 dolutegravir→metformina (tope ≤1000 mg/d) y nefrotoxicidad tubular TDF+AINE."
        ),
    ),
]
