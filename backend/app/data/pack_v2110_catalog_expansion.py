"""Modular Pack v2.11.0 (Ola 3 Completa — 100% Clean-Room Commercial Expansion):
- +43 net new hospital-to-outpatient & high-specialty INNs across ATC A–V (527 -> 570 drugs)
- +6 high-frequency FDC combinations (160 -> 166 FDCs: Spiolto Respimat, Ultibro Breezhaler,
  Enerzair Breezhaler, Atectura Breezhaler, Mucinex DM / Robitussin DM, Mifegymiso)
- Clean alias split: Spiolto separated from single tiotropium into a true 2-ingredient FDC
- Complete CYP450/transporter phenoconversion roles, PD risk tags, ACB/sedative burden,
  lifespan/organ alerts, NTI notes, exposure rules, transversal metadata, and pillbox sets.

GOVERNANCE & CLEAN-ROOM COMMERCIAL NOTICE:
- 100% original descriptive clinical metadata grounded strictly in public regulatory sources:
  FDA SPL / DailyMed (Public Domain), AEMPS CIMA Fichas Técnicas (Spain Law 37/2007 RISP),
  EMA EPAR SmPC, WHO Essential Medicines List / ATC, and CPIC (CC0).
- ZERO ingestion from restricted commercial or non-commercial (NC) databases.
- Strictly 0% PHI and 100% No-SaMD.
"""

from __future__ import annotations

# Clean separation of FDC alias previously attached to single-ingredient tiotropium
REMOVE_SINGLE_ALIASES_BY_INN_EN_V2110: dict[str, tuple[str, ...]] = {
    "tiotropium": ("spiolto",),
}


def build_extra_drugs_v2110(DrugEntry: type) -> list:
    """Return 43 net new Ola-3 hospital-to-outpatient & specialty DrugEntry items."""
    return [
        # ===================================================================
        # 1. HEMOSTASIA, ANEMIA, OB-GYN Y ANTÍDOTOS (ATC B, G, H, V — 9)
        # ===================================================================
        DrugEntry(
            inn_en="tinzaparin",
            inn_es="Tinzaparina (HBPM)",
            rxcui="69646",
            atc_code="B01AB10",
            therapeutic_class_es="Anticoagulante parenteral (heparina de bajo peso molecular)",
            aliases=(
                "tinzaparina", "tinzaparin", "tinzaparina sodica", "innohep",
            ),
            red_flag_symptoms_es=(
                "sangrado activo o hematomas extensos sin golpe",
                "orina rojiza o heces negras/alquitranadas",
                "dolor lumbar intenso o debilidad en piernas tras anestesia epidural",
            ),
            common_effects_es=("hematoma pequeño en el sitio de inyección", "elevación leve transitoria de transaminasas"),
            practical_tips_es=(
                "Inyectar vía subcutánea en el abdomen rotando el sitio cada día (no expulsar la burbuja de aire de la jeringa precargada salvo indicación).",
                "Por su mayor peso molecular presenta menor acumulación renal que otras HBPM en ERC moderada, pero requiere precaución y control en ERC grave (CrCl <20 mL/min).",
            ),
        ),
        DrugEntry(
            inn_en="epoetin alfa",
            inn_es="Epoetina alfa (Eritropoyetina)",
            rxcui="105694",
            atc_code="B03XA01",
            therapeutic_class_es="Agente estimulante de la eritropoyesis (anemia renal / oncológica)",
            aliases=(
                "epoetina alfa", "epoetin alfa", "eritropoyetina", "epoetina",
                "eprex", "epogen", "procrit", "binocrit", "abseamed", "eritrox",
            ),
            red_flag_symptoms_es=(
                "subida brusca de presión arterial o dolor de cabeza intenso",
                "hinchazón o dolor en una pierna o falta de aire súbita (trombosis)",
                "convulsiones o alteraciones visuales súbitas",
            ),
            common_effects_es=("aumento de la presión arterial", "dolor articular o síntomas pseudogripales leves"),
            practical_tips_es=(
                "Conservar refrigerada (2–8 °C) sin congelar ni agitar vigorosamente.",
                "Requiere reservas adecuadas de hierro y control periódico de hemoglobina y presión arterial (evitar sobrecorregir hemoglobina >11–12 g/dL por riesgo trombótico).",
            ),
        ),
        DrugEntry(
            inn_en="aminocaproic acid",
            inn_es="Ácido aminocaproico",
            rxcui="99",
            atc_code="B02AA01",
            therapeutic_class_es="Antifibrinolítico (control de sangrado agudo)",
            aliases=(
                "acido aminocaproico", "aminocaproic acid", "amicar", "caproamin", "caproamin fides",
            ),
            red_flag_symptoms_es=(
                "hinchazón o dolor en una pierna, dolor torácico o falta de aire (trombosis)",
                "dolor muscular intenso con orina oscura (rabdomiólisis en uso prolongado)",
                "hematuria con coágulos que impiden orinar (obstrucción ureteral)",
            ),
            common_effects_es=("náuseas o malestar gástrico", "mareo o congestión nasal"),
            practical_tips_es=(
                "Evitar su uso en hematuria de vías urinarias altas (riesgo de obstrucción por coágulos) o junto a anticonceptivos hormonales combinados.",
                "Respetar estrictamente la duración breve indicada por hematología o cirugía.",
            ),
        ),
        DrugEntry(
            inn_en="norethisterone",
            inn_es="Noretisterona (Noretindrona)",
            rxcui="7514",
            atc_code="G03DC02",
            therapeutic_class_es="Progestágeno (regulación menstrual / endometriosis / anticoncepción)",
            aliases=(
                "noretisterona", "noretindrona", "norethisterone", "norethindrone",
                "primolut nor", "primolut-nor", "micronor", "aygestin", "noriday",
            ),
            red_flag_symptoms_es=(
                "dolor o hinchazón en una pierna o dificultad respiratoria súbita",
                "coloración amarillenta de piel u ojos (ictericia)",
                "migraña intensa nueva o pérdida súbita de visión",
            ),
            common_effects_es=("sangrado intermenstrual (spotting)", "sensibilidad mamaria o retención leve de líquidos"),
            practical_tips_es=(
                "Los inductores enzimáticos potentes (rifampicina, carbamazepina, fenitoína, hierba de San Juan, bosentán) reducen notablemente su eficacia.",
                "Descartar embarazo antes de iniciar ciclos de dosis altas (5–10 mg).",
            ),
        ),
        DrugEntry(
            inn_en="mifepristone",
            inn_es="Mifepristona",
            rxcui="30121",
            atc_code="G03XB01",
            therapeutic_class_es="Antiprogestágeno y antagonista glucocorticoide (ginecología / síndrome de Cushing)",
            aliases=(
                "mifepristona", "mifepristone", "mifeprex", "mifegyne", "korlym", "ru486", "ru-486",
            ),
            red_flag_symptoms_es=(
                "sangrado vaginal abundante persistente (>2 compresas empapadas/hora durante 2 h)",
                "fiebre persistente, escalofríos o dolor abdominal intenso (>24 h)",
                "debilidad extrema, hipotensión o palpitaciones (insuficiencia suprarrenal / QT)",
            ),
            common_effects_es=("cólicos uterinos y sangrado vaginal esperado", "náuseas, fatiga o hipokalemia en uso crónico"),
            practical_tips_es=(
                "Es un inhibidor potente de CYP3A4 con vida media prolongada: revisar estatinas (simvastatina/lovastatina), anticoagulantes y corticoides sistémicos (antagoniza el efecto de prednisona/dexametasona).",
                "No usar junto a anticoagulación terapéutica sin protocolo hospitalario especializado.",
            ),
        ),
        DrugEntry(
            inn_en="oxytocin",
            inn_es="Oxitocina",
            rxcui="7824",
            atc_code="H01BB02",
            therapeutic_class_es="Hormona uterotónica (inducción / prevención hemorragia postparto)",
            aliases=(
                "oxitocina", "oxytocin", "syntocinon", "pitocin", "oxitocina iv",
            ),
            red_flag_symptoms_es=(
                "contracciones uterinas excesivas o dolor abdominal agudo",
                "confusión, cefalea intensa o convulsiones (hiponatremia / intoxicación hídrica)",
                "cambios bruscos de presión arterial o arritmias",
            ),
            common_effects_es=("náuseas o vómitos", "rubor o retención transitoria de agua en infusión prolongada"),
            practical_tips_es=(
                "Uso hospitalario bajo monitorización obstétrica continua; evitar grandes volúmenes de líquidos hipotónicos en infusión prolongada por riesgo de hiponatremia.",
                "Vigilar hipertensión grave si se combina con agentes vasoconstrictores o alcaloides ergóticos.",
            ),
        ),
        DrugEntry(
            inn_en="sugammadex",
            inn_es="Sugammadex (Reversor bloqueo neuromuscular)",
            rxcui="1729577",
            atc_code="V03AB35",
            therapeutic_class_es="Antídoto / agente reversor selectivo de rocuronio y vecuronio (anestesia)",
            aliases=(
                "sugammadex", "bridion",
            ),
            red_flag_symptoms_es=(
                "reacción alérgica inmediata (urticaria, hinchazón facial, broncoespasmo)",
                "bradicardia marcada inmediata tras administración",
                "reaparición de debilidad muscular postoperatoria",
            ),
            common_effects_es=("alteración pasajera del gusto", "náuseas o tos postoperatoria"),
            practical_tips_es=(
                "ALERTA DE ALTA HOSPITALARIA: encapsula progestágenos y reduce la eficacia de los anticonceptivos hormonales (orales, parche, anillo, implante o DIU hormonal) equivalente a 1 dosis olvidada: usar método de barrera adicional durante 7 días tras la cirugía.",
                "No recomendado en ERC grave (CrCl <30 mL/min) salvo valoración específica de anestesiología.",
            ),
        ),
        DrugEntry(
            inn_en="calcium folinate",
            inn_es="Folinato cálcico (Leucovorina / Ácido folínico)",
            rxcui="6313",
            atc_code="V03AF03",
            therapeutic_class_es="Antídoto / rescate antifolato (rescate de metotrexato y modulación oncológica)",
            aliases=(
                "folinato calcico", "calcium folinate", "leucovorina", "leucovorin",
                "acido folinico", "folinic acid", "lederfolin", "isovorin", "levofolinato",
            ),
            red_flag_symptoms_es=(
                "diarrea profusa, llagas bucales severas o fiebre si se usa junto a fluorouracilo/capecitabina",
                "reacción alérgica cutánea o dificultad respiratoria",
            ),
            common_effects_es=("molestia gastrointestinal leve", "reacción alérgica rara"),
            practical_tips_es=(
                "Es el antídoto de rescate frente a toxicidad por metotrexato; NO confundir con ácido fólico estándar en rescates de alta dosis.",
                "Potencia intensamente tanto la eficacia como la toxicidad digestiva y medular de 5-fluorouracilo y capecitabina (riesgo mortal si se administra por error fuera de protocolo).",
            ),
        ),
        DrugEntry(
            inn_en="flumazenil",
            inn_es="Flumazenil (Antídoto benzodiacepinas)",
            rxcui="4457",
            atc_code="V03AB25",
            therapeutic_class_es="Antagonista específico de benzodiacepinas (urgencias / sedación)",
            aliases=(
                "flumazenil", "anexate", "romazicon", "flumazenilo",
            ),
            red_flag_symptoms_es=(
                "convulsiones súbitas o estatus epiléptico",
                "arritmias cardíacas graves (especialmente en co-ingesta de tricíclicos)",
                "resedación a los 30–60 minutos de la dosis inicial",
            ),
            common_effects_es=("agitación, ansiedad o temblor agudo", "náuseas, vértigo o palpitaciones"),
            practical_tips_es=(
                "CONTRAINDICADO en intoxicación mixta con antidepresivos tricíclicos (amitriptilina, nortriptilina, clomipramina) o en pacientes con uso crónico de benzodiacepinas para epilepsia por alto riesgo de convulsiones refractarias.",
                "Su vida media (~50 min) es mucho más corta que la de la mayoría de benzodiacepinas: vigilar resedación.",
            ),
        ),

        # ===================================================================
        # 2. INFECTOLOGÍA, ANTIPARASITARIOS, RESPIRATORIO, DERMATO Y OFTALMO (12)
        # ===================================================================
        DrugEntry(
            inn_en="lymecycline",
            inn_es="Limeciclina",
            rxcui="28913",
            atc_code="J01AA04",
            therapeutic_class_es="Antibiótico tetraciclina (acné moderado-grave / infecciones respiratorias)",
            aliases=(
                "limeciclina", "lymecycline", "tetralysal", "lymecyclin",
            ),
            red_flag_symptoms_es=(
                "dolor de cabeza intenso con visión borrosa o doble (hipertensión intracraneal)",
                "quemadura solar exagerada tras breve exposición al sol",
                "dolor retroesternal al tragar (esofagitis)",
            ),
            common_effects_es=("náuseas o molestia gástrica", "fotosensibilidad cutánea"),
            practical_tips_es=(
                "Tragar con un vaso lleno de agua estando erguido y esperar >=30 min antes de acostarse; separar >=2–3 h de calcio, hierro, magnesio, zinc y antiácidos.",
                "NUNCA combinar con isotretinoína u otros retinoides sistémicos (riesgo de pseudotumor cerebral); contraindicada en embarazo y menores de 8 años.",
            ),
        ),
        DrugEntry(
            inn_en="indacaterol",
            inn_es="Indacaterol (Inhalador LABA 24 h)",
            rxcui="1111011",
            atc_code="R03AC18",
            therapeutic_class_es="Broncodilatador beta-2 agonista de acción ultralarga (EPOC)",
            aliases=(
                "indacaterol", "onbrez", "onbrez breezhaler", "arcapta", "hirobris",
            ),
            red_flag_symptoms_es=(
                "broncoespasmo paradójico inmediato tras inhalar",
                "palpitaciones intensas, dolor torácico o temblor severo",
                "empeoramiento progresivo de la falta de aire",
            ),
            common_effects_es=("tos breve tras la inhalación", "sequedad o irritación leve de garganta"),
            practical_tips_es=(
                "Cápsulas exclusivamente PARA INHALACIÓN con dispositivo Breezhaler (NUNCA tragar). No sirve como inhalador de rescate rápido.",
                "En asma jamás debe usarse sin un corticoide inhalado acompañante.",
            ),
        ),
        DrugEntry(
            inn_en="olodaterol",
            inn_es="Olodaterol (Inhalador LABA 24 h)",
            rxcui="1547607",
            atc_code="R03AC19",
            therapeutic_class_es="Broncodilatador beta-2 agonista de acción ultralarga (EPOC)",
            aliases=(
                "olodaterol", "striverdi", "striverdi respimat",
            ),
            red_flag_symptoms_es=(
                "dificultad respiratoria aguda o silbidos inmediatos tras inhalar",
                "palpitaciones fuertes o dolor de pecho",
            ),
            common_effects_es=("nasofaringitis leve", "mareo o temblor suave"),
            practical_tips_es=(
                "Inhalador de mantenimiento 1 vez al día (2 pulsaciones seguidas en Respimat); no es de rescate ante crisis aguda.",
                "Evitar betabloqueadores no selectivos (propranolol, timolol colirio) y no duplicar con otros LABA.",
            ),
        ),
        DrugEntry(
            inn_en="terbutaline",
            inn_es="Terbutalina",
            rxcui="10368",
            atc_code="R03AC03",
            therapeutic_class_es="Broncodilatador beta-2 agonista de acción corta (rescate asma/EPOC)",
            aliases=(
                "terbutalina", "terbutaline", "terbasmin", "bricanyl", "terbasmin turbuhaler",
            ),
            red_flag_symptoms_es=(
                "palpitaciones rápidas (>110 lpm), dolor de pecho o mareo",
                "necesidad frecuente de rescate (>2 veces/semana: señal de asma mal controlada)",
                "debilidad muscular o calambres intensos (hipokalemia)",
            ),
            common_effects_es=("temblor fino de manos", "nerviosismo o palpitaciones leves"),
            practical_tips_es=(
                "En asma las guías desaconsejan usar SABA en monoterapia sin corticoide inhalado controlador.",
                "Los betabloqueadores no selectivos antagonizan su efecto broncodilatador y pueden desencadenar broncoespasmo.",
            ),
        ),
        DrugEntry(
            inn_en="xylometazoline",
            inn_es="Xilometazolina (Descongestivo nasal)",
            rxcui="11381",
            atc_code="R01AA07",
            therapeutic_class_es="Descongestivo nasal vasoconstrictor tópico (uso muy breve)",
            aliases=(
                "xilometazolina", "xylometazoline", "otrivin", "otrivina", "rhinomer plus", "nasic",
            ),
            red_flag_symptoms_es=(
                "congestión de rebote cada vez peor tras >3–5 días de uso (rinitis medicamentosa)",
                "palpitaciones intensas o subida brusca de presión arterial",
                "mareo severo o agitación en niños pequeños",
            ),
            common_effects_es=("sequedad o escozor nasal leve", "estornudos pasajeros"),
            practical_tips_es=(
                "Limitar estrictamente a un máximo de 3 a 5 días consecutivos para evitar congestión de rebote (dependencia nasal).",
                "Evitar en hipertensión mal controlada, cardiopatía isquémica o uso de inhibidores MAO / linezolid.",
            ),
        ),
        DrugEntry(
            inn_en="cefepime",
            inn_es="Cefepima",
            rxcui="20481",
            atc_code="J01DE01",
            therapeutic_class_es="Antibiótico cefalosporina de 4.ª generación (uso hospitalario/OPAT)",
            aliases=(
                "cefepima", "cefepime", "maxipime", "maxipima",
            ),
            red_flag_symptoms_es=(
                "confusión nueva, somnolencia marcada, mioclonías o convulsiones (neurotoxicidad en ERC)",
                "reacción alérgica inmediata (urticaria, hinchazón, disnea)",
                "diarrea acuosa persistente con fiebre (C. difficile)",
            ),
            common_effects_es=("diarrea leve o náuseas", "exantema cutáneo leve"),
            practical_tips_es=(
                "ALERTA RENAL CRÍTICA: requiere ajuste estricto de dosis e intervalo si CrCl <=60 mL/min; la sobredosis en ERC causa encefalopatía y estatus epiléptico no convulsivo (frecuentemente confundido con delirium).",
                "Vigilar función renal si se combina con aminoglucósidos o diuréticos de asa en dosis altas.",
            ),
        ),
        DrugEntry(
            inn_en="valganciclovir",
            inn_es="Valganciclovir",
            rxcui="285018",
            atc_code="J05AB14",
            therapeutic_class_es="Antiviral anti-citomegalovirus (trasplante / inmunodepresión)",
            aliases=(
                "valganciclovir", "valcyte", "valganciclovir oral",
            ),
            red_flag_symptoms_es=(
                "fiebre, dolor de garganta, sangrados inusuales o fatiga extrema (neutropenia/pancitopenia)",
                "disminución brusca de la orina o hinchazón (deterioro renal)",
                "confusión o convulsiones por acumulación en ERC",
            ),
            common_effects_es=("diarrea o náuseas", "descenso de glóbulos blancos o plaquetas"),
            practical_tips_es=(
                "Tomar SIEMPRE CON ALIMENTOS y tragar entero SIN PARTIR NI TRITURAR (agente potencialmente teratogénico y carcinogénico: evitar contacto cutáneo con polvo).",
                "Requiere ajuste renal estricto según CrCl y hemograma frecuente; no es intercambiable comprimido a comprimido con ganciclovir oral.",
            ),
        ),
        DrugEntry(
            inn_en="amphotericin b",
            inn_es="Anfotericina B (Liposomal / IV)",
            rxcui="732",
            atc_code="J02AA01",
            therapeutic_class_es="Antifúngico polieno sistémico (micosis invasivas graves)",
            aliases=(
                "anfotericina b", "amphotericin b", "ambisome", "fungizone", "abelcet", "anfotericina liposomal",
            ),
            red_flag_symptoms_es=(
                "disminución de la orina o elevación rápida de creatinina (nefrotoxicidad)",
                "debilidad muscular, calambres o palpitaciones (hipokalemia/hipomagnesemia severas)",
                "fiebre con escalofríos intensos o falta de aire durante la infusión",
            ),
            common_effects_es=("hipokalemia e hipomagnesemia", "reacción febril o escalofríos relacionados con la infusión"),
            practical_tips_es=(
                "ALERTA DE FORMULACIÓN (ISMP): la anfotericina B convencional (desoxicolato) y la liposomal (AmBisome) NO son intercambiables mg a mg (confundir dosis es mortal).",
                "Vigilar diariamente creatinina, potasio y magnesio (la hipokalemia dispara la toxicidad por digoxina).",
            ),
        ),
        DrugEntry(
            inn_en="adapalene",
            inn_es="Adapaleno (Retinoide tópico)",
            rxcui="60223",
            atc_code="D10AD03",
            therapeutic_class_es="Retinoide dermatológico tópico (acné vulgar)",
            aliases=(
                "adapaleno", "adapalene", "differin", "adaferin",
            ),
            red_flag_symptoms_es=(
                "enrojecimiento intenso con ampollas, fisuras o hinchazón facial severa",
                "reacción alérgica cutánea grave",
            ),
            common_effects_es=("sequedad, descamación leve y tirantez inicial", "sensibilidad solar aumentada"),
            practical_tips_es=(
                "Aplicar una capa muy fina por la noche sobre piel seca y usar protector solar diario; evitar en embarazo por precaución de clase retinoide.",
                "Evitar superponer otros exfoliantes agresivos o retinoides orales salvo indicación dermatológica.",
            ),
        ),
        DrugEntry(
            inn_en="olopatadine",
            inn_es="Olopatadina (Colirio antialérgico)",
            rxcui="135391",
            atc_code="S01GX09",
            therapeutic_class_es="Antihistamínico y estabilizador mastocitario oftálmico (conjuntivitis alérgica)",
            aliases=(
                "olopatadina", "olopatadine", "patanol", "pataday", "opatanol", "alergoftal olopatadina",
            ),
            red_flag_symptoms_es=(
                "dolor ocular agudo, pérdida brusca de visión o secreción purulenta",
                "hinchazón palpebral intensa tras aplicar la gota",
            ),
            common_effects_es=("escozor pasajero al instilar", "sequedad ocular leve"),
            practical_tips_es=(
                "Retirar lentes de contacto blandos antes de aplicar y esperar al menos 10–15 minutos para volver a colocarlos.",
                "Si se usan varios colirios, espaciarlos al menos 5 minutos entre sí.",
            ),
        ),
        DrugEntry(
            inn_en="guaifenesin",
            inn_es="Guaifenesina (Expectorante)",
            rxcui="5032",
            atc_code="R05CA03",
            therapeutic_class_es="Expectorante mucolítico OTC (tos productiva)",
            aliases=(
                "guaifenesina", "guaifenesin", "mucinex", "robitussin", "guayacolato", "tussin",
            ),
            red_flag_symptoms_es=(
                "tos persistente >7–10 días con fiebre alta o dificultad para respirar",
                "erupción cutánea o reacción alérgica",
            ),
            common_effects_es=("náuseas leves si se excede dosis", "mareo leve"),
            practical_tips_es=(
                "Beber abundante agua para facilitar la fluidificación de secreciones.",
                "Revisar siempre la etiqueta de jarabes comerciales: muchas versiones («DM», «CF», «PE») añaden dextrometorfano o fenilefrina con interacciones relevantes.",
            ),
        ),
        DrugEntry(
            inn_en="benznidazole",
            inn_es="Benznidazol (Antichagásico 1.ª línea)",
            rxcui="1439",
            atc_code="P01CA02",
            therapeutic_class_es="Antiparasitario nitroimidazol (primera línea en enfermedad de Chagas)",
            aliases=(
                "benznidazol", "benznidazole", "rochagan", "abarax", "radanil", "benznidazol elea",
            ),
            red_flag_symptoms_es=(
                "erupción cutánea extensa, ampollas o fiebre (dermatitis grave / DRESS)",
                "hormigueo, ardor o adormecimiento en manos o pies (neuropatía periférica)",
                "fiebre o dolor de garganta inexplicables (leucopenia/agranulocitosis)",
            ),
            common_effects_es=("dermatitis alérgica leve-moderada en las primeras 2 semanas", "pérdida de apetito o náuseas"),
            practical_tips_es=(
                "PROHIBIDO consumir alcohol durante todo el tratamiento (60 días): provoca reacción tipo disulfiram intensa.",
                "Contraindicado en embarazo y lactancia; administrar tras comidas en 2 tomas diarias y controlar hemograma/función hepática.",
            ),
        ),

        # ===================================================================
        # 3. CARDIOMETABÓLICO, LÍPIDOS, GI Y UROLOGÍA-GOTA (ATC C, A, M — 10)
        # ===================================================================
        DrugEntry(
            inn_en="evolocumab",
            inn_es="Evolocumab (Anti-PCSK9)",
            rxcui="1665684",
            atc_code="C10AX13",
            therapeutic_class_es="Anticuerpo monoclonal hipolipemiante inhibidor de PCSK9 (inyectable SC)",
            aliases=(
                "evolocumab", "repatha", "repatha sureclick",
            ),
            red_flag_symptoms_es=(
                "reacción alérgica grave (angioedema, urticaria extensa, dificultad respiratoria)",
            ),
            common_effects_es=("enrojecimiento leve en sitio de inyección", "síntomas nasofaríngeos o dolor lumbar leve"),
            practical_tips_es=(
                "Inyección subcutánea cada 14 días (140 mg) o 1 vez al mes (420 mg); dejar atemperar 30 min antes de aplicar y conservar en refrigerador (2–8 °C).",
                "No presenta interacciones farmacocinéticas CYP450 relevantes con estatinas ni anticoagulantes.",
            ),
        ),
        DrugEntry(
            inn_en="inclisiran",
            inn_es="Inclisirán (siRNA anti-PCSK9)",
            rxcui="2588243",
            atc_code="C10AX16",
            therapeutic_class_es="ARN pequeño de interferencia hipolipemiante (inyectable SC semestral)",
            aliases=(
                "inclisiran", "inclisirán", "leqvio",
            ),
            red_flag_symptoms_es=(
                "reacción cutánea severa o alérgica tras la inyección",
            ),
            common_effects_es=("dolor, enrojecimiento o erupción leve en el lugar de inyección",),
            practical_tips_es=(
                "Administrado por profesional sanitario vía subcutánea: dosis inicial, refuerzo a los 3 meses y luego 1 vez CADA 6 MESES (nunca semanal ni mensual).",
                "Sin interacciones CYP450/transportadores clínicamente relevantes con estatinas o ezetimiba.",
            ),
        ),
        DrugEntry(
            inn_en="bosentan",
            inn_es="Bosentán",
            rxcui="75207",
            atc_code="C02KX01",
            therapeutic_class_es="Antagonista dual de receptores de endotelina (hipertensión pulmonar / úlceras digitales)",
            aliases=(
                "bosentan", "bosentán", "tracleer", "stayveer",
            ),
            red_flag_symptoms_es=(
                "ojos o piel amarillentos, orina oscura o náuseas persistentes (hepatotoxicidad grave)",
                "retención rápida de líquidos o hinchazón de tobillos/falta de aire",
                "retraso menstrual o sospecha de embarazo (TERATÓGENO ABSOLUTO)",
            ),
            common_effects_es=("cefalea o congestión nasal", "elevación de transaminasas o descenso de hemoglobina"),
            practical_tips_es=(
                "TERATÓGENO GRAVE E INDUCTOR POTENTE CYP3A4/CYP2C9: anula la eficacia de los anticonceptivos hormonales (exige doble método anticonceptivo + prueba de embarazo y transaminasas MENSUALES).",
                "CONTRAINDICADO con ciclosporina y glibenclamida; reduce niveles de warfarina, estatinas, sildenafilo y ACOD.",
            ),
        ),
        DrugEntry(
            inn_en="mexiletine",
            inn_es="Mexiletina",
            rxcui="6926",
            atc_code="C01BB02",
            therapeutic_class_es="Antiarrítmico clase IB / bloqueador canales de sodio (arritmias ventriculares / miotonía)",
            aliases=(
                "mexiletina", "mexiletine", "mexitil", "namuscla",
            ),
            red_flag_symptoms_es=(
                "palpitaciones sostenidas, síncope o empeoramiento de arritmia (proarritmia)",
                "mareo intenso, visión borrosa, temblor severo o convulsiones (toxicidad SNC)",
                "fiebre con erupción extensa o ictericia",
            ),
            common_effects_es=("ardor o náuseas gástricas", "temblor fino o mareo leve"),
            practical_tips_es=(
                "FÁRMACO DE MARGEN TERAPÉUTICO ESTRECHO (NTI): tomar SIEMPRE con alimento para proteger el estómago.",
                "Es sustrato CYP2D6/CYP1A2 e inhibidor potente de CYP1A2 (dispara niveles de teofilina y tizanidina); evitar ciprofloxacino y fluvoxamina.",
            ),
        ),
        DrugEntry(
            inn_en="midodrine",
            inn_es="Midodrina",
            rxcui="6963",
            atc_code="C01CA17",
            therapeutic_class_es="Agonista alfa-1 adrenérgico oral (hipotensión ortostática neurogénica grave)",
            aliases=(
                "midodrina", "midodrine", "gutron", "proamatine", "orvaten",
            ),
            red_flag_symptoms_es=(
                "dolor de cabeza pulsátil al acostarse, visión borrosa o presión arterial muy alta en decúbito",
                "pulso muy lento (<50 lpm) con mareo (bradicardia refleja)",
                "dificultad para orinar (retención urinaria)",
            ),
            common_effects_es=("hormigueo en el cuero cabelludo o piel de gallina (piloerección)", "picor o escalofríos leves"),
            practical_tips_es=(
                "REGLA HORARIA CLAVE: tomar la última dosis al menos 4 HORAS ANTES DE ACOSTARSE (nunca después de las 18:00 h) para prevenir hipertensión supina severa.",
                "Vigilar bradicardia excesiva junto a digoxina o betabloqueantes y pico hipertensivo con fludrocortisona o descongestivos.",
            ),
        ),
        DrugEntry(
            inn_en="bezafibrate",
            inn_es="Bezafibrato",
            rxcui="1525",
            atc_code="C10AB02",
            therapeutic_class_es="Fibrato hipolipemiante (hipertrigliceridemia severa / dislipidemia mixta)",
            aliases=(
                "bezafibrato", "bezafibrate", "bezalip", "eulitop", "difaterol", "cedur",
            ),
            red_flag_symptoms_es=(
                "dolor o debilidad muscular intensa con orina oscura (rabdomiólisis)",
                "sangrado inusual si se combina con warfarina/acenocumarol",
                "dolor abdominal agudo en cuadrante superior derecho (cálculos biliares)",
            ),
            common_effects_es=("molestia gástrica leve", "elevación reversible de creatinina"),
            practical_tips_es=(
                "Tomar con comida; contraindicado en ERC grave (CrCl <15–30 mL/min o diálisis) y requiere reducción a 1 comprimido de 200 mg cada 24–48 h en ERC moderada.",
                "Potencia el efecto de anticoagulantes cumarínicos y aumenta el riesgo muscular combinado con estatinas.",
            ),
        ),
        DrugEntry(
            inn_en="racecadotril",
            inn_es="Racecadotrilo",
            rxcui="1294899",
            atc_code="A07XA04",
            therapeutic_class_es="Antidiarreico antisecretor intestinal (inhibidor de encefalinasa)",
            aliases=(
                "racecadotrilo", "racecadotril", "hidrasec", "tiorfan", "tiorfan lactantes", "hidrasec lactantes",
            ),
            red_flag_symptoms_es=(
                "hinchazón de labios, lengua, párpados o garganta (angioedema — riesgo elevado con IECA)",
                "diarrea con sangre, fiebre alta o deshidratación severa",
            ),
            common_effects_es=("dolor de cabeza leve", "erupción cutánea poco frecuente"),
            practical_tips_es=(
                "Siempre acompañar con solución de rehidratación oral; uso acotado habitualmente a <=7 días.",
                "PRECAUCIÓN CON IECA (enalapril, lisinopril, ramipril): la combinación suma inhibición de degradación de bradicinina y eleva el riesgo de angioedema.",
            ),
        ),
        DrugEntry(
            inn_en="prucalopride",
            inn_es="Prucaloprida",
            rxcui="1190220",
            atc_code="A06AX05",
            therapeutic_class_es="Procinético agonista selectivo 5-HT4 (estreñimiento crónico idiopático)",
            aliases=(
                "prucaloprida", "prucalopride", "resolor", "motegrity", "prucaloprid",
            ),
            red_flag_symptoms_es=(
                "dolor abdominal severo o diarrea intensa persistente",
                "cambios inusuales del estado de ánimo o pensamientos depresivos nuevos",
            ),
            common_effects_es=("cefalea o náuseas en los primeros días", "dolor abdominal leve o diarrea inicial"),
            practical_tips_es=(
                "Ajustar a 1 mg/día en ERC grave (CrCl <30 mL/min) y valorar inicio en 1 mg/día en mayores de 65 años.",
                "A diferencia de procinéticos antiguos (cisaprida), es altamente selectivo 5-HT4 sin prolongación QTc relevante a dosis estándar.",
            ),
        ),
        DrugEntry(
            inn_en="pinaverium",
            inn_es="Bromuro de pinaverio",
            rxcui="33587",
            atc_code="A03AX04",
            therapeutic_class_es="Antiespasmódico intestinal selectivo (síndrome de intestino irritable)",
            aliases=(
                "pinaverio", "bromuro de pinaverio", "pinaverium", "pinaverium bromide",
                "dicetel", "eldicet", "distental", "spasmodil",
            ),
            red_flag_symptoms_es=(
                "dolor intenso al tragar o ardor retroesternal agudo (úlcera esofágica por mal uso)",
                "reacción cutánea alérgica o hinchazón facial",
            ),
            common_effects_es=("molestia abdominal leve", "estreñimiento o náuseas suaves"),
            practical_tips_es=(
                "REGLA DE SEGURIDAD ESOFÁGICA: tragar el comprimido ENTERO (sin masticar ni chupar) EN MEDIO DE UNA COMIDA con un vaso lleno de agua; JAMÁS tomar justo antes de acostarse.",
                "Mínima absorción sistémica (<10 %) y prácticamente libre de efectos anticolinérgicos sistémicos en mayores.",
            ),
        ),
        DrugEntry(
            inn_en="benzbromarone",
            inn_es="Benzbromarona",
            rxcui="1429",
            atc_code="M04AB03",
            therapeutic_class_es="Hipouricemiante uricosúrico (gota refractaria / intolerancia a alopurinol)",
            aliases=(
                "benzbromarona", "benzbromarone", "urinorm", "narcaricina", "desuric",
            ),
            red_flag_symptoms_es=(
                "ictericia (piel u ojos amarillos), orina oscura, picor generalizado o fatiga severa (hepatotoxicidad fulminante)",
                "dolor lumbar agudo tipo cólico o sangre en orina (litiasis úrica)",
                "sangrados inusuales si se toma warfarina o acenocumarol",
            ),
            common_effects_es=("diarrea leve", "brote inicial de gota o cálculos de ácido úrico"),
            practical_tips_es=(
                "Inhibidor MUY POTENTE de CYP2C9: dispara el INR y el riesgo hemorrágico con warfarina y acenocumarol.",
                "Beber abundante agua (>=2 L/día) para evitar cálculos renales y controlar transaminasas hepáticas periódicamente (contraindicado en hepatopatía o litiasis úrica).",
            ),
        ),

        # ===================================================================
        # 4. NEUROLOGÍA, MIGRAÑA, INMUNOLOGÍA Y ONCOLOGÍA (ATC N, L — 12)
        # ===================================================================
        DrugEntry(
            inn_en="ropinirole",
            inn_es="Ropinirol",
            rxcui="72302",
            atc_code="N04BC04",
            therapeutic_class_es="Agonista dopaminérgico no ergótico (Parkinson / piernas inquietas)",
            aliases=(
                "ropinirol", "ropinirole", "requip", "requip prolib", "adartrel", "rolpryna",
            ),
            red_flag_symptoms_es=(
                "episodios súbitos de sueño al conducir o hablar (ataques de sueño)",
                "alucinaciones, confusión o conductas impulsivas nuevas (juego, compras, hipersexualidad)",
                "desmayo o mareo brusco al ponerse de pie",
            ),
            common_effects_es=("náuseas o somnolencia", "mareo ortostático o edema en tobillos"),
            practical_tips_es=(
                "Sustrato de CYP1A2: ciprofloxacino y fluvoxamina multiplican sus niveles (toxicidad dopaminérgica); los cambios en tabaquismo también alteran su concentración.",
                "NUNCA suspender de golpe (riesgo de síndrome de abstinencia agonista dopaminérgico o síndrome neuroléptico maligno).",
            ),
        ),
        DrugEntry(
            inn_en="galantamine",
            inn_es="Galantamina",
            rxcui="4637",
            atc_code="N06DA04",
            therapeutic_class_es="Inhibidor de acetilcolinesterasa (demencia tipo Alzheimer leve-moderada)",
            aliases=(
                "galantamina", "galantamine", "reminyl", "razadyne", "galantamina lp",
            ),
            red_flag_symptoms_es=(
                "pulso muy lento (<50 lpm), mareo intenso o desmayo (bradicardia / bloqueo AV)",
                "reacción cutánea grave con ampollas o fiebre (SSJ/PEGA)",
                "vómitos persistentes, pérdida marcada de peso o sangrado digestivo",
            ),
            common_effects_es=("náuseas, diarrea o falta de apetito inicial", "mareo o pérdida leve de peso"),
            practical_tips_es=(
                "Tomar SIEMPRE con alimentos (preferiblemente desayuno en cápsulas de liberación prolongada) y mantener buena hidratación.",
                "Evitar fármacos anticolinérgicos (anulan su efecto cognitivo) y vigilar pulso si se combina con betabloqueantes, digoxina o calcioantagonistas no DHP.",
            ),
        ),
        DrugEntry(
            inn_en="trihexyphenidyl",
            inn_es="Trihexifenidilo",
            rxcui="10811",
            atc_code="N04AA01",
            therapeutic_class_es="Anticolinérgico central (parkinsonismo / síntomas extrapiramidales por antipsicóticos)",
            aliases=(
                "trihexifenidilo", "trihexyphenidyl", "artane", "tonaril", "benzhexol", "parkinane",
            ),
            red_flag_symptoms_es=(
                "confusión aguda, alucinaciones o desorientación (delirium anticolinérgico)",
                "dolor ocular severo con ojo rojo y halos (glaucoma agudo de ángulo cerrado)",
                "incapacidad para orinar o fiebre sin sudoración en días calurosos",
            ),
            common_effects_es=("boca seca y visión borrosa", "estreñimiento o taquicardia leve"),
            practical_tips_es=(
                "Carga anticolinérgica máxima (ACB 3): evitar en personas mayores o con demencia (antagoniza a donepezilo/rivastigmina/galantamina).",
                "No suspender bruscamente en pacientes con parkinsonismo (riesgo de rebote motor severo).",
            ),
        ),
        DrugEntry(
            inn_en="cinnarizine",
            inn_es="Cinarizina",
            rxcui="2531",
            atc_code="N07CA02",
            therapeutic_class_es="Antivertiginoso bloqueador cálcico / antihistamínico H1",
            aliases=(
                "cinarizina", "cinnarizine", "stugeron", "stugeril", "stugeron forte", "cinarizina forte",
            ),
            red_flag_symptoms_es=(
                "temblor nuevo, rigidez muscular, lentitud al caminar o expresión facial rígida (parkinsonismo farmacológico)",
                "depresión nueva o somnolencia excesiva con caídas",
            ),
            common_effects_es=("somnolencia", "aumento de peso o malestar digestivo"),
            practical_tips_es=(
                "Evitar su uso prolongado, especialmente en mayores de 65 años o pacientes con enfermedad de Parkinson (causa frecuente y reversible de parkinsonismo inducido por fármacos).",
                "Tomar después de las comidas y evitar alcohol u otros sedantes.",
            ),
        ),
        DrugEntry(
            inn_en="eletriptan",
            inn_es="Eletriptán",
            rxcui="319864",
            atc_code="N02CC06",
            therapeutic_class_es="Triptán antimigrañoso agonista 5-HT1B/1D (crisis aguda)",
            aliases=(
                "eletriptan", "eletriptán", "relpax", "relert",
            ),
            red_flag_symptoms_es=(
                "dolor u opresión torácica intensa, falta de aire o dolor irradiado a mandíbula/brazo",
                "agitación, fiebre, temblor o sudoración profusa (síndrome serotoninérgico)",
                "debilidad de un lado del cuerpo o dificultad para hablar",
            ),
            common_effects_es=("somnolencia, mareo o sensación transitoria de hormigueo/calor", "opresión leve en cuello o garganta"),
            practical_tips_es=(
                "METABOLISMO EXCLUSIVO CYP3A4: contraindicado dentro de las 72 HORAS posteriores a inhibidores potentes CYP3A4 (claritromicina, itraconazol, ketoconazol, ritonavir/Paxlovid).",
                "Jamás combinar con ergotamina en las mismas 24 h; limitar uso a <10 días/mes para evitar cefalea por abuso de medicación.",
            ),
        ),
        DrugEntry(
            inn_en="rimegepant",
            inn_es="Rimegepant (Gepante anti-CGRP oral)",
            rxcui="2281864",
            atc_code="N02CD06",
            therapeutic_class_es="Antagonista oral del receptor CGRP (tratamiento agudo y preventivo de migraña)",
            aliases=(
                "rimegepant", "nurtec", "nurtec odt", "vydura",
            ),
            red_flag_symptoms_es=(
                "hinchazón de rostro/labios, erupción extensa o dificultad respiratoria (hipersensibilidad retardada)",
                "hipertensión nueva o empeoramiento marcado de la presión arterial",
            ),
            common_effects_es=("náuseas leves", "dolor abdominal suave"),
            practical_tips_es=(
                "Liofilizado bucodispersable (75 mg): se disuelve sobre o bajo la lengua sin necesidad de agua; no superar 1 comprimido cada 24 h.",
                "Evitar con inhibidores potentes CYP3A4 (claritromicina, itraconazol, ritonavir) e inductores potentes (rifampicina, carbamazepina); con inhibidores moderados CYP3A4 evitar segunda dosis en 48 h.",
            ),
        ),
        DrugEntry(
            inn_en="tocilizumab",
            inn_es="Tocilizumab (Anti-IL-6)",
            rxcui="612865",
            atc_code="L04AC07",
            therapeutic_class_es="Biológico anticuerpo monoclonal anti-receptor de IL-6 (AR, ACG, AIJ)",
            aliases=(
                "tocilizumab", "actemra", "roactemra", "tyenne",
            ),
            red_flag_symptoms_es=(
                "dolor abdominal agudo o persistente (riesgo de perforación diverticular/gastrointestinal)",
                "síntomas de infección aunque NO haya fiebre ni PCR elevada (tocilizumab enmascara fiebre y PCR)",
                "ictericia o elevación marcada de transaminasas / neutropenia",
            ),
            common_effects_es=("infecciones respiratorias altas", "elevación de colesterol/LDL o transaminasas"),
            practical_tips_es=(
                "INTERACCIÓN CITOQUINA-CYP450 ÚNICA: al bloquear IL-6 restaura la actividad CYP450 suprimida por la inflamación, pudiendo REDUCIR niveles de warfarina, estatinas, ciclosporina o teofilina tras iniciar tocilizumab.",
                "Contraindicadas vacunas vivas atenuadas; recordar que puede ocultar fiebre y PCR ante infecciones graves.",
            ),
        ),
        DrugEntry(
            inn_en="secukinumab",
            inn_es="Secukinumab (Anti-IL-17A)",
            rxcui="1597258",
            atc_code="L04AC10",
            therapeutic_class_es="Biológico anticuerpo monoclonal anti-IL-17A (psoriasis, APs, espondiloartritis)",
            aliases=(
                "secukinumab", "cosentyx",
            ),
            red_flag_symptoms_es=(
                "diarrea persistente con sangre o dolor abdominal nuevo (brote o debut de enfermedad inflamatoria intestinal)",
                "infección fúngica mucocutánea extensa o fiebre persistente",
                "reacción alérgica inmediata (urticaria, angioedema)",
            ),
            common_effects_es=("infecciones respiratorias altas leves", "candidiasis oral o cutánea leve"),
            practical_tips_es=(
                "Conservar refrigerado (2–8 °C); inyección SC mensual tras fase de carga semanal inicial.",
                "Contraindicadas vacunas vivas atenuadas; vigilar signos digestivos en antecedentes de Crohn o colitis ulcerosa.",
            ),
        ),
        DrugEntry(
            inn_en="ocrelizumab",
            inn_es="Ocrelizumab (Anti-CD20 EM)",
            rxcui="1876366",
            atc_code="L04AA36",
            therapeutic_class_es="Anticuerpo monoclonal anti-CD20 depletor de linfocitos B (esclerosis múltiple)",
            aliases=(
                "ocrelizumab", "ocrevus",
            ),
            red_flag_symptoms_es=(
                "reacción a la infusión (picor, urticaria, opresión faríngea, fiebre o disnea)",
                "síntomas neurológicos nuevos progresivos (debilidad, visión o habla — vigilar LMP)",
                "signos de reactivación de hepatitis B o infección grave",
            ),
            common_effects_es=("reacciones leves durante la infusión", "infecciones respiratorias o herpes simple"),
            practical_tips_es=(
                "Infusión IV cada 6 MESES (tras dosis divididas iniciales); cribado obligatorio de hepatitis B antes de iniciar.",
                "CONTRAINDICADAS vacunas vivas atenuadas; planificar vacunas inactivadas al menos 2–4 semanas antes de la siguiente dosis semestral para mejor respuesta.",
            ),
        ),
        DrugEntry(
            inn_en="dimethyl fumarate",
            inn_es="Dimetilfumarato",
            rxcui="1373478",
            atc_code="L04AX07",
            therapeutic_class_es="Inmunomodulador oral (esclerosis múltiple remitente-recurrente / psoriasis)",
            aliases=(
                "dimetilfumarato", "dimethyl fumarate", "tecfidera", "skilarence", "fumarato de dimetilo",
            ),
            red_flag_symptoms_es=(
                "síntomas neurológicos nuevos progresivos (sospecha de LMP si linfocitos persistentemente bajos)",
                "reacción alérgica con hinchazón facial o falta de aire",
                "dolor abdominal intenso o ictericia",
            ),
            common_effects_es=("enrojecimiento y calor facial transitorio (flushing)", "molestias digestivas iniciales (náuseas, diarrea)"),
            practical_tips_es=(
                "Tomar SIEMPRE CON ALIMENTOS (tragar cápsula gastrorresistente entera sin abrir ni masticar) para atenuar rubor y molestias digestivas.",
                "Control periódico obligatorio de linfocitos (hemograma cada 3 meses) y función hepática.",
            ),
        ),
        DrugEntry(
            inn_en="acalabrutinib",
            inn_es="Acalabrutinib (Inhibidor BTK)",
            rxcui="1986821",
            atc_code="L01EL02",
            therapeutic_class_es="Antineoplásico inhibidor selectivo de BTK (LLC / linfoma de células del manto)",
            aliases=(
                "acalabrutinib", "calquence",
            ),
            red_flag_symptoms_es=(
                "sangrado significativo, heces negras, hematomas extensos o dolor de cabeza intenso (hemorragia)",
                "palpitaciones rápidas o irregulares (fibrilación auricular)",
                "fiebre o escalofríos (infecciones oportunistas / neutropenia)",
            ),
            common_effects_es=("dolor de cabeza en las primeras semanas", "hematomas leves, diarrea o fatiga"),
            practical_tips_es=(
                "Comprobar presentación: las CÁPSULAS originales no deben combinarse con IBPs (omeprazol/pantoprazol), mientras que los COMPRIMIDOS recubiertos (maleato) sí pueden tomarse con antiácidos e IBPs.",
                "Evitar inhibidores/inductores potentes de CYP3A4 y valorar riesgo hemorrágico acumulado con anticoagulantes o antiagregantes.",
            ),
        ),
        DrugEntry(
            inn_en="sunitinib",
            inn_es="Sunitinib (TKI multiquinasa)",
            rxcui="512455",
            atc_code="L01EX01",
            therapeutic_class_es="Antineoplásico inhibidor multiquinasa oral (cáncer renal, GIST, TNE pancreático)",
            aliases=(
                "sunitinib", "sutent",
            ),
            red_flag_symptoms_es=(
                "presión arterial muy elevada, falta de aire o hinchazón de piernas (cardiotoxicidad / HTA)",
                "palpitaciones intensas o desmayo (prolongación QTc)",
                "sangrado inusual, dolor abdominal agudo o erupción cutánea severa",
            ),
            common_effects_es=("fatiga, síndrome mano-pie o estomatitis", "hipotiroidismo o coloración amarillenta leve de la piel"),
            practical_tips_es=(
                "Evitar pomelo e inhibidores/inductores potentes de CYP3A4 (claritromicina, itraconazol, rifampicina, carbamazepina).",
                "Control periódico de presión arterial, función tiroidea (TSH), hemograma, enzimas hepáticas y evitar vacunas vivas.",
            ),
        ),
    ]


def build_extra_combos_v2110(ComboProduct: type) -> list:
    """Return 6 high-impact Ola-3 FDC combos (160 -> 166 FDCs)."""
    return [
        ComboProduct(
            brand_display="Spiolto Respimat / Stiolto Respimat (Tiotropio + Olodaterol)",
            aliases=(
                "spiolto", "spiolto respimat", "stiolto", "stiolto respimat",
                "tiotropio olodaterol", "tiotropium olodaterol", "olodaterol tiotropio",
            ),
            ingredients_en=("tiotropium", "olodaterol"),
            note_es="Broncodilatador dual LAMA + LABA en Respimat (1 vez/día en EPOC): no es de rescate rápido y no debe duplicarse con otros LAMA o LABA.",
        ),
        ComboProduct(
            brand_display="Ultibro Breezhaler / Xoterna (Indacaterol + Glicopirronio)",
            aliases=(
                "ultibro", "ultibro breezhaler", "xoterna", "ulunar",
                "indacaterol glicopirronio", "indacaterol glycopyrronium", "glicopirronio indacaterol",
            ),
            ingredients_en=("indacaterol", "glycopyrronium"),
            note_es="Broncodilatador dual LABA + LAMA en cápsulas inhaladas (1 vez/día, NUNCA tragar las cápsulas): evitar duplicidad con otros inhaladores de mantenimiento.",
        ),
        ComboProduct(
            brand_display="Enerzair Breezhaler / Zimbus (Indacaterol + Glicopirronio + Mometasona)",
            aliases=(
                "enerzair", "enerzair breezhaler", "zimbus",
                "indacaterol glicopirronio mometasona", "mometasona indacaterol glicopirronio",
            ),
            ingredients_en=("indacaterol", "glycopyrronium", "mometasone"),
            note_es="Triple terapia inhalada diaria (LABA + LAMA + corticoide inhalado): enjuagar la boca con agua y escupir tras cada inhalación; jamás tragar las cápsulas.",
        ),
        ComboProduct(
            brand_display="Atectura Breezhaler / Bemrist (Indacaterol + Mometasona)",
            aliases=(
                "atectura", "atectura breezhaler", "bemrist",
                "indacaterol mometasona", "mometasona indacaterol",
            ),
            ingredients_en=("indacaterol", "mometasone"),
            note_es="Inhalador combinado ICS + LABA 1 vez al día para asma: enjuagar la boca tras inhalar y mantener inhalador de rescate aparte según plan médico.",
        ),
        ComboProduct(
            brand_display="Mucinex DM / Robitussin DM (Guaifenesina + Dextrometorfano)",
            aliases=(
                "mucinex dm", "robitussin dm", "tussin dm",
                "guaifenesina dextrometorfano", "guaifenesin dextromethorphan",
            ),
            ingredients_en=("guaifenesin", "dextromethorphan"),
            note_es="Antitusivo/expectorante OTC que OCULTA dextrometorfano: riesgo de síndrome serotoninérgico con ISRS/IRSN/linezolid y contraindicado en menores de 6 años.",
        ),
        ComboProduct(
            brand_display="Mifegymiso / Medabon (Mifepristona + Misoprostol)",
            aliases=(
                "mifegymiso", "medabon", "combipack mifepristona misoprostol",
                "mifepristona misoprostol", "mifepristone misoprostol",
            ),
            ingredients_en=("mifepristone", "misoprostol"),
            note_es="Combinación secuencial ginecológica de uso supervisado (mifepristona inhibe CYP3A4 y antagoniza corticoides; vigilar anticoagulación y signos de alarma hemorrágicos).",
        ),
    ]


def build_extra_enzyme_roles_v2110(EnzymeRoleSpec: type, slco1b1: str) -> dict[str, list]:
    """CYP450 & transporter phenoconversion roles for Ola-3 INNs."""
    return {
        "mifepristone": [
            EnzymeRoleSpec("CYP3A4", "inhibitor", "strong", note_es="FDA SPL Korlym/Mifeprex §7: inhibidor potente e irreversible CYP3A4 (larga vida media)."),
            EnzymeRoleSpec("CYP2C9", "inhibitor", "moderate", note_es="FDA SPL Korlym §7: inhibición moderada CYP2C9 (potencia warfarina)."),
            EnzymeRoleSpec("P-gp", "inhibitor", "moderate", note_es="FDA SPL Korlym §7: inhibidor P-gp."),
        ],
        "bosentan": [
            EnzymeRoleSpec("CYP3A4", "inducer", "strong", note_es="FDA SPL Tracleer §7 / EMA EPAR: inductor potente CYP3A4 (anula anticonceptivos, reduce estatinas/ACOD/sildenafilo)."),
            EnzymeRoleSpec("CYP2C9", "inducer", "strong", note_es="FDA SPL Tracleer §7: inductor potente CYP2C9 (reduce warfarina/acenocumarol)."),
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Sustrato CYP3A4/CYP2C9 y OATP1B1 (contraindicado con ciclosporina)."),
            EnzymeRoleSpec(slco1b1, "substrate", "sensitive", note_es="Sustrato OATP1B1/1B3 (ciclosporina eleva 30× bosentán)."),
        ],
        "benzbromarone": [
            EnzymeRoleSpec("CYP2C9", "inhibitor", "strong", note_es="AEMPS CIMA Urinorm §4.5: inhibidor muy potente de CYP2C9 (dispara INR con warfarina/acenocumarol)."),
        ],
        "mexiletine": [
            EnzymeRoleSpec("CYP1A2", "inhibitor", "strong", note_es="FDA SPL Mexiletine / EMA EPAR Namuscla §4.5: inhibidor potente CYP1A2 (duplica teofilina y tizanidina)."),
            EnzymeRoleSpec("CYP2D6", "substrate", "sensitive", note_es="Sustrato principal CYP2D6 y CYP1A2 (fluvoxamina/ciprofloxacino elevan niveles; rifampicina/fenitoína los desploman)."),
            EnzymeRoleSpec("CYP1A2", "substrate", "major", note_es="Sustrato CYP1A2."),
        ],
        "ropinirole": [
            EnzymeRoleSpec("CYP1A2", "substrate", "sensitive", note_es="FDA SPL Requip §7 / AEMPS CIMA: sustrato casi exclusivo CYP1A2 (ciprofloxacino y fluvoxamina multiplican exposición)."),
        ],
        "eletriptan": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="FDA SPL Relpax §4·§7: sustrato exclusivo CYP3A4 (contraindicado en 72 h con inhibidores potentes CYP3A4)."),
        ],
        "rimegepant": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="FDA SPL Nurtec ODT §7 / EMA EPAR Vydura: sustrato principal CYP3A4 y P-gp (evitar inhibidores/inductores potentes CYP3A4)."),
            EnzymeRoleSpec("P-gp", "substrate", "major", note_es="Sustrato P-gp."),
        ],
        "acalabrutinib": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="FDA SPL Calquence §7 / EMA EPAR: sustrato principal CYP3A4 (evitar inhibidores/inductores potentes CYP3A4)."),
        ],
        "sunitinib": [
            EnzymeRoleSpec("CYP3A4", "substrate", "sensitive", note_es="FDA SPL Sutent §7 / EMA EPAR: sustrato principal CYP3A4 (ajustar o evitar inhibidores/inductores potentes CYP3A4)."),
        ],
        "galantamine": [
            EnzymeRoleSpec("CYP2D6", "substrate", "major", note_es="FDA SPL Razadyne §7: sustrato dual CYP2D6 y CYP3A4."),
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Sustrato CYP3A4."),
        ],
        "norethisterone": [
            EnzymeRoleSpec("CYP3A4", "substrate", "major", note_es="Sustrato CYP3A4 (inductores potentes reducen eficacia hormonal)."),
        ],
        "indacaterol": [
            EnzymeRoleSpec("CYP3A4", "substrate", "minor", note_es="Sustrato CYP3A4 y P-gp (exposición sistémica limitada por vía inhalada)."),
        ],
        "olodaterol": [
            EnzymeRoleSpec("CYP2C9", "substrate", "minor", note_es="Sustrato CYP2C9 y P-gp (vía inhalada)."),
        ],
    }


EXTRA_PD_RISK_TAGS_V2110: dict[str, set[str]] = {
    "tinzaparin": {"bleeding_risk"},
    "epoetin alfa": {"thrombosis", "hypertension"},
    "aminocaproic acid": {"thrombosis"},
    "norethisterone": {"thrombosis"},
    "mifepristone": {"bleeding_risk", "qt_prolongation", "hypokalemia"},
    "oxytocin": {"hyponatremia"},
    "cefepime": {"neurotoxicity"},
    "valganciclovir": {"myelosuppression", "nephrotoxic"},
    "amphotericin b": {"nephrotoxic", "hypokalemia", "hypomagnesemia"},
    "bosentan": {"hepatotoxic"},
    "mexiletine": {"bradycardia", "cns_toxicity"},
    "midodrine": {"hypertension", "bradycardia"},
    "bezafibrate": {"myopathy"},
    "benzbromarone": {"hepatotoxic"},
    "ropinirole": {"cns_depressant", "orthostasis"},
    "galantamine": {"bradycardia"},
    "trihexyphenidyl": {"anticholinergic", "cns_depressant"},
    "cinnarizine": {"cns_depressant", "anticholinergic"},
    "eletriptan": {"serotonergic", "vasoconstriction"},
    "tocilizumab": {"immunosuppressive", "hepatotoxic"},
    "secukinumab": {"immunosuppressive"},
    "ocrelizumab": {"immunosuppressive"},
    "dimethyl fumarate": {"immunosuppressive"},
    "acalabrutinib": {"bleeding_risk", "immunosuppressive"},
    "sunitinib": {"qt_prolongation", "hypertension", "bleeding_risk", "hepatotoxic"},
    "terbutaline": {"hypokalemia", "tachycardia"},
}


EXTRA_ACB_SCORES_V2110: dict[str, int] = {
    "trihexyphenidyl": 3,
    "cinnarizine": 2,
}


EXTRA_SEDATIVE_INNS_V2110: set[str] = {
    "ropinirole",
    "trihexyphenidyl",
    "cinnarizine",
    "eletriptan",
}


EXTRA_GERIATRIC_ALERTS_V2110: dict[str, str] = {
    "trihexyphenidyl": "Alta carga anticolinérgica (ACB 3): riesgo elevado de delirium, caídas, estreñimiento grave y retención urinaria en personas mayores; evitar salvo indicación neurológica imprescindible.",
    "cinnarizine": "En mayores de 65 años causa con frecuencia parkinsonismo farmacológico, depresión y somnolencia con caídas: evitar cursos prolongados.",
    "cefepime": "En adultos mayores la función renal suele sobreestimarse: ajustar dosis estrictamente según CrCl para prevenir neurotoxicidad y encefalopatía no convulsiva.",
    "prucalopride": "En mayores de 65 años iniciar a 1 mg/día (dosis reducida de referencia en ficha técnica).",
    "midodrine": "Vigilar hipertensión supina severa al acostarse y retención urinaria en personas mayores (última toma >=4 h antes de dormir).",
}


EXTRA_PEDIATRIC_ALERTS_V2110: dict[str, str] = {
    "lymecycline": "Contraindicada en menores de 8 años por coloración permanente del esmalte e hipoplasia dental.",
    "xylometazoline": "Usar únicamente concentraciones pediátricas autorizadas por edad (evitar formulaciones de adulto y evitar en lactantes <2 años por riesgo de depresión del SNC).",
    "racecadotril": "Utilizar exclusivamente los sobres granulados pediátricos (10 mg lactantes / 30 mg niños) acompañados siempre de solución de rehidratación oral.",
    "benznidazole": "En pediatría existe comprimido dispersable de 12.5 mg (dosificación estricta por peso bajo infectología pediátrica).",
}


EXTRA_PREGNANCY_ALERTS_V2110: dict[str, str] = {
    "bosentan": "TERATÓGENO ABSOLUTO (contraindicado en embarazo): requiere doble método anticonceptivo eficaz (anula hormonales) y prueba de embarazo mensual.",
    "valganciclovir": "Teratógeno y embriotóxico en estudios animales: evitar en embarazo y utilizar anticoncepción efectiva durante y tras el tratamiento (hombres y mujeres).",
    "lymecycline": "Contraindicada en embarazo (alteración ósea y dental fetal).",
    "benznidazole": "Contraindicado durante el embarazo (posponer tratamiento etiológico hasta después del parto/lactancia según protocolo OPS/OMS).",
    "adapalene": "Evitar durante el embarazo como medida de precaución de clase retinoide.",
    "norethisterone": "Contraindicado en embarazo confirmado (riesgo de virilización fetal con dosis terapéuticas altas).",
    "sunitinib": "Teratógeno y embriotóxico severo: contraindicado en embarazo; anticoncepción eficaz obligatoria.",
    "acalabrutinib": "Evitar en embarazo (riesgo de toxicidad embriofetal y hemorragia materna/fetal).",
    "ocrelizumab": "Evitar durante el embarazo y valorar linfocitos B neonatales si hubo exposición en los 6 meses previos (posponer vacunas vivas en el recién nacido).",
    "dimethyl fumarate": "No recomendado en embarazo salvo valoración beneficio/riesgo en neurología.",
    "mifepristone": "Agente antiprogestágeno de uso ginecológico específico (contraindicado si se desea continuar el embarazo).",
}


EXTRA_PREGNANCY_ADJUSTMENT_NOTES_V2110: dict[str, str] = {
    "tinzaparin": "HBPM no atraviesa la placenta (opción segura de anticoagulación en embarazo con ajuste por peso y vigilancia obstétrica).",
}


EXTRA_LACTATION_ALERTS_V2110: dict[str, str] = {
    "bosentan": "Lactancia contraindicada (no hay datos de seguridad y riesgo de toxicidad hepática/embriotóxica).",
    "valganciclovir": "Lactancia contraindicada por potencial mielotóxico y carcinogénico.",
    "benznidazole": "Evitar o valorar estrechamente durante la lactancia según pauta infectológica.",
    "sunitinib": "Lactancia contraindicada durante el tratamiento y al menos 4 semanas después de la última dosis.",
    "acalabrutinib": "Evitar lactancia durante el tratamiento y hasta 2 semanas después de la última dosis.",
    "benzbromarone": "Contraindicada en lactancia.",
    "mifepristone": "Si se administra dosis única de 200 mg el paso a leche es muy bajo, pero en uso crónico (Cushing) la lactancia está contraindicada.",
}


EXTRA_RENAL_ALERTS_V2110: dict[str, dict[str, str]] = {
    "cefepime": {
        "moderate_ckd": "ERC moderada (CrCl 30–60 mL/min): reducir intervalo a c/12 h según ficha técnica para evitar neurotoxicidad.",
        "severe_ckd": "ALERTA CRÍTICA ERC GRAVE (CrCl <30 mL/min): riesgo MUY ALTO de encefalopatía, mioclonías y estatus epiléptico no convulsivo si no se reduce la dosis a 500–1000 mg cada 24 h.",
    },
    "valganciclovir": {
        "moderate_ckd": "ERC moderada (CrCl 40–59 mL/min): reducir dosis al 50 % (450 mg c/12 h inducción o 450 mg/día profilaxis) según tabla de ficha técnica.",
        "severe_ckd": "ERC grave (CrCl <25 mL/min): ajuste estricto cada 48 h o 2 veces/semana (no usar comprimidos en CrCl <10 mL/min/hemodiálisis); alto riesgo de pancitopenia.",
    },
    "bezafibrate": {
        "moderate_ckd": "ERC moderada (CrCl 40–60 mL/min): reducir a 200–400 mg/día (evitar liberación prolongada 400 mg si CrCl <60 mL/min).",
        "severe_ckd": "CONTRAINDICADO en ERC grave (CrCl <15–30 mL/min o creatinina >6 mg/dL): alto riesgo de rabdomiólisis.",
    },
    "prucalopride": {
        "moderate_ckd": "ERC moderada: sin ajuste obligado, vigilar tolerabilidad.",
        "severe_ckd": "ERC grave (CrCl <30 mL/min): tope obligatorio de 1 mg/día en ficha técnica.",
    },
    "sugammadex": {
        "moderate_ckd": "ERC moderada: eliminación prolongada pero aceptable bajo anestesiología.",
        "severe_ckd": "No recomendado en ERC grave (CrCl <30 mL/min): el complejo sugammadex-rocuronio persiste días en circulación.",
    },
    "amphotericin b": {
        "moderate_ckd": "Alto riesgo nefrotóxico: preferir formulación liposomal (AmBisome), hidratación previa con salino y monitorización diaria de creatinina, K+ y Mg2+.",
        "severe_ckd": "Nefrotoxicidad grave: requiere formulación liposomal y vigilancia nefrológica estrecha.",
    },
    "benzbromarone": {
        "moderate_ckd": "ERC moderada (CrCl 20–50 mL/min): eficacia reducida y mayor riesgo de nefrolitiasis úrica.",
        "severe_ckd": "Contraindicada en ERC moderada-grave (CrCl <20–30 mL/min) por pérdida de eficacia y riesgo renal.",
    },
    "tinzaparin": {
        "moderate_ckd": "Menor bioacumulación relativa que otras HBPM en ERC moderada (CrCl 30–59 mL/min); mantener vigilancia clínica de sangrado.",
        "severe_ckd": "ERC grave (CrCl <20 mL/min): riesgo de acumulación hemorrágica; valorar actividad anti-Xa o heparina no fraccionada.",
    },
}


EXTRA_HEPATIC_ALERTS_V2110: dict[str, str] = {
    "bosentan": "CONTRAINDICADO en insuficiencia hepática moderada-grave (Child-Pugh B/C) o transaminasas basales >3× LSN; monitorización mensual obligatoria.",
    "benzbromarone": "CONTRAINDICADA en enfermedad hepática activa o antecedente de hepatotoxicidad (riesgo documentado de insuficiencia hepática fulminante).",
    "mifepristone": "Evitar en insuficiencia hepática grave (eliminación predominantemente hepática CYP3A4).",
    "rimegepant": "Evitar en insuficiencia hepática grave (Child-Pugh C): exposición duplicada.",
    "eletriptan": "Contraindicado en insuficiencia hepática grave.",
    "mexiletine": "Aclaramiento fuertemente reducido en cirrosis: requiere reducción de dosis y vigilancia estrecha (NTI).",
    "acalabrutinib": "Evitar en insuficiencia hepática grave (Child-Pugh C).",
    "sunitinib": "Vigilar transaminasas en cada ciclo (advertencia de hepatotoxicidad severa en ficha técnica); evitar en Child-Pugh C.",
    "galantamine": "Reducir dosis en insuficiencia hepática moderada (máx. 16 mg/día) y contraindicada en grave (Child-Pugh C).",
}


EXTRA_EXPOSURE_RULES_V2110: dict[tuple[str, str], tuple[str, str, str, str, str]] = {
    ("alcohol", "benznidazole"): (
        "major",
        "Alcohol + Benznidazol → reacción tipo disulfiram intensa",
        "El alcohol durante el tratamiento de Chagas con benznidazol provoca rubefacción severa, náuseas, vómitos, taquicardia e hipotensión (reacción tipo disulfiram).",
        "Inhibición aldehído deshidrogenasa / intolerancia alcohólica documentada con nitroimidazoles (FDA SPL Benznidazole / OPS-OMS).",
        "Abstinencia estricta de alcohol durante todo el ciclo de 60 días con benznidazol.",
    ),
    ("smoking", "ropinirole"): (
        "moderate",
        "Tabaco + Ropinirol (inducción CYP1A2) → fluctuación de niveles en Parkinson/SPI",
        "El humo del tabaco induce CYP1A2 y reduce los niveles plasmáticos de ropinirol (~30–40 %); dejar de fumar bruscamente puede elevar su toxicidad (náuseas, somnolencia, discinesias).",
        "Inducción CYP1A2 por hidrocarburos policíclicos del humo de tabaco (FDA SPL Requip §7 / AEMPS CIMA).",
        "Comunicar cambios importantes en el consumo de tabaco para ajustar gradualmente la dosis de ropinirol.",
    ),
    ("smoking", "mexiletine"): (
        "moderate",
        "Tabaco + Mexiletina (inducción CYP1A2) → reducción de niveles antiarrítmicos",
        "El tabaquismo acelera el aclaramiento de mexiletina (NTI); suspender el tabaco bruscamente puede elevar concentraciones y toxicidad neurológica.",
        "Inducción CYP1A2 sobre sustrato de margen estrecho (EMA EPAR Namuscla §4.5 / FDA SPL).",
        "Revisar eficacia y síntomas neurológicos (mareo, temblor) si cambia el hábito tabáquico.",
    ),
    ("grapefruit", "sunitinib"): (
        "major",
        "Pomelo / Toronja + Sunitinib → acumulación tóxica por inhibición CYP3A4",
        "El jugo de pomelo inhibe CYP3A4 intestinal y puede aumentar la toxicidad cardíaca, hipertensiva y mucocutánea de sunitinib.",
        "Inhibición CYP3A4 intestinal sobre sustrato TKI (FDA SPL Sutent §7 / EMA EPAR).",
        "Evitar pomelo y naranja amarga durante todo el tratamiento con sunitinib.",
    ),
    ("grapefruit", "acalabrutinib"): (
        "moderate",
        "Pomelo / Toronja + Acalabrutinib → mayor exposición y riesgo de sangrado",
        "El pomelo inhibe CYP3A4 y eleva los niveles de acalabrutinib, aumentando el riesgo de hematomas, sangrado y fibrilación auricular.",
        "Inhibición CYP3A4 intestinal (FDA SPL Calquence §7 / EMA EPAR).",
        "Evitar pomelo y derivados durante el tratamiento con acalabrutinib.",
    ),
    ("grapefruit", "eletriptan"): (
        "moderate",
        "Pomelo / Toronja + Eletriptán → aumento de exposición CYP3A4",
        "El pomelo puede elevar los niveles de eletriptán y potenciar mareo, opresión torácica o vasoconstricción.",
        "Inhibición CYP3A4 intestinal sobre triptán CYP3A4-dependiente (FDA SPL Relpax §7).",
        "Evitar cantidades elevadas de jugo de pomelo el día de uso de eletriptán.",
    ),
    ("grapefruit", "rimegepant"): (
        "moderate",
        "Pomelo / Toronja + Rimegepant → inhibición CYP3A4",
        "El jugo de pomelo puede aumentar los niveles plasmáticos de rimegepant.",
        "Inhibición CYP3A4 intestinal (FDA SPL Nurtec ODT §7 / EMA EPAR Vydura).",
        "Evitar consumo abundante de pomelo junto a rimegepant.",
    ),
}


EXTRA_NTI_NOTES_V2110: dict[str, str] = {
    "mexiletine": "Margen terapéutico estrecho (NTI): pequeños aumentos por inhibidores CYP1A2/CYP2D6 causan toxicidad neurológica (temblor, ataxia, convulsiones) y proarritmia.",
    "bosentan": "Fármaco de vigilancia estrecha (REMS/EMA): hepatotoxicidad dosis-dependiente, teratogenicidad absoluta e inducción potente CYP3A4/2C9.",
    "valganciclovir": "Margen de seguridad hematológico estrecho: requiere ajuste exacto por CrCl y hemograma regular para evitar pancitopenia grave.",
    "amphotericin b": "Alta toxicidad renal y electrolítica (K+/Mg2+); nunca confundir dosis entre formulación convencional y liposomal.",
}


EXTRA_SCHEDULE_SETS_V2110: dict[str, set[str]] = {
    "weekly": {"tocilizumab"},
    "q12h": {"bosentan", "valganciclovir", "dimethyl fumarate", "acalabrutinib", "benznidazole", "lymecycline", "cefepime"},
    "q8h": {"mexiletine", "midodrine", "racecadotril", "pinaverium", "trihexyphenidyl", "ropinirole", "cinnarizine", "aminocaproic acid"},
    "q6h": {"guaifenesin"},
    "antibiotic": {"lymecycline", "cefepime"},
    "antiviral": {"valganciclovir"},
    "nsaid": set(),
    "pregnancy_teratogen": {"bosentan", "valganciclovir", "lymecycline", "benznidazole", "adapalene", "norethisterone", "sunitinib", "acalabrutinib", "mifepristone"},
    "lactation_contra": {"bosentan", "valganciclovir", "sunitinib", "acalabrutinib", "benzbromarone", "benznidazole"},
    "severe_ckd_contra": {"bezafibrate", "benzbromarone", "sugammadex"},
    "geriatric_hold": {"trihexyphenidyl", "cinnarizine"},
    "pediatric_u6_contra": {"xylometazoline"},
    "gi_chelation_agents": set(),
    "gi_chelation_targets": {"lymecycline"},
}


def build_extra_transversal_meta_v2110(DrugTransversalMeta: type, DrugScheduleSpec: type) -> dict[str, object]:
    """Transversal pillbox/schedule/food/swallowing metadata for all 43 Ola-3 INNs."""
    _NEVER_STOP = {
        "tinzaparin", "epoetin alfa", "bosentan", "mexiletine", "midodrine", "ropinirole",
        "galantamine", "trihexyphenidyl", "tocilizumab", "secukinumab", "ocrelizumab",
        "dimethyl fumarate", "acalabrutinib", "sunitinib", "evolocumab", "inclisiran",
        "indacaterol", "olodaterol",
    }
    _COMPLETE_COURSE = {"lymecycline", "cefepime", "valganciclovir", "amphotericin b", "benznidazole", "aminocaproic acid"}
    _PRN_ONLY = {"terbutaline", "xylometazoline", "eletriptan", "rimegepant", "guaifenesin", "racecadotril"}

    def _m(inn, role, food, slot, food_note="", swallow="", sep=()):
        note = " ".join(x for x in (swallow, food_note) if x).strip()
        no_crush = any(k in note.lower() for k in ("entero", "entera", "nunca tragar", "sin abrir", "sin partir", "sin masticar"))
        sep_h = 3 if sep else 0
        consistent = slot not in ("single_dose", "prn_as_needed")
        if inn in _NEVER_STOP:
            disc_cls = "never_stop_abruptly"
            disc_note = "No suspender bruscamente ni omitir dosis sin evaluación del especialista."
        elif inn in _COMPLETE_COURSE:
            disc_cls = "complete_full_course"
            disc_note = "Completar la duración exacta indicada por el médico sin interrumpir antes de tiempo."
        elif inn in _PRN_ONLY:
            disc_cls = "symptom_driven_prn"
            disc_note = "Uso sintomático acotado; consultar si persiste o empeora el cuadro."
        else:
            disc_cls = "md_guided_pause_possible"
            disc_note = "No suspendas ni cambies la dosis sin consultarlo con tu médico o farmacéutico."
        return DrugTransversalMeta(
            patient_role_es=role,
            default_indications=(),
            discontinuation_class=disc_cls,
            discontinuation_note_es=disc_note,
            schedule=DrugScheduleSpec(
                slot,
                food,
                separate_cations_h=sep_h,
                do_not_crush=no_crush,
                swallowing_note_es=note,
                consistent_time_daily=consistent,
            ),
        )

    return {
        "tinzaparin": _m("tinzaparin", "Anticoagulante inyectable subcutáneo (previene coágulos)", "either", "with_breakfast", "Inyección SC 1 vez/día a la misma hora rotando zonas del abdomen."),
        "epoetin alfa": _m("epoetin alfa", "Estimula la producción de glóbulos rojos en anemia renal/oncológica", "either", "weekly_fixed", "Inyección SC/IV según frecuencia pautada; conservar refrigerada 2–8 °C."),
        "aminocaproic acid": _m("aminocaproic acid", "Ayuda a detener sangrados agudos evitando que se disuelvan los coágulos", "either", "with_breakfast", "Uso breve bajo control médico; hidratarse bien."),
        "norethisterone": _m("norethisterone", "Hormona progestágeno para regular sangrados o endometriosis", "either", "with_dinner", "Tomar a la misma hora todos los días."),
        "mifepristone": _m("mifepristone", "Tratamiento ginecológico o endocrinológico especializado (antiprogestágeno)", "with_food_preferred", "single_dose", "En uso ginecológico es toma única supervisada; en Cushing tomar con alimento."),
        "oxytocin": _m("oxytocin", "Hormona uterotónica de uso hospitalario", "either", "single_dose", "Administración exclusiva bajo monitorización clínica."),
        "sugammadex": _m("sugammadex", "Antídoto anestésico que revierte relajantes musculares en quirófano", "either", "single_dose", "Usar anticoncepción de barrera adicional durante 7 días tras recibirlo."),
        "calcium folinate": _m("calcium folinate", "Rescate protector de células sanas (metotrexato) o modulador oncológico", "either", "with_breakfast", "Respetar horario exacto del protocolo médico; jamás confundir con ácido fólico en rescate."),
        "flumazenil": _m("flumazenil", "Antídoto hospitalario para revertir benzodiacepinas", "either", "single_dose", "Uso exclusivamente IV monitorizado; contraindicado en sobredosis con tricíclicos."),
        "lymecycline": _m("lymecycline", "Antibiótico tetraciclina para acné o infecciones", "either", "with_breakfast", "Separar >=2 h de calcio, hierro, magnesio y antiácidos.", "Tragar con un vaso lleno de agua estando erguido (>=30 min sin acostarse).", ("calcium carbonate", "ferrous sulfate", "magnesium", "zinc")),
        "indacaterol": _m("indacaterol", "Inhalador broncodilatador de mantenimiento 24 h para EPOC", "either", "with_breakfast", "Inhalar 1 vez/día a la misma hora; no es de rescate.", "Cápsulas SOLO para inhalar con Breezhaler: NUNCA tragar."),
        "olodaterol": _m("olodaterol", "Inhalador broncodilatador de mantenimiento 24 h para EPOC", "either", "with_breakfast", "2 pulsaciones seguidas 1 vez/día en Respimat; no es de rescate."),
        "terbutaline": _m("terbutaline", "Broncodilatador de alivio rápido para falta de aire", "either", "prn_as_needed", "Uso de rescate según necesidad; avisar si se requiere >2 veces/semana."),
        "xylometazoline": _m("xylometazoline", "Spray descongestivo nasal de alivio muy breve", "either", "prn_as_needed", "Usar máximo 3–5 días seguidos para evitar congestión de rebote."),
        "cefepime": _m("cefepime", "Antibiótico inyectable hospitalario de amplio espectro", "either", "with_breakfast", "Requiere ajuste estricto de dosis en enfermedad renal."),
        "valganciclovir": _m("valganciclovir", "Antiviral para prevenir o tratar infección por citomegalovirus", "with_food_required", "with_breakfast", "Obligatorio con comidas para mejorar absorción.", "Tragar entero SIN partir ni triturar (riesgo teratogénico al contacto)."),
        "amphotericin b": _m("amphotericin b", "Antifúngico intravenoso hospitalario para infecciones graves", "either", "with_breakfast", "Infusión hospitalaria con vigilancia diaria de riñón, potasio y magnesio."),
        "adapalene": _m("adapalene", "Gel/crema retinoide nocturno para el acné", "either", "bedtime", "Aplicar capa fina por la noche sobre piel seca; usar protector solar de día."),
        "olopatadine": _m("olopatadine", "Gotas oftálmicas para aliviar picazón y alergia ocular", "either", "with_breakfast", "Retirar lentes de contacto 15 min y espaciar 5 min de otros colirios."),
        "guaifenesin": _m("guaifenesin", "Expectorante para fluidificar flemas", "either", "with_breakfast", "Acompañar con abundante agua; revisar que el envase no oculte dextrometorfano."),
        "benznidazole": _m("benznidazole", "Tratamiento de primera línea contra la enfermedad de Chagas", "with_food_preferred", "with_breakfast", "Tomar después del desayuno y cena (0 alcohol durante 60 días)."),
        "evolocumab": _m("evolocumab", "Inyección subcutánea quincenal/mensual para reducir colesterol LDL", "either", "weekly_fixed", "Aplicar cada 14 días (140 mg) o 1 vez/mes (420 mg); conservar en frío 2–8 °C."),
        "inclisiran": _m("inclisiran", "Inyección semestral para reducir colesterol LDL de forma sostenida", "either", "single_dose", "Administración profesional al inicio, a los 3 meses y luego cada 6 meses."),
        "bosentan": _m("bosentan", "Tratamiento oral para hipertensión arterial pulmonar", "either", "with_breakfast", "Mañana y noche; exige control mensual de hígado y doble anticoncepción."),
        "mexiletine": _m("mexiletine", "Antiarrítmico oral o tratamiento para miotonía (margen estrecho)", "with_food_required", "with_breakfast", "Tomar SIEMPRE con alimentos para evitar ardor o náuseas."),
        "midodrine": _m("midodrine", "Eleva la presión arterial en hipotensión ortostática grave", "either", "with_breakfast", "Última dosis >=4 HORAS ANTES de acostarse (evitar después de las 18:00 h)."),
        "bezafibrate": _m("bezafibrate", "Reduce triglicéridos elevados en sangre", "with_food_required", "with_dinner", "Tomar con comida; ajustar o evitar en enfermedad renal."),
        "racecadotril": _m("racecadotril", "Reduce la pérdida de agua en diarrea aguda", "before_meal_30_60m", "with_breakfast", "Tomar antes de las comidas principales junto a suero oral; vigilar si usas IECA."),
        "prucalopride": _m("prucalopride", "Estimula el movimiento intestinal en estreñimiento crónico", "either", "with_breakfast", "1 vez al día (1 mg/día en ERC grave o >65 años)."),
        "pinaverium": _m("pinaverium", "Alivia espasmos y dolor del colon irritable", "with_food_required", "with_breakfast", "OBLIGATORIO en medio de una comida con un vaso lleno de agua.", "Tragar entero SIN masticar ni acostarse justo después (previene úlcera esofágica)."),
        "benzbromarone": _m("benzbromarone", "Ayuda a eliminar ácido úrico por la orina en gota", "with_food_preferred", "with_breakfast", "Beber >=2 L de agua/día; controlar enzimas hepáticas e INR si tomas warfarina."),
        "ropinirole": _m("ropinirole", "Alivia síntomas de Parkinson o piernas inquietas", "with_food_preferred", "with_dinner", "Con comida reduce náuseas; en piernas inquietas tomar 1–3 h antes de dormir."),
        "galantamine": _m("galantamine", "Apoya la memoria y atención en demencia tipo Alzheimer", "with_food_required", "with_breakfast", "Tomar con desayuno (LP) o desayuno/cena (LI) y beber suficiente líquido."),
        "trihexyphenidyl": _m("trihexyphenidyl", "Controla temblor o rigidez por parkinsonismo (anticolinérgico)", "with_food_preferred", "with_breakfast", "Con comidas reduce náuseas; evitar en mayores por confusión."),
        "cinnarizine": _m("cinnarizine", "Alivia mareos o vértigo de corta duración", "with_food_preferred", "with_dinner", "Tomar tras comidas; evitar cursos prolongados en mayores."),
        "eletriptan": _m("eletriptan", "Alivia crisis aguda de migraña (triptán)", "either", "prn_as_needed", "Tomar al inicio de la crisis; nunca dentro de 72 h de claritromicina/itraconazol/ritonavir."),
        "rimegepant": _m("rimegepant", "Comprimido bucodispersable para tratar o prevenir migraña", "either", "prn_as_needed", "Disolver sobre/bajo la lengua sin agua; máx. 1 vez cada 24 h (prevención: cada 48 h)."),
        "tocilizumab": _m("tocilizumab", "Biológico antiinflamatorio anti-IL-6 (artritis / vasculitis)", "either", "weekly_fixed", "Inyección SC semanal/quincenal o infusión mensual; puede ocultar fiebre ante infecciones."),
        "secukinumab": _m("secukinumab", "Biológico anti-IL-17A para psoriasis o espondiloartritis", "either", "weekly_fixed", "Inyección SC mensual (tras carga inicial); conservar refrigerado 2–8 °C."),
        "ocrelizumab": _m("ocrelizumab", "Biológico semestral para esclerosis múltiple", "either", "single_dose", "Infusión hospitalaria cada 6 meses; planificar vacunas inactivadas antes de cada ciclo."),
        "dimethyl fumarate": _m("dimethyl fumarate", "Tratamiento oral para esclerosis múltiple", "with_food_required", "with_breakfast", "Tomar SIEMPRE con comida (mañana y noche) para reducir rubor y molestias digestivas.", "Tragar cápsula gastrorresistente entera sin abrir ni triturar."),
        "acalabrutinib": _m("acalabrutinib", "Tratamiento oncohematológico dirigido oral (inhibidor BTK)", "either", "with_breakfast", "Cada 12 h a la misma hora; verificar presentación si tomas protector gástrico IBP.", "Tragar entero sin abrir ni triturar; evitar pomelo."),
        "sunitinib": _m("sunitinib", "Tratamiento oncológico oral dirigido (inhibidor multiquinasa)", "either", "with_breakfast", "1 vez al día según ciclo pautado (ej. 4 sem sí / 2 sem pausa); evitar pomelo.", "Tragar cápsula entera con agua."),
    }
