"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  ArrowRightLeft,
  Award,
  Ban,
  BookOpenCheck,
  CheckCircle2,
  Dna,
  FlaskConical,
  GitBranch,
  Loader2,
  Lock,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  X,
} from "lucide-react";
import { optimizeRegimen } from "@/lib/api";
import type {
  AlertDrugOptimizationGroup,
  AnalyzeResponse,
  ConflictGraphNode,
  GraphOptimizationPath,
  GraphResolutionStep,
  RegimenOptimizeRequest,
  RegimenOptimizeResponse,
  SimulatedReplacementOption,
} from "@/lib/types";

interface RegimenOptimizerModalProps {
  open: boolean;
  onClose: () => void;
  data: AnalyzeResponse;
  appliedOptionIds: string[];
  onApplySingleOption: (opt: SimulatedReplacementOption, reanalyze?: boolean) => void;
  onApplyGraphPath: (path: GraphOptimizationPath, reanalyze?: boolean) => void;
}

const DISEASE_QUICK_CHIPS: Array<{ code: string; label: string }> = [
  { code: "oncology_transplant", label: "Trasplante / Inmunosupresión" },
  { code: "autoimmune_rheum", label: "Autoinmune / Reumatología" },
  { code: "gastroprotection", label: "Gastroprotección" },
  { code: "gerd_ulcer", label: "ERGE / Úlcera" },
  { code: "h_pylori", label: "Erradicación H. pylori" },
  { code: "antiplatelet_cv", label: "Antiagregación / Stent" },
  { code: "anticoagulation", label: "Anticoagulación (FA / TEV)" },
  { code: "hypertension_hf", label: "HTA / Insuficiencia cardíaca" },
  { code: "dyslipidemia_cv", label: "Dislipidemia / Prev. CV" },
  { code: "diabetes", label: "Diabetes mellitus tipo 2" },
  { code: "neuropathic_pain", label: "Dolor neuropático / Migraña" },
  { code: "depression_anxiety", label: "Depresión / Ansiedad" },
  { code: "epilepsy_neuralgia", label: "Epilepsia" },
  { code: "pain_inflammation", label: "Dolor agudo / Inflamación" },
  { code: "infection_acute", label: "Infección aguda / Hospitalaria" },
];

const TIER_STYLES: Record<
  SimulatedReplacementOption["suitability_tier"],
  { wrap: string; pill: string }
> = {
  optimal: {
    wrap: "border-emerald-300 bg-emerald-50/45",
    pill: "bg-emerald-800 text-white",
  },
  good_with_monitoring: {
    wrap: "border-teal-300 bg-teal-50/35",
    pill: "bg-teal-800 text-white",
  },
  partial_improvement: {
    wrap: "border-amber-300 bg-amber-50/40",
    pill: "bg-amber-800 text-white",
  },
  not_recommended: {
    wrap: "border-rose-300 bg-rose-50/40",
    pill: "bg-rose-800 text-white",
  },
};

function buildOptimizeRequest(
  data: AnalyzeResponse,
  diseaseCodes: string[],
  excludedCandidateInns: string[],
): RegimenOptimizeRequest {
  const medEntries = (data.drugs || [])
    .filter((ds) => ds.drug.resolved && !ds.drug.is_paused_by_md)
    .map((ds) => ({
      name: ds.drug.input_query || ds.drug.inn_es,
      status: (ds.drug.is_chronic ? "chronic" : "new_rx") as "chronic" | "new_rx",
      treatment_stage: ds.drug.treatment_stage,
      prescription_source: ds.drug.prescription_source,
      purpose_code: ds.drug.purpose_code,
      dose_text: ds.drug.raw_dose_text,
    }));
  return {
    medications: medEntries.map((m) => m.name),
    medication_entries: medEntries,
    profile: data.profile_echo,
    lang: data.lang || "es",
    use_live_apis: false,
    active_disease_codes: diseaseCodes,
    excluded_candidate_inns: excludedCandidateInns,
  };
}

function ConflictGraphSvg({
  nodes,
  edges,
  resolvedEdgeIds,
  selectedDrugInn,
  onSelectDrug,
}: {
  nodes: ConflictGraphNode[];
  edges: NonNullable<RegimenOptimizeResponse["conflict_graph"]>["edges"];
  resolvedEdgeIds: Set<string>;
  selectedDrugInn: string | null;
  onSelectDrug: (innEn: string) => void;
}) {
  const drugNodes = useMemo(() => nodes.filter((n) => n.node_kind === "drug"), [nodes]);
  const stateNodes = useMemo(() => nodes.filter((n) => n.node_kind !== "drug"), [nodes]);

  const layout = useMemo(() => {
    const map: Record<string, { x: number; y: number }> = {};
    const nDrugs = drugNodes.length;
    const hasStates = stateNodes.length > 0;
    const cx = hasStates ? 290 : 420;
    const cy = 205;
    const rx = hasStates ? Math.min(205, 132 + nDrugs * 13) : Math.min(265, 145 + nDrugs * 15);
    const ry = Math.min(148, 96 + nDrugs * 9);

    drugNodes.forEach((n, idx) => {
      if (nDrugs === 1) {
        map[n.node_id] = { x: cx, y: cy };
      } else {
        const angle = -Math.PI / 2 + (2 * Math.PI * idx) / nDrugs;
        map[n.node_id] = {
          x: Math.round(cx + rx * Math.cos(angle)),
          y: Math.round(cy + ry * Math.sin(angle)),
        };
      }
    });

    const nStates = stateNodes.length;
    stateNodes.forEach((n, idx) => {
      const span = Math.min(290, Math.max(92, (nStates - 1) * 86));
      const startY = cy - span / 2;
      map[n.node_id] = {
        x: 705,
        y: nStates === 1 ? cy : Math.round(startY + (span * idx) / Math.max(1, nStates - 1)),
      };
    });
    return { map, cx, cy };
  }, [drugNodes, stateNodes]);

  const edgeGeometry = useMemo(() => {
    const { map, cx, cy } = layout;
    return edges
      .map((edge, idx) => {
        const p1 = map[edge.source_id];
        const p2 = map[edge.target_id];
        if (!p1 || !p2) return null;
        const isResolved = resolvedEdgeIds.has(edge.edge_id);
        const mx = (p1.x + p2.x) / 2;
        const my = (p1.y + p2.y) / 2;
        const dx = p2.x - p1.x;
        const dy = p2.y - p1.y;
        const len = Math.hypot(dx, dy) || 1;
        // Normal vector; for short adjacent chords on the drug ring, bend outward away from ring center
        let nx = -dy / len;
        let ny = dx / len;
        const isDrugToDrug = edge.source_id.startsWith("drug:") && edge.target_id.startsWith("drug:");
        let bendMag = len < 165 ? 40 : 26;
        if (isDrugToDrug && len < 190) {
          const outDot = (mx - cx) * nx + (my - cy) * ny;
          if (outDot < 0) {
            nx = -nx;
            ny = -ny;
          }
          bendMag = 46;
        } else if (idx % 2 === 1) {
          nx = -nx;
          ny = -ny;
        }
        const qx = mx + nx * bendMag;
        const qy = my + ny * bendMag;
        // Exact quadratic Bezier midpoint (t = 0.5)
        const lx = Math.round(0.25 * p1.x + 0.5 * qx + 0.25 * p2.x);
        const ly = Math.round(0.25 * p1.y + 0.5 * qy + 0.25 * p2.y);
        const stroke = isResolved
          ? "#059669"
          : edge.severity === "critical"
            ? "#e11d48"
            : edge.severity === "major"
              ? "#d97706"
              : "#0284c7";
        const shortMech =
          edge.mechanism_es.length > 23
            ? `${edge.mechanism_es.slice(0, 21)}…`
            : edge.mechanism_es;
        const pillText = isResolved ? "✓ Resuelto" : shortMech || "Conflicto";
        const pillW = Math.max(82, Math.min(134, pillText.length * 5.6 + 18));
        return { edge, p1, p2, qx, qy, lx, ly, isResolved, stroke, pillText, pillW };
      })
      .filter((item): item is NonNullable<typeof item> => item !== null);
  }, [edges, layout, resolvedEdgeIds]);

  const positions = layout.map;

  return (
    <div className="overflow-x-auto rounded-2xl border border-indigo-200 bg-gradient-to-br from-slate-50 via-white to-indigo-50/40 p-2">
      <svg
        viewBox="0 0 840 410"
        className="mx-auto h-auto w-full min-w-[600px] max-w-[840px]"
        role="img"
        aria-label="Grafo interactivo de conflictos farmacológicos y estado del paciente"
      >
        <defs>
          <marker
            id="opt-arrow-crit"
            viewBox="0 0 10 10"
            refX="8"
            refY="5"
            markerWidth="5"
            markerHeight="5"
            orient="auto-start-reverse"
          >
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#e11d48" />
          </marker>
          <marker
            id="opt-arrow-ok"
            viewBox="0 0 10 10"
            refX="8"
            refY="5"
            markerWidth="5"
            markerHeight="5"
            orient="auto-start-reverse"
          >
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669" />
          </marker>
        </defs>

        {/* Layer 1: Conflict Edge Curves */}
        {edgeGeometry.map(({ edge, p1, p2, qx, qy, isResolved, stroke }) => (
          <path
            key={`line:${edge.edge_id}`}
            d={`M ${p1.x} ${p1.y} Q ${Math.round(qx)} ${Math.round(qy)} ${p2.x} ${p2.y}`}
            fill="none"
            stroke={stroke}
            strokeWidth={isResolved ? 2.4 : edge.severity === "critical" ? 3 : 2.2}
            strokeDasharray={isResolved ? "6 4" : undefined}
            opacity={isResolved ? 0.85 : 0.9}
          />
        ))}

        {/* Layer 2: Drug Nodes */}
        {drugNodes.map((n) => {
          const pos = positions[n.node_id];
          if (!pos) return null;
          const isSelected = Boolean(n.inn_en && selectedDrugInn === n.inn_en);
          const isAlert = n.severity !== "clear";
          const isAnchor = n.anchor_protection_tier === "protected_anchor";
          const fill =
            n.severity === "critical"
              ? "#fff1f2"
              : n.severity === "major"
                ? "#fffbeb"
                : n.severity === "moderate"
                  ? "#f0f9ff"
                  : "#ecfdf5";
          const stroke = isSelected
            ? "#312e81"
            : n.severity === "critical"
              ? "#e11d48"
              : n.severity === "major"
                ? "#d97706"
                : n.severity === "moderate"
                  ? "#0284c7"
                  : "#10b981";
          const shortName = n.label_es.length > 16 ? `${n.label_es.slice(0, 15)}…` : n.label_es;

          return (
            <g
              key={n.node_id}
              transform={`translate(${pos.x}, ${pos.y})`}
              onClick={() => {
                if (n.inn_en && isAlert) onSelectDrug(n.inn_en);
              }}
              style={{ cursor: isAlert ? "pointer" : "default" }}
            >
              {n.is_conflict_hub && (
                <rect
                  x={-68}
                  y={-28}
                  width={136}
                  height={56}
                  rx={16}
                  fill="none"
                  stroke="#4338ca"
                  strokeWidth={2}
                  strokeDasharray="4 3"
                  opacity={0.75}
                />
              )}
              <rect
                x={-62}
                y={-22}
                width={124}
                height={44}
                rx={12}
                fill={fill}
                stroke={stroke}
                strokeWidth={isSelected ? 3 : 2}
              />
              <text textAnchor="middle" y={-3} fontSize="11" fontWeight="800" fill="#0f172a">
                {shortName}
              </text>
              <text textAnchor="middle" y={12} fontSize="8.5" fontWeight="700" fill={stroke}>
                {n.is_conflict_hub
                  ? `HUB · ${n.conflict_degree} alerta(s)`
                  : isAnchor
                    ? `Ancla · ${n.conflict_degree} alerta(s)`
                    : isAlert
                      ? `${n.conflict_degree} alerta(s)`
                      : "Sin alertas"}
              </text>
            </g>
          );
        })}

        {/* Layer 2b: Patient State / Organ / PGx Constraint Nodes */}
        {stateNodes.map((n) => {
          const pos = positions[n.node_id];
          if (!pos) return null;
          const shortLbl = n.label_es.length > 23 ? `${n.label_es.slice(0, 21)}…` : n.label_es;
          return (
            <g key={n.node_id} transform={`translate(${pos.x}, ${pos.y})`}>
              <rect
                x={-102}
                y={-22}
                width={204}
                height={44}
                rx={10}
                fill="#eef2ff"
                stroke="#4f46e5"
                strokeWidth={1.8}
              />
              <text textAnchor="middle" y={-3} fontSize="10" fontWeight="800" fill="#1e1b4b">
                {shortLbl}
              </text>
              <text textAnchor="middle" y={11} fontSize="8.5" fontWeight="600" fill="#4338ca">
                {n.sublabel_es || "Estado del paciente"}
              </text>
            </g>
          );
        })}

        {/* Layer 3: Edge Label Pills rendered LAST so they are NEVER occluded behind node boxes */}
        {edgeGeometry.map(({ edge, lx, ly, isResolved, stroke, pillText, pillW }) => (
          <g
            key={`pill:${edge.edge_id}`}
            transform={`translate(${lx}, ${ly})`}
            style={{ pointerEvents: "none" }}
          >
            <rect
              x={-pillW / 2}
              y={-10}
              width={pillW}
              height={20}
              rx={10}
              fill={isResolved ? "#ecfdf5" : "#ffffff"}
              stroke={stroke}
              strokeWidth={1.15}
            />
            <text
              textAnchor="middle"
              y={3.5}
              fontSize="8.5"
              fontWeight="700"
              fill={isResolved ? "#065f46" : stroke}
            >
              {pillText}
            </text>
          </g>
        ))}
      </svg>

      {/* Legend */}
      <div className="mt-1.5 flex flex-wrap items-center justify-center gap-3 text-[10.5px] font-semibold text-slate-600">
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-rose-600" /> Conflicto crítico / DDI mayor
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-amber-500" /> Conflicto mayor / moderado
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-2.5 w-4 rounded-sm border border-dashed border-indigo-700" /> Nodo Hub prioritario
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-0.5 w-4 border-t-2 border-dashed border-emerald-600" /> Arista resuelta por ruta
        </span>
      </div>
    </div>
  );
}

export function RegimenOptimizerModal({
  open,
  onClose,
  data,
  appliedOptionIds,
  onApplySingleOption,
  onApplyGraphPath,
}: RegimenOptimizerModalProps) {
  const [selectedDiseaseCodes, setSelectedDiseaseCodes] = useState<string[]>([]);
  const [excludedCandidateInns, setExcludedCandidateInns] = useState<string[]>([]);
  const [excludedDisplayMap, setExcludedDisplayMap] = useState<Record<string, string>>({});
  const [result, setResult] = useState<RegimenOptimizeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"graph" | "per_drug">("graph");
  const [selectedDrugInn, setSelectedDrugInn] = useState<string | null>(null);
  const [selectedPathId, setSelectedPathId] = useState<string | null>(null);
  const tabInitForDataRef = useRef<AnalyzeResponse | null>(null);

  // Reset exclusions & tab auto-selection when analyzing a brand-new regimen snapshot
  useEffect(() => {
    setExcludedCandidateInns([]);
    setExcludedDisplayMap({});
    tabInitForDataRef.current = null;
  }, [data]);

  // Run optimization whenever modal opens, disease context changes, or clinician excludes/restores a candidate
  useEffect(() => {
    if (!open) return;
    const ctrl = new AbortController();
    setLoading(true);
    setErrorMsg(null);

    void optimizeRegimen(
      buildOptimizeRequest(data, selectedDiseaseCodes, excludedCandidateInns),
      ctrl.signal,
    )
      .then((res) => {
        setResult(res);
        if (tabInitForDataRef.current !== data) {
          setActiveTab(res.show_conflict_graph ? "graph" : "per_drug");
          tabInitForDataRef.current = data;
        } else if (!res.show_conflict_graph) {
          setActiveTab("per_drug");
        }
        setSelectedDrugInn((prev) =>
          prev && res.drug_groups.some((g) => g.drug_inn_en === prev)
            ? prev
            : res.drug_groups[0]?.drug_inn_en || null,
        );
        setSelectedPathId((prev) =>
          prev && res.conflict_graph?.optimal_paths?.some((p) => p.path_id === prev)
            ? prev
            : res.conflict_graph?.optimal_paths?.[0]?.path_id || null,
        );
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setErrorMsg(err instanceof Error ? err.message : "No se pudo ejecutar la simulación del esquema.");
      })
      .finally(() => setLoading(false));

    return () => ctrl.abort();
  }, [open, data, selectedDiseaseCodes, excludedCandidateInns]);

  const excludeCandidate = (innEn: string, displayEs: string) => {
    const clean = innEn.trim().toLowerCase();
    if (!clean) return;
    setExcludedDisplayMap((prev) => ({ ...prev, [clean]: displayEs || clean }));
    setExcludedCandidateInns((prev) => (prev.includes(clean) ? prev : [...prev, clean].slice(0, 25)));
  };

  const restoreCandidate = (innEn: string) => {
    const clean = innEn.trim().toLowerCase();
    setExcludedCandidateInns((prev) => prev.filter((c) => c !== clean));
  };

  const effectiveDiseaseCodes = useMemo(
    () =>
      selectedDiseaseCodes.length > 0
        ? selectedDiseaseCodes
        : result?.inferred_disease_codes || [],
    [selectedDiseaseCodes, result?.inferred_disease_codes],
  );

  const toggleDiseaseCode = (code: string) => {
    setSelectedDiseaseCodes((prev) => {
      const base = prev.length > 0 ? prev : result?.inferred_disease_codes || [];
      return base.includes(code) ? base.filter((c) => c !== code) : [...base, code].slice(0, 6);
    });
  };

  const selectedPath: GraphOptimizationPath | null = useMemo(() => {
    const paths = result?.conflict_graph?.optimal_paths || [];
    return paths.find((p) => p.path_id === selectedPathId) || paths[0] || null;
  }, [result?.conflict_graph?.optimal_paths, selectedPathId]);

  const resolvedEdgeSet = useMemo(
    () => new Set(selectedPath?.resolved_edge_ids || []),
    [selectedPath],
  );

  const focusedGroup: AlertDrugOptimizationGroup | null = useMemo(() => {
    if (!result?.drug_groups?.length) return null;
    return (
      result.drug_groups.find((g) => g.drug_inn_en === selectedDrugInn) ||
      result.drug_groups[0]
    );
  }, [result?.drug_groups, selectedDrugInn]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-3 backdrop-blur-xs sm:p-5"
      role="dialog"
      aria-modal="true"
      aria-label="Simulador de Reemplazo y Grafo de Conflictos"
    >
      <div className="flex max-h-[92vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-indigo-200 bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-3 bg-gradient-to-r from-indigo-950 via-indigo-900 to-teal-900 px-5 py-4 text-white">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-0.5 text-[10.5px] font-extrabold text-amber-200 ring-1 ring-white/20">
                <GitBranch className="h-3 w-3" aria-hidden="true" />
                Simulación en vivo + Grafo de Conflictos
              </span>
              <span className="rounded-full bg-emerald-400/20 px-2 py-0.5 text-[10px] font-bold text-emerald-100">
                No-SaMD · 0 % PHI
              </span>
            </div>
            <h2 className="text-base font-extrabold sm:text-lg">
              Propuesta de Reemplazo / Ajuste por Interacciones, MBE, Mecanismo y Estado del Paciente
            </h2>
            <p className="text-xs text-indigo-100/90">
              Cada candidato se simula contra el esquema completo y el estado actual del paciente antes de proponerse (protegiendo fármacos ancla).
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar simulador"
            className="rounded-xl p-1.5 text-white/80 transition hover:bg-white/15 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-5">
          {/* Current Disease / Indication Context Selector */}
          <div className="rounded-xl border border-teal-200 bg-teal-50/45 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="inline-flex items-center gap-1.5 font-extrabold text-teal-950">
                <Stethoscope className="h-4 w-4 text-teal-700" aria-hidden="true" />
                Enfermedad / indicación actual del paciente (ajusta MBE y descarta opciones no válidas, ej. H. pylori):
              </span>
              {selectedDiseaseCodes.length > 0 && (
                <button
                  type="button"
                  onClick={() => setSelectedDiseaseCodes([])}
                  className="text-[11px] font-bold text-teal-800 underline hover:text-teal-950"
                >
                  Restablecer inferidas
                </button>
              )}
            </div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {DISEASE_QUICK_CHIPS.map((dc) => {
                const active = effectiveDiseaseCodes.includes(dc.code);
                return (
                  <button
                    key={dc.code}
                    type="button"
                    aria-pressed={active}
                    onClick={() => toggleDiseaseCode(dc.code)}
                    className={`rounded-full px-2.5 py-1 text-[11px] font-bold transition ${
                      active
                        ? "bg-teal-800 text-white shadow-2xs"
                        : "bg-white text-slate-700 ring-1 ring-teal-200 hover:bg-teal-50"
                    }`}
                  >
                    {active ? "✓ " : "+ "}
                    {dc.label}
                  </button>
                );
              })}
            </div>
            {result && result.patient_state_tags_es.length > 0 && (
              <div className="mt-2 flex flex-wrap items-center gap-1.5 border-t border-teal-200/70 pt-2 text-[11px]">
                <span className="font-bold text-slate-700">Estado del paciente considerado:</span>
                {result.patient_state_tags_es.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-md bg-indigo-50 px-2 py-0.5 font-bold text-indigo-950 ring-1 ring-indigo-200"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Active Excluded Candidates Bar (exclude unavailable / unwanted suggestions & re-solve live) */}
          {excludedCandidateInns.length > 0 ? (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-300 bg-amber-50/80 px-3.5 py-2.5 text-xs">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="inline-flex items-center gap-1 font-extrabold text-amber-950">
                  <Ban className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                  Excluidos de esta simulación ({excludedCandidateInns.length}):
                </span>
                {excludedCandidateInns.map((inn) => {
                  const serverMatch = result?.excluded_candidates?.find((x) => x.inn_en === inn);
                  const lbl = serverMatch?.display_es || excludedDisplayMap[inn] || inn;
                  return (
                    <button
                      key={inn}
                      type="button"
                      onClick={() => restoreCandidate(inn)}
                      title={`Volver a incluir ${lbl} en la simulación`}
                      className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 text-[11px] font-extrabold text-amber-950 ring-1 ring-amber-400 transition hover:bg-amber-100"
                    >
                      <span className="line-through decoration-amber-700/70">{lbl}</span>
                      <X className="h-3 w-3 text-amber-800" />
                    </button>
                  );
                })}
              </div>
              <button
                type="button"
                onClick={() => setExcludedCandidateInns([])}
                className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-extrabold text-amber-950 ring-1 ring-amber-300 transition hover:bg-amber-100"
              >
                <RotateCcw className="h-3 w-3" />
                Restablecer todos
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50/75 px-3 py-1.5 text-[11px] text-slate-600">
              <Ban className="h-3.5 w-3.5 shrink-0 text-slate-500" aria-hidden="true" />
              <span>
                ¿Sin stock, intolerancia o prefieres descartar una alternativa (p. ej. Famotidina o Gabapentina)? Usa{" "}
                <strong className="text-slate-800">× Excluir</strong> en cualquier propuesta y el grafo recalculará al instante con respaldo{" "}
                <strong className="text-indigo-900">MBE, Farmacogenética (CPIC) y Guías</strong>.
              </span>
            </div>
          )}

          {loading ? (
            <div className="flex flex-col items-center justify-center gap-2 py-12 text-sm font-semibold text-indigo-900">
              <Loader2 className="h-7 w-7 animate-spin text-indigo-700" />
              Simulando reemplazos contra el esquema completo y construyendo grafo de conflictos…
            </div>
          ) : errorMsg ? (
            <div className="rounded-xl border border-rose-300 bg-rose-50 p-4 text-xs font-semibold text-rose-950">
              {errorMsg}
            </div>
          ) : !result || result.alert_drug_count === 0 ? (
            <div className="flex items-center gap-3 rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-sm font-semibold text-emerald-950">
              <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-700" />
              <div>
                <div>{result?.headline_es || "Sin alertas mayores o moderadas que requieran reemplazo."}</div>
                <p className="mt-0.5 text-xs font-normal text-emerald-900">
                  El esquema actual no presenta conflictos activos de DDI, fenoconversión, alergias, PGx confirmado ni 4-Ejes que requieran sustitución.
                </p>
              </div>
            </div>
          ) : (
            <>
              {/* Headline Banner + View Mode Tabs */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-indigo-200 bg-indigo-50/70 px-3.5 py-2.5">
                <div className="min-w-0 flex-1 space-y-0.5">
                  <div className="text-xs font-extrabold text-indigo-950">{result.headline_es}</div>
                  <div className="flex flex-wrap gap-2 text-[11px] font-semibold text-slate-700">
                    <span>
                      Carga basal: <strong>{result.baseline_alerts.total_risk_score} pts</strong>
                    </span>
                    {result.baseline_alerts.major_ddi > 0 && (
                      <span className="text-rose-800">
                        · {result.baseline_alerts.major_ddi} DDI mayor(es)
                      </span>
                    )}
                    {result.baseline_alerts.moderate_ddi > 0 && (
                      <span className="text-amber-800">
                        · {result.baseline_alerts.moderate_ddi} DDI mod.
                      </span>
                    )}
                    {result.baseline_alerts.phenoconversions > 0 && (
                      <span className="text-indigo-800">
                        · {result.baseline_alerts.phenoconversions} fenoconversión(es)
                      </span>
                    )}
                    {result.baseline_alerts.hospital_4axis_critical +
                      result.baseline_alerts.hospital_4axis_major >
                      0 && (
                      <span className="text-rose-800">
                        ·{" "}
                        {result.baseline_alerts.hospital_4axis_critical +
                          result.baseline_alerts.hospital_4axis_major}{" "}
                        alerta(s) 4-Ejes
                      </span>
                    )}
                  </div>
                </div>

                {result.show_conflict_graph && result.conflict_graph && (
                  <div className="inline-flex rounded-xl bg-white p-1 ring-1 ring-indigo-200">
                    <button
                      type="button"
                      onClick={() => setActiveTab("graph")}
                      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-extrabold transition ${
                        activeTab === "graph"
                          ? "bg-indigo-900 text-white shadow-2xs"
                          : "text-slate-700 hover:bg-indigo-50"
                      }`}
                    >
                      <GitBranch className="h-3.5 w-3.5" />
                      Grafo y Rutas ({result.alert_drug_count} fármacos)
                    </button>
                    <button
                      type="button"
                      onClick={() => setActiveTab("per_drug")}
                      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-extrabold transition ${
                        activeTab === "per_drug"
                          ? "bg-indigo-900 text-white shadow-2xs"
                          : "text-slate-700 hover:bg-indigo-50"
                      }`}
                    >
                      <ArrowRightLeft className="h-3.5 w-3.5" />
                      Detalle por Fármaco ({result.drug_groups.length})
                    </button>
                  </div>
                )}
              </div>

              {/* TAB 1: Interactive Conflict Graph & Optimal Paths (>1 drug generating alerts) */}
              {activeTab === "graph" && result.conflict_graph && (
                <div className="space-y-4">
                  <ConflictGraphSvg
                    nodes={result.conflict_graph.nodes}
                    edges={result.conflict_graph.edges}
                    resolvedEdgeIds={resolvedEdgeSet}
                    selectedDrugInn={selectedDrugInn}
                    onSelectDrug={(inn) => {
                      setSelectedDrugInn(inn);
                      setActiveTab("per_drug");
                    }}
                  />

                  <div className="space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="text-xs font-extrabold uppercase tracking-wide text-indigo-950">
                        Rutas de Resolución Evaluadas en el Grafo (toca una ruta para previsualizar aristas resueltas)
                      </h3>
                      <span className="text-[11px] font-semibold text-slate-500">
                        Haz clic en cualquier nodo del grafo para ver sus alternativas individuales
                      </span>
                    </div>

                    <div className="grid grid-cols-1 gap-3 lg:grid-cols-3">
                      {result.conflict_graph.optimal_paths.map((path) => {
                        const isPicked = selectedPath?.path_id === path.path_id;
                        const isSupportPath = path.path_id === "graph_path:mbe_pgx_support";
                        const strategyBadge =
                          path.strategy_kind === "combined_optimal"
                            ? { lbl: "Máxima limpieza conjunta", cls: "bg-emerald-800 text-white" }
                            : path.strategy_kind === "minimal_hub_change"
                              ? { lbl: "Mínima intervención (Hub)", cls: "bg-indigo-800 text-white" }
                              : isSupportPath
                                ? { lbl: "Soporte MBE / PGx / Guías", cls: "bg-violet-800 text-white" }
                                : { lbl: "Conservadora (sin cambiar INN)", cls: "bg-teal-800 text-white" };

                        return (
                          <div
                            key={path.path_id}
                            onClick={() => setSelectedPathId(path.path_id)}
                            role="button"
                            tabIndex={0}
                            onKeyDown={(e) => {
                              if (e.key === "Enter" || e.key === " ") setSelectedPathId(path.path_id);
                            }}
                            className={`flex cursor-pointer flex-col justify-between gap-3 rounded-xl border-2 p-3.5 text-left transition ${
                              isPicked
                                ? "border-indigo-700 bg-indigo-50/45 shadow-sm"
                                : "border-slate-200 bg-white hover:border-indigo-300"
                            }`}
                          >
                            <div className="space-y-2">
                              <div className="flex flex-wrap items-center justify-between gap-1.5">
                                <span className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ${strategyBadge.cls}`}>
                                  {strategyBadge.lbl}
                                </span>
                                {path.risk_reduction_pct > 0 ? (
                                  <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-extrabold text-emerald-950 ring-1 ring-emerald-300">
                                    −{path.risk_reduction_pct} % riesgo
                                  </span>
                                ) : (
                                  <span className="rounded-full bg-violet-100 px-2 py-0.5 text-[10.5px] font-extrabold text-violet-950 ring-1 ring-violet-300">
                                    Respaldo MBE / PGx
                                  </span>
                                )}
                              </div>
                              <div className="text-xs font-extrabold text-slate-950">{path.title_es}</div>
                              <p className="text-[11px] leading-relaxed text-slate-700">{path.rationale_es}</p>

                              {/* Steps */}
                              <div className="space-y-1.5 pt-1">
                                {path.steps.map((st: GraphResolutionStep) => (
                                  <div
                                    key={st.option_id}
                                    className="space-y-1 rounded-lg bg-white/95 px-2.5 py-2 text-[11px] ring-1 ring-slate-200"
                                  >
                                    <div className="flex items-start justify-between gap-1.5">
                                      <div className="font-extrabold text-indigo-950">
                                        • {st.summary_es}
                                      </div>
                                      {st.replacement_drug_inn_en && st.replacement_drug_es && (
                                        <button
                                          type="button"
                                          onClick={(e) => {
                                            e.stopPropagation();
                                            excludeCandidate(
                                              st.replacement_drug_inn_en!,
                                              st.replacement_drug_es!,
                                            );
                                          }}
                                          title={`Excluir ${st.replacement_drug_es} y recalcular otras opciones MBE / PGx / Guías`}
                                          className="inline-flex shrink-0 items-center gap-0.5 rounded-md border border-amber-300 bg-amber-50 px-1.5 py-0.5 text-[9.5px] font-extrabold text-amber-950 transition hover:bg-amber-100"
                                        >
                                          <Ban className="h-2.5 w-2.5" />
                                          Excluir {st.replacement_drug_es}
                                        </button>
                                      )}
                                    </div>
                                    <div className="text-[10px] text-slate-600">{st.mechanism_basis_es}</div>
                                    {st.pgx_basis_es && (
                                      <div className="flex items-start gap-1 rounded bg-violet-50 px-1.5 py-1 text-[9.5px] font-semibold text-violet-950 ring-1 ring-violet-200/80">
                                        <Dna className="mt-0.5 h-3 w-3 shrink-0 text-violet-700" />
                                        <span>{st.pgx_basis_es}</span>
                                      </div>
                                    )}
                                    {st.support_pillar_tags && st.support_pillar_tags.length > 0 && (
                                      <div className="flex flex-wrap gap-1 pt-0.5">
                                        {st.support_pillar_tags.map((tag) => (
                                          <span
                                            key={tag}
                                            className={`rounded px-1.5 py-0.5 text-[9px] font-extrabold ${
                                              tag.startsWith("PGx")
                                                ? "bg-violet-100 text-violet-950"
                                                : tag === "MBE"
                                                  ? "bg-teal-100 text-teal-950"
                                                  : "bg-slate-100 text-slate-700"
                                            }`}
                                          >
                                            {tag}
                                          </span>
                                        ))}
                                      </div>
                                    )}
                                  </div>
                                ))}
                              </div>

                              <div className="flex flex-wrap items-center gap-1.5 pt-1 text-[10.5px] font-bold">
                                <span className="rounded bg-emerald-50 px-1.5 py-0.5 text-emerald-900 ring-1 ring-emerald-200">
                                  {path.resolved_edge_ids.length} conflicto(s) resuelto(s)
                                </span>
                                {path.remaining_edge_ids.length > 0 && (
                                  <span className="inline-flex items-center gap-0.5 rounded bg-rose-50 px-1.5 py-0.5 text-rose-900 ring-1 ring-rose-300">
                                    <AlertTriangle className="h-3 w-3" /> {path.remaining_edge_ids.length} pendiente(s)
                                  </span>
                                )}
                                {path.anchors_preserved && (
                                  <span className="inline-flex items-center gap-0.5 rounded bg-indigo-50 px-1.5 py-0.5 text-indigo-900 ring-1 ring-indigo-200">
                                    <ShieldCheck className="h-3 w-3" /> Anclas protegidas
                                  </span>
                                )}
                              </div>

                              {/* Explicit Pending / Unresolved Conflicts Warning inside Path Card (v2.30.2) */}
                              {path.remaining_edge_ids.length > 0 && path.residual_notes_es.length > 0 && (
                                <div className="rounded-lg border border-rose-200 bg-rose-50/85 px-2.5 py-1.5 text-[10.5px] text-rose-950">
                                  <div className="flex items-center gap-1 font-extrabold text-rose-900">
                                    <AlertTriangle className="h-3 w-3 shrink-0 text-rose-700" />
                                    Conflicto(s) aún activo(s) con esta ruta:
                                  </div>
                                  <ul className="mt-0.5 space-y-0.5 pl-4 list-disc text-[10px] leading-snug text-rose-900">
                                    {path.residual_notes_es.slice(0, 2).map((rn) => (
                                      <li key={rn}>{rn}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                            </div>

                            <div className="flex flex-wrap gap-1.5 border-t border-slate-200/80 pt-2.5">
                              <button
                                type="button"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  onApplyGraphPath(path, false);
                                }}
                                className="flex-1 rounded-lg bg-indigo-900 px-2.5 py-1.5 text-[11px] font-extrabold text-white transition hover:bg-indigo-800"
                              >
                                Aplicar al Plan Acordado
                              </button>
                              {path.steps.some(
                                (s) => s.action_type === "switch_drug" && s.replacement_drug_es,
                              ) && (
                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    onApplyGraphPath(path, true);
                                  }}
                                  className="inline-flex items-center gap-1 rounded-lg border border-teal-400 bg-teal-50 px-2.5 py-1.5 text-[11px] font-extrabold text-teal-950 transition hover:bg-teal-100"
                                >
                                  <RefreshCw className="h-3 w-3" />
                                  Re-analizar
                                </button>
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}

              {/* TAB 2: Per-Drug Simulated Replacement / Adjustment View */}
              {activeTab === "per_drug" && focusedGroup && (
                <div className="space-y-4">
                  {/* Alert-Generating Drug Selector Pills */}
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[11px] font-extrabold text-slate-700">
                      Fármacos generando alertas:
                    </span>
                    {result.drug_groups.map((grp) => {
                      const active = grp.drug_inn_en === focusedGroup.drug_inn_en;
                      return (
                        <button
                          key={grp.drug_inn_en}
                          type="button"
                          onClick={() => setSelectedDrugInn(grp.drug_inn_en)}
                          className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-extrabold transition ${
                            active
                              ? "bg-indigo-900 text-white shadow-2xs"
                              : "bg-slate-100 text-slate-800 hover:bg-indigo-50"
                          }`}
                        >
                          {grp.is_conflict_hub && (
                            <span className="rounded bg-amber-300 px-1 text-[9px] font-black text-indigo-950">
                              HUB
                            </span>
                          )}
                          {grp.anchor_protection_tier === "protected_anchor" && (
                            <Lock className="h-3 w-3 shrink-0" aria-hidden="true" />
                          )}
                          <span>{grp.drug_inn_es}</span>
                          <span
                            className={`rounded-full px-1.5 text-[10px] ${
                              active ? "bg-white/20 text-white" : "bg-rose-100 text-rose-900"
                            }`}
                          >
                            {grp.conflict_degree}
                          </span>
                        </button>
                      );
                    })}
                  </div>

                  {/* Focused Drug Alert Context Header */}
                  <div className="rounded-xl border border-slate-200 bg-slate-50/90 p-3.5 text-xs space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-extrabold text-slate-950">
                          {focusedGroup.drug_inn_es}
                        </span>
                        <span className="rounded-md bg-white px-2 py-0.5 text-[11px] font-bold text-slate-700 ring-1 ring-slate-200">
                          {focusedGroup.therapeutic_function_es}
                        </span>
                        {focusedGroup.anchor_protection_tier === "protected_anchor" ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-indigo-100 px-2.5 py-0.5 text-[10.5px] font-extrabold text-indigo-950 ring-1 ring-indigo-300">
                            <Lock className="h-3 w-3" /> Fármaco ancla protegido
                          </span>
                        ) : focusedGroup.is_conflict_hub ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-0.5 text-[10.5px] font-extrabold text-rose-950 ring-1 ring-rose-300">
                            <ShieldAlert className="h-3 w-3" /> Nodo hub prioritario para ajuste
                          </span>
                        ) : null}
                      </div>
                      <span className="text-[11px] font-bold text-rose-800">
                        {focusedGroup.conflict_degree} alerta(s) activa(s)
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-600">{focusedGroup.anchor_protection_note_es}</p>
                    <ul className="space-y-1 pt-0.5 text-[11px] font-semibold text-rose-950">
                      {focusedGroup.active_alert_summaries_es.map((al) => (
                        <li key={al} className="flex items-start gap-1.5">
                          <AlertOctagon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-600" />
                          <span>{al}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Simulated Ranked Proposals for Focused Drug */}
                  {focusedGroup.options.length === 0 ? (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-950">
                      Este medicamento es un fármaco ancla sin reemplazo automático equivalente seguro en la simulación; prioriza ajustar el fármaco acompañante desde las pestañas superiores o el Grafo de Conflictos.
                    </div>
                  ) : (
                    <div className="space-y-2.5">
                      {focusedGroup.options.map((opt) => {
                        const st = TIER_STYLES[opt.suitability_tier];
                        const isApplied = appliedOptionIds.includes(opt.option_id);
                        return (
                          <article
                            key={opt.option_id}
                            className={`space-y-2.5 rounded-xl border p-3.5 text-xs ${st.wrap}`}
                          >
                            <div className="flex flex-wrap items-start justify-between gap-2">
                              <div className="space-y-1">
                                <div className="flex flex-wrap items-center gap-1.5">
                                  <span className={`rounded-full px-2.5 py-0.5 text-[10px] font-extrabold ${st.pill}`}>
                                    {opt.suitability_badge_es}
                                  </span>
                                  {opt.risk_reduction_pct > 0 && (
                                    <span className="rounded-full bg-white px-2 py-0.5 text-[10.5px] font-extrabold text-emerald-900 ring-1 ring-emerald-300">
                                      −{opt.risk_reduction_pct} % riesgo global
                                    </span>
                                  )}
                                  {opt.mbe_evidence_grade_es && (
                                    <span className="inline-flex items-center gap-1 rounded-md bg-indigo-900 px-2 py-0.5 text-[10px] font-extrabold text-white">
                                      <Award className="h-2.5 w-2.5 text-amber-300" />
                                      {opt.mbe_evidence_grade_es}
                                    </span>
                                  )}
                                  {opt.support_pillar_tags?.map((tag) => (
                                    <span
                                      key={tag}
                                      className={`rounded-md px-1.5 py-0.5 text-[9.5px] font-extrabold ${
                                        tag.startsWith("PGx")
                                          ? "bg-violet-100 text-violet-950 ring-1 ring-violet-300"
                                          : tag === "MBE"
                                            ? "bg-teal-100 text-teal-950 ring-1 ring-teal-300"
                                            : "bg-slate-100 text-slate-700 ring-1 ring-slate-200"
                                      }`}
                                    >
                                      {tag}
                                    </span>
                                  ))}
                                </div>
                                <h4 className="text-sm font-extrabold text-slate-950">
                                  {opt.title_es}
                                </h4>
                              </div>

                              {/* Before -> After Risk Pill */}
                              <div className="inline-flex items-center gap-1.5 rounded-lg bg-white px-2.5 py-1 text-[11px] font-extrabold ring-1 ring-slate-200">
                                <span className="text-rose-700">
                                  Antes: {opt.alerts_before.total_risk_score}
                                </span>
                                <ArrowRight className="h-3 w-3 text-slate-400" />
                                <span
                                  className={
                                    opt.alerts_after.total_risk_score <
                                    opt.alerts_before.total_risk_score
                                      ? "text-emerald-700"
                                      : "text-rose-700"
                                  }
                                >
                                  Después: {opt.alerts_after.total_risk_score}
                                </span>
                              </div>
                            </div>

                            {/* 4 Transparent Pillars Grid */}
                            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                              <div className="rounded-lg bg-white/90 p-2.5 ring-1 ring-slate-200/80">
                                <div className="flex items-center gap-1 text-[10.5px] font-extrabold text-indigo-950">
                                  <FlaskConical className="h-3.5 w-3.5 text-sky-700" />
                                  Mecanismo de acción y función
                                </div>
                                <p className="mt-0.5 text-[11px] leading-snug text-slate-700">
                                  {opt.mechanism_basis_es}
                                </p>
                              </div>

                              <div className="rounded-lg bg-white/90 p-2.5 ring-1 ring-slate-200/80">
                                <div className="flex items-center gap-1 text-[10.5px] font-extrabold text-indigo-950">
                                  <BookOpenCheck className="h-3.5 w-3.5 text-teal-700" />
                                  MBE / Guía y enfermedad actual
                                </div>
                                <p className="mt-0.5 text-[11px] leading-snug text-slate-700">
                                  {opt.mbe_guideline_basis_es}
                                </p>
                              </div>

                              <div className="rounded-lg bg-white/90 p-2.5 ring-1 ring-slate-200/80">
                                <div className="flex items-center gap-1 text-[10.5px] font-extrabold text-indigo-950">
                                  <Stethoscope className="h-3.5 w-3.5 text-indigo-700" />
                                  Compatibilidad con estado del paciente
                                </div>
                                <p className="mt-0.5 text-[11px] leading-snug text-slate-700">
                                  {opt.patient_state_fit_es}
                                </p>
                              </div>

                              <div className="rounded-lg bg-white/90 p-2.5 ring-1 ring-slate-200/80">
                                <div className="flex items-center gap-1 text-[10.5px] font-extrabold text-indigo-950">
                                  <Sparkles className="h-3.5 w-3.5 text-emerald-700" />
                                  Resultado simulado en interacciones
                                </div>
                                {opt.resolves_alerts_es.length > 0 && (
                                  <div className="mt-0.5 text-[11px] font-semibold text-emerald-900">
                                    ✓ Resuelve: {opt.resolves_alerts_es[0]}
                                    {opt.resolves_alerts_es.length > 1
                                      ? ` (+${opt.resolves_alerts_es.length - 1})`
                                      : ""}
                                  </div>
                                )}
                                {opt.remaining_or_new_alerts_es.length > 0 ? (
                                  <div className="mt-0.5 flex items-start gap-1 text-[11px] font-semibold text-amber-900">
                                    <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0 text-amber-700" />
                                    <span>Persiste / vigilar: {opt.remaining_or_new_alerts_es[0]}</span>
                                  </div>
                                ) : (
                                  <div className="mt-0.5 text-[11px] font-semibold text-emerald-800">
                                    ✓ 0 alertas residuales detectadas sobre esta opción
                                  </div>
                                )}
                              </div>
                            </div>

                            {/* Pharmacogenetic (CPIC / FDA PGx / AEMPS) Backing Box */}
                            {opt.pgx_basis_es && (
                              <div className="flex items-start gap-2 rounded-lg border border-violet-200 bg-violet-50/75 p-2.5 text-[11px] text-violet-950">
                                <Dna className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-700" />
                                <div>
                                  <span className="font-extrabold">Respaldo Farmacogenético (CPIC / FDA PGx / AEMPS): </span>
                                  <span>{opt.pgx_basis_es}</span>
                                </div>
                              </div>
                            )}

                            {/* Action Buttons (including 1-click Exclude & Re-simulate) */}
                            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                              <span className="text-[10.5px] font-medium text-slate-500">
                                Fuentes: {opt.official_sources_es}
                              </span>
                              <div className="flex flex-wrap gap-1.5">
                                {opt.replacement_drug_inn_en && opt.replacement_drug_es && (
                                  <button
                                    type="button"
                                    onClick={() =>
                                      excludeCandidate(
                                        opt.replacement_drug_inn_en!,
                                        opt.replacement_drug_es!,
                                      )
                                    }
                                    title={`Excluir ${opt.replacement_drug_es} del análisis y recalcular alternativas`}
                                    className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[11px] font-extrabold text-amber-950 transition hover:bg-amber-100"
                                  >
                                    <Ban className="h-3.5 w-3.5" />
                                    Excluir {opt.replacement_drug_es}
                                  </button>
                                )}
                                {opt.suitability_tier !== "not_recommended" && (
                                  <>
                                    <button
                                      type="button"
                                      onClick={() => onApplySingleOption(opt, false)}
                                      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[11px] font-extrabold transition ${
                                        isApplied
                                          ? "bg-emerald-700 text-white"
                                          : "bg-indigo-900 text-white hover:bg-indigo-800"
                                      }`}
                                    >
                                      <CheckCircle2 className="h-3.5 w-3.5" />
                                      {isApplied
                                        ? "Aplicado en Plan Acordado"
                                        : "Aplicar al Plan Acordado y Posología"}
                                    </button>
                                    {opt.action_type === "switch_drug" && opt.replacement_drug_es && (
                                      <button
                                        type="button"
                                        onClick={() => onApplySingleOption(opt, true)}
                                        className="inline-flex items-center gap-1.5 rounded-lg border border-teal-400 bg-teal-50 px-3 py-1.5 text-[11px] font-extrabold text-teal-950 transition hover:bg-teal-100"
                                      >
                                        <RefreshCw className="h-3.5 w-3.5" />
                                        Sustituir y re-analizar esquema
                                      </button>
                                    )}
                                  </>
                                )}
                              </div>
                            </div>
                          </article>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>

        {/* Footer No-SaMD Notice */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 bg-slate-50 px-5 py-2.5 text-[11px] text-slate-600">
          <span>
            {result?.no_samd_notice_es ||
              "Referencia simulada No-SaMD (0 % PHI). La decisión terapéutica corresponde siempre al médico tratante."}
          </span>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1 text-xs font-bold text-slate-800 hover:bg-slate-100"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>
  );
}
