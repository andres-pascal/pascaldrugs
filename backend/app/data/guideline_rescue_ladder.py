"""Guideline Rescue Ladder Catalog (v2.32.0 · Clean-Room · No-SaMD · 0% PHI).

Provides structured, guideline-backed cross-class escalation, enabler therapy,
formulation switch, deprescribing, and explicit clinical-threshold monitoring protocols
when standard same-class substitution reaches a dead-end (`D1–D4`).

Every INN referenced in `GUIDELINE_RESCUE_LADDERS` MUST exist in `DRUG_BY_INN_EN`
(enforced by Governance CI Gate 11).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES_MULTI, GUIDELINE_ENRICHMENT
from app.data.guidelines_catalog import GUIDELINE_BY_ID
from app.data.mechanistic_tensor import infer_mechanistic_tensor, shares_therapeutic_pillar
from app.schemas import ConfirmedFormulationCode, RescueKindCode

# Cross-cutting / multi-disease safety guidelines that MUST NEVER be used for generic drug-swap escalation!
_CROSS_CUTTING_NON_SUBSTITUTION_GIDS: frozenset[str] = frozenset({
    "pgx_cpic_fda_aemps",
    "ckd_kdigo_2024",
    "ambulatory_thyroid_gout_geriatrics",
    "pediatrics_acute_stewardship_who_aap",
    "hiv_tb_who_consolidated",
})


@dataclass(frozen=True)
class RescueLadderStepSpec:
    step_id: str
    rescue_kind: RescueKindCode
    action_type: Literal[
        "switch_drug",
        "add_enabler",
        "deprescribe",
        "formulation_switch",
        "monitor_keep",
    ]
    candidate_inn_en: str | None  # None for deprescribe/monitor_keep/formulation_switch
    title_es: str
    mechanism_rationale_es: str
    guideline_citation_es: str
    evidence_grade_es: str
    monitoring_labs_es: tuple[str, ...] = ()
    monitoring_thresholds_es: tuple[str, ...] = ()
    timing_note_es: str | None = None
    confirmed_formulation_code: ConfirmedFormulationCode | None = None
    requires_flags: tuple[str, ...] = ()
    avoid_when_inns_present: tuple[str, ...] = ()


@dataclass(frozen=True)
class GuidelineRescueLadder:
    ladder_id: str
    guideline_id: str
    therapeutic_goal_code: str
    goal_label_es: str
    trigger_inns: frozenset[str]
    trigger_edge_tokens: tuple[str, ...]
    trigger_profile_flags: tuple[str, ...]
    steps: tuple[RescueLadderStepSpec, ...]
    monitoring_thresholds_fallback_es: tuple[str, ...]


GUIDELINE_RESCUE_LADDERS: tuple[GuidelineRescueLadder, ...] = (
    # ------------------------------------------------------------------
    # 1. HTA / IC / ERC + Hiperkalemia (SRAA / ARM / BB bloqueados por K+)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="htn_hyperkalemia_rescue",
        guideline_id="ckd_kdigo_2024",
        therapeutic_goal_code="htn_hyperkalemia_rescue",
        goal_label_es="Control de HTA / nefroprotección en presencia de hiperkalemia",
        trigger_inns=frozenset(
            {
                "losartan", "valsartan", "candesartan", "irbesartan", "telmisartan", "olmesartan", "azilsartan",
                "enalapril", "lisinopril", "ramipril", "perindopril", "captopril", "benazepril",
                "spironolactone", "eplerenone", "finerenone", "sacubitril/valsartan",
            }
        ),
        trigger_edge_tokens=("hiperkalemia", "potasio", "hyperkalemia", "k+"),
        trigger_profile_flags=("hyperkalemia",),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_enabler_patiromer",
                rescue_kind="add_enabler",
                action_type="add_enabler",
                candidate_inn_en="patiromer",
                title_es="Mantener bloqueo SRAA + añadir Patiromer (quelante de K+ · KDIGO 2024)",
                mechanism_rationale_es="Intercambiador catiónico no absorbible de potasio en colon que permite sostener la nefroprotección SRAA sin hiperkalemia sostenida.",
                guideline_citation_es="KDIGO 2024 ERC (Recomendación 3.6) · ESC Insuficiencia Cardíaca 2023",
                evidence_grade_es="KDIGO Nivel 1B · ESC Clase IIa",
                monitoring_labs_es=("Potasio sérico (K+) a las 1–2 semanas", "Magnesio sérico (Mg2+)", "Creatinina / TFGe"),
                monitoring_thresholds_es=(
                    "Controlar K+ y Mg2+ a las 1–2 semanas tras iniciar patiromer",
                    "Revalorar dosis SRAA si K+ > 5,5 mEq/L persistente pese a quelante",
                    "Separar patiromer ≥3 h de levotiroxina, metformina y quinolonas",
                ),
                timing_note_es="Separar ≥3 h de otros medicamentos orales (levotiroxina, metformina, ciprofloxacino).",
                avoid_when_inns_present=("patiromer", "sodium zirconium cyclosilicate"),
            ),
            RescueLadderStepSpec(
                step_id="rescue_enabler_szc",
                rescue_kind="add_enabler",
                action_type="add_enabler",
                candidate_inn_en="sodium zirconium cyclosilicate",
                title_es="Mantener bloqueo SRAA + añadir Ciclosilicato de zirconio sódico (KDIGO 2024)",
                mechanism_rationale_es="Atrapador selectivo de K+ en tracto GI con inicio rápido (~1 h) que facilita preservar terapias modificadoras SRAA en ERC/IC.",
                guideline_citation_es="KDIGO 2024 ERC · ESC IC 2023 · EMA EPAR Lokelma",
                evidence_grade_es="KDIGO Nivel 1B · ESC Clase IIa",
                monitoring_labs_es=("Potasio sérico (K+) en 48–72 h y semanal", "Signos de edema / sobrecarga de Na+"),
                monitoring_thresholds_es=(
                    "Vigilar sobrecarga de volumen/edema por aporte de sodio (~400 mg por 5 g)",
                    "Suspender/ajustar si K+ < 3,5 mEq/L o persiste K+ > 5,5 mEq/L",
                    "Separar ≥2 h de fármacos con absorción dependiente de pH gástrico",
                ),
                timing_note_es="Separar ≥2 h de fármacos dependientes de pH gástrico; vigilar balance de sodio.",
                avoid_when_inns_present=("patiromer", "sodium zirconium cyclosilicate"),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_furosemide",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="furosemide",
                title_es="Escalar/sustituir por Furosemida (diurético de asa kaliurético · ESC/KDIGO)",
                mechanism_rationale_es="Diurético de asa eficaz incluso con TFGe <30–45 mL/min que favorece excreción renal de potasio y control de volumen/PA.",
                guideline_citation_es="ESC Hipertensión 2024 · KDIGO 2024 ERC",
                evidence_grade_es="ESC Clase I (en ERC/sobrecarga)",
                monitoring_labs_es=("Electrolitos (K+, Na+, Mg2+)", "Creatinina / TFGe y volemia"),
                monitoring_thresholds_es=(
                    "Vigilar hipokalemia, hipomagnesemia e hipotensión ortostática",
                    "Controlar creatinina si ↑>30% respecto al basal",
                ),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_doxazosin",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="doxazosin",
                title_es="Alternativa antihipertensiva sin elevación de K+: Doxazosina (ESC 2024)",
                mechanism_rationale_es="Bloqueador alfa-1 periférico de eliminación predominantemente hepática sin impacto sobre potasio sérico ni TFGe.",
                guideline_citation_es="ESC Hipertensión 2024 (Línea complementaria · libre de K+)",
                evidence_grade_es="ESC Clase IIa (complemento HTA)",
                monitoring_labs_es=("Presión arterial en bipedestación (hipotensión 1.ª dosis)"),
                monitoring_thresholds_es=(
                    "Administrar al acostarse para reducir hipotensión ortostática de primera dosis",
                    "Evitar en insuficiencia cardíaca con fracción de eyección reducida no controlada",
                ),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_hydralazine",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="hydralazine",
                title_es="Alternativa vasodilatadora sin impacto en K+: Hidralazina (ESC / AHA)",
                mechanism_rationale_es="Vasodilatador arterial directo sin efecto hiperkalemiante ni requerimiento de filtración glomerular conservada.",
                guideline_citation_es="ESC Hipertensión 2024 · AHA/ACC HTA resistente / ERC avanzada",
                evidence_grade_es="ESC Clase IIb (alternativa sin SRAA)",
                monitoring_labs_es=("Presión arterial y frecuencia cardíaca (taquicardia refleja)"),
                monitoring_thresholds_es=("Valorar asociación con betabloqueante si aparece taquicardia refleja",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_clonidine",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="clonidine",
                title_es="Alternativa simpaticolítica central sin efecto en K+: Clonidina (ESC 2024)",
                mechanism_rationale_es="Agonista alfa-2 central sin elevación de potasio ni deterioro glomerular; útil cuando bloqueadores SRAA/BCC están agotados.",
                guideline_citation_es="ESC Hipertensión 2024 (Línea complementaria)",
                evidence_grade_es="ESC Clase IIb (vigilar sedación y rebote)",
                monitoring_labs_es=("Presión arterial y sedación/bradicardia"),
                monitoring_thresholds_es=("Nunca suspender de forma brusca (riesgo de hipertensión de rebote)",),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Repetir K+ sérico y creatinina/TFGe en 7–14 días (o 48–72 h si K+ > 5,5 mEq/L)",
            "ECG inmediato si K+ ≥ 6,0 mEq/L o cambios electrocardiográficos (ondas T picudas, QRS ancho)",
            "Reducir/pausar SRAA de forma temporal si creatinina sube >30% o K+ > 5,5 mEq/L refractario",
        ),
    ),
    # ------------------------------------------------------------------
    # 2. Parkinson / Fatiga en EM (Amantadina en ERC / interacción tubular)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="amantadine_renal_rescue",
        guideline_id="parkinson_dementia_mds_nice",
        therapeutic_goal_code="amantadine_renal_rescue",
        goal_label_es="Control de fluctuaciones motoras en Parkinson o fatiga en EM sin acumulación tubular renal",
        trigger_inns=frozenset({"amantadine"}),
        trigger_edge_tokens=("amantadina", "renal", "tubular", "tiazid", "qt", "erc", "lra", "hemodiálisis", "anticolin"),
        trigger_profile_flags=("moderate_ckd", "severe_ckd", "aki_unstable", "hemodialysis"),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_switch_rasagiline",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="rasagiline",
                title_es="Alternativa en Parkinson sin acumulación renal: Rasagilina (IMAO-B · NICE NG71)",
                mechanism_rationale_es="Inhibidor selectivo MAO-B de eliminación hepática (CYP1A2), sin acumulación tubular renal ni prolongación QTc.",
                guideline_citation_es="NICE NG71 Parkinson · MDS-ES / EAN 2024 (verificar sin serotonina intensa)",
                evidence_grade_es="NICE / MDS Recomendación Fuerte (en Parkinson)",
                monitoring_labs_es=("Control motor (fluctuaciones OFF/discinesias) y PA ortostática"),
                monitoring_thresholds_es=(
                    "Confirmar ausencia de inhibidores fuertes CYP1A2 (ciprofloxacino) o exceso serotoninérgico",
                    "Evitar en insuficiencia hepática moderada-grave (Child-Pugh B/C)",
                ),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_safinamide",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="safinamide",
                title_es="Alternativa adyuvante en Parkinson (fluctuaciones): Safinamida (MDS-ES / EAN)",
                mechanism_rationale_es="Modulador dual MAO-B reversible y canales de sodio sin dependencia de aclaramiento renal para ajuste en ERC.",
                guideline_citation_es="MDS-ES / EAN 2024 Parkinson (2.ª línea en fluctuaciones motoras)",
                evidence_grade_es="MDS-ES Nivel I (adyuvante a levodopa)",
                monitoring_labs_es=("Discinesias, presión arterial y función hepática"),
                monitoring_thresholds_es=("Reducir a 50 mg/día en Child-Pugh B; contraindicada en Child-Pugh C",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_rotigotine",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="rotigotine",
                title_es="Alternativa transdérmica sin ajuste en ERC: Rotigotina parche (NICE NG71)",
                mechanism_rationale_es="Agonista dopaminérgico transdérmico de liberación continua 24 h sin acumulación en insuficiencia renal ni diálisis.",
                guideline_citation_es="NICE NG71 Parkinson · EMA EPAR Neupro §4.2 (0 ajuste renal)",
                evidence_grade_es="NICE / MDS Recomendación Fuerte",
                monitoring_labs_es=("Somnolencia diurna, control de impulsos y PA ortostática"),
                monitoring_thresholds_es=("Rotar zona cutánea diariamente y evitar retirada brusca",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_modafinil",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="modafinil",
                title_es="Si la indicación es fatiga en Esclerosis Múltiple: valorar Modafinilo (EAN / AAN)",
                mechanism_rationale_es="Promotor de vigilia de metabolismo predominantemente hepático (sin acumulación tubular por HCTZ); evaluar inducción moderada CYP3A4.",
                guideline_citation_es="Guías EAN / AAN Manejo de Fatiga en Esclerosis Múltiple",
                evidence_grade_es="Opción guiada por neurología (si indicación es fatiga EM)",
                monitoring_labs_es=("Presión arterial, pulso e interacciones CYP3A4"),
                monitoring_thresholds_es=("Verificar si induce sustratos sensibles CYP3A4 (inmunosupresores, anticonceptivos)",),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Ajustar dosis de amantadina por TFGe (TFGe 30–50: 100 mg/día; TFGe 15–29: 100 mg cada 48–72 h)",
            "Vigilar signos precoces de neurotoxicidad (delirio, alucinaciones visuales, mioclonías, livedo reticularis)",
            "Monitorizar K+, Mg2+ y QTc si coexiste diurético o descenso de TFGe >20%",
        ),
    ),
    # ------------------------------------------------------------------
    # 3. Dolor neuropático en ERC / polifarmacia (baja carga renal/ACB)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="neuropathic_pain_ckd_rescue",
        guideline_id="pain_oa_neuropathic_oarsi_neupsig_cdc",
        therapeutic_goal_code="neuropathic_pain_ckd_rescue",
        goal_label_es="Alivio de dolor neuropático evitando carga anticolinérgica, CYP2C19 y sobrecarga renal",
        trigger_inns=frozenset({"amitriptyline", "nortriptyline", "gabapentin", "pregabalin", "duloxetine", "venlafaxine"}),
        trigger_edge_tokens=("neurop", "cyp2c19", "anticolin", "qt", "renal"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_switch_lidocaine_patch",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="lidocaine",
                title_es="Opción tópica en dolor neuropático localizado (0 traspaso renal/CYP): Lidocaína parche 5 %",
                mechanism_rationale_es="Bloqueador local de canales Na+ con mínima absorción sistémica (F_sys ≈ 4%), cero carga renal, cero carga anticolinérgica y cero interacciones CYP.",
                guideline_citation_es="IASP NeuPSIG 2025 (2.ª línea en dolor neuropático periférico localizado / adultos mayores)",
                evidence_grade_es="NeuPSIG 2025 Recomendación Condicional (máxima seguridad sistémica)",
                monitoring_labs_es=("Integridad cutánea local (máximo 12 h puesto / 12 h descanso)"),
                monitoring_thresholds_es=("Aplicar únicamente sobre piel intacta; no superar 3 parches simultáneos",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_capsaicin",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="capsaicin",
                title_es="Opción tópica periférica sin carga sistémica: Capsaicina tópica (IASP NeuPSIG 2025)",
                mechanism_rationale_es="Agonista TRPV1 de acción estrictamente cutánea sin eliminación renal, sin riesgo QTc y sin interacciones medicamentosas sistémicas.",
                guideline_citation_es="IASP NeuPSIG 2025 (dolor neuropático periférico localizado)",
                evidence_grade_es="NeuPSIG 2025 Recomendación Condicional",
                monitoring_labs_es=("Tolerabilidad cutánea local"),
                monitoring_thresholds_es=("Evitar contacto con mucosas o piel lesionada",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_desvenlafaxine",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="desvenlafaxine",
                title_es="IRSN sin dependencia CYP2D6/CYP2C19: Desvenlafaxina (ajustada a TFGe)",
                mechanism_rationale_es="Metabolito activo directo de venlafaxina con glucuronidación UGT (evita variabilidad CYP2D6 y fenoconversión CYP2C19); pauta clara en ERC.",
                guideline_citation_es="CANMAT 2024 · FDA Pristiq SPL §2.4 (50 mg/día ERC moderada; c/48 h ERC grave)",
                evidence_grade_es="CANMAT Nivel 1 (evita CYP2D6/2C19)",
                monitoring_labs_es=("Presión arterial, sodio sérico (Na+) y TFGe"),
                monitoring_thresholds_es=(
                    "No superar 50 mg/día en ERC moderada (TFGe 30–50) ni 50 mg c/48 h en ERC grave",
                    "Controlar PA y Na+ en las primeras 2–4 semanas",
                ),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Si se emplea IRSN (venlafaxina/duloxetina) o gabapentinoide en ERC, ajustar dosis por TFGe y vigilar PA, Na+ y somnolencia",
            "Reevaluar eficacia analgésica a las 4–6 semanas antes de escalar dosis",
        ),
    ),
    # ------------------------------------------------------------------
    # 4. Gastroprotección con MMF / Redundancia ácida (IBP + H2)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="gastro_mmf_dual_acid_rescue",
        guideline_id="gi_gerd_ibd_mash_acg_ecco_easl",
        therapeutic_goal_code="gastro_mmf_dual_acid_rescue",
        goal_label_es="Protección gástrica compatible con Micofenolato y sin supresión ácida redundante",
        trigger_inns=frozenset(
            {
                "omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole",
                "dexlansoprazole", "vonoprazan", "fexuprazan", "tegoprazan", "mycophenolate",
            }
        ),
        trigger_edge_tokens=("micofenolato", "ph gástrico", "supresión ácida", "acid_suppression", "cyp2c19"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_deprescribe_redundant_ppi",
                rescue_kind="deprescribe",
                action_type="deprescribe",
                candidate_inn_en=None,
                title_es="Deprescribir IBP redundante (conservar Famotidina ajustada · Guía AGA/ACG)",
                mechanism_rationale_es="Elimina simultáneamente la duplicidad antisecretora (IBP+H2), la caída de AUC de Micofenolato mofetilo y la inhibición CYP2C19.",
                guideline_citation_es="Guía AGA 2022 / ACG Deprescripción IBP · AST Trasplante",
                evidence_grade_es="Recomendación Fuerte (evitar doble supresión ácida)",
                monitoring_labs_es=("Síntomas de rebote ácido durante 2–4 semanas"),
                monitoring_thresholds_es=("Si persiste indicación obligatoria (esofagitis C/D, Barrett, úlcera activa), confirmar EC-MPS (Myfortic®)",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_formulation_ec_mps",
                rescue_kind="formulation_switch",
                action_type="formulation_switch",
                candidate_inn_en=None,
                title_es="Confirmar o cambiar a Micofenolato sódico entérico (Myfortic® / EC-MPS)",
                mechanism_rationale_es="Cubierta entérica liberada en intestino delgado: absorción inmune a la elevación de pH gástrico (d_pH ≈ 0,05 frente a 0,80 en MMF).",
                guideline_citation_es="FDA Myfortic SPL §7 · AEMPS SmPC · Guías AST Trasplante",
                evidence_grade_es="Evidencia Directa PK/SmPC",
                monitoring_labs_es=("Confirmar sal exacta en dispensación (360 mg EC-MPS ≈ 500 mg MMF)"),
                monitoring_thresholds_es=("Mantener siempre la misma sal entérica sin intercambiar por MMF",),
                confirmed_formulation_code="mycophenolate_ec_mps",
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_sodium_alginate",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="sodium alginate",
                title_es="Barrera física antirreflujo sin alterar pH ni CYP: Alginato de sodio (ACG)",
                mechanism_rationale_es="Forma una balsa mecánica posprandial sin elevar sostenidamente el pH intragástrico, sin carga renal relevante y sin interacciones CYP.",
                guideline_citation_es="ACG GERD · Gastroenterología (rescate posprandial sin choque PK)",
                evidence_grade_es="ACG Opción de Barrera Segura",
                monitoring_labs_es=("Control sintomático de pirosis posprandial"),
                monitoring_thresholds_es=("Separar ≥2 h de cationes si la presentación local incorpora bicarbonato/calcio",),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Verificar si la presentación real es MMF (CellCept®) o EC-MPS (Myfortic®) antes de mantener cualquier IBP/P-CAB",
            "Reevaluar indicación estricta de IBP en consulta (Guía AGA/ACG)",
        ),
    ),
    # ------------------------------------------------------------------
    # 5. Diabetes T2 en ERC grave / LRA / Acidosis / Hipoglucemia
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="dm2_severe_ckd_dka_rescue",
        guideline_id="diabetes_t2_ada_2026",
        therapeutic_goal_code="dm2_severe_ckd_dka_rescue",
        goal_label_es="Control glucémico seguro en ERC grave, LRA o acidosis metabólica",
        trigger_inns=frozenset({"metformin", "glibenclamide", "glimepiride", "gliclazide", "sitagliptin", "empagliflozin", "dapagliflozin"}),
        trigger_edge_tokens=("acidosis", "lactato", "erc", "lra", "hemodiálisis", "hipoglucemia", "cetoacidosis"),
        trigger_profile_flags=("metabolic_acidosis", "hyperglycemia_dka", "hypoglycemia_risk"),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_switch_linagliptin",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="linagliptin",
                title_es="Alternativa oral sin ajuste renal ni acidosis: Linagliptina (ADA 2026 / KDIGO)",
                mechanism_rationale_es="Inhibidor DPP-4 de eliminación casi exclusivamente biliar (~95%), sin ajuste en ERC grave ni hemodiálisis y mínimo riesgo de hipoglucemia.",
                guideline_citation_es="ADA Standards of Care 2026 · KDIGO 2024 Diabetes en ERC",
                evidence_grade_es="ADA / KDIGO Nivel A (0 ajuste renal)",
                monitoring_labs_es=("Glucemia capilar y HbA1c"),
                monitoring_thresholds_es=("Nunca combinar simultáneamente con agonista GLP-1/GIP",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_semaglutide",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="semaglutide",
                title_es="Opción cardiorrenal de 1.ª línea sin ajuste en ERC: Semaglutida (ADA 2026 / KDIGO)",
                mechanism_rationale_es="Agonista GLP-1 con protección cardiovascular y renal comprobada (FLOW), sin acumulación en ERC avanzada y bajo riesgo de hipoglucemia.",
                guideline_citation_es="ADA Standards of Care 2026 · KDIGO 2024 ERC",
                evidence_grade_es="ADA Grado A · KDIGO 1B",
                monitoring_labs_es=("Tolerabilidad GI, hidratación y HbA1c"),
                monitoring_thresholds_es=("Suspender cualquier iDPP-4 concomitante; vigilar deshidratación en LRA",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_insulin_glargine",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="insulin glargine",
                title_es="Puente glucémico hospitalario / ERC avanzada: Insulina glargina supervisada (ADA 2026)",
                mechanism_rationale_es="Terapia basal titulable segura en LRA, acidosis metabólica o hemodiálisis donde los hipoglucemiantes orales están contraindicados.",
                guideline_citation_es="ADA Standards of Care 2026 (Manejo Hospitalario y ERC)",
                evidence_grade_es="ADA Grado A (entorno hospitalario/ERC grave)",
                monitoring_labs_es=("Glucemia capilar preprandial y nocturna"),
                monitoring_thresholds_es=("Reducir dosis empírica 25–50% en ERC grave/LRA por menor aclaramiento renal de insulina",),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Pausar metformina si TFGe < 30 mL/min, LRA activa, sepsis, hipoxia o lactato elevado",
            "En iSGLT2, pausar ≥3–4 días antes de cirugía programada (FDA/ADA) o de inmediato ante ayuno/NPO/acidosis y medir cetonemia + pH",
            "Monitorizar glucemia capilar, potasio (K+ ≥3,3–3,5 mEq/L antes de insulina IV) y añadir dextrosa si glucemia <200–250 mg/dL en CAD euglucémica",
        ),
    ),
    # ------------------------------------------------------------------
    # 6. Fibrilación Auricular en Diálisis / Válvula Mecánica / ERC grave
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="af_dialysis_valve_rescue",
        guideline_id="heart_failure_af_esc",
        therapeutic_goal_code="af_dialysis_valve_rescue",
        goal_label_es="Anticoagulación supervisada en ERC terminal / diálisis / alto riesgo CYP",
        trigger_inns=frozenset({"dabigatran", "rivaroxaban", "edoxaban", "apixaban", "warfarin", "acenocoumarol"}),
        trigger_edge_tokens=("anticoag", "hemodiálisis", "erc grave", "sangrado", "inr", "cyp3a4"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_switch_apixaban",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="apixaban",
                title_es="Anticoagulante oral con menor dependencia renal (~27%): Apixabán (ESC / KDIGO)",
                mechanism_rationale_es="Inhibidor directo Xa con la menor excreción renal entre DOAC (27%); preferido en ERC moderada-grave si no hay válvula mecánica ni CYP3A4 potente.",
                guideline_citation_es="ESC FA 2024 · KDIGO 2024 ERC · FDA Eliquis SPL",
                evidence_grade_es="ESC Clase I (FA no valvular)",
                monitoring_labs_es=("TFGe, hemoglobina y signos de sangrado"),
                monitoring_thresholds_es=("Confirmar criterios de dosis reducida (2,5 mg c/12 h si ≥2: edad ≥80, peso ≤60 kg, Cr ≥1,5 mg/dL)",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_warfarin",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="warfarin",
                title_es="Alternativa independiente de depuración renal (control INR): Warfarina (ESC / ACCP)",
                mechanism_rationale_es="Eliminación puramente hepática monitorizable con INR; estándar en válvula mecánica o cuando DOAC están contraindicados por TFGe/diálisis.",
                guideline_citation_es="ESC FA 2024 · Guías Valvulopatías / KDIGO",
                evidence_grade_es="ESC Clase I (válvula mecánica / ERC terminal individualizada)",
                monitoring_labs_es=("INR seriado (rango objetivo habitual 2,0–3,0) y hemoglobina"),
                monitoring_thresholds_es=("Control INR a los 3–5 días tras cualquier cambio de medicación concomitante",),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Controlar hemoglobina, TFGe/creatinina e INR (si AVK) ante cualquier cambio de fármaco o función renal",
            "En prótesis valvular mecánica los ACOD están contraindicados: mantener AVK/INR (o puente HBPM/HNF supervisado)",
            "Reevaluar balance trombótico vs hemorrágico con hematología/cardiología antes de suspender anticoagulación",
        ),
    ),
    # ------------------------------------------------------------------
    # 7. COVID-19 alto riesgo con inhibidor CYP3A4 (Paxlovid + Trasplante/Ancla)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="covid19_antiviral_cyp3a4_rescue",
        guideline_id="common_infections_who_aware_idsa",
        therapeutic_goal_code="covid19_antiviral_cyp3a4_rescue",
        goal_label_es="Tratamiento antiviral precoz de COVID-19 sin inhibición irreversible CYP3A4/P-gp",
        trigger_inns=frozenset({"nirmatrelvir/ritonavir"}),
        trigger_edge_tokens=("paxlovid", "nirmatrelvir", "ritonavir", "cyp3a4", "tacrolimus", "ciclosporina", "sirolimus", "everolimus", "fenoconv"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_switch_remdesivir_covid",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="remdesivir",
                title_es="Sustituir Nirmatrelvir/ritonavir (Paxlovid) por Remdesivir IV (3 días · IDSA / NIH / AST)",
                mechanism_rationale_es="Análogo de nucleósido IV sin inhibición potente de CYP3A4/P-gp; preserva íntegra la inmunosupresión con tacrolimus/ciclosporina o terapias ancla sensibles.",
                guideline_citation_es="IDSA / NIH COVID-19 Guidelines · AST Transplant · EMA EPAR Veklury",
                evidence_grade_es="IDSA / NIH 1.ª línea alternativa en contraindicación por DDI (3 días IV)",
                monitoring_labs_es=("Transaminasas (ALT/AST) y creatinina/TFGe basales y durante el curso de 3 días",),
                monitoring_thresholds_es=(
                    "Confirmar acceso a administración IV ambulatoria u hospitalaria durante 3 días consecutivos",
                    "Vigilar ALT/AST (revalorar si ALT >10× LSN) y bradicardia sintomática",
                ),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "No iniciar Nirmatrelvir/ritonavir sobre Tacrolimus/Ciclosporina sin protocolo estricto de trasplante (riesgo de toxicidad vital por CYP3A4)",
            "Si Remdesivir IV no está disponible localmente, valorar con infectología/trasplante alternativas aprobadas en el país",
        ),
    ),
    # ------------------------------------------------------------------
    # 8. VIH con Rilpivirina + IBP obligatorio (Rotación TAR pH-independiente + guardia VHB)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="hiv_rilpivirine_ppi_rescue",
        guideline_id="hiv_tb_who_consolidated",
        therapeutic_goal_code="hiv_rilpivirine_ppi_rescue",
        goal_label_es="Rotación de TAR independiente de pH gástrico preservando IBP y cobertura VHB",
        trigger_inns=frozenset({"rilpivirine"}),
        trigger_edge_tokens=("rilpivirina", "ph gástrico", "omeprazol", "pantoprazol", "esomeprazol", "ibp", "absorción"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_switch_dolutegravir_hiv",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="dolutegravir",
                title_es="Rotar Rilpivirina → Dolutegravir (mantiene backbone TDF/TAF + FTC/3TC para VHB · DHHS/EACS)",
                mechanism_rationale_es="Inhibidor de integrasa (INSTI) independiente de pH gástrico: compatible con IBP obligatorio en esofagitis C/D y conserva tenofovir + FTC/3TC activos frente a VHB (HBsAg+).",
                guideline_citation_es="DHHS / EACS / GESIDA / OMS HIV Guidelines",
                evidence_grade_es="DHHS / EACS 1.ª línea (verificar HBsAg antes de simplificar a DTG/3TC)",
                monitoring_labs_es=("Carga viral VIH a 4–8 semanas del cambio", "HBsAg / DNA VHB y función renal/hepática"),
                monitoring_thresholds_es=(
                    "CRÍTICO en coinfección VHB (HBsAg+): conservar tenofovir (TDF o TAF) + FTC/3TC; evitar biterapia DTG/3TC por riesgo de resistencia YMDD y rebrote hepático grave",
                    "Separar dolutegravir ≥2 h antes o ≥6 h después de cationes polivalentes (Ca2+, Mg2+, Fe2+, Al3+)",
                ),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_bictegravir_hiv",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="bictegravir",
                title_es="Rotar Rilpivirina → Bictegravir (esquema BIC/FTC/TAF independiente de pH · DHHS/EACS)",
                mechanism_rationale_es="Inhibidor de integrasa coformulado con FTC/TAF sin dependencia de pH gástrico y con doble cobertura activa frente a VIH y VHB.",
                guideline_citation_es="DHHS / EACS / GESIDA HIV Guidelines",
                evidence_grade_es="DHHS / EACS 1.ª línea (compatible con IBP y coinfección VHB)",
                monitoring_labs_es=("Carga viral VIH a 4–8 semanas", "Creatinina/TFGe y transaminasas"),
                monitoring_thresholds_es=(
                    "Verificar ausencia de inductores potentes CYP3A4/UGT1A1 (rifampicina, carbamazepina)",
                    "Separar de cationes polivalentes según ficha técnica",
                ),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_doravirine_hiv",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="doravirine",
                title_es="Rotar Rilpivirina → Doravirina (NNRTI independiente de pH gástrico · EACS/DHHS)",
                mechanism_rationale_es="Inhibidor no nucleósido de transcriptasa inversa cuya absorción NO depende del pH gástrico, permitiendo mantener IBP y backbone TDF/3TC.",
                guideline_citation_es="DHHS / EACS HIV Guidelines · EMA EPAR Pifeltro",
                evidence_grade_es="DHHS / EACS Alternativa recomendada (compatible con IBP)",
                monitoring_labs_es=("Carga viral VIH a 4–8 semanas y revisión de CYP3A4",),
                monitoring_thresholds_es=("Confirmar sensibilidad previa (sin mutaciones NNRTI mayores) y ausencia de inductores CYP3A4",),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Con esofagitis LA C/D o Barrett el IBP no debe suspenderse: coordinar con infectología cambio a TAR pH-independiente (BIC/FTC/TAF o DTG + TDF/TAF + FTC)",
            "Confirmar estado HBsAg antes de cualquier cambio de TAR (no retirar tenofovir si VHB activo)",
        ),
    ),
    # ------------------------------------------------------------------
    # 9. FA + ICP / Stent reciente: Desescalada Triple → Doble Terapia (ESC / AUGUSTUS)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="af_pci_triple_antithrombotic_deescalation",
        guideline_id="heart_failure_af_esc",
        therapeutic_goal_code="af_pci_triple_antithrombotic_deescalation",
        goal_label_es="Desescalada de triple a doble terapia antitrombótica (ACOD + P2Y12 · ESC 2024 / AUGUSTUS)",
        trigger_inns=frozenset({"aspirin"}),
        trigger_edge_tokens=("sangrado", "triple", "apixabán", "rivaroxabán", "dabigatrán", "edoxabán", "warfarina", "clopidogrel", "antiagreg", "anticoag"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_deprescribe_aspirin_augustus",
                rescue_kind="deprescribe",
                action_type="deprescribe",
                candidate_inn_en=None,
                title_es="Desescalar triple terapia → terapia doble (ACOD + Clopidogrel, retirar AAS tras fase inicial · ESC/AUGUSTUS)",
                mechanism_rationale_es="Retirar el ácido acetilsalicílico tras el período periprocedimiento/inicial (1–4 semanas según riesgo isquémico/hemorrágico) reduce significativamente el sangrado mayor manteniendo protección frente a trombosis de stent y ACV en FA.",
                guideline_citation_es="ESC FA 2024 / SCA 2023 · Ensayo AUGUSTUS (NEJM)",
                evidence_grade_es="ESC Clase I · Nivel A (desescalada programada)",
                monitoring_labs_es=("Hemoglobina, signos de sangrado digestivo y control cardiológico de ventana post-ICP",),
                monitoring_thresholds_es=(
                    "Confirmar con cardiología la fecha del stent/ICP (triple terapia habitual ≤1 semana, hasta 1 mes si muy alto riesgo isquémico) antes de retirar AAS",
                    "Mantener IBP sin inhibición CYP2C19 (pantoprazol) mientras persista combinación anticoagulante + antiagregante",
                ),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Vigilar signos de sangrado (melena, hematuria, caída de hemoglobina) y revisar criterios ABC de dosis de ACOD",
            "Confirmar ventana de desescalada a terapia doble (ACOD + Clopidogrel) con cardiología según ESC 2024 / AUGUSTUS",
        ),
    ),
    # ------------------------------------------------------------------
    # 10. Litio + Tiazida / LRA (Relevo antihipertensivo neutro + EXTRIP)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="lithium_thiazide_aki_rescue",
        guideline_id="bipolar_schizophrenia_canmat_apa",
        therapeutic_goal_code="lithium_thiazide_aki_rescue",
        goal_label_es="Evitar toxicidad por litio inducida por tiazidas/LRA y priorizar antihipertensivo neutro",
        trigger_inns=frozenset({"hydrochlorothiazide", "chlorthalidone", "indapamide", "lithium"}),
        trigger_edge_tokens=("litio", "litemia", "lithium"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_switch_amlodipine_lithium",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="amlodipine",
                title_es="Sustituir tiazida por Amlodipino (antihipertensivo sin retención tubular de litio)",
                mechanism_rationale_es="Los calcioantagonistas dihidropiridínicos controlan la PA sin aumentar la reabsorción proximal tubular de sodio/litio.",
                guideline_citation_es="ESC Hipertensión 2024 · CANMAT Bipolar · FDA Lithium SPL",
                evidence_grade_es="ESC Clase I (HTA) · Sin interacción PK sobre litio",
                monitoring_labs_es=("Litemia sérica, creatinina/TFGe y electrolitos en 5–7 días",),
                monitoring_thresholds_es=(
                    "En LRA o clínica neurológica (ataxia, confusión, mioclonías), pausar litio/tiazida y valorar hidratación IV",
                    "Referencia EXTRIP: la indicación de hemodiálisis prioriza la gravedad neurológica sobre la litemia aislada y vigila rebote post-HD a las 6–12 h",
                ),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Medir litemia sérica, creatinina/TFGe y sodio de inmediato ante temblor grueso, ataxia, vómitos o LRA",
            "Referencia EXTRIP: valorar terapia extracorpórea según clínica neurológica y función renal; controlar rebote post-diálisis",
        ),
    ),
        # ------------------------------------------------------------------
        # 11. Azatioprina / Mercaptopurina + Alopurinol (Inhibición XO · CPIC / ACR)
        # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="thiopurine_allopurinol_xo_rescue",
        guideline_id="ambulatory_thyroid_gout_geriatrics",
        therapeutic_goal_code="thiopurine_allopurinol_xo_rescue",
        goal_label_es="Evitar aplasia medular por inhibición de xantina oxidasa (Azatioprina/6-MP + Alopurinol)",
        trigger_inns=frozenset({"azathioprine", "mercaptopurine", "allopurinol"}),
        trigger_edge_tokens=("xantina oxidasa", "azatioprina", "alopurinol", "aplasia", "mielosupres"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_switch_aza_to_mmf_xo",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="mycophenolate",
                title_es="Valorar transición de Azatioprina a Micofenolato (sin inhibición por xantina oxidasa · ACR/EULAR)",
                mechanism_rationale_es="Micofenolato no depende de la xantina oxidasa para su inactivación y evita la acumulación letal de 6-mercaptopurina al coexistir con alopurinol (nunca reemplazar alopurinol por febuxostat, también contraindicado).",
                guideline_citation_es="ACR Gout 2020 · EULAR · FDA Imuran & Zyloprim SPL §7",
                evidence_grade_es="Guía ACR / EULAR (evita aplasia medular)",
                monitoring_labs_es=("Hemograma completo semanal al inicio", "Ácido úrico sérico"),
                monitoring_thresholds_es=(
                    "NUNCA sustituir alopurinol por febuxostat si se mantiene azatioprina/6-MP (contraindicación absoluta de clase)",
                    "Si azatioprina es imprescindible junto a alopurinol, reducir dosis de azatioprina al 25–33 % (reducción del 67–75 %) con hemograma semanal",
                ),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Si coexisten azatioprina/6-MP + alopurinol: reducir dosis de tiopurina al 25–33 % (bajar 67–75 %) y controlar hemograma completo semanal (NUNCA cambiar a febuxostat)",
        ),
    ),
    # ------------------------------------------------------------------
    # 12. Parkinson con Levodopa + Antipsicótico Típico (Haloperidol -> Quetiapina / Clozapina)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="parkinson_antipsychotic_d2_rescue",
        guideline_id="parkinson_dementia_mds_nice",
        therapeutic_goal_code="parkinson_antipsychotic_d2_rescue",
        goal_label_es="Evitar bloqueo D2 nigroestriatal en Parkinson (Haloperidol → Quetiapina / Clozapina · NICE NG71 / MDS-ES)",
        trigger_inns=frozenset({"haloperidol", "levodopa"}),
        trigger_edge_tokens=("levodopa", "parkinson", "haloperidol", "dopamin", "d2"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_switch_haloperidol_to_quetiapine",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="quetiapine",
                title_es="Sustituir Haloperidol por Quetiapina a dosis baja en Parkinson (NICE NG71 / MDS-ES)",
                mechanism_rationale_es="Quetiapina presenta baja afinidad D2 nigroestriatal y minimiza el empeoramiento motor/acinético frente a haloperidol (o valorar Clozapina con hemograma seriado / Pimavanserina).",
                guideline_citation_es="NICE NG71 Parkinson's Disease · MDS-ES Guidelines",
                evidence_grade_es="Guía NICE NG71 / MDS-ES (elección en psicosis/agitación en Parkinson)",
                monitoring_labs_es=("Evaluación motora parkinsoniana", "ECG QTc y ortostatismo"),
                monitoring_thresholds_es=(
                    "Evitar antipsicóticos típicos (haloperidol, metoclopramida) en Parkinson; si persiste psicosis refractaria valorar Clozapina con recuento de neutrófilos o Pimavanserina",
                ),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Evitar bloqueo D2 potente en Parkinson (haloperidol/metoclopramida); las guías NICE NG71 / MDS-ES describen quetiapina a baja dosis, clozapina (con hemograma) o pimavanserina",
        ),
    ),
    # ------------------------------------------------------------------
    # 12. v2.46.0: Descongestionantes simpaticomiméticos OTC (Fenilefrina / Pseudoefedrina) en HTA / CV / ATC
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="otc_decongestant_pressor_rescue",
        guideline_id="allergic_rhinitis_urticaria_aria",
        therapeutic_goal_code="otc_decongestant_pressor_rescue",
        goal_label_es="Alivio de congestión nasal sin simpaticomiméticos presores ni choque con antihipertensivos/ATC",
        trigger_inns=frozenset({"phenylephrine", "pseudoephedrine"}),
        trigger_edge_tokens=("fenilefrina", "pseudoefedrina", "descongestion", "simpaticomim", "antihipertensiv", "hipertens", "presor", "amitriptil", "amlodipin", "losart"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_deprescribe_otc_decongestant",
                rescue_kind="deprescribe",
                action_type="deprescribe",
                candidate_inn_en=None,
                title_es="Retirar descongestionante simpaticomimético oral presor y usar medidas locales no presoras (lavado nasal salino · si es antigripal combinado, conservar solo Paracetamol)",
                mechanism_rationale_es="Elimina de raíz el estímulo alfa-1 vasopresor responsable de la pérdida de control de PA y crisis hipertensiva con ATC/IMAO sin sacrificar tratamiento de base.",
                guideline_citation_es="ESC HTA 2024 · ARIA 2024 · FDA SPL (evitar simpaticomiméticos orales en HTA)",
                evidence_grade_es="Recomendación Fuerte (ESC / ARIA)",
                monitoring_labs_es=("Control domiciliario de presión arterial si hubo exposición reciente",),
                monitoring_thresholds_es=("Si provenía de un antigripal combinado (ej. Dolex Gripa / Tapsin), sustituir la caja por Paracetamol monofármaco + lavado nasal salino",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_beclometasone_nasal",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="beclometasone",
                title_es="Corticoide nasal sin efecto presor y seguro frente a inhibidores CYP3A4: Beclometasona (ARIA 2024)",
                mechanism_rationale_es="Control antiinflamatorio nasal local sin elevar la presión arterial y con mínima dependencia CYP3A4 (compatible incluso con eritromicina/claritromicina/ritonavir).",
                guideline_citation_es="ARIA 2024 (Rinitis Alérgica) · ESC HTA 2024",
                evidence_grade_es="ARIA 1.ª línea congestión (0 efecto presor / 0 CYP3A4)",
                monitoring_labs_es=("Reevaluar congestión nasal en 5–7 días"),
                monitoring_thresholds_es=("Aplicar en spray nasal dirigido hacia la pared lateral nasal",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_azelastine_nasal",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="azelastine",
                title_es="Antihistamínico intranasal tópico rápido sin efecto presor: Azelastina nasal (ARIA 2024)",
                mechanism_rationale_es="Acción tópica intranasal en 15–30 min sin efecto simpaticomimético presor ni choque con antihipertensivos.",
                guideline_citation_es="ARIA 2024 · FDA Astepro SPL",
                evidence_grade_es="ARIA 1.ª línea tópica (0 efecto presor)",
                monitoring_labs_es=("Vigilar somnolencia leve si coexisten depresores del SNC"),
                monitoring_thresholds_es=("Evitar alcohol o sedantes adicionales si aparece somnolencia",),
            ),
            RescueLadderStepSpec(
                step_id="rescue_switch_mometasone_nasal",
                rescue_kind="guideline_escalation",
                action_type="switch_drug",
                candidate_inn_en="mometasone",
                title_es="Corticoide intranasal sin efecto presor: Mometasona nasal (si no hay inhibidor potente CYP3A4)",
                mechanism_rationale_es="Descongestión nasal antiinflamatoria local sin elevar la PA (sujeto a verificación de ausencia de inhibidores potentes CYP3A4).",
                guideline_citation_es="ARIA 2024 · EMA EPAR",
                evidence_grade_es="ARIA 1.ª línea congestión nasal",
                monitoring_labs_es=("Reevaluar control nasal en 7–14 días"),
                monitoring_thresholds_es=("No combinar con ritonavir, claritromicina o eritromicina por riesgo CYP3A4",),
                avoid_when_inns_present=frozenset({"ritonavir", "nirmatrelvir/ritonavir", "cobicistat", "clarithromycin", "erythromycin", "itraconazole", "voriconazole", "ketoconazole"}),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Evitar descongestionantes simpaticomiméticos orales (fenilefrina/pseudoefedrina) en hipertensión o terapia con ATC/IMAO; priorizar suero fisiológico nasal o spray nasal no presor",
        ),
    ),
    # ------------------------------------------------------------------
    # 13. v2.46.0: Inhibidores PDE5 + Nitratos (SIEMPRE deprescribir PDE5i, NUNCA espejo entre PDE5i!)
    # ------------------------------------------------------------------
    GuidelineRescueLadder(
        ladder_id="pde5_nitrate_contraindicated_rescue",
        guideline_id="coronary_syndromes_antiplatelet_esc_2024",
        therapeutic_goal_code="pde5_nitrate_contraindicated_rescue",
        goal_label_es="Prevención de hipotensión refractaria letal por PDE5i + nitratos",
        trigger_inns=frozenset({"sildenafil", "tadalafil", "vardenafil"}),
        trigger_edge_tokens=("nitrato", "nitrat", "hipotensi", "pde5", "isosorb", "nitroglicer"),
        trigger_profile_flags=(),
        steps=(
            RescueLadderStepSpec(
                step_id="rescue_deprescribe_pde5_with_nitrate",
                rescue_kind="deprescribe",
                action_type="deprescribe",
                candidate_inn_en=None,
                title_es="Suspender / evitar inhibidor PDE5 mientras exista terapia con nitratos (contraindicación de clase · ESC/FDA)",
                mechanism_rationale_es="Todos los inhibidores PDE5 (sildenafilo, tadalafilo, vardenafilo) comparten contraindicación absoluta con nitratos por colapso hemodinámico vía GMPc; nunca rotar a otro PDE5i.",
                guideline_citation_es="ESC Síndromes Coronarios 2024 · FDA SPL §4",
                evidence_grade_es="Contraindicación Absoluta de Clase",
                monitoring_labs_es=("Presión arterial y evaluación urológica/cardiológica de alternativas no-PDE5"),
                monitoring_thresholds_es=("Respetar ventana mínima de lavado (≥24 h sildenafilo/vardenafilo; ≥48 h tadalafilo) respecto a nitratos",),
            ),
        ),
        monitoring_thresholds_fallback_es=(
            "Contraindicación absoluta de clase PDE5i + nitratos: nunca intercambiar entre sildenafilo/tadalafilo/vardenafilo ante nitratos activos",
        ),
    ),
)


def find_matching_rescue_ladders(
    *,
    involved_inns: list[str],
    problem_text_lower: str,
    profile_flags: set[str],
    organ_axis: str = "general",
) -> list[GuidelineRescueLadder]:
    """Match applicable curated GuidelineRescueLadders with strict domain coherence (P0-2 & v2.36.1 guards!)."""
    inv_set = {i.strip().lower() for i in involved_inns}
    matched: list[GuidelineRescueLadder] = []
    for ladder in GUIDELINE_RESCUE_LADDERS:
        if not (inv_set & ladder.trigger_inns):
            continue
        # Guard 1 (v2.36.1 P1-C): NEVER fire ESC/AUGUSTUS triple-therapy de-escalation without P2Y12 or af_recent_pci!
        if ladder.ladder_id == "af_pci_triple_antithrombotic_deescalation":
            has_p2y12_or_pci = (
                bool(inv_set & {"clopidogrel", "ticagrelor", "prasugrel"})
                or "has_p2y12" in profile_flags
                or "af_recent_pci" in profile_flags
                or "clopidogrel" in problem_text_lower
                or "ticagrelor" in problem_text_lower
                or "prasugrel" in problem_text_lower
            )
            if not has_p2y12_or_pci:
                continue
        # Guard 2 (v2.36.1 P2-A): NEVER leak MMF/Myfortic rescue thresholds onto PPI problems when mycophenolate is absent!
        if ladder.ladder_id == "gastro_mmf_dual_acid_rescue":
            if (
                "mycophenolate" not in inv_set
                and "has_mycophenolate" not in profile_flags
                and "micofenolato" not in problem_text_lower
                and "acid_suppression" not in problem_text_lower
            ):
                continue
        token_hit = any(tok in problem_text_lower for tok in ladder.trigger_edge_tokens)
        flag_hit = bool(ladder.trigger_profile_flags and (profile_flags & set(ladder.trigger_profile_flags)))
        # Domain-coherence guard (P0-2): never fire a hyperkalemia ladder on a hepatic/bleeding/CNS problem!
        if ladder.ladder_id == "htn_hyperkalemia_rescue" and not token_hit:
            if organ_axis in ("hepatic", "gi_bleeding", "cns_acb", "nutritional_route", "pk_cyp_metabolism"):
                continue
        if ladder.ladder_id == "dm2_severe_ckd_dka_rescue" and not token_hit:
            if organ_axis in ("hepatic", "gi_bleeding", "cns_acb", "cardiac_qtc"):
                continue
        if token_hit or flag_hit:
            matched.append(ladder)
    return matched


def lookup_generic_guideline_escalation_inns(
    *,
    source_inn_en: str,
    active_disease_codes: list[str],
    disease_to_gids: dict[str, tuple[str, ...]],
    max_candidates: int = 8,
) -> list[tuple[str, str, str]]:
    """Strict therapeutic-pillar fallback across non-cross-cutting guidelines (v2.33.0).

    - NEVER scans cross-cutting/multi-disease guidelines (`pgx_cpic_fda_aemps`, `hiv_tb_who_consolidated`, etc.)
    - NEVER sweeps unrelated `active_disease_codes` from other drugs in the regimen
    - REQUIRES `shares_therapeutic_pillar(source_inn_en, candidate)` AND excludes `avoid_caution`/`never_suggest_auto`!
    """
    src_low = (source_inn_en or "").strip().lower()
    gids_to_scan: list[str] = []
    for role in DRUG_GUIDELINE_ROLES_MULTI.get(src_low, ()):
        gid = getattr(role, "guideline_id", "")
        if gid and gid not in _CROSS_CUTTING_NON_SUBSTITUTION_GIDS and gid not in gids_to_scan:
            gids_to_scan.append(gid)

    out: list[tuple[str, str, str]] = []
    seen: set[str] = {src_low}
    preferred_order = ("first_line", "second_line", "third_line_special", "rescue_symptomatic")
    for gid in gids_to_scan[:3]:
        enr = GUIDELINE_ENRICHMENT.get(gid)
        if not enr:
            continue
        g_obj = GUIDELINE_BY_ID.get(gid)
        g_short = f"{g_obj.organization} ({g_obj.evidence_year})" if g_obj else gid
        for target_lc in preferred_order:
            for tl in enr.treatment_lines:
                if tl.line_code != target_lc:
                    continue
                for member in tl.member_inns:
                    m_low = member.strip().lower()
                    if m_low in seen or m_low not in DRUG_BY_INN_EN:
                        continue
                    seen.add(m_low)
                    # Hard ontological invariant I2 (v2.37.0): strict OR-substitution equivalence
                    # (retires coarse AND-pillar `shares_therapeutic_pillar` so furosemide -/-> bisoprolol!)
                    from app.engine.admissibility_gate import is_valid_or_substitute

                    ok_or, _tau_or, _ = is_valid_or_substitute(src_low, m_low)
                    if not ok_or:
                        continue
                    t_cand = infer_mechanistic_tensor(m_low)
                    if t_cand.substitute_policy == "never_suggest_auto":
                        continue
                    out.append((m_low, gid, f"{tl.line_label_es} — {g_short}"))
                    if len(out) >= max_candidates:
                        return out
    return out


ALL_RESCUE_LADDER_INNS: frozenset[str] = frozenset(
    {
        inn
        for ladder in GUIDELINE_RESCUE_LADDERS
        for inn in ladder.trigger_inns
    }
    | {
        step.candidate_inn_en
        for ladder in GUIDELINE_RESCUE_LADDERS
        for step in ladder.steps
        if step.candidate_inn_en
    }
)
