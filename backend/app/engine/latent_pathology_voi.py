"""Active Value-of-Information (VoI) Disambiguation Engine — Pieza A (Ola 2 · v2.34.0 · No-SaMD · 0% PHI).

Mathematical Design:
- Computes an INTERNAL factorized log-linear Bayesian posterior P(Z_j = h | R_0, x) over high-impact
  ambiguous pivot drugs (warfarin/VKA, spironolactone/MRA, PPIs, NSBBs, meropenem, HIV ART/HBV,
  triple-therapy aspirin timing, amantadine) using co-medications & categorical organ state.
- Computes BOTH Expected Value of Perfect Information (EVPI / VoI) AND Hard-Constraint Divergence
  Delta_hard(Z_j) = I[exists h1, h2 with P(h1), P(h2) >= eps_safety : L*(h1) violates C_hard(h2)].
- Emits AT MOST 2 non-blocking, strictly neutral clinician confirmation chips (`DisambiguationPromptItem`)
  ONLY when a pivot drug is actively in conflict AND undeclared AND Delta_hard = 1 or VoI >= tau_VoI.
- When a pivot drug is NOT in conflict (or already clearly resolved / declared), VoI = 0 -> ZERO prompts!

REGULATORY GUARANTEE (100% No-SaMD & 0% PHI):
- Posterior probabilities P(Z_j = h | R_0, x) are STRICTLY internal ranking variables and are NEVER
  emitted in API responses, OpenAPI schemas, or UI text (zero diagnostic probabilities!).
- Prompts ask neutral clinical context questions ("¿Cuál es la indicación principal?"), never diagnose.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.schemas import (
    ClinicalConditionCode,
    DisambiguationChoiceChip,
    DisambiguationPromptItem,
    NormalizedDrug,
    PatientProfileInput,
)


@dataclass(frozen=True)
class _HypothesisSpec:
    choice_id: str
    condition_id: ClinicalConditionCode
    label_es: str
    impact_hint_es: str
    time_phase: str
    base_log_prior: float
    # Contextual log-likelihood boosts based on co-medications & categorical profile flags
    comed_boosts: tuple[tuple[frozenset[str], float], ...]
    profile_boost_fn_key: str | None = None
    # Regret matrix penalty when blindly choosing another hypothesis's preferred action
    hard_incompatible_with: frozenset[str] = frozenset()
    regret_if_wrong: float = 20.0


@dataclass(frozen=True)
class _PivotDisambiguationRule:
    prompt_id: str
    trigger_inns: frozenset[str]
    resolved_if_any_declared: frozenset[ClinicalConditionCode]
    question_template_es: str
    minimax_default_note_es: str
    hypotheses: tuple[_HypothesisSpec, ...]
    require_any_partner_inns: frozenset[str] = frozenset()


_PIVOT_RULES: tuple[_PivotDisambiguationRule, ...] = (
    # 1. Warfarina / Acenocumarol (Válvula mecánica vs FA no valvular -> Delta_hard = 1!)
    _PivotDisambiguationRule(
        prompt_id="voi:vka_indication",
        trigger_inns=frozenset({"warfarin", "acenocoumarol"}),
        resolved_if_any_declared=frozenset({"mechanical_heart_valve", "af_nonvalvular", "obstetric_vte_pregnancy"}),
        question_template_es="{drug} participa en un conflicto activo: ¿cuál es la indicación principal de la anticoagulación?",
        minimax_default_note_es="Postura conservadora activa: mientras no se descarte prótesis valvular mecánica o SAF alto riesgo, el optimizador no preselecciona cambio automático a ACOD.",
        hypotheses=(
            _HypothesisSpec(
                choice_id="mech_valve",
                condition_id="mechanical_heart_valve",
                label_es="Válvula mecánica / Estenosis mitral / SAF",
                impact_hint_es="Bloquea cambio a ACOD; conserva AVK + control INR o puente HBPM",
                time_phase="unspecified",
                base_log_prior=-0.9,  # ~25% prior among VKA users -> always >= 0.05 safety floor!
                comed_boosts=((frozenset({"aspirin", "clopidogrel"}), 0.4),),
                hard_incompatible_with=frozenset({"af_nv"}),
                regret_if_wrong=120.0,  # Catastrophic valve thrombosis if switched to DOAC!
            ),
            _HypothesisSpec(
                choice_id="af_nv",
                condition_id="af_nonvalvular",
                label_es="FA no valvular / TEV",
                impact_hint_es="Habilita valorar ACOD (p. ej. Apixabán) si el perfil renal/DDI lo permite",
                time_phase="unspecified",
                base_log_prior=0.2,
                comed_boosts=((frozenset({"bisoprolol", "metoprolol", "amiodarone", "digoxin", "diltiazem"}), 0.6),),
                hard_incompatible_with=frozenset({"mech_valve"}),
                regret_if_wrong=30.0,
            ),
        ),
    ),
    # 2. Espironolactona / Eplerenona (Cirrosis/Ascitis vs IC-FEr vs HTA resistente -> Delta_hard = 1!)
    _PivotDisambiguationRule(
        prompt_id="voi:mra_indication",
        trigger_inns=frozenset({"spironolactone", "eplerenone"}),
        resolved_if_any_declared=frozenset({"cirrhosis_ascites", "hfref_four_pillars", "hta_resistant_ckd"}),
        question_template_es="{drug} genera un conflicto de seguridad: ¿para qué escenario clínico principal se utiliza?",
        minimax_default_note_es="Postura conservadora activa: evita sustituciones por vasodilatadores puros (hidralazina/doxazosina) hasta confirmar si se trata de HTA resistente sin cirrosis ni IC-FEr.",
        hypotheses=(
            _HypothesisSpec(
                choice_id="cirrhosis",
                condition_id="cirrhosis_ascites",
                label_es="Cirrosis / Ascitis",
                impact_hint_es="Bloquea vasodilatadores (hidralazina/doxazosina) y SZC (aporte de Na+)",
                time_phase="unspecified",
                base_log_prior=-1.2,
                comed_boosts=(
                    (frozenset({"lactulose", "rifaximin"}), 2.8),
                    (frozenset({"furosemide", "torasemide", "propranolol", "nadolol"}), 0.8),
                ),
                profile_boost_fn_key="hepatic_any",
                hard_incompatible_with=frozenset({"hta_res"}),
                regret_if_wrong=95.0,
            ),
            _HypothesisSpec(
                choice_id="hfref",
                condition_id="hfref_four_pillars",
                label_es="Insuficiencia cardíaca (IC-FEr)",
                impact_hint_es="Protege pilares de mortalidad; prioriza habilitador de K+ o ajuste coordinado",
                time_phase="unspecified",
                base_log_prior=0.1,
                comed_boosts=(
                    (frozenset({"sacubitril/valsartan"}), 3.0),
                    (frozenset({"empagliflozin", "dapagliflozin", "carvedilol", "bisoprolol"}), 0.9),
                ),
                hard_incompatible_with=frozenset({"hta_res"}),
                regret_if_wrong=75.0,
            ),
            _HypothesisSpec(
                choice_id="hta_res",
                condition_id="hta_resistant_ckd",
                label_es="HTA resistente / ERC",
                impact_hint_es="Habilita líneas antihipertensivas sin K+ (BCC, diurético de asa, doxazosina/clonidina)",
                time_phase="unspecified",
                base_log_prior=-0.2,
                comed_boosts=((frozenset({"amlodipine", "nifedipine", "hydrochlorothiazide", "chlorthalidone"}), 1.0),),
                hard_incompatible_with=frozenset({"cirrhosis", "hfref"}),
                regret_if_wrong=28.0,
            ),
        ),
    ),
    # 3. IBP en conflicto (Esofagitis LA C/D / Barrett / HDA vs ERGE leve / Gastroprotección -> Delta_hard = 1!)
    _PivotDisambiguationRule(
        prompt_id="voi:ppi_indication",
        trigger_inns=frozenset({"omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole", "dexlansoprazole"}),
        resolved_if_any_declared=frozenset({"esophagitis_la_cd_barrett_ugib", "gerd_mild_functional"}),
        question_template_es="{drug} interfiere con otro medicamento del esquema: ¿existe indicación obligatoria de supresión ácida potente?",
        minimax_default_note_es="Postura conservadora activa: ante duda entre esofagitis grave y reflujo leve, prioriza alternativas que conserven supresión ácida (pantoprazol, EC-MPS o rotación del fármaco acompañante).",
        hypotheses=(
            _HypothesisSpec(
                choice_id="esoph_cd",
                condition_id="esophagitis_la_cd_barrett_ugib",
                label_es="Esofagitis C/D · Barrett · Úlcera / HDA",
                impact_hint_es="Protege el IBP como ancla; impide bajar a antiácido/H2 o deprescribir",
                time_phase="unspecified",
                base_log_prior=-0.5,
                comed_boosts=((frozenset({"aspirin", "clopidogrel", "warfarin", "apixaban", "rivaroxaban"}), 0.6),),
                hard_incompatible_with=frozenset({"gerd_mild"}),
                regret_if_wrong=85.0,
            ),
            _HypothesisSpec(
                choice_id="gerd_mild",
                condition_id="gerd_mild_functional",
                label_es="ERGE leve / Dispepsia / Gastroprotección reevaluable",
                impact_hint_es="Permite valorar desescalada, deprescripción AGA o barrera física",
                time_phase="unspecified",
                base_log_prior=0.3,
                comed_boosts=(),
                hard_incompatible_with=frozenset({"esoph_cd"}),
                regret_if_wrong=22.0,
            ),
        ),
    ),
    # 4. VIH en conflicto con IBP / TAR -> Estado HBsAg (Coinfección VHB) -> Delta_hard = 1!
    _PivotDisambiguationRule(
        prompt_id="voi:hiv_hbv_status",
        trigger_inns=frozenset({"rilpivirine", "darunavir", "atazanavir", "efavirenz"}),
        resolved_if_any_declared=frozenset({"hbv_chronic_coinfection"}),
        question_template_es="Antes de valorar rotación del esquema antirretroviral ({drug}): ¿existe coinfección por Hepatitis B (HBsAg+)?",
        minimax_default_note_es="Postura conservadora activa: si se desconoce HBsAg, se priorizan esquemas TAR con tenofovir (TDF/TAF + FTC/3TC) y se evita simplificar a biterapia DTG/3TC.",
        hypotheses=(
            _HypothesisSpec(
                choice_id="hbv_pos",
                condition_id="hbv_chronic_coinfection",
                label_es="Sí · Coinfección VHB (HBsAg+)",
                impact_hint_es="Obliga a conservar TDF o TAF + FTC/3TC; bloquea biterapia DTG/3TC",
                time_phase="unspecified",
                base_log_prior=-1.0,
                comed_boosts=((frozenset({"tenofovir disoproxil", "tenofovir alafenamide", "entecavir"}), 0.9),),
                hard_incompatible_with=frozenset({"hiv_only"}),
                regret_if_wrong=110.0,
            ),
            _HypothesisSpec(
                choice_id="hiv_only",
                condition_id="hiv_art_chronic",
                label_es="No · HBsAg negativo confirmado",
                impact_hint_es="Habilita tanto esquemas triples (BIC/FTC/TAF, DTG+TDF/FTC) como DTG/3TC",
                time_phase="unspecified",
                base_log_prior=0.5,
                comed_boosts=(),
                hard_incompatible_with=frozenset({"hbv_pos"}),
                regret_if_wrong=20.0,
            ),
        ),
    ),
    # 5. Meropenem + Valproato fuera de UCI (Shock séptico BLEE vs cultivo sensible no-BLEE)
    _PivotDisambiguationRule(
        prompt_id="voi:carbapenem_esbl",
        trigger_inns=frozenset({"meropenem", "ertapenem", "imipenem"}),
        resolved_if_any_declared=frozenset({"septic_shock_esbl"}),
        question_template_es="{drug} desploma el ácido valproico: ¿se trata de infección grave o bacteriemia por BLEE?",
        minimax_default_note_es="Postura conservadora activa: no rotar Meropenem a cefepima/pip-tazo si existe sospecha de BLEE o sepsis grave (ensayo MERINO).",
        require_any_partner_inns=frozenset({"valproic acid"}),
        hypotheses=(
            _HypothesisSpec(
                choice_id="esbl_yes",
                condition_id="septic_shock_esbl",
                label_es="Sí · Sepsis / BLEE (conservar carbapenémico)",
                impact_hint_es="Bloquea cefepima/pip-tazo (MERINO); redirige a puente con Levetiracetam/Lacosamida",
                time_phase="unspecified",
                base_log_prior=0.2,
                comed_boosts=((frozenset({"norepinephrine", "vancomycin", "vasopressin"}), 2.4),),
                profile_boost_fn_key="icu_setting",
                hard_incompatible_with=frozenset({"non_esbl"}),
                regret_if_wrong=105.0,
            ),
            _HypothesisSpec(
                choice_id="non_esbl",
                condition_id="gerd_mild_functional",  # Replaced below cleanly via no-lock context
                label_es="No · Antibiograma sensible a no-carbapenémico",
                impact_hint_es="Permite valorar antibiótico alternativo según cultivo conservando valproato",
                time_phase="unspecified",
                base_log_prior=-0.6,
                comed_boosts=(),
                hard_incompatible_with=frozenset({"esbl_yes"}),
                regret_if_wrong=25.0,
            ),
        ),
    ),
    # 6. Carvedilol / Propranolol con alteración hepática (HTA portal vs IC-FEr)
    _PivotDisambiguationRule(
        prompt_id="voi:nsbb_indication",
        trigger_inns=frozenset({"carvedilol", "propranolol", "nadolol"}),
        resolved_if_any_declared=frozenset({"portal_htn_variceal_prophylaxis", "hfref_four_pillars", "cirrhosis_ascites"}),
        question_template_es="{drug} participa en un conflicto: ¿se indica para profilaxis variceal (HTA portal) o cardiopatía (IC-FEr / FA)?",
        minimax_default_note_es="Postura conservadora activa: en presencia de alteración hepática, evita cambiar BBNS por β1-selectivo hasta descartar hipertensión portal.",
        hypotheses=(
            _HypothesisSpec(
                choice_id="portal_htn",
                condition_id="portal_htn_variceal_prophylaxis",
                label_es="Hipertensión portal / Profilaxis variceal",
                impact_hint_es="Bloquea sustitución por β1-selectivo (bisoprolol/metoprolol); sigue Baveno VII",
                time_phase="unspecified",
                base_log_prior=-0.6,
                comed_boosts=((frozenset({"spironolactone", "lactulose", "rifaximin"}), 1.6),),
                profile_boost_fn_key="hepatic_any",
                hard_incompatible_with=frozenset({"hfref_bb"}),
                regret_if_wrong=80.0,
            ),
            _HypothesisSpec(
                choice_id="hfref_bb",
                condition_id="hfref_four_pillars",
                label_es="IC-FEr / Control de frecuencia cardíaca",
                impact_hint_es="Habilita betabloqueadores cardioselectivos con evidencia (bisoprolol/metoprolol)",
                time_phase="unspecified",
                base_log_prior=0.3,
                comed_boosts=((frozenset({"sacubitril/valsartan", "empagliflozin", "dapagliflozin"}), 1.6),),
                hard_incompatible_with=frozenset({"portal_htn"}),
                regret_if_wrong=24.0,
            ),
        ),
    ),
)


def _eval_profile_boost(fn_key: str | None, profile: PatientProfileInput) -> float:
    if not fn_key:
        return 0.0
    if fn_key == "hepatic_any":
        if profile.hepatic_child_pugh in ("child_b", "child_c"):
            return 3.4
        if profile.hepatic_child_pugh == "child_a" or profile.hepatic_status == "impaired":
            return 1.5
        return -1.4
    if fn_key == "icu_setting":
        if profile.care_setting == "icu":
            return 2.6
        if profile.care_setting in ("emergency_ed", "hospital_ward"):
            return 0.6
        return -0.8
    return 0.0


def _compute_internal_posterior(
    rule: _PivotDisambiguationRule,
    active_inns: set[str],
    profile: PatientProfileInput,
) -> dict[str, float]:
    """Strictly internal log-linear posterior P(Z_j = h | R_0, x) — NEVER exposed externally!"""
    log_weights: dict[str, float] = {}
    for hyp in rule.hypotheses:
        lw = hyp.base_log_prior + _eval_profile_boost(hyp.profile_boost_fn_key, profile)
        for comed_set, boost in hyp.comed_boosts:
            if active_inns & comed_set:
                lw += boost
        log_weights[hyp.choice_id] = lw
    max_lw = max(log_weights.values())
    exps = {k: math.exp(v - max_lw) for k, v in log_weights.items()}
    z = sum(exps.values()) or 1.0
    return {k: v / z for k, v in exps.items()}


def compute_voi_disambiguation_prompts(
    *,
    drugs: list[NormalizedDrug],
    conflict_inns: set[str],
    profile: PatientProfileInput,
    declared_condition_ids: set[ClinicalConditionCode],
    inferred_condition_ids: list[ClinicalConditionCode],
    max_prompts: int = 2,
    eps_safety: float = 0.05,
    tau_voi: float = 10.0,
) -> tuple[list[DisambiguationPromptItem], str | None]:
    """Compute Active Value-of-Information (VoI) clarification prompts (Pieza A).

    Returns `(prompts[:max_prompts], minimax_safe_note_es)`.
    - Zero prompts when no ambiguous pivot drug is in active conflict (`VoI == 0`).
    - Zero prompts when the clinician or Pascal Clínico already declared a resolving condition.
    - Maximum 2 prompts ranked by `(delta_hard, expected_voi)` to eliminate alert fatigue.
    """
    if not conflict_inns:
        return [], None

    active_inns = {d.inn_en for d in drugs if d.resolved and not d.is_paused_by_md}
    drug_by_inn = {d.inn_en: d for d in drugs if d.resolved}
    scored: list[tuple[int, float, DisambiguationPromptItem]] = []

    for rule in _PIVOT_RULES:
        # 1. Skip if clinician / Pascal Clínico already explicitly declared one of the resolving conditions
        if declared_condition_ids & rule.resolved_if_any_declared:
            continue
        # 2. Skip if no trigger drug is actively involved in a conflict (VoI == 0 guaranteed!)
        hit_inns = sorted(rule.trigger_inns & conflict_inns)
        if not hit_inns:
            continue
        if rule.require_any_partner_inns and not (active_inns & rule.require_any_partner_inns):
            continue
        # For NSBB prompt, only fire when hepatic status/cirrhosis or hyperK makes portal HTN plausible
        if rule.prompt_id == "voi:nsbb_indication" and not (
            profile.hepatic_status == "impaired"
            or profile.hepatic_child_pugh != "none"
            or bool(active_inns & {"spironolactone", "lactulose", "rifaximin"})
        ):
            continue
        # For MRA prompt, skip if unmistakably Child-Pugh B/C + lactulose/rifaximin already inferred
        if rule.prompt_id == "voi:mra_indication" and (
            profile.hepatic_child_pugh in ("child_b", "child_c") and bool(active_inns & {"lactulose", "rifaximin"})
        ):
            continue
        # For Meropenem ESBL prompt, skip if already unmistakably ICU septic shock
        if rule.prompt_id == "voi:carbapenem_esbl" and (
            "septic_shock_esbl" in inferred_condition_ids and profile.care_setting == "icu"
        ):
            continue

        # 3. Compute strictly internal posterior P(Z_j = h | R_0, x)
        post = _compute_internal_posterior(rule, active_inns, profile)
        plausible = [h for h in rule.hypotheses if post.get(h.choice_id, 0.0) >= eps_safety]
        if len(plausible) <= 1:
            continue

        # 4. Compute Hard-Constraint Divergence (Delta_hard) & Expected Value of Information (EVPI / VoI)
        plausible_ids = {h.choice_id for h in plausible}
        delta_hard = any(bool(h.hard_incompatible_with & plausible_ids) for h in plausible)
        # Expected regret avoided by resolving ambiguity before choosing an aggressive line
        # Blind minimax strategy protects against worst-case incompatibility -> sacrifices upside of non-catastrophic branch
        evpi = sum(
            post[h.choice_id] * h.regret_if_wrong * (1.0 - post[h.choice_id])
            for h in plausible
        )
        if not delta_hard and evpi < tau_voi:
            continue

        pivot_inn = hit_inns[0]
        pivot_drug = drug_by_inn.get(pivot_inn)
        pivot_es = pivot_drug.inn_es.split(" (")[0].strip() if pivot_drug else pivot_inn.title()

        # Build strictly neutral confirmation choices (filter out dummy placeholder if needed)
        chips: list[DisambiguationChoiceChip] = []
        for h in rule.hypotheses:
            if rule.prompt_id == "voi:carbapenem_esbl" and h.choice_id == "non_esbl":
                continue  # Only emit canonical condition chip for ESBL; clinician can dismiss if non-ESBL
            chips.append(
                DisambiguationChoiceChip(
                    choice_id=f"{rule.prompt_id}:{h.choice_id}",
                    label_es=h.label_es,
                    impact_hint_es=h.impact_hint_es,
                    condition_id=h.condition_id,
                    time_phase=h.time_phase,  # type: ignore[arg-type]
                )
            )
        if not chips:
            continue

        item = DisambiguationPromptItem(
            prompt_id=rule.prompt_id,
            pivot_drug_inn_en=pivot_inn,
            pivot_drug_es=pivot_es,
            question_es=rule.question_template_es.format(drug=pivot_es),
            has_hard_constraint_divergence=delta_hard,
            minimax_default_note_es=rule.minimax_default_note_es,
            choices=chips,
        )
        scored.append((1 if delta_hard else 0, evpi, item))

    scored.sort(key=lambda t: (-t[0], -t[1], t[2].prompt_id))
    selected = [t[2] for t in scored[:max_prompts]]
    minimax_note = (
        "Modo minimax conservador activo: hasta confirmar las aclaraciones opcionales de indicación, "
        "el motor prioriza portafolios seguros compatibles con el escenario clínico de mayor riesgo."
        if selected
        else None
    )
    return selected, minimax_note
