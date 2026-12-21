"use client";

import { useMemo, useState } from "react";
import {
  AlertTriangle,
  Award,
  BookOpen,
  CheckCircle2,
  Cpu,
  Dna,
  HelpCircle,
  Layers,
  Microscope,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import {
  COMPLETE_EVIDENCE_VARIABLES,
  EVIDENCE_LEVEL_SUMMARIES,
  resolveFeatureEvidenceEntry,
  type ActionabilityPotential,
  type CubeActionCell,
  type CubeQueryRequest,
  type CubeSliceResponse,
  type EvidenceVariableEntry,
  type HierarchyGrade,
  type PlatformType,
  type TechReadStatus,
} from "@/lib/cube";

interface CubeFeatureEvidenceDossierProps {
  request: CubeQueryRequest;
  response: CubeSliceResponse;
  focusedFeatureKey?: string | null;
  onSelectFeatureKey?: (key: string) => void;
}

interface EvaluatedFeatureItem {
  key: string;
  cell: CubeActionCell;
  entry: EvidenceVariableEntry | null;
  grade: HierarchyGrade;
  plainTitle: string;
}

const GRADE_ORDER: Record<HierarchyGrade, number> = {
  A: 0,
  B: 1,
  C: 2,
  D: 3,
  E: 4,
};

const ALERT_TIER_ORDER: Record<string, number> = {
  TIER_0_STAT: 0,
  TIER_1_SHORT_TERM: 1,
  TIER_2_PASSPORT: 2,
  TIER_3_MONITOR: 3,
  TIER_4_SUPPRESSED: 4,
};

function fallbackGradeFromCell(cell: CubeActionCell): HierarchyGrade {
  const ep = cell.credibility_verdict.epistemic_state;
  if (ep === "SUPPRESSED_NON_ACTIONABLE" || cell.branch === "TRAIT_NOISE") return "E";
  if (cell.branch === "PRS_CALIBRATED" || cell.branch === "ETIOLOGIC_MOD") return "B";
  if (cell.branch === "MONOGENIC_MOD") return "C";
  return "A";
}

function gradeAccentClasses(grade: HierarchyGrade) {
  if (grade === "A") {
    return {
      ring: "border-emerald-300 ring-emerald-500/40",
      headerBg: "from-emerald-600 to-teal-600",
      softBg: "bg-emerald-50/80 border-emerald-200",
      badge: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
      pill: "bg-emerald-600 text-white",
    };
  }
  if (grade === "B") {
    return {
      ring: "border-sky-300 ring-sky-500/40",
      headerBg: "from-sky-600 to-cyan-600",
      softBg: "bg-sky-50/80 border-sky-200",
      badge: "bg-sky-100 text-sky-950 ring-1 ring-sky-300",
      pill: "bg-sky-600 text-white",
    };
  }
  if (grade === "C") {
    return {
      ring: "border-amber-300 ring-amber-500/40",
      headerBg: "from-amber-500 to-orange-500",
      softBg: "bg-amber-50/80 border-amber-200",
      badge: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
      pill: "bg-amber-500 text-white",
    };
  }
  if (grade === "D") {
    return {
      ring: "border-slate-300 ring-slate-400/40",
      headerBg: "from-slate-600 to-slate-700",
      softBg: "bg-slate-50 border-slate-200",
      badge: "bg-slate-100 text-slate-800 ring-1 ring-slate-300",
      pill: "bg-slate-600 text-white",
    };
  }
  return {
    ring: "border-rose-300 ring-rose-500/40",
    headerBg: "from-rose-600 to-red-600",
    softBg: "bg-rose-50/80 border-rose-200",
    badge: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
    pill: "bg-rose-600 text-white",
  };
}

function actionabilityBadgeMeta(potential: ActionabilityPotential) {
  if (potential === "ALTO_CLINICO") {
    return {
      short: "Potencial accionable: ALTO (clínico directo)",
      cls: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
    };
  }
  if (potential === "CONDICIONAL_MODIFICADOR") {
    return {
      short: "Potencial accionable: CONDICIONAL (modificador + clínica)",
      cls: "bg-sky-100 text-sky-950 ring-1 ring-sky-300",
    };
  }
  if (potential === "LIMITADO_CONTEXTO") {
    return {
      short: "Potencial accionable: LIMITADO (solo en contexto familiar/clínico)",
      cls: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
    };
  }
  if (potential === "NULO_DESCRIPTIVO") {
    return {
      short: "Potencial accionable: NULO (rasgo descriptivo)",
      cls: "bg-slate-100 text-slate-800 ring-1 ring-slate-300",
    };
  }
  return {
    short: "Potencial accionable: DESCARTADO (NO actuar)",
    cls: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
  };
}

function liveEpistemicLabel(cell: CubeActionCell) {
  const ep = cell.credibility_verdict.epistemic_state;
  if (ep === "ACTIONABLE_CONFIRMED") {
    return {
      label: "Confirmado y accionable hoy",
      cls: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
      dot: "bg-emerald-500",
    };
  }
  if (ep === "ACTIONABLE_PROVISIONAL_CONFIRM") {
    return {
      label: "Señal orientativa · Confirmar en laboratorio médico",
      cls: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
      dot: "bg-amber-500",
    };
  }
  if (ep === "MODIFIER_CALIBRATED") {
    return {
      label: "Calibrado como modificador preventivo",
      cls: "bg-sky-100 text-sky-950 ring-1 ring-sky-300",
      dot: "bg-sky-500",
    };
  }
  if (ep === "NEGATIVE_COMPLETE") {
    return {
      label: "Negativo completo y confiable",
      cls: "bg-teal-100 text-teal-950 ring-1 ring-teal-300",
      dot: "bg-teal-500",
    };
  }
  if (ep === "ABSTAIN_DEFER_ORTHOGONAL") {
    return {
      label: "Incertidumbre alta · Desempate clínico directo",
      cls: "bg-indigo-100 text-indigo-950 ring-1 ring-indigo-300",
      dot: "bg-indigo-500",
    };
  }
  if (ep === "INDETERMINATE_BLIND_SPOT") {
    return {
      label: "No medible hoy · Punto ciego de la técnica",
      cls: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
      dot: "bg-rose-500",
    };
  }
  if (ep === "VUS_UNCERTAIN_MONITOR") {
    return {
      label: "Variante en pausa científica (VUS)",
      cls: "bg-violet-100 text-violet-950 ring-1 ring-violet-300",
      dot: "bg-violet-500",
    };
  }
  if (ep === "VAULTED_CONDITIONAL") {
    return {
      label: "Protegido en bóveda condicional",
      cls: "bg-slate-200 text-slate-900 ring-1 ring-slate-300",
      dot: "bg-slate-500",
    };
  }
  return {
    label: "Suprimido automáticamente (sin validez clínica)",
    cls: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
    dot: "bg-rose-600",
  };
}

function techStatusDisplay(status: TechReadStatus) {
  if (status === "APTO") {
    return {
      text: "Apto ✓",
      cls: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
      cardCls: "border-emerald-200 bg-emerald-50/50",
    };
  }
  if (status === "ORIENTATIVO") {
    return {
      text: "Orientativo / confirmar",
      cls: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
      cardCls: "border-amber-200 bg-amber-50/50",
    };
  }
  if (status === "CIEGO") {
    return {
      text: "Punto ciego ✕",
      cls: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
      cardCls: "border-rose-200 bg-rose-50/50",
    };
  }
  return {
    text: "No repetir en ADN",
    cls: "bg-slate-200 text-slate-800 ring-1 ring-slate-300",
    cardCls: "border-slate-200 bg-slate-50",
  };
}

function activePlatformSlot(
  platform: PlatformType,
): "dtc" | "wes" | "panel" | "wgs" | null {
  if (platform === "DTC_ARRAY_RAW") return "dtc";
  if (platform === "WES") return "wes";
  if (platform === "NGS_PANEL") return "panel";
  if (platform === "WGS_30X_SHORT" || platform === "LONG_READ_HIFI") return "wgs";
  return null;
}

export function CubeFeatureEvidenceDossier({
  request,
  response,
  focusedFeatureKey,
  onSelectFeatureKey,
}: CubeFeatureEvidenceDossierProps) {
  const [localSelectedKey, setLocalSelectedKey] = useState<string | null>(null);

  // Build sorted list of all features evaluated in THIS live consultation, ranked by Cube Hierarchy A -> E
  const evaluatedItems = useMemo<EvaluatedFeatureItem[]>(() => {
    const items: EvaluatedFeatureItem[] = response.cells.map((cell) => {
      const entry = resolveFeatureEvidenceEntry(cell.gene_or_domain);
      const grade = entry?.hierarchyGrade ?? fallbackGradeFromCell(cell);
      return {
        key: cell.gene_or_domain,
        cell,
        entry,
        grade,
        plainTitle: entry?.plainName || cell.gene_or_domain,
      };
    });
    return items.sort((a, b) => {
      const gDiff = GRADE_ORDER[a.grade] - GRADE_ORDER[b.grade];
      if (gDiff !== 0) return gDiff;
      const tDiff =
        (ALERT_TIER_ORDER[a.cell.alert_tier] ?? 9) -
        (ALERT_TIER_ORDER[b.cell.alert_tier] ?? 9);
      if (tDiff !== 0) return tDiff;
      return a.key.localeCompare(b.key);
    });
  }, [response.cells]);

  // Count evaluated items per grade + reference entries per grade
  const gradeCountsInQuery = useMemo(() => {
    const counts: Record<HierarchyGrade, number> = { A: 0, B: 0, C: 0, D: 0, E: 0 };
    for (const item of evaluatedItems) {
      counts[item.grade] += 1;
    }
    return counts;
  }, [evaluatedItems]);

  const selectFeature = (nextKey: string) => {
    setLocalSelectedKey(nextKey);
    onSelectFeatureKey?.(nextKey);
  };

  // Determine the currently active feature key X cleanly without cascading effects
  const effectiveKey =
    focusedFeatureKey ||
    localSelectedKey ||
    evaluatedItems[0]?.key ||
    COMPLETE_EVIDENCE_VARIABLES[0]?.id ||
    "CYP2C19";

  // Match effectiveKey against evaluated items first, then full reference catalog
  const activeEvaluated = useMemo(() => {
    const norm = effectiveKey.trim().toUpperCase();
    const directCell = evaluatedItems.find(
      (it) => it.key.toUpperCase() === norm || it.entry?.id.toUpperCase() === norm,
    );
    if (directCell) return directCell;
    const resolved = resolveFeatureEvidenceEntry(effectiveKey);
    if (!resolved) return null;
    return (
      evaluatedItems.find(
        (it) =>
          it.entry?.id === resolved.id ||
          resolved.matchTokens.some((tok) => tok.toUpperCase() === it.key.toUpperCase()),
      ) || null
    );
  }, [effectiveKey, evaluatedItems]);

  const activeEntry = useMemo<EvidenceVariableEntry | null>(() => {
    if (activeEvaluated?.entry) return activeEvaluated.entry;
    const byId = COMPLETE_EVIDENCE_VARIABLES.find(
      (e) => e.id.toUpperCase() === effectiveKey.trim().toUpperCase(),
    );
    if (byId) return byId;
    return resolveFeatureEvidenceEntry(effectiveKey);
  }, [activeEvaluated, effectiveKey]);

  const activeGrade: HierarchyGrade =
    activeEntry?.hierarchyGrade ??
    (activeEvaluated ? activeEvaluated.grade : "A");

  const activeGradeSummary =
    EVIDENCE_LEVEL_SUMMARIES.find((s) => s.grade === activeGrade) ||
    EVIDENCE_LEVEL_SUMMARIES[0];

  const accent = gradeAccentClasses(activeGrade);

  // Merge curated + live engine citations cleanly without duplicates
  const mergedCitations = useMemo(() => {
    const set = new Set<string>();
    if (activeEntry?.scientificSources) {
      for (const part of activeEntry.scientificSources.split("·")) {
        const trimmed = part.trim();
        if (trimmed) set.add(trimmed);
      }
    }
    if (activeEvaluated?.cell.meaning_block.evidence_citations) {
      for (const cit of activeEvaluated.cell.meaning_block.evidence_citations) {
        const trimmed = cit.trim();
        if (trimmed) set.add(trimmed);
      }
    }
    return Array.from(set);
  }, [activeEntry, activeEvaluated]);

  const currentPlatformSlot = activePlatformSlot(request.assay.platform);

  const handleSelectGradeRung = (grade: HierarchyGrade) => {
    const firstEvaluatedInGrade = evaluatedItems.find((it) => it.grade === grade);
    if (firstEvaluatedInGrade) {
      selectFeature(firstEvaluatedInGrade.key);
      return;
    }
    const firstCatalogInGrade = COMPLETE_EVIDENCE_VARIABLES.find(
      (e) => e.hierarchyGrade === grade,
    );
    if (firstCatalogInGrade) {
      selectFeature(firstCatalogInGrade.id);
    }
  };

  const catalogByGrade = useMemo(() => {
    const grades: HierarchyGrade[] = ["A", "B", "C", "D", "E"];
    return grades.map((g) => ({
      grade: g,
      summary: EVIDENCE_LEVEL_SUMMARIES.find((s) => s.grade === g)!,
      entries: COMPLETE_EVIDENCE_VARIABLES.filter((e) => e.hierarchyGrade === g),
    }));
  }, []);

  const liveBadge = activeEvaluated ? liveEpistemicLabel(activeEvaluated.cell) : null;
  const potentialMeta = activeEntry
    ? actionabilityBadgeMeta(activeEntry.actionabilityPotential)
    : actionabilityBadgeMeta(
        activeGrade === "A"
          ? "ALTO_CLINICO"
          : activeGrade === "B"
            ? "CONDICIONAL_MODIFICADOR"
            : activeGrade === "C"
              ? "LIMITADO_CONTEXTO"
              : activeGrade === "D"
                ? "NULO_DESCRIPTIVO"
                : "REFUTADO_NO_ACTUAR",
      );

  return (
    <section
      id="dossier-evidencia-caracteristica"
      className="rounded-3xl border-2 border-indigo-200 bg-white p-4 shadow-sm sm:p-5 space-y-5"
    >
      {/* Section Header: Cube Hierarchy & Characteristic X Focus */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-100 px-3 py-0.5 text-[11px] font-extrabold text-indigo-950">
            <Award className="h-3.5 w-3.5 text-indigo-700" />
            Jerarquía Oficial del Cubo · Evidencia × Potencial Accionable
          </span>
          <h3 className="text-base font-extrabold text-slate-900 sm:text-lg">
            Dossier de Evidencia centrado en la característica evaluada
          </h3>
          <p className="max-w-3xl text-xs leading-relaxed text-slate-600">
            El Cubo clasifica cada característica en una escalera única de{" "}
            <strong>5 grados (Grado A → Grado E)</strong> según solidez científica y utilidad real
            en tu salud. Selecciona cualquier característica evaluada hoy (o del catálogo) para ver
            su <strong>definición clara</strong>, su <strong>potencial accionable</strong> y{" "}
            <strong>toda la evidencia disponible del Cubo</strong>.
          </p>
        </div>
        <div className="rounded-2xl border border-indigo-200 bg-indigo-50/70 px-3.5 py-2 text-xs">
          <p className="text-[10px] font-extrabold uppercase tracking-wide text-indigo-900">
            Característica enfocada hoy
          </p>
          <p className="font-extrabold text-slate-900">
            {activeEvaluated?.key || activeEntry?.symbol || effectiveKey}
          </p>
          <p className="text-[11px] font-bold text-indigo-800">
            {activeGradeSummary.hierarchyName}
          </p>
        </div>
      </div>

      {/* 5-Grade Visual Cube Hierarchy Ladder (Grado A -> Grado E) */}
      <div className="space-y-2">
        <p className="flex items-center gap-1.5 text-xs font-extrabold text-slate-800">
          <Layers className="h-4 w-4 text-indigo-600" />
          Escalera de Jerarquía del Cubo (haz clic en cualquier grado para comparar características)
        </p>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
          {EVIDENCE_LEVEL_SUMMARIES.map((lvl) => {
            const isActiveRung = lvl.grade === activeGrade;
            const inQueryCount = gradeCountsInQuery[lvl.grade];
            const rungAccent = gradeAccentClasses(lvl.grade);
            return (
              <button
                key={lvl.grade}
                type="button"
                onClick={() => handleSelectGradeRung(lvl.grade)}
                className={`relative flex flex-col justify-between rounded-2xl border p-3 text-left transition ${
                  isActiveRung
                    ? `${rungAccent.softBg} ring-2 ${rungAccent.ring} shadow-xs`
                    : "border-slate-200 bg-slate-50/70 hover:border-indigo-300 hover:bg-white"
                }`}
              >
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between gap-1">
                    <span
                      className={`inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-black ${
                        isActiveRung ? rungAccent.pill : lvl.toneClass
                      }`}
                    >
                      Grado {lvl.grade}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ${
                        inQueryCount > 0
                          ? "bg-white text-slate-900 ring-1 ring-slate-300"
                          : "bg-slate-100 text-slate-500"
                      }`}
                    >
                      {inQueryCount} hoy
                    </span>
                  </div>
                  <p className="text-xs font-extrabold leading-snug text-slate-900">
                    {lvl.hierarchyName.replace(/^Grado [A-E] · /, "")}
                  </p>
                  <p className="text-[10px] font-bold text-slate-600">{lvl.potentialBadge}</p>
                </div>

                <div className="mt-2 space-y-1.5">
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200/80">
                    <div
                      className={`h-full rounded-full ${lvl.barColorClass}`}
                      style={{
                        width:
                          lvl.grade === "A"
                            ? "100%"
                            : lvl.grade === "B"
                              ? "78%"
                              : lvl.grade === "C"
                                ? "52%"
                                : lvl.grade === "D"
                                  ? "24%"
                                  : "8%",
                      }}
                    />
                  </div>
                  {isActiveRung && (
                    <span className="inline-flex items-center gap-1 text-[10px] font-extrabold text-indigo-900">
                      <Sparkles className="h-3 w-3" />
                      Ubicación de esta característica
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Feature Selector Strip: Evaluated in THIS consultation + Reference Catalog Dropdown */}
      <div className="rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-xs font-extrabold text-slate-900">
            Características evaluadas en tu consulta hoy ({evaluatedItems.length}, ordenadas Grado A
            → E):
          </p>
          <label className="flex items-center gap-2 text-[11px] font-bold text-slate-700">
            <span>O consultar otra del Cubo:</span>
            <select
              value={activeEntry?.id || ""}
              onChange={(e) => {
                if (e.target.value) selectFeature(e.target.value);
              }}
              aria-label="Seleccionar característica del catálogo de evidencia del Cubo"
              className="max-w-[240px] rounded-xl border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-900 focus:border-indigo-500 focus:outline-none"
            >
              <option value="" disabled>
                Elegir característica de referencia…
              </option>
              {catalogByGrade.map((group) => (
                <optgroup key={group.grade} label={group.summary.hierarchyName}>
                  {group.entries.map((entry) => (
                    <option key={entry.id} value={entry.id}>
                      [Grado {entry.hierarchyGrade}] {entry.symbol} — {entry.plainName}
                    </option>
                  ))}
                </optgroup>
              ))}
            </select>
          </label>
        </div>

        {evaluatedItems.length === 0 ? (
          <p className="text-xs text-slate-600">
            No hay características cargadas en la consulta actual; puedes inspeccionar cualquier
            característica del Cubo desde el selector superior.
          </p>
        ) : (
          <div className="flex flex-wrap gap-1.5">
            {evaluatedItems.map((it) => {
              const isSelected = activeEvaluated?.cell.cell_id === it.cell.cell_id;
              const pillEp = liveEpistemicLabel(it.cell);
              const gAccent = gradeAccentClasses(it.grade);
              return (
                <button
                  key={it.cell.cell_id}
                  type="button"
                  onClick={() => selectFeature(it.key)}
                  className={`inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-1.5 text-xs font-bold transition ${
                    isSelected
                      ? "border-indigo-600 bg-indigo-600 text-white shadow-xs"
                      : "border-slate-200 bg-white text-slate-800 hover:border-indigo-400 hover:bg-indigo-50/50"
                  }`}
                >
                  <span
                    className={`rounded-md px-1.5 py-0.5 text-[10px] font-black ${
                      isSelected ? "bg-white/20 text-white" : gAccent.badge
                    }`}
                  >
                    {it.grade}
                  </span>
                  <span className={`h-2 w-2 rounded-full ${isSelected ? "bg-white" : pillEp.dot}`} />
                  <span>{it.key}</span>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Central Focused Dossier Card for Characteristic X */}
      <article className={`overflow-hidden rounded-3xl border-2 ${accent.ring} bg-white shadow-xs`}>
        {/* Vivid Grade-Coded Dossier Header */}
        <div className={`bg-gradient-to-r ${accent.headerBg} p-4 text-white sm:p-5`}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-white px-2.5 py-0.5 text-xs font-black text-slate-950 shadow-2xs">
                  {activeGradeSummary.badgeText}
                </span>
                <span className="rounded-full bg-white/20 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                  {activeEntry?.categoryLabel || activeEvaluated?.cell.branch || "Característica"}
                </span>
                {activeEvaluated ? (
                  <span className="rounded-full bg-slate-950/30 px-2.5 py-0.5 text-[11px] font-bold text-white">
                    Evaluada en tu consulta actual ✓
                  </span>
                ) : (
                  <span className="rounded-full bg-slate-950/30 px-2.5 py-0.5 text-[11px] font-bold text-white/90">
                    Catálogo de referencia del Cubo
                  </span>
                )}
              </div>
              <h4 className="text-lg font-extrabold leading-snug sm:text-xl">
                {activeEntry?.plainName || activeEvaluated?.cell.gene_or_domain || effectiveKey}
              </h4>
              <p className="font-mono text-xs text-white/90">
                Marcador / Símbolo:{" "}
                <strong>{activeEntry?.symbol || activeEvaluated?.cell.gene_or_domain}</strong>
                {activeEntry && activeEntry.variableCount > 1
                  ? ` · Agrupa ${activeEntry.variableCount} genes/variables con la misma regla clínica`
                  : ""}
              </p>
            </div>
            <div className="rounded-2xl bg-white/15 px-3.5 py-2.5 text-xs backdrop-blur-xs">
              <p className="text-[10px] font-extrabold uppercase tracking-wide text-white/80">
                Regla del Grado {activeGrade}
              </p>
              <p className="mt-0.5 max-w-xs text-[11px] leading-snug text-white">
                {activeGradeSummary.potentialBadge}
              </p>
            </div>
          </div>
        </div>

        <div className="p-4 sm:p-5 space-y-4 text-xs">
          {/* Live Status in THIS Query (if evaluated today) */}
          {activeEvaluated && liveBadge ? (
            <div className="rounded-2xl border border-indigo-200 bg-indigo-50/50 p-3.5 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 font-extrabold text-indigo-950">
                  <Microscope className="h-4 w-4 text-indigo-600" />
                  Estado en tu consulta actual ({activeEvaluated.key})
                </span>
                <div className="flex flex-wrap items-center gap-1.5">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${liveBadge.cls}`}
                  >
                    {liveBadge.label}
                  </span>
                  <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-bold text-slate-700 ring-1 ring-slate-200">
                    Credibilidad Nivel {activeEvaluated.cell.credibility_verdict.tier} ·{" "}
                    {activeEvaluated.cell.credibility_verdict.qualitative_band}
                  </span>
                </div>
              </div>
              <p className="leading-relaxed text-slate-800">
                {activeEvaluated.cell.meaning_block.what_it_means_yes}
              </p>
              <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px]">
                {activeEvaluated.cell.meaning_block.absolute_risk_pct !== null &&
                  activeEvaluated.cell.meaning_block.absolute_risk_pct !== undefined && (
                    <span className="rounded-lg bg-white px-2.5 py-1 font-extrabold text-cyan-950 ring-1 ring-cyan-200">
                      Riesgo absoluto: {activeEvaluated.cell.meaning_block.absolute_risk_pct} %
                      {activeEvaluated.cell.meaning_block.uncertainty_ci_90_pct?.length === 2
                        ? ` (IC 90 %: ${activeEvaluated.cell.meaning_block.uncertainty_ci_90_pct[0]}–${activeEvaluated.cell.meaning_block.uncertainty_ci_90_pct[1]} %)`
                        : ""}
                    </span>
                  )}
                <span className="rounded-lg bg-white px-2.5 py-1 font-bold text-teal-950 ring-1 ring-teal-200">
                  Paso sugerido:{" "}
                  {activeEvaluated.cell.next_exam_recommendation.modality !== "none"
                    ? activeEvaluated.cell.next_exam_recommendation.title
                    : "No requiere repetir examen genético"}
                </span>
              </div>
            </div>
          ) : (
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3 text-slate-700">
              <strong>Sin datos cargados en esta consulta:</strong> estás consultando la ficha de
              referencia oficial del Cubo. Que no aparezca en tu archivo hoy no significa que seas
              positivo ni negativo.
            </div>
          )}

          {/* 1. Clear Definition of Characteristic X */}
          <div className="rounded-2xl border border-slate-200 bg-slate-50/60 p-4 space-y-2.5">
            <h5 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
              <Dna className="h-4 w-4 text-indigo-600" />
              1. Definición de la característica
            </h5>
            <p className="text-sm leading-relaxed text-slate-800">
              {activeEntry?.characteristicDefinition ||
                activeEvaluated?.cell.meaning_block.what_it_means_yes ||
                "Característica genética evaluada por el motor determinista del Cubo."}
            </p>
            <div className="grid gap-2 sm:grid-cols-2 pt-1">
              {activeEntry?.inheritanceOrMechanism && (
                <div className="rounded-xl bg-white p-2.5 ring-1 ring-slate-200">
                  <p className="text-[10px] font-extrabold uppercase tracking-wide text-slate-500">
                    Mecanismo / Herencia biológica
                  </p>
                  <p className="mt-0.5 font-semibold text-slate-800">
                    {activeEntry.inheritanceOrMechanism}
                  </p>
                </div>
              )}
              {activeEntry?.knownExamples && (
                <div className="rounded-xl bg-white p-2.5 ring-1 ring-slate-200">
                  <p className="text-[10px] font-extrabold uppercase tracking-wide text-slate-500">
                    Ejemplos conocidos / Aplicación práctica
                  </p>
                  <p className="mt-0.5 font-semibold text-teal-950">{activeEntry.knownExamples}</p>
                </div>
              )}
            </div>
          </div>

          {/* 2. Actionability Potential: WHY YES vs WHEN NOT */}
          <div className="space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h5 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
                <ShieldCheck className="h-4 w-4 text-emerald-600" />
                2. Potencial accionable en la vida real
              </h5>
              <span
                className={`rounded-full px-3 py-0.5 text-[11px] font-extrabold ${potentialMeta.cls}`}
              >
                {potentialMeta.short}
              </span>
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              {/* WHY YES / Effect Size */}
              <div
                className={`rounded-2xl border p-4 space-y-1.5 ${
                  activeGrade === "A" || activeGrade === "B"
                    ? "border-emerald-200 bg-emerald-50/70"
                    : activeGrade === "C"
                      ? "border-amber-200 bg-amber-50/70"
                      : "border-slate-200 bg-slate-50"
                }`}
              >
                <p className="flex items-center gap-1.5 font-extrabold text-slate-950">
                  {activeGrade === "E" ? (
                    <ShieldAlert className="h-4 w-4 text-rose-600" />
                  ) : activeGrade === "D" ? (
                    <HelpCircle className="h-4 w-4 text-slate-600" />
                  ) : (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  )}
                  {activeGrade === "D" || activeGrade === "E"
                    ? "Por qué su potencial accionable es nulo o descartado"
                    : "Por qué SÍ es accionable y qué impacto tiene"}
                </p>
                {activeEntry?.actionabilityLabel && (
                  <p className="font-bold text-slate-900">{activeEntry.actionabilityLabel}</p>
                )}
                <p className="leading-relaxed text-slate-800">
                  {activeEntry?.whyActionableDetail || activeEntry?.clinicalSummary}
                </p>
                {activeEntry?.clinicalSummary &&
                  activeEntry.clinicalSummary !== activeEntry.whyActionableDetail && (
                    <p className="pt-1 text-[11px] leading-relaxed text-slate-700">
                      {activeEntry.clinicalSummary}
                    </p>
                  )}
              </div>

              {/* WHEN NOT / Safety Guardrails */}
              <div className="rounded-2xl border border-rose-200 bg-rose-50/60 p-4 space-y-1.5">
                <p className="flex items-center gap-1.5 font-extrabold text-rose-950">
                  <XCircle className="h-4 w-4 text-rose-600" />
                  Cuándo NO es accionable (límites de seguridad)
                </p>
                <p className="leading-relaxed text-slate-800">
                  {activeEntry?.whenNotActionable ||
                    activeEvaluated?.cell.meaning_block.what_it_does_not_mean_no ||
                    "Nunca reemplazar el criterio médico ni suspender un medicamento recetado sin consulta."}
                </p>
                {activeEvaluated &&
                  activeEvaluated.cell.meaning_block.what_it_does_not_mean_no &&
                  activeEntry?.whenNotActionable && (
                    <p className="rounded-xl bg-white/90 p-2.5 text-[11px] text-slate-700 ring-1 ring-rose-200/80">
                      <strong>En tu caso actual:</strong>{" "}
                      {activeEvaluated.cell.meaning_block.what_it_does_not_mean_no}
                    </p>
                  )}
              </div>
            </div>
          </div>

          {/* 3. Available Cube Evidence + 4-Platform Readability Matrix */}
          <div className="rounded-2xl border border-teal-200 bg-teal-50/40 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h5 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
                <BookOpen className="h-4 w-4 text-teal-700" />
                3. Evidencia disponible en el Cubo y legibilidad según tecnología
              </h5>
              {activeEntry && (
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-extrabold ${
                    activeEntry.engineStatus === "ACTIVO_EN_MOTOR_V31"
                      ? "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300"
                      : activeEntry.engineStatus === "FILTRADO_AUTOMATICAMENTE"
                        ? "bg-rose-100 text-rose-950 ring-1 ring-rose-300"
                        : "bg-indigo-100 text-indigo-950 ring-1 ring-indigo-300"
                  }`}
                >
                  {activeEntry.engineStatus === "ACTIVO_EN_MOTOR_V31"
                    ? "Regla activa en motor del Cubo"
                    : activeEntry.engineStatus === "FILTRADO_AUTOMATICAMENTE"
                      ? "Bloqueado automáticamente por el Cubo"
                      : "Curado en catálogo ampliado de referencia"}
                </span>
              )}
            </div>

            {/* Scientific Evidence Pills */}
            <div className="space-y-1.5">
              <p className="text-[11px] font-extrabold uppercase tracking-wide text-slate-600">
                Guías clínicas, ensayos y consorcios que respaldan esta clasificación:
              </p>
              {mergedCitations.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {mergedCitations.map((cit, idx) => (
                    <span
                      key={idx}
                      className="inline-flex items-center gap-1 rounded-xl bg-white px-2.5 py-1 text-[11px] font-bold text-indigo-950 ring-1 ring-indigo-200"
                    >
                      <CheckCircle2 className="h-3 w-3 shrink-0 text-teal-600" />
                      {cit}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-[11px] text-slate-600">
                  Reglas deterministas auditadas en las 7 tablas del Cubo.
                </p>
              )}
              <p className="text-[11px] text-slate-600">
                <strong>Criterio del {activeGradeSummary.badgeText}:</strong>{" "}
                {activeGradeSummary.consensusRule}
              </p>
            </div>

            {/* 4-Platform Technology Readability Matrix */}
            {activeEntry?.techMatrix && (
              <div className="space-y-2 border-t border-teal-200/70 pt-3">
                <p className="flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wide text-slate-700">
                  <Cpu className="h-3.5 w-3.5 text-teal-700" />
                  ¿Qué tipo de prueba genética logra medir esta característica con rigor?
                </p>
                <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
                  {(
                    [
                      ["dtc", "Chip casero (tellmeGen / 23andMe)", activeEntry.techMatrix.dtc],
                      ["wes", "Exoma Completo (WES)", activeEntry.techMatrix.wes],
                      ["panel", "Panel médico dirigido", activeEntry.techMatrix.panel],
                      ["wgs", "Genoma Completo (30x / HiFi)", activeEntry.techMatrix.wgs],
                    ] as const
                  ).map(([slotKey, label, status]) => {
                    const disp = techStatusDisplay(status);
                    const isMine = currentPlatformSlot === slotKey;
                    return (
                      <div
                        key={slotKey}
                        className={`rounded-xl border p-2.5 space-y-1.5 ${disp.cardCls} ${
                          isMine ? "ring-2 ring-indigo-500" : ""
                        }`}
                      >
                        <div className="flex items-center justify-between gap-1">
                          <p className="text-[11px] font-extrabold text-slate-900">{label}</p>
                          {isMine && (
                            <span className="shrink-0 rounded-full bg-indigo-600 px-1.5 py-0.5 text-[9px] font-extrabold text-white">
                              Tu prueba
                            </span>
                          )}
                        </div>
                        <span
                          className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-extrabold ${disp.cls}`}
                        >
                          {disp.text}
                        </span>
                      </div>
                    );
                  })}
                </div>
                <p className="flex items-start gap-1.5 text-[11px] font-medium text-teal-950">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700" />
                  <span>
                    <strong>Nota técnica:</strong> {activeEntry.readableBy}
                  </span>
                </p>
              </div>
            )}
          </div>
        </div>
      </article>
    </section>
  );
}
