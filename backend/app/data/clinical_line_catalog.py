"""Atomic Therapeutic Lines (Mono & Multi-Drug AND/OR) + Real 34-Country Availability Bridge (Ola 2 · v2.34.0).

Single clean-room catalog powering `portfolio_line_solver.py` (Pieza B):
1. Connects EVERY INN to the 34-country `COUNTRY_HEALTH_SYSTEMS` regional defaults + country overrides
   (`country_health_systems.py`), replacing country-agnostic global availability lookups.
2. Defines structured `AtomicTherapeuticLine` entries supporting BOTH mono-drug lines AND true
   atomic multi-drug transitions (`{OAC, AAS, Clopidogrel} -> {Apixaban, Clopidogrel}`,
   `{RPV, TDF, FTC} -> {BIC, FTC, TAF}` or `{DTG, TDF, FTC}` while blocking `{DTG, 3TC}` in HBV+,
   `{Paxlovid} -> {Remdesivir IV}`, `{Clarithromycin H. pylori} -> {Bismuth Quadruple}`, etc.).
3. Bridges previously disconnected MBE sources (`EXPLORATORY_ALTERNATIVES_BY_GUIDELINE` and
   `CURATED_DDIS.structured_alternatives`) cleanly into the portfolio candidate space.

GOVERNANCE:
- 100% Clean-Room, bibliographic & non-prescriptive (Gate 2 No-SaMD compliant).
- 100% 0% PHI; every INN referenced in `ATOMIC_THERAPEUTIC_LINES` exists in `DRUG_BY_INN_EN`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.data.country_health_systems import (
    AccessTier,
)
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guideline_exploratory_ebm import EXPLORATORY_ALTERNATIVES_BY_GUIDELINE
from app.data.local_availability import resolve_multilevel_availability
from app.data.mechanistic_tensor import infer_mechanistic_tensor
from app.schemas import CareSetting, ClinicalConditionCode

LineTierCode = Literal["1L", "1L_alt", "2L", "enabler", "3L", "bridge_monitor"]

LINE_EVIDENCE_WEIGHT: dict[LineTierCode, float] = {
    "1L": 1.00,
    "1L_alt": 0.92,
    "2L": 0.78,
    "enabler": 0.72,
    "3L": 0.58,
    "bridge_monitor": 0.35,
}

_ACCESS_TIER_SCORE: dict[AccessTier, float] = {
    "universal_public": 1.00,
    "criteria_prior_auth": 0.72,
    "specialist_program": 0.62,
    "private_variable": 0.35,
}

# Deterministic ATC-4 / INN -> `country_health_systems.py` 18 formulary class keys
_ATC4_TO_FORMULARY_CLASS: dict[str, str] = {
    "C09AA": "acei_arb_generic",
    "C09CA": "acei_arb_generic",
    "C08CA": "ccb_thiazide_generic",
    "C03AA": "ccb_thiazide_generic",
    "C03BA": "ccb_thiazide_generic",
    "C07AA": "beta_blocker_generic",
    "C07AB": "beta_blocker_generic",
    "C07AG": "beta_blocker_generic",
    "C10AA": "statin_generic",
    "A10BA": "metformin_generic",
    "A10BK": "sglt2i",
    "A10BJ": "glp1_gip",
    "B01AE": "doac",
    "B01AF": "doac",
    "B01AA": "vka_generic",
    "R03AK": "ics_laba",
    "R03AL": "lama_triple",
    "R03BB": "lama_triple",
    "A02BC": "ppi_generic",
    "N06AB": "antidepressant_ssri",
    "N06AX": "antidepressant_ssri",
    "N05AH": "antipsychotic_atypical",
    "N05AX": "antipsychotic_atypical",
    "N03AA": "asm_core",
    "N03AB": "asm_core",
    "N03AF": "asm_core",
    "N03AG": "asm_core",
    "N03AX": "asm_core",
    "J05AF": "hiv_tb_program",
    "J05AG": "hiv_tb_program",
    "J05AJ": "hiv_tb_program",
    "J05AR": "hiv_tb_program",
    "J04AB": "hiv_tb_program",
    "J04AC": "hiv_tb_program",
    "J04AK": "hiv_tb_program",
}

_PCAB_INNS: frozenset[str] = frozenset({"vonoprazan", "fexuprazan", "tegoprazan"})
_SPECIALIST_PROGRAM_INNS: frozenset[str] = frozenset(
    {
        "patiromer", "sodium zirconium cyclosilicate", "sacubitril/valsartan", "finerenone",
        "bictegravir", "remdesivir", "tirzepatide", "semaglutide", "dulaglutide",
        "safinamide", "rotigotine", "opicapone",
    }
)
_HIV_TB_PROGRAM_INNS: frozenset[str] = frozenset(
    {
        "dolutegravir", "bictegravir", "doravirine", "rilpivirine", "efavirenz",
        "tenofovir disoproxil", "tenofovir alafenamide", "emtricitabine", "lamivudine",
        "darunavir", "atazanavir", "entecavir",
    }
)


def map_inn_to_formulary_class_key(inn_en: str) -> str | None:
    """Map an INN to one of the 18 country_health_systems.py formulary class keys."""
    inn = (inn_en or "").strip().lower()
    if inn in _PCAB_INNS:
        return "pcab"
    if inn in _HIV_TB_PROGRAM_INNS:
        return "hiv_tb_program"
    if inn in ("tirzepatide",):
        return "glp1_gip"
    entry = DRUG_BY_INN_EN.get(inn)
    atc = (entry.atc_code or "").upper() if entry else ""
    atc4 = atc[:5]
    if atc4 in _ATC4_TO_FORMULARY_CLASS:
        return _ATC4_TO_FORMULARY_CLASS[atc4]
    if atc.startswith(("L01", "L04")):
        return "biologics_targeted"
    return None


def resolve_country_drug_availability(
    inn_en: str,
    country_iso2: str,
    care_setting: CareSetting = "outpatient",
    excluded_inns: set[str] | None = None,
    *,
    preferred_local_inns: set[str] | None = None,
    stocked_inns: set[str] | None = None,
    strict_arsenal_whitelist: bool = False,
    institution_label_es: str | None = None,
    cima_shortage_inns: set[str] | None = None,
    nutritional_flags: list[str] | None = None,
) -> tuple[float, str, AccessTier | Literal["excluded"]]:
    """Resolve real 34-country availability score a(m, gamma) in [0.0, 1.0] via unified multilevel engine."""
    class_key = map_inn_to_formulary_class_key(inn_en)
    res = resolve_multilevel_availability(
        inn_en=inn_en,
        country_iso2=country_iso2,
        care_setting=care_setting,
        excluded_inns=excluded_inns,
        preferred_local_inns=preferred_local_inns,
        stocked_inns=stocked_inns,
        strict_arsenal_whitelist=strict_arsenal_whitelist,
        institution_label_es=institution_label_es,
        cima_shortage_inns=cima_shortage_inns,
        nutritional_flags=nutritional_flags,
        formulary_class_key=class_key,
    )
    return res.score, res.badge_es, res.legacy_access_tier


def compute_line_availability(
    inns: frozenset[str],
    country_iso2: str,
    care_setting: CareSetting = "outpatient",
    excluded_inns: set[str] | None = None,
    *,
    preferred_local_inns: set[str] | None = None,
    stocked_inns: set[str] | None = None,
    strict_arsenal_whitelist: bool = False,
    institution_label_es: str | None = None,
    cima_shortage_inns: set[str] | None = None,
    nutritional_flags: list[str] | None = None,
) -> tuple[float, str]:
    """Bottleneck-weighted multi-drug line availability: 0.7 * min(a_i) + 0.3 * mean(a_i)."""
    if not inns:
        return 1.0, "Sin cambio de acceso requerido"
    scores: list[float] = []
    worst_label = ""
    worst_score = 2.0
    for inn in sorted(inns):
        sc, lbl, _tier = resolve_country_drug_availability(
            inn,
            country_iso2,
            care_setting,
            excluded_inns,
            preferred_local_inns=preferred_local_inns,
            stocked_inns=stocked_inns,
            strict_arsenal_whitelist=strict_arsenal_whitelist,
            institution_label_es=institution_label_es,
            cima_shortage_inns=cima_shortage_inns,
            nutritional_flags=nutritional_flags,
        )
        scores.append(sc)
        if sc < worst_score:
            worst_score = sc
            worst_label = lbl
    if worst_score <= 0.0:
        return 0.0, worst_label
    mean_sc = sum(scores) / len(scores)
    return round(0.7 * worst_score + 0.3 * mean_sc, 3), worst_label


@dataclass(frozen=True)
class AtomicTherapeuticLine:
    """Atomic mono-drug or multi-drug AND/OR therapeutic line for a clinical problem."""

    line_id: str
    problem_key: str  # Groups mutually exclusive lines competing for the same clinical problem!
    condition_id: str
    condition_label_es: str
    line_tier: LineTierCode
    line_label_es: str
    required_inns: frozenset[str]
    replaces_pool_inns: frozenset[str]  # Active baseline drugs belonging to this problem replaced by this line
    guideline_citation_es: str
    evidence_grade_es: str
    applicable_when_conditions: frozenset[ClinicalConditionCode] = frozenset()
    forbidden_when_conditions: frozenset[ClinicalConditionCode] = frozenset()
    requires_any_baseline_inns: frozenset[str] = frozenset()
    avoid_when_pgx_phenotypes: tuple[tuple[str, str], ...] = ()  # e.g. (("CYP2C19", "PM"),)
    is_enabler_addon: bool = False
    monitoring_thresholds_es: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# Curated Atomic Therapeutic Lines (Multi-Drug AND/OR + High-Impact Mono Lines)
# ---------------------------------------------------------------------------

_OAC_POOL = frozenset({"apixaban", "rivaroxaban", "dabigatran", "edoxaban", "warfarin", "acenocoumarol"})
_ANTITHROMB_TRIPLE_POOL = _OAC_POOL | frozenset({"aspirin", "clopidogrel", "prasugrel", "ticagrelor"})
_HIV_FULL_POOL = frozenset(
    {
        "rilpivirine", "dolutegravir", "bictegravir", "doravirine", "efavirenz",
        "darunavir", "atazanavir", "tenofovir disoproxil", "tenofovir alafenamide",
        "emtricitabine", "lamivudine", "abacavir", "ritonavir", "cobicistat",
    }
)
_PPI_POOL = frozenset({"omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole", "dexlansoprazole", "vonoprazan", "fexuprazan", "tegoprazan"})
_ASM_POOL = frozenset({"valproic acid", "carbamazepine", "phenytoin", "levetiracetam", "lacosamide", "lamotrigine"})
_COVID_POOL = frozenset({"nirmatrelvir/ritonavir", "remdesivir"})
_LITHIUM_HTN_POOL = frozenset({"hydrochlorothiazide", "chlorthalidone", "indapamide"})

ATOMIC_THERAPEUTIC_LINES: tuple[AtomicTherapeuticLine, ...] = (
    # =========================================================================
    # 1. FA + ICP / Stent Reciente (Desescalada Atómica Triple -> Doble · ESC/AUGUSTUS)
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:af_pci:apixaban_clopidogrel",
        problem_key="prob:antithromb_af_pci",
        condition_id="af_recent_pci",
        condition_label_es="FA + ICP / Stent coronario (antitrombótico)",
        line_tier="1L",
        line_label_es="Terapia doble ESC/AUGUSTUS: Apixabán + Clopidogrel (desescalar AAS tras fase inicial)",
        required_inns=frozenset({"apixaban", "clopidogrel"}),
        replaces_pool_inns=_ANTITHROMB_TRIPLE_POOL,
        guideline_citation_es="ESC FA 2024 / SCA 2023 · Ensayo AUGUSTUS (NEJM)",
        evidence_grade_es="ESC Clase I · Nivel A",
        applicable_when_conditions=frozenset({"af_recent_pci"}),
        forbidden_when_conditions=frozenset({"mechanical_heart_valve"}),
        avoid_when_pgx_phenotypes=(("CYP2C19", "PM"), ("CYP2C19", "IM")),
        monitoring_thresholds_es=(
            "Confirmar ventana post-stent con cardiología (triple terapia inicial ≤1–4 sem) antes de retirar AAS",
            "Verificar criterios ABC de dosis de Apixabán (2,5 mg c/12 h si ≥2: edad ≥80, peso ≤60 kg, Cr ≥1,5 mg/dL)",
        ),
    ),
    AtomicTherapeuticLine(
        line_id="line:af_pci:apixaban_ticagrelor",
        problem_key="prob:antithromb_af_pci",
        condition_id="af_recent_pci",
        condition_label_es="FA + ICP / Stent coronario (antitrombótico)",
        line_tier="1L_alt",
        line_label_es="Terapia doble (si CYP2C19 PM/IM): Apixabán + Ticagrelor (desescalar AAS)",
        required_inns=frozenset({"apixaban", "ticagrelor"}),
        replaces_pool_inns=_ANTITHROMB_TRIPLE_POOL,
        guideline_citation_es="ESC FA 2024 · CPIC Nivel A CYP2C19-Clopidogrel",
        evidence_grade_es="ESC Clase IIa · CPIC Nivel A",
        applicable_when_conditions=frozenset({"af_recent_pci"}),
        forbidden_when_conditions=frozenset({"mechanical_heart_valve"}),
        monitoring_thresholds_es=(
            "Vigilar signos de sangrado (mayor riesgo hemorrágico que clopidogrel) y disnea transitoria",
            "Evitar con inductores/inhibidores potentes de CYP3A4",
        ),
    ),
    AtomicTherapeuticLine(
        line_id="line:af_pci:rivaroxaban_clopidogrel",
        problem_key="prob:antithromb_af_pci",
        condition_id="af_recent_pci",
        condition_label_es="FA + ICP / Stent coronario (antitrombótico)",
        line_tier="2L",
        line_label_es="Terapia doble alternativa (PIONEER AF-PCI): Rivaroxabán + Clopidogrel",
        required_inns=frozenset({"rivaroxaban", "clopidogrel"}),
        replaces_pool_inns=_ANTITHROMB_TRIPLE_POOL,
        guideline_citation_es="ESC FA 2024 · PIONEER AF-PCI",
        evidence_grade_es="ESC Clase I · Nivel B",
        applicable_when_conditions=frozenset({"af_recent_pci"}),
        forbidden_when_conditions=frozenset({"mechanical_heart_valve"}),
        avoid_when_pgx_phenotypes=(("CYP2C19", "PM"),),
        monitoring_thresholds_es=("Confirmar dosis ajustada a TFGe (15 mg/día en combinación post-ICP) y función renal",),
    ),
    AtomicTherapeuticLine(
        line_id="line:mech_valve:warfarin_clopidogrel",
        problem_key="prob:antithromb_af_pci",
        condition_id="mechanical_heart_valve",
        condition_label_es="Prótesis valvular mecánica + ICP",
        line_tier="1L",
        line_label_es="Anticoagulación AVK obligatoria + Clopidogrel (sin ACOD por válvula mecánica)",
        required_inns=frozenset({"warfarin", "clopidogrel"}),
        replaces_pool_inns=_ANTITHROMB_TRIPLE_POOL,
        guideline_citation_es="ESC Valvulopatías · AHA/ACC (ACOD contraindicados en prótesis mecánica)",
        evidence_grade_es="ESC Clase I (válvula mecánica)",
        applicable_when_conditions=frozenset({"mechanical_heart_valve"}),
        requires_any_baseline_inns=frozenset({"clopidogrel", "prasugrel", "ticagrelor", "aspirin"}),
        monitoring_thresholds_es=("Control estrecho de INR en rango objetivo valvular + gastroprotección con pantoprazol",),
    ),
    # =========================================================================
    # 1b. IC-FEr sin SRAA posible (Hiperkalemia / Angioedema / ERC): Hidralazina + Dinitrato de Isosorbida
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:hfref:hydralazine_isdn",
        problem_key="prob:hfref_raas_alternative",
        condition_id="hfref_four_pillars",
        condition_label_es="IC-FEr (alternativa atómica cuando ARNI/IECA/ARA-II no son viables)",
        line_tier="2L",
        line_label_es="Asociación vasodilatadora validada en IC-FEr (A-HeFT / ESC): Hidralazina + Dinitrato de isosorbida",
        required_inns=frozenset({"hydralazine", "isosorbide dinitrate"}),
        replaces_pool_inns=frozenset(
            {"enalapril", "lisinopril", "ramipril", "perindopril", "captopril", "losartan", "valsartan", "candesartan", "sacubitril/valsartan"}
        ),
        guideline_citation_es="ESC Insuficiencia Cardíaca 2023 · AHA/ACC HF 2022 (Clase IIa · A-HeFT)",
        evidence_grade_es="ESC Clase IIa / AHA Clase I-IIa (asociación atómica, nunca monoterapia)",
        applicable_when_conditions=frozenset({"hfref_four_pillars"}),
        forbidden_when_conditions=frozenset({"cirrhosis_ascites", "portal_htn_variceal_prophylaxis"}),
        monitoring_thresholds_es=(
            "Verificar ausencia absoluta de inhibidores PDE5 (sildenafilo/tadalafilo/vardenafilo) por nitrato activo",
            "Vigilar presión arterial ortostática, cefalea y adherencia TID",
        ),
    ),
    # =========================================================================
    # 2. VIH TAR Completo + Coinfección VHB (Switch Atómico Multi-Fármaco pH-Independiente)
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:hiv:dtg_tdf_ftc",
        problem_key="prob:hiv_art_backbone",
        condition_id="hiv_art_chronic",
        condition_label_es="VIH (esquema TAR completo)",
        line_tier="1L",
        line_label_es="Esquema TAR 1.ª línea pH-independiente + cobertura VHB: Dolutegravir + TDF + Emtricitabina",
        required_inns=frozenset({"dolutegravir", "tenofovir disoproxil", "emtricitabine"}),
        replaces_pool_inns=_HIV_FULL_POOL,
        guideline_citation_es="OMS Consolidated HIV Guidelines · DHHS / EACS / GESIDA",
        evidence_grade_es="OMS / DHHS 1.ª línea (compatible con IBP y HBsAg+)",
        applicable_when_conditions=frozenset({"hiv_art_chronic", "hbv_chronic_coinfection"}),
        monitoring_thresholds_es=(
            "Conservar tenofovir (TDF/TAF) + FTC si HBsAg+; separar dolutegravir ≥2 h antes o ≥6 h después de cationes",
            "Controlar carga viral VIH a 4–8 semanas y creatinina/TFGe por TDF",
        ),
    ),
    AtomicTherapeuticLine(
        line_id="line:hiv:bic_ftc_taf",
        problem_key="prob:hiv_art_backbone",
        condition_id="hiv_art_chronic",
        condition_label_es="VIH (esquema TAR completo)",
        line_tier="1L",
        line_label_es="Esquema TAR 1.ª línea pH-independiente + menor carga renal/ósea + VHB: Bictegravir + FTC + TAF",
        required_inns=frozenset({"bictegravir", "emtricitabine", "tenofovir alafenamide"}),
        replaces_pool_inns=_HIV_FULL_POOL,
        guideline_citation_es="DHHS / EACS / GESIDA HIV Guidelines (BIC/FTC/TAF)",
        evidence_grade_es="DHHS / EACS 1.ª línea (compatible con IBP y HBsAg+)",
        applicable_when_conditions=frozenset({"hiv_art_chronic", "hbv_chronic_coinfection"}),
        monitoring_thresholds_es=(
            "Cobertura dual activa frente a VIH y VHB sin dependencia de pH gástrico",
            "Verificar ausencia de inductores potentes CYP3A4/UGT1A1 (rifampicina/carbamazepina)",
        ),
    ),
    AtomicTherapeuticLine(
        line_id="line:hiv:dtg_taf_ftc",
        problem_key="prob:hiv_art_backbone",
        condition_id="hiv_art_chronic",
        condition_label_es="VIH (esquema TAR completo)",
        line_tier="1L_alt",
        line_label_es="Esquema TAR pH-independiente + renal-ahorrador + VHB: Dolutegravir + TAF + Emtricitabina",
        required_inns=frozenset({"dolutegravir", "tenofovir alafenamide", "emtricitabine"}),
        replaces_pool_inns=_HIV_FULL_POOL,
        guideline_citation_es="DHHS / EACS HIV Guidelines (DTG + FTC/TAF)",
        evidence_grade_es="DHHS / EACS 1.ª línea (compatible con IBP y HBsAg+)",
        applicable_when_conditions=frozenset({"hiv_art_chronic", "hbv_chronic_coinfection"}),
        monitoring_thresholds_es=("Controlar carga viral VIH a 4–8 semanas; separar DTG de cationes polivalentes",),
    ),
    AtomicTherapeuticLine(
        line_id="line:hiv:dor_tdf_3tc",
        problem_key="prob:hiv_art_backbone",
        condition_id="hiv_art_chronic",
        condition_label_es="VIH (esquema TAR completo)",
        line_tier="2L",
        line_label_es="Esquema TAR NNRTI pH-independiente + VHB: Doravirina + TDF + Lamivudina",
        required_inns=frozenset({"doravirine", "tenofovir disoproxil", "lamivudine"}),
        replaces_pool_inns=_HIV_FULL_POOL,
        guideline_citation_es="DHHS / EACS HIV Guidelines (DOR/3TC/TDF)",
        evidence_grade_es="DHHS / EACS Alternativa recomendada",
        applicable_when_conditions=frozenset({"hiv_art_chronic", "hbv_chronic_coinfection"}),
        monitoring_thresholds_es=("Confirmar ausencia de mutaciones NNRTI previas y vigilar creatinina/TFGe",),
    ),
    AtomicTherapeuticLine(
        line_id="line:hiv:dtg_3tc_no_hbv",
        problem_key="prob:hiv_art_backbone",
        condition_id="hiv_art_chronic",
        condition_label_es="VIH (esquema TAR biterapia · SOLO HBsAg negativo)",
        line_tier="1L_alt",
        line_label_es="Biterapia pH-independiente (SOLO si HBsAg negativo): Dolutegravir + Lamivudina",
        required_inns=frozenset({"dolutegravir", "lamivudine"}),
        replaces_pool_inns=_HIV_FULL_POOL,
        guideline_citation_es="DHHS / EACS / GESIDA (requiere HBsAg negativo confirmado)",
        evidence_grade_es="DHHS / EACS 1.ª línea (PROHIBIDA en coinfección VHB)",
        applicable_when_conditions=frozenset({"hiv_art_chronic"}),
        forbidden_when_conditions=frozenset({"hbv_chronic_coinfection"}),
        monitoring_thresholds_es=("CONFIRMAR HBsAg negativo obligatorio antes de usar DTG/3TC (sin tenofovir hay riesgo de resistencia YMDD y brote VHB)",),
    ),
    # =========================================================================
    # 3. COVID-19 Alto Riesgo con Anclas CYP3A4 (Paxlovid -> Remdesivir IV 3d)
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:covid:remdesivir_3d",
        problem_key="prob:covid19_antiviral",
        condition_id="covid19_high_risk_outpatient",
        condition_label_es="COVID-19 alto riesgo (antiviral precoz)",
        line_tier="1L_alt",
        line_label_es="Antiviral precoz sin bloqueo CYP3A4: Remdesivir IV (3 días · preserva Tacrolimus/CNI)",
        required_inns=frozenset({"remdesivir"}),
        replaces_pool_inns=_COVID_POOL,
        guideline_citation_es="IDSA / NIH COVID-19 Guidelines · AST Transplant",
        evidence_grade_es="IDSA / NIH 1.ª línea alternativa en contraindicación DDI",
        applicable_when_conditions=frozenset({"covid19_high_risk_outpatient"}),
        monitoring_thresholds_es=("Transaminasas ALT/AST y creatinina basales; coordinar infusión IV de 3 días",),
    ),
    # =========================================================================
    # 4. Supresión Ácida / Gastroprotección (Separando Esofagitis C/D de ERGE Leve)
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:gi:pantoprazole",
        problem_key="prob:gastric_acid_control",
        condition_id="esophagitis_la_cd_barrett_ugib",
        condition_label_es="Supresión ácida / Gastroprotección",
        line_tier="1L",
        line_label_es="IBP de mínima inhibición CYP2C19: Pantoprazol (compatible con Clopidogrel)",
        required_inns=frozenset({"pantoprazole"}),
        replaces_pool_inns=_PPI_POOL,
        guideline_citation_es="ESC / ACC-AHA · ACG GERD · CPIC CYP2C19",
        evidence_grade_es="Clase I · Nivel A",
        requires_any_baseline_inns=_PPI_POOL,
        monitoring_thresholds_es=("Reevaluar duración e indicación de IBP según guía AGA 2022",),
    ),
    AtomicTherapeuticLine(
        line_id="line:gi:rabeprazole",
        problem_key="prob:gastric_acid_control",
        condition_id="esophagitis_la_cd_barrett_ugib",
        condition_label_es="Supresión ácida / Gastroprotección",
        line_tier="1L_alt",
        line_label_es="IBP de metabolismo predominantemente no enzimático: Rabeprazol",
        required_inns=frozenset({"rabeprazole"}),
        replaces_pool_inns=_PPI_POOL,
        guideline_citation_es="CPIC CYP2C19 (2021) · ACG GERD",
        evidence_grade_es="CPIC Nivel A (menor variabilidad CYP2C19)",
        requires_any_baseline_inns=_PPI_POOL,
        monitoring_thresholds_es=("Confirmar disponibilidad local y vigilar control sintomático",),
    ),
    AtomicTherapeuticLine(
        line_id="line:gi:famotidine_stepdown",
        problem_key="prob:gastric_acid_control",
        condition_id="gerd_mild_functional",
        condition_label_es="Supresión ácida leve / Gastroprotección (NO en esofagitis C/D)",
        line_tier="2L",
        line_label_es="Desescalada a antagonista H2 (sin CYP2C19): Famotidina (ajustada a TFGe)",
        required_inns=frozenset({"famotidine"}),
        replaces_pool_inns=_PPI_POOL,
        guideline_citation_es="AGA Deprescribing PPIs 2022 · ACG GERD",
        evidence_grade_es="AGA Alternativa (bloqueada en esofagitis C/D o Barrett)",
        forbidden_when_conditions=frozenset({"esophagitis_la_cd_barrett_ugib"}),
        requires_any_baseline_inns=_PPI_POOL,
        monitoring_thresholds_es=("Ajustar dosis si TFGe <50 mL/min; vigilar rebote ácido 2–4 semanas",),
    ),
    # =========================================================================
    # 5. Epilepsia en Shock Séptico BLEE / Interacción Carbapenémico-Valproato
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:epilepsy:levetiracetam_bridge",
        problem_key="prob:epilepsy_control",
        condition_id="septic_shock_esbl",
        condition_label_es="Control antiepiléptico en uso de Carbapenémico / UCI",
        line_tier="1L",
        line_label_es="Puente/relevo antiepiléptico IV de carga inmediata sin cruce con Meropenem: Levetiracetam",
        required_inns=frozenset({"levetiracetam"}),
        replaces_pool_inns=frozenset({"valproic acid"}),
        guideline_citation_es="IDSA AMR / MERINO · ILAE / Neurocritical Care",
        evidence_grade_es="1.ª línea puente UCI (0 interacción CYP/carbapenémicos)",
        requires_any_baseline_inns=frozenset({"valproic acid"}),
        monitoring_thresholds_es=(
            "Recordar que el desplome de ácido valproico persiste 7–14 días tras finalizar el carbapenémico",
            "Ajustar dosis de levetiracetam según TFGe/TRRC",
        ),
    ),
    AtomicTherapeuticLine(
        line_id="line:epilepsy:lacosamide_bridge",
        problem_key="prob:epilepsy_control",
        condition_id="septic_shock_esbl",
        condition_label_es="Control antiepiléptico en uso de Carbapenémico / UCI",
        line_tier="1L_alt",
        line_label_es="Puente/relevo antiepiléptico IV sin cruce con Meropenem: Lacosamida",
        required_inns=frozenset({"lacosamide"}),
        replaces_pool_inns=frozenset({"valproic acid"}),
        guideline_citation_es="ILAE / Neurocritical Care · FDA Vimpat SPL",
        evidence_grade_es="Alternativa de carga rápida IV (vigilar intervalo PR)",
        requires_any_baseline_inns=frozenset({"valproic acid"}),
        monitoring_thresholds_es=("Realizar ECG basal (vigilar bloqueo AV / intervalo PR) y ajuste renal si TFGe <30",),
    ),
    # =========================================================================
    # 6. Litio + Tiazida (Relevo Antihipertensivo Neutro)
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:lithium_htn:amlodipine",
        problem_key="prob:htn_with_lithium",
        condition_id="bipolar_lithium",
        condition_label_es="Control de PA sin retención tubular de Litio",
        line_tier="1L",
        line_label_es="Sustituir tiazida por Amlodipino (0 elevación de litemia)",
        required_inns=frozenset({"amlodipine"}),
        replaces_pool_inns=_LITHIUM_HTN_POOL,
        guideline_citation_es="ESC Hipertensión 2024 · CANMAT Bipolar · EXTRIP",
        evidence_grade_es="ESC Clase I · Sin interacción PK sobre litio",
        applicable_when_conditions=frozenset({"bipolar_lithium"}),
        requires_any_baseline_inns=_LITHIUM_HTN_POOL,
        monitoring_thresholds_es=("Controlar litemia, creatinina/TFGe y clínica neurológica (criterios EXTRIP si LRA)",),
    ),
    # =========================================================================
    # 7. DM2 en ERC grave / Acidosis / NPO (Puente seguro)
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:dm2_hosp:insulin_glargine",
        problem_key="prob:dm2_glycemic",
        condition_id="dka_euglycemic_sglt2i",
        condition_label_es="Control glucémico hospitalario / NPO / Acidosis",
        line_tier="1L",
        line_label_es="Puente glucémico hospitalario sin acidosis láctica ni euCAD: Insulina glargina supervisada",
        required_inns=frozenset({"insulin glargine"}),
        replaces_pool_inns=frozenset({"empagliflozin", "dapagliflozin", "metformin", "glibenclamide", "glimepiride", "gliclazide"}),
        guideline_citation_es="ADA Standards of Care 2026 · KDIGO 2024",
        evidence_grade_es="ADA Grado A (entorno hospitalario/NPO/acidosis)",
        applicable_when_conditions=frozenset({"dka_euglycemic_sglt2i"}),
        monitoring_thresholds_es=(
            "Pausar iSGLT2 ≥3–4 d pre-cirugía o de inmediato en NPO/acidosis",
            "Asegurar K+ ≥3,3–3,5 mEq/L antes de insulina IV y añadir dextrosa si glucemia <200–250 mg/dL en euCAD",
        ),
    ),
    AtomicTherapeuticLine(
        line_id="line:dm2_ckd:linagliptin",
        problem_key="prob:dm2_glycemic",
        condition_id="dka_euglycemic_sglt2i",
        condition_label_es="Control glucémico oral en ERC grave sin ajuste renal",
        line_tier="2L",
        line_label_es="Alternativa oral de eliminación biliar (0 ajuste en ERC/HD): Linagliptina",
        required_inns=frozenset({"linagliptin"}),
        replaces_pool_inns=frozenset({"metformin", "glibenclamide", "glimepiride", "gliclazide"}),
        guideline_citation_es="ADA Standards of Care 2026 · KDIGO 2024",
        evidence_grade_es="ADA / KDIGO Nivel A (vía oral; no en NPO)",
        requires_any_baseline_inns=frozenset({"metformin", "glibenclamide", "glimepiride", "gliclazide"}),
        monitoring_thresholds_es=("Confirmar tolerancia vía oral y ausencia de GLP-1 concomitante",),
    ),
    # =========================================================================
    # 8. H. pylori sin Claritromicina (Cuádruple Terapia con Bismuto · Maastricht VI)
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:hpylori:bismuth_quadruple_doxy",
        problem_key="prob:h_pylori_regimen",
        condition_id="h_pylori_active_eradication",
        condition_label_es="Erradicación de H. pylori sin Claritromicina (CYP3A4 / QT)",
        line_tier="1L",
        line_label_es="Terapia cuádruple con Bismuto (sin inhibición CYP3A4 ni QT): Pantoprazol + Bismuto + Metronidazol + Doxiciclina",
        required_inns=frozenset({"pantoprazole", "bismuth subcitrate", "metronidazole", "doxycycline"}),
        replaces_pool_inns=frozenset({"omeprazole", "esomeprazole", "pantoprazole", "clarithromycin", "amoxicillin"}),
        guideline_citation_es="Consenso Maastricht VI / ACG H. pylori 2024",
        evidence_grade_es="Maastricht VI / ACG 1.ª línea (evita claritromicina)",
        applicable_when_conditions=frozenset({"h_pylori_active_eradication"}),
        requires_any_baseline_inns=frozenset({"clarithromycin"}),
        monitoring_thresholds_es=(
            "Evitar alcohol con metronidazol y vigilar fotosensibilidad / separación de cationes con doxiciclina",
            "Confirmar erradicación ≥4 semanas tras finalizar (test de aliento o antígeno fecal)",
        ),
    ),
    # =========================================================================
    # 9. ITU no complicada con Metotrexato (Sin Cotrimoxazol)
    # =========================================================================
    AtomicTherapeuticLine(
        line_id="line:uti_mtx:fosfomycin",
        problem_key="prob:uti_with_mtx",
        condition_id="autoimmune_dmard_mtx",
        condition_label_es="Alternativa urinaria compatible con Metotrexato semanal",
        line_tier="1L",
        line_label_es="Sustituir Cotrimoxazol (TMP/SMX) por Fosfomicina monodosis (0 antagonismo de folatos)",
        required_inns=frozenset({"fosfomycin"}),
        replaces_pool_inns=frozenset({"trimethoprim", "sulfamethoxazole"}),
        guideline_citation_es="IDSA ITU / OMS AWaRe · ACR Metotrexato",
        evidence_grade_es="IDSA / OMS 1.ª línea en cistitis no complicada",
        applicable_when_conditions=frozenset({"autoimmune_dmard_mtx"}),
        requires_any_baseline_inns=frozenset({"trimethoprim", "sulfamethoxazole"}),
        monitoring_thresholds_es=(
            "Ante exposición previa MTX + cotrimoxazol con citopenia/mucositis, valorar rescate inmediato con Leucovorina IV sin esperar nivel sérico de MTX",
        ),
    ),
    AtomicTherapeuticLine(
        line_id="line:uti_mtx:cephalexin",
        problem_key="prob:uti_with_mtx",
        condition_id="autoimmune_dmard_mtx",
        condition_label_es="Alternativa urinaria compatible con Metotrexato semanal",
        line_tier="2L",
        line_label_es="Sustituir Cotrimoxazol (TMP/SMX) por Cefalexina (sin bloqueo de folatos)",
        required_inns=frozenset({"cephalexin"}),
        replaces_pool_inns=frozenset({"trimethoprim", "sulfamethoxazole"}),
        guideline_citation_es="OMS AWaRe · Guías ITU comunitaria",
        evidence_grade_es="Alternativa segura en alergia/indisponibilidad de fosfomicina",
        applicable_when_conditions=frozenset({"autoimmune_dmard_mtx"}),
        requires_any_baseline_inns=frozenset({"trimethoprim", "sulfamethoxazole"}),
        monitoring_thresholds_es=("Confirmar ausencia de alergia grave a betalactámicos y ajustar en ERC grave",),
    ),
)

ALL_ATOMIC_LINE_INNS: frozenset[str] = frozenset(
    inn
    for line in ATOMIC_THERAPEUTIC_LINES
    for inn in (line.required_inns | line.replaces_pool_inns)
)


def gather_ebm_and_ddi_structured_candidates(
    source_inn_en: str,
    active_inns: set[str],
    guideline_ids: list[str] | None = None,
) -> list[tuple[str, str, str]]:
    """Harvest previously disconnected structured MBE alternatives (`EXPLORATORY_ALTERNATIVES_BY_GUIDELINE`
    & `CURATED_DDI_MAP.structured_alternatives`) for a source drug in O(1) — zero orphans!

    SAFETY INVARIANT:
    - Only harvests `CURATED_DDI_MAP.structured_alternatives` explicitly targeting `source_inn_en`
      (never attaches the partner drug's replacement onto `source_inn_en`).
    - Only harvests `EXPLORATORY_ALTERNATIVES_BY_GUIDELINE` entries that explicitly declare
      `source_inn_en in opt.replaces_inns_en` (never cross-swaps broad guideline add-on pillars
      such as SGLT2i/GLP-1 RA or anticoagulants as 1-for-1 substitutes for unrelated classes).
    """
    src = (source_inn_en or "").strip().lower()
    src_obj = DRUG_BY_INN_EN.get(src)
    src_es_low = (src_obj.inn_es.split(" (")[0].strip().lower() if src_obj else src)
    out: list[tuple[str, str, str]] = []
    seen: set[str] = {src} | set(active_inns)

    # 1. Curated DDI structured alternatives (e.g., Paxlovid+Tacrolimus -> Remdesivir!)
    for partner in active_inns:
        if partner == src:
            continue
        ddi = CURATED_DDI_MAP.get(tuple(sorted([src, partner])))
        if not ddi or not ddi.structured_alternatives:
            continue
        for alt in ddi.structured_alternatives:
            target_inn = (alt.get("target_drug_inn_en") or "").strip().lower()
            target_es = (alt.get("target_drug_es") or "").strip().lower()
            if target_inn and target_inn != src:
                continue
            if not target_inn and target_es and src_es_low not in target_es and src not in target_es:
                continue
            rep = (alt.get("replacement_drug_inn_en") or "").strip().lower()
            if rep and rep not in seen and rep in DRUG_BY_INN_EN:
                t_rep = infer_mechanistic_tensor(rep)
                if t_rep.therapeutic_entity_role == "standalone_active" and t_rep.substitute_policy != "never_suggest_auto":
                    seen.add(rep)
                    out.append((rep, alt.get("label_es") or f"Alternativa DDI curada: {rep}", ddi.source))

    # 2. Exploratory MBE direct replacement entries (MUST explicitly list `src` in `replaces_inns_en`)
    for gid in guideline_ids or []:
        for opt in EXPLORATORY_ALTERNATIVES_BY_GUIDELINE.get(gid, ()):
            if not opt.replaces_inns_en or src not in opt.replaces_inns_en:
                continue
            if opt.relevant_when_inns and src not in opt.relevant_when_inns and not (active_inns & set(opt.relevant_when_inns)):
                continue
            for ex_inn in opt.example_inns_en:
                ex_low = ex_inn.strip().lower()
                if ex_low in seen or ex_low not in DRUG_BY_INN_EN:
                    continue
                t_ex = infer_mechanistic_tensor(ex_low)
                if t_ex.therapeutic_entity_role != "standalone_active" or t_ex.substitute_policy == "never_suggest_auto":
                    continue
                seen.add(ex_low)
                out.append((ex_low, f"{opt.drug_or_class_es} ({opt.evidence_grade_es})", opt.evidence_grade_es))

    return out[:8]
