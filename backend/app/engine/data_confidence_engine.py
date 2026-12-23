"""Dedicated Epistemic Data-Confidence & Provenance Engine (v2.32.0 · No-SaMD / No-IVDR · 0% PHI).

Promotes global case data-completeness & epistemic-layer auditing out of `pgx_confirmation_matrix.py`
into a first-class engine module wired directly to the Single-Source-of-Truth `DrugMechanisticTensor`.

Strict Guarantees:
- Zero fabricated individual clinical probabilities or 0-100 certainty scores.
- Distinguishes E1 (Direct regulatory/guideline evidence), E2 (Mechanistic PK/PD class inference),
  and E3 (Exploratory/sparse entry needing verification) transparently per active drug.
- Prevents sparse catalog drugs (`epistemic_gap=True` with 0 PK/PD/DDI curation) from being falsely
  reported as `"full_curated"`.
"""

from __future__ import annotations

from app.data.mechanistic_tensor import get_mechanistic_tensor_index, infer_mechanistic_tensor
from app.data.pgx_confirmation_matrix import (
    _HIGH_PRIORITY_HEPATIC_INNS,
    _HIGH_PRIORITY_RENAL_INNS,
    _NTI_DOSE_SENSITIVE_INNS,
    get_gene_confirmation_spec,
)
from app.schemas import (
    DataConfidenceAssessment,
    DrugPosologyReference,
    DrugVigilanceSummary,
    GlobalConfidenceBand,
    GlobalPgxProfileStatus,
    MissingContextCue,
    NormalizedDrug,
    PatientProfileInput,
    PgxFinding,
    SourceHealthItem,
)


def classify_drug_data_coverage(drug: NormalizedDrug) -> str:
    """Honest per-drug coverage tier grounded in the unified mechanistic tensor.

    Sparse catalog drugs that lack direct PK, PD, and curated DDI curation (`epistemic_gap=True`
    and `curated_ddi_degree == 0`) are honestly tagged `"partial_live_only"` rather than `"full_curated"`.
    """
    if not drug.resolved:
        return "partial_live_only"
    tensors = get_mechanistic_tensor_index()
    t = tensors.get(drug.inn_en)
    if t is None:
        return "partial_live_only"
    if t.epistemic_layer == "E1_DIRECT":
        return "full_curated"
    if t.epistemic_layer == "E2_MECHANISTIC" and (
        t.has_direct_pk_data or t.has_direct_pd_data or t.curated_ddi_degree > 0 or not t.epistemic_gap
    ):
        return "full_curated"
    # Sparse E3 / heterogeneous *X drugs without direct PK/PD/DDI curation MUST declare partial coverage!
    return "partial_live_only"


def build_data_confidence_assessment(
    *,
    drug_summaries: list[DrugVigilanceSummary],
    active_drugs: list[NormalizedDrug],
    unresolved_inputs: list[str],
    posology_references: list[DrugPosologyReference],
    active_pgx_findings: list[PgxFinding],
    profile: PatientProfileInput,
    source_health: list[SourceHealthItem],
    knowledge_last_reviewed_iso: str,
) -> DataConfidenceAssessment:
    """Synthesize transparent global case data confidence (E1/E2/E3 layers + Posology + PGx origin + Context cues)."""
    curated_cnt = sum(1 for d in drug_summaries if d.data_coverage == "full_curated")
    partial_cnt = sum(1 for d in drug_summaries if d.data_coverage == "partial_live_only")
    unresolved_cnt = len(unresolved_inputs)
    total_entered = curated_cnt + partial_cnt + unresolved_cnt

    # Epistemic layer breakdown across all active drugs via Single-Source-of-Truth tensor
    e1_cnt = 0
    e2_cnt = 0
    e3_cnt = 0
    for d in active_drugs:
        t = infer_mechanistic_tensor(d.inn_en, formulation_code=d.confirmed_formulation)
        if t.epistemic_layer == "E1_DIRECT":
            e1_cnt += 1
        elif t.epistemic_layer == "E2_MECHANISTIC":
            e2_cnt += 1
        else:
            e3_cnt += 1
    e3_cnt += unresolved_cnt
    exploratory_active = e3_cnt > 0

    tier1_pos = sum(1 for p in posology_references if p.coverage_tier == "curated_v1")
    class_pos = sum(1 for p in posology_references if p.coverage_tier == "class_reference")

    # Classify PGx origin posture across all provided genotypes & findings
    has_confirmed = any(g.evidence_status == "clinical_confirmed" for g in profile.known_genotypes)
    has_raw = any(
        g.evidence_status == "exploratory_raw_unconfirmed" and g.assay_modality != "verbal_or_unknown"
        for g in profile.known_genotypes
    )
    has_verbal = any(g.assay_modality == "verbal_or_unknown" for g in profile.known_genotypes)
    unconfirmed_actionable_pgx = [
        p
        for p in active_pgx_findings
        if p.evidence_status == "exploratory_raw_unconfirmed"
        and p.recommended_action_code == "exploratory_confirm_in_clinical_lab"
    ]

    if has_confirmed and (has_raw or has_verbal):
        pgx_status: GlobalPgxProfileStatus = "mixed_confirmed_and_raw"
        pgx_pro = "PGx mixto: coexisten genes con informe clínico validado y señales exploratorias sin confirmar."
        pgx_lay = "Tienes resultados validados de laboratorio y también señales preliminares que conviene confirmar."
    elif has_confirmed:
        pgx_status = "clinical_confirmed_present"
        pgx_pro = "PGx con informe clínico validado cargado (Carril 1) en los genes declarados."
        pgx_lay = "Incluye resultados de laboratorio farmacogenético validados."
    elif has_raw:
        pgx_status = "exploratory_raw_present"
        pgx_pro = "PGx basado en archivo genómico crudo (Carril 2 · orientativo): requiere confirmación clínica dirigida."
        pgx_lay = "Incluye lectura preliminar de archivo de ADN crudo (pendiente de confirmación en laboratorio clínico)."
    elif has_verbal:
        pgx_status = "verbal_unverified_present"
        pgx_pro = "PGx referido verbalmente sin informe físico (Carril 2 · certeza baja): verificar informe original."
        pgx_lay = "El dato genético fue ingresado de memoria sin informe en mano; conviene confirmarlo."
    else:
        pgx_status = "population_only"
        pgx_pro = "Sin genotipo individual cargado: contexto PGx basado en frecuencias poblacionales CPIC (CC0)."
        pgx_lay = "Sin estudio genético personal cargado (se muestra orientación poblacional general)."

    # Actionable missing-context cues (max 3, clinically meaningful, zero spam)
    cues: list[MissingContextCue] = []
    if unresolved_cnt > 0:
        cues.append(
            MissingContextCue(
                cue_id="unresolved_drugs",
                field_hint="unresolved_drugs",
                impact_level="priority",
                label_pro_es=f"{unresolved_cnt} medicamento(s) sin identificar en catálogo",
                label_lay_es=f"Faltan por reconocer {unresolved_cnt} nombre(s) de tu lista",
                why_it_matters_es="No se pueden descartar interacciones ni duplicidades para medicamentos no reconocidos.",
            )
        )
    if unconfirmed_actionable_pgx:
        genes_txt = ", ".join(dict.fromkeys(p.gene for p in unconfirmed_actionable_pgx[:3]))
        cues.append(
            MissingContextCue(
                cue_id="pgx_confirmation",
                field_hint="pgx_confirmation",
                impact_level="priority",
                label_pro_es=f"Señal PGx sin confirmar ({genes_txt}): valorar prueba dirigida",
                label_lay_es=f"Señal genética preliminar ({genes_txt}) por confirmar con tu médico",
                why_it_matters_es="Los archivos crudos o recuerdos verbales pueden generar falsos positivos y no sustituyen laboratorio clínico.",
            )
        )
    active_inns = {d.inn_en for d in active_drugs}
    if profile.age_band == "0-17" and profile.weight_kg is None and active_drugs:
        cues.append(
            MissingContextCue(
                cue_id="pediatric_weight",
                field_hint="weight_kg",
                impact_level="priority",
                label_pro_es="Peso corporal (kg) no ingresado en paciente pediátrico",
                label_lay_es="Falta el peso en kilos del niño/adolescente",
                why_it_matters_es="En pediatría los topes seguros en mg/kg/día dependen directamente del peso actual.",
            )
        )
    if profile.renal_status == "unspecified" and (
        profile.age_band in ("65-79", "80+") or bool(active_inns & _HIGH_PRIORITY_RENAL_INNS)
    ):
        cues.append(
            MissingContextCue(
                cue_id="renal_unspecified",
                field_hint="renal_status",
                impact_level="moderate",
                label_pro_es="Función renal no verificada con fármacos renales o adulto mayor",
                label_lay_es="Función de los riñones marcada como «no verificada»",
                why_it_matters_es="Conocer si la función renal es normal o reducida cambia topes de dosis en varios fármacos de este esquema.",
            )
        )
    if profile.hepatic_status == "unspecified" and bool(active_inns & _HIGH_PRIORITY_HEPATIC_INNS):
        cues.append(
            MissingContextCue(
                cue_id="hepatic_unspecified",
                field_hint="hepatic_status",
                impact_level="moderate",
                label_pro_es="Función hepática no verificada con fármacos de metabolismo hepático",
                label_lay_es="Función del hígado marcada como «no verificada»",
                why_it_matters_es="La insuficiencia hepática modifica límites seguros en fármacos metabolizados por el hígado.",
            )
        )
    nti_without_dose = [d.inn_es for d in active_drugs if d.inn_en in _NTI_DOSE_SENSITIVE_INNS and not d.raw_dose_text]
    if nti_without_dose and len(cues) < 3:
        cues.append(
            MissingContextCue(
                cue_id="nti_missing_dose",
                field_hint="dose_text",
                impact_level="info",
                label_pro_es=f"Dosis inicial no declarada en fármaco(s) de estrecho margen ({', '.join(nti_without_dose[:2])})",
                label_lay_es=f"Falta indicar la dosis de {', '.join(nti_without_dose[:2])} (opcional)",
                why_it_matters_es="Indicar la dosis exacta permite verificar topes diarios y alertas posológicas al instante.",
            )
        )
    if e3_cnt > unresolved_cnt and len(cues) < 3:
        cues.append(
            MissingContextCue(
                cue_id="epistemic_e3_sparse",
                field_hint="epistemic_coverage",
                impact_level="info",
                label_pro_es=f"{e3_cnt - unresolved_cnt} fármaco(s) con perfil mecanístico parcial (Capa E3 · verificar ficha técnica)",
                label_lay_es="Algún medicamento tiene información más acotada en el catálogo: confírmalo en consulta",
                why_it_matters_es="La ausencia de alerta en moléculas con cobertura parcial (E3) no descarta interacciones raras: confirmar siempre ficha técnica oficial.",
            )
        )

    cues = cues[:3]

    # Global testing strategy summary when PGx findings exist
    unique_active_genes = list(dict.fromkeys(p.gene for p in active_pgx_findings if p.actionability_tier != "reference_only"))
    global_strategy: str | None = None
    if unconfirmed_actionable_pgx:
        if len(unique_active_genes) >= 2 and not all(g.startswith("HLA-") for g in unique_active_genes):
            global_strategy = (
                f"Estrategia confirmatoria sugerida: hay {len(unique_active_genes)} farmacogenes activos en el esquema "
                f"({', '.join(unique_active_genes[:4])}). Un panel PGx clínico multigen (con CNV de CYP2D6) "
                "+ tipificación HLA dirigida si aplica suele ser más rápido y económico que pruebas sueltas o un WGS."
            )
        else:
            p0 = unconfirmed_actionable_pgx[0]
            spec0 = get_gene_confirmation_spec(p0.gene)
            global_strategy = (
                f"Estrategia confirmatoria sugerida para {p0.gene}: priorizar prueba dirigida "
                f"({spec0.targeted_test_name_es} · TAT {spec0.typical_tat_es}) en lugar de un WGS."
            )
    elif len(unique_active_genes) >= 3 and pgx_status == "population_only":
        global_strategy = (
            f"Este esquema cruza {len(unique_active_genes)} farmacogenes CPIC ({', '.join(unique_active_genes[:4])}). "
            "Si el equipo clínico decide evaluar farmacogenética, un panel PGx clínico multigen acreditado es "
            "más costo-efectivo que solicitar pruebas aisladas o un WGS."
        )

    # Determine overall qualitative band (strictly deterministic, zero scores)
    if unresolved_cnt > 0 or len(drug_summaries) == 0:
        overall_band: GlobalConfidenceBand = "incomplete_blocking"
        head_pro = f"Certeza incompleta ({curated_cnt}/{total_entered} en Cubo · {unresolved_cnt} sin resolver)"
        head_lay = "Datos incompletos: faltan medicamentos por reconocer"
    elif has_raw or has_verbal or partial_cnt > 0:
        overall_band = "limited_unconfirmed_inputs"
        if has_raw or has_verbal:
            head_pro = f"Certeza limitada: PGx sin confirmar ({curated_cnt}/{total_entered} fármacos en Cubo)"
            head_lay = "Datos por confirmar: señal genética preliminar"
        else:
            head_pro = f"Certeza parcial ({curated_cnt}/{total_entered} cobertura completa · {partial_cnt} parcial/E3)"
            head_lay = "Cobertura parcial: algunos medicamentos requieren verificar ficha técnica"
    elif any(c.impact_level in ("priority", "moderate") for c in cues):
        overall_band = "moderate_context_gaps"
        head_pro = f"Certeza moderada ({curated_cnt}/{total_entered} en Cubo · faltan datos de contexto)"
        head_lay = "Buena base, pero faltan algunos datos de tu perfil"
    else:
        overall_band = "high_complete"
        head_pro = f"Certeza alta ({curated_cnt}/{total_entered} en Cubo curado · E1={e1_cnt} · E2={e2_cnt})"
        head_lay = "Calidad de datos: completa para esta revisión"

    live_or_cached = [s.source for s in source_health if s.status in ("live", "cached")]
    if live_or_cached:
        sources_summary = (
            f"Cubo curado local (rev. {knowledge_last_reviewed_iso}) + fuentes oficiales activas: "
            + ", ".join(live_or_cached[:3])
        )
    else:
        sources_summary = (
            f"Cubo curado local determinístico (CPIC CC0, FDA SPL, AEMPS/CIMA · rev. {knowledge_last_reviewed_iso})."
        )

    return DataConfidenceAssessment(
        overall_band=overall_band,
        headline_pro_es=head_pro,
        headline_lay_es=head_lay,
        cube_curated_count=curated_cnt,
        cube_partial_live_count=partial_cnt,
        cube_unresolved_count=unresolved_cnt,
        evidence_e1_count=e1_cnt,
        evidence_e2_mechanistic_count=e2_cnt,
        evidence_e3_exploratory_count=e3_cnt,
        exploratory_extrapolation_active=exploratory_active,
        posology_tier1_count=tier1_pos,
        posology_class_ref_count=class_pos,
        pgx_profile_status=pgx_status,
        pgx_status_summary_pro_es=pgx_pro,
        pgx_status_summary_lay_es=pgx_lay,
        missing_context_cues=cues,
        global_testing_strategy_es=global_strategy,
        official_sources_summary_es=sources_summary,
        knowledge_last_reviewed_iso=knowledge_last_reviewed_iso,
    )
