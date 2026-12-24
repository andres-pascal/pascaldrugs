"""Curated Spanish/LATAM/Spain <-> English INN pharmacologic catalog with FDC combo expansion and country-scoped brands."""

from dataclasses import dataclass
import re
import unicodedata


@dataclass(frozen=True)
class DrugEntry:
    inn_en: str
    inn_es: str
    rxcui: str | None
    atc_code: str
    therapeutic_class_es: str
    aliases: tuple[str, ...]
    red_flag_symptoms_es: tuple[str, ...]
    common_effects_es: tuple[str, ...]
    practical_tips_es: tuple[str, ...] = ()
    product_category: str = "medication"  # "medication" | "supplement"
    supplement_subtype: str | None = None  # "vitamin" | "mineral" | "herbal" | "nutraceutical"
    secondary_atc_codes: tuple[str, ...] = ()
    available_routes: tuple[str, ...] = ()


@dataclass(frozen=True)
class ComboProduct:
    brand_display: str
    aliases: tuple[str, ...]
    ingredients_en: tuple[str, ...]
    note_es: str


DRUG_CATALOG: list[DrugEntry] = [
    # --- H. pylori & Gastrointestinal ---
    DrugEntry(
        inn_en="omeprazole",
        inn_es="Omeprazol",
        rxcui="7646",
        atc_code="A02BC01",
        therapeutic_class_es="Inhibidor de la bomba de protones (IBP)",
        aliases=("omeprazol", "omeprazole", "losec", "prilosec", "zoltum", "ulcozol", "genoprazol"),
        red_flag_symptoms_es=("diarrea acuosa persistente con fiebre o dolor abdominal intenso (descartar C. difficile)",),
        common_effects_es=("dolor de cabeza", "molestia abdominal leve", "diarrea o estreñimiento"),
        practical_tips_es=("Tomar 30–60 minutos antes del desayuno (o antes de la cena si es dos veces al día) para mejor efecto.",),
    ),
    DrugEntry(
        inn_en="esomeprazole",
        inn_es="Esomeprazol",
        rxcui="283742",
        atc_code="A02BC05",
        therapeutic_class_es="Inhibidor de la bomba de protones (IBP)",
        aliases=("esomeprazol", "esomeprazole", "nexium", "esoz", "eso-z", "axiago"),
        red_flag_symptoms_es=("diarrea acuosa intensa y persistente durante o después del tratamiento",),
        common_effects_es=("dolor de cabeza", "náuseas leves", "diarrea o estreñimiento"),
        practical_tips_es=("Tomar 30–60 minutos antes de las comidas; tragar entero sin triturar los gránulos.",),
    ),
    DrugEntry(
        inn_en="lansoprazole",
        inn_es="Lansoprazol",
        rxcui="17128",
        atc_code="A02BC03",
        therapeutic_class_es="Inhibidor de la bomba de protones (IBP)",
        aliases=("lansoprazol", "lansoprazole", "ogastro", "prevacid", "lanzopral", "opiren"),
        red_flag_symptoms_es=("diarrea acuosa persistente con fiebre",),
        common_effects_es=("diarrea leve", "dolor abdominal", "dolor de cabeza"),
        practical_tips_es=("Tomar antes de comer (idealmente 30 minutos antes del desayuno).",),
    ),
    DrugEntry(
        inn_en="pantoprazole",
        inn_es="Pantoprazol",
        rxcui="40790",
        atc_code="A02BC02",
        therapeutic_class_es="Inhibidor de la bomba de protones (IBP)",
        aliases=("pantoprazol", "pantoprazole", "pantecta", "tecta", "zurcal", "protonix"),
        red_flag_symptoms_es=("diarrea acuosa severa persistente",),
        common_effects_es=("dolor de cabeza", "diarrea leve", "náuseas"),
        practical_tips_es=("Tragar el comprimido entero (tiene cubierta entérica); suele ser preferido cuando se toma clopidogrel.",),
    ),
    DrugEntry(
        inn_en="rabeprazole",
        inn_es="Rabeprazol",
        rxcui="114979",
        atc_code="A02BC04",
        therapeutic_class_es="Inhibidor de la bomba de protones (IBP)",
        aliases=("rabeprazol", "rabeprazole", "pariet", "aciphex"),
        red_flag_symptoms_es=("diarrea acuosa severa persistente",),
        common_effects_es=("dolor de cabeza", "diarrea leve", "dolor abdominal"),
        practical_tips_es=("Tragar entero; depende menos de la enzima CYP2C19 que omeprazol o lansoprazol.",),
    ),
    DrugEntry(
        inn_en="famotidine",
        inn_es="Famotidina",
        rxcui="4278",
        atc_code="A02BA03",
        therapeutic_class_es="Antagonista H2 (protector gástrico sin inhibición CYP2C19)",
        aliases=("famotidina", "famotidine", "pepcid", "gastroloc", "ulcetrax"),
        red_flag_symptoms_es=("confusión inusual en adultos mayores con insuficiencia renal",),
        common_effects_es=("dolor de cabeza leve", "estreñimiento o diarrea leve"),
        practical_tips_es=("Alternativa frecuente en consultorios públicos cuando se necesita evitar omeprazol junto a clopidogrel.",),
    ),
    DrugEntry(
        inn_en="clarithromycin",
        inn_es="Claritromicina",
        rxcui="21212",
        atc_code="J01FA09",
        therapeutic_class_es="Antibiótico macrólido",
        aliases=("claritromicina", "clarithromycin", "klaricid", "klacid", "biaxin", "bremon", "pre-clar"),
        red_flag_symptoms_es=(
            "palpitaciones rápidas/irregulares o mareo súbito con sensación de desmayo (vigilar ritmo cardíaco)",
            "diarrea acuosa severa persistente o con sangre",
            "coloración amarillenta en piel u ojos u orina oscura",
        ),
        common_effects_es=("sabor metálico o amargo en la boca", "náuseas o malestar digestivo", "diarrea leve"),
        practical_tips_es=("Completar todos los días indicados y avisar siempre si tomas estatinas, anticoagulantes o antihipertensivos.",),
    ),
    DrugEntry(
        inn_en="amoxicillin",
        inn_es="Amoxicilina",
        rxcui="723",
        atc_code="J01CA04",
        therapeutic_class_es="Antibiótico betalactámico (penicilina)",
        aliases=("amoxicilina", "amoxicillin", "amoxil", "amoval", "clamoxyl"),
        red_flag_symptoms_es=(
            "sarpullido generalizado, ronchas, hinchazón de labios/párpados o dificultad para respirar (alergia)",
            "diarrea acuosa intensa persistente",
        ),
        common_effects_es=("malestar estomacal o diarrea leve", "candidiasis oral o vaginal"),
        practical_tips_es=("Puede tomarse con o sin alimentos; respetar intervalos regulares para mantener el efecto antibiótico.",),
    ),
    DrugEntry(
        inn_en="clavulanic acid",
        inn_es="Ácido clavulánico",
        rxcui="48203",
        atc_code="J01CR02",
        therapeutic_class_es="Inhibidor de betalactamasas (coadyuvante antibiótico)",
        aliases=("acido clavulanico", "ácido clavulánico", "clavulanato", "clavulanate", "clavulanic acid"),
        red_flag_symptoms_es=("piel u ojos amarillos u orina oscura (raro: colestasis hepática, incluso semanas después)",),
        common_effects_es=("diarrea o malestar gástrico (más frecuente que con amoxicilina sola)",),
        practical_tips_es=("Tomar al inicio de una comida reduce las molestias estomacales y la diarrea.",),
    ),
    DrugEntry(
        inn_en="metronidazole",
        inn_es="Metronidazol",
        rxcui="6922",
        atc_code="J01XD01",
        therapeutic_class_es="Antibiótico nitroimidazol / antiparasitario",
        aliases=("metronidazol", "metronidazole", "flagyl", "metrozin", "rozex"),
        red_flag_symptoms_es=(
            "hormigueo, adormecimiento en manos/pies o inestabilidad al caminar (neuropatía en usos prolongados)",
            "enrojecimiento intenso, vómitos y palpitaciones si se consume alcohol",
        ),
        common_effects_es=("sabor metálico", "náuseas o pérdida de apetito", "orina ligeramente más oscura (inofensivo)"),
        practical_tips_es=("Evitar completamente el alcohol durante el tratamiento y hasta 48–72 horas después de la última dosis.",),
    ),
    DrugEntry(
        inn_en="tetracycline",
        inn_es="Tetraciclina",
        rxcui="10395",
        atc_code="J01AA07",
        therapeutic_class_es="Antibiótico tetraciclina",
        aliases=("tetraciclina", "tetracycline", "tetrex"),
        red_flag_symptoms_es=("dolor intenso al tragar o dolor retroesternal (irritación esofágica)", "erupción severa por exposición solar"),
        common_effects_es=("náuseas o malestar gástrico", "mayor sensibilidad al sol (fotosensibilidad)"),
        practical_tips_es=(
            "Tomar con un vaso lleno de agua y no recostarse durante al menos 30 minutos.",
            "Separar al menos 2 horas de lácteos, calcio, hierro, magnesio, zinc o antiácidos.",
        ),
    ),
    DrugEntry(
        inn_en="doxycycline",
        inn_es="Doxiciclina",
        rxcui="3640",
        atc_code="J01AA02",
        therapeutic_class_es="Antibiótico tetraciclina",
        aliases=("doxiciclina", "doxycycline", "vibramicina", "doxitab", "proderma"),
        red_flag_symptoms_es=("ardor o dolor intenso al tragar (esofagitis)", "quemadura solar rápida"),
        common_effects_es=("náuseas", "sensibilidad al sol", "diarrea leve"),
        practical_tips_es=(
            "Tomar con abundante agua sin recostarse por 30 minutos y usar bloqueador solar.",
            "Separar al menos 2 horas de suplementos de hierro, calcio, magnesio o antiácidos.",
        ),
    ),
    DrugEntry(
        inn_en="bismuth subsalicylate",
        inn_es="Subsalicilato de bismuto",
        rxcui="1596",
        atc_code="A02BX05",
        therapeutic_class_es="Gastroprotector / coadyuvante erradicación H. pylori",
        aliases=("subsalicilato de bismuto", "bismuth subsalicylate", "pepto-bismol", "pepto bismol", "bisbacter", "bismutol"),
        red_flag_symptoms_es=("zumbido persistente de oídos (tinnitus) o sangrado si se combina con aspirina/anticoagulantes",),
        common_effects_es=("oscurecimiento temporal e inofensivo de lengua y heces (diferenciar de melena/sangrado)", "estreñimiento leve"),
        practical_tips_es=("Espaciar al menos 2 horas de tetraciclinas o fluoroquinolonas para no disminuir su absorción.",),
    ),
    DrugEntry(
        inn_en="bismuth subcitrate",
        inn_es="Subcitrato de bismuto potásico",
        rxcui="142153",
        atc_code="A02BX05",
        therapeutic_class_es="Gastroprotector / coadyuvante erradicación H. pylori",
        aliases=("subcitrato de bismuto", "bismuto", "bismuth subcitrate", "bismuth subcitrate potassium", "gastrodenol"),
        red_flag_symptoms_es=("confusión o temblor solo en uso prolongado/sobredosis o insuficiencia renal grave",),
        common_effects_es=("oscurecimiento temporal e inofensivo de lengua y heces", "estreñimiento o náuseas leves"),
        practical_tips_es=("Usar solo durante el esquema corto indicado (10–14 días); en Pylera se toma después de comidas y al acostarse con agua.",),
    ),
    DrugEntry(
        inn_en="levofloxacin",
        inn_es="Levofloxacino",
        rxcui="82122",
        atc_code="J01MA12",
        therapeutic_class_es="Antibiótico fluoroquinolona",
        aliases=("levofloxacino", "levofloxacina", "levofloxacin", "tavanic", "levaquin", "elequine", "isoflox"),
        red_flag_symptoms_es=(
            "dolor, hinchazón o chasquido en tendones (especialmente tendón de Aquiles) — suspender ejercicio y consultar",
            "palpitaciones o mareo súbito (prolongación QT)",
            "hormigueo en extremidades o confusión aguda en adultos mayores",
        ),
        common_effects_es=("náuseas", "dolor de cabeza", "insomnio leve"),
        practical_tips_es=("Separar al menos 2 horas de calcio, hierro, zinc, sucralfato o antiácidos.",),
    ),
    DrugEntry(
        inn_en="ciprofloxacin",
        inn_es="Ciprofloxacino",
        rxcui="2551",
        atc_code="J01MA02",
        therapeutic_class_es="Antibiótico fluoroquinolona",
        aliases=("ciprofloxacino", "ciprofloxacina", "ciprofloxacin", "cipro", "baycip", "ciproval", "ciriax"),
        red_flag_symptoms_es=(
            "dolor o inflamación de tendones",
            "palpitaciones o mareo intenso (QT)",
            "erupción cutánea o confusión aguda",
        ),
        common_effects_es=("náuseas", "diarrea leve", "fotosensibilidad"),
        practical_tips_es=("Separar al menos 2 horas de lácteos solos, calcio, hierro o antiácidos; limitar exceso de cafeína (inhibe CYP1A2).",),
    ),
    DrugEntry(
        inn_en="azithromycin",
        inn_es="Azitromicina",
        rxcui="18631",
        atc_code="J01FA10",
        therapeutic_class_es="Antibiótico macrólido",
        aliases=("azitromicina", "azithromycin", "zitromax", "zithromax", "macrozit", "trex"),
        red_flag_symptoms_es=("palpitaciones rápidas o mareo súbito si existe riesgo de QT prolongado", "diarrea acuosa severa"),
        common_effects_es=("molestia estomacal", "diarrea leve", "náuseas"),
        practical_tips_es=("Tiene muchas menos interacciones CYP3A4 que claritromicina, aunque aún exige atención si se combina con fármacos QT.",),
    ),
    DrugEntry(
        inn_en="ondansetron",
        inn_es="Ondansetrón",
        rxcui="26225",
        atc_code="A04AA01",
        therapeutic_class_es="Antiemético (antagonista 5-HT3)",
        aliases=("ondansetron", "ondansetrón", "zofran", "yatrox", "izofran"),
        red_flag_symptoms_es=("palpitaciones o desmayo (vigilar si se combina con otros fármacos que prolongan QT)",),
        common_effects_es=("estreñimiento", "dolor de cabeza"),
    ),

    # --- Cardiovascular & Anticoagulants ---
    DrugEntry(
        inn_en="atorvastatin",
        inn_es="Atorvastatina",
        rxcui="83367",
        atc_code="C10AA05",
        therapeutic_class_es="Estatina (hipolipemiante)",
        aliases=("atorvastatina", "atorvastatin", "lipitor", "cardyl", "zarator", "lipox", "atorlip"),
        red_flag_symptoms_es=(
            "dolor, sensibilidad o debilidad muscular intensa inexplicable",
            "orina marrón u oscura (señal de alarma muscular — consultar pronto)",
        ),
        common_effects_es=("molestias musculares leves", "fatiga leve", "molestias digestivas"),
        practical_tips_es=("Evitar grandes cantidades de jugo de pomelo (toronja), que puede elevar los niveles de atorvastatina.",),
    ),
    DrugEntry(
        inn_en="simvastatin",
        inn_es="Simvastatina",
        rxcui="36567",
        atc_code="C10AA01",
        therapeutic_class_es="Estatina (hipolipemiante)",
        aliases=("simvastatina", "simvastatin", "zocor", "colemin", "pantok", "vasotenal"),
        red_flag_symptoms_es=(
            "dolor o debilidad muscular intensa",
            "orina oscura o color té (evaluación médica pronta)",
        ),
        common_effects_es=("calambres leves", "malestar estomacal"),
        practical_tips_es=("Tomar por la noche y evitar pomelo (toronja), que aumenta fuertemente su concentración.",),
    ),
    DrugEntry(
        inn_en="rosuvastatin",
        inn_es="Rosuvastatina",
        rxcui="301542",
        atc_code="C10AA07",
        therapeutic_class_es="Estatina (hipolipemiante)",
        aliases=("rosuvastatina", "rosuvastatin", "crestor", "rosuv", "rovartal", "provisacor"),
        red_flag_symptoms_es=("dolor o debilidad muscular intensa", "orina oscura"),
        common_effects_es=("dolor muscular leve", "dolor de cabeza", "náuseas leves"),
    ),
    DrugEntry(
        inn_en="pravastatin",
        inn_es="Pravastatina",
        rxcui="42463",
        atc_code="C10AA03",
        therapeutic_class_es="Estatina (hipolipemiante)",
        aliases=("pravastatina", "pravastatin", "lipemol", "pravachol", "bristacol"),
        red_flag_symptoms_es=("dolor o debilidad muscular marcada",),
        common_effects_es=("dolor muscular leve", "malestar gastrointestinal"),
    ),
    DrugEntry(
        inn_en="clopidogrel",
        inn_es="Clopidogrel",
        rxcui="32968",
        atc_code="B01AC04",
        therapeutic_class_es="Antiagregante plaquetario",
        aliases=("clopidogrel", "plavix", "iscover", "eurogrel", "plagril", "clopidogrel bisulfato"),
        red_flag_symptoms_es=(
            "heces negras o con sangre, vómito oscuro o sangre en la orina",
            "dolor de pecho o falta de aire (no suspender nunca sin orden médica)",
        ),
        common_effects_es=("moretones fáciles", "sangrado leve de encías o nariz"),
    ),
    DrugEntry(
        inn_en="aspirin",
        inn_es="Ácido acetilsalicílico (Aspirina)",
        rxcui="1191",
        atc_code="B01AC06",
        therapeutic_class_es="Antiagregante plaquetario / AINE",
        aliases=("aspirina", "acido acetilsalicilico", "ácido acetilsalicílico", "aspirin", "adiro", "cardioaspirina", "ecotrin", "aas", "bayaspirina", "cafiaspirina", "aspirina protect"),
        red_flag_symptoms_es=("heces negras o con sangre", "dolor intenso en la boca del estómago", "zumbido de oídos en dosis altas"),
        common_effects_es=("acidez leve", "moretones fáciles"),
    ),
    DrugEntry(
        inn_en="warfarin",
        inn_es="Warfarina",
        rxcui="11289",
        atc_code="B01AA03",
        therapeutic_class_es="Anticoagulante antagonista de la vitamina K",
        aliases=("warfarina", "warfarin", "coumadin", "aldocumar", "cavamed"),
        red_flag_symptoms_es=(
            "sangrado inusual o abundante (encías, nariz, orina rojiza, heces negras)",
            "moretones extensos sin golpe o dolor de cabeza súbito intenso tras caída",
        ),
        common_effects_es=("variaciones del INR ante antibióticos, cambios de dieta o suplementos",),
        practical_tips_es=("Mantener un consumo estable (sin cambios bruscos) de verduras ricas en vitamina K y avisar siempre al iniciar antibióticos.",),
    ),
    DrugEntry(
        inn_en="acenocoumarol",
        inn_es="Acenocumarol (Sintrom)",
        rxcui="154",
        atc_code="B01AA07",
        therapeutic_class_es="Anticoagulante antagonista de la vitamina K",
        aliases=("acenocumarol", "acenocoumarol", "sintrom", "neosintrom", "coagulan"),
        red_flag_symptoms_es=(
            "sangrado abundante o prolongado, orina rojiza o heces negras",
            "moretones extensos espontáneos o desajuste brusco del INR",
        ),
        common_effects_es=("alta sensibilidad del INR a antibióticos, analgésicos y variaciones dietéticas",),
        practical_tips_es=("Tomar a la misma hora cada día y coordinar control anticipado de INR ante cualquier antibiótico nuevo.",),
    ),
    DrugEntry(
        inn_en="apixaban",
        inn_es="Apixabán",
        rxcui="1364430",
        atc_code="B01AF02",
        therapeutic_class_es="Anticoagulante oral directo (DOAC)",
        aliases=("apixaban", "apixabán", "eliquis"),
        red_flag_symptoms_es=("heces negras, sangre en orina o sangrado nasal/gingival que no cede",),
        common_effects_es=("moretones frecuentes", "sangrado leve"),
    ),
    DrugEntry(
        inn_en="rivaroxaban",
        inn_es="Rivaroxabán",
        rxcui="1114195",
        atc_code="B01AF01",
        therapeutic_class_es="Anticoagulante oral directo (DOAC)",
        aliases=("rivaroxaban", "rivaroxabán", "xarelto"),
        red_flag_symptoms_es=("sangrado inusual, heces negras, sangre en orina o debilidad por anemia",),
        common_effects_es=("moretones fáciles",),
        practical_tips_es=("Las dosis de 15 mg y 20 mg deben tomarse con comida para absorberse adecuadamente.",),
    ),
    DrugEntry(
        inn_en="amlodipine",
        inn_es="Amlodipino",
        rxcui="17767",
        atc_code="C08CA01",
        therapeutic_class_es="Antihipertensivo bloqueador de canales de calcio",
        aliases=("amlodipino", "amlodipina", "amlodipine", "norvasc", "norvas", "astudal", "amlovasc"),
        red_flag_symptoms_es=("mareo intenso o sensación de desmayo por presión muy baja",),
        common_effects_es=("hinchazón de tobillos o pies", "bochornos", "palpitaciones leves"),
    ),
    DrugEntry(
        inn_en="losartan",
        inn_es="Losartán",
        rxcui="52175",
        atc_code="C09CA01",
        therapeutic_class_es="Antihipertensivo (ARA-II)",
        aliases=("losartan", "losartán", "cozaar", "losacor", "cormac", "sanipresin"),
        red_flag_symptoms_es=("debilidad muscular marcada o palpitaciones (vigilar potasio alto)", "disminución notable de la orina"),
        common_effects_es=("mareo leve al ponerse de pie",),
    ),
    DrugEntry(
        inn_en="enalapril",
        inn_es="Enalapril",
        rxcui="3827",
        atc_code="C09AA02",
        therapeutic_class_es="Antihipertensivo (IECA)",
        aliases=("enalapril", "renitec", "vasotec", "lotrial", "glioten", "enalapril maleato"),
        red_flag_symptoms_es=(
            "hinchazón súbita de labios, lengua o garganta (angioedema — urgencia)",
            "debilidad muscular marcada o disminución de orina (potasio/riñón)",
        ),
        common_effects_es=("tos seca persistente", "mareo leve al levantarse"),
    ),
    DrugEntry(
        inn_en="metoprolol",
        inn_es="Metoprolol",
        rxcui="6918",
        atc_code="C07AB02",
        therapeutic_class_es="Betabloqueador cardioselectivo",
        aliases=("metoprolol", "beloken", "lopressor", "betaloc", "seloken"),
        red_flag_symptoms_es=("pulso muy lento (<50 lpm) con mareo o falta de aire",),
        common_effects_es=("fatiga o cansancio", "manos o pies fríos", "mareo leve"),
        practical_tips_es=("No suspender de golpe (riesgo de rebote de presión o taquicardia).",),
    ),
    DrugEntry(
        inn_en="amiodarone",
        inn_es="Amiodarona",
        rxcui="703",
        atc_code="C01BD01",
        therapeutic_class_es="Antiarrítmico clase III",
        aliases=("amiodarona", "amiodarone", "trangorex", "atlansil", "cordarone", "pacerone"),
        red_flag_symptoms_es=(
            "tos seca nueva o falta de aire progresiva (toxicidad pulmonar)",
            "pulso muy lento, desmayo o palpitaciones distintas a lo habitual",
        ),
        common_effects_es=("sensibilidad intensa al sol", "alteraciones tiroideas en controles de laboratorio"),
        practical_tips_es=("Permanece semanas o meses en el organismo: sus interacciones continúan incluso tras suspenderla.",),
    ),
    DrugEntry(
        inn_en="digoxin",
        inn_es="Digoxina",
        rxcui="3407",
        atc_code="C01AA05",
        therapeutic_class_es="Glucósido cardíaco (índice terapéutico estrecho)",
        aliases=("digoxina", "digoxin", "lanoxin", "lanacordin"),
        red_flag_symptoms_es=(
            "náuseas persistentes, vómitos o pérdida brusca del apetito",
            "visión borrosa o halos amarillentos/verdosos",
            "pulso muy lento o irregular (signos de intoxicación digitálica)",
        ),
        common_effects_es=("requiere controles periódicos de potasio y función renal",),
    ),
    DrugEntry(
        inn_en="spironolactone",
        inn_es="Espironolactona",
        rxcui="9997",
        atc_code="C03DA01",
        therapeutic_class_es="Diurético ahorrador de potasio",
        aliases=("espironolactona", "spironolactone", "aldactone", "cardactona"),
        red_flag_symptoms_es=("debilidad muscular intensa o palpitaciones (potasio alto)",),
        common_effects_es=("mareo leve", "aumento de la micción"),
        practical_tips_es=("Evitar sustitutos de sal a base de potasio sin indicación médica.",),
    ),
    DrugEntry(
        inn_en="furosemide",
        inn_es="Furosemida",
        rxcui="4603",
        atc_code="C03CA01",
        therapeutic_class_es="Diurético de asa",
        aliases=("furosemida", "furosemide", "seguril", "lasix", "furdiuren"),
        red_flag_symptoms_es=("calambres intensos, debilidad marcada o palpitaciones (potasio/magnesio bajos)", "mareo al ponerse de pie o deshidratación"),
        common_effects_es=("aumento frecuente de la micción", "sed"),
    ),
    DrugEntry(
        inn_en="hydrochlorothiazide",
        inn_es="Hidroclorotiazida",
        rxcui="5487",
        atc_code="C03AA03",
        therapeutic_class_es="Diurético tiazídico",
        aliases=("hidroclorotiazida", "hydrochlorothiazide", "hctz", "esidrex", "hidrosaluretil"),
        red_flag_symptoms_es=("calambres fuertes, debilidad o confusión (sodio o potasio bajos)",),
        common_effects_es=("aumento de la micción", "mayor sensibilidad al sol"),
    ),

    # --- Mental Health & Neurology ---
    DrugEntry(
        inn_en="sertraline",
        inn_es="Sertralina",
        rxcui="36437",
        atc_code="N06AB06",
        therapeutic_class_es="Antidepresivo ISRS",
        aliases=("sertralina", "sertraline", "zoloft", "besitran", "altisben", "altruline", "seretran"),
        red_flag_symptoms_es=("agitación intensa, temblor, fiebre o rigidez muscular si se combina con otros serotoninérgicos",),
        common_effects_es=("náuseas iniciales o diarrea", "insomnio o somnolencia", "sudoración"),
    ),
    DrugEntry(
        inn_en="escitalopram",
        inn_es="Escitalopram",
        rxcui="321988",
        atc_code="N06AB10",
        therapeutic_class_es="Antidepresivo ISRS",
        aliases=("escitalopram", "lexapro", "cipralex", "esertia", "ipran", "ectiban"),
        red_flag_symptoms_es=("palpitaciones o mareo intenso si se combina con fármacos que prolongan QT",),
        common_effects_es=("náuseas leves", "somnolencia o insomnio", "sudoración"),
    ),
    DrugEntry(
        inn_en="citalopram",
        inn_es="Citalopram",
        rxcui="2556",
        atc_code="N06AB04",
        therapeutic_class_es="Antidepresivo ISRS",
        aliases=("citalopram", "celexa", "prisdal", "seropram", "zentius"),
        red_flag_symptoms_es=("palpitaciones o desmayo (riesgo dosis-dependiente de intervalo QT, especialmente en >60 años)",),
        common_effects_es=("somnolencia", "boca seca", "náuseas leves"),
    ),
    DrugEntry(
        inn_en="fluoxetine",
        inn_es="Fluoxetina",
        rxcui="4493",
        atc_code="N06AB03",
        therapeutic_class_es="Antidepresivo ISRS",
        aliases=("fluoxetina", "fluoxetine", "prozac", "adofen", "dominium", "foxetin", "siquial"),
        red_flag_symptoms_es=("agitación, temblor, sudoración excesiva o fiebre si se suma a tramadol u otros serotoninérgicos",),
        common_effects_es=("insomnio o nerviosismo inicial", "náuseas"),
        practical_tips_es=("Su metabolito activo persiste hasta 5 semanas después de suspenderla, manteniendo inhibición de CYP2D6.",),
    ),
    DrugEntry(
        inn_en="paroxetine",
        inn_es="Paroxetina",
        rxcui="32937",
        atc_code="N06AB05",
        therapeutic_class_es="Antidepresivo ISRS",
        aliases=("paroxetina", "paroxetine", "seroxat", "paxil", "aropax", "motivan"),
        red_flag_symptoms_es=("agitación, temblor o confusión con otros serotoninérgicos", "síntomas intensos de discontinuación si se deja bruscamente"),
        common_effects_es=("somnolencia", "boca seca", "sudoración"),
    ),
    DrugEntry(
        inn_en="venlafaxine",
        inn_es="Venlafaxina",
        rxcui="39786",
        atc_code="N06AX16",
        therapeutic_class_es="Antidepresivo IRSN",
        aliases=("venlafaxina", "venlafaxine", "efexor", "effexor", "vandral", "dobupal", "subelan"),
        red_flag_symptoms_es=("subida importante de presión arterial", "síntomas serotoninérgicos si se combina con tramadol/ISRS"),
        common_effects_es=("náuseas", "sudoración", "insomnio o boca seca"),
    ),
    DrugEntry(
        inn_en="amitriptyline",
        inn_es="Amitriptilina",
        rxcui="704",
        atc_code="N06AA09",
        therapeutic_class_es="Antidepresivo tricíclico / dolor neuropático",
        aliases=("amitriptilina", "amitriptyline", "tryptizol", "elavil", "anapsique", "triptanol"),
        red_flag_symptoms_es=("confusión, retención urinaria, palpitaciones o caídas (en especial en >65 años)",),
        common_effects_es=("somnolencia", "boca seca", "estreñimiento", "mareo al levantarse"),
    ),
    DrugEntry(
        inn_en="bupropion",
        inn_es="Bupropión",
        rxcui="42347",
        atc_code="N06AX12",
        therapeutic_class_es="Antidepresivo / cesación tabáquica",
        aliases=("bupropion", "bupropión", "wellbutrin", "elontril", "zyban", "buxon"),
        red_flag_symptoms_es=("convulsiones (riesgo elevado si se combina con tramadol o abuso de alcohol)",),
        common_effects_es=("insomnio", "boca seca", "dolor de cabeza o temblor leve"),
    ),
    DrugEntry(
        inn_en="quetiapine",
        inn_es="Quetiapina",
        rxcui="51272",
        atc_code="N05AH04",
        therapeutic_class_es="Antipsicótico atípico",
        aliases=("quetiapina", "quetiapine", "seroquel", "quetidin"),
        red_flag_symptoms_es=("mareo intenso al ponerse de pie con riesgo de caídas", "palpitaciones si se combina con fármacos QT"),
        common_effects_es=("somnolencia marcada", "boca seca", "aumento de peso o glucosa"),
    ),
    DrugEntry(
        inn_en="risperidone",
        inn_es="Risperidona",
        rxcui="35636",
        atc_code="N05AX08",
        therapeutic_class_es="Antipsicótico atípico",
        aliases=("risperidona", "risperidone", "risperdal", "goval", "risfarmal", "dagotil"),
        red_flag_symptoms_es=("rigidez muscular intensa, temblor marcado o fiebre", "mareo con caídas en adultos mayores"),
        common_effects_es=("somnolencia", "aumento de peso", "inquietud"),
    ),
    DrugEntry(
        inn_en="carbamazepine",
        inn_es="Carbamazepina",
        rxcui="2002",
        atc_code="N03AF01",
        therapeutic_class_es="Anticonvulsivante / estabilizador del ánimo",
        aliases=("carbamazepina", "carbamazepine", "tegretol", "carbatrol"),
        red_flag_symptoms_es=(
            "erupción en la piel con fiebre, llagas en boca u ojos o ampollas (urgencia: posible SJS/TEN/DRESS)",
            "mareo intenso, visión doble o inestabilidad marcada",
        ),
        common_effects_es=("somnolencia leve", "puede disminuir el efecto de muchos otros medicamentos"),
    ),
    DrugEntry(
        inn_en="phenytoin",
        inn_es="Fenitoína",
        rxcui="8183",
        atc_code="N03AB02",
        therapeutic_class_es="Anticonvulsivante",
        aliases=("fenitoina", "fenitoína", "phenytoin", "epamin", "dilantin", "sinergina"),
        red_flag_symptoms_es=(
            "inestabilidad al caminar, visión doble o habla arrastrada (niveles altos)",
            "erupción cutánea grave con fiebre o ampollas (urgencia)",
        ),
        common_effects_es=("somnolencia", "hiperplasia de encías en uso prolongado"),
    ),
    DrugEntry(
        inn_en="diazepam",
        inn_es="Diazepam",
        rxcui="3322",
        atc_code="N05BA01",
        therapeutic_class_es="Benzodiazepina",
        aliases=("diazepam", "valium"),
        red_flag_symptoms_es=("respiración lenta o sedación extrema (especialmente si se combina con opioides o alcohol)", "caídas en >65 años"),
        common_effects_es=("somnolencia diurna", "enlentecimiento reflejo"),
    ),
    DrugEntry(
        inn_en="clonazepam",
        inn_es="Clonazepam",
        rxcui="2598",
        atc_code="N03AE01",
        therapeutic_class_es="Benzodiazepina",
        aliases=("clonazepam", "rivotril", "ravotril", "klonopin", "neuryl"),
        red_flag_symptoms_es=("respiración lenta o somnolencia excesiva (evitar alcohol y opioides)", "inestabilidad/caídas en adultos mayores"),
        common_effects_es=("somnolencia", "fatiga leve"),
    ),
    DrugEntry(
        inn_en="lorazepam",
        inn_es="Lorazepam (Orfidal)",
        rxcui="6470",
        atc_code="N05BA06",
        therapeutic_class_es="Benzodiazepina",
        aliases=("lorazepam", "orfidal", "ativan", "idalprem", "amparax"),
        red_flag_symptoms_es=("respiración lenta o sedación extrema (evitar alcohol y opioides)", "confusión o caídas en adultos mayores"),
        common_effects_es=("somnolencia", "enlentecimiento reflejo"),
    ),
    DrugEntry(
        inn_en="alprazolam",
        inn_es="Alprazolam",
        rxcui="596",
        atc_code="N05BA12",
        therapeutic_class_es="Benzodiazepina",
        aliases=("alprazolam", "trankimazin", "xanax", "alplax", "zotran", "tafil"),
        red_flag_symptoms_es=("sedación extrema o respiración lenta (sensible a inhibidores CYP3A4 como claritromicina)", "caídas en mayores de 65 años"),
        common_effects_es=("somnolencia", "mareo leve"),
    ),

    # --- Pain, Inflammation & Gout ---
    DrugEntry(
        inn_en="tramadol",
        inn_es="Tramadol",
        rxcui="10689",
        atc_code="N02AX02",
        therapeutic_class_es="Analgésico opioide atípico",
        aliases=("tramadol", "adolonta", "tramal", "ultram", "timarol"),
        red_flag_symptoms_es=(
            "agitación, sudoración excesiva, temblor o confusión (síndrome serotoninérgico)",
            "somnolencia extrema o respiración lenta",
            "convulsiones",
        ),
        common_effects_es=("mareo", "náuseas", "estreñimiento", "menor alivio del dolor si CYP2D6 está bloqueado"),
    ),
    DrugEntry(
        inn_en="codeine",
        inn_es="Codeína",
        rxcui="2670",
        atc_code="R05DA04",
        therapeutic_class_es="Analgésico opioide / antitusivo (profármaco)",
        aliases=("codeina", "codeína", "codeine", "codeisan", "fludan codeina"),
        red_flag_symptoms_es=("somnolencia extrema, confusión o respiración lenta (alerta en metabolizadores ultrarrápidos CYP2D6)",),
        common_effects_es=("estreñimiento", "náuseas", "falta de alivio en metabolizadores lentos"),
    ),
    DrugEntry(
        inn_en="ibuprofen",
        inn_es="Ibuprofeno",
        rxcui="5640",
        atc_code="M01AE01",
        therapeutic_class_es="Antiinflamatorio no esteroidal (AINE)",
        aliases=("ibuprofeno", "ibuprofen", "advil", "espidifen", "neobrufen", "actron", "motrin", "ibupirac"),
        red_flag_symptoms_es=("heces negras o dolor gástrico severo", "disminución de orina o hinchazón rápida de piernas"),
        common_effects_es=("acidez o molestia estomacal", "ligera retención de líquidos o subida de presión"),
        practical_tips_es=("Tomar con alimentos y por el menor tiempo posible; evitar combinar con otros AINEs.",),
    ),
    DrugEntry(
        inn_en="celecoxib",
        inn_es="Celecoxib",
        rxcui="140587",
        atc_code="M01AH01",
        therapeutic_class_es="Antiinflamatorio inhibidor selectivo COX-2",
        aliases=("celecoxib", "celebrex", "artilog", "celocox"),
        red_flag_symptoms_es=("dolor de pecho, falta de aire, hinchazón marcada o sangrado digestivo",),
        common_effects_es=("malestar gástrico leve", "elevación de presión arterial"),
    ),
    DrugEntry(
        inn_en="meloxicam",
        inn_es="Meloxicam",
        rxcui="41493",
        atc_code="M01AC06",
        therapeutic_class_es="Antiinflamatorio no esteroidal (AINE)",
        aliases=("meloxicam", "mobic", "movalis", "tenaron"),
        red_flag_symptoms_es=("heces negras, dolor abdominal agudo o disminución de orina",),
        common_effects_es=("acidez", "retención de líquidos"),
    ),
    DrugEntry(
        inn_en="naproxen",
        inn_es="Naproxeno",
        rxcui="7258",
        atc_code="M01AE02",
        therapeutic_class_es="Antiinflamatorio no esteroidal (AINE)",
        aliases=("naproxeno", "naproxen", "flanax", "naprosyn", "aleve", "antyflam", "naproxeno sodico", "apronax"),
        red_flag_symptoms_es=("heces negras, vómito oscuro o disminución de orina",),
        common_effects_es=("acidez o dolor abdominal", "mareo leve"),
    ),
    DrugEntry(
        inn_en="dexketoprofen",
        inn_es="Dexketoprofeno",
        rxcui="227504",
        atc_code="M01AE17",
        therapeutic_class_es="Antiinflamatorio no esteroidal (AINE)",
        aliases=("dexketoprofeno", "dexketoprofen", "enantyum", "stadium", "keral"),
        red_flag_symptoms_es=("heces negras o dolor gástrico intenso", "disminución de orina en mayores de 65 años"),
        common_effects_es=("acidez o náuseas",),
        practical_tips_es=("Indicado para tratamientos cortos del dolor agudo; evitar combinarlo con ibuprofeno u otros AINEs.",),
    ),
    DrugEntry(
        inn_en="diclofenac",
        inn_es="Diclofenaco",
        rxcui="3355",
        atc_code="M01AB05",
        therapeutic_class_es="Antiinflamatorio no esteroidal (AINE)",
        aliases=("diclofenaco", "diclofenac", "voltaren", "voltarén", "cataflam", "lertus", "diclofenac sodico"),
        red_flag_symptoms_es=("heces negras o dolor estomacal agudo", "hinchazón rápida de piernas o disminución de orina"),
        common_effects_es=("acidez", "elevación de presión arterial"),
        practical_tips_es=("Tomar con comida; en mayores de 65 años o riesgo cardiovascular/renal consultar alternativas.",),
    ),
    DrugEntry(
        inn_en="prednisone",
        inn_es="Prednisona",
        rxcui="8640",
        atc_code="H02AB07",
        therapeutic_class_es="Corticoide sistémico",
        aliases=("prednisona", "prednisone", "dacortin", "meticorten", "cortiprex"),
        red_flag_symptoms_es=("heces negras (si se combina con AINEs/anticoagulantes)", "subida marcada de azúcar en sangre o presión"),
        common_effects_es=("aumento de apetito", "insomnio si se toma tarde (preferir con desayuno)"),
        practical_tips_es=("Tomar por la mañana con el desayuno; nunca suspender bruscamente si se usa por más de 1–2 semanas.",),
    ),
    DrugEntry(
        inn_en="alendronate",
        inn_es="Alendronato",
        rxcui="46041",
        atc_code="M05BA04",
        therapeutic_class_es="Bifosfonato (osteoporosis)",
        aliases=("alendronato", "alendronate", "fosamax", "alendronato sodico"),
        red_flag_symptoms_es=("dolor intenso al tragar o ardor retroesternal (irritación esofágica)",),
        common_effects_es=("molestias digestivas leves",),
        practical_tips_es=("Tomar en ayunas solo con un vaso lleno de agua simple, sin acostarse por 30–60 min y separado de calcio/lácteos.",),
    ),
    DrugEntry(
        inn_en="calcium carbonate",
        inn_es="Calcio (suplemento)",
        rxcui="1897",
        atc_code="A12AA04",
        therapeutic_class_es="Suplemento mineral (calcio)",
        aliases=("calcio", "carbonato de calcio", "calcium", "calcium carbonate", "caltrate", "mastical", "natecal"),
        red_flag_symptoms_es=("estreñimiento severo o sed excesiva solo en sobredosis",),
        common_effects_es=("estreñimiento leve o gases",),
        practical_tips_es=("Separar 2–4 horas de levotiroxina, tetraciclina, fluoroquinolonas, hierro y alendronato.",),
    ),
    DrugEntry(
        inn_en="ferrous sulfate",
        inn_es="Hierro (sulfato ferroso)",
        rxcui="24947",
        atc_code="B03AA07",
        therapeutic_class_es="Suplemento mineral (hierro)",
        aliases=("hierro", "sulfato ferroso", "ferrous sulfate", "tardyferon", "fero-gradumet", "ferrogradumet", "ferganic", "maltofer"),
        red_flag_symptoms_es=("dolor abdominal severo",),
        common_effects_es=("heces oscuras firmes (normal por el hierro)", "estreñimiento o malestar gástrico"),
        practical_tips_es=("Separar 2–4 horas de levotiroxina, calcio/lácteos, tetraciclina y levofloxacino/ciprofloxacino.",),
    ),
    DrugEntry(
        inn_en="glibenclamide",
        inn_es="Glibenclamida",
        rxcui="4815",
        atc_code="A10BB01",
        therapeutic_class_es="Antidiabético oral (sulfonilurea)",
        aliases=("glibenclamida", "glibenclamide", "glyburide", "daonil", "euglucon"),
        red_flag_symptoms_es=("sudor frío, temblor, hambre súbita, mareo o confusión (hipoglucemia / azúcar muy baja)",),
        common_effects_es=("mayor riesgo de baja de azúcar en mayores de 65 años o si se salta una comida",),
        practical_tips_es=("Tomar junto al desayuno y no saltarse comidas; las guías geriátricas (AEMPS/FDA) sugieren alternativas con menor hipoglucemia en >65 años.",),
    ),
    DrugEntry(
        inn_en="metamizole",
        inn_es="Metamizol (Dipirona)",
        rxcui="3494",
        atc_code="N02BB02",
        therapeutic_class_es="Analgésico / antipirético pirazolónico",
        aliases=("metamizol", "dipirona", "metamizole", "nolotil", "antalgina", "novalgina", "lisalgil"),
        red_flag_symptoms_es=(
            "fiebre repentina, escalofríos, dolor de garganta o llagas en la boca (urgencia: descartar agranulocitosis)",
            "baja brusca de presión arterial o reacción alérgica",
        ),
        common_effects_es=("malestar estomacal leve", "hipotensión leve"),
        practical_tips_es=("Usar bajo indicación médica y consultar de inmediato ante fiebre o infección de garganta inexplicable.",),
    ),
    DrugEntry(
        inn_en="acetaminophen",
        inn_es="Paracetamol (Acetaminofén)",
        rxcui="161",
        atc_code="N02BE01",
        therapeutic_class_es="Analgésico / antipirético",
        aliases=("paracetamol", "acetaminofen", "acetaminofén", "acetaminophen", "tylenol", "gelocatil", "efferalgan", "kitadol", "panadol", "tempra", "tafirol", "dolex", "geniol", "termalgin"),
        red_flag_symptoms_es=("náuseas intensas, dolor en el costado derecho o piel amarilla ante sobredosis o duplicación en antigripales",),
        common_effects_es=("generalmente muy bien tolerado respetando la dosis indicada según edad/peso (en adultos sanos, máximo 3–4 g/día; en niños siempre por kg de peso)",),
        practical_tips_es=("Revisar siempre las etiquetas de antigripales y analgésicos combinados para no duplicar dosis de paracetamol.",),
    ),
    DrugEntry(
        inn_en="colchicine",
        inn_es="Colchicina",
        rxcui="2683",
        atc_code="M04AC01",
        therapeutic_class_es="Antigotoso / antiinflamatorio (índice terapéutico estrecho)",
        aliases=("colchicina", "colchicine", "colcrys"),
        red_flag_symptoms_es=(
            "diarrea acuosa intensa, náuseas o vómitos (primer signo de acumulación tóxica)",
            "debilidad muscular, fiebre o sangrados inusuales (consultar de urgencia)",
        ),
        common_effects_es=("malestar abdominal o deposiciones blandas",),
    ),
    DrugEntry(
        inn_en="allopurinol",
        inn_es="Alopurinol",
        rxcui="519",
        atc_code="M04AA01",
        therapeutic_class_es="Hipouricemiante (gota)",
        aliases=("alopurinol", "allopurinol", "zyloric", "zyloprim"),
        red_flag_symptoms_es=(
            "erupción en la piel, fiebre, malestar general o úlceras bucales (urgencia: posible reacción cutánea grave asociada a HLA-B*58:01)",
        ),
        common_effects_es=("molestias gástricas leves",),
    ),

    # --- Antifungals, Antibiotics, Endocrine, Oncology, Transplant ---
    DrugEntry(
        inn_en="sulfamethoxazole",
        inn_es="Sulfametoxazol",
        rxcui="10180",
        atc_code="J01EE01",
        therapeutic_class_es="Antibiótico sulfonamida (parte de cotrimoxazol)",
        aliases=("sulfametoxazol", "sulfamethoxazole"),
        red_flag_symptoms_es=("erupción cutánea grave o ampollas", "sangrado si se combina con warfarina/acenocumarol"),
        common_effects_es=("náuseas", "sensibilidad al sol"),
    ),
    DrugEntry(
        inn_en="trimethoprim",
        inn_es="Trimetoprima",
        rxcui="10829",
        atc_code="J01EE01",
        therapeutic_class_es="Antibiótico inhibidor de folato (parte de cotrimoxazol)",
        aliases=("trimetoprima", "trimetoprim", "trimethoprim"),
        red_flag_symptoms_es=("debilidad muscular o palpitaciones (puede elevar el potasio en sangre, sobre todo con IECA/ARA-II/espironolactona)",),
        common_effects_es=("náuseas leves",),
    ),
    DrugEntry(
        inn_en="fluconazole",
        inn_es="Fluconazol",
        rxcui="4450",
        atc_code="J02AC01",
        therapeutic_class_es="Antifúngico azólico",
        aliases=("fluconazol", "fluconazole", "diflucan", "loitin"),
        red_flag_symptoms_es=("palpitaciones o mareo intenso (QT)", "piel/ojos amarillos"),
        common_effects_es=("dolor de cabeza", "náuseas"),
    ),
    DrugEntry(
        inn_en="voriconazole",
        inn_es="Voriconazol",
        rxcui="121243",
        atc_code="J02AC03",
        therapeutic_class_es="Antifúngico azólico",
        aliases=("voriconazol", "voriconazole", "vfend"),
        red_flag_symptoms_es=("alucinaciones o confusión", "ictericia/toxicidad hepática", "palpitaciones (QT)"),
        common_effects_es=("alteraciones visuales transitorias (brillo/colores)", "fotosensibilidad intensa"),
    ),
    DrugEntry(
        inn_en="rifampin",
        inn_es="Rifampicina",
        rxcui="9384",
        atc_code="J04AB02",
        therapeutic_class_es="Antibiótico antimicobacteriano (inductor enzimático potente)",
        aliases=("rifampicina", "rifampin", "rifampicin", "rifaldin", "rimactan"),
        red_flag_symptoms_es=("ictericia (piel u ojos amarillos) u orina muy oscura por causa hepática",),
        common_effects_es=("coloración anaranjada inofensiva de orina, sudor y lágrimas", "puede restar eficacia a muchos otros medicamentos"),
    ),
    DrugEntry(
        inn_en="metformin",
        inn_es="Metformina",
        rxcui="6809",
        atc_code="A10BA02",
        therapeutic_class_es="Antidiabético oral (biguanida)",
        aliases=("metformina", "metformin", "glucophage", "dianben", "glafornil", "hipoglucin"),
        red_flag_symptoms_es=("respiración agitada, debilidad extrema o dolor abdominal intenso en insuficiencia renal o deshidratación severa",),
        common_effects_es=("molestias digestivas o diarrea al inicio", "en uso prolongado: vigilar vitamina B12"),
        practical_tips_es=("Tomar con las comidas mejora la tolerancia digestiva; controlar función renal periódicamente.",),
    ),
    DrugEntry(
        inn_en="levothyroxine",
        inn_es="Levotiroxina",
        rxcui="10582",
        atc_code="H03AA01",
        therapeutic_class_es="Hormona tiroidea",
        aliases=("levotiroxina", "levothyroxine", "eutirox", "euthyrox", "synthroid", "levotroid"),
        red_flag_symptoms_es=("palpitaciones intensas, dolor de pecho o temblor marcado (exceso de dosis)",),
        common_effects_es=("requiere constancia en horario y controles de TSH",),
        practical_tips_es=("Tomar en ayunas solo con agua (30–60 min antes del desayuno) y separar 4 horas de calcio, hierro o antiácidos.",),
    ),
    DrugEntry(
        inn_en="tamoxifen",
        inn_es="Tamoxifeno",
        rxcui="10324",
        atc_code="L02BA01",
        therapeutic_class_es="Modulador selectivo de receptores de estrógeno (profármaco)",
        aliases=("tamoxifeno", "tamoxifen", "nolvadex", "taxus"),
        red_flag_symptoms_es=("hinchazón/dolor en una pantorrilla o falta de aire súbita (trombosis)", "sangrado vaginal anormal"),
        common_effects_es=("bochornos", "fatiga leve"),
    ),
    DrugEntry(
        inn_en="tacrolimus",
        inn_es="Tacrolimus",
        rxcui="42316",
        atc_code="L04AD02",
        therapeutic_class_es="Inmunosupresor (índice terapéutico estrecho)",
        aliases=("tacrolimus", "prograf", "advagraf", "envarsus"),
        red_flag_symptoms_es=("disminución de orina, presión muy alta, temblor marcado o confusión (niveles altos)",),
        common_effects_es=("temblor fino", "dolor de cabeza"),
        practical_tips_es=("Evitar pomelo (toronja) y Hierba de San Juan; avisar siempre a tu equipo de trasplante ante cualquier antibiótico o analgésico nuevo.",),
    ),
    DrugEntry(
        inn_en="azathioprine",
        inn_es="Azatioprina",
        rxcui="1256",
        atc_code="L04AX01",
        therapeutic_class_es="Inmunosupresor tiopurínico",
        aliases=("azatioprina", "azathioprine", "imurel", "imuran"),
        red_flag_symptoms_es=(
            "fiebre, dolor de garganta, infecciones frecuentes o moretones espontáneos (baja grave de defensas / mielosupresión)",
            "dolor abdominal intenso o piel amarilla",
        ),
        common_effects_es=("náuseas leves",),
    ),
    DrugEntry(
        inn_en="mercaptopurine",
        inn_es="Mercaptopurina",
        rxcui="103",
        atc_code="L01BB02",
        therapeutic_class_es="Antineoplásico / inmunosupresor tiopurínico",
        aliases=("mercaptopurina", "mercaptopurine", "6-mp", "purinethol"),
        red_flag_symptoms_es=("fiebre, infecciones inusuales o sangrados fáciles (baja severa de glóbulos blancos/plaquetas)",),
        common_effects_es=("náuseas", "fatiga"),
    ),
    DrugEntry(
        inn_en="capecitabine",
        inn_es="Capecitabina",
        rxcui="194000",
        atc_code="L01BC06",
        therapeutic_class_es="Antineoplásico fluoropirimidínico",
        aliases=("capecitabina", "capecitabine", "xeloda"),
        red_flag_symptoms_es=(
            "diarrea severa (≥4 veces/día), llagas extensas en la boca o fiebre (urgencia: posible toxicidad grave por DPYD)",
            "enrojecimiento, dolor intenso o ampollas en palmas y plantas",
        ),
        common_effects_es=("fatiga", "náuseas", "sequedad en manos y pies"),
    ),
    DrugEntry(
        inn_en="fluorouracil",
        inn_es="Fluorouracilo (5-FU)",
        rxcui="4492",
        atc_code="L01BC02",
        therapeutic_class_es="Antineoplásico fluoropirimidínico",
        aliases=("fluorouracilo", "fluorouracil", "5-fu", "5fu"),
        red_flag_symptoms_es=("diarrea severa, mucositis grave o fiebre con neutropenia (posible deficiencia DPYD)",),
        common_effects_es=("fatiga", "náuseas"),
    ),
    # --- Everyday LATAM & Spain High-Frequency Expansion (v0.4.0) ---
    DrugEntry(
        inn_en="bisoprolol",
        inn_es="Bisoprolol",
        rxcui="19484",
        atc_code="C07AB07",
        therapeutic_class_es="Betabloqueador cardioselectivo",
        aliases=("bisoprolol", "emconcor", "concor", "corbis", "euradal"),
        red_flag_symptoms_es=("pulso muy lento (<50 lpm) con mareo", "falta de aire o hinchazón súbita de piernas"),
        common_effects_es=("fatiga leve al inicio", "manos o pies fríos"),
        practical_tips_es=("No suspender nunca de golpe; tomar a la misma hora cada mañana.",),
    ),
    DrugEntry(
        inn_en="valsartan",
        inn_es="Valsartán",
        rxcui="69749",
        atc_code="C09CA03",
        therapeutic_class_es="Antihipertensivo ARA-II",
        aliases=("valsartan", "diovan", "tareg", "valpress", "simultan"),
        red_flag_symptoms_es=("mareo intenso al levantarse", "debilidad muscular o palpitaciones (potasio alto)"),
        common_effects_es=("mareo leve inicial",),
    ),
    DrugEntry(
        inn_en="olmesartan",
        inn_es="Olmesartán",
        rxcui="321064",
        atc_code="C09CA08",
        therapeutic_class_es="Antihipertensivo ARA-II",
        aliases=("olmesartan", "olmetec", "openvas", "ixia", "benicar"),
        red_flag_symptoms_es=("diarrea crónica con pérdida de peso (enteropatía rara)", "mareo intenso"),
        common_effects_es=("mareo leve",),
    ),
    DrugEntry(
        inn_en="empagliflozin",
        inn_es="Empagliflozina",
        rxcui="1545653",
        atc_code="A10BK03",
        therapeutic_class_es="Antidiabético / cardioprotector iSGLT2",
        aliases=("empagliflozina", "empagliflozin", "jardiance"),
        red_flag_symptoms_es=("náuseas, vómitos, dolor abdominal y respiración agitada (cetoacidosis)", "deshidratación o mareo severo"),
        common_effects_es=("mayor frecuencia de orina", "infección urinaria o micosis genital leve"),
        practical_tips_es=("Mantener buena hidratación; consultar al médico sobre pausa temporal ante fiebre alta, vómitos o cirugía.",),
    ),
    DrugEntry(
        inn_en="dapagliflozin",
        inn_es="Dapagliflozina",
        rxcui="1488564",
        atc_code="A10BK01",
        therapeutic_class_es="Antidiabético / cardioprotector iSGLT2",
        aliases=("dapagliflozina", "dapagliflozin", "forxiga", "edistride"),
        red_flag_symptoms_es=("náuseas, vómitos o dolor abdominal en días de enfermedad (cetoacidosis)", "mareo intenso por deshidratación"),
        common_effects_es=("orinar con mayor frecuencia", "infecciones urinarias o genitales leves"),
        practical_tips_es=("Mantener buena hidratación y consultar ante vómitos/diarrea persistentes.",),
    ),
    DrugEntry(
        inn_en="gliclazide",
        inn_es="Gliclazida",
        rxcui="4816",
        atc_code="A10BB09",
        therapeutic_class_es="Antidiabético sulfonilurea",
        aliases=("gliclazida", "gliclazide", "diamicron", "unidiamicron"),
        red_flag_symptoms_es=("sudoración fría, temblor, palpitaciones o confusión (hipoglucemia)",),
        common_effects_es=("molestia digestiva leve",),
        practical_tips_es=("Tomar con el desayuno y no saltarse comidas principales.",),
    ),
    DrugEntry(
        inn_en="ezetimibe",
        inn_es="Ezetimiba",
        rxcui="341248",
        atc_code="C10AX09",
        therapeutic_class_es="Hipolipemiante (inhibidor de absorción de colesterol)",
        aliases=("ezetimiba", "ezetimibe", "ezetrol", "zetia", "ezetrex"),
        red_flag_symptoms_es=("dolor muscular intenso (cuando se combina con estatina)",),
        common_effects_es=("molestia abdominal leve", "fatiga leve"),
    ),
    DrugEntry(
        inn_en="tamsulosin",
        inn_es="Tamsulosina",
        rxcui="77492",
        atc_code="G04CA02",
        therapeutic_class_es="Alfabloqueador prostático",
        aliases=("tamsulosina", "tamsulosin", "omnic", "secotex", "urolosin", "tamsulon"),
        red_flag_symptoms_es=("mareo súbito o desmayo al levantarse de la cama (hipotensión ortostática)",),
        common_effects_es=("mareo leve", "congestión nasal", "eyaculación retrógrada benigna"),
        practical_tips_es=("Tomar tras la misma comida cada día (idealmente cena o desayuno) y tragar la cápsula entera sin abrir.",),
    ),
    DrugEntry(
        inn_en="pregabalin",
        inn_es="Pregabalina",
        rxcui="187832",
        atc_code="N02BF02",
        therapeutic_class_es="Neuromodulador / analgésico neuropático",
        aliases=("pregabalina", "pregabalin", "lyrica", "pregalex", "pramep", "gaban"),
        red_flag_symptoms_es=("somnolencia extrema o respiración lenta (especialmente con opioides/benzodiazepinas)", "hinchazón rápida de piernas"),
        common_effects_es=("mareo", "somnolencia", "hinchazón leve de pies", "aumento de peso"),
        practical_tips_es=("No suspender de golpe; requiere ajuste de dosis si hay deterioro renal.",),
    ),
    DrugEntry(
        inn_en="gabapentin",
        inn_es="Gabapentina",
        rxcui="25480",
        atc_code="N02BF01",
        therapeutic_class_es="Neuromodulador / analgésico neuropático",
        aliases=("gabapentina", "gabapentin", "neurontin", "ritmenal"),
        red_flag_symptoms_es=("somnolencia profunda o confusión (especialmente en insuficiencia renal o con opioides)",),
        common_effects_es=("mareo", "sueño", "hinchazón leve de tobillos"),
        practical_tips_es=("Separar 2 horas de antiácidos con aluminio/magnesio (Almax/Mylanta) y no cortar bruscamente.",),
    ),
    DrugEntry(
        inn_en="duloxetine",
        inn_es="Duloxetina",
        rxcui="72625",
        atc_code="N06AX21",
        therapeutic_class_es="Antidepresivo / dolor neuropático IRSN",
        aliases=("duloxetina", "duloxetine", "cymbalta", "xeristar", "duceten", "dulo"),
        red_flag_symptoms_es=("agitación, temblor o sudoración profusa (serotonina)", "piel amarilla u orina muy oscura", "moretones inusuales"),
        common_effects_es=("náuseas iniciales", "boca seca", "somnolencia o insomnio leve"),
        practical_tips_es=("Tragar la cápsula entera sin abrir; no suspender de golpe.",),
    ),
    DrugEntry(
        inn_en="mirtazapine",
        inn_es="Mirtazapina",
        rxcui="15996",
        atc_code="N06AX11",
        therapeutic_class_es="Antidepresivo atípico",
        aliases=("mirtazapina", "mirtazapine", "rexer", "remeron", "noxibel"),
        red_flag_symptoms_es=("somnolencia extrema con caídas", "fiebre o dolor de garganta persistente (raro)"),
        common_effects_es=("sueño nocturno", "aumento del apetito", "boca seca"),
        practical_tips_es=("Tomar antes de dormir por su efecto sedante.",),
    ),
    DrugEntry(
        inn_en="trazodone",
        inn_es="Trazodona",
        rxcui="10737",
        atc_code="N06AX05",
        therapeutic_class_es="Antidepresivo / inductor del sueño",
        aliases=("trazodona", "trazodone", "deprax", "trittico", "sideril"),
        red_flag_symptoms_es=("mareo intenso al levantarse", "palpitaciones o desmayo (QT)", "erección dolorosa prolongada (urgencia rara)"),
        common_effects_es=("somnolencia", "boca seca", "mareo matutino"),
        practical_tips_es=("Tomar por la noche después de cenar para reducir mareos.",),
    ),
    DrugEntry(
        inn_en="zolpidem",
        inn_es="Zolpidem",
        rxcui="39993",
        atc_code="N05CF02",
        therapeutic_class_es="Hipnótico no benzodiazepínico (fármaco Z)",
        aliases=("zolpidem", "stilnox", "somno", "dormilam", "suyadorm"),
        red_flag_symptoms_es=("caídas nocturnas o confusión", "conductas dormido sin recordarlo (sonambulismo)"),
        common_effects_es=("somnolencia al día siguiente", "mareo"),
        practical_tips_es=("Tomar justo al acostarse con al menos 7–8 horas disponibles para dormir; evitar alcohol y reevaluar tras 2–4 semanas.",),
    ),
    DrugEntry(
        inn_en="valproic acid",
        inn_es="Ácido valproico (Valproato)",
        rxcui="11118",
        atc_code="N03AG01",
        therapeutic_class_es="Antiepiléptico / estabilizador del ánimo",
        aliases=("acido valproico", "valproato", "valproic acid", "depakine", "valcote", "logical"),
        red_flag_symptoms_es=("náuseas intensas, somnolencia marcada, dolor abdominal o piel amarilla (hígado/amonio)", "moretones espontáneos"),
        common_effects_es=("temblor fino", "aumento de peso", "caída leve de cabello"),
        practical_tips_es=("Nunca suspender de golpe; estrictamente contraindicado en embarazo sin plan especializado.",),
    ),
    DrugEntry(
        inn_en="lamotrigine",
        inn_es="Lamotrigina",
        rxcui="28439",
        atc_code="N03AX09",
        therapeutic_class_es="Antiepiléptico / estabilizador del ánimo",
        aliases=("lamotrigina", "lamotrigine", "lamictal", "tradox", "labileno"),
        red_flag_symptoms_es=("cualquier sarpullido nuevo, fiebre o llagas en boca/ojos durante los primeros 2 meses (urgencia: riesgo de SJS)",),
        common_effects_es=("dolor de cabeza", "mareo leve"),
        practical_tips_es=("Subir dosis muy gradualmente según pauta médica; nunca suspender de golpe.",),
    ),
    DrugEntry(
        inn_en="lithium",
        inn_es="Litio (Carbonato de litio)",
        rxcui="6448",
        atc_code="N05AN01",
        therapeutic_class_es="Estabilizador del ánimo (índice terapéutico estrecho)",
        aliases=("litio", "carbonato de litio", "lithium", "plenur", "carbolit", "eskalith"),
        red_flag_symptoms_es=("temblor grueso, diarrea, vómitos, visión borrosa o confusión (urgencia: posible intoxicación por litio)",),
        common_effects_es=("sed aumentada", "orinar más seguido", "temblor fino de manos"),
        practical_tips_es=("Evitar antiinflamatorios (ibuprofeno/diclofenaco/naproxeno) y deshidratación: suben peligrosamente el litio en sangre.",),
    ),
    DrugEntry(
        inn_en="cyclobenzaprine",
        inn_es="Ciclobenzaprina",
        rxcui="21949",
        atc_code="M03BX08",
        therapeutic_class_es="Relajante muscular (efecto anticolinérgico/sedante)",
        aliases=("ciclobenzaprina", "cyclobenzaprine", "yurelax", "tensodox", "reflexan", "dorixina relax"),
        red_flag_symptoms_es=("confusión o caídas en adultos mayores", "agitación o temblor si se combina con antidepresivos"),
        common_effects_es=("somnolencia marcada", "boca seca", "mareo"),
        practical_tips_es=("Usar solo por pocos días y por la noche; evitar en mayores de 65 años por riesgo de caídas.",),
    ),
    DrugEntry(
        inn_en="ketoprofen",
        inn_es="Ketoprofeno",
        rxcui="6142",
        atc_code="M01AE03",
        therapeutic_class_es="Antiinflamatorio AINE",
        aliases=("ketoprofeno", "ketoprofen", "fastum", "orudis", "profeno", "talflex"),
        red_flag_symptoms_es=("dolor intenso de estómago o heces negras", "hinchazón de piernas o menos orina"),
        common_effects_es=("acidez", "molestia gástrica"),
        practical_tips_es=("Tomar con comida y evitar combinar con otros AINEs o anticoagulantes.",),
    ),
    DrugEntry(
        inn_en="nitrofurantoin",
        inn_es="Nitrofurantoína",
        rxcui="7454",
        atc_code="J01XE01",
        therapeutic_class_es="Antibiótico urinario",
        aliases=("nitrofurantoina", "nitrofurantoin", "furantoina", "macrodantina", "macrobid", "macrofurin"),
        red_flag_symptoms_es=("falta de aire o tos seca persistente", "fiebre o piel amarilla", "hormigueo en pies"),
        common_effects_es=("orina color amarillo intenso o pardo inofensivo", "náuseas leves"),
        practical_tips_es=("Tomar siempre con comida para mejorar absorción y tolerancia; evitar si hay deterioro renal moderado-grave.",),
    ),
    DrugEntry(
        inn_en="domperidone",
        inn_es="Domperidona",
        rxcui="3626",
        atc_code="A03FA03",
        therapeutic_class_es="Procinético / antiemético",
        aliases=("domperidona", "domperidone", "motilium", "idon", "restol"),
        red_flag_symptoms_es=("palpitaciones rápidas o sensación de desmayo (alerta cardíaca QT)",),
        common_effects_es=("boca seca",),
        practical_tips_es=("Usar a la mínima dosis (máx. 30 mg/día) y por pocos días; evitar totalmente junto a claritromicina o fluconazol.",),
    ),
    DrugEntry(
        inn_en="methotrexate",
        inn_es="Metotrexato",
        rxcui="6851",
        atc_code="L04AX03",
        therapeutic_class_es="Inmunomodulador / antirreumático (toma SEMANAL)",
        aliases=("metotrexato", "methotrexate", "metoject", "bertanel", "trexall"),
        red_flag_symptoms_es=("llagas en la boca, fiebre, infección o sangrado fácil (urgencia: toxicidad hematológica)", "falta de aire o tos seca nueva"),
        common_effects_es=("náuseas o fatiga el día posterior a la toma semanal",),
        practical_tips_es=("¡ATENCIÓN! En artritis/psoriasis se toma SOLO 1 DÍA A LA SEMANA (nunca diario) acompañado de ácido fólico según receta; evitar cotrimoxazol y AINEs sin orden médica.",),
    ),
    DrugEntry(
        inn_en="oral contraceptive",
        inn_es="Anticonceptivo oral combinado",
        rxcui="218082",
        atc_code="G03AA07",
        therapeutic_class_es="Anticonceptivo hormonal (estrógeno + progestina)",
        aliases=("anticonceptivo oral", "anticonceptivos", "yasmin", "yaz", "microgynon", "loette", "diane", "belara", "femelle", "etinilestradiol", "qlaira", "sibilla", "donabel", "pastilla anticonceptiva"),
        red_flag_symptoms_es=("dolor e hinchazón en una pierna, falta de aire súbita o dolor de cabeza neurológico intenso (urgencia: trombosis)",),
        common_effects_es=("sensibilidad mamaria leve", "sangrado intermenstrual inicial"),
        practical_tips_es=("Rifampicina, carbamazepina, fenitoína y Hierba de San Juan reducen su eficacia anticonceptiva: usar respaldo de barrera y consultar.",),
    ),
    DrugEntry(
        inn_en="cetirizine",
        inn_es="Cetirizina",
        rxcui="20610",
        atc_code="R06AE07",
        therapeutic_class_es="Antihistamínico (alergias)",
        aliases=("cetirizina", "cetirizine", "zyrtec", "alercet", "alerlisin", "remitex"),
        red_flag_symptoms_es=("somnolencia marcada si se mezcla con sedantes o alcohol",),
        common_effects_es=("somnolencia leve", "boca seca"),
    ),
    DrugEntry(
        inn_en="loratadine",
        inn_es="Loratadina",
        rxcui="28889",
        atc_code="R06AX13",
        therapeutic_class_es="Antihistamínico no sedante (alergias)",
        aliases=("loratadina", "loratadine", "clarityne", "claritin", "alernix"),
        red_flag_symptoms_es=("reacción alérgica paradójica rara",),
        common_effects_es=("dolor de cabeza leve",),
    ),
    DrugEntry(
        inn_en="salbutamol",
        inn_es="Salbutamol (inhalador)",
        rxcui="435",
        atc_code="R03AC02",
        therapeutic_class_es="Broncodilatador de rescate",
        aliases=("salbutamol", "albuterol", "ventolin", "buto asma", "aerolin"),
        red_flag_symptoms_es=("necesidad cada vez más frecuente del inhalador o falta de aire que no cede (urgencia respiratoria)", "palpitaciones intensas"),
        common_effects_es=("temblor fino de manos", "latidos ligeramente acelerados"),
    ),
    DrugEntry(
        inn_en="vitamin d",
        inn_es="Vitamina D3 (Colecalciferol)",
        rxcui="2418",
        atc_code="A11CC05",
        therapeutic_class_es="Suplemento vitamínico óseo",
        aliases=("vitamina d", "vitamina d3", "colecalciferol", "cholecalciferol", "hidroferol", "deltius", "calcifediol"),
        red_flag_symptoms_es=("náuseas persistentes, sed extrema o debilidad (solo por sobredosis prolongada)",),
        common_effects_es=("generalmente muy bien tolerada",),
        practical_tips_es=("Se absorbe mejor junto a una comida principal; no duplicar si ya está incluida en el comprimido de calcio.",),
    ),
    DrugEntry(
        inn_en="vitamin b12",
        inn_es="Vitamina B12 (Cianocobalamina)",
        rxcui="11248",
        atc_code="B03BA01",
        therapeutic_class_es="Suplemento vitamínico hematológico y neurológico",
        aliases=("vitamina b12", "cianocobalamina", "vitamin b12", "optovite", "neurobionta", "hidroxil", "benexol"),
        red_flag_symptoms_es=("reacción alérgica muy rara",),
        common_effects_es=("generalmente muy bien tolerada",),
    ),
    # --- v0.5.0 High-frequency LATAM + Spain everyday drugs & SNS-PGx drugs ---
    DrugEntry(
        inn_en="ergotamine",
        inn_es="Ergotamina",
        rxcui="4025",
        atc_code="N02CA02",
        therapeutic_class_es="Antimigrañoso alcaloide del cornezuelo",
        aliases=("ergotamina", "ergotamine", "migranol", "cefalean", "migradorixina", "migral ii", "cefalmin"),
        red_flag_symptoms_es=("dedos fríos, pálidos, azulados o con hormigueo intenso (vasoespasmo/ergotismo — URGENCIAS)", "dolor de pecho", "entumecimiento de piernas"),
        common_effects_es=("náuseas", "dolor de cabeza de rebote si se usa muchos días"),
        practical_tips_es=("NUNCA combinar con claritromicina, eritromicina ni antimicóticos azoles (riesgo grave de isquemia); evitar uso diario.",),
    ),
    DrugEntry(
        inn_en="ketorolac",
        inn_es="Ketorolaco",
        rxcui="35827",
        atc_code="M01AB15",
        therapeutic_class_es="Antiinflamatorio no esteroideo potente (AINE)",
        aliases=("ketorolaco", "ketorolac", "dolac", "supradol", "syndol", "toradol", "ketorol"),
        red_flag_symptoms_es=("heces negras o con sangre", "dolor intenso de estómago", "disminución marcada de orina"),
        common_effects_es=("acidez estomacal", "somnolencia leve"),
        practical_tips_es=("Uso estrictamente corto (máximo 5 días) por alto riesgo gástrico y renal, especialmente en mayores de 65 años.",),
    ),
    DrugEntry(
        inn_en="lysine clonixinate",
        inn_es="Clonixinato de lisina",
        rxcui="22274",
        atc_code="M01AX02",
        therapeutic_class_es="Analgésico / Antiinflamatorio (AINE)",
        aliases=("clonixinato de lisina", "clonixinato", "nefersil", "dorixina", "firac"),
        red_flag_symptoms_es=("heces negras", "dolor gástrico severo", "reacción alérgica cutánea"),
        common_effects_es=("ardor estomacal leve", "náuseas"),
    ),
    DrugEntry(
        inn_en="pargeverine",
        inn_es="Pargeverina (Propinoxato)",
        rxcui="32908",
        atc_code="A03AX09",
        therapeutic_class_es="Antiespasmódico anticolinérgico digestivo",
        aliases=("pargeverina", "propinoxato", "propinox", "viadil", "sertal", "espasmosil"),
        red_flag_symptoms_es=("retención urinaria", "confusión nueva en adulto mayor", "dolor ocular agudo"),
        common_effects_es=("boca seca", "estreñimiento", "visión ligeramente borrosa"),
    ),
    DrugEntry(
        inn_en="scopolamine butylbromide",
        inn_es="Butilbromuro de escopolamina (Hioscina)",
        rxcui="18414",
        atc_code="A03BB01",
        therapeutic_class_es="Antiespasmódico anticolinérgico (cólicos)",
        aliases=("hioscina", "butilbromuro de escopolamina", "butilhioscina", "buscapina", "espasmotop"),
        red_flag_symptoms_es=("dificultad para orinar", "palpitaciones intensas", "confusión en mayores de 65 años"),
        common_effects_es=("boca seca", "estreñimiento"),
    ),
    DrugEntry(
        inn_en="etoricoxib",
        inn_es="Etoricoxib",
        rxcui="307296",
        atc_code="M01AH05",
        therapeutic_class_es="Antiinflamatorio selectivo COX-2 (AINE)",
        aliases=("etoricoxib", "arcoxia", "exxiv", "torixib"),
        red_flag_symptoms_es=("subida importante de presión arterial", "hinchazón de piernas", "dolor de pecho"),
        common_effects_es=("retención leve de líquidos", "molestia estomacal"),
    ),
    DrugEntry(
        inn_en="nimesulide",
        inn_es="Nimesulida",
        rxcui="53694",
        atc_code="M01AX17",
        therapeutic_class_es="Antiinflamatorio no esteroideo (AINE)",
        aliases=("nimesulida", "nimesulide", "mesulid", "severin", "ainex"),
        red_flag_symptoms_es=("color amarillento en piel u ojos u orina muy oscura (alerta hepática)", "heces negras"),
        common_effects_es=("malestar gástrico", "náuseas"),
    ),
    DrugEntry(
        inn_en="ramipril",
        inn_es="Ramipril",
        rxcui="35296",
        atc_code="C09AA05",
        therapeutic_class_es="Antihipertensivo / Protector cardíaco (IECA)",
        aliases=("ramipril", "acovil", "altace", "tritace"),
        red_flag_symptoms_es=("hinchazón súbita de labios, lengua o garganta (angioedema — URGENCIAS)", "mareo intenso"),
        common_effects_es=("tos seca persistente", "mareo leve al levantarse"),
    ),
    DrugEntry(
        inn_en="candesartan",
        inn_es="Candesartán",
        rxcui="214354",
        atc_code="C09CA06",
        therapeutic_class_es="Antihipertensivo / Protector renal (ARA-II)",
        aliases=("candesartan", "atacand", "blopress", "parapres", "blostar"),
        red_flag_symptoms_es=("mareo intenso con desmayo", "hinchazón de cara o lengua"),
        common_effects_es=("mareo leve inicial",),
    ),
    DrugEntry(
        inn_en="telmisartan",
        inn_es="Telmisartán",
        rxcui="73494",
        atc_code="C09CA07",
        therapeutic_class_es="Antihipertensivo / Protector renal (ARA-II)",
        aliases=("telmisartan", "micardis", "pritor", "kinzalmono"),
        red_flag_symptoms_es=("mareo severo", "disminución marcada de orina"),
        common_effects_es=("mareo leve al ponerse de pie",),
    ),
    DrugEntry(
        inn_en="carvedilol",
        inn_es="Carvedilol",
        rxcui="20352",
        atc_code="C07AG02",
        therapeutic_class_es="Betabloqueante (corazón y presión)",
        aliases=("carvedilol", "coropres", "dilatrend", "coreg", "carvedil"),
        red_flag_symptoms_es=("pulso muy lento con desmayo", "falta de aire o silbidos en el pecho"),
        common_effects_es=("cansancio inicial", "mareo al levantarse", "manos frías"),
        practical_tips_es=("Tomar con alimentos para reducir mareos; nunca suspender de golpe.",),
    ),
    DrugEntry(
        inn_en="nebivolol",
        inn_es="Nebivolol",
        rxcui="31555",
        atc_code="C07AB12",
        therapeutic_class_es="Betabloqueante selectivo (presión y corazón)",
        aliases=("nebivolol", "lobivon", "silostar", "nebilet"),
        red_flag_symptoms_es=("pulso muy lento con mareo", "falta de aire marcada"),
        common_effects_es=("fatiga leve", "dolor de cabeza"),
    ),
    DrugEntry(
        inn_en="atenolol",
        inn_es="Atenolol",
        rxcui="1202",
        atc_code="C07AB03",
        therapeutic_class_es="Betabloqueante (presión y ritmo cardíaco)",
        aliases=("atenolol", "tenormin", "blokium"),
        red_flag_symptoms_es=("pulso muy lento (<50 lpm) con mareo o desmayo", "dificultad respiratoria"),
        common_effects_es=("cansancio", "manos y pies fríos"),
    ),
    DrugEntry(
        inn_en="indapamide",
        inn_es="Indapamida",
        rxcui="5764",
        atc_code="C03BA11",
        therapeutic_class_es="Diurético antihipertensivo tipo tiazida",
        aliases=("indapamida", "indapamide", "tertensif", "natrilix"),
        red_flag_symptoms_es=("calambres intensos o debilidad por potasio/sodio bajo", "mareo con desmayo"),
        common_effects_es=("aumento suave de orina en la mañana",),
    ),
    DrugEntry(
        inn_en="torasemide",
        inn_es="Torasemida",
        rxcui="38413",
        atc_code="C03CA04",
        therapeutic_class_es="Diurético de asa (retención de líquidos y presión)",
        aliases=("torasemida", "torsemide", "dilutol", "sutril", "isodiur"),
        red_flag_symptoms_es=("mareo intenso", "calambres musculares fuertes", "deshidratación"),
        common_effects_es=("necesidad frecuente de orinar",),
    ),
    DrugEntry(
        inn_en="dabigatran",
        inn_es="Dabigatrán",
        rxcui="1037042",
        atc_code="B01AE07",
        therapeutic_class_es="Anticoagulante oral directo (ACOD)",
        aliases=("dabigatran", "pradaxa"),
        red_flag_symptoms_es=("sangrado que no cede", "heces negras o con sangre", "orina roja"),
        common_effects_es=("acidez o molestia digestiva", "moretones más fáciles"),
        practical_tips_es=("NO abrir ni vaciar las cápsulas (aumenta el riesgo de sangrado) y guardar en su envase original.",),
    ),
    DrugEntry(
        inn_en="ticagrelor",
        inn_es="Ticagrelor",
        rxcui="1116632",
        atc_code="B01AC24",
        therapeutic_class_es="Antiagregante plaquetario (stent / infarto)",
        aliases=("ticagrelor", "brilique", "brilinta"),
        red_flag_symptoms_es=("sangrado abundante", "heces negras", "falta de aire persistente"),
        common_effects_es=("sensación transitoria de falta de aire leve", "moretones fáciles"),
        practical_tips_es=("NUNCA suspender por tu cuenta tras un stent o infarto; dosis de aspirina concomitante debe ser ≤100 mg/día.",),
    ),
    DrugEntry(
        inn_en="sacubitril/valsartan",
        inn_es="Sacubitrilo / Valsartán",
        rxcui="1656328",
        atc_code="C09DX04",
        therapeutic_class_es="Protector de insuficiencia cardíaca (ARNI)",
        aliases=("sacubitrilo valsartan", "sacubitril valsartan", "entresto", "neparvis"),
        red_flag_symptoms_es=("hinchazón de labios, lengua o garganta (angioedema — URGENCIAS)", "mareo intenso por presión baja"),
        common_effects_es=("presión arterial algo más baja", "mareo leve"),
        practical_tips_es=("NUNCA combinar con enalapril ni ramipril (requiere 36 horas de lavado obligatorio entre ambos).",),
    ),
    DrugEntry(
        inn_en="semaglutide",
        inn_es="Semaglutida",
        rxcui="1991302",
        atc_code="A10BJ06",
        therapeutic_class_es="Análogo GLP-1 (diabetes tipo 2 / control metabólico)",
        aliases=("semaglutida", "semaglutide", "ozempic", "rybelsus", "wegovy"),
        red_flag_symptoms_es=("dolor abdominal superior intenso y persistente (pancreatitis)", "vómitos persistentes con deshidratación"),
        common_effects_es=("náuseas iniciales", "sensación rápida de saciedad", "estreñimiento o diarrea leve"),
        practical_tips_es=("Si es oral (Rybelsus): tomar en ayunas con un sorbo pequeño de agua y esperar 30 min antes de comer u otros remedios.",),
    ),
    DrugEntry(
        inn_en="sitagliptin",
        inn_es="Sitagliptina",
        rxcui="593411",
        atc_code="A10BH01",
        therapeutic_class_es="Antidiabético oral (inhibidor DPP-4)",
        aliases=("sitagliptina", "sitagliptin", "januvia", "tesavel", "xelevia"),
        red_flag_symptoms_es=("dolor abdominal severo persistente", "reacción cutánea intensa"),
        common_effects_es=("generalmente muy bien tolerada",),
    ),
    DrugEntry(
        inn_en="linagliptin",
        inn_es="Linagliptina",
        rxcui="1100699",
        atc_code="A10BH05",
        therapeutic_class_es="Antidiabético oral (inhibidor DPP-4, seguro en riñón)",
        aliases=("linagliptina", "linagliptin", "trayenta", "trajenta"),
        red_flag_symptoms_es=("dolor abdominal intenso", "ampollas en la piel"),
        common_effects_es=("generalmente muy bien tolerada",),
    ),
    DrugEntry(
        inn_en="vildagliptin",
        inn_es="Vildagliptina",
        rxcui="596554",
        atc_code="A10BH02",
        therapeutic_class_es="Antidiabético oral (inhibidor DPP-4)",
        aliases=("vildagliptina", "vildagliptin", "galvus", "jalra"),
        red_flag_symptoms_es=("color amarillento en piel u ojos (control hepático)", "dolor abdominal fuerte"),
        common_effects_es=("mareo leve",),
    ),
    DrugEntry(
        inn_en="zopiclone",
        inn_es="Zopiclona (o Eszopiclona)",
        rxcui="40254",
        atc_code="N05CF01",
        therapeutic_class_es="Hipnótico no benzodiacepínico (sueño)",
        aliases=("zopiclona", "eszopiclona", "zopiclone", "eszopiclone", "imovane", "limovan", "zopicalma", "dormil"),
        red_flag_symptoms_es=("caídas nocturnas o confusión", "somnolencia intensa al día siguiente"),
        common_effects_es=("sabor metálico/amargo en la boca al despertar", "boca seca"),
        practical_tips_es=("Tomar justo al acostarse y nunca mezclar con alcohol; evitar uso prolongado sin revisión.",),
    ),
    DrugEntry(
        inn_en="bromazepam",
        inn_es="Bromazepam",
        rxcui="1749",
        atc_code="N05BA08",
        therapeutic_class_es="Ansiolítico benzodiacepina",
        aliases=("bromazepam", "lexatin", "lexotanil", "octanyl"),
        red_flag_symptoms_es=("sedación extrema", "caídas o confusión", "dificultad respiratoria con opioides/alcohol"),
        common_effects_es=("somnolencia", "lentitud de reflejos"),
        practical_tips_es=("Nunca suspender de golpe tras uso prolongado; conversar reducción gradual con tu médico.",),
    ),
    DrugEntry(
        inn_en="haloperidol",
        inn_es="Haloperidol",
        rxcui="5093",
        atc_code="N05AD01",
        therapeutic_class_es="Antipsicótico típico",
        aliases=("haloperidol", "haldol"),
        red_flag_symptoms_es=("rigidez muscular intensa con fiebre", "palpitaciones o desmayo (alerta QT)", "movimientos involuntarios"),
        common_effects_es=("somnolencia", "rigidez leve o temblor", "boca seca"),
    ),
    DrugEntry(
        inn_en="olanzapine",
        inn_es="Olanzapina",
        rxcui="61381",
        atc_code="N05AH03",
        therapeutic_class_es="Antipsicótico atípico",
        aliases=("olanzapina", "olanzapine", "zyprexa"),
        red_flag_symptoms_es=("mareo intenso con caídas", "sedación excesiva", "subida rápida de azúcar"),
        common_effects_es=("somnolencia", "aumento de apetito/peso", "boca seca"),
    ),
    DrugEntry(
        inn_en="aripiprazole",
        inn_es="Aripiprazol",
        rxcui="89013",
        atc_code="N05AX12",
        therapeutic_class_es="Antipsicótico atípico / Estabilizador",
        aliases=("aripiprazol", "aripiprazole", "abilify"),
        red_flag_symptoms_es=("inquietud motora intolerable (acatisia)", "rigidez con fiebre"),
        common_effects_es=("inquietud leve", "insomnio o somnolencia", "náuseas iniciales"),
    ),
    DrugEntry(
        inn_en="levodopa",
        inn_es="Levodopa (con Carbidopa / Benserazida)",
        rxcui="6375",
        atc_code="N04BA02",
        therapeutic_class_es="Antiparkinsoniano dopaminérgico",
        aliases=("levodopa", "sinemet", "madopar", "prolopa", "levodopa carbidopa", "levodopa/carbidopa", "carbidopa/levodopa", "levodopa benserazida", "levodopa/benserazida"),
        red_flag_symptoms_es=("confusión o alucinaciones nuevas", "mareo severo al ponerse de pie"),
        common_effects_es=("náuseas iniciales", "orina algo más oscura (inofensivo)"),
        practical_tips_es=("Separar de comidas muy ricas en proteínas y suplementos de hierro; NUNCA suspender bruscamente.",),
    ),
    DrugEntry(
        inn_en="donepezil",
        inn_es="Donepezilo",
        rxcui="135447",
        atc_code="N06DA02",
        therapeutic_class_es="Medicamento para memoria / demencia",
        aliases=("donepezilo", "donepezil", "aricept", "eranz"),
        red_flag_symptoms_es=("desmayo o pulso muy lento", "náuseas/vómitos severos"),
        common_effects_es=("náuseas leves", "sueños vívidos", "diarrea leve"),
    ),
    DrugEntry(
        inn_en="memantine",
        inn_es="Memantina",
        rxcui="6719",
        atc_code="N06DX01",
        therapeutic_class_es="Medicamento para memoria / demencia",
        aliases=("memantina", "memantine", "ebixa", "axura", "eutebrol", "akatinol"),
        red_flag_symptoms_es=("agitación intensa o confusión súbita",),
        common_effects_es=("mareo leve", "dolor de cabeza", "estreñimiento"),
    ),
    DrugEntry(
        inn_en="montelukast",
        inn_es="Montelukast",
        rxcui="88249",
        atc_code="R03DC03",
        therapeutic_class_es="Preventivo de asma y rinitis alérgica",
        aliases=("montelukast", "singulair", "lukair", "montelair"),
        red_flag_symptoms_es=("cambios bruscos de ánimo, pesadillas intensas o agitación (advertencia FDA)",),
        common_effects_es=("dolor de cabeza leve",),
    ),
    DrugEntry(
        inn_en="bilastine",
        inn_es="Bilastina",
        rxcui="1313507",
        atc_code="R06AX29",
        therapeutic_class_es="Antihistamínico no sedante (alergias)",
        aliases=("bilastina", "bilastine", "bilaxten", "ibis", "olasol"),
        red_flag_symptoms_es=("reacción alérgica rara",),
        common_effects_es=("dolor de cabeza leve",),
        practical_tips_es=("Tomar 1 hora antes o 2 horas después de comer o beber jugos de fruta (los alimentos reducen su absorción).",),
    ),
    DrugEntry(
        inn_en="chlorpheniramine",
        inn_es="Clorfenamina (Clorfeniramina)",
        rxcui="2400",
        atc_code="R06AB04",
        therapeutic_class_es="Antihistamínico sedante de 1.ª generación",
        aliases=("clorfenamina", "clorfeniramina", "chlorpheniramine", "clorprimeton"),
        red_flag_symptoms_es=("confusión o caídas en mayores de 65 años", "retención urinaria"),
        common_effects_es=("somnolencia marcada", "boca seca"),
    ),
    DrugEntry(
        inn_en="cefadroxil",
        inn_es="Cefadroxilo",
        rxcui="2177",
        atc_code="J01DB05",
        therapeutic_class_es="Antibiótico cefalosporina (1.ª generación)",
        aliases=("cefadroxilo", "cefadroxil", "duracef", "cefabiotic"),
        red_flag_symptoms_es=("sarpullido con picazón o dificultad para respirar", "diarrea acuosa intensa"),
        common_effects_es=("molestia estomacal leve",),
    ),
    DrugEntry(
        inn_en="cephalexin",
        inn_es="Cefalexina",
        rxcui="2231",
        atc_code="J01DB01",
        therapeutic_class_es="Antibiótico cefalosporina (1.ª generación)",
        aliases=("cefalexina", "cephalexin", "keflex", "ceporin", "cefalomicina"),
        red_flag_symptoms_es=("reacción alérgica cutánea o hinchazón", "diarrea intensa"),
        common_effects_es=("náuseas leves", "diarrea leve"),
    ),
    DrugEntry(
        inn_en="clindamycin",
        inn_es="Clindamicina",
        rxcui="2582",
        atc_code="J01FF01",
        therapeutic_class_es="Antibiótico lincosamida (infecciones dentales/piel)",
        aliases=("clindamicina", "clindamycin", "dalacin"),
        red_flag_symptoms_es=("diarrea líquida frecuente con fiebre o dolor abdominal (riesgo C. difficile)",),
        common_effects_es=("diarrea leve", "sabor metálico"),
        practical_tips_es=("Tomar con un vaso grande de agua y no acostarse inmediatamente (evita irritación del esófago).",),
    ),
    DrugEntry(
        inn_en="fosfomycin",
        inn_es="Fosfomicina",
        rxcui="4550",
        atc_code="J01XX01",
        therapeutic_class_es="Antibiótico urinario (dosis única/corta)",
        aliases=("fosfomicina", "fosfomycin", "monurol", "fosfocina"),
        red_flag_symptoms_es=("reacción alérgica", "diarrea intensa persistente"),
        common_effects_es=("diarrea leve pasajera", "náuseas"),
        practical_tips_es=("Disolver el sobre en agua y tomar con el estómago vacío, idealmente antes de dormir tras vaciar la vejiga.",),
    ),
    DrugEntry(
        inn_en="metoclopramide",
        inn_es="Metoclopramida",
        rxcui="6915",
        atc_code="A03FA01",
        therapeutic_class_es="Antiemético / Procinético (náuseas)",
        aliases=("metoclopramida", "metoclopramide", "primperan", "reliveran", "plasil", "carnotprim"),
        red_flag_symptoms_es=("movimientos involuntarios de cuello, cara o lengua (distonía)", "rigidez o temblor"),
        common_effects_es=("somnolencia", "inquietud"),
        practical_tips_es=("Limitar a uso corto (máximo 5 días según EMA/AEMPS) para evitar efectos neurológicos.",),
    ),
    DrugEntry(
        inn_en="dexamethasone",
        inn_es="Dexametasona",
        rxcui="3264",
        atc_code="H02AB02",
        therapeutic_class_es="Corticoide sistémico potente",
        aliases=("dexametasona", "dexamethasone", "fortecortin", "decadron", "dexacort"),
        red_flag_symptoms_es=("heces negras", "subida muy alta de azúcar", "agitación o confusión"),
        common_effects_es=("insomnio", "aumento de apetito", "acidez"),
    ),
    DrugEntry(
        inn_en="sildenafil",
        inn_es="Sildenafilo",
        rxcui="136411",
        atc_code="G04BE03",
        therapeutic_class_es="Inhibidor PDE-5 (disfunción eréctil / HTP)",
        aliases=("sildenafilo", "sildenafil", "viagra", "lifter", "magnus", "vizarsin"),
        red_flag_symptoms_es=("bajada brusca de presión con desmayo", "dolor de pecho", "pérdida súbita de visión o audición"),
        common_effects_es=("dolor de cabeza", "enrojecimiento facial", "congestión nasal"),
        practical_tips_es=("NUNCA combinar con nitratos (nitroglicerina, isosorbide) por riesgo de hipotensión grave.",),
    ),
    # --- SNS Spain / AEMPS Biomarker Drugs ---
    DrugEntry(
        inn_en="abacavir",
        inn_es="Abacavir",
        rxcui="190521",
        atc_code="J05AF06",
        therapeutic_class_es="Antirretroviral (VIH)",
        aliases=("abacavir", "ziagen", "kivexa"),
        red_flag_symptoms_es=("fiebre con sarpullido, dolor muscular o dificultad respiratoria (hipersensibilidad — URGENCIAS)",),
        common_effects_es=("náuseas leves", "dolor de cabeza"),
    ),
    DrugEntry(
        inn_en="irinotecan",
        inn_es="Irinotecán",
        rxcui="51499",
        atc_code="L01CE02",
        therapeutic_class_es="Antineoplásico oncológico",
        aliases=("irinotecan", "campto", "camptosar"),
        red_flag_symptoms_es=("diarrea líquida intensa o tardía", "fiebre (riesgo de neutropenia febril — URGENCIAS)"),
        common_effects_es=("náuseas", "fatiga"),
    ),
    DrugEntry(
        inn_en="atazanavir",
        inn_es="Atazanavir",
        rxcui="343047",
        atc_code="J05AE08",
        therapeutic_class_es="Antirretroviral inhibidor de proteasa (VIH)",
        aliases=("atazanavir", "reyataz"),
        red_flag_symptoms_es=("sarpullido severo", "cálculos renales o dolor lumbar intenso"),
        common_effects_es=("coloración amarillenta leve de ojos por bilirrubina indirecta",),
    ),
    DrugEntry(
        inn_en="efavirenz",
        inn_es="Efavirenz",
        rxcui="195085",
        atc_code="J05AG03",
        therapeutic_class_es="Antirretroviral NNRTI (VIH)",
        aliases=("efavirenz", "sustiva", "stocrin", "atripla"),
        red_flag_symptoms_es=("cambios graves del ánimo o confusión", "sarpullido severo"),
        common_effects_es=("mareos nocturnos", "sueños vívidos las primeras semanas"),
    ),
    DrugEntry(
        inn_en="primaquine",
        inn_es="Primaquina",
        rxcui="8686",
        atc_code="P01BA03",
        therapeutic_class_es="Antipalúdico (malaria)",
        aliases=("primaquina", "primaquine"),
        red_flag_symptoms_es=("orina oscura color cola, palidez o color amarillo (hemólisis G6PD — URGENCIAS)",),
        common_effects_es=("molestia estomacal leve",),
    ),
    DrugEntry(
        inn_en="dapsone",
        inn_es="Dapsona",
        rxcui="3108",
        atc_code="J04BA02",
        therapeutic_class_es="Antibacteriano / Dermatológico sulfona",
        aliases=("dapsona", "dapsone", "sulfona"),
        red_flag_symptoms_es=("orina oscura, fatiga súbita o labios azulados (hemólisis / metahemoglobinemia — URGENCIAS)",),
        common_effects_es=("náuseas leves",),
    ),
    DrugEntry(
        inn_en="gentamicin",
        inn_es="Gentamicina",
        rxcui="1596450",
        atc_code="J01GB03",
        therapeutic_class_es="Antibiótico aminoglucósido",
        aliases=("gentamicina", "gentamicin", "gentalyn", "garamicina"),
        red_flag_symptoms_es=("zumbido de oídos, pérdida de audición o vértigo (ototoxicidad)", "disminución de orina"),
        common_effects_es=("dolor local en aplicación inyectable",),
    ),
    DrugEntry(
        inn_en="amikacin",
        inn_es="Amikacina",
        rxcui="641",
        atc_code="J01GB06",
        therapeutic_class_es="Antibiótico aminoglucósido",
        aliases=("amikacina", "amikacin", "biclin", "amikin"),
        red_flag_symptoms_es=("zumbido de oídos, pérdida auditiva o mareo", "baja producción de orina"),
        common_effects_es=("molestia en sitio de inyección",),
    ),

    # --- v0.7.0 High-Frequency Real-World Catalog: Nitrates, Urology/ED, Cold/Flu, Urogyn, GLP-1 & Supplements ---
    DrugEntry(
        inn_en="isosorbide mononitrate",
        inn_es="Mononitrato de isosorbida (Nitrato)",
        rxcui="25120",
        atc_code="C01DA14",
        therapeutic_class_es="Nitrato antianginoso (cardiovascular)",
        aliases=("isosorbida", "mononitrato de isosorbida", "dinitrato de isosorbida", "isosorbide", "isordil", "elantan", "unoket", "coronur", "imonit", "nitrato"),
        red_flag_symptoms_es=(
            "mareo intenso, desmayo o caída brusca de la presión (CONTRAINDICADO con sildenafilo/tadalafilo)",
            "dolor de pecho que no cede",
        ),
        common_effects_es=("dolor de cabeza pulsátil al inicio", "rubor facial"),
        practical_tips_es=("NUNCA combinar con sildenafilo (Viagra) ni tadalafilo (Cialis): riesgo de colapso cardiovascular grave.",),
    ),
    DrugEntry(
        inn_en="nitroglycerin",
        inn_es="Nitroglicerina (Nitrato)",
        rxcui="4917",
        atc_code="C01DA02",
        therapeutic_class_es="Nitrato vasodilatador coronario",
        aliases=("nitroglicerina", "nitroglycerin", "cafinitrina", "solinitrina", "nitro-dur", "trinispray", "parche de nitroglicerina"),
        red_flag_symptoms_es=(
            "desmayo o hipotensión extrema (CONTRAINDICADO con sildenafilo/tadalafilo)",
            "dolor torácico persistente tras 1–2 dosis (llamar a emergencias)",
        ),
        common_effects_es=("dolor de cabeza", "mareo al incorporarse"),
        practical_tips_es=("NUNCA combinar con sildenafilo ni tadalafilo (esperar al menos 24–48 horas tras estos últimos).",),
    ),
    DrugEntry(
        inn_en="nicorandil",
        inn_es="Nicorandil",
        rxcui="31748",
        atc_code="C01DX16",
        therapeutic_class_es="Vasodilatador coronario (efecto nitrato)",
        aliases=("nicorandil", "ikorel"),
        red_flag_symptoms_es=("hipotensión severa con sildenafilo/tadalafilo", "úlceras bucales o gastrointestinales persistentes"),
        common_effects_es=("dolor de cabeza inicial", "mareo"),
    ),
    DrugEntry(
        inn_en="tadalafil",
        inn_es="Tadalafilo",
        rxcui="358263",
        atc_code="G04BE08",
        therapeutic_class_es="Inhibidor PDE-5 (disfunción eréctil / próstata)",
        aliases=("tadalafilo", "tadalafil", "cialis", "tadalafilo 5 mg", "tadalafilo 20 mg"),
        red_flag_symptoms_es=(
            "caída brusca de presión o desmayo (CONTRAINDICADO con nitratos por al menos 48 horas)",
            "dolor de pecho o erección >4 horas",
        ),
        common_effects_es=("dolor de cabeza", "rubor", "dolor lumbar leve", "congestión nasal"),
        practical_tips_es=("Su efecto dura hasta 36–48 horas: NUNCA usar nitratos (isosorbida/nitroglicerina) en las 48 horas siguientes.",),
    ),
    DrugEntry(
        inn_en="doxazosin",
        inn_es="Doxazosina",
        rxcui="49276",
        atc_code="C02CA04",
        therapeutic_class_es="Alfabloqueante (próstata / hipertensión)",
        aliases=("doxazosina", "doxazosin", "cardura", "carduran"),
        red_flag_symptoms_es=("desmayo o mareo intenso al ponerse de pie (especialmente en las primeras dosis o junto a sildenafilo/tadalafilo)",),
        common_effects_es=("mareo ortostático", "fatiga leve"),
        practical_tips_es=("Tomar por la noche al acostarse para reducir el riesgo de mareos o caídas.",),
    ),
    DrugEntry(
        inn_en="phenylephrine",
        inn_es="Fenilefrina (Descongestionante)",
        rxcui="8163",
        atc_code="R01BA03",
        therapeutic_class_es="Descongestionante simpaticomimético (antigripal)",
        aliases=("fenilefrina", "phenylephrine"),
        red_flag_symptoms_es=("subida de presión arterial", "palpitaciones, nerviosismo intenso o dificultad para orinar"),
        common_effects_es=("nerviosismo leve", "insomnio", "sequedad nasal"),
        practical_tips_es=("En personas con hipertensión, enfermedad cardíaca o próstata, preferir opciones sin descongestionante (paracetamol solo + lavado nasal salino).",),
    ),
    DrugEntry(
        inn_en="pseudoephedrine",
        inn_es="Pseudoefedrina (Descongestionante)",
        rxcui="8896",
        atc_code="R01BA02",
        therapeutic_class_es="Descongestionante simpaticomimético",
        aliases=("pseudoefedrina", "pseudoephedrine", "sudafed"),
        red_flag_symptoms_es=("crisis hipertensiva, palpitaciones o dolor de cabeza intenso", "retención urinaria"),
        common_effects_es=("insomnio", "temblor leve", "aumento del pulso"),
        practical_tips_es=("Evitar en hipertensión no controlada y antes de dormir.",),
    ),
    DrugEntry(
        inn_en="dextromethorphan",
        inn_es="Dextrometorfano (Antitusivo)",
        rxcui="3289",
        atc_code="R05DA09",
        therapeutic_class_es="Antitusivo (tos seca)",
        aliases=("dextrometorfano", "dextromethorphan", "romilar", "bisolvon antitusivo", "jarabe dextrometorfano"),
        red_flag_symptoms_es=("agitación, temblor, fiebre o confusión si se combina con antidepresivos ISRS/IRSN (riesgo serotoninérgico)",),
        common_effects_es=("somnolencia leve", "mareo"),
        practical_tips_es=("Solo para tos seca; evitar dosis altas y consultar antes si tomas antidepresivos (sertralina, fluoxetina, duloxetina, venlafaxina).",),
    ),
    DrugEntry(
        inn_en="caffeine",
        inn_es="Cafeína (en combinado)",
        rxcui="1886",
        atc_code="N06BC01",
        therapeutic_class_es="Estimulante adyuvante (antigripales / migraña)",
        aliases=("cafeina", "caffeine"),
        red_flag_symptoms_es=("palpitaciones marcadas, temblor o subida de presión si se suma a café/energéticas",),
        common_effects_es=("insomnio", "nerviosismo", "acidez"),
    ),
    DrugEntry(
        inn_en="ambroxol",
        inn_es="Ambroxol",
        rxcui="625",
        atc_code="R05CB06",
        therapeutic_class_es="Mucolítico (tos con flema)",
        aliases=("ambroxol", "mucosolvan", "mucosan", "dinobroxol"),
        red_flag_symptoms_es=("erupción cutánea grave o ampollas (muy raro; suspender y consultar)",),
        common_effects_es=("náuseas leves", "cambio leve del sabor"),
        practical_tips_es=("Acompañar con abundante agua durante el día; evitar junto a antitusivos que bloqueen la expulsión de flema.",),
    ),
    DrugEntry(
        inn_en="fexofenadine",
        inn_es="Fexofenadina",
        rxcui="87636",
        atc_code="R06AX26",
        therapeutic_class_es="Antihistamínico no sedante (2ª generación)",
        aliases=("fexofenadina", "fexofenadine", "allegra", "telfast", "fexofast"),
        red_flag_symptoms_es=("reacción alérgica paradójica (muy rara)",),
        common_effects_es=("dolor de cabeza leve", "escasa o nula somnolencia"),
        practical_tips_es=("Tomar con agua (evitar jugos de naranja, manzana o pomelo porque reducen su absorción).",),
    ),
    DrugEntry(
        inn_en="desloratadine",
        inn_es="Desloratadina",
        rxcui="221078",
        atc_code="R06AX27",
        therapeutic_class_es="Antihistamínico no sedante (2ª generación)",
        aliases=("desloratadina", "desloratadine", "aerius", "azomyr", "desalex", "neoclarityn"),
        red_flag_symptoms_es=("palpitaciones o alergia severa (muy rara)",),
        common_effects_es=("boca ligeramente seca", "fatiga leve"),
    ),
    DrugEntry(
        inn_en="phenazopyridine",
        inn_es="Fenazopiridina",
        rxcui="8120",
        atc_code="G04BX06",
        therapeutic_class_es="Analgésico urinario (alivio de ardor al orinar)",
        aliases=("fenazopiridina", "phenazopyridine", "pirimir", "pyridium", "uroanalgesico", "urobas", "azogen"),
        red_flag_symptoms_es=(
            "piel u ojos amarillos, falta de aire o palidez (descartar toxicidad hepática/metahemoglobinemia o déficit G6PD)",
            "fiebre o dolor lumbar (indica que el antibiótico no basta o la infección subió al riñón)",
        ),
        common_effects_es=("orina color naranja/rojizo intenso (esperado e inofensivo; puede manchar ropa y lentes de contacto)",),
        practical_tips_es=("Solo alivia el ardor (NO cura la infección): usar máximo 2 días mientras inicia efecto el antibiótico y tomar después de comer.",),
    ),
    DrugEntry(
        inn_en="clotrimazole",
        inn_es="Clotrimazol (Antifúngico tópico/vaginal)",
        rxcui="2623",
        atc_code="G01AF02",
        therapeutic_class_es="Antifúngico local (candidiasis)",
        aliases=("clotrimazol", "clotrimazole", "canesten", "gine-canesten", "ginecanesten", "ovulos de clotrimazol"),
        red_flag_symptoms_es=("irritación intensa o falta de mejoría tras 7 días",),
        common_effects_es=("ardor local leve transitorio",),
        practical_tips_es=("No interactúa con medicamentos orales ni anticonceptivos; los óvulos/cremas pueden debilitar preservativos de látex durante su uso.",),
    ),
    DrugEntry(
        inn_en="sumatriptan",
        inn_es="Sumatriptán",
        rxcui="37418",
        atc_code="N02CC01",
        therapeutic_class_es="Triptán antimigrañoso",
        aliases=("sumatriptan", "sumatriptán", "imigran", "imigran neo", "migranol triptan"),
        red_flag_symptoms_es=(
            "opresión fuerte en el pecho, cuello o mandíbula",
            "agitación, sudoración o temblor si se combina con antidepresivos ISRS/IRSN",
        ),
        common_effects_es=("hormigueo pasajero", "sensación de calor o pesadez leve"),
        practical_tips_es=("NUNCA combinar el mismo día (separar ≥24 h) con ergotamina/Migranol por riesgo de vasoespasmo grave.",),
    ),
    DrugEntry(
        inn_en="almagate",
        inn_es="Almagato / Antiácido (Al-Mg)",
        rxcui="1029441",
        atc_code="A02AD01",
        therapeutic_class_es="Antiácido de acción rápida",
        aliases=("almagato", "almax", "almax forte", "mylanta", "maalox", "antiacido", "hidroxido de aluminio y magnesio"),
        red_flag_symptoms_es=("acidez persistente >2 semanas, dificultad para tragar o heces negras",),
        common_effects_es=("cambio leve en la consistencia de las heces",),
        practical_tips_es=("Separar al menos 2 horas (4 horas en levotiroxina) de antibióticos, hierro y levotiroxina para no bloquear su absorción.",),
    ),
    DrugEntry(
        inn_en="tirzepatide",
        inn_es="Tirzepatida (GLP-1 / GIP)",
        rxcui="2601723",
        atc_code="A10BX16",
        therapeutic_class_es="Agonista dual GIP/GLP-1 inyectable semanal",
        aliases=("tirzepatida", "tirzepatide", "mounjaro", "zepbound"),
        red_flag_symptoms_es=(
            "dolor abdominal superior muy intenso y persistente con vómitos (descartar pancreatitis)",
            "vómitos intensos con deshidratación o boca muy seca",
        ),
        common_effects_es=("náuseas al iniciar o subir dosis", "saciedad rápida", "estreñimiento o diarrea leve"),
        practical_tips_es=("Inyección semanal; retrasa el vaciamiento gástrico y puede reducir la eficacia de anticonceptivos orales durante 4 semanas tras iniciar o subir dosis (usar método de respaldo).",),
    ),
    DrugEntry(
        inn_en="liraglutide",
        inn_es="Liraglutida (GLP-1)",
        rxcui="475968",
        atc_code="A10BJ02",
        therapeutic_class_es="Agonista GLP-1 inyectable diario",
        aliases=("liraglutida", "liraglutide", "saxenda", "victoza"),
        red_flag_symptoms_es=("dolor abdominal severo irradiado a espalda (pancreatitis)", "deshidratación por vómitos repetidos"),
        common_effects_es=("náuseas iniciales", "saciedad precoz", "malestar gástrico leve"),
    ),
    DrugEntry(
        inn_en="budesonide",
        inn_es="Budesonida (Inhalador / Corticoide)",
        rxcui="19831",
        atc_code="R03BA02",
        therapeutic_class_es="Corticoide inhalado de mantenimiento (asma / EPOC)",
        aliases=("budesonida", "budesonide", "pulmicort", "rhinocort", "micolide"),
        red_flag_symptoms_es=("falta de aire aguda (no es inhalador de rescate)", "placas blancas en la boca (candidiasis oral)"),
        common_effects_es=("ronquera leve", "irritación de garganta"),
        practical_tips_es=("Enjuagarse la boca con agua y escupir después de cada inhalación previene hongos y ronquera.",),
    ),
    DrugEntry(
        inn_en="folic acid",
        inn_es="Ácido fólico (Vitamina B9)",
        rxcui="4511",
        atc_code="B03BB01",
        therapeutic_class_es="Vitamina esencial (embarazo / anemia / metotrexato)",
        aliases=("acido folico", "ácido fólico", "folic acid", "folato", "acfol", "folisanin"),
        red_flag_symptoms_es=("reacción alérgica (muy rara)",),
        common_effects_es=("muy bien tolerado",),
        practical_tips_es=("Clave en embarazo y como protector junto a metotrexato semanal (en metotrexato se toma en días distintos según pauta médica).",),
    ),
    DrugEntry(
        inn_en="melatonin",
        inn_es="Melatonina (Suplemento)",
        rxcui="6711",
        atc_code="N05CH01",
        therapeutic_class_es="Suplemento regulador del sueño",
        aliases=("melatonina", "melatonin", "circadin", "aquilea sueno"),
        red_flag_symptoms_es=("somnolencia excesiva al día siguiente si se suma a benzodiacepinas o sedantes",),
        common_effects_es=("sueño matutino leve", "sueños vívidos"),
        practical_tips_es=("Tomar 30–60 min antes de dormir con luz tenue; aunque es suplemento, suma somnolencia con sedantes y puede elevar ligeramente el INR con warfarina.",),
    ),
    DrugEntry(
        inn_en="magnesium",
        inn_es="Magnesio (Suplemento)",
        rxcui="6574",
        atc_code="A12CC",
        therapeutic_class_es="Suplemento mineral",
        aliases=("magnesio", "magnesium", "citrato de magnesio", "cloruro de magnesio", "bisglicinato de magnesio", "oxido de magnesio"),
        red_flag_symptoms_es=("diarrea persistente o debilidad muscular (precaución especial si tienes insuficiencia renal)",),
        common_effects_es=("deposiciones más blandas",),
        practical_tips_es=("Separar al menos 2 horas (4 horas con levotiroxina) de antibióticos tetraciclinas/quinolonas y levotiroxina para que no se bloqueen en el estómago.",),
    ),
    DrugEntry(
        inn_en="st johns wort",
        inn_es="Hierba de San Juan (Hipérico · Natural)",
        rxcui="226713",
        atc_code="N06AX25",
        therapeutic_class_es="Planta medicinal / suplemento (inductor CYP3A4 y serotoninérgico)",
        aliases=("hierba de san juan", "hiperico", "hipérico", "st johns wort", "st john's wort", "hypericum", "hypericum perforatum"),
        red_flag_symptoms_es=(
            "agitación, sudoración, fiebre o temblor con antidepresivos (síndrome serotoninérgico)",
            "pérdida de efecto de anticonceptivos, anticoagulantes, clonazepam o inmunosupresores",
        ),
        common_effects_es=("fotosensibilidad", "sequedad bucal"),
        practical_tips_es=("Aunque es natural, es uno de los productos con MÁS interacciones graves documentadas: evitar con antidepresivos, anticonceptivos y anticoagulantes.",),
    ),
    DrugEntry(
        inn_en="cannabidiol",
        inn_es="CBD / Cannabidiol (Suplemento)",
        rxcui="2045371",
        atc_code="N03AX24",
        therapeutic_class_es="Cannabinoide / suplemento (inhibidor CYP2C19 y CYP3A4)",
        aliases=("cbd", "cannabidiol", "aceite de cbd", "gotas de cbd"),
        red_flag_symptoms_es=(
            "somnolencia intensa o caídas junto a benzodiacepinas/sedantes",
            "sangrado con warfarina/Sintrom o pérdida de activación de clopidogrel",
        ),
        common_effects_es=("somnolencia", "boca seca", "diarrea leve"),
        practical_tips_es=("El CBD inhibe enzimas hepáticas (CYP2C19/CYP3A4): informar siempre al médico si tomas antidepresivos, benzodiacepinas, anticoagulantes o clopidogrel.",),
    ),
    DrugEntry(
        inn_en="valerian",
        inn_es="Valeriana (Natural)",
        rxcui="236391",
        atc_code="N05CM09",
        therapeutic_class_es="Planta medicinal relajante",
        aliases=("valeriana", "valerian", "pasiflora", "melisa", "tila", "gotas de valeriana"),
        red_flag_symptoms_es=("somnolencia excesiva, mareos o caídas si se combina con benzodiacepinas, zolpidem o alcohol",),
        common_effects_es=("sueño matutino leve",),
    ),
    DrugEntry(
        inn_en="omega 3",
        inn_es="Omega-3 / Aceite de pescado (Suplemento)",
        rxcui="7624",
        atc_code="C10AX06",
        therapeutic_class_es="Suplemento de ácidos grasos",
        aliases=("omega 3", "omega-3", "omega3", "aceite de pescado"),
        red_flag_symptoms_es=("moretones frecuentes si se usa en dosis altas (>3 g/día) junto a anticoagulantes",),
        common_effects_es=("regusto a pescado", "malestar gástrico leve"),
    ),
    DrugEntry(
        inn_en="ashwagandha",
        inn_es="Ashwagandha (Natural)",
        rxcui=None,
        atc_code="V03AX",
        therapeutic_class_es="Planta adaptógena / suplemento",
        aliases=("ashwagandha", "withania somnifera"),
        red_flag_symptoms_es=("palpitaciones o nerviosismo en hipertiroidismo/levotiroxina", "piel amarilla o fatiga severa (casos raros de daño hepático)"),
        common_effects_es=("somnolencia leve", "molestia digestiva"),
        practical_tips_es=("Precaución si tomas levotiroxina (puede alterar TSH), sedantes o inmunosupresores.",),
    ),
    DrugEntry(
        inn_en="zinc",
        inn_es="Zinc (Suplemento)",
        rxcui="11420",
        atc_code="A12CB",
        therapeutic_class_es="Suplemento mineral",
        aliases=("zinc", "sulfato de zinc", "gluconato de zinc"),
        red_flag_symptoms_es=("náuseas intensas si se toma en ayunas",),
        common_effects_es=("malestar gástrico leve", "sabor metálico"),
        practical_tips_es=("Tomar con comida y separar 2 horas de antibióticos (tetraciclinas/quinolonas) y hierro.",),
    ),
    # --- v0.8.0 Empirical High-Volume ES/LATAM Outpatient & High-Concomitance Expansion ---
    DrugEntry(
        inn_en="propranolol",
        inn_es="Propranolol",
        rxcui="8787",
        atc_code="C07AA05",
        therapeutic_class_es="Betabloqueante no selectivo (migraña, temblor, ansiedad, corazón)",
        aliases=("propranolol", "sumial", "inderal", "propalol"),
        red_flag_symptoms_es=("pulso muy lento o desmayo", "silbidos en el pecho / broncoespasmo en asma"),
        common_effects_es=("manos/pies fríos", "cansancio leve", "sueños vívidos"),
        practical_tips_es=("NUNCA suspender de golpe; contraindicado generalmente en asma bronquial.",),
    ),
    DrugEntry(
        inn_en="diltiazem",
        inn_es="Diltiazem",
        rxcui="3443",
        atc_code="C08DB01",
        therapeutic_class_es="Calcioantagonista no dihidropiridínico (inhibidor CYP3A4)",
        aliases=("diltiazem", "masdil", "dinisor", "coramil", "tilazem", "angiotrofin", "incorbis"),
        red_flag_symptoms_es=("pulso muy lento (<50 lpm)", "mareo intenso o desmayo", "hinchazón importante de tobillos"),
        common_effects_es=("estreñimiento", "hinchazón leve de pies", "dolor de cabeza"),
        practical_tips_es=("Inhibe CYP3A4: avisar siempre si tomas estatinas (simvastatina máx. 10 mg), anticoagulantes o colchicina.",),
    ),
    DrugEntry(
        inn_en="verapamil",
        inn_es="Verapamilo",
        rxcui="11170",
        atc_code="C08DA01",
        therapeutic_class_es="Calcioantagonista no dihidropiridínico (inhibidor CYP3A4 y P-gp)",
        aliases=("verapamilo", "verapamil", "manidon", "isoptin", "veracor"),
        red_flag_symptoms_es=("pulso muy lento o bloqueo cardíaco", "mareo severo", "estreñimiento intenso"),
        common_effects_es=("estreñimiento frecuente", "hinchazón leve de tobillos"),
        practical_tips_es=("Inhibe CYP3A4 y P-gp: vigilar cruces con betabloqueantes, digoxina, dabigatrán/DOACs y simvastatina.",),
    ),
    DrugEntry(
        inn_en="chlorthalidone",
        inn_es="Clortalidona",
        rxcui="2409",
        atc_code="C03BA04",
        therapeutic_class_es="Diurético tiazídico de acción prolongada",
        aliases=("clortalidona", "chlorthalidone", "higrotona", "hygroton"),
        red_flag_symptoms_es=("calambres intensos o debilidad (potasio/sodio bajos)", "mareo al levantarse", "brote de gota"),
        common_effects_es=("aumento de ganas de orinar", "sequedad bucal"),
        practical_tips_es=("Tomar por la mañana para evitar ir al baño de noche; vigilar hidratación en días de calor o diarrea.",),
    ),
    DrugEntry(
        inn_en="eplerenone",
        inn_es="Eplerenona",
        rxcui="298869",
        atc_code="C03DA04",
        therapeutic_class_es="Diurético ahorrador de potasio (antagonista aldosterona)",
        aliases=("eplerenona", "eplerenone", "inspra", "elecor"),
        red_flag_symptoms_es=("debilidad muscular o palpitaciones (potasio alto)", "mareo severo"),
        common_effects_es=("mareo leve",),
        practical_tips_es=("Evitar sales con potasio (Biosal) y confirmar si tomas inhibidores fuertes de CYP3A4 (claritromicina/itraconazol).",),
    ),
    DrugEntry(
        inn_en="edoxaban",
        inn_es="Edoxabán",
        rxcui="1599538",
        atc_code="B01AF03",
        therapeutic_class_es="Anticoagulante oral directo (ACOD)",
        aliases=("edoxaban", "edoxabán", "lixiana", "savaysa"),
        red_flag_symptoms_es=("sangrado que no cede", "heces negras u orina roja", "golpe en la cabeza"),
        common_effects_es=("moretones con facilidad",),
        practical_tips_es=("Tomar una vez al día con o sin comida; no mezclar con AINEs sin indicación médica.",),
    ),
    DrugEntry(
        inn_en="prasugrel",
        inn_es="Prasugrel",
        rxcui="613391",
        atc_code="B01AC22",
        therapeutic_class_es="Antiagregante plaquetario potente (stent / síndrome coronario)",
        aliases=("prasugrel", "efient", "effient"),
        red_flag_symptoms_es=("sangrado importante o inusual", "heces negras", "moretones grandes"),
        common_effects_es=("moretones frecuentes",),
        practical_tips_es=("NUNCA suspender sin indicación de cardiología (riesgo de trombosis del stent).",),
    ),
    DrugEntry(
        inn_en="fenofibrate",
        inn_es="Fenofibrato",
        rxcui="8703",
        atc_code="C10AB05",
        therapeutic_class_es="Hipolipemiante fibrato (triglicéridos)",
        aliases=("fenofibrato", "fenofibrate", "secualip", "lipidil", "lipanthyl", "controlip", "tricor"),
        red_flag_symptoms_es=("dolor muscular intenso con orina oscura (sobre todo junto a estatinas)", "sangrado si tomas warfarina/Sintrom"),
        common_effects_es=("molestia abdominal leve",),
        practical_tips_es=("Preferido frente a gemfibrozilo si se combina con estatinas; potencia anticoagulantes cumarínicos (controlar INR).",),
    ),
    DrugEntry(
        inn_en="cilostazol",
        inn_es="Cilostazol",
        rxcui="20641",
        atc_code="B01AC23",
        therapeutic_class_es="Antiagregante y vasodilatador arterial (claudicación)",
        aliases=("cilostazol", "pletal", "ekistol", "cilostal"),
        red_flag_symptoms_es=("palpitaciones fuertes o dolor de pecho", "hinchazón de piernas / falta de aire (contraindicado en insuficiencia cardíaca)", "sangrados"),
        common_effects_es=("dolor de cabeza", "diarrea leve", "palpitaciones leves"),
        practical_tips_es=("Tomar 30 min antes o 2 horas después del desayuno y cena; evitar jugo de pomelo.",),
    ),
    DrugEntry(
        inn_en="ivabradine",
        inn_es="Ivabradina",
        rxcui="262105",
        atc_code="C01EB17",
        therapeutic_class_es="Regulador de frecuencia cardíaca",
        aliases=("ivabradina", "ivabradine", "procoralan", "corlentor"),
        red_flag_symptoms_es=("pulso muy lento (<50 lpm) con mareo o desmayo", "palpitaciones irregulares (fibrilación auricular)"),
        common_effects_es=("destellos luminosos pasajeros en la vista (fosfenos)",),
        practical_tips_es=("Tomar con las comidas; contraindicada con inhibidores potentes CYP3A4 (claritromicina, itraconazol, Paxlovid) y diltiazem/verapamilo.",),
    ),
    DrugEntry(
        inn_en="insulin",
        inn_es="Insulina (Glargina / Detemir / Degludec / NPH / Rápida)",
        rxcui="5856",
        atc_code="A10A",
        therapeutic_class_es="Insulina inyectable (diabetes)",
        aliases=("insulina", "insulin", "lantus", "toujeo", "tresiba", "levemir", "humalog", "novorapid", "apidra", "fiasp", "humulin", "novolin", "insulina glargina", "insulina nph"),
        red_flag_symptoms_es=("sudor frío, temblor, confusión o debilidad súbita (hipoglucemia <70 mg/dL)", "vómitos persistentes o azúcar muy alta (>300 mg/dL)"),
        common_effects_es=("bajadas de azúcar si se salta comida o se suma alcohol",),
        practical_tips_es=("NUNCA suspender la insulina basal por cuenta propia; evitar alcohol en ayunas y tener glucosa rápida a mano.",),
    ),
    DrugEntry(
        inn_en="glimepiride",
        inn_es="Glimepirida",
        rxcui="25789",
        atc_code="A10BB12",
        therapeutic_class_es="Antidiabético oral sulfonilurea",
        aliases=("glimepirida", "glimepiride", "amaryl", "roname", "glimerid"),
        red_flag_symptoms_es=("sudor frío, temblor, palpitaciones o confusión (hipoglucemia)",),
        common_effects_es=("aumento leve de peso", "hambre si se retrasa una comida"),
        practical_tips_es=("Tomar justo antes o con el desayuno; no saltarse comidas ni beber alcohol en ayunas.",),
    ),
    DrugEntry(
        inn_en="pioglitazone",
        inn_es="Pioglitazona",
        rxcui="33738",
        atc_code="A10BG03",
        therapeutic_class_es="Antidiabético oral sensibilizador de insulina",
        aliases=("pioglitazona", "pioglitazone", "actos", "glustin"),
        red_flag_symptoms_es=("hinchazón rápida de tobillos o falta de aire (retención de líquidos / insuficiencia cardíaca)", "sangre en la orina"),
        common_effects_es=("retención leve de líquidos", "aumento gradual de peso"),
    ),
    DrugEntry(
        inn_en="morphine",
        inn_es="Morfina",
        rxcui="7052",
        atc_code="N02AA01",
        therapeutic_class_es="Analgésico opioide potente",
        aliases=("morfina", "morphine", "mst continus", "sevredol", "oramorph"),
        red_flag_symptoms_es=("somnolencia extrema o dificultad para despertar", "respiración lenta o superficial (urgencias)"),
        common_effects_es=("estreñimiento intenso (suele requerir laxante preventivo)", "somnolencia", "náuseas iniciales"),
        practical_tips_es=("NUNCA combinar con alcohol ni sumar benzodiacepinas sin supervisión médica estricta.",),
    ),
    DrugEntry(
        inn_en="oxycodone",
        inn_es="Oxicodona",
        rxcui="7804",
        atc_code="N02AA05",
        therapeutic_class_es="Analgésico opioide potente",
        aliases=("oxicodona", "oxycodone", "oxycontin", "oxynorm", "percocet"),
        red_flag_symptoms_es=("somnolencia extrema", "respiración lenta (urgencias)", "confusión severa"),
        common_effects_es=("estreñimiento", "somnolencia", "mareo"),
        practical_tips_es=("Evitar alcohol y vigilar inhibidores CYP3A4 (claritromicina/Paxlovid) que pueden multiplicar su toxicidad.",),
    ),
    DrugEntry(
        inn_en="fentanyl",
        inn_es="Fentanilo (Parche transdérmico / Sublingual)",
        rxcui="4337",
        atc_code="N02AB03",
        therapeutic_class_es="Analgésico opioide de alta potencia",
        aliases=("fentanilo", "fentanyl", "durogesic", "matrifen", "fendivia", "abstral"),
        red_flag_symptoms_es=("respiración lenta o dificultad para despertar (URGENCIA VITAL)", "fiebre alta con parche puesto (aumenta absorción)"),
        common_effects_es=("estreñimiento", "somnolencia", "náuseas"),
        practical_tips_es=("NUNCA aplicar calor (guatero, manta eléctrica, sauna) sobre el parche ni cortarlo; evitar alcohol e inhibidores CYP3A4.",),
    ),
    DrugEntry(
        inn_en="tapentadol",
        inn_es="Tapentadol",
        rxcui="787390",
        atc_code="N02AX06",
        therapeutic_class_es="Analgésico opioide de acción dual",
        aliases=("tapentadol", "palexia", "nucynta"),
        red_flag_symptoms_es=("somnolencia extrema o respiración lenta", "agitación, fiebre o rigidez con antidepresivos (síndrome serotoninérgico)"),
        common_effects_es=("náuseas", "mareo", "estreñimiento"),
        practical_tips_es=("No mezclar con alcohol ni benzodiacepinas sin control médico; tragar entero si es liberación prolongada.",),
    ),
    DrugEntry(
        inn_en="levetiracetam",
        inn_es="Levetiracetam",
        rxcui="114477",
        atc_code="N03AX14",
        therapeutic_class_es="Antiepiléptico de amplio espectro",
        aliases=("levetiracetam", "keppra", "kopodex", "kepp"),
        red_flag_symptoms_es=("irritabilidad severa, cambios bruscos de ánimo o ideas de daño", "erupción cutánea grave"),
        common_effects_es=("somnolencia inicial", "irritabilidad leve", "fatiga"),
        practical_tips_es=("Muy pocas interacciones CYP; NUNCA suspender de golpe y ajustar dosis si hay insuficiencia renal.",),
    ),
    DrugEntry(
        inn_en="topiramate",
        inn_es="Topiramato",
        rxcui="38404",
        atc_code="N03AX11",
        therapeutic_class_es="Antiepiléptico / Preventivo de migraña",
        aliases=("topiramato", "topiramate", "topamax", "topictal"),
        red_flag_symptoms_es=("dolor ocular súbito con visión borrosa (glaucoma agudo: urgencias)", "cólico renal (cálculos)", "confusión"),
        common_effects_es=("hormigueo en dedos", "dificultad para encontrar palabras", "pérdida de apetito/peso"),
        practical_tips_es=("Beber abundante agua; a dosis ≥200 mg/día reduce eficacia de anticonceptivos orales; evitar en embarazo.",),
    ),
    DrugEntry(
        inn_en="desvenlafaxine",
        inn_es="Desvenlafaxina",
        rxcui="734064",
        atc_code="N06AX23",
        therapeutic_class_es="Antidepresivo dual (IRSN)",
        aliases=("desvenlafaxina", "desvenlafaxine", "pristiq", "pristig"),
        red_flag_symptoms_es=("subida de presión arterial", "agitación/fiebre con otros serotoninérgicos", "sangrado si se suma a AINEs/anticoagulantes"),
        common_effects_es=("náuseas iniciales", "sudoración", "insomnio o boca seca"),
        practical_tips_es=("Tragar entera sin partir ni triturar; NUNCA suspender bruscamente.",),
    ),
    DrugEntry(
        inn_en="hydroxyzine",
        inn_es="Hidroxizina",
        rxcui="5553",
        atc_code="N05BB01",
        therapeutic_class_es="Antihistamínico sedante / Ansiolítico (ACB alto y QT)",
        aliases=("hidroxizina", "hydroxyzine", "atarax", "fasarax"),
        red_flag_symptoms_es=("palpitaciones o desmayo (prolonga intervalo QT)", "confusión o caídas en mayores de 65 años"),
        common_effects_es=("somnolencia intensa", "boca seca", "visión borrosa"),
        practical_tips_es=("AEMPS limita dosis máxima (≤100 mg/día adultos; evitar en mayores de 65 años y no sumar a otros fármacos QT).",),
    ),
    DrugEntry(
        inn_en="methylphenidate",
        inn_es="Metilfenidato",
        rxcui="6901",
        atc_code="N06BA04",
        therapeutic_class_es="Estimulante para TDAH",
        aliases=("metilfenidato", "methylphenidate", "ritalin", "concerta", "rubifen", "medikinet", "aradix", "tradea"),
        red_flag_symptoms_es=("dolor de pecho o palpitaciones fuertes", "subida marcada de presión", "agitación extrema"),
        common_effects_es=("disminución de apetito", "insomnio si se toma tarde", "sequedad bucal"),
        practical_tips_es=("Tomar por la mañana; evitar descongestionantes (fenilefrina/pseudoefedrina) y exceso de cafeína o alcohol.",),
    ),
    DrugEntry(
        inn_en="baclofen",
        inn_es="Baclofeno",
        rxcui="1292",
        atc_code="M03BX01",
        therapeutic_class_es="Relajante muscular / Antiespástico",
        aliases=("baclofeno", "baclofen", "lioresal"),
        red_flag_symptoms_es=("somnolencia severa o confusión (riesgo alto si hay enfermedad renal)", "fiebre/rigidez si se suspende de golpe"),
        common_effects_es=("somnolencia", "debilidad muscular leve", "mareo"),
        practical_tips_es=("NUNCA suspender de golpe tras uso continuo; evitar alcohol y ajustar si hay deterioro renal.",),
    ),
    DrugEntry(
        inn_en="tizanidine",
        inn_es="Tizanidina",
        rxcui="57258",
        atc_code="M03BX02",
        therapeutic_class_es="Relajante muscular central (sustrato crítico CYP1A2)",
        aliases=("tizanidina", "tizanidine", "sirdalud", "zanaflex"),
        red_flag_symptoms_es=("bajada severa de presión con desmayo", "somnolencia extrema", "ictericia"),
        common_effects_es=("somnolencia marcada", "boca seca", "mareo al ponerse de pie"),
        practical_tips_es=("CONTRAINDICADA con ciprofloxacino o fluvoxamina (suben 10 veces su nivel); evitar en mayores de 65 años.",),
    ),
    DrugEntry(
        inn_en="oxybutynin",
        inn_es="Oxibutinina",
        rxcui="32613",
        atc_code="G04BD04",
        therapeutic_class_es="Anticolinérgico urinario (vejiga hiperactiva · ACB 3)",
        aliases=("oxibutinina", "oxybutynin", "ditropan", "dresplan", "mutum", "uroxal"),
        red_flag_symptoms_es=("confusión, pérdida de memoria o caídas en mayores de 65 años", "retención urinaria aguda", "golpe de calor"),
        common_effects_es=("boca muy seca", "estreñimiento", "visión borrosa"),
        practical_tips_es=("Carga anticolinérgica muy alta (ACB=3): en mayores de 65 años conversar alternativas más seguras con urología/medicina.",),
    ),
    DrugEntry(
        inn_en="solifenacin",
        inn_es="Solifenacina",
        rxcui="484770",
        atc_code="G04BD08",
        therapeutic_class_es="Anticolinérgico urinario (vejiga hiperactiva · ACB 3)",
        aliases=("solifenacina", "solifenacin", "vesicare", "vesikur"),
        red_flag_symptoms_es=("confusión en adultos mayores", "palpitaciones (alerta QT)", "incapacidad para orinar"),
        common_effects_es=("boca seca", "estreñimiento", "visión borrosa"),
        practical_tips_es=("Suma carga anticolinérgica (ACB=3) y se metaboliza por CYP3A4.",),
    ),
    DrugEntry(
        inn_en="finasteride",
        inn_es="Finasterida",
        rxcui="25025",
        atc_code="G04CB01",
        therapeutic_class_es="Inhibidor 5-alfa reductasa (próstata / alopecia)",
        aliases=("finasterida", "finasteride", "proscar", "propecia", "folcres"),
        red_flag_symptoms_es=("cambios persistentes de ánimo o ánimo depresivo", "bulto o dolor mamario"),
        common_effects_es=("disminución de deseo sexual",),
        practical_tips_es=("Las mujeres embarazadas NO deben manipular comprimidos partidos o triturados (riesgo fetal).",),
    ),
    DrugEntry(
        inn_en="dutasteride",
        inn_es="Dutasterida",
        rxcui="228790",
        atc_code="G04CB02",
        therapeutic_class_es="Inhibidor 5-alfa reductasa (hiperplasia prostática)",
        aliases=("dutasterida", "dutasteride", "avidart", "avodart"),
        red_flag_symptoms_es=("reacción alérgica o hinchazón facial", "cambios de ánimo persistentes"),
        common_effects_es=("disminución de libido", "sensibilidad mamaria"),
        practical_tips_es=("Tragar cápsula entera (no abrir); mujeres embarazadas no deben tocar cápsulas dañadas ni recibir sangre donada por 6 meses.",),
    ),
    DrugEntry(
        inn_en="betahistine",
        inn_es="Betahistina",
        rxcui="1477",
        atc_code="N07CA01",
        therapeutic_class_es="Antivertiginoso (vértigo / Ménière)",
        aliases=("betahistina", "betahistine", "serc", "microser", "betaserc", "verum"),
        red_flag_symptoms_es=("empeoramiento de asma o reacción alérgica",),
        common_effects_es=("acidez o molestia gástrica leve", "dolor de cabeza leve"),
        practical_tips_es=("Tomar junto a las comidas; los antihistamínicos (loratadina/clorfenamina) pueden restarle efecto.",),
    ),
    DrugEntry(
        inn_en="prednisolone",
        inn_es="Prednisolona",
        rxcui="8638",
        atc_code="H02AB06",
        therapeutic_class_es="Corticoide sistémico antiinflamatorio",
        aliases=("prednisolona", "prednisolone", "estilsona", "fisopred"),
        red_flag_symptoms_es=("heces negras", "subida fuerte de azúcar o presión", "fiebre o infección oculta"),
        common_effects_es=("aumento de apetito", "insomnio si se da de noche", "irritabilidad infantil pasajera"),
        practical_tips_es=("Tomar por la mañana con comida; si el ciclo supera 2 semanas no suspender de golpe.",),
    ),
    DrugEntry(
        inn_en="methylprednisolone",
        inn_es="Metilprednisolona",
        rxcui="6902",
        atc_code="H02AB04",
        therapeutic_class_es="Corticoide sistémico antiinflamatorio",
        aliases=("metilprednisolona", "methylprednisolone", "urbason", "medrol", "solu-medrol"),
        red_flag_symptoms_es=("heces negras o dolor gástrico severo", "hiperglucemia marcada", "infección nueva"),
        common_effects_es=("insomnio", "acidez", "retención leve de líquidos"),
        practical_tips_es=("Tomar por la mañana con el desayuno; seguir el descenso pautado en tratamientos prolongados.",),
    ),
    DrugEntry(
        inn_en="deflazacort",
        inn_es="Deflazacort",
        rxcui="22750",
        atc_code="H02AB13",
        therapeutic_class_es="Corticoide sistémico antiinflamatorio",
        aliases=("deflazacort", "zamene", "dezacor", "calcort", "flazcort"),
        red_flag_symptoms_es=("heces negras", "subida de azúcar o presión", "cambios bruscos de ánimo"),
        common_effects_es=("acidez", "insomnio", "aumento de apetito"),
        practical_tips_es=("Tomar con el desayuno; si llevas más de 2 semanas, reducir gradualmente bajo guía médica.",),
    ),
    DrugEntry(
        inn_en="fluticasone",
        inn_es="Fluticasona (Inhalador / Spray nasal)",
        rxcui="41126",
        atc_code="R03BA05",
        therapeutic_class_es="Corticoide inhalado / nasal (sustrato CYP3A4)",
        aliases=("fluticasona", "fluticasone", "flixotide", "flixonase", "avamys", "brexovent"),
        red_flag_symptoms_es=("hinchazón facial o debilidad extrema si se combina con ritonavir/Paxlovid o itraconazol (síndrome de Cushing)", "placas blancas en boca"),
        common_effects_es=("ronquera leve", "irritación nasal"),
        practical_tips_es=("Enjuagar la boca tras inhalar; avisar siempre si te recetan Paxlovid, ritonavir o antifúngicos orales potentes.",),
    ),
    DrugEntry(
        inn_en="tiotropium",
        inn_es="Tiotropio (Inhalador EPOC / Asma)",
        rxcui="274766",
        atc_code="R03BB04",
        therapeutic_class_es="Broncodilatador anticolinérgico inhalado (LAMA)",
        aliases=("tiotropio", "tiotropium", "spiriva", "spiolto", "tiova"),
        red_flag_symptoms_es=("dolor ocular agudo si el polvo/spray entra en los ojos", "dificultad para orinar en hiperplasia prostática"),
        common_effects_es=("boca seca leve",),
        practical_tips_es=("Inhalador de mantenimiento diario (NO tragar las cápsulas de HandiHaler; no sirve como rescate agudo).",),
    ),
    DrugEntry(
        inn_en="acetylcysteine",
        inn_es="Acetilcisteína (Mucolítico)",
        rxcui="197",
        atc_code="R05CB01",
        therapeutic_class_es="Mucolítico (flemas / bronquitis)",
        aliases=("acetilcisteina", "acetilcisteína", "acetylcysteine", "n-acetilcisteina", "nac", "fluimucil", "flumil", "acemuk"),
        red_flag_symptoms_es=("reacción alérgica o broncoespasmo en asma sensible",),
        common_effects_es=("molestia estomacal leve",),
        practical_tips_es=("Beber abundante agua para ayudar a fluidificar secreciones; no combinar al mismo tiempo con antitusivos como dextrometorfano (retienen flemas).",),
    ),
    DrugEntry(
        inn_en="loperamide",
        inn_es="Loperamida (Antidiarreico)",
        rxcui="6468",
        atc_code="A07DA03",
        therapeutic_class_es="Antidiarreico sintomático (sustrato P-gp)",
        aliases=("loperamida", "loperamide", "fortasec", "imodium", "loperan", "donafan"),
        red_flag_symptoms_es=("fiebre alta o diarrea con sangre/moco (NO usar loperamida)", "palpitaciones/desmayo ante dosis excesivas (alerta FDA QT)"),
        common_effects_es=("estreñimiento de rebote", "cólicos leves"),
        practical_tips_es=("Solo para diarrea leve sin fiebre ni sangre y máximo 48 h; nunca exceder la dosis máxima por riesgo cardíaco.",),
    ),
    DrugEntry(
        inn_en="lactulose",
        inn_es="Lactulosa (Laxante osmótico)",
        rxcui="6218",
        atc_code="A06AD11",
        therapeutic_class_es="Laxante osmótico / Encefalopatía hepática",
        aliases=("lactulosa", "lactulose", "duphalac", "regulact", "lactulon"),
        red_flag_symptoms_es=("diarrea intensa con deshidratación o debilidad (pérdida de potasio)",),
        common_effects_es=("gases", "distensión abdominal los primeros días"),
        practical_tips_es=("Acompañar con abundante agua; tarda 24–48 h en hacer efecto completo.",),
    ),
    DrugEntry(
        inn_en="nirmatrelvir/ritonavir",
        inn_es="Paxlovid (Nirmatrelvir / Ritonavir)",
        rxcui="2587899",
        atc_code="J05AE30",
        therapeutic_class_es="Antiviral COVID-19 (inhibidor MUY POTENTE de CYP3A4 y P-gp)",
        aliases=("paxlovid", "nirmatrelvir", "nirmatrelvir ritonavir", "nirmatrelvir/ritonavir"),
        red_flag_symptoms_es=(
            "toxicidad severa de tus fármacos crónicos (sangrado con ACOD, rabdomiólisis con estatinas, arritmias o sedación grave)",
            "reacción cutánea severa o dificultad respiratoria",
        ),
        common_effects_es=("sabor metálico/amargo intenso en la boca (muy frecuente e inofensivo)", "diarrea leve"),
        practical_tips_es=("OBLIGATORIO conciliar TODOS tus medicamentos antes de la primera dosis: ritonavir bloquea casi totalmente CYP3A4 durante el ciclo de 5 días y hasta 3 días después.",),
    ),
    DrugEntry(
        inn_en="itraconazole",
        inn_es="Itraconazol",
        rxcui="28031",
        atc_code="J02AC02",
        therapeutic_class_es="Antifúngico oral (inhibidor MUY POTENTE de CYP3A4 y P-gp)",
        aliases=("itraconazol", "itraconazole", "sporanox", "canadiol", "hongoseril"),
        red_flag_symptoms_es=("falta de aire o hinchazón de pies (riesgo insuficiencia cardíaca)", "piel amarilla u orina oscura (hígado)"),
        common_effects_es=("náuseas", "dolor de cabeza"),
        practical_tips_es=("Las cápsulas necesitan acidez gástrica y comida (los IBP/antiácidos reducen su absorción); múltiples choques graves CYP3A4.",),
    ),
    DrugEntry(
        inn_en="terbinafine",
        inn_es="Terbinafina oral (Hongos uñas/piel)",
        rxcui="37801",
        atc_code="D01BA02",
        therapeutic_class_es="Antifúngico oral (inhibidor POTENTE de CYP2D6)",
        aliases=("terbinafina", "terbinafine", "lamisil", "terbisil", "micosil"),
        red_flag_symptoms_es=("piel u ojos amarillos, orina oscura o fatiga intensa (control hepático)", "pérdida persistente del gusto"),
        common_effects_es=("malestar estomacal leve", "dolor de cabeza"),
        practical_tips_es=("Inhibe fuertemente CYP2D6 durante semanas: puede elevar niveles de antidepresivos/betabloqueantes o bloquear activación de codeína/tamoxifeno.",),
    ),
    DrugEntry(
        inn_en="hydroxychloroquine",
        inn_es="Hidroxicloroquina",
        rxcui="5521",
        atc_code="P01BA02",
        therapeutic_class_es="Inmunomodulador (lupus / artritis reumatoide)",
        aliases=("hidroxicloroquina", "hydroxychloroquine", "dolquine", "plaquenil", "evoquin"),
        red_flag_symptoms_es=("palpitaciones o desmayo (alerta QT)", "cambios en la visión (requiere control oftalmológico)", "bajada de azúcar"),
        common_effects_es=("náuseas leves", "dolor abdominal"),
        practical_tips_es=("Tomar con comida o leche; evitar sumar otros fármacos que prolonguen QT (azitromicina/claritromicina/domperidona) sin control.",),
    ),
    DrugEntry(
        inn_en="cyclosporine",
        inn_es="Ciclosporina",
        rxcui="3008",
        atc_code="L04AD01",
        therapeutic_class_es="Inmunosupresor de margen estrecho (trasplante / autoinmune)",
        aliases=("ciclosporina", "cyclosporine", "ciclosporin", "sandimmun", "neoral"),
        red_flag_symptoms_es=("subida brusca de presión", "temblor intenso", "disminución de orina o toxicidad con AINEs/estatinas"),
        common_effects_es=("temblor leve", "crecimiento de encías", "vello corporal"),
        practical_tips_es=("Margen muy estrecho: NUNCA cambiar de marca sin especialista, evitar jugo de pomelo, Hierba de San Juan y AINEs.",),
    ),
    DrugEntry(
        inn_en="mycophenolate",
        inn_es="Micofenolato (Mofetilo / Sódico)",
        rxcui="68149",
        atc_code="L04AA06",
        therapeutic_class_es="Inmunosupresor (trasplante / lupus)",
        aliases=("micofenolato", "mycophenolate", "mmf", "cellcept", "myfortic", "micofenolato mofetilo", "micofenolato sodico"),
        red_flag_symptoms_es=("fiebre o infecciones persistentes", "diarrea severa", "sospecha de embarazo (altamente teratogénico)"),
        common_effects_es=("diarrea leve", "náuseas"),
        practical_tips_es=("Separar de antiácidos con magnesio/aluminio y hierro; estrictamente contraindicado en embarazo (anticoncepción obligatoria).",),
    ),
    DrugEntry(
        inn_en="isotretinoin",
        inn_es="Isotretinoína (Acné severo)",
        rxcui="6064",
        atc_code="D10BA01",
        therapeutic_class_es="Retinoide oral (ESTRICTAMENTE CONTRAINDICADO EN EMBARAZO)",
        aliases=("isotretinoina", "isotretinoína", "isotretinoin", "roacutan", "roaccutan", "dercutane", "mayesta", "acnotin", "isoface"),
        red_flag_symptoms_es=(
            "dolor de cabeza intenso con visión borrosa o vómitos (hipertensión intracraneal, sobre todo con doxiciclina/tetraciclinas)",
            "cambios severos de ánimo",
            "sospecha de embarazo (riesgo fetal extremo)",
        ),
        common_effects_es=("labios y piel muy secos", "ojos secos", "sensibilidad solar"),
        practical_tips_es=("Tomar con comida grasa; NUNCA combinar con tetraciclinas/doxiciclina ni vitamina A alta; anticoncepción estricta obligatoria.",),
    ),
    DrugEntry(
        inn_en="febuxostat",
        inn_es="Febuxostat (Ácido úrico / Gota)",
        rxcui="791243",
        atc_code="M04AA03",
        therapeutic_class_es="Reductor de ácido úrico (inhibidor xantina oxidasa)",
        aliases=("febuxostat", "adenuric", "uloric", "febux"),
        red_flag_symptoms_es=("dolor de pecho o falta de aire", "erupción cutánea grave", "fiebre/infecciones si se junta con azatioprina"),
        common_effects_es=("brotes transitorios de gota al iniciar", "náuseas leves"),
        practical_tips_es=("CONTRAINDICADO con azatioprina o mercaptopurina (mielosupresión potencialmente mortal).",),
    ),
]


# Fixed-Dose Combination (FDC) products common in LATAM & Spain -> expand cleanly to ALL active ingredients!
COMBO_CATALOG: list[ComboProduct] = [
    ComboProduct(
        brand_display="Pylera",
        aliases=("pylera",),
        ingredients_en=("bismuth subcitrate", "metronidazole", "tetracycline"),
        note_es="Pylera contiene 3 principios activos (subcitrato de bismuto + metronidazol + tetraciclina); Pascal los analiza por separado para no omitir interacciones.",
    ),
    ComboProduct(
        brand_display="Pylopac / Helipack",
        aliases=("pylopac", "helipack"),
        ingredients_en=("lansoprazole", "clarithromycin", "amoxicillin"),
        note_es="Pack de erradicación H. pylori expandido a lansoprazol + claritromicina + amoxicilina.",
    ),
    ComboProduct(
        brand_display="Amoxicilina + Ácido clavulánico",
        aliases=("augmentin", "augmentine", "optamox", "amoxicilina acido clavulanico", "amoxicilina con acido clavulanico", "amoxicilina/clavulanico", "amoxicilina clavulanato"),
        ingredients_en=("amoxicillin", "clavulanic acid"),
        note_es="Expandido a amoxicilina + ácido clavulánico.",
    ),
    ComboProduct(
        brand_display="Zaldiar (Tramadol + Paracetamol)",
        aliases=("zaldiar", "ultracet", "tramacet", "tramadol paracetamol", "tramadol con paracetamol"),
        ingredients_en=("tramadol", "acetaminophen"),
        note_es="Expandido a tramadol + paracetamol (ayuda a vigilar duplicidad de paracetamol y CYP2D6).",
    ),
    ComboProduct(
        brand_display="Algidol (Codeína + Paracetamol)",
        aliases=("algidol", "codeina paracetamol", "paracetamol con codeina"),
        ingredients_en=("codeine", "acetaminophen"),
        note_es="Expandido a codeína + paracetamol.",
    ),
    ComboProduct(
        brand_display="Cotrimoxazol (Bactrim / Septrin)",
        aliases=("cotrimoxazol", "bactrim", "septrin", "sulfametoxazol trimetoprima", "trimetoprima sulfametoxazol"),
        ingredients_en=("sulfamethoxazole", "trimethoprim"),
        note_es="Expandido a sulfametoxazol + trimetoprima (importante por interacciones con warfarina/acenocumarol y potasio).",
    ),
    ComboProduct(
        brand_display="Colchimax (Colchicina + Dicicloverina)",
        aliases=("colchimax",),
        ingredients_en=("colchicine",),
        note_es="Colchimax contiene colchicina + dicicloverina (anticolinérgico a vigilar en adultos mayores >65 años).",
    ),
    ComboProduct(
        brand_display="Tapsin (Paracetamol + Fenilefrina + Clorfenamina + Cafeína)",
        aliases=("tapsin", "tapsin dia", "tapsin noche", "tapsin caliente", "tapsin compuesto"),
        ingredients_en=("acetaminophen", "phenylephrine", "chlorpheniramine", "caffeine"),
        note_es="Las presentaciones antigripales compuestas de Tapsin combinan paracetamol con descongestionante (fenilefrina), antihistamínico sedante (clorfenamina) y cafeína (revisa tu caja exacta: la versión Tapsin Solo Paracetamol no contiene descongestionante).",
    ),
    ComboProduct(
        brand_display="Frenadol (Paracetamol + Dextrometorfano + Clorfenamina)",
        aliases=("frenadol", "frenadol complex", "frenadol forte", "frenadol junior"),
        ingredients_en=("acetaminophen", "dextromethorphan", "chlorpheniramine"),
        note_es="Frenadol expandido a paracetamol + dextrometorfano + clorfenamina (permite vigilar duplicidad de paracetamol, carga sedante y cruce serotoninérgico con antidepresivos).",
    ),
    ComboProduct(
        brand_display="Frenadol Descongestivo (Paracetamol + Dextrometorfano + Clorfenamina + Pseudoefedrina)",
        aliases=("frenadol descongestivo",),
        ingredients_en=("acetaminophen", "dextromethorphan", "chlorpheniramine", "pseudoephedrine"),
        note_es="Frenadol Descongestivo incluye además pseudoefedrina (descongestionante que puede elevar la presión arterial).",
    ),
    ComboProduct(
        brand_display="Couldina (Ácido acetilsalicílico + Clorfenamina + Fenilefrina)",
        aliases=("couldina", "couldina con aas"),
        ingredients_en=("aspirin", "chlorpheniramine", "phenylephrine"),
        note_es="Couldina clásica en España contiene ácido acetilsalicílico (Aspirina), clorfenamina y fenilefrina (vigilar riesgo de sangrado, hipertensión, alergia a AINEs y síndrome de Reye en menores).",
    ),
    ComboProduct(
        brand_display="Antigripal combinado (Paracetamol + Fenilefrina + Clorfenamina)",
        aliases=("nastizol", "nastizol compuesto", "trioval", "desenfriol", "next antigripal", "next", "xl-3", "xl3", "tabcin", "dolex gripa", "noxpirin", "panadol antigripal", "qura plus"),
        ingredients_en=("acetaminophen", "phenylephrine", "chlorpheniramine"),
        note_es="Antigripal combinado expandido a paracetamol + fenilefrina (descongestionante que puede subir la presión) + clorfenamina (sedante/anticolinérgico).",
    ),
    ComboProduct(
        brand_display="Buscapina Compositum (Hioscina + Metamizol)",
        aliases=("buscapina compositum", "buscapina compuesta"),
        ingredients_en=("scopolamine butylbromide", "metamizole"),
        note_es="Expandido a butilbromuro de hioscina + metamizol (analgésico con alerta propia de agranulocitosis y alergias).",
    ),
    ComboProduct(
        brand_display="Buscapina Fem (Hioscina + Ibuprofeno)",
        aliases=("buscapina fem",),
        ingredients_en=("scopolamine butylbromide", "ibuprofen"),
        note_es="Expandido a butilbromuro de hioscina + ibuprofeno (AINE).",
    ),
    ComboProduct(
        brand_display="Symbicort (Budesonida inhalada)",
        aliases=("symbicort", "vannair"),
        ingredients_en=("budesonide",),
        note_es="Inhalador combinado de mantenimiento con budesonida + formoterol (analizado por su corticoide inhalado).",
    ),
    ComboProduct(
        brand_display="Omeprazol + Bicarbonato",
        aliases=("omeprazol bicarbonato", "omeprazol con bicarbonato", "zegerid"),
        ingredients_en=("omeprazole",),
        note_es="Expandido a omeprazol (nota: contiene sodio por bicarbonato; vigilar en hipertensión o retención de líquidos).",
    ),
    ComboProduct(
        brand_display="Losartán + Hidroclorotiazida (Cozaar Plus / Hyzaar)",
        aliases=("cozaar plus", "hyzaar", "losacor d", "losartan hctz", "losartan hidroclorotiazida"),
        ingredients_en=("losartan", "hydrochlorothiazide"),
        note_es="Combinación antihipertensiva fija expandida a losartán + hidroclorotiazida.",
    ),
    ComboProduct(
        brand_display="Enalapril + Hidroclorotiazida (Co-Renitec / Lotrial D)",
        aliases=("co-renitec", "corenitec", "lotrial d", "enalapril hctz", "enalapril hidroclorotiazida"),
        ingredients_en=("enalapril", "hydrochlorothiazide"),
        note_es="Combinación antihipertensiva fija expandida a enalapril + hidroclorotiazida.",
    ),
    ComboProduct(
        brand_display="Valsartán + Amlodipino (Exforge)",
        aliases=("exforge", "valsartan amlodipino", "diovan amlo"),
        ingredients_en=("valsartan", "amlodipine"),
        note_es="Combinación antihipertensiva fija expandida a valsartán + amlodipino.",
    ),
    ComboProduct(
        brand_display="Valsartán + Hidroclorotiazida (Co-Diovan)",
        aliases=("co-diovan", "codiovan", "valsartan hctz", "valsartan hidroclorotiazida"),
        ingredients_en=("valsartan", "hydrochlorothiazide"),
        note_es="Combinación antihipertensiva fija expandida a valsartán + hidroclorotiazida.",
    ),
    ComboProduct(
        brand_display="Atorvastatina + Ezetimiba (Atozet)",
        aliases=("atozet", "atorvastatina ezetimiba", "lipitor plus", "zintrepid"),
        ingredients_en=("atorvastatin", "ezetimibe"),
        note_es="Combinación hipolipemiante fija expandida a atorvastatina + ezetimiba.",
    ),
    ComboProduct(
        brand_display="Sitagliptina + Metformina (Janumet)",
        aliases=("janumet", "efficib", "velmetia", "sitagliptina metformina"),
        ingredients_en=("sitagliptin", "metformin"),
        note_es="Combinación antidiabética fija expandida a sitagliptina + metformina.",
    ),
    ComboProduct(
        brand_display="Vildagliptina + Metformina (Galvus Met / Eucreas)",
        aliases=("galvus met", "eucreas", "vildagliptina metformina"),
        ingredients_en=("vildagliptin", "metformin"),
        note_es="Combinación antidiabética fija expandida a vildagliptina + metformina.",
    ),
    ComboProduct(
        brand_display="Linagliptina + Metformina (Trayenta Duo / Jentadueto)",
        aliases=("trayenta duo", "jentadueto", "linagliptina metformina"),
        ingredients_en=("linagliptin", "metformin"),
        note_es="Combinación antidiabética fija expandida a linagliptina + metformina.",
    ),
    ComboProduct(
        brand_display="Dapagliflozina + Metformina (Xigduo)",
        aliases=("xigduo", "dapagliflozina metformina"),
        ingredients_en=("dapagliflozin", "metformin"),
        note_es="Combinación antidiabética fija expandida a dapagliflozina + metformina.",
    ),
    ComboProduct(
        brand_display="Empagliflozina + Metformina (Jardiance Duo / Synjardy)",
        aliases=("jardiance duo", "synjardy", "empagliflozina metformina"),
        ingredients_en=("empagliflozin", "metformin"),
        note_es="Combinación antidiabética fija expandida a empagliflozina + metformina.",
    ),
    ComboProduct(
        brand_display="Sertal Compuesto (Pargeverina + Clonixinato de lisina)",
        aliases=("sertal compuesto", "viadil compuesto"),
        ingredients_en=("pargeverine", "lysine clonixinate"),
        note_es="Antiespasmódico combinado expandido a pargeverina (anticolinérgico) + clonixinato de lisina (AINE).",
    ),
    ComboProduct(
        brand_display="Combodart / Duodart (Dutasterida + Tamsulosina)",
        aliases=("combodart", "duodart", "dutasterida tamsulosina", "avodart plus"),
        ingredients_en=("dutasteride", "tamsulosin"),
        note_es="Combinación prostática fija expandida a dutasterida + tamsulosina (importante para vigilar mareos y cruce con sildenafilo/tadalafilo).",
    ),
    ComboProduct(
        brand_display="Combogesic / Dualgos (Paracetamol + Ibuprofeno)",
        aliases=("combogesic", "dualgos", "paracetamol ibuprofeno", "ibuprofeno paracetamol"),
        ingredients_en=("acetaminophen", "ibuprofen"),
        note_es="Combinación fija de analgésicos expandida a paracetamol + ibuprofeno (ayuda a detectar duplicidades ocultas con otros analgésicos o antigripales).",
    ),
    ComboProduct(
        brand_display="Exforge HCT (Amlodipino + Valsartán + Hidroclorotiazida)",
        aliases=("exforge hct", "valsartan amlodipino hctz", "diovan triple"),
        ingredients_en=("amlodipine", "valsartan", "hydrochlorothiazide"),
        note_es="Triple combinación antihipertensiva fija expandida a amlodipino + valsartán + hidroclorotiazida.",
    ),
    ComboProduct(
        brand_display="Telmisartán + Hidroclorotiazida (Micardis Plus)",
        aliases=("micardis plus", "telmisartan hctz", "telmisartan hidroclorotiazida", "pritorduo"),
        ingredients_en=("telmisartan", "hydrochlorothiazide"),
        note_es="Combinación antihipertensiva fija expandida a telmisartán + hidroclorotiazida.",
    ),
    ComboProduct(
        brand_display="Candesartán + Hidroclorotiazida (Atacand Plus)",
        aliases=("atacand plus", "blopress d", "candesartan hctz", "candesartan hidroclorotiazida"),
        ingredients_en=("candesartan", "hydrochlorothiazide"),
        note_es="Combinación antihipertensiva fija expandida a candesartán + hidroclorotiazida.",
    ),
    ComboProduct(
        brand_display="Olmesartán + Amlodipino (Sevikar)",
        aliases=("sevikar", "olmesartan amlodipino", "olmetec amlo"),
        ingredients_en=("olmesartan", "amlodipine"),
        note_es="Combinación antihipertensiva fija expandida a olmesartán + amlodipino.",
    ),
    ComboProduct(
        brand_display="Losartán + Amlodipino",
        aliases=("losartan amlodipino", "losacor a", "amlosartan"),
        ingredients_en=("losartan", "amlodipine"),
        note_es="Combinación antihipertensiva fija expandida a losartán + amlodipino.",
    ),
    ComboProduct(
        brand_display="Anticonceptivo oral combinado (Etinilestradiol + Progestágeno)",
        aliases=(
            "etinilestradiol/levonorgestrel",
            "etinilestradiol levonorgestrel",
            "etinilestradiol + levonorgestrel",
            "ethinylestradiol/levonorgestrel",
            "ethinyl estradiol/levonorgestrel",
            "etinilestradiol/drospirenona",
            "etinilestradiol drospirenona",
            "etinilestradiol + drospirenona",
            "etinilestradiol/desogestrel",
            "etinilestradiol desogestrel",
            "etinilestradiol/gestodeno",
            "etinilestradiol gestodeno",
            "etinilestradiol/dienogest",
            "etinilestradiol dienogest",
            "etinilestradiol/clormadinona",
            "etinilestradiol/ciproterona",
        ),
        ingredients_en=("oral contraceptive",),
        note_es="Anticonceptivo hormonal combinado diario (estrógeno + progestágeno); distinto de la píldora de emergencia de levonorgestrel en dosis única.",
    ),
    ComboProduct(
        brand_display="Rosuvastatina + Ezetimiba (Rosuzet / Zenon)",
        aliases=("rosuzet", "zenon", "rosuvastatina ezetimiba", "ezetrol rosuvastatina"),
        ingredients_en=("rosuvastatin", "ezetimibe"),
        note_es="Combinación hipolipemiante fija expandida a rosuvastatina + ezetimiba.",
    ),
    ComboProduct(
        brand_display="Seretide / Advair (Fluticasona inhalada)",
        aliases=("seretide", "advair", "anasma", "plusvent", "fluticasona salmeterol"),
        ingredients_en=("fluticasone",),
        note_es="Inhalador combinado de mantenimiento con fluticasona + salmeterol (analizado por su corticoide inhalado CYP3A4).",
    ),
]


# Country-scoped homonymous brands (prevents Chile/Argentina vs Spain/Mexico/Peru collisions!)
COUNTRY_SCOPED_BRANDS: dict[str, dict[str, str]] = {
    "tavor": {
        "CL": "fluconazole",
        "BO": "fluconazole",
        "ES": "lorazepam",
        "DE": "lorazepam",
        "IT": "lorazepam",
    },
    "plidan": {
        "AR": "diazepam",
        "UY": "diazepam",
        "PY": "diazepam",
        "MX": "pargeverine",
        "PE": "pargeverine",
    },
    "atemperator": {
        "MX": "valproic acid",
        "CL": "bromazepam",
    },
    "buprex": {
        "ES": "buprenorphine",
        "EC": "ibuprofen",
        "CO": "ibuprofen",
        "PE": "ibuprofen",
        "BO": "ibuprofen",
    },
}


# 0. Concentration, BSA & hourly patch doses BEFORE combo-slash regex (e.g. "250 mg/5 mL", "1000 mg/m2", "25 mcg/h").
# Excludes "/día", "/dia", "/24h" so daily-total doses preserve parsed_dose_mg for DDI & posology validation!
_LIQUID_CONC_DOSE_REGEX = re.compile(
    r"\b(\d+(?:[.,]\d+)?\s*(?:mg|mcg|µg|μg|ug|g|ui)\s*/\s*(?:(?:\d+(?:[.,]\d+)?\s*)?(?:ml|m2|m²|kg)|h))\b",
    re.IGNORECASE,
)
# 1. Combo slash-dose ratio regex (e.g. "500/125", "875/125 mg", "10/160", "50/12.5", "37.5/325")
# MUST be extracted BEFORE split_multi_drug_input() so numeric slashes never spawn phantom drugs!
_COMBO_SLASH_DOSE_REGEX = re.compile(
    r"\b(\d+(?:[.,]\d+)?\s*(?:mg|mcg|ug|g)?\s*/\s*\d+(?:[.,]\d+)?(?:\s*/\s*\d+(?:[.,]\d+)?)?\s*(?:mg|mcg|ug|g)?)\b",
    re.IGNORECASE,
)
_DOSE_REGEX = re.compile(r"\b(\d+(?:[.,]\d+)?)\s*(mg|mcg|µg|μg|ug|g|ml|ui)\b", re.IGNORECASE)
_BARE_DOSE_SUFFIX_REGEX = re.compile(
    r"(?<=\s)(0[.,]25|0[.,]4|0[.,]5|1|2|2[.,]5|4|5|7[.,]5|10|12[.,]5|15|20|25|30|40|50|60|75|80|81|88|100|112|125|137|150|160|200|250|300|320|400|500|575|600|650|750|800|850|875|1000)\s*$"
)
# Brand names whose trailing number is part of the brand, NOT a mg dose!
_PROTECTED_BRAND_NUMBER_RE = re.compile(
    r"\b(?:xl\s*-?\s*3|t\s*-?\s*4|b\s*-?\s*12|b\s*-?\s*6|b\s*-?\s*1|d\s*-?\s*3|omega\s*-?\s*3|co\s*-?\s*q\s*10)\s*$",
    re.IGNORECASE,
)
# Drugs whose bare numeric strengths (e.g. "Eutirox 75", "Levotiroxina 100") are in MICROGRAMS (mcg), NEVER mg!
_MCG_DRUG_HINT_RE = re.compile(
    r"\b(?:levotiroxina|levothyroxine|eutirox|euthyrox|synthroid|t4\s*montpellier|tiroxina|fentanilo|fentanyl|tamsulosin|digoxin|digoxina|clonidina)\b",
    re.IGNORECASE,
)

# Inline dosing-frequency phrases typed alongside strength in quick search / pasted lists
# (e.g. "Metotrexato 10 mg diario", "Paracetamol 2000 mg cada 6 horas", "Alendronato 70 mg weekly").
# NEVER matches bare "dia"/"noche" (which are composition-altering brand suffixes like "Tapsin Dia" / "Tapsin Noche").
_INLINE_FREQ_PHRASE_RE = re.compile(
    r"(?:"
    r"\bcada\s+\d+(?:[.,]\d+)?\s*(?:h|hs|hrs?|horas?|d[ií]as?|semanas?)\b"
    r"|\bc/\s*\d+\s*(?:h|hs|hrs?|d[ií]as?)\b"
    r"|\bevery\s+\d+\s*(?:h|hr|hrs|hours?|days?|weeks?)\b"
    r"|\b\d+\s*(?:vez|veces|x)\s*(?:al|por)\s*d[ií]a\b"
    r"|\b(?:una|dos|tres|cuatro)\s+ve(?:z|ces)\s+(?:al|por)\s+d[ií]a\b"
    r"|/\s*(?:d[ií]a|day|24\s*h|semana|week)\b"
    r"|\b(?:diari[oa]s?|diariamente|al\s+d[ií]a|por\s+d[ií]a|todo\s+d[ií]a|todos\s+los\s+d[ií]as|"
    r"daily|once\s+daily|twice\s+daily|three\s+times\s+daily|semanal(?:mente)?|weekly|"
    r"q(?:4|6|8|12|24)h|bid|tid|qid|en\s+ayunas|antes\s+de\s+dormir|por\s+la\s+noche|en\s+la\s+ma[ñn]ana)\b"
    r")",
    re.IGNORECASE,
)


def extract_dose_info(value: str) -> tuple[str, float | None, str | None]:
    """Extract optional numeric dose (mg/mcg, pediatric mg/5 mL, oncologic mg/m2, or combo slash ratio)
    AND preserve inline dosing-frequency text (e.g. '10 mg diario', '2000 mg cada 6 horas') so posology
    prescribing-error guardrails fire even from single-line quick input."""
    raw_in = value.strip()
    parsed_mg: float | None = None
    raw_dose: str | None = None

    # 0. Liquid concentrations (e.g. "Amoxicilina 250 mg/5 mL") & BSA doses (e.g. "Capecitabina 1000 mg/m2") FIRST!
    m_conc = _LIQUID_CONC_DOSE_REGEX.search(raw_in)
    if m_conc:
        raw_dose = " ".join(m_conc.group(1).split())
        cleaned = _LIQUID_CONC_DOSE_REGEX.sub(" ", raw_in)
        freq_hits = [m.group(0).strip() for m in _INLINE_FREQ_PHRASE_RE.finditer(cleaned)]
        if freq_hits:
            cleaned = _INLINE_FREQ_PHRASE_RE.sub(" ", cleaned)
            raw_dose = f"{raw_dose} {' '.join(freq_hits)}".strip()
        return " ".join(cleaned.split()), None, raw_dose

    # A. Combo slash-dose ratio first (e.g., "Augmentine 500/125", "Exforge 10/160 mg", "Zaldiar 37.5/325")
    m_ratio = _COMBO_SLASH_DOSE_REGEX.search(raw_in)
    if m_ratio:
        raw_dose = " ".join(m_ratio.group(1).split())
        cleaned = _COMBO_SLASH_DOSE_REGEX.sub(" ", raw_in)
        freq_hits = [m.group(0).strip() for m in _INLINE_FREQ_PHRASE_RE.finditer(cleaned)]
        if freq_hits:
            cleaned = _INLINE_FREQ_PHRASE_RE.sub(" ", cleaned)
            raw_dose = f"{raw_dose} {' '.join(freq_hits)}".strip()
        return " ".join(cleaned.split()), None, raw_dose

    # B. Explicit dose with unit (mg, mcg, ug, g, ml, ui)
    match = _DOSE_REGEX.search(raw_in)
    if match:
        raw_dose = f"{match.group(1)} {match.group(2).lower()}"
        try:
            num = float(match.group(1).replace(",", "."))
            unit = match.group(2).lower()
            if unit == "mg":
                parsed_mg = num
            elif unit in ("mcg", "ug"):
                parsed_mg = round(num / 1000.0, 4)
            elif unit == "g":
                parsed_mg = num * 1000.0
        except ValueError:
            parsed_mg = None
    cleaned = _DOSE_REGEX.sub(" ", raw_in)

    # B2. Extract & preserve inline dosing-frequency phrases (e.g. "diario", "cada 6 horas", "c/12h", "daily")
    freq_hits = [m.group(0).strip() for m in _INLINE_FREQ_PHRASE_RE.finditer(cleaned)]
    if freq_hits:
        candidate_no_freq = " ".join(_INLINE_FREQ_PHRASE_RE.sub(" ", cleaned).split())
        if candidate_no_freq:
            cleaned = candidate_no_freq
            freq_str = " ".join(freq_hits)
            raw_dose = f"{raw_dose} {freq_str}".strip() if raw_dose else freq_str

    # C. Bare trailing strength (e.g. "Omeprazol 20", "Atorvastatina 40", "Eutirox 75")
    if parsed_mg is None and not _PROTECTED_BRAND_NUMBER_RE.search(cleaned.strip()):
        m_bare = _BARE_DOSE_SUFFIX_REGEX.search(cleaned.strip())
        if m_bare:
            try:
                num = float(m_bare.group(1).replace(",", "."))
                if _MCG_DRUG_HINT_RE.search(cleaned) and num >= 12.5:
                    parsed_mg = round(num / 1000.0, 4)
                    bare_str = f"{m_bare.group(1)} mcg"
                else:
                    parsed_mg = num
                    bare_str = f"{m_bare.group(1)} mg"
                raw_dose = f"{bare_str} {raw_dose}".strip() if raw_dose else bare_str
            except ValueError:
                pass
            cleaned = _BARE_DOSE_SUFFIX_REGEX.sub(" ", cleaned.strip())
    return " ".join(cleaned.split()), parsed_mg, raw_dose


def _strip_diacritics(value: str) -> str:
    decomposed = unicodedata.normalize("NFD", value.replace("ß", "ss"))
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


_SLASH_SPACE_RE = re.compile(r"\s*/\s*")
_PUNCT_DASH_RE = re.compile(r"[-–—.,_]+")
_REPEAT_CHAR_RE = re.compile(r"([a-z])\1+")
_PAREN_RE = re.compile(r"\s*\([^()]*\)")


def normalize_text(value: str) -> str:
    cleaned = _strip_diacritics(value.strip().lower())
    cleaned = _COMBO_SLASH_DOSE_REGEX.sub(" ", cleaned)
    cleaned = _DOSE_REGEX.sub(" ", cleaned)
    if not _PROTECTED_BRAND_NUMBER_RE.search(cleaned):
        cleaned = _BARE_DOSE_SUFFIX_REGEX.sub(" ", cleaned)
    # Normalize slash spacing ("/" == " / ") and hyphens/punctuation so display/query spacing never breaks matching
    cleaned = _SLASH_SPACE_RE.sub(" / ", cleaned)
    cleaned = _PUNCT_DASH_RE.sub(" ", cleaned)
    return " ".join(cleaned.split())


# Safe packaging / generic-lab / Spanish-salt / release-ONLY token stripper (used ONLY as fallback!).
# STRICTLY NEVER strips composition-altering tokens like plus, duo, d, h, hct, compositum, compuesto, forte, fem, extra, max!
_SAFE_SALT_PREFIX_RE = re.compile(
    r"^(?:clorhidrato|maleato|tartrato|fumarato|mesilato|besilato|succinato|bromuro|butilbromuro|sulfato|fosfato|citrato|oxido|hidroxido|carbonato|subsalicilato|subcitrato)\s+de\s+",
    re.IGNORECASE,
)
_SAFE_PACKAGING_TOKENS = frozenset({
    # Spanish EFG & common ES/LATAM generic lab names
    "efg", "cinfa", "normon", "kern", "pharma", "stada", "sandoz", "teva", "mylan", "viatris",
    "alter", "ratiopharm", "pensavital", "aristo", "pensa", "apotheke", "aurobindo", "krka",
    "genfar", "mk", "sante", "mintlab", "labchile", "saval", "bago", "roemmers", "gador",
    "elea", "raffo", "medifarma", "portugal", "farmaindustria", "tecnoquimicas", "lafrancol",
    "pfizer", "bayer", "novartis", "roche", "sanofi", "merck", "abbott", "gsk", "msd",
    # Galenic dosage forms
    "comprimidos", "comprimido", "comp", "capsulas", "capsula", "caps", "tabletas", "tableta",
    "tab", "grageas", "jarabe", "gotas", "sobres", "sobre", "solucion", "suspension",
    "inyectable", "inhalador", "spray", "gel", "crema", "pomada", "parches", "ampollas", "oral",
    "recubiertos", "recubierto", "efervescente", "efervescentes", "masticable", "masticables",
    "bucodispersable", "sublingual", "infantil", "adulto", "adultos", "pediatrico",
    # Salt suffixes
    "sodico", "sodica", "potasico", "potasica", "calcico", "calcica", "besilato", "maleato",
    "clorhidrato", "mesilato", "fumarato", "tartrato", "hemifumarato", "magnésico", "magnesico",
    # Release-ONLY suffixes (NEVER composition-changing!)
    "xr", "lp", "sr", "cr", "er", "mr", "od", "xl", "retard", "long", "prolong", "uno",
    "rapid", "flash", "perlas", "softgel", "capsulas", "crono", "depot",
})
_COMPOSITION_ALTERING_TOKENS = frozenset({
    "plus", "duo", "d", "h", "hct", "compositum", "compuesto", "compuesta", "fem", "forte",
    "extra", "max", "complex", "gripa", "antigripal", "dia", "noche", "relax", "met", "amlo",
})


def _strip_safe_packaging_tokens(norm: str) -> str:
    """Strip ONLY generic lab names, dosage forms, salts, and release-only suffixes — never ingredient-adding words."""
    step = _SAFE_SALT_PREFIX_RE.sub("", norm).strip()
    tokens = step.split()
    # If the user typed a composition-altering suffix (e.g. "Plus", "Duo", "Compositum", "Forte")
    # we NEVER drop it — only strip proven-safe packaging tokens around it!
    kept = [t for t in tokens if t not in _SAFE_PACKAGING_TOKENS or t in _COMPOSITION_ALTERING_TOKENS]
    if "la" in kept and "sante" in tokens:
        kept = [t for t in kept if t != "la"]
    return " ".join(kept).strip()


def _phonetic_es(token: str) -> str:
    """Conservative Spanish/LATAM phonetic key for common spelling slips (omeprasol, atorbastatina, klonazepam)."""
    t = token.lower()
    # Collapse repeated letters (ibuproffeno -> ibuprofeno, warfarinna -> warfarina)
    t = _REPEAT_CHAR_RE.sub(r"\1", t)
    t = t.replace("qu", "k").replace("ck", "k").replace("cs", "x").replace("ks", "x").replace("xc", "x")
    t = t.replace("z", "s").replace("ce", "se").replace("ci", "si")
    t = t.replace("v", "b").replace("k", "c").replace("ph", "f").replace("h", "")
    t = t.replace("y", "i")
    if t.endswith("n"):
        t = t[:-1] + "m"  # diazepan -> diazepam, lorazepan -> lorazepam
    return t


# Explicit Look-Alike / Sound-Alike (LASA) blocklist: NEVER silently auto-map these via Levenshtein!
_LASA_SILENT_DENYLIST: set[str] = {
    "metimazol", "methimazole", "tiamazol", "thiamazole",
    "dormidina", "doxilamina", "doxylamine",
    "eritromicina", "erythromycin",
    "diosmina", "diosmin",
    "tobramicina", "tobramycin",
    "betametasona", "betamethasone",
    "oxazepam", "ampicilina", "ampicillin", "felodipino", "felodipine",
    "pitavastatina", "pitavastatin", "tenoxicam", "etodolaco", "etodolac",
    "canagliflozina", "canagliflozin", "saxagliptina", "saxagliptin",
    "clorpropamida", "clorpromazina", "hidralazina", "hidroxizina",
    "vinblastina", "vincristina", "cefalotina", "cefazolina",
    "efedrina", "epinefrina", "dobutamina", "dopamina",
    "lamivudina", "lamotrigina", "lovastatina", "pravastatina",
    "olmesartan", "telmisartan", "candesartan", "irbesartan", "losartan", "valsartan",
    "lisinopril", "enalapril", "ramipril", "perindopril", "captopril",
}


def _strip_parentheticals(value: str) -> str:
    """Iteratively strip balanced parentheticals (handles nested parens like 'Fab / F(ab')2')."""
    cleaned = value
    while True:
        next_cleaned = _PAREN_RE.sub(" ", cleaned)
        if next_cleaned == cleaned:
            break
        cleaned = next_cleaned
    return " ".join(cleaned.split()).strip()


def _base_inn_es(inn_es: str) -> str:
    """Return normalized primary Spanish name before '(' or '/' (e.g. 'Paracetamol (Acetaminofén)' -> 'paracetamol')."""
    base = _strip_parentheticals(inn_es).split("/")[0].strip()
    return normalize_text(base)


DRUG_BY_INN_EN: dict[str, DrugEntry] = {}
DRUG_BY_ALIAS: dict[str, DrugEntry] = {}
DRUG_BY_PHONETIC: dict[str, list[DrugEntry]] = {}
COMBO_BY_ALIAS: dict[str, ComboProduct] = {}
COMBO_BY_INGREDIENT_SET: dict[frozenset[str], ComboProduct] = {}
_COMBO_SEARCH_META: dict[str, tuple[set[str], list[set[str]]]] = {}
# Precomputed normalized search records (built once at startup -> cuts autocomplete latency from 25-67ms to <2ms!)
# Each drug record: (entry, key, inn_es_norm, inn_en_norm, base_es_norm, tuple[(alias, alias_norm)], tuple[(fuzzy_key, phon_key)])
_DRUG_SEARCH_INDEX: list[tuple[DrugEntry, str, str, str, str, tuple[tuple[str, str], ...], tuple[tuple[str, str], ...]]] = []
# Each combo record: (combo, key, tuple[(alias, alias_norm)], discovery_haystack, tuple[(raw_alias, norm_alias)])
_COMBO_SEARCH_INDEX: list[tuple[ComboProduct, str, tuple[tuple[str, str], ...], str, tuple[tuple[str, str], ...]]] = []

_COMBO_STOP_WORDS: set[str] = {
    "con", "y", "e", "and", "with", "plus", "mas", "de", "del", "la", "el", "en", "para", "mg", "mcg", "ml", "ui",
}


def _tokenize_combo_text(raw: str) -> list[str]:
    """Extract normalized alphanumeric tokens from a combo/query string (order-independent, preserves codes like 3tc, b12, d3)."""
    if not raw:
        return []
    cleaned = _strip_diacritics(raw.strip().lower())
    cleaned = _COMBO_SLASH_DOSE_REGEX.sub(" ", cleaned)
    cleaned = _DOSE_REGEX.sub(" ", cleaned)
    parts = re.split(r"[\s+/;,()·&\-–—._]+", cleaned)
    out: list[str] = []
    seen: set[str] = set()
    for p in parts:
        if len(p) < 2 or p in _COMBO_STOP_WORDS:
            continue
        if not any(ch.isalpha() for ch in p):
            continue
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def _rebuild_drug_indexes() -> None:
    from app.i18n.drug_names import get_drug_display_name

    DRUG_BY_INN_EN.clear()
    DRUG_BY_ALIAS.clear()
    DRUG_BY_PHONETIC.clear()
    COMBO_BY_ALIAS.clear()
    COMBO_BY_INGREDIENT_SET.clear()
    _COMBO_SEARCH_META.clear()
    _DRUG_SEARCH_INDEX.clear()
    _COMBO_SEARCH_INDEX.clear()

    for entry in DRUG_CATALOG:
        DRUG_BY_INN_EN[entry.inn_en.lower()] = entry
        disp_en = get_drug_display_name(entry.inn_en, entry.inn_es, "en")
        disp_pt = get_drug_display_name(entry.inn_en, entry.inn_es, "pt")
        inn_es_norm = normalize_text(entry.inn_es)
        inn_en_norm = normalize_text(entry.inn_en)
        base_es_norm = _base_inn_es(entry.inn_es)
        alias_pairs = tuple((alias, normalize_text(alias)) for alias in entry.aliases)
        fuzzy_seen: set[str] = set()
        fuzzy_items: list[tuple[str, str]] = []
        for ck in (inn_en_norm, base_es_norm, *(an for _, an in alias_pairs)):
            if ck and len(ck) >= 4 and ck not in fuzzy_seen:
                fuzzy_seen.add(ck)
                fuzzy_items.append((ck, _phonetic_es(ck) if " " not in ck else ""))
        _DRUG_SEARCH_INDEX.append(
            (entry, f"drug:{entry.inn_en}", inn_es_norm, inn_en_norm, base_es_norm, alias_pairs, tuple(fuzzy_items))
        )
        keys = {
            inn_en_norm,
            inn_es_norm,
            normalize_text(_strip_parentheticals(entry.inn_es)),
            base_es_norm,
            normalize_text(disp_en),
            normalize_text(_strip_parentheticals(disp_en)),
            _base_inn_es(disp_en),
            normalize_text(disp_pt),
            normalize_text(_strip_parentheticals(disp_pt)),
            _base_inn_es(disp_pt),
            *(an for _, an in alias_pairs),
        }
        for k in keys:
            if not k or k in COUNTRY_SCOPED_BRANDS:
                continue
            DRUG_BY_ALIAS.setdefault(k, entry)
            if " " not in k and len(k) >= 5:
                pk = _phonetic_es(k)
                lst = DRUG_BY_PHONETIC.setdefault(pk, [])
                if entry not in lst:
                    lst.append(entry)

    for combo in COMBO_CATALOG:
        COMBO_BY_ALIAS[normalize_text(combo.brand_display)] = combo
        pre_combo = normalize_text(_strip_parentheticals(combo.brand_display))
        if pre_combo and pre_combo not in DRUG_BY_ALIAS and pre_combo != "antigripal combinado":
            COMBO_BY_ALIAS.setdefault(pre_combo, combo)
        all_alias_pairs = tuple((a, normalize_text(a)) for a in (combo.brand_display, *combo.aliases))
        fuzzy_combo_aliases = tuple((a, normalize_text(a)) for a in combo.aliases if len(normalize_text(a)) >= 4)
        _COMBO_SEARCH_INDEX.append(
            (
                combo,
                f"combo:{combo.brand_display}",
                all_alias_pairs,
                normalize_text(f"{combo.brand_display} {combo.note_es}"),
                fuzzy_combo_aliases,
            )
        )
        for alias in combo.aliases:
            k = normalize_text(alias)
            if k:
                COMBO_BY_ALIAS[k] = combo

        ing_set = frozenset(i.lower() for i in combo.ingredients_en)
        if len(ing_set) >= 2:
            COMBO_BY_INGREDIENT_SET.setdefault(ing_set, combo)

        all_tokens: set[str] = set(_tokenize_combo_text(combo.brand_display))
        for alias in combo.aliases:
            all_tokens.update(_tokenize_combo_text(alias))
        ing_token_sets: list[set[str]] = []
        for inn in combo.ingredients_en:
            entry = DRUG_BY_INN_EN.get(inn.lower())
            ing_toks: set[str] = set(_tokenize_combo_text(inn))
            if entry:
                ing_toks.update(_tokenize_combo_text(entry.inn_es))
                ing_toks.update(_tokenize_combo_text(get_drug_display_name(entry.inn_en, entry.inn_es, "en")))
                ing_toks.update(_tokenize_combo_text(get_drug_display_name(entry.inn_en, entry.inn_es, "pt")))
            all_tokens.update(ing_toks)
            ing_token_sets.append(ing_toks)
        _COMBO_SEARCH_META[combo.brand_display] = (all_tokens, ing_token_sets)


def _apply_v105_expansion() -> None:
    from dataclasses import replace as _dc_replace
    from app.data.vademecum_expansion_v105 import (
        EXTRA_ALIASES_BY_INN_EN,
        EXTRA_COMBO_ALIASES_BY_MATCH,
        UPGRADE_COMBO_INGREDIENTS,
        build_extra_combos_v105,
        build_extra_drugs_v105,
    )

    existing_inns = {d.inn_en.lower() for d in DRUG_CATALOG}
    for i, entry in enumerate(DRUG_CATALOG):
        extras = EXTRA_ALIASES_BY_INN_EN.get(entry.inn_en.lower())
        if extras:
            seen = {normalize_text(a) for a in entry.aliases}
            merged = list(entry.aliases)
            for alias in extras:
                na = normalize_text(alias)
                if na and na not in seen and na not in COUNTRY_SCOPED_BRANDS:
                    merged.append(alias)
                    seen.add(na)
            DRUG_CATALOG[i] = _dc_replace(entry, aliases=tuple(merged))

    for new_drug in build_extra_drugs_v105(DrugEntry):
        if new_drug.inn_en.lower() not in existing_inns:
            DRUG_CATALOG.append(new_drug)
            existing_inns.add(new_drug.inn_en.lower())

    for i, combo in enumerate(COMBO_CATALOG):
        updated = combo
        for match_prefix, extra_aliases in EXTRA_COMBO_ALIASES_BY_MATCH.items():
            if match_prefix in updated.brand_display:
                seen = {normalize_text(a) for a in updated.aliases}
                merged = list(updated.aliases)
                for a in extra_aliases:
                    na = normalize_text(a)
                    if na and na not in seen:
                        merged.append(a)
                        seen.add(na)
                updated = _dc_replace(updated, aliases=tuple(merged))
        for match_prefix, (new_ings, new_note) in UPGRADE_COMBO_INGREDIENTS.items():
            if match_prefix in updated.brand_display:
                updated = _dc_replace(updated, ingredients_en=new_ings, note_es=new_note)
        COMBO_CATALOG[i] = updated

    existing_combo_displays = {c.brand_display for c in COMBO_CATALOG}
    for new_combo in build_extra_combos_v105(ComboProduct):
        if new_combo.brand_display not in existing_combo_displays:
            COMBO_CATALOG.append(new_combo)
            existing_combo_displays.add(new_combo.brand_display)


def _apply_v110_expansion() -> None:
    from dataclasses import replace as _dc_replace
    from app.data.vademecum_expansion_v110 import (
        EXTRA_ALIASES_BY_INN_EN_V110,
        build_extra_combos_v110,
        build_extra_drugs_v110,
    )

    existing_inns = {d.inn_en.lower() for d in DRUG_CATALOG}
    for i, entry in enumerate(DRUG_CATALOG):
        extras = EXTRA_ALIASES_BY_INN_EN_V110.get(entry.inn_en.lower())
        if extras:
            seen = {normalize_text(a) for a in entry.aliases}
            merged = list(entry.aliases)
            for alias in extras:
                na = normalize_text(alias)
                if na and na not in seen and na not in COUNTRY_SCOPED_BRANDS:
                    merged.append(alias)
                    seen.add(na)
            DRUG_CATALOG[i] = _dc_replace(entry, aliases=tuple(merged))

    for new_drug in build_extra_drugs_v110(DrugEntry):
        if new_drug.inn_en.lower() not in existing_inns:
            DRUG_CATALOG.append(new_drug)
            existing_inns.add(new_drug.inn_en.lower())

    existing_combo_displays = {c.brand_display for c in COMBO_CATALOG}
    for new_combo in build_extra_combos_v110(ComboProduct):
        if new_combo.brand_display not in existing_combo_displays:
            COMBO_CATALOG.append(new_combo)
            existing_combo_displays.add(new_combo.brand_display)


def _apply_v120_expansion() -> None:
    from dataclasses import replace as _dc_replace
    from app.data.vademecum_expansion_v120 import (
        EXTRA_ALIASES_BY_INN_EN_V120,
        REMOVE_SINGLE_ALIASES_BY_INN_EN_V120,
        build_extra_combos_v120,
        build_extra_drugs_v120,
    )

    existing_inns = {d.inn_en.lower() for d in DRUG_CATALOG}
    for i, entry in enumerate(DRUG_CATALOG):
        inn_key = entry.inn_en.lower()
        extras = EXTRA_ALIASES_BY_INN_EN_V120.get(inn_key)
        removals = REMOVE_SINGLE_ALIASES_BY_INN_EN_V120.get(inn_key)
        if extras or removals:
            merged = [
                a for a in entry.aliases
                if not (removals and normalize_text(a) in removals)
            ]
            seen = {normalize_text(a) for a in merged}
            if extras:
                for alias in extras:
                    na = normalize_text(alias)
                    if na and na not in seen and na not in COUNTRY_SCOPED_BRANDS:
                        merged.append(alias)
                        seen.add(na)
            DRUG_CATALOG[i] = _dc_replace(entry, aliases=tuple(merged))

    for new_drug in build_extra_drugs_v120(DrugEntry):
        if new_drug.inn_en.lower() not in existing_inns:
            DRUG_CATALOG.append(new_drug)
            existing_inns.add(new_drug.inn_en.lower())

    existing_combo_displays = {c.brand_display for c in COMBO_CATALOG}
    for new_combo in build_extra_combos_v120(ComboProduct):
        if new_combo.brand_display not in existing_combo_displays:
            COMBO_CATALOG.append(new_combo)
            existing_combo_displays.add(new_combo.brand_display)


def _apply_v290_expansion() -> None:
    from dataclasses import replace as _dc_replace
    from app.data.pack_v290_catalog_expansion import (
        EXTRA_ALIASES_BY_INN_EN_V290,
        UPGRADE_DRUG_METADATA_V290,
        build_extra_combos_v290,
        build_extra_drugs_v290,
    )

    existing_inns = {d.inn_en.lower() for d in DRUG_CATALOG}
    for i, entry in enumerate(DRUG_CATALOG):
        inn_key = entry.inn_en.lower()
        extras = EXTRA_ALIASES_BY_INN_EN_V290.get(inn_key)
        meta_up = UPGRADE_DRUG_METADATA_V290.get(inn_key)
        if extras or meta_up:
            updated = entry
            if extras:
                merged = list(updated.aliases)
                seen = {normalize_text(a) for a in merged}
                for alias in extras:
                    na = normalize_text(alias)
                    if na and na not in seen and na not in COUNTRY_SCOPED_BRANDS:
                        merged.append(alias)
                        seen.add(na)
                updated = _dc_replace(updated, aliases=tuple(merged))
            if meta_up:
                updated = _dc_replace(updated, **meta_up)
            DRUG_CATALOG[i] = updated

    for new_drug in build_extra_drugs_v290(DrugEntry):
        if new_drug.inn_en.lower() not in existing_inns:
            DRUG_CATALOG.append(new_drug)
            existing_inns.add(new_drug.inn_en.lower())

    existing_combo_displays = {c.brand_display for c in COMBO_CATALOG}
    for new_combo in build_extra_combos_v290(ComboProduct):
        if new_combo.brand_display not in existing_combo_displays:
            COMBO_CATALOG.append(new_combo)
            existing_combo_displays.add(new_combo.brand_display)


def _apply_v2100_expansion() -> None:
    from dataclasses import replace as _dc_replace
    from app.data.pack_v2100_catalog_expansion import (
        EXTRA_ALIASES_BY_INN_EN_V2100,
        REMOVE_SINGLE_ALIASES_BY_INN_EN_V2100,
        build_extra_combos_v2100,
        build_extra_drugs_v2100,
    )

    existing_inns = {d.inn_en.lower() for d in DRUG_CATALOG}
    for i, entry in enumerate(DRUG_CATALOG):
        inn_key = entry.inn_en.lower()
        extras = EXTRA_ALIASES_BY_INN_EN_V2100.get(inn_key)
        removals = REMOVE_SINGLE_ALIASES_BY_INN_EN_V2100.get(inn_key)
        if extras or removals:
            merged = [
                a for a in entry.aliases
                if not (removals and normalize_text(a) in removals)
            ]
            seen = {normalize_text(a) for a in merged}
            if extras:
                for alias in extras:
                    na = normalize_text(alias)
                    if na and na not in seen and na not in COUNTRY_SCOPED_BRANDS:
                        merged.append(alias)
                        seen.add(na)
            DRUG_CATALOG[i] = _dc_replace(entry, aliases=tuple(merged))

    for new_drug in build_extra_drugs_v2100(DrugEntry):
        if new_drug.inn_en.lower() not in existing_inns:
            DRUG_CATALOG.append(new_drug)
            existing_inns.add(new_drug.inn_en.lower())

    existing_combo_displays = {c.brand_display for c in COMBO_CATALOG}
    for new_combo in build_extra_combos_v2100(ComboProduct):
        if new_combo.brand_display not in existing_combo_displays:
            COMBO_CATALOG.append(new_combo)
            existing_combo_displays.add(new_combo.brand_display)


def _apply_v2110_expansion() -> None:
    from dataclasses import replace as _dc_replace
    from app.data.pack_v2110_catalog_expansion import (
        REMOVE_SINGLE_ALIASES_BY_INN_EN_V2110,
        build_extra_combos_v2110,
        build_extra_drugs_v2110,
    )

    existing_inns = {d.inn_en.lower() for d in DRUG_CATALOG}
    for i, entry in enumerate(DRUG_CATALOG):
        removals = REMOVE_SINGLE_ALIASES_BY_INN_EN_V2110.get(entry.inn_en.lower())
        if removals:
            merged = [a for a in entry.aliases if normalize_text(a) not in removals]
            DRUG_CATALOG[i] = _dc_replace(entry, aliases=tuple(merged))

    for new_drug in build_extra_drugs_v2110(DrugEntry):
        if new_drug.inn_en.lower() not in existing_inns:
            DRUG_CATALOG.append(new_drug)
            existing_inns.add(new_drug.inn_en.lower())

    existing_combo_displays = {c.brand_display for c in COMBO_CATALOG}
    for new_combo in build_extra_combos_v2110(ComboProduct):
        if new_combo.brand_display not in existing_combo_displays:
            COMBO_CATALOG.append(new_combo)
            existing_combo_displays.add(new_combo.brand_display)


def _apply_v200_global_brands() -> None:
    from dataclasses import replace as _dc_replace
    from app.data.global_brands_overlay import (
        GLOBAL_BRAND_ALIASES_BY_INN_EN,
        build_global_extra_combos_v200,
    )

    # Track ALL already-claimed single-drug & combo aliases to guarantee 0 collisions!
    claimed_aliases: dict[str, str] = {}
    for entry in DRUG_CATALOG:
        inn_low = entry.inn_en.lower()
        for tok in (entry.inn_en, entry.inn_es, *entry.aliases):
            nt = normalize_text(tok)
            if nt:
                claimed_aliases.setdefault(nt, f"drug:{inn_low}")
    for combo in COMBO_CATALOG:
        for tok in (combo.brand_display, *combo.aliases):
            nt = normalize_text(tok)
            if nt:
                claimed_aliases.setdefault(nt, f"combo:{combo.brand_display}")

    for i, entry in enumerate(DRUG_CATALOG):
        inn_key = entry.inn_en.lower()
        extras = GLOBAL_BRAND_ALIASES_BY_INN_EN.get(inn_key)
        if not extras:
            continue
        merged = list(entry.aliases)
        seen = {normalize_text(a) for a in merged}
        for alias in extras:
            na = normalize_text(alias)
            if not na or na in seen or na in COUNTRY_SCOPED_BRANDS:
                continue
            owner = claimed_aliases.get(na)
            if owner and owner != f"drug:{inn_key}":
                continue
            merged.append(alias)
            seen.add(na)
            claimed_aliases[na] = f"drug:{inn_key}"
        DRUG_CATALOG[i] = _dc_replace(entry, aliases=tuple(merged))

    existing_combo_displays = {c.brand_display for c in COMBO_CATALOG}
    combo_idx_by_ing_set = {frozenset(i.lower() for i in c.ingredients_en): idx for idx, c in enumerate(COMBO_CATALOG)}
    for new_combo in build_global_extra_combos_v200(ComboProduct):
        if new_combo.brand_display in existing_combo_displays:
            continue
        safe_aliases = []
        for alias in new_combo.aliases:
            na = normalize_text(alias)
            if na and na not in claimed_aliases and na not in COUNTRY_SCOPED_BRANDS:
                safe_aliases.append(alias)
                claimed_aliases[na] = f"combo:{new_combo.brand_display}"
        if not safe_aliases:
            continue
        ing_set = frozenset(i.lower() for i in new_combo.ingredients_en)
        if ing_set in combo_idx_by_ing_set:
            # Consolidate into existing canonical combo (eliminates duplicate ingredient-set FDCs!)
            idx = combo_idx_by_ing_set[ing_set]
            prev = COMBO_CATALOG[idx]
            merged_aliases = list(prev.aliases)
            seen_prev = {normalize_text(a) for a in merged_aliases}
            for alias in safe_aliases:
                if normalize_text(alias) not in seen_prev:
                    merged_aliases.append(alias)
                    seen_prev.add(normalize_text(alias))
            COMBO_CATALOG[idx] = _dc_replace(prev, aliases=tuple(merged_aliases))
        else:
            COMBO_CATALOG.append(_dc_replace(new_combo, aliases=tuple(safe_aliases)))
            existing_combo_displays.add(new_combo.brand_display)
            combo_idx_by_ing_set[ing_set] = len(COMBO_CATALOG) - 1


def _apply_v230_supplements() -> None:
    from dataclasses import replace as _dc_replace
    from app.data.supplements_catalog import (
        DUAL_STATUS_RX_EXTRA_ALIASES_BY_INN,
        SUPPLEMENT_SUBTYPE_BY_INN,
        build_extra_supplements_v230,
    )

    existing_inns = {d.inn_en.lower() for d in DRUG_CATALOG}
    for new_supp in build_extra_supplements_v230(DrugEntry):
        if new_supp.inn_en.lower() not in existing_inns:
            DRUG_CATALOG.append(new_supp)
            existing_inns.add(new_supp.inn_en.lower())

    # Collect existing combo aliases so dual-status Rx brands NEVER collide with FDC combos (e.g. Ideos)
    combo_claimed = {
        normalize_text(tok)
        for c in COMBO_CATALOG
        for tok in (c.brand_display, *c.aliases)
    }

    for i, entry in enumerate(DRUG_CATALOG):
        inn_low = entry.inn_en.lower()
        sub = SUPPLEMENT_SUBTYPE_BY_INN.get(inn_low)
        rx_extras = DUAL_STATUS_RX_EXTRA_ALIASES_BY_INN.get(inn_low, ())
        merged_aliases = list(entry.aliases)
        seen_a = {normalize_text(a) for a in merged_aliases}
        for rx_a in rx_extras:
            na = normalize_text(rx_a)
            if na and na not in seen_a and na not in COUNTRY_SCOPED_BRANDS and na not in combo_claimed:
                merged_aliases.append(rx_a)
                seen_a.add(na)
        if sub is not None:
            DRUG_CATALOG[i] = _dc_replace(
                entry,
                aliases=tuple(merged_aliases),
                product_category="supplement",
                supplement_subtype=sub,
            )
        elif len(merged_aliases) > len(entry.aliases):
            DRUG_CATALOG[i] = _dc_replace(entry, aliases=tuple(merged_aliases))


def _apply_registered_waves() -> None:
    from app.data.wave_registry import apply_waves_to_drug_catalog

    apply_waves_to_drug_catalog(
        DRUG_CATALOG,
        COMBO_CATALOG,
        DrugEntry,
        ComboProduct,
        normalize_text,
        COUNTRY_SCOPED_BRANDS,
        lasa_denylist=_LASA_SILENT_DENYLIST,
    )


def _deduplicate_combo_catalog() -> None:
    """Consolidate any overlapping ingredient-set combos into a single canonical entry preserving all aliases."""
    from dataclasses import replace as _dc_replace

    deduped: list[ComboProduct] = []
    idx_by_set: dict[frozenset[str], int] = {}
    for combo in COMBO_CATALOG:
        key = frozenset(i.lower() for i in combo.ingredients_en)
        if key in idx_by_set:
            prev_idx = idx_by_set[key]
            prev = deduped[prev_idx]
            merged = list(prev.aliases)
            seen = {normalize_text(a) for a in merged}
            for a in combo.aliases:
                na = normalize_text(a)
                if na and na not in seen:
                    merged.append(a)
                    seen.add(na)
            deduped[prev_idx] = _dc_replace(prev, aliases=tuple(merged))
        else:
            idx_by_set[key] = len(deduped)
            deduped.append(combo)
    COMBO_CATALOG[:] = deduped


_apply_v105_expansion()
_apply_v110_expansion()
_apply_v120_expansion()
_apply_v290_expansion()
_apply_v2100_expansion()
_apply_v2110_expansion()
_apply_v200_global_brands()
_apply_v230_supplements()
_apply_registered_waves()
_deduplicate_combo_catalog()
_rebuild_drug_indexes()


def _levenshtein_bounded(a: str, b: str, max_dist: int = 2) -> int:
    if abs(len(a) - len(b)) > max_dist:
        return max_dist + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        row_min = i
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            val = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
            curr.append(val)
            if val < row_min:
                row_min = val
        if row_min > max_dist:
            return max_dist + 1
        prev = curr
    return prev[-1]


def _match_combo_by_ingredient_parts(raw: str) -> ComboProduct | None:
    """Resolve explicit multi-ingredient queries in ANY order (e.g. 'lamivudina + abacavir', 'ritonavir/darunavir') to an exact ComboProduct."""
    raw_no_ratio = _COMBO_SLASH_DOSE_REGEX.sub(" ", raw.strip())
    explicit_parts = re.split(r"\s*(?:\+|/|;|\bcon\b|\by\b|\band\b|\bplus\b)\s*", raw_no_ratio.strip(), flags=re.IGNORECASE)
    cleaned_parts = [p.strip() for p in explicit_parts if p.strip() and not re.fullmatch(r"\d+(?:[.,]\d+)?", p.strip())]

    candidate_lists: list[list[str]] = []
    if len(cleaned_parts) >= 2:
        candidate_lists.append(cleaned_parts)
    else:
        space_parts = _tokenize_combo_text(raw_no_ratio)
        if 2 <= len(space_parts) <= 4:
            candidate_lists.append(space_parts)

    for parts in candidate_lists:
        resolved_inns: set[str] = set()
        all_resolved = True
        for part in parts:
            pn = normalize_text(part)
            if not pn:
                all_resolved = False
                break
            entry = DRUG_BY_ALIAS.get(pn) or DRUG_BY_ALIAS.get(_strip_safe_packaging_tokens(pn))
            if entry is None:
                all_resolved = False
                break
            resolved_inns.add(entry.inn_en.lower())
        if all_resolved and len(resolved_inns) >= 2:
            combo_hit = COMBO_BY_INGREDIENT_SET.get(frozenset(resolved_inns))
            if combo_hit is not None:
                return combo_hit
    return None


_ROUTE_ONLY_TOKENS: frozenset[str] = frozenset({
    "iv", "im", "sc", "vo", "po", "it", "sl", "pr", "inh",
    "inhalado", "topico", "topica", "oral", "intraarterial",
})


def _split_top_level_delimiters(text: str) -> list[str]:
    """Split on '+', '/', ';', or word 'con' ONLY at parenthesis depth 0 so '(Carbidopa/Benserazida)' stays intact."""
    parts: list[str] = []
    depth = 0
    buf: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "(":
            depth += 1
            buf.append(ch)
            i += 1
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
            i += 1
        elif depth == 0 and ch in "+/;":
            parts.append("".join(buf))
            buf = []
            i += 1
        elif depth == 0 and text[i : i + 3].lower() == "con":
            prev_ok = i == 0 or not text[i - 1].isalnum()
            next_ok = (i + 3 == n) or not text[i + 3].isalnum()
            if prev_ok and next_ok:
                parts.append("".join(buf))
                buf = []
                i += 3
            else:
                buf.append(ch)
                i += 1
        else:
            buf.append(ch)
            i += 1
    parts.append("".join(buf))
    return parts


def split_multi_drug_input(raw: str) -> list[str]:
    """Split explicit user-entered combination strings like 'Omeprazol + Ibuprofeno' WITHOUT breaking known combos, synonym slashes, route slashes, or numeric slash-doses like 'Augmentine 500/125'."""
    norm = normalize_text(raw)
    stripped = _strip_safe_packaging_tokens(norm)
    if norm in COMBO_BY_ALIAS or norm in DRUG_BY_ALIAS or stripped in COMBO_BY_ALIAS or stripped in DRUG_BY_ALIAS:
        return [raw.strip()]
    # Protect numeric slash-doses (e.g. 500/125), liquid/BSA ratios (250 mg/5 mL), and inline slash frequencies (/día, /24h, c/12h) before splitting on '/'
    raw_no_ratio = _COMBO_SLASH_DOSE_REGEX.sub(" ", raw.strip())
    raw_no_ratio = _LIQUID_CONC_DOSE_REGEX.sub(" ", raw_no_ratio)
    raw_no_ratio = _INLINE_FREQ_PHRASE_RE.sub(" ", raw_no_ratio)
    norm_no_ratio = normalize_text(raw_no_ratio)
    pre_norm = normalize_text(_strip_parentheticals(raw_no_ratio))
    if (
        norm_no_ratio in COMBO_BY_ALIAS
        or norm_no_ratio in DRUG_BY_ALIAS
        or (pre_norm and (pre_norm in COMBO_BY_ALIAS or pre_norm in DRUG_BY_ALIAS))
    ):
        return [raw.strip()]
    if _match_combo_by_ingredient_parts(raw) is not None:
        return [raw.strip()]
    parts = _split_top_level_delimiters(raw_no_ratio.strip())
    cleaned = [p.strip() for p in parts if p.strip() and not re.fullmatch(r"\d+(?:[.,]\d+)?", p.strip())]
    if len(cleaned) <= 1:
        return [raw.strip()]
    # Protect route-only trailing slashes like 'Inmunoglobulina IV / SC' or 'Cefotaxima IV / IM'
    if all(normalize_text(p) in _ROUTE_ONLY_TOKENS for p in cleaned[1:]):
        return [raw.strip()]
    # Protect synonym slashes (only '/' with no '+' or ';') where every token maps to the SAME single DrugEntry
    if "/" in raw_no_ratio and "+" not in raw_no_ratio and ";" not in raw_no_ratio:
        resolved_entries = [DRUG_BY_ALIAS.get(normalize_text(p)) for p in cleaned]
        if all(e is not None for e in resolved_entries) and len({e.inn_en for e in resolved_entries if e is not None}) == 1:
            return [raw.strip()]
    return cleaned


def find_local_combo(query: str) -> ComboProduct | None:
    norm = normalize_text(query)
    if not norm:
        return None
    hit = COMBO_BY_ALIAS.get(norm)
    if hit:
        return hit
    stripped = _strip_safe_packaging_tokens(norm)
    if stripped and stripped != norm:
        hit2 = COMBO_BY_ALIAS.get(stripped)
        if hit2:
            return hit2
    # Never let ingredient-part combo heuristics hijack an exact single-INN catalog drug
    if norm in DRUG_BY_ALIAS or (stripped and stripped in DRUG_BY_ALIAS):
        return None
    return _match_combo_by_ingredient_parts(query)


def find_local_drug(query: str, country_iso2: str = "CL") -> tuple[DrugEntry | None, str | None]:
    norm = normalize_text(query)
    if not norm:
        return None, None

    # 1. Country-scoped homonymous brand resolution first
    if norm in COUNTRY_SCOPED_BRANDS:
        inn = COUNTRY_SCOPED_BRANDS[norm].get(country_iso2.upper())
        if inn and inn in DRUG_BY_INN_EN:
            return DRUG_BY_INN_EN[inn], query.strip()
        # Explicitly do NOT mis-map in other countries!
        return None, None

    # 2. Exact match on catalog INN or alias
    if norm in DRUG_BY_ALIAS:
        entry = DRUG_BY_ALIAS[norm]
        matched_alias = (
            None
            if norm in (normalize_text(entry.inn_en), normalize_text(entry.inn_es), _base_inn_es(entry.inn_es))
            else query.strip()
        )
        return entry, matched_alias

    # 3. Safe generic-box / salt / release-only suffix fallback (e.g. "Omeprazol Cinfa 20 mg", "Glafornil XR")
    stripped = _strip_safe_packaging_tokens(norm)
    if stripped and stripped != norm:
        if stripped in COUNTRY_SCOPED_BRANDS:
            inn = COUNTRY_SCOPED_BRANDS[stripped].get(country_iso2.upper())
            if inn and inn in DRUG_BY_INN_EN:
                return DRUG_BY_INN_EN[inn], query.strip()
            return None, None
        if stripped in DRUG_BY_ALIAS:
            entry = DRUG_BY_ALIAS[stripped]
            matched_alias = (
                None
                if stripped in (normalize_text(entry.inn_en), normalize_text(entry.inn_es), _base_inn_es(entry.inn_es))
                else query.strip()
            )
            return entry, matched_alias

    # 4. Safe single-token typo tolerance ONLY (NEVER silent LASA mis-mappings!):
    #    a) Unambiguous Spanish phonetic normalization (e.g. omeprasol -> omeprazol, klonazepam -> clonazepam)
    #    b) Strict edit distance == 1 with identical first 2 letters (for >=6 chars), blocked by LASA denylist!
    candidate = stripped or norm
    if " " not in candidate and len(candidate) >= 5 and candidate not in _LASA_SILENT_DENYLIST:
        phon_hits = DRUG_BY_PHONETIC.get(_phonetic_es(candidate), [])
        if len(phon_hits) == 1:
            entry = phon_hits[0]
            return entry, f"{query.strip()} → {entry.inn_es}"

        if len(candidate) >= 6:
            best_match: tuple[DrugEntry, str | None] | None = None
            matches_found: set[str] = set()
            for alias_key, entry in DRUG_BY_ALIAS.items():
                if " " in alias_key or len(alias_key) < 6:
                    continue
                if alias_key[:2] != candidate[:2]:
                    continue
                if _levenshtein_bounded(candidate, alias_key, 1) == 1:
                    matches_found.add(entry.inn_en)
                    matched = (
                        None
                        if alias_key in (normalize_text(entry.inn_en), normalize_text(entry.inn_es), _base_inn_es(entry.inn_es))
                        else alias_key
                    )
                    best_match = (entry, matched)
            # Only auto-commit if the dist=1 match is completely unambiguous (1 unique INN)!
            if len(matches_found) == 1 and best_match is not None:
                return best_match

    return None, None


def search_local_drugs(
    query: str,
    limit: int = 10,
    country_iso2: str = "CL",
    category: str = "all",
) -> list[tuple[DrugEntry | ComboProduct, str | None]]:
    norm = normalize_text(query)
    if not norm:
        return [(d, None) for d in DRUG_CATALOG[:limit]]

    stripped = _strip_safe_packaging_tokens(norm)
    query_variants = [norm] + ([stripped] if stripped and stripped != norm else [])
    iso = country_iso2.upper()

    scored: list[tuple[int, DrugEntry | ComboProduct, str | None, str]] = []
    seen_keys: set[str] = set()

    # 1. Country-scoped homonyms (exact country match ranks #0; show explicit disambiguation if matched in other countries!)
    for brand_key, country_map in COUNTRY_SCOPED_BRANDS.items():
        if any(brand_key == qv or brand_key.startswith(qv) for qv in query_variants):
            active_inn = country_map.get(iso)
            if active_inn and active_inn in DRUG_BY_INN_EN and f"drug:{active_inn}" not in seen_keys:
                entry = DRUG_BY_INN_EN[active_inn]
                seen_keys.add(f"drug:{active_inn}")
                scored.append((0 if brand_key in query_variants else 2, entry, f"{brand_key.title()} ({iso})", entry.inn_es))
            # Show explicit country-tagged alternatives so a user who hasn't switched country yet sees the right one!
            by_inn_countries: dict[str, list[str]] = {}
            for c_iso, c_inn in country_map.items():
                if c_inn != active_inn:
                    by_inn_countries.setdefault(c_inn, []).append(c_iso)
            for other_inn, c_list in by_inn_countries.items():
                if other_inn in DRUG_BY_INN_EN and f"drug:{other_inn}" not in seen_keys:
                    other_entry = DRUG_BY_INN_EN[other_inn]
                    seen_keys.add(f"drug:{other_inn}")
                    tag = "/".join(c_list[:3])
                    scored.append((2, other_entry, f"{brand_key.title()} (en {tag})", other_entry.inn_es))

    # 2. Single-ingredient catalog (pre-normalized index -> <2 ms lookup!):
    for entry, key, inn_es_norm, inn_en_norm, base_es_norm, alias_pairs, _ in _DRUG_SEARCH_INDEX:
        if key in seen_keys:
            continue
        best_score = 999
        matched_alias: str | None = None

        for qv in query_variants:
            if qv in (inn_es_norm, inn_en_norm, base_es_norm):
                best_score = 0
                matched_alias = None
                break
            elif (inn_es_norm.startswith(qv) or inn_en_norm.startswith(qv) or base_es_norm.startswith(qv)) and best_score > 2:
                best_score = 2
            elif (qv in inn_es_norm or qv in inn_en_norm) and best_score > 5:
                best_score = 5

            for alias, an in alias_pairs:
                if an == qv and best_score > 1:
                    best_score = 1
                    matched_alias = alias
                elif an.startswith(qv) and best_score > 3:
                    best_score = 3
                    matched_alias = alias
                elif qv in an and best_score > 6:
                    best_score = 6
                    matched_alias = alias

        if best_score < 999:
            seen_keys.add(key)
            scored.append((best_score, entry, matched_alias, entry.inn_es))

    # 3. FDC Combos: exact alias/brand = 1 (never beats exact single-drug INN = 0!), prefix = 4 (NEVER beats exact single alias = 1!), substring = 7
    _COMBO_DISCOVERY_MAP = {
        "vih": ("vih", "prep", "antirretroviral"),
        "hiv": ("vih", "prep", "antirretroviral"),
        "antirretroviral": ("vih", "antirretroviral"),
        "antirretrovirales": ("vih", "antirretroviral"),
        "antiretroviral": ("vih", "antirretroviral"),
        "antiretrovirales": ("vih", "antirretroviral"),
        "prep": ("prep",),
        "tuberculosis": ("antituberculoso",),
        "hepatitis c": ("hepatitis c",),
        "h pylori": ("pylori",),
        "pylori": ("pylori",),
        "parkinson": ("antiparkinsoniano", "levodopa"),
        "combinaciones": ("",),
        "combinacion": ("",),
        "combinado": ("",),
    }
    discovery_needles: tuple[str, ...] | None = None
    for qv in query_variants:
        if qv in _COMBO_DISCOVERY_MAP:
            discovery_needles = _COMBO_DISCOVERY_MAP[qv]
            break

    q_combo_tokens = _tokenize_combo_text(query)

    for combo, key, all_alias_pairs, discovery_haystack, _ in _COMBO_SEARCH_INDEX:
        if key in seen_keys:
            continue
        best = 999
        matched_alias = None
        for qv in query_variants:
            for alias, an in all_alias_pairs:
                if an == qv:
                    best, matched_alias = 1, alias
                    break
                elif an.startswith(qv) and best > 4:
                    best, matched_alias = 4, alias
                elif qv in an and best > 7:
                    best, matched_alias = 7, alias
            if best == 1:
                break

        if len(q_combo_tokens) >= 2 and best > 1:
            meta = _COMBO_SEARCH_META.get(combo.brand_display)
            if meta is not None:
                all_toks, ing_tok_sets = meta
                if all(
                    any(ct == qt or (len(qt) >= 3 and ct.startswith(qt)) for ct in all_toks)
                    for qt in q_combo_tokens
                ):
                    matched_ings = sum(
                        1
                        for its in ing_tok_sets
                        if any(
                            ct == qt or (len(qt) >= 3 and ct.startswith(qt))
                            for qt in q_combo_tokens
                            for ct in its
                        )
                    )
                    if matched_ings == len(ing_tok_sets) and len(q_combo_tokens) >= len(ing_tok_sets):
                        best = 1
                        matched_alias = None
                    elif matched_ings >= 2 and best > 3:
                        best = 3
                        matched_alias = None
                    elif best > 5:
                        best = 5
                        matched_alias = None

        if best == 999 and discovery_needles is not None:
            if any(not needle or needle in discovery_haystack for needle in discovery_needles):
                best = 6
                matched_alias = None
        if best < 999:
            seen_keys.add(key)
            scored.append((best, combo, matched_alias, combo.brand_display))

    # 4. Safe "Did you mean...?" fuzzy suggestions using precomputed normalized/phonetic keys
    if len(scored) < 3 and len(norm) >= 5 and norm not in _LASA_SILENT_DENYLIST:
        target = stripped or norm
        t_len = len(target)
        max_d = 1 if t_len < 8 else 2
        phon_target = _phonetic_es(target) if " " not in target else ""
        for entry, key, _, _, _, _, fuzzy_items in _DRUG_SEARCH_INDEX:
            if key in seen_keys:
                continue
            best_d = max_d + 1
            best_k = ""
            for ck, pk in fuzzy_items:
                if phon_target and pk == phon_target:
                    best_d, best_k = 0, ck
                    break
                if abs(len(ck) - t_len) > max_d:
                    continue
                d = _levenshtein_bounded(target, ck, max_d)
                if d < best_d:
                    best_d, best_k = d, ck
            if best_d <= max_d:
                seen_keys.add(key)
                scored.append((8 + best_d, entry, f"¿Quisiste decir {best_k or entry.inn_es}?", entry.inn_es))
        for combo, key, _, _, fuzzy_combo_aliases in _COMBO_SEARCH_INDEX:
            if key in seen_keys:
                continue
            best_d = max_d + 1
            best_k = ""
            for raw_alias, ck in fuzzy_combo_aliases:
                if abs(len(ck) - t_len) > max_d:
                    continue
                d = _levenshtein_bounded(target, ck, max_d)
                if d < best_d:
                    best_d, best_k = d, raw_alias
            if best_d <= max_d:
                seen_keys.add(key)
                scored.append((8 + best_d, combo, f"¿Quisiste decir {best_k}?", combo.brand_display))

    scored.sort(key=lambda item: (item[0], item[3]))
    from app.data.supplements_catalog import get_dual_status_profile, is_rx_medication_input

    cat = (category or "all").strip().lower()
    if cat == "supplement":
        scored = [
            item
            for item in scored
            if isinstance(item[1], DrugEntry)
            and item[1].product_category == "supplement"
            and not is_rx_medication_input(item[1].inn_en, query, item[2])
        ]
    elif cat == "medication":
        scored = [
            item
            for item in scored
            if isinstance(item[1], ComboProduct)
            or item[1].product_category != "supplement"
            or is_rx_medication_input(item[1].inn_en, query, item[2])
            or get_dual_status_profile(item[1].inn_en) is not None
        ]
    return [(obj, alias) for _, obj, alias, _ in scored[:limit]]
