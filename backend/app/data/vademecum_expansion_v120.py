"""v1.2.0 Curated Knowledge Cube Expansion (Fixed-Dose Combinations, HIV/PrEP, TB, HCV & High-Frequency FDCs):
+21 high-impact INNs (TDF, rilpivirine, lopinavir, elvitegravir, doravirine, zidovudine, atazanavir,
isoniazid, pyrazinamide, ethambutol, rifabutin, sofosbuvir, velpatasvir, glecaprevir, pibrentasvir,
entacapone, naltrexone, saxagliptin, pioglitazone, orphenadrine, lixisenatide),
+33 high-frequency Spain/LATAM FDCs (TLD, Truvada, Descovy, Atripla, Kaletra, Genvoya, Odefsey, Juluca,
Delstrigo, Rezolsta, Evotaz, Kivexa, Combivir, RHZE/4FDC, Rifater, Rifinah, Epclusa, Maviret, Talicia,
Stalevo, Mysimba/Contrave, Symbyax, Norflex Plus, Kombiglyze, Qtern, Competact, Soliqua, cardio FDCs),
+1 CPIC Level A PGx pair (Atazanavir · UGT1A1), and +46 high-severity curated DDIs (all with alternatives).
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# 1. Extra verified brands appended to EXISTING INNs (ES + LATAM)
# ---------------------------------------------------------------------------
EXTRA_ALIASES_BY_INN_EN_V120: dict[str, tuple[str, ...]] = {
    "oral contraceptive": (
        "diane 35", "dixi 35", "bellaface", "femelle", "drosure", "levobel",
        "nordette", "nuvaring", "evra", "qlaira", "belara", "sibilla",
        "minigynon", "femexin", "divina", "etinilestradiol",
        "drospirenona etinilestradiol", "levonorgestrel etinilestradiol",
        "anticonceptivo combinado", "pildora anticonceptiva",
    ),
    "levodopa": (
        "caramet", "syndopa", "duodopa", "sinemet plus", "madopar hbs",
    ),
    "sacubitril/valsartan": (
        "entresto", "sacubitrilo valsartan", "sacubitrilo/valsartan",
    ),
    "dolutegravir": ("dtg",),
    "bictegravir": ("bic",),
    "darunavir": ("drv",),
    "efavirenz": ("efv",),
    "abacavir": ("abc",),
    "lamivudine": ("3tc",),
    "emtricitabine": ("ftc",),
}

# Remove single-drug aliases that are now full multi-ingredient FDCs (Atripla, Kivexa)
REMOVE_SINGLE_ALIASES_BY_INN_EN_V120: dict[str, set[str]] = {
    "efavirenz": {"atripla"},
    "abacavir": {"kivexa"},
}


# ---------------------------------------------------------------------------
# 2. +21 High-Impact Single INNs (HIV/PrEP, TB, Hepatitis C, Parkinson, Weight, Diabetes, Analgesia)
# ---------------------------------------------------------------------------
def build_extra_drugs_v120(DrugEntry: type) -> list:
    specs: list[tuple] = [
        # (inn_en, inn_es, rxcui, atc, class_es, aliases, red_flags, common, tips)
        # === HIV / PrEP (7) ===
        (
            "tenofovir disoproxil", "Tenofovir disoproxilo (TDF)", "322248", "J05AF07",
            "Antirretroviral ITIAN para VIH / PrEP / Hepatitis B (vigilar riñón y hueso)",
            ("tenofovir disoproxilo", "tenofovir disoproxil", "tenofovir df", "tdf", "viread", "tenofovir"),
            ("hinchazón de piernas, disminución marcada de orina o debilidad ósea", "dolor abdominal intenso con náuseas o respiración agitada"),
            ("náuseas o molestia digestiva leve al inicio", "dolor de cabeza pasajero"),
            ("Nunca suspender sin infectología (riesgo de rebote de hepatitis B); evitar AINEs frecuentes (ibuprofeno, naproxeno, diclofenaco) por riesgo de daño renal.",),
        ),
        (
            "rilpivirine", "Rilpivirina", "1102261", "J05AG05",
            "Antirretroviral ITINAN para VIH (absorción dependiente de pH ácido y comida)",
            ("rilpivirina", "rilpivirine", "edurant", "rpv"),
            ("erupción cutánea extensa con fiebre", "cambios marcados de ánimo o palpitaciones"),
            ("dolor de cabeza", "insomnio leve o sueños vívidos", "náuseas leves"),
            ("OBLIGATORIO tomar siempre CON una comida completa (no batido proteico solo) y JAMÁS combinar con omeprazol/IBP (anulan su absorción).",),
        ),
        (
            "lopinavir", "Lopinavir", "195088", "J05AR10",
            "Inhibidor de proteasa VIH (siempre potenciado con ritonavir en Kaletra)",
            ("lopinavir", "lpv"),
            ("piel u ojos amarillos o dolor abdominal severo (pancreatitis/hígado)", "mareo intenso o pulso muy lento (PR/QT)"),
            ("diarrea o heces blandas", "náuseas leves", "elevación de colesterol/triglicéridos"),
            ("Siempre se administra potenciado con ritonavir: avisar en cualquier consulta/farmacia porque bloquea fuertemente CYP3A4 (choca con estatinas, anticoagulantes y corticoides inhalados).",),
        ),
        (
            "elvitegravir", "Elvitegravir", "1306286", "J05AJ02",
            "Inhibidor de integrasa VIH (siempre potenciado con cobicistat en Genvoya)",
            ("elvitegravir", "evg"),
            ("erupción cutánea extensa con fiebre", "cansancio extremo o ictericia"),
            ("náuseas leves", "dolor de cabeza"),
            ("Tomar siempre CON comida y separar al menos 2–4 horas de antiácidos, calcio, hierro o magnesio (los minerales bloquean su absorción).",),
        ),
        (
            "doravirine", "Doravirina", "2056893", "J05AG06",
            "Antirretroviral ITINAN de nueva generación para VIH (sustrato CYP3A4)",
            ("doravirina", "doravirine", "pifeltro", "dor"),
            ("erupción cutánea generalizada o fiebre", "cambios bruscos de ánimo"),
            ("náuseas leves", "dolor de cabeza", "mareo o sueños vívidos transitorios"),
            ("Puede tomarse con o sin comida; CONTRAINDICADA con rifampicina, carbamazepina, fenitoína o hierba de San Juan (anulan el control del VIH).",),
        ),
        (
            "zidovudine", "Zidovudina (AZT)", "11413", "J05AF01",
            "Antirretroviral ITIAN para VIH (vigilar hemograma: anemia/neutropenia)",
            ("zidovudina", "zidovudine", "azt", "retrovir"),
            ("palidez marcada, fatiga extrema, fiebre o infecciones repetidas (anemia/neutropenia)", "dolor muscular persistente"),
            ("náuseas iniciales", "dolor de cabeza", "fatiga leve"),
            ("Requiere control periódico de hemograma; evitar ribavirina y vigilar si se combina con cotrimoxazol o metotrexato.",),
        ),
        (
            "atazanavir", "Atazanavir", "343047", "J05AE08",
            "Inhibidor de proteasa VIH (CPIC Nivel A UGT1A1 · requiere pH ácido y comida)",
            ("atazanavir", "reyataz", "atv"),
            ("erupción cutánea intensa o dolor lumbar/cólico renal (litiasis)", "ojos o piel muy amarillos (valorar bilirrubina indirecta benigna UGT1A1 vs hepatitis)"),
            ("ictericia ocular leve e inofensiva (bilirrubina indirecta por UGT1A1)", "náuseas leves"),
            ("Tomar siempre CON comida; evitar omeprazol/IBP y mantener buena hidratación diaria (≥1,5–2 L agua) para prevenir cálculos renales.",),
        ),

        # === Tuberculosis (4) ===
        (
            "isoniazid", "Isoniazida", "6038", "J04AC01",
            "Antituberculoso de primera línea (hepatotóxico · inhibidor CYP2C19/CYP3A4)",
            ("isoniazida", "isoniazid", "inh", "cemidon"),
            ("piel u ojos amarillos, orina oscura, náuseas intensas o dolor en lado derecho del abdomen (hígado)", "hormigueo o entumecimiento progresivo en pies/manos (neuropatía)"),
            ("molestia gástrica leve", "hormigueo leve prevenible con vitamina B6 (piridoxina)"),
            ("Evitar completamente alcohol y dosis altas de paracetamol; suele acompañarse de vitamina B6 (piridoxina) para proteger los nervios periféricos.",),
        ),
        (
            "pyrazinamide", "Pirazinamida", "8987", "J04AK01",
            "Antituberculoso de fase intensiva (vigilar hígado y ácido úrico)",
            ("pirazinamida", "pyrazinamide", "pza"),
            ("piel u ojos amarillos, orina oscura o vómitos persistentes (hepatotoxicidad)", "dolor articular agudo intenso (brote de gota)"),
            ("dolores articulares leves", "náuseas leves", "enrojecimiento facial pasajero"),
            ("Completar la fase intensiva indicada; evitar alcohol y avisar si hay antecedentes de gota o enfermedad hepática.",),
        ),
        (
            "ethambutol", "Etambutol", "4127", "J04AK02",
            "Antituberculoso bacteriostático (vigilar visión y función renal)",
            ("etambutol", "ethambutol", "emb", "myambutol"),
            ("visión borrosa, pérdida de agudeza visual o dificultad repentina para distinguir colores rojo/verde (consultar de inmediato)",),
            ("molestia digestiva leve",),
            ("Avisar el mismo día si notas cualquier cambio visual o de colores; requiere ajuste de intervalo en insuficiencia renal y separar de antiácidos con aluminio.",),
        ),
        (
            "rifabutin", "Rifabutina", "55672", "J04AB04",
            "Rifamicina antibacteriana (erradicación H. pylori Talicia / micobacterias · inductor CYP3A4)",
            ("rifabutina", "rifabutin", "mycobutin"),
            ("dolor ocular, ojo rojo o visión borrosa (uveítis — especialmente si se mezcla con claritromicina/ritonavir)", "fiebre o fatiga intensa (neutropenia)"),
            ("coloración anaranjada-rojiza inofensiva de orina, lágrimas y sudor (mancha lentes de contacto blandos)", "náuseas leves"),
            ("Es normal e inofensivo que tiña la orina de naranja; reduce la eficacia de anticonceptivos hormonales (usar barrera adicional).",),
        ),

        # === Hepatitis C Direct-Acting Antivirals (4) ===
        (
            "sofosbuvir", "Sofosbuvir", "1484911", "J05AP08",
            "Antiviral de acción directa para curar Hepatitis C (CONTRAINDICADO con amiodarona)",
            ("sofosbuvir", "sovaldi", "sof"),
            ("pulso muy lento, mareo intenso, falta de aire o desmayo (alerta crítica si se mezcló con amiodarona)",),
            ("fatiga leve", "dolor de cabeza pasajero"),
            ("NUNCA combinar con amiodarona (riesgo de bradicardia grave) ni con rifampicina/carbamazepina/hierba de San Juan; completar las 12 semanas sin saltar dosis.",),
        ),
        (
            "velpatasvir", "Velpatasvir", "1801157", "J05AP55",
            "Antiviral NS5A para Hepatitis C (absorción dependiente de pH gástrico · Epclusa)",
            ("velpatasvir", "vel"),
            ("recaída viral si se combina con omeprazol/IBP o inductores potentes sin ajuste",),
            ("dolor de cabeza leve", "fatiga leve"),
            ("Evitar omeprazol y otros IBP durante el tratamiento (pueden impedir la curación de la Hepatitis C); separar antiácidos ≥4 horas.",),
        ),
        (
            "glecaprevir", "Glecaprevir", "1940644", "J05AP57",
            "Inhibidor de proteasa NS3/4A para Hepatitis C (Maviret · inhibidor OATP1B1/P-gp)",
            ("glecaprevir", "gle"),
            ("piel u ojos amarillos, orina oscura o cansancio extremo (descompensación hepática o pico ALT con estrógenos)", "dolor muscular intenso si se mezcló con estatinas"),
            ("dolor de cabeza leve", "fatiga leve", "náuseas pasajeras"),
            ("Tomar siempre CON comida (8–12 semanas); CONTRAINDICADO con anticonceptivos con etinilestradiol, simvastatina, atorvastatina, carbamazepina y rifampicina.",),
        ),
        (
            "pibrentasvir", "Pibrentasvir", "1940647", "J05AP57",
            "Inhibidor NS5A para Hepatitis C (Maviret · inhibidor P-gp/BCRP)",
            ("pibrentasvir", "pib"),
            ("sangrado inusual si se mezcla con dabigatrán",),
            ("dolor de cabeza leve", "fatiga leve"),
            ("Tomar siempre junto a alimentos en el comprimido combinado Maviret; completar todas las semanas sin interrupciones.",),
        ),

        # === Parkinson, Weight/Addiction, Diabetes & Muscle Relaxant (6) ===
        (
            "entacapone", "Entacapona", "61518", "N04BX02",
            "Inhibidor COMT para enfermedad de Parkinson (prolonga efecto de levodopa · Stalevo)",
            ("entacapona", "entacapone", "comtan", "comtess"),
            ("diarrea persistente severa con pérdida de peso", "movimientos involuntarios intensos (discinesias) o confusión/alucinaciones"),
            ("coloración rojiza-marrón totalmente INOFENSIVA de la orina", "náuseas leves", "discinesias leves al ajustar"),
            ("Es normal e inofensivo que la orina se tiña marrón-rojiza; separar al menos 2–3 horas de suplementos de hierro (se bloquean mutuamente).",),
        ),
        (
            "naltrexone", "Naltrexona", "7243", "N07BB04",
            "Antagonista opioide (control de peso en Mysimba/Contrave o apoyo en dependencia)",
            ("naltrexona", "naltrexone", "revia", "antaxone", "tranalex"),
            ("síndrome de abstinencia agudo severo si se toma junto a opioides (tramadol, codeína, oxicodona, morfina)", "dolor abdominal severo o ictericia"),
            ("náuseas iniciales", "dolor de cabeza", "mareo o insomnio leve"),
            ("CONTRAINDICADA con cualquier analgésico opioide (tramadol, codeína, oxicodona, morfina, fentanilo): bloquea su efecto y dispara abstinencia aguda.",),
        ),
        (
            "saxagliptin", "Saxagliptina", "857974", "A10BH03",
            "Antidiabético inhibidor DPP-4 (sustrato CYP3A4 · vigilar insuficiencia cardíaca)",
            ("saxagliptina", "saxagliptin", "onglyza"),
            ("hinchazón rápida de tobillos o falta de aire al acostarse (insuficiencia cardíaca)", "dolor abdominal superior intenso que irradia a espalda (pancreatitis)"),
            ("dolor de cabeza leve", "infección respiratoria o urinaria leve"),
            ("Si se combina con claritromicina, itraconazol o ritonavir/cobicistat la dosis máxima debe limitarse a 2,5 mg/día; consultar en insuficiencia cardíaca.",),
        ),
        (
            "pioglitazone", "Pioglitazona", "33738", "A10BG03",
            "Antidiabético sensibilizador de insulina (tiazolidinediona · CYP2C8)",
            ("pioglitazona", "pioglitazone", "actos", "glustin"),
            ("hinchazón de piernas, aumento brusco de peso o falta de aire (retención de líquidos / insuficiencia cardíaca)", "sangre en la orina"),
            ("retención leve de líquidos", "aumento moderado de peso"),
            ("CONTRAINDICADA en insuficiencia cardíaca sintomática; el gemfibrozilo triplica sus niveles y los AINEs/insulina aumentan la retención de líquidos.",),
        ),
        (
            "orphenadrine", "Orfenadrina", "7715", "M03BC01",
            "Relajante muscular central con ALTA carga anticolinérgica (ACB 3 · evitar en ≥65 años)",
            ("orfenadrina", "orphenadrine", "norflex"),
            ("confusión, visión borrosa intensa, retención de orina o palpitaciones (toxicidad anticolinérgica)", "somnolencia profunda si se mezcla con sedantes/alcohol"),
            ("boca seca marcada", "somnolencia", "estreñimiento", "visión borrosa leve"),
            ("Usar solo unos días para contractura aguda; EVITAR en mayores de 65 años (seguridad geriátrica AEMPS/FDA), glaucoma de ángulo estrecho o hipertrofia prostática.",),
        ),
        (
            "lixisenatide", "Lixisenatida", "1440051", "A10BJ03",
            "Análogo GLP-1 inyectable para diabetes tipo 2 (Soliqua/Suliqua)",
            ("lixisenatida", "lixisenatide", "lyxumia"),
            ("dolor abdominal intenso persistente con vómitos (pancreatitis)", "temblor, sudor frío o confusión (hipoglucemia si va con insulina)"),
            ("náuseas al inicio del tratamiento", "sensación de saciedad rápida"),
            ("Aplicar dentro de la hora previa a una comida; retrasa el vaciamiento gástrico (tomar antibióticos o anticonceptivos ≥1 h antes o ≥11 h después si requieren absorción rápida).",),
        ),
        (
            "azelastine", "Azelastina (spray nasal)", "18603", "R01AC03",
            "Antihistamínico intranasal de acción rápida para rinitis alérgica (ARIA)",
            ("azelastina", "azelastine", "azelastina nasal", "azelastina spray", "astepro", "astelin", "afluon", "allergodil"),
            ("somnolencia intensa inusual si se combina con sedantes centrales o alcohol", "sangrado nasal persistente o irritación marcada"),
            ("sabor amargo pasajero en garganta", "leve picor nasal o estornudo tras aplicar"),
            ("Inclinar ligeramente la cabeza hacia adelante al aplicar para reducir el sabor amargo; inicio de alivio nasal en 15–30 minutos.",),
        ),
    ]
    return [
        DrugEntry(
            inn_en=inn_en,
            inn_es=inn_es,
            rxcui=rxcui,
            atc_code=atc,
            therapeutic_class_es=cls_es,
            aliases=aliases,
            red_flag_symptoms_es=red_flags,
            common_effects_es=common,
            practical_tips_es=tips,
        )
        for (inn_en, inn_es, rxcui, atc, cls_es, aliases, red_flags, common, tips) in specs
    ]


# ---------------------------------------------------------------------------
# 3. +33 High-Impact Fixed-Dose Combinations (HIV/PrEP, TB, HCV, Parkinson, Weight, Diabetes, Cardio)
# ---------------------------------------------------------------------------
def build_extra_combos_v120(ComboProduct: type) -> list:
    return [
        # === HIV / PrEP FDCs (13) ===
        ComboProduct(
            brand_display="TLD / Acriptega / Telura (Tenofovir disoproxilo + Lamivudina + Dolutegravir)",
            aliases=(
                "tld", "acriptega", "telura", "tenofovir lamivudina dolutegravir",
                "tdf 3tc dtg", "dolutegravir lamivudina tenofovir", "vih tld",
            ),
            ingredients_en=("tenofovir disoproxil", "lamivudine", "dolutegravir"),
            note_es="Esquema VIH de primera línea (OMS/LATAM) expandido a TDF (evitar AINEs por riñón) + lamivudina + dolutegravir (tope metformina ≤1000 mg/día y separar calcio/hierro/antiácidos).",
        ),
        ComboProduct(
            brand_display="Truvada (Emtricitabina + Tenofovir disoproxilo TDF)",
            aliases=(
                "truvada", "prep truvada", "emtricitabina tenofovir disoproxilo",
                "emtricitabina tenofovir", "ftc tdf", "tdf ftc",
            ),
            ingredients_en=("emtricitabine", "tenofovir disoproxil"),
            note_es="Antirretroviral VIH / PrEP expandido a emtricitabina + tenofovir disoproxilo TDF (vigilar función renal y evitar AINEs frecuentes como ibuprofeno/naproxeno/diclofenaco).",
        ),
        ComboProduct(
            brand_display="Descovy (Emtricitabina + Tenofovir alafenamida TAF)",
            aliases=(
                "descovy", "prep descovy", "emtricitabina tenofovir alafenamida",
                "ftc taf", "taf ftc",
            ),
            ingredients_en=("emtricitabine", "tenofovir alafenamide"),
            note_es="Antirretroviral VIH / PrEP expandido a emtricitabina + TAF (evitar inductores potentes P-gp como rifampicina, carbamazepina y hierba de San Juan).",
        ),
        ComboProduct(
            brand_display="Atripla / Viraday (Efavirenz + Emtricitabina + Tenofovir disoproxilo TDF)",
            aliases=(
                "atripla", "viraday", "vonavir", "efavirenz emtricitabina tenofovir",
                "efv ftc tdf",
            ),
            ingredients_en=("efavirenz", "emtricitabine", "tenofovir disoproxil"),
            note_es="Tratamiento VIH en comprimido único expandido a efavirenz (PGx CYP2B6 + inductor CYP3A4) + emtricitabina + TDF (vigilar riñón con AINEs).",
        ),
        ComboProduct(
            brand_display="Kaletra / Aluvia (Lopinavir + Ritonavir)",
            aliases=(
                "kaletra", "aluvia", "lopinavir ritonavir", "ritonavir lopinavir",
                "lopinavir/ritonavir", "ritonavir/lopinavir", "lpv rtv", "lpv/r",
            ),
            ingredients_en=("lopinavir", "ritonavir"),
            note_es="Antirretroviral VIH expandido a lopinavir + RITONAVIR (potenciación CYP3A4 intencional: revisar SIEMPRE otros fármacos añadidos como estatinas, anticoagulantes, fluticasona, quetiapina y sildenafilo).",
        ),
        ComboProduct(
            brand_display="Genvoya (Elvitegravir + Cobicistat + Emtricitabina + TAF)",
            aliases=("genvoya", "elvitegravir cobicistat", "evg cobi ftc taf"),
            ingredients_en=("elvitegravir", "cobicistat", "emtricitabine", "tenofovir alafenamide"),
            note_es="Tratamiento VIH en comprimido único expandido a elvitegravir (con comida y separar cationes) + COBICISTAT (bloqueo extremo CYP3A4) + emtricitabina + TAF.",
        ),
        ComboProduct(
            brand_display="Odefsey (Emtricitabina + Rilpivirina + TAF)",
            aliases=("odefsey", "rilpivirina emtricitabina taf", "ftc rpv taf"),
            ingredients_en=("emtricitabine", "rilpivirine", "tenofovir alafenamide"),
            note_es="Tratamiento VIH expandido a emtricitabina + rilpivirina (OBLIGATORIO con comida completa y CONTRAINDICADO con omeprazol/IBP) + TAF.",
        ),
        ComboProduct(
            brand_display="Juluca (Dolutegravir + Rilpivirina)",
            aliases=("juluca", "dolutegravir rilpivirina", "dtg rpv"),
            ingredients_en=("dolutegravir", "rilpivirine"),
            note_es="Terapia dual VIH expandida a dolutegravir (separar calcio/hierro y tope metformina) + rilpivirina (CON comida completa y CONTRAINDICADO con omeprazol/IBP).",
        ),
        ComboProduct(
            brand_display="Delstrigo (Doravirina + Lamivudina + Tenofovir disoproxilo TDF)",
            aliases=("delstrigo", "doravirina lamivudina tenofovir", "dor 3tc tdf"),
            ingredients_en=("doravirine", "lamivudine", "tenofovir disoproxil"),
            note_es="Tratamiento VIH en comprimido único expandido a doravirina (evitar rifampicina/carbamazepina/hierba de San Juan) + lamivudina + TDF (vigilar riñón con AINEs).",
        ),
        ComboProduct(
            brand_display="Darunavir + Ritonavir (DRV/r · Esquema VIH potenciado)",
            aliases=(
                "darunavir ritonavir", "ritonavir darunavir",
                "darunavir/ritonavir", "ritonavir/darunavir",
                "drv rtv", "drv/r", "drv r", "prezista ritonavir", "prezista norvir",
            ),
            ingredients_en=("darunavir", "ritonavir"),
            note_es="Esquema VIH potenciado (DRV/r) expandido a darunavir + ritonavir (potenciación farmacocinética CYP3A4 intencional: tomar juntos CON comida; vigilar cualquier otro medicamento añadido como estatinas, corticoides inhalados, ACOD o rifampicina).",
        ),
        ComboProduct(
            brand_display="Atazanavir + Ritonavir (ATV/r · Esquema VIH potenciado)",
            aliases=(
                "atazanavir ritonavir", "ritonavir atazanavir",
                "atazanavir/ritonavir", "ritonavir/atazanavir",
                "atv rtv", "atv/r", "atv r", "reyataz ritonavir", "reyataz norvir",
            ),
            ingredients_en=("atazanavir", "ritonavir"),
            note_es="Esquema VIH potenciado (ATV/r) expandido a atazanavir (PGx UGT1A1; evitar omeprazol/IBP) + ritonavir (potenciación farmacocinética CYP3A4 intencional: tomar juntos CON comida y revisar otros fármacos concomitantes).",
        ),
        ComboProduct(
            brand_display="Rezolsta / Prezcobix (Darunavir + Cobicistat)",
            aliases=(
                "rezolsta", "prezcobix", "darunavir cobicistat", "cobicistat darunavir",
                "darunavir/cobicistat", "cobicistat/darunavir",
                "darunavir cobicistat solo", "drv cobi", "drv/c",
            ),
            ingredients_en=("darunavir", "cobicistat"),
            note_es="Antirretroviral VIH expandido a darunavir (con comida) + COBICISTAT (potenciación CYP3A4 intencional: alto riesgo solo con otros medicamentos externos como estatinas, ACOD, corticoides inhalados y psicofármacos).",
        ),
        ComboProduct(
            brand_display="Evotaz (Atazanavir + Cobicistat)",
            aliases=(
                "evotaz", "atazanavir cobicistat", "cobicistat atazanavir",
                "atazanavir/cobicistat", "cobicistat/atazanavir", "atv cobi", "atv/c",
            ),
            ingredients_en=("atazanavir", "cobicistat"),
            note_es="Antirretroviral VIH expandido a atazanavir (PGx UGT1A1, con comida y evitar omeprazol/IBP) + COBICISTAT (potenciación CYP3A4 intencional: vigilar fármacos externos añadidos).",
        ),
        ComboProduct(
            brand_display="Kivexa / Epzicom (Abacavir + Lamivudina)",
            aliases=(
                "kivexa", "epzicom", "abacavir lamivudina", "lamivudina abacavir",
                "abacavir/lamivudina", "lamivudina/abacavir",
                "abc 3tc", "3tc abc", "abc/3tc", "3tc/abc",
            ),
            ingredients_en=("abacavir", "lamivudine"),
            note_es="Combinación nucleosídica VIH (ITIAN) expandida a abacavir (PGx obligatorio HLA-B*57:01 antes de iniciar) + lamivudina (evitar duplicidad con Dovato/TLD/Triumeq).",
        ),
        ComboProduct(
            brand_display="Cimduo / Temixys (Tenofovir disoproxilo TDF + Lamivudina)",
            aliases=(
                "cimduo", "temixys", "tenofovir lamivudina", "lamivudina tenofovir",
                "tenofovir disoproxilo lamivudina", "lamivudina tenofovir disoproxilo",
                "tdf 3tc", "3tc tdf", "tdf/3tc", "3tc/tdf",
            ),
            ingredients_en=("tenofovir disoproxil", "lamivudine"),
            note_es="Combinación nucleosídica VIH (ITIAN) expandida a tenofovir disoproxilo TDF (vigilar función renal y evitar AINEs frecuentes) + lamivudina.",
        ),
        ComboProduct(
            brand_display="Combivir (Zidovudina + Lamivudina)",
            aliases=(
                "combivir", "zidovudina lamivudina", "lamivudina zidovudina",
                "zidovudina/lamivudina", "lamivudina/zidovudina", "azt 3tc", "3tc azt",
            ),
            ingredients_en=("zidovudine", "lamivudine"),
            note_es="Antirretroviral VIH expandido a zidovudina (vigilar anemia/hemograma) + lamivudina.",
        ),

        # === Tuberculosis FDCs (3) ===
        ComboProduct(
            brand_display="RHZE / 4FDC / Rimstar (Rifampicina + Isoniazida + Pirazinamida + Etambutol)",
            aliases=(
                "rhze", "4fdc", "rimstar", "rifampicina isoniazida pirazinamida etambutol",
                "cuadruple antituberculoso", "dotbal", "rifater etambutol",
            ),
            ingredients_en=("rifampin", "isoniazid", "pyrazinamide", "ethambutol"),
            note_es="Esquema cuádruple antituberculoso expandido a rifampicina (inductor extremo CYP/P-gp que anula anticoagulantes, anticonceptivos y VIH) + isoniazida + pirazinamida + etambutol (vigilar hígado y visión).",
        ),
        ComboProduct(
            brand_display="Rifater (Rifampicina + Isoniazida + Pirazinamida)",
            aliases=("rifater", "rifampicina isoniazida pirazinamida", "rhz"),
            ingredients_en=("rifampin", "isoniazid", "pyrazinamide"),
            note_es="Antituberculoso triple expandido a rifampicina (inductor extremo CYP/P-gp) + isoniazida + pirazinamida (vigilar toxicidad hepática y prohibir alcohol).",
        ),
        ComboProduct(
            brand_display="Rifinah / Rimactazid (Rifampicina + Isoniazida)",
            aliases=("rifinah", "rimactazid", "rifampicina isoniazida", "dotbal s", "hr tuberculosis"),
            ingredients_en=("rifampin", "isoniazid"),
            note_es="Antituberculoso fase continuación expandido a rifampicina (inductor extremo CYP/P-gp) + isoniazida (vigilar hígado, neuropatía y evitar alcohol).",
        ),

        # === Hepatitis C FDCs (2) ===
        ComboProduct(
            brand_display="Epclusa (Sofosbuvir + Velpatasvir)",
            aliases=("epclusa", "sofosbuvir velpatasvir", "sof vel", "hepatitis c epclusa"),
            ingredients_en=("sofosbuvir", "velpatasvir"),
            note_es="Tratamiento curativo de Hepatitis C expandido a sofosbuvir (CONTRAINDICADO con amiodarona por bradicardia grave) + velpatasvir (evitar omeprazol/IBP).",
        ),
        ComboProduct(
            brand_display="Maviret / Mavyret (Glecaprevir + Pibrentasvir)",
            aliases=("maviret", "mavyret", "glecaprevir pibrentasvir", "gle pib", "hepatitis c maviret"),
            ingredients_en=("glecaprevir", "pibrentasvir"),
            note_es="Tratamiento curativo de Hepatitis C expandido a glecaprevir + pibrentasvir (tomar CON comida; CONTRAINDICADO con anticonceptivos con estrógeno, simvastatina, atorvastatina y carbamazepina).",
        ),

        # === H. pylori & Parkinson (2) ===
        ComboProduct(
            brand_display="Talicia (Omeprazol + Amoxicilina + Rifabutina)",
            aliases=("talicia", "omeprazol amoxicilina rifabutina"),
            ingredients_en=("omeprazole", "amoxicillin", "rifabutin"),
            note_es="Esquema erradicador de H. pylori en cápsula fija expandido a omeprazol + amoxicilina + rifabutina (tiñe la orina naranja de forma inofensiva y reduce anticonceptivos hormonales).",
        ),
        ComboProduct(
            brand_display="Stalevo (Levodopa + Carbidopa + Entacapona)",
            aliases=("stalevo", "levodopa carbidopa entacapona", "corbilta", "sastravi"),
            ingredients_en=("levodopa", "entacapone"),
            note_es="Antiparkinsoniano triple expandido a levodopa/carbidopa + entacapona (tiñe la orina marrón-rojiza de forma inofensiva; separar ≥2–3 h de hierro y proteínas pesadas).",
        ),

        # === Weight / Psychiatry / Pain / Muscle Relaxants (4) ===
        ComboProduct(
            brand_display="Mysimba / Contrave (Naltrexona + Bupropión)",
            aliases=("mysimba", "contrave", "naltrexona bupropion", "naltrexona/bupropion"),
            ingredients_en=("naltrexone", "bupropion"),
            note_es="Control de peso expandido a naltrexona (CONTRAINDICADA con todo opioide: tramadol, codeína, oxicodona) + bupropión (inhibidor potente CYP2D6 y baja umbral convulsivo).",
        ),
        ComboProduct(
            brand_display="Symbyax (Olanzapina + Fluoxetina)",
            aliases=("symbyax", "olanzapina fluoxetina", "olanzapina/fluoxetina"),
            ingredients_en=("olanzapine", "fluoxetine"),
            note_es="Combinación psiquiátrica expandida a olanzapina + fluoxetina (inhibidor potente CYP2D6 con efecto que dura semanas tras suspender).",
        ),
        ComboProduct(
            brand_display="Norflex Plus / Norgesic (Orfenadrina + Paracetamol)",
            aliases=("norflex plus", "norgesic", "orfenadrina paracetamol"),
            ingredients_en=("orphenadrine", "acetaminophen"),
            note_es="Relajante muscular combinado expandido a orfenadrina (alta carga anticolinérgica ACB 3: evitar en ≥65 años) + paracetamol (evitar duplicidad con otros analgésicos).",
        ),
        ComboProduct(
            brand_display="Migra Dorixina / Dolalgial Ergotamina (Clonixinato de lisina + Ergotamina)",
            aliases=("migra dorixina", "clonixinato ergotamina", "migral dorixina"),
            ingredients_en=("lysine clonixinate", "ergotamine"),
            note_es="Antimigrañoso combinado expandido a clonixinato de lisina (AINE) + ergotamina (riesgo grave de vasoespasmo/ergotismo con macrólidos, Paxlovid o ritonavir/cobicistat).",
        ),

        # === Diabetes & Cardiometabolic High-Frequency FDCs (9) ===
        ComboProduct(
            brand_display="Kombiglyze XR (Saxagliptina + Metformina)",
            aliases=("kombiglyze", "kombiglyze xr", "saxagliptina metformina"),
            ingredients_en=("saxagliptin", "metformin"),
            note_es="Antidiabético combinado expandido a saxagliptina (ajustar con inhibidores CYP3A4; vigilar IC) + metformina (suspender en deshidratación grave/contraste yodado).",
        ),
        ComboProduct(
            brand_display="Qtern (Dapagliflozina + Saxagliptina)",
            aliases=("qtern", "dapagliflozina saxagliptina"),
            ingredients_en=("dapagliflozin", "saxagliptin"),
            note_es="Antidiabético dual expandido a dapagliflozina (regla días enfermos SADMANS) + saxagliptina.",
        ),
        ComboProduct(
            brand_display="Competact (Pioglitazona + Metformina)",
            aliases=("competact", "pioglitazona metformina"),
            ingredients_en=("pioglitazone", "metformin"),
            note_es="Antidiabético combinado expandido a pioglitazona (evitar en insuficiencia cardíaca y con gemfibrozilo) + metformina.",
        ),
        ComboProduct(
            brand_display="Soliqua / Suliqua (Insulina glargina + Lixisenatida)",
            aliases=("soliqua", "suliqua", "insulina glargina lixisenatida"),
            ingredients_en=("insulin glargine", "lixisenatide"),
            note_es="Pluma combinada para diabetes tipo 2 expandida a insulina glargina (riesgo hipoglucemia) + lixisenatida (GLP-1, aplicar antes de una comida).",
        ),
        ComboProduct(
            brand_display="Candesartán + Amlodipino (Atacand Amlo)",
            aliases=("atacand amlo", "candesartan amlodipino", "candesartan/amlodipino"),
            ingredients_en=("candesartan", "amlodipine"),
            note_es="Antihipertensivo dual expandido a candesartán (ARA-II: evitar AINEs y embarazo) + amlodipino.",
        ),
        ComboProduct(
            brand_display="Irbesartán + Amlodipino (Aprovasc)",
            aliases=("aprovasc", "irbesartan amlodipino", "irbesartan/amlodipino"),
            ingredients_en=("irbesartan", "amlodipine"),
            note_es="Antihipertensivo dual expandido a irbesartán (ARA-II: evitar AINEs y embarazo) + amlodipino.",
        ),
        ComboProduct(
            brand_display="Telmisartán + Amlodipino + Hidroclorotiazida",
            aliases=("telmisartan amlodipino hidroclorotiazida", "micardis triple"),
            ingredients_en=("telmisartan", "amlodipine", "hydrochlorothiazide"),
            note_es="Antihipertensivo triple expandido a telmisartán + amlodipino + hidroclorotiazida (alerta Triple Whammy renal si se suma ibuprofeno/naproxeno).",
        ),
        ComboProduct(
            brand_display="Losartán + Amlodipino + Hidroclorotiazida",
            aliases=("losartan amlodipino hidroclorotiazida", "losartan hidroclorotiazida amlodipino"),
            ingredients_en=("losartan", "amlodipine", "hydrochlorothiazide"),
            note_es="Antihipertensivo triple expandido a losartán + amlodipino + hidroclorotiazida (evitar AINEs por Triple Whammy renal).",
        ),
        ComboProduct(
            brand_display="Rosuvastatina + Amlodipino",
            aliases=("rosuvastatina amlodipino", "amlodipino rosuvastatina"),
            ingredients_en=("rosuvastatin", "amlodipine"),
            note_es="Polipíldora cardiovascular expandida a rosuvastatina (PGx ABCG2/SLCO1B1) + amlodipino.",
        ),
    ]


# ---------------------------------------------------------------------------
# 4. CYP / Transporter Roles, PD Risk Tags, Organ/Pregnancy/Geriatric/Exposure Alerts & ACB
# ---------------------------------------------------------------------------
def build_extra_enzyme_roles_v120(EnzymeRoleSpec: type, slco1b1: str) -> dict[str, list]:
    return {
        "rilpivirine": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato CYP3A4 y absorción dependiente de ácido gástrico (IBP e inductores fuertes CONTRAINDICADOS)."),
        ],
        "lopinavir": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato CYP3A4 siempre potenciado con ritonavir (inductores fuertes anulan eficacia VIH)."),
            EnzymeRoleSpec("CYP3A4", "inhibitor", "strong", note_es="En combinación con ritonavir (Kaletra) inhibe fuertemente CYP3A4 y P-gp."),
            EnzymeRoleSpec("P-gp", "inhibitor", "strong"),
        ],
        "elvitegravir": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato CYP3A4 siempre potenciado con cobicistat (Genvoya); inductores fuertes contraindicados."),
        ],
        "doravirine": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Metabolizada vía CYP3A4 (inductores fuertes como rifampicina/carbamazepina/hierba de San Juan contraindicados)."),
        ],
        "atazanavir": [
            EnzymeRoleSpec("CYP3A4", "inhibitor", "strong", note_es="Inhibidor potente de CYP3A4 y UGT1A1 (eleva simvastatina, quetiapina, rivaroxabán y bilirrubina)."),
            EnzymeRoleSpec("CYP3A4", "substrate", "major"),
            EnzymeRoleSpec("UGT1A1", "inhibitor", "strong", note_es="Inhibe UGT1A1 (CPIC Nivel A: ictericia benigna por bilirrubina indirecta en PM)."),
        ],
        "isoniazid": [
            EnzymeRoleSpec("CYP2C19", "inhibitor", "strong", note_es="Inhibe CYP2C19 y CYP3A4 (eleva fenitoína, carbamazepina, diazepam y warfarina)."),
            EnzymeRoleSpec("CYP3A4", "inhibitor", "moderate"),
        ],
        "rifabutin": [
            EnzymeRoleSpec("CYP3A4", "inducer", "moderate", note_es="Inductor CYP3A4 moderado (reduce anticonceptivos hormonales, ACOD y corticoides)."),
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Inhibidores fuertes CYP3A4 (claritromicina, ritonavir, cobicistat) disparan rifabutina → uveítis/neutropenia."),
        ],
        "sofosbuvir": [
            EnzymeRoleSpec("P-gp", "substrate", "sensitive", note_es="Sustrato intestinal P-gp (inductores fuertes P-gp como rifampicina/carbamazepina/hierba de San Juan anulan curación VHC)."),
        ],
        "velpatasvir": [
            EnzymeRoleSpec("P-gp", "substrate", "sensitive", note_es="Sustrato P-gp/CYP3A4 y absorción sensible a pH gástrico (evitar IBP e inductores fuertes)."),
            EnzymeRoleSpec("CYP3A4", "substrate", "major"),
            EnzymeRoleSpec("P-gp", "inhibitor", "moderate", note_es="Inhibe P-gp/OATP1B1/BCRP (eleva rosuvastatina, digoxina y tenofovir TDF)."),
            EnzymeRoleSpec(slco1b1, "inhibitor", "moderate"),
        ],
        "glecaprevir": [
            EnzymeRoleSpec(slco1b1, "inhibitor", "strong", note_es="Inhibidor potente OATP1B1/1B3 y P-gp (contraindicado con simvastatina, atorvastatina y dabigatrán)."),
            EnzymeRoleSpec("P-gp", "inhibitor", "strong"),
            EnzymeRoleSpec("P-gp", "substrate", "sensitive", note_es="Inductores fuertes P-gp/CYP3A4 (rifampicina, carbamazepina, hierba de San Juan) contraindicados."),
        ],
        "pibrentasvir": [
            EnzymeRoleSpec("P-gp", "inhibitor", "strong", note_es="Inhibe P-gp y BCRP (eleva dabigatrán, digoxina y rosuvastatina)."),
            EnzymeRoleSpec("P-gp", "substrate", "sensitive"),
        ],
        "saxagliptin": [
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Metabolizada por CYP3A4 (reducir a 2,5 mg/día con inhibidores fuertes como claritromicina/ritonavir/cobicistat)."),
        ],
        "pioglitazone": [
            EnzymeRoleSpec("CYP2C8", "substrate", "sensitive", note_es="Metabolizada principalmente por CYP2C8 (gemfibrozilo triplica exposición → máx. 15 mg/día)."),
        ],
        "dolutegravir": [
            EnzymeRoleSpec("UGT1A1", "substrate", "major", note_es="Vía principal de eliminación; inductores potentes (rifampicina, carbamazepina, fenitoína) desploman niveles → ajustar a 50 mg c/12 h con rifampicina."),
            EnzymeRoleSpec("CYP3A4", "substrate", "minor", note_es="Vía secundaria (~10–15 %), igualmente inducida por rifampicina y anticonvulsivantes clásicos."),
        ],
        "bictegravir": [
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Metabolismo dual CYP3A4 + UGT1A1: inductores potentes (rifampicina, carbamazepina, hierba de San Juan) están CONTRAINDICADOS."),
            EnzymeRoleSpec("UGT1A1", "substrate", "major", note_es="Inducción dual UGT1A1 + CYP3A4 reduce AUC de bictegravir ~75 % (fracaso virológico)."),
        ],
    }


EXTRA_PD_RISK_TAGS_V120: dict[str, set[str]] = {
    "tenofovir disoproxil": {"nephrotoxic"},
    "rilpivirine": {"qt_prolongation"},
    "lopinavir": {"qt_prolongation"},
    "atazanavir": {"qt_prolongation"},
    "isoniazid": {"hepatotoxic"},
    "pyrazinamide": {"hepatotoxic"},
    "orphenadrine": {"anticholinergic", "cns_depression"},
    "lixisenatide": {"hypoglycemia"},
    "pioglitazone": {"fluid_retention"},
}

EXTRA_ACB_SCORES_V120: dict[str, int] = {
    "orphenadrine": 3,
}

EXTRA_SEDATIVE_INNS_V120: set[str] = {
    "orphenadrine",
}

EXTRA_GERIATRIC_ALERTS_V120: dict[str, str] = {
    "orphenadrine": "Seguridad geriátrica AEMPS/FDA (EVITAR en ≥65 años): relajante muscular altamente anticolinérgico (ACB 3) con alto riesgo de confusión/delirio, retención urinaria, caídas y sequedad extrema.",
    "pioglitazone": "Precaución en ≥65 años: riesgo aumentado de retención de líquidos, descompensación de insuficiencia cardíaca y fracturas óseas.",
    "tenofovir disoproxil": "En ≥65 años vigilar creatinina/TFG y densidad mineral ósea (valorar TAF si hay deterioro renal u osteoporosis).",
}

EXTRA_PEDIATRIC_ALERTS_V120: dict[str, str] = {
    "orphenadrine": "No recomendado en población pediátrica por alto riesgo de toxicidad anticolinérgica central.",
    "naltrexone": "Mysimba/Contrave (naltrexona/bupropión) no está autorizado en menores de 18 años.",
    "ethambutol": "En niños pequeños requiere vigilancia oftalmológica cuidadosa por dificultad para referir alteraciones visuales.",
}

EXTRA_PREGNANCY_ALERTS_V120: dict[str, str] = {
    "naltrexone": "Mysimba/Contrave (naltrexona + bupropión) está CONTRAINDICADO durante el embarazo (suspender si busca o confirma gestación).",
    "glecaprevir": "Datos limitados en embarazo: habitualmente se pospone el tratamiento curativo de Hepatitis C hasta finalizar gestación y lactancia (consultar hepatología).",
    "pibrentasvir": "Habitualmente se pospone tratamiento de Hepatitis C hasta después del embarazo (consultar hepatología).",
    "sofosbuvir": "Consultar con hepatología: salvo casos especiales en ensayos, suele diferirse hasta el posparto.",
    "velpatasvir": "Consultar con hepatología antes de iniciar o continuar durante embarazo.",
    "cobicistat": "Evitar iniciar o mantener esquemas con cobicistat en embarazo (niveles reducidos del antirretroviral en 2.º y 3.er trimestre con riesgo de rebote viral; valorar cambio con infectología).",
    "elvitegravir": "Genvoya (elvitegravir/cobicistat) se desaconseja en embarazo por caída de niveles en 2.º–3.er trimestre (riesgo de transmisión vertical; consultar infectología).",
    "pioglitazone": "Evitar en embarazo; la insulina es el tratamiento de elección si se requiere control glucémico gestacional.",
    "orphenadrine": "Evitar durante embarazo (especialmente primer trimestre) por falta de seguridad y efecto anticolinérgico.",
}

EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V120: dict[str, str] = {
    "tenofovir disoproxil": "Compatible y de primera línea en embarazo para VIH/Hepatitis B (nunca suspender sin infectología).",
    "isoniazid": "Compatible y necesaria en tuberculosis activa durante embarazo; acompañar siempre de piridoxina (vitamina B6) y control hepático.",
    "ethambutol": "Compatible en tuberculosis activa durante embarazo (esquema estándar supervisado).",
}

EXTRA_LACTATION_ALERTS_V120: dict[str, str] = {
    "naltrexone": "Evitar Mysimba/Contrave durante la lactancia materna.",
    "orphenadrine": "Evitar en lactancia (pasa a la leche y puede reducir la producción láctea o sedar al lactante).",
    "glecaprevir": "Evitar durante la lactancia materna por falta de datos de seguridad en el lactante.",
    "sofosbuvir": "Consultar con hepatología; normalmente se difiere tras finalizar lactancia.",
}

EXTRA_RENAL_ALERTS_V120: dict[str, dict[str, str]] = {
    "tenofovir disoproxil": {
        "moderate_ckd": "Precaución en ERC moderada (TFG 30–59 mL/min): requiere ajuste de intervalo o cambio preferente a TAF (Descovy/Biktarvy) según infectología; evitar AINEs.",
        "severe_ckd": "EVITAR FDC con TDF (Truvada/TLD/Atripla/Delstrigo) si TFG <30–50 mL/min por acumulación renal y tubulopatía; consultar cambio inmediato a esquema ajustado.",
    },
    "ethambutol": {
        "moderate_ckd": "Ajuste obligatorio en ERC (TFG 30–50 mL/min): espaciar pauta para prevenir neuritis óptica irreversible.",
        "severe_ckd": "Ajuste estricto obligatorio (TFG <30 mL/min: administrar 3 veces/semana bajo control especialista y vigilancia ocular).",
    },
    "saxagliptin": {
        "moderate_ckd": "Reducir dosis a 2,5 mg/día si TFG <45 mL/min.",
        "severe_ckd": "Máximo 2,5 mg/día en ERC grave (TFG <30 mL/min).",
    },
    "zidovudine": {
        "severe_ckd": "Reducir dosis en ERC grave (TFG <15 mL/min) por acumulación de metabolito glucurónido y mayor anemia.",
    },
}

EXTRA_HEPATIC_ALERTS_V120: dict[str, str] = {
    "isoniazid": "Alto riesgo de hepatotoxicidad grave en cirrosis o alcoholismo: exige control estrecho de transaminasas y prohibición absoluta de alcohol.",
    "pyrazinamide": "CONTRAINDICADA en enfermedad hepática grave (el antituberculoso con mayor riesgo hepatotóxico).",
    "glecaprevir": "CONTRAINDICADO en cirrosis descompensada (Child-Pugh B o C): riesgo de fallo hepático grave (usar esquema sin inhibidor de proteasa como Epclusa bajo hepatología).",
    "atazanavir": "Evitar en insuficiencia hepática moderada-grave (Child-Pugh B/C).",
    "pioglitazone": "Evitar iniciar si transaminasas >2,5× LSN o enfermedad hepática activa.",
    "naltrexone": "CONTRAINDICADA en hepatitis aguda o insuficiencia hepática grave.",
}

EXTRA_EXPOSURE_RULES_V120: dict[tuple[str, str], tuple[str, str, str, str, str]] = {
    ("alcohol", "isoniazid"): (
        "major",
        "Alcohol + Isoniazida (tuberculosis): alto riesgo de daño hepático grave",
        "El alcohol combinado con isoniazida (RHZE/Rifater/Rifinah) multiplica el riesgo de hepatitis tóxica y acelera su eliminación.",
        "Hepatotoxicidad sinérgica (inducción CYP2E1) y menor eficacia terapéutica.",
        "Evitar completamente el alcohol durante todo el tratamiento antituberculoso.",
    ),
    ("alcohol", "pyrazinamide"): (
        "major",
        "Alcohol + Pirazinamida: riesgo elevado de hepatitis tóxica",
        "Sumar alcohol a pirazinamida aumenta fuertemente el riesgo de lesión hepática durante el tratamiento de tuberculosis.",
        "Hepatotoxicidad aditiva severa.",
        "Abstinencia total de alcohol durante todo el tratamiento antituberculoso.",
    ),
    ("st_johns_wort", "sofosbuvir"): (
        "major",
        "CONTRAINDICADO: Hierba de San Juan puede anular la curación de Hepatitis C (Epclusa)",
        "La hierba de San Juan elimina rápidamente sofosbuvir/velpatasvir y puede hacer fracasar el tratamiento curativo.",
        "Inducción potente P-gp intestinal que desploma exposición de sofosbuvir y velpatasvir.",
        "Suspender completamente cualquier producto con hierba de San Juan (Hypericum perforatum).",
    ),
    ("st_johns_wort", "glecaprevir"): (
        "major",
        "CONTRAINDICADO: Hierba de San Juan anula Maviret (Hepatitis C)",
        "La hierba de San Juan reduce drásticamente la concentración de Maviret y puede provocar fracaso del tratamiento.",
        "Inducción potente P-gp/CYP3A4 contraindicada en SmPC Maviret.",
        "Suspender completamente la hierba de San Juan durante el tratamiento.",
    ),
    ("st_johns_wort", "rilpivirine"): (
        "major",
        "CONTRAINDICADO: Hierba de San Juan desploma Rilpivirina (Odefsey/Juluca)",
        "La hierba de San Juan reduce gravemente los niveles de rilpivirina y puede causar rebote viral y resistencia del VIH.",
        "Inducción potente CYP3A4 contraindicada en SmPC Odefsey/Juluca/Edurant.",
        "Evitar absolutamente hierba de San Juan.",
    ),
    ("st_johns_wort", "doravirine"): (
        "major",
        "CONTRAINDICADO: Hierba de San Juan anula Doravirina (Delstrigo/Pifeltro)",
        "La hierba de San Juan acelera la eliminación de doravirina con alto riesgo de pérdida de supresión viral del VIH.",
        "Inducción potente CYP3A4 contraindicada en SmPC Delstrigo.",
        "Evitar absolutamente hierba de San Juan.",
    ),
    ("dairy_supplements", "elvitegravir"): (
        "major",
        "Calcio, hierro o antiácidos bloquean Elvitegravir (Genvoya)",
        "Los minerales polivalentes (calcio, hierro, magnesio, aluminio, zinc) impiden absorber elvitegravir en el estómago.",
        "Quelación gastrointestinal que reduce drásticamente la absorción de elvitegravir (riesgo de rebote viral).",
        "Separar Genvoya al menos 2–4 horas de antiácidos o suplementos de calcio/hierro/magnesio.",
    ),
    ("dairy_supplements", "entacapone"): (
        "moderate",
        "Suplementos de hierro reducen absorción de Entacapona (Stalevo)",
        "El hierro forma complejos con entacapona en el intestino y disminuye la absorción de ambos.",
        "Quelación hierro-entacapona en tubo digestivo.",
        "Separar Stalevo/entacapona al menos 2–3 horas de cualquier suplemento con hierro.",
    ),
    ("smoking", "oral contraceptive"): (
        "major",
        "Tabaco + Anticonceptivo combinado: riesgo aumentado de trombosis/infarto (crítico en ≥35 años)",
        "Fumar mientras se usan anticonceptivos con estrógeno multiplica el riesgo de coágulos en piernas, pulmón o infarto, sobre todo a partir de los 35 años.",
        "Criterios OMS MEC Categoría 4 en mujeres ≥35 años fumadoras de ≥15 cig/día (riesgo tromboembólico arterial y venoso).",
        "Si fumas y tienes ≥35 años, consultar con ginecología cambio a opción sin estrógeno (solo progestágeno, DIU o implante) y apoyo para dejar el tabaco.",
    ),
    ("grapefruit", "rilpivirine"): (
        "moderate",
        "Pomelo puede elevar niveles de Rilpivirina (Odefsey/Juluca)",
        "El jugo de pomelo puede frenar parcialmente la eliminación intestinal de rilpivirina.",
        "Inhibición CYP3A4 intestinal sobre sustrato rilpivirina.",
        "Evitar consumo habitual o abundante de jugo de pomelo.",
    ),
}


# ---------------------------------------------------------------------------
# 5. +1 CPIC Level A PGx Pair (Atazanavir · UGT1A1)
# ---------------------------------------------------------------------------
def build_extra_cpic_pairs_v120(CuratedCpicPair: type) -> list:
    return [
        CuratedCpicPair(
            drug_inn_en="atazanavir",
            gene="UGT1A1",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC Guideline for Atazanavir and UGT1A1 (2015)",
            guideline_url="https://cpicpgx.org/guidelines/guideline-for-atazanavir-and-ugt1a1/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="Cerca de un {exp_pct:.1f}% presenta variante lenta de UGT1A1 (*28/*28), lo que con atazanavir (Evotaz/Reyataz) produce con mucha frecuencia coloración amarillenta benigna en ojos/piel (hiperbilirrubinemia indirecta) que puede motivar cambio de esquema si resulta molesta.",
            clinical_summary_es="CPIC Nivel A UGT1A1: en metabolizadores pobres (*28/*28) existe >20–60 % de probabilidad de ictericia cosmética por bilirrubina indirecta; considerar antirretroviral alternativo si la ictericia compromete la adherencia.",
        ),
    ]


# ---------------------------------------------------------------------------
# 6. +46 High-Severity Curated DDIs (HIV/PrEP, HCV, TB, Naltrexone, Parkinson, Diabetes)
#    Every single pair includes `alternative_discussion_es`!
# ---------------------------------------------------------------------------
def build_extra_curated_ddis_v120(CuratedDdi: type) -> list:
    specs = [
        # --- Hepatitis C: Sofosbuvir / Velpatasvir (Epclusa) & Glecaprevir (Maviret) ---
        ("sofosbuvir", "amiodarone", "major", "PD", ("Bradicardia sinusal grave / Paro cardíaco (FDA Boxed Warning)",),
         "CONTRAINDICADO (FDA/EMA): Sofosbuvir (Epclusa) + Amiodarona (bradicardia mortal)",
         "PELIGRO CARDÍACO: NO combinar Epclusa/Sofosbuvir con Amiodarona",
         "Mezclar sofosbuvir con amiodarona puede provocar bajadas extremas y súbitas del pulso (bradicardia grave) que han requerido marcapasos, incluso días después de iniciar.",
         "Alerta oficial FDA/EMA: evitar coadministración; si no existe alternativa a amiodarona, exige monitorización cardiológica hospitalaria continua ≥48 h y vigilancia ambulatoria 2 semanas (la vida media de amiodarona dura meses).",
         ("pulso muy lento", "mareo súbito o desmayo", "falta de aire o dolor de pecho"),
         "NO iniciar Epclusa/Sofosbuvir sin coordinación urgente entre hepatología y cardiología.",
         "EMA / FDA Boxed Warning Epclusa & Sovaldi", "prescriber", False,
         "Si el ritmo cardíaco lo permite, cardiología puede valorar un antiarrítmico distinto (respetando lavado prolongado de amiodarona) o hepatología evaluar un esquema sin sofosbuvir como Maviret (glecaprevir/pibrentasvir) si no hay cirrosis descompensada."),

        ("velpatasvir", "omeprazole", "major", "PK", ("pH gástrico (solubilidad velpatasvir)",),
         "EVITAR: Omeprazol reduce drásticamente Velpatasvir (riesgo de fracaso en Hepatitis C)",
         "Omeprazol puede impedir que Epclusa cure la Hepatitis C",
         "Velpatasvir necesita acidez normal del estómago para absorberse bien; el omeprazol reduce su absorción casi a la mitad y puede hacer que el virus vuelva.",
         "EMA/FDA SmPC Epclusa: NO se recomienda coadministrar con IBP; si es estrictamente necesario, tope omeprazol 20 mg tomado 4 h DESPUÉS de Epclusa con comida.",
         ("riesgo silencioso de fracaso del tratamiento curativo de Hepatitis C",),
         "Consultar con hepatología para suspender omeprazol durante las 12 semanas o usar esquema estricto separado con famotidina/antiácido.",
         "EMA SmPC Epclusa", "prescriber", False,
         "Preferir suspender IBP durante las 12 semanas si es por reflujo leve, usar famotidina (separada o simultánea hasta 40 mg c/12 h), o valorar Maviret (menos afectado por IBP) si es clínicamente apropiado."),

        ("velpatasvir", "esomeprazole", "major", "PK", ("pH gástrico (solubilidad velpatasvir)",),
         "EVITAR: Esomeprazol reduce Velpatasvir (riesgo de fallo terapéutico en Hepatitis C)",
         "Esomeprazol frena la absorción de Epclusa y puede dificultar la curación",
         "Los protectores gástricos potentes como esomeprazol bajan la acidez que velpatasvir necesita para absorberse correctamente.",
         "EMA/FDA SmPC Epclusa: evitar IBP; si es imprescindible protección ácida, seguir protocolo estricto supervisado por hepatología.",
         ("riesgo silencioso de recaída viral",),
         "Consultar con hepatología antes de tomar esomeprazol junto a Epclusa.",
         "EMA SmPC Epclusa", "prescriber", False,
         "Valorar famotidina o pausa supervisada del IBP durante las 12 semanas (o Maviret según perfil hepático)."),

        ("velpatasvir", "pantoprazole", "major", "PK", ("pH gástrico (solubilidad velpatasvir)",),
         "EVITAR: Pantoprazol reduce absorción de Velpatasvir (Epclusa)",
         "Pantoprazol puede restar eficacia a Epclusa contra la Hepatitis C",
         "Al reducir el ácido gástrico, pantoprazol disminuye la absorción de velpatasvir y puede comprometer la curación de la Hepatitis C.",
         "SmPC Epclusa: evitar IBP durante el ciclo de 12 semanas salvo protocolo estricto supervisado.",
         ("riesgo de pérdida de respuesta virológica sostenida",),
         "Confirmar con hepatología si pausar pantoprazol o pasar temporalmente a famotidina.",
         "EMA SmPC Epclusa", "prescriber", False,
         "Valorar famotidina o antiácido simple separado ≥4 horas de Epclusa."),

        ("velpatasvir", "lansoprazole", "major", "PK", ("pH gástrico (solubilidad velpatasvir)",),
         "EVITAR: Lansoprazol reduce absorción de Velpatasvir (Epclusa)",
         "Lansoprazol puede disminuir la eficacia curativa de Epclusa",
         "Lansoprazol bloquea la acidez estomacal que necesita velpatasvir para absorberse bien.",
         "SmPC Epclusa: evitar IBP durante las 12 semanas de Epclusa.",
         ("riesgo de fracaso terapéutico en Hepatitis C",),
         "Consultar con hepatología alternativa temporal como famotidina.",
         "EMA SmPC Epclusa", "prescriber", False,
         "Valorar famotidina o antiácidos separados ≥4 horas."),

        ("velpatasvir", "rabeprazole", "major", "PK", ("pH gástrico (solubilidad velpatasvir)",),
         "EVITAR: Rabeprazol reduce absorción de Velpatasvir (Epclusa)",
         "Rabeprazol puede disminuir la eficacia curativa de Epclusa",
         "Rabeprazol reduce la acidez necesaria para absorber velpatasvir en el estómago.",
         "SmPC Epclusa: evitar IBP durante el tratamiento con Epclusa.",
         ("riesgo de fracaso terapéutico en Hepatitis C",),
         "Consultar con hepatología pausa o cambio temporal a famotidina.",
         "EMA SmPC Epclusa", "prescriber", False,
         "Valorar famotidina o antiácido simple separado ≥4 horas."),

        ("sofosbuvir", "rifampin", "major", "PK", ("P-gp (inducción extrema)",),
         "CONTRAINDICADO: Rifampicina desploma Sofosbuvir (fracaso curativo VHC)",
         "NO combinar Rifampicina con Epclusa/Sofosbuvir",
         "Rifampicina acelera drásticamente la expulsión intestinal de sofosbuvir, haciendo fracasar la curación de Hepatitis C.",
         "EMA/FDA SmPC Epclusa: contraindicación formal con inductores potentes P-gp.",
         ("riesgo de fracaso virológico",),
         "Coordinar infectología/hepatología para secuenciar tratamientos (habitualmente completar TB antes de iniciar VHC).",
         "EMA SmPC Epclusa", "prescriber", False,
         "Finalizar fase con rifampicina antes de iniciar Epclusa o evaluar con infectología alternativas sin rifamicinas si es urgente."),

        ("sofosbuvir", "carbamazepine", "major", "PK", ("P-gp (inducción potente)",),
         "CONTRAINDICADO: Carbamazepina desploma Sofosbuvir (fracaso curativo VHC)",
         "NO combinar Carbamazepina con Epclusa/Sofosbuvir",
         "Carbamazepina reduce marcadamente los niveles de sofosbuvir y velpatasvir, impidiendo curar la Hepatitis C.",
         "EMA/FDA SmPC Epclusa: contraindicación con inductores potentes P-gp (carbamazepina, fenitoína, fenobarbital).",
         ("riesgo de fracaso del tratamiento de Hepatitis C",),
         "NO suspender carbamazepina de golpe; coordinar neurología y hepatología.",
         "EMA SmPC Epclusa", "prescriber", False,
         "Neurología puede valorar transición controlada a antiepiléptico no inductor (levetiracetam, lamotrigina o lacosamida) antes de iniciar antivirales VHC."),

        ("glecaprevir", "oral contraceptive", "major", "PD", ("Hepatotoxicidad sinérgica (elevación severa de ALT con etinilestradiol)",),
         "CONTRAINDICADO: Maviret (Glecaprevir) + Anticonceptivo con etinilestradiol (daño hepático ALT)",
         "NO mezclar Maviret (Hepatitis C) con píldoras anticonceptivas combinadas",
         "Combinar Maviret con anticonceptivos que llevan etinilestradiol provoca subidas peligrosas de las transaminasas del hígado (ALT).",
         "EMA/FDA SmPC Maviret (RED): contraindicación por riesgo elevado de elevación significativa de ALT (>5× LSN).",
         ("piel u ojos amarillos", "orina oscura", "náuseas o fatiga intensa"),
         "Cambiar el método anticonceptivo a uno sin estrógenos ANTES de empezar Maviret (no suspender el antiviral sin aviso).",
         "EMA SmPC Maviret", "prescriber", False,
         "Sustituir temporalmente por anticonceptivo solo de progestágeno (desogestrel/Cerazette, drospirenona/Slinda, implante o DIU) o método de barrera; o bien hepatología valorar Epclusa (sin esta contraindicación)."),

        ("glecaprevir", "simvastatin", "major", "PK", ("OATP1B1 / P-gp (exposición extrema de estatina)",),
         "CONTRAINDICADO: Maviret (Glecaprevir) + Simvastatina (riesgo de rabdomiólisis)",
         "NO tomar Simvastatina mientras dure tu tratamiento de Hepatitis C con Maviret",
         "Maviret bloquea el transporte hepático de simvastatina y dispara sus niveles en sangre, elevando el riesgo de lesión muscular grave.",
         "EMA/FDA SmPC Maviret (RED): contraindicación formal con simvastatina y atorvastatina.",
         ("dolor o debilidad muscular intensa", "orina oscura color té"),
         "Consultar con hepatología para pausar simvastatina las 8–12 semanas de Maviret o cambiar temporalmente de estatina.",
         "EMA SmPC Maviret", "prescriber", False,
         "Durante las 8–12 semanas de Maviret, suele poder pausarse la estatina en prevención primaria o usar pravastatina a mitad de dosis / fluvastatina / pitavastatina a dosis mínima según criterio médico."),

        ("glecaprevir", "atorvastatin", "major", "PK", ("OATP1B1 / P-gp (AUC ×8)",),
         "CONTRAINDICADO: Maviret (Glecaprevir) multiplica >8× Atorvastatina",
         "NO mezclar Atorvastatina con Maviret (Hepatitis C)",
         "Maviret aumenta más de 8 veces los niveles de atorvastatina, disparando el riesgo de dolor muscular grave y rabdomiólisis.",
         "EMA/FDA SmPC Maviret (RED): contraindicado coadministrar atorvastatina.",
         ("dolor muscular intenso", "debilidad", "orina oscura"),
         "Coordinar con hepatología pausa temporal de atorvastatina durante el ciclo corto de 8–12 semanas o cambio a estatina compatible.",
         "EMA SmPC Maviret", "prescriber", False,
         "Valorar pausa supervisada breve o pravastatina a dosis reducida / ezetimiba durante las semanas de Maviret."),

        ("glecaprevir", "rifampin", "major", "PK", ("P-gp / CYP3A4 (inducción extrema)",),
         "CONTRAINDICADO: Rifampicina anula Maviret (Hepatitis C)",
         "NO combinar Rifampicina con Maviret",
         "Rifampicina destruye casi por completo los niveles de glecaprevir y pibrentasvir, impidiendo curar la Hepatitis C.",
         "EMA/FDA SmPC Maviret: contraindicación absoluta.",
         ("fracaso curativo de Hepatitis C",),
         "Secuenciar ambos tratamientos con infectología/hepatología.",
         "EMA SmPC Maviret", "prescriber", False,
         "Completar tratamiento antituberculoso con rifampicina antes de iniciar el ciclo curativo de 8–12 semanas de Maviret."),

        ("glecaprevir", "carbamazepine", "major", "PK", ("P-gp / CYP3A4 (inducción potente)",),
         "CONTRAINDICADO: Carbamazepina desploma Maviret (fracaso curativo VHC)",
         "NO combinar Carbamazepina con Maviret",
         "Carbamazepina acelera la eliminación de Maviret y provoca fracaso del tratamiento contra Hepatitis C.",
         "EMA/FDA SmPC Maviret: contraindicación formal.",
         ("riesgo de fracaso curativo",),
         "NO suspender carbamazepina bruscamente; coordinar neurología y hepatología.",
         "EMA SmPC Maviret", "prescriber", False,
         "Valorar transición neurológica a antiepiléptico no inductor (levetiracetam, lamotrigina o lacosamida) antes de iniciar antivirales."),

        ("glecaprevir", "dabigatran", "major", "PK", ("P-gp (AUC dabigatrán +138 %)",),
         "CONTRAINDICADO: Maviret duplica niveles de Dabigatrán (hemorragia grave)",
         "NO mezclar Maviret (Hepatitis C) con Dabigatrán (Pradaxa)",
         "Maviret bloquea la bomba intestinal P-gp y más que duplica la concentración de dabigatrán, disparando el riesgo de hemorragia.",
         "EMA SmPC Maviret (RED): contraindicación formal con dabigatrán etexilato.",
         ("sangrado de encías o nariz", "hematomas extensos", "orina roja o heces negras"),
         "NO suspender el anticoagulante por cuenta propia; coordinar hematología y hepatología antes de empezar Maviret.",
         "EMA SmPC Maviret", "prescriber", False,
         "Valorar con el especialista Epclusa (sin contraindicación con dabigatrán, con vigilancia) o ajuste/cambio temporal de anticoagulación (p. ej. HBPM o apixabán vigilado según perfil)."),

        # --- HIV: Rilpivirine (Odefsey / Juluca) + PPIs & Inducers ---
        ("rilpivirine", "omeprazole", "major", "PK", ("pH gástrico (AUC rilpivirina -40 a -65 %)",),
         "CONTRAINDICADO: Omeprazol anula Rilpivirina (Odefsey/Juluca — rebote viral VIH)",
         "PELIGRO VIH: NO tomes Omeprazol si usas Odefsey, Juluca o Rilpivirina",
         "El omeprazol elimina el ácido estomacal que rilpivirina necesita para absorberse, provocando caída de defensas y resistencia irreversible del VIH.",
         "EMA/FDA SmPC Odefsey & Juluca (RED — Contraindicated): contraindicación absoluta con TODOS los IBP.",
         ("riesgo silencioso de rebote viral y resistencia del VIH",),
         "NO suspender Odefsey/Juluca; suspender omeprazol y consultar HOY con infectología o farmacia alternativa segura para la acidez.",
         "EMA SmPC Odefsey & Juluca", "prescriber", False,
         "Sustituir omeprazol por famotidina tomada estrictamente 12 h antes o ≥4 h después de Odefsey/Juluca, o antiácidos simples separados ≥2 h antes o ≥4 h después; si el IBP es imprescindible, infectología puede cambiar a Biktarvy o Dovato (compatibles con IBP)."),

        ("rilpivirine", "esomeprazole", "major", "PK", ("pH gástrico (contraindicación absoluta)",),
         "CONTRAINDICADO: Esomeprazol anula Rilpivirina (Odefsey/Juluca)",
         "NO mezcles Esomeprazol con Odefsey, Juluca o Rilpivirina",
         "Esomeprazol impide la absorción de rilpivirina y puede hacer fracasar el control del VIH.",
         "EMA/FDA SmPC HIV (RED) / SmPC Odefsey & Juluca: contraindicación absoluta con todos los IBP.",
         ("riesgo de rebote viral y resistencia del VIH",),
         "NO suspender el tratamiento VIH; reemplazar esomeprazol con orientación médica/farmacéutica hoy mismo.",
         "EMA SmPC Odefsey", "prescriber", False,
         "Valorar famotidina (12 h antes o ≥4 h después) o, si requiere IBP continuo, cambio del esquema VIH a Biktarvy/Dovato con infectología."),

        ("rilpivirine", "pantoprazole", "major", "PK", ("pH gástrico (contraindicación absoluta)",),
         "CONTRAINDICADO: Pantoprazol anula Rilpivirina (Odefsey/Juluca)",
         "NO mezcles Pantoprazol con Odefsey, Juluca o Rilpivirina",
         "Pantoprazol bloquea la acidez necesaria para absorber rilpivirina, con alto riesgo de pérdida de control del VIH.",
         "EMA/FDA SmPC HIV (RED) / SmPC Odefsey & Juluca: contraindicado con todos los IBP.",
         ("riesgo silencioso de rebote viral",),
         "NO suspender el antirretroviral; consultar hoy cambio de protector gástrico.",
         "EMA SmPC Odefsey", "prescriber", False,
         "Preferir famotidina con separación estricta (12 h antes o ≥4 h después) o valorar con infectología cambio a integrasa sin rilpivirina (Biktarvy/Dovato)."),

        ("rilpivirine", "lansoprazole", "major", "PK", ("pH gástrico (contraindicación absoluta)",),
         "CONTRAINDICADO: Lansoprazol anula Rilpivirina (Odefsey/Juluca)",
         "NO mezcles Lansoprazol con Odefsey, Juluca o Rilpivirina",
         "Lansoprazol impide la absorción adecuada de rilpivirina y amenaza el control del VIH.",
         "EMA/FDA SmPC HIV (RED): contraindicación absoluta.",
         ("riesgo de pérdida de supresión viral",),
         "Mantener el antirretroviral y sustituir lansoprazol con ayuda médica.",
         "EMA SmPC Odefsey", "prescriber", False,
         "Sustituir por famotidina separada (12 h antes / ≥4 h después) o valorar esquema VIH compatible con IBP."),

        ("rilpivirine", "rabeprazole", "major", "PK", ("pH gástrico (contraindicación absoluta)",),
         "CONTRAINDICADO: Rabeprazol anula Rilpivirina (Odefsey/Juluca)",
         "NO mezcles Rabeprazol con Odefsey, Juluca o Rilpivirina",
         "Rabeprazol suprime el ácido gástrico necesario para absorber rilpivirina.",
         "EMA/FDA SmPC HIV (RED): contraindicación absoluta.",
         ("riesgo de pérdida de supresión viral",),
         "Mantener el antirretroviral y consultar reemplazo de rabeprazol.",
         "EMA SmPC Odefsey", "prescriber", False,
         "Valorar famotidina separada estrictamente o esquema VIH compatible con IBP (Biktarvy/Dovato)."),

        ("rilpivirine", "rifampin", "major", "PK", ("CYP3A4 (AUC rilpivirina -80 %)",),
         "CONTRAINDICADO: Rifampicina destruye Rilpivirina (Odefsey/Juluca)",
         "NO combinar Rifampicina con Odefsey, Juluca o Rilpivirina",
         "Rifampicina reduce un 80 % la concentración de rilpivirina, causando rebote viral del VIH.",
         "EMA/FDA SmPC HIV (RED) / SmPC Odefsey: contraindicación absoluta.",
         ("rebote de carga viral VIH",),
         "Coordinar inmediatamente con infectología para adecuar el esquema VIH durante tratamiento de tuberculosis.",
         "WHO HIV-TB Guidelines", "prescriber", False,
         "En coinfección TB+VIH con rifampicina, las guías OMS recomiendan TLD con dolutegravir ajustado a 50 mg cada 12 horas o esquema con efavirenz."),

        ("rilpivirine", "carbamazepine", "major", "PK", ("CYP3A4 (inducción potente)",),
         "CONTRAINDICADO: Carbamazepina desploma Rilpivirina (Odefsey/Juluca)",
         "NO mezclar Carbamazepina con Odefsey/Juluca",
         "Carbamazepina acelera la eliminación de rilpivirina y puede hacer fracasar el control del VIH.",
         "EMA/FDA SmPC HIV (RED): contraindicación absoluta.",
         ("rebote viral del VIH",),
         "NO suspender ninguno de golpe; coordinar neurología e infectología.",
         "EMA SmPC Odefsey", "prescriber", False,
         "Valorar antiepiléptico sin inducción enzimática (levetiracetam, lacosamida o valproato) manteniendo supresión VIH."),

        # --- HIV: Atazanavir (Evotaz) + PPIs / Rifampin ---
        ("atazanavir", "omeprazole", "major", "PK", ("pH gástrico (AUC atazanavir -75 %)",),
         "EVITAR / CONTRAINDICADO: Omeprazol desploma Atazanavir (Evotaz)",
         "Omeprazol bloquea la absorción de Atazanavir/Evotaz (riesgo de fallo VIH)",
         "Atazanavir necesita acidez en el estómago; omeprazol reduce drásticamente su absorción y amenaza la supresión del VIH.",
         "EMA SmPC Evotaz: no superar 20 mg de omeprazol tomado estrictamente 12 h separado solo en pacientes sin resistencias previas; en general evitar.",
         ("riesgo silencioso de rebote viral",),
         "NO suspender Evotaz; consultar con infectología alternativa antiácida segura.",
         "EMA SmPC Evotaz", "prescriber", False,
         "Preferir famotidina separada ≥10–12 h, o valorar cambio a Biktarvy/Dovato/Symtuza si requiere IBP diario."),

        ("atazanavir", "esomeprazole", "major", "PK", ("pH gástrico (disminución severa de absorción)",),
         "EVITAR: Esomeprazol reduce marcadamente Atazanavir (Evotaz)",
         "Esomeprazol frena la absorción de Atazanavir/Evotaz",
         "Los IBP reducen de forma importante la absorción gástrica de atazanavir.",
         "EMA SmPC Evotaz: evitar coadministración o restringir estrictamente bajo infectología.",
         ("riesgo de pérdida de eficacia antiviral",),
         "NO suspender Evotaz; consultar con infectología opción antiácida compatible.",
         "EMA SmPC Evotaz", "prescriber", False,
         "Valorar famotidina separada o esquema VIH no dependiente de pH gástrico."),

        ("atazanavir", "rifampin", "major", "PK", ("CYP3A4 (AUC atazanavir -72 %)",),
         "CONTRAINDICADO: Rifampicina anula Atazanavir (Evotaz)",
         "NO combinar Rifampicina con Evotaz/Atazanavir",
         "Rifampicina reduce >70 % los niveles de atazanavir provocando fracaso del tratamiento VIH.",
         "EMA/FDA SmPC HIV (RED): contraindicación absoluta.",
         ("rebote viral del VIH",),
         "Coordinar infectología para ajustar régimen VIH o sustituir rifampicina por rifabutina ajustada.",
         "WHO HIV-TB Guidelines", "prescriber", False,
         "En TB+VIH valorar transición a dolutegravir (50 mg c/12 h) con rifampicina, o rifabutina a dosis reducida si se mantiene inhibidor de proteasa."),

        # --- HIV: Tenofovir disoproxil (TDF: Truvada / TLD / Atripla / Delstrigo) + NSAIDs ---
        ("tenofovir disoproxil", "ibuprofen", "major", "PD", ("Nefrotoxicidad tubular proximal (TDF + AINE)",),
         "PRECAUCIÓN RENAL MAYOR: Ibuprofeno + Tenofovir disoproxilo TDF (Truvada/TLD)",
         "Evita usar Ibuprofeno seguido si tomas Truvada, TLD, Atripla o Tenofovir TDF (protege tus riñones)",
         "El tenofovir TDF se elimina por el riñón; sumar ibuprofeno (especialmente varios días o a dosis altas) reduce el flujo renal y puede desencadenar lesión renal aguda.",
         "EMA SmPC Truvada: evitar AINEs en dosis altas o múltiples con TDF; monitorizar creatinina/TFG si existió exposición.",
         ("hinchazón de piernas o párpados", "disminución de orina", "fatiga inusual"),
         "NO suspender Truvada/TLD; elegir un analgésico que no sobrecargue el riñón.",
         "EMA SmPC Truvada", "pharmacist", False,
         "Preferir paracetamol para dolor o fiebre (no daña el riñón con TDF); si necesitas antiinflamatorio crónico, consultar con infectología cambio de TDF a TAF (Descovy/Biktarvy)."),

        ("tenofovir disoproxil", "naproxen", "major", "PD", ("Nefrotoxicidad tubular proximal (TDF + AINE)",),
         "PRECAUCIÓN RENAL MAYOR: Naproxeno + Tenofovir disoproxilo TDF (Truvada/TLD)",
         "Evita Naproxeno repetido si usas Truvada, TLD o Tenofovir TDF (riesgo renal)",
         "Naproxeno junto con tenofovir TDF aumenta el riesgo de daño renal agudo y tubulopatía.",
         "SmPC Truvada: evitar AINEs repetidos o a dosis altas junto a TDF.",
         ("disminución de orina", "edema en tobillos", "náuseas"),
         "NO suspender el antirretroviral/PrEP; preferir paracetamol o consultar control de creatinina.",
         "EMA SmPC Truvada", "pharmacist", False,
         "Sustituir naproxeno por paracetamol para analgesia común; si el AINE es imprescindible, valorar con infectología cambio de TDF a TAF."),

        ("tenofovir disoproxil", "diclofenac", "major", "PD", ("Nefrotoxicidad tubular proximal (TDF + AINE)",),
         "PRECAUCIÓN RENAL MAYOR: Diclofenaco + Tenofovir disoproxilo TDF (Truvada/TLD)",
         "Evita Diclofenaco si tomas Truvada, TLD o Tenofovir TDF (protege tu riñón)",
         "Diclofenaco oral o inyectable sumado a tenofovir TDF eleva de forma importante el riesgo de insuficiencia renal aguda.",
         "SmPC Truvada: riesgo documentado de lesión renal aguda con AINEs + TDF.",
         ("menor volumen de orina", "hinchazón de piernas"),
         "NO suspender Truvada/TLD; evitar diclofenaco sistémico y optar por analgésico seguro para el riñón.",
         "EMA SmPC Truvada", "pharmacist", False,
         "Preferir paracetamol o medidas tópicas locales; si requiere antiinflamatorio crónico, evaluar con infectología transición a TAF."),

        ("tenofovir disoproxil", "ketorolac", "major", "PD", ("Nefrotoxicidad aguda alta (TDF + Ketorolaco)",),
         "EVITAR: Ketorolaco + Tenofovir disoproxilo TDF (alto riesgo renal agudo)",
         "Evita Ketorolaco si usas Truvada, TLD o Tenofovir TDF",
         "Ketorolaco es uno de los antiinflamatorios más agresivos para el riñón y junto a TDF multiplica el riesgo de fallo renal agudo.",
         "EMA/FDA SmPC & OMS VIH: evitar AINEs potentes (ketorolaco) con TDF.",
         ("disminución brusca de orina", "edema", "malestar general"),
         "NO suspender TDF; solicitar alternativa analgésica sin nefrotoxicidad.",
         "Farmacología Clínica", "prescriber", False,
         "Preferir paracetamol o metamizol (según país y perfil hematológico) en lugar de ketorolaco."),

        ("tenofovir disoproxil", "meloxicam", "major", "PD", ("Nefrotoxicidad tubular proximal (TDF + AINE)",),
         "PRECAUCIÓN RENAL: Meloxicam + Tenofovir disoproxilo TDF (Truvada/TLD)",
         "Evita usar Meloxicam crónico con Truvada, TLD o Tenofovir TDF",
         "Meloxicam puede reducir el riego renal y potenciar la toxicidad renal de tenofovir TDF.",
         "EMA/FDA SmPC & OMS VIH: evitar AINEs prolongados o vigilar creatinina con TDF.",
         ("edema en tobillos", "menor cantidad de orina"),
         "Consultar con el médico alternativa analgésica o valorar cambio de TDF a TAF si el AINE es crónico.",
         "EMA SmPC Truvada", "prescriber", False,
         "Preferir paracetamol para dolor ocasional o evaluar transición TDF→TAF con infectología."),

        ("tenofovir disoproxil", "celecoxib", "moderate", "PD", ("Nefrotoxicidad aditiva (TDF + COX-2)",),
         "PRECAUCIÓN RENAL: Celecoxib + Tenofovir disoproxilo TDF",
         "Vigila tus riñones si tomas Celecoxib con Truvada/TLD (evita usos prolongados)",
         "Aunque irrita menos el estómago, celecoxib sigue reduciendo el flujo renal y puede sumarse a la carga renal del tenofovir TDF.",
         "EMA/FDA SmPC & OMS VIH: precaución renal con inhibidores COX-2 junto a TDF; monitorizar TFG.",
         ("edema en piernas", "disminución de orina"),
         "Usar la dosis mínima por el menor tiempo posible y controlar función renal.",
         "EMA SmPC Truvada", "prescriber", False,
         "Preferir paracetamol para analgesia puntual o consultar transición de TDF a TAF si requiere terapia antiinflamatoria sostenida."),

        # --- HIV: Elvitegravir (Genvoya) + Cations & Doravirine (Delstrigo) + Inducers ---
        ("elvitegravir", "almagate", "major", "PK", ("Quelación por cationes Al/Mg",),
         "SEPARAR HORARIOS: Antiácido (Almagato) reduce absorción de Elvitegravir (Genvoya)",
         "NO tomes Almax/antiácidos a la misma hora que Genvoya",
         "El aluminio y magnesio del antiácido atrapan al elvitegravir en el estómago e impiden que proteja contra el VIH.",
         "EMA SmPC Genvoya: separar estrictamente ≥4 horas entre Genvoya y antiácidos con Al/Mg.",
         ("riesgo silencioso de rebote viral",),
         "Separar al menos 4 horas (antes o después) entre Genvoya y cualquier antiácido o mineral.",
         "EMA SmPC Genvoya", "pharmacist", True,
         "Respetar una separación de ≥4 h en el pastillero (o usar famotidina/IBP que no quelan elvitegravir) resuelve el problema."),

        ("elvitegravir", "calcium carbonate", "major", "PK", ("Quelación por cationes Ca2+",),
         "SEPARAR HORARIOS: Calcio reduce absorción de Elvitegravir (Genvoya)",
         "Separa tu suplemento de Calcio al menos 4 horas de Genvoya",
         "Los suplementos de calcio disminuyen la absorción de elvitegravir si se tragan juntos.",
         "EMA SmPC Genvoya: separar ≥4 horas de cationes polivalentes.",
         ("riesgo de pérdida de eficacia antiviral",),
         "Programar Genvoya y el calcio en franjas separadas al menos 4 horas.",
         "EMA SmPC Genvoya", "pharmacist", True,
         "Mantener ambos medicamentos separando el horario en el pastillero ≥4 horas."),

        ("elvitegravir", "ferrous sulfate", "major", "PK", ("Quelación por hierro Fe2+",),
         "SEPARAR HORARIOS: Hierro reduce absorción de Elvitegravir (Genvoya)",
         "Separa tu suplemento de Hierro al menos 4 horas de Genvoya",
         "El hierro bloquea la absorción intestinal de elvitegravir si se toman a la vez.",
         "EMA SmPC Genvoya: separar ≥4 horas.",
         ("riesgo de pérdida de supresión viral",),
         "Separar hierro y Genvoya al menos 4 horas en el pastillero.",
         "EMA SmPC Genvoya", "pharmacist", True,
         "Separar los horarios ≥4 horas evita el choque sin suspender el hierro ni Genvoya."),

        ("doravirine", "rifampin", "major", "PK", ("CYP3A4 (AUC doravirina -88 %)",),
         "CONTRAINDICADO: Rifampicina destruye Doravirina (Delstrigo/Pifeltro)",
         "NO combinar Rifampicina con Delstrigo o Doravirina",
         "Rifampicina reduce casi un 90 % los niveles de doravirina, causando pérdida del control del VIH.",
         "EMA/FDA SmPC Delstrigo (Contraindicación EMA/FDA): contraindicación absoluta.",
         ("rebote viral VIH",),
         "Coordinar inmediatamente con infectología (rifabutina requiere doravirina 100 mg c/12 h, o cambio a esquema compatible).",
         "EMA SmPC Delstrigo", "prescriber", False,
         "Consultar con infectología cambio a TLD con dolutegravir 50 mg c/12 h durante rifampicina, o usar rifabutina con refuerzo de doravirina."),

        ("doravirine", "carbamazepine", "major", "PK", ("CYP3A4 (inducción potente)",),
         "CONTRAINDICADO: Carbamazepina anula Doravirina (Delstrigo/Pifeltro)",
         "NO combinar Carbamazepina con Delstrigo/Doravirina",
         "Carbamazepina desploma los niveles de doravirina y amenaza el control del VIH.",
         "EMA/FDA SmPC Delstrigo (Contraindicación EMA/FDA): contraindicación absoluta.",
         ("pérdida de supresión viral",),
         "NO suspender ninguno de golpe; coordinar neurología e infectología.",
         "EMA SmPC Delstrigo", "prescriber", False,
         "Preferir antiepiléptico no inductor (levetiracetam, lamotrigina o lacosamida) junto a Delstrigo."),

        # --- Naltrexone (Mysimba / Contrave) + ALL Opioid Analgesics ---
        ("naltrexone", "tramadol", "major", "PD", ("Antagonismo receptor µ-opioide (abstinencia aguda / bloqueo analgésico)",),
         "CONTRAINDICADO: Naltrexona (Mysimba/Contrave) + Tramadol (anula analgesia / abstinencia)",
         "NO combinar Mysimba/Contrave (Naltrexona) con Tramadol (Zaldiar/Skudexa)",
         "La naltrexona bloquea los receptores opioides: anula el alivio del dolor del tramadol y puede provocar un cuadro súbito de abstinencia aguda, y además el bupropión del mismo comprimido suma riesgo de convulsiones y serotonina.",
         "EMA/FDA SmPC Mysimba/Contrave: contraindicación formal con analgésicos opioides (requiere lavado ≥7–10 días antes de opioides).",
         ("dolor incontrolable", "sudoración, temblor, náuseas intensas o agitación (abstinencia)", "convulsiones"),
         "Suspender Mysimba/Contrave si requieres cirugía o analgesia opioide y consultar al médico alternativa no opioide.",
         "EMA / FDA SmPC Mysimba & Contrave", "prescriber", False,
         "Para dolor agudo mientras tomas Mysimba/Contrave, usar analgésicos NO opioides (paracetamol o AINEs como ibuprofeno/naproxeno si no hay contraindicación renal/gástrica)."),

        ("naltrexone", "codeine", "major", "PD", ("Antagonismo receptor µ-opioide",),
         "CONTRAINDICADO: Naltrexona (Mysimba/Contrave) + Codeína (anula efecto / abstinencia)",
         "NO combinar Mysimba/Contrave (Naltrexona) con Codeína",
         "La naltrexona bloquea completamente el efecto de la codeína (y bupropión además bloquea su activación CYP2D6), dejando el dolor sin alivio o disparando abstinencia.",
         "EMA/FDA SmPC Mysimba: contraindicado con opioides.",
         ("falta total de alivio del dolor", "malestar agudo o abstinencia"),
         "Elegir analgésico o antitusivo sin opioides.",
         "EMA / FDA SmPC Mysimba", "pharmacist", False,
         "Para dolor preferir paracetamol o AINEs; para tos seca consultar alternativas no opioides."),

        ("naltrexone", "oxycodone", "major", "PD", ("Antagonismo receptor µ-opioide (abstinencia aguda severa)",),
         "CONTRAINDICADO: Naltrexona (Mysimba/Contrave) + Oxicodona (abstinencia aguda / riesgo sobredosis)",
         "PELIGRO: NO mezclar Mysimba/Contrave (Naltrexona) con Oxicodona (Targin/OxyContin)",
         "Naltrexona desplaza bruscamente a la oxicodona causando abstinencia aguda severa; intentar 'vencer' el bloqueo tomando más oxicodona puede causar sobredosis mortal.",
         "FDA/EMA Boxed Contraindication: contraindicado absolutamente en usuarios de opioides crónicos o agudos.",
         ("sudoración profusa, escalofríos, vómitos y dolor intenso (abstinencia)", "somnolencia extrema o paro respiratorio si se subió dosis"),
         "NO iniciar Mysimba/Contrave si tomas oxicodona; consultar de inmediato al médico.",
         "EMA / FDA SmPC Mysimba & Contrave", "prescriber", False,
         "En pacientes que requieren opioides crónicos, valorar con el médico opciones para control de peso sin naltrexona (p. ej. semaglutida, liraglutida o tirzepatida según perfil)."),

        ("naltrexone", "morphine", "major", "PD", ("Antagonismo receptor µ-opioide (abstinencia aguda severa)",),
         "CONTRAINDICADO: Naltrexona (Mysimba/Contrave) + Morfina",
         "PELIGRO: NO mezclar Naltrexona/Mysimba con Morfina",
         "La naltrexona bloquea a la morfina provocando abstinencia aguda severa y pérdida completa del control del dolor.",
         "FDA/EMA Contraindication: requiere suspensión previa de opioides.",
         ("abstinencia aguda severa", "dolor intenso no controlado"),
         "Contactar inmediatamente al equipo médico antes de administrar.",
         "EMA / FDA SmPC Mysimba", "prescriber", False,
         "Usar analgesia no opioide o suspender Mysimba con anticipación planificada si se prevé procedimiento quirúrgico."),

        ("naltrexone", "hydrocodone", "major", "PD", ("Antagonismo receptor µ-opioide",),
         "CONTRAINDICADO: Naltrexona (Mysimba/Contrave) + Hidrocodona (Sinalgen)",
         "NO combinar Mysimba/Contrave con Sinalgen/Hidrocodona",
         "Naltrexona bloquea el efecto analgésico de hidrocodona y puede desencadenar síntomas agudos de abstinencia.",
         "FDA/EMA SmPC Contrave: contraindicado con todos los agonistas opioides.",
         ("dolor no controlado", "náuseas, sudoración y agitación aguda"),
         "Consultar alternativa analgésica sin opioides.",
         "EMA / FDA SmPC Contrave", "prescriber", False,
         "Sustituir por paracetamol o AINEs (ibuprofeno/naproxeno) salvo contraindicación."),

        ("naltrexone", "fentanyl", "major", "PD", ("Antagonismo receptor µ-opioide (abstinencia severa / sobredosis)",),
         "CONTRAINDICADO: Naltrexona (Mysimba/Contrave) + Fentanilo",
         "PELIGRO: NO mezclar Naltrexona/Mysimba con Fentanilo",
         "Mezclar naltrexona con parches o dosis de fentanilo desencadena abstinencia aguda intensa y riesgo vital si se intenta compensar con más opioide.",
         "FDA/EMA Contraindication.",
         ("abstinencia aguda grave", "dolor severo"),
         "NO iniciar Mysimba/Contrave si usas fentanilo; avisar siempre a anestesia antes de cualquier cirugía.",
         "EMA / FDA SmPC Mysimba", "prescriber", False,
         "Valorar con el médico alternativas de manejo del peso sin antagonistas opioides."),

        ("naltrexone", "buprenorphine", "major", "PD", ("Antagonismo receptor µ-opioide",),
         "CONTRAINDICADO: Naltrexona (Mysimba/Contrave) + Buprenorfina",
         "NO mezclar Naltrexona/Mysimba con parches o comprimidos de Buprenorfina",
         "Naltrexona antagoniza los receptores opioides causando abstinencia o pérdida de analgesia.",
         "EMA/FDA SmPC Mysimba: contraindicado con opioides parciales o totales.",
         ("abstinencia aguda", "reaparición súbita de dolor"),
         "Consultar al médico opción de manejo del peso compatible.",
         "EMA / FDA SmPC Mysimba", "prescriber", False,
         "Elegir alternativa sin naltrexona (p. ej. análogos GLP-1 o intervención nutricional supervisada)."),

        # --- Tuberculosis: Isoniazid & Rifabutin ---
        ("isoniazid", "acetaminophen", "major", "PD", ("Hepatotoxicidad aditiva (CYP2E1)",),
         "PRECAUCIÓN HEPÁTICA: Isoniazida (RHZE/Rifater/Rifinah) + Paracetamol",
         "Si tomas tratamiento para tuberculosis (Isoniazida), limita al mínimo el Paracetamol (riesgo hepático)",
         "Isoniazida altera el metabolismo hepático del paracetamol y favorece la acumulación de metabolitos tóxicos para el hígado, incluso a dosis normales repetidas.",
         "Farmacología clínica / Guías TB: evitar paracetamol frecuente o limitar estrictamente a ≤2 g/día por pocos días con control de transaminasas.",
         ("piel u ojos amarillos", "orina oscura", "náuseas o dolor bajo las costillas derechas"),
         "Consultar al médico el analgésico más seguro y nunca superar 2 g/día de paracetamol ni sumar alcohol.",
         "WHO TB Guidelines / Farmacología Clínica", "prescriber", False,
         "Para dolor leve puntual limitar paracetamol a dosis mínima breve (≤1,5–2 g/día) o valorar ibuprofeno puntual si no hay contraindicación gástrica/renal."),

        ("isoniazid", "carbamazepine", "major", "PK", ("CYP3A4 / CYP2C19 (toxicidad por carbamazepina + hepatotoxicidad)",),
         "ALERTA MAYOR: Isoniazida eleva peligrosamente Carbamazepina (neurotoxicidad y daño hepático)",
         "Isoniazida (tuberculosis) acumula Carbamazepina y puede causar mareos, visión doble o daño hepático",
         "Isoniazida frena la eliminación de carbamazepina elevando sus niveles rápidamente, y además ambos medicamentos sobrecargan el hígado.",
         "Inhibición CYP por isoniazida dispara niveles de carbamazepina 50–100 % en días; exige monitorización sérica y ajuste.",
         ("mareo intenso o inestabilidad al caminar", "visión doble", "orina oscura o piel amarilla"),
         "NO suspender carbamazepina de golpe; coordinar neurología e infectología para medir niveles y ajustar dosis.",
         "WHO TB Guidelines / FDA Label", "prescriber", False,
         "Monitorizar niveles séricos de carbamazepina y transaminasas, o valorar transición neurológica a levetiracetam (sin metabolismo CYP ni hepatotoxicidad)."),

        ("isoniazid", "phenytoin", "major", "PK", ("CYP2C19 / CYP2C9 (toxicidad por fenitoína)",),
         "ALERTA MAYOR: Isoniazida dispara niveles de Fenitoína (ataxia / nistagmo)",
         "Isoniazida (tuberculosis) puede acumular Fenitoína a niveles tóxicos",
         "Isoniazida inhibe la eliminación hepática de fenitoína, pudiendo causar mareo severo, tropiezos, habla arrastrada o somnolencia.",
         "Inhibición CYP2C19/2C9 por isoniazida (más pronunciada en acetiladores lentos); monitorizar fenitoína sérica.",
         ("mareo severo o falta de equilibrio", "visión doble", "habla arrastrada"),
         "NO suspender fenitoína de golpe; solicitar control sérico de fenitoína y ajuste médico.",
         "FDA Label / Guías TB", "prescriber", False,
         "Ajustar dosis según niveles plasmáticos o valorar con neurología cambio a levetiracetam."),

        ("rifabutin", "clarithromycin", "major", "PK", ("CYP3A4 (toxicidad por rifabutina: uveítis y neutropenia)",),
         "ALERTA MAYOR: Claritromicina dispara Rifabutina (riesgo de uveítis ocular y neutropenia)",
         "Claritromicina acumula Rifabutina (Talicia/Mycobutin) y puede inflamar los ojos o bajar defensas",
         "Claritromicina inhibe CYP3A4 y eleva los niveles de rifabutina, aumentando el riesgo de dolor ocular (uveítis), artralgias y bajada de glóbulos blancos.",
         "EMA/FDA SmPC Mycobutin: evitar o reducir rifabutina a 150–300 mg/día con vigilancia ocular y hemograma.",
         ("ojo rojo, dolor ocular o visión borrosa", "fiebre o dolor de garganta"),
         "Consultar al médico antes de combinar claritromicina con rifabutina (Talicia).",
         "FDA / EMA SmPC Mycobutin", "prescriber", False,
         "Para erradicar H. pylori usar un solo esquema completo (p. ej. Talicia SIN claritromicina, o Pylera) y para infecciones respiratorias elegir antibiótico sin inhibición CYP3A4 como amoxicilina o azitromicina."),

        ("rifabutin", "ritonavir", "major", "PK", ("CYP3A4 (AUC rifabutina ×4 — uveítis)",),
         "AJUSTE OBLIGATORIO: Ritonavir cuadruplica Rifabutina (riesgo de uveítis y neutropenia)",
         "Ritonavir (Kaletra/Paxlovid) acumula mucho la Rifabutina — requiere reducción estricta de dosis",
         "Ritonavir bloquea CYP3A4 y multiplica 4 veces los niveles de rifabutina, elevando riesgo de inflamación ocular severa y bajada de defensas.",
         "WHO TB-HIV: con ritonavir/cobicistat reducir rifabutina a 150 mg 3 veces por semana o 150 mg/día según guía.",
         ("dolor ocular, enrojecimiento o visión borrosa", "fiebre persistente"),
         "Coordinar inmediatamente con infectología el ajuste exacto de rifabutina.",
         "WHO HIV-TB Guidelines", "prescriber", False,
         "Reducir dosis de rifabutina a 150 mg 3×/semana bajo infectología y vigilar hemograma y síntomas oculares."),

        ("rifabutin", "cobicistat", "major", "PK", ("CYP3A4 (AUC rifabutina ×4 — uveítis)",),
         "AJUSTE OBLIGATORIO: Cobicistat (Symtuza/Genvoya/Evotaz) cuadruplica Rifabutina",
         "Cobicistat acumula la Rifabutina y puede causar inflamación ocular o bajada de defensas",
         "Cobicistat inhibe fuertemente CYP3A4 y eleva 4 veces el metabolito activo de rifabutina.",
         "EMA SmPC Symtuza: reducir rifabutina a 150 mg en días alternos (3×/semana) con vigilancia estrecha.",
         ("ojo rojo o dolor ocular", "fiebre o fatiga severa"),
         "Confirmar ajuste estricto de dosis con infectología.",
         "EMA SmPC Symtuza", "prescriber", False,
         "Ajustar rifabutina a 150 mg 3 veces/semana o valorar esquema VIH sin potenciador (p. ej. dolutegravir) si se requiere tratamiento antituberculoso prolongado."),

        # --- Parkinson (Entacapone), Diabetes (Pioglitazone / Saxagliptin) & Zidovudine ---
        ("entacapone", "ferrous sulfate", "moderate", "PK", ("Quelación gastrointestinal por hierro",),
         "SEPARAR HORARIOS: Hierro reduce absorción de Entacapona (Stalevo)",
         "Separa tu suplemento de Hierro al menos 2–3 horas de Stalevo/Entacapona",
         "El hierro se une químicamente a la entacapona (y a la levodopa) en el estómago, reduciendo el control de los síntomas de Parkinson.",
         "EMA SmPC Stalevo / Comtan: separar al menos 2–3 horas de cualquier preparado con hierro.",
         ("reaparición temprana de rigidez o temblor (periodos OFF)",),
         "Programar el hierro en otra franja del día separada ≥2–3 horas de Stalevo.",
         "EMA SmPC Stalevo", "pharmacist", True,
         "No es necesario suspender ninguno: separar horarios ≥2–3 h en el pastillero resuelve completamente el choque."),

        ("pioglitazone", "gemfibrozil", "major", "PK", ("CYP2C8 (AUC pioglitazona ×3)",),
         "AJUSTE OBLIGATORIO: Gemfibrozilo triplica Pioglitazona (Competact/Actos)",
         "Gemfibrozilo multiplica por 3 los niveles de Pioglitazona (riesgo de hinchazón e hipoglucemia)",
         "Gemfibrozilo bloquea CYP2C8, acumulando pioglitazona y disparando el riesgo de retención de líquidos, fallo cardíaco e hipoglucemia.",
         "FDA/EMA SmPC Actos: tope máximo 15 mg/día de pioglitazona si se combina con gemfibrozilo (o cambiar fibrato).",
         ("hinchazón rápida de tobillos", "falta de aire", "sudor frío o temblor"),
         "Consultar con el médico para limitar pioglitazona a ≤15 mg/día o cambiar gemfibrozilo.",
         "EMA / FDA SmPC Actos", "prescriber", False,
         "Sustituir gemfibrozilo por fenofibrato (no inhibe CYP2C8) o valorar antidiabético alternativo como iSGLT2 (empagliflozina/dapagliflozina)."),

        ("saxagliptin", "clarithromycin", "moderate", "PK", ("CYP3A4 (eleva saxagliptina)",),
         "AJUSTE DE DOSIS: Claritromicina eleva Saxagliptina (Kombiglyze/Qtern/Onglyza)",
         "Con Claritromicina, la dosis de Saxagliptina no debe superar 2,5 mg/día",
         "Claritromicina inhibe CYP3A4 y eleva las concentraciones de saxagliptina.",
         "EMA/FDA SmPC Onglyza & Kombiglyze: limitar saxagliptina a 2,5 mg/día con inhibidores potentes CYP3A4.",
         ("mareo o sudor frío si se combina con insulina/sulfonilurea",),
         "Consultar con médico o farmacéutico sobre el antibiótico alternativo o ajuste temporal.",
         "EMA / FDA SmPC Onglyza", "prescriber", False,
         "Si el antibiótico permite elegir, azitromicina o amoxicilina no alteran CYP3A4; si se mantiene terapia crónica con inhibidor CYP3A4, linagliptina o sitagliptina no requieren ajuste por CYP3A4."),

        ("saxagliptin", "ritonavir", "major", "PK", ("CYP3A4 (inhibición extrema)",),
         "AJUSTE OBLIGATORIO: Ritonavir (Kaletra/Paxlovid) eleva Saxagliptina",
         "Con Ritonavir/Paxlovid, Saxagliptina debe reducirse a máximo 2,5 mg/día",
         "Ritonavir bloquea CYP3A4 y multiplica los niveles de saxagliptina.",
         "EMA/FDA SmPC Onglyza: tope máximo 2,5 mg/día de saxagliptina.",
         ("hipoglucemia si usa insulina/sulfonilureas",),
         "Consultar ajuste temporal con el médico (especialmente si es Kombiglyze 5 mg).",
         "EMA SmPC Onglyza", "prescriber", False,
         "Para tratamiento crónico junto a ritonavir/cobicistat, preferir sitagliptina, vildagliptina o linagliptina (no requieren reducción por CYP3A4)."),

        ("saxagliptin", "cobicistat", "major", "PK", ("CYP3A4 (inhibición extrema)",),
         "AJUSTE OBLIGATORIO: Cobicistat (Symtuza/Genvoya/Evotaz) eleva Saxagliptina",
         "Con Symtuza/Genvoya/Evotaz, la dosis máxima de Saxagliptina es 2,5 mg/día",
         "Cobicistat inhibe fuertemente CYP3A4 y aumenta los niveles de saxagliptina.",
         "EMA SmPC Onglyza: limitar a 2,5 mg/día o elegir otro DPP-4i.",
         ("hipoglucemia si se combina con insulina/sulfonilurea",),
         "Confirmar con el médico dosis de 2,5 mg o cambio a otro inhibidor DPP-4.",
         "EMA SmPC Onglyza", "prescriber", False,
         "Preferir sitagliptina, linagliptina o un iSGLT2 (dapagliflozina/empagliflozina) sin dependencia CYP3A4."),

        ("zidovudine", "sulfamethoxazole", "moderate", "PD", ("Mielosupresión aditiva (anemia / neutropenia)",),
         "VIGILANCIA HEMATOLÓGICA: Zidovudina (Combivir) + Cotrimoxazol (Bactrim/Septrin)",
         "Zidovudina y Cotrimoxazol juntos pueden bajar defensas o glóbulos rojos (vigilar hemograma)",
         "Ambos medicamentos pueden frenar la médula ósea y aumentar el riesgo de anemia o neutropenia.",
         "EMA/FDA SmPC & OMS VIH: monitorizar hemograma completo si se usan juntos (especialmente a dosis altas de tratamiento).",
         ("fatiga extrema o palidez", "fiebre o infecciones frecuentes"),
         "NO suspender ninguno sin indicación médica; realizar control de hemograma.",
         "WHO HIV Guidelines", "prescriber", False,
         "Cuando es profilaxis habitual en VIH se tolera bajo seguimiento hematológico; en esquemas VIH actuales suele preferirse TDF/TAF o abacavir en lugar de zidovudina."),

        # --- v1.5.0 Clinical Quick-Wins: HIV/TB (TLD+RHZE, Biktarvy+Rifampin/Mg/Fe) & Levothyroxine+Metformin ---
        ("dolutegravir", "rifampin", "major", "PK", ("UGT1A1 + CYP3A4 (inducción fuerte · AUC -54 % / Ctau -72 %)",),
         "AJUSTE OBLIGATORIO (VIH-TB): Rifampicina desploma Dolutegravir → duplicar a 50 mg c/12 h",
         "Con Rifampicina (tuberculosis) debes coordinar hoy un refuerzo adicional de Dolutegravir cada 12 horas",
         "Rifampicina acelera fuertemente la eliminación de dolutegravir (TLD/Dovato/Tivicay), reduciendo sus niveles en sangre a menos de la mitad y poniendo en riesgo el control del VIH si se mantiene en una sola toma diaria.",
         "EMA/FDA SmPC Tivicay & Guías OMS VIH-TB: administrar dolutegravir 50 mg cada 12 horas (añadir una dosis extra de 50 mg a las 12 h del comprimido TLD) durante todo el tratamiento con rifampicina y hasta 2 semanas después de suspenderla.",
         ("riesgo de rebote de carga viral VIH o resistencia si no se ajusta la dosis",),
         "NO suspendas ni el tratamiento VIH ni el de tuberculosis: coordina HOY con infectología añadir Dolutegravir 50 mg a las 12 horas (o valorar rifabutina si corresponde).",
         "EMA / FDA SmPC Tivicay & OMS Guías VIH-TB", "prescriber", False,
         "En coinfección VIH+TB con TLD + rifampicina, las guías OMS/FDA indican añadir Dolutegravir 50 mg separado 12 horas de la toma de TLD durante todo el esquema con rifampicina + 14 días posteriores."),

        ("bictegravir", "rifampin", "major", "PK", ("CYP3A4 + UGT1A1 (AUC bictegravir -75 % · CONTRAINDICADO)",),
         "CONTRAINDICADO: Rifampicina desploma Bictegravir (Biktarvy) ~75 %",
         "NO combinar Rifampicina con Biktarvy (riesgo alto de rebote viral del VIH)",
         "Rifampicina induce simultáneamente CYP3A4 y UGT1A1, reduciendo 75 % la concentración de bictegravir y anulando la protección frente al VIH (a diferencia de dolutegravir, no puede compensarse duplicando dosis).",
         "FDA/EMA SmPC Biktarvy: coadministración estrictamente CONTRAINDICADA por pérdida de eficacia virológica y resistencia.",
         ("riesgo de fracaso terapéutico y rebote de carga viral VIH",),
         "Coordinar HOY con infectología para cambiar temporalmente el esquema antirretroviral o sustituir rifampicina según protocolo VIH-TB.",
         "FDA / EMA SmPC Biktarvy & OMS Guías VIH-TB", "prescriber", False,
         "Durante tratamiento antituberculoso con rifampicina, las guías OMS/NIH recomiendan transicionar a esquema con Dolutegravir (50 mg c/12 h) o Efavirenz, o bien usar rifabutina según disponibilidad."),

        ("bictegravir", "magnesium", "major", "PK", ("Quelación gastrointestinal por cationes Mg2+",),
         "SEPARAR HORARIOS: Magnesio reduce drásticamente la absorción de Bictegravir (Biktarvy)",
         "Separa tu suplemento de Magnesio de Biktarvy (no los tomes juntos)",
         "El magnesio se une químicamente al bictegravir en el estómago e impide que se absorba correctamente, pudiendo reducir su eficacia frente al VIH.",
         "FDA/EMA SmPC Biktarvy: los cationes polivalentes (Mg2+, Al3+) reducen el AUC de bictegravir hasta ~79 %. Tomar Biktarvy al menos 2 horas ANTES o 6 horas DESPUÉS de suplementos/antiácidos con magnesio.",
         ("riesgo de pérdida de control viral del VIH si se toman juntos de forma repetida",),
         "No suspendas Biktarvy: programa el suplemento de magnesio en otra franja del día (Biktarvy ≥2 h antes o ≥6 h después del magnesio).",
         "FDA / EMA SmPC Biktarvy", "pharmacist", True,
         "No es necesario suspender el tratamiento VIH: separar el magnesio ≥2 h después o ≥6 h antes de Biktarvy en el pastillero resuelve completamente la quelación."),

        ("bictegravir", "ferrous sulfate", "major", "PK", ("Quelación gastrointestinal por cationes Fe2+",),
         "SEPARAR HORARIOS: Hierro reduce absorción de Bictegravir (Biktarvy) en ayunas",
         "Separa tu suplemento de Hierro de Biktarvy (o consulta tomarlos juntos solo CON comida)",
         "En ayunas, el hierro atrapa al bictegravir en el estómago y disminuye su absorción.",
         "FDA/EMA SmPC Biktarvy: separar ≥2 horas antes o ≥6 horas después del hierro en ayunas, o administrar simultáneamente únicamente junto a una comida completa.",
         ("riesgo de menor absorción del antirretroviral en ayunas",),
         "Separar el hierro ≥2 h después o ≥6 h antes de Biktarvy (o coordinar toma conjunta estrictamente con comida completa).",
         "FDA / EMA SmPC Biktarvy", "pharmacist", True,
         "Separar los horarios en el pastillero (o administrar juntos únicamente con una comida completa según ficha técnica Biktarvy) evita la pérdida de absorción."),

        ("dolutegravir", "magnesium", "major", "PK", ("Quelación gastrointestinal por cationes Mg2+",),
         "SEPARAR HORARIOS: Magnesio reduce la absorción de Dolutegravir (TLD/Dovato/Tivicay)",
         "Separa tu suplemento de Magnesio de Dolutegravir (no los tomes a la misma hora)",
         "El magnesio atrapa al dolutegravir en el tubo digestivo y puede disminuir hasta más de la mitad la cantidad que entra a tu sangre.",
         "FDA/EMA SmPC Tivicay/Dovato: administrar dolutegravir al menos 2 horas ANTES o 6 horas DESPUÉS de suplementos o antiácidos con magnesio/aluminio.",
         ("riesgo de menor concentración del tratamiento VIH si se toman juntos",),
         "Mantén Dolutegravir diario y separa el magnesio ≥2 h después (o tómalo ≥6 h antes) en el pastillero.",
         "FDA / EMA SmPC Tivicay", "pharmacist", True,
         "Separar el magnesio en otra franja horaria del pastillero (Dolutegravir ≥2 h antes o ≥6 h después) resuelve por completo esta interacción."),

        ("levothyroxine", "metformin", "minor", "PD", ("Modulación leve de TSH sin choque agudo",),
         "Nota tranquila (seguimiento habitual): Metformina + Levotiroxina (control periódico de TSH)",
         "Puedes tomar Levotiroxina y Metformina en el mismo tratamiento (solo control habitual de TSH)",
         "Metformina puede asociarse a descensos discretos de la TSH en controles de laboratorio sin causar síntomas ni requerir cambios urgentes; basta con mantener tus controles rutinarios de tiroides.",
         "Evidencia endocrinológica / FDA-AEMPS SmPC: metformina puede reducir modestamente la TSH sérica sin alterar T4 libre ni precipitar tirotoxicosis clínica; mantener seguimiento habitual de TSH/T4L al iniciar o ajustar dosis.",
         (),
         "Continuar ambos tratamientos en sus horarios habituales (Levotiroxina en ayunas con agua; Metformina con comidas) y controlar TSH en tu próximo examen de rutina.",
         "Endocrinología Clínica / Fichas Técnicas AEMPS-FDA", "shared", False,
         "Combinación plenamente compatible y habitual en consulta; no requiere cambiar de medicamento, solo mantener el control periódico habitual de TSH."),
    ]
    return [
        CuratedDdi(
            drug_a=a,
            drug_b=b,
            severity=sev,
            mechanism_type=mech,
            shared_pathways=pathways,
            title_es=title,
            patient_title_es=p_title,
            patient_summary_es=p_sum,
            clinical_detail_es=clin,
            red_flag_symptoms_es=red_flags,
            management_es=mgmt,
            source=src,
            resolution_owner=owner,
            spacing_solvable=spacing,
            alternative_discussion_es=alt_es,
        )
        for (a, b, sev, mech, pathways, title, p_title, p_sum, clin, red_flags, mgmt, src, owner, spacing, alt_es) in specs
    ]


# ---------------------------------------------------------------------------
# 7. Transversal Metadata & Pillbox Schedule Rules for ALL 21 New INNs
# ---------------------------------------------------------------------------
def build_extra_transversal_meta_v120(DrugTransversalMeta: type, DrugScheduleSpec: type) -> dict[str, object]:
    raw: dict[str, tuple] = {
        # inn: (role_es, indications, disc_class, disc_note, slot, food, sep_h, no_crush, swallow_note, consistent)
        "tenofovir disoproxil": ("Antirretroviral VIH / PrEP / Hepatitis B (vigilar riñón)", (), "never_stop_abruptly", "VITAL: no interrumpir sin infectología (riesgo de rebote viral/hepatitis B).", "with_breakfast", "either", 0, False, "Mantener hidratación adecuada y evitar AINEs frecuentes.", True),
        "rilpivirine": ("Antirretroviral VIH de mantenimiento diario (requiere comida completa)", (), "never_stop_abruptly", "VITAL: adherencia diaria estricta con comida y sin IBP.", "with_breakfast", "with_food_required", 0, False, "OBLIGATORIO tomar CON comida completa (no en ayunas ni solo batido); JAMÁS con omeprazol/IBP.", True),
        "lopinavir": ("Inhibidor de proteasa VIH (en Kaletra con ritonavir)", (), "never_stop_abruptly", "Nunca suspender sin infectología; avisar en farmacia por bloqueo CYP3A4.", "with_breakfast", "either", 0, True, "Tragar los comprimidos enteros sin partir ni masticar (pauta c/12 h).", True),
        "elvitegravir": ("Inhibidor de integrasa VIH (en Genvoya con cobicistat)", (), "never_stop_abruptly", "VITAL: adherencia diaria estricta.", "with_breakfast", "with_food_required", 4, False, "Tomar siempre CON comida y separar ≥4 horas de antiácidos, calcio, hierro o magnesio.", True),
        "doravirine": ("Antirretroviral VIH de mantenimiento diario (Delstrigo/Pifeltro)", (), "never_stop_abruptly", "VITAL: no suspender sin infectología.", "with_breakfast", "either", 0, False, "", True),
        "zidovudine": ("Antirretroviral VIH (vigilar hemograma)", (), "never_stop_abruptly", "No suspender sin infectología; cumplir controles de hemograma.", "with_breakfast", "either", 0, False, "Pauta habitual cada 12 horas.", True),
        "atazanavir": ("Inhibidor de proteasa VIH (Evotaz/Reyataz · CPIC UGT1A1)", (), "never_stop_abruptly", "Nunca suspender sin infectología; evitar IBP.", "with_breakfast", "with_food_required", 0, False, "Tomar siempre CON comida y beber abundante agua diariamente.", True),
        "isoniazid": ("Antituberculoso esencial de primera línea", ("infection_acute",), "complete_full_course", "Completar todos los meses indicados sin interrupciones (evita tuberculosis resistente).", "fasting_early", "empty_stomach", 0, False, "Mejor en ayunas (≥30–60 min antes del desayuno); prohibido alcohol.", True),
        "pyrazinamide": ("Antituberculoso de fase intensiva", ("infection_acute",), "complete_full_course", "Completar los meses de fase intensiva sin saltos; prohibido alcohol.", "fasting_early", "empty_stomach", 0, False, "Tomar junto al resto del esquema antituberculoso (o con comida ligera si causa náuseas).", True),
        "ethambutol": ("Antituberculoso bacteriostático (vigilar visión)", ("infection_acute",), "complete_full_course", "Completar fase indicada; avisar de inmediato ante visión borrosa o cambio de colores.", "fasting_early", "either", 2, False, "Separar ≥2 horas de antiácidos con aluminio.", True),
        "rifabutin": ("Rifamicina antibacteriana (H. pylori Talicia / micobacterias)", ("h_pylori", "infection_acute"), "complete_full_course", "Completar el ciclo exacto indicado; es normal que tiña la orina naranja.", "with_breakfast", "with_food_preferred", 0, False, "Orina/lágrimas naranjas son inofensivas (pueden teñir lentes de contacto blandos).", True),
        "sofosbuvir": ("Antiviral curativo para Hepatitis C (8–12 semanas)", ("infection_acute",), "complete_full_course", "VITAL: completar las 12 semanas sin saltar dosis para lograr la curación.", "with_breakfast", "either", 0, False, "Tragar entero a la misma hora cada día; jamás con amiodarona.", True),
        "velpatasvir": ("Antiviral curativo para Hepatitis C (en Epclusa)", ("infection_acute",), "complete_full_course", "Completar las 12 semanas; evitar omeprazol/IBP.", "with_breakfast", "either", 4, False, "Evitar IBP; separar antiácidos ≥4 horas.", True),
        "glecaprevir": ("Antiviral curativo para Hepatitis C (en Maviret · 8–12 semanas)", ("infection_acute",), "complete_full_course", "Completar el ciclo exacto sin interrupciones.", "with_breakfast", "with_food_required", 0, True, "Tomar siempre CON comida y tragar enteros los comprimidos.", True),
        "pibrentasvir": ("Antiviral curativo para Hepatitis C (en Maviret)", ("infection_acute",), "complete_full_course", "Completar todas las semanas indicadas.", "with_breakfast", "with_food_required", 0, True, "Tomar siempre CON comida.", True),
        "entacapone": ("Prolonga el efecto de levodopa en Parkinson (Stalevo/Comtan)", (), "never_stop_abruptly", "Nunca suspender bruscamente (riesgo de rigidez severa).", "before_breakfast", "before_meal_30_60m", 3, False, "Separar ≥2–3 h de suplementos de hierro; orina marrón-rojiza es normal e inofensiva.", True),
        "naltrexone": ("Control de peso (Mysimba/Contrave) o apoyo en abstinencia", (), "md_guided_pause_possible", "Suspender antes de cirugías/opioides según indicación médica.", "with_breakfast", "with_food_preferred", 0, True, "Tragar entero sin partir (en Mysimba/Contrave evitar comidas muy grasas).", True),
        "saxagliptin": ("Controla glucosa en diabetes tipo 2 (inhibidor DPP-4)", ("diabetes",), "never_stop_abruptly", "Mantener a diario junto a tu plan nutricional y controles de HbA1c.", "with_breakfast", "either", 0, True, "Tragar entero sin partir (sobre todo Kombiglyze XR).", True),
        "pioglitazone": ("Mejora sensibilidad a la insulina en diabetes tipo 2", ("diabetes",), "never_stop_abruptly", "Mantener constancia; avisar si aparece hinchazón de tobillos o falta de aire.", "with_breakfast", "either", 0, False, "", True),
        "orphenadrine": ("Relajante muscular para contractura aguda (ACB 3)", ("pain_inflammation",), "symptom_driven_prn", "Usar solo por pocos días; evitar en ≥65 años o si conduces.", "bedtime", "either", 0, True, "Tragar entero si es de liberación prolongada; produce somnolencia y boca seca.", False),
        "lixisenatide": ("Controla glucosa posprandial en diabetes tipo 2 (Soliqua)", ("diabetes",), "never_stop_abruptly", "Aplicar diariamente dentro de la hora previa a una comida.", "before_breakfast", "before_meal_30_60m", 0, False, "Inyección subcutánea dentro de la hora previa a la misma comida cada día.", True),
    }
    return {
        inn: DrugTransversalMeta(
            patient_role_es=role,
            default_indications=inds,
            discontinuation_class=disc_cls,
            discontinuation_note_es=disc_note,
            schedule=DrugScheduleSpec(
                slot,
                food,
                separate_cations_h=sep_h,
                do_not_crush=no_crush,
                swallowing_note_es=swallow_note,
                consistent_time_daily=consistent,
            ),
        )
        for inn, (role, inds, disc_cls, disc_note, slot, food, sep_h, no_crush, swallow_note, consistent) in raw.items()
    }
