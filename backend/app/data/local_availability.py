"""Unified Multilevel Local Availability & Route-Setting Compatibility Engine (Ola 3 · v2.35.0).

Single source of truth for local formulary availability across:
1. Declarative 7-country LATAM & Spain matrix (`local_availability_matrix.json`, 267 core INNs
   for CO, CL, MX, PE, AR, ES, BR, with formulation & route distinctions).
2. All 34 countries in `COUNTRY_HEALTH_SYSTEMS` (`REGIONAL_CLASS_ACCESS_DEFAULTS` + overrides).
3. Live AEMPS CIMA `psum` supply-shortage signals for Spain (`ES`).
4. Browser-persisted `LocalFormularyOverlay` (0% PHI: hospital/clinic unavailable or preferred INNs).
5. Deterministic `RouteDeliveryClass` & `setting_compatibility` (strictly blocks `iv_im_hospital`
   candidates in `outpatient` care settings).

GOVERNANCE:
- 100% Clean-Room, No-SaMD & 0% PHI.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from app.data.country_health_systems import (
    REGIONAL_CLASS_ACCESS_DEFAULTS,
    AccessTier,
    get_country_formulary_short,
    get_country_health_system,
)
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.mechanistic_tensor import infer_mechanistic_tensor
from app.schemas import CareSetting

LocalAvailabilityLevelCode = Literal[
    "public_formulary_universal",
    "public_formulary_prior_auth",
    "hospital_restricted",
    "market_retail_private",
    "high_cost_special_program",
    "supply_shortage_active",
    "not_available",
]

RouteDeliveryClass = Literal[
    "oral_standard",
    "oral_or_iv",
    "iv_im_hospital",
    "subcutaneous_self",
    "inhaled_respiratory",
    "topical_local",
]

ORDERED_AVAILABILITY_LEVELS: tuple[LocalAvailabilityLevelCode, ...] = (
    "public_formulary_universal",
    "public_formulary_prior_auth",
    "hospital_restricted",
    "market_retail_private",
    "high_cost_special_program",
    "supply_shortage_active",
    "not_available",
)

AVAILABILITY_LEVEL_RANK: dict[LocalAvailabilityLevelCode, int] = {
    lvl: idx for idx, lvl in enumerate(ORDERED_AVAILABILITY_LEVELS)
}

AVAILABILITY_LEVEL_SCORE: dict[LocalAvailabilityLevelCode, float] = {
    "public_formulary_universal": 1.00,
    "public_formulary_prior_auth": 0.76,
    "hospital_restricted": 0.68,  # demoted to 0.12 in outpatient!
    "market_retail_private": 0.58,
    "high_cost_special_program": 0.50,
    "supply_shortage_active": 0.12,
    "not_available": 0.00,
}

AVAILABILITY_LEVEL_LABEL_ES: dict[LocalAvailabilityLevelCode, str] = {
    "public_formulary_universal": "Acceso público amplio",
    "public_formulary_prior_auth": "Visado / autorización previa",
    "hospital_restricted": "Uso hospitalario / restringido",
    "market_retail_private": "Mercado privado / cobertura variable",
    "high_cost_special_program": "Programa especial / alto costo",
    "supply_shortage_active": "Desabastecimiento activo",
    "not_available": "No disponible localmente",
}

ROUTE_DELIVERY_LABEL_ES: dict[RouteDeliveryClass, str] = {
    "oral_standard": "Vía oral ambulatoria",
    "oral_or_iv": "Vía oral o parenteral (IV)",
    "iv_im_hospital": "Parenteral IV/IM hospitalaria",
    "subcutaneous_self": "Subcutánea autoadministrable",
    "inhaled_respiratory": "Vía inhalatoria",
    "topical_local": "Uso tópico / local",
}

_LEGACY_TIER_TO_MULTILEVEL: dict[AccessTier, LocalAvailabilityLevelCode] = {
    "universal_public": "public_formulary_universal",
    "criteria_prior_auth": "public_formulary_prior_auth",
    "specialist_program": "high_cost_special_program",
    "private_variable": "market_retail_private",
}

_MULTILEVEL_TO_LEGACY_TIER: dict[LocalAvailabilityLevelCode, AccessTier | Literal["excluded"]] = {
    "public_formulary_universal": "universal_public",
    "public_formulary_prior_auth": "criteria_prior_auth",
    "hospital_restricted": "specialist_program",
    "market_retail_private": "private_variable",
    "high_cost_special_program": "specialist_program",
    "supply_shortage_active": "private_variable",
    "not_available": "excluded",
}

# Country-specific management pathways shown in 3-Corner Pareto Corner A
COUNTRY_ACCESS_MANAGEMENT_PATH_ES: dict[str, str] = {
    "CO": "gestión MIPRES / comité técnico-científico (PBS)",
    "CL": "gestión GES / Ley Ricarte Soto / comité de farmacia CENABAST",
    "MX": "autorización fuera de cuadro básico CNIS / IMSS-ISSSTE",
    "PE": "solicitud comité farmacoterapéutico fuera de PNUME (EsSalud/MINSA)",
    "AR": "trámite de excepción PMO / PAMI / obra social",
    "ES": "visado de inspección SNS / uso hospitalario AEMPS",
    "BR": "protocolo PCDT / componente especializado CEAF (SUS/RENAME)",
}

# Extra hospital-only parenteral INNs beyond the 267-drug JSON matrix (strictly parenteral-only drugs;
# v2.46.0 P0: removed dual-route/oral OTC/ophthalmic drugs: phenylephrine, acetylcysteine, cefuroxime,
# nicardipine, cyclophosphamide, sodium bicarbonate, calcium gluconate, polymyxin b, tocilizumab, naloxone, diazepam, lorazepam!)
_EXTRA_IV_IM_HOSPITAL_INNS: frozenset[str] = frozenset(
    {
        "aztreonam", "cefoxitin", "cefotaxime", "ceftaroline", "cefiderocol",
        "meropenem/vaborbactam", "imipenem/cilastatin", "tigecycline", "colistin",
        "dalbavancin", "oritavancin", "anidulafungin", "liposomal amphotericin b",
        "ganciclovir", "foscarnet", "cidofovir", "dobutamine", "dopamine", "vasopressin",
        "milrinone", "levosimendan", "clevidipine", "adenosine",
        "propofol", "dexmedetomidine", "etomidate", "ketamine", "rocuronium", "vecuronium",
        "cisatracurium", "succinylcholine", "sugammadex", "protamine", "idarucizumab",
        "andexanet alfa", "flumazenil", "mesna",
        "cisplatin", "carboplatin", "oxaliplatin", "paclitaxel", "docetaxel", "doxorubicin",
        "epirubicin", "ifosfamide", "gemcitabine", "pemetrexed",
        "irinotecan", "vincristine", "vinblastine", "rituximab", "trastuzumab", "bevacizumab",
        "pembrolizumab", "nivolumab", "atezolizumab", "durvalumab", "infliximab",
        "ocrelizumab", "natalizumab", "alemtuzumab", "alteplase", "tenecteplase", "streptokinase",
        "magnesium sulfate", "calcium chloride",
        "fosphenytoin",
        "argatroban",
    }
)
# Dual-route drugs available BOTH orally (outpatient) and IV/IM (hospital/NPO)
_EXTRA_ORAL_OR_IV_INNS: frozenset[str] = frozenset(
    {
        "diazepam", "lorazepam", "furosemide", "cefuroxime", "nicardipine",
        "cyclophosphamide", "sodium bicarbonate", "calcium gluconate",
    }
)
# Systemic oral drugs whose WHO ATC prefix (D01BA, S01EC, J01DD, R05CB, R01BA, A02BX) would otherwise misclassify them
_ORAL_STANDARD_OVERRIDE_INNS: frozenset[str] = frozenset(
    {
        "phenylephrine", "pseudoephedrine", "acetylcysteine",
        "griseofulvin", "terbinafine", "acetazolamide",
        "cefixime", "cefpodoxime", "ceftibuten", "cefdinir", "cefditoren",
        "sucralfate", "lactulose", "sodium alginate", "nitroglycerin", "calcium folinate",
    }
)
# Topical / intranasal / transdermal / local drugs (including lidocaine patches & ophthalmic polymyxin b)
_TOPICAL_LOCAL_OVERRIDE_INNS: frozenset[str] = frozenset(
    {
        "azelastine", "oxymetazoline", "xylometazoline", "naphazoline",
        "mometasone", "polymyxin b", "lidocaine", "capsaicin", "naloxone",
    }
)
_EXTRA_SUBCUTANEOUS_INNS: frozenset[str] = frozenset(
    {
        "insulin degludec", "insulin detemir", "insulin glulisine", "dalteparin", "tinzaparin",
        "nadroparin", "adalimumab", "etanercept", "certolizumab", "golimumab", "secukinumab",
        "ustekinumab", "dupilumab", "omalizumab", "mepolizumab", "benralizumab", "evolocumab",
        "alirocumab", "inclisiran", "teriparatide", "romosozumab", "erenumab", "fremanezumab",
        "galcanezumab", "filgrastim", "pegfilgrastim", "epoetin alfa", "darbepoetin alfa",
        "octreotide", "lanreotide", "sumatriptan", "exenatide",
        "anakinra", "tocilizumab", "tezepelumab", "burosumab",
    }
)
_EXTRA_INHALED_INNS: frozenset[str] = frozenset(
    {
        "terbutaline", "fenoterol", "ciclesonide", "aclidinium", "indacaterol", "olodaterol",
        "arformoterol", "budesonide/formoterol", "fluticasone/salmeterol", "fluticasone/vilanterol",
        "tiotropium/olodaterol", "umeclidinium/vilanterol", "beclometasone/formoterol",
        "dornase alfa", "tobramycin",
    }
)


@dataclass(frozen=True)
class LocalAvailabilityResult:
    """Unified country × care-setting × formulation availability evaluation."""

    inn_en: str
    country_iso2: str
    formulary_short: str
    level: LocalAvailabilityLevelCode
    score: float
    badge_es: str
    route_delivery_class: RouteDeliveryClass
    route_label_es: str
    setting_compatible: bool
    setting_incompatibility_reason_es: str | None = None
    formulation_note_es: str | None = None
    management_pathway_es: str | None = None
    is_cima_shortage: bool = False
    is_user_formulary_excluded: bool = False
    is_user_formulary_preferred: bool = False
    is_user_formulary_stocked: bool = False
    is_outside_strict_whitelist: bool = False
    source_kind: Literal[
        "user_overlay_excluded",
        "cima_psum_live_shortage",
        "user_overlay_preferred",
        "user_overlay_stocked",
        "user_overlay_outside_whitelist",
        "matrix_7_countries",
        "health_system_34_countries",
        "mechanistic_tier_fallback",
    ] = "health_system_34_countries"

    @property
    def legacy_access_tier(self) -> AccessTier | Literal["excluded"]:
        return _MULTILEVEL_TO_LEGACY_TIER[self.level]


@lru_cache(maxsize=1)
def load_local_availability_matrix() -> dict[str, Any]:
    """Load the declarative 7-country LATAM & Spain availability matrix JSON once."""
    p = Path(__file__).resolve().parent / "local_availability_matrix.json"
    with p.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def classify_route_delivery_class(inn_en: str) -> RouteDeliveryClass:
    """Deterministic delivery-route classification covering all 1,170 INNs (267 matrix + 110+ curated + ATC priors)."""
    inn = (inn_en or "").strip().lower()
    if inn in _ORAL_STANDARD_OVERRIDE_INNS:
        return "oral_standard"
    if inn in _EXTRA_ORAL_OR_IV_INNS:
        return "oral_or_iv"
    if inn in _TOPICAL_LOCAL_OVERRIDE_INNS:
        return "topical_local"

    matrix_drugs = load_local_availability_matrix().get("drugs", {})
    if inn in matrix_drugs:
        rc = matrix_drugs[inn].get("route_delivery_class")
        if rc in ROUTE_DELIVERY_LABEL_ES:
            return rc

    if inn in _EXTRA_IV_IM_HOSPITAL_INNS:
        return "iv_im_hospital"
    if inn in _EXTRA_SUBCUTANEOUS_INNS:
        return "subcutaneous_self"
    if inn in _EXTRA_INHALED_INNS:
        return "inhaled_respiratory"

    t = infer_mechanistic_tensor(inn)
    if t.is_local_non_systemic:
        return "topical_local"

    entry = DRUG_BY_INN_EN.get(inn)
    atc = (entry.atc_code or "").upper() if entry else ""
    if atc.startswith(("D0", "S01", "S02", "S03", "R01AA", "R01AC", "R01AD", "R01AX", "G01")):
        return "topical_local"
    if atc.startswith(("R03AC", "R03AK", "R03AL", "R03BA", "R03BB")):
        return "inhaled_respiratory"
    if atc.startswith(("A10AB", "A10AC", "A10AD", "A10AE", "B01AB")):
        return "subcutaneous_self"
    if atc.startswith(("J01DH", "J01GB", "J01XA", "J01DD", "J01DE", "J02AX", "B05", "N01A", "M03AC", "C01CA", "L01XA", "L01CD", "L01DB", "L01F")):
        return "iv_im_hospital"
    if "iv" in t.route_f_sys and "oral" not in t.route_f_sys and "topical" not in t.route_f_sys and "transdermal" not in t.route_f_sys:
        return "iv_im_hospital"
    if "iv" in t.route_f_sys and "oral" in t.route_f_sys:
        return "oral_or_iv"
    return "oral_standard"


def is_route_compatible_with_setting(
    route_class: RouteDeliveryClass,
    care_setting: CareSetting = "outpatient",
    nutritional_flags: list[str] | None = None,
) -> tuple[bool, str | None]:
    """Enforce route × care-setting compatibility (blocks IV-hospital-only swaps in outpatient!)."""
    nutr = set(nutritional_flags or [])
    if route_class == "iv_im_hospital" and care_setting == "outpatient":
        return (
            False,
            "Vía parenteral IV/IM de uso hospitalario: no intercambiable directamente en receta ambulatoria sin centro de infusión/internación.",
        )
    if route_class == "oral_standard" and "npo_fasting" in nutr and care_setting in ("hospital_ward", "icu", "emergency_ed"):
        return (
            False,
            "Vía exclusivamente oral en paciente en ayuno absoluto (NPO): requiere vía alternativa IV/SC o confirmar tolerancia oral.",
        )
    return True, None


def get_country_access_management_path_es(country_iso2: str) -> str:
    iso = (country_iso2 or "CL").strip().upper()
    return COUNTRY_ACCESS_MANAGEMENT_PATH_ES.get(
        iso,
        f"gestión de autorización previa / comité farmacoterapéutico local ({iso})",
    )


def resolve_multilevel_availability(
    inn_en: str,
    country_iso2: str,
    care_setting: CareSetting = "outpatient",
    *,
    excluded_inns: set[str] | None = None,
    preferred_local_inns: set[str] | None = None,
    stocked_inns: set[str] | None = None,
    strict_arsenal_whitelist: bool = False,
    institution_label_es: str | None = None,
    cima_shortage_inns: set[str] | None = None,
    nutritional_flags: list[str] | None = None,
    formulary_class_key: str | None = None,
) -> LocalAvailabilityResult:
    """Resolve unified 7-level local availability for any INN, country (34), care setting, CIMA psum & local overlay."""
    inn = (inn_en or "").strip().lower()
    iso = (country_iso2 or "CL").strip().upper()
    hs = get_country_health_system(iso)
    f_short = get_country_formulary_short(iso, hs.country_name_es if hs else iso)
    inst_tag = (institution_label_es or "").strip() or f_short
    mgmt_path = get_country_access_management_path_es(iso)

    route_cls = classify_route_delivery_class(inn)
    route_lbl = ROUTE_DELIVERY_LABEL_ES[route_cls]
    setting_ok, setting_reason = is_route_compatible_with_setting(route_cls, care_setting, nutritional_flags)

    matrix_drugs = load_local_availability_matrix().get("drugs", {})
    m_entry = matrix_drugs.get(inn)
    form_note = m_entry.get("formulation_note_es") if isinstance(m_entry, dict) else None

    # Precedence 1: Explicit exclusion or user LocalFormularyOverlay unavailable list
    if excluded_inns and inn in excluded_inns:
        return LocalAvailabilityResult(
            inn_en=inn,
            country_iso2=iso,
            formulary_short=f_short,
            level="not_available",
            score=0.0,
            badge_es="Excluido / no disponible en tu centro",
            route_delivery_class=route_cls,
            route_label_es=route_lbl,
            setting_compatible=setting_ok,
            setting_incompatibility_reason_es=setting_reason,
            formulation_note_es=form_note,
            management_pathway_es=mgmt_path,
            is_user_formulary_excluded=True,
            source_kind="user_overlay_excluded",
        )

    # Precedence 2: Live AEMPS CIMA `psum` supply shortage in Spain (`ES`)
    if iso == "ES" and cima_shortage_inns and inn in cima_shortage_inns:
        return LocalAvailabilityResult(
            inn_en=inn,
            country_iso2=iso,
            formulary_short=f_short,
            level="supply_shortage_active",
            score=AVAILABILITY_LEVEL_SCORE["supply_shortage_active"],
            badge_es=f"Desabastecimiento activo CIMA (psum) · {f_short}",
            route_delivery_class=route_cls,
            route_label_es=route_lbl,
            setting_compatible=setting_ok,
            setting_incompatibility_reason_es=setting_reason,
            formulation_note_es=form_note,
            management_pathway_es="verificar suministro alternativo en CIMA AEMPS o farmacia hospitalaria",
            is_cima_shortage=True,
            source_kind="cima_psum_live_shortage",
        )

    # Precedence 3: User LocalFormularyOverlay confirmed preferred / in-stock drug
    if preferred_local_inns and inn in preferred_local_inns:
        sc = 0.96 if setting_ok else 0.15
        pref_badge = (
            f"Preferente en petitorio ({inst_tag})"
            if institution_label_es and institution_label_es.strip()
            else f"Disponible en tu petitorio local · {f_short}"
        )
        return LocalAvailabilityResult(
            inn_en=inn,
            country_iso2=iso,
            formulary_short=f_short,
            level="public_formulary_universal" if setting_ok else "hospital_restricted",
            score=sc,
            badge_es=pref_badge,
            route_delivery_class=route_cls,
            route_label_es=route_lbl,
            setting_compatible=setting_ok,
            setting_incompatibility_reason_es=setting_reason,
            formulation_note_es=form_note,
            management_pathway_es=mgmt_path,
            is_user_formulary_preferred=True,
            is_user_formulary_stocked=bool(stocked_inns and inn in stocked_inns),
            source_kind="user_overlay_preferred",
        )

    # Precedence 3b: Institutional Stock Overlay (0% PHI — NEVER weakens safety gates G1–G3/G5!)
    if stocked_inns:
        if inn in stocked_inns:
            sc = 0.92 if setting_ok else 0.14
            return LocalAvailabilityResult(
                inn_en=inn,
                country_iso2=iso,
                formulary_short=f_short,
                level="public_formulary_universal" if setting_ok else "hospital_restricted",
                score=sc,
                badge_es=f"En stock institucional · {inst_tag}",
                route_delivery_class=route_cls,
                route_label_es=route_lbl,
                setting_compatible=setting_ok,
                setting_incompatibility_reason_es=setting_reason,
                formulation_note_es=form_note,
                management_pathway_es=mgmt_path,
                is_user_formulary_stocked=True,
                source_kind="user_overlay_stocked",
            )
        if strict_arsenal_whitelist:
            return LocalAvailabilityResult(
                inn_en=inn,
                country_iso2=iso,
                formulary_short=f_short,
                level="not_available",
                score=0.0,
                badge_es=f"Fuera de stock institucional ({inst_tag}) · Estándar MBE",
                route_delivery_class=route_cls,
                route_label_es=route_lbl,
                setting_compatible=setting_ok,
                setting_incompatibility_reason_es=setting_reason,
                formulation_note_es=form_note,
                management_pathway_es=(
                    f"Estándar MBE fuera del arsenal cargado ({inst_tag}): "
                    f"requiere compra especial o autorización del comité de farmacia."
                ),
                is_outside_strict_whitelist=True,
                source_kind="user_overlay_outside_whitelist",
            )

    # Precedence 4: Exact 7-country declarative matrix (CO, CL, MX, PE, AR, ES, BR)
    level: LocalAvailabilityLevelCode
    src_kind: LocalAvailabilityResult.__annotations__["source_kind"] = "health_system_34_countries"  # type: ignore[assignment]
    if isinstance(m_entry, dict) and iso in (m_entry.get("countries") or {}):
        raw_lvl = m_entry["countries"][iso]
        level = raw_lvl if raw_lvl in AVAILABILITY_LEVEL_SCORE else "public_formulary_prior_auth"
        src_kind = "matrix_7_countries"
    elif hs is not None and formulary_class_key is not None:
        if hs.formulary_access_overrides and formulary_class_key in hs.formulary_access_overrides:
            legacy = hs.formulary_access_overrides[formulary_class_key]
        else:
            legacy = REGIONAL_CLASS_ACCESS_DEFAULTS.get(hs.regional_block, {}).get(
                formulary_class_key, "criteria_prior_auth"
            )
        level = _LEGACY_TIER_TO_MULTILEVEL[legacy]
        src_kind = "health_system_34_countries"
    else:
        t_mech = infer_mechanistic_tensor(inn)
        if route_cls == "iv_im_hospital":
            level = "hospital_restricted"
        elif t_mech.formulary_maturity_tier == "universal":
            level = "public_formulary_universal"
        elif t_mech.formulary_maturity_tier == "restricted":
            level = "high_cost_special_program" if care_setting in ("hospital_ward", "icu", "emergency_ed") else "market_retail_private"
        else:
            level = "public_formulary_prior_auth"
        src_kind = "mechanistic_tier_fallback"

    score = AVAILABILITY_LEVEL_SCORE[level]
    # Demote hospital_restricted or iv_im_hospital when care_setting is outpatient
    if not setting_ok:
        score = min(score, 0.12)
        if level not in ("not_available", "supply_shortage_active"):
            level = "hospital_restricted"
    elif level == "hospital_restricted" and care_setting in ("hospital_ward", "icu", "emergency_ed"):
        score = 0.86  # Well-accessible inside inpatient/ICU/ED!
    elif level == "hospital_restricted" and care_setting == "outpatient":
        score = 0.15

    badge = f"{AVAILABILITY_LEVEL_LABEL_ES[level]} · {f_short}"
    return LocalAvailabilityResult(
        inn_en=inn,
        country_iso2=iso,
        formulary_short=f_short,
        level=level,
        score=round(score, 3),
        badge_es=badge,
        route_delivery_class=route_cls,
        route_label_es=route_lbl,
        setting_compatible=setting_ok,
        setting_incompatibility_reason_es=setting_reason,
        formulation_note_es=form_note,
        management_pathway_es=mgmt_path,
        source_kind=src_kind,
    )
