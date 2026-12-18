"""Plain-Spanish Patient & Caregiver Lens Renderer (IPDAS 2021 / MNM 2025 / CanRisk / anti-nocebo).

Enriched for zero-jargon patient readability:
- Plain-Spanish biological mechanism explanations ("¿Por qué importa esto?" e.g. why clopidogrel fails in CYP2C19)
- Concrete questions to ask your doctor + copyable Genetic History summary ("Antecedentes Genéticos")
- Explicit Cube Comparability & Coverage Audit ("¿Qué se comparó y por qué algo no se pudo comparar?")
- Dual IPDAS 2021 Icon Array with mandatory positive complement
"""

from __future__ import annotations

from typing import Any

from app.core_engine_v31.schemas_cube import CubeActionCell, CubeSliceResponse

# Plain-Spanish biological & clinical mechanism explainers (zero cryptic abbreviations)
PLAIN_MECHANISM_BY_GENE: dict[str, dict[str, str]] = {
    "CYP2C19": {
        "nombre_claro": "Enzima hepática CYP2C19 (activadora de medicamentos)",
        "como_funciona": (
            "Tu hígado usa la enzima CYP2C19 como un 'interruptor de encendido' para varios medicamentos. "
            "Por ejemplo, el clopidogrel (un antiplaquetario que evita coágulos tras un infarto o un stent) entra inactivo al cuerpo "
            "y necesita esta enzima para activarse. Si tu variante hace que la enzima trabaje muy lento o casi no funcione, "
            "el clopidogrel protege poco tus arterias; en cambio, existen medicamentos modernos (como ticagrelor o prasugrel) "
            "que funcionan directamente sin necesitar esa enzima. También influye en algunos protectores gástricos (omeprazol, pantoprazol) y antidepresivos (escitalopram)."
        ),
        "pregunta_al_medico": "Doctor, tengo una variante en la enzima CYP2C19: ¿podemos dejar anotado en mis antecedentes que si algún día necesito un antiplaquetario o protector gástrico revisemos alternativas al clopidogrel?",
        "antecedente_corto": "Variante en enzima hepática CYP2C19 (revisar clopidogrel, protectores gástricos y algunos antidepresivos).",
    },
    "CYP2D6": {
        "nombre_claro": "Enzima hepática CYP2D6 (procesamiento de analgésicos y otros fármacos)",
        "como_funciona": (
            "La enzima CYP2D6 procesa alrededor de 1 de cada 4 medicamentos comunes. Activa analgésicos como la codeína y el tramadol "
            "(si trabaja muy lento no alivian el dolor; si trabaja demasiado rápido pueden causar sobredosis), activa el tamoxifeno en cáncer de mama "
            "y regula la dosis segura de algunos betabloqueantes y antidepresivos."
        ),
        "pregunta_al_medico": "Doctor, ¿podemos revisar si alguno de mis analgésicos, antidepresivos o tratamientos depende de la enzima CYP2D6 o requiere un análisis clínico específico de copias?",
        "antecedente_corto": "Evaluar vía CYP2D6 antes de indicar codeína, tramadol, tamoxifeno o ciertos antidepresivos.",
    },
    "CYP2D6_DDI_PHENOCONVERSION": {
        "nombre_claro": "Bloqueo temporal de la enzima CYP2D6 por un medicamento actual",
        "como_funciona": (
            "Aunque tus genes no cambien, algunos medicamentos que tomas hoy (como bupropión o fluoxetina) 'ocupan' por completo la enzima CYP2D6. "
            "Mientras los tomes, tu cuerpo se comporta igual que alguien sin esa enzima: analgésicos como codeína o tramadol casi no harán efecto y otros fármacos pueden acumularse."
        ),
        "pregunta_al_medico": "Doctor, estoy tomando un medicamento que bloquea temporalmente la enzima CYP2D6: ¿las demás medicinas que tomo o necesito son compatibles con esto?",
        "antecedente_corto": "Inhibición activa por medicamento sobre la enzima CYP2D6 (revisar compatibilidad de analgésicos y psicofármacos).",
    },
    "VKORC1": {
        "nombre_claro": "Sensibilidad elevada a warfarina / acenocumarol (gen VKORC1)",
        "como_funciona": (
            "El gen VKORC1 controla la diana biológica sobre la que actúa la warfarina (un anticoagulante clásico). "
            "Con esta variante tu cuerpo es mucho más sensible al medicamento: una dosis habitual de inicio (5 mg) puede adelgazar demasiado la sangre y causar sangrados. "
            "Por eso las guías prefieren anticoagulantes modernos más seguros si no hay válvula mecánica, o iniciar con dosis muy bajas y control estricto."
        ),
        "pregunta_al_medico": "Doctor, tengo alta sensibilidad genética a la warfarina (VKORC1): si necesito anticoagulación, ¿soy candidato/a a un anticoagulante moderno o a iniciar con dosis reducida guiada?",
        "antecedente_corto": "Alta sensibilidad a anticoagulantes clásicos (warfarina/acenocumarol) por variante VKORC1.",
    },
    "CYP2C9": {
        "nombre_claro": "Enzima hepática CYP2C9 (warfarina y antiinflamatorios comunes)",
        "como_funciona": (
            "La enzima CYP2C9 se encarga de eliminar del cuerpo la warfarina y varios antiinflamatorios comunes (como celecoxib, ibuprofeno o meloxicam). "
            "Si trabaja más lento, esos medicamentos permanecen más tiempo en sangre, aumentando el riesgo de sangrado digestivo o irritación renal."
        ),
        "pregunta_al_medico": "Doctor, tengo eliminación más lenta por la enzima CYP2C9: ¿qué analgésico o dosis es más segura para mí en lugar de antiinflamatorios habituales?",
        "antecedente_corto": "Eliminación más lenta por enzima CYP2C9 (precaución con warfarina y antiinflamatorios como celecoxib/ibuprofeno).",
    },
    "G6PD": {
        "nombre_claro": "Enzima protectora de los glóbulos rojos (G6PD)",
        "como_funciona": (
            "La enzima G6PD protege tus glóbulos rojos frente al estrés oxidativo. Cuando está disminuida, ciertos alimentos (habas) o medicamentos específicos "
            "(como rasburicasa, primaquina o dapsona) pueden romper glóbulos rojos de forma aguda. Además, como tus glóbulos rojos viven un poco menos, "
            "el análisis habitual de diabetes (hemoglobina glicosilada o HbA1c) puede dar un número falsamente bajo y ocultar azúcar alta: conviene usar glucosa en ayunas, curva de glucosa o fructosamina."
        ),
        "pregunta_al_medico": "Doctor, tengo deficiencia de G6PD: ¿podemos usar glucosa en ayunas, curva de glucosa o fructosamina en lugar de HbA1c para vigilar mi azúcar, y anotar evitar fármacos oxidativos?",
        "antecedente_corto": "Deficiencia de G6PD (evitar habas y fármacos oxidativos; la prueba HbA1c puede subestimar el azúcar en sangre).",
    },
    "BRCA1": {
        "nombre_claro": "Gen reparador de ADN BRCA1 (mama y ovario)",
        "como_funciona": (
            "BRCA1 ayuda a reparar daños en el ADN celular. En pruebas comerciales caseras (microarrays), las alertas raras en este gen tienen una altísima tasa de error técnico (84 a 96 % son falsas alarmas). "
            "Por eso nunca se diagnostica ni se opera por un resultado comercial: primero se verifica con un análisis clínico acreditado."
        ),
        "pregunta_al_medico": "Doctor, apareció una alerta en BRCA1 en una prueba comercial (o tengo antecedentes familiares): ¿qué análisis de laboratorio clínico acreditado corresponde solicitar para confirmarlo o descartarlo con seguridad?",
        "antecedente_corto": "Hallazgo en BRCA1 pendiente de confirmación o evaluación en laboratorio clínico acreditado (no actuar sin confirmación).",
    },
    "MLH1": {
        "nombre_claro": "Gen reparador de ADN MLH1 (Síndrome de Lynch)",
        "como_funciona": (
            "MLH1 corrige pequeños errores al copiarse el ADN. Confirmado en laboratorio clínico, orienta colonoscopías preventivas periódicas, permite avisar a familiares directos (50 % de probabilidad) "
            "y, en caso de un tumor colorrectal activo, abre la puerta a evaluar inmunoterapia dirigida que suele funcionar mucho mejor que la quimioterapia clásica."
        ),
        "pregunta_al_medico": "Doctor, tengo un hallazgo en MLH1: ¿cuál es mi calendario recomendado de colonoscopía y qué orientación genética corresponde para mis familiares directos?",
        "antecedente_corto": "Variante en gen MLH1 (vigilancia digestiva y valoración de consejería genética familiar).",
    },
    "PALB2": {
        "nombre_claro": "Gen reparador de ADN PALB2",
        "como_funciona": (
            "PALB2 colabora con BRCA2 en la reparación del ADN. Cuando aparece como Variante de Significado Incierto (en pausa científica), significa que la ciencia aún no sabe si es inofensiva o relevante, "
            "y más del 75–85 % terminan clasificándose como benignas; hoy no cambia tus tratamientos y solo se revisa si el laboratorio actualiza su clasificación en 12 meses."
        ),
        "pregunta_al_medico": "Doctor, tengo una variante en pausa científica (VUS) en PALB2: ¿confirmamos que hoy seguimos mis chequeos habituales según historia familiar y revisamos en un año si hubo reclasificación?",
        "antecedente_corto": "Variante de significado incierto (VUS) en PALB2 en seguimiento anual (no accionable hoy).",
    },
    "CAD": {
        "nombre_claro": "Riesgo acumulado de enfermedad coronaria (corazón)",
        "como_funciona": (
            "Suma miles de pequeñas variaciones genéticas junto con tu edad, tu ancestría y análisis como el colesterol y la Lipoproteína(a). "
            "Tener un puntaje alto NO significa que tendrás un infarto: significa que cuidar tu presión arterial, colesterol, ejercicio y alimentación produce un beneficio todavía mayor en ti que en el promedio."
        ),
        "pregunta_al_medico": "Doctor, considerando mi riesgo cardiovascular integrado, ¿conviene medir mi colesterol ApoB, Lipoproteína(a) (una vez en la vida) o evaluar metas más estrictas de prevención?",
        "antecedente_corto": "Riesgo poligénico cardiovascular calibrado (priorizar control de colesterol, Lipoproteína(a), presión arterial y hábitos).",
    },
    "BREAST": {
        "nombre_claro": "Riesgo acumulado de cáncer de mama",
        "como_funciona": (
            "Combina múltiples variantes comunes con tu edad y ancestría para ayudar a decidir a qué edad empezar y qué tipo de imagen mamaria conviene (mamografía, ecografía o resonancia). "
            "Un riesgo alto no es un diagnóstico, y un riesgo bajo nunca reemplaza los chequeos por edad."
        ),
        "pregunta_al_medico": "Doctor, con mi riesgo calibrado y mi densidad mamaria, ¿cuál es el calendario e imagen preventiva más adecuado para mi edad?",
        "antecedente_corto": "Evaluación de riesgo mamario calibrado (ajustar calendario de imágenes preventivas según edad y densidad mamaria).",
    },
    "F5": {
        "nombre_claro": "Factor V Leiden (tendencia a coagulación ante estrógenos)",
        "como_funciona": (
            "Esta variante hace que la sangre coagule con un poco más de facilidad. En la vida diaria sin hormonas casi nunca causa problemas, "
            "pero combinada con anticonceptivos que contienen estrógenos multiplica mucho el riesgo de trombosis. Usar métodos sin estrógenos elimina ese riesgo adicional hoy mismo."
        ),
        "pregunta_al_medico": "Doctor, tengo Factor V Leiden: ¿podemos confirmar el estudio y revisar opciones anticonceptivas o de terapia hormonal seguras sin estrógenos?",
        "antecedente_corto": "Factor V Leiden (evitar anticonceptivos combinados o terapia oral con estrógenos).",
    },
    "HFE": {
        "nombre_claro": "Gen HFE (absorción de hierro)",
        "como_funciona": (
            "El gen HFE regula cuánto hierro absorbe tu intestino. Tener esta variante no significa estar enfermo: muchas personas (especialmente mujeres antes de la menopausia) mantienen niveles normales toda la vida. "
            "Lo importante es vigilar periódicamente ferritina y saturación de transferrina en sangre, y evitar suplementos con hierro extra o mariscos crudos si el hierro sube."
        ),
        "pregunta_al_medico": "Doctor, tengo variante HFE: ¿cada cuánto conviene controlar ferritina y saturación de transferrina en ayunas?",
        "antecedente_corto": "Predisposición HFE a mayor absorción de hierro (vigilar ferritina/saturación de transferrina; evitar suplementos de hierro).",
    },
    "SLCO1B1": {
        "nombre_claro": "Transportador hepático SLCO1B1 (tolerancia a estatinas)",
        "como_funciona": (
            "Esta proteína mete las estatinas (medicamentos para bajar el colesterol) dentro del hígado. Si trabaja más lento, la simvastatina en dosis altas se acumula en sangre y puede provocar dolor muscular. "
            "Elegir otra estatina (como atorvastatina) o ajustar la dosis protege tu corazón sin dolor muscular."
        ),
        "pregunta_al_medico": "Doctor, tengo variante en SLCO1B1: ¿qué estatina y dosis es la mejor tolerada para cuidar mi colesterol sin molestias musculares?",
        "antecedente_corto": "Variante SLCO1B1 (preferir alternativas a simvastatina en dosis altas para evitar dolor muscular).",
    },
    "ABCG2": {
        "nombre_claro": "Transportador ABCG2 (tolerancia a rosuvastatina)",
        "como_funciona": (
            "ABCG2 regula cuánto absorbe tu cuerpo de rosuvastatina. Con esta variante los niveles en sangre pueden duplicarse y producir dolores musculares; "
            "basta ajustar la dosis o cambiar a atorvastatina para mantener tu corazón protegido cómodamente."
        ),
        "pregunta_al_medico": "Doctor, tengo variante en ABCG2: si necesito bajar el colesterol, ¿conviene usar atorvastatina o rosuvastatina en dosis más baja?",
        "antecedente_corto": "Variante ABCG2 (mayor sensibilidad a dosis altas de rosuvastatina).",
    },
    "MT-RNR1": {
        "nombre_claro": "Gen mitocondrial MT-RNR1 (protección del oído frente a ciertos antibióticos)",
        "como_funciona": (
            "Una variante en este gen mitocondrial hace que el oído interno sea extremadamente sensible a una familia específica de antibióticos llamados aminoglucósidos (como gentamicina o amikacina): "
            "incluso una sola dosis puede dañar la audición permanentemente. Como existen muchísimos antibióticos alternativos seguros, anotarlo en tus antecedentes protege tu audición de por vida."
        ),
        "pregunta_al_medico": "Doctor, tengo una alerta en MT-RNR1: ¿podemos confirmarla y dejar una alerta permanente para evitar antibióticos aminoglucósidos salvo emergencia sin alternativa?",
        "antecedente_corto": "ALERTA AUDITIVA MT-RNR1: evitar antibióticos aminoglucósidos (gentamicina, amikacina, tobramicina, neomicina).",
    },
    "RYR1": {
        "nombre_claro": "Gen RYR1 (seguridad con anestesia en quirófano)",
        "como_funciona": (
            "En la vida diaria no causa síntomas, pero ante ciertos gases anestésicos inhalados o succinilcolina durante una cirugía puede desencadenar una reacción grave llamada hipertermia maligna. "
            "Avisando al anestesiólogo antes de operar, se usa anestesia intravenosa segura y la cirugía transcurre sin riesgo."
        ),
        "pregunta_al_medico": "Doctor / Anestesiólogo: tengo una variante en RYR1; ¿confirmamos plan anestésico libre de gases volátiles y succinilcolina (anestesia intravenosa total)?",
        "antecedente_corto": "ALERTA DE ANESTESIA RYR1: prohibir anestésicos volátiles y succinilcolina (usar anestesia intravenosa total).",
    },
    "APOE": {
        "nombre_claro": "Gen APOE (protegido en bóveda condicional)",
        "como_funciona": (
            "En personas sin síntomas no diagnostica demencia y los hábitos protectores del cerebro funcionan igual sin conocerlo. "
            "Solo se vuelve indispensable para el neurólogo si alguna vez se evalúan medicamentos biológicos anti-amiloide nuevos (lecanemab/donanemab), por seguridad frente a inflamación o sangrado cerebral."
        ),
        "pregunta_al_medico": "Doctor, ¿qué medidas preventivas cardiovasculares, de sueño, audición y ejercicio son más efectivas hoy para cuidar mi salud cerebral?",
        "antecedente_corto": "Dato APOE resguardado en bóveda condicional (relevante solo ante eventual evaluación de anticuerpos anti-amiloide).",
    },
    "NUDT15": {
        "nombre_claro": "Enzima NUDT15 (seguridad con inmunosupresores como azatioprina)",
        "como_funciona": (
            "NUDT15 ayuda a inactivar medicamentos inmunosupresores llamados tiopurinas (azatioprina, mercaptopurina). "
            "Si trabaja muy lento, el medicamento se acumula y puede bajar peligrosamente las defensas (glóbulos blancos), por lo que existen alternativas mucho más seguras."
        ),
        "pregunta_al_medico": "Doctor, tengo variante en NUDT15: si alguna vez requiero un inmunosupresor, ¿evitamos azatioprina/mercaptopurina y elegimos otra opción?",
        "antecedente_corto": "Variante NUDT15 (alto riesgo de toxicidad medular con azatioprina / 6-mercaptopurina).",
    },
    "UGT1A1": {
        "nombre_claro": "Enzima hepática UGT1A1 (bilirrubina y quimioterapia irinotecán)",
        "como_funciona": (
            "UGT1A1 elimina bilirrubina (a veces da ictericia benigna leve sin importancia) y también elimina el fármaco oncológico irinotecán. "
            "Si está reducida, un oncólogo ajusta la dosis inicial para evitar diarrea severa o bajada de defensas."
        ),
        "pregunta_al_medico": "Doctor, tengo variante en UGT1A1: ¿debemos dejarla registrada en caso de requerir medicamentos que dependan de esta vía hepática?",
        "antecedente_corto": "Variante hepática UGT1A1 (ajustar dosis si alguna vez se indica irinotecán).",
    },
    "DPYD": {
        "nombre_claro": "Enzima DPYD (seguridad con quimioterapias 5-FU / capecitabina)",
        "como_funciona": (
            "La enzima DPYD elimina las fluoropirimidinas (5-FU y capecitabina). Si falta o funciona parcialmente, el cuerpo no puede despejar la dosis completa; "
            "conocerlo antes de un tratamiento permite ajustar la dosis o cambiar de esquema de forma segura."
        ),
        "pregunta_al_medico": "Doctor, tengo un hallazgo en DPYD: ¿confirmamos su estado en laboratorio clínico antes de cualquier esquema con fluoropirimidinas?",
        "antecedente_corto": "Variante DPYD (requiere ajuste o alternativa si se indican fluoropirimidinas 5-FU / capecitabina).",
    },
    "ALDH2": {
        "nombre_claro": "Enzima ALDH2 (eliminación del alcohol y acetaldehído)",
        "como_funciona": (
            "Cuando bebes alcohol, el cuerpo lo convierte en acetaldehído (una sustancia tóxica) y la enzima ALDH2 lo limpia. "
            "Si esta enzima trabaja lento, aparece enrojecimiento facial y el acetaldehído se acumula, multiplicando el riesgo de cáncer de esófago. "
            "Nunca tomes antiácidos o antihistamínicos para 'tapar el rubor', porque ocultan el aviso sin limpiar la toxina."
        ),
        "pregunta_al_medico": "Doctor, tengo variante ALDH2: ¿además de evitar alcohol, conviene recordar que la nitroglicerina sublingual puede tener menor efecto en mí?",
        "antecedente_corto": "Variante ALDH2 (sensibilidad al alcohol/acetaldehído; posible menor respuesta a nitroglicerina sublingual).",
    },
    "APOL1": {
        "nombre_claro": "Gen APOL1 (protección renal frente a presión alta y antiinflamatorios)",
        "como_funciona": (
            "Ciertas combinaciones en APOL1 aumentan la vulnerabilidad del riñón cuando hay hipertensión o inflamación (salvo si coexiste la variante protectora p.N264K). "
            "Mantener la presión arterial bien controlada, evitar antiinflamatorios de venta libre (ibuprofeno/naproxeno) y medir proteína en orina anualmente protege los riñones."
        ),
        "pregunta_al_medico": "Doctor, ¿podemos incluir control anual de albúmina en orina (UACR) y revisar mi meta de presión arterial para cuidar mis riñones?",
        "antecedente_corto": "Perfil renal APOL1 (evitar antiinflamatorios AINEs de venta libre; vigilar presión arterial y albúmina en orina).",
    },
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
                "pueden desencadenar una reacción severa en la piel. Confirmarlo en laboratorio clínico permite elegir alternativas 100 % seguras desde el primer día."
            ),
            "pregunta_al_medico": f"Doctor, antes de iniciar medicamentos asociados a {key}, ¿confirmamos la tipificación HLA en laboratorio clínico o elegimos una alternativa segura?",
            "antecedente_corto": f"Marcador inmunológico {key} (verificar antes de carbamazepina, alopurinol o abacavir).",
        }
    return {
        "nombre_claro": f"Hallazgo evaluado en {gene}",
        "como_funciona": (
            "Este marcador se compara contra guías clínicas internacionales para ver si aporta información útil sobre medicamentos, "
            "controles preventivos o si requiere confirmación en un laboratorio médico acreditado."
        ),
        "pregunta_al_medico": f"Doctor, ¿cómo debemos interpretar y registrar este hallazgo de {gene} en mis antecedentes médicos?",
        "antecedente_corto": f"Hallazgo en {gene} revisado con el Cubo v3.1.",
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
                "sirve como señal orientativa, pero requiere laboratorio clínico acreditado para confirmar."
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
                    "o un exoma no lee zonas no codificantes ni puntajes poligénicos)."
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

        rows.append(
            {
                "marcador": cell.gene_or_domain,
                "nombre_claro": _plain_mechanism_for(cell.gene_or_domain)["nombre_claro"],
                "estado_comparabilidad": status,
                "motivo_categoria": reason_cat,
                "explicacion_clara": explanation,
                "modalidad_sugerida": cell.next_exam_recommendation.title
                if cell.next_exam_recommendation.modality != "none"
                else "No requiere otro examen genético",
                "fuentes_evidencia": cell.meaning_block.evidence_citations,
            }
        )
    return rows


def render_patient_card(
    response: CubeSliceResponse, caregiver_mode: bool = False
) -> dict[str, Any]:
    """Project a CubeSliceResponse into plain Spanish cards with anti-nocebo, doctor questions & coverage audit."""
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
            "pregunta_sugerida_medico": mech["pregunta_al_medico"],
            "que_si_significa": cell.meaning_block.what_it_means_yes,
            "que_no_significa": cell.meaning_block.what_it_does_not_mean_no,
            "relevancia_hoy_vs_futuro": cell.meaning_block.relevance_now_vs_future,
            "frecuencia_natural_100": cell.meaning_block.natural_frequency_per_100,
            "icon_array_10x10": icon_array,
            "fuentes_evidencia": cell.meaning_block.evidence_citations,
            "siguiente_examen": {
                "modalidad": cell.next_exam_recommendation.modality,
                "titulo": cell.next_exam_recommendation.title,
                "urgencia": cell.next_exam_recommendation.urgency,
                "costo_orientativo": cell.next_exam_recommendation.cost_usd,
                "tat": cell.next_exam_recommendation.tat,
                "por_que": cell.next_exam_recommendation.rationale,
                "que_no_pedir": cell.next_exam_recommendation.what_not_to_order,
            },
            "acciones_dia_a_dia": {
                "capa": cell.daily_modifiable_actions.layer,
                "reduccion_relativa_pct": cell.daily_modifiable_actions.rrr_pct,
                "reduccion_absoluta_eventos": (
                    icon_array["prevented_in_denominator"] if icon_array else None
                ),
                "nnt_texto": cell.daily_modifiable_actions.nnt_text,
                "habitos_concretos": cell.daily_modifiable_actions.routine_actions,
                "regla_no_sustitucion": cell.daily_modifiable_actions.non_substitution_guardrail,
                "senales_alarma_urgencias": cell.daily_modifiable_actions.red_flags,
            },
            "origen_datos": cell.provenance_detail,
        }
        if ep == "SUPPRESSED_NON_ACTIONABLE":
            filtered_noise_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "por_que_se_filtro": cell.meaning_block.what_it_does_not_mean_no,
                    "guion_consulta": cell.clinician_handover_block.gp_15sec_noise_script,
                    "repetir_adn": False,
                }
            )
        elif ep == "INDETERMINATE_BLIND_SPOT":
            blind_spot_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "nombre_claro": mech["nombre_claro"],
                    "explicacion": cell.meaning_block.what_it_means_yes,
                    "advertencia": cell.meaning_block.what_it_does_not_mean_no,
                    "examen_que_si_lo_lee": cell.next_exam_recommendation.title,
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
                    "explicacion": cell.meaning_block.what_it_means_yes,
                    "que_hacer_hoy": cell.daily_modifiable_actions.routine_actions,
                }
            )
        elif ep == "VUS_UNCERTAIN_MONITOR":
            vus_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "nombre_claro": mech["nombre_claro"],
                    "hgvs": cell.provenance_detail.get("hgvs_c") or "",
                    "estado": "En pausa científica (variante incierta)",
                    "que_si_significa": cell.meaning_block.what_it_means_yes,
                    "que_no_significa": cell.meaning_block.what_it_does_not_mean_no,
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

    return {
        "lens": "CAREGIVER_PROXY" if caregiver_mode else "PATIENT_PLAIN",
        "titular_principal": headline,
        "alertas_urgentes_hoy": response.active_hard_stops,
        "overrides_bioquimicos": response.orthogonal_overrides,
        "tarjetas_accionables": priority_cards,
        "antecedentes_y_preguntas_medico": {
            "confirmados_para_anexar": genetic_history_confirmed,
            "pendientes_de_confirmar": genetic_history_pending,
            "preguntas_clave_consulta": doctor_questions,
        },
        "auditoria_comparabilidad_cubo": _build_coverage_comparability_audit(response),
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
