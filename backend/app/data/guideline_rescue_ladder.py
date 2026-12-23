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
                "spironolactone", "eplerenone", "finerenone", "sacubitril/valsartan", "carvedilol",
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
            "Monitorizar glucemia capilar estrecha al ajustar esquema en ERC grave",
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
            "Reevaluar balance trombótico vs hemorrágico con hematología/cardiología antes de suspender anticoagulación",
        ),
    ),
)


def find_matching_rescue_ladders(
    *,
    involved_inns: list[str],
    problem_text_lower: str,
    profile_flags: set[str],
) -> list[GuidelineRescueLadder]:
    """Match applicable curated GuidelineRescueLadders for a dead-end problem."""
    inv_set = {i.strip().lower() for i in involved_inns}
    matched: list[GuidelineRescueLadder] = []
    for ladder in GUIDELINE_RESCUE_LADDERS:
        if not (inv_set & ladder.trigger_inns):
            continue
        token_hit = any(tok in problem_text_lower for tok in ladder.trigger_edge_tokens)
        flag_hit = bool(ladder.trigger_profile_flags and (profile_flags & set(ladder.trigger_profile_flags)))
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
                    # Hard ontological invariant I2: candidate MUST share an atomic therapeutic pillar with source!
                    if not shares_therapeutic_pillar(src_low, m_low):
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
