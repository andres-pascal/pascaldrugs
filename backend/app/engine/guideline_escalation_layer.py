"""Capa de Escalada por Guías MBE / Pascal Clínico (Ola 1 · v2.56.0 · Clean-Room · No-SaMD · 0 % PHI).

Unifica en un único orquestador determinista (<15 ms) las 3 fuentes de escalada terapéutica 2.ª/3.ª línea
cuando las alternativas intra-clase se agotan o el clínico consulta guías MBE / Pascal Clínico:
  1. `pascal_clinico_bridge`: líneas externas recibidas vía `external_condition_lines` (Pascal Clínico v2.3
     o cajón interactivo `MbeEscalationDrawer`), normalizadas contra `DRUG_BY_INN_EN` sin huérfanos.
  2. `internal_mbe_guideline`: escalada 2.ª/3.ª línea desde las 32 guías MBE internas priorizando
     `second_line` y `third_line_special` sobre `first_line` (evitando la inanición por 1.ª línea)
     y enlazando tanto `DRUG_GUIDELINE_ROLES_MULTI` como `CLINICAL_CONDITION_SPECS.guideline_ids`.
  3. `curated_domain_ladder`: escaleras curadas por dominio (OMS Dolor, ESC-ESH HTA, ESC IC-FEr,
     KDIGO DM2, EULAR Gota, NeuPSIG, etc.).

GOBERNANZA:
- 100 % Clean-Room (Gate 1), 100 % No-SaMD (Gate 2), 0 % PHI (Gate 6), Anti-FAERS AST Lock (Gate 33).
- TODA opción promovida al Grafo pasa obligatoriamente por la Puerta Única de Admisibilidad (G1–G5)
  y simulación acoplada completa contra todo el esquema activo del paciente.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.data.condition_catalog import CLINICAL_CONDITION_SPECS
from app.data.drugs_es import DRUG_BY_INN_EN, find_local_drug
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES_MULTI, GUIDELINE_ENRICHMENT
from app.data.guidelines_catalog import GUIDELINE_BY_ID
from app.data.mechanistic_tensor import infer_mechanistic_tensor
from app.schemas import (
    ClinicalConditionCode,
    ExternalConditionAlternativeLineInput,
    MbeEscalationItemStatus,
    MbeEscalationLayerSummary,
    MbeEscalationSourceKind,
    MbeEscalationSummaryItem,
)

# Multi-disease / cross-cutting safety guidelines excluded ONLY for ungrounded generic lookup;
# condition-matched guidelines (e.g. gout, CKD, HIV/TB) ARE scanned when their clinical condition is active!
_ALWAYS_CROSS_CUTTING_GIDS: frozenset[str] = frozenset(
    {
        "pgx_cpic_fda_aemps",
        "pediatrics_acute_stewardship_who_aap",
    }
)


@dataclass(frozen=True)
class NormalizedExternalEscalationLine:
    """Canonicalized, zero-orphan view of an ExternalConditionAlternativeLineInput."""

    line_id: str
    line_tier: str
    line_label_es: str
    required_inns_en: tuple[str, ...]
    replaces_inns_en: tuple[str, ...]
    guideline_citation_es: str
    evidence_grade_es: str
    is_enabler_addon: bool
    monitoring_thresholds_es: tuple[str, ...]


def _canonicalize_inn(raw: str) -> str | None:
    clean = (raw or "").strip().lower()
    if not clean:
        return None
    if clean in DRUG_BY_INN_EN:
        return clean
    hit, _ = find_local_drug(raw)
    return hit.inn_en if hit is not None else None


def normalize_external_condition_lines(
    external_lines: list[ExternalConditionAlternativeLineInput] | None,
    active_inns: set[str] | frozenset[str],
    conflict_inns: set[str] | frozenset[str] | None = None,
) -> list[NormalizedExternalEscalationLine]:
    """Canonicalize Pascal Clínico v2.3 / MBE Drawer lines into zero-orphan escalation records."""
    if not external_lines:
        return []
    out: list[NormalizedExternalEscalationLine] = []
    conf = set(conflict_inns or active_inns)
    for ext in external_lines[:12]:
        req = tuple(
            dict.fromkeys(
                c for r in (ext.required_inns_en or []) if (c := _canonicalize_inn(r)) is not None
            )
        )
        if not req:
            continue
        rep = tuple(
            dict.fromkeys(
                c for r in (ext.replaces_inns_en or []) if (c := _canonicalize_inn(r)) is not None
            )
        )
        if not rep:
            inferred = sorted((set(active_inns) & conf) - set(req)) or sorted(set(active_inns) & conf)
            rep = tuple(inferred)
        if not rep:
            continue
        out.append(
            NormalizedExternalEscalationLine(
                line_id=ext.line_id[:64],
                line_tier=ext.line_tier,
                line_label_es=ext.line_label_es,
                required_inns_en=req,
                replaces_inns_en=rep,
                guideline_citation_es=ext.guideline_citation_es,
                evidence_grade_es=ext.evidence_grade_es,
                is_enabler_addon=bool(ext.is_enabler_addon),
                monitoring_thresholds_es=tuple(ext.monitoring_thresholds_es[:4]),
            )
        )
    return out


def get_external_candidates_for_source(
    norm_lines: list[NormalizedExternalEscalationLine],
    source_inn_en: str,
    active_inns: set[str] | frozenset[str],
) -> list[tuple[str, NormalizedExternalEscalationLine]]:
    """Return `(candidate_inn_en, line_meta)` pairs targeting `source_inn_en` directly."""
    src = (source_inn_en or "").strip().lower()
    if not src or not norm_lines:
        return []
    out: list[tuple[str, NormalizedExternalEscalationLine]] = []
    seen: set[str] = set()
    for ln in norm_lines:
        if src not in ln.replaces_inns_en:
            continue
        for req_inn in ln.required_inns_en:
            if req_inn == src or req_inn in active_inns or req_inn in seen:
                continue
            seen.add(req_inn)
            out.append((req_inn, ln))
    return out


def lookup_mbe_escalation_candidates_v2(
    *,
    source_inn_en: str,
    active_disease_codes: list[str],
    disease_to_gids: dict[str, tuple[str, ...]],
    active_condition_ids: list[ClinicalConditionCode] | None = None,
    max_candidates: int = 8,
) -> list[tuple[str, str, str, str]]:
    """2nd/3rd-line-FIRST MBE guideline escalation across the 32 curated guidelines (strict OR-family guard).

    Fixes the 4 starvation bugs of legacy generic lookup:
    1. Scans `second_line` and `third_line_special` BEFORE `first_line` so failed 1L siblings never starve 2L/3L.
    2. Scans BOTH `DRUG_GUIDELINE_ROLES_MULTI[src]` AND condition-linked guidelines (`CLINICAL_CONDITION_SPECS`).
    3. Allows disease-specific guidelines (`ambulatory_thyroid_gout_geriatrics`, `ckd_kdigo_2024`,
       `hiv_tb_who_consolidated`) when matched by drug role or active condition while still strictly
       enforcing `is_valid_or_substitute(src, cand, active_condition_ids)` (zero AND-pillar leaks!).
    4. Returns `(candidate_inn_en, guideline_id, line_code, citation_context_es)`.
    """
    from app.engine.admissibility_gate import is_valid_or_substitute

    src_low = (source_inn_en or "").strip().lower()
    if not src_low or src_low not in DRUG_BY_INN_EN:
        return []

    gids_to_scan: list[str] = []
    # 1. Drug's own curated guideline roles first
    for role in DRUG_GUIDELINE_ROLES_MULTI.get(src_low, ()):
        gid = getattr(role, "guideline_id", "")
        if gid and gid not in _ALWAYS_CROSS_CUTTING_GIDS and gid not in gids_to_scan:
            gids_to_scan.append(gid)
    # 2. Condition-linked guidelines (40 ClinicalConditionSpec)
    conds = list(active_condition_ids or [])
    for cid in conds:
        spec = CLINICAL_CONDITION_SPECS.get(cid)
        if not spec:
            continue
        for gid in spec.guideline_ids:
            if gid and gid not in _ALWAYS_CROSS_CUTTING_GIDS and gid not in gids_to_scan:
                gids_to_scan.append(gid)
    # 3. Active disease-code guidelines (bounded so unrelated comorbidities don't drown primary drug)
    for dc in active_disease_codes[:4]:
        for gid in disease_to_gids.get(dc, ()):
            if gid and gid not in _ALWAYS_CROSS_CUTTING_GIDS and gid not in gids_to_scan:
                gids_to_scan.append(gid)

    out: list[tuple[str, str, str, str]] = []
    seen: set[str] = {src_low}
    # 2L & 3L FIRST so already-failed 1L drugs never exhaust `max_candidates`!
    preferred_order = ("second_line", "third_line_special", "rescue_symptomatic", "first_line")
    for gid in gids_to_scan[:6]:
        enr = GUIDELINE_ENRICHMENT.get(gid)
        if not enr:
            continue
        g_obj = GUIDELINE_BY_ID.get(gid)
        g_short = f"{g_obj.organization} ({g_obj.evidence_year})" if g_obj else gid
        for target_lc in preferred_order:
            for tl in enr.treatment_lines:
                if tl.line_code != target_lc:
                    continue
                for member in tl.member_inns:
                    m_low = member.strip().lower()
                    if m_low in seen or m_low not in DRUG_BY_INN_EN:
                        continue
                    seen.add(m_low)
                    ok_or, _tau_or, _ = is_valid_or_substitute(src_low, m_low, conds)
                    if not ok_or:
                        continue
                    t_cand = infer_mechanistic_tensor(m_low)
                    if t_cand.substitute_policy == "never_suggest_auto":
                        continue
                    out.append((m_low, gid, target_lc, f"{tl.line_label_es} — {g_short}"))
                    if len(out) >= max_candidates:
                        return out
    return out


def _display_es(inn: str) -> str:
    entry = DRUG_BY_INN_EN.get(inn)
    return entry.inn_es.split(" (")[0].strip() if entry else inn.title()


def build_mbe_escalation_layer_summary(
    *,
    norm_external_lines: list[NormalizedExternalEscalationLine],
    promoted_external_line_ids: set[str],
    portfolio_external_line_ids: set[str],
    internal_escalations: list[tuple[str, str, str, str, str, MbeEscalationSourceKind]],
    matched_guideline_ids: list[str],
    has_dead_end_or_passive: bool,
) -> MbeEscalationLayerSummary:
    """Assemble transparent, 0 % PHI, No-SaMD summary of the MBE / Pascal Clínico Escalation Layer."""
    items: list[MbeEscalationSummaryItem] = []
    seen_keys: set[tuple[str, tuple[str, ...]]] = set()

    for ln in norm_external_lines:
        status: MbeEscalationItemStatus
        note_es: str
        if ln.line_id in promoted_external_line_ids:
            status = "promoted_to_graph"
            note_es = "Validada por simulación acoplada y puertas G1–G5; disponible directamente en el Grafo."
        elif ln.line_id in portfolio_external_line_ids:
            status = "available_in_portfolio"
            note_es = "Validada como línea atómica multi-fármaco en el Portafolio Pareto 5D."
        else:
            status = "vetoed_by_safety_gate"
            note_es = "Descartada por seguridad clínica (puertas G1–G5, contraindicación dura o sin reducción de riesgo)."
        key = (ln.line_id, ln.required_inns_en)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        items.append(
            MbeEscalationSummaryItem(
                escalation_id=f"esc_ext:{ln.line_id}",
                source_kind="pascal_clinico_bridge",
                status=status,
                line_tier=ln.line_tier,
                title_es=ln.line_label_es,
                from_inns_en=list(ln.replaces_inns_en),
                from_display_es=[_display_es(i) for i in ln.replaces_inns_en],
                to_inns_en=list(ln.required_inns_en),
                to_display_es=[_display_es(i) for i in ln.required_inns_en],
                guideline_citation_es=ln.guideline_citation_es,
                evidence_grade_es=ln.evidence_grade_es,
                safety_note_es=note_es,
            )
        )

    for src_inn, cand_inn, line_tier, title_es, citation_es, skind in internal_escalations:
        key = (f"{src_inn}->{cand_inn}", (cand_inn,))
        if key in seen_keys:
            continue
        seen_keys.add(key)
        items.append(
            MbeEscalationSummaryItem(
                escalation_id=f"esc_mbe:{src_inn}_to_{cand_inn}",
                source_kind=skind,
                status="promoted_to_graph",
                line_tier=line_tier,
                title_es=title_es,
                from_inns_en=[src_inn],
                from_display_es=[_display_es(src_inn)],
                to_inns_en=[cand_inn],
                to_display_es=[_display_es(cand_inn)],
                guideline_citation_es=citation_es,
                evidence_grade_es="Guía MBE 2.ª/3.ª línea verificada",
                safety_note_es="Simulada en vivo contra todo el esquema y aprobada por puertas G1–G5.",
            )
        )

    ext_promoted_cnt = sum(1 for i in items if i.source_kind == "pascal_clinico_bridge" and i.status == "promoted_to_graph")
    int_promoted_cnt = sum(1 for i in items if i.source_kind != "pascal_clinico_bridge" and i.status == "promoted_to_graph")
    activated = bool(items or has_dead_end_or_passive)

    if ext_promoted_cnt > 0:
        headline = (
            f"Capa de Escalada MBE / Pascal Clínico activa: {ext_promoted_cnt} línea(s) de Pascal Clínico "
            f"y {int_promoted_cnt} escalada(s) de guías MBE integradas directamente en el Grafo tras verificación G1–G5."
        )
    elif int_promoted_cnt > 0:
        headline = (
            f"Capa de Escalada MBE activa: {int_promoted_cnt} alternativa(s) de 2.ª/3.ª línea de guías clínicas "
            "simuladas e integradas en el Grafo."
        )
    elif has_dead_end_or_passive:
        headline = (
            "Conflicto complejo o callejón terapéutico detectado: puedes explorar las 32 guías MBE o convocar "
            "líneas 2.ª/3.ª desde Pascal Clínico para simular nuevas salidas en vivo."
        )
    else:
        headline = "Capa de Escalada MBE / Pascal Clínico lista para explorar líneas 2.ª/3.ª bajo demanda."

    return MbeEscalationLayerSummary(
        activated=activated,
        external_bridge_lines_received=len(norm_external_lines),
        external_bridge_lines_promoted_to_graph=ext_promoted_cnt,
        internal_mbe_escalations_promoted=int_promoted_cnt,
        matched_guideline_ids=list(dict.fromkeys(matched_guideline_ids))[:8],
        available_escalation_items=items[:16],
        headline_es=headline,
    )
