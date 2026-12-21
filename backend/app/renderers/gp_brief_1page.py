"""1-Page 90-Second Primary Care (APS / GP) Brief Renderer — 4-Zone layout + HCE notes + CLIA Cascade Lock."""

from __future__ import annotations

from typing import Any

from app.core_engine_v31.schemas_cube import CubeSliceResponse


def _build_hce_notes(
    response: CubeSliceResponse,
    confirmed_lines: list[str],
    provisional_lines: list[str],
    blind_lines: list[str],
    noise_lines: list[str],
) -> dict[str, str]:
    """Generate 0% PHI copy-ready clinical notes for major EHR systems (SOAP, SBAR, RAYEN/TrakCare, Selene/Diraya)."""
    kb_short = response.kb_bundle_sha256[:12]
    order_txt = (
        f"{', '.join(response.consolidated_clia_order.modalities)} ({response.consolidated_clia_order.urgency}) -> {', '.join(response.consolidated_clia_order.targets)}"
        if response.consolidated_clia_order.recommended
        else "Sin confirmaciones genéticas adicionales requeridas."
    )
    avoid_txt = "; ".join(response.consolidated_clia_order.what_not_to_order[:3]) or "Sin restricciones adicionales."
    conf_txt = " | ".join(confirmed_lines) if confirmed_lines else "Ninguno."
    prov_txt = " | ".join(provisional_lines) if provisional_lines else "Ninguno."
    blind_txt = "; ".join(blind_lines) if blind_lines else "Sin puntos ciegos críticos declarados."
    noise_txt = "; ".join(noise_lines) if noise_lines else "Sin marcadores de ruido consultados."

    standard_soap = "\n".join(
        [
            f"[PROCEDENCIA GENÓMICA] Ancestría: {response.dominant_ancestry} | Motor PRS: {response.prs_engine_selected} | Utilidad ensayo: {response.overall_utility_grade}",
            f"[CONFIRMADOS CLIA / DDI DIRECTO] {conf_txt}",
            f"[PROVISIONALES SIN CONFIRMAR CLIA] {prov_txt}",
            f"[ORDEN CONFIRMATORIA SUGERIDA] {order_txt}",
            f"[QUÉ NO PEDIR] {avoid_txt}",
            f"[PUNTOS CIEGOS DECLARADOS] {blind_txt} (Negativo DTC no excluyente).",
            f"[RUIDO DESCARTADO CON PACIENTE] {noise_txt}",
            f"[TRAZABILIDAD] Concomitant Pascal Cubo v{response.engine_version} · KB SHA256:{kb_short} · Apoyo informativo No-SaMD (0 % PHI).",
        ]
    )

    sbar_sefac = "\n".join(
        [
            f"S (Situación): Revisión farmacogenética / fenoconversión (Prioridad {response.top_alert_tier}).",
            f"B (Antecedentes): Ancestría {response.dominant_ancestry}; hallazgos CLIA/DDI: {conf_txt}; provisionales no-CLIA: {prov_txt}",
            f"A (Evaluación): Alertas prioritarias: {' | '.join(response.active_hard_stops) if response.active_hard_stops else 'Sin hard-stop activo'}. Puntos ciegos: {blind_txt}",
            f"R (Recomendación de guía): Valorar confirmación ({order_txt}) y ajuste terapéutico según guías CPIC/DPWG/AEMPS. [Ref Cubo v{response.engine_version} KB:{kb_short}]",
        ]
    )

    rayen_trakcare = (
        f"REV. GENOMICA/PGX (0% PHI) | UTIL:{response.overall_utility_grade} | "
        f"CLIA/DDI:{conf_txt[:260]} | PROV(NO-CLIA):{prov_txt[:220]} | "
        f"ORDEN:{order_txt[:200]} | CIEGOS:{blind_txt[:180]} | KB:{kb_short}"
    )

    selene_diraya = "\n".join(
        [
            f"INTERPRETACIÓN GENÓMICA DE APOYO (No-SaMD · Cubo v{response.engine_version} · KB {kb_short})",
            f"- Confirmados CLIA/DDI: {conf_txt}",
            f"- Provisionales DTC (pendiente confirmación clínica): {prov_txt}",
            f"- Propuesta confirmatoria (CGEN/AEMPS): {order_txt}",
            f"- Evitar pruebas no indicadas: {avoid_txt}",
            f"- Limitaciones/Puntos ciegos informados: {blind_txt}",
        ]
    )

    return {
        "standard_soap": standard_soap,
        "sbar_sefac": sbar_sefac,
        "rayen_trakcare": rayen_trakcare,
        "selene_diraya": selene_diraya,
    }


def render_gp_brief_1page(response: CubeSliceResponse) -> dict[str, Any]:
    """Project a CubeSliceResponse into the fixed 4-Zone <90-sec GP Brief, HCE notes & CLIA-locked Cascade Letters."""
    zone_1: list[dict[str, Any]] = []
    zone_2: list[dict[str, Any]] = []
    zone_3: list[dict[str, Any]] = []
    zone_4: list[dict[str, Any]] = []
    cascade_letters: list[dict[str, Any]] = []
    confirmed_lines: list[str] = []
    provisional_lines: list[str] = []
    noise_lines: list[str] = []

    for cell in response.cells:
        gz = cell.clinician_handover_block.gp_zone
        ep = cell.credibility_verdict.epistemic_state
        # HARD CLIA LOCK: Cascade family letter is ONLY enabled when Tier 1 CLIA ACTIONABLE_CONFIRMED!
        cascade_unlocked = (
            cell.clinician_handover_block.cascade_family_letter_indicated
            and ep == "ACTIONABLE_CONFIRMED"
            and cell.credibility_verdict.tier == 1
        )
        cascade_blocked_reason = (
            "Bloqueado hasta confirmación en laboratorio clínico CLIA para evitar alarmar familiares por posibles falsos positivos de microarray (40–96 % FP en variantes raras)."
            if (cell.clinician_handover_block.cascade_family_letter_indicated and not cascade_unlocked)
            else None
        )

        item = {
            "target": cell.gene_or_domain,
            "epistemic_state": ep,
            "credibility_tier": cell.credibility_verdict.tier,
            "qualitative_band": cell.credibility_verdict.qualitative_band,
            "prov_subtype": cell.credibility_verdict.prov_subtype,
            "action_1line": cell.clinician_handover_block.one_line_clinical_action,
            "alternatives": cell.clinician_handover_block.alternatives,
            "next_exam": cell.next_exam_recommendation.title
            if cell.next_exam_recommendation.modality != "none"
            else None,
            "what_not_to_order": cell.next_exam_recommendation.what_not_to_order,
            "cascade_letter": cascade_unlocked,
            "cascade_blocked_reason": cascade_blocked_reason,
            "script_15s": cell.clinician_handover_block.gp_15sec_noise_script,
            "citations": cell.meaning_block.evidence_citations,
            "provenance": cell.provenance_detail,
        }

        if ep == "ACTIONABLE_CONFIRMED":
            confirmed_lines.append(f"{cell.gene_or_domain}: {cell.clinician_handover_block.one_line_clinical_action}")
        elif ep == "ACTIONABLE_PROVISIONAL_CONFIRM":
            provisional_lines.append(
                f"{cell.gene_or_domain} ({cell.credibility_verdict.prov_subtype}): {cell.clinician_handover_block.one_line_clinical_action}"
            )
        elif ep == "SUPPRESSED_NON_ACTIONABLE":
            noise_lines.append(f"{cell.gene_or_domain} descartado sin re-testeo")

        if cascade_unlocked:
            hgvs_label = cell.provenance_detail.get("hgvs_c") or cell.gene_or_domain
            inheritance_txt = (
                "herencia por línea materna (ADN mitocondrial)"
                if cell.gene_or_domain == "MT-RNR1"
                else "50 % de probabilidad en familiares de primer grado (padres, hermanos e hijos)"
            )
            cascade_letters.append(
                {
                    "gene": cell.gene_or_domain,
                    "variant_label": hgvs_label,
                    "inheritance": inheritance_txt,
                    "letter_body_es": (
                        f"Estimado/a familiar:\n\n"
                        f"Un estudio genético clínico certificado (CLIA/CAP) realizado en nuestra familia identificó una variante "
                        f"accionable en el gen {cell.gene_or_domain} ({hgvs_label}), con {inheritance_txt}.\n\n"
                        f"¿Por qué es útil saberlo? Permite acceder a medidas preventivas o de seguridad específicas "
                        f"({cell.clinician_handover_block.one_line_clinical_action}).\n\n"
                        f"¿Qué llevar a tu médico de familia o genetista? Solicitar consejería genética y estudio dirigido "
                        f"de sitio específico para {cell.gene_or_domain} ({hgvs_label}).\n"
                        f"IMPORTANTE: NO comprar un chip comercial directo al consumidor (tipo DTC) para descartar esta variante, "
                        f"ya que suelen ser ciegos a variantes familiares puntuales."
                    ),
                }
            )

        if gz == "ZONE_1_ACT_TODAY_STAT":
            zone_1.append(item)
        elif gz == "ZONE_2_CONFIRMATORY_ORDER":
            zone_2.append(item)
        elif gz == "ZONE_3_RISK_CALENDAR_CASCADE":
            zone_3.append(item)
        else:
            zone_4.append(item)

    hce_notes = _build_hce_notes(
        response, confirmed_lines, provisional_lines, response.blind_spots_summary, noise_lines
    )

    md_lines = [
        f"# Brief Clínico APS (1 Página — Lectura <90 s) | Motor Cubo v{response.engine_version} (0 % PHI · Apoyo No-SaMD)",
        f"- **Ancestría dominante / Motor PRS:** `{response.dominant_ancestry}` / `{response.prs_engine_selected}`",
        f"- **Utilidad del ensayo actual:** `{response.overall_utility_grade}` | **Prioridad máxima:** `{response.top_alert_tier}` | **KB SHA-256:** `{response.kb_bundle_sha256[:12]}`",
        "",
        "## ZONA 1 🔴 REVISIÓN PRIORITARIA HOY (STAT)",
    ]
    if zone_1 or response.active_hard_stops:
        for hs in response.active_hard_stops:
            md_lines.append(f"- **ALERTA DE GUÍA:** {hs}")
        for z in zone_1:
            md_lines.append(f"- **{z['target']}** (`{z['qualitative_band']}` / `{z['epistemic_state']}`): {z['action_1line']}")
    else:
        md_lines.append("- Sin conflictos farmacológicos ni procedimentales STAT activos hoy.")

    md_lines.extend(["", "## ZONA 2 🟠 ORDEN CONFIRMATORIA CONSOLIDADA (+ QUÉ NO PEDIR)"])
    if response.consolidated_clia_order.recommended:
        co = response.consolidated_clia_order
        md_lines.append(f"- **Propuesta consolidada ({co.urgency}):** `{', '.join(co.modalities)}` -> {', '.join(co.targets)}")
        md_lines.append(f"- **Fundamento:** {co.rationale}")
        if co.empirical_safe_bridge:
            md_lines.append(f"- **Puente clínico reversible de guía:** {' | '.join(co.empirical_safe_bridge)}")
        for avoid in co.what_not_to_order:
            md_lines.append(f"- **NO PEDIR:** {avoid}")
    else:
        md_lines.append("- No se requieren exámenes genéticos confirmatorios adicionales.")
    for ov in response.orthogonal_overrides:
        md_lines.append(f"- **Desempate ortogonal (sin ADN extra):** {ov}")

    md_lines.extend(["", "## ZONA 3 🔵 CONTEXTO DE RIESGO, CALENDARIO Y CASCADA"])
    if zone_3:
        for z in zone_3:
            casc = " **[Carta Familiar en Cascada Habilitada — CLIA Tier 1]**" if z["cascade_letter"] else ""
            md_lines.append(f"- **{z['target']}**: {z['action_1line']}{casc}")
    else:
        md_lines.append("- Seguir calendario preventivo estándar por edad y sexo.")

    md_lines.extend(["", "## ZONA 4 ⚪ NO ACTUAR / GUIONES DE 15 SEGUNDOS PARA RUIDO"])
    if zone_4:
        for z in zone_4:
            script = z["script_15s"] or z["action_1line"]
            md_lines.append(f"- **{z['target']}**: _{script}_")
    else:
        md_lines.append("- Sin marcadores de ruido o supresión en esta consulta.")

    return {
        "lens": "GP_PRIMARY_CARE_1PAGE",
        "reading_time_target_sec": 90,
        "zone_1_act_today_stat": zone_1,
        "zone_2_confirmatory_order_and_avoid": {
            "consolidated_order": response.consolidated_clia_order.model_dump(),
            "orthogonal_overrides": response.orthogonal_overrides,
            "items": zone_2,
        },
        "zone_3_risk_calendar_cascade": zone_3,
        "zone_4_no_action_15sec_scripts": zone_4,
        "phenoconversion_matrix": response.phenoconversion_matrix,
        "cascade_family_letters": cascade_letters,
        "hce_notes": hce_notes,
        "markdown_1page": "\n".join(md_lines),
    }
