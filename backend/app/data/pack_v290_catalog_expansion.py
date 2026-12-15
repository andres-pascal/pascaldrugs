"""Modular Pack v2.9.0 (Ola 1 Completa — 100% Clean-Room Commercial Expansion):
+54 high-impact missing INNs across all 14 WHO ATC chapters (headed by Tranexamic Acid B02AA02,
Linezolid, Meropenem, Ceftriaxone, Vancomycin, Oseltamivir, Theophylline, Epinephrine, Oxymetazoline,
Mebendazole, Nitazoxanide, Tinidazole, Captopril, Clonidine, Cholestyramine, Hydralazine, Amiloride,
Indomethacin, Misoprostol, Propylthiouracil, Desmopressin, Ulipristal, Methadone, Phenobarbital,
Rasagiline, Midazolam, Biperiden, Lacosamide, Pramipexole, Cabergoline, Methylergometrine, Cinacalcet,
Sodium Zirconium Cyclosilicate, Sevelamer, Fondaparinux, Glucagon, Acetazolamide, Brimonidine, Acitretin,
Nystatin, Nimodipine, Orlistat, Aprepitant, Ursodeoxycholic Acid, Zoledronic Acid, Risedronate,
Probenecid, Letrozole, Hydroxyurea, Cyclophosphamide, Lenalidomide, Olaparib, Upadacitinib, Adalimumab),
+14 high-frequency FDCs (ES/LATAM/Global), +Naloxone rescue upgrade & Sacubitril/Valsartan LATAM brands,
+full CYP/P-gp/UGT phenoconversion roles, PD tags, ACB/sedative burden, organ/pregnancy/exposure alerts,
and pillbox/transversal schedule metadata.

GOVERNANCE & CLEAN-ROOM NOTICE:
- 100% original bibliographic reference synthesis exclusively from public regulatory sources:
  FDA SPL / DailyMed (U.S. Public Domain), AEMPS CIMA Fichas Técnicas (Spain RISP), EMA EPAR SmPC,
  WHO Essential Medicines List (EML / AWaRe), and CPIC CC0.
- ZERO verbatim copying and ZERO ingestion from copyrighted commercial or NC databases.
- 0% PHI & 100% No-SaMD.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# 1. Extra verified brands & metadata upgrades for EXISTING INNs (zero duplicates)
# ---------------------------------------------------------------------------
EXTRA_ALIASES_BY_INN_EN_V290: dict[str, tuple[str, ...]] = {
    "naloxone": (
        "narcan",
        "nyxoid",
        "ventizolve",
        "naloxona nasal",
        "naloxona rescate",
        "naloxone nasal",
    ),
    "sacubitril/valsartan": (
        "uperio",
        "vymada",
        "valsartan sacubitrilo",
        "valsartán sacubitrilo",
        "valsartan/sacubitrilo",
        "valsartan/sacubitril",
        "sacubitril valsartan",
    ),
    "vitamin k": (
        "fitomenadiona rx",
        "vitamina k1 rx",
    ),
}

# Clean in-place metadata upgrade for existing Naloxone (rescue antidote + oral Targin component)
UPGRADE_DRUG_METADATA_V290: dict[str, dict[str, object]] = {
    "naloxone": {
        "inn_es": "Naloxona (Rescate sobredosis opioides / Componente oral)",
        "therapeutic_class_es": "Antídoto antagonista opioide (rescate nasal/IM de sobredosis · también componente oral en Targin)",
        "red_flag_symptoms_es": (
            "reaparición de somnolencia profunda o respiración lenta tras 30–90 min (su efecto es más corto que muchos opioides — llamar a emergencias siempre)",
            "síntomas bruscos de abstinencia aguda (agitación intensa, vómitos, sudoración, taquicardia)",
        ),
        "common_effects_es": (
            "náuseas o irritación nasal pasajera",
            "dolor de cabeza o escalofríos transitorios",
        ),
        "practical_tips_es": (
            "En sospecha de sobredosis por opioides, administrar el spray nasal (Narcan/Nyxoid) y llamar de inmediato a emergencias; puede requerir una 2.ª dosis a los 2–3 minutos.",
            "Cuando aparece dentro de Targin (oxicodona + naloxona oral), actúa solo en el intestino para prevenir estreñimiento sin revertir la analgesia.",
        ),
    },
}


# ---------------------------------------------------------------------------
# 2. +54 High-Impact Missing Single INNs (Ola 1 Completa across all 14 ATC chapters)
# ---------------------------------------------------------------------------
def build_extra_drugs_v290(DrugEntry: type) -> list:
    specs: list[tuple] = [
        # (inn_en, inn_es, rxcui, atc, class_es, aliases, red_flags, common, tips)

        # === BLOQUE 1A — Urgencia Clínica Inmediata y Uso Diario (25) ===
        (
            "tranexamic acid", "Ácido tranexámico", "10691", "B02AA02",
            "Antifibrinolítico hemostático (ajuste renal estricto · contraindicado con estrógenos)",
            ("acido tranexamico", "ácido tranexámico", "tranexamic acid", "espercil", "amchafibrin", "cyklokapron", "ciclokapron", "transamin", "lysteda", "exacyl", "hemoblock", "txa"),
            (
                "dolor o hinchazón en una pierna, falta de aire súbita o dolor torácico (posible trombosis venosa o embolia pulmonar)",
                "alteraciones visuales o cambios en la percepción de colores (evaluar de inmediato)",
                "convulsiones, confusión o sacudidas musculares (signo de acumulación renal)",
                "dolor lumbar tipo cólico con sangre en la orina (obstrucción ureteral por coágulos)",
            ),
            ("náuseas, vómitos o diarrea leve", "dolor de cabeza o fatiga", "molestia abdominal leve"),
            (
                "En sangrado menstrual abundante, iniciar solo al comenzar el sangrado por un máximo habitual de 3–5 días por ciclo (tope 4 g/día).",
                "CONTRAINDICADO junto a anticonceptivos hormonales combinados (estrógeno + progestina) por riesgo aumentado de trombosis.",
                "Eliminación 95 % renal (ajuste obligatorio en ERC). Alerta crítica hospitalaria: las ampollas IV son EXCLUSIVAMENTE intravenosas y NUNCA intratecales/epidurales.",
            ),
        ),
        (
            "linezolid", "Linezolid", "190376", "J01XX08",
            "Antibiótico oxazolidinona (IMAO reversible — alto riesgo de síndrome serotoninérgico)",
            ("linezolid", "linezolida", "zyvoxid", "zyvoxam", "zyvox"),
            (
                "agitación intensa, fiebre alta, rigidez muscular, temblor o confusión (síndrome serotoninérgico)",
                "subida brusca de presión arterial con dolor de cabeza intenso o palpitaciones (crisis hipertensiva)",
                "moretones inexplicables, sangrado o visión borrosa / cambios de color (en cursos >14–28 días)",
            ),
            ("diarrea leve o náuseas", "dolor de cabeza", "sabor metálico o candidiasis oral"),
            (
                "Actúa como inhibidor de la MAO: evitar antidepresivos ISRS/IRSN, tramadol, dextrometorfano y descongestivos durante el tratamiento y hasta 14 días después (5 semanas si hubo fluoxetina).",
                "Limitar alimentos muy ricos en tiramina (quesos muy curados, embutidos fermentados, cerveza artesanal sin pasteurizar) y controlar hemograma si supera 14 días.",
            ),
        ),
        (
            "meropenem", "Meropenem", "29561", "J01DH02",
            "Antibiótico carbapenémico IV (contraindicado con ácido valproico · ajuste renal)",
            ("meropenem", "meronem", "merrem"),
            (
                "convulsiones o recaída súbita de crisis epilépticas (en especial si tomas ácido valproico o hay daño renal)",
                "diarrea acuosa grave persistente",
                "erupción cutánea extensa o hinchazón de labios/garganta",
            ),
            ("náuseas o diarrea leve", "dolor de cabeza", "molestia en sitio de infusión IV"),
            (
                "CONTRAINDICADO junto a ácido valproico: desploma los niveles de valproato >60–80 % en 24–48 h con riesgo de estatus epiléptico.",
                "Requiere ajuste estricto de dosis e intervalo si TFG <50 mL/min.",
            ),
        ),
        (
            "ceftriaxone", "Ceftriaxona", "2193", "J01DD04",
            "Antibiótico cefalosporina de 3.ª generación IM/IV (vigilar INR con warfarina)",
            ("ceftriaxona", "ceftriaxone", "rocefalin", "rocefalín", "rocephin", "acantex"),
            (
                "erupción cutánea extensa, urticaria o dificultad para respirar (alergia)",
                "sangrado o moretones anormales si usas warfarina/acenocumarol",
                "diarrea acuosa persistente o dolor intenso en parte superior derecha del abdomen (barro biliar)",
            ),
            ("molestia en el sitio de inyección IM/IV", "diarrea blanda pasajera"),
            (
                "CONTRAINDICADA con soluciones intravenosas con calcio en neonatos (≤28 días) por precipitados potencialmente fatales.",
                "Si tomas warfarina o acenocumarol, vigilar el INR durante y tras el curso de ceftriaxona.",
            ),
        ),
        (
            "vancomycin", "Vancomicina", "11124", "J01XA01",
            "Antibiótico glucopéptido de margen estrecho (IV para SARM · oral solo para C. difficile)",
            ("vancomicina", "vancomycin", "diatracin", "vancocin"),
            (
                "disminución de la orina o hinchazón (daño renal, potenciado con aminoglucósidos, piperacilina o AINEs)",
                "zumbido de oídos o pérdida auditiva (ototoxicidad)",
                "enrojecimiento intenso de cuello/cara y picazón durante infusión IV rápida",
            ),
            ("náuseas o sabor amargo (vía oral)", "flebitis en vía IV"),
            (
                "Vía IV requiere monitorización de niveles/función renal e infusión lenta (≥60 min); la vía oral NO se absorbe sistémicamente y solo trata colitis por C. difficile.",
            ),
        ),
        (
            "oseltamivir", "Oseltamivir", "261106", "J05AH02",
            "Antiviral inhibidor de neuraminidasa para influenza (ajuste renal y frasco pediátrico 6 mg/mL)",
            ("oseltamivir", "tamiflu", "ebilfumin"),
            (
                "confusión súbita, agitación o conducta inusual (en especial en niños y adolescentes con fiebre)",
                "erupción cutánea grave o hinchazón facial",
            ),
            ("náuseas o vómitos (disminuyen notablemente al tomarlo CON comida)", "dolor de cabeza leve"),
            (
                "Mayor eficacia si se inicia dentro de las primeras 48 horas de síntomas; tomar CON alimento para tolerarlo mejor.",
                "En pediatría confirmar la concentración exacta del frasco (6 mg/mL) y medir siempre con jeringa oral; ajustar en ERC (TFG ≤60 mL/min).",
            ),
        ),
        (
            "theophylline", "Teofilina", "10438", "R03DA04",
            "Broncodilatador metilxantina de margen terapéutico estrecho (NTI · sustrato CYP1A2)",
            ("teofilina", "theophylline", "theo-dur", "theo dur", "eufilina", "teromol", "elixine", "teolong", "theo-24"),
            (
                "náuseas persistentes con vómitos repetidos, temblor intenso o nerviosismo extremo (signos precoces de intoxicación)",
                "latidos muy rápidos o irregulares (arritmias) o convulsiones",
            ),
            ("insomnio o inquietud leve", "ardor estomacal", "dolor de cabeza"),
            (
                "Margen terapéutico estrecho: ciprofloxacino, fluvoxamina, claritromicina o DEJAR DE FUMAR pueden elevar peligrosamente sus niveles; evitar exceso de cafeína/energizantes.",
                "Tragar los comprimidos de liberación prolongada enteros sin partir ni triturar.",
            ),
        ),
        (
            "epinephrine", "Epinefrina (Adrenalina autoinyector)", "3992", "C01CA24",
            "Simpaticomimético de rescate vital para anafilaxia (autoinyector IM)",
            ("epinefrina", "epinephrine", "adrenalina", "adrenaline", "epipen", "altellus", "jext", "anapen"),
            (
                "si los síntomas de anafilaxia (ahogo, ronchas extensas, mareo) persisten a los 5–15 min, aplicar 2.ª dosis y acudir de inmediato a urgencias",
                "dolor torácico intenso o palpitaciones prolongadas tras la aplicación",
            ),
            ("temblor pasajero, palidez, ansiedad o latidos rápidos durante minutos tras aplicarla (efecto esperado)",),
            (
                "Aplicar por vía intramuscular en la cara lateral externa del muslo (incluso a través de ropa ligera) y llamar a emergencias inmediatamente.",
                "Si usas betabloqueadores (propranolol, carvedilol, timolol colirio), la respuesta puede ser menor y requerir atención urgente adicional (glucagón en urgencias).",
            ),
        ),
        (
            "oxymetazoline", "Oximetazolina (spray nasal)", "7812", "R01AA05",
            "Descongestionante nasal simpaticomimético tópico (máx. 3–5 días · riesgo pediátrico)",
            ("oximetazolina", "oxymetazoline", "respibien", "utabon", "utabón", "nasolina", "afrin", "iliadin"),
            (
                "somnolencia profunda, pulso lento o respiración lenta tras ingestión accidental en niños (urgencia médica inmediata)",
                "congestión nasal que empeora cada vez más al suspender el spray (efecto rebote)",
                "subida de presión arterial o palpitaciones",
            ),
            ("sequedad o picor nasal leve", "estornudos pasajeros"),
            (
                "Usar como máximo 3 a 5 días seguidos para evitar rinitis medicamentosa por rebote; mantener SIEMPRE fuera del alcance de niños <6 años.",
                "Evitar si tomas inhibidores de la MAO (linezolid, rasagilina) o tienes hipertensión no controlada.",
            ),
        ),
        (
            "mebendazole", "Mebendazol", "6691", "P02CA01",
            "Antiparasitario antihelmíntico (CONTRAINDICADO con metronidazol · riesgo SJS/NET)",
            ("mebendazol", "mebendazole", "lomper", "vermox", "pantelmin"),
            (
                "erupción cutánea con ampollas, descamación o llagas en boca/ojos (riesgo grave SJS/NET si se combina con metronidazol)",
                "dolor abdominal intenso o fiebre",
            ),
            ("dolor abdominal leve o diarrea pasajera",),
            (
                "NUNCA combinar con metronidazol (riesgo documentado de reacción cutánea grave Stevens-Johnson / NET).",
                "En oxiuros suele bastar 1 dosis única (y repetir a las 2 semanas) junto a higiene de manos/ropa; en suspensión pediátrica confirmar frasco 100 mg/5 mL.",
            ),
        ),
        (
            "nitazoxanide", "Nitazoxanida", "134748", "P01AX11",
            "Antiparasitario de amplio espectro (unión >99 % a proteínas · vigilar warfarina)",
            ("nitazoxanida", "nitazoxanide", "daxon", "paramix", "celectan", "zontricon", "alinia", "colufase"),
            (
                "sangrado inusual o subida del INR si tomas warfarina o acenocumarol",
                "erupción cutánea extensa o dolor abdominal intenso",
            ),
            ("coloración amarillenta-verdosa inofensiva de la orina (normal)", "dolor abdominal o náuseas leves"),
            (
                "Tomar SIEMPRE junto con comida durante el curso habitual de 3 días; la orina amarilla brillante es esperada e inofensiva.",
                "En niños confirmar la concentración del frasco (100 mg/5 mL) y medir con jeringa oral; evitar en menores de 1 año.",
            ),
        ),
        (
            "tinidazole", "Tinidazol", "10591", "P01AB02",
            "Antiparasitario y antibacteriano nitroimidazol (cero alcohol durante y 72 h después)",
            ("tinidazol", "tinidazole", "tricolam", "fasigyn", "tinigen", "tindamax"),
            (
                "vómitos intensos, rubor facial y palpitaciones si se consume alcohol",
                "sangrado anormal (si tomas warfarina/acenocumarol) o temblor/confusión (con litio)",
                "hormigueo persistente en manos o pies",
            ),
            ("sabor metálico en la boca", "náuseas leves", "orina algo más oscura"),
            (
                "CERO alcohol durante el tratamiento y hasta 72 horas después de la última dosis; tomar con comida reduce el malestar gástrico.",
                "Evitar en el primer trimestre del embarazo.",
            ),
        ),
        (
            "captopril", "Captopril", "1998", "C09AA01",
            "Antihipertensivo IECA de acción corta (vigilar potasio, riñón y embarazo)",
            ("captopril", "capoten", "cesplon"),
            (
                "hinchazón súbita de labios, lengua, párpados o garganta (angioedema — urgencia médica)",
                "mareo intenso al ponerse de pie o disminución brusca de orina",
                "debilidad muscular o palpitaciones (potasio elevado)",
            ),
            ("tos seca persistente", "mareo leve inicial", "alteración leve del gusto"),
            (
                "Mejor 1 hora antes de las comidas para absorción más estable; CONTRAINDICADO en embarazo y con sacubitrilo/valsartán (lavado ≥36 h).",
                "Evitar ibuprofeno/naproxeno frecuentes y suplementos de potasio sin indicación médica.",
            ),
        ),
        (
            "clonidine", "Clonidina", "2599", "C02AC01",
            "Antihipertensivo agonista alfa-2 central (NUNCA suspender de golpe · unidades mg vs mcg)",
            ("clonidina", "clonidine", "catapresan", "catapres", "clonipres", "kapvay"),
            (
                "subida brusca y severa de la presión arterial con dolor de cabeza intenso, agitación o temblor (rebote si se suspende de golpe, mucho peor con betabloqueadores)",
                "mareo extremo, desmayo o pulso muy lento",
            ),
            ("somnolencia o fatiga", "boca seca", "estreñimiento o mareo al levantarse"),
            (
                "JAMÁS suspender bruscamente (riesgo de crisis hipertensiva de rebote); si además tomas un betabloqueador, el médico retira primero el betabloqueador varios días antes.",
                "Atención a las unidades: 0,15 mg equivale a 150 mcg (verificar siempre cifra y unidad).",
            ),
        ),
        (
            "cholestyramine", "Colestiramina", "2447", "C10AC01",
            "Resina secuestradora de ácidos biliares (separar ≥4–6 h de otros fármacos críticos)",
            ("colestiramina", "cholestyramine", "resincolestiramina", "efensol", "questran", "lismol"),
            (
                "sangrado o moretones anormales en uso crónico (déficit de vitamina K o interacción con warfarina)",
                "estreñimiento severo con dolor abdominal",
            ),
            ("estreñimiento", "hinchazón abdominal o gases", "náuseas leves"),
            (
                "Mezclar siempre el sobre en abundante líquido (agua o jugo) — nunca ingerir el polvo seco.",
                "REGLA DE ORO: tomar otros medicamentos críticos (levotiroxina, warfarina, digoxina, amiodarona, micofenolato) al menos 1–2 h ANTES o 4–6 h DESPUÉS.",
            ),
        ),
        (
            "hydralazine", "Hidralazina", "5470", "C02DB02",
            "Vasodilatador arterial directo (HTA resistente, embarazo/preeclampsia e IC)",
            ("hidralazina", "hydralazine", "hydrapres", "apresoline", "apresolina"),
            (
                "dolor articular, fiebre persistente, erupción en mejillas o dolor al respirar (lupus inducido por fármacos en dosis altas prolongadas)",
                "dolor de pecho o palpitaciones intensas",
                "hormigueo en pies/manos (prevenible con vitamina B6)",
            ),
            ("dolor de cabeza pulsátil inicial", "enrojecimiento facial", "latidos rápidos pasajeros"),
            (
                "Tomar de manera constante (con comida suele ser más estable) y no suspender de golpe; evitar combinar sin control con sildenafilo/tadalafilo o nitratos.",
            ),
        ),
        (
            "amiloride", "Amilorida", "644", "C03DB01",
            "Diurético ahorrador de potasio (vigilar hiperkalemia con IECA/ARA-II/suplementos K+)",
            ("amilorida", "amiloride", "midamor"),
            (
                "debilidad muscular marcada, hormigueo o pulso irregular (hiperkalemia — potasio peligroso)",
                "mareo intenso o disminución de orina",
            ),
            ("náuseas leves", "dolor de cabeza", "calambres musculares leves"),
            (
                "Tomar por la mañana con comida para evitar levantarse a orinar de noche; evitar suplementos de potasio, sales bajas en sodio ricas en potasio y vigilar K+ con IECA/ARA-II.",
            ),
        ),
        (
            "indomethacin", "Indometacina", "5781", "M01AB01",
            "Antiinflamatorio AINE potente (alto riesgo GI, renal, SNC y litio/metotrexato)",
            ("indometacina", "indomethacin", "inacid", "indocid", "indocin", "artrinovo", "malival"),
            (
                "heces negras o con sangre, vómito oscuro o dolor intenso de estómago (hemorragia digestiva)",
                "confusión, dolor de cabeza frontal intenso o mareo fuerte (especialmente en ≥65 años)",
                "hinchazón de piernas o disminución de la orina",
            ),
            ("dolor de cabeza o mareo leve", "ardor de estómago o náuseas"),
            (
                "Tomar siempre CON comida y por el tiempo más breve posible; evitar en ≥65 años, ERC moderada-grave, embarazo avanzado o junto a litio, anticoagulantes o metotrexato.",
            ),
        ),
        (
            "misoprostol", "Misoprostol", "6974", "G02AD06",
            "Análogo de prostaglandina E1 (obstetricia y gastroprotección · contraindicado en embarazo no deseado de riesgo)",
            ("misoprostol", "cytotec", "misotrol", "angusta", "misofar", "mysodelle"),
            (
                "sangrado vaginal muy abundante (empapar >2 toallas/hora por 2 horas), fiebre >38 °C o dolor abdominal extremo",
                "diarrea intensa con mareo o signos de deshidratación",
            ),
            ("cólicos abdominales", "diarrea o náuseas", "escalofríos o febrícula transitoria"),
            (
                "Cuando se usa como gastroprotector de AINEs está ESTRICTAMENTE CONTRAINDICADO en embarazo (riesgo teratogénico y de aborto/ruptura uterina).",
                "Evitar antiácidos con magnesio (empeoran fuertemente la diarrea); prestar máxima atención a la dosis según indicación (25 mcg vs 200–800 mcg).",
            ),
        ),
        (
            "propylthiouracil", "Propiltiouracilo (PTU)", "8785", "H03BA02",
            "Antitiroideo oral (opción preferente en 1.er trimestre de embarazo · vigilar hígado y leucocitos)",
            ("propiltiouracilo", "propylthiouracil", "propycil", "ptu"),
            (
                "piel u ojos amarillos, orina oscura, picazón intensa o dolor abdominal superior derecho (hepatotoxicidad grave — consultar HOY)",
                "fiebre, dolor de garganta severo o llagas en la boca (posible agranulocitosis — hemograma urgente)",
            ),
            ("erupción cutánea leve o picor", "molestia estomacal leve", "dolor articular pasajero"),
            (
                "Opción de elección en el primer trimestre del embarazo frente a metimazol; requiere consultar de inmediato ante fiebre/odinofagia o ictericia y controlar función tiroidea/hepática.",
            ),
        ),
        (
            "desmopressin", "Desmopresina", "3251", "H01BA02",
            "Análogo de vasopresina (diabetes insípida, enuresis, nocturia · riesgo de hiponatremia)",
            ("desmopresina", "desmopressin", "minurin", "ddavp", "nocdurma", "stimate"),
            (
                "dolor de cabeza intenso progresivo, náuseas/vómitos, confusión, somnolencia o convulsiones (hiponatremia por retención de agua — urgencia)",
                "aumento brusco de peso o hinchazón generalizada",
            ),
            ("dolor de cabeza leve", "congestión nasal (spray)", "molestia abdominal leve"),
            (
                "En enuresis/nocturia, restringir líquidos desde 1 hora antes hasta 8 horas después de la dosis nocturna para prevenir hiponatremia grave.",
                "Vigilar sodio especialmente si se combina con antidepresivos ISRS, AINEs, carbamazepina o diuréticos tiazídicos; verificar siempre unidades (mcg vs mg).",
            ),
        ),
        (
            "ulipristal", "Acetato de ulipristal", "1005921", "G03AD02",
            "Anticonceptivo oral de emergencia (hasta 120 h · esperar 5 días para anticonceptivo hormonal)",
            ("ulipristal", "acetato de ulipristal", "ulipristal acetate", "ellaone", "ella one"),
            (
                "dolor pélvico agudo unilateral con retraso menstrual (descartar embarazo ectópico)",
                "vómito dentro de las 3 horas siguientes a la toma (requiere valorar nueva dosis)",
            ),
            ("dolor de cabeza", "náuseas o molestia abdominal", "adelanto o retraso leve de la próxima menstruación"),
            (
                "REGLA CRÍTICA: esperar al menos 5 días tras tomar ulipristal antes de iniciar o reanudar píldoras/parches/anillos con progestágenos (usarlos antes bloquea su eficacia) y usar preservativo mientras tanto.",
                "Pierde eficacia con inductores CYP3A4 (carbamazepina, fenitoína, rifampicina, hierba de San Juan).",
            ),
        ),
        (
            "methadone", "Metadona", "6813", "N07BC02",
            "Opioide agonista de vida media larga (dolor crónico / TUS · riesgo QT y depresión respiratoria)",
            ("metadona", "methadone", "metasedin", "dolophine", "methadose"),
            (
                "respiración muy lenta o superficial, somnolencia extrema o dificultad para despertar (sobredosis — usar naloxona y llamar a emergencias)",
                "palpitaciones fuertes, mareo súbito o desmayo (prolongación QT / Torsades de Pointes)",
            ),
            ("estreñimiento persistente", "sudoración", "somnolencia o boca seca"),
            (
                "Su efecto dura mucho más que la analgesia (acumulación en los primeros 5–7 días): jamás subir la dosis por cuenta propia ni mezclar con alcohol, benzodiacepinas o pregabalina/gabapentina.",
                "Requiere ECG (QTc) y revisar SIEMPRE cualquier antibiótico, antifúngico o antidepresivo nuevo.",
            ),
        ),
        (
            "phenobarbital", "Fenobarbital", "8134", "N03AA02",
            "Antiepiléptico barbitúrico (NTI · potente inductor enzimático múltiple · teratogénico)",
            ("fenobarbital", "phenobarbital", "luminal", "gardenal", "solfoton"),
            (
                "somnolencia profunda, habla arrastrada o dificultad para respirar (sobredosis o interacción con ácido valproico)",
                "erupción cutánea extensa con fiebre o ampollas",
                "recaída de convulsiones si se suspende bruscamente",
            ),
            ("somnolencia o lentitud mental", "mareo o inestabilidad (riesgo de caídas)", "alteración del sueño o hiperactividad paradójica en niños"),
            (
                "NUNCA suspender bruscamente (riesgo de estatus epiléptico) ni mezclar con alcohol u otros sedantes.",
                "Induce fuertemente CYP/UGT reduciendo la eficacia de anticoagulantes, anticonceptivos hormonales, VIH y muchos otros fármacos; contraindicado en embarazo sin plan especializado.",
            ),
        ),
        (
            "rasagiline", "Rasagilina", "72236", "N04BD02",
            "Antiparkinsoniano inhibidor selectivo de MAO-B (riesgo serotoninérgico y sustrato CYP1A2)",
            ("rasagilina", "rasagiline", "azilect"),
            (
                "fiebre alta, rigidez muscular, sudoración intensa, agitación o temblor brusco (síndrome serotoninérgico)",
                "subida brusca de presión arterial con dolor de cabeza intenso",
                "episodios súbitos de sueño diurno o alucinaciones",
            ),
            ("dolor de cabeza", "molestia articular o digestiva leve", "mareo al ponerse de pie"),
            (
                "EVITAR tramadol, tapentadol, dextrometorfano (jarabes para la tos), hierba de San Juan y descongestivos (pseudoefedrina/fenilefrina).",
                "Con ciprofloxacino o fluvoxamina (inhibidores CYP1A2) la dosis máxima se reduce a 0,5 mg/día; no superar 1 mg/día.",
            ),
        ),

        # === BLOQUE 1B — Alta Frecuencia, Paridad de Guías, Quelantes y Especialidades (25) ===
        (
            "midazolam", "Midazolam", "6960", "N05CD08",
            "Benzodiacepina de acción ultracorta (sustrato sensible CYP3A4 · rescate crisis / sedación)",
            ("midazolam", "dormicum", "buccolam", "versed"),
            (
                "respiración lenta o superficial, labios azulados o imposibilidad de despertar (depresión respiratoria — riesgo mortal con opioides o inhibidores CYP3A4)",
                "agitación paradójica o confusión severa",
            ),
            ("somnolencia intensa", "amnesia temporal del procedimiento", "mareo o incoordinación"),
            (
                "CONTRAINDICADO por vía oral junto a inhibidores potentes CYP3A4 (ritonavir, Paxlovid, itraconazol, claritromicina) por riesgo de sedación extrema/apnea.",
                "No conducir ni operar maquinaria tras su uso; jamás combinar con alcohol ni opioides sin supervisión médica.",
            ),
        ),
        (
            "biperiden", "Biperideno", "1589", "N04AA02",
            "Anticolinérgico antiparkinsoniano / corrector de síntomas extrapiramidales (ACB 3)",
            ("biperideno", "biperiden", "akineton", "kinex"),
            (
                "confusión aguda, desorientación, alucinaciones o agitación (delirio anticolinérgico, especialmente en ≥65 años)",
                "incapacidad para orinar (retención urinaria aguda) o dolor ocular intenso con visión de halos (glaucoma agudo)",
                "palpitaciones rápidas o fiebre sin sudoración",
            ),
            ("boca muy seca", "visión borrosa", "estreñimiento o somnolencia"),
            (
                "Alta carga anticolinérgica (ACB 3): evitar uso prolongado innecesario en adultos mayores y jamás combinar sin revisión con donepezilo (efectos opuestos).",
                "Tomar con comida reduce el malestar gástrico; no suspender de golpe.",
            ),
        ),
        (
            "lacosamide", "Lacosamida", "616011", "N03AX18",
            "Antiepiléptico modulador de canales de sodio (vigilar intervalo PR/bloqueo AV · jarabe 10 mg/mL)",
            ("lacosamida", "lacosamide", "vimpat"),
            (
                "mareo súbito, desmayo o pulso muy lento (prolongación del intervalo PR / bloqueo AV, potenciado con amiodarona, verapamilo, diltiazem o betabloqueadores)",
                "visión doble intensa o pérdida de equilibrio (al combinar con carbamazepina/lamotrigina/fenitoína)",
                "erupción cutánea extensa con fiebre",
            ),
            ("mareo o visión borrosa pasajera", "dolor de cabeza", "náuseas o somnolencia leve"),
            (
                "Nunca suspender bruscamente (riesgo de crisis epilépticas); en jarabe pediátrico confirmar siempre concentración 10 mg/mL y usar jeringa oral.",
            ),
        ),
        (
            "pramipexole", "Pramipexol", "746741", "N04BC05",
            "Agonista dopaminérgico (Parkinson y piernas inquietas · ajuste renal · sal vs base)",
            ("pramipexol", "pramipexole", "mirapexin", "mirapex", "sifrol", "oprymea"),
            (
                "episodios súbitos de sueño al conducir o hablar (ataques de sueño)",
                "alucinaciones visuales o conductas impulsivas inusuales (juego, compras, hipersexualidad)",
                "mareo fuerte al ponerse de pie",
            ),
            ("náuseas iniciales", "somnolencia", "hinchazón leve de tobillos o estreñimiento"),
            (
                "Verificar si la dosis está expresada en sal (0,125 mg) o base (0,088 mg); eliminación renal estricta (requiere ajuste en ERC).",
                "Evitar metoclopramida y antipsicóticos clásicos (anulan su efecto); no suspender bruscamente.",
            ),
        ),
        (
            "cabergoline", "Cabergolina", "19552", "G02CB03",
            "Agonista dopaminérgico ergótico (hiperprolactinemia · PAUTA SEMANAL, no diaria)",
            ("cabergolina", "cabergoline", "dostinex", "cabaser", "sogilen", "triaspar"),
            (
                "falta de aire progresiva, tos seca persistente o hinchazón de piernas (fibrosis valvular/pleuropulmonar en dosis acumuladas altas)",
                "mareo severo o desmayo al ponerse de pie (especialmente en las primeras dosis)",
                "conductas impulsivas inusuales",
            ),
            ("náuseas leves", "dolor de cabeza", "mareo leve o fatiga"),
            (
                "ALERTA DE FRECUENCIA: en hiperprolactinemia se toma habitualmente 1 o 2 veces POR SEMANA (nunca a diario); tomar con comida y de noche mejora la tolerancia.",
                "Evitar inhibidores potentes CYP3A4 (claritromicina, itraconazol, ritonavir) y antagonistas D2 (metoclopramida, domperidona, haloperidol).",
            ),
        ),
        (
            "methylergometrine", "Metilergometrina (Metilergonovina)", "6896", "G02AB01",
            "Uterotónico ergótico posparto (CONTRAINDICADO con inhibidores CYP3A4 e hipertensión)",
            ("metilergometrina", "methylergometrine", "metilergonovina", "methylergonovine", "methergin", "methergine", "ergotrate"),
            (
                "dolor torácico opresivo, dolor de cabeza explosivo o subida severa de presión arterial (vasoespasmo coronario/cerebral)",
                "dedos fríos, pálidos, azulados o con hormigueo intenso (ergotismo / isquemia periférica)",
            ),
            ("cólicos uterinos intensos (efecto esperado)", "náuseas leves"),
            (
                "ESTRICTAMENTE CONTRAINDICADA junto a inhibidores potentes CYP3A4 (claritromicina, eritromicina, itraconazol, ritonavir, Paxlovid), triptanes, hipertensión o preeclampsia.",
                "Uso exclusivo en cursos muy cortos posparto bajo supervisión obstétrica.",
            ),
        ),
        (
            "cinacalcet", "Cinacalcet", "407990", "H05BX01",
            "Calcimimético oral para hiperparatiroidismo en ERC (INHIBIDOR FUERTE CYP2D6 · vigilar calcio)",
            ("cinacalcet", "mimpara", "sensipar"),
            (
                "hormigueo alrededor de la boca o dedos, calambres musculares severos, espasmos o convulsiones (hipocalcemia grave)",
                "palpitaciones o mareo súbito (prolongación QT por hipocalcemia)",
                "sangrado digestivo",
            ),
            ("náuseas o vómitos", "diarrea leve", "dolor muscular"),
            (
                "Tomar SIEMPRE CON comida o inmediatamente después; tragar entero sin partir ni masticar.",
                "Inhibidor potente de CYP2D6: revisa siempre combinaciones con tamoxifeno, codeína, tramadol, flecainida, metoprolol o amitriptilina; vigilar calcio sérico (especialmente con denosumab).",
            ),
        ),
        (
            "sodium zirconium cyclosilicate", "Ciclosilicato de sodio y circonio", "2045420", "V03AE10",
            "Quelante selectivo de potasio oral (separa ≥2 h de fármacos pH-dependientes)",
            ("ciclosilicato de sodio y circonio", "ciclosilicato de circonio", "sodium zirconium cyclosilicate", "lokelma", "szc"),
            (
                "debilidad muscular, calambres o pulso irregular (bajada excesiva de potasio)",
                "hinchazón progresiva de piernas o falta de aire (contiene ~400 mg de sodio por cada sobre de 5 g)",
            ),
            ("hinchazón leve de tobillos (edema)", "estreñimiento o molestia digestiva leve"),
            (
                "Disolver el polvo en agua, revolver bien y beber de inmediato (si queda residuo, añadir un poco más de agua y beberlo).",
                "Separar al menos 2 horas antes o después de medicamentos cuya absorción depende de la acidez gástrica (ketoconazol, itraconazol, atazanavir, rilpivirina, dasatinib, dabigatrán).",
            ),
        ),
        (
            "sevelamer", "Sevelámero", "196458", "V03AE02",
            "Quelante de fósforo no cálcico para ERC (tomar CON comidas · separa ciprofloxacino/levotiroxina/micofenolato)",
            ("sevelamero", "sevelámero", "sevelamer", "renvela", "renagel"),
            (
                "dolor abdominal severo persistente, estreñimiento intenso o dificultad al tragar",
            ),
            ("náuseas o molestia abdominal", "estreñimiento, gases o diarrea leve"),
            (
                "Tomar SIEMPRE JUNTO A LAS COMIDAS para atrapar el fósforo de los alimentos; tragar comprimidos enteros con agua (no masticar).",
                "Separar obligatoriamente de ciprofloxacino (≥2–6 h), levotiroxina, micofenolato (≥2 h), tacrolimus y ciclosporina para no bloquear su absorción.",
            ),
        ),
        (
            "fondaparinux", "Fondaparinux", "321208", "B01AX05",
            "Anticoagulante parenteral inhibidor indirecto del factor Xa (CONTRAINDICADO si TFG <30 mL/min)",
            ("fondaparinux", "arixtra"),
            (
                "sangrado activo que no cede, orina roja/oscura, heces negras o dolor de cabeza súbito intenso (hemorragia mayor)",
                "hematomas grandes o debilidad súbita en piernas tras anestesia espinal/epidural",
            ),
            ("pequeños moretones en el sitio de inyección subcutánea", "anemia leve"),
            (
                "CONTRAINDICADO en insuficiencia renal grave (CrCl <30 mL/min) y en peso <50 kg para profilaxis quirúrgica; no tiene reversión con protamina.",
                "Inyección subcutánea profunda en abdomen a la misma hora cada día; evitar AINEs y antiagregantes sin supervisión médica.",
            ),
        ),
        (
            "glucagon", "Glucagón (rescate de hipoglucemia grave)", "4832", "H04AA01",
            "Hormona hiperglucemiante de rescate urgente (nasal / IM / SC · potencia warfarina)",
            ("glucagon", "glucagón", "baqsimi", "glucagen", "glucagen hypokit", "gvoke"),
            (
                "si la persona no recupera la conciencia tras 15 minutos de aplicar glucagón, llamar de inmediato a emergencias y administrar una 2.ª dosis si se dispone",
                "subida del INR/sangrado si usas warfarina o acenocumarol tras dosis altas",
            ),
            ("náuseas o vómitos al despertar (colocar a la persona de costado)", "dolor de cabeza o congestión nasal (Baqsimi)"),
            (
                "Rescate vital si el paciente con insulina/sulfonilurea está inconsciente o no puede tragar; colocar de lado por riesgo de vómito y dar carbohidratos orales en cuanto despierte.",
                "Verificar fecha de vencimiento periódicamente y enseñar a familiares/cuidadores dónde está guardado.",
            ),
        ),
        (
            "acetazolamide", "Acetazolamida", "167", "S01EC01",
            "Inhibidor oral de anhidrasa carbónica (glaucoma, HIC, mal de altura · choque con aspirina dosis alta y topiramato)",
            ("acetazolamida", "acetazolamide", "edemox", "diamox", "glaupax", "acetadiazol"),
            (
                "respiración rápida y profunda, confusión o somnolencia intensa (acidosis metabólica grave — crítico si se combina con aspirina en dosis altas o ERC)",
                "dolor lumbar agudo (cálculos renales, potenciado con topiramato)",
                "erupción cutánea grave o sangrado/fiebre (alergia a sulfonamidas)",
            ),
            ("hormigueo frecuente e inofensivo en dedos y labios", "aumento de orina", "sabor metálico en bebidas con gas"),
            (
                "CONTRAINDICADA con aspirina en dosis altas (riesgo de acidosis grave/coma), en cirrosis o insuficiencia renal grave; vigilar potasio con diuréticos/digoxina y niveles de litio.",
                "Mantener buena hidratación y tomar con comida si causa molestia gástrica.",
            ),
        ),
        (
            "brimonidine", "Brimonidina (gotas oftálmicas)", "114194", "S01EA05",
            "Colirio agonista alfa-2 para glaucoma (CONTRAINDICADO en niños <2 años y con IMAO)",
            ("brimonidina", "brimonidine", "alphagan", "combigan", "simbrinza"),
            (
                "somnolencia profunda, pulso lento o pausa respiratoria en niños pequeños (CONTRAINDICADO en <2 años; evitar en <6 años)",
                "mareo intenso o bajada de presión arterial (especialmente con sedantes o betabloqueadores)",
            ),
            ("enrojecimiento ocular o picor leve", "boca seca", "somnolencia leve"),
            (
                "Presionar suavemente el lagrimal durante 1–2 minutos tras aplicar la gota para reducir el paso a la sangre; separar ≥5–10 min de otros colirios y retirar lentes de contacto blandos.",
                "CONTRAINDICADA con inhibidores de la MAO (linezolid, rasagilina).",
            ),
        ),
        (
            "acitretin", "Acitretina", "242", "D05BB02",
            "Retinoide sistémico para psoriasis severa (TERATÓGENO 3 AÑOS · CERO alcohol · contraindicado con tetraciclinas y MTX)",
            ("acitretina", "acitretin", "neotigason", "soriatane"),
            (
                "dolor de cabeza intenso con visión borrosa o náuseas (hipertensión intracraneal — contraindicada con doxiciclina/tetraciclina)",
                "piel u ojos amarillos o dolor abdominal severo (hepatotoxicidad o pancreatitis por triglicéridos altos)",
                "cualquier sospecha de embarazo durante el tratamiento o en los 3 AÑOS posteriores",
            ),
            ("sequedad intensa de labios, piel y ojos", "caída temporal de cabello o fragilidad ungueal", "elevación de lípidos"),
            (
                "TERATÓGENO EXTREMO: prohibido embarazo y donación de sangre durante el tratamiento y hasta 3 AÑOS después de suspenderlo.",
                "CERO ALCOHOL durante el tratamiento y hasta 2 meses después (el alcohol transforma acitretina en etretinato, que persiste años); tomar CON comida y evitar vitamina A extra, tetraciclinas y metotrexato.",
            ),
        ),
        (
            "nystatin", "Nistatina (suspensión oral / tópica)", "7597", "D01AA01",
            "Antifúngico poliénico local (candidiasis oral pediátrica y por corticoides inhalados · 100.000 UI/mL)",
            ("nistatina", "nystatin", "mycostatin", "micostatin", "nystop"),
            (
                "dificultad para respirar o atragantamiento en lactantes si se administra demasiado rápido",
                "ausencia de mejoría tras 7–14 días o extensión al esófago con dolor al tragar",
            ),
            ("irritación bucal leve o náuseas pasajeras",),
            (
                "Agitar bien el frasco (100.000 UI/mL), medir siempre con gotero/jeringa graduada en mL, mantener el líquido en la boca el mayor tiempo posible antes de tragar y evitar comer/beber durante 30 minutos.",
                "En usuarios de inhaladores con corticoide (budesonida, fluticasona), recordar enjuagar siempre la boca con agua después de cada inhalación.",
            ),
        ),
        (
            "nimodipine", "Nimodipino", "7426", "C08CA06",
            "Bloqueador de canales de calcio neurovascular (sustrato sensible CYP3A4 · NUNCA inyectar cápsula IV)",
            ("nimodipino", "nimodipine", "nimotop", "admon", "brainal", "remontal", "vasotop"),
            (
                "mareo intenso, debilidad o bajada brusca de presión arterial (potenciada por inhibidores CYP3A4)",
                "ALERTA HOSPITALARIA: jamás extraer contenido de cápsula oral para inyectar vía intravenosa (riesgo fatal de paro cardíaco)",
            ),
            ("dolor de cabeza", "enrojecimiento facial", "bajada leve de presión arterial o edema de tobillos"),
            (
                "Tomar separado de comidas (1 h antes o 2 h después) y SIN jugo de pomelo/toronja; CONTRAINDICADO con inhibidores potentes CYP3A4 (claritromicina, itraconazol, ritonavir, Paxlovid) y pierde eficacia con rifampicina/carbamazepina/fenitoína.",
            ),
        ),
        (
            "orlistat", "Orlistat", "37925", "A08AB01",
            "Inhibidor de lipasas gastrointestinales (control de peso · reduce absorción de fármacos liposolubles)",
            ("orlistat", "xenical", "alli", "orlidiet", "fingras", "lindeza"),
            (
                "descompensación tiroidea, sangrado (INR elevado con warfarina) o crisis epilépticas por mala absorción de medicamentos crónicos",
                "piel u ojos amarillos o dolor lumbar tipo cólico (cálculos de oxalato en riñón)",
            ),
            ("heces aceitosas, urgencia fecal o flatulencia (se reducen bajando grasas de la comida)",),
            (
                "Tomar durante o hasta 1 hora después de cada comida principal con grasa (si la comida no tiene grasa, omitir esa dosis).",
                "INTERACCIÓN CRÍTICA: reduce la absorción de ciclosporina (separar ≥3 h), levotiroxina (≥4 h), amiodarona, warfarina, antiepilépticos y vitaminas A/D/E/K (tomar multivitamínico ≥2 h separado o al acostarse).",
            ),
        ),
        (
            "aprepitant", "Aprepitant", "358255", "A04AD12",
            "Antiemético antagonista NK1 oncológico/postoperatorio (inhibidor/inductor CYP3A4-CYP2C9)",
            ("aprepitant", "emend"),
            (
                "bajón del INR/riesgo trombótico 7–10 días después si tomas warfarina o acenocumarol",
                "reacción alérgica o fatiga marcada",
            ),
            ("fatiga o hipo", "estreñimiento o disminución del apetito", "dolor de cabeza leve"),
            (
                "Esquema asimétrico de 3 días (125 mg día 1 → 80 mg días 2 y 3): requiere reducir al 50 % la dosis oral de dexametasona asociada.",
                "Reduce la eficacia de anticonceptivos hormonales durante 28 días tras la última dosis (usar método barrera adicional) y exige controlar INR a los 7–10 días con warfarina.",
            ),
        ),
        (
            "ursodeoxycholic acid", "Ácido ursodesoxicólico", "11058", "A05AA02",
            "Ácido biliar hepatoprotector / litolítico (colestasis, CBP, litiasis biliar)",
            ("acido ursodesoxicolico", "ácido ursodesoxicólico", "ursodeoxycholic acid", "ursodiol", "ursobilane", "ursofalk", "ursacol", "actigall", "audc"),
            (
                "empeoramiento de ictericia, fiebre o dolor intenso en lado derecho del abdomen",
                "diarrea persistente severa",
            ),
            ("heces blandas o diarrea leve", "molestia abdominal pasajera"),
            (
                "Tomar CON comidas (o la dosis principal en la noche según esquema) para mejorar eficacia y tolerancia.",
                "Separar al menos 2–4 horas de colestiramina, sucralfato y antiácidos con aluminio/magnesio (bloquean su absorción).",
            ),
        ),
        (
            "zoledronic acid", "Ácido zoledrónico", "77655", "M05BA08",
            "Bifosfonato IV (osteoporosis 5 mg anual Aclasta / oncología 4 mg Zometa · contra CrCl <35)",
            ("acido zoledronico", "ácido zoledrónico", "zoledronic acid", "zoledronato", "aclasta", "reclast", "zometa"),
            (
                "hormigueo en boca/dedos o calambres musculares (hipocalcemia — asegurar calcio y vitamina D previos)",
                "dolor o llaga persistente en la mandíbula (osteonecrosis mandibular)",
                "disminución de orina o dolor atípico en el muslo",
            ),
            ("síntomas tipo gripe (fiebre leve, dolores musculares) durante 1–3 días tras la 1.ª infusión",),
            (
                "ATENCIÓN A LA MARCA Y FRECUENCIA: Aclasta/Reclast es 5 mg 1 vez al AÑO (osteoporosis) y Zometa es 4 mg cada 3–4 semanas (oncología) — nunca duplicar ni combinar con denosumab u otros bifosfonatos.",
                "CONTRAINDICADO si CrCl <35 mL/min; hidratarse bien antes de la infusión y avisar al dentista antes de extracciones.",
            ),
        ),
        (
            "risedronate", "Risedronato", "73056", "M05BA07",
            "Bifosfonato oral para osteoporosis (PAUTA SEMANAL 35 mg o MENSUAL 150 mg · ayunas estrictas)",
            ("risedronato", "risedronate", "actonel", "acrel", "optinate"),
            (
                "dolor intenso al tragar, ardor retroesternal severo o heces negras (irritación/úlcera esofágica)",
                "dolor persistente en mandíbula o dolor sordo en muslo/ingle",
            ),
            ("acidez o molestia digestiva leve", "dolor muscular o articular pasajero"),
            (
                "ALERTA DE FRECUENCIA: tomar SOLO 1 vez a la semana (35 mg) o 1 vez al mes (150 mg), NUNCA a diario.",
                "Tomar al despertar en AYUNAS con un vaso lleno de agua sola, permanecer erguido ≥30 min y separar ≥30–60 min de comida, calcio, hierro, magnesio o antiácidos; contraindicado si CrCl <30 mL/min.",
            ),
        ),
        (
            "probenecid", "Probenecid", "8698", "M04AB01",
            "Uricosúrico bloqueador de secreción renal OAT1/OAT3 (multiplica metotrexato y AINEs)",
            ("probenecid", "benemid", "probalan"),
            (
                "llagas en boca, fiebre o infecciones repetidas si se combina con metotrexato (intoxicación severa)",
                "dolor lumbar agudo o sangre en la orina (cálculos de ácido úrico)",
                "sangrado gástrico (CONTRAINDICADO con ketorolaco)",
            ),
            ("náuseas o molestia gástrica", "dolor de cabeza", "brote transitorio de gota al inicio"),
            (
                "Beber abundante agua (≥2 L/día) para prevenir cálculos renales; evitar aspirina (anula su efecto uricosúrico) y JAMÁS combinar con ketorolaco o metotrexato sin ajuste especializado.",
                "Pierde eficacia en insuficiencia renal grave (TFG <30 mL/min).",
            ),
        ),
        (
            "letrozole", "Letrozol", "72965", "L02BG04",
            "Inhibidor de aromatasa oral (cáncer de mama HR+ · contraindicado con tamoxifeno y embarazo)",
            ("letrozol", "letrozole", "femara"),
            (
                "fracturas o dolor óseo progresivo (vigilar densidad ósea con calcio/vitamina D)",
                "dolor torácico o falta de aire",
            ),
            ("sofocos y sudoración", "dolor o rigidez articular matutina", "fatiga o elevación leve de colesterol"),
            (
                "Tomar 1 comprimido (2,5 mg) al día a la misma hora, con o sin comidas; NO combinar con tamoxifeno ni con terapia de estrógenos (reducen su eficacia).",
                "Contraindicado en embarazo y lactancia.",
            ),
        ),
        (
            "hydroxyurea", "Hidroxiurea (Hidroxicarbamida)", "5552", "L01XX05",
            "Citotóxico antineoplásico / drepanocitosis de margen estrecho (NTI · vigilar hemograma · teratogénico)",
            ("hidroxiurea", "hydroxyurea", "hidroxicarbamida", "hydroxycarbamide", "hydrea", "siklos"),
            (
                "fiebre, escalofríos, dolor de garganta, sangrado o moretones inusuales (mielosupresión — hemograma urgente)",
                "úlceras dolorosas en piernas/tobillos o boca",
                "dificultad respiratoria con fiebre o tos seca",
            ),
            ("náuseas leves", "oscurecimiento de uñas o piel", "fatiga leve"),
            (
                "Manejar cápsulas/comprimidos con higiene estricta (lavar manos tras tocar el envase; no abrir cápsulas). Requiere controles regulares de hemograma y ajuste en ERC.",
                "CONTRAINDICADAS vacunas vivas atenuadas y embarazo; evitar sumar mielotóxicos sin hematología.",
            ),
        ),
        (
            "cyclophosphamide", "Ciclofosfamida", "3002", "L01AA01",
            "Alquilante inmunosupresor / oncológico (cistitis hemorrágica · vacunas vivas contraindicadas · teratogénico)",
            ("ciclofosfamida", "cyclophosphamide", "genoxal", "endoxan", "cytoxan"),
            (
                "sangre en la orina o dolor/ardor intenso al orinar (cistitis hemorrágica — avisar HOY)",
                "fiebre, infecciones repetidas, sangrado o fatiga extrema (mielosupresión)",
                "falta de aire progresiva o hinchazón",
            ),
            ("náuseas o pérdida de apetito", "caída del cabello (alopecia)", "fatiga"),
            (
                "Tomar la dosis oral por la MAÑANA con abundante líquido y vaciar la vejiga con frecuencia (nunca acostarse sin orinar) para proteger la vejiga.",
                "CONTRAINDICADAS vacunas vivas atenuadas y embarazo; vigilar mielotoxicidad con alopurinol, clozapina o cotrimoxazol.",
            ),
        ),

        # === BLOQUE 1C — Onco-Hematología y Biológicos P0 (4 — desbloquea pack_v270_vaccines.py!) ===
        (
            "lenalidomide", "Lenalidomida", "337535", "L04AX04",
            "Inmunomodulador hematológico oral (TERATÓGENO EXTREMO · trombosis con dexametasona · ajuste renal)",
            ("lenalidomida", "lenalidomide", "revlimid"),
            (
                "dolor o hinchazón en una pierna, falta de aire súbita o dolor de pecho (alto riesgo de trombosis, especialmente junto a dexametasona)",
                "fiebre, sangrado o infecciones (neutropenia/trombocitopenia)",
                "erupción cutánea extensa con ampollas",
            ),
            ("fatiga", "estreñimiento o diarrea", "calambres musculares o erupción leve"),
            (
                "Programa obligatorio de Prevención de Embarazos (teratógeno extremo). Respetar estrictamente los ciclos (habitualmente 21 días de toma + 7 días de descanso) y tragar cápsulas enteras sin abrir.",
                "Requiere tromboprofilaxis médica cuando se combina con dexametasona y ajuste obligatorio si CrCl <60 mL/min.",
            ),
        ),
        (
            "olaparib", "Olaparib", "1597582", "L01XK01",
            "Antineoplásico inhibidor PARP (sustrato CYP3A4 con tope obligatorio · comprimidos ≠ cápsulas)",
            ("olaparib", "lynparza"),
            (
                "falta de aire nueva o tos persistente con fiebre (neumonitis — consultar de inmediato)",
                "fatiga extrema, palidez, fiebre o sangrado (anemia/mielosupresión)",
                "hinchazón o dolor en una pierna (trombosis)",
            ),
            ("náuseas o fatiga", "anemia leve", "alteración del gusto o diarrea leve"),
            (
                "NO intercambiar comprimidos (300 mg c/12 h) con cápsulas antiguas (400 mg c/12 h) mg por mg; evitar jugo de pomelo y naranja amarga.",
                "Los inhibidores CYP3A4 (itraconazol, claritromicina, fluconazol, diltiazem) exigen reducir drásticamente la dosis; los inductores (rifampicina, carbamazepina, hierba de San Juan) anulan su eficacia.",
            ),
        ),
        (
            "upadacitinib", "Upadacitinib", "2196092", "L04AF03",
            "Inhibidor selectivo JAK1 inmunomodulador (sustrato CYP3A4 · vacunas vivas contraindicadas)",
            ("upadacitinib", "rinvoq"),
            (
                "fiebre persistente, tos o herpes zóster doloroso (infecciones graves)",
                "dolor o hinchazón en una pierna, dolor de pecho o falta de aire (riesgo trombótico/cardiovascular)",
                "dolor abdominal agudo intenso",
            ),
            ("infecciones respiratorias leves", "acné leve", "elevación de colesterol o CPK"),
            (
                "Tragar el comprimido de liberación prolongada entero sin partir ni triturar; evitar jugo de pomelo y vacunas vivas atenuadas.",
                "Con inhibidores fuertes CYP3A4 (claritromicina, itraconazol, ritonavir) tope de 15 mg/día; no combinar con biológicos ni con otros inhibidores JAK.",
            ),
        ),
        (
            "adalimumab", "Adalimumab", "327361", "L04AB04",
            "Anticuerpo monoclonal biológico anti-TNFα (PAUTA QUINCENAL SC · vacunas vivas contraindicadas)",
            ("adalimumab", "humira", "hyrimoz", "amgevita", "imraldi", "hadlima", "idacio", "yuflyma"),
            (
                "fiebre persistente, sudoración nocturna, pérdida de peso o tos prolongada (descartar infección grave o reactivación de tuberculosis)",
                "entumecimiento, debilidad o problemas visuales nuevos",
                "erupción cutánea extensa o falta de aire tras la inyección",
            ),
            ("enrojecimiento, picazón o molestia leve en el sitio de inyección subcutánea", "dolor de cabeza o resfriado leve"),
            (
                "PAUTA HABITUAL CADA 14 DÍAS (quincenal subcutánea — NUNCA diaria); conservar en refrigerador (2–8 °C) sin congelar y sacar 15–30 min antes de aplicar.",
                "CONTRAINDICADAS las vacunas vivas atenuadas; NO combinar con otros biológicos ni inhibidores JAK (tofacitinib, upadacitinib).",
            ),
        ),
    ]
    return [
        DrugEntry(
            inn_en=inn_en,
            inn_es=inn_es,
            rxcui=rxcui,
            atc_code=atc,
            therapeutic_class_es=cls,
            aliases=aliases,
            red_flag_symptoms_es=red_flags,
            common_effects_es=common,
            practical_tips_es=tips,
        )
        for (inn_en, inn_es, rxcui, atc, cls, aliases, red_flags, common, tips) in specs
    ]


# ---------------------------------------------------------------------------
# 3. +14 High-Frequency Fixed-Dose Combinations (FDCs — ES / LATAM / Global)
# ---------------------------------------------------------------------------
def build_extra_combos_v290(ComboProduct: type) -> list:
    return [
        # 11 Ready-NOW high-frequency FDCs
        ComboProduct(
            brand_display="Cosyrel / Prestilol (Bisoprolol + Perindopril)",
            aliases=("cosyrel", "prestilol", "bisoprolol perindopril", "perindopril bisoprolol"),
            ingredients_en=("bisoprolol", "perindopril"),
            note_es="Antihipertensivo/cardioprotector expandido a bisoprolol (betabloqueador) + perindopril (IECA: vigilar potasio, evitar AINEs frecuentes y lavado ≥36 h con sacubitrilo/valsartán).",
        ),
        ComboProduct(
            brand_display="Triveram / Lipertance (Atorvastatina + Perindopril + Amlodipino)",
            aliases=("triveram", "lipertance", "atorvastatina perindopril amlodipino"),
            ingredients_en=("atorvastatin", "perindopril", "amlodipine"),
            note_es="Polipíldora cardiovascular triple expandida a atorvastatina (sustrato CYP3A4: vigilar claritromicina/Paxlovid) + perindopril + amlodipino.",
        ),
        ComboProduct(
            brand_display="Tenoretic / Blokium-Diú (Atenolol + Clortalidona)",
            aliases=("tenoretic", "blokium diu", "blokium-diu", "atenolol clortalidona", "clortalidona atenolol"),
            ingredients_en=("atenolol", "chlorthalidone"),
            note_es="Antihipertensivo combinado expandido a atenolol (betabloqueador) + clortalidona (diurético tiazídico de acción prolongada: vigilar potasio/sodio y litio).",
        ),
        ComboProduct(
            brand_display="Acovil Plus / Tritace HCT (Ramipril + Hidroclorotiazida)",
            aliases=("acovil plus", "tritace hct", "delix plus", "ramipril hidroclorotiazida", "ramipril hctz"),
            ingredients_en=("ramipril", "hydrochlorothiazide"),
            note_es="Antihipertensivo combinado expandido a ramipril (IECA) + hidroclorotiazida (vigilar Triple Whammy renal con AINEs y embarazo).",
        ),
        ComboProduct(
            brand_display="Zestoretic / Doneka Plus (Lisinopril + Hidroclorotiazida)",
            aliases=("zestoretic", "prinzide", "doneka plus", "lisinopril hidroclorotiazida", "lisinopril hctz"),
            ingredients_en=("lisinopril", "hydrochlorothiazide"),
            note_es="Antihipertensivo combinado expandido a lisinopril (IECA) + hidroclorotiazida (vigilar Triple Whammy renal con AINEs, litio y embarazo).",
        ),
        ComboProduct(
            brand_display="Qternmet XR (Dapagliflozina + Saxagliptina + Metformina)",
            aliases=("qternmet", "qternmet xr", "dapagliflozina saxagliptina metformina"),
            ingredients_en=("dapagliflozin", "saxagliptin", "metformin"),
            note_es="Antidiabético triple expandido a dapagliflozina (regla SADMANS) + saxagliptina (CYP3A4) + metformina (contraindicada si TFG <30 mL/min).",
        ),
        ComboProduct(
            brand_display="Tandemact / Duetact (Pioglitazona + Glimepirida)",
            aliases=("tandemact", "duetact", "pioglitazona glimepirida", "glimepirida pioglitazona"),
            ingredients_en=("pioglitazone", "glimepiride"),
            note_es="Antidiabético combinado expandido a pioglitazona (evitar gemfibrozilo y vigilar edema/IC) + glimepirida (riesgo de hipoglucemia).",
        ),
        ComboProduct(
            brand_display="Hemicraneal / Aceta-Migra (Paracetamol + Cafeína + Ergotamina)",
            aliases=("hemicraneal", "aceta migra", "aceta-migra", "paracetamol cafeina ergotamina"),
            ingredients_en=("acetaminophen", "caffeine", "ergotamine"),
            note_es="ATENCIÓN: antimigrañoso combinado que contiene ERGOTAMINA (CONTRAINDICADA con claritromicina, azoles, ritonavir, Paxlovid y triptanes por ergotismo fatal) + paracetamol (sumar al tope diario) + cafeína.",
        ),
        ComboProduct(
            brand_display="Treximet (Sumatriptán + Naproxeno)",
            aliases=("treximet", "sumatriptan naproxeno", "naproxeno sumatriptan"),
            ingredients_en=("sumatriptan", "naproxen"),
            note_es="Antimigrañoso combinado expandido a sumatriptán (triptán: no combinar con ergotamina en <24 h) + naproxeno (AINE: vigilar estómago, riñón y anticoagulantes).",
        ),
        ComboProduct(
            brand_display="Astefor / Neobrufen con Codeína / Nurofen Plus (Ibuprofeno + Codeína)",
            aliases=("astefor", "neobrufen con codeina", "nurofen plus", "ibuprofeno codeina", "codeina ibuprofeno"),
            ingredients_en=("ibuprofen", "codeine"),
            note_es="Analgésico combinado expandido a ibuprofeno (AINE: riesgo GI/renal/anticoagulantes) + CODEÍNA (opioide CPIC CYP2D6: riesgo de sedación/depresión respiratoria y contraindicado en <12 años y lactancia).",
        ),
        ComboProduct(
            brand_display="Ventide / Clenil Compositum (Salbutamol + Beclometasona)",
            aliases=("ventide", "butosol", "clenil compositum", "salbutamol beclometasona", "beclometasona salbutamol"),
            ingredients_en=("salbutamol", "beclometasone"),
            note_es="Inhalador combinado expandido a salbutamol (broncodilatador SABA) + beclometasona (corticoide inhalado: enjuagar boca tras usar; vigilar betabloqueadores no selectivos).",
        ),
        # 3 FDCs unlocked directly by Ola 1 new INNs (amiloride, captopril, misoprostol)
        ComboProduct(
            brand_display="Ameride / Moduretic (Amilorida + Hidroclorotiazida)",
            aliases=("ameride", "moduretic", "amilorida hidroclorotiazida", "hidroclorotiazida amilorida", "amilorida hctz"),
            ingredients_en=("amiloride", "hydrochlorothiazide"),
            note_es="Diurético combinado expandido a amilorida (ahorrador de potasio: vigilar hiperkalemia con IECA/ARA-II/K+) + hidroclorotiazida (vigilar sodio y litio).",
        ),
        ComboProduct(
            brand_display="Capozide / Cesplon Plus (Captopril + Hidroclorotiazida)",
            aliases=("capozide", "ecazide", "cesplon plus", "captopril hidroclorotiazida", "captopril hctz"),
            ingredients_en=("captopril", "hydrochlorothiazide"),
            note_es="Antihipertensivo combinado expandido a captopril (IECA: evitar en embarazo y lavado ≥36 h con sacubitrilo/valsartán) + hidroclorotiazida.",
        ),
        ComboProduct(
            brand_display="Arthrotec / Artrotec (Diclofenaco + Misoprostol)",
            aliases=("arthrotec", "artrotec", "diclofenaco misoprostol", "misoprostol diclofenaco"),
            ingredients_en=("diclofenac", "misoprostol"),
            note_es="ALERTA CRÍTICA: contiene diclofenaco (AINE: riesgo cardiovascular/renal/sangrado) + MISOPROSTOL (ESTRICTAMENTE CONTRAINDICADO en embarazo por teratogenicidad y efecto abortivo).",
        ),
    ]


# ---------------------------------------------------------------------------
# 4. CYP / Transporter Roles, PD Risk Tags, ACB/Sedative Burden, Population & Exposure Alerts
# ---------------------------------------------------------------------------
def build_extra_enzyme_roles_v290(EnzymeRoleSpec: type, slco1b1: str) -> dict[str, list]:
    return {
        "theophylline": [
            EnzymeRoleSpec("CYP1A2", "substrate", "sensitive", note_es="Sustrato sensible de margen estrecho CYP1A2 (ciprofloxacino y fluvoxamina disparan toxicidad grave; tabaco induce y dejar de fumar intoxica)."),
        ],
        "methadone": [
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Metabolismo múltiple CYP3A4/CYP2B6/CYP2C19: inhibidores fuertes elevan sedación y QT; inductores precipitan abstinencia."),
            EnzymeRoleSpec("CYP2B6", "substrate", "major"),
            EnzymeRoleSpec("CYP2D6", "inhibitor", "moderate", note_es="Inhibe CYP2D6 (puede elevar antidepresivos tricíclicos o reducir activación de codeína/tramadol)."),
        ],
        "phenobarbital": [
            EnzymeRoleSpec("CYP3A4", "inducer", "strong", note_es="Pan-inductor enzimático potente (CYP3A4/2C9/2C19/1A2/UGT): reduce drásticamente warfarina, ACOD, anticonceptivos, VIH y lamotrigina."),
            EnzymeRoleSpec("CYP2C9", "inducer", "strong"),
            EnzymeRoleSpec("CYP2C19", "inducer", "strong"),
            EnzymeRoleSpec("CYP1A2", "inducer", "strong"),
            EnzymeRoleSpec("UGT1A1", "inducer", "strong"),
        ],
        "rasagiline": [
            EnzymeRoleSpec("CYP1A2", "substrate", "sensitive", note_es="Metabolizada principalmente por CYP1A2: ciprofloxacino o fluvoxamina duplican exposición (tope 0,5 mg/día)."),
        ],
        "midazolam": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato sensible de referencia CYP3A4: inhibidores fuertes (ritonavir, Paxlovid, itraconazol, claritromicina) aumentan AUC 10–15× → CONTRAINDICADO."),
        ],
        "cabergoline": [
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Sustrato CYP3A4: inhibidores fuertes (claritromicina, itraconazol, ritonavir) aumentan riesgo de ergotismo/hipotensión."),
        ],
        "methylergometrine": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato sensible CYP3A4: inhibidores fuertes están CONTRAINDICADOS por vasoespasmo/ergotismo grave."),
        ],
        "cinacalcet": [
            EnzymeRoleSpec("CYP2D6", "inhibitor", "strong", note_es="Inhibidor FUERTE de CYP2D6 (fenoconversión a metabolizador lento: anula tamoxifeno/codeína/tramadol y eleva flecainida/metoprolol/amitriptilina)."),
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Inhibidores fuertes CYP3A4 aumentan exposición de cinacalcet (vigilar hipocalcemia)."),
        ],
        "ulipristal": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Inductores potentes CYP3A4 (rifampicina, carbamazepina, fenitoína, efavirenz, hierba de San Juan) reducen marcadamente su eficacia anticonceptiva."),
        ],
        "nimodipine": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato altamente sensible CYP3A4: inhibidores fuertes (claritromicina, itraconazol, ritonavir, Paxlovid) están CONTRAINDICADOS por hipotensión refractaria."),
        ],
        "aprepitant": [
            EnzymeRoleSpec("CYP3A4", "inhibitor", "moderate", note_es="Inhibidor moderado CYP3A4 durante días 1–3 (duplica dexametasona oral → reducir al 50 %; eleva sustratos CYP3A4)."),
            EnzymeRoleSpec("CYP2C9", "inducer", "moderate", note_es="Induce CYP2C9 tras la pauta de 3 días (reduce INR de warfarina/acenocumarol ~34 % hacia día 7–10)."),
            EnzymeRoleSpec("CYP3A4", "substrate", "major"),
        ],
        "letrozole": [
            EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
            EnzymeRoleSpec("CYP2C19", "inhibitor", "moderate", note_es="Inhibidor moderado CYP2C19 (vigilar sustratos de margen estrecho como fenitoína o clopidogrel)."),
        ],
        "cyclophosphamide": [
            EnzymeRoleSpec("CYP2B6", "substrate", "major", note_es="Profármaco activado por CYP2B6/2C9/3A4 (inhibidores o inductores fuertes alteran eficacia y toxicidad)."),
            EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
        ],
        "lenalidomide": [
            EnzymeRoleSpec("P-gp", "substrate", "minor", note_es="Puede aumentar Cmax de digoxina (monitorizar niveles de digoxina)."),
        ],
        "olaparib": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Sustrato sensible CYP3A4: inhibidores fuertes exigen tope 100 mg c/12 h; moderados tope 150 mg c/12 h; inductores fuertes reducen AUC ~87 %."),
        ],
        "upadacitinib": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="Metabolizado principalmente por CYP3A4: inhibidores fuertes exigen tope 15 mg/día; inductores fuertes reducen AUC ~60 %."),
        ],
        "lacosamide": [
            EnzymeRoleSpec("CYP2C19", "substrate", "minor"),
        ],
        "tinidazole": [
            EnzymeRoleSpec("CYP3A4", "substrate", "minor"),
        ],
        "clonidine": [
            EnzymeRoleSpec("CYP2D6", "substrate", "minor"),
        ],
    }


EXTRA_PD_RISK_TAGS_V290: dict[str, set[str]] = {
    "tranexamic acid": {"thrombosis_risk", "seizure_threshold"},
    "linezolid": {"serotonergic", "maoi"},
    "meropenem": {"seizure_threshold"},
    "vancomycin": {"nephrotoxic"},
    "theophylline": {"seizure_threshold"},
    "epinephrine": {"sympathomimetic"},
    "oxymetazoline": {"sympathomimetic"},
    "captopril": {"hyperkalemia", "nephrotoxic", "raas_blocker"},
    "clonidine": {"cns_depression", "bradycardia"},
    "amiloride": {"hyperkalemia"},
    "indomethacin": {"bleeding_risk", "nephrotoxic", "nsaid", "hyperkalemia"},
    "desmopressin": {"hyponatremia"},
    "methadone": {"qt_prolongation", "opioid", "cns_depression", "serotonergic"},
    "phenobarbital": {"cns_depression"},
    "rasagiline": {"serotonergic", "maoi"},
    "midazolam": {"benzo", "cns_depression"},
    "biperiden": {"anticholinergic", "cns_depression"},
    "lacosamide": {"bradycardia"},
    "pramipexole": {"cns_depression"},
    "brimonidine": {"cns_depression"},
    "acetazolamide": {"hypokalemia"},
    "acitretin": {"hepatotoxic"},
    "fondaparinux": {"bleeding_risk"},
    "zoledronic acid": {"nephrotoxic"},
    "hydroxyurea": {"myelosuppression"},
    "cyclophosphamide": {"myelosuppression"},
    "lenalidomide": {"myelosuppression", "thrombosis_risk"},
    "olaparib": {"myelosuppression"},
    "upadacitinib": {"thrombosis_risk"},
}

EXTRA_ACB_SCORES_V290: dict[str, int] = {
    "biperiden": 3,
    "methadone": 1,
    "midazolam": 1,
    "captopril": 1,
    "theophylline": 1,
    "indomethacin": 1,
}

EXTRA_SEDATIVE_INNS_V290: set[str] = {
    "methadone",
    "phenobarbital",
    "midazolam",
    "biperiden",
    "clonidine",
    "pramipexole",
    "lacosamide",
    "brimonidine",
}

EXTRA_GERIATRIC_ALERTS_V290: dict[str, str] = {
    "indomethacin": "Seguridad geriátrica AEMPS/FDA (EVITAR en ≥65 años): entre los AINEs clásicos es el que más produce confusión/cefalea del SNC, hemorragia digestiva y daño renal agudo.",
    "clonidine": "Seguridad geriátrica AEMPS/FDA (EVITAR como primera línea en ≥65 años): alto riesgo de hipotensión ortostática, bradicardia, sedación y crisis hipertensiva de rebote al suspender.",
    "biperiden": "Seguridad geriátrica AEMPS/FDA (EVITAR en ≥65 años): anticolinérgico potente (ACB 3) con alto riesgo de delirio, deterioro cognitivo, retención urinaria, caídas y antagonismo con donepezilo.",
    "phenobarbital": "Seguridad geriátrica AEMPS/FDA (EVITAR iniciar en ≥65 años): sedación prolongada, caídas, fracturas, dependencia y múltiples interacciones enzimáticas.",
    "methadone": "Seguridad geriátrica AEMPS/FDA: vida media impredecible (hasta >50 h), riesgo elevado de acumulación, prolongación QT, caídas y depresión respiratoria.",
    "midazolam": "Seguridad geriátrica AEMPS/FDA: extrema sensibilidad a sedación prolongada, apnea, delirio y caídas; usar dosis reducidas bajo estricta monitorización.",
    "desmopressin": "Seguridad geriátrica AEMPS/FDA (alerta de hiponatremia): riesgo muy elevado de hiponatremia grave en ≥65 años; evitar o monitorizar sodio sérico estrechamente.",
    "theophylline": "Seguridad geriátrica AEMPS/FDA: margen terapéutico estrecho y menor aclaramiento hepático/cardíaco en mayores → alto riesgo de arritmias y convulsiones.",
    "pramipexole": "Seguridad geriátrica AEMPS/FDA: alto riesgo de hipotensión ortostática, alucinaciones visuales y ataques súbitos de sueño; ajustar por función renal.",
}

EXTRA_PEDIATRIC_ALERTS_V290: dict[str, str] = {
    "brimonidine": "CONTRAINDICADA en menores de 2 años (y evitar en <6 años / <20 kg): riesgo potencialmente mortal de depresión del SNC, apnea, bradicardia e hipotermia tras absorción ocular.",
    "oxymetazoline": "CONTRAINDICADA la concentración de adultos en menores de 6 años: la ingestión accidental o sobredosis nasal puede causar coma, bradicardia y depresión respiratoria grave.",
    "ceftriaxone": "CONTRAINDICADA en neonatos ≤28 días que reciban soluciones IV con calcio (precipitados pulmonares/renales fatales) y en neonatos con hiperbilirrubinemia (riesgo de kernicterus).",
    "nitazoxanide": "Evitar en menores de 1 año; en niños de 1–11 años verificar estrictamente la concentración de la suspensión (100 mg/5 mL) y medir con jeringa oral.",
    "oseltamivir": "En pediatría confirmar la concentración exacta del frasco (6 mg/mL) para evitar errores mL ↔ mg y vigilar síntomas neuropsiquiátricos transitorios durante la fiebre.",
    "mebendazole": "Evitar en menores de 1–2 años salvo indicación especializada; confirmar frasco 100 mg/5 mL en suspensión oral.",
    "nystatin": "Aplicar lentamente a los lados de la boca en lactantes para evitar atragantamiento; medir con gotero/jeringa graduada en mL (100.000 UI/mL).",
    "lacosamide": "En jarabe pediátrico confirmar siempre la concentración exacta (10 mg/mL) y no confundir mg con mL.",
    "acitretin": "Evitar salvo dermatólogo pediátrico (cierre prematuro de epífisis óseas y toxicidad hepática/lipídica).",
}

EXTRA_PREGNANCY_ALERTS_V290: dict[str, str] = {
    "misoprostol": "ESTRICTAMENTE CONTRAINDICADO cuando se usa como gastroprotector en embarazo: teratógeno (secuencia de Möbius) y uterotónico/abortivo (riesgo de ruptura uterina).",
    "acitretin": "TERATÓGENO EXTREMO (CONTRAINDICADO): malformaciones graves durante el tratamiento y hasta 3 AÑOS después de suspenderlo (prohibido alcohol, que prolonga aún más su permanencia).",
    "lenalidomide": "TERATÓGENO EXTREMO (CONTRAINDICADO — análogo de talidomida): programa obligatorio de prevención de embarazos con doble anticoncepción y test frecuentes.",
    "captopril": "CONTRAINDICADO en embarazo (especialmente 2.º y 3.º trimestre): toxicidad fetal renal grave, oligohidramnios y malformaciones (valorar labetalol, nifedipino o metildopa).",
    "phenobarbital": "TERATÓGENO MAYOR en embarazo: riesgo elevado de malformaciones congénitas y alteración del neurodesarrollo (valorar alternativas antes de concebir; nunca suspender bruscamente sin neurología).",
    "letrozole": "CONTRAINDICADO en embarazo: toxicidad embriofetal y teratogenicidad (confirmar estado posmenopáusico o test negativo).",
    "hydroxyurea": "CONTRAINDICADA en embarazo: citotóxico con riesgo teratogénico y embriotóxico (anticoncepción eficaz obligatoria).",
    "cyclophosphamide": "CONTRAINDICADA en embarazo (especialmente 1.er trimestre): citotóxico alquilante gravemente teratogénico y abortivo.",
    "olaparib": "CONTRAINDICADO en embarazo: genotóxico y embriotóxico (anticoncepción eficaz durante tratamiento y 6 meses tras finalizar).",
    "upadacitinib": "CONTRAINDICADO en embarazo: toxicidad embriofetal en estudios (mantener anticoncepción eficaz hasta 4 semanas después de suspender).",
    "indomethacin": "Evitar en embarazo (especialmente ≥20 semanas: oligohidramnios y cierre prematuro del conducto arterioso fetal).",
    "zoledronic acid": "CONTRAINDICADO en embarazo: toxicidad esquelética fetal y persistencia prolongada en hueso.",
    "risedronate": "Evitar en embarazo (permanece en hueso; sin datos de seguridad fetal).",
    "tinidazole": "CONTRAINDICADO en el primer trimestre de embarazo.",
    "mebendazole": "Evitar durante el primer trimestre de embarazo salvo valoración riesgo/beneficio estricta.",
    "acetazolamide": "Evitar en el primer trimestre de embarazo (riesgo teratogénico/acidosis metabólica fetal).",
    "methylergometrine": "CONTRAINDICADA durante el embarazo y antes del alumbramiento (hiperestimulación uterina y sufrimiento fetal; uso exclusivo posparto).",
    "tranexamic acid": "Cruza la placenta; reservar en embarazo únicamente si el beneficio hemostático supera el riesgo bajo criterio obstétrico.",
}

EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V290: dict[str, str] = {
    "propylthiouracil": "Opción antitiroidea de elección durante el 1.er trimestre de embarazo (menor teratogenicidad que metimazol); suele valorarse cambio a metimazol desde el 2.º trimestre para proteger el hígado materno.",
    "oseltamivir": "Antiviral de elección en embarazadas con sospecha o confirmación de influenza (iniciar precozmente).",
    "hydralazine": "Antihipertensivo utilizado en hipertensión severa del embarazo/preeclampsia bajo seguimiento obstétrico.",
    "ursodeoxycholic acid": "Tratamiento de primera línea en colestasis intrahepática del embarazo bajo seguimiento obstétrico.",
}

EXTRA_LACTATION_ALERTS_V290: dict[str, str] = {
    "acitretin": "CONTRAINDICADA en lactancia (pasa a la leche materna con toxicidad retinoide para el lactante).",
    "lenalidomide": "CONTRAINDICADA en lactancia (riesgo de toxicidad hematológica e inmunológica grave).",
    "cyclophosphamide": "CONTRAINDICADA en lactancia (pasa a la leche causando neutropenia e inmunosupresión en el lactante).",
    "hydroxyurea": "CONTRAINDICADA en lactancia (citotóxico excretado en leche materna).",
    "olaparib": "CONTRAINDICADO en lactancia y hasta 1 mes después de la última dosis.",
    "upadacitinib": "CONTRAINDICADO en lactancia (excreción probable y riesgo inmunosupresor).",
    "letrozole": "CONTRAINDICADO en lactancia (inhibición estrogénica y riesgo de toxicidad en el lactante).",
    "cabergoline": "Inhibe directamente la producción de leche materna (no usar si se desea mantener la lactancia).",
    "tinidazole": "Interrumpir lactancia durante el tratamiento y hasta 72 horas después de la última dosis.",
    "phenobarbital": "Pasa a la leche materna con riesgo de sedación acumulada y abstinencia en el lactante; vigilar estrechamente.",
    "methadone": "Compatible solo bajo programa supervisado estable; vigilar sedación/respiración del lactante.",
}

# STRICTLY dict[str, str] keyed by "moderate_ckd" / "severe_ckd" (required by renal guardrail test!)
EXTRA_RENAL_ALERTS_V290: dict[str, dict[str, str]] = {
    "tranexamic acid": {
        "moderate_ckd": "Eliminación 95 % renal: reducir dosis y espaciar a cada 12 horas (tope 2.000 mg/día) para evitar acumulación y convulsiones.",
        "severe_ckd": "CONTRAINDICADO en ERC grave en ficha EMA/AEMPS por acumulación renal y riesgo de convulsiones (si uso excepcional bajo nefrología, tope ≤500–1.000 mg cada 24 h).",
    },
    "fondaparinux": {
        "moderate_ckd": "Vigilar sangrado y función renal (CrCl 30–50 mL/min: valorar reducción profiláctica a 1,5 mg/día).",
        "severe_ckd": "CONTRAINDICADO con CrCl <30 mL/min por acumulación severa y hemorragia mayor sin reversión con protamina.",
    },
    "zoledronic acid": {
        "moderate_ckd": "Hidratación rigurosa y creatinina previa; contraindicado si CrCl <35 mL/min (Aclasta) o <30 mL/min (Zometa).",
        "severe_ckd": "CONTRAINDICADO en ERC grave (CrCl <35 mL/min): alto riesgo de necrosis tubular aguda y fallo renal.",
    },
    "risedronate": {
        "moderate_ckd": "Utilizable con precaución si CrCl ≥30 mL/min manteniendo hidratación adecuada.",
        "severe_ckd": "CONTRAINDICADO si CrCl <30 mL/min por eliminación renal y riesgo de acumulación ósea/renal.",
    },
    "amiloride": {
        "moderate_ckd": "Alto riesgo de hiperkalemia en ERC moderada (controlar potasio y creatinina estrechamente).",
        "severe_ckd": "CONTRAINDICADO en ERC grave (TFG <30 mL/min) o hiperkalemia por riesgo de arritmia mortal.",
    },
    "indomethacin": {
        "moderate_ckd": "Evitar si es posible: alto riesgo de deterioro agudo de TFG, retención hidrosalina e hiperkalemia.",
        "severe_ckd": "CONTRAINDICADO en ERC grave (TFG <30 mL/min) por nefrotoxicidad directa y fallo renal agudo.",
    },
    "meropenem": {
        "moderate_ckd": "Requiere reducción de dosis o alargamiento del intervalo a cada 12 horas si CrCl <50 mL/min.",
        "severe_ckd": "Ajuste obligatorio en ERC grave (CrCl <25 mL/min: mitad de dosis cada 12–24 h) para evitar neurotoxicidad y convulsiones.",
    },
    "vancomycin": {
        "moderate_ckd": "Ajuste obligatorio guiado por niveles plasmáticos (AUC/valle) y creatinina frecuente (nefrotoxicidad).",
        "severe_ckd": "Alto riesgo de nefrotoxicidad y acumulación: espaciar dosis según niveles plasmáticos/nefrología.",
    },
    "oseltamivir": {
        "moderate_ckd": "Con CrCl 31–60 mL/min reducir a 30 mg c/12 h (tratamiento) o 30 mg c/24 h (profilaxis).",
        "severe_ckd": "Con CrCl 11–30 mL/min reducir a 30 mg cada 24 horas (tratamiento) o 30 mg cada 48 horas (profilaxis).",
    },
    "pramipexole": {
        "moderate_ckd": "Eliminación renal mayoritaria: reducir frecuencia a 2 veces/día (CrCl 20–50 mL/min) y tope diario reducido.",
        "severe_ckd": "Con CrCl <20 mL/min dosis única diaria reducida (máx. 1,5 mg/día de sal); evitar liberación prolongada si CrCl <30 mL/min.",
    },
    "lacosamide": {
        "moderate_ckd": "Sin ajuste necesario con CrCl >30 mL/min; vigilar mareo/PR.",
        "severe_ckd": "En ERC grave (CrCl ≤30 mL/min) tope máximo reducido a 300 mg/día (150 mg c/12 h).",
    },
    "acetazolamide": {
        "moderate_ckd": "Espaciar intervalo (no administrar más de cada 12 h) y vigilar acidosis metabólica.",
        "severe_ckd": "CONTRAINDICADA en ERC grave (CrCl <10–30 mL/min) por riesgo de acidosis metabólica severa y neurotoxicidad.",
    },
    "desmopressin": {
        "moderate_ckd": "CONTRAINDICADA si CrCl <50 mL/min (especialmente en nocturia) por acumulación e hiponatremia grave.",
        "severe_ckd": "CONTRAINDICADA en ERC grave (CrCl <50 mL/min): riesgo elevado de intoxicación acuosa e hiponatremia.",
    },
    "lenalidomide": {
        "moderate_ckd": "Ajuste obligatorio en CrCl 30–59 mL/min (ej. 10 mg/día en mieloma) por eliminación renal principal.",
        "severe_ckd": "En CrCl <30 mL/min reducir drásticamente (15 mg cada 48 h o 5 mg/día según protocolo hematológico).",
    },
    "olaparib": {
        "moderate_ckd": "Con CrCl 31–50 mL/min reducir dosis a 200 mg cada 12 horas (400 mg/día).",
        "severe_ckd": "No recomendado en CrCl ≤30 mL/min por falta de datos y riesgo de toxicidad hematológica.",
    },
    "hydroxyurea": {
        "moderate_ckd": "Reducción del 50 % de dosis si CrCl <60 mL/min y monitorización estrecha de hemograma.",
        "severe_ckd": "Ajuste severo (hasta 50–80 % de reducción) con control hematológico estrecho por riesgo de mielosupresión profunda.",
    },
    "probenecid": {
        "moderate_ckd": "Eficacia uricosúrica disminuida y mayor riesgo de litiasis si TFG <50 mL/min.",
        "severe_ckd": "Ineficaz y no recomendado en ERC grave (TFG <30 mL/min).",
    },
    "captopril": {
        "moderate_ckd": "Iniciar dosis bajas y controlar creatinina y potasio a las 1–2 semanas.",
        "severe_ckd": "Reducir dosis máxima (≤75 mg/día) y monitorizar potasio y TFG estrechamente por riesgo de hiperkalemia/deterioro agudo.",
    },
}

EXTRA_HEPATIC_ALERTS_V290: dict[str, str] = {
    "propylthiouracil": "ALERTA HEPÁTICA GRAVE (FDA Boxed): riesgo de fallo hepático fulminante; evitar en hepatopatía severa y suspender/evaluar ante ictericia o elevación marcada de transaminasas.",
    "acitretin": "CONTRAINDICADA en insuficiencia hepática moderada-grave; controlar transaminasas cada 1–2 semanas al inicio.",
    "acetazolamide": "CONTRAINDICADA en cirrosis o insuficiencia hepática grave: puede precipitar encefalopatía hepática por retención de amonio.",
    "theophylline": "Reducir dosis ≥50 % en cirrosis/insuficiencia hepática y controlar niveles plasmáticos (alto riesgo de intoxicación).",
    "methadone": "Metabolismo hepático lento: iniciar dosis bajas y titular con extrema cautela en cirrosis por acumulación y depresión respiratoria.",
    "phenobarbital": "CONTRAINDICADO en insuficiencia hepática grave (puede precipitar coma hepático).",
    "rasagiline": "CONTRAINDICADA en insuficiencia hepática grave y no recomendada en moderada (Child-Pugh B/C).",
    "lacosamide": "En insuficiencia hepática leve-moderada tope máximo 300 mg/día; evitar en Child-Pugh C.",
    "upadacitinib": "No recomendado en insuficiencia hepática grave (Child-Pugh C).",
    "indomethacin": "Evitar en hepatopatía grave o cirrosis (riesgo de sangrado variceal y síndrome hepatorrenal).",
    "midazolam": "Reducción marcada del aclaramiento en cirrosis: riesgo de sedación prolongada y precipitación de encefalopatía hepática.",
}

EXTRA_EXPOSURE_RULES_V290: dict[tuple[str, str], tuple[str, str, str, str, str]] = {
    ("alcohol", "acitretin"): (
        "major",
        "CONTRAINDICADO: Alcohol + Acitretina prolonga la teratogenicidad durante años (formación de etretinato)",
        "Beber alcohol mientras tomas acitretina (o hasta 2 meses después) transforma el medicamento en etretinato, una sustancia que permanece años en el cuerpo y causa malformaciones graves en el embarazo, además de dañar el hígado.",
        "Transesterificación in vivo de acitretina a etretinato (t½ ~120 días vs ~49 h) mediada por etanol (FDA SPL / AEMPS CIMA contraindicación absoluta en mujeres en edad fértil) + hepatotoxicidad aditiva.",
        "Evita por completo cualquier bebida alcohólica durante todo el tratamiento con acitretina y durante al menos 2 meses después de suspenderla.",
    ),
    ("alcohol", "tinidazole"): (
        "major",
        "EFECTO DISULFIRAM: Alcohol + Tinidazol provoca vómitos intensos, rubor y palpitaciones",
        "Mezclar alcohol con tinidazol (durante el tratamiento o en los 3 días posteriores) puede desencadenar náuseas severas, vómitos, rubor facial, dolor abdominal y taquicardia.",
        "Reacción tipo disulfiram documentada en fichas técnicas FDA/AEMPS (evitar etanol y jarabes con alcohol durante la terapia y ≥72 h post-dosis).",
        "Mantén cero consumo de alcohol durante la toma de tinidazol y durante al menos 72 horas después de la última dosis.",
    ),
    ("alcohol", "methadone"): (
        "major",
        "RIESGO VITAL: Alcohol + Metadona multiplica el riesgo de depresión respiratoria y sobredosis",
        "El alcohol y la metadona deprimen la respiración y el estado de alerta de forma aditiva y peligrosa, aumentando el riesgo de coma o sobredosis mortal.",
        "Sinergia depresora del SNC/centro respiratorio + alteración del metabolismo CYP de metadona (FDA Boxed Warning).",
        "Evita completamente el alcohol mientras estés en tratamiento con metadona y comenta en consulta el acceso a naloxona de rescate.",
    ),
    ("alcohol", "midazolam"): (
        "major",
        "RIESGO ALTO: Alcohol + Midazolam causa sedación profunda y depresión respiratoria",
        "Combinar alcohol con midazolam potencia de manera brusca la somnolencia, amnesia, caídas y lentitud respiratoria.",
        "Sinergia GABA-A con riesgo de apnea e hipoxia.",
        "No consumas alcohol antes ni durante al menos 24 horas después de recibir midazolam.",
    ),
    ("alcohol", "phenobarbital"): (
        "major",
        "RIESGO VITAL: Alcohol + Fenobarbital potencia depresión respiratoria y descontrola crisis",
        "El alcohol multiplica la sedación del fenobarbital, puede frenar peligrosamente la respiración y además precipita crisis epilépticas por rebote.",
        "Sinergia depresora GABA-A severa + alteración del umbral convulsivo.",
        "Evita completamente el alcohol mientras tomes fenobarbital.",
    ),
    ("smoking", "theophylline"): (
        "major",
        "Tabaco combustible + Teofilina: fumar acelera su eliminación y dejar de fumar puede intoxicar",
        "El humo del tabaco hace que tu cuerpo elimine la teofilina mucho más rápido (perdiendo efecto), y si dejas de fumar bruscamente sus niveles pueden subir hasta niveles tóxicos en 1–2 semanas.",
        "Hidrocarburos aromáticos policíclicos inducen fuertemente CYP1A2 (↑ aclaramiento de teofilina 50–100 %); al cesar tabaquismo ocurre desinducción abrupta con riesgo de arritmias/convulsiones.",
        "Avisa siempre a tu médico si cambias tu consumo de tabaco o planeas dejar de fumar para ajustar a tiempo la dosis y controlar niveles de teofilina.",
    ),
    ("grapefruit", "nimodipine"): (
        "major",
        "Pomelo / Toronja + Nimodipino: eleva fuertemente el fármaco con riesgo de hipotensión severa",
        "El jugo de pomelo bloquea la enzima intestinal que regula nimodipino, duplicando su concentración y favoreciendo mareos fuertes o bajada brusca de presión.",
        "Inhibición irreversible de CYP3A4 intestinal que eleva Cmax/AUC de nimodipino (contraindicado en ficha técnica AEMPS/FDA).",
        "Evita el pomelo/toronja y su jugo durante todo el tratamiento con nimodipino.",
    ),
    ("grapefruit", "olaparib"): (
        "major",
        "Pomelo / Naranja amarga + Olaparib: aumenta exposición y toxicidad hematológica",
        "El pomelo y la naranja amarga (Sevilla) frenan la eliminación de olaparib, pudiendo aumentar anemia, náuseas y efectos adversos.",
        "Inhibición CYP3A4 intestinal (FDA/EMA Lynparza SmPC indica evitar pomelo y naranjas de Sevilla).",
        "Evita pomelo, jugo de pomelo y mermelada/jugo de naranja amarga mientras tomes olaparib.",
    ),
    ("grapefruit", "upadacitinib"): (
        "moderate",
        "Pomelo / Toronja + Upadacitinib: eleva los niveles del fármaco (CYP3A4)",
        "El pomelo puede aumentar la concentración de upadacitinib en sangre y elevar el riesgo de efectos adversos.",
        "Inhibición CYP3A4 intestinal (EMA/FDA Rinvoq SmPC aconseja evitar alimentos/bebidas con pomelo).",
        "Evita el consumo de pomelo o su jugo durante el tratamiento con upadacitinib.",
    ),
    ("grapefruit", "midazolam"): (
        "major",
        "Pomelo / Toronja + Midazolam oral: sedación excesiva y prolongada",
        "El jugo de pomelo aumenta marcadamente la absorción de midazolam oral, provocando somnolencia intensa y prolongada.",
        "Inhibición CYP3A4 intestinal sobre sustrato sensible (↑ AUC >50–100 %).",
        "Evita pomelo/toronja si vas a recibir midazolam por vía oral.",
    ),
    ("energy_drinks_caffeine", "theophylline"): (
        "major",
        "Alta cafeína / energizantes + Teofilina: riesgo de taquicardia, temblor y toxicidad",
        "La cafeína pertenece a la misma familia que la teofilina y compite por la misma enzima (CYP1A2), disparando palpitaciones, insomnio, náuseas y nerviosismo intenso.",
        "Sinergia farmacodinámica metilxantínica + competencia CYP1A2 sobre fármaco NTI.",
        "Evita bebidas energéticas, pre-entrenos y exceso de café mientras tomes teofilina.",
    ),
}


# ---------------------------------------------------------------------------
# 5. Transversal Metadata, NTI Notes & Pillbox Schedule Sets for ALL 54 New INNs
# ---------------------------------------------------------------------------
EXTRA_NTI_NOTES_V290: dict[str, str] = {
    "theophylline": "Fármaco de margen terapéutico estrecho (NTI · rango típico 5–15 mcg/mL): pequeños cambios por ciprofloxacino, fluvoxamina, claritromicina o dejar de fumar pueden provocar arritmias o convulsiones.",
    "vancomycin": "Antibiótico de margen estrecho por vía IV (NTI): requiere control de niveles plasmáticos (AUC/valle) y creatinina para prevenir daño renal y auditivo.",
    "phenobarbital": "Antiepiléptico de margen estrecho (NTI) y pan-inductor enzimático: nunca suspender bruscamente ni cambiar dosis sin niveles/neurología.",
    "methadone": "Opioide de vida media larga y margen estrecho (NTI): riesgo de acumulación, prolongación QT y depresión respiratoria si se cambia dosis o se añade otro fármaco CYP/sedante.",
    "hydroxyurea": "Citotóxico de margen estrecho (NTI): requiere hemograma periódico y ajuste renal estricto.",
}

EXTRA_SCHEDULE_SETS_V290: dict[str, set[str]] = {
    "weekly": {"risedronate", "cabergoline", "adalimumab"},
    "q12h": {
        "linezolid", "vancomycin", "oseltamivir", "theophylline", "nitazoxanide",
        "lacosamide", "olaparib", "probenecid", "clonidine", "ursodeoxycholic acid",
        "brimonidine", "acetazolamide",
    },
    "q8h": {
        "tranexamic acid", "meropenem", "captopril", "hydralazine", "indomethacin",
        "propylthiouracil", "sevelamer", "orlistat", "pramipexole", "cholestyramine",
    },
    "q6h": {"nystatin", "nimodipine", "misoprostol"},
    "antibiotic": {"linezolid", "meropenem", "ceftriaxone", "vancomycin"},
    "antiviral": {"oseltamivir"},
    "nsaid": {"indomethacin"},
    "pregnancy_teratogen": {
        "misoprostol", "acitretin", "lenalidomide", "captopril", "phenobarbital",
        "letrozole", "hydroxyurea", "cyclophosphamide", "olaparib", "upadacitinib",
        "zoledronic acid", "risedronate", "indomethacin",
    },
    "lactation_contra": {
        "acitretin", "lenalidomide", "cyclophosphamide", "hydroxyurea", "olaparib",
        "upadacitinib", "letrozole", "tinidazole",
    },
    "severe_ckd_contra": {
        "tranexamic acid", "fondaparinux", "zoledronic acid", "risedronate",
        "amiloride", "indomethacin", "acetazolamide", "desmopressin",
    },
    "geriatric_hold": {"indomethacin", "biperiden", "clonidine", "midazolam"},
    "pediatric_u6_contra": {"oxymetazoline", "brimonidine"},
    "gi_chelation_agents": {"cholestyramine", "sevelamer", "sodium zirconium cyclosilicate"},
    "gi_chelation_targets": {"ursodeoxycholic acid"},
}


def build_extra_transversal_meta_v290(DrugTransversalMeta: type, DrugScheduleSpec: type) -> dict[str, object]:
    raw: dict[str, tuple] = {
        # inn: (role_es, indications, disc_class, disc_note, slot, food, sep_h, no_crush, swallow_note, consistent)
        "tranexamic acid": ("Hemostático antifibrinolítico para controlar sangrado activo", ("bleeding_control",), "complete_full_course", "Tomar solo durante los días indicados de sangrado (habitualmente 3–5 días); evaluar de inmediato si aparecen síntomas visuales o trombóticos.", "with_breakfast", "either", 0, False, "Pauta habitual c/8 h (ajustar a c/12 h en ERC moderada); las ampollas son solo IV (nunca intratecales).", True),
        "linezolid": ("Antibiótico para infecciones bacterianas resistentes (IMAO reversible)", ("infection_acute",), "complete_full_course", "Completar los días indicados sin superar 28 días; avisar ante fiebre/rigidez o cambios visuales.", "with_breakfast", "either", 0, False, "Pauta cada 12 horas; evitar alimentos muy ricos en tiramina y fármacos serotoninérgicos.", True),
        "meropenem": ("Antibiótico carbapenémico intravenoso hospitalario", ("infection_acute",), "complete_full_course", "Administración intravenosa bajo supervisión médica; contraindicado con ácido valproico.", "with_breakfast", "either", 0, False, "Infusión IV pautada cada 8 h (ajustada en ERC).", True),
        "ceftriaxone": ("Antibiótico cefalosporina inyectable (IM/IV)", ("infection_acute",), "complete_full_course", "Completar las dosis indicadas; en uso ambulatorio IM respetar el horario diario.", "with_breakfast", "either", 0, False, "Administración IM/IV 1 vez al día (o dosis única en ITS); nunca mezclar con calcio IV en neonatos.", True),
        "vancomycin": ("Antibiótico para infecciones graves (IV) o colitis por C. difficile (oral)", ("infection_acute",), "complete_full_course", "Completar el curso indicado; la vía IV exige control de niveles y función renal.", "with_breakfast", "either", 0, False, "Confirmar vía: oral (solo colitis C. difficile) vs infusión IV lenta ≥60 min.", True),
        "oseltamivir": ("Antiviral frente a influenza (curso corto de 5 días)", ("infection_acute",), "complete_full_course", "Completar los 5 días de tratamiento aunque la fiebre baje antes.", "with_breakfast", "with_food_preferred", 0, False, "Tomar CON comida reduce notablemente las náuseas (pauta c/12 h).", True),
        "theophylline": ("Broncodilatador crónico de margen estrecho (NTI)", ("asthma_copd",), "never_stop_abruptly", "No suspender ni cambiar dosis por cuenta propia; avisar ante náuseas/vómitos o cambios en tabaquismo.", "with_breakfast", "either", 0, True, "Tragar los comprimidos retard enteros sin partir ni masticar (pauta c/12 h).", True),
        "epinephrine": ("Autoinyector de rescate vital ante reacción alérgica grave (anafilaxia)", ("allergy",), "symptom_driven_prn", "Llevar siempre consigo; usar de inmediato ante anafilaxia y llamar a emergencias.", "prn_as_needed", "either", 0, False, "Inyección intramuscular en la cara lateral del muslo (0,3 mg adulto / 0,15 mg pediátrico).", False),
        "oxymetazoline": ("Spray descongestionante nasal de uso muy corto (máx. 3–5 días)", ("allergy",), "symptom_driven_prn", "No usar más de 3–5 días seguidos para evitar efecto rebote; mantener lejos de niños <6 años.", "prn_as_needed", "either", 0, False, "1–2 pulverizaciones por fosa nasal cada 12 h máximo por 3–5 días.", False),
        "mebendazole": ("Antiparasitario oral de curso corto (1 a 3 días)", ("infection_acute",), "complete_full_course", "Completar el esquema corto indicado; jamás combinar con metronidazol.", "with_breakfast", "with_food_preferred", 0, False, "Puede masticarse o tomarse con agua (confirmar frasco 100 mg/5 mL en pediatría).", False),
        "nitazoxanide": ("Antiparasitario oral de 3 días (tomar siempre con comida)", ("infection_acute",), "complete_full_course", "Completar los 3 días de tratamiento; la orina amarilla brillante es normal.", "with_breakfast", "with_food_required", 0, False, "Tomar SIEMPRE con alimentos cada 12 horas × 3 días; frasco pediátrico 100 mg/5 mL.", True),
        "tinidazole": ("Antiparasitario/antibacteriano nitroimidazol (cero alcohol 72 h)", ("infection_acute",), "complete_full_course", "Completar la toma única o los días indicados sin consumir alcohol hasta 72 h después.", "single_dose", "with_food_required", 0, False, "Tomar con comida; cero alcohol durante el tratamiento y 3 días después.", False),
        "captopril": ("Controla presión arterial y protege el corazón/riñón (IECA)", ("hypertension", "heart_failure"), "never_stop_abruptly", "No suspender de golpe (riesgo de rebote de presión); avisar ante embarazo o hinchazón de labios.", "before_breakfast", "before_meal_30_60m", 0, False, "Tomar preferentemente 1 hora antes de las comidas (c/8–12 h).", True),
        "clonidine": ("Controla presión arterial por acción central (NUNCA suspender de golpe)", ("hypertension",), "never_stop_abruptly", "VITAL: jamás suspender bruscamente por riesgo de crisis hipertensiva de rebote (peor junto a betabloqueadores).", "with_breakfast", "either", 0, False, "Verificar siempre dosis en mg vs mcg (0,15 mg = 150 mcg); pauta c/12 h.", True),
        "cholestyramine": ("Atrapador de ácidos biliares (separa ≥4–6 h de otros fármacos críticos)", ("dyslipidemia",), "md_guided_pause_possible", "Mantener constancia; nunca tomar el polvo seco sin disolver.", "before_breakfast", "before_meal_30_60m", 4, False, "Disolver el sobre en abundante agua/jugo; tomar otros medicamentos ≥1–2 h ANTES o ≥4–6 h DESPUÉS.", True),
        "hydralazine": ("Vasodilatador arterial para presión arterial o insuficiencia cardíaca", ("hypertension", "heart_failure"), "never_stop_abruptly", "Mantener constancia en las tomas diarias; consultar ante dolor articular o fiebre persistente.", "with_breakfast", "with_food_preferred", 0, False, "Tomar con comida de manera constante (usualmente c/8 h).", True),
        "amiloride": ("Diurético ahorrador de potasio (tomar por la mañana)", ("hypertension", "heart_failure"), "never_stop_abruptly", "Tomar siempre por la mañana y vigilar niveles de potasio con IECA/ARA-II.", "with_breakfast", "with_food_preferred", 0, False, "Tomar con el desayuno para evitar diuresis nocturna.", True),
        "indomethacin": ("Antiinflamatorio AINE potente de uso corto", ("pain_inflammation",), "symptom_driven_prn", "Usar la dosis mínima efectiva por el menor tiempo posible; evitar en ≥65 años o ERC.", "with_breakfast", "with_food_required", 0, False, "Tomar SIEMPRE con comida o leche; pauta habitual c/8–12 h.", False),
        "misoprostol": ("Prostaglandina E1 (uso obstétrico específico o gastroprotector de AINEs)", (), "md_guided_pause_possible", "Seguir estrictamente la indicación y dosis médica; contraindicado como gastroprotector en embarazo.", "with_breakfast", "with_food_required", 0, False, "En gastroprotección tomar con comidas y al acostarse; evitar antiácidos con magnesio.", True),
        "propylthiouracil": ("Controla exceso de hormona tiroidea (preferente en 1.er trimestre de embarazo)", (), "never_stop_abruptly", "No suspender sin endocrinología; acudir urgente ante fiebre/dolor de garganta o piel amarilla.", "with_breakfast", "either", 0, False, "Pauta habitual repartida cada 8 horas a horarios constantes.", True),
        "desmopressin": ("Regula retención de agua (diabetes insípida, enuresis o nocturia)", (), "never_stop_abruptly", "Respetar restricción de líquidos nocturnos en enuresis/nocturia para prevenir hiponatremia grave.", "bedtime", "either", 0, False, "En nocturia/enuresis tomar al acostarse y restringir líquidos desde 1 h antes hasta 8 h después.", True),
        "ulipristal": ("Anticoncepción de emergencia en toma única (hasta 120 h)", (), "complete_full_course", "Toma única cuanto antes; esperar 5 días completos antes de iniciar/reanudar anticoncepción hormonal.", "single_dose", "either", 0, False, "1 comprimido (30 mg) dosis única; si hay vómito en <3 h consultar para repetir dosis.", False),
        "methadone": ("Analgésico opioide / terapia de mantenimiento de vida media larga (NTI)", ("pain_inflammation",), "never_stop_abruptly", "VITAL: jamás ajustar dosis por cuenta propia ni mezclar con alcohol o benzodiacepinas; no suspender de golpe.", "with_breakfast", "either", 0, False, "Tomar exactamente a la hora pautada cada día; vigilar ECG (QTc).", True),
        "phenobarbital": ("Antiepiléptico de mantenimiento diario (NTI · pan-inductor enzimático)", (), "never_stop_abruptly", "VITAL: nunca suspender bruscamente por riesgo de estatus epiléptico.", "bedtime", "either", 0, False, "Suele administrarse por la noche por sedación; avisar en toda consulta por múltiples interacciones.", True),
        "rasagiline": ("Tratamiento diario para Parkinson (inhibidor MAO-B)", (), "never_stop_abruptly", "No suspender de golpe; evitar tramadol, dextrometorfano y descongestivos.", "with_breakfast", "either", 0, False, "1 comprimido (1 mg) al día con o sin comida (tope 0,5 mg/día con ciprofloxacino/fluvoxamina).", True),
        "midazolam": ("Benzodiacepina de acción rápida (rescate crisis / sedación puntual)", (), "symptom_driven_prn", "Uso puntual prescrito; jamás combinar con alcohol, opioides o inhibidores fuertes CYP3A4.", "prn_as_needed", "either", 0, False, "En rescate bucal (Buccolam) aplicar lentamente entre encía y mejilla.", False),
        "biperiden": ("Alivia rigidez y temblor por Parkinson o fármacos (ACB 3)", (), "never_stop_abruptly", "No suspender bruscamente; reevaluar necesidad periódicamente en ≥65 años.", "with_breakfast", "with_food_preferred", 0, True, "Tragar enteros los comprimidos retard; tomar con comida reduce molestia digestiva.", True),
        "lacosamide": ("Antiepiléptico de mantenimiento diario (cada 12 h)", (), "never_stop_abruptly", "NUNCA suspender de golpe (riesgo de recaída de convulsiones).", "with_breakfast", "either", 0, False, "Pauta cada 12 horas con o sin comidas; en jarabe confirmar 10 mg/mL.", True),
        "pramipexole": ("Agonista dopaminérgico para Parkinson o piernas inquietas", (), "never_stop_abruptly", "Nunca suspender bruscamente (riesgo de síndrome de abstinencia dopaminérgica); vigilar somnolencia súbita.", "with_breakfast", "with_food_preferred", 0, True, "Comprimidos LP se tragan enteros 1×/día; en piernas inquietas tomar 2–3 h antes de dormir.", True),
        "cabergoline": ("Controla prolactina elevada (PAUTA SEMANAL, 1–2×/semana)", (), "md_guided_pause_possible", "No suspender sin endocrinología; confirmar siempre que la toma sea semanal y no diaria.", "weekly_fixed", "with_food_required", 0, False, "Tomar SOLO los días de la semana indicados (1–2×/sem) junto con la cena para reducir náuseas/mareo.", True),
        "methylergometrine": ("Uterotónico posparto de curso muy breve", (), "complete_full_course", "Usar solo los días indicados tras el parto; evitar con antibióticos macrólidos/azoles o HTA.", "with_breakfast", "either", 0, False, "Pauta corta (habitualmente c/8 h × 2–5 días) solo tras el parto.", True),
        "cinacalcet": ("Controla PTH elevada en ERC (tomar CON comida · inhibidor fuerte CYP2D6)", (), "never_stop_abruptly", "Mantener controles periódicos de calcio y PTH; avisar ante hormigueos o calambres.", "with_dinner", "with_food_required", 0, True, "Tragar entero SIEMPRE con comida o justo después; nunca partir ni triturar.", True),
        "sodium zirconium cyclosilicate": ("Elimina exceso de potasio en sangre (sobre oral en agua)", (), "never_stop_abruptly", "Mantener controles de potasio sérico; separar ≥2 h de fármacos pH-dependientes.", "with_breakfast", "either", 2, False, "Mezclar el sobre en agua y beber todo; separar ≥2 h de ketoconazol, atazanavir, dasatinib o dabigatrán.", True),
        "sevelamer": ("Atrapa fósforo de las comidas en ERC (tomar JUNTO a cada comida)", (), "never_stop_abruptly", "Tomar siempre con comidas; separar de ciprofloxacino, levotiroxina y micofenolato.", "with_breakfast", "with_food_required", 3, True, "Tragar comprimidos enteros con agua JUNTO a las comidas; separar ≥2–4 h de otros fármacos críticos.", True),
        "fondaparinux": ("Anticoagulante inyectable subcutáneo diario (prevención/tratamiento trombos)", ("anticoagulation",), "never_stop_abruptly", "No omitir dosis sin indicación médica; avisar de inmediato ante cualquier sangrado importante.", "with_breakfast", "either", 0, False, "Inyección subcutánea profunda en abdomen 1 vez al día a la misma hora (contraindicado si CrCl <30).", True),
        "glucagon": ("Rescate de emergencia ante hipoglucemia grave (inconsciencia)", ("diabetes",), "symptom_driven_prn", "Uso de rescate urgente; tras aplicarlo llamar a emergencias y dar carbohidratos al despertar.", "prn_as_needed", "either", 0, False, "Spray nasal 3 mg (Baqsimi) o inyección IM/SC 1 mg en muslo/brazo; colocar de costado.", False),
        "acetazolamide": ("Reduce presión ocular / intracraneal o previene mal de altura", (), "md_guided_pause_possible", "Beber agua suficiente; jamás combinar con aspirina en dosis altas.", "with_breakfast", "with_food_preferred", 0, False, "Pauta habitual c/8–12 h con comida; vigilar potasio y acidosis.", True),
        "brimonidine": ("Colirio para reducir presión intraocular (glaucoma)", (), "never_stop_abruptly", "Aplicar a diario sin saltos; presionar el lagrimal 1–2 min tras cada gota.", "with_breakfast", "either", 0, False, "1 gota cada 8–12 h; separar ≥5–10 min de otros colirios; contraindicado en <2 años.", True),
        "acitretin": ("Retinoide oral para psoriasis severa (teratógeno 3 años · cero alcohol)", (), "md_guided_pause_possible", "Bajo seguimiento dermatológico estricto; prohibido embarazo 3 años y cero alcohol.", "with_breakfast", "with_food_required", 0, True, "Tragar cápsula entera CON una comida o leche; evitar vitamina A extra y tetraciclinas.", True),
        "nystatin": ("Antifúngico local para candidiasis oral (enjuagar y tragar)", ("infection_acute",), "complete_full_course", "Continuar al menos 48 h después de desaparecer las placas blancas en boca.", "with_breakfast", "either", 0, False, "Agitar bien (100.000 UI/mL), retener en la boca antes de tragar y no comer durante 30 min.", True),
        "nimodipine": ("Protección vascular cerebral (pauta estricta · sin pomelo)", (), "never_stop_abruptly", "Cumplir los intervalos horarios exactos; jamás inyectar contenido de cápsula por vena.", "before_breakfast", "before_meal_30_60m", 0, True, "Tomar 1 h antes o 2 h después de comidas, SIN jugo de pomelo; tragar entero.", True),
        "orlistat": ("Reduce absorción de grasas de las comidas (separa fármacos crónicos)", (), "md_guided_pause_possible", "Omitir dosis si la comida no contiene grasa; separar fármacos liposolubles críticos.", "with_breakfast", "with_food_required", 4, False, "Tomar con cada comida principal con grasa; separar levotiroxina ≥4 h, ciclosporina ≥3 h y vitaminas ≥2 h.", False),
        "aprepitant": ("Previene náuseas y vómitos en quimioterapia (pauta de 3 días)", (), "complete_full_course", "Respetar los 3 días exactos (125 → 80 → 80 mg) y el ajuste del 50 % de dexametasona.", "with_breakfast", "either", 0, True, "Tragar cápsulas enteras; día 1 una hora antes de quimioterapia, días 2 y 3 por la mañana.", True),
        "ursodeoxycholic acid": ("Protege las vías biliares y disuelve cálculos de colesterol", (), "never_stop_abruptly", "Mantener tratamiento prolongado según controles hepáticos o ecográficos.", "with_dinner", "with_food_required", 3, False, "Tomar CON comida (o dosis principal en la cena); separar ≥2–4 h de colestiramina y antiácidos.", True),
        "zoledronic acid": ("Fortalece hueso / protege frente a eventos óseos (infusión IV periódica)", (), "md_guided_pause_possible", "Confirmar marca y frecuencia (anual en osteoporosis vs c/3–4 sem en oncología) y calcio/vitamina D previos.", "single_dose", "either", 0, False, "Infusión IV ≥15 min con hidratación previa; contraindicado si CrCl <35 mL/min.", False),
        "risedronate": ("Fortalece el hueso y previene fracturas (SOLO semanal o mensual)", (), "md_guided_pause_possible", "Respetar día fijo semanal/mensual; nunca tomar a diario.", "weekly_fixed", "empty_stomach", 2, True, "Al despertar en AYUNAS con vaso lleno de agua sola, erguido ≥30 min sin comer ni tomar calcio/hierro.", True),
        "probenecid": ("Ayuda al riñón a eliminar ácido úrico en gota crónica", (), "never_stop_abruptly", "Beber ≥2 L agua/día; evitar aspirina y no combinar con ketorolaco o metotrexato.", "with_breakfast", "with_food_preferred", 0, False, "Tomar con comida cada 12 horas y abundante agua.", True),
        "letrozole": ("Terapia hormonal diaria para cáncer de mama sensible a hormonas", (), "never_stop_abruptly", "Mantener adherencia diaria continua según oncología; no combinar con tamoxifeno.", "with_breakfast", "either", 0, False, "1 comprimido (2,5 mg) al día a la misma hora, con o sin comidas.", True),
        "hydroxyurea": ("Controla células sanguíneas / crisis en drepanocitosis (NTI)", (), "never_stop_abruptly", "Nunca suspender sin hematología; acudir urgente ante fiebre o sangrado.", "with_breakfast", "either", 0, True, "Tragar cápsulas enteras sin abrir y lavar manos tras manipularlas; beber abundante líquido.", True),
        "cyclophosphamide": ("Inmunosupresor / quimioterapia oral (tomar de MAÑANA con abundante agua)", (), "never_stop_abruptly", "Seguir estrictamente pauta de especialidad; avisar HOY ante sangre en orina o fiebre.", "with_breakfast", "either", 0, True, "Tomar siempre por la MAÑANA con abundante agua y orinar con frecuencia durante el día.", True),
        "lenalidomide": ("Inmunomodulador hematológico en ciclos (usualmente 21 d toma + 7 d descanso)", (), "never_stop_abruptly", "Respetar días de descanso del ciclo y tromboprofilaxis asociada; nunca abrir cápsulas.", "with_breakfast", "either", 0, True, "Tragar cápsula entera con agua a la misma hora cada día (no abrir ni masticar).", True),
        "olaparib": ("Terapia oncológica dirigida inhibidor PARP (c/12 h · sin pomelo)", (), "never_stop_abruptly", "No sustituir comprimidos por cápsulas sin oncología; avisar ante tos/ahogo nuevos.", "with_breakfast", "either", 0, True, "Tragar comprimidos enteros cada 12 horas (con o sin comida); evitar pomelo y naranja amarga.", True),
        "upadacitinib": ("Inmunomodulador JAK1 diario para enfermedad inflamatoria/autoinmune", (), "never_stop_abruptly", "No combinar con biológicos ni vacunas vivas; avisar ante fiebre, herpes zóster o hinchazón de pierna.", "with_breakfast", "either", 0, True, "Tragar entero 1 vez al día (liberación prolongada — no partir); evitar pomelo.", True),
        "adalimumab": ("Biológico subcutáneo anti-TNFα (PAUTA QUINCENAL cada 14 días)", (), "never_stop_abruptly", "Aplicar cada 14 días según calendario; pausar y consultar si aparece fiebre o infección activa.", "weekly_fixed", "either", 0, False, "Inyección subcutánea cada 14 días (conservar en frío 2–8 °C; nunca aplicar a diario).", True),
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
