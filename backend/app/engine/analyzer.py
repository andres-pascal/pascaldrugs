"""Main 3-layer transversal analysis orchestrator building the unified Patient · Caregiver · Professional report."""

import asyncio
import re
import unicodedata

from app.clients.http_cache import FetchStatus
from app.clients.openfda import fetch_faers_pair_signal
from app.config import settings
from app.data.conditions_es import EMERGENCY_NUMBERS_BY_COUNTRY
from app.data.countries import BIOGEOGRAPHICAL_GROUP_LABELS_ES, get_country, get_ribef_subregion_note
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, PREGNANCY_ALERTS_ES
from app.data.drugs_es import DRUG_BY_INN_EN, DRUG_CATALOG, find_local_drug
from app.i18n.drug_names import get_drug_display_name
from app.data.national_portals import get_national_portals
from app.data.pgx_confirmation_matrix import (
    build_pgx_confidence_profile,
    get_gene_confirmation_spec,
)
from app.engine.data_confidence_engine import (
    build_data_confidence_assessment,
    classify_drug_data_coverage,
)
from app.db import async_cube_get_all_batch, async_record_unresolved_terms
from app.engine.burden_and_allergies import (
    ACB_SCORE_BY_INN,
    compute_anticholinergic_burden,
    compute_driving_safety_summary,
    evaluate_allergies_and_excipients,
)
from app.engine.ddi_engine import analyze_concomitant_interactions, get_enzyme_roles_for_drug
from app.engine.duplication_resolver import enrich_duplicate_alerts_head_to_head
from app.engine.family_comparator import build_family_comparisons
from app.engine.pharmacological_graph import build_regimen_graph_insights
from app.engine.friendly_guide import build_patient_friendly_guide
from app.engine.hospital_safety_engine import evaluate_hospital_safety
from app.engine.lab_guideline_engine import (
    build_drug_guideline_matches,
    match_guidelines_for_regimen,
    match_labs_for_regimen,
)
from app.i18n.core import normalize_lang
from app.i18n.response_localizer import localize_analyze_response, localize_passive_adr_assessment
from app.engine.normalizer import normalize_drugs
from app.engine.passive_adr_matcher import evaluate_passive_adr_text, evaluate_passive_adr_with_holds
from app.engine.pgx_engine import analyze_drug_pgx
from app.engine.posology_engine import build_posology_references, validate_initial_doses
from app.engine.pv_engine import analyze_drug_pharmacovigilance
from app.engine.regimen_coherence import build_regimen_coherence
from app.engine.schedule_engine import (
    _LACTATION_CONTRA_INNS,
    _PEDIATRIC_U6_OTC_CONTRA_INNS,
    _PREGNANCY_TERATOGEN_INNS,
    build_daily_schedule,
    build_pediatric_liquid_alerts,
)
from app.engine.symptom_matcher import build_symptom_triage, correlate_observed_symptoms
from app.engine.vaccine_engine import build_vaccine_guidance
from app.schemas import (
    ActionabilityTier,
    AllergyAlert,
    AnalyzeRequest,
    AnalyzeResponse,
    AnticholinergicBurdenSummary,
    BeforeFirstDoseSummary,
    ClinicalBrief30s,
    ConsultationQuestion,
    CountryContext,
    DrugVigilanceSummary,
    DuplicateIngredientAlert,
    ExposureAlert,
    FaersPairSignal,
    HospitalSafetyAssessment,
    InteractionFinding,
    MonitoringOrder,
    NormalizedDrug,
    OrderPurpose,
    PassiveAdrAssessment,
    PassiveAdrCheckRequest,
    PatientProfileInput,
    PgxFinding,
    PhenoconversionEvent,
    RegimenCoherenceSummary,
    ResolutionOwner,
    SourceHealthItem,
    SymptomCorrelation,
    TherapeuticOption,
    VigilanceLevel,
)


DISCLAIMER_ES = (
    "Concomitant Pascal es una herramienta de referencia farmacológica e información poblacional basada en fuentes públicas y regulatorias "
    "(CPIC CC0, FDA/OpenFDA, AEMPS CIMA, EMA y RxNorm). No constituye un dispositivo médico (No-SaMD), no realiza diagnósticos ni "
    "reemplaza el criterio clínico individualizado. Nunca suspendas ni modifiques la dosis de un medicamento sin consultarlo con tu médico o farmacéutico."
)


def _level_from_score_and_tier(
    score: int,
    tier: ActionabilityTier,
    is_europe_origin: bool = True,
) -> VigilanceLevel:
    # NEVER promote a drug to 'priority' (RED) solely from accumulated Tier 2 + PGx points when tier != 'avoid_modify'!
    if tier == "avoid_modify":
        return "priority"
    if tier == "adjust_monitor" or score >= 20:
        return "moderate"
    if tier == "pgx_population_context":
        return "moderate" if is_europe_origin else "standard"
    return "standard"


def _worst_tier(tiers: list[ActionabilityTier]) -> ActionabilityTier:
    rank = {"avoid_modify": 0, "adjust_monitor": 1, "pgx_population_context": 2, "reference_only": 3}
    if not tiers:
        return "reference_only"
    return min(tiers, key=lambda t: rank.get(t, 9))


def _dedup(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        k = it.strip().lower()
        if k and k not in seen:
            seen.add(k)
            out.append(it)
    return out


def _aggregate_health(name: str, statuses: list[FetchStatus], use_live: bool) -> SourceHealthItem:
    if not statuses:
        return SourceHealthItem(
            source=name,
            status="offline" if not use_live else "curated_only",
            detail_es=(
                f"Cubo Curado local v{settings.cube_version} (sin bloqueos externos)"
                if not use_live
                else "No fue necesario consultar en vivo"
            ),
        )
    if any(s in ("rate_limited", "timeout", "error") for s in statuses):
        if any(s in ("live", "cache") for s in statuses):
            return SourceHealthItem(
                source=name,
                status="degraded",
                detail_es="Respuesta parcial (algunas consultas sufrieron límite de tasa o timeout; se aplicó respaldo del Cubo Curado)",
            )
        return SourceHealthItem(
            source=name,
            status="degraded",
            detail_es="Temporalmente no disponible (límite de tasa o error de red; se muestran datos del Cubo Curado)",
        )
    if any(s == "live" for s in statuses):
        return SourceHealthItem(source=name, status="live", detail_es="Datos en vivo actualizados")
    if any(s == "cache" for s in statuses):
        return SourceHealthItem(source=name, status="cached", detail_es="Datos servidos desde el Cubo/caché local")
    if not use_live:
        return SourceHealthItem(
            source=name,
            status="offline",
            detail_es=f"Cubo Curado local v{settings.cube_version} (actualización periódica sin bloqueos externos)",
        )
    return SourceHealthItem(source=name, status="curated_only", detail_es="Sin registros adicionales en vivo")


def _norm_switch_token(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower().strip())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


_SWITCH_TOKEN_TO_DRUG: dict[str, tuple[str, str]] = {}
for _entry in sorted(DRUG_CATALOG, key=lambda e: -len(e.inn_es)):
    _disp_es = _entry.inn_es.split(" (")[0].strip()
    _primary_es = _disp_es.split("/")[0].strip()
    for _raw_tok in (_disp_es, _primary_es, _entry.inn_en):
        _tok = _norm_switch_token(_raw_tok)
        if len(_tok) < 5 or _tok in _SWITCH_TOKEN_TO_DRUG:
            continue
        _SWITCH_TOKEN_TO_DRUG[_tok] = (_entry.inn_en, _disp_es)

# Single compiled alternation regex (longest-first) — ~100x faster cold import than compiling 988 separate patterns!
_SWITCH_DRUG_RE: re.Pattern[str] = re.compile(
    r"\b(?:" + "|".join(re.escape(tok) for tok in sorted(_SWITCH_TOKEN_TO_DRUG, key=len, reverse=True)) + r")\b"
)
_SWITCH_NEGATED_RE = re.compile(
    r"\(\s*sin\s+[^)]+\)|\b(?:sin|evitar|suspender|retirar|no\s+usar|en\s+lugar\s+de|reemplazando\s+a)\s+[a-z0-9/\-]{3,}(?:\s+[a-z0-9/\-]{3,})?"
)


def _infer_replacement_drug_for_option(
    opt: TherapeuticOption,
    excluded_inns: set[str],
    lang: str = "es",
) -> tuple[str | None, str | None]:
    if opt.action_type != "switch_drug":
        return None, None
    if opt.replacement_drug_inn_en:
        entry = DRUG_BY_INN_EN.get(opt.replacement_drug_inn_en.lower())
        disp = opt.replacement_drug_es or (entry.inn_es.split(" (")[0].strip() if entry else opt.replacement_drug_inn_en)
        return opt.replacement_drug_inn_en.lower(), get_drug_display_name(opt.replacement_drug_inn_en.lower(), disp, lang)

    excl = set(excluded_inns)
    for part in re.split(r"[/+(),]+", opt.target_drug_es or ""):
        clean_p = part.strip()
        if len(clean_p) >= 3:
            hit, _ = find_local_drug(clean_p)
            if hit is not None:
                excl.add(hit.inn_en)

    norm_lbl = _norm_switch_token(opt.label_es or "")
    cleaned_lbl = _SWITCH_NEGATED_RE.sub(" ", norm_lbl)

    for m in _SWITCH_DRUG_RE.finditer(cleaned_lbl):
        hit_pair = _SWITCH_TOKEN_TO_DRUG.get(m.group(0))
        if hit_pair and hit_pair[0] not in excl:
            return hit_pair[0], get_drug_display_name(hit_pair[0], hit_pair[1], lang)
    return None, None


def _enrich_switch_replacements(
    interactions: list[InteractionFinding],
    drug_summaries: list[DrugVigilanceSummary],
    lang: str = "es",
) -> None:
    """Populate canonical replacement_drug_inn_en/es on every switch_drug TherapeuticOption (0% PHI)."""
    for inter in interactions:
        pair_excl = {inter.drug_a_en.lower(), inter.drug_b_en.lower()}
        pair_excl.update(d.lower() for d in (inter.involved_drugs_en or []))
        for opt in inter.structured_alternatives:
            rep_en, rep_es = _infer_replacement_drug_for_option(opt, pair_excl, lang=lang)
            if rep_en:
                opt.replacement_drug_inn_en = rep_en
                opt.replacement_drug_es = rep_es

    for ds in drug_summaries:
        d_excl = {ds.drug.inn_en.lower()}
        for pgx in ds.pgx_findings:
            for opt in pgx.structured_alternatives:
                rep_en, rep_es = _infer_replacement_drug_for_option(opt, d_excl, lang=lang)
                if rep_en:
                    opt.replacement_drug_inn_en = rep_en
                    opt.replacement_drug_es = rep_es


def _build_before_first_dose(
    drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    duplicate_alerts: list[DuplicateIngredientAlert],
    exposure_alerts: list[ExposureAlert],
    unresolved_inputs: list[str],
    allergy_alerts: list[AllergyAlert] | None = None,
    anticholinergic_burden: AnticholinergicBurdenSummary | None = None,
    non_rx_high_names: list[str] | None = None,
    profile: PatientProfileInput | None = None,
    pgx_findings: list[PgxFinding] | None = None,
    passive_adr_assessment: PassiveAdrAssessment | None = None,
) -> BeforeFirstDoseSummary:
    def _is_fatal_contra(inter: InteractionFinding) -> bool:
        b = f"{inter.title_es} {inter.patient_title_es} {inter.clinical_detail_es}".lower()
        return any(k in b for k in ("contraindicado", "fatal", "mortal", "letal", "pancitopenia", "vasoespasmo", "boxed"))

    tier1_ddis = [i for i in interactions if i.actionability_tier == "avoid_modify" and not i.spacing_solvable]
    fatal_t1 = [i for i in tier1_ddis if _is_fatal_contra(i)]
    new_vs_chronic_t1 = [i for i in tier1_ddis if i.interaction_context == "new_vs_chronic"]
    spacing_ddis = [i for i in interactions if i.spacing_solvable]
    major_exposures = [e for e in exposure_alerts if e.severity == "major" and not e.spacing_solvable]
    major_allergies = [a for a in (allergy_alerts or []) if a.severity == "major"]
    known_pgx_avoid = [
        p for p in (pgx_findings or [])
        if p.using_known_genotype
        and p.actionability_tier == "avoid_modify"
        and (
            p.evidence_status != "exploratory_raw_unconfirmed"
            or p.clinical_severity == "fatal_toxicity"
        )
    ]
    is_older_or_frail = bool(profile and (profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult))
    high_acb_geriatric = bool(
        is_older_or_frail and anticholinergic_burden and anticholinergic_burden.total_acb_score >= 3
    )
    pediatric_reye = bool(profile and profile.age_band == "0-17" and any(d.inn_en in ("aspirin", "bismuth subsalicylate") for d in drugs))
    pediatric_u6_otc = [
        d for d in drugs
        if profile
        and profile.age_band == "0-17"
        and profile.pediatric_sub_band in ("0-2", "3-5")
        and d.inn_en in _PEDIATRIC_U6_OTC_CONTRA_INNS
    ]
    quick_cg: list[str] = []
    quick_pat: list[str] = []

    # Priority 0: Urgent Passive ADR red flag (e.g. agranulocytosis, preeclampsia, ileus, delirium+HR44)
    if passive_adr_assessment and passive_adr_assessment.triage_level == "urgent_er":
        sym_txt = " + ".join(passive_adr_assessment.detected_symptoms_es[:3]) or "síntoma de alarma"
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es=f"ATENCIÓN URGENTE HOY: {passive_adr_assessment.headline_es}.",
            headline_caregiver_es=f"ATENCIÓN URGENTE HOY ({sym_txt}): llevar hoy a valoración médica / urgencias con todas las cajas; NO dar nuevas dosis de medicamentos sospechosos ni de venta libre (sin receta).",
            clashing_pairs_es=_dedup(
                [f"Síntoma urgente: {s}" for s in passive_adr_assessment.detected_symptoms_es[:2]]
                + [f"{i.drug_a_es} + {i.drug_b_es}" for i in (fatal_t1 or tier1_ddis)[:2]]
            ),
            patient_quick_questions_es=["Por los síntomas de hoy, ¿qué exámenes de urgencia corresponden y qué medicamento debo pausar mientras tanto?"],
            pharmacist_quick_questions_es=["Acudimos hoy a urgencias por los síntomas descritos: ¿cuáles medicamentos crónicos esenciales debemos mantener sin cortar y cuáles pausar?"],
        )

    if major_allergies:
        al_names = [f"Alergia: {a.drug_inn_es} ({a.label_es})" for a in major_allergies]
        d0 = major_allergies[0].drug_inn_es
        quick_cg.append(f"Hay alergia reportada que coincide con {d0}: ¿qué alternativa segura debemos dar hoy?")
        quick_pat.append(f"Tengo alergia relacionada con {d0}: ¿qué medicamento seguro puedo tomar en su lugar?")
        if profile and profile.age_band == "0-17":
            quick_cg.append("Si cambiamos el antibiótico por alergia o falta de stock, ¿cuál es la concentración exacta del nuevo jarabe (mg/5 mL) y dosis en mL según su peso?")
            quick_pat.append("Para el reemplazo seguro por alergia, ¿qué concentración exacta (mg/5 mL) y dosis en mL corresponde por peso?")
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es=f"NO tomes {d0} sin confirmar hoy: coincide con una alergia que declaraste.",
            headline_caregiver_es=f"NO dar {d0} hoy: coincide con una alergia declarada ({major_allergies[0].label_es}). Confirmar reemplazo con el médico.",
            clashing_pairs_es=_dedup(al_names + [f"{i.drug_a_es} + {i.drug_b_es}" for i in tier1_ddis[:2]]),
            patient_quick_questions_es=_dedup(quick_pat)[:3],
            pharmacist_quick_questions_es=_dedup(quick_cg)[:3],
        )

    if known_pgx_avoid:
        pgx0 = known_pgx_avoid[0]
        pgx_drug_obj = next((d for d in drugs if d.inn_en == pgx0.drug_inn_en), None)
        is_chronic_critical = bool(
            pgx_drug_obj and pgx_drug_obj.is_chronic and pgx_drug_obj.discontinuation_class == "never_stop_abruptly"
        )
        is_cyp3a5_tacro = pgx0.gene.upper() == "CYP3A5" and pgx0.drug_inn_en == "tacrolimus"
        is_exp_pgx0 = pgx0.evidence_status == "exploratory_raw_unconfirmed"
        pgx_pairs = [
            (
                f"Señal ADN crudo SIN CONFIRMAR {p.gene} ({p.known_phenotype or 'riesgo'}): {p.drug_inn_es}"
                if p.evidence_status == "exploratory_raw_unconfirmed"
                else f"Genotipo {p.gene} ({p.known_phenotype or 'riesgo'}): {p.drug_inn_es}"
            )
            for p in known_pgx_avoid
        ]
        if is_exp_pgx0:
            quick_cg.append(f"El archivo de ADN crudo señala posible riesgo en {pgx0.gene} con {pgx0.drug_inn_es}: ¿corresponde solicitar examen PGx clínico confirmatorio antes de iniciar?")
            quick_pat.append(f"Mi archivo de ADN crudo muestra una posible variante sin confirmar en {pgx0.gene} para {pgx0.drug_inn_es}: ¿debemos confirmar con un examen clínico antes de iniciar?")
            h_pat = (
                f"Tu archivo de ADN crudo muestra una posible señal sin confirmar en {pgx0.gene} para {pgx0.drug_inn_es}: NO lo suspendas ni cambies sin confirmarlo con tu médico mediante examen clínico."
                if is_chronic_critical
                else f"Antes de iniciar {pgx0.drug_inn_es}, confirma hoy con tu médico: tu archivo de ADN crudo señala una posible variante sin confirmar en {pgx0.gene} (requiere examen PGx clínico confirmatorio)."
            )
            h_cg = (
                f"Consultar hoy con el médico (sin suspender {pgx0.drug_inn_es}): señal sin confirmar en archivo de ADN crudo ({pgx0.gene}); valorar examen clínico confirmatorio."
                if is_chronic_critical
                else f"Confirmar hoy con el médico antes de iniciar {pgx0.drug_inn_es}: señal sin confirmar en archivo de ADN crudo ({pgx0.gene}) que requiere examen clínico."
            )
        elif is_cyp3a5_tacro:
            quick_cg.append("Con resultado genético CYP3A5 expresor en Tacrolimus: ¿corresponde ajustar la dosis inicial guiada por niveles valle (C0)?")
            quick_pat.append("Mi resultado genético (CYP3A5) indica metabolización rápida de Tacrolimus: ¿debemos ajustar dosis según niveles C0 (sin suspenderlo)?")
            h_pat = "Confirma con tu equipo de trasplante el ajuste de dosis de Tacrolimus guiado por niveles valle (C0) según tu resultado genético CYP3A5; NUNCA lo suspendas por tu cuenta."
            h_cg = "Consultar con la unidad de trasplante ajuste de dosis de Tacrolimus guiado por niveles C0 (resultado genético CYP3A5 expresor); NUNCA suspender Tacrolimus."
        else:
            quick_cg.append(f"Existe resultado genético {pgx0.gene} que afecta a {pgx0.drug_inn_es}: ¿qué alternativa segura indicará el médico?")
            quick_pat.append(f"Mi resultado genético ({pgx0.gene}) advierte ajustar o cambiar {pgx0.drug_inn_es}: ¿qué opción segura debo usar?")
            h_pat = (
                f"Confirma hoy con tu médico una alternativa o ajuste para {pgx0.drug_inn_es} (resultado genético {pgx0.gene}); NO lo suspendas por tu cuenta."
                if is_chronic_critical
                else f"NO inicies {pgx0.drug_inn_es} sin confirmar hoy: tu resultado genético ({pgx0.gene}) recomienda evitarlo o ajustarlo."
            )
            h_cg = (
                f"Consultar hoy con el médico (sin suspender bruscamente {pgx0.drug_inn_es}): resultado genético conocido ({pgx0.gene}) de alto impacto."
                if is_chronic_critical
                else f"NO iniciar {pgx0.drug_inn_es} hoy sin confirmar con el médico: resultado genético conocido ({pgx0.gene}) de alto riesgo."
            )
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es=h_pat,
            headline_caregiver_es=h_cg,
            clashing_pairs_es=_dedup(pgx_pairs + [f"{i.drug_a_es} + {i.drug_b_es}" for i in tier1_ddis[:2]]),
            patient_quick_questions_es=_dedup(quick_pat)[:3],
            pharmacist_quick_questions_es=_dedup(quick_cg)[:3],
        )

    if pediatric_u6_otc:
        u6_names = ", ".join(d.inn_es for d in pediatric_u6_otc[:3])
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es=f"ALERTA PEDIÁTRICA (<6 años): NO administrar {u6_names} (antigripales/antihistamínicos contraindicados en niños pequeños).",
            headline_caregiver_es=f"NO dar {u6_names} a menores de 6 años (riesgo de sedación grave, agitación o arritmia). Usar lavado nasal salino y confirmar paracetamol monodroga por peso (mg/kg).",
            clashing_pairs_es=[f"Pediatría <6 años — contraindicado: {d.inn_es}" for d in pediatric_u6_otc[:3]],
            patient_quick_questions_es=["Para la congestión/fiebre de mi hijo/a menor de 6 años, ¿cuál es la dosis exacta en mL de paracetamol monodroga según su peso?"],
            pharmacist_quick_questions_es=["¿Cómo retiramos el antigripal compuesto y calculamos la dosis segura en mL de paracetamol monodroga por peso?"],
        )

    if pediatric_reye:
        has_steroid_ped = any(d.inn_en in ("prednisone", "prednisolone", "betamethasone", "dexamethasone") for d in drugs)
        alt_ped_txt = "paracetamol en mg/kg" if has_steroid_ped else "paracetamol o ibuprofeno en mg/kg"
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es="Alerta pediátrica: evita Aspirina/salicilatos en menores de 18 años con fiebre (síndrome de Reye).",
            headline_caregiver_es=f"NO dar Aspirina/salicilatos a menores de 18 años con fiebre (riesgo de síndrome de Reye). Confirmar dosis en mL de {alt_ped_txt} con pediatría.",
            clashing_pairs_es=["Aspirina en menor de 18 años (riesgo de síndrome de Reye)"],
            patient_quick_questions_es=[f"¿Cuál es la dosis exacta en mL según peso ({alt_ped_txt}) para mi hijo/a?"],
            pharmacist_quick_questions_es=[f"¿Cuál es la dosis exacta en mL según el peso del niño ({alt_ped_txt}) sin usar aspirina?"],
        )

    preg_terat_drugs = (
        [d for d in drugs if d.inn_en in _PREGNANCY_TERATOGEN_INNS]
        if (profile and profile.pregnant)
        else []
    )
    if preg_terat_drugs:
        t_names = ", ".join(d.inn_es for d in preg_terat_drugs[:3])
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es=f"ALERTA EMBARAZO: {t_names} está(n) contraindicado(s) en el embarazo. Contacta HOY a tu obstetra para reemplazo seguro.",
            headline_caregiver_es=f"ALERTA EMBARAZO: confirmar HOY con obstetricia el reemplazo seguro de {t_names} (contraindicado en gestación).",
            clashing_pairs_es=[f"Embarazo — contraindicado: {d.inn_es}" for d in preg_terat_drugs[:3]],
            patient_quick_questions_es=[f"Estoy embarazada y figura {t_names}: ¿con qué alternativa segura debemos reemplazarlo hoy?"],
            pharmacist_quick_questions_es=[f"En embarazo, ¿cómo coordinamos hoy con el obstetra el reemplazo de {t_names}?"],
        )

    lact_contra_drugs = (
        [d for d in drugs if d.inn_en in _LACTATION_CONTRA_INNS]
        if (profile and profile.lactating)
        else []
    )
    if lact_contra_drugs:
        l_names = ", ".join(d.inn_es for d in lact_contra_drugs[:3])
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es=f"ALERTA LACTANCIA MATERNA: evita {l_names} durante la lactancia. Consulta hoy una alternativa compatible.",
            headline_caregiver_es=f"ALERTA LACTANCIA: no administrar {l_names} a madre lactante; confirmar hoy alternativa compatible (p. ej. paracetamol/ibuprofeno o medidas físicas).",
            clashing_pairs_es=[f"Lactancia — contraindicado: {d.inn_es}" for d in lact_contra_drugs[:3]],
            patient_quick_questions_es=[f"Estoy amamantando y figura {l_names}: ¿qué opción compatible con la lactancia puedo usar?"],
            pharmacist_quick_questions_es=[f"Para madre lactante, ¿con qué alternativa compatible reemplazamos {l_names} hoy?"],
        )

    major_dups = [d for d in duplicate_alerts if d.severity == "major"]
    unres_pair_entries = (
        [f"Sin identificar (revisar en farmacia): {', '.join(unresolved_inputs[:3])}"]
        if unresolved_inputs
        else []
    )
    unres_headline_tail = (
        f" Además, no pude identificar {', '.join(unresolved_inputs[:2])}: revísalo también en farmacia."
        if unresolved_inputs
        else ""
    )
    if major_dups:
        dup_names = [f"{' + '.join(d.source_inputs)} ({d.inn_es})" for d in major_dups]
        quick_cg.append(
            f"¿Cuál de estas dos cajas debemos dejar en el pastillero ({dup_names[0]}) para no duplicar la dosis?"
        )
        quick_pat.append(
            f"Tengo dos productos con {major_dups[0].inn_es} ({' y '.join(major_dups[0].source_inputs[:2])}): ¿cuál es el único que debo tomar?"
        )
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es=(
                f"Revisa tus cajas antes de la próxima toma: detecté {major_dups[0].inn_es} repetido en dos productos.{unres_headline_tail}"
            ),
            headline_caregiver_es=(
                f"Detener y revisar las cajas hoy: se detectó duplicidad oculta ({dup_names[0]}). "
                f"Confirma en la farmacia o con el médico cuál mantener antes de dar la próxima toma.{unres_headline_tail}"
            ),
            clashing_pairs_es=_dedup(dup_names + [f"{i.drug_a_es} + {i.drug_b_es}" for i in tier1_ddis[:3]] + unres_pair_entries),
            patient_quick_questions_es=_dedup(quick_pat)[:3],
            pharmacist_quick_questions_es=_dedup(quick_cg)[:3],
        )

    if tier1_ddis:
        # Prioritize contraindicated/fatal DDIs FIRST, then new_vs_chronic, then remaining Tier 1 (fixes NF3 & M2!)
        focus_list: list[InteractionFinding] = []
        seen_ids: set[str] = set()
        for bucket in (fatal_t1, new_vs_chronic_t1, tier1_ddis):
            for item in bucket:
                if item.finding_id not in seen_ids:
                    seen_ids.add(item.finding_id)
                    focus_list.append(item)
        pairs = _dedup([f"{i.drug_a_es} + {i.drug_b_es}" for i in focus_list[:4]] + unres_pair_entries)
        has_chronic_any = any(d.is_chronic for d in drugs)
        for i in focus_list[:2]:
            quick_cg.append(
                f"Antes de dar {i.drug_a_es} junto con {i.drug_b_es}: ¿debemos pausar alguno temporalmente, ajustar dosis o pedir otra opción al médico?"
            )
            quick_pat.append(
                f"Antes de tomar {i.drug_a_es} con {i.drug_b_es}: ¿conviene pausar alguno temporalmente, ajustar dosis o elegir otra opción?"
            )
        if spacing_ddis:
            quick_cg.append(
                f"¿Cómo ordenamos las horas de {spacing_ddis[0].drug_a_es} y {spacing_ddis[0].drug_b_es} en el pastillero?"
            )
            quick_pat.append(
                f"¿Cómo debo separar las horas de {spacing_ddis[0].drug_a_es} y {spacing_ddis[0].drug_b_es}?"
            )
        if new_vs_chronic_t1 and has_chronic_any:
            headline_cg = (
                f"Consultar antes de dar la primera dosis nueva: cruce prioritario con medicación habitual ({', '.join(pairs[:2])}). "
                f"No suspendas los medicamentos crónicos críticos sin indicación.{unres_headline_tail}"
            )
            headline_pat = (
                f"Consulta antes de tomar la primera dosis nueva: cruce prioritario con tu medicación diaria ({', '.join(pairs[:2])}). "
                f"No suspendas tus medicamentos crónicos clave por tu cuenta.{unres_headline_tail}"
            )
        else:
            headline_cg = (
                f"Confirmar con el médico o farmacéutico antes de la próxima toma: se detectaron cruces prioritarios ({', '.join(pairs[:2])}).{unres_headline_tail}"
            )
            headline_pat = (
                f"Confirma con tu médico o farmacéutico antes de la próxima toma: se detectaron cruces prioritarios ({', '.join(pairs[:2])}).{unres_headline_tail}"
            )
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es=headline_pat,
            headline_caregiver_es=headline_cg,
            clashing_pairs_es=pairs,
            patient_quick_questions_es=_dedup(quick_pat)[:3],
            pharmacist_quick_questions_es=_dedup(quick_cg)[:3],
        )

    if high_acb_geriatric or major_exposures or non_rx_high_names:
        pairs_extra: list[str] = []
        if high_acb_geriatric and anticholinergic_burden:
            pairs_extra.append(f"Riesgo alto de somnolencia, mareo o caídas (carga sedante acumulada {anticholinergic_burden.total_acb_score}) en adulto mayor")
            quick_cg.append("¿Qué medicamentos sedantes o comprados sin receta podemos retirar hoy para reducir el riesgo de caídas?")
            quick_pat.append("¿Qué medicamentos sedantes podemos simplificar o retirar para reducir mareos y riesgo de caídas?")
        for ex in major_exposures[:2]:
            pairs_extra.append(f"{ex.exposure_label_es} + {ex.drug_inn_es}")
            quick_cg.append(f"¿Qué precauciones estrictas debemos tomar hoy con {ex.exposure_label_es} y {ex.drug_inn_es}?")
            quick_pat.append(f"¿Hasta cuándo debo evitar por completo {ex.exposure_label_es} mientras tomo {ex.drug_inn_es}?")
        if non_rx_high_names:
            pairs_extra.append(f"Sin receta (alta vigilancia): {', '.join(non_rx_high_names[:3])}")
            quick_cg.append(f"¿Debemos suspender hoy {', '.join(non_rx_high_names[:2])} (indicado sin receta) mientras revisa el médico?")
            quick_pat.append(f"Me sugirieron {', '.join(non_rx_high_names[:2])} sin receta médica: ¿es seguro para mí o debo evitarlo?")
        only_lifestyle_exposure = bool(major_exposures) and not high_acb_geriatric and not non_rx_high_names
        if only_lifestyle_exposure:
            ex0 = major_exposures[0]
            return BeforeFirstDoseSummary(
                verdict="caution_adjust_schedule",
                headline_patient_es=(
                    f"Precaución prioritaria hoy con {ex0.exposure_label_es} + {ex0.drug_inn_es}: "
                    f"evita por completo {ex0.exposure_label_es} sin abandonar tu tratamiento médico.{unres_headline_tail}"
                ),
                headline_caregiver_es=(
                    f"Precaución prioritaria hoy con {ex0.exposure_label_es} + {ex0.drug_inn_es}: "
                    f"mantener CERO {ex0.exposure_label_es} mientras dura el tratamiento (no suspender el antibiótico/fármaco médico).{unres_headline_tail}"
                ),
                clashing_pairs_es=_dedup(pairs_extra + unres_pair_entries)[:4],
                patient_quick_questions_es=_dedup(quick_pat)[:3],
                pharmacist_quick_questions_es=_dedup(quick_cg)[:3],
            )
        return BeforeFirstDoseSummary(
            verdict="hold_and_confirm",
            headline_patient_es=f"Haz una pausa y confirma hoy antes de la próxima dosis: hay un riesgo importante (medicación sin receta, exposición mayor o carga sedante alta).{unres_headline_tail}",
            headline_caregiver_es=(
                f"Consultar hoy antes de dar la próxima dosis: se detectó carga sedante alta en adulto mayor, exposición mayor o medicamento sin receta de alto riesgo.{unres_headline_tail}"
                if high_acb_geriatric
                else f"Consultar hoy antes de dar la próxima dosis: se detectó un medicamento sin receta de alta vigilancia o exposición de riesgo.{unres_headline_tail}"
            ),
            clashing_pairs_es=_dedup(pairs_extra + unres_pair_entries)[:4],
            patient_quick_questions_es=_dedup(quick_pat)[:3],
            pharmacist_quick_questions_es=_dedup(quick_cg)[:3],
        )

    if unresolved_inputs:
        unres_txt = ", ".join(unresolved_inputs)
        return BeforeFirstDoseSummary(
            verdict="incomplete_check",
            headline_patient_es=f"Revisión incompleta: no pude identificar {unres_txt}. No asumas que es seguro; revisa el principio activo en la caja o pregunta en farmacia.",
            headline_caregiver_es=(
                f"Revisión incompleta: no se pudieron identificar {unres_txt}. "
                "Muestra todas las cajas en la farmacia antes de iniciar el tratamiento nuevo."
            ),
            clashing_pairs_es=[],
            patient_quick_questions_es=[f"¿Puedes revisar si {unres_txt} choca con mis otros medicamentos?"],
            pharmacist_quick_questions_es=[
                f"¿Puedes verificar si {unres_txt} se cruza con el resto de los medicamentos?"
            ],
        )

    if spacing_ddis or any(i.actionability_tier == "adjust_monitor" for i in interactions):
        pairs = _dedup([f"{i.drug_a_es} + {i.drug_b_es}" for i in (spacing_ddis + interactions)[:3]])
        if spacing_ddis:
            quick_cg.append(
                f"¿Podemos resolver {spacing_ddis[0].drug_a_es} + {spacing_ddis[0].drug_b_es} solo separando las horas en el pastillero?"
            )
            quick_pat.append(
                f"¿Basta con separar los horarios de {spacing_ddis[0].drug_a_es} y {spacing_ddis[0].drug_b_es} para que se absorban bien?"
            )
        if not quick_cg:
            quick_cg.append("¿Hay algún examen de control o horario especial que convenga agendar esta semana?")
            quick_pat.append("¿Hay algún examen de control o horario especial que convenga tener en cuenta?")
        return BeforeFirstDoseSummary(
            verdict="caution_adjust_schedule",
            headline_patient_es="Se puede tomar con precaución: hay ajustes de horario o vigilancia moderada para confirmar en farmacia o consulta.",
            headline_caregiver_es=(
                "Se puede organizar en casa con precaución: hay ajustes de horario o vigilancia moderada que conviene confirmar en farmacia o control."
            ),
            clashing_pairs_es=pairs,
            patient_quick_questions_es=_dedup(quick_pat)[:3],
            pharmacist_quick_questions_es=_dedup(quick_cg)[:3],
        )

    return BeforeFirstDoseSummary(
        verdict="no_major_new_clash",
        headline_patient_es=f"Sin choques mayores detectados entre los {len(drugs)} medicamentos reconocidos. Sigue los horarios sugeridos abajo.",
        headline_caregiver_es=(
            f"Sin choques mayores detectados entre los {len(drugs)} medicamentos reconocidos. "
            "Sigue los horarios sugeridos abajo y las señales generales de cuidado en casa."
        ),
        clashing_pairs_es=[],
        patient_quick_questions_es=[
            "¿Cuál es la dosis exacta en mL o gotas según el peso actual (kg) y con qué jeringa dosificadora debo medirla?"
            if profile.age_band == "0-17"
            else "¿Hay algún horario especial con comidas o bebidas que deba respetar?"
        ],
        pharmacist_quick_questions_es=[
            "¿Alguna de estas suspensiones o jarabes requiere refrigeración o agitarse antes de cada toma?"
            if profile.age_band == "0-17"
            else "¿Alguna de estas pastillas no se puede partir ni triturar si cuesta tragarla?"
        ],
    )


def _build_monitoring_orders(
    drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    pgx_findings: list[PgxFinding],
    profile: PatientProfileInput,
) -> list[MonitoringOrder]:
    safety_orders: list[MonitoringOrder] = []
    efficacy_orders: list[MonitoringOrder] = []
    seen_tests: set[str] = set()

    def _lab_semantic_key(test: str) -> str:
        low = test.strip().lower()
        if "tacrolimus" in low or "fk506" in low:
            return "tacrolimus_c0"
        if "neutrófilos" in low or "ran" in low:
            return "clozapine_cbc_ran"
        if "got/gpt" in low or "transaminasas" in low or "hepatograma" in low:
            if "hcg" in low or "lípidos" in low or "lipidos" in low:
                return "iso_lft_lipids_hcg"
            if "hemograma" in low:
                return "mtx_cbc_lft"
            return "lft_panel"
        if "inr" in low:
            return "inr"
        if "hemograma" in low:
            return "cbc"
        if "ecg" in low or "qtc" in low:
            return "ecg_qtc"
        if "creatinina" in low or "tfg" in low:
            return "renal_creatinine"
        return low

    def _add(
        test: str,
        timing: str,
        rationale: str,
        linked: list[str],
        purpose: OrderPurpose = "safety",
    ) -> None:
        key = _lab_semantic_key(test)
        if key in seen_tests:
            return
        seen_tests.add(key)
        item = MonitoringOrder(
            test_name_es=test,
            timing_es=timing,
            rationale_es=rationale,
            linked_drugs_es=linked,
            order_purpose=purpose,
        )
        if purpose == "efficacy":
            efficacy_orders.append(item)
        else:
            safety_orders.append(item)

    for inter in interactions:
        for lab in inter.monitoring_labs_es:
            timing = "En 3–5 días tras iniciar" if "inr" in lab.lower() else "Según clínica / control cercano"
            _add(lab, timing, inter.title_es, [inter.drug_a_es, inter.drug_b_es], "safety")

    for pgx in pgx_findings:
        cp = pgx.confidence_profile
        spec_g = get_gene_confirmation_spec(pgx.gene)
        target_name = cp.targeted_test_name_es if cp else spec_g.targeted_test_name_es
        target_tat = cp.typical_tat_es if cp else spec_g.typical_tat_es
        if pgx.evidence_status == "exploratory_raw_unconfirmed" and pgx.recommended_action_code == "exploratory_confirm_in_clinical_lab":
            _add(
                f"Ensayo clínico confirmatorio {pgx.gene}: {target_name}",
                f"Antes de modificar pauta (confirmación de datos crudos · TAT típico: {target_tat})",
                f"Señal exploratoria sin confirmar para {pgx.drug_inn_es} ({pgx.cpic_level}); valorar confirmación dirigida en laboratorio acreditado.",
                [pgx.drug_inn_es],
                "safety",
            )
        elif pgx.actionability_tier == "avoid_modify" and not pgx.using_known_genotype:
            _add(
                f"Estudio pre-inicio {pgx.gene}: {target_name}",
                f"Antes de iniciar terapia (TAT típico: {target_tat})",
                f"Guía {pgx.cpic_level}: prevención de toxicidad severa con {pgx.drug_inn_es}.",
                [pgx.drug_inn_es],
                "safety",
            )
        if pgx.drug_inn_en in ("azathioprine", "mercaptopurine"):
            _add(
                "Hemograma completo seriado",
                "Semanal el primer mes, luego mensual",
                "Vigilancia obligatoria de mielosupresión con tiopurinas.",
                [pgx.drug_inn_es],
                "safety",
            )

    inns = {d.inn_en for d in drugs}
    renal_sensitive = {
        "metformin", "enalapril", "ramipril", "lisinopril", "perindopril",
        "losartan", "valsartan", "olmesartan", "candesartan", "telmisartan", "irbesartan",
        "sacubitril/valsartan", "furosemide", "torasemide", "spironolactone", "eplerenone",
        "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin", "digoxin",
        "colchicine", "allopurinol", "lithium", "methotrexate", "pregabalin", "gabapentin",
        "tacrolimus", "cyclosporine", "nirmatrelvir/ritonavir", "lercanidipine", "famotidine",
        "diclofenac", "ibuprofen", "naproxen", "dexketoprofen", "ketorolac",
    }
    if profile.has_known_ckd and (inns & renal_sensitive):
        _add(
            "Creatinina / TFGe y electrolitos (K+)",
            "Control basal y tras cualquier cambio de dosis",
            "Función renal alterada con fármacos de eliminación o impacto renal.",
            [d.inn_es for d in drugs if d.inn_en in renal_sensitive][:4],
            "safety",
        )

    # Critical drug-specific safety monitoring orders (Transplant, Clozapine, Isotretinoin, MTX, Capecitabine, Teriparatide)
    if "tacrolimus" in inns:
        _add(
            "Nivel valle de Tacrolimus (C0) + Creatinina / K+ / Mg2+",
            "En 48–72 h tras cualquier cambio de medicación, diarrea o ajuste",
            "Inmunosupresor de margen muy estrecho (riesgo de nefro/neurotoxicidad o rechazo agudo).",
            ["Tacrolimus"],
            "safety",
        )
    if "cyclosporine" in inns:
        _add(
            "Niveles séricos de Ciclosporina + Creatinina / PA",
            "Control estrecho tras cualquier cambio farmacológico",
            "Inmunosupresor de margen terapéutico estrecho.",
            ["Ciclosporina"],
            "safety",
        )
    if "clozapine" in inns:
        _add(
            "Hemograma completo con Recuento Absoluto de Neutrófilos (RAN)",
            "Obligatorio según pauta periódica y URGENTE ante fiebre o infección",
            "Prevención obligatoria de agranulocitosis (y troponina/PCR si fiebre + taquicardia al inicio).",
            ["Clozapina"],
            "safety",
        )
    if "isotretinoin" in inns:
        _add(
            "Hepatograma (GOT/GPT), perfil lipídico (triglicéridos)"
            + (" y β-hCG mensual" if profile.sex != "male" and profile.age_band in ("18-39", "40-64", "0-17") else ""),
            "Basal, al mes y periódico durante todo el curso (Plan Prevención Embarazos)",
            "Vigilancia obligatoria de hepatotoxicidad, hipertrigliceridemia y teratogenicidad.",
            ["Isotretinoína"],
            "safety",
        )
    if "methotrexate" in inns:
        _add(
            "Hemograma completo, hepatograma (GOT/GPT) y creatinina",
            "Cada 2–4 semanas al inicio, luego cada 8–12 semanas (y URGENTE si fiebre/llagas)",
            "Vigilancia de mielosupresión, hepatotoxicidad y aclaramiento renal en metotrexato semanal.",
            ["Metotrexato"],
            "safety",
        )
    if "capecitabine" in inns:
        has_vka = bool(inns & {"warfarin", "acenocoumarol"})
        _add(
            "Hemograma completo + función renal/hepática" + (" + INR 2–3×/sem" if has_vka else ""),
            "Antes de cada ciclo oncológico" + (" (e INR seriado estrecho si Warfarina/Sintrom)" if has_vka else " (y URGENTE ante diarrea, fiebre o mucositis)"),
            (
                "Prevención de mielosupresión severa y sangrado mayor por interacción fluoropirimidina-anticoagulante."
                if has_vka
                else "Prevención obligatoria de mielosupresión severa y toxicidad por DPD con capecitabina."
            ),
            ["Capecitabina"] + ([d.inn_es for d in drugs if d.inn_en in ("warfarin", "acenocoumarol")][:1]),
            "safety",
        )
    if bool(inns & {"warfarin", "acenocoumarol"}):
        vka_d = next(d for d in drugs if d.inn_en in ("warfarin", "acenocoumarol"))
        has_vka_booster = bool(inns & {"miconazole", "fluconazole", "clarithromycin", "metronidazole", "ciprofloxacin", "sulfamethoxazole", "amiodarone", "capecitabine"})
        _add(
            "INR (tiempo de protrombina)" + (" URGENTE" if has_vka_booster else ""),
            "HOY o en 48–72 h tras iniciar/retirar antifúngicos o antibióticos" if has_vka_booster else "Control periódico según rango terapéutico",
            (
                "Riesgo elevado de sobreanticoagulación y hemorragia grave por inhibición de CYP2C9/metabolismo de AVK."
                if has_vka_booster
                else "Monitorización esencial de rango terapéutico de anticoagulación oral."
            ),
            [vka_d.inn_es] + ([d.inn_es for d in drugs if d.inn_en in ("miconazole", "fluconazole", "clarithromycin", "metronidazole")][:1]),
            "safety",
        )
    if "digoxin" in inns and bool(inns & {"furosemide", "hydrochlorothiazide", "torasemide", "chlorthalidone", "indapamide", "amiodarone", "verapamil", "clarithromycin"}):
        _add(
            "Potasio (K+), Magnesio (Mg2+), Creatinina y Digoxinemia",
            "Control basal y ante cambios de diurético, diarrea o sospecha de toxicidad",
            "La hipokalemia/hipomagnesemia por diuréticos o inhibidores de P-gp precipitan intoxicación digitálica grave.",
            ["Digoxina"] + [d.inn_es for d in drugs if d.inn_en in ("furosemide", "hydrochlorothiazide", "amiodarone", "verapamil")][:1],
            "safety",
        )
    if "finerenone" in inns:
        _add(
            "Potasio sérico (K+) y Creatinina / TFGe",
            "Basal, a las 4 semanas de iniciar/ajustar y periódicamente (KDIGO)",
            "Vigilancia estándar obligatoria de kalemia y función renal en terapia con finerenona.",
            ["Finerenona"],
            "safety",
        )
    if bool(inns & {"enzalutamide", "apalutamide", "abiraterone"}):
        horm_d = [d.inn_es for d in drugs if d.inn_en in ("enzalutamide", "apalutamide", "abiraterone")]
        is_abi = "abiraterone" in inns
        _add(
            "Hepatograma (GOT/GPT), Potasio (K+), Presión arterial y PSA" if is_abi else "Presión arterial, Función renal/hepática y PSA",
            "Cada 2 semanas los primeros 3 meses, luego mensual" if is_abi else "Basal y periódico en seguimiento oncológico/urológico",
            (
                "Abiraterona exige vigilancia de transaminasas, hipokalemia e hipertensión por exceso mineralocorticoide."
                if is_abi
                else "Seguimiento basal de seguridad oncológica y vigilancia de fármacos afectados por inducción enzimática."
            ),
            horm_d[:2],
            "safety",
        )
    if bool(inns & {"sotalol", "dronedarone", "ranolazine", "nilotinib", "ribociclib", "fingolimod", "siponimod"}):
        card_d = [d.inn_es for d in drugs if d.inn_en in ("sotalol", "dronedarone", "ranolazine", "nilotinib", "ribociclib", "fingolimod", "siponimod")]
        _add(
            "ECG (intervalo QTc y frecuencia/ritmo cardíaco) + Electrolitos (K+, Mg2+) y TFGe",
            "Basal, tras cada cambio de dosis y ante síntomas cardíacos",
            "Fármacos con riesgo mayor de prolongación QTc, bradicardia/bloqueo AV o acumulación renal.",
            card_d[:2],
            "safety",
        )
    if "teriparatide" in inns:
        _add(
            "Calcemia sérica y 25-OH-Vitamina D",
            "Basal y seguimiento durante el ciclo osteoformador (máx. 24 meses)",
            "Descartar hipercalcemia y asegurar repleción de vitamina D durante terapia anabólica ósea.",
            ["Teriparatida"],
            "safety",
        )
    if "clarithromycin" in inns and bool(inns & {"hydrochlorothiazide", "furosemide", "salmeterol", "verapamil", "amiodarone", "flecainide"}):
        _add(
            "ECG (intervalo QTc) y potasio sérico (K+)",
            "Antes o durante la coadministración (especialmente con diuréticos o cardiopatía)",
            "Claritromicina prolonga el intervalo QTc; el riesgo de torsades de pointes aumenta con hipopotasemia o fármacos arritmogénicos.",
            ["Claritromicina"],
            "safety",
        )

    # Safety monitoring for chronic PPI + chronic Metformin (B12 depletion)
    ppi_chronic = [
        d for d in drugs
        if d.inn_en in {"omeprazole", "esomeprazole", "lansoprazole", "pantoprazole", "rabeprazole"}
        and d.is_chronic
    ]
    metformin_chronic = [d for d in drugs if d.inn_en == "metformin" and d.is_chronic]
    if ppi_chronic and metformin_chronic:
        _add(
            "Vitamina B12 sérica",
            "Control anual en uso conjunto prolongado",
            "El uso prolongado combinado de protector gástrico (IBP) y metformina puede bajar la absorción de vitamina B12.",
            [ppi_chronic[0].inn_es, metformin_chronic[0].inn_es],
            "safety",
        )

    # Efficacy / therapeutic goal monitoring orders (knowing whether treatment worked!)
    if any(d.purpose_code == "h_pylori" for d in drugs):
        _add(
            "Test de aliento o antígeno fecal de H. pylori",
            "≥4 semanas tras terminar el esquema (y ≥2 sem sin IBP)",
            "Confirma la erradicación real de la bacteria al completar el ciclo.",
            [d.inn_es for d in drugs if d.purpose_code == "h_pylori"][:3],
            "efficacy",
        )
    if "levothyroxine" in inns:
        _add(
            "TSH (perfil tiroideo)",
            "A las 6–8 semanas tras iniciar o ajustar dosis",
            "Confirma que la hormona tiroidea está en el rango adecuado.",
            ["Levotiroxina"],
            "efficacy",
        )
    if "methimazole" in inns:
        _add(
            "TSH y T4 libre (+ Hemograma URGENTE solo si fiebre/dolor de garganta)",
            "TSH/T4L cada 4–8 semanas durante el curso de 12–18 meses",
            "Evalúa control del hipertiroidismo y descarta agranulocitosis solo ante signos de alarma infecciosa.",
            ["Metimazol (Tiamazol)"],
            "efficacy",
        )
    dm_drugs = [
        d for d in drugs
        if d.inn_en in {"metformin", "glibenclamide", "gliclazide", "glimepiride", "repaglinide", "empagliflozin", "dapagliflozin", "semaglutide", "tirzepatide", "liraglutide"}
    ]
    if dm_drugs:
        _add(
            "Hemoglobina glicosilada (HbA1c)",
            "Cada 3–6 meses según control",
            "Mide el promedio de azúcar en sangre de los últimos 3 meses para evaluar eficacia.",
            [d.inn_es for d in dm_drugs][:3],
            "efficacy",
        )
    if "allopurinol" in inns or "febuxostat" in inns:
        _add(
            "Ácido úrico sérico (meta habitual <6 mg/dL)",
            "A las 4–6 semanas tras iniciar o ajustar dosis",
            "Confirma que el ácido úrico bajó al objetivo para prevenir nuevos brotes de gota.",
            [d.inn_es for d in drugs if d.inn_en in ("allopurinol", "febuxostat")][:2],
            "efficacy",
        )
    statin_drugs = [d for d in drugs if d.inn_en in {"atorvastatin", "simvastatin", "rosuvastatin", "pravastatin"}]
    if statin_drugs:
        _add(
            "Perfil lipídico (colesterol LDL)",
            "A las 6–12 semanas de inicio o cambio de dosis",
            "Confirma si se alcanzó la meta de protección cardiovascular.",
            [d.inn_es for d in statin_drugs][:2],
            "efficacy",
        )

    if profile.is_hospital_setting:
        return safety_orders[:12] + efficacy_orders[:4]
    return safety_orders[:7] + efficacy_orders[:3]


def _build_clinical_brief_30s(
    drugs: list[NormalizedDrug],
    duplicate_alerts: list[DuplicateIngredientAlert],
    interactions: list[InteractionFinding],
    phenoconversions: list[PhenoconversionEvent],
    pgx_findings: list[PgxFinding],
    exposure_alerts: list[ExposureAlert],
    symptom_correlations: list[SymptomCorrelation],
    monitoring_orders: list[MonitoringOrder],
    regimen_coherence: RegimenCoherenceSummary,
    profile: PatientProfileInput,
    country_ctx: CountryContext,
    allergy_alerts: list[AllergyAlert] | None = None,
    anticholinergic_burden: AnticholinergicBurdenSummary | None = None,
    drug_summaries: list[DrugVigilanceSummary] | None = None,
    passive_adr_assessment: PassiveAdrAssessment | None = None,
    hospital_safety: HospitalSafetyAssessment | None = None,
) -> ClinicalBrief30s:
    tier1_ddis = [i for i in interactions if i.actionability_tier == "avoid_modify"]
    tier2_ddis = [i for i in interactions if i.actionability_tier == "adjust_monitor"]
    tier1_pgx = [p for p in pgx_findings if p.actionability_tier == "avoid_modify"]
    tier3_pgx = [p for p in pgx_findings if p.actionability_tier == "pgx_population_context"]
    major_allergies = [a for a in (allergy_alerts or []) if a.severity == "major"]
    active_drugs_list = [d for d in drugs if not d.is_paused_by_md]

    # Collect critical profile-level alerts (Reye, <6 OTC, pregnancy teratogens, organ function) BEFORE freezing EHR/SBAR!
    ped_reye_drugs = [
        d for d in active_drugs_list
        if profile.age_band == "0-17" and d.inn_en in ("aspirin", "bismuth subsalicylate")
    ]
    ped_u6_otc_drugs = [
        d for d in active_drugs_list
        if profile.age_band == "0-17"
        and profile.pediatric_sub_band in ("0-2", "3-5")
        and d.inn_en in _PEDIATRIC_U6_OTC_CONTRA_INNS
    ]
    preg_terat_items: list[tuple[str, str]] = []
    organ_alert_items: list[tuple[str, str]] = []
    for ds in drug_summaries or []:
        if ds.drug.is_paused_by_md or not ds.pharmacovigilance:
            continue
        pv = ds.pharmacovigilance
        if profile.pregnant and pv.pregnancy_alert_es and ds.drug.inn_en in _PREGNANCY_TERATOGEN_INNS:
            preg_terat_items.append((ds.drug.inn_es, pv.pregnancy_alert_es))
        for oa in pv.organ_function_alerts_es:
            organ_alert_items.append((ds.drug.inn_es, oa))

    has_isotretinoin_wocbp = (
        any(d.inn_en == "isotretinoin" for d in active_drugs_list)
        and profile.sex == "female"
        and profile.age_band in ("18-39", "40-64")
        and not profile.pregnant
    )
    is_severe_ckd = profile.renal_status == "severe_ckd"
    urgent_passive_adr = bool(passive_adr_assessment and passive_adr_assessment.triage_level == "urgent_er")

    tier1_count = (
        len(major_allergies)
        + len(ped_reye_drugs)
        + len(ped_u6_otc_drugs)
        + len(preg_terat_items)
        + (1 if has_isotretinoin_wocbp else 0)
        + (len(organ_alert_items) if is_severe_ckd else 0)
        + (1 if urgent_passive_adr else 0)
        + len(duplicate_alerts)
        + len(tier1_ddis)
        + len(tier1_pgx)
        + len([e for e in exposure_alerts if e.severity == "major"])
    )
    tier2_count = (
        len(tier2_ddis)
        + len([e for e in exposure_alerts if e.severity == "moderate"])
        + (len(organ_alert_items) if (not is_severe_ckd and organ_alert_items) else 0)
    )
    tier3_pgx_count = len(tier3_pgx)

    pharm_resolvable = len([i for i in interactions if i.resolution_owner == "pharmacist"]) + len(
        [e for e in exposure_alerts if e.resolution_owner == "pharmacist"]
    )
    prescriber_req = (
        len([i for i in interactions if i.resolution_owner == "prescriber"])
        + len(tier1_pgx)
        + len(major_allergies)
        + len(ped_reye_drugs)
        + len(ped_u6_otc_drugs)
        + len(preg_terat_items)
        + (1 if has_isotretinoin_wocbp else 0)
        + len(organ_alert_items)
    )

    # Profile context tag (age + pediatric sub-band/weight + renal/hepatic + pregnancy)
    profile_tags: list[str] = [f"{profile.age_band} años"]
    if profile.age_band == "0-17":
        ped_parts = []
        if profile.pediatric_sub_band:
            ped_parts.append(f"sub-banda {profile.pediatric_sub_band}a")
        if profile.weight_kg:
            ped_parts.append(f"{profile.weight_kg:g} kg")
        if ped_parts:
            profile_tags.append("Pediatría: " + ", ".join(ped_parts))
    if profile.pregnant:
        profile_tags.append("EMBARAZO")
    if profile.lactating:
        profile_tags.append("Lactancia")
    if profile.renal_status == "moderate_ckd":
        profile_tags.append("ERC moderada (TFG 30–59)")
    elif profile.renal_status == "severe_ckd":
        profile_tags.append("ERC grave (TFG <30)")
    if profile.hepatic_status == "impaired":
        profile_tags.append("Insuficiencia hepática")
    profile_tags.append(country_ctx.country_name_es)
    profile_header = ", ".join(profile_tags)

    med_tokens: list[str] = []
    for d in drugs:
        dose_part = f" {d.raw_dose_text}" if d.raw_dose_text else ""
        if d.is_paused_by_md:
            status_part = " [PAUSADO por médico]"
        elif d.treatment_stage == "prn_otc":
            status_part = " [Puntual]" if d.prescription_source == "prescribed_md" else " [Sin receta/Puntual]"
        elif d.is_chronic:
            status_part = " [Habitual]"
        else:
            status_part = " [Nuevo/Actual]"
        purp_part = f" ({d.purpose_clinical_es})" if d.purpose_clinical_es else ""
        med_tokens.append(f"{d.inn_es}{dose_part}{status_part}{purp_part}")
    reconcil = f"{len(drugs)} principios activos ({profile_header}): " + "; ".join(med_tokens)

    bullets: list[str] = []
    for al in major_allergies:
        bullets.append(f"[ALERGIA CRÍTICA] {al.drug_inn_es}: {al.clinical_detail_es}")
    for d_reye in ped_reye_drugs:
        bullets.append(f"[ALERTA PEDIÁTRICA REYE] {d_reye.inn_es}: CONTRAINDICADO en <18 años con fiebre/cuadro viral (riesgo de síndrome de Reye).")
    for d_u6 in ped_u6_otc_drugs[:2]:
        bullets.append(f"[ALERTA PEDIÁTRICA <6a] {d_u6.inn_es}: evitar/contraindicado en menores de 6 años (sin beneficio clínico y riesgo de toxicidad SNC/cardiovascular).")
    for t_name, t_msg in preg_terat_items[:2]:
        bullets.append(f"[TERATÓGENO EMBARAZO] {t_name}: {t_msg}")
    if urgent_passive_adr and passive_adr_assessment:
        bullets.append(f"[ADR URGENTE HOY] {passive_adr_assessment.headline_es}")
    for dup in duplicate_alerts:
        bullets.append(f"[DUPLICIDAD] {dup.title_es}.")
    for corr in symptom_correlations[:2]:
        bullets.append(f"[SÍNTOMA ACTIVO] {corr.clinical_note_es}")
    for inter in tier1_ddis[:4]:
        ctx_tag = " [Nuevo×Habitual]" if inter.interaction_context == "new_vs_chronic" else ""
        bullets.append(
            f"[T1 {inter.mechanism_type}{ctx_tag}] {inter.drug_a_es} + {inter.drug_b_es}: {inter.title_es}. → {inter.management_es}"
        )
    for pgx in tier1_pgx[:2]:
        bullets.append(
            f"[T1 PGx {pgx.gene}] {pgx.drug_inn_es} ({pgx.cpic_level}): {pgx.clinical_detail_es}"
        )
    for o_name, o_msg in organ_alert_items[:3]:
        tag = "[RENAL/HEPÁTICO CRÍTICO]" if is_severe_ckd else "[AJUSTE RENAL/HEPÁTICO]"
        bullets.append(f"{tag} {o_name}: {o_msg}")
    for ex in exposure_alerts[:2]:
        if ex.severity == "major":
            bullets.append(f"[EXPOSICIÓN MAYOR] {ex.exposure_label_es} + {ex.drug_inn_es}: {ex.clinical_detail_es}")
    if not bullets:
        for inter in tier2_ddis[:3]:
            bullets.append(f"[T2 {inter.mechanism_type}] {inter.drug_a_es} + {inter.drug_b_es}: {inter.title_es}.")
    if not bullets:
        bullets.append("Sin interacciones Tier 1 ni alertas mayores detectadas; mantener vigilancia y adherencia habituales.")

    # PRM Dáder / SEFAC categorization (Necesidad · Efectividad · Seguridad)
    def _is_class_dup(inter: InteractionFinding) -> bool:
        return (
            "duplicidad terapéutica" in " ".join(inter.shared_pathways).lower()
            or "duplicación" in inter.title_es.lower()
            or "duplicidad" in inter.title_es.lower()
        )

    def _is_efficacy_ddi(inter: InteractionFinding) -> bool:
        t = inter.title_es.lower()
        return (
            inter.spacing_solvable
            or "pérdida de eficacia" in t
            or "anticonceptiv" in t
            or "reduce el efecto" in t
            or "menor eficacia" in t
            or "bloquea la activación" in t
            or "reduce absorción" in t
        )

    prm_need: list[str] = []
    for dup in duplicate_alerts:
        prm_need.append(f"Duplicidad de principio activo: {dup.title_es}.")
    for inter in interactions:
        if _is_class_dup(inter):
            prm_need.append(f"Duplicidad terapéutica: {inter.drug_a_es} + {inter.drug_b_es} ({inter.title_es}).")
    for prompt in regimen_coherence.optimization_prompts:
        if prompt.prm_category == "need":
            prm_need.append(f"{prompt.title_es}: {prompt.clinical_rationale_es}")
    non_rx_drugs = [d for d in drugs if d.prescription_source != "prescribed_md" and not d.is_paused_by_md]
    if non_rx_drugs:
        src_desc = ", ".join(
            f"{d.inn_es} ({'farmacia' if d.prescription_source == 'pharmacy_suggested' else 'automedicación/tercero'})"
            for d in non_rx_drugs
        )
        prm_need.append(f"Medicación reportada sin prescripción médica: {src_desc} — verificar indicación diagnóstica y seguridad.")

    prm_eff: list[str] = []
    for ph in phenoconversions:
        if ph.clinical_effect in ("efficacy_loss", "loss_of_efficacy", "no_change_genetic_floor"):
            prm_eff.append(
                f"Fenoconversión ({ph.enzyme}): {ph.perpetrator_es} compromete eficacia de {ph.victim_es}."
            )
    for inter in interactions:
        if _is_efficacy_ddi(inter):
            prm_eff.append(f"Riesgo de fallo terapéutico/absorción: {inter.drug_a_es} + {inter.drug_b_es} ({inter.title_es}).")
    for pgx in pgx_findings:
        if pgx.dominant_risk_type == "efficacy_loss" and (pgx.using_known_genotype or pgx.actionable_population_pct >= 20.0):
            if pgx.using_known_genotype and pgx.evidence_status == "exploratory_raw_unconfirmed":
                prm_eff.append(
                    f"PGx exploratorio SIN CONFIRMAR ({pgx.gene} = {pgx.known_phenotype} en {pgx.drug_inn_es}): solicitar confirmación en laboratorio clínico antes de modificar pauta."
                )
            elif pgx.using_known_genotype:
                prm_eff.append(
                    f"PGx eficacia confirmada ({pgx.gene} = {pgx.known_phenotype} en {pgx.drug_inn_es}): requiere ajuste/alternativa según guía CPIC."
                )
            else:
                prm_eff.append(
                    f"Variabilidad PGx de eficacia ({pgx.gene} en {pgx.drug_inn_es}): ~{pgx.actionable_population_pct:.0f}% en {pgx.reference_population_es}."
                )
    for corr in symptom_correlations:
        if corr.symptom_code == "poor_efficacy_general":
            prm_eff.append(corr.clinical_note_es)
    for prompt in regimen_coherence.optimization_prompts:
        if prompt.prm_category == "effectiveness":
            prm_eff.append(f"{prompt.title_es}: {prompt.clinical_rationale_es}")

    # Prioritize critical safety findings BEFORE generic renal / DDInter Tier 2 items so SBAR A never drops fatal DDIs or known PGx!
    prm_safety: list[str] = []
    if urgent_passive_adr and passive_adr_assessment:
        all_adr_syms = " + ".join(passive_adr_assessment.detected_symptoms_es[:3]) or passive_adr_assessment.headline_es
        prm_safety.append(f"ADR URGENTE HOY: {all_adr_syms}.")
    for al in major_allergies:
        prm_safety.append(f"Alergia reportada ({al.label_es}): {al.drug_inn_es} — contraindicación directa.")
    for d_reye in ped_reye_drugs:
        prm_safety.append(f"Alerta pediátrica (Síndrome de Reye): evitar {d_reye.inn_es} en <18 años con fiebre/cuadros virales.")
    for d_u6 in ped_u6_otc_drugs[:2]:
        prm_safety.append(f"Alerta pediátrica (<6 años): evitar {d_u6.inn_es} (antigripal/antihistamínico OTC contraindicado).")
    for t_name, t_msg in preg_terat_items[:2]:
        prm_safety.append(f"Embarazo (Teratógeno): {t_name} — {t_msg}")
    if has_isotretinoin_wocbp:
        prm_safety.append("Isotretinoína (PPP mujer en edad fértil): teratogenicidad máxima; obligatoria anticoncepción eficaz + β-hCG mensual + GOT/GPT y lípidos.")
    known_tier1_pgx = [p for p in tier1_pgx if p.using_known_genotype]
    pop_tier1_pgx = [p for p in tier1_pgx if not p.using_known_genotype]
    for inter in tier1_ddis:
        if not _is_class_dup(inter) and not _is_efficacy_ddi(inter):
            prm_safety.append(f"{inter.drug_a_es} + {inter.drug_b_es} ({inter.mechanism_type}): {inter.title_es}.")
    for pgx in known_tier1_pgx:
        if pgx.evidence_status == "exploratory_raw_unconfirmed":
            prm_safety.append(
                f"PGx exploratorio SIN CONFIRMAR ({pgx.gene}={pgx.known_phenotype}/{pgx.drug_inn_es}): confirmar con ensayo PGx clínico. {pgx.clinical_detail_es}"
            )
        else:
            prm_safety.append(f"PGx genotipo confirmado ({pgx.gene}={pgx.known_phenotype}/{pgx.drug_inn_es}): {pgx.clinical_detail_es}")
    for ex in exposure_alerts:
        if ex.severity == "major":
            prm_safety.append(f"Exposición mayor ({ex.exposure_label_es} + {ex.drug_inn_es}): {ex.title_es}.")
    for o_name, o_msg in organ_alert_items[:3]:
        prm_safety.append(f"Ajuste renal/hepático ({o_name}): {o_msg}")
    for pgx in pop_tier1_pgx:
        prm_safety.append(f"PGx seguridad ({pgx.gene}/{pgx.drug_inn_es}): {pgx.clinical_detail_es}")
    for inter in tier2_ddis:
        if not _is_class_dup(inter) and not _is_efficacy_ddi(inter):
            prm_safety.append(f"{inter.drug_a_es} + {inter.drug_b_es} ({inter.mechanism_type}): {inter.title_es}.")
    for ex in exposure_alerts:
        if ex.severity != "major":
            prm_safety.append(f"Exposición ({ex.exposure_label_es} + {ex.drug_inn_es}): {ex.title_es}.")
    if anticholinergic_burden and anticholinergic_burden.risk_level == "high" and profile.age_band != "0-17":
        prm_safety.append(anticholinergic_burden.clinical_detail_es)
    for prompt in regimen_coherence.optimization_prompts:
        if prompt.prm_category == "safety":
            prm_safety.append(f"{prompt.title_es}: {prompt.clinical_rationale_es}")
    if regimen_coherence.sick_day_rules_es:
        prm_safety.append("Reglas de días enfermos (SADMANS) aplicables ante deshidratación/vómitos/diarrea.")

    prm_need = _dedup(prm_need)[:4]
    prm_eff = _dedup(prm_eff)[:4]
    prm_safety = _dedup(prm_safety)[:6]

    # Plain-text EHR copy note (zero PII — ready for RAYEN / TrakCare / Selene / Diraya / HCE)
    ehr_lines = [
        f"REVISIÓN FARMACOTERAPÉUTICA (Pascal — {profile_header}, Ref. {country_ctx.primary_biogeographical_group_es}):",
        f"- Conciliación ({len(drugs)} PA): " + ", ".join(
            f"{d.inn_es}"
            + (f" {d.raw_dose_text}" if d.raw_dose_text else "")
            + (" [PAUSADO]" if d.is_paused_by_md else (" [crónico]" if d.is_chronic else ""))
            + (
                " [sin receta: farmacia]"
                if d.prescription_source == "pharmacy_suggested"
                else (" [sin receta: tercero/propia]" if d.prescription_source == "self_or_other" else "")
            )
            for d in drugs
        ) + ".",
    ]
    if major_allergies:
        ehr_lines.append(
            "- ALERGIAS CRÍTICAS DETECTADAS: " + "; ".join(f"{a.drug_inn_es} ({a.label_es})" for a in major_allergies)
        )
    if ped_reye_drugs or ped_u6_otc_drugs:
        ped_flags = [f"{d.inn_es} (riesgo Síndrome de Reye en <18a)" for d in ped_reye_drugs] + [
            f"{d.inn_es} (evitar/contraindicado en <6a)" for d in ped_u6_otc_drugs
        ]
        ehr_lines.append("- ALERTAS PEDIÁTRICAS: " + "; ".join(ped_flags))
    if preg_terat_items:
        ehr_lines.append(
            "- EMBARAZO (TERATÓGENOS / RELEVO URGENTE): " + "; ".join(f"{n} ({m})" for n, m in preg_terat_items)
        )
    if has_isotretinoin_wocbp:
        ehr_lines.append(
            "- ISOTRETINOÍNA — PLAN PREVENCIÓN EMBARAZOS (PPP): anticoncepción eficaz estricta + β-hCG mensual + GOT/GPT y perfil lipídico."
        )
    if organ_alert_items:
        ehr_lines.append(
            "- Alertas función renal/hepática: " + "; ".join(f"{n}: {m}" for n, m in organ_alert_items[:5])
        )
    major_exp_ehr = [e for e in exposure_alerts if e.severity == "major"]
    if major_exp_ehr:
        ehr_lines.append(
            "- Exposiciones de alto impacto: " + "; ".join(f"{e.exposure_label_es} + {e.drug_inn_es} ({e.title_es})" for e in major_exp_ehr[:4])
        )
    if anticholinergic_burden and anticholinergic_burden.total_acb_score >= 3 and profile.age_band != "0-17":
        ehr_lines.append(
            f"- Carga anticolinérgica/sedante: ACB = {anticholinergic_burden.total_acb_score} ({anticholinergic_burden.sedative_count} sedantes)."
        )
    if urgent_passive_adr and passive_adr_assessment:
        adr_clusters_txt = " + ".join(passive_adr_assessment.detected_symptoms_es[:4]) or passive_adr_assessment.headline_es
        ehr_lines.append(f"- Síntoma(s) de alarma reportado(s) (ADR urgente HOY): {adr_clusters_txt}")
    if symptom_correlations:
        ehr_lines.append(
            "- Síntomas reportados correlacionados: " + "; ".join(c.clinical_note_es for c in symptom_correlations[:3])
        )
    if duplicate_alerts:
        ehr_lines.append("- Duplicidades detectadas: " + "; ".join(d.title_es for d in duplicate_alerts))
    if prm_need:
        ehr_lines.append("- PRM Necesidad (Dáder): " + "; ".join(prm_need[:3]))
    if prm_eff:
        ehr_lines.append("- PRM Efectividad (Dáder): " + "; ".join(prm_eff[:3]))
    if tier1_ddis:
        t1_shown = tier1_ddis[:12]
        t1_extra = f" (+{len(tier1_ddis) - 12} adicionales en tabla DDI)" if len(tier1_ddis) > 12 else ""
        ehr_lines.append(
            "- DDI Tier 1 (Evitar/Modificar): "
            + "; ".join(f"{i.drug_a_es}+{i.drug_b_es} ({i.mechanism_type}: {i.title_es})" for i in t1_shown)
            + t1_extra
        )
    if hospital_safety and (hospital_safety.critical_count > 0 or hospital_safety.major_count > 0):
        h_shown = [f for f in hospital_safety.findings if f.severity in ("critical", "major")][:8]
        h_extra = f" (+{hospital_safety.critical_count + hospital_safety.major_count - len(h_shown)} adicionales)" if (hospital_safety.critical_count + hospital_safety.major_count) > len(h_shown) else ""
        ehr_lines.append(
            f"- Seguridad 4-Ejes ({hospital_safety.care_setting}): "
            + "; ".join(f"[{f.axis}] {f.title_es}" for f in h_shown)
            + h_extra
        )
    if tier2_ddis:
        ehr_lines.append(
            "- DDI Tier 2 (Ajustar/Vigilar): " + "; ".join(
                f"{i.drug_a_es}+{i.drug_b_es} ({i.title_es})" for i in tier2_ddis[:6]
            )
        )
    pgx_actionable_ehr = sorted(
        [p for p in pgx_findings if p.actionability_tier != "reference_only" and (p.using_known_genotype or p.actionable_population_pct > 0)],
        key=lambda p: (0 if p.using_known_genotype else 1, 0 if p.actionability_tier == "avoid_modify" else 1),
    )
    if pgx_actionable_ehr:
        ehr_lines.append(
            "- Contexto PGx poblacional/genotipo: " + "; ".join(
                (
                    f"{p.drug_inn_es}/{p.gene} ({p.known_phenotype} EXPLORATORIO SIN CONFIRMAR)"
                    if (p.using_known_genotype and p.evidence_status == "exploratory_raw_unconfirmed")
                    else f"{p.drug_inn_es}/{p.gene} ({p.known_phenotype if p.using_known_genotype else f'~{p.actionable_population_pct:.0f}% accionable'})"
                )
                for p in pgx_actionable_ehr[:6]
            )
        )
    if monitoring_orders:
        ehr_lines.append(
            "- Controles/Laboratorios sugeridos: " + "; ".join(
                f"{m.test_name_es} [{'Eficacia' if m.order_purpose == 'efficacy' else 'Seguridad'} — {m.timing_es}]"
                for m in monitoring_orders[:6]
            )
        )
    ehr_lines.append("- Nota: herramienta de apoyo poblacional; conducta sujeta a criterio clínico y consentimiento del paciente.")
    ehr_copy = "\n".join(ehr_lines)

    # Collegial Pharmacist Referral Note (SEFAC / Método Dáder / SBAR) — strictly clinical voice (NEVER 1st-person patient text!)
    sbar_findings = [f"[Seguridad] {x}" for x in prm_safety[:4]] + [
        f"[Efectividad] {x}" for x in prm_eff[:2]
    ] + [f"[Necesidad] {x}" for x in prm_need[:2]]
    sbar_options: list[str] = []
    if urgent_passive_adr and passive_adr_assessment:
        adr_s_txt = ", ".join(passive_adr_assessment.detected_symptoms_es[:3]) or passive_adr_assessment.headline_es
        sbar_options.append(f"DERIVACIÓN URGENTE HOY por {adr_s_txt} (descartar toxicidad aguda / exámenes urgentes)")
    if major_allergies:
        al0 = major_allergies[0]
        is_pen = "penicil" in al0.label_es.lower() or "betalact" in al0.label_es.lower()
        alt_al = "; valorar antibiótico no betalactámico según foco (ej. macrólido/clindamicina)" if is_pen else ""
        sbar_options.append(f"Suspender/reemplazar {al0.drug_inn_es} por alergia reportada ({al0.label_es}){alt_al}")
    if ped_u6_otc_drugs:
        u6_s = ", ".join(d.inn_es for d in ped_u6_otc_drugs[:2])
        sbar_options.append(f"Retirar antigripal/antihistamínico combinado en <6a ({u6_s}); indicar lavado nasal salino y paracetamol monodroga en mg/kg")
    if preg_terat_items:
        sbar_options.append(f"Reemplazo obstétrico urgente de {preg_terat_items[0][0]} (contraindicado en embarazo)")
    if has_isotretinoin_wocbp:
        sbar_options.append("Isotretinoína (PPP): confirmar anticoncepción eficaz + β-hCG mensual + GOT/GPT y lípidos")
    if ped_reye_drugs:
        has_ped_steroid = any(d.inn_en in ("prednisone", "prednisolone", "betamethasone", "dexamethasone") for d in active_drugs_list)
        ped_alt = "paracetamol en mg/kg (evitar ibuprofeno junto a corticoide)" if has_ped_steroid else "paracetamol o ibuprofeno en mg/kg"
        sbar_options.append(f"Retirar {ped_reye_drugs[0].inn_es} en <18a (síndrome de Reye); usar {ped_alt}")
    for pgx in known_tier1_pgx[:4]:
        if pgx.evidence_status == "exploratory_raw_unconfirmed":
            sbar_options.append(
                f"PGx exploratorio SIN CONFIRMAR {pgx.gene}={pgx.known_phenotype} ({pgx.drug_inn_es}): solicitar ensayo PGx clínico confirmatorio antes de modificar tratamiento"
            )
        elif pgx.gene.upper() == "CYP3A5" and pgx.drug_inn_en == "tacrolimus":
            sbar_options.append("Tacrolimus (CYP3A5 expresor): considerar ajuste de dosis inicial 1.5–2× guiado por niveles valle (C0), sin suspender")
        elif pgx.structured_alternatives:
            sbar_options.append(f"PGx {pgx.gene}={pgx.known_phenotype} ({pgx.drug_inn_es}): {pgx.structured_alternatives[0].label_es}")
        else:
            sbar_options.append(f"PGx {pgx.gene}={pgx.known_phenotype} ({pgx.drug_inn_es}): ajustar dosis o sustituir según guía CPIC")
    for inter in tier1_ddis[:4]:
        if inter.structured_alternatives:
            sbar_options.append(f"{inter.drug_a_es}+{inter.drug_b_es}: {inter.structured_alternatives[0].label_es}")
        elif inter.alternative_discussion_es:
            sbar_options.append(f"{inter.drug_a_es}+{inter.drug_b_es}: {inter.alternative_discussion_es}")
    if organ_alert_items and len(sbar_options) < 4:
        renal_names = ", ".join(_dedup([n for n, _ in organ_alert_items])[:3])
        sbar_options.append(f"Confirmar ajuste de dosis por función renal/hepática ({renal_names})")
    if not sbar_options and regimen_coherence.optimization_prompts:
        p0 = regimen_coherence.optimization_prompts[0]
        sbar_options.append(f"{p0.title_es}: {p0.clinical_rationale_es}")
    sbar_lines = [
        "NOTA DE DERIVACIÓN / COMUNICACIÓN FARMACÉUTICA (Formato SBAR · SEFAC/Dáder)",
        f"S (Situación): Paciente ({profile_header}) en tratamiento con " + ", ".join(
            f"{d.inn_es}" + (f" {d.raw_dose_text}" if d.raw_dose_text else "") + (" [PAUSADO]" if d.is_paused_by_md else "")
            for d in drugs
        ) + ".",
        "A (Antecedentes/Hallazgos PRM Dáder): " + (
            "; ".join(sbar_findings) if sbar_findings else "Sin interacciones mayores; solicitud de confirmación de pauta/vigilancia."
        ) + ".",
        "R (Recomendación / Opciones a valorar por prescriptor): " + (
            "; ".join(_dedup(sbar_options)[:6]) if sbar_options else "Valorar confirmación de esquema, dosis y plan de seguimiento clínico."
        ) + ".",
        "Conducta provisional informada: mantener adherencia a terapia crónica esencial hasta resolución médica (salvo alergia confirmada, teratogenicidad o urgencia clínica). A disposición para coordinar dispensación y seguimiento.",
    ]
    sbar_text = "\n".join(sbar_lines)

    return ClinicalBrief30s(
        reconciliation_summary_es=reconcil,
        tier1_count=tier1_count,
        tier2_count=tier2_count,
        tier3_pgx_count=tier3_pgx_count,
        pharmacist_resolvable_count=pharm_resolvable,
        prescriber_required_count=prescriber_req,
        key_bullets_es=_dedup(bullets)[:6],
        prm_need_bullets_es=prm_need,
        prm_effectiveness_bullets_es=prm_eff,
        prm_safety_bullets_es=prm_safety,
        ehr_copy_text_es=ehr_copy,
        pharmacist_referral_sbar_es=sbar_text,
    )


def _build_teach_back_points(
    drugs: list[NormalizedDrug],
    duplicate_alerts: list[DuplicateIngredientAlert],
    interactions: list[InteractionFinding],
    exposure_alerts: list[ExposureAlert],
) -> list[str]:
    points: list[str] = []
    never_stop = [d.inn_es for d in drugs if d.discontinuation_class == "never_stop_abruptly"]
    if duplicate_alerts:
        points.append(
            f"Revisar hoy las cajas repetidas ({' y '.join(duplicate_alerts[0].source_inputs)}): contienen el mismo medicamento ({duplicate_alerts[0].inn_es})."
        )
    tier1 = [i for i in interactions if i.actionability_tier == "avoid_modify" and not i.spacing_solvable]
    if tier1:
        points.append(
            f"Confirmar con el médico o farmacéutico el cruce entre {tier1[0].drug_a_es} y {tier1[0].drug_b_es} (separar las horas no lo evita)."
        )
    if never_stop:
        points.append(
            f"Nunca suspender de golpe por cuenta propia: {', '.join(never_stop[:3])}."
        )
    elif drugs:
        points.append("No cambiar dosis ni cortar el tratamiento sin confirmarlo antes con tu médico o farmacéutico.")

    spacing_items = [i for i in interactions if i.spacing_solvable]
    if spacing_items:
        points.append(
            f"Respetar el horario del pastillero para {spacing_items[0].drug_a_es} y {spacing_items[0].drug_b_es}."
        )
    elif exposure_alerts:
        points.append(
            f"Cuidado con {exposure_alerts[0].exposure_label_es.lower()} mientras tomas {exposure_alerts[0].drug_inn_es}."
        )
    else:
        points.append("Llevar la hoja de 1 página a tu próxima consulta o farmacia para acordar los pasos juntos.")
    return _dedup(points)[:3]


async def run_analysis(request: AnalyzeRequest, *, skip_telemetry: bool = False) -> AnalyzeResponse:
    # Security invariant: client can disable live APIs for tests/offline, but CANNOT bypass server kill-switch!
    use_live = settings.enable_live_apis and (request.use_live_apis is not False)
    profile = request.profile
    country = get_country(profile.country_iso2)

    primary_group = profile.biogeographical_group or country.primary_group
    if primary_group not in BIOGEOGRAPHICAL_GROUP_LABELS_ES:
        primary_group = country.primary_group

    portals = get_national_portals(country.iso2)
    country_ctx = CountryContext(
        iso2=country.iso2,
        country_name_es=country.name_es,
        locale=country.locale,
        region=country.region,
        emergency_number_es=EMERGENCY_NUMBERS_BY_COUNTRY.get(country.iso2, "112 / 911"),
        primary_biogeographical_group=primary_group,
        primary_biogeographical_group_es=BIOGEOGRAPHICAL_GROUP_LABELS_ES.get(primary_group, primary_group),
        secondary_groups=list(country.secondary_groups),
        admixture_note_es=country.admixture_note_es,
        ribef_subregion_note_es=get_ribef_subregion_note(country.iso2),
        adr_portal_name_es=portals.adr_portal_name_es,
        adr_portal_url=portals.adr_portal_url,
        registry_name_es=portals.registry_name_es,
        registry_base_url=portals.registry_base_url,
        formulary_note_es=portals.formulary_note_es,
    )

    # 1. Normalize medications (1->N FDC expansion + doses + purposes + hidden duplication alerts)
    normalized_drugs, unresolved_inputs, combo_expansions, duplicate_alerts, rx_statuses = await normalize_drugs(
        request.medications,
        chronic_queries=request.chronic_medications,
        medication_entries=request.medication_entries,
        country_iso2=country.iso2,
        age_band=profile.age_band,
        use_live=use_live,
    )
    if unresolved_inputs and not skip_telemetry:
        # 0%-PHI anonymous term frequency counter for fortnightly/monthly physician curation (web only; disabled on native app traffic)
        await async_record_unresolved_terms(unresolved_inputs)

    # 2. Layer 2 (Concomitants + Layer 1x2 Phenoconversion + Pathways + Exposures + Allergies + ACB + Family Comparator)
    # Exclude temporarily MD-paused medications from active DDI/exposure firing to prevent false red alerts
    active_drugs = [d for d in normalized_drugs if not d.is_paused_by_md]
    interactions, phenoconversions, pathway_map, exposure_alerts = analyze_concomitant_interactions(
        active_drugs,
        profile,
        biogeog_group=primary_group,
    )

    # Context-aware H. pylori alternatives for Clopidogrel + Omeprazole/Esomeprazole:
    # NEVER suggest Famotidine for H. pylori eradication! Recommend Rabeprazole 20 mg c/12h or Pantoprazole 40 mg c/12h.
    active_inns_early = {d.inn_en for d in active_drugs}
    is_h_pylori_ctx = (
        any(d.purpose_code == "h_pylori" for d in active_drugs)
        or {"clarithromycin", "amoxicillin"}.issubset(active_inns_early)
        or {"bismuth subcitrate", "tetracycline"}.issubset(active_inns_early)
    )
    if is_h_pylori_ctx:
        for inter in interactions:
            pair_set = {inter.drug_a_en, inter.drug_b_en}
            if "clopidogrel" in pair_set and (pair_set & {"omeprazole", "esomeprazole"}):
                inter.management_es = (
                    "En erradicación de H. pylori con Clopidogrel: sustituir Omeprazol/Esomeprazol por Rabeprazol 20 mg c/12h "
                    "o Pantoprazol 40 mg c/12h (NUNCA Famotidina en erradicación de H. pylori). Mantener Clopidogrel sin suspender."
                )
                inter.alternative_discussion_es = (
                    "Sustituir por Rabeprazol 20 mg c/12h o Pantoprazol 40 mg c/12h durante los 10–14 días de erradicación (Guía Maastricht VI / AEG)."
                )
                inter.structured_alternatives = [
                    TherapeuticOption(
                        option_id="alt_hpylori_rabeprazole",
                        action_type="switch_drug",
                        target_drug_es="Omeprazol / Esomeprazol",
                        label_es="Cambiar IBP a Rabeprazol 20 mg c/12h (óptimo en H. pylori + Clopidogrel)",
                        rationale_es="Mínima inhibición de CYP2C19 y potente supresión ácida para erradicación de H. pylori (Maastricht VI); mantiene Clopidogrel sin suspender.",
                        public_formulary_friendly=True,
                    ),
                    TherapeuticOption(
                        option_id="alt_hpylori_pantoprazole",
                        action_type="switch_drug",
                        target_drug_es="Omeprazol / Esomeprazol",
                        label_es="Cambiar IBP a Pantoprazol 40 mg c/12h (alternativa IBP sin choque CYP2C19)",
                        rationale_es="IBP ampliamente disponible en APS/hospital con mínima inhibición de CYP2C19; nunca usar Famotidina para erradicar H. pylori.",
                        public_formulary_friendly=True,
                    ),
                ]

    # Prioritize fatal / contraindicated curated DDIs FIRST so BeforeFirstDose, 30s Brief, SBAR & FriendlyGuide highlight the highest threat!
    def _interaction_priority_key(inter: InteractionFinding) -> tuple[int, int, int, int]:
        tier_rank = {"avoid_modify": 0, "adjust_monitor": 1, "pgx_population_context": 2, "reference_only": 3}
        sev_rank = {"major": 0, "moderate": 1, "minor": 2}
        blob = f"{inter.title_es} {inter.patient_title_es} {inter.clinical_detail_es}".lower()
        is_fatal = 0 if any(k in blob for k in ("contraindicado", "fatal", "mortal", "letal", "pancitopenia", "vasoespasmo", "boxed")) else 1
        is_curated = 0 if "ddinter" not in inter.source.lower() else 1
        return (
            tier_rank.get(inter.actionability_tier, 9),
            is_fatal,
            sev_rank.get(inter.severity, 9),
            is_curated,
        )

    interactions.sort(key=_interaction_priority_key)
    allergy_alerts = evaluate_allergies_and_excipients(active_drugs, profile)
    anticholinergic_burden = compute_anticholinergic_burden(active_drugs, profile)
    family_comparisons = build_family_comparisons(active_drugs, interactions, profile)
    graph_insights = build_regimen_graph_insights(
        active_drugs,
        graph_substitutes_generated=sum(1 for c in family_comparisons if c.is_graph_derived),
    )

    # 3. Layer 1 (PGx) and Layer 3 (Pharmacovigilance) via single SQLite batch fetch (scales cleanly to 40 hospital meds!)
    faers_adult_map, faers_label_map, cima_map, cpic_map = await async_cube_get_all_batch(
        [d.inn_en for d in normalized_drugs],
        include_adult_faers=(profile.age_band != "0-17"),
    )
    pgx_tasks = [
        analyze_drug_pgx(
            d,
            profile,
            country,
            use_live=use_live,
            prefetched_cpic=cpic_map.get(d.inn_en.strip().lower()),
            use_prefetched_cpic=True,
        )
        for d in normalized_drugs
    ]
    pv_tasks = [
        analyze_drug_pharmacovigilance(
            d,
            profile,
            use_live=use_live,
            prefetched_cube=(
                faers_adult_map.get(d.inn_en.strip().lower()),
                faers_label_map.get(d.inn_en.strip().lower()),
                cima_map.get(d.inn_en.strip().lower()),
            ),
        )
        for d in normalized_drugs
    ]

    major_two_drug_pairs = [
        i for i in interactions if i.actionability_tier == "avoid_modify" and len(i.involved_drugs_en) == 2
    ][:2]
    pair_faers_tasks = [
        fetch_faers_pair_signal(
            i.drug_a_en, i.drug_b_en, i.drug_a_es, i.drug_b_es, profile.age_band, use_live=use_live
        )
        for i in major_two_drug_pairs
    ]

    pgx_tuples, pv_tuples, raw_pair_signals = await asyncio.gather(
        asyncio.gather(*pgx_tasks),
        asyncio.gather(*pv_tasks),
        asyncio.gather(*pair_faers_tasks),
    )

    faers_pair_signals = [FaersPairSignal(**p) for p in raw_pair_signals if p]

    cpic_statuses: list[FetchStatus] = []
    faers_statuses: list[FetchStatus] = []
    label_statuses: list[FetchStatus] = []
    all_pgx_findings: list[PgxFinding] = []

    # 4. Score and synthesize per-drug transversal vigilance summaries (eliminating red-alert inflation!)
    drug_summaries: list[DrugVigilanceSummary] = []
    sources_used: set[str] = {
        "Catálogo DCI ES/EN (Pascal)",
        "Frecuencias Biogeográficas Poblacionales (CPIC CC0)",
        "FDA Table of Substrates, Inhibitors & Inducers",
    }
    dup_by_inn: dict[str, DuplicateIngredientAlert] = {}
    for dup in duplicate_alerts:
        dup_by_inn[dup.inn_en] = dup
        for inv_en in dup.involved_inns_en:
            dup_by_inn.setdefault(inv_en, dup)

    # 3b. Couple Layer 2 Phenoconversion -> Layer 1 PgxFinding (effective_phenotype & phenoconverted_by_es!)
    # Prevents contradiction when e.g. CYP2D6 NM + fluoxetine phenoconverts to functional PM on tamoxifen/codeine!
    from app.data.pgx_diplotype_tables import get_pgx_action_guidance as _pgx_guidance_lookup
    from app.engine.ddi_engine import _gene_key_from_enzyme as _ddi_gene_key

    pheno_by_victim_gene: dict[tuple[str, str], PhenoconversionEvent] = {}
    for ev in phenoconversions:
        if ev.clinical_effect == "no_change_genetic_floor":
            continue
        gk = _ddi_gene_key(ev.enzyme)
        key = (ev.victim_en.lower(), gk)
        prev = pheno_by_victim_gene.get(key)
        if prev is None or (ev.severity == "major" and prev.severity != "major"):
            pheno_by_victim_gene[key] = ev

    for drug, (pgx_list, cpic_st), (pv, faers_st, label_st) in zip(normalized_drugs, pgx_tuples, pv_tuples):
        for idx_p, pgx in enumerate(pgx_list):
            ev_match = pheno_by_victim_gene.get((drug.inn_en.lower(), pgx.gene.upper()))
            if not ev_match:
                continue
            eff_code: str | None = None
            if ev_match.mechanism == "strong_inhibition":
                eff_code = "PM"
            elif ev_match.mechanism == "moderate_inhibition":
                eff_code = "PM" if pgx.known_phenotype == "IM" else "IM"
            elif ev_match.mechanism == "strong_induction":
                eff_code = "UM"
            elif ev_match.mechanism == "moderate_induction":
                eff_code = "RM"
            if eff_code:
                perp_note = f"{ev_match.perpetrator_es} ({ev_match.mechanism.replace('_', ' ')})"
                updates: dict = {
                    "effective_phenotype": eff_code,
                    "phenoconverted_by_es": perp_note,
                }
                if pgx.using_known_genotype and pgx.dominant_risk_type == "low" and eff_code in ("PM", "UM"):
                    updates["dominant_risk_type"] = ev_match.clinical_effect if ev_match.clinical_effect in ("efficacy_loss", "increased_exposure") else "both"
                    updates["actionability_tier"] = "adjust_monitor"
                    updates["patient_summary_es"] = (
                        f"{pgx.patient_summary_es} Atención por fenoconversión: aunque tu resultado genético basal "
                        f"en {pgx.gene} es habitual ({pgx.known_phenotype}), {ev_match.perpetrator_es} desplaza "
                        f"temporalmente esta vía a comportamiento funcional {eff_code}."
                    )
                    g_eff = _pgx_guidance_lookup(drug.inn_en, pgx.gene, eff_code)
                    if g_eff:
                        updates["recommended_action_code"] = g_eff.recommended_action_code
                        updates["dose_guidance_summary_es"] = g_eff.dose_guidance_es
                        if g_eff.options and not pgx.structured_alternatives:
                            updates["structured_alternatives"] = [TherapeuticOption(**s) for s in g_eff.options]
                pgx_list[idx_p] = pgx.model_copy(update=updates)

        cpic_statuses.append(cpic_st)
        faers_statuses.append(faers_st)
        label_statuses.append(label_st)
        all_pgx_findings.extend(pgx_list)

        if drug.resolution_source in ("rxnorm_live", "hybrid"):
            sources_used.add("RxNav / RxNorm API (NLM)")
        if pv.data_source in ("openfda_live", "openfda_cached"):
            sources_used.add("OpenFDA FAERS & Drug Labels")
        for pgx in pgx_list:
            if pgx.data_source in ("cpic_live", "hybrid"):
                sources_used.add("CPIC API (api.cpicpgx.org/v1 · CC0)")
            elif "AEMPS" in pgx.cpic_level or "FDA" in pgx.cpic_level:
                sources_used.add("FDA Table of PGx Associations / AEMPS Biomarcadores (MUH 16/2024)")
            else:
                sources_used.add("Guías CPIC (CC0) & Referencias Regulatorias PGx")

        data_coverage = classify_drug_data_coverage(drug)

        score = 0
        tiers_for_drug: list[ActionabilityTier] = []
        reasons_patient: list[str] = []
        reasons_caregiver: list[str] = []
        reasons_clinical: list[str] = []
        red_flags: list[str] = []
        common_effects: list[str] = []
        practical_tips: list[str] = []

        if drug.is_paused_by_md:
            pause_msg = (
                f"{drug.inn_es} está marcado como pausado temporalmente por indicación médica: "
                "no genera alertas activas ni entra al pastillero de hoy. Confirma la fecha exacta de reanudación en tu plan."
            )
            if drug.washout_note_es:
                pause_msg += f" Nota de seguimiento: {drug.washout_note_es}"
            reasons_patient.append(pause_msg)
            reasons_caregiver.append(
                f"Pausado temporalmente por indicación médica (mantener fuera del pastillero activo hoy; confirmar fecha de reanudación)."
            )
            reasons_clinical.append(
                "Fármaco en pausa temporal por indicación médica (excluido del cálculo activo de interacciones y fenoconversión)."
            )
            catalog_entry = DRUG_BY_INN_EN.get(drug.inn_en)
            if catalog_entry:
                practical_tips.extend(catalog_entry.practical_tips_es[:2])
            drug_summaries.append(
                DrugVigilanceSummary(
                    drug=drug,
                    vigilance_level="standard",
                    actionability_tier="reference_only",
                    data_coverage=data_coverage,  # type: ignore[arg-type]
                    score=0,
                    reasons_patient_es=reasons_patient,
                    reasons_caregiver_es=reasons_caregiver,
                    reasons_clinical_es=reasons_clinical,
                    enzyme_roles=get_enzyme_roles_for_drug(drug.inn_en),
                    red_flag_symptoms_es=[],
                    common_effects_es=[],
                    symptoms_to_watch_es=[],
                    practical_tips_es=_dedup(practical_tips)[:3],
                    pgx_findings=pgx_list,
                    pharmacovigilance=pv,
                )
            )
            continue

        # 4a. Hidden duplicate ingredient alert & Allergy alerts
        if drug.inn_en in dup_by_inn:
            dup = dup_by_inn[drug.inn_en]
            score += 65
            tiers_for_drug.append("avoid_modify")
            reasons_patient.append(dup.patient_summary_es)
            reasons_caregiver.append(dup.caregiver_action_es)
            reasons_clinical.append(dup.clinical_detail_es)

        drug_allergies = [a for a in allergy_alerts if a.drug_inn_en == drug.inn_en]
        for al in drug_allergies:
            if al.severity == "major":
                score += 75
                tiers_for_drug.append("avoid_modify")
            else:
                score += 22
                tiers_for_drug.append("adjust_monitor")
            reasons_patient.append(al.patient_summary_es)
            reasons_caregiver.append(al.patient_summary_es)
            reasons_clinical.append(f"[ALERGIA/EXCIPIENTE] {al.clinical_detail_es}")

        # 4b. Interactions involving this drug (supports 3-drug rules like Triple Whammy via involved_drugs_en)
        t1_ddis = [
            i for i in interactions
            if i.actionability_tier == "avoid_modify"
            and (drug.inn_en in i.involved_drugs_en or drug.inn_en in (i.drug_a_en, i.drug_b_en))
        ]
        t2_ddis = [
            i for i in interactions
            if i.actionability_tier == "adjust_monitor"
            and (drug.inn_en in i.involved_drugs_en or drug.inn_en in (i.drug_a_en, i.drug_b_en))
        ]
        t4_ddis = [
            i for i in interactions
            if i.actionability_tier == "reference_only"
            and (drug.inn_en in i.involved_drugs_en or drug.inn_en in (i.drug_a_en, i.drug_b_en))
        ]
        _mech_es = {
            "pharmacokinetic": "farmacocinética",
            "pharmacodynamic": "farmacodinámica",
            "mixed": "mixta PK+PD",
            "PK": "farmacocinética",
            "PD": "farmacodinámica",
            "PK+PD": "mixta PK+PD",
            "absorption": "absorción",
        }
        ddi_partner_set: set[str] = set()
        if t1_ddis:
            score += 55 + min(len(t1_ddis) - 1, 3) * 10
            tiers_for_drug.append("avoid_modify")
            for ddi in t1_ddis:
                ddi_partner_set.update(ddi.involved_drugs_en)
                other = ddi.drug_b_es if ddi.drug_a_en == drug.inn_en else ddi.drug_a_es
                mech_lbl = _mech_es.get(ddi.mechanism_type, ddi.mechanism_type)
                reasons_patient.append(f"Cruce prioritario con {other}: {ddi.patient_title_es or ddi.title_es}.")
                reasons_caregiver.append(ddi.caregiver_summary_es or f"Revisar con el médico antes de juntar con {other}.")
                reasons_clinical.append(f"Interacción Nivel 1 ({mech_lbl}) con {other}: {ddi.clinical_detail_es}")
                red_flags.extend(ddi.red_flag_symptoms_es)
        if t2_ddis:
            score += 22 + min(len(t2_ddis) - 1, 2) * 5
            tiers_for_drug.append("adjust_monitor")
            for ddi in t2_ddis:
                ddi_partner_set.update(ddi.involved_drugs_en)
                other = ddi.drug_b_es if ddi.drug_a_en == drug.inn_en else ddi.drug_a_es
                mech_lbl = _mech_es.get(ddi.mechanism_type, ddi.mechanism_type)
                reasons_patient.append(f"Atención al combinar con {other}: {ddi.patient_title_es or ddi.title_es}.")
                reasons_caregiver.append(ddi.caregiver_summary_es or f"Vigilar combinación con {other}.")
                reasons_clinical.append(f"Interacción Nivel 2 ({mech_lbl}) con {other}: {ddi.clinical_detail_es}")
                red_flags.extend(ddi.red_flag_symptoms_es)
        for ddi in t4_ddis:
            ddi_partner_set.update(ddi.involved_drugs_en)
            if ddi.dose_note_es:
                reasons_patient.append(ddi.dose_note_es)
                reasons_caregiver.append(ddi.dose_note_es)
                reasons_clinical.append(ddi.dose_note_es)

        # 4c. Phenoconversion involvement — avoid double-counting score/text if already counted via DDI
        victim_phenos = [p for p in phenoconversions if p.victim_en == drug.inn_en]
        for ph in victim_phenos:
            if ph.clinical_effect == "no_change_genetic_floor":
                score += 45
                tiers_for_drug.append("avoid_modify")
                reasons_patient.append(ph.patient_summary_es)
                reasons_caregiver.append(ph.caregiver_summary_es)
                reasons_clinical.append(ph.clinical_detail_es)
            elif ph.perpetrator_en not in ddi_partner_set:
                score += 35 if ph.severity == "major" else 18
                tiers_for_drug.append("avoid_modify" if ph.severity == "major" else "adjust_monitor")
                reasons_patient.append(ph.patient_summary_es)
                reasons_caregiver.append(ph.caregiver_summary_es)
                reasons_clinical.append(ph.clinical_detail_es)
            else:
                score += 6
                reasons_clinical.append(ph.clinical_detail_es)

        # 4d. Exposure alerts involving this drug
        drug_exposures = [e for e in exposure_alerts if e.drug_inn_en == drug.inn_en]
        for ex in drug_exposures:
            score += 35 if ex.severity == "major" else 18
            tiers_for_drug.append("avoid_modify" if (ex.severity == "major" and not ex.spacing_solvable) else "adjust_monitor")
            reasons_patient.append(f"{ex.exposure_label_es}: {ex.title_es}.")
            reasons_caregiver.append(ex.caregiver_summary_es or ex.practical_advice_es)
            reasons_clinical.append(f"Exposición ({ex.exposure_label_es}): {ex.clinical_detail_es}")
            practical_tips.append(ex.practical_advice_es)

        # 4e. PGx scoring — ANTI-RED-ALARM-INFLATION (Physician calibration v1.0.0):
        # - Confirmed positive/actionable genotype OR de novo pre-Rx fatal gate -> Tier 1 'avoid_modify' (priority).
        # - Chronic already-tolerated drug without positive genotype -> downgraded to population context (non-priority).
        # - Population-only SLCO1B1 (e.g. Atorvastatin): 'moderate' when consultation originates in Europe (high allele freq),
        #   'standard' outside Europe when there are no DDIs or known genotypes.
        is_europe_origin = country_ctx.region == "EUROPE"
        pop_pgx_score_accum = 0
        for pgx in pgx_list:
            tiers_for_drug.append(pgx.actionability_tier)
            if pgx.using_known_genotype and pgx.dominant_risk_type == "low":
                # Confirmed NEG / NM compatible genotype -> ZERO risk points, never leak population score!
                continue
            if pgx.using_known_genotype and pgx.dominant_risk_type != "low":
                if pgx.evidence_status == "exploratory_raw_unconfirmed":
                    score += 38 if pgx.clinical_severity == "fatal_toxicity" else 20
                else:
                    score += 50 if pgx.clinical_severity == "fatal_toxicity" else 42
                reasons_patient.append(pgx.patient_summary_es)
                reasons_caregiver.append(pgx.caregiver_summary_es)
                reasons_clinical.append(f"{pgx.gene} ({pgx.known_phenotype}, {pgx.cpic_level}): {pgx.clinical_detail_es}")
            elif pgx.actionability_tier == "avoid_modify":
                # Mandatory/strongly recommended de novo pre-Rx fatal test gate (DPYD, TPMT, NUDT15, HLA)
                score += 40 if pgx.actionable_population_pct < 15.0 else 46
                reasons_patient.append(pgx.patient_summary_es)
                reasons_caregiver.append(pgx.caregiver_summary_es)
                reasons_clinical.append(
                    f"PGx pre-prescripción ({pgx.gene}, {pgx.cpic_level}): ~{pgx.actionable_population_pct:.1f}% en {pgx.reference_population_es}. {pgx.clinical_detail_es}"
                )
            elif pgx.actionable_population_pct >= 2.0 or pgx.cpic_level.startswith("A") or "1A" in pgx.cpic_level:
                is_chronic_tolerated_fatal = (
                    (drug.is_chronic or drug.treatment_stage == "chronic_months")
                    and not pgx.using_known_genotype
                    and pgx.clinical_severity == "fatal_toxicity"
                )
                if not is_europe_origin and pgx.gene == "SLCO1B1" and not pgx.using_known_genotype:
                    add_pts = 12
                elif is_chronic_tolerated_fatal:
                    add_pts = 14
                else:
                    add_pts = 28 if pgx.clinical_severity == "fatal_toxicity" else (24 if pgx.actionable_population_pct >= 15.0 else 16)
                room = max(0, 34 - pop_pgx_score_accum)
                actual_add = min(add_pts, room)
                pop_pgx_score_accum += actual_add
                score += actual_add
                reasons_patient.append(pgx.patient_summary_es)
                reasons_caregiver.append(pgx.caregiver_summary_es)
                reasons_clinical.append(
                    f"Contexto PGx poblacional ({pgx.gene}, {pgx.cpic_level}): ~{pgx.actionable_population_pct:.1f}% accionable en {pgx.reference_population_es}."
                )

        # 4f. Typed Organ & Life-Stage Severity Taxonomy (Ola 3 · v2.37.0 — ZERO fragile Spanish substring regex!)
        from app.data.organ_severity_taxonomy import (
            classify_lactation_alert_tier,
            classify_pediatric_alert_tier,
            classify_pregnancy_alert_tier,
            classify_renal_alert_tier,
        )

        if pv.pregnancy_alert_es:
            preg_tier = classify_pregnancy_alert_tier(
                drug.inn_en, in_pregnancy_alerts_dict=(drug.inn_en in PREGNANCY_ALERTS_ES)
            )
            if preg_tier == "contraindicated_avoid" or drug.inn_en in _PREGNANCY_TERATOGEN_INNS:
                score += 55
                tiers_for_drug.append("avoid_modify")
                reasons_clinical.append(f"Alerta embarazo: {pv.pregnancy_alert_es}")
            elif preg_tier == "dose_reduce_adjust":
                score += 22
                tiers_for_drug.append("adjust_monitor")
                reasons_clinical.append(f"Seguimiento obstétrico especializado: {pv.pregnancy_alert_es}")
            else:
                # Positive adjustment guidance (e.g. Levothyroxine +25-30%/TSH): informational, NOT red alert!
                reasons_clinical.append(f"Seguimiento en embarazo: {pv.pregnancy_alert_es}")
            reasons_patient.append(f"Embarazo: {pv.pregnancy_alert_es}")
            reasons_caregiver.append(f"Embarazo: {pv.pregnancy_alert_es}")
        if pv.lactation_alert_es:
            lact_tier = classify_lactation_alert_tier(
                drug.inn_en, in_lactation_alerts_dict=False
            )
            if lact_tier == "preferred_titrate_monitor":
                reasons_patient.append(f"Lactancia materna (compatible): {pv.lactation_alert_es}")
                reasons_caregiver.append(f"Lactancia materna (compatible): {pv.lactation_alert_es}")
                reasons_clinical.append(f"Lactancia (referencia compatible): {pv.lactation_alert_es}")
            elif lact_tier == "contraindicated_avoid":
                score += 48
                tiers_for_drug.append("avoid_modify")
                reasons_patient.append(f"Lactancia materna: {pv.lactation_alert_es}")
                reasons_caregiver.append(f"Lactancia materna: {pv.lactation_alert_es}")
                reasons_clinical.append(f"Alerta lactancia: {pv.lactation_alert_es}")
            else:
                score += 22
                tiers_for_drug.append("adjust_monitor")
                reasons_patient.append(f"Lactancia materna (vigilar): {pv.lactation_alert_es}")
                reasons_caregiver.append(f"Lactancia materna (vigilar): {pv.lactation_alert_es}")
                reasons_clinical.append(f"Precaución lactancia: {pv.lactation_alert_es}")
        # Deterministic Apixaban ABC dose-reduction awareness cue (ESC FA 2024 / FDA Eliquis SPL — 100% No-SaMD)
        if drug.inn_en == "apixaban" and profile.age_band == "80+" and profile.weight_kg is not None and profile.weight_kg <= 60.0:
            abc_cue = (
                "Criterios ABC de Apixabán en FA (edad ≥80 años y peso ≤60 kg): en ficha técnica/ESC 2024 "
                "se describe dosis reducida de referencia (2,5 mg cada 12 h = 5 mg/día) al reunir ≥2 criterios "
                "(edad ≥80, peso ≤60 kg o creatinina ≥1,5 mg/dL); confirmar pauta con el médico tratante."
            )
            if abc_cue not in reasons_clinical:
                score += 22
                tiers_for_drug.append("adjust_monitor")
                reasons_clinical.append(abc_cue)
                reasons_patient.append("Por edad (≥80 años) y peso (≤60 kg), confirmar con el médico si corresponde dosis reducida de apixabán.")
                reasons_caregiver.append("Confirmar con el médico si corresponde dosis reducida de apixabán por edad ≥80 años y peso ≤60 kg.")
        # ASRA/SOAP/SEDAR neuraxial anesthesia interval reference cue for LMWH/UFH in pregnancy
        if profile.pregnant and drug.inn_en in ("enoxaparin", "dalteparin", "tinzaparin", "heparin"):
            asra_cue = (
                "Referencia anestesia neuroaxial (ASRA/SOAP/SEDAR): en dosis terapéutica de HBPM se describe "
                "intervalo ≥24 h previo a punción/catéter epidural (o puente supervisado a HNF IV suspendida 4–6 h "
                "con TTPa normal); en lactancia, HBPM y warfarina son compatibles (evitar ACOD)."
            )
            if asra_cue not in reasons_clinical:
                reasons_clinical.append(asra_cue)
        if pv.organ_function_alerts_es:
            has_renal_organ_note = any(a.startswith("Función renal:") for a in pv.organ_function_alerts_es)
            has_hepatic_organ_note = any(a.startswith("Función hepática:") for a in pv.organ_function_alerts_es)
            if has_renal_organ_note:
                r_tier = classify_renal_alert_tier(drug.inn_en, profile.renal_status)
                if r_tier == "contraindicated_avoid":
                    score += 50
                    tiers_for_drug.append("avoid_modify")
                elif r_tier == "dose_reduce_adjust":
                    score += 24
                    tiers_for_drug.append("adjust_monitor")
                else:
                    # preferred_titrate_monitor (e.g. insulin glargine, calcitriol): helpful titration cue, NEVER red!
                    score += 6
                    tiers_for_drug.append("reference_only")
            if has_hepatic_organ_note:
                score += 24
                tiers_for_drug.append("adjust_monitor")
            if not has_renal_organ_note and not has_hepatic_organ_note:
                score += 24
                tiers_for_drug.append("adjust_monitor")
            reasons_patient.extend(pv.organ_function_alerts_es)
            reasons_caregiver.extend(pv.organ_function_alerts_es)
            reasons_clinical.extend(pv.organ_function_alerts_es)
        if pv.age_alerts_es:
            ped_tier = (
                classify_pediatric_alert_tier(drug.inn_en, profile.pediatric_sub_band)
                if profile.age_band == "0-17"
                else None
            )
            is_high_beers_ger = profile.age_band in ("65-79", "80+") and (
                ACB_SCORE_BY_INN.get(drug.inn_en, 0) >= 2
                or drug.inn_en in ("glibenclamide", "chlorpheniramine", "dexchlorpheniramine", "doxylamine", "pridinol", "cyclobenzaprine", "diazepam", "amitriptyline")
            )
            if ped_tier == "contraindicated_avoid":
                score += 60
                tiers_for_drug.append("avoid_modify")
            elif ped_tier == "preferred_titrate_monitor":
                tiers_for_drug.append("reference_only")
            elif is_high_beers_ger and (profile.is_frail_older_adult or profile.age_band == "80+" or drug.prescription_source != "prescribed_md"):
                score += 48
                tiers_for_drug.append("avoid_modify")
            elif is_high_beers_ger:
                score += 36
                tiers_for_drug.append("adjust_monitor")
            else:
                score += 18 if profile.age_band in ("65-79", "80+", "0-17") else 10
                tiers_for_drug.append("adjust_monitor")
            reasons_patient.extend(pv.age_alerts_es)
            reasons_caregiver.extend(pv.age_alerts_es)
            reasons_clinical.extend(pv.age_alerts_es)
        # Proactive Baseline Hard Disease Contraindication Audit (v2.37.0 · Ola 2):
        # Evaluates unconditional patient-disease contraindications (applies_when_source_inns == empty) on
        # explicitly declared conditions (e.g., apixaban in mechanical_heart_valve, diltiazem in hfref_four_pillars,
        # brivudine in oncology_fluoropyrimidine, carbamazepine/metamizole in clozapine) directly in /analyze!
        _decl_ids_set = {dc.condition_id for dc in (request.declared_conditions or [])} | {
            d.condition_id for d in normalized_drugs if d.condition_id
        }
        if _decl_ids_set:
            from app.data.condition_catalog import check_hard_disease_contraindication

            _hd_blk, _hd_reason = check_hard_disease_contraindication(
                candidate_inn=drug.inn_en,
                action_type="switch_drug",
                active_condition_ids=list(_decl_ids_set),
                source_inn="",
            )
            if _hd_blk and _hd_reason:
                score += 65
                tiers_for_drug.append("avoid_modify")
                hd_msg = f"Contraindicación clínica por enfermedad declarada: {_hd_reason}"
                if hd_msg not in reasons_clinical:
                    reasons_clinical.append(hd_msg)
                    reasons_patient.append(
                        f"Alerta prioritaria: {drug.inn_es} suele evitarse o estar contraindicado en la condición clínica declarada."
                    )
                    reasons_caregiver.append(
                        f"Revisar con el médico tratante: {drug.inn_es} presenta contraindicación en la condición declarada."
                    )

        # Proactive HBV mandatory co-coverage check (v2.36.1 P1-B):
        # If hbv_chronic_coinfection is declared with HIV ART lacking TDF/TAF/entecavir, warn explicitly!
        _hiv_backbone_set = {"dolutegravir", "bictegravir", "rilpivirine", "lamivudine", "emtricitabine", "abacavir", "efavirenz", "darunavir"}
        _hbv_active_set = {"tenofovir disoproxil", "tenofovir alafenamide", "entecavir"}
        _regimen_inns_set = {nd.inn_en for nd in active_drugs}
        if (
            "hbv_chronic_coinfection" in _decl_ids_set
            and drug.inn_en in _hiv_backbone_set
            and not bool(_regimen_inns_set & _hbv_active_set)
        ):
            hbv_gap_msg = (
                "Alerta prioritaria de cobertura anti-VHB (HBsAg+): este esquema antirretroviral carece de "
                "tenofovir (TDF/TAF) o entecavir; la biterapia (p. ej. DTG/3TC) o lamivudina en monoterapia frente al VHB "
                "conlleva alto riesgo de resistencia YMDD y reactivación/brote hepático grave. "
                "Guías DHHS / EACS / OMS describen esquemas con TDF/TAF (p. ej. BIC/FTC/TAF o DTG + TDF/FTC) o añadir entecavir."
            )
            if hbv_gap_msg not in reasons_clinical:
                score += 65
                tiers_for_drug.append("avoid_modify")
                reasons_clinical.append(hbv_gap_msg)
                reasons_patient.append("Con Hepatitis B activa, el esquema de VIH debe incluir cobertura completa anti-VHB (tenofovir TDF/TAF o entecavir); consultar al infectólogo antes de simplificar.")
                reasons_caregiver.append("Verificar con infectología que el tratamiento de VIH cubra también la Hepatitis B (TDF/TAF o entecavir).")
        if pv.boxed_warning_present:
            # Informational clinical note — reduced weight (+3) on tolerated chronic maintenance
            # so offline Boxed Warnings NEVER falsely escalate a clean chronic regimen (e.g. chronic HIV ART) across >=20!
            score += 3 if drug.is_chronic else 6
            reasons_clinical.append("Posee advertencia de recuadro negro (FDA Boxed Warning) en su etiqueta de prescripción.")

        # 4g. Curated symptoms & practical tips (NEVER inject uncurated FAERS outcomes into patient checklists!)
        catalog_entry = DRUG_BY_INN_EN.get(drug.inn_en)
        if catalog_entry:
            red_flags.extend(catalog_entry.red_flag_symptoms_es)
            common_effects.extend(catalog_entry.common_effects_es)
            practical_tips.extend(catalog_entry.practical_tips_es)
        elif data_coverage == "partial_live_only":
            reasons_patient.append(
                "Cobertura parcial: este medicamento fue reconocido vía RxNorm, pero aún no cuenta con perfil metabólico CYP/DDI curado en Pascal. Confirma interacciones con tu médico o farmacéutico."
            )
            reasons_caregiver.append(
                "Cobertura parcial: confirmar con la farmacia si se cruza con otros remedios del pastillero."
            )
            reasons_clinical.append(
                "Cobertura parcial (rxnorm_live): no existen reglas CYP locales para este principio activo; revisar sección 7 de OpenFDA SPL si está disponible."
            )

        drug_tier = _worst_tier(tiers_for_drug)
        vigilance_level = _level_from_score_and_tier(score, drug_tier, is_europe_origin=is_europe_origin)
        if not reasons_patient:
            reasons_patient.append(
                f"No se detectaron interacciones mayores ni alertas farmacogenómicas de alto impacto para {drug.inn_es} en este perfil; mantener vigilancia habitual."
            )
            reasons_caregiver.append(
                f"Sin cruces mayores detectados para {drug.inn_es}; mantener el horario del pastillero."
            )
            reasons_clinical.append(
                f"Sin interacciones mayores ni alertas farmacogenéticas/etarias de alto impacto detectadas para {drug.inn_es}."
            )

        dedup_red = _dedup(red_flags)[:6]
        dedup_common = _dedup(common_effects)[:5]
        dedup_tips = _dedup(practical_tips)[:4]

        dedup_pat_reasons = _dedup(reasons_patient)
        dedup_cg_reasons = _dedup(reasons_caregiver)
        dedup_clin_reasons = _dedup(reasons_clinical)
        if len(dedup_pat_reasons) > 10:
            dedup_pat_reasons = dedup_pat_reasons[:10] + [f"+{len(dedup_pat_reasons) - 10} alertas/interacciones adicionales en tabla DDI."]
        if len(dedup_cg_reasons) > 10:
            dedup_cg_reasons = dedup_cg_reasons[:10] + [f"+{len(dedup_cg_reasons) - 10} alertas/interacciones adicionales en tabla DDI."]
        if len(dedup_clin_reasons) > 10:
            dedup_clin_reasons = dedup_clin_reasons[:10] + [f"+{len(dedup_clin_reasons) - 10} alertas/interacciones adicionales en tabla DDI."]

        drug_summaries.append(
            DrugVigilanceSummary(
                drug=drug,
                vigilance_level=vigilance_level,
                actionability_tier=drug_tier,
                data_coverage=data_coverage,  # type: ignore[arg-type]
                score=score,
                reasons_patient_es=dedup_pat_reasons,
                reasons_caregiver_es=dedup_cg_reasons,
                reasons_clinical_es=dedup_clin_reasons,
                enzyme_roles=get_enzyme_roles_for_drug(drug.inn_en),
                red_flag_symptoms_es=dedup_red,
                common_effects_es=dedup_common,
                symptoms_to_watch_es=_dedup(dedup_red + dedup_common)[:6],
                practical_tips_es=dedup_tips,
                pgx_findings=pgx_list,
                pharmacovigilance=pv,
            )
        )

    tier_order = {"avoid_modify": 0, "adjust_monitor": 1, "pgx_population_context": 2, "reference_only": 3}
    drug_summaries.sort(key=lambda d: (tier_order.get(d.actionability_tier, 9), -d.score, d.drug.inn_es))

    # 3c. Refresh PGx confidence_profile with regimen-wide active CPIC gene count (enables multigene panel option!)
    from app.data.pgx_diplotype_tables import normalize_pgx_gene as _norm_pgx_gene

    known_entry_by_gene = {_norm_pgx_gene(g.gene): g for g in profile.known_genotypes}
    regimen_active_pgx_genes = {
        _norm_pgx_gene(p.gene)
        for p in all_pgx_findings
        if p.actionability_tier != "reference_only"
    }
    if len(regimen_active_pgx_genes) >= 2:
        refreshed_all_pgx: list[PgxFinding] = []
        for ds in drug_summaries:
            new_list: list[PgxFinding] = []
            for p in ds.pgx_findings:
                g_key = _norm_pgx_gene(p.gene)
                ke = known_entry_by_gene.get(g_key) if p.known_phenotype else None
                is_exp = p.evidence_status == "exploratory_raw_unconfirmed"
                is_exp_neg = bool(is_exp and not p.using_known_genotype and p.known_phenotype)
                is_chron_tol = bool(
                    (ds.drug.is_chronic or ds.drug.treatment_stage == "chronic_months")
                    and (not p.using_known_genotype or is_exp)
                )
                cp_refreshed = build_pgx_confidence_profile(
                    gene=g_key,
                    drug_inn_es=ds.drug.inn_es,
                    drug_inn_en=ds.drug.inn_en,
                    profile=profile,
                    known_entry=ke,
                    effective_using_known=p.using_known_genotype,
                    is_exploratory=is_exp,
                    is_exploratory_negative=is_exp_neg,
                    dominant_risk=p.dominant_risk_type,
                    clinical_severity=p.clinical_severity,
                    requires_pre_rx=bool(p.requires_pre_rx_test and not is_chron_tol),
                    is_chronic_tolerated=is_chron_tol,
                    active_cpic_gene_count=len(regimen_active_pgx_genes),
                )
                updated_p = p.model_copy(update={"confidence_profile": cp_refreshed})
                new_list.append(updated_p)
                refreshed_all_pgx.append(updated_p)
            ds.pgx_findings = new_list
        all_pgx_findings = refreshed_all_pgx

    # 5. Transversal care artifacts: compute 4-axis hospital safety, coherence, symptoms, friendly_guide, safe schedule, before-first-dose & 30s brief
    lang = normalize_lang(request.lang)
    active_inns = {d.inn_en for d in active_drugs}
    active_pgx_findings = [p for p in all_pgx_findings if p.drug_inn_en in active_inns]
    hospital_safety = evaluate_hospital_safety(
        active_drugs=active_drugs,
        profile=profile,
        interactions=interactions,
        anticholinergic_burden=anticholinergic_burden,
        lang=lang,
    )
    if profile.care_goal == "comfort_palliative_let" and hospital_safety is not None:
        from app.engine.longitudinal_rounds import apply_care_goal_palliative_filter

        hospital_safety = apply_care_goal_palliative_filter(hospital_safety, profile, lang=lang)
    monitoring_orders = _build_monitoring_orders(active_drugs, interactions, active_pgx_findings, profile)
    if hospital_safety and hospital_safety.priority_monitoring_cues_es:
        existing_mon_names = {m.test_name_es.lower() for m in monitoring_orders}
        max_mon = 16 if profile.is_hospital_setting else 10
        for h_cue in hospital_safety.priority_monitoring_cues_es:
            if len(monitoring_orders) >= max_mon:
                break
            if h_cue.lower() not in existing_mon_names:
                existing_mon_names.add(h_cue.lower())
                monitoring_orders.append(
                    MonitoringOrder(
                        test_name_es=h_cue,
                        timing_es="Según evolución clínica hospitalaria / protocolo institucional",
                        rationale_es="Priorizado por evaluación de seguridad 4-Ejes (Renal · Hepático · Metabólico · Nutrición/Vía).",
                        linked_drugs_es=list(
                            dict.fromkeys(
                                d
                                for f in hospital_safety.findings
                                if f.severity in ("critical", "major") and h_cue in f.monitoring_cues_es
                                for d in (f.involved_drugs_es or ([f.drug_inn_es] if f.drug_inn_es else []))
                            )
                        )[:4],
                        order_purpose="safety",
                    )
                )
    regimen_coherence = build_regimen_coherence(
        normalized_drugs,
        profile,
        request.care_context,
        monitoring_orders,
    )
    symptom_correlations = correlate_observed_symptoms(
        active_drugs or normalized_drugs,
        interactions,
        phenoconversions,
        all_pgx_findings,
        request.care_context,
        profile=profile,
        exposure_alerts=exposure_alerts,
        anticholinergic_burden=anticholinergic_burden,
    )
    symptom_triage = build_symptom_triage(active_drugs or normalized_drugs, interactions)
    passive_adr_assessment, adr_suspend_inns = evaluate_passive_adr_with_holds(
        symptom_text=request.care_context.passive_symptom_text,
        timing=request.care_context.passive_symptom_timing,
        active_drugs=active_drugs or normalized_drugs,
        interactions=interactions,
        anticholinergic_burden=anticholinergic_burden,
        profile=profile,
    )
    passive_adr_urgent = bool(passive_adr_assessment and passive_adr_assessment.triage_level == "urgent_er")

    # Build preliminary friendly_guide first so high-risk non-Rx drugs are cleanly isolated from today's active pillbox!
    prelim_guide = build_patient_friendly_guide(
        drugs=normalized_drugs,
        interactions=interactions,
        phenoconversions=phenoconversions,
        pgx_findings=all_pgx_findings,
        duplicate_alerts=duplicate_alerts,
        allergy_alerts=allergy_alerts,
        exposure_alerts=exposure_alerts,
        coherence=regimen_coherence,
        daily_schedule=None,
        anticholinergic_burden=anticholinergic_burden,
        before_first_dose=None,
        profile=profile,
        unresolved_inputs=unresolved_inputs,
        passive_adr_urgent=passive_adr_urgent,
        adr_suspend_inns=adr_suspend_inns,
    )
    non_rx_high_inns = {
        it.drug_inn_en
        for it in (prelim_guide.non_prescription_guidance.items if prelim_guide.non_prescription_guidance else [])
        if it.risk_tier == "high_risk_needs_md"
    }
    non_rx_high_names = [
        it.drug_inn_es
        for it in (prelim_guide.non_prescription_guidance.items if prelim_guide.non_prescription_guidance else [])
        if it.risk_tier == "high_risk_needs_md"
    ]
    active_by_en = {d.inn_en: d for d in active_drugs}
    known_pgx_avoid_inns = {
        p.drug_inn_en
        for p in active_pgx_findings
        if p.using_known_genotype
        and p.actionability_tier == "avoid_modify"
        and (
            p.evidence_status != "exploratory_raw_unconfirmed"
            or (
                p.clinical_severity == "fatal_toxicity"
                and not (p.drug_inn_en in active_by_en and active_by_en[p.drug_inn_en].is_chronic)
            )
        )
        and not (
            p.drug_inn_en in active_by_en
            and active_by_en[p.drug_inn_en].is_chronic
            and active_by_en[p.drug_inn_en].discontinuation_class == "never_stop_abruptly"
        )
    }
    daily_schedule = build_daily_schedule(
        normalized_drugs,
        interactions,
        profile,
        dinner_style=request.care_context.dinner_style,
        adherence_barriers=request.care_context.adherence_barriers,
        allergy_alerts=allergy_alerts,
        duplicate_alerts=duplicate_alerts,
        non_rx_high_inns=non_rx_high_inns,
        known_pgx_avoid_inns=known_pgx_avoid_inns,
        exposure_alerts=exposure_alerts,
        friendly_guide=prelim_guide,
        sick_day_rules_es=regimen_coherence.sick_day_rules_es if regimen_coherence else [],
        adr_suspend_inns=adr_suspend_inns,
    )
    before_first_dose = _build_before_first_dose(
        active_drugs,
        interactions,
        duplicate_alerts,
        exposure_alerts,
        unresolved_inputs,
        allergy_alerts=allergy_alerts,
        anticholinergic_burden=anticholinergic_burden,
        non_rx_high_names=non_rx_high_names,
        profile=profile,
        pgx_findings=active_pgx_findings,
        passive_adr_assessment=passive_adr_assessment,
    )
    friendly_guide = build_patient_friendly_guide(
        drugs=normalized_drugs,
        interactions=interactions,
        phenoconversions=phenoconversions,
        pgx_findings=all_pgx_findings,
        duplicate_alerts=duplicate_alerts,
        allergy_alerts=allergy_alerts,
        exposure_alerts=exposure_alerts,
        coherence=regimen_coherence,
        daily_schedule=daily_schedule,
        anticholinergic_burden=anticholinergic_burden,
        before_first_dose=before_first_dose,
        profile=profile,
        unresolved_inputs=unresolved_inputs,
        passive_adr_urgent=passive_adr_urgent,
        adr_suspend_inns=adr_suspend_inns,
    )
    clinical_brief_30s = _build_clinical_brief_30s(
        normalized_drugs,
        duplicate_alerts,
        interactions,
        phenoconversions,
        active_pgx_findings,
        exposure_alerts,
        symptom_correlations,
        monitoring_orders,
        regimen_coherence,
        profile,
        country_ctx,
        allergy_alerts=allergy_alerts,
        anticholinergic_burden=anticholinergic_burden,
        drug_summaries=drug_summaries,
        passive_adr_assessment=passive_adr_assessment,
        hospital_safety=hospital_safety,
    )
    teach_back_points = _build_teach_back_points(
        active_drugs or normalized_drugs, duplicate_alerts, interactions, exposure_alerts
    )

    # 6. Incomplete coverage warning (prevents false green reassurance!)
    incomplete_warning: str | None = None
    partial_drugs = [d.drug.inn_es for d in drug_summaries if d.data_coverage == "partial_live_only"]
    if unresolved_inputs and partial_drugs:
        incomplete_warning = (
            f"Análisis incompleto: no se reconocieron {', '.join(unresolved_inputs)} y "
            f"{', '.join(partial_drugs)} tienen cobertura CYP/DDI parcial. Revisa el esquema completo con tu médico o farmacéutico."
        )
    elif unresolved_inputs:
        incomplete_warning = (
            f"Análisis incompleto: no se pudieron identificar {', '.join(unresolved_inputs)}. "
            f"El resultado solo cubre los medicamentos reconocidos."
        )
    elif partial_drugs:
        incomplete_warning = (
            f"Cobertura parcial: {', '.join(partial_drugs)} no cuentan todavía con perfil metabólico CYP curado; "
            f"pueden existir interacciones no mostradas aquí."
        )

    # 7. Overall vigilance level & tri-lens headlines (aligned with master severity!)
    has_major_allergy = any(a.severity == "major" for a in allergy_alerts)
    has_high_acb_geriatric = (
        (profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult)
        and anticholinergic_burden.total_acb_score >= 3
    )
    has_advanced_hospital_ctx = bool(
        profile.is_hospital_setting
        or profile.renal_context != "none"
        or profile.hepatic_child_pugh != "none"
        or profile.metabolic_flags
        or profile.nutritional_flags
    )
    is_comfort_let = profile.care_goal == "comfort_palliative_let"
    from app.engine.longitudinal_rounds import (
        is_acute_lethal_comfort_ddi,
        is_acute_lethal_comfort_duplicate,
    )

    has_acute_comfort_ddi = any(is_acute_lethal_comfort_ddi(i) for i in interactions)
    has_acute_comfort_dup = any(is_acute_lethal_comfort_duplicate(dup) for dup in duplicate_alerts)
    has_priority = (
        passive_adr_urgent
        or has_major_allergy
        or (has_acute_comfort_dup if is_comfort_let else bool(duplicate_alerts))
        or (not is_comfort_let and has_high_acb_geriatric)
        or (not is_comfort_let and bool(non_rx_high_inns))
        or (not is_comfort_let and any(d.actionability_tier == "avoid_modify" or d.vigilance_level == "priority" for d in drug_summaries))
        or (has_acute_comfort_ddi if is_comfort_let else any(i.actionability_tier == "avoid_modify" for i in interactions))
        or (
            not is_comfort_let
            and any(
                i.severity == "major"
                and not i.is_often_intentional
                and not i.spacing_solvable
                and (profile.has_known_ckd or profile.hepatic_status == "impaired" or profile.is_hospital_setting)
                for i in interactions
            )
        )
        or (not is_comfort_let and any(e.severity == "major" and not e.spacing_solvable for e in exposure_alerts))
        or bool(has_advanced_hospital_ctx and hospital_safety and hospital_safety.critical_count > 0)
        or bool(
            not is_comfort_let
            and profile.hepatic_child_pugh in ("child_c", "acute_cholestatic")
            and hospital_safety
            and hospital_safety.major_count > 0
        )
    )
    if any(ds.pharmacovigilance and ds.pharmacovigilance.cima_prospecto_url for ds in drug_summaries):
        sources_used.add("AEMPS CIMA REST API (Prospectos y Suministro)")
    if hospital_safety is not None:
        sources_used.add("Motor Seguridad Hospitalaria 4-Ejes (KDIGO · EASL · ASPEN/ESPEN · FDA SPL · AEMPS CIMA)")
    has_non_rx_mod = bool(
        prelim_guide.non_prescription_guidance
        and prelim_guide.non_prescription_guidance.highest_risk_level == "moderate_caution"
    )
    has_moderate = (
        any(d.vigilance_level == "moderate" for d in drug_summaries)
        or bool([i for i in interactions if i.actionability_tier != "reference_only"])
        or bool(exposure_alerts)
        or has_non_rx_mod
        or bool(has_advanced_hospital_ctx and hospital_safety and hospital_safety.major_count > 0)
    )

    if len(drug_summaries) == 0:
        overall_level: VigilanceLevel = "incomplete"
        overall_patient = (
            "No fue posible reconocer ninguno de los medicamentos ingresados. "
            "Prueba escribir el principio activo genérico (por ejemplo, 'omeprazol' o 'atorvastatina')."
        )
        overall_caregiver = (
            "No se reconocieron los nombres ingresados. Revisa el nombre genérico pequeño en cada caja o consulta en la farmacia."
        )
        overall_clinical = f"Sin principios activos resueltos ({len(unresolved_inputs)} entradas no reconocidas)."
    elif has_priority:
        overall_level = "priority"
        priority_names = _dedup(
            [a.drug_inn_es for a in allergy_alerts if a.severity == "major"]
            + [d.drug.inn_es for d in drug_summaries if d.vigilance_level == "priority"]
            + non_rx_high_names
        )
        names_clause = f" ({', '.join(priority_names[:4])})" if priority_names else ""
        has_any_chronic_active = any(d.is_chronic for d in active_drugs)
        is_pre_rx_pgx_only = (
            not passive_adr_urgent
            and not duplicate_alerts
            and not has_major_allergy
            and not has_high_acb_geriatric
            and not non_rx_high_inns
            and not any(i.actionability_tier == "avoid_modify" for i in interactions)
            and not any(e.severity == "major" and not e.spacing_solvable for e in exposure_alerts)
            and before_first_dose.verdict == "no_major_new_clash"
            and any(p.actionability_tier == "avoid_modify" and not p.using_known_genotype for p in active_pgx_findings)
        )
        if passive_adr_urgent and passive_adr_assessment:
            overall_patient = (
                f"ATENCIÓN URGENTE HOY: {passive_adr_assessment.headline_es}. "
                "Revisa las indicaciones de seguridad abajo y lleva la lista completa de tus cajas a valoración médica."
            )
        elif is_pre_rx_pgx_only:
            overall_patient = (
                f"Antes de iniciar por primera vez{names_clause}, las guías internacionales recomiendan confirmar una prueba farmacogenética preventiva "
                "(si ya lo tomas desde hace meses sin problemas, marca la etapa como 'Crónico')."
            )
        elif has_any_chronic_active:
            overall_patient = (
                f"Conviene revisar con prioridad algunos puntos de tu esquema{names_clause}. "
                f"No suspendas tus medicamentos crónicos clave por tu cuenta: abajo tienes qué conversar con tu médico o farmacéutico y cómo cuidarte hoy."
            )
        else:
            overall_patient = (
                f"Conviene revisar con prioridad algunos puntos de esta lista{names_clause}. "
                f"Abajo tienes qué productos conviene pausar hoy y qué conversar con tu médico o farmacéutico."
            )
        overall_caregiver = before_first_dose.headline_caregiver_es
        overall_clinical = (
            f"Tier 1 Evitar/Modificar: {clinical_brief_30s.tier1_count} hallazgo(s) prioritario(s) "
            f"({len(duplicate_alerts)} duplicidad, {len([i for i in interactions if i.actionability_tier == 'avoid_modify'])} DDI T1, "
            f"{len(phenoconversions)} fenoconversión/es) y {clinical_brief_30s.tier3_pgx_count} nota(s) PGx poblacional(es)."
        )
    elif unresolved_inputs:
        overall_level = "incomplete"
        overall_patient = (
            "Algunos medicamentos de tu lista no pudieron ser identificados, por lo que no podemos descartar interacciones. "
            "Corrige los nombres faltantes o consulta el listado completo con tu farmacéutico o médico."
        )
        overall_caregiver = before_first_dose.headline_caregiver_es
        overall_clinical = f"Evaluación parcial: {len(unresolved_inputs)} fármaco(s) sin resolver; no se puede confirmar ausencia de DDI."
    elif has_moderate:
        overall_level = "moderate"
        overall_patient = (
            "No hay alertas críticas que obliguen a frenar tu tratamiento, pero sí puntos útiles de horario, vigilancia o respuesta poblacional para comentar en control."
        )
        overall_caregiver = before_first_dose.headline_caregiver_es
        overall_clinical = (
            f"Atención moderada / contexto PGx: {clinical_brief_30s.tier2_count} hallazgo(s) Tier 2 y "
            f"{clinical_brief_30s.tier3_pgx_count} contexto(s) PGx poblacional(es) para {country_ctx.primary_biogeographical_group_es}."
        )
    else:
        overall_level = "standard"
        overall_patient = (
            "No se identificaron alertas mayores para los medicamentos analizados en este perfil. "
            "Mantén los controles habituales, el pastillero ordenado y las señales generales de vigilancia."
        )
        overall_caregiver = before_first_dose.headline_caregiver_es
        overall_clinical = "Sin interacciones PK/PD mayores ni alertas PGx/etarias de alto impacto detectadas."

    # 8. Consolidated checklists
    red_flag_checklist: list[str] = []
    general_checklist: list[str] = []
    tips_summary: list[str] = []

    for inter in interactions:
        red_flag_checklist.extend(inter.red_flag_symptoms_es)
    for ds in drug_summaries:
        red_flag_checklist.extend(ds.red_flag_symptoms_es[:3])
        general_checklist.extend(ds.common_effects_es[:2])
        for tip in ds.practical_tips_es:
            tips_summary.append(f"{ds.drug.inn_es}: {tip}")
    for ex in exposure_alerts:
        tips_summary.append(f"{ex.drug_inn_es} ({ex.exposure_label_es}): {ex.practical_advice_es}")

    dedup_red_checklist = _dedup(red_flag_checklist)[:8]
    dedup_all_checklist = _dedup(dedup_red_checklist + general_checklist)[:10]
    dedup_tips_summary = _dedup(tips_summary)[:8]

    # 9. Collaborative doctor / pharmacist consultation questions (dual Patient + Caregiver phrasing, capped to top 4!)
    questions: list[ConsultationQuestion] = []
    for dup in duplicate_alerts[:1]:
        questions.append(
            ConsultationQuestion(
                category="interaction",
                question_es=f"Tengo dos cajas que contienen {dup.inn_es} ({' y '.join(dup.source_inputs)}). ¿Cuál es la única que debo seguir tomando?",
                question_caregiver_es=f"En casa hay dos cajas con {dup.inn_es} ({' y '.join(dup.source_inputs)}). ¿Cuál debemos dejar en el pastillero y cuál retirar?",
                rationale_es=dup.title_es,
                resolution_owner="shared",
            )
        )
    drug_by_en_map = {d.inn_en: d for d in normalized_drugs}
    for inter in interactions[:3]:
        if inter.actionability_tier in ("avoid_modify", "adjust_monitor"):
            owner_q: ResolutionOwner = inter.resolution_owner
            inv_set = set(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
            if inter.spacing_solvable:
                q_pat = f"¿Cómo me recomienda separar en el día {inter.drug_a_es} y {inter.drug_b_es} para que se absorban bien?"
                q_cg = f"¿A qué horas conviene dar {inter.drug_a_es} y {inter.drug_b_es} en el pastillero para que no se bloqueen?"
            elif (inv_set & {"oral contraceptive", "progestin only pill"}) and (
                inv_set & {"carbamazepine", "topiramate", "rifampin", "phenytoin", "efavirenz", "st johns wort"}
            ):
                if "st johns wort" in inv_set:
                    q_pat = "¿Debo suspender la Hierba de San Juan y usar método anticonceptivo de respaldo (preservativo/DIU) durante 28 días?"
                    q_cg = "¿Conviene suspender la Hierba de San Juan y añadir respaldo anticonceptivo durante 28 días?"
                else:
                    q_pat = f"¿Necesito un método anticonceptivo de respaldo (barrera o DIU) junto a {inter.drug_a_es} + {inter.drug_b_es} (sin suspender el tratamiento de base)?"
                    q_cg = f"¿Requiere método anticonceptivo de respaldo (barrera o DIU) al combinar {inter.drug_a_es} con {inter.drug_b_es}?"
            else:
                da_obj = drug_by_en_map.get(inter.drug_a_en)
                db_obj = drug_by_en_map.get(inter.drug_b_en)
                q_pat = f"¿Cómo conviene manejar la combinación de {inter.drug_a_es} con {inter.drug_b_es} (pausa breve, ajuste o alternativa)?"
                if inter.interaction_context == "new_vs_chronic" and da_obj and db_obj:
                    base_es, added_es = (inter.drug_a_es, inter.drug_b_es) if (da_obj.is_chronic and not db_obj.is_chronic) else (inter.drug_b_es, inter.drug_a_es)
                    q_cg = f"Como ya toma {base_es} y ahora se suma {added_es}, ¿conviene pausar alguno unos días, ajustar dosis o cambiar de opción?"
                else:
                    q_cg = f"Al combinar {inter.drug_a_es} con {inter.drug_b_es}, ¿conviene ajustar dosis, vigilar exámenes o elegir otra opción?"
            questions.append(
                ConsultationQuestion(
                    category="interaction",
                    question_es=q_pat,
                    question_caregiver_es=q_cg,
                    rationale_es=inter.patient_title_es or inter.title_es,
                    resolution_owner=owner_q,
                )
            )
    for ds in drug_summaries:
        for pgx in ds.pgx_findings:
            if pgx.recommended_action_code == "exploratory_confirm_in_clinical_lab":
                questions.append(
                    ConsultationQuestion(
                        category="pgx",
                        question_es=f"Mi archivo de ADN crudo señala una posible variante sin confirmar en {pgx.gene} para {pgx.drug_inn_es}: ¿corresponde pedir un examen farmacogenético clínico para confirmarlo?",
                        question_caregiver_es=f"El archivo de ADN crudo muestra una posible señal sin confirmar en {pgx.gene} para {pgx.drug_inn_es}: ¿conviene solicitar un examen clínico confirmatorio antes de hacer cambios?",
                        rationale_es=f"Señal exploratoria en datos crudos ({pgx.gene} · {pgx.cpic_level}); requiere validación clínica.",
                        resolution_owner="prescriber",
                    )
                )
            elif pgx.actionability_tier == "avoid_modify" or pgx.actionable_population_pct >= 20.0:
                if pgx.actionability_tier == "avoid_modify" and not pgx.using_known_genotype:
                    questions.append(
                        ConsultationQuestion(
                            category="pgx",
                            question_es=f"¿Se recomienda realizar un examen de {pgx.gene} o controles especiales de sangre antes de iniciar {pgx.drug_inn_es}?",
                            question_caregiver_es=f"Antes de darle {pgx.drug_inn_es}, ¿corresponde realizar un análisis de {pgx.gene} o hemogramas frecuentes?",
                            rationale_es=f"Guía {pgx.cpic_level} ({pgx.gene}) de prevención de toxicidad severa.",
                            resolution_owner="prescriber",
                        )
                    )
                elif pgx.dominant_risk_type in ("efficacy_loss", "both"):
                    questions.append(
                        ConsultationQuestion(
                            category="pgx",
                            question_es=f"¿Cómo confirmaremos que {pgx.drug_inn_es} está haciendo bien su efecto (examen de control o seguimiento de síntomas)?",
                            question_caregiver_es=f"¿Qué señal nos indicará si {pgx.drug_inn_es} está funcionando bien o si requiere ajuste?",
                            rationale_es=f"Variabilidad poblacional {pgx.gene} en {pgx.reference_population_es}.",
                            resolution_owner="prescriber",
                        )
                    )
    if profile.has_known_ckd or profile.has_known_hepatic_impairment:
        questions.append(
            ConsultationQuestion(
                category="organ_exposure",
                question_es="Considerando mi función renal/hepática, ¿alguna de estas dosis requiere ajuste o un examen de control cercano?",
                question_caregiver_es="Considerando su función renal/hepática, ¿debemos ajustar alguna dosis o agendar exámenes pronto?",
                rationale_es="Vigilancia de depuración renal y metabolismo hepático.",
                resolution_owner="prescriber",
            )
        )
    if profile.pregnant or profile.lactating:
        questions.append(
            ConsultationQuestion(
                category="age_safety",
                question_es="¿Todos los medicamentos de este listado son compatibles con mi embarazo/lactancia o alguno requiere cambio planificado?",
                question_caregiver_es="¿Son todos estos remedios seguros durante el embarazo/lactancia o alguno debe reemplazarse?",
                rationale_es="Seguridad materna y fetal/neonatal.",
                resolution_owner="prescriber",
            )
        )
    if profile.age_band in ("65-79", "80+") and monitoring_orders:
        questions.append(
            ConsultationQuestion(
                category="age_safety",
                question_es=f"¿Conviene agendar algún examen de control ({monitoring_orders[0].test_name_es}) durante este tratamiento?",
                question_caregiver_es=f"¿Debemos pedir orden para {monitoring_orders[0].test_name_es} en estos días?",
                rationale_es=f"Vigilancia preventiva recomendada en {profile.age_band} años.",
                resolution_owner="prescriber",
            )
        )
    for opt in regimen_coherence.optimization_prompts[:1]:
        opt_owner: ResolutionOwner = "shared" if opt.prompt_type in ("incomplete_regimen", "multi_prescriber") else "prescriber"
        questions.append(
            ConsultationQuestion(
                category="monitoring",
                question_es=opt.shared_decision_question_es,
                question_caregiver_es=opt.shared_decision_question_es,
                rationale_es=opt.title_es,
                resolution_owner=opt_owner,
            )
        )
    if not questions:
        questions.append(
            ConsultationQuestion(
                category="monitoring",
                question_es="¿Cuáles son las señales clave por las que debería consultar antes de terminar este tratamiento?",
                question_caregiver_es="¿Qué síntomas concretos debo vigilar en casa durante estos días?",
                rationale_es="Buena práctica general de seguridad farmacológica.",
                resolution_owner="shared",
            )
        )

    unique_q: list[ConsultationQuestion] = []
    seen_q: set[str] = set()
    for q in questions:
        if q.question_es not in seen_q:
            seen_q.add(q.question_es)
            unique_q.append(q)
        if len(unique_q) >= 4:
            break

    source_health = [
        _aggregate_health("CPIC API", cpic_statuses, use_live),
        _aggregate_health("OpenFDA FAERS", faers_statuses, use_live),
        _aggregate_health("OpenFDA Drug Labels (Rx)", label_statuses, use_live),
        _aggregate_health("RxNav / RxNorm", rx_statuses, use_live),
    ]

    lab_exam_guides = match_labs_for_regimen(
        active_drugs,
        profile,
        max_items=12 if profile.is_hospital_setting else 8,
        lang=lang,
    )
    clinical_guidelines = match_guidelines_for_regimen(
        active_drugs,
        profile,
        country_iso2=country.iso2,
        include_local_delta=True,
        lang=lang,
    )
    drug_guideline_matches = build_drug_guideline_matches(active_drugs, lang=lang)

    pv_by_inn = {ds.drug.inn_en: ds.pharmacovigilance for ds in drug_summaries}
    driving_safety = compute_driving_safety_summary(
        active_drugs,
        pv_by_inn,
        anticholinergic_burden,
        phenoconversions,
        profile,
    )
    major_allergy_inns_for_liq = {a.drug_inn_en.lower() for a in allergy_alerts if a.severity == "major"}
    pediatric_liquid_alerts = build_pediatric_liquid_alerts(
        active_drugs,
        profile,
        excluded_inns=major_allergy_inns_for_liq,
    )
    vaccine_guidance = build_vaccine_guidance(
        active_drugs,
        profile,
        country_iso2=country.iso2,
        country_region=country.region,
        emergency_number_es=country_ctx.emergency_number_es,
        adr_portal_name_es=country_ctx.adr_portal_name_es,
        adr_portal_url=country_ctx.adr_portal_url,
        lang=lang,
    )
    posology_references = build_posology_references(normalized_drugs, profile, lang=lang)
    initial_posology_alerts = validate_initial_doses(
        active_drugs,
        posology_references,
        profile,
        allergy_alerts=allergy_alerts,
        lang=lang,
    )
    _enrich_switch_replacements(interactions, drug_summaries, lang=lang)
    enrich_duplicate_alerts_head_to_head(
        duplicate_alerts=duplicate_alerts,
        active_drugs=active_drugs,
        interactions=interactions,
        drug_summaries=drug_summaries,
        allergy_alerts=allergy_alerts,
        posology_references=posology_references,
        clinical_guidelines=clinical_guidelines,
        drug_guideline_matches=drug_guideline_matches,
        profile=profile,
        country_ctx=country_ctx,
    )

    data_confidence = build_data_confidence_assessment(
        drug_summaries=drug_summaries,
        active_drugs=active_drugs,
        unresolved_inputs=unresolved_inputs,
        posology_references=posology_references,
        active_pgx_findings=active_pgx_findings,
        profile=profile,
        source_health=source_health,
        knowledge_last_reviewed_iso=settings.knowledge_last_reviewed_iso,
    )

    from app.engine.organ_load_engine import classify_drug_clinical_domain, evaluate_organ_load_profile

    for nd in normalized_drugs:
        if nd.resolved:
            dom_meta, is_multi, multi_hint = classify_drug_clinical_domain(
                nd.inn_en,
                purpose_code=nd.purpose_code,
                purpose_user_declared=nd.purpose_user_declared,
            )
            nd.clinical_domain_id = dom_meta.domain_id
            nd.clinical_domain_label_es = dom_meta.label_es
            nd.clinical_domain_color = dom_meta.color_token
            nd.is_multi_indication = is_multi
            nd.multi_indication_hint_es = multi_hint
    organ_load_profile = evaluate_organ_load_profile(normalized_drugs, profile, lang=lang)

    from app.engine.longitudinal_rounds import (
        build_longitudinal_round_delta,
        collect_canonical_round_alerts,
    )

    if hospital_safety is not None:
        round_alert_map = collect_canonical_round_alerts(
            interactions=interactions,
            duplicate_alerts=duplicate_alerts,
            allergy_alerts=allergy_alerts,
            hospital_safety=hospital_safety,
            drug_summaries=drug_summaries,
            profile=profile,
        )
        hospital_safety = hospital_safety.model_copy(
            update={
                "current_alert_ids": list(round_alert_map.keys()),
                "current_alert_severities": {aid: sev for aid, (sev, _) in round_alert_map.items()},
            }
        )

    longitudinal_delta = None
    if request.previous_round_context is not None:
        longitudinal_delta = build_longitudinal_round_delta(
            previous_ctx=request.previous_round_context,
            active_drugs=active_drugs,
            interactions=interactions,
            duplicate_alerts=duplicate_alerts,
            allergy_alerts=allergy_alerts,
            hospital_safety=hospital_safety,
            drug_summaries=drug_summaries,
            profile=profile,
            lang=lang,
        )

    response = AnalyzeResponse(
        disclaimer_es=DISCLAIMER_ES,
        overall_vigilance_level=overall_level,
        overall_headline_patient_es=overall_patient,
        overall_headline_caregiver_es=overall_caregiver,
        overall_headline_clinical_es=overall_clinical,
        incomplete_coverage_warning_es=incomplete_warning,
        friendly_guide=friendly_guide,
        profile_echo=profile,
        declared_conditions_echo=list(request.declared_conditions or []),
        country_context=country_ctx,
        drugs=drug_summaries,
        duplicate_alerts=duplicate_alerts,
        allergy_alerts=allergy_alerts,
        anticholinergic_burden=anticholinergic_burden,
        driving_safety=driving_safety,
        pediatric_liquid_alerts=pediatric_liquid_alerts,
        family_comparisons=family_comparisons,
        before_first_dose=before_first_dose,
        interactions=interactions,
        phenoconversions=phenoconversions,
        exposure_alerts=exposure_alerts,
        faers_co_reported_pairs=faers_pair_signals,
        pathway_map=pathway_map,
        daily_schedule=daily_schedule,
        symptom_correlations=symptom_correlations,
        symptom_triage=symptom_triage,
        passive_adr_assessment=passive_adr_assessment,
        monitoring_orders=monitoring_orders,
        lab_exam_guides=lab_exam_guides,
        vaccine_guidance=vaccine_guidance,
        posology_references=posology_references,
        initial_posology_alerts=initial_posology_alerts,
        clinical_guidelines=clinical_guidelines,
        drug_guideline_matches=drug_guideline_matches,
        regimen_coherence=regimen_coherence,
        clinical_brief_30s=clinical_brief_30s,
        teach_back_points_es=teach_back_points,
        combo_expansions_es=combo_expansions,
        red_flag_checklist_es=dedup_red_checklist,
        symptoms_checklist_es=dedup_all_checklist,
        practical_tips_summary_es=dedup_tips_summary,
        consultation_questions=unique_q,
        data_sources_used=sorted(sources_used),
        source_health=source_health,
        unresolved_inputs=unresolved_inputs,
        knowledge_last_reviewed_iso=settings.knowledge_last_reviewed_iso,
        data_confidence=data_confidence,
        graph_insights=graph_insights,
        hospital_safety=hospital_safety,
        organ_load_profile=organ_load_profile,
        longitudinal_delta=longitudinal_delta,
    )
    return localize_analyze_response(response, lang)


async def run_passive_adr_check(request: PassiveAdrCheckRequest) -> PassiveAdrAssessment:
    """Ephemeral in-memory passive adverse-effect check (<20 ms offline-first, 0% persistence/logging)."""
    profile = request.profile
    country = get_country(profile.country_iso2)
    primary_group = profile.biogeographical_group or country.primary_group
    if primary_group not in BIOGEOGRAPHICAL_GROUP_LABELS_ES:
        primary_group = country.primary_group

    normalized_drugs, _, _, _, _ = await normalize_drugs(
        request.medications,
        chronic_queries=request.medications,
        country_iso2=country.iso2,
        age_band=profile.age_band,
        use_live=False,
    )
    active_drugs = [d for d in normalized_drugs if not d.is_paused_by_md]
    interactions, _, _, _ = analyze_concomitant_interactions(
        active_drugs,
        profile,
        biogeog_group=primary_group,
    )
    acb = compute_anticholinergic_burden(active_drugs, profile)
    assessment = evaluate_passive_adr_text(
        symptom_text=request.symptom_text,
        timing=request.timing,
        active_drugs=active_drugs,
        interactions=interactions,
        anticholinergic_burden=acb,
        profile=profile,
    )
    assert assessment is not None
    lang = normalize_lang(request.lang)
    if lang != "es":
        from app.i18n.drug_names import get_drug_display_name
        dmap = {d.inn_es: get_drug_display_name(d.inn_en, d.inn_es, lang) for d in active_drugs}
        localized = localize_passive_adr_assessment(assessment, lang, dmap)
        assert localized is not None
        return localized
    return assessment
