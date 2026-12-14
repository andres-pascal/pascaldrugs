"""Curated, clearly differentiated catalog of Supplements, Vitamins, Minerals & Herbal Products (v2.3.0).

Clinically distinct from prescription/OTC medications (`product_category = "supplement"`):
- Explicitly distinguishes `medication` vs `supplement` (`vitamin` | `mineral` | `herbal` | `nutraceutical`)
- Adds 22 high-impact everyday supplements/vitamins/herbals on top of the 15 already in the Cube (37 total)
- Adds 26 high-impact supplement-drug interactions (FDA SPL, AEMPS CIMA, EMA HMPC, FDA Safety Communications, NIH ODS)
- Strictly Clean-Room Commercial (0% restricted NC sources) & 0% PHI.
"""

from __future__ import annotations

from typing import Any, Literal

ProductCategory = Literal["medication", "supplement"]
SupplementSubtype = Literal["vitamin", "mineral", "herbal", "nutraceutical"]

# Authoritative classification of ALL 37 supplements/vitamins/minerals/herbals in the Cube
SUPPLEMENT_SUBTYPE_BY_INN: dict[str, SupplementSubtype] = {
    # --- Vitamins (10) ---
    "vitamin d": "vitamin",
    "vitamin b12": "vitamin",
    "folic acid": "vitamin",
    "pyridoxine": "vitamin",
    "biotin": "vitamin",
    "vitamin c": "vitamin",
    "vitamin e": "vitamin",
    "vitamin k": "vitamin",
    "thiamine": "vitamin",
    "multivitamin": "vitamin",
    # --- Minerals & Electrolytes (6) ---
    "calcium carbonate": "mineral",
    "ferrous sulfate": "mineral",
    "magnesium": "mineral",
    "zinc": "mineral",
    "potassium chloride": "mineral",
    "selenium": "mineral",
    # --- Herbal / Phytotherapy (11) ---
    "st johns wort": "herbal",
    "valerian": "herbal",
    "ashwagandha": "herbal",
    "red yeast rice": "herbal",
    "ginkgo biloba": "herbal",
    "turmeric": "herbal",
    "garlic extract": "herbal",
    "berberine": "herbal",
    "green tea extract": "herbal",
    "ginseng": "herbal",
    "milk thistle": "herbal",
    "cranberry": "herbal",
    # --- Nutraceuticals / Non-Vitamin Supplements (9) ---
    "melatonin": "nutraceutical",
    "omega 3": "nutraceutical",
    "cannabidiol": "nutraceutical",
    "coenzyme q10": "nutraceutical",
    "activated charcoal": "nutraceutical",
    "psyllium": "nutraceutical",
    "probiotics": "nutraceutical",
    "collagen": "nutraceutical",
    "glucosamine": "nutraceutical",
}


def is_supplement_inn(inn_en: str) -> bool:
    return (inn_en or "").strip().lower() in SUPPLEMENT_SUBTYPE_BY_INN


def get_product_category(inn_en: str) -> ProductCategory:
    return "supplement" if is_supplement_inn(inn_en) else "medication"


def get_supplement_subtype(inn_en: str) -> SupplementSubtype | None:
    return SUPPLEMENT_SUBTYPE_BY_INN.get((inn_en or "").strip().lower())


def get_product_category_label(
    category: ProductCategory,
    subtype: SupplementSubtype | None,
    lang: str = "es",
) -> str:
    if category != "supplement":
        return {"es": "Medicamento", "en": "Medication", "pt": "Medicamento"}.get(lang, "Medicamento")
    sub_map = {
        "es": {
            "vitamin": "Suplemento · Vitamina",
            "mineral": "Suplemento · Mineral",
            "herbal": "Suplemento · Fitoterápico",
            "nutraceutical": "Suplemento nutricional",
        },
        "en": {
            "vitamin": "Supplement · Vitamin",
            "mineral": "Supplement · Mineral",
            "herbal": "Supplement · Herbal",
            "nutraceutical": "Dietary Supplement",
        },
        "pt": {
            "vitamin": "Suplemento · Vitamina",
            "mineral": "Suplemento · Mineral",
            "herbal": "Suplemento · Fitoterápico",
            "nutraceutical": "Suplemento nutricional",
        },
    }
    lang_map = sub_map.get(lang, sub_map["es"])
    return lang_map.get(subtype or "nutraceutical", lang_map["nutraceutical"])


SUPPLEMENT_NAMES_EN: dict[str, str] = {
    "biotin": "Biotin (Vitamin B7 · Supplement)",
    "vitamin c": "Vitamin C (Ascorbic acid · Supplement)",
    "vitamin e": "Vitamin E (Tocopherol · Supplement)",
    "vitamin k": "Vitamin K (K1 / K2 · Supplement)",
    "thiamine": "Vitamin B1 / B-Complex (Thiamine · Supplement)",
    "multivitamin": "Multivitamin with Minerals (Supplement)",
    "red yeast rice": "Red Yeast Rice (Monacolin K · Herbal)",
    "ginkgo biloba": "Ginkgo Biloba (Herbal Supplement)",
    "turmeric": "Turmeric / Curcumin (Herbal Supplement)",
    "garlic extract": "Garlic Extract (Concentrated Supplement)",
    "coenzyme q10": "Coenzyme Q10 (Ubiquinone / Ubiquinol)",
    "berberine": "Berberine (Herbal Supplement)",
    "green tea extract": "Green Tea Extract (Concentrated EGCG)",
    "activated charcoal": "Activated Charcoal (Oral Adsorbent)",
    "psyllium": "Psyllium / Soluble Fiber (Supplement)",
    "probiotics": "Probiotics (Lactobacillus / S. boulardii)",
    "selenium": "Selenium (Mineral Supplement)",
    "collagen": "Hydrolyzed Collagen (Supplement)",
    "glucosamine": "Glucosamine / Chondroitin (Supplement)",
    "ginseng": "Ginseng (Panax ginseng · Herbal)",
    "milk thistle": "Milk Thistle (Silymarin · Herbal)",
    "cranberry": "Cranberry Extract (Concentrated Supplement)",
}

SUPPLEMENT_NAMES_PT: dict[str, str] = {
    "biotin": "Biotina (Vitamina B7 · Suplemento)",
    "vitamin c": "Vitamina C (Ácido ascórbico · Suplemento)",
    "vitamin e": "Vitamina E (Tocoferol · Suplemento)",
    "vitamin k": "Vitamina K (K1 / K2 · Suplemento)",
    "thiamine": "Vitamina B1 / Complexo B (Tiamina · Suplemento)",
    "multivitamin": "Polivitamínico com Minerais (Suplemento)",
    "red yeast rice": "Arroz Vermelho Fermentado (Monacolina K · Fitoterápico)",
    "ginkgo biloba": "Ginkgo Biloba (Fitoterápico)",
    "turmeric": "Cúrcuma / Curcumina (Fitoterápico)",
    "garlic extract": "Extrato de Alho Concentrado (Suplemento)",
    "coenzyme q10": "Coenzima Q10 (Ubiquinona / Ubiquinol)",
    "berberine": "Berberina (Fitoterápico)",
    "green tea extract": "Extrato de Chá Verde (EGCG concentrado)",
    "activated charcoal": "Carvão Ativado (Adsorvente oral)",
    "psyllium": "Psyllium / Fibra solúvel (Suplemento)",
    "probiotics": "Probióticos (Lactobacillus / S. boulardii)",
    "selenium": "Selênio (Suplemento mineral)",
    "collagen": "Colágeno Hidrolisado (Suplemento)",
    "glucosamine": "Glicosamina / Condroitina (Suplemento)",
    "ginseng": "Ginseng (Panax ginseng · Fitoterápico)",
    "milk thistle": "Cardo-mariano (Silimarina · Fitoterápico)",
    "cranberry": "Cranberry / Oxicoco Concentrado (Suplemento)",
}


def build_extra_supplements_v230(DrugEntry: type) -> list[Any]:
    """Build 22 clinically essential supplements, vitamins & herbal products."""
    return [
        DrugEntry(
            inn_en="biotin",
            inn_es="Biotina (Vitamina B7 · Suplemento)",
            rxcui="1588",
            atc_code="A11HA05",
            therapeutic_class_es="Suplemento vitamínico (pelo/uñas · altera inmunoensayos)",
            aliases=("biotina", "biotin", "vitamina b7", "vitamin b7", "vitamina h", "medebiotin", "pilfood", "pilexil"),
            red_flag_symptoms_es=("si acudes a urgencias por dolor torácico o haces exámenes de tiroides, avisa SIEMPRE que tomas biotina (puede dar falsos resultados de troponina o TSH)",),
            common_effects_es=("muy bien tolerada; el principal riesgo es la interferencia en análisis de sangre (alerta FDA)",),
            practical_tips_es=("Consultar suspender 48–72 h antes de exámenes de tiroides (TSH/T4L) o hormonas, y avisar en urgencias si evalúan troponina.",),
        ),
        DrugEntry(
            inn_en="vitamin c",
            inn_es="Vitamina C (Ácido ascórbico · Suplemento)",
            rxcui="1151",
            atc_code="A11GA01",
            therapeutic_class_es="Suplemento vitamínico antioxidante",
            aliases=("vitamina c", "vitamin c", "acido ascorbico", "ascorbic acid", "redoxon", "cebid", "cewin", "targifor c", "vitamina c 1g"),
            red_flag_symptoms_es=("cólico renal en personas con antecedentes de cálculos de oxalato si se usan dosis muy altas (>1–2 g/día)",),
            common_effects_es=("molestia gástrica o diarrea leve con dosis altas (>1 g/día)",),
            practical_tips_es=("Mejora la absorción del hierro oral; evitar megadosis crónicas (>1 g/día) si hay historia de cálculos renales o ERC.",),
        ),
        DrugEntry(
            inn_en="vitamin e",
            inn_es="Vitamina E (Tocoferol · Suplemento)",
            rxcui="11256",
            atc_code="A11HA03",
            therapeutic_class_es="Suplemento vitamínico liposoluble",
            aliases=("vitamina e", "vitamin e", "tocoferol", "tocopherol", "alpha tocopherol", "ephynal", "auxina e"),
            red_flag_symptoms_es=("moretones fáciles o sangrado de encías/nariz si se toma en dosis altas (≥400 UI/día) junto a anticoagulantes",),
            common_effects_es=("bien tolerada en dosis habituales; dosis >400 UI/día aumentan riesgo de sangrado",),
            practical_tips_es=("Tomar junto a una comida con algo de grasa saludable; revisar dosis si tomas anticoagulantes o antiagregantes.",),
        ),
        DrugEntry(
            inn_en="vitamin k",
            inn_es="Vitamina K (K1 / K2 · Suplemento)",
            rxcui="11258",
            atc_code="B02BA01",
            therapeutic_class_es="Suplemento vitamínico (coagulación y hueso · antagoniza warfarina)",
            aliases=("vitamina k", "vitamin k", "vitamina k2", "vitamin k2", "vitamina k1", "fitomenadiona", "menaquinona", "mk7", "mk-7", "k2 d3", "d3 k2"),
            red_flag_symptoms_es=("pérdida de efecto anticoagulante (riesgo de trombo/coágulo) si tomas warfarina o acenocumarol (Sintrom)",),
            common_effects_es=("bien tolerada fuera de anticoagulación con antagonistas de vitamina K",),
            practical_tips_es=("Si tomas warfarina o Sintrom, NO inicies ni suspendas suplementos con vitamina K1/K2 (incluidos combos D3+K2) sin avisar a tu clínica de anticoagulación.",),
        ),
        DrugEntry(
            inn_en="thiamine",
            inn_es="Vitamina B1 / Complejo B (Tiamina · Suplemento)",
            rxcui="10493",
            atc_code="A11DA01",
            therapeutic_class_es="Suplemento vitamínico del grupo B",
            aliases=("tiamina", "thiamine", "vitamina b1", "vitamin b1", "complejo b", "complexo b", "b complex", "b-complex", "benerva", "beneurin"),
            red_flag_symptoms_es=("entumecimiento progresivo o ardor en manos/pies si el complejo incluye dosis altas crónicas de vitamina B6 (>50–100 mg/día)",),
            common_effects_es=("orina amarillo brillante (por riboflavina B2, completamente normal e inofensiva)",),
            practical_tips_es=("Tomar por la mañana o con el desayuno; la coloración amarillo intensa de la orina es inofensiva.",),
        ),
        DrugEntry(
            inn_en="multivitamin",
            inn_es="Multivitamínico con minerales (Suplemento)",
            rxcui="89905",
            atc_code="A11AA03",
            therapeutic_class_es="Suplemento multivitamínico y mineral (contiene Ca/Fe/Mg/Zn)",
            aliases=("multivitaminico", "multivitamin", "polivitaminico", "centrum", "supradyn", "pharmaton", "bion3", "bion 3", "lavitan", "one a day", "berocca", "dayamineral", "multicentrum"),
            red_flag_symptoms_es=("reducción de eficacia de levotiroxina, antibióticos (ciprofloxacino/doxiciclina) o antirretrovirales si se toman a la misma hora; posible cambio de INR con warfarina si contiene vitamina K",),
            common_effects_es=("molestia estomacal leve en ayunas o heces más oscuras (por el hierro)",),
            practical_tips_es=("Tomar con el almuerzo o cena y SIEMPRE separar ≥4 h de levotiroxina y ≥2–4 h de antibióticos o medicamentos VIH.",),
        ),
        DrugEntry(
            inn_en="red yeast rice",
            inn_es="Arroz de levadura roja (Monacolina K · Fitoterápico)",
            rxcui="262040",
            atc_code="C10AX",
            therapeutic_class_es="Suplemento fitoterápico hipolipemiante (contiene lovastatina natural)",
            aliases=("arroz de levadura roja", "levadura roja de arroz", "red yeast rice", "monacolina k", "monacolin k", "armolipid", "armolipid plus", "oxicol", "arroz vermelho fermentado"),
            red_flag_symptoms_es=("dolor o debilidad muscular intensa, calambres inusuales u orina oscura (riesgo de miopatía/rabdomiólisis, igual que una estatina)",),
            common_effects_es=("dolor muscular leve, malestar digestivo, elevación leve de enzimas hepáticas",),
            practical_tips_es=("Contiene monacolina K (químicamente idéntica a la lovastatina): NO combinar con estatinas de receta ni con pomelo o inhibidores fuertes CYP3A4.",),
        ),
        DrugEntry(
            inn_en="ginkgo biloba",
            inn_es="Ginkgo biloba (Fitoterápico)",
            rxcui="235449",
            atc_code="N06DX02",
            therapeutic_class_es="Planta medicinal / suplemento (efecto antiagregante plaquetario)",
            aliases=("ginkgo biloba", "ginkgo", "tebonin", "tanakan", "equitam", "kiadon", "ginko"),
            red_flag_symptoms_es=("sangrado inusual (encías, nariz, moretones extensos, heces oscuras) o crisis convulsivas en personas con epilepsia",),
            common_effects_es=("dolor de cabeza leve, malestar digestivo, palpitaciones leves",),
            practical_tips_es=("Evitar combinar con anticoagulantes, aspirina o clopidogrel sin control médico, y suspender 1–2 semanas antes de cirugías programadas.",),
        ),
        DrugEntry(
            inn_en="turmeric",
            inn_es="Cúrcuma / Curcumina (Fitoterápico)",
            rxcui="284969",
            atc_code="A05AX",
            therapeutic_class_es="Planta medicinal / suplemento antiinflamatorio (con/sin piperina)",
            aliases=("curcuma", "cúrcuma", "curcumina", "turmeric", "curcumin", "curcuma con piperina", "acafrao da terra", "açafrão"),
            red_flag_symptoms_es=("moretones o sangrado inusual con anticoagulantes; orina oscura o coloración amarilla de ojos/piel (hepatotoxicidad rara en suplementos concentrados con piperina)",),
            common_effects_es=("acidez o malestar digestivo leve",),
            practical_tips_es=("Como especia culinaria es segura; en cápsulas concentradas (sobre todo con piperina) vigilar cruces con anticoagulantes y fármacos CYP3A4.",),
        ),
        DrugEntry(
            inn_en="garlic extract",
            inn_es="Ajo concentrado (Suplemento)",
            rxcui="4686",
            atc_code="C10AX",
            therapeutic_class_es="Suplemento fitoterápico cardiovascular (efecto antiplaquetario)",
            aliases=("ajo concentrado", "extracto de ajo", "garlic extract", "garlic supplement", "ajo en capsulas", "extrato de alho", "kyolic"),
            red_flag_symptoms_es=("moretones frecuentes o sangrado prolongado al combinarse con anticoagulantes o antiagregantes",),
            common_effects_es=("reflujo, olor corporal/aliento a ajo, malestar gástrico leve",),
            practical_tips_es=("El ajo en la comida habitual es seguro; evitar cápsulas concentradas junto a warfarina/antiagregantes y antes de cirugías.",),
        ),
        DrugEntry(
            inn_en="coenzyme q10",
            inn_es="Coenzima Q10 (Ubiquinona / Ubiquinol · Suplemento)",
            rxcui="314031",
            atc_code="C01EB09",
            therapeutic_class_es="Suplemento antioxidante mitocondrial",
            aliases=("coenzima q10", "coenzyme q10", "coq10", "co-q10", "ubiquinona", "ubiquinol", "q10"),
            red_flag_symptoms_es=("descenso del INR si tomas warfarina o acenocumarol (su estructura es similar a la vitamina K)",),
            common_effects_es=("bien tolerada; ocasionalmente insomnio leve si se toma de noche o molestia digestiva leve",),
            practical_tips_es=("Tomar con el desayuno o almuerzo (es liposoluble y evita insomnio nocturno); vigilar INR si tomas warfarina.",),
        ),
        DrugEntry(
            inn_en="berberine",
            inn_es="Berberina (Fitoterápico)",
            rxcui="1426",
            atc_code="A10BX",
            therapeutic_class_es="Suplemento fitoterápico metabólico (inhibidor CYP2D6/CYP3A4/P-gp)",
            aliases=("berberina", "berberine", "berberis"),
            red_flag_symptoms_es=("síntomas de azúcar baja (sudor frío, temblor, confusión) si se combina con metformina/insulina/sulfonilureas; toxicidad de inmunosupresores",),
            common_effects_es=("estreñimiento, gases o molestia abdominal leve",),
            practical_tips_es=("Inhibe enzimas CYP3A4/CYP2D6 y P-gp: comentar siempre con el médico si tomas antidiabéticos, anticoagulantes, estatinas o inmunosupresores.",),
        ),
        DrugEntry(
            inn_en="green tea extract",
            inn_es="Extracto de té verde (EGCG concentrado · Suplemento)",
            rxcui="1309234",
            atc_code="V03AX",
            therapeutic_class_es="Suplemento fitoterápico concentrado (inhibe transportador OATP1A2)",
            aliases=("extracto de te verde", "te verde capsulas", "green tea extract", "egcg", "cha verde capsulas", "extrato de cha verde"),
            red_flag_symptoms_es=("náuseas persistentes, dolor abdominal derecho u orina oscura (hepatotoxicidad documentada con extractos concentrados EGCG en ayunas)",),
            common_effects_es=("nerviosismo, insomnio o palpitaciones (si contiene cafeína)",),
            practical_tips_es=("Nunca tomar extractos concentrados EGCG en ayunas; separar de nadolol, rosuvastatina y fexofenadina (reduce su absorción).",),
        ),
        DrugEntry(
            inn_en="activated charcoal",
            inn_es="Carbón activado (Adsorbente oral · Suplemento)",
            rxcui="2268",
            atc_code="A07BA01",
            therapeutic_class_es="Suplemento / adsorbente digestivo (bloquea absorción de fármacos)",
            aliases=("carbon activado", "carbón activado", "activated charcoal", "carvao ativado", "carvão ativado", "arkocapsulas carbon", "ultracarbon"),
            red_flag_symptoms_es=("pérdida de efecto de medicamentos esenciales (anticonceptivos, anticoagulantes, tiroides, anticonvulsivantes) si se toman juntos",),
            common_effects_es=("heces negras (completamente normal por el carbón) y estreñimiento leve",),
            practical_tips_es=("Separar SIEMPRE al menos 2–3 horas de CUALQUIER medicamento oral (el carbón atrapa y elimina los remedios en el intestino).",),
        ),
        DrugEntry(
            inn_en="psyllium",
            inn_es="Psyllium / Fibra soluble (Suplemento)",
            rxcui="8928",
            atc_code="A06AC01",
            therapeutic_class_es="Suplemento de fibra formadora de volumen",
            aliases=("psyllium", "psilio", "metamucil", "plantaben", "plantago ovata", "fibra soluble", "ispaghula", "ispagula"),
            red_flag_symptoms_es=("dificultad para tragar u obstrucción si se ingiere con muy poca agua",),
            common_effects_es=("gases o distensión abdominal inicial (mejora al subir la dosis gradualmente)",),
            practical_tips_es=("Tomar con abundante agua (un vaso lleno) y separar ≥2 horas de levotiroxina, digoxina, litio y carbamazepina.",),
        ),
        DrugEntry(
            inn_en="probiotics",
            inn_es="Probióticos (Lactobacillus / S. boulardii · Suplemento)",
            rxcui="35827",
            atc_code="A07FA01",
            therapeutic_class_es="Suplemento probiótico / microbiota intestinal",
            aliases=("probioticos", "probióticos", "probiotics", "floratil", "perenterol", "ultralevura", "ultra levura", "biogaia", "enterogermina", "saccharomyces boulardii", "lactobacillus", "multiflora", "bifidobacterium"),
            red_flag_symptoms_es=("fiebre persistente en personas con inmunosupresión severa o catéter venoso central (evitar probióticos vivos sin aprobación médica)",),
            common_effects_es=("gases leves los primeros días",),
            practical_tips_es=("Si tomas antibióticos, separa el probiótico bacteriano ≥2 horas del antibiótico; si tomas antifúngicos (fluconazol), pueden inactivar Saccharomyces boulardii.",),
        ),
        DrugEntry(
            inn_en="selenium",
            inn_es="Selenio (Suplemento mineral)",
            rxcui="9642",
            atc_code="A12CE02",
            therapeutic_class_es="Suplemento mineral antioxidante (soporte tiroideo)",
            aliases=("selenio", "selenium", "selenometionina", "selenomethionine"),
            red_flag_symptoms_es=("aliento metálico/ajo, caída de cabello o fragilidad ungueal si se exceden dosis altas (>400 mcg/día)",),
            common_effects_es=("muy bien tolerado en dosis habituales de 55–200 mcg/día",),
            practical_tips_es=("Frecuentemente usado en tiroiditis de Hashimoto; no exceder 200 mcg/día salvo indicación médica y separar de levotiroxina en ayunas.",),
        ),
        DrugEntry(
            inn_en="collagen",
            inn_es="Colágeno hidrolizado (Suplemento)",
            rxcui="2727",
            atc_code="M09AX",
            therapeutic_class_es="Suplemento proteico articular / piel",
            aliases=("colageno", "colágeno", "colageno hidrolizado", "collagen", "collagen peptides", "colageno tipo 2", "uc-ii", "genacol"),
            red_flag_symptoms_es=("reacción alérgica si deriva de pescado/mariscos en personas con alergia alimentaria",),
            common_effects_es=("muy bien tolerado; ocasionalmente sensación de saciedad leve",),
            practical_tips_es=("Bajo potencial de interacción con medicamentos; revisa la etiqueta por si trae magnesio, vitamina C o cúrcuma añadidos.",),
        ),
        DrugEntry(
            inn_en="glucosamine",
            inn_es="Glucosamina / Condroitina (Suplemento)",
            rxcui="4832",
            atc_code="M01AX05",
            therapeutic_class_es="Suplemento articular (puede elevar INR con warfarina)",
            aliases=("glucosamina", "glucosamine", "condroitina", "chondroitin", "artrilase", "dona", "flextrin", "condroflex", "movial"),
            red_flag_symptoms_es=("moretones o sangrado inusual si tomas warfarina o acenocumarol (interacción documentada de elevación de INR)",),
            common_effects_es=("malestar gástrico leve; precaución en alergia a mariscos si deriva de crustáceos",),
            practical_tips_es=("Evitar o vigilar estrechamente el INR si tomas warfarina/Sintrom; tomar junto a las comidas.",),
        ),
        DrugEntry(
            inn_en="ginseng",
            inn_es="Ginseng (Panax ginseng · Fitoterápico)",
            rxcui="4795",
            atc_code="A13A",
            therapeutic_class_es="Planta adaptógena / suplemento energizante",
            aliases=("ginseng", "panax ginseng", "ginseng coreano", "ginseng rojo", "korean ginseng"),
            red_flag_symptoms_es=("descenso de INR con warfarina, insomnio/agitación intensa o bajada de azúcar con antidiabéticos",),
            common_effects_es=("insomnio, nerviosismo, dolor de cabeza o ligero aumento de presión arterial",),
            practical_tips_es=("Tomar por la mañana (evita insomnio); comentar con el médico si tomas warfarina, antidepresivos o antidiabéticos.",),
        ),
        DrugEntry(
            inn_en="milk thistle",
            inn_es="Cardo mariano (Silimarina · Fitoterápico)",
            rxcui="236154",
            atc_code="A05BA03",
            therapeutic_class_es="Planta medicinal / suplemento hepatoprotector",
            aliases=("cardo mariano", "silimarina", "silymarin", "milk thistle", "legalon", "cardo-mariano", "silibinina"),
            red_flag_symptoms_es=("reacción alérgica en personas alérgicas a plantas de la familia Asteraceae (ambrosía, margaritas)",),
            common_effects_es=("efecto laxante leve o malestar digestivo pasajero",),
            practical_tips_es=("Precaución con fármacos de margen estrecho metabolizados por CYP2C9/P-gp (warfarina, sirolimus).",),
        ),
        DrugEntry(
            inn_en="cranberry",
            inn_es="Arándano rojo (Cranberry concentrado · Suplemento)",
            rxcui="261261",
            atc_code="G04BX",
            therapeutic_class_es="Suplemento fitoterápico urinario",
            aliases=("arandano rojo", "arándano rojo", "cranberry", "oxicoco", "cistitus", "urocran", "cysticlean", "cranberry capsulas"),
            red_flag_symptoms_es=("moretones o elevación de INR si se consumen grandes dosis de extracto concentrado junto a warfarina/Sintrom",),
            common_effects_es=("bien tolerado; exceso de dosis puede favorecer cálculos renales de oxalato",),
            practical_tips_es=("Si tomas warfarina o Sintrom, evita megadosis de jugo/extracto de arándano rojo o realiza control adicional de INR.",),
        ),
    ]


def build_supplement_ddis_v230(CuratedDdi: type) -> list[Any]:
    """26 clinically verified, high-impact Supplement <-> Medication interaction rules."""
    return [
        # 1. Biotin + Levothyroxine (FDA Safety Communication — Lab Immunoassay Interference!)
        CuratedDdi(
            drug_a="biotin",
            drug_b="levothyroxine",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Interferencia analítica (inmunoensayos estreptavidina-biotina)",),
            title_es="Biotina (suplemento) puede falsificar los exámenes de tiroides (TSH falsa baja / T4L falsa alta)",
            patient_title_es="La biotina para pelo/uñas puede engañar tus exámenes de tiroides",
            patient_summary_es=(
                "La biotina no cambia directamente la levotiroxina en tu cuerpo, pero SÍ interfiere con el análisis de sangre "
                "de tiroides haciendo parecer que tienes exceso de hormona (TSH falsamente baja), lo que puede llevar a ajustes erróneos de dosis."
            ),
            clinical_detail_es=(
                "Alerta de Seguridad FDA: dosis de biotina ≥5 mg/día interfieren con inmunoensayos basados en estreptavidina-biotina "
                "(TSH falsamente baja, T4L/T3L falsamente altas y troponina cardíaca falsamente baja en urgencias)."
            ),
            red_flag_symptoms_es=("avisar SIEMPRE en urgencias que tomas biotina si consultaras por dolor de pecho (puede falsificar la troponina)",),
            management_es="Consultar suspender el suplemento de biotina 48–72 horas antes de la extracción de sangre para TSH/T4L y notificarlo al laboratorio.",
            alternative_discussion_es="No requiere suspender la levotiroxina; basta pausar la biotina 2–3 días antes del examen de sangre.",
            source="FDA Safety Communication (Biotin Lab Interference) / AEMPS",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("TSH / T4 Libre (repetir tras 48–72 h sin biotina si hubo discordancia clínica)",),
        ),
        # 2. Vitamin K + Warfarin / Acenocoumarol
        CuratedDdi(
            drug_a="vitamin k",
            drug_b="warfarin",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Antagonismo directo de factores de coagulación II, VII, IX, X",),
            title_es="Vitamina K (suplemento) anula directamente el efecto anticoagulante de la warfarina",
            patient_title_es="El suplemento de Vitamina K frena el efecto de tu warfarina",
            patient_summary_es=(
                "La warfarina actúa bloqueando la vitamina K. Tomar suplementos con vitamina K1 o K2 (incluso combinados con vitamina D3) "
                "puede revertir la anticoagulación y aumentar el riesgo de coágulos."
            ),
            clinical_detail_es=(
                "Antagonismo farmacodinámico directo sobre la epóxido reductasa de vitamina K (VKORC1). Reduce abruptamente el INR y eleva el riesgo tromboembólico."
            ),
            red_flag_symptoms_es=("hinchazón o dolor en una pierna", "falta de aire súbita", "debilidad en un lado del cuerpo o dificultad para hablar"),
            management_es="Evitar suplementos con vitamina K1/K2 (incluyendo combos D3+K2) mientras tomas warfarina, salvo indicación expresa y monitoreo estrecho de INR.",
            alternative_discussion_es="Si necesitas vitamina D, elegir vitamina D3 sola sin vitamina K añadida.",
            source="FDA Drug Label (Warfarin SPL §7) / AEMPS SmPC §4.5",
            spacing_solvable=False,
            resolution_owner="prescriber",
            monitoring_labs_es=("INR en 3–5 días tras cualquier cambio en suplementos con vitamina K",),
        ),
        CuratedDdi(
            drug_a="vitamin k",
            drug_b="acenocoumarol",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Antagonismo directo de factores de coagulación II, VII, IX, X",),
            title_es="Vitamina K (suplemento) anula directamente el efecto anticoagulante del acenocumarol (Sintrom)",
            patient_title_es="El suplemento de Vitamina K frena el efecto del Sintrom",
            patient_summary_es=(
                "Los suplementos con vitamina K1 o K2 (frecuentes en fórmulas D3+K2) contrarrestan directamente el acenocumarol y pueden hacer que la sangre coagule de más."
            ),
            clinical_detail_es=(
                "Antagonismo directo del mecanismo anticoagulante del acenocumarol con descenso rápido del INR y riesgo trombótico."
            ),
            red_flag_symptoms_es=("hinchazón o dolor en pantorrilla", "falta de aire brusca", "alteración súbita del habla o visión"),
            management_es="Evitar suplementos que contengan vitamina K1/K2; si necesitas vitamina D, usar D3 pura sin K2 y controlar INR.",
            alternative_discussion_es="Vitamina D3 sola sin vitamina K2.",
            source="AEMPS CIMA SmPC §4.5 (Acenocumarol)",
            spacing_solvable=False,
            resolution_owner="prescriber",
            monitoring_labs_es=("INR en 3–5 días si hubo exposición",),
        ),
        # 3. Red Yeast Rice (Monacolin K = hidden lovastatin!) + Statins & Clarithromycin
        CuratedDdi(
            drug_a="red yeast rice",
            drug_b="atorvastatin",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Duplicidad terapéutica oculta (Monacolina K = Lovastatina + Estatina)",),
            title_es="Duplicidad oculta de estatina: Arroz de levadura roja (Monacolina K) + Atorvastatina",
            patient_title_es="¡Ojo! El arroz de levadura roja contiene una estatina natural y duplica tu atorvastatina",
            patient_summary_es=(
                "El arroz de levadura roja contiene monacolina K, una sustancia químicamente igual a la lovastatina. "
                "Tomarlo junto con atorvastatina suma dos estatinas a la vez y eleva el riesgo de dolor o daño muscular y hepático."
            ),
            clinical_detail_es=(
                "Duplicidad farmacológica aditiva (HMG-CoA reductasa): monacolina K (lovastatina) + atorvastatina incrementa riesgo de miopatía, rabdomiólisis y elevación de transaminasas."
            ),
            red_flag_symptoms_es=("dolor, sensibilidad o debilidad muscular inusual", "orina oscura color té", "cansancio extremo"),
            management_es="No combinar arroz de levadura roja con una estatina recetada; mantener únicamente el tratamiento prescrito por tu médico.",
            alternative_discussion_es="Suspender el suplemento de arroz de levadura roja y ajustar la terapia lipídica con tu médico si hace falta.",
            source="EFSA Scientific Opinion (Monacolins) / FDA / EMA",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("CPK y transaminasas si hay síntomas musculares",),
        ),
        CuratedDdi(
            drug_a="red yeast rice",
            drug_b="rosuvastatin",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Duplicidad terapéutica oculta (Monacolina K = Lovastatina + Estatina)",),
            title_es="Duplicidad oculta de estatina: Arroz de levadura roja (Monacolina K) + Rosuvastatina",
            patient_title_es="El arroz de levadura roja duplica el efecto de tu rosuvastatina",
            patient_summary_es=(
                "La monacolina K del arroz de levadura roja es una estatina natural (lovastatina). Combinarla con rosuvastatina aumenta el riesgo de daño muscular."
            ),
            clinical_detail_es="Duplicidad de inhibidores de HMG-CoA reductasa con riesgo aumentado de miopatía/rabdomiólisis y toxicidad hepática.",
            red_flag_symptoms_es=("dolor muscular generalizado", "debilidad en muslos o brazos", "orina oscura"),
            management_es="Evitar el suplemento de arroz de levadura roja mientras tomas rosuvastatina.",
            source="EFSA Scientific Opinion (Monacolins) / FDA / EMA",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("CPK si hay mialgias",),
        ),
        CuratedDdi(
            drug_a="red yeast rice",
            drug_b="simvastatin",
            severity="major",
            mechanism_type="PK+PD",
            shared_pathways=("Duplicidad de estatina + competencia CYP3A4",),
            title_es="Duplicidad oculta de estatina: Arroz de levadura roja (Monacolina K) + Simvastatina",
            patient_title_es="El arroz de levadura roja duplica tu simvastatina y eleva el riesgo muscular",
            patient_summary_es=(
                "Ambos compuestos actúan como estatinas y compiten por la misma enzima del hígado (CYP3A4), aumentando significativamente el riesgo de dolor o lesión muscular."
            ),
            clinical_detail_es="Monacolina K (lovastatina) + simvastatina: duplicidad HMG-CoA reductasa y competencia CYP3A4 con alto riesgo de rabdomiólisis.",
            red_flag_symptoms_es=("dolor o calambres musculares intensos", "orina oscura"),
            management_es="Suspender el suplemento de arroz de levadura roja y continuar solo el esquema médico.",
            source="EFSA Scientific Opinion / FDA Drug Label",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("CPK y perfil hepático si hay síntomas",),
        ),
        CuratedDdi(
            drug_a="red yeast rice",
            drug_b="clarithromycin",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4",),
            title_es="Claritromicina acumula la monacolina K (lovastatina) del arroz de levadura roja",
            patient_title_es="El antibiótico puede hacer que el arroz de levadura roja dañe los músculos",
            patient_summary_es=(
                "La claritromicina bloquea la eliminación de la monacolina K (lovastatina natural del arroz de levadura roja), disparando el riesgo de daño muscular grave."
            ),
            clinical_detail_es="Inhibición potente de CYP3A4 por claritromicina sobre lovastatina (monacolina K): contraindicación equivalente a claritromicina + lovastatina.",
            red_flag_symptoms_es=("dolor o debilidad muscular", "orina oscura"),
            management_es="Pausar el suplemento de arroz de levadura roja durante todo el curso de claritromicina.",
            source="FDA Drug Label (Lovastatin / Clarithromycin SPL §7)",
            spacing_solvable=False,
            resolution_owner="shared",
        ),
        # 4. Multivitamin with minerals (Ca/Fe/Mg/Zn + Vit K) chelation & INR interactions
        CuratedDdi(
            drug_a="multivitamin",
            drug_b="levothyroxine",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("Quelación gastrointestinal (hierro, calcio, magnesio, zinc)",),
            title_es="Multivitamínico con minerales reduce la absorción de levotiroxina (separar ≥4 horas)",
            patient_title_es="El multivitamínico bloquea la absorción de tu pastilla de tiroides si van juntos",
            patient_summary_es=(
                "Los multivitamínicos suelen contener hierro, calcio y magnesio que atrapan la levotiroxina en el estómago e impiden que funcione bien. "
                "Esto se resuelve fácilmente separándolos al menos 4 horas."
            ),
            clinical_detail_es="Cationes polivalentes (Fe²⁺, Ca²⁺, Mg²⁺, Zn²⁺) en multivitamínicos forman complejos insolubles con levotiroxina, elevando la TSH.",
            red_flag_symptoms_es=("cansancio persistente, frío o alza de TSH en controles",),
            management_es="Tomar levotiroxina en ayunas con agua y dejar el multivitamínico para el almuerzo o cena (separar ≥4 horas).",
            source="FDA Drug Label (Levothyroxine SPL §7) / AEMPS SmPC §4.5",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="multivitamin",
            drug_b="ciprofloxacin",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("Quelación por cationes polivalentes (Ca/Fe/Mg/Zn)",),
            title_es="Multivitamínico con minerales bloquea la absorción de ciprofloxacino (fracaso antibiótico)",
            patient_title_es="El multivitamínico puede impedir que el antibiótico haga efecto",
            patient_summary_es=(
                "El calcio, hierro, magnesio y zinc del multivitamínico se pegan al ciprofloxacino e impiden que pase a la sangre. "
                "Separar las tomas evita que falle el tratamiento."
            ),
            clinical_detail_es="Quelación de fluoroquinolonas por cationes divalentes/trivalentes puede reducir la biodisponibilidad hasta en 50–90%.",
            red_flag_symptoms_es=("falta de mejoría de la infección tras 48–72 h",),
            management_es="Tomar ciprofloxacino al menos 2 horas ANTES o 6 horas DESPUÉS del multivitamínico (o pausar el multivitamínico durante el curso corto).",
            source="FDA Drug Label (Ciprofloxacin SPL §7) / AEMPS SmPC §4.5",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="multivitamin",
            drug_b="doxycycline",
            severity="moderate",
            mechanism_type="PK",
            shared_pathways=("Quelación por cationes polivalentes (Ca/Fe/Mg/Zn)",),
            title_es="Multivitamínico con minerales disminuye la absorción de doxiciclina",
            patient_title_es="Separa el multivitamínico de la doxiciclina para que el antibiótico funcione bien",
            patient_summary_es=(
                "Los minerales del multivitamínico (hierro, calcio, magnesio, zinc) reducen la absorción de la doxiciclina si se toman juntos."
            ),
            clinical_detail_es="Quelación gastrointestinal por cationes polivalentes disminuye el AUC de tetraciclinas.",
            red_flag_symptoms_es=("persistencia de la infección",),
            management_es="Separar al menos 2–3 horas la toma de doxiciclina y el multivitamínico.",
            source="FDA Drug Label (Doxycycline SPL §7) / AEMPS SmPC §4.5",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="multivitamin",
            drug_b="dolutegravir",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("Quelación de inhibidor de integrasa (Ca/Fe/Mg/Zn)",),
            title_es="Multivitamínico con minerales reduce niveles de dolutegravir (riesgo de fallo virológico)",
            patient_title_es="Separa el multivitamínico de tu tratamiento con dolutegravir",
            patient_summary_es=(
                "Los minerales del multivitamínico (calcio, hierro, magnesio, zinc) reducen la absorción de dolutegravir. "
                "Separar las tomas protege la eficacia del tratamiento."
            ),
            clinical_detail_es="Cationes polivalentes quelan el sitio activo de dolutegravir (reducción AUC hasta 54% en ayunas). Tomar dolutegravir 2 h antes o 6 h después de cationes (o junto con comida solo si el suplemento es de calcio/hierro sin magnesio/aluminio).",
            red_flag_symptoms_es=("riesgo de rebote viral si se toman juntos repetidamente en ayunas",),
            management_es="Tomar dolutegravir 2 horas ANTES o 6 horas DESPUÉS del multivitamínico con minerales.",
            source="FDA Drug Label (Dolutegravir SPL §7) / EMA EPAR",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="multivitamin",
            drug_b="bictegravir",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("Quelación de inhibidor de integrasa (Mg/Al/Ca/Fe)",),
            title_es="Multivitamínico con minerales reduce niveles de bictegravir (Biktarvy)",
            patient_title_es="Separa el multivitamínico de Biktarvy (bictegravir)",
            patient_summary_es=(
                "El magnesio, calcio y hierro de los multivitamínicos reducen la absorción de bictegravir y pueden restarle eficacia."
            ),
            clinical_detail_es="Cationes polivalentes quelan bictegravir (disminución AUC significativa si se administran simultáneamente).",
            red_flag_symptoms_es=("pérdida de control virológico si se administran juntos de forma habitual",),
            management_es="Separar Biktarvy al menos 2 horas ANTES o 6 horas DESPUÉS del multivitamínico (especialmente si contiene magnesio).",
            source="FDA Drug Label (Biktarvy SPL §7) / EMA EPAR",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="multivitamin",
            drug_b="alendronate",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("Quelación gastrointestinal (calcio/magnesio/hierro)",),
            title_es="Multivitamínico con minerales bloquea la absorción de alendronato",
            patient_title_es="Toma el alendronato solo con agua y deja el multivitamínico para más tarde",
            patient_summary_es=(
                "El alendronato necesita el estómago completamente vacío; el calcio y minerales del multivitamínico anulan casi por completo su absorción."
            ),
            clinical_detail_es="Cationes polivalentes quelan bisfosfonatos orales impidiendo su absorción intestinal (ya de por sí <1%).",
            red_flag_symptoms_es=("dolor al tragar o ardor esofágico si no se toma con abundante agua y erguido",),
            management_es="Tomar alendronato en ayunas solo con agua simple y esperar al menos 30–60 min (idealmente 2 h para suplementos minerales).",
            source="FDA Drug Label (Alendronate SPL §7) / AEMPS SmPC",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="multivitamin",
            drug_b="warfarin",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Posible contenido de Vitamina K en multivitamínicos",),
            title_es="Multivitamínico puede alterar el INR de la warfarina si contiene vitamina K",
            patient_title_es="Revisa la etiqueta del multivitamínico: si trae vitamina K puede mover tu INR",
            patient_summary_es=(
                "Muchos multivitamínicos (como Centrum o Supradyn) incluyen vitamina K. Si los empiezas o los dejas bruscamente, el nivel de warfarina (INR) puede cambiar."
            ),
            clinical_detail_es="Aporte variable de vitamina K1 en polivitamínicos (25–80 mcg/comprimido) puede reducir el INR con warfarina.",
            red_flag_symptoms_es=("alteración del INR en tu control habitual",),
            management_es="Revisar si el multivitamínico contiene vitamina K; mantener aporte constante o elegir una fórmula sin vitamina K y controlar INR.",
            source="FDA Drug Label (Warfarin SPL §7) / NIH ODS",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("INR tras iniciar o suspender el multivitamínico",),
        ),
        # 5. Ginkgo Biloba / Turmeric / Garlic / Vitamin E / Glucosamine / Ginseng / CoQ10 / Cranberry + Anticoagulants/Antiplatelets
        CuratedDdi(
            drug_a="ginkgo biloba",
            drug_b="warfarin",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Inhibición plaquetaria aditiva (PAF) + anticoagulación",),
            title_es="Ginkgo biloba + Warfarina: riesgo aumentado de sangrado",
            patient_title_es="El Ginkgo biloba junto a warfarina aumenta el riesgo de sangrados",
            patient_summary_es=(
                "El ginkgo biloba hace que las plaquetas se agrupen menos; sumado a la warfarina eleva el riesgo de moretones, sangrados digestivos o hemorragias."
            ),
            clinical_detail_es="Efecto antiagregante (antagonismo del factor activador plaquetario) aditivo con anticoagulación antagonista de vitamina K; casos de sangrado mayor documentados.",
            red_flag_symptoms_es=("heces negras o con sangre", "orina rojiza", "moretones extensos sin golpe", "dolor de cabeza súbito intenso"),
            management_es="Evitar suplementos de Ginkgo biloba mientras tomas warfarina; si ya lo usas, consultar con tu médico y controlar INR.",
            source="EMA HMPC Monograph (Ginkgo folium) / FDA / NIH ODS",
            spacing_solvable=False,
            resolution_owner="prescriber",
            monitoring_labs_es=("INR y signos clínicos de sangrado",),
        ),
        CuratedDdi(
            drug_a="ginkgo biloba",
            drug_b="apixaban",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Antiagregación plaquetaria aditiva + anticoagulante oral directo",),
            title_es="Ginkgo biloba + Apixabán: mayor riesgo de sangrado",
            patient_title_es="Ginkgo biloba puede sumar riesgo de sangrado con apixabán",
            patient_summary_es=(
                "Tanto el apixabán como el ginkgo biloba actúan sobre la coagulación/plaquetas, aumentando el riesgo de sangrado o hematomas."
            ),
            clinical_detail_es="Efecto antiplaquetario aditivo sobre anticoagulación inhibidora de factor Xa (apixabán).",
            red_flag_symptoms_es=("sangrado persistente de encías o nariz", "heces negras", "moretones inusuales"),
            management_es="Evitar suplementos concentrados de Ginkgo biloba o comentarlo con el prescriptor antes de iniciar.",
            source="EMA HMPC Monograph (Ginkgo folium) / FDA SPL",
            spacing_solvable=False,
            resolution_owner="shared",
        ),
        CuratedDdi(
            drug_a="ginkgo biloba",
            drug_b="clopidogrel",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Doble efecto antiagregante plaquetario",),
            title_es="Ginkgo biloba + Clopidogrel: riesgo aditivo de sangrado",
            patient_title_es="Ginkgo biloba suma efecto anticoagulante/antiplaquetario con clopidogrel",
            patient_summary_es="Combinar ginkgo biloba con clopidogrel aumenta la tendencia a moretones y sangrados.",
            clinical_detail_es="Sinergia farmacodinámica antiplaquetaria (PAF + P2Y12).",
            red_flag_symptoms_es=("moretones frecuentes", "sangrado digestivo o nasal prolongado"),
            management_es="Evitar el suplemento de Ginkgo biloba mientras tomas clopidogrel.",
            source="EMA HMPC Monograph / NIH ODS",
            spacing_solvable=False,
            resolution_owner="shared",
        ),
        CuratedDdi(
            drug_a="turmeric",
            drug_b="warfarin",
            severity="moderate",
            mechanism_type="PK+PD",
            shared_pathways=("Efecto antiplaquetario + inhibición CYP2C9/CYP3A4 (especialmente con piperina)",),
            title_es="Cúrcuma / Curcumina concentrada + Warfarina: posible elevación de INR y sangrado",
            patient_title_es="Las cápsulas de cúrcuma pueden potenciar de más tu warfarina",
            patient_summary_es=(
                "Aunque usar cúrcuma como condimento en las comidas es seguro, las cápsulas concentradas (sobre todo con piperina) pueden elevar el INR y el riesgo de sangrado."
            ),
            clinical_detail_es="Curcumina y piperina inhiben CYP2C9/CYP3A4 y ejercen efecto antiplaquetario leve, con reportes de elevación del INR con warfarina.",
            red_flag_symptoms_es=("moretones fáciles", "sangrado de encías", "heces oscuras"),
            management_es="Evitar suplementos concentrados de cúrcuma/curcumina con warfarina o vigilar INR de cerca tras iniciarlos.",
            source="EMA HMPC / FDA / NIH ODS",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("INR en 5–7 días si se consume extracto concentrado",),
        ),
        CuratedDdi(
            drug_a="turmeric",
            drug_b="apixaban",
            severity="moderate",
            mechanism_type="PK+PD",
            shared_pathways=("CYP3A4 / P-gp (piperina) + efecto antiplaquetario",),
            title_es="Cúrcuma con piperina + Apixabán: posible aumento de exposición y sangrado",
            patient_title_es="Suplementos concentrados de cúrcuma (con piperina) requieren precaución con apixabán",
            patient_summary_es=(
                "Las cápsulas de cúrcuma con pimienta negra (piperina) pueden frenar ligeramente la eliminación del apixabán y sumar riesgo de sangrado."
            ),
            clinical_detail_es="Piperina inhibe CYP3A4 y P-gp (vías de eliminación de apixabán) y la curcumina añade efecto antiplaquetario.",
            red_flag_symptoms_es=("moretones inusuales", "sangrado digestivo o urinario"),
            management_es="Preferir solo uso culinario habitual y evitar cápsulas concentradas con piperina junto a apixabán.",
            source="EMA HMPC / NIH ODS",
            spacing_solvable=False,
            resolution_owner="shared",
        ),
        CuratedDdi(
            drug_a="glucosamine",
            drug_b="warfarin",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Potenciación anticoagulante (elevación documentada de INR)",),
            title_es="Glucosamina + Warfarina: riesgo documentado de elevación del INR y sangrado",
            patient_title_es="La glucosamina para articulaciones puede subir demasiado tu INR con warfarina",
            patient_summary_es=(
                "Existen múltiples reportes oficiales de aumento importante del INR y sangrados al iniciar suplementos de glucosamina junto a warfarina."
            ),
            clinical_detail_es="Interacción bien documentada por agencias reguladoras (FDA/MHRA/TGA): elevación clínicamente significativa del INR y hemorragia con warfarina/acenocumarol.",
            red_flag_symptoms_es=("moretones espontáneos", "sangrado de encías o nariz", "heces negras o sangre en orina"),
            management_es="Evitar suplementos de glucosamina (y combos glucosamina+condroitina) si tomas warfarina; si ya lo tomas, controlar INR pronto antes de modificarlo.",
            source="FDA / MHRA / AEMPS SmPC (Glucosamina §4.5)",
            spacing_solvable=False,
            resolution_owner="prescriber",
            monitoring_labs_es=("INR en 3–5 días si se inicia o suspende glucosamina",),
        ),
        CuratedDdi(
            drug_a="coenzyme q10",
            drug_b="warfarin",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Analogía estructural con vitamina K2",),
            title_es="Coenzima Q10 + Warfarina: posible reducción leve del INR",
            patient_title_es="La Coenzima Q10 puede bajar ligeramente el efecto de la warfarina",
            patient_summary_es=(
                "La Coenzima Q10 tiene una estructura parecida a la vitamina K y en algunas personas reduce el INR de la warfarina."
            ),
            clinical_detail_es="Posible antagonismo leve de anticoagulantes cumarínicos por similitud estructural con menaquinona (vitamina K2).",
            red_flag_symptoms_es=("INR por debajo de tu rango objetivo",),
            management_es="Si decides usar CoQ10 con warfarina, avisa a tu clínica de anticoagulación para controlar INR en 1–2 semanas.",
            source="NIH ODS / FDA SPL",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("INR tras 1–2 semanas de inicio o suspensión",),
        ),
        CuratedDdi(
            drug_a="vitamin e",
            drug_b="warfarin",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Inhibición dependiente de vitamina K en dosis altas (≥400 UI/día)",),
            title_es="Vitamina E en dosis altas (≥400 UI/día) + Warfarina: mayor riesgo de sangrado",
            patient_title_es="Dosis altas de Vitamina E pueden potenciar el sangrado con warfarina",
            patient_summary_es=(
                "Dosis altas de vitamina E (400 UI/día o más) pueden sumar efecto anticoagulante a la warfarina y favorecer hematomas o sangrados."
            ),
            clinical_detail_es="Dosis supra-fisiológicas de alfa-tocoferol inhiben factores dependientes de vitamina K y función plaquetaria.",
            red_flag_symptoms_es=("moretones frecuentes", "sangrado nasal o de encías"),
            management_es="Evitar suplementos con ≥400 UI/día de vitamina E junto a warfarina; controlar INR si ya la consumes.",
            source="FDA Drug Label (Warfarin SPL §7) / NIH ODS",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("INR si se usan dosis ≥400 UI/día",),
        ),
        CuratedDdi(
            drug_a="ginseng",
            drug_b="warfarin",
            severity="moderate",
            mechanism_type="PK+PD",
            shared_pathways=("Reducción documentada de INR (Panax ginseng)",),
            title_es="Ginseng + Warfarina: puede disminuir el efecto anticoagulante (bajar el INR)",
            patient_title_es="El Ginseng puede reducir la protección de tu warfarina",
            patient_summary_es="Estudios clínicos muestran que el ginseng americano/coreano puede bajar el INR y restar protección frente a coágulos.",
            clinical_detail_es="Panax/American ginseng ha demostrado reducir el AUC y el INR de warfarina en ensayos clínicos controlados.",
            red_flag_symptoms_es=("INR bajo el rango objetivo",),
            management_es="Evitar suplementos de ginseng mientras tomas warfarina o realizar control adicional de INR.",
            source="NIH ODS / EMA HMPC Monograph",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("INR tras inicio o retiro",),
        ),
        # 6. Berberine + Metformin / Tacrolimus
        CuratedDdi(
            drug_a="berberine",
            drug_b="metformin",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Activación aditiva de AMPK (hipoglucemia / efectos GI)",),
            title_es="Berberina + Metformina: efecto hipoglucemiante y gastrointestinal aditivo",
            patient_title_es="Berberina suma efecto sobre el azúcar y el estómago junto a metformina",
            patient_summary_es=(
                "La berberina baja la glucosa de forma parecida a la metformina. Combinarlas sin avisar al médico puede causar malestar digestivo o azúcar más baja de lo esperado."
            ),
            clinical_detail_es="Efecto aditivo sensibilizador de insulina (AMPK) y competencia por transportadores OCT; mayor riesgo GI y de hipoglucemia si además se usan secretagogos/insulina.",
            red_flag_symptoms_es=("temblor, sudor frío o mareo (hipoglucemia)", "diarrea persistente"),
            management_es="Informar al médico si usas berberina junto a metformina y vigilar tus controles de glucemia.",
            source="NIH NCCIH / Literatura farmacológica clínica",
            spacing_solvable=False,
            resolution_owner="shared",
            monitoring_labs_es=("Glucemia capilar / HbA1c",),
        ),
        CuratedDdi(
            drug_a="berberine",
            drug_b="tacrolimus",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4", "P-gp"),
            title_es="Berberina eleva significativamente los niveles de tacrolimus (riesgo de nefrotoxicidad)",
            patient_title_es="¡Cuidado! La berberina puede acumular demasiado el tacrolimus",
            patient_summary_es=(
                "La berberina frena las enzimas que eliminan el tacrolimus, haciendo que suba peligrosamente en sangre y pueda dañar los riñones."
            ),
            clinical_detail_es="Inhibición de CYP3A4 y P-gp por berberina demostrada en estudios clínicos con incremento marcado de niveles valle de tacrolimus/ciclosporina.",
            red_flag_symptoms_es=("temblor intenso", "presión alta", "dolor de cabeza", "disminución de orina"),
            management_es="Evitar berberina en pacientes trasplantados con tacrolimus; si ya se consumió, medir niveles valle (C0) y función renal.",
            source="Estudios PK clínicos / FDA SPL (Tacrolimus CYP3A4)",
            spacing_solvable=False,
            resolution_owner="prescriber",
            monitoring_labs_es=("Niveles valle de tacrolimus (C0) y creatinina",),
        ),
        # 7. Activated Charcoal / Psyllium / Probiotics / Green Tea Extract absorption interactions
        CuratedDdi(
            drug_a="activated charcoal",
            drug_b="levothyroxine",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("Adsorción gastrointestinal inespecífica",),
            title_es="Carbón activado atrapa la levotiroxina e impide su absorción (separar ≥3 horas)",
            patient_title_es="El carbón activado anula tu levotiroxina si los tomas cerca",
            patient_summary_es=(
                "El carbón activado funciona como una esponja que atrapa los medicamentos en el intestino. Si se toma junto a la levotiroxina, esta no se absorbe."
            ),
            clinical_detail_es="Adsorción física directa en el tracto gastrointestinal reduce drásticamente la biodisponibilidad de fármacos orales.",
            red_flag_symptoms_es=("pérdida de control tiroideo si se repite con frecuencia",),
            management_es="Separar SIEMPRE el carbón activado al menos 3–4 horas de la levotiroxina y de cualquier otro medicamento oral.",
            source="FDA Drug Label / AEMPS SmPC (Carbón activado §4.5)",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="psyllium",
            drug_b="levothyroxine",
            severity="moderate",
            mechanism_type="PK",
            shared_pathways=("Adsorción por fibra soluble en tracto GI",),
            title_es="Psyllium / Fibra soluble reduce la absorción de levotiroxina (separar ≥2–4 horas)",
            patient_title_es="Separa la fibra (Psyllium/Metamucil) de tu pastilla de tiroides",
            patient_summary_es=(
                "La fibra soluble (psyllium) puede retener parte de la levotiroxina en el intestino si se toman al mismo tiempo. Separarlas resuelve el problema."
            ),
            clinical_detail_es="Fibras formadoras de volumen reducen la absorción gastrointestinal de levotiroxina; separar ≥2–4 horas.",
            red_flag_symptoms_es=("alza de TSH en controles si se toman juntos diariamente",),
            management_es="Tomar levotiroxina en ayunas con agua y dejar el psyllium para otro momento del día (≥2–4 horas después).",
            source="FDA Drug Label (Levothyroxine SPL §7) / AEMPS SmPC",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="probiotics",
            drug_b="amoxicillin",
            severity="minor",
            mechanism_type="PD",
            shared_pathways=("Inactivación de bacterias probióticas por antibiótico oral",),
            title_es="Separar probióticos y amoxicilina al menos 2 horas para proteger su efecto",
            patient_title_es="Separa el probiótico 2 horas de la amoxicilina para que funcione mejor",
            patient_summary_es=(
                "Son compatibles y suelen usarse juntos para cuidar la flora intestinal, pero si tragas el antibiótico y el probiótico al mismo minuto, el antibiótico puede inactivar parte del probiótico."
            ),
            clinical_detail_es="Separación temporal ≥2 horas optimiza la viabilidad de cepas bacterianas (Lactobacillus/Bifidobacterium) durante la terapia con betalactámicos.",
            red_flag_symptoms_es=(),
            management_es="Tomar el probiótico al menos 2 horas después (o antes) de la dosis de amoxicilina.",
            source="AEMPS CIMA / Guías WGO Probióticos",
            spacing_solvable=True,
            resolution_owner="pharmacist",
            is_often_intentional=True,
        ),
    ]
