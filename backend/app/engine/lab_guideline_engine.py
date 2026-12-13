"""Deterministic engine matching international/local guidelines & dual-lens No-SaMD lab references (ES/EN/PT)."""

from app.data.countries import get_country
from app.data.guidelines_catalog import (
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
    LabExamReferenceItem,
    LabThresholdBracket,
    NormalizedDrug,
    PatientProfileInput,
)

NO_SAMD_LAB_NOTICE_ES = NO_SAMD_LAB_NOTICE_BY_LANG["es"]


def _to_guideline_model(
    spec: InternationalGuidelineSpec,
    matched_drugs_es: list[str],
    country_iso2: str | None = None,
    include_local_delta: bool = False,
    lang: SupportedLang = "es",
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
    include_local_delta: bool = False,
    max_items: int = 5,
    lang: SupportedLang = "es",
) -> list[ClinicalGuidelineRef]:
    """Match the most relevant international clinical guidelines for the active regimen."""
    active_drugs = [d for d in drugs if not d.is_paused_by_md]
    inns_to_disp = {d.inn_en: get_drug_display_name(d.inn_en, d.inn_es, lang) for d in active_drugs}
    purposes = {d.purpose_code for d in active_drugs if d.purpose_code}

    scored: list[tuple[int, int, InternationalGuidelineSpec, list[str]]] = []
    for idx, spec in enumerate(INTERNATIONAL_GUIDELINES):
        matched_disp = list(dict.fromkeys(inns_to_disp[inn] for inn in spec.trigger_drug_inns if inn in inns_to_disp))
        purpose_hit = bool(purposes & set(spec.trigger_indications))

        score = len(matched_disp) * 10 + (6 if purpose_hit else 0)
        if spec.domain_code == "ckd_renal" and profile.renal_status != "normal":
            score += 18
        if spec.domain_code == "ambulatory_core" and profile.age_band in ("65-79", "80+") and len(active_drugs) >= 4:
            score += 8
        if spec.domain_code == "h_pylori" and (
            ("bismuth subcitrate" in inns_to_disp or "bismuth subsalicylate" in inns_to_disp)
            or ("clarithromycin" in inns_to_disp and "amoxicillin" in inns_to_disp)
            or "h_pylori" in purposes
        ):
            score += 20
        if spec.domain_code == "h_pylori" and "h_pylori" not in purposes:
            non_ppi_hits = [
                inn for inn in ("bismuth subcitrate", "bismuth subsalicylate", "tetracycline", "metronidazole", "clarithromycin", "amoxicillin")
                if inn in inns_to_disp
            ]
            if len(non_ppi_hits) < 2 and not ("bismuth subcitrate" in inns_to_disp or "bismuth subsalicylate" in inns_to_disp):
                score = 0

        if score > 0:
            scored.append((score, -idx, spec, matched_disp))

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [
        _to_guideline_model(
            spec=spec,
            matched_drugs_es=matched_disp,
            country_iso2=country_iso2,
            include_local_delta=include_local_delta,
            lang=lang,
        )
        for _, _, spec, matched_disp in scored[:max_items]
    ]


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
