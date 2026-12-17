"""International clinical guidelines catalog + declarative pack extensions + 34-country local deltas.

GOVERNANCE & COPYRIGHT NOTICE:
- 100% original editorial bibliographic syntheses written for Concomitant Pascal (No-SaMD).
- Zero verbatim copying of copyrighted society guidelines, ministry PDFs, or proprietary commercial databases.
- Every item carries verifiable source metadata (organization, evidence_year, official_source_url,
  last_clinical_review_iso, license_class, verbatim_text_allowed=False) and non-prescriptive educational phrasing.
- Extensible via declarative Guideline Packs (`backend/app/data/guidelines/pack_*/`).
"""

from dataclasses import dataclass
from typing import Literal

from app.data.country_health_systems import (
    ALL_34_SUPPORTED_COUNTRY_TUPLES,
    build_formulary_badges_for_domain,
    get_country_health_system,
)


@dataclass(frozen=True)
class LocalGuidelineDeltaSpec:
    country_iso2: str
    country_name_es: str
    authority_name_es: str
    program_label_es: str
    formulary_alignment_es: str
    key_local_nuances_es: tuple[str, ...]
    official_portal_url: str
    last_reviewed_iso: str = "2026-12-17"
    license_class: str = "citation_only_original_synthesis"
    verbatim_text_allowed: Literal[False] = False
    delta_specificity: Literal["domain_curated", "country_system_synthesized", "regional_fallback"] = "domain_curated"
    divergence_summary_es: str | None = None
    formulary_badges: tuple[dict[str, str], ...] = ()


@dataclass(frozen=True)
class InternationalGuidelineSpec:
    guideline_id: str
    domain_code: str
    domain_label_es: str
    title_es: str
    organization: str
    evidence_year: int
    official_source_url: str
    license_class: str  # "public_domain_cc0" | "public_domain_spl_cc0" | "risp_public_smpc" | "citation_only_original_synthesis"
    verbatim_text_allowed: Literal[False]
    last_clinical_review_iso: str
    trigger_drug_inns: tuple[str, ...]
    trigger_indications: tuple[str, ...]
    first_line_summary_es: str
    key_decision_anchors_es: tuple[str, ...]
    avoid_or_caution_es: tuple[str, ...]
    monitoring_anchors_es: tuple[str, ...]
    related_exam_ids: tuple[str, ...]
    is_umbrella: bool = False
    update_cadence_tier: Literal["annual_living", "biennial", "major_revision"] = "biennial"


INTERNATIONAL_GUIDELINES: tuple[InternationalGuidelineSpec, ...] = (
    InternationalGuidelineSpec(
        guideline_id="hypertension_esc_2024",
        domain_code="hypertension",
        domain_label_es="Cardiometabólico · Presión Arterial",
        title_es="Hipertensión Arterial y Presión Arterial Elevada",
        organization="ESC 2024 (referencia comparativa AHA/ACC)",
        evidence_year=2024,
        official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Elevated-Blood-Pressure-and-Hypertension",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "enalapril", "lisinopril", "ramipril", "perindopril",
            "losartan", "valsartan", "candesartan", "irbesartan", "olmesartan", "telmisartan",
            "amlodipine", "nifedipine", "lercanidipine", "diltiazem", "verapamil",
            "hydrochlorothiazide", "chlorthalidone", "indapamide",
            "spironolactone", "eplerenone", "bisoprolol", "carvedilol", "metoprolol", "nebivolol", "atenolol", "labetalol", "methyldopa", "doxazosin",
        ),
        trigger_indications=("hypertension_hf",),
        first_line_summary_es=(
            "Las guías internacionales describen el inicio habitual con terapia combinada a dosis bajas en un solo comprimido "
            "(IECA o ARA-II junto a calcioantagonista dihidropiridínico o diurético tipo tiazida/similar) para la mayoría de adultos "
            "con hipertensión confirmada, reservando monoterapia para adultos frágiles, edad muy avanzada o hipotensión ortostática."
        ),
        key_decision_anchors_es=(
            "Se recomienda confirmar el diagnóstico mediante medición ambulatoria (MAPA) o domiciliaria validada (AMPA) cuando esté disponible.",
            "En hipertensión resistente (≥3 fármacos optimizados incluyendo diurético), la literatura suele valorar espironolactona como cuarta línea si TFGe y potasio lo permiten.",
            "Los betabloqueadores suelen priorizarse cuando coexiste indicación específica (cardiopatía isquémica, insuficiencia cardíaca, control de frecuencia en FA o embarazo con labetalol).",
        ),
        avoid_or_caution_es=(
            "Evitar el doble bloqueo del sistema renina-angiotensina (IECA + ARA-II juntos) por mayor riesgo de hiperkalemia y deterioro renal sin beneficio neto.",
            "Precaución con el «triple golpe renal» (IECA/ARA-II + diurético + AINE como ibuprofeno/naproxeno/ketorolaco), especialmente en mayores o deshidratación.",
            "IECA y ARA-II están contraindicados durante el embarazo; en gestación las guías referencian labetalol, nifedipino de liberación prolongada o metildopa.",
        ),
        monitoring_anchors_es=(
            "Creatinina / TFGe y potasio sérico (K+) al inicio y a las 2–4 semanas de iniciar o titular IECA, ARA-II o antagonistas mineralocorticoides.",
            "Sodio sérico (Na+) y potasio al iniciar o ajustar tiazidas (hidroclorotiazida, clortalidona, indapamida).",
        ),
        related_exam_ids=("egfr_creatinine", "potassium", "sodium"),
    ),
    InternationalGuidelineSpec(
        guideline_id="heart_failure_af_esc",
        domain_code="heart_failure_af",
        domain_label_es="Cardiología · Insuficiencia Cardíaca y FA",
        title_es="Insuficiencia Cardíaca y Fibrilación Auricular",
        organization="ESC Insuficiencia Cardíaca (2021/2023) & ESC FA (2024)",
        evidence_year=2024,
        official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Atrial-Fibrillation",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "sacubitril/valsartan", "furosemide", "torasemide", "spironolactone", "eplerenone",
            "empagliflozin", "dapagliflozin", "bisoprolol", "carvedilol", "metoprolol", "nebivolol", "ivabradine", "digoxin",
            "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "warfarin", "acenocoumarol",
            "amiodarone", "flecainide", "propafenone", "sotalol", "dronedarone", "verapamil", "diltiazem",
        ),
        trigger_indications=("anticoagulation", "arrhythmia", "hypertension_hf"),
        first_line_summary_es=(
            "En insuficiencia cardíaca con fracción de eyección reducida (IC-FEr), la evidencia internacional destaca cuatro pilares modificadores "
            "de enfermedad (ARNI o IECA, betabloqueador con evidencia en IC, antagonista mineralocorticoide e inhibidor SGLT2) titulados según tolerancia. "
            "En fibrilación auricular no valvular, las guías priorizan anticoagulantes orales directos (ACOD) frente a antagonistas de vitamina K salvo prótesis mecánica o estenosis mitral moderada-grave."
        ),
        key_decision_anchors_es=(
            "Los inhibidores SGLT2 (dapagliflozina, empagliflozina) cuentan con respaldo en todo el espectro de fracción de eyección (reducida, levemente reducida y preservada).",
            "En FA, la evaluación del riesgo tromboembólico (p. ej., CHA2DS2-VA) y de factores de sangrado modificables guía la decisión anticoagulante; la aspirina en monoterapia no sustituye la anticoagulación.",
            "Para transición de IECA a sacubitrilo/valsartán se requiere un periodo de lavado obligatorio de 36 horas para prevenir angioedema.",
        ),
        avoid_or_caution_es=(
            "En IC-FEr, las guías advierten evitar calcioantagonistas no dihidropiridínicos (diltiazem, verapamilo), tiazolidinedionas (pioglitazona) y AINE por riesgo de descompensación y retención hídrica.",
            "La combinación de anticoagulante oral con AINE o antiagregantes sin indicación vigente eleva sustancialmente el riesgo de hemorragia mayor.",
            "Revisar dosis de ACOD frente a TFGe, peso, edad e inhibidores potentes de CYP3A4/P-gp (p. ej., claritromicina, ketoconazol, ritonavir).",
        ),
        monitoring_anchors_es=(
            "Función renal (TFGe), potasio (K+) y presión arterial tras titulación de pilares de IC o ajustes de diurético de asa.",
            "INR periódico en antagonistas de vitamina K (warfarina/acenocumarol); TFGe y hemoglobina periódicas en ACOD; ECG/QTc en antiarrítmicos; digoxinemia si clínica o deterioro renal.",
        ),
        related_exam_ids=("egfr_creatinine", "potassium", "inr", "qtc_ecg", "digoxin_level"),
    ),
    InternationalGuidelineSpec(
        guideline_id="dyslipidemia_esc_eas_2025",
        domain_code="dyslipidemia",
        domain_label_es="Cardiometabólico · Lípidos y Riesgo CV",
        title_es="Dislipidemias y Prevención Cardiovascular",
        organization="ESC / EAS Dislipidemias (Actualización 2025)",
        evidence_year=2025,
        official_source_url="https://www.escardio.org/Guidelines/Clinical-Practice-Guidelines/Dyslipidaemias-Management-of",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "atorvastatin", "rosuvastatin", "simvastatin", "pravastatin", "pitavastatin",
            "ezetimibe", "fenofibrate", "gemfibrozil", "bempedoic acid", "omega 3",
        ),
        trigger_indications=("dyslipidemia_cv",),
        first_line_summary_es=(
            "El enfoque internacional estratifica el riesgo cardiovascular global y propone metas escalonadas de colesterol LDL "
            "utilizando estatinas de intensidad adecuada como base terapéutica, añadiendo ezetimiba (y ácido bempedoico o terapias inyectables "
            "en escenarios seleccionados) cuando no se alcanzan objetivos o existe intolerancia."
        ),
        key_decision_anchors_es=(
            "En prevención secundaria o muy alto riesgo cardiovascular, la terapia combinada precoz (estatina de alta intensidad + ezetimiba) facilita alcanzar metas exigentes de c-LDL.",
            "En pacientes con intolerancia parcial a estatinas o polimedicación con inhibidores de CYP3A4, las guías contemplan estatinas con menor dependencia de CYP3A4 (rosuvastatina, pravastatina, pitavastatina) o esquemas de menor intensidad más ezetimiba.",
            "Las guías europeas admiten perfil lipídico sin ayuno estricto en la mayoría de controles de rutina (salvo hipertrigliceridemia marcada).",
        ),
        avoid_or_caution_es=(
            "Evitar gemfibrozilo junto a cualquier estatina por alto riesgo de rabdomiólisis (fenofibrato presenta menor interacción PK cuando se requiere fibrato).",
            "Vigilar inhibidores potentes de CYP3A4 (claritromicina, itraconazol, ritonavir/cobicistat) junto a simvastatina o atorvastatina; revisar pausa breve o cambio de antibiótico en consulta.",
            "Considerar variabilidad farmacogenómica SLCO1B1 ante mialgias recurrentes con dosis moderadas-altas de simvastatina o atorvastatina.",
        ),
        monitoring_anchors_es=(
            "Perfil lipídico a las 6–12 semanas de inicio o cambio de esquema; transaminasas basales y CPK dirigida solo si aparecen síntomas musculares nuevos.",
        ),
        related_exam_ids=("liver_panel", "cpk"),
    ),
    InternationalGuidelineSpec(
        guideline_id="diabetes_t2_ada_2026",
        domain_code="diabetes_t2",
        domain_label_es="Endocrinología · Diabetes Tipo 2",
        title_es="Estándares de Cuidado en Diabetes Mellitus Tipo 2",
        organization="ADA Standards of Care in Diabetes (2025/2026)",
        evidence_year=2026,
        official_source_url="https://diabetesjournals.org/care/standards-of-care",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "metformin", "empagliflozin", "dapagliflozin",
            "semaglutide", "tirzepatide", "liraglutide", "dulaglutide", "lixisenatide",
            "sitagliptin", "linagliptin", "vildagliptin", "saxagliptin",
            "glibenclamide", "gliclazide", "glimepiride", "repaglinide", "pioglitazone", "insulin",
        ),
        trigger_indications=("diabetes",),
        first_line_summary_es=(
            "Las guías actuales integran el control glucémico con la protección de órgano blanco: metformina sigue siendo piedra angular "
            "por seguridad y costo, pero en personas con enfermedad cardiovascular aterosclerótica, insuficiencia cardíaca o enfermedad renal crónica "
            "se recomienda incorporar inhibidores SGLT2 y/o agonistas GLP-1/GIP con beneficio demostrado independientemente de la HbA1c basal."
        ),
        key_decision_anchors_es=(
            "Priorizar fármacos con bajo riesgo de hipoglucemia en adultos mayores, frágiles o con insuficiencia renal (cautela especial con sulfonilureas de vida media larga como glibenclamida).",
            "Educar sobre «reglas de días de enfermedad» (deshidratación, vómitos, ayuno prolongado o cirugía) en usuarios de metformina e inhibidores SGLT2.",
            "Revisar velocidad de vaciamiento gástrico y tolerabilidad digestiva al titular agonistas GLP-1/GIP (semaglutida, tirzepatida, liraglutida).",
        ),
        avoid_or_caution_es=(
            "Metformina exige vigilancia de la TFGe: suele requerir ajuste por debajo de 45 mL/min y evitarse por debajo de 30 mL/min por riesgo de acidosis láctica.",
            "Cautela con cetoacidosis euglucémica en inhibidores SGLT2 durante ayuno estricto, deshidratación aguda o perioperatorio.",
            "El uso prolongado de metformina (especialmente junto a IBP crónico) se asocia a descenso progresivo de vitamina B12.",
        ),
        monitoring_anchors_es=(
            "HbA1c cada 3–6 meses según estabilidad; TFGe y cociente albúmina/creatinina anual (o más frecuente en ERC); vitamina B12 periódica en terapia prolongada con metformina.",
        ),
        related_exam_ids=("hba1c", "egfr_creatinine", "micronutrients_b12_mg_ferritin"),
    ),
    InternationalGuidelineSpec(
        guideline_id="ckd_kdigo_2024",
        domain_code="ckd_renal",
        domain_label_es="Nefrología · Enfermedad Renal Crónica",
        title_es="Evaluación, Nefroprotección y Seguridad Farmacológica en ERC",
        organization="KDIGO 2024 Clinical Practice Guideline for CKD",
        evidence_year=2024,
        official_source_url="https://kdigo.org/guidelines/ckd-evaluation-and-management/",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "empagliflozin", "dapagliflozin", "finerenone", "semaglutide", "enalapril", "lisinopril", "ramipril",
            "losartan", "valsartan", "irbesartan", "telmisartan", "candesartan",
            "metformin", "furosemide", "torasemide", "spironolactone", "allopurinol", "colchicine", "lithium", "digoxin", "gabapentin", "pregabalin",
        ),
        trigger_indications=(),
        first_line_summary_es=(
            "KDIGO 2024 promueve la estratificación conjunta por TFGe y albuminuria (uACR) y la nefroprotección escalonada con bloqueo "
            "del sistema renina-angiotensina (IECA/ARA-II), inhibidores SGLT2 (iniciables hasta TFGe ≥20 mL/min según ficha técnica) "
            "y antagonistas mineralocorticoides no esteroideos (finerenona) en ERC diabética con albuminuria persistente y potasio controlado."
        ),
        key_decision_anchors_es=(
            "Un descenso inicial modesto y estable de la TFGe tras iniciar IECA/ARA-II o SGLT2 es hemodinámico y esperado; las guías diferencian este fenómeno de una lesión renal aguda progresiva.",
            "Revisar siempre el ajuste de dosis renal de fármacos de eliminación renal crítica (metformina, ACOD, gabapentina/pregabalina, colchicina, alopurinol, litio, digoxina, nitrofurantoína).",
            "Planificar instrucciones claras de «días de enfermedad» (regla mnemotécnica SADMANS: Sulfonilureas, IECA, Diuréticos, Metformina, ARA-II, AINE, SGLT2) para consultar ante diarrea o vómitos intensos.",
        ),
        avoid_or_caution_es=(
            "Evitar AINE sistémicos (ibuprofeno, naproxeno, diclofenaco, ketorolaco, etoricoxib) en ERC moderada-grave por vasoconstricción aferente y deterioro agudo de TFGe.",
            "Evitar nitrofurantoína con TFGe <30 mL/min por baja eficacia urinaria y toxicidad sistémica.",
            "Vigilar hiperkalemia al combinar IECA/ARA-II con espironolactona, finerenona, trimetoprim o suplementos/sales de potasio.",
        ),
        monitoring_anchors_es=(
            "TFGe (creatinina sérica), potasio (K+) y relación albúmina/creatinina urinaria (uACR) basal y a las 2–4 semanas tras modificar nefroprotectores.",
        ),
        related_exam_ids=("egfr_creatinine", "potassium", "sodium"),
    ),
    InternationalGuidelineSpec(
        guideline_id="asthma_gina_2025",
        domain_code="asthma",
        domain_label_es="Respiratorio · Asma",
        title_es="Estrategia Global para el Manejo y Prevención del Asma",
        organization="GINA 2025 Global Strategy for Asthma",
        evidence_year=2025,
        official_source_url="https://ginasthma.org/reports/",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "budesonide", "beclometasone", "fluticasone", "mometasone",
            "formoterol", "salmeterol", "vilanterol", "salbutamol", "montelukast", "prednisone", "prednisolone",
        ),
        trigger_indications=(),
        first_line_summary_es=(
            "GINA enfatiza que el asma es una enfermedad inflamatoria: desaconseja el uso exclusivo de broncodilatadores de acción corta "
            "(SABA como salbutamol) en monoterapia y prioriza inhaladores con corticoide inhalado (ICS), idealmente en vía preferente "
            "ICS-formoterol a demanda o en terapia de mantenimiento y rescate (MART) para reducir exacerbaciones graves."
        ),
        key_decision_anchors_es=(
            "Verificar técnica inhalatoria, uso de aerocámara cuando corresponda y adherencia antes de escalar dosis de corticoide inhalado.",
            "Enjuagar la boca con agua y escupir después de cada inhalación de corticoide inhalado para prevenir candidiasis orofaríngea y disfonía.",
            "El uso frecuente de salbutamol de rescate (>2 veces por semana) sugiere inflamación no controlada y amerita revisión del esquema controlador.",
        ),
        avoid_or_caution_es=(
            "Evitar betabloqueadores no selectivos (propranolol, timolol incluso en colirio) en asma por riesgo de broncoespasmo severo.",
            "Evitar AINE/aspirina en pacientes con antecedente de enfermedad respiratoria exacerbada por AINE (EREA).",
            "Vigilar eventos neuropsiquiátricos (cambios de ánimo, pesadillas, agitación) en usuarios de montelukast y revisar riesgo-beneficio.",
        ),
        monitoring_anchors_es=(
            "Control clínico de síntomas, frecuencia de uso de rescate, técnica inhalatoria y espirometría periódica; en corticoides sistémicos frecuentes, vigilar glucemia y densidad ósea.",
        ),
        related_exam_ids=("potassium", "hba1c"),
    ),
    InternationalGuidelineSpec(
        guideline_id="copd_gold_2025",
        domain_code="copd",
        domain_label_es="Respiratorio · EPOC",
        title_es="Estrategia Global para Diagnóstico y Manejo de EPOC",
        organization="GOLD 2025/2026 Report",
        evidence_year=2025,
        official_source_url="https://goldcopd.org/2025-gold-report/",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "tiotropium", "umeclidinium", "glycopyrronium", "ipratropium",
            "formoterol", "salmeterol", "vilanterol", "budesonide", "fluticasone", "beclometasone", "salbutamol",
        ),
        trigger_indications=(),
        first_line_summary_es=(
            "GOLD organiza el abordaje inicial en grupos ABE según carga de síntomas e historial de exacerbaciones: los broncodilatadores "
            "de acción prolongada (LABA y LAMA, frecuentemente en doble broncodilatación LABA+LAMA) constituyen la base terapéutica, "
            "reservando la adición de corticoide inhalado (triple terapia) principalmente ante exacerbaciones frecuentes y recuento elevado de eosinófilos en sangre."
        ),
        key_decision_anchors_es=(
            "El recuento de eosinófilos en hemograma (p. ej., umbral de referencia ≥300 células/µL) orienta la probabilidad de beneficio de añadir corticoide inhalado frente al riesgo de neumonía.",
            "La cesación tabáquica, vacunación respiratoria al día y rehabilitación pulmonar son pilares con mayor impacto pronóstico que el escalamiento aislado de inhaladores.",
            "Confirmar compatibilidad de dispositivos y evitar duplicar dos LAMA o dos LABA de distintos inhaladores simultáneamente.",
        ),
        avoid_or_caution_es=(
            "Precaución con sedantes respiratorios (benzodiacepinas, opioides) en EPOC avanzada por riesgo de hipoventilación e hipercapnia.",
            "Vigilar carga anticolinérgica acumulada (boca seca, retención urinaria, glaucoma de ángulo cerrado) cuando se suman LAMA a anticolinérgicos sistémicos.",
        ),
        monitoring_anchors_es=(
            "Hemograma con recuento de eosinófilos para estratificar beneficio de ICS; espirometría de control y revisión de técnica inhalatoria en cada visita.",
        ),
        related_exam_ids=("cbc_anc", "potassium"),
    ),
    InternationalGuidelineSpec(
        guideline_id="allergic_rhinitis_urticaria_aria",
        domain_code="allergy_rhinitis",
        domain_label_es="Alergia · Rinitis Alérgica y Urticaria",
        title_es="Manejo de Rinitis Alérgica y Urticaria Crónica",
        organization="ARIA (Rinitis Alérgica) & EAACI / GA²LEN (Urticaria · 2024)",
        evidence_year=2024,
        official_source_url="https://www.eaaci.org/guidelines/",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "cetirizine", "levocetirizine", "loratadine", "desloratadine",
            "fexofenadine", "bilastine", "rupatadine", "azelastine",
            "chlorpheniramine", "diphenhydramine", "hydroxyzine",
        ),
        trigger_indications=(),
        first_line_summary_es=(
            "Las guías internacionales ARIA y EAACI posicionan a los antihistamínicos H1 orales de segunda generación no sedantes "
            "(cetirizina, levocetirizina, loratadina, desloratadina, fexofenadina, bilastina, rupatadina) como primera línea en rinitis "
            "alérgica leve-intermitente y urticaria crónica, reservando el corticoide intranasal como pilar en rinitis persistente con congestión."
        ),
        key_decision_anchors_es=(
            "Preferir antihistamínicos de 2.ª generación frente a los de 1.ª generación sedantes por mejor perfil de alerta diurna y seguridad al conducir.",
            "Fexofenadina y bilastina disminuyen su absorción cuando se ingieren con jugos cítricos (pomelo, naranja, manzana); tomar con agua.",
            "En rinitis persistente con obstrucción nasal predominante, el corticoide intranasal diario ofrece mayor control antiinflamatorio local.",
        ),
        avoid_or_caution_es=(
            "Evitar antihistamínicos de 1.ª generación (clorfenamina, difenhidramina, hidroxicina) como uso rutinario, especialmente en mayores de 65 años por sedación y carga anticolinérgica.",
            "Evitar duplicar dos antihistamínicos orales distintos simultáneamente sin indicación médica específica.",
            "Limitar descongestionantes nasales tópicos (oximetazolina/xilometazolina) a pocos días para evitar rinitis medicamentosa de rebote.",
        ),
        monitoring_anchors_es=(
            "Control clínico de síntomas nasales/cutáneos, somnolencia diurna y ajuste de dosis renal si TFGe está disminuida en cetirizina o levocetirizina.",
        ),
        related_exam_ids=("egfr_creatinine",),
    ),
    InternationalGuidelineSpec(
        guideline_id="h_pylori_maastricht_vi",
        domain_code="h_pylori",
        domain_label_es="Gastroenterología · H. pylori",
        title_es="Manejo y Erradicación de Helicobacter pylori",
        organization="Consenso Maastricht VI / Florencia (2022)",
        evidence_year=2022,
        official_source_url="https://gut.bmj.com/content/71/9/1724",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "bismuth subcitrate", "bismuth subsalicylate", "tetracycline", "metronidazole",
            "clarithromycin", "amoxicillin", "levofloxacin", "omeprazole", "esomeprazole", "rabeprazole", "vonoprazan", "fexuprazan", "tegoprazan",
        ),
        trigger_indications=("h_pylori",),
        first_line_summary_es=(
            "En regiones con resistencia a claritromicina alta o desconocida (>15 %), el consenso internacional favorece la terapia cuádruple "
            "con bismuto (IBP o P-CAB + bismuto + tetraciclina + metronidazol) durante 10–14 días o esquemas guiados por susceptibilidad, "
            "evitando repetir antibióticos fallidos previamente."
        ),
        key_decision_anchors_es=(
            "Una supresión ácida potente y sostenida (p. ej., esomeprazol/rabeprazol menos afectados por CYP2C19 UM, o P-CAB como vonoprazán según disponibilidad local) mejora las tasas de erradicación.",
            "La adherencia completa del ciclo (10–14 días) es crítica; conviene anticipar efectos esperados benignos (sabor metálico, lengua/heces oscuras por bismuto) para evitar abandono prematuro.",
            "Confirmar erradicación después del ciclo mediante prueba no invasiva (test de aliento con urea o antígeno fecal) respetando estrictamente los tiempos de lavado.",
        ),
        avoid_or_caution_es=(
            "Evitar alcohol durante metronidazol y al menos 48 horas tras finalizarlo; separar tetraciclina y bismuto de lácteos, calcio, hierro y antiácidos.",
            "Cuando el esquema incluye claritromicina, revisar interacciones mayores por CYP3A4/QTc (simvastatina/atorvastatina, colchicina, amlodipino, anticoagulantes, antiarrítmicos).",
            "No realizar el examen de control mientras se toma IBP o antibióticos recientes: produce falsos negativos frecuentes.",
        ),
        monitoring_anchors_es=(
            "Test de aliento o antígeno fecal ≥4 semanas tras finalizar antibióticos/bismuto y al menos 14 días sin inhibidor de bomba de protones.",
        ),
        related_exam_ids=("h_pylori_eradication_test", "qtc_ecg"),
    ),
    InternationalGuidelineSpec(
        guideline_id="common_infections_who_aware_idsa",
        domain_code="common_infections",
        domain_label_es="Infectología Ambulatoria · Uso Racional",
        title_es="Infecciones Ambulatorias Frecuentes y Marco AWaRe",
        organization="OMS Libro Antibióticos AWaRe (2022/2024) & IDSA",
        evidence_year=2024,
        official_source_url="https://www.who.int/publications/i/item/9789240062382",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "amoxicillin", "clavulanic acid", "nitrofurantoin", "fosfomycin", "cephalexin", "cefadroxil", "cefuroxime",
            "azithromycin", "clarithromycin", "erythromycin", "doxycycline", "clindamycin",
            "ciprofloxacin", "levofloxacin", "moxifloxacin", "sulfamethoxazole", "trimethoprim", "metronidazole", "valacyclovir", "acyclovir", "fluconazole",
        ),
        trigger_indications=("infection_acute",),
        first_line_summary_es=(
            "El marco OMS AWaRe prioriza antibióticos del grupo Access (espectro estrecho, menor presión de resistencia, p. ej. nitrofurantoína "
            "o fosfomicina en cistitis no complicada, amoxicilina en faringitis/otitis/NAC leve) y ciclos cortos basados en evidencia, "
            "reservando fluoroquinolonas (grupo Watch) solo cuando no existan alternativas seguras."
        ),
        key_decision_anchors_es=(
            "Confirmar siempre alergias verdaderas a betalactámicos o sulfonamidas antes de seleccionar terapia empírica.",
            "En infecciones urinarias no complicadas, nitrofurantoína y fosfomicina ofrecen alta eficacia local con mínimo daño colateral de microbiota.",
            "Revisar fármacos crónicos de estrecho margen antes de iniciar macrólidos (claritromicina), azoles (fluconazol) o cotrimoxazol (warfarina, estatinas, colchicina, IECA/ARA-II).",
        ),
        avoid_or_caution_es=(
            "Las agencias regulatorias (FDA/EMA/AEMPS) advierten reservar fluoroquinolonas (ciprofloxacino, levofloxacino, moxifloxacino) por riesgo de tendinopatía, neuropatía, prolongación QTc y alteraciones glucémicas.",
            "Cotrimoxazol (trimetoprim/sulfametoxazol) puede elevar potasio sérico e incrementar el INR en anticoagulados con warfarina/acenocumarol.",
            "Separar fluoroquinolonas y doxiciclina al menos 2–4 horas de lácteos, calcio, hierro, magnesio y zinc para evitar fracaso terapéutico por quelación.",
        ),
        monitoring_anchors_es=(
            "INR a los 3–5 días si se añade antibiótico/azol a warfarina o acenocumarol; TFGe antes de nitrofurantoína; K+ si cotrimoxazol + IECA/ARA-II/espironolactona.",
        ),
        related_exam_ids=("inr", "egfr_creatinine", "potassium", "qtc_ecg"),
    ),
    InternationalGuidelineSpec(
        guideline_id="hiv_tb_who_consolidated",
        domain_code="hiv_tb",
        domain_label_es="Infectología Especializada · VIH y Tuberculosis",
        title_es="Terapia Antirretroviral (VIH / PrEP) y Tuberculosis",
        organization="OMS Guías Consolidadas VIH & TB (2024–2025)",
        evidence_year=2025,
        official_source_url="https://www.who.int/teams/global-hiv-hepatitis-and-stis-programmes/guidelines/hiv-guidelines",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "dolutegravir", "bictegravir", "tenofovir disoproxil", "tenofovir alafenamide",
            "lamivudine", "emtricitabine", "abacavir", "efavirenz", "doravirine", "rilpivirine",
            "darunavir", "atazanavir", "lopinavir", "ritonavir", "cobicistat", "elvitegravir", "zidovudine",
            "rifampin", "rifabutin", "isoniazid", "pyrazinamide", "ethambutol",
        ),
        trigger_indications=(),
        first_line_summary_es=(
            "Las guías consolidadas de la OMS establecen regímenes basados en inhibidores de integrasa de segunda generación "
            "(especialmente TLD: tenofovir disoproxilo + lamivudina + dolutegravir, o esquemas con bictegravir/TAF) como estándar de "
            "primera línea por su alta barrera genética y tolerabilidad; en coinfección con tuberculosis, el manejo de rifampicina exige "
            "revisión estricta de interacciones enzimáticas."
        ),
        key_decision_anchors_es=(
            "Dolutegravir y bictegravir se quelan con cationes polivalentes (calcio, hierro, magnesio, aluminio, zinc): las fichas técnicas describen reglas estrictas de separación horaria o toma con alimentos según el fármaco.",
            "En coinfección TB + VIH con rifampicina, la literatura refiere ajuste específico de dolutegravir (p. ej., 50 mg cada 12 h) y contraindicación con bictegravir o potenciadores (ritonavir/cobicistat).",
            "Antes de iniciar abacavir, el tamizaje farmacogenómico de HLA-B*57:01 es mandatorio para prevenir hipersensibilidad potencialmente mortal.",
        ),
        avoid_or_caution_es=(
            "Rifampicina, ritonavir y cobicistat son modificadores extremos de CYP3A4/UGT/P-gp: revisar absolutamente toda medicación concomitante (anticonceptivos, estatinas, anticoagulantes, anticonvulsivos, corticoides inhalados como fluticasona).",
            "Metformina en usuarios de dolutegravir o bictegravir requiere vigilancia de tolerabilidad y límites de dosis por inhibición del transportador renal OCT2/MATE1.",
            "Rilpivirina requiere acidez gástrica y comida: los inhibidores de bomba de protones están contraindicados junto a rilpivirina.",
        ),
        monitoring_anchors_es=(
            "Función renal (creatinina/TFGe y fosfemia en TDF), perfil hepático (ALT/AST y bilirrubina en antituberculosos), carga viral/CD4 y HLA-B*57:01 previo a abacavir.",
        ),
        related_exam_ids=("egfr_creatinine", "liver_panel", "cbc_anc"),
    ),
    InternationalGuidelineSpec(
        guideline_id="pgx_cpic_fda_aemps",
        domain_code="pgx_precision",
        domain_label_es="Medicina de Precisión · Farmacogenómica",
        title_es="Biomarcadores Farmacogenómicos Accionables",
        organization="CPIC (CC0) · FDA Table of PGx · AEMPS MUH 16/2024",
        evidence_year=2025,
        official_source_url="https://cpicpgx.org/guidelines/",
        license_class="public_domain_cc0",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "clopidogrel", "codeine", "tramadol", "abacavir", "allopurinol", "carbamazepine", "oxcarbazepine", "phenytoin",
            "azathioprine", "mercaptopurine", "capecitabine", "fluorouracil", "irinotecan",
            "warfarin", "acenocoumarol", "simvastatin", "atorvastatin", "tacrolimus", "tamoxifen",
            "citalopram", "escitalopram", "sertraline", "paroxetine", "amitriptyline", "clomipramine", "voriconazole", "omeprazole", "esomeprazole", "lansoprazole", "pantoprazole",
        ),
        trigger_indications=("oncology_transplant", "antiplatelet_cv", "epilepsy_neuralgia", "gout"),
        first_line_summary_es=(
            "Las guías CPIC (dominio público CC0), la tabla FDA de asociaciones farmacogenómicas y la Cartera Común de Biomarcadores "
            "del SNS español (AEMPS MUH 16/2024) clasifican pares gen-fármaco donde el genotipo preventivo evita toxicidades graves "
            "(DPYD-fluoropirimidinas, HLA-B*57:01-abacavir, HLA-B*58:01-alopurinol, HLA-B*15:02-carbamazepina, TPMT/NUDT15-tiopurinas) "
            "o previene fracaso terapéutico (CYP2C19-clopidogrel, CYP2D6-codeína/tramadol/tamoxifeno)."
        ),
        key_decision_anchors_es=(
            "Incluso cuando no existe examen genético individual, la fenoconversión por inhibidores potentes (p. ej., fluoxetina/paroxetina/bupropión sobre CYP2D6, u omeprazol/fluconazol sobre CYP2C19) puede convertir a un metabolizador normal en lento de forma reversible.",
            "La frecuencia de alelos varía marcadamente entre poblaciones (Europa, Latinoamérica mestiza, África subsahariana, Asia Oriental), por lo que la vigilancia contextualiza el riesgo poblacional sin reemplazar un test genético real.",
        ),
        avoid_or_caution_es=(
            "Un perfil poblacional nunca equivale a un genotipo individual: ante fármacos de toxicidad potencialmente mortal (fluoropirimidinas, abacavir, tiopurinas), las fichas técnicas establecen el test previo como estándar de seguridad.",
            "En metabolizadores ultrarrápidos de CYP2D6 (frecuencia mayor en Mediterráneo/Norte de África), codeína y tramadol aumentan el riesgo de toxicidad opioide; en metabolizadores lentos pierden eficacia analgésica.",
        ),
        monitoring_anchors_es=(
            "Hemograma con neutrófilos (RAN) en tiopurinas y fluoropirimidinas; tacrolimus valle C0; CPK dirigida en miopatía asociada a SLCO1B1; INR en warfarina.",
        ),
        related_exam_ids=("cbc_anc", "tacrolimus_trough", "inr", "cpk"),
        is_umbrella=True,
        update_cadence_tier="annual_living",
    ),
    InternationalGuidelineSpec(
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        domain_code="ambulatory_core",
        domain_label_es="Atención Primaria · Tiroides, Gota y Deprescripción",
        title_es="Hipotiroidismo, Gota y Deprescripción Segura en Polifarmacia",
        organization="ATA · ACR Gota · USPSTF · AEMPS/FDA Seguridad Geriátrica",
        evidence_year=2024,
        official_source_url="https://www.uspreventiveservicestaskforce.org/uspstf/recommendation-topics",
        license_class="citation_only_original_synthesis",
        verbatim_text_allowed=False,
        last_clinical_review_iso="2026-12-13",
        trigger_drug_inns=(
            "levothyroxine", "methimazole", "allopurinol", "febuxostat", "colchicine",
            "alendronate", "denosumab", "teriparatide", "calcium carbonate", "vitamin d",
            "diazepam", "clonazepam", "lorazepam", "alprazolam", "zolpidem", "zopiclone",
            "amitriptyline", "hydroxyzine", "chlorpheniramine", "diphenhydramine", "oxybutynin", "quetiapine", "risperidone", "haloperidol", "omeprazole", "esomeprazole",
        ),
        trigger_indications=("hypothyroidism", "gout", "osteoporosis", "sleep_anxiety"),
        first_line_summary_es=(
            "Reúne principios de referencia en atención primaria: dosificación constante y separada de cationes en levotiroxina (ATA), "
            "estrategia treat-to-target con alopurinol e inicio gradual + profilaxis antiinflamatoria en gota (ACR), y revisión periódica "
            "de polifarmacia en mayores de 65 años enfocada en reducir carga anticolinérgica, riesgo de caídas y cascadas de prescripción."
        ),
        key_decision_anchors_es=(
            "Levotiroxina: constancia en la hora de toma y separación ≥4 horas de calcio, hierro, magnesio y sucralfato; evaluar TSH recién a las 6–8 semanas de cada ajuste.",
            "Gota (ACR): no suspender alopurinol durante un brote agudo si ya estaba en uso crónico; titular progresivamente según ácido úrico objetivo y función renal.",
            "Deprescripción en mayores: revisar periódicamente benzodiacepinas/hipnóticos Z, antihistamínicos sedantes, anticolinérgicos urinarios e IBP sin indicación activa, siempre con descenso gradual guiado para evitar rebote.",
        ),
        avoid_or_caution_es=(
            "En mayores de 65 años o fragilidad, la combinación simultánea de ≥3 fármacos con acción sobre el SNC (benzodiacepinas, opioides, antidepresivos sedantes, antipsicóticos, gabapentinoides) multiplica el riesgo de caídas y fracturas.",
            "Evitar aspirina en prevención primaria en adultos ≥60 años sin enfermedad cardiovascular establecida (guía USPSTF), valorando riesgo hemorrágico.",
            "Cautela con suplementos de biotina en dosis altas: interfieren en inmunoensayos de TSH y troponina simulando resultados falsos.",
        ),
        monitoring_anchors_es=(
            "TSH y T4 libre a las 6–8 semanas de ajuste de levotiroxina; ácido úrico a las 4–6 semanas de titular alopurinol/febuxostat; vitamina B12, magnesio y ferritina en IBP crónico.",
        ),
        related_exam_ids=("tsh_ft4", "uric_acid", "micronutrients_b12_mg_ferritin", "sodium"),
        is_umbrella=True,
        update_cadence_tier="biennial",
    ),
)

GUIDELINE_BY_ID: dict[str, InternationalGuidelineSpec] = {
    g.guideline_id: g for g in INTERNATIONAL_GUIDELINES
}


# On-demand Local Country Deltas (copyright-clean original syntheses referencing official public authorities)
LOCAL_GUIDELINE_DELTAS: dict[str, dict[str, LocalGuidelineDeltaSpec]] = {
    "CL": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="CL",
            country_name_es="Chile",
            authority_name_es="MINSAL Chile · Guías Clínicas GES / APS",
            program_label_es="GES Hipertensión Arterial Primaria (≥15 años) · PSCV CESFAM",
            formulary_alignment_es="Canasta APS/CENABAST habitual: losartán, enalapril, amlodipino, hidroclorotiazida, espironolactona.",
            key_local_nuances_es=(
                "En la red pública APS (Programa de Salud Cardiovascular), la estrategia HEARTS Chile prioriza combinaciones fijas o pares estandarizados con enalapril/losartán + amlodipino o hidroclorotiazida.",
                "El acceso garantizado GES cubre confirmación diagnóstica y controles periódicos de función renal y electrolitos en CESFAM.",
            ),
            official_portal_url="https://diprece.minsal.cl/garantias-explicitas-en-salud-auge-o-ges/",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="CL",
            country_name_es="Chile",
            authority_name_es="MINSAL Chile · Orientaciones Técnicas PSCV / GES DM2",
            program_label_es="GES Diabetes Mellitus Tipo 2 · Ley Ricarte Soto / APS",
            formulary_alignment_es="Canasta pública base: metformina (IR/XR), glibenclamida/gliclazida, insulinas NPH/análogos; SGLT2 (empagliflozina/dapagliflozina) en expansión progresiva para alto riesgo cardiorrenal.",
            key_local_nuances_es=(
                "Al revisar pacientes mayores atendidos en APS con glibenclamida, las orientaciones clínicas recomiendan vigilar estrechamente hipoglucemia y función renal.",
                "Fondo de Farmacia (FOFAR) entrega continuidad sin costo de medicamentos crónicos cardiovasculares y DM2 en atención primaria.",
            ),
            official_portal_url="https://diprece.minsal.cl/garantias-explicitas-en-salud-auge-o-ges/",
        ),
        "ckd_renal": LocalGuidelineDeltaSpec(
            country_iso2="CL",
            country_name_es="Chile",
            authority_name_es="MINSAL Chile · Guía Prevención Secundaria ERC / GES",
            program_label_es="PSCV Nefroprotección & GES ERC Etapa 4–5",
            formulary_alignment_es="Tamizaje anual de TFGe (CKD-EPI) y RAC (relación albúmina/creatinina) en hipertensos y diabéticos bajo control PSCV.",
            key_local_nuances_es=(
                "Criterios locales de derivación a nefrología consideran descenso sostenido de TFGe <30 mL/min, albuminuria persistente elevada o hiperkalemia refractaria.",
            ),
            official_portal_url="https://diprece.minsal.cl/",
        ),
        "asthma": LocalGuidelineDeltaSpec(
            country_iso2="CL",
            country_name_es="Chile",
            authority_name_es="MINSAL Chile · Salas ERA / IRA & GES Asma",
            program_label_es="GES Asma Bronquial Moderada y Grave (adulto y pediátrico)",
            formulary_alignment_es="Disponibilidad habitual en red pública: budesonida, budesonida/formoterol, fluticasona/salmeterol y salbutamol en salas ERA/IRA.",
            key_local_nuances_es=(
                "Las Salas ERA (adultos) e IRA (pediátricas) realizan control de técnica inhalatoria con aerocámara y seguimiento espirométrico sin costo en APS.",
            ),
            official_portal_url="https://diprece.minsal.cl/garantias-explicitas-en-salud-auge-o-ges/",
        ),
        "copd": LocalGuidelineDeltaSpec(
            country_iso2="CL",
            country_name_es="Chile",
            authority_name_es="MINSAL Chile · GES EPOC & Salas ERA",
            program_label_es="GES Enfermedad Pulmonar Obstructiva Crónica",
            formulary_alignment_es="Arsenal ERA/GES contempla broncodilatadores de acción prolongada (tiotropio, LABA/LAMA) según gravedad clínica.",
            key_local_nuances_es=(
                "Evaluar exacerbaciones en Sala ERA y verificar acceso a rehabilitación pulmonar y vacunación influenza/neumocócica del PNI.",
            ),
            official_portal_url="https://diprece.minsal.cl/garantias-explicitas-en-salud-auge-o-ges/",
        ),
        "hiv_tb": LocalGuidelineDeltaSpec(
            country_iso2="CL",
            country_name_es="Chile",
            authority_name_es="MINSAL Chile · GES VIH/SIDA & Programa PROCET (TB)",
            program_label_es="GES VIH (tarifado gratuito) · Programa Control Tuberculosis",
            formulary_alignment_es="Esquemas de primera línea alineados con inhibidores de integrasa (TDF/FTC o 3TC + dolutegravir o TAF/FTC/bictegravir según centro).",
            key_local_nuances_es=(
                "El tratamiento antirretroviral y antituberculoso se entrega de forma centralizada y garantizada; toda medicación externa (p. ej., suplementos de calcio/hierro u OTC) debe conciliarse en el policlínico.",
            ),
            official_portal_url="https://diprece.minsal.cl/garantias-explicitas-en-salud-auge-o-ges/",
        ),
        "h_pylori": LocalGuidelineDeltaSpec(
            country_iso2="CL",
            country_name_es="Chile",
            authority_name_es="MINSAL Chile · GES Erradicación H. pylori",
            program_label_es="GES Tratamiento de Erradicación de Helicobacter pylori",
            formulary_alignment_es="Considerar la elevada resistencia local a claritromicina documentada en Chile al elegir esquemas cuádruples con bismuto o terapia optimizada.",
            key_local_nuances_es=(
                "Dada la alta carga de cáncer gástrico en Chile, las guías nacionales enfatizan confirmar erradicación en pacientes de riesgo o úlcera péptica respetando el lavado de IBP y antibióticos.",
            ),
            official_portal_url="https://diprece.minsal.cl/garantias-explicitas-en-salud-auge-o-ges/",
        ),
        "ambulatory_core": LocalGuidelineDeltaSpec(
            country_iso2="CL",
            country_name_es="Chile",
            authority_name_es="MINSAL Chile · GES Hipotiroidismo & Control Adulto Mayor (EMPAM)",
            program_label_es="GES Hipotiroidismo (≥15 años) · EMPAM",
            formulary_alignment_es="Levotiroxina y alopurinol de acceso universal en APS/FOFAR; revisión de polifarmacia integrada en control EMPAM en mayores de 65 años.",
            key_local_nuances_es=(
                "En farmacias chilenas es frecuente la sustitución entre marcas bioequivalentes (sello amarillo ISP); en levotiroxina conviene mantener consistencia de laboratorio y controlar TSH si se cambia.",
            ),
            official_portal_url="https://www.ispch.gob.cl/",
        ),
    },
    "ES": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="ES",
            country_name_es="España",
            authority_name_es="SNS España · GuíaSalud / AEMPS",
            program_label_es="Cartera Común SNS · Receta Electrónica Interoperable",
            formulary_alignment_es="Financiación SNS amplia para IECA, ARA-II, calcioantagonistas, tiazidas y combinaciones a dosis fija.",
            key_local_nuances_es=(
                "En Atención Primaria del SNS se fomenta el seguimiento compartido médico-enfermería-farmacia comunitaria (programas de SPD y conciliación tras alta hospitalaria).",
            ),
            official_portal_url="https://portal.guiasalud.es/",
        ),
        "heart_failure_af": LocalGuidelineDeltaSpec(
            country_iso2="ES",
            country_name_es="España",
            authority_name_es="AEMPS Informes de Posicionamiento Terapéutico (IPT) · SNS",
            program_label_es="IPT Anticoagulantes Orales & Pilares IC · Visado SNS",
            formulary_alignment_es="ACOD (apixabán, rivaroxabán, dabigatrán, edoxabán), ARNI y SGLT2 sujetos a criterios de financiación/IPT vigentes en cada comunidad autónoma.",
            key_local_nuances_es=(
                "En usuarios de acenocumarol (Sintrom®), el control de tiempo en rango terapéutico (TRT) guía la consideración de cambio a ACOD según IPT.",
            ),
            official_portal_url="https://www.aemps.gob.es/medicamentos-de-uso-humano/informes-de-posicionamiento-terapeutico/",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="ES",
            country_name_es="España",
            authority_name_es="GuíaSalud / AEMPS IPT · SNS",
            program_label_es="IPT SGLT2 y Agonistas GLP-1 · Financiación SNS",
            formulary_alignment_es="Metformina e iSGLT2 ampliamente financiados; agonistas GLP-1/GIP requieren criterios de visado SNS (p. ej., IMC ≥30 kg/m² en DM2) y presentan alertas ocasionales de suministro en CIMA.",
            key_local_nuances_es=(
                "Verificar alertas activas de problemas de suministro en AEMPS CIMA antes de modificar esquemas de GLP-1 o insulinas.",
            ),
            official_portal_url="https://cima.aemps.gob.es/",
        ),
        "pgx_precision": LocalGuidelineDeltaSpec(
            country_iso2="ES",
            country_name_es="España",
            authority_name_es="Ministerio de Sanidad · AEMPS Nota MUH 16/2024",
            program_label_es="Cartera Común de Servicios de Genómica del SNS (12 genes PGx)",
            formulary_alignment_es="Incluye determinación financiada para genes prioritarios (DPYD, TPMT, NUDT15, HLA-B*57:01, HLA-B*58:01, HLA-B*15:02, CYP2C19, CYP2D6, CYP2C9, VKORC1, SLCO1B1, UGT1A1) según protocolo autonómico.",
            key_local_nuances_es=(
                "La base de datos de Biomarcadores Farmacogenómicos de la AEMPS vincula cada gen con las fichas técnicas oficiales autorizadas en España.",
            ),
            official_portal_url="https://www.aemps.gob.es/medicamentos-de-uso-humano/base-de-datos-de-biomarcadores-farmacogenomicos/",
        ),
        "common_infections": LocalGuidelineDeltaSpec(
            country_iso2="ES",
            country_name_es="España",
            authority_name_es="Plan Nacional frente a la Resistencia a los Antibióticos (PRAN)",
            program_label_es="Guía Terapéutica Antimicrobiana del SNS (PRAN)",
            formulary_alignment_es="Fosfomicina trometamol (dosis única 3 g) y nitrofurantoína en ciclos cortos como referencia habitual en cistitis no complicada; restricción estricta de fluoroquinolonas (AEMPS).",
            key_local_nuances_es=(
                "La Guía PRAN ofrece recomendaciones diferenciadas por comunidad y entorno (Atención Primaria, Pediatría y Sociosanitario).",
            ),
            official_portal_url="https://www.resistenciaantibioticos.es/es/guias-terapeuticas-antimicrobianas-sns",
        ),
    },
    "MX": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="MX",
            country_name_es="México",
            authority_name_es="CENETEC / Secretaría de Salud · CNIS",
            program_label_es="Guía de Práctica Clínica (GPC) HTA · IMSS / ISSSTE",
            formulary_alignment_es="Cuadro Básico / CNIS: losartán, telmisartán, enalapril, amlodipino, hidroclorotiazida, clortalidona, espironolactona.",
            key_local_nuances_es=(
                "Las GPC CENETEC y protocolos de atención integral (PAI IMSS) priorizan combinaciones accesibles del CNIS y seguimiento trimestral de función renal y electrolitos.",
            ),
            official_portal_url="https://cenetec-difusion.com/gpc-sns/",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="MX",
            country_name_es="México",
            authority_name_es="CENETEC · PAI Diabetes IMSS / CNIS",
            program_label_es="GPC Diabetes Mellitus Tipo 2 · Protocolo de Atención Integral",
            formulary_alignment_es="CNIS contempla metformina, iSGLT2 (dapagliflozina/empagliflozina en criterios institucionales), linagliptina/sitagliptina e insulinas.",
            key_local_nuances_es=(
                "Se recomienda verificar acceso efectivo en farmacia institucional antes de prescribir combinaciones nuevas para evitar interrupciones por gasto de bolsillo.",
            ),
            official_portal_url="https://cenetec-difusion.com/gpc-sns/",
        ),
    },
    "CO": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="CO",
            country_name_es="Colombia",
            authority_name_es="MinSalud Colombia · IETS / RIAS",
            program_label_es="RIAS Cardio-Cerebro-Vascular · Plan de Beneficios (PBS)",
            formulary_alignment_es="PBS incluye losartán, enalapril, amlodipino, hidroclorotiazida, clortalidona, espironolactona y combinaciones seleccionadas.",
            key_local_nuances_es=(
                "Las Rutas Integrales de Atención en Salud (RIAS) estructuran el seguimiento del riesgo cardiovascular y nefroprotección mediante EPS/IPS con control periódico de TFGe y albuminuria.",
            ),
            official_portal_url="https://www.minsalud.gov.co/",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="CO",
            country_name_es="Colombia",
            authority_name_es="MinSalud / IETS · PBS & MIPRES",
            program_label_es="Guía de Práctica Clínica DM2 · PBS / MIPRES",
            formulary_alignment_es="Amplia actualización del PBS con cobertura de metformina, iSGLT2, iDPP-4 e insulinas; tecnologías fuera de PBS se gestionan mediante plataforma MIPRES.",
            key_local_nuances_es=(
                "Confirmar cobertura vigente en PBS o pertinencia MIPRES para asegurar continuidad mensual de entregas sin brechas.",
            ),
            official_portal_url="https://www.minsalud.gov.co/",
        ),
    },
    "AR": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="AR",
            country_name_es="Argentina",
            authority_name_es="Ministerio de Salud de la Nación (MSAL) · SAC / SAHA",
            program_label_es="Guía Nacional HTA · Programa Remediar / Vademécum PAMI",
            formulary_alignment_es="Disponibilidad en botiquín Remediar y cobertura PAMI para enalapril, losartán, amlodipino, hidroclorotiazida, atenolol/carvedilol.",
            key_local_nuances_es=(
                "En Argentina la prescripción por nombre genérico (Ley 25.649) facilita conciliar equivalentes en farmacia y prevenir duplicidades por distintas marcas comerciales.",
            ),
            official_portal_url="https://www.argentina.gob.ar/salud",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="AR",
            country_name_es="Argentina",
            authority_name_es="MSAL Argentina · Programa Nacional de Diabetes (PRONADIA)",
            program_label_es="Guía Práctica Clínica Nacional DM2 · Cobertura Ley 26.914",
            formulary_alignment_es="La normativa nacional respalda la cobertura de fármacos antidiabéticos e insumos de automonitoreo según indicación médica.",
            key_local_nuances_es=(
                "Conciliar prescripciones entre obras sociales, PAMI y prepagas para evitar solapamiento de antidiabéticos o suplementos.",
            ),
            official_portal_url="https://www.argentina.gob.ar/salud",
        ),
    },
    "PE": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="PE",
            country_name_es="Perú",
            authority_name_es="MINSA Perú · IETSI EsSalud / PNUME",
            program_label_es="Guía Técnica HTA MINSA · Petitorio Nacional Único (PNUME)",
            formulary_alignment_es="PNUME prioriza enalapril, losartán, amlodipino, hidroclorotiazida y espironolactona en establecimientos públicos y EsSalud.",
            key_local_nuances_es=(
                "En establecimientos del primer nivel, la implementación de HEARTS Perú estandariza esquemas simples de 1–2 pasos con seguimiento de presión arterial y función renal.",
            ),
            official_portal_url="https://www.gob.pe/minsa",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="PE",
            country_name_es="Perú",
            authority_name_es="MINSA / IETSI EsSalud · PNUME",
            program_label_es="Guía Técnica DM2 · PNUME",
            formulary_alignment_es="PNUME base incluye metformina, glibenclamida e insulinas; tecnologías adicionales en EsSalud se guían por dictámenes IETSI.",
            key_local_nuances_es=(
                "Vigilar riesgo de hipoglucemia en adultos mayores tratados con glibenclamida del petitorio base y revisar TFGe periódicamente.",
            ),
            official_portal_url="https://www.gob.pe/minsa",
        ),
    },
    "BR": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="BR",
            country_name_es="Brasil",
            authority_name_es="Ministerio de Salud (SUS) · CONITEC / RENAME",
            program_label_es="PCDT / Línea de Cuidado HTA · Farmácia Popular",
            formulary_alignment_es="Acceso gratuito vía SUS / Farmácia Popular: losartán, enalapril, captopril, amlodipino, hidroclorotiazida, atenolol y espironolactona.",
            key_local_nuances_es=(
                "La Relación Nacional de Medicamentos Esenciales (RENAME) y el programa Farmácia Popular aseguran continuidad sin costo de antihipertensivos de primera línea.",
            ),
            official_portal_url="https://www.gov.br/conitec/pt-br/assuntos/avaliacao-de-tecnologias-em-saude/protocolos-clinicos-e-diretrizes-terapeuticas",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="BR",
            country_name_es="Brasil",
            authority_name_es="Ministerio de Salud · CONITEC PCDT DM2",
            program_label_es="PCDT Diabetes Mellitus Tipo 2 · SUS / Farmácia Popular",
            formulary_alignment_es="RENAME / Farmácia Popular: metformina, gliclazida, glibenclamida, insulinas y dapagliflozina (según criterios PCDT de alto riesgo CV, edad o ERC).",
            key_local_nuances_es=(
                "El protocolo clínico del SUS incorpora dapagliflozina bajo criterios específicos de riesgo cardiovascular y enfermedad renal, integrado a la atención primaria (UBS).",
            ),
            official_portal_url="https://www.gov.br/conitec/pt-br/",
        ),
        "asthma": LocalGuidelineDeltaSpec(
            country_iso2="BR",
            country_name_es="Brasil",
            authority_name_es="Ministerio de Salud · CONITEC PCDT Asma",
            program_label_es="PCDT Asma · Farmácia Popular y CEAF",
            formulary_alignment_es="Beclometasona, salbutamol e ipratropio en Farmácia Popular; budesonida/formoterol disponible vía componente especializado (CEAF) según protocolo.",
            key_local_nuances_es=(
                "Alineado a la estrategia antiinflamatoria GINA, priorizando corticoide inhalado y evitando el uso aislado de salbutamol.",
            ),
            official_portal_url="https://www.gov.br/conitec/pt-br/",
        ),
    },
    "PT": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="PT",
            country_name_es="Portugal",
            authority_name_es="Dirección General de Salud (DGS) · INFARMED / SNS",
            program_label_es="Normas de Orientación Clínica DGS · Financiamiento SNS",
            formulary_alignment_es="Alineación directa con directrices ESC y prescripción obligatoria por Denominación Común Internacional (DCI) en el sistema público portugués (SNS).",
            key_local_nuances_es=(
                "Consultar el portal INFARMED (Infomed) para confirmar fichas técnicas oficiales y disponibilidad de genéricos con cobertura pública.",
            ),
            official_portal_url="https://normas.dgs.min-saude.pt/",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="PT",
            country_name_es="Portugal",
            authority_name_es="DGS Portugal · INFARMED / SNS",
            program_label_es="Norma DGS Abordaje Terapéutico DM2 · SNS",
            formulary_alignment_es="Cobertura escalonada en el SNS para metformina, iSGLT2, iDPP-4 y agonistas GLP-1 según criterios clínicos vigentes.",
            key_local_nuances_es=(
                "La prescripción por nombre genérico (DCI) ayuda a reducir duplicidades entre marcas equivalentes en farmacia comunitaria.",
            ),
            official_portal_url="https://normas.dgs.min-saude.pt/",
        ),
    },
    "GB": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="GB",
            country_name_es="Reino Unido",
            authority_name_es="NICE (Instituto Nacional de Excelencia en Salud) · NHS",
            program_label_es="Guía NICE NG136 · Hipertensión en Adultos",
            formulary_alignment_es="NICE NG136 estratifica el paso 1 por edad (<55 años o diabetes: IECA/ARA-II; ≥55 años o ascendencia africana/caribeña sin DM2: calcioantagonista) y confirma con MAPA/AMPA.",
            key_local_nuances_es=(
                "A diferencia de ESC 2024 (combinación inicial amplia), NICE NG136 contempla inicio escalonado secuencial con confirmación sistemática mediante monitoreo ambulatorio.",
            ),
            official_portal_url="https://www.nice.org.uk/guidance/ng136",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="GB",
            country_name_es="Reino Unido",
            authority_name_es="NICE · Formulario de Medicamentos NHS",
            program_label_es="Guía NICE NG28 · Diabetes Tipo 2 en Adultos",
            formulary_alignment_es="Metformina + inhibidor SGLT2 precoz en personas con enfermedad CV establecida, insuficiencia cardíaca crónica o riesgo cardiovascular elevado.",
            key_local_nuances_es=(
                "NICE integra la evaluación de riesgo cardiovascular a 10 años para introducir inhibidores SGLT2 tempranamente junto a metformina.",
            ),
            official_portal_url="https://www.nice.org.uk/guidance/ng28",
        ),
    },
    "US": {
        "hypertension": LocalGuidelineDeltaSpec(
            country_iso2="US",
            country_name_es="Estados Unidos",
            authority_name_es="ACC / AHA · FDA DailyMed · USPSTF",
            program_label_es="Guía ACC/AHA de Presión Arterial · Fichas FDA",
            formulary_alignment_es="Primera línea con tiazidas (especialmente clortalidona/indapamida o hidroclorotiazida), calcioantagonistas, IECA o ARA-II; umbral diagnóstico de etapa 1 en ≥130/80 mmHg.",
            key_local_nuances_es=(
                "Comprobar etiquetas oficiales vigentes en FDA DailyMed para advertencias mayores y criterios de ajuste renal.",
            ),
            official_portal_url="https://dailymed.nlm.nih.gov/dailymed/",
        ),
        "diabetes_t2": LocalGuidelineDeltaSpec(
            country_iso2="US",
            country_name_es="Estados Unidos",
            authority_name_es="Estándares de Cuidado ADA · FDA DailyMed",
            program_label_es="ADA 2025/2026 · Cobertura por Formulario",
            formulary_alignment_es="Amplia adopción de inhibidores SGLT2 y agonistas GLP-1/GIP con protección cardiorrenal; verificar cobertura del plan de salud para evitar abandono por costo.",
            key_local_nuances_es=(
                "Revisar fichas FDA DailyMed para advertencias perioperatorias (riesgo de aspiración con GLP-1 o cetoacidosis con SGLT2).",
            ),
            official_portal_url="https://diabetesjournals.org/care/standards-of-care",
        ),
    },
}

REGIONAL_FALLBACK_DELTA: dict[str, LocalGuidelineDeltaSpec] = {
    "LATAM": LocalGuidelineDeltaSpec(
        country_iso2="RL",
        country_name_es="Latinoamérica (Referencia Regional)",
        authority_name_es="OPS / OMS · Iniciativa HEARTS en las Américas",
        program_label_es="Vía Clínica HEARTS & Lista Modelo OMS de Medicamentos Esenciales",
        formulary_alignment_es="Prioriza medicamentos genéricos esenciales de eficacia probada (enalapril/losartán, amlodipino, hidroclorotiazida, metformina, estatinas, budesonida, TLD) disponibles en sistemas públicos.",
        key_local_nuances_es=(
            "Para países sin delta normativo específico cargado en esta versión, la vía clínica OPS/OMS HEARTS ofrece un marco estandarizado de referencia en atención primaria.",
            "Confirmar siempre la cobertura vigente en el petitorio o cuadro básico nacional y el portal sanitario del país seleccionado.",
        ),
        official_portal_url="https://www.paho.org/es/hearts-americas",
        delta_specificity="regional_fallback",
    ),
    "GLOBAL": LocalGuidelineDeltaSpec(
        country_iso2="GL",
        country_name_es="Referencia Internacional",
        authority_name_es="OMS · Lista Modelo de Medicamentos Esenciales (EML)",
        program_label_es="WHO Essential Medicines List & Guías Clínicas Globales",
        formulary_alignment_es="Referencia internacional armonizada para conciliar alternativas terapéuticas disponibles según el formulario sanitario local.",
        key_local_nuances_es=(
            "Las recomendaciones internacionales deben contrastarse siempre con el registro sanitario, disponibilidad de fármacos y guías clínicas oficiales del país de práctica.",
        ),
        official_portal_url="https://list.essentialmeds.org/",
        delta_specificity="regional_fallback",
    ),
}


SUPPORTED_LOCAL_DELTA_COUNTRIES: tuple[tuple[str, str, str], ...] = ALL_34_SUPPORTED_COUNTRY_TUPLES


def get_local_delta_for_guideline(domain_code: str, country_iso2: str, region: str = "LATAM") -> LocalGuidelineDeltaSpec:
    """Return an on-demand local country delta for any of the 34 supported countries without wrong-disease URL leakage."""
    iso = (country_iso2 or "CL").upper()
    badges = tuple(build_formulary_badges_for_domain(iso, domain_code))

    # Layer 2: Curated domain-specific national delta (when available)
    country_map = LOCAL_GUIDELINE_DELTAS.get(iso)
    if country_map and domain_code in country_map:
        curated = country_map[domain_code]
        if curated.formulary_badges or not badges:
            return curated
        return LocalGuidelineDeltaSpec(
            country_iso2=curated.country_iso2,
            country_name_es=curated.country_name_es,
            authority_name_es=curated.authority_name_es,
            program_label_es=curated.program_label_es,
            formulary_alignment_es=curated.formulary_alignment_es,
            key_local_nuances_es=curated.key_local_nuances_es,
            official_portal_url=curated.official_portal_url,
            last_reviewed_iso=curated.last_reviewed_iso,
            license_class=curated.license_class,
            verbatim_text_allowed=False,
            delta_specificity="domain_curated",
            divergence_summary_es=curated.divergence_summary_es,
            formulary_badges=badges,
        )

    # Layer 1: Unified 34-country health system synthesis (uses strictly general authority portal URL — never clones another disease URL!)
    sys_spec = get_country_health_system(iso)
    if sys_spec is not None:
        return LocalGuidelineDeltaSpec(
            country_iso2=sys_spec.iso2,
            country_name_es=sys_spec.country_name_es,
            authority_name_es=sys_spec.guideline_authority_es,
            program_label_es=f"Referencia sanitaria local · {sys_spec.formulary_short} ({sys_spec.country_name_es})",
            formulary_alignment_es=(
                f"Para esta área terapéutica en {sys_spec.country_name_es}, aplicar la guía internacional de base "
                f"verificando cobertura y dispensación en {sys_spec.formulary_short}. {sys_spec.formulary_note_es}"
            ),
            key_local_nuances_es=(
                f"Consultar el portal institucional de {sys_spec.guideline_authority_es} para confirmar protocolos vigentes y registro oficial ({sys_spec.regulatory_agency}).",
            ),
            official_portal_url=sys_spec.guideline_portal_url,
            last_reviewed_iso="2026-12-17",
            license_class="citation_only_original_synthesis",
            verbatim_text_allowed=False,
            delta_specificity="country_system_synthesized",
            formulary_badges=badges,
        )

    if region == "LATAM":
        return REGIONAL_FALLBACK_DELTA["LATAM"]
    return REGIONAL_FALLBACK_DELTA["GLOBAL"]


# Auto-load approved declarative guideline packs (`backend/app/data/guidelines/pack_*/`)
def _hydrate_guideline_packs() -> None:
    global INTERNATIONAL_GUIDELINES
    from app.data.guideline_registry import apply_packs_to_guidelines_catalog

    g_list = list(INTERNATIONAL_GUIDELINES)
    apply_packs_to_guidelines_catalog(
        g_list,
        GUIDELINE_BY_ID,
        LOCAL_GUIDELINE_DELTAS,
        InternationalGuidelineSpec,
        LocalGuidelineDeltaSpec,
    )
    INTERNATIONAL_GUIDELINES = tuple(g_list)


_hydrate_guideline_packs()
