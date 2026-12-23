"""Declarative Clinical Guideline Pack Registry & Auto-Discovery Loader (Fase G0 · v2.17.0).

Mirrors `wave_registry.py` for Front 2 (Global Clinical Guidelines, Dual-Lens Labs,
34-Country Local Deltas, and Duplication Comparative Profiles):
- Auto-discovers declarative JSON guideline packs in `backend/app/data/guidelines/pack_*/manifest.json`.
- Validates every guideline, upgrade, drug role, exploratory MBE option, local delta, lab exam,
  and comparative profile strictly via Pydantic v2 (`extra="forbid"`).
- Enforces `"status": "approved"` and `"verbatim_text_allowed": false` so drafts or non-clean-room
  payloads can NEVER boot into production.
- Zero manual edits to the 6 clinical hubs needed for future Waves G1–G3!
"""

from __future__ import annotations

from dataclasses import dataclass, replace as _dc_replace
from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


GUIDELINES_PACKS_DIR = Path(__file__).resolve().parent / "guidelines"

GuidelineLicenseClass = Literal[
    "public_domain_cc0",
    "public_domain_spl_cc0",
    "risp_public_smpc",
    "citation_only_original_synthesis",
]
PackStatus = Literal["approved", "draft_needs_review"]
UpdateCadenceTier = Literal["annual_living", "biennial", "major_revision"]


class PackTreatmentLineSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    line_code: Literal[
        "first_line",
        "second_line",
        "third_line_special",
        "rescue_symptomatic",
        "avoid_caution",
    ]
    line_label_es: str
    summary_es: str
    example_agents_es: list[str]
    evidence_grade_es: str
    member_inns: list[str]


class PackGuidelineEnrichmentSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    treatment_lines: list[PackTreatmentLineSpec]
    preferred_combinations_es: list[str] = Field(default_factory=list)
    avoid_combinations_es: list[str] = Field(default_factory=list)
    reference_goals_es: list[str] = Field(default_factory=list)
    patient_plain_summary_es: str
    patient_questions_es: list[str] = Field(default_factory=list)


class PackGuidelineSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guideline_id: str
    domain_code: str
    domain_label_es: str
    title_es: str
    organization: str
    evidence_year: int = Field(ge=2020, le=2030)
    official_source_url: str
    license_class: GuidelineLicenseClass = "citation_only_original_synthesis"
    verbatim_text_allowed: Literal[False] = False
    last_clinical_review_iso: str
    is_umbrella: bool = False
    update_cadence_tier: UpdateCadenceTier = "biennial"
    trigger_drug_inns: list[str]
    trigger_indications: list[str] = Field(default_factory=list)
    first_line_summary_es: str
    key_decision_anchors_es: list[str]
    avoid_or_caution_es: list[str]
    monitoring_anchors_es: list[str]
    related_exam_ids: list[str] = Field(default_factory=list)
    enrichment: PackGuidelineEnrichmentSpec


class PackGuidelineUpgradeSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guideline_id: str
    add_trigger_drug_inns: list[str] = Field(default_factory=list)
    add_trigger_indications: list[str] = Field(default_factory=list)
    add_related_exam_ids: list[str] = Field(default_factory=list)
    add_line_members: dict[str, list[str]] = Field(default_factory=dict)
    organization: str | None = None
    evidence_year: int | None = None
    last_clinical_review_iso: str | None = None
    update_cadence_tier: UpdateCadenceTier | None = None
    add_key_decision_anchors_es: list[str] = Field(default_factory=list)
    add_avoid_or_caution_es: list[str] = Field(default_factory=list)
    add_monitoring_anchors_es: list[str] = Field(default_factory=list)
    add_reference_goals_es: list[str] = Field(default_factory=list)


class PackDrugRoleSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    inns: list[str] = Field(..., min_length=1)
    guideline_id: str
    condition_label_es: str
    treatment_line_code: Literal[
        "first_line",
        "first_line_comorbidity",
        "second_line",
        "third_line_special",
        "rescue_symptomatic",
        "avoid_caution",
    ]
    treatment_line_label_es: str
    guideline_short_es: str
    recommendation_grade_es: str
    grade_note_key: str = "GRADE_STRONG_MOD"
    grade_system_note_es: str | None = None
    clinical_rationale_es: str
    patient_plain_es: str
    secondary_matches_es: list[str] = Field(default_factory=list)
    primary_override: bool = False


class PackExploratoryOptionSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    option_id: str
    guideline_id: str
    scenario_codes: list[Literal["unavailable", "intolerance", "contraindication", "add_on_control"]]
    when_absent_or_needed_es: str
    drug_or_class_es: str
    example_inns_en: list[str]
    example_drugs_es: list[str]
    evidence_grade_es: str
    evidence_certainty_tier: Literal["high", "moderate", "conditional", "limited"] = "high"
    evidence_scale_note_es: str = ""
    benefit_vs_first_line_es: str
    usage_recommendations_es: list[str]
    cautions_and_monitoring_es: list[str]
    patient_plain_es: str
    official_source_url: str
    avoid_in_pregnancy: bool = False
    avoid_in_pediatric_u8: bool = False
    renal_caution_ckd: bool = False
    hepatic_caution: bool = False
    allergy_tags: list[str] = Field(default_factory=list)
    older_adult_caution: bool = False
    relevant_when_inns: list[str] = Field(default_factory=list)
    relevant_when_profile_flags: list[str] = Field(default_factory=list)
    replaces_inns_en: list[str] = Field(default_factory=list)


class PackLocalDeltaSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    country_iso2: str = Field(..., min_length=2, max_length=2)
    domain_code: str
    country_name_es: str | None = None
    authority_name_es: str
    program_label_es: str
    formulary_alignment_es: str
    key_local_nuances_es: list[str]
    official_portal_url: str
    last_reviewed_iso: str = "2026-12-17"
    license_class: GuidelineLicenseClass = "citation_only_original_synthesis"
    verbatim_text_allowed: Literal[False] = False
    divergence_summary_es: str | None = None


class PackLabBracketSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bracket_id: str
    bracket_label_es: str
    severity_tone: Literal["normal", "caution", "warning", "critical"] = "normal"
    clinical_meaning_es: str
    drug_considerations_es: str
    source_citation_es: str


class PackLabExamSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    exam_id: str
    category_code: Literal["organ_safety", "therapeutic_monitoring", "efficacy_control", "micronutrients"]
    category_label_es: str
    priority_rank: int = 50
    title_clinical_es: str
    title_patient_es: str
    short_code: str
    typical_timing_es: str
    trigger_drug_inns: list[str]
    trigger_indications: list[str] = Field(default_factory=list)
    trigger_on_ckd: bool = False
    trigger_on_hepatic: bool = False
    trigger_on_older_adult_polypharmacy: bool = False
    one_sentence_es: str
    what_it_is_es: str
    what_it_is_not_es: str
    hold_pill_until_after_draw: bool = False
    hold_pill_instruction_es: str | None = None
    fasting_required_es: str = "Consultar con el laboratorio si el pedido incluye glucosa o perfil lipídico."
    exam_day_prep_steps_es: list[str] = Field(default_factory=list)
    expected_timeline_es: str = ""
    do_not_stop_reminder_es: str = ""
    doctor_questions_es: list[str] = Field(default_factory=list)
    reference_brackets: list[PackLabBracketSpec] = Field(default_factory=list)
    reference_source_label_es: str
    reference_source_url: str
    evidence_year: int = 2025


class PackLabTriggerUpgradeSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    exam_id: str
    add_trigger_drug_inns: list[str] = Field(default_factory=list)
    add_trigger_indications: list[str] = Field(default_factory=list)


class PackComparativeProfileSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    inn_en: str
    mechanism_es: str
    guideline_edge_es: str
    public_formulary_tier: Literal["universal", "wide", "restricted"] = "wide"
    renal_advantage: bool = False
    renal_caution_severe: bool = False
    high_intensity_statin: bool = False
    no_cyp3a4: bool = False
    no_cyp2c19: bool = False
    low_acb_elderly_edge: bool = False
    extra_pros_es: list[str] = Field(default_factory=list)
    extra_cons_es: list[str] = Field(default_factory=list)


class GuidelinePackManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pack_id: str
    version: str
    title: str
    status: PackStatus
    created_iso: str
    clean_room_attestation: Literal["clean_room_commercial_no_samd_zero_phi"]


@dataclass(frozen=True)
class LoadedGuidelinePack:
    manifest: GuidelinePackManifest
    pack_dir: Path
    guidelines: tuple[PackGuidelineSpec, ...]
    upgrades: tuple[PackGuidelineUpgradeSpec, ...]
    drug_roles: tuple[PackDrugRoleSpec, ...]
    exploratory_options: tuple[PackExploratoryOptionSpec, ...]
    local_deltas: tuple[PackLocalDeltaSpec, ...]
    lab_exams: tuple[PackLabExamSpec, ...]
    lab_upgrades: tuple[PackLabTriggerUpgradeSpec, ...]
    comparative_profiles: tuple[PackComparativeProfileSpec, ...]
    i18n_en: dict[str, Any]
    i18n_pt: dict[str, Any]


def _load_json_if_exists(path: Path) -> Any:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_registered_guideline_packs(include_drafts: bool = False) -> tuple[LoadedGuidelinePack, ...]:
    """Auto-discover and validate all approved declarative guideline packs."""
    if not GUIDELINES_PACKS_DIR.exists():
        return ()

    loaded: list[LoadedGuidelinePack] = []
    for manifest_path in sorted(GUIDELINES_PACKS_DIR.glob("pack_*/manifest.json")):
        pack_dir = manifest_path.parent
        manifest = GuidelinePackManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
        if manifest.status != "approved" and not include_drafts:
            continue

        raw_guidelines = _load_json_if_exists(pack_dir / "guidelines.json") or []
        raw_upgrades = _load_json_if_exists(pack_dir / "upgrades.json") or []
        raw_roles = _load_json_if_exists(pack_dir / "drug_roles.json") or []
        raw_ebm = _load_json_if_exists(pack_dir / "exploratory_ebm.json") or []
        raw_deltas = _load_json_if_exists(pack_dir / "local_deltas.json") or []
        raw_labs_file = _load_json_if_exists(pack_dir / "lab_exams.json")
        if isinstance(raw_labs_file, dict):
            raw_lab_exams = raw_labs_file.get("exams", [])
            raw_lab_upgrades = raw_labs_file.get("upgrades", [])
        else:
            raw_lab_exams = raw_labs_file or []
            raw_lab_upgrades = []
        raw_comp = _load_json_if_exists(pack_dir / "comparative_profiles.json") or []
        i18n_en = _load_json_if_exists(pack_dir / "i18n_en.json") or {}
        i18n_pt = _load_json_if_exists(pack_dir / "i18n_pt.json") or {}

        loaded.append(
            LoadedGuidelinePack(
                manifest=manifest,
                pack_dir=pack_dir,
                guidelines=tuple(PackGuidelineSpec.model_validate(x) for x in raw_guidelines),
                upgrades=tuple(PackGuidelineUpgradeSpec.model_validate(x) for x in raw_upgrades),
                drug_roles=tuple(PackDrugRoleSpec.model_validate(x) for x in raw_roles),
                exploratory_options=tuple(PackExploratoryOptionSpec.model_validate(x) for x in raw_ebm),
                local_deltas=tuple(PackLocalDeltaSpec.model_validate(x) for x in raw_deltas),
                lab_exams=tuple(PackLabExamSpec.model_validate(x) for x in raw_lab_exams),
                lab_upgrades=tuple(PackLabTriggerUpgradeSpec.model_validate(x) for x in raw_lab_upgrades),
                comparative_profiles=tuple(PackComparativeProfileSpec.model_validate(x) for x in raw_comp),
                i18n_en=i18n_en,
                i18n_pt=i18n_pt,
            )
        )
    return tuple(loaded)


def _dedup_tuple(existing: tuple[str, ...], additions: list[str]) -> tuple[str, ...]:
    seen = set(existing)
    out = list(existing)
    for item in additions:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return tuple(out)


def apply_packs_to_guidelines_catalog(
    guidelines_list: list[Any],
    guideline_by_id: dict[str, Any],
    local_deltas_map: dict[str, dict[str, Any]],
    spec_cls: type[Any],
    delta_cls: type[Any],
) -> None:
    """Apply all approved declarative guideline packs to `guidelines_catalog`."""
    from app.data.country_health_systems import get_country_health_system

    for pack in load_registered_guideline_packs():
        # 1. New guidelines
        for g in pack.guidelines:
            if g.guideline_id in guideline_by_id:
                continue
            spec = spec_cls(
                guideline_id=g.guideline_id,
                domain_code=g.domain_code,
                domain_label_es=g.domain_label_es,
                title_es=g.title_es,
                organization=g.organization,
                evidence_year=g.evidence_year,
                official_source_url=g.official_source_url,
                license_class=g.license_class,
                verbatim_text_allowed=False,
                last_clinical_review_iso=g.last_clinical_review_iso,
                trigger_drug_inns=tuple(g.trigger_drug_inns),
                trigger_indications=tuple(g.trigger_indications),
                first_line_summary_es=g.first_line_summary_es,
                key_decision_anchors_es=tuple(g.key_decision_anchors_es),
                avoid_or_caution_es=tuple(g.avoid_or_caution_es),
                monitoring_anchors_es=tuple(g.monitoring_anchors_es),
                related_exam_ids=tuple(g.related_exam_ids),
                is_umbrella=g.is_umbrella,
                update_cadence_tier=g.update_cadence_tier,
            )
            guidelines_list.append(spec)
            guideline_by_id[g.guideline_id] = spec

        # 2. Upgrades to existing guidelines
        for upg in pack.upgrades:
            existing = guideline_by_id.get(upg.guideline_id)
            if existing is None:
                continue
            changes: dict[str, Any] = {}
            if upg.add_trigger_drug_inns:
                changes["trigger_drug_inns"] = _dedup_tuple(existing.trigger_drug_inns, upg.add_trigger_drug_inns)
            if upg.add_trigger_indications:
                changes["trigger_indications"] = _dedup_tuple(existing.trigger_indications, upg.add_trigger_indications)
            if upg.add_related_exam_ids:
                changes["related_exam_ids"] = _dedup_tuple(existing.related_exam_ids, upg.add_related_exam_ids)
            if upg.organization is not None:
                changes["organization"] = upg.organization
            if upg.evidence_year is not None:
                changes["evidence_year"] = upg.evidence_year
            if upg.last_clinical_review_iso is not None:
                changes["last_clinical_review_iso"] = upg.last_clinical_review_iso
            if upg.update_cadence_tier is not None:
                changes["update_cadence_tier"] = upg.update_cadence_tier
            if upg.add_key_decision_anchors_es:
                changes["key_decision_anchors_es"] = _dedup_tuple(
                    existing.key_decision_anchors_es, upg.add_key_decision_anchors_es
                )
            if upg.add_avoid_or_caution_es:
                changes["avoid_or_caution_es"] = _dedup_tuple(
                    existing.avoid_or_caution_es, upg.add_avoid_or_caution_es
                )
            if upg.add_monitoring_anchors_es:
                changes["monitoring_anchors_es"] = _dedup_tuple(
                    existing.monitoring_anchors_es, upg.add_monitoring_anchors_es
                )
            if changes:
                updated = _dc_replace(existing, **changes)
                guideline_by_id[upg.guideline_id] = updated
                for idx, item in enumerate(guidelines_list):
                    if item.guideline_id == upg.guideline_id:
                        guidelines_list[idx] = updated
                        break

        # 2b. Propagate pack drug_roles INNs automatically into guideline trigger_drug_inns (0 drift across packs)
        role_inns_by_gid: dict[str, list[str]] = {}
        for r in pack.drug_roles:
            role_inns_by_gid.setdefault(r.guideline_id, []).extend(r.inns)
        for gid, r_inns in role_inns_by_gid.items():
            existing = guideline_by_id.get(gid)
            if existing is None:
                continue
            merged_triggers = _dedup_tuple(existing.trigger_drug_inns, [x.strip().lower() for x in r_inns])
            if len(merged_triggers) > len(existing.trigger_drug_inns):
                updated = _dc_replace(existing, trigger_drug_inns=merged_triggers)
                guideline_by_id[gid] = updated
                for idx, item in enumerate(guidelines_list):
                    if item.guideline_id == gid:
                        guidelines_list[idx] = updated
                        break

        # 3. Curated Local Country Deltas
        for d in pack.local_deltas:
            iso = d.country_iso2.upper()
            sys_spec = get_country_health_system(iso)
            c_name = d.country_name_es or (sys_spec.country_name_es if sys_spec else iso)
            local_deltas_map.setdefault(iso, {})[d.domain_code] = delta_cls(
                country_iso2=iso,
                country_name_es=c_name,
                authority_name_es=d.authority_name_es,
                program_label_es=d.program_label_es,
                formulary_alignment_es=d.formulary_alignment_es,
                key_local_nuances_es=tuple(d.key_local_nuances_es),
                official_portal_url=d.official_portal_url,
                last_reviewed_iso=d.last_reviewed_iso,
                license_class=d.license_class,
                verbatim_text_allowed=False,
                delta_specificity="domain_curated",
                divergence_summary_es=d.divergence_summary_es,
            )


def apply_packs_to_treatment_lines(
    enrichment_map: dict[str, Any],
    roles_primary: dict[str, Any],
    roles_multi: dict[str, list[Any]],
    grade_notes: dict[str, str],
    enrichment_cls: type[Any],
    line_cls: type[Any],
    role_cls: type[Any],
) -> None:
    """Apply declarative packs to `GUIDELINE_ENRICHMENT`, `DRUG_GUIDELINE_ROLES`, and `DRUG_GUIDELINE_ROLES_MULTI`."""
    for pack in load_registered_guideline_packs():
        # 1. Enrichments for new guidelines
        for g in pack.guidelines:
            enr = g.enrichment
            enrichment_map[g.guideline_id] = enrichment_cls(
                guideline_id=g.guideline_id,
                treatment_lines=tuple(
                    line_cls(
                        line_code=tl.line_code,
                        line_label_es=tl.line_label_es,
                        summary_es=tl.summary_es,
                        example_agents_es=tuple(tl.example_agents_es),
                        evidence_grade_es=tl.evidence_grade_es,
                        member_inns=tuple(tl.member_inns),
                    )
                    for tl in enr.treatment_lines
                ),
                preferred_combinations_es=tuple(enr.preferred_combinations_es),
                avoid_combinations_es=tuple(enr.avoid_combinations_es),
                reference_goals_es=tuple(enr.reference_goals_es),
                patient_plain_summary_es=enr.patient_plain_summary_es,
                patient_questions_es=tuple(enr.patient_questions_es),
            )

        # 2. Upgrades to treatment line members & reference goals
        for upg in pack.upgrades:
            enr_existing = enrichment_map.get(upg.guideline_id)
            if enr_existing is None:
                continue
            new_lines = list(enr_existing.treatment_lines)
            if upg.add_line_members:
                for idx, tl in enumerate(new_lines):
                    extra_inns = upg.add_line_members.get(tl.line_code)
                    if extra_inns:
                        new_lines[idx] = _dc_replace(tl, member_inns=_dedup_tuple(tl.member_inns, extra_inns))
            new_goals = (
                _dedup_tuple(enr_existing.reference_goals_es, upg.add_reference_goals_es)
                if upg.add_reference_goals_es
                else enr_existing.reference_goals_es
            )
            enrichment_map[upg.guideline_id] = _dc_replace(
                enr_existing,
                treatment_lines=tuple(new_lines),
                reference_goals_es=new_goals,
            )

        # 3. Drug roles (populates both single-primary `DRUG_GUIDELINE_ROLES` and multi-indication `DRUG_GUIDELINE_ROLES_MULTI`)
        for r in pack.drug_roles:
            note_txt = r.grade_system_note_es or grade_notes.get(r.grade_note_key, grade_notes["GRADE_STRONG_MOD"])
            spec = role_cls(
                guideline_id=r.guideline_id,
                condition_label_es=r.condition_label_es,
                treatment_line_code=r.treatment_line_code,
                treatment_line_label_es=r.treatment_line_label_es,
                guideline_short_es=r.guideline_short_es,
                recommendation_grade_es=r.recommendation_grade_es,
                grade_system_note_es=note_txt,
                clinical_rationale_es=r.clinical_rationale_es,
                patient_plain_es=r.patient_plain_es,
                secondary_matches_es=tuple(r.secondary_matches_es),
            )
            for inn in r.inns:
                key = inn.strip().lower()
                bucket = roles_multi.setdefault(key, [])
                if not any(existing.guideline_id == spec.guideline_id for existing in bucket):
                    if r.primary_override:
                        bucket.insert(0, spec)
                    else:
                        bucket.append(spec)
                if r.primary_override or key not in roles_primary:
                    roles_primary[key] = spec

            # 3b. Auto-sync every pack drug_role INN into GUIDELINE_ENRICHMENT treatment_lines (eliminates 113 pack_03 drift pairs!)
            enr_target = enrichment_map.get(r.guideline_id)
            if enr_target is not None and enr_target.treatment_lines:
                target_lcode = "first_line" if r.treatment_line_code == "first_line_comorbidity" else r.treatment_line_code
                inns_lower = [x.strip().lower() for x in r.inns]
                already_in_any = {m for tl in enr_target.treatment_lines for m in tl.member_inns}
                missing_inns = [x for x in inns_lower if x not in already_in_any]
                if missing_inns:
                    new_lines = list(enr_target.treatment_lines)
                    matched_idx = next(
                        (i for i, tl in enumerate(new_lines) if tl.line_code == target_lcode),
                        None,
                    )
                    if matched_idx is None:
                        # Fallback to closest existing treatment line bucket
                        matched_idx = len(new_lines) - 1
                    tl = new_lines[matched_idx]
                    new_lines[matched_idx] = _dc_replace(tl, member_inns=_dedup_tuple(tl.member_inns, missing_inns))
                    enrichment_map[r.guideline_id] = _dc_replace(enr_target, treatment_lines=tuple(new_lines))


def apply_packs_to_exploratory_ebm(
    ebm_map: dict[str, tuple[Any, ...]],
    opt_cls: type[Any],
) -> None:
    """Apply exploratory MBE options from declarative packs."""
    for pack in load_registered_guideline_packs():
        for opt in pack.exploratory_options:
            existing = list(ebm_map.get(opt.guideline_id, ()))
            if any(x.option_id == opt.option_id for x in existing):
                continue
            existing.append(
                opt_cls(
                    option_id=opt.option_id,
                    guideline_id=opt.guideline_id,
                    scenario_codes=tuple(opt.scenario_codes),
                    when_absent_or_needed_es=opt.when_absent_or_needed_es,
                    drug_or_class_es=opt.drug_or_class_es,
                    example_inns_en=tuple(opt.example_inns_en),
                    example_drugs_es=tuple(opt.example_drugs_es),
                    evidence_grade_es=opt.evidence_grade_es,
                    evidence_certainty_tier=opt.evidence_certainty_tier,
                    evidence_scale_note_es=opt.evidence_scale_note_es,
                    benefit_vs_first_line_es=opt.benefit_vs_first_line_es,
                    usage_recommendations_es=tuple(opt.usage_recommendations_es),
                    cautions_and_monitoring_es=tuple(opt.cautions_and_monitoring_es),
                    patient_plain_es=opt.patient_plain_es,
                    official_source_url=opt.official_source_url,
                    avoid_in_pregnancy=opt.avoid_in_pregnancy,
                    avoid_in_pediatric_u8=opt.avoid_in_pediatric_u8,
                    renal_caution_ckd=opt.renal_caution_ckd,
                    hepatic_caution=opt.hepatic_caution,
                    allergy_tags=tuple(opt.allergy_tags),
                    older_adult_caution=opt.older_adult_caution,
                    relevant_when_inns=tuple(opt.relevant_when_inns),
                    relevant_when_profile_flags=tuple(opt.relevant_when_profile_flags),
                    replaces_inns_en=tuple(opt.replaces_inns_en),
                )
            )
            ebm_map[opt.guideline_id] = tuple(existing)


def apply_packs_to_lab_catalog(
    exams_list: list[Any],
    exam_by_id: dict[str, Any],
    exam_cls: type[Any],
    bracket_cls: type[Any],
) -> None:
    """Apply new dual-lens lab exams and trigger upgrades from declarative packs."""
    for pack in load_registered_guideline_packs():
        for ex in pack.lab_exams:
            if ex.exam_id in exam_by_id:
                continue
            spec = exam_cls(
                exam_id=ex.exam_id,
                category_code=ex.category_code,
                category_label_es=ex.category_label_es,
                priority_rank=ex.priority_rank,
                title_clinical_es=ex.title_clinical_es,
                title_patient_es=ex.title_patient_es,
                short_code=ex.short_code,
                typical_timing_es=ex.typical_timing_es,
                trigger_drug_inns=tuple(ex.trigger_drug_inns),
                trigger_indications=tuple(ex.trigger_indications),
                trigger_on_ckd=ex.trigger_on_ckd,
                trigger_on_hepatic=ex.trigger_on_hepatic,
                trigger_on_older_adult_polypharmacy=ex.trigger_on_older_adult_polypharmacy,
                one_sentence_es=ex.one_sentence_es,
                what_it_is_es=ex.what_it_is_es,
                what_it_is_not_es=ex.what_it_is_not_es,
                hold_pill_until_after_draw=ex.hold_pill_until_after_draw,
                hold_pill_instruction_es=ex.hold_pill_instruction_es,
                fasting_required_es=ex.fasting_required_es,
                exam_day_prep_steps_es=tuple(ex.exam_day_prep_steps_es),
                expected_timeline_es=ex.expected_timeline_es,
                do_not_stop_reminder_es=ex.do_not_stop_reminder_es,
                doctor_questions_es=tuple(ex.doctor_questions_es),
                reference_brackets=tuple(
                    bracket_cls(
                        bracket_id=b.bracket_id,
                        bracket_label_es=b.bracket_label_es,
                        severity_tone=b.severity_tone,
                        clinical_meaning_es=b.clinical_meaning_es,
                        drug_considerations_es=b.drug_considerations_es,
                        source_citation_es=b.source_citation_es,
                    )
                    for b in ex.reference_brackets
                ),
                reference_source_label_es=ex.reference_source_label_es,
                reference_source_url=ex.reference_source_url,
                evidence_year=ex.evidence_year,
            )
            exams_list.append(spec)
            exam_by_id[ex.exam_id] = spec

        for upg in pack.lab_upgrades:
            existing = exam_by_id.get(upg.exam_id)
            if existing is None:
                continue
            changes: dict[str, Any] = {}
            if upg.add_trigger_drug_inns:
                changes["trigger_drug_inns"] = _dedup_tuple(existing.trigger_drug_inns, upg.add_trigger_drug_inns)
            if upg.add_trigger_indications:
                changes["trigger_indications"] = _dedup_tuple(existing.trigger_indications, upg.add_trigger_indications)
            if changes:
                updated = _dc_replace(existing, **changes)
                exam_by_id[upg.exam_id] = updated
                for idx, item in enumerate(exams_list):
                    if item.exam_id == upg.exam_id:
                        exams_list[idx] = updated
                        break


def apply_packs_to_comparative_profiles(
    profiles_map: dict[str, Any],
    profile_cls: type[Any],
) -> None:
    """Apply duplication head-to-head comparative profiles from declarative packs."""
    for pack in load_registered_guideline_packs():
        for cp in pack.comparative_profiles:
            key = cp.inn_en.strip().lower()
            if key in profiles_map:
                continue
            profiles_map[key] = profile_cls(
                mechanism_es=cp.mechanism_es,
                guideline_edge_es=cp.guideline_edge_es,
                public_formulary_tier=cp.public_formulary_tier,
                renal_advantage=cp.renal_advantage,
                renal_caution_severe=cp.renal_caution_severe,
                high_intensity_statin=cp.high_intensity_statin,
                no_cyp3a4=cp.no_cyp3a4,
                no_cyp2c19=cp.no_cyp2c19,
                low_acb_elderly_edge=cp.low_acb_elderly_edge,
                extra_pros_es=tuple(cp.extra_pros_es),
                extra_cons_es=tuple(cp.extra_cons_es),
            )


def apply_packs_to_guidelines_i18n(guidelines_en: dict[str, dict[str, Any]], guidelines_pt: dict[str, dict[str, Any]]) -> None:
    """Merge EN/PT guideline translations from approved declarative packs (key-level merge preserves existing overlays)."""
    for pack in load_registered_guideline_packs():
        en_g = pack.i18n_en.get("guidelines", {})
        if isinstance(en_g, dict):
            for gid, payload in en_g.items():
                if isinstance(payload, dict):
                    guidelines_en.setdefault(gid, {}).update(payload)
        pt_g = pack.i18n_pt.get("guidelines", {})
        if isinstance(pt_g, dict):
            for gid, payload in pt_g.items():
                if isinstance(payload, dict):
                    guidelines_pt.setdefault(gid, {}).update(payload)


def apply_packs_to_labs_i18n(labs_en: dict[str, dict[str, Any]], labs_pt: dict[str, dict[str, Any]]) -> None:
    """Merge EN/PT lab exam translations from approved declarative packs."""
    for pack in load_registered_guideline_packs():
        en_l = pack.i18n_en.get("labs", {})
        if isinstance(en_l, dict):
            for exam_id, payload in en_l.items():
                if isinstance(payload, dict):
                    # Convert list brackets to tuple to match LABS_EN format cleanly
                    norm = dict(payload)
                    if isinstance(norm.get("brackets"), dict):
                        norm["brackets"] = {k: tuple(v) for k, v in norm["brackets"].items()}
                    labs_en[exam_id] = norm
        pt_l = pack.i18n_pt.get("labs", {})
        if isinstance(pt_l, dict):
            for exam_id, payload in pt_l.items():
                if isinstance(payload, dict):
                    norm = dict(payload)
                    if isinstance(norm.get("brackets"), dict):
                        norm["brackets"] = {k: tuple(v) for k, v in norm["brackets"].items()}
                    labs_pt[exam_id] = norm
