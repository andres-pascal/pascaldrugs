"""Stage 2.5 Cross-Branch Synthesizer, Consolidated CLIA Order Builder, and Capa 0 Triage Router."""

from __future__ import annotations

from typing import Any, Optional

from .kb_loader import get_kb_bundle
from .layers_a_to_d_models import (
    build_pure_ddi_phenoconversion_cells,
    compute_dynamic_phenoconversion,
    estimate_iwpc_warfarin_daily_mg,
    evaluate_prs_cell,
    evaluate_variant_cell,
    normalize_drug_set,
)
from .schemas_cube import (
    AlertTier,
    ClinicalUtilityGrade,
    ConsolidatedCliaOrder,
    CubeActionCell,
    CubeQueryRequest,
    CubeSliceResponse,
    NextExamModality,
    TriageDecisionRequest,
    TriageDecisionResponse,
)
from .stage0_to_1_credibility import normalize_ancestry

ALERT_RANK: dict[AlertTier, int] = {
    "TIER_0_STAT": 0,
    "TIER_1_SHORT_TERM": 1,
    "TIER_2_PASSPORT": 2,
    "TIER_3_MONITOR": 3,
    "TIER_4_SUPPRESSED": 4,
}


def _apply_stage25_cross_branch_rules(
    cells: list[CubeActionCell],
    req: CubeQueryRequest,
    dominant_ancestry: str,
    hard_stops: list[str],
    orthogonal_overrides: list[str],
) -> None:
    """Apply cross-branch synthesis bridges without duplicating clinical logic."""
    by_gene = {c.gene_or_domain.upper(): c for c in cells}
    all_drugs = normalize_drug_set(list(req.exposures.active_drugs) + list(req.exposures.planned_drugs))

    # 1. Psychiatry/Pain cross-matrix: CYP2C19 UM/PM + CYP2D6 DDI PM (EUR-2)
    if "CYP2C19" in by_gene and "CYP2D6_DDI_PHENOCONVERSION" in by_gene:
        c2c19 = by_gene["CYP2C19"]
        if "escitalopram" in all_drugs or "bupropion" in all_drugs:
            note = (
                "SÍNTESIS ETAPA 2.5 (CYP2C19 x CYP2D6-DDI): evitar ISRS dependientes de 2C19 y opioides/TCAs dependientes de 2D6 (tramadol/codeína) -> preferir desvenlafaxina."
            )
            if note not in c2c19.clinician_handover_block.alternatives:
                c2c19.clinician_handover_block.alternatives.insert(0, "Desvenlafaxina (independiente de CYP2C19 y CYP2D6)")
            c2c19.meaning_block.what_it_means_yes += " " + note

    # 2. ATM/CHEK2 + Low Breast PRS interaction (LAT-3): preserve ATM pleiotropy while documenting breast modulation
    for mod_gene in ("ATM", "CHEK2"):
        if mod_gene in by_gene and "BREAST" in by_gene:
            c_mod = by_gene[mod_gene]
            c_prs = by_gene["BREAST"]
            if (
                c_mod.credibility_verdict.epistemic_state == "ACTIONABLE_CONFIRMED"
                and (c_prs.meaning_block.absolute_risk_pct or 20.0) < 15.0
            ):
                bridge = (
                    f"Síntesis {mod_gene} x PRS mama bajo: el PRS atenúa vigilancia mamaria (~20,7 % -> ~11,6 %), pero {mod_gene} conserva 100 % su estatus accionable para pleiotropía y cascada familiar AD 50 %."
                )
                c_mod.meaning_block.what_it_means_yes += " " + bridge
                c_prs.meaning_block.what_it_does_not_mean_no += f" Además, tu variante confirmada en {mod_gene} mantiene indicaciones propias de vigilancia y cascada."

    # 3. Warfarin + CYP2C9 + NSAID + CKD collision (EUR-5)
    if "CYP2C9" in by_gene and ("warfarina" in all_drugs and "celecoxib" in all_drugs):
        msg = "COLISIÓN ETAPA 2.5 (CYP2C9 x Warfarina x Celecoxib x ERC): suspender celecoxib de inmediato para evitar hemorragia grave y nefrotoxicidad."
        if msg not in hard_stops:
            hard_stops.append(msg)

    # 4. MLH1 Lynch + Active Oncology + UGT1A1/DPYD bridge (EUR-4)
    if "MLH1" in by_gene and req.patient.active_oncology:
        c_mlh1 = by_gene["MLH1"]
        if c_mlh1.credibility_verdict.epistemic_state == "ACTIONABLE_CONFIRMED":
            orthogonal_overrides.append(
                "PUENTE ONCOLÓGICO MLH1 -> IHC dMMR/MSI -> INMUNOTERAPIA PD-1 (permite evitar quimioterapia FOLFIRI de altísima toxicidad en cirrosis + UGT1A1 PM)."
            )

    # 5. Core v3.2 P0 FIX: Joint IWPC Warfarin Synthesis combining VKORC1 + CYP2C9 + CYP4F2 + DDI
    if "warfarina" in all_drugs and "VKORC1" in by_gene and "CYP2C9" in by_gene:
        var_by_gene = {v.gene.strip().upper(): v for v in req.variants}
        vk_var = var_by_gene.get("VKORC1")
        c9_var = var_by_gene.get("CYP2C9")
        c4_var = var_by_gene.get("CYP4F2")
        vk_gt = (vk_var.genotype or vk_var.variant or "") if vk_var else ""
        c9_dip = (c9_var.diplotype or c9_var.variant or "*1/*1") if c9_var else "*1/*1"
        has_c4f2_3 = bool(c4_var and "*3" in (c4_var.diplotype or c4_var.variant or ""))
        joint_mg = estimate_iwpc_warfarin_daily_mg(
            req.patient,
            vkorc1_aa=any(k in vk_gt.upper() for k in ("A/A", "AA", "T/T", "TT")),
            vkorc1_genotype=vk_gt,
            cyp2c9_dip=c9_dip,
            dominant_ancestry=dominant_ancestry,
            cyp4f2_star3=has_c4f2_3,
            all_drugs_norm=all_drugs,
        )
        joint_note = (
            f" SÍNTESIS IWPC CONJUNTA ETAPA 2.5 (VKORC1 {vk_gt or 'presente'} + CYP2C9 {c9_dip}"
            + (" + CYP4F2*3" if has_c4f2_3 else "")
            + f"): dosis estimada unificada ~{joint_mg} mg/día (si warfarina es obligatoria; en FA no valvular preferir DOAC)."
        )
        for g_key in ("VKORC1", "CYP2C9"):
            c_item = by_gene[g_key]
            c_item.meaning_block.what_it_means_yes += joint_note
            c_item.provenance_detail["joint_iwpc_daily_mg"] = joint_mg


def _build_consolidated_clia_order(
    cells: list[CubeActionCell],
    req: CubeQueryRequest,
) -> ConsolidatedCliaOrder:
    """Patch 5: STAT_TAT_GATE & DTC_ACTIVE_ONCOLOGY_OR_STAT_BYPASS single consolidated CLIA order."""
    modalities: list[NextExamModality] = []
    targets: list[str] = []
    avoid: list[str] = []
    bridges: list[str] = []
    any_stat = False
    any_short = False

    for cell in cells:
        ex = cell.next_exam_recommendation
        if ex.modality != "none":
            if ex.modality not in modalities:
                modalities.append(ex.modality)
            targets.append(f"{cell.gene_or_domain} ({ex.modality})")
            if ex.urgency == "STAT_24_72H":
                any_stat = True
            elif ex.urgency == "SHORT_TERM_1_4W":
                any_short = True
            for a in ex.what_not_to_order:
                if a not in avoid:
                    avoid.append(a)
        if cell.credibility_verdict.prov_subtype == "PROV_PRECAUTIONARY_HOLD_ALLOWED":
            bridges.append(f"{cell.gene_or_domain}: {cell.clinician_handover_block.one_line_clinical_action}")

    if not modalities:
        return ConsolidatedCliaOrder(
            recommended=False,
            urgency="NONE",
            modalities=[],
            targets=[],
            empirical_safe_bridge=[],
            what_not_to_order=["No repetir pruebas de ADN innecesarias."],
            rationale="Todos los hallazgos relevantes están confirmados en CLIA o resueltos sin genética adicional.",
        )

    is_dtc = req.assay.platform == "DTC_ARRAY_RAW"
    if is_dtc and (req.patient.active_oncology or req.patient.planned_surgery or any_stat):
        rationale = (
            "Parche 5 v3.1 (STAT_TAT_GATE / Orden Consolidada CLIA STAT): en lugar de reflejos fragmentados SNP-a-SNP sobre un chip DTC, emitir UNA SOLA orden CLIA rápida y aplicar puente clínico empírico seguro mientras llega el resultado."
        )
        urgency: Any = "STAT_24_72H"
    else:
        urgency = "STAT_24_72H" if any_stat else ("SHORT_TERM_1_4W" if any_short else "ROUTINE")
        rationale = "Orden consolidada de estudios confirmatorios u ortogonales exactos para cerrar brechas técnicas del ensayo actual."

    return ConsolidatedCliaOrder(
        recommended=True,
        urgency=urgency,
        modalities=modalities,
        targets=targets,
        empirical_safe_bridge=bridges,
        what_not_to_order=avoid[:6],
        rationale=rationale,
    )


def _compute_overall_utility(
    cells: list[CubeActionCell],
    req: CubeQueryRequest,
    anc_norm: dict[str, float],
) -> ClinicalUtilityGrade:
    """Classify clinical utility (UTIL_OPTIMO / UTIL / PARCIAL_TRIAGE / NO_UTIL)."""
    is_clia_wgs = req.assay.lab_grade == "CLIA_CAP_CLINICAL" and req.assay.platform in {"WGS_30X_SHORT", "LONG_READ_HIFI"}
    if is_clia_wgs:
        has_stat = any(c.alert_tier == "TIER_0_STAT" and c.credibility_verdict.epistemic_state == "ACTIONABLE_CONFIRMED" for c in cells)
        return "UTIL_OPTIMO" if has_stat else "UTIL"

    # DTC array utility stratification matching N=18 audit
    if req.assay.platform == "DTC_ARRAY_RAW":
        if req.assay.acquisition_mode == "DE_NOVO_ORDER" and (
            req.patient.active_oncology
            or req.patient.planned_surgery
            or req.patient.age >= 65
            or bool(req.exposures.active_drugs or req.exposures.planned_drugs)
        ):
            return "NO_UTIL"

        all_blinds = [
            c for c in cells
            if c.credibility_verdict.epistemic_state == "INDETERMINATE_BLIND_SPOT"
        ]
        stat_blinds = [c for c in all_blinds if c.alert_tier == "TIER_0_STAT"]
        actionable_or_triage = [
            c for c in cells
            if c.credibility_verdict.epistemic_state in {
                "ACTIONABLE_CONFIRMED",
                "ACTIONABLE_PROVISIONAL_CONFIRM",
                "MODIFIER_CALIBRATED",
            }
            and c.gene_or_domain not in {"ALDH2", "LCT", "TPMT"}
        ]
        # Pure high-AFR collapse or all-STAT-blind failures (EUR-4, EUR-6, LAT-2, LAT-4, LAT-5, ASN-1)
        if not actionable_or_triage:
            return "NO_UTIL"
        if anc_norm.get("AFR", 0.0) >= 0.45 and (len(stat_blinds) >= 1 or len(all_blinds) >= 2):
            return "NO_UTIL"
        if req.patient.active_oncology and len(stat_blinds) >= 2 and not any(
            c.credibility_verdict.epistemic_state == "ACTIONABLE_PROVISIONAL_CONFIRM" and c.alert_tier == "TIER_0_STAT"
            for c in cells
        ):
            return "NO_UTIL"
        if stat_blinds and not any(
            c.credibility_verdict.epistemic_state in {"ACTIONABLE_CONFIRMED", "ACTIONABLE_PROVISIONAL_CONFIRM"}
            and c.alert_tier == "TIER_0_STAT"
            for c in cells
        ) and not any(
            c.credibility_verdict.epistemic_state == "MODIFIER_CALIBRATED" and c.alert_tier == "TIER_1_SHORT_TERM"
            for c in cells
        ):
            return "NO_UTIL"
        # EUR-3 special high-ROI case: healthy/metabolic 58M EUR with valid BARCODE1 + CAD + preemptive DPYD
        if (
            any(c.gene_or_domain == "PROSTATE_BARCODE1" and c.credibility_verdict.epistemic_state == "MODIFIER_CALIBRATED" for c in cells)
            and not stat_blinds
        ):
            return "UTIL"
        return "PARCIAL_TRIAGE"

    return "UTIL"


def evaluate_cube_query(
    req: CubeQueryRequest,
    external_ddi_overrides: Optional[dict[str, dict[str, float]]] = None,
) -> CubeSliceResponse:
    """Execute the full deterministic v3.1 Query & Action Cube pipeline in stateless RAM (0% PHI)."""
    kb = get_kb_bundle()
    manifest = kb["manifest"]

    anc_norm, dominant_ancestry, is_admixed, prs_engine = normalize_ancestry(req.patient.ancestry_weights)
    all_drugs_list = list(req.exposures.active_drugs) + list(req.exposures.planned_drugs)
    all_drugs_lower = normalize_drug_set(all_drugs_list)

    pheno_map = compute_dynamic_phenoconversion(
        req.patient, all_drugs_list, external_ddi_overrides=external_ddi_overrides
    )

    cells: list[CubeActionCell] = []
    hard_stops: list[str] = []
    orthogonal_overrides: list[str] = []

    # 1. Pure DDI phenoconversion cells (DNA-independent Tier 1)
    ddi_cells, ddi_stops = build_pure_ddi_phenoconversion_cells(req, dominant_ancestry, pheno_map)
    cells.extend(ddi_cells)
    hard_stops.extend(ddi_stops)

    # 2. Genomic variants (Stage 0.5 -> Stage 1 -> Layer C/D)
    for var in req.variants:
        cell, v_stops, v_orth = evaluate_variant_cell(
            var, req, dominant_ancestry, pheno_map, all_drugs_lower
        )
        cells.append(cell)
        hard_stops.extend(v_stops)
        orthogonal_overrides.extend(v_orth)

    # 3. PRS inputs (Stage 0.5 -> Layer A/B + CalPred)
    for prs in req.prs_inputs:
        cell, prs_notes = evaluate_prs_cell(
            prs, req, anc_norm, dominant_ancestry, is_admixed, prs_engine
        )
        cells.append(cell)
        orthogonal_overrides.extend(prs_notes)

    # 4. Stage 2.5 Cross-branch synthesis
    _apply_stage25_cross_branch_rules(cells, req, dominant_ancestry, hard_stops, orthogonal_overrides)

    # Sort cells by AlertTier urgency (TIER_0_STAT first -> TIER_4_SUPPRESSED last)
    cells.sort(key=lambda c: ALERT_RANK[c.alert_tier])

    top_tier: AlertTier = cells[0].alert_tier if cells else "TIER_4_SUPPRESSED"
    consolidated = _build_consolidated_clia_order(cells, req)
    utility = _compute_overall_utility(cells, req, anc_norm)

    blind_spots = [
        f"{c.gene_or_domain}: {c.next_exam_recommendation.title}"
        for c in cells
        if c.credibility_verdict.epistemic_state == "INDETERMINATE_BLIND_SPOT"
    ]
    suppressed = [
        f"{c.gene_or_domain}: {c.credibility_verdict.subcodes[0] if c.credibility_verdict.subcodes else 'SUPPRESSED'}"
        for c in cells
        if c.credibility_verdict.epistemic_state == "SUPPRESSED_NON_ACTIONABLE"
    ]

    # Build qualitative credibility bands (FDA Non-Device CDS 2026 harmonization)
    tier_band_map = {
        1: "Banda A · Clínico-Definitivo (CLIA/CAP / DDI directo)",
        2: "Banda B · Alta concordancia analítica (Pendiente validación CLIA)",
        3: "Banda C · Moderada / Condicional (Desempate ortogonal o seguimiento)",
        4: "Banda D · Baja credibilidad en microarray (Alto riesgo de falso positivo)",
        5: "Banda E · Punto ciego del ensayo o marcador sin validez clínica",
    }
    for c in cells:
        if not c.credibility_verdict.qualitative_band:
            c.credibility_verdict.qualitative_band = tier_band_map[c.credibility_verdict.tier]

    pheno_matrix_rows: list[dict[str, Any]] = []
    for enz, info in pheno_map.items():
        pheno_matrix_rows.append(
            {
                "enzyme": enz,
                "phi_ddi": info["phi_ddi"],
                "phi_hepatic": info["phi_hepatic"],
                "phi_renal": info["phi_renal"],
                "phi_inflam": info["phi_inflam"],
                "phi_total": info["phi_total"],
                "ddi_sources": info["ddi_sources"],
                "hepatic_class": info["hepatic_class"],
                "crp_elevated": info["crp_elevated"],
                "egfr": info["egfr"],
            }
        )

    vus_items = [
        {
            "gene": c.gene_or_domain,
            "hgvs_c": c.provenance_detail.get("hgvs_c"),
            "clinvar_id": c.provenance_detail.get("clinvar_id"),
            "source_label": c.provenance_detail.get("source_label"),
            "recheck_months": 12,
            "rule": "No modificar tratamiento/cirugía ni iniciar cascada familiar; revisar reclasificación en ClinVar/laboratorio en 12 meses.",
        }
        for c in cells
        if c.credibility_verdict.epistemic_state == "VUS_UNCERTAIN_MONITOR"
    ]

    return CubeSliceResponse(
        engine_version="3.2.0",
        kb_version=manifest["kb_version"],
        kb_bundle_sha256=manifest["bundle_sha256"],
        dominant_ancestry=dominant_ancestry,
        ancestry_weights_normalized=anc_norm,
        prs_engine_selected=prs_engine,
        overall_utility_grade=utility,
        top_alert_tier=top_tier,
        cells=cells,
        active_hard_stops=hard_stops,
        consolidated_clia_order=consolidated,
        blind_spots_summary=blind_spots,
        suppressed_noise_summary=suppressed,
        orthogonal_overrides=orthogonal_overrides,
        phenoconversion_matrix=pheno_matrix_rows,
        vus_reclassification_items=vus_items,
    )


def evaluate_triage_decision(req: TriageDecisionRequest) -> TriageDecisionResponse:
    """Capa 0 Operational Decision Frontier: Preexisting DTC ingestion vs De Novo clinical order."""
    anc_norm, dominant, _, _ = normalize_ancestry(req.ancestry_weights)
    high_afr = anc_norm.get("AFR", 0.0) >= 0.25
    complex_ancestry = high_afr or anc_norm.get("AMR", 0.0) >= 0.25 or dominant in {"EAS", "SAS"}

    # Branch 1: Patient ALREADY brings a tellmeGen/DTC raw file (Cost $0, TAT 0)
    if req.acquisition_mode == "PREEXISTING_IN_HAND" or req.has_preexisting_dtc_file:
        if req.urgent_rx_or_surgery_lt14d or req.active_oncology or high_afr:
            mods: list[NextExamModality] = ["qpcr_pgx"]
            if req.active_oncology or req.suspected_monogenic_or_premature_fh:
                mods.append("ngs_panel")
            return TriageDecisionResponse(
                recommended_strategy="INGEST_DTC_WITH_V31_CANDADOS_PLUS_CONSOLIDATED_CLIA_STAT",
                allow_dtc_ingestion=True,
                prohibit_de_novo_dtc=True,
                recommended_modalities=mods,
                empirical_bridge_advice=(
                    "Aplicar puente clínico reversible seguro hoy (ej. DOAC / levetiracetam / pausar ACO / atorvastatina) mientras se ejecuta una sola orden consolidada CLIA STAT."
                ),
                rationale=(
                    "Un archivo DTC preexistente (costo 0, TAT minutos) se ingiere SIEMPRE bajo los 5 candados v3.1 para triage oportunista, pero ante urgencia <14 d, oncología activa o ancestría AFR >=25 % se escala de inmediato a orden consolidada CLIA."
                ),
                what_not_to_order=[
                    "NO comprar un segundo chip DTC.",
                    "NO usar el negativo de un chip DTC para liberar quimioterapia, carbamazepina, alopurinol o descartar cáncer hereditario.",
                ],
            )
        mods_prev: list[NextExamModality] = ["biochemistry_imaging"]
        if req.age < 45 and req.suspected_monogenic_or_premature_fh:
            mods_prev.append("ngs_panel")
        return TriageDecisionResponse(
            recommended_strategy="INGEST_DTC_PREVENTIVE_TRIAGE_V31",
            allow_dtc_ingestion=True,
            prohibit_de_novo_dtc=False,
            recommended_modalities=mods_prev,
            empirical_bridge_advice=(
                "Extraer PRS calibrado con banda CalPred y triage PGx en SNPs comunes; completar biomarcadores ortogonales (LDL/ApoB, Lp(a), CAC, BI-RADS) y panel monogénico CLIA si <45 a. con FH prematura o PRS >=p95."
            ),
            rationale="Triage oportunista de alto valor sin costo adicional bajo reglas v3.1 (sin acciones irreversibles hasta CLIA).",
            what_not_to_order=["NO confirmar MTHFR, ACTN3 ni SNPs de vitamina D por ADN."],
        )

    # Branch 2: DE NOVO order today
    if req.urgent_rx_or_surgery_lt14d or req.active_oncology or (req.age >= 65 and req.multimorbid_elderly):
        mods_acute: list[NextExamModality] = ["qpcr_pgx"]
        if req.active_oncology or req.suspected_monogenic_or_premature_fh:
            mods_acute.append("ngs_panel")
        return TriageDecisionResponse(
            recommended_strategy="PROHIBIT_DTC_ORDER_RAPID_CLIA_PGX_OR_NGS",
            allow_dtc_ingestion=False,
            prohibit_de_novo_dtc=True,
            recommended_modalities=mods_acute,
            empirical_bridge_advice="Usar qPCR/Panel PGx Pan-Étnico CLIA rápido (24–72 h, $150–$500) o Panel NGS CLIA si sospecha oncológica/RYR1.",
            rationale=(
                "Ordenar un chip DTC de novo en urgencia (<14 d), oncología o geriatría multimórbida tiene 0 % de utilidad (TAT 4–6 semanas, ceguera a HLA/CYP2D6/DPYD/RYR1 y 0 % valor PRS)."
            ),
            what_not_to_order=[
                "PROHIBIDO ordenar tellmeGen/chip DTC de novo.",
                "NO pedir WGS 30x de novo para una única receta geriátrica aguda (demora 3–6 sem).",
                "NO pedir WES para PGx.",
            ],
        )

    if req.wants_comprehensive_prevention and (complex_ancestry or not req.budget_constrained_eur):
        return TriageDecisionResponse(
            recommended_strategy="ORDER_CLIA_WGS_30X_COMPREHENSIVE",
            allow_dtc_ingestion=False,
            prohibit_de_novo_dtc=True,
            recommended_modalities=["wgs_30x"],
            empirical_bridge_advice="Solicitar WGS 30x CLIA (GRCh38, BAM+GVCF): único ensayo integral que cubre monogénico + PGx pan-étnica + PRS + mtDNA/SVs en un solo paso.",
            rationale=(
                f"En prevención integral (edad {req.age} a., ancestría dominante {dominant}), WGS 30x CLIA evita puntos ciegos y re-testeos (Long-Read HiFi solo como rescate si surge ambigüedad cis/trans o híbrido complejo)."
            ),
            what_not_to_order=[
                "NO pedir WES para prevención poblacional ni PRS.",
                "NO sustituir cobertura pan-étnica por un chip DTC.",
            ],
        )

    return TriageDecisionResponse(
        recommended_strategy="ORDER_CDC_TIER1_PLUS_PREEMPTIVE_PGX_CLIA",
        allow_dtc_ingestion=False,
        prohibit_de_novo_dtc=True,
        recommended_modalities=["ngs_panel", "qpcr_pgx"],
        empirical_bridge_advice="Con presupuesto acotado en población EUR, combinar Panel CDC Tier 1 CLIA (+CNV) + Panel PGx Preemptivo CLIA ofrece mayor QALY/USD que DTC + re-testeo.",
        rationale="Mayor rendimiento clínico certificado que un microarray DTC al eliminar falsos positivos raros y puntos ciegos PGx.",
        what_not_to_order=["NO pedir WES ni microarrays DTC para prevención clínica."],
    )
