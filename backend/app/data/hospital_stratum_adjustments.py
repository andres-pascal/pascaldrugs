"""Curated Clean-Room 4-Axis Stratum Posology Reference & Tube/Organ Substitution Catalog (v2.29.0).

Strictly No-SaMD & 0% PHI:
- Encodes official categorical stratum reference bands and daily ceilings from FDA SPL, EMA EPAR,
  AEMPS CIMA, KDIGO, EASL/AASLD, ASPEN/ESPEN, Surviving Sepsis, and ISMP.
- NEVER auto-prescribes or computes individualized doses from numeric labs; surfaces transparent
  bibliographic label options for clinician review and editing inside the Agreed Plan Builder.
- Every key MUST exist in `DRUG_BY_INN_EN` (verified by Governance CI Gate 4).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StratumRegimenRef:
    """Official label reference regimen for a specific categorical hospital stratum."""

    regimen_id: str
    stratum_tag_es: str
    label_es: str
    indication_es: str
    dose_value: float
    unit: str
    frequency_code: str
    population: str  # "renal_ckd" | "renal_hd_crrt" | "hepatic_child" | "nutrition_route" | "icu_arc"
    note_es: str
    duration_days_hint: int | None = None


@dataclass(frozen=True)
class StratumPosologyRule:
    """Categorical stratum cap, contraindication flag, and official label regimens for one drug."""

    inn_en: str
    stratum_key: str  # e.g. "moderate_ckd", "severe_ckd", "hemodialysis", "crrt", "arc_hyperfiltration", "aki_unstable", "child_b", "child_c", "acute_cholestatic", "hypoalbuminemia_malnutrition"
    source_kind: str  # "renal" | "hepatic" | "nutrition" | "metabolic"
    canonical_unit: str
    max_daily_dose: float | None = None
    is_contraindicated: bool = False
    contra_or_cap_reason_es: str = ""
    official_source: str = "FDA SPL §2 · EMA EPAR · AEMPS CIMA §4.2"
    regimens: tuple[StratumRegimenRef, ...] = ()
    suggested_switch_inn_en: str | None = None
    suggested_switch_display_es: str | None = None
    suggested_switch_rationale_es: str | None = None


# Curated official label stratum adjustments across Renal (CKD/AKI/HD/CRRT/ARC), Hepatic (Child-Pugh B/C/Cholestasis),
# and Nutritional (Hypoalbuminemia/Malnutrition) axes. Every INN is verified against DRUG_BY_INN_EN!
HOSPITAL_STRATUM_RULES: tuple[StratumPosologyRule, ...] = (
    # ======================== AXIS 1: RENAL (CKD / AKI / HD / CRRT / ARC) ========================
    # Meropenem
    StratumPosologyRule(
        inn_en="meropenem",
        stratum_key="moderate_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=2000.0,
        contra_or_cap_reason_es="ERC moderada (TFGe 30–59 mL/min): ficha técnica describe intervalo c/12 h (1 g c/12 h habitual; hasta 2 g c/12 h en meningitis).",
        official_source="FDA SPL §2.2 · EMA EPAR §4.2",
        regimens=(
            StratumRegimenRef("mero_ckd3", "ERC 30–59", "ERC 30–59: 1000 mg c/12 h IV", "Infección grave en ERC moderada", 1000.0, "mg", "q12h", "renal_ckd", "Ajuste renal ficha técnica (TFGe 26–50 mL/min)"),
        ),
    ),
    StratumPosologyRule(
        inn_en="meropenem",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=1000.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): ficha técnica describe reducción a 500 mg c/12 h (o 500 mg c/24 h si TFGe <10).",
        official_source="FDA SPL §2.2 · EMA EPAR §4.2",
        regimens=(
            StratumRegimenRef("mero_ckd4", "ERC <30", "ERC <30: 500 mg c/12 h IV", "Ajuste en ERC grave (TFGe 10–25)", 500.0, "mg", "q12h", "renal_ckd", "Ajuste renal ficha técnica (TFGe 10–25 mL/min)"),
            StratumRegimenRef("mero_ckd5", "ERC <10", "ERC <10: 500 mg c/24 h IV", "Ajuste en ERC avanzada (<10 mL/min)", 500.0, "mg", "q24h_am", "renal_ckd", "Ajuste renal ficha técnica (<10 mL/min)"),
        ),
    ),
    StratumPosologyRule(
        inn_en="meropenem",
        stratum_key="hemodialysis",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=1000.0,
        contra_or_cap_reason_es="Hemodiálisis: meropenem es dializable; programar dosis de mantenimiento tras la sesión de HD.",
        official_source="EMA EPAR §4.2 · KDIGO",
        regimens=(
            StratumRegimenRef("mero_hd", "HD", "HD: 500 mg c/24 h (pos-HD)", "Programar tras hemodiálisis", 500.0, "mg", "q24h_am", "renal_hd_crrt", "Administrar después de cada sesión de HD"),
        ),
    ),
    StratumPosologyRule(
        inn_en="meropenem",
        stratum_key="crrt",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=3000.0,
        contra_or_cap_reason_es="TRRC / CRRT (UCI): aclaramiento continuo relevante; evitar topes de ERC anúrica (referencia habitual 1 g c/8–12 h según efluente y TDM).",
        official_source="EMA EPAR · Surviving Sepsis · KDIGO",
        regimens=(
            StratumRegimenRef("mero_crrt", "CRRT", "CRRT: 1000 mg c/12 h (o c/8 h)", "Referencia UCI en CRRT (validar efluente)", 1000.0, "mg", "q12h", "renal_hd_crrt", "Verificar tasa de efluente CRRT y CMI/TDM"),
        ),
    ),
    StratumPosologyRule(
        inn_en="meropenem",
        stratum_key="arc_hyperfiltration",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=6000.0,
        contra_or_cap_reason_es="Hiperfiltración (ARC >130 mL/min): riesgo de infradosificación; considerar pauta plena c/8 h en perfusión extendida (3 h) y TDM.",
        official_source="Surviving Sepsis · EMA EPAR",
        regimens=(
            StratumRegimenRef("mero_arc", "ARC UCI", "ARC: 1000 mg c/8 h (perf. 3 h)", "Perfusión extendida en hiperfiltración", 1000.0, "mg", "q8h", "icu_arc", "Perfusión extendida 3 h en ARC (>130 mL/min)"),
        ),
    ),
    # Piperacillin (tazobactam)
    StratumPosologyRule(
        inn_en="piperacillin/tazobactam",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=8000.0,
        contra_or_cap_reason_es="ERC grave (TFGe <20–30 mL/min): reducir frecuencia a c/8 h (2 g piperacilina / 2.25 g combo c/6–8 h) por riesgo de neurotoxicidad.",
        official_source="FDA SPL §2.2 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("piptazo_ckd4", "ERC <30", "ERC <30: 2000 mg c/8 h IV", "Ajuste renal (equiv. 2.25 g Pip/Tazo c/8 h)", 2000.0, "mg", "q8h", "renal_ckd", "Vigilar neurotoxicidad en ERC grave"),
        ),
    ),
    StratumPosologyRule(
        inn_en="piperacillin/tazobactam",
        stratum_key="crrt",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=12000.0,
        contra_or_cap_reason_es="TRRC / CRRT (UCI): aclaramiento continuo significativo; referencia habitual 4 g piperacilina (4.5 g Pip/Tazo) c/8 h en perfusión extendida.",
        official_source="Surviving Sepsis · KDIGO",
        regimens=(
            StratumRegimenRef("piptazo_crrt", "CRRT", "CRRT: 4000 mg c/8 h (4.5 g Pip/Tazo)", "Referencia UCI en CRRT", 4000.0, "mg", "q8h", "renal_hd_crrt", "Perfusión extendida; verificar efluente CRRT"),
        ),
    ),
    StratumPosologyRule(
        inn_en="piperacillin/tazobactam",
        stratum_key="arc_hyperfiltration",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=16000.0,
        contra_or_cap_reason_es="Hiperfiltración (ARC): considerar pauta plena 4 g (4.5 g Pip/Tazo) c/6 h en perfusión extendida (3–4 h).",
        official_source="Surviving Sepsis · FDA SPL",
        regimens=(
            StratumRegimenRef("piptazo_arc", "ARC UCI", "ARC: 4000 mg c/6 h (perf. 3–4 h)", "Perfusión extendida en hiperfiltración", 4000.0, "mg", "q6h", "icu_arc", "Perfusión extendida en ARC (>130 mL/min)"),
        ),
    ),
    # Cefepime
    StratumPosologyRule(
        inn_en="cefepime",
        stratum_key="moderate_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=4000.0,
        contra_or_cap_reason_es="ERC moderada (TFGe 30–59 mL/min): ficha técnica describe intervalo c/12 h (1–2 g c/12 h) para prevenir encefalopatía por cefepime.",
        official_source="FDA SPL §2.2 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("cefep_ckd3", "ERC 30–59", "ERC 30–59: 2000 mg c/12 h IV", "Ajuste en ERC moderada", 2000.0, "mg", "q12h", "renal_ckd", "Vigilar estado mental / mioclonías"),
        ),
    ),
    StratumPosologyRule(
        inn_en="cefepime",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=2000.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): alto riesgo de neurotoxicidad/estatus no convulsivo; ficha técnica describe 1–2 g c/24 h.",
        official_source="FDA SPL §2.2/§5.2 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("cefep_ckd4", "ERC <30", "ERC <30: 1000 mg c/24 h IV", "Ajuste estricto en ERC grave", 1000.0, "mg", "q24h_am", "renal_ckd", "Alto riesgo de encefalopatía si no se ajusta"),
        ),
    ),
    StratumPosologyRule(
        inn_en="cefepime",
        stratum_key="hemodialysis",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=1000.0,
        contra_or_cap_reason_es="Hemodiálisis: ~68 % dializable; ficha técnica describe 1 g día 1 y luego 500 mg–1 g c/24 h administrado pos-HD.",
        official_source="FDA SPL §2.2",
        regimens=(
            StratumRegimenRef("cefep_hd", "HD", "HD: 1000 mg c/24 h (pos-HD)", "Programar tras hemodiálisis", 1000.0, "mg", "q24h_am", "renal_hd_crrt", "Administrar después de cada sesión de HD"),
        ),
    ),
    StratumPosologyRule(
        inn_en="cefepime",
        stratum_key="crrt",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=4000.0,
        contra_or_cap_reason_es="TRRC / CRRT (UCI): referencia habitual 1–2 g c/12 h vigilando neurotoxicidad y niveles.",
        official_source="Surviving Sepsis · KDIGO",
        regimens=(
            StratumRegimenRef("cefep_crrt", "CRRT", "CRRT: 2000 mg c/12 h IV", "Referencia UCI en CRRT", 2000.0, "mg", "q12h", "renal_hd_crrt", "Vigilar estado neurológico y efluente CRRT"),
        ),
    ),
    # Ceftazidime
    StratumPosologyRule(
        inn_en="ceftazidime",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=2000.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): ficha técnica describe 1 g c/24 h (o c/48 h si TFGe <15) por riesgo de neurotoxicidad.",
        official_source="FDA SPL §2 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("ceftaz_ckd4", "ERC <30", "ERC <30: 1000 mg c/24 h IV", "Ajuste en ERC grave", 1000.0, "mg", "q24h_am", "renal_ckd", "Ajuste renal ficha técnica"),
        ),
    ),
    # Ertapenem
    StratumPosologyRule(
        inn_en="ertapenem",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=500.0,
        contra_or_cap_reason_es="ERC grave (TFGe ≤30 mL/min) o HD: ficha técnica reduce a 500 mg c/24 h (alto riesgo de convulsiones a 1 g/día).",
        official_source="FDA SPL §2.4 · EMA EPAR §4.2",
        regimens=(
            StratumRegimenRef("erta_ckd4", "ERC <30", "ERC <30: 500 mg c/24 h IV", "Reducción 50 % obligatoria en TFGe ≤30", 500.0, "mg", "q24h_am", "renal_ckd", "Reducción 50 % ficha técnica (riesgo convulsiones)"),
        ),
    ),
    StratumPosologyRule(
        inn_en="ertapenem",
        stratum_key="hemodialysis",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=500.0,
        contra_or_cap_reason_es="Hemodiálisis: 500 mg c/24 h; si se administra <6 h antes de HD, considerar suplemento de 150 mg pos-HD según ficha técnica.",
        official_source="FDA SPL §2.4",
        regimens=(
            StratumRegimenRef("erta_hd", "HD", "HD: 500 mg c/24 h (pos-HD)", "Programar tras hemodiálisis", 500.0, "mg", "q24h_am", "renal_hd_crrt", "Evitar dosis plena 1 g en HD"),
        ),
    ),
    # Cefazolin
    StratumPosologyRule(
        inn_en="cefazolin",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=2000.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): prolongar intervalo a c/12–24 h (500 mg–1 g c/12–24 h).",
        official_source="FDA SPL §2 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("cefaz_ckd4", "ERC <30", "ERC <30: 1000 mg c/24 h IV", "Ajuste en ERC grave", 1000.0, "mg", "q24h_am", "renal_ckd", "Prolongar intervalo en TFGe <30"),
        ),
    ),
    StratumPosologyRule(
        inn_en="cefazolin",
        stratum_key="hemodialysis",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=2000.0,
        contra_or_cap_reason_es="Hemodiálisis: pauta intrahospitalaria habitual 1–2 g pos-HD (3×/sem según sesión).",
        official_source="KDIGO · FDA SPL",
        regimens=(
            StratumRegimenRef("cefaz_hd", "HD", "HD: 2000 mg pos-HD (c/48 h)", "Administración posdiálisis", 2000.0, "mg", "q48h", "renal_hd_crrt", "Administrar tras sesión de HD"),
        ),
    ),
    # Levofloxacin & Ciprofloxacin
    StratumPosologyRule(
        inn_en="levofloxacin",
        stratum_key="moderate_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=500.0,
        contra_or_cap_reason_es="ERC moderada (TFGe 20–49 mL/min): ficha técnica describe 750 mg c/48 h (o 500 mg inicial luego 250 mg c/24 h).",
        official_source="FDA SPL §2.3 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("levo_ckd3", "ERC 30–59", "ERC 30–59: 750 mg c/48 h", "Ajuste renal para esquema 750 mg", 750.0, "mg", "q48h", "renal_ckd", "Ajuste renal ficha técnica (TFGe 20–49)"),
            StratumRegimenRef("levo_ckd3b", "ERC 30–59", "ERC 30–59: 250 mg c/24 h", "Tras carga 500 mg (esquema estándar)", 250.0, "mg", "q24h_am", "renal_ckd", "Tras dosis inicial 500 mg"),
        ),
    ),
    StratumPosologyRule(
        inn_en="levofloxacin",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=250.0,
        contra_or_cap_reason_es="ERC grave (TFGe <20–30 mL/min) / HD: ficha técnica describe 500 mg c/48 h (tras carga 750 mg) o 250 mg c/48 h.",
        official_source="FDA SPL §2.3 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("levo_ckd4", "ERC <30", "ERC <30: 500 mg c/48 h", "Tras carga inicial 750 mg", 500.0, "mg", "q48h", "renal_ckd", "Intervalo c/48 h en ERC grave/HD"),
        ),
    ),
    StratumPosologyRule(
        inn_en="ciprofloxacin",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=500.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): ficha técnica describe 250–500 mg VO c/18–24 h (o 400 mg IV c/24 h).",
        official_source="FDA SPL §2.3 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("cipro_ckd4", "ERC <30", "ERC <30: 500 mg c/24 h VO", "Ajuste en ERC grave", 500.0, "mg", "q24h_am", "renal_ckd", "Separar ≥2 h de cationes / pausa NE 1–2 h"),
        ),
    ),
    # Fluconazole
    StratumPosologyRule(
        inn_en="fluconazole",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=200.0,
        contra_or_cap_reason_es="ERC (TFGe ≤50 mL/min): mantener dosis de carga completa y reducir mantenimiento al 50 % (ficha técnica).",
        official_source="FDA SPL §2.3 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("fluco_ckd4", "ERC <30", "ERC <30: 200 mg c/24 h (50 %)", "Tras dosis de carga plena 400 mg", 200.0, "mg", "q24h_am", "renal_ckd", "Reducción 50 % mantenimiento en TFGe ≤50"),
        ),
    ),
    # Enoxaparin
    StratumPosologyRule(
        inn_en="enoxaparin",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=100.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): ficha técnica reduce profilaxis a 20–30 mg c/24 h y terapéutica a 1 mg/kg c/24 h (NUNCA c/12 h); valorar anti-Xa o HNF.",
        official_source="FDA SPL §2.3 · EMA EPAR §4.2",
        regimens=(
            StratumRegimenRef("enox_ckd4_prof", "ERC <30", "ERC <30 profilaxis: 20–30 mg c/24 h SC", "Profilaxis TEV en TFGe <30", 30.0, "mg", "q24h_am", "renal_ckd", "Ajuste renal obligatorio; vigilar sangrado / anti-Xa"),
            StratumRegimenRef("enox_ckd4_tx", "ERC <30", "ERC <30 terapéutica: 1 mg/kg c/24 h SC", "Intervalo único diario (nunca c/12 h)", 60.0, "mg", "q24h_am", "renal_ckd", "Ajustar por kg real c/24 h o cambiar a HNF"),
        ),
        suggested_switch_inn_en="heparin",
        suggested_switch_display_es="Heparina no fraccionada (HNF)",
        suggested_switch_rationale_es="Eliminación no dependiente de función renal y reversible con protamina en TFGe <30 mL/min o LRA inestable.",
    ),
    StratumPosologyRule(
        inn_en="enoxaparin",
        stratum_key="hemodialysis",
        source_kind="renal",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Hemodiálisis / TFGe <15 mL/min: alto riesgo de bioacumulación y hemorragia mayor con HBPM; valorar Heparina no fraccionada (HNF).",
        official_source="EMA EPAR §4.2 · KDIGO",
        suggested_switch_inn_en="heparin",
        suggested_switch_display_es="Heparina no fraccionada (HNF)",
        suggested_switch_rationale_es="Alternativa estándar en hemodiálisis/LRA grave con control por TTPa y reversión con protamina.",
    ),
    # Morphine & Tramadol in severe CKD / AKI / HD
    StratumPosologyRule(
        inn_en="morphine",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="ERC grave / LRA / HD: acumulación de metabolitos activos neurotóxicos (M6G/M3G) con sedación prolongada y depresión respiratoria; preferir fentanilo o hidromorfona.",
        official_source="KDIGO · FDA SPL §8.6",
        suggested_switch_inn_en="fentanyl",
        suggested_switch_display_es="Fentanilo",
        suggested_switch_rationale_es="Metabolismo hepático sin metabolitos renales activos (opioide preferido en ERC <30, LRA y HD).",
    ),
    StratumPosologyRule(
        inn_en="morphine",
        stratum_key="aki_unstable",
        source_kind="renal",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="LRA inestable: acumulación rápida de metabolito M6G con depresión respiratoria; valorar fentanilo.",
        official_source="KDIGO · FDA SPL §8.6",
        suggested_switch_inn_en="fentanyl",
        suggested_switch_display_es="Fentanilo",
        suggested_switch_rationale_es="Sin acumulación renal de metabolitos activos en LRA inestable.",
    ),
    # Metformin in AKI / Acidosis
    StratumPosologyRule(
        inn_en="metformin",
        stratum_key="aki_unstable",
        source_kind="renal",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="LRA / TFG inestable: suspender/pausar metformina por riesgo de acidosis láctica (MALA) hasta estabilización de TFGe ≥30 mL/min.",
        official_source="FDA Boxed Warning · KDIGO · ADA",
    ),
    StratumPosologyRule(
        inn_en="metformin",
        stratum_key="metabolic_acidosis",
        source_kind="metabolic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Acidosis metabólica / hiperlactatemia: contraindicación absoluta de metformina (FDA Boxed Warning).",
        official_source="FDA Boxed Warning · AEMPS CIMA §4.3",
    ),
    # Gabapentin, Pregabalin, Levetiracetam, Famotidine, Sitagliptin, Digoxin, Allopurinol
    StratumPosologyRule(
        inn_en="gabapentin",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=300.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): tope ficha técnica ≤300 mg/día (100–300 mg c/24 h) por somnolencia/mioclonías.",
        official_source="FDA SPL §2.3 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("gaba_ckd4", "ERC <30", "ERC <30: 100 mg c/24 h (≤300 mg/d)", "Ajuste renal estricto", 100.0, "mg", "q24h_pm", "renal_ckd", "Vigilar sedación y mioclonías"),
        ),
    ),
    StratumPosologyRule(
        inn_en="pregabalin",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=150.0,
        contra_or_cap_reason_es="ERC grave (TFGe 15–29 mL/min): tope ≤150 mg/día (≤75 mg/día si TFGe <15 mL/min).",
        official_source="FDA SPL §2.7 · EMA EPAR §4.2",
        regimens=(
            StratumRegimenRef("prega_ckd4", "ERC <30", "ERC <30: 50 mg c/24 h (≤150 mg/d)", "Ajuste renal ficha técnica", 50.0, "mg", "q24h_pm", "renal_ckd", "Ajustar según TFGe y sedación"),
        ),
    ),
    StratumPosologyRule(
        inn_en="levetiracetam",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=1000.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): ficha técnica describe 250–500 mg c/12 h (HD: 500–1000 mg c/24 h + suplemento pos-HD).",
        official_source="FDA SPL §2.6 · EMA EPAR §4.2",
        regimens=(
            StratumRegimenRef("levet_ckd4", "ERC <30", "ERC <30: 500 mg c/12 h", "Ajuste renal (TFGe <30 mL/min)", 500.0, "mg", "q12h", "renal_ckd", "Suplementar 250–500 mg pos-HD si en diálisis"),
        ),
    ),
    StratumPosologyRule(
        inn_en="famotidine",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=20.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30–50 mL/min): reducir 50 % o espaciar a 20 mg c/24–48 h por riesgo de delirio/confusión.",
        official_source="FDA SPL §2.2 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("famo_ckd4", "ERC <30", "ERC <30: 20 mg c/24 h (o c/48 h)", "Previene delirio en ERC grave", 20.0, "mg", "q24h_pm", "renal_ckd", "Vigilar estado mental en adulto mayor"),
        ),
    ),
    StratumPosologyRule(
        inn_en="sitagliptin",
        stratum_key="moderate_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=50.0,
        contra_or_cap_reason_es="ERC moderada (TFGe 30–44 mL/min): ficha técnica reduce a 50 mg c/24 h.",
        official_source="FDA SPL §2.2 · EMA EPAR §4.2",
        regimens=(
            StratumRegimenRef("sita_ckd3", "ERC 30–59", "ERC 30–44: 50 mg c/24 h", "Ajuste renal ficha técnica", 50.0, "mg", "q24h_am", "renal_ckd", "50 mg/d si TFGe 30–44"),
        ),
    ),
    StratumPosologyRule(
        inn_en="sitagliptin",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=25.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min) / HD: ficha técnica reduce a 25 mg c/24 h.",
        official_source="FDA SPL §2.2 · EMA EPAR §4.2",
        regimens=(
            StratumRegimenRef("sita_ckd4", "ERC <30", "ERC <30 / HD: 25 mg c/24 h", "Ajuste renal ficha técnica", 25.0, "mg", "q24h_am", "renal_ckd", "25 mg/d en TFGe <30 o HD"),
        ),
    ),
    StratumPosologyRule(
        inn_en="digoxin",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mcg",
        max_daily_dose=125.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): ficha técnica describe 62.5–125 mcg c/24–48 h y control de digoxinemia valle + K+/Mg2+.",
        official_source="FDA SPL §2 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("digox_ckd4", "ERC <30", "ERC <30: 62.5 mcg c/24 h", "Dosis conservadora + digoxinemia valle", 62.5, "mcg", "q24h_am", "renal_ckd", "Meta valle 0.5–0.9 ng/mL; vigilar K+/Mg2+"),
            StratumRegimenRef("digox_ckd4b", "ERC <30", "ERC <30: 125 mcg c/48 h", "Alternativa días alternos", 125.0, "mcg", "q48h", "renal_ckd", "Vigilar bradicardia y digoxinemia"),
        ),
    ),
    StratumPosologyRule(
        inn_en="allopurinol",
        stratum_key="severe_ckd",
        source_kind="renal",
        canonical_unit="mg",
        max_daily_dose=100.0,
        contra_or_cap_reason_es="ERC grave (TFGe <30 mL/min): iniciar ≤50–100 mg/día (o días alternos) para minimizar riesgo de DRESS/SCAR.",
        official_source="FDA SPL §2 · ACR · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("alop_ckd4", "ERC <30", "ERC <30: 50–100 mg c/24 h", "Inicio bajo en ERC grave", 100.0, "mg", "q24h_am", "renal_ckd", "Titular lento según ácido úrico y tolerancia"),
        ),
    ),
    # ======================== AXIS 2: HEPATIC (CHILD-PUGH B / C / CHOLESTASIS) ========================
    StratumPosologyRule(
        inn_en="acetaminophen",
        stratum_key="child_b",
        source_kind="hepatic",
        canonical_unit="mg",
        max_daily_dose=2000.0,
        contra_or_cap_reason_es="Cirrosis Child-Pugh B: guías EASL/AASLD y fichas técnicas recomiendan techo prudente ≤2000 mg/día.",
        official_source="EASL/AASLD · FDA SPL · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("apap_cpb", "Child-Pugh B", "Child-B: 500 mg c/6–8 h (≤2 g/d)", "Techo hepático prudente ≤2000 mg/día", 500.0, "mg", "q8h", "hepatic_child", "No superar 2000 mg/día en cirrosis"),
        ),
    ),
    StratumPosologyRule(
        inn_en="acetaminophen",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        max_daily_dose=2000.0,
        contra_or_cap_reason_es="Cirrosis Child-Pugh C: techo máximo estricto ≤2000 mg/día en cursos cortos (evitar alcohol y verificar co-analgésicos con paracetamol).",
        official_source="EASL/AASLD · FDA SPL · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("apap_cpc", "Child-Pugh C", "Child-C: 500 mg c/8 h (≤2 g/d)", "Techo estricto ≤2000 mg/día", 500.0, "mg", "q8h", "hepatic_child", "Máximo absoluto 2 g/día (incl. combinaciones)"),
        ),
    ),
    StratumPosologyRule(
        inn_en="ondansetron",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        max_daily_dose=8.0,
        contra_or_cap_reason_es="Insuficiencia hepática grave (Child-Pugh C): ficha técnica FDA/EMA fija techo absoluto ≤8 mg/día (aclaramiento reducido drásticamente + riesgo QTc).",
        official_source="FDA SPL §2.2/§8.6 · EMA EPAR §4.2",
        regimens=(
            StratumRegimenRef("ondan_cpc", "Child-Pugh C", "Child-C: 4 mg c/12 h (máx. 8 mg/d)", "Techo absoluto ficha técnica 8 mg/día", 4.0, "mg", "q12h", "hepatic_child", "No superar 8 mg/día en Child-Pugh C; vigilar QTc"),
        ),
    ),
    StratumPosologyRule(
        inn_en="metronidazole",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        max_daily_dose=750.0,
        contra_or_cap_reason_es="Insuficiencia hepática grave (Child-Pugh C): ficha técnica reduce dosis al 50 % (p. ej. 250–500 mg c/12 h) por acumulación y neurotoxicidad.",
        official_source="FDA SPL §8.6 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("metro_cpc", "Child-Pugh C", "Child-C: 250 mg c/8–12 h (50 %)", "Reducción 50 % en Child-Pugh C", 250.0, "mg", "q8h", "hepatic_child", "Vigilar ataxia/encefalopatía por acumulación"),
        ),
    ),
    StratumPosologyRule(
        inn_en="omeprazole",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        max_daily_dose=20.0,
        contra_or_cap_reason_es="Cirrosis Child-Pugh C: biodisponibilidad aumentada; ficha técnica sugiere tope habitual ≤20 mg/día (vigilar riesgo de PBE/encefalopatía).",
        official_source="EMA EPAR §4.2 · EASL",
        regimens=(
            StratumRegimenRef("omep_cpc", "Child-Pugh C", "Child-C: 20 mg c/24 h (tope)", "Tope hepático 20 mg/día", 20.0, "mg", "q24h_fasting", "hepatic_child", "Reevaluar indicación estricta de IBP en cirrosis"),
        ),
    ),
    StratumPosologyRule(
        inn_en="esomeprazole",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        max_daily_dose=20.0,
        contra_or_cap_reason_es="Insuficiencia hepática grave (Child-Pugh C): ficha técnica fija techo máximo 20 mg/día.",
        official_source="FDA SPL §2 · AEMPS CIMA §4.2",
        regimens=(
            StratumRegimenRef("esomep_cpc", "Child-Pugh C", "Child-C: 20 mg c/24 h (máx.)", "Techo ficha técnica 20 mg/día", 20.0, "mg", "q24h_fasting", "hepatic_child", "No superar 20 mg/día en Child-Pugh C"),
        ),
    ),
    StratumPosologyRule(
        inn_en="carvedilol",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Cirrosis descompensada Child-Pugh C / insuficiencia hepática clínicamente manifiesta: contraindicado en ficha técnica (riesgo de hipotensión grave/SHR).",
        official_source="FDA SPL §4 · EMA EPAR §4.3 · EASL",
    ),
    StratumPosologyRule(
        inn_en="ibuprofen",
        stratum_key="child_b",
        source_kind="hepatic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Cirrosis Child-Pugh B/C: evitar AINEs por alto riesgo de síndrome hepatorrenal (LRA), retención ascítica y sangrado digestivo.",
        official_source="EASL/AASLD · AEMPS CIMA",
        suggested_switch_inn_en="acetaminophen",
        suggested_switch_display_es="Paracetamol (≤2 g/día)",
        suggested_switch_rationale_es="Analgésico de referencia en cirrosis respetando tope estricto ≤2000 mg/día.",
    ),
    StratumPosologyRule(
        inn_en="ibuprofen",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Cirrosis Child-Pugh C: AINEs contraindicados (síndrome hepatorrenal y sangrado variceal).",
        official_source="EASL/AASLD · AEMPS CIMA",
        suggested_switch_inn_en="acetaminophen",
        suggested_switch_display_es="Paracetamol (≤2 g/día)",
        suggested_switch_rationale_es="Analgésico preferido en cirrosis con tope máximo ≤2000 mg/día.",
    ),
    StratumPosologyRule(
        inn_en="naproxen",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Cirrosis Child-Pugh C: AINEs contraindicados por riesgo de SHR y hemorragia variceal.",
        official_source="EASL/AASLD · AEMPS CIMA",
        suggested_switch_inn_en="acetaminophen",
        suggested_switch_display_es="Paracetamol (≤2 g/día)",
        suggested_switch_rationale_es="Alternativa analgésica preferida en cirrosis con tope ≤2000 mg/día.",
    ),
    StratumPosologyRule(
        inn_en="diclofenac",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Cirrosis Child-Pugh C: contraindicado (riesgo de SHR, DILI y sangrado digestivo).",
        official_source="EMA EPAR · EASL",
        suggested_switch_inn_en="acetaminophen",
        suggested_switch_display_es="Paracetamol (≤2 g/día)",
        suggested_switch_rationale_es="Alternativa analgésica preferida en cirrosis con tope ≤2000 mg/día.",
    ),
    StratumPosologyRule(
        inn_en="ketorolac",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Cirrosis Child-Pugh C: AINE contraindicado (hemorragia y síndrome hepatorrenal).",
        official_source="FDA SPL · EASL",
        suggested_switch_inn_en="acetaminophen",
        suggested_switch_display_es="Paracetamol (≤2 g/día)",
        suggested_switch_rationale_es="Alternativa analgésica segura respetando techo ≤2000 mg/día.",
    ),
    StratumPosologyRule(
        inn_en="valproic acid",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Insuficiencia hepática grave / Child-Pugh C: contraindicado por hepatotoxicidad grave e hiperamonemia; valorar levetiracetam.",
        official_source="FDA Boxed Warning · EMA EPAR §4.3",
        suggested_switch_inn_en="levetiracetam",
        suggested_switch_display_es="Levetiracetam",
        suggested_switch_rationale_es="Antiepiléptico sin metabolismo hepático relevante (ajustar si coexiste ERC).",
    ),
    StratumPosologyRule(
        inn_en="simvastatin",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Cirrosis descompensada Child-Pugh C / hepatopatía activa: contraindicada en ficha técnica.",
        official_source="FDA SPL §4 · EASL",
    ),
    StratumPosologyRule(
        inn_en="atorvastatin",
        stratum_key="child_c",
        source_kind="hepatic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Cirrosis descompensada Child-Pugh C: contraindicada en ficha técnica (aumento >10× de exposición).",
        official_source="FDA SPL §4/§8.6 · EASL",
    ),
    # ======================== AXIS 4: NUTRITIONAL / HYPOALBUMINEMIA ========================
    StratumPosologyRule(
        inn_en="acetaminophen",
        stratum_key="hypoalbuminemia_malnutrition",
        source_kind="nutrition",
        canonical_unit="mg",
        max_daily_dose=2000.0,
        contra_or_cap_reason_es="Desnutrición / hipoalbuminemia (reservas reducidas de glutatión): ficha técnica y ESPEN recomiendan techo diario ≤2000 mg/día.",
        official_source="AEMPS CIMA §4.2 · ESPEN · FDA SPL",
        regimens=(
            StratumRegimenRef("apap_malnut", "Desnutrición", "Desnutrición: 500 mg c/6–8 h (≤2 g/d)", "Techo prudente en desnutrición/bajo peso", 500.0, "mg", "q8h", "nutrition_route", "Máximo 2000 mg/día por reservas reducidas de glutatión"),
        ),
    ),
    # ======================== AXIS 3: METABOLIC / ELECTROLYTES ========================
    StratumPosologyRule(
        inn_en="spironolactone",
        stratum_key="hyperkalemia",
        source_kind="metabolic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Hiperkalemia (K+ >5,0 mEq/L): contraindicación en ficha técnica — pausar antagonista de aldosterona y controlar K+ seriado.",
        official_source="FDA SPL §4 · KDIGO",
    ),
    StratumPosologyRule(
        inn_en="eplerenone",
        stratum_key="hyperkalemia",
        source_kind="metabolic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Hiperkalemia (K+ >5,0 mEq/L): contraindicación en ficha técnica — pausar y controlar K+.",
        official_source="FDA SPL §4 · KDIGO",
    ),
    StratumPosologyRule(
        inn_en="potassium chloride",
        stratum_key="hyperkalemia",
        source_kind="metabolic",
        canonical_unit="mg",
        is_contraindicated=True,
        contra_or_cap_reason_es="Hiperkalemia (K+ >5,0 mEq/L): contraindicación de suplemento de potasio — valorar suspensión inmediata bajo supervisión clínica.",
        official_source="FDA SPL §4 · AEMPS CIMA §4.3",
    ),
)

# Index by (inn_en, stratum_key) for O(1) lookup in posology_engine and hospital_safety_engine
STRATUM_RULES_BY_INN: dict[str, list[StratumPosologyRule]] = {}
for _rule in HOSPITAL_STRATUM_RULES:
    STRATUM_RULES_BY_INN.setdefault(_rule.inn_en, []).append(_rule)


@dataclass(frozen=True)
class EnteralTubeAlternative:
    """Clean-Room tube-compatible alternative for common DO-NOT-CRUSH drugs (ASPEN / FDA SPL / AEMPS CIMA)."""

    source_inn_en: str
    replacement_inn_en: str | None  # None when same molecule in liquid/IV/dispersible form
    replacement_display_es: str
    action_type: str  # "switch_drug" | "dose_adjust"
    label_es: str
    rationale_es: str
    timing_note_es: str


ENTERAL_TUBE_ALTERNATIVES_MAP: dict[str, EnteralTubeAlternative] = {
    "omeprazole": EnteralTubeAlternative(
        source_inn_en="omeprazole",
        replacement_inn_en="pantoprazole",
        replacement_display_es="Pantoprazol IV / Esomeprazol dispersable",
        action_type="switch_drug",
        label_es="Cambiar Omeprazol (cubierta entérica) por Pantoprazol IV o Esomeprazol dispersable para SNG",
        rationale_es="Triturar pellets de omeprazol destruye la cubierta entérica y obstruye sondas finas (ASPEN · FDA SPL).",
        timing_note_es="Vía IV o presentación dispersable apta para SNG",
    ),
    "dabigatran": EnteralTubeAlternative(
        source_inn_en="dabigatran",
        replacement_inn_en="apixaban",
        replacement_display_es="Apixabán",
        action_type="switch_drug",
        label_es="Sustituir Dabigatrán (NO abrir cápsula: +75 % biodisponibilidad) por Apixabán apto para SNG",
        rationale_es="Abrir cápsulas de dabigatrán eleva ~75 % la exposición con riesgo de hemorragia grave; apixabán dispone de ficha técnica para administración triturada por SNG (FDA SPL §2).",
        timing_note_es="Apixabán triturado en 60 mL agua/D5W por SNG",
    ),
    "potassium chloride": EnteralTubeAlternative(
        source_inn_en="potassium chloride",
        replacement_inn_en=None,
        replacement_display_es="Cloruro de potasio solución oral diluida / IV",
        action_type="dose_adjust",
        label_es="Cambiar Cloruro de potasio comprimidos LP por solución oral diluida (o vía IV) para SNG",
        rationale_es="Triturar comprimidos LP de KCl provoca liberación masiva e irritación/ulceración mucosa severa (ISMP · ASPEN).",
        timing_note_es="Usar solución oral diluida ≥1:1 o vía IV (nunca triturar LP)",
    ),
    "nifedipine": EnteralTubeAlternative(
        source_inn_en="nifedipine",
        replacement_inn_en="amlodipine",
        replacement_display_es="Amlodipino",
        action_type="switch_drug",
        label_es="Sustituir Nifedipino LP (riesgo hipotensión severa al triturar) por Amlodipino por SNG",
        rationale_es="Triturar nifedipino LP/OROS causa liberación inmediata e hipotensión/isquemia coronaria; amlodipino es dispersable en agua para SNG (ASPEN · ISMP).",
        timing_note_es="Dispersar comprimido de amlodipino en agua y lavar SNG",
    ),
    "metoprolol": EnteralTubeAlternative(
        source_inn_en="metoprolol",
        replacement_inn_en="bisoprolol",
        replacement_display_es="Bisoprolol",
        action_type="switch_drug",
        label_es="Cambiar Metoprolol LP (NO triturar) por Bisoprolol o Metoprolol LI para SNG",
        rationale_es="Evita liberación inmediata de comprimidos succinato LP por sonda; bisoprolol o metoprolol tartrato LI son aptos para SNG.",
        timing_note_es="Formulación LI o bisoprolol apta para SNG",
    ),
    "valproic acid": EnteralTubeAlternative(
        source_inn_en="valproic acid",
        replacement_inn_en=None,
        replacement_display_es="Ácido valproico solución oral (sin diluir con dieta)",
        action_type="dose_adjust",
        label_es="Cambiar Ácido valproico entérico/LP por solución oral para SNG (diluida 1:1 en agua)",
        rationale_es="Los comprimidos LP/entéricos no deben triturarse; la solución oral líquida evita obstrucción y pérdida de biodisponibilidad (ASPEN).",
        timing_note_es="Solución oral diluida 1:1 en agua por SNG + lavado",
    ),
    "carbamazepine": EnteralTubeAlternative(
        source_inn_en="carbamazepine",
        replacement_inn_en=None,
        replacement_display_es="Carbamazepina suspensión oral (diluir 1:1 + pausa NE)",
        action_type="dose_adjust",
        label_es="Cambiar Carbamazepina LP por suspensión oral diluida 1:1 por SNG (fraccionar y pausar NE)",
        rationale_es="La suspensión se adhiere a PVC si no se diluye 1:1 con agua; fraccionar en 3–4 tomas y vigilar niveles séricos (ASPEN).",
        timing_note_es="Suspensión diluida 1:1 + lavado SNG + TDM",
    ),
    "diltiazem": EnteralTubeAlternative(
        source_inn_en="diltiazem",
        replacement_inn_en="amlodipine",
        replacement_display_es="Amlodipino",
        action_type="switch_drug",
        label_es="Valorar cambio de Diltiazem LP (NO triturar) por alternativa LI / Amlodipino para SNG",
        rationale_es="Triturar diltiazem LP produce bloqueo AV e hipotensión súbita; valorar alternativa compatible con sonda según indicación (HTA vs. control de FC).",
        timing_note_es="Verificar indicación (HTA vs. FA) antes de sustituir",
    ),
    "venlafaxine": EnteralTubeAlternative(
        source_inn_en="venlafaxine",
        replacement_inn_en="sertraline",
        replacement_display_es="Sertralina",
        action_type="switch_drug",
        label_es="Valorar alternativa apta para SNG (p. ej. Sertralina / Escitalopram solución) ante Venlafaxina LP",
        rationale_es="Venlafaxina LP no debe triturarse; valorar presentación solución oral o alternativa ISRS compatible sin suspender bruscamente.",
        timing_note_es="Evitar retiro brusco por síndrome de discontinuación",
    ),
    "duloxetine": EnteralTubeAlternative(
        source_inn_en="duloxetine",
        replacement_inn_en="sertraline",
        replacement_display_es="Sertralina",
        action_type="switch_drug",
        label_es="Valorar alternativa apta para SNG ante Duloxetina (pellets entéricos que obstruyen sonda)",
        rationale_es="Los gránulos entéricos de duloxetina obstruyen sondas finas y se degradan en pH ácido si se trituran (FDA SPL).",
        timing_note_es="Valorar solución oral alternativa sin suspensión brusca",
    ),
    "tamsulosin": EnteralTubeAlternative(
        source_inn_en="tamsulosin",
        replacement_inn_en="doxazosin",
        replacement_display_es="Doxazosina LI",
        action_type="switch_drug",
        label_es="Sustituir Tamsulosina LP (NO triturar) por Doxazosina liberación inmediata para SNG",
        rationale_es="Triturar tamsulosina LP produce hipotensión ortostática brusca (FDA SPL §2); doxazosina LI puede dispersarse por SNG vigilando PA.",
        timing_note_es="Vigilar presión arterial al cambiar a doxazosina LI",
    ),
    "aspirin": EnteralTubeAlternative(
        source_inn_en="aspirin",
        replacement_inn_en=None,
        replacement_display_es="Aspirina liberación inmediata (sin cubierta entérica)",
        action_type="dose_adjust",
        label_es="Cambiar Aspirina con cubierta entérica por Aspirina LI dispersable para SNG",
        rationale_es="Triturar cubierta entérica genera grumos que obstruyen la sonda; usar comprimido de liberación inmediata dispersado en agua (ASPEN).",
        timing_note_es="Usar presentación LI sin cubierta entérica por SNG",
    ),
    "alendronate": EnteralTubeAlternative(
        source_inn_en="alendronate",
        replacement_inn_en=None,
        replacement_display_es="Pausar bifosfonato oral durante uso de SNG",
        action_type="pause_temporary",
        label_es="Pausar Alendronato oral durante uso de sonda enteral (riesgo de ulceración y absorción <1 %)",
        rationale_es="Los bifosfonatos orales nunca deben administrarse por SNG/PEG por riesgo de esofagitis/ulceración severa y biodisponibilidad casi nula (ASPEN · FDA SPL).",
        timing_note_es="Pausado durante uso de sonda enteral (valorar IV en diferido)",
    ),
}

# Collect all referenced INNs for Governance Gate 4 zero-orphan verification
ALL_HOSPITAL_STRATUM_INNS: frozenset[str] = frozenset(
    {r.inn_en for r in HOSPITAL_STRATUM_RULES}
    | {r.suggested_switch_inn_en for r in HOSPITAL_STRATUM_RULES if r.suggested_switch_inn_en}
    | set(ENTERAL_TUBE_ALTERNATIVES_MAP.keys())
    | {a.replacement_inn_en for a in ENTERAL_TUBE_ALTERNATIVES_MAP.values() if a.replacement_inn_en}
)
