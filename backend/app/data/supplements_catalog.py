"""Curated, clearly differentiated catalog of Supplements, Vitamins, Minerals & Herbal Products (v2.3.0).

Clinically distinct from prescription/OTC medications (`product_category = "supplement"`):
- Explicitly distinguishes `medication` vs `supplement` (`vitamin` | `mineral` | `herbal` | `nutraceutical`)
- Adds 22 high-impact everyday supplements/vitamins/herbals on top of the 15 already in the Cube (37 total)
- Adds 26 high-impact supplement-drug interactions (FDA SPL, AEMPS CIMA, EMA HMPC, FDA Safety Communications, NIH ODS)
- Strictly Clean-Room Commercial (0% restricted NC sources) & 0% PHI.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal
import re
import unicodedata

ProductCategory = Literal["medication", "supplement"]
SupplementSubtype = Literal["vitamin", "mineral", "herbal", "nutraceutical"]


@dataclass(frozen=True)
class DualStatusRegulatoryProfile:
    """Substance that exists BOTH as a registered pharmaceutical medication (Rx/OTC drug) AND as a dietary supplement."""
    inn_en: str
    primary_rx_brand: str
    rx_brands: tuple[str, ...]
    rx_display_es: str
    rx_display_en: str
    rx_display_pt: str
    rx_examples_es: tuple[str, ...]
    supp_examples_es: tuple[str, ...]
    rx_note_es: str
    supp_note_es: str
    rx_note_en: str
    supp_note_en: str
    rx_note_pt: str
    supp_note_pt: str


DUAL_STATUS_REGULATORY_PROFILES: dict[str, DualStatusRegulatoryProfile] = {
    "melatonin": DualStatusRegulatoryProfile(
        inn_en="melatonin",
        primary_rx_brand="Vigisom",
        rx_brands=(
            "vigisom", "circadin", "slenyto", "melatonina lp",
            "melatonina liberacion prolongada", "melatonina 2 mg lp",
            "melatonina 2 mg liberacion prolongada", "melatonin pr",
        ),
        rx_display_es="Melatonina LP (Medicamento · Vigisom / Circadin)",
        rx_display_en="Melatonin PR (Registered Medication · Circadin / Vigisom)",
        rx_display_pt="Melatonina LP (Medicamento · Circadin / Vigisom)",
        rx_examples_es=("Vigisom 2 mg LP", "Circadin 2 mg LP", "Slenyto"),
        supp_examples_es=("Melatonina venta libre", "Aquilea Sueño", "Armonía / gomitas"),
        rx_note_es=(
            "Presentación farmacéutica con registro sanitario (p. ej. Vigisom, Circadin o Slenyto de liberación prolongada), "
            "con control estricto de dosis e indicación clínica. Comparte principio activo e interacciones (CYP1A2, sedantes, alcohol) "
            "con la melatonina suplemento: no duplicar ambas."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: la melatonina existe como suplemento de venta libre (dosis más variable) y también como "
            "medicamento registrado de liberación prolongada (p. ej. Vigisom, Circadin o Slenyto). Confirma en el envase cuál usas y evita sumar ambos."
        ),
        rx_note_en=(
            "Registered pharmaceutical medication (e.g. Vigisom, Circadin, or Slenyto prolonged-release) with regulated dosing and clinical indication. "
            "Shares active ingredient and CYP1A2/sedative interactions with OTC melatonin supplements: do not double up."
        ),
        supp_note_en=(
            "Dual regulatory status: melatonin is sold both as an OTC dietary supplement and as a registered prolonged-release medication "
            "(e.g. Vigisom, Circadin, Slenyto). Check your box and avoid duplicating both."
        ),
        rx_note_pt=(
            "Medicamento registrado de liberação prolongada (ex.: Vigisom, Circadin ou Slenyto) com controle farmacêutico de dose. "
            "Compartilha princípio ativo e interações (CYP1A2, sedativos) com suplementos de melatonina: não duplicar."
        ),
        supp_note_pt=(
            "Duplo status regulatório: a melatonina existe como suplemento e também como medicamento registrado de liberação prolongada "
            "(ex.: Vigisom, Circadin, Slenyto). Verifique a embalagem e evite somar os dois."
        ),
    ),
    "omega 3": DualStatusRegulatoryProfile(
        inn_en="omega 3",
        primary_rx_brand="Omacor",
        rx_brands=("omacor", "lovaza"),
        rx_display_es="Omega-3 farmacéutico (Medicamento · Omacor / Lovaza)",
        rx_display_en="Prescription Omega-3 (Medication · Omacor / Lovaza)",
        rx_display_pt="Ômega-3 farmacêutico (Medicamento · Omacor / Lovaza)",
        rx_examples_es=("Omacor / Lovaza (ésteres etílicos EPA+DHA)",),
        supp_examples_es=("Aceite de pescado OTC", "Cápsulas Omega-3 suplemento"),
        rx_note_es=(
            "Medicamento purificado con registro sanitario (Omacor/Lovaza; para EPA puro ver Icosapento de etilo / Vascepa) "
            "para hipertrigliceridemia; no es intercambiable con suplementos genéricos de aceite de pescado."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: los suplementos de aceite de pescado no equivalen a medicamentos purificados con receta "
            "(Omacor/Lovaza o icosapento de etilo). Ambos pueden sumar ligero riesgo de sangrado con anticoagulantes."
        ),
        rx_note_en="Purified prescription medication (Omacor/Lovaza; see Icosapent ethyl for pure EPA); not interchangeable with OTC fish oil supplements.",
        supp_note_en="Dual regulatory status: OTC fish oil supplements are not equivalent to prescription omega-3 drugs (Omacor/Lovaza).",
        rx_note_pt="Medicamento purificado sob prescrição (Omacor/Lovaza); não é intercambiável com suplementos comuns de óleo de peixe.",
        supp_note_pt="Duplo status regulatório: suplementos de óleo de peixe não equivalem a medicamentos purificados (Omacor/Lovaza).",
    ),
    "cannabidiol": DualStatusRegulatoryProfile(
        inn_en="cannabidiol",
        primary_rx_brand="Epidiolex",
        rx_brands=("epidiolex", "epidyolex", "cannabidiol farmaceutico", "cbd farmaceutico"),
        rx_display_es="Cannabidiol farmacéutico (Medicamento · Epidiolex)",
        rx_display_en="Pharmaceutical Cannabidiol (Medication · Epidiolex)",
        rx_display_pt="Canabidiol farmacêutico (Medicamento · Epidiolex)",
        rx_examples_es=("Epidiolex / Epidyolex solución oral",),
        supp_examples_es=("Aceite de CBD venta libre", "Gotas de cannabidiol"),
        rx_note_es=(
            "Medicamento aprobado (Epidiolex/Epidyolex) con dosis estandarizada para epilepsias refractarias. "
            "Inhibidor potente de CYP2C19/CYP2C9: vigilar clobazam, valproato y transaminasas hepáticas."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: existe como medicamento farmacéutico aprobado (Epidiolex/Epidyolex) y como aceites OTC de potencia variable. "
            "Ambos inhiben CYP2C19/CYP3A4 y pueden interactuar con antiepilépticos o anticoagulantes."
        ),
        rx_note_en="Approved pharmaceutical medication (Epidiolex/Epidyolex). Strong CYP2C19/CYP2C9 inhibitor: monitor clobazam, valproate, and liver enzymes.",
        supp_note_en="Dual regulatory status: exists as FDA/EMA-approved Epidiolex and as unregulated OTC CBD oils; both carry major CYP interactions.",
        rx_note_pt="Medicamento farmacêutico aprovado (Epidiolex/Epidyolex). Inibidor potente de CYP2C19/CYP2C9: vigiar clobazam, valproato e fígado.",
        supp_note_pt="Duplo status regulatório: existe como medicamento aprovado (Epidiolex) e como óleos OTC; ambos têm interações relevantes no fígado.",
    ),
    "vitamin d": DualStatusRegulatoryProfile(
        inn_en="vitamin d",
        primary_rx_brand="Deltius",
        rx_brands=("deltius", "thorens", "raquiferol", "eligen d", "adisterol", "addera d3"),
        rx_display_es="Vitamina D3 terapéutica (Medicamento · Deltius / Thorens)",
        rx_display_en="Therapeutic Vitamin D3 (Medication · High-dose Cholecalciferol)",
        rx_display_pt="Vitamina D3 terapêutica (Medicamento · Addera alta dose / Deltius)",
        rx_examples_es=("Deltius / Thorens (colecalciferol alta dosis)", "Raquiferol / Addera D3"),
        supp_examples_es=("Vitamina D3 400–2000 UI suplemento",),
        rx_note_es=(
            "Presentación farmacéutica de colecalciferol en dosis terapéutica (Deltius, Thorens, Raquiferol): respetar estrictamente la frecuencia "
            "recetada (semanal/quincenal/mensual) para evitar hipercalcemia. Para Hidroferol usar el registro independiente de Calcifediol."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: existe como suplemento diario en dosis bajas y como medicamento de alta potencia con receta "
            "(Deltius, Thorens, Raquiferol). Evitar duplicar dosis semanales/mensuales con multivitamínicos o calcifediol."
        ),
        rx_note_en="Prescription-strength therapeutic cholecalciferol (Deltius/Thorens): strictly follow weekly/monthly dosing to prevent hypercalcemia.",
        supp_note_en="Dual regulatory status: sold both as low-dose daily supplements and high-potency prescription medications (e.g. Deltius/Thorens).",
        rx_note_pt="Apresentação farmacêutica de alta dose (Addera D3, Deltius): respeitar estritamente o intervalo prescrito para evitar hipercalcemia.",
        supp_note_pt="Duplo status regulatório: existe como suplemento diário e como medicamento de alta potência sob receita (Addera D3/Deltius).",
    ),
    "ferrous sulfate": DualStatusRegulatoryProfile(
        inn_en="ferrous sulfate",
        primary_rx_brand="Tardyferon",
        rx_brands=("tardyferon", "ferrogradumet", "fero gradumet", "fer in sol", "maltofer", "fisiofer", "folifer", "kilofer", "ferganic", "confer"),
        rx_display_es="Hierro terapéutico (Medicamento · Tardyferon / Maltofer)",
        rx_display_en="Therapeutic Iron (Medication · Ferrous Sulfate Rx)",
        rx_display_pt="Ferro terapêutico (Medicamento · Sulfato Ferroso / Noripurum)",
        rx_examples_es=("Tardyferon", "Maltofer", "Ferrogradumet", "Fer-In-Sol"),
        supp_examples_es=("Hierro suplemento nutricional", "Multivitamínicos con hierro"),
        rx_note_es=(
            "Medicamento antianémico con dosis terapéutica de hierro elemental (Tardyferon, Maltofer, Ferrogradumet). "
            "Separar ≥2–4 h de levotiroxina, calcio, antiácidos, quinolonas y tetraciclinas."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: disponible como medicamento antianémico (Tardyferon, Maltofer, Fer-In-Sol) y como suplemento nutricional. "
            "Ambos reducen la absorción de levotiroxina y ciertos antibióticos si se toman juntos."
        ),
        rx_note_en="Therapeutic anti-anemic medication (e.g. Tardyferon, Maltofer). Separate ≥2–4 h from levothyroxine, calcium, antacids, and quinolones/tetracyclines.",
        supp_note_en="Dual regulatory status: exists both as therapeutic prescription iron (Tardyferon/Maltofer) and as OTC supplements; both chelate levothyroxine and antibiotics.",
        rx_note_pt="Medicamento antianêmico em dose terapêutica (Tardyferon, Maltofer). Separar ≥2–4 h de levotiroxina, cálcio e antibióticos.",
        supp_note_pt="Duplo status regulatório: existe como medicamento antianêmico e como suplemento; ambos reduzem a absorção de levotiroxina.",
    ),
    "folic acid": DualStatusRegulatoryProfile(
        inn_en="folic acid",
        primary_rx_brand="Acfol",
        rx_brands=("acfol", "zolico", "folisanin", "folacin"),
        rx_display_es="Ácido fólico terapéutico (Medicamento · Acfol 5 mg)",
        rx_display_en="Therapeutic Folic Acid (Medication · High-dose 5 mg)",
        rx_display_pt="Ácido fólico terapêutico (Medicamento · 5 mg)",
        rx_examples_es=("Acfol 5 mg", "Zolico", "Ácido fólico 5 mg"),
        supp_examples_es=("Ácido fólico 400 mcg / folato suplemento",),
        rx_note_es=(
            "Medicamento en dosis terapéutica (p. ej. Acfol 5 mg) para anemia megaloblástica, embarazo de alto riesgo o protección con metotrexato "
            "(en días distintos al metotrexato)."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: disponible como suplemento (400 mcg) y como medicamento en dosis altas (Acfol 5 mg). "
            "No sustituye la vitamina B12 cuando coexiste déficit."
        ),
        rx_note_en="Therapeutic high-dose medication (e.g. Acfol 5 mg) for megaloblastic anemia or methotrexate co-therapy (taken on different days from MTX).",
        supp_note_en="Dual regulatory status: sold as low-dose supplements (400 mcg) and prescription 5 mg medications (Acfol).",
        rx_note_pt="Medicamento em dose terapêutica (ex.: 5 mg) para anemia megaloblástica ou proteção com metotrexato (em dias diferentes).",
        supp_note_pt="Duplo status regulatório: existe como suplemento (400 mcg) e como medicamento em dose alta (5 mg).",
    ),
    "vitamin b12": DualStatusRegulatoryProfile(
        inn_en="vitamin b12",
        primary_rx_brand="Optovite B12",
        rx_brands=("optovite", "optovite b12", "neurobion", "bedoyecta", "hidroxil", "cromatonbic", "hidroxocobalamina"),
        rx_display_es="Vitamina B12 farmacéutica (Medicamento · Optovite / Neurobión)",
        rx_display_en="Pharmaceutical Vitamin B12 (Medication · Cyanocobalamin Rx)",
        rx_display_pt="Vitamina B12 farmacêutica (Medicamento · Citoneurin / Optovite)",
        rx_examples_es=("Optovite B12", "Neurobión", "Bedoyecta", "Hidroxil"),
        supp_examples_es=("Vitamina B12 suplemento oral/sublingual",),
        rx_note_es=(
            "Medicamento en dosis terapéutica (Optovite B12, Neurobión, Bedoyecta) para déficit confirmado, neuropatía o malabsorción "
            "(incluido uso prolongado de metformina o inhibidores de bomba de protones)."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: existe como suplemento nutricional y como medicamento oral/inyectable de dosis alta (Optovite B12, Neurobión, Bedoyecta)."
        ),
        rx_note_en="Therapeutic pharmaceutical B12 (oral high-dose or injectable) for confirmed deficiency, neuropathy, or malabsorption.",
        supp_note_en="Dual regulatory status: available both as dietary supplements and high-dose pharmaceutical medications (Optovite B12, Neurobion).",
        rx_note_pt="Medicamento em dose terapêutica (Optovite B12, Neurobion) para deficiência confirmada ou neuropatia.",
        supp_note_pt="Duplo status regulatório: disponível como suplemento nutricional e como medicamento oral ou injetável.",
    ),
    "potassium chloride": DualStatusRegulatoryProfile(
        inn_en="potassium chloride",
        primary_rx_brand="Slow-K",
        rx_brands=("potasion", "boi k", "slow k", "klor con", "kaon"),
        rx_display_es="Cloruro de potasio (Medicamento · Slow-K / Potasion / Boi-K)",
        rx_display_en="Potassium Chloride (Prescription Medication · Slow-K / Klor-Con)",
        rx_display_pt="Cloreto de potássio (Medicamento · Slow-K / Potasion)",
        rx_examples_es=("Slow-K", "Potasion", "Boi-K", "Klor-Con"),
        supp_examples_es=("Sales o suplementos con potasio OTC",),
        rx_note_es=(
            "Medicamento electrolítico de margen estrecho (Slow-K, Potasion, Boi-K): vigilar potasio sérico y función renal, "
            "especialmente con IECA, ARA-II o espironolactona."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: el cloruro de potasio suele prescribirse como medicamento (Slow-K, Potasion, Boi-K) y también aparece en sales/suplementos. "
            "Evitar exceso con IECA, ARA-II o ahorradores de potasio."
        ),
        rx_note_en="Prescription electrolyte medication (Slow-K, Klor-Con): monitor serum K+ and renal function, especially with ACEi/ARB/spironolactone.",
        supp_note_en="Dual regulatory status: potassium chloride is commonly a prescription drug (Slow-K/Klor-Con) and also found in OTC potassium salts.",
        rx_note_pt="Medicamento eletrolítico sob prescrição (Slow-K): vigiar potássio sérico e função renal com IECA/BRA/espironolactona.",
        supp_note_pt="Duplo status regulatório: existe como medicamento sob receita (Slow-K) e em sais/suplementos OTC.",
    ),
    "calcium carbonate": DualStatusRegulatoryProfile(
        inn_en="calcium carbonate",
        primary_rx_brand="Mastical",
        rx_brands=("mastical", "natecal", "caltrate", "calsup", "calcimax", "os cal"),
        rx_display_es="Calcio farmacéutico (Medicamento · Mastical / Natecal / Caltrate)",
        rx_display_en="Pharmaceutical Calcium (Medication · Caltrate / Os-Cal)",
        rx_display_pt="Cálcio farmacêutico (Medicamento · Caltrate / Os-Cal)",
        rx_examples_es=("Mastical", "Natecal", "Caltrate", "Os-Cal"),
        supp_examples_es=("Carbonato/citrato de calcio suplemento",),
        rx_note_es=(
            "Medicamento suplementador óseo/antiácido con dosis estandarizada de calcio elemental. "
            "Separar ≥2–4 h de levotiroxina, bisfosfonatos, dolutegravir/bictegravir y antibióticos."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: comercializado como medicamento (Mastical, Natecal, Caltrate) y como suplemento nutricional. "
            "Ambos quelan y reducen la absorción de levotiroxina, hierro y ciertos antibióticos/VIH."
        ),
        rx_note_en="Standardized pharmaceutical calcium medication. Separate ≥2–4 h from levothyroxine, bisphosphonates, INSTIs, and antibiotics.",
        supp_note_en="Dual regulatory status: available both as pharmaceutical calcium medications and dietary supplements; both chelate levothyroxine and antibiotics.",
        rx_note_pt="Medicamento com dose padronizada de cálcio elementar. Separar ≥2–4 h de levotiroxina, bisfosfonatos e antibióticos.",
        supp_note_pt="Duplo status regulatório: vendido como medicamento (Caltrate) e como suplemento; ambos reduzem absorção de levotiroxina.",
    ),
    "vitamin k": DualStatusRegulatoryProfile(
        inn_en="vitamin k",
        primary_rx_brand="Konakion",
        rx_brands=("konakion", "fitomenadiona", "mephyton"),
        rx_display_es="Fitomenadiona / Vitamina K1 (Medicamento · Konakion)",
        rx_display_en="Phytomenadione / Vitamin K1 (Medication · Konakion / Mephyton)",
        rx_display_pt="Fitomenadiona / Vitamina K1 (Medicamento · Kanakion / Konakion)",
        rx_examples_es=("Konakion (fitomenadiona)",),
        supp_examples_es=("Vitamina K2 / menaquinona suplemento",),
        rx_note_es=(
            "Medicamento clínico (Konakion / fitomenadiona) utilizado bajo supervisión médica para reversión de cumarínicos o trastornos de coagulación."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: existe como medicamento clínico (Konakion, vitamina K1) y como suplemento (vitamina K2). "
            "Ambos antagonizan directamente warfarina y acenocumarol."
        ),
        rx_note_en="Clinical medication (Konakion / phytonadione) used under medical supervision for warfarin reversal or coagulopathy.",
        supp_note_en="Dual regulatory status: clinical medication (Konakion K1) vs. OTC supplement (vitamin K2); both antagonize warfarin.",
        rx_note_pt="Medicamento clínico (Konakion / fitomenadiona) sob supervisão médica. Antagoniza diretamente varfarina.",
        supp_note_pt="Duplo status regulatório: medicamento clínico (Konakion K1) vs. suplemento (vitamina K2); ambos antagonizam varfarina.",
    ),
    "ginkgo biloba": DualStatusRegulatoryProfile(
        inn_en="ginkgo biloba",
        primary_rx_brand="Tebokan",
        rx_brands=("tebokan", "tanakan", "rokan", "egb 761", "egb761"),
        rx_display_es="Ginkgo biloba EGb 761 (Medicamento fitoterápico · Tebokan / Tanakan)",
        rx_display_en="Standardized Ginkgo EGb 761 (Registered Herbal Medicine · Tebokan)",
        rx_display_pt="Ginkgo biloba EGb 761 (Medicamento fitoterápico · Tebokan / Tanakan)",
        rx_examples_es=("Tebokan", "Tanakan", "Extracto EGb 761"),
        supp_examples_es=("Ginkgo biloba cápsulas/infusión suplemento",),
        rx_note_es=(
            "Medicamento fitoterápico estandarizado (extracto EGb 761: Tebokan/Tanakan) registrado en varios países de Europa y LATAM. "
            "Mantiene precaución de sangrado con anticoagulantes o antiagregantes."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: existe como medicamento fitoterápico estandarizado (Tebokan/Tanakan EGb 761) y como suplemento herbolario. "
            "Ambos requieren precaución junto a warfarina, ACOD o aspirina."
        ),
        rx_note_en="Standardized registered herbal medicine (EGb 761: Tebokan/Tanakan) in several countries; still requires bleeding caution with anticoagulants.",
        supp_note_en="Dual regulatory status: standardized registered herbal drug (Tebokan/Tanakan) vs. OTC herbal supplement.",
        rx_note_pt="Medicamento fitoterápico padronizado (EGb 761: Tebokan/Tanakan); manter cautela de sangramento com anticoagulantes.",
        supp_note_pt="Duplo status regulatório: medicamento fitoterápico padronizado (Tebokan) vs. suplemento herbal.",
    ),
    "glucosamine": DualStatusRegulatoryProfile(
        inn_en="glucosamine",
        primary_rx_brand="Xicil",
        rx_brands=("xicil", "dona", "viatril", "viatril s", "hespercorbin"),
        rx_display_es="Glucosamina farmacéutica (Medicamento · Xicil / Dona)",
        rx_display_en="Pharmaceutical Glucosamine (Medication · Dona / Xicil)",
        rx_display_pt="Glicosamina farmacêutica (Medicamento · Dona / Artrolive)",
        rx_examples_es=("Xicil", "Dona", "Viatril-S"),
        supp_examples_es=("Glucosamina / condroitina suplemento",),
        rx_note_es=(
            "Medicamento sintomático de acción lenta registrado en varios países (Xicil, Dona, Viatril-S). Vigilar INR si se combina con warfarina o acenocumarol."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: comercializada como medicamento registrado en varios países (Xicil, Dona) y como suplemento articular OTC. "
            "En ambos casos, vigilar INR junto a warfarina o acenocumarol."
        ),
        rx_note_en="Registered pharmaceutical glucosamine sulfate (Xicil/Dona) in several countries; monitor INR if co-administered with warfarin.",
        supp_note_en="Dual regulatory status: registered pharmaceutical drug (Xicil/Dona) in some jurisdictions vs. OTC joint supplement.",
        rx_note_pt="Medicamento registrado em vários países (Xicil/Dona); monitorar INR se associado a varfarina.",
        supp_note_pt="Duplo status regulatório: medicamento registrado (Xicil/Dona) vs. suplemento articular OTC.",
    ),
    "st johns wort": DualStatusRegulatoryProfile(
        inn_en="st johns wort",
        primary_rx_brand="Laif 900",
        rx_brands=("laif 900", "jarsin", "neuroplant"),
        rx_display_es="Hipérico estandarizado (Medicamento fitoterápico · Laif 900 / Jarsin)",
        rx_display_en="Standardized St. John's Wort (Herbal Medicine · Laif 900 / Jarsin)",
        rx_display_pt="Hipérico padronizado (Medicamento fitoterápico · Laif 900 / Jarsin)",
        rx_examples_es=("Laif 900", "Jarsin", "Neuroplant"),
        supp_examples_es=("Hierba de San Juan suplemento / infusión",),
        rx_note_es=(
            "Medicamento fitoterápico estandarizado registrado en varios países europeos. Inductor EXTREMO de CYP3A4 y P-gp: "
            "anula anticonceptivos, anticoagulantes, tratamientos VIH y trasplante."
        ),
        supp_note_es=(
            "Doble estatus regulatorio: existe como medicamento fitoterápico estandarizado (Laif 900, Jarsin) y como suplemento/infusión. "
            "En ambos formatos es un inductor EXTREMO de CYP3A4/P-gp con riesgo de interacciones graves."
        ),
        rx_note_en="Standardized registered herbal medicine (Laif 900/Jarsin). EXTREME CYP3A4/P-gp inducer that can abolish contraceptives, DOACs, HIV, and transplant drugs.",
        supp_note_en="Dual regulatory status: standardized registered herbal medicine (Laif 900/Jarsin) vs. OTC herbal supplement; extreme CYP3A4/P-gp inducer in both forms.",
        rx_note_pt="Medicamento fitoterápico padronizado (Laif 900/Jarsin). Indutor EXTREMO de CYP3A4/P-gp com risco de anular anticoncepcionais, anticoagulantes e HIV.",
        supp_note_pt="Duplo status regulatório: medicamento fitoterápico padronizado vs. suplemento; indutor EXTREMO de CYP3A4/P-gp em ambos.",
    ),
}

DUAL_STATUS_RX_EXTRA_ALIASES_BY_INN: dict[str, tuple[str, ...]] = {
    inn: prof.rx_brands for inn, prof in DUAL_STATUS_REGULATORY_PROFILES.items()
}


def _norm_reg_token(text: str) -> str:
    nfd = unicodedata.normalize("NFD", (text or "").strip().lower())
    stripped = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    cleaned = re.sub(r"[-–—.,/()·]+", " ", stripped)
    return " ".join(cleaned.split())


def get_dual_status_profile(inn_en: str) -> DualStatusRegulatoryProfile | None:
    return DUAL_STATUS_REGULATORY_PROFILES.get((inn_en or "").strip().lower())


def is_rx_medication_input(
    inn_en: str,
    raw_query: str = "",
    matched_alias: str | None = None,
) -> bool:
    """Return True when a dual-status substance was queried/entered via a registered pharmaceutical brand or Rx formulation."""
    prof = get_dual_status_profile(inn_en)
    if prof is None:
        return False
    candidates = [_norm_reg_token(raw_query), _norm_reg_token(matched_alias or "")]
    rx_norms = [_norm_reg_token(b) for b in prof.rx_brands]
    for cand in candidates:
        if not cand:
            continue
        for rb in rx_norms:
            if not rb:
                continue
            if " " in rb:
                # Multi-word Rx formulation (e.g. "melatonina lp", "slow k", "laif 900") requires full phrase match
                if cand == rb or rb in cand:
                    return True
            else:
                # Single-word distinctive pharma brand (e.g. "vigisom", "circadin", "vascepa", "epidiolex")
                if cand == rb or cand.startswith(rb + " ") or rb in cand.split() or (len(cand) >= 4 and rb.startswith(cand)):
                    return True
        if any(marker in cand for marker in ("medicamento", "liberacion prolongada", "receta", "farmaceutico", "terapeutico")):
            return True
    return False


def resolve_effective_product_category(
    inn_en: str,
    raw_query: str = "",
    matched_alias: str | None = None,
    lang: str = "es",
) -> tuple[ProductCategory, SupplementSubtype | None, bool, str | None, str | None]:
    """Resolve (category, subtype, is_dual_status, regulatory_note, rx_display_override) honoring registered pharma brands like Vigisom vs OTC Melatonin."""
    prof = get_dual_status_profile(inn_en)
    if prof is None:
        return get_product_category(inn_en), get_supplement_subtype(inn_en), False, None, None

    if is_rx_medication_input(inn_en, raw_query, matched_alias):
        note = {"es": prof.rx_note_es, "en": prof.rx_note_en, "pt": prof.rx_note_pt}.get(lang, prof.rx_note_es)
        disp = {"es": prof.rx_display_es, "en": prof.rx_display_en, "pt": prof.rx_display_pt}.get(lang, prof.rx_display_es)
        return "medication", None, True, note, disp

    note = {"es": prof.supp_note_es, "en": prof.supp_note_en, "pt": prof.supp_note_pt}.get(lang, prof.supp_note_es)
    return "supplement", get_supplement_subtype(inn_en), True, note, None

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
    "vitamin a": "vitamin",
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
    "creatine": "nutraceutical",
    "pre workout": "nutraceutical",
    "whey protein": "nutraceutical",
}


def _sync_wave_supplements() -> None:
    """Auto-register declarative wave supplements (Wave 8+ / Wave 9F+) so /analyze & UI strictly separate supplements from medications."""
    from app.data.wave_registry import load_registered_waves

    for wave in load_registered_waves():
        for d in wave.drugs:
            if d.product_category == "supplement":
                key = d.inn_en.strip().lower()
                sub = d.supplement_subtype if d.supplement_subtype in ("vitamin", "mineral", "herbal", "nutraceutical") else "nutraceutical"
                SUPPLEMENT_SUBTYPE_BY_INN.setdefault(key, sub)  # type: ignore[arg-type]


_sync_wave_supplements()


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
    "vitamin a": "Vitamin A / Retinol (Supplement)",
    "creatine": "Creatine Monohydrate (Sports Supplement)",
    "pre workout": "Pre-Workout Stimulant Blend (High Caffeine · Supplement)",
    "whey protein": "Whey / Mineral-Fortified Protein Shake (Supplement)",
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
    "vitamin a": "Vitamina A / Retinol (Suplemento)",
    "creatine": "Creatina Monoidratada (Suplemento esportivo)",
    "pre workout": "Pré-treino Estimulante (Alta Cafeína · Suplemento)",
    "whey protein": "Proteína Whey / Shake Proteico (Suplemento)",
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
            rxcui=None,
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
            rxcui="4845",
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
            inn_es="Arándano rojo concentrado (Suplemento)",
            rxcui="261261",
            atc_code="G04BX",
            therapeutic_class_es="Suplemento fitoterápico urinario",
            aliases=("arandano rojo", "arándano rojo", "cranberry", "oxicoco", "cistitus", "urocran", "cysticlean", "cranberry capsulas"),
            red_flag_symptoms_es=("moretones o elevación de INR si se consumen grandes dosis de extracto concentrado junto a warfarina/Sintrom",),
            common_effects_es=("bien tolerado; exceso de dosis puede favorecer cálculos renales de oxalato",),
            practical_tips_es=("Si tomas warfarina o Sintrom, evita megadosis de jugo/extracto de arándano rojo o realiza control adicional de INR.",),
        ),
        DrugEntry(
            inn_en="creatine",
            inn_es="Creatina monohidrato (Suplemento deportivo)",
            rxcui="2904",
            atc_code="A16AA",
            therapeutic_class_es="Suplemento deportivo ergogénico (no es fármaco)",
            aliases=("creatina", "creatine", "creatina monohidrato", "creatine monohydrate", "creapure", "creatina gym"),
            red_flag_symptoms_es=("si te haces un examen de creatinina en sangre, avisa SIEMPRE que tomas creatina: puede elevar falsamente la creatinina sin indicar daño renal real",),
            common_effects_es=("ligera retención de agua intracelular (+0.5–1.5 kg) o molestia digestiva leve si se toma sin suficiente agua",),
            practical_tips_es=("Hidratarte bien durante el entrenamiento; avisar al laboratorio o médico antes de interpretar TFGe/creatinina (valorar cistatina C si hay duda). Precaución si existe enfermedad renal previa.",),
        ),
        DrugEntry(
            inn_en="pre workout",
            inn_es="Pre-entreno estimulante (Alta cafeína · Suplemento)",
            rxcui=None,
            atc_code="N06BC",
            therapeutic_class_es="Suplemento deportivo estimulante (cafeína 150–400 mg / sinefrina)",
            aliases=("pre entreno", "pre-entreno", "preentreno", "pre workout", "pre-workout", "preworkout", "c4 preworkout", "quemador de grasa", "termogenico", "termogénico"),
            red_flag_symptoms_es=("palpitaciones rápidas, dolor de pecho, temblor intenso, ansiedad aguda o subida brusca de presión arterial (especialmente con fármacos para TDAH o antigripales)",),
            common_effects_es=("taquicardia, nerviosismo, hormigueo transitorio por beta-alanina e insomnio si se toma tarde",),
            practical_tips_es=("Revisa los mg exactos de cafeína por scoop (muchos equivalen a 3–4 cafés) y evita mezclarlo con estimulantes de TDAH (metilfenidato/lisdexanfetamina) o descongestionantes.",),
        ),
        DrugEntry(
            inn_en="whey protein",
            inn_es="Proteína Whey / Batido proteico (Suplemento)",
            rxcui="2200011",
            atc_code="V06DB",
            therapeutic_class_es="Suplemento nutricional proteico (suele aportar calcio y minerales)",
            aliases=("whey", "whey protein", "proteina whey", "proteína whey", "proteina en polvo", "proteína en polvo", "batido de proteina", "batido proteico", "isolatada", "caseina", "caseína"),
            red_flag_symptoms_es=("reacción alérgica en alergia a proteína de leche de vaca",),
            common_effects_es=("bien tolerada; puede causar gases o hinchazón si hay intolerancia a lactosa (elegir versión aislada/vegetal)",),
            practical_tips_es=("Muchos batidos Whey contienen calcio/magnesio/hierro añadidos: sepáralos ≥2–4 horas de levotiroxina, doxiciclina o ciprofloxacino para no frenar su absorción.",),
        ),
        DrugEntry(
            inn_en="vitamin a",
            inn_es="Vitamina A / Retinol (Suplemento)",
            rxcui="11246",
            atc_code="A11CA01",
            therapeutic_class_es="Suplemento vitamínico liposoluble (retinoide)",
            aliases=("vitamina a", "vitamin a", "retinol", "retinol oral", "palmitato de retinol", "aceite de higado de bacalao", "cod liver oil"),
            red_flag_symptoms_es=("dolor de cabeza intenso con visión borrosa (hipertensión intracraneal), piel muy seca o toxicidad hepática si se suma a isotretinoína; riesgo teratogénico en embarazo en dosis altas",),
            common_effects_es=("acumulación hepática y ósea con megadosis prolongadas",),
            practical_tips_es=("EVITAR por completo suplementos con vitamina A / retinol (incluidos multivitamínicos con vitamina A) mientras tomas isotretinoína para el acné o durante el embarazo.",),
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
        # 8. Youth / Gym / Acne Supplement-Drug Interactions (v2.6.0 Radar Joven)
        CuratedDdi(
            drug_a="vitamin a",
            drug_b="isotretinoin",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Toxicidad aditiva por retinoides (hipervitaminosis A / hepatotoxicidad / pseudotumor cerebral)",),
            title_es="Vitamina A / Retinol + Isotretinoína: riesgo grave de toxicidad aditiva por retinoides",
            patient_title_es="Evita suplementos con Vitamina A mientras tomas isotretinoína",
            patient_summary_es=(
                "La isotretinoína ya es un derivado potente de la vitamina A. Sumar suplementos con vitamina A o retinol "
                "(incluidos muchos multivitamínicos) multiplica la toxicidad en piel, hígado y presión craneal."
            ),
            clinical_detail_es="Contraindicación clásica en ficha técnica FDA/AEMPS: hipervitaminosis A aditiva con riesgo de hepatotoxicidad, cefalea intensa/hipertensión intracraneal y sequedad severa.",
            red_flag_symptoms_es=("dolor de cabeza persistente que empeora al acostarse", "visión doble o borrosa", "náuseas o color amarillento en ojos"),
            management_es="Suspender cualquier suplemento o multivitamínico que contenga vitamina A / retinol durante todo el tratamiento con isotretinoína.",
            alternative_discussion_es="Si buscas apoyo nutricional en tratamiento de acné, consultar con dermatología un suplemento sin vitamina A añadida.",
            source="FDA Drug Label (Isotretinoin SPL §7) / AEMPS CIMA (§4.5)",
            spacing_solvable=False,
            resolution_owner="prescriber",
            monitoring_labs_es=("Perfil hepático (ALT/AST) y lípidos según seguimiento de isotretinoína",),
        ),
        CuratedDdi(
            drug_a="pre workout",
            drug_b="methylphenidate",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Estimulación simpaticomimética aditiva (SNC y cardiovascular)",),
            title_es="Pre-entreno estimulante + Metilfenidato: suma riesgo de taquicardia, ansiedad y pico de presión",
            patient_title_es="Mezclar pre-entreno con metilfenidato sobrecarga tu corazón y sistema nervioso",
            patient_summary_es=(
                "Tanto el metilfenidato como los pre-entrenos con alta cafeína/sinefrina activan el sistema simpático. "
                "Juntarlos antes de entrenar puede disparar palpitaciones, mareo, temblor, ansiedad o insomnio."
            ),
            clinical_detail_es="Efecto simpaticomimético aditivo (frecuencia cardíaca, presión arterial, agitación y reducción del umbral de arritmias/ansiedad).",
            red_flag_symptoms_es=("palpitaciones aceleradas o irregulares", "dolor u opresión en el pecho", "mareo al entrenar", "ansiedad intensa o temblor"),
            management_es="Evitar pre-entrenos con cafeína/estimulantes mientras estás bajo efecto de metilfenidato; preferir fórmulas sin estimulantes (stim-free) o hidratación con electrolitos.",
            alternative_discussion_es="Para entrenar con TDAH tratado: valorar pre-entreno sin cafeína ni sinefrina (stim-free) o ajustar la hora del entrenamiento junto a tu médico.",
            source="FDA Drug Label (Methylphenidate SPL) / AEMPS CIMA / NIH ODS",
            spacing_solvable=False,
            resolution_owner="shared",
        ),
        CuratedDdi(
            drug_a="pre workout",
            drug_b="lisdexamfetamine",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Estimulación simpaticomimética aditiva (SNC y cardiovascular)",),
            title_es="Pre-entreno estimulante + Lisdexanfetamina: alto riesgo de palpitaciones, hipertensión y ansiedad",
            patient_title_es="Evita pre-entrenos con cafeína mientras tomas lisdexanfetamina",
            patient_summary_es=(
                "La lisdexanfetamina tiene acción prolongada durante gran parte del día; sumarle un pre-entreno cargado de "
                "cafeína o termogénicos puede provocar taquicardia intensa, nerviosismo, dolor de cabeza o insomnio."
            ),
            clinical_detail_es="Sinergia simpaticomimética entre anfetamina de acción prolongada y metilxantinas/aminas simpaticomiméticas en suplementos deportivos.",
            red_flag_symptoms_es=("latidos muy rápidos o fuertes", "dolor de pecho", "sudoración fría o agitación marcada"),
            management_es="Evitar suplementos pre-entreno estimulantes o quemadores de grasa; optar por entrenamiento con buena hidratación o fórmulas sin estimulantes.",
            alternative_discussion_es="Valorar electrolitos o suplementación sin estimulantes (stim-free) y controlar pulso/presión en tu próximo control.",
            source="FDA Drug Label (Lisdexamfetamine SPL) / AEMPS CIMA / NIH ODS",
            spacing_solvable=False,
            resolution_owner="shared",
        ),
        CuratedDdi(
            drug_a="pre workout",
            drug_b="atomoxetine",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Activación noradrenérgica y cardiovascular aditiva",),
            title_es="Pre-entreno estimulante + Atomoxetina: puede elevar pulso, presión arterial e inquietud",
            patient_title_es="El pre-entreno con mucha cafeína puede potenciar pulso rápido e inquietud con atomoxetina",
            patient_summary_es=(
                "La atomoxetina aumenta la noradrenalina; añadir dosis altas de cafeína o estimulantes de gimnasio puede "
                "causar palpitaciones, sudoración excesiva, subida de presión o dificultad para dormir."
            ),
            clinical_detail_es="Potenciación hemodinámica (FC/PA) y del SNC entre inhibidor de recaptación de noradrenalina y estimulantes deportivos.",
            red_flag_symptoms_es=("palpitaciones persistentes", "mareo o dolor de cabeza intenso"),
            management_es="Limitar o evitar pre-entrenos estimulantes y preferir hidratación/fórmulas sin cafeína.",
            source="FDA Drug Label (Atomoxetine SPL) / NIH ODS",
            spacing_solvable=False,
            resolution_owner="shared",
        ),
        CuratedDdi(
            drug_a="whey protein",
            drug_b="doxycycline",
            severity="moderate",
            mechanism_type="PK",
            shared_pathways=("Quelación gastrointestinal por calcio/minerales en batidos proteicos",),
            title_es="Proteína Whey / lácteo + Doxiciclina: puede reducir la absorción del antibiótico (separar ≥2 h)",
            patient_title_es="Separa tu batido de proteína Whey al menos 2 horas de la doxiciclina",
            patient_summary_es=(
                "La proteína Whey deriva del suero de leche y suele contener calcio y minerales que se unen a la doxiciclina "
                "en el estómago, haciendo que se absorba menos. Separarlos 2 horas resuelve el problema."
            ),
            clinical_detail_es="Los cationes divalentes (Ca2+, Mg2+, Fe2+) presentes en suero lácteo/batidos fortificados quelan tetraciclinas y reducen su biodisponibilidad oral.",
            red_flag_symptoms_es=("menor respuesta clínica en acné o infección si se toman siempre juntos",),
            management_es="Tomar doxiciclina con un vaso lleno de agua (sin acostarse por 30 min) y separar el batido Whey/lácteos al menos 2 horas.",
            source="FDA Drug Label (Doxycycline SPL §7) / AEMPS CIMA",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="whey protein",
            drug_b="levothyroxine",
            severity="moderate",
            mechanism_type="PK",
            shared_pathways=("Reducción de absorción tiroidea por calcio/proteínas lácteas",),
            title_es="Batido Whey + Levotiroxina: puede frenar la absorción de tu hormona tiroidea (separar ≥2–4 h)",
            patient_title_es="No tomes tu batido Whey junto a la levotiroxina (sepáralos 2–4 horas)",
            patient_summary_es=(
                "Los batidos proteicos suelen aportar calcio, hierro y fibra que reducen la absorción de la levotiroxina. "
                "Tomar la levotiroxina sola con agua al despertar y dejar el batido para más tarde mantiene tu tiroides estable."
            ),
            clinical_detail_es="El calcio y cationes añadidos en fórmulas proteicas disminuyen la absorción intestinal de levotiroxina sódica.",
            red_flag_symptoms_es=("alza de TSH en controles si se mezclan diariamente",),
            management_es="Tomar levotiroxina en ayunas solo con agua (30–60 min antes del desayuno) y separar el batido Whey ≥2–4 horas si contiene calcio/hierro.",
            source="FDA Drug Label (Levothyroxine SPL §7) / AEMPS CIMA",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="whey protein",
            drug_b="ciprofloxacin",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("Quelación gastrointestinal por calcio/minerales (pérdida de eficacia antibiótica)",),
            title_es="Batido Whey / lácteo + Ciprofloxacino: puede reducir fuertemente el efecto del antibiótico",
            patient_title_es="Separa tu batido de proteína del ciprofloxacino (mínimo 2 h antes o 4–6 h después)",
            patient_summary_es=(
                "El calcio y los minerales de los batidos lácteos/Whey atrapan el ciprofloxacino en el intestino y pueden hacer que la infección no se cure bien."
            ),
            clinical_detail_es="Quelación marcada de fluoroquinolonas por calcio/magnesio/zinc en bebidas lácteas o fortificadas (↓AUC hasta 30–50%).",
            red_flag_symptoms_es=("fiebre o síntomas infecciosos que no mejoran tras 48–72 h",),
            management_es="Tomar ciprofloxacino al menos 2 horas antes o 4–6 horas después de batidos Whey, leche o minerales.",
            source="FDA Drug Label (Ciprofloxacin SPL §7) / AEMPS CIMA",
            spacing_solvable=True,
            resolution_owner="pharmacist",
        ),
    ]
