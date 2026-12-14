"""Drug normalization engine: 1->N FDC expansion, dose parsing, hidden duplication detection & purpose/discontinuation enrichment."""

import asyncio

from app.clients.http_cache import FetchStatus
from app.clients.rxnorm import lookup_ingredients_by_name
from app.data.conditions_es import INDICATION_CATALOG
from app.data.supplements_catalog import (
    get_product_category,
    get_supplement_subtype,
    resolve_effective_product_category,
)
from app.data.drugs_es import (
    DRUG_BY_INN_EN,
    extract_dose_info,
    find_local_combo,
    find_local_drug,
    normalize_text,
    split_multi_drug_input,
)
from app.data.transversal_meta import (
    DISCONTINUATION_LABELS_ES,
    get_transversal_meta,
    resolve_horizon_and_goal,
)
from app.schemas import (
    DuplicateIngredientAlert,
    MedicationCaseItem,
    NormalizedDrug,
    PrescriptionSource,
    TreatmentStage,
)


def _enrich_drug(
    drug: NormalizedDrug,
    parsed_dose_mg: float | None,
    raw_dose_text: str | None,
    purpose_code: str | None,
    purpose_free_es: str | None,
    prescriber_tag: str | None,
    treatment_stage: TreatmentStage | None = None,
    prescription_source: PrescriptionSource = "prescribed_md",
    age_band: str = "40-64",
) -> NormalizedDrug:
    meta = get_transversal_meta(drug.inn_en, drug.therapeutic_class_es)
    drug.patient_role_es = meta.patient_role_es
    drug.default_indications = list(meta.default_indications)

    # Resolve temporal treatment stage, prescription origin & paused status
    stage: TreatmentStage = treatment_stage or ("chronic_months" if drug.is_chronic else "to_start")
    drug.treatment_stage = stage
    drug.prescription_source = prescription_source
    drug.is_paused_by_md = stage == "paused_md"
    if stage == "chronic_months":
        drug.is_chronic = True

    # Contextual discontinuation safety (v1.0.6):
    # - Never mark Aspirin as "never_stop_abruptly" in children <18 (Reye risk!) or analgesic purpose!
    # - Never mark unstarted (`to_start`) medications or `prn_otc` meds as "never_stop_abruptly"
    #   (you cannot "abruptly stop" a medication you haven't started yet!).
    disc_cls = meta.discontinuation_class
    disc_note = meta.discontinuation_note_es
    if drug.inn_en == "aspirin" and (age_band == "0-17" or purpose_code == "pain_inflammation"):
        disc_cls = "symptom_driven_prn"
        disc_note = (
            "EVITAR en niños y adolescentes con fiebre o cuadros virales por riesgo de síndrome de Reye."
            if age_band == "0-17"
            else "Uso analgésico puntual; evitar duplicar con otros antiinflamatorios."
        )
    elif treatment_stage in ("to_start", "prn_otc") and not drug.is_chronic and disc_cls == "never_stop_abruptly":
        disc_cls = "md_guided_pause_possible"
        if drug.inn_en in (
            "prednisone", "prednisolone", "dexamethasone", "diazepam", "clonazepam",
            "lorazepam", "alprazolam", "lormetazepam", "clorazepate", "clotiazepam",
            "bromazepam", "zolpidem", "zopiclone",
        ):
            disc_note = "En ciclos breves recién iniciados sigue los días indicados en tu receta (el descenso gradual aplica cuando se usa de forma continua por semanas)."
        else:
            disc_note = f"Por iniciar: confirma primero la seguridad de la pauta antes de la primera dosis. {disc_note}"

    drug.discontinuation_class = disc_cls  # type: ignore[arg-type]
    drug.discontinuation_label_es = DISCONTINUATION_LABELS_ES.get(
        disc_cls, DISCONTINUATION_LABELS_ES["md_guided_pause_possible"]
    )
    drug.discontinuation_note_es = disc_note
    drug.expected_harmless_es = list(meta.expected_harmless_es)
    drug.parsed_dose_mg = parsed_dose_mg
    drug.raw_dose_text = raw_dose_text
    drug.prescriber_tag = prescriber_tag

    resolved_code = purpose_code
    if not resolved_code and len(meta.default_indications) == 1:
        resolved_code = meta.default_indications[0]
    drug.purpose_code = resolved_code
    if purpose_free_es and purpose_free_es.strip():
        drug.purpose_plain_es = purpose_free_es.strip()
        drug.purpose_clinical_es = purpose_free_es.strip()
    elif resolved_code and resolved_code in INDICATION_CATALOG:
        ind = INDICATION_CATALOG[resolved_code]
        drug.purpose_plain_es = ind.plain_es
        drug.purpose_clinical_es = ind.clinical_es

    (
        goal,
        goal_label,
        onset_es,
        how_works_es,
        horizon_cls,
        reassess_es,
        washout_es,
        narrow_ti_es,
    ) = resolve_horizon_and_goal(drug.inn_en, drug.purpose_code, drug.is_chronic)
    eff_cat, eff_sub, is_dual, reg_note, rx_disp = resolve_effective_product_category(
        drug.inn_en,
        drug.input_query,
        drug.matched_brand_or_synonym,
    )
    drug.product_category = eff_cat
    drug.supplement_subtype = eff_sub
    drug.dual_regulatory_status = is_dual
    drug.regulatory_status_note_es = reg_note
    if eff_cat == "medication" and rx_disp:
        drug.inn_es = rx_disp
        if "suplemento" in drug.therapeutic_class_es.lower():
            drug.therapeutic_class_es = drug.therapeutic_class_es.replace("Suplemento", "Medicamento registrado").replace("suplemento", "medicamento registrado")
        if "suplemento" in drug.patient_role_es.lower():
            drug.patient_role_es = drug.patient_role_es.replace("Suplemento", "Medicamento").replace("suplemento", "medicamento")
    drug.therapeutic_goal = goal  # type: ignore[assignment]
    drug.therapeutic_goal_label_es = goal_label
    drug.onset_short_es = onset_es
    drug.how_to_know_works_es = how_works_es
    drug.horizon_class = horizon_cls  # type: ignore[assignment]
    drug.reassessment_note_es = reassess_es
    drug.washout_note_es = washout_es
    drug.narrow_therapeutic_index_note_es = narrow_ti_es
    return drug


async def normalize_single_input(
    query: str,
    country_iso2: str = "CL",
    is_chronic: bool = False,
    treatment_stage: TreatmentStage | None = None,
    prescription_source: PrescriptionSource = "prescribed_md",
    purpose_code: str | None = None,
    purpose_free_es: str | None = None,
    explicit_dose_text: str | None = None,
    prescriber_tag: str | None = None,
    age_band: str = "40-64",
    use_live: bool = True,
) -> tuple[list[NormalizedDrug], list[str], FetchStatus]:
    cleaned_raw = query.strip()
    if not cleaned_raw:
        return [], [], "not_found"

    # Extract optional dose from either explicit field or embedded in drug string (e.g. "Simvastatina 10 mg")
    name_no_dose, parsed_mg, raw_dose = extract_dose_info(cleaned_raw)
    if explicit_dose_text and explicit_dose_text.strip():
        _, exp_mg, exp_raw = extract_dose_info(explicit_dose_text.strip())
        parsed_mg = exp_mg if exp_mg is not None else parsed_mg
        raw_dose = exp_raw or explicit_dose_text.strip()

    # 1. Fixed-Dose Combination (FDC) catalog expansion (e.g. Pylera -> 3 drugs!)
    combo = find_local_combo(name_no_dose)
    if not combo and "(" in name_no_dose:
        combo = find_local_combo(name_no_dose.split("(", 1)[0].strip())
    if combo:
        expanded: list[NormalizedDrug] = []
        combo_display = combo.brand_display
        if combo_display.startswith("Antigripal combinado (") and name_no_dose:
            combo_display = f"{name_no_dose} ({combo_display.split('(', 1)[1]}"
        for inn in combo.ingredients_en:
            entry = DRUG_BY_INN_EN.get(inn)
            if entry:
                d = NormalizedDrug(
                    input_query=cleaned_raw,
                    inn_en=entry.inn_en,
                    inn_es=entry.inn_es,
                    rxcui=entry.rxcui,
                    atc_code=entry.atc_code,
                    therapeutic_class_es=entry.therapeutic_class_es,
                    matched_brand_or_synonym=cleaned_raw,
                    source_combo_brand=combo_display,
                    is_chronic=is_chronic,
                    resolution_source="local_catalog",
                    resolved=True,
                )
                expanded.append(
                    _enrich_drug(
                        d,
                        None,
                        # Do NOT clone combined FDC dose ratios (e.g. "50/12.5 mg", "300/300/50 mg") onto individual ingredients!
                        None if len(combo.ingredients_en) > 1 else raw_dose,
                        purpose_code,
                        purpose_free_es,
                        prescriber_tag,
                        treatment_stage,
                        prescription_source,
                        age_band,
                    )
                )
        return expanded, [combo.note_es], "not_found"

    # 2. Local single-ingredient catalog (country-scoped brands + exact + bounded typo match)
    local_entry, matched_alias = find_local_drug(name_no_dose, country_iso2=country_iso2)
    if local_entry:
        d = NormalizedDrug(
            input_query=cleaned_raw,
            inn_en=local_entry.inn_en,
            inn_es=local_entry.inn_es,
            rxcui=local_entry.rxcui,
            atc_code=local_entry.atc_code,
            therapeutic_class_es=local_entry.therapeutic_class_es,
            matched_brand_or_synonym=matched_alias,
            is_chronic=is_chronic,
            resolution_source="local_catalog",
            resolved=True,
        )
        return (
            [
                _enrich_drug(
                    d,
                    parsed_mg,
                    raw_dose,
                    purpose_code,
                    purpose_free_es,
                    prescriber_tag,
                    treatment_stage,
                    prescription_source,
                    age_band,
                )
            ],
            [],
            "not_found",
        )

    # 3. RxNav / RxNorm lookup (checks warm SQLite cache even when use_live=False; expands ALL IN ingredients!)
    rx_list, rx_status = await lookup_ingredients_by_name(name_no_dose, use_live=use_live)
    if rx_list:
        out: list[NormalizedDrug] = []
        notes: list[str] = []
        is_rx_combo = len(rx_list) > 1
        for rx in rx_list:
            inn_en = str(rx.get("inn_en") or "").lower()
            if not inn_en:
                continue
            mapped_local = DRUG_BY_INN_EN.get(inn_en)
            if mapped_local:
                d = NormalizedDrug(
                    input_query=cleaned_raw,
                    inn_en=mapped_local.inn_en,
                    inn_es=mapped_local.inn_es,
                    rxcui=rx.get("rxcui") or mapped_local.rxcui,
                    atc_code=rx.get("atc_code") or mapped_local.atc_code,
                    therapeutic_class_es=mapped_local.therapeutic_class_es,
                    matched_brand_or_synonym=cleaned_raw,
                    source_combo_brand=cleaned_raw if is_rx_combo else None,
                    is_chronic=is_chronic,
                    resolution_source="hybrid",
                    resolved=True,
                )
            else:
                d = NormalizedDrug(
                    input_query=cleaned_raw,
                    inn_en=inn_en,
                    inn_es=inn_en.capitalize(),
                    rxcui=rx.get("rxcui"),
                    atc_code=rx.get("atc_code"),
                    therapeutic_class_es="Medicamento normalizado vía RxNorm (cobertura parcial)",
                    matched_brand_or_synonym=cleaned_raw if name_no_dose.lower() != inn_en else None,
                    source_combo_brand=cleaned_raw if is_rx_combo else None,
                    is_chronic=is_chronic,
                    resolution_source="rxnorm_live",
                    resolved=True,
                )
            out.append(
                _enrich_drug(
                    d,
                    None if is_rx_combo else parsed_mg,
                    raw_dose,
                    purpose_code,
                    purpose_free_es,
                    prescriber_tag,
                    treatment_stage,
                    prescription_source,
                    age_band,
                )
            )
        if is_rx_combo and out:
            names = " + ".join(x.inn_es for x in out)
            notes.append(f"{cleaned_raw} fue expandido vía RxNorm a {len(out)} principios activos: {names}.")
        return out, notes, rx_status

    return (
        [
            NormalizedDrug(
                input_query=cleaned_raw,
                inn_en=name_no_dose.lower(),
                inn_es=cleaned_raw,
                rxcui=None,
                atc_code=None,
                therapeutic_class_es="No encontrado en catálogo local ni RxNorm",
                is_chronic=is_chronic,
                prescription_source=prescription_source,
                resolution_source="unresolved",
                resolved=False,
            )
        ],
        [],
        rx_status,
    )


async def normalize_drugs(
    queries: list[str],
    chronic_queries: list[str] | None = None,
    medication_entries: list[MedicationCaseItem] | None = None,
    country_iso2: str = "CL",
    age_band: str = "40-64",
    use_live: bool = True,
) -> tuple[
    list[NormalizedDrug],
    list[str],
    list[str],
    list[DuplicateIngredientAlert],
    list[FetchStatus],
]:
    """Return (resolved_drugs, unresolved_inputs, combo_expansions_es, duplicate_alerts, rxnorm_statuses)."""
    chronic_norms = {normalize_text(c) for c in (chronic_queries or []) if c.strip()}
    entry_by_norm: dict[str, MedicationCaseItem] = {}
    for item in medication_entries or []:
        entry_by_norm[normalize_text(item.name)] = item
        if item.status == "chronic":
            chronic_norms.add(normalize_text(item.name))

    expanded_inputs: list[tuple[str, bool, MedicationCaseItem | None]] = []
    for raw in queries:
        if not raw.strip():
            continue
        raw_norm = normalize_text(raw)
        entry_meta = entry_by_norm.get(raw_norm)
        is_chr = raw_norm in chronic_norms or (entry_meta is not None and entry_meta.status == "chronic")
        for part in split_multi_drug_input(raw):
            part_norm = normalize_text(part)
            part_meta = entry_by_norm.get(part_norm) or entry_meta
            expanded_inputs.append(
                (part, is_chr or (part_norm in chronic_norms), part_meta)
            )

    def _resolve_stage(is_chr: bool, meta: MedicationCaseItem | None) -> TreatmentStage | None:
        if meta and meta.treatment_stage:
            return meta.treatment_stage
        if meta and meta.status == "otc_supplement":
            return "prn_otc"
        if is_chr:
            return "chronic_months"
        return None

    batch = await asyncio.gather(
        *(
            normalize_single_input(
                q,
                country_iso2=country_iso2,
                is_chronic=is_chr,
                treatment_stage=_resolve_stage(is_chr, meta),
                prescription_source=meta.prescription_source if meta else "prescribed_md",
                purpose_code=meta.purpose_code if meta else None,
                purpose_free_es=meta.purpose_free_es if meta else None,
                explicit_dose_text=meta.dose_text if meta else None,
                prescriber_tag=meta.prescriber_tag if meta else None,
                age_band=age_band,
                use_live=use_live,
            )
            for q, is_chr, meta in expanded_inputs
        )
    )

    resolved: list[NormalizedDrug] = []
    unresolved: list[str] = []
    combo_notes: list[str] = []
    rx_statuses: list[FetchStatus] = []
    seen_inn: dict[str, NormalizedDrug] = {}
    inputs_per_inn: dict[str, list[str]] = {}

    for drugs_list, notes, rx_status in batch:
        if rx_status != "not_found":
            rx_statuses.append(rx_status)
        for n in notes:
            if n not in combo_notes:
                combo_notes.append(n)
        for drug in drugs_list:
            if not drug.resolved:
                if drug.input_query not in unresolved:
                    unresolved.append(drug.input_query)
                continue
            inputs_per_inn.setdefault(drug.inn_en, []).append(drug.input_query)
            if drug.inn_en not in seen_inn:
                seen_inn[drug.inn_en] = drug
                resolved.append(drug)
            else:
                # Merge chronic flag & dose if second occurrence had them
                existing = seen_inn[drug.inn_en]
                if drug.is_chronic:
                    existing.is_chronic = True
                if existing.parsed_dose_mg is None and drug.parsed_dose_mg is not None:
                    existing.parsed_dose_mg = drug.parsed_dose_mg
                    existing.raw_dose_text = drug.raw_dose_text
                if existing.prescription_source == "prescribed_md" and drug.prescription_source != "prescribed_md":
                    existing.prescription_source = drug.prescription_source

    # CRITICAL PATIENT-SAFETY FEATURE: Detect hidden active-ingredient duplications (e.g. Lipitor + Atorvastatina or Zaldiar + Tapsin = double Paracetamol!)
    duplicate_alerts: list[DuplicateIngredientAlert] = []
    for inn_en, raw_sources in inputs_per_inn.items():
        if len(raw_sources) >= 2:
            drug = seen_inn[inn_en]
            unique_labels = list(dict.fromkeys(raw_sources))
            names_joined = " + ".join(unique_labels)
            is_paracetamol = inn_en == "acetaminophen"
            is_vit_d = inn_en == "vitamin d"
            if is_vit_d:
                duplicate_alerts.append(
                    DuplicateIngredientAlert(
                        inn_en=inn_en,
                        inn_es=drug.inn_es,
                        source_inputs=unique_labels,
                        severity="moderate",
                        title_es=f"Vitamina D presente en dos productos ({names_joined}): verificar dosis total acumulada",
                        patient_summary_es=(
                            f"Tanto {names_joined} aportan Vitamina D3 (por ejemplo en combinación semanal para huesos + calcio diario con vitamina D). "
                            "Suele ser compatible siempre que la suma total diaria no supere las 4.000 UI/día; NO suspendas tu medicamento de osteoporosis por tu cuenta."
                        ),
                        caregiver_action_es=(
                            f"Confirmar en control o farmacia la suma total de UI de vitamina D entre {names_joined} (si se desea simplificar, preguntar por calcio sin vitamina D extra)."
                        ),
                        clinical_detail_es=(
                            f"Solapamiento de colecalciferol (Vitamina D) en {names_joined}. Habitualmente aceptable en osteoporosis siempre que la ingesta acumulada diaria permanezca ≤4.000 UI/día; monitorizar 25-OH-VitD/calcemia según pauta."
                        ),
                    )
                )
            else:
                duplicate_alerts.append(
                    DuplicateIngredientAlert(
                        inn_en=inn_en,
                        inn_es=drug.inn_es,
                        source_inputs=unique_labels,
                        severity="major",
                        title_es=f"Duplicidad oculta: {names_joined} contienen ambos {drug.inn_es}",
                        patient_summary_es=(
                            f"¡Atención! Ingresaste {names_joined}, pero ambos contienen exactamente el mismo principio activo ({drug.inn_es}). "
                            + (
                                "Sumar paracetamol sin darte cuenta (por ejemplo en antigripales o analgésicos combinados) puede sobrecargar tu hígado."
                                if is_paracetamol
                                else "Tomar dos cajas distintas del mismo medicamento puede duplicar tu dosis sin querer."
                            )
                        ),
                        caregiver_action_es=(
                            f"Revisar hoy las cajas en casa ({names_joined}): mirar el nombre genérico pequeño debajo de la marca y confirmar con el farmacéutico o médico cuál dejar en el pastillero."
                        ),
                        clinical_detail_es=(
                            f"Duplicidad terapéutica / mismo principio activo ({drug.inn_es}, RxCUI {drug.rxcui or 'N/A'}) "
                            f"detectado desde entradas distintas: {names_joined}. Verificar conciliación."
                        ),
                    )
                )

    # Hidden SAME-CLASS therapeutic duplications (LAMA+LAMA inhaled anticholinergics & NSAID+NSAID systemic overlap!)
    _LAMA_CLASS = {"tiotropium", "umeclidinium", "glycopyrronium", "ipratropium"}
    lama_hits = [d for d in resolved if d.inn_en in _LAMA_CLASS]
    if len(lama_hits) >= 2:
        lama_sources = list(dict.fromkeys(d.source_combo_brand or d.input_query for d in lama_hits))
        lama_names = " + ".join(d.inn_es for d in lama_hits)
        duplicate_alerts.append(
            DuplicateIngredientAlert(
                inn_en=lama_hits[0].inn_en,
                inn_es=f"Broncodilatadores anticolinérgicos LAMA ({lama_names})",
                source_inputs=lama_sources,
                severity="major",
                title_es=f"Duplicidad oculta de inhaladores LAMA: {' + '.join(lama_sources)}",
                patient_summary_es=(
                    f"Estás combinando dos inhaladores de la misma familia anticolinérgica ({lama_names}). "
                    "Duplicarlos NO abre mejor los bronquios pero aumenta boca seca, taquicardia, dificultad para orinar (retención urinaria) y glaucoma agudo."
                ),
                caregiver_action_es=(
                    f"Revisar hoy los inhaladores ({' + '.join(lama_sources)}) y confirmar con el médico o neumólogo cuál único mantener (ej. si usas triple terapia como Trelegy/Trimbow, suspender el LAMA aislado como Spiriva)."
                ),
                clinical_detail_es=(
                    f"Duplicidad terapéutica de clase LAMA/anticolinérgico inhalado ({lama_names} desde {' + '.join(lama_sources)}). Conciliar inhaladores (GOLD EPOC)."
                ),
            )
        )

    _SYSTEMIC_NSAID_CLASS = {
        "ibuprofen", "naproxen", "diclofenac", "aceclofenac", "dexketoprofen",
        "ketoprofen", "ketorolac", "meloxicam", "piroxicam", "celecoxib",
        "etoricoxib", "nimesulide", "indomethacin", "lysine clonixinate",
    }
    nsaid_hits = [d for d in resolved if d.inn_en in _SYSTEMIC_NSAID_CLASS]
    if len(nsaid_hits) >= 2:
        nsaid_sources = list(dict.fromkeys(d.source_combo_brand or d.input_query for d in nsaid_hits))
        nsaid_names = " + ".join(d.inn_es for d in nsaid_hits)
        duplicate_alerts.append(
            DuplicateIngredientAlert(
                inn_en=nsaid_hits[0].inn_en,
                inn_es=f"Antiinflamatorios AINE ({nsaid_names})",
                source_inputs=nsaid_sources,
                severity="major",
                title_es=f"Duplicidad oculta de antiinflamatorios (AINE): {' + '.join(nsaid_sources)}",
                patient_summary_es=(
                    f"Estás sumando dos antiinflamatorios de la misma familia ({nsaid_names}) a la vez. "
                    "Mezclar dos AINEs NO quita mejor el dolor, pero multiplica el riesgo de úlcera, sangrado digestivo, subida de presión y daño renal agudo."
                ),
                caregiver_action_es=(
                    f"NO tomar ambos antiinflamatorios ({' + '.join(nsaid_sources)}) el mismo día; dejar solo uno o consultar en farmacia/médico usar paracetamol como complemento."
                ),
                clinical_detail_es=(
                    f"Duplicidad terapéutica AINE + AINE ({nsaid_names} desde {' + '.join(nsaid_sources)}): inhibición redundante COX-1/COX-2 con riesgo gastroduodenal y renal severo."
                ),
            )
        )

    return resolved, unresolved, combo_notes, duplicate_alerts, rx_statuses
