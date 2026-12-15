"""Modular Pack v2.6.0 (Ola 1): Youth Radar (ADHD/Acne/Gym/OTC/Vaping/Energy Drinks) & Pediatric Liquid Trap Shield.

STRICT GOVERNANCE:
- 100% Clean-Room Commercial (FDA SPL, AEMPS CIMA, NIH ODS, ISMP/AAP pediatric safety standards).
- 0% PHI & 100% No-SaMD (NEVER computes mg/kg pediatric doses; strictly label verification & education).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


EXTRA_EXPOSURE_LABELS_V260: dict[str, str] = {
    "energy_drinks_caffeine": "Bebidas energéticas / pre-entreno / alta cafeína",
    "vaping_nicotine": "Vapeo / nicotina sin humo (cigarrillo electrónico)",
}

# (exposure, inn_en) -> (severity, title_es, patient_summary_es, clinical_detail_es, practical_advice_es)
EXTRA_EXPOSURE_RULES_V260: dict[tuple[str, str], tuple[str, str, str, str, str]] = {
    # --- Energy drinks / high caffeine ---
    ("energy_drinks_caffeine", "methylphenidate"): (
        "major",
        "Bebidas energéticas / alta cafeína + Metilfenidato: sobrecarga cardiovascular y nerviosa",
        "Combinar metilfenidato con energizantes (Monster, Red Bull, pre-entrenos o varios cafés) suma estimulación sobre tu corazón y sistema nervioso, favoreciendo palpitaciones, ansiedad, temblor e insomnio.",
        "Efecto simpaticomimético aditivo (frecuencia cardíaca, presión arterial, agitación y empeoramiento del rebote vespertino).",
        "Evita bebidas energéticas y pre-entrenos mientras actúe el metilfenidato; prioriza agua/electrolitos y revisa si necesitas ajustar horarios en consulta.",
    ),
    ("energy_drinks_caffeine", "lisdexamfetamine"): (
        "major",
        "Bebidas energéticas / alta cafeína + Lisdexanfetamina: alto riesgo de taquicardia e insomnio",
        "La lisdexanfetamina actúa durante muchas horas; sumarle bebidas energéticas o alta cafeína multiplica palpitaciones, nerviosismo, dolor de cabeza y dificultad para dormir.",
        "Sinergia simpaticomimética prolongada entre anfetamina de liberación sostenida y metilxantinas/taurina/estimulantes.",
        "Evita energizantes y reduce cafeína mientras tomas lisdexanfetamina; si notas cansancio en tarde/exámenes, coméntalo con tu médico antes de compensar con cafeína.",
    ),
    ("energy_drinks_caffeine", "atomoxetine"): (
        "moderate",
        "Alta cafeína / energizantes + Atomoxetina: puede subir pulso, presión arterial e inquietud",
        "La atomoxetina eleva la noradrenalina; añadir bebidas energéticas puede producir latidos rápidos, sudoración, irritabilidad o sueño inquieto.",
        "Potenciación hemodinámica (FC/PA) y del SNC por inhibición NET + antagonismo adenosínico.",
        "Modera la cafeína y evita bebidas energéticas concentradas o pre-entrenos.",
    ),
    ("energy_drinks_caffeine", "bupropion"): (
        "moderate",
        "Alta cafeína / energizantes + Bupropión: mayor riesgo de ansiedad, temblor e insomnio",
        "Tanto el bupropión como los energizantes activan el sistema nervioso y pueden reducir el descanso o intensificar ansiedad y palpitaciones.",
        "Estimulación aditiva del SNC (dopamina/noradrenalina) y menor calidad de sueño (factor que además reduce el umbral convulsivo en dosis altas).",
        "Evita bebidas energéticas y mantén un consumo bajo y temprano de cafeína.",
    ),
    ("energy_drinks_caffeine", "sertraline"): (
        "minor",
        "Alta cafeína / energizantes + Sertralina: puede empeorar inquietud, temblor o insomnio",
        "Durante semanas de exámenes o estrés, sumar energizantes a un ISRS suele aumentar nerviosismo, palpitaciones y malestar digestivo.",
        "Sin interacción PK mayor, pero potenciación sintomática de ansiedad, acatisia leve e insomnio.",
        "Limita energizantes y evita cafeína después del mediodía para proteger el sueño.",
    ),
    ("energy_drinks_caffeine", "escitalopram"): (
        "minor",
        "Alta cafeína / energizantes + Escitalopram: puede intensificar nerviosismo e insomnio",
        "Los energizantes y dosis altas de cafeína pueden aumentar palpitaciones, temblor e insomnio cuando tomas escitalopram.",
        "Efecto sintomático aditivo sobre ansiedad y arquitectura del sueño.",
        "Reduce energizantes y prioriza hidratación y horarios regulares de descanso.",
    ),
    ("energy_drinks_caffeine", "fluoxetine"): (
        "minor",
        "Alta cafeína / energizantes + Fluoxetina: más inquietud y dificultad para dormir",
        "La fluoxetina ya puede ser activadora; combinarla con energizantes suele disparar nerviosismo, temblor o insomnio.",
        "Efecto activador aditivo sobre el SNC.",
        "Evita bebidas energéticas y limita el café a la mañana.",
    ),
    ("energy_drinks_caffeine", "duloxetine"): (
        "moderate",
        "Alta cafeína + Duloxetina: puede subir presión arterial y nerviosismo",
        "La duloxetina inhibe parcialmente la eliminación de cafeína (CYP1A2) y suma efecto noradrenérgico, por lo que los energizantes se sienten mucho más intensos.",
        "Inhibición moderada de CYP1A2 + efecto aditivo noradrenérgico sobre PA/FC y ansiedad.",
        "Evita bebidas energéticas y reduce el consumo de café si notas palpitaciones o temblor.",
    ),
    # --- Vaping / smokeless nicotine (scientifically distinct from combustible smoke CYP1A2 induction!) ---
    ("vaping_nicotine", "oral contraceptive"): (
        "moderate",
        "Vapeo / nicotina + Anticonceptivo oral combinado: riesgo vascular aditivo (en especial ≥35 años o migraña)",
        "La nicotina del vapeo contrae los vasos sanguíneos y, junto a los estrógenos de la píldora combinada, puede sumar riesgo cardiovascular y trombótico (aunque no produce el alquitrán del cigarrillo combustible).",
        "Efecto vasoconstrictor y protrombótico aditivo de nicotina + etinilestradiol (criterios de elegibilidad OMS MEC; mayor riesgo con edad ≥35 años, hipertensión o migraña).",
        "Comenta el vapeo con tu profesional de salud (sin juicios) para evaluar si conviene un método sin estrógenos o un plan para reducir nicotina.",
    ),
    ("vaping_nicotine", "methylphenidate"): (
        "moderate",
        "Vapeo / nicotina + Metilfenidato: suma estimulación sobre pulso y presión arterial",
        "La nicotina del vapeo y el metilfenidato estimulan el sistema cardiovascular al mismo tiempo, favoreciendo palpitaciones, tensión alta pasajera e inquietud.",
        "Activación simpática aditiva (FC/PA); a diferencia del tabaco combustible, el vapeo NO induce CYP1A2, pero conserva intacto el efecto cardiovascular de la nicotina.",
        "Vigila palpitaciones o mareos y evita concentraciones altas de sales de nicotina junto a la toma del estimulante.",
    ),
    ("vaping_nicotine", "lisdexamfetamine"): (
        "moderate",
        "Vapeo / nicotina + Lisdexanfetamina: carga cardiovascular y nerviosa aditiva",
        "Juntar nicotina de vapeo con lisdexanfetamina puede acentuar latidos rápidos, sequedad bucal, irritabilidad y picos de presión arterial.",
        "Estimulación simpaticomimética aditiva por nicotina + anfetamina.",
        "Coméntalo en tu control de presión/pulso y evita sumar además bebidas energéticas.",
    ),
    ("vaping_nicotine", "clozapine"): (
        "moderate",
        "Vapeo vs. tabaco combustible con Clozapina: el vapeo NO induce CYP1A2 (vigilar si dejaste de fumar)",
        "Dato clave: lo que aceleraba la eliminación de clozapina era el humo del cigarrillo tradicional, NO la nicotina del vapeo. Si cambiaste de cigarrillos a vapeo recientemente, los niveles de clozapina pueden subir mucho.",
        "Los hidrocarburos aromáticos policíclicos (HAP) del humo combustible inducen CYP1A2; la nicotina sin combustión (vapeo/parches) NO mantiene la inducción → riesgo de toxicidad al cambiar de tabaco a vapeo.",
        "Avisa SIEMPRE a tu psiquiatra si dejaste el cigarrillo tradicional para pasar a vapeo para ajustar dosis y medir niveles si procede.",
    ),
    # --- Youth harm-reduction alcohol rules for ADHD & Isotretinoin ---
    ("alcohol", "methylphenidate"): (
        "major",
        "Alcohol + Metilfenidato (en especial liberación prolongada): riesgo de descarga rápida y falsa sensación de sobriedad",
        "El metilfenidato enmascara la sensación de embriaguez (llevando a beber más sin notarlo) y el alcohol puede alterar la cubierta de cápsulas de liberación prolongada liberando más fármaco de golpe.",
        "Interacción farmacocinética (posible dose-dumping en formulaciones XR con etanol) y farmacodinámica (enmascaramiento de sedación alcohólica + riesgo cardiovascular).",
        "Evita consumir alcohol mientras el metilfenidato esté activo; si decides beber en una ocasión puntual, conversa primero con tu médico cómo manejar la pauta de forma segura.",
    ),
    ("alcohol", "lisdexamfetamine"): (
        "moderate",
        "Alcohol + Lisdexanfetamina: enmascara la embriaguez y aumenta riesgo de palpitaciones o deshidratación",
        "El estimulante puede hacerte sentir menos borracho de lo que realmente estás, aumentando el riesgo de beber en exceso, deshidratarte o tener palpitaciones.",
        "Enmascaramiento subjetivo de la intoxicación etílica + carga cardiovascular aditiva.",
        "Evita o limita estrictamente el alcohol durante las horas activas de la medicación e hidrátate bien.",
    ),
    ("alcohol", "isotretinoin"): (
        "major",
        "Alcohol + Isotretinoína: sobrecarga hepática y riesgo de triglicéridos muy elevados",
        "Tanto la isotretinoína como el alcohol se procesan en el hígado y elevan los triglicéridos en sangre; combinarlos aumenta el riesgo de alterar el perfil hepático o provocar pancreatitis.",
        "Hepatotoxicidad y dislipidemia (hipertrigliceridemia) aditivas documentadas en ficha técnica FDA/AEMPS.",
        "Evita o reduce al mínimo el alcohol durante el tratamiento con isotretinoína y realiza tus exámenes de hígado y triglicéridos a tiempo.",
    ),
}


def build_youth_ddis_v260(CuratedDdi: type) -> list[Any]:
    """Curated youth/student high-impact DDI rules (ADHD + OTC decongestants/caffeine, SSRIs + OTC cough syrups)."""
    return [
        CuratedDdi(
            drug_a="methylphenidate",
            drug_b="pseudoephedrine",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Estimulación simpaticomimética aditiva (cardiovascular y SNC)",),
            title_es="Metilfenidato + Pseudoefedrina (antigripales): riesgo de taquicardia, ansiedad y subida de presión",
            patient_title_es="Cuidado con antigripales con pseudoefedrina si tomas metilfenidato",
            patient_summary_es=(
                "Muchos antigripales de farmacia contienen pseudoefedrina para destapar la nariz. "
                "Al juntarse con metilfenidato, ambos aceleran el pulso y suben la presión arterial, causando palpitaciones, temblor o insomnio."
            ),
            clinical_detail_es="Efecto simpaticomimético aditivo (vasoconstricción, taquicardia, hipertensión, nerviosismo) entre estimulante TDAH y descongestionante oral.",
            red_flag_symptoms_es=("palpitaciones rápidas", "dolor de cabeza pulsátil", "opresión en el pecho", "agitación marcada"),
            management_es="Evitar antigripales con pseudoefedrina o fenilefrina oral; preferir lavados nasales con suero fisiológico, spray nasal salino o analgésico simple (paracetamol) si hay fiebre.",
            alternative_discussion_es="Consultar en farmacia por opciones de alivio de resfrío SIN descongestionantes estimulantes (p. ej. suero fisiológico nasal o paracetamol solo).",
            source="FDA Drug Label (Methylphenidate SPL §7) / AEMPS CIMA",
            spacing_solvable=False,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="lisdexamfetamine",
            drug_b="pseudoephedrine",
            severity="major",
            mechanism_type="PD",
            shared_pathways=("Estimulación simpaticomimética aditiva (cardiovascular y SNC)",),
            title_es="Lisdexanfetamina + Pseudoefedrina (antigripales): riesgo elevado de taquicardia e hipertensión",
            patient_title_es="Evita antigripales con pseudoefedrina mientras tomas lisdexanfetamina",
            patient_summary_es=(
                "Los descongestionantes orales de los antigripales suman un fuerte efecto estimulante sobre el corazón "
                "y el sistema nervioso junto a la lisdexanfetamina."
            ),
            clinical_detail_es="Sinergia simpaticomimética (PA, FC, riesgo de arritmias e inquietud) entre lisdexanfetamina y pseudoefedrina.",
            red_flag_symptoms_es=("taquicardia", "dolor torácico", "mareo o cefalea intensa"),
            management_es="Preferir medidas locales (suero fisiológico nasal) o paracetamol simple en lugar de antigripales combinados.",
            alternative_discussion_es="Pedir en farmacia un tratamiento para el resfrío sin pseudoefedrina ni fenilefrina.",
            source="FDA Drug Label (Lisdexamfetamine SPL §7) / AEMPS CIMA",
            spacing_solvable=False,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="methylphenidate",
            drug_b="caffeine",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Estimulación aditiva del SNC y cardiovascular",),
            title_es="Metilfenidato + Cafeína (analgésicos/energizantes): potencia palpitaciones, ansiedad e insomnio",
            patient_title_es="Ojo con analgésicos o productos con cafeína junto a metilfenidato",
            patient_summary_es=(
                "Varios remedios para el dolor de cabeza o resfrío traen cafeína oculta; sumados al metilfenidato pueden provocar "
                "palpitaciones, nerviosismo, temblor o dificultad para dormir."
            ),
            clinical_detail_es="Efecto aditivo cardiovascular y sobre el SNC entre metilfenidato y cafeína farmacológica.",
            red_flag_symptoms_es=("palpitaciones persistentes", "ansiedad intensa o temblor"),
            management_es="Preferir analgésicos sin cafeína añadida y limitar café o bebidas energéticas.",
            source="FDA Drug Label / AEMPS CIMA",
            spacing_solvable=False,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="lisdexamfetamine",
            drug_b="caffeine",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Estimulación aditiva del SNC y cardiovascular",),
            title_es="Lisdexanfetamina + Cafeína: potencia taquicardia, nerviosismo e insomnio",
            patient_title_es="Evita analgésicos o suplementos con cafeína junto a lisdexanfetamina",
            patient_summary_es=(
                "Sumar cafeína concentrada a la lisdexanfetamina intensifica latidos rápidos, inquietud y problemas de sueño."
            ),
            clinical_detail_es="Estimulación aditiva cardiovascular y del SNC.",
            red_flag_symptoms_es=("palpitaciones", "insomnio marcado o temblor"),
            management_es="Elegir presentaciones sin cafeína añadida y evitar bebidas energéticas.",
            source="FDA Drug Label / AEMPS CIMA",
            spacing_solvable=False,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="fluoxetine",
            drug_b="dextromethorphan",
            severity="major",
            mechanism_type="PK+PD",
            shared_pathways=("CYP2D6 (inhibición potente)", "Actividad serotoninérgica aditiva"),
            title_es="Fluoxetina + Dextrometorfano (jarabes para la tos): riesgo de síndrome serotoninérgico y acumulación CYP2D6",
            patient_title_es="Evita jarabes para la tos con dextrometorfano si tomas fluoxetina",
            patient_summary_es=(
                "Muchos jarabes y cápsulas de venta libre para la tos seca llevan dextrometorfano. La fluoxetina frena su eliminación "
                "y ambos suben la serotonina, lo que puede causar agitación, confusión, sudoración intensa o palpitaciones."
            ),
            clinical_detail_es="Doble mecanismo: inhibición potente de CYP2D6 por fluoxetina (↑exposición a dextrometorfano) + sinergia serotoninérgica (riesgo de síndrome serotoninérgico).",
            red_flag_symptoms_es=("agitación o confusión", "sudoración excesiva o escalofríos", "temblor o rigidez muscular", "latidos muy rápidos"),
            management_es="Evitar antitusivos con dextrometorfano; consultar en farmacia opciones no serotoninérgicas (miel en >1 año, hidratación, medidas locales o alternativa indicada por médico).",
            alternative_discussion_es="Usar medidas de alivio local (líquidos tibios, miel, lavados nasales) o consultar en farmacia un producto para el resfrío SIN dextrometorfano.",
            source="FDA Drug Label (Fluoxetine SPL §7) / AEMPS CIMA (§4.5)",
            spacing_solvable=False,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="sertraline",
            drug_b="dextromethorphan",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Actividad serotoninérgica aditiva",),
            title_es="Sertralina + Dextrometorfano (jarabes para la tos): riesgo de exceso de serotonina",
            patient_title_es="Cuidado con jarabes para la tos seca (dextrometorfano) si tomas sertralina",
            patient_summary_es=(
                "El dextrometorfano de los jarabes antitusivos de venta libre también eleva la serotonina. "
                "Combinado con sertralina puede causar mareo, inquietud, sudoración o temblor."
            ),
            clinical_detail_es="Riesgo farmacodinámico de toxicidad serotoninérgica aditiva entre ISRS y dextrometorfano (mayor si hay dosis repetidas o antigripales combinados).",
            red_flag_symptoms_es=("temblor", "sudoración inusual", "agitación o confusión", "palpitaciones"),
            management_es="Evitar jarabes con dextrometorfano sin confirmación médica/farmacéutica; priorizar medidas físicas/locales para la tos.",
            source="FDA Drug Label (Sertraline SPL §7) / AEMPS CIMA",
            spacing_solvable=False,
            resolution_owner="pharmacist",
        ),
        CuratedDdi(
            drug_a="escitalopram",
            drug_b="dextromethorphan",
            severity="moderate",
            mechanism_type="PD",
            shared_pathways=("Actividad serotoninérgica aditiva",),
            title_es="Escitalopram + Dextrometorfano (jarabes para la tos): riesgo de exceso de serotonina",
            patient_title_es="Cuidado con jarabes para la tos con dextrometorfano si tomas escitalopram",
            patient_summary_es=(
                "Algunos jarabes y antigripales OTC contienen dextrometorfano, que suma efecto serotoninérgico con escitalopram y puede provocar inquietud, sudoración o mareo."
            ),
            clinical_detail_es="Sinergia serotoninérgica documentada entre ISRS y dextrometorfano.",
            red_flag_symptoms_es=("agitación", "temblor o rigidez", "sudoración intensa", "palpitaciones"),
            management_es="Consultar en farmacia por alivio de la tos sin dextrometorfano.",
            source="FDA Drug Label (Escitalopram SPL §7) / AEMPS CIMA",
            spacing_solvable=False,
            resolution_owner="pharmacist",
        ),
    ]


@dataclass(frozen=True)
class PediatricLiquidTrapSpec:
    common_concentrations_es: tuple[str, ...]
    storage_reconstitution_es: str
    specific_tip_es: str


# Curated high-risk pediatric oral liquids with multiple commercial concentrations (ISMP / AAP safety list)
# Strictly 100% No-SaMD: NEVER calculates mg/kg doses; solely verifies bottle concentration & oral syringe use.
PEDIATRIC_LIQUID_TRAP_META: dict[str, PediatricLiquidTrapSpec] = {
    "acetaminophen": PediatricLiquidTrapSpec(
        common_concentrations_es=("Gotas 100 mg/mL", "Jarabe 120 mg/5 mL", "Jarabe 160 mg/5 mL"),
        storage_reconstitution_es="Agitar bien antes de medir; conservar a temperatura ambiente lejos del calor.",
        specific_tip_es="Las gotas pediátricas son mucho más concentradas que el jarabe: confirma SIEMPRE si tu frasco es gotas o jarabe antes de medir los mL.",
    ),
    "ibuprofen": PediatricLiquidTrapSpec(
        common_concentrations_es=("100 mg/5 mL (2%)", "200 mg/5 mL (4% — doble concentración)"),
        storage_reconstitution_es="Agitar vigorosamente antes de cada dosis; dar junto a alimento o leche si molesta el estómago.",
        specific_tip_es="El frasco al 4% (200 mg/5 mL) tiene el DOBLE de fuerza que el del 2% (100 mg/5 mL): confundirlos duplica o parte a la mitad la dosis.",
    ),
    "amoxicillin": PediatricLiquidTrapSpec(
        common_concentrations_es=("250 mg/5 mL", "500 mg/5 mL", "400 mg/5 mL"),
        storage_reconstitution_es="Polvo reconstituido: agitar antes de medir, refrigerar si indica el envase y descartar tras 7–14 días de preparado.",
        specific_tip_es="Existen suspensiones de 250 mg/5 mL y de 500 mg/5 mL (doble fuerza): verifica la etiqueta exacta de TU frasco antes de entregar la pauta en casa o colegio.",
    ),
    "clavulanic acid": PediatricLiquidTrapSpec(
        common_concentrations_es=("250/62.5 mg/5 mL", "400/57 mg/5 mL", "600/42.9 mg/5 mL (ES)"),
        storage_reconstitution_es="Polvo reconstituido: SIEMPRE refrigerar (2–8 °C), agitar bien y descartar a los 7–10 días de preparado.",
        specific_tip_es="Amoxicilina/clavulánico tiene varias proporciones distintas (4:1, 7:1, 14:1): nunca intercambies mL entre dos frascos distintos sin confirmar en farmacia.",
    ),
    "azithromycin": PediatricLiquidTrapSpec(
        common_concentrations_es=("200 mg/5 mL", "100 mg/5 mL"),
        storage_reconstitution_es="Polvo reconstituido: agitar bien antes de cada toma; conservar a temperatura ambiente según envase y descartar al terminar el ciclo (5–10 días).",
        specific_tip_es="Confirmar si el frasco preparado es 200 mg/5 mL o 100 mg/5 mL y usar exclusivamente jeringa oral graduada en mL.",
    ),
    "cephalexin": PediatricLiquidTrapSpec(
        common_concentrations_es=("250 mg/5 mL", "500 mg/5 mL"),
        storage_reconstitution_es="Polvo reconstituido: conservar en refrigerador (2–8 °C), agitar antes de medir y descartar tras 14 días.",
        specific_tip_es="Verificar si el envase es de 250 mg/5 mL o 500 mg/5 mL para evitar dar el doble o la mitad.",
    ),
    "cefadroxil": PediatricLiquidTrapSpec(
        common_concentrations_es=("250 mg/5 mL", "500 mg/5 mL"),
        storage_reconstitution_es="Polvo reconstituido: refrigerar tras preparar, agitar bien y descartar a los 14 días.",
        specific_tip_es="Comprobar en la caja si la concentración es 250 o 500 mg/5 mL.",
    ),
    "clarithromycin": PediatricLiquidTrapSpec(
        common_concentrations_es=("125 mg/5 mL", "250 mg/5 mL"),
        storage_reconstitution_es="Polvo reconstituido: NO refrigerar (se espesa/cristaliza); guardar a temperatura ambiente y agitar bien; descartar tras 14 días.",
        specific_tip_es="Suspensión de 125 vs. 250 mg/5 mL (doble fuerza) y recordar que NO debe ir al refrigerador.",
    ),
    "prednisolone": PediatricLiquidTrapSpec(
        common_concentrations_es=("15 mg/5 mL (3 mg/mL)", "20 mg/5 mL", "Gotas 13.3 mg/mL"),
        storage_reconstitution_es="Dar por la mañana con comida para proteger el estómago y evitar insomnio.",
        specific_tip_es="Las gotas y los jarabes de prednisolona tienen concentraciones muy diferentes: verificar los mg/mL exactos en la receta.",
    ),
    "prednisone": PediatricLiquidTrapSpec(
        common_concentrations_es=("5 mg/5 mL", "20 mg/5 mL", "Comprimidos 5 mg / 20 mg"),
        storage_reconstitution_es="Administrar en la mañana con desayuno; medir soluciones con jeringa oral en mL.",
        specific_tip_es="Confirmar concentración exacta del frasco o presentación indicada por pediatría.",
    ),
    "cetirizine": PediatricLiquidTrapSpec(
        common_concentrations_es=("Jarabe 5 mg/5 mL (1 mg/mL)", "Gotas 10 mg/mL (10× más concentrado)"),
        storage_reconstitution_es="Conservar en su envase original cerrado y medir con jeringa/gotero propio.",
        specific_tip_es="Las gotas (10 mg/mL) son 10 veces más concentradas que el jarabe (1 mg/mL): nunca usar la misma cantidad en mL.",
    ),
    "levocetirizine": PediatricLiquidTrapSpec(
        common_concentrations_es=("Solución 2.5 mg/5 mL (0.5 mg/mL)", "Gotas 5 mg/mL"),
        storage_reconstitution_es="Medir únicamente con la jeringa o gotero incluido en la caja.",
        specific_tip_es="Verificar si la presentación es jarabe o gotas concentradas antes de medir.",
    ),
    "loratadine": PediatricLiquidTrapSpec(
        common_concentrations_es=("Jarabe 5 mg/5 mL (1 mg/mL)",),
        storage_reconstitution_es="Medir con jeringa oral en mL (nunca cuchara de cocina).",
        specific_tip_es="Confirmar que el envase sea loratadina sola (sin pseudoefedrina ni betametasona añadida).",
    ),
    "desloratadine": PediatricLiquidTrapSpec(
        common_concentrations_es=("Jarabe 2.5 mg/5 mL (0.5 mg/mL)",),
        storage_reconstitution_es="Usar jeringa dosificadora graduada en mL.",
        specific_tip_es="Confirmar dosis exacta en mL según indicación pediátrica.",
    ),
    "levetiracetam": PediatricLiquidTrapSpec(
        common_concentrations_es=("Solución oral 100 mg/mL",),
        storage_reconstitution_es="Medir SIEMPRE con jeringa oral milimetrada (márgenes estrechos); mantener horario regular c/12 h.",
        specific_tip_es="Solución concentrada de 100 mg/mL: revisar con doble chequeo los mL exactos y la graduación de la jeringa (evitar confundir 0.5 mL con 5 mL).",
    ),
    "valproic acid": PediatricLiquidTrapSpec(
        common_concentrations_es=("Jarabe 250 mg/5 mL", "Solución 200 mg/mL (gotas — 4× más fuerte)"),
        storage_reconstitution_es="Dar con alimento para reducir molestia gástrica; usar solo el dosificador del envase.",
        specific_tip_es="Gran diferencia entre jarabe (50 mg/mL) y solución concentrada (200 mg/mL): verificar SIEMPRE la etiqueta exacta del frasco.",
    ),
    "carbamazepine": PediatricLiquidTrapSpec(
        common_concentrations_es=("Suspensión 100 mg/5 mL (20 mg/mL)",),
        storage_reconstitution_es="Agitar muy bien antes de medir para evitar sedimento en el fondo; dar con comidas.",
        specific_tip_es="Si no se agita bien, las primeras tomas quedan débiles y las últimas demasiado concentradas.",
    ),
    "oxcarbazepine": PediatricLiquidTrapSpec(
        common_concentrations_es=("Suspensión 300 mg/5 mL (60 mg/mL)",),
        storage_reconstitution_es="Agitar vigorosamente al menos 10 segundos antes de medir con la jeringa oral.",
        specific_tip_es="Comprobar la concentración de 60 mg/mL y confirmar mL exactos en la jeringa.",
    ),
    "salbutamol": PediatricLiquidTrapSpec(
        common_concentrations_es=("Inhalador 100 mcg/puff (preferido con aerocámara)", "Jarabe 2 mg/5 mL"),
        storage_reconstitution_es="En vía inhalatoria usar SIEMPRE aerocámara/espaciador adecuada a la edad; agitar antes de cada puff.",
        specific_tip_es="Confirmar si la pauta es en inhalador con aerocámara (vía de elección) o solución nebulizable/jarabe, sin mezclar dos vías a la vez.",
    ),
    "ferrous sulfate": PediatricLiquidTrapSpec(
        common_concentrations_es=("Gotas 25 mg Fe elemental/mL", "Jarabe 15–44 mg Fe/5 mL"),
        storage_reconstitution_es="Guardar FUERA DEL ALCANCE de niños (riesgo grave de intoxicación accidental); separar de lácteos.",
        specific_tip_es="Diferentes marcas expresan sulfato ferroso total vs. hierro elemental: confirmar gotas/mL exactos de TU frasco con pediatría.",
    ),
    "oseltamivir": PediatricLiquidTrapSpec(
        common_concentrations_es=("Suspensión 6 mg/mL (30 mg/5 mL)",),
        storage_reconstitution_es="Polvo reconstituido: refrigerar (2–8 °C) hasta 17 días o ambiente hasta 10 días; agitar bien y administrar CON alimento.",
        specific_tip_es="Verificar que la jeringa esté graduada en mL (y no confundir mg con mL en la suspensión de 6 mg/mL).",
    ),
    "mebendazole": PediatricLiquidTrapSpec(
        common_concentrations_es=("Suspensión 100 mg/5 mL (20 mg/mL)",),
        storage_reconstitution_es="Agitar bien el frasco antes de medir con jeringa oral; jamás combinar con metronidazol.",
        specific_tip_es="Confirmar si la pauta es dosis única (oxiuros) o 3 días (otros helmintos) y medir en mL exactos.",
    ),
    "nitazoxanide": PediatricLiquidTrapSpec(
        common_concentrations_es=("Suspensión 100 mg/5 mL (20 mg/mL)",),
        storage_reconstitution_es="Polvo reconstituido: conservar a temperatura ambiente y descartar a los 7 días; administrar SIEMPRE con comida.",
        specific_tip_es="Evitar en menores de 1 año; la orina amarilla brillante es esperada e inofensiva durante los 3 días de tratamiento.",
    ),
    "nystatin": PediatricLiquidTrapSpec(
        common_concentrations_es=("Suspensión oral 100.000 UI/mL",),
        storage_reconstitution_es="Agitar bien antes de usar; aplicar lentamente a los lados de la boca en lactantes y no alimentar durante 30 min.",
        specific_tip_es="Confirmar dosis en mL o UI (1 mL = 100.000 UI) usando solo el gotero/jeringa incluido en el envase.",
    ),
    "lacosamide": PediatricLiquidTrapSpec(
        common_concentrations_es=("Jarabe / solución oral 10 mg/mL",),
        storage_reconstitution_es="No refrigerar; descartar según plazo tras apertura indicado en el envase; medir SIEMPRE con jeringa oral.",
        specific_tip_es="Confirmar la concentración de 10 mg/mL para evitar errores de 10× entre mg y mL.",
    ),
    "cefixime": PediatricLiquidTrapSpec(
        common_concentrations_es=("Suspensión oral 100 mg/5 mL (20 mg/mL)", "Suspensión oral 200 mg/5 mL"),
        storage_reconstitution_es="Polvo reconstituido: conservar a temperatura ambiente (no refrigerar salvo indicación del envase), agitar vigorosamente y descartar a los 14 días.",
        specific_tip_es="Existen frascos de 100 mg/5 mL y 200 mg/5 mL (doble fuerza): comprobar siempre la concentración exacta de la etiqueta antes de medir mL.",
    ),
    "dicloxacillin": PediatricLiquidTrapSpec(
        common_concentrations_es=("Suspensión 125 mg/5 mL", "Suspensión 250 mg/5 mL"),
        storage_reconstitution_es="Polvo reconstituido: refrigerar (2–8 °C), agitar bien antes de cada toma y administrar con el estómago vacío (1 h antes o 2 h después de comidas); descartar a los 14 días.",
        specific_tip_es="Doble concentración disponible (125 vs. 250 mg/5 mL): confirmar la fuerza del envase y usar siempre jeringa oral en mL.",
    ),
    "flucloxacillin": PediatricLiquidTrapSpec(
        common_concentrations_es=("Suspensión 125 mg/5 mL", "Suspensión 250 mg/5 mL"),
        storage_reconstitution_es="Polvo reconstituido: refrigerar (2–8 °C), agitar bien y administrar 1 h antes o 2 h después de comidas; descartar a los 7 días tras reconstitución.",
        specific_tip_es="Confirmar si el frasco es de 125 mg/5 mL o 250 mg/5 mL y vigilar signos de coloración amarillenta o malestar hepático.",
    ),
    "haloperidol": PediatricLiquidTrapSpec(
        common_concentrations_es=("Gotas orales 2 mg/mL (0.1 mg/gota)", "Solución concentrada 10 mg/mL (5× más concentrada)"),
        storage_reconstitution_es="Medir exclusivamente con el gotero o jeringa calibrada original; guardar bajo llave fuera del alcance infantil.",
        specific_tip_es="Algunas soluciones concentradas (10 mg/mL) son 5 veces más fuertes que las gotas estándar (2 mg/mL): verificar SIEMPRE mg/mL y equivalencia por gota.",
    ),
    "risperidone": PediatricLiquidTrapSpec(
        common_concentrations_es=("Solución oral 1 mg/mL (pipeta graduada en mL / 0.25 mL)",),
        storage_reconstitution_es="Medir únicamente con la pipeta/jeringa milimetrada del envase; NO mezclar con té ni bebidas de cola (precipita); compatible con agua, leche o jugo de naranja.",
        specific_tip_es="Los volúmenes pediátricos suelen ser fracciones pequeñas (ej. 0.25–0.5 mL): revisar con doble chequeo el punto decimal en la jeringa.",
    ),
    "racecadotril": PediatricLiquidTrapSpec(
        common_concentrations_es=("Sobres Lactantes 10 mg", "Sobres Niños 30 mg (triple dosis)"),
        storage_reconstitution_es="Mezclar el granulado con agua, leche o puré y administrar inmediatamente; acompañar SIEMPRE con solución de rehidratación oral.",
        specific_tip_es="Confirmar si el envase es de 10 mg (lactantes) o 30 mg (niños mayores): son presentaciones distintas que nunca deben intercambiarse.",
    ),
    "valganciclovir": PediatricLiquidTrapSpec(
        common_concentrations_es=("Solución oral reconstituida 50 mg/mL (uso especializado)",),
        storage_reconstitution_es="Conservar SIEMPRE refrigerada (2–8 °C) y descartar tras 49 días de reconstituida; evitar contacto cutáneo/ocular con el líquido y dar CON comidas.",
        specific_tip_es="Solución concentrada de 50 mg/mL con riesgo mielotóxico: medir estrictamente con el dosificador graduado en mg o mL y confirmar el cálculo en farmacia hospitalaria.",
    ),
}

from app.data.wave_registry import apply_waves_to_syrups as _apply_waves_to_syrups

_apply_waves_to_syrups(PEDIATRIC_LIQUID_TRAP_META, PediatricLiquidTrapSpec)
