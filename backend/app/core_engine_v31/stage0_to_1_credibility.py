"""Stage 0, Stage 0.5 (Pre-QC Blacklists & Overrides) and Stage 1 (Credibility & Next-Exam Router)."""

from __future__ import annotations

import re
from typing import Any, Literal, Optional

from .kb_loader import get_kb_bundle
from .schemas_cube import (
    AssayInput,
    CredibilityVerdict,
    EpistemicState,
    GenomicVariantInput,
    NextExamModality,
    NextExamRecommendation,
    PatientContextInput,
    ProvSubtype,
)

SUPPORTED_ANCESTRIES = ("EUR", "AMR", "AFR", "EAS", "SAS", "MENA")


def normalize_ancestry(
    weights: dict[str, float],
) -> tuple[dict[str, float], str, bool, str]:
    """Normalize 6-ancestry weights and route to GAUDI/PROSPER/GPSMult."""
    kb = get_kb_bundle()["prs_calpred_v31"]
    cleaned: dict[str, float] = {a: 0.0 for a in SUPPORTED_ANCESTRIES}
    for k, v in (weights or {}).items():
        key = k.strip().upper()
        if key in cleaned and v > 0:
            cleaned[key] += float(v)
    total = sum(cleaned.values())
    if total <= 0.0:
        cleaned["EUR"] = 1.0
        total = 1.0
    norm = {k: round(v / total, 4) for k, v in cleaned.items()}
    dominant = max(norm, key=lambda k: norm[k])

    sorted_vals = sorted(norm.values(), reverse=True)
    second_prop = sorted_vals[1] if len(sorted_vals) > 1 else 0.0
    routing_cfg = kb["prs_engine_routing"]
    is_admixed = (
        second_prop >= routing_cfg["admixed_threshold_min_secondary"]
        and (norm["AMR"] >= 0.10 or norm["AFR"] >= 0.10)
    )
    if is_admixed:
        prs_engine = routing_cfg["admixed_engine"]
    else:
        prs_engine = routing_cfg["continental_engine"].get(dominant, "PROSPER / GPSMult")
    return norm, dominant, is_admixed, prs_engine


def _compact_token(text: str) -> str:
    """Normalize gene/variant tokens for B-09 exact matching (removes spaces, underscores, hyphens, dots)."""
    return (
        text.strip()
        .upper()
        .replace(" ", "")
        .replace("_", "")
        .replace("-", "")
        .replace(".", "")
        .replace(":", "")
    )


def check_stage05_blacklist(marker_key: str) -> Optional[dict[str, Any]]:
    """Stage 0.5 executes BEFORE Stage 1 QC: exact-match only (never prefix-match ACE->ACE2!)."""
    kb = get_kb_bundle()["blacklists_noise_v31"]["suppressed_markers"]
    norm = marker_key.strip().upper()
    norm_u = norm.replace("-", "_")
    if norm in kb:
        return {"marker": norm, **kb[norm]}
    if norm_u in kb:
        return {"marker": norm_u, **kb[norm_u]}
    return None


def check_stage05_drug_gene_pair(gene: str, all_drugs_norm: set[str]) -> Optional[dict[str, Any]]:
    """Return CPIC Level C drug-gene suppression note without blocking the entire Level A gene."""
    pairs = get_kb_bundle()["blacklists_noise_v31"].get("suppressed_drug_gene_pairs", {})
    g = gene.strip().upper()
    for drug in all_drugs_norm:
        key = f"{g}::{drug}"
        if key in pairs:
            return {"pair": key, "drug": drug, **pairs[key]}
    return None


def check_established_disease_override(
    domain: str, patient: PatientContextInput
) -> tuple[bool, str]:
    """Fine ESTABLISHED_DISEASE_OVERRIDE(disease_D) with PRECLINICAL_EARLY exemption (Patch 8)."""
    prs_kb = get_kb_bundle()["prs_calpred_v31"]["domains"]
    dom_cfg = prs_kb.get(domain.upper(), {})
    blocking = {d.upper() for d in dom_cfg.get("established_diagnoses_blocking", [])}
    patient_dx = {d.upper() for d in patient.established_diagnoses}
    preclinical = {s.upper() for s in patient.preclinical_early_states}

    # Patch 8: Explicitly exempt early preclinical states (CKD Stage 1-2/proteinuria, prediabetes for CAD)
    if domain.upper() == "CKD":
        exempt_early = {s.upper() for s in dom_cfg.get("exempt_preclinical_early_states", [])}
        if (patient_dx & blocking):
            return True, "ESTABLISHED_ADVANCED_CKD_OVERRIDE"
        if preclinical & exempt_early:
            return False, "PRECLINICAL_EARLY_CKD_EXEMPT"

    if domain.upper() == "CAD":
        if patient_dx & blocking:
            return True, "ESTABLISHED_CAD_OVERRIDE"
        if "PREDIABETES" in preclinical or "PREDBT" in preclinical:
            return False, "PRECLINICAL_PREDIABETES_CAD_EXEMPT"

    if patient_dx & blocking:
        return True, f"ESTABLISHED_{domain.upper()}_OVERRIDE"
    return False, ""


def make_next_exam(
    modality: NextExamModality,
    urgency: Literal["STAT_24_72H", "SHORT_TERM_1_4W", "ROUTINE", "NONE"],
    rationale: str,
    extra_avoid: Optional[list[str]] = None,
) -> NextExamRecommendation:
    catalog = get_kb_bundle()["assay_manifests_qc_v31"]["next_exam_catalog"]
    item = catalog[modality]
    avoid = list(item.get("avoid_list", []))
    if extra_avoid:
        for msg in extra_avoid:
            if msg not in avoid:
                avoid.append(msg)
    return NextExamRecommendation(
        modality=modality,
        title=item["title"],
        urgency=urgency,
        cost_usd=item["cost_usd"],
        tat=item["tat"],
        rationale=rationale,
        what_not_to_order=avoid,
    )


def _lookup_af_pop_matched(
    variant_key: str,
    dominant_ancestry: str,
    supplied_af_pop: Optional[float],
    supplied_af_global: Optional[float],
    rsid: Optional[str] = None,
) -> float:
    """Patch 4 + B-09: Normalized token & rsID lookup for ancestry-matched Bayesian PPV."""
    if supplied_af_pop is not None:
        return float(supplied_af_pop)
    overrides = get_kb_bundle()["assay_manifests_qc_v31"]["af_pop_matched_thresholds"][
        "pop_matched_overrides"
    ]
    if rsid:
        rs_clean = rsid.strip().lower()
        for k, pop_map in overrides.items():
            if k.lower() == rs_clean and dominant_ancestry in pop_map:
                return float(pop_map[dominant_ancestry])
    compact_v = _compact_token(variant_key)
    for k, pop_map in overrides.items():
        compact_k = _compact_token(k)
        if compact_k and (compact_k in compact_v or k.upper() in variant_key.upper()):
            if dominant_ancestry in pop_map:
                return float(pop_map[dominant_ancestry])
    if supplied_af_global is not None:
        return float(supplied_af_global)
    return 0.05


def _infer_variant_token(v: GenomicVariantInput) -> str:
    parts = [v.gene.strip(), v.variant.strip(), (v.diplotype or "").strip()]
    return " ".join(p for p in parts if p)


def _is_reversible_precautionary_gene(gene: str, patient: PatientContextInput, active_or_planned_drugs: set[str]) -> bool:
    g = gene.upper()
    if g in {"F5", "F2", "MT-RNR1", "RYR1", "CACNA1S", "BCHE", "NUDT15", "TPMT", "HFE", "ALDH2", "ADH1B", "LCT", "HLA-DQ2", "HLA-DQ8"}:
        return True
    if g in {"VKORC1", "CYP2C9", "CYP2C19", "CYP4F2", "CYP2B6", "NAT2", "CYP3A4", "SLCO1B1", "ABCG2", "G6PD", "APOE"}:
        return True
    if g == "UGT1A1":
        # *6/*6 on chip reaches PM floor; avoid blind full dose, confirm CLIA before chemo final dosing
        return False
    return False


def _get_all_rare_monogenic_genes() -> set[str]:
    """Load ALL 84 ACMG SF v3.3 genes (except common HFE) + indication non-ACMG + moderate penetrance."""
    acmg_kb = get_kb_bundle()["acmg_monogenic_v31"]
    genes = set(acmg_kb.get("high_penetrance_acmg_sf_v33", {}).keys())
    genes.discard("HFE")
    genes |= set(acmg_kb.get("indication_based_non_acmg_cancer", {}).keys())
    genes |= set(acmg_kb.get("moderate_penetrance_pleiotropy_buffer", {}).keys())
    return genes


def evaluate_variant_credibility(
    v: GenomicVariantInput,
    assay: AssayInput,
    patient: PatientContextInput,
    dominant_ancestry: str,
    all_drugs_lower: set[str],
) -> tuple[CredibilityVerdict, NextExamRecommendation]:
    """Stage 1 QC + 5-Tier Post-Test Credibility + Exact Confirmatory Exam Router."""
    kb = get_kb_bundle()["assay_manifests_qc_v31"]
    tiers = kb["credibility_tiers"]
    gsa = kb["dtc_gsa_v3_probe_coverage"]
    gene_up = v.gene.strip().upper()
    token = _infer_variant_token(v)
    token_up = token.upper()
    custom_up = {c.upper() for c in assay.manifest_custom_probes}
    is_clia = assay.lab_grade == "CLIA_CAP_CLINICAL"
    is_dtc = assay.platform == "DTC_ARRAY_RAW"
    is_wes = assay.platform == "WES"
    is_long_read = assay.platform == "LONG_READ_HIFI" or assay.has_physical_phasing

    # 1. WES blind spots (B-09: normalized per-allele token matching catches *1/*17, *1/*22, HapB3, *28!)
    if is_wes:
        wes_blind_compact = {_compact_token(x) for x in gsa["blind_loci_on_wes"]}
        token_compact = _compact_token(token)
        gene_compact = _compact_token(gene_up)
        allele_tokens = {token_compact, gene_compact}
        for raw_part in (v.variant or "", v.diplotype or "", v.genotype or "", v.rsid or ""):
            for piece in re.split(r"[/|+,\s]+", raw_part.strip()):
                cp = _compact_token(piece)
                if cp:
                    allele_tokens.add(cp)
                    allele_tokens.add(gene_compact + cp)
        if any(
            b and (b in allele_tokens or any(b in at for at in allele_tokens))
            for b in wes_blind_compact
        ):
            return (
                CredibilityVerdict(
                    tier=5,
                    score_0_100=5,
                    label=tiers["5"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement="WES no cubre variantes intrónicas/promotoras ni CNVs complejas de PGx.",
                    npv_statement="Sensibilidad nula en este locus sobre WES.",
                    declared_limits=[
                        "WES captura exones codificantes y es ciego a CYP2C19*17, VKORC1, CYP3A5*3, CYP3A4*22, UGT1A1*28, DPYD HapB3 y CNV de CYP2D6."
                    ],
                    subcodes=["WES_INTRONIC_OR_CNV_BLIND_SPOT"],
                ),
                make_next_exam(
                    "qpcr_pgx",
                    "STAT_24_72H" if all_drugs_lower else "ROUTINE",
                    f"WES es ciego a {token}; ordenar Panel PGx Pan-Étnico CLIA rápido (o WGS 30x CLIA si se busca cobertura integral).",
                ),
            )

    # 1b. B-08: Explicit DTC Strand / Replicate Probe / Illumina A/B QC blocks from local parser
    qc_set = {f.upper() for f in (v.qc_flags or [])}
    strand_blocked = (
        (v.strand_status or "").upper() in {"STRAND_AMBIGUOUS_BLOCKED", "STRAND_FLIP_SUSPECTED_RARE_HOM"}
        or bool(qc_set & {
            "REPLICATE_PROBE_DISCORDANT",
            "ILLUMINA_AB_CODING_BLOCKED",
            "MIXED_STRAND_PALINDROMIC_BLOCKED",
            "STRAND_FLIP_SUSPECTED_RARE_HOM",
        })
    )
    if is_dtc and strand_blocked:
        return (
            CredibilityVerdict(
                tier=5,
                score_0_100=6,
                label=tiers["5"]["label"],
                epistemic_state="INDETERMINATE_BLIND_SPOT",
                prov_subtype="NONE",
                ppv_statement=f"Llamada DTC en {token} bloqueada por QC bioinformático (discordancia de sondas o ambigüedad/inversión de hebra).",
                npv_statement="No utilizable para confirmar ni descartar este marcador.",
                declared_limits=[f"Guardia de QC/hebra Core v3.2 activada ({', '.join(sorted(qc_set)) or v.strand_status})."],
                subcodes=sorted(qc_set) or ["DTC_STRAND_OR_PROBE_QC_BLOCKED"],
            ),
            make_next_exam(
                "qpcr_pgx" if gene_up not in _get_all_rare_monogenic_genes() else "ngs_panel",
                "STAT_24_72H" if all_drugs_lower else "SHORT_TERM_1_4W",
                f"Confirmar {token} en ensayo clínico CLIA para resolver discordancia de sonda o hebra del archivo DTC.",
            ),
        )

    # 1c. LCT non-EUR DTC blind spot (EUR -13910 probe misses AFR/MENA lactase persistence alleles)
    if is_dtc and gene_up == "LCT" and dominant_ancestry in {"AFR", "MENA"} and (v.rsid or "").lower() in {"", "rs4988235"}:
        return (
            CredibilityVerdict(
                tier=5,
                score_0_100=10,
                label=tiers["5"]["label"],
                epistemic_state="INDETERMINATE_BLIND_SPOT",
                prov_subtype="NONE",
                ppv_statement="La sonda europea LCT -13910 (rs4988235) no cubre los alelos de persistencia de lactasa de África/Medio Oriente (-14010, -13915, -13907).",
                npv_statement="No permite inferir tolerancia a la lactosa en ancestría AFR/MENA desde un chip DTC estándar.",
                declared_limits=["LCT pan-étnico: en AFR/MENA existen variantes de persistencia distintas a -13910; guiar por tolerancia clínica."],
                subcodes=["LCT_NON_EUR_ALLELES_UNPROBED_ON_DTC"],
            ),
            make_next_exam(
                "none",
                "NONE",
                "No requiere pruebas de ADN adicionales: guiar tolerancia a la lactosa por síntomas clínicos y prueba de hidrógeno espirado si fuera necesario.",
            ),
        )

    # 2. Patch 1: Asymmetric MT-RNR1 rule on DTC Array
    if gene_up == "MT-RNR1" and is_dtc:
        if v.is_negative_report or (v.homoplasmic_alt is False):
            return (
                CredibilityVerdict(
                    tier=5,
                    score_0_100=8,
                    label=tiers["5"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement="No aplica (llamada negativa en chip).",
                    npv_statement="Chip DTC es ciego a heteroplasmia mitocondrial (<35 % VAF); negativo NO descarta riesgo.",
                    declared_limits=[
                        "Regla asimétrica MT-RNR1 v3.1: 0/0 en microarray NO excluye heteroplasmia m.1555A>G/m.1494C>T."
                    ],
                    subcodes=["MT_RNR1_DTC_HETEROPLASMY_BLIND"],
                ),
                make_next_exam(
                    "qpcr_pgx",
                    "ROUTINE",
                    "Si se planifican aminoglucósidos, confirmar MT-RNR1 por qPCR/POC CLIA o WGS 30x con caller mitocondrial.",
                ),
            )
        if v.homoplasmic_alt or (
            v.genotype and any(tok in v.genotype.upper() for tok in ("G", "ALT", "1555", "POS"))
        ):
            return (
                CredibilityVerdict(
                    tier=2,
                    score_0_100=82,
                    label=tiers["2"]["label"],
                    epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                    prov_subtype="PROV_PRECAUTIONARY_HOLD_ALLOWED",
                    ppv_statement="Llamada directa homoplásmica m.1555A>G en chip tiene alta probabilidad real.",
                    npv_statement="No descarta heteroplasmia en familiares no testeados.",
                    declared_limits=[
                        "Parche 1 v3.1 (Asimetría MT-RNR1): se permite evitar aminoglucósidos preventivamente hoy y confirmar en CLIA (sin retrasar 1.ª dosis vital en sepsis)."
                    ],
                    subcodes=["MT_RNR1_HOMOPLASMIC_ALT_PROV", "NON_CLIA_PROV_CAP"],
                ),
                make_next_exam(
                    "qpcr_pgx",
                    "SHORT_TERM_1_4W",
                    "Confirmar MT-RNR1 m.1555A>G en laboratorio CLIA para pasaporte definitivo y cascada por línea materna.",
                ),
            )

    # 3. Patch 2: Per-variant QC on mixed non-pseudogene UGT1A1 on DTC Array
    if gene_up == "UGT1A1" and is_dtc:
        dip = (v.diplotype or v.variant or "").upper()
        if "*6/*6" in dip:
            return (
                CredibilityVerdict(
                    tier=2,
                    score_0_100=84,
                    label=tiers["2"]["label"],
                    epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                    prov_subtype="PROV_NO_IRREVERSIBLE_ACTION",
                    ppv_statement="rs4148323 (UGT1A1*6) es un SNP común en EAS (~16 % MAF) sondado directo en GSA v3 (>99 % concordancia analítica).",
                    npv_statement="El chip sigue siendo ciego al STR UGT1A1*28.",
                    declared_limits=[
                        "Parche 2 v3.1 (QC por variante UGT1A1): *6/*6 directo ya alcanza piso de Metabolizador Pobre (DPWG/PMDA irinotecán 70 %), pero requiere confirmación CLIA STAT antes de cerrar dosis oncológica."
                    ],
                    subcodes=["UGT1A1_STAR6_DIRECT_PM_FLOOR", "UGT1A1_STAR28_STR_BLIND", "NON_CLIA_PROV_CAP"],
                ),
                make_next_exam(
                    "qpcr_pgx",
                    "STAT_24_72H" if ("irinotecan" in all_drugs_lower or patient.active_oncology) else "SHORT_TERM_1_4W",
                    "Confirmar UGT1A1 (*6 + *28 STR) en panel PGx CLIA rápido (24–72 h) antes de iniciar irinotecán.",
                ),
            )
        if "*1/*6" in dip or "*6" in dip and "*28" not in dip:
            return (
                CredibilityVerdict(
                    tier=3,
                    score_0_100=65,
                    label=tiers["3"]["label"],
                    epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                    prov_subtype="PROV_NO_IRREVERSIBLE_ACTION",
                    ppv_statement="UGT1A1*6 heterocigoto medido directo: al menos Metabolizador Intermedio.",
                    npv_statement="Ciego a UGT1A1*28 STR: no descarta heterocigoto compuesto *6/*28 (PM).",
                    declared_limits=[
                        "Se requiere confirmar UGT1A1*28 STR en CLIA para descartar compuesto *6/*28."
                    ],
                    subcodes=["UGT1A1_STAR6_IM_FLOOR", "UGT1A1_STAR28_STR_BLIND"],
                ),
                make_next_exam(
                    "qpcr_pgx",
                    "STAT_24_72H" if ("irinotecan" in all_drugs_lower or patient.active_oncology) else "ROUTINE",
                    "Confirmar UGT1A1 (*28 STR + *6) por qPCR/panel CLIA.",
                ),
            )
        # *28 STR or negative on DTC array -> BLIND_SPOT (optionally noting rs887829 T/T cue)
        cue_note = (
            " Nota de triage: tag-SNP rs887829 T/T sugiere probable *28/*28 en ancestría EUR, pero NO sustituye CLIA."
            if v.rs887829_tt_cue
            else ""
        )
        return (
            CredibilityVerdict(
                tier=5,
                score_0_100=8 if not v.rs887829_tt_cue else 35,
                label=tiers["5"]["label"],
                epistemic_state="INDETERMINATE_BLIND_SPOT",
                prov_subtype="NONE",
                ppv_statement="El STR TA7 (UGT1A1*28) no se genotipa de forma confiable en microarrays DTC." + cue_note,
                npv_statement="Sensibilidad insuficiente para descartar *28/*28 o *6/*28.",
                declared_limits=[
                    "UGT1A1*28 es una repetición dinucleotídica (STR) ciega en chips GSA." + cue_note
                ],
                subcodes=["UGT1A1_STAR28_STR_BLIND"] + (["RS887829_TT_TRIAGE_CUE"] if v.rs887829_tt_cue else []),
            ),
            make_next_exam(
                "qpcr_pgx",
                "STAT_24_72H" if ("irinotecan" in all_drugs_lower or patient.active_oncology) else "ROUTINE",
                "Solicitar qPCR/Panel CLIA de UGT1A1 (*28 + *6) antes de administrar irinotecán.",
            ),
        )

    # 4. Patch 7: Explicit APOE rs429358 manifest check on DTC Array
    if gene_up == "APOE" and is_dtc:
        has_custom_apoe = (
            v.probed_directly is True
            or "APOE_RS429358" in custom_up
            or "RS429358" in custom_up
        )
        if not has_custom_apoe:
            return (
                CredibilityVerdict(
                    tier=5,
                    score_0_100=8,
                    label=tiers["5"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement="rs429358 está AUSENTE en el backbone estándar Illumina GSA v3 (solo existe en bloques custom o imputación con menor R2 en LATAM/AFR).",
                    npv_statement="No puede certificar estatus APOE ε4 sin sonda custom verificada ni prueba CLIA.",
                    declared_limits=[
                        "Parche 7 v3.1 (Manifiesto APOE): rs429358 no verificado en manifiesto del chip; FDA exige prueba CLIA antes de anti-amiloides."
                    ],
                    subcodes=["APOE_RS429358_ABSENT_BASE_GSA"],
                ),
                make_next_exam(
                    "qpcr_pgx",
                    "STAT_24_72H" if ("lecanemab" in all_drugs_lower or "donanemab" in all_drugs_lower) else "ROUTINE",
                    "Ordenar genotipificación APOE CLIA (qPCR $200–$400, 24–72 h) obligatoria por FDA antes de considerar lecanemab/donanemab.",
                ),
            )
        # Custom probed APOE on DTC -> Tier 2 PROV precautionary hold
        return (
            CredibilityVerdict(
                tier=2,
                score_0_100=80,
                label=tiers["2"]["label"],
                epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                prov_subtype="PROV_PRECAUTIONARY_HOLD_ALLOWED",
                ppv_statement="rs429358 presente en bloque custom verificado (~95–98 % concordancia, 1–5 % no-call GC).",
                npv_statement="FDA exige prueba CLIA independiente para cualquier prescripción de terapia anti-amiloide.",
                declared_limits=[
                    "Hallazgo DTC en bloque custom: permite activar freno precautorio inmediato (especialmente ante anticoagulante), pero exige confirmación CLIA FDA."
                ],
                subcodes=["APOE_CUSTOM_PROBE_PROV", "NON_CLIA_PROV_CAP"],
            ),
            make_next_exam(
                "qpcr_pgx",
                "STAT_24_72H" if ("lecanemab" in all_drugs_lower or "donanemab" in all_drugs_lower) else "ROUTINE",
                "Confirmar APOE por qPCR CLIA autorizada antes de decidir sobre terapia anti-amiloide.",
            ),
        )

    # 5. DTC Array blind-spot loci (CYP2D6, HLA, DPYD HapB3/c.557, CYP2C9*8, CYP3A5*7, APOL1 G2/N264K, rare monogenic negative/unprobed)
    if is_dtc:
        # Check NUDT15 manifest dependency (present on GSA v3, may be absent on older arrays)
        if gene_up == "NUDT15" and v.probed_directly is False:
            return (
                CredibilityVerdict(
                    tier=5,
                    score_0_100=5,
                    label=tiers["5"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement="NUDT15*3 no estaba incluido en este manifiesto de chip.",
                    npv_statement="Chip antiguo ciego a NUDT15*3; dar tiopurinas con TPMT*1/*1 causa pancitopenia letal.",
                    declared_limits=["Manifiesto sin sonda NUDT15*3: obligatorio confirmar en CLIA."],
                    subcodes=["NUDT15_ABSENT_MANIFEST"],
                ),
                make_next_exam(
                    "qpcr_pgx",
                    "STAT_24_72H" if "azatioprina" in all_drugs_lower else "SHORT_TERM_1_4W",
                    "Ordenar panel NUDT15 + TPMT CLIA STAT (24–72 h) antes de iniciar azatioprina/6-MP.",
                ),
            )

        # HLA loci on DTC array -> always BLIND_SPOT (optional HIGH_PRIOR_IMPUTED_REFLEX flag)
        if gene_up.startswith("HLA"):
            high_prior = v.hla_posterior_prob is not None and v.hla_posterior_prob >= 0.80
            subcodes = ["HLA_DTC_BLIND_SPOT"]
            if high_prior:
                subcodes.append("HIGH_PRIOR_IMPUTED_REFLEX")
            return (
                CredibilityVerdict(
                    tier=5 if not high_prior else 4,
                    score_0_100=30 if high_prior else 5,
                    label=tiers["5"]["label"] if not high_prior else tiers["4"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement=(
                        f"Imputación HLA en chip con PP={v.hla_posterior_prob:.2f}: solo bandera de reflejo rápido, NUNCA diagnóstica ni habilitante."
                        if high_prior
                        else "Los microarrays DTC son ciegos a alelos HLA de alta resolución (LD roto fuera de EUR/Han)."
                    ),
                    npv_statement="Un chip DTC NUNCA descarta HLA-B*15:02, HLA-B*58:01, HLA-B*57:01 ni HLA-A*31:01.",
                    declared_limits=[
                        "Imputación HLA de microarrays DTC prohibida para liberar carbamazepina, alopurinol o abacavir."
                    ],
                    subcodes=subcodes,
                ),
                make_next_exam(
                    "hla_typing",
                    "STAT_24_72H"
                    if ({"carbamazepina", "oxcarbazepina", "fenitoina", "alopurinol", "abacavir"} & all_drugs_lower)
                    else "ROUTINE",
                    f"Solicitar tipificación {token} por PCR-SSO CLIA (24–72 h) antes de prescribir el fármaco gatillante.",
                ),
            )

        # CYP2D6 on DTC array -> always BLIND_SPOT (CNV/hybrids *36+*10, *17/*29, *5)
        if gene_up == "CYP2D6":
            return (
                CredibilityVerdict(
                    tier=5,
                    score_0_100=8,
                    label=tiers["5"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement="Concordancia <78–85 % en microarrays DTC sin .idat; ciego a CNVs (*5/*xN) e híbridos (*36+*10, *17/*29).",
                    npv_statement="Un chip DTC jamás certifica metabolizador normal de CYP2D6.",
                    declared_limits=[
                        "Locus pseudogénico CYP2D6/CYP2D7: imposible resolver número de copias ni híbridos tándem en raw DTC."
                    ],
                    subcodes=["CYP2D6_COMPLEX_LOCUS_DTC_BLIND"],
                ),
                make_next_exam(
                    "mlpa_ddpcr" if not patient.active_oncology else "qpcr_pgx",
                    "STAT_24_72H" if ({"tamoxifeno", "codeina", "tramadol", "metoprolol"} & all_drugs_lower) else "ROUTINE",
                    "Solicitar panel CYP2D6 CLIA con determinación de número de copias (CNV / MLPA / ddPCR o Long-Read si se sospecha híbrido *36+*10).",
                ),
            )

        # Specific pan-ethnic blind alleles on DTC array
        blind_alleles = (
            (gene_up == "DPYD" and any(k in token_up for k in ("HAPB3", "1129", "557")))
            or (gene_up == "DPYD" and v.is_negative_report)
            or (gene_up == "CYP2C9" and "*8" in token_up)
            or (gene_up == "CYP3A5" and "*7" in token_up)
            or (gene_up == "APOL1" and any(k in token_up for k in ("G2", "N264K", "G1/G2")))
            or (gene_up == "TPMT" and v.is_negative_report)
        )
        if blind_alleles:
            modality: NextExamModality = "qpcr_pgx"
            if gene_up == "APOL1":
                modality = "ngs_panel"
            return (
                CredibilityVerdict(
                    tier=5,
                    score_0_100=6,
                    label=tiers["5"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement=f"Alelo/locus {token} no está cubierto confiablemente por el chip DTC (GSA v3).",
                    npv_statement="Un chip DTC NUNCA libera quimioterapia (5-FU/capecitabina) ni descarta APOL1 G2/p.N264K ni alelos africanos CYP2C9*8 / CYP3A5*7.",
                    declared_limits=[
                        f"Punto ciego verificado en microarray DTC para {token}."
                    ],
                    subcodes=[f"{gene_up}_DTC_BLIND_SPOT"],
                ),
                make_next_exam(
                    modality,
                    "STAT_24_72H" if (patient.active_oncology or bool(all_drugs_lower)) else "SHORT_TERM_1_4W",
                    f"Solicitar ensayo clínico CLIA pan-étnico para {gene_up}"
                    + (" (+ uracilo plasmático en frío si fluoropirimidinas urgentes)." if gene_up == "DPYD" else "."),
                ),
            )

        # Symmetric Non-CLIA Negative Lock (Invariant I2): DTC negative on clinical monogenic/PGx -> INDETERMINATE_BLIND_SPOT
        if v.is_negative_report:
            high_suspicion = bool(patient.family_history_premature) or patient.active_oncology or patient.planned_surgery
            mod: NextExamModality = "ngs_panel" if gene_up in {
                "BRCA1", "BRCA2", "PALB2", "LDLR", "MLH1", "MSH2", "MSH6", "PMS2", "ATM", "CHEK2", "RYR1", "CACNA1S"
            } else "qpcr_pgx"
            return (
                CredibilityVerdict(
                    tier=5,
                    score_0_100=8,
                    label=tiers["5"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement="No aplica (reporte negativo en chip DTC).",
                    npv_statement="Sensibilidad <5–35 % en microarrays DTC para variantes raras no sondadas: un negativo JAMÁS descarta enfermedad monogénica ni libera fármacos críticos.",
                    declared_limits=[
                        "Candado simétrico no-CLIA (Invariante I2): negativo en chip DTC degradado a INDETERMINATE_BLIND_SPOT."
                    ],
                    subcodes=["UNVALIDATED_NON_CLIA_NEGATIVE", f"{gene_up}_DTC_BLIND_SPOT"],
                ),
                make_next_exam(
                    mod,
                    "SHORT_TERM_1_4W" if high_suspicion else "ROUTINE",
                    f"Un negativo en chip DTC no descarta {gene_up}. "
                    + (
                        "Ante historia familiar/sospecha clínica o procedimiento, ordenar Panel NGS Multigénico CLIA (+CNV)."
                        if mod == "ngs_panel"
                        else "Confirmar con Panel PGx Pan-Étnico CLIA si el fármaco es clínicamente necesario."
                    ),
                    extra_avoid=(
                        ["NUNCA pedir Sanger aislado ante un chip DTC negativo (solo lee 1 sitio y deja ciegas >4.000 variantes)."]
                        if mod == "ngs_panel"
                        else None
                    ),
                ),
            )

        # Monogenic rare / ultra-rare POSITIVE on DTC Array (ALL 84 ACMG SF v3.3 + indication + moderate!)
        rare_monogenic_genes = _get_all_rare_monogenic_genes()
        af_pop = _lookup_af_pop_matched(token, dominant_ancestry, v.af_pop_matched, v.af_global, rsid=v.rsid)
        if gene_up in rare_monogenic_genes and v.probed_directly is False:
            return (
                CredibilityVerdict(
                    tier=5,
                    score_0_100=5,
                    label=tiers["5"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement=f"{gene_up} no está sondado para esta variante patogénica en el chip DTC.",
                    npv_statement="Ceguera del microarray DTC (>85–90 % de variantes patogénicas raras ausentes en GSA).",
                    declared_limits=[f"Variante patogénica en {gene_up} fuera del alcance del chip DTC."],
                    subcodes=[f"{gene_up}_DTC_BLIND_SPOT"],
                ),
                make_next_exam(
                    "ngs_panel",
                    "STAT_24_72H" if (patient.planned_surgery or patient.active_oncology) else "SHORT_TERM_1_4W",
                    f"Ordenar Panel NGS Multigénico CLIA (+CNV) que incluya {gene_up}.",
                ),
            )

        if gene_up in rare_monogenic_genes or af_pop < kb["af_pop_matched_thresholds"]["ultra_rare_array_fp_cutoff"]:
            has_fh_or_clinical = bool(patient.family_history_premature) or patient.active_oncology
            modality_rare: NextExamModality = "ngs_panel" if has_fh_or_clinical else "sanger"
            return (
                CredibilityVerdict(
                    tier=4,
                    score_0_100=15,
                    label=tiers["4"]["label"],
                    epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                    prov_subtype="PROV_HIGH_FP_RARE_ARRAY",
                    ppv_statement=(
                        f"VPP estimado solo ~4–16 % (AF poblacional {af_pop:.5f} < 0,001 en microarray DTC; Weedon BMJ 2021; Tandy-Connor 2018: 40–96 % falsos positivos)."
                    ),
                    npv_statement="Un error de clustering en chip no descarta otras variantes si hay historia familiar.",
                    declared_limits=[
                        "PROHIBIDO actuar de forma irreversible (ni cirugía profiláctica, ni recortar quimioterapia curativa, ni diagnóstico definitivo) sin confirmación CLIA.",
                        "Invariante I1 activa: hallazgo raro DTC puesto en cuarentena PROV_HIGH_FP_RARE_ARRAY.",
                    ],
                    subcodes=["RARE_DTC_ARRAY_HIGH_FP", "NON_CLIA_PROV_CAP"],
                ),
                make_next_exam(
                    modality_rare,
                    "SHORT_TERM_1_4W",
                    (
                        f"Dada la historia familiar/sospecha clínica, saltar Sanger aislado y ordenar Panel NGS Multigénico CLIA (+CNV) para {gene_up}."
                        if has_fh_or_clinical
                        else f"Sin historia familiar ni clínica de alto riesgo, ordenar Secuenciación Sanger CLIA dirigida de 1 sitio ($100–$300, 5–14 d) para confirmar o refutar {token}."
                    ),
                ),
            )

        # Common SNP probed directly on DTC Array (Tier 2 PROV — Patch 3 reversibility & Patch 4 AF_pop_matched)
        reversible = _is_reversible_precautionary_gene(gene_up, patient, all_drugs_lower)
        prov_sub: ProvSubtype = (
            "PROV_PRECAUTIONARY_HOLD_ALLOWED" if reversible else "PROV_NO_IRREVERSIBLE_ACTION"
        )
        # Special case: G6PD XX female heterozygote -> Tier 3 requires RBC enzyme
        if gene_up == "G6PD" and patient.sex == "F" and v.genotype and ("HET" in v.genotype.upper() or "/" in v.genotype and v.genotype.split("/")[0] != v.genotype.split("/")[1]):
            return (
                CredibilityVerdict(
                    tier=3,
                    score_0_100=62,
                    label=tiers["3"]["label"],
                    epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                    prov_subtype="PROV_PRECAUTIONARY_HOLD_ALLOWED",
                    ppv_statement="Mujer XX heterocigota para G6PD: la inactivación aleatoria del cromosoma X (lionización) impide predecir actividad enzimática solo con ADN.",
                    npv_statement="El genotipo no descarta deficiencia funcional parcial o severa.",
                    declared_limits=["Requiere actividad enzimática cuantitativa G6PD en glóbulos rojos (sin transfusión <90–120 d)."],
                    subcodes=["G6PD_XX_LYONIZATION_UNCERTAIN", "NON_CLIA_PROV_CAP"],
                ),
                make_next_exam(
                    "biochemistry_imaging",
                    "SHORT_TERM_1_4W",
                    "Solicitar actividad enzimática cuantitativa G6PD RBC (sin ADN extra; asegurar sin transfusión reciente <90–120 d).",
                ),
            )

        # Special case: HFE C282Y/C282Y -> direct lab override (ferritin + TSAT)
        if gene_up == "HFE":
            return (
                CredibilityVerdict(
                    tier=2,
                    score_0_100=85,
                    label=tiers["2"]["label"],
                    epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                    prov_subtype="PROV_PRECAUTIONARY_HOLD_ALLOWED",
                    ppv_statement="p.C282Y (rs1800562) es un SNP común bien sondado en GSA (>99 % concordancia analítica).",
                    npv_statement="La penetrancia bioquímica es incompleta (depende de sexo, menopausia, TSAT y ferritina).",
                    declared_limits=["Hallazgo DTC: usar TSAT y ferritina en ayunas para guiar seguimiento; confirmar CLIA antes de flebotomía terapéutica."],
                    subcodes=["HFE_COMMON_DTC_PROV", "NON_CLIA_PROV_CAP"],
                ),
                make_next_exam(
                    "biochemistry_imaging",
                    "ROUTINE",
                    "Solicitar perfil férrico en ayunas (TSAT + ferritina sérica); no iniciar flebotomía sin sobrecarga confirmada ni confirmación CLIA.",
                ),
            )

        next_mod: NextExamModality = "qpcr_pgx"
        if gene_up == "G6PD":
            next_mod = "biochemistry_imaging"
        elif gene_up in {"ALDH2", "LCT"}:
            next_mod = "none"
        elif gene_up in {"F5", "F2"}:
            next_mod = "qpcr_pgx"

        urg: Literal["STAT_24_72H", "SHORT_TERM_1_4W", "ROUTINE", "NONE"] = "ROUTINE"
        if next_mod == "none":
            urg = "NONE"
        elif all_drugs_lower and gene_up in {"CYP2C19", "CYP2C9", "VKORC1", "NUDT15", "DPYD", "ABCG2", "SLCO1B1", "F5"}:
            urg = "STAT_24_72H"

        score = 82 if af_pop >= 0.01 else 68
        tier_val: Literal[2, 3] = 2 if af_pop >= 0.01 else 3
        return (
            CredibilityVerdict(
                tier=tier_val,
                score_0_100=score,
                label=tiers[str(tier_val)]["label"],
                epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM"
                if gene_up not in {"ALDH2", "LCT"}
                else "MODIFIER_CALIBRATED",
                prov_subtype=prov_sub if gene_up not in {"ALDH2", "LCT"} else "NONE",
                ppv_statement=(
                    f"SNP común en ancestría {dominant_ancestry} (AF_pop={af_pop:.3f} >= 1 %) sondado directo en chip DTC (~95–99 % VPP analítico; Parche 4 desacopla VPP del filtro global)."
                    if af_pop >= 0.01
                    else f"Variante de frecuencia intermedia (AF_pop={af_pop:.4f}) en chip DTC: requiere confirmación CLIA antes de decisión definitiva."
                ),
                npv_statement="Un chip DTC solo evalúa sondas puntuales y no reemplaza validación clínica CLIA.",
                declared_limits=[
                    "Candado no-CLIA (Invariante I1): tope ACTIONABLE_PROVISIONAL_CONFIRM. "
                    + (
                        "Sub-tipo PROV_PRECAUTIONARY_HOLD_ALLOWED: se permite puente clínico reversible seguro mientras llega CLIA."
                        if prov_sub == "PROV_PRECAUTIONARY_HOLD_ALLOWED"
                        else "Sub-tipo PROV_NO_IRREVERSIBLE_ACTION: prohibida acción irreversible sin confirmación CLIA."
                    )
                ],
                subcodes=["NON_CLIA_PROV_CAP", f"AF_POP_MATCHED_{dominant_ancestry}"],
            ),
            make_next_exam(
                next_mod,
                urg,
                (
                    "Rasgo preventivo/dietético de daño cero: no requiere repetir ADN."
                    if next_mod == "none"
                    else (
                        "Confirmar con actividad enzimática cuantitativa G6PD RBC (sin transfusión <90–120 d)."
                        if gene_up == "G6PD"
                        else f"Confirmar {token} mediante qPCR / Panel PGx CLIA para registro definitivo en historia clínica."
                    )
                ),
            ),
        )

    # 6. Clinical-grade platforms (WGS_30X_SHORT, NGS_PANEL, LONG_READ_HIFI, CLIA WES)
    # 6a. B-10: WGS_30X_SHORT specialized caller blind spots (SMN1/FMR1 always; CYP2D6/HLA/PMS2/CHEK2/MT-RNR1 on raw/non-CLIA VCF without caller)
    if assay.platform == "WGS_30X_SHORT":
        wgs_blinds = gsa.get("blind_loci_on_wgs_short_standard_vcf", {})
        declared_callers = {c.upper() for c in (assay.specialized_callers or [])}
        wgs_blind_key = "HLA" if gene_up.startswith("HLA") else gene_up
        if wgs_blind_key in wgs_blinds:
            b_cfg = wgs_blinds[wgs_blind_key]
            req_caller = b_cfg["required_caller"].upper()
            has_caller = req_caller in declared_callers
            if not has_caller and (b_cfg.get("always_blind_without_caller") or not is_clia):
                return (
                    CredibilityVerdict(
                        tier=5,
                        score_0_100=12,
                        label=tiers["5"]["label"],
                        epistemic_state="INDETERMINATE_BLIND_SPOT",
                        prov_subtype="NONE",
                        ppv_statement=b_cfg["note"],
                        npv_statement=f"Un VCF WGS short-read estándar sin {req_caller} no certifica {gene_up}.",
                        declared_limits=[
                            f"B-10 Core v3.2: {b_cfg['note']}"
                        ],
                        subcodes=["WGS_SHORT_READ_NO_SPECIALIZED_CALLER", f"{wgs_blind_key}_CALLER_REQUIRED"],
                    ),
                    make_next_exam(
                        b_cfg["modality"],
                        "STAT_24_72H" if all_drugs_lower else "SHORT_TERM_1_4W",
                        f"VCF WGS short-read sin caller especializado ({req_caller}) para {gene_up}: confirmar con estudio dirigido CLIA.",
                    ),
                )

    # Check unphased cis/trans ambiguity on double heterozygotes where action diverges
    unphased_double_het = (
        v.format_ps_phased is False
        and not is_long_read
        and (
            (gene_up == "TPMT" and "*3B" in token_up and "*3C" in token_up)
            or (gene_up == "UGT1A1" and "*6" in token_up and "*28" in token_up)
            or (gene_up == "APOL1" and "G2" in token_up and "N264K" in token_up)
            or (gene_up == "CYP2D6" and "*17" in token_up and "*29" in token_up)
        )
    )
    if unphased_double_het:
        mod_phase: NextExamModality = "biochemistry_imaging" if gene_up == "TPMT" else "long_read"
        return (
            CredibilityVerdict(
                tier=3,
                score_0_100=64,
                label=tiers["3"]["label"],
                epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                prov_subtype="PROV_NO_IRREVERSIBLE_ACTION",
                ppv_statement=f"Ambas variantes en {gene_up} son reales, pero FORMAT/PS no resuelve si están en cis (1 copia afectada) o trans (ambas copias afectadas).",
                npv_statement="La acción clínica diverge entre cis y trans (regla action_cis != action_trans).",
                declared_limits=["Fase física cis/trans no resuelta en lecturas cortas."],
                subcodes=["UNPHASED_CIS_TRANS_AMBIGUITY"],
            ),
            make_next_exam(
                mod_phase,
                "STAT_24_72H" if all_drugs_lower else "SHORT_TERM_1_4W",
                (
                    "Solicitar actividad enzimática TPMT en eritrocitos (RBC, 1.ª línea si sin transfusión <90 d) o PacBio HiFi."
                    if gene_up == "TPMT"
                    else f"Resolver fase física cis/trans en {gene_up} con Long-Read PacBio HiFi dirigido (no repetir short-read sin fase)."
                ),
            ),
        )

    # 6b. B-08 Complete NGS/VCF QC Gate (FILTER, DP/GQ, MQ<40, R2<0.90, VAF/CHIP, MT DP<100, UNEXPECTED_ALT)
    qc_fail_reasons: list[str] = []
    if v.filter_pass is False or "VCF_FILTER_NON_PASS" in qc_set:
        qc_fail_reasons.append("VCF_FILTER_NON_PASS")
    if (v.dp is not None and v.dp < 20) or (v.gq is not None and v.gq < 30) or "QC_MISSING_DP_OR_GQ" in qc_set:
        qc_fail_reasons.append("NGS_LOW_DP_OR_GQ")
    if (v.mq is not None and v.mq < 40) or "LOW_MAPPING_QUALITY_PARALOG_RISK" in qc_set:
        qc_fail_reasons.append("LOW_MAPPING_QUALITY_PARALOG_RISK")
    if (v.imputation_r2 is not None and v.imputation_r2 < 0.90) or "LOW_IMPUTATION_R2" in qc_set:
        qc_fail_reasons.append("LOW_IMPUTATION_R2")
    if gene_up == "MT-RNR1" and ((v.dp is not None and v.dp < 100) or "LOW_MTDNA_DEPTH_NUMT_RISK" in qc_set):
        qc_fail_reasons.append("LOW_MTDNA_DEPTH_NUMT_RISK")
    if v.vaf is not None and not v.is_negative_report and gene_up != "MT-RNR1":
        if v.vaf < 0.20 or (v.vaf < 0.30 and gene_up in {"TP53", "ASXL1", "DNMT3A", "TET2", "JAK2"}):
            qc_fail_reasons.append("ANOMALOUS_VAF_OR_CHIP_RISK")
    if any(f.startswith("UNEXPECTED_ALT_OR_COMPLEX") for f in qc_set):
        qc_fail_reasons.append("UNEXPECTED_ALT_OR_COMPLEX")

    if qc_fail_reasons:
        return (
            CredibilityVerdict(
                tier=3,
                score_0_100=58,
                label=tiers["3"]["label"],
                epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                prov_subtype="PROV_NO_IRREVERSIBLE_ACTION",
                ppv_statement=f"Control de calidad NGS/VCF no superado en {token} ({', '.join(qc_fail_reasons)}; DP={v.dp}, GQ={v.gq}, MQ={v.mq}, VAF={v.vaf}).",
                npv_statement="Requiere verificación ortogonal CLIA antes de decisión definitiva (posible artefacto técnico, paralogía o hematopoyesis clonal CHIP).",
                declared_limits=[
                    f"Puerta de QC Core v3.2 ({', '.join(qc_fail_reasons)}): degradado a confirmación obligatoria."
                ],
                subcodes=qc_fail_reasons,
            ),
            make_next_exam(
                "sanger" if "ANOMALOUS_VAF_OR_CHIP_RISK" not in qc_fail_reasons else "ngs_panel",
                "STAT_24_72H" if all_drugs_lower else "SHORT_TERM_1_4W",
                f"Confirmar {token} en laboratorio CLIA ({'descartar mosaicismo/CHIP en tejido no hematopoyético si TP53 VAF <30 %' if 'ANOMALOUS_VAF_OR_CHIP_RISK' in qc_fail_reasons else 'resolver falla de QC técnico'}).",
            ),
        )

    # Non-CLIA research WGS/NGS -> still capped at Tier 2 PROV / BLIND on negative
    if not is_clia:
        if v.is_negative_report:
            return (
                CredibilityVerdict(
                    tier=5,
                    score_0_100=10,
                    label=tiers["5"]["label"],
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement="Ensayo de investigación (no-CLIA).",
                    npv_statement="Negativo no certificado en laboratorio clínico (CLIA/CAP).",
                    declared_limits=["Candado simétrico no-CLIA: requiere validación clínica para descartar."],
                    subcodes=["UNVALIDATED_NON_CLIA_NEGATIVE"],
                ),
                make_next_exam(
                    "ngs_panel",
                    "ROUTINE",
                    f"Repetir {gene_up} en ensayo certificado CLIA/CAP si se requiere exclusión clínica.",
                ),
            )
        return (
            CredibilityVerdict(
                tier=2,
                score_0_100=86,
                label=tiers["2"]["label"],
                epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                prov_subtype="PROV_PRECAUTIONARY_HOLD_ALLOWED"
                if _is_reversible_precautionary_gene(gene_up, patient, all_drugs_lower)
                else "PROV_NO_IRREVERSIBLE_ACTION",
                ppv_statement="Alta precisión analítica NGS/WGS de investigación (>99 %), pendiente de cadena de custodia CLIA/CAP.",
                npv_statement="No sustituye informe clínico certificado.",
                declared_limits=["Ensayo grado investigación (no-CLIA): confirmar en CLIA para acción definitiva."],
                subcodes=["RESEARCH_GRADE_NON_CLIA_PROV"],
            ),
            make_next_exam(
                "sanger" if gene_up in {"BRCA1", "BRCA2", "MLH1", "LDLR", "RYR1", "ATM"} else "qpcr_pgx",
                "SHORT_TERM_1_4W",
                f"Confirmar hallazgo de investigación {token} en laboratorio CLIA/CAP.",
            ),
        )

    # CLIA/CAP Clinical Definitive (Tier 1!)
    if v.is_negative_report:
        # P0 Bioinfo Fix: 1-site targeted Sanger negative refutes that specific probe/variant ONLY,
        # never marking an entire gene (e.g. BRCA1) as NEGATIVE_COMPLETE!
        if v.assay_scope == "single_site_sanger":
            return (
                CredibilityVerdict(
                    tier=3,
                    score_0_100=65,
                    qualitative_band="Exclusión de 1 Sitio Confirmada (Gen Parcial — No Excluye Otras Variantes)",
                    label="Sanger 1-Sitio Negativo (Refuta Sonda DTC · Gen Incompleto)",
                    epistemic_state="INDETERMINATE_BLIND_SPOT",
                    prov_subtype="NONE",
                    ppv_statement="Sanger CLIA dirigido descartó con >99,5 % de certeza la variante puntual sospechosa (falso positivo de chip refutado).",
                    npv_statement=f"NO descarta otras variantes patogénicas ni CNVs en el resto del gen {gene_up} (>4.000 variantes no evaluadas).",
                    declared_limits=[
                        f"SANGER_1SITE_NEG_PARTIAL_GENE: la sonda puntual {token} quedó refutada, pero si existe historia familiar o clínica relevante se requiere Panel NGS Multigénico CLIA (+CNV)."
                    ],
                    subcodes=["SANGER_1SITE_NEG_PARTIAL_GENE", "REFUTED_DTC_FP_SITE"],
                ),
                make_next_exam(
                    "ngs_panel" if (bool(patient.family_history_premature) or patient.active_oncology) else "none",
                    "SHORT_TERM_1_4W" if (bool(patient.family_history_premature) or patient.active_oncology) else "NONE",
                    (
                        f"La variante puntual en {gene_up} fue descartada por Sanger, pero dada la historia familiar/clínica, valorar Panel NGS Multigénico CLIA (+CNV) para evaluar todo el gen."
                        if (bool(patient.family_history_premature) or patient.active_oncology)
                        else f"Variante puntual en {gene_up} descartada por Sanger CLIA (falso positivo refutado); sin historia familiar no requiere más ADN."
                    ),
                ),
            )
        return (
            CredibilityVerdict(
                tier=1,
                score_0_100=95,
                qualitative_band="Clínico-Definitivo (CLIA/CAP)",
                label=tiers["1"]["label"],
                epistemic_state="NEGATIVE_COMPLETE",
                prov_subtype="NONE",
                ppv_statement="No aplica (resultado negativo clínico certificado).",
                npv_statement=f"Alto VPN clínico (>98–99,9 %) en {assay.platform} CLIA dentro del alcance de {gene_up}.",
                declared_limits=[
                    "Un resultado genético negativo reduce riesgo hereditario mayor, pero nunca reemplaza el tamizaje poblacional por edad/sexo ni evalúa variantes no cubiertas por el ensayo."
                ],
                subcodes=["CLIA_NEGATIVE_COMPLETE"],
            ),
            make_next_exam(
                "none",
                "NONE",
                f"{gene_up} evaluado y negativo en ensayo CLIA adecuado; no requiere repetir ADN.",
            ),
        )

    # Special CLIA XX female G6PD heterozygote -> still needs RBC enzyme for functional level
    if (
        gene_up == "G6PD"
        and patient.sex == "F"
        and v.genotype
        and ("HET" in v.genotype.upper() or ("/" in v.genotype and v.genotype.split("/")[0] != v.genotype.split("/")[1]))
    ):
        return (
            CredibilityVerdict(
                tier=3,
                score_0_100=70,
                label=tiers["3"]["label"],
                epistemic_state="ACTIONABLE_PROVISIONAL_CONFIRM",
                prov_subtype="PROV_PRECAUTIONARY_HOLD_ALLOWED",
                ppv_statement="Genotipo CLIA confirmado, pero en mujer XX heterocigota la lionización hace impredecible el nivel enzimático funcional.",
                npv_statement="Exige medición enzimática RBC.",
                declared_limits=["Regla G6PD XX heterocigota: el fenotipo funcional solo se cierra con actividad enzimática RBC."],
                subcodes=["G6PD_XX_LYONIZATION_ENZYME_REQUIRED"],
            ),
            make_next_exam(
                "biochemistry_imaging",
                "SHORT_TERM_1_4W",
                "Medir actividad enzimática cuantitativa G6PD RBC (sin transfusión <90–120 d).",
            ),
        )

    return (
        CredibilityVerdict(
            tier=1,
            score_0_100=96 if is_long_read else 94,
            label=tiers["1"]["label"],
            epistemic_state="ACTIONABLE_CONFIRMED",
            prov_subtype="NONE",
            ppv_statement=f"Resultado clínico-definitivo CLIA/CAP en {assay.platform} (VPP >99,5 %).",
            npv_statement="Cobertura completa del locus en plataforma clínica certificada.",
            declared_limits=[
                "Integrar siempre con fenoconversión dinámica (DDI, función hepática Child-Pugh, eGFR e inflamación CRP) y contexto clínico."
            ],
            subcodes=["CLIA_DEFINITIVE_TIER1"],
        ),
        make_next_exam(
            "none",
            "NONE",
            f"Resultado {token} confirmado en laboratorio CLIA/CAP; no se requiere repetir prueba de ADN.",
        ),
    )
