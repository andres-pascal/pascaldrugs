"""Explicit Clinical Condition, Hard Contraindication & Dynamic Anchor Layer (Ola 1 · v2.34.0 · No-SaMD · 0% PHI).

Architectural Role (Paso 0 of the 4-Layer Architecture):
- Subdivides the 26 coarse `INDICATION_CATALOG` buckets into 20 high-impact, clinically distinct
  `ClinicalConditionSpec` scenarios (80/20 Pareto core for severe polypharmacy deadlocks) without
  duplicating Pascal Clínico's 1,213-disease diagnostic cube.
- Enforces `HardDiseaseContraindication` rules BEFORE and DURING both Level-1 (Guideline Lines) and
  Level-2 (Mechanistic Family × Local Availability) optimization (e.g. mechanical valve forbids DOACs;
  cirrhosis/ascites forbids arterial vasodilators & Na+-rich SZC; ESBL septic shock locks carbapenem
  and forbids cefepime/pip-tazo per MERINO; LA Grade C/D esophagitis forbids PPI downgrade/deprescribing;
  HBV coinfection forbids losing TDF/TAF/entecavir coverage).
- Replaces static ATC-prefix anchor locking (`J05` / `J01DH`) with dynamic disease-and-stage-aware
  `resolve_dynamic_anchor_tier()` (e.g. `nirmatrelvir/ritonavir` acute `to_start` is modifiable toward
  Remdesivir IV; `meropenem` in ESBL septic shock is a protected anchor).

GOVERNANCE:
- 100% Clean-Room, bibliographic & non-prescriptive phrasing (Gate 2 No-SaMD compliant).
- 100% 0% PHI: closed categorical enum codes only; inferred context is strictly labeled as
  regimen-inferred therapeutic context, NEVER as a patient diagnosis.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from app.schemas import AnchorProtectionTier, ClinicalConditionCode, NormalizedDrug, PatientProfileInput

AbandonmentPolicy = Literal["never_abandon", "require_bridge", "deprescribable_after_review"]


@dataclass(frozen=True)
class HardDiseaseContraindication:
    """Disease-specific hard safety barrier applied uniformly in Level-1 & Level-2 optimization."""

    rule_id: str
    condition_id: ClinicalConditionCode
    blocked_inns: frozenset[str] = frozenset()
    blocked_actions: frozenset[str] = frozenset()
    applies_when_source_inns: frozenset[str] = frozenset()  # Empty => applies to any drug in this condition
    reason_es: str = ""
    source_citation_es: str = ""


@dataclass(frozen=True)
class ClinicalConditionSpec:
    """Structured clinical scenario governing hard constraints, dynamic anchoring & guideline routing."""

    condition_id: ClinicalConditionCode
    label_es: str
    short_chip_es: str
    parent_indication_code: str  # Must exist in INDICATION_CATALOG for retrocompatibility
    icd11_prefixes: tuple[str, ...] = ()
    pascal_dx_keywords: tuple[str, ...] = ()
    guideline_ids: tuple[str, ...] = ()
    abandonment_policy: AbandonmentPolicy = "require_bridge"
    mandatory_co_coverage_inns: frozenset[str] = frozenset()
    anchor_role_overrides: dict[str, AnchorProtectionTier] | None = None
    hard_contraindications: tuple[HardDiseaseContraindication, ...] = ()
    bibliographic_note_es: str = ""


@dataclass(frozen=True)
class IndicationDrugBinding:
    """Ephemeral in-RAM binding linking a regimen drug to its active clinical condition context (0% PHI)."""

    drug_inn_en: str
    condition_id: ClinicalConditionCode
    certainty: Literal["declared_clinician", "inherited_pascal_clinico", "inferred_from_regimen"]


# ---------------------------------------------------------------------------
# 20 High-Impact P0 Clinical Conditions (80/20 Pareto Core)
# ---------------------------------------------------------------------------

_DOAC_INNS: frozenset[str] = frozenset({"apixaban", "rivaroxaban", "dabigatran", "edoxaban"})
_VKA_INNS: frozenset[str] = frozenset({"warfarin", "acenocoumarol"})
_PPI_PCAB_INNS: frozenset[str] = frozenset(
    {
        "omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole",
        "dexlansoprazole", "vonoprazan", "fexuprazan", "tegoprazan",
    }
)
_NSBB_PORTAL_INNS: frozenset[str] = frozenset({"carvedilol", "propranolol", "nadolol"})
_CARDIOSELECTIVE_BB_INNS: frozenset[str] = frozenset(
    {"bisoprolol", "metoprolol", "atenolol", "nebivolol", "celiprolol", "esmolol"}
)
_CIRRHOSIS_VASODILATOR_FORBIDDEN: frozenset[str] = frozenset(
    {
        "hydralazine", "doxazosin", "prazosin", "terazosin", "minoxidil", "clonidine", "moxonidine",
        "sodium zirconium cyclosilicate", "sodium alginate",
    }
)
_ESBL_NON_CARBAPENEM_FORBIDDEN: frozenset[str] = frozenset(
    {
        "cefepime", "ceftazidime", "ceftriaxone", "cefotaxime", "piperacillin/tazobactam",
        "amoxicillin", "ampicillin",
    }
)
_HBV_ACTIVE_NUC_INNS: frozenset[str] = frozenset(
    {"tenofovir disoproxil", "tenofovir alafenamide", "entecavir"}
)
_SGLT2I_INNS: frozenset[str] = frozenset({"empagliflozin", "dapagliflozin", "canagliflozin"})
from app.data.hospital_safety_catalog import SYSTEMIC_NSAIDS as _SYSTEMIC_NSAID_BLOCK_INNS

CLINICAL_CONDITION_SPECS: dict[ClinicalConditionCode, ClinicalConditionSpec] = {
    "mechanical_heart_valve": ClinicalConditionSpec(
        condition_id="mechanical_heart_valve",
        label_es="Prótesis valvular cardíaca mecánica / Estenosis mitral reumática / SAF alto riesgo",
        short_chip_es="Válvula mecánica / SAF",
        parent_indication_code="anticoagulation",
        icd11_prefixes=("BB7", "BB8", "QB50", "4A45"),
        pascal_dx_keywords=("valvula mecanica", "prótesis valvular", "protesis valvular", "mechanical valve", "estenosis mitral", "antifosfolip"),
        guideline_ids=("heart_failure_af_esc", "vte_anticoagulation_ash_chest"),
        abandonment_policy="never_abandon",
        anchor_role_overrides={"warfarin": "protected_anchor", "acenocoumarol": "protected_anchor"},
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="mech_valve_no_doac",
                condition_id="mechanical_heart_valve",
                blocked_inns=_DOAC_INNS,
                applies_when_source_inns=frozenset(),
                reason_es="En prótesis valvular mecánica o SAF de alto riesgo, las guías ESC/AHA contraindican de forma incondicional los anticoagulantes orales directos (ACOD) por mayor riesgo trombótico y hemorrágico; se mantiene AVK (warfarina/acenocumarol) o puente hospitalario supervisado con HBPM/HNF.",
                source_citation_es="ESC/EACTS Valvulopatías · AHA/ACC · RE-ALIGN / PROACT Xa",
            ),
            HardDiseaseContraindication(
                rule_id="mech_valve_no_vka_abrupt_stop",
                condition_id="mechanical_heart_valve",
                blocked_inns=frozenset(),
                blocked_actions=frozenset({"deprescribe", "pause_temporary"}),
                applies_when_source_inns=_VKA_INNS,
                reason_es="En prótesis valvular mecánica, suspender o pausar AVK sin puente hospitalario con HBPM/HNF conlleva altísimo riesgo de trombosis valvular.",
                source_citation_es="ESC/EACTS Valvulopatías · AHA/ACC",
            ),
        ),
        bibliographic_note_es="Referencia ESC/AHA: en prótesis valvular mecánica los ACOD están contraindicados; la anticoagulación oral se apoya en AVK con control estrecho de INR (o puente supervisado con HBPM/HNF si se requiere interrupción).",
    ),
    "af_nonvalvular": ClinicalConditionSpec(
        condition_id="af_nonvalvular",
        label_es="Fibrilación auricular no valvular",
        short_chip_es="FA no valvular",
        parent_indication_code="anticoagulation",
        icd11_prefixes=("BC81.3",),
        pascal_dx_keywords=("fibrilacion auricular", "fibrilación auricular", "atrial fibrillation", "fa no valvular"),
        guideline_ids=("heart_failure_af_esc",),
        abandonment_policy="require_bridge",
        bibliographic_note_es="Referencia ESC FA 2024: ACOD como 1.ª línea en FA no valvular; en Apixabán verificar criterios ABC de dosis reducida (2,5 mg c/12 h si ≥2: edad ≥80 años, peso ≤60 kg, creatinina ≥1,5 mg/dL).",
    ),
    "af_recent_pci": ClinicalConditionSpec(
        condition_id="af_recent_pci",
        label_es="Fibrilación auricular + ICP / Stent coronario (terapia antitrombótica combinada)",
        short_chip_es="FA + Stent / ICP",
        parent_indication_code="antiplatelet_cv",
        icd11_prefixes=("BA41", "BA51", "BC81.3"),
        pascal_dx_keywords=("stent", "icp", "angioplastia", "sindrome coronario", "síndrome coronario", "triple terapia", "augustus"),
        guideline_ids=("heart_failure_af_esc", "coronary_syndromes_antiplatelet_esc_2024"),
        abandonment_policy="require_bridge",
        bibliographic_note_es="Referencia ESC 2024 / AUGUSTUS: tras un período inicial acotado de triple terapia (habitualmente 1–4 semanas según riesgo isquémico/hemorrágico), las guías describen desescalar a terapia doble (ACOD + inhibidor P2Y12 como clopidogrel, retirando AAS) con gastroprotección IBP no inhibidor CYP2C19 (pantoprazol).",
    ),
    "hfref_four_pillars": ClinicalConditionSpec(
        condition_id="hfref_four_pillars",
        label_es="Insuficiencia cardíaca con fracción de eyección reducida (IC-FEr)",
        short_chip_es="IC-FEr (4 pilares)",
        parent_indication_code="hypertension_hf",
        icd11_prefixes=("BD10", "BD11"),
        pascal_dx_keywords=("insuficiencia cardiaca", "insuficiencia cardíaca", "heart failure", "ic-fer", "hfref"),
        guideline_ids=("heart_failure_af_esc",),
        abandonment_policy="require_bridge",
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="hfref_mra_no_vasodilator_mono",
                condition_id="hfref_four_pillars",
                blocked_inns=frozenset({"hydralazine", "doxazosin", "prazosin", "terazosin", "clonidine", "moxonidine", "minoxidil"}),
                applies_when_source_inns=frozenset({"spironolactone", "eplerenone", "finerenone", "sacubitril/valsartan", "enalapril", "lisinopril", "ramipril", "losartan", "valsartan", "candesartan"}),
                reason_es="En IC-FEr, los antagonistas mineralocorticoides y bloqueadores SRAA son pilares modificadores de mortalidad: las guías ESC no los sustituyen por monoterapia con hidralazina, doxazosina ni clonidina (doxazosina incluso se asocia a mayor descompensación de IC en ALLHAT).",
                source_citation_es="ESC Insuficiencia Cardíaca 2023 · AHA/ACC HF · ALLHAT",
            ),
            HardDiseaseContraindication(
                rule_id="hfref_mra_no_finerenone",
                condition_id="hfref_four_pillars",
                blocked_inns=frozenset({"finerenone"}),
                applies_when_source_inns=frozenset({"spironolactone", "eplerenone"}),
                reason_es="En IC-FEr, finerenona (ARM no esteroideo con evidencia en ERC diabética/IC-FEp) no sustituye 1:1 a los ARM esteroideos pilares de mortalidad (espironolactona/eplerenona).",
                source_citation_es="ESC Insuficiencia Cardíaca 2023 · KDIGO 2024 · FINEARTS-HF",
            ),
            HardDiseaseContraindication(
                rule_id="hfref_no_non_dhp_ccb",
                condition_id="hfref_four_pillars",
                blocked_inns=frozenset({"verapamil", "diltiazem"}),
                applies_when_source_inns=frozenset(),
                reason_es="En insuficiencia cardíaca con fracción de eyección reducida (IC-FEr), los calcioantagonistas no dihidropiridínicos (verapamilo, diltiazem) son inotrópicos negativos con contraindicación Clase III (daño) por riesgo de descompensación aguda y bloqueo AV.",
                source_citation_es="ESC Insuficiencia Cardíaca 2023 · AHA/ACC HF 2022 · FDA SPL",
            ),
            HardDiseaseContraindication(
                rule_id="hfref_forbid_class_iii_harm",
                condition_id="hfref_four_pillars",
                blocked_inns=frozenset({"pioglitazone", "saxagliptin", "flecainide", "propafenone", "dronedarone", "cilostazol", "doxazosin", "prazosin", "terazosin", "moxonidine", "sodium alginate"}) | _SYSTEMIC_NSAID_BLOCK_INNS,
                applies_when_source_inns=frozenset(),
                reason_es="En IC-FEr, las guías ESC/AHA clasifican como Clase III (daño) tiazolidinedionas, saxagliptina, antiarrítmicos Clase IC/dronedarona, cilostazol, α1-bloqueadores/moxonidina, sobrecargas de sodio (alginato sódico) y AINEs sistémicos por retención hidrosalina, arritmia o mayor mortalidad.",
                source_citation_es="ESC Insuficiencia Cardíaca 2023 · AHA/ACC HF 2022 · ALLHAT",
            ),
        ),
        bibliographic_note_es="Referencia ESC IC 2023: los 4 pilares (ARNI/IECA + betabloqueador con evidencia + ARM + iSGLT2) son complementarios (AND), no intercambiables entre sí; ante hiperkalemia leve-moderada se valoran quelantes de K+ (patiromer/SZC) o ajuste coordinado antes de abandonar pilares.",
    ),
    "hta_resistant_ckd": ClinicalConditionSpec(
        condition_id="hta_resistant_ckd",
        label_es="Hipertensión arterial esencial o resistente / Nefroprotección ERC",
        short_chip_es="HTA / ERC SRAA",
        parent_indication_code="hypertension_hf",
        icd11_prefixes=("BA00", "BA01", "GB61"),
        pascal_dx_keywords=("hipertension arterial", "hipertensión arterial", "hta resistente", "hypertension", "erc"),
        guideline_ids=("hypertension_esc_2024", "ckd_kdigo_2024"),
        abandonment_policy="require_bridge",
        bibliographic_note_es="Referencia ESC 2024 / KDIGO 2024: bloqueo SRAA + BCC o tiazida; ante hiperkalemia con bloqueo SRAA en ERC sin ascitis, las guías contemplan quelantes de K+ (patiromer/SZC) o líneas antihipertensivas sin K+ (BCC, diurético de asa, doxazosina/clonidina).",
    ),
    "cirrhosis_ascites": ClinicalConditionSpec(
        condition_id="cirrhosis_ascites",
        label_es="Cirrosis hepática descompensada / Ascitis / PBE",
        short_chip_es="Cirrosis / Ascitis",
        parent_indication_code="hypertension_hf",
        icd11_prefixes=("DB93", "DB94", "ME04"),
        pascal_dx_keywords=("cirrosis", "ascitis", "pbe", "peritonitis bacteriana", "child-pugh", "child c", "hepatopatia descompensada", "cirrhosis", "ascites"),
        guideline_ids=("gi_gerd_ibd_mash_acg_ecco_easl",),
        abandonment_policy="require_bridge",
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="cirrhosis_ascites_no_vasodilator_or_szc",
                condition_id="cirrhosis_ascites",
                blocked_inns=_CIRRHOSIS_VASODILATOR_FORBIDDEN | _SYSTEMIC_NSAID_BLOCK_INNS,
                applies_when_source_inns=frozenset(),
                reason_es="En cirrosis descompensada con ascitis, las guías EASL/AASLD contraindican de forma incondicional vasodilatadores arteriales periféricos (hidralazina, doxazosina, clonidina), AINEs sistémicos (riesgo de síndrome hepatorrenal y HDA) y ciclosilicato de zirconio sódico (SZC, sobrecarga de sodio).",
                source_citation_es="EASL Decompensated Cirrhosis · AASLD Ascites 2021 · Baveno VII",
            ),
        ),
        bibliographic_note_es="Referencia EASL/AASLD: el manejo diurético de la ascitis se basa en espironolactona ± furosemida; ante LRA, hiperkalemia, hiponatremia grave o choque séptico/PBE las guías describen pausa temporal diurética + albúmina IV/manejo etiológico (nunca sustitución por vasodilatadores ni sobrecarga de Na+).",
    ),
    "portal_htn_variceal_prophylaxis": ClinicalConditionSpec(
        condition_id="portal_htn_variceal_prophylaxis",
        label_es="Hipertensión portal / Profilaxis de sangrado variceal (BBNS)",
        short_chip_es="HTA portal / Várices",
        parent_indication_code="hypertension_hf",
        icd11_prefixes=("DB98.7", "DA26.0"),
        pascal_dx_keywords=("hipertension portal", "hipertensión portal", "varices", "várices", "baveno", "portal hypertension"),
        guideline_ids=("gi_gerd_ibd_mash_acg_ecco_easl",),
        abandonment_policy="require_bridge",
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="portal_htn_no_beta1_or_szc",
                condition_id="portal_htn_variceal_prophylaxis",
                blocked_inns=_CARDIOSELECTIVE_BB_INNS | _CIRRHOSIS_VASODILATOR_FORBIDDEN,
                applies_when_source_inns=frozenset(),
                reason_es="En hipertensión portal (Baveno VII), los betabloqueadores β1-selectivos (bisoprolol/metoprolol/atenolol/nebivolol) carecen de bloqueo β2 esplácnico para reducir la presión portal (si coexiste cardiopatía, carvedilol/propranolol/nadolol son el estándar) y los vasodilatadores arteriales/SZC precipitan hipotensión y retención hidrosalina.",
                source_citation_es="Consenso Baveno VII · EASL Cirrosis Descompensada",
            ),
        ),
        bibliographic_note_es="Referencia Baveno VII: carvedilol/propranolol/nadolol previenen descompensación variceal; suspender o reducir temporalmente ante PAS <90 mmHg, Na+ <130 mEq/L, LRA o PBE activa.",
    ),
    "esophagitis_la_cd_barrett_ugib": ClinicalConditionSpec(
        condition_id="esophagitis_la_cd_barrett_ugib",
        label_es="Esofagitis erosiva grave (Los Ángeles C/D) / Esófago de Barrett / Úlcera o HDA reciente",
        short_chip_es="Esofagitis C/D · Barrett · HDA",
        parent_indication_code="gerd_ulcer",
        icd11_prefixes=("DA24", "DA23", "DA60", "DA63"),
        pascal_dx_keywords=("esofagitis", "grado c", "grado d", "los angeles", "barrett", "hemorragia digestiva", "ulcera peptica", "úlcera péptica", "hda"),
        guideline_ids=("gi_gerd_ibd_mash_acg_ecco_easl",),
        abandonment_policy="never_abandon",
        # Keep pantoprazole/rabeprazole/lansoprazole/P-CABs as protected_anchor while letting
        # strong CYP2C19 inhibitors (omeprazole/esomeprazole) be substituted intra-PPI to pantoprazole/rabeprazole!
        # Hard contraindications still strictly block H2RAs, antacids, deprescribing, and pausing on ALL PPIs/P-CABs.
        anchor_role_overrides={
            inn: ("caution_specialist" if inn in ("omeprazole", "esomeprazole") else "protected_anchor")
            for inn in _PPI_PCAB_INNS
        },
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="esophagitis_cd_no_antacid_or_deprescribe",
                condition_id="esophagitis_la_cd_barrett_ugib",
                blocked_inns=frozenset({"almagate", "sucralfate", "sodium alginate", "famotidine", "calcium carbonate"}),
                blocked_actions=frozenset({"deprescribe", "pause_temporary"}),
                applies_when_source_inns=_PPI_PCAB_INNS,
                reason_es="En esofagitis erosiva Los Ángeles C/D, esófago de Barrett o úlcera/HDA reciente, las guías ACG/AGA establecen que la supresión ácida potente con IBP (o P-CAB) es obligatoria y NO debe degradarse a antiácidos/almagato, antagonistas H2 ni deprescripción.",
                source_citation_es="ACG GERD Guidelines · AGA Deprescribing PPIs 2022",
            ),
        ),
        bibliographic_note_es="Referencia ACG/AGA: en esofagitis LA C/D, Barrett o HDA reciente el IBP es terapia obligatoria; ante interacción de pH gástrico (p. ej. con rilpivirina o MMF), las guías priorizan ajustar el fármaco concomitante (rotar ARV a inhibidor de integrasa o usar EC-MPS) antes que retirar el IBP.",
    ),
    "gerd_mild_functional": ClinicalConditionSpec(
        condition_id="gerd_mild_functional",
        label_es="ERGE no erosiva leve / Dispepsia / Gastroprotección reevaluable",
        short_chip_es="ERGE leve / Gastroprotección",
        parent_indication_code="gastroprotection",
        icd11_prefixes=("DA22", "DD90"),
        pascal_dx_keywords=("dispepsia", "reflujo leve", "gastroproteccion", "gastroprotección"),
        guideline_ids=("gi_gerd_ibd_mash_acg_ecco_easl",),
        abandonment_policy="deprescribable_after_review",
        bibliographic_note_es="Referencia AGA 2022: cuando no existe esofagitis C/D, Barrett ni alto riesgo de sangrado digestivo, es razonable valorar desescalada o deprescripción del IBP si interfiere con terapias esenciales.",
    ),
    "septic_shock_esbl": ClinicalConditionSpec(
        condition_id="septic_shock_esbl",
        label_es="Sepsis / Shock séptico / Bacteriemia por enterobacterias BLEE",
        short_chip_es="Shock séptico / BLEE",
        parent_indication_code="infection_acute",
        icd11_prefixes=("1G40", "1G41", "MG40"),
        pascal_dx_keywords=("blee", "esbl", "shock septico", "shock séptico", "septic shock", "sepsis grave", "bacteriemia"),
        guideline_ids=("common_infections_who_aware_idsa",),
        abandonment_policy="never_abandon",
        anchor_role_overrides={"meropenem": "protected_anchor", "imipenem": "protected_anchor", "ertapenem": "protected_anchor"},
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="esbl_shock_forbid_non_carbapenem_candidates",
                condition_id="septic_shock_esbl",
                blocked_inns=_ESBL_NON_CARBAPENEM_FORBIDDEN,
                applies_when_source_inns=frozenset(),
                reason_es="En bacteriemia o shock séptico por enterobacterias productoras de BLEE, las guías IDSA AMR 2024 y el ensayo MERINO establecen que cefepima, ceftriaxona, ceftazidima y piperacilina/tazobactam no son alternativas adecuadas (mayor mortalidad frente a carbapenémicos), sin importar qué betalactámico se esté reemplazando.",
                source_citation_es="IDSA 2024 AMR Guidance · Ensayo MERINO (JAMA)",
            ),
            HardDiseaseContraindication(
                rule_id="esbl_shock_no_carbapenem_stop",
                condition_id="septic_shock_esbl",
                blocked_actions=frozenset({"deprescribe", "pause_temporary"}),
                applies_when_source_inns=frozenset({"meropenem", "ertapenem", "imipenem"}),
                reason_es="En bacteriemia o shock séptico por enterobacterias productoras de BLEE, las guías IDSA AMR 2024 y el ensayo MERINO establecen que los carbapenémicos (meropenem) son terapia vital de elección y no deben suspenderse ni pausarse sin cobertura dirigida equivalente.",
                source_citation_es="IDSA 2024 AMR Guidance · Ensayo MERINO (JAMA)",
            ),
        ),
        bibliographic_note_es="Referencia IDSA AMR 2024 / MERINO: en infección invasiva por BLEE el carbapenémico se conserva como ancla vital; ante cruce Meropenem + Ácido valproico, se prioriza relevo/puente antiepiléptico (levetiracetam o lacosamida IV) recordando que la depleción de valproato persiste 7–14 días tras suspender el carbapenémico.",
    ),
    "hiv_art_chronic": ClinicalConditionSpec(
        condition_id="hiv_art_chronic",
        label_es="Infección por VIH en tratamiento antirretroviral (TAR)",
        short_chip_es="VIH (TAR)",
        parent_indication_code="infection_acute",
        icd11_prefixes=("1C60", "1C61", "1C62"),
        pascal_dx_keywords=("vih", "hiv", "tar", "antirretroviral", "rilpivirina", "bictegravir", "dolutegravir"),
        guideline_ids=("hiv_tb_who_consolidated",),
        abandonment_policy="never_abandon",
        bibliographic_note_es="Referencia DHHS/EACS/OMS: ante interacción obligatoria con IBP (p. ej. rilpivirina + esofagitis C/D), las guías contemplan rotar hacia un régimen basado en inhibidor de integrasa independiente de pH (BIC/FTC/TAF o DTG + TDF/TAF + FTC/3TC), verificando siempre el estado de VHB (HBsAg) antes de simplificar a biterapia DTG/3TC.",
    ),
    "hbv_chronic_coinfection": ClinicalConditionSpec(
        condition_id="hbv_chronic_coinfection",
        label_es="Hepatitis B crónica / Coinfección VIH-VHB (HBsAg+)",
        short_chip_es="VHB / HBsAg+",
        parent_indication_code="infection_acute",
        icd11_prefixes=("1E51.0", "1E50.1"),
        pascal_dx_keywords=("vhb", "hbv", "hbsag", "hepatitis b", "coinfeccion vhb", "coinfección vhb"),
        guideline_ids=("viral_hepatitis_hbv_hcv_who_easl", "hiv_tb_who_consolidated"),
        abandonment_policy="never_abandon",
        mandatory_co_coverage_inns=_HBV_ACTIVE_NUC_INNS,
        anchor_role_overrides={inn: "protected_anchor" for inn in _HBV_ACTIVE_NUC_INNS},
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="hbv_forbid_loss_of_tenofovir",
                condition_id="hbv_chronic_coinfection",
                blocked_actions=frozenset({"deprescribe", "pause_temporary"}),
                applies_when_source_inns=_HBV_ACTIVE_NUC_INNS,
                reason_es="En coinfección VHB (HBsAg+), retirar tenofovir (TDF/TAF) o simplificar a biterapia DTG/3TC (lamivudina sola como agente anti-VHB) conlleva alto riesgo de mutación de resistencia YMDD y reactivación/brote hepático grave por VHB.",
                source_citation_es="WHO HBV 2024 · EASL HBV · DHHS/EACS HIV-HBV Guidelines",
            ),
        ),
        bibliographic_note_es="Referencia DHHS/EACS/OMS: en pacientes HBsAg+, cualquier rotación de TAR debe conservar dos agentes activos frente a VHB (TDF o TAF + FTC/3TC); evitar biterapias sin tenofovir (como DTG/3TC).",
    ),
    "covid19_high_risk_outpatient": ClinicalConditionSpec(
        condition_id="covid19_high_risk_outpatient",
        label_es="COVID-19 leve-moderado en paciente de alto riesgo (tratamiento antiviral precoz)",
        short_chip_es="COVID-19 alto riesgo",
        parent_indication_code="infection_acute",
        icd11_prefixes=("RA01",),
        pascal_dx_keywords=("covid", "sars-cov-2", "paxlovid", "nirmatrelvir"),
        guideline_ids=("common_infections_who_aware_idsa",),
        abandonment_policy="require_bridge",
        anchor_role_overrides={"nirmatrelvir/ritonavir": "modifiable", "ritonavir": "modifiable"},
        bibliographic_note_es="Referencia IDSA/NIH/OMS COVID-19: cuando nirmatrelvir/ritonavir (Paxlovid) presenta contraindicación por inhibición irreversible de CYP3A4 (p. ej. tacrolimus/ciclosporina en trasplante), las guías referencian Remdesivir IV (3 días, sin interacción CYP3A4) o, si no está disponible localmente, Molnupiravir.",
    ),
    "solid_organ_transplant_cni": ClinicalConditionSpec(
        condition_id="solid_organ_transplant_cni",
        label_es="Trasplante de órgano sólido (Inhibidor de calcineurina / mTOR)",
        short_chip_es="Trasplante (CNI/mTOR)",
        parent_indication_code="oncology_transplant",
        icd11_prefixes=("QB63",),
        pascal_dx_keywords=("trasplante", "transplant", "injerto", "tacrolimus", "ciclosporina", "sirolimus", "everolimus"),
        guideline_ids=("autoimmune_rheum_ms_eular_ectrims",),
        abandonment_policy="never_abandon",
        anchor_role_overrides={
            "tacrolimus": "protected_anchor",
            "cyclosporine": "protected_anchor",
            "sirolimus": "protected_anchor",
            "everolimus": "protected_anchor",
        },
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="transplant_cni_no_strong_cyp3a4",
                condition_id="solid_organ_transplant_cni",
                blocked_inns=frozenset({"nirmatrelvir/ritonavir", "ritonavir", "cobicistat", "clarithromycin", "itraconazole", "ketoconazole", "voriconazole"}),
                reason_es="En trasplante con inhibidores de calcineurina/mTOR, inhibidores potentes de CYP3A4/P-gp (ritonavir/Paxlovid, claritromicina, azoles potentes) disparan los niveles plasmáticos de tacrolimus/ciclosporina con riesgo de nefrotoxicidad, neurotoxicidad y toxicidad vital.",
                source_citation_es="AST Transplant Guidance · FDA Paxlovid Boxed/DDI Warning · AEMPS",
            ),
        ),
        bibliographic_note_es="Referencia AST Trasplante: priorizar siempre cambiar el fármaco acompañante (p. ej. Paxlovid → Remdesivir IV 3 días; claritromicina → azitromicina/betalactámico) antes de tocar el inmunosupresor ancla.",
    ),
    "solid_organ_transplant_mmf": ClinicalConditionSpec(
        condition_id="solid_organ_transplant_mmf",
        label_es="Trasplante / Nefritis lúpica con Micofenolato (MMF / EC-MPS)",
        short_chip_es="Trasplante / LES (MMF)",
        parent_indication_code="oncology_transplant",
        icd11_prefixes=("QB63", "4A40"),
        pascal_dx_keywords=("micofenolato", "mycophenolate", "myfortic", "cellcept", "nefritis lupica"),
        guideline_ids=("autoimmune_rheum_ms_eular_ectrims",),
        abandonment_policy="never_abandon",
        anchor_role_overrides={"mycophenolate": "protected_anchor"},
        bibliographic_note_es="Referencia AST / FDA Myfortic SPL: todos los IBP y P-CAB reducen 30–50 % el AUC de micofenolato mofetilo (MMF), pero NO afectan al micofenolato sódico entérico (Myfortic® / EC-MPS).",
    ),
    "oncology_fluoropyrimidine": ClinicalConditionSpec(
        condition_id="oncology_fluoropyrimidine",
        label_es="Oncología activa con fluoropirimidinas (Capecitabina / 5-FU)",
        short_chip_es="Oncología (5-FU/Capecitabina)",
        parent_indication_code="oncology_transplant",
        icd11_prefixes=("2B9", "2C6", "2B7"),
        pascal_dx_keywords=("cancer", "cáncer", "carcinoma", "capecitabina", "fluorouracilo", "folfox", "capox", "dpyd"),
        guideline_ids=("oral_oncology_targeted_esmo_asco_fda", "pgx_cpic_fda_aemps"),
        abandonment_policy="never_abandon",
        anchor_role_overrides={"capecitabine": "protected_anchor", "fluorouracil": "protected_anchor", "oxaliplatin": "protected_anchor"},
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="fluoropyrimidine_forbid_brivudine",
                condition_id="oncology_fluoropyrimidine",
                blocked_inns=frozenset({"brivudine"}),
                applies_when_source_inns=frozenset(),
                reason_es="Brivudina inhibe irreversiblemente la enzima DPD y causa toxicidad quimioterápica letal con capecitabina o 5-fluorouracilo (contraindicación absoluta con lavado mínimo ≥4 semanas).",
                source_citation_es="EMA PRAC / AEMPS Nota de Seguridad · SmPC §4.3",
            ),
        ),
        bibliographic_note_es="Referencia CPIC Nivel A / EMA / AEMPS (DPYD): en metabolizador intermedio DPYD (actividad 1,0–1,5) las guías describen reducir la dosis inicial de fluoropirimidina ~50 % con titulación guiada por toxicidad; en metabolizador pobre (actividad 0–0,5) se evita fluoropirimidina. Con warfarina (Boxed Warning), el efecto coagulante persiste hasta 4 semanas tras finalizar capecitabina.",
    ),
    "bipolar_lithium": ClinicalConditionSpec(
        condition_id="bipolar_lithium",
        label_es="Trastorno bipolar / Estabilización con Litio",
        short_chip_es="Litio (Bipolar)",
        parent_indication_code="psychosis_mood",
        icd11_prefixes=("6A60", "6A61"),
        pascal_dx_keywords=("bipolar", "litio", "lithium", "litemia"),
        guideline_ids=("bipolar_schizophrenia_canmat_apa",),
        abandonment_policy="require_bridge",
        anchor_role_overrides={"lithium": "caution_specialist"},
        bibliographic_note_es="Referencia CANMAT / EXTRIP: tiazidas (reabsorción proximal de Na+/Li+) y AINEs/IECA/ARA-II precipitan intoxicación por litio; en LRA o signos neurológicos (ataxia, confusión, mioclonías), la decisión de terapia extracorpórea según EXTRIP prioriza la gravedad neurológica sobre la litemia aislada y contempla rebote post-hemodiálisis.",
    ),
    "autoimmune_dmard_mtx": ClinicalConditionSpec(
        condition_id="autoimmune_dmard_mtx",
        label_es="Enfermedad autoinmune / Reumatología con Metotrexato semanal",
        short_chip_es="Autoinmune (MTX semanal)",
        parent_indication_code="autoimmune_rheum",
        icd11_prefixes=("FA20", "EA90"),
        pascal_dx_keywords=("artritis reumatoide", "psoriasis", "metotrexato", "methotrexate"),
        guideline_ids=("autoimmune_rheum_ms_eular_ectrims",),
        abandonment_policy="require_bridge",
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="mtx_forbid_cotrimoxazole",
                condition_id="autoimmune_dmard_mtx",
                blocked_inns=frozenset({"trimethoprim", "sulfamethoxazole"}),
                reason_es="Cotrimoxazol (trimetoprima/sulfametoxazol) produce bloqueo secuencial de folatos y desplazamiento/inhibición tubular de metotrexato con riesgo de pancitopenia fatal.",
                source_citation_es="ACR / EULAR / FDA Methotrexate Boxed Warning",
            ),
        ),
        bibliographic_note_es="Referencia ACR/Toxicología clínica: ante toxicidad medular o mucositis grave por metotrexato (incluyendo exposición con cotrimoxazol o LRA), el rescate inmediato con ácido folínico (Leucovorina IV) NO debe demorarse esperando litemia/niveles séricos de MTX, ya que en dosis bajas semanales un nivel <0,05 µmol/L no descarta toxicidad por poliglutamatos intracelulares.",
    ),
    "obstetric_vte_pregnancy": ClinicalConditionSpec(
        condition_id="obstetric_vte_pregnancy",
        label_es="Embarazo / Puerperio / Lactancia (Anticoagulación o HTA gestacional)",
        short_chip_es="Obstetricia / Lactancia",
        parent_indication_code="anticoagulation",
        icd11_prefixes=("JA2", "JA4", "JA6"),
        pascal_dx_keywords=("embarazo", "gestacional", "preeclampsia", "puerperio", "lactancia", "epidural", "neuroaxial"),
        guideline_ids=("vte_anticoagulation_ash_chest", "hypertension_esc_2024"),
        abandonment_policy="require_bridge",
        hard_contraindications=(
            HardDiseaseContraindication(
                rule_id="obstetric_lactation_avoid_doac",
                condition_id="obstetric_vte_pregnancy",
                blocked_inns=_DOAC_INNS,
                applies_when_source_inns=frozenset(),
                reason_es="Durante embarazo y lactancia materna, las guías ASH/ACOG/ESC contraindican de forma incondicional los ACOD por paso placentario/lácteo insuficiente en seguridad; se prefieren HBPM (enoxaparina) o warfarina (en lactancia).",
                source_citation_es="ASH VTE Pregnancy · ESC Pregnancy 2018/2024 · LactMed / e-lactancia",
            ),
        ),
        bibliographic_note_es="Referencia ASRA/SOAP/SEDAR (anestesia neuroaxial): HBPM en dosis terapéutica requiere intervalo ≥24 h antes de punción/catéter epidural (o puente a HNF IV suspendida 4–6 h con TTPa normal); en lactancia, labetalol, nifedipino, enoxaparina y warfarina son compatibles (evitar ACOD).",
    ),
    "dka_euglycemic_sglt2i": ClinicalConditionSpec(
        condition_id="dka_euglycemic_sglt2i",
        label_es="Diabetes en ayuno/perioperatorio o riesgo de CAD euglucémica (iSGLT2)",
        short_chip_es="Ayuno / Riesgo euCAD (iSGLT2)",
        parent_indication_code="diabetes",
        icd11_prefixes=("5A22", "5A11"),
        pascal_dx_keywords=("cetoacidosis", "euglucemica", "euglucémica", "perioperatorio", "cirugia", "cirugía", "npo", "dka"),
        guideline_ids=("diabetes_t2_ada_2026",),
        abandonment_policy="require_bridge",
        bibliographic_note_es="Referencia FDA / ADA 2026: pausar iSGLT2 ≥3 días antes de cirugía programada (empagliflozina, dapagliflozina, canagliflozina) o ≥4 días (ertugliflozina), y suspender inmediatamente en ayuno agudo, sepsis o acidosis; en CAD/euCAD sostener insulina basal/infusión asegurando K+ ≥3,3–3,5 mEq/L antes de insulina IV y añadiendo dextrosa si glucemia <200–250 mg/dL.",
    ),
}


def get_condition_spec(condition_id: str) -> ClinicalConditionSpec | None:
    return CLINICAL_CONDITION_SPECS.get(condition_id)  # type: ignore[arg-type]


def map_conditions_to_parent_indications(condition_ids: list[str]) -> list[str]:
    """Map canonical ClinicalConditionCodes back to retrocompatible INDICATION_CATALOG keys."""
    out: list[str] = []
    for cid in condition_ids:
        spec = CLINICAL_CONDITION_SPECS.get(cid)  # type: ignore[arg-type]
        if spec and spec.parent_indication_code not in out:
            out.append(spec.parent_indication_code)
    return out


def infer_contextual_conditions(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    declared_condition_ids: list[str] | None = None,
) -> tuple[list[ClinicalConditionCode], set[ClinicalConditionCode], list[IndicationDrugBinding]]:
    """Build active ClinicalConditionCodes + ephemeral IndicationDrugBindings from declared + regimen cues.

    Strictly 0% PHI & No-SaMD: inferred items carry `certainty="inferred_from_regimen"` (never a diagnosis).
    """
    resolved: list[ClinicalConditionCode] = []
    declared_set: set[ClinicalConditionCode] = set()
    bindings: list[IndicationDrugBinding] = []

    def _add(cid: ClinicalConditionCode, *, is_declared: bool = False) -> None:
        if cid not in resolved:
            resolved.append(cid)
        if is_declared:
            declared_set.add(cid)

    # 1. Explicit declared conditions (from Pascal Clínico bridge or clinician UI)
    for raw_cid in declared_condition_ids or []:
        clean = (raw_cid or "").strip().lower()
        if clean in CLINICAL_CONDITION_SPECS:
            _add(clean, is_declared=True)  # type: ignore[arg-type]

    # 2. Per-drug declared `condition_id` on NormalizedDrug (if provided)
    for d in drugs:
        dcid = getattr(d, "condition_id", None)
        if dcid and dcid in CLINICAL_CONDITION_SPECS:
            _add(dcid, is_declared=True)  # type: ignore[arg-type]
            bindings.append(
                IndicationDrugBinding(
                    drug_inn_en=d.inn_en,
                    condition_id=dcid,  # type: ignore[arg-type]
                    certainty="declared_clinician",
                )
            )

    inns = {d.inn_en for d in drugs if d.resolved and not d.is_paused_by_md}
    met_flags = set(profile.metabolic_flags or [])
    nutr_flags = set(profile.nutritional_flags or [])
    has_child_bc = profile.hepatic_child_pugh in ("child_b", "child_c")
    has_any_child = profile.hepatic_child_pugh in ("child_a", "child_b", "child_c")

    # 3. High-precision structural inferences (only when clinically unmistakable from regimen + 4-axes!)
    # 3a. Decompensated cirrhosis / ascites & portal hypertension
    if has_child_bc and bool(inns & {"spironolactone", "furosemide", "torasemide", "lactulose", "rifaximin", "carvedilol", "propranolol", "nadolol"}):
        _add("cirrhosis_ascites")
        for inn in sorted(inns & {"spironolactone", "furosemide", "torasemide"}):
            bindings.append(IndicationDrugBinding(inn, "cirrhosis_ascites", "inferred_from_regimen"))
    if (has_any_child or profile.hepatic_status == "impaired") and bool(inns & _NSBB_PORTAL_INNS):
        _add("portal_htn_variceal_prophylaxis")
        for inn in sorted(inns & _NSBB_PORTAL_INNS):
            bindings.append(IndicationDrugBinding(inn, "portal_htn_variceal_prophylaxis", "inferred_from_regimen"))

    # 3b. HFrEF 4-pillar pattern (when NOT Child B/C cirrhosis): >=2 HFrEF core pillars including ARNI or MRA+BB+SGLT2i
    if not has_child_bc:
        has_hf_pillars = (
            "sacubitril/valsartan" in inns
            or (
                bool(inns & {"spironolactone", "eplerenone"})
                and bool(inns & {"carvedilol", "bisoprolol", "metoprolol", "nebivolol"})
                and bool(inns & (_SGLT2I_INNS | {"enalapril", "lisinopril", "ramipril", "losartan", "valsartan", "candesartan", "furosemide"}))
            )
        )
        if has_hf_pillars and "hta_resistant_ckd" not in declared_set:
            _add("hfref_four_pillars")
            for inn in sorted(inns & {"sacubitril/valsartan", "spironolactone", "eplerenone", "carvedilol", "bisoprolol", "empagliflozin", "dapagliflozin"}):
                bindings.append(IndicationDrugBinding(inn, "hfref_four_pillars", "inferred_from_regimen"))

    # 3c. AF + recent PCI (triple antithrombotic: OAC + aspirin + P2Y12)
    if bool(inns & (_DOAC_INNS | _VKA_INNS)) and "aspirin" in inns and bool(inns & {"clopidogrel", "prasugrel", "ticagrelor"}):
        _add("af_recent_pci")
        for inn in sorted(inns & (_DOAC_INNS | _VKA_INNS | {"aspirin", "clopidogrel", "prasugrel", "ticagrelor"})):
            bindings.append(IndicationDrugBinding(inn, "af_recent_pci", "inferred_from_regimen"))
    elif bool(inns & _DOAC_INNS) and "mechanical_heart_valve" not in resolved:
        _add("af_nonvalvular")

    # 3d. COVID-19 acute high-risk antiviral
    if "nirmatrelvir/ritonavir" in inns:
        _add("covid19_high_risk_outpatient")
        bindings.append(IndicationDrugBinding("nirmatrelvir/ritonavir", "covid19_high_risk_outpatient", "inferred_from_regimen"))

    # 3e. Solid organ transplant CNI / MMF
    if bool(inns & {"tacrolimus", "cyclosporine", "sirolimus", "everolimus"}):
        _add("solid_organ_transplant_cni")
        for inn in sorted(inns & {"tacrolimus", "cyclosporine", "sirolimus", "everolimus"}):
            bindings.append(IndicationDrugBinding(inn, "solid_organ_transplant_cni", "inferred_from_regimen"))
    if "mycophenolate" in inns:
        _add("solid_organ_transplant_mmf")
        bindings.append(IndicationDrugBinding("mycophenolate", "solid_organ_transplant_mmf", "inferred_from_regimen"))

    # 3f. Septic shock / ICU ESBL carbapenem
    if bool(inns & {"meropenem", "imipenem", "ertapenem"}) and (
        profile.care_setting == "icu" or bool(inns & {"norepinephrine", "vasopressin", "epinephrine"})
    ):
        _add("septic_shock_esbl")
        for inn in sorted(inns & {"meropenem", "imipenem", "ertapenem"}):
            bindings.append(IndicationDrugBinding(inn, "septic_shock_esbl", "inferred_from_regimen"))

    # 3g. HIV ART chronic
    if bool(inns & {"rilpivirine", "dolutegravir", "bictegravir", "efavirenz", "doravirine", "darunavir", "atazanavir", "emtricitabine", "lamivudine"}):
        _add("hiv_art_chronic")

    # 3h. Oncology fluoropyrimidine
    if bool(inns & {"capecitabine", "fluorouracil"}):
        _add("oncology_fluoropyrimidine")
        for inn in sorted(inns & {"capecitabine", "fluorouracil"}):
            bindings.append(IndicationDrugBinding(inn, "oncology_fluoropyrimidine", "inferred_from_regimen"))

    # 3i. Bipolar lithium
    if "lithium" in inns:
        _add("bipolar_lithium")
        bindings.append(IndicationDrugBinding("lithium", "bipolar_lithium", "inferred_from_regimen"))

    # 3j. Autoimmune MTX
    if "methotrexate" in inns:
        _add("autoimmune_dmard_mtx")
        bindings.append(IndicationDrugBinding("methotrexate", "autoimmune_dmard_mtx", "inferred_from_regimen"))

    # 3k. Obstetric / lactation anticoagulation, HTN (including RAAS blockers in pregnancy!) or DOACs
    _RAAS_PREG_TRIGGERS = {
        "enalapril", "lisinopril", "ramipril", "captopril", "perindopril",
        "losartan", "valsartan", "candesartan", "irbesartan", "telmisartan", "olmesartan",
        "sacubitril/valsartan",
    }
    if (profile.pregnant or profile.lactating) and (
        bool(inns & ({"enoxaparin", "heparin", "dalteparin", "warfarin", "labetalol", "methyldopa", "nifedipine"} | _DOAC_INNS | (_RAAS_PREG_TRIGGERS if profile.pregnant else set())))
    ):
        _add("obstetric_vte_pregnancy")

    # 3k-bis. Baseline prolonged QTc flag -> long_qt_congenital_or_tdp
    if "baseline_qtc_prolonged" in met_flags:
        _add("long_qt_congenital_or_tdp")

    # 3l. SGLT2i in NPO / acidosis / DKA
    if bool(inns & _SGLT2I_INNS) and (
        bool(met_flags & {"metabolic_acidosis", "hyperglycemia_dka"}) or "npo_fasting" in nutr_flags
    ):
        _add("dka_euglycemic_sglt2i")

    # 3m. High-specificity P1 anchors from declarative JSON pack (Ola 4 · v2.36.0)
    if "tamoxifen" in inns:
        _add("breast_cancer_tamoxifen_cyp2d6")
        bindings.append(IndicationDrugBinding("tamoxifen", "breast_cancer_tamoxifen_cyp2d6", "inferred_from_regimen"))
    if "clozapine" in inns:
        _add("psychosis_clozapine_anchor")
        bindings.append(IndicationDrugBinding("clozapine", "psychosis_clozapine_anchor", "inferred_from_regimen"))
    if "levodopa" in inns:
        _add("parkinson_motor_fluctuations")
        bindings.append(IndicationDrugBinding("levodopa", "parkinson_motor_fluctuations", "inferred_from_regimen"))
    if "rifampin" in inns and bool(inns & {"isoniazid", "pyrazinamide", "ethambutol"}):
        _add("tuberculosis_active_rize")
        for inn in sorted(inns & {"rifampin", "isoniazid", "pyrazinamide", "ethambutol"}):
            bindings.append(IndicationDrugBinding(inn, "tuberculosis_active_rize", "inferred_from_regimen"))
    if bool(inns & {"voriconazole", "posaconazole", "isavuconazole"}):
        _add("fungal_invasive_mold_azole")
    if "levothyroxine" in inns:
        _add("thyroid_hypo_replacement")
    if "denosumab" in inns:
        _add("severe_osteoporosis_antiresorptive")
    if profile.renal_status == "severe_ckd" or profile.renal_context in ("hemodialysis", "peritoneal_dialysis"):
        _add("chronic_kidney_disease_g4_g5")

    return resolved, declared_set, bindings


def check_hard_disease_contraindication(
    *,
    candidate_inn: str | None,
    action_type: str,
    active_condition_ids: list[ClinicalConditionCode],
    source_inn: str | None = None,
    remaining_regimen_inns: set[str] | frozenset[str] | None = None,
) -> tuple[bool, str | None]:
    """Evaluate HardDiseaseContraindications uniformly across Level-1 & Level-2 optimization.

    When `remaining_regimen_inns` is supplied for a `pause_temporary`/`deprescribe` action on a
    `no_unbridged_pause` rule (e.g., resolving anticoagulant duplication `heparin + enoxaparin`),
    pausing one redundant member is allowed ONLY if another active member of the same protected
    anchor set remains in `remaining_regimen_inns` (preserving uninterrupted therapeutic coverage).
    """
    cand_low = (candidate_inn or "").strip().lower()
    src_low = (source_inn or "").strip().lower()
    rem_low = {i.strip().lower() for i in remaining_regimen_inns if i} if remaining_regimen_inns is not None else None
    for cid in active_condition_ids:
        spec = CLINICAL_CONDITION_SPECS.get(cid)
        if not spec:
            continue
        for rule in spec.hard_contraindications:
            if rule.applies_when_source_inns and src_low not in rule.applies_when_source_inns:
                continue
            if cand_low and cand_low in rule.blocked_inns:
                return True, f"{rule.reason_es} ({rule.source_citation_es})"
            if action_type in rule.blocked_actions:
                if (
                    rem_low is not None
                    and "no_unbridged_pause" in rule.rule_id
                    and rule.applies_when_source_inns
                    and bool((rem_low - {src_low}) & rule.applies_when_source_inns)
                ):
                    continue
                return True, f"{rule.reason_es} ({rule.source_citation_es})"
    return False, None


def resolve_dynamic_anchor_tier(
    drug: NormalizedDrug,
    profile: PatientProfileInput | None,
    active_condition_ids: list[ClinicalConditionCode],
) -> tuple[AnchorProtectionTier, str] | None:
    """Return dynamic condition/stage-aware AnchorProtectionTier override (or None to defer to static baseline).

    Fixes static ATC blindness:
    - `nirmatrelvir/ritonavir` acute/to_start -> `modifiable` (NOT locked by `J05`!)
    - `meropenem` in `septic_shock_esbl` / ICU shock -> `protected_anchor` (NOT swapped to cefepime!)
    - `rilpivirine` when `esophagitis_la_cd_barrett_ugib` is active -> `caution_specialist` (allows switch to DTG/BIC!)
    - `carvedilol`/`propranolol` in Child-Pugh C -> `caution_specialist` (allows hepatology pause/hold instead of deadlocking!)
    """
    inn = drug.inn_en
    cond_set = set(active_condition_ids)

    # 1. Acute COVID-19 Paxlovid (never lock a 5-day unstarted antiviral above transplant/chronic anchors!)
    if inn == "nirmatrelvir/ritonavir" and (
        drug.treatment_stage in ("to_start", "starting_weeks") or "covid19_high_risk_outpatient" in cond_set
    ):
        return (
            "modifiable",
            "Antiviral agudo de corta duración (5 días) por iniciar: modificable hacia Remdesivir IV (3 días) o alternativa sin inhibición CYP3A4 para preservar terapias ancla crónicas.",
        )

    # 2. Septic shock / ESBL carbapenem anchor
    if inn in ("meropenem", "imipenem", "ertapenem") and "septic_shock_esbl" in cond_set:
        return (
            "protected_anchor",
            "Carbapenémico ancla vital en sepsis / shock séptico BLEE (IDSA AMR 2024 / ensayo MERINO): no sustituir por cefepima ni piperacilina/tazobactam; priorizar relevo del fármaco acompañante (p. ej. ácido valproico → levetiracetam/lacosamida).",
        )

    # 3. Rilpivirine when PPI is mandatory (LA Grade C/D esophagitis / Barrett / UGIB)
    if inn == "rilpivirine" and "esophagitis_la_cd_barrett_ugib" in cond_set:
        return (
            "caution_specialist",
            "En esofagitis erosiva C/D o Barrett el IBP es obligatorio: valorar con infectología rotación de Rilpivirina hacia un esquema TAR independiente de pH gástrico (BIC/FTC/TAF o DTG + TDF/TAF + FTC/3TC preservando cobertura VHB si HBsAg+).",
        )

    # 4. Carvedilol / NSBB in Child-Pugh C (decompensated cirrhosis / ascites / shock: Baveno VII hold window!)
    if (
        inn in _NSBB_PORTAL_INNS
        and profile is not None
        and profile.hepatic_child_pugh == "child_c"
    ):
        return (
            "caution_specialist",
            "En cirrosis Child-Pugh C descompensada con ascitis refractaria, LRA, PBE o hipotensión (Baveno VII), valorar pausa o reducción supervisada del betabloqueador no selectivo con hepatología (no sustituir por β1-selectivo ni añadir quelantes con sodio).",
        )

    # 5. Condition-explicit anchor overrides
    for cid in active_condition_ids:
        spec = CLINICAL_CONDITION_SPECS.get(cid)
        if spec and spec.anchor_role_overrides and inn in spec.anchor_role_overrides:
            tier = spec.anchor_role_overrides[inn]
            if tier == "protected_anchor":
                return (
                    tier,
                    f"Terapia ancla protegida para {spec.short_chip_es}: {spec.bibliographic_note_es or 'priorizar ajuste de acompañantes antes de modificar este fármaco.'}",
                )
            return (
                tier,
                f"Terapia supervisada en contexto de {spec.short_chip_es}: valorar ajuste coordinado con especialista tratante.",
            )

    return None


def _load_declarative_condition_packs() -> int:
    """Load CI-validated declarative JSON condition packs (Ola 4 · v2.36.0) into `CLINICAL_CONDITION_SPECS`."""
    packs_dir = Path(__file__).resolve().parent / "condition_packs"
    if not packs_dir.exists():
        return 0
    loaded = 0
    for jf in sorted(packs_dir.glob("*.json")):
        payload = json.loads(jf.read_text(encoding="utf-8"))
        for raw in payload.get("conditions", []):
            cid: ClinicalConditionCode = raw["condition_id"]
            if cid in CLINICAL_CONDITION_SPECS:
                continue
            hard_rules = tuple(
                HardDiseaseContraindication(
                    rule_id=hr["rule_id"],
                    condition_id=cid,
                    blocked_inns=frozenset(i.strip().lower() for i in hr.get("blocked_inns", []) if i),
                    blocked_actions=frozenset(hr.get("blocked_actions", [])),
                    applies_when_source_inns=frozenset(
                        i.strip().lower() for i in hr.get("applies_when_source_inns", []) if i
                    ),
                    reason_es=hr.get("reason_es", ""),
                    source_citation_es=hr.get("source_citation_es", ""),
                )
                for hr in raw.get("hard_contraindications", [])
            )
            anchor_ovr = raw.get("anchor_role_overrides")
            CLINICAL_CONDITION_SPECS[cid] = ClinicalConditionSpec(
                condition_id=cid,
                label_es=raw["label_es"],
                short_chip_es=raw["short_chip_es"],
                parent_indication_code=raw["parent_indication_code"],
                icd11_prefixes=tuple(raw.get("icd11_prefixes", [])),
                pascal_dx_keywords=tuple(raw.get("pascal_dx_keywords", [])),
                guideline_ids=tuple(raw.get("guideline_ids", [])),
                abandonment_policy=raw.get("abandonment_policy", "require_bridge"),
                mandatory_co_coverage_inns=frozenset(
                    i.strip().lower() for i in raw.get("mandatory_co_coverage_inns", []) if i
                ),
                anchor_role_overrides=(
                    {k.strip().lower(): v for k, v in anchor_ovr.items()} if isinstance(anchor_ovr, dict) else None
                ),
                hard_contraindications=hard_rules,
                bibliographic_note_es=raw.get("bibliographic_note_es", ""),
            )
            loaded += 1
    return loaded


DECLARATIVE_CONDITION_PACK_LOADED_COUNT: int = _load_declarative_condition_packs()

# Freeze canonical condition code set AFTER loading declarative JSON condition packs (all 40+ conditions)
VALID_CONDITION_CODES: frozenset[str] = frozenset(CLINICAL_CONDITION_SPECS.keys())

