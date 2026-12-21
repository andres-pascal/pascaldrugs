"""Plain-Spanish Patient & Caregiver Lens Renderer (IPDAS 2021 / MNM 2025 / CanRisk / anti-nocebo).

Zero-jargon patient readability:
- Phenotype-specific personal effect ("¿No se activan, se activan menos o se acumulan?")
- Per-drug-family breakdown with popular / household medication names patients actually recognize
- Full plain-Spanish translation of Next Exam, Avoid-Waste, Daily Habits, Red Flags & Urgent Alerts
- Concrete questions to ask your doctor + copyable Genetic History summary ("Antecedentes Genéticos")
- Explicit Cube Comparability & Coverage Audit ("¿Qué se comparó y por qué algo no se pudo comparar?")
- Dual IPDAS 2021 Icon Array with mandatory positive complement
"""

from __future__ import annotations

import re
from typing import Any

from app.core_engine_v31.kb_loader import get_kb_bundle
from app.core_engine_v31.schemas_cube import CubeActionCell, CubeSliceResponse

# ---------------------------------------------------------------------------
# 1. Plain-Spanish Biological Mechanisms (High-level gene/domain explainers)
# ---------------------------------------------------------------------------

PLAIN_MECHANISM_BY_GENE: dict[str, dict[str, str]] = {
    "CYP2C19": {
        "nombre_claro": "Enzima del hígado CYP2C19 (procesa medicamentos del corazón, estómago y ánimo)",
        "como_funciona": (
            "Tu hígado usa esta enzima de dos maneras opuestas según el medicamento: en algunos funciona como un 'interruptor de encendido' "
            "(el medicamento entra inactivo y la enzima lo activa, como el clopidogrel), y en otros funciona como un 'equipo de limpieza' "
            "(el medicamento ya entra activo y la enzima lo va eliminando poco a poco, como el omeprazol o ciertos antidepresivos)."
        ),
        "pregunta_al_medico": "Doctor, tengo una variante en la enzima del hígado CYP2C19: ¿podemos dejar anotado en mis antecedentes que si algún día necesito un antiplaquetario (como clopidogrel), un protector gástrico o un antidepresivo revisemos la opción y dosis más seguras?",
        "antecedente_corto": "Variante en enzima del hígado CYP2C19 (revisar clopidogrel, protectores gástricos como omeprazol/pantoprazol y antidepresivos como escitalopram/sertralina).",
    },
    "CYP2D6": {
        "nombre_claro": "Enzima del hígado CYP2D6 (procesa analgésicos fuertes y otros medicamentos)",
        "como_funciona": (
            "Esta enzima del hígado interviene en 1 de cada 4 medicamentos comunes. Activa analgésicos como la codeína y el tramadol "
            "(para que puedan aliviar el dolor) y el tamoxifeno (en cáncer de mama), mientras que también ayuda a eliminar del cuerpo "
            "medicamentos del corazón (como metoprolol) y varios antidepresivos."
        ),
        "pregunta_al_medico": "Doctor, ¿podemos revisar si alguno de mis analgésicos, antidepresivos o tratamientos depende de la enzima CYP2D6 o requiere un análisis médico específico de copias?",
        "antecedente_corto": "Evaluar vía del hígado CYP2D6 antes de indicar codeína, tramadol, tamoxifeno, metoprolol o ciertos antidepresivos.",
    },
    "CYP2D6_DDI_PHENOCONVERSION": {
        "nombre_claro": "Bloqueo temporal de la enzima CYP2D6 por un medicamento que tomas hoy",
        "como_funciona": (
            "Aunque tus genes no cambien, algunos medicamentos que tomas actualmente (como bupropión, fluoxetina o paroxetina) 'ocupan' casi por completo esta enzima del hígado. "
            "Mientras los tomes, tu cuerpo se comporta igual que alguien sin esa enzima: los analgésicos que necesitan activarse ahí casi no quitan el dolor, y otros fármacos se acumulan."
        ),
        "pregunta_al_medico": "Doctor, estoy tomando un medicamento que bloquea temporalmente la enzima CYP2D6: ¿las demás medicinas que tomo o pueda necesitar son compatibles con esto?",
        "antecedente_corto": "Bloqueo temporal por medicamento actual sobre la enzima CYP2D6 (revisar compatibilidad de analgésicos y antidepresivos).",
    },
    "VKORC1": {
        "nombre_claro": "Alta sensibilidad a anticoagulantes clásicos (warfarina / acenocumarol)",
        "como_funciona": (
            "Este gen regula qué tan sensible es tu coagulación frente a anticoagulantes clásicos como la warfarina (Coumadin) o el acenocumarol (Sintrom). "
            "Con esta variante, una dosis habitual de inicio adelgaza demasiado la sangre y aumenta el riesgo de sangrados; por eso los médicos suelen preferir anticoagulantes modernos más seguros o empezar con dosis muy bajas."
        ),
        "pregunta_al_medico": "Doctor, tengo alta sensibilidad genética a la warfarina (VKORC1): si necesito anticoagulación, ¿soy candidato/a a un anticoagulante moderno oral o a iniciar con dosis reducida guiada?",
        "antecedente_corto": "Alta sensibilidad a anticoagulantes clásicos (warfarina / acenocumarol) por variante VKORC1.",
    },
    "CYP2C9": {
        "nombre_claro": "Enzima del hígado CYP2C9 (antiinflamatorios comunes y anticoagulantes)",
        "como_funciona": (
            "Esta enzima se encarga de limpiar de tu organismo varios antiinflamatorios muy conocidos (ibuprofeno, naproxeno, celecoxib, meloxicam) "
            "y anticoagulantes clásicos (warfarina). Cuando trabaja más lento, esos medicamentos permanecen más tiempo en sangre y pueden irritar el estómago, el riñón o facilitar sangrados."
        ),
        "pregunta_al_medico": "Doctor, elimino más lento los medicamentos de la vía CYP2C9: ¿qué analgésico o dosis es más segura para mí en lugar de antiinflamatorios habituales?",
        "antecedente_corto": "Eliminación más lenta por enzima CYP2C9 (precaución con ibuprofeno, naproxeno, celecoxib y warfarina).",
    },
    "G6PD": {
        "nombre_claro": "Enzima protectora de los glóbulos rojos (G6PD)",
        "como_funciona": (
            "Esta enzima protege tus glóbulos rojos frente al estrés oxidativo. Cuando está baja, comer habas o tomar ciertos fármacos específicos "
            "(como primaquina, dapsona o rasburicasa) puede romper glóbulos rojos de golpe. Además, como tus glóbulos rojos viven un poco menos, "
            "el examen habitual de diabetes (hemoglobina glicosilada) puede salir falsamente bajo y ocultar azúcar alta."
        ),
        "pregunta_al_medico": "Doctor, tengo deficiencia de G6PD: ¿podemos usar glucosa en ayunas, curva de glucosa o fructosamina en lugar de hemoglobina glicosilada para vigilar mi azúcar, y anotar evitar fármacos oxidativos?",
        "antecedente_corto": "Deficiencia de G6PD (evitar habas y fármacos oxidativos; la hemoglobina glicosilada puede subestimar el azúcar en sangre).",
    },
    "BRCA1": {
        "nombre_claro": "Gen reparador BRCA1 (salud mamaria y ovárica)",
        "como_funciona": (
            "Este gen ayuda a reparar daños en las células. En pruebas comerciales caseras, las alertas raras en este gen tienen una altísima tasa de error técnico (84 a 96 de cada 100 veces son falsas alarmas). "
            "Por eso jamás se diagnostica ni se opera por una prueba casera: primero se verifica con un análisis en laboratorio médico acreditado."
        ),
        "pregunta_al_medico": "Doctor, apareció una alerta en BRCA1 en una prueba comercial (o tengo antecedentes familiares): ¿qué análisis en laboratorio médico acreditado corresponde pedir para confirmarlo o descartarlo con seguridad?",
        "antecedente_corto": "Hallazgo en BRCA1 pendiente de confirmación o evaluación en laboratorio médico acreditado (no actuar sin confirmar).",
    },
    "MLH1": {
        "nombre_claro": "Gen reparador MLH1 (Síndrome de Lynch · colon y otros controles)",
        "como_funciona": (
            "Este gen corrige errores al copiarse las células. Cuando se confirma en un laboratorio médico, ayuda a programar colonoscopías preventivas a tiempo, "
            "permite avisar a familiares directos y, si existiera un tumor colorrectal activo, abre la puerta a inmunoterapia moderna que suele funcionar mucho mejor que la quimioterapia clásica."
        ),
        "pregunta_al_medico": "Doctor, tengo un hallazgo en MLH1: ¿cuál es mi calendario recomendado de colonoscopía y qué orientación genética corresponde para mis familiares directos?",
        "antecedente_corto": "Variante en gen MLH1 (vigilancia digestiva y valoración de consejería genética familiar).",
    },
    "PALB2": {
        "nombre_claro": "Gen reparador PALB2",
        "como_funciona": (
            "Este gen colabora en la reparación celular. Cuando aparece como variante en pausa científica (significado incierto), significa que la medicina todavía no tiene pruebas para saber si es inofensiva o relevante, "
            "y más del 75–85 % terminan siendo benignas; hoy no cambia tus controles y solo se revisa en 12 meses."
        ),
        "pregunta_al_medico": "Doctor, tengo una variante en pausa científica en PALB2: ¿confirmamos que hoy seguimos mis chequeos habituales según historia familiar y revisamos en un año si hubo novedades?",
        "antecedente_corto": "Variante de significado incierto en PALB2 en seguimiento anual (no cambia cuidados hoy).",
    },
    "CAD": {
        "nombre_claro": "Riesgo acumulado de enfermedad de las arterias del corazón",
        "como_funciona": (
            "Combina miles de pequeñas variaciones genéticas junto con tu edad, tu ancestría y análisis como el colesterol y la Lipoproteína(a). "
            "Tener un puntaje alto NO significa que tendrás un infarto: significa que cuidar tu presión arterial, colesterol, ejercicio y alimentación te da un beneficio todavía mayor que al promedio."
        ),
        "pregunta_al_medico": "Doctor, considerando mi riesgo cardiovascular integrado, ¿conviene medir mi colesterol ApoB, Lipoproteína(a) (una vez en la vida) o evaluar metas preventivas más precisas?",
        "antecedente_corto": "Riesgo acumulado cardiovascular calibrado (priorizar control de colesterol, Lipoproteína(a), presión arterial y hábitos).",
    },
    "BREAST": {
        "nombre_claro": "Riesgo acumulado de cáncer de mama",
        "como_funciona": (
            "Combina múltiples variantes comunes con tu edad y ancestría para ayudar a decidir cuándo empezar y qué imagen mamaria conviene (mamografía, ecografía o resonancia). "
            "Un riesgo alto no es un diagnóstico, y un riesgo bajo nunca reemplaza los chequeos por edad."
        ),
        "pregunta_al_medico": "Doctor, con mi riesgo calibrado y mi densidad mamaria, ¿cuál es el calendario e imagen preventiva más adecuado para mi edad?",
        "antecedente_corto": "Evaluación de riesgo mamario calibrado (ajustar calendario de imágenes preventivas según edad y densidad mamaria).",
    },
    "PROSTATE_BARCODE1": {
        "nombre_claro": "Riesgo acumulado de cáncer de próstata",
        "como_funciona": (
            "Evalúa variantes genéticas comunes en varones dentro de la ventana de edad validada (55 a 69 años) para decidir junto al urólogo si conviene un chequeo dirigido con análisis prostático y resonancia magnética."
        ),
        "pregunta_al_medico": "Doctor, según mi edad y mi perfil, ¿me corresponde un chequeo prostático dirigido o el seguimiento estándar habitual?",
        "antecedente_corto": "Evaluación de riesgo prostático (revisar en consulta urológica según edad).",
    },
    "T2D": {
        "nombre_claro": "Riesgo acumulado de diabetes tipo 2",
        "como_funciona": (
            "Combina pequeñas variaciones genéticas con tu edad, ancestría y peso corporal. Los estudios clínicos demostraron que pequeños cambios sostenidos de peso, caminata y fibra reducen casi a la mitad la probabilidad de desarrollar diabetes."
        ),
        "pregunta_al_medico": "Doctor, ¿con qué frecuencia conviene controlar mi azúcar en sangre y qué meta de peso o actividad física me recomienda?",
        "antecedente_corto": "Riesgo acumulado de diabetes tipo 2 (priorizar actividad física, alimentación rica en fibra y control glucémico).",
    },
    "CKD": {
        "nombre_claro": "Riesgo acumulado de salud renal (riñones)",
        "como_funciona": (
            "Estima la susceptibilidad de los riñones frente a la presión arterial alta y el desgaste crónico. Cuidar la presión arterial, evitar antiinflamatorios de venta libre y controlar proteína en orina protege eficazmente los riñones."
        ),
        "pregunta_al_medico": "Doctor, ¿podemos controlar anualmente mi función renal y albúmina en orina para cuidar mis riñones?",
        "antecedente_corto": "Vigilancia preventiva de salud renal (control de presión arterial, función renal y proteína en orina).",
    },
    "F5": {
        "nombre_claro": "Factor V Leiden (tendencia a coágulos frente a estrógenos)",
        "como_funciona": (
            "Esta variante hace que la sangre coagule con un poco más de facilidad. En la vida diaria sin hormonas casi nunca da problemas, "
            "pero combinada con pastillas, parches o anillos con estrógeno multiplica mucho el riesgo de trombosis. Elegir métodos sin estrógenos elimina ese riesgo adicional hoy mismo."
        ),
        "pregunta_al_medico": "Doctor, tengo Factor V Leiden: ¿podemos confirmarlo y elegir opciones anticonceptivas o de terapia hormonal seguras sin estrógenos?",
        "antecedente_corto": "Factor V Leiden (evitar anticonceptivos o terapia hormonal oral con estrógenos).",
    },
    "HFE": {
        "nombre_claro": "Gen HFE (mayor absorción de hierro)",
        "como_funciona": (
            "Regula cuánto hierro absorbe tu intestino. Tener esta variante no significa estar enfermo: muchas personas (especialmente mujeres antes de la menopausia) mantienen niveles normales toda la vida. "
            "Basta controlar ferritina en sangre periódicamente y evitar suplementos de hierro extra o mariscos crudos si el hierro sube."
        ),
        "pregunta_al_medico": "Doctor, tengo variante HFE: ¿cada cuánto conviene controlar mi ferritina y saturación de transferrina en ayunas?",
        "antecedente_corto": "Predisposición HFE a mayor absorción de hierro (vigilar ferritina; evitar suplementos de hierro).",
    },
    "SLCO1B1": {
        "nombre_claro": "Transportador del hígado SLCO1B1 (tolerancia a medicamentos del colesterol)",
        "como_funciona": (
            "Esta proteína actúa como una 'puerta de entrada' que mete los medicamentos del colesterol (estatinas) dentro del hígado para que trabajen ahí. "
            "Cuando la puerta trabaja más lento, algunas estatinas como la simvastatina en dosis altas quedan circulando de más en sangre y pueden provocar dolores o calambres musculares."
        ),
        "pregunta_al_medico": "Doctor, tengo variante en SLCO1B1: ¿qué medicamento del colesterol y dosis me recomienda para proteger mi corazón sin dolor muscular?",
        "antecedente_corto": "Variante SLCO1B1 (evitar simvastatina en dosis altas; preferir alternativas bien toleradas como atorvastatina).",
    },
    "ABCG2": {
        "nombre_claro": "Transportador ABCG2 (tolerancia a rosuvastatina para el colesterol)",
        "como_funciona": (
            "Esta proteína regula cuánto absorbe y cuánto elimina tu cuerpo de rosuvastatina (un medicamento frecuente para el colesterol). "
            "Cuando trabaja más lento, la concentración en sangre puede duplicarse y causar dolores musculares; ajustar la dosis o cambiar a atorvastatina resuelve el problema manteniendo tu corazón protegido."
        ),
        "pregunta_al_medico": "Doctor, tengo variante en ABCG2: si necesito bajar el colesterol, ¿conviene usar atorvastatina o una dosis más baja de rosuvastatina?",
        "antecedente_corto": "Variante ABCG2 (mayor sensibilidad a dosis altas de rosuvastatina).",
    },
    "MT-RNR1": {
        "nombre_claro": "Gen mitocondrial MT-RNR1 (protección del oído frente a ciertos antibióticos)",
        "como_funciona": (
            "Esta variante vuelve al oído interno extremadamente sensible a una familia específica de antibióticos (aminoglucósidos como gentamicina o amikacina): "
            "incluso una sola dosis puede dañar la audición permanentemente. Como existen muchísimos otros antibióticos seguros, dejarlo anotado protege tu audición de por vida."
        ),
        "pregunta_al_medico": "Doctor, tengo una alerta en MT-RNR1: ¿podemos confirmarla y dejar una alerta permanente para evitar antibióticos aminoglucósidos salvo emergencia sin alternativa?",
        "antecedente_corto": "ALERTA AUDITIVA MT-RNR1: evitar antibióticos aminoglucósidos (gentamicina, amikacina, tobramicina, neomicina).",
    },
    "RYR1": {
        "nombre_claro": "Gen RYR1 (seguridad con anestesia en quirófano)",
        "como_funciona": (
            "En tu vida diaria no produce síntomas, pero durante una cirugía ciertos gases anestésicos inhalados o un relajante llamado succinilcolina pueden disparar una reacción grave llamada hipertermia maligna. "
            "Avisando al anestesiólogo antes de operar, se usa anestesia intravenosa común (propofol) y la cirugía es totalmente segura."
        ),
        "pregunta_al_medico": "Doctor / Anestesiólogo: tengo una variante en RYR1; ¿confirmamos plan de anestesia intravenosa segura libre de gases inhalados y succinilcolina?",
        "antecedente_corto": "ALERTA DE ANESTESIA RYR1: prohibir gases anestésicos inhalados y succinilcolina (usar anestesia intravenosa segura).",
    },
    "APOE": {
        "nombre_claro": "Gen APOE (protegido en bóveda condicional)",
        "como_funciona": (
            "En personas sin síntomas no diagnostica demencia y los hábitos que protegen el cerebro funcionan exactamente igual sin conocerlo. "
            "Solo se vuelve indispensable para el neurólogo si alguna vez se evalúan medicamentos biológicos anti-amiloide nuevos (lecanemab o donanemab), para prevenir inflamación o sangrado cerebral."
        ),
        "pregunta_al_medico": "Doctor, ¿qué medidas preventivas de presión arterial, colesterol, sueño, audición y ejercicio son más efectivas hoy para cuidar mi salud cerebral?",
        "antecedente_corto": "Dato APOE resguardado en bóveda condicional (relevante solo ante eventual evaluación de anticuerpos anti-amiloide).",
    },
    "NUDT15": {
        "nombre_claro": "Enzima NUDT15 (seguridad con defensas e inmunosupresores)",
        "como_funciona": (
            "Esta enzima ayuda a desactivar y limpiar medicamentos inmunosupresores como la azatioprina (Imuran) o la 6-mercaptopurina. "
            "Si trabaja muy lento o no funciona, el medicamento se acumula y puede bajar peligrosamente tus glóbulos blancos (defensas)."
        ),
        "pregunta_al_medico": "Doctor, tengo variante en NUDT15: si alguna vez requiero un inmunosupresor, ¿evitamos azatioprina y elegimos otra alternativa segura?",
        "antecedente_corto": "Variante NUDT15 (evitar azatioprina / 6-mercaptopurina por riesgo de bajada severa de defensas).",
    },
    "TPMT": {
        "nombre_claro": "Enzima TPMT (seguridad con defensas e inmunosupresores)",
        "como_funciona": (
            "Colabora en la limpieza de medicamentos inmunosupresores como la azatioprina. Conocer su actividad real evita bajadas peligrosas de defensas."
        ),
        "pregunta_al_medico": "Doctor, antes de iniciar azatioprina o similares, ¿revisamos la actividad de TPMT y NUDT15 en sangre?",
        "antecedente_corto": "Evaluar vía TPMT antes de inmunosupresores tipo azatioprina.",
    },
    "UGT1A1": {
        "nombre_claro": "Enzima del hígado UGT1A1 (bilirrubina y quimioterapia irinotecán)",
        "como_funciona": (
            "Esta enzima limpia la bilirrubina natural (a veces da valores levemente altos sin ser enfermedad — síndrome de Gilbert) y también elimina el fármaco oncológico irinotecán. "
            "Si trabaja lento, el oncólogo ajusta la dosis inicial para evitar diarrea severa o bajada de defensas."
        ),
        "pregunta_al_medico": "Doctor, tengo variante en UGT1A1: ¿la dejamos registrada por si alguna vez requiero medicamentos que dependan de esta vía hepática?",
        "antecedente_corto": "Variante del hígado UGT1A1 (ajustar dosis si alguna vez se indica irinotecán).",
    },
    "DPYD": {
        "nombre_claro": "Enzima DPYD (seguridad con quimioterapias 5-fluorouracilo / capecitabina)",
        "como_funciona": (
            "Esta enzima elimina del organismo dos quimioterapias frecuentes (5-fluorouracilo y capecitabina / Xeloda). "
            "Si trabaja más lento o falta, el medicamento se acumula demasiado; saberlo antes del tratamiento permite reducir la dosis a tiempo o usar otro esquema seguro."
        ),
        "pregunta_al_medico": "Doctor, tengo un hallazgo en DPYD: ¿lo confirmamos en laboratorio médico antes de cualquier tratamiento con capecitabina o 5-fluorouracilo?",
        "antecedente_corto": "Variante DPYD (ajustar o cambiar esquema si alguna vez se indica 5-fluorouracilo o capecitabina).",
    },
    "CYP3A5": {
        "nombre_claro": "Enzima del hígado CYP3A5 (inmunosupresor tacrolimus en trasplantes)",
        "como_funciona": (
            "Esta enzima elimina el medicamento tacrolimus (usado para proteger órganos trasplantados). En personas que expresan esta enzima, el cuerpo limpia el medicamento más rápido y suele necesitar una dosis inicial un poco mayor controlada con análisis de sangre."
        ),
        "pregunta_al_medico": "Doctor, tengo variante expresora de CYP3A5: ¿la guardamos en mis antecedentes por si en el futuro fuera relevante ante un trasplante?",
        "antecedente_corto": "Perfil CYP3A5 expresor (requiere ajuste de dosis inicial si alguna vez se indica tacrolimus).",
    },
    "ALDH2": {
        "nombre_claro": "Enzima ALDH2 (eliminación del alcohol y acetaldehído)",
        "como_funciona": (
            "Cuando bebes alcohol, el cuerpo lo transforma en acetaldehído (una sustancia tóxica) y esta enzima lo limpia. "
            "Cuando trabaja lento, la cara se enrojece y esa toxina se acumula, multiplicando el riesgo de cáncer de esófago. "
            "Nunca tomes antiácidos ni antihistamínicos para 'tapar el rubor', porque ocultan el aviso sin limpiar la toxina."
        ),
        "pregunta_al_medico": "Doctor, tengo variante ALDH2: ¿además de evitar alcohol, dejamos anotado que la nitroglicerina sublingual puede tener menor efecto en mí?",
        "antecedente_corto": "Variante ALDH2 (sensibilidad al alcohol/acetaldehído; posible menor respuesta a nitroglicerina sublingual).",
    },
    "APOL1": {
        "nombre_claro": "Gen APOL1 (protección renal frente a presión alta y antiinflamatorios)",
        "como_funciona": (
            "Ciertas combinaciones en este gen hacen que los riñones sean más sensibles a la hipertensión y a la inflamación (salvo cuando coexiste una variante protectora llamada p.N264K). "
            "Mantener la presión arterial bien controlada, evitar antiinflamatorios de venta libre (ibuprofeno/naproxeno) y medir proteína en orina cada año protege los riñones."
        ),
        "pregunta_al_medico": "Doctor, ¿podemos incluir control anual de proteína (albúmina) en orina y revisar mi meta de presión arterial para cuidar mis riñones?",
        "antecedente_corto": "Perfil renal APOL1 (evitar ibuprofeno/naproxeno de venta libre; vigilar presión arterial y albúmina en orina).",
    },
    "LCT": {
        "nombre_claro": "Digestión de la lactosa (gen LCT)",
        "como_funciona": (
            "Es una característica digestiva completamente normal en la mayoría de los adultos del mundo: con los años el intestino produce menos enzima lactasa para digerir la leche entera, lo que puede dar gases o hinchazón."
        ),
        "pregunta_al_medico": "Doctor, si reduzco leche entera por molestias digestivas, ¿cómo aseguro suficiente calcio y vitamina D en mi alimentación?",
        "antecedente_corto": "Rasgo benigno de menor tolerancia a la lactosa (preferir yogur, quesos curados o lácteos sin lactosa manteniendo calcio).",
    },
    "HLA-B*57:01": {
        "nombre_claro": "Marcador inmunológico HLA-B*57:01 (seguridad con abacavir)",
        "como_funciona": (
            "Este marcador del sistema inmune identifica con enorme precisión quiénes tienen riesgo de una reacción de hipersensibilidad grave al medicamento antiviral abacavir. "
            "Cuando es positivo, evitar abacavir y usar otros tratamientos modernos elimina por completo este riesgo."
        ),
        "pregunta_al_medico": "Doctor, tengo marcador HLA-B*57:01 positivo: ¿lo dejamos anotado de por vida para evitar abacavir en cualquier esquema futuro?",
        "antecedente_corto": "ALERTA DE SEGURIDAD HLA-B*57:01: contraindicación absoluta de por vida para abacavir.",
    },
    "HLA-DQ2": {
        "nombre_claro": "Marcador HLA-DQ2 (herramienta de descarte de enfermedad celíaca)",
        "como_funciona": (
            "Aproximadamente 30–40 % de la población sana porta este marcador y jamás desarrollará enfermedad celíaca. "
            "Su valor médico real es al revés (valor predictivo negativo >99 %): si falta tanto HLA-DQ2 como HLA-DQ8, la enfermedad celíaca queda prácticamente descartada. "
            "Tenerlo positivo NO diagnostica celiaquía ni justifica retirar el gluten sin análisis de anticuerpos."
        ),
        "pregunta_al_medico": "Doctor, si tengo síntomas digestivos, ¿el examen apropiado para evaluar celiaquía son los anticuerpos en sangre (tTG-IgA) sin suspender antes el gluten?",
        "antecedente_corto": "Marcador HLA-DQ2 (solo útil para descarte por valor predictivo negativo; NO diagnostica celiaquía).",
    },
    "HLA-DQ8": {
        "nombre_claro": "Marcador HLA-DQ8 (herramienta de descarte de enfermedad celíaca)",
        "como_funciona": (
            "Muchas personas sanas portan este marcador sin desarrollar nunca enfermedad celíaca. Su utilidad clínica principal es descartarla (>99 % de probabilidad) cuando está ausente junto con HLA-DQ2. "
            "Nunca suspendas el gluten por este dato antes de hablar con tu médico."
        ),
        "pregunta_al_medico": "Doctor, si tengo molestias digestivas, ¿corresponde medir anticuerpos en sangre comiendo normal en lugar de guiarme solo por el marcador HLA?",
        "antecedente_corto": "Marcador HLA-DQ8 (solo útil para descarte por valor predictivo negativo; NO diagnostica celiaquía).",
    },
    "CYP2B6": {
        "nombre_claro": "Enzima del hígado CYP2B6 (sertralina y tratamientos antivirales)",
        "como_funciona": (
            "Esta enzima ayuda a eliminar del organismo medicamentos como la sertralina (antidepresivo frecuente) y el efavirenz. "
            "Cuando trabaja lento, el medicamento se acumula más en sangre y tu médico puede iniciar con dosis más bajas o elegir una alternativa mejor tolerada."
        ),
        "pregunta_al_medico": "Doctor, tengo actividad reducida en CYP2B6: ¿si necesito sertralina o medicamentos de esta vía conviene empezar con dosis más baja o elegir otra opción?",
        "antecedente_corto": "Variante en enzima CYP2B6 (ajustar dosis o elegir alternativa si se indica sertralina o efavirenz).",
    },
    "NAT2": {
        "nombre_claro": "Enzima NAT2 (velocidad de eliminación de hidralazina)",
        "como_funciona": (
            "Esta enzima desactiva medicamentos específicos como la hidralazina (usada en algunos casos de presión arterial alta o insuficiencia cardíaca). "
            "En quienes la tienen lenta ('acetiladores lentos'), dosis altas prolongadas pueden favorecer reacciones autoinmunes reversibles; ajustar el techo diario o elegir otro fármaco evita el problema."
        ),
        "pregunta_al_medico": "Doctor, soy acetilador lento en NAT2: ¿si alguna vez se considera hidralazina, preferimos otra opción o una dosis controlada?",
        "antecedente_corto": "Perfil NAT2 acetilador lento (ajustar dosis máxima o elegir alternativa si se considera hidralazina).",
    },
    "BCHE": {
        "nombre_claro": "Enzima BCHE (seguridad con relajantes musculares en anestesia)",
        "como_funciona": (
            "En el día a día no produce síntomas, pero en quirófano esta enzima desactiva rápidamente relajantes musculares como la succinilcolina y el mivacurio. "
            "Si falta o trabaja muy lento, el efecto del relajante dura horas de más; avisando antes al anestesiólogo se usa otro relajante totalmente seguro (como rocuronio)."
        ),
        "pregunta_al_medico": "Doctor / Anestesiólogo: tengo deficiencia en BCHE; ¿dejamos anotado evitar succinilcolina y mivacurio y usar rocuronio o cisatracurio en cualquier cirugía?",
        "antecedente_corto": "ALERTA DE ANESTESIA BCHE: evitar succinilcolina y mivacurio (usar rocuronio o cisatracurio).",
    },
    "CYP3A4": {
        "nombre_claro": "Enzima del hígado CYP3A4 (procesa quetiapina y numerosos fármacos)",
        "como_funciona": (
            "CYP3A4 es una de las principales enzimas del hígado para limpiar medicamentos. Cuando tiene actividad muy baja, fármacos como la quetiapina se acumulan mucho más en sangre y conviene iniciar con dosis mucho menores."
        ),
        "pregunta_al_medico": "Doctor, tengo actividad reducida en CYP3A4: ¿si necesito quetiapina u otros tratamientos de esta vía ajustamos la dosis inicial?",
        "antecedente_corto": "Actividad reducida en enzima CYP3A4 (reducir dosis inicial de quetiapina y revisar interacciones).",
    },
    "CFTR": {
        "nombre_claro": "Gen CFTR (elegibilidad para moduladores en fibrosis quística)",
        "como_funciona": (
            "En personas con diagnóstico médico confirmado de fibrosis quística, conocer la variante exacta de CFTR define qué terapias moduladoras dirigidas funcionan. "
            "En personas sanas portadoras de 1 copia, no produce enfermedad y solo tiene interés informativo si se planifica embarazo."
        ),
        "pregunta_al_medico": "Doctor, ¿este hallazgo en CFTR es solo un estado de portador sano o requiere evaluación especializada?",
        "antecedente_corto": "Variante en CFTR registrada (relevante para terapia dirigida solo ante diagnóstico de fibrosis quística o consejería reproductiva).",
    },
    "CYP4F2": {
        "nombre_claro": "Enzima CYP4F2 (ajuste fino de warfarina junto a VKORC1 y CYP2C9)",
        "como_funciona": (
            "Regula la eliminación de vitamina K en el hígado. Su variante *3 hace que necesites aproximadamente un 8–10 % más de warfarina; "
            "siempre se interpreta en conjunto con VKORC1 y CYP2C9 (nunca aislada)."
        ),
        "pregunta_al_medico": "Doctor, tengo CYP4F2*3: si alguna vez se calcula warfarina por algoritmo genético, ¿lo incluimos junto a VKORC1 y CYP2C9?",
        "antecedente_corto": "Variante modificadora CYP4F2*3 (se integra junto a VKORC1/CYP2C9 solo si se indica warfarina).",
    },
    "ADH1B": {
        "nombre_claro": "Enzima ADH1B (conversión rápida del alcohol)",
        "como_funciona": (
            "Convierte el alcohol en acetaldehído más rápido, lo que suele generar incomodidad temprana al beber y protege contra consumo excesivo; sin embargo, si bebes a pesar de las molestias, la exposición al acetaldehído irrita el esófago."
        ),
        "pregunta_al_medico": "Doctor, ¿qué límites de alcohol son más seguros para mi salud digestiva y cardiovascular?",
        "antecedente_corto": "Variante modificadora ADH1B en metabolismo del alcohol.",
    },
    "PROSTATE_MULTI": {
        "nombre_claro": "Riesgo acumulado multi-ancestría de cáncer de próstata",
        "como_funciona": (
            "Evalúa cientos de variantes genéticas calibradas para múltiples ancestrías (incluyendo población africana, latina, europea y asiática) para decidir junto al médico la edad más útil de iniciar controles prostáticos dirigidos."
        ),
        "pregunta_al_medico": "Doctor, con mi edad, mi ancestría y este riesgo acumulado, ¿me conviene empezar controles de antígeno prostático y resonancia dirigida o seguir el esquema estándar?",
        "antecedente_corto": "Riesgo acumulado multi-ancestría de próstata (conversar edad e intervalo de tamizaje urológico).",
    },
    "CRC": {
        "nombre_claro": "Riesgo acumulado de cáncer colorrectal (colon)",
        "como_funciona": (
            "Combina múltiples variantes comunes para orientar la importancia de no atrasar tus exámenes preventivos de colon (colonoscopía o sangre oculta en heces). "
            "Nunca reemplaza el tamizaje a partir de los 45 años ni el estudio familiar si hubo cáncer de colon joven en la familia."
        ),
        "pregunta_al_medico": "Doctor, considerando este riesgo acumulado y mis antecedentes familiares, ¿cuándo me corresponde mi próxima colonoscopía o prueba preventiva de colon?",
        "antecedente_corto": "Riesgo acumulado colorrectal (priorizar tamizaje preventivo oportuno desde los 45 años o antes si hay antecedentes).",
    },
    "AF": {
        "nombre_claro": "Riesgo acumulado de fibrilación auricular (arritmia cardíaca)",
        "como_funciona": (
            "Indica mayor sensibilidad del ritmo cardíaco frente a factores muy modificables: presión arterial alta, alcohol, sobrepeso y apnea del sueño. "
            "Reducir el alcohol y cuidar el peso y el sueño disminuyen drásticamente los episodios de arritmia."
        ),
        "pregunta_al_medico": "Doctor, ¿conviene controlar mi presión arterial, evaluar si ronco o tengo apnea del sueño y vigilar mi pulso en los chequeos?",
        "antecedente_corto": "Riesgo acumulado de fibrilación auricular (priorizar control de presión, alcohol, peso y sueño).",
    },
    "LDLR": {
        "nombre_claro": "Gen LDLR (colesterol familiar elevado desde joven)",
        "como_funciona": (
            "Este gen fabrica los 'receptores' del hígado que limpian el colesterol malo (LDL) de la sangre. Cuando una variante confirmada reduce esos receptores, el colesterol sube mucho incluso llevando buena dieta, "
            "y tratarlo temprano protege eficazmente las arterias y a los familiares directos."
        ),
        "pregunta_al_medico": "Doctor, con este hallazgo en LDLR, ¿cuál es mi meta de colesterol LDL, qué tratamiento temprano corresponde y cómo evaluamos a mis familiares directos?",
        "antecedente_corto": "Variante hereditaria en LDLR (hipercolesterolemia familiar; requiere control intensivo de colesterol y evaluación familiar).",
    },
    "APOB": {
        "nombre_claro": "Gen APOB (colesterol familiar elevado)",
        "como_funciona": (
            "Ayuda a que las partículas de colesterol malo (LDL) sean captadas y eliminadas por el hígado. Su confirmación médica permite iniciar tratamiento preventivo temprano y revisar el colesterol de familiares directos."
        ),
        "pregunta_al_medico": "Doctor, con este hallazgo en APOB, ¿qué meta de colesterol LDL me recomienda y conviene chequear a mis familiares directos?",
        "antecedente_corto": "Variante hereditaria en APOB (control intensivo de colesterol LDL y valoración familiar).",
    },
    "PCSK9": {
        "nombre_claro": "Gen PCSK9 (regulador de receptores de colesterol)",
        "como_funciona": (
            "Solo las variantes confirmadas que aceleran este gen (ganancia de función) elevan el colesterol familiar; las variantes opuestas son protectoras y no generan enfermedad."
        ),
        "pregunta_al_medico": "Doctor, ¿podemos revisar mi perfil de colesterol y confirmar si esta variante de PCSK9 requiere tratamiento preventivo?",
        "antecedente_corto": "Hallazgo en PCSK9 evaluado para control de colesterol.",
    },
    "MYBPC3": {
        "nombre_claro": "Gen MYBPC3 (salud del músculo cardíaco · miocardiopatía)",
        "como_funciona": (
            "Forma parte de la estructura que contrae el músculo del corazón. Una variante confirmada en laboratorio médico indica realizar controles periódicos con cardiología (electrocardiograma y ecocardiograma) y ofrecer estudio a familiares directos."
        ),
        "pregunta_al_medico": "Doctor, con este hallazgo en MYBPC3, ¿me deriva a cardiología para ecocardiograma, electrocardiograma y consejería familiar?",
        "antecedente_corto": "Variante en MYBPC3 (requiere seguimiento cardiológico con ecocardiograma y evaluación familiar si está confirmada).",
    },
    "MYH7": {
        "nombre_claro": "Gen MYH7 (salud del músculo cardíaco · miocardiopatía)",
        "como_funciona": (
            "Participa directamente en la fuerza de contracción del corazón. Confirmarlo en laboratorio médico permite chequeos cardiológicos preventivos a tiempo."
        ),
        "pregunta_al_medico": "Doctor, con este hallazgo en MYH7, ¿programamos evaluación cardiológica preventiva y estudio dirigido familiar?",
        "antecedente_corto": "Variante en MYH7 (seguimiento cardiológico preventivo si está confirmada en laboratorio médico).",
    },
    "KCNQ1": {
        "nombre_claro": "Gen KCNQ1 (ritmo eléctrico del corazón · QT largo)",
        "como_funciona": (
            "Regula canales eléctricos que recargan el latido cardíaco. Si se confirma en laboratorio médico, saberlo salva vidas: permite evitar medicamentos que alargan el intervalo QT, indicar betabloqueantes protectores y avisar a familiares."
        ),
        "pregunta_al_medico": "Doctor, tengo un hallazgo en KCNQ1: ¿hacemos un electrocardiograma y revisamos la lista de medicamentos que debo evitar?",
        "antecedente_corto": "Variante eléctrica cardíaca KCNQ1 (evaluar con cardiología y evitar fármacos que prolongan el intervalo QT).",
    },
    "KCNH2": {
        "nombre_claro": "Gen KCNH2 (ritmo eléctrico del corazón · QT largo)",
        "como_funciona": (
            "Regula un canal eléctrico esencial para recuperar el latido cardíaco. Confirmarlo permite prevenir arritmias evitando medicamentos que prolongan el QT y con seguimiento cardiológico."
        ),
        "pregunta_al_medico": "Doctor, con este hallazgo en KCNH2, ¿podemos realizar electrocardiograma y revisar cualquier medicamento que afecte el ritmo cardíaco?",
        "antecedente_corto": "Variante eléctrica cardíaca KCNH2 (seguimiento cardiológico y precaución con fármacos que prolongan el QT).",
    },
    "SCN5A": {
        "nombre_claro": "Gen SCN5A (ritmo eléctrico del corazón · Brugada / QT largo)",
        "como_funciona": (
            "Controla los canales de sodio del corazón. Si se confirma, el cardiólogo indica tratar rápidamente la fiebre alta y evitar medicamentos específicos listados en BrugadaDrugs/CredibleMeds."
        ),
        "pregunta_al_medico": "Doctor, con este hallazgo en SCN5A, ¿me deriva a cardiología para electrocardiograma y lista de medicamentos a evitar?",
        "antecedente_corto": "Variante eléctrica cardíaca SCN5A (evitar medicamentos desencadenantes y tratar fiebre precozmente si está confirmada).",
    },
    "TTN": {
        "nombre_claro": "Gen TTN (elasticidad del músculo cardíaco)",
        "como_funciona": (
            "Solo las variantes truncantes confirmadas en zonas críticas del corazón ('exones de alta expresión') aumentan el riesgo de debilidad del músculo cardíaco; las variantes comunes o fuera de esa zona no se consideran enfermedad."
        ),
        "pregunta_al_medico": "Doctor, ¿confirmamos si esta variante de TTN requiere ecocardiograma preventivo y seguimiento cardiológico?",
        "antecedente_corto": "Variante truncante cardíaca en TTN (seguimiento con cardiología si está confirmada).",
    },
    "LMNA": {
        "nombre_claro": "Gen LMNA (estructura celular y conducción eléctrica del corazón)",
        "como_funciona": (
            "Variantes cardíacas confirmadas en este gen justifican vigilancia estrecha con cardiología (electrocardiograma, Holter y ecocardiograma) para prevenir arritmias a tiempo."
        ),
        "pregunta_al_medico": "Doctor, con este hallazgo en LMNA, ¿coordinamos control con cardiología y evaluación familiar?",
        "antecedente_corto": "Variante cardíaca en LMNA (seguimiento especializado de conducción y función cardíaca).",
    },
    "TTR": {
        "nombre_claro": "Gen TTR (proteína transtiretina · amiloidosis hereditaria)",
        "como_funciona": (
            "Variantes confirmadas (como p.Val142Ile) pueden hacer que esta proteína se deposite lentamente en el corazón o nervios a partir de los 50–60 años. Hoy existen tratamientos específicos muy efectivos cuando se vigila a tiempo."
        ),
        "pregunta_al_medico": "Doctor, tengo una variante confirmada en TTR: ¿cuándo conviene iniciar vigilancia cardiológica y neurológica preventiva?",
        "antecedente_corto": "Variante hereditaria TTR (vigilancia preventiva cardiológica/neurológica; hoy existen terapias estabilizadoras).",
    },
    "ABCD1": {
        "nombre_claro": "Gen ABCD1 (metabolismo de ácidos grasos de cadena muy larga)",
        "como_funciona": (
            "Ubicado en el cromosoma X: en varones confirmados permite vigilar función suprarrenal y neurológica de forma temprana (con tratamientos preventivos); en mujeres con dos cromosomas X no se reporta como hallazgo secundario de rutina."
        ),
        "pregunta_al_medico": "Doctor, con este hallazgo confirmado en ABCD1, ¿me deriva a genética médica y endocrinología para vigilancia preventiva?",
        "antecedente_corto": "Variante confirmada en ABCD1 (seguimiento especializado endocrino y neurológico en varones).",
    },
    "CDH1": {
        "nombre_claro": "Gen CDH1 (evaluación oncológica según historia familiar)",
        "como_funciona": (
            "Aunque no forma parte de la lista de búsqueda incidental sin antecedentes, cuando existe historia familiar de cáncer gástrico difuso o lobulillar de mama su confirmación en laboratorio médico guía el seguimiento en unidad de alto riesgo."
        ),
        "pregunta_al_medico": "Doctor, con este hallazgo en CDH1, ¿lo revisamos junto con genética médica y mis antecedentes familiares?",
        "antecedente_corto": "Hallazgo en CDH1 (interpretar siempre junto a historia familiar en unidad de genética médica).",
    },
    "DPYD_DDI_PHENOCONVERSION": {
        "nombre_claro": "Bloqueo total de la enzima DPYD por antiviral brivudina",
        "como_funciona": (
            "La brivudina (usada para herpes zóster) apaga por completo y durante semanas la enzima DPYD aunque tus genes sean totalmente normales. "
            "Combinarla con quimioterapias como 5-fluorouracilo o capecitabina (incluso en crema) produce una toxicidad potencialmente mortal; deben separarse al menos 4 semanas."
        ),
        "pregunta_al_medico": "Doctor, estoy tomando o tomé brivudina recientemente: ¿confirmamos esperar al menos 4 semanas antes de cualquier quimioterapia con 5-fluorouracilo o capecitabina?",
        "antecedente_corto": "ALERTA DE INTERACCIÓN: brivudina bloquea DPYD (prohibido combinar con 5-fluorouracilo o capecitabina durante 4 semanas).",
    },
    "XO_THIOPURINE_DDI_PHENOCONVERSION": {
        "nombre_claro": "Interacción crítica entre alopurinol/febuxostat y azatioprina",
        "como_funciona": (
            "El alopurinol y el febuxostat (usados para la gota) bloquean la enzima que elimina la azatioprina y la 6-mercaptopurina. "
            "Juntos multiplican peligrosamente los niveles del inmunosupresor y pueden desplomar las defensas aunque tus genes TPMT y NUDT15 sean normales."
        ),
        "pregunta_al_medico": "Doctor, tomo alopurinol o febuxostat junto con azatioprina/6-mercaptopurina: ¿revisamos hoy mismo esta interacción y el ajuste urgente de dosis?",
        "antecedente_corto": "ALERTA DE INTERACCIÓN: alopurinol/febuxostat multiplican la toxicidad de azatioprina/6-mercaptopurina.",
    },
    "CYP3A4_DDI_PHENOCONVERSION": {
        "nombre_claro": "Bloqueo fuerte de la enzima CYP3A4 por un medicamento actual",
        "como_funciona": (
            "Medicamentos como Paxlovid (ritonavir), claritromicina o ketoconazol frenan bruscamente la principal enzima limpiadora del hígado (CYP3A4). "
            "Mientras los tomes, otras medicinas como simvastatina, anticoagulantes o quetiapina pueden acumularse demasiado."
        ),
        "pregunta_al_medico": "Doctor, estoy tomando un inhibidor fuerte de CYP3A4 (como Paxlovid o claritromicina): ¿debemos pausar o ajustar temporalmente alguna de mis medicinas crónicas?",
        "antecedente_corto": "Bloqueo temporal fuerte de CYP3A4 por medicación actual (revisar estatinas, anticoagulantes y otros fármacos).",
    },
    "CYP_STRONG_INDUCER_PHENOCONVERSION": {
        "nombre_claro": "Aceleración brusca del hígado por un medicamento inductor actual",
        "como_funciona": (
            "Medicamentos como rifampicina, carbamazepina, fenitoína o la hierba de San Juan aceleran el hígado y eliminan demasiado rápido otros tratamientos (anticoagulantes, anticonceptivos, inmunosupresores o antidepresivos), haciendo que pierdan efecto."
        ),
        "pregunta_al_medico": "Doctor, tomo un inductor hepático potente: ¿alguna de mis otras medicinas podría estar perdiendo efecto y necesita ajuste?",
        "antecedente_corto": "Inducción hepática activa por medicación actual (riesgo de pérdida de eficacia en otros fármacos).",
    },
}


# ---------------------------------------------------------------------------
# 2. Phenotype-Specific Personal Effects & Household Medication Families
# ---------------------------------------------------------------------------


def _detect_phenotype(cell: CubeActionCell) -> tuple[str, str]:
    """Return (eff_pheno, diplotype_or_variant) cleanly from provenance / passport / text."""
    prov = cell.provenance_detail or {}
    eff = str(prov.get("eff_pheno") or "").strip().upper()
    dip = str(prov.get("diplotype") or prov.get("genotype") or prov.get("variant") or "").strip()

    if not eff:
        badge = (cell.clinician_handover_block.passport_badge or "").upper()
        for tok in ("_PM", "_IM", "_UM", "_RM", "_NM"):
            if badge.endswith(tok):
                eff = tok[1:]
                break
    if not eff:
        txt = (cell.meaning_block.what_it_means_yes or "").upper()
        if "(PM)" in txt or " PM " in txt or "PM:" in txt or "*2/*2" in txt or "*2/*3" in txt:
            eff = "PM"
        elif "(IM)" in txt or " IM " in txt or "IM:" in txt or "*1/*2" in txt or "*1/*3" in txt:
            eff = "IM"
        elif "(UM)" in txt or " UM " in txt or "*17/*17" in txt:
            eff = "UM"
        elif "(RM)" in txt or "*1/*17" in txt:
            eff = "RM"
    return eff, dip


def _build_personalized_drug_profile(
    cell: CubeActionCell,
) -> tuple[dict[str, str] | None, list[dict[str, str]], str | None]:
    """Build (resumen_velocidad_tu_caso, medicamentos_afectados_detalle, plain_que_si_significa).

    Directly answers the patient's core question:
    - "In MY specific variant, do drugs NOT activate, activate LESS, or ACCUMULATE more?"
    - "Which everyday / popular medications belong to each family?"
    """
    gene = cell.gene_or_domain.strip().upper()
    ep = cell.credibility_verdict.epistemic_state
    if ep in {"INDETERMINATE_BLIND_SPOT", "SUPPRESSED_NON_ACTIONABLE", "VUS_UNCERTAIN_MONITOR", "VAULTED_CONDITIONAL"}:
        return None, [], None
    if cell.credibility_verdict.prov_subtype == "PROV_HIGH_FP_RARE_ARRAY":
        return None, [], None

    eff, dip = _detect_phenotype(cell)
    dip_txt = f" ({dip})" if dip else ""
    is_urgent = cell.alert_tier == "TIER_0_STAT"

    # ---- CYP2C19 ----
    if gene == "CYP2C19":
        if eff == "PM":
            speed = {
                "etiqueta_clara": "Actividad muy baja o casi nula (trabaja sumamente lento)",
                "explicacion_directa": (
                    "En tu caso concreto, esta enzima del hígado casi NO funciona. "
                    "Por eso, los medicamentos que necesitan 'encenderse' aquí prácticamente NO se activan, "
                    "mientras que los que ya entran activos se acumulan más tiempo en tu sangre."
                ),
                "ref_tecnica_pequena": f"CYP2C19{dip_txt} · Metabolizador lento/pobre (PM)",
            }
            meds = [
                {
                    "familia": "Antiplaquetarios para el corazón (tras infarto o stent)",
                    "ejemplos_conocidos": "Clopidogrel (conocido como Plavix o Iscover)",
                    "estado_corto": "Casi NO se activa",
                    "tono": "alerta",
                    "efecto_y_alternativa": (
                        "Al casi no activarse, prácticamente no protege tus arterias frente a coágulos. "
                        "Existen alternativas modernas que ya entran activas (como ticagrelor o prasugrel) que tu cardiólogo puede indicar."
                    ),
                },
                {
                    "familia": "Protectores del estómago (acidez, gastritis o reflujo)",
                    "ejemplos_conocidos": "Omeprazol, pantoprazol, esomeprazol, lansoprazol",
                    "estado_corto": "Se acumulan más en sangre",
                    "tono": "precaucion",
                    "efecto_y_alternativa": (
                        "Ya entran activos y tu hígado los limpia mucho más lento. Suelen hacer efecto fuerte, "
                        "pero si los tomas por meses o años conviene consultar a tu médico para reducir la dosis habitual a la mitad (50 %)."
                    ),
                },
                {
                    "familia": "Antidepresivos y tratamientos para la ansiedad",
                    "ejemplos_conocidos": "Escitalopram, citalopram, sertralina (y amitriptilina)",
                    "estado_corto": "Se acumulan más en sangre",
                    "tono": "precaucion",
                    "efecto_y_alternativa": (
                        "Permanecen más tiempo en el organismo y las dosis estándar pueden dar más efectos secundarios. "
                        "Tu médico suele iniciar con dosis menores o elegir opciones que no dependen de esta enzima (como desvenlafaxina)."
                    ),
                },
            ]
            plain_yes = (
                "Tu enzima CYP2C19 casi no tiene actividad: debes evitar clopidogrel (Plavix) porque prácticamente no se activa en tu cuerpo, "
                "y avisar a tu médico si tomas protectores gástricos (omeprazol/pantoprazol) a largo plazo o antidepresivos (escitalopram/sertralina) para ajustar la dosis."
            )
            if is_urgent:
                plain_yes = "ATENCIÓN HOY: " + plain_yes
            return speed, meds, plain_yes

        if eff in {"UM", "RM"}:
            speed = {
                "etiqueta_clara": "Actividad acelerada (trabaja más rápido de lo habitual)",
                "explicacion_directa": (
                    "En tu caso concreto, esta enzima del hígado trabaja más rápido de lo normal. "
                    "Los medicamentos que necesitan limpiarse por esta vía se eliminan demasiado rápido y pueden durar menos tiempo o hacer menos efecto con dosis habituales."
                ),
                "ref_tecnica_pequena": f"CYP2C19{dip_txt} · Metabolizador {'ultrarrápido (UM)' if eff == 'UM' else 'rápido (RM)'}",
            }
            meds = [
                {
                    "familia": "Antidepresivos y tratamientos para la ansiedad",
                    "ejemplos_conocidos": "Escitalopram, citalopram, sertralina",
                    "estado_corto": "Se eliminan demasiado rápido",
                    "tono": "alerta" if is_urgent else "precaucion",
                    "efecto_y_alternativa": (
                        "Tu cuerpo los despeja tan rápido que una dosis habitual puede quedarse corta y no aliviar bien tus síntomas. "
                        "Existen alternativas que no dependen de esta enzima (como desvenlafaxina) para valorar con tu médico."
                    ),
                },
                {
                    "familia": "Protectores del estómago (acidez, reflujo o H. pylori)",
                    "ejemplos_conocidos": "Omeprazol, pantoprazol, esomeprazol, lansoprazol",
                    "estado_corto": "Se eliminan más rápido",
                    "tono": "precaucion",
                    "efecto_y_alternativa": (
                        "Pueden durar menos horas protegiendo tu estómago; en tratamientos de gastritis o infección gástrica tu médico puede ajustar la dosis o cambiar de protector."
                    ),
                },
                {
                    "familia": "Antiplaquetarios para el corazón",
                    "ejemplos_conocidos": "Clopidogrel (Plavix)",
                    "estado_corto": "Se activa normalmente",
                    "tono": "seguro",
                    "efecto_y_alternativa": (
                        "A diferencia de quienes tienen la enzima lenta, en tu perfil el clopidogrel sí logra activarse adecuadamente."
                    ),
                },
            ]
            plain_yes = (
                "Tu enzima CYP2C19 trabaja más rápido de lo habitual: medicamentos como escitalopram, citalopram, sertralina o protectores gástricos (omeprazol/pantoprazol) "
                "se eliminan más rápido y pueden quedarse cortos en dosis estándar; si no notas buena respuesta, tu médico puede ajustar la dosis o cambiar a una alternativa."
            )
            return speed, meds, plain_yes

        # Default: IM (Metabolizador intermedio — e.g. *1/*2 in the user's screenshot!)
        speed = {
            "etiqueta_clara": "Velocidad reducida (trabaja aprox. a mitad de ritmo)",
            "explicacion_directa": (
                "Con tu resultado concreto, esta enzima NO está completamente apagada, pero trabaja aproximadamente a la mitad de la velocidad habitual. "
                "Eso genera dos efectos distintos según el medicamento: el clopidogrel se activa MENOS de lo necesario, "
                "mientras que los protectores del estómago y ciertos antidepresivos se limpian un poco más lento y permanecen más tiempo en sangre."
            ),
            "ref_tecnica_pequena": f"CYP2C19{dip_txt} · Metabolizador intermedio (IM)",
        }
        meds = [
            {
                "familia": "Antiplaquetarios para el corazón (tras infarto o stent)",
                "ejemplos_conocidos": "Clopidogrel (conocido popularmente como Plavix o Iscover)",
                "estado_corto": "Se activa MENOS de lo necesario",
                "tono": "alerta",
                "efecto_y_alternativa": (
                    "No queda totalmente en cero, pero el efecto protector es insuficiente si alguna vez te colocan un stent o sufres un evento cardíaco. "
                    "Por seguridad, las guías recomiendan evitar clopidogrel y usar alternativas modernas que ya entran activas (como ticagrelor o prasugrel)."
                ),
            },
            {
                "familia": "Protectores del estómago (acidez, gastritis o reflujo)",
                "ejemplos_conocidos": "Omeprazol, pantoprazol, esomeprazol, lansoprazol",
                "estado_corto": "Se eliminan un poco más lento (duran más)",
                "tono": "informativo",
                "efecto_y_alternativa": (
                    "Al contrario que el clopidogrel, estos medicamentos ya entran activos. Suelen controlar muy bien la acidez; "
                    "si los tomas durante muchos meses, pregunta a tu médico si conviene usar una dosis de mantenimiento más baja."
                ),
            },
            {
                "familia": "Antidepresivos y tratamientos para la ansiedad",
                "ejemplos_conocidos": "Escitalopram, citalopram, sertralina",
                "estado_corto": "Se eliminan ligeramente más lento",
                "tono": "informativo",
                "efecto_y_alternativa": (
                    "En la mayoría de los casos se toleran bien a dosis habituales, pero si notas somnolencia o efectos secundarios molestos "
                    "conviene avisar a tu médico porque tu cuerpo tarda un poco más en eliminarlos."
                ),
            },
        ]
        plain_yes = (
            "Tu enzima del hígado CYP2C19 trabaja a velocidad reducida (aprox. a la mitad): si alguna vez necesitas un antiplaquetario por un problema cardíaco o un stent, "
            "conviene evitar clopidogrel (Plavix) porque se activa menos y elegir una alternativa directa. Además, avisa a tu médico si tomas protectores gástricos (como omeprazol o pantoprazol) "
            "o antidepresivos comunes (como escitalopram o sertralina)."
        )
        if is_urgent:
            plain_yes = "REVISIÓN PRIORITARIA HOY: " + plain_yes
        return speed, meds, plain_yes

    # ---- CYP2D6 & CYP2D6 DDI Phenoconversion ----
    if gene in {"CYP2D6", "CYP2D6_DDI_PHENOCONVERSION"}:
        is_ddi = gene == "CYP2D6_DDI_PHENOCONVERSION"
        ddi_sources = (cell.provenance_detail or {}).get("ddi_sources") or []
        ddi_names = ", ".join(str(s).split("(")[0] for s in ddi_sources) if ddi_sources else "un medicamento actual"

        if is_ddi or eff == "PM":
            speed = {
                "etiqueta_clara": (
                    f"Bloqueada temporalmente por {ddi_names}"
                    if is_ddi
                    else "Actividad muy baja o casi nula (casi no funciona)"
                ),
                "explicacion_directa": (
                    f"Mientras tomes {ddi_names}, tu enzima CYP2D6 queda temporalmente bloqueada: "
                    "analgésicos como codeína o tramadol prácticamente NO se activan (no quitan el dolor), "
                    "mientras que otros medicamentos del corazón o del ánimo se acumulan más en sangre."
                    if is_ddi
                    else "Tu enzima CYP2D6 casi no funciona: los analgésicos que dependen de ella para activarse (codeína, tramadol) prácticamente NO aliviarán tu dolor, y otros medicamentos pueden acumularse."
                ),
                "ref_tecnica_pequena": (
                    f"Fenoconversión activa sobre CYP2D6 ({ddi_names})"
                    if is_ddi
                    else f"CYP2D6{dip_txt} · Metabolizador lento/pobre (PM)"
                ),
            }
            meds = [
                {
                    "familia": "Analgésicos fuertes para dolor moderado o intenso",
                    "ejemplos_conocidos": "Codeína (en jarabes para la tos o combinada con paracetamol) y Tramadol (Tramal, Zaldiar)",
                    "estado_corto": "Casi NO se activan (no alivian)",
                    "tono": "alerta",
                    "efecto_y_alternativa": (
                        "Necesitan esta enzima para convertirse en analgésico activo. En tu caso prácticamente no quitan el dolor; "
                        "tu médico puede indicar opciones directas que no dependen de CYP2D6."
                    ),
                },
                {
                    "familia": "Tratamiento hormonal en cáncer de mama",
                    "ejemplos_conocidos": "Tamoxifeno",
                    "estado_corto": "Casi NO se activa",
                    "tono": "alerta",
                    "efecto_y_alternativa": (
                        "Al activarse muy poco, ofrece menor protección. El oncólogo suele preferir alternativas eficaces (como anastrozol o letrozol)."
                    ),
                },
                {
                    "familia": "Corazón, presión y antidepresivos clásicos",
                    "ejemplos_conocidos": "Metoprolol (presión/pulso), amitriptilina, nortriptilina",
                    "estado_corto": "Se acumulan más en sangre",
                    "tono": "precaucion",
                    "efecto_y_alternativa": (
                        "Tu cuerpo los elimina más lento, por lo que pueden bajar demasiado el pulso o causar mareos y somnolencia. Conviene ajustar dosis o elegir opciones como desvenlafaxina (en ánimo)."
                    ),
                },
            ]
            plain_yes = (
                f"Mientras tomas {ddi_names}, tu enzima CYP2D6 está bloqueada temporalmente: evita codeína y tramadol (no se activan y no te quitarán el dolor) y revisa con tu médico cualquier medicamento nuevo del corazón o del ánimo."
                if is_ddi
                else "Tu enzima CYP2D6 tiene actividad muy baja: analgésicos como codeína y tramadol casi no se activan (no alivian bien), tamoxifeno pierde eficacia y fármacos como metoprolol o amitriptilina pueden acumularse."
            )
            return speed, meds, plain_yes

        if eff == "UM":
            speed = {
                "etiqueta_clara": "Actividad acelerada (convierte demasiado rápido)",
                "explicacion_directa": (
                    "Tu enzima CYP2D6 trabaja más rápido de lo habitual: con codeína o tramadol produce demasiada sustancia activa de golpe (riesgo de somnolencia intensa o sobredosis con dosis normales)."
                ),
                "ref_tecnica_pequena": f"CYP2D6{dip_txt} · Metabolizador ultrarrápido (UM)",
            }
            meds = [
                {
                    "familia": "Analgésicos fuertes para el dolor y la tos",
                    "ejemplos_conocidos": "Codeína y Tramadol (Tramal, Zaldiar)",
                    "estado_corto": "Se activan DEMASIADO rápido (riesgo toxicidad)",
                    "tono": "alerta",
                    "efecto_y_alternativa": (
                        "Con dosis habituales pueden provocar sedación profunda o dificultad para respirar. Evítalos y pide a tu médico un analgésico alternativo seguro."
                    ),
                },
            ]
            return speed, meds, "Evita codeína y tramadol: tu cuerpo los activa demasiado rápido y una dosis común puede resultar excesiva."

        speed = {
            "etiqueta_clara": "Velocidad reducida (trabaja más lento de lo habitual)",
            "explicacion_directa": (
                "Tu enzima CYP2D6 trabaja a menor velocidad: analgésicos como codeína o tramadol se activan menos (alivian poco el dolor) y algunos fármacos del corazón o antidepresivos pueden acumularse ligeramente."
            ),
            "ref_tecnica_pequena": f"CYP2D6{dip_txt} · Metabolizador intermedio (IM)",
        }
        meds = [
            {
                "familia": "Analgésicos fuertes para el dolor",
                "ejemplos_conocidos": "Codeína y Tramadol (Tramal, Zaldiar)",
                "estado_corto": "Se activan MENOS",
                "tono": "precaucion",
                "efecto_y_alternativa": "Pueden aliviar peor el dolor; tu médico puede elegir analgésicos que funcionen de manera directa.",
            },
            {
                "familia": "Tratamiento hormonal mamario y corazón",
                "ejemplos_conocidos": "Tamoxifeno · Metoprolol · Amitriptilina",
                "estado_corto": "Menor activación o eliminación más lenta",
                "tono": "precaucion",
                "efecto_y_alternativa": "Avisa a tu médico para ajustar dosis o preferir alternativas más predecibles.",
            },
        ]
        return speed, meds, "Tu enzima CYP2D6 trabaja más lento: codeína, tramadol y tamoxifeno se activan menos, y fármacos como metoprolol o amitriptilina pueden necesitar ajuste de dosis."

    # ---- VKORC1 & CYP2C9 ----
    if gene in {"VKORC1", "CYP2C9"}:
        is_vkorc1 = gene == "VKORC1"
        speed = {
            "etiqueta_clara": (
                "Alta sensibilidad a anticoagulantes clásicos"
                if is_vkorc1
                else ("Eliminación muy lenta" if eff == "PM" else "Eliminación más lenta de lo habitual")
            ),
            "explicacion_directa": (
                "Tu cuerpo responde con mucha mayor sensibilidad a los anticoagulantes clásicos (warfarina / acenocumarol): una dosis habitual de inicio resulta excesiva y facilita sangrados."
                if is_vkorc1
                else "Tu hígado tarda más en limpiar de tu sangre los antiinflamatorios comunes (ibuprofeno, naproxeno, celecoxib) y la warfarina, por lo que se acumulan más tiempo y aumentan el riesgo de sangrado o irritación renal."
            ),
            "ref_tecnica_pequena": f"{gene}{dip_txt}",
        }
        meds = [
            {
                "familia": "Anticoagulantes clásicos (para evitar coágulos o arritmias)",
                "ejemplos_conocidos": "Warfarina (Coumadin) y Acenocumarol (Sintrom)",
                "estado_corto": "Efecto mucho más fuerte (riesgo sangrado)" if is_vkorc1 else "Se eliminan más lento (se acumulan)",
                "tono": "alerta",
                "efecto_y_alternativa": (
                    "Si necesitas anticoagulación por una arritmia común (sin válvula mecánica), hoy los médicos suelen preferir anticoagulantes modernos orales (como apixabán o edoxabán) que reducen a la mitad el sangrado cerebral. Si warfarina fuera obligatoria, se inicia con una dosis mucho más baja y control estricto."
                ),
            },
        ]
        if not is_vkorc1:
            meds.append(
                {
                    "familia": "Antiinflamatorios muy populares (dolor, fiebre, articulaciones)",
                    "ejemplos_conocidos": "Ibuprofeno (Advil, Actron, Motrin), naproxeno (Apronax, Flanax), celecoxib (Celebrex), meloxicam",
                    "estado_corto": "Se eliminan más lento (se acumulan)",
                    "tono": "alerta" if is_urgent else "precaucion",
                    "efecto_y_alternativa": (
                        "Permanecen más tiempo en sangre y suben el riesgo de gastritis, úlcera, sangrado o sobrecarga renal (especialmente si tomas anticoagulantes). "
                        "Consulta a tu médico por alternativas como paracetamol o geles tópicos."
                    ),
                }
            )
        plain_yes = (
            "Tu organismo es muy sensible a la warfarina y al acenocumarol (Sintrom): si necesitas un anticoagulante, pregunta a tu médico por anticoagulantes modernos más seguros (como apixabán) o por una dosis inicial reducida."
            if is_vkorc1
            else "Tu hígado limpia más lento la warfarina y antiinflamatorios muy comunes (ibuprofeno, naproxeno, celecoxib, meloxicam): se acumulan más en sangre y aumentan el riesgo de sangrado o daño renal. Evita automedicarte con antiinflamatorios."
        )
        return speed, meds, plain_yes

    # ---- SLCO1B1 & ABCG2 (Statins) ----
    if gene in {"SLCO1B1", "ABCG2"}:
        is_slco = gene == "SLCO1B1"
        speed = {
            "etiqueta_clara": "Entrada o limpieza más lenta del medicamento para el colesterol",
            "explicacion_directa": (
                "La puerta que introduce la simvastatina al hígado trabaja más lento: el medicamento queda circulando de más en sangre y llega más a los músculos, favoreciendo dolores o calambres en dosis altas."
                if is_slco
                else "Tu cuerpo absorbe más y elimina más lento la rosuvastatina: sus niveles en sangre pueden duplicarse, aumentando la probabilidad de dolor muscular en dosis altas."
            ),
            "ref_tecnica_pequena": f"{gene}{dip_txt}",
        }
        meds = [
            {
                "familia": "Medicamentos para bajar el colesterol (estatinas)",
                "ejemplos_conocidos": (
                    "Simvastatina (Zocor) — especialmente en dosis altas de 40 mg"
                    if is_slco
                    else "Rosuvastatina (Crestor) — especialmente en dosis altas de 40 mg"
                ),
                "estado_corto": "Se acumula más en sangre y músculos",
                "tono": "alerta" if is_urgent else "precaucion",
                "efecto_y_alternativa": (
                    "No significa que no puedas bajar el colesterol: cambiar a atorvastatina (Lipitor) o ajustar la dosis combinándola con ezetimiba protege igual tu corazón sin dolor muscular."
                ),
            }
        ]
        plain_yes = (
            "Con esta variante la simvastatina en dosis altas se acumula más en los músculos y puede causar dolor muscular: tu médico puede elegir atorvastatina o ajustar la dosis sin perder protección cardíaca."
            if is_slco
            else "Con esta variante la rosuvastatina en dosis altas (40 mg) se acumula casi al doble en sangre y puede provocar dolores musculares: tu médico puede cambiar a atorvastatina o bajar a dosis moderada con ezetimiba."
        )
        return speed, meds, plain_yes

    # ---- HLA-* (Skin allergic reactions, Abacavir, or Celiac NPV) ----
    if gene.startswith("HLA"):
        if "DQ2" in gene or "DQ8" in gene:
            speed = {
                "etiqueta_clara": "Solo sirve para descartar celiaquía si es negativo (>99 %)",
                "explicacion_directa": (
                    "Tener este marcador positivo NO significa que seas celíaco/a (lo tiene hasta 30–40 % de la población sana). "
                    "Nunca suspendas el gluten por este dato sin hablar con tu médico y hacer los anticuerpos en sangre."
                ),
                "ref_tecnica_pequena": f"Marcador {gene} · Valor predictivo negativo",
            }
            plain_yes = (
                f"El marcador {gene} por sí solo NO diagnostica enfermedad celíaca. Si tienes síntomas digestivos, consulta a tu médico para medir anticuerpos (tTG-IgA) comiendo normal."
            )
            return speed, [], plain_yes

        is_abacavir = "57:01" in gene or "57:01" in dip
        is_allopurinol = "58:01" in gene or "58:01" in dip
        speed = {
            "etiqueta_clara": (
                "Contraindicación absoluta de por vida para abacavir"
                if is_abacavir
                else "Alerta de reacción alérgica grave en piel ante un grupo específico"
            ),
            "explicacion_directa": (
                "Este marcador del sistema inmune predice una reacción de hipersensibilidad potencialmente grave si recibes abacavir. Evitarlo y usar alternativas modernas elimina por completo el riesgo."
                if is_abacavir
                else "Este marcador del sistema inmune indica que ciertos medicamentos muy concretos pueden desencadenar una reacción severa en la piel y mucosas. Evitarlos y elegir alternativas seguras elimina por completo ese riesgo."
            ),
            "ref_tecnica_pequena": f"Marcador inmune {gene}",
        }
        if is_abacavir:
            meds = [
                {
                    "familia": "Tratamiento antirretroviral (VIH)",
                    "ejemplos_conocidos": "Abacavir (Ziagen, Triumeq, Kivexa)",
                    "estado_corto": "PROHIBIDO de por vida (reacción grave)",
                    "tono": "alerta",
                    "efecto_y_alternativa": (
                        "Contraindicación absoluta. Existen esquemas modernos igual de efectivos sin abacavir (como combinaciones con tenofovir alafenamida y dolutegravir o bictegravir)."
                    ),
                }
            ]
            plain_yes = "Debes evitar el medicamento abacavir (Ziagen/Triumeq) de por vida por alto riesgo de reacción grave de hipersensibilidad. Existen alternativas modernas seguras."
        elif is_allopurinol:
            meds = [
                {
                    "familia": "Tratamiento para la gota y el ácido úrico alto",
                    "ejemplos_conocidos": "Alopurinol (Zyloprim)",
                    "estado_corto": "Riesgo de alergia grave en piel",
                    "tono": "alerta",
                    "efecto_y_alternativa": (
                        "Debe evitarse. Tu médico evaluará alternativas seguras según tu corazón y tus riñones (como febuxostat o medicamentos que ayudan a eliminar ácido úrico por orina)."
                    ),
                }
            ]
            plain_yes = "Debes evitar el alopurinol (usado para la gota y el ácido úrico) por riesgo de una reacción alérgica grave en la piel. Tu médico tiene alternativas seguras."
        else:
            meds = [
                {
                    "familia": "Medicamentos para epilepsia o dolor nervioso (ej. neuralgia)",
                    "ejemplos_conocidos": "Carbamazepina (Tegretol), oxcarbazepina (Trileptal), fenitoína (Epamin) y lamotrigina",
                    "estado_corto": "Riesgo de alergia grave en piel",
                    "tono": "alerta",
                    "efecto_y_alternativa": (
                        "Deben evitarse (incluyendo lamotrigina por advertencia FDA). Existen alternativas modernas seguras para tu perfil (como levetiracetam o lacosamida en epilepsia, y pregabalina o gabapentina en dolor nervioso)."
                    ),
                }
            ]
            plain_yes = "Debes evitar carbamazepina (Tegretol), oxcarbazepina, fenitoína y lamotrigina por riesgo de una reacción alérgica severa en la piel. Existen alternativas seguras como levetiracetam, lacosamida o pregabalina."
        return speed, meds, plain_yes

    # ---- DPYD ----
    if gene == "DPYD":
        speed = {
            "etiqueta_clara": "Eliminación muy lenta o reducida de quimioterapias específicas",
            "explicacion_directa": (
                "Tu organismo limpia mucho más lento un grupo específico de medicamentos oncológicos: si se administra la dosis completa estándar, se acumulan y causan toxicidad severa."
            ),
            "ref_tecnica_pequena": f"DPYD{dip_txt} · {eff or 'Actividad reducida'}",
        }
        meds = [
            {
                "familia": "Quimioterapias (fluoropirimidinas)",
                "ejemplos_conocidos": "5-fluorouracilo y Capecitabina (Xeloda)",
                "estado_corto": "Casi NO se eliminan" if eff == "PM" else "Se eliminan a mitad de velocidad",
                "tono": "alerta",
                "efecto_y_alternativa": (
                    "Si alguna vez necesitas tratamiento oncológico, tu oncólogo reducirá la dosis inicial a la mitad o elegirá otro esquema seguro (confirmándolo primero en laboratorio médico)."
                ),
            }
        ]
        return speed, meds, None

    # ---- UGT1A1 ----
    if gene == "UGT1A1":
        speed = {
            "etiqueta_clara": "Eliminación más lenta por vía hepática UGT1A1",
            "explicacion_directa": (
                "Tu hígado limpia más lento tanto la bilirrubina natural (algo benigno) como un medicamento oncológico específico llamado irinotecán, que se acumula más en tu sangre si no se ajusta la dosis."
            ),
            "ref_tecnica_pequena": f"UGT1A1{dip_txt} · {eff or 'Actividad reducida'}",
        }
        meds = [
            {
                "familia": "Quimioterapia oncológica",
                "ejemplos_conocidos": "Irinotecán (Camptosar)",
                "estado_corto": "Se elimina más lento (se acumula)",
                "tono": "alerta" if is_urgent else "precaucion",
                "efecto_y_alternativa": (
                    "Si alguna vez requieres este tratamiento, el oncólogo inicia con una dosis más baja (al 70 %) o elige una alternativa si el hígado está debilitado."
                ),
            }
        ]
        return speed, meds, None

    # ---- NUDT15 / TPMT ----
    if gene in {"NUDT15", "TPMT"}:
        speed = {
            "etiqueta_clara": "Eliminación muy lenta de inmunosupresores específicos",
            "explicacion_directa": (
                "Tu cuerpo tarda mucho más en desactivar un grupo puntual de medicamentos para las defensas: al acumularse pueden bajar bruscamente tus glóbulos blancos."
            ),
            "ref_tecnica_pequena": f"{gene}{dip_txt}",
        }
        meds = [
            {
                "familia": "Inmunosupresores (enfermedad de Crohn, lupus, trasplantes)",
                "ejemplos_conocidos": "Azatioprina (Imuran) y 6-mercaptopurina",
                "estado_corto": "Se acumulan (bajan defensas)",
                "tono": "alerta",
                "efecto_y_alternativa": "Tu médico puede elegir alternativas seguras que no dependen de esta vía (como metotrexato o terapias biológicas).",
            }
        ]
        return speed, meds, "Evitar azatioprina (Imuran) y 6-mercaptopurina por riesgo alto de bajada severa de defensas; existen alternativas seguras como metotrexato o tratamientos biológicos."

    # ---- MT-RNR1 ----
    if gene == "MT-RNR1":
        speed = {
            "etiqueta_clara": "Oído interno muy sensible a 1 familia puntual de antibióticos",
            "explicacion_directa": "Una sola dosis de antibióticos aminoglucósidos puede dañar tu audición de forma permanente, pero todos los demás grupos de antibióticos habituales son seguros.",
            "ref_tecnica_pequena": "Gen mitocondrial MT-RNR1",
        }
        meds = [
            {
                "familia": "Antibióticos hospitalarios y algunas gotas de oído",
                "ejemplos_conocidos": "Gentamicina, amikacina, tobramicina, neomicina",
                "estado_corto": "Riesgo permanente para el oído",
                "tono": "alerta",
                "efecto_y_alternativa": "Avisa siempre antes de recibir antibióticos intravenosos o gotas óticas; existen muchas alternativas seguras (penicilinas, cefalosporinas, macrólidos).",
            }
        ]
        return speed, meds, None

    # ---- RYR1 / CACNA1S ----
    if gene in {"RYR1", "CACNA1S"}:
        speed = {
            "etiqueta_clara": "Alerta de quirófano (anestesia general)",
            "explicacion_directa": "Solo importa al entrar a cirugía: ciertos gases anestésicos inhalados pueden provocar una reacción grave, pero la anestesia intravenosa común es 100 % segura.",
            "ref_tecnica_pequena": f"Gen {gene}",
        }
        meds = [
            {
                "familia": "Anestesia general en cirugías",
                "ejemplos_conocidos": "Gases inhalados (sevoflurano, desflurano, isoflurano) y succinilcolina",
                "estado_corto": "Evitar en quirófano",
                "tono": "alerta",
                "efecto_y_alternativa": "Avisando antes de operarte, el anestesiólogo usa anestesia intravenosa segura (propofol) sin ningún problema.",
            }
        ]
        return speed, meds, None

    # ---- F5 / F2 ----
    if gene in {"F5", "F2"}:
        speed = {
            "etiqueta_clara": "Mayor riesgo de coágulos solo si usas hormonas con estrógeno",
            "explicacion_directa": "Combinar esta variante con estrógenos multiplica el riesgo de coágulos en piernas o pulmones; cambiando a un método sin estrógenos ese riesgo extra desaparece.",
            "ref_tecnica_pequena": "Factor V Leiden / Protrombina",
        }
        meds = [
            {
                "familia": "Anticonceptivos y terapia hormonal de la menopausia",
                "ejemplos_conocidos": "Pastillas anticonceptivas combinadas, parches o anillos con estrógeno y estrógenos orales",
                "estado_corto": "Multiplican el riesgo de coágulos",
                "tono": "alerta",
                "efecto_y_alternativa": "Métodos libres de estrógenos (DIU hormonal o de cobre, o pastillas de solo progestágeno) son alternativas seguras para conversar con tu médico.",
            }
        ]
        return speed, meds, None

    # ---- G6PD ----
    if gene == "G6PD":
        speed = {
            "etiqueta_clara": "Glóbulos rojos sensibles a alimentos/fármacos oxidativos + ajuste en examen de diabetes",
            "explicacion_directa": "Llevando una vida normal sin estos pocos disparadores no da síntomas diarios; además conviene elegir el análisis correcto para medir tu azúcar en sangre.",
            "ref_tecnica_pequena": f"G6PD{dip_txt}",
        }
        meds = [
            {
                "familia": "Alimentos y medicamentos oxidativos específicos",
                "ejemplos_conocidos": "Habas · Primaquina (malaria), dapsona, rasburicasa, azul de metileno",
                "estado_corto": "Pueden romper glóbulos rojos",
                "tono": "alerta",
                "efecto_y_alternativa": "Evítalos. Tranquilidad útil: el paracetamol habitual y la aspirina en dosis bajas del corazón suelen ser seguros cuando los indica tu médico.",
            },
            {
                "familia": "Exámenes de sangre para vigilar el azúcar (diabetes)",
                "ejemplos_conocidos": "Hemoglobina glicosilada (HbA1c)",
                "estado_corto": "Puede dar un valor falsamente bajo",
                "tono": "precaucion",
                "efecto_y_alternativa": "Pide a tu médico usar glucosa en ayunas, curva de glucosa o fructosamina para no pasar por alto azúcar elevada.",
            },
        ]
        return speed, meds, None

    # ---- CYP3A5 ----
    if gene == "CYP3A5":
        is_non_expresser = eff == "NON_EXPRESSER" or ("*3/*3" in dip and "*1" not in dip)
        if is_non_expresser:
            speed = {
                "etiqueta_clara": "Perfil habitual (no expresor): dosis estándar de tacrolimus",
                "explicacion_directa": (
                    "En tu perfil la enzima CYP3A5 no se expresa (es el patrón más común en población europea y latinoamericana). "
                    "Si alguna vez necesitaras tacrolimus, se usa la dosis estándar habitual — NUNCA se duplica."
                ),
                "ref_tecnica_pequena": f"CYP3A5{dip_txt} · No expresor (dosis estándar)",
            }
            meds = [
                {
                    "familia": "Medicamento para proteger órganos trasplantados",
                    "ejemplos_conocidos": "Tacrolimus (Prograf)",
                    "estado_corto": "Dosis estándar habitual (no aumentar)",
                    "tono": "seguro",
                    "efecto_y_alternativa": "Si alguna vez lo requieres, tu médico emplea la dosis inicial estándar y ajusta por análisis de sangre.",
                }
            ]
            return speed, meds, "En tu perfil CYP3A5 no expresor, si alguna vez necesitaras tacrolimus corresponde la dosis estándar habitual (no aumentarla)."

        speed = {
            "etiqueta_clara": "Eliminación más rápida de tacrolimus (trasplantes)",
            "explicacion_directa": "Tu hígado limpia más rápido el medicamento tacrolimus (usado en trasplantes de órganos), por lo que un especialista ajustaría la dosis inicial hacia arriba (1,5–2×) si alguna vez fuera necesario.",
            "ref_tecnica_pequena": f"CYP3A5{dip_txt} · Expresor",
        }
        meds = [
            {
                "familia": "Medicamento para proteger órganos trasplantados",
                "ejemplos_conocidos": "Tacrolimus (Prograf)",
                "estado_corto": "Se elimina más rápido",
                "tono": "informativo",
                "efecto_y_alternativa": "Dato útil de pasaporte para el equipo de trasplante si alguna vez lo requieres.",
            }
        ]
        return speed, meds, None

    # ---- CYP2B6 / NAT2 / BCHE / CYP3A4 ----
    if gene == "CYP2B6":
        speed = {
            "etiqueta_clara": "Eliminación más lenta por vía CYP2B6",
            "explicacion_directa": "Tu hígado elimina más lento medicamentos como la sertralina y el efavirenz, que pueden acumularse más en sangre con dosis estándar.",
            "ref_tecnica_pequena": f"CYP2B6{dip_txt} · {eff or 'Actividad reducida'}",
        }
        meds = [
            {
                "familia": "Antidepresivos y antivirales específicos",
                "ejemplos_conocidos": "Sertralina (Zoloft) · Efavirenz",
                "estado_corto": "Se eliminan más lento (ajustar dosis)",
                "tono": "alerta" if is_urgent else "precaucion",
                "efecto_y_alternativa": "Tu médico puede iniciar con una dosis más baja y gradual, o preferir alternativas que no dependan de esta vía.",
            }
        ]
        return speed, meds, None

    if gene == "NAT2":
        speed = {
            "etiqueta_clara": "Eliminación lenta por enzima NAT2 (acetilador lento)",
            "explicacion_directa": "Tu cuerpo procesa más lento la hidralazina, aumentando la probabilidad de efectos secundarios si se usan dosis altas prolongadas.",
            "ref_tecnica_pequena": f"NAT2{dip_txt} · Acetilador lento",
        }
        meds = [
            {
                "familia": "Tratamiento de presión alta / corazón",
                "ejemplos_conocidos": "Hidralazina",
                "estado_corto": "Se acumula más (limitar dosis o cambiar)",
                "tono": "alerta" if is_urgent else "precaucion",
                "efecto_y_alternativa": "Tu médico puede elegir otro antihipertensivo habitual o limitar la dosis diaria.",
            }
        ]
        return speed, meds, None

    if gene == "BCHE":
        speed = {
            "etiqueta_clara": "Alerta de quirófano (relajantes musculares en anestesia)",
            "explicacion_directa": "En cirugías, relajantes como succinilcolina o mivacurio duran horas de más en tu organismo; existen relajantes modernos (rocuronio/cisatracurio) totalmente seguros.",
            "ref_tecnica_pequena": f"BCHE{dip_txt}",
        }
        meds = [
            {
                "familia": "Relajantes musculares en anestesia general",
                "ejemplos_conocidos": "Succinilcolina y mivacurio",
                "estado_corto": "Evitar en quirófano",
                "tono": "alerta",
                "efecto_y_alternativa": "Avisando antes al anestesiólogo se usa rocuronio o cisatracurio con total seguridad.",
            }
        ]
        return speed, meds, None

    if gene == "CYP3A4":
        speed = {
            "etiqueta_clara": "Actividad muy reducida de la enzima hepática CYP3A4",
            "explicacion_directa": "Medicamentos que dependen mucho de esta vía (como la quetiapina) se acumulan más y requieren dosis iniciales reducidas.",
            "ref_tecnica_pequena": f"CYP3A4{dip_txt} · {eff or 'Actividad reducida'}",
        }
        meds = [
            {
                "familia": "Antipsicóticos / sueño y tratamientos de vía CYP3A4",
                "ejemplos_conocidos": "Quetiapina (Seroquel)",
                "estado_corto": "Se acumula mucho más (reducir dosis)",
                "tono": "alerta" if is_urgent else "precaucion",
                "efecto_y_alternativa": "Tu médico suele iniciar al 30 % de la dosis habitual o elegir una alternativa segura.",
            }
        ]
        return speed, meds, None

    return None, [], None


# ---------------------------------------------------------------------------
# 3. Full Plain-Spanish Text Humanizer (Removes Clinical Shorthand for Patients)
# ---------------------------------------------------------------------------

_JARGON_REPLACEMENTS: list[tuple[str, str]] = [
    (r"\bSTAT_CLOPIDOGREL_SWITCH\b", "Cambio prioritario de clopidogrel"),
    (r"\bSTAT_WARFARIN_TO_DOAC_GATE\b", "Preferir anticoagulante moderno oral"),
    (r"\bSTAT_WARFARIN_IWPC_LOW_DOSE\b", "Iniciar warfarina con dosis reducida guiada"),
    (r"\bSTAT_NSAID_STOP\b", "Evitar antiinflamatorio oral hoy"),
    (r"\bSTAT_ROSUVASTATIN_SWITCH\b", "Revisar cambio de rosuvastatina"),
    (r"\bSTAT_SIMVASTATIN_STOP\b", "Revisar cambio de simvastatina"),
    (r"\bSTAT_THIOPURINE_STOP\b", "Evitar azatioprina hoy"),
    (r"\bSTAT_AROMATIC_CLASS_BLOCK\b", "Evitar carbamazepina y anticonvulsivos emparentados"),
    (r"\bSTAT_CBZ_STOP\b", "Evitar carbamazepina"),
    (r"\bSTAT_ALLOPURINOL_STOP\b", "Evitar alopurinol"),
    (r"\bSTAT_IRINOTECAN_CONTRAINDICATED\b", "Evitar irinotecán"),
    (r"\bSTAT_IRINOTECAN_REDUCE_70PCT\b", "Ajustar dosis inicial de irinotecán"),
    (r"\bSTAT_FLUOROPYRIMIDINE_GUARD\b", "Ajustar quimioterapia antes de iniciar"),
    (r"\bSTAT_TAMOXIFEN_AVOID\b", "Revisar alternativa a tamoxifeno"),
    (r"\bSTAT_PROCEDURAL_HARD_STOP\b", "Alerta obligatoria antes de cirugía"),
    (r"\bSTAT_VTE_STOP\b", "Alerta prioritaria por coágulos"),
    (r"\bSTAT_DDI_PHENOCONVERSION\b", "Interacción importante entre medicamentos actuales"),
    (r"\bSTAT_ABACAVIR_STOP\b", "Prohibición de por vida de abacavir"),
    (r"\bSTAT_OPIOID_UM_TOXICITY_STOP\b", "Evitar codeína y tramadol por riesgo de toxicidad"),
    (r"\bSTAT_BRIVUDINE_DPYD_STOP\b", "Alerta grave: no combinar brivudina con quimioterapia"),
    (r"\bSTAT_XO_THIOPURINE_STOP\b", "Alerta grave: interacción alopurinol con azatioprina"),
    (r"\bSTAT_CYP3A4_PAXLOVID_STOP\b", "Revisar medicinas actuales por bloqueo fuerte de CYP3A4"),
    (r"\bSTAT_CYP_INDUCER_LOSS_OF_EFFICACY\b", "Revisar posible pérdida de efecto por medicamento inductor"),
    (r"\bSTAT_SUCCINYLCHOLINE_BCHE_AVOID\b", "Evitar succinilcolina y mivacurio en cirugía"),
    (r"\bSTAT_HYDRALAZINE_NAT2_ADJUST\b", "Ajustar o evitar hidralazina"),
    (r"\bSTAT_CYP2B6_EFAVIRENZ_SERTRALINE\b", "Ajustar dosis de sertralina o efavirenz"),
    (r"\bSTAT_CYP3A4_QUETIAPINE_REDUCE\b", "Reducir dosis inicial de quetiapina"),
    (r"\bTRIPLE_COLLISION_HARD_SAFETY_STOP\b", "Alerta máxima de seguridad"),
    (r"\bEMERGENCY_BANNER\b", "Alerta permanente de emergencia"),
    (r"\bOVERRIDE_HBA1C_USE_OGTT_FRUCTOSAMINE\b", "Cambiar el análisis de azúcar en sangre"),
    (r"\bSÍNTESIS ETAPA 2\.5\b", "Resumen combinado"),
    (r"\bCOLISIÓN ETAPA 2\.5\b", "Alerta por combinación de medicamentos"),
    (r"\bPUENTE ONCOLÓGICO\b", "Opción oncológica prioritaria"),
    (r"\bHARD-STOP PROCEDIMENTAL STAT\b", "Alerta obligatoria antes de operar"),
    (r"\bHARD-STOP\b", "Alerta prioritaria"),
    (r"\bICP/SCA\b", "colocación de stent cardíaco o infarto"),
    (r"\bIBP/ISRS\b", "protectores del estómago (como omeprazol) y antidepresivos (como escitalopram o sertralina)"),
    (r"\bISRS/TCAs\b", "antidepresivos comunes (como escitalopram o amitriptilina)"),
    (r"\bTCAs\b", "antidepresivos tricíclicos (como amitriptilina)"),
    (r"\bISRS\b", "antidepresivos comunes (como escitalopram o sertralina)"),
    (r"\bIBP\b", "protectores del estómago (como omeprazol o pantoprazol)"),
    (r"\bAINEs\b", "antiinflamatorios comunes (ibuprofeno, naproxeno, celecoxib)"),
    (r"\bAINE\b", "antiinflamatorio común"),
    (r"\bRAMs\b", "reacciones adversas a medicamentos"),
    (r"\bSJS/TEN/DRESS\b", "reacción alérgica grave en la piel y mucosas"),
    (r"\bSJS/TEN\b", "reacción alérgica grave en la piel"),
    (r"\bDRESS\b", "reacción alérgica severa con fiebre"),
    (r"\brabdomiólisis\b", "daño muscular intenso"),
    (r"\bneutropenia febril\b", "bajada peligrosa de defensas (glóbulos blancos)"),
    (r"\bFA no valvular\b", "arritmia (fibrilación auricular) sin válvula artificial"),
    (r"\bFA valvular\b", "arritmia con válvula cardíaca"),
    (r"\bDOAC\b", "anticoagulante moderno oral (como apixabán o edoxabán)"),
    (r"\bHIC\b", "sangrado cerebral"),
    (r"\bERC 3b-5\b", "función renal disminuida"),
    (r"\bERC 4\b", "función renal reducida"),
    (r"\bERC\b", "enfermedad renal crónica"),
    (r"\bERCT\b", "insuficiencia renal avanzada"),
    (r"\bACO\b", "anticonceptivos con estrógenos"),
    (r"\bTRH oral\b", "terapia hormonal oral para la menopausia"),
    (r"\bTRH combinada\b", "terapia hormonal combinada"),
    (r"\bSERMs\b", "medicamentos hormonales similares"),
    (r"\bTEV\b", "coágulos en piernas o pulmones (trombosis)"),
    (r"\bTIVA\b", "anestesia intravenosa segura (sin gases)"),
    (r"\bOGTT 75 g\b", "curva de tolerancia a la glucosa"),
    (r"\bOGTT\b", "curva de glucosa"),
    (r"\bHbA1c\b", "hemoglobina glicosilada (prueba habitual de azúcar)"),
    (r"\bUACR\b", "proteína (albúmina) en orina"),
    (r"\beGFR\b", "función renal en sangre"),
    (r"\bLDL-C\b", "colesterol «malo» (LDL)"),
    (r"\bLp\(a\)", "Lipoproteína(a)"),
    (r"\bCAC\b", "puntaje de calcio en arterias del corazón"),
    (r"\bDBT\b", "mamografía digital avanzada"),
    (r"\bRMN\b", "resonancia magnética"),
    (r"\bIHC dMMR/MSI\b", "análisis especial del tumor para inmunoterapia"),
    (r"\bPD-1\b", "inmunoterapia moderna"),
    (r"\bTSAT\b", "saturación de hierro (transferrina)"),
    (r"\bIECA/ARA-II\b", "medicamentos protectores del riñón y la presión"),
    (r"\biSGLT2\b", "protectores modernos del corazón y riñón"),
    (r"\bGLP-1RA\b", "tratamientos modernos para control glucémico"),
    (r"\bPGx\b", "respuesta a medicamentos (farmacogenética)"),
    (r"\bCLIA/CAP\b", "laboratorio médico acreditado"),
    (r"\bCLIA\b", "laboratorio médico acreditado"),
    (r"\bqPCR\b", "análisis genético rápido"),
    (r"\bWES\b", "estudio de exoma completo"),
    (r"\bWGS 30x\b", "estudio de genoma completo"),
    (r"\bWGS\b", "genoma completo"),
    (r"\bCNV\b", "número de copias del gen"),
    (r"\bDTC\b", "prueba comercial casera"),
    (r"\bSTAT\b", "prioritario"),
    (r"\bTTB\b", "tiempo necesario para ver beneficio"),
    (r"\bARR amplificado\b", "mayor beneficio real"),
    (r"\bARR\b", "beneficio real"),
    (r"\bRRR\b", "reducción del riesgo"),
    (r"\bNNT ~?([0-9.,]+)\b", r"1 evento evitado por cada ~\1 personas con estos hábitos"),
    (r"\bPA <", "presión arterial menor a "),
    (r"\bPA controlada\b", "presión arterial controlada"),
    (r"\b5-FU\b", "5-fluorouracilo"),
    (r"\b6-MP\b", "6-mercaptopurina"),
    (r"\bPasaporte farmacogenética\b", "Tu perfil de medicamentos"),
    (r"\bPasaporte respuesta a medicamentos \(farmacogenética\)\b", "Tu perfil de medicamentos"),
    (r"\bexento de tiempo necesario para ver beneficio\b", "siempre obligatorio antes de cirugía"),
    (r"\bfamiliares de 1\.er grado\b", "padres, hermanos o hijos"),
    (r"\bmonogénico o mitocondrial\b", "hereditario importante"),
]


def _humanize_patient_text(text: str) -> str:
    if not text:
        return text
    out = text
    for pattern, repl in _JARGON_REPLACEMENTS:
        out = re.sub(pattern, repl, out)
    # Clean accidental double spaces
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


PLAIN_NEXT_EXAM_BY_MODALITY: dict[str, dict[str, Any]] = {
    "none": {
        "titulo": "No necesitas repetir exámenes genéticos",
        "evitar": ["No hace falta repetir pruebas de ADN ni gastar dinero en confirmaciones innecesarias."],
    },
    "qpcr_pgx": {
        "titulo": "Análisis rápido en laboratorio médico para confirmar genes de medicamentos",
        "evitar": [
            "No hace falta pedir un estudio de exoma completo para revisar medicamentos: cuesta mucho más y no logra leer varias zonas clave donde viven estos genes.",
            "No conviene comprar otra prueba comercial casera (tarda 4 a 6 semanas y no reemplaza un análisis médico acreditado).",
        ],
    },
    "sanger": {
        "titulo": "Prueba médica dirigida a esa única variante (confirmación puntual)",
        "evitar": [
            "No hace falta pagar un estudio de genoma completo solo para comprobar o descartar 1 alerta rara de una prueba comercial casera."
        ],
    },
    "ngs_panel": {
        "titulo": "Panel médico completo de genes hereditarios en laboratorio acreditado",
        "evitar": [
            "No basta revisar solo 1 punto aislado ni repetir otra prueba comercial casera cuando hace falta estudiar el gen completo."
        ],
    },
    "hla_typing": {
        "titulo": "Análisis inmunológico específico en laboratorio médico (tipificación HLA)",
        "evitar": [
            "No se debe confiar en la estimación de un chip comercial casero para decidir medicamentos con riesgo de alergia grave en la piel."
        ],
    },
    "mlpa_ddpcr": {
        "titulo": "Análisis médico específico de copias del gen en laboratorio acreditado",
        "evitar": [
            "No conviene repetir otra prueba comercial casera: los chips caseros no logran contar cuántas copias exactas tienes de este gen."
        ],
    },
    "tp_pcr": {
        "titulo": "Análisis médico específico de repeticiones genéticas",
        "evitar": ["Las pruebas comerciales caseras y los exomas no logran medir este tipo de repeticiones."],
    },
    "long_read": {
        "titulo": "Secuenciación médica de lectura larga (para ver si las variantes están juntas o separadas)",
        "evitar": ["No conviene repetir el mismo estudio estándar porque dejaría exactamente la misma duda."],
    },
    "wes": {
        "titulo": "Estudio médico de exoma completo en laboratorio acreditado",
        "evitar": ["No usar un exoma para evaluar medicamentos comunes ni puntajes de riesgo acumulado."],
    },
    "wgs_30x": {
        "titulo": "Estudio médico de genoma completo en laboratorio acreditado",
        "evitar": ["Si hay urgencia con una receta hoy, un análisis rápido de medicamentos es más veloz y económico que esperar un genoma completo."],
    },
    "biochemistry_imaging": {
        "titulo": "Análisis de sangre o estudio de imagen directo (sin repetir ADN)",
        "evitar": [
            "No hace falta repetir otro examen genético: este análisis clínico directo ya da la respuesta precisa que necesita tu médico."
        ],
    },
}


def _plain_next_exam(cell: CubeActionCell) -> dict[str, Any]:
    ex = cell.next_exam_recommendation
    cfg = PLAIN_NEXT_EXAM_BY_MODALITY.get(ex.modality)
    titulo_claro = cfg["titulo"] if cfg else _humanize_patient_text(ex.title)
    evitar_claro = cfg["evitar"] if cfg else [_humanize_patient_text(x) for x in ex.what_not_to_order]
    return {
        "modalidad": ex.modality,
        "titulo": titulo_claro,
        "ref_tecnica": ex.title,
        "urgencia": ex.urgency,
        "costo_orientativo": ex.cost_usd,
        "tat": ex.tat,
        "por_que": _humanize_patient_text(ex.rationale),
        "que_no_pedir": evitar_claro,
    }


def _plain_mechanism_for(gene: str) -> dict[str, str]:
    key = gene.strip().upper()
    if key in PLAIN_MECHANISM_BY_GENE:
        return PLAIN_MECHANISM_BY_GENE[key]
    if key.startswith("HLA"):
        return {
            "nombre_claro": f"Marcador inmunológico {key} (reacciones alérgicas graves en piel)",
            "como_funciona": (
                "Los marcadores del sistema inmune HLA predicen si ciertos medicamentos específicos (como carbamazepina, alopurinol o abacavir) "
                "pueden desencadenar una reacción severa en la piel. Confirmarlo en laboratorio médico permite elegir alternativas 100 % seguras desde el primer día."
            ),
            "pregunta_al_medico": f"Doctor, antes de iniciar medicamentos asociados a {key}, ¿confirmamos este marcador en laboratorio médico acreditado o elegimos una alternativa segura?",
            "antecedente_corto": f"Marcador inmunológico {key} (verificar antes de carbamazepina, alopurinol o abacavir).",
        }
    return {
        "nombre_claro": f"Hallazgo evaluado en {gene}",
        "como_funciona": (
            "Este marcador se compara contra guías clínicas internacionales para ver si aporta información útil sobre medicamentos, "
            "controles preventivos o si requiere confirmación en un laboratorio médico acreditado."
        ),
        "pregunta_al_medico": f"Doctor, ¿cómo debemos interpretar y registrar este hallazgo de {gene} en mis antecedentes médicos?",
        "antecedente_corto": f"Hallazgo en {gene} revisado con el Cubo v3.2.",
    }


def _build_icon_array_ipdas(cell: CubeActionCell) -> dict[str, Any] | None:
    """IPDAS 2021 / Making Numbers Meaningful 2025 dual icon array with mandatory positive complement."""
    abs_risk = cell.meaning_block.absolute_risk_pct
    if abs_risk is None:
        return None
    use_per_1000 = abs_risk < 1.0
    denom = 1000 if use_per_1000 else 100
    scale = 10.0 if use_per_1000 else 1.0
    base_dots = max(1, min(denom - 1, round(abs_risk * scale)))
    with_action = cell.meaning_block.with_action_risk_pct
    action_dots = (
        max(1, min(base_dots, round(with_action * scale)))
        if with_action is not None
        else base_dots
    )
    without_event = denom - base_dots
    prevented = max(0, base_dots - action_dots)
    return {
        "grid_size": "10x10_scaled_1000" if use_per_1000 else "10x10",
        "total_people": denom,
        "risk_dots_current": base_dots,
        "people_without_event_current": without_event,
        "risk_dots_with_active_prevention": action_dots,
        "prevented_per_100": prevented if denom == 100 else round(prevented / 10.0, 1),
        "prevented_in_denominator": prevented,
        "uncertainty_ci_90_pct": cell.meaning_block.uncertainty_ci_90_pct,
        "caption_plain_es": (
            f"De cada {denom} personas con tu perfil, unas {base_dots} podrían presentar este evento y unas "
            f"{without_event} NO lo presentarán. Con prevención activa baja aproximadamente a {action_dots} "
            f"de cada {denom} ({prevented} eventos evitados de cada {denom})."
        ),
    }


def _build_coverage_comparability_audit(response: CubeSliceResponse) -> list[dict[str, Any]]:
    """Explain transparently WHICH data was compared with the Cube and WHY any item could NOT be compared."""
    rows: list[dict[str, Any]] = []
    for cell in response.cells:
        ep = cell.credibility_verdict.epistemic_state
        subcodes = cell.credibility_verdict.subcodes
        sub_join = " ".join(subcodes).upper()

        if ep in {"ACTIONABLE_CONFIRMED", "NEGATIVE_COMPLETE", "MODIFIER_CALIBRATED"}:
            status = "COMPARABLE_EVALUADO"
            reason_cat = "DATO_Y_TECNICA_ADECUADOS"
            explanation = "El dato está presente, la técnica utilizada permite leerlo y la calidad es suficiente para compararlo con las guías del Cubo."
        elif ep == "ACTIONABLE_PROVISIONAL_CONFIRM":
            status = "COMPARABLE_CON_RESERVA"
            reason_cat = "FALTA_ACREDITACION_CLIA_O_RARA_EN_CHIP"
            explanation = (
                "El dato se leyó, pero proviene de una prueba comercial o no acreditada (o es una variante rara en chip con alta probabilidad de error técnico): "
                "sirve como señal orientativa, pero requiere laboratorio médico acreditado para confirmar."
            )
        elif ep == "ABSTAIN_DEFER_ORTHOGONAL":
            status = "NO_DEFINITIVO_INCERTIDUMBRE"
            reason_cat = "CALIDAD_O_INCERTIDUMBRE_ANCESTRIA"
            explanation = (
                "La banda de incertidumbre cruza el umbral médico (por mezcla de ancestría o imputación de chip). "
                "El Cubo se abstiene honestamente y recomienda desempatar con un análisis clínico directo (colesterol, calcio coronario, imagen o examen de orina)."
            )
        elif ep == "INDETERMINATE_BLIND_SPOT":
            status = "NO_COMPARABLE"
            if any(k in sub_join for k in ("ABSENT", "MISSING", "UNVALIDATED_NON_CLIA_NEGATIVE", "SANGER_1SITE")):
                reason_cat = "FALTAN_DATOS_O_ALCANCE_PARCIAL"
                explanation = (
                    "No se puede comparar de forma completa porque el archivo no contiene esta variante, el análisis solo miró 1 sitio puntual "
                    "o un resultado negativo en chip comercial deja sin leer la gran mayoría de las variantes clínicas."
                )
            elif any(k in sub_join for k in ("LOW_DP", "GQ", "NUMT", "STRAND", "DISCORDANT", "UNPHASED")):
                reason_cat = "POR_CALIDAD_TECNICA"
                explanation = (
                    "El dato existe, pero no cumple los requisitos mínimos de calidad de lectura (profundidad, confianza o fase entre copias paterna y materna) para tomar una decisión segura."
                )
            else:
                reason_cat = "POR_LA_TECNICA"
                explanation = (
                    "No se puede comparar por limitación física de la técnica usada (por ejemplo, un chip comercial no mide copias de CYP2D6, tipos HLA ni repeticiones largas como UGT1A1*28; "
                    "o un exoma no lee zonas no codificantes ni puntajes acumulados)."
                )
        elif ep == "VUS_UNCERTAIN_MONITOR":
            status = "EN_PAUSA_EVIDENCIA_INSUFICIENTE"
            reason_cat = "EVIDENCIA_CIENTIFICA_INCOMPLETA"
            explanation = "La variante existe en tu estudio, pero la comunidad científica todavía no tiene pruebas suficientes para saber si es inofensiva o relevante (se re-evalúa en 12 meses)."
        elif ep == "VAULTED_CONDITIONAL":
            status = "RESGUARDADO_EN_BOVEDA"
            reason_cat = "PROTECCION_CONDICIONAL"
            explanation = "El dato está disponible pero se mantiene protegido porque hoy no cambia tu cuidado diario; solo se abre con un especialista si aparece una indicación específica."
        else:
            status = "DESCARTADO_SIN_EVIDENCIA"
            reason_cat = "SIN_VALIDEZ_CLINICA"
            explanation = "El dato existe en muchos reportes comerciales, pero las sociedades científicas demostraron que no predice salud ni tratamientos (no requiere repetir pruebas)."

        plain_ex = _plain_next_exam(cell)
        rows.append(
            {
                "marcador": cell.gene_or_domain,
                "nombre_claro": _plain_mechanism_for(cell.gene_or_domain)["nombre_claro"],
                "estado_comparabilidad": status,
                "motivo_categoria": reason_cat,
                "explicacion_clara": explanation,
                "modalidad_sugerida": plain_ex["titulo"],
                "fuentes_evidencia": cell.meaning_block.evidence_citations,
            }
        )
    return rows


_PLAIN_PLATFORM_LABELS: dict[str, str] = {
    "DTC_ARRAY_RAW": "Prueba comercial casera de genotipaje (chip tipo tellmeGen / 23andMe)",
    "WGS_30X_SHORT": "Secuenciación de genoma completo (WGS 30x)",
    "WES": "Secuenciación de exoma completo (WES)",
    "NGS_PANEL": "Panel médico dirigido de genes",
    "LONG_READ_HIFI": "Secuenciación médica de lectura larga (HiFi)",
    "NO_TEST": "Sin prueba genética cargada aún",
}

_PGX_CLINICAL_GENES_FALLBACK: tuple[str, ...] = (
    "CYP2C19",
    "CYP2D6",
    "CYP2C9",
    "VKORC1",
    "CYP4F2",
    "SLCO1B1",
    "ABCG2",
    "DPYD",
    "UGT1A1",
    "NUDT15",
    "TPMT",
    "CYP3A5",
    "CYP2B6",
    "NAT2",
    "CYP3A4",
    "G6PD",
    "MT-RNR1",
    "BCHE",
    "CFTR",
    "HLA-B*15:02",
    "HLA-A*31:01",
    "HLA-B*58:01",
    "HLA-B*57:01",
    "APOE",
)


def _is_marker_blind_on_platform(
    marker: str,
    platform: str,
    blind_dtc: set[str],
    blind_wes: set[str],
    blind_wgs: set[str] | None = None,
) -> bool:
    m = marker.upper()
    if platform == "DTC_ARRAY_RAW":
        if m in blind_dtc:
            return True
        if any(b.startswith(m + "_") or b.startswith(m + "*") for b in blind_dtc):
            return True
        return False
    if platform == "WES":
        if m in {"CAD", "BREAST", "PROSTATE_BARCODE1", "PROSTATE_MULTI", "T2D", "CKD", "AF", "CRC"}:
            return True
        if m in blind_wes:
            return True
        if any(b.startswith(m + "_") or b.startswith(m + "*") for b in blind_wes):
            return True
        return False
    if platform == "WGS_30X_SHORT" and blind_wgs:
        if m in blind_wgs:
            return True
        if any(b.startswith(m + "_") or b.startswith(m + "*") for b in blind_wgs):
            return True
    return False


def _build_cube_numerical_summary(
    response: CubeSliceResponse, audit_rows: list[dict[str, Any]]
) -> dict[str, Any]:
    """Build exact, auditable numerical accounting of the Cube Core v3.2 universe vs. analyzed vs. usable vs. unusable."""
    kb = get_kb_bundle()
    cpic_kb = kb["cpic_pharmvar_v31"]
    acmg_kb = kb["acmg_monogenic_v31"]
    prs_kb = kb["prs_calpred_v31"]
    bl_kb = kb["blacklists_noise_v31"]
    assay_kb = kb["assay_manifests_qc_v31"]["dtc_gsa_v3_probe_coverage"]

    pgx_genes = list(cpic_kb.get("core_level1_pgx_genes") or _PGX_CLINICAL_GENES_FALLBACK)
    high_genes = list(acmg_kb["high_penetrance_acmg_sf_v33"].keys())
    indication_genes = list(acmg_kb.get("indication_based_non_acmg_cancer", {}).keys())
    mod_genes = list(acmg_kb["moderate_penetrance_pleiotropy_buffer"].keys())
    etio_genes = list(acmg_kb["etiologic_and_exposure_modifiers"].keys())
    prs_domains = list(prs_kb["domains"].keys())
    noise_markers = list(bl_kb["suppressed_markers"].keys())

    # Deduplicated clinical universe of the Cube (exact!)
    clinical_universe_list: list[str] = []
    seen_u: set[str] = set()
    for g in pgx_genes + high_genes + indication_genes + mod_genes + etio_genes + prs_domains:
        gu = g.upper()
        if gu not in seen_u:
            seen_u.add(gu)
            clinical_universe_list.append(gu)

    # Detect primary platform from cells' d1_assay_credibility
    platform = "NO_TEST"
    for c in response.cells:
        if c.branch != "PGX_DDI_ORGAN" and c.coordinates.d1_assay_credibility:
            platform = c.coordinates.d1_assay_credibility.split("|")[0]
            break

    present_markers = {c.gene_or_domain.upper() for c in response.cells}
    # Normalize DDI phenoconversion helper name when matching CYP2D6 presence? Keep separate from DNA presence!
    clinical_present = [m for m in clinical_universe_list if m in present_markers]
    clinical_absent = [m for m in clinical_universe_list if m not in present_markers]

    blind_dtc = {x.upper() for x in assay_kb["blind_loci_on_dtc_array"]}
    blind_wes = {x.upper() for x in assay_kb["blind_loci_on_wes"]}
    blind_wgs = {x.upper() for x in assay_kb.get("blind_loci_on_wgs_short_standard_vcf", [])}

    absent_blind_by_technique = [
        m for m in clinical_absent if _is_marker_blind_on_platform(m, platform, blind_dtc, blind_wes, blind_wgs)
    ]
    absent_potentially_readable = [
        m for m in clinical_absent if m not in set(absent_blind_by_technique)
    ]

    # Classify every audited row in the current query
    comp_direct = sum(1 for r in audit_rows if r["estado_comparabilidad"] == "COMPARABLE_EVALUADO")
    comp_reserve = sum(1 for r in audit_rows if r["estado_comparabilidad"] == "COMPARABLE_CON_RESERVA")
    no_comp_technique = sum(
        1
        for r in audit_rows
        if r["estado_comparabilidad"] == "NO_COMPARABLE" and r["motivo_categoria"] == "POR_LA_TECNICA"
    )
    no_comp_missing_partial = sum(
        1
        for r in audit_rows
        if r["estado_comparabilidad"] == "NO_COMPARABLE"
        and r["motivo_categoria"] == "FALTAN_DATOS_O_ALCANCE_PARCIAL"
    )
    no_comp_quality_or_uncertain = sum(
        1
        for r in audit_rows
        if (
            r["estado_comparabilidad"] == "NO_COMPARABLE"
            and r["motivo_categoria"] == "POR_CALIDAD_TECNICA"
        )
        or r["estado_comparabilidad"] == "NO_DEFINITIVO_INCERTIDUMBRE"
    )
    paused_or_vaulted = sum(
        1
        for r in audit_rows
        if r["estado_comparabilidad"] in {"EN_PAUSA_EVIDENCIA_INSUFICIENTE", "RESGUARDADO_EN_BOVEDA"}
    )
    discarded_noise = sum(
        1 for r in audit_rows if r["estado_comparabilidad"] == "DESCARTADO_SIN_EVIDENCIA"
    )

    total_usable = comp_direct + comp_reserve
    total_analyzed = len(audit_rows)
    total_not_usable_in_query = total_analyzed - total_usable
    platform_plain = _PLAIN_PLATFORM_LABELS.get(platform, platform)

    summary_sentence = (
        f"El Cubo v{response.engine_version} contiene {len(clinical_universe_list)} marcadores clínicos útiles (más {len(noise_markers)} marcadores de marketing vigilados para descartar). "
        f"En esta consulta se analizaron {total_analyzed} elementos: {total_usable} SÍ se pueden comparar "
        f"({comp_direct} directos y {comp_reserve} orientativos por confirmar), {total_not_usable_in_query} presentes no se pudieron usar o se filtraron, "
        f"y {len(clinical_absent)} marcadores clínicos del Cubo no vinieron en estos datos "
        f"({len(absent_blind_by_technique)} por límite físico de tu técnica actual y {len(absent_potentially_readable)} por ausencia en el archivo/caso)."
    )

    return {
        "plataforma_codigo": platform,
        "plataforma_clara": platform_plain,
        "resumen_en_una_frase": summary_sentence,
        "universo_cubo": {
            "total_clinicos": len(clinical_universe_list),
            "total_ruido_vigilado": len(noise_markers),
            "total_referencias_cubo": len(clinical_universe_list) + len(noise_markers),
            "desglose_bloques": [
                {"bloque": "Respuesta a medicamentos (farmacogenética Nivel 1)", "cantidad": len(pgx_genes)},
                {"bloque": "Genes hereditarios de alto impacto (ACMG SF v3.3 exacto)", "cantidad": len(high_genes)},
                {"bloque": "Genes hereditarios según indicación clínica (CDH1/EPCAM) e impacto moderado", "cantidad": len(indication_genes) + len(mod_genes)},
                {"bloque": "Modificadores etiológicos y de hábitos", "cantidad": len(etio_genes)},
                {"bloque": "Puntajes de riesgo acumulado calibrados", "cantidad": len(prs_domains)},
                {"bloque": "Marcadores sin validez vigilados para descartar", "cantidad": len(noise_markers)},
            ],
            "sondas_directas_chip_comercial": len(assay_kb["direct_common_snps"]),
            "sondas_custom_chip_comercial": len(assay_kb["custom_manifest_dependent"]),
            "puntos_ciegos_chip_comercial": len(assay_kb["blind_loci_on_dtc_array"]),
            "puntos_ciegos_exoma": len(assay_kb["blind_loci_on_wes"]),
        },
        "en_esta_consulta": {
            "total_elementos_analizados": total_analyzed,
            "clinicos_del_cubo_presentes": len(clinical_present),
            "comparables_directos": comp_direct,
            "comparables_con_reserva": comp_reserve,
            "total_comparables_utilizables": total_usable,
            "no_utilizables_presentes_total": total_not_usable_in_query,
            "por_limite_tecnica": no_comp_technique,
            "por_ausencia_o_alcance_parcial": no_comp_missing_partial,
            "por_calidad_o_incertidumbre": no_comp_quality_or_uncertain,
            "en_pausa_o_boveda": paused_or_vaulted,
            "descartados_sin_evidencia": discarded_noise,
        },
        "faltantes_del_universo_cubo": {
            "total_sin_datos_en_consulta": len(clinical_absent),
            "no_legibles_por_tecnica_actual": len(absent_blind_by_technique),
            "ausentes_en_archivo_pero_legibles": len(absent_potentially_readable),
            "lista_no_legibles_tecnica": absent_blind_by_technique,
            "lista_ausentes_archivo": absent_potentially_readable,
        },
    }


def render_patient_card(
    response: CubeSliceResponse, caregiver_mode: bool = False
) -> dict[str, Any]:
    """Project a CubeSliceResponse into zero-jargon plain Spanish cards with phenotype-specific drug effects."""
    priority_cards: list[dict[str, Any]] = []
    blind_spot_drawer: list[dict[str, Any]] = []
    filtered_noise_drawer: list[dict[str, Any]] = []
    vaulted_drawer: list[dict[str, Any]] = []
    vus_drawer: list[dict[str, Any]] = []

    doctor_questions: list[dict[str, str]] = []
    genetic_history_confirmed: list[str] = []
    genetic_history_pending: list[str] = []
    seen_q: set[str] = set()

    for cell in response.cells:
        ep = cell.credibility_verdict.epistemic_state
        mech = _plain_mechanism_for(cell.gene_or_domain)
        icon_array = _build_icon_array_ipdas(cell)
        speed_profile, drug_families, custom_plain_yes = _build_personalized_drug_profile(cell)
        plain_exam = _plain_next_exam(cell)

        if ep in {"ACTIONABLE_CONFIRMED", "MODIFIER_CALIBRATED"} and cell.gene_or_domain not in seen_q:
            seen_q.add(cell.gene_or_domain)
            genetic_history_confirmed.append(mech["antecedente_corto"])
            doctor_questions.append(
                {
                    "tema": mech["nombre_claro"],
                    "pregunta": mech["pregunta_al_medico"],
                    "prioridad": "Prioritario hoy" if cell.alert_tier == "TIER_0_STAT" else "Próxima consulta",
                }
            )
        elif ep in {"ACTIONABLE_PROVISIONAL_CONFIRM", "ABSTAIN_DEFER_ORTHOGONAL"} and cell.gene_or_domain not in seen_q:
            seen_q.add(cell.gene_or_domain)
            genetic_history_pending.append(
                f"{mech['antecedente_corto']} (Pendiente de confirmación en laboratorio médico acreditado)."
            )
            doctor_questions.append(
                {
                    "tema": mech["nombre_claro"],
                    "pregunta": mech["pregunta_al_medico"],
                    "prioridad": "Confirmar pronto" if cell.alert_tier in {"TIER_0_STAT", "TIER_1_SHORT_TERM"} else "Próxima consulta",
                }
            )

        que_si_claro = custom_plain_yes or _humanize_patient_text(cell.meaning_block.what_it_means_yes)
        que_no_claro = _humanize_patient_text(cell.meaning_block.what_it_does_not_mean_no)
        relevancia_clara = _humanize_patient_text(cell.meaning_block.relevance_now_vs_future)

        raw_nnt = cell.daily_modifiable_actions.nnt_text
        if raw_nnt and "-30 %" in raw_nnt and "RAM" in raw_nnt:
            nnt_claro = "Reduce 30 % las reacciones adversas a medicamentos al revisarlo antes de recetar"
        else:
            nnt_claro = _humanize_patient_text(raw_nnt) if raw_nnt else None

        card = {
            "cell_id": cell.cell_id,
            "titulo": mech["nombre_claro"],
            "codigo_tecnico": cell.gene_or_domain,
            "nivel_alerta": cell.alert_tier,
            "epistemic_state": ep,
            "prov_subtype": cell.credibility_verdict.prov_subtype,
            "credibilidad_tier": cell.credibility_verdict.tier,
            "credibilidad_banda": cell.credibility_verdict.qualitative_band,
            "credibilidad_score": cell.credibility_verdict.score_0_100,
            "credibilidad_resumen": cell.credibility_verdict.label,
            "requiere_escudo_antipanico": cell.credibility_verdict.prov_subtype == "PROV_HIGH_FP_RARE_ARRAY",
            "agencia_primero_eppm": (
                "Tienes acciones concretas que mejoran tu seguridad hoy mismo."
                if cell.alert_tier in {"TIER_0_STAT", "TIER_1_SHORT_TERM"}
                else "La genética es solo una pieza: tus hábitos y controles médicos tienen un impacto enorme."
            ),
            "por_que_importa_mecanismo": mech["como_funciona"],
            "resumen_velocidad_tu_caso": speed_profile,
            "medicamentos_afectados_detalle": drug_families,
            "pregunta_sugerida_medico": mech["pregunta_al_medico"],
            "que_si_significa": que_si_claro,
            "que_no_significa": que_no_claro,
            "relevancia_hoy_vs_futuro": relevancia_clara,
            "frecuencia_natural_100": cell.meaning_block.natural_frequency_per_100,
            "icon_array_10x10": icon_array,
            "fuentes_evidencia": cell.meaning_block.evidence_citations,
            "siguiente_examen": plain_exam,
            "acciones_dia_a_dia": {
                "capa": cell.daily_modifiable_actions.layer,
                "reduccion_relativa_pct": cell.daily_modifiable_actions.rrr_pct,
                "reduccion_absoluta_eventos": (
                    icon_array["prevented_in_denominator"] if icon_array else None
                ),
                "nnt_texto": nnt_claro,
                "habitos_concretos": [
                    _humanize_patient_text(h) for h in cell.daily_modifiable_actions.routine_actions
                ],
                "regla_no_sustitucion": _humanize_patient_text(
                    cell.daily_modifiable_actions.non_substitution_guardrail
                ),
                "senales_alarma_urgencias": [
                    _humanize_patient_text(rf) for rf in cell.daily_modifiable_actions.red_flags
                ],
            },
            "origen_datos": cell.provenance_detail,
        }
        if ep == "SUPPRESSED_NON_ACTIONABLE":
            filtered_noise_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "por_que_se_filtro": _humanize_patient_text(cell.meaning_block.what_it_does_not_mean_no),
                    "guion_consulta": cell.clinician_handover_block.gp_15sec_noise_script,
                    "repetir_adn": False,
                }
            )
        elif ep == "INDETERMINATE_BLIND_SPOT":
            blind_spot_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "nombre_claro": mech["nombre_claro"],
                    "explicacion": _humanize_patient_text(cell.meaning_block.what_it_means_yes),
                    "advertencia": _humanize_patient_text(cell.meaning_block.what_it_does_not_mean_no),
                    "examen_que_si_lo_lee": plain_exam["titulo"],
                    "urgencia": cell.next_exam_recommendation.urgency,
                    "subcodes": cell.credibility_verdict.subcodes,
                }
            )
        elif ep == "VAULTED_CONDITIONAL":
            vaulted_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "nombre_claro": mech["nombre_claro"],
                    "estado": "Resguardado en bóveda condicional",
                    "explicacion": _humanize_patient_text(cell.meaning_block.what_it_means_yes),
                    "que_hacer_hoy": [
                        _humanize_patient_text(h) for h in cell.daily_modifiable_actions.routine_actions
                    ],
                }
            )
        elif ep == "VUS_UNCERTAIN_MONITOR":
            vus_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "nombre_claro": mech["nombre_claro"],
                    "hgvs": cell.provenance_detail.get("hgvs_c") or "",
                    "estado": "En pausa científica (variante incierta)",
                    "que_si_significa": _humanize_patient_text(cell.meaning_block.what_it_means_yes),
                    "que_no_significa": _humanize_patient_text(cell.meaning_block.what_it_does_not_mean_no),
                    "recordatorio_reclasificacion_meses": 12,
                }
            )
        else:
            priority_cards.append(card)

    headline = (
        "Atención prioritaria hoy: revisa con tu médico los medicamentos o estudios marcados antes de hacer cambios."
        if response.top_alert_tier == "TIER_0_STAT"
        else (
            "Resumen preventivo personalizado: cuentas con explicaciones claras, acciones cotidianas de alto beneficio y límites honestos de tu prueba."
            if priority_cards
            else "Tu prueba actual no pudo medir algunos puntos clave; revisa abajo qué examen clínico sí corresponde."
        )
    )

    caregiver_checklist = []
    if caregiver_mode:
        caregiver_checklist = [
            "Revisar el botiquín actual contra las alertas de medicamentos antes de dar cualquier dosis nueva.",
            "Guardar o imprimir el código QR del Pasaporte Genómico para mostrarlo en farmacia, consultas o urgencias.",
            "Nunca suspender medicamentos crónicos sin indicación del médico tratante.",
        ]

    audit_rows = _build_coverage_comparability_audit(response)
    numerical_summary = _build_cube_numerical_summary(response, audit_rows)

    return {
        "lens": "CAREGIVER_PROXY" if caregiver_mode else "PATIENT_PLAIN",
        "titular_principal": headline,
        "alertas_urgentes_hoy": [_humanize_patient_text(x) for x in response.active_hard_stops],
        "overrides_bioquimicos": [_humanize_patient_text(x) for x in response.orthogonal_overrides],
        "tarjetas_accionables": priority_cards,
        "antecedentes_y_preguntas_medico": {
            "confirmados_para_anexar": genetic_history_confirmed,
            "pendientes_de_confirmar": genetic_history_pending,
            "preguntas_clave_consulta": doctor_questions,
        },
        "resumen_numerico_cubo": numerical_summary,
        "auditoria_comparabilidad_cubo": audit_rows,
        "cajon_vus_en_pausa": {
            "total": len(vus_drawer),
            "nota": "Variantes en pausa científica: NO cambian tratamientos ni cirugías hoy (más del 75–85 % terminan siendo inofensivas). Conviene revisar en 12 meses.",
            "items": vus_drawer,
        },
        "cajon_puntos_ciegos": {
            "total": len(blind_spot_drawer),
            "nota": "Lo que tu prueba NO pudo medir — un resultado faltante o negativo en una prueba comercial casera NO es luz verde médica.",
            "items": blind_spot_drawer,
        },
        "cajon_ruido_descartado": {
            "total": len(filtered_noise_drawer),
            "nota": "Marcadores excluidos porque la ciencia demostró que no sirven para cuidar tu salud (no requieren repetir análisis de ADN).",
            "items": filtered_noise_drawer,
        },
        "boveda_condicional": vaulted_drawer,
        "lista_cuidador": caregiver_checklist,
        "aviso_no_samd": response.no_samd_disclaimer,
    }
