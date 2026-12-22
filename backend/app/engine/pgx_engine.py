"""Layer 1: Population Pharmacogenomics (PGx) engine combining CPIC API (CC0) + FDA/AEMPS curated biogeographical frequencies."""

from app.clients.cpic import fetch_cpic_pairs, fetch_cpic_recommendations
from app.db import async_cube_get_cpic
from app.data.countries import BIOGEOGRAPHICAL_GROUP_LABELS_ES, CountryInfo
from app.data.cpic_fallback import (
    CURATED_CPIC_BY_DRUG,
    GENE_PHENOTYPE_FREQUENCIES,
    HOW_TO_MONITOR_BY_GENE_FALLBACK_ES,
    HOW_TO_MONITOR_WITHOUT_TEST_ES,
    PGX_ALTERNATIVES_SPEC,
    PRE_RX_FATAL_GATE_GENES,
    SNS_SPAIN_CARTERA_GENES,
    VALID_PHENOTYPES_BY_GENE,
    CuratedCpicPair,
    patient_phenotype_label_es,
    phenotype_label_es,
)
from app.data.pgx_confirmation_matrix import (
    build_pgx_confidence_profile,
    get_gene_confirmation_spec,
)
from app.data.pgx_diplotype_tables import (
    MANDATORY_PRE_RX_PAIRS,
    get_pgx_action_guidance,
    normalize_pgx_gene,
    normalize_pgx_phenotype,
)
from app.schemas import (
    ActionabilityTier,
    CrossPopulationComparison,
    KnownGenotypeInput,
    NormalizedDrug,
    PatientProfileInput,
    PgxAssayModality,
    PgxCoverageCompleteness,
    PgxEvidenceStatus,
    PgxFinding,
    PhenotypeCode,
    PhenotypeFrequency,
    TherapeuticOption,
)


def _phenotype_order_for_gene(gene: str) -> list[PhenotypeCode]:
    valid = VALID_PHENOTYPES_BY_GENE.get(gene)
    if valid:
        return list(valid)  # type: ignore[arg-type]
    return ["PM", "IM", "NM", "RM", "UM"]


def _build_distribution(
    gene: str,
    biogeog_group: str,
    risk_by_phenotype: dict[str, str],
) -> list[PhenotypeFrequency]:
    gene_map = GENE_PHENOTYPE_FREQUENCIES.get(gene)
    if not gene_map:
        return []
    dist = gene_map.get(biogeog_group) or gene_map.get("Latino") or next(iter(gene_map.values()))
    items: list[PhenotypeFrequency] = []
    for code in _phenotype_order_for_gene(gene):
        if code not in dist:
            continue
        pct = float(dist[code])
        items.append(
            PhenotypeFrequency(
                phenotype=code,
                label_es=phenotype_label_es(gene, code),
                patient_label_es=patient_phenotype_label_es(gene, code),
                frequency_pct=round(pct, 2 if pct < 1.0 else 1),
                clinical_risk_type=risk_by_phenotype.get(code, "normal"),  # type: ignore[arg-type]
            )
        )
    return items


def _resolve_effective_ppi_duration(drug: NormalizedDrug, profile: PatientProfileInput) -> str:
    """Use per-drug indication & chronic status before falling back to global treatment_duration."""
    if drug.purpose_code == "h_pylori":
        return "short_course"
    if drug.is_chronic:
        return "chronic"
    if drug.purpose_code in ("gerd_ulcer", "gastroprotection"):
        return "chronic"
    return profile.treatment_duration


def _pgx_actionability_tier(
    gene: str,
    using_known_genotype: bool,
    dominant_risk: str,
    clinical_severity: str = "high_impact",
    is_chronic_tolerated: bool = False,
    requires_pre_rx_test: bool = False,
    is_exploratory: bool = False,
) -> ActionabilityTier:
    """Anti-false-alarm, Zero-False-Red & Zero-False-Green rule (PGx 2.1):
    - Lane 1 (clinical_confirmed) positive/actionable genotype -> 'avoid_modify'.
    - Lane 1 (clinical_confirmed) compatible genotype (NEG / NM -> dominant_risk == 'low') -> 'reference_only'.
    - Lane 2 (exploratory_raw_unconfirmed) positive signal:
      * 'avoid_modify' ONLY for de novo fatal_toxicity / requires_pre_rx_test (never chronic tolerated).
      * 'adjust_monitor' for non-fatal genes (NEVER false red from unvalidated raw genomic data).
    - Lane 2 (exploratory_raw_unconfirmed) negative/NM -> using_known_genotype is False (NEVER exculpatory!).
    - Untested Pre-Rx fatal gate (HLA/DPYD/TPMT/NUDT15/POLG) OR mandatory pre-Rx CYP test -> 'avoid_modify' ONLY on de novo start.
    - All other untested population-only PGx -> 'pgx_population_context'.
    """
    if using_known_genotype:
        if is_exploratory:
            if dominant_risk == "low":
                return "pgx_population_context"
            if (clinical_severity == "fatal_toxicity" or requires_pre_rx_test) and not is_chronic_tolerated:
                return "avoid_modify"
            return "adjust_monitor"
        if dominant_risk != "low":
            return "avoid_modify"
        return "reference_only"
    if (gene.upper() in PRE_RX_FATAL_GATE_GENES and clinical_severity == "fatal_toxicity") or requires_pre_rx_test:
        if is_chronic_tolerated:
            return "pgx_population_context"
        return "avoid_modify"
    return "pgx_population_context"


def _sns_spain_note(gene: str, country: CountryInfo) -> str | None:
    if country.iso2.upper() != "ES":
        return None
    if gene.upper() in SNS_SPAIN_CARTERA_GENES:
        return (
            f"SNS España: {gene.upper()} figura en la Cartera Común de Servicios de Farmacogenómica "
            f"(CISNS jun 2023 · Catálogo C-GEN cgen.sanidad.gob.es) y en la Base de Datos de Biomarcadores "
            f"Farmacogenómicos de la AEMPS (MUH 16/2024); confirmar derivación hospitalaria según indicación."
        )
    return None


def _how_to_monitor(drug_inn_en: str, gene: str) -> str:
    return (
        HOW_TO_MONITOR_WITHOUT_TEST_ES.get((drug_inn_en, gene.upper()))
        or HOW_TO_MONITOR_BY_GENE_FALLBACK_ES.get(gene.upper())
        or "Observar la respuesta clínica y la aparición de molestias nuevas durante las primeras semanas y comentarlo en tu control."
    )


def _structured_alts(
    drug_inn_en: str,
    gene: str,
    known_pheno: PhenotypeCode | None = None,
    dominant_risk: str = "both",
) -> list[TherapeuticOption]:
    # Never suggest switching away from a drug when the patient's confirmed genotype is compatible (NM/NEG)!
    if known_pheno and dominant_risk == "low":
        return []
    guidance = get_pgx_action_guidance(drug_inn_en, gene, known_pheno) if known_pheno else None
    if guidance and guidance.options:
        return [TherapeuticOption(**s) for s in guidance.options]
    specs = PGX_ALTERNATIVES_SPEC.get((drug_inn_en, gene.upper()), [])
    out: list[TherapeuticOption] = []
    for s in specs:
        app_phenos = s.get("applicable_phenotypes") or []
        if known_pheno and app_phenos and known_pheno not in app_phenos:
            continue
        out.append(TherapeuticOption(**s))
    return out


def _source_context_label_es(src: str | None) -> str:
    return {
        "lab_report": "reporte de laboratorio revisado",
        "lab_report_uploaded": "reporte PGx leído localmente",
        "lab_report_manual": "informe de laboratorio (ingreso manual)",
        "clinician_entered": "registro clínico",
        "clinician_record": "registro clínico / HCE",
        "patient_recalled": "antecedente referido por paciente/cuidador (confirmar informe)",
        "patient_verbal": "antecedente referido por paciente/cuidador (confirmar informe)",
        "pending_test": "examen solicitado / pendiente",
        "dtc_raw_array": "archivo crudo de genotipado DTC (orientativo · sin confirmar)",
        "vcf_wes_local": "VCF de exoma clínico WES leído localmente (sin confirmar)",
        "vcf_wgs_local": "VCF de genoma completo WGS leído localmente (sin confirmar)",
        "vcf_gvcf_local": "gVCF clínico leído localmente (sin confirmar)",
        "unknown": "perfil ingresado",
    }.get(src or "", "perfil ingresado")


def _assay_modality_label_es(modality: PgxAssayModality | None) -> str:
    return {
        "validated_pgx_report": "informe clínico PGx validado",
        "dtc_genotyping_array": "microarray DTC (genotipado de SNPs)",
        "clinical_wes_vcf": "exoma clínico (WES VCF)",
        "clinical_wgs_vcf": "genoma completo (WGS VCF solo-variantes)",
        "clinical_gvcf": "gVCF clínico (con bloques de referencia)",
        "verbal_or_unknown": "antecedente referido sin informe",
    }.get(modality or "validated_pgx_report", "archivo genómico local")


def _build_technique_limitations_es(
    gene: str,
    modality: PgxAssayModality | None,
    coverage: PgxCoverageCompleteness | None,
    phasing_ambiguous: bool = False,
) -> str | None:
    if not modality or modality == "validated_pgx_report":
        return None
    g = gene.upper()
    parts: list[str] = []
    if modality == "dtc_genotyping_array":
        parts.append(
            "Microarray DTC (genotipado de marcadores comunes): no detecta variantes raras/nuevas, indels complejos ni alteraciones del número de copias (CNV) y puede generar falsos positivos en variantes poco frecuentes."
        )
    elif modality == "clinical_wes_vcf":
        parts.append(
            "Exoma clínico (WES VCF): captura exones codificantes, pero es ciego o subcubierto en promotores e intrones profundos; en un VCF solo-variantes la ausencia de registro no confirma alelo normal (*1)."
        )
    elif modality == "clinical_wgs_vcf":
        parts.append(
            "Genoma completo (WGS VCF solo-variantes): sin bloques de referencia (gVCF) un sitio ausente no demuestra alelo normal (*1), y un VCF estándar sin BAM/CRAM no resuelve CNVs estructurales ni tipificación HLA."
        )
    elif modality == "clinical_gvcf":
        parts.append(
            "gVCF clínico (con bloques de referencia): mejora la verificación de sitios normales con profundidad suficiente, pero sin análisis estructural sobre BAM/CRAM no resuelve CNVs, híbridos CYP2D6 ni tipificación HLA."
        )
    else:
        parts.append(
            "Dato referido sin informe de laboratorio verificado: confirmar diplotipo y fenotipo en el informe clínico original."
        )

    if g == "CYP2D6":
        parts.append(
            "Límite crítico CYP2D6: deleciones (*5), duplicaciones (*1xN/*2xN → UM) e híbridos con pseudogén CYP2D7 son invisibles en arrays DTC y VCF estándar."
        )
    elif g.startswith("HLA-"):
        parts.append(
            "Límite crítico HLA: arrays y VCF estándar solo leen tag SNPs dependientes de ancestría; jamás descartan portación y requieren tipificación HLA clínica de 4 dígitos."
        )
    elif g == "UGT1A1":
        parts.append(
            "Límite crítico UGT1A1: el repetido promotor STR *28 (TA)n es ciego en arrays/WES y propenso a error en VCF short-read estándar."
        )
    elif g == "CYP2C19" and modality == "clinical_wes_vcf":
        parts.append(
            "Límite crítico WES en CYP2C19: el alelo promotor *17 (rs12248560) y el intrónico *35 quedan fuera de la captura exónica habitual."
        )
    elif g in ("VKORC1", "CYP3A5", "CYP3A4") and modality == "clinical_wes_vcf":
        parts.append(
            f"Límite crítico WES en {g}: sus variantes clave son promotoras o intrónicas y quedan ciegas en exoma estándar."
        )
    elif g == "DPYD":
        parts.append(
            "Límite crítico DPYD: en WES el marcador intrónico HapB3 (rs75017182) puede requerir confirmación y en arrays DTC faltan variantes raras patogénicas; jamás sustituye un panel clínico DPYD."
        )
    elif g == "G6PD":
        parts.append(
            "Límite crítico G6PD: existen >200 variantes y en mujeres (XX) la actividad depende de lyonización del cromosoma X; ante dudas se requiere medición enzimática sanguínea."
        )
    elif g == "MT-RNR1":
        parts.append(
            "Límite crítico MT-RNR1: ADN mitocondrial frecuentemente no capturado en WES y sujeto a heteroplasmia (VAF baja) que puede escapar a arrays."
        )
    elif g == "F5" and modality in ("clinical_wes_vcf", "clinical_wgs_vcf"):
        parts.append(
            "Límite crítico F5 en VCF: en GRCh37 la referencia porta la variante Leiden (REF=T); en VCF solo-variantes un homocigoto puede no listarse si no se verifica con gVCF o GRCh38."
        )

    if coverage == "unverified_reference_sites" and modality in ("clinical_wes_vcf", "clinical_wgs_vcf"):
        parts.append("Sitios de referencia no verificables sin bloques gVCF (END= / MIN_DP>=10).")
    if phasing_ambiguous:
        parts.append(
            "Ambigüedad de fase (cis vs trans): se detectaron ≥2 variantes sin faseado molecular (|), impidiendo descartar heterocigocidad compuesta en trans de mayor riesgo."
        )
    return " ".join(parts)


def _build_constancy_note_es(
    drug_inn_es: str,
    gene: str,
    cpic_level: str,
    known_pheno: PhenotypeCode | None,
    known_diplotype: str | None,
    source_context: str | None,
    dominant_risk: str,
    dose_guidance_es: str | None,
    requires_pre_rx: bool,
    is_exploratory: bool = False,
    assay_modality: PgxAssayModality | None = None,
    technique_limitations_es: str | None = None,
) -> str | None:
    level_lbl = f"CPIC Nivel {cpic_level}" if cpic_level in ("A", "A/B", "B") else cpic_level
    if known_pheno and is_exploratory:
        dip_txt = f" ({known_diplotype})" if known_diplotype else ""
        mod_txt = _assay_modality_label_es(assay_modality)
        if dominant_risk == "low":
            return (
                f"Lectura exploratoria en datos crudos — NO EXCLUYENTE ({gene} · {mod_txt}): sin variantes en "
                f"marcadores cubiertos, pero NO descarta variantes raras ni sustituye prueba clínica para {drug_inn_es} "
                f"({level_lbl})."
            )
        lim_short = f" Límite técnico: {technique_limitations_es}" if technique_limitations_es else ""
        spec = get_gene_confirmation_spec(gene)
        return (
            f"Hallazgo exploratorio en datos crudos — SIN CONFIRMAR ({gene} {known_pheno}{dip_txt} · {mod_txt}): "
            f"valorar confirmación clínica mediante {spec.targeted_test_name_es} (TAT típico: {spec.typical_tat_es}) "
            f"antes de modificar o suspender {drug_inn_es} (Referencia {level_lbl}; No-SaMD).{lim_short}"
        )
    if known_pheno:
        dip_txt = f" ({known_diplotype})" if known_diplotype else ""
        src_txt = _source_context_label_es(source_context)
        if dominant_risk == "low":
            return (
                f"Constancia PGx ({gene} {known_pheno}{dip_txt} · {src_txt}): compatible con pauta habitual de "
                f"{drug_inn_es} según referencia {level_lbl} — sin requerimiento de cambio por esta vía."
            )
        tail = dose_guidance_es or f"valorar ajuste o alternativa terapéutica para {drug_inn_es} según criterio clínico."
        return (
            f"Constancia PGx ({gene} {known_pheno}{dip_txt} · {src_txt}): {tail} "
            f"(Referencia bibliográfica {level_lbl}; decisión sujeta a criterio médico)."
        )
    if requires_pre_rx:
        return (
            f"Referencia PGx pre-prescripción ({gene} · {level_lbl}): valorar solicitud o confirmación del examen "
            f"{gene} antes de iniciar {drug_inn_es}."
        )
    return None


def _caregiver_pgx_summary(
    drug_inn_es: str,
    gene: str,
    actionable_pct: float,
    dominant_risk: str,
    using_known: bool,
    known_pheno: PhenotypeCode | None,
    monitor_tip: str,
    clinical_severity: str = "high_impact",
    is_exploratory: bool = False,
    assay_modality: PgxAssayModality | None = None,
) -> str:
    if is_exploratory and known_pheno:
        mod_txt = _assay_modality_label_es(assay_modality)
        if not using_known or dominant_risk == "low":
            return (
                f"El archivo de datos crudos ({mod_txt}) no mostró cambios en los puntos revisados de {gene}, "
                f"pero no sustituye un examen clínico completo para {drug_inn_es}. {monitor_tip}"
            )
        return (
            f"El archivo de ADN crudo ({mod_txt}) señala una posible variante sin confirmar en {gene} vinculada a "
            f"{drug_inn_es}. No modificar ni suspender la dosis en casa; preguntar al médico por un examen clínico confirmatorio."
        )
    if using_known and known_pheno:
        if dominant_risk == "low":
            return (
                f"Resultado registrado en {gene} ({patient_phenotype_label_es(gene, known_pheno)}): "
                f"compatible con el uso habitual de {drug_inn_es} en esta vía genética (seguir controles normales)."
            )
        return (
            f"La persona tiene registrado {gene} ({patient_phenotype_label_es(gene, known_pheno)}): "
            f"revisar con el médico si conviene ajustar o cambiar {drug_inn_es}."
        )
    if gene.upper() in PRE_RX_FATAL_GATE_GENES and clinical_severity == "fatal_toxicity":
        return (
            f"Antes de empezar {drug_inn_es}, preguntar al equipo médico si corresponde un examen previo de {gene} "
            f"y vigilar de cerca fiebre, llagas o sarpullido."
        )
    approx_10 = max(1, min(9, round(actionable_pct / 10.0))) if actionable_pct >= 5.0 else 0
    freq_txt = (
        f"En nuestra población, aproximadamente {approx_10} de cada 10 personas"
        if approx_10 >= 1
        else f"Un pequeño porcentaje ({actionable_pct:.1f}%)"
    )
    if dominant_risk == "efficacy_loss":
        return f"{freq_txt} procesa {drug_inn_es} de forma distinta y puede notar menor efecto. {monitor_tip}"
    return f"{freq_txt} procesa {drug_inn_es} de forma distinta (esto NO significa que vaya a ocurrirle). {monitor_tip}"


def _build_comparisons(
    gene: str,
    primary_group: str,
    country: CountryInfo,
    risk_by_phenotype: dict[str, str],
) -> list[CrossPopulationComparison]:
    if gene not in GENE_PHENOTYPE_FREQUENCIES:
        return []
    groups: list[str] = [primary_group]
    for sec in country.secondary_groups:
        if sec not in groups:
            groups.append(sec)
    for contrast in ("European", "East Asian", "Latino"):
        if contrast not in groups and len(groups) < 4:
            groups.append(contrast)

    return [
        CrossPopulationComparison(
            biogeographical_group=grp,
            label_es=BIOGEOGRAPHICAL_GROUP_LABELS_ES.get(grp, grp),
            phenotypes=_build_distribution(gene, grp, risk_by_phenotype),
        )
        for grp in groups
    ]


def _normalize_known_pheno(gene: str, known_map: dict[str, PhenotypeCode]) -> PhenotypeCode | None:
    gene_up = normalize_pgx_gene(gene)
    pheno = known_map.get(gene_up)
    if not pheno:
        return None
    norm = normalize_pgx_phenotype(gene_up, pheno)
    if not norm:
        return None
    valid = VALID_PHENOTYPES_BY_GENE.get(gene_up)
    if valid and norm not in valid:
        return None
    return norm  # type: ignore[return-value]


def _format_cpic_rec_tuple(rec: dict) -> tuple[set[str], str] | None:
    text = (rec.get("drugrecommendation") or "").strip()
    classification = (rec.get("classification") or "").strip()
    if not text or classification.lower() == "no recommendation":
        return None
    phenos = rec.get("phenotypes") or {}
    if not isinstance(phenos, dict) or not phenos:
        return None
    genes = {str(k).upper() for k in phenos.keys()}
    # Keep full multi-gene tuple intact so recommendations are NEVER misattributed to a single gene!
    tuple_label = " + ".join(f"{k}: {v}" for k, v in phenos.items())
    prefix = f"[{classification}] " if classification else ""
    return genes, f"{prefix}{tuple_label} → {text}"


def _summarize_curated_pair(
    drug: NormalizedDrug,
    pair: CuratedCpicPair,
    biogeog_group: str,
    country: CountryInfo,
    known_map: dict[str, PhenotypeCode],
    known_meta_map: dict[str, KnownGenotypeInput],
    live_recs: list[str],
    live_guideline_url: str | None,
    has_live_cpic: bool,
    profile: PatientProfileInput,
) -> PgxFinding:
    # Clinical duration fidelity (CPIC 2021 PPIs): use per-drug purpose/is_chronic before global duration.
    effective_risk_map = dict(pair.risk_by_phenotype)
    effective_actionable = pair.actionable_phenotypes
    effective_ppi_dur = _resolve_effective_ppi_duration(drug, profile)
    if pair.drug_inn_en in ("omeprazole", "lansoprazole", "pantoprazole", "esomeprazole") and pair.gene == "CYP2C19":
        if effective_ppi_dur == "short_course":
            effective_risk_map["IM"] = "normal"
            effective_actionable = tuple(p for p in pair.actionable_phenotypes if p != "IM")

    dist = _build_distribution(pair.gene, biogeog_group, effective_risk_map)
    comparisons = _build_comparisons(pair.gene, biogeog_group, country, effective_risk_map)
    pop_label_es = BIOGEOGRAPHICAL_GROUP_LABELS_ES.get(biogeog_group, biogeog_group)

    eff_pct = sum(item.frequency_pct for item in dist if item.clinical_risk_type == "efficacy_loss")
    exp_pct = sum(item.frequency_pct for item in dist if item.clinical_risk_type == "increased_exposure")
    actionable_pct = round(
        sum(item.frequency_pct for item in dist if item.phenotype in effective_actionable),
        1,
    )

    gene_up = normalize_pgx_gene(pair.gene)
    known_entry = known_meta_map.get(gene_up)
    known_pheno = _normalize_known_pheno(pair.gene, known_map)
    is_exploratory = bool(
        known_pheno and known_entry and known_entry.evidence_status == "exploratory_raw_unconfirmed"
    )
    assay_modality: PgxAssayModality | None = (
        known_entry.assay_modality if (known_pheno and known_entry) else None
    )
    coverage_comp: PgxCoverageCompleteness | None = (
        known_entry.coverage_completeness if (known_pheno and known_entry) else None
    )
    phasing_amb = bool(known_entry.phasing_ambiguous) if (known_pheno and known_entry) else False
    obs_summary = known_entry.observed_markers_summary if (known_pheno and known_entry) else None
    evidence_status: PgxEvidenceStatus | None = (
        known_entry.evidence_status if (known_pheno and known_entry) else None
    )
    technique_limits = (
        _build_technique_limitations_es(gene_up, assay_modality, coverage_comp, phasing_amb)
        if is_exploratory
        else None
    )

    risk_for_known = effective_risk_map.get(known_pheno, "normal") if known_pheno else "normal"
    is_exploratory_negative = bool(is_exploratory and risk_for_known == "normal")
    # State S3 (exploratory NM/NEG): NEVER exculpatory -> using_known_genotype MUST be False!
    effective_using_known = bool(known_pheno) and not is_exploratory_negative

    guidance_pre = get_pgx_action_guidance(drug.inn_en, gene_up, known_pheno) if effective_using_known else None
    expected_behavior_es = (
        guidance_pre.dose_guidance_es
        if guidance_pre
        else pair.clinical_summary_es
    )

    if effective_using_known and known_pheno:
        label_known = patient_phenotype_label_es(pair.gene, known_pheno)
        if is_exploratory:
            mod_txt = _assay_modality_label_es(assay_modality)
            dominant_risk = risk_for_known if risk_for_known in ("efficacy_loss", "increased_exposure") else "both"
            effect_plain = (
                "menor eficacia clínica del medicamento"
                if dominant_risk == "efficacy_loss"
                else (
                    "mayor riesgo de reacción adversa grave o toxicidad"
                    if pair.clinical_severity == "fatal_toxicity"
                    else "mayor riesgo de acumulación o efectos adversos"
                )
            )
            patient_summary = (
                f"Tu archivo de datos crudos ({mod_txt}) señala una posible variante en {pair.gene} ({label_known}). "
                f"¿Qué implicaría si se confirma?: {effect_plain} con {drug.inn_es} ({expected_behavior_es}). "
                f"Como los datos crudos pueden tener falsos positivos y limitaciones técnicas, NO suspendas ni cambies {drug.inn_es} por tu cuenta: "
                f"coméntalo con tu médico para valorar un examen farmacogenético clínico confirmatorio."
            )
        elif risk_for_known == "efficacy_loss":
            dominant_risk = "efficacy_loss"
            patient_summary = (
                f"Con tu resultado ingresado ({pair.gene}: {label_known}), {drug.inn_es} puede presentar "
                f"menor eficacia clínica. Conversa con tu médico si conviene ajustar dosis o valorar una alternativa."
            )
        elif risk_for_known == "increased_exposure":
            dominant_risk = "increased_exposure"
            patient_summary = (
                f"Con tu resultado ingresado ({pair.gene}: {label_known}), {drug.inn_es} conlleva mayor riesgo "
                f"de acumulación o reacción adversa. Comenta este resultado con tu médico o farmacéutico antes de ajustar nada."
            )
        else:
            dominant_risk = "low"
            patient_summary = (
                f"Con tu resultado ingresado ({pair.gene}: {label_known}), no se anticipa alteración genética mayor "
                f"para {drug.inn_es} en esta vía (sigue atento a interacciones con otros medicamentos)."
            )
    else:
        if eff_pct >= 10.0 and exp_pct >= 10.0:
            dominant_risk = "both"
        elif eff_pct >= exp_pct and eff_pct >= 3.0:
            dominant_risk = "efficacy_loss"
        elif exp_pct > eff_pct and (exp_pct >= 1.5 or pair.clinical_severity == "fatal_toxicity"):
            dominant_risk = "increased_exposure"
        elif eff_pct > 0 and pair.clinical_severity == "fatal_toxicity":
            dominant_risk = "efficacy_loss"
        else:
            dominant_risk = "low"

        parts: list[str] = []
        if is_exploratory_negative:
            mod_txt = _assay_modality_label_es(assay_modality)
            parts.append(
                f"En tu archivo de datos crudos ({mod_txt}) no se detectaron variantes en los marcadores cubiertos de {pair.gene}, "
                f"pero esta técnica NO descarta variantes raras ni sustituye un examen clínico validado."
            )
        if pair.patient_note_efficacy_es and eff_pct > 0:
            parts.append(pair.patient_note_efficacy_es.format(eff_pct=eff_pct))
        if pair.patient_note_exposure_es and exp_pct > 0:
            parts.append(pair.patient_note_exposure_es.format(exp_pct=exp_pct))
        # Contextualize PPI short-course vs chronic duration using per-drug effective duration!
        if pair.drug_inn_en in ("omeprazole", "lansoprazole", "pantoprazole", "esomeprazole"):
            if effective_ppi_dur == "short_course":
                parts.append(
                    "En esquemas cortos (como 10–14 días de erradicación de H. pylori), el foco principal es evitar falla terapéutica por metabolismo rápido."
                )
            else:
                parts.append(
                    "En tratamiento crónico (>8–12 semanas), conviene vigilar si existe acumulación en personas con procesamiento más lento."
                )
        patient_summary = " ".join(parts) or (
            f"{drug.inn_es} cuenta con guía farmacogenómica ({pair.gene}, Nivel {pair.cpic_level})."
        )

    # Filter live recommendations to known phenotype if provided — match ONLY this gene's segment
    # in multi-gene tuples (e.g. "TPMT: Intermediate + NUDT15: Poor" must NOT match NUDT15 IM!).
    filtered_recs = live_recs
    if effective_using_known and known_pheno and live_recs:
        pheno_keywords = {
            "PM": ("poor", "lento"),
            "IM": ("intermediate", "decreased"),
            "NM": ("normal",),
            "RM": ("rapid",),
            "UM": ("ultrarapid",),
            "POS": ("positive",),
            "NEG": ("negative",),
            "HIGH": ("high", "increased", "sensitive"),
        }.get(known_pheno, ())
        gene_up_raw = pair.gene.upper()
        base_gene_up = gene_up_raw.split("*")[0]

        def _rec_matches_gene_pheno(rec_line: str) -> bool:
            header = rec_line.split("→", 1)[0]
            # Strip leading "[Strong] " classification prefix
            if "]" in header:
                header = header.split("]", 1)[1]
            segments = [s.strip() for s in header.split("+")]
            for seg in segments:
                if ":" in seg:
                    g_part, p_part = seg.split(":", 1)
                    g_clean = g_part.strip().upper()
                    if g_clean in (gene_up_raw, base_gene_up):
                        p_low = p_part.lower()
                        return any(k in p_low for k in pheno_keywords)
            return any(k in header.lower() for k in pheno_keywords)

        matched = [r for r in live_recs if _rec_matches_gene_pheno(r)]
        if matched:
            filtered_recs = matched

    monitor_tip = _how_to_monitor(drug.inn_en, pair.gene)
    requires_pre_rx = bool(
        (gene_up in PRE_RX_FATAL_GATE_GENES and pair.clinical_severity == "fatal_toxicity")
        or (drug.inn_en.lower(), gene_up) in MANDATORY_PRE_RX_PAIRS
    )
    is_chronic_tolerated = bool(
        (drug.is_chronic or drug.treatment_stage == "chronic_months")
        and (not effective_using_known or is_exploratory)
    )
    if (
        is_chronic_tolerated
        and pair.gene.upper() in PRE_RX_FATAL_GATE_GENES
        and pair.clinical_severity == "fatal_toxicity"
    ):
        patient_summary = (
            f"{patient_summary} Nota clínica: las reacciones graves asociadas a {pair.gene} se concentran "
            f"principalmente al iniciar el tratamiento (primeras semanas); si ya toleras {drug.inn_es} desde hace meses "
            f"sin erupciones ni fiebre, el riesgo basal es mucho menor."
        )
    tier = _pgx_actionability_tier(
        pair.gene,
        effective_using_known,
        dominant_risk,
        pair.clinical_severity,
        is_chronic_tolerated=is_chronic_tolerated,
        requires_pre_rx_test=requires_pre_rx,
        is_exploratory=is_exploratory,
    )

    guidance = guidance_pre
    if effective_using_known and known_pheno:
        if is_exploratory:
            mod_txt = _assay_modality_label_es(assay_modality)
            spec_exp = get_gene_confirmation_spec(gene_up)
            rec_action = "exploratory_confirm_in_clinical_lab"
            cpic_str = "informational"
            dose_guide = (
                f"Comportamiento esperado si se confirma ({gene_up} {known_pheno}): {expected_behavior_es} "
                f"Conducta ante datos crudos ({mod_txt} · SIN CONFIRMAR): confirmar mediante "
                f"{spec_exp.targeted_test_name_es} (TAT típico: {spec_exp.typical_tat_es}) antes de modificar o suspender {drug.inn_es}."
            )
        elif dominant_risk == "low":
            rec_action = "confirmed_standard_compatible"
            cpic_str = "informational"
            dose_guide = f"Genotipo confirmado {gene_up} {known_pheno}: compatible con pauta habitual de {drug.inn_es} en esta vía."
        elif guidance:
            rec_action = guidance.recommended_action_code
            cpic_str = guidance.cpic_strength
            dose_guide = guidance.dose_guidance_es
        else:
            rec_action = "avoid_drug" if pair.clinical_severity == "fatal_toxicity" else "standard_dose_monitor"
            cpic_str = "strong" if pair.cpic_level == "A" else "moderate"
            dose_guide = pair.clinical_summary_es
    elif requires_pre_rx and not is_chronic_tolerated:
        rec_action = "pre_rx_test_recommended"
        cpic_str = "strong"
        dose_guide = f"Evaluar prueba genética previa de {gene_up} antes de iniciar {drug.inn_es}."
    else:
        rec_action = "population_context_only"
        cpic_str = "informational"
        dose_guide = None

    linked_labs = list(guidance.linked_lab_exam_ids) if guidance else []
    if not linked_labs:
        if gene_up in ("TPMT", "NUDT15", "DPYD"):
            linked_labs = ["cbc_anc"]
        elif gene_up in ("SLCO1B1", "ABCG2"):
            linked_labs = ["cpk"]
        elif gene_up == "CYP3A5":
            linked_labs = ["tacrolimus_trough"]
        elif gene_up == "VKORC1" or (gene_up == "CYP2C9" and drug.inn_en in ("warfarin", "acenocoumarol", "phenprocoumon")):
            linked_labs = ["inr"]
        elif gene_up == "G6PD":
            linked_labs = ["g6pd_hemolysis_screen"]

    constancy = _build_constancy_note_es(
        drug.inn_es,
        gene_up,
        pair.cpic_level,
        known_pheno,
        known_entry.diplotype if known_entry else None,
        known_entry.source_context if known_entry else None,
        "low" if is_exploratory_negative else dominant_risk,
        dose_guide,
        requires_pre_rx and not is_chronic_tolerated,
        is_exploratory=is_exploratory,
        assay_modality=assay_modality,
        technique_limitations_es=technique_limits,
    )
    if is_exploratory and known_pheno:
        mod_txt = _assay_modality_label_es(assay_modality)
        if is_exploratory_negative:
            clinical_detail_final = (
                f"Lectura exploratoria no excluyente ({gene_up} · {mod_txt}): sin variantes en los marcadores evaluados; "
                f"NO confirma metabolización normal ni sustituye prueba clínica. {pair.clinical_summary_es}"
            )
        else:
            clinical_detail_final = (
                f"Comportamiento esperado si se confirma ({gene_up} {known_pheno}"
                + (f" · {known_entry.diplotype}" if (known_entry and known_entry.diplotype) else "")
                + f"): {expected_behavior_es} — Señal en datos crudos SIN CONFIRMAR ({mod_txt}): confirmar en laboratorio PGx clínico antes de modificar pauta."
            )
    elif known_pheno and dominant_risk == "low":
        clinical_detail_final = (
            f"Resultado confirmado ({gene_up} {known_pheno}"
            + (f" · {known_entry.diplotype}" if (known_entry and known_entry.diplotype) else "")
            + f"): compatible con dosificación estándar de {drug.inn_es} en esta vía ({pair.guideline_name})."
        )
    else:
        clinical_detail_final = pair.clinical_summary_es

    # Never emit 1-click switch_drug/dose_adjust structured alternatives from unconfirmed raw genomic data (Lane 2 S4)!
    alts_out = (
        []
        if (is_exploratory and effective_using_known)
        else _structured_alts(
            drug.inn_en,
            pair.gene,
            known_pheno=known_pheno if effective_using_known else None,
            dominant_risk=dominant_risk,
        )
    )

    conf_profile = build_pgx_confidence_profile(
        gene=gene_up,
        drug_inn_es=drug.inn_es,
        drug_inn_en=drug.inn_en,
        profile=profile,
        known_entry=known_entry if known_pheno else None,
        effective_using_known=effective_using_known,
        is_exploratory=is_exploratory,
        is_exploratory_negative=is_exploratory_negative,
        dominant_risk=dominant_risk,
        clinical_severity=pair.clinical_severity,
        requires_pre_rx=requires_pre_rx and not is_chronic_tolerated,
        is_chronic_tolerated=is_chronic_tolerated,
        active_cpic_gene_count=1,
    )

    return PgxFinding(
        finding_id=f"pgx:{drug.inn_en}:{pair.gene}",
        drug_inn_es=drug.inn_es,
        drug_inn_en=drug.inn_en,
        gene=pair.gene,
        cpic_level=pair.cpic_level,
        actionability_tier=tier,
        clinical_severity=pair.clinical_severity,  # type: ignore[arg-type]
        guideline_name=pair.guideline_name,
        guideline_url=live_guideline_url or pair.guideline_url,
        reference_population=biogeog_group,
        reference_population_es=pop_label_es,
        using_known_genotype=effective_using_known,
        known_phenotype=known_pheno,
        known_diplotype=known_entry.diplotype if (known_pheno and known_entry) else None,
        known_activity_score=known_entry.activity_score if (known_pheno and known_entry) else None,
        genotype_source_context=known_entry.source_context if (known_pheno and known_entry) else None,
        evidence_status=evidence_status,
        assay_modality=assay_modality,
        coverage_completeness=coverage_comp,
        phasing_ambiguous=phasing_amb,
        observed_markers_summary=obs_summary,
        technique_limitations_es=technique_limits,
        effective_phenotype=known_pheno if (effective_using_known and not is_exploratory) else None,
        requires_pre_rx_test=requires_pre_rx,
        cpic_recommendation_strength=cpic_str,  # type: ignore[arg-type]
        recommended_action_code=rec_action,  # type: ignore[arg-type]
        dose_guidance_summary_es=dose_guide,
        linked_lab_exam_ids=linked_labs,
        constancy_note_es=constancy,
        actionable_population_pct=actionable_pct,
        dominant_risk_type=dominant_risk,  # type: ignore[arg-type]
        phenotype_distribution=dist,
        population_comparison=comparisons,
        patient_summary_es=patient_summary,
        caregiver_summary_es=_caregiver_pgx_summary(
            drug.inn_es,
            pair.gene,
            actionable_pct,
            dominant_risk,
            effective_using_known,
            known_pheno,
            monitor_tip,
            pair.clinical_severity,
            is_exploratory=is_exploratory,
            assay_modality=assay_modality,
        ),
        how_to_monitor_without_test_es=monitor_tip,
        sns_spain_note_es=_sns_spain_note(pair.gene, country),
        clinical_detail_es=clinical_detail_final,
        structured_alternatives=alts_out,
        cpic_recommendations_raw=filtered_recs[:6],
        data_source="hybrid" if has_live_cpic else "curated_population",
        confidence_profile=conf_profile,
    )


async def analyze_drug_pgx(
    drug: NormalizedDrug,
    profile: PatientProfileInput,
    country: CountryInfo,
    use_live: bool = True,
    prefetched_cpic: dict | None = None,
    use_prefetched_cpic: bool = False,
) -> tuple[list[PgxFinding], str]:
    """Return (findings, cpic_source_status)."""
    biogeog_group = profile.biogeographical_group or country.primary_group
    if biogeog_group not in BIOGEOGRAPHICAL_GROUP_LABELS_ES:
        biogeog_group = country.primary_group

    known_map: dict[str, PhenotypeCode] = {}
    known_meta_map: dict[str, KnownGenotypeInput] = {}
    for g in profile.known_genotypes:
        g_norm = normalize_pgx_gene(g.gene)
        if g.phenotype:
            known_map[g_norm] = g.phenotype
            known_meta_map[g_norm] = g

    is_pediatric = profile.age_band == "0-17"
    cube_cpic = prefetched_cpic if use_prefetched_cpic else await async_cube_get_cpic(drug.inn_en)
    live_pairs: list[dict] = []
    recs_raw: list[dict] = []
    cpic_status: str = "offline"

    if cube_cpic and not use_live:
        live_pairs = list(cube_cpic.get("pairs") or [])
        recs_raw = list(cube_cpic.get("recommendations_adult") or [])
        cpic_status = "offline"
    elif use_live:
        live_pairs, cpic_status = await fetch_cpic_pairs(drug.inn_en, rxcui=drug.rxcui, use_live=True)
        if not live_pairs and cube_cpic:
            live_pairs = list(cube_cpic.get("pairs") or [])
            recs_raw = list(cube_cpic.get("recommendations_adult") or [])
            cpic_status = "cache"

    live_recs_by_gene: dict[str, list[str]] = {}
    live_url_by_key: dict[str, str] = {}

    if live_pairs:
        if not recs_raw and use_live:
            drug_id = live_pairs[0].get("drugid")
            if drug_id:
                recs_raw = await fetch_cpic_recommendations(
                    str(drug_id),
                    pediatric=is_pediatric,
                    use_live=use_live,
                )
        for rec in recs_raw:
            formatted = _format_cpic_rec_tuple(rec)
            if not formatted:
                continue
            genes_in_rec, line = formatted
            for gene_sym in genes_in_rec:
                bucket = live_recs_by_gene.setdefault(gene_sym, [])
                if line not in bucket:
                    bucket.append(line)
        for p in live_pairs:
            g = str(p.get("genesymbol", "")).upper()
            if g and p.get("guideline_url"):
                live_url_by_key[g] = str(p["guideline_url"])

    findings: list[PgxFinding] = []
    covered_keys: set[tuple[str, str]] = set()

    # 1. Curated CPIC/FDA/AEMPS pairs enriched with live CPIC recommendations
    for curated in CURATED_CPIC_BY_DRUG.get(drug.inn_en, []):
        gene_up = curated.gene.upper()
        base_gene = gene_up.split("*")[0]
        covered_keys.add((gene_up, curated.guideline_name))
        covered_keys.add((base_gene, ""))
        has_live = any(
            str(p.get("genesymbol", "")).upper() in (gene_up, base_gene) for p in live_pairs
        )
        recs = live_recs_by_gene.get(gene_up) or live_recs_by_gene.get(base_gene) or []
        live_url = live_url_by_key.get(gene_up) or live_url_by_key.get(base_gene)
        findings.append(
            _summarize_curated_pair(
                drug=drug,
                pair=curated,
                biogeog_group=biogeog_group,
                country=country,
                known_map=known_map,
                known_meta_map=known_meta_map,
                live_recs=recs,
                live_guideline_url=live_url,
                has_live_cpic=has_live,
                profile=profile,
            )
        )

    # 2. Additional Level A/B pairs discovered live from CPIC API
    for lp in live_pairs:
        gene_up = str(lp.get("genesymbol") or "").upper()
        gid = str(lp.get("guidelineid") or "")
        if not gene_up or (gene_up, "") in covered_keys or (gene_up, gid) in covered_keys:
            continue
        covered_keys.add((gene_up, gid))
        level = str(lp.get("cpiclevel") or "A")
        gname = lp.get("guideline_name") or f"CPIC Guideline ({gene_up} - {drug.inn_es})"
        gurl = lp.get("guideline_url")
        dist = _build_distribution(gene_up, biogeog_group, {})
        comparisons = _build_comparisons(gene_up, biogeog_group, country, {})
        non_normal_pct = round(sum(x.frequency_pct for x in dist if x.phenotype not in ("NM", "NEG")), 1)
        recs = live_recs_by_gene.get(gene_up, [])
        known_pheno = _normalize_known_pheno(gene_up, known_map)

        is_high_risk_gene = any(gene_up.startswith(p) for p in ("HLA-", "DPYD", "TPMT", "NUDT15", "G6PD", "MT-RNR1"))
        severity = "fatal_toxicity" if is_high_risk_gene else ("high_impact" if level.startswith("A") else "moderate")

        known_entry = known_meta_map.get(gene_up)
        is_exp_live = bool(known_pheno and known_entry and known_entry.evidence_status == "exploratory_raw_unconfirmed")
        assay_mod_live: PgxAssayModality | None = known_entry.assay_modality if (known_pheno and known_entry) else None
        cov_live: PgxCoverageCompleteness | None = known_entry.coverage_completeness if (known_pheno and known_entry) else None
        phase_live = bool(known_entry.phasing_ambiguous) if (known_pheno and known_entry) else False
        limits_live = _build_technique_limitations_es(gene_up, assay_mod_live, cov_live, phase_live) if is_exp_live else None

        if known_pheno:
            if gene_up == "CYP3A5":
                raw_dom_risk = "efficacy_loss" if known_pheno in ("NM", "IM") else "low"
            else:
                raw_dom_risk = "both" if known_pheno not in ("NM", "NEG") else "low"
        else:
            raw_dom_risk = "low"

        is_exp_neg_live = bool(is_exp_live and raw_dom_risk == "low")
        eff_using_live = bool(known_pheno) and not is_exp_neg_live
        is_chronic_tol = bool((drug.is_chronic or drug.treatment_stage == "chronic_months") and (not eff_using_live or is_exp_live))

        if eff_using_live and known_pheno:
            dom_risk = raw_dom_risk
            if is_exp_live:
                mod_txt = _assay_modality_label_es(assay_mod_live)
                patient_txt = (
                    f"Tu archivo de datos crudos ({mod_txt}) sugiere una posible variante en {gene_up} "
                    f"({patient_phenotype_label_es(gene_up, known_pheno)}), pero requiere confirmación en laboratorio "
                    f"clínico antes de ajustar o suspender {drug.inn_es}."
                )
            else:
                patient_txt = (
                    f"Con tu resultado ingresado ({gene_up}: {patient_phenotype_label_es(gene_up, known_pheno)}), "
                    + (
                        f"no se anticipa alteración genética mayor para {drug.inn_es} en esta vía."
                        if dom_risk == "low"
                        else f"{drug.inn_es} cuenta con guía CPIC Nivel {level}. Revisa las recomendaciones con tu médico o farmacéutico."
                    )
                )
        else:
            prefix_exp = (
                f"En tu archivo de datos crudos ({_assay_modality_label_es(assay_mod_live)}) no se detectaron variantes "
                f"en los sitios cubiertos de {gene_up}, pero NO sustituye un examen clínico validado. "
                if is_exp_neg_live
                else ""
            )
            patient_txt = (
                prefix_exp
                + f"{drug.inn_es} cuenta con una guía farmacogenómica CPIC (Nivel {level}) vinculada al gen {gene_up}. "
                f"Existen variantes poblacionales relevantes que pueden modificar su eficacia o tolerabilidad."
            )
            dom_risk = "both" if (non_normal_pct >= 10.0 or level.startswith("A")) else "low"

        monitor_tip = _how_to_monitor(drug.inn_en, gene_up)
        if non_normal_pct == 0.0 and not eff_using_live and not is_high_risk_gene:
            dom_risk = "low"
            tier = "reference_only"
        else:
            tier = _pgx_actionability_tier(
                gene_up,
                eff_using_live,
                dom_risk,
                clinical_severity=severity,
                is_chronic_tolerated=is_chronic_tol,
                is_exploratory=is_exp_live,
            )

        rec_code_live = (
            "exploratory_confirm_in_clinical_lab"
            if (is_exp_live and eff_using_live)
            else ("confirmed_standard_compatible" if (eff_using_live and dom_risk == "low") else "population_context_only")
        )

        live_conf_profile = build_pgx_confidence_profile(
            gene=gene_up,
            drug_inn_es=drug.inn_es,
            drug_inn_en=drug.inn_en,
            profile=profile,
            known_entry=known_entry if known_pheno else None,
            effective_using_known=eff_using_live,
            is_exploratory=is_exp_live,
            is_exploratory_negative=is_exp_neg_live,
            dominant_risk=dom_risk,
            clinical_severity=severity,
            requires_pre_rx=bool(is_high_risk_gene and not is_chronic_tol),
            is_chronic_tolerated=is_chronic_tol,
            active_cpic_gene_count=1,
        )

        findings.append(
            PgxFinding(
                finding_id=f"pgx:{drug.inn_en}:{gene_up}",
                drug_inn_es=drug.inn_es,
                drug_inn_en=drug.inn_en,
                gene=gene_up,
                cpic_level=level,
                actionability_tier=tier,
                clinical_severity=severity,  # type: ignore[arg-type]
                guideline_name=str(gname),
                guideline_url=str(gurl) if gurl else None,
                reference_population=biogeog_group,
                reference_population_es=BIOGEOGRAPHICAL_GROUP_LABELS_ES.get(biogeog_group, biogeog_group),
                using_known_genotype=eff_using_live,
                known_phenotype=known_pheno,
                known_diplotype=known_entry.diplotype if (known_pheno and known_entry) else None,
                known_activity_score=known_entry.activity_score if (known_pheno and known_entry) else None,
                genotype_source_context=known_entry.source_context if (known_pheno and known_entry) else None,
                evidence_status=known_entry.evidence_status if (known_pheno and known_entry) else None,
                assay_modality=assay_mod_live,
                coverage_completeness=cov_live,
                phasing_ambiguous=phase_live,
                observed_markers_summary=known_entry.observed_markers_summary if (known_pheno and known_entry) else None,
                technique_limitations_es=limits_live,
                effective_phenotype=known_pheno if (eff_using_live and not is_exp_live) else None,
                recommended_action_code=rec_code_live,  # type: ignore[arg-type]
                actionable_population_pct=non_normal_pct,
                dominant_risk_type=dom_risk,  # type: ignore[arg-type]
                phenotype_distribution=dist,
                population_comparison=comparisons,
                patient_summary_es=patient_txt,
                caregiver_summary_es=_caregiver_pgx_summary(
                    drug.inn_es,
                    gene_up,
                    non_normal_pct,
                    dom_risk,
                    eff_using_live,
                    known_pheno,
                    monitor_tip,
                    severity,
                    is_exploratory=is_exp_live,
                    assay_modality=assay_mod_live,
                ),
                how_to_monitor_without_test_es=monitor_tip,
                sns_spain_note_es=_sns_spain_note(gene_up, country),
                clinical_detail_es=(
                    f"Par gen–fármaco obtenido desde CPIC API ({gene_up} / {drug.inn_en}, Nivel {level}). "
                    + (recs[0] if recs else "Consultar guía oficial CPIC para ajuste según diplotipo.")
                ),
                structured_alternatives=(
                    []
                    if (is_exp_live and eff_using_live)
                    else _structured_alts(drug.inn_en, gene_up, known_pheno=known_pheno if eff_using_live else None, dominant_risk=dom_risk)
                ),
                cpic_recommendations_raw=recs[:6],
                data_source="cpic_live",
                confidence_profile=live_conf_profile,
            )
        )

    return findings, cpic_status
