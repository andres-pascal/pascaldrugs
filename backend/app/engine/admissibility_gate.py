"""Single Admissibility Gate (G1–G5) & Unified OR-Substitution Contract (Ola 2 · v2.37.0).

Eliminates the 7-path divergence in `regimen_optimizer.py`, `dead_end_rescue.py`,
`portfolio_line_solver.py`, and `dead_end_mus_fallback.py` by enforcing ONE canonical
admissibility contract before AND after coupled simulation:

- G1: Entity role (`standalone_active`), substitute policy (`!= never_suggest_auto`), and strict
      OR-substitution equivalence (`ValidatedFunctionalFamily` / `AllowedCrossFamilyBridge` /
      homogeneous `SAFE_HOMOGENEOUS_ATC4` — NEVER coarse `AND`-pillar buckets like `hta_bp_control`).
- G2: Unconditional + source-scoped `HardDiseaseContraindication` (H3) AND class-product DDI
      causal-class guard (`get_causal_ddi_class_for_drug_against_partner`).
- G3: Unified 4-axis `compute_blocked_by_state` (Child B/C, encephalopathy precipitants, AKI, HD,
      QTc, NPO, hypoglycemia, hyponatremia, portal-HTN NSBB), ALL 10 `AllergyTag`s via
      `evaluate_allergies_and_excipients`, renal metabolites, slow titration, duplications, and
      geriatric ACB burden.
- G4: Route x care-setting compatibility (`outpatient` IV/IM block), local exclusions, and optional
      multilevel local availability / CIMA shortage gate.
- G5: Coupled post-simulation invariant verification (never increase allergies, organ_contra,
      duplications, pgx_actionable, hospital_4axis_critical, or introduce blocking critical/major
      non-spacing edges or `avoid_vulnerable_organ` shifts).

Also records concise FDA Non-Device CDS Criterion-4 `SuppressedCandidateTraceItem` entries so
clinicians can inspect WHY a candidate was filtered out. 100 % Clean-Room · No-SaMD · 0 % PHI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from app.data.condition_catalog import (
    _CARDIOSELECTIVE_BB_INNS,
    _NSBB_PORTAL_INNS,
    check_hard_disease_contraindication,
)
from app.data.cyp_phenoconversion import GERIATRIC_ALERTS_ES
from app.data.ddi_class_rules import (
    find_class_product_ddi,
    get_causal_ddi_class_for_drug_against_partner,
)
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.hospital_safety_catalog import (
    AKI_DIRECT_NEPHROTOXINS,
    AKI_RAPID_ACCUMULATORS,
    CHILD_PUGH_BC_CONTRA_INNS,
    CHILD_PUGH_C_CONTRA_B_REDUCE_INNS,
    HD_AVOID_OR_CONTRA_INNS,
    HEPATIC_ENCEPHALOPATHY_PRECIPITANTS,
    HIGH_RISK_QTC_INNS,
    HYPOGLYCEMIA_AND_MASKING_INNS,
    HYPONATREMIA_SIADH_TRIGGERS,
    NPO_CRITICAL_BRIDGE_INNS,
)
from app.data.local_availability import (
    classify_route_delivery_class,
    is_route_compatible_with_setting,
    resolve_multilevel_availability,
)
from app.data.mechanistic_tensor import (
    SAFE_HOMOGENEOUS_ATC4,
    infer_mechanistic_tensor,
)
from app.data.validated_functional_families import (
    TAU_CONS_MIN_THRESHOLD,
    evaluate_target_conservation,
)
from app.engine.burden_and_allergies import ACB_SCORE_BY_INN, evaluate_allergies_and_excipients
from app.schemas import (
    ClinicalConditionCode,
    NormalizedDrug,
    PatientProfileInput,
    SimulatedAlertCounts,
    SuppressedCandidateTraceItem,
)

# Never automatically suggest as substitute (high-alert narrow-TI / teratogen / abuse / non-interchangeable)
NEVER_SUGGEST_AS_SUBSTITUTE_INNS: frozenset[str] = frozenset(
    {
        "clozapine",
        "lithium",
        "methotrexate",
        "amiodarone",
        "digoxin",
        "theophylline",
        "thalidomide",
        "lenalidomide",
        "isotretinoin",
        "ketoconazole",
        "cisapride",
        "thioridazine",
        "meperidine",
        "pethidine",
        "fentanyl",
        "methadone",
        "warfarin",
        "acenocoumarol",
        "phenprocoumon",
        "brivudine",
        # v2.46.0 P0 safety unification (high-abuse hypnotics, Class III/I antiarrhythmics, ergots, irreversible MAOIs, high-QTc/D2)
        "flunitrazepam",
        "nitrazepam",
        "triazolam",
        "midazolam",
        "sotalol",
        "dofetilide",
        "dronedarone",
        "ergotamine",
        "pimozide",
        "colchicine",
        "phenelzine",
        "tranylcypromine",
        "domperidone",
        "chlorpromazine",
    }
)

# Acute loadable/supplementable drugs NOT blindly blocked in AKI when adjusted
_AKI_ADJUSTABLE_ACUTE_INNS: frozenset[str] = frozenset(
    {"levetiracetam", "lacosamide", "cefepime", "meropenem", "vancomycin", "daptomycin", "linezolid"}
)

# Geriatric Beers high-risk caution-only drugs not auto-suggested in frail/older adults
_GERIATRIC_AVOID_AUTO_INNS: frozenset[str] = frozenset(
    {"glibenclamide", "glimepiride", "metoclopramide", "domperidone", "doxazosin", "zolpidem"}
)


@dataclass(frozen=True)
class AdmissibilityVerdict:
    admissible: bool
    veto_gate_codes: tuple[str, ...] = ()
    rule_id: str | None = None
    reason_es: str = ""
    source_citation_es: str = ""
    equivalence_tau: float | None = None


@dataclass
class SuppressedCandidateLedger:
    """Bounded Criterion-4 audit collector for suppressed optimizer candidates (per-source fair budget)."""

    max_entries: int = 120
    max_per_source: int = 12
    items: list[SuppressedCandidateTraceItem] = field(default_factory=list)
    _seen: set[tuple[str, str, str]] = field(default_factory=set)
    _per_source: dict[str, int] = field(default_factory=dict)

    def record(
        self,
        *,
        source_inn_en: str,
        candidate_inn_en: str,
        origin_lane: Literal[
            "level_0_direct",
            "pgx_cpic_switch",
            "level_1_rescue",
            "level_1_portfolio",
            "level_2_family_local",
        ],
        verdict: AdmissibilityVerdict,
    ) -> None:
        if verdict.admissible or len(self.items) >= self.max_entries:
            return
        src = (source_inn_en or "").strip().lower()
        if self._per_source.get(src, 0) >= self.max_per_source:
            return
        cand = (candidate_inn_en or "").strip().lower()
        key = (src, cand, verdict.veto_gate_codes[0] if verdict.veto_gate_codes else "veto")
        if key in self._seen:
            return
        self._seen.add(key)
        self._per_source[src] = self._per_source.get(src, 0) + 1
        entry = DRUG_BY_INN_EN.get(cand)
        disp_es = entry.inn_es.split(" (")[0].strip() if entry else cand
        self.items.append(
            SuppressedCandidateTraceItem(
                source_inn_en=src,
                candidate_inn_en=cand,
                candidate_display_es=disp_es,
                origin_lane=origin_lane,
                veto_gate_codes=list(verdict.veto_gate_codes),
                rule_id=verdict.rule_id,
                reason_es=verdict.reason_es or "Candidato excluido por puerta única de admisibilidad clínica.",
                source_citation_es=verdict.source_citation_es or "FDA SPL · EMA EPAR · Guías MBE",
            )
        )

    def record_simulation_veto(
        self,
        *,
        source_inn_en: str,
        candidate_inn_en: str,
        veto_code: str,
        reason_es: str,
        origin_lane: Literal[
            "level_0_direct",
            "pgx_cpic_switch",
            "level_1_rescue",
            "level_1_portfolio",
            "level_2_family_local",
        ] = "level_0_direct",
        source_citation_es: str = "Simulación PK/PD en vivo · FDA SPL · EMA EPAR",
    ) -> None:
        if len(self.items) >= self.max_entries:
            return
        src = (source_inn_en or "").strip().lower()
        if self._per_source.get(src, 0) >= self.max_per_source:
            return
        cand = (candidate_inn_en or "").strip().lower()
        key = (src, cand, veto_code)
        if key in self._seen:
            return
        self._seen.add(key)
        self._per_source[src] = self._per_source.get(src, 0) + 1
        entry = DRUG_BY_INN_EN.get(cand)
        disp_es = entry.inn_es.split(" (")[0].strip() if entry else cand
        self.items.append(
            SuppressedCandidateTraceItem(
                source_inn_en=src,
                candidate_inn_en=cand,
                candidate_display_es=disp_es,
                origin_lane=origin_lane,
                veto_gate_codes=[veto_code],
                rule_id=veto_code.lower(),
                reason_es=reason_es,
                source_citation_es=source_citation_es,
            )
        )


def compute_blocked_by_state(
    profile: PatientProfileInput,
    source_inn: str | None = None,
) -> frozenset[str]:
    """Single Source of Truth for 4-axis patient-state blocked candidates across all 7 solver paths."""
    metab_flags = set(profile.metabolic_flags or [])
    nutr_flags = set(profile.nutritional_flags or [])
    is_hepatic_patient = (
        profile.hepatic_child_pugh in ("child_a", "child_b", "child_c")
        or profile.hepatic_status == "impaired"
    )
    is_cirrhosis_bc = profile.hepatic_child_pugh in ("child_b", "child_c")
    blocked: set[str] = set()

    if is_cirrhosis_bc:
        blocked.update(CHILD_PUGH_BC_CONTRA_INNS)
        blocked.update(HEPATIC_ENCEPHALOPATHY_PRECIPITANTS)
    if profile.hepatic_child_pugh == "child_c":
        from app.data.organ_severity_taxonomy import CHILD_PUGH_C_DOSE_CAP_PREFERRED_INNS

        blocked.update(CHILD_PUGH_C_CONTRA_B_REDUCE_INNS - CHILD_PUGH_C_DOSE_CAP_PREFERRED_INNS)
    if profile.renal_context in ("hemodialysis", "peritoneal_dialysis", "crrt"):
        blocked.update(HD_AVOID_OR_CONTRA_INNS)
    if profile.renal_context == "aki_unstable":
        blocked.update(AKI_DIRECT_NEPHROTOXINS)
        blocked.update(AKI_RAPID_ACCUMULATORS - _AKI_ADJUSTABLE_ACUTE_INNS)
    if "npo_fasting" in nutr_flags:
        blocked.update(NPO_CRITICAL_BRIDGE_INNS)
    if "baseline_qtc_prolonged" in metab_flags:
        blocked.update(HIGH_RISK_QTC_INNS)
    if "hypoglycemia_risk" in metab_flags:
        blocked.update(HYPOGLYCEMIA_AND_MASKING_INNS)
    if "hyponatremia" in metab_flags:
        blocked.update(HYPONATREMIA_SIADH_TRIGGERS)
    if source_inn and source_inn.strip().lower() in _NSBB_PORTAL_INNS and is_hepatic_patient:
        blocked.update(_CARDIOSELECTIVE_BB_INNS)

    return frozenset(blocked)


def is_allergy_blocked_for_inn(cand_inn: str, profile: PatientProfileInput) -> tuple[bool, str]:
    """Check ALL 10 AllergyTags via the canonical `evaluate_allergies_and_excipients` engine (0 substring hacks)."""
    if not profile.allergies:
        return False, ""
    inn = (cand_inn or "").strip().lower()
    entry = DRUG_BY_INN_EN.get(inn)
    if entry is None:
        return False, ""
    nd = NormalizedDrug(
        input_query=entry.inn_es,
        inn_en=entry.inn_en,
        inn_es=entry.inn_es,
        rxcui=entry.rxcui,
        atc_code=entry.atc_code,
        therapeutic_class_es=entry.therapeutic_class_es,
        resolution_source="local_catalog",
    )
    alerts = evaluate_allergies_and_excipients([nd], profile)
    allergy_hits = [a for a in alerts if a.alert_kind == "drug_allergy"]
    if allergy_hits:
        return True, allergy_hits[0].label_es
    return False, ""


def is_valid_or_substitute(
    source_inn: str,
    candidate_inn: str,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
) -> tuple[bool, float, str]:
    """Strict OR-Substitution Equivalence (retiring coarse AND-pillar `shares_therapeutic_pillar`!).

    Returns `(is_valid_or, tau_cons, rationale_es)`.
    Permits substitution ONLY when:
    1. Both entities are `standalone_active` medications and candidate is not `never_suggest_auto`, AND
    2. `evaluate_target_conservation(cand, src, active_condition_ids)` approves either:
       - Same `ValidatedFunctionalFamily`, OR
       - Explicit `AllowedCrossFamilyBridge` (respecting `required_conditions` / `forbidden_conditions`), OR
       - Homogeneous `SAFE_HOMOGENEOUS_ATC4` non-heterogeneous bucket (`tau_cons >= 0.60`, zero polarity conflict).

    Guarantees by construction that AND-complementary pillars NEVER cross-substitute:
    `furosemide -/-> bisoprolol`, `dapagliflozin -/-> sacubitril/valsartan`,
    `abatacept -/-> prednisone`, `imatinib -/-> cisplatin`, `vancomycin -/-> nitrofurantoin`,
    `rifampin -/-> isoniazid`, `verapamil -/-> sotalol`.
    """
    src = (source_inn or "").strip().lower()
    cand = (candidate_inn or "").strip().lower()
    if not src or not cand or src == cand:
        return False, 0.0, "Mismo fármaco o vacío."
    if src not in DRUG_BY_INN_EN or cand not in DRUG_BY_INN_EN:
        return False, 0.0, "Fármaco fuera del catálogo canónico."
    t_src = infer_mechanistic_tensor(src)
    t_cand = infer_mechanistic_tensor(cand)
    if t_src.therapeutic_entity_role != "standalone_active" or t_cand.therapeutic_entity_role != "standalone_active":
        return False, 0.0, "Entidad no intercambiable (coadyuvante, booster o antídoto)."
    # Specialist-supervised DOAC -> Warfarin rescue strictly for mechanical valve or CKD G4-G5/ESRD
    cond_set_or = set(active_condition_ids or ())
    is_valve_or_esrd_vka_rescue = (
        cand == "warfarin"
        and src in ("apixaban", "rivaroxaban", "dabigatran", "edoxaban")
        and bool(cond_set_or & {"mechanical_heart_valve", "chronic_kidney_disease_g4_g5"})
    )
    if t_cand.substitute_policy == "never_suggest_auto" and not is_valve_or_esrd_vka_rescue:
        return False, 0.0, "Política de seguridad restringe sustitución automática."
    if is_valve_or_esrd_vka_rescue:
        return True, 0.78, "Transición supervisada por especialista hacia AVK (warfarina con control INR) en válvula mecánica o ERC terminal (ESC/KDIGO)."

    cons = evaluate_target_conservation(cand, src, active_condition_ids)
    if cons.accepted and cons.tau_cons >= TAU_CONS_MIN_THRESHOLD:
        return True, cons.tau_cons, cons.bridge_rationale_es or cons.family_label_es

    # Strict fallback ONLY for homogeneous same-ATC4 peers not yet enumerated in VFF (never cross-ATC4!)
    # v2.46.0 P0 + v2.56.0: never equate Class III sotalol with C07AA BBs, ditan lasmiditan with N02CC triptans,
    # parenteral ICU argatroban with B01AE dabigatran, or non-steroidal finerenone with C03DA steroidal MRAs!
    _ATC4_PEER_EXCLUSIONS: dict[str, frozenset[str]] = {
        "C07AA": frozenset({"sotalol"}),
        "N02CC": frozenset({"lasmiditan"}),
        "B01AE": frozenset({"argatroban"}),
        "C03DA": frozenset({"finerenone"}),
    }
    if (
        t_src.atc4
        and t_src.atc4 == t_cand.atc4
        and t_src.atc4 in SAFE_HOMOGENEOUS_ATC4
        and not t_src.is_heterogeneous_x_bucket
        and not t_cand.is_heterogeneous_x_bucket
        and not cons.rejection_reason_es
        and src not in _ATC4_PEER_EXCLUSIONS.get(t_src.atc4, frozenset())
        and cand not in _ATC4_PEER_EXCLUSIONS.get(t_src.atc4, frozenset())
    ):
        return True, 0.85, f"Misma clase homogénea ATC-4 ({t_src.atc4})."

    return False, cons.tau_cons, cons.rejection_reason_es or "No comparten familia funcional OR ni puente terapéutico validado."


def evaluate_candidate_admissibility(
    *,
    source_inn: str,
    candidate_inn: str,
    profile: PatientProfileInput,
    active_inns: set[str] | frozenset[str],
    active_condition_ids: list[ClinicalConditionCode],
    excluded_inns: set[str] | frozenset[str] = frozenset(),
    preferred_local_inns: set[str] | frozenset[str] = frozenset(),
    stocked_inns: set[str] | frozenset[str] = frozenset(),
    strict_arsenal_whitelist: bool = False,
    institution_label_es: str | None = None,
    cima_shortage_inns: set[str] | frozenset[str] = frozenset(),
    action_type: str = "switch_drug",
    require_or_equivalence: bool = False,
    require_local_available: bool = False,
    check_class_ddi_partners: bool = True,
    occupied_dup_ids: set[str] | None = None,
    cand_dup_ids: set[str] | None = None,
    blocked_by_state_precomputed: frozenset[str] | None = None,
    base_acb_sum: int | None = None,
    allow_enabler_role: bool = False,
) -> AdmissibilityVerdict:
    """Single Admissibility Gate (G1–G4) shared across ALL 7 solver candidate generators."""
    src = (source_inn or "").strip().lower()
    cand = (candidate_inn or "").strip().lower()
    if not cand or cand not in DRUG_BY_INN_EN:
        return AdmissibilityVerdict(False, ("G1_UNKNOWN_INN",), reason_es="Candidato no existe en el catálogo.")
    entry = DRUG_BY_INN_EN[cand]
    # Allow prescription prolonged-release melatonin (ATC N05CH01 · EMA Circadin) as an insomnia substitute while blocking herbal supplements
    if entry.product_category != "medication" and not allow_enabler_role and cand != "melatonin":
        return AdmissibilityVerdict(False, ("G1_NON_MEDICATION",), reason_es="No es medicamento de prescripción.")
    if cand in NEVER_SUGGEST_AS_SUBSTITUTE_INNS:
        return AdmissibilityVerdict(
            False,
            ("G1_NEVER_AUTO_SUBSTITUTE",),
            rule_id="G1:never_auto_substitute",
            reason_es=f"{entry.inn_es} requiere indicación directa de especialista y no se propone como sustituto automático.",
            source_citation_es="ISMP High-Alert · FDA SPL",
        )

    # G1: Entity role, substitute policy & optional strict OR-family equivalence
    t_cand = infer_mechanistic_tensor(cand)
    t_src = infer_mechanistic_tensor(src) if src and src in DRUG_BY_INN_EN else None
    if not allow_enabler_role and t_cand.therapeutic_entity_role != "standalone_active":
        return AdmissibilityVerdict(
            False,
            ("G1_NON_STANDALONE_ENTITY",),
            rule_id="G1:entity_role",
            reason_es=f"{entry.inn_es} tiene rol no autónomo ({t_cand.therapeutic_entity_role}).",
        )
    if t_cand.substitute_policy == "never_suggest_auto" and not allow_enabler_role:
        return AdmissibilityVerdict(
            False,
            ("G1_SUBSTITUTE_POLICY_LOCKED",),
            rule_id="G1:substitute_policy",
            reason_es=f"{entry.inn_es} está restringido para sustitución automática.",
        )

    tau_val: float | None = None
    if require_or_equivalence and src:
        ok_or, tau_or, or_reason = is_valid_or_substitute(src, cand, active_condition_ids)
        tau_val = tau_or
        if not ok_or:
            return AdmissibilityVerdict(
                False,
                ("G1_OR_EQUIVALENCE_REJECTED",),
                rule_id="G1:or_family_conservation",
                reason_es=or_reason,
                source_citation_es="Ontología de Familias Funcionales OR (v2.37.0)",
                equivalence_tau=tau_or,
            )

    # G2: Hard disease contraindications (H3) + causal class-product DDI guard against active partners
    if active_condition_ids:
        is_hd_blk, hd_reason = check_hard_disease_contraindication(
            candidate_inn=cand,
            action_type=action_type,
            active_condition_ids=active_condition_ids,
            source_inn=src,
        )
        if is_hd_blk:
            return AdmissibilityVerdict(
                False,
                ("G2_HARD_DISEASE_CONTRA",),
                rule_id="H3:disease_contra",
                reason_es=hd_reason or "Contraindicación dura por enfermedad activa.",
                source_citation_es="Guías MBE / FDA SPL / EMA EPAR",
                equivalence_tau=tau_val,
            )

    if check_class_ddi_partners:
        other_partners = [p for p in active_inns if p != src and p != cand]
        for partner in other_partners:
            cls_hit = find_class_product_ddi(cand, partner)
            if cls_hit is not None and cls_hit[0].severity == "major" and not cls_hit[0].spacing_solvable:
                rule = cls_hit[0]
                return AdmissibilityVerdict(
                    False,
                    ("G2_CLASS_DDI_MAJOR_CLASH",),
                    rule_id=rule.rule_id,
                    reason_es=f"{entry.inn_es} mantiene choque DDI mayor de clase con {partner} ({rule.rule_id}).",
                    source_citation_es=rule.source,
                    equivalence_tau=tau_val,
                )
            if src:
                causal = get_causal_ddi_class_for_drug_against_partner(src, partner)
                if causal is not None and cand in causal[1]:
                    return AdmissibilityVerdict(
                        False,
                        ("G2_SAME_CAUSAL_DDI_CLASS",),
                        rule_id=causal[0],
                        reason_es=f"{entry.inn_es} pertenece a la misma clase causal de interacción que {src}.",
                        source_citation_es="Matriz de Clausura DDI por Clases · FDA SPL",
                        equivalence_tau=tau_val,
                    )

    # G3: 4-Axis patient state, ALL 10 Allergies, renal metabolites, slow titration, duplications, geriatric ACB
    blocked_state = (
        blocked_by_state_precomputed
        if blocked_by_state_precomputed is not None
        else compute_blocked_by_state(profile, source_inn=src)
    )
    if cand in blocked_state:
        return AdmissibilityVerdict(
            False,
            ("G3_PATIENT_STATE_4AXIS",),
            rule_id="G3:4axis_state",
            reason_es=f"{entry.inn_es} está contraindicado o desaconsejado en el estado clínico actual del paciente.",
            source_citation_es="Seguridad 4-Ejes · FDA SPL · EMA EPAR",
            equivalence_tau=tau_val,
        )

    alg_blk, alg_msg = is_allergy_blocked_for_inn(cand, profile)
    if alg_blk:
        return AdmissibilityVerdict(
            False,
            ("G3_ALLERGY_CROSS_REACTIVITY",),
            rule_id="G3:allergy_h1",
            reason_es=alg_msg or f"Riesgo de alergia o reactividad cruzada con {entry.inn_es}.",
            source_citation_es="Perfil de Alergias Declaradas · FDA SPL",
            equivalence_tau=tau_val,
        )

    # G3b (v2.46.0 P0): Hard Pediatric / Pregnancy / Lactation / Dysphagia-SNG contraindication gate!
    # Prevents lethal pediatric drugs (e.g. benzonatate <10y, levodropropizine <2y, xylometazoline <6y),
    # teratogens (e.g. thiocolchicoside, denosumab) or caustic/no-crush drugs in dysphagia/SNG from EVER passing G3!
    from app.data.cyp_phenoconversion import LACTATION_ALERTS_ES, PREGNANCY_ALERTS_ES
    from app.data.hospital_safety_catalog import DYSPHAGIA_ESOPHAGITIS_CAUSTIC_INNS
    from app.data.organ_severity_taxonomy import (
        classify_lactation_alert_tier,
        classify_pediatric_alert_tier,
        classify_pregnancy_alert_tier,
    )

    if profile.age_band == "0-17":
        ped_tier = classify_pediatric_alert_tier(cand, profile.pediatric_sub_band)
        if ped_tier == "contraindicated_avoid":
            return AdmissibilityVerdict(
                False,
                ("G3_PEDIATRIC_CONTRAINDICATED",),
                rule_id="G3:pediatric_contra",
                reason_es=f"{entry.inn_es} está contraindicado en el grupo etario pediátrico del paciente.",
                source_citation_es="FDA Boxed Warning · EMA SmPC · AAP",
                equivalence_tau=tau_val,
            )
    if profile.pregnant:
        preg_tier = classify_pregnancy_alert_tier(cand, in_pregnancy_alerts_dict=(cand in PREGNANCY_ALERTS_ES))
        if preg_tier == "contraindicated_avoid":
            return AdmissibilityVerdict(
                False,
                ("G3_PREGNANCY_CONTRAINDICATED",),
                rule_id="G3:pregnancy_contra",
                reason_es=f"{entry.inn_es} está contraindicado durante el embarazo por riesgo fetal/teratogenicidad.",
                source_citation_es="FDA SPL · EMA EPAR · ACOG",
                equivalence_tau=tau_val,
            )
        if cand in ("hydrochlorothiazide", "chlorthalidone", "indapamide") and cand not in active_inns:
            return AdmissibilityVerdict(
                False,
                ("G3_PREGNANCY_THIAZIDE_AVOID",),
                rule_id="G3:pregnancy_thiazide",
                reason_es=f"{entry.inn_es} (diurético tiazídico) se evita como sustituto antihipertensivo en gestación por depleción de volumen plasmático; priorizar labetalol, nifedipino o metildopa.",
                source_citation_es="ACOG Gestational HTN · ESC Pregnancy 2024",
                equivalence_tau=tau_val,
            )
    if profile.lactating:
        lact_tier = classify_lactation_alert_tier(cand, in_lactation_alerts_dict=(cand in LACTATION_ALERTS_ES))
        if lact_tier == "contraindicated_avoid":
            return AdmissibilityVerdict(
                False,
                ("G3_LACTATION_CONTRAINDICATED",),
                rule_id="G3:lactation_contra",
                reason_es=f"{entry.inn_es} está contraindicado durante la lactancia materna.",
                source_citation_es="FDA SPL · EMA EPAR · LactMed",
                equivalence_tau=tau_val,
            )

    nutr_flags = set(profile.nutritional_flags or [])
    if ("enteral_tube_sng_peg" in nutr_flags or "dysphagia_aspiration" in nutr_flags) and cand in DYSPHAGIA_ESOPHAGITIS_CAUSTIC_INNS:
        return AdmissibilityVerdict(
            False,
            ("G3_DYSPHAGIA_SNG_CAUSTIC",),
            rule_id="G3:dysphagia_sng_caustic",
            reason_es=f"{entry.inn_es} presenta riesgo cáustico/aspiración o prohibición estricta de trituración en disfagia o sonda enteral.",
            source_citation_es="ISMP Do Not Crush · FDA SPL",
            equivalence_tau=tau_val,
        )
    has_severe_renal = profile.renal_status == "severe_ckd" or profile.renal_context in (
        "aki_unstable",
        "hemodialysis",
        "peritoneal_dialysis",
        "crrt",
    )
    has_any_ckd = profile.has_known_ckd or profile.renal_context != "none"
    if t_cand.active_renal_metabolite_risk == "avoid_ckd3_plus" and has_any_ckd:
        return AdmissibilityVerdict(
            False,
            ("G3_RENAL_METABOLITE_CKD3",),
            rule_id="G3:renal_metabolite",
            reason_es=f"{entry.inn_es} acumula metabolitos renales activos en ERC.",
            source_citation_es="KDIGO 2024 · FDA SPL",
            equivalence_tau=tau_val,
        )
    if t_cand.active_renal_metabolite_risk == "avoid_ckd4_hd" and has_severe_renal:
        return AdmissibilityVerdict(
            False,
            ("G3_RENAL_METABOLITE_CKD4_HD",),
            rule_id="G3:renal_metabolite_severe",
            reason_es=f"{entry.inn_es} acumula metabolitos tóxicos en ERC grave/LRA/diálisis.",
            source_citation_es="KDIGO 2024 · FDA SPL",
            equivalence_tau=tau_val,
        )
    if t_cand.onset_titration_profile == "slow_titration_weeks" and (
        profile.is_hospital_setting
        or "enteral_tube_sng_peg" in nutr_flags
        or (t_src is not None and t_src.onset_titration_profile == "immediate_loadable")
    ):
        return AdmissibilityVerdict(
            False,
            ("G3_SLOW_TITRATION_MISMATCH",),
            rule_id="G3:slow_titration",
            reason_es=f"{entry.inn_es} requiere titulación lenta de semanas y no es apto como relevo agudo.",
            source_citation_es="FDA SPL · AEMPS CIMA",
            equivalence_tau=tau_val,
        )
    if occupied_dup_ids and cand_dup_ids and (cand_dup_ids & occupied_dup_ids):
        return AdmissibilityVerdict(
            False,
            ("G3_THERAPEUTIC_DUPLICATION",),
            rule_id="G3:duplication_h4",
            reason_es=f"{entry.inn_es} introduciría duplicidad terapéutica con otro fármaco activo.",
            source_citation_es="Conciliación Terapéutica · OMS ATC",
            equivalence_tau=tau_val,
        )
    is_older_frail = profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult
    acb_tot = base_acb_sum if base_acb_sum is not None else sum(ACB_SCORE_BY_INN.get(i, 0) for i in active_inns)
    if is_older_frail and acb_tot >= 3 and (ACB_SCORE_BY_INN.get(cand, 0) > ACB_SCORE_BY_INN.get(src, 0)):
        return AdmissibilityVerdict(
            False,
            ("G3_GERIATRIC_ACB_WORSENING",),
            rule_id="G3:acb_geriatric",
            reason_es=f"{entry.inn_es} incrementa la carga anticolinérgica (ACB) en adulto mayor.",
            source_citation_es="Seguridad Geriátrica · EMA EPAR",
            equivalence_tau=tau_val,
        )
    if (
        is_older_frail
        and cand in GERIATRIC_ALERTS_ES
        and t_cand.substitute_policy == "caution_only"
        and cand in _GERIATRIC_AVOID_AUTO_INNS
    ):
        return AdmissibilityVerdict(
            False,
            ("G3_GERIATRIC_HIGH_RISK",),
            rule_id="G3:geriatric_caution",
            reason_es=f"{entry.inn_es} presenta alto riesgo de eventos adversos en adulto mayor.",
            source_citation_es="Seguridad Geriátrica · FDA SPL",
            equivalence_tau=tau_val,
        )

    # G4: Excluded INNs, Route x Care-Setting compatibility, and optional strict local availability
    if cand in excluded_inns:
        return AdmissibilityVerdict(
            False,
            ("G4_EXCLUDED_LOCAL_FORMULARY",),
            rule_id="G4:excluded_inn",
            reason_es=f"{entry.inn_es} está excluido o no disponible en el petitorio local.",
            source_citation_es="Petitorio Local / Exclusión del Clínico",
            equivalence_tau=tau_val,
        )
    if profile.care_setting == "outpatient":
        c_route = classify_route_delivery_class(cand)
        route_ok, route_reason = is_route_compatible_with_setting(
            c_route, profile.care_setting, profile.nutritional_flags
        )
        if not route_ok:
            return AdmissibilityVerdict(
                False,
                ("G4_ROUTE_SETTING_INCOMPATIBLE",),
                rule_id="G4:outpatient_route",
                reason_es=route_reason or f"{entry.inn_es} requiere vía parenteral hospitalaria incompatible con alta ambulatoria.",
                source_citation_es="Compatibilidad Vía × Entorno Asistencial",
                equivalence_tau=tau_val,
            )
        # v2.56.0 (DL4 fix): Do not auto-replace a chronic outpatient oral anticoagulant with SC LMWH/fondaparinux
        # unless pregnancy, lactation, active cancer/oncology VTE, or NPO explicitly requires parenteral anticoagulation!
        if (
            src in ("apixaban", "rivaroxaban", "dabigatran", "edoxaban", "warfarin", "acenocoumarol")
            and cand in ("enoxaparin", "dalteparin", "tinzaparin", "nadroparin", "fondaparinux")
            and not (
                profile.pregnant
                or profile.lactating
                or bool(set(active_condition_ids) & {"obstetric_vte_pregnancy", "oncology_fluoropyrimidine", "vte_cancer_associated"})
                or "npo_fasting" in nutr_flags
            )
        ):
            return AdmissibilityVerdict(
                False,
                ("G4_PARENTERAL_OAC_OUTPATIENT_UNNECESSARY",),
                rule_id="G4:outpatient_parenteral_oac",
                reason_es=f"{entry.inn_es} (vía subcutánea) se reserva para embarazo, oncología/TEV activo, NPO o puente hospitalario, no como relevo ambulatorio crónico de anticoagulación oral.",
                source_citation_es="ESC FA 2024 · ASH VTE Guidelines",
                equivalence_tau=tau_val,
            )
    if require_local_available:
        avail = resolve_multilevel_availability(
            cand,
            profile.country_iso2,
            profile.care_setting,
            excluded_inns=set(excluded_inns),
            preferred_local_inns=set(preferred_local_inns),
            stocked_inns=set(stocked_inns) if stocked_inns else None,
            strict_arsenal_whitelist=strict_arsenal_whitelist,
            institution_label_es=institution_label_es,
            cima_shortage_inns=set(cima_shortage_inns),
            nutritional_flags=profile.nutritional_flags,
        )
        if avail.score <= 0.15 or not avail.setting_compatible or avail.level in ("not_available", "supply_shortage_active"):
            return AdmissibilityVerdict(
                False,
                ("G4_UNAVAILABLE_OR_SHORTAGE",),
                rule_id="G4:local_availability",
                reason_es=f"{entry.inn_es} no está disponible localmente o presenta desabastecimiento activo ({avail.badge_es}).",
                source_citation_es="Matriz de Disponibilidad 34 Países / CIMA",
                equivalence_tau=tau_val,
            )

    return AdmissibilityVerdict(True, (), equivalence_tau=tau_val)


def verify_post_simulation_admissibility(
    *,
    counts_before: SimulatedAlertCounts,
    counts_after: SimulatedAlertCounts,
    organ_shift_status: str = "none",
    cand_has_blocking_severe_edge: bool = False,
    require_strict_risk_drop: bool = False,
    forbid_major_hosp_increase: bool = False,
) -> tuple[bool, tuple[str, ...]]:
    """Single Coupled Post-Simulation Gate (G5) shared across PGx switch, Rescue, Portfolio & Level-2."""
    vetos: list[str] = []
    if counts_after.allergies > counts_before.allergies:
        vetos.append("G5_NEW_ALLERGY")
    if counts_after.organ_contra > counts_before.organ_contra:
        vetos.append("G5_NEW_ORGAN_CONTRA")
    if counts_after.duplications > counts_before.duplications:
        vetos.append("G5_NEW_DUPLICATION")
    if counts_after.pgx_actionable > counts_before.pgx_actionable:
        vetos.append("G5_NEW_PGX_CLASH")
    if counts_after.hospital_4axis_critical > counts_before.hospital_4axis_critical:
        vetos.append("G5_NEW_HOSP_CRITICAL")
    if forbid_major_hosp_increase and counts_after.hospital_4axis_major > counts_before.hospital_4axis_major:
        vetos.append("G5_NEW_HOSP_MAJOR")
    if cand_has_blocking_severe_edge:
        vetos.append("G5_BLOCKING_SEVERE_EDGE")
    if organ_shift_status == "avoid_vulnerable_organ":
        vetos.append("G5_VULNERABLE_ORGAN_SHIFT")
    if require_strict_risk_drop and counts_after.total_risk_score >= counts_before.total_risk_score:
        vetos.append("G5_NO_RISK_REDUCTION")
    return (len(vetos) == 0), tuple(vetos)
