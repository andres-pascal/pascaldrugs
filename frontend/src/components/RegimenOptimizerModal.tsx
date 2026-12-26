"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  Ban,
  BookOpen,
  BookOpenCheck,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Compass,
  Dna,
  FlaskConical,
  GitBranch,
  Layers,
  Loader2,
  Lock,
  Pin,
  RefreshCw,
  RotateCcw,
  Sparkles,
  Stethoscope,
  Wrench,
  X,
} from "lucide-react";
import { optimizeRegimen, verifyOptimizerBundle } from "@/lib/api";
import {
  AdrTolerabilityClustersCard,
  BapEvidencePyramidCard,
  BapOptionBadges,
  ClinicalLensSelectorBar,
  DecisionGeometryBadge,
  GraphOptimizerTutorialModal,
  RiskProfileDeltaStrip,
  TransitionPkProtocolBadge,
  ViableUniverseDrawer,
} from "@/components/GraphEvidencePyramidGuide";
import { GraphResolutionSummaryCard } from "@/components/GraphResolutionSummaryCard";
import { MbeEscalationDrawer } from "@/components/MbeEscalationDrawer";
import { DeadEndRescueThreeCornerCard } from "@/components/DeadEndRescueThreeCornerCard";
import {
  hasSeenGraphTutorial,
  markGraphTutorialSeen,
} from "@/lib/graphTutorial";
import {
  buildLensDraftSelections,
  buildRecrownedDraftSelections,
  filterAndRecrownProblemOptions,
  getDrugGroupFullUniverse,
  isOptionCrossedOutByStock,
} from "@/lib/viableUniverse";
import {
  clearLocalFormularyOverlay,
  exportLocalFormularyJson,
  getFormularyStockFreshness,
  hasActiveLocalFormulary,
  hydrateLocalFormularyOverlay,
  markDrugUnavailableLocally,
  parseAndImportLocalFormularyJson,
  readLocalFormularyOverlay,
  removeDrugFromLocalOverlay,
  setLocalFormularyStockMode,
  type LocalFormularyOverlayState,
} from "@/lib/localFormularyOverlay";
import type {
  AlertDrugOptimizationGroup,
  AnalyzeResponse,
  ClinicalConditionCode,
  ClinicalLensId,
  ConfidenceTierLevel,
  ConflictGraphNode,
  ConflictProblemItem,
  DeclaredConditionContext,
  ExternalConditionAlternativeLineInput,
  FullResolutionBundle,
  GraphOptimizationPath,
  OrganConvergenceBand,
  OrganDrugRoleKind,
  OrganLoadProfile,
  ProblemCoverageEntry,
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
  onApplyBundle?: (
    bundle: FullResolutionBundle,
    reanalyze?: boolean,
    resumeDaysOverrides?: Record<string, number | null>,
  ) => void;
  /** Optional pre-hydrated optimizer payload (enables deterministic SSR/unit UI parity tests without network fetch). */
  initialResult?: RegimenOptimizeResponse | null;
  /** Optional initial verification error state for UI safety gate verification. */
  initialVerifyError?: string | null;
  /** Optional v2.3 alternative therapeutic lines transmitted statelessly by Pascal Clínico (0% PHI). */
  externalConditionLines?: ExternalConditionAlternativeLineInput[];
  /** Optional stateless disease ID & label from Pascal Clínico for bidirectional return payload (0% PHI). */
  pascalDxDiseaseId?: string | null;
  pascalDxDiseaseNameEs?: string | null;
}

function buildDefaultSelectionMapFromResult(res: RegimenOptimizeResponse): Record<string, string> {
  const map: Record<string, string> = {};
  for (const p of res.conflict_problems || []) {
    const defOpt = p.options.find((o) => o.is_default_selected);
    if (defOpt) {
      map[p.problem_id] = defOpt.option_id;
    }
  }
  return map;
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

const CONDITION_QUICK_CHIPS: Array<{ code: ClinicalConditionCode; label: string }> = [
  { code: "mechanical_heart_valve", label: "Válvula mecánica / SAF (sin ACOD)" },
  { code: "af_recent_pci", label: "FA + Stent / ICP reciente" },
  { code: "cirrhosis_ascites", label: "Cirrosis / Ascitis / PBE" },
  { code: "portal_htn_variceal_prophylaxis", label: "HTA portal / Várices (BBNS)" },
  { code: "hfref_four_pillars", label: "IC-FEr (4 pilares)" },
  { code: "esophagitis_la_cd_barrett_ugib", label: "Esofagitis C/D · Barrett · HDA" },
  { code: "septic_shock_esbl", label: "Shock séptico / BLEE (MERINO)" },
  { code: "hiv_art_chronic", label: "VIH (TAR)" },
  { code: "hbv_chronic_coinfection", label: "VHB / HBsAg+ (conservar TDF/TAF)" },
  { code: "covid19_high_risk_outpatient", label: "COVID-19 alto riesgo" },
  { code: "solid_organ_transplant_cni", label: "Trasplante (CNI / mTOR)" },
  { code: "oncology_fluoropyrimidine", label: "Oncología (5-FU / Capecitabina)" },
];

const DOMAIN_HEX: Record<string, string> = {
  rose: "#e11d48",
  teal: "#0d9488",
  amber: "#d97706",
  sky: "#0284c7",
  orange: "#ea580c",
  indigo: "#4f46e5",
  emerald: "#059669",
  violet: "#7c3aed",
  cyan: "#0891b2",
  pink: "#db2777",
  slate: "#475569",
  blue: "#2563eb",
};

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

const BAND_COLORS: Record<OrganConvergenceBand, { fill: string; stroke: string; text: string; pill: string }> = {
  habitual: { fill: "#ecfdf5", stroke: "#10b981", text: "#065f46", pill: "bg-emerald-100 text-emerald-900" },
  vigilar: { fill: "#fffbeb", stroke: "#d97706", text: "#92400e", pill: "bg-amber-100 text-amber-950" },
  atencion: { fill: "#fff1f2", stroke: "#e11d48", text: "#9f1239", pill: "bg-rose-100 text-rose-950" },
};

const ROLE_STROKE: Record<OrganDrugRoleKind, string> = {
  protective_routine_check: "#10b981",
  clearance_pathway: "#0284c7",
  additive_caution: "#e11d48",
};

const CONFIDENCE_LEVEL_BADGE: Record<
  ConfidenceTierLevel,
  { label: string; cls: string; hint: string }
> = {
  level_1_guideline_mbe: {
    label: "Nivel 1 · Guía MBE",
    cls: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-400",
    hint: "Respaldado por línea terapéutica directa de guía clínica MBE (Capa E1).",
  },
  level_2_family_local: {
    label: "Nivel 2 · Familia + Disponibilidad Local",
    cls: "bg-sky-100 text-sky-950 ring-1 ring-sky-400",
    hint: "Aproximación por familia funcional validada (τ ≥ 0,60) y acceso local — no equivale a guía clínica (Capa E2).",
  },
  level_3_irreducible_mus: {
    label: "Nivel 3 · Callejón Irreducible (MUS)",
    cls: "bg-rose-100 text-rose-950 ring-1 ring-rose-400",
    hint: "Núcleo mínimo inviable certificado (QuickXplain MUS): requiere protocolo de monitoreo y conciliación especializada.",
  },
};

function buildOptimizeRequest(
  data: AnalyzeResponse,
  diseaseCodes: string[],
  excludedCandidateInns: string[],
  selectedProblemOptions?: Record<string, string>,
  declaredConditions?: DeclaredConditionContext[],
  localFormulary?: LocalFormularyOverlayState,
  externalConditionLines?: ExternalConditionAlternativeLineInput[],
  decisionLens: ClinicalLensId = "bap_mbe_balanced",
  clinicianAnchorInns: string[] = [],
): RegimenOptimizeRequest {
  const medEntries = (data.drugs || [])
    .filter((ds) => ds.drug.resolved && !ds.drug.is_paused_by_md)
    .map((ds) => ({
      name:
        !ds.drug.source_combo_brand && ds.drug.dual_regulatory_status && ds.drug.input_query
          ? ds.drug.input_query
          : ds.drug.inn_en,
      status: (ds.drug.is_chronic ? "chronic" : "new_rx") as "chronic" | "new_rx",
      treatment_stage: ds.drug.treatment_stage,
      prescription_source: ds.drug.prescription_source,
      purpose_code: ds.drug.purpose_code,
      condition_id: ds.drug.condition_id || null,
      dose_text: ds.drug.raw_dose_text,
      confirmed_formulation: ds.drug.confirmed_formulation || null,
    }));
  const effConditions =
    declaredConditions !== undefined
      ? declaredConditions
      : data.declared_conditions_echo || [];
  const cimaShortageInns = (data.drugs || [])
    .filter((ds) => Boolean(ds.pharmacovigilance?.cima_supply_shortage) && ds.drug.resolved)
    .map((ds) => ds.drug.inn_en);
  // v2.46.0: preserve FDC combo brand provenance (0% PHI, e.g. Dolex Gripa / Tapsin) so backend can emit atomic FDC component-stripping guidance
  const drugComboOrigins: Record<string, string> = {};
  for (const ds of data.drugs || []) {
    if (ds.drug.resolved && !ds.drug.is_paused_by_md && ds.drug.source_combo_brand) {
      drugComboOrigins[ds.drug.inn_en.toLowerCase()] = ds.drug.source_combo_brand;
    }
  }
  const hasOverlay = hasActiveLocalFormulary(localFormulary);
  return {
    medications: medEntries.map((m) => m.name),
    medication_entries: medEntries,
    profile: data.profile_echo,
    declared_conditions: effConditions,
    ...(Object.keys(drugComboOrigins).length > 0 ? { drug_combo_origins: drugComboOrigins } : {}),
    lang: data.lang || "es",
    use_live_apis: false,
    active_disease_codes: diseaseCodes,
    excluded_candidate_inns: excludedCandidateInns,
    ...(hasOverlay && localFormulary
      ? {
          local_formulary_overlay: {
            unavailable_inns: localFormulary.unavailableInns,
            preferred_inns: localFormulary.preferredInns,
            stocked_inns: localFormulary.stockedInns,
            stock_mode: localFormulary.stockMode,
            ...(localFormulary.institutionLabelEs
              ? { institution_label_es: localFormulary.institutionLabelEs }
              : {}),
            ...(localFormulary.formularyVersion
              ? { formulary_version: localFormulary.formularyVersion }
              : {}),
            ...(localFormulary.stockSnapshotIso
              ? { stock_snapshot_iso: localFormulary.stockSnapshotIso }
              : {}),
          },
        }
      : {}),
    ...(cimaShortageInns.length > 0 ? { cima_shortage_inns: cimaShortageInns } : {}),
    ...(externalConditionLines && externalConditionLines.length > 0
      ? { external_condition_lines: externalConditionLines }
      : {}),
    ...(selectedProblemOptions ? { selected_problem_options: selectedProblemOptions } : {}),
    decision_lens: decisionLens,
    ...(clinicianAnchorInns.length > 0 ? { clinician_anchor_inns: clinicianAnchorInns } : {}),
  };
}

function ConflictGraphSvg({
  nodes,
  edges,
  resolvedEdgeIds,
  monitoredEdgeIds,
  selectedDrugInn,
  activeDomainFilter,
  focusedProblemId,
  onSelectDrug,
  onSelectProblem,
}: {
  nodes: ConflictGraphNode[];
  edges: NonNullable<RegimenOptimizeResponse["conflict_graph"]>["edges"];
  resolvedEdgeIds: Set<string>;
  monitoredEdgeIds: Set<string>;
  selectedDrugInn: string | null;
  activeDomainFilter: string | null;
  focusedProblemId: string | null;
  onSelectDrug: (innEn: string) => void;
  onSelectProblem: (problemId: string) => void;
}) {
  const [densityMode, setDensityMode] = useState<"critical_hubs" | "full">("critical_hubs");
  const [hoveredEdgeId, setHoveredEdgeId] = useState<string | null>(null);

  const allDrugNodes = useMemo(
    () =>
      [...nodes.filter((n) => n.node_kind === "drug")].sort((a, b) =>
        (a.domain_id || "zzz").localeCompare(b.domain_id || "zzz") ||
        b.conflict_score - a.conflict_score ||
        a.label_es.localeCompare(b.label_es),
      ),
    [nodes],
  );
  const allAuxNodes = useMemo(() => nodes.filter((n) => n.node_kind !== "drug"), [nodes]);

  const isHighDensity = allDrugNodes.length > 12 || edges.length > 25;
  const effectiveMode: "critical_hubs" | "full" = isHighDensity ? densityMode : "full";

  // In high-density regimens (>=13 drugs or >25 edges), default to a clean Critical Subgraph (Top-12 hubs + <=20 key edges)
  const { drugNodes, auxNodes, visibleEdges } = useMemo(() => {
    if (effectiveMode === "full") {
      return { drugNodes: allDrugNodes, auxNodes: allAuxNodes, visibleEdges: edges };
    }
    const sevWeight = (s: string) => (s === "critical" ? 0 : s === "major" ? 1 : 2);
    const focusedNodeIds = new Set<string>();
    if (focusedProblemId) {
      for (const e of edges) {
        if (e.problem_id === focusedProblemId || e.edge_id === focusedProblemId) {
          focusedNodeIds.add(e.source_id);
          focusedNodeIds.add(e.target_id);
        }
      }
    }
    const rankedDrugs = [...allDrugNodes].sort(
      (a, b) =>
        (a.inn_en && a.inn_en === selectedDrugInn ? 0 : 1) -
          (b.inn_en && b.inn_en === selectedDrugInn ? 0 : 1) ||
        (focusedNodeIds.has(a.node_id) ? 0 : 1) - (focusedNodeIds.has(b.node_id) ? 0 : 1) ||
        (activeDomainFilter ? (a.domain_id === activeDomainFilter ? 0 : 1) - (b.domain_id === activeDomainFilter ? 0 : 1) : 0) ||
        (a.is_conflict_hub ? 0 : 1) - (b.is_conflict_hub ? 0 : 1) ||
        sevWeight(a.severity) - sevWeight(b.severity) ||
        b.conflict_score - a.conflict_score ||
        b.conflict_degree - a.conflict_degree ||
        a.label_es.localeCompare(b.label_es),
    );
    const topDrugs = rankedDrugs.slice(0, 12).sort(
      (a, b) =>
        (a.domain_id || "zzz").localeCompare(b.domain_id || "zzz") ||
        b.conflict_score - a.conflict_score ||
        a.label_es.localeCompare(b.label_es),
    );
    const topDrugIdSet = new Set(topDrugs.map((n) => n.node_id));
    const auxIdSet = new Set(allAuxNodes.map((n) => n.node_id));
    const candidateEdges = edges.filter(
      (e) =>
        (topDrugIdSet.has(e.source_id) && (topDrugIdSet.has(e.target_id) || auxIdSet.has(e.target_id))) ||
        (topDrugIdSet.has(e.target_id) && (topDrugIdSet.has(e.source_id) || auxIdSet.has(e.source_id))),
    );
    const rankedEdges = [...candidateEdges].sort(
      (a, b) =>
        ((focusedProblemId && (a.problem_id === focusedProblemId || a.edge_id === focusedProblemId)) ? 0 : 1) -
          ((focusedProblemId && (b.problem_id === focusedProblemId || b.edge_id === focusedProblemId)) ? 0 : 1) ||
        sevWeight(a.severity) - sevWeight(b.severity) ||
        (resolvedEdgeIds.has(a.edge_id) ? 1 : 0) - (resolvedEdgeIds.has(b.edge_id) ? 1 : 0) ||
        a.edge_id.localeCompare(b.edge_id),
    );
    const cappedEdges = rankedEdges.slice(0, 20);
    const usedAuxIds = new Set<string>();
    for (const e of cappedEdges) {
      if (auxIdSet.has(e.source_id)) usedAuxIds.add(e.source_id);
      if (auxIdSet.has(e.target_id)) usedAuxIds.add(e.target_id);
    }
    const filteredAux = allAuxNodes.filter((n) => usedAuxIds.has(n.node_id)).slice(0, 6);
    const finalNodeSet = new Set([...topDrugIdSet, ...filteredAux.map((n) => n.node_id)]);
    const finalEdges = cappedEdges.filter((e) => finalNodeSet.has(e.source_id) && finalNodeSet.has(e.target_id));
    return { drugNodes: topDrugs, auxNodes: filteredAux, visibleEdges: finalEdges };
  }, [allDrugNodes, allAuxNodes, edges, effectiveMode, focusedProblemId, selectedDrugInn, activeDomainFilter, resolvedEdgeIds]);

  const isCompactMultiRing = effectiveMode === "full" && drugNodes.length > 12;
  const vbW = isCompactMultiRing ? 960 : 860;
  const vbH = isCompactMultiRing ? 620 : 430;
  const nodeW = isCompactMultiRing ? 104 : 128;
  const nodeH = isCompactMultiRing ? 34 : 44;

  const layout = useMemo(() => {
    const map: Record<string, { x: number; y: number }> = {};
    const nDrugs = drugNodes.length;
    const hasAux = auxNodes.length > 0;

    if (isCompactMultiRing) {
      // Concentric 2-ring scalable layout for 13-40 drug full network view (zero box overlap!)
      const cx = hasAux ? 375 : 480;
      const cy = vbH / 2;
      const byPriority = [...drugNodes].sort(
        (a, b) =>
          (a.is_conflict_hub ? 0 : 1) - (b.is_conflict_hub ? 0 : 1) ||
          b.conflict_score - a.conflict_score ||
          a.label_es.localeCompare(b.label_es),
      );
      const innerCount = Math.min(9, Math.max(5, Math.floor(nDrugs * 0.32)));
      const innerIds = new Set(byPriority.slice(0, innerCount).map((n) => n.node_id));
      const innerNodes = drugNodes.filter((n) => innerIds.has(n.node_id));
      const outerNodes = drugNodes.filter((n) => !innerIds.has(n.node_id));

      const rxIn = hasAux ? 148 : 175;
      const ryIn = 122;
      innerNodes.forEach((n, idx) => {
        const angle = -Math.PI / 2 + (2 * Math.PI * idx) / Math.max(1, innerNodes.length);
        map[n.node_id] = {
          x: Math.round(cx + rxIn * Math.cos(angle)),
          y: Math.round(cy + ryIn * Math.sin(angle)),
        };
      });

      const rxOut = hasAux ? 305 : 395;
      const ryOut = 262;
      outerNodes.forEach((n, idx) => {
        const angle = -Math.PI / 2 + (2 * Math.PI * idx) / Math.max(1, outerNodes.length);
        map[n.node_id] = {
          x: Math.round(cx + rxOut * Math.cos(angle)),
          y: Math.round(cy + ryOut * Math.sin(angle)),
        };
      });

      const nAux = auxNodes.length;
      auxNodes.forEach((n, idx) => {
        const span = Math.min(480, Math.max(110, (nAux - 1) * 76));
        const startY = cy - span / 2;
        map[n.node_id] = {
          x: 842,
          y: nAux === 1 ? cy : Math.round(startY + (span * idx) / Math.max(1, nAux - 1)),
        };
      });
      return { map, cx, cy, rx: rxOut, ry: ryOut, hasAux };
    }

    const cx = hasAux ? 272 : 430;
    const cy = 215;
    const rx = hasAux ? Math.min(188, 126 + nDrugs * 11) : Math.min(265, 145 + nDrugs * 15);
    const ry = Math.min(152, 96 + nDrugs * 9);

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

    const nAux = auxNodes.length;
    auxNodes.forEach((n, idx) => {
      const span = Math.min(310, Math.max(96, (nAux - 1) * 88));
      const startY = cy - span / 2;
      map[n.node_id] = {
        x: 740,
        y: nAux === 1 ? cy : Math.round(startY + (span * idx) / Math.max(1, nAux - 1)),
      };
    });
    return { map, cx, cy, rx, ry, hasAux };
  }, [drugNodes, auxNodes, isCompactMultiRing, vbH]);

  const edgeGeometry = useMemo(() => {
    const { map, cx, cy, rx } = layout;
    const VB_W = vbW;
    const VB_H = vbH;
    const PILL_H = 20;
    const sparsePillMode = visibleEdges.length > 24;

    type Box = { x1: number; y1: number; x2: number; y2: number; nodeId?: string };
    const nodeObstacles: Box[] = [];
    for (const n of drugNodes) {
      const p = map[n.node_id];
      if (!p) continue;
      const hw = (n.is_conflict_hub ? nodeW / 2 + 6 : nodeW / 2 + 2);
      const hh = (n.is_conflict_hub ? nodeH / 2 + 5 : nodeH / 2 + 2);
      nodeObstacles.push({ x1: p.x - hw, y1: p.y - hh, x2: p.x + hw, y2: p.y + hh, nodeId: n.node_id });
    }
    for (const n of auxNodes) {
      const p = map[n.node_id];
      if (!p) continue;
      const auxHw = isCompactMultiRing ? 94 : 104;
      nodeObstacles.push({ x1: p.x - auxHw, y1: p.y - 22, x2: p.x + auxHw, y2: p.y + 22, nodeId: n.node_id });
    }

    const overlapArea = (a: Box, b: Box, pad: number): number => {
      const ox = Math.min(a.x2 + pad, b.x2) - Math.max(a.x1 - pad, b.x1);
      const oy = Math.min(a.y2 + pad, b.y2) - Math.max(a.y1 - pad, b.y1);
      return ox > 0 && oy > 0 ? ox * oy : 0;
    };

    const pointInBox = (px: number, py: number, b: Box, pad: number): boolean =>
      px >= b.x1 - pad && px <= b.x2 + pad && py >= b.y1 - pad && py <= b.y2 + pad;

    const quadPt = (
      p1: { x: number; y: number },
      q: { x: number; y: number },
      p2: { x: number; y: number },
      t: number,
    ) => {
      const mt = 1 - t;
      return {
        x: mt * mt * p1.x + 2 * mt * t * q.x + t * t * p2.x,
        y: mt * mt * p1.y + 2 * mt * t * q.y + t * t * p2.y,
      };
    };

    const quadNormal = (
      p1: { x: number; y: number },
      q: { x: number; y: number },
      p2: { x: number; y: number },
      t: number,
    ) => {
      const tx = 2 * (1 - t) * (q.x - p1.x) + 2 * t * (p2.x - q.x);
      const ty = 2 * (1 - t) * (q.y - p1.y) + 2 * t * (p2.y - q.y);
      const mag = Math.hypot(tx, ty) || 1;
      return { nx: -ty / mag, ny: tx / mag };
    };

    // Group parallel edges between identical endpoint pairs
    const pairGroups: Record<string, string[]> = {};
    for (const e of visibleEdges) {
      const pk = [e.source_id, e.target_id].sort().join("|");
      (pairGroups[pk] ||= []).push(e.edge_id);
    }

    // Step 1: Obstacle-aware curve routing for every visible edge
    const rawCurves = visibleEdges
      .map((edge, idx) => {
        const p1 = map[edge.source_id];
        const p2 = map[edge.target_id];
        if (!p1 || !p2) return null;
        const isResolved = resolvedEdgeIds.has(edge.edge_id);
        const isMonitored = !isResolved && monitoredEdgeIds.has(edge.edge_id);
        const isFocused = Boolean(
          focusedProblemId && (edge.problem_id === focusedProblemId || edge.edge_id === focusedProblemId),
        );
        const mx = (p1.x + p2.x) / 2;
        const my = (p1.y + p2.y) / 2;
        const dx = p2.x - p1.x;
        const dy = p2.y - p1.y;
        const len = Math.hypot(dx, dy) || 1;
        let nx = -dy / len;
        let ny = dx / len;
        const isDrugToDrug = edge.source_id.startsWith("drug:") && edge.target_id.startsWith("drug:");
        const isDrugToAux = !isDrugToDrug;
        const pk = [edge.source_id, edge.target_id].sort().join("|");
        const groupList = pairGroups[pk] || [edge.edge_id];
        const multiIdx = groupList.indexOf(edge.edge_id);

        let qx = mx;
        let qy = my;
        if (groupList.length > 1) {
          const offsets = [0, 36, -36, 70, -70];
          const off = offsets[multiIdx % offsets.length] ?? 0;
          qx = mx + nx * off;
          qy = my + ny * off;
        } else if (sparsePillMode) {
          // Fast deterministic arc routing for full dense graphs (avoids O(E*N) inner obstacle scan!)
          const bend = (idx % 2 === 0 ? 1 : -1) * (isDrugToAux ? 28 : 22);
          qx = mx + nx * bend;
          qy = my + ny * bend;
        } else {
          // Bias normal outward so ring-crossing curves arc cleanly around intermediate nodes
          if (isDrugToAux) {
            if ((p1.y <= cy && ny > 0) || (p1.y > cy && ny < 0)) {
              nx = -nx;
              ny = -ny;
            }
          } else if (len < 190) {
            const outDot = (mx - cx) * nx + (my - cy) * ny;
            if (outDot < 0) {
              nx = -nx;
              ny = -ny;
            }
          } else if (idx % 2 === 1) {
            nx = -nx;
            ny = -ny;
          }

          const bendCandidates = isDrugToAux && p1.x < cx + rx * 0.45
            ? [0, 40, -40, 76, -76, 112, -112]
            : isDrugToDrug && len < 190
              ? [44, 24, -24, 68, -48]
              : [26, -26, 56, -56, 0, 88, -88];
          const nonEndpointObs = nodeObstacles.filter(
            (b) => b.nodeId !== edge.source_id && b.nodeId !== edge.target_id,
          );
          let bestScore = Infinity;
          for (const bend of bendCandidates) {
            const candQ = { x: mx + nx * bend, y: my + ny * bend };
            let hits = 0;
            let oob = 0;
            for (const t of [0.22, 0.36, 0.5, 0.64, 0.78]) {
              const pt = quadPt(p1, candQ, p2, t);
              if (pt.x < 14 || pt.x > VB_W - 14 || pt.y < 14 || pt.y > VB_H - 14) oob += 1;
              for (const obs of nonEndpointObs) {
                if (pointInBox(pt.x, pt.y, obs, 4)) hits += 1;
              }
            }
            const sc = hits * 1000 + oob * 500 + 0.25 * Math.abs(bend);
            if (sc < bestScore) {
              bestScore = sc;
              qx = candQ.x;
              qy = candQ.y;
            }
          }
        }

        const stroke = isResolved
          ? "#059669"
          : isMonitored
            ? "#0d9488"
            : edge.severity === "critical"
              ? "#e11d48"
              : edge.severity === "major"
                ? "#d97706"
                : "#0284c7";
        const shortMech =
          edge.mechanism_es.length > 22
            ? `${edge.mechanism_es.slice(0, 20)}…`
            : edge.mechanism_es;
        const pillText = isResolved ? "✓ Resuelto" : isMonitored ? "◎ Vigilado" : shortMech || "Conflicto";
        const pillW = Math.max(82, Math.min(134, pillText.length * 5.6 + 18));
        return {
          edge,
          p1,
          p2,
          qx,
          qy,
          len,
          isDrugToAux,
          isResolved,
          isMonitored,
          isFocused,
          stroke,
          pillText,
          pillW,
        };
      })
      .filter((item): item is NonNullable<typeof item> => item !== null);

    // Step 2: Deterministic priority-sorted AABB pill placement (caps pills in >24-edge dense mode to avoid 2M AABB stalls!)
    const sevRank = (s: string) => (s === "critical" ? 0 : s === "major" ? 1 : 2);
    const ordered = [...rawCurves].sort(
      (a, b) =>
        (a.isFocused ? 0 : 1) - (b.isFocused ? 0 : 1) ||
        sevRank(a.edge.severity) - sevRank(b.edge.severity) ||
        (a.isResolved ? 1 : 0) - (b.isResolved ? 1 : 0) ||
        a.len - b.len ||
        a.edge.edge_id.localeCompare(b.edge.edge_id),
    );

    const pillEligibleIds = new Set<string>(
      (sparsePillMode ? ordered.slice(0, 12) : ordered).map((it) => it.edge.edge_id),
    );

    const placedPillBoxes: Box[] = [];
    const placedById: Record<string, { lx: number; ly: number; ax: number; ay: number; showPill: boolean }> = {};

    for (const item of ordered) {
      const q = { x: item.qx, y: item.qy };
      const ideal = quadPt(item.p1, q, item.p2, item.isDrugToAux ? 0.66 : 0.5);
      if (!pillEligibleIds.has(item.edge.edge_id)) {
        placedById[item.edge.edge_id] = {
          lx: Math.round(ideal.x),
          ly: Math.round(ideal.y),
          ax: Math.round(ideal.x),
          ay: Math.round(ideal.y),
          showPill: false,
        };
        continue;
      }

      const tSamples = item.isDrugToAux
        ? [0.66, 0.72, 0.6, 0.52, 0.78, 0.42, 0.34, 0.84, 0.26]
        : [0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74, 0.2, 0.8];
      const perpOffsets = [0, 16, -16, 30, -30];

      const evalCand = (rawX: number, rawY: number, perpMag: number) => {
        const halfW = item.pillW / 2;
        const halfH = PILL_H / 2;
        const cxClamped = Math.max(halfW + 6, Math.min(VB_W - halfW - 6, rawX));
        const cyClamped = Math.max(halfH + 6, Math.min(VB_H - halfH - 6, rawY));
        const clampDisp = Math.hypot(cxClamped - rawX, cyClamped - rawY);
        const box: Box = {
          x1: cxClamped - halfW,
          y1: cyClamped - halfH,
          x2: cxClamped + halfW,
          y2: cyClamped + halfH,
        };
        let nodeOv = 0;
        for (const obs of nodeObstacles) nodeOv += overlapArea(box, obs, 6);
        let pillOv = 0;
        for (const pb of placedPillBoxes) pillOv += overlapArea(box, pb, 4);
        const cost =
          10_000 * nodeOv +
          4_000 * pillOv +
          50 * clampDisp +
          0.18 * Math.hypot(cxClamped - ideal.x, cyClamped - ideal.y) +
          0.35 * perpMag;
        return { cx: cxClamped, cy: cyClamped, box, nodeOv, pillOv, cost };
      };

      let best = {
        lx: Math.round(ideal.x),
        ly: Math.round(ideal.y),
        ax: Math.round(ideal.x),
        ay: Math.round(ideal.y),
        box: {
          x1: ideal.x - item.pillW / 2,
          y1: ideal.y - PILL_H / 2,
          x2: ideal.x + item.pillW / 2,
          y2: ideal.y + PILL_H / 2,
        } as Box,
        nodeOv: Infinity,
        pillOv: Infinity,
        cost: Infinity,
      };

      // Stage A: Curve-tracking candidates
      outer: for (let ti = 0; ti < tSamples.length; ti++) {
        const t = tSamples[ti];
        const anchor = quadPt(item.p1, q, item.p2, t);
        const { nx, ny } = quadNormal(item.p1, q, item.p2, t);
        for (const perp of perpOffsets) {
          const ev = evalCand(anchor.x + nx * perp, anchor.y + ny * perp, Math.abs(perp));
          if (ev.cost < best.cost) {
            best = {
              lx: Math.round(ev.cx),
              ly: Math.round(ev.cy),
              ax: Math.round(anchor.x),
              ay: Math.round(anchor.y),
              box: ev.box,
              nodeOv: ev.nodeOv,
              pillOv: ev.pillOv,
              cost: ev.cost,
            };
          }
          if (ti === 0 && perp === 0 && ev.nodeOv === 0 && ev.pillOv === 0) {
            break outer;
          }
        }
      }

      // Stage B: Concentric spiral fallback only in non-dense mode when Stage A still overlapped
      if (!sparsePillMode && (best.nodeOv > 0 || best.pillOv > 0)) {
        const anchorX = best.ax;
        const anchorY = best.ay;
        for (const r of [26, 44, 62, 82, 102]) {
          for (let deg = 0; deg < 360; deg += 30) {
            const rad = (deg * Math.PI) / 180;
            const ev = evalCand(anchorX + r * Math.cos(rad), anchorY + r * Math.sin(rad), r);
            if (ev.cost < best.cost) {
              best = {
                lx: Math.round(ev.cx),
                ly: Math.round(ev.cy),
                ax: anchorX,
                ay: anchorY,
                box: ev.box,
                nodeOv: ev.nodeOv,
                pillOv: ev.pillOv,
                cost: ev.cost,
              };
            }
          }
        }
      }

      placedPillBoxes.push(best.box);
      placedById[item.edge.edge_id] = { lx: best.lx, ly: best.ly, ax: best.ax, ay: best.ay, showPill: true };
    }

    return rawCurves.map((item) => {
      const pos = placedById[item.edge.edge_id];
      const dist = Math.hypot(pos.lx - pos.ax, pos.ly - pos.ay);
      return {
        ...item,
        lx: pos.lx,
        ly: pos.ly,
        ax: pos.ax,
        ay: pos.ay,
        showPill: pos.showPill,
        needsLeader: pos.showPill && dist > 14,
      };
    });
  }, [visibleEdges, layout, drugNodes, auxNodes, resolvedEdgeIds, monitoredEdgeIds, focusedProblemId, vbW, vbH, nodeW, nodeH, isCompactMultiRing]);

  const positions = layout.map;

  return (
    <div className="overflow-x-auto rounded-2xl border border-indigo-200 bg-gradient-to-br from-slate-50 via-white to-indigo-50/40 p-2">
      {/* High-density >=13-drug adaptive switcher: Subgrafo Crítico Top-12 vs Red Completa 2-anillos */}
      {isHighDensity && (
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-indigo-200/80 bg-white/90 px-3 py-1.5 text-[11px]">
          <div className="font-semibold text-indigo-950">
            {effectiveMode === "critical_hubs" ? (
              <>
                <strong>Vista Subgrafo Crítico:</strong> mostrando los{" "}
                <strong>{drugNodes.length} hubs prioritarios</strong> y{" "}
                <strong>{visibleEdges.length} de {edges.length} aristas</strong> de mayor impacto (0 % solapamiento).
              </>
            ) : (
              <>
                <strong>Red completa ({drugNodes.length} fármacos · {visibleEdges.length} aristas):</strong>{" "}
                doble anillo concéntrico — pasa el cursor o toca cualquier arista para inspeccionar su conflicto.
              </>
            )}
          </div>
          <div className="inline-flex rounded-lg bg-slate-100 p-0.5 ring-1 ring-slate-200">
            <button
              type="button"
              onClick={() => setDensityMode("critical_hubs")}
              className={`rounded-md px-2.5 py-1 text-[10.5px] font-extrabold transition ${
                effectiveMode === "critical_hubs"
                  ? "bg-indigo-900 text-white"
                  : "text-slate-700 hover:bg-white"
              }`}
            >
              Subgrafo Crítico (Top 12)
            </button>
            <button
              type="button"
              onClick={() => setDensityMode("full")}
              className={`rounded-md px-2.5 py-1 text-[10.5px] font-extrabold transition ${
                effectiveMode === "full"
                  ? "bg-indigo-900 text-white"
                  : "text-slate-700 hover:bg-white"
              }`}
            >
              Red completa ({allDrugNodes.length})
            </button>
          </div>
        </div>
      )}

      <svg
        viewBox={`0 0 ${vbW} ${vbH}`}
        className={`mx-auto h-auto w-full min-w-[620px] ${isCompactMultiRing ? "max-w-[960px]" : "max-w-[860px]"}`}
        role="img"
        aria-label="Grafo interactivo de conflictos farmacológicos, dominios terapéuticos y estado del paciente"
      >
        {/* Layer 1: Conflict Edge Curves */}
        {edgeGeometry.map(({ edge, p1, p2, qx, qy, isResolved, isMonitored, isFocused, stroke }) => {
          const isHovered = hoveredEdgeId === edge.edge_id;
          return (
            <path
              key={`line:${edge.edge_id}`}
              d={`M ${p1.x} ${p1.y} Q ${Math.round(qx)} ${Math.round(qy)} ${p2.x} ${p2.y}`}
              fill="none"
              stroke={stroke}
              strokeWidth={
                isFocused || isHovered
                  ? 3.8
                  : isResolved
                    ? 2.1
                    : edge.severity === "critical"
                      ? isCompactMultiRing
                        ? 2.4
                        : 3
                      : isCompactMultiRing
                        ? 1.5
                        : 2.2
              }
              strokeDasharray={isResolved ? "6 4" : isMonitored ? "3 3" : undefined}
              opacity={
                isFocused || isHovered
                  ? 1
                  : isCompactMultiRing && !isFocused
                    ? edge.severity === "critical"
                      ? 0.72
                      : 0.35
                    : isResolved
                      ? 0.85
                      : 0.9
              }
              style={{ cursor: "pointer" }}
              onMouseEnter={() => setHoveredEdgeId(edge.edge_id)}
              onMouseLeave={() => setHoveredEdgeId((prev) => (prev === edge.edge_id ? null : prev))}
              onClick={() => onSelectProblem(edge.problem_id || edge.edge_id)}
            >
              <title>{edge.label_es}</title>
            </path>
          );
        })}

        {/* Layer 1b: Subtle Micro-Leader Tethers for Displaced Pills */}
        {edgeGeometry
          .filter((item) => item.needsLeader)
          .map(({ edge, ax, ay, lx, ly, stroke }) => (
            <g key={`leader:${edge.edge_id}`} pointerEvents="none">
              <line
                x1={ax}
                y1={ay}
                x2={lx}
                y2={ly}
                stroke={stroke}
                strokeWidth={1.1}
                strokeDasharray="2 2"
                opacity={0.62}
              />
              <circle cx={ax} cy={ay} r={2.2} fill={stroke} opacity={0.78} />
            </g>
          ))}

        {/* Layer 2: Drug Nodes with 4px therapeutic-domain stripe */}
        {drugNodes.map((n) => {
          const pos = positions[n.node_id];
          if (!pos) return null;
          const isSelected = Boolean(n.inn_en && selectedDrugInn === n.inn_en);
          const isAlert = n.severity !== "clear";
          const isAnchor = n.anchor_protection_tier === "protected_anchor";
          const isClinicianAnchor =
            n.anchor_source === "clinician_locked" || n.anchor_source === "both";
          const dimmed = Boolean(activeDomainFilter && n.domain_id !== activeDomainFilter);
          const domHex = DOMAIN_HEX[n.domain_color || "slate"] || "#475569";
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
          const maxChars = isCompactMultiRing ? 12 : 15;
          const shortName = n.label_es.length > maxChars ? `${n.label_es.slice(0, maxChars - 1)}…` : n.label_es;
          const hw = nodeW / 2;
          const hh = nodeH / 2;

          return (
            <g
              key={n.node_id}
              transform={`translate(${pos.x}, ${pos.y})`}
              opacity={dimmed ? 0.28 : 1}
              onClick={() => {
                if (n.inn_en && isAlert) onSelectDrug(n.inn_en);
              }}
              style={{ cursor: isAlert ? "pointer" : "default" }}
            >
              <title>
                {`${n.label_es} · ${n.sublabel_es || ""}${
                  n.anchor_evidence_rationale_es
                    ? `\n${n.anchor_evidence_rationale_es}${
                        n.anchor_evidence_citation_es ? ` [${n.anchor_evidence_citation_es}]` : ""
                      }`
                    : ""
                }`}
              </title>
              {n.is_conflict_hub && (
                <rect
                  x={-(hw + 6)}
                  y={-(hh + 5)}
                  width={nodeW + 12}
                  height={nodeH + 10}
                  rx={14}
                  fill="none"
                  stroke="#4338ca"
                  strokeWidth={2}
                  strokeDasharray="4 3"
                  opacity={0.78}
                />
              )}
              <rect
                x={-hw}
                y={-hh}
                width={nodeW}
                height={nodeH}
                rx={isCompactMultiRing ? 9 : 11}
                fill={fill}
                stroke={stroke}
                strokeWidth={isSelected ? 3 : 1.9}
              />
              {/* 4px left therapeutic-domain color stripe */}
              <rect x={-hw} y={-(hh - 2)} width={4.5} height={nodeH - 4} rx={2.2} fill={domHex} />
              <text
                textAnchor="middle"
                x={2}
                y={isCompactMultiRing ? -2 : -3}
                fontSize={isCompactMultiRing ? "9.5" : "10.8"}
                fontWeight="800"
                fill="#0f172a"
              >
                {shortName}
              </text>
              <text
                textAnchor="middle"
                x={2}
                y={isCompactMultiRing ? 10 : 12}
                fontSize={isCompactMultiRing ? "7.4" : "8.3"}
                fontWeight="700"
                fill={stroke}
              >
                {n.is_conflict_hub
                  ? `HUB · ${n.conflict_degree} alerta(s)`
                  : isClinicianAnchor
                    ? isAlert
                      ? `📌 Ancla médico · ${n.conflict_degree} alerta(s)`
                      : "📌 Ancla médico"
                    : isAnchor
                      ? isAlert
                        ? `🔒 Ancla Pascal · ${n.conflict_degree} alerta(s)`
                        : "🔒 Ancla Pascal"
                      : isAlert
                        ? `${n.conflict_degree} alerta(s)`
                        : n.domain_label_es || "Sin alertas"}
              </text>
            </g>
          );
        })}

        {/* Layer 2b: Patient State & Reified Syndrome-Hyperedge Nodes */}
        {auxNodes.map((n) => {
          const pos = positions[n.node_id];
          if (!pos) return null;
          const isHyper = n.node_kind === "syndrome_hyperedge";
          const auxW = isCompactMultiRing ? 184 : 204;
          const shortLbl = n.label_es.length > 22 ? `${n.label_es.slice(0, 20)}…` : n.label_es;
          return (
            <g key={n.node_id} transform={`translate(${pos.x}, ${pos.y})`}>
              <rect
                x={-auxW / 2}
                y={-21}
                width={auxW}
                height={42}
                rx={isHyper ? 18 : 10}
                fill={isHyper ? "#fef3c7" : "#eef2ff"}
                stroke={isHyper ? "#b45309" : "#4f46e5"}
                strokeWidth={1.9}
                strokeDasharray={isHyper ? "5 2" : undefined}
              />
              <text textAnchor="middle" y={-3} fontSize="9.4" fontWeight="800" fill={isHyper ? "#78350f" : "#1e1b4b"}>
                {isHyper ? `⚡ ${shortLbl}` : shortLbl}
              </text>
              <text textAnchor="middle" y={11} fontSize="8.1" fontWeight="600" fill={isHyper ? "#92400e" : "#4338ca"}>
                {n.sublabel_es || (isHyper ? "Síndrome multifactorial" : "Estado del paciente")}
              </text>
            </g>
          );
        })}

        {/* Layer 3: Interactive Edge Label Pills rendered LAST so never occluded (hover-reveal in dense full mode!) */}
        {edgeGeometry
          .filter((item) => item.showPill || item.isFocused || hoveredEdgeId === item.edge.edge_id)
          .map(({ edge, lx, ly, isResolved, isMonitored, isFocused, stroke, pillText, pillW }) => (
            <g
              key={`pill:${edge.edge_id}`}
              transform={`translate(${lx}, ${ly})`}
              style={{ cursor: "pointer" }}
              onClick={() => onSelectProblem(edge.problem_id || edge.edge_id)}
            >
              <rect
                x={-pillW / 2}
                y={-10}
                width={pillW}
                height={20}
                rx={10}
                fill={isResolved ? "#ecfdf5" : isMonitored ? "#f0fdfa" : "#ffffff"}
                stroke={stroke}
                strokeWidth={isFocused || hoveredEdgeId === edge.edge_id ? 2.2 : 1.15}
              />
              <text
                textAnchor="middle"
                y={3.5}
                fontSize="8.4"
                fontWeight="700"
                fill={isResolved ? "#065f46" : isMonitored ? "#115e59" : stroke}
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
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-amber-500" /> Mayor / moderado
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-2.5 w-4 rounded-sm border border-dashed border-indigo-700" /> Hub prioritario
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-0.5 w-4 border-t-2 border-dashed border-emerald-600" /> Resuelto en vivo
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-0.5 w-4 border-t-2 border-dotted border-teal-600" /> Ancla vigilada
        </span>
      </div>
    </div>
  );
}

/** Lens 2: Strictly Categorical Bipartite Organ-Convergence Graph (Before -> After · Zero 0-100 Scores) */
function OrganConvergenceBipartiteSvg({
  organBefore,
  organAfter,
  drugNodes,
  activeOrganId,
  onSelectOrgan,
}: {
  organBefore: OrganLoadProfile;
  organAfter: OrganLoadProfile | null;
  drugNodes: ConflictGraphNode[];
  activeOrganId: string | null;
  onSelectOrgan: (organId: string | null) => void;
}) {
  const afterByOrgan = useMemo(() => {
    const map: Record<string, OrganLoadProfile["organs"][number]> = {};
    for (const o of organAfter?.organs || []) map[o.organ_id] = o;
    return map;
  }, [organAfter]);

  const organs = organBefore.organs;
  const displayOrgans = useMemo(() => organs.slice(0, 6), [organs]);
  const activeProfileForRibbons = organAfter || organBefore;

  // Build left-column drugs from the active regimen profile (preserving domain stripe if available)
  const nodeByInn = useMemo(() => {
    const m: Record<string, ConflictGraphNode> = {};
    for (const n of drugNodes) {
      if (n.inn_en) m[n.inn_en] = n;
    }
    return m;
  }, [drugNodes]);

  const [showAllDrugs, setShowAllDrugs] = useState(false);

  const allLeftDrugs = useMemo(() => {
    const seen = new Map<
      string,
      { inn: string; label: string; color: string; isNew: boolean; priority: number }
    >();
    for (const org of activeProfileForRibbons.organs) {
      for (const c of org.contributors) {
        const w = c.role_kind === "additive_caution" ? 3 : c.role_kind === "clearance_pathway" ? 2 : 1;
        const prev = seen.get(c.inn_en);
        if (!prev) {
          const base = nodeByInn[c.inn_en];
          seen.set(c.inn_en, {
            inn: c.inn_en,
            label: c.inn_es,
            color: DOMAIN_HEX[base?.domain_color || "teal"] || "#0d9488",
            isNew: !base,
            priority: w,
          });
        } else {
          prev.priority += w;
        }
      }
    }
    return Array.from(seen.values()).sort((a, b) => b.priority - a.priority || a.label.localeCompare(b.label));
  }, [activeProfileForRibbons, nodeByInn]);

  const leftDrugs = useMemo(
    () => (showAllDrugs ? allLeftDrugs : allLeftDrugs.slice(0, 12)),
    [allLeftDrugs, showAllDrugs],
  );

  const svgHeight = Math.max(330, Math.max(leftDrugs.length * 36 + 32, displayOrgans.length * 56 + 32));
  const drugY = useMemo(() => {
    const map: Record<string, number> = {};
    const step = (svgHeight - 48) / Math.max(1, leftDrugs.length);
    leftDrugs.forEach((d, i) => {
      map[d.inn] = Math.round(28 + step * i + step / 2);
    });
    return map;
  }, [leftDrugs, svgHeight]);

  const organY = useMemo(() => {
    const map: Record<string, number> = {};
    const step = (svgHeight - 48) / Math.max(1, displayOrgans.length);
    displayOrgans.forEach((o, i) => {
      map[o.organ_id] = Math.round(28 + step * i + step / 2);
    });
    return map;
  }, [displayOrgans, svgHeight]);

  const ribbons = useMemo(() => {
    const out: Array<{ key: string; inn: string; organId: string; role: OrganDrugRoleKind }> = [];
    for (const org of activeProfileForRibbons.organs) {
      if (organY[org.organ_id] === undefined) continue;
      for (const c of org.contributors) {
        if (drugY[c.inn_en] === undefined) continue;
        out.push({ key: `${c.inn_en}:${org.organ_id}`, inn: c.inn_en, organId: org.organ_id, role: c.role_kind });
      }
    }
    return out;
  }, [activeProfileForRibbons, drugY, organY]);

  return (
    <div className="overflow-x-auto rounded-2xl border border-teal-200 bg-gradient-to-br from-slate-50 via-white to-teal-50/35 p-2">
      <svg
        viewBox={`0 0 840 ${svgHeight}`}
        className="mx-auto h-auto w-full min-w-[600px] max-w-[840px]"
        role="img"
        aria-label="Convergencia orgánica antes y después por vías de procesamiento y cautela"
      >
        {/* Column headers */}
        <text x={115} y={16} textAnchor="middle" fontSize="10" fontWeight="800" fill="#334155">
          {organAfter ? "ESQUEMA PROPUESTO (DESPUÉS)" : "MEDICAMENTOS ACTIVOS"}
        </text>
        <text x={665} y={16} textAnchor="middle" fontSize="10" fontWeight="800" fill="#334155">
          CONVERGENCIA POR ÓRGANO (ANTES → DESPUÉS)
        </text>

        {/* Center Role Ribbons */}
        {ribbons.map((rb) => {
          const y1 = drugY[rb.inn];
          const y2 = organY[rb.organId];
          const dimmed = Boolean(activeOrganId && activeOrganId !== rb.organId);
          return (
            <path
              key={rb.key}
              d={`M 215 ${y1} C 365 ${y1}, 415 ${y2}, 525 ${y2}`}
              fill="none"
              stroke={ROLE_STROKE[rb.role]}
              strokeWidth={rb.role === "additive_caution" ? 2.6 : 1.9}
              strokeDasharray={rb.role === "protective_routine_check" ? "5 3" : undefined}
              opacity={dimmed ? 0.12 : 0.72}
            />
          );
        })}

        {/* Left column: Drug pills */}
        {leftDrugs.map((d) => {
          const y = drugY[d.inn];
          const shortLbl = d.label.length > 20 ? `${d.label.slice(0, 18)}…` : d.label;
          return (
            <g key={`org-drug:${d.inn}`} transform={`translate(22, ${y - 14})`}>
              <rect
                x={0}
                y={0}
                width={193}
                height={28}
                rx={8}
                fill={d.isNew ? "#ecfdf5" : "#ffffff"}
                stroke={d.isNew ? "#059669" : "#cbd5e1"}
                strokeWidth={d.isNew ? 1.8 : 1.2}
              />
              <rect x={0} y={2} width={5} height={24} rx={2.5} fill={d.color} />
              <text x={12} y={17.5} fontSize="10.2" fontWeight="800" fill="#0f172a">
                {shortLbl}
              </text>
              {d.isNew && (
                <text x={185} y={17} textAnchor="end" fontSize="8.5" fontWeight="800" fill="#047857">
                  NUEVO
                </text>
              )}
            </g>
          );
        })}

        {/* Right column: 5+1 Categorical Organ Cards (Before -> After) */}
        {displayOrgans.map((ob) => {
          const oa = afterByOrgan[ob.organ_id] || ob;
          const y = organY[ob.organ_id];
          const sty = BAND_COLORS[oa.band];
          const isPicked = activeOrganId === ob.organ_id;
          const changed = ob.band !== oa.band;
          const lbl = ob.label_clinical_es.length > 29 ? `${ob.label_clinical_es.slice(0, 27)}…` : ob.label_clinical_es;
          return (
            <g
              key={`org-box:${ob.organ_id}`}
              transform={`translate(525, ${y - 23})`}
              style={{ cursor: "pointer" }}
              onClick={() => onSelectOrgan(isPicked ? null : ob.organ_id)}
            >
              <rect
                x={0}
                y={0}
                width={294}
                height={46}
                rx={11}
                fill={sty.fill}
                stroke={isPicked ? "#312e81" : sty.stroke}
                strokeWidth={isPicked ? 2.6 : 1.7}
              />
              <text x={11} y={17} fontSize="10.2" fontWeight="800" fill="#0f172a">
                {lbl}
              </text>
              <text x={11} y={34} fontSize="8.7" fontWeight="700" fill={sty.text}>
                {changed
                  ? `${ob.band_label_clinical_es} → ${oa.band_label_clinical_es}`
                  : oa.band_label_clinical_es}
                {` · ${oa.caution_count} cautela · ${oa.clearance_count} depur. · ${oa.protective_count} prot.`}
              </text>
            </g>
          );
        })}
      </svg>

      {/* Explicit overflow disclosure (zero silent truncation on 13..40 drug regimens!) */}
      {allLeftDrugs.length > 12 && (
        <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-teal-200 bg-teal-50/75 px-2.5 py-1 text-[10.5px] font-bold text-teal-950">
          <span>
            {showAllDrugs
              ? `Mostrando los ${allLeftDrugs.length} fármacos con convergencia orgánica.`
              : `Mostrando los 12 fármacos de mayor convergencia de ${allLeftDrugs.length} totales (${allLeftDrugs.length - 12} adicionales ocultos).`}
          </span>
          <button
            type="button"
            onClick={() => setShowAllDrugs((v) => !v)}
            className="rounded-md bg-white px-2 py-0.5 text-[10px] font-extrabold text-teal-900 ring-1 ring-teal-300 hover:bg-teal-100"
          >
            {showAllDrugs ? "Compactar a top 12" : `Ver todos (${allLeftDrugs.length})`}
          </button>
        </div>
      )}

      {/* Role legend */}
      <div className="mt-1.5 flex flex-wrap items-center justify-center gap-3 text-[10.5px] font-semibold text-slate-600">
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-0.5 w-4 border-t-2 border-dashed border-emerald-600" /> Protector (control rutinario)
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-0.5 w-4 bg-sky-600" /> Vía de depuración (revisar dosis si órgano reducido)
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="inline-block h-0.5 w-4 bg-rose-600" /> Cautela aditiva / margen estrecho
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
  onApplyBundle,
  initialResult = null,
  initialVerifyError = null,
  externalConditionLines = [],
  pascalDxDiseaseId = null,
  pascalDxDiseaseNameEs = null,
}: RegimenOptimizerModalProps) {
  const [selectedDiseaseCodes, setSelectedDiseaseCodes] = useState<string[]>([]);
  const [selectedConditionCodes, setSelectedConditionCodes] = useState<ClinicalConditionCode[]>(() =>
    (data.declared_conditions_echo || []).map((c) => c.condition_id),
  );
  const [excludedCandidateInns, setExcludedCandidateInns] = useState<string[]>([]);
  const [excludedDisplayMap, setExcludedDisplayMap] = useState<Record<string, string>>({});
  const [localFormulary, setLocalFormulary] = useState<LocalFormularyOverlayState>(() =>
    readLocalFormularyOverlay(),
  );
  const [formularyIoMessage, setFormularyIoMessage] = useState<string | null>(null);
  const formularyFileInputRef = useRef<HTMLInputElement | null>(null);

  // Hydrate full IndexedDB institutional formulary (up to 1,500 INNs) once when modal opens
  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    void hydrateLocalFormularyOverlay().then((hydrated) => {
      if (!cancelled && hasActiveLocalFormulary(hydrated)) {
        setLocalFormulary(hydrated);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [open]);
  const [result, setResult] = useState<RegimenOptimizeResponse | null>(initialResult);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [verifyErrorMsg, setVerifyErrorMsg] = useState<string | null>(initialVerifyError);
  const [verifyRetryTick, setVerifyRetryTick] = useState(0);

  // Guided 3-step UX Option 2 states + Guardia/UCI 90s Cognition Lens (v2.33.0)
  const defaultAcuteLens =
    data.profile_echo?.care_setting === "emergency_ed" ||
    ((initialResult?.conflict_problems?.length ?? 0) >= 20 && data.profile_echo?.care_setting === "icu");
  const [viewSurface, setViewSurface] = useState<"guided" | "graph" | "per_drug">("guided");
  const [clinicalLens, setClinicalLens] = useState<"top3_vital" | "triage_acute" | "full_reconciliation">(
    defaultAcuteLens ? "triage_acute" : "full_reconciliation",
  );
  const [graphLens, setGraphLens] = useState<"conflicts" | "organs">("conflicts");
  const [step1Expanded, setStep1Expanded] = useState(!defaultAcuteLens);
  const [expandedProblemIds, setExpandedProblemIds] = useState<Record<string, boolean>>({});
  const [expandAllProblems, setExpandAllProblems] = useState(false);
  const [contextDrawerOpen, setContextDrawerOpen] = useState(false);
  const [quickPathsOpen, setQuickPathsOpen] = useState(false);
  const [activeDomainFilter, setActiveDomainFilter] = useState<string | null>(null);
  const [activeOrganId, setActiveOrganId] = useState<string | null>(null);
  const [focusedProblemId, setFocusedProblemId] = useState<string | null>(null);
  const [mobileSingleCardMode, setMobileSingleCardMode] = useState<boolean>(() =>
    typeof window !== "undefined" ? window.innerWidth < 768 : false,
  );
  const [mobileSingleCardIdx, setMobileSingleCardIdx] = useState<number>(0);
  const [selectedDrugInn, setSelectedDrugInn] = useState<string | null>(
    initialResult?.drug_groups?.[0]?.drug_inn_en || null,
  );
  const [expandedSiblingOverrideIds, setExpandedSiblingOverrideIds] = useState<Record<string, boolean>>({});
  const [problemFilter, setProblemFilter] = useState<"direct_action" | "critical" | "auto_cascade" | "monitored" | "all">("direct_action");
  const [cascadeDrawerOpen, setCascadeDrawerOpen] = useState(false);
  const [abandonmentAcknowledged, setAbandonmentAcknowledged] = useState(false);
  const [step3PreviewOpen] = useState(() =>
    typeof window === "undefined" ? true : window.innerWidth >= 768,
  );
  const [bapPyramidDrawerOpen, setBapPyramidDrawerOpen] = useState(false);
  const [adrClustersDrawerOpen, setAdrClustersDrawerOpen] = useState(false);
  const [activeLensId, setActiveLensId] = useState<ClinicalLensId>("bap_mbe_balanced");
  const [graphTutorialOpen, setGraphTutorialOpen] = useState(false);
  const [crossedOutInns, setCrossedOutInns] = useState<string[]>([]);
  const [crossedOutDisplayMap, setCrossedOutDisplayMap] = useState<Record<string, string>>({});
  const [clinicianAnchorInns, setClinicianAnchorInns] = useState<string[]>([]);
  const [universeExpandedByPid, setUniverseExpandedByPid] = useState<Record<string, boolean>>({});
  const [perDrugUniverseExpanded, setPerDrugUniverseExpanded] = useState(false);
  const [voiDismissed, setVoiDismissed] = useState(false);
  const [portfolioOpen, setPortfolioOpen] = useState(() =>
    Boolean(initialResult || externalConditionLines.length > 0),
  );
  const [drawerExternalLines, setDrawerExternalLines] = useState<ExternalConditionAlternativeLineInput[]>([]);
  const [mbeDrawerOpen, setMbeDrawerOpen] = useState(false);
  const [mbeDrawerFocusDrug, setMbeDrawerFocusDrug] = useState<string | null>(null);

  const mergedExternalLines = useMemo(() => {
    const byId = new Map<string, ExternalConditionAlternativeLineInput>();
    for (const ln of externalConditionLines) {
      byId.set(ln.line_id, ln);
    }
    for (const ln of drawerExternalLines) {
      byId.set(ln.line_id, ln);
    }
    return Array.from(byId.values()).slice(0, 12);
  }, [externalConditionLines, drawerExternalLines]);

  // Auto-open Graph & BAP Evidence Pyramid tutorial once on first real visit (1-click skippable for emergencies)
  useEffect(() => {
    if (!open || initialResult) return;
    if (!hasSeenGraphTutorial()) {
      setGraphTutorialOpen(true);
    }
  }, [open, initialResult]);

  // Live problem-by-problem selection draft & verified bundle
  const [draftSelections, setDraftSelections] = useState<Record<string, string>>(() =>
    initialResult ? buildDefaultSelectionMapFromResult(initialResult) : {},
  );
  const [resumeDaysByOption, setResumeDaysByOption] = useState<Record<string, number | null>>({});
  const [verifiedBundle, setVerifiedBundle] = useState<FullResolutionBundle | null>(
    initialResult?.custom_verified_bundle || initialResult?.default_full_bundle || null,
  );
  const [verifying, setVerifying] = useState(false);
  const isCustomDraftRef = useRef(false);
  const hydratedInitialRef = useRef(Boolean(initialResult));

  // Close cleanly on Escape key
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  // Reset exclusions & draft when analyzing a brand-new regimen snapshot
  useEffect(() => {
    if (hydratedInitialRef.current) {
      hydratedInitialRef.current = false;
      return;
    }
    setExcludedCandidateInns([]);
    setExcludedDisplayMap({});
    setCrossedOutInns([]);
    setCrossedOutDisplayMap({});
    setClinicianAnchorInns([]);
    setDrawerExternalLines([]);
    setMbeDrawerOpen(false);
    setMbeDrawerFocusDrug(null);
    setUniverseExpandedByPid({});
    setPerDrugUniverseExpanded(false);
    setActiveLensId("bap_mbe_balanced");
    setAdrClustersDrawerOpen(false);
    setSelectedConditionCodes((data.declared_conditions_echo || []).map((c) => c.condition_id));
    setVoiDismissed(false);
    setDraftSelections({});
    setResumeDaysByOption({});
    setVerifiedBundle(null);
    setVerifyErrorMsg(null);
    setAbandonmentAcknowledged(false);
    setActiveDomainFilter(null);
    setActiveOrganId(null);
    setFocusedProblemId(null);
    setExpandedProblemIds({});
    setExpandAllProblems(false);
    isCustomDraftRef.current = false;
  }, [data]);

  const buildDefaultSelectionMap = useCallback(
    (res: RegimenOptimizeResponse): Record<string, string> => buildDefaultSelectionMapFromResult(res),
    [],
  );

  // Main optimization call on modal open / disease context change / candidate exclusion
  useEffect(() => {
    if (!open) return;
    const echoedCondIds = (data.declared_conditions_echo || []).map((c) => c.condition_id);
    const sameInitialConds =
      selectedConditionCodes.length === echoedCondIds.length &&
      selectedConditionCodes.every((c, idx) => c === echoedCondIds[idx]);
    const hasLocalOverlay = hasActiveLocalFormulary(localFormulary);
    if (
      initialResult &&
      selectedDiseaseCodes.length === 0 &&
      excludedCandidateInns.length === 0 &&
      clinicianAnchorInns.length === 0 &&
      drawerExternalLines.length === 0 &&
      sameInitialConds &&
      !hasLocalOverlay
    ) {
      return;
    }
    const ctrl = new AbortController();
    setLoading(true);
    setErrorMsg(null);
    setVerifyErrorMsg(null);

    const declaredPayload: DeclaredConditionContext[] = selectedConditionCodes.map((condition_id) => ({
      condition_id,
      source: echoedCondIds.includes(condition_id) ? "pascal_clinico" : "clinician_selected",
      time_phase: "unspecified",
    }));

    void optimizeRegimen(
      buildOptimizeRequest(
        data,
        selectedDiseaseCodes,
        excludedCandidateInns,
        undefined,
        declaredPayload,
        localFormulary,
        mergedExternalLines,
        "bap_mbe_balanced",
        clinicianAnchorInns,
      ),
      ctrl.signal,
    )
      .then((res) => {
        setResult(res);
        if (
          (res.portfolio_optimization?.external_lines_evaluated_count ?? 0) > 0 ||
          (res.mus_dead_end_count ?? 0) > 0
        ) {
          setPortfolioOpen(true);
        }
        const defMap = buildDefaultSelectionMap(res);
        setDraftSelections(defMap);
        setVerifiedBundle(res.default_full_bundle || null);
        setAbandonmentAcknowledged(false);
        isCustomDraftRef.current = false;
        setExpandedSiblingOverrideIds({});
        const preferAcute =
          data.profile_echo?.care_setting === "emergency_ed" ||
          ((res.conflict_problems?.length ?? 0) >= 20 && data.profile_echo?.care_setting === "icu");
        setClinicalLens(preferAcute ? "triage_acute" : "full_reconciliation");
        if (preferAcute || (res.conflict_problems?.length ?? 0) >= 16) {
          setStep1Expanded(false);
        }
        setSelectedDrugInn((prev) =>
          prev && res.drug_groups.some((g) => g.drug_inn_en === prev)
            ? prev
            : res.drug_groups[0]?.drug_inn_en || null,
        );
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setErrorMsg(err instanceof Error ? err.message : "No se pudo ejecutar la simulación del esquema.");
      })
      .finally(() => setLoading(false));

    return () => ctrl.abort();
  }, [
    open,
    data,
    selectedDiseaseCodes,
    selectedConditionCodes,
    excludedCandidateInns,
    clinicianAnchorInns,
    localFormulary,
    mergedExternalLines,
    drawerExternalLines.length,
    buildDefaultSelectionMap,
    initialResult,
  ]);

  // Live debounced bundle verification whenever clinician customizes draftSelections (ZERO silent .catch!)
  useEffect(() => {
    if (!open || !result || !isCustomDraftRef.current) return;
    const ctrl = new AbortController();
    const timer = window.setTimeout(() => {
      setVerifying(true);
      setVerifyErrorMsg(null);
      const declaredPayload: DeclaredConditionContext[] = selectedConditionCodes.map((condition_id) => ({
        condition_id,
        source: "clinician_selected",
        time_phase: "unspecified",
      }));
      void verifyOptimizerBundle(
        buildOptimizeRequest(
          data,
          selectedDiseaseCodes,
          excludedCandidateInns,
          draftSelections,
          declaredPayload,
          localFormulary,
          mergedExternalLines,
          activeLensId,
          clinicianAnchorInns,
        ),
        ctrl.signal,
      )
        .then((bundle) => {
          setVerifyErrorMsg(null);
          setVerifiedBundle(bundle);
          setAbandonmentAcknowledged(false);
        })
        .catch((err: unknown) => {
          if (err instanceof DOMException && err.name === "AbortError") return;
          setVerifyErrorMsg(
            err instanceof Error
              ? `Error al verificar la combinación seleccionada: ${err.message}`
              : "No se pudo verificar la combinación seleccionada en el servidor. Reintenta o restablece la solución óptima.",
          );
        })
        .finally(() => setVerifying(false));
    }, 140);

    return () => {
      window.clearTimeout(timer);
      ctrl.abort();
    };
  }, [
    open,
    data,
    result,
    selectedDiseaseCodes,
    selectedConditionCodes,
    excludedCandidateInns,
    clinicianAnchorInns,
    localFormulary,
    mergedExternalLines,
    draftSelections,
    activeLensId,
    verifyRetryTick,
  ]);

  const handleOpenMbeDrawer = (focusDrugInn?: string | null) => {
    setMbeDrawerFocusDrug(focusDrugInn || null);
    setMbeDrawerOpen(true);
  };

  const handleSimulateEscalationLine = (line: ExternalConditionAlternativeLineInput) => {
    setDrawerExternalLines((prev) => {
      const next = prev.filter((x) => x.line_id !== line.line_id);
      return [...next, line].slice(-12);
    });
    setMbeDrawerOpen(false);
  };

  const handleRemoveEscalationLine = (lineId: string) => {
    setDrawerExternalLines((prev) => prev.filter((x) => x.line_id !== lineId));
  };

  const handleImportPascalDxLines = (
    lines: ExternalConditionAlternativeLineInput[],
    condCodes: ClinicalConditionCode[],
  ) => {
    if (lines.length > 0) {
      setDrawerExternalLines((prev) => {
        const map = new Map<string, ExternalConditionAlternativeLineInput>();
        for (const x of prev) map.set(x.line_id, x);
        for (const x of lines) map.set(x.line_id, x);
        return Array.from(map.values()).slice(-12);
      });
    }
    if (condCodes.length > 0) {
      setSelectedConditionCodes((prev) => Array.from(new Set([...prev, ...condCodes])));
    }
  };

  const toggleClinicianAnchor = (innEn: string) => {
    const clean = innEn.trim().toLowerCase();
    if (!clean) return;
    setClinicianAnchorInns((prev) =>
      prev.includes(clean) ? prev.filter((x) => x !== clean) : [...prev, clean].slice(0, 20),
    );
  };

  const handleSelectProblemOption = (problemId: string, optionId: string) => {
    isCustomDraftRef.current = true;
    setDraftSelections((prev) => ({ ...prev, [problemId]: optionId }));
  };

  const handleClearProblemOption = (problemId: string) => {
    isCustomDraftRef.current = true;
    setDraftSelections((prev) => {
      const next = { ...prev };
      delete next[problemId];
      return next;
    });
  };

  const handlePrefillOptimal = () => {
    if (!result) return;
    const defMap = buildDefaultSelectionMap(result);
    isCustomDraftRef.current = false;
    setDraftSelections(defMap);
    setVerifyErrorMsg(null);
    setAbandonmentAcknowledged(false);
    setVerifiedBundle(result.default_full_bundle || null);
    setExpandedSiblingOverrideIds({});
  };

  const excludeCandidate = (innEn: string, displayEs: string) => {
    const clean = innEn.trim().toLowerCase();
    if (!clean) return;
    setExcludedDisplayMap((prev) => ({ ...prev, [clean]: displayEs || clean }));
    setExcludedCandidateInns((prev) => (prev.includes(clean) ? prev : [...prev, clean].slice(0, 25)));
  };

  const restoreCandidate = (innEn: string) => {
    const clean = innEn.trim().toLowerCase();
    setExcludedCandidateInns((prev) => prev.filter((c) => c !== clean));
    setCrossedOutInns((prev) => prev.filter((c) => c !== clean));
  };

  const crossedOutSet = useMemo(() => new Set(crossedOutInns), [crossedOutInns]);

  /** 0 ms instant Clinical Lens switching across all problems (no blocking reload!). */
  const handleSelectClinicalLens = (lensId: ClinicalLensId) => {
    setActiveLensId(lensId);
    if (result?.conflict_problems?.length) {
      const nextDraft = buildLensDraftSelections(result.conflict_problems, lensId, crossedOutSet);
      isCustomDraftRef.current = true;
      setDraftSelections(nextDraft);
    }
  };

  /** 0 ms instant client-side stock deselection + BAP re-crowning (escalates to server ONLY if a problem exhausts viable options). */
  const crossOutUnavailableDrug = (innEn: string, displayEs: string) => {
    const clean = innEn.trim().toLowerCase();
    if (!clean) return;
    const nextList = crossedOutInns.includes(clean) ? crossedOutInns : [...crossedOutInns, clean].slice(0, 25);
    const nextSet = new Set(nextList);
    setCrossedOutDisplayMap((prev) => ({ ...prev, [clean]: displayEs || clean }));
    setCrossedOutInns(nextList);

    if (result?.conflict_problems?.length) {
      const { nextDraft, exhaustedProblemIds } = buildRecrownedDraftSelections(
        result.conflict_problems,
        draftSelections,
        nextSet,
      );
      isCustomDraftRef.current = true;
      setDraftSelections(nextDraft);
      // Only trigger server dead-end rescue / Level-2 / MUS when a problem has ZERO non-monitor options left!
      if (exhaustedProblemIds.length > 0) {
        excludeCandidate(clean, displayEs);
      }
    }
  };

  const restoreCrossedOutDrug = (innEn: string) => {
    const clean = innEn.trim().toLowerCase();
    setCrossedOutInns((prev) => prev.filter((c) => c !== clean));
  };

  const saveCrossedOutToCenterFormulary = () => {
    if (crossedOutInns.length === 0) return;
    setLocalFormulary((prev) => {
      let next = prev;
      for (const inn of crossedOutInns) {
        next = markDrugUnavailableLocally(next, inn);
      }
      return next;
    });
  };

  const syncCrossedOutWithServerRescue = () => {
    if (crossedOutInns.length === 0) return;
    setExcludedDisplayMap((prev) => ({ ...prev, ...crossedOutDisplayMap }));
    setExcludedCandidateInns((prev) => Array.from(new Set([...prev, ...crossedOutInns])).slice(0, 25));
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
      return base.includes(code) ? base.filter((c) => c !== code) : [...base, code].slice(0, 16);
    });
  };

  const effectiveConditionCodes = useMemo(
    () =>
      selectedConditionCodes.length > 0
        ? selectedConditionCodes
        : result?.resolved_condition_codes || [],
    [selectedConditionCodes, result?.resolved_condition_codes],
  );

  const toggleConditionCode = (code: ClinicalConditionCode) => {
    setSelectedConditionCodes((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code].slice(0, 12),
    );
  };

  const problems: ConflictProblemItem[] = useMemo(
    () => result?.conflict_problems || [],
    [result?.conflict_problems],
  );

  const coverageByProblemId = useMemo(() => {
    const map: Record<string, ProblemCoverageEntry> = {};
    for (const c of verifiedBundle?.problem_coverage || []) {
      map[c.problem_id] = c;
    }
    return map;
  }, [verifiedBundle?.problem_coverage]);

  const problemNumberById = useMemo(() => {
    const map: Record<string, number> = {};
    for (const p of problems) map[p.problem_id] = p.problem_number;
    return map;
  }, [problems]);

  const resolvedEdgeSet = useMemo(
    () => new Set(verifiedBundle?.resolved_edge_ids || []),
    [verifiedBundle?.resolved_edge_ids],
  );
  const monitoredEdgeSet = useMemo(
    () => new Set([...(verifiedBundle?.monitored_anchor_edge_ids || []), ...(verifiedBundle?.mitigated_edge_ids || [])]),
    [verifiedBundle?.monitored_anchor_edge_ids, verifiedBundle?.mitigated_edge_ids],
  );

  const problemBuckets = useMemo(() => {
    const directAction: ConflictProblemItem[] = [];
    const criticalOnly: ConflictProblemItem[] = [];
    const autoCascade: ConflictProblemItem[] = [];
    const monitoredOnly: ConflictProblemItem[] = [];
    for (const p of problems) {
      const cov = coverageByProblemId[p.problem_id];
      const kind = cov?.coverage_kind || "unassigned";
      const hasExplicitPick = Boolean(draftSelections[p.problem_id]);
      if (p.severity === "critical") criticalOnly.push(p);
      if (kind === "auto_resolved_by_sibling_action" && !hasExplicitPick) {
        autoCascade.push(p);
      } else if (kind === "irreducible_anchor_monitoring") {
        monitoredOnly.push(p);
      } else {
        directAction.push(p);
      }
    }
    return { directAction, criticalOnly, autoCascade, monitoredOnly };
  }, [problems, coverageByProblemId, draftSelections]);

  const isDenseProblems = problems.length > 12;
  const acuteTriageProblems = useMemo(() => {
    const picked = problems.filter((p) => {
      const cov = coverageByProblemId[p.problem_id];
      const kind = cov?.coverage_kind || "unassigned";
      if (kind === "unassigned") return true;
      if (p.severity === "critical") return kind !== "auto_resolved_by_sibling_action";
      if (p.severity === "major" && kind === "resolved_by_direct_action") return true;
      return false;
    });
    return picked.length > 0 ? picked : problems.slice(0, 8);
  }, [problems, coverageByProblemId]);

  const top3VitalProblems = useMemo(() => {
    const sevRank = (s: string) => (s === "critical" ? 0 : s === "major" ? 1 : 2);
    return [...problems]
      .sort((a, b) => {
        const sd = sevRank(a.severity) - sevRank(b.severity);
        if (sd !== 0) return sd;
        return (b.involved_drugs_es?.length || 0) - (a.involved_drugs_es?.length || 0);
      })
      .slice(0, 3);
  }, [problems]);

  const visibleProblems = useMemo(() => {
    if (clinicalLens === "top3_vital") return top3VitalProblems;
    if (clinicalLens === "triage_acute") return acuteTriageProblems;
    if (!isDenseProblems || problemFilter === "all") return problems;
    if (problemFilter === "critical") return problemBuckets.criticalOnly;
    if (problemFilter === "auto_cascade") return problemBuckets.autoCascade;
    if (problemFilter === "monitored") return problemBuckets.monitoredOnly;
    // "direct_action": show actionable/pending problems first; fall back to all if empty
    return problemBuckets.directAction.length > 0 ? problemBuckets.directAction : problems;
  }, [clinicalLens, top3VitalProblems, acuteTriageProblems, isDenseProblems, problemFilter, problems, problemBuckets]);

  const toggleProblemAccordion = (pid: string) => {
    setExpandAllProblems(false);
    setExpandedProblemIds((prev) => {
      const hasCustom = Object.keys(prev).length > 0;
      const defaultOpenPid = focusedProblemId || visibleProblems[0]?.problem_id || null;
      const isCurrentlyOpen = hasCustom ? Boolean(prev[pid]) : pid === defaultOpenPid;
      if (isCurrentlyOpen) {
        return { [pid]: false };
      }
      return { [pid]: true };
    });
    setFocusedProblemId(pid);
    window.setTimeout(() => {
      const el = document.getElementById(`opt-problem-${pid}`);
      el?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 50);
  };

  const jumpToProblem = (pid: string) => {
    setViewSurface("guided");
    if (clinicalLens === "top3_vital" && !top3VitalProblems.some((p) => p.problem_id === pid)) {
      setClinicalLens("full_reconciliation");
    }
    if (clinicalLens === "triage_acute" && !acuteTriageProblems.some((p) => p.problem_id === pid)) {
      setClinicalLens("full_reconciliation");
    }
    if (isDenseProblems && !visibleProblems.some((p) => p.problem_id === pid)) {
      setProblemFilter("all");
    }
    const targetIdx = visibleProblems.findIndex((p) => p.problem_id === pid);
    if (targetIdx >= 0) {
      setMobileSingleCardIdx(targetIdx);
    }
    setExpandAllProblems(false);
    setExpandedProblemIds({ [pid]: true });
    setFocusedProblemId(pid);
    window.setTimeout(() => {
      const el = document.getElementById(`opt-problem-${pid}`);
      el?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 60);
  };

  const focusedGroup: AlertDrugOptimizationGroup | null = useMemo(() => {
    if (!result?.drug_groups?.length) return null;
    return (
      result.drug_groups.find((g) => g.drug_inn_en === selectedDrugInn) ||
      result.drug_groups[0]
    );
  }, [result?.drug_groups, selectedDrugInn]);

  const hasBlockingClash = Boolean(
    verifiedBundle?.cross_candidate_clashes?.some(
      (c) => c.severity === "critical" || c.severity === "major",
    ),
  );
  const hasPathologyAbandonment = Boolean(
    verifiedBundle &&
      (verifiedBundle.pathology_coverage_preserved === false ||
        verifiedBundle.verification_status === "pathology_abandonment_risk" ||
        (verifiedBundle.abandoned_pathology_warnings_es &&
          verifiedBundle.abandoned_pathology_warnings_es.length > 0)),
  );
  const applyBlockedBySafety =
    verifying ||
    hasBlockingClash ||
    Boolean(verifyErrorMsg) ||
    (hasPathologyAbandonment && !abandonmentAcknowledged);

  const hasReanalyzableMutations = Boolean(
    verifiedBundle?.steps?.some(
      (s) =>
        (s.action_type === "switch_drug" && Boolean(s.replacement_drug_es)) ||
        s.action_type === "pause_temporary" ||
        s.action_type === "deprescribe" ||
        ((s.action_type === "add_prophylaxis" || s.action_type === "add_enabler") && Boolean(s.replacement_drug_es)) ||
        (s.action_type === "formulation_switch" && Boolean(s.confirmed_formulation_code)),
    ),
  );
  const coveredCount = verifiedBundle
    ? Math.max(0, verifiedBundle.total_problems_count - verifiedBundle.problems_unresolved_count)
    : 0;
  const totalCount = verifiedBundle?.total_problems_count ?? problems.length;

  const totalMonitoringLabsCount = useMemo(() => {
    if (!verifiedBundle) return 0;
    const set = new Set<string>();
    for (const s of verifiedBundle.steps || []) {
      for (const l of s.monitoring_labs_es || []) set.add(l.trim().toLowerCase());
      for (const t of s.monitoring_thresholds_es || []) set.add(t.trim().toLowerCase());
    }
    for (const a of verifiedBundle.anchor_monitoring_protocols_es || []) {
      set.add(a.trim().toLowerCase());
    }
    return set.size;
  }, [verifiedBundle]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-2 backdrop-blur-xs sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-label="Resolución Integral de Interacciones y Grafo de Conflictos"
    >
      <div className="flex max-h-[94vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-indigo-200 bg-white shadow-2xl">
        {/* Top Gradient Header */}
        <div className="flex items-start justify-between gap-3 bg-gradient-to-r from-indigo-950 via-indigo-900 to-teal-900 px-5 py-3.5 text-white">
          <div className="space-y-0.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-0.5 text-[10.5px] font-extrabold text-amber-200 ring-1 ring-white/20">
                <GitBranch className="h-3 w-3" aria-hidden="true" />
                Resolución Integral + Grafo Multicapa
              </span>
              <span className="rounded-full bg-emerald-400/20 px-2 py-0.5 text-[10px] font-bold text-emerald-100">
                No-SaMD · 0 % PHI
              </span>
            </div>
            <h2 className="text-sm font-extrabold sm:text-base">
              Explicar cada interacción, leer el Grafo y resolver todos los problemas (1..N)
            </h2>
            <p className="text-[11.5px] text-indigo-100/90">
              Verifica en vivo todas las alternativas en conjunto (interacciones cruzadas, órganos vulnerables, MBE, PGx y fármacos ancla) y las traslada al Plan y Posología.
            </p>
          </div>
          <div className="flex items-center gap-1.5 shrink-0">
            <button
              type="button"
              onClick={() => setGraphTutorialOpen(true)}
              className="inline-flex items-center gap-1 rounded-xl bg-white/15 px-2.5 py-1.5 text-[11px] font-extrabold text-amber-200 ring-1 ring-white/20 transition hover:bg-white/25"
              title="Abrir guía rápida del Grafo de Conflictos y Pirámide de Evidencia BAP"
            >
              <BookOpen className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Guía Grafo + Pirámide BAP</span>
              <span className="sm:hidden">Guía BAP</span>
            </button>
            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar simulador"
              className="rounded-xl p-1.5 text-white/80 transition hover:bg-white/15 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* Non-blocking 0 ms Stock Cross-Out Strip (v2.49.0: instant BAP re-crowning without screen freeze!) */}
        {!loading && result && crossedOutInns.length > 0 && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-amber-200 bg-amber-50/90 px-4 py-2 text-[11px] text-amber-950">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="font-extrabold">🚫 Tachados sin stock ({crossedOutInns.length}) · re-coronado al instante:</span>
              {crossedOutInns.map((inn) => (
                <button
                  key={`xo:${inn}`}
                  type="button"
                  onClick={() => restoreCrossedOutDrug(inn)}
                  title="Clic para restaurar este medicamento"
                  className="inline-flex items-center gap-1 rounded-full bg-white px-2 py-0.5 text-[10px] font-extrabold text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
                >
                  <span className="line-through">{crossedOutDisplayMap[inn] || inn}</span>
                  <RotateCcw className="h-2.5 w-2.5" aria-hidden="true" />
                </button>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                onClick={saveCrossedOutToCenterFormulary}
                className="rounded-lg bg-indigo-900 px-2.5 py-1 text-[10px] font-extrabold text-white hover:bg-indigo-950"
              >
                Recordar en mi centro (0 % PHI)
              </button>
              <button
                type="button"
                onClick={syncCrossedOutWithServerRescue}
                className="rounded-lg bg-white px-2.5 py-1 text-[10px] font-extrabold text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
              >
                Recalcular rescates en servidor
              </button>
              <button
                type="button"
                onClick={() => setCrossedOutInns([])}
                className="rounded-lg px-2 py-1 text-[10px] font-bold text-slate-600 hover:bg-amber-100"
              >
                Restaurar todos
              </button>
            </div>
          </div>
        )}

        {/* Sticky Progress Header (Anti-automation-bias explicit breakdown + Guardia/UCI 90s triage lens + 5-Lens BAP-Rx switcher) */}
        {!loading && result && problems.length > 0 && (
          <div className="space-y-2 border-b border-indigo-100 bg-indigo-50/75 px-4 py-2.5">
            <ClinicalLensSelectorBar
              activeLensId={activeLensId}
              lenses={result.available_lenses}
              onSelectLens={handleSelectClinicalLens}
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-1.5">
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-extrabold ${
                    hasBlockingClash || hasPathologyAbandonment || Boolean(verifyErrorMsg)
                      ? "bg-rose-700 text-white"
                      : coveredCount === totalCount && totalCount > 0
                        ? verifiedBundle?.verification_status === "verified_100pct_clean" &&
                          (verifiedBundle?.problems_anchor_monitoring_count ?? 0) === 0
                          ? "bg-emerald-700 text-white"
                          : "bg-amber-700 text-white"
                        : "bg-amber-600 text-white"
                  }`}
                >
                  {verifying ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : hasBlockingClash || hasPathologyAbandonment || Boolean(verifyErrorMsg) ? (
                    <AlertOctagon className="h-3.5 w-3.5" />
                  ) : (
                    <CheckCircle2 className="h-3.5 w-3.5" />
                  )}
                  {hasPathologyAbandonment
                    ? "⚠️ Riesgo de abandono terapéutico"
                    : hasBlockingClash
                      ? "Choque cruzado activo"
                      : verifiedBundle?.verification_status === "verified_100pct_clean" &&
                          (verifiedBundle?.problems_anchor_monitoring_count ?? 0) === 0
                        ? `Resueltos limpios ${coveredCount}/${totalCount}`
                        : `Cubiertos ${coveredCount}/${totalCount} (ver desglose)`}
                </span>

                {/* Explicit Anti-Automation-Bias Breakdown Pills (never hides residual monitoring!) */}
                {verifiedBundle && (
                  <div
                    className="flex flex-wrap items-center gap-1 text-[10.5px] font-extrabold"
                    aria-label="Desglose real de resolución frente a vigilancia residual"
                  >
                    <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-emerald-950 ring-1 ring-emerald-300">
                      ✓ {verifiedBundle.problems_actively_resolved_count} activos
                    </span>
                    {verifiedBundle.problems_auto_resolved_cascade_count > 0 && (
                      <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-emerald-900 ring-1 ring-emerald-200">
                        ⚡ {verifiedBundle.problems_auto_resolved_cascade_count} cascada
                      </span>
                    )}
                    {verifiedBundle.problems_mitigated_count > 0 && (
                      <span className="rounded-full bg-teal-100 px-2 py-0.5 text-teal-950 ring-1 ring-teal-300">
                        ◎ {verifiedBundle.problems_mitigated_count} mitigados
                      </span>
                    )}
                    {verifiedBundle.problems_anchor_monitoring_count > 0 && (
                      <span className="rounded-full bg-amber-100 px-2 py-0.5 text-amber-950 ring-1 ring-amber-400">
                        🛡️ {verifiedBundle.problems_anchor_monitoring_count} vigilancia residual
                      </span>
                    )}
                    {verifiedBundle.problems_unresolved_count > 0 && (
                      <span className="rounded-full bg-rose-100 px-2 py-0.5 text-rose-950 ring-1 ring-rose-300">
                        ○ {verifiedBundle.problems_unresolved_count} pendientes
                      </span>
                    )}
                  </div>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                {/* Guardia / UCI 90-Second Triage & Top-3 Vital Lens Toggle */}
                <div className="inline-flex rounded-lg bg-white p-0.5 ring-1 ring-amber-300" role="group" aria-label="Modo de lectura clínica">
                  {problems.length > 5 && (
                    <button
                      type="button"
                      aria-pressed={clinicalLens === "top3_vital"}
                      onClick={() => {
                        setViewSurface("guided");
                        setClinicalLens("top3_vital");
                        setStep1Expanded(false);
                      }}
                      className={`rounded-md px-2 py-1 text-[10.5px] font-extrabold transition ${
                        clinicalLens === "top3_vital"
                          ? "bg-rose-700 text-white"
                          : "text-rose-900 hover:bg-rose-50"
                      }`}
                    >
                      ⚡ Top-3 vitales ({top3VitalProblems.length})
                    </button>
                  )}
                  <button
                    type="button"
                    aria-pressed={clinicalLens === "triage_acute"}
                    onClick={() => {
                      setViewSurface("guided");
                      setClinicalLens("triage_acute");
                      setStep1Expanded(false);
                    }}
                    className={`rounded-md px-2 py-1 text-[10.5px] font-extrabold transition ${
                      clinicalLens === "triage_acute"
                        ? "bg-amber-700 text-white"
                        : "text-amber-950 hover:bg-amber-50"
                    }`}
                  >
                    🚨 Triaje Urgencias ({acuteTriageProblems.length})
                  </button>
                  <button
                    type="button"
                    aria-pressed={clinicalLens === "full_reconciliation"}
                    onClick={() => setClinicalLens("full_reconciliation")}
                    className={`rounded-md px-2 py-1 text-[10.5px] font-extrabold transition ${
                      clinicalLens === "full_reconciliation"
                        ? "bg-indigo-900 text-white"
                        : "text-slate-700 hover:bg-indigo-50"
                    }`}
                  >
                    📋 Conciliación completa ({problems.length})
                  </button>
                </div>

                <button
                  type="button"
                  onClick={handlePrefillOptimal}
                  className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-extrabold text-indigo-950 ring-1 ring-indigo-300 transition hover:bg-indigo-100"
                >
                  <Sparkles className="h-3 w-3 text-amber-600" />
                  Pre-llenar óptima
                </button>
                <button
                  type="button"
                  onClick={() => handleOpenMbeDrawer(null)}
                  data-testid="open-mbe-escalation-drawer-btn"
                  className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-extrabold ring-1 transition ${
                    mergedExternalLines.length > 0 || (result.mus_dead_end_count ?? 0) > 0
                      ? "bg-indigo-800 text-white ring-indigo-700 hover:bg-indigo-900"
                      : "bg-white text-indigo-950 ring-indigo-300 hover:bg-indigo-50"
                  }`}
                >
                  <Compass className="h-3.5 w-3.5" />
                  Guías MBE / Pascal Clínico
                  {(mergedExternalLines.length > 0 || (result.mus_dead_end_count ?? 0) > 0) && (
                    <span className="rounded-full bg-amber-300 px-1.5 text-[10px] font-extrabold text-indigo-950">
                      {mergedExternalLines.length > 0
                        ? `${mergedExternalLines.length}L`
                        : `${result.mus_dead_end_count} callejón`}
                    </span>
                  )}
                </button>
                <button
                  type="button"
                  onClick={() => setContextDrawerOpen((v) => !v)}
                  className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-bold ring-1 transition ${
                    contextDrawerOpen || excludedCandidateInns.length > 0 || selectedDiseaseCodes.length > 0
                      ? "bg-teal-800 text-white ring-teal-700"
                      : "bg-white text-slate-700 ring-slate-300 hover:bg-slate-50"
                  }`}
                >
                  <Stethoscope className="h-3 w-3" />
                  Contexto / Excluir
                  {(excludedCandidateInns.length > 0 || selectedDiseaseCodes.length > 0) && (
                    <span className="rounded-full bg-amber-400 px-1.5 text-[10px] font-extrabold text-indigo-950">
                      {excludedCandidateInns.length + selectedDiseaseCodes.length}
                    </span>
                  )}
                </button>
                <div className="inline-flex rounded-lg bg-white p-0.5 ring-1 ring-indigo-200">
                  <button
                    type="button"
                    data-testid="optimizer-tab-problems"
                    onClick={() => setViewSurface("guided")}
                    className={`rounded-md px-2.5 py-1 text-[10.5px] font-extrabold transition ${
                      viewSurface === "guided" ? "bg-indigo-900 text-white" : "text-slate-700 hover:bg-indigo-50"
                    }`}
                  >
                    Problemas ({problems.length})
                  </button>
                  <button
                    type="button"
                    data-testid="optimizer-tab-graph"
                    onClick={() => {
                      setViewSurface("graph");
                      setStep1Expanded(true);
                    }}
                    className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-[10.5px] font-extrabold transition ${
                      viewSurface === "graph"
                        ? "bg-teal-800 text-white shadow-2xs"
                        : "text-teal-900 hover:bg-teal-50"
                    }`}
                  >
                    <GitBranch className="h-3 w-3" aria-hidden="true" />
                    Grafo
                  </button>
                  <button
                    type="button"
                    data-testid="optimizer-tab-per-drug"
                    onClick={() => setViewSurface("per_drug")}
                    className={`rounded-md px-2.5 py-1 text-[10.5px] font-extrabold transition ${
                      viewSurface === "per_drug" ? "bg-indigo-900 text-white" : "text-slate-700 hover:bg-indigo-50"
                    }`}
                  >
                    Por Fármaco ({result.drug_groups.length})
                  </button>
                </div>
              </div>
            </div>

            {/* 1-click problem jump pills (<=16 problems) OR compact priority filter bar (>16 problems) */}
            {clinicalLens === "full_reconciliation" && (
              problems.length <= 16 ? (
                <div className="flex flex-wrap items-center gap-1">
                  {problems.map((p) => {
                    const cov = coverageByProblemId[p.problem_id];
                    const kind = cov?.coverage_kind || "unassigned";
                    const pillCls =
                      kind === "resolved_by_direct_action" || kind === "auto_resolved_by_sibling_action"
                        ? "bg-emerald-100 text-emerald-950 ring-emerald-300"
                        : kind === "mitigated_by_protocol"
                          ? "bg-teal-100 text-teal-950 ring-teal-300"
                          : kind === "irreducible_anchor_monitoring"
                            ? "bg-amber-100 text-amber-950 ring-amber-300"
                            : "bg-rose-100 text-rose-950 ring-rose-300";
                    return (
                      <button
                        key={`jump:${p.problem_id}`}
                        type="button"
                        onClick={() => jumpToProblem(p.problem_id)}
                        title={`Problema ${p.problem_number}: ${p.title_es}`}
                        className={`rounded-md px-1.5 py-0.5 text-[10.5px] font-extrabold ring-1 transition hover:opacity-85 ${pillCls} ${
                          focusedProblemId === p.problem_id ? "ring-2 ring-indigo-700" : ""
                        }`}
                      >
                        P{p.problem_number}
                        {kind === "resolved_by_direct_action"
                          ? " ✓"
                          : kind === "auto_resolved_by_sibling_action"
                            ? " ⚡"
                            : kind === "irreducible_anchor_monitoring"
                              ? " 🛡️"
                              : kind === "mitigated_by_protocol"
                                ? " ◎"
                                : ""}
                      </button>
                    );
                  })}
                </div>
              ) : (
                <div className="flex flex-wrap items-center gap-1">
                  {(
                    [
                      { id: "direct_action", label: `Acción directa (${problemBuckets.directAction.length})` },
                      { id: "critical", label: `Críticos (${problemBuckets.criticalOnly.length})` },
                      { id: "auto_cascade", label: `Auto-resueltos ⚡ (${problemBuckets.autoCascade.length})` },
                      { id: "monitored", label: `Vigilancia 🛡️ (${problemBuckets.monitoredOnly.length})` },
                      { id: "all", label: `Todos (${problems.length})` },
                    ] as const
                  ).map((tab) => (
                    <button
                      key={`pfilter:${tab.id}`}
                      type="button"
                      onClick={() => {
                        setViewSurface("guided");
                        setProblemFilter(tab.id);
                      }}
                      className={`rounded-md px-2 py-0.5 text-[10.5px] font-extrabold ring-1 transition ${
                        problemFilter === tab.id
                          ? "bg-indigo-900 text-white ring-indigo-900"
                          : "bg-white text-slate-700 ring-slate-300 hover:bg-indigo-50"
                      }`}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>
              )
            )}
          </div>
        )}

        {/* Scrollable Modal Body */}
        <div className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-5">
          {/* Collapsible Context & Exclusions Drawer (also auto-shows active exclusions or persistent local formulary overlay) */}
          {(contextDrawerOpen ||
            excludedCandidateInns.length > 0 ||
            hasActiveLocalFormulary(localFormulary)) && (
            <div className="space-y-2.5 rounded-xl border border-teal-200 bg-teal-50/45 p-3">
              {contextDrawerOpen && (
                <div>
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
                  <div className="mt-2.5 border-t border-teal-200/70 pt-2">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                      <span className="font-extrabold text-indigo-950">
                        Escenarios clínicos de alto impacto (restricciones duras MBE · 0 % PHI):
                      </span>
                      {selectedConditionCodes.length > 0 && (
                        <button
                          type="button"
                          onClick={() => setSelectedConditionCodes([])}
                          className="text-[11px] font-bold text-indigo-800 underline hover:text-indigo-950"
                        >
                          Limpiar escenarios
                        </button>
                      )}
                    </div>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {CONDITION_QUICK_CHIPS.map((cc) => {
                        const active = effectiveConditionCodes.includes(cc.code);
                        return (
                          <button
                            key={cc.code}
                            type="button"
                            aria-pressed={active}
                            onClick={() => toggleConditionCode(cc.code)}
                            className={`rounded-full px-2.5 py-1 text-[11px] font-bold transition ${
                              active
                                ? "bg-indigo-800 text-white shadow-2xs"
                                : "bg-white text-indigo-950 ring-1 ring-indigo-200 hover:bg-indigo-50"
                            }`}
                          >
                            {active ? "✓ " : "+ "}
                            {cc.label}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                  {result && result.patient_state_tags_es.length > 0 && (
                    <div className="mt-2 flex flex-wrap items-center gap-1.5 border-t border-teal-200/70 pt-2 text-[11px]">
                      <span className="font-bold text-slate-700">Estado clínico considerado:</span>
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
              )}

              {excludedCandidateInns.length > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50/90 px-3 py-2 text-xs">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="inline-flex items-center gap-1 font-extrabold text-amber-950">
                      <Ban className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                      Excluidos ({excludedCandidateInns.length}):
                    </span>
                    {excludedCandidateInns.map((inn) => {
                      const serverMatch = result?.excluded_candidates?.find((x) => x.inn_en === inn);
                      const lbl = serverMatch?.display_es || excludedDisplayMap[inn] || inn;
                      return (
                        <button
                          key={inn}
                          type="button"
                          onClick={() => restoreCandidate(inn)}
                          title={`Volver a incluir ${lbl}`}
                          className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 text-[11px] font-extrabold text-amber-950 ring-1 ring-amber-400 hover:bg-amber-100"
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
                    className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 text-[11px] font-extrabold text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
                  >
                    <RotateCcw className="h-3 w-3" />
                    Restablecer
                  </button>
                </div>
              )}

              {/* Browser-persisted Institutional Stock & Local Formulary Overlay ("Mi petitorio local · 0 % PHI") */}
              {(contextDrawerOpen || hasActiveLocalFormulary(localFormulary)) && (() => {
                const freshness = getFormularyStockFreshness(localFormulary);
                return (
                  <div className="space-y-2 rounded-lg border border-sky-300 bg-sky-50/90 px-3 py-2 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="inline-flex items-center gap-1 font-extrabold text-sky-950">
                          🏥 {localFormulary.institutionLabelEs || "Mi petitorio local (0 % PHI)"}
                        </span>
                        {localFormulary.stockedInns.length > 0 && (
                          <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-extrabold text-emerald-950 ring-1 ring-emerald-300">
                            {localFormulary.stockedInns.length} en stock
                          </span>
                        )}
                        {localFormulary.preferredInns.length > 0 && (
                          <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-extrabold text-indigo-950 ring-1 ring-indigo-300">
                            {localFormulary.preferredInns.length} preferentes
                          </span>
                        )}
                        {localFormulary.unavailableInns.length > 0 && (
                          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-extrabold text-amber-950 ring-1 ring-amber-300">
                            {localFormulary.unavailableInns.length} agotados
                          </span>
                        )}
                        {freshness.status !== "unset" && (
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ring-1 ${
                              freshness.status === "stale"
                                ? "bg-rose-100 text-rose-950 ring-rose-300"
                                : freshness.status === "expiring"
                                  ? "bg-amber-100 text-amber-950 ring-amber-300"
                                  : "bg-white text-sky-900 ring-sky-300"
                            }`}
                          >
                            {freshness.labelEs}
                          </span>
                        )}
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <input
                          ref={formularyFileInputRef}
                          type="file"
                          accept=".json,application/json"
                          className="hidden"
                          onChange={(e) => {
                            const file = e.target.files?.[0];
                            e.target.value = "";
                            if (!file) return;
                            void file.text().then((txt) => {
                              try {
                                const imported = parseAndImportLocalFormularyJson(txt);
                                setLocalFormulary(imported);
                                setFormularyIoMessage(
                                  `Petitorio cargado: ${imported.institutionLabelEs || "Local"} (${imported.stockedInns.length} stock · ${imported.unavailableInns.length} agotados).`,
                                );
                              } catch (err) {
                                setFormularyIoMessage(
                                  err instanceof Error ? err.message : "No se pudo importar el JSON de petitorio.",
                                );
                              }
                            });
                          }}
                        />
                        {localFormulary.stockedInns.length > 0 && (
                          <button
                            type="button"
                            onClick={() =>
                              setLocalFormulary((prev) =>
                                setLocalFormularyStockMode(
                                  prev,
                                  prev.stockMode === "strict_arsenal_whitelist"
                                    ? "preferred_overlay"
                                    : "strict_arsenal_whitelist",
                                ),
                              )
                            }
                            title="Alterna entre priorizar stock institucional o marcar explícitamente todo lo fuera del arsenal (nunca debilita alertas ni filtros de seguridad)"
                            className={`rounded-lg px-2 py-1 text-[10px] font-extrabold ring-1 transition ${
                              localFormulary.stockMode === "strict_arsenal_whitelist"
                                ? "bg-sky-900 text-white ring-sky-900"
                                : "bg-white text-sky-950 ring-sky-300 hover:bg-sky-100"
                            }`}
                          >
                            {localFormulary.stockMode === "strict_arsenal_whitelist"
                              ? "Modo: Arsenal estricto"
                              : "Modo: Priorizar stock"}
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => formularyFileInputRef.current?.click()}
                          className="rounded-lg bg-white px-2 py-1 text-[10px] font-extrabold text-sky-950 ring-1 ring-sky-300 hover:bg-sky-100"
                        >
                          Importar stock JSON
                        </button>
                        {hasActiveLocalFormulary(localFormulary) && (
                          <>
                            <button
                              type="button"
                              onClick={() => {
                                const blob = new Blob([exportLocalFormularyJson(localFormulary)], {
                                  type: "application/json",
                                });
                                const url = URL.createObjectURL(blob);
                                const a = document.createElement("a");
                                a.href = url;
                                a.download = "petitorio_pascal_stock.json";
                                a.click();
                                URL.revokeObjectURL(url);
                                setFormularyIoMessage("Petitorio JSON exportado (0 % PHI).");
                              }}
                              className="rounded-lg bg-white px-2 py-1 text-[10px] font-extrabold text-sky-950 ring-1 ring-sky-300 hover:bg-sky-100"
                            >
                              Exportar JSON
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setLocalFormulary(clearLocalFormularyOverlay());
                                setFormularyIoMessage(null);
                              }}
                              className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 text-[10px] font-extrabold text-sky-950 ring-1 ring-sky-300 hover:bg-sky-100"
                            >
                              <RotateCcw className="h-3 w-3" />
                              Limpiar
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                    {formularyIoMessage && (
                      <p className="text-[11px] font-semibold text-sky-900">{formularyIoMessage}</p>
                    )}
                    {localFormulary.unavailableInns.length > 0 && (
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-[11px] font-bold text-sky-950">No disponibles aquí:</span>
                        {localFormulary.unavailableInns.slice(0, 20).map((inn) => (
                          <button
                            key={`ov:${inn}`}
                            type="button"
                            onClick={() => setLocalFormulary((prev) => removeDrugFromLocalOverlay(prev, inn))}
                            title={`Quitar ${inn} de no disponibles en mi centro`}
                            className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 text-[11px] font-extrabold text-sky-950 ring-1 ring-sky-400 hover:bg-sky-100"
                          >
                            <span className="line-through decoration-sky-700/70">
                              {excludedDisplayMap[inn] || inn}
                            </span>
                            <X className="h-3 w-3 text-sky-800" />
                          </button>
                        ))}
                        {localFormulary.unavailableInns.length > 20 && (
                          <span className="text-[10px] font-bold text-sky-800">
                            +{localFormulary.unavailableInns.length - 20} más
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                );
              })()}
            </div>
          )}

          {loading ? (
            <div className="flex flex-col items-center justify-center gap-2 py-14 text-sm font-semibold text-indigo-900">
              <Loader2 className="h-7 w-7 animate-spin text-indigo-700" />
              Analizando todos los conflictos, convergencia orgánica y verificando solución integral…
            </div>
          ) : errorMsg ? (
            <div className="rounded-xl border border-rose-300 bg-rose-50 p-4 text-xs font-semibold text-rose-950">
              {errorMsg}
            </div>
          ) : !result || (result.alert_drug_count === 0 && problems.length === 0) ? (
            <div className="flex items-center gap-3 rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-sm font-semibold text-emerald-950">
              <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-700" />
              <div>
                <div>{result?.headline_es || "Sin alertas mayores o moderadas que requieran reemplazo."}</div>
                <p className="mt-0.5 text-xs font-normal text-emerald-900">
                  El esquema actual no presenta conflictos activos de DDI, fenoconversión, alergias, PGx confirmado ni 4-Ejes que requieran ajuste.
                </p>
              </div>
            </div>
          ) : viewSurface === "guided" || viewSurface === "graph" ? (
            <>
              {/* DEDICATED GRAPH STAGE HEADER (when user opens the dedicated Grafo button) */}
              {viewSurface === "graph" && (
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-teal-200 bg-teal-50/75 px-4 py-2.5 text-xs text-teal-950">
                  <div className="flex items-center gap-2 font-extrabold">
                    <GitBranch className="h-4 w-4 text-teal-800" aria-hidden="true" />
                    <span>Vista dedicada · Grafo de Conflictos, Convergencia Orgánica y Fármacos Ancla</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setViewSurface("guided")}
                    className="inline-flex items-center gap-1 rounded-lg bg-indigo-900 px-3 py-1 text-[11px] font-extrabold text-white shadow-2xs hover:bg-indigo-950"
                  >
                    ← Volver a Problemas ({problems.length})
                  </button>
                </div>
              )}

              {/* CIMA AEMPS Live Supply Shortage Banner (Spain psum · Ola 3) */}
              {viewSurface === "guided" && (result.cima_shortage_warnings_es?.length ?? 0) > 0 && (
                <section
                  aria-label="Alertas activas de desabastecimiento CIMA"
                  className="rounded-2xl border border-amber-400 bg-amber-50/90 px-3.5 py-2.5 text-xs text-amber-950"
                >
                  <div className="flex items-center gap-1.5 font-extrabold text-amber-950">
                    <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                    Desabastecimiento activo detectado en CIMA AEMPS (psum)
                  </div>
                  <ul className="mt-1 list-disc space-y-0.5 pl-5 text-[11px] font-semibold">
                    {(result.cima_shortage_warnings_es || []).map((w, idx) => (
                      <li key={`cima-sh:${idx}`}>{w}</li>
                    ))}
                  </ul>
                </section>
              )}

              {/* PIEZA A (Ola 2): Active Value-of-Information (VoI) Non-Blocking Clarification Band (max 2 prompts, 0% PHI) */}
              {viewSurface === "guided" && !voiDismissed && (result.disambiguation_prompts?.length ?? 0) > 0 && (
                <section
                  aria-label="Aclaración rápida de indicación clínica"
                  className="rounded-2xl border border-amber-300 bg-amber-50/90 p-3.5 shadow-2xs"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="flex items-start gap-2">
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                      <div>
                        <h3 className="text-xs font-extrabold text-amber-950">
                          Aclaración rápida de contexto clínico (opcional · cambia restricciones de guía)
                        </h3>
                        <p className="text-[11px] font-medium text-amber-900">
                          Selecciona 1 chip si conoces la indicación para recalcular al instante; si prefieres continuar sin especificar, se mantiene la postura conservadora de seguridad.
                        </p>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => setVoiDismissed(true)}
                      className="rounded-lg bg-white px-2.5 py-1 text-[11px] font-bold text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
                    >
                      Continuar sin especificar
                    </button>
                  </div>
                  <div className="mt-2.5 space-y-2">
                    {(result.disambiguation_prompts || []).map((pr) => (
                      <div
                        key={pr.prompt_id}
                        className="rounded-xl border border-amber-200/90 bg-white/95 p-2.5"
                      >
                        <div className="flex flex-wrap items-center gap-1.5 text-xs font-bold text-slate-900">
                          <span>{pr.question_es}</span>
                          {pr.has_hard_constraint_divergence && (
                            <span className="rounded bg-rose-100 px-1.5 py-0.5 text-[10px] font-extrabold text-rose-900">
                              Cambia contraindicación dura
                            </span>
                          )}
                        </div>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {pr.choices.map((ch) => (
                            <button
                              key={ch.choice_id}
                              type="button"
                              onClick={() => {
                                setSelectedConditionCodes((prev) =>
                                  prev.includes(ch.condition_id) ? prev : [...prev, ch.condition_id].slice(0, 12),
                                );
                              }}
                              title={ch.impact_hint_es}
                              className="inline-flex flex-col items-start rounded-lg border border-indigo-200 bg-indigo-50/60 px-2.5 py-1.5 text-left transition hover:border-indigo-400 hover:bg-indigo-100"
                            >
                              <span className="text-[11px] font-extrabold text-indigo-950">
                                {ch.label_es}
                              </span>
                              <span className="text-[10px] font-medium text-slate-600">
                                {ch.impact_hint_es}
                              </span>
                            </button>
                          ))}
                        </div>
                        <p className="mt-1.5 text-[10.5px] font-medium text-slate-600">
                          {pr.minimax_default_note_es}
                        </p>
                      </div>
                    ))}
                  </div>
                </section>
              )}

              {/* CAPA DE ESCALADA MBE / PASCAL CLÍNICO (Ola 3 · v2.57.0 · Ortogonal a BAP-Rx y Pirámide I-IV) */}
              {viewSurface === "guided" && result.mbe_escalation_layer?.activated && (
                <section
                  aria-label="Capa de Escalada por Guías MBE y Pascal Clínico"
                  data-testid="mbe-escalation-layer-banner"
                  className="flex flex-wrap items-center justify-between gap-2.5 rounded-2xl border border-indigo-300 bg-gradient-to-r from-indigo-50/90 via-white to-teal-50/70 px-4 py-2.5 shadow-2xs"
                >
                  <div className="flex items-start gap-2.5">
                    <Compass className="mt-0.5 h-4 w-4 shrink-0 text-indigo-800" aria-hidden="true" />
                    <div className="space-y-0.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-xs font-extrabold text-indigo-950">
                          Capa de Escalada MBE / Pascal Clínico
                        </span>
                        {result.mbe_escalation_layer.external_bridge_lines_promoted_to_graph > 0 && (
                          <span className="rounded-full bg-indigo-900 px-2 py-0.5 text-[10px] font-extrabold text-white">
                            {result.mbe_escalation_layer.external_bridge_lines_promoted_to_graph} línea(s) de Pascal Clínico en Grafo
                          </span>
                        )}
                        {result.mbe_escalation_layer.internal_mbe_escalations_promoted > 0 && (
                          <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-extrabold text-teal-950">
                            {result.mbe_escalation_layer.internal_mbe_escalations_promoted} escalada(s) MBE 2.ª–3.ª línea
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] font-medium text-slate-700">
                        {result.mbe_escalation_layer.headline_es}
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleOpenMbeDrawer(null)}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-indigo-800 px-3 py-1.5 text-[11px] font-extrabold text-white shadow-2xs hover:bg-indigo-900"
                  >
                    <Compass className="h-3.5 w-3.5" />
                    Explorar 32 Guías MBE / Clínico
                  </button>
                </section>
              )}

              {/* PIEZA B (Ola 2): Level-1 Joint Disease-Line Portfolio Panel (AND/OR Multi-Drug + 34-Country Access + 5D Pareto) */}
              {viewSurface === "guided" && result.portfolio_optimization && result.portfolio_optimization.portfolios.length > 0 && (
                <section
                  aria-label="Portafolio conjunto de líneas terapéuticas MBE"
                  className="rounded-2xl border border-teal-300 bg-teal-50/45 shadow-2xs"
                >
                  <div
                    role="button"
                    tabIndex={0}
                    onClick={() => setPortfolioOpen((v) => !v)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") setPortfolioOpen((v) => !v);
                    }}
                    className="flex cursor-pointer flex-wrap items-center justify-between gap-2 rounded-t-2xl bg-teal-900/5 px-4 py-2.5"
                  >
                    <div className="flex items-center gap-2">
                      <Layers className="h-4 w-4 text-teal-800" aria-hidden="true" />
                      <div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <h3 className="text-xs font-extrabold text-teal-950">
                            Nivel 1 · Portafolio Conjunto de Líneas Terapéuticas MBE (Pareto 5D)
                          </h3>
                          <span className="rounded-full bg-teal-800 px-2 py-0.5 text-[10px] font-extrabold text-white">
                            {result.portfolio_optimization.portfolios.length} opción(es) · {result.portfolio_optimization.country_iso2}
                          </span>
                          <span className="rounded bg-white px-1.5 py-0.5 text-[10px] font-bold text-teal-900 ring-1 ring-teal-200">
                            {result.portfolio_optimization.solver_runtime_ms.toFixed(0)} ms
                          </span>
                          {(result.portfolio_optimization.external_lines_evaluated_count ?? 0) > 0 && (
                            <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-extrabold text-indigo-950 ring-1 ring-indigo-300">
                              +{result.portfolio_optimization.external_lines_evaluated_count} línea(s) Pascal Clínico v2.3
                            </span>
                          )}
                        </div>
                        <p className="text-[11px] font-medium text-teal-900">
                          Optimiza esquemas completos por enfermedad (incl. transiciones multi-fármaco y acceso en {result.portfolio_optimization.country_formulary_short}) · Referencia bibliográfica No-SaMD.
                        </p>
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200">
                      {portfolioOpen ? (
                        <>
                          Ocultar <ChevronUp className="h-3.5 w-3.5" />
                        </>
                      ) : (
                        <>
                          Ver portafolios <ChevronDown className="h-3.5 w-3.5" />
                        </>
                      )}
                    </span>
                  </div>
                  {portfolioOpen && (
                    <div className="space-y-2.5 p-3.5">
                      {result.portfolio_optimization.minimax_safe_note_es && (
                        <div className="rounded-lg border border-amber-200 bg-amber-50/80 px-2.5 py-1.5 text-[11px] font-semibold text-amber-950">
                          🛡️ {result.portfolio_optimization.minimax_safe_note_es}
                        </div>
                      )}
                      {result.portfolio_optimization.portfolios.map((pf) => (
                        <div
                          key={pf.portfolio_id}
                          className="rounded-xl border border-teal-200 bg-white p-3 shadow-2xs"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="rounded-md bg-emerald-800 px-2 py-0.5 text-[10.5px] font-extrabold text-white">
                                {pf.rank_label_es}
                              </span>
                              <span className="rounded-md bg-teal-100 px-2 py-0.5 text-[10.5px] font-extrabold text-teal-950">
                                −{pf.risk_reduction_pct} % carga de riesgo ({pf.alerts_before.major_ddi}→{pf.alerts_after.major_ddi} DDI mayor)
                              </span>
                              <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700">
                                {pf.epistemic_layer === "E1_DIRECT"
                                  ? "E1 · Guía Directa"
                                  : pf.epistemic_layer === "E3_EXPLORATORY"
                                    ? "E3 · Exploratoria"
                                    : "E2 · Mecanística"}
                              </span>
                            </div>
                            <span className="text-[10.5px] font-bold text-teal-900">
                              🏥 {pf.local_access_summary_es}
                            </span>
                          </div>
                          <div className="mt-2 space-y-1.5">
                            {pf.transitions.map((tr) => (
                              <div
                                key={`${pf.portfolio_id}:${tr.line_id}`}
                                className="rounded-lg bg-slate-50/90 px-2.5 py-1.5 text-[11px]"
                              >
                                <div className="flex flex-wrap items-center gap-1.5 font-extrabold text-slate-900">
                                  <span className="rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] text-indigo-950">
                                    {tr.line_tier}
                                  </span>
                                  <span>{tr.condition_label_es}:</span>
                                  <span className="text-teal-900">{tr.line_label_es}</span>
                                </div>
                                <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[10.5px] text-slate-700">
                                  <span className="font-semibold">
                                    {tr.from_display_es.join(" + ")} → {tr.to_display_es.join(" + ")}
                                  </span>
                                  <span className="text-slate-400">·</span>
                                  <span className="font-medium text-slate-600">{tr.guideline_citation_es}</span>
                                </div>
                                {tr.monitoring_thresholds_es.length > 0 && (
                                  <div className="mt-0.5 text-[10px] font-medium text-teal-950">
                                    🧪 {tr.monitoring_thresholds_es[0]}
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2 text-[10.5px] text-slate-600">
                            <div className="space-y-0.5">
                              <span>
                                <strong className="text-slate-800">Esquema resultante:</strong>{" "}
                                {pf.resulting_regimen_display_es.join(" + ")}
                              </span>
                              {pf.pleiotropic_shared_inns_en.length > 0 && (
                                <div>
                                  <span className="rounded bg-emerald-50 px-1.5 py-0.5 font-bold text-emerald-900">
                                    Cobertura pleiotrópica: {pf.pleiotropic_shared_inns_en.join(", ")}
                                  </span>
                                </div>
                              )}
                            </div>
                            <button
                              type="button"
                              onClick={() => {
                                const synthLines: ExternalConditionAlternativeLineInput[] = pf.transitions
                                  .filter((tr) => tr.transition_kind !== "keep_line" && tr.to_inns_en.length > 0)
                                  .map((tr) => ({
                                    line_id: `pf_sim_${tr.line_id}`.slice(0, 64),
                                    line_tier: tr.line_tier,
                                    line_label_es: tr.line_label_es.slice(0, 160),
                                    required_inns_en: tr.to_inns_en.slice(0, 6),
                                    replaces_inns_en: tr.from_inns_en.slice(0, 8),
                                    guideline_citation_es: tr.guideline_citation_es.slice(0, 160),
                                    evidence_grade_es: tr.evidence_grade_es.slice(0, 80),
                                    is_enabler_addon: tr.transition_kind === "add_enabler",
                                    monitoring_thresholds_es: tr.monitoring_thresholds_es.slice(0, 4),
                                  }));
                                if (synthLines.length > 0) {
                                  handleImportPascalDxLines(synthLines, []);
                                }
                              }}
                              className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-teal-800 px-2.5 py-1.5 text-[10.5px] font-extrabold text-white shadow-2xs hover:bg-teal-900"
                            >
                              ⚡ Simular línea en Grafo
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              )}

              {/* STEP 1 (Dedicated Graph Tab): EXPLAIN WHAT COLLIDES & HOW TO READ THE 2-LENS GRAPH */}
              {viewSurface === "graph" && (
              <section className="rounded-2xl border border-indigo-200 bg-white shadow-2xs">
                <div
                  role="button"
                  tabIndex={0}
                  onClick={() => setStep1Expanded((v) => !v)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") setStep1Expanded((v) => !v);
                  }}
                  className="flex cursor-pointer flex-wrap items-center justify-between gap-2 bg-slate-50/90 px-4 py-3 rounded-t-2xl"
                >
                  <div className="flex items-center gap-2">
                    <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-indigo-900 text-xs font-extrabold text-white">
                      1
                    </span>
                    <div>
                      <h3 className="text-xs font-extrabold text-indigo-950 sm:text-sm">
                        Qué está en conflicto y cómo leer el Grafo
                      </h3>
                      {result.graph_explanation && (
                        <p className="text-[11px] font-semibold text-slate-600">
                          {result.graph_explanation.headline_es}
                        </p>
                      )}
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-bold text-indigo-900 ring-1 ring-indigo-200">
                    {step1Expanded ? (
                      <>
                        Contraer mapa <ChevronUp className="h-3.5 w-3.5" />
                      </>
                    ) : (
                      <>
                        Mostrar Grafo y explicación <ChevronDown className="h-3.5 w-3.5" />
                      </>
                    )}
                  </span>
                </div>

                {step1Expanded && (
                  <div className="space-y-3 border-t border-indigo-100 p-4">
                    {/* Explicit Explanation Cards (Topology, Hub, Protected Anchor, Organ Vulnerability Guardrail) */}
                    {result.graph_explanation && (
                      <div className="space-y-2">
                        <p className="text-xs leading-relaxed text-slate-700">
                          {result.graph_explanation.topology_summary_es}
                        </p>
                        <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
                          {result.graph_explanation.hub_leverage_explanation_es && (
                            <div className="rounded-xl border border-indigo-200 bg-indigo-50/60 p-2.5 text-[11px] text-indigo-950">
                              <div className="font-extrabold">🎯 Nodo Hub (máximo impacto)</div>
                              <p className="mt-0.5 leading-snug text-slate-700">
                                {result.graph_explanation.hub_leverage_explanation_es}
                              </p>
                            </div>
                          )}
                          {(result.graph_explanation.anchor_protection_explanation_es ||
                            result.drug_groups.some((g) => g.anchor_protection_tier === "protected_anchor")) && (
                            <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-2.5 text-[11px] text-amber-950 space-y-1.5">
                              <div className="flex flex-wrap items-center justify-between gap-1 font-extrabold">
                                <span>🔒 Fármacos ancla protegidos y evidencia</span>
                                {clinicianAnchorInns.length > 0 && (
                                  <span className="rounded-full bg-indigo-900 px-2 py-0.5 text-[9.5px] font-bold text-white">
                                    +{clinicianAnchorInns.length} del médico
                                  </span>
                                )}
                              </div>
                              <div className="space-y-1.5">
                                {result.drug_groups
                                  .filter((g) => g.anchor_protection_tier === "protected_anchor")
                                  .map((ag) => (
                                    <div
                                      key={`anch-ev:${ag.drug_inn_en}`}
                                      className="rounded-lg border border-amber-200/80 bg-white/90 px-2 py-1.5 text-[10.5px]"
                                    >
                                      <div className="flex flex-wrap items-center gap-1">
                                        <span className="font-extrabold text-slate-950">{ag.drug_inn_es}</span>
                                        <span
                                          className={`rounded-full px-1.5 py-0.5 text-[9px] font-extrabold ${
                                            ag.anchor_source === "clinician_locked"
                                              ? "bg-indigo-100 text-indigo-950"
                                              : ag.anchor_source === "both"
                                                ? "bg-violet-100 text-violet-950"
                                                : "bg-amber-100 text-amber-950"
                                          }`}
                                        >
                                          {ag.anchor_source === "clinician_locked"
                                            ? "📌 Anclado por médico"
                                            : ag.anchor_source === "both"
                                              ? "🔒 Pascal + Médico"
                                              : "🔒 Ancla Pascal · Nivel I"}
                                        </span>
                                      </div>
                                      <p className="mt-0.5 leading-snug text-slate-700">
                                        {ag.anchor_evidence_rationale_es || ag.anchor_protection_note_es}
                                      </p>
                                      {ag.anchor_evidence_citation_es && (
                                        <p className="mt-0.5 text-[9.5px] font-bold text-teal-900">
                                          Evidencia: {ag.anchor_evidence_citation_es}
                                        </p>
                                      )}
                                    </div>
                                  ))}
                              </div>
                            </div>
                          )}
                          {result.graph_explanation.organ_vulnerability_guardrail_es && (
                            <div className="rounded-xl border border-rose-200 bg-rose-50/60 p-2.5 text-[11px] text-rose-950">
                              <div className="font-extrabold">🛡️ Guardrail de órganos vulnerables</div>
                              <p className="mt-0.5 leading-snug text-slate-700">
                                {result.graph_explanation.organ_vulnerability_guardrail_es}
                              </p>
                            </div>
                          )}
                        </div>
                      </div>
                    )}

                    {/* Clinician Anchor Control Bar: 1-click lock key drugs & re-solve Conflict Graph */}
                    {result.drug_groups.length > 0 && (
                      <div className="rounded-xl border border-indigo-200/80 bg-indigo-50/40 px-3 py-2 text-[11px] space-y-1.5">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="inline-flex items-center gap-1.5 font-extrabold text-indigo-950">
                            <Pin className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                            Anclar medicamentos clave del paciente (1 clic re-analiza el grafo alrededor de tus anclas):
                          </span>
                          {clinicianAnchorInns.length > 0 && (
                            <button
                              type="button"
                              onClick={() => setClinicianAnchorInns([])}
                              className="rounded-md bg-white px-2 py-0.5 text-[10px] font-extrabold text-indigo-900 ring-1 ring-indigo-300 hover:bg-indigo-100"
                            >
                              Quitar anclas manuales ({clinicianAnchorInns.length})
                            </button>
                          )}
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {(result.conflict_graph?.nodes.filter((n) => n.node_kind === "drug" && n.inn_en) || []).map(
                            (dn) => {
                              const inn = dn.inn_en!;
                              const isManual = clinicianAnchorInns.includes(inn);
                              const isPascal =
                                dn.anchor_source === "pascal_guideline" || dn.anchor_source === "both";
                              return (
                                <button
                                  key={`pin-btn:${inn}`}
                                  type="button"
                                  onClick={() => toggleClinicianAnchor(inn)}
                                  title={
                                    isManual
                                      ? `Quitar anclaje manual sobre ${dn.label_es} y re-analizar`
                                      : isPascal
                                        ? `${dn.anchor_evidence_rationale_es || "Anclado por Pascal"} [${dn.anchor_evidence_citation_es || "Guías MBE"}] — Clic para confirmar también como ancla del médico`
                                        : `Anclar ${dn.label_es} como medicamento clave y re-analizar el grafo protegiéndolo`
                                  }
                                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[10.5px] font-extrabold transition ${
                                    isManual
                                      ? "bg-indigo-900 text-white shadow-2xs ring-1 ring-indigo-900 hover:bg-indigo-950"
                                      : isPascal
                                        ? "bg-amber-100 text-amber-950 ring-1 ring-amber-400 hover:bg-amber-200/80"
                                        : "bg-white text-slate-800 ring-1 ring-slate-300 hover:border-indigo-400 hover:bg-indigo-50"
                                  }`}
                                >
                                  {isManual ? (
                                    <Pin className="h-3 w-3 text-amber-300" aria-hidden="true" />
                                  ) : isPascal ? (
                                    <Lock className="h-3 w-3 text-amber-800" aria-hidden="true" />
                                  ) : (
                                    <Pin className="h-3 w-3 text-slate-400" aria-hidden="true" />
                                  )}
                                  <span>{dn.label_es}</span>
                                  {isManual ? (
                                    <span className="text-[9.5px] text-amber-200">· Anclado ×</span>
                                  ) : isPascal ? (
                                    <span className="text-[9px] text-amber-900">· Pascal</span>
                                  ) : null}
                                </button>
                              );
                            },
                          )}
                        </div>
                      </div>
                    )}

                    {/* 2-Lens Segmented Switch + Domain Spotlight Pills */}
                    {(result.conflict_graph || result.organ_load_before) && (
                      <div className="space-y-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="inline-flex rounded-xl bg-slate-100 p-1 ring-1 ring-slate-200">
                            {result.conflict_graph && (
                              <button
                                type="button"
                                onClick={() => setGraphLens("conflicts")}
                                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-extrabold transition ${
                                  graphLens === "conflicts"
                                    ? "bg-indigo-900 text-white shadow-2xs"
                                    : "text-slate-700 hover:bg-white"
                                }`}
                              >
                                <GitBranch className="h-3.5 w-3.5" />
                                Conflictos y Rutas
                              </button>
                            )}
                            {result.organ_load_before && (
                              <button
                                type="button"
                                onClick={() => setGraphLens("organs")}
                                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-extrabold transition ${
                                  graphLens === "organs" || !result.conflict_graph
                                    ? "bg-teal-800 text-white shadow-2xs"
                                    : "text-slate-700 hover:bg-white"
                                }`}
                              >
                                <Activity className="h-3.5 w-3.5" />
                                Convergencia Orgánica (Antes → Después)
                              </button>
                            )}
                          </div>

                          {/* Therapeutic Domain Filter Chips for Lens 1 */}
                          {graphLens === "conflicts" &&
                            result.conflict_graph?.therapeutic_domains &&
                            result.conflict_graph.therapeutic_domains.length > 1 && (
                              <div className="flex flex-wrap items-center gap-1">
                                <span className="text-[10px] font-bold text-slate-500">Dominios:</span>
                                {result.conflict_graph.therapeutic_domains.map((dom) => {
                                  const isAct = activeDomainFilter === dom.domain_id;
                                  const hex = DOMAIN_HEX[dom.color_token] || "#475569";
                                  return (
                                    <button
                                      key={dom.domain_id}
                                      type="button"
                                      onClick={() =>
                                        setActiveDomainFilter(isAct ? null : dom.domain_id)
                                      }
                                      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-bold ring-1 transition ${
                                        isAct
                                          ? "bg-slate-900 text-white ring-slate-900"
                                          : "bg-white text-slate-700 ring-slate-200 hover:bg-slate-50"
                                      }`}
                                    >
                                      <span
                                        className="inline-block h-2 w-2 rounded-full"
                                        style={{ backgroundColor: hex }}
                                      />
                                      {dom.label_es} ({dom.drug_inns_en.length})
                                    </button>
                                  );
                                })}
                              </div>
                            )}
                        </div>

                        {/* Active SVG Lens */}
                        {graphLens === "conflicts" && result.conflict_graph ? (
                          <ConflictGraphSvg
                            nodes={result.conflict_graph.nodes}
                            edges={result.conflict_graph.edges}
                            resolvedEdgeIds={resolvedEdgeSet}
                            monitoredEdgeIds={monitoredEdgeSet}
                            selectedDrugInn={selectedDrugInn}
                            activeDomainFilter={activeDomainFilter}
                            focusedProblemId={focusedProblemId}
                            onSelectDrug={(inn) => {
                              setSelectedDrugInn(inn);
                              const linked = problems.find((p) => p.involved_drug_inns_en.includes(inn));
                              if (linked) jumpToProblem(linked.problem_id);
                              else setViewSurface("per_drug");
                            }}
                            onSelectProblem={jumpToProblem}
                          />
                        ) : result.organ_load_before ? (
                          <OrganConvergenceBipartiteSvg
                            organBefore={result.organ_load_before}
                            organAfter={verifiedBundle?.organ_load_after || null}
                            drugNodes={(result.conflict_graph?.nodes || []).filter((n) => n.node_kind === "drug")}
                            activeOrganId={activeOrganId}
                            onSelectOrgan={setActiveOrganId}
                          />
                        ) : null}

                        {/* Persistent Before -> After Organ Delta Strip */}
                        {verifiedBundle && verifiedBundle.organ_shifts.length > 0 && (
                          <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50/90 px-3 py-2 text-[11px]">
                            <span className="inline-flex items-center gap-1 font-extrabold text-slate-800">
                              <Layers className="h-3.5 w-3.5 text-teal-700" />
                              Impacto orgánico de tu selección:
                            </span>
                            {verifiedBundle.organ_shifts.map((sh) => {
                              const cls =
                                sh.direction === "improved"
                                  ? "bg-emerald-100 text-emerald-950 ring-emerald-300"
                                  : sh.direction === "worsened"
                                    ? "bg-rose-100 text-rose-950 ring-rose-300"
                                    : sh.direction === "tradeoff_caution"
                                      ? "bg-amber-100 text-amber-950 ring-amber-300"
                                      : "bg-white text-slate-700 ring-slate-200";
                              return (
                                <span
                                  key={sh.organ_id}
                                  className={`rounded-full px-2 py-0.5 text-[10.5px] font-bold ring-1 ${cls}`}
                                  title={sh.summary_es}
                                >
                                  {sh.direction === "improved"
                                    ? "↓ "
                                    : sh.direction === "worsened" || sh.direction === "tradeoff_caution"
                                      ? "↑ "
                                      : ""}
                                  {sh.summary_es}
                                </span>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Optional Quick Preset Paths Drawer */}
                    {result.conflict_graph && result.conflict_graph.optimal_paths.length > 0 && (
                      <div className="border-t border-slate-100 pt-2">
                        <button
                          type="button"
                          onClick={() => setQuickPathsOpen((v) => !v)}
                          className="inline-flex items-center gap-1.5 text-[11px] font-bold text-indigo-800 hover:underline"
                        >
                          {quickPathsOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                          Ver atajos de rutas clásicas del grafo ({result.conflict_graph.optimal_paths.length})
                        </button>
                        {quickPathsOpen && (
                          <div className="mt-2 grid grid-cols-1 gap-2.5 md:grid-cols-3">
                            {result.conflict_graph.optimal_paths.map((path) => (
                              <div
                                key={path.path_id}
                                className="flex flex-col justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50/60 p-3 text-xs"
                              >
                                <div className="space-y-1">
                                  <div className="flex items-center justify-between gap-1">
                                    <span className="rounded-full bg-indigo-800 px-2 py-0.5 text-[10px] font-extrabold text-white">
                                      −{path.risk_reduction_pct} % riesgo
                                    </span>
                                    <span className="text-[10px] font-bold text-slate-600">
                                      {path.changes_count} paso(s)
                                    </span>
                                  </div>
                                  <div className="font-extrabold text-slate-900">{path.title_es}</div>
                                  <p className="text-[11px] text-slate-600">{path.rationale_es}</p>
                                </div>
                                <button
                                  type="button"
                                  onClick={() => onApplyGraphPath(path, false)}
                                  className="rounded-lg bg-indigo-900 px-2.5 py-1.5 text-[11px] font-extrabold text-white hover:bg-indigo-950"
                                >
                                  Aplicar esta ruta al Plan
                                </button>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </section>
              )}

              {/* LIVE VERIFICATION ERROR BANNER (Zero silent HTTP 422 / network failures!) */}
              {verifyErrorMsg && (
                <div
                  role="alert"
                  className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border-2 border-rose-500 bg-rose-50 p-3.5 text-xs text-rose-950"
                >
                  <div className="flex items-start gap-2 min-w-0 flex-1">
                    <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" />
                    <div className="space-y-0.5">
                      <div className="font-extrabold text-rose-950">
                        No se pudo verificar tu combinación personalizada en vivo
                      </div>
                      <p className="text-[11px]">{verifyErrorMsg}</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                    <button
                      type="button"
                      onClick={() => setVerifyRetryTick((t) => t + 1)}
                      className="rounded-lg bg-rose-800 px-3 py-1.5 text-[11px] font-extrabold text-white hover:bg-rose-900"
                    >
                      Reintentar verificación
                    </button>
                    <button
                      type="button"
                      onClick={handlePrefillOptimal}
                      className="rounded-lg bg-white px-2.5 py-1.5 text-[11px] font-extrabold text-rose-950 ring-1 ring-rose-300 hover:bg-rose-100"
                    >
                      Restablecer óptima
                    </button>
                  </div>
                </div>
              )}

              {/* PATHOLOGY ABANDONMENT SAFETY GUARDRAIL + MANDATORY EXPLICIT CONFIRMATION */}
              {hasPathologyAbandonment && verifiedBundle && (
                <div
                  role="alert"
                  className="space-y-2 rounded-2xl border-2 border-rose-600 bg-rose-50 p-3.5 text-xs text-rose-950"
                >
                  <div className="flex items-center gap-2 font-extrabold text-rose-950">
                    <AlertOctagon className="h-4 w-4 shrink-0 text-rose-700" />
                    Alerta crítica de cobertura terapéutica — posible abandono de patología activa
                  </div>
                  <ul className="list-disc space-y-1 pl-5 text-[11px] font-semibold">
                    {(verifiedBundle.abandoned_pathology_warnings_es &&
                    verifiedBundle.abandoned_pathology_warnings_es.length > 0
                      ? verifiedBundle.abandoned_pathology_warnings_es
                      : ["La combinación elegida deja al menos una patología esencial sin cobertura terapéutica activa."]
                    ).map((w, idx) => (
                      <li key={`aband:${idx}`}>{w}</li>
                    ))}
                  </ul>
                  <label className="flex cursor-pointer items-start gap-2 rounded-xl border border-rose-300 bg-white px-3 py-2 text-[11px] font-extrabold text-rose-950">
                    <input
                      type="checkbox"
                      checked={abandonmentAcknowledged}
                      onChange={(e) => setAbandonmentAcknowledged(e.target.checked)}
                      className="mt-0.5 h-4 w-4 accent-rose-700"
                    />
                    <span>
                      He verificado el riesgo de abandono terapéutico y confirmaré la cobertura alternativa con el médico tratante antes de suspender o pausar.
                    </span>
                  </label>
                </div>
              )}

              {/* LIVE CROSS-CANDIDATE CLASH WARNING BANNER + 1-CLICK AUTO-REPAIR */}
              {verifiedBundle && verifiedBundle.cross_candidate_clashes.length > 0 && (
                <div
                  role="alert"
                  className="space-y-2 rounded-2xl border-2 border-rose-400 bg-rose-50/90 p-3.5 text-xs text-rose-950"
                >
                  <div className="flex items-center gap-2 font-extrabold text-rose-900">
                    <AlertOctagon className="h-4 w-4 shrink-0 text-rose-700" />
                    Choque cruzado entre las alternativas elegidas ({verifiedBundle.cross_candidate_clashes.length}):
                  </div>
                  {verifiedBundle.cross_candidate_clashes.map((clash) => (
                    <div
                      key={clash.clash_id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-white px-3 py-2"
                    >
                      <div className="min-w-0 flex-1 space-y-0.5">
                        <div className="font-extrabold text-rose-950">{clash.title_es}</div>
                        <p className="text-[11px] text-slate-700">{clash.explanation_es}</p>
                        {clash.suggested_repair_summary_es && (
                          <p className="text-[10.5px] font-bold text-indigo-900">
                            Reparación sugerida: {clash.suggested_repair_summary_es}
                          </p>
                        )}
                      </div>
                      {clash.suggested_repair_problem_id && clash.suggested_repair_option_ids.length > 0 && (
                        <button
                          type="button"
                          onClick={() =>
                            handleSelectProblemOption(
                              clash.suggested_repair_problem_id!,
                              clash.suggested_repair_option_ids[0],
                            )
                          }
                          className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-rose-800 px-3 py-1.5 text-[11px] font-extrabold text-white hover:bg-rose-900"
                        >
                          <Wrench className="h-3.5 w-3.5" />
                          Reparar automáticamente
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {/* OPTIONAL REDUNDANT-SELECTION SIMPLIFICATION HINT */}
              {verifiedBundle && verifiedBundle.redundant_selection_hints.length > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-sky-200 bg-sky-50/80 px-3.5 py-2 text-[11px] text-sky-950">
                  <div className="min-w-0 flex-1">
                    <strong>Paso redundante detectado:</strong> {verifiedBundle.redundant_selection_hints[0].message_es}
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      handleClearProblemOption(verifiedBundle.redundant_selection_hints[0].problem_id)
                    }
                    className="rounded-lg bg-white px-2.5 py-1 font-extrabold text-sky-900 ring-1 ring-sky-300 hover:bg-sky-100"
                  >
                    Simplificar (quitar redundante)
                  </button>
                </div>
              )}

              {/* STEP 2: SELECTABLE & EXPANDABLE PROBLEM-BY-PROBLEM CARDS (1..N · Zero Scroll Fatigue) */}
              {viewSurface === "guided" && (
              <section className="space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-indigo-900 text-xs font-extrabold text-white">
                      2
                    </span>
                    <div>
                      <h3 className="text-xs font-extrabold text-indigo-950 sm:text-sm">
                        Selecciona un problema para desplegar (
                        {isDenseProblems && visibleProblems.length !== problems.length
                          ? `mostrando ${visibleProblems.length} de ${problems.length}`
                          : `${problems.length} conflicto${problems.length === 1 ? "" : "s"} activo${problems.length === 1 ? "" : "s"}`}
                        )
                      </h3>
                      <p className="text-[10.5px] font-medium text-slate-600">
                        Toca cualquier problema de la lista o las píldoras P1–P{problems.length} para abrir solo ese conflicto sin perderte haciendo scroll.
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => {
                        setViewSurface("graph");
                        setStep1Expanded(true);
                      }}
                      className="inline-flex items-center gap-1 rounded-lg bg-teal-50 px-2.5 py-1 text-[10.5px] font-extrabold text-teal-900 ring-1 ring-teal-300 transition hover:bg-teal-100"
                    >
                      <GitBranch className="h-3 w-3" aria-hidden="true" />
                      Ver Grafo y Anclas
                    </button>
                    {visibleProblems.length > 1 && (
                      <div className="inline-flex rounded-lg bg-slate-100 p-0.5 ring-1 ring-slate-200">
                        <button
                          type="button"
                          onClick={() => {
                            setMobileSingleCardMode(false);
                            setExpandAllProblems(false);
                            const keepPid = focusedProblemId || visibleProblems[0]?.problem_id;
                            if (keepPid) setExpandedProblemIds({ [keepPid]: true });
                          }}
                          className={`rounded-md px-2 py-0.5 text-[10.5px] font-extrabold transition ${
                            !expandAllProblems && !mobileSingleCardMode
                              ? "bg-indigo-900 text-white"
                              : "text-slate-700 hover:bg-white"
                          }`}
                        >
                          1 desplegado
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setMobileSingleCardMode(false);
                            setExpandAllProblems(true);
                          }}
                          className={`rounded-md px-2 py-0.5 text-[10.5px] font-extrabold transition ${
                            expandAllProblems && !mobileSingleCardMode
                              ? "bg-indigo-900 text-white"
                              : "text-slate-700 hover:bg-white"
                          }`}
                        >
                          Desplegar todos
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setMobileSingleCardMode(true);
                            setMobileSingleCardIdx(0);
                          }}
                          className={`rounded-md px-2 py-0.5 text-[10.5px] font-extrabold transition sm:hidden ${
                            mobileSingleCardMode ? "bg-indigo-900 text-white" : "text-slate-700 hover:bg-white"
                          }`}
                        >
                          1 a la vez (Box)
                        </button>
                      </div>
                    )}
                  </div>
                </div>

                {mobileSingleCardMode && visibleProblems.length > 1 && (
                  <div className="flex items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50/75 px-3 py-2 text-xs text-indigo-950">
                    <button
                      type="button"
                      disabled={mobileSingleCardIdx <= 0}
                      onClick={() => setMobileSingleCardIdx((i) => Math.max(0, i - 1))}
                      className="inline-flex min-h-[38px] items-center rounded-lg bg-white px-3 py-1 font-extrabold text-indigo-900 ring-1 ring-indigo-200 hover:bg-indigo-100 disabled:opacity-40"
                    >
                      ← Anterior
                    </button>
                    <span className="text-[11.5px] font-extrabold">
                      Problema {Math.min(mobileSingleCardIdx, visibleProblems.length - 1) + 1} de {visibleProblems.length}
                    </span>
                    <button
                      type="button"
                      disabled={mobileSingleCardIdx >= visibleProblems.length - 1}
                      onClick={() => setMobileSingleCardIdx((i) => Math.min(visibleProblems.length - 1, i + 1))}
                      className="inline-flex min-h-[38px] items-center rounded-lg bg-indigo-900 px-3 py-1 font-extrabold text-white hover:bg-indigo-800 disabled:opacity-40"
                    >
                      Siguiente →
                    </button>
                  </div>
                )}

                {(mobileSingleCardMode && visibleProblems.length > 1
                  ? [visibleProblems[Math.min(mobileSingleCardIdx, visibleProblems.length - 1)]]
                  : visibleProblems
                ).map((prob, probIdx) => {
                  const cov = coverageByProblemId[prob.problem_id];
                  const covKind = cov?.coverage_kind || "unassigned";
                  const selectedOid = draftSelections[prob.problem_id] || null;
                  const hasCustomExpand = Object.keys(expandedProblemIds).length > 0;
                  const defaultOpenPid = focusedProblemId || visibleProblems[0]?.problem_id || null;
                  const isCardExpanded =
                    expandAllProblems ||
                    mobileSingleCardMode ||
                    visibleProblems.length === 1 ||
                    (hasCustomExpand
                      ? Boolean(expandedProblemIds[prob.problem_id])
                      : prob.problem_id === defaultOpenPid);
                  const isAutoCascade =
                    covKind === "auto_resolved_by_sibling_action" &&
                    !selectedOid &&
                    !expandedSiblingOverrideIds[prob.problem_id];
                  const sevBadge =
                    prob.severity === "critical"
                      ? "bg-rose-700 text-white"
                      : prob.severity === "major"
                        ? "bg-amber-600 text-white"
                        : "bg-sky-700 text-white";
                  const covBadge =
                    covKind === "resolved_by_direct_action"
                      ? { txt: "✓ Resuelto", cls: "bg-emerald-100 text-emerald-950 ring-emerald-300" }
                      : covKind === "auto_resolved_by_sibling_action"
                        ? {
                            txt: `⚡ Auto-resuelto por P${cov?.resolved_by_problem_id ? problemNumberById[cov.resolved_by_problem_id] || "" : ""}`,
                            cls: "bg-emerald-100 text-emerald-950 ring-emerald-300",
                          }
                        : covKind === "mitigated_by_protocol"
                          ? { txt: "◎ Mitigado por protocolo", cls: "bg-teal-100 text-teal-950 ring-teal-300" }
                          : covKind === "irreducible_anchor_monitoring"
                            ? prob.touches_protected_anchor
                              ? { txt: "🛡️ Vigilancia ancla", cls: "bg-teal-100 text-teal-950 ring-teal-300" }
                              : { txt: "📋 Vigilancia con umbrales", cls: "bg-slate-100 text-slate-900 ring-slate-300" }
                            : { txt: "○ Pendiente", cls: "bg-rose-100 text-rose-950 ring-rose-300" };
                  const prevProblem = probIdx > 0 ? visibleProblems[probIdx - 1] : null;
                  const nextProblem = probIdx < visibleProblems.length - 1 ? visibleProblems[probIdx + 1] : null;

                  return (
                    <article
                      key={prob.problem_id}
                      id={`opt-problem-${prob.problem_id}`}
                      data-testid={`problem-card-${prob.problem_number}`}
                      className={`rounded-2xl border-2 bg-white shadow-2xs transition ${
                        isCardExpanded ? "p-4" : "px-3.5 py-2.5 hover:border-indigo-300 hover:bg-indigo-50/20"
                      } ${
                        focusedProblemId === prob.problem_id || isCardExpanded
                          ? "border-indigo-500 ring-2 ring-indigo-100"
                          : covKind === "unassigned"
                            ? "border-rose-200"
                            : "border-slate-200"
                      }`}
                    >
                      {/* Selectable Accordion Header Row */}
                      <div className="space-y-1.5">
                        <div
                          role="button"
                          tabIndex={0}
                          aria-expanded={isCardExpanded}
                          onClick={() => toggleProblemAccordion(prob.problem_id)}
                          onKeyDown={(e) => {
                            if (e.key === "Enter" || e.key === " ") {
                              e.preventDefault();
                              toggleProblemAccordion(prob.problem_id);
                            }
                          }}
                          className="flex cursor-pointer flex-wrap items-center justify-between gap-2"
                        >
                          <div className="flex min-w-0 flex-1 flex-wrap items-center gap-1.5">
                            <span className="rounded-md bg-slate-900 px-2 py-0.5 text-[11px] font-extrabold text-white">
                              P{prob.problem_number}/{problems.length}
                            </span>
                            <span className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold uppercase ${sevBadge}`}>
                              {prob.severity === "critical" ? "Crítico" : prob.severity === "major" ? "Mayor" : "Moderado"}
                            </span>
                            <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10.5px] font-bold text-slate-700">
                              {prob.affected_axis_label_es}
                            </span>
                            {prob.touches_protected_anchor && (
                              <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10.5px] font-extrabold text-amber-950 ring-1 ring-amber-300">
                                <Lock className="h-3 w-3" /> Ancla protegida
                              </span>
                            )}
                            {prob.confidence_level && CONFIDENCE_LEVEL_BADGE[prob.confidence_level] && (
                              <span
                                title={CONFIDENCE_LEVEL_BADGE[prob.confidence_level].hint}
                                className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ${CONFIDENCE_LEVEL_BADGE[prob.confidence_level].cls}`}
                              >
                                {CONFIDENCE_LEVEL_BADGE[prob.confidence_level].label}
                              </span>
                            )}
                          </div>
                          <div className="flex shrink-0 items-center gap-1.5">
                            <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ring-1 ${covBadge.cls}`}>
                              {covBadge.txt}
                            </span>
                            <span className="inline-flex items-center gap-0.5 rounded-lg bg-indigo-50 px-2 py-0.5 text-[10.5px] font-extrabold text-indigo-900 ring-1 ring-indigo-200">
                              {isCardExpanded ? (
                                <>
                                  Contraer <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
                                </>
                              ) : (
                                <>
                                  Desplegar <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                                </>
                              )}
                            </span>
                          </div>
                        </div>

                        <div
                          onClick={() => {
                            if (!isCardExpanded) toggleProblemAccordion(prob.problem_id);
                          }}
                          className={!isCardExpanded ? "cursor-pointer" : ""}
                        >
                          <h4 className="text-xs font-extrabold text-slate-950 sm:text-sm">
                            {prob.title_es}
                          </h4>
                          {!isCardExpanded && (
                            <div className="mt-0.5 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
                              {prob.involved_drugs_es.length > 0 && (
                                <span className="font-semibold text-slate-800">
                                  {prob.involved_drugs_es.join(" + ")}
                                </span>
                              )}
                              {cov?.action_summary_es && (
                                <span className="truncate text-teal-900 font-semibold">
                                  · {cov.action_summary_es}
                                </span>
                              )}
                            </div>
                          )}
                        </div>

                        {isCardExpanded && (
                        <>
                        <div className="rounded-xl border border-slate-100 bg-slate-50/80 px-3 py-2 text-[11.5px] leading-relaxed text-slate-700">
                          <strong className="text-slate-900">Qué ocurre ({prob.mechanism_short_es}):</strong>{" "}
                          {prob.clinical_explanation_es}
                          <div className="mt-1 text-[11px] font-semibold text-indigo-900">
                            {prob.resolvability_note_es}
                          </div>
                        </div>

                        {/* Dead-End Rescue Diagnostic Banner (v2.32.0 · FDA Criterion 4 transparent escalation) */}
                        {prob.is_dead_end_rescued && prob.dead_end_banner_es && (
                          <div className="rounded-xl border border-violet-300 bg-violet-50/80 px-3 py-2 text-[11px] leading-relaxed text-violet-950">
                            <div className="flex flex-wrap items-center gap-1.5 font-extrabold text-violet-900">
                              <span>🧭 Rescate por Guías Clínicas activado</span>
                              {prob.dead_end_reason_code && (
                                <span className="rounded-full bg-violet-200/80 px-2 py-0.5 text-[9.5px] font-extrabold text-violet-950">
                                  {prob.dead_end_reason_code === "D4_LOCAL_SCARCITY"
                                    ? "Escasez / exclusión local"
                                    : prob.dead_end_reason_code === "D3_PROTECTED_ANCHOR"
                                      ? "Fármaco ancla protegido"
                                      : prob.dead_end_reason_code === "D2_PATIENT_STATE_CONTRA"
                                        ? "Restricción orgánico-metabólica"
                                        : "Misma clase agotada"}
                                </span>
                              )}
                            </div>
                            <p className="mt-0.5">{prob.dead_end_banner_es}</p>
                          </div>
                        )}
                        </>
                        )}
                      </div>

                      {/* Auto-Resolved Sibling Banner OR Option Radio List (rendered ONLY when expanded!) */}
                      {isCardExpanded && (isAutoCascade ? (
                        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-300 bg-emerald-50/75 px-3.5 py-2.5 text-xs text-emerald-950">
                          <div className="flex items-center gap-2 font-bold">
                            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" />
                            <span>
                              {cov?.action_summary_es || "Auto-resuelto en cascada por un ajuste hermano (sin añadir otro cambio)."}
                            </span>
                          </div>
                          <button
                            type="button"
                            onClick={() =>
                              setExpandedSiblingOverrideIds((prev) => ({ ...prev, [prob.problem_id]: true }))
                            }
                            className="rounded-lg bg-white px-2.5 py-1 text-[11px] font-extrabold text-emerald-900 ring-1 ring-emerald-300 hover:bg-emerald-100"
                          >
                            Ver o cambiar opciones ({prob.options.length})
                          </button>
                        </div>
                      ) : (() => {
                        const probUniverse = filterAndRecrownProblemOptions(prob, crossedOutSet, 5, activeLensId);
                        return (
                        <div className="mt-3 space-y-2">
                          <DecisionGeometryBadge
                            geometry={prob.decision_geometry}
                            summaryEs={prob.lens_consensus_summary_es}
                          />
                          {probUniverse.primaryVisible.map((opt) => {
                            const isPicked = selectedOid === opt.option_id;
                            const isEffectiveBap =
                              crossedOutSet.size > 0 || activeLensId !== "bap_mbe_balanced"
                                ? probUniverse.effectiveBapWinnerId === opt.option_id
                                : Boolean(opt.is_bap_recommended);
                            const sty = TIER_STYLES[opt.suitability_tier] || TIER_STYLES.good_with_monitoring;
                            const curResume =
                              resumeDaysByOption[opt.option_id] !== undefined
                                ? resumeDaysByOption[opt.option_id]
                                : opt.suggested_resume_days ?? 14;
                            const isAlreadyInPlan = appliedOptionIds.includes(opt.option_id);

                            return (
                              <div
                                key={`${prob.problem_id}:${opt.option_id}`}
                                onClick={() => handleSelectProblemOption(prob.problem_id, opt.option_id)}
                                role="radio"
                                aria-checked={isPicked}
                                tabIndex={0}
                                onKeyDown={(e) => {
                                  if (e.key === "Enter" || e.key === " ") {
                                    e.preventDefault();
                                    handleSelectProblemOption(prob.problem_id, opt.option_id);
                                  }
                                }}
                                className={`cursor-pointer rounded-xl border-2 p-3 transition ${
                                  isPicked
                                    ? "border-indigo-700 bg-indigo-50/45 shadow-2xs"
                                    : `${sty.wrap} hover:border-indigo-300`
                                }`}
                              >
                                <div className="flex flex-wrap items-start justify-between gap-2">
                                  <div className="flex items-start gap-2.5 min-w-0 flex-1">
                                    <span
                                      className={`mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full border-2 ${
                                        isPicked ? "border-indigo-700 bg-indigo-700" : "border-slate-400 bg-white"
                                      }`}
                                    >
                                      {isPicked && <span className="h-1.5 w-1.5 rounded-full bg-white" />}
                                    </span>
                                    <div className="min-w-0 flex-1 space-y-1">
                                      <div className="flex flex-wrap items-center gap-1.5">
                                        <BapOptionBadges
                                          isBapRecommended={isEffectiveBap}
                                          evidencePyramidLevel={opt.evidence_pyramid_level}
                                          bapEvidenceWeightLabelEs={opt.bap_evidence_weight_label_es}
                                          bapViabilityBandEs={opt.bap_viability_band_es}
                                        />
                                        {opt.is_mbe_standard_reference && activeLensId !== "bap_mbe_balanced" && (
                                          <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[9.5px] font-extrabold text-emerald-950 ring-1 ring-emerald-300">
                                            Estándar BAP-MBE
                                          </span>
                                        )}
                                        {opt.winning_lens_ids && opt.winning_lens_ids.length >= 4 && (
                                          <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[9.5px] font-extrabold text-emerald-900 ring-1 ring-emerald-300">
                                            Consenso {opt.winning_lens_ids.length}/5 lentes
                                          </span>
                                        )}
                                        <span className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ${sty.pill}`}>
                                          {opt.suitability_badge_es}
                                        </span>
                                        {opt.rescue_kind && (
                                          <span
                                            className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ring-1 ${
                                              opt.rescue_kind === "monitoring_protocol"
                                                ? "bg-amber-100 text-amber-950 ring-amber-400"
                                                : "bg-violet-100 text-violet-950 ring-violet-300"
                                            }`}
                                          >
                                            {opt.rescue_kind === "monitoring_protocol"
                                              ? "⚠️ Riesgo residual bajo vigilancia"
                                              : opt.rescue_kind === "add_enabler"
                                                ? "➕ Habilitador MBE"
                                                : opt.rescue_kind === "deprescribe"
                                                  ? "✂️ Deprescripción MBE"
                                                  : opt.rescue_kind === "formulation_switch"
                                                    ? "🧪 Cambio de sal / EC-MPS"
                                                    : "🧭 Escalada por Guía"}
                                          </span>
                                        )}
                                        {opt.monitoring_role && (
                                          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[9.5px] font-extrabold text-slate-800 ring-1 ring-slate-300">
                                            {opt.monitoring_role === "anchor_surveillance"
                                              ? "Vigilancia de ancla"
                                              : opt.monitoring_role === "bridge_monitoring"
                                                ? "Puente temporal"
                                                : "Plan primario"}
                                          </span>
                                        )}
                                        {opt.epistemic_layer && (
                                          <span
                                            className={`rounded-full px-2 py-0.5 text-[9.5px] font-extrabold ring-1 ${
                                              opt.epistemic_layer === "E1_DIRECT"
                                                ? "bg-teal-50 text-teal-900 ring-teal-300"
                                                : opt.epistemic_layer === "E2_MECHANISTIC"
                                                  ? "bg-sky-50 text-sky-900 ring-sky-300"
                                                  : "bg-amber-50 text-amber-950 ring-amber-300"
                                            }`}
                                            title={opt.audit_proof?.epistemic_label_es || opt.epistemic_layer}
                                          >
                                            {opt.epistemic_layer === "E1_DIRECT"
                                              ? "E1 · Directa"
                                              : opt.epistemic_layer === "E2_MECHANISTIC"
                                                ? "E2 · Mecanística"
                                                : "E3 · Orientativa"}
                                          </span>
                                        )}
                                        {opt.auto_resolves_sibling_problem_ids.length > 0 && (
                                          <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-extrabold text-emerald-950 ring-1 ring-emerald-300">
                                            ⚡ Limpia +{opt.auto_resolves_sibling_problem_ids.length} problema(s) más
                                          </span>
                                        )}
                                        {isAlreadyInPlan && (
                                          <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-extrabold text-indigo-900">
                                            En Plan actual
                                          </span>
                                        )}
                                      </div>

                                      <div className="text-xs font-extrabold text-slate-950">
                                        {opt.title_es}
                                      </div>

                                      {opt.bap_rationale_es && (
                                        <div className="text-[10.5px] font-semibold text-indigo-900/90">
                                          <strong>Criterio BAP:</strong> {opt.bap_rationale_es}
                                        </div>
                                      )}

                                      <RiskProfileDeltaStrip delta={opt.risk_profile_delta} compact />

                                      {(opt.mechanistic_footprint_es || opt.smpc_tolerability_badge_es || (opt.lens_advantage_tags_es && opt.lens_advantage_tags_es.length > 0)) && (
                                        <div className="flex flex-wrap items-center gap-1 pt-0.5 text-[9.5px]">
                                          {opt.mechanistic_footprint_es && (
                                            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-semibold text-slate-700">
                                              🧬 {opt.mechanistic_footprint_es}
                                            </span>
                                          )}
                                          {opt.smpc_tolerability_badge_es && (
                                            <span className="rounded bg-teal-50 px-1.5 py-0.5 font-bold text-teal-900 ring-1 ring-teal-200/80">
                                              📋 {opt.smpc_tolerability_badge_es}
                                            </span>
                                          )}
                                          {(opt.lens_advantage_tags_es || []).map((lt) => (
                                            <span
                                              key={`lt:${opt.option_id}:${lt}`}
                                              className="rounded bg-indigo-50 px-1.5 py-0.5 font-bold text-indigo-900 ring-1 ring-indigo-200/80"
                                            >
                                              {lt}
                                            </span>
                                          ))}
                                        </div>
                                      )}

                                      <div className="flex flex-wrap items-center gap-1.5 text-[10.5px] text-slate-700">
                                        <span>
                                          <strong>Mecanismo:</strong> {opt.mechanism_basis_es}
                                        </span>
                                      </div>

                                      <div className="flex flex-wrap items-center gap-1.5 text-[10.5px] text-slate-700">
                                        <span>
                                          <strong>MBE / Guía:</strong> {opt.mbe_guideline_basis_es}
                                        </span>
                                      </div>

                                      {opt.pgx_basis_es && (
                                        <div className="flex items-start gap-1 rounded-lg bg-violet-50 px-2 py-1 text-[10.5px] font-semibold text-violet-950 ring-1 ring-violet-200">
                                          <Dna className="mt-0.5 h-3 w-3 shrink-0 text-violet-700" />
                                          <span>{opt.pgx_basis_es}</span>
                                        </div>
                                      )}

                                      <TransitionPkProtocolBadge protocol={opt.transition_pk_protocol} compact />

                                      {opt.organ_shift_status !== "none" && opt.organ_shift_warnings_es.length > 0 && (
                                        <div
                                          className={`space-y-1 rounded-lg px-2 py-1 text-[10.5px] font-bold ring-1 ${
                                            opt.organ_shift_status === "avoid_vulnerable_organ"
                                              ? "bg-rose-50 text-rose-950 ring-rose-300"
                                              : "bg-amber-50 text-amber-950 ring-amber-300"
                                          }`}
                                        >
                                          {opt.organ_shift_warnings_es.map((ow, owIdx) => (
                                            <div key={`ow:${owIdx}`} className="flex items-start gap-1">
                                              <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0" />
                                              <span>{ow}</span>
                                            </div>
                                          ))}
                                        </div>
                                      )}

                                      {opt.persisting_or_new_conflict_titles_es &&
                                        opt.persisting_or_new_conflict_titles_es.length > 0 && (
                                          <div className="rounded-lg border border-amber-300 bg-amber-50/75 px-2.5 py-1 text-[10px] font-semibold text-amber-950">
                                            <strong>Conflictos persistentes o nuevos en simulación:</strong>{" "}
                                            {opt.persisting_or_new_conflict_titles_es.join(" · ")}
                                          </div>
                                        )}

                                      {opt.monitoring_labs_es.length > 0 && (
                                        <div className="flex flex-wrap items-center gap-1 text-[10px] font-semibold text-teal-900">
                                          <FlaskConical className="h-3 w-3 shrink-0" />
                                          <span>Monitoreo sugerido: {opt.monitoring_labs_es.join(" · ")}</span>
                                        </div>
                                      )}

                                      {/* 34-Country Local Formulary Access & Explicit Clinical Thresholds (Criterion 4) */}
                                      {opt.local_access_badge_es && (
                                        <div className="text-[10px] font-semibold text-slate-600">
                                          🏥 Acceso local: <span className="text-slate-800">{opt.local_access_badge_es}</span>
                                        </div>
                                      )}

                                      {opt.monitoring_thresholds_es && opt.monitoring_thresholds_es.length > 0 && (
                                        <div className="rounded-lg border border-teal-200 bg-teal-50/70 px-2.5 py-1.5 text-[10px] text-teal-950">
                                          <strong className="font-extrabold">Umbrales clínicos de vigilancia:</strong>{" "}
                                          {opt.monitoring_thresholds_es.join(" · ")}
                                        </div>
                                      )}

                                      {/* Always-Visible Compact FDA Criterion-4 Audit Proof Strip (Zero hover required!) */}
                                      {opt.audit_proof && (
                                        <div
                                          data-testid="audit-proof-strip"
                                          className="space-y-0.5 rounded-lg border border-slate-200 bg-slate-50/85 px-2.5 py-1.5 text-[10px] text-slate-700"
                                        >
                                          <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
                                            <span className="font-extrabold text-indigo-950">
                                              Base verificable ({opt.audit_proof.epistemic_label_es}):
                                            </span>
                                            <span>{opt.audit_proof.guideline_line_es}</span>
                                            <span>· {opt.audit_proof.organ_state_summary_es}</span>
                                            <span>· {opt.audit_proof.local_access_summary_es}</span>
                                          </div>
                                          {opt.audit_proof.evidence_caveat_es && (
                                            <div className="font-bold text-amber-900">
                                              ⚠️ Límite de evidencia: {opt.audit_proof.evidence_caveat_es}
                                            </div>
                                          )}
                                        </div>
                                      )}

                                      {opt.preserves_pathology_coverage === false && opt.pathology_coverage_warning_es && (
                                        <div className="flex items-start gap-1 rounded-lg bg-rose-50 px-2 py-1 text-[10.5px] font-bold text-rose-950 ring-1 ring-rose-300">
                                          <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0" />
                                          <span>{opt.pathology_coverage_warning_es}</span>
                                        </div>
                                      )}

                                      {/* Inline resume_days chips when a temporary pause option is selected */}
                                      {isPicked && opt.action_type === "pause_temporary" && (
                                        <div
                                          className="flex flex-wrap items-center gap-1.5 pt-1 text-[10.5px]"
                                          onClick={(e) => e.stopPropagation()}
                                        >
                                          <span className="font-bold text-indigo-950">Revaluar pausa en:</span>
                                          {[7, 14, 28, null].map((dVal) => (
                                            <button
                                              key={String(dVal)}
                                              type="button"
                                              onClick={() =>
                                                setResumeDaysByOption((prev) => ({
                                                  ...prev,
                                                  [opt.option_id]: dVal,
                                                }))
                                              }
                                              className={`rounded-md px-2 py-0.5 font-extrabold ring-1 transition ${
                                                curResume === dVal
                                                  ? "bg-indigo-900 text-white ring-indigo-900"
                                                  : "bg-white text-slate-700 ring-slate-300 hover:bg-indigo-50"
                                              }`}
                                            >
                                              {dVal ? `${dVal} días` : "Sin fecha fija"}
                                            </button>
                                          ))}
                                        </div>
                                      )}
                                    </div>
                                  </div>

                                  {/* Right-side Pillar tags & 1-click Stock Deselection (0 ms client re-crowning!) */}
                                  <div className="flex flex-col items-end gap-1.5 shrink-0">
                                    {(opt.action_type === "switch_drug" || opt.action_type === "add_enabler") &&
                                      opt.replacement_drug_inn_en && (
                                        <button
                                          type="button"
                                          onClick={(e) => {
                                            e.stopPropagation();
                                            crossOutUnavailableDrug(
                                              opt.replacement_drug_inn_en!,
                                              opt.replacement_drug_es || opt.replacement_drug_inn_en!,
                                            );
                                          }}
                                          title="Tachar al instante si este medicamento no está disponible en tu centro (promueve la siguiente opción viable sin recargar)"
                                          className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-0.5 text-[10.5px] font-extrabold text-amber-900 ring-1 ring-amber-300 transition hover:bg-amber-100"
                                        >
                                          <Ban className="h-3 w-3" />
                                          Excluir {opt.replacement_drug_es?.split(" (")[0]} (no hay)
                                        </button>
                                      )}
                                    <div className="flex flex-wrap justify-end gap-1">
                                      {(opt.support_pillar_tags || []).map((tag) => (
                                        <span
                                          key={tag}
                                          className="rounded bg-white/90 px-1.5 py-0.5 text-[9.5px] font-extrabold text-indigo-900 ring-1 ring-indigo-200"
                                        >
                                          {tag}
                                        </span>
                                      ))}
                                    </div>
                                  </div>
                                </div>
                              </div>
                            );
                          })}

                          {/* Full Viable Candidate Universe + 1-Click Stock Deselection Drawer (v2.49.0) */}
                          <ViableUniverseDrawer
                            problemId={prob.problem_id}
                            universe={probUniverse}
                            selectedOptionId={selectedOid}
                            expanded={Boolean(universeExpandedByPid[prob.problem_id])}
                            onToggleExpand={() =>
                              setUniverseExpandedByPid((prev) => ({
                                ...prev,
                                [prob.problem_id]: !prev[prob.problem_id],
                              }))
                            }
                            onSelectOption={(oid) => handleSelectProblemOption(prob.problem_id, oid)}
                            onCrossOutDrug={crossOutUnavailableDrug}
                            onRestoreDrug={restoreCrossedOutDrug}
                          />

                          {/* PIEZA C (Ola 3 · v2.57.0): Compact Actionable 3-Corner Dead-End Rescue Card (A: MBE/E3, B: Local L2, C: MUS/MCS) */}
                          <DeadEndRescueThreeCornerCard
                            problem={prob}
                            primarySourceInn={
                              prob.involved_drug_inns_en.find((i) => !prob.protected_anchor_inns_en.includes(i)) ||
                              prob.involved_drug_inns_en[0] ||
                              ""
                            }
                            primarySourceLabelEs={
                              prob.involved_drugs_es[
                                Math.max(
                                  0,
                                  prob.involved_drug_inns_en.findIndex(
                                    (i) => !prob.protected_anchor_inns_en.includes(i),
                                  ),
                                )
                              ] ||
                              prob.involved_drugs_es[0] ||
                              ""
                            }
                            onOpenMbeDrawer={handleOpenMbeDrawer}
                            onSimulateCandidateInGraph={handleSimulateEscalationLine}
                            onMarkLocalUnavailable={(innEn, displayEs) => {
                              setExcludedDisplayMap((prev) => ({ ...prev, [innEn]: displayEs }));
                              setLocalFormulary((prev) => markDrugUnavailableLocally(prev, innEn));
                            }}
                          />

                          {/* Criterion-4 Transparency: Families evaluated & candidates ruled out in live simulation (e.g. P-CABs vs Erythromycin CYP3A4) */}
                          {(() => {
                            const traceAll = result?.suppressed_candidates_trace || [];
                            if (traceAll.length === 0) return null;
                            const probInns = new Set((prob.involved_drug_inns_en || []).map((x) => x.toLowerCase()));
                            const probNamesLow = prob.involved_drugs_es.map((x) => x.split(" (")[0].trim().toLowerCase());
                            const directVetos = traceAll.filter((t) => probInns.has(t.source_inn_en.toLowerCase()));
                            const crossVetos = traceAll.filter(
                              (t) =>
                                !probInns.has(t.source_inn_en.toLowerCase()) &&
                                probNamesLow.some((nm) => nm.length >= 4 && t.reason_es.toLowerCase().includes(nm)),
                            );
                            if (directVetos.length === 0 && crossVetos.length === 0) return null;
                            const reviewedFams = Array.from(
                              new Set(
                                (result?.drug_groups || [])
                                  .filter((g) => probInns.has(g.drug_inn_en.toLowerCase()))
                                  .map((g) => g.therapeutic_function_es)
                                  .filter(Boolean),
                              ),
                            );
                            const previewNames = Array.from(
                              new Set([...directVetos, ...crossVetos].map((t) => t.candidate_display_es)),
                            ).slice(0, 4);
                            return (
                              <details className="rounded-xl border border-slate-200 bg-slate-50/90 px-3 py-2 text-[11px] text-slate-800">
                                <summary className="cursor-pointer list-none font-bold text-slate-800 hover:text-indigo-900">
                                  <span className="inline-flex flex-wrap items-center gap-1.5">
                                    <span>
                                      🔍 Transparencia del análisis: {directVetos.length + crossVetos.length} alternativa(s) evaluada(s) y descartada(s) en simulación
                                    </span>
                                    {previewNames.length > 0 && (
                                      <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-600 ring-1 ring-slate-200">
                                        {previewNames.join(", ")}
                                        {directVetos.length + crossVetos.length > previewNames.length ? "…" : ""}
                                      </span>
                                    )}
                                  </span>
                                </summary>
                                <div className="mt-2 space-y-1.5 border-t border-slate-200 pt-2">
                                  {reviewedFams.length > 0 && (
                                    <p className="text-[10.5px] text-slate-700">
                                      <strong>Familias terapéuticas evaluadas:</strong> {reviewedFams.join(" · ")}
                                    </p>
                                  )}
                                  {directVetos.length > 0 && (
                                    <ul className="space-y-1">
                                      {directVetos.map((tr) => (
                                        <li
                                          key={`pv-dir:${tr.source_inn_en}:${tr.candidate_inn_en}:${tr.veto_gate_codes.join(",")}`}
                                          className="rounded-lg bg-white px-2.5 py-1.5 text-[10.5px] ring-1 ring-slate-200"
                                        >
                                          <strong className="text-rose-900">{tr.candidate_display_es}:</strong>{" "}
                                          <span>{tr.reason_es}</span>
                                        </li>
                                      ))}
                                    </ul>
                                  )}
                                  {crossVetos.length > 0 && (
                                    <div className="space-y-1">
                                      <p className="text-[10px] font-extrabold uppercase tracking-wide text-amber-900">
                                        Impacto cruzado sobre alternativas de otros fármacos del esquema:
                                      </p>
                                      <ul className="space-y-1">
                                        {crossVetos.map((tr) => (
                                          <li
                                            key={`pv-x:${tr.source_inn_en}:${tr.candidate_inn_en}:${tr.veto_gate_codes.join(",")}`}
                                            className="rounded-lg bg-amber-50/70 px-2.5 py-1.5 text-[10.5px] text-amber-950 ring-1 ring-amber-200"
                                          >
                                            <strong>{tr.candidate_display_es}</strong> (evaluado para{" "}
                                            <span className="capitalize">{tr.source_inn_en}</span>): {tr.reason_es}
                                          </li>
                                        ))}
                                      </ul>
                                    </div>
                                  )}
                                </div>
                              </details>
                            );
                          })()}
                        </div>
                        );
                      })())}

                      {/* Quick Previous / Graph / Next Problem Stepper inside expanded card */}
                      {isCardExpanded && visibleProblems.length > 1 && !mobileSingleCardMode && (
                        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5 text-[11px]">
                          <button
                            type="button"
                            disabled={!prevProblem}
                            onClick={() => prevProblem && jumpToProblem(prevProblem.problem_id)}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 font-bold text-slate-700 hover:bg-indigo-50 hover:text-indigo-950 disabled:opacity-40"
                          >
                            ← {prevProblem ? `P${prevProblem.problem_number}` : "Anterior"}
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setViewSurface("graph");
                              setStep1Expanded(true);
                            }}
                            className="inline-flex items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-2.5 py-1 font-extrabold text-teal-900 hover:bg-teal-100"
                          >
                            <GitBranch className="h-3 w-3" aria-hidden="true" />
                            Ver Grafo de Conflictos
                          </button>
                          <button
                            type="button"
                            disabled={!nextProblem}
                            onClick={() => nextProblem && jumpToProblem(nextProblem.problem_id)}
                            className="inline-flex items-center gap-1 rounded-lg bg-indigo-900 px-2.5 py-1 font-extrabold text-white hover:bg-indigo-950 disabled:opacity-40"
                          >
                            {nextProblem ? `Siguiente P${nextProblem.problem_number} →` : "Último problema"}
                          </button>
                        </div>
                      )}
                    </article>
                  );
                })}

                {mobileSingleCardMode && visibleProblems.length > 1 && (
                  <div className="flex items-center justify-between gap-2 pt-1">
                    <button
                      type="button"
                      disabled={mobileSingleCardIdx <= 0}
                      onClick={() => setMobileSingleCardIdx((i) => Math.max(0, i - 1))}
                      className="inline-flex min-h-[44px] flex-1 items-center justify-center rounded-xl border border-indigo-200 bg-white px-3 py-2 text-xs font-extrabold text-indigo-950 hover:bg-indigo-50 disabled:opacity-40"
                    >
                      ← Conflicto anterior
                    </button>
                    <button
                      type="button"
                      disabled={mobileSingleCardIdx >= visibleProblems.length - 1}
                      onClick={() => setMobileSingleCardIdx((i) => Math.min(visibleProblems.length - 1, i + 1))}
                      className="inline-flex min-h-[44px] flex-1 items-center justify-center rounded-xl bg-indigo-900 px-3 py-2 text-xs font-extrabold text-white hover:bg-indigo-800 disabled:opacity-40"
                    >
                      Siguiente conflicto →
                    </button>
                  </div>
                )}

                {clinicalLens === "top3_vital" && visibleProblems.length < problems.length && (
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-rose-300 bg-rose-50/80 px-3.5 py-2.5 text-xs text-rose-950">
                    <span className="font-bold">
                      ⚡ Modo Guardia Top-3 Riesgo Vital: mostrando los {visibleProblems.length} conflictos de mayor prioridad inmediata de {problems.length} totales (reduce fatiga cognitiva en guardia 24h/UCI).
                    </span>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => setClinicalLens("triage_acute")}
                        className="rounded-lg bg-amber-700 px-2.5 py-1 text-[11px] font-extrabold text-white hover:bg-amber-800"
                      >
                        Triaje Urgencias ({acuteTriageProblems.length})
                      </button>
                      <button
                        type="button"
                        onClick={() => setClinicalLens("full_reconciliation")}
                        className="rounded-lg bg-indigo-900 px-2.5 py-1 text-[11px] font-extrabold text-white hover:bg-indigo-800"
                      >
                        Conciliación completa ({problems.length})
                      </button>
                    </div>
                  </div>
                )}

                {clinicalLens === "triage_acute" && visibleProblems.length < problems.length && (
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-amber-300 bg-amber-50/75 px-3.5 py-2.5 text-xs text-amber-950">
                    <span className="font-bold">
                      🚨 Modo Triaje Urgencias: mostrando los {visibleProblems.length} conflictos prioritarios de {problems.length} totales (cambia a Conciliación completa para revisar los {problems.length - visibleProblems.length} restantes).
                    </span>
                    <button
                      type="button"
                      onClick={() => setClinicalLens("full_reconciliation")}
                      className="rounded-lg bg-indigo-900 px-3 py-1 text-[11px] font-extrabold text-white hover:bg-indigo-800"
                    >
                      Ver conciliación completa ({problems.length})
                    </button>
                  </div>
                )}

                {/* Compact collapsible drawer for auto-resolved / monitored siblings in >=13-problem regimens */}
                {isDenseProblems &&
                  problemFilter === "direct_action" &&
                  (problemBuckets.autoCascade.length > 0 || problemBuckets.monitoredOnly.length > 0) && (
                    <div className="rounded-2xl border border-emerald-200 bg-emerald-50/55 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="text-xs font-bold text-emerald-950">
                          ⚡ {problemBuckets.autoCascade.length} problema(s) auto-resuelto(s) en cascada · 🛡️{" "}
                          {problemBuckets.monitoredOnly.length} con protocolo de vigilancia ancla (ocultos para reducir fatiga de lectura)
                        </div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => setCascadeDrawerOpen((v) => !v)}
                            className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-extrabold text-emerald-900 ring-1 ring-emerald-300 hover:bg-emerald-100"
                          >
                            {cascadeDrawerOpen ? "Ocultar resumen" : "Ver listado resumido"}
                            {cascadeDrawerOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                          </button>
                          <button
                            type="button"
                            onClick={() => setProblemFilter("all")}
                            className="rounded-lg bg-indigo-900 px-2.5 py-1 text-[11px] font-extrabold text-white hover:bg-indigo-800"
                          >
                            Expandir todos ({problems.length})
                          </button>
                        </div>
                      </div>
                      {cascadeDrawerOpen && (
                        <div className="mt-2.5 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                          {[...problemBuckets.autoCascade, ...problemBuckets.monitoredOnly].map((cp) => {
                            const cov = coverageByProblemId[cp.problem_id];
                            return (
                              <button
                                key={`collapsed:${cp.problem_id}`}
                                type="button"
                                onClick={() => jumpToProblem(cp.problem_id)}
                                className="flex items-start justify-between gap-2 rounded-xl border border-emerald-200/80 bg-white px-2.5 py-1.5 text-left text-[11px] hover:border-indigo-400"
                              >
                                <span className="font-bold text-slate-900">
                                  P{cp.problem_number} · {cp.title_es}
                                </span>
                                <span className="shrink-0 rounded-full bg-emerald-100 px-1.5 py-0.5 text-[9.5px] font-extrabold text-emerald-900">
                                  {cov?.coverage_kind === "irreducible_anchor_monitoring" ? "🛡️ Vigilado" : "⚡ Cascada"}
                                </span>
                              </button>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  )}
              </section>
              )}
            </>
          ) : (
            /* PER-DRUG DEEP INSPECTION VIEW (Preserved for clinicians wanting node-by-node ranking) */
            <div className="space-y-4">
              <div className="flex flex-wrap gap-1.5">
                {result.drug_groups.map((grp) => {
                  const active = focusedGroup?.drug_inn_en === grp.drug_inn_en;
                  return (
                    <button
                      key={grp.drug_inn_en}
                      type="button"
                      onClick={() => setSelectedDrugInn(grp.drug_inn_en)}
                      className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-extrabold transition ${
                        active
                          ? "bg-indigo-900 text-white shadow-2xs"
                          : "bg-slate-100 text-slate-800 hover:bg-indigo-50"
                      }`}
                    >
                      {grp.anchor_protection_tier === "protected_anchor" && <Lock className="h-3 w-3 text-amber-400" />}
                      {grp.drug_inn_es}
                      <span className={`rounded-full px-1.5 py-0.5 text-[10px] ${active ? "bg-white/20 text-white" : "bg-white text-slate-700"}`}>
                        {grp.conflict_degree}
                      </span>
                    </button>
                  );
                })}
              </div>

              {focusedGroup && (
                <div className="space-y-3 rounded-2xl border border-slate-200 bg-slate-50/60 p-4">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="space-y-1 flex-1 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-sm font-extrabold text-slate-950">{focusedGroup.drug_inn_es}</h3>
                        <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-[10.5px] font-bold text-indigo-950">
                          {focusedGroup.therapeutic_function_es}
                        </span>
                        {focusedGroup.anchor_protection_tier === "protected_anchor" && (
                          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-extrabold text-amber-950 ring-1 ring-amber-300">
                            {focusedGroup.anchor_source === "clinician_locked"
                              ? "📌 Anclado por médico"
                              : focusedGroup.anchor_source === "both"
                                ? "🔒 Ancla Pascal + Médico"
                                : "🔒 Ancla Pascal · Nivel I"}
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-600">
                        {focusedGroup.anchor_evidence_rationale_es || focusedGroup.anchor_protection_note_es}
                      </p>
                      {focusedGroup.anchor_evidence_citation_es && (
                        <p className="text-[11px] font-bold text-teal-900">
                          Evidencia del anclaje: {focusedGroup.anchor_evidence_citation_es}
                        </p>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => toggleClinicianAnchor(focusedGroup.drug_inn_en)}
                      className={`inline-flex shrink-0 items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-extrabold transition ${
                        clinicianAnchorInns.includes(focusedGroup.drug_inn_en)
                          ? "bg-indigo-900 text-white hover:bg-indigo-950"
                          : "border border-indigo-300 bg-white text-indigo-900 hover:bg-indigo-50"
                      }`}
                    >
                      <Pin className="h-3.5 w-3.5" aria-hidden="true" />
                      {clinicianAnchorInns.includes(focusedGroup.drug_inn_en)
                        ? "Anclado por ti · Quitar y re-analizar"
                        : "Anclar como clave y re-analizar"}
                    </button>
                  </div>

                  <div className="space-y-2.5">
                    {(() => {
                      const allDgOpts = getDrugGroupFullUniverse(
                        focusedGroup.options,
                        focusedGroup.extended_viable_options,
                      );
                      const availDgOpts = allDgOpts.filter((o) => !isOptionCrossedOutByStock(o, crossedOutSet));
                      const shownDgOpts = perDrugUniverseExpanded ? availDgOpts : availDgOpts.slice(0, 7);
                      const extraDgCount = Math.max(0, availDgOpts.length - shownDgOpts.length);
                      return (
                        <>
                          {shownDgOpts.map((opt, idx) => {
                            const sty = TIER_STYLES[opt.suitability_tier] || TIER_STYLES.good_with_monitoring;
                            const isApplied = appliedOptionIds.includes(opt.option_id);
                            const isEffBap =
                              crossedOutSet.size > 0
                                ? idx === 0 && opt.suitability_tier !== "not_recommended"
                                : Boolean(opt.is_bap_recommended);
                            return (
                              <div key={opt.option_id} className={`rounded-xl border p-3.5 ${sty.wrap}`}>
                                <div className="flex flex-wrap items-start justify-between gap-2">
                                  <div className="min-w-0 flex-1 space-y-1">
                                    <div className="flex flex-wrap items-center gap-1.5">
                                      <BapOptionBadges
                                        isBapRecommended={isEffBap}
                                        evidencePyramidLevel={opt.evidence_pyramid_level}
                                        bapEvidenceWeightLabelEs={opt.bap_evidence_weight_label_es}
                                        bapViabilityBandEs={opt.bap_viability_band_es}
                                      />
                                      <span className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ${sty.pill}`}>
                                        {opt.suitability_badge_es}
                                      </span>
                                      {opt.epistemic_layer && (
                                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[9.5px] font-extrabold text-slate-800 ring-1 ring-slate-300">
                                          {opt.epistemic_layer === "E1_DIRECT"
                                            ? "E1 · Directa"
                                            : opt.epistemic_layer === "E2_MECHANISTIC"
                                              ? "E2 · Mecanística"
                                              : "E3 · Orientativa"}
                                        </span>
                                      )}
                                    </div>
                                    <div className="text-xs font-extrabold text-slate-950">{opt.title_es}</div>
                                    {opt.bap_rationale_es && (
                                      <p className="text-[10.5px] font-semibold text-indigo-900/90">
                                        <strong>Criterio BAP:</strong> {opt.bap_rationale_es}
                                      </p>
                                    )}
                                    <RiskProfileDeltaStrip delta={opt.risk_profile_delta} compact />
                                    <p className="text-[11px] text-slate-700">
                                      <strong>MBE:</strong> {opt.mbe_guideline_basis_es}
                                    </p>
                                    <p className="text-[11px] text-slate-700">
                                      <strong>Mecanismo:</strong> {opt.mechanism_basis_es}
                                    </p>
                                    {opt.pgx_basis_es && (
                                      <p className="text-[11px] font-semibold text-violet-950">
                                        <strong>PGx:</strong> {opt.pgx_basis_es}
                                      </p>
                                    )}
                                    <TransitionPkProtocolBadge protocol={opt.transition_pk_protocol} compact />
                                    {opt.organ_shift_warnings_es && opt.organ_shift_warnings_es.length > 0 && (
                                      <div className="space-y-0.5 rounded-lg bg-amber-50 px-2 py-1 text-[10.5px] font-bold text-amber-950 ring-1 ring-amber-300">
                                        {opt.organ_shift_warnings_es.map((w, wi) => (
                                          <div key={`pdow:${wi}`}>⚠️ {w}</div>
                                        ))}
                                      </div>
                                    )}
                                    {opt.monitoring_thresholds_es && opt.monitoring_thresholds_es.length > 0 && (
                                      <div className="rounded-lg border border-teal-200 bg-teal-50/70 px-2 py-1 text-[10px] text-teal-950">
                                        <strong>Umbrales de vigilancia:</strong> {opt.monitoring_thresholds_es.join(" · ")}
                                      </div>
                                    )}
                                  </div>
                                  <div className="flex flex-col items-end gap-1.5 shrink-0">
                                    <button
                                      type="button"
                                      onClick={() => onApplySingleOption(opt, false)}
                                      className="rounded-lg bg-indigo-900 px-3 py-1.5 text-[11px] font-extrabold text-white hover:bg-indigo-950"
                                    >
                                      {isApplied ? "✓ Aplicado" : "Aplicar al Plan"}
                                    </button>
                                    {((opt.action_type === "switch_drug" && opt.replacement_drug_es) ||
                                      (opt.action_type === "add_enabler" && opt.replacement_drug_es) ||
                                      opt.action_type === "deprescribe" ||
                                      (opt.action_type === "formulation_switch" && opt.confirmed_formulation_code)) && (
                                      <button
                                        type="button"
                                        onClick={() => onApplySingleOption(opt, true)}
                                        className="inline-flex items-center gap-1 rounded-lg bg-teal-800 px-3 py-1.5 text-[11px] font-extrabold text-white hover:bg-teal-900"
                                      >
                                        <RefreshCw className="h-3 w-3" />
                                        Aplicar y Re-analizar
                                      </button>
                                    )}
                                    {(opt.action_type === "switch_drug" || opt.action_type === "add_enabler") &&
                                      opt.replacement_drug_inn_en && (
                                        <button
                                          type="button"
                                          onClick={() =>
                                            crossOutUnavailableDrug(
                                              opt.replacement_drug_inn_en!,
                                              opt.replacement_drug_es || opt.replacement_drug_inn_en!,
                                            )
                                          }
                                          className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-0.5 text-[10.5px] font-extrabold text-amber-900 ring-1 ring-amber-300 hover:bg-amber-100"
                                        >
                                          <Ban className="h-3 w-3" />
                                          No hay aquí
                                        </button>
                                      )}
                                  </div>
                                </div>
                              </div>
                            );
                          })}
                          {(extraDgCount > 0 || perDrugUniverseExpanded) && (
                            <button
                              type="button"
                              onClick={() => setPerDrugUniverseExpanded((v) => !v)}
                              className="w-full rounded-xl border border-indigo-200 bg-indigo-50/60 px-3 py-2 text-xs font-extrabold text-indigo-950 hover:bg-indigo-100"
                            >
                              {perDrugUniverseExpanded
                                ? "Mostrar vista compacta (Top 7)"
                                : `Ver todas las opciones viables de ${focusedGroup.drug_inn_es} (+${extraDgCount} más)`}
                            </button>
                          )}
                        </>
                      );
                    })()}
                  </div>

                  {/* Per-Drug Criterion-4 Transparency: Families reviewed & candidates discarded in live simulation */}
                  {(() => {
                    const traceAll = result?.suppressed_candidates_trace || [];
                    if (traceAll.length === 0) return null;
                    const srcInn = focusedGroup.drug_inn_en.toLowerCase();
                    const srcNameLow = focusedGroup.drug_inn_es.split(" (")[0].trim().toLowerCase();
                    const directVetos = traceAll.filter((t) => t.source_inn_en.toLowerCase() === srcInn);
                    const crossVetos = traceAll.filter(
                      (t) =>
                        t.source_inn_en.toLowerCase() !== srcInn &&
                        srcNameLow.length >= 4 &&
                        t.reason_es.toLowerCase().includes(srcNameLow),
                    );
                    if (directVetos.length === 0 && crossVetos.length === 0) return null;
                    return (
                      <details className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-[11px] text-slate-800">
                        <summary className="cursor-pointer list-none font-bold text-slate-800 hover:text-indigo-900">
                          🔍 Familias evaluadas y {directVetos.length + crossVetos.length} alternativa(s) descartada(s) en simulación (
                          {Array.from(new Set([...directVetos, ...crossVetos].map((t) => t.candidate_display_es)))
                            .slice(0, 4)
                            .join(", ")}
                          )
                        </summary>
                        <div className="mt-2 space-y-1.5 border-t border-slate-200 pt-2">
                          <p className="text-[10.5px] text-slate-700">
                            <strong>Familia terapéutica revisada:</strong> {focusedGroup.therapeutic_function_es}
                          </p>
                          {directVetos.map((tr) => (
                            <div
                              key={`dg-dir:${tr.source_inn_en}:${tr.candidate_inn_en}:${tr.veto_gate_codes.join(",")}`}
                              className="rounded-lg bg-slate-50 px-2.5 py-1.5 text-[10.5px] ring-1 ring-slate-200"
                            >
                              <strong className="text-rose-900">{tr.candidate_display_es}:</strong> {tr.reason_es}
                            </div>
                          ))}
                          {crossVetos.length > 0 && (
                            <div className="space-y-1 pt-1">
                              <p className="text-[10px] font-extrabold uppercase tracking-wide text-amber-900">
                                Alternativas de otros fármacos bloqueadas por la presencia de {focusedGroup.drug_inn_es}:
                              </p>
                              {crossVetos.map((tr) => (
                                <div
                                  key={`dg-x:${tr.source_inn_en}:${tr.candidate_inn_en}:${tr.veto_gate_codes.join(",")}`}
                                  className="rounded-lg bg-amber-50/75 px-2.5 py-1.5 text-[10.5px] text-amber-950 ring-1 ring-amber-200"
                                >
                                  <strong>{tr.candidate_display_es}</strong>: {tr.reason_es}
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      </details>
                    );
                  })()}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Sticky Step 3 Action Footer + Unified Before->After + Evidence Level Consolidated Preview */}
        <div className="border-t border-slate-200 bg-slate-50 px-4 py-3 sm:px-5 space-y-2.5">
          {verifiedBundle && verifiedBundle.steps.length > 0 && (
            <div className="space-y-2">
              <div className="flex flex-wrap items-center justify-end gap-1.5">
                <button
                  type="button"
                  onClick={() => setBapPyramidDrawerOpen((v) => !v)}
                  className="rounded-md bg-indigo-50 px-2 py-0.5 text-[10px] font-extrabold text-indigo-900 ring-1 ring-indigo-300 hover:bg-indigo-100"
                >
                  {bapPyramidDrawerOpen ? "Ocultar Pirámide BAP" : "▲ Pirámide BAP (Niveles I–IV)"}
                </button>
                {(verifiedBundle.adr_tolerability_after || result?.adr_tolerability_before) && (
                  <button
                    type="button"
                    onClick={() => setAdrClustersDrawerOpen((v) => !v)}
                    className="rounded-md bg-teal-50 px-2 py-0.5 text-[10px] font-extrabold text-teal-950 ring-1 ring-teal-300 hover:bg-teal-100"
                  >
                    {adrClustersDrawerOpen ? "Ocultar 7 Clústeres RAM" : "🛡️ 7 Clústeres RAM"}
                  </button>
                )}
              </div>

              {bapPyramidDrawerOpen && (
                <BapEvidencePyramidCard
                  compact
                  counts={verifiedBundle.evidence_pyramid_counts}
                  summaryEs={verifiedBundle.pyramid_shift_vs_mbe_es || verifiedBundle.bap_pyramid_summary_es}
                />
              )}

              {adrClustersDrawerOpen && (
                <AdrTolerabilityClustersCard
                  profile={verifiedBundle.adr_tolerability_after || result?.adr_tolerability_before}
                />
              )}

              <GraphResolutionSummaryCard
                key={`preview:${problems.length > 3 ? "dense" : "compact"}`}
                bundle={verifiedBundle}
                baselineMedications={data.drugs.map((ds) => ds.drug.inn_es.split(" (")[0].trim())}
                mode="preview"
                defaultExpanded={typeof window === "undefined" ? step3PreviewOpen : step3PreviewOpen && problems.length <= 3}
              />
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="min-w-0 flex-1 space-y-0.5">
              {verifiedBundle && problems.length > 0 ? (
                <>
                  <div className="flex flex-wrap items-center gap-1.5 text-xs font-extrabold text-slate-900">
                    <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-indigo-900 text-[10.5px] text-white">
                      3
                    </span>
                    <span>{verifiedBundle.status_badge_es}</span>
                    <span className="font-semibold text-slate-600">
                      · {verifiedBundle.minimal_steps_count} paso(s) mínimo(s)
                      {totalMonitoringLabsCount > 0 ? ` · ${totalMonitoringLabsCount} criterio(s)/lab(s) de seguimiento` : ""}
                    </span>
                  </div>
                  <p className="text-[10.5px] text-slate-600">
                    {verifiedBundle.summary_es}
                  </p>
                  <RiskProfileDeltaStrip delta={verifiedBundle.risk_profile_delta} compact />
                </>
              ) : (
                <p className="text-[10.5px] text-slate-600">
                  {result?.no_samd_notice_es ||
                    "Simulación farmacológica comparativa basada en fichas técnicas oficiales y guías MBE (No-SaMD · 0 % PHI)."}
                </p>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2 shrink-0">
              <button
                type="button"
                onClick={onClose}
                className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 hover:bg-slate-100"
              >
                Cerrar
              </button>

              {verifiedBundle && verifiedBundle.steps.length > 0 && onApplyBundle && (
                <>
                  <button
                    type="button"
                    disabled={applyBlockedBySafety}
                    onClick={() => onApplyBundle(verifiedBundle, false, resumeDaysByOption)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-900 px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-indigo-950 disabled:cursor-not-allowed disabled:opacity-45"
                  >
                    <BookOpenCheck className="h-3.5 w-3.5" />
                    Aplicar solución ({coveredCount}/{totalCount}) al Plan y Posología
                  </button>
                  {hasReanalyzableMutations && (
                    <button
                      type="button"
                      disabled={applyBlockedBySafety}
                      onClick={() => onApplyBundle(verifiedBundle, true, resumeDaysByOption)}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-45"
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      Aplicar y Re-analizar todos
                    </button>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      <MbeEscalationDrawer
        open={mbeDrawerOpen}
        onClose={() => setMbeDrawerOpen(false)}
        data={data}
        result={result}
        activeExternalLines={mergedExternalLines}
        activeConditionCodes={selectedConditionCodes}
        focusDrugInn={mbeDrawerFocusDrug}
        pascalDxDiseaseId={pascalDxDiseaseId}
        pascalDxDiseaseNameEs={pascalDxDiseaseNameEs}
        reconciledInnsEn={
          verifiedBundle?.resulting_regimen_inns_en ||
          (data.drugs || []).filter((d) => d.drug.resolved).map((d) => d.drug.inn_en)
        }
        onSimulateEscalationLine={handleSimulateEscalationLine}
        onRemoveEscalationLine={handleRemoveEscalationLine}
        onToggleConditionCode={(code) =>
          setSelectedConditionCodes((prev) =>
            prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code],
          )
        }
        onImportPascalDxLines={handleImportPascalDxLines}
      />

      <GraphOptimizerTutorialModal
        open={graphTutorialOpen}
        pyramidCounts={verifiedBundle?.evidence_pyramid_counts}
        onClose={(dontShowAgain) => {
          if (dontShowAgain) {
            markGraphTutorialSeen();
          }
          setGraphTutorialOpen(false);
        }}
      />
    </div>
  );
}
