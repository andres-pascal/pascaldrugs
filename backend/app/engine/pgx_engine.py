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
) -> ActionabilityTier:
    """Anti-false-alarm & Zero-False-Red rule (PGx 2.0):
    - Known positive/actionable genotype -> 'avoid_modify' (priority).
    - Known confirmed compatible genotype (NEG / NM -> dominant_risk == 'low') -> 'reference_only'
      (NEVER trigger Pre-Rx fatal hold when the patient already tested NEG/NM!).
    - Untested Pre-Rx fatal gate (HLA/DPYD/TPMT/NUDT15/POLG) OR mandatory pre-Rx CYP test
      (siponimod/mavacamten/eliglustat/pimozide/tetrabenazine/CFTR) -> 'avoid_modify' ONLY on de novo start.
    - All other untested population-only PGx -> 'pgx_population_context'.
    """
    if using_known_genotype:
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
        "unknown": "perfil ingresado",
    }.get(src or "", "perfil ingresado")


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
) -> str | None:
    level_lbl = f"CPIC Nivel {cpic_level}" if cpic_level in ("A", "A/B", "B") else cpic_level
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
) -> str:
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

    known_pheno = _normalize_known_pheno(pair.gene, known_map)
    if known_pheno:
        risk_for_known = effective_risk_map.get(known_pheno, "normal")
        label_known = patient_phenotype_label_es(pair.gene, known_pheno)
        if risk_for_known == "efficacy_loss":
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
    if known_pheno and live_recs:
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
        gene_up = pair.gene.upper()
        base_gene_up = gene_up.split("*")[0]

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
                    if g_clean in (gene_up, base_gene_up):
                        p_low = p_part.lower()
                        return any(k in p_low for k in pheno_keywords)
            return any(k in header.lower() for k in pheno_keywords)

        matched = [r for r in live_recs if _rec_matches_gene_pheno(r)]
        if matched:
            filtered_recs = matched

    monitor_tip = _how_to_monitor(drug.inn_en, pair.gene)
    gene_up = normalize_pgx_gene(pair.gene)
    known_entry = known_meta_map.get(gene_up)
    requires_pre_rx = bool(
        (gene_up in PRE_RX_FATAL_GATE_GENES and pair.clinical_severity == "fatal_toxicity")
        or (drug.inn_en.lower(), gene_up) in MANDATORY_PRE_RX_PAIRS
    )
    is_chronic_tolerated = bool(
        (drug.is_chronic or drug.treatment_stage == "chronic_months") and not known_pheno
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
        bool(known_pheno),
        dominant_risk,
        pair.clinical_severity,
        is_chronic_tolerated=is_chronic_tolerated,
        requires_pre_rx_test=requires_pre_rx,
    )

    guidance = get_pgx_action_guidance(drug.inn_en, gene_up, known_pheno) if known_pheno else None
    if known_pheno:
        if dominant_risk == "low":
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
        dominant_risk,
        dose_guide,
        requires_pre_rx and not is_chronic_tolerated,
    )
    clinical_detail_final = (
        f"Resultado confirmado ({gene_up} {known_pheno}"
        + (f" · {known_entry.diplotype}" if (known_entry and known_entry.diplotype) else "")
        + f"): compatible con dosificación estándar de {drug.inn_es} en esta vía ({pair.guideline_name})."
        if (known_pheno and dominant_risk == "low")
        else pair.clinical_summary_es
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
        using_known_genotype=bool(known_pheno),
        known_phenotype=known_pheno,
        known_diplotype=known_entry.diplotype if (known_pheno and known_entry) else None,
        known_activity_score=known_entry.activity_score if (known_pheno and known_entry) else None,
        genotype_source_context=known_entry.source_context if (known_pheno and known_entry) else None,
        effective_phenotype=known_pheno,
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
            drug.inn_es, pair.gene, actionable_pct, dominant_risk, bool(known_pheno), known_pheno, monitor_tip, pair.clinical_severity
        ),
        how_to_monitor_without_test_es=monitor_tip,
        sns_spain_note_es=_sns_spain_note(pair.gene, country),
        clinical_detail_es=clinical_detail_final,
        structured_alternatives=_structured_alts(drug.inn_en, pair.gene, known_pheno=known_pheno, dominant_risk=dominant_risk),
        cpic_recommendations_raw=filtered_recs[:6],
        data_source="hybrid" if has_live_cpic else "curated_population",
    )


async def analyze_drug_pgx(
    drug: NormalizedDrug,
    profile: PatientProfileInput,
    country: CountryInfo,
    use_live: bool = True,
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
    cube_cpic = await async_cube_get_cpic(drug.inn_en)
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
        is_chronic_tol = bool((drug.is_chronic or drug.treatment_stage == "chronic_months") and not known_pheno)
        if known_pheno:
            if gene_up == "CYP3A5":
                dom_risk = "efficacy_loss" if known_pheno in ("NM", "IM") else "low"
            else:
                dom_risk = "both" if known_pheno not in ("NM", "NEG") else "low"
            patient_txt = (
                f"Con tu resultado ingresado ({gene_up}: {patient_phenotype_label_es(gene_up, known_pheno)}), "
                + (
                    f"no se anticipa alteración genética mayor para {drug.inn_es} en esta vía."
                    if dom_risk == "low"
                    else f"{drug.inn_es} cuenta con guía CPIC Nivel {level}. Revisa las recomendaciones con tu médico o farmacéutico."
                )
            )
        else:
            patient_txt = (
                f"{drug.inn_es} cuenta con una guía farmacogenómica CPIC (Nivel {level}) vinculada al gen {gene_up}. "
                f"Existen variantes poblacionales relevantes que pueden modificar su eficacia o tolerabilidad."
            )
            dom_risk = "both" if (non_normal_pct >= 10.0 or level.startswith("A")) else "low"

        monitor_tip = _how_to_monitor(drug.inn_en, gene_up)
        if non_normal_pct == 0.0 and not known_pheno and not is_high_risk_gene:
            dom_risk = "low"
            tier = "reference_only"
        else:
            tier = _pgx_actionability_tier(
                gene_up,
                bool(known_pheno),
                dom_risk,
                clinical_severity=severity,
                is_chronic_tolerated=is_chronic_tol,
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
                using_known_genotype=bool(known_pheno),
                known_phenotype=known_pheno,
                known_diplotype=known_entry.diplotype if (known_pheno and known_entry) else None,
                known_activity_score=known_entry.activity_score if (known_pheno and known_entry) else None,
                genotype_source_context=known_entry.source_context if (known_pheno and known_entry) else None,
                effective_phenotype=known_pheno,
                recommended_action_code="confirmed_standard_compatible" if (known_pheno and dom_risk == "low") else "population_context_only",
                actionable_population_pct=non_normal_pct,
                dominant_risk_type=dom_risk,  # type: ignore[arg-type]
                phenotype_distribution=dist,
                population_comparison=comparisons,
                patient_summary_es=patient_txt,
                caregiver_summary_es=_caregiver_pgx_summary(
                    drug.inn_es, gene_up, non_normal_pct, dom_risk, bool(known_pheno), known_pheno, monitor_tip, severity
                ),
                how_to_monitor_without_test_es=monitor_tip,
                sns_spain_note_es=_sns_spain_note(gene_up, country),
                clinical_detail_es=(
                    f"Par gen–fármaco obtenido desde CPIC API ({gene_up} / {drug.inn_en}, Nivel {level}). "
                    + (recs[0] if recs else "Consultar guía oficial CPIC para ajuste según diplotipo.")
                ),
                structured_alternatives=_structured_alts(drug.inn_en, gene_up, known_pheno=known_pheno, dominant_risk=dom_risk),
                cpic_recommendations_raw=recs[:6],
                data_source="cpic_live",
            )
        )

    return findings, cpic_status
