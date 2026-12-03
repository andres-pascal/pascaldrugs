"""Observed-symptom correlator & 3-tier home symptom triage compass (Urgencias / 24-48h / Esperable)."""

from app.data.conditions_es import OBSERVED_SYMPTOM_BY_CODE, OBSERVED_SYMPTOM_CATALOG
from app.schemas import (
    AnticholinergicBurdenSummary,
    CareContextInput,
    ExposureAlert,
    InteractionFinding,
    NormalizedDrug,
    PatientProfileInput,
    PgxFinding,
    PhenoconversionEvent,
    SymptomCorrelation,
    SymptomTriageItem,
)


def correlate_observed_symptoms(
    drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    phenoconversions: list[PhenoconversionEvent],
    pgx_findings: list[PgxFinding],
    care_context: CareContextInput,
    profile: PatientProfileInput | None = None,
    exposure_alerts: list[ExposureAlert] | None = None,
    anticholinergic_burden: AnticholinergicBurdenSummary | None = None,
) -> list[SymptomCorrelation]:
    if not care_context.observed_symptoms:
        return []

    drug_by_en = {d.inn_en: d for d in drugs}
    correlations: list[SymptomCorrelation] = []

    for obs in care_context.observed_symptoms:
        spec = OBSERVED_SYMPTOM_BY_CODE.get(obs.code)
        if not spec:
            continue

        matched_drugs = [
            drug_by_en[inn].inn_es for inn in spec.linked_drugs_en if inn in drug_by_en
        ]
        matched_findings: list[str] = []
        for inter in interactions:
            blob = f"{inter.title_es} {inter.patient_summary_es} {' '.join(inter.red_flag_symptoms_es)}".lower()
            if any(kw in blob for kw in spec.linked_keywords):
                matched_findings.append(f"{inter.drug_a_es} + {inter.drug_b_es}: {inter.patient_title_es or inter.title_es}")
        for ph in phenoconversions:
            if ph.victim_en in spec.linked_drugs_en or ph.perpetrator_en in spec.linked_drugs_en:
                matched_findings.append(f"Fenoconversión {ph.enzyme}: {ph.perpetrator_es} → {ph.victim_es}")
        for pgx in pgx_findings:
            if pgx.drug_inn_en in spec.linked_drugs_en and (
                pgx.using_known_genotype or pgx.clinical_severity == "fatal_toxicity" or pgx.actionable_population_pct >= 15.0
            ):
                matched_findings.append(f"PGx {pgx.gene} ({pgx.drug_inn_es})")

        # Enrich dizziness_falls with high anticholinergic/sedative burden!
        if obs.code == "dizziness_falls" and anticholinergic_burden and anticholinergic_burden.total_acb_score >= 3:
            matched_findings.append(
                f"Carga sedante/anticolinérgica elevada (ACB = {anticholinergic_burden.total_acb_score}): "
                + ", ".join(it.drug_inn_es for it in anticholinergic_burden.items[:3])
            )
            for it in anticholinergic_burden.items:
                if it.drug_inn_es not in matched_drugs:
                    matched_drugs.append(it.drug_inn_es)

        # Enrich poor_efficacy_general with smoking CYP1A2 induction & expected onset window!
        latency_only = False
        if obs.code == "poor_efficacy_general":
            if profile and "smoking" in profile.exposures:
                cyp1a2_hits = [d.inn_es for d in drugs if d.inn_en in ("duloxetine", "olanzapine", "haloperidol", "amitriptyline")]
                if cyp1a2_hits:
                    matched_findings.append(
                        f"Tabaco (inducción enzimática CYP1A2) puede estar reduciendo niveles de {', '.join(cyp1a2_hits)}"
                    )
            for ex in exposure_alerts or []:
                if ex.drug_inn_en in spec.linked_drugs_en:
                    matched_findings.append(f"Exposición ({ex.exposure_label_es}): {ex.title_es}")
            # Check if user is still inside the expected 2–4 week onset latency window for antidepressants/levothyroxine
            slow_onset_inns = {"sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine", "venlafaxine", "duloxetine", "levothyroxine"}
            matched_objs = [d for d in drugs if d.inn_es in matched_drugs]
            if (
                matched_objs
                and all(d.inn_en in slow_onset_inns for d in matched_objs)
                and (obs.onset_days is not None and obs.onset_days <= 28 or all(d.treatment_stage in ("to_start", "starting_weeks") for d in matched_objs))
            ):
                latency_only = True
                matched_findings.append(
                    f"Ventana esperada de inicio: {matched_objs[0].inn_es} suele mostrar primeras mejoras entre 2 y 4 semanas (efecto pleno 6–8 semanas)."
                )

        if not matched_drugs and not matched_findings:
            continue

        urgency = spec.default_urgency
        if obs.code == "severe_diarrhea" and "colchicine" in drug_by_en:
            urgency = "urgent_er"
            matched_findings.insert(0, "Colchicina (margen estrecho): la diarrea acuosa intensa puede ser el primer signo de intoxicación — pausar nueva dosis y consultar hoy.")
        elif obs.code == "dizziness_falls" and profile and (profile.age_band == "80+" or profile.is_frail_older_adult) and anticholinergic_burden and anticholinergic_burden.total_acb_score >= 3:
            urgency = "urgent_er"
        elif matched_findings and urgency == "call_clinic_48h" and obs.onset == "new_after_med":
            if any(
                i.severity == "major" and any(kw in f"{i.title_es} {' '.join(i.red_flag_symptoms_es)}".lower() for kw in spec.linked_keywords)
                for i in interactions
            ):
                urgency = "urgent_er" if obs.code in ("muscle_pain", "bleeding_bruising", "palpitations_syncope", "rash_fever_throat") else "call_clinic_48h"

        drugs_txt = ", ".join(matched_drugs[:5])
        if obs.code == "gi_nausea_diarrhea" and any(d.inn_en in ("semaglutide", "tirzepatide", "liraglutide") for d in drugs):
            pat_msg = (
                f"Las náuseas leves en las primeras semanas de {drugs_txt} son frecuentes al adaptarse el vaciamiento gástrico: "
                "come porciones más pequeñas, evita grasas/fritos y mantén hidratación. Acude a urgencias si hay dolor abdominal superior muy intenso y continuo (pancreatitis) o vómitos que impidan beber líquidos."
            )
            cg_msg = (
                f"Náuseas iniciales frecuentes con {drugs_txt}: porciones pequeñas sin grasas y buena hidratación; consultar de urgencia si hay dolor abdominal intenso o deshidratación."
            )
        elif latency_only:
            extra_smoke = (
                " Además, el humo de tabaco acelera CYP1A2 y puede restar eficacia: coméntalo en tu control (y avisa antes si planeas dejar de fumar)."
                if (profile and "smoking" in profile.exposures and any(d.inn_en in ("duloxetine", "olanzapine") for d in drugs))
                else ""
            )
            pat_msg = (
                f"Con {drugs_txt} es muy habitual tardar entre 2 y 4 semanas en notar mejoras iniciales (y 6–8 semanas para el efecto pleno).{extra_smoke} "
                "No subas la dosis ni suspendas por tu cuenta; coméntalo con tu médico en el control acordado."
            )
            cg_msg = (
                f"Período normal de adaptación de {drugs_txt} (2–4 semanas para primeras señales).{extra_smoke} Sostener pauta y comentar en control."
            )
        elif urgency == "expected_home":
            pat_msg = (
                f"En los prospectos y guías clínicas de {drugs_txt} se describe con frecuencia esta manifestación ({spec.label_es}). "
                f"Nota informativa (no descarta otros cuadros): no suspendas por tu cuenta, pero consulta con tu médico o farmacéutico si empeora, aparece fiebre/mareo o tienes dudas."
            )
            cg_msg = (
                f"Referencia de prospecto para {drugs_txt}: {spec.caregiver_cue_es} "
                f"Si hay malestar general, fiebre o dudas, consultar con un profesional (Pascal no reemplaza una valoración clínica)."
            )
        elif urgency == "urgent_er":
            pat_msg = (
                f"La manifestación que indicaste ({spec.label_es}) coincide con señales de alerta descritas en ficha técnica para {drugs_txt}. "
                f"Ante cualquier síntoma intenso o agudo, busca valoración médica hoy mismo o acude a urgencias llevando tu listado de medicamentos."
            )
            cg_msg = (
                f"Señal prioritaria descrita en ficha técnica ({drugs_txt}): {spec.label_es}. "
                f"{spec.caregiver_cue_es} Busca valoración médica hoy y no suspendas medicación crítica sin indicación."
            )
        else:
            pat_msg = (
                f"Esta manifestación ({spec.label_es}) aparece descrita en la literatura de {drugs_txt}. "
                f"Te sugerimos comentarla pronto (24–48 h) con tu médico o farmacéutico y no modificar dosis sin indicación."
            )
            cg_msg = (
                f"Conviene comentar en 24–48 h ({drugs_txt}): {spec.label_es}. {spec.caregiver_cue_es}"
            )

        onset_label = {
            "new_after_med": "inicio reciente tras medicación",
            "ongoing": "síntoma persistente",
            "unclear": "inicio no precisado",
        }[obs.onset]
        days_part = f" ({obs.onset_days} d)" if obs.onset_days is not None else ""
        clin_note = (
            f"Síntoma reportado ({onset_label}{days_part}): {spec.label_es} → compatible con {drugs_txt}"
            + (f" [{'; '.join(matched_findings[:2])}]" if matched_findings else ".")
        )

        correlations.append(
            SymptomCorrelation(
                symptom_code=obs.code,
                symptom_label_es=spec.label_es,
                onset=obs.onset,
                urgency_tier=urgency,  # type: ignore[arg-type]
                suspected_drugs_es=matched_drugs,
                linked_findings_es=matched_findings[:3],
                patient_guidance_es=pat_msg,
                caregiver_guidance_es=cg_msg,
                clinical_note_es=clin_note,
            )
        )

    tier_rank = {"urgent_er": 0, "call_clinic_48h": 1, "expected_home": 2}
    correlations.sort(key=lambda c: tier_rank.get(c.urgency_tier, 9))
    return correlations


def build_symptom_triage(
    drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
) -> list[SymptomTriageItem]:
    """Build 3-tier home symptom compass (Urgencias / 24-48h / Esperable) tailored strictly to active regimen."""
    drug_by_en = {d.inn_en: d for d in drugs}
    never_stop_list = [d.inn_es for d in drugs if d.discontinuation_class == "never_stop_abruptly"]
    items: list[SymptomTriageItem] = []

    differentiation_tips: dict[str, str] = {
        "bleeding_bruising": (
            "Cómo diferenciar: heces negras brillantes, pegajosas como alquitrán y de olor muy fétido = sangrado (urgencias). "
            "Heces oscuras firmes sin mareo mientras tomas bismuto (Pylera/Pepto-Bismol) o hierro = efecto benigno esperado."
        ),
        "dark_urine": (
            "Cómo diferenciar: orina color té oscuro o bebida cola acompañada de dolor/debilidad muscular = urgencias (músculo). "
            "Orina naranja intenso con fenazopiridina o rifampicina, o levemente más oscura con metronidazol sin molestias = efecto esperado e inofensivo."
        ),
        "muscle_pain": (
            "Cómo diferenciar: dolor o pesadez nueva en ambos muslos, hombros o pantorrillas (distinta a una artrosis o golpe previo) sugiere revisar la estatina y sus cruces."
        ),
        "dizziness_falls": (
            "Tip en casa: si hay tensiómetro, medir presión arterial sentado y de pie antes de llamar al centro de salud."
        ),
        "metallic_or_dark_stool_bismuth": (
            "Tranquilidad: el sabor metálico de claritromicina/metronidazol y la lengua/heces oscuras firmes por bismuto desaparecen al terminar el esquema."
        ),
        "poor_efficacy_general": (
            "Importante: varios medicamentos (antidepresivos, levotiroxina, alopurinol, estatinas) tardan semanas en mostrar efecto; "
            "en otros casos un choque con otro remedio o con calcio/lácteos puede estar restándoles efecto. No subas la dosis por tu cuenta."
        ),
    }

    for spec in OBSERVED_SYMPTOM_CATALOG:
        matched_drugs = [drug_by_en[inn].inn_es for inn in spec.linked_drugs_en if inn in drug_by_en]
        if not matched_drugs:
            continue

        # Non-SaMD leaflet reference categories (never dismiss active symptoms as diagnosed harmless!)
        if spec.default_urgency == "expected_home":
            what_to_do = (
                "Descrito con frecuencia en el prospecto: no suspendas por cuenta propia, pero consulta si persiste, empeora o te preocupa (esta lista es informativa y no descarta urgencias)."
            )
        elif spec.default_urgency == "urgent_er":
            what_to_do = (
                "Señal de alarma descrita en ficha técnica: buscar valoración médica el mismo día o acudir a urgencias llevando la lista de medicamentos."
            )
        else:
            what_to_do = (
                "Señal de vigilancia en ficha técnica: comentar en 24–48 h con tu médico o farmacéutico; no modificar dosis de fármacos críticos sin indicación."
            )

        items.append(
            SymptomTriageItem(
                tier=spec.default_urgency,  # type: ignore[arg-type]
                symptom_code=spec.code,
                title_es=spec.label_es,
                linked_drugs_es=matched_drugs,
                what_to_do_es=what_to_do,
                do_not_stop_drugs_es=never_stop_list[:4] if spec.default_urgency != "expected_home" else [],
                differentiation_tip_es=differentiation_tips.get(spec.code),
            )
        )

    # Also surface benign expected effects explicitly from catalog (e.g. rifampin orange urine, enalapril dry cough, ferrous dark stool)
    for drug in drugs:
        for harmless in drug.expected_harmless_es:
            if not any(drug.inn_es in it.linked_drugs_es and it.tier == "expected_home" for it in items):
                items.append(
                    SymptomTriageItem(
                        tier="expected_home",
                        symptom_code=f"expected_{drug.inn_en}",
                        title_es=f"{harmless.capitalize()} ({drug.inn_es})",
                        linked_drugs_es=[drug.inn_es],
                        what_to_do_es="Efecto frecuente o inofensivo: no abandones el tratamiento por tu cuenta; coméntalo en tu control habitual si resulta molesto.",
                    )
                )

    tier_rank = {"urgent_er": 0, "call_clinic_48h": 1, "expected_home": 2}
    items.sort(key=lambda x: (tier_rank.get(x.tier, 9), x.title_es))
    return items
