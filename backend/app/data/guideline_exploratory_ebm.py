"""Evidence-Based Medicine (EBM / MBE) Exploratory Alternatives Catalog across all 13 Clinical Guidelines.

PURPOSE (100% No-SaMD / Clean-Room Commercial Cube):
- Supports clinicians, pharmacists, students, caregivers, and patients when a guideline's primary
  first-line agent is unavailable (stockout/formulary), not tolerated, or contraindicated.
- 100% original bibliographic syntheses with official society evidence grades (ESC Class/Level,
  ADA Grade, KDIGO 1A/2B, GINA/GOLD Evidence, GRADE Strong/Conditional, CPIC Level A).
- Always states honest expected benefit vs. first-line therapy, practical usage guidance,
  precautions/monitoring, and a non-prescriptive reminder to individualize with the clinician.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ExploratoryOptionSpec:
    option_id: str
    guideline_id: str
    scenario_codes: tuple[str, ...]  # "unavailable" | "intolerance" | "contraindication" | "add_on_control"
    when_absent_or_needed_es: str
    drug_or_class_es: str
    example_inns_en: tuple[str, ...]
    example_drugs_es: tuple[str, ...]
    evidence_grade_es: str
    evidence_certainty_tier: str  # "high" | "moderate" | "conditional" | "limited"
    evidence_scale_note_es: str
    benefit_vs_first_line_es: str
    usage_recommendations_es: tuple[str, ...]
    cautions_and_monitoring_es: tuple[str, ...]
    patient_plain_es: str
    official_source_url: str
    # Safety cross-check metadata against current patient profile
    avoid_in_pregnancy: bool = False
    avoid_in_pediatric_u8: bool = False
    renal_caution_ckd: bool = False
    hepatic_caution: bool = False
    allergy_tags: tuple[str, ...] = field(default_factory=tuple)
    older_adult_caution: bool = False
    # Contextual scoping for multi-condition umbrella guidelines (PGx, HIV/TB, HF/AF, AWaRe, Ambulatory Core):
    # When non-empty during an active patient consultation, this option is shown ONLY if the active regimen
    # intersects `relevant_when_inns` (or matches `relevant_when_profile_flags`). In standalone /guias catalog
    # browsing (no active regimen), all options remain browsable.
    relevant_when_inns: tuple[str, ...] = field(default_factory=tuple)
    relevant_when_profile_flags: tuple[str, ...] = field(default_factory=tuple)
    # Explicit active INNs this alternative replaces when selected in ActionPlanBuilder (never replaces bystander drugs!)
    replaces_inns_en: tuple[str, ...] = field(default_factory=tuple)


_HIV_NRTI_SCOPE_INNS: tuple[str, ...] = (
    "abacavir", "lamivudine", "emtricitabine", "tenofovir disoproxil", "tenofovir alafenamide", "zidovudine",
)
_HIV_ANCHOR_SCOPE_INNS: tuple[str, ...] = (
    "darunavir", "atazanavir", "lopinavir", "ritonavir", "cobicistat",
    "dolutegravir", "bictegravir", "elvitegravir", "doravirine", "rilpivirine", "efavirenz",
)
_HIV_SCOPE_INNS: tuple[str, ...] = _HIV_NRTI_SCOPE_INNS + _HIV_ANCHOR_SCOPE_INNS
_TB_SCOPE_INNS: tuple[str, ...] = ("rifampin", "isoniazid", "pyrazinamide", "ethambutol", "rifabutin")


EXPLORATORY_ALTERNATIVES_BY_GUIDELINE: dict[str, tuple[ExploratoryOptionSpec, ...]] = {
    # 1. HYPERTENSION (ESC 2024 / AHA-ACC / WHO HEARTS)
    "hypertension_esc_2024": (
        ExploratoryOptionSpec(
            option_id="hta_alt_ccb_monotherapy",
            guideline_id="hypertension_esc_2024",
            scenario_codes=("unavailable", "intolerance", "contraindication"),
            when_absent_or_needed_es="En ausencia de IECA/ARA-II (tos, angioedema, hiperkalemia, embarazo o falta de stock)",
            drug_or_class_es="Calcioantagonista dihidropiridínico (Amlodipino / Nifedipino LP / Lercanidipino)",
            example_inns_en=("amlodipine", "nifedipine", "lercanidipine"),
            example_drugs_es=("Amlodipino", "Nifedipino LP", "Lercanidipino"),
            evidence_grade_es="Clase I · Nivel A (ESC 2024)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="ESC: Clase I = recomendado por beneficio demostrado; Nivel A = múltiples ensayos clínicos aleatorizados.",
            benefit_vs_first_line_es="Reducción tensional y prevención de ACV equivalentes a IECA/ARA-II; no ofrece el mismo efecto antiproteinúrico renal directo que el bloqueo SRAA.",
            usage_recommendations_es=(
                "Toma 1 vez al día a hora constante (mañana o noche según tolerancia); no requiere control inicial urgente de potasio ni creatinina.",
                "Nifedipino de liberación prolongada (LP) cuenta con amplio respaldo también en hipertensión gestacional.",
                "Si aparece edema de tobillos con amlodipino, suele valorarse ajustar dosis, cambiar a lercanidipino o combinar con IECA/ARA-II cuando es posible.",
            ),
            cautions_and_monitoring_es=(
                "Vigilar edema maleolar (evitar prescribir diurético de asa solo para tratar ese edema: cascada de prescripción).",
                "No triturar comprimidos de liberación prolongada (nifedipino LP).",
            ),
            patient_plain_es="Si no puedes usar medicamentos como enalapril o losartán (por tos, embarazo o falta en farmacia), amlodipino o nifedipino de acción prolongada son alternativas con respaldo científico muy alto.",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Elevated-Blood-Pressure-and-Hypertension",
        ),
        ExploratoryOptionSpec(
            option_id="hta_alt_thiazide_like",
            guideline_id="hypertension_esc_2024",
            scenario_codes=("unavailable", "intolerance", "add_on_control"),
            when_absent_or_needed_es="Si falta calcioantagonista o como complemento accesible en red pública",
            drug_or_class_es="Diurético tipo tiazida o similar (Indapamida / Clortalidona / Hidroclorotiazida)",
            example_inns_en=("indapamide", "chlorthalidone", "hydrochlorothiazide"),
            example_drugs_es=("Indapamida", "Clortalidona", "Hidroclorotiazida"),
            evidence_grade_es="Clase I · Nivel A (ESC 2024 / ACC-AHA)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Evidencia sólida de reducción de eventos cardiovasculares e insuficiencia cardíaca en ensayos clásicos y modernos.",
            benefit_vs_first_line_es="Alta eficacia en reducción de presión sistólica (especialmente en adultos mayores) y prevención de IC; indapamida y clortalidona tienen acción más sostenida de 24 h.",
            usage_recommendations_es=(
                "Tomar preferentemente por la mañana para evitar levantarse a orinar de noche.",
                "Suele combinarse con IECA/ARA-II cuando están disponibles para equilibrar el potasio sérico.",
            ),
            cautions_and_monitoring_es=(
                "Controlar sodio (Na+), potasio (K+) y ácido úrico tras inicio o ajuste (precaución en gota o hiponatremia previa).",
                "Menor eficacia antihipertensiva aislada si TFGe <30 mL/min (valorar clortalidona o diurético de asa en ERC avanzada).",
            ),
            patient_plain_es="Los diuréticos suaves de toma matinal como indapamida o hidroclorotiazida ayudan a controlar la presión con respaldo alto y amplio acceso público.",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Elevated-Blood-Pressure-and-Hypertension",
            avoid_in_pregnancy=True,
            renal_caution_ckd=True,
            allergy_tags=("sulfonamide",),
        ),
        ExploratoryOptionSpec(
            option_id="hta_alt_spironolactone_resistant",
            guideline_id="hypertension_esc_2024",
            scenario_codes=("add_on_control", "unavailable"),
            when_absent_or_needed_es="Cuando la presión sigue elevada pese a 3 fármacos o faltan opciones de combinación fija",
            drug_or_class_es="Antagonista mineralocorticoide (Espironolactona / Eplerenona)",
            example_inns_en=("spironolactone", "eplerenone"),
            example_drugs_es=("Espironolactona", "Eplerenona"),
            evidence_grade_es="Clase IIa · Nivel B (ESC 2024 · Ensayo PATHWAY-2)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="ESC Clase IIa = razonable considerar con evidencia consistente; superior a doxazosina y bisoprolol en HTA resistente.",
            benefit_vs_first_line_es="Mayor descenso tensional adicional en hipertensión resistente; opción de bajo costo ampliamente disponible en formularios públicos.",
            usage_recommendations_es=(
                "Habitualmente empleada a dosis bajas (ej. 25 mg/día según indicación médica) junto a comida para mejorar absorción.",
                "Eplerenona es alternativa cuando espironolactona produce ginecomastia o sensibilidad mamaria.",
            ),
            cautions_and_monitoring_es=(
                "Exige confirmar potasio sérico (<4,5–5,0 mEq/L) y TFGe (evitar si TFGe <30 mL/min o hiperkalemia).",
                "Vigilar combinación con IECA/ARA-II, trimetoprim o sustitutos de sal con potasio.",
            ),
            patient_plain_es="Cuando la presión cuesta controlarse con los esquemas iniciales, dosis bajas de espironolactona suelen ofrecer un apoyo importante bajo control de sangre (potasio y riñón).",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Elevated-Blood-Pressure-and-Hypertension",
            avoid_in_pregnancy=True,
            renal_caution_ckd=True,
        ),
        ExploratoryOptionSpec(
            option_id="hta_alt_pregnancy_labetalol",
            guideline_id="hypertension_esc_2024",
            scenario_codes=("contraindication", "unavailable"),
            when_absent_or_needed_es="Durante embarazo o búsqueda gestacional (cuando IECA y ARA-II están contraindicados)",
            drug_or_class_es="Labetalol o Metildopa (perfil gestacional de referencia)",
            example_inns_en=("labetalol", "methyldopa"),
            example_drugs_es=("Labetalol", "Metildopa"),
            evidence_grade_es="Clase I · Nivel B (ESC 2024 · Embarazo)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Recomendación de primera elección específica en guías obstétricas y ESC para hipertensión durante el embarazo.",
            benefit_vs_first_line_es="Seguridad fetal documentada en reemplazo obligatorio de IECA/ARA-II; metildopa es alternativa histórica cuando labetalol o nifedipino LP no están disponibles o hay asma.",
            usage_recommendations_es=(
                "Administrar en dosis repartidas constantes según indicación obstétrica; labetalol suele preferirse junto a nifedipino LP.",
                "En posparto, reevaluar metildopa por asociación descrita con síntomas depresivos posparto.",
            ),
            cautions_and_monitoring_es=(
                "Evitar labetalol en asma bronquial activa o bradicardia marcada (preferir nifedipino LP o metildopa).",
                "Vigilar función hepática y somnolencia con metildopa.",
            ),
            patient_plain_es="En el embarazo no se usan losartán ni enalapril; las alternativas seguras y respaldadas que evalúa el equipo médico son labetalol, nifedipino de acción prolongada o metildopa.",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Elevated-Blood-Pressure-and-Hypertension",
            hepatic_caution=True,
            relevant_when_profile_flags=("pregnant",),
        ),
    ),

    # 2. HEART FAILURE & AF (ESC)
    "heart_failure_af_esc": (
        ExploratoryOptionSpec(
            option_id="hf_alt_acei_for_arni",
            guideline_id="heart_failure_af_esc",
            scenario_codes=("unavailable", "intolerance"),
            when_absent_or_needed_es="Cuando no hay acceso o cobertura a sacubitrilo/valsartán (ARNI)",
            drug_or_class_es="IECA con evidencia en IC (Enalapril / Ramipril / Lisinopril) o ARA-II (Candesartán / Valsartán)",
            example_inns_en=("enalapril", "ramipril", "candesartan", "valsartan"),
            example_drugs_es=("Enalapril", "Ramipril", "Candesartán", "Valsartán"),
            evidence_grade_es="Clase I · Nivel A (ESC IC 2021/2023)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Pilar histórico con reducción demostrada de mortalidad y hospitalizaciones en IC-FEr.",
            benefit_vs_first_line_es="Amplia disponibilidad y bajo costo en sistemas públicos; aunque ARNI aporta beneficio adicional sobre IECA, un IECA (o ARA-II si hay tos) sigue siendo pilar Clase I-A indispensable.",
            usage_recommendations_es=(
                "Titular progresivamente hacia dosis objetivo toleradas revisando presión arterial, creatinina y potasio.",
                "Si más adelante se cambia de IECA a sacubitrilo/valsartán, respetar obligatoriamente 36 horas de lavado.",
            ),
            cautions_and_monitoring_es=(
                "Control de TFGe y K+ a las 1–2 semanas de cada escalada de dosis.",
                "Contraindicados en embarazo o antecedente de angioedema (usar precaución también con ARA-II).",
            ),
            patient_plain_es="Si sacubitrilo/valsartán no está disponible o cubierto, enalapril, ramipril o candesartán/valsartán son alternativas muy bien estudiadas que protegen el corazón.",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Acute-and-Chronic-Heart-Failure",
            avoid_in_pregnancy=True,
            renal_caution_ckd=True,
            relevant_when_inns=(
                "sacubitril/valsartan", "enalapril", "ramipril", "lisinopril", "perindopril",
                "candesartan", "valsartan", "losartan", "spironolactone", "eplerenone",
                "furosemide", "torasemide", "bisoprolol", "carvedilol", "metoprolol", "nebivolol",
                "empagliflozin", "dapagliflozin", "digoxin", "ivabradine",
            ),
        ),
        ExploratoryOptionSpec(
            option_id="af_alt_vka_for_doac",
            guideline_id="heart_failure_af_esc",
            scenario_codes=("unavailable", "contraindication"),
            when_absent_or_needed_es="Cuando no hay acceso a ACOD (apixabán/rivaroxabán), en válvula mecánica o TFGe muy baja (<15 mL/min)",
            drug_or_class_es="Antagonista de vitamina K (Warfarina / Acenocumarol) con control de INR",
            example_inns_en=("warfarin", "acenocoumarol"),
            example_drugs_es=("Warfarina", "Acenocumarol"),
            evidence_grade_es="Clase I · Nivel A (ESC FA 2024)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Anticoagulación de alta eficacia demostrada cuando el tiempo en rango terapéutico (TTR) supera el 70 %.",
            benefit_vs_first_line_es="Protección tromboembólica alta y acceso universal en redes públicas; exige mayor monitoreo (INR) y tiene más interacciones alimentarias/farmacológicas que los ACOD.",
            usage_recommendations_es=(
                "Mantener un aporte estable (no prohibido) de vegetales verdes con vitamina K y tomar siempre a la misma hora (frecuentemente tarde/noche).",
                "Apuntar a un control regular de INR para mantener tiempo en rango terapéutico alto (TTR ≥70 %).",
            ),
            cautions_and_monitoring_es=(
                "Revisar INR a los 3–5 días tras iniciar o suspender antibióticos, antifúngicos, amiodarona o suplementos.",
                "Evitar AINE y suplementos herbales con riesgo hemorrágico (ginkgo, ajo concentrado, hierba de San Juan).",
            ),
            patient_plain_es="Cuando los anticoagulantes directos no están disponibles o no corresponden por el tipo de válvula, warfarina o acenocumarol bien controlados con examen de INR ofrecen protección muy sólida.",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Atrial-Fibrillation",
            avoid_in_pregnancy=True,
            relevant_when_inns=("apixaban", "rivaroxaban", "dabigatran", "edoxaban", "warfarin", "acenocoumarol"),
        ),
        ExploratoryOptionSpec(
            option_id="hf_alt_ivabradine_digoxin",
            guideline_id="heart_failure_af_esc",
            scenario_codes=("intolerance", "add_on_control"),
            when_absent_or_needed_es="Intolerancia a dosis objetivo de betabloqueador o frecuencia cardíaca aún elevada en IC-FEr",
            drug_or_class_es="Ivabradina (en ritmo sinusal ≥70 lpm) o Digoxina (control sintomático / FA)",
            example_inns_en=("ivabradine", "digoxin"),
            example_drugs_es=("Ivabradina", "Digoxina"),
            evidence_grade_es="Clase IIa · Nivel B (Ivabradina) · Clase IIb · Nivel B (Digoxina)",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="ESC Clase IIa/IIb: coadyuvantes útiles para reducir hospitalizaciones o controlar frecuencia sin reemplazar los 4 pilares.",
            benefit_vs_first_line_es="Ivabradina reduce hospitalizaciones por IC en ritmo sinusal cuando el betabloqueador está en máxima dosis tolerada; digoxina ayuda al control de frecuencia en reposo en FA sin bajar la presión.",
            usage_recommendations_es=(
                "Ivabradina debe tomarse con comidas (2 veces/día) y solo actúa en ritmo sinusal (no sirve en fibrilación auricular).",
                "Digoxina suele mantenerse a dosis bajas controlando función renal y potasio.",
            ),
            cautions_and_monitoring_es=(
                "Digoxina tiene margen estrecho: vigilar intoxicación (náuseas, visión amarillenta/halos, bradicardia), sobre todo en ERC, hipokalemia o uso junto a amiodarona/claritromicina.",
                "Ivabradina interactúa con inhibidores fuertes de CYP3A4 y diltiazem/verapamilo.",
            ),
            patient_plain_es="Si el betabloqueador no se tolera en dosis altas o el pulso sigue rápido, el cardiólogo puede evaluar apoyos como ivabradina o digoxina bajo vigilancia.",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Acute-and-Chronic-Heart-Failure",
            renal_caution_ckd=True,
            older_adult_caution=True,
            relevant_when_inns=(
                "bisoprolol", "carvedilol", "metoprolol", "nebivolol", "digoxin", "ivabradine",
                "furosemide", "torasemide", "sacubitril/valsartan", "spironolactone", "eplerenone",
                "amiodarone", "diltiazem", "verapamil",
            ),
        ),
    ),

    # 3. DYSLIPIDEMIA (ESC/EAS 2025)
    "dyslipidemia_esc_eas_2025": (
        ExploratoryOptionSpec(
            option_id="lip_alt_ezetimibe_combo",
            guideline_id="dyslipidemia_esc_eas_2025",
            scenario_codes=("intolerance", "add_on_control", "unavailable"),
            when_absent_or_needed_es="Intolerancia muscular a dosis altas de estatina o falta de estatina de alta intensidad",
            drug_or_class_es="Ezetimiba (sola en intolerancia total o sumada a dosis baja/intermitente de estatina)",
            example_inns_en=("ezetimibe",),
            example_drugs_es=("Ezetimiba",),
            evidence_grade_es="Clase I · Nivel B (ESC/EAS 2025 · Ensayo IMPROVE-IT)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Respaldo de ensayo clínico de desenlaces cardiovasculares y perfil muscular muy favorable.",
            benefit_vs_first_line_es="Reduce c-LDL ~18–22 % en monoterapia (menos potente que una estatina alta sola), pero combinada con dosis baja de estatina alcanza descensos cercanos a estatinas de alta dosis con mínimas mialgias.",
            usage_recommendations_es=(
                "1 comprimido al día a cualquier hora, con o sin alimentos; compatible con casi todos los medicamentos diarios.",
                "Suele ser el primer paso en estrategias paso a paso de intolerancia parcial a estatinas.",
            ),
            cautions_and_monitoring_es=(
                "Perfil de seguridad muy favorable; vigilar perfil lipídico a las 6–12 semanas.",
                "Separar de resinas fijadoras de ácidos biliares si se usan concomitantemente.",
            ),
            patient_plain_es="Si las estatinas te causaron dolor muscular o no están disponibles en dosis altas, ezetimiba es una alternativa oral muy bien tolerada que baja el colesterol LDL.",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Dyslipidaemias-Management-of",
        ),
        ExploratoryOptionSpec(
            option_id="lip_alt_bempedoic",
            guideline_id="dyslipidemia_esc_eas_2025",
            scenario_codes=("intolerance", "add_on_control"),
            when_absent_or_needed_es="Intolerancia documentada a estatinas o necesidad de descenso adicional oral de c-LDL",
            drug_or_class_es="Ácido bempedoico (solo o combinado con ezetimiba)",
            example_inns_en=("bempedoic acid",),
            example_drugs_es=("Ácido bempedoico",),
            evidence_grade_es="Clase I · Nivel B en intolerancia a estatinas (ESC/EAS 2025 · CLEAR Outcomes)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Ensayo aleatorizado CLEAR Outcomes demostró reducción significativa de eventos CV mayores en intolerantes a estatinas.",
            benefit_vs_first_line_es="Se activa casi exclusivamente en el hígado (no en el músculo esquelético), evitando las mialgias típicas; combinado con ezetimiba logra ~38 % de reducción de c-LDL.",
            usage_recommendations_es=(
                "Toma 1 vez al día con o sin alimentos; valorar combinación con ezetimiba para aproximar la potencia de una estatina moderada-alta.",
            ),
            cautions_and_monitoring_es=(
                "Puede elevar modestamente el ácido úrico y precipitar brotes en personas con antecedente de gota.",
                "Evitar junto a simvastatina >20 mg o pravastatina >40 mg (aumenta exposición de esas estatinas).",
            ),
            patient_plain_es="El ácido bempedoico actúa en el hígado sin afectar al músculo, siendo una opción moderna con buena evidencia para personas que no toleran estatinas.",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Dyslipidaemias-Management-of",
            avoid_in_pregnancy=True,
        ),
        ExploratoryOptionSpec(
            option_id="lip_alt_low_cyp_statin",
            guideline_id="dyslipidemia_esc_eas_2025",
            scenario_codes=("intolerance", "contraindication", "unavailable"),
            when_absent_or_needed_es="Cuando atorvastatina/simvastatina chocan por CYP3A4 o falta rosuvastatina",
            drug_or_class_es="Estatina con mínima interacción CYP3A4 (Pravastatina / Pitavastatina / Rosuvastatina a días alternos)",
            example_inns_en=("pravastatin", "pitavastatin", "rosuvastatin"),
            example_drugs_es=("Pravastatina", "Pitavastatina", "Rosuvastatina"),
            evidence_grade_es="Clase I–IIa · Nivel B (ESC/EAS)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Estrategia avalada por guías europeas ante polimedicación con inhibidores de CYP3A4 o mialgias previas.",
            benefit_vs_first_line_es="Pravastatina y pitavastatina tienen potencia moderada (menor que rosuvastatina 20–40 mg), pero excelente compatibilidad en polimedicación (antirretrovirales, macrólidos, calcioantagonistas).",
            usage_recommendations_es=(
                "En intolerancia muscular previa, las guías contemplan reintroducir una estatina distinta a dosis baja o incluso en días alternos (p. ej. rosuvastatina) antes de descartar toda la clase.",
            ),
            cautions_and_monitoring_es=(
                "Evitar combinación con gemfibrozilo; vigilar síntomas musculares nuevos y revisar interacción de rosuvastatina con ciclosporina.",
            ),
            patient_plain_es="Cuando una estatina choca con otros medicamentos diarios o produce molestias, cambiar a otra estatina más compatible (como pravastatina o pitavastatina) suele resolver el problema.",
            official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Dyslipidaemias-Management-of",
            avoid_in_pregnancy=True,
        ),
    ),

    # 4. DIABETES TIPO 2 (ADA 2026)
    "diabetes_t2_ada_2026": (
        ExploratoryOptionSpec(
            option_id="dm2_alt_sglt2_for_glp1",
            guideline_id="diabetes_t2_ada_2026",
            scenario_codes=("unavailable", "intolerance"),
            when_absent_or_needed_es="Cuando falta o no hay acceso/tolerancia GI a agonistas GLP-1 (semaglutida/tirzepatida)",
            drug_or_class_es="Inhibidor SGLT2 oral (Empagliflozina / Dapagliflozina)",
            example_inns_en=("empagliflozin", "dapagliflozin"),
            example_drugs_es=("Empagliflozina", "Dapagliflozina"),
            evidence_grade_es="ADA Grado A · KDIGO 1A · ESC Clase I-A",
            evidence_certainty_tier="high",
            evidence_scale_note_es="ADA Grado A: ensayos clínicos aleatorizados masivos con beneficio demostrado en IC, ERC y mortalidad CV.",
            benefit_vs_first_line_es="Menor pérdida de peso que semaglutida/tirzepatida, pero protección renal e insuficiencia cardíaca de primer nivel, administración oral sencilla y creciente acceso genérico/público.",
            usage_recommendations_es=(
                "1 comprimido oral al día (habitualmente mañana) con o sin alimentos; hidratación regular adecuada.",
                "Aplicar reglas de «días de enfermedad»: consultar pausa temporal ante vómitos, diarrea intensa, ayuno prolongado o cirugía (3–4 días previos).",
            ),
            cautions_and_monitoring_es=(
                "Vigilar infecciones micóticas genitales benignas (higiene diaria) y riesgo raro de cetoacidosis euglucémica en deshidratación/ayuno.",
                "Un leve descenso inicial de TFGe es esperado y hemodinámico.",
            ),
            patient_plain_es="Si semaglutida no está disponible o provoca malestar estomacal, empagliflozina o dapagliflozina en pastilla diaria protegen con evidencia muy sólida el corazón y los riñones.",
            official_source_url="https://diabetesjournals.org/care/standards-of-care",
            avoid_in_pregnancy=True,
        ),
        ExploratoryOptionSpec(
            option_id="dm2_alt_dpp4",
            guideline_id="diabetes_t2_ada_2026",
            scenario_codes=("unavailable", "intolerance", "contraindication"),
            when_absent_or_needed_es="Intolerancia digestiva a metformina, ERC avanzada (<30 mL/min) o falta de GLP-1/iSGLT2",
            drug_or_class_es="Inhibidor DPP-4 (Linagliptina / Sitagliptina / Vildagliptina)",
            example_inns_en=("linagliptin", "sitagliptin", "vildagliptin"),
            example_drugs_es=("Linagliptina", "Sitagliptina", "Vildagliptina"),
            evidence_grade_es="ADA Grado A (eficacia glucémica y seguridad en hipoglucemia)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Respaldo robusto para control glucémico seguro y neutro en peso; efecto neutro (no superior) en eventos CV mayores.",
            benefit_vs_first_line_es="Excelente tolerancia digestiva y riesgo muy bajo de hipoglucemia (ideal en adultos mayores frágiles); a diferencia de SGLT2/GLP-1 no aporta protección cardiorrenal directa adicional.",
            usage_recommendations_es=(
                "Linagliptina NO requiere ajuste de dosis incluso en enfermedad renal avanzada; sitagliptina sí requiere ajustar según TFGe.",
                "Nunca combinar un iDPP-4 junto con un agonista GLP-1 (mecanismo redundante).",
            ),
            cautions_and_monitoring_es=(
                "Suspender y consultar ante dolor abdominal intenso persistente (señal rara de pancreatitis).",
                "Vigilar saxagliptina en insuficiencia cardíaca (preferir linagliptina o sitagliptina).",
            ),
            patient_plain_es="Son pastillas muy bien toleradas que no producen bajones de azúcar ni malestar estomacal; son una alternativa segura cuando no se puede tomar metformina o en personas mayores.",
            official_source_url="https://diabetesjournals.org/care/standards-of-care",
        ),
        ExploratoryOptionSpec(
            option_id="dm2_alt_gliclazide_cost",
            guideline_id="diabetes_t2_ada_2026",
            scenario_codes=("unavailable", "add_on_control"),
            when_absent_or_needed_es="Cuando el acceso/costo limita GLP-1 o iSGLT2 en formularios públicos básicos",
            drug_or_class_es="Sulfonilurea de menor riesgo hipoglucémico (Gliclazida LM / Glimepirida)",
            example_inns_en=("gliclazide", "glimepiride"),
            example_drugs_es=("Gliclazida", "Glimepirida"),
            evidence_grade_es="ADA Grado B (priorizando acceso y costo) · OMS EML",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="ADA contempla sulfonilureas de nueva generación cuando el costo/acceso es el factor limitante, prefiriendo gliclazida frente a glibenclamida.",
            benefit_vs_first_line_es="Potente descenso de HbA1c a muy bajo costo; conlleva riesgo de hipoglucemia y leve aumento de peso, y no ofrece beneficio cardiorrenal directo.",
            usage_recommendations_es=(
                "Tomar junto con el desayuno (no saltarse comidas tras tomarla).",
                "Preferir siempre gliclazida frente a glibenclamida, especialmente en mayores de 65 años.",
            ),
            cautions_and_monitoring_es=(
                "Educar reconocimiento y manejo rápido de hipoglucemia (temblor, sudor frío, mareo).",
                "Revisar función renal periódicamente y evitar combinaciones redundantes.",
            ),
            patient_plain_es="Cuando los tratamientos más nuevos no están cubiertos o disponibles, gliclazida ayuda eficazmente a bajar el azúcar; es importante tomarla con el desayuno sin saltarse comidas.",
            official_source_url="https://diabetesjournals.org/care/standards-of-care",
            renal_caution_ckd=True,
            older_adult_caution=True,
        ),
    ),

    # 5. CKD (KDIGO 2024)
    "ckd_kdigo_2024": (
        ExploratoryOptionSpec(
            option_id="ckd_alt_glp1_semaglutide",
            guideline_id="ckd_kdigo_2024",
            scenario_codes=("intolerance", "contraindication", "add_on_control"),
            when_absent_or_needed_es="En ERC diabética cuando iSGLT2 no se tolera o se busca protección renal/CV adicional",
            drug_or_class_es="Agonista GLP-1 con evidencia renal (Semaglutida)",
            example_inns_en=("semaglutide",),
            example_drugs_es=("Semaglutida",),
            evidence_grade_es="ADA Grado A · KDIGO 1B / Ensayo FLOW (2024)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="El ensayo FLOW demostró reducción significativa de progresión renal y muerte cardiovascular en ERC diabética.",
            benefit_vs_first_line_es="Complementa o respalda la nefroprotección cuando SGLT2 no es tolerable (p. ej. infecciones recurrentes o riesgo de cetoacidosis), con beneficio adicional en peso y riesgo CV.",
            usage_recommendations_es=(
                "Titular lentamente cada 4 semanas para minimizar náuseas; mantener hidratación para evitar lesión prerrenal por vómitos.",
            ),
            cautions_and_monitoring_es=(
                "Vigilar tolerabilidad digestiva; avisar al anestesiólogo antes de cirugías electivas.",
                "Sin ajuste requerido por TFGe, pero evitar deshidratación.",
            ),
            patient_plain_es="En personas con diabetes y cuidado renal que no toleran iSGLT2, semaglutida cuenta con evidencia reciente sólida para proteger los riñones y el corazón.",
            official_source_url="https://kdigo.org/guidelines/ckd-evaluation-and-management/",
            avoid_in_pregnancy=True,
        ),
        ExploratoryOptionSpec(
            option_id="ckd_alt_finerenone",
            guideline_id="ckd_kdigo_2024",
            scenario_codes=("add_on_control", "intolerance"),
            when_absent_or_needed_es="ERC diabética con albuminuria persistente pese a IECA/ARA-II (o sin tolerancia a iSGLT2)",
            drug_or_class_es="Antagonista mineralocorticoide no esteroideo (Finerenona)",
            example_inns_en=("finerenone",),
            example_drugs_es=("Finerenona",),
            evidence_grade_es="KDIGO 2A · ADA Grado A (FIDELIO / FIGARO)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="KDIGO 2A y ADA Grado A basados en dos ensayos clínicos amplios en enfermedad renal diabética.",
            benefit_vs_first_line_es="Reduce progresión renal e insuficiencia cardíaca con menor riesgo hormonal que espironolactona, aunque exige potasio basal ≤4,8 mEq/L.",
            usage_recommendations_es=(
                "Iniciar solo tras verificar potasio sérico normal y TFGe ≥25 mL/min según ficha técnica; recontrolar K+ al mes.",
            ),
            cautions_and_monitoring_es=(
                "Vigilar hiperkalemia especialmente junto a IECA/ARA-II.",
                "Evitar inhibidores fuertes de CYP3A4 (claritromicina, itraconazol, jugo de pomelo).",
            ),
            patient_plain_es="Si persiste pérdida de proteínas en la orina en diabetes pese al tratamiento base, finerenona ofrece protección adicional para el riñón bajo control periódico de potasio.",
            official_source_url="https://kdigo.org/guidelines/ckd-evaluation-and-management/",
            avoid_in_pregnancy=True,
        ),
        ExploratoryOptionSpec(
            option_id="ckd_alt_arb_for_acei",
            guideline_id="ckd_kdigo_2024",
            scenario_codes=("intolerance", "unavailable"),
            when_absent_or_needed_es="Tos seca o falta de IECA (enalapril/ramipril) en ERC con albuminuria",
            drug_or_class_es="ARA-II nefroprotector (Losartán / Irbesartán / Telmisartán / Valsartán)",
            example_inns_en=("losartan", "irbesartan", "telmisartan", "valsartan"),
            example_drugs_es=("Losartán", "Irbesartán", "Telmisartán", "Valsartán"),
            evidence_grade_es="KDIGO 1B (1A en ERC diabética con albuminuria)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Evidencia equivalente a los IECA para frenar proteinuria y progresión renal sin causar tos seca por bradicinina.",
            benefit_vs_first_line_es="Eficacia nefroprotectora comparable a IECA con excelente tolerancia y disponibilidad pública universal; nunca combinar IECA + ARA-II.",
            usage_recommendations_es=(
                "Titular hacia la dosis objetivo tolerada; controlar creatinina/TFGe y potasio a las 2–4 semanas.",
            ),
            cautions_and_monitoring_es=(
                "Contraindicados en embarazo; evitar AINE sistémicos simultáneos y aplicar reglas de días de enfermedad.",
            ),
            patient_plain_es="Si un medicamento como enalapril produce tos seca, losartán o irbesartán protegen el riñón con la misma eficacia y sin ese efecto molesto.",
            official_source_url="https://kdigo.org/guidelines/ckd-evaluation-and-management/",
            avoid_in_pregnancy=True,
        ),
    ),

    # 6. ASTHMA (GINA 2025)
    "asthma_gina_2025": (
        ExploratoryOptionSpec(
            option_id="asthma_alt_ics_plus_saba_track2",
            guideline_id="asthma_gina_2025",
            scenario_codes=("unavailable", "intolerance"),
            when_absent_or_needed_es="Cuando NO está disponible o cubierto el inhalador combinado ICS-formoterol (Track 1)",
            drug_or_class_es="Corticoide inhalado diario (Budesonida / Beclometasona / Fluticasona) + rescate (Track 2 GINA)",
            example_inns_en=("beclometasone", "budesonide", "fluticasone", "salbutamol"),
            example_drugs_es=("Beclometasona inhalada", "Budesonida inhalada", "Fluticasona inhalada"),
            evidence_grade_es="Evidencia A (GINA 2025 · Vía Alternativa Track 2)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="GINA Evidencia A: respaldo sólido cuando la adherencia diaria es buena o ICS-formoterol no está disponible en el formulario.",
            benefit_vs_first_line_es="Control antiinflamatorio muy eficaz y ampliamente disponible en centros públicos; exige constancia diaria estricta porque el salbutamol de rescate no desinflama por sí solo.",
            usage_recommendations_es=(
                "Usar el inhalador antiinflamatorio TODOS los días (incluso sin síntomas), preferiblemente con aerocámara y enjuague bucal posterior.",
                "En asma muy leve sin ICS-formoterol, GINA describe tomar una inhalación de ICS cada vez que se usa salbutamol.",
            ),
            cautions_and_monitoring_es=(
                "Nunca depender exclusivamente de salbutamol sin corticoide inhalado.",
                "Revisar técnica inhalatoria y si el rescate supera 2 veces por semana.",
            ),
            patient_plain_es="Si no consigues el inhalador combinado ICS-formoterol, usar un corticoide inhalado diario (como beclometasona o budesonida) protege muy bien tus bronquios y suele estar cubierto en salud pública.",
            official_source_url="https://ginasthma.org/reports/",
        ),
        ExploratoryOptionSpec(
            option_id="asthma_alt_ics_salmeterol_vilanterol",
            guideline_id="asthma_gina_2025",
            scenario_codes=("unavailable", "add_on_control"),
            when_absent_or_needed_es="Si falta budesonida/formoterol en asma persistente moderada (pasos 3–4)",
            drug_or_class_es="Combinado ICS + LABA alternativo (Fluticasona/Salmeterol o Fluticasona/Vilanterol)",
            example_inns_en=("fluticasone", "salmeterol", "vilanterol"),
            example_drugs_es=("Fluticasona / Salmeterol", "Fluticasona / Vilanterol"),
            evidence_grade_es="Evidencia A (GINA 2025 · Mantenimiento Track 2)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Alta eficacia en control diario de síntomas y función pulmonar.",
            benefit_vs_first_line_es="Control diario potente (vilanterol permite 1 inhalación cada 24 h); a diferencia de formoterol, salmeterol/vilanterol NO sirven como alivio de rescate rápido, por lo que requiere rescatador aparte.",
            usage_recommendations_es=(
                "Mantener uso diario constante a horario fijo y enjuagar la boca después.",
                "Tener claro cuál es el inhalador de alivio rápido para crisis (no usar fluticasona/salmeterol como rescate agudo).",
            ),
            cautions_and_monitoring_es=(
                "Vigilar interacciones fuertes de fluticasona con ritonavir/cobicistat (riesgo de síndrome de Cushing).",
            ),
            patient_plain_es="Otros inhaladores combinados diarios como fluticasona con salmeterol o vilanterol controlan muy bien el asma si falta budesonida/formoterol, aunque requieren conservar aparte un inhalador de rescate.",
            official_source_url="https://ginasthma.org/reports/",
        ),
        ExploratoryOptionSpec(
            option_id="asthma_alt_montelukast",
            guideline_id="asthma_gina_2025",
            scenario_codes=("intolerance", "add_on_control"),
            when_absent_or_needed_es="Cuando existe rechazo/intolerancia a inhaladores o rinitis alérgica asociada al asma",
            drug_or_class_es="Antagonista de leucotrienos oral (Montelukast)",
            example_inns_en=("montelukast",),
            example_drugs_es=("Montelukast",),
            evidence_grade_es="Evidencia B · Opción menos eficaz que ICS (GINA 2025)",
            evidence_certainty_tier="conditional",
            evidence_scale_note_es="GINA señala explícitamente que es menos eficaz que los corticoides inhalados y exige valorar advertencias neuropsiquiátricas.",
            benefit_vs_first_line_es="Comodidad oral (1 pastilla nocturna) y apoyo en rinitis alérgica concomitante, pero protección inferior frente a crisis graves comparado con corticoides inhalados.",
            usage_recommendations_es=(
                "Tomar por la noche; reevaluar beneficio real a las 4–6 semanas antes de prolongar indefinidamente.",
            ),
            cautions_and_monitoring_es=(
                "Alerta regulatoria FDA/AEMPS: suspender y consultar si aparecen cambios de ánimo, pesadillas, agitación, tristeza o alteraciones del sueño.",
            ),
            patient_plain_es="Montelukast en pastilla puede ser un complemento si coexiste alergia nasal o cuesta usar inhalador, aunque protege menos que el inhalador antiinflamatorio y requiere vigilar sueño y ánimo.",
            official_source_url="https://ginasthma.org/reports/",
        ),
    ),

    # 7. COPD (GOLD 2025)
    "copd_gold_2025": (
        ExploratoryOptionSpec(
            option_id="copd_alt_single_lama",
            guideline_id="copd_gold_2025",
            scenario_codes=("unavailable", "intolerance"),
            when_absent_or_needed_es="Si no está disponible la doble broncodilatación LABA+LAMA en 1 dispositivo",
            drug_or_class_es="LAMA en monoterapia (Tiotropio / Umeclidinio / Glicopirronio)",
            example_inns_en=("tiotropium", "umeclidinium", "glycopyrronium"),
            example_drugs_es=("Tiotropio", "Umeclidinio", "Glicopirronio"),
            evidence_grade_es="Evidencia A (GOLD 2025)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="GOLD Evidencia A: superior a LABA solo en prevención de exacerbaciones de EPOC.",
            benefit_vs_first_line_es="Excelente base diaria de 1 toma si falta el dispositivo dual LABA+LAMA; en EPOC muy sintomática o con brotes repetidos suele añadirse un LABA en inhalador separado.",
            usage_recommendations_es=(
                "Inhalar 1 vez al día a la misma hora; revisar si las cápsulas para inhalar NUNCA deben tragarse.",
            ),
            cautions_and_monitoring_es=(
                "Precaución en glaucoma de ángulo estrecho o retención urinaria prostática; no duplicar dos LAMA.",
            ),
            patient_plain_es="Si no hay inhalador doble disponible, un inhalador diario de tiotropio o umeclidinio ya ofrece un respaldo muy sólido para abrir los bronquios y reducir crisis.",
            official_source_url="https://goldcopd.org/2025-gold-report/",
        ),
        ExploratoryOptionSpec(
            option_id="copd_alt_ipratropium_bridge",
            guideline_id="copd_gold_2025",
            scenario_codes=("unavailable",),
            when_absent_or_needed_es="Desabastecimiento temporal de LAMA/LABA en atención primaria básica",
            drug_or_class_es="Broncodilatador de acción corta pautado (Bromuro de Ipratropio ± Salbutamol)",
            example_inns_en=("ipratropium", "salbutamol"),
            example_drugs_es=("Bromuro de ipratropio", "Salbutamol"),
            evidence_grade_es="Evidencia B (puente sintomático GOLD 2025)",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="Útil para aliviar disnea de corto plazo; menos efectivo y más incómodo (3–4 veces/día) que LAMA/LABA para prevenir exacerbaciones.",
            benefit_vs_first_line_es="Mantiene alivio sintomático inmediato mientras se restablece el inhalador de acción prolongada; no sustituye a largo plazo la prevención de brotes de LABA/LAMA.",
            usage_recommendations_es=(
                "Usar con aerocámara y evitar que el aerosol entre a los ojos (ipratropio puede dilatar la pupila).",
                "Suspender ipratropio cuando se inicie o retome un LAMA (tiotropio/umeclidinio) para no duplicar anticolinérgicos.",
            ),
            cautions_and_monitoring_es=(
                "Vigilar temblor o palpitaciones con salbutamol frecuente y reevaluar acceso a LAMA/LABA en control.",
            ),
            patient_plain_es="Si temporalmente falta tu inhalador diario de larga duración, ipratropio con o sin salbutamol ayuda a aliviar la falta de aire mientras tu médico gestiona el tratamiento de fondo.",
            official_source_url="https://goldcopd.org/2025-gold-report/",
        ),
    ),

    # 8. ALLERGIC RHINITIS & URTICARIA (ARIA / EAACI 2024)
    "allergic_rhinitis_urticaria_aria": (
        ExploratoryOptionSpec(
            option_id="aria_alt_non_sedating_swap",
            guideline_id="allergic_rhinitis_urticaria_aria",
            scenario_codes=("unavailable", "intolerance"),
            when_absent_or_needed_es="Si falta cetirizina o produce somnolencia leve diurna",
            drug_or_class_es="Antihistamínico H1 2.ª generación con mínima sedación (Fexofenadina / Bilastina / Loratadina / Desloratadina)",
            example_inns_en=("fexofenadine", "bilastine", "loratadine", "desloratadine"),
            example_drugs_es=("Fexofenadina", "Bilastina", "Loratadina", "Desloratadina"),
            evidence_grade_es="GRADE Recomendación fuerte · Certeza alta (ARIA / EAACI 2024)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Equivalencia de primera línea con perfil aún más bajo de somnolencia (especialmente fexofenadina y bilastina).",
            benefit_vs_first_line_es="Control equivalente de estornudos, picazón y urticaria con prácticamente cero somnolencia diurna (ideal para conductores, estudiantes o adultos mayores).",
            usage_recommendations_es=(
                "Fexofenadina y bilastina deben tomarse SOLO con agua, separadas ≥1–2 h de jugos cítricos (naranja, pomelo, manzana) o comidas en bilastina.",
                "Loratadina y desloratadina son muy accesibles en farmacia pública y no tienen restricción con jugos.",
            ),
            cautions_and_monitoring_es=(
                "Evitar juntar dos antihistamínicos orales distintos a la vez sin indicación médica.",
            ),
            patient_plain_es="Si no encuentras cetirizina o te da algo de sueño, fexofenadina, bilastina o loratadina ofrecen la misma eficacia de primera línea manteniéndote completamente despierto.",
            official_source_url="https://www.eaaci.org/guidelines/",
        ),
        ExploratoryOptionSpec(
            option_id="aria_alt_intranasal_steroid",
            guideline_id="allergic_rhinitis_urticaria_aria",
            scenario_codes=("add_on_control", "unavailable", "intolerance"),
            when_absent_or_needed_es="Cuando la rinitis tiene congestión nasal marcada y el antihistamínico oral no alcanza",
            drug_or_class_es="Corticoide intranasal (Mometasona / Fluticasona nasal)",
            example_inns_en=("mometasone", "fluticasone"),
            example_drugs_es=("Mometasona nasal", "Fluticasona nasal"),
            evidence_grade_es="GRADE Recomendación fuerte · Certeza alta (ARIA)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Más eficaz que los antihistamínicos orales para destapar la nariz en rinitis alérgica persistente.",
            benefit_vs_first_line_es="Mayor potencia sobre congestión nasal e inflamación local con mínima absorción sistémica; tarda algunos días en alcanzar su efecto máximo (requiere uso diario, no solo puntual).",
            usage_recommendations_es=(
                "Aplicar apuntando la boquilla ligeramente hacia afuera (hacia el rabillo del ojo, lejos del tabique central) para evitar sangrado nasal.",
            ),
            cautions_and_monitoring_es=(
                "No confundir con descongestionantes vasoconstrictores (oximetazolina), que sí generan rebote tras >3–5 días.",
            ),
            patient_plain_es="Cuando el problema principal es nariz tapada por alergia, un spray nasal antiinflamatorio (mometasona o fluticasona) suele aliviar más que una pastilla antialérgica sola.",
            official_source_url="https://www.eaaci.org/guidelines/",
        ),
        ExploratoryOptionSpec(
            option_id="aria_alt_azelastine_nasal",
            guideline_id="allergic_rhinitis_urticaria_aria",
            scenario_codes=("intolerance", "add_on_control"),
            when_absent_or_needed_es="Alivio rápido local en rinitis cuando se prefieren evitar corticoides o pastillas diarias",
            drug_or_class_es="Antihistamínico intranasal (Azelastina spray nasal)",
            example_inns_en=("azelastine",),
            example_drugs_es=("Azelastina nasal",),
            evidence_grade_es="GRADE Recomendación condicional · Certeza moderada (ARIA)",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="Inicio de acción en 15–30 minutos; sinérgico junto a corticoide nasal en rinitis moderada-grave.",
            benefit_vs_first_line_es="Alivio nasal más rápido que el antihistamínico oral, pero algo menos potente sobre congestión persistente que el corticoide intranasal.",
            usage_recommendations_es=(
                "Inclinar ligeramente la cabeza hacia adelante al aplicar para reducir el sabor amargo en garganta.",
            ),
            cautions_and_monitoring_es=(
                "Puede causar sabor amargo pasajero o irritación nasal leve.",
            ),
            patient_plain_es="Azelastina en spray actúa directamente en la nariz en pocos minutos y puede sumarse o usarse como alternativa cuando prefieres evitar pastillas diarias.",
            official_source_url="https://www.eaaci.org/guidelines/",
        ),
    ),

    # 9. H. PYLORI (MAASTRICHT VI)
    "h_pylori_maastricht_vi": (
        ExploratoryOptionSpec(
            option_id="hp_alt_concomitant_non_bismuth",
            guideline_id="h_pylori_maastricht_vi",
            scenario_codes=("unavailable", "contraindication"),
            when_absent_or_needed_es="Cuando NO está disponible bismuto/tetraciclina (Pylera) o hay alergia/intolerancia a tetraciclina",
            drug_or_class_es="Terapia cuádruple concomitante sin bismuto (IBP potente + Amoxicilina + Claritromicina + Metronidazol 14 días)",
            example_inns_en=("esomeprazole", "amoxicillin", "clarithromycin", "metronidazole"),
            example_drugs_es=("Esomeprazol", "Amoxicilina", "Claritromicina", "Metronidazol"),
            evidence_grade_es="GRADE Recomendación condicional · Certeza moderada (Maastricht VI)",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="Alternativa empírica contemplada por Maastricht VI solo si la cuádruple con bismuto no está disponible.",
            benefit_vs_first_line_es="Permite erradicación empírica sin bismuto, pero expone a un antibiótico adicional y su eficacia baja si existe resistencia dual a claritromicina y metronidazol.",
            usage_recommendations_es=(
                "Requiere ciclo completo de 14 días y supresión ácida potente (esomeprazol/rabeprazol o P-CAB).",
                "Confirmar erradicación ≥4 semanas post-antibiótico y ≥14 días sin IBP.",
            ),
            cautions_and_monitoring_es=(
                "Claritromicina tiene múltiples cruces mayores (simvastatina/atorvastatina, colchicina, anticoagulantes, QTc).",
                "Evitar alcohol con metronidazol hasta 48 h después de terminar.",
            ),
            patient_plain_es="Si en tu país no está disponible el esquema con bismuto (como Pylera), el gastroenterólogo puede valorar esquemas alternativos de 14 días revisando primero tus alergias y remedios crónicos.",
            official_source_url="https://gut.bmj.com/content/71/9/1724",
            allergy_tags=("penicillin_betalactam", "macrolides"),
        ),
        ExploratoryOptionSpec(
            option_id="hp_alt_pcab_dual",
            guideline_id="h_pylori_maastricht_vi",
            scenario_codes=("intolerance", "unavailable", "add_on_control"),
            when_absent_or_needed_es="Alternativa moderna en regiones con disponibilidad de P-CAB (o intolerancia a metronidazol/claritromicina)",
            drug_or_class_es="Terapia dual a dosis altas con P-CAB (Vonoprazán / Fexuprazán) + Amoxicilina",
            example_inns_en=("vonoprazan", "amoxicillin"),
            example_drugs_es=("Vonoprazán", "Amoxicilina"),
            evidence_grade_es="Evidencia moderada-alta en estudios recientes (Maastricht VI / ACG 2024)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Respaldada en consensos recientes por menor impacto en microbiota y menos efectos adversos digestivos que terapias con 3 antibióticos.",
            benefit_vs_first_line_es="Usa solo 1 antibiótico (amoxicilina) evitando claritromicina y metronidazol; exige disponibilidad local de P-CAB y ausencia de alergia a penicilina.",
            usage_recommendations_es=(
                "Supresión ácida sostenida independiente de CYP2C19; respetar estrictamente el esquema diario de 14 días.",
            ),
            cautions_and_monitoring_es=(
                "Contraindicada en alergia verdadera a penicilina/betalactámicos.",
            ),
            patient_plain_es="Cuando está disponible un protector ácido moderno (como vonoprazán), existen esquemas más sencillos con un solo antibiótico (amoxicilina) que se toleran mejor.",
            official_source_url="https://gut.bmj.com/content/71/9/1724",
            allergy_tags=("penicillin_betalactam",),
        ),
        ExploratoryOptionSpec(
            option_id="hp_alt_levofloxacin_rescue",
            guideline_id="h_pylori_maastricht_vi",
            scenario_codes=("add_on_control", "intolerance"),
            when_absent_or_needed_es="Segunda línea / rescate tras fallo de terapia cuádruple con bismuto o claritromicina",
            drug_or_class_es="Terapia triple/cuádruple de rescate basada en Levofloxacino + Amoxicilina + IBP",
            example_inns_en=("levofloxacin", "amoxicillin", "esomeprazole"),
            example_drugs_es=("Levofloxacino", "Amoxicilina", "Esomeprazol"),
            evidence_grade_es="GRADE Recomendación fuerte en 2.ª línea (Maastricht VI · si baja resistencia)",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="Opción de rescate estándar cuando no hubo exposición reciente a fluoroquinolonas.",
            benefit_vs_first_line_es="Eficaz como rescate si no se ha usado quinolona previamente; NO se recomienda en primera línea por alertas tendinosas/QTc y resistencia creciente.",
            usage_recommendations_es=(
                "Separar levofloxacino ≥2–4 horas de lácteos, calcio, hierro, magnesio y zinc.",
            ),
            cautions_and_monitoring_es=(
                "Alertas FDA/EMA sobre tendinitis (especialmente en mayores de 60 años o con corticoides) y prolongación QTc.",
            ),
            patient_plain_es="Se reserva solo como segunda opción si el primer tratamiento contra H. pylori no logró eliminarlo, evaluando siempre antecedentes de tendones y corazón.",
            official_source_url="https://gut.bmj.com/content/71/9/1724",
            avoid_in_pregnancy=True,
            allergy_tags=("fluoroquinolones", "penicillin_betalactam"),
            older_adult_caution=True,
        ),
    ),

    # 10. COMMON OUTPATIENT INFECTIONS (WHO AWaRe / IDSA)
    "common_infections_who_aware_idsa": (
        ExploratoryOptionSpec(
            option_id="inf_alt_uti_fosfomycin",
            guideline_id="common_infections_who_aware_idsa",
            scenario_codes=("unavailable", "contraindication", "intolerance"),
            when_absent_or_needed_es="En infección urinaria baja cuando falta nitrofurantoína o TFGe <30 mL/min",
            drug_or_class_es="Fosfomicina trometamol (dosis única) o Cefalexina (OMS Access)",
            example_inns_en=("fosfomycin", "cephalexin"),
            example_drugs_es=("Fosfomicina", "Cefalexina"),
            evidence_grade_es="GRADE Recomendación fuerte · OMS AWaRe Grupo Access",
            evidence_certainty_tier="high",
            evidence_scale_note_es="IDSA y OMS AWaRe posicionan fosfomicina como primera línea equivalente para cistitis aguda no complicada.",
            benefit_vs_first_line_es="Comodidad de dosis única nocturna y seguridad en función renal reducida donde nitrofurantoína está contraindicada; reservada a cistitis baja (NO sirve para pielonefritis/fiebre).",
            usage_recommendations_es=(
                "Disolver en agua y tomar preferiblemente antes de acostarse tras vaciar la vejiga (con estómago vacío para máxima concentración urinaria).",
            ),
            cautions_and_monitoring_es=(
                "No usar si hay fiebre, escalofríos o dolor lumbar (sugiere infección renal alta que requiere otra terapia).",
            ),
            patient_plain_es="Para infecciones urinarias bajas sin fiebre, fosfomicina en sobre único nocturno es una alternativa de primera línea muy cómoda cuando no se puede usar nitrofurantoína.",
            official_source_url="https://www.who.int/publications/i/item/9789240062382",
            relevant_when_inns=(
                "nitrofurantoin", "fosfomycin", "trimethoprim", "sulfamethoxazole",
                "ciprofloxacin", "norfloxacin", "cephalexin", "cefadroxil",
            ),
        ),
        ExploratoryOptionSpec(
            option_id="inf_alt_penicillin_allergy_doxy_macro",
            guideline_id="common_infections_who_aware_idsa",
            scenario_codes=("contraindication", "unavailable", "intolerance"),
            when_absent_or_needed_es="En adultos/adolescentes ≥8 años con alergia a penicilina o falta de amoxicilina",
            drug_or_class_es="Doxiciclina (OMS Access · ≥8 años) o Clindamicina según foco",
            example_inns_en=("doxycycline", "clindamycin"),
            example_drugs_es=("Doxiciclina", "Clindamicina"),
            evidence_grade_es="GRADE Recomendación fuerte en alergia a betalactámicos (OMS AWaRe / IDSA)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Doxiciclina pertenece al grupo Access con menor impacto en resistencia que las fluoroquinolonas.",
            benefit_vs_first_line_es="Alternativa segura en alergia confirmada a penicilina en adultos y niños ≥8 años evitando fluoroquinolonas innecesarias; elegir molécula exacta según foco.",
            usage_recommendations_es=(
                "Doxiciclina: tomar con abundante agua, NO acostarse por 30–60 min, evitar sol intenso y separar ≥2–4 h de calcio/hierro/lácteos.",
            ),
            cautions_and_monitoring_es=(
                "Evitar doxiciclina en embarazo y menores de 8 años; vigilar diarrea persistente con clindamicina.",
            ),
            patient_plain_es="En adultos y mayores de 8 años alérgicos a penicilina o cuando falta amoxicilina, doxiciclina o clindamicina son opciones respaldadas según el foco.",
            official_source_url="https://www.who.int/publications/i/item/9789240062382",
            avoid_in_pregnancy=True,
            avoid_in_pediatric_u8=True,
            relevant_when_inns=(
                "amoxicillin", "clavulanic acid", "azithromycin", "clarithromycin",
                "doxycycline", "clindamycin", "cefuroxime", "levofloxacin", "moxifloxacin", "erythromycin",
            ),
            relevant_when_profile_flags=("penicillin_allergy",),
        ),
        ExploratoryOptionSpec(
            option_id="inf_alt_pediatric_penicillin_allergy_macrolide_ceph",
            guideline_id="common_infections_who_aware_idsa",
            scenario_codes=("contraindication", "unavailable", "intolerance"),
            when_absent_or_needed_es="En pediatría (<8 años) o embarazo ante alergia a penicilina o desabastecimiento de amoxicilina",
            drug_or_class_es="Azitromicina, Claritromicina o Cefuroxima oral (según tipo de alergia y foco)",
            example_inns_en=("azithromycin", "clarithromycin", "cefuroxime"),
            example_drugs_es=("Azitromicina", "Claritromicina", "Cefuroxima"),
            evidence_grade_es="GRADE Recomendación fuerte en alergia a penicilina / pediatría (OMS AWaRe / AAP / IDSA)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Opciones sin riesgo dental de tetraciclinas en <8 años: macrólidos en alergia IgE/anafilaxia o cefalosporina de 2.ª generación (cefuroxima) en alergia leve no-IgE.",
            benefit_vs_first_line_es="Permite tratar otitis/infecciones respiratorias en niños pequeños sin usar betalactámicos de alto riesgo ni tetraciclinas; verificar siempre concentración exacta mg/5 mL del jarabe y peso en kg.",
            usage_recommendations_es=(
                "Azitromicina suspensión: 1 toma diaria durante 3–5 días (medir siempre con jeringa oral graduada en mL).",
                "Cefuroxima oral solo si el médico descarta alergia severa/anafilaxia previa a penicilinas (reacción cutánea leve no-IgE).",
            ),
            cautions_and_monitoring_es=(
                "Confirmar concentración del frasco en mg/5 mL antes de calcular los mL por peso; vigilar QT/interacciones CYP3A4 con claritromicina.",
            ),
            patient_plain_es="Si tu hijo es alérgico a la amoxicilina o no hay en farmacia, el pediatra suele evaluar jarabes alternativos como azitromicina, claritromicina o cefuroxima según el tipo de alergia y su peso.",
            official_source_url="https://www.who.int/publications/i/item/9789240062382",
            relevant_when_inns=(
                "amoxicillin", "clavulanic acid", "azithromycin", "clarithromycin", "cefuroxime",
            ),
            relevant_when_profile_flags=("penicillin_allergy",),
        ),
    ),

    # 11. HIV & TB (WHO CONSOLIDATED)
    "hiv_tb_who_consolidated": (
        ExploratoryOptionSpec(
            option_id="hiv_alt_insti_high_barrier",
            guideline_id="hiv_tb_who_consolidated",
            scenario_codes=("intolerance", "contraindication", "unavailable"),
            when_absent_or_needed_es="Simplificación de esquema potenciado, resistencia a otras clases o necesidad de evitar interacciones CYP3A4 (ritonavir/cobicistat)",
            drug_or_class_es="Inhibidor de integrasa de 2.ª generación (Dolutegravir / Bictegravir · TLD / Biktarvy / Dovato)",
            example_inns_en=("dolutegravir", "bictegravir"),
            example_drugs_es=("TLD", "Biktarvy", "Dovato", "Dolutegravir"),
            evidence_grade_es="GRADE Recomendación fuerte · Certeza alta (OMS / DHHS / EACS 2024–2025)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="1.ª línea global en guías OMS, DHHS y EACS por altísima barrera genética frente a resistencia y mínimo perfil de interacciones CYP3A4.",
            benefit_vs_first_line_es="Evita el bloqueo CYP3A4 de ritonavir/cobicistat (compatible con estatinas y corticoides inhalados) con alta eficacia virológica y 1 toma diaria; revisar genotipo de resistencia previo antes de cambiar.",
            usage_recommendations_es=(
                "Separar siempre ≥2–6 h de suplementos o antiácidos con calcio, hierro, magnesio o aluminio (evita caída de absorción por quelación).",
                "Con dolutegravir, limitar metformina a ≤1000 mg/día por inhibición de OCT2/MATE1.",
            ),
            cautions_and_monitoring_es=(
                "Confirmar ausencia de mutaciones de resistencia a integrasa/ITIAN antes de simplificar a terapia dual (Dovato); vigilar carga viral a las 4–12 semanas tras cualquier cambio.",
            ),
            patient_plain_es="Si tu esquema actual genera muchas interacciones con otros medicamentos o el especialista evalúa simplificar a una tableta diaria con alta protección frente a resistencia, los esquemas con dolutegravir o bictegravir son referentes internacionales.",
            official_source_url="https://www.who.int/teams/global-hiv-hepatitis-and-stis-programmes/guidelines/hiv-guidelines",
            relevant_when_inns=_HIV_ANCHOR_SCOPE_INNS,
        ),
        ExploratoryOptionSpec(
            option_id="hiv_alt_backbone_tenofovir_vs_abacavir",
            guideline_id="hiv_tb_who_consolidated",
            scenario_codes=("contraindication", "intolerance", "unavailable"),
            when_absent_or_needed_es="Alternativa a Abacavir ante HLA-B*57:01 positivo, riesgo cardiovascular elevado, resistencia o desabastecimiento",
            drug_or_class_es="Base nucleosídica alternativa con Tenofovir (TDF/TAF + Emtricitabina o Lamivudina: Truvada / Descovy / Cimduo)",
            example_inns_en=("tenofovir disoproxil", "tenofovir alafenamide", "emtricitabine", "lamivudine"),
            example_drugs_es=("Truvada", "Descovy", "Cimduo"),
            evidence_grade_es="GRADE Recomendación fuerte · Certeza alta (OMS / DHHS / EACS)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Reemplazo estándar de Abacavir + Lamivudina sin riesgo de hipersensibilidad HLA-B*57:01 y con cobertura adicional frente a Hepatitis B.",
            benefit_vs_first_line_es="Elimina el riesgo de reacción grave por HLA-B*57:01 y suele preferirse en alto riesgo cardiovascular o coinfección VHB; TDF exige vigilar riñón/hueso y TAF requiere confirmar presentación (10 mg vs. 25 mg) si se combina con potenciador.",
            usage_recommendations_es=(
                "Revisar función renal (TFGe y proteinuria) antes de elegir entre TDF (Truvada/Cimduo) y TAF (Descovy); evitar uso frecuente de AINEs con TDF.",
            ),
            cautions_and_monitoring_es=(
                "Si se combina Descovy (TAF) con ritonavir o cobicistat, confirmar presentación recomendada según guía local (10 mg vs. 25 mg); nunca suspender sin coordinar con infectología.",
            ),
            patient_plain_es="Cuando abacavir no puede usarse (por resultado HLA-B*57:01, corazón o falta de stock), las combinaciones con tenofovir y emtricitabina/lamivudina son la alternativa principal avalada por guías internacionales.",
            official_source_url="https://www.who.int/teams/global-hiv-hepatitis-and-stis-programmes/guidelines/hiv-guidelines",
            renal_caution_ckd=True,
            relevant_when_inns=_HIV_NRTI_SCOPE_INNS,
        ),
        ExploratoryOptionSpec(
            option_id="hiv_alt_doravirine_efavirenz",
            guideline_id="hiv_tb_who_consolidated",
            scenario_codes=("intolerance", "unavailable"),
            when_absent_or_needed_es="Intolerancia a inhibidores de integrasa, resistencia documentada a otras clases o falta de stock",
            drug_or_class_es="Esquema basado en NNRTI (Doravirina o Efavirenz 400 mg) o IP potenciado (Darunavir/r)",
            example_inns_en=("doravirine", "efavirenz", "darunavir"),
            example_drugs_es=("Doravirina", "Efavirenz", "Darunavir + Ritonavir"),
            evidence_grade_es="GRADE Recomendación condicional · Certeza moderada (OMS VIH 2024–2025)",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="Alternativas avaladas por la OMS/DHHS bajo supervisión de infectología cuando INSTI no es opción o en escenarios guiados por resistencia.",
            benefit_vs_first_line_es="Doravirina ofrece buena tolerabilidad neurológica y metabólica; darunavir potenciado mantiene barrera genética muy alta frente a resistencia aunque suma interacciones CYP3A4 por ritonavir/cobicistat.",
            usage_recommendations_es=(
                "Confirmar siempre genotipo de resistencia y revisar todas las interacciones antes de cualquier cambio de esquema ARV.",
            ),
            cautions_and_monitoring_es=(
                "Efavirenz puede producir sueños vívidos/mareo (tomar al acostarse en ayunas); darunavir/ritonavir choca con estatinas, fluticasona y rifampicina.",
            ),
            patient_plain_es="Existen esquemas alternativos eficaces ante resistencia o intolerancia; cualquier ajuste debe coordinarse siempre con el equipo de infectología revisando interacciones y genotipo viral.",
            official_source_url="https://www.who.int/teams/global-hiv-hepatitis-and-stis-programmes/guidelines/hiv-guidelines",
            relevant_when_inns=_HIV_ANCHOR_SCOPE_INNS,
        ),
        ExploratoryOptionSpec(
            option_id="tb_alt_rifabutin",
            guideline_id="hiv_tb_who_consolidated",
            scenario_codes=("contraindication", "intolerance"),
            when_absent_or_needed_es="Coinfección TB cuando rifampicina tiene interacciones inmanejables (p. ej. inhibidores de proteasa/trasplante)",
            drug_or_class_es="Rifabutina (en reemplazo supervisado de rifampicina)",
            example_inns_en=("rifabutin",),
            example_drugs_es=("Rifabutina",),
            evidence_grade_es="GRADE Recomendación condicional · Especialista (OMS TB / DHHS)",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="Estándar de manejo especializado para preservar eficacia antituberculosa con menor inducción enzimática CYP3A4.",
            benefit_vs_first_line_es="Mantiene actividad esterilizante frente a TB induciendo mucho menos CYP3A4 que rifampicina, permitiendo compatibilizar tratamientos críticos concomitantes.",
            usage_recommendations_es=(
                "Exige ajuste específico de dosis y seguimiento estrecho por infectología y laboratorio.",
            ),
            cautions_and_monitoring_es=(
                "Vigilar neutropenia, uveítis (dolor ocular/visión borrosa) y perfil hepático.",
            ),
            patient_plain_es="Cuando rifampicina choca fuertemente con otros medicamentos esenciales, el especialista puede evaluar rifabutina como alternativa más compatible.",
            official_source_url="https://www.who.int/teams/global-hiv-hepatitis-and-stis-programmes/guidelines/hiv-guidelines",
            relevant_when_inns=_TB_SCOPE_INNS,
        ),
    ),

    # 12. PHARMACOGENOMICS (CPIC CC0 / FDA / AEMPS)
    "pgx_cpic_fda_aemps": (
        ExploratoryOptionSpec(
            option_id="pgx_alt_abacavir_hla_b5701",
            guideline_id="pgx_cpic_fda_aemps",
            scenario_codes=("contraindication", "intolerance"),
            when_absent_or_needed_es="Resultado HLA-B*57:01 positivo, reacción de hipersensibilidad previa o imposibilidad de tamizaje antes de iniciar Abacavir",
            drug_or_class_es="Alternativa antirretroviral sin Abacavir (Tenofovir TDF/TAF + Emtricitabina/Lamivudina o terapia dual con Dolutegravir)",
            example_inns_en=("tenofovir disoproxil", "tenofovir alafenamide", "dolutegravir", "lamivudine"),
            example_drugs_es=("Truvada", "Descovy", "Cimduo", "Dovato"),
            evidence_grade_es="CPIC Nivel A · FDA / AEMPS / OMS (Recomendación fuerte)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Guía CPIC CC0 para HLA-B*57:01: contraindicación absoluta de Abacavir en portadores por reacción de hipersensibilidad potencialmente mortal.",
            benefit_vs_first_line_es="Elimina por completo el riesgo de hipersensibilidad mediada por HLA-B*57:01 manteniendo supresión viral equivalente acorde a guías OMS/DHHS.",
            usage_recommendations_es=(
                "Coordinar el cambio con infectología verificando carga viral, función renal (para elegir entre TDF y TAF) y posibles resistencias previas.",
            ),
            cautions_and_monitoring_es=(
                "Nunca reexponer a Abacavir tras una sospecha de hipersensibilidad; con TDF vigilar función renal y con TAF + ritonavir/cobicistat confirmar dosis local de TAF.",
            ),
            patient_plain_es="Si la prueba genética HLA-B*57:01 sale positiva (o no está disponible antes de empezar), existen combinaciones antirretrovirales muy eficaces sin abacavir para coordinar con tu infectólogo.",
            official_source_url="https://cpicpgx.org/guidelines/",
            renal_caution_ckd=True,
            relevant_when_inns=("abacavir",),
        ),
        ExploratoryOptionSpec(
            option_id="pgx_alt_pantoprazole_clopidogrel",
            guideline_id="pgx_cpic_fda_aemps",
            scenario_codes=("contraindication", "unavailable", "intolerance"),
            when_absent_or_needed_es="Gastroprotección en usuarios de clopidogrel (en reemplazo de omeprazol/esomeprazol o falta de stock)",
            drug_or_class_es="Pantoprazol o Rabeprazol (mínima inhibición de CYP2C19)",
            example_inns_en=("pantoprazole", "rabeprazole"),
            example_drugs_es=("Pantoprazol", "Rabeprazol"),
            evidence_grade_es="CPIC Nivel A · FDA / AEMPS (Recomendación fuerte)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Respaldo farmacológico y regulatorio unánime para evitar fenoconversión de CYP2C19 sobre clopidogrel.",
            benefit_vs_first_line_es="Misma protección gástrica que omeprazol sin bloquear la activación antiagregante de clopidogrel.",
            usage_recommendations_es=(
                "Tomar 30 minutos antes del desayuno; no requiere separar horas artificialmente cuando se elige pantoprazol/rabeprazol.",
            ),
            cautions_and_monitoring_es=(
                "Reevaluar periódicamente la necesidad de mantener IBP crónico y controlar B12/magnesio si dura años.",
            ),
            patient_plain_es="Si tomas clopidogrel y necesitas protector gástrico, pantoprazol o rabeprazol protegen tu estómago sin interferir con el efecto de clopidogrel.",
            official_source_url="https://cpicpgx.org/guidelines/",
            relevant_when_inns=("clopidogrel",),
            replaces_inns_en=("omeprazole", "esomeprazole", "lansoprazole"),
        ),
        ExploratoryOptionSpec(
            option_id="pgx_alt_pcab_fexuprazan_clopidogrel",
            guideline_id="pgx_cpic_fda_aemps",
            scenario_codes=("contraindication", "unavailable", "intolerance"),
            when_absent_or_needed_es="Gastroprotección o reflujo en usuarios de clopidogrel buscando otro mecanismo sin bloqueo CYP2C19 (P-CAB)",
            drug_or_class_es="Bloqueador ácido competitivo de potasio — P-CAB (Fexuprazán)",
            example_inns_en=("fexuprazan",),
            example_drugs_es=("Fexuprazán",),
            evidence_grade_es="MBE · Mecanismo P-CAB sin inhibición CYP2C19 (Certeza moderada · confirmar vía CYP3A4 y cobertura local)",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="Alternativa por mecanismo de acción distinto al IBP clásico: inhibición reversible de bomba H+/K+-ATPasa independiente de CYP2C19.",
            benefit_vs_first_line_es="Ofrece supresión ácida rápida, sostenida y sin dependencia estricta de ayunas, evitando la inhibición CYP2C19 de omeprazol/esomeprazol sobre clopidogrel; requiere verificar que no coexistan inhibidores/inductores fuertes de CYP3A4.",
            usage_recommendations_es=(
                "Puede administrarse con o sin alimentos (ventaja práctica frente a IBP clásicos que exigen 30 min pre-desayuno).",
                "Verificar siempre la disponibilidad local/financiación frente a pantoprazol o rabeprazol (1.ª opción de amplio acceso).",
            ),
            cautions_and_monitoring_es=(
                "Se metaboliza por CYP3A4: vigilar si coexisten inductores fuertes (rifampicina, carbamazepina) o fármacos dependientes de pH ácido gástrico (Micofenolato mofetilo MMF, itraconazol, dasatinib). Con MMF usar Myfortic® (EC-MPS) o Famotidina.",
            ),
            patient_plain_es="Fexuprazán pertenece a una familia moderna (P-CAB) que protege el estómago por un mecanismo distinto al omeprazol y sin frenar a clopidogrel; puede conversarse con el médico si se busca esta opción.",
            official_source_url="https://cpicpgx.org/guidelines/",
            relevant_when_inns=("clopidogrel",),
            replaces_inns_en=("omeprazole", "esomeprazole", "lansoprazole"),
        ),
        ExploratoryOptionSpec(
            option_id="pgx_alt_non_cyp2d6_analgesia",
            guideline_id="pgx_cpic_fda_aemps",
            scenario_codes=("contraindication", "unavailable", "intolerance"),
            when_absent_or_needed_es="Analgesia cuando codeína o tramadol fallan o son riesgosos (CYP2D6 lento/ultrarrápido o uso de fluoxetina/paroxetina)",
            drug_or_class_es="Analgésicos no dependientes de bioactivación CYP2D6 (Paracetamol, AINE tópico/sistémico si seguro, o analgesia dirigida)",
            example_inns_en=("acetaminophen",),
            example_drugs_es=("Paracetamol",),
            evidence_grade_es="CPIC Nivel A (Recomendación fuerte de evitar codeína/tramadol en fenotipos extremos CYP2D6)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Guía CPIC CC0 para opioides CYP2D6: previene tanto fracaso analgésico como toxicidad respiratoria.",
            benefit_vs_first_line_es="Evita imprevisibilidad genética o por fenoconversión con antidepresivos inhibidores de CYP2D6; en dolor intenso el médico valora opciones no dependientes de CYP2D6.",
            usage_recommendations_es=(
                "Respetar siempre tope diario de paracetamol (habitualmente ≤3–4 g/día en adultos sanos, menos en hepatopatía o alcohol) y revisar antigripales combinados.",
            ),
            cautions_and_monitoring_es=(
                "Evaluar riesgo renal/gástrico antes de añadir cualquier AINE; nunca automedicar opioides.",
            ),
            patient_plain_es="Si codeína o tramadol no te hacen efecto o chocan con tus otros remedios, existen opciones de alivio del dolor que no dependen de esa misma enzima; consúltalo en tu próxima visita.",
            official_source_url="https://cpicpgx.org/guidelines/",
            hepatic_caution=True,
            relevant_when_inns=("codeine", "tramadol", "oxycodone", "hydrocodone"),
        ),
        ExploratoryOptionSpec(
            option_id="pgx_alt_ssri_sertraline",
            guideline_id="pgx_cpic_fda_aemps",
            scenario_codes=("intolerance", "unavailable", "contraindication"),
            when_absent_or_needed_es="Alternativa antidepresiva con bajo riesgo de QT y baja inhibición de CYP2D6 (frente a citalopram/fluoxetina/paroxetina)",
            drug_or_class_es="Sertralina (perfil más limpio en QT y menor bloqueo CYP2D6)",
            example_inns_en=("sertraline",),
            example_drugs_es=("Sertralina",),
            evidence_grade_es="CPIC Nivel A · Guías de Psiquiatría (1.ª línea con perfil favorable en polimedicación)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Referente en cardiopatía y polimedicación por menor prolongación QTc que citalopram/escitalopram y menor inhibición CYP2D6 que fluoxetina/paroxetina.",
            benefit_vs_first_line_es="Misma eficacia antidepresiva/ansiolítica de primera línea con menos interacciones con tamoxifeno, betabloqueadores o fármacos que alargan el QT.",
            usage_recommendations_es=(
                "Tomar por la mañana con desayuno para reducir molestias gástricas iniciales; cualquier transición entre antidepresivos debe ser guiada para evitar síndrome de discontinuación.",
            ),
            cautions_and_monitoring_es=(
                "Vigilar sodio (hiponatremia) en mayores y riesgo de sangrado si se combina con anticoagulantes o AINE.",
            ),
            patient_plain_es="Cuando otro antidepresivo choca con tus medicamentos del corazón o tamoxifeno, sertralina suele ser una alternativa de primera línea más compatible para conversar con tu médico.",
            official_source_url="https://cpicpgx.org/guidelines/",
            relevant_when_inns=(
                "citalopram", "escitalopram", "fluoxetine", "paroxetine", "sertraline", "fluvoxamine",
                "amitriptyline", "nortriptyline", "clomipramine", "venlafaxine", "desvenlafaxine", "duloxetine", "tamoxifen",
            ),
        ),
        ExploratoryOptionSpec(
            option_id="pgx_alt_statin_slco1b1",
            guideline_id="pgx_cpic_fda_aemps",
            scenario_codes=("intolerance", "contraindication"),
            when_absent_or_needed_es="Variante SLCO1B1 de función reducida o mialgias con simvastatina/atorvastatina",
            drug_or_class_es="Estatina menos sensible a SLCO1B1 (Pravastatina / Rosuvastatina dosis ajustada) ± Ezetimiba",
            example_inns_en=("pravastatin", "rosuvastatin", "ezetimibe"),
            example_drugs_es=("Pravastatina", "Rosuvastatina", "Ezetimiba"),
            evidence_grade_es="CPIC Nivel A (Guía SLCO1B1 / Estatinas 2022)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Reduce el riesgo de miopatía inducida por estatinas en portadores de función SLCO1B1 disminuida o pobre.",
            benefit_vs_first_line_es="Mantiene control de colesterol LDL con menor riesgo muscular cuando simvastatina o dosis altas de atorvastatina producen intolerancia o variante SLCO1B1.",
            usage_recommendations_es=(
                "Titular de menor a mayor dosis y combinar con ezetimiba si se requiere potencia adicional sin subir carga muscular.",
            ),
            cautions_and_monitoring_es=(
                "Vigilar dolor muscular proximal persistente, orina oscura o elevación de CK.",
            ),
            patient_plain_es="Si simvastatina o atorvastatina te generan dolor muscular o existe sensibilidad genética SLCO1B1, cambiar a pravastatina/rosuvastatina o sumar ezetimiba suele tolerarse mucho mejor.",
            official_source_url="https://cpicpgx.org/guidelines/",
            relevant_when_inns=("simvastatin", "atorvastatin", "rosuvastatin", "pravastatin", "pitavastatin", "fluvastatin", "lovastatin"),
        ),
        ExploratoryOptionSpec(
            option_id="pgx_alt_carbamazepine_hla_b1502",
            guideline_id="pgx_cpic_fda_aemps",
            scenario_codes=("contraindication", "intolerance"),
            when_absent_or_needed_es="Portador HLA-B*15:02 / HLA-A*31:01 o antecedente de rash grave con carbamazepina/oxcarbazepina/fenitoína",
            drug_or_class_es="Antiepiléptico alternativo sin reactividad cruzada HLA-B*15:02 (Levetiracetam / Valproato según perfil)",
            example_inns_en=("levetiracetam", "valproic acid"),
            example_drugs_es=("Levetiracetam", "Valproato"),
            evidence_grade_es="CPIC Nivel A · FDA / AEMPS (Recomendación fuerte)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Evita reacciones cutáneas severas (síndrome de Stevens-Johnson / NET) asociadas a carbamazepina en portadores HLA-B*15:02.",
            benefit_vs_first_line_es="Levetiracetam aporta además mínimas interacciones enzimáticas CYP450; valproato debe evitarse estrictamente en embarazo o mujeres en edad fértil sin plan de prevención.",
            usage_recommendations_es=(
                "Cualquier transición entre antiepilépticos debe realizarse de forma escalonada bajo supervisión neurológica.",
            ),
            cautions_and_monitoring_es=(
                "Vigilar irritabilidad/ánimo y función renal con levetiracetam; contraindicación estricta de valproato en embarazo.",
            ),
            patient_plain_es="Cuando carbamazepina conlleva riesgo genético de reacción grave en la piel, el neurólogo puede evaluar alternativas eficaces como levetiracetam sin ese riesgo.",
            official_source_url="https://cpicpgx.org/guidelines/",
            avoid_in_pregnancy=True,
            relevant_when_inns=("carbamazepine", "oxcarbazepine", "phenytoin"),
        ),
        ExploratoryOptionSpec(
            option_id="pgx_alt_allopurinol_hla_b5801",
            guideline_id="pgx_cpic_fda_aemps",
            scenario_codes=("contraindication", "intolerance"),
            when_absent_or_needed_es="Portador HLA-B*58:01 positivo (alto riesgo de SCAR/DRESS con alopurinol)",
            drug_or_class_es="Febuxostat (inhibidor alternativo no purínico de xantina oxidasa)",
            example_inns_en=("febuxostat",),
            example_drugs_es=("Febuxostat",),
            evidence_grade_es="CPIC Nivel A · ACR Gota (Recomendación fuerte de evitar alopurinol en HLA-B*58:01+)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Previene síndrome de hipersensibilidad cutánea severa por alopurinol en portadores HLA-B*58:01.",
            benefit_vs_first_line_es="Eficacia hipouricemiante sólida sin reactividad cruzada con HLA-B*58:01; valorar siempre perfil cardiovascular.",
            usage_recommendations_es=(
                "Nunca combinar febuxostat con azatioprina o mercaptopurina.",
            ),
            cautions_and_monitoring_es=(
                "Controlar ácido úrico, perfil hepático y riesgo cardiovascular.",
            ),
            patient_plain_es="Si existe riesgo genético HLA-B*58:01 o alergia a alopurinol, febuxostat permite controlar el ácido úrico sin esa reacción cutánea grave.",
            official_source_url="https://cpicpgx.org/guidelines/",
            hepatic_caution=True,
            relevant_when_inns=("allopurinol",),
        ),
    ),

    # 13. AMBULATORY CORE: THYROID, GOUT, OSTEOPOROSIS, GERIATRICS
    "ambulatory_thyroid_gout_geriatrics": (
        ExploratoryOptionSpec(
            option_id="amb_alt_febuxostat_gout",
            guideline_id="ambulatory_thyroid_gout_geriatrics",
            scenario_codes=("intolerance", "contraindication", "unavailable"),
            when_absent_or_needed_es="Alergia/intolerancia a alopurinol, portador HLA-B*58:01 o meta de ácido úrico no alcanzada",
            drug_or_class_es="Febuxostat (inhibidor no purínico de xantina oxidasa)",
            example_inns_en=("febuxostat",),
            example_drugs_es=("Febuxostat",),
            evidence_grade_es="ACR Gota · Recomendación condicional / 2.ª línea con evidencia alta",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Alta eficacia hipouricemiante incluso en ERC leve-moderada; reservado tras alopurinol por evaluación de riesgo CV.",
            benefit_vs_first_line_es="Potente descenso de ácido úrico sin reactividad cruzada con alergia a alopurinol; en enfermedad CV establecida las guías recomiendan comentar balance riesgo-beneficio.",
            usage_recommendations_es=(
                "Acompañar los primeros 3–6 meses de profilaxis antiinflamatoria según indicación médica para evitar brotes por movilización de cristales.",
            ),
            cautions_and_monitoring_es=(
                "Nunca combinar con azatioprina o mercaptopurina (toxicidad medular grave); vigilar perfil hepático y antecedente cardiovascular.",
            ),
            patient_plain_es="Si eres alérgico a alopurinol o no logró bajar suficiente el ácido úrico, febuxostat es una alternativa eficaz que tu médico evalúa considerando tu salud cardiovascular.",
            official_source_url="https://rheumatology.org/gout-guideline",
            hepatic_caution=True,
            relevant_when_inns=("allopurinol", "colchicine", "febuxostat"),
        ),
        ExploratoryOptionSpec(
            option_id="amb_alt_denosumab_osteoporosis",
            guideline_id="ambulatory_thyroid_gout_geriatrics",
            scenario_codes=("intolerance", "contraindication"),
            when_absent_or_needed_es="Intolerancia esofágica a bifosfonato oral (alendronato) o TFGe <35 mL/min",
            drug_or_class_es="Denosumab subcutáneo (cada 6 meses) o Ácido zoledrónico IV (si TFGe ≥35)",
            example_inns_en=("denosumab",),
            example_drugs_es=("Denosumab",),
            evidence_grade_es="Recomendación fuerte · Evidencia alta (Guías de Osteoporosis)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Ensayo FREEDOM demostró reducción marcada de fracturas vertebrales, no vertebrales y de cadera.",
            benefit_vs_first_line_es="Evita irritación digestiva y es utilizable en función renal reducida; a diferencia de alendronato, NUNCA debe retrasarse ni suspenderse sin terapia secuencial por riesgo de fractura vertebral de rebote.",
            usage_recommendations_es=(
                "Aplicar puntualmente cada 6 meses asegurando aporte adecuado de calcio y vitamina D previos.",
            ),
            cautions_and_monitoring_es=(
                "Revisar calcio sérico antes de cada dosis (riesgo de hipocalcemia en ERC avanzada) y salud dental.",
                "No interrumpir sin plan médico de transición a otro fármaco óseo.",
            ),
            patient_plain_es="Si alendronato produce acidez o no se puede tomar por los riñones, denosumab aplicado cada 6 meses protege eficazmente los huesos manteniendo siempre las fechas al día.",
            official_source_url="https://www.uspreventiveservicestaskforce.org/uspstf/recommendation-topics",
            avoid_in_pregnancy=True,
            relevant_when_inns=("alendronate", "risedronate", "ibandronate", "denosumab", "zoledronic acid"),
        ),
        ExploratoryOptionSpec(
            option_id="amb_alt_levothyroxine_brand_shortage",
            guideline_id="ambulatory_thyroid_gout_geriatrics",
            scenario_codes=("unavailable",),
            when_absent_or_needed_es="Desabastecimiento de la marca habitual de Levotiroxina (margen terapéutico estrecho)",
            drug_or_class_es="Levotiroxina de marca bioequivalente alternativa + control de TSH a las 6–8 semanas",
            example_inns_en=("levothyroxine",),
            example_drugs_es=("Levotiroxina",),
            evidence_grade_es="ATA / ETA · Recomendación fuerte (manejo de bioequivalencia en hipotiroidismo)",
            evidence_certainty_tier="high",
            evidence_scale_note_es="Las guías ATA y ETA recomiendan mantener una misma marca; si falta en farmacia, nunca suspender y realizar control de TSH tras el cambio.",
            benefit_vs_first_line_es="Evita descompensación hipotiroidea por suspensión; cambiar de laboratorio comercial puede variar ligeramente la absorción, lo que se corrige con un control de TSH a las 6–8 semanas.",
            usage_recommendations_es=(
                "No cortar la toma diaria si falta tu marca habitual: solicitar la misma dosis exacta en mcg de una presentación bioequivalente aprobada.",
                "Mantener la toma en ayunas solo con agua (30–60 min antes del desayuno) y ≥4 h lejos de calcio, hierro e IBP.",
            ),
            cautions_and_monitoring_es=(
                "Programar control de TSH (y T4 libre en embarazo, cada 4 semanas) a las 6–8 semanas del cambio de marca o presentación.",
            ),
            patient_plain_es="Si no encuentras tu marca habitual de levotiroxina, no la suspendas: pide la misma dosis exacta en microgramos (mcg) de otra marca bioequivalente y comenta el cambio a tu médico para controlar la TSH en 6–8 semanas.",
            official_source_url="https://www.thyroid.org/professionals/ata-professional-guidelines/",
            relevant_when_inns=("levothyroxine",),
        ),
        ExploratoryOptionSpec(
            option_id="amb_alt_insomnia_non_benzo",
            guideline_id="ambulatory_thyroid_gout_geriatrics",
            scenario_codes=("contraindication", "intolerance"),
            when_absent_or_needed_es="Alternativa segura en mayores ≥65 años para evitar benzodiacepinas o antihistamínicos sedantes",
            drug_or_class_es="Terapia cognitivo-conductual para insomnio (TCC-I) · Melatonina de liberación prolongada (apoyo)",
            example_inns_en=("melatonin",),
            example_drugs_es=("Melatonina",),
            evidence_grade_es="Recomendación fuerte (TCC-I · 1.ª línea) · Condicional / Certeza moderada (Melatonina LP ≥55 años)",
            evidence_certainty_tier="moderate",
            evidence_scale_note_es="TCC-I es primera línea con evidencia alta sin riesgo de caídas; melatonina LP es alternativa de menor riesgo que benzodiacepinas en mayores.",
            benefit_vs_first_line_es="Evita dependencia, deterioro de memoria y fracturas por caídas asociadas a benzodiacepinas/zolpidem; el efecto de melatonina es más suave y requiere rutina regular de sueño.",
            usage_recommendations_es=(
                "Si se usa melatonina, tomar 1–2 horas antes de dormir con luz tenue y sin pantallas; nunca suspender benzodiacepinas crónicas de golpe (descenso gradual guiado).",
            ),
            cautions_and_monitoring_es=(
                "Revisar posibles interacciones de melatonina con warfarina o fluvoxamina.",
            ),
            patient_plain_es="Para dormir mejor sin el riesgo de mareos o caídas de los calmantes antiguos, la terapia de hábitos de sueño (TCC-I) y, en algunos casos, melatonina son opciones más seguras para conversar con tu médico.",
            official_source_url="https://www.uspreventiveservicestaskforce.org/uspstf/recommendation-topics",
            relevant_when_inns=(
                "diazepam", "clonazepam", "lorazepam", "alprazolam", "bromazepam", "lormetazepam",
                "clorazepate", "clotiazepam", "zolpidem", "zopiclone", "hydroxyzine",
                "diphenhydramine", "chlorpheniramine", "melatonin", "amitriptyline", "quetiapine", "trazodone",
            ),
        ),
    ),
}


def _hydrate_exploratory_ebm_packs() -> None:
    from app.data.guideline_registry import apply_packs_to_exploratory_ebm

    apply_packs_to_exploratory_ebm(EXPLORATORY_ALTERNATIVES_BY_GUIDELINE, ExploratoryOptionSpec)


_hydrate_exploratory_ebm_packs()
