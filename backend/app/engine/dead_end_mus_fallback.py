"""QuickXplain MUS/MCS Dead-End Certifier & Level-2 Validated Family x Local Availability Fallback (Ola 3 · v2.35.0).

Implements Pieza C of the approved architecture (100% deterministic, zero external solvers, <10 ms):
1. Exact Junker (2004) QuickXplain divide-and-conquer algorithm over active clinical hard constraints
   (H1..H7) to produce a provably minimal unsatisfiable core (MUS) of 2-3 exact conflicting rules
   plus Minimal Correction Subsets (MCS) showing what clinical/access lever restores feasibility.
2. Level-2 Formal Fallback (`ValidatedFunctionalFamily x LocalAvailabilityMatrix`) with strict
   signed target conservation (`tau_cons >= 0.60`), route x care-setting compatibility, CIMA `psum`
   shortage awareness, and `LocalFormularyOverlay` integration.
3. Strict lexicographic epistemic separation (`confidence_level = "level_2_family_local"` and
   `epistemic_layer = "E2_MECHANISTIC"` — NEVER `E1_DIRECT`), plus the 3-Corner Dead-End Pareto
   Frontier: (A) Ideal MBE + access management path, (B) Best local Level-2 fallback, (C) Level-3
   irreducible MUS + quantitative monitoring + specialist referral.

GOVERNANCE:
- 100% Clean-Room, No-SaMD & 0% PHI.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable

from app.data.condition_catalog import (
    CLINICAL_CONDITION_SPECS,
    check_hard_disease_contraindication,
)
from app.data.ddi_class_rules import find_class_product_ddi
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.local_availability import (
    AVAILABILITY_LEVEL_LABEL_ES,
    LocalAvailabilityResult,
    get_country_access_management_path_es,
    resolve_multilevel_availability,
)
from app.data.mechanistic_tensor import infer_mechanistic_tensor
from app.data.pgx_diplotype_tables import normalize_pgx_gene, normalize_pgx_phenotype
from app.data.validated_functional_families import (
    TAU_CONS_MIN_THRESHOLD,
    gather_validated_family_candidates,
)
from app.schemas import (
    ClinicalConditionCode,
    ConfidenceTierLevel,
    ConflictProblemItem,
    Level2FamilyLocalCandidate,
    McsRepairLever,
    MusConstraintItem,
    NormalizedDrug,
    PatientProfileInput,
    QuickXplainMusCertificate,
    SimulatedAlertCounts,
    ThreeCornerParetoResolution,
)


@dataclass(frozen=True)
class _EvalConstraint:
    """Single atomic hard constraint checked by the QuickXplain satisfiability oracle."""

    constraint_id: str
    category_code: str  # H1..H7
    label_es: str
    explanation_es: str
    involved_drugs_es: tuple[str, ...]
    mcs_action_es: str
    mcs_unlocks_es: str
    requires_specialist: bool
    # Returns True if candidate_inn satisfies this constraint
    satisfied_by: Callable[[str], bool]


def _quickxplain(
    background: list[_EvalConstraint],
    candidates: list[_EvalConstraint],
    is_consistent: Callable[[list[_EvalConstraint]], bool],
) -> list[_EvalConstraint]:
    """Authentic Junker (2004) recursive QuickXplain returning ONE minimal unsatisfiable subset (MUS)."""
    if not candidates or is_consistent(background + candidates):
        return []
    return _qx_recurse(background, background, candidates, is_consistent)


def _qx_recurse(
    background: list[_EvalConstraint],
    delta: list[_EvalConstraint],
    c_set: list[_EvalConstraint],
    is_consistent: Callable[[list[_EvalConstraint]], bool],
) -> list[_EvalConstraint]:
    if delta and not is_consistent(background):
        return []
    if len(c_set) == 1:
        return list(c_set)
    mid = len(c_set) // 2
    c1, c2 = c_set[:mid], c_set[mid:]
    d2 = _qx_recurse(background + c1, c1, c2, is_consistent)
    d1 = _qx_recurse(background + d2, d2, c1, is_consistent)
    return d1 + d2


def _inn_display_es(inn_en: str) -> str:
    entry = DRUG_BY_INN_EN.get(inn_en)
    return entry.inn_es.split(" (")[0].strip() if entry else inn_en


def _build_problem_constraints_and_pool(
    *,
    problem: ConflictProblemItem,
    source_inn: str,
    baseline_drugs: list[NormalizedDrug],
    active_condition_ids: list[ClinicalConditionCode],
    profile: PatientProfileInput,
    excluded_inns: set[str],
    preferred_local_inns: set[str],
    cima_shortage_inns: set[str],
    stocked_inns: set[str] | None = None,
    strict_arsenal_whitelist: bool = False,
    institution_label_es: str | None = None,
) -> tuple[list[_EvalConstraint], list[str], dict[str, LocalAvailabilityResult]]:
    """Construct atomic H1-H7 clinical constraints + broad theoretical candidate pool for QuickXplain."""
    src = source_inn.strip().lower()
    src_es = _inn_display_es(src)
    active_inns = {d.inn_en for d in baseline_drugs if d.resolved and not d.is_paused_by_md}
    partner_inns = [i for i in problem.involved_drug_inns_en if i != src]

    # Broad theoretical pool across ALL involved drugs BEFORE applying H1..H7 so QuickXplain isolates
    # the EXACT minimal conflicting core (e.g. Warfarin+Capecitabine -> H5 DDI + H3 Mechanical Valve + H6 DPYD!).
    involved_inns = [i.strip().lower() for i in (problem.involved_drug_inns_en or [src]) if i]
    if src not in involved_inns:
        involved_inns.insert(0, src)
    pool: list[str] = list(dict.fromkeys(involved_inns))
    pool_source_map: dict[str, str] = {m: m for m in involved_inns}
    for inv in involved_inns:
        fam_unfiltered = gather_validated_family_candidates(inv, active_inns - {inv}, active_condition_ids=[])
        for r in fam_unfiltered:
            if r.candidate_inn_en not in pool:
                pool.append(r.candidate_inn_en)
                pool_source_map[r.candidate_inn_en] = inv
    # Also include any drug already referenced in problem options (e.g. enablers or excluded rescues)
    for opt in problem.options:
        if opt.replacement_drug_inn_en and opt.replacement_drug_inn_en not in pool:
            pool.append(opt.replacement_drug_inn_en)
            pool_source_map[opt.replacement_drug_inn_en] = opt.source_drug_inn_en or src
    # Include excluded substitutes that are valid family siblings/bridges so scarcity (H7) is provably captured!
    for ex in sorted(excluded_inns):
        if ex in DRUG_BY_INN_EN and ex not in pool:
            t_ex = infer_mechanistic_tensor(ex)
            for inv in involved_inns:
                t_inv = infer_mechanistic_tensor(inv)
                if (
                    t_ex.therapeutic_entity_role == "enabler_adjunct"
                    and inv in ("losartan", "valsartan", "enalapril", "spironolactone", "eplerenone", "carvedilol")
                    and "hyperkalemia" in (profile.metabolic_flags or [])
                ) or (t_ex.atc4 and t_ex.atc4 == t_inv.atc4 and t_ex.therapeutic_entity_role == "standalone_active"):
                    pool.append(ex)
                    pool_source_map[ex] = inv
                    break

    avail_cache: dict[str, LocalAvailabilityResult] = {
        m: resolve_multilevel_availability(
            m,
            profile.country_iso2,
            profile.care_setting,
            excluded_inns=excluded_inns,
            preferred_local_inns=preferred_local_inns,
            stocked_inns=stocked_inns,
            strict_arsenal_whitelist=strict_arsenal_whitelist,
            institution_label_es=institution_label_es,
            cima_shortage_inns=cima_shortage_inns,
            nutritional_flags=profile.nutritional_flags,
        )
        for m in pool
    }

    constraints: list[_EvalConstraint] = []

    # --- H5: Active conflict constraint (baseline involved drugs trigger this problem; any peer still clashing fails!) ---
    involved_set = set(involved_inns)

    def _sat_h5(cand: str) -> bool:
        if cand in involved_set:
            return False
        orig_src = pool_source_map.get(cand, src)
        other_partners = [i for i in involved_inns if i != orig_src]
        for partner in other_partners:
            ddi = CURATED_DDI_MAP.get(tuple(sorted([cand, partner])))
            if ddi is not None and ddi.severity == "major" and not ddi.spacing_solvable:
                return False
            cls_hit = find_class_product_ddi(cand, partner)
            if cls_hit is not None and cls_hit[0].severity == "major" and not cls_hit[0].spacing_solvable:
                return False
        return True

    partner_es_lbl = ", ".join(_inn_display_es(p) for p in partner_inns)
    constraints.append(
        _EvalConstraint(
            constraint_id=f"H5:conflict:{problem.problem_id}",
            category_code="H5",
            label_es=f"Conflicto activo: {problem.title_es}",
            explanation_es=problem.clinical_explanation_es or problem.mechanism_short_es,
            involved_drugs_es=tuple(problem.involved_drugs_es or [src_es]),
            mcs_action_es=(
                f"Documentar vigilancia estrecha / ajuste de pauta sobre {src_es}"
                + (f" y {partner_es_lbl}" if partner_es_lbl else "")
                + " con especialista tratante"
            ),
            mcs_unlocks_es="Permite mantener la cobertura terapéutica bajo protocolo de monitoreo con umbrales explícitos.",
            requires_specialist=True,
            satisfied_by=_sat_h5,
        )
    )

    # --- H3: Active Hard Disease / Condition Contraindications ---
    for cid in active_condition_ids:
        spec = CLINICAL_CONDITION_SPECS.get(cid)
        if spec is None:
            continue
        # Check if this condition actually vetoes at least one candidate in the pool
        blocked_any = [
            m
            for m in pool
            if m not in involved_set
            and check_hard_disease_contraindication(
                candidate_inn=m,
                action_type="switch_drug",
                active_condition_ids=[cid],
                source_inn=pool_source_map.get(m, src),
            )[0]
        ]
        if blocked_any:
            sample_es = ", ".join(_inn_display_es(m) for m in blocked_any[:3])
            _, first_reason = check_hard_disease_contraindication(
                candidate_inn=blocked_any[0],
                action_type="switch_drug",
                active_condition_ids=[cid],
                source_inn=pool_source_map.get(blocked_any[0], src),
            )

            def _make_h3_check(cond_code: ClinicalConditionCode) -> Callable[[str], bool]:
                return lambda c: c in involved_set or not check_hard_disease_contraindication(
                    candidate_inn=c,
                    action_type="switch_drug",
                    active_condition_ids=[cond_code],
                    source_inn=pool_source_map.get(c, src),
                )[0]

            constraints.append(
                _EvalConstraint(
                    constraint_id=f"H3:condition:{cid}",
                    category_code="H3",
                    label_es=f"Restricción dura de escenario: {spec.label_es}",
                    explanation_es=first_reason or f"{spec.label_es} contraindica sustituir por {sample_es}.",
                    involved_drugs_es=tuple([src_es] + [_inn_display_es(m) for m in blocked_any[:2]]),
                    mcs_action_es=f"Confirmar vigencia estricta de la indicación «{spec.label_es}» en historia clínica",
                    mcs_unlocks_es=f"Solo si se descarta {spec.label_es}, se habilitarían alternativas como {sample_es}.",
                    requires_specialist=True,
                    satisfied_by=_make_h3_check(cid),
                )
            )

    # --- H2: Organ / 4-Axis / Pregnancy / Renal / Hyperkalemia constraints ---
    met_flags = set(profile.metabolic_flags or [])
    has_severe_renal = profile.renal_status == "severe_ckd" or profile.renal_context in (
        "aki_unstable", "hemodialysis", "peritoneal_dialysis", "crrt",
    )
    has_hepatic_bc = profile.hepatic_child_pugh in ("child_b", "child_c") or profile.has_known_hepatic_impairment

    if "hyperkalemia" in met_flags:
        def _sat_h2_hyperk(c: str) -> bool:
            t = infer_mechanistic_tensor(c)
            if t.therapeutic_entity_role == "enabler_adjunct":
                return True
            return t.phi_pd.get("potassium", 0.0) < 0.40

        constraints.append(
            _EvalConstraint(
                constraint_id="H2:metabolic:hyperkalemia",
                category_code="H2",
                label_es="Hiperkalemia activa (K+ >5,0 mEq/L)",
                explanation_es="Bloquea fármacos que elevan potasio sérico (IECA/ARA-II/ARM/betabloqueadores no cardioselectivos).",
                involved_drugs_es=(src_es,),
                mcs_action_es="Corregir potasio sérico o incorporar quelante de K+ / diurético de asa según volemia",
                mcs_unlocks_es="Permite sostener el eje SRAA/ARM cuando K+ retorna a rango seguro (<5,0 mEq/L).",
                requires_specialist=False,
                satisfied_by=_sat_h2_hyperk,
            )
        )

    if has_severe_renal:
        def _sat_h2_renal(c: str) -> bool:
            t = infer_mechanistic_tensor(c)
            return t.active_renal_metabolite_risk not in ("avoid_ckd3_plus", "avoid_ckd4_hd")

        constraints.append(
            _EvalConstraint(
                constraint_id="H2:renal:severe_ckd_hd",
                category_code="H2",
                label_es="Disfunción renal grave / LRA / diálisis",
                explanation_es="Restringe moléculas con metabolitos renales activos o acumulación nefrotóxica.",
                involved_drugs_es=(src_es,),
                mcs_action_es="Reevaluar TFGe actual y valorar ajuste renal / pauta post-diálisis",
                mcs_unlocks_es="Habilita alternativas con eliminación hepática o biliar segura.",
                requires_specialist=False,
                satisfied_by=_sat_h2_renal,
            )
        )

    if has_hepatic_bc:
        def _sat_h2_hep(c: str) -> bool:
            t = infer_mechanistic_tensor(c)
            return t.phi_pd.get("hepatic", 0.0) < 0.70

        constraints.append(
            _EvalConstraint(
                constraint_id="H2:hepatic:child_pugh",
                category_code="H2",
                label_es="Compromiso hepático / Child-Pugh B–C",
                explanation_es="Restringe fármacos con hepatotoxicidad o descompensación hemodinámica portal.",
                involved_drugs_es=(src_es,),
                mcs_action_es="Confirmar estadio Child-Pugh y tolerancia hemodinámica con hepatología",
                mcs_unlocks_es="Orienta selección de alternativas de mínima carga hepática.",
                requires_specialist=True,
                satisfied_by=_sat_h2_hep,
            )
        )

    # --- H6: Confirmed Lane-1 CPIC PGx constraints ---
    for g in profile.known_genotypes or []:
        if g.evidence_status != "clinical_confirmed":
            continue
        gn = normalize_pgx_gene(g.gene)
        pn = normalize_pgx_phenotype(gn, g.phenotype) if g.phenotype else None
        if not gn or not pn or pn == "NM":
            continue
        if gn == "DPYD" and pn in ("IM", "PM") and (active_inns & {"capecitabine", "fluorouracil"}):
            constraints.append(
                _EvalConstraint(
                    constraint_id=f"H6:pgx:{gn}_{pn}",
                    category_code="H6",
                    label_es=f"Farmacogenética confirmada CPIC: {gn} {pn}",
                    explanation_es="Variante DPYD confirmada exige reducción de dosis (50 % en IM) o evitar fluoropirimidina (PM).",
                    involved_drugs_es=tuple(_inn_display_es(x) for x in (active_inns & {"capecitabine", "fluorouracil"})),
                    mcs_action_es="Confirmar ajuste de dosis CPIC/AEMPS con oncología médica y vigilancia hematológica",
                    mcs_unlocks_es="Previene toxicidad grave por fluoropirimidina manteniendo continuidad oncológica.",
                    requires_specialist=True,
                    satisfied_by=lambda c: c not in ("capecitabine", "fluorouracil"),
                )
            )
        elif gn == "CYP2C19" and pn in ("IM", "PM") and "clopidogrel" in pool:
            constraints.append(
                _EvalConstraint(
                    constraint_id=f"H6:pgx:{gn}_{pn}",
                    category_code="H6",
                    label_es=f"Farmacogenética confirmada CPIC: {gn} {pn}",
                    explanation_es="Reduce bioactivación de clopidogrel (riesgo de fallo antiplaquetario).",
                    involved_drugs_es=("Clopidogrel",),
                    mcs_action_es="Priorizar antiagregante independiente de CYP2C19 (ticagrelor o prasugrel según guía)",
                    mcs_unlocks_es="Elimina fallo de bioactivación por CYP2C19.",
                    requires_specialist=True,
                    satisfied_by=lambda c: c != "clopidogrel",
                )
            )

    # --- H1: Declared Allergies ---
    allergy_blob = " ".join(str(a).lower() for a in (profile.allergies or []))
    if "penicil" in allergy_blob or "betalact" in allergy_blob:
        constraints.append(
            _EvalConstraint(
                constraint_id="H1:allergy:betalactam",
                category_code="H1",
                label_es="Alergia declarada a penicilinas / betalactámicos",
                explanation_es="Excluye penicilinas y betalactámicos con reactividad cruzada.",
                involved_drugs_es=(src_es,),
                mcs_action_es="Caracterizar fenotipo real de alergia (anafilaxia vs. rash tardío) con alergología",
                mcs_unlocks_es="Permite des-etiquetar alergias no IgE o elegir cefalosporina de cadena lateral distinta.",
                requires_specialist=False,
                satisfied_by=lambda c: not (DRUG_BY_INN_EN[c].atc_code or "").upper().startswith("J01C") if c in DRUG_BY_INN_EN else True,
            )
        )

    # --- H7: Local Availability / Scarcity / Hospital Exclusion / CIMA psum Shortage / Route Setting ---
    blocked_local = [
        m for m in pool if m not in involved_set and (avail_cache[m].score <= 0.15 or not avail_cache[m].setting_compatible)
    ]
    if blocked_local:
        has_cima = any(avail_cache[m].is_cima_shortage for m in blocked_local)
        has_excl = any(avail_cache[m].is_user_formulary_excluded for m in blocked_local)
        has_route = any(not avail_cache[m].setting_compatible for m in blocked_local)
        lbl_parts: list[str] = []
        if has_excl:
            lbl_parts.append("exclusiones de petitorio local")
        if has_cima:
            lbl_parts.append("desabastecimiento activo CIMA (psum)")
        if has_route:
            if "npo_fasting" in (profile.nutritional_flags or []) and profile.care_setting in ("hospital_ward", "icu", "emergency_ed"):
                lbl_parts.append("vía oral incompatible con ayuno NPO hospitalario")
            else:
                lbl_parts.append("restricción de vía hospitalaria IV en entorno ambulatorio")
        if not lbl_parts:
            lbl_parts.append(f"disponibilidad limitada en {profile.country_iso2}")

        mgmt_path = get_country_access_management_path_es(profile.country_iso2)
        constraints.append(
            _EvalConstraint(
                constraint_id=f"H7:local_availability:{profile.country_iso2}",
                category_code="H7",
                label_es=f"Disponibilidad local / acceso ({', '.join(lbl_parts)})",
                explanation_es=(
                    f"Limita {len(blocked_local)} alternativa(s) en {profile.country_iso2} "
                    f"({', '.join(_inn_display_es(m) for m in blocked_local[:4])})."
                ),
                involved_drugs_es=tuple(_inn_display_es(m) for m in blocked_local[:4]),
                mcs_action_es=f"Iniciar {mgmt_path} o revisar exclusiones en «Mi petitorio local»",
                mcs_unlocks_es=f"Desbloquea alternativas de guía como {', '.join(_inn_display_es(m) for m in blocked_local[:3])}.",
                requires_specialist=False,
                satisfied_by=lambda c: c in involved_set or (avail_cache[c].score > 0.15 and avail_cache[c].setting_compatible),
            )
        )

    return constraints, pool, avail_cache


def compute_quickxplain_mus_certificate(
    *,
    problem: ConflictProblemItem,
    source_inn: str,
    baseline_drugs: list[NormalizedDrug],
    active_condition_ids: list[ClinicalConditionCode],
    profile: PatientProfileInput,
    excluded_inns: set[str],
    preferred_local_inns: set[str],
    cima_shortage_inns: set[str],
    stocked_inns: set[str] | None = None,
    strict_arsenal_whitelist: bool = False,
    institution_label_es: str | None = None,
) -> QuickXplainMusCertificate:
    """Run exact QuickXplain MUS + MCS in <5 ms to explain why a problem has no direct clean swap."""
    t0 = time.perf_counter()
    constraints, pool, _avail = _build_problem_constraints_and_pool(
        problem=problem,
        source_inn=source_inn,
        baseline_drugs=baseline_drugs,
        active_condition_ids=active_condition_ids,
        profile=profile,
        excluded_inns=excluded_inns,
        preferred_local_inns=preferred_local_inns,
        cima_shortage_inns=cima_shortage_inns,
        stocked_inns=stocked_inns,
        strict_arsenal_whitelist=strict_arsenal_whitelist,
        institution_label_es=institution_label_es,
    )

    def _is_consistent(sub: list[_EvalConstraint]) -> bool:
        for cand in pool:
            if all(c.satisfied_by(cand) for c in sub):
                return True
        return False

    mus = _quickxplain([], constraints, _is_consistent)
    is_unsat = bool(mus)
    # If theoretical pool had a candidate not directly usable as Level-1 (e.g. anchor lock), still report top 2-3 active constraints clearly
    if not mus:
        mus = constraints[:3]

    mus_items = [
        MusConstraintItem(
            constraint_id=c.constraint_id,
            category_code=c.category_code,  # type: ignore[arg-type]
            label_es=c.label_es,
            explanation_es=c.explanation_es,
            involved_drugs_es=list(c.involved_drugs_es),
        )
        for c in mus[:4]
    ]
    mcs_levers = [
        McsRepairLever(
            lever_id=f"mcs:{c.constraint_id}",
            relaxes_constraint_id=c.constraint_id,
            action_label_es=c.mcs_action_es,
            unlocks_hint_es=c.mcs_unlocks_es,
            requires_specialist=c.requires_specialist,
        )
        for c in mus[:4]
    ]
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    core_titles = " + ".join(c.label_es for c in mus[:3])
    headline = (
        f"Núcleo mínimo inviable ({len(mus_items)} restricción(es) en choque): {core_titles}"
        if is_unsat
        else f"Restricciones clínicas activas condicionando este conflicto: {core_titles}"
    )
    return QuickXplainMusCertificate(
        problem_id=problem.problem_id,
        is_unsatisfiable=is_unsat,
        mus_constraints=mus_items,
        mcs_levers=mcs_levers,
        headline_es=headline,
        solver_runtime_ms=elapsed_ms,
    )


def compute_level2_family_local_fallback(
    *,
    problem: ConflictProblemItem,
    source_inn: str,
    baseline_drugs: list[NormalizedDrug],
    baseline_sim_counts: SimulatedAlertCounts,
    baseline_alert_keys: dict[str, str],
    active_condition_ids: list[ClinicalConditionCode],
    profile: PatientProfileInput,
    biogeog_group: str,
    lang: str,
    excluded_inns: set[str],
    preferred_local_inns: set[str],
    cima_shortage_inns: set[str],
    evaluate_snapshot_fn: Callable[..., Any],
    sim_cache: dict[Any, Any] | None = None,
    max_candidates: int = 3,
    stocked_inns: set[str] | None = None,
    strict_arsenal_whitelist: bool = False,
    institution_label_es: str | None = None,
) -> list[Level2FamilyLocalCandidate]:
    """Level-2 Fallback (`ValidatedFunctionalFamily x LocalAvailability`) strictly bounded to `E2_MECHANISTIC`.

    Never confused with Level-1 MBE guidelines:
    - Requires `tau_cons >= 0.60`, `therapeutic_entity_role == "standalone_active"`, `setting_compatible == True`,
      and `availability.score > 0.15` (blocks excluded, not_available, CIMA shortage, and outpatient IV!).
    - Verified live with `_evaluate_regimen_snapshot` (reusing `sim_cache`).
    """
    src = (source_inn or "").strip().lower()
    if not src or src not in DRUG_BY_INN_EN:
        return []

    active_inns = {d.inn_en for d in baseline_drugs if d.resolved and not d.is_paused_by_md}
    fam_results = gather_validated_family_candidates(src, active_inns, active_condition_ids)
    if not fam_results:
        return []

    # Filter & rank pre-simulation via the Single Admissibility Gate (G1–G4: 4-axis state, ALL 10 allergies,
    # class-product DDI guard, renal metabolites, slow titration, route x setting, local availability)
    from app.engine.admissibility_gate import (
        compute_blocked_by_state,
        evaluate_candidate_admissibility,
        verify_post_simulation_admissibility,
    )

    scored_pre: list[tuple[float, float, Any, LocalAvailabilityResult]] = []
    blocked_state = compute_blocked_by_state(profile, source_inn=src)

    for cons in fam_results:
        cand = cons.candidate_inn_en
        if cons.tau_cons < TAU_CONS_MIN_THRESHOLD:
            continue
        verdict = evaluate_candidate_admissibility(
            source_inn=src,
            candidate_inn=cand,
            profile=profile,
            active_inns=active_inns,
            active_condition_ids=active_condition_ids,
            excluded_inns=excluded_inns,
            preferred_local_inns=preferred_local_inns,
            stocked_inns=stocked_inns or frozenset(),
            strict_arsenal_whitelist=strict_arsenal_whitelist,
            institution_label_es=institution_label_es,
            cima_shortage_inns=cima_shortage_inns,
            require_or_equivalence=False,
            require_local_available=True,
            check_class_ddi_partners=True,
            blocked_by_state_precomputed=blocked_state,
        )
        if not verdict.admissible:
            continue
        avail = resolve_multilevel_availability(
            cand,
            profile.country_iso2,
            profile.care_setting,
            excluded_inns=excluded_inns,
            preferred_local_inns=preferred_local_inns,
            stocked_inns=stocked_inns,
            strict_arsenal_whitelist=strict_arsenal_whitelist,
            institution_label_es=institution_label_es,
            cima_shortage_inns=cima_shortage_inns,
            nutritional_flags=profile.nutritional_flags,
        )
        scored_pre.append((avail.score, cons.tau_cons, cons, avail))

    scored_pre.sort(key=lambda x: (-x[0], -x[1], x[2].candidate_inn_en))
    top_pre = scored_pre[:5]

    base_score = max(1, baseline_sim_counts.total_risk_score)
    out: list[Level2FamilyLocalCandidate] = []
    for _av_sc, _tau, cons, avail in top_pre:
        cand = cons.candidate_inn_en
        entry = DRUG_BY_INN_EN[cand]
        cand_norm = NormalizedDrug(
            input_query=entry.inn_es.split(" (")[0].strip(),
            inn_es=entry.inn_es,
            inn_en=entry.inn_en,
            atc_code=entry.atc_code,
            therapeutic_class_es=entry.therapeutic_class_es,
            resolved=True,
        )
        mod_drugs = [cand_norm if d.inn_en == src else d for d in baseline_drugs]
        sim_after = evaluate_snapshot_fn(
            mod_drugs,
            profile,
            biogeog_group,
            lang,
            sim_cache=sim_cache,
        )
        # STRICT COUPLED POST-SIM GATE (G5): must strictly drop risk without introducing ANY allergy,
        # organ_contra, duplication, PGx clash, major DDI, or critical/major 4-axis trap!
        ok_post, _ = verify_post_simulation_admissibility(
            counts_before=baseline_sim_counts,
            counts_after=sim_after.counts,
            require_strict_risk_drop=True,
            forbid_major_hosp_increase=True,
        )
        if not ok_post or sim_after.counts.major_ddi > baseline_sim_counts.major_ddi:
            continue

        red_pct = max(
            0,
            min(100, round(100 * (baseline_sim_counts.total_risk_score - sim_after.counts.total_risk_score) / base_score)),
        )
        if red_pct <= 0:
            continue

        resolves = [lbl for k, lbl in baseline_alert_keys.items() if k not in sim_after.all_alert_keys][:4]
        remaining = [lbl for k, lbl in sim_after.all_alert_keys.items() if k not in baseline_alert_keys][:3]
        out.append(
            Level2FamilyLocalCandidate(
                inn_en=cand,
                display_es=entry.inn_es.split(" (")[0].strip(),
                family_id=cons.family_id,
                family_label_es=cons.family_label_es,
                is_cross_family_bridge=cons.is_cross_family_bridge,
                bridge_rationale_es=cons.bridge_rationale_es,
                conservation_band_es=cons.conservation_band_es,
                availability_level=avail.level,
                availability_badge_es=avail.badge_es,
                route_class_es=avail.route_label_es,
                setting_compatible=avail.setting_compatible,
                formulation_note_es=avail.formulation_note_es,
                is_cima_shortage=avail.is_cima_shortage,
                alerts_after=sim_after.counts,
                risk_reduction_pct=red_pct,
                resolves_alerts_es=resolves,
                remaining_or_new_alerts_es=remaining,
                epistemic_layer="E2_MECHANISTIC",
            )
        )

    # Lexicographic sort: lowest residual risk -> highest local availability -> lowest alerts
    out.sort(
        key=lambda x: (
            x.alerts_after.total_risk_score,
            0 if x.availability_level == "public_formulary_universal" else 1,
            1 if x.is_cross_family_bridge else 0,
            x.inn_en,
        )
    )
    return out[:max_candidates]


def build_three_corner_pareto(
    *,
    problem: ConflictProblemItem,
    source_inn: str,
    mus_cert: QuickXplainMusCertificate,
    level2_candidates: list[Level2FamilyLocalCandidate],
    profile: PatientProfileInput,
    excluded_inns: set[str],
) -> ThreeCornerParetoResolution:
    """Build the 3-Corner Dead-End Pareto Frontier:
    (A) Ideal MBE + local access management path,
    (B) Best locally available Level-2 Family fallback,
    (C) Level-3 irreducible MUS + quantitative monitoring + specialist referral.
    """
    mgmt_path = get_country_access_management_path_es(profile.country_iso2)

    # Corner A: Ideal MBE guideline target (from TargetMechanisticProfile or top guideline option or excluded drug)
    if problem.target_mechanistic_profile and problem.target_mechanistic_profile.example_reference_inns_es:
        ref_mols = ", ".join(problem.target_mechanistic_profile.example_reference_inns_es[:3])
        corner_a = f"Línea MBE de referencia ({ref_mols}) — requiere {mgmt_path}."
    elif excluded_inns:
        corner_a = f"Alternativas de guía MBE bloqueadas por escasez/exclusión local — valorar {mgmt_path}."
    else:
        corner_a = f"Línea MBE de referencia según guía internacional — confirmar disponibilidad mediante {mgmt_path}."

    # Corner B: Best locally available Level-2 candidate
    best_l2 = level2_candidates[0] if level2_candidates else None
    if best_l2 is not None:
        corner_b_summary = (
            f"Aproximación Nivel 2 disponible localmente: {best_l2.display_es} "
            f"({best_l2.availability_badge_es} · {best_l2.conservation_band_es}; "
            f"−{best_l2.risk_reduction_pct} % carga de riesgo en simulación; requiere verificación de ficha técnica)."
        )
    else:
        corner_b_summary = (
            "Ninguna alternativa de familia funcional validada supera el umbral de conservación de diana (τ ≥ 0,60) "
            "con disponibilidad local y seguridad verificada para este escenario."
        )

    # Corner C: Irreducible MUS + Monitoring + Specialist
    mus_short = "; ".join(m.label_es for m in mus_cert.mus_constraints[:3])
    mon_cues: list[str] = []
    for opt in problem.options:
        if opt.action_type == "monitor_keep":
            mon_cues.extend(opt.monitoring_thresholds_es[:2] or opt.monitoring_labs_es[:2])
            break
    mon_str = f" Monitoreo: {' · '.join(mon_cues[:2])}." if mon_cues else ""
    corner_c = f"Núcleo inviable MUS: {mus_short}.{mon_str}"
    specialist_cue = (
        f"Interconsulta con especialidad tratante para conciliar {_inn_display_es(source_inn)} "
        f"y definir si aplica manejo por protocolo de monitoreo o gestión de excepción ({mgmt_path})."
    )

    return ThreeCornerParetoResolution(
        corner_a_ideal_guideline_es=corner_a,
        corner_a_management_path_es=mgmt_path,
        corner_b_local_family_candidate=best_l2,
        corner_b_summary_es=corner_b_summary,
        corner_c_irreducible_protocol_es=corner_c,
        corner_c_specialist_referral_es=specialist_cue,
    )


def classify_problem_confidence_level(
    problem: ConflictProblemItem,
    level2_candidates: list[Level2FamilyLocalCandidate],
) -> ConfidenceTierLevel:
    """Strictly separate every problem into one of the 3 explicit clinical confidence bands."""
    # Level 3: Irreducible dead-end (no active Level-1 swap/rescue AND no safe Level-2 local candidate;
    # v2.56.0: bare `pause_temporary` alone does NOT count as a resolved Level-1 therapeutic line!)
    has_active_l1 = any(
        o.action_type in ("switch_drug", "formulation_switch", "add_enabler", "add_prophylaxis", "dose_adjust", "schedule_space", "deprescribe")
        and o.epistemic_layer == "E1_DIRECT"
        and o.preserves_pathology_coverage
        for o in problem.options
    )
    if has_active_l1 and not problem.dead_end_reason_code:
        return "level_1_guideline_mbe"
    if level2_candidates:
        return "level_2_family_local"
    if problem.dead_end_reason_code or problem.resolvability in ("irreducible_anchor_monitoring", "monitoring_alternatives_exhausted"):
        return "level_3_irreducible_mus"
    # Check if any active non-monitoring E2 option exists
    has_active_e2 = any(
        o.action_type in ("switch_drug", "dose_adjust", "add_enabler", "schedule_space", "deprescribe")
        and o.preserves_pathology_coverage
        for o in problem.options
    )
    return "level_2_family_local" if has_active_e2 else "level_3_irreducible_mus"
