"""Joint Disease-Line Portfolio Optimizer — Pieza B (Ola 2 · v2.34.0 · No-SaMD · 0% PHI).

Optimizes FROM THE START over portfolios of atomic mono- and multi-drug therapeutic lines
`L = (L_1, ..., L_K)` across coupled clinical problems instead of isolated 1->1 drug swaps:

Pipeline (deterministic, zero external solver, <300 ms SLA):
1. Problem Clustering: groups active regimen drugs into atomic clinical problem slots
   (FA+ICP triple antithrombotic, HIV+HBV full ART backbone, COVID-19 antiviral, Gastric Acid,
   Epilepsy-Carbapenem bridge, Lithium-HTN, DM2-Hospital/CKD, H. pylori, UTI+MTX).
2. AC-0 Node Consistency (Hard Constraints H1, H2, H3, H6, H7):
   - H1: Allergies / cross-reactivity
   - H2: Organ/stratum/titration/renal-metabolite contraindications
   - H3: `HardDiseaseContraindication` + condition/HBV invariants (e.g. DOAC blocked in mechanical valve;
     DTG/3TC blocked in HBsAg+ HBV; famotidine blocked in LA C/D esophagitis)
   - H6: Confirmed Lane-1 CPIC PGx avoidance (e.g. Clopidogrel pruned in CYP2C19 PM!)
   - H7: Real 34-country availability `a(L, country_iso2, care_setting, excluded_inns) > 0`
3. Connected-Component Decomposition over the Problem Coupling Graph `G_P` + precomputed O(1)
   pairwise compatibility matrix `W_pair`.
4. Exact K-Best Branch-and-Bound with admissible upper bound (`|C| <= 5`) or Diverse Beam Search
   (`B = 24` if `|C| > 5`) with Forward Checking (H4 zero duplication + H5 critical DDI pruning)
   and pleiotropic union bonus `R(L) = Union_k B(L_k) U R_bg`.
5. Exact Coupled Snapshot Verification on Top-V portfolios (`V <= 8`) + 5D Pareto Frontier Ranking:
   `(residual_risk, guideline_line_distance, local_access_gap, disruption, epistemic_uncertainty)`.
"""

from __future__ import annotations

import collections
import time
from dataclasses import dataclass
from typing import Any, Callable

from app.data.clinical_line_catalog import (
    ATOMIC_THERAPEUTIC_LINES,
    LINE_EVIDENCE_WEIGHT,
    AtomicTherapeuticLine,
    compute_line_availability,
)
from app.data.condition_catalog import (
    CLINICAL_CONDITION_SPECS,
    check_hard_disease_contraindication,
)
from app.data.country_health_systems import get_country_formulary_short
from app.data.ddi_class_rules import find_class_product_ddi
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import DRUG_BY_INN_EN, find_local_drug
from app.data.mechanistic_tensor import compute_epistemic_min, infer_mechanistic_tensor
from app.data.pgx_diplotype_tables import normalize_pgx_gene, normalize_pgx_phenotype
from app.schemas import (
    ClinicalConditionCode,
    ExternalConditionAlternativeLineInput,
    NormalizedDrug,
    PatientProfileInput,
    PortfolioLineCandidate,
    PortfolioLineTransitionItem,
    PortfolioOptimizationSummary,
    SimulatedAlertCounts,
)


@dataclass(frozen=True)
class _ProblemSlot:
    problem_key: str
    condition_id: str
    condition_label_es: str
    baseline_inns: frozenset[str]
    candidates: tuple[_LineOption, ...]


@dataclass(frozen=True)
class _LineOption:
    line_id: str
    problem_key: str
    condition_id: str
    condition_label_es: str
    line_tier: str
    line_label_es: str
    inns: frozenset[str]
    is_keep: bool
    is_enabler: bool
    guideline_citation_es: str
    evidence_grade_es: str
    monitoring_thresholds_es: tuple[str, ...]
    access_score: float
    access_label_es: str
    unary_score: float
    epistemic_layer: str
    disruption_cost: float


def _confirmed_pgx_pairs(profile: PatientProfileInput) -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    for g in profile.known_genotypes or []:
        if g.evidence_status != "clinical_confirmed":
            continue
        gn = normalize_pgx_gene(g.gene)
        pn = normalize_pgx_phenotype(gn, g.phenotype) if g.phenotype else None
        if gn and pn:
            out.add((gn, pn))
    return out


def _passes_unary_hard_constraints(
    line: AtomicTherapeuticLine,
    baseline_inns: frozenset[str],
    active_condition_ids: list[ClinicalConditionCode],
    profile: PatientProfileInput,
    confirmed_pgx: set[tuple[str, str]],
    excluded_inns: set[str],
    allergy_blob: str,
) -> bool:
    cond_set = set(active_condition_ids)
    # H3: Condition-level forbidden rules (e.g. DTG/3TC forbidden in HBV+, DOAC forbidden in mech valve, famotidine in LA C/D)
    if line.forbidden_when_conditions and (cond_set & line.forbidden_when_conditions):
        return False
    # H6: Confirmed Lane-1 PGx avoidance
    if line.avoid_when_pgx_phenotypes and any(p in confirmed_pgx for p in line.avoid_when_pgx_phenotypes):
        return False

    has_severe_renal = profile.renal_status == "severe_ckd" or profile.renal_context in (
        "aki_unstable", "hemodialysis", "peritoneal_dialysis", "crrt",
    )
    has_any_ckd = profile.has_known_ckd or profile.renal_context != "none"
    nutr_flags = set(profile.nutritional_flags or [])
    from app.engine.admissibility_gate import (
        compute_blocked_by_state,
        evaluate_candidate_admissibility,
        is_allergy_blocked_for_inn,
    )

    blocked_state = compute_blocked_by_state(profile)
    is_hfref_hydral_isdn_combo = (
        {"hydralazine", "isosorbide dinitrate"}.issubset(line.required_inns)
        and "hfref_four_pillars" in cond_set
    )

    for inn in line.required_inns:
        if inn not in DRUG_BY_INN_EN:
            return False
        # H7: Local exclusion on newly introduced drugs
        if inn not in baseline_inns and inn in excluded_inns:
            return False
        # H1: ALL 10 AllergyTags via canonical allergy engine (0 substring hacks!)
        if inn not in baseline_inns:
            alg_blk, _ = is_allergy_blocked_for_inn(inn, profile)
            if alg_blk:
                return False
            # H2-state: 4-axis patient state constraints (Child B/C, AKI, HD, QTc, NPO, etc.)
            if inn in blocked_state:
                return False
            # Unified G1–G4 admissibility check (pediatrics, pregnancy/thiazide, lactation, outpatient route, beers, renal metabolites!)
            # Note: skip H3 inside evaluate_candidate_admissibility ONLY for `hydralazine` inside the validated
            # 2-drug atomic A-HeFT combo `{hydralazine, isosorbide dinitrate}` (still checked against cirrhosis below!).
            conds_for_gate = (
                [c for c in active_condition_ids if c != "hfref_four_pillars"]
                if (is_hfref_hydral_isdn_combo and inn == "hydralazine")
                else active_condition_ids
            )
            # IDSA/NIH PINETREE protocol: 3-day outpatient IV infusion center Remdesivir for covid19_high_risk_outpatient
            profile_for_gate = (
                profile.model_copy(update={"care_setting": "outpatient_complex"})
                if (line.condition_id == "covid19_high_risk_outpatient" and inn == "remdesivir" and profile.care_setting == "outpatient")
                else profile
            )
            verdict = evaluate_candidate_admissibility(
                source_inn=next(iter(sorted(baseline_inns)), ""),
                candidate_inn=inn,
                profile=profile_for_gate,
                active_inns=baseline_inns,
                active_condition_ids=conds_for_gate,
                excluded_inns=excluded_inns,
                action_type="add_enabler" if line.is_enabler_addon else "switch_drug",
                require_or_equivalence=False,
                require_local_available=False,
                check_class_ddi_partners=False,
                blocked_by_state_precomputed=blocked_state,
                allow_enabler_role=line.is_enabler_addon,
            )
            if not verdict.admissible:
                return False
        # H2: Tensor clinical restrictions (active renal metabolites, slow titration in hospital/acute, NPO oral)
        t = infer_mechanistic_tensor(inn)
        if inn not in baseline_inns:
            if t.therapeutic_entity_role != "standalone_active" and not line.is_enabler_addon:
                return False
            if t.active_renal_metabolite_risk == "avoid_ckd3_plus" and has_any_ckd:
                return False
            if t.active_renal_metabolite_risk == "avoid_ckd4_hd" and has_severe_renal:
                return False
            if t.onset_titration_profile == "slow_titration_weeks" and (
                profile.is_hospital_setting or "enteral_tube_sng_peg" in nutr_flags
            ):
                return False
            if "npo_fasting" in nutr_flags and inn in ("linagliptin", "metformin", "empagliflozin", "dapagliflozin"):
                return False
        # H3b: HardDiseaseContraindication per-drug check against every active condition
        conds_for_h3 = (
            [c for c in active_condition_ids if c != "hfref_four_pillars"]
            if (is_hfref_hydral_isdn_combo and inn == "hydralazine")
            else active_condition_ids
        )
        for src_inn in sorted(baseline_inns):
            blocked, _ = check_hard_disease_contraindication(
                candidate_inn=inn,
                action_type="add_enabler" if line.is_enabler_addon else "switch_drug",
                active_condition_ids=conds_for_h3,
                source_inn=src_inn,
            )
            if blocked:
                return False
    return True


def _precompute_pair_penalty(cand_inns: set[str]) -> dict[tuple[str, str], tuple[bool, float]]:
    """Fast O(1) pairwise compatibility matrix W_pair[a, b] -> (hard_clash, soft_penalty)."""
    w_pair: dict[tuple[str, str], tuple[bool, float]] = {}
    sorted_inns = sorted(cand_inns)
    atc4_by_inn = {
        inn: (DRUG_BY_INN_EN[inn].atc_code or "").upper()[:5] if inn in DRUG_BY_INN_EN else ""
        for inn in sorted_inns
    }
    for i, a in enumerate(sorted_inns):
        for b in sorted_inns[i + 1 :]:
            pair = (a, b)
            ddi = CURATED_DDI_MAP.get(pair)
            cls_hit = find_class_product_ddi(a, b)
            hard = False
            pen = 0.0
            if ddi is not None:
                if ddi.severity == "major" and not ddi.spacing_solvable:
                    hard = True
                    pen = max(pen, 45.0)
                elif ddi.severity == "major":
                    pen = max(pen, 12.0)
                else:
                    pen = max(pen, 10.0)
            if cls_hit is not None:
                cls_rule = cls_hit[0]
                if cls_rule.severity == "major" and not cls_rule.spacing_solvable:
                    hard = True
                    pen = max(pen, 45.0)
                elif cls_rule.severity == "major":
                    pen = max(pen, 12.0)
                else:
                    pen = max(pen, 10.0)
            # Same-class duplication H4 check (e.g. dual PPI, dual DOAC, dual RAAS, dual statin)
            atc_a, atc_b = atc4_by_inn[a], atc4_by_inn[b]
            if atc_a and atc_a == atc_b and atc_a in ("A02BC", "B01AF", "B01AE", "B01AA", "C09AA", "C09CA", "C10AA", "J05AJ"):
                hard = True
                pen += 40.0
            if hard or pen > 0.0:
                w_pair[pair] = (hard, pen)
    return w_pair


def _pair_cost(a: str, b: str, w_pair: dict[tuple[str, str], tuple[bool, float]]) -> tuple[bool, float]:
    if a == b:
        return False, 0.0
    key = (a, b) if a < b else (b, a)
    return w_pair.get(key, (False, 0.0))


def _cross_line_penalty(
    inns_a: frozenset[str],
    inns_b: frozenset[str],
    w_pair: dict[tuple[str, str], tuple[bool, float]],
) -> tuple[bool, float]:
    hard_any = False
    total = 0.0
    for ma in inns_a:
        for mb in inns_b:
            h, p = _pair_cost(ma, mb, w_pair)
            if h:
                hard_any = True
            total += p
    return hard_any, total


def _convert_external_condition_lines(
    external_lines: list[ExternalConditionAlternativeLineInput] | None,
    active_inns: frozenset[str],
    conflict_inns: set[str],
) -> tuple[AtomicTherapeuticLine, ...]:
    """Convert stateless Pascal Clínico v2.3 `condition_alternative_lines[]` into ephemeral AtomicTherapeuticLines.

    Strictly validates every INN against `DRUG_BY_INN_EN` (zero orphans, zero PHI) so ANY of Pascal Clínico's
    1,213 diseases can participate natively in Level-1 Pareto 5D optimization without duplicating its catalog!
    """
    if not external_lines:
        return ()

    def _canon(raw: str) -> str | None:
        clean = (raw or "").strip().lower()
        if not clean:
            return None
        if clean in DRUG_BY_INN_EN:
            return clean
        hit, _ = find_local_drug(raw)
        return hit.inn_en if hit is not None else None

    converted: list[AtomicTherapeuticLine] = []
    for idx, ext in enumerate(external_lines[:12]):
        req_set = frozenset(c for r in (ext.required_inns_en or []) if (c := _canon(r)) is not None)
        if not req_set:
            continue
        rep_set = frozenset(c for r in (ext.replaces_inns_en or []) if (c := _canon(r)) is not None)
        if not rep_set:
            # Default replaces pool to baseline drugs currently in conflict (excluding the line's own target drugs)
            rep_set = frozenset((active_inns & conflict_inns) - req_set) or frozenset(active_inns & conflict_inns)
        if not rep_set:
            continue
        pool_sig = "+".join(sorted(rep_set))[:48]
        converted.append(
            AtomicTherapeuticLine(
                line_id=f"ext_pc:{ext.line_id[:48]}:{idx}",
                problem_key=f"prob:pascal_clinico_ext:{pool_sig}",
                condition_id="pascal_clinico_external",
                condition_label_es="Línea alternativa recibida de Pascal Clínico (v2.3)",
                line_tier=ext.line_tier,
                line_label_es=ext.line_label_es,
                required_inns=req_set,
                replaces_pool_inns=rep_set,
                guideline_citation_es=ext.guideline_citation_es,
                evidence_grade_es=ext.evidence_grade_es,
                is_enabler_addon=ext.is_enabler_addon,
                monitoring_thresholds_es=tuple(ext.monitoring_thresholds_es[:4]),
            )
        )
    return tuple(converted)


def _build_problem_slots(
    *,
    baseline_drugs: list[NormalizedDrug],
    conflict_inns: set[str],
    active_condition_ids: list[ClinicalConditionCode],
    profile: PatientProfileInput,
    excluded_inns: set[str],
    confirmed_pgx: set[tuple[str, str]],
    preferred_local_inns: set[str] | None = None,
    stocked_inns: set[str] | None = None,
    strict_arsenal_whitelist: bool = False,
    institution_label_es: str | None = None,
    cima_shortage_inns: set[str] | None = None,
    external_condition_lines: list[ExternalConditionAlternativeLineInput] | None = None,
) -> tuple[list[_ProblemSlot], frozenset[str], int]:
    """Cluster active baseline drugs into atomic clinical problem slots + background untouched drugs."""
    active_inns = frozenset(d.inn_en for d in baseline_drugs if d.resolved and not d.is_paused_by_md)
    cond_set = set(active_condition_ids)
    allergy_blob = " ".join(str(a).lower() for a in (profile.allergies or []))

    # Group ephemeral v2.3 Pascal Clínico external lines FIRST, then built-in atomic catalog lines,
    # so `claimed_inns` from built-in lines NEVER silently swallows an explicit external Pascal Clínico line!
    ext_atomic = _convert_external_condition_lines(external_condition_lines, active_inns, conflict_inns)
    lines_by_pk: dict[str, list[AtomicTherapeuticLine]] = collections.defaultdict(list)
    for ln in (*ext_atomic, *ATOMIC_THERAPEUTIC_LINES):
        lines_by_pk[ln.problem_key].append(ln)

    claimed_inns: set[str] = set()
    slots: list[_ProblemSlot] = []

    for pk, pk_lines in lines_by_pk.items():
        # Find baseline drugs belonging to this problem's pool
        pool_union = frozenset().union(*(ln.replaces_pool_inns for ln in pk_lines))
        present_in_pool = frozenset((active_inns & pool_union) - claimed_inns)
        if not present_in_pool:
            continue
        # Only activate problem slot if at least ONE drug in this problem participates in an active conflict
        if not (present_in_pool & conflict_inns):
            continue

        # Check applicability of at least one alternative line
        viable_lines: list[AtomicTherapeuticLine] = []
        for ln in pk_lines:
            if ln.applicable_when_conditions and not (cond_set & ln.applicable_when_conditions):
                continue
            if ln.requires_any_baseline_inns and not (present_in_pool & ln.requires_any_baseline_inns):
                continue
            if ln.required_inns == present_in_pool:
                continue  # Already covered by keep_line
            if not _passes_unary_hard_constraints(
                ln, present_in_pool, active_condition_ids, profile, confirmed_pgx, excluded_inns, allergy_blob
            ):
                continue
            viable_lines.append(ln)

        if not viable_lines:
            continue

        # Build keep-baseline option (inheriting true guideline evidence weight if baseline already IS a catalog line!)
        matching_keep_line = next((ln for ln in pk_lines if ln.required_inns == present_in_pool), None)
        keep_acc, keep_acc_lbl = compute_line_availability(
            present_in_pool,
            profile.country_iso2,
            profile.care_setting,
            set(),
            preferred_local_inns=preferred_local_inns,
            stocked_inns=stocked_inns,
            strict_arsenal_whitelist=False,  # Baseline keep-line is never deleted by whitelist!
            institution_label_es=institution_label_es,
            cima_shortage_inns=cima_shortage_inns,
            nutritional_flags=profile.nutritional_flags,
        )
        keep_ep = compute_epistemic_min([infer_mechanistic_tensor(i).epistemic_layer for i in present_in_pool])
        ref_line = matching_keep_line or viable_lines[0]
        keep_tier = matching_keep_line.line_tier if matching_keep_line else "bridge_monitor"
        keep_ev_w = LINE_EVIDENCE_WEIGHT.get(keep_tier, 0.35)
        keep_unary = round(50.0 * keep_ev_w + 18.0 * keep_acc + (4.0 if matching_keep_line else 0.0), 3)
        keep_opt = _LineOption(
            line_id=f"keep:{pk}",
            problem_key=pk,
            condition_id=ref_line.condition_id,
            condition_label_es=ref_line.condition_label_es,
            line_tier=keep_tier,
            line_label_es=(
                f"Conservar {ref_line.line_label_es}" if matching_keep_line else "Mantener esquema actual de esta línea con vigilancia"
            ),
            inns=present_in_pool,
            is_keep=True,
            is_enabler=False,
            guideline_citation_es=matching_keep_line.guideline_citation_es if matching_keep_line else "Esquema basal actual",
            evidence_grade_es=matching_keep_line.evidence_grade_es if matching_keep_line else "Basal",
            monitoring_thresholds_es=matching_keep_line.monitoring_thresholds_es if matching_keep_line else (),
            access_score=keep_acc,
            access_label_es=keep_acc_lbl,
            unary_score=keep_unary,
            epistemic_layer=keep_ep,
            disruption_cost=0.0,
        )

        cand_opts: list[_LineOption] = [keep_opt]
        for ln in viable_lines:
            target_inns = (present_in_pool | ln.required_inns) if ln.is_enabler_addon else ln.required_inns
            acc_sc, acc_lbl = compute_line_availability(
                target_inns,
                profile.country_iso2,
                profile.care_setting,
                excluded_inns,
                preferred_local_inns=preferred_local_inns,
                stocked_inns=stocked_inns,
                strict_arsenal_whitelist=strict_arsenal_whitelist,
                institution_label_es=institution_label_es,
                cima_shortage_inns=cima_shortage_inns,
                nutritional_flags=profile.nutritional_flags,
            )
            if acc_sc <= 0.0:
                continue  # H7: unavailable / excluded locally!
            ev_w = LINE_EVIDENCE_WEIGHT.get(ln.line_tier, 0.7)
            ep_l = compute_epistemic_min([infer_mechanistic_tensor(i).epistemic_layer for i in target_inns])
            # Multi-drug atomic change cost scales gently with changed molecules
            changed_n = len(target_inns ^ present_in_pool)
            disrupt = 4.0 + 2.0 * max(0, changed_n - 1)
            unary_sc = 50.0 * ev_w + 18.0 * acc_sc - disrupt
            cand_opts.append(
                _LineOption(
                    line_id=ln.line_id,
                    problem_key=pk,
                    condition_id=ln.condition_id,
                    condition_label_es=ln.condition_label_es,
                    line_tier=ln.line_tier,
                    line_label_es=ln.line_label_es,
                    inns=target_inns,
                    is_keep=False,
                    is_enabler=ln.is_enabler_addon,
                    guideline_citation_es=ln.guideline_citation_es,
                    evidence_grade_es=ln.evidence_grade_es,
                    monitoring_thresholds_es=ln.monitoring_thresholds_es,
                    access_score=acc_sc,
                    access_label_es=acc_lbl,
                    unary_score=round(unary_sc, 3),
                    epistemic_layer=ep_l,
                    disruption_cost=disrupt,
                )
            )

        if len(cand_opts) <= 1:
            continue  # No alternative survived H1-H7

        # Keep top-6 diverse options per problem slot (always preserving keep_opt)
        alts_sorted = sorted([c for c in cand_opts if not c.is_keep], key=lambda c: (-c.unary_score, c.line_id))[:5]
        slots.append(
            _ProblemSlot(
                problem_key=pk,
                condition_id=ref_line.condition_id,
                condition_label_es=ref_line.condition_label_es,
                baseline_inns=present_in_pool,
                candidates=tuple([*alts_sorted, keep_opt]),
            )
        )
        claimed_inns.update(present_in_pool)

    background_inns = active_inns - claimed_inns
    return slots, background_inns, len(ext_atomic)


def _find_connected_components(
    slots: list[_ProblemSlot],
    w_pair: dict[tuple[str, str], tuple[bool, float]],
) -> list[list[_ProblemSlot]]:
    """Decompose problem slots into connected components under shared drugs or pairwise DDI/duplication edges."""
    n = len(slots)
    adj: dict[int, set[int]] = {i: set() for i in range(n)}
    slot_inns = [set().union(*(c.inns for c in s.candidates)) for s in slots]
    for i in range(n):
        for j in range(i + 1, n):
            if slot_inns[i] & slot_inns[j]:
                adj[i].add(j)
                adj[j].add(i)
                continue
            coupled = False
            for a in slot_inns[i]:
                for b in slot_inns[j]:
                    h, p = _pair_cost(a, b, w_pair)
                    if h or p > 0.0:
                        coupled = True
                        break
                if coupled:
                    break
            if coupled:
                adj[i].add(j)
                adj[j].add(i)

    visited: set[int] = set()
    comps: list[list[_ProblemSlot]] = []
    for i in range(n):
        if i in visited:
            continue
        q = [i]
        visited.add(i)
        comp_idx: list[int] = []
        while q:
            u = q.pop()
            comp_idx.append(u)
            for v in adj[u]:
                if v not in visited:
                    visited.add(v)
                    q.append(v)
        comps.append([slots[k] for k in sorted(comp_idx)])
    return comps


def _solve_component_bnb_or_beam(
    comp: list[_ProblemSlot],
    background_inns: frozenset[str],
    w_pair: dict[tuple[str, str], tuple[bool, float]],
    k_keep: int = 6,
    beam_width: int = 24,
) -> tuple[list[tuple[float, tuple[_LineOption, ...]]], str]:
    """Solve coupled component via exact K-best Branch-and-Bound (|C|<=5) or deterministic Beam Search (|C|>5)."""
    # MRV ordering: fewest candidates first
    ordered = sorted(comp, key=lambda s: (len(s.candidates), s.problem_key))
    m = len(ordered)

    # Precompute unary upper bound per slot (accounting for background clashes)
    opt_bg_score: dict[tuple[int, str], tuple[bool, float]] = {}
    slot_max_ub: list[float] = []
    for idx, slot in enumerate(ordered):
        best_u = -1e9
        for opt in slot.candidates:
            bg_hard, bg_pen = _cross_line_penalty(opt.inns, background_inns, w_pair)
            eff_u = opt.unary_score - bg_pen - (80.0 if (bg_hard and not opt.is_keep) else 0.0)
            opt_bg_score[(idx, opt.line_id)] = (bg_hard, eff_u)
            if eff_u > best_u:
                best_u = eff_u
        slot_max_ub.append(best_u)

    suffix_ub = [0.0] * (m + 1)
    for idx in range(m - 1, -1, -1):
        suffix_ub[idx] = suffix_ub[idx + 1] + max(0.0, slot_max_ub[idx])

    if m <= 5:
        # Exact K-Best Branch-and-Bound with admissible upper bound + pleiotropic union bonus
        best_k: list[tuple[float, tuple[_LineOption, ...]]] = []

        def _dfs(pos: int, cur_score: float, chosen: list[_LineOption], used_inns: set[str]) -> None:
            if len(best_k) >= k_keep and cur_score + suffix_ub[pos] + 6.0 * (m - pos) <= best_k[-1][0]:
                return
            if pos == m:
                best_k.append((cur_score, tuple(chosen)))
                best_k.sort(key=lambda t: (-t[0], tuple(o.line_id for o in t[1])))
                if len(best_k) > k_keep:
                    best_k.pop()
                return

            slot = ordered[pos]
            for opt in slot.candidates:
                bg_hard, base_u = opt_bg_score[(pos, opt.line_id)]
                # Forward checking against already-chosen lines in this component
                hard_clash = bg_hard and not opt.is_keep
                pair_pen = 0.0
                for prev in chosen:
                    h_ab, p_ab = _cross_line_penalty(opt.inns, prev.inns, w_pair)
                    if h_ab and not opt.is_keep:
                        hard_clash = True
                    pair_pen += p_ab
                if hard_clash:
                    continue
                # Pleiotropic parsimony bonus when a drug legitimately serves >=2 problems!
                shared_bonus = 6.0 * len(opt.inns & used_inns)
                next_used = used_inns | set(opt.inns)
                chosen.append(opt)
                _dfs(pos + 1, cur_score + base_u - pair_pen + shared_bonus, chosen, next_used)
                chosen.pop()

        _dfs(0, 0.0, [], set(background_inns))
        return best_k, "branch_and_bound_exact"

    # Diverse deterministic Beam Search for large coupled components (|C| > 5)
    beam: list[tuple[float, tuple[_LineOption, ...], frozenset[str]]] = [(0.0, (), background_inns)]
    for pos, slot in enumerate(ordered):
        next_beam: list[tuple[float, tuple[_LineOption, ...], frozenset[str]]] = []
        for cur_score, chosen, used_inns in beam:
            for opt in slot.candidates:
                bg_hard, base_u = opt_bg_score[(pos, opt.line_id)]
                hard_clash = bg_hard and not opt.is_keep
                pair_pen = 0.0
                for prev in chosen:
                    h_ab, p_ab = _cross_line_penalty(opt.inns, prev.inns, w_pair)
                    if h_ab and not opt.is_keep:
                        hard_clash = True
                    pair_pen += p_ab
                if hard_clash:
                    continue
                shared_bonus = 6.0 * len(opt.inns & used_inns)
                next_beam.append((cur_score + base_u - pair_pen + shared_bonus, (*chosen, opt), used_inns | opt.inns))
        next_beam.sort(key=lambda t: (-t[0], tuple(o.line_id for o in t[1])))
        beam = next_beam[:beam_width]
    return [(sc, ch) for sc, ch, _ in beam[:k_keep]], "beam_search_deterministic"


def _compute_5d_pareto_ranks(vectors: list[tuple[float, float, float, float, float]]) -> list[int]:
    """Compute exact 5D non-dominated Pareto front ranks (1 = Pareto-optimal) — all objectives minimized."""
    n = len(vectors)
    ranks = [1] * n
    for i in range(n):
        vi = vectors[i]
        dominated_by = 0
        for j in range(n):
            if i == j:
                continue
            vj = vectors[j]
            if all(vj[k] <= vi[k] + 1e-9 for k in range(5)) and any(vj[k] < vi[k] - 1e-9 for k in range(5)):
                dominated_by += 1
        ranks[i] = 1 if dominated_by == 0 else 2
    return ranks


def run_portfolio_line_optimization(
    *,
    baseline_drugs: list[NormalizedDrug],
    baseline_counts: SimulatedAlertCounts,
    conflict_inns: set[str],
    active_condition_ids: list[ClinicalConditionCode],
    profile: PatientProfileInput,
    excluded_inns: set[str],
    eval_regimen_inns_fn: Callable[[list[str]], SimulatedAlertCounts],
    minimax_safe_note_es: str | None = None,
    max_portfolios: int = 3,
    preferred_local_inns: set[str] | None = None,
    stocked_inns: set[str] | None = None,
    strict_arsenal_whitelist: bool = False,
    institution_label_es: str | None = None,
    cima_shortage_inns: set[str] | None = None,
    external_condition_lines: list[ExternalConditionAlternativeLineInput] | None = None,
) -> PortfolioOptimizationSummary | None:
    """Execute Pieza B Joint Disease-Line Portfolio Optimizer and return Top-3 Pareto-verified portfolios."""
    t0 = time.perf_counter()
    if not baseline_drugs or not conflict_inns:
        return None

    confirmed_pgx = _confirmed_pgx_pairs(profile)
    slots, background_inns, ext_lines_count = _build_problem_slots(
        baseline_drugs=baseline_drugs,
        conflict_inns=conflict_inns,
        active_condition_ids=active_condition_ids,
        profile=profile,
        excluded_inns=excluded_inns,
        confirmed_pgx=confirmed_pgx,
        preferred_local_inns=preferred_local_inns,
        stocked_inns=stocked_inns,
        strict_arsenal_whitelist=strict_arsenal_whitelist,
        institution_label_es=institution_label_es,
        cima_shortage_inns=cima_shortage_inns,
        external_condition_lines=external_condition_lines,
    )
    if not slots:
        return None

    cand_inns = set(background_inns)
    for s in slots:
        for opt in s.candidates:
            cand_inns.update(opt.inns)
    w_pair = _precompute_pair_penalty(cand_inns)
    components = _find_connected_components(slots, w_pair)

    strategy_used: str = "branch_and_bound_exact"
    comp_sols: list[list[tuple[float, tuple[_LineOption, ...]]]] = []
    for comp in components:
        sols, strat = _solve_component_bnb_or_beam(comp, background_inns, w_pair, k_keep=6, beam_width=24)
        if strat == "beam_search_deterministic":
            strategy_used = strat
        if not sols:
            return None
        comp_sols.append(sols)

    # Merge top solutions across independent connected components (bounded cartesian product <= 10 candidates)
    merged: list[tuple[float, tuple[_LineOption, ...]]] = [(0.0, ())]
    for c_sols in comp_sols:
        next_merged: list[tuple[float, tuple[_LineOption, ...]]] = []
        for s_prev, ch_prev in merged:
            for s_cur, ch_cur in c_sols[:4]:
                next_merged.append((s_prev + s_cur, (*ch_prev, *ch_cur)))
        next_merged.sort(key=lambda t: (-t[0], tuple(o.line_id for o in t[1])))
        merged = next_merged[:10]

    # Exact Coupled Snapshot Verification on Top-8 distinct non-trivial portfolios
    baseline_inns_set = {d.inn_en for d in baseline_drugs if d.resolved and not d.is_paused_by_md}
    base_risk = max(1, baseline_counts.total_risk_score)
    verified_records: list[tuple[tuple[float, float, float, float, float], PortfolioLineCandidate]] = []
    seen_regimen_keys: set[frozenset[str]] = set()
    slot_by_pk = {s.problem_key: s for s in slots}

    for _surr_score, chosen_lines in merged[:8]:
        if all(opt.is_keep for opt in chosen_lines):
            continue  # Skip pure no-op portfolio
        # Pleiotropic set union R(L) = Union_k B(L_k) U R_bg
        inn_counts: collections.Counter[str] = collections.Counter()
        for bg in background_inns:
            inn_counts[bg] += 1
        for opt in chosen_lines:
            for inn in opt.inns:
                inn_counts[inn] += 1
        resulting_inns = sorted(inn_counts.keys())
        reg_key = frozenset(resulting_inns)
        if reg_key in seen_regimen_keys or reg_key == baseline_inns_set:
            continue
        seen_regimen_keys.add(reg_key)

        pleiotropic_shared = sorted([inn for inn, cnt in inn_counts.items() if cnt >= 2])
        counts_after = eval_regimen_inns_fn(resulting_inns)
        # Unified Gate G5 post-simulation verification (allergies, organ_contra, duplications, PGx, 4-axis critical, major DDI, risk drop)
        from app.engine.admissibility_gate import verify_post_simulation_admissibility

        ok_g5, _vetos_g5 = verify_post_simulation_admissibility(
            counts_before=baseline_counts,
            counts_after=counts_after,
            require_strict_risk_drop=True,
        )
        if not ok_g5 or counts_after.major_ddi > baseline_counts.major_ddi:
            continue

        red_pct = max(0, min(100, round(100 * (baseline_counts.total_risk_score - counts_after.total_risk_score) / base_risk)))

        # Build structured transition items
        transitions: list[PortfolioLineTransitionItem] = []
        line_dists: list[float] = []
        access_gaps: list[float] = []
        disrupt_sum = 0.0
        ep_layers: list[Any] = []
        for opt in chosen_lines:
            slot = slot_by_pk[opt.problem_key]
            from_sorted = sorted(slot.baseline_inns)
            to_sorted = sorted(opt.inns)
            if opt.is_keep:
                tkind = "keep_line"
            elif opt.is_enabler:
                tkind = "add_enabler"
            elif len(to_sorted) < len(from_sorted) and set(to_sorted).issubset(set(from_sorted)):
                tkind = "deescalate_regimen"
            elif len(from_sorted) >= 2 or len(to_sorted) >= 2:
                tkind = "atomic_multi_drug_switch"
            else:
                tkind = "single_drug_switch"

            transitions.append(
                PortfolioLineTransitionItem(
                    condition_id=opt.condition_id,
                    condition_label_es=opt.condition_label_es,
                    line_id=opt.line_id,
                    line_tier=opt.line_tier,  # type: ignore[arg-type]
                    line_label_es=opt.line_label_es,
                    transition_kind=tkind,  # type: ignore[arg-type]
                    from_inns_en=from_sorted,
                    to_inns_en=to_sorted,
                    from_display_es=[DRUG_BY_INN_EN[i].inn_es.split(" (")[0].strip() if i in DRUG_BY_INN_EN else i.title() for i in from_sorted],
                    to_display_es=[DRUG_BY_INN_EN[i].inn_es.split(" (")[0].strip() if i in DRUG_BY_INN_EN else i.title() for i in to_sorted],
                    guideline_citation_es=opt.guideline_citation_es,
                    evidence_grade_es=opt.evidence_grade_es,
                    local_access_tier_es=opt.access_label_es,
                    monitoring_thresholds_es=list(opt.monitoring_thresholds_es),
                )
            )
            ev_w = LINE_EVIDENCE_WEIGHT.get(opt.line_tier, 0.7)  # type: ignore[arg-type]
            line_dists.append(1.0 - ev_w)
            access_gaps.append(1.0 - opt.access_score)
            disrupt_sum += opt.disruption_cost
            ep_layers.append(opt.epistemic_layer)

        avg_line_dist = sum(line_dists) / max(1, len(line_dists))
        max_access_gap = max(access_gaps) if access_gaps else 0.0
        min_ep = compute_epistemic_min(ep_layers)
        ep_pen = {"E1_DIRECT": 0.0, "E2_MECHANISTIC": 0.4, "E3_EXPLORATORY": 1.0}.get(min_ep, 0.4)

        pareto_vec = (
            float(counts_after.total_risk_score),
            round(avg_line_dist, 3),
            round(max_access_gap, 3),
            round(disrupt_sum, 2),
            ep_pen,
        )

        min_access_lbl = min(chosen_lines, key=lambda o: o.access_score).access_label_es
        top_tier_lbl = " · ".join(dict.fromkeys(f"{t.line_tier} ({t.condition_label_es.split(' (')[0]})" for t in transitions if not t.transition_kind == "keep_line"))
        cand = PortfolioLineCandidate(
            portfolio_id="portfolio:" + "+".join(o.line_id for o in chosen_lines if not o.is_keep),
            rank_label_es="Portafolio óptimo de Líneas MBE (Pareto 5D)",
            pareto_frontier_rank=1,
            evidence_tier_summary_es=top_tier_lbl or "Concordante con guías MBE",
            local_access_summary_es=min_access_lbl,
            pleiotropic_shared_inns_en=pleiotropic_shared,
            transitions=[t for t in transitions if t.transition_kind != "keep_line"] or transitions,
            resulting_regimen_inns_en=resulting_inns,
            resulting_regimen_display_es=[
                DRUG_BY_INN_EN[i].inn_es.split(" (")[0].strip() if i in DRUG_BY_INN_EN else i.title()
                for i in resulting_inns
            ],
            alerts_before=baseline_counts,
            alerts_after=counts_after,
            risk_reduction_pct=red_pct,
            epistemic_layer=min_ep,  # type: ignore[arg-type]
        )
        verified_records.append((pareto_vec, cand))

    if not verified_records:
        return None

    # Assign exact 5D Pareto ranks and label trade-off corners honestly
    p_ranks = _compute_5d_pareto_ranks([v for v, _ in verified_records])
    ranked_items: list[tuple[int, float, float, float, PortfolioLineCandidate]] = []
    for (pvec, cand), prank in zip(verified_records, p_ranks):
        cand.pareto_frontier_rank = prank
        ranked_items.append((prank, pvec[0], pvec[1], pvec[2], cand))

    ranked_items.sort(key=lambda t: (t[0], t[1], t[2], t[3]))
    top_portfolios: list[PortfolioLineCandidate] = []
    for idx, (_pr, _rk, _ld, _ag, cand) in enumerate(ranked_items[:max_portfolios]):
        if idx == 0:
            cand.rank_label_es = "Nivel 1 · Portafolio de Líneas MBE óptimo (menor riesgo + 1.ª línea)"
        elif _ag < ranked_items[0][3] - 0.05:
            cand.rank_label_es = "Nivel 1 · Alternativa Pareto con mayor disponibilidad local"
        else:
            cand.rank_label_es = f"Nivel 1 · Alternativa Pareto MBE #{idx + 1}"
        top_portfolios.append(cand)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    f_short = get_country_formulary_short(profile.country_iso2, profile.country_iso2.upper())
    return PortfolioOptimizationSummary(
        evaluated_problems_count=len(slots),
        connected_components_count=len(components),
        solver_strategy=strategy_used,  # type: ignore[arg-type]
        solver_runtime_ms=elapsed_ms,
        country_iso2=profile.country_iso2.upper(),
        country_formulary_short=f_short,
        minimax_safe_note_es=minimax_safe_note_es,
        external_lines_evaluated_count=ext_lines_count,
        portfolios=top_portfolios,
    )
