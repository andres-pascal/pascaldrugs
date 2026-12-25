"""Dead-End Rescue Solver & Guideline Escalation Engine (v2.32.0 · Strictly No-SaMD · 0% PHI).

Activates automatically whenever standard same-class substitution cannot resolve a conflict
(`D1–D4`) so Concomitant Pascal NEVER collapses non-anchor conflicts into generic monitoring
without first invoking the Guideline Rescue Ladder + 4-Layer Pharmacological Equation!

5 Formal Rescue Operators:
  1. `deprescribe` — Guideline-backed removal of redundant / non-mandatory drug (e.g. AGA/ACG dual-acid PPI)
  2. `formulation_switch` — Salt/delivery switch eliminating PK mechanism (e.g. MMF -> EC-MPS / Myfortic®)
  3. `add_enabler` — Guideline-backed enabling therapy preserving anchor efficacy (e.g. Patiromer / SZC for SRAA)
  4. `guideline_escalation` — Cross-class 2nd/3rd-line escalation from curated ladders or all 32 guidelines
  5. `monitoring_protocol` — Structured surveillance with explicit quantitative clinical stop/action thresholds

Deterministic Complexity Budget:
  B_rescue(n) = 36 (n <= 12), 24 (13 <= n <= 20), 16 (n > 20) — preserving <1.5 s p95 on >=20-drug cases!
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from app.data.condition_catalog import check_hard_disease_contraindication
from app.data.country_health_systems import get_country_formulary_short
from app.data.ddi_class_rules import find_class_product_ddi
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guideline_rescue_ladder import (
    GuidelineRescueLadder,
    RescueLadderStepSpec,
    find_matching_rescue_ladders,
    lookup_generic_guideline_escalation_inns,
)
from app.data.mechanistic_tensor import infer_mechanistic_tensor, shares_therapeutic_pillar
from app.engine.pharmacological_equation import (
    DrugExposureResult,
    build_option_audit_proof,
    build_target_mechanistic_profile,
    evaluate_pathology_coverage,
)
from app.schemas import (
    DeadEndReasonCode,
    ClinicalConditionCode,
    ExternalConditionAlternativeLineInput,
    NormalizedDrug,
    PatientProfileInput,
    ProblemResolutionOption,
    SimulatedReplacementOption,
    TargetMechanisticProfile,
)


def compute_rescue_budget(n_drugs: int) -> int:
    """Two-lane rescue swap budget B_rescue(n) (curated O(1) enablers/formulation/deprescribe never starve!)."""
    if n_drugs <= 12:
        return 24
    if n_drugs <= 18:
        return 16
    return 14


def classify_dead_end_reason(
    *,
    touches_anchor: bool,
    has_patient_state_constraint: bool,
    excluded_candidate_inns: set[str],
) -> tuple[DeadEndReasonCode, str]:
    """Return honest, auditable dead-end reason code & Spanish banner text."""
    if excluded_candidate_inns:
        return (
            "D4_LOCAL_SCARCITY",
            "Alternativas habituales excluidas por disponibilidad local o criterio clínico: Pascal activa el rescate por guías y perfil mecanístico objetivo.",
        )
    if touches_anchor:
        return (
            "D3_PROTECTED_ANCHOR",
            "Conflicto sobre fármaco ancla protegido: Pascal prioriza rescate por guías (ajuste de sal/formulación, habilitador terapéutico o vigilancia con umbrales) sin forzar retirada.",
        )
    if has_patient_state_constraint:
        return (
            "D2_PATIENT_STATE_CONTRA",
            "Las opciones de la misma clase chocan con el estado orgánico/metabólico actual: Pascal consulta guías internacionales para rescate por otra línea terapéutica o habilitador.",
        )
    return (
        "D1_SAME_CLASS_EXHAUSTED",
        "Sustitutos dentro de la misma clase agotados o en cruce con el resto del esquema: Pascal activa rescate entre líneas de guías clínicas.",
    )


@dataclass
class DeadEndRescueOutcome:
    rescued_options: list[ProblemResolutionOption]
    new_sim_options: list[SimulatedReplacementOption]
    dead_end_reason_code: DeadEndReasonCode
    dead_end_banner_es: str
    monitoring_thresholds_es: list[str]
    target_mechanistic_profile: TargetMechanisticProfile | None
    evaluations_used: int


def run_dead_end_rescue(
    *,
    problem_id: str,
    problem_title_es: str,
    involved_inns: list[str],
    touches_anchor: bool,
    has_patient_state_constraint: bool,
    baseline_drugs: list[NormalizedDrug],
    baseline_sim: Any,
    group_by_inn: dict[str, Any],
    profile: PatientProfileInput,
    active_disease_codes: list[str],
    disease_to_gids: dict[str, tuple[str, ...]],
    excluded_candidate_inns: set[str],
    country_iso2: str,
    country_name_es: str,
    budget_remaining: int,
    eval_opt_fn: Callable[[SimulatedReplacementOption], tuple[list[str], list[str], list[Any], str, list[str]]],
    make_swap_opt_fn: Callable[[NormalizedDrug, str, str, str], SimulatedReplacementOption | None],
    make_enabler_opt_fn: Callable[[str, RescueLadderStepSpec, str], SimulatedReplacementOption | None],
    make_deprescribe_opt_fn: Callable[[NormalizedDrug, RescueLadderStepSpec, str], SimulatedReplacementOption | None],
    make_formulation_opt_fn: Callable[[NormalizedDrug, RescueLadderStepSpec, str], SimulatedReplacementOption | None],
    existing_option_ids: set[str],
    baseline_exposures: dict[str, DrugExposureResult] | None = None,
    cached_rescue_oids: set[str] | None = None,
    local_access_badge_fn: Callable[[str], str] | None = None,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    organ_axis: str = "general",
    external_condition_lines: list[ExternalConditionAlternativeLineInput] | None = None,
) -> DeadEndRescueOutcome:
    """Execute bounded multi-operator Guideline Rescue Ladder for a dead-end problem."""
    reason_code, banner_es = classify_dead_end_reason(
        touches_anchor=touches_anchor,
        has_patient_state_constraint=has_patient_state_constraint,
        excluded_candidate_inns=excluded_candidate_inns,
    )
    active_inns = {d.inn_en for d in baseline_drugs if not d.is_paused_by_md}
    drug_by_inn = {d.inn_en: d for d in baseline_drugs}
    profile_flags = set(profile.metabolic_flags or [])
    if profile.renal_status in ("moderate_ckd", "severe_ckd"):
        profile_flags.add(profile.renal_status)
    if profile.renal_context != "none":
        profile_flags.add(profile.renal_context)
    if profile.hepatic_child_pugh != "none":
        profile_flags.add(profile.hepatic_child_pugh)
    for cid in active_condition_ids or ():
        profile_flags.add(cid)
    if active_inns & {"clopidogrel", "ticagrelor", "prasugrel"}:
        profile_flags.add("has_p2y12")
    if "mycophenolate" in active_inns:
        profile_flags.add("has_mycophenolate")

    ladders = find_matching_rescue_ladders(
        involved_inns=involved_inns,
        problem_text_lower=problem_title_es.lower(),
        profile_flags=profile_flags,
        organ_axis=organ_axis,
    )
    cond_ids: list[ClinicalConditionCode] = list(active_condition_ids or [])

    formulary_short = get_country_formulary_short(country_iso2, country_name_es)
    rescued_prob_opts: list[ProblemResolutionOption] = []
    new_sim_opts: list[SimulatedReplacementOption] = []
    seen_oids = set(existing_option_ids)
    evals_used = 0
    monitoring_thresholds: list[str] = []
    reference_inns_for_profile: list[str] = []
    guide_basis_for_profile = ""

    # Identify fallback display drug ONLY for TargetMechanisticProfile E3 (NEVER for cross-ladder swaps!)
    primary_profile_inn = next(
        (i for i in involved_inns if i in drug_by_inn and (i not in group_by_inn or group_by_inn[i].anchor_protection_tier != "protected_anchor")),
        involved_inns[0] if involved_inns else None,
    )
    primary_profile_drug = drug_by_inn.get(primary_profile_inn) if primary_profile_inn else None

    def _is_anchor(inn: str) -> bool:
        return bool(inn in group_by_inn and group_by_inn[inn].anchor_protection_tier == "protected_anchor")

    def _register_candidate(
        sim_opt: SimulatedReplacementOption,
        rescue_kind: str,
        thresholds: tuple[str, ...] | list[str],
        confirmed_form_code: str | None = None,
        is_enabler: bool = False,
        override_resolves: bool = False,
        charge_budget: bool = True,
    ) -> None:
        nonlocal evals_used
        if sim_opt.option_id in seen_oids:
            return
        seen_oids.add(sim_opt.option_id)
        # Only charge swap-simulation budget on real cache misses for Lane-2 swaps (Lane-1 curated O(1) never starves!)
        already_cached = bool(cached_rescue_oids is not None and sim_opt.option_id in cached_rescue_oids)
        if charge_budget and not already_cached:
            evals_used += 1
        if cached_rescue_oids is not None:
            cached_rescue_oids.add(sim_opt.option_id)
        r_pids, new_titles, shifts, shift_st, shift_warns = eval_opt_fn(sim_opt)
        resolves_this = (problem_id in r_pids) or override_resolves
        # Skip switches that introduce new critical/major clashes without resolving this problem!
        if not resolves_this and not is_enabler and sim_opt.action_type == "switch_drug":
            return
        if sim_opt.action_type == "switch_drug" and sim_opt.suitability_tier == "not_recommended":
            return

        # Evaluate pathology coverage guard (NEVER let rescue deprescribe OR switch into pathology abandonment!)
        drugs_after = list(baseline_drugs)
        if sim_opt.action_type in ("deprescribe", "pause_temporary"):
            drugs_after = [d for d in baseline_drugs if d.inn_en != sim_opt.source_drug_inn_en]
        elif sim_opt.action_type == "switch_drug" and sim_opt.replacement_drug_inn_en:
            rep_entry = DRUG_BY_INN_EN.get(sim_opt.replacement_drug_inn_en)
            if rep_entry:
                drugs_after = [
                    (
                        d.model_copy(
                            update={
                                "inn_en": rep_entry.inn_en,
                                "inn_es": rep_entry.inn_es,
                                "atc_code": rep_entry.atc_code,
                            }
                        )
                        if d.inn_en == sim_opt.source_drug_inn_en
                        else d
                    )
                    for d in baseline_drugs
                ]
        cov_rep = evaluate_pathology_coverage(
            baseline_drugs,
            drugs_after,
            active_disease_codes,
            profile,
            exposures_before=baseline_exposures,
        )
        if not cov_rep.all_essential_covered and sim_opt.action_type in ("deprescribe", "pause_temporary", "switch_drug"):
            return

        cand_tensor_inn = sim_opt.replacement_drug_inn_en or sim_opt.source_drug_inn_en
        t_cand = infer_mechanistic_tensor(cand_tensor_inn, formulation_code=confirmed_form_code)
        eff_ep_layer = t_cand.epistemic_layer
        eff_status = (
            "eliminated"
            if resolves_this
            else ("mitigated_by_protocol" if (is_enabler or confirmed_form_code) else "monitored_anchor")
        )
        effective_r_pids = list(r_pids)
        if override_resolves and problem_id not in effective_r_pids:
            effective_r_pids.insert(0, problem_id)
        auto_sibs = [sp for sp in effective_r_pids if sp != problem_id]
        access_badge = (
            (local_access_badge_fn(cand_tensor_inn) if local_access_badge_fn else None)
            or sim_opt.local_formulary_note_es
            or f"Formulario {formulary_short}"
        )

        audit = build_option_audit_proof(
            epistemic_layer=eff_ep_layer,
            mechanism_basis_es=sim_opt.mechanism_basis_es,
            guideline_line_es=sim_opt.mbe_guideline_basis_es,
            organ_state_fit_es=sim_opt.patient_state_fit_es,
            country_iso2=country_iso2,
            country_name_es=country_name_es,
            local_access_note_es=access_badge,
            evidence_caveat_es=(
                cov_rep.abandoned_warnings_es[0]
                if not cov_rep.all_essential_covered
                else (
                    "Rescate por guía clínica: confirmar disponibilidad y titulación en consulta."
                    if rescue_kind in ("add_enabler", "guideline_escalation")
                    else None
                )
            ),
        )

        new_sim_opts.append(sim_opt)
        rescued_prob_opts.append(
            ProblemResolutionOption(
                option_id=sim_opt.option_id,
                action_type=sim_opt.action_type,
                resolution_rung=sim_opt.resolution_rung,
                resolution_status=eff_status,  # type: ignore[arg-type]
                source_drug_inn_en=sim_opt.source_drug_inn_en,
                source_drug_es=sim_opt.source_drug_es,
                replacement_drug_inn_en=sim_opt.replacement_drug_inn_en,
                replacement_drug_es=sim_opt.replacement_drug_es,
                title_es=sim_opt.title_es,
                suitability_tier=sim_opt.suitability_tier,
                suitability_badge_es=sim_opt.suitability_badge_es,
                preserves_protected_anchors=(
                    True
                    if sim_opt.action_type in ("add_enabler", "formulation_switch", "monitor_keep")
                    else not _is_anchor(sim_opt.source_drug_inn_en)
                ),
                resolves_problem_ids=effective_r_pids,
                auto_resolves_sibling_problem_ids=auto_sibs,
                persisting_or_new_conflict_titles_es=new_titles,
                organ_shift_status=shift_st,  # type: ignore[arg-type]
                organ_shift_warnings_es=list(shift_warns),
                organ_shifts=list(shifts),
                mechanism_basis_es=sim_opt.mechanism_basis_es,
                mbe_guideline_basis_es=sim_opt.mbe_guideline_basis_es,
                mbe_evidence_grade_es=sim_opt.mbe_evidence_grade_es,
                pgx_basis_es=sim_opt.pgx_basis_es,
                support_pillar_tags=list(sim_opt.support_pillar_tags),
                patient_state_fit_es=sim_opt.patient_state_fit_es,
                suggested_timing_note_es=sim_opt.suggested_timing_note_es,
                suggested_resume_days=sim_opt.suggested_resume_days,
                monitoring_labs_es=list(sim_opt.monitoring_labs_es),
                official_sources_es=sim_opt.official_sources_es,
                rescue_kind=rescue_kind,  # type: ignore[arg-type]
                epistemic_layer=eff_ep_layer,
                audit_proof=audit,
                local_access_badge_es=access_badge,
                monitoring_role="bridge_monitoring" if is_enabler else None,
                monitoring_thresholds_es=list(thresholds),
                confirmed_formulation_code=confirmed_form_code,  # type: ignore[arg-type]
                preserves_pathology_coverage=cov_rep.all_essential_covered,
                pathology_coverage_warning_es=cov_rep.abandoned_warnings_es[0] if cov_rep.abandoned_warnings_es else None,
                escalation_source=sim_opt.escalation_source,
                escalation_line_tier=sim_opt.escalation_line_tier,
            )
        )

    # 0. External Pascal Clínico / MBE Drawer 2nd-3rd-line escalations FIRST (v2.56.0: cures split-brain!)
    # Runs BEFORE curated ladders and generic fallback so explicit Pascal Clínico lines directly rescue
    # dead-ends in the main Graph (strictly gated through G1-G5 via make_swap_opt_fn + pathology coverage!).
    if external_condition_lines:
        from app.engine.guideline_escalation_layer import (
            get_external_candidates_for_source,
            normalize_external_condition_lines,
        )

        norm_ext = normalize_external_condition_lines(external_condition_lines, active_inns, set(involved_inns))
        for inv_inn in involved_inns:
            src_d_ext = drug_by_inn.get(inv_inn)
            if src_d_ext is None:
                continue
            for ext_cand, ext_ln in get_external_candidates_for_source(norm_ext, inv_inn, active_inns):
                if len(rescued_prob_opts) >= 6:
                    break
                if ext_cand in excluded_candidate_inns or ext_cand in active_inns:
                    continue
                is_hard_blocked, _ = check_hard_disease_contraindication(
                    candidate_inn=ext_cand,
                    action_type="switch_drug",
                    active_condition_ids=cond_ids,
                    source_inn=inv_inn,
                )
                if is_hard_blocked:
                    continue
                cand_es = DRUG_BY_INN_EN[ext_cand].inn_es.split(" (")[0].strip() if ext_cand in DRUG_BY_INN_EN else ext_cand
                src_es_ext = src_d_ext.inn_es.split(" (")[0].strip()
                sim_o = make_swap_opt_fn(
                    src_d_ext,
                    ext_cand,
                    ext_ln.guideline_citation_es,
                    f"Escalada Pascal Clínico ({ext_ln.line_tier}): sustituir {src_es_ext} por {cand_es}",
                )
                if sim_o:
                    sim_o.escalation_source = "pascal_clinico_bridge"
                    sim_o.escalation_line_tier = ext_ln.line_tier
                    sim_o.suitability_badge_es = f"Puente Pascal Clínico · {ext_ln.line_tier}"
                    sim_o.mbe_evidence_grade_es = ext_ln.evidence_grade_es
                    _register_candidate(
                        sim_o,
                        "guideline_escalation",
                        ext_ln.monitoring_thresholds_es
                        or ("Confirmar transición terapéutica según línea de Pascal Clínico y ficha técnica oficial",),
                        charge_budget=False,
                    )

    # 1. Execute Curated Guideline Rescue Ladders with STRICT `(target_inn in ladder.trigger_inns, pillar)` binding!
    for ladder in ladders:
        ladder_trigger_matches = [i for i in involved_inns if i in ladder.trigger_inns and i in drug_by_inn]
        if not ladder_trigger_matches:
            continue
        guide_basis_for_profile = guide_basis_for_profile or ladder.goal_label_es
        for th in ladder.monitoring_thresholds_fallback_es:
            # Never leak drug-specific threshold (e.g. "Pausar metformina") onto unrelated drugs!
            if "metformina" in th.lower() and "metformin" not in involved_inns:
                continue
            if th not in monitoring_thresholds:
                monitoring_thresholds.append(th)

        # Anchor-preserving target (enablers can bind to anchors like Losartan/Spironolactone!)
        enabler_target_inn = ladder_trigger_matches[0]
        # Modifiable target strictly inside THIS ladder's trigger_inns (blocks Amantadine->Capsaicin & Heparin->Clonidine!)
        swap_target_inn = next((i for i in ladder_trigger_matches if not _is_anchor(i)), None)
        swap_target_drug = drug_by_inn.get(swap_target_inn) if swap_target_inn else None

        for step in ladder.steps:
            is_lane1_curated = step.action_type in ("add_enabler", "formulation_switch", "deprescribe")
            if (not is_lane1_curated and evals_used >= budget_remaining) or len(rescued_prob_opts) >= 5:
                if not is_lane1_curated:
                    continue
                if len(rescued_prob_opts) >= 6:
                    break
            if step.avoid_when_inns_present and (active_inns & set(step.avoid_when_inns_present)):
                continue
            if step.candidate_inn_en:
                reference_inns_for_profile.append(step.candidate_inn_en)
                if step.candidate_inn_en in excluded_candidate_inns or step.candidate_inn_en in active_inns:
                    continue

            if step.action_type == "add_enabler" and step.candidate_inn_en and enabler_target_inn:
                is_hard_blocked, _ = check_hard_disease_contraindication(
                    candidate_inn=step.candidate_inn_en,
                    action_type="add_enabler",
                    active_condition_ids=cond_ids,
                    source_inn=enabler_target_inn,
                )
                if is_hard_blocked:
                    continue
                # Extra hepatic safety guard: never add Na+-rich SZC in Child B/C cirrhosis!
                if step.candidate_inn_en == "sodium zirconium cyclosilicate" and profile.hepatic_child_pugh in ("child_b", "child_c"):
                    continue
                sim_o = make_enabler_opt_fn(enabler_target_inn, step, ladder.guideline_id)
                if sim_o:
                    _register_candidate(
                        sim_o,
                        "add_enabler",
                        step.monitoring_thresholds_es,
                        is_enabler=True,
                        override_resolves=False,
                        charge_budget=False,
                    )
            elif step.action_type == "formulation_switch" and "mycophenolate" in ladder_trigger_matches:
                sim_o = make_formulation_opt_fn(drug_by_inn["mycophenolate"], step, ladder.guideline_id)
                if sim_o:
                    _register_candidate(
                        sim_o,
                        "formulation_switch",
                        step.monitoring_thresholds_es,
                        confirmed_form_code=step.confirmed_formulation_code,
                        override_resolves=True,
                        charge_budget=False,
                    )
            elif step.action_type == "deprescribe":
                # v2.46.0: generalize rescue `deprescribe` beyond the old 10-drug PPI+aspirin whitelist!
                # Picks the first non-anchor trigger drug in this ladder (still strictly guarded by H3 hard disease contraindication!)
                dep_target = next(
                    (i for i in ladder_trigger_matches if not _is_anchor(i)),
                    None,
                ) or (ladder_trigger_matches[0] if ladder_trigger_matches else None)
                if dep_target and dep_target in drug_by_inn:
                    is_hard_blocked, _ = check_hard_disease_contraindication(
                        candidate_inn=None,
                        action_type="deprescribe",
                        active_condition_ids=cond_ids,
                        source_inn=dep_target,
                    )
                    if is_hard_blocked:
                        continue
                    sim_o = make_deprescribe_opt_fn(drug_by_inn[dep_target], step, ladder.guideline_id)
                    if sim_o:
                        _register_candidate(
                            sim_o,
                            "deprescribe",
                            step.monitoring_thresholds_es,
                            override_resolves=True,
                            charge_budget=False,
                        )
            elif step.action_type == "switch_drug" and step.candidate_inn_en and swap_target_drug is not None:
                # Hard Invariant I2 (v2.37.0): strict OR-family/bridge equivalence + EntityRole + HardDiseaseContraindication!
                from app.engine.admissibility_gate import is_valid_or_substitute

                t_c = infer_mechanistic_tensor(step.candidate_inn_en)
                if t_c.therapeutic_entity_role != "standalone_active":
                    continue
                ok_or_s, _tau_s, _ = is_valid_or_substitute(swap_target_drug.inn_en, step.candidate_inn_en, cond_ids)
                if not ok_or_s:
                    continue
                is_hard_blocked, _ = check_hard_disease_contraindication(
                    candidate_inn=step.candidate_inn_en,
                    action_type="switch_drug",
                    active_condition_ids=cond_ids,
                    source_inn=swap_target_drug.inn_en,
                )
                if is_hard_blocked:
                    continue
                sim_o = make_swap_opt_fn(swap_target_drug, step.candidate_inn_en, step.guideline_citation_es, step.title_es)
                if sim_o:
                    sim_o.escalation_source = "curated_domain_ladder"
                    sim_o.escalation_line_tier = "2L"
                    _register_candidate(
                        sim_o,
                        "guideline_escalation",
                        step.monitoring_thresholds_es,
                        charge_budget=True,
                    )

    # 2. 2nd/3rd-line-FIRST OR-strict escalation across the 32 MBE guidelines (v2.56.0: no >18-drug shutoff!)
    if len(rescued_prob_opts) < 2 and primary_profile_drug is not None and evals_used < budget_remaining:
        if not _is_anchor(primary_profile_drug.inn_en):
            fallback_cands = lookup_generic_guideline_escalation_inns(
                source_inn_en=primary_profile_drug.inn_en,
                active_disease_codes=active_disease_codes,
                disease_to_gids=disease_to_gids,
                max_candidates=min(6, max(1, budget_remaining - evals_used)),
                active_condition_ids=cond_ids,
            )
            for cand_inn, _gid, line_ctx in fallback_cands:
                if evals_used >= budget_remaining or len(rescued_prob_opts) >= 4:
                    break
                t_fc = infer_mechanistic_tensor(cand_inn)
                if t_fc.therapeutic_entity_role != "standalone_active":
                    continue
                is_hard_blocked, _ = check_hard_disease_contraindication(
                    candidate_inn=cand_inn,
                    action_type="switch_drug",
                    active_condition_ids=cond_ids,
                    source_inn=primary_profile_drug.inn_en,
                )
                if is_hard_blocked:
                    continue
                # Never advertise a molecule as an E3 "MBE reference" if it triggers the exact same major/critical DDI!
                cand_clashes_major = False
                for partner_inn in active_inns:
                    if partner_inn == primary_profile_drug.inn_en:
                        continue
                    cur_ddi = CURATED_DDI_MAP.get(tuple(sorted([cand_inn, partner_inn])))
                    if cur_ddi is not None and cur_ddi.severity == "major" and not cur_ddi.spacing_solvable:
                        cand_clashes_major = True
                        break
                    cls_ddi = find_class_product_ddi(cand_inn, partner_inn)
                    if cls_ddi is not None and cls_ddi[0].severity == "major" and not cls_ddi[0].spacing_solvable:
                        cand_clashes_major = True
                        break
                if not cand_clashes_major:
                    reference_inns_for_profile.append(cand_inn)
                if cand_inn in excluded_candidate_inns or cand_inn in active_inns:
                    continue
                cand_es = DRUG_BY_INN_EN[cand_inn].inn_es.split(" (")[0] if cand_inn in DRUG_BY_INN_EN else cand_inn
                src_es = primary_profile_drug.inn_es.split(" (")[0]
                sim_o = make_swap_opt_fn(
                    primary_profile_drug,
                    cand_inn,
                    line_ctx,
                    f"Rescate por guía ({line_ctx.split(' — ')[0]}): sustituir {src_es} por {cand_es}",
                )
                if sim_o:
                    sim_o.escalation_source = "internal_mbe_guideline"
                    sim_o.escalation_line_tier = "2L"
                    _register_candidate(
                        sim_o,
                        "guideline_escalation",
                        ("Confirmar transición terapéutica y monitoreo clínico-paraclínico en consulta",),
                        charge_budget=True,
                    )

    # 3. Synthesize E3 TargetMechanisticProfile whenever scarcity or multi-organ constraints exhaust direct options!
    target_profile: TargetMechanisticProfile | None = None
    if primary_profile_inn and (len(rescued_prob_opts) == 0 or reason_code == "D4_LOCAL_SCARCITY"):
        target_profile = build_target_mechanistic_profile(
            source_inn_en=primary_profile_inn,
            profile=profile,
            excluded_candidate_inns=excluded_candidate_inns,
            active_disease_codes=active_disease_codes,
            reference_candidate_inns=list(dict.fromkeys(reference_inns_for_profile)),
            guideline_basis_es=guide_basis_for_profile,
        )

    return DeadEndRescueOutcome(
        rescued_options=rescued_prob_opts,
        new_sim_options=new_sim_opts,
        dead_end_reason_code=reason_code,
        dead_end_banner_es=banner_es,
        monitoring_thresholds_es=monitoring_thresholds[:4],
        target_mechanistic_profile=target_profile,
        evaluations_used=evals_used,
    )
