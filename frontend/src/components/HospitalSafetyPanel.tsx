"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  Building2,
  Check,
  CheckCircle2,
  Copy,
  Droplets,
  ExternalLink,
  FlaskConical,
  HeartPulse,
  Info,
  Lock,
  PlusCircle,
  ShieldAlert,
  Utensils,
} from "lucide-react";
import {
  formatLocalLabsForClinicalRecord,
  getEvaluatedLocalLabBadges,
  type LocalHospitalLabsRecord,
} from "@/lib/hospitalLocalLabs";
import { copyTextSafe } from "@/lib/mobileUtils";
import type {
  HospitalAxisId,
  HospitalAxisStatus,
  HospitalFindingSeverity,
  HospitalSafetyAssessment,
  HospitalSafetyFinding,
  LongitudinalRoundDelta,
  RouteTubeCompatibility,
  TherapeuticOption,
} from "@/lib/types";

interface HospitalSafetyPanelProps {
  assessment: HospitalSafetyAssessment;
  longitudinalDelta?: LongitudinalRoundDelta | null;
  onResetRoundComparison?: () => void;
  localHospitalLabs?: LocalHospitalLabsRecord;
  existingPlanLabs?: string[];
  selectedDecisionIds?: string[];
  onToggleStructuredOption?: (finding: HospitalSafetyFinding, option: TherapeuticOption) => void;
  onAddMonitoringCueToPlan?: (cueText: string) => void;
  onJumpToExam?: (examId: string) => void;
}

const AXIS_ICON: Record<HospitalAxisId, typeof Droplets> = {
  renal: Droplets,
  hepatic: HeartPulse,
  metabolic_electrolyte: Activity,
  nutritional_route: Utensils,
};

const STATUS_STYLE: Record<
  HospitalAxisStatus,
  { border: string; badge: string; label: string; dot: string }
> = {
  critical: {
    border: "border-rose-400 bg-rose-50/70",
    badge: "bg-rose-800 text-white",
    label: "Crítico",
    dot: "bg-rose-600",
  },
  caution: {
    border: "border-amber-400 bg-amber-50/70",
    badge: "bg-amber-800 text-white",
    label: "Precaución",
    dot: "bg-amber-600",
  },
  monitor: {
    border: "border-sky-300 bg-sky-50/70",
    badge: "bg-sky-800 text-white",
    label: "Vigilar",
    dot: "bg-sky-600",
  },
  clear: {
    border: "border-emerald-300 bg-emerald-50/60",
    badge: "bg-emerald-800 text-white",
    label: "Sin alertas",
    dot: "bg-emerald-600",
  },
  not_triggered: {
    border: "border-slate-200 bg-slate-50/80",
    badge: "bg-slate-200 text-slate-700",
    label: "Sin factores",
    dot: "bg-slate-400",
  },
};

const SEV_STYLE: Record<HospitalFindingSeverity, { wrap: string; pill: string; label: string }> = {
  critical: {
    wrap: "border-l-4 border-rose-600 bg-rose-50/50 ring-1 ring-rose-200",
    pill: "bg-rose-800 text-white",
    label: "CRÍTICO",
  },
  major: {
    wrap: "border-l-4 border-amber-500 bg-amber-50/40 ring-1 ring-amber-200",
    pill: "bg-amber-800 text-white",
    label: "MAYOR",
  },
  moderate: {
    wrap: "border-l-4 border-sky-500 bg-sky-50/35 ring-1 ring-sky-200",
    pill: "bg-sky-800 text-white",
    label: "VIGILAR",
  },
  info: {
    wrap: "border-l-4 border-slate-400 bg-slate-50/60 ring-1 ring-slate-200",
    pill: "bg-slate-700 text-white",
    label: "INFO",
  },
};

const ROUTE_BADGE: Partial<Record<RouteTubeCompatibility, { label: string; cls: string }>> = {
  do_not_crush_seek_alt: {
    label: "NO TRITURAR (SNG/PEG)",
    cls: "bg-rose-100 text-rose-950 ring-1 ring-rose-400",
  },
  hold_feed_or_separate: {
    label: "PAUSAR NE (1–2 h)",
    cls: "bg-amber-100 text-amber-950 ring-1 ring-amber-400",
  },
  y_site_or_tpn_incompatibility: {
    label: "INCOMPATIBLE NPT / VÍA Y",
    cls: "bg-rose-100 text-rose-950 ring-1 ring-rose-400",
  },
  avoid_enteral_needs_iv_bridge: {
    label: "PUENTE IV / VÍA ALTERNATIVA",
    cls: "bg-indigo-100 text-indigo-950 ring-1 ring-indigo-400",
  },
};

export type ClinicalActionVerb = "suspend_avoid" | "adjust_route_dose" | "space_feed" | "monitor_tdm";

export function classifyFindingClinicalVerb(f: HospitalSafetyFinding): ClinicalActionVerb {
  const cue = `${f.title_es || ""} ${f.action_cue_es || ""}`.toLowerCase();
  if (
    f.route_tube_status === "hold_feed_or_separate" ||
    /\b(?:espaciar|pausar\s+ne|pausar\s+nutrici[oó]n|separar\s+\d)/i.test(cue)
  ) {
    return "space_feed";
  }
  if (
    f.severity === "critical" ||
    f.route_tube_status === "do_not_crush_seek_alt" ||
    f.route_tube_status === "y_site_or_tpn_incompatibility" ||
    /\b(?:suspender|evitar|contraindicad|no\s+triturar|retirar)\b/i.test(cue)
  ) {
    return "suspend_avoid";
  }
  if (
    f.severity === "major" ||
    f.route_tube_status === "avoid_enteral_needs_iv_bridge" ||
    /\b(?:ajustar|reducir|puente|cambiar|sustituir|reemplazar|v[ií]a\s+iv)\b/i.test(cue)
  ) {
    return "adjust_route_dose";
  }
  return "monitor_tdm";
}

const CLINICAL_VERB_META: Record<
  ClinicalActionVerb,
  { label: string; shortLabel: string; activeCls: string; idleCls: string }
> = {
  suspend_avoid: {
    label: "Suspender / Evitar",
    shortLabel: "🔴 Suspender / Evitar",
    activeCls: "bg-rose-800 text-white ring-rose-900",
    idleCls: "bg-rose-50 text-rose-950 ring-rose-300 hover:bg-rose-100",
  },
  adjust_route_dose: {
    label: "Ajustar Dosis / Vía",
    shortLabel: "🟠 Ajustar Dosis / Vía",
    activeCls: "bg-amber-800 text-white ring-amber-900",
    idleCls: "bg-amber-50 text-amber-950 ring-amber-300 hover:bg-amber-100",
  },
  space_feed: {
    label: "Espaciar / Pausa NE",
    shortLabel: "🟡 Espaciar",
    activeCls: "bg-yellow-700 text-white ring-yellow-800",
    idleCls: "bg-yellow-50 text-yellow-950 ring-yellow-300 hover:bg-yellow-100",
  },
  monitor_tdm: {
    label: "Monitorizar / TDM",
    shortLabel: "🔵 Monitorizar / TDM",
    activeCls: "bg-sky-800 text-white ring-sky-900",
    idleCls: "bg-sky-50 text-sky-950 ring-sky-300 hover:bg-sky-100",
  },
};

export function HospitalSafetyPanel({
  assessment,
  longitudinalDelta,
  onResetRoundComparison,
  localHospitalLabs,
  existingPlanLabs = [],
  selectedDecisionIds = [],
  onToggleStructuredOption,
  onAddMonitoringCueToPlan,
  onJumpToExam,
}: HospitalSafetyPanelProps) {
  const [selectedAxis, setSelectedAxis] = useState<HospitalAxisId | "all">("all");
  const [selectedVerb, setSelectedVerb] = useState<ClinicalActionVerb | "all">("all");
  const [sevFilter, setSevFilter] = useState<"all" | "critical" | "major_plus">("all");
  const [onlyNewOrEscalated, setOnlyNewOrEscalated] = useState<boolean>(() =>
    Boolean(longitudinalDelta && (longitudinalDelta.persistent_alert_ids?.length || 0) > 0),
  );
  const [copiedNote, setCopiedNote] = useState(false);

  // Auto-enable noise filter on Round >= 2 whenever persistent alerts exist (one-tap reversible)
  useEffect(() => {
    if (longitudinalDelta && (longitudinalDelta.persistent_alert_ids?.length || 0) > 0) {
      setOnlyNewOrEscalated(true);
    } else if (!longitudinalDelta) {
      setOnlyNewOrEscalated(false);
    }
  }, [longitudinalDelta]);

  const localLabBadges = useMemo(
    () => (localHospitalLabs ? getEvaluatedLocalLabBadges(localHospitalLabs) : []),
    [localHospitalLabs],
  );
  const localLabTextLine = useMemo(
    () => (localHospitalLabs ? formatLocalLabsForClinicalRecord(localHospitalLabs) : ""),
    [localHospitalLabs],
  );

  const existingLabsLower = useMemo(
    () => new Set(existingPlanLabs.map((l) => l.trim().toLowerCase())),
    [existingPlanLabs],
  );

  const newOrEscalatedSet = useMemo(() => {
    if (!longitudinalDelta) return null;
    return new Set([
      ...(longitudinalDelta.new_alert_ids || []),
      ...(longitudinalDelta.escalated_alert_ids || []),
    ]);
  }, [longitudinalDelta]);

  const verbCounts = useMemo(() => {
    const counts: Record<ClinicalActionVerb, number> = {
      suspend_avoid: 0,
      adjust_route_dose: 0,
      space_feed: 0,
      monitor_tdm: 0,
    };
    for (const f of assessment.findings) {
      if (selectedAxis !== "all" && f.axis !== selectedAxis) continue;
      if (onlyNewOrEscalated && newOrEscalatedSet && !newOrEscalatedSet.has(f.finding_id)) continue;
      counts[classifyFindingClinicalVerb(f)] += 1;
    }
    return counts;
  }, [assessment.findings, selectedAxis, onlyNewOrEscalated, newOrEscalatedSet]);

  const filteredFindings = useMemo(() => {
    return assessment.findings.filter((f) => {
      if (selectedAxis !== "all" && f.axis !== selectedAxis) return false;
      if (selectedVerb !== "all" && classifyFindingClinicalVerb(f) !== selectedVerb) return false;
      if (sevFilter === "critical" && f.severity !== "critical") return false;
      if (sevFilter === "major_plus" && f.severity !== "critical" && f.severity !== "major") {
        return false;
      }
      if (onlyNewOrEscalated && newOrEscalatedSet && !newOrEscalatedSet.has(f.finding_id)) {
        return false;
      }
      return true;
    });
  }, [assessment.findings, selectedAxis, selectedVerb, sevFilter, onlyNewOrEscalated, newOrEscalatedSet]);

  const handleCopyEvolution = async () => {
    const settingLabel =
      assessment.care_setting === "icu"
        ? "UCI / Crítico"
        : assessment.care_setting === "emergency_ed"
          ? "Guardia / Urgencias"
          : assessment.care_setting === "hospital_ward"
            ? "Hospitalario / Sala"
            : "Complejidad orgánica/nutricional";
    const lines: string[] = [
      `EVOLUCIÓN SEGURIDAD FARMACOLÓGICA 4-EJES (${settingLabel} · Concomitant Pascal No-SaMD):`,
      assessment.summary_headline_clinical_es,
    ];
    if (assessment.care_goal === "comfort_palliative_let") {
      lines.push(
        `- Objetivo terapéutico: Confort / LET (${assessment.attenuated_findings_count || 0} alerta(s) preventiva(s) atenuada(s); toxicidad sintomática aguda activa).`,
      );
    }
    if (localLabTextLine) {
      lines.push(`- Parámetros de registro local (RAM): ${localLabTextLine}`);
    }
    for (const card of assessment.axis_cards) {
      if (card.active_triggers.length === 0 && card.critical_count === 0 && card.major_count === 0) {
        continue;
      }
      const trigTxt = card.active_trigger_labels_es.length
        ? ` [${card.active_trigger_labels_es.join(", ")}]`
        : "";
      lines.push(`- ${card.axis_label_es}${trigTxt}: ${card.headline_es}`);
    }
    const topFindings = assessment.findings.filter((f) => f.severity === "critical" || f.severity === "major").slice(0, 10);
    if (topFindings.length > 0) {
      lines.push("Hallazgos prioritarios:");
      for (const f of topFindings) {
        lines.push(`  • [${f.severity.toUpperCase()} · ${f.axis}] ${f.title_es} — ${f.action_cue_es}`);
      }
    }
    if (assessment.do_not_crush_drugs_es.length > 0) {
      lines.push(`NO TRITURAR (SNG/PEG): ${assessment.do_not_crush_drugs_es.join(", ")}`);
    }
    if (assessment.npo_or_route_bridge_drugs_es.length > 0) {
      lines.push(`Puente parenteral / vía alternativa si NPO: ${assessment.npo_or_route_bridge_drugs_es.join(", ")}`);
    }
    if (assessment.priority_monitoring_cues_es.length > 0) {
      lines.push(`Controles TDM / laboratorio sugeridos: ${assessment.priority_monitoring_cues_es.join("; ")}`);
    }
    lines.push(
      localLabTextLine
        ? "Nota: referencia bibliográfica categórica No-SaMD; los valores numéricos se añadieron localmente en el navegador para registro HCE (0 % PHI enviado al servidor)."
        : "Nota: referencia bibliográfica categórica No-SaMD (sin valores numéricos de laboratorio ni PHI).",
    );

    const ok = await copyTextSafe(lines.join("\n"));
    if (ok) {
      setCopiedNote(true);
      window.setTimeout(() => setCopiedNote(false), 2200);
    }
  };

  const settingBadge =
    assessment.care_setting === "icu"
      ? "UCI / Crítico"
      : assessment.care_setting === "emergency_ed"
        ? "Hospitalario · Guardia / Urgencias"
        : assessment.care_setting === "hospital_ward"
          ? "Hospitalario · Sala / Piso"
          : assessment.care_setting === "outpatient_complex"
            ? "Ambulatorio · Polifarmacia compleja"
            : "4 Ejes Clínicos";

  return (
    <section
      aria-label="Evaluación Hospitalaria de Seguridad 4-Ejes"
      className="space-y-4 rounded-2xl border-2 border-indigo-200 bg-white p-4 shadow-xs sm:p-5"
    >
      {/* Header bar */}
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-indigo-100 pb-3">
        <div className="min-w-0 flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-900 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
              <Building2 className="h-3.5 w-3.5" aria-hidden="true" />
              {settingBadge}
            </span>
            {assessment.critical_count > 0 && (
              <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-extrabold text-rose-950 ring-1 ring-rose-300">
                <AlertOctagon className="h-3 w-3 text-rose-700" aria-hidden="true" />
                {assessment.critical_count} crítica{assessment.critical_count === 1 ? "" : "s"}
              </span>
            )}
            {assessment.major_count > 0 && (
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-extrabold text-amber-950 ring-1 ring-amber-300">
                <AlertTriangle className="h-3 w-3 text-amber-700" aria-hidden="true" />
                {assessment.major_count} mayor{assessment.major_count === 1 ? "" : "es"}
              </span>
            )}
            {assessment.moderate_count > 0 && (
              <span className="inline-flex items-center gap-1 rounded-full bg-sky-100 px-2.5 py-0.5 text-[11px] font-bold text-sky-950 ring-1 ring-sky-300">
                {assessment.moderate_count} vigilancia
              </span>
            )}
          </div>
          <h3 className="text-sm font-extrabold text-slate-950 sm:text-base">
            Seguridad Farmacológica 4-Ejes (Renal · Hepático · Metabólico · Nutrición y Vía)
          </h3>
          <p className="text-xs leading-relaxed text-slate-700">
            {assessment.summary_headline_clinical_es}
          </p>
        </div>

        <button
          type="button"
          onClick={() => void handleCopyEvolution()}
          className="inline-flex min-h-[38px] shrink-0 items-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-950 transition hover:bg-indigo-100"
        >
          {copiedNote ? (
            <>
              <Check className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
              Evolución copiada
            </>
          ) : (
            <>
              <Copy className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
              Copiar evolución 4-Ejes (0 % PHI)
            </>
          )}
        </button>
      </div>

      {/* Comfort / LET Care Goal Banner (v2.38.0) */}
      {assessment.care_goal === "comfort_palliative_let" && assessment.care_goal_banner_es && (
        <div className="flex flex-wrap items-start gap-2 rounded-xl border border-violet-300 bg-violet-50/75 px-3.5 py-2.5 text-xs text-violet-950">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-violet-700" aria-hidden="true" />
          <div className="space-y-0.5">
            <p className="font-extrabold">Objetivo terapéutico: Confort / Limitación de Esfuerzo Terapéutico (LET)</p>
            <p className="leading-relaxed text-violet-900">{assessment.care_goal_banner_es}</p>
          </div>
        </div>
      )}

      {/* Longitudinal Shift-to-Shift Delta & SADMANS Restart Checklist (v2.38.0 · 0 % PHI) */}
      {longitudinalDelta && (
        <div className="space-y-2.5 rounded-xl border border-sky-200 bg-sky-50/60 p-3 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="font-extrabold text-sky-950">
                Ronda longitudinal vs. {longitudinalDelta.previous_round_label} (0 % PHI):
              </span>
              <span className="rounded-full bg-emerald-700 px-2 py-0.5 text-[10px] font-extrabold text-white">
                +{longitudinalDelta.new_alert_ids.length} NUEVAS
              </span>
              {longitudinalDelta.escalated_alert_ids.length > 0 && (
                <span className="rounded-full bg-rose-700 px-2 py-0.5 text-[10px] font-extrabold text-white">
                  ↑ {longitudinalDelta.escalated_alert_ids.length} ESCALADAS
                </span>
              )}
              <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-bold text-slate-800">
                = {longitudinalDelta.persistent_alert_ids.length} persistentes ({Math.round(longitudinalDelta.fatigue_reduction_pct)} % fatiga separable)
              </span>
              {longitudinalDelta.resolved_alert_ids.length > 0 && (
                <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-bold text-teal-900 ring-1 ring-teal-300">
                  ✓ {longitudinalDelta.resolved_alert_ids.length} resueltas
                </span>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                aria-pressed={onlyNewOrEscalated}
                onClick={() => setOnlyNewOrEscalated((v) => !v)}
                className={`rounded-lg border px-2.5 py-1 text-[11px] font-bold transition ${
                  onlyNewOrEscalated
                    ? "border-sky-700 bg-sky-800 text-white"
                    : "border-sky-300 bg-white text-sky-950 hover:bg-sky-100"
                }`}
              >
                {onlyNewOrEscalated ? "Mostrando solo nuevas/escaladas" : "Ocultar persistentes"}
              </button>
              {onResetRoundComparison && (
                <button
                  type="button"
                  onClick={() => {
                    setOnlyNewOrEscalated(false);
                    onResetRoundComparison();
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-[11px] font-bold text-slate-700 hover:bg-slate-100"
                >
                  Nueva guardia
                </button>
              )}
            </div>
          </div>
          <p className="text-[11px] text-sky-950">{longitudinalDelta.headline_es}</p>
          {onlyNewOrEscalated &&
            ((longitudinalDelta.new_alert_titles_es?.length || 0) > 0 ||
              (longitudinalDelta.escalated_alert_titles_es?.length || 0) > 0) && (
              <div className="rounded-lg border border-sky-200 bg-white/90 px-2.5 py-1.5 text-[11px] text-slate-800">
                <span className="font-extrabold text-sky-950">Resumen global de alertas nuevas/escaladas (4-Ejes + DDI/Duplicidad/Alergia): </span>
                {[
                  ...(longitudinalDelta.escalated_alert_titles_es || []).map((t) => `↑ ${t}`),
                  ...(longitudinalDelta.new_alert_titles_es || []).map((t) => `+ ${t}`),
                ]
                  .slice(0, 6)
                  .join(" · ")}
              </div>
            )}

          {longitudinalDelta.held_pillar_restart_checklist.length > 0 && (
            <div className="space-y-1.5 rounded-lg border border-amber-200 bg-white/90 p-2.5">
              <p className="text-[11px] font-extrabold text-amber-950">
                Checklist Pos-LRA / Pos-NPO · Pilares Crónicos Pausados (SADMANS):
              </p>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {longitudinalDelta.held_pillar_restart_checklist.map((item) => (
                  <div
                    key={`held-${item.medication_input}`}
                    className={`rounded-lg border p-2 text-[11px] ${
                      item.restart_readiness === "ready_for_clinician_review"
                        ? "border-emerald-300 bg-emerald-50/50"
                        : "border-amber-300 bg-amber-50/40"
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-1">
                      <span className="font-extrabold text-slate-950">{item.display_es}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          item.restart_readiness === "ready_for_clinician_review"
                            ? "bg-emerald-700 text-white"
                            : "bg-amber-700 text-white"
                        }`}
                      >
                        {item.restart_readiness === "ready_for_clinician_review"
                          ? "Listo para revisar reinicio"
                          : "Diferir (barrera aguda)"}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[10px] font-semibold text-slate-700">{item.pillar_group_es}</p>
                    {item.blocking_barriers_es.length > 0 && (
                      <p className="mt-0.5 text-[10px] font-bold text-rose-800">
                        Barreras activas: {item.blocking_barriers_es.join(" · ")}
                      </p>
                    )}
                    <p className="mt-0.5 leading-snug text-slate-800">{item.review_guidance_es}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Local RAM Numeric Values Record Strip (if clinician recorded values for HCE) */}
      {localLabBadges.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50/55 px-3 py-2 text-[11px]">
          <span className="inline-flex items-center gap-1 font-extrabold text-teal-950">
            <Lock className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
            Valores registrados localmente (RAM · incluidos al copiar evolución):
          </span>
          {localLabBadges.map((b) => (
            <span
              key={`panel-lab-${b.key}`}
              className={`rounded-md px-2 py-0.5 font-bold ring-1 ${
                b.tone === "critical"
                  ? "bg-rose-50 text-rose-950 ring-rose-300"
                  : b.tone === "caution"
                    ? "bg-amber-50 text-amber-950 ring-amber-300"
                    : "bg-white text-emerald-950 ring-emerald-200"
              }`}
            >
              {b.shortLabel} {b.formattedValue} {b.unit}
              {b.tone !== "normal" ? ` · ${b.tagEs}` : ""}
            </span>
          ))}
        </div>
      )}

      {/* 4 Interactive Axis Summary Cards */}
      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
        {assessment.axis_cards.map((card) => {
          const Icon = AXIS_ICON[card.axis];
          const st = STATUS_STYLE[card.status];
          const isSelected = selectedAxis === card.axis;
          return (
            <button
              key={card.axis}
              type="button"
              aria-pressed={isSelected}
              onClick={() => setSelectedAxis((prev) => (prev === card.axis ? "all" : card.axis))}
              className={`flex flex-col justify-between gap-2 rounded-xl border p-3 text-left transition ${st.border} ${
                isSelected ? "ring-2 ring-indigo-700 ring-offset-1" : "hover:brightness-[0.98]"
              }`}
            >
              <div className="space-y-1.5">
                <div className="flex items-center justify-between gap-1.5">
                  <span className="inline-flex items-center gap-1.5 text-xs font-extrabold text-slate-950">
                    <Icon className="h-3.5 w-3.5 shrink-0 text-indigo-800" aria-hidden="true" />
                    {card.axis_label_es}
                  </span>
                  <span className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-extrabold ${st.badge}`}>
                    {st.label}
                  </span>
                </div>
                <p className="text-[11px] leading-snug text-slate-800">{card.headline_es}</p>
              </div>

              <div className="space-y-1">
                {card.active_trigger_labels_es.length > 0 && (
                  <div className="flex flex-wrap gap-1">
                    {card.active_trigger_labels_es.slice(0, 3).map((lbl) => (
                      <span
                        key={`${card.axis}-${lbl}`}
                        className="rounded bg-white/85 px-1.5 py-0.5 text-[10px] font-bold text-slate-800 ring-1 ring-slate-200"
                      >
                        {lbl}
                      </span>
                    ))}
                    {card.active_trigger_labels_es.length > 3 && (
                      <span className="rounded bg-white/85 px-1.5 py-0.5 text-[10px] font-bold text-slate-600">
                        +{card.active_trigger_labels_es.length - 3}
                      </span>
                    )}
                  </div>
                )}
                {card.affected_drugs_es.length > 0 && (
                  <div className="text-[10px] font-semibold text-slate-700">
                    Fármacos: {card.affected_drugs_es.slice(0, 4).join(", ")}
                    {card.affected_drugs_es.length > 4 ? ` (+${card.affected_drugs_es.length - 4})` : ""}
                  </div>
                )}
              </div>
            </button>
          );
        })}
      </div>

      {/* Dedicated Fast-Scan SNG/PEG Do-Not-Crush & NPO Bridge Sub-Card */}
      {(assessment.do_not_crush_drugs_es.length > 0 || assessment.npo_or_route_bridge_drugs_es.length > 0) && (
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
          {assessment.do_not_crush_drugs_es.length > 0 && (
            <div className="rounded-xl border border-rose-300 bg-rose-50/75 p-3 text-xs">
              <div className="flex items-center gap-1.5 font-extrabold text-rose-950">
                <ShieldAlert className="h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                Sonda enteral (SNG / PEG) — NO TRITURAR ({assessment.do_not_crush_drugs_es.length})
              </div>
              <p className="mt-1 text-[11px] text-rose-900">
                Formas de liberación modificada, cubierta entérica o alto riesgo por sonda; verificar alternativa líquida, dispersable o IV:
              </p>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {assessment.do_not_crush_drugs_es.map((d) => (
                  <span
                    key={`dnc-${d}`}
                    className="rounded-lg bg-white px-2 py-0.5 text-[11px] font-extrabold text-rose-950 ring-1 ring-rose-300"
                  >
                    {d}
                  </span>
                ))}
              </div>
            </div>
          )}
          {assessment.npo_or_route_bridge_drugs_es.length > 0 && (
            <div className="rounded-xl border border-indigo-300 bg-indigo-50/75 p-3 text-xs">
              <div className="flex items-center gap-1.5 font-extrabold text-indigo-950">
                <Info className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
                Ayuno / NPO — Puente crítico de vía alternativa ({assessment.npo_or_route_bridge_drugs_es.length})
              </div>
              <p className="mt-1 text-[11px] text-indigo-900">
                Fármacos que no deben omitirse bruscamente durante NPO prolongado; valorar puente IV/SC/transdérmico o sonda:
              </p>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {assessment.npo_or_route_bridge_drugs_es.map((d) => (
                  <span
                    key={`npo-${d}`}
                    className="rounded-lg bg-white px-2 py-0.5 text-[11px] font-extrabold text-indigo-950 ring-1 ring-indigo-300"
                  >
                    {d}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Priority TDM / Lab Monitoring Chips with 1-Click Add to Agreed Plan */}
      {assessment.priority_monitoring_cues_es.length > 0 && (
        <div className="rounded-xl border border-teal-200 bg-teal-50/60 p-3 text-xs">
          <div className="mb-1.5 flex items-center gap-1.5 font-extrabold text-teal-950">
            <FlaskConical className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
            Controles TDM / laboratorio priorizados (clic para añadir al Plan Acordado):
          </div>
          <div className="flex flex-wrap gap-1.5">
            {assessment.priority_monitoring_cues_es.map((cue) => {
              const alreadyAdded = existingLabsLower.has(cue.trim().toLowerCase());
              return onAddMonitoringCueToPlan ? (
                <button
                  key={`mon-${cue}`}
                  type="button"
                  disabled={alreadyAdded}
                  onClick={() => onAddMonitoringCueToPlan(cue)}
                  className={`inline-flex min-h-[30px] items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                    alreadyAdded
                      ? "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300"
                      : "bg-white text-teal-950 ring-1 ring-teal-300 hover:bg-teal-100"
                  }`}
                >
                  {alreadyAdded ? (
                    <CheckCircle2 className="h-3 w-3 text-emerald-700" aria-hidden="true" />
                  ) : (
                    <PlusCircle className="h-3 w-3 text-teal-700" aria-hidden="true" />
                  )}
                  {cue}
                </button>
              ) : (
                <span
                  key={`mon-${cue}`}
                  className="rounded-lg bg-white px-2.5 py-1 text-[11px] font-semibold text-teal-950 ring-1 ring-teal-200"
                >
                  {cue}
                </span>
              );
            })}
          </div>
        </div>
      )}

      {/* Findings Filter Bar + Findings List */}
      {assessment.findings.length > 0 ? (
        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5 text-xs">
              <span className="font-bold text-slate-700">
                Hallazgos ({filteredFindings.length}/{assessment.total_findings}):
              </span>
              {selectedAxis !== "all" && (
                <button
                  type="button"
                  onClick={() => setSelectedAxis("all")}
                  className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-bold text-indigo-950 ring-1 ring-indigo-300 hover:bg-indigo-200"
                >
                  Eje filtrado × (ver los 4 ejes)
                </button>
              )}
            </div>
            <div className="flex items-center gap-1 rounded-lg bg-slate-100 p-0.5 text-[11px] font-bold">
              {(
                [
                  { id: "all", label: `Todos (${assessment.total_findings})` },
                  {
                    id: "major_plus",
                    label: `Crítico + Mayor (${assessment.critical_count + assessment.major_count})`,
                  },
                  { id: "critical", label: `Solo Críticos (${assessment.critical_count})` },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  aria-pressed={sevFilter === tab.id}
                  onClick={() => setSevFilter(tab.id)}
                  className={`rounded-md px-2 py-1 transition ${
                    sevFilter === tab.id
                      ? "bg-white text-indigo-950 shadow-2xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          {/* Directional Clinical Action Verb Quick Bar (1-hand bedside rounds filter) */}
          <div
            className="flex flex-wrap items-center gap-1.5"
            role="group"
            aria-label="Filtrar hallazgos por verbo clínico"
          >
            <span className="text-[11px] font-bold text-slate-600">Por verbo clínico:</span>
            <button
              type="button"
              aria-pressed={selectedVerb === "all"}
              onClick={() => setSelectedVerb("all")}
              className={`rounded-full px-2.5 py-1 text-[11px] font-extrabold ring-1 transition ${
                selectedVerb === "all"
                  ? "bg-slate-900 text-white ring-slate-900"
                  : "bg-white text-slate-700 ring-slate-300 hover:bg-slate-100"
              }`}
            >
              Todos
            </button>
            {(
              ["suspend_avoid", "adjust_route_dose", "space_feed", "monitor_tdm"] as ClinicalActionVerb[]
            ).map((verb) => {
              const meta = CLINICAL_VERB_META[verb];
              const count = verbCounts[verb];
              if (count === 0 && selectedVerb !== verb) return null;
              const active = selectedVerb === verb;
              return (
                <button
                  key={`verb-${verb}`}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setSelectedVerb((cur) => (cur === verb ? "all" : verb))}
                  className={`rounded-full px-2.5 py-1 text-[11px] font-extrabold ring-1 transition ${
                    active ? meta.activeCls : meta.idleCls
                  }`}
                >
                  {meta.shortLabel} ({count})
                </button>
              );
            })}
          </div>

          {filteredFindings.length === 0 ? (
            <p className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-xs text-slate-600">
              {onlyNewOrEscalated
                ? "Sin hallazgos nuevos o escalados dentro de los 4 Ejes (las alertas nuevas globales de DDI, duplicidad o alergia se muestran en el resumen superior y en la pestaña Cruces)."
                : "Sin hallazgos para este filtro de eje/severidad."}
            </p>
          ) : (
            <div className="space-y-2">
              {filteredFindings.map((f) => {
                const sv = SEV_STYLE[f.severity] || SEV_STYLE.info;
                const routeMeta = f.route_tube_status ? ROUTE_BADGE[f.route_tube_status] : undefined;
                return (
                  <article
                    key={f.finding_id}
                    className={`space-y-1.5 rounded-xl p-3 text-xs ${sv.wrap} ${
                      f.attenuated_by_care_goal ? "opacity-75" : ""
                    }`}
                  >
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className={`rounded px-1.5 py-0.5 text-[10px] font-extrabold ${sv.pill}`}>
                        {sv.label}
                      </span>
                      {f.attenuated_by_care_goal && (
                        <span className="rounded bg-violet-100 px-1.5 py-0.5 text-[10px] font-extrabold text-violet-900 ring-1 ring-violet-300">
                          Atenuado · Confort/LET
                        </span>
                      )}
                      {f.drug_inn_es && (
                        <span className="rounded bg-white px-2 py-0.5 font-extrabold text-slate-950 ring-1 ring-slate-300">
                          {f.drug_inn_es}
                        </span>
                      )}
                      {routeMeta && (
                        <span className={`rounded px-2 py-0.5 text-[10px] font-extrabold ${routeMeta.cls}`}>
                          {routeMeta.label}
                        </span>
                      )}
                      <span className="font-bold text-slate-950">{f.title_es}</span>
                    </div>
                    <p className="leading-relaxed text-slate-800">{f.clinical_detail_es}</p>
                    <div className="rounded-lg bg-white/85 px-2.5 py-1.5 text-[11px] font-semibold text-indigo-950 ring-1 ring-indigo-200/80">
                      Conducta / verificación de referencia: {f.action_cue_es}
                    </div>
                    {onToggleStructuredOption &&
                      f.structured_options &&
                      f.structured_options.length > 0 && (
                        <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                          {f.structured_options.map((opt) => {
                            const isApplied = selectedDecisionIds.includes(opt.option_id);
                            return (
                              <button
                                key={opt.option_id}
                                type="button"
                                aria-pressed={isApplied}
                                onClick={() => onToggleStructuredOption(f, opt)}
                                className={`inline-flex min-h-[30px] items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11px] font-extrabold transition ${
                                  isApplied
                                    ? "bg-emerald-700 text-white shadow-2xs"
                                    : "bg-indigo-900 text-white hover:bg-indigo-800"
                                }`}
                              >
                                {isApplied ? (
                                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-200" aria-hidden="true" />
                                ) : (
                                  <PlusCircle className="h-3.5 w-3.5 shrink-0 text-amber-300" aria-hidden="true" />
                                )}
                                <span>
                                  {isApplied
                                    ? `Aplicado en Plan: ${opt.label_es}`
                                    : `Aplicar al Plan: ${opt.label_es}`}
                                </span>
                              </button>
                            );
                          })}
                        </div>
                      )}
                    <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5 text-[11px] text-slate-600">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {f.monitoring_cues_es.map((mc) => {
                          const added = existingLabsLower.has(mc.trim().toLowerCase());
                          return onAddMonitoringCueToPlan ? (
                            <button
                              key={`${f.finding_id}-${mc}`}
                              type="button"
                              disabled={added}
                              onClick={() => onAddMonitoringCueToPlan(mc)}
                              className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-bold ${
                                added
                                  ? "bg-emerald-100 text-emerald-900"
                                  : "bg-teal-50 text-teal-900 ring-1 ring-teal-200 hover:bg-teal-100"
                              }`}
                            >
                              {added ? "✓ En plan:" : "+ Plan:"} {mc}
                            </button>
                          ) : (
                            <span
                              key={`${f.finding_id}-${mc}`}
                              className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700"
                            >
                              {mc}
                            </span>
                          );
                        })}
                        {onJumpToExam && f.linked_lab_exam_ids[0] && (
                          <button
                            type="button"
                            onClick={() => onJumpToExam(f.linked_lab_exam_ids[0])}
                            className="rounded bg-indigo-50 px-2 py-0.5 text-[10px] font-bold text-indigo-900 underline hover:bg-indigo-100"
                          >
                            Ver matriz de examen
                          </button>
                        )}
                      </div>
                      {f.official_reference_url ? (
                        <a
                          href={f.official_reference_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 text-[10px] font-semibold text-teal-800 hover:underline"
                        >
                          {f.source_citation}
                          <ExternalLink className="h-3 w-3" aria-hidden="true" />
                        </a>
                      ) : (
                        <span className="text-[10px] font-medium text-slate-500">{f.source_citation}</span>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      ) : (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50/70 px-3.5 py-2.5 text-xs font-medium text-emerald-950">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
          No se detectaron alertas críticas ni mayores para los parámetros categóricos marcados en los 4 ejes. Marca factores adicionales arriba (Renal, Hepático, Metabólico o Nutrición/Vía) si deseas evaluar otros escenarios hospitalarios.
        </div>
      )}

      {/* No-SaMD / Zero-PHI Footer Notice */}
      <p className="border-t border-slate-100 pt-2 text-[11px] leading-relaxed text-slate-500">
        {assessment.no_samd_notice_es}
      </p>
    </section>
  );
}
