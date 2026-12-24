"""Declarative Wave Pack Registry & Auto-Discovery Loader (v2.11.1+ Fase 0).

Eliminates the 10-hub manual wiring bottleneck for Waves 4+:
- Auto-discovers declarative JSON wave packs in `backend/app/data/waves/wave_*/manifest.json`.
- Validates every drug, FDC combo, DDI, and Tier-1 posology spec strictly via Pydantic v2.
- Enforces `"review_status": "approved"` so scaffolded drafts (`needs_md_review`) can NEVER
  accidentally boot into production.
- Legacy packs (`v105`–`v2110`) remain untouched; Waves 4+ drop cleanly into a single folder!
"""

from __future__ import annotations

from dataclasses import dataclass, replace as _dc_replace
from functools import lru_cache
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


WAVES_DIR = Path(__file__).resolve().parent / "waves"

LicenseClass = Literal["public_domain_spl_cc0", "risp_public_smpc", "citation_only_original_synthesis"]
ReviewStatus = Literal["approved", "needs_md_review"]


class WaveEnzymeRole(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enzyme: str
    role: Literal["substrate", "inhibitor", "inducer"]
    strength: Literal["strong", "moderate", "weak", "sensitive", "major", "minor"]
    is_prodrug_activation: bool = False
    note_es: str = ""


class WaveCpicPairSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    gene: str
    cpic_level: Literal["A", "A/B", "B", "FDA/AEMPS PGx", "EMA/AEMPS"] = "A"
    clinical_severity: Literal["fatal_toxicity", "high_impact", "moderate"] = "high_impact"
    guideline_name: str
    guideline_url: str
    risk_by_phenotype: dict[str, Literal["efficacy_loss", "increased_exposure", "normal", "variable"]]
    actionable_phenotypes: list[str]
    patient_note_efficacy_es: str = ""
    patient_note_exposure_es: str = ""
    clinical_summary_es: str


class WaveTypicalRegimen(BaseModel):
    model_config = ConfigDict(extra="forbid")
    regimen_id: str
    label_es: str
    indication_es: str
    dose_value: float
    unit: str
    frequency_code: str
    duration_days_hint: int | None = None
    population: Literal["adult", "older_adult", "pediatric", "renal_ckd"] = "adult"
    note_es: str | None = None


class WaveLiquidConc(BaseModel):
    model_config = ConfigDict(extra="forbid")
    conc_id: str
    label_es: str
    conc_mg: float
    conc_ml: float
    is_concentrated_drops: bool = False
    storage_note_es: str = ""


class WaveDdiDoseCap(BaseModel):
    model_config = ConfigDict(extra="forbid")
    perpetrator_inn_en: str
    max_daily_dose: float
    unit: str
    severity: Literal["critical", "major"]
    rationale_es: str
    source: str


class WavePosologySpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    canonical_unit: str
    allowed_units: list[str]
    confusable_units: list[str] = Field(default_factory=list)
    default_frequency_code: str = "q24h_am"
    allowed_frequencies: list[str] = Field(default_factory=lambda: ["q24h_am", "q24h_pm", "q12h"])
    forbidden_frequencies: list[str] = Field(default_factory=list)
    typical_regimens: list[WaveTypicalRegimen] = Field(default_factory=list)
    min_plausible_single_dose: float | None = None
    max_single_dose: float | None = None
    max_daily_dose: float | None = None
    max_weekly_dose: float | None = None
    max_course_days: int | None = None
    renal_max_daily_moderate_ckd: float | None = None
    renal_max_daily_severe_ckd: float | None = None
    renal_contra_severe_ckd: bool = False
    hepatic_max_daily_dose: float | None = None
    hepatic_contra_impaired: bool = False
    older_adult_max_daily_dose: float | None = None
    pediatric_mg_kg_day_range: tuple[float, float] | None = None
    pediatric_mg_kg_day_max: float | None = None
    pediatric_max_single_mg_kg: float | None = None
    pediatric_absolute_max_daily_mg: float | None = None
    pediatric_contra_note_es: str | None = None
    liquid_concentrations: list[WaveLiquidConc] = Field(default_factory=list)
    ddi_dose_caps: list[WaveDdiDoseCap] = Field(default_factory=list)
    allow_tablet_split: bool = True
    high_alert_note_es: str | None = None
    official_source: str = "FDA SPL §2 · AEMPS CIMA §4.2"
    official_reference_url_key: Literal["FDA", "AEMPS", "EMA", "WHO"] = "AEMPS"
    license_class: LicenseClass = "risp_public_smpc"
    verbatim_text_allowed: Literal[False] = False
    last_reviewed_iso: str = "2026-12-15"


class WaveTransversalMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_role_es: str
    default_indications: list[str] = Field(default_factory=list)
    discontinuation_class: Literal[
        "never_stop_abruptly",
        "complete_full_course",
        "md_guided_pause_possible",
        "symptom_driven_prn",
    ] = "md_guided_pause_possible"
    discontinuation_note_es: str = "No suspendas ni cambies la dosis sin consultarlo con tu médico o farmacéutico."
    expected_harmless_es: list[str] = Field(default_factory=list)
    preferred_slot: str = "with_breakfast"
    food_relation: str = "either"
    separate_cations_h: int = 0
    do_not_crush: bool = False
    stay_upright_min: int = 0
    avoid_bedtime_diuresis: bool = False
    swallowing_note_es: str = ""
    consistent_time_daily: bool = True


class WavePediatricSyrupTrap(BaseModel):
    model_config = ConfigDict(extra="forbid")
    common_concentrations_es: list[str]
    storage_reconstitution_es: str
    specific_tip_es: str


class WaveDrugSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    inn_en: str
    inn_es: str
    display_en: str | None = None
    display_pt: str
    rxcui: str | None = None
    atc_code: str
    secondary_atc_codes: list[str] = Field(default_factory=list)
    available_routes: list[str] = Field(default_factory=list)
    therapeutic_class_es: str
    product_category: Literal["medication", "supplement"] = "medication"
    supplement_subtype: str | None = None
    aliases: list[str] = Field(default_factory=list)
    red_flag_symptoms_es: list[str] = Field(default_factory=list)
    common_effects_es: list[str] = Field(default_factory=list)
    practical_tips_es: list[str] = Field(default_factory=list)
    enzyme_roles: list[WaveEnzymeRole] = Field(default_factory=list)
    pd_risk_tags: list[str] = Field(default_factory=list)
    acb_score: int = 0
    is_sedative: bool = False
    geriatric_alert_es: str | None = None
    pediatric_alert_es: str | None = None
    pregnancy_alert_es: str | None = None
    pregnancy_adjustment_note_es: str | None = None
    lactation_alert_es: str | None = None
    renal_alerts_es: dict[str, str] | None = None
    hepatic_alert_es: str | None = None
    exposures: dict[str, tuple[str, str, str, str, str]] = Field(default_factory=dict)
    nti_note_es: str | None = None
    schedule_sets: list[str] = Field(default_factory=list)
    vaccine_immunosuppressant: bool = False
    vaccine_biologic_immuno: bool = False
    vaccine_anticoagulant: bool = False
    vaccine_s1p_or_bcell_timing: bool = False
    hypoglycemia_driving: bool = False
    lasa_denylist_tokens: list[str] = Field(default_factory=list)
    cpic_pairs: list[WaveCpicPairSpec] = Field(default_factory=list)
    pediatric_liquid_trap: WavePediatricSyrupTrap | None = None
    transversal_meta: WaveTransversalMeta | None = None
    posology_tier1: WavePosologySpec | None = None
    review_status: ReviewStatus = "approved"


class WaveComboSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    brand_display: str
    aliases: list[str]
    ingredients_en: list[str]
    note_es: str
    acetaminophen_mg_per_unit: float | None = None
    review_status: ReviewStatus = "approved"


class WaveTherapeuticOption(BaseModel):
    model_config = ConfigDict(extra="forbid")
    option_id: str
    action_type: Literal["pause_temporary", "switch_drug", "dose_adjust", "schedule_space", "monitor_keep"] = "switch_drug"
    target_drug_es: str
    label_es: str
    rationale_es: str
    public_formulary_friendly: bool = True


class WaveDdiSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    drug_a: str
    drug_b: str
    severity: Literal["major", "moderate", "minor"]
    mechanism_type: Literal["PK", "PD", "PK+PD"]
    shared_pathways: list[str]
    title_es: str
    patient_title_es: str
    patient_summary_es: str
    clinical_detail_es: str
    red_flag_symptoms_es: list[str]
    management_es: str
    source: str
    resolution_owner: Literal["prescriber", "pharmacist", "shared"] = "prescriber"
    spacing_solvable: bool = False
    is_often_intentional: bool = False
    monitoring_labs_es: list[str] = Field(default_factory=list)
    alternative_discussion_es: str = ""
    structured_alternatives: list[WaveTherapeuticOption] = Field(default_factory=list)
    license_class: LicenseClass = "risp_public_smpc"
    last_reviewed_iso: str = "2026-12-15"
    review_status: ReviewStatus = "approved"


class WaveUpgradeSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    inn_en: str
    add_aliases: list[str] = Field(default_factory=list)
    remove_aliases: list[str] = Field(default_factory=list)
    rxcui: str | None = None
    atc_code: str | None = None
    secondary_atc_codes: list[str] = Field(default_factory=list)
    available_routes: list[str] = Field(default_factory=list)
    practical_tips_es: list[str] = Field(default_factory=list)
    enzyme_roles: list[WaveEnzymeRole] = Field(default_factory=list)
    pd_risk_tags: list[str] = Field(default_factory=list)
    renal_alerts_es: dict[str, str] | None = None
    hepatic_alert_es: str | None = None
    geriatric_alert_es: str | None = None
    pediatric_alert_es: str | None = None
    pregnancy_alert_es: str | None = None
    lactation_alert_es: str | None = None
    nti_note_es: str | None = None
    transversal_meta: WaveTransversalMeta | None = None
    posology_tier1: WavePosologySpec | None = None
    display_en: str | None = None
    display_pt: str | None = None
    review_status: ReviewStatus = "approved"


class WaveManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    wave_id: str
    app_version: str
    reviewed_iso: str
    license_attestation: Literal["clean_room_commercial_no_samd_zero_phi"] = "clean_room_commercial_no_samd_zero_phi"
    status: ReviewStatus = "approved"
    summary_es: str = ""


@dataclass(frozen=True)
class LoadedWavePack:
    wave_dir: Path
    manifest: WaveManifest
    drugs: tuple[WaveDrugSpec, ...]
    combos: tuple[WaveComboSpec, ...]
    ddis: tuple[WaveDdiSpec, ...]
    upgrades: tuple[WaveUpgradeSpec, ...]


def _read_json_list(path: Path) -> list[dict]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"{path} must contain a JSON array")
    return raw


@lru_cache(maxsize=1)
def load_registered_waves(waves_dir: Path | None = None, include_drafts: bool = False) -> tuple[LoadedWavePack, ...]:
    """Auto-discover and validate all declarative JSON wave packs in deterministic order."""
    root = waves_dir or WAVES_DIR
    if not root.exists():
        return ()

    loaded: list[LoadedWavePack] = []
    for manifest_path in sorted(root.glob("wave_*/manifest.json")):
        wdir = manifest_path.parent
        manifest = WaveManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
        if manifest.status != "approved" and not include_drafts:
            continue
        drugs = tuple(WaveDrugSpec.model_validate(x) for x in _read_json_list(wdir / "drugs.json"))
        combos = tuple(WaveComboSpec.model_validate(x) for x in _read_json_list(wdir / "combos.json"))
        ddis = tuple(WaveDdiSpec.model_validate(x) for x in _read_json_list(wdir / "ddis.json"))
        upgrades = tuple(WaveUpgradeSpec.model_validate(x) for x in _read_json_list(wdir / "upgrades.json"))
        if not include_drafts:
            unapproved = [
                f"{wdir.name}:{getattr(item, 'inn_en', getattr(item, 'brand_display', 'ddi'))}"
                for item in (*drugs, *combos, *ddis, *upgrades)
                if item.review_status != "approved"
            ]
            if unapproved:
                raise RuntimeError(
                    f"Refusing to load unapproved wave entries into production: {unapproved[:5]}"
                )
        loaded.append(LoadedWavePack(wdir, manifest, drugs, combos, ddis, upgrades))
    return tuple(loaded)


# ---------------------------------------------------------------------------
# Generic 1-Line Hub Application Hooks (wired ONCE in each of the 10 hubs!)
# ---------------------------------------------------------------------------


def apply_waves_to_drug_catalog(
    drug_catalog: list,
    combo_catalog: list,
    DrugEntry: type,
    ComboProduct: type,
    normalize_text,
    country_scoped_brands: dict,
    lasa_denylist: set[str] | None = None,
) -> None:
    waves = load_registered_waves()
    if not waves:
        return
    existing_inns = {d.inn_en.lower() for d in drug_catalog}
    existing_combos = {c.brand_display for c in combo_catalog}
    combo_idx_by_ing_set = {frozenset(i.lower() for i in c.ingredients_en): idx for idx, c in enumerate(combo_catalog)}

    for wave in waves:
        # 1. Alias, RxCUI, ATC, route & practical-tip upgrades on pre-existing INNs
        upgrades_by_inn = {
            u.inn_en.lower(): u
            for u in wave.upgrades
            if (
                u.add_aliases
                or u.remove_aliases
                or u.rxcui is not None
                or u.atc_code is not None
                or u.secondary_atc_codes
                or u.available_routes
                or u.practical_tips_es
            )
        }
        if upgrades_by_inn:
            for i, entry in enumerate(drug_catalog):
                up = upgrades_by_inn.get(entry.inn_en.lower())
                if not up:
                    continue
                patch: dict = {}
                if up.add_aliases or up.remove_aliases:
                    rem = {normalize_text(a) for a in up.remove_aliases}
                    merged = [a for a in entry.aliases if normalize_text(a) not in rem]
                    seen = {normalize_text(a) for a in merged}
                    for a in up.add_aliases:
                        na = normalize_text(a)
                        if na and na not in seen and na not in country_scoped_brands:
                            merged.append(a)
                            seen.add(na)
                    patch["aliases"] = tuple(merged)
                if up.rxcui is not None:
                    patch["rxcui"] = up.rxcui
                if up.atc_code is not None:
                    patch["atc_code"] = up.atc_code
                if up.secondary_atc_codes:
                    merged_sec = list(getattr(entry, "secondary_atc_codes", ()))
                    for code in up.secondary_atc_codes:
                        if code and code != entry.atc_code and code not in merged_sec:
                            merged_sec.append(code)
                    patch["secondary_atc_codes"] = tuple(merged_sec)
                if up.available_routes:
                    patch["available_routes"] = tuple(up.available_routes)
                if up.practical_tips_es:
                    merged_tips = list(entry.practical_tips_es)
                    for tip in up.practical_tips_es:
                        if tip and tip not in merged_tips:
                            merged_tips.append(tip)
                    patch["practical_tips_es"] = tuple(merged_tips)
                if patch:
                    drug_catalog[i] = _dc_replace(entry, **patch)

        # 2. Net new INNs + LASA denylist tokens
        for d in wave.drugs:
            if lasa_denylist is not None and d.lasa_denylist_tokens:
                for tok in d.lasa_denylist_tokens:
                    nt = normalize_text(tok)
                    if nt:
                        lasa_denylist.add(nt)
            key = d.inn_en.lower()
            if key in existing_inns:
                continue
            drug_catalog.append(
                DrugEntry(
                    inn_en=key,
                    inn_es=d.inn_es,
                    rxcui=d.rxcui,
                    atc_code=d.atc_code,
                    therapeutic_class_es=d.therapeutic_class_es,
                    aliases=tuple(d.aliases),
                    red_flag_symptoms_es=tuple(d.red_flag_symptoms_es),
                    common_effects_es=tuple(d.common_effects_es),
                    practical_tips_es=tuple(d.practical_tips_es),
                    product_category=d.product_category,
                    supplement_subtype=d.supplement_subtype,
                    secondary_atc_codes=tuple(d.secondary_atc_codes),
                    available_routes=tuple(d.available_routes),
                )
            )
            existing_inns.add(key)

        # 3. Net new FDC Combos (merges aliases cleanly if ingredient set already exists!)
        for c in wave.combos:
            ing_tuple = tuple(i.lower() for i in c.ingredients_en)
            ing_set = frozenset(ing_tuple)
            if ing_set in combo_idx_by_ing_set:
                idx = combo_idx_by_ing_set[ing_set]
                prev = combo_catalog[idx]
                merged_aliases = list(prev.aliases)
                seen_a = {normalize_text(a) for a in merged_aliases}
                for a in c.aliases:
                    na = normalize_text(a)
                    if na and na not in seen_a:
                        merged_aliases.append(a)
                        seen_a.add(na)
                combo_catalog[idx] = _dc_replace(prev, aliases=tuple(merged_aliases))
                continue
            if c.brand_display in existing_combos:
                continue
            combo_catalog.append(
                ComboProduct(
                    brand_display=c.brand_display,
                    aliases=tuple(c.aliases),
                    ingredients_en=ing_tuple,
                    note_es=c.note_es,
                )
            )
            existing_combos.add(c.brand_display)
            combo_idx_by_ing_set[ing_set] = len(combo_catalog) - 1


def apply_waves_to_cyp(
    enzyme_roles_by_drug: dict,
    pd_risk_tags: dict,
    geriatric_alerts: dict,
    pediatric_alerts: dict,
    pregnancy_alerts: dict,
    pregnancy_adj_notes: dict,
    lactation_alerts: dict,
    renal_alerts: dict,
    hepatic_alerts: dict,
    exposure_rules: dict,
    EnzymeRoleSpec: type,
    slco1b1_canonical: str,
) -> None:
    for wave in load_registered_waves():
        for d in wave.drugs:
            inn = d.inn_en.lower()
            if d.enzyme_roles:
                enzyme_roles_by_drug[inn] = [
                    EnzymeRoleSpec(
                        slco1b1_canonical if er.enzyme.upper() in ("SLCO1B1", "OATP1B1") else er.enzyme,
                        er.role,
                        er.strength,
                        is_prodrug_activation=er.is_prodrug_activation,
                        note_es=er.note_es,
                    )
                    for er in d.enzyme_roles
                ]
            if d.pd_risk_tags:
                pd_risk_tags[inn] = set(d.pd_risk_tags)
            if d.geriatric_alert_es:
                geriatric_alerts[inn] = d.geriatric_alert_es
            if d.pediatric_alert_es:
                pediatric_alerts[inn] = d.pediatric_alert_es
            if d.pregnancy_alert_es:
                pregnancy_alerts[inn] = d.pregnancy_alert_es
            if d.pregnancy_adjustment_note_es:
                pregnancy_adj_notes[inn] = d.pregnancy_adjustment_note_es
            if d.lactation_alert_es:
                lactation_alerts[inn] = d.lactation_alert_es
            if d.renal_alerts_es:
                norm_r: dict[str, str] = {}
                for rk, rv in d.renal_alerts_es.items():
                    nk = "moderate_ckd" if rk == "moderate" else ("severe_ckd" if rk == "severe" else rk)
                    norm_r[nk] = rv
                if "moderate_ckd" in norm_r and "severe_ckd" not in norm_r:
                    norm_r["severe_ckd"] = norm_r["moderate_ckd"]
                renal_alerts[inn] = norm_r
            if d.hepatic_alert_es:
                hepatic_alerts[inn] = d.hepatic_alert_es
            for exp_key, rule_tuple in d.exposures.items():
                exposure_rules[(exp_key, inn)] = tuple(rule_tuple)
        for u in wave.upgrades:
            inn = u.inn_en.lower()
            if u.enzyme_roles:
                existing_roles = list(enzyme_roles_by_drug.get(inn, []))
                existing_keys = {(r.enzyme, r.role) for r in existing_roles}
                for er in u.enzyme_roles:
                    enz = slco1b1_canonical if er.enzyme.upper() in ("SLCO1B1", "OATP1B1") else er.enzyme
                    if (enz, er.role) not in existing_keys:
                        existing_roles.append(
                            EnzymeRoleSpec(
                                enz,
                                er.role,
                                er.strength,
                                is_prodrug_activation=er.is_prodrug_activation,
                                note_es=er.note_es,
                            )
                        )
                        existing_keys.add((enz, er.role))
                enzyme_roles_by_drug[inn] = existing_roles
            if u.pd_risk_tags:
                pd_risk_tags[inn] = set(pd_risk_tags.get(inn, set())) | set(u.pd_risk_tags)
            if u.geriatric_alert_es:
                geriatric_alerts[inn] = u.geriatric_alert_es
            if u.pediatric_alert_es:
                pediatric_alerts[inn] = u.pediatric_alert_es
            if u.pregnancy_alert_es:
                pregnancy_alerts[inn] = u.pregnancy_alert_es
            if u.lactation_alert_es:
                lactation_alerts[inn] = u.lactation_alert_es
            if u.renal_alerts_es:
                merged_r = dict(renal_alerts.get(inn, {}))
                for rk, rv in u.renal_alerts_es.items():
                    nk = "moderate_ckd" if rk == "moderate" else ("severe_ckd" if rk == "severe" else rk)
                    merged_r[nk] = rv
                if "moderate_ckd" in merged_r and "severe_ckd" not in merged_r:
                    merged_r["severe_ckd"] = merged_r["moderate_ckd"]
                renal_alerts[inn] = merged_r
            if u.hepatic_alert_es:
                hepatic_alerts[inn] = u.hepatic_alert_es


def apply_waves_to_ddis(curated_ddis: list, CuratedDdi: type, pair_key_fn) -> None:
    existing = {pair_key_fn(item.drug_a, item.drug_b) for item in curated_ddis}
    for wave in load_registered_waves():
        for ddi in wave.ddis:
            key = pair_key_fn(ddi.drug_a, ddi.drug_b)
            entry = CuratedDdi(
                drug_a=ddi.drug_a.lower(),
                drug_b=ddi.drug_b.lower(),
                severity=ddi.severity,
                mechanism_type=ddi.mechanism_type,
                shared_pathways=tuple(ddi.shared_pathways),
                title_es=ddi.title_es,
                patient_title_es=ddi.patient_title_es,
                patient_summary_es=ddi.patient_summary_es,
                clinical_detail_es=ddi.clinical_detail_es,
                red_flag_symptoms_es=tuple(ddi.red_flag_symptoms_es),
                management_es=ddi.management_es,
                source=ddi.source,
                resolution_owner=ddi.resolution_owner,
                spacing_solvable=ddi.spacing_solvable,
                is_often_intentional=ddi.is_often_intentional,
                monitoring_labs_es=tuple(ddi.monitoring_labs_es),
                alternative_discussion_es=ddi.alternative_discussion_es,
                structured_alternatives=tuple(opt.model_dump() for opt in ddi.structured_alternatives),
            )
            if key in existing:
                curated_ddis[:] = [x for x in curated_ddis if pair_key_fn(x.drug_a, x.drug_b) != key]
            curated_ddis.append(entry)
            existing.add(key)


def apply_waves_to_transversal(
    transversal_meta: dict,
    nti_notes: dict,
    DrugTransversalMeta: type,
    DrugScheduleSpec: type,
) -> None:
    for wave in load_registered_waves():
        for d in wave.drugs:
            inn = d.inn_en.lower()
            if d.nti_note_es:
                nti_notes[inn] = d.nti_note_es
            if d.transversal_meta:
                tm = d.transversal_meta
                transversal_meta[inn] = DrugTransversalMeta(
                    patient_role_es=tm.patient_role_es,
                    default_indications=tuple(tm.default_indications),
                    discontinuation_class=tm.discontinuation_class,
                    discontinuation_note_es=tm.discontinuation_note_es,
                    expected_harmless_es=tuple(tm.expected_harmless_es),
                    schedule=DrugScheduleSpec(
                        tm.preferred_slot,
                        tm.food_relation,
                        separate_cations_h=tm.separate_cations_h,
                        do_not_crush=tm.do_not_crush,
                        stay_upright_min=tm.stay_upright_min,
                        avoid_bedtime_diuresis=tm.avoid_bedtime_diuresis,
                        swallowing_note_es=tm.swallowing_note_es,
                        consistent_time_daily=tm.consistent_time_daily,
                    ),
                )
        for u in wave.upgrades:
            inn = u.inn_en.lower()
            if u.nti_note_es:
                nti_notes[inn] = u.nti_note_es
            if u.transversal_meta:
                tm = u.transversal_meta
                transversal_meta[inn] = DrugTransversalMeta(
                    patient_role_es=tm.patient_role_es,
                    default_indications=tuple(tm.default_indications),
                    discontinuation_class=tm.discontinuation_class,
                    discontinuation_note_es=tm.discontinuation_note_es,
                    expected_harmless_es=tuple(tm.expected_harmless_es),
                    schedule=DrugScheduleSpec(
                        tm.preferred_slot,
                        tm.food_relation,
                        separate_cations_h=tm.separate_cations_h,
                        do_not_crush=tm.do_not_crush,
                        stay_upright_min=tm.stay_upright_min,
                        avoid_bedtime_diuresis=tm.avoid_bedtime_diuresis,
                        swallowing_note_es=tm.swallowing_note_es,
                        consistent_time_daily=tm.consistent_time_daily,
                    ),
                )


def _convert_posology_spec(
    inn_en: str,
    p: WavePosologySpec,
    DrugPosologySpec: type,
    TypicalRegimenSpec: type,
    LiquidConcentrationSpec: type,
    DdiDoseCapSpec: type,
    urls: dict[str, str],
):
    return DrugPosologySpec(
        inn_en=inn_en.lower(),
        canonical_unit=p.canonical_unit,
        allowed_units=tuple(p.allowed_units),
        confusable_units=tuple(p.confusable_units),
        default_frequency_code=p.default_frequency_code,
        allowed_frequencies=tuple(p.allowed_frequencies),
        forbidden_frequencies=tuple(p.forbidden_frequencies),
        typical_regimens=tuple(
            TypicalRegimenSpec(
                r.regimen_id, r.label_es, r.indication_es, r.dose_value, r.unit,
                r.frequency_code, r.duration_days_hint, r.population, r.note_es,
            )
            for r in p.typical_regimens
        ),
        min_plausible_single_dose=p.min_plausible_single_dose,
        max_single_dose=p.max_single_dose,
        max_daily_dose=p.max_daily_dose,
        max_weekly_dose=p.max_weekly_dose,
        max_course_days=p.max_course_days,
        renal_max_daily_moderate_ckd=p.renal_max_daily_moderate_ckd,
        renal_max_daily_severe_ckd=p.renal_max_daily_severe_ckd,
        renal_contra_severe_ckd=p.renal_contra_severe_ckd,
        hepatic_max_daily_dose=p.hepatic_max_daily_dose,
        hepatic_contra_impaired=p.hepatic_contra_impaired,
        older_adult_max_daily_dose=p.older_adult_max_daily_dose,
        pediatric_mg_kg_day_range=p.pediatric_mg_kg_day_range,
        pediatric_mg_kg_day_max=p.pediatric_mg_kg_day_max,
        pediatric_max_single_mg_kg=p.pediatric_max_single_mg_kg,
        pediatric_absolute_max_daily_mg=p.pediatric_absolute_max_daily_mg,
        pediatric_contra_note_es=p.pediatric_contra_note_es,
        liquid_concentrations=tuple(
            LiquidConcentrationSpec(
                lq.conc_id, lq.label_es, lq.conc_mg, lq.conc_ml,
                round(lq.conc_mg / lq.conc_ml, 4), lq.is_concentrated_drops, lq.storage_note_es,
            )
            for lq in p.liquid_concentrations
        ),
        ddi_dose_caps=tuple(
            DdiDoseCapSpec(c.perpetrator_inn_en.lower(), c.max_daily_dose, c.unit, c.severity, c.rationale_es, c.source)
            for c in p.ddi_dose_caps
        ),
        allow_tablet_split=p.allow_tablet_split,
        high_alert_note_es=p.high_alert_note_es,
        official_source=p.official_source,
        official_reference_url=urls.get(p.official_reference_url_key, urls["AEMPS"]),
        license_class=p.license_class,
        verbatim_text_allowed=False,
        last_reviewed_iso=p.last_reviewed_iso,
    )


def apply_waves_to_posology(
    posology_tier1: dict,
    fdc_apap_strength_mg: dict,
    DrugPosologySpec: type,
    TypicalRegimenSpec: type,
    LiquidConcentrationSpec: type,
    DdiDoseCapSpec: type,
    urls: dict[str, str],
) -> None:
    for wave in load_registered_waves():
        for c in wave.combos:
            if c.acetaminophen_mg_per_unit is not None:
                for alias in c.aliases:
                    fdc_apap_strength_mg[alias.strip().lower()] = c.acetaminophen_mg_per_unit
        for d in wave.drugs:
            if d.posology_tier1 is not None:
                posology_tier1[d.inn_en.lower()] = _convert_posology_spec(
                    d.inn_en, d.posology_tier1, DrugPosologySpec, TypicalRegimenSpec,
                    LiquidConcentrationSpec, DdiDoseCapSpec, urls,
                )
        for u in wave.upgrades:
            if u.posology_tier1 is not None:
                posology_tier1[u.inn_en.lower()] = _convert_posology_spec(
                    u.inn_en, u.posology_tier1, DrugPosologySpec, TypicalRegimenSpec,
                    LiquidConcentrationSpec, DdiDoseCapSpec, urls,
                )


def apply_waves_to_burden(
    acb_by_inn: dict,
    sedative_inns: set,
    hypoglycemia_driving_inns: set | None = None,
) -> None:
    for wave in load_registered_waves():
        for d in wave.drugs:
            inn = d.inn_en.lower()
            if d.acb_score > 0:
                acb_by_inn[inn] = d.acb_score
            if d.is_sedative:
                sedative_inns.add(inn)
            if hypoglycemia_driving_inns is not None and d.hypoglycemia_driving:
                hypoglycemia_driving_inns.add(inn)


def apply_waves_to_schedule(schedule_sets: dict[str, set[str]]) -> None:
    for wave in load_registered_waves():
        for d in wave.drugs:
            inn = d.inn_en.lower()
            for bucket in d.schedule_sets:
                if bucket in schedule_sets:
                    schedule_sets[bucket].add(inn)


def get_wave_vaccine_additions() -> tuple[frozenset[str], frozenset[str], frozenset[str], frozenset[str]]:
    immuno: set[str] = set()
    bio: set[str] = set()
    anticoag: set[str] = set()
    s1p_bcell: set[str] = set()
    for wave in load_registered_waves():
        for d in wave.drugs:
            inn = d.inn_en.lower()
            if d.vaccine_immunosuppressant:
                immuno.add(inn)
            if d.vaccine_biologic_immuno:
                bio.add(inn)
            if d.vaccine_anticoagulant:
                anticoag.add(inn)
            if d.vaccine_s1p_or_bcell_timing:
                s1p_bcell.add(inn)
    return frozenset(immuno), frozenset(bio), frozenset(anticoag), frozenset(s1p_bcell)


def apply_waves_to_cpic(cpic_pairs: list, CuratedCpicPair: type) -> None:
    existing = {(p.drug_inn_en.lower(), p.gene.upper()) for p in cpic_pairs}
    for wave in load_registered_waves():
        for d in wave.drugs:
            inn = d.inn_en.lower()
            for cp in d.cpic_pairs:
                key = (inn, cp.gene.upper())
                if key in existing:
                    continue
                cpic_pairs.append(
                    CuratedCpicPair(
                        drug_inn_en=inn,
                        gene=cp.gene,
                        cpic_level=cp.cpic_level,
                        clinical_severity=cp.clinical_severity,
                        guideline_name=cp.guideline_name,
                        guideline_url=cp.guideline_url,
                        risk_by_phenotype=dict(cp.risk_by_phenotype),
                        actionable_phenotypes=tuple(cp.actionable_phenotypes),
                        patient_note_efficacy_es=cp.patient_note_efficacy_es,
                        patient_note_exposure_es=cp.patient_note_exposure_es,
                        clinical_summary_es=cp.clinical_summary_es,
                    )
                )
                existing.add(key)


def apply_waves_to_syrups(syrup_meta: dict, PediatricLiquidTrapSpec: type) -> None:
    for wave in load_registered_waves():
        for d in wave.drugs:
            if d.pediatric_liquid_trap is not None:
                t = d.pediatric_liquid_trap
                syrup_meta[d.inn_en.lower()] = PediatricLiquidTrapSpec(
                    common_concentrations_es=tuple(t.common_concentrations_es),
                    storage_reconstitution_es=t.storage_reconstitution_es,
                    specific_tip_es=t.specific_tip_es,
                )


def apply_waves_to_i18n(display_en: dict, display_pt: dict) -> None:
    for wave in load_registered_waves():
        for d in wave.drugs:
            inn = d.inn_en.lower()
            if d.display_en:
                display_en[inn] = d.display_en
            if d.display_pt:
                display_pt[inn] = d.display_pt
        for u in wave.upgrades:
            inn = u.inn_en.lower()
            if u.display_en:
                display_en[inn] = u.display_en
            if u.display_pt:
                display_pt[inn] = u.display_pt
