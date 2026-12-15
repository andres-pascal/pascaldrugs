"""Deterministic engine matching international/local guidelines & dual-lens No-SaMD lab references (ES/EN/PT)."""

from app.data.countries import get_country
from app.data.cyp_phenoconversion import PD_RISK_TAGS
from app.data.ddi_curated import find_curated_ddi
from app.data.drugs_es import DRUG_BY_INN_EN, find_local_combo, find_local_drug
from app.data.guideline_exploratory_ebm import (
    EXPLORATORY_ALTERNATIVES_BY_GUIDELINE,
    ExploratoryOptionSpec,
)
from app.data.guideline_treatment_lines import (
    DRUG_GUIDELINE_ROLES,
    GUIDELINE_ENRICHMENT,
)
from app.data.guidelines_catalog import (
    GUIDELINE_BY_ID,
    INTERNATIONAL_GUIDELINES,
    SUPPORTED_LOCAL_DELTA_COUNTRIES,
    InternationalGuidelineSpec,
    get_local_delta_for_guideline,
)
from app.data.lab_reference_catalog import LAB_EXAMS_CATALOG, LabExamSpec
from app.i18n.core import SupportedLang
from app.i18n.drug_names import get_drug_display_name
from app.i18n.guidelines_i18n import localize_guideline_ref, localize_supported_local_countries
from app.i18n.labs_i18n import (
    NO_SAMD_LAB_NOTICE_BY_LANG,
    localize_lab_exam_item,
    localize_lab_reason,
)
from app.schemas import (
    ClinicalGuidelineLocalDelta,
    ClinicalGuidelineRef,
    DrugGuidelineMatchItem,
    ExploratoryAlternativeItem,
    ExploratorySelectableDrug,
    LabExamReferenceItem,
    LabThresholdBracket,
    NormalizedDrug,
    PatientProfileInput,
    TreatmentLineStep,
)

NO_SAMD_LAB_NOTICE_ES = NO_SAMD_LAB_NOTICE_BY_LANG["es"]


def _atc_replacement_bucket(inn_en: str) -> str | None:
    """Map an INN to its safe therapeutic replacement family so an MBE swap NEVER suspends a different-class drug (e.g. Clopidogrel)."""
    entry = DRUG_BY_INN_EN.get(inn_en)
    atc = (entry.atc_code or "").upper().strip() if entry else ""
    if not atc:
        return None
    # Gastroprotection (PPIs, P-CABs, H2 blockers)
    if atc.startswith("A02B"):
        return "A02B"
    # Systemic antibacterials (beta-lactams, macrolides, cephalosporins, tetracyclines, quinolones)
    if atc.startswith("J01"):
        return "J01"
    # RAAS blockers (ACEi / ARB)
    if atc.startswith("C09"):
        return "C09"
    # Statins ONLY replace statins (never ezetimibe add-on!)
    if atc.startswith("C10AA"):
        return "C10AA"
    # Oral anticoagulants (VKA / DOAC) vs antiplatelets (keep strictly separate!)
    if atc.startswith(("B01AA", "B01AE", "B01AF")):
        return "B01A_ANTICOAG"
    if atc.startswith("B01AC"):
        return "B01AC"
    # Inhaled corticosteroids / LABA combos
    if atc.startswith(("R03BA", "R03AK")):
        return "R03B_ICS"
    if atc.startswith(("R06A", "N06A", "N03A", "C08", "C07", "C03", "M05B", "H03A", "M04A")):
        return atc[:4] if len(atc) >= 4 else atc
    if atc.startswith("N02"):
        return "N02"
    # Oral antidiabetics & everything else: require exact 5-char pharmacological subgroup (e.g. A10BA != A10BK so SGLT2i never suspends Metformin!)
    return atc[:5] if len(atc) >= 5 else atc


def _compute_mbe_replacement_targets(
    opt: ExploratoryOptionSpec,
    inns_map: dict[str, str],
) -> tuple[list[str], list[str]]:
    if not inns_map:
        return [], []
    # 1. Explicit spec-declared replacement targets always win (e.g. PPI replacement on Clopidogrel!)
    if opt.replaces_inns_en:
        rep_en = [inn for inn in inns_map if inn in opt.replaces_inns_en]
        rep_es = list(dict.fromkeys(inns_map[inn].split(" (")[0].strip() for inn in rep_en))
        return rep_en, rep_es
    # 2. Pure add-on options NEVER suspend any baseline medication!
    if "add_on_control" in opt.scenario_codes and not (
        set(opt.scenario_codes) & {"unavailable", "intolerance", "contraindication"}
    ):
        return [], []
    # 3. Same-therapeutic-bucket match ONLY (zero bystander suspension!)
    cand_buckets = {
        b for b in (_atc_replacement_bucket(inn) for inn in opt.example_inns_en) if b
    }
    if not cand_buckets:
        return [], []
    rep_en = [
        inn
        for inn in inns_map
        if _atc_replacement_bucket(inn) in cand_buckets
    ]
    rep_es = list(dict.fromkeys(inns_map[inn].split(" (")[0].strip() for inn in rep_en))
    return rep_en, rep_es


def _build_exploratory_alternatives(
    guideline_id: str,
    active_inns_to_disp: dict[str, str] | None = None,
    profile: PatientProfileInput | None = None,
    guideline_trigger_inns: tuple[str, ...] = (),
) -> list[ExploratoryAlternativeItem]:
    """Attach curated EBM exploratory alternatives with live profile & DDI safety cross-check."""
    specs = EXPLORATORY_ALTERNATIVES_BY_GUIDELINE.get(guideline_id, ())
    if not specs:
        return []
    inns_map = active_inns_to_disp or {}
    has_eval_context = profile is not None or bool(inns_map)
    items: list[ExploratoryAlternativeItem] = []

    for opt in specs:
        # Strict contextual clinical scoping for multi-condition umbrella guidelines (PGx, HIV/TB, HF/AF, AWaRe, Ambulatory Core):
        # In an active patient consultation (inns_map non-empty), NEVER show off-topic alternatives
        # (e.g. never show PPI/Clopidogrel, Paracetamol/Codeine, or Sertraline on an HIV Abacavir regimen!).
        # In standalone /guias catalog browsing (inns_map empty), keep all options visible for reference.
        if inns_map and (opt.relevant_when_inns or opt.relevant_when_profile_flags):
            inn_hit = bool(set(opt.relevant_when_inns) & set(inns_map.keys()))
            flag_hit = False
            if profile is not None and opt.relevant_when_profile_flags:
                if "older_adult_65" in opt.relevant_when_profile_flags and profile.age_band in ("65-79", "80+"):
                    flag_hit = True
                if "penicillin_allergy" in opt.relevant_when_profile_flags and "penicillin_betalactam" in profile.allergies:
                    flag_hit = True
                if "pregnant" in opt.relevant_when_profile_flags and profile.pregnant:
                    flag_hit = True
            if not inn_hit and not flag_hit:
                continue

        # Build selectable chips FIRST so we know whether ALL candidates are already active (preserves intraclass stockout siblings!)
        selectable_drugs: list[ExploratorySelectableDrug] = []
        seen_q: set[str] = set()
        for idx, raw_lbl in enumerate(opt.example_drugs_es):
            clean_tok = raw_lbl.split(" / ")[0].split(" (")[0].strip()
            q_val = clean_tok
            inn_val = opt.example_inns_en[idx] if idx < len(opt.example_inns_en) else ""
            chip_in_reg = False

            combo_hit = find_local_combo(clean_tok)
            if combo_hit is not None:
                q_val = clean_tok
                inn_val = "+".join(combo_hit.ingredients_en)
                chip_in_reg = all(ci in inns_map for ci in combo_hit.ingredients_en)
            else:
                drug_hit, _ = find_local_drug(clean_tok)
                if drug_hit is not None:
                    q_val = clean_tok
                    inn_val = drug_hit.inn_en
                    chip_in_reg = drug_hit.inn_en in inns_map
                elif inn_val and inn_val in DRUG_BY_INN_EN:
                    fallback_entry = DRUG_BY_INN_EN[inn_val]
                    q_val = fallback_entry.inn_es.split(" (")[0].strip()
                    chip_in_reg = fallback_entry.inn_en in inns_map

            q_key = q_val.lower()
            if q_key and q_key not in seen_q:
                seen_q.add(q_key)
                selectable_drugs.append(
                    ExploratorySelectableDrug(
                        label_es=raw_lbl,
                        query_value=q_val,
                        inn_en=inn_val,
                        already_in_regimen=chip_in_reg,
                    )
                )

        # Preserve card-level already_in_regimen when any option drug is active, while tracking all_in_regimen
        # so intraclass stockout siblings (e.g., Irbesartán when Losartán is active, Beclometasona when Fluticasona is active) remain selectable!
        in_regimen = any(inn in inns_map for inn in opt.example_inns_en)
        all_in_regimen = (
            bool(selectable_drugs) and all(sd.already_in_regimen for sd in selectable_drugs)
            if selectable_drugs
            else all(inn in inns_map for inn in opt.example_inns_en)
        )
        notes: list[str] = []

        if has_eval_context:
            if profile is not None:
                if profile.pregnant and opt.avoid_in_pregnancy:
                    notes.append("Evitar en embarazo según tu perfil activo (consultar alternativa gestacional).")
                if (
                    opt.avoid_in_pediatric_u8
                    and profile.age_band == "0-17"
                    and profile.pediatric_sub_band in ("0-2", "3-5", None)
                ):
                    notes.append("CONTRAINDICADO en menores de 8 años (riesgo dental/óseo por tetraciclinas como doxiciclina).")
                if profile.renal_status != "normal" and opt.renal_caution_ckd:
                    notes.append("Requiere ajuste o cautela renal según tu perfil de función renal disminuida.")
                if profile.hepatic_status != "normal" and opt.hepatic_caution:
                    notes.append("Requiere cautela hepática según tu perfil activo.")
                if opt.allergy_tags and set(profile.allergies) & set(opt.allergy_tags):
                    notes.append("Posible cruce con alergia declarada en tu perfil: evitar o confirmar con médico.")
                if profile.age_band in ("65-79", "80+") and opt.older_adult_caution:
                    notes.append("Precaución reforzada en adultos mayores (≥65 años).")

            # Cross-check BOTH curated DDIs AND high-risk PD / CYP / pH clashes against OTHER active drugs!
            _ACID_DEP_SET = {"dasatinib", "erlotinib", "gefitinib", "ketoconazole", "itraconazole", "atazanavir", "rilpivirine"}
            _STRONG_3A4_PERPS = {"ritonavir", "cobicistat", "clarithromycin", "itraconazole", "ketoconazole", "rifampin"}
            _SENSITIVE_3A4_SUBS = {"fluticasone", "budesonide", "mometasone", "simvastatin", "salmeterol", "fexuprazan", "vonoprazan"}
            ddi_partners: list[str] = []
            pd_reasons: list[str] = []
            for cand_inn in opt.example_inns_en:
                cand_tags = PD_RISK_TAGS.get(cand_inn, set())
                for active_inn, active_disp in inns_map.items():
                    if active_inn == cand_inn or active_inn in opt.example_inns_en:
                        continue
                    clean_disp = active_disp.split(" (")[0]
                    active_tags = PD_RISK_TAGS.get(active_inn, set())

                    rule = find_curated_ddi(cand_inn, active_inn)
                    if rule is not None and rule.severity == "major" and not rule.is_often_intentional:
                        if clean_disp not in ddi_partners:
                            ddi_partners.append(clean_disp)
                    # Dual RAAS blockade (IECA + ARA-II)
                    if "raas_blocker" in cand_tags and "raas_blocker" in active_tags:
                        msg = f"Evitar doble bloqueo SRAA junto a {clean_disp} (solo sustituir, nunca sumar)."
                        if msg not in pd_reasons:
                            pd_reasons.append(msg)
                    # Lithium + diuretic / RAAS / NSAID
                    if active_inn == "lithium" and (
                        "diuretic" in cand_tags or "raas_blocker" in cand_tags or "nsaid" in cand_tags
                    ):
                        msg = f"Precaución mayor con {clean_disp}: puede elevar la litemia y precipitar toxicidad."
                        if msg not in pd_reasons:
                            pd_reasons.append(msg)
                    # Additive QT prolongation
                    if "qt_prolongation" in cand_tags and "qt_prolongation" in active_tags:
                        msg = f"Riesgo aditivo de prolongación QTc junto a {clean_disp}."
                        if msg not in pd_reasons:
                            pd_reasons.append(msg)
                    # Major serotonergic with Tramadol
                    if (
                        ("tramadol" == active_inn and "serotonergic" in cand_tags)
                        or ("tramadol" == cand_inn and "serotonergic" in active_tags)
                    ):
                        msg = f"Riesgo serotoninérgico mayor junto a {clean_disp}: valorar sustituir también el analgésico."
                        if msg not in pd_reasons:
                            pd_reasons.append(msg)
                    # Acid-dependent drug + PPI / H2 / P-CAB
                    if active_inn in _ACID_DEP_SET and (
                        "ppi" in cand_tags or cand_inn in ("famotidine", "fexuprazan", "vonoprazan", "tegoprazan")
                    ):
                        msg = f"CONTRAINDICADO con {clean_disp}: la supresión ácida anula su absorción."
                        if msg not in pd_reasons:
                            pd_reasons.append(msg)
                    # Strong CYP3A4 perpetrator + sensitive CYP3A4 substrate
                    if active_inn in _STRONG_3A4_PERPS and cand_inn in _SENSITIVE_3A4_SUBS:
                        msg = f"Choque CYP3A4 severo con {clean_disp}."
                        if msg not in pd_reasons:
                            pd_reasons.append(msg)
                    # Warfarin + Melatonin INR caution
                    if (active_inn in ("warfarin", "acenocoumarol") and cand_inn == "melatonin") or (
                        cand_inn in ("warfarin", "acenocoumarol") and active_inn == "melatonin"
                    ):
                        msg = f"Posible variación de INR junto a {clean_disp}: controlar INR si se inicia."
                        if msg not in pd_reasons:
                            pd_reasons.append(msg)

            if ddi_partners:
                notes.append(
                    f"Posible interacción mayor con {', '.join(ddi_partners[:3])} de tu esquema actual: revisar antes de valorar."
                )
            for pdr in pd_reasons[:3]:
                notes.append(pdr)

        if all_in_regimen and not notes:
            safety_status = "already_active"
            notes.append("Ya presente en tu esquema actual.")
        elif notes:
            safety_status = "caution_in_profile"
        elif has_eval_context:
            safety_status = "compatible_basic"
            notes.append(
                "Incluye otras opciones de esta familia disponibles ante falta de stock o ajuste (validar siempre en consulta)."
                if in_regimen
                else "Sin alertas mayores detectadas frente a tu esquema y perfil actuales (validar siempre en consulta)."
            )
        else:
            safety_status = "not_evaluated"

        if inns_map:
            if opt.relevant_when_inns:
                linked_inns = [inn for inn in inns_map if inn in opt.relevant_when_inns]
                if not linked_inns and guideline_trigger_inns:
                    linked_inns = [inn for inn in inns_map if inn in guideline_trigger_inns]
            elif guideline_trigger_inns:
                linked_inns = [inn for inn in inns_map if inn in guideline_trigger_inns]
            else:
                linked_inns = []
            linked_disp = list(dict.fromkeys(inns_map[inn].split(" (")[0].strip() for inn in linked_inns))
        else:
            linked_inns = []
            linked_disp = []

        replaces_inns, replaces_disp = _compute_mbe_replacement_targets(opt, inns_map)

        items.append(
            ExploratoryAlternativeItem(
                option_id=opt.option_id,
                scenario_codes=list(opt.scenario_codes),  # type: ignore[arg-type]
                when_absent_or_needed_es=opt.when_absent_or_needed_es,
                drug_or_class_es=opt.drug_or_class_es,
                example_inns_en=list(opt.example_inns_en),
                example_drugs_es=list(opt.example_drugs_es),
                selectable_drugs=selectable_drugs,
                evidence_grade_es=opt.evidence_grade_es,
                evidence_certainty_tier=opt.evidence_certainty_tier,  # type: ignore[arg-type]
                evidence_scale_note_es=opt.evidence_scale_note_es,
                benefit_vs_first_line_es=opt.benefit_vs_first_line_es,
                usage_recommendations_es=list(opt.usage_recommendations_es),
                cautions_and_monitoring_es=list(opt.cautions_and_monitoring_es),
                patient_plain_es=opt.patient_plain_es,
                official_source_url=opt.official_source_url,
                already_in_regimen=in_regimen,
                profile_safety_status=safety_status,  # type: ignore[arg-type]
                profile_safety_notes_es=notes,
                linked_active_drugs_en=linked_inns,
                linked_active_drugs_es=linked_disp,
                replaces_active_drugs_en=replaces_inns,
                replaces_active_drugs_es=replaces_disp,
            )
        )
    return items


def _to_guideline_model(
    spec: InternationalGuidelineSpec,
    matched_drugs_es: list[str],
    country_iso2: str | None = None,
    include_local_delta: bool = False,
    lang: SupportedLang = "es",
    match_reason_es: str = "",
    active_inns_to_disp: dict[str, str] | None = None,
    profile: PatientProfileInput | None = None,
) -> ClinicalGuidelineRef:
    local_delta_model: ClinicalGuidelineLocalDelta | None = None
    if include_local_delta and country_iso2:
        country = get_country(country_iso2)
        delta = get_local_delta_for_guideline(spec.domain_code, country.iso2, region=country.region)
        local_delta_model = ClinicalGuidelineLocalDelta(
            country_iso2=delta.country_iso2,
            country_name_es=delta.country_name_es,
            authority_name_es=delta.authority_name_es,
            program_label_es=delta.program_label_es,
            formulary_alignment_es=delta.formulary_alignment_es,
            key_local_nuances_es=list(delta.key_local_nuances_es),
            official_portal_url=delta.official_portal_url,
            last_reviewed_iso=delta.last_reviewed_iso,
        )

    enrich = GUIDELINE_ENRICHMENT.get(spec.guideline_id)
    inns_map = active_inns_to_disp or {}
    treatment_lines: list[TreatmentLineStep] = []
    if enrich:
        for step in enrich.treatment_lines:
            step_hits = list(
                dict.fromkeys(inns_map[inn] for inn in step.member_inns if inn in inns_map)
            )
            treatment_lines.append(
                TreatmentLineStep(
                    line_code=step.line_code,  # type: ignore[arg-type]
                    line_label_es=step.line_label_es,
                    summary_es=step.summary_es,
                    example_agents_es=list(step.example_agents_es),
                    evidence_grade_es=step.evidence_grade_es,
                    matched_user_drugs_es=step_hits,
                )
            )

    base = ClinicalGuidelineRef(
        guideline_id=spec.guideline_id,
        domain_code=spec.domain_code,
        domain_label_es=spec.domain_label_es,
        title_es=spec.title_es,
        organization=spec.organization,
        evidence_year=spec.evidence_year,
        official_source_url=spec.official_source_url,
        license_class=spec.license_class,  # type: ignore[arg-type]
        verbatim_text_allowed=spec.verbatim_text_allowed,
        last_clinical_review_iso=spec.last_clinical_review_iso,
        matched_drugs_es=matched_drugs_es,
        first_line_summary_es=spec.first_line_summary_es,
        key_decision_anchors_es=list(spec.key_decision_anchors_es),
        avoid_or_caution_es=list(spec.avoid_or_caution_es),
        monitoring_anchors_es=list(spec.monitoring_anchors_es),
        related_exam_ids=list(spec.related_exam_ids),
        local_delta=local_delta_model,
        match_reason_es=match_reason_es,
        treatment_lines=treatment_lines,
        preferred_combinations_es=list(enrich.preferred_combinations_es) if enrich else [],
        avoid_combinations_es=list(enrich.avoid_combinations_es) if enrich else [],
        reference_goals_es=list(enrich.reference_goals_es) if enrich else [],
        patient_plain_summary_es=enrich.patient_plain_summary_es if enrich else "",
        patient_questions_es=list(enrich.patient_questions_es) if enrich else [],
        exploratory_alternatives=_build_exploratory_alternatives(
            spec.guideline_id,
            active_inns_to_disp=active_inns_to_disp,
            profile=profile,
            guideline_trigger_inns=spec.trigger_drug_inns,
        ),
    )
    return localize_guideline_ref(base, lang)


def _to_lab_model(
    spec: LabExamSpec,
    linked_drugs_es: list[str],
    linked_reason_es: str,
    lang: SupportedLang = "es",
) -> LabExamReferenceItem:
    base = LabExamReferenceItem(
        exam_id=spec.exam_id,
        category_code=spec.category_code,  # type: ignore[arg-type]
        category_label_es=spec.category_label_es,
        title_clinical_es=spec.title_clinical_es,
        title_patient_es=spec.title_patient_es,
        short_code=spec.short_code,
        typical_timing_es=spec.typical_timing_es,
        linked_drugs_es=linked_drugs_es,
        linked_reason_es=linked_reason_es,
        one_sentence_es=spec.one_sentence_es,
        what_it_is_es=spec.what_it_is_es,
        what_it_is_not_es=spec.what_it_is_not_es,
        hold_pill_until_after_draw=spec.hold_pill_until_after_draw,
        hold_pill_instruction_es=spec.hold_pill_instruction_es,
        fasting_required_es=spec.fasting_required_es,
        exam_day_prep_steps_es=list(spec.exam_day_prep_steps_es),
        expected_timeline_es=spec.expected_timeline_es,
        do_not_stop_reminder_es=spec.do_not_stop_reminder_es,
        doctor_questions_es=list(spec.doctor_questions_es),
        reference_brackets=[
            LabThresholdBracket(
                bracket_id=b.bracket_id,
                bracket_label_es=b.bracket_label_es,
                severity_tone=b.severity_tone,  # type: ignore[arg-type]
                clinical_meaning_es=b.clinical_meaning_es,
                drug_considerations_es=b.drug_considerations_es,
                source_citation_es=b.source_citation_es,
            )
            for b in spec.reference_brackets
        ],
        reference_source_label_es=spec.reference_source_label_es,
        reference_source_url=spec.reference_source_url,
        evidence_year=spec.evidence_year,
        no_samd_note_es=NO_SAMD_LAB_NOTICE_BY_LANG[lang],
    )
    return localize_lab_exam_item(base, lang)


def match_guidelines_for_regimen(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    country_iso2: str,
    include_local_delta: bool = True,
    max_items: int = 6,
    lang: SupportedLang = "es",
) -> list[ClinicalGuidelineRef]:
    """Match international + local guidelines with strict traceability (ZERO unattributed false positives)."""
    active_drugs = [d for d in drugs if not d.is_paused_by_md]
    inns_to_disp = {d.inn_en: get_drug_display_name(d.inn_en, d.inn_es, lang) for d in active_drugs}
    purposes = {d.purpose_code for d in active_drugs if d.purpose_code}

    scored: list[tuple[int, int, InternationalGuidelineSpec, list[str], str]] = []
    for idx, spec in enumerate(INTERNATIONAL_GUIDELINES):
        matched_disp = list(dict.fromkeys(inns_to_disp[inn] for inn in spec.trigger_drug_inns if inn in inns_to_disp))
        purpose_hit = bool(spec.trigger_indications and (purposes & set(spec.trigger_indications)))
        profile_reasons: list[str] = []

        score = len(matched_disp) * 10
        if purpose_hit and matched_disp:
            score += 6

        if spec.domain_code == "ckd_renal" and profile.renal_status != "normal":
            score += 18
            profile_reasons.append(
                {
                    "es": "perfil clínico: función renal disminuida",
                    "en": "clinical profile: reduced kidney function",
                    "pt": "perfil clínico: função renal reduzida",
                }[lang]
            )
        if spec.domain_code == "ambulatory_core" and profile.age_band in ("65-79", "80+") and len(active_drugs) >= 4:
            score += 8
            profile_reasons.append(
                {
                    "es": "perfil clínico: polifarmacia en adulto mayor (≥65 años)",
                    "en": "clinical profile: older-adult polypharmacy (≥65 yrs)",
                    "pt": "perfil clínico: polifarmácia em idoso (≥65 anos)",
                }[lang]
            )
        if spec.domain_code == "h_pylori":
            has_hp_signature = (
                ("bismuth subcitrate" in inns_to_disp or "bismuth subsalicylate" in inns_to_disp)
                or ("clarithromycin" in inns_to_disp and "amoxicillin" in inns_to_disp)
                or "h_pylori" in purposes
            )
            non_ppi_hits = [
                inn for inn in ("bismuth subcitrate", "bismuth subsalicylate", "tetracycline", "metronidazole", "clarithromycin", "amoxicillin")
                if inn in inns_to_disp
            ]
            if has_hp_signature:
                score += 20
            elif len(non_ppi_hits) < 2:
                score = 0

        # Strict traceability invariant: NEVER return an unattributed card without matched drug(s) OR explicit profile reason!
        if not matched_disp and not profile_reasons:
            score = 0

        if score > 0:
            reason_parts: list[str] = []
            if matched_disp:
                prefix = {"es": "Asociada a", "en": "Matched to", "pt": "Associada a"}[lang]
                reason_parts.append(f"{prefix} {', '.join(matched_disp)}")
            if profile_reasons:
                p_prefix = {"es": "Activada por", "en": "Triggered by", "pt": "Ativada por"}[lang]
                reason_parts.append(f"{p_prefix} {', '.join(profile_reasons)}")
            scored.append((score, -idx, spec, matched_disp, " · ".join(reason_parts)))

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [
        _to_guideline_model(
            spec=spec,
            matched_drugs_es=matched_disp,
            country_iso2=country_iso2,
            include_local_delta=include_local_delta,
            lang=lang,
            match_reason_es=reason_str,
            active_inns_to_disp=inns_to_disp,
            profile=profile,
        )
        for _, _, spec, matched_disp, reason_str in scored[:max_items]
    ]


def build_single_drug_guideline_matches(
    inn_en: str,
    display_name: str,
    product_category: str = "medication",
    lang: SupportedLang = "es",
) -> list[DrugGuidelineMatchItem]:
    """Return exact Drug -> Guideline / Condition / Treatment Line / Official Grade match for 1 molecule."""
    role = DRUG_GUIDELINE_ROLES.get(inn_en.lower().strip())
    if role is not None:
        g_spec = GUIDELINE_BY_ID.get(role.guideline_id)
        return [
            DrugGuidelineMatchItem(
                drug_inn_en=inn_en,
                drug_display_es=display_name,
                product_category=product_category,  # type: ignore[arg-type]
                matched=True,
                guideline_id=role.guideline_id,
                condition_label_es=role.condition_label_es,
                treatment_line_code=role.treatment_line_code,  # type: ignore[arg-type]
                treatment_line_label_es=role.treatment_line_label_es,
                guideline_short_es=role.guideline_short_es,
                recommendation_grade_es=role.recommendation_grade_es,
                grade_system_note_es=role.grade_system_note_es,
                clinical_rationale_es=role.clinical_rationale_es,
                patient_plain_es=role.patient_plain_es,
                official_source_url=g_spec.official_source_url if g_spec else None,
                secondary_matches_es=list(role.secondary_matches_es),
            )
        ]

    # Transparent honest fallback when drug/supplement is not in a structured first-line guideline
    if product_category == "supplement":
        cond = {
            "es": "Suplemento / Vitamina / Fitoterápico (no es fármaco de línea terapéutica)",
            "en": "Dietary Supplement / Vitamin / Herbal (not a first-line prescription drug)",
            "pt": "Suplemento / Vitamina / Fitoterápico (não é fármaco de linha terapêutica)",
        }[lang]
        line_lbl = {"es": "Suplemento nutricional", "en": "Nutritional supplement", "pt": "Suplemento nutricional"}[lang]
        patient_note = {
            "es": "Los suplementos no reemplazan tratamientos médicos de primera línea, aunque sí se revisan sus cruces con medicamentos y exámenes.",
            "en": "Supplements do not replace first-line medical therapies, though Pascal checks their drug and lab interactions.",
            "pt": "Suplementos não substituem terapias médicas de primeira linha, embora o Pascal verifique suas interações.",
        }[lang]
    else:
        cond = {
            "es": "Sin guía terapéutica general asignada en las 13 áreas principales",
            "en": "No general guideline assigned across the 13 core areas",
            "pt": "Sem diretriz terapêutica geral atribuída nas 13 áreas principais",
        }[lang]
        line_lbl = {"es": "Uso según indicación médica", "en": "Use per clinical indication", "pt": "Uso conforme indicação médica"}[lang]
        patient_note = {
            "es": "Este medicamento no corresponde a ninguna de las 13 guías crónicas principales aquí indexadas; consulta su Ficha rápida o confirma la indicación con tu médico.",
            "en": "This medication is outside the 13 core guidelines indexed here; check its Quick Monograph or confirm its indication with your clinician.",
            "pt": "Este medicamento está fora das 13 diretrizes principais indexadas aqui; consulte sua Ficha rápida ou confirme com seu médico.",
        }[lang]

    return [
        DrugGuidelineMatchItem(
            drug_inn_en=inn_en,
            drug_display_es=display_name,
            product_category=product_category,  # type: ignore[arg-type]
            matched=False,
            guideline_id=None,
            condition_label_es=cond,
            treatment_line_code="no_guideline_match",
            treatment_line_label_es=line_lbl,
            guideline_short_es="Ficha técnica oficial (AEMPS / FDA / EMA)",
            recommendation_grade_es="",
            grade_system_note_es="",
            clinical_rationale_es="Evaluado en interacciones, horarios y farmacovigilancia; sin mapa de línea terapéutica en las 13 guías núcleo.",
            patient_plain_es=patient_note,
            official_source_url=None,
            secondary_matches_es=[],
        )
    ]


def build_drug_guideline_matches(
    drugs: list[NormalizedDrug],
    lang: SupportedLang = "es",
) -> list[DrugGuidelineMatchItem]:
    """Build ordered Drug -> Guideline / Line / Grade list for every active drug in the query."""
    results: list[DrugGuidelineMatchItem] = []
    seen_inns: set[str] = set()
    for d in drugs:
        if d.is_paused_by_md or not d.resolved:
            continue
        inn = d.inn_en.lower().strip()
        if inn in seen_inns:
            continue
        seen_inns.add(inn)
        disp = get_drug_display_name(d.inn_en, d.inn_es, lang)
        results.extend(
            build_single_drug_guideline_matches(
                inn_en=d.inn_en,
                display_name=disp,
                product_category=d.product_category,
                lang=lang,
            )
        )
    return results


def match_labs_for_regimen(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    max_items: int = 8,
    lang: SupportedLang = "es",
) -> list[LabExamReferenceItem]:
    """Match dual-lens No-SaMD laboratory guides relevant to the active regimen."""
    active_drugs = [d for d in drugs if not d.is_paused_by_md]
    inns_to_disp = {d.inn_en: get_drug_display_name(d.inn_en, d.inn_es, lang) for d in active_drugs}
    purposes = {d.purpose_code for d in active_drugs if d.purpose_code}
    chronic_inns = {d.inn_en for d in active_drugs if d.is_chronic}
    is_ckd = profile.renal_status != "normal"
    is_hepatic = profile.hepatic_status != "normal"
    is_older_poly = profile.age_band in ("65-79", "80+") and len(active_drugs) >= 4

    matched: list[tuple[int, LabExamSpec, list[str], str]] = []
    for spec in LAB_EXAMS_CATALOG:
        linked_disp = list(dict.fromkeys(inns_to_disp[inn] for inn in spec.trigger_drug_inns if inn in inns_to_disp))
        purpose_hit = bool(purposes & set(spec.trigger_indications))

        if spec.exam_id == "h_pylori_eradication_test":
            has_hp_combo = (
                "h_pylori" in purposes
                or "bismuth subcitrate" in inns_to_disp
                or ("clarithromycin" in inns_to_disp and "amoxicillin" in inns_to_disp)
            )
            if not has_hp_combo:
                continue
            if not linked_disp:
                linked_disp = [inns_to_disp[d.inn_en] for d in active_drugs if d.purpose_code == "h_pylori"][:3]

        if spec.exam_id == "micronutrients_b12_mg_ferritin":
            has_long_risk = (
                "metformin" in inns_to_disp
                or bool(chronic_inns & {"omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole"})
                or bool(inns_to_disp.keys() & {"ferrous sulfate", "vitamin b12", "magnesium"})
                or (len(linked_disp) >= 2)
            )
            if not has_long_risk:
                continue

        if spec.exam_id == "qtc_ecg":
            high_qt = {
                "amiodarone", "sotalol", "dronedarone", "flecainide", "propafenone", "ranolazine",
                "clarithromycin", "erythromycin", "levofloxacin", "moxifloxacin", "haloperidol",
                "ziprasidone", "citalopram", "escitalopram", "domperidone", "voriconazole",
                "hydroxychloroquine", "nilotinib", "ribociclib", "osimertinib", "fingolimod", "siponimod",
            }
            if not (set(inns_to_disp.keys()) & high_qt) and len(linked_disp) < 2 and not purpose_hit:
                continue

        ckd_hit = spec.trigger_on_ckd and is_ckd
        hep_hit = spec.trigger_on_hepatic and is_hepatic
        older_hit = spec.trigger_on_older_adult_polypharmacy and is_older_poly and bool(linked_disp)

        if not linked_disp and not purpose_hit and not (ckd_hit or hep_hit or older_hit):
            continue

        reason = localize_lab_reason(
            linked_drugs=linked_disp,
            has_ckd=ckd_hit,
            has_hepatic=hep_hit,
            has_older_poly=older_hit,
            lang=lang,
        )
        effective_rank = spec.priority_rank - min(6, max(0, len(linked_disp) - 1) * 3)
        matched.append((effective_rank, spec, linked_disp, reason))

    matched.sort(key=lambda item: (item[0], item[1].priority_rank))
    return [
        _to_lab_model(spec=spec, linked_drugs_es=linked_disp, linked_reason_es=reason, lang=lang)
        for _, spec, linked_disp, reason in matched[:max_items]
    ]


def get_guidelines_catalog_payload(
    country_iso2: str = "CL",
    domain: str | None = None,
    include_local_delta: bool = True,
    lang: SupportedLang = "es",
) -> dict:
    """Return full 12-guideline international catalog + optional on-demand local country deltas (ES/EN/PT)."""
    country = get_country(country_iso2)
    domain_clean = (domain or "").strip().lower() or None

    items = [
        _to_guideline_model(
            spec=spec,
            matched_drugs_es=[],
            country_iso2=country.iso2,
            include_local_delta=include_local_delta,
            lang=lang,
        )
        for spec in INTERNATIONAL_GUIDELINES
        if not domain_clean or spec.domain_code == domain_clean or spec.guideline_id == domain_clean
    ]

    supported_countries = localize_supported_local_countries(
        [
            {"iso2": iso, "name_es": name, "authority_short_es": auth}
            for iso, name, auth in SUPPORTED_LOCAL_DELTA_COUNTRIES
        ],
        lang=lang,
    )
    from app.i18n.catalog_i18n import get_country_display_name

    return {
        "lang": lang,
        "country_iso2": country.iso2,
        "country_name_es": get_country_display_name(country.iso2, country.name_es, lang),
        "include_local_delta": include_local_delta,
        "supported_local_countries": supported_countries,
        "guidelines": items,
    }


def get_lab_reference_catalog_payload(
    drug_inns_csv: str | None = None,
    lang: SupportedLang = "es",
) -> dict:
    """Return all 17 dual-lens No-SaMD laboratory guides (or filtered by comma-separated drug INNs) in ES/EN/PT."""
    general_reason = {
        "es": "Guía educativa y matriz de referencia de catálogo general (No-SaMD).",
        "en": "General catalog educational guide & bibliographic reference matrix (Non-SaMD).",
        "pt": "Guia educativo e matriz de referência bibliográfica do catálogo geral (Não-SaMD).",
    }[lang]
    match_reason = {
        "es": "Coincidencia directa con fármacos consultados.",
        "en": "Direct match with queried medications.",
        "pt": "Correspondência direta com os medicamentos consultados.",
    }[lang]

    if not drug_inns_csv or not drug_inns_csv.strip():
        exams = [
            _to_lab_model(
                spec=spec,
                linked_drugs_es=[],
                linked_reason_es=general_reason,
                lang=lang,
            )
            for spec in LAB_EXAMS_CATALOG
        ]
        return {
            "lang": lang,
            "no_samd_notice_es": NO_SAMD_LAB_NOTICE_BY_LANG[lang],
            "matched_only": False,
            "exams": exams,
        }

    requested = {tok.strip().lower() for tok in drug_inns_csv.split(",") if tok.strip()}
    exams = [
        _to_lab_model(
            spec=spec,
            linked_drugs_es=[get_drug_display_name(inn, inn.title(), lang) for inn in sorted(requested & set(spec.trigger_drug_inns))],
            linked_reason_es=match_reason,
            lang=lang,
        )
        for spec in LAB_EXAMS_CATALOG
        if requested & set(spec.trigger_drug_inns)
    ]
    return {
        "lang": lang,
        "no_samd_notice_es": NO_SAMD_LAB_NOTICE_BY_LANG[lang],
        "matched_only": True,
        "exams": exams,
    }
