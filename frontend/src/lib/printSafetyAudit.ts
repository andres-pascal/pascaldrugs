/**
 * Final Pre-Print Safety Re-Verification Engine (v2.31.1 · 0% PHI · No-SaMD).
 *
 * Before any sheet is printed (Plan Acordado, Pastillero Ajustado, Dossier Clínico, or Hoja de Consulta):
 * 1. Derives the EXACT final active medication list (applying all Step 2 posology starts, swaps,
 *    stops, and pauses even if the clinician has not pressed "Re-analizar" yet).
 * 2. Evaluates a fresh backend AnalyzeResponse on that final active regimen + client-side
 *    posology safety alerts (10D gates, ceilings, units, frequency traps).
 * 3. Produces a deterministic 3-tier PrintSafetyAudit stamp (`passed_clean`, `passed_with_cautions`,
 *    or `persisting_alerts`) so the printed page ALWAYS states in a visible written box whether the
 *    final scheme passed all checks OR lists every persisting interaction/alert clearly in writing.
 */

import { evaluatePosologyAlerts } from "./posologySafety";
import type {
  AgreedActionPlan,
  AnalyzeRequest,
  AnalyzeResponse,
  CareContextInput,
  DrugPosologyReference,
  MedicationCaseItem,
  PatientProfileInput,
  PrintAuditAlertItem,
  PrintSafetyAudit,
  PrintSafetyAuditStatus,
  PrintTemplateMode,
} from "./types";

const MYFORTIC_EC_MPS_RE = /myfortic|ec-?mps|s[oó]dico\s+ent|cubierta\s+ent[eé]rica/i;

const PPI_OR_PCAB_INNS = new Set([
  "omeprazole",
  "esomeprazole",
  "pantoprazole",
  "lansoprazole",
  "rabeprazole",
  "dexlansoprazole",
  "vonoprazan",
  "fexuprazan",
  "tegoprazan",
  "ilaprazole",
]);

export interface FinalPrintRegimenExtraction {
  activeEntries: MedicationCaseItem[];
  activeDisplayNames: string[];
  stoppedOrPausedDisplayNames: string[];
  hasExplicitMyforticNote: boolean;
}

/**
 * Derive the EXACT final medication list that will actually be taken according to the printed sheet.
 * Excludes drugs marked `stop` or `pause` in Step 2 Posology and includes all newly added `start` replacements.
 */
export function extractFinalRegimenForPrintAudit(
  baseResult: AnalyzeResponse,
  agreedPlan: AgreedActionPlan | null,
): FinalPrintRegimenExtraction {
  const posologies = agreedPlan?.posologies || [];
  const activeEntries: MedicationCaseItem[] = [];
  const activeDisplayNames: string[] = [];
  const stoppedOrPausedDisplayNames: string[] = [];
  const seenKeys = new Set<string>();

  const baseByInn = new Map<string, (typeof baseResult.drugs)[number]>();
  for (const ds of baseResult.drugs || []) {
    if (!ds.drug.resolved) continue;
    baseByInn.set(ds.drug.inn_en.trim().toLowerCase(), ds);
  }

  let hasExplicitMyforticNote = false;
  const stoppedOrPausedInns = new Set<string>();

  for (const p of posologies) {
    const key = (p.drug_inn_en || "").trim().toLowerCase();
    if (!key) continue;
    const cleanDisp = (p.drug_display_es || p.drug_inn_en).split(" (")[0].trim();

    if (p.status === "stop" || p.status === "pause") {
      stoppedOrPausedInns.add(key);
      stoppedOrPausedDisplayNames.push(
        `${cleanDisp} (${p.status === "stop" ? "suspendido" : "pausado"})`,
      );
      continue;
    }

    if (key === "mycophenolate" && p.timing_note_es && MYFORTIC_EC_MPS_RE.test(p.timing_note_es)) {
      hasExplicitMyforticNote = true;
    }

    if (seenKeys.has(key)) continue;
    seenKeys.add(key);

    const baseDs = baseByInn.get(key);
    const doseText =
      typeof p.dose_value === "number" && p.dose_value > 0
        ? `${p.dose_value} ${p.dose_unit || "mg"}`
        : baseDs?.drug.raw_dose_text || null;

    activeEntries.push({
      name: cleanDisp || key,
      status: baseDs?.drug.is_chronic ? "chronic" : "new_rx",
      treatment_stage:
        p.status === "start" ? "to_start" : baseDs?.drug.treatment_stage || "chronic_months",
      prescription_source: baseDs?.drug.prescription_source || "prescribed_md",
      purpose_code: baseDs?.drug.purpose_code || null,
      dose_text: doseText,
    });
    activeDisplayNames.push(cleanDisp);
  }

  // Also include any active resolved drug from baseResult not explicitly listed in Step 2 posology
  for (const ds of baseResult.drugs || []) {
    if (!ds.drug.resolved) continue;
    const key = ds.drug.inn_en.trim().toLowerCase();
    const cleanDisp = ds.drug.inn_es.split(" (")[0].trim();
    if (ds.drug.is_paused_by_md) {
      if (!stoppedOrPausedInns.has(key)) {
        stoppedOrPausedDisplayNames.push(`${cleanDisp} (pausado)`);
      }
      continue;
    }
    if (stoppedOrPausedInns.has(key) || seenKeys.has(key)) continue;
    seenKeys.add(key);
    activeEntries.push({
      name: ds.drug.input_query || cleanDisp,
      status: ds.drug.is_chronic ? "chronic" : "new_rx",
      treatment_stage: ds.drug.treatment_stage || (ds.drug.is_chronic ? "chronic_months" : "to_start"),
      prescription_source: ds.drug.prescription_source || "prescribed_md",
      purpose_code: ds.drug.purpose_code || null,
      dose_text: ds.drug.raw_dose_text || null,
    });
    activeDisplayNames.push(cleanDisp);
  }

  return {
    activeEntries,
    activeDisplayNames,
    stoppedOrPausedDisplayNames,
    hasExplicitMyforticNote,
  };
}

/** Build a fast offline-first AnalyzeRequest for the final pre-print audit (0% PHI). */
export function buildPrePrintAnalyzeRequest(
  extraction: FinalPrintRegimenExtraction,
  profile: PatientProfileInput,
  careContext: CareContextInput,
  lang: "es" | "en" | "pt" = "es",
): AnalyzeRequest {
  return {
    medications: extraction.activeEntries.map((e) => e.name),
    medication_entries: extraction.activeEntries,
    chronic_medications: extraction.activeEntries
      .filter((e) => e.status === "chronic")
      .map((e) => e.name),
    profile,
    care_context: careContext,
    lang,
    use_live_apis: false,
  };
}

/**
 * Compile the deterministic PrintSafetyAudit verdict from the freshly analyzed final regimen
 * + client-side posology safety alerts.
 */
export function buildPrintSafetyAudit(params: {
  freshAnalysis: AnalyzeResponse;
  extraction: FinalPrintRegimenExtraction;
  agreedPlan: AgreedActionPlan | null;
  extraPosologyRefs?: Record<string, DrugPosologyReference>;
  templateMode: PrintTemplateMode;
  auditSource: "live_final_reanalysis" | "local_snapshot_fallback";
  verifiedAtEs: string;
}): PrintSafetyAudit {
  const {
    freshAnalysis,
    extraction,
    agreedPlan,
    extraPosologyRefs = {},
    templateMode,
    auditSource,
    verifiedAtEs,
  } = params;

  const blocking: PrintAuditAlertItem[] = [];
  const cautions: PrintAuditAlertItem[] = [];
  const seenKeys = new Set<string>();

  const pushUnique = (list: PrintAuditAlertItem[], item: PrintAuditAlertItem) => {
    const k = `${item.category_label_es}|${item.drugs_label_es}|${item.title_es}`.toLowerCase();
    if (seenKeys.has(k)) return;
    seenKeys.add(k);
    list.push(item);
  };

  // 1. Drug Allergies / Cross-Reactivity (Always blocking)
  for (const al of freshAnalysis.allergy_alerts || []) {
    pushUnique(blocking, {
      id: `al:${al.drug_inn_en}:${al.tag}`,
      severity: "critical",
      category_label_es: "Alergia / Reactividad cruzada",
      drugs_label_es: al.drug_inn_es,
      title_es: al.label_es,
      action_note_es: al.clinical_detail_es,
    });
  }

  // 2. Exact & Same-Class Duplications
  for (const dup of freshAnalysis.duplicate_alerts || []) {
    const item: PrintAuditAlertItem = {
      id: `dup:${dup.inn_en}:${dup.class_id || "exact"}`,
      severity: dup.severity === "major" ? "major" : "moderate",
      category_label_es: dup.duplication_kind === "same_class" ? "Duplicidad de clase" : "Duplicidad exacta",
      drugs_label_es: (dup.involved_inns_es && dup.involved_inns_es.length > 0
        ? dup.involved_inns_es
        : dup.source_inputs
      ).join(" + "),
      title_es: dup.title_es,
      action_note_es: dup.resolution_summary_es || dup.clinical_detail_es,
    };
    if (dup.severity === "major" || dup.duplication_kind === "same_class") {
      pushUnique(blocking, item);
    } else {
      pushUnique(cautions, item);
    }
  }

  // 3. Concomitant Drug-Drug Interactions (skip MMF + PPI ONLY if Myfortic®/EC-MPS is explicitly documented!)
  for (const inter of freshAnalysis.interactions || []) {
    const aEn = (inter.drug_a_en || "").toLowerCase();
    const bEn = (inter.drug_b_en || "").toLowerCase();
    const isMmfPpiPair =
      (aEn === "mycophenolate" && PPI_OR_PCAB_INNS.has(bEn)) ||
      (bEn === "mycophenolate" && PPI_OR_PCAB_INNS.has(aEn));
    if (isMmfPpiPair && extraction.hasExplicitMyforticNote) {
      continue;
    }

    const drugsPair = `${inter.drug_a_es.split(" (")[0]} + ${inter.drug_b_es.split(" (")[0]}`;
    const isMajorOrAvoid = inter.severity === "major" || inter.actionability_tier === "avoid_modify";
    const item: PrintAuditAlertItem = {
      id: `ddi:${inter.finding_id}`,
      severity: isMajorOrAvoid ? "major" : "moderate",
      category_label_es: isMajorOrAvoid ? "Interacción mayor" : "Interacción moderada / horario",
      drugs_label_es: drugsPair,
      title_es: inter.title_es,
      action_note_es: inter.spacing_solvable && inter.spacing_note_es
        ? inter.spacing_note_es
        : inter.management_es,
    };
    if (isMajorOrAvoid) {
      pushUnique(blocking, item);
    } else if (inter.severity === "moderate" || inter.actionability_tier === "adjust_monitor") {
      pushUnique(cautions, item);
    }
  }

  // 4. CYP / Transporter Phenoconversions
  for (const ph of freshAnalysis.phenoconversions || []) {
    const item: PrintAuditAlertItem = {
      id: `ph:${ph.finding_id}`,
      severity: ph.severity === "major" ? "major" : "moderate",
      category_label_es: `Fenoconversión ${ph.enzyme}`,
      drugs_label_es: `${ph.perpetrator_es.split(" (")[0]} → ${ph.victim_es.split(" (")[0]}`,
      title_es: `${ph.enzyme}: ${ph.effective_phenotype_shift}`,
      action_note_es: ph.clinical_detail_es,
    };
    if (ph.severity === "major") {
      pushUnique(blocking, item);
    } else {
      pushUnique(cautions, item);
    }
  }

  // 5. Critical & Major 4-Axis Hospital Safety Findings
  for (const hf of freshAnalysis.hospital_safety?.findings || []) {
    const drugsTxt =
      hf.involved_drugs_es && hf.involved_drugs_es.length > 0
        ? hf.involved_drugs_es.join(" + ")
        : hf.drug_inn_es || "Esquema hospitalario";
    if (hf.severity === "critical" || hf.severity === "major") {
      pushUnique(blocking, {
        id: `hosp:${hf.finding_id}`,
        severity: hf.severity,
        category_label_es: "Seguridad 4-Ejes Hospitalario",
        drugs_label_es: drugsTxt,
        title_es: hf.title_es,
        action_note_es: hf.action_cue_es,
      });
    } else if (hf.severity === "moderate") {
      pushUnique(cautions, {
        id: `hosp:${hf.finding_id}`,
        severity: "moderate",
        category_label_es: "Vigilancia 4-Ejes",
        drugs_label_es: drugsTxt,
        title_es: hf.title_es,
        action_note_es: hf.action_cue_es,
      });
    }
  }

  // 6. Confirmed Actionable PGx Conflicts (Lane 1 confirmed only; unconfirmed raw DNA goes to caution!)
  for (const ds of freshAnalysis.drugs || []) {
    for (const pgx of ds.pgx_findings || []) {
      if (!pgx.using_known_genotype) continue;
      if (pgx.actionability_tier !== "avoid_modify" && pgx.actionability_tier !== "adjust_monitor") {
        continue;
      }
      const isExploratory = pgx.evidence_status === "exploratory_raw_unconfirmed";
      const item: PrintAuditAlertItem = {
        id: `pgx:${pgx.finding_id}`,
        severity: !isExploratory && pgx.actionability_tier === "avoid_modify" ? "major" : "moderate",
        category_label_es: isExploratory ? `PGx sin confirmar (${pgx.gene})` : `Farmacogenética ${pgx.gene}`,
        drugs_label_es: pgx.drug_inn_es.split(" (")[0],
        title_es: `${pgx.gene} ${pgx.known_phenotype || ""} — ${pgx.guideline_name}`,
        action_note_es: pgx.dose_guidance_summary_es || pgx.clinical_detail_es,
      };
      if (!isExploratory && pgx.actionability_tier === "avoid_modify") {
        pushUnique(blocking, item);
      } else {
        pushUnique(cautions, item);
      }
    }
  }

  // 7. Client-side Posology Safety Alerts on Agreed Step 2 Posologies (against the fresh final analysis!)
  const agreedPos = agreedPlan?.posologies || [];
  if (agreedPos.length > 0) {
    const posAlerts = evaluatePosologyAlerts(agreedPos, freshAnalysis, extraPosologyRefs);
    for (const pa of posAlerts) {
      const item: PrintAuditAlertItem = {
        id: `pos:${pa.alert_id}`,
        severity: pa.severity === "critical" ? "critical" : pa.severity === "major" ? "major" : "moderate",
        category_label_es: "Alerta posológica",
        drugs_label_es: pa.drug_inn_es.split(" (")[0],
        title_es: pa.title_es,
        action_note_es: pa.suggested_check_es || pa.detail_es,
      };
      if (pa.severity === "critical" || pa.severity === "major") {
        pushUnique(blocking, item);
      } else {
        pushUnique(cautions, item);
      }
    }
  }

  // 8. Relevant Exposure Alerts (Alcohol / Smoking / Calcium / St. John's Wort)
  for (const ex of freshAnalysis.exposure_alerts || []) {
    if (ex.severity === "major") {
      pushUnique(blocking, {
        id: `exp:${ex.exposure}:${ex.drug_inn_en}`,
        severity: "major",
        category_label_es: `Exposición (${ex.exposure_label_es})`,
        drugs_label_es: ex.drug_inn_es.split(" (")[0],
        title_es: ex.title_es,
        action_note_es: ex.practical_advice_es || ex.clinical_detail_es,
      });
    } else if (ex.severity === "moderate") {
      pushUnique(cautions, {
        id: `exp:${ex.exposure}:${ex.drug_inn_en}`,
        severity: "moderate",
        category_label_es: `Hábito / Exposición (${ex.exposure_label_es})`,
        drugs_label_es: ex.drug_inn_es.split(" (")[0],
        title_es: ex.title_es,
        action_note_es: ex.practical_advice_es || ex.clinical_detail_es,
      });
    }
  }

  let status: PrintSafetyAuditStatus;
  let headline_es: string;
  let summary_es: string;
  const activeCount = extraction.activeDisplayNames.length;
  const stoppedCount = extraction.stoppedOrPausedDisplayNames.length;
  const scopeNote = `${activeCount} fármaco${activeCount === 1 ? "" : "s"} activo${activeCount === 1 ? "" : "s"}${
    stoppedCount > 0 ? ` (${stoppedCount} suspendido${stoppedCount === 1 ? "" : "s"}/pausado${stoppedCount === 1 ? "" : "s"} excluidos)` : ""
  }`;

  if (blocking.length > 0) {
    status = "persisting_alerts";
    headline_es = `ALERTA DE VERIFICACIÓN FINAL: PERSISTE${blocking.length === 1 ? "" : "N"} ${blocking.length} INTERACCIÓN${blocking.length === 1 ? "" : "ES"} / ALERTA${blocking.length === 1 ? "" : "S"} MAYOR${blocking.length === 1 ? "" : "ES"} O CRÍTICA${blocking.length === 1 ? "" : "S"}`;
    summary_es = `Última evaluación realizada sobre el esquema final a imprimir (${scopeNote}): persisten ${blocking.length} alerta(s) mayor(es)/crítica(s)${
      cautions.length > 0 ? ` y ${cautions.length} precaución(es) moderada(s)` : ""
    }. Debe quedar constancia explícita y plan de vigilancia antes de entregar al paciente.`;
  } else if (cautions.length > 0) {
    status = "passed_with_cautions";
    headline_es = `VERIFICACIÓN FINAL PREVIA A IMPRESIÓN: SIN INTERACCIONES MAYORES · ${cautions.length} PRECAUCIÓN${cautions.length === 1 ? "" : "ES"} DE VIGILANCIA / HORARIO`;
    summary_es = `Última evaluación aprobada para alertas mayores/críticas sobre el esquema final (${scopeNote}); persisten ${cautions.length} precaución(es) moderada(s) o de separación horaria que quedan indicadas por escrito abajo.`;
  } else {
    status = "passed_clean";
    headline_es = "VERIFICACIÓN FINAL PREVIA A IMPRESIÓN: APROBADA — SIN INTERACCIONES NI ALERTAS PENDIENTES";
    summary_es = `Última evaluación completada satisfactoriamente sobre el esquema final (${scopeNote}): sin interacciones mayores ni moderadas, sin duplicidades, sin alergias ni alertas posológicas críticas pendientes.`;
  }

  return {
    status,
    audit_source: auditSource,
    verified_at_es: verifiedAtEs,
    template_mode: templateMode,
    evaluated_active_drugs_es: extraction.activeDisplayNames,
    stopped_or_paused_drugs_es: extraction.stoppedOrPausedDisplayNames,
    headline_es,
    summary_es,
    blocking_items: blocking,
    caution_items: cautions,
    no_samd_footer_es:
      auditSource === "live_final_reanalysis"
        ? "Verificación automática en vivo previa a impresión sobre el esquema final (Concomitant Pascal · No-SaMD · 0 % PHI). No sustituye el criterio clínico del profesional tratante."
        : "Verificación local sobre el último análisis disponible (sin conexión en vivo al imprimir · No-SaMD · 0 % PHI). Confirmar manualmente cualquier medicamento añadido sin re-analizar.",
  };
}
