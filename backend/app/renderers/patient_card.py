"""Plain-Spanish Patient & Caregiver Lens Renderer (IPDAS 2021 / MNM 2025 / CanRisk / anti-nocebo)."""

from __future__ import annotations

from typing import Any

from app.core_engine_v31.schemas_cube import CubeActionCell, CubeSliceResponse


def _build_icon_array_ipdas(cell: CubeActionCell) -> dict[str, Any] | None:
    """IPDAS 2021 / Making Numbers Meaningful 2025 dual icon array with mandatory positive complement."""
    abs_risk = cell.meaning_block.absolute_risk_pct
    if abs_risk is None:
        return None
    use_per_1000 = abs_risk < 1.0
    denom = 1000 if use_per_1000 else 100
    scale = 10.0 if use_per_1000 else 1.0
    base_dots = max(1, min(denom - 1, round(abs_risk * scale)))
    with_action = cell.meaning_block.with_action_risk_pct
    action_dots = (
        max(1, min(base_dots, round(with_action * scale)))
        if with_action is not None
        else base_dots
    )
    without_event = denom - base_dots
    prevented = max(0, base_dots - action_dots)
    return {
        "grid_size": "10x10_scaled_1000" if use_per_1000 else "10x10",
        "total_people": denom,
        "risk_dots_current": base_dots,
        "people_without_event_current": without_event,
        "risk_dots_with_active_prevention": action_dots,
        "prevented_per_100": prevented if denom == 100 else round(prevented / 10.0, 1),
        "prevented_in_denominator": prevented,
        "uncertainty_ci_90_pct": cell.meaning_block.uncertainty_ci_90_pct,
        "caption_plain_es": (
            f"De cada {denom} personas con tu perfil, unas {base_dots} podrían presentar este evento y unas "
            f"{without_event} NO lo presentarán. Con prevención activa baja aproximadamente a {action_dots} "
            f"de cada {denom} ({prevented} eventos evitados de cada {denom})."
        ),
    }


def render_patient_card(
    response: CubeSliceResponse, caregiver_mode: bool = False
) -> dict[str, Any]:
    """Project a CubeSliceResponse into plain Spanish cards with EPPM anti-nocebo & IPDAS framing."""
    priority_cards: list[dict[str, Any]] = []
    blind_spot_drawer: list[dict[str, Any]] = []
    filtered_noise_drawer: list[dict[str, Any]] = []
    vaulted_drawer: list[dict[str, Any]] = []
    vus_drawer: list[dict[str, Any]] = []

    for cell in response.cells:
        ep = cell.credibility_verdict.epistemic_state
        icon_array = _build_icon_array_ipdas(cell)
        card = {
            "cell_id": cell.cell_id,
            "titulo": cell.gene_or_domain,
            "nivel_alerta": cell.alert_tier,
            "epistemic_state": ep,
            "prov_subtype": cell.credibility_verdict.prov_subtype,
            "credibilidad_tier": cell.credibility_verdict.tier,
            "credibilidad_banda": cell.credibility_verdict.qualitative_band,
            "credibilidad_score": cell.credibility_verdict.score_0_100,
            "credibilidad_resumen": cell.credibility_verdict.label,
            "requiere_escudo_antipanico": cell.credibility_verdict.prov_subtype == "PROV_HIGH_FP_RARE_ARRAY",
            "agencia_primero_eppm": (
                "Tienes acciones concretas que cambian este escenario hoy mismo."
                if cell.alert_tier in {"TIER_0_STAT", "TIER_1_SHORT_TERM"}
                else "La genética es solo una pieza: tus hábitos y chequeos médicos tienen un impacto enorme."
            ),
            "que_si_significa": cell.meaning_block.what_it_means_yes,
            "que_no_significa": cell.meaning_block.what_it_does_not_mean_no,
            "relevancia_hoy_vs_futuro": cell.meaning_block.relevance_now_vs_future,
            "frecuencia_natural_100": cell.meaning_block.natural_frequency_per_100,
            "icon_array_10x10": icon_array,
            "siguiente_examen": {
                "modalidad": cell.next_exam_recommendation.modality,
                "titulo": cell.next_exam_recommendation.title,
                "urgencia": cell.next_exam_recommendation.urgency,
                "costo_orientativo": cell.next_exam_recommendation.cost_usd,
                "tat": cell.next_exam_recommendation.tat,
                "por_que": cell.next_exam_recommendation.rationale,
                "que_no_pedir": cell.next_exam_recommendation.what_not_to_order,
            },
            "acciones_dia_a_dia": {
                "capa": cell.daily_modifiable_actions.layer,
                "reduccion_relativa_pct": cell.daily_modifiable_actions.rrr_pct,
                "reduccion_absoluta_eventos": (
                    icon_array["prevented_in_denominator"] if icon_array else None
                ),
                "nnt_texto": cell.daily_modifiable_actions.nnt_text,
                "habitos_concretos": cell.daily_modifiable_actions.routine_actions,
                "regla_no_sustitucion": cell.daily_modifiable_actions.non_substitution_guardrail,
                "senales_alarma_urgencias": cell.daily_modifiable_actions.red_flags,
            },
            "origen_datos": cell.provenance_detail,
        }
        if ep == "SUPPRESSED_NON_ACTIONABLE":
            filtered_noise_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "por_que_se_filtro": cell.meaning_block.what_it_does_not_mean_no,
                    "guion_consulta": cell.clinician_handover_block.gp_15sec_noise_script,
                    "repetir_adn": False,
                }
            )
        elif ep == "INDETERMINATE_BLIND_SPOT":
            blind_spot_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "explicacion": cell.meaning_block.what_it_means_yes,
                    "advertencia": cell.meaning_block.what_it_does_not_mean_no,
                    "examen_que_si_lo_lee": cell.next_exam_recommendation.title,
                    "urgencia": cell.next_exam_recommendation.urgency,
                    "subcodes": cell.credibility_verdict.subcodes,
                }
            )
        elif ep == "VAULTED_CONDITIONAL":
            vaulted_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "estado": "Bóveda Condicional Bloqueada",
                    "explicacion": cell.meaning_block.what_it_means_yes,
                    "que_hacer_hoy": cell.daily_modifiable_actions.routine_actions,
                }
            )
        elif ep == "VUS_UNCERTAIN_MONITOR":
            vus_drawer.append(
                {
                    "marcador": cell.gene_or_domain,
                    "hgvs": cell.provenance_detail.get("hgvs_c") or "",
                    "estado": "En Pausa Científica (VUS)",
                    "que_si_significa": cell.meaning_block.what_it_means_yes,
                    "que_no_significa": cell.meaning_block.what_it_does_not_mean_no,
                    "recordatorio_reclasificacion_meses": 12,
                }
            )
        else:
            priority_cards.append(card)

    headline = (
        "Atención prioritaria hoy: revisa con tu médico los medicamentos o estudios marcados antes de hacer cambios."
        if response.top_alert_tier == "TIER_0_STAT"
        else (
            "Resumen preventivo personalizado: cuentas con acciones concretas de alto beneficio y claridad sobre los límites de tu prueba."
            if priority_cards
            else "Tu prueba actual presenta puntos ciegos importantes; revisa con tu médico el examen clínico adecuado."
        )
    )

    caregiver_checklist = []
    if caregiver_mode:
        caregiver_checklist = [
            "Verificar el botiquín actual contra las alertas rojas de medicamentos.",
            "Guardar o imprimir el código QR del Pasaporte Genómico para urgencias y consultas.",
            "Nunca suspender medicamentos crónicos sin indicación del médico tratante.",
        ]

    return {
        "lens": "CAREGIVER_PROXY" if caregiver_mode else "PATIENT_PLAIN",
        "titular_principal": headline,
        "alertas_urgentes_hoy": response.active_hard_stops,
        "overrides_bioquimicos": response.orthogonal_overrides,
        "tarjetas_accionables": priority_cards,
        "cajon_vus_en_pausa": {
            "total": len(vus_drawer),
            "nota": "Variantes de Significado Incierto (VUS): NO cambian tratamiento ni cirugía hoy (>75–85 % se reclasifican como benignas). Revisar en 12 meses.",
            "items": vus_drawer,
        },
        "cajon_puntos_ciegos": {
            "total": len(blind_spot_drawer),
            "nota": "Lo que tu prueba NO pudo medir — un resultado faltante o negativo en un chip comercial NO es luz verde médica.",
            "items": blind_spot_drawer,
        },
        "cajon_ruido_descartado": {
            "total": len(filtered_noise_drawer),
            "nota": "Marcadores excluidos porque la ciencia demostró que no sirven para cuidar tu salud (no requieren repetir análisis de ADN).",
            "items": filtered_noise_drawer,
        },
        "boveda_condicional": vaulted_drawer,
        "lista_cuidador": caregiver_checklist,
        "aviso_no_samd": response.no_samd_disclaimer,
    }
